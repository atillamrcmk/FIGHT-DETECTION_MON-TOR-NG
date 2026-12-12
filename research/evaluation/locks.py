"""Grup, kilitli test ve harici küme sızıntı kontrolleri."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from research.experiments.exp001_baseline.audit import TestSplitBlocked
from research.experiments.phase24.lock import assert_training_rows
from research.experiments.phase32.vid_split import assert_development


SEALED_ROLES = {"sealed_test", "external_test", "test"}
BLOCKED_DATASETS = {"surveillance_fight"}


def sha256_bytes(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_json(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def frozen_split_ids(root: Path, protocol: dict) -> set[str]:
    path = root / protocol["frozen_split_path"]
    current = sha256_bytes(path)
    if current != protocol["frozen_split_sha256"]:
        raise RuntimeError("Dondurulmuş VID ayrımı değişmiş. Yeni protokol bu dosyayı yeniden yazmaz.")
    payload = load_json(path)
    return set(payload["sealed_test_ids"])


def assert_no_sealed_scoring(request: dict) -> None:
    """Kilitli veya harici testten skor üretilmesini reddeder."""
    dataset = str(request.get("dataset_id", ""))
    split = str(request.get("split", ""))
    if request.get("allow_sealed_scoring") is True:
        raise RuntimeError("Kilitli test skoru bu aşamada açılamaz.")
    if dataset in BLOCKED_DATASETS or split in {"sealed_test", "external_test"}:
        raise RuntimeError("Kilitli veya harici test skorlanamaz.")
    if dataset == "airtlab" and split == "test":
        raise RuntimeError("AIRTLab kilitli testi yeni optimizasyonda kullanılamaz.")


def assert_trainable_rows(rows: list[dict], *, sealed_ids: set[str], quarantine_ids: set[str], trainable_ids: set[str]) -> None:
    assert_training_rows(rows)
    assert_development(rows, sealed_ids)
    for row in rows:
        sample_id = str(row.get("sample_id", ""))
        split = str(row.get("assigned_split", ""))
        role = str(row.get("protocol_role", ""))
        if sample_id in sealed_ids or split in SEALED_ROLES or role == "quarantine":
            raise TestSplitBlocked(f"Eğitime kapalı örnek: {sample_id}")
        if sample_id in quarantine_ids:
            raise TestSplitBlocked(f"Karantina örneği eğitime kapalı: {sample_id}")
        if trainable_ids and sample_id not in trainable_ids:
            raise TestSplitBlocked(f"VID v2 geliştirme listesinde değil: {sample_id}")
        if str(sample_id).startswith("AIRTLAB_") and split == "test":
            raise TestSplitBlocked("AIRTLab test örneği eğitime kapalı.")


def content_group_conflicts(rows: list[dict], group_key: str = "content_group_id") -> list[str]:
    """Aynı içerik grubundan iki eğitilebilir satır varsa sızıntı vardır.

    Karantinaya alınmış kopya, kanonik örneğin grubunu paylaşabilir. Bu bir
    çatışma değildir. Kilitli test kimliği bu satırlarda bulunmamalıdır.
    """
    seen: dict[str, str] = {}
    conflicts = []
    for row in rows:
        if row.get("trainable") is False or row.get("protocol_role") == "quarantine":
            continue
        group = row.get(group_key)
        if not group:
            continue
        sample_id = str(row.get("sample_id"))
        previous = seen.get(str(group))
        if previous is not None and previous != sample_id:
            conflicts.append(str(group))
        seen[str(group)] = sample_id
    return conflicts
