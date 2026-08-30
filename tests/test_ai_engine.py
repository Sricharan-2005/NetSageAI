import unittest
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from src.ai_engine import NetSageAIEngine

class TestAIEngine(unittest.TestCase):
    def setUp(self):
        self.engine = NetSageAIEngine()

    def test_diagnose_schema_compliance(self):
        symptom = "PC-1 in VLAN 10 cannot ping default gateway"
        topology = "PC-1 -> SW1 -> Router-1"
        show_outputs = "Access Mode VLAN: 10 (inactive)"

        diag = self.engine.diagnose_case("CASE-001", symptom, topology, show_outputs, simulate_ai_error=False)

        required_keys = ["root_cause", "confidence", "confidence_score", "osi_layer", "concept_tag", "evidence", "next_command", "fix_steps", "risk_assessment"]
        for k in required_keys:
            self.assertIn(k, diag, f"Missing key in AI diagnosis: {k}")

        self.assertIn(diag["confidence"], ["High", "Medium", "Low"])
        self.assertIsInstance(diag["confidence_score"], float)
        self.assertIsInstance(diag["evidence"], list)
        self.assertTrue(len(diag["evidence"]) > 0)
        self.assertTrue(len(diag["fix_steps"]) > 0)
