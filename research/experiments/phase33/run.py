"""Seçim gruplarında artırımlı eğitim. Onay, kilitli test ve Surveillance Fight yok."""

from __future__ import annotations

import json
import time
from pathlib import Path

import cv2
import numpy as np
import torch
from sklearn.model_selection import GroupKFold
from torchvision.models import EfficientNet_B0_Weights, ResNet18_Weights, efficientnet_b0, resnet18

from research.experiments.exp009_efficientnet.embed import sample_frames
from research.experiments.exp013_efficientnet.pool import pack
from research.experiments.phase23.protocol import (
    development_rows,
    groups_of,
    labels_of,
    load_assignment,
    logistic,
    metric_bundle,
    repo_root,
    subset,
)
from research.experiments.phase26.zeroshot_surveillance import ece
from research.experiments.phase33.corruptions import TRAIN_KINDS, apply_clip, eligible


def load_backbones(device):
    efficient = efficientnet_b0(weights=EfficientNet_B0_Weights.IMAGENET1K_V1)
    efficient.classifier = torch.nn.Identity()
    residual = resnet18(weights=ResNet18_Weights.IMAGENET1K_V1)
    residual.fc = torch.nn.Identity()
    transforms = {
        "efficientnet_b0": EfficientNet_B0_Weights.IMAGENET1K_V1.transforms(),
        "resnet18": ResNet18_Weights.IMAGENET1K_V1.transforms(),
    }
    models = {
        "efficientnet_b0": efficient.to(device).eval(),
        "resnet18": residual.to(device).eval(),
    }
    return models, transforms


def embed_clip(frames: list[np.ndarray], model, transform, device) -> np.ndarray:
    batch = []
    for frame in frames:
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        batch.append(transform(torch.from_numpy(rgb).permute(2, 0, 1)))
    with torch.no_grad():
        return model(torch.stack(batch).to(device)).detach().cpu().numpy().astype(np.float32)


def cache_matrix(cache: Path, rows, kind: str) -> np.ndarray:
    arrays = [np.load(cache / kind / f"{row['sample_id']}.npz")["embedding"] for row in rows]
    return pack(np.stack(arrays), "mean_std")


def fold_mean(train_x, eval_x, labels, groups) -> tuple[np.ndarray, float, dict]:
    scores = np.zeros(len(labels), dtype=float)
    values = []
    started = time.perf_counter()
    for train, held in GroupKFold(n_splits=5).split(train_x, labels, groups):
        model = logistic().fit(train_x[train], labels[train])
        held_scores = model.predict_proba(eval_x[held])[:, 1]
        scores[held] = held_scores
        values.append(metric_bundle(labels[held], held_scores)["balanced_accuracy"])
    bundle = metric_bundle(labels, scores)
    bundle["ece"] = ece(labels.astype(float), scores)
    bundle["fit_seconds"] = time.perf_counter() - started
    return scores, float(np.mean(values)), bundle


def decide(policies: dict, baseline_clean: float) -> dict:
    chosen = None
    best_gain = -1.0
    for name, row in policies.items():
        if name == "clean":
            continue
        gain = row["matched_ba"] - row["clean_model_on_matched_ba"]
        row["gain"] = gain
        row["eligible"] = eligible(row["clean_ba"], baseline_clean, gain)
        if row["eligible"] and gain > best_gain:
            best_gain = gain
            chosen = name
    return {"adopted_policy": chosen, "adopted": chosen is not None}


