import unittest
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from src.review_system import HumanReviewSystem

class TestReviewSystem(unittest.TestCase):
    def setUp(self):
        self.test_csv = os.path.abspath(os.path.join(os.path.dirname(__file__), "test_reviews.csv"))
        self.review_sys = HumanReviewSystem(self.test_csv)

    def tearDown(self):
        if os.path.exists(self.test_csv):
            os.remove(self.test_csv)

    def test_save_and_retrieve_review(self):
        entry = self.review_sys.save_review(
            case_id="TEST-001",
            reviewer_name="Network Architect",
            verdict="Accepted",
            original_root_cause="VLAN missing",
            corrected_root_cause="VLAN missing",
            original_fix="vlan 10",
            corrected_fix="vlan 10",
            correction_rationale="Verified"
        )
        self.assertEqual(entry["case_id"], "TEST-001")
        self.assertEqual(entry["verdict"], "Accepted")

        reviews = self.review_sys.get_all_reviews()
        self.assertEqual(len(reviews), 1)

    def test_compute_metrics(self):
        self.review_sys.save_review("C-1", "Rev", "Accepted", "c", "c", "f", "f", "r")
        self.review_sys.save_review("C-2", "Rev", "Edited", "c", "corr", "f", "corr", "r")
        self.review_sys.save_review("C-3", "Rev", "Rejected", "c", "corr", "f", "corr", "r")

        metrics = self.review_sys.compute_agreement_metrics(total_cases=10)
        self.assertEqual(metrics["reviewed_count"], 3)
        self.assertEqual(metrics["accepted_count"], 1)
        self.assertEqual(metrics["edited_count"], 1)
        self.assertEqual(metrics["rejected_count"], 1)
        self.assertEqual(metrics["responsible_ai_corrected_count"], 2)
        self.assertEqual(metrics["agreement_rate"], 33.3)
