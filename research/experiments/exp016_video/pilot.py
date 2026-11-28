"""EXP-016 pilot. İki video, frozen R3D-18. Sıfırdan eğitim yok."""

from __future__ import annotations

import json
import time
from pathlib import Path

import cv2
import numpy as np
import torch
from torchvision.models.video import R3D_18_Weights, r3d_18

from research.experiments.phase23.protocol import development_rows, repo_root


def clip(path: Path) -> torch.Tensor:
    capture = cv2.VideoCapture(str(path))
    frames = []
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        frames.append(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    capture.release()
    indexes = [int(round(i * (len(frames) - 1) / 15)) for i in range(16)]
    chosen = [cv2.resize(frames[index], (128, 128), interpolation=cv2.INTER_AREA) for index in indexes]
    array = np.stack(chosen).astype(np.float32) / 255.0
    tensor = torch.from_numpy(array).permute(3, 0, 1, 2)
    mean = torch.tensor([0.43216, 0.394666, 0.37645]).view(3, 1, 1, 1)
    std = torch.tensor([0.22803, 0.22145, 0.216989]).view(3, 1, 1, 1)
    return (tensor - mean) / std


def main() -> None:
    root = repo_root()
    out = root / "research" / "results" / "EXP-016-VIDEO"
    out.mkdir(parents=True, exist_ok=True)
    target = out / "pilot.json"
    if target.exists():
        raise SystemExit(f"Sonuç korunuyor: {target}")
    weights = R3D_18_Weights.KINETICS400_V1
    model = r3d_18(weights=weights)
    model.fc = torch.nn.Identity()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = model.to(device).eval()
    train_rows, _validation = development_rows(root)
    manifest = {
        json.loads(line)["sample_id"]: json.loads(line)
        for line in (root / "research" / "datasets" / "manifests" / "airtlab.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    }
    torch.cuda.reset_peak_memory_stats()
    started = time.perf_counter()
    shape = None
    for row in train_rows[:2]:
        meta = manifest[row["sample_id"]]
        if meta["split"] == "test":
            raise RuntimeError("Test videosu yok.")
        tensor = clip(root / "research" / "datasets" / "raw" / "airtlab" / meta["relative_path"]).unsqueeze(0).to(device)
        with torch.no_grad():
            features = model(tensor)
        shape = list(features.shape)
    elapsed = time.perf_counter() - started
    payload = {
        "model": "r3d_18",
        "weights": str(weights),
        "license_note": "torchvision R3D_18_Weights.KINETICS400_V1. Kinetics clips have their own source terms. The checkpoint is the official torchvision file.",
        "feature_shape": shape,
        "parameters": int(sum(p.numel() for p in model.parameters())),
        "seconds_for_two_videos": elapsed,
        "peak_vram_bytes": int(torch.cuda.max_memory_allocated()),
        "videos_in_pilot": 2,
        "trained_from_scratch": False,
        "full_extraction": "deferred until the pilot memory is under 6 GB",
        "videomae": "not downloaded; a base checkpoint and an extra library would exceed the small-pilot limit",
        "test_used": False,
    }
    target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(payload)


if __name__ == "__main__":
    main()
