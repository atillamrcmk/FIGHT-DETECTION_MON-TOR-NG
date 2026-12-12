"""8 karelik küçük CNN. Büyük video modelleri indirilmedi."""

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


class SmallVideoCNN(nn.Module):
    def __init__(self) -> None:
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv2d(3, 16, 3, stride=2, padding=1),
            nn.ReLU(),
            nn.Conv2d(16, 32, 3, stride=2, padding=1),
            nn.ReLU(),
            nn.AdaptiveAvgPool2d(1),
        )
        self.head = nn.Linear(32, 1)

    def forward(self, video: torch.Tensor) -> torch.Tensor:
        # video: (B, T, H, W, 3)
        batch, steps, height, width, channels = video.shape
        flat = video.permute(0, 1, 4, 2, 3).reshape(batch * steps, channels, height, width)
        features = self.conv(flat).reshape(batch, steps, -1).mean(dim=1)
        return self.head(features).squeeze(1)


def _load(cache: Path, rows: list[dict]):
    items = []
    for row in rows:
        data = np.load(cache / f"{row['sample_id']}.npz")
        rgb = data["rgb"].astype(np.float32) / 255.0
        if len(rgb) == 0:
            rgb = np.zeros((8, 90, 160, 3), dtype=np.float32)
        if len(rgb) < 8:
            pad = np.repeat(rgb[:1], 8 - len(rgb), axis=0)
            rgb = np.concatenate([rgb, pad], axis=0)
        items.append((rgb[:8], 1 if row["label"] == "VIOLENT" else 0))
    return items


def main() -> None:
    root = Path(__file__).resolve().parents[3]
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE"
    cache = root / "research" / "datasets" / "pose_cache" / "yolov8n-pose-imgsz640-exp001"
    out = root / "research" / "results" / "EXP-005-RGB-SMALL"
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
    model = SmallVideoCNN().to(device)
    positive = sum(item[1] for item in train_items)
    negative = len(train_items) - positive
    loss_fn = nn.BCEWithLogitsLoss(pos_weight=torch.tensor([negative / max(positive, 1)], device=device))
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
    best = None
    history = []
    started = time.perf_counter()
    patience = 0
    for epoch in range(1, 11):
        model.train()
        order = np.random.default_rng(42 + epoch).permutation(len(train_items))
        for start in range(0, len(order), 16):
            batch_items = [train_items[index] for index in order[start:start + 16]]
            video = torch.tensor(np.stack([item[0] for item in batch_items]), device=device)
            labels = torch.tensor([item[1] for item in batch_items], dtype=torch.float32, device=device)
            optimizer.zero_grad()
            loss = loss_fn(model(video), labels)
            loss.backward()
            optimizer.step()
        metrics, scores = _evaluate(model, val_items, val_rows, device)
        history.append({"epoch": epoch, "validation_balanced_accuracy": metrics["balanced_accuracy"]})
        print(f"rgb epoch {epoch} ba {metrics['balanced_accuracy']}", flush=True)
        score = metrics["balanced_accuracy"] or -1
        if best is None or score > best["score"]:
            best = {"score": score, "epoch": epoch, "metrics": metrics, "scores": scores}
            torch.save(model.state_dict(), out / "best.pt")
            patience = 0
        else:
            patience += 1
            if patience >= 3:
                break
    torch.save(model.state_dict(), out / "last.pt")
    model.load_state_dict(torch.load(out / "best.pt", map_location=device, weights_only=False))
    train_metrics, train_scores = _evaluate(model, train_items, train_rows, device)
    dump_json(
        out / "rgb_results.json",
        {
            "best_epoch": best["epoch"],
            "validation": best["metrics"],
            "history": history,
            "seconds": time.perf_counter() - started,
            "peak_vram_bytes": int(torch.cuda.max_memory_allocated()) if device.type == "cuda" else None,
            "skipped_models": ["SlowFast", "VideoMAE", "R(2+1)D"],
            "train_in_sample": train_metrics,
            "epoch_selection": "Doğrulama balanced accuracy. Raporlanan doğrulama metriği epoch seçiminde kullanılmıştır.",
            "skip_reason": "6 GB VRAM ve süre bütçesi. Büyük ağırlık indirilmedi. Bu küçük CNN sıfırdan eğitildi. Eğitim metrikleri iyimserdir.",
        },
    )
    (out / "val_scores.json").write_text(json.dumps(best["scores"]), encoding="utf-8")
    (out / "train_scores.json").write_text(json.dumps(train_scores), encoding="utf-8")
    print("rgb bitti", best["metrics"]["balanced_accuracy"])


def _evaluate(model, items, rows, device):
    model.eval()
    scores = []
    with torch.no_grad():
        for start in range(0, len(items), 16):
            batch_items = items[start:start + 16]
            video = torch.tensor(np.stack([item[0] for item in batch_items]), device=device)
            scores.extend(torch.sigmoid(model(video)).cpu().tolist())
    binary = [1 if row["label"] == "VIOLENT" else 0 for row in rows]
    predictions = ["VIOLENT" if score >= 0.5 else "NON_VIOLENT" for score in scores]
    metrics = classification_metrics([row["label"] for row in rows], predictions)
    metrics["roc_auc"] = roc_auc(binary, scores)
    metrics["pr_auc"] = pr_auc(binary, scores)
    return metrics, {row["sample_id"]: float(score) for row, score in zip(rows, scores)}


if __name__ == "__main__":
    main()
