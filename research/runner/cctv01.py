"""CCTV-01 eğitim yolu. Yalnızca izinli geliştirme satırları.

Kinetics ağırlıkları şiddet ağırlığı değildir. Kilitli test skorlanmaz.
"""

from __future__ import annotations

import json
import random
import time
import traceback
from pathlib import Path

import numpy as np
import torch

from research.datasets.vid_protocol_v2 import development_manifest_rows
from research.evaluation.locks import assert_trainable_rows, frozen_split_ids, load_json
from research.experiments.exp001_baseline.metrics import classification_metrics
from research.experiments.phase33.corruptions import apply_clip
from research.models.video.backbones import embed, embed_timed, load_slowfast, load_torchvision, load_x3d
from research.models.video.classify import cross_validate
from research.models.video.frames import read_clip


RESULT_DIR = Path("research/results/CCTV-01")
MODELS = ("r3d_18", "r2plus1d_18", "x3d_m", "slowfast_r50")
CORRUPTIONS = ("low_light", "jpeg", "gaussian_blur", "resolution", "frame_drop", "random_erasing")


def _device() -> torch.device:
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


def _load(model_id: str, device: torch.device):
    if model_id in {"r3d_18", "r2plus1d_18"}:
        return load_torchvision(model_id, device)
    if model_id == "x3d_m":
        return load_x3d(device)
    if model_id == "slowfast_r50":
        return load_slowfast(device)
    raise ValueError(model_id)


def _rss_bytes() -> int | None:
    try:
        import psutil
    except ImportError:
        return None
    return int(psutil.Process().memory_info().rss)


def vid_rows(root: Path, protocol: dict) -> list[dict]:
    rows = [row for row in development_manifest_rows(root, protocol) if row.get("trainable")]
    sealed = frozen_split_ids(root, protocol)
    quarantine = {item["sample_id"] for item in protocol["quarantine"]}
    assert_trainable_rows(
        rows,
        sealed_ids=sealed,
        quarantine_ids=quarantine,
        trainable_ids=set(protocol["trainable_ids"]),
    )
    video_root = root / "research" / "datasets" / "raw" / "vid" / "videos"
    for row in rows:
        row["video_path"] = str(video_root / row["relative_path"])
        row["content_group_id"] = row["sha256"]
        row["domain_claim"] = "acted_volunteer_not_cctv"
    return rows


def bus_rows(root: Path) -> list[dict]:
    path = root / "research" / "datasets" / "manifests" / "bus_violence_development_v1.jsonl"
    if not path.is_file():
        raise RuntimeError("Bus Violence geliştirme manifesti yok.")
    frozen = load_json(root / "research" / "datasets" / "splits" / "bus_violence_sealed_v1.json")
    sealed = set(frozen["sealed_test_ids"])
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row["sample_id"] in sealed or row.get("assigned_split") == "sealed_test":
            raise RuntimeError(f"Kilitli Bus Violence satırı eğitime girdi: {row['sample_id']}")
        if row.get("dataset_id") != "bus_violence" or not row.get("trainable"):
            raise RuntimeError("Bus Violence geliştirme satırı değil.")
        if str(row["sample_id"]).startswith("SCFD_"):
            raise RuntimeError("Surveillance Fight satırı reddedildi.")
        rows.append(row)
    return rows


def _cache_dir(root: Path, dataset_id: str, model_id: str) -> Path:
    path = root / "research" / "datasets" / "embedding_cache" / f"cctv01_{dataset_id}_{model_id}"
    path.mkdir(parents=True, exist_ok=True)
    return path


