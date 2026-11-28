"""EXP-009 ve EXP-010. Gömüler hazırsa çalışır. Test kümesi okunmaz."""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold

from research.experiments.exp001_baseline.evaluate import dump_json
from research.experiments.exp001_baseline.metrics import classification_metrics, pr_auc, roc_auc
from research.experiments.exp002_threshold.search import load_split

PROTOCOL = "Birincil metrik eğitim kümesindeki GroupKFold balanced accuracy. Doğrulama bir kez raporlanır. Test yok."


def labels_of(rows):
    return np.array([1 if row["label"] == "VIOLENT" else 0 for row in rows])


def groups_of(rows):
    return np.array([row["incident_group_id"] for row in rows])


def load_embeddings(cache: Path, rows, frames: int) -> np.ndarray:
    arrays = []
    for row in rows:
        array = np.load(cache / f"{row['sample_id']}.npz")["embedding"]
        indexes = [int(round(i * (len(array) - 1) / (frames - 1))) for i in range(frames)]
        arrays.append(array[indexes])
    return np.stack(arrays).astype(np.float32)


def metrics_from(labels, predicted, scores) -> dict:
    text_y = ["VIOLENT" if item == 1 else "NON_VIOLENT" for item in labels]
    text_p = ["VIOLENT" if item == 1 else "NON_VIOLENT" for item in predicted]
    metrics = classification_metrics(text_y, text_p)
    metrics["roc_auc"] = roc_auc(list(labels), list(scores))
    metrics["pr_auc"] = pr_auc(list(labels), list(scores))
    return metrics


def pool_cv(values, labels, groups, mode: str) -> tuple[float, list[float]]:
    pooled = values.mean(axis=1) if mode == "mean" else values.max(axis=1)
    scores = []
    for train_index, held_index in GroupKFold(n_splits=5).split(pooled, labels, groups):
        model = LogisticRegression(max_iter=400, class_weight="balanced", random_state=42)
        model.fit(pooled[train_index], labels[train_index])
        predicted = model.predict(pooled[held_index])
        metrics = classification_metrics(
            ["VIOLENT" if item == 1 else "NON_VIOLENT" for item in labels[held_index]],
            ["VIOLENT" if item == 1 else "NON_VIOLENT" for item in predicted],
        )
        scores.append(float(metrics["balanced_accuracy"] or 0.0))
    return float(np.mean(scores)), scores


class SequenceHead(torch.nn.Module):
    def __init__(self, kind: str):
        super().__init__()
        self.kind = kind
        if kind == "gru":
            self.temporal = torch.nn.GRU(1280, 32, batch_first=True)
            self.head = torch.nn.Linear(32, 1)
        elif kind == "attention":
            self.score = torch.nn.Linear(1280, 1)
            self.head = torch.nn.Linear(1280, 1)
        else:
            layer = torch.nn.TransformerEncoderLayer(
                d_model=1280, nhead=4, dim_feedforward=256, dropout=0.1, batch_first=True
            )
            self.temporal = torch.nn.TransformerEncoder(layer, num_layers=1)
            self.head = torch.nn.Linear(1280, 1)

    def forward(self, values):
        if self.kind == "gru":
            output, _hidden = self.temporal(values)
            return self.head(output[:, -1]).squeeze(-1)
        if self.kind == "attention":
            weights = torch.softmax(self.score(values).squeeze(-1), dim=1)
            pooled = (values * weights.unsqueeze(-1)).sum(dim=1)
            return self.head(pooled).squeeze(-1)
        encoded = self.temporal(values)
        return self.head(encoded.mean(dim=1)).squeeze(-1)


def sequence_fold(values, labels, groups, kind: str, epochs: int = 25) -> dict:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    fold_scores = []
    curves = []
    for train_index, held_index in GroupKFold(n_splits=5).split(values, labels, groups):
        model = SequenceHead(kind).to(device)
        optimizer = torch.optim.Adam(model.parameters(), lr=1e-3, weight_decay=1e-3)
        loss_fn = torch.nn.BCEWithLogitsLoss(
            pos_weight=torch.tensor([(labels[train_index] == 0).sum() / max((labels[train_index] == 1).sum(), 1)], device=device)
        )
        train_x = torch.tensor(values[train_index], device=device)
        train_y = torch.tensor(labels[train_index], dtype=torch.float32, device=device)
        held_x = torch.tensor(values[held_index], device=device)
        history = []
        for _epoch in range(epochs):
            model.train()
            optimizer.zero_grad()
            loss = loss_fn(model(train_x), train_y)
            loss.backward()
            optimizer.step()
            model.eval()
            with torch.no_grad():
                logits = model(held_x).detach().cpu().numpy()
            predicted = (logits >= 0).astype(int)
            metric = classification_metrics(
                ["VIOLENT" if item == 1 else "NON_VIOLENT" for item in labels[held_index]],
                ["VIOLENT" if item == 1 else "NON_VIOLENT" for item in predicted],
            )
            history.append(float(metric["balanced_accuracy"] or 0.0))
        fold_scores.append(history[-1])
        curves.append(history)
    return {
        "train_group_kfold_balanced_accuracy": float(np.mean(fold_scores)),
        "folds": fold_scores,
        "mean_curve": np.mean(curves, axis=0).tolist(),
        "parameter_count": sum(p.numel() for p in SequenceHead(kind).parameters()),
        "note": "Skor son epoch'tur. Held-out kat üzerinde en iyi epoch seçilmedi.",
    }


