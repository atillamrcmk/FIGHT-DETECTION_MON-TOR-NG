"""Zamansal aralık skoru. İnsan CONFIRMED etiketi yoksa sayı üretmez."""

from __future__ import annotations

import json
from pathlib import Path


def interval_iou(left: tuple[int, int], right: tuple[int, int]) -> float:
    start = max(left[0], right[0])
    end = min(left[1], right[1])
    overlap = max(0, end - start)
    union = max(left[1], right[1]) - min(left[0], right[0])
    if union <= 0:
        return 0.0
    return overlap / union


def confirmed_manual(rows: list[dict]) -> list[dict]:
    kept = []
    for row in rows:
        if row.get("review_status") != "CONFIRMED":
            continue
        if row.get("annotation_source") != "MANUAL":
            continue
        if row.get("start_ms") is None or row.get("end_ms") is None:
            continue
        kept.append(row)
    return kept


def evaluate_intervals(human_rows: list[dict], proposals: list[dict]) -> dict:
    confirmed = confirmed_manual(human_rows)
    if not confirmed:
        return {
            "status": "blocked",
            "temporal_map": None,
            "mean_iou": None,
            "confirmed_intervals": 0,
            "reason": "CONFIRMED MANUAL aralık yok. Sahte ground truth üretilmedi.",
        }
    scores = []
    for proposal in proposals:
        same = [row for row in confirmed if row["sample_id"] == proposal["sample_id"]]
        if not same:
            scores.append(0.0)
            continue
        proposal_span = (int(proposal["start_ms"]), int(proposal["end_ms"]))
        scores.append(max(interval_iou(proposal_span, (int(row["start_ms"]), int(row["end_ms"]))) for row in same))
    return {
        "status": "scored",
        "temporal_map": None,
        "mean_iou": float(sum(scores) / len(scores)) if scores else None,
        "confirmed_intervals": len(confirmed),
        "reason": "Yalnızca CONFIRMED MANUAL aralıklar kullanıldı. Video düzeyi skor zaman lokalizasyonu değildir.",
    }


def write_status(root: Path) -> dict:
    store = root / "research" / "datasets" / "annotations" / "intervals.jsonl"
    rows = []
    if store.exists():
        rows = [json.loads(line) for line in store.read_text(encoding="utf-8").splitlines() if line.strip()]
    pending = sum(1 for row in rows if row.get("review_status") == "PENDING")
    result = evaluate_intervals(rows, [])
    result["pending_intervals"] = pending
    result["store"] = str(store)
    result["queue"] = "research/phase_11/LABELING_QUEUE.md"
    result["human_labeling_complete"] = False
    out = root / "research" / "results" / "EXP-021-TEMPORAL" / "status.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    if not out.exists():
        out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result
