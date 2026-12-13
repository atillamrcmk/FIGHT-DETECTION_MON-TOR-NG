import json
import unittest
from pathlib import Path

from research.experiments.phase24.lock import assert_training_rows


ROOT = Path(__file__).resolve().parents[2]


class ExternalLockTests(unittest.TestCase):
    def test_surveillance_split_is_external_only(self):
        split_path = ROOT / "research" / "datasets" / "splits" / "surveillance_fight_external.json"
        if not split_path.exists():
            self.skipTest("Surveillance manifest henüz yok.")
        split = json.loads(split_path.read_text(encoding="utf-8"))
        self.assertFalse(split["training_allowed"])
        self.assertEqual(split["assigned_split"], "external_test")
        rows = [
            json.loads(line)
            for line in (ROOT / "research" / "datasets" / "manifests" / "surveillance_fight.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        self.assertTrue(rows)
        self.assertTrue(all(row["assigned_split"] == "external_test" for row in rows))
        with self.assertRaises(RuntimeError):
            assert_training_rows(rows[:1])


if __name__ == "__main__":
    unittest.main()
