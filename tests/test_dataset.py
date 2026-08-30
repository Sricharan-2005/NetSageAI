import unittest
import json
import csv
import os

class TestDataset(unittest.TestCase):
    def setUp(self):
        self.data_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))
        self.json_path = os.path.join(self.data_dir, "cases.json")
        self.csv_path = os.path.join(self.data_dir, "cases.csv")

    def test_json_file_exists_and_count(self):
        self.assertTrue(os.path.exists(self.json_path), "cases.json must exist")
        with open(self.json_path, "r", encoding="utf-8") as f:
            cases = json.load(f)
        self.assertGreaterEqual(len(cases), 30, "Dataset must contain at least 30 cases")
        self.assertEqual(len(cases), 32, "Dataset should contain 32 comprehensive cases")

    def test_case_mandatory_fields(self):
        with open(self.json_path, "r", encoding="utf-8") as f:
            cases = json.load(f)
        
        required_fields = ["case_id", "title", "symptom", "topology_note", "show_outputs", "expected_fault", "osi_layer", "concept_tag", "severity", "ground_truth_fix"]
        valid_layers = ["Layer 1", "Layer 2", "Layer 3", "Layer 4", "Layer 7"]
        valid_severities = ["Low", "Medium", "High", "Critical"]

        for c in cases:
            for field in required_fields:
                self.assertIn(field, c, f"Case {c.get('case_id')} missing field {field}")
                self.assertTrue(str(c[field]).strip(), f"Case {c.get('case_id')} field {field} is empty")
            
            self.assertTrue(any(vl in c["osi_layer"] for vl in valid_layers), f"Invalid OSI layer in {c['case_id']}: {c['osi_layer']}")
            self.assertIn(c["severity"], valid_severities, f"Invalid severity in {c['case_id']}: {c['severity']}")

    def test_csv_matches_json(self):
        self.assertTrue(os.path.exists(self.csv_path), "cases.csv must exist")
        with open(self.json_path, "r", encoding="utf-8") as f:
            json_cases = json.load(f)
        
        with open(self.csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            csv_cases = list(reader)

        self.assertEqual(len(json_cases), len(csv_cases), "CSV row count must match JSON item count")
