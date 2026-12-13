"""Uzun video kıyası: ayrım, geliştirme seçimi ve tek açılışlı test.

Seçim kuralı skorlar görülmeden yazıldı:
1. Her yöntemin ayarı (başlık, pencere, görünüm, yumuşatma) geliştirme kümesinde
   ortalama zamansal AP ile seçilir. Bu ölçü eşik içermez.
2. `dengeli` eşiği tIoU 0.3 düzeyinde olay F1 değerini en büyük yapan eşiktir.
3. `tarama` eşiği, önerilen süre kaydın en çok yüzde 20'si iken en çok olaya değen eşiktir.
Eşitlikte az yanlış alarm, sonra yüksek eşik tercih edilir. Test bu dosyaya geri dönmez.
"""

from __future__ import annotations

import hashlib
import itertools
import json
import re
import sys
import time
import xml.etree.ElementTree as ElementTree
from pathlib import Path

import av
import numpy as np

from research.evaluation.locks import sha256_bytes
from research.long_video.events import EventParams, detect
from research.long_video.job import JobError, curve, extract, now, read_json, write_json
from research.long_video.metrics import evaluate, temporal_map, tiou, wilson
from research.long_video.models import VADCLIP_STEP, load_extractor, load_head, pick_device


PROTOCOL_ID = "long_video_benchmark_v1"
MANIFEST = Path("research/datasets/splits/long_video_protocol_v1.json")
RESULTS = Path("research/results/LONG-VIDEO")
CONFIG = Path("research/configs/long_video.json")
THRESHOLDS = [float(x) for x in 1 / (1 + np.exp(-np.linspace(-4, 6, 41)))]
REVIEW_BUDGET = 0.20
SMOOTH = (3.0, 5.0)
F1_LEVEL = 0.3

BEHAVE = {
    "1-11200": "development",
    "35450-47160": "development",
    "11500-17450": "test",
    "18000-23700": "test",
    "47300-58400": "test",
    "59800-66750": "test",
}
CAVIAR = {
    "Fight_RunAway1": ["fra1gt"],
    "Fight_RunAway2": ["fra2gt"],
    "Fight_OneManDown": ["fomdgt1", "fomdgt2", "fomdgt3"],
    "Fight_Chase": ["fcgt"],
    "Meet_WalkTogether1": ["mwt1gt"],
    "Meet_WalkTogether2": ["mwt2gt"],
    "Meet_WalkSplit": ["mws1gt"],
    "Meet_Crowd": ["mc1gt"],
    "Meet_Split_3rdGuy": ["ms3ggt"],
    "Walk1": ["wk1gt"],
    "Walk2": ["wk2gt"],
    "Walk3": ["wk3gt"],
    "Browse1": ["br1gt"],
    "Rest_FallOnFloor": ["rffgt"],
    "Rest_WiggleOnFloor": ["rwgt"],
    "LeftBag": ["lb1gt"],
}
MEVA = {
    "2018-03-07.school.G423": "development",
    "2018-03-11.school.G419": "test",
    "2018-03-15.school.G421": "test",
    "2018-03-07.bus.G508": "test",
}

# Motor 1080p kayıtta gerçek zamana yakın çalışır. Süre için tek uzun normal kayıt önceden seçildi.
LIVE_ENGINE_NORMAL = ("MEVA_2018-03-15.school.G421",)


def _merge(spans: list[tuple[float, float]], gap: float) -> list[list[float]]:
    merged: list[list[float]] = []
    for start, end in sorted(spans):
        if merged and start - merged[-1][1] <= gap:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return [[round(start, 3), round(end, 3)] for start, end in merged]


def parse_behave(text: str, first: int, last: int, fps: float = 25.0) -> tuple[list, list, int]:
    """markup.txt satırlarından kavga ve etiketli süre aralıklarını çıkarır."""
    fights, labelled = [], []
    broken = 0
    for line in text.splitlines():
        found = re.search(r";\s*(\d+)\s*;\s*(\d+)\s*;?\s*;\s*([A-Za-z]+)", line)
        if not found:
            continue
        start, end, label = int(found[1]), int(found[2]), found[3]
        if not first <= start <= last:
            continue
        if end < start:
            broken += 1
            continue
        span = ((start - first) / fps, (min(end, last) - first + 1) / fps)
        labelled.append(span)
        if label == "Fight":
            fights.append(span)
    return _merge(fights, 1.0), _merge(labelled, 1.0), broken


