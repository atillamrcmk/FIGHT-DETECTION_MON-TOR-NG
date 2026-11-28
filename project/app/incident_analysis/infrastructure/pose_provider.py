from __future__ import annotations

import hashlib
from pathlib import Path

from app.incident_analysis.domain.errors import IncidentError, ModelMissing


def resolve_device(choice: str) -> str:
    key = (choice or "cpu").strip().lower()
    if key == "cpu":
        return "cpu"
    if key in {"cuda", "gpu"}:
        try:
            import torch
        except ImportError as exc:
            raise IncidentError("GPU seçildi ancak torch kurulu değil. CPU'ya geçilmedi.") from exc
        if not torch.cuda.is_available():
            raise IncidentError("GPU seçildi ancak CUDA kullanılabilir değil. CPU'ya geçilmedi.")
        return "cuda"
    raise IncidentError(f"Bilinmeyen cihaz: {choice}")


class YoloPoseProvider:
    def __init__(self, model_path: Path, device: str = "cpu", conf: float = 0.25, iou: float = 0.45, imgsz: int = 640) -> None:
        path = Path(model_path)
        if not path.is_file():
            raise ModelMissing(
                "Pose modeli bulunamadı. Otomatik indirme kapalı. Beklenen dosya: " + str(path)
            )
        from app.detection.pose_detector import PoseDetector

        self._detector = PoseDetector(
            model_name=str(path.resolve()),
            conf=conf,
            iou=iou,
            imgsz=imgsz,
            device=device,
        )
        digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
        self.model_id = f"{path.name}:{digest}"

    def detect(self, frame_bgr):
        return self._detector.detect(frame_bgr)

    def close(self) -> None:
        return None
