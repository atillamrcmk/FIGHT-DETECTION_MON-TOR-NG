"""VID geliştirme kümesi ile AIRTLab seçiminin karşılaştırması. Kilitli testler okunmaz."""

from __future__ import annotations

import json
import time
from pathlib import Path

import cv2
import numpy as np
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from torchvision.models import EfficientNet_B0_Weights, efficientnet_b0

from research.experiments.exp009_efficientnet.embed import sample_frames
from research.experiments.exp013_efficientnet.pool import pack
from research.experiments.phase23.protocol import development_rows, groups_of, labels_of, load_assignment, logistic, metric_bundle, repo_root, subset
from research.experiments.phase26.paired_surveillance import paired
from research.experiments.phase26.zeroshot_surveillance import ece
from research.experiments.phase32.vid_split import assert_development, assign_split, label_from_parent, sha256_file

EXPECTED = {
    "nv_b_01.rar": 713547207,
    "nv_b_02.rar": 618719884,
    "nv_b_03.rar": 771826413,
    "nv_b_04.rar": 699320769,
    "nv_b_05.rar": 707663172,
    "nv_b_06.rar": 474233176,
    "nv_b_07.rar": 540773067,
    "v_c_b_01.rar": 594209838,
    "v_c_b_02.rar": 663506245,
    "v_c_b_03.rar": 633255474,
    "v_d_b_01.rar": 836969248,
    "v_o_b_01.rar": 194766468,
    "v_s_b_01.rar": 780351471,
    "v_s_b_02.rar": 778282988,
    "v_s_b_03.rar": 749062933,
    "v_s_b_04.rar": 212804984,
}


def archives_ready(root: Path) -> bool:
    folder = root / "research" / "datasets" / "raw" / "vid" / "archives"
    return all((folder / name).exists() and (folder / name).stat().st_size == size for name, size in EXPECTED.items())


def extract_ready(root: Path) -> None:
    folder = root / "research" / "datasets" / "raw" / "vid" / "archives"
    dest = root / "research" / "datasets" / "raw" / "vid" / "videos"
    dest.mkdir(parents=True, exist_ok=True)
    import subprocess

    for name, size in EXPECTED.items():
        archive = folder / name
        if archive.stat().st_size != size:
            raise RuntimeError(f"Arşiv eksik: {name}")
        marker = dest / f".extracted_{name}"
        if marker.exists():
            continue
        subprocess.run(["tar", "-xf", str(archive), "-C", str(dest)], check=True)
        marker.write_text("ok", encoding="utf-8")
        print("extracted", name, flush=True)


def build_manifest(root: Path) -> list[dict]:
    target = root / "research" / "datasets" / "manifests" / "vid_blurred.jsonl"
    videos = sorted((root / "research" / "datasets" / "raw" / "vid" / "videos").rglob("*.mp4"))
    if target.exists():
        rows = [json.loads(line) for line in target.read_text(encoding="utf-8").splitlines() if line.strip()]
        if len(rows) != len(videos):
            raise RuntimeError("Manifest video sayısı değişmiş. Dosya korunuyor.")
        return rows
    rows = []
    for path in videos:
        original, normalized = label_from_parent(path.name, path.parent.name)
        capture = cv2.VideoCapture(str(path))
        fps = float(capture.get(cv2.CAP_PROP_FPS) or 0)
        frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        capture.release()
        duration = int(round(frame_count * 1000 / fps)) if fps else None
        rows.append(
            {
                "dataset_id": "vid_blurred",
                "sample_id": f"VID_{path.stem}",
                "source_video_id": path.stem,
                "incident_group_id": f"vid:{path.stem}",
                "original_label": original,
                "normalized_label": normalized,
                "annotation_type": "video_label_only",
                "domain": "acted_volunteer_blurred",
                "duration_ms": duration if duration is not None else "UNKNOWN",
                "frame_count": frame_count,
                "fps": fps,
                "width": width,
                "height": height,
                "codec": "UNKNOWN",
                "sha256": sha256_file(path),
                "original_split": "UNKNOWN",
                "license_reference": "research/datasets/licenses/vid.md",
                "quality_status": "UNCHECKED",
                "relative_path": str(path.relative_to(root / "research" / "datasets" / "raw" / "vid" / "videos")).replace("\\", "/"),
            }
        )
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    return rows