def parse_caviar(paths: list[Path], fps: float = 25.0) -> list[list[float]]:
    """Grup durumu `fighting` olan karelerin birleşimi."""
    spans = []
    for path in paths:
        for frame in ElementTree.parse(path).getroot().findall("frame"):
            if any((item.text or "").strip() == "fighting" for item in frame.iter("situation")):
                number = int(frame.get("number"))
                spans.append((number / fps, (number + 1) / fps))
    return _merge(spans, 1.0)


def join_segments(files: list[Path], target: Path) -> None:
    """Ardışık kamera dosyalarını yeniden kodlamadan tek uzun kayda ekler."""
    partial = target.with_name(target.stem + ".part" + target.suffix)
    with av.open(str(partial), "w") as output:
        stream = None
        offset = 0
        for path in files:
            with av.open(str(path)) as container:
                source = container.streams.video[0]
                if stream is None:
                    stream = output.add_stream_from_template(source)
                end = 0
                for packet in container.demux(source):
                    if packet.dts is None:
                        continue
                    packet.pts += offset
                    packet.dts += offset
                    end = max(end, packet.pts + (packet.duration or 1))
                    packet.stream = stream
                    output.mux(packet)
                offset = end
    partial.replace(target)


def _duration(path: Path) -> float:
    with av.open(str(path)) as container:
        return float(container.duration / av.time_base)


def build(root: Path) -> dict:
    raw = root / "research/datasets/raw"
    videos = []
    broken_rows = 0

    def add(video_id: str, dataset: str, split: str, path: Path, references, scored, **extra) -> None:
        videos.append(
            {
                "video_id": video_id,
                "dataset": dataset,
                "split": split,
                "path": path.relative_to(root).as_posix(),
                "sha256": sha256_bytes(path),
                "references": references,
                "scored": scored,
                **extra,
            }
        )

    markup = (raw / "behave/markup.txt").read_text(encoding="utf-8", errors="replace")
    for name, split in BEHAVE.items():
        first, last = (int(part) for part in name.split("-"))
        fights, labelled, broken = parse_behave(markup, first, last)
        broken_rows += broken
        add(f"BEHAVE_{name}", "behave", split, raw / f"behave/{name}.avi", fights, labelled)
    for name, files in CAVIAR.items():
        path = raw / f"caviar/{name}.mpg"
        fights = parse_caviar([raw / f"caviar/{item}.xml" for item in files])
        add(f"CAVIAR_{name}", "caviar", "development", path, fights, [[0.0, round(_duration(path), 3)]])
    for name, split in MEVA.items():
        target = raw / f"meva/{name}.mkv"
        if not target.is_file():
            join_segments(sorted((raw / "meva" / name).glob("*.avi")), target)
        add(f"MEVA_{name}", "meva", split, target, [], [[0.0, round(_duration(target), 3)]], presumed_normal=True)
    payload = {
        "protocol_id": PROTOCOL_ID,
        "created_at": now(),
        "rules": __doc__,
        "review_budget": REVIEW_BUDGET,
        "f1_tiou": F1_LEVEL,
        "skipped_reversed_behave_rows": broken_rows,
        "notes": {
            "behave": "Yalnızca markup.txt satırının kapsadığı süre puanlanır. 24300-35200 ve 67210-76800 etiketsiz olduğu için alınmadı.",
            "caviar": "Olay, grup durumu fighting olan karelerdir. Sahneler canlandırılmıştır.",
            "meva": "Etiket şemasında kavga yoktur. Normal sayılması bir varsayımdır, insan onayı değildir.",
            "independence": "BEHAVE geliştirme ve test bölümleri aynı kamera ve oyunculardandır. Test bağımsız saha doğrulaması değildir.",
        },
        "videos": videos,
    }
    body = json.dumps(payload["videos"], sort_keys=True).encode("utf-8")
    payload["videos_sha256"] = hashlib.sha256(body).hexdigest()
    write_json(root / MANIFEST, payload)
    return summary(payload)


def summary(payload: dict) -> dict:
    result = {"protocol_id": payload["protocol_id"], "videos_sha256": payload["videos_sha256"]}
    for split in ("development", "test"):
        rows = [video for video in payload["videos"] if video["split"] == split]
        result[split] = {
            "videos": len(rows),
            "events": sum(len(video["references"]) for video in rows),
            "scored_hours": round(sum(end - start for video in rows for start, end in video["scored"]) / 3600, 3),
        }
    return result


