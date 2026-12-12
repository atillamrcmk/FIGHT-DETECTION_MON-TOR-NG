"""Araştırma görevlerini komut satırından çalıştırır. Eğitim başlatmaz."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from research.runner.execute import TASKS, load_task_config, run_task


def main() -> None:
    parser = argparse.ArgumentParser(description="CCTV şiddet tespiti araştırma yürütücüsü")
    parser.add_argument("task", choices=TASKS)
    parser.add_argument("--config", required=True, type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    config = load_task_config(args.config)
    print(json.dumps(run_task(args.task, config, root), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
