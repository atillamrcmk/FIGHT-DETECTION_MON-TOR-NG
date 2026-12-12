"""VID geliştirme protokolü v2.

Eski `vid_blurred_seed31.json` dosyasını okur, değiştirmez ve skor üretmez.
Aynı bayt grubu kilitli testi kesiyorsa geliştirme kopyası karantinaya alınır.
Geliştirme içindeki aynı bayt çiftinde tek kanonik örnek eğitilebilir kalır.
Dosyalar silinmez.
"""

from __future__ import annotations

import hashlib
import json
import random
from collections import defaultdict
from pathlib import Path


PROTOCOL_ID = "vid_development_v2"
PROTOCOL_SEED = 37
INNER_VALIDATION_FRACTION = 0.2


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_jsonl(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def _ids_digest(sample_ids: list[str]) -> str:
    text = "\n".join(sorted(sample_ids))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _inner_split(pairs: list[tuple[str, str]]) -> tuple[list[str], list[str]]:
    by_label: dict[str, list[str]] = defaultdict(list)
    for sample_id, label in pairs:
        by_label[label].append(sample_id)
    rng = random.Random(PROTOCOL_SEED)
    fit: list[str] = []
    validation: list[str] = []
    for label in sorted(by_label):
        ordered = sorted(by_label[label])
        rng.shuffle(ordered)
        validation_count = int(round(len(ordered) * INNER_VALIDATION_FRACTION))
        if len(ordered) >= 5 and validation_count == 0:
            validation_count = 1
        if validation_count >= len(ordered):
            validation_count = max(0, len(ordered) - 1)
        validation.extend(ordered[:validation_count])
        fit.extend(ordered[validation_count:])
    return sorted(fit), sorted(validation)


def build_protocol(root: Path | None = None, *, verify_bytes: bool = True) -> dict:
    root = repo_root() if root is None else Path(root)
    manifest_path = root / "research" / "datasets" / "manifests" / "vid_blurred.jsonl"
    split_path = root / "research" / "datasets" / "splits" / "vid_blurred_seed31.json"
    report_path = root / "research" / "datasets" / "quality_reports" / "vid_cross_hash.json"
    video_root = root / "research" / "datasets" / "raw" / "vid" / "videos"
    rows = load_jsonl(manifest_path)
    frozen = json.loads(split_path.read_text(encoding="utf-8"))
    sealed = set(frozen["sealed_test_ids"])
    development = set(frozen["development_ids"])
    if sealed & development:
        raise RuntimeError("Dondurulmuş VID ayrımı kendisi kesişiyor.")
    if len(sealed) + len(development) != len(rows):
        raise RuntimeError("Manifest satır sayısı dondurulmuş ayrımla eşleşmiyor.")

    by_hash: dict[str, list[dict]] = defaultdict(list)
    by_id = {}
    for row in rows:
        by_hash[row["sha256"]].append(row)
        by_id[row["sample_id"]] = row
    if set(by_id) != sealed | development:
        raise RuntimeError("Manifest kimlikleri dondurulmuş ayrımla aynı değil.")

    duplicate_groups = []
    verified_files = 0
    for digest, members in sorted(by_hash.items()):
        if len(members) < 2:
            continue
        member_ids = sorted(member["sample_id"] for member in members)
        labels = {member["normalized_label"] for member in members}
        splits = {member["sample_id"]: ("sealed_test" if member["sample_id"] in sealed else "development") for member in members}
        crosses = len(set(splits.values())) > 1
        if verify_bytes:
            for member in members:
                file_path = video_root / member["relative_path"]
                if sha256_file(file_path) != member["sha256"]:
                    raise RuntimeError(f"Manifest özeti dosyayla uyuşmuyor: {member['sample_id']}")
                verified_files += 1
        duplicate_groups.append(
            {
                "sha256": digest,
                "sample_ids": member_ids,
                "labels": sorted(labels),
                "label_conflict": len(labels) > 1,
                "crosses_sealed_split": crosses,
                "splits": splits,
            }
        )

    report_match = None
    if report_path.is_file():
        report = json.loads(report_path.read_text(encoding="utf-8"))
        reported = {frozenset(member["sample_id"] for member in group) for group in report["exact_sha256"]["groups"]}
        found = {frozenset(group["sample_ids"]) for group in duplicate_groups}
        report_match = {
            "reported_groups": len(reported),
            "manifest_groups": len(found),
            "same_groups": reported == found,
            "reported_crossing_groups": report["exact_sha256"]["groups_crossing_vid_sealed_split"],
        }
        if not report_match["same_groups"]:
            raise RuntimeError("Kalite raporu ile manifest aynı bayt grupları farklı.")

    quarantine = []
    trainable = []
    for group in duplicate_groups:
        development_members = [sample_id for sample_id in group["sample_ids"] if sample_id in development]
        if group["label_conflict"] or group["crosses_sealed_split"]:
            reason = "label_conflict_within_byte_group" if group["label_conflict"] else "exact_byte_duplicate_crosses_sealed_split"
            for sample_id in development_members:
                quarantine.append({"sample_id": sample_id, "sha256": group["sha256"], "reason": reason, "content_group_id": group["sha256"]})
            continue
        canonical = development_members[0]
        trainable.append(canonical)
        for sample_id in development_members[1:]:
            quarantine.append(
                {
                    "sample_id": sample_id,
                    "sha256": group["sha256"],
                    "reason": "exact_byte_duplicate_within_development",
                    "content_group_id": group["sha256"],
                    "canonical_sample_id": canonical,
                }
            )

    quarantine_ids = {item["sample_id"] for item in quarantine}
    unique_development = []
    for sample_id in sorted(development):
        row = by_id[sample_id]
        if sample_id in quarantine_ids:
            continue
        if len(by_hash[row["sha256"]]) == 1:
            unique_development.append(sample_id)
    trainable_ids = sorted(set(unique_development) | set(trainable))
    if set(trainable_ids) & quarantine_ids & sealed:
        raise RuntimeError("Protokol kümeleri kesişiyor.")
    if set(trainable_ids) & quarantine_ids or set(trainable_ids) & sealed or quarantine_ids & sealed:
        raise RuntimeError("Eğitilebilir, karantina ve kilitli kümeler kesişiyor.")
    if set(trainable_ids) | quarantine_ids != development:
        raise RuntimeError("Geliştirme kümesi protokole eksiksiz dağılmadı.")

    labeled = [(sample_id, by_id[sample_id]["normalized_label"]) for sample_id in trainable_ids]
    inner_fit, inner_validation = _inner_split(labeled)
    if set(inner_fit) & set(inner_validation) or set(inner_fit) | set(inner_validation) != set(trainable_ids):
        raise RuntimeError("İç doğrulama ayrımı eğitilebilir kümeyi bölmüyor.")

    batches: dict[str, set[str]] = defaultdict(set)
    for row in rows:
        batches[str(Path(row["relative_path"]).parent)].add(row["assigned_split"])
    mixed_batches = sorted(batch for batch, splits in batches.items() if len(splits) > 1)

    return {
        "protocol_id": PROTOCOL_ID,
        "dataset_id": "vid_blurred",
        "version": 2,
        "replaces_frozen_split": False,
        "frozen_split_path": "research/datasets/splits/vid_blurred_seed31.json",
        "frozen_split_sha256": sha256_file(split_path),
        "manifest_path": "research/datasets/manifests/vid_blurred.jsonl",
        "videos": len(rows),
        "sealed_test_count": len(sealed),
        "sealed_test_ids_sha256": _ids_digest(sorted(sealed)),
        "development_count": len(development),
        "trainable_count": len(trainable_ids),
        "quarantine_count": len(quarantine),
        "duplicate_group_count": len(duplicate_groups),
        "crossing_group_count": sum(1 for group in duplicate_groups if group["crosses_sealed_split"]),
        "verified_duplicate_files": verified_files,
        "quality_report_match": report_match,
        "trainable_ids": trainable_ids,
        "inner_fit_ids": inner_fit,
        "inner_validation_ids": inner_validation,
        "inner_split": {
            "seed": PROTOCOL_SEED,
            "validation_fraction": INNER_VALIDATION_FRACTION,
            "name": "development_inner_validation",
            "is_sealed_test": False,
            "scoring_sealed_test": False,
        },
        "quarantine": quarantine,
        "duplicate_groups": duplicate_groups,
        "packaging_batches_crossing_split": mixed_batches,
        "packaging_batch_note": "Arşiv klasörü katılımcı grubu değildir. Aynı klasörde iki ayrım olması tek başına sızıntı sayılmaz.",
        "training_allowed_on_sealed_test": False,
        "threshold_learning_allowed_on_sealed_test": False,
        "scoring_sealed_test": False,
        "files_deleted": False,
        "group_rule": "Aynı SHA-256 tek içerik grubudur. Kilitli testi kesen grubun geliştirme kopyası eğitilemez. Kilitli kimlikler açılmaz.",
    }


def development_manifest_rows(root: Path, protocol: dict) -> list[dict]:
    rows = load_jsonl(root / protocol["manifest_path"])
    quarantine = {item["sample_id"]: item for item in protocol["quarantine"]}
    trainable = set(protocol["trainable_ids"])
    inner_validation = set(protocol["inner_validation_ids"])
    output = []
    for row in rows:
        sample_id = row["sample_id"]
        if sample_id not in trainable and sample_id not in quarantine:
            continue
        copied = {
            "dataset_id": row["dataset_id"],
            "sample_id": sample_id,
            "sha256": row["sha256"],
            "content_group_id": row["sha256"],
            "normalized_label": row["normalized_label"],
            "relative_path": row["relative_path"],
            "assigned_split": "development",
            "protocol_id": PROTOCOL_ID,
        }
        if sample_id in quarantine:
            copied["protocol_role"] = "quarantine"
            copied["quarantine_reason"] = quarantine[sample_id]["reason"]
            copied["trainable"] = False
        else:
            copied["protocol_role"] = "inner_validation" if sample_id in inner_validation else "inner_fit"
            copied["quarantine_reason"] = None
            copied["trainable"] = True
        output.append(copied)
    return output


def write_protocol(root: Path | None = None, *, verify_bytes: bool = True) -> dict:
    root = repo_root() if root is None else Path(root)
    protocol = build_protocol(root, verify_bytes=verify_bytes)
    split_target = root / "research" / "datasets" / "splits" / "vid_development_protocol_v2.json"
    quarantine_target = root / "research" / "datasets" / "splits" / "vid_quarantine_v2.json"
    manifest_target = root / "research" / "datasets" / "manifests" / "vid_development_v2.jsonl"
    frozen_before = sha256_file(root / protocol["frozen_split_path"])
    split_target.write_text(json.dumps(protocol, indent=2), encoding="utf-8")
    quarantine_payload = {
        "protocol_id": PROTOCOL_ID,
        "files_deleted": False,
        "count": protocol["quarantine_count"],
        "samples": protocol["quarantine"],
    }
    quarantine_target.write_text(json.dumps(quarantine_payload, indent=2), encoding="utf-8")
    lines = [json.dumps(row, ensure_ascii=False) for row in development_manifest_rows(root, protocol)]
    manifest_target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    if sha256_file(root / protocol["frozen_split_path"]) != frozen_before:
        raise RuntimeError("Dondurulmuş ayrım yazım sırasında değişti.")
    return protocol
