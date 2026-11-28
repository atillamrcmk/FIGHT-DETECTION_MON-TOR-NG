"""Eşik, eğitim kümesinin balanced accuracy değerine göre seçilir. Doğrulama yalnızca raporlanır."""

from __future__ import annotations

import json
from pathlib import Path

from research.experiments.exp001_baseline.evaluate import dump_json
from research.experiments.exp001_baseline.metrics import classification_metrics, pr_auc, roc_auc
from research.experiments.exp002_threshold.search import load_split


def choose(train_rows: list[dict], scores: dict[str, float]) -> float:
    best_threshold = 0.5
    best_ba = -1.0
    for step in range(1, 20):
        threshold = step / 20
        predictions = ["VIOLENT" if scores[row["sample_id"]] >= threshold else "NON_VIOLENT" for row in train_rows]
        metrics = classification_metrics([row["label"] for row in train_rows], predictions)
        ba = metrics["balanced_accuracy"] or -1
        if ba > best_ba:
            best_ba = ba
            best_threshold = threshold
    return best_threshold


def evaluate(rows: list[dict], scores: dict[str, float], threshold: float) -> dict:
    ordered = [scores[row["sample_id"]] for row in rows]
    labels = [row["label"] for row in rows]
    binary = [1 if label == "VIOLENT" else 0 for label in labels]
    predictions = ["VIOLENT" if score >= threshold else "NON_VIOLENT" for score in ordered]
    metrics = classification_metrics(labels, predictions)
    metrics["roc_auc"] = roc_auc(binary, ordered)
    metrics["pr_auc"] = pr_auc(binary, ordered)
    metrics["threshold_from_train"] = threshold
    return metrics


def _read(path: Path) -> dict[str, float] | None:
    if not path.exists():
        return None
    return {key: float(value) for key, value in json.loads(path.read_text(encoding="utf-8")).items()}


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE"
    train_rows = load_split(source / "train_predictions.csv")
    val_rows = load_split(source / "validation_predictions.csv")
    pairs = {
        "gru": root / "research" / "results" / "EXP-004-GRU",
        "tcn": root / "research" / "results" / "EXP-004-TCN",
        "rgb_small": root / "research" / "results" / "EXP-005-RGB-SMALL",
    }
    report = {}
    for name, folder in pairs.items():
        train_scores = _read(folder / "train_scores.json")
        val_scores = _read(folder / "val_scores.json")
        if train_scores is None or val_scores is None:
            continue
        threshold = choose(train_rows, train_scores)
        report[name] = {
            "threshold": threshold,
            "train": evaluate(train_rows, train_scores, threshold),
            "validation": evaluate(val_rows, val_scores, threshold),
        }
    out = root / "research" / "results" / "OPERATING-POINTS"
    out.mkdir(parents=True, exist_ok=True)
    dump_json(out / "train_selected_thresholds.json", report)
    print({name: item["validation"]["balanced_accuracy"] for name, item in report.items()})


if __name__ == "__main__":
    main()
