from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from research.experiments.identity import new_experiment_id


class ResultExistsError(FileExistsError):
    pass


def create_run_directory(root: Path, experiment_id: str | None = None) -> tuple[str, Path]:
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    identifier = experiment_id or new_experiment_id()
    destination = root / identifier
    if destination.exists():
        raise ResultExistsError(f"Sonuç klasörü zaten var, üzerine yazılmadı: {destination}")
    destination.mkdir()
    return identifier, destination


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def write_frame_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    fields = [
        "repeat",
        "frame_index",
        "measured",
        "failed",
        "decode_ms",
        "preprocess_ms",
        "inference_ms",
        "postprocess_ms",
        "total_ms",
    ]
    extra = [key for row in rows for key in row if key not in fields]
    for key in extra:
        if key not in fields:
            fields.append(key)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def write_log(path: Path, lines: list[str]) -> None:
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


def write_summary(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")
