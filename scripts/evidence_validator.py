
import json
import re
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def extract_percentages(text):
    """Find percentage values in text."""
    return set(re.findall(r"\b\d+(?:\.\d+)?%", text))


def validate_report(report_path, source_path):
    """Compare AI percentage claims against source alert data."""

    with open(report_path, "r", encoding="utf-8") as file:
        report = json.load(file)

    with open(source_path, "r", encoding="utf-8") as file:
        source = json.load(file)

    source_text = json.dumps(source)
    analysis_text = json.dumps(report.get("ai_analysis", {}))

    source_percentages = extract_percentages(source_text)
    ai_percentages = extract_percentages(analysis_text)

    unsupported = sorted(ai_percentages - source_percentages)

    validation = {
        "validation_status": "PASS" if not unsupported else "WARNING",
        "source_percentages": sorted(source_percentages),
        "ai_report_percentages": sorted(ai_percentages),
        "unsupported_percentage_claims": unsupported,
        "note": (
            "All percentage claims found in the AI report are present "
            "in the source payload."
            if not unsupported else
            "The AI report contains percentage values not found "
            "in the original alert payload. Engineer review required."
        )
    }

    print("\n===== CLOUDOPS SENTINEL EVIDENCE VALIDATION =====")
    print(json.dumps(validation, indent=2))

    return validation


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(
            "Usage: python3 scripts/evidence_validator.py "
            "<incident_report.json> <source_alert.json>"
        )
        sys.exit(1)

    validate_report(
        Path(sys.argv[1]),
        Path(sys.argv[2])
    )
