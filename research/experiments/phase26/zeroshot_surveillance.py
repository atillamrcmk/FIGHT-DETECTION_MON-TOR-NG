"""AIRTLab seçiminde dondurulmuş adaylar. Surveillance Fight yalnızca skorlanır."""

from __future__ import annotations

import json
import time
from pathlib import Path

import joblib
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
from torchvision.models.video import R3D_18_Weights, r3d_18

from research.experiments.exp001_baseline.evaluate import video_decision
from research.experiments.exp001_baseline.metrics import classification_metrics
from research.experiments.exp001_baseline.run import _write_frames, load_pose
from research.experiments.exp001_baseline.session import analyze_video
from research.experiments.exp003_classical.train import video_features
from research.experiments.exp007_regularized.train import matrix
from research.experiments.exp009_efficientnet.embed import sample_frames, sha256
from research.experiments.exp010_temporal.train import load_embeddings
from research.experiments.exp013_efficientnet.pool import pack
from research.experiments.exp016_video.pilot import clip
from research.experiments.exp019_camera.run import bootstrap
from research.experiments.guard import require_live_defaults
from research.experiments.phase23.protocol import (
    development_rows,
    group_oof,
    groups_of,
    labels_of,
    load_assignment,
    logistic,
    metric_bundle,
    repo_root,
    subset,
)
from research.experiments.config import load_config


def ece(labels: np.ndarray, scores: np.ndarray, bins: int = 10) -> float:
    edges = np.linspace(0.0, 1.0, bins + 1)
    total = 0.0
    for index in range(bins):
        if index == bins - 1:
            mask = (scores >= edges[index]) & (scores <= edges[index + 1])
        else:
            mask = (scores >= edges[index]) & (scores < edges[index + 1])
        count = int(mask.sum())
        if count == 0:
            continue
        total += count * abs(float(labels[mask].mean()) - float(scores[mask].mean()))
    return float(total / max(len(scores), 1))


def bundle(labels: np.ndarray, scores: np.ndarray) -> dict:
    metrics = metric_bundle(labels, scores)
    metrics["macro_f1"] = metrics.get("macro_f1")
    metrics["ece"] = ece(labels.astype(float), np.asarray(scores, dtype=float))
    return metrics


def image_model(name: str):
    if name == "efficientnet_b0":
        weights = EfficientNet_B0_Weights.IMAGENET1K_V1
        model = efficientnet_b0(weights=weights)
        model.classifier = torch.nn.Identity()
        return model, weights
    if name == "mobilenet_v3_large":
        weights = MobileNet_V3_Large_Weights.IMAGENET1K_V1
        model = mobilenet_v3_large(weights=weights)
        model.classifier = torch.nn.Identity()
        return model, weights
    weights = ResNet18_Weights.IMAGENET1K_V1
    model = resnet18(weights=weights)
    model.fc = torch.nn.Identity()
    return model, weights


def embed_images(rows, root: Path, raw: Path, name: str, device) -> np.ndarray:
    cache = root / "research" / "datasets" / "embedding_cache" / f"surveillance_{name}_16"
    cache.mkdir(parents=True, exist_ok=True)
    model, weights = image_model(name)
    model = model.to(device).eval()
    transform = weights.transforms()
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()
    started = time.perf_counter()
    arrays = []
    with torch.no_grad():
        for index, row in enumerate(rows, start=1):
            target = cache / f"{row['sample_id']}.npz"
            if target.exists():
                arrays.append(np.load(target)["embedding"])
                continue
            frames = sample_frames(raw / row["relative_path"], 16)
            batch = torch.stack([transform(torch.from_numpy(frame).permute(2, 0, 1)) for frame in frames]).to(device)
            embedding = model(batch).detach().cpu().numpy().astype(np.float32)
            np.savez_compressed(target, embedding=embedding)
            arrays.append(embedding)
            if index % 50 == 0:
                print(name, index, flush=True)
    seconds = time.perf_counter() - started
    peak = int(torch.cuda.max_memory_allocated()) if device.type == "cuda" else None
    del model
    if device.type == "cuda":
        torch.cuda.empty_cache()
    return np.stack(arrays), seconds, peak


def embed_r3d(rows, root: Path, raw: Path, device) -> tuple[np.ndarray, float, int | None]:
    cache = root / "research" / "datasets" / "embedding_cache" / "surveillance_r3d_18_16"
    cache.mkdir(parents=True, exist_ok=True)
    weights = R3D_18_Weights.KINETICS400_V1
    model = r3d_18(weights=weights)
    model.fc = torch.nn.Identity()
    model = model.to(device).eval()
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()
    started = time.perf_counter()
    arrays = []
    with torch.no_grad():
        for index, row in enumerate(rows, start=1):
            target = cache / f"{row['sample_id']}.npz"
            if target.exists():
                arrays.append(np.load(target)["embedding"].reshape(-1))
                continue
            tensor = clip(raw / row["relative_path"]).unsqueeze(0).to(device)
            embedding = model(tensor).detach().cpu().numpy().astype(np.float32).reshape(-1)
            np.savez_compressed(target, embedding=embedding)
            arrays.append(embedding)
            if index % 50 == 0:
                print("r3d", index, flush=True)
    seconds = time.perf_counter() - started
    peak = int(torch.cuda.max_memory_allocated()) if device.type == "cuda" else None
    del model
    if device.type == "cuda":
        torch.cuda.empty_cache()
    return np.stack(arrays), seconds, peak


