from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from research.experiments.devices import decide_device
from research.experiments.environment import collect_environment
from research.experiments.guard import require_live_defaults
from research.experiments.hashing import sha256_file
from research.experiments.pose_bench import _finish, _payload
from research.experiments.seeds import apply_seeds
from research.experiments.stats import latency_block
from research.experiments.store import create_run_directory


def run_pipeline_benchmark(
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
    if repeats is not None:
        config = dict(config)
        config["repeats"] = int(repeats)
    identifier, folder = create_run_directory(results_root)
    logs = [f"experiment_id={identifier}", "benchmark=pipeline", "ui_render_included=false"]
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
        _finish(folder, payload, environment, {"status": "MISSING_INPUT", "reason": missing, "ui_render_included": False}, [], logs, "Girdi eksik. Ölçüm yok.\n")
        return folder
    payload["model_sha256"] = sha256_file(model_path)
    payload["video_sha256"] = sha256_file(video_path)
    if decision.status == "NOT_RUN":
        logs.append(decision.message)
        _finish(
            folder,
            payload,
            environment,
            {
                "status": "NOT_RUN",
                "device_requested": "cuda",
                "device_used": None,
                "ui_render_included": False,
                "reason": decision.message,
            },
            [],
            logs,
            "GPU ölçümü NOT_RUN. Sayı yazılmadı.\n",
        )
        return folder
    try:
        require_live_defaults(config)
    except Exception as exc:
        logs.append(str(exc))
        _finish(folder, payload, environment, {"status": "REJECTED_CONFIG", "reason": str(exc), "ui_render_included": False}, [], logs, "Yapılandırma canlı ayarla uyuşmuyor.\n")
        return folder
    payload["seeds"] = apply_seeds(int(config["seed"]), bool(config.get("deterministic", True)))
    try:
        metrics, rows, run_logs = _measure(config, model_path, video_path, decision.device_used or "cpu", repo_root, precision)
    except Exception as exc:
        logs.append(str(exc))
        _finish(folder, payload, environment, {"status": "FAILED", "reason": str(exc), "ui_render_included": False}, [], logs, "Ölçüm hata verdi. Sayı uydurulmadı.\n")
        return folder
    logs.extend(run_logs)
    metrics["status"] = "COMPLETED" if metrics["measured_frames"] else "INSUFFICIENT_FRAMES"
    metrics["precision"] = precision
    metrics["device_requested"] = decision.requested
    metrics["device_used"] = decision.device_used
    _finish(folder, payload, environment, metrics, rows, logs, _summary(identifier, metrics))
    return folder


def _measure(
    config: dict[str, Any],
    model_path: Path,
    video_path: Path,
    device: str,
    repo_root: Path,
    precision: str,
) -> tuple[dict[str, Any], list[dict[str, Any]], list[str]]:
    import cv2
    import numpy as np
    import psutil
    from ultralytics.utils import SETTINGS

    SETTINGS.update({"sync": False})
    from app.analytics.aggression_analyzer import AggressionAnalyzer
    from app.analytics.inactivity_analyzer import InactivityAnalyzer
    from app.analytics.interaction_analyzer import InteractionAnalyzer
    from app.analytics.movement_analyzer import MovementAnalyzer
    from app.analytics.posture_analyzer import PostureAnalyzer
    from app.config import AppConfig
    from app.detection.pose_detector import PoseDetector
    from app.pipeline import Pipeline
    from app.risk.fight_risk_engine import FightRiskEngine
    from app.tracking.tracker import CentroidTracker

    app = AppConfig()
    process = psutil.Process()
    rss_peak = process.memory_info().rss
    load_started = time.perf_counter()
    pose = PoseDetector(
        model_name=str(model_path),
        conf=app.detector.conf,
        iou=app.detector.iou,
        imgsz=app.detector.imgsz,
        device=device,
    )
    blank = np.zeros((int(config["pipeline_resize"][1]), int(config["pipeline_resize"][0]), 3), dtype=np.uint8)
    pose.detect(blank)
    if precision == "fp16":
        if device != "cuda":
            raise RuntimeError("FP16 bu ölçümde yalnızca CUDA için kullanılır.")
        pose.model.predictor.model.half()
        pose.model.predictor.model.fp16 = True
    model_load_s = time.perf_counter() - load_started
    weights = repo_root / "project" / "models" / "fight_mobilenetv3_small.pth"
    fight_model_enabled = weights.is_file()
    logs = [
        f"model_load_s={model_load_s:.6f}",
        f"fight_classifier_invoked={fight_model_enabled}",
        "ui_render_included=false",
        "disk_event_log_included=false",
    ]
    warmup = int(config["warmup_frames"])
    stride = int(config["frame_stride"])
    rows: list[dict[str, Any]] = []
    repeats = []
    buckets = ("decode_ms", "preprocess_ms", "inference_ms", "tracking_ms", "features_ms", "risk_ms", "event_ms", "total_ms")
    for repeat in range(int(config["repeats"])):
        tracker = CentroidTracker(app.tracking.max_distance_px, app.tracking.max_age_frames, app.tracking.min_hits)
        movement = MovementAnalyzer(app.features.movement_window)
        interaction = InteractionAnalyzer(app.features.interaction_distance_px, app.features.clustering_distance_px)
        inactivity = InactivityAnalyzer(app.features.inactivity_seconds)
        posture = PostureAnalyzer(app.features.collapse_angle_threshold)
        aggression = AggressionAnalyzer(app.features.self_harm_head_radius_px)
        engine = FightRiskEngine(
            {
                "movement": app.fight_weights.movement,
                "agitation": app.fight_weights.agitation,
                "interaction": app.fight_weights.interaction,
                "clustering": app.fight_weights.clustering,
                "scene_motion": app.fight_weights.scene_motion,
                "bonus_fast_close_and_agitated": app.fight_weights.bonus_fast_close_and_agitated,
                "fight_model": app.fight_weights.fight_model,
            },
            warning_thr=app.thresholds.warning,
            alarm_thr=app.thresholds.alarm,
        )
        gray = _Gray()
        prev_centers: dict[int, tuple[float, float]] = {}
        prev_kpts: dict[int, tuple[Any, Any]] = {}
        capture = cv2.VideoCapture(str(video_path))
        if not capture.isOpened():
            capture.release()
            raise RuntimeError(f"Video açılamadı: {video_path}")
        fps = float(capture.get(cv2.CAP_PROP_FPS) or 0.0)
        if fps <= 1e-3 or fps != fps:
            fps = float(app.clip.fps_fallback)
        index = 0
        seen = 0
        failed = 0
        series = {key: [] for key in buckets}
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
            values = {key: None for key in buckets}
            failed_flag = 0
            try:
                pre_started = time.perf_counter()
                resized = Pipeline._resize_letterbox(None, frame, app.resize_to)
                values["preprocess_ms"] = (time.perf_counter() - pre_started) * 1000.0
                infer_started = time.perf_counter()
                detections = pose.detect(resized)
                values["inference_ms"] = (time.perf_counter() - infer_started) * 1000.0
                track_started = time.perf_counter()
                tracks = tracker.update(Pipeline._detections_from_pose(None, detections))
                values["tracking_ms"] = (time.perf_counter() - track_started) * 1000.0
                feat_started = time.perf_counter()
                centers = {track.track_id: track.center for track in tracks}
                features = interaction.compute_tracked(centers, prev_centers)
                prev_centers = centers
                scene = Pipeline._scene_motion_score(gray, resized)
                movement_scores = []
                agitation_scores = []
                for track in tracks:
                    movement_scores.append(movement.compute(track.history_centers).movement_score)
                    previous = prev_kpts.get(track.track_id)
                    agitation = aggression.compute(
                        track.keypoints_xy,
                        track.keypoints_conf,
                        previous[0] if previous else None,
                        previous[1] if previous else None,
                    )
                    agitation_scores.append(agitation.pose_agitation_score)
                    inactivity.compute(track.history_centers, fps=fps)
                    posture.compute(track.xyxy, track.keypoints_xy, track.keypoints_conf)
                    if track.keypoints_xy is not None and track.keypoints_conf is not None:
                        prev_kpts[track.track_id] = (track.keypoints_xy.copy(), track.keypoints_conf.copy())
                movement_score = float(max(movement_scores) if movement_scores else 0.0)
                agitation_score = float(max(agitation_scores) if agitation_scores else 0.0)
                values["features_ms"] = (time.perf_counter() - feat_started) * 1000.0
                risk_started = time.perf_counter()
                bonus = ((features.interaction_score > 35.0) and (agitation_score > 55.0)) or (
                    (movement_score > 70.0) and (agitation_score > 55.0)
                )
                result = engine.compute(
                    movement_score,
                    agitation_score,
                    features.interaction_score,
                    features.clustering_score,
                    scene,
                    0.0,
                    bonus,
                    features.active_interactions,
                )
                level = result.level
                risk_score = result.risk_score
                if len(tracks) >= 2 and not fight_model_enabled:
                    signals = 0
                    if float(features.interaction_score) >= float(app.fight_direct_warning_interaction_thr):
                        signals += 1
                    if float(agitation_score) >= float(app.fight_direct_warning_agitation_thr):
                        signals += 1
                    if float(movement_score) >= float(app.fight_direct_warning_movement_thr):
                        signals += 1
                    if float(features.clustering_score) >= float(app.fight_direct_warning_clustering_thr):
                        signals += 1
                    if level != "ALARM" and signals >= int(app.fight_direct_min_signals_alarm):
                        level = "ALARM"
                        risk_score = max(float(risk_score), float(engine.alarm_thr))
                    elif level == "NORMAL" and signals >= int(app.fight_direct_min_signals_warning):
                        level = "UYARI"
                        risk_score = max(float(risk_score), float(engine.warning_thr))
                values["risk_ms"] = (time.perf_counter() - risk_started) * 1000.0
                event_started = time.perf_counter()
                event = {
                    "mode": app.mode,
                    "risk_score": float(risk_score),
                    "level": level,
                    "person_count": len(tracks),
                    "main_reason": result.main_reason,
                }
                values["event_ms"] = (time.perf_counter() - event_started) * 1000.0
                del event
                values["decode_ms"] = decode
                values["total_ms"] = sum(float(values[key]) for key in buckets if key != "total_ms")
            except Exception as exc:
                failed += 1
                failed_flag = 1
                logs.append(f"repeat={repeat} frame={index} hata={exc}")
            row = {"repeat": repeat, "frame_index": index, "measured": int(measured and failed_flag == 0), "failed": failed_flag}
            row.update(values)
            rows.append(row)
            if measured and failed_flag == 0:
                for key in buckets:
                    series[key].append(float(values[key]))
            rss_peak = max(rss_peak, process.memory_info().rss)
            seen += 1
            index += 1
        capture.release()
        repeats.append(
            {
                "repeat": repeat,
                "failed_frames": failed,
                "measured_frames": len(series["inference_ms"]),
                "decode": latency_block(series["decode_ms"]),
                "preprocess": latency_block(series["preprocess_ms"]),
                "inference": latency_block(series["inference_ms"]),
                "tracking": latency_block(series["tracking_ms"]),
                "features": latency_block(series["features_ms"]),
                "risk": latency_block(series["risk_ms"]),
                "event_output": latency_block(series["event_ms"]),
                "total": latency_block(series["total_ms"]),
                "mean_fps": (1000.0 * len(series["total_ms"]) / sum(series["total_ms"])) if series["total_ms"] else None,
            }
        )
    metrics = {
        "benchmark": "pipeline",
        "model_load_s": model_load_s,
        "warmup_excluded": True,
        "ui_render_included": False,
        "disk_event_log_included": False,
        "fight_classifier_invoked": fight_model_enabled,
        "inference_scope": "PoseDetector.detect. Ultralytics ön işlem ve NMS bu sürenin içindedir. Ayrı pose ölçümü değildir.",
        "measured_frames": sum(item["measured_frames"] for item in repeats),
        "failed_frames": sum(item["failed_frames"] for item in repeats),
        "repeats": repeats,
        "rss_peak_bytes": int(rss_peak),
        "gpu_memory": _gpu_memory(device),
    }
    return metrics, rows, logs


class _Gray:
    _prev_gray = None


def _gpu_memory(device: str) -> dict[str, Any]:
    if device != "cuda":
        return {"status": "NOT_RUN", "bytes": None}
    import torch

    return {"status": "MEASURED", "max_allocated_bytes": int(torch.cuda.max_memory_allocated())}


def _summary(identifier: str, metrics: dict[str, Any]) -> str:
    lines = [
        f"# Hat ölçümü {identifier}",
        "",
        f"Durum: {metrics.get('status')}",
        "OpenCV penceresi, Tkinter ve disk olay kaydı bu süreye dahil değildir.",
        metrics.get("inference_scope", ""),
        "",
    ]
    for item in metrics.get("repeats") or []:
        lines.append(
            f"Tekrar {item['repeat']}: ölçülen kare {item['measured_frames']}, "
            f"toplam ortalama {item['total']['mean_ms']} ms, FPS {item['mean_fps']}."
        )
    lines.append("")
    return "\n".join(lines)
