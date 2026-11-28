from research.experiments.exp004_skeleton.train_gru import _normalize
from research.models.fusion.equal_weight import average_scores
import numpy as np


def test_missing_joints_are_zero_not_imputed():
    xy = np.zeros((2, 4, 17, 2), dtype=np.float32)
    conf = np.zeros((2, 4, 17), dtype=np.float32)
    xy[0, 0, 0] = [10.0, 20.0]
    conf[0, 0, 0] = 0.9
    series = _normalize(xy, conf)
    assert series.shape == (2, 51)
    assert series[0, 2] == 0.0
    assert series[1, 0] == 0.0


def test_equal_weight_does_not_drop_a_member():
    scores = average_scores([{"a": 0.2, "b": 1.0}, {"a": 0.8, "b": 0.0}], ["a", "b"])
    assert scores["a"] == 0.5
    assert scores["b"] == 0.5


def test_final_test_script_refuses_without_unlock():
    import subprocess
    import sys

    root = __import__("pathlib").Path(__file__).resolve().parents[2]
    completed = subprocess.run(
        [sys.executable, str(root / "research" / "scripts" / "run_final_test.py")],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode != 0
    assert "kilitli" in completed.stdout + completed.stderr
    from pathlib import Path
    import json

    root = Path(__file__).resolve().parents[2]
    payload = json.loads((root / "research" / "datasets" / "splits" / "airtlab_seed42.json").read_text(encoding="utf-8"))
    counts = {name: 0 for name in ("train", "validation", "test")}
    for split in payload["groups"].values():
        counts[split] += 1
    assert counts == {"train": 105, "validation": 35, "test": 35}
