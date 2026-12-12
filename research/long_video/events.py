"""Pencere skorlarından inceleme aralığı çıkarır. Öğrenilen parametre içermez."""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np


@dataclass(frozen=True)
class EventParams:
    enter: float
    exit_ratio: float = 0.7
    smooth_s: float = 3.0
    min_duration_s: float = 2.0
    merge_gap_s: float = 3.0

    def to_dict(self) -> dict:
        return asdict(self)


def timeline(starts: np.ndarray, ends: np.ndarray, scores: np.ndarray, step: float) -> tuple[np.ndarray, np.ndarray]:
    """Örtüşen pencereleri eşit adımlı zaman çizgisine ortalar.

    Hiçbir pencerenin kapsamadığı adım NaN kalır. NaN, olaysız demek değildir.
    """
    if len(starts) == 0:
        return np.zeros(0), np.zeros(0)
    count = int(np.ceil(float(np.max(ends)) / step - 1e-6))
    total = np.zeros(count)
    weight = np.zeros(count)
    for start, end, score in zip(starts, ends, scores):
        if not np.isfinite(score):
            continue
        low = int(np.floor(start / step + 1e-6))
        high = max(low + 1, int(np.ceil(end / step - 1e-6)))
        total[low:high] += score
        weight[low:high] += 1
    values = np.full(count, np.nan)
    seen = weight > 0
    values[seen] = total[seen] / weight[seen]
    return np.arange(count) * step, values


def smooth(values: np.ndarray, width: int) -> np.ndarray:
    """NaN boşluklarını doldurmadan hareketli ortalama alır."""
    if width <= 1 or len(values) == 0:
        return values.copy()
    if width % 2 == 0:
        width += 1
    kernel = np.ones(width)
    valid = np.isfinite(values).astype(float)
    total = np.convolve(np.where(valid > 0, values, 0.0), kernel, mode="full")
    weight = np.convolve(valid, kernel, mode="full")
    half = width // 2
    total, weight = total[half : half + len(values)], weight[half : half + len(values)]
    result = np.full(len(values), np.nan)
    inside = valid > 0
    result[inside] = total[inside] / weight[inside]
    return result


def detect(values: np.ndarray, step: float, params: EventParams, duration_s: float | None = None) -> list[dict]:
    """İki eşikli aralık tespiti. Olay giriş eşiğiyle başlar, çıkış eşiğinde biter."""
    curve = smooth(values, int(round(params.smooth_s / step)))
    leave = params.enter * params.exit_ratio
    spans: list[list[int]] = []
    index = 0
    while index < len(curve):
        if np.isfinite(curve[index]) and curve[index] >= params.enter:
            low = index
            while low > 0 and np.isfinite(curve[low - 1]) and curve[low - 1] >= leave:
                low -= 1
            high = index + 1
            while high < len(curve) and np.isfinite(curve[high]) and curve[high] >= leave:
                high += 1
            if spans and (low - spans[-1][1]) * step <= params.merge_gap_s + 1e-9:
                spans[-1][1] = high
            else:
                spans.append([low, high])
            index = high
        else:
            index += 1
    events = []
    for low, high in spans:
        start, end = low * step, high * step
        if duration_s is not None:
            end = min(end, duration_s)
        if end - start < params.min_duration_s - 1e-9:
            continue
        part = curve[low:high]
        events.append(
            {
                "start_s": round(float(start), 3),
                "end_s": round(float(end), 3),
                "score": round(float(np.nanmax(part)), 6),
                "mean_score": round(float(np.nanmean(part)), 6),
                "peak_s": round(float((low + int(np.nanargmax(part)) + 0.5) * step), 3),
            }
        )
    return events


def uncovered(values: np.ndarray, step: float) -> list[dict]:
    """Analiz edilemeyen aralıklar. İncelemeciye ayrıca gösterilir."""
    gaps = []
    start = None
    for index, value in enumerate(values):
        if not np.isfinite(value):
            start = index if start is None else start
        elif start is not None:
            gaps.append({"start_s": round(start * step, 3), "end_s": round(index * step, 3)})
            start = None
    if start is not None:
        gaps.append({"start_s": round(start * step, 3), "end_s": round(len(values) * step, 3)})
    return gaps


def clock(seconds: float) -> str:
    millis = int(round(max(0.0, seconds) * 1000))
    hours, rest = divmod(millis, 3_600_000)
    minutes, rest = divmod(rest, 60_000)
    secs, millis = divmod(rest, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"
