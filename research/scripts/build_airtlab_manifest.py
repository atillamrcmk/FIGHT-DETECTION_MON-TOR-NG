"""AIRTLab yerel kopyasından manifest, dondurulmuş ayrım ve kalite özeti üretir."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from research.dataset_tools.adapters import AIRTLabDatasetAdapter
from research.dataset_tools.builder import DatasetManifestBuilder, DatasetValidator, summarize, write_manifest
from research.dataset_tools.quality import DatasetQualityAnalyzer
from research.dataset_tools.split import split_conflict


def main() -> None:
    root = Path("research/datasets/raw/airtlab")
    print("manifest basliyor", flush=True)
    rows = DatasetManifestBuilder().build(AIRTLabDatasetAdapter(), root, seed=42)
    print(f"manifest {len(rows)}", flush=True)
    if split_conflict(rows):
        raise SystemExit("Grup çakışması var.")
    write_manifest(
        rows,
        Path("research/datasets/manifests/airtlab.jsonl"),
        Path("research/datasets/manifests/airtlab.csv"),
    )
    frozen = {
        "seed": 42,
        "train": 0.60,
        "validation": 0.20,
        "test": 0.20,
        "rule": "incident_group_id tek bölmede kalır. Aynı etiket ve aynı dosya adı resmi eşleşme kuralıdır.",
        "groups": {},
    }
    for row in rows:
        frozen["groups"].setdefault(row["incident_group_id"], row["split"])
    Path("research/datasets/splits").mkdir(parents=True, exist_ok=True)
    Path("research/datasets/splits/airtlab_seed42.json").write_text(
        json.dumps(frozen, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    summary = summarize(rows)
    summary["duplicate_sha256"] = DatasetValidator().duplicates(rows)
    quality_rows = []
    analyzer = DatasetQualityAnalyzer()
    for index, row in enumerate(rows, start=1):
        if row["validation_status"] != "VALID":
            continue
        path = root / row["relative_path"]
        measured = analyzer.analyze(path, samples=4)
        if index % 25 == 0:
            print(f"quality {index}/{len(rows)}", flush=True)
        measured["sample_id"] = row["sample_id"]
        quality_rows.append(measured)
    quality_path = Path("research/datasets/quality_reports/airtlab_quality.jsonl")
    quality_path.parent.mkdir(parents=True, exist_ok=True)
    quality_path.write_text("".join(json.dumps(item, ensure_ascii=False) + "\n" for item in quality_rows), encoding="utf-8")
    summary["quality_samples"] = len(quality_rows)
    summary["group_split_counts"] = dict(Counter(frozen["groups"].values()))
    Path("research/datasets/metadata/airtlab_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