def load(root: Path, split: str) -> list[dict]:
    payload = read_json(root / MANIFEST)
    body = json.dumps(payload["videos"], sort_keys=True).encode("utf-8")
    if hashlib.sha256(body).hexdigest() != payload["videos_sha256"]:
        raise JobError("Uzun video protokolü elle değiştirilmiş.")
    return [video for video in payload["videos"] if video["split"] == split]


def extraction_configs() -> list[dict]:
    return [
        {"model_id": "slowfast_r50", "window_s": 2.0, "stride_s": 1.0},
        {"model_id": "slowfast_r50", "window_s": 4.0, "stride_s": 1.0},
        {"model_id": "x3d_m", "window_s": 2.0, "stride_s": 1.0},
        {"model_id": "x3d_m", "window_s": 4.0, "stride_s": 1.0},
        {"model_id": "vadclip", "window_s": VADCLIP_STEP, "stride_s": VADCLIP_STEP},
    ]


def job_folder(root: Path, video: dict, config: dict) -> Path:
    return root / RESULTS / "jobs" / video["video_id"] / f"{config['model_id']}_w{config['window_s']:.2f}"


def run_extraction(root: Path, videos: list[dict], configs: list[dict], device: str) -> list[dict]:
    chosen = pick_device(device)
    report = []
    for config in configs:
        extractor = load_extractor(config, chosen)
        for video in videos:
            state = extract(root / video["path"], job_folder(root, video, config), config, device=device, extractor=extractor)
            if state["source"]["sha256"] != video["sha256"]:
                raise JobError(f"Video protokoldeki dosya değil: {video['video_id']}")
            end_s = state["video_end_s"]
            report.append(
                {
                    "video_id": video["video_id"],
                    **config,
                    "video_s": end_s,
                    "extract_s": state["extract_seconds"],
                    "peak_rss_bytes": state["peak_rss_bytes"],
                    "peak_vram_bytes": state["peak_vram_bytes"],
                    "corrupt_packets": state["corrupt_packets"],
                }
            )
            print(f"{video['video_id']} {config['model_id']} w{config['window_s']:.2f} {end_s / state['extract_seconds']:.1f}x", flush=True)
        del extractor
        if chosen.type == "cuda":
            import torch

            torch.cuda.empty_cache()
    return report


def scorers(model_id: str) -> list[dict]:
    if model_id == "vadclip":
        return [
            {"type": "vadclip", "checkpoint": checkpoint, "output": output, "view": view}
            for checkpoint, output, view in itertools.product(("xd", "ucf"), ("binary", "violence"), ("full", "roi", "center"))
        ]
    return [
        {"type": "linear", "head": f"{model_id}_{source}.npz", "view": view}
        for source, view in itertools.product(("bus", "vid", "busvid"), ("full", "roi", "max"))
    ]


def proposals(values: np.ndarray, step: float, end_s: float, smooth_s: float) -> list[dict]:
    """Birçok eşikten aday aralık toplar, çakışanları eler. Yalnızca AP içindir."""
    pool = []
    for enter in THRESHOLDS:
        pool += detect(values, step, EventParams(enter=enter, smooth_s=smooth_s), duration_s=end_s)
    pool.sort(key=lambda item: (-item["mean_score"], item["start_s"]))
    kept: list[dict] = []
    for item in pool:
        span = (item["start_s"], item["end_s"])
        if all(tiou(span, (other["start_s"], other["end_s"])) < 0.5 for other in kept):
            kept.append({**item, "score": item["mean_score"]})
    return kept


def _packed(videos: list[dict], predictions: list[list[dict]]) -> list[dict]:
    return [
        {"references": video["references"], "scored": video["scored"], "predictions": items}
        for video, items in zip(videos, predictions)
    ]


def operate(videos: list[dict], curves: list[tuple], params: EventParams) -> list[dict]:
    return _packed(videos, [detect(values, step, params, duration_s=end_s) for values, step, end_s in curves])


