import sys
import unittest
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR))

from scripts.incident_processor import validate_evidence


class TestIncidentProcessorValidation(unittest.TestCase):

    def test_threshold_without_measurement_requires_review(self):
        source = {
            "alerts": [{
                "annotations": {
                    "description": "CPU threshold is 70%"
                }
            }]
        }
        analysis = {
            "confirmed_facts": ["CPU threshold is 70%"]
        }

        result = validate_evidence(source, analysis)

        self.assertEqual(result["validation_status"], "WARNING")
        self.assertEqual(result["threshold_percentages"], ["70%"])
        self.assertEqual(result["measured_percentages"], [])
        self.assertTrue(result["engineer_review_required"])

    def test_supported_numeric_measurement_passes(self):
        source = {
            "alerts": [{
                "annotations": {
                    "description": "CPU threshold is 70%"
                },
                "cpu_usage_percent": 76.5
            }]
        }
        analysis = {
            "confirmed_facts": ["Measured CPU usage is 76.5%"]
        }

        result = validate_evidence(source, analysis)

        self.assertEqual(result["validation_status"], "PASS")
        self.assertEqual(result["measured_percentages"], ["76.5%"])
        self.assertTrue(result["measurement_data_available"])
        self.assertFalse(result["engineer_review_required"])

    def test_unsupported_measurement_requires_review(self):
        source = {
            "alerts": [{
                "cpu_usage_percent": 76.5
            }]
        }
        analysis = {
            "confirmed_facts": ["CPU usage is 85%"]
        }

        result = validate_evidence(source, analysis)

        self.assertEqual(result["validation_status"], "WARNING")
        self.assertIn(
            "85%",
            result["unsupported_percentage_claims"]
        )
        self.assertTrue(result["engineer_review_required"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
