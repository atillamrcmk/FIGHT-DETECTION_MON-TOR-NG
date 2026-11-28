from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path


class TestSplitBlocked(RuntimeError):
    pass


def load_rows(manifest: Path, split_file: Path) -> list[dict]:
    rows = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines() if line.strip()]
    frozen = json.loads(split_file.read_text(encoding="utf-8"))
    groups = frozen["groups"]
    for row in rows:
        frozen_split = groups.get(row["incident_group_id"])
        row["frozen_split"] = frozen_split
        row["split_matches_frozen"] = frozen_split == row.get("split")
    return rows


def audit_rows(rows: list[dict]) -> dict:
    by_group: dict[str, list[dict]] = defaultdict(list)
    hashes: dict[str, list[str]] = defaultdict(list)
    for row in rows:
        by_group[row["incident_group_id"]].append(row)
        if row.get("sha256"):
            hashes[row["sha256"]].append(row["sample_id"])
    mixed_split = []
    mixed_label = []
    camera_problems = []
    for group, members in by_group.items():
        if len({item["split"] for item in members}) != 1:
            mixed_split.append(group)
        if len({item["label"] for item in members}) != 1:
            mixed_label.append(group)
        cameras = {item.get("camera_id") for item in members}
        if cameras != {"CAM-01", "CAM-02"}:
            camera_problems.append(group)
    stems = defaultdict(set)
    for row in rows:
        stems[Path(row["relative_path"]).stem].add(row["incident_group_id"])
    return {
        "videos": len(rows),
        "groups": len(by_group),
        "labels": dict(Counter(row["label"] for row in rows)),
        "splits": dict(Counter(row["split"] for row in rows)),
        "cameras": dict(Counter(row.get("camera_id") for row in rows)),
        "mixed_split_groups": mixed_split,
        "mixed_label_groups": mixed_label,
        "camera_pair_problems": camera_problems,
        "duplicate_sha256": [digest for digest, ids in hashes.items() if len(ids) > 1],
        "stems_shared_by_multiple_groups": sum(1 for value in stems.values() if len(value) > 1),
        "split_mismatches": sum(1 for row in rows if not row.get("split_matches_frozen")),
        "scene_ids": dict(Counter(str(row.get("scene_id")) for row in rows)),
        "actor_metadata": "Yok. Depo makinece okunur aktör kimliği vermiyor.",
        "near_duplicate_metadata": "Yok. Yakın kopya veya aynı sahnenin farklı eylem tekrarı bu metadata ile denetlenemez.",
        "limitation": "Aynı sayısal dosya adı iki sınıfta da bulunur. Grup kimliği sınıf klasörünü içerir. Resmi kural aynı etiket ve aynı adı ister.",
    }


def rows_for_split(rows: list[dict], split: str) -> list[dict]:
    if split == "test":
        raise TestSplitBlocked("Test kümesi bu deneyde çalıştırılmaz.")
    if split not in {"train", "validation"}:
        raise TestSplitBlocked(f"İzin verilmeyen küme: {split}")
    return [row for row in rows if row.get("split") == split]
