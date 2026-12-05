
import json
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR / "scripts"))

from evidence_validator import validate_report


class TestEvidenceValidator(unittest.TestCase):

    def run_validation(self, source_data, ai_data):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)

            source_file = temp_path / "source.json"
            report_file = temp_path / "report.json"

            source_file.write_text(
                json.dumps(source_data), encoding="utf-8"
            )
            report_file.write_text(
                json.dumps({"ai_analysis": ai_data}),
                encoding="utf-8"
            )

            return validate_report(report_file, source_file)

    def test_supported_percentage_passes(self):
        source = {"threshold": "70%"}
        ai_report = {"summary": "CPU threshold is 70%"}

        result = self.run_validation(source, ai_report)

        self.assertEqual(result["validation_status"], "PASS")

    def test_unsupported_percentage_warns(self):
        source = {"threshold": "70%"}
        ai_report = {"summary": "CPU usage reached 75%"}

        result = self.run_validation(source, ai_report)

        self.assertEqual(result["validation_status"], "WARNING")
        self.assertIn("75%", result["unsupported_percentage_claims"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
