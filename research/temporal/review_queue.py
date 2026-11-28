"""İnsan etiketlemesi için kuyruk. Aralık önerileri ground truth değildir."""

from __future__ import annotations

import json
from pathlib import Path

from research.experiments.exp001_baseline.evaluate import dump_json
from research.experiments.exp002_threshold.search import load_split


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE"
    rows = load_split(source / "validation_predictions.csv")
    priority = {"FN": 0, "FP": 1, "TP": 2, "TN": 3}

    def kind(row: dict) -> str:
        violent = row["label"] == "VIOLENT"
        predicted = row["prediction"] == "VIOLENT"
        if violent and predicted:
            return "TP"
        if violent and not predicted:
            return "FN"
        if predicted:
            return "FP"
        return "TN"

    ordered = sorted(rows, key=lambda row: (priority[kind(row)], row["sample_id"]))
    suggestions = []
    for row in ordered:
        start = row.get("first_alarm_time_ms") or ""
        suggestions.append(
            {
                "sample_id": row["sample_id"],
                "relative_path": row["relative_path"],
                "video_label": row["label"],
                "system_prediction": row["prediction"],
                "error_type": kind(row),
                "system_suggestion": {
                    "is_ground_truth": False,
                    "source": "EXP-001 ilk alarm zamanı. İnsan etiketi değildir.",
                    "start_ms": start if start != "" else None,
                    "end_ms": None,
                },
            }
        )
    out = root / "research" / "results" / "TEMPORAL-REVIEW"
    out.mkdir(parents=True, exist_ok=True)
    dump_json(out / "suggested_intervals_not_ground_truth.json", suggestions)
    phase = root / "research" / "phase_11"
    phase.mkdir(parents=True, exist_ok=True)
    counts = {name: sum(1 for row in ordered if kind(row) == name) for name in ("FN", "FP", "TP", "TN")}
    lines = [
        "# İnsan etiketleme kuyruğu",
        "",
        "Zamansal doğruluk hesaplanmadı. Aşağıdaki liste doğrulama videolarıdır. Test videoları bilerek dışarıda bırakıldı.",
        "",
        f"FN {counts['FN']}, FP {counts['FP']}, TP {counts['TP']}, TN {counts['TN']}.",
        "",
        "Etiket aracı: `research/scripts/annotate_intervals.py`. Araç model tahmini göstermez. Kayıtlar insan onayından önce tamamlanmış sayılmaz.",
        "",
        "Öncelik yanlış negatif ve yanlış pozitiflerdir.",
        "",
        "| sample_id | tür | video etiketi | sistem | göreli yol |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in ordered:
        if kind(row) not in {"FN", "FP"}:
            continue
        lines.append(
            f"| {row['sample_id']} | {kind(row)} | {row['label']} | {row['prediction']} | {row['relative_path']} |"
        )
    lines.extend(
        [
            "",
            "Kılavuz: `research/phase_02b/ANNOTATION_GUIDELINES_TR.md`.",
            "Sistemin ilk alarm zamanı bir öneridir. Aralık ground truth dosyasına yazılmamıştır.",
        ]
    )
    (phase / "LABELING_QUEUE.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("queue", counts)


if __name__ == "__main__":
    main()