def decision_metrics(labels: np.ndarray, predicted: list[str]) -> dict:
    text = ["VIOLENT" if item == 1 else "NON_VIOLENT" for item in labels]
    return classification_metrics(text, predicted)


def main() -> None:
    root = repo_root()
    out = root / "research" / "results" / "EXP-026-ZERO-SHOT"
    target = out / "surveillance_fight.json"
    if target.exists():
        raise SystemExit(f"Sonuç korunuyor: {target}")
    out.mkdir(parents=True, exist_ok=True)
    split = json.loads((root / "research" / "datasets" / "splits" / "surveillance_fight_external.json").read_text(encoding="utf-8"))
    manifest_path = root / "research" / "datasets" / "manifests" / "surveillance_fight.jsonl"
    if sha256(manifest_path) != split["manifest_sha256"]:
        raise RuntimeError("Harici manifest hash değişmiş.")
    if split["training_allowed"] or split["threshold_learning_allowed"]:
        raise RuntimeError("Harici küme kilitli değil.")
    rows = [json.loads(line) for line in manifest_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if any(row["assigned_split"] != "external_test" for row in rows):
        raise RuntimeError("Harici test dışında satır var.")
    labels = np.array([1 if row["normalized_label"] == "VIOLENT" else 0 for row in rows])
    groups = np.array([row["incident_group_id"] for row in rows])
    raw = root / "research" / "datasets" / "raw" / "surveillance_fight"
    assignment = load_assignment(root)
    train_rows, _validation = development_rows(root)
    selection = subset(train_rows, set(assignment["selection_groups"]))
    selection_y = labels_of(selection)
    selection_groups = groups_of(selection)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    hgb_path = root / "research" / "results" / "EXP-003-CLASSICAL" / "hist_gradient_boosting.joblib"
    hgb_before = sha256(hgb_path)
    results = {
        "protocol": "Zero-shot. Models fit on AIRTLab selection groups only. Threshold 0.5. No target training, calibration, or weight update.",
        "external_videos": len(rows),
        "external_groups": len(set(groups)),
        "hgb_sha256_before": hgb_before,
        "models": {},
    }
    specs = {
        "efficientnet_b0_16_mean_std": "efficientnet_b0",
        "mobilenet_v3_large_16_mean_std": "mobilenet_v3_large",
        "resnet18_16_mean_std": "resnet18",
    }
    external_rgb = {}
    for key, backbone in specs.items():
        external, seconds, peak = embed_images(rows, root, raw, backbone, device)
        packed = pack(external, "mean_std")
        cache = root / "research" / "datasets" / "embedding_cache" / f"{backbone}_16"
        if backbone == "efficientnet_b0":
            cache = root / "research" / "datasets" / "embedding_cache" / "efficientnet_b0_16"
        train_x = pack(load_embeddings(cache, selection, 16), "mean_std")
        model = logistic().fit(train_x, selection_y)
        scores = model.predict_proba(packed)[:, 1]
        metrics = bundle(labels, scores)
        metrics["group_bootstrap"] = bootstrap(labels, scores, groups)
        metrics["extract_seconds"] = seconds
        metrics["peak_vram_bytes"] = peak
        metrics["threshold"] = 0.5
        results["models"][key] = metrics
        external_rgb[key] = scores
        print(key, metrics["balanced_accuracy"], flush=True)
    external_r3d, r3d_seconds, r3d_peak = embed_r3d(rows, root, raw, device)
    r3d_dir = root / "research" / "datasets" / "embedding_cache" / "r3d_18_16"
    train_r3d = np.stack([np.load(r3d_dir / f"{row['sample_id']}.npz")["embedding"].reshape(-1) for row in selection])
    r3d_model = logistic().fit(train_r3d, selection_y)
    r3d_scores = r3d_model.predict_proba(external_r3d)[:, 1]
    r3d_metrics = bundle(labels, r3d_scores)
    r3d_metrics["group_bootstrap"] = bootstrap(labels, r3d_scores, groups)
    r3d_metrics["extract_seconds"] = r3d_seconds
    r3d_metrics["peak_vram_bytes"] = r3d_peak
    r3d_metrics["threshold"] = 0.5
    results["models"]["r3d18"] = r3d_metrics
    print("r3d", r3d_metrics["balanced_accuracy"], flush=True)

    config = load_config(root / "research" / "configs" / "exp001_frozen_baseline.json")
    require_live_defaults(config)
    app, pose, _model_enabled = load_pose(root, config)
    frame_dir = out / "frame_metrics"
    frame_dir.mkdir(parents=True, exist_ok=True)
    decision_path = out / "rule_decisions.jsonl"
    stored_decisions = {}
    if decision_path.exists():
        stored_decisions = {
            json.loads(line)["sample_id"]: json.loads(line)
            for line in decision_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        }
    pose_started = time.perf_counter()
    predictions = []
    rule_scores = []
    with decision_path.open("a", encoding="utf-8") as handle:
        for index, row in enumerate(rows, start=1):
            if row["sample_id"] in stored_decisions:
                decision = stored_decisions[row["sample_id"]]
            else:
                frames, status = analyze_video(app, pose, raw / row["relative_path"], False)
                _write_frames(frame_dir / f"{row['sample_id']}.csv", row["sample_id"], frames)
                decision = video_decision(frames, status)
                decision["sample_id"] = row["sample_id"]
                handle.write(json.dumps(decision) + "\n")
                handle.flush()
            predictions.append(decision.get("prediction") or "NON_VIOLENT")
            peak_risk = decision.get("max_risk_score")
            rule_scores.append(0.0 if peak_risk is None else float(peak_risk) / 100.0)
            if index % 50 == 0:
                print("pose", index, flush=True)
    pose_seconds = time.perf_counter() - pose_started
    rule = decision_metrics(labels, predictions)
    rule["roc_auc"] = metric_bundle(labels, np.array(rule_scores))["roc_auc"]
    rule["pr_auc"] = metric_bundle(labels, np.array(rule_scores))["pr_auc"]
    rule["brier"] = None
    rule["note"] = "Alarm count decides the label. ROC uses max risk divided by 100 and is not a probability."
    rule["extract_seconds"] = pose_seconds
    rule["thresholds_unchanged"] = {"warning": 40, "alarm": 70}
    results["models"]["live_alarm_rule"] = rule

    feature_names = [item["feature"] for item in json.loads((root / "research" / "results" / "EXP-003-CLASSICAL" / "feature_separation.json").read_text(encoding="utf-8"))]
    external_pose_rows = [video_features(frame_dir, row["sample_id"]) for row in rows]
    external_pose = np.array([[item[name] for name in feature_names] for item in external_pose_rows], dtype=float)
    hgb = joblib.load(hgb_path)
    if int(hgb.n_features_in_) != len(feature_names):
        raise RuntimeError("HGB özellik sayısı uyuşmuyor.")
    hgb_scores = hgb.predict_proba(external_pose)[:, 1]
    hgb_metrics = bundle(labels, hgb_scores)
    hgb_metrics["group_bootstrap"] = bootstrap(labels, hgb_scores, groups)
    hgb_metrics["retrained"] = False
    hgb_metrics["sha256"] = sha256(hgb_path)
    results["models"]["frozen_hgb"] = hgb_metrics
    if sha256(hgb_path) != hgb_before:
        raise RuntimeError("HGB dosyası değişti.")

    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE" / "frame_metrics"
    names, pose_x, _y, _g = matrix(source, selection)
    pose_model = logistic().fit(pose_x, selection_y)
    pose_external = np.array([[video_features(frame_dir, row["sample_id"])[name] for name in names] for row in rows], dtype=float)
    pose_scores = pose_model.predict_proba(pose_external)[:, 1]
    pose_metrics = bundle(labels, pose_scores)
    pose_metrics["group_bootstrap"] = bootstrap(labels, pose_scores, groups)
    results["models"]["pose_logistic"] = pose_metrics

    pose_oof, _ba = group_oof(pose_x, selection_y, selection_groups)
    rgb_oof, _ba = group_oof(pack(load_embeddings(root / "research" / "datasets" / "embedding_cache" / "efficientnet_b0_16", selection, 16), "mean_std"), selection_y, selection_groups)
    r3d_oof, _ba = group_oof(train_r3d, selection_y, selection_groups)
    meta = logistic().fit(np.column_stack([pose_oof, rgb_oof, r3d_oof]), selection_y)
    fused = meta.predict_proba(np.column_stack([pose_scores, external_rgb["efficientnet_b0_16_mean_std"], r3d_scores]))[:, 1]
    fused_metrics = bundle(labels, fused)
    fused_metrics["group_bootstrap"] = bootstrap(labels, fused, groups)
    fused_metrics["weights_learned_on"] = "airtlab_selection_oof"
    results["models"]["logistic_stack_pose_rgb_r3d"] = fused_metrics
    results["hgb_sha256_after"] = sha256(hgb_path)
    results["test_airtlab_used"] = False
    results["target_training"] = False
    target.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("wrote", target)


if __name__ == "__main__":
    main()