def extract_features(root: Path, rows: list[dict], model_id: str, dataset_id: str) -> dict:
    device = _device()
    model, spec = _load(model_id, device)
    cache = _cache_dir(root, dataset_id, model_id)
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()
    started = time.perf_counter()
    failed = []
    done = 0
    fresh = 0
    decode_sum = 0.0
    preprocess_sum = 0.0
    transfer_sum = 0.0
    inference_sum = 0.0
    for row in rows:
        target = cache / f"{row['sample_id']}.npy"
        if target.is_file():
            done += 1
            continue
        try:
            frames, timing = read_clip(Path(row["video_path"]), spec.frames)
            vector, forward = embed_timed(model, spec, frames, device)
            decode_sum += float(timing["decode_seconds"])
            preprocess_sum += float(forward["preprocess_seconds"])
            transfer_sum += float(forward["transfer_seconds"])
            inference_sum += float(forward["inference_seconds"])
            np.save(target, vector)
            done += 1
            fresh += 1
            if fresh % 100 == 0:
                print(f"extract {model_id} {fresh}/{len(rows)}", flush=True)
        except RuntimeError as exc:
            if "out of memory" in str(exc).lower():
                torch.cuda.empty_cache()
                raise
            failed.append({"sample_id": row["sample_id"], "error": str(exc)})
    elapsed = time.perf_counter() - started
    payload = {
        "model_id": model_id,
        "dataset_id": dataset_id,
        "weight_id": spec.weight_id,
        "weight_domain": spec.weight_domain,
        "license_name": spec.license_name,
        "reproduction": spec.reproduction,
        "parameters": spec.parameters,
        "frames": spec.frames,
        "side": spec.side,
        "videos": len(rows),
        "cached": done,
        "new_videos": fresh,
        "failed": failed,
        "failure_rate": len(failed) / len(rows) if rows else None,
        "extract_seconds": elapsed,
        "decode_seconds_sum_new": decode_sum,
        "preprocess_seconds_sum_new": preprocess_sum,
        "transfer_seconds_sum_new": transfer_sum,
        "inference_seconds_sum_new": inference_sum,
        "mean_decode_seconds": decode_sum / fresh if fresh else None,
        "mean_preprocess_seconds": preprocess_sum / fresh if fresh else None,
        "mean_inference_seconds": inference_sum / fresh if fresh else None,
        "mean_end_to_end_seconds": (decode_sum + preprocess_sum + transfer_sum + inference_sum) / fresh if fresh else None,
        "peak_vram_bytes": int(torch.cuda.max_memory_allocated()) if device.type == "cuda" else 0,
        "rss_bytes": _rss_bytes(),
        "sealed_scored": False,
    }
    del model
    if device.type == "cuda":
        torch.cuda.empty_cache()
    return payload


def _matrix(root: Path, rows: list[dict], model_id: str, dataset_id: str) -> tuple[np.ndarray, np.ndarray, np.ndarray, list[str]]:
    cache = _cache_dir(root, dataset_id, model_id)
    vectors = []
    labels = []
    groups = []
    ids = []
    for row in rows:
        path = cache / f"{row['sample_id']}.npy"
        if not path.is_file():
            continue
        vectors.append(np.load(path))
        labels.append(1 if row["normalized_label"] == "VIOLENT" else 0)
        groups.append(str(row["content_group_id"]))
        ids.append(row["sample_id"])
    if not vectors:
        raise RuntimeError(f"Önbellek boş: {model_id}")
    return np.stack(vectors), np.array(labels), np.array(groups), ids


def fit_model(root: Path, rows: list[dict], model_id: str, dataset_id: str, *, folds: int, seed: int) -> dict:
    features, labels, groups, ids = _matrix(root, rows, model_id, dataset_id)
    unique_groups = len(set(groups.tolist()))
    used_folds = min(folds, unique_groups)
    if used_folds < 2:
        raise RuntimeError("Grup sayısı çapraz doğrulama için yetersiz.")
    started = time.perf_counter()
    result = cross_validate(features, labels, groups, folds=used_folds, seed=seed)
    metrics = result["metrics"]
    predictions = []
    for sample_id, label, group, probability, prediction in zip(
        ids, labels, groups, result["probability"], result["prediction"]
    ):
        predictions.append(
            {
                "sample_id": sample_id,
                "label": "VIOLENT" if int(label) == 1 else "NON_VIOLENT",
                "prediction": prediction,
                "score": float(probability),
                "incident_group_id": str(group),
            }
        )
    return {
        "model_id": model_id,
        "dataset_id": dataset_id,
        "protocol": "group_kfold_outer_logistic_regression",
        "domain_claim": rows[0].get("domain_claim"),
        "folds": used_folds,
        "seed": seed,
        "videos": len(ids),
        "groups": unique_groups,
        "chosen_c": result["chosen_c"],
        "threshold": 0.5,
        "metrics": metrics,
        "fit_seconds": time.perf_counter() - started,
        "predictions": predictions,
        "sealed_scored": False,
        "surveillance_fight_used": False,
    }


