"""Frozen R3D-18 gömüleri. Pilot bellek sınırın altında kaldığı için tam geliştirme kümesi."""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import torch
from torchvision.models.video import R3D_18_Weights, r3d_18

from research.experiments.exp016_video.pilot import clip
from research.experiments.phase23.protocol import development_rows, repo_root


def main() -> None:
    root = repo_root()
    out = root / "research" / "datasets" / "embedding_cache" / "r3d_18_16"
    out.mkdir(parents=True, exist_ok=True)
    train_rows, validation_rows = development_rows(root)
    rows = train_rows + validation_rows
    manifest = {
        json.loads(line)["sample_id"]: json.loads(line)
        for line in (root / "research" / "datasets" / "manifests" / "airtlab.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    }
    weights = R3D_18_Weights.KINETICS400_V1
    model = r3d_18(weights=weights)
    model.fc = torch.nn.Identity()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = model.to(device).eval()
    torch.cuda.reset_peak_memory_stats()
    started = time.perf_counter()
    done = 0
    for row in rows:
        meta = manifest[row["sample_id"]]
        if meta["split"] == "test":
            raise RuntimeError("Test videosu yok.")
        target = out / f"{row['sample_id']}.npz"
        if target.exists():
            done += 1
            continue
        tensor = clip(root / "research" / "datasets" / "raw" / "airtlab" / meta["relative_path"]).unsqueeze(0).to(device)
        with torch.no_grad():
            features = model(tensor).detach().cpu().numpy().astype(np.float32)
        np.savez_compressed(target, embedding=features, sha256=np.array(meta["sha256"]), config=np.array("r3d_18_kinetics400_v1,16,128,frozen"))
        done += 1
        if done % 40 == 0:
            print("r3d", done, flush=True)
    meta_out = {
        "videos": done,
        "seconds": time.perf_counter() - started,
        "peak_vram_bytes": int(torch.cuda.max_memory_allocated()),
        "parameters": int(sum(p.numel() for p in model.parameters())),
        "test_used": False,
    }
    (out / "cache_meta.json").write_text(json.dumps(meta_out, indent=2), encoding="utf-8")
    print("r3d done", done)


if __name__ == "__main__":
    main()
