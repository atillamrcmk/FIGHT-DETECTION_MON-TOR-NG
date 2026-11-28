from __future__ import annotations

from typing import Any

from research.experiments.config import ConfigError


def mismatches_against_app(config: dict[str, Any]) -> list[str]:
    """Canlı AppConfig ile deney dosyasını karşılaştırır. Eşikleri değiştirmez."""
    from app.config import AppConfig

    app = AppConfig()
    found: list[str] = []
    if str(config["model_name"]) not in {app.detector.model_name, "yolov8n-pose", "yolov8n-pose.pt"}:
        found.append("model_name")
    if int(config["input_resolution"]) != int(app.detector.imgsz):
        found.append("input_resolution")
    if float(config["confidence_threshold"]) != float(app.detector.conf):
        found.append("confidence_threshold")
    if float(config["iou_threshold"]) != float(app.detector.iou):
        found.append("iou_threshold")
    if [int(v) for v in config["pipeline_resize"]] != [int(app.resize_to[0]), int(app.resize_to[1])]:
        found.append("pipeline_resize")
    if float(config["risk_thresholds"]["warning"]) != float(app.thresholds.warning):
        found.append("warning")
    if float(config["risk_thresholds"]["alarm"]) != float(app.thresholds.alarm):
        found.append("alarm")
    weights = config.get("fight_weights") or {}
    for name in ("movement", "agitation", "interaction", "clustering", "scene_motion", "fight_model"):
        if name in weights and float(weights[name]) != float(getattr(app.fight_weights, name)):
            found.append(f"fight_weights.{name}")
    return found


def require_live_defaults(config: dict[str, Any]) -> None:
    found = mismatches_against_app(config)
    if found:
        raise ConfigError("Yapılandırma canlı AppConfig ile aynı değil: " + ", ".join(found))