def paired_difference(left: list[dict], right: list[dict], *, seed: int = 31, replicates: int = 1000) -> dict:
    by_left = {row["sample_id"]: row for row in left}
    by_right = {row["sample_id"]: row for row in right}
    shared = sorted(set(by_left) & set(by_right))
    groups: dict[str, list[str]] = {}
    for sample_id in shared:
        groups.setdefault(by_left[sample_id]["incident_group_id"], []).append(sample_id)
    keys = sorted(groups)
    rng = random.Random(seed)
    deltas = []
    for _ in range(replicates):
        drawn = [rng.choice(keys) for _key in keys]
        ids = [sample_id for key in drawn for sample_id in groups[key]]
        labels = [by_left[sample_id]["label"] for sample_id in ids]
        left_metrics = classification_metrics(labels, [by_left[sample_id]["prediction"] for sample_id in ids])
        right_metrics = classification_metrics(labels, [by_right[sample_id]["prediction"] for sample_id in ids])
        if left_metrics["balanced_accuracy"] is None or right_metrics["balanced_accuracy"] is None:
            continue
        deltas.append(left_metrics["balanced_accuracy"] - right_metrics["balanced_accuracy"])
    if not deltas:
        return {"replicates": 0, "low": None, "high": None, "includes_zero": None}
    ordered = sorted(deltas)
    low = ordered[int(0.025 * (len(ordered) - 1))]
    high = ordered[int(0.975 * (len(ordered) - 1))]
    return {
        "replicates": len(deltas),
        "mean": float(sum(deltas) / len(deltas)),
        "low": float(low),
        "high": float(high),
        "includes_zero": bool(low <= 0.0 <= high),
    }


