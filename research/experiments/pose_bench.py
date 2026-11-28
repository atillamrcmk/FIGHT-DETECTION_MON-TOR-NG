from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from research.experiments.devices import decide_device
from research.experiments.environment import collect_environment
from research.experiments.guard import require_live_defaults
from research.experiments.hashing import sha256_file
from research.experiments.publish import publish_run
from research.experiments.seeds import apply_seeds
from research.experiments.stats import latency_block
from research.experiments.store import create_run_directory


def run_pose_benchmark(
    config: dict[str, Any],
    *,
    repo_root: Path,
    video_path: Path,
    results_root: Path,
    device: str | None = None,
    precision: str = "fp32",
    repeats: int | None = None,
) -> Path:
    requested = str(device or config["device"]).lower()
    precision = str(precision or "fp32").lower()
    if precision not in {"fp32", "fp16"}:
        raise ValueError("precision fp32 veya fp16 olmalıdır.")
    if repeats is not None:
        config = dict(config)
        config["repeats"] = int(repeats)
    identifier, folder = create_run_directory(results_root)
    logs = [f"experiment_id={identifier}", "benchmark=pose"]
    model_path = (repo_root / str(config["model_path"])).resolve()
    video_path = Path(video_path)
    decision = decide_device(requested)
    environment = collect_environment(repo_root)
    payload = _payload(config, identifier, model_path, video_path, decision.requested)
    payload["precision"] = precision
    if not model_path.is_file() or not video_path.is_file():
        missing = []
        if not model_path.is_file():
            missing.append(f"model yok: {model_path}")
        if not video_path.is_file():
            missing.append(f"video yok: {video_path}")
        logs.extend(missing)
        _finish(folder, payload, environment, {"status": "MISSING_INPUT", "reason": missing}, [], logs, "Girdi eksik. Ölçüm yok.\n")
        return folder
    payload["model_sha256"] = sha256_file(model_path)
    payload["video_sha256"] = sha256_file(video_path)
    if decision.status == "NOT_RUN":
        logs.append(decision.message)
        _finish(
            folder,
            payload,
            environment,
            {"status": "NOT_RUN", "device_requested": "cuda", "device_used": None, "reason": decision.message},
            [],
            logs,
            "GPU ölçümü NOT_RUN. Sayı yazılmadı.\n",
        )
        return folder
    try:
        require_live_defaults(config)
    except Exception as exc:
        logs.append(str(exc))
        _finish(folder, payload, environment, {"status": "REJECTED_CONFIG", "reason": str(exc)}, [], logs, "Yapılandırma canlı ayarla uyuşmuyor. Ölçüm yok.\n")
        return folder
    seed_report = apply_seeds(int(config["seed"]), bool(config.get("deterministic", True)))
    payload["seeds"] = seed_report
    logs.append(f"device={decision.device_used}")
    try:
        metrics, rows, run_logs = _measure(config, model_path, video_path, decision.device_used or "cpu", precision)
    except Exception as exc:
        logs.append(str(exc))
        _finish(folder, payload, environment, {"status": "FAILED", "reason": str(exc)}, [], logs, "Ölçüm hata verdi. Sayı uydurulmadı.\n")
        return folder
    logs.extend(run_logs)
    metrics["status"] = "COMPLETED" if metrics["measured_frames"] else "INSUFFICIENT_FRAMES"
    metrics["precision"] = precision
    metrics["device_requested"] = decision.requested
    metrics["device_used"] = decision.device_used
    metrics["ui_render_included"] = False
    if decision.device_used != "cuda":
        metrics["gpu_memory"] = {"status": "NOT_RUN", "bytes": None}
    _finish(folder, payload, environment, metrics, rows, logs, _summary(identifier, metrics))
    return folder


