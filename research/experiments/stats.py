from __future__ import annotations


def linear_percentile(values: list[float], fraction: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * fraction
    low = int(position)
    high = min(low + 1, len(ordered) - 1)
    weight = position - low
    return ordered[low] * (1.0 - weight) + ordered[high] * weight


def latency_block(values_ms: list[float]) -> dict[str, float | int | None]:
    if not values_ms:
        return {
            "count": 0,
            "mean_ms": None,
            "median_ms": None,
            "p95_ms": None,
            "min_ms": None,
            "max_ms": None,
        }
    return {
        "count": len(values_ms),
        "mean_ms": sum(values_ms) / len(values_ms),
        "median_ms": linear_percentile(values_ms, 0.5),
        "p95_ms": linear_percentile(values_ms, 0.95),
        "min_ms": min(values_ms),
        "max_ms": max(values_ms),
    }
