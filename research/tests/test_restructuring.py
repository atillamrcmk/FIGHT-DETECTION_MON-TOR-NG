import json
import unittest
from pathlib import Path

from app.config import AppConfig
from app.risk.fight_risk_engine import FightRiskEngine
from app.risk.monitoring_risk_engine import MonitoringRiskEngine

from research.datasets.vid_protocol_v2 import build_protocol
from research.evaluation.cctv_metrics import evaluate_record
from research.evaluation import locks
from research.models.registry import load_registry
from research.runner.execute import frozen_hgb_sha256, run_task


ROOT = Path(__file__).resolve().parents[2]
FROZEN_HGB = "e2396b3a2041e5c500c9f33a86ae1ab417bc0382287ca50de97ce12138ae5796"


class LiveAppTests(unittest.TestCase):
    def test_fight_and_monitoring_modes_keep_thresholds(self) -> None:
        for mode in ("FIGHT", "MONITORING"):
            config = AppConfig(mode=mode)
            config.validate()
            self.assertEqual(config.thresholds.warning, 40.0)
            self.assertEqual(config.thresholds.alarm, 70.0)
        self.assertTrue((ROOT / "project" / "yolov8n-pose.pt").is_file())
        self.assertTrue(callable(FightRiskEngine))
        self.assertTrue(callable(MonitoringRiskEngine))

    def test_invalid_mode_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            AppConfig(mode="IDENTITY").validate()


class MetricTests(unittest.TestCase):
    def test_balanced_accuracy_is_primary(self) -> None:
        record = evaluate_record(
            labels=["VIOLENT", "VIOLENT", "NON_VIOLENT", "NON_VIOLENT"],
            predictions=["VIOLENT", "NON_VIOLENT", "NON_VIOLENT", "VIOLENT"],
            scores=[0.9, 0.2, 0.1, 0.8],
            evaluation_unit="short_clip",
            video_count=4,
            analysis_seconds=8,
            peak_vram_bytes=100,
            peak_ram_bytes=200,
            failed_analyses=1,
            attempted_analyses=4,
            false_alarms=3,
            observed_seconds=8,
        )
        self.assertEqual(record["primary_metric"], "balanced_accuracy")
        self.assertAlmostEqual(record["primary_value"], 0.5)
        self.assertEqual(record["resources"]["seconds_per_video"], 2)
        self.assertEqual(record["resources"]["analysis_failure_rate"], 0.25)
        self.assertFalse(record["false_alarms_per_hour"]["reported"])
        self.assertIsNone(record["false_alarms_per_hour"]["value"])
        self.assertFalse(record["detection_latency_seconds"]["reported"])

    def test_long_reference_video_can_report_rate(self) -> None:
        record = evaluate_record(
            labels=["VIOLENT", "NON_VIOLENT"],
            predictions=["VIOLENT", "NON_VIOLENT"],
            evaluation_unit="long_reference_video",
            false_alarms=2,
            observed_seconds=7200,
            latency_seconds=4.5,
        )
        self.assertTrue(record["false_alarms_per_hour"]["reported"])
        self.assertAlmostEqual(record["false_alarms_per_hour"]["value"], 1.0)
        self.assertEqual(record["detection_latency_seconds"]["value"], 4.5)