def _measure(config: dict[str, Any], model_path: Path, video_path: Path, device: str, precision: str) -> tuple[dict[str, Any], list[dict[str, Any]], list[str]]:
    import cv2
    import psutil
    import torch
    from ultralytics.utils import SETTINGS

    SETTINGS.update({"sync": False})
    from ultralytics import YOLO

    process = psutil.Process()
    rss_peak = process.memory_info().rss
    load_started = time.perf_counter()
    model = YOLO(str(model_path))
    blank = __import__("numpy").zeros((int(config["pipeline_resize"][1]), int(config["pipeline_resize"][0]), 3), dtype="uint8")
    model.predict(
        source=blank,
        imgsz=int(config["input_resolution"]),
        conf=float(config["confidence_threshold"]),
        iou=float(config["iou_threshold"]),
        device=device,
        verbose=False,
    )
    predictor = model.predictor
    if precision == "fp16":
        if device != "cuda":
            raise RuntimeError("FP16 bu ölçümde yalnızca CUDA için kullanılır.")
        predictor.model.half()
        predictor.model.fp16 = True
    model_load_s = time.perf_counter() - load_started
    use_cuda = device == "cuda"
    if use_cuda:
        torch.cuda.reset_peak_memory_stats()
    rows: list[dict[str, Any]] = []
    repeats = []
    logs = [f"model_load_s={model_load_s:.6f}"]
    warmup = int(config["warmup_frames"])
    stride = int(config["frame_stride"])
    for repeat in range(int(config["repeats"])):
        capture = cv2.VideoCapture(str(video_path))
        if not capture.isOpened():
            capture.release()
            raise RuntimeError(f"Video açılamadı: {video_path}")
        index = 0
        seen = 0
        failed = 0
        decode_ms: list[float] = []
        preprocess_ms: list[float] = []
        inference_ms: list[float] = []
        postprocess_ms: list[float] = []
        total_ms: list[float] = []
        while True:
            started = time.perf_counter()
            ok, frame = capture.read()
            decode = (time.perf_counter() - started) * 1000.0
            if not ok or frame is None:
                break
            if index % stride != 0:
                index += 1
                continue
            measured = seen >= warmup
            letter_ms = model_pre_ms = pre_ms = infer_ms = post_ms = total = None
            failed_flag = 0
            try:
                letter_started = time.perf_counter()
                resized = _letterbox(frame, tuple(int(v) for v in config["pipeline_resize"]))
                letter_ms = (time.perf_counter() - letter_started) * 1000.0
                if use_cuda:
                    torch.cuda.synchronize()
                pre_started = time.perf_counter()
                tensor = predictor.preprocess([resized])
                if use_cuda:
                    torch.cuda.synchronize()
                model_pre_ms = (time.perf_counter() - pre_started) * 1000.0
                preds, infer_ms = _inference(predictor, tensor, use_cuda)
                if use_cuda:
                    torch.cuda.synchronize()
                post_started = time.perf_counter()
                predictor.postprocess(preds, tensor, [resized])
                if use_cuda:
                    torch.cuda.synchronize()
                post_ms = (time.perf_counter() - post_started) * 1000.0
                pre_ms = letter_ms + model_pre_ms
                total = decode + pre_ms + infer_ms + post_ms
                failed_flag = 0
            except Exception as exc:
                failed += 1
                failed_flag = 1
                logs.append(f"repeat={repeat} frame={index} hata={exc}")
            row = {
                "repeat": repeat,
                "frame_index": index,
                "measured": int(measured and failed_flag == 0),
                "failed": failed_flag,
                "decode_ms": decode if failed_flag == 0 else None,
                "preprocess_ms": pre_ms,
                "inference_ms": infer_ms,
                "postprocess_ms": post_ms,
                "total_ms": total,
                "letterbox_ms": letter_ms,
                "model_preprocess_ms": model_pre_ms,
            }
            rows.append(row)
            if measured and failed_flag == 0:
                decode_ms.append(float(decode))
                preprocess_ms.append(float(pre_ms))
                inference_ms.append(float(infer_ms))
                postprocess_ms.append(float(post_ms))
                total_ms.append(float(total))
            rss_peak = max(rss_peak, process.memory_info().rss)
            seen += 1
            index += 1
        capture.release()
        repeats.append(
            {
                "repeat": repeat,
                "warmup_frames": warmup,
                "failed_frames": failed,
                "measured_frames": len(inference_ms),
                "decode": latency_block(decode_ms),
                "preprocess": latency_block(preprocess_ms),
                "inference": latency_block(inference_ms),
                "postprocess": latency_block(postprocess_ms),
                "total": latency_block(total_ms),
                "mean_fps": (1000.0 * len(total_ms) / sum(total_ms)) if total_ms else None,
            }
        )
    gpu_memory: dict[str, Any]
    if use_cuda:
        gpu_memory = {"status": "MEASURED", "max_allocated_bytes": int(torch.cuda.max_memory_allocated())}
    else:
        gpu_memory = {"status": "NOT_RUN", "bytes": None}
    measured_frames = sum(item["measured_frames"] for item in repeats)
    metrics = {
        "benchmark": "pose",
        "model_load_s": model_load_s,
        "warmup_excluded": True,
        "model_load_excluded_from_latency": True,
        "ui_render_included": False,
        "measured_frames": measured_frames,
        "failed_frames": sum(item["failed_frames"] for item in repeats),
        "repeats": repeats,
        "rss_peak_bytes": int(rss_peak),
        "gpu_memory": gpu_memory,
        "stage_note": "decode video okuma, preprocess letterbox artı model ön işlemesi, inference ileri geçiş, postprocess NMS ve nokta ölçekleme.",
    }
    return metrics, rows, logs


