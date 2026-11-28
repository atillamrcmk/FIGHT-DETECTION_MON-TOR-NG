from __future__ import annotations

from typing import Any


REQUIRED_SAMPLE = (
    "sample_id",
    "dataset_name",
    "dataset_version",
    "source_reference",
    "license",
    "video_path",
    "sha256",
    "duration_s",
    "fps",
    "width",
    "height",
    "scene_id",
    "incident_group_id",
    "camera_id",
    "annotation_status",
    "split",
)

SPLITS = {"train", "validation", "test", "unassigned"}
ANNOTATION = {"none", "partial", "complete"}


class ManifestError(ValueError):
    pass


def validate_manifest(document: dict[str, Any]) -> None:
    if not isinstance(document, dict):
        raise ManifestError("Manifest bir nesne olmalıdır.")
    samples = document.get("samples")
    if not isinstance(samples, list):
        raise ManifestError("samples listesi zorunludur.")
    seen: set[str] = set()
    groups: dict[str, str] = {}
    for index, sample in enumerate(samples):
        if not isinstance(sample, dict):
            raise ManifestError(f"samples[{index}] nesne olmalıdır.")
        missing = [key for key in REQUIRED_SAMPLE if key not in sample]
        if missing:
            raise ManifestError(f"{sample.get('sample_id', index)} eksik: {', '.join(missing)}")
        sample_id = str(sample["sample_id"])
        if sample_id in seen:
            raise ManifestError(f"Tekrarlanan sample_id: {sample_id}")
        seen.add(sample_id)
        split = str(sample["split"])
        if split not in SPLITS:
            raise ManifestError(f"{sample_id} split geçersiz: {split}")
        if str(sample["annotation_status"]) not in ANNOTATION:
            raise ManifestError(f"{sample_id} annotation_status geçersiz.")
        group = str(sample["incident_group_id"])
        if group in groups and groups[group] != split:
            raise ManifestError(
                f"Olay grubu {group} hem {groups[group]} hem {split} bölmesinde. "
                "Aynı olayın kameraları ayrı bölmelere yazılamaz."
            )
        groups[group] = split
