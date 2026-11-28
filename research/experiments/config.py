from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class ConfigError(ValueError):
    pass


REQUIRED = (
    "experiment_name",
    "model_name",
    "model_path",
    "device",
    "input_resolution",
    "confidence_threshold",
    "iou_threshold",
    "frame_stride",
    "seed",
    "warmup_frames",
    "repeats",
    "mode",
    "risk_thresholds",
    "pipeline_resize",
)


def load_config(path: Path) -> dict[str, Any]:
    path = Path(path)
    if not path.is_file():
        raise ConfigError(f"Yapılandırma dosyası yok: {path}")
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() in {".yaml", ".yml"}:
        try:
            import yaml
        except ImportError as exc:
            raise ConfigError("YAML için PyYAML yok. JSON kullanın.") from exc
        data = yaml.safe_load(text)
    else:
        data = json.loads(text)
    if not isinstance(data, dict):
        raise ConfigError("Yapılandırma bir nesne olmalıdır.")
    validate_config(data)
    return data


def validate_config(data: dict[str, Any]) -> None:
    missing = [key for key in REQUIRED if key not in data]
    if missing:
        raise ConfigError("Eksik alanlar: " + ", ".join(missing))
    if str(data["device"]).lower() not in {"cpu", "cuda"}:
        raise ConfigError("device cpu veya cuda olmalıdır.")
    if str(data["mode"]).upper() not in {"FIGHT", "MONITORING"}:
        raise ConfigError("mode FIGHT veya MONITORING olmalıdır.")
    thresholds = data["risk_thresholds"]
    if not isinstance(thresholds, dict) or "warning" not in thresholds or "alarm" not in thresholds:
        raise ConfigError("risk_thresholds.warning ve alarm zorunludur.")
    resize = data["pipeline_resize"]
    if not isinstance(resize, list) or len(resize) != 2:
        raise ConfigError("pipeline_resize [genişlik, yükseklik] olmalıdır.")
    for key in ("input_resolution", "frame_stride", "seed", "warmup_frames", "repeats"):
        if int(data[key]) < 0:
            raise ConfigError(f"{key} negatif olamaz.")
    if int(data["frame_stride"]) < 1:
        raise ConfigError("frame_stride en az 1 olmalıdır.")
    if int(data["repeats"]) < 1:
        raise ConfigError("repeats en az 1 olmalıdır.")
    if float(data["confidence_threshold"]) < 0 or float(data["iou_threshold"]) < 0:
        raise ConfigError("confidence ve iou negatif olamaz.")
