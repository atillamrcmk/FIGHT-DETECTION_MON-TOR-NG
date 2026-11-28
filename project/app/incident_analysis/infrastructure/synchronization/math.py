from __future__ import annotations

import math
from datetime import datetime


def offset_from_marks(reference_time_ms: int, other_time_ms: int, reference_offset_ms: int) -> int:
    """Diğer kaynağın ofseti. Sonuç onaylanmadan ortak saat sayılmaz."""

    return int(reference_time_ms + reference_offset_ms - other_time_ms)


def offset_from_start_times(reference_start: datetime, other_start: datetime) -> int:
    return int(round((reference_start - other_start).total_seconds() * 1000.0))


def frame_from_nominal_fps(time_ms: int, fps: float, frame_count: int) -> int:
    if fps <= 0 or frame_count <= 0:
        raise ValueError("Nominal FPS veya kare sayısı yok.")
    index = int(round(time_ms * fps / 1000.0))
    return max(0, min(frame_count - 1, index))


def source_time_to_incident(source_ms: int, offset_ms: int) -> int:
    return int(source_ms + offset_ms)


def incident_time_to_source(incident_ms: int, offset_ms: int) -> int:
    return int(incident_ms - offset_ms)


def drift_ms(index: list[tuple[int, int]], fps: float) -> float:
    """Kare indeksi ile PTS arasındaki en büyük sapma. Otomatik düzeltme yapmaz."""

    if fps <= 0 or not index:
        return 0.0
    worst = 0.0
    for frame_index, time_ms in index:
        expected = frame_index * 1000.0 / fps
        worst = max(worst, abs(time_ms - expected))
    return worst


def visual_shift(left: list[float], right: list[float], sample_ms: int, min_corr: float = 0.45) -> tuple[str, int | None, float, str]:
    """Görüntü enerjisi kayması önerisi. Zayıf korelasyon ofset üretmez."""

    if len(left) < 8 or len(right) < 8:
        return "INSUFFICIENT", None, 0.0, "Karşılaştırma için yeterli örnek yok."
    if _std(left) < 1e-3 or _std(right) < 1e-3:
        return "INSUFFICIENT", None, 0.0, "Görüntü sinyali ayırt edici değil."
    max_lag = max(1, min(len(left), len(right)) // 3)
    best_corr = -1.0
    best_lag = 0
    for lag in range(-max_lag, max_lag + 1):
        corr = _corr_at(left, right, lag)
        if corr > best_corr:
            best_corr = corr
            best_lag = lag
    if best_corr < min_corr:
        return "INSUFFICIENT", None, best_corr, "Korelasyon zayıf. Ortak saat önerilmedi."
    return "PROPOSED", int(best_lag * sample_ms), best_corr, "Görüntü sinyali kayması önerisi. Onay gerekir."


def _std(values: list[float]) -> float:
    mean = sum(values) / len(values)
    var = sum((value - mean) ** 2 for value in values) / len(values)
    return math.sqrt(var)


def _corr_at(left: list[float], right: list[float], lag: int) -> float:
    if lag < 0:
        aa = left[-lag:]
        bb = right[: len(right) + lag]
    elif lag > 0:
        aa = left[: len(left) - lag]
        bb = right[lag:]
    else:
        aa, bb = left, right
    count = min(len(aa), len(bb))
    if count < 8:
        return -1.0
    aa = aa[:count]
    bb = bb[:count]
    mean_a = sum(aa) / count
    mean_b = sum(bb) / count
    num = sum((a - mean_a) * (b - mean_b) for a, b in zip(aa, bb))
    den_a = math.sqrt(sum((a - mean_a) ** 2 for a in aa))
    den_b = math.sqrt(sum((b - mean_b) ** 2 for b in bb))
    if den_a <= 1e-9 or den_b <= 1e-9:
        return -1.0
    return num / (den_a * den_b)
