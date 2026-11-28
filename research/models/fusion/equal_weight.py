"""Eşit ağırlıklı skor birleştirme. Ağırlıklar doğrulama kümesinde aranmaz."""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np

from research.experiments.exp001_baseline.evaluate import dump_json
from research.experiments.exp001_baseline.metrics import classification_metrics, pr_auc, roc_auc
from research.experiments.exp002_threshold.search import load_split
from research.experiments.exp003_classical.train import video_features

PROTOCOL = """
Birleştirme, deneyden önce tanımlıdır.
Bir model, EXP-001 canlı kuralının doğrulama balanced accuracy değerini aşmadan birleştirmeye girmez.
İki model eşiği aşmazsa birleştirme kurulmaz; en yüksek tekil model korunur.
Eşik aşan modellerin olasılıkları eşit ağırlıkla ortalanır. Ağırlık doğrulama kümesinde aranmaz.
Bu ortalama, en iyi tekil modelin doğrulama balanced accuracy değerinden büyük değilse seçilmez.
Bütün modellerin ortalaması ve eğitim tahminleriyle uydurulan lojistik yalnızca tanı amaçlıdır.
Canlı max risk skoru 0-100 ölçeğindedir ve 0.5 kesimi canlı alarm kuralı değildir; ortalamaya girmez.
Test kümesi okunmaz.
""".strip()


def average_scores(columns: list[dict[str, float]], sample_ids: list[str]) -> dict[str, float]:
    output = {}
    for sample_id in sample_ids:
        values = [column[sample_id] for column in columns]
        output[sample_id] = float(sum(values) / len(values))
    return output


def _metrics(rows: list[dict], scores: dict[str, float]) -> dict:
    ordered = [scores[row["sample_id"]] for row in rows]
    labels = [row["label"] for row in rows]
    binary = [1 if label == "VIOLENT" else 0 for label in labels]
    predictions = ["VIOLENT" if score >= 0.5 else "NON_VIOLENT" for score in ordered]
    metrics = classification_metrics(labels, predictions)
    metrics["roc_auc"] = roc_auc(binary, ordered)
    metrics["pr_auc"] = pr_auc(binary, ordered)
    return metrics


def _classical_scores(root: Path, filename: str, rows: list[dict]) -> dict[str, float]:
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE"
    model = joblib.load(root / "research" / "results" / "EXP-003-CLASSICAL" / filename)
    matrix = []
    for row in rows:
        features = video_features(source / "frame_metrics", row["sample_id"])
        matrix.append([features[name] for name in features])
    probabilities = model.predict_proba(np.array(matrix, dtype=float))[:, 1]
    return {row["sample_id"]: float(score) for row, score in zip(rows, probabilities)}


def _read_scores(path: Path) -> dict[str, float] | None:
    if not path.exists():
        return None
    payload = json.loads(path.read_text(encoding="utf-8"))
    return {key: float(value) for key, value in payload.items()}


def main() -> None:
    root = Path(__file__).resolve().parents[3]
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE"
    out = root / "research" / "results" / "EXP-006-HYBRID"
    if (out / "hybrid_results.json").exists():
        raise SystemExit(f"Var olan sonuç korunuyor: {out}")
    out.mkdir(parents=True, exist_ok=True)
    train_rows = load_split(source / "train_predictions.csv")
    val_rows = load_split(source / "validation_predictions.csv")
    names = []
    train_columns = []
    val_columns = []

    def add(name: str, train_scores: dict[str, float] | None, val_scores: dict[str, float] | None) -> None:
        if train_scores is None or val_scores is None:
            return
        names.append(name)
        train_columns.append(train_scores)
        val_columns.append(val_scores)

    add("logistic_regression", _classical_scores(root, "logistic_regression.joblib", train_rows), _classical_scores(root, "logistic_regression.joblib", val_rows))
    add("random_forest", _classical_scores(root, "random_forest.joblib", train_rows), _classical_scores(root, "random_forest.joblib", val_rows))
    add("hist_gradient_boosting", _classical_scores(root, "hist_gradient_boosting.joblib", train_rows), _classical_scores(root, "hist_gradient_boosting.joblib", val_rows))
    add(
        "gru",
        _read_scores(root / "research" / "results" / "EXP-004-GRU" / "train_scores.json"),
        _read_scores(root / "research" / "results" / "EXP-004-GRU" / "val_scores.json"),
    )
    add(
        "tcn",
        _read_scores(root / "research" / "results" / "EXP-004-TCN" / "train_scores.json"),
        _read_scores(root / "research" / "results" / "EXP-004-TCN" / "val_scores.json"),
    )
    add(
        "rgb_small",
        _read_scores(root / "research" / "results" / "EXP-005-RGB-SMALL" / "train_scores.json"),
        _read_scores(root / "research" / "results" / "EXP-005-RGB-SMALL" / "val_scores.json"),
    )
    if not names:
        raise SystemExit("Birleştirilecek skor yok.")
    singles = {name: _metrics(val_rows, column) for name, column in zip(names, val_columns)}
    baseline = json.loads((source / "validation_metrics.json").read_text(encoding="utf-8"))["balanced_accuracy"]
    eligible = [name for name in names if (singles[name]["balanced_accuracy"] or -1) > baseline]
    all_average = average_scores(val_columns, [row["sample_id"] for row in val_rows])
    all_metrics = _metrics(val_rows, all_average)
    best_single_name = max(names, key=lambda name: singles[name]["balanced_accuracy"] or -1)
    selected = best_single_name
    fused_metrics = None
    if len(eligible) >= 2:
        indexes = [names.index(name) for name in eligible]
        fused_val = average_scores([val_columns[index] for index in indexes], [row["sample_id"] for row in val_rows])
        fused_metrics = _metrics(val_rows, fused_val)
        if (fused_metrics["balanced_accuracy"] or -1) > (singles[best_single_name]["balanced_accuracy"] or -1):
            selected = "equal_weight:" + "+".join(eligible)
            (out / "val_scores.json").write_text(json.dumps(fused_val), encoding="utf-8")
    learned = _learned_fusion(train_rows, val_rows, names, train_columns, val_columns)
    payload = {
        "protocol": PROTOCOL,
        "members": names,
        "baseline_validation_balanced_accuracy": baseline,
        "eligible_members": eligible,
        "single_validation": singles,
        "all_member_average_validation": all_metrics,
        "eligible_equal_weight_validation": fused_metrics,
        "selected": selected,
        "learned_fusion_not_used_for_selection": learned,
    }
    dump_json(out / "hybrid_results.json", payload)
    print(selected, eligible)


def _learned_fusion(train_rows, val_rows, names, train_columns, val_columns) -> dict:
    from sklearn.linear_model import LogisticRegression

    train_x = np.array([[column[row["sample_id"]] for column in train_columns] for row in train_rows])
    val_x = np.array([[column[row["sample_id"]] for column in val_columns] for row in val_rows])
    train_y = np.array([1 if row["label"] == "VIOLENT" else 0 for row in train_rows])
    model = LogisticRegression(max_iter=400, class_weight="balanced", random_state=42)
    model.fit(train_x, train_y)
    probabilities = model.predict_proba(val_x)[:, 1]
    scores = {row["sample_id"]: float(score) for row, score in zip(val_rows, probabilities)}
    return {
        "coefficients": {name: float(value) for name, value in zip(names, model.coef_[0])},
        "validation": _metrics(val_rows, scores),
        "warning": "Katsayılar modellerin eğitim tahminleri üzerindedir. Seçim için kullanılmadı.",
    }


if __name__ == "__main__":
    main()
