"""Tam analiz hattının sürelerini ölçer. Arayüz çizimi dahil değildir."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "project"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(PROJECT))

from research.experiments.config import load_config
from research.experiments.pipeline_bench import run_pipeline_benchmark


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--video", type=Path, required=True)
    parser.add_argument("--device", choices=("cpu", "cuda"), default=None)
    parser.add_argument("--precision", choices=("fp32", "fp16"), default="fp32")
    parser.add_argument("--repeats", type=int, default=None)
    parser.add_argument("--results", type=Path, default=ROOT / "research" / "results")
    args = parser.parse_args()
    config = load_config(args.config)
    folder = run_pipeline_benchmark(
        config,
        repo_root=ROOT,
        video_path=args.video,
        results_root=args.results,
        device=args.device,
        precision=args.precision,
        repeats=args.repeats,
    )
    metrics = json.loads((folder / "metrics.json").read_text(encoding="utf-8"))
    print(folder)
    print(metrics.get("status"))
    if metrics.get("status") == "MISSING_INPUT":
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
