from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def save_figures(split: str, rows: list[dict], metrics: dict, camera_rows: list[dict], folder: Path, experiment_id: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    completed = [row for row in rows if row.get("status") == "COMPLETED" and row.get("prediction") in {"VIOLENT", "NON_VIOLENT"}]
    title = f"{experiment_id} | AIRTLab {split} | n={len(completed)}"
    _confusion(completed, metrics, folder / f"confusion_matrix_{split}.png", title)
    _roc(completed, folder / f"roc_{split}.png", title, metrics.get("roc_auc"))
    _pr(completed, folder / f"pr_{split}.png", title, metrics.get("pr_auc"))
    _risk_by_class(completed, folder / f"risk_by_class_{split}.png", title)
    _hist(completed, folder / f"risk_hist_{split}.png", title)
    _components(completed, folder / f"components_{split}.png", title)
    _camera_bars(completed, folder / f"camera_performance_{split}.png", title)
    _agreement(camera_rows, folder / f"camera_agreement_{split}.png", title)
    _runtime(completed, folder / f"runtime_{split}.png", title)
    plt.close("all")


def _confusion(rows: list[dict], metrics: dict, path: Path, title: str) -> None:
    counts = metrics
    matrix = np.array([[counts.get("tn") or 0, counts.get("fp") or 0], [counts.get("fn") or 0, counts.get("tp") or 0]])
    figure, axis = plt.subplots(figsize=(5.2, 4.4))
    image = axis.imshow(matrix, cmap="Blues")
    axis.set_xticks([0, 1], ["NON_VIOLENT", "VIOLENT"])
    axis.set_yticks([0, 1], ["NON_VIOLENT", "VIOLENT"])
    axis.set_xlabel("Tahmin")
    axis.set_ylabel("Video etiketi")
    axis.set_title(title, fontsize=9)
    for row in range(2):
        for col in range(2):
            axis.text(col, row, str(int(matrix[row, col])), ha="center", va="center")
    figure.colorbar(image, ax=axis, fraction=0.046)
    figure.tight_layout()
    figure.savefig(path, dpi=160)
    plt.close(figure)


def _curve_points(rows: list[dict], kind: str) -> tuple[list[float], list[float]]:
    pairs = []
    for row in rows:
        label = 1 if row["label"] == "VIOLENT" else 0
        pairs.append((float(row["max_risk_score"]), label))
    pairs.sort(key=lambda item: -item[0])
    total_pos = sum(label for _score, label in pairs)
    total_neg = len(pairs) - total_pos
    tp = fp = 0
    xs = [0.0]
    ys = [0.0 if kind == "pr" else 0.0]
    if kind == "roc":
        xs = [0.0]
        ys = [0.0]
    for score, label in pairs:
        if label == 1:
            tp += 1
        else:
            fp += 1
        if kind == "roc" and total_pos and total_neg:
            xs.append(fp / total_neg)
            ys.append(tp / total_pos)
        elif kind == "pr" and (tp + fp) and total_pos:
            xs.append(tp / total_pos)
            ys.append(tp / (tp + fp))
    return xs, ys


def _roc(rows: list[dict], path: Path, title: str, auc: float | None) -> None:
    xs, ys = _curve_points(rows, "roc")
    figure, axis = plt.subplots(figsize=(5.2, 4.4))
    axis.plot(xs, ys, color="#1f4e79")
    axis.plot([0, 1], [0, 1], color="#999999", linewidth=1)
    axis.set_xlabel("False positive rate")
    axis.set_ylabel("True positive rate")
    axis.set_title(f"{title}\nROC-AUC={_fmt(auc)}", fontsize=9)
    figure.tight_layout()
    figure.savefig(path, dpi=160)
    plt.close(figure)


def _pr(rows: list[dict], path: Path, title: str, auc: float | None) -> None:
    xs, ys = _curve_points(rows, "pr")
    figure, axis = plt.subplots(figsize=(5.2, 4.4))
    axis.plot(xs, ys, color="#8c3a00")
    axis.set_xlabel("Recall")
    axis.set_ylabel("Precision")
    axis.set_title(f"{title}\nPR-AUC={_fmt(auc)}", fontsize=9)
    figure.tight_layout()
    figure.savefig(path, dpi=160)
    plt.close(figure)


def _risk_by_class(rows: list[dict], path: Path, title: str) -> None:
    violent = [float(row["max_risk_score"]) for row in rows if row["label"] == "VIOLENT"]
    calm = [float(row["max_risk_score"]) for row in rows if row["label"] == "NON_VIOLENT"]
    figure, axis = plt.subplots(figsize=(5.4, 4.4))
    axis.boxplot([calm, violent], tick_labels=["NON_VIOLENT", "VIOLENT"], showfliers=False)
    axis.set_ylabel("Maksimum risk")
    axis.set_title(title, fontsize=9)
    figure.tight_layout()
    figure.savefig(path, dpi=160)
    plt.close(figure)


def _hist(rows: list[dict], path: Path, title: str) -> None:
    figure, axis = plt.subplots(figsize=(5.6, 4.4))
    for label, color in (("NON_VIOLENT", "#4c78a8"), ("VIOLENT", "#e45756")):
        values = [float(row["max_risk_score"]) for row in rows if row["label"] == label]
        axis.hist(values, bins=15, range=(0, 100), alpha=0.55, label=label, color=color)
    axis.axvline(40, color="#666666", linestyle="--", linewidth=1)
    axis.axvline(70, color="#111111", linestyle="--", linewidth=1)
    axis.set_xlabel("Maksimum risk")
    axis.legend(fontsize=8)
    axis.set_title(title, fontsize=9)
    figure.tight_layout()
    figure.savefig(path, dpi=160)
    plt.close(figure)


def _components(rows: list[dict], path: Path, title: str) -> None:
    keys = [
        "movement_score",
        "pose_agitation_score",
        "interaction_score",
        "clustering_score",
        "scene_motion_score",
        "fight_model_score",
    ]
    figure, axis = plt.subplots(figsize=(7.2, 4.6))
    data = []
    for key in keys:
        data.append([float((row.get("components_at_max") or {}).get(key) or 0.0) for row in rows])
    axis.boxplot(data, tick_labels=["hareket", "ajitasyon", "etkileşim", "küme", "sahne", "model"], showfliers=False)
    axis.set_title(title, fontsize=9)
    axis.tick_params(axis="x", labelrotation=20)
    figure.tight_layout()
    figure.savefig(path, dpi=160)
    plt.close(figure)


def _camera_bars(rows: list[dict], path: Path, title: str) -> None:
    from research.experiments.exp001_baseline.metrics import classification_metrics

    figure, axis = plt.subplots(figsize=(5.8, 4.4))
    names = []
    values = []
    for camera in ("CAM-01", "CAM-02"):
        subset = [row for row in rows if row.get("camera_id") == camera]
        metrics = classification_metrics([row["label"] for row in subset], [row["prediction"] for row in subset])
        names.append(camera)
        values.append(0.0 if metrics["f1"] is None else metrics["f1"])
    axis.bar(names, values, color="#1f4e79")
    axis.set_ylim(0, 1)
    axis.set_ylabel("F1")
    axis.set_title(title, fontsize=9)
    figure.tight_layout()
    figure.savefig(path, dpi=160)
    plt.close(figure)


def _agreement(rows: list[dict], path: Path, title: str) -> None:
    counts = {"both_correct": 0, "one_correct": 0, "both_wrong": 0}
    for row in rows:
        counts[row["outcome"]] = counts.get(row["outcome"], 0) + 1
    figure, axis = plt.subplots(figsize=(5.6, 4.4))
    labels = ["iki kamera doğru", "tek kamera doğru", "iki kamera yanlış"]
    axis.bar(labels, [counts["both_correct"], counts["one_correct"], counts["both_wrong"]], color="#2f6f4e")
    axis.set_title(title, fontsize=9)
    axis.tick_params(axis="x", labelrotation=15)
    figure.tight_layout()
    figure.savefig(path, dpi=160)
    plt.close(figure)


def _runtime(rows: list[dict], path: Path, title: str) -> None:
    values = [float(row["mean_fps"]) for row in rows if row.get("mean_fps")]
    figure, axis = plt.subplots(figsize=(5.4, 4.4))
    axis.hist(values, bins=15, color="#6b4c9a")
    axis.set_xlabel("İşleme FPS")
    axis.set_title(title, fontsize=9)
    figure.tight_layout()
    figure.savefig(path, dpi=160)
    plt.close(figure)


def _fmt(value: float | None) -> str:
    return "tanımsız" if value is None else f"{value:.3f}"
