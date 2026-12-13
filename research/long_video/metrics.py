"""Olay düzeyi zamansal ölçümler. Yalnızca insan referans aralığıyla hesaplanır.

Referansın susmuş olduğu süre "normal" sayılmaz. Etiketsiz bölgeye düşen öneri
yanlış alarm yazılmaz, ayrıca sayılır.
"""

from __future__ import annotations

import numpy as np


TIOU_LEVELS = (0.1, 0.2, 0.3, 0.4, 0.5)


def overlap(a: tuple[float, float], b: tuple[float, float]) -> float:
    return max(0.0, min(a[1], b[1]) - max(a[0], b[0]))


def tiou(a: tuple[float, float], b: tuple[float, float]) -> float:
    shared = overlap(a, b)
    union = (a[1] - a[0]) + (b[1] - b[0]) - shared
    return shared / union if union > 0 else 0.0


def _span(item: dict) -> tuple[float, float]:
    return float(item["start_s"]), float(item["end_s"])


def split_ignored(video: dict) -> tuple[list[dict], list[dict]]:
    """Süresinin yarısından azı etiketli bölgede olan ve referansa değmeyen öneriyi ayırır."""
    kept, ignored = [], []
    for item in video["predictions"]:
        span = _span(item)
        inside = sum(overlap(span, tuple(region)) for region in video["scored"])
        touches = any(overlap(span, tuple(ref)) > 0 for ref in video["references"])
        (kept if touches or inside >= 0.5 * (span[1] - span[0]) else ignored).append(item)
    return kept, ignored


def match(video: dict, kept: list[dict], level: float) -> list[tuple[int, int, float]]:
    """Skor sırasıyla bire bir eşleme. Bir referans en çok bir öneriyle eşleşir."""
    used: set[int] = set()
    pairs = []
    for index in sorted(range(len(kept)), key=lambda i: -kept[i]["score"]):
        options = [
            (tiou(_span(kept[index]), tuple(ref)), number)
            for number, ref in enumerate(video["references"])
            if number not in used
        ]
        if options and max(options)[0] >= level:
            value, number = max(options)
            used.add(number)
            pairs.append((index, number, value))
    return pairs


def average_precision(videos: list[dict], level: float) -> float | None:
    """Tek sınıf için AP. Öneriler bütün videolarda skora göre sıralanır."""
    total = sum(len(video["references"]) for video in videos)
    if total == 0:
        return None
    ranked = []
    for video in videos:
        kept, _ignored = split_ignored(video)
        hits = {index for index, _number, _value in match(video, kept, level)}
        ranked.extend((item["score"], index in hits) for index, item in enumerate(kept))
    ranked.sort(key=lambda item: (-item[0], item[1]))
    if not ranked:
        return 0.0
    true = np.cumsum([hit for _score, hit in ranked])
    precision = true / np.arange(1, len(ranked) + 1)
    recall = true / total
    envelope = np.maximum.accumulate(precision[::-1])[::-1]
    return float(np.sum(np.diff(np.concatenate([[0.0], recall])) * envelope))


def evaluate(videos: list[dict], level: float = 0.3) -> dict:
    """Her video: references, scored (etiketli bölgeler), predictions."""
    true = false = missed = ignored_count = touched = references = 0
    tious, starts, ends = [], [], []
    suggested = scored_s = 0.0
    for video in videos:
        kept, ignored = split_ignored(video)
        ignored_count += len(ignored)
        pairs = match(video, kept, level)
        references += len(video["references"])
        true += len(pairs)
        false += len(kept) - len(pairs)
        missed += len(video["references"]) - len(pairs)
        touched += sum(any(overlap(tuple(ref), _span(item)) > 0 for item in kept) for ref in video["references"])
        for index, number, value in pairs:
            ref = video["references"][number]
            tious.append(value)
            starts.append(kept[index]["start_s"] - ref[0])
            ends.append(kept[index]["end_s"] - ref[1])
        suggested += sum(item["end_s"] - item["start_s"] for item in video["predictions"])
        scored_s += sum(region[1] - region[0] for region in video["scored"])
    precision = true / (true + false) if true + false else None
    recall = true / references if references else None
    f1 = None
    if references:
        f1 = 2 * true / (2 * true + false + missed)
    return {
        "tiou_level": level,
        "reference_events": references,
        "matched": true,
        "missed": missed,
        "false_alarms": false,
        "predictions_in_unlabelled_time": ignored_count,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "any_overlap_recall": touched / references if references else None,
        "mean_tiou_matched": float(np.mean(tious)) if tious else None,
        "start_error_mean_abs_s": float(np.mean(np.abs(starts))) if starts else None,
        "end_error_mean_abs_s": float(np.mean(np.abs(ends))) if ends else None,
        "scored_hours": scored_s / 3600.0,
        "suggested_review_s": suggested,
    }


def temporal_map(videos: list[dict]) -> dict:
    values = {str(level): average_precision(videos, level) for level in TIOU_LEVELS}
    known = [value for value in values.values() if value is not None]
    return {"ap_by_tiou": values, "mean": float(np.mean(known)) if known else None}


def wilson(successes: int, total: int, z: float = 1.959964) -> tuple[float, float] | None:
    """Az sayıda olayda oranın ne kadar belirsiz olduğunu gösterir."""
    if total == 0:
        return None
    rate = successes / total
    centre = (rate + z * z / (2 * total)) / (1 + z * z / total)
    half = z * np.sqrt(rate * (1 - rate) / total + z * z / (4 * total * total)) / (1 + z * z / total)
    return float(max(0.0, centre - half)), float(min(1.0, centre + half))
