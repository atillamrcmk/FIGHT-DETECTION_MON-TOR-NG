"""VID geliştirme ve kilitli test ayrımı. Test kimlikleri eğitim fonksiyonuna giremez."""

from __future__ import annotations

import hashlib
import json
import random
from pathlib import Path


def label_of(name: str) -> tuple[str, str]:
    return label_from_parent(Path(name).name, Path(name).parent.name if Path(name).parent.name not in {"", "."} else "")


def label_from_parent(filename: str, parent: str) -> tuple[str, str]:
    source = parent or filename
    if source.startswith("nv_") or filename.startswith("nv_") or filename.startswith("non-violence"):
        return "nonviolence", "NON_VIOLENT"
    if source.startswith("v_c_") or filename.startswith("v_c_"):
        return "classroom_violence", "VIOLENT"
    if source.startswith("v_d_") or filename.startswith("v_d_"):
        return "domestic_violence", "VIOLENT"
    if source.startswith("v_o_") or filename.startswith("v_o_") or filename.startswith("violence"):
        return "other_violence", "VIOLENT"
    if source.startswith("v_s_") or filename.startswith("v_s_"):
        return "street_violence", "VIOLENT"
    raise ValueError(filename)


def assign_split(sample_ids: list[str], seed: int = 31, test_fraction: float = 0.2) -> dict:
    ordered = sorted(sample_ids)
    rng = random.Random(seed)
    shuffled = ordered[:]
    rng.shuffle(shuffled)
    test_count = int(round(len(shuffled) * test_fraction))
    test_ids = sorted(shuffled[:test_count])
    development_ids = sorted(shuffled[test_count:])
    if set(test_ids) & set(development_ids):
        raise RuntimeError("Ayrım kesişiyor.")
    return {
        "dataset_id": "vid_blurred",
        "seed": seed,
        "test_fraction": test_fraction,
        "group_rule": "One file is one group. Participant ids are not in the file names, so the same volunteer can cross the split.",
        "development_ids": development_ids,
        "sealed_test_ids": test_ids,
        "training_allowed_on_sealed_test": False,
        "threshold_learning_allowed_on_sealed_test": False,
    }


def assert_development(rows: list[dict], sealed_ids: set[str]) -> None:
    for row in rows:
        if row["sample_id"] in sealed_ids or row.get("assigned_split") == "sealed_test":
            raise RuntimeError(f"Kilitli VID videosu eğitime girdi: {row['sample_id']}")
        if str(row["sample_id"]).startswith("SCFD_"):
            raise RuntimeError("Surveillance Fight eğitime girdi.")
        if row.get("split") == "test" and row.get("dataset_id") != "vid_blurred":
            raise RuntimeError("AIRTLab testi eğitime girdi.")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()
