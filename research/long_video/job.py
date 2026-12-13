"""Durdurulup sürdürülebilen uzun video analizi.

Akış iki aşamalıdır. Önce pencerelerin özellikleri parçalar hâlinde diske yazılır.
Sonra skor, aralık, klip ve tablo üretilir. İkinci aşama videoyu yeniden taramadan
tekrarlanabilir.
"""

from __future__ import annotations

import csv
import json
import os
import queue
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import numpy as np

from research.evaluation.locks import BLOCKED_DATASETS, sha256_bytes
from research.long_video.clips import export_clip
from research.long_video.events import EventParams, clock, detect, timeline, uncovered
from research.long_video.models import load_extractor, load_head, model_fingerprint, pick_device, score_windows
from research.long_video.video import FrameReader, iter_windows, probe


CHUNK_WINDOWS = 120
EXTRACTION_KEYS = ("model_id", "window_s", "stride_s")
DISCLAIMER = (
    "Bu liste yetkili personelin incelemesi için sahne düzeyinde öneridir. "
    "Listede olay bulunmaması, kayıtta olay yaşanmadığının kanıtı değildir. "
    "Kimlik, suçluluk, niyet, ihmal veya disiplin sorumluluğu hakkında sonuç içermez."
)


class JobError(RuntimeError):
    pass


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def write_json(path: Path, data) -> None:
    """Yarım dosya bırakmaz: önce yan dosyaya yazar, sonra yer değiştirir."""
    partial = path.with_name(path.name + ".part")
    partial.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(partial, path)


