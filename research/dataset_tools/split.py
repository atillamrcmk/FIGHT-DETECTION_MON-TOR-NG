from __future__ import annotations

import random
from collections import defaultdict


class DatasetSplitService:
    def assign(self, rows: list[dict], *, seed: int = 42) -> list[dict]:
        return assign_group_splits(rows, seed=seed)


def assign_group_splits(
    rows: list[dict],
    *,
    seed: int = 42,
    train: float = 0.60,
    validation: float = 0.20,
) -> list[dict]:
    """Aynı incident_group_id tek bölmede kalır. Sınıf grupları ayrı karılır."""
    if train < 0 or validation < 0 or train + validation >= 1:
        raise ValueError("Bölme oranları geçersiz.")
    grouped: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        grouped[str(row["incident_group_id"])].append(row)
    by_label: dict[str, list[str]] = defaultdict(list)
    for group_id, members in grouped.items():
        labels = {member.get("label") for member in members}
        if len(labels) != 1:
            raise ValueError(f"Grup içinde birden fazla etiket var: {group_id}")
        by_label[next(iter(labels))].append(group_id)
    assignment: dict[str, str] = {}
    rng = random.Random(seed)
    for label, group_ids in sorted(by_label.items()):
        ordered = sorted(group_ids)
        rng.shuffle(ordered)
        count = len(ordered)
        train_n = int(round(count * train))
        val_n = int(round(count * validation))
        if train_n + val_n > count:
            val_n = max(0, count - train_n)
        if train_n + val_n == count and count >= 3 and validation > 0:
            val_n = max(1, val_n - 1)
        for index, group_id in enumerate(ordered):
            if index < train_n:
                assignment[group_id] = "train"
            elif index < train_n + val_n:
                assignment[group_id] = "validation"
            else:
                assignment[group_id] = "test"
    output = []
    for row in rows:
        copied = dict(row)
        copied["split"] = assignment[str(row["incident_group_id"])]
        output.append(copied)
    return output


def split_conflict(rows: list[dict]) -> list[str]:
    seen: dict[str, str] = {}
    errors = []
    for row in rows:
        group = str(row["incident_group_id"])
        split = str(row["split"])
        if group in seen and seen[group] != split:
            errors.append(group)
        seen[group] = split
    return errors