def _inference(predictor: Any, tensor: Any, use_cuda: bool) -> tuple[Any, float]:
    import torch

    if use_cuda:
        start = torch.cuda.Event(enable_timing=True)
        end = torch.cuda.Event(enable_timing=True)
        start.record()
        predictions = predictor.inference(tensor)
        end.record()
        torch.cuda.synchronize()
        return predictions, float(start.elapsed_time(end))
    started = time.perf_counter()
    predictions = predictor.inference(tensor)
    return predictions, (time.perf_counter() - started) * 1000.0


def _letterbox(frame: Any, size_wh: tuple[int, int]) -> Any:
    from app.pipeline import Pipeline

    return Pipeline._resize_letterbox(None, frame, size_wh)


def _payload(config: dict[str, Any], identifier: str, model_path: Path, video_path: Path, device: str) -> dict[str, Any]:
    copied = dict(config)
    copied["experiment_id"] = identifier
    copied["device"] = device
    copied["model_path_resolved"] = str(model_path)
    copied["video_path"] = str(video_path)
    copied["model_sha256"] = None
    copied["video_sha256"] = None
    return copied


def _finish(folder: Path, payload: dict[str, Any], environment: dict[str, Any], metrics: dict[str, Any], rows: list[dict], logs: list[str], summary: str) -> None:
    publish_run(folder, payload, environment, metrics, rows, logs, summary)


def _summary(identifier: str, metrics: dict[str, Any]) -> str:
    lines = [
        f"# Pose ölçümü {identifier}",
        "",
        f"Durum: {metrics.get('status')}",
        "Arayüz çizimi dahil değildir.",
        "Model yükleme ve ısınma kareleri gecikme ortalamasına girmez.",
        "",
    ]
    for item in metrics.get("repeats") or []:
        infer = item["inference"]
        lines.append(
            f"Tekrar {item['repeat']}: ölçülen kare {item['measured_frames']}, "
            f"çıkarım ortalama {infer['mean_ms']} ms, medyan {infer['median_ms']} ms, "
            f"p95 {infer['p95_ms']} ms, FPS {item['mean_fps']}."
        )
    gpu = metrics.get("gpu_memory") or {}
    lines.append(f"GPU bellek durumu: {gpu.get('status')}.")
    lines.append("")
    return "\n".join(lines)
