import json
import tempfile
import unittest
from pathlib import Path

from app.config import AppConfig

from research.experiments.exp001_baseline.audit import TestSplitBlocked, rows_for_split
from research.experiments.exp001_baseline.evaluate import camera_table, video_decision
from research.experiments.exp001_baseline.metrics import (
    classification_metrics,
    confusion,
    group_bootstrap,
    roc_auc,
)
from research.experiments.exp001_baseline.run import write_predictions
from research.experiments.exp001_baseline.session import FrameState, HeadlessAlarmGate, apply_direct_rules
from app.alerts.clip_recorder import ClipRecorderConfig


class Exp001Tests(unittest.TestCase):
    def test_confusion_and_metrics(self) -> None:
        labels = ["VIOLENT", "VIOLENT", "NON_VIOLENT", "NON_VIOLENT"]
        predictions = ["VIOLENT", "NON_VIOLENT", "VIOLENT", "NON_VIOLENT"]
        self.assertEqual(confusion(labels, predictions), {"tp": 1, "fp": 1, "tn": 1, "fn": 1})
        metrics = classification_metrics(labels, predictions)
        self.assertAlmostEqual(metrics["precision"], 0.5)
        self.assertAlmostEqual(metrics["recall"], 0.5)
        self.assertAlmostEqual(metrics["f1"], 0.5)
        self.assertAlmostEqual(metrics["mcc"], 0.0)

    def test_roc_auc_known(self) -> None:
        score = roc_auc([1, 0, 1, 0], [0.9, 0.8, 0.4, 0.1])
        self.assertAlmostEqual(score, 0.75)

    def test_failed_video_is_not_negative(self) -> None:
        decision = video_decision([], "FAILED")
        self.assertIsNone(decision["prediction"])
        self.assertEqual(decision["status"], "FAILED")
        metrics = classification_metrics(["VIOLENT"], ["FAILED"])
        self.assertEqual(metrics["evaluated"], 0)

    def test_test_split_blocked(self) -> None:
        with self.assertRaises(TestSplitBlocked):
            rows_for_split([{"split": "test"}], "test")

    def test_bootstrap_repeats(self) -> None:
        rows = []
        for index in range(6):
            rows.append(
                {
                    "incident_group_id": f"g{index // 2}",
                    "label": "VIOLENT" if index < 4 else "NON_VIOLENT",
                    "prediction": "VIOLENT" if index % 2 == 0 else "NON_VIOLENT",
                }
            )
        first = group_bootstrap(rows, seed=42, replicates=20)
        second = group_bootstrap(rows, seed=42, replicates=20)
        self.assertEqual(first, second)

    def test_state_reset(self) -> None:
        app = AppConfig()
        first = FrameState(app)
        second = FrameState(app)
        first.tracker.tracks[1] = object()
        first.prev_centers[1] = (0.0, 0.0)
        self.assertEqual(second.tracker.tracks, {})
        self.assertEqual(second.prev_centers, {})

    def test_camera_link(self) -> None:
        rows = [
            {"status": "COMPLETED", "incident_group_id": "g", "camera_id": "CAM-01", "prediction": "VIOLENT", "label": "VIOLENT", "max_risk_score": 80},
            {"status": "COMPLETED", "incident_group_id": "g", "camera_id": "CAM-02", "prediction": "NON_VIOLENT", "label": "VIOLENT", "max_risk_score": 10},
        ]
        table = camera_table(rows)
        self.assertEqual(table[0]["outcome"], "one_correct")
        self.assertFalse(table[0]["agreement"])

    def test_alarm_gate_blocks_second_trigger(self) -> None:
        gate = HeadlessAlarmGate(ClipRecorderConfig(clips_dir=".", post_seconds=5, cooldown_seconds=10))
        self.assertEqual(gate.trigger("alarm"), "alarm")
        self.assertIsNone(gate.trigger("alarm"))

    def test_single_track_does_not_force_alarm(self) -> None:
        level, score, _components, reason = apply_direct_rules(
            AppConfig(), [object()], "NORMAL", 10.0, {}, 99, 99, 99, 99, False, 0.0
        )
        self.assertEqual(level, "NORMAL")
        self.assertEqual(score, 10.0)
        self.assertIsNone(reason)

    def test_predictions_written(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "train_predictions.csv"
            write_predictions(
                path,
                [
                    {
                        "sample_id": "A",
                        "label": "VIOLENT",
                        "prediction": "NON_VIOLENT",
                        "status": "COMPLETED",
                        "observation_status": "OBSERVED",
                        "max_risk_score": 1,
                        "mean_risk_score": 1,
                        "median_risk_score": 1,
                        "p95_risk_score": 1,
                        "normal_ms": 1,
                        "warning_ms": 0,
                        "alarm_ms": 0,
                        "alarm_count": 0,
                        "first_alarm_time_ms": None,
                        "processed_frames": 1,
                        "valid_observation_ratio": 1,
                        "processing_time_ms": 1,
                        "mean_fps": 1,
                        "camera_id": "CAM-01",
                        "incident_group_id": "g",
                        "split": "train",
                        "secondary_warning": False,
                        "components_at_max": {"movement_score": 1},
                        "intervals": [],
                        "relative_path": "a.mp4",
                    }
                ],
            )
            text = path.read_text(encoding="utf-8")
            self.assertIn("sample_id", text)
            self.assertIn("movement_score", text)
            self.assertNotIn("test", json.dumps({"split": "train"}))


if __name__ == "__main__":
    unittest.main()
