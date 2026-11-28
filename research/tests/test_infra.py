from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from research.experiments.config import ConfigError, load_config, validate_config
from research.experiments.devices import decide_device
from research.experiments.hashing import sha256_file
from research.experiments.identity import new_experiment_id
from research.experiments.manifest import ManifestError, validate_manifest
from research.experiments.pose_bench import run_pose_benchmark
from research.experiments.store import ResultExistsError, create_run_directory, write_frame_csv, write_json


ROOT = Path(__file__).resolve().parents[2]


def _config() -> dict:
    return json.loads((ROOT / "research" / "configs" / "baseline_fight_cpu.json").read_text(encoding="utf-8"))


class ConfigTests(unittest.TestCase):
    def test_baseline_file_loads(self) -> None:
        data = load_config(ROOT / "research" / "configs" / "baseline_fight_cpu.json")
        self.assertEqual(data["risk_thresholds"]["warning"], 40.0)
        self.assertEqual(data["risk_thresholds"]["alarm"], 70.0)
        self.assertEqual(data["input_resolution"], 640)

    def test_baseline_matches_live_app(self) -> None:
        from research.experiments.guard import mismatches_against_app

        self.assertEqual(mismatches_against_app(_config()), [])

    def test_missing_field_rejected(self) -> None:
        data = _config()
        del data["seed"]
        with self.assertRaises(ConfigError):
            validate_config(data)


class IdentityAndStoreTests(unittest.TestCase):
    def test_ids_differ(self) -> None:
        self.assertNotEqual(new_experiment_id(), new_experiment_id())

    def test_existing_folder_is_kept(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            identifier, folder = create_run_directory(root, "EXP-TEST")
            self.assertTrue(folder.is_dir())
            (folder / "config.json").write_text("{}", encoding="utf-8")
            with self.assertRaises(ResultExistsError):
                create_run_directory(root, identifier)
            self.assertEqual((folder / "config.json").read_text(encoding="utf-8"), "{}")

    def test_json_and_csv(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            write_json(folder / "metrics.json", {"status": "COMPLETED", "mean_ms": 1.5})
            write_frame_csv(folder / "frame_metrics.csv", [{"repeat": 0, "frame_index": 1, "measured": 1, "failed": 0, "decode_ms": 1.0}])
            stored = json.loads((folder / "metrics.json").read_text(encoding="utf-8"))
            self.assertEqual(stored["status"], "COMPLETED")
            text = (folder / "frame_metrics.csv").read_text(encoding="utf-8")
            self.assertIn("decode_ms", text)
            self.assertIn("1.0", text)


class HashAndManifestTests(unittest.TestCase):
    def test_sha256(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a.bin"
            path.write_bytes(b"abc")
            self.assertEqual(sha256_file(path), "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")

    def test_manifest_group_split(self) -> None:
        sample = {
            "sample_id": "S-001",
            "dataset_name": "x",
            "dataset_version": "1",
            "source_reference": "local",
            "license": "unknown",
            "video_path": "missing.mp4",
            "sha256": "0" * 64,
            "duration_s": 1,
            "fps": 25,
            "width": 64,
            "height": 64,
            "scene_id": "scene",
            "incident_group_id": "G-1",
            "camera_id": "CAM-01",
            "annotation_status": "none",
            "split": "train",
        }
        other = dict(sample)
        other["sample_id"] = "S-002"
        other["camera_id"] = "CAM-02"
        other["split"] = "test"
        with self.assertRaises(ManifestError):
            validate_manifest({"samples": [sample, other]})
        other["split"] = "train"
        validate_manifest({"samples": [sample, other]})

    def test_empty_example_manifest(self) -> None:
        document = json.loads((ROOT / "research" / "datasets" / "manifests" / "schema_example.json").read_text(encoding="utf-8"))
        validate_manifest(document)


class DeviceAndMissingInputTests(unittest.TestCase):
    def test_cuda_absent_is_not_run(self) -> None:
        decision = decide_device("cuda", cuda_available=False)
        self.assertEqual(decision.status, "NOT_RUN")
        self.assertIsNone(decision.device_used)
        self.assertEqual(decision.cpu_option, "cpu")

    def test_cpu_ready(self) -> None:
        decision = decide_device("cpu", cuda_available=False)
        self.assertEqual(decision.status, "READY")
        self.assertEqual(decision.device_used, "cpu")

    def test_missing_files_do_not_invent_metrics(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            folder = run_pose_benchmark(
                _config(),
                repo_root=ROOT,
                video_path=Path(tmp) / "yok.mp4",
                results_root=Path(tmp) / "results",
                device="cpu",
            )
            metrics = json.loads((folder / "metrics.json").read_text(encoding="utf-8"))
            self.assertEqual(metrics["status"], "MISSING_INPUT")
            self.assertNotIn("mean_ms", json.dumps(metrics.get("repeats", [])))

    def test_cuda_request_on_this_interpreter_is_not_run(self) -> None:
        import torch

        if torch.cuda.is_available():
            self.skipTest("Bu yorumlayıcıda CUDA var.")
        with tempfile.TemporaryDirectory() as tmp:
            video = Path(tmp) / "kisa.avi"
            _write_avi(video)
            folder = run_pose_benchmark(
                _config(),
                repo_root=ROOT,
                video_path=video,
                results_root=Path(tmp) / "results",
                device="cuda",
            )
            metrics = json.loads((folder / "metrics.json").read_text(encoding="utf-8"))
            self.assertEqual(metrics["status"], "NOT_RUN")
            self.assertNotIn("repeats", metrics)


def _write_avi(path: Path) -> None:
    import cv2
    import numpy as np

    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), 10, (32, 32))
    if not writer.isOpened():
        raise RuntimeError("sentetik video açılamadı")
    writer.write(np.zeros((32, 32, 3), dtype=np.uint8))
    writer.release()


if __name__ == "__main__":
    unittest.main()
