from __future__ import annotations

import csv
import json
from pathlib import Path

from research.dataset_tools.adapters import BaseDatasetAdapter
from research.dataset_tools.split import assign_group_splits, split_conflict
from research.dataset_tools.validate import probe_sample
from research.experiments.hashing import sha256_file


class DatasetManifestBuilder:
    def build(self, adapter: BaseDatasetAdapter, root: Path, *, seed: int = 42) -> list[dict]:
        discovered = adapter.discover(root)
        rows = []
        for index, item in enumerate(discovered, start=1):
            path = Path(item["path"])
            probe = probe_sample(path)
            label = item.get("label")
            if label not in {"VIOLENT", "NON_VIOLENT", "UNKNOWN"}:
                probe["validation_status"] = "INVALID"
                probe["error"] = (probe.get("error") or "") + " Etiket geçersiz."
            digest = sha256_file(path) if path.is_file() else None
            rows.append(
                {
                    "sample_id": f"{adapter.name.upper()}_{index:04d}",
                    "dataset_name": item["dataset_name"],
                    "dataset_version": item["dataset_version"],
                    "relative_path": item["relative_path"],
                    "sha256": digest,
                    "file_size": path.stat().st_size if path.is_file() else None,
                    "label": label,
                    "incident_group_id": item["incident_group_id"],
                    "scene_id": item.get("scene_id"),
                    "camera_id": item.get("camera_id"),
                    "fps": probe["fps"],
                    "frame_count": probe["frame_count"],
                    "width": probe["width"],
                    "height": probe["height"],
                    "duration_ms": probe["duration_ms"],
                    "codec": probe["codec"],
                    "annotation_status": "video_label_only",
                    "split": "unassigned",
                    "validation_status": probe["validation_status"],
                    "validation_error": probe["error"] or None,
                    "source_label": item.get("source_label"),
                    "pairing_rule": item.get("pairing_rule"),
                }
            )
        valid = [row for row in rows if row["validation_status"] == "VALID"]
        assigned = assign_group_splits(valid, seed=seed)
        assigned_ids = {row["sample_id"]: row["split"] for row in assigned}
        for row in rows:
            if row["sample_id"] in assigned_ids:
                row["split"] = assigned_ids[row["sample_id"]]
        if split_conflict(rows):
            raise RuntimeError("Grup bölmesi çakıştı.")
        return rows


class DatasetValidator:
    def duplicates(self, rows: list[dict]) -> list[str]:
        seen: dict[str, str] = {}
        found = []
        for row in rows:
            digest = row.get("sha256")
            if not digest:
                continue
            if digest in seen:
                found.append(digest)
            seen[digest] = row["sample_id"]
        return found


def write_manifest(rows: list[dict], jsonl_path: Path, csv_path: Path) -> None:
    jsonl_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    jsonl_path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    fields = list(rows[0].keys()) if rows else ["sample_id"]
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def summarize(rows: list[dict]) -> dict:
    def count(predicate) -> int:
        return sum(1 for row in rows if predicate(row))

    durations = [row["duration_ms"] for row in rows if isinstance(row.get("duration_ms"), int)]
    resolutions: dict[str, int] = {}
    fps_values: dict[str, int] = {}
    cameras: dict[str, int] = {}
    for row in rows:
        if row.get("width") and row.get("height"):
            key = f"{row['width']}x{row['height']}"
            resolutions[key] = resolutions.get(key, 0) + 1
        if row.get("fps") is not None:
            key = str(row["fps"])
            fps_values[key] = fps_values.get(key, 0) + 1
        camera = str(row.get("camera_id"))
        cameras[camera] = cameras.get(camera, 0) + 1
    groups = {row["incident_group_id"] for row in rows}
    missing_meta = count(lambda row: row.get("fps") is None or row.get("codec") is None or row.get("sha256") is None)
    temporal_done = count(lambda row: row.get("annotation_status") == "temporal_complete")
    return {
        "total": len(rows),
        "valid": count(lambda row: row["validation_status"] == "VALID"),
        "invalid": count(lambda row: row["validation_status"] != "VALID"),
        "labels": {
            "VIOLENT": count(lambda row: row["label"] == "VIOLENT"),
            "NON_VIOLENT": count(lambda row: row["label"] == "NON_VIOLENT"),
            "UNKNOWN": count(lambda row: row["label"] == "UNKNOWN"),
        },
        "duration_ms_sum": sum(durations),
        "duration_ms_mean": (sum(durations) / len(durations)) if durations else None,
        "resolutions": resolutions,
        "fps": fps_values,
        "cameras": cameras,
        "groups": len(groups),
        "splits": {
            "train": count(lambda row: row["split"] == "train"),
            "validation": count(lambda row: row["split"] == "validation"),
            "test": count(lambda row: row["split"] == "test"),
            "unassigned": count(lambda row: row["split"] == "unassigned"),
        },
        "temporal_annotation_complete": temporal_done,
        "temporal_annotation_ratio": (temporal_done / len(rows)) if rows else None,
        "missing_metadata": missing_meta,
        "missing_metadata_ratio": (missing_meta / len(rows)) if rows else None,
    }