def select(root: Path, device: str) -> dict:
    """Yalnızca geliştirme videolarıyla ayar ve eşik seçer, sonucu dondurur."""
    if (root / RESULTS / "test.json").is_file():
        raise JobError("Test açıldıktan sonra yeniden seçim yapılamaz.")
    videos = load(root, "development")
    chosen = pick_device(device)
    table = []
    for config in extraction_configs():
        heads: dict[str, object] = {}
        for scorer in scorers(config["model_id"]):
            key = json.dumps({k: v for k, v in scorer.items() if k != "view"})
            head = heads.setdefault(key, None) or load_head(scorer, chosen)
            heads[key] = head
            curves = [curve(job_folder(root, video, config), scorer, head) for video in videos]
            for smooth_s in SMOOTH:
                packed = _packed(videos, [proposals(*item, smooth_s) for item in curves])
                table.append({**config, "scorer": scorer, "smooth_s": smooth_s, "temporal_map": temporal_map(packed), "_curves": curves})
    profiles, winners = {}, {}
    total_s = sum(end_s for _v, _s, end_s in table[0]["_curves"])
    for model_id in ("slowfast_r50", "x3d_m", "vadclip"):
        best = max((row for row in table if row["model_id"] == model_id), key=lambda row: row["temporal_map"]["mean"])
        points = []
        for enter in THRESHOLDS:
            packed = operate(videos, best["_curves"], EventParams(enter=enter, smooth_s=best["smooth_s"]))
            points.append({"enter": enter, **evaluate(packed, F1_LEVEL)})
        balanced = max(points, key=lambda p: (p["f1"], -p["false_alarms"], p["enter"]))
        inside = [p for p in points if p["suggested_review_s"] <= REVIEW_BUDGET * total_s]
        scan = max(inside, key=lambda p: (p["any_overlap_recall"], -p["false_alarms"], p["enter"]))
        winners[model_id] = {"development_temporal_map": best["temporal_map"], "dengeli": balanced, "tarama": scan}
        for name, point in (("dengeli", balanced), ("tarama", scan)):
            profiles[f"{model_id}_{name}"] = {
                **{key: best[key] for key in ("model_id", "window_s", "stride_s", "scorer")},
                "events": EventParams(enter=point["enter"], smooth_s=best["smooth_s"]).to_dict(),
                "clip_margin_s": 3.0,
            }
    leader = max(winners, key=lambda name: winners[name]["development_temporal_map"]["mean"])
    write_json(
        root / CONFIG,
        {
            "task": "evaluate-long-video",
            "protocol_id": PROTOCOL_ID,
            "stage": "report",
            "device": "auto",
            "frozen_at": now(),
            "selected_on": "development",
            "default_profile": f"{leader}_dengeli",
            "profiles": profiles,
        },
    )
    for row in table:
        row.pop("_curves")
    result = {"default": leader, "winners": winners, "development_hours": total_s / 3600, "grid": table}
    write_json(root / RESULTS / "development.json", result)
    return {"default": leader, "winners": winners}


def test(root: Path, device: str) -> dict:
    """Dondurulmuş profilleri test videolarında bir kez ölçer."""
    frozen = sha256_bytes(root / CONFIG)
    target = root / RESULTS / "test.json"
    if target.is_file():
        raise JobError("Test bir kez açıldı. Sonuç test.json dosyasındadır.")
    profiles = read_json(root / CONFIG)["profiles"]
    videos = load(root, "test")
    configs = []
    for item in profiles.values():
        config = {key: item[key] for key in ("model_id", "window_s", "stride_s")}
        if config not in configs:
            configs.append(config)
    resources = run_extraction(root, videos, configs, device)
    chosen = pick_device(device)
    models = {}
    for name, item in profiles.items():
        head = load_head(item["scorer"], chosen)
        curves = [curve(job_folder(root, video, item), item["scorer"], head) for video in videos]
        params = EventParams(**item["events"])
        packed = operate(videos, curves, params)
        ranked = _packed(videos, [proposals(*entry, params.smooth_s) for entry in curves])
        normal = [entry for entry, video in zip(packed, videos) if video.get("presumed_normal")]
        staged = [entry for entry, video in zip(packed, videos) if not video.get("presumed_normal")]
        hours = sum(region[1] - region[0] for entry in normal for region in entry["scored"]) / 3600
        alarms = sum(len(entry["predictions"]) for entry in normal)
        overall = evaluate(packed, F1_LEVEL)
        models[name] = {
            "events": overall,
            "recall_interval_95": wilson(overall["matched"], overall["reference_events"]),
            "behave_only": evaluate(staged, F1_LEVEL),
            "f1_by_tiou": {str(level): evaluate(packed, level)["f1"] for level in (0.1, 0.3, 0.5)},
            "temporal_map": temporal_map(ranked),
            "long_normal": {
                "hours": hours,
                "false_alarms": alarms,
                "false_alarms_per_hour": alarms / hours,
                "suggested_review_s": sum(p["end_s"] - p["start_s"] for entry in normal for p in entry["predictions"]),
            },
            "predictions": {video["video_id"]: entry["predictions"] for video, entry in zip(videos, packed)},
        }
    result = {
        "protocol_id": PROTOCOL_ID,
        "opened_at": now(),
        "frozen_config_sha256": frozen,
        "references": {video["video_id"]: video["references"] for video in videos},
        "models": models,
        "resources": resources,
    }
    write_json(target, result)
    return {"written": str(target), "models": {k: {x: v[x] for x in ("events", "temporal_map", "long_normal")} for k, v in models.items()}}


