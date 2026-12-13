"""Harici test satırları eğitime giremez."""

from __future__ import annotations


def assert_training_rows(rows: list[dict]) -> None:
    for row in rows:
        if row.get("assigned_split") == "external_test" or row.get("dataset_id") == "surveillance_fight":
            raise RuntimeError("Harici değerlendirme kümesi eğitime kapalıdır.")
        if str(row.get("sample_id", "")).startswith("SCFD_"):
            raise RuntimeError("Surveillance Fight örneği eğitime kapalıdır.")
