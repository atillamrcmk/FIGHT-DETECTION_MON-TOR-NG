"""Surveillance Camera Fight kümesi. Tüm klipler harici testtir."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import cv2

from research.experiments.phase23.protocol import repo_root


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def dhash(frame) -> int:
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    small = cv2.resize(gray, (9, 8), interpolation=cv2.INTER_AREA)
    bits = 0
    diff = small[:, 1:] > small[:, :-1]
    for value in diff.flatten():
        bits = (bits << 1) | int(value)
    return bits


def middle_hash(path: Path) -> int | None:
    capture = cv2.VideoCapture(str(path))
    count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    if count > 1:
        capture.set(cv2.CAP_PROP_POS_FRAMES, count // 2)
    ok, frame = capture.read()
    if not ok:
        ok, frame = capture.read()
    capture.release()
    if not ok or frame is None:
        return None
    return dhash(frame)


def source_map(path: Path) -> dict[str, str]:
    current = None
    mapping = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        text = line.strip()
        if text.startswith("http"):
            current = text
            continue
        match = re.match(r"^(fi\d+|nofi\d+)\s*:", text)
        if match and current:
            mapping[match.group(1)] = current
    return mapping


def probe(path: Path) -> dict:
    capture = cv2.VideoCapture(str(path))
    opened = capture.isOpened()
    fps = float(capture.get(cv2.CAP_PROP_FPS) or 0.0)
    frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    fourcc = int(capture.get(cv2.CAP_PROP_FOURCC) or 0)
    capture.release()
    codec = "".join(chr((fourcc >> (8 * index)) & 255) for index in range(4)).strip()
    duration = int(round(frames / fps * 1000)) if opened and fps > 1e-3 and frames > 0 else None
    return {
        "opened": opened,
        "fps": fps if fps > 0 else None,
        "frame_count": frames if frames > 0 else None,
        "width": width or None,
        "height": height or None,
        "codec": codec or "UNKNOWN",
        "duration_ms": duration,
    }


def main() -> None:
    root = repo_root()
    raw = root / "research" / "datasets" / "raw" / "surveillance_fight"
    manifest_path = root / "research" / "datasets" / "manifests" / "surveillance_fight.jsonl"
    split_path = root / "research" / "datasets" / "splits" / "surveillance_fight_external.json"
    quality_path = root / "research" / "datasets" / "quality_reports" / "surveillance_fight.json"
    if manifest_path.exists():
        raise SystemExit(f"Manifest korunuyor: {manifest_path}")
    sources = source_map(raw / "videos.txt")
    rows = []
    hashes = {}
    for label_dir, original, normalized in (("fight", "fight", "VIOLENT"), ("noFight", "noFight", "NON_VIOLENT")):
        for path in sorted((raw / label_dir).glob("*.mp4")):
            stem = path.stem
            meta = probe(path)
            digest = sha256_file(path)
            source = sources.get(stem, "UNKNOWN")
            group = f"scfd:{hashlib.sha256(source.encode('utf-8')).hexdigest()[:16]}" if source != "UNKNOWN" else f"scfd:unlisted:{stem}"
            row = {
                "dataset_id": "surveillance_fight",
                "sample_id": f"SCFD_{stem}",
                "source_video_id": source,
                "incident_group_id": group,
                "original_label": original,
                "normalized_label": normalized,
                "annotation_type": "video_label_only",
                "domain": "youtube_surveillance_clip",
                "duration_ms": meta["duration_ms"] if meta["duration_ms"] is not None else "UNKNOWN",
                "frame_count": meta["frame_count"] if meta["frame_count"] is not None else "UNKNOWN",
                "fps": meta["fps"] if meta["fps"] is not None else "UNKNOWN",
                "width": meta["width"] if meta["width"] is not None else "UNKNOWN",
                "height": meta["height"] if meta["height"] is not None else "UNKNOWN",
                "codec": meta["codec"],
                "sha256": digest,
                "original_split": "UNKNOWN",
                "assigned_split": "external_test",
                "license_reference": "research/datasets/licenses/surveillance_fight.md",
                "quality_status": "VALID" if meta["opened"] and meta["frame_count"] else "UNREADABLE",
                "relative_path": str(path.relative_to(raw)),
            }
            rows.append(row)
            hashes.setdefault(digest, []).append(row["sample_id"])
    scene_hashes = {}
    for row in rows:
        scene_hashes[row["sample_id"]] = middle_hash(raw / row["relative_path"])
    near = []
    ids = [row["sample_id"] for row in rows]
    for left in range(len(ids)):
        for right in range(left + 1, len(ids)):
            a = scene_hashes[ids[left]]
            b = scene_hashes[ids[right]]
            if a is None or b is None:
                continue
            distance = (a ^ b).bit_count()
            if distance <= 8:
                near.append({"left": ids[left], "right": ids[right], "hamming": distance})
    airtlab_hits = []
    airtlab_manifest = root / "research" / "datasets" / "manifests" / "airtlab.jsonl"
    airtlab_root = root / "research" / "datasets" / "raw" / "airtlab"
    for line in airtlab_manifest.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        other = middle_hash(airtlab_root / item["relative_path"])
        if other is None:
            continue
        for row in rows:
            local = scene_hashes[row["sample_id"]]
            if local is not None and (local ^ other).bit_count() <= 8:
                airtlab_hits.append({"surveillance": row["sample_id"], "airtlab": item["sample_id"], "hamming": (local ^ other).bit_count()})
    grouped: dict[str, set[str]] = {}
    for row in rows:
        grouped.setdefault(row["incident_group_id"], set()).add(row["normalized_label"])
    quality = {
        "videos": len(rows),
        "violent": sum(1 for row in rows if row["normalized_label"] == "VIOLENT"),
        "non_violent": sum(1 for row in rows if row["normalized_label"] == "NON_VIOLENT"),
        "unreadable": sum(1 for row in rows if row["quality_status"] != "VALID"),
        "exact_duplicate_groups": [value for value in hashes.values() if len(value) > 1],
        "source_groups": len(grouped),
        "sources_with_both_labels": sum(1 for labels in grouped.values() if len(labels) > 1),
        "unlisted_in_videos_txt": sum(1 for row in rows if row["source_video_id"] == "UNKNOWN"),
        "near_copies_hamming_le_8": near,
        "airtlab_near_copies_hamming_le_8": airtlab_hits,
        "identity_matching": False,
        "assigned_split": "external_test",
        "training_allowed": False,
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    split_path.parent.mkdir(parents=True, exist_ok=True)
    split_path.write_text(
        json.dumps(
            {
                "dataset_id": "surveillance_fight",
                "role": "external_evaluation_only",
                "assigned_split": "external_test",
                "manifest_sha256": sha256_file(manifest_path),
                "videos": len(rows),
                "source_groups": len(grouped),
                "training_allowed": False,
                "threshold_learning_allowed": False,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    quality_path.parent.mkdir(parents=True, exist_ok=True)
    quality_path.write_text(json.dumps(quality, indent=2), encoding="utf-8")
    print("videos", len(rows), "groups", len(grouped), "near", len(near), "airtlab", len(airtlab_hits))


if __name__ == "__main__":
    main()
