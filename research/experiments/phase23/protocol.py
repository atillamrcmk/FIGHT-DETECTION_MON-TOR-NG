"""FAZ 23 seçim protokolü. Test ve eski doğrulama seçime girmez."""

from __future__ import annotations

import json
import random
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold

from research.experiments.exp001_baseline.metrics import classification_metrics, pr_auc, roc_auc
from research.experiments.exp002_threshold.search import load_split

SEED = 23
CONFIRM_FRACTION = 0.2
PRIMARY = "balanced_accuracy"
PROTOCOL = """
Birincil metrik balanced accuracy.
Seçim, eğitim gruplarının tohum 23 ile ayrılmış seçim bölümünde GroupKFold ile yapılır.
Onay bölümü bir kez skorlanır ve seçimi değiştirmez.
Eski doğrulama kümesi daha önce görüldü. Bağımsız doğrulama sayılmaz.
0.906 eşit ortalama sonucu seçim hedefi değildir.
Kilitli test okunmaz.
Kamera kimliği özellik olarak kullanılmaz.
""".strip()


def repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def development_rows(root: Path | None = None) -> tuple[list[dict], list[dict]]:
    root = root or repo_root()
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE"
    return load_split(source / "train_predictions.csv"), load_split(source / "validation_predictions.csv")


def assign_selection(train_rows: list[dict], seed: int = SEED) -> dict:
    labels = {}
    for row in train_rows:
        labels[row["incident_group_id"]] = row["label"]
    buckets = {"VIOLENT": [], "NON_VIOLENT": []}
    for group, label in labels.items():
        buckets[label].append(group)
    rng = random.Random(seed)
    confirm = []
    selection = []
    for label in ("VIOLENT", "NON_VIOLENT"):
        groups = sorted(buckets[label])
        rng.shuffle(groups)
        count = max(1, int(round(len(groups) * CONFIRM_FRACTION)))
        confirm.extend(groups[:count])
        selection.extend(groups[count:])
    if set(confirm) & set(selection):
        raise RuntimeError("Seçim ve onay grupları çakışıyor.")
    return {
        "seed": seed,
        "confirm_fraction": CONFIRM_FRACTION,
        "selection_groups": sorted(selection),
        "confirm_groups": sorted(confirm),
        "protocol": PROTOCOL,
    }


def split_path(root: Path | None = None) -> Path:
    root = root or repo_root()
    return root / "research" / "datasets" / "splits" / "phase23_selection_seed23.json"


def load_assignment(root: Path | None = None) -> dict:
    path = split_path(root)
    if not path.exists():
        train_rows, _validation = development_rows(root)
        payload = assign_selection(train_rows)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return json.loads(path.read_text(encoding="utf-8"))


def subset(rows: list[dict], groups: set[str]) -> list[dict]:
    return [row for row in rows if row["incident_group_id"] in groups]


def labels_of(rows: list[dict]) -> np.ndarray:
    return np.array([1 if row["label"] == "VIOLENT" else 0 for row in rows])


def groups_of(rows: list[dict]) -> np.ndarray:
    return np.array([row["incident_group_id"] for row in rows])


def brier(labels: np.ndarray, scores: np.ndarray) -> float:
    return float(np.mean((scores - labels) ** 2))


def metric_bundle(labels: np.ndarray, scores: np.ndarray, threshold: float = 0.5) -> dict:
    predicted = ["VIOLENT" if item >= threshold else "NON_VIOLENT" for item in scores]
    text = ["VIOLENT" if item == 1 else "NON_VIOLENT" for item in labels]
    metrics = classification_metrics(text, predicted)
    metrics["roc_auc"] = roc_auc(list(map(int, labels)), list(map(float, scores)))
    metrics["pr_auc"] = pr_auc(list(map(int, labels)), list(map(float, scores)))
    metrics["brier"] = brier(labels.astype(float), np.asarray(scores, dtype=float))
    return metrics


def logistic() -> LogisticRegression:
    return LogisticRegression(max_iter=2000, class_weight="balanced", random_state=42)


def group_oof(values: np.ndarray, labels: np.ndarray, groups: np.ndarray, splits: int = 5) -> tuple[np.ndarray, float]:
    scores = np.zeros(len(labels), dtype=float)
    fold_ba = []
    for train_index, held_index in GroupKFold(n_splits=splits).split(values, labels, groups):
        model = logistic()
        model.fit(values[train_index], labels[train_index])
        held = model.predict_proba(values[held_index])[:, 1]
        scores[held_index] = held
        fold_ba.append(metric_bundle(labels[held_index], held)["balanced_accuracy"])
    return scores, float(np.mean(fold_ba))


def fit_score(train_x, train_y, eval_x, eval_y) -> dict:
    model = logistic()
    model.fit(train_x, train_y)
    scores = model.predict_proba(eval_x)[:, 1]
    return metric_bundle(eval_y, scores)
