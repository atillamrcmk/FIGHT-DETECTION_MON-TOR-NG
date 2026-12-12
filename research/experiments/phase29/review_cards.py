"""Video düzeyi inceleme kartı. Model skoru yazılmaz. Zaman aralığı uydurulmaz."""

from __future__ import annotations

import json
from pathlib import Path

from research.experiments.phase23.protocol import repo_root


def card(row: dict) -> dict:
    return {
        "sample_id": row["sample_id"],
        "dataset_id": row["dataset_id"],
        "source_video_id": row.get("source_video_id", "UNKNOWN"),
        "incident_group_id": row.get("incident_group_id", "UNKNOWN"),
        "original_label": row.get("original_label", "UNKNOWN"),
        "suggested_interval_ms": None,
        "interval_reason": "İnsan zaman aralığı yok. Video etiketi olay aralığı değildir.",
        "image_quality": row.get("quality_status", "UNKNOWN"),
        "human_review_status": "PENDING",
        "model_score_hidden": True,
        "camera_synchronization": "UNVERIFIED",
        "identity_matching": False,
    }


def write_cards(manifest: Path, target: Path) -> int:
    rows = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines() if line.strip()]
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(card(row), ensure_ascii=False) + "\n")
    return len(rows)


def main() -> None:
    root = repo_root()
    count = write_cards(
        root / "research" / "datasets" / "manifests" / "surveillance_fight.jsonl",
        root / "research" / "results" / "EXP-029-REVIEW" / "surveillance_cards.jsonl",
    )
    print("cards", count)


if __name__ == "__main__":
    main()
