"""Tek kat, tek epoch. Son EfficientNet bloğu. Seçime girmez."""

from __future__ import annotations

import json
import time
from pathlib import Path

import cv2
import numpy as np
import torch
from sklearn.model_selection import GroupKFold
from torchvision.models import EfficientNet_B0_Weights, efficientnet_b0

from research.experiments.phase23.protocol import development_rows, labels_of, load_assignment, metric_bundle, repo_root, subset


def frames_of(path: Path) -> list[np.ndarray]:
    capture = cv2.VideoCapture(str(path))
    frames = []
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        frames.append(cv2.cvtColor(cv2.resize(frame, (224, 224), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB))
    capture.release()
    if not frames:
        frames = [np.zeros((224, 224, 3), dtype=np.uint8)]
    indexes = [int(round(i * (len(frames) - 1) / 7)) for i in range(8)]
    return [frames[index] for index in indexes]


def batch(frames, transform, device):
    tensors = [transform(torch.from_numpy(frame).permute(2, 0, 1)) for frame in frames]
    return torch.stack(tensors).to(device)


def main() -> None:
    root = repo_root()
    out = root / "research" / "results" / "EXP-013-EFFICIENTNET-OPT" / "finetune_pilot.json"
    if out.exists():
        raise SystemExit(f"Sonuç korunuyor: {out}")
    assignment = load_assignment(root)
    train_rows, _validation = development_rows(root)
    selection = subset(train_rows, set(assignment["selection_groups"]))
    manifest = {
        json.loads(line)["sample_id"]: json.loads(line)
        for line in (root / "research" / "datasets" / "manifests" / "airtlab.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    }
    labels = labels_of(selection)
    groups = np.array([row["incident_group_id"] for row in selection])
    train_index, held_index = next(GroupKFold(n_splits=5).split(np.zeros(len(selection)), labels, groups))
    weights = EfficientNet_B0_Weights.IMAGENET1K_V1
    model = efficientnet_b0(weights=weights)
    for parameter in model.parameters():
        parameter.requires_grad = False
    for parameter in model.features[-1].parameters():
        parameter.requires_grad = True
    model.classifier[1] = torch.nn.Linear(model.classifier[1].in_features, 1)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = model.to(device)
    transform = weights.transforms()
    optimizer = torch.optim.Adam((parameter for parameter in model.parameters() if parameter.requires_grad), lr=1e-4)
    loss_fn = torch.nn.BCEWithLogitsLoss()
    started = time.perf_counter()
    model.train()
    for index in train_index:
        row = selection[int(index)]
        meta = manifest[row["sample_id"]]
        if meta["split"] == "test":
            raise RuntimeError("Test videosu yok.")
        image = batch(frames_of(root / "research" / "datasets" / "raw" / "airtlab" / meta["relative_path"]), transform, device)
        optimizer.zero_grad()
        pooled = model(image).mean()
        loss = loss_fn(pooled.view(1), torch.tensor([float(labels[int(index)])], device=device))
        loss.backward()
        optimizer.step()
    model.eval()
    scores = []
    held_labels = []
    with torch.no_grad():
        for index in held_index:
            row = selection[int(index)]
            meta = manifest[row["sample_id"]]
            image = batch(frames_of(root / "research" / "datasets" / "raw" / "airtlab" / meta["relative_path"]), transform, device)
            probability = torch.sigmoid(model(image).mean()).item()
            scores.append(probability)
            held_labels.append(int(labels[int(index)]))
    metrics = metric_bundle(np.array(held_labels), np.array(scores))
    payload = {
        "status": "pilot_one_fold_one_epoch",
        "unfrozen": "features[-1] and classifier",
        "frames": 8,
        "learning_rate": 1e-4,
        "held_out_balanced_accuracy": metrics["balanced_accuracy"],
        "held_out_brier": metrics["brier"],
        "held_videos": len(held_labels),
        "seconds": time.perf_counter() - started,
        "peak_vram_bytes": int(torch.cuda.max_memory_allocated()) if device.type == "cuda" else None,
        "entered_selection": False,
        "reason": "One fold and one epoch cannot replace the frozen selection cross-validation.",
        "test_used": False,
    }
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(payload["held_out_balanced_accuracy"], payload["seconds"])


if __name__ == "__main__":
    main()
