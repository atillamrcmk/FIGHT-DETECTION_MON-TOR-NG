import csv
from pathlib import Path

import numpy as np

from research.experiments.exp002_threshold.search import load_split

root = Path(__file__).resolve().parents[3]
rows = load_split(root / "research" / "results" / "EXP-001-FROZEN-BASELINE" / "validation_predictions.csv")
values = []
for row in rows:
    path = root / "research" / "results" / "EXP-001-FROZEN-BASELINE" / "frame_metrics" / f"{row['sample_id']}.csv"
    with path.open(encoding="utf-8", newline="") as handle:
        for item in csv.DictReader(handle):
            if item.get("available_feature_components"):
                values.append(float(item.get("pose_quality") or 0.0))
array = np.array(values)
print("frames", len(array), "min", array.min(), "p10", np.percentile(array, 10), "median", np.median(array))
for threshold in (0.5, 0.7, 0.85, 0.95):
    print(threshold, int((array < threshold).sum()))
