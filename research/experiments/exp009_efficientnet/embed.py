"""Eğitim ve doğrulama videolarından EfficientNet-B0 gömüleri. Test videosu yok."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
import torch
from torchvision.models import EfficientNet_B0_Weights, efficientnet_b0

from research.experiments.exp002_threshold.search import load_split

CONFIG = "efficientnet_b0_imagenet1k_v1,frames=16,resize=224,frozen,fp32"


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
        frames.append(frame)
    capture.release()
    if not frames:
        return np.zeros((count, 224, 224, 3), dtype=np.uint8)
    indexes = [int(round(i * (len(frames) - 1) / (count - 1))) for i in range(count)]
    chosen = []
    for index in indexes:
        image = cv2.resize(frames[index], (224, 224), interpolation=cv2.INTER_AREA)
        chosen.append(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
    return np.stack(chosen)


def main() -> None:
    root = Path(__file__).resolve().parents[3]
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE"
    out = root / "research" / "datasets" / "embedding_cache" / "efficientnet_b0_16"
    out.mkdir(parents=True, exist_ok=True)
    rows = load_split(source / "train_predictions.csv") + load_split(source / "validation_predictions.csv")
    manifest = {
        json.loads(line)["sample_id"]: json.loads(line)
        for line in (root / "research" / "datasets" / "manifests" / "airtlab.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    }
    weights = EfficientNet_B0_Weights.IMAGENET1K_V1
    model = efficientnet_b0(weights=weights)
    model.classifier = torch.nn.Identity()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = model.to(device).eval()
    transform = weights.transforms()
    done = 0
    for row in rows:
        meta = manifest[row["sample_id"]]
        if meta["split"] == "test":
            raise RuntimeError("Test videosu gömülenemez.")
        target = out / f"{row['sample_id']}.npz"
        if target.exists():
            done += 1
            continue
        frames = sample_frames(root / "research" / "datasets" / "raw" / "airtlab" / meta["relative_path"], 16)
        batch = torch.stack([transform(torch.from_numpy(frame).permute(2, 0, 1)) for frame in frames]).to(device)
        with torch.no_grad():
            embedding = model(batch).detach().cpu().numpy().astype(np.float32)
        np.savez_compressed(target, embedding=embedding, sha256=np.array(meta["sha256"]), config=np.array(CONFIG))
        done += 1
        if done % 20 == 0:
            print(f"embed {done}/{len(rows)}", flush=True)
    weight_file = None
    for path in Path(torch.hub.get_dir()).rglob("*.pth"):
        if "efficientnet" in path.name.lower():
            weight_file = path
            break
    meta_out = {
        "config": CONFIG,
        "videos": done,
        "weight_sha256": sha256(weight_file) if weight_file else None,
        "weight_path": str(weight_file) if weight_file else None,
        "license_note": "torchvision EfficientNet_B0_Weights.IMAGENET1K_V1. Test kümesi yazılmadı.",
    }
    (out / "cache_meta.json").write_text(json.dumps(meta_out, indent=2), encoding="utf-8")
    print("embed tamam", done)


if __name__ == "__main__":
    main()