def main() -> None:
    root = repo_root()
    out = root / "research" / "results" / "EXP-033-AUGMENT" / "results.json"
    if out.exists():
        raise SystemExit(f"Sonuç korunuyor: {out}")
    assignment = load_assignment(root)
    train_rows, _validation = development_rows(root)
    selection = subset(train_rows, set(assignment["selection_groups"]))
    confirm = set(assignment["confirm_groups"])
    if any(row["split"] == "test" for row in selection):
        raise RuntimeError("Test videosu seçimde.")
    if any(row["incident_group_id"] in confirm for row in selection):
        raise RuntimeError("Onay grubu seçime karışmış.")
    if any(str(row["sample_id"]).startswith("SCFD_") for row in selection):
        raise RuntimeError("Harici klip seçimde.")
    manifest = {
        json.loads(line)["sample_id"]: json.loads(line)
        for line in (root / "research" / "datasets" / "manifests" / "airtlab.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    }
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    models, transforms = load_backbones(device)
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()
    started = time.perf_counter()
    for index, row in enumerate(selection, start=1):
        meta = manifest[row["sample_id"]]
        if meta["split"] == "test":
            raise RuntimeError("Test videosu okunamaz.")
        frames = None
        for backbone, model in models.items():
            cache = root / "research" / "datasets" / "embedding_cache" / "phase33" / backbone
            missing = [kind for kind in TRAIN_KINDS if not (cache / kind / f"{row['sample_id']}.npz").exists()]
            if not missing:
                continue
            if frames is None:
                rgb = sample_frames(root / "research" / "datasets" / "raw" / "airtlab" / meta["relative_path"], 16)
                frames = [cv2.cvtColor(image, cv2.COLOR_RGB2BGR) for image in rgb]
            for kind in missing:
                (cache / kind).mkdir(parents=True, exist_ok=True)
                altered = apply_clip(frames, kind, seed=31 + index)
                embedding = embed_clip(altered, model, transforms[backbone], device)
                np.savez_compressed(cache / kind / f"{row['sample_id']}.npz", embedding=embedding)
        if index % 20 == 0:
            print("embed", index, flush=True)
    embed_seconds = time.perf_counter() - started
    peak = int(torch.cuda.max_memory_allocated()) if device.type == "cuda" else None
    labels = labels_of(selection)
    groups = groups_of(selection)
    report = {
        "protocol": "Augmentation is fit only inside GroupKFold training groups of the phase-23 selection split. A policy is eligible only if clean balanced accuracy drops by less than 0.01 and matched-corruption balanced accuracy rises by at least 0.02. Confirm, the sealed AIRTLab test, and Surveillance Fight are not read.",
        "videos": len(selection),
        "groups": len(set(groups)),
        "embed_seconds": embed_seconds,
        "peak_vram_bytes": peak,
        "backbones": {},
    }
    for backbone in models:
        cache = root / "research" / "datasets" / "embedding_cache" / "phase33" / backbone
        clean_x = cache_matrix(cache, selection, "clean")
        _scores, baseline, baseline_bundle = fold_mean(clean_x, clean_x, labels, groups)
        policies = {}
        for kind in TRAIN_KINDS:
            kind_x = clean_x if kind == "clean" else cache_matrix(cache, selection, kind)
            _clean_scores, clean_ba, clean_bundle = fold_mean(kind_x, clean_x, labels, groups)
            _matched_scores, matched_ba, matched_bundle = fold_mean(kind_x, kind_x, labels, groups)
            _ref_scores, reference_ba, reference_bundle = fold_mean(clean_x, kind_x, labels, groups)
            policies[kind] = {
                "clean_ba": clean_ba,
                "clean_f1": clean_bundle["f1"],
                "clean_brier": clean_bundle["brier"],
                "clean_ece": clean_bundle["ece"],
                "matched_ba": matched_ba,
                "matched_f1": matched_bundle["f1"],
                "clean_model_on_matched_ba": reference_ba,
                "clean_model_on_matched_f1": reference_bundle["f1"],
                "fit_seconds": clean_bundle["fit_seconds"] + matched_bundle["fit_seconds"] + reference_bundle["fit_seconds"],
            }
        decision = decide(policies, baseline)
        report["backbones"][backbone] = {
            "baseline_clean_ba": baseline,
            "baseline_f1": baseline_bundle["f1"],
            "baseline_brier": baseline_bundle["brier"],
            "baseline_ece": baseline_bundle["ece"],
            "policies": policies,
            **decision,
        }
        print(backbone, baseline, decision, flush=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("wrote", out)


if __name__ == "__main__":
    main()
