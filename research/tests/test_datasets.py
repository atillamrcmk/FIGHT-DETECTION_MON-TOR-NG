import json
import tempfile
import unittest
from pathlib import Path

import cv2

from research.dataset_tools.adapters import AIRTLabDatasetAdapter, DatasetStructureError, RWF2000DatasetAdapter
from research.dataset_tools.annotations import AnnotationError, AnnotationRepository
from research.dataset_tools.builder import DatasetManifestBuilder, DatasetValidator, summarize, write_manifest
from research.dataset_tools.split import assign_group_splits, split_conflict
from research.experiments.hashing import sha256_file


def _clip(path: Path, color: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 10.0, (32, 24))
    if not writer.isOpened():
        raise RuntimeError("Test videosu yazılamadı.")
    import numpy as np

    frame = np.full((24, 32, 3), color, dtype=np.uint8)
    for _ in range(5):
        writer.write(frame)
    writer.release()


class DatasetTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _tree(self) -> None:
        _clip(self.root / "violent" / "cam1" / "act-a.mp4", 20)
        _clip(self.root / "violent" / "cam2" / "act-a.mp4", 40)
        _clip(self.root / "non-violent" / "cam1" / "act-b.mp4", 80)
        _clip(self.root / "non-violent" / "cam2" / "act-b.mp4", 120)

    def test_manifest_and_labels(self) -> None:
        self._tree()
        rows = DatasetManifestBuilder().build(AIRTLabDatasetAdapter(), self.root, seed=42)
        self.assertEqual(len(rows), 4)
        self.assertEqual({row["label"] for row in rows}, {"VIOLENT", "NON_VIOLENT"})
        groups = {row["incident_group_id"] for row in rows}
        self.assertEqual(groups, {"airtlab:violent:act-a", "airtlab:non-violent:act-b"})
        self.assertTrue(all(row["sha256"] and len(row["sha256"]) == 64 for row in rows))
        jsonl = self.root / "out.jsonl"
        csv_path = self.root / "out.csv"
        write_manifest(rows, jsonl, csv_path)
        self.assertEqual(len(jsonl.read_text(encoding="utf-8").splitlines()), 4)

    def test_invalid_file_is_kept(self) -> None:
        self._tree()
        bad = self.root / "violent" / "cam1" / "broken.mp4"
        bad.write_bytes(b"not a video")
        rows = DatasetManifestBuilder().build(AIRTLabDatasetAdapter(), self.root, seed=42)
        invalid = [row for row in rows if row["validation_status"] != "VALID"]
        self.assertEqual(len(invalid), 1)
        self.assertTrue(bad.exists())

    def test_sha256_matches_file(self) -> None:
        path = self.root / "one.bin"
        path.write_bytes(b"abc")
        self.assertEqual(sha256_file(path), "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")

    def test_group_split_has_no_overlap_and_repeats(self) -> None:
        rows = []
        for index in range(30):
            label = "VIOLENT" if index < 20 else "NON_VIOLENT"
            group = f"g{index}"
            for camera in (1, 2):
                rows.append({"incident_group_id": group, "label": label, "camera": camera, "sample_id": f"{group}-{camera}"})
        first = assign_group_splits(rows, seed=42)
        second = assign_group_splits(rows, seed=42)
        self.assertEqual([row["split"] for row in first], [row["split"] for row in second])
        self.assertEqual(split_conflict(first), [])
        by_group: dict[str, set[str]] = {}
        for row in first:
            by_group.setdefault(row["incident_group_id"], set()).add(row["split"])
        self.assertTrue(all(len(value) == 1 for value in by_group.values()))
        train = {row["incident_group_id"] for row in first if row["split"] == "train"}
        test = {row["incident_group_id"] for row in first if row["split"] == "test"}
        self.assertEqual(train & test, set())

    def test_unexpected_layout(self) -> None:
        (self.root / "misc").mkdir()
        with self.assertRaises(DatasetStructureError):
            AIRTLabDatasetAdapter().discover(self.root)
        with self.assertRaises(DatasetStructureError):
            RWF2000DatasetAdapter().discover(self.root / "missing-rwf")

    def test_missing_metadata_stays_null(self) -> None:
        summary = summarize(
            [
                {
                    "label": "UNKNOWN",
                    "validation_status": "INVALID",
                    "duration_ms": None,
                    "width": None,
                    "height": None,
                    "fps": None,
                    "codec": None,
                    "sha256": None,
                    "camera_id": None,
                    "incident_group_id": "g",
                    "split": "unassigned",
                    "annotation_status": "video_label_only",
                }
            ]
        )
        self.assertEqual(summary["missing_metadata"], 1)
        self.assertIsNone(summary["duration_ms_mean"])

    def test_annotations_save_edit_and_reject_bad_interval(self) -> None:
        repo = AnnotationRepository(self.root / "ann.jsonl")
        repo.save(
            {
                "sample_id": "AIRTLAB_0001",
                "annotation_id": "ANN_001",
                "label": "VIOLENT_INTERVAL",
                "start_ms": 100,
                "end_ms": 400,
                "review_status": "PENDING",
                "annotation_source": "MANUAL",
            }
        )
        updated = repo.update("ANN_001", {"end_ms": 500, "notes": "düzeltildi"})
        self.assertEqual(updated["end_ms"], 500)
        stored = json.loads(repo.path.read_text(encoding="utf-8").strip())
        self.assertEqual(stored["notes"], "düzeltildi")
        with self.assertRaises(AnnotationError):
            repo.save(
                {
                    "sample_id": "AIRTLAB_0001",
                    "annotation_id": "ANN_002",
                    "label": "VIOLENT_INTERVAL",
                    "start_ms": 50,
                    "end_ms": 10,
                    "review_status": "PENDING",
                    "annotation_source": "MANUAL",
                }
            )

    def test_duplicate_hash_reported(self) -> None:
        rows = [
            {"sample_id": "A", "sha256": "aa"},
            {"sample_id": "B", "sha256": "aa"},
        ]
        self.assertEqual(DatasetValidator().duplicates(rows), ["aa"])


if __name__ == "__main__":
    unittest.main()
