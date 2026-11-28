from __future__ import annotations

from pathlib import Path
from typing import Any

from research.experiments.store import write_frame_csv, write_json, write_log, write_summary


def publish_run(
    folder: Path,
    config_payload: dict[str, Any],
    environment: dict[str, Any],
    metrics: dict[str, Any],
    rows: list[dict[str, Any]],
    logs: list[str],
    summary: str,
) -> None:
    write_json(folder / "config.json", config_payload)
    write_json(folder / "environment.json", environment)
    write_json(folder / "metrics.json", metrics)
    write_frame_csv(folder / "frame_metrics.csv", rows)
    write_log(folder / "runtime.log", logs)
    write_summary(folder / "summary.md", summary)