def alarm_spans(rows: list[dict], gap_s: float = 3.0) -> list[dict]:
    """Canlı motorun ALARM karelerini aralığa çevirir. Yeni eşik ve en kısa süre eklenmez."""
    alarms = [row for row in rows if row["risk_level"] == "ALARM"]
    spans = _merge([(r["timestamp_ms"] / 1000, (r["timestamp_ms"] + r["frame_duration_ms"]) / 1000) for r in alarms], gap_s)
    events = []
    for start, end in spans:
        risk = [r["risk_score"] for r in alarms if start <= r["timestamp_ms"] / 1000 <= end]
        events.append({"start_s": start, "end_s": end, "score": max(risk) / 100.0})
    return events


def live_engine(root: Path) -> dict:
    """Mevcut FIGHT motorunu değiştirmeden, 40/70 eşikleriyle aynı test videolarında ölçer."""
    if str(root / "project") not in sys.path:
        sys.path.insert(0, str(root / "project"))
    from research.experiments.exp001_baseline.run import load_pose
    from research.experiments.exp001_baseline.session import analyze_video

    if not (root / RESULTS / "test.json").is_file():
        raise JobError("Önce dondurulmuş adaylar ölçülmelidir.")
    app, pose, model_enabled = load_pose(root, read_json(root / "research/configs/exp001_frozen_baseline.json"))
    videos = [v for v in load(root, "test") if v["dataset"] == "behave" or v["video_id"] in LIVE_ENGINE_NORMAL]
    predictions, seconds = [], {}
    for video in videos:
        started = time.perf_counter()
        rows, status = analyze_video(app, pose, root / video["path"], model_enabled)
        if status != "COMPLETED":
            raise JobError(f"Motor videoyu tamamlayamadı: {video['video_id']}")
        seconds[video["video_id"]] = {"frames": len(rows), "seconds": time.perf_counter() - started}
        predictions.append(alarm_spans(rows))
        print(video["video_id"], seconds[video["video_id"]], len(predictions[-1]), flush=True)
    packed = _packed(videos, predictions)
    staged = [entry for entry, video in zip(packed, videos) if not video.get("presumed_normal")]
    normal = [entry for entry, video in zip(packed, videos) if video.get("presumed_normal")]
    hours = sum(region[1] - region[0] for entry in normal for region in entry["scored"]) / 3600
    alarms = sum(len(entry["predictions"]) for entry in normal)
    result = {
        "measured_at": now(),
        "thresholds": [app.thresholds.warning, app.thresholds.alarm],
        "behave_only": evaluate(staged, F1_LEVEL),
        "long_normal": {
            "videos": list(LIVE_ENGINE_NORMAL),
            "hours": hours,
            "false_alarms": alarms,
            "false_alarms_per_hour": alarms / hours,
            "suggested_review_s": sum(p["end_s"] - p["start_s"] for entry in normal for p in entry["predictions"]),
        },
        "runtime": seconds,
        "predictions": {video["video_id"]: items for video, items in zip(videos, predictions)},
    }
    write_json(root / RESULTS / "live_engine.json", result)
    return {key: result[key] for key in ("thresholds", "behave_only", "long_normal", "runtime")}


def run(config: dict, root: Path) -> dict:
    stage = config.get("stage", "report")
    device = config.get("device", "auto")
    (root / RESULTS).mkdir(parents=True, exist_ok=True)
    if stage == "build":
        return build(root)
    if stage == "development":
        report = run_extraction(root, load(root, "development"), extraction_configs(), device)
        write_json(root / RESULTS / "development_resources.json", report)
        return select(root, device)
    if stage == "test":
        return test(root, device)
    if stage == "live_engine":
        return live_engine(root)
    if stage == "report":
        target = root / RESULTS / "test.json"
        return {"protocol": summary(read_json(root / MANIFEST)), "test_opened": target.is_file()}
    raise ValueError(f"Bilinmeyen uzun video aşaması: {stage}")
