from __future__ import annotations

from pathlib import Path


class DatasetQualityAnalyzer:
    def analyze(self, path: Path, samples: int = 12) -> dict:
        return quality_sample(path, samples=samples)


def quality_sample(path: Path, samples: int = 12) -> dict:
    """Kalite göstergesi. Doğruluk yüzdesi değildir."""
    import cv2

    capture = cv2.VideoCapture(str(path))
    if not capture.isOpened():
        capture.release()
        return {"error": "Video açılamadı.", "broken_frame_ratio": None}
    total = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    indexes = _indexes(total, samples)
    brightness = []
    contrast = []
    blur = []
    broken = 0
    seen = 0
    for index in indexes:
        capture.set(cv2.CAP_PROP_POS_FRAMES, index)
        ok, frame = capture.read()
        seen += 1
        if not ok or frame is None:
            broken += 1
            continue
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        small = cv2.resize(gray, (320, max(1, int(gray.shape[0] * 320 / gray.shape[1]))), interpolation=cv2.INTER_AREA)
        brightness.append(float(small.mean()))
        contrast.append(float(small.std()))
        blur.append(float(cv2.Laplacian(small, cv2.CV_64F).var()))
    capture.release()
    return {
        "brightness_mean": _mean(brightness),
        "contrast_mean": _mean(contrast),
        "blur_laplacian_mean": _mean(blur),
        "sampled_frames": seen,
        "broken_frame_ratio": (broken / seen) if seen else None,
        "note": "Parlaklık, kontrast ve bulanıklık 320 piksel genişliğe indirilmiş örnek karelerden hesaplanır. Doğruluk yüzdesi değildir.",
    }


def _indexes(total: int, samples: int) -> list[int]:
    if total <= 0:
        return [0]
    count = min(samples, total)
    if count == 1:
        return [0]
    return [int(round(i * (total - 1) / (count - 1))) for i in range(count)]


def _mean(values: list[float]) -> float | None:
    if not values:
        return None
    return sum(values) / len(values)
