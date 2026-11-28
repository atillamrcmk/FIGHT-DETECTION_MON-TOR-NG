"""EXP-001 dondurulmuş baseline. Test kümesini çalıştırmaz."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "project"))

from research.experiments.exp001_baseline.audit import rows_for_split
from research.experiments.exp001_baseline.evaluate import dump_json
from research.experiments.exp001_baseline.metrics import majority_label
from research.experiments.exp001_baseline.reports import write_phase_docs
from research.experiments.exp001_baseline.run import (
    finish_split,
    load_pose,
    prepare,
    run_rows,
    smoke_subset,
    write_camera_csv,
    write_errors,
    write_predictions,
)


def main() -> int:
    config, rows, result = prepare(ROOT)
    log_path = result / "runtime.log"
    def log(message: str) -> None:
        print(message, flush=True)
        with log_path.open("a", encoding="utf-8") as handle:
            handle.write(message + "\n")

    app, pose, _ignored = load_pose(ROOT, config)
    weights = ROOT / "project" / "models" / "fight_mobilenetv3_small.pth"
    model_enabled = weights.is_file()
    log(f"fight_classifier_enabled={model_enabled}")
    smoke = smoke_subset(rows_for_split(rows, "train") + rows_for_split(rows, "validation"))
    if any(item["split"] == "test" for item in smoke):
        raise RuntimeError("Smoke test kümesine girdi.")
    log("smoke basladi")
    smoke_rows = run_rows(app, pose, model_enabled, smoke, ROOT, result / "smoke" / "frame_metrics", log)
    write_predictions(result / "smoke" / "predictions.csv", smoke_rows)
    if any(item["status"] != "COMPLETED" for item in smoke_rows):
        raise RuntimeError("Smoke test tamamlanmadı. Toplu deney başlatılmadı.")
    log("smoke tamam")
    train_rows_in = rows_for_split(rows, "train")
    val_rows_in = rows_for_split(rows, "validation")
    log(f"egitim {len(train_rows_in)}")
    train = run_rows(app, pose, model_enabled, train_rows_in, ROOT, result / "frame_metrics", log)
    write_predictions(result / "train_predictions.csv", train)
    log(f"dogrulama {len(val_rows_in)}")
    validation = run_rows(app, pose, model_enabled, val_rows_in, ROOT, result / "frame_metrics", log)
    write_predictions(result / "validation_predictions.csv", validation)
    majority = majority_label([row["label"] for row in train])
    train_done = finish_split("train", train, majority, config, result, log)
    val_done = finish_split("validation", validation, majority, config, result, log)
    dump_json(
        result / "confidence_intervals.json",
        {"train": train_done["bootstrap"], "validation": val_done["bootstrap"]},
    )
    cameras = train_done["cameras"] + val_done["cameras"]
    write_camera_csv(result / "camera_consistency.csv", cameras)
    write_errors(result, train + validation)
    (result / "summary.md").write_text(
        write_phase_docs(ROOT, result, train, validation, train_done, val_done, majority),
        encoding="utf-8",
    )
    log("bitti")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
