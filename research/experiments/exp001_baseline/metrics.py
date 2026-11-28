from __future__ import annotations

import math
import random


def confusion(labels: list[str], predictions: list[str], positive: str = "VIOLENT") -> dict[str, int]:
    tp = fp = tn = fn = 0
    for label, prediction in zip(labels, predictions):
        if prediction not in {positive, "NON_VIOLENT"} or label not in {positive, "NON_VIOLENT"}:
            continue
        if label == positive and prediction == positive:
            tp += 1
        elif label != positive and prediction == positive:
            fp += 1
        elif label != positive and prediction != positive:
            tn += 1
        else:
            fn += 1
    return {"tp": tp, "fp": fp, "tn": tn, "fn": fn}


def _rate(num: float, den: float) -> float | None:
    if den == 0:
        return None
    return num / den


def classification_metrics(labels: list[str], predictions: list[str], positive: str = "VIOLENT") -> dict:
    counts = confusion(labels, predictions, positive)
    tp, fp, tn, fn = counts["tp"], counts["fp"], counts["tn"], counts["fn"]
    precision = _rate(tp, tp + fp)
    recall = _rate(tp, tp + fn)
    specificity = _rate(tn, tn + fp)
    f1 = None
    if precision is not None and recall is not None and (precision + recall) > 0:
        f1 = 2 * precision * recall / (precision + recall)
    negative_precision = _rate(tn, tn + fn)
    negative_recall = specificity
    negative_f1 = None
    if negative_precision is not None and negative_recall is not None and (negative_precision + negative_recall) > 0:
        negative_f1 = 2 * negative_precision * negative_recall / (negative_precision + negative_recall)
    macro_f1 = None
    if f1 is not None and negative_f1 is not None:
        macro_f1 = (f1 + negative_f1) / 2
    accuracy = _rate(tp + tn, tp + tn + fp + fn)
    balanced = None
    if recall is not None and specificity is not None:
        balanced = (recall + specificity) / 2
    mcc_den = (tp + fp) * (tp + fn) * (tn + fp) * (tn + fn)
    mcc = None if mcc_den <= 0 else ((tp * tn) - (fp * fn)) / math.sqrt(mcc_den)
    return {
        **counts,
        "evaluated": tp + fp + tn + fn,
        "accuracy": accuracy,
        "balanced_accuracy": balanced,
        "precision": precision,
        "recall": recall,
        "specificity": specificity,
        "f1": f1,
        "macro_f1": macro_f1,
        "mcc": mcc,
        "false_positive_rate": _rate(fp, fp + tn),
        "false_negative_rate": _rate(fn, fn + tp),
        "positive_class": positive,
    }


def roc_auc(labels: list[int], scores: list[float]) -> float | None:
    positives = [score for score, label in zip(scores, labels) if label == 1]
    negatives = [score for score, label in zip(scores, labels) if label == 0]
    if not positives or not negatives:
        return None
    wins = 0.0
    for positive in positives:
        for negative in negatives:
            if positive > negative:
                wins += 1.0
            elif positive == negative:
                wins += 0.5
    return wins / (len(positives) * len(negatives))


def pr_auc(labels: list[int], scores: list[float]) -> float | None:
    total_positive = sum(labels)
    if total_positive == 0 or total_positive == len(labels):
        return None
    order = sorted(zip(scores, labels), key=lambda item: (-item[0], -item[1]))
    tp = 0
    fp = 0
    area = 0.0
    previous_recall = 0.0
    for _score, label in order:
        if label == 1:
            tp += 1
        else:
            fp += 1
        precision = tp / (tp + fp)
        recall = tp / total_positive
        if label == 1:
            area += precision * (recall - previous_recall)
            previous_recall = recall
    return area


def binary_arrays(labels: list[str], scores: list[float], positive: str = "VIOLENT") -> tuple[list[int], list[float]]:
    y = []
    s = []
    for label, score in zip(labels, scores):
        if label not in {positive, "NON_VIOLENT"} or score is None:
            continue
        y.append(1 if label == positive else 0)
        s.append(float(score))
    return y, s


def group_bootstrap(
    rows: list[dict],
    *,
    seed: int,
    replicates: int,
    positive: str = "VIOLENT",
) -> dict:
    grouped: dict[str, list[dict]] = {}
    for row in rows:
        if row.get("prediction") not in {positive, "NON_VIOLENT"}:
            continue
        grouped.setdefault(str(row["incident_group_id"]), []).append(row)
    keys = sorted(grouped)
    rng = random.Random(seed)
    buckets: dict[str, list[float]] = {name: [] for name in (
        "accuracy", "balanced_accuracy", "precision", "recall", "specificity", "f1", "macro_f1", "mcc",
        "false_positive_rate", "false_negative_rate",
    )}
    used = 0
    for _ in range(replicates):
        drawn = [rng.choice(keys) for _key in keys] if keys else []
        sample = [item for key in drawn for item in grouped[key]]
        metrics = classification_metrics(
            [item["label"] for item in sample],
            [item["prediction"] for item in sample],
            positive,
        )
        used += 1
        for name in buckets:
            value = metrics[name]
            if value is not None:
                buckets[name].append(float(value))
    intervals = {}
    for name, values in buckets.items():
        intervals[name] = {
            "defined_replicates": len(values),
            "low": _percentile(values, 0.025),
            "high": _percentile(values, 0.975),
        }
    return {
        "unit": "incident_group",
        "seed": seed,
        "replicates": replicates,
        "groups": len(keys),
        "completed_replicates": used,
        "intervals": intervals,
    }


def _percentile(values: list[float], p: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * p
    low = int(position)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def majority_label(labels: list[str]) -> str:
    violent = sum(1 for label in labels if label == "VIOLENT")
    other = sum(1 for label in labels if label == "NON_VIOLENT")
    return "VIOLENT" if violent >= other else "NON_VIOLENT"
