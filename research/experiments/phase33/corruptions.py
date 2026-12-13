"""Eğitim artırımı. Merkez kapanması burada üretilmez. Orijinal video yazılmaz."""

from __future__ import annotations

import numpy as np


def frame_drop(frames: list[np.ndarray]) -> list[np.ndarray]:
    kept = frames[::2] or frames
    stretched = []
    for frame in kept:
        stretched.extend([frame, frame])
    return stretched[: len(frames)]


def random_erasing(frame: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    image = frame.copy()
    height, width = image.shape[:2]
    area = int(0.2 * height * width)
    side = max(1, int(np.sqrt(area)))
    top = int(rng.integers(0, max(height - side, 1)))
    left = int(rng.integers(0, max(width - side, 1)))
    image[top : top + side, left : left + side] = 0
    return image


def apply_frame(frame: np.ndarray, kind: str, rng: np.random.Generator) -> np.ndarray:
    if kind == "clean":
        return frame
    if kind == "low_light":
        return np.clip(frame.astype(np.float32) * 0.4, 0, 255).astype(np.uint8)
    if kind == "contrast":
        mean = float(frame.mean())
        return np.clip((frame.astype(np.float32) - mean) * 0.6 + mean, 0, 255).astype(np.uint8)
    if kind == "jpeg":
        import cv2

        ok, encoded = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 20])
        return cv2.imdecode(encoded, cv2.IMREAD_COLOR) if ok else frame
    if kind == "gaussian_blur":
        import cv2

        return cv2.GaussianBlur(frame, (11, 11), 0)
    if kind == "resolution":
        import cv2

        small = cv2.resize(frame, (160, 90), interpolation=cv2.INTER_AREA)
        return cv2.resize(small, (frame.shape[1], frame.shape[0]), interpolation=cv2.INTER_LINEAR)
    if kind == "random_erasing":
        return random_erasing(frame, rng)
    raise ValueError(kind)


def apply_clip(frames: list[np.ndarray], kind: str, seed: int) -> list[np.ndarray]:
    if kind == "frame_drop":
        return frame_drop(frames)
    rng = np.random.default_rng(seed)
    return [apply_frame(frame, kind, rng) for frame in frames]


TRAIN_KINDS = (
    "clean",
    "low_light",
    "contrast",
    "jpeg",
    "gaussian_blur",
    "resolution",
    "frame_drop",
    "random_erasing",
)


def eligible(clean_ba: float, baseline_clean_ba: float, gain: float) -> bool:
    return clean_ba + 0.01 >= baseline_clean_ba and gain >= 0.02