class ProtocolTests(unittest.TestCase):
    def test_checked_in_protocol_locks_sealed_videos(self) -> None:
        protocol = json.loads((ROOT / "research" / "datasets" / "splits" / "vid_development_protocol_v2.json").read_text(encoding="utf-8"))
        frozen = json.loads((ROOT / "research" / "datasets" / "splits" / "vid_blurred_seed31.json").read_text(encoding="utf-8"))
        sealed = set(frozen["sealed_test_ids"])
        trainable = set(protocol["trainable_ids"])
        quarantine = {item["sample_id"] for item in protocol["quarantine"]}
        self.assertFalse(protocol["scoring_sealed_test"])
        self.assertFalse(trainable & sealed)
        self.assertFalse(quarantine & sealed)
        self.assertFalse(trainable & quarantine)
        self.assertEqual(set(protocol["inner_fit_ids"]) | set(protocol["inner_validation_ids"]), trainable)
        self.assertTrue(protocol["quality_report_match"]["same_groups"])
        self.assertEqual(protocol["crossing_group_count"], 7)
        self.assertEqual(protocol["duplicate_group_count"], 25)
        manifest = (ROOT / "research" / "datasets" / "manifests" / "vid_development_v2.jsonl").read_text(encoding="utf-8")
        for sample_id in sealed:
            self.assertNotIn(f'"{sample_id}"', manifest)

    def test_runner_blocks_training_and_sealed_scores(self) -> None:
        config = json.loads((ROOT / "research" / "configs" / "vid_development_v2.json").read_text(encoding="utf-8"))
        validation = run_task("validate-dataset", config, ROOT)
        self.assertEqual(validation["status"], "valid")
        self.assertFalse(validation["sealed_scored"])
        blocked = run_task("train", config, ROOT)
        self.assertEqual(blocked["status"], "blocked")
        self.assertFalse(blocked["started"])
        with self.assertRaises(RuntimeError):
            locks.assert_no_sealed_scoring({"dataset_id": "vid_blurred", "split": "sealed_test"})
        with self.assertRaises(RuntimeError):
            locks.assert_no_sealed_scoring({"dataset_id": "surveillance_fight", "split": "external_test"})
        with self.assertRaises(RuntimeError):
            locks.assert_no_sealed_scoring({"dataset_id": "airtlab", "split": "test"})
        benchmark = run_task("benchmark", config, ROOT)
        self.assertEqual(benchmark["primary_metric"], "balanced_accuracy")
        self.assertFalse(benchmark["models_trained"])

    def test_quarantine_and_sealed_rows_are_refused(self) -> None:
        protocol = json.loads((ROOT / "research" / "datasets" / "splits" / "vid_development_protocol_v2.json").read_text(encoding="utf-8"))
        frozen = json.loads((ROOT / "research" / "datasets" / "splits" / "vid_blurred_seed31.json").read_text(encoding="utf-8"))
        sealed = set(frozen["sealed_test_ids"])
        quarantine = {item["sample_id"] for item in protocol["quarantine"]}
        trainable = set(protocol["trainable_ids"])
        with self.assertRaises((RuntimeError, locks.TestSplitBlocked)):
            locks.assert_trainable_rows(
                [{"sample_id": next(iter(sealed)), "dataset_id": "vid_blurred", "assigned_split": "sealed_test"}],
                sealed_ids=sealed,
                quarantine_ids=quarantine,
                trainable_ids=trainable,
            )
        with self.assertRaises(locks.TestSplitBlocked):
            locks.assert_trainable_rows(
                [{"sample_id": next(iter(quarantine)), "dataset_id": "vid_blurred", "assigned_split": "development", "protocol_role": "quarantine"}],
                sealed_ids=sealed,
                quarantine_ids=quarantine,
                trainable_ids=trainable,
            )


class RegistryTests(unittest.TestCase):
    def test_frozen_hgb_hash_and_active_count(self) -> None:
        registry = load_registry(ROOT)
        self.assertEqual(registry["frozen_reference"]["sha256"], FROZEN_HGB)
        self.assertEqual(frozen_hgb_sha256(ROOT), FROZEN_HGB)
        self.assertEqual(len(registry["active_candidates"]), 6)
        self.assertEqual(registry["live_thresholds"]["warning"], 40)
        self.assertFalse(registry["copied_to_live_app"])

    def test_protocol_builder_matches_checked_in_counts_without_rewriting(self) -> None:
        frozen_path = ROOT / "research" / "datasets" / "splits" / "vid_blurred_seed31.json"
        before = frozen_path.read_bytes()
        built = build_protocol(ROOT, verify_bytes=False)
        self.assertEqual(frozen_path.read_bytes(), before)
        self.assertEqual(built["duplicate_group_count"], 25)
        self.assertEqual(built["crossing_group_count"], 7)
        self.assertGreater(built["trainable_count"], 0)
        self.assertEqual(built["verified_duplicate_files"], 0)
