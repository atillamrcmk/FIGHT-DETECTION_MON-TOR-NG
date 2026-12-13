"""Kısa zamansal evrişim. Video etiketiyle eğitilir. GRU sonucunun üzerine yazılmaz."""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn

from research.experiments.exp001_baseline.evaluate import dump_json
from research.experiments.exp002_threshold.search import load_split
from research.experiments.exp004_skeleton.train_gru import _evaluate, _load


class TemporalCNN(nn.Module):
    def __init__(self) -> None:
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv1d(51, 32, kernel_size=5, padding=2),
            nn.ReLU(),
            nn.Conv1d(32, 32, kernel_size=5, padding=2),
            nn.ReLU(),
        )
        self.head = nn.Linear(32, 1)

    def forward(self, sequence: torch.Tensor, lengths: torch.Tensor) -> torch.Tensor:
        hidden = self.net(sequence.transpose(1, 2))
        lengths = lengths.to(hidden.device)
        steps = hidden.shape[-1]
        mask = torch.arange(steps, device=hidden.device)[None, :] < lengths[:, None]
        hidden = hidden.masked_fill(~mask[:, None, :], 0.0)
        pooled = hidden.sum(dim=-1) / lengths.clamp(min=1).to(hidden.dtype)[:, None]
        return self.head(pooled).squeeze(1)


def main() -> None:
    root = Path(__file__).resolve().parents[3]
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE"
    cache = root / "research" / "datasets" / "pose_cache" / "yolov8n-pose-imgsz640-exp001"
    out = root / "research" / "results" / "EXP-004-TCN"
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
    model = TemporalCNN().to(device)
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
            loss = loss_fn(model(batch, lengths), labels)
            loss.backward()
            optimizer.step()
            total += float(loss.item()) * len(labels)
            seen += len(labels)
        metrics, scores = _evaluate(model, val_items, val_rows, device)
        history.append({"epoch": epoch, "train_loss": total / max(seen, 1), "validation_balanced_accuracy": metrics["balanced_accuracy"]})
        print(f"tcn epoch {epoch} ba {metrics['balanced_accuracy']}", flush=True)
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
    train_metrics, train_scores = _evaluate(model, train_items, train_rows, device)
    dump_json(
        out / "tcn_results.json",
        {
            "best_epoch": best["epoch"],
            "validation": best["metrics"],
            "history": history,
            "seconds": time.perf_counter() - started,
            "peak_vram_bytes": int(torch.cuda.max_memory_allocated()) if device.type == "cuda" else None,
            "train_in_sample": train_metrics,
            "skipped": ["ST-GCN", "PoseConv3D"],
            "skip_reason": "210 eğitim videosu ve video düzeyi etiket, grafik model için küçük. 6 GB bütçesi daha ağır iskelet modele ayrılmadı.",
            "note": "Zamansal evrişim video sınıfını tahmin eder. Olayın başlangıcı ölçülmedi.",
        },
    )
    (out / "val_scores.json").write_text(json.dumps(best["scores"]), encoding="utf-8")
    (out / "train_scores.json").write_text(json.dumps(train_scores), encoding="utf-8")
    print("tcn bitti", best["metrics"]["balanced_accuracy"])


def _batch(items, indexes, device):
    chosen = [items[index] for index in indexes]
    lengths = torch.tensor([len(item[0]) for item in chosen], dtype=torch.long, device=device)
    width = int(lengths.max())
    batch = torch.zeros(len(chosen), width, 51, device=device)
    labels = torch.tensor([item[1] for item in chosen], dtype=torch.float32, device=device)
    for index, (series, _label) in enumerate(chosen):
        batch[index, : len(series)] = torch.from_numpy(series).to(device)
    return batch, lengths, labels


if __name__ == "__main__":
    main()
