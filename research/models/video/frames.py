"""İzinli videolardan sabit sayıda kare okur. Yeni olay üretmez."""

from __future__ import annotations

import time
from pathlib import Path

import cv2
import numpy as np


def sample_indices(frame_count: int, count: int) -> list[int]:
    if frame_count <= 0:
        raise RuntimeError("Video kare sayısı yok.")
    if frame_count == 1:
        return [0] * count
    return [int(round(i * (frame_count - 1) / (count - 1))) for i in range(count)]


def read_clip(path: Path, count: int) -> tuple[list[np.ndarray], dict]:
    started = time.perf_counter()
    capture = cv2.VideoCapture(str(path))
    if not capture.isOpened():
        raise RuntimeError(f"Video açılmadı: {path}")
    frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    # Kısa kliplerde kare atlamak anahtar kare çözümlemesinden yavaştır.
    if 0 < frame_count <= 400:
        sequential = []
        while True:
            ok, frame = capture.read()
            if not ok or frame is None:
                break
            sequential.append(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        capture.release()
        if not sequential:
            raise RuntimeError(f"Kare okunamadı: {path}")
        frames = [sequential[index] for index in sample_indices(len(sequential), count)]
        return frames, {
            "decode_seconds": time.perf_counter() - started,
            "frame_count": len(sequential),
            "sampled": len(frames),
            "seek_failures": 0,
        }
    indexes = sample_indices(max(frame_count, 1), count)
    frames: list[np.ndarray] = []
    failed = 0
    for index in indexes:
        capture.set(cv2.CAP_PROP_POS_FRAMES, index)
        ok, frame = capture.read()
        if not ok or frame is None:
            failed += 1
            continue
        frames.append(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    if len(frames) != count:
        capture.set(cv2.CAP_PROP_POS_FRAMES, 0)
        sequential = []
        while True:
            ok, frame = capture.read()
            if not ok or frame is None:
                break
            sequential.append(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        if not sequential:
            capture.release()
            raise RuntimeError(f"Kare okunamadı: {path}")
        frames = [sequential[index] for index in sample_indices(len(sequential), count)]
        frame_count = len(sequential)
    capture.release()
    elapsed = time.perf_counter() - started
    return frames, {
        "decode_seconds": elapsed,
        "frame_count": frame_count,
        "sampled": len(frames),
        "seek_failures": failed,
    }
