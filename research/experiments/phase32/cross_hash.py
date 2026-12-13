"""VID orta kare dhash ile AIRTLab ve Surveillance Fight yakınlığı. Kimlik eşlemesi yok."""

from __future__ import annotations

import json
from pathlib import Path

from research.experiments.phase23.protocol import repo_root
from research.experiments.phase24.build_surveillance_manifest import middle_hash


def hashes(rows, root: Path, base: Path) -> list[tuple[str, int]]:
    found = []
    for row in rows:
        value = middle_hash(base / row["relative_path"])
        if value is not None:
            found.append((row["sample_id"], value))
    return found


def hits(left, right, limit: int = 8) -> list[dict]:
    pairs = []
    for left_id, left_hash in left:
        for right_id, right_hash in right:
            distance = (left_hash ^ right_hash).bit_count()
            if distance <= limit:
                pairs.append({"vid": left_id, "other": right_id, "hamming": distance})
    return pairs


def main() -> None:
    root = repo_root()
    vid = [json.loads(line) for line in (root / "research" / "datasets" / "manifests" / "vid_blurred.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    airtlab = [json.loads(line) for line in (root / "research" / "datasets" / "manifests" / "airtlab.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    scfd = [json.loads(line) for line in (root / "research" / "datasets" / "manifests" / "surveillance_fight.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    vid_hash = hashes(vid, root, root / "research" / "datasets" / "raw" / "vid" / "videos")
    air_hash = hashes(airtlab, root, root / "research" / "datasets" / "raw" / "airtlab")
    scfd_hash = hashes(scfd, root, root / "research" / "datasets" / "raw" / "surveillance_fight")
    payload = {
        "method": "64-bit dhash of one middle frame. Hamming <= 8. Not biometric identity matching.",
        "vid_hashed": len(vid_hash),
        "airtlab_hits": hits(vid_hash, air_hash),
        "surveillance_hits": hits(vid_hash, scfd_hash),
    }
    target = root / "research" / "datasets" / "quality_reports" / "vid_cross_hash.json"
    target.write_text(json.dumps(payload), encoding="utf-8")
    print("vid", len(vid_hash), "air", len(payload["airtlab_hits"]), "scfd", len(payload["surveillance_hits"]))


if __name__ == "__main__":
    main()