def fit_sequence_validation(train_values, train_labels, val_values, val_labels, kind: str, epochs: int = 25) -> dict:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = SequenceHead(kind).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3, weight_decay=1e-3)
    positive = max(int((train_labels == 1).sum()), 1)
    negative = int((train_labels == 0).sum())
    loss_fn = torch.nn.BCEWithLogitsLoss(pos_weight=torch.tensor([negative / positive], device=device))
    train_x = torch.tensor(train_values, device=device)
    train_y = torch.tensor(train_labels, dtype=torch.float32, device=device)
    for _epoch in range(epochs):
        model.train()
        optimizer.zero_grad()
        loss = loss_fn(model(train_x), train_y)
        loss.backward()
        optimizer.step()
    model.eval()
    with torch.no_grad():
        logits = model(torch.tensor(val_values, device=device)).detach().cpu().numpy()
    scores = 1.0 / (1.0 + np.exp(-logits))
    predicted = (logits >= 0).astype(int)
    return metrics_from(val_labels, predicted, scores)


def fit_pool_validation(train_values, train_labels, val_values, val_labels, mode: str) -> dict:
    train_pooled = train_values.mean(axis=1) if mode == "mean" else train_values.max(axis=1)
    val_pooled = val_values.mean(axis=1) if mode == "mean" else val_values.max(axis=1)
    model = LogisticRegression(max_iter=400, class_weight="balanced", random_state=42)
    model.fit(train_pooled, train_labels)
    scores = model.predict_proba(val_pooled)[:, 1]
    predicted = model.predict(val_pooled)
    return metrics_from(val_labels, predicted, scores)


def main() -> None:
    root = Path(__file__).resolve().parents[3]
    cache = root / "research" / "datasets" / "embedding_cache" / "efficientnet_b0_16"
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE"
    out = root / "research" / "results" / "EXP-010-TEMPORAL-RGB"
    if (out / "temporal_results.json").exists():
        raise SystemExit(f"Var olan sonuç korunuyor: {out}")
    train_rows = load_split(source / "train_predictions.csv")
    val_rows = load_split(source / "validation_predictions.csv")
    if not (cache / f"{train_rows[0]['sample_id']}.npz").exists():
        raise SystemExit("Gömü önbelleği hazır değil.")
    out.mkdir(parents=True, exist_ok=True)
    train_y = labels_of(train_rows)
    val_y = labels_of(val_rows)
    train_groups = groups_of(train_rows)
    rows = []
    started = time.perf_counter()
    for frames in (4, 8, 16):
        train_x = load_embeddings(cache, train_rows, frames)
        val_x = load_embeddings(cache, val_rows, frames)
        for mode in ("mean", "max"):
            mean_score, folds = pool_cv(train_x, train_y, train_groups, mode)
            validation = fit_pool_validation(train_x, train_y, val_x, val_y, mode)
            rows.append(
                {
                    "frames": frames,
                    "head": mode,
                    "train_group_kfold_balanced_accuracy": mean_score,
                    "folds": folds,
                    "validation": validation,
                    "parameter_count": 1280 + 1,
                }
            )
            print(frames, mode, mean_score, validation["balanced_accuracy"], flush=True)
        if frames == 16:
            for kind in ("gru", "attention", "transformer"):
                result = sequence_fold(train_x, train_y, train_groups, kind)
                validation = fit_sequence_validation(train_x, train_y, val_x, val_y, kind)
                rows.append({"frames": frames, "head": kind, **result, "validation": validation})
                print(frames, kind, result["train_group_kfold_balanced_accuracy"], flush=True)
    rows_sorted = sorted(rows, key=lambda item: item["train_group_kfold_balanced_accuracy"], reverse=True)
    payload = {
        "protocol": PROTOCOL,
        "cache": str(cache),
        "results": rows,
        "selected_by_train_cv": rows_sorted[0],
        "seconds": time.perf_counter() - started,
        "test_used": False,
    }
    dump_json(out / "temporal_results.json", payload)
    print("rgb seçilen", rows_sorted[0]["head"], rows_sorted[0].get("train_group_kfold_balanced_accuracy") or rows_sorted[0].get("mean_best_balanced_accuracy"))


if __name__ == "__main__":
    main()