def _subset(rows: list[dict], count: int, seed: int) -> list[dict]:
    by_label: dict[str, list[dict]] = {}
    for row in rows:
        by_label.setdefault(row["normalized_label"], []).append(row)
    rng = random.Random(seed)
    chosen = []
    per_label = max(1, count // max(len(by_label), 1))
    for label in sorted(by_label):
        pool = sorted(by_label[label], key=lambda item: item["sample_id"])
        rng.shuffle(pool)
        chosen.extend(pool[:per_label])
    return sorted(chosen, key=lambda item: item["sample_id"])


def _holdout(rows: list[dict], seed: int) -> tuple[list[dict], list[dict]]:
    by_group: dict[str, list[dict]] = {}
    for row in rows:
        by_group.setdefault(str(row["content_group_id"]), []).append(row)
    rng = random.Random(seed)
    keys = sorted(by_group)
    rng.shuffle(keys)
    cut = max(1, int(round(len(keys) * 0.7)))
    if cut >= len(keys):
        cut = len(keys) - 1
    train_keys = set(keys[:cut])
    train_rows = [row for key in keys if key in train_keys for row in by_group[key]]
    test_rows = [row for key in keys if key not in train_keys for row in by_group[key]]
    return train_rows, test_rows


def _fit_fixed(train_x: np.ndarray, train_y: np.ndarray, test_x: np.ndarray, seed: int) -> np.ndarray:
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler

    scaler = StandardScaler()
    model = LogisticRegression(C=1.0, max_iter=400, solver="lbfgs", random_state=seed)
    model.fit(scaler.fit_transform(train_x), train_y)
    return model.predict_proba(scaler.transform(test_x))[:, 1]


def _score_vectors(labels: list[str], probability: np.ndarray) -> dict:
    prediction = ["VIOLENT" if item >= 0.5 else "NON_VIOLENT" for item in probability]
    metrics = classification_metrics(labels, prediction)
    binary = [1 if label == "VIOLENT" else 0 for label in labels]
    metrics["roc_auc"] = None
    from research.experiments.exp001_baseline.metrics import pr_auc, roc_auc

    metrics["roc_auc"] = roc_auc(binary, probability.tolist())
    metrics["pr_auc"] = pr_auc(binary, probability.tolist())
    return metrics


def robustness(root: Path, rows: list[dict], model_ids: list[str], dataset_id: str) -> dict:
    import cv2

    device = _device()
    subset = _subset(rows, 160, 31)
    train_rows, test_rows = _holdout(subset, 31)
    report = {
        "dataset_id": dataset_id,
        "videos": len(subset),
        "fit_videos": len(train_rows),
        "eval_videos": len(test_rows),
        "kinds": list(CORRUPTIONS),
        "protocol": "fixed_logistic_on_clean_development_holdout",
        "models": {},
    }
    for model_id in model_ids:
        model, spec = _load(model_id, device)
        train_vectors = []
        train_y = []
        for row in train_rows:
            frames, _timing = read_clip(Path(row["video_path"]), spec.frames)
            train_vectors.append(embed(model, spec, frames, device))
            train_y.append(1 if row["normalized_label"] == "VIOLENT" else 0)
        test_clean = []
        test_labels = []
        corrupted = {kind: [] for kind in CORRUPTIONS}
        for row in test_rows:
            frames, _timing = read_clip(Path(row["video_path"]), spec.frames)
            test_clean.append(embed(model, spec, frames, device))
            test_labels.append(row["normalized_label"])
            bgr = [cv2.cvtColor(frame, cv2.COLOR_RGB2BGR) for frame in frames]
            for kind in CORRUPTIONS:
                changed = apply_clip(bgr, kind, 31)
                rgb = [cv2.cvtColor(frame, cv2.COLOR_BGR2RGB) for frame in changed]
                corrupted[kind].append(embed(model, spec, rgb, device))
        clean_probability = _fit_fixed(np.stack(train_vectors), np.array(train_y), np.stack(test_clean), 31)
        clean_metrics = _score_vectors(test_labels, clean_probability)
        clean_score = clean_metrics["balanced_accuracy"]
        kind_metrics = {}
        for kind, vectors in corrupted.items():
            probability = _fit_fixed(np.stack(train_vectors), np.array(train_y), np.stack(vectors), 31)
            metrics = _score_vectors(test_labels, probability)
            score = metrics["balanced_accuracy"]
            kind_metrics[kind] = {
                "balanced_accuracy": score,
                "absolute_drop": None if clean_score is None or score is None else clean_score - score,
            }
        drops = [item["absolute_drop"] for item in kind_metrics.values() if item["absolute_drop"] is not None]
        scores = [item["balanced_accuracy"] for item in kind_metrics.values() if item["balanced_accuracy"] is not None]
        report["models"][model_id] = {
            "clean_balanced_accuracy": clean_score,
            "conditions": kind_metrics,
            "worst_balanced_accuracy": None if not scores else min(scores),
            "worst_absolute_drop": None if not drops else max(drops),
            "note": "Sınıflandırıcı temiz geliştirme tutuşunda öğrenildi. Bozuk kopyalar yeni olay sayılmaz.",
        }
        del model
        if device.type == "cuda":
            torch.cuda.empty_cache()
    return report


def smoke(root: Path, protocol: dict) -> dict:
    rows = vid_rows(root, protocol)[:2]
    device = _device()
    results = []
    for model_id in MODELS:
        if device.type == "cuda":
            torch.cuda.empty_cache()
            torch.cuda.reset_peak_memory_stats()
        started = time.perf_counter()
        try:
            model, spec = _load(model_id, device)
            shapes = []
            for row in rows:
                frames, _timing = read_clip(Path(row["video_path"]), spec.frames)
                vector = embed(model, spec, frames, device)
                shapes.append(list(vector.shape))
            results.append(
                {
                    "model_id": model_id,
                    "status": "ok",
                    "feature_shape": shapes,
                    "parameters": spec.parameters,
                    "weight_domain": spec.weight_domain,
                    "seconds": time.perf_counter() - started,
                    "peak_vram_bytes": int(torch.cuda.max_memory_allocated()) if device.type == "cuda" else 0,
                    "rss_bytes": _rss_bytes(),
                }
            )
            del model
        except RuntimeError as exc:
            torch.cuda.empty_cache()
            results.append(
                {
                    "model_id": model_id,
                    "status": "stopped",
                    "error": str(exc),
                    "traceback": traceback.format_exc(limit=2),
                    "seconds": time.perf_counter() - started,
                }
            )
            if model_id == "slowfast_r50":
                break
    return {"device": str(device), "videos": [row["sample_id"] for row in rows], "models": results}


def _unfreeze_last(model: torch.nn.Module, model_id: str) -> int:
    for parameter in model.parameters():
        parameter.requires_grad_(False)
    if model_id in {"r3d_18", "r2plus1d_18"}:
        target = model.layer4
    elif model_id == "x3d_m":
        target = list(model.body.children())[-1]
    elif model_id == "slowfast_r50":
        target = model.blocks[-2]
    else:
        raise ValueError(model_id)
    for parameter in target.parameters():
        parameter.requires_grad_(True)
    trainable_modules = set(target.modules())
    for module in model.modules():
        if module in trainable_modules:
            continue
        if isinstance(module, (torch.nn.BatchNorm1d, torch.nn.BatchNorm2d, torch.nn.BatchNorm3d)):
            module.eval()
            for parameter in module.parameters():
                parameter.requires_grad_(False)
    return int(sum(parameter.numel() for parameter in model.parameters() if parameter.requires_grad))


def _hold_frozen_batchnorm(model: torch.nn.Module, model_id: str) -> None:
    if model_id in {"r3d_18", "r2plus1d_18"}:
        target = model.layer4
    elif model_id == "x3d_m":
        target = list(model.body.children())[-1]
    else:
        target = model.blocks[-2]
    trainable_modules = set(target.modules())
    for module in model.modules():
        if module in trainable_modules:
            continue
        if isinstance(module, (torch.nn.BatchNorm1d, torch.nn.BatchNorm2d, torch.nn.BatchNorm3d)):
            module.eval()


def partial_finetune(root: Path, rows: list[dict], model_id: str, dataset_id: str, *, seed: int = 31) -> dict:
    from research.models.video.backbones import _tensor

    device = _device()
    train_rows, val_rows = _holdout(rows, seed)
    if device.type == "cuda":
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
    model, spec = _load(model_id, device)
    trainable = _unfreeze_last(model, model_id)
    probe, _timing = read_clip(Path(train_rows[0]["video_path"]), spec.frames)
    with torch.no_grad():
        width = int(embed(model, spec, probe, device).shape[0])
    head = torch.nn.Linear(width, 1).to(device)
    batch_size = 1 if model_id == "slowfast_r50" else 4 if model_id != "x3d_m" else 2
    optimizer = torch.optim.AdamW(
        [parameter for parameter in model.parameters() if parameter.requires_grad] + list(head.parameters()),
        lr=1e-4,
        weight_decay=1e-4,
    )
    scaler = torch.amp.GradScaler("cuda", enabled=device.type == "cuda")
    best_ba = -1.0
    best_state = None
    history = []
    stopped_early = False
    epochs_ran = 0
    for epoch in range(3):
        epochs_ran = epoch + 1
        order = list(train_rows)
        random.Random(seed + epoch).shuffle(order)
        model.train()
        _hold_frozen_batchnorm(model, model_id)
        head.train()
        losses = []
        try:
            for start in range(0, len(order), batch_size):
                batch = order[start : start + batch_size]
                clips = []
                labels = []
                for row in batch:
                    frames, _timing = read_clip(Path(row["video_path"]), spec.frames)
                    clips.append(_tensor(frames, spec.side, spec.mean, spec.std))
                    labels.append(1.0 if row["normalized_label"] == "VIOLENT" else 0.0)
                inputs = torch.stack(clips).to(device)
                target = torch.tensor(labels, dtype=torch.float32, device=device)
                optimizer.zero_grad(set_to_none=True)
                with torch.autocast(device_type=device.type, enabled=device.type == "cuda"):
                    loss = torch.nn.functional.binary_cross_entropy_with_logits(head(model(inputs)).squeeze(1), target)
                scaler.scale(loss).backward()
                scaler.step(optimizer)
                scaler.update()
                losses.append(float(loss.detach().cpu()))
        except RuntimeError as exc:
            if "out of memory" not in str(exc).lower() or batch_size == 1:
                torch.cuda.empty_cache()
                return {
                    "model_id": model_id,
                    "dataset_id": dataset_id,
                    "status": "stopped",
                    "error": str(exc),
                    "epochs_ran": epoch,
                    "sealed_scored": False,
                }
            torch.cuda.empty_cache()
            batch_size = 1
            continue
        probabilities = []
        text_labels = []
        model.eval()
        head.eval()
        with torch.no_grad():
            for row in val_rows:
                frames, _timing = read_clip(Path(row["video_path"]), spec.frames)
                score = torch.sigmoid(head(embed_tensor(model, spec, frames, device))).item()
                probabilities.append(score)
                text_labels.append(row["normalized_label"])
        prediction = ["VIOLENT" if item >= 0.5 else "NON_VIOLENT" for item in probabilities]
        metrics = classification_metrics(text_labels, prediction)
        score = metrics["balanced_accuracy"] or 0.0
        history.append({"epoch": epoch + 1, "train_loss": float(sum(losses) / max(len(losses), 1)), "val_balanced_accuracy": score})
        if score > best_ba:
            best_ba = score
            best_state = {
                "body": {key: value.detach().cpu() for key, value in model.state_dict().items()},
                "head": {key: value.detach().cpu() for key, value in head.state_dict().items()},
            }
        elif epoch > 0:
            stopped_early = True
            break
    checkpoint = root / RESULT_DIR / "checkpoints"
    checkpoint.mkdir(parents=True, exist_ok=True)
    target = checkpoint / f"{dataset_id}_{model_id}_partial.pt"
    if best_state is not None:
        torch.save(best_state, target)
    return {
        "model_id": model_id,
        "dataset_id": dataset_id,
        "status": "completed",
        "protocol": "development_group_holdout_partial_finetune",
        "trainable_parameters": trainable,
        "fit_videos": len(train_rows),
        "validation_videos": len(val_rows),
        "epochs_ran": epochs_ran,
        "stopped_early": stopped_early,
        "best_validation_balanced_accuracy": best_ba,
        "history": history,
        "learning_rate": 1e-4,
        "weight_decay": 1e-4,
        "batch_size": batch_size,
        "checkpoint": str(target),
        "adopted_into_live_app": False,
        "sealed_scored": False,
        "note": "İç geliştirme tutuşu. Kilitli test skorlanmadı. Canlı motora kopyalanmadı.",
    }


def embed_tensor(model: torch.nn.Module, spec, frames: list, device: torch.device) -> torch.Tensor:
    from research.models.video.backbones import _tensor

    clip = _tensor(frames, spec.side, spec.mean, spec.std).unsqueeze(0).to(device)
    return model(clip).squeeze(0)


def extract_imagenet(root: Path, rows: list[dict], model_id: str, dataset_id: str) -> dict:
    device = _device()
    if model_id == "efficientnet_b0":
        from torchvision.models import EfficientNet_B0_Weights, efficientnet_b0

        weights = EfficientNet_B0_Weights.IMAGENET1K_V1
        model = efficientnet_b0(weights=weights)
        model.classifier = torch.nn.Identity()
        frames = 16
    elif model_id == "resnet18":
        from torchvision.models import ResNet18_Weights, resnet18

        weights = ResNet18_Weights.IMAGENET1K_V1
        model = resnet18(weights=weights)
        model.fc = torch.nn.Identity()
        frames = 16
    else:
        raise ValueError(model_id)
    model = model.to(device).eval()
    transform = weights.transforms()
    cache = _cache_dir(root, dataset_id, model_id)
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()
    started = time.perf_counter()
    fresh = 0
    failed = []
    for row in rows:
        target = cache / f"{row['sample_id']}.npy"
        if target.is_file():
            continue
        try:
            clip, _timing = read_clip(Path(row["video_path"]), frames)
            batch = torch.stack([transform(torch.from_numpy(frame).permute(2, 0, 1)) for frame in clip]).to(device)
            with torch.no_grad():
                vector = model(batch).mean(dim=0).detach().cpu().numpy().astype(np.float32)
            np.save(target, vector)
            fresh += 1
            if fresh % 100 == 0:
                print(f"extract {model_id} {fresh}/{len(rows)}", flush=True)
        except RuntimeError as exc:
            if "out of memory" in str(exc).lower():
                torch.cuda.empty_cache()
                raise
            failed.append({"sample_id": row["sample_id"], "error": str(exc)})
    elapsed = time.perf_counter() - started
    del model
    if device.type == "cuda":
        torch.cuda.empty_cache()
    return {
        "model_id": model_id,
        "dataset_id": dataset_id,
        "weight_id": str(weights),
        "weight_domain": "imagenet1k",
        "license_name": "BSD-3-Clause",
        "reproduction": "ARCHITECTURE_TRANSFER",
        "frames": frames,
        "pooling": "mean",
        "videos": len(rows),
        "new_videos": fresh,
        "failed": failed,
        "extract_seconds": elapsed,
        "peak_vram_bytes": int(torch.cuda.max_memory_allocated()) if device.type == "cuda" else 0,
        "sealed_scored": False,
    }


def efficientnet_vid(root: Path, protocol: dict, *, folds: int, seed: int) -> dict:
    rows = vid_rows(root, protocol)
    cache = root / "research" / "datasets" / "embedding_cache" / "vid_efficientnet_b0_16"
    vectors = []
    labels = []
    groups = []
    ids = []
    missing = []
    for row in rows:
        path = cache / f"{row['sample_id']}.npz"
        if not path.is_file():
            missing.append(row["sample_id"])
            continue
        vectors.append(np.load(path)["embedding"].mean(axis=0))
        labels.append(1 if row["normalized_label"] == "VIOLENT" else 0)
        groups.append(str(row["content_group_id"]))
        ids.append(row["sample_id"])
    result = cross_validate(np.stack(vectors), np.array(labels), np.array(groups), folds=folds, seed=seed)
    predictions = []
    for sample_id, label, group, probability, prediction in zip(
        ids, labels, groups, result["probability"], result["prediction"]
    ):
        predictions.append(
            {
                "sample_id": sample_id,
                "label": "VIOLENT" if int(label) == 1 else "NON_VIOLENT",
                "prediction": prediction,
                "score": float(probability),
                "incident_group_id": str(group),
            }
        )
    return {
        "model_id": "efficientnet_b0_16_mean",
        "dataset_id": "vid_blurred",
        "protocol": "vid_development_v2_trainable_meanpool_logistic",
        "domain_claim": "acted_volunteer_not_cctv",
        "weight_domain": "imagenet1k",
        "reproduction": "ARCHITECTURE_TRANSFER",
        "videos": len(ids),
        "missing": missing,
        "groups": len(set(groups)),
        "folds": folds,
        "seed": seed,
        "chosen_c": result["chosen_c"],
        "threshold": 0.5,
        "metrics": result["metrics"],
        "predictions": predictions,
        "sealed_scored": False,
        "note": "Eski 2416 videoluk VID skoru değildir. Karantina dışarıda. Kare gömme ortalaması.",
    }


def run_cctv01(config: dict, root: Path) -> dict:
    if config.get("allow_sealed_scoring") is True:
        raise RuntimeError("Kilitli test skoru istenemez.")
    protocol = load_json(root / config["protocol_path"])
    stage = str(config.get("stage", "smoke"))
    out = root / RESULT_DIR
    out.mkdir(parents=True, exist_ok=True)
    if stage == "efficientnet_vid":
        fitted = efficientnet_vid(root, protocol, folds=int(config.get("folds", 5)), seed=int(config.get("seed", 31)))
        predictions = fitted.pop("predictions")
        (out / "predictions_vid_blurred_efficientnet_b0_16_mean.json").write_text(json.dumps(predictions), encoding="utf-8")
        payload = fitted
    elif stage == "smoke":
        payload = smoke(root, protocol)
    elif stage == "extract":
        dataset_id = config["dataset_id"]
        rows = vid_rows(root, protocol) if dataset_id == "vid_blurred" else bus_rows(root)
        model_ids = list(config.get("model_ids") or [config["model_id"]])
        payload = {"dataset_id": dataset_id, "videos": len(rows), "models": []}
        for model_id in model_ids:
            print(f"extract start {dataset_id} {model_id}", flush=True)
            try:
                payload["models"].append(extract_features(root, rows, model_id, dataset_id))
            except RuntimeError as exc:
                payload["models"].append({"model_id": model_id, "status": "stopped", "error": str(exc)})
                if "out of memory" in str(exc).lower():
                    continue
                raise
    elif stage == "extract_image":
        dataset_id = config["dataset_id"]
        rows = vid_rows(root, protocol) if dataset_id == "vid_blurred" else bus_rows(root)
        model_ids = list(config.get("model_ids") or [config["model_id"]])
        payload = {"dataset_id": dataset_id, "videos": len(rows), "models": []}
        for model_id in model_ids:
            print(f"extract start {dataset_id} {model_id}", flush=True)
            payload["models"].append(extract_imagenet(root, rows, model_id, dataset_id))
    elif stage == "extract_image":
        dataset_id = config["dataset_id"]
        rows = vid_rows(root, protocol) if dataset_id == "vid_blurred" else bus_rows(root)
        model_ids = list(config.get("model_ids") or [config["model_id"]])
        payload = {"dataset_id": dataset_id, "videos": len(rows), "models": []}
        for model_id in model_ids:
            print(f"extract start {dataset_id} {model_id}", flush=True)
            payload["models"].append(extract_imagenet(root, rows, model_id, dataset_id))
    elif stage == "fit":
        dataset_id = config["dataset_id"]
        rows = vid_rows(root, protocol) if dataset_id == "vid_blurred" else bus_rows(root)
        model_ids = list(config.get("model_ids") or [config["model_id"]])
        payload = {"dataset_id": dataset_id, "models": []}
        for model_id in model_ids:
            fitted = fit_model(
                root,
                rows,
                model_id,
                dataset_id,
                folds=int(config.get("folds", 5)),
                seed=int(config.get("seed", 31)),
            )
            predictions = fitted.pop("predictions")
            (out / f"predictions_{dataset_id}_{model_id}.json").write_text(json.dumps(predictions), encoding="utf-8")
            payload["models"].append(fitted)
    elif stage == "finetune":
        dataset_id = config["dataset_id"]
        rows = vid_rows(root, protocol) if dataset_id == "vid_blurred" else bus_rows(root)
        payload = partial_finetune(root, rows, config["model_id"], dataset_id, seed=int(config.get("seed", 31)))
    elif stage == "robustness":
        dataset_id = config["dataset_id"]
        rows = vid_rows(root, protocol) if dataset_id == "vid_blurred" else bus_rows(root)
        payload = robustness(root, rows, list(config["model_ids"]), dataset_id)
    else:
        raise ValueError(f"Bilinmeyen CCTV-01 aşaması: {stage}")
    payload["stage"] = stage
    payload["sealed_tests_opened"] = False
    target = out / f"{stage}_{config.get('dataset_id', 'vid')}_{config.get('model_id', 'all')}.json"
    target.write_text(json.dumps(payload), encoding="utf-8")
    payload["written"] = str(target)
    return payload
