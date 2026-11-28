from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator

from app.incident_analysis.domain.errors import IncidentError


@dataclass
class FrameView:
    frame: Any
    frame_index: int
    time_ms: int
    time_basis: str


class CvVideoCursor:
    """Videoyu kare kare okur. Dosyayı değiştirmez ve tamamını belleğe almaz."""

    def __init__(self, path: Path, stride: int = 1, nominal_fps: float = 25.0) -> None:
        self.path = Path(path)
        self.stride = max(1, int(stride))
        self.nominal_fps = float(nominal_fps if nominal_fps and nominal_fps > 0 else 25.0)

    def __iter__(self) -> Iterator[FrameView]:
        import cv2

        capture = cv2.VideoCapture(str(self.path))
        if not capture.isOpened():
            capture.release()
            capture = cv2.VideoCapture(str(self.path), cv2.CAP_FFMPEG)
        if not capture.isOpened():
            capture.release()
            raise IncidentError(f"Video açılamadı: {self.path.name}")
        index = 0
        previous_pts = -1
        try:
            while True:
                ok, frame = capture.read()
                if not ok or frame is None:
                    break
                raw = float(capture.get(cv2.CAP_PROP_POS_MSEC) or 0.0)
                if index == 0 and raw >= 0 and raw == raw:
                    time_ms = int(round(raw))
                    basis = "pts"
                elif raw == raw and raw > previous_pts:
                    time_ms = int(round(raw))
                    basis = "pts"
                else:
                    time_ms = int(round(index * 1000.0 / self.nominal_fps))
                    basis = "nominal_fps"
                previous_pts = time_ms
                if index % self.stride == 0:
                    yield FrameView(frame=frame, frame_index=index, time_ms=time_ms, time_basis=basis)
                index += 1
        finally:
            capture.release()


def measure_frame(frame: Any, previous_small: Any) -> tuple[float, float | None, float, Any]:
    if frame is None or not hasattr(frame, "shape"):
        return 128.0, None, 0.0, previous_small
    import cv2
    import numpy as np

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    small = cv2.resize(gray, (32, 32), interpolation=cv2.INTER_AREA)
    brightness = float(small.mean())
    blur = float(cv2.Laplacian(small, cv2.CV_64F).var())
    if previous_small is None:
        scene = 0.0
    else:
        scene = float(np.mean(np.abs(small.astype("float32") - previous_small.astype("float32"))) / 255.0)
    return brightness, blur, scene, small


def brightness_prefix(path: Path, nominal_fps: float, max_samples: int = 48) -> tuple[list[float], int]:
    """İlk karelerin ortalama parlaklığı. Dosyanın tamamını okumaz."""
    values: list[float] = []
    times: list[int] = []
    previous = None
    for view in CvVideoCursor(Path(path), stride=1, nominal_fps=nominal_fps):
        brightness, _blur, _scene, previous = measure_frame(view.frame, previous)
        values.append(brightness)
        times.append(view.time_ms)
        if len(values) >= max_samples:
            break
    if len(times) < 2:
        return values, 0
    step = times[1] - times[0]
    if step <= 0:
        step = int(round(1000.0 / max(float(nominal_fps), 1.0)))
    return values, int(step)