def read_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def safe_cell(value):
    """Tablolama programının formül sanacağı metni etkisizleştirir."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    partial = path.with_name(path.name + ".part")
    with partial.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: safe_cell(row.get(key)) for key in fields})
    os.replace(partial, path)


def assert_source_allowed(path: Path) -> None:
    """Kilitli harici test kümesinin araştırma taramasına girmesini engeller."""
    parts = {part.lower() for part in Path(path).resolve().parts}
    blocked = parts & BLOCKED_DATASETS
    if blocked and "raw" in parts:
        raise JobError(f"Kilitli veri kümesi analiz edilemez: {', '.join(sorted(blocked))}")


class _Lock:
    """Aynı iş klasörüne iki sürecin birden yazmasını engeller."""

    def __init__(self, folder: Path) -> None:
        self.path = folder / "job.lock"

    def __enter__(self):
        import psutil

        if self.path.is_file():
            text = self.path.read_text(encoding="utf-8").strip()
            if text.isdigit() and int(text) != os.getpid() and psutil.pid_exists(int(text)):
                raise JobError(f"Bu iş başka bir süreçte çalışıyor (PID {text}).")
            self.path.unlink()
        with self.path.open("x", encoding="utf-8") as handle:
            handle.write(str(os.getpid()))
        return self

    def __exit__(self, *_exc) -> None:
        self.path.unlink(missing_ok=True)


def request_stop(folder: Path) -> None:
    folder = Path(folder)
    if not (folder / "job.json").is_file():
        raise JobError(f"İş bulunamadı: {folder}")
    (folder / "stop.request").write_text(now(), encoding="utf-8")


def _produce(windows, extractor, expected: float, sink: queue.Queue, halt: threading.Event) -> None:
    def put(item) -> bool:
        while not halt.is_set():
            try:
                sink.put(item, timeout=0.2)
                return True
            except queue.Full:
                continue
        return False

    try:
        for window in windows:
            # Çok az kare içeren pencere skorlanmaz ve "incelenemedi" olarak bildirilir.
            valid = len(window.frames) >= max(1.0, 0.25 * expected)
            if not put((window.index, window.start_s, window.end_s, valid, extractor.prepare(window))):
                return
        put(None)
    except BaseException as exc:  # Hata ana iş parçacığında yükseltilir.
        put(exc)


def _open_state(folder: Path, info, wanted: dict) -> dict:
    path = folder / "job.json"
    if not path.is_file():
        return {
            "schema": "long_video_job_v1",
            "created_at": now(),
            "status": "NEW",
            "source": info.to_dict(),
            "extraction": wanted,
            "next_window": 0,
            "analyzed_until_s": 0.0,
            "sessions": 0,
            "extract_seconds": 0.0,
            "frames_decoded": 0,
            "corrupt_packets": 0,
            "timestamp_resets": 0,
            "peak_rss_bytes": 0,
            "peak_vram_bytes": 0,
        }
    state = read_json(path)
    if state["source"]["sha256"] != info.sha256:
        raise JobError("İş klasörü başka bir videoya ait. Yeni klasör kullanın.")
    if state["extraction"] != wanted:
        raise JobError("İş klasörü başka bir model ayarıyla başlatılmış. Yeni klasör kullanın.")
    return state


def extract(
    source: Path,
    folder: Path,
    config: dict,
    *,
    device: str = "auto",
    progress: Callable[[dict], None] | None = None,
    extractor=None,
    stop_after_chunks: int | None = None,
) -> dict:
    """Özellikleri çıkarır. Durdurulursa aynı komut kaldığı pencereden devam eder."""
    import psutil
    import torch

    source, folder = Path(source), Path(folder)
    assert_source_allowed(source)
    info = probe(source)
    (folder / "chunks").mkdir(parents=True, exist_ok=True)
    state_path = folder / "job.json"
    with _Lock(folder):
        (folder / "stop.request").unlink(missing_ok=True)
        state = _open_state(folder, info, {key: config[key] for key in EXTRACTION_KEYS})
        if state["status"] in {"EXTRACTED", "COMPLETED"}:
            return state
        state.update(status="RUNNING", sessions=state["sessions"] + 1, updated_at=now(), error=None)
        write_json(state_path, state)

        chosen = pick_device(device)
        if extractor is None:
            extractor = load_extractor(config, chosen)
        cuda = chosen.type == "cuda"
        if cuda:
            torch.cuda.reset_peak_memory_stats()
        state["device"] = torch.cuda.get_device_name(0) if cuda else "cpu"
        state["window_s"], state["stride_s"] = extractor.window_s, extractor.stride_s
        state["views"] = list(extractor.views)

        reader = FrameReader(source)
        windows = iter_windows(
            reader,
            window_s=extractor.window_s,
            stride_s=extractor.stride_s,
            sample_fps=extractor.sample_fps,
            start_index=state["next_window"],
            # Zaman damgası sıfırlanan kayıtta konuma atlamak yanlış yere götürür.
            allow_seek=state["timestamp_resets"] == 0,
        )
        expected = extractor.window_s * min(extractor.sample_fps, info.fps or extractor.sample_fps)
        sink: queue.Queue = queue.Queue(maxsize=extractor.batch * 2)
        halt = threading.Event()
        worker = threading.Thread(target=_produce, args=(windows, extractor, expected, sink, halt), daemon=True)
        process = psutil.Process()
        started = time.perf_counter()
        before = {key: state[key] for key in ("extract_seconds", "frames_decoded", "corrupt_packets", "analyzed_until_s")}
        pending: list[tuple] = []
        rows: list[tuple] = []
        written = 0

        def run_batch() -> None:
            if pending:
                features = extractor.infer(np.stack([item[4] for item in pending]))
                rows.extend((*item[:4], vector) for item, vector in zip(pending, features))
                pending.clear()
            state["peak_rss_bytes"] = max(state["peak_rss_bytes"], int(process.memory_info().rss))

        def save_chunk() -> None:
            nonlocal written
            if rows:
                target = folder / "chunks" / f"chunk_{rows[0][0]:09d}.npz"
                partial = target.with_name("partial.npz")
                np.savez(
                    partial,
                    index=np.array([row[0] for row in rows]),
                    start=np.array([row[1] for row in rows]),
                    end=np.array([row[2] for row in rows]),
                    valid=np.array([row[3] for row in rows]),
                    features=np.stack([row[4] for row in rows]).astype(np.float32),
                )
                os.replace(partial, target)
                state["next_window"] = int(rows[-1][0]) + 1
                state["analyzed_until_s"] = float(rows[-1][1] + extractor.stride_s)
                rows.clear()
                written += 1
            elapsed = time.perf_counter() - started
            state["extract_seconds"] = before["extract_seconds"] + elapsed
            state["frames_decoded"] = before["frames_decoded"] + reader.stats.frames_decoded
            state["corrupt_packets"] = before["corrupt_packets"] + reader.stats.corrupt_packets
            state["timestamp_resets"] = max(state["timestamp_resets"], reader.stats.timestamp_resets)
            if cuda:
                state["peak_vram_bytes"] = max(state["peak_vram_bytes"], int(torch.cuda.max_memory_allocated()))
            state["updated_at"] = now()
            write_json(state_path, state)
            if progress:
                done, total = state["analyzed_until_s"], info.duration_s
                speed = (done - before["analyzed_until_s"]) / elapsed if elapsed > 0 else 0.0
                progress(
                    {
                        "analyzed_s": done,
                        "duration_s": total,
                        "percent": min(100.0, 100.0 * done / total) if total else None,
                        "speed_x": speed,
                        "eta_s": max(0.0, (total - done) / speed) if total and speed > 0 else None,
                    }
                )

        def pause() -> dict:
            run_batch()
            state["status"] = "PAUSED"
            save_chunk()
            return state

        worker.start()
        try:
            finished = False
            while not finished:
                item = sink.get()
                if isinstance(item, BaseException):
                    raise item
                if item is None:
                    finished = True
                else:
                    pending.append(item)
                if len(pending) >= extractor.batch or finished:
                    run_batch()
                if finished:
                    state["status"] = "EXTRACTED"
                    state["video_end_s"] = reader.stats.last_time_s + 1.0 / (info.fps or 25.0)
                if len(rows) >= CHUNK_WINDOWS or finished:
                    save_chunk()
                limit = stop_after_chunks is not None and written >= stop_after_chunks
                if not finished and (limit or (folder / "stop.request").is_file()):
                    return pause()
            return state
        except KeyboardInterrupt:
            return pause()
        except Exception as exc:
            state.update(status="FAILED", error=f"{type(exc).__name__}: {exc}", updated_at=now())
            write_json(state_path, state)
            raise
        finally:
            halt.set()
            worker.join(timeout=30)
            (folder / "stop.request").unlink(missing_ok=True)


def load_features(folder: Path) -> dict:
    parts = []
    for path in sorted((Path(folder) / "chunks").glob("chunk_*.npz")):
        with np.load(path, allow_pickle=False) as data:
            parts.append({key: data[key] for key in ("index", "start", "end", "valid", "features")})
    if not parts:
        raise JobError("İş klasöründe analiz parçası yok.")
    merged = {key: np.concatenate([part[key] for part in parts]) for key in parts[0]}
    if np.any(np.diff(merged["index"]) <= 0):
        raise JobError("Analiz parçaları çakışıyor. İş klasörü bozulmuş.")
    return merged


def curve(folder: Path, scorer: dict, head) -> tuple[np.ndarray, float, float]:
    """Zaman çizgisi skorlarını, adımı ve video sonunu döndürür."""
    state = read_json(Path(folder) / "job.json")
    data = load_features(folder)
    raw = score_windows(data["features"], data["valid"], state["views"], scorer.get("view", "full"), head)
    step, end_s = float(state["stride_s"]), float(state["video_end_s"])
    _times, values = timeline(data["start"], np.minimum(data["end"], end_s), raw, step)
    return values, step, end_s


def finalize(folder: Path, config: dict, *, device: str = "auto", clips: bool = True, head=None) -> dict:
    """Skorları, aralıkları, klipleri ve tabloları yazar."""
    folder = Path(folder)
    state = read_json(folder / "job.json")
    if state["status"] not in {"EXTRACTED", "COMPLETED"}:
        raise JobError(f"Analiz tamamlanmadı. Durum: {state['status']}. Aynı komutla devam ettirin.")
    if state["extraction"] != {key: config[key] for key in EXTRACTION_KEYS}:
        raise JobError("Bu profil, işin çıkarım ayarıyla uyuşmuyor.")
    started = time.perf_counter()
    custom = head is not None
    head = head or load_head(config["scorer"], pick_device(device))
    values, step, end_s = curve(folder, config["scorer"], head)
    source = Path(state["source"]["path"])
    margin = float(config.get("clip_margin_s", 3.0))
    events = []
    for number, item in enumerate(detect(values, step, EventParams(**config["events"]), duration_s=end_s), start=1):
        # Kimlik zamandan türetilir. Ayar değişirse eski insan kararı yeni aralığa yapışmaz.
        identity = f"ARALIK-{int(round(item['start_s'] * 1000)):010d}-{int(round(item['end_s'] * 1000)):010d}"
        event = {
            "event_id": identity,
            "order": number,
            "category": "OLASI_FIZIKSEL_SIDDET",
            "source_file": state["source"]["name"],
            "source_sha256": state["source"]["sha256"],
            **item,
            "start": clock(item["start_s"]),
            "end": clock(item["end_s"]),
            "duration_s": round(item["end_s"] - item["start_s"], 3),
        }
        if clips:
            target = folder / "clips" / f"{identity}.mp4"
            event["clip"] = export_clip(
                source,
                target,
                max(0.0, item["start_s"] - margin),
                min(end_s, item["end_s"] + margin),
                allow_seek=state["timestamp_resets"] == 0,
            )
            event["clip_file"] = f"clips/{identity}.mp4"
            write_json(target.with_suffix(".json"), {"disclaimer": DISCLAIMER, **event})
        events.append(event)
    if clips:
        keep = {event["event_id"] for event in events}
        for path in (folder / "clips").glob("ARALIK-*"):
            if path.stem not in keep:
                path.unlink()
    if sha256_bytes(source) != state["source"]["sha256"]:
        raise JobError("Kaynak video analiz sırasında değişmiş. Sonuç yazılmadı.")
    suggested = sum(event["duration_s"] for event in events)
    result = {
        "schema": "long_video_result_v1",
        "disclaimer": DISCLAIMER,
        "generated_at": now(),
        "source": state["source"],
        "source_unchanged": True,
        "model": {"model_id": config["model_id"]} if custom else model_fingerprint(config),
        "config": config,
        "video_end_s": end_s,
        "event_count": len(events),
        "suggested_review_s": round(suggested, 3),
        "suggested_review_share": round(suggested / end_s, 6),
        "not_analyzed": uncovered(values, step),
        "corrupt_packets": state["corrupt_packets"],
        "timestamp_resets": state["timestamp_resets"],
        "resources": {
            "device": state.get("device"),
            "extract_seconds": state["extract_seconds"],
            "finalize_seconds": time.perf_counter() - started,
            "speed_x_realtime": end_s / state["extract_seconds"] if state["extract_seconds"] else None,
            "peak_rss_bytes": state["peak_rss_bytes"],
            "peak_vram_bytes": state["peak_vram_bytes"],
        },
        "events": events,
    }
    write_json(folder / "events.json", result)
    write_csv(
        folder / "scores.csv",
        [
            {"time_s": round(i * step, 3), "time": clock(i * step), "score": round(float(v), 6) if np.isfinite(v) else ""}
            for i, v in enumerate(values)
        ],
        ["time_s", "time", "score"],
    )
    from research.long_video.review import write_event_table

    write_event_table(folder)
    state.update(status="COMPLETED", updated_at=now())
    write_json(folder / "job.json", state)
    return result


def analyze(source: Path, folder: Path, config: dict, *, clips: bool = True, device: str = "auto", head=None, **options) -> dict:
    state = extract(source, folder, config, device=device, **options)
    if state["status"] == "PAUSED":
        return {"status": "PAUSED", "analyzed_until_s": state["analyzed_until_s"], "job": str(folder)}
    result = finalize(folder, config, device=device, clips=clips, head=head)
    keys = ("event_count", "suggested_review_s", "not_analyzed", "resources", "disclaimer")
    return {"status": "COMPLETED", "job": str(folder), **{key: result[key] for key in keys}}
