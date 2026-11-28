"""Küçük GRU. Video etiketiyle eğitilir. Kare düzeyinde doğruluk iddia edilmez."""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn

from research.experiments.exp001_baseline.evaluate import dump_json
from research.experiments.exp001_baseline.metrics import classification_metrics, pr_auc, roc_auc
from research.experiments.exp002_threshold.search import load_split


def _normalize(xy: np.ndarray, conf: np.ndarray) -> np.ndarray:
    # xy: (T, 4, 17, 2), conf: (T, 4, 17) -> (T, 51) using the highest-ranked person
    person_xy = xy[:, 0]
    person_conf = conf[:, 0]
    visible = person_conf >= 0.25
    center = np.zeros((len(person_xy), 2), dtype=np.float32)
    scale = np.ones(len(person_xy), dtype=np.float32)
    for index in range(len(person_xy)):
        points = person_xy[index][visible[index]]
        if len(points):
            center[index] = points.mean(axis=0)
        shoulder = person_xy[index, 5] if person_conf[index, 5] >= 0.25 else None
        hip = person_xy[index, 11] if person_conf[index, 11] >= 0.25 else None
        if shoulder is not None and hip is not None:
            length = float(np.linalg.norm(shoulder - hip))
            if length > 1:
                scale[index] = length
    shifted = (person_xy - center[:, None, :]) / scale[:, None, None]
    shifted = np.where(visible[..., None], shifted, 0.0)
    return np.concatenate([shifted.reshape(len(person_xy), -1), person_conf], axis=1).astype(np.float32)


class GRUClassifier(nn.Module):
    def __init__(self) -> None:
        super().__init__()
        self.gru = nn.GRU(input_size=51, hidden_size=64, batch_first=True)
        self.head = nn.Linear(64, 1)

    def forward(self, sequence: torch.Tensor, lengths: torch.Tensor) -> torch.Tensor:
        packed = nn.utils.rnn.pack_padded_sequence(sequence, lengths.cpu(), batch_first=True, enforce_sorted=False)
        _output, hidden = self.gru(packed)
        return self.head(hidden[-1]).squeeze(1)


def _load(cache: Path, rows: list[dict]) -> list[tuple[np.ndarray, int]]:
    items = []
    for row in rows:
        data = np.load(cache / f"{row['sample_id']}.npz")
        series = _normalize(data["xy"], data["conf"])
        if len(series) == 0:
            series = np.zeros((1, 51), dtype=np.float32)
        items.append((series, 1 if row["label"] == "VIOLENT" else 0))
    return items


def _batch(items, indexes, device):
    chosen = [items[index] for index in indexes]
    lengths = torch.tensor([len(item[0]) for item in chosen], dtype=torch.long)
    width = int(lengths.max())
    batch = torch.zeros(len(chosen), width, 51, device=device)
    labels = torch.tensor([item[1] for item in chosen], dtype=torch.float32, device=device)
    for index, (series, _label) in enumerate(chosen):
        batch[index, : len(series)] = torch.from_numpy(series).to(device)
    return batch, lengths, labels


def main() -> None:
    root = Path(__file__).resolve().parents[3]
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE"
    cache = root / "research" / "datasets" / "pose_cache" / "yolov8n-pose-imgsz640-exp001"
    out = root / "research" / "results" / "EXP-004-GRU"
    if out.exists():
        raise SystemExit(f"Var olan sonuç korunuyor: {out}")
    out.mkdir(parents=True)
    train_rows = load_split(source / "train_predictions.csv")
    val_rows = load_split(source / "validation_predictions.csv")
    train_items = _load(cache, train_rows)
    val_items = _load(cache, val_rows)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()
    torch.manual_seed(42)
    model = GRUClassifier().to(device)
    positive = sum(item[1] for item in train_items)
    negative = len(train_items) - positive
    loss_fn = nn.BCEWithLogitsLoss(pos_weight=torch.tensor([negative / max(positive, 1)], device=device))
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
    best = None
    history = []
    started = time.perf_counter()
    patience = 0
    for epoch in range(1, 13):
        model.train()
        order = np.random.default_rng(42 + epoch).permutation(len(train_items))
        total = 0.0
        seen = 0
        for start in range(0, len(order), 16):
            batch, lengths, labels = _batch(train_items, order[start:start + 16], device)
            optimizer.zero_grad()
            logits = model(batch, lengths)
            loss = loss_fn(logits, labels)
            loss.backward()
            optimizer.step()
            total += float(loss.item()) * len(labels)
            seen += len(labels)
        metrics, scores = _evaluate(model, val_items, val_rows, device)
        history.append({"epoch": epoch, "train_loss": total / max(seen, 1), "validation": metrics})
        print(f"epoch {epoch} ba {metrics['balanced_accuracy']}", flush=True)
        score = metrics["balanced_accuracy"] or -1
        if best is None or score > best["score"]:
            best = {"score": score, "epoch": epoch, "metrics": metrics, "scores": scores}
            torch.save({"state": model.state_dict(), "epoch": epoch}, out / "best.pt")
            patience = 0
        else:
            patience += 1
            if patience >= 3:
                break
    torch.save({"state": model.state_dict(), "epoch": history[-1]["epoch"]}, out / "last.pt")
    model.load_state_dict(torch.load(out / "best.pt", map_location=device, weights_only=False)["state"])
    _train_metrics, train_scores = _evaluate(model, train_items, train_rows, device)
    peak = int(torch.cuda.max_memory_allocated()) if device.type == "cuda" else None
    dump_json(
        out / "gru_results.json",
        {
            "best_epoch": best["epoch"],
            "validation": best["metrics"],
            "history": [{key: value for key, value in item.items() if key != "scores"} for item in history],
            "seconds": time.perf_counter() - started,
            "peak_vram_bytes": peak,
            "device": str(device),
            "train_in_sample": _train_metrics,
            "epoch_selection": "Doğrulama balanced accuracy. Raporlanan doğrulama metriği epoch seçiminde kullanılmıştır.",
            "note": "Video sınıflandırması. Zamansal lokalizasyon doğruluğu ölçülmedi. Eksik eklemler sıfırlandı ve conf kanalı saklandı. Eğitim metrikleri aynı verilere yeniden bakıldığı için iyimserdir.",
        },
    )
    (out / "val_scores.json").write_text(json.dumps(best["scores"]), encoding="utf-8")
    (out / "train_scores.json").write_text(json.dumps(train_scores), encoding="utf-8")
    print("gru bitti", best["metrics"]["balanced_accuracy"])


def _evaluate(model, items, rows, device):
    model.eval()
    scores = []
    with torch.no_grad():
        for start in range(0, len(items), 16):
            batch, lengths, _labels = _batch(items, list(range(start, min(start + 16, len(items)))), device)
            scores.extend(torch.sigmoid(model(batch, lengths)).cpu().tolist())
    binary = [1 if row["label"] == "VIOLENT" else 0 for row in rows]
    predictions = ["VIOLENT" if score >= 0.5 else "NON_VIOLENT" for score in scores]
    metrics = classification_metrics([row["label"] for row in rows], predictions)
    metrics["roc_auc"] = roc_auc(binary, scores)
    metrics["pr_auc"] = pr_auc(binary, scores)
    return metrics, {row["sample_id"]: float(score) for row, score in zip(rows, scores)}


if __name__ == "__main__":
    main()
