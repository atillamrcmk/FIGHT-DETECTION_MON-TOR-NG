import unittest

from research.experiments.exp021_temporal.interval_eval import evaluate_intervals


class TemporalIntervalTests(unittest.TestCase):
    def test_pending_labels_do_not_score(self):
        result = evaluate_intervals(
            [{"sample_id": "A", "review_status": "PENDING", "annotation_source": "MANUAL", "start_ms": 0, "end_ms": 1000}],
            [{"sample_id": "A", "start_ms": 0, "end_ms": 1000}],
        )
        self.assertEqual(result["status"], "blocked")
        self.assertIsNone(result["mean_iou"])

    def test_confirmed_fixture_iou(self):
        result = evaluate_intervals(
            [{"sample_id": "A", "review_status": "CONFIRMED", "annotation_source": "MANUAL", "start_ms": 0, "end_ms": 1000}],
            [{"sample_id": "A", "start_ms": 0, "end_ms": 500}],
        )
        self.assertEqual(result["status"], "scored")
        self.assertAlmostEqual(result["mean_iou"], 0.5)


if __name__ == "__main__":
    unittest.main()
