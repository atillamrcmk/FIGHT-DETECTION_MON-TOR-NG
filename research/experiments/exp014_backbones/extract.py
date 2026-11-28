"""Seçim ve onay videoları için 16 karelik gömü. Test videosu yok. Eski önbelleğin üzerine yazmaz."""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import cv2
import numpy as np
import torch
from torchvision.models import (
    EfficientNet_B0_Weights,
    MobileNet_V3_Large_Weights,
    ResNet18_Weights,
    efficientnet_b0,
    mobilenet_v3_large,
    resnet18,
)

from research.experiments.phase23.protocol import development_rows, repo_root

MODELS = {
    "efficientnet_b0_32": (efficientnet_b0, EfficientNet_B0_Weights.IMAGENET1K_V1, 32),
    "mobilenet_v3_large_16": (mobilenet_v3_large, MobileNet_V3_Large_Weights.IMAGENET1K_V1, 16),
    "resnet18_16": (resnet18, ResNet18_Weights.IMAGENET1K_V1, 16),
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sample_frames(path: Path, count: int) -> np.ndarray:
    capture = cv2.VideoCapture(str(path))
    frames = []
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        frames.append(cv2.cvtColor(cv2.resize(frame, (224, 224), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB))
    capture.release()
    if not frames:
        return np.zeros((count, 224, 224, 3), dtype=np.uint8)
    indexes = [int(round(i * (len(frames) - 1) / (count - 1))) for i in range(count)]
    return np.stack([frames[index] for index in indexes])


def build(name: str, device: torch.device):
    factory, weights, frames = MODELS[name]
    model = factory(weights=weights)
    if name.startswith("resnet"):
        model.fc = torch.nn.Identity()
    else:
        model.classifier = torch.nn.Identity()
    return model.to(device).eval(), weights.transforms(), frames, weights


def main() -> None:
    root = repo_root()
    train_rows, validation_rows = development_rows(root)
    rows = train_rows + validation_rows
    manifest = {
        json.loads(line)["sample_id"]: json.loads(line)
        for line in (root / "research" / "datasets" / "manifests" / "airtlab.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    }
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    started = time.perf_counter()
    for name in MODELS:
        model, transform, frames, weights = build(name, device)
        out = root / "research" / "datasets" / "embedding_cache" / name
        out.mkdir(parents=True, exist_ok=True)
        done = 0
        torch.cuda.reset_peak_memory_stats() if device.type == "cuda" else None
        for row in rows:
            meta = manifest[row["sample_id"]]
            if meta["split"] == "test":
                raise RuntimeError("Test videosu gömülenemez.")
            target = out / f"{row['sample_id']}.npz"
            if target.exists():
                done += 1
                continue
            batch = sample_frames(root / "research" / "datasets" / "raw" / "airtlab" / meta["relative_path"], frames)
            tensor = torch.stack([transform(torch.from_numpy(frame).permute(2, 0, 1)) for frame in batch]).to(device)
            with torch.no_grad():
                embedding = model(tensor).detach().cpu().numpy().astype(np.float32)
            np.savez_compressed(
                target,
                embedding=embedding,
                sha256=np.array(meta["sha256"]),
                config=np.array(f"{name},{weights},{frames},224,frozen,fp32"),
            )
            done += 1
            if done % 40 == 0:
                print(name, done, flush=True)
        weight_file = next(Path(torch.hub.get_dir()).rglob(f"*{weights.url.split('/')[-1]}"), None)
        meta_out = {
            "model": name,
            "weights": str(weights),
            "frames": frames,
            "videos": done,
            "weight_sha256": sha256(weight_file) if weight_file else None,
            "peak_vram_bytes": int(torch.cuda.max_memory_allocated()) if device.type == "cuda" else None,
            "seconds": time.perf_counter() - started,
            "test_used": False,
        }
        (out / "cache_meta.json").write_text(json.dumps(meta_out, indent=2), encoding="utf-8")
        print("cache", name, done, flush=True)
        del model
        torch.cuda.empty_cache()


if __name__ == "__main__":
    main()
