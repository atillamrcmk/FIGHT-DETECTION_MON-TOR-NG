"""Onay videolarında bellek içi bozulma. Eğitim görüntüleri temiz kalır. Orijinal dosya yazılmaz."""

from __future__ import annotations

import json
import time
from pathlib import Path

import cv2
import numpy as np
import torch
from torchvision.models import EfficientNet_B0_Weights, efficientnet_b0

from research.experiments.exp013_efficientnet.pool import pack
from research.experiments.phase23.protocol import (
    development_rows,
    labels_of,
    load_assignment,
    logistic,
    metric_bundle,
    repo_root,
    subset,
)


def sample(path: Path) -> list[np.ndarray]:
    capture = cv2.VideoCapture(str(path))
    frames = []
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        frames.append(frame)
    capture.release()
    indexes = [int(round(i * (max(len(frames), 1) - 1) / 15)) for i in range(16)]
    return [frames[index] for index in indexes] if frames else [np.zeros((180, 320, 3), dtype=np.uint8) for _ in range(16)]


def apply(frame: np.ndarray, kind: str, rng: np.random.Generator) -> np.ndarray:
    if kind == "brightness":
        return np.clip(frame.astype(np.float32) * 0.4, 0, 255).astype(np.uint8)
    if kind == "contrast":
        mean = frame.mean()
        return np.clip((frame.astype(np.float32) - mean) * 0.6 + mean, 0, 255).astype(np.uint8)
    if kind == "jpeg":
        ok, encoded = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 20])
        return cv2.imdecode(encoded, cv2.IMREAD_COLOR) if ok else frame
    if kind == "gaussian_blur":
        return cv2.GaussianBlur(frame, (11, 11), 0)
    if kind == "motion_blur":
        kernel = np.zeros((15, 15), dtype=np.float32)
        kernel[7, :] = 1.0 / 15.0
        return cv2.filter2D(frame, -1, kernel)
    if kind == "noise":
        return np.clip(frame.astype(np.float32) + rng.normal(0, 15, frame.shape), 0, 255).astype(np.uint8)
    if kind == "resolution":
        small = cv2.resize(frame, (320, 180), interpolation=cv2.INTER_AREA)
        return cv2.resize(small, (frame.shape[1], frame.shape[0]), interpolation=cv2.INTER_LINEAR)
    if kind == "occlusion":
        image = frame.copy()
        height, width = image.shape[:2]
        image[height // 4 : 3 * height // 4, width // 4 : 3 * width // 4] = 0
        return image
    raise ValueError(kind)


def embed(frames: list[np.ndarray], model, transform, device) -> np.ndarray:
    batch = []
    for frame in frames:
        rgb = cv2.cvtColor(cv2.resize(frame, (224, 224), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)
        batch.append(transform(torch.from_numpy(rgb).permute(2, 0, 1)))
    with torch.no_grad():
        return model(torch.stack(batch).to(device)).detach().cpu().numpy().astype(np.float32)


def main() -> None:
    root = repo_root()
    out = root / "research" / "results" / "EXP-018-ROBUSTNESS"
    target = out / "corruption.json"
    if target.exists():
        raise SystemExit(f"Sonuç korunuyor: {target}")
    assignment = load_assignment(root)
    train_rows, _validation = development_rows(root)
    selection = subset(train_rows, set(assignment["selection_groups"]))
    confirm = subset(train_rows, set(assignment["confirm_groups"]))
    cache = root / "research" / "datasets" / "embedding_cache" / "efficientnet_b0_16"
    train_x = pack(np.stack([np.load(cache / f"{row['sample_id']}.npz")["embedding"] for row in selection]), "mean_std")
    model = logistic()
    model.fit(train_x, labels_of(selection))
    weights = EfficientNet_B0_Weights.IMAGENET1K_V1
    network = efficientnet_b0(weights=weights)
    network.classifier = torch.nn.Identity()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    network = network.to(device).eval()
    transform = weights.transforms()
    manifest = {
        json.loads(line)["sample_id"]: json.loads(line)
        for line in (root / "research" / "datasets" / "manifests" / "airtlab.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    }
    kinds = ["brightness", "contrast", "jpeg", "gaussian_blur", "motion_blur", "noise", "resolution", "occlusion"]
    stored = {kind: [] for kind in ["clean", *kinds]}
    started = time.perf_counter()
    for row in confirm:
        meta = manifest[row["sample_id"]]
        if meta["split"] == "test":
            raise RuntimeError("Test videosu yok.")
        frames = sample(root / "research" / "datasets" / "raw" / "airtlab" / meta["relative_path"])
        rng = np.random.default_rng(23)
        stored["clean"].append(embed(frames, network, transform, device))
        for kind in kinds:
            stored[kind].append(embed([apply(frame, kind, rng) for frame in frames], network, transform, device))
        print(row["sample_id"], flush=True)
    labels = labels_of(confirm)
    conditions = {}
    clean_ba = None
    for kind, arrays in stored.items():
        scores = model.predict_proba(pack(np.stack(arrays), "mean_std"))[:, 1]
        metrics = metric_bundle(labels, scores)
        if kind == "clean":
            clean_ba = metrics["balanced_accuracy"]
        metrics["absolute_drop_from_clean"] = None if clean_ba is None else clean_ba - metrics["balanced_accuracy"]
        conditions[kind] = metrics
    for kind, metrics in conditions.items():
        if kind != "clean":
            metrics["absolute_drop_from_clean"] = conditions["clean"]["balanced_accuracy"] - metrics["balanced_accuracy"]
            base = conditions["clean"]["balanced_accuracy"] or 1.0
            metrics["relative_drop_from_clean"] = metrics["absolute_drop_from_clean"] / base
    drops = [item["absolute_drop_from_clean"] for key, item in conditions.items() if key != "clean"]
    payload = {
        "protocol": "One predeclared severity. Train on clean selection embeddings. Evaluate corrupted confirm videos. Same incident groups.",
        "groups": len(set(row["incident_group_id"] for row in confirm)),
        "videos": len(confirm),
        "conditions": conditions,
        "worst_absolute_drop": max(drops),
        "seconds": time.perf_counter() - started,
        "original_files_modified": False,
        "test_used": False,
    }
    target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print("worst", payload["worst_absolute_drop"])


if __name__ == "__main__":
    main()
