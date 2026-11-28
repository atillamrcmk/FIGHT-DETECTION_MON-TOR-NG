"""EXP-002. EXP-001 kare skorlarını yeniden kullanır. Canlı eşikleri değiştirmez."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from app.config import AppConfig
from app.risk.fight_risk_engine import FightRiskEngine

from research.experiments.exp001_baseline.evaluate import dump_json
from research.experiments.exp001_baseline.metrics import classification_metrics

PROTOCOL = """
Karar, deney başlamadan sabittir.
Pozitif sınıf VIOLENT.
Sürekli skor, FightRiskEngine ile bileşenlerden yeniden kurulan kare skorudur.
Kayıtlı risk_score, doğrudan sinyal kuralının 40 veya 70 düzeyine yükseltmesini içerir. Eşik araması bu yükseltilmiş skoru kullanmaz.
Aday eşik yalnızca eğitim kümesinde seçilir.
F1: eğitim F1 en yüksek eşik.
Balanced accuracy: eğitim balanced accuracy en yüksek eşik.
Precision: eğitim recall en az 0.40 iken en yüksek precision. Koşul yoksa en yüksek precision.
Recall: eğitim precision en az 0.70 iken en yüksek recall. Koşul yoksa en yüksek recall.
Eşitlikte 70'e en yakın eşik seçilir.
Doğrulama, seçilen adayları ölçer. Seçimi değiştirmez.
Süre adayı: eşik 70 iken art arda K kare. K eğitim balanced accuracy ile seçilir.
Yumuşatma adayı: alpha 0.5 üstel ortalama, eşik eğitim balanced accuracy ile seçilir.
Canlı 40/70 değeri ve uygulama kodu değiştirilmez. Test kümesi okunmaz.
""".strip()


def engine_score(engine: FightRiskEngine, components: dict) -> float:
    bonus = float(components.get("bonus_fast_close_and_agitated") or 0.0) > 0
    result = engine.compute(
        float(components.get("movement_score") or 0.0),
        float(components.get("pose_agitation_score") or 0.0),
        float(components.get("interaction_score") or 0.0),
        float(components.get("clustering_score") or 0.0),
        float(components.get("scene_motion_score") or 0.0),
        float(components.get("fight_model_score") or 0.0),
        bonus,
        0,
    )
    return float(result.risk_score)


def load_split(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def load_series(frame_dir: Path, sample_id: str, engine: FightRiskEngine) -> list[float]:
    scores = []
    with (frame_dir / f"{sample_id}.csv").open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if not row.get("available_feature_components"):
                continue
            scores.append(engine_score(engine, json.loads(row["available_feature_components"])))
    return scores


def predict_max(scores: list[float], threshold: float) -> str:
    if not scores:
        return "FAILED"
    return "VIOLENT" if max(scores) >= threshold else "NON_VIOLENT"


def predict_run(scores: list[float], threshold: float, run: int) -> str:
    streak = 0
    for score in scores:
        streak = streak + 1 if score >= threshold else 0
        if streak >= run:
            return "VIOLENT"
    return "NON_VIOLENT"


def predict_ema(scores: list[float], threshold: float, alpha: float = 0.5) -> str:
    value = 0.0
    seen = False
    for score in scores:
        value = score if not seen else alpha * score + (1.0 - alpha) * value
        seen = True
        if value >= threshold:
            return "VIOLENT"
    return "NON_VIOLENT"


def metrics_for(rows: list[dict], scores: dict[str, list[float]], predict) -> dict:
    labels = []
    predictions = []
    for row in rows:
        prediction = predict(scores[row["sample_id"]])
        if prediction not in {"VIOLENT", "NON_VIOLENT"}:
            continue
        labels.append(row["label"])
        predictions.append(prediction)
    return classification_metrics(labels, predictions)


def choose(rows, scores, predict_at, grid: list[float], objective: str) -> dict:
    ranked = []
    for threshold in grid:
        metrics = metrics_for(rows, scores, lambda series, threshold=threshold: predict_at(series, threshold))
        ranked.append((threshold, metrics))
    def key(item):
        threshold, metrics = item
        if objective == "f1":
            primary = metrics["f1"] or -1
        elif objective == "balanced_accuracy":
            primary = metrics["balanced_accuracy"] or -1
        elif objective == "precision":
            recall = metrics["recall"] or 0
            primary = (1 if recall >= 0.40 else 0, metrics["precision"] or -1)
            return (primary, -abs(threshold - 70))
        else:
            precision = metrics["precision"] or 0
            primary = (1 if precision >= 0.70 else 0, metrics["recall"] or -1)
            return (primary, -abs(threshold - 70))
        return (primary, -abs(threshold - 70))
    threshold, metrics = max(ranked, key=key)
    return {"threshold": threshold, "train": metrics, "objective": objective}


def main() -> None:
    root = Path(__file__).resolve().parents[3]
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE"
    out = root / "research" / "results" / "EXP-002-THRESHOLD"
    if out.exists():
        raise SystemExit(f"Var olan sonuç korunuyor: {out}")
    out.mkdir(parents=True)
    (out / "protocol.md").write_text(PROTOCOL, encoding="utf-8")
    app = AppConfig()
    engine = FightRiskEngine(
        {
            "movement": app.fight_weights.movement,
            "agitation": app.fight_weights.agitation,
            "interaction": app.fight_weights.interaction,
            "clustering": app.fight_weights.clustering,
            "scene_motion": app.fight_weights.scene_motion,
            "bonus_fast_close_and_agitated": app.fight_weights.bonus_fast_close_and_agitated,
            "fight_model": app.fight_weights.fight_model,
        },
        warning_thr=app.thresholds.warning,
        alarm_thr=app.thresholds.alarm,
    )
    train_rows = load_split(source / "train_predictions.csv")
    val_rows = load_split(source / "validation_predictions.csv")
    frame_dir = source / "frame_metrics"
    scores = {row["sample_id"]: load_series(frame_dir, row["sample_id"], engine) for row in train_rows + val_rows}
    grid = [float(value) for value in range(20, 96, 5)]
    selected = {
        name: choose(train_rows, scores, predict_max, grid, name)
        for name in ("f1", "balanced_accuracy", "precision", "recall")
    }
    duration = []
    for run in (1, 3, 5, 10):
        duration.append({"k": run, "train": metrics_for(train_rows, scores, lambda series, run=run: predict_run(series, 70.0, run))})
    best_k = max(duration, key=lambda item: (item["train"]["balanced_accuracy"] or -1, -abs(item["k"] - 1)))
    ema_choice = choose(train_rows, scores, lambda series, threshold: predict_ema(series, threshold, 0.5), grid, "balanced_accuracy")
    candidates = {
        "current_engine_threshold_70": {"threshold": 70.0, "rule": "max_score"},
        "f1_threshold": {"threshold": selected["f1"]["threshold"], "rule": "max_score"},
        "balanced_accuracy_threshold": {"threshold": selected["balanced_accuracy"]["threshold"], "rule": "max_score"},
        "precision_threshold": {"threshold": selected["precision"]["threshold"], "rule": "max_score"},
        "recall_threshold": {"threshold": selected["recall"]["threshold"], "rule": "max_score"},
        "duration_at_70": {"threshold": 70.0, "k": best_k["k"], "rule": "consecutive"},
        "ema_0.5": {"threshold": ema_choice["threshold"], "rule": "ema"},
    }
    report = {"protocol": PROTOCOL, "train_selection": selected, "duration_grid_train": duration, "validation": {}}
    for name, spec in candidates.items():
        if spec["rule"] == "max_score":
            predictor = lambda series, threshold=spec["threshold"]: predict_max(series, threshold)
        elif spec["rule"] == "consecutive":
            predictor = lambda series, threshold=spec["threshold"], run=spec["k"]: predict_run(series, threshold, run)
        else:
            predictor = lambda series, threshold=spec["threshold"]: predict_ema(series, threshold, 0.5)
        report["validation"][name] = metrics_for(val_rows, scores, predictor)
        report["validation"][name]["spec"] = spec
    live = classification_metrics([row["label"] for row in val_rows], [row["prediction"] for row in val_rows])
    report["validation"]["exp001_live_alarm_rule"] = live
    train_view = {
        "current_engine_threshold_70": metrics_for(train_rows, scores, lambda series: predict_max(series, 70.0)),
        "f1_threshold": selected["f1"]["train"],
        "balanced_accuracy_threshold": selected["balanced_accuracy"]["train"],
        "precision_threshold": selected["precision"]["train"],
        "recall_threshold": selected["recall"]["train"],
    }
    recommendation = max(train_view, key=lambda name: (train_view[name]["balanced_accuracy"] or -1, train_view[name]["precision"] or -1))
    report["recommended_by_train_balanced_accuracy"] = recommendation
    report["recommended_validation"] = report["validation"][recommendation]
    report["live_thresholds_unchanged"] = {"warning": 40, "alarm": 70}
    dump_json(out / "threshold_search.json", report)
    _plot(out / "figures", report)
    _markdown(root / "research" / "phase_04" / "THRESHOLD_RESULTS.md", report)
    print(json.dumps({"recommended": recommendation, "validation_f1": report["validation"][recommendation]["f1"]}, ensure_ascii=False))


def _plot(folder: Path, report: dict) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    folder.mkdir(parents=True, exist_ok=True)
    names = []
    precision = []
    recall = []
    for name, metrics in report["validation"].items():
        names.append(name.replace("_", "\n"))
        precision.append(metrics.get("precision") or 0)
        recall.append(metrics.get("recall") or 0)
    figure, axis = plt.subplots(figsize=(10, 4.8))
    import numpy as np
    position = np.arange(len(names))
    axis.bar(position - 0.15, precision, width=0.3, label="precision")
    axis.bar(position + 0.15, recall, width=0.3, label="recall")
    axis.set_xticks(position, names, fontsize=7)
    axis.set_ylim(0, 1)
    axis.set_title("EXP-002-THRESHOLD | AIRTLab validation | n=70")
    axis.legend()
    figure.tight_layout()
    figure.savefig(folder / "precision_recall_tradeoff.png", dpi=160)
    plt.close(figure)


def _markdown(path: Path, report: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ["# Eşik araması", "", "Canlı eşikler değiştirilmedi. Seçim eğitim kümesindedir.", ""]
    lines.append("| Aday | Eşik | Doğrulama F1 | Precision | Recall | Balanced accuracy | MCC |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for name, metrics in report["validation"].items():
        spec = metrics.get("spec") or {}
        lines.append(
            f"| {name} | {spec.get('threshold', 'canlı kural')} | {_n(metrics.get('f1'))} | {_n(metrics.get('precision'))} | {_n(metrics.get('recall'))} | {_n(metrics.get('balanced_accuracy'))} | {_n(metrics.get('mcc'))} |"
        )
    lines.append("")
    lines.append(f"Eğitim balanced accuracy kuralıyla aday: `{report['recommended_by_train_balanced_accuracy']}`.")
    lines.append("Bu aday canlı uygulamaya yazılmadı.")
    path.write_text("\n".join(lines), encoding="utf-8")


def _n(value) -> str:
    return "tanımsız" if value is None else f"{float(value):.3f}"


if __name__ == "__main__":
    main()
