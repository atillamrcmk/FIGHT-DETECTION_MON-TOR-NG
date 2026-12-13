"""Bus Violence yazar ayrımını kilitler. Test skorlanmaz.

Kaynak: Zenodo 10.5281/zenodo.7044203, dosya md5 e2cf7e55ac63b20bda485186249f4b60.
Olaylar canlandırılmıştır. Kameralar otobüs içi güvenlik kamerasıdır.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import cv2


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _probe(path: Path) -> dict:
    capture = cv2.VideoCapture(str(path))
    if not capture.isOpened():
        return {"readable": False}
    ok, frame = capture.read()
    frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    fps = float(capture.get(cv2.CAP_PROP_FPS) or 0.0)
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    capture.release()
    return {
        "readable": bool(ok and frame is not None and frame_count > 0),
        "frame_count": frame_count,
        "fps": fps,
        "width": width,
        "height": height,
    }


def build(root: Path) -> dict:
    extracted = root / "research" / "datasets" / "raw" / "bus_violence" / "extracted"
    train_names = [line.strip() for line in (extracted / "train.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
    test_names = [line.strip() for line in (extracted / "test.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
    if set(train_names) & set(test_names):
        raise RuntimeError("Yazar listeleri kesişiyor.")
    files = {path.name: path for path in extracted.rglob("*.mp4")}
    if set(train_names) | set(test_names) != set(files):
        raise RuntimeError("Dosya listesi yazar listeleriyle örtüşmüyor.")
    rows = []
    for name, path in sorted(files.items()):
        label = "VIOLENT" if name.startswith("VIOLENCE_") else "NON_VIOLENT"
        if label == "NON_VIOLENT" and not name.startswith("NONVIOLENCE_"):
            raise RuntimeError(f"Etiket çözülemedi: {name}")
        digest = _sha256(path)
        probe = _probe(path)
        split = "sealed_test" if name in set(test_names) else "development"
        rows.append(
            {
                "dataset_id": "bus_violence",
                "sample_id": f"BUS_{name[:-4]}",
                "file_name": name,
                "sha256": digest,
                "normalized_label": label,
                "assigned_split": split,
                "readable": probe["readable"],
                "frame_count": probe.get("frame_count"),
                "fps": probe.get("fps"),
                "width": probe.get("width"),
                "height": probe.get("height"),
                "relative_path": str(path.relative_to(extracted)).replace("\\", "/"),
            }
        )
    by_hash: dict[str, list[dict]] = {}
    for row in rows:
        by_hash.setdefault(row["sha256"], []).append(row)
    duplicate_groups = [group for group in by_hash.values() if len(group) > 1]
    sealed_ids = sorted(row["sample_id"] for row in rows if row["assigned_split"] == "sealed_test")
    sealed_hashes = {row["sha256"] for row in rows if row["sample_id"] in set(sealed_ids)}
    quarantine = []
    development = []
    for row in rows:
        if row["assigned_split"] == "sealed_test":
            continue
        twins = by_hash[row["sha256"]]
        canonical = sorted(twins, key=lambda item: item["sample_id"])[0]["sample_id"]
        crosses = row["sha256"] in sealed_hashes
        if not row["readable"] or canonical != row["sample_id"] or crosses:
            quarantine.append(
                {
                    "sample_id": row["sample_id"],
                    "reason": "unreadable" if not row["readable"] else "exact_duplicate_of_sealed" if crosses else "exact_duplicate",
                }
            )
            continue
        item = dict(row)
        item["trainable"] = True
        item["content_group_id"] = row["sha256"]
        item["protocol_id"] = "bus_violence_development_v1"
        item["domain_claim"] = "real_bus_camera_simulated_events"
        item["video_path"] = str(extracted / row["relative_path"])
        development.append(item)
    sealed_payload = {
        "protocol_id": "bus_violence_sealed_v1",
        "source_doi": "10.5281/zenodo.7044203",
        "article_doi": "10.3390/s22218345",
        "zip_md5": "e2cf7e55ac63b20bda485186249f4b60",
        "zip_sha256": "8b7c70a3149b9515648a82e496427b4de7b0df3b175dc9d403ae20e8ccf0702b",
        "author_split": "test.txt",
        "sealed_test_ids": sealed_ids,
        "sealed_test_count": len(sealed_ids),
        "scoring_allowed": False,
        "note": "Yazar testi model seçimi, eşik ve eğitim için kapalıdır. Olaylar canlandırılmıştır.",
    }
    sealed_payload["list_sha256"] = hashlib.sha256("\n".join(sealed_ids).encode("utf-8")).hexdigest()
    split_dir = root / "research" / "datasets" / "splits"
    manifest_dir = root / "research" / "datasets" / "manifests"
    split_dir.mkdir(parents=True, exist_ok=True)
    manifest_dir.mkdir(parents=True, exist_ok=True)
    (split_dir / "bus_violence_sealed_v1.json").write_text(json.dumps(sealed_payload), encoding="utf-8")
    (manifest_dir / "bus_violence_development_v1.jsonl").write_text(
        "".join(json.dumps(row) + "\n" for row in development), encoding="utf-8"
    )
    (manifest_dir / "bus_violence_quarantine_v1.jsonl").write_text(
        "".join(json.dumps(row) + "\n" for row in quarantine), encoding="utf-8"
    )
    summary = {
        "videos": len(rows),
        "development": len(development),
        "sealed_test": len(sealed_ids),
        "quarantine": len(quarantine),
        "unreadable": sum(1 for row in rows if not row["readable"]),
        "duplicate_groups": len(duplicate_groups),
        "violent_development": sum(1 for row in development if row["normalized_label"] == "VIOLENT"),
        "nonviolent_development": sum(1 for row in development if row["normalized_label"] == "NON_VIOLENT"),
        "group_rule": "Dosya SHA-256. Dosya adındaki sayı olay kimliği değildir; zıt etiketli aynı sayı eşleştirilmedi.",
        "list_sha256": sealed_payload["list_sha256"],
    }
    (split_dir / "bus_violence_protocol_v1.json").write_text(json.dumps(summary), encoding="utf-8")
    return summary


if __name__ == "__main__":
    print(json.dumps(build(Path.cwd())))