def load_or_lock_split(root: Path, rows: list[dict]) -> dict:
    path = root / "research" / "datasets" / "splits" / "vid_blurred_seed31.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    split = assign_split([row["sample_id"] for row in rows])
    split["video_count"] = len(rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(split), encoding="utf-8")
    return split


def embed_rows(root: Path, rows: list[dict], sealed: set[str]) -> np.ndarray:
    assert_development(rows, sealed)
    cache = root / "research" / "datasets" / "embedding_cache" / "vid_efficientnet_b0_16"
    cache.mkdir(parents=True, exist_ok=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    weights = EfficientNet_B0_Weights.IMAGENET1K_V1
    model = efficientnet_b0(weights=weights)
    model.classifier = torch.nn.Identity()
    model = model.to(device).eval()
    transform = weights.transforms()
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()
    started = time.perf_counter()
    arrays = []
    base = root / "research" / "datasets" / "raw" / "vid" / "videos"
    for index, row in enumerate(rows, start=1):
        target = cache / f"{row['sample_id']}.npz"
        if target.exists():
            arrays.append(np.load(target)["embedding"])
            continue
        frames = sample_frames(base / row["relative_path"], 16)
        batch = torch.stack([transform(torch.from_numpy(frame).permute(2, 0, 1)) for frame in frames]).to(device)
        with torch.no_grad():
            embedding = model(batch).detach().cpu().numpy().astype(np.float32)
        np.savez_compressed(target, embedding=embedding)
        arrays.append(embedding)
        if index % 100 == 0:
            print("vid embed", index, flush=True)
    seconds = time.perf_counter() - started
    peak = int(torch.cuda.max_memory_allocated()) if device.type == "cuda" else None
    return pack(np.stack(arrays), "mean_std"), seconds, peak


def fit_head(x, y, weight, balanced: bool) -> LogisticRegression:
    model = logistic() if balanced else LogisticRegression(max_iter=2000, random_state=42)
    model.fit(x, y, sample_weight=weight)
    return model


def airtlab_matrix(root: Path):
    assignment = load_assignment(root)
    train_rows, _validation = development_rows(root)
    selection = subset(train_rows, set(assignment["selection_groups"]))
    if any(row["split"] == "test" for row in selection):
        raise RuntimeError("AIRTLab testi karıştı.")
    cache = root / "research" / "datasets" / "embedding_cache" / "efficientnet_b0_16"
    values = pack(
        np.stack([np.load(cache / f"{row['sample_id']}.npz")["embedding"] for row in selection]),
        "mean_std",
    )
    return selection, values, labels_of(selection), groups_of(selection)


def main() -> None:
    root = repo_root()
    out = root / "research" / "results" / "EXP-032-MULTI" / "results.json"
    if out.exists():
        raise SystemExit(f"Sonuç korunuyor: {out}")
    if not archives_ready(root):
        raise SystemExit("VID arşivleri tamamlanmadan ayrım ve eğitim yok.")
    extract_ready(root)
    rows = build_manifest(root)
    split = load_or_lock_split(root, rows)
    sealed = set(split["sealed_test_ids"])
    by_id = {row["sample_id"]: row for row in rows}
    development = [by_id[sample_id] for sample_id in split["development_ids"]]
    assert_development(development, sealed)
    for row in rows:
        row["assigned_split"] = "sealed_test" if row["sample_id"] in sealed else "development"
    manifest_path = root / "research" / "datasets" / "manifests" / "vid_blurred.jsonl"
    if "assigned_split" not in json.loads(manifest_path.read_text(encoding="utf-8").splitlines()[0]):
        manifest_path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    vid_x, embed_seconds, peak = embed_rows(root, development, sealed)
    vid_y = np.array([1 if row["normalized_label"] == "VIOLENT" else 0 for row in development])
    vid_g = np.array([row["incident_group_id"] for row in development])
    _selection, air_x, air_y, air_g = airtlab_matrix(root)
    def pooled(x, y, g, weight=None, balanced=True):
        scores = np.zeros(len(y))
        folds = []
        for train, held in GroupKFold(n_splits=5).split(x, y, g):
            model = fit_head(x[train], y[train], None if weight is None else weight[train], balanced)
            held_scores = model.predict_proba(x[held])[:, 1]
            scores[held] = held_scores
            folds.append(metric_bundle(y[held], held_scores)["balanced_accuracy"])
        bundle = metric_bundle(y, scores)
        bundle["ece"] = ece(y.astype(float), scores)
        bundle["fold_mean_balanced_accuracy"] = float(np.mean(folds))
        return scores, bundle

    def airtlab_with_vid(weight_vid: bool, balanced: bool):
        scores = np.zeros(len(air_y))
        folds = []
        for train, held in GroupKFold(n_splits=5).split(air_x, air_y, air_g):
            x = np.vstack([air_x[train], vid_x])
            y = np.concatenate([air_y[train], vid_y])
            weight = None
            if weight_vid:
                weight = np.concatenate([np.full(len(train), 1.0 / len(train)), np.full(len(vid_y), 1.0 / len(vid_y))])
            model = fit_head(x, y, weight, balanced)
            held_scores = model.predict_proba(air_x[held])[:, 1]
            scores[held] = held_scores
            folds.append(metric_bundle(air_y[held], held_scores)["balanced_accuracy"])
        bundle = metric_bundle(air_y, scores)
        bundle["ece"] = ece(air_y.astype(float), scores)
        bundle["fold_mean_balanced_accuracy"] = float(np.mean(folds))
        return scores, bundle

    air_scores, air_bundle = pooled(air_x, air_y, air_g, balanced=True)
    vid_scores, vid_bundle = pooled(vid_x, vid_y, vid_g, balanced=True)
    combined_scores, combined_bundle = airtlab_with_vid(False, True)
    balanced_scores, balanced_bundle = airtlab_with_vid(True, False)
    both_scores, both_bundle = airtlab_with_vid(True, True)
    vid_only_model = fit_head(vid_x, vid_y, None, True)
    transfer_to_air = vid_only_model.predict_proba(air_x)[:, 1]
    air_only_model = fit_head(air_x, air_y, None, True)
    transfer_to_vid = air_only_model.predict_proba(vid_x)[:, 1]
    transfer_air = metric_bundle(air_y, transfer_to_air)
    transfer_vid = metric_bundle(vid_y, transfer_to_vid)
    gain = paired(air_y, air_g, (combined_scores >= 0.5).astype(float), (air_scores >= 0.5).astype(float))
    payload = {
        "protocol": "VID blurred development videos only. Sealed VID ids, AIRTLab sealed test, and Surveillance Fight are not training or evaluation rows. Adoption requires a 0.02 balanced-accuracy gain on AIRTLab selection folds and a paired group interval that excludes 0.",
        "vid_development_videos": len(development),
        "vid_sealed_videos": len(sealed),
        "embed_seconds": embed_seconds,
        "peak_vram_bytes": peak,
        "airtlab_only": air_bundle,
        "vid_only": vid_bundle,
        "combined_class_balanced_on_airtlab_folds": combined_bundle,
        "dataset_balanced_on_airtlab_folds": balanced_bundle,
        "dataset_and_class_balanced_on_airtlab_folds": both_bundle,
        "train_vid_eval_airtlab_selection": transfer_air,
        "train_airtlab_eval_vid_development": transfer_vid,
        "paired_combined_minus_airtlab_only": gain,
        "adopted": bool(combined_bundle["fold_mean_balanced_accuracy"] >= air_bundle["fold_mean_balanced_accuracy"] + 0.02 and gain["excludes_zero"]),
        "sealed_test_scored": False,
        "surveillance_fight_used": False,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print("adopted", payload["adopted"], "air", air_bundle["fold_mean_balanced_accuracy"], "combined", combined_bundle["fold_mean_balanced_accuracy"])


if __name__ == "__main__":
    main()
