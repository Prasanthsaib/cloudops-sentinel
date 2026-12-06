import json
import re
import urllib.request
from datetime import datetime
from pathlib import Path

# Configuration
OLLAMA_URL = "http://192.168.1.23:11434/api/generate"
MODEL = "qwen2.5:1.5b"

BASE_DIR = Path(__file__).resolve().parent.parent
REPORT_DIR = BASE_DIR / "reports"


def extract_incidents(payload):
    """Extract incident information from Grafana webhook data."""

    incidents = []

    for alert in payload.get("alerts", []):
        labels = alert.get("labels", {})
        annotations = alert.get("annotations", {})

        incidents.append({
            "status": alert.get("status", "unknown"),
            "alert_name": labels.get("alertname", "Unknown alert"),
            "severity": labels.get("severity", "unspecified"),
            "instance": labels.get("instance", "unknown"),
            "summary": annotations.get("summary", ""),
            "description": annotations.get("description", ""),
            "starts_at": alert.get("startsAt", ""),
            "ends_at": alert.get("endsAt", "")
        })

    return incidents


def ask_local_ai(incidents):
    """Send incident context to local Ollama."""

    prompt = f"""
You are CloudOps Sentinel, a cautious AI infrastructure incident analyst.

Analyse this Grafana alert data:

{json.dumps(incidents, indent=2)}

Return a JSON object containing:
- incident_overview
- severity_assessment
- confirmed_facts
- possible_causes
- investigation_steps
- safe_recommendations
- recovery_verification
- limitations

Evidence rules:
1. Only input information is a confirmed fact.
2. An alert threshold is not an actual measured metric.
3. Never invent CPU, memory, disk or network measurements.
4. State when measurements are unavailable.
5. Separate confirmed facts from hypotheses.
6. Provide relevant Linux investigation commands and explain them.
7. Never recommend destructive commands.
8. Never claim remediation has been performed.
9. Mention missing information and limitations.
10. Never treat an alert threshold as an actual measured value.
11. Use only measurements explicitly present in the alert payload.
12. If actual measurements are missing, clearly state that they are unavailable.
13. Do not invent severity, root causes, system changes or recovery actions.
14. Treat possible causes as hypotheses, not confirmed facts.
15. For resolved alerts, do not claim the root cause is fixed unless evidence confirms it.
16. Recommend diagnostic commands relevant to the affected resource.
17. Never recommend rebooting or deleting files without evidence and explicit human approval.
18. Ensure every recommendation is safe, specific and supported by available evidence.
19. Never recommend increasing CPU or memory allocation without measured evidence.
20. Prefer read-only diagnostic commands such as top, ps, free -h and df -h before suggesting changes.
21. A resolved alert confirms the alert condition cleared; it does not prove the root cause was fixed.
22. Never state that an incident is resolved or recovered unless the incoming alert status or monitoring evidence supports it.

Return valid JSON only.
"""

    request_data = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "format": "json"
    }

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(request_data).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=300) as response:
        result = json.loads(response.read().decode("utf-8"))

    return json.loads(result["response"])


def extract_percentages(text):
    """Find percentage values in text."""

    return set(re.findall(r"\b\d+(?:\.\d+)?%", text))


def extract_source_evidence(payload):
    """Separate threshold percentages from explicitly identified measurements."""

    threshold_percentages = set()
    measured_percentages = set()
    source_percentages = set()

    measurement_fields = {
        "measured_value",
        "metric_value",
        "current_value",
        "cpu_usage_percent",
        "memory_usage_percent",
        "disk_usage_percent",
        "measured_percentage",
        "measurement"
    }

    threshold_words = (
        "threshold",
        "configured limit",
        "alert limit",
        "above",
        "below",
        "exceeded the configured"
    )

    def inspect(value, parent_key=""):
        if isinstance(value, dict):
            for key, item in value.items():
                inspect(item, str(key).lower())

        elif isinstance(value, list):
            for item in value:
                inspect(item, parent_key)

        elif isinstance(value, str):
            percentages = extract_percentages(value)
            source_percentages.update(percentages)

            if any(word in value.lower() for word in threshold_words):
                threshold_percentages.update(percentages)

            if parent_key in measurement_fields:
                measured_percentages.update(percentages)

        elif isinstance(value, (int, float)) and not isinstance(value, bool):
            if parent_key in {
                "cpu_usage_percent",
                "memory_usage_percent",
                "disk_usage_percent",
                "measured_percentage",
                "measured_percent"
            }:
                percentage = f"{value:g}%"
                source_percentages.add(percentage)
                measured_percentages.add(percentage)

    inspect(payload)

    return {
        "source_percentages": source_percentages,
        "threshold_percentages": threshold_percentages,
        "measured_percentages": measured_percentages
    }


def validate_evidence(source_payload, ai_analysis):
    """Validate AI percentage claims against source evidence."""

    evidence = extract_source_evidence(source_payload)

    source_percentages = evidence["source_percentages"]
    threshold_percentages = evidence["threshold_percentages"]
    measured_percentages = evidence["measured_percentages"]

    ai_percentages = extract_percentages(
        json.dumps(ai_analysis)
    )

    unsupported = sorted(ai_percentages - source_percentages)

    unsupported_measurements = sorted(
        ai_percentages - threshold_percentages - measured_percentages
    )

    measurement_available = bool(measured_percentages)

    engineer_review_required = (
        bool(unsupported) or not measurement_available
    )

    validation_status = (
        "WARNING" if engineer_review_required else "PASS"
    )

    if unsupported:
        note = (
            "Unsupported percentage claims detected. "
            "Engineer review required."
        )
    elif not measurement_available:
        note = (
            "No explicitly identified actual measurements found. "
            "Threshold percentages must not be treated as measurements. "
            "Engineer review required."
        )
    else:
        note = (
            "Percentage claims are supported by source evidence. "
            "This does not establish full factual accuracy."
        )

    return {
        "validation_status": validation_status,
        "check_performed": (
            "Threshold and explicitly identified measurement "
            "percentages compared against AI claims"
        ),
        "source_percentages": sorted(source_percentages),
        "threshold_percentages": sorted(threshold_percentages),
        "measured_percentages": sorted(measured_percentages),
        "measurement_data_available": measurement_available,
        "ai_report_percentages": sorted(ai_percentages),
        "unsupported_percentage_claims": unsupported,
        "unsupported_measurement_claims": unsupported_measurements,
        "engineer_review_required": engineer_review_required,
        "note": note,
        "limitations": (
            "This validator checks percentage evidence only. "
            "It does not verify every factual statement, diagnosis, "
            "command, recommendation or semantic claim. "
            "Explicitly identified measurement fields must be "
            "provided by the source payload."
        )
    }



def process_alert(payload):
    """Analyse an alert, validate evidence and save the incident report."""

    incidents = extract_incidents(payload)

    if not incidents:
        raise ValueError("No alerts found in the webhook payload.")

    print("CloudOps Sentinel: Sending incident to local AI...")

    analysis = ask_local_ai(incidents)

    print("CloudOps Sentinel: Validating AI evidence...")

    validation = validate_evidence(payload, analysis)

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    report = {
        "generated_at": datetime.now().isoformat(),
        "model": MODEL,
        "source": "Grafana webhook",
        "alerts": incidents,
        "ai_analysis": analysis,
        "evidence_validation": validation
    }

    report_path = REPORT_DIR / f"incident_{timestamp}.json"

    report_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    print("\nAI incident analysis completed.")
    print("Evidence validation:", validation["validation_status"])
    print("Unsupported percentage claims:",
          validation["unsupported_percentage_claims"])
    print("Engineer review required:",
          validation["engineer_review_required"])
    print("Report saved:", report_path)

    return report


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="CloudOps Sentinel AI Incident Processor"
    )

    parser.add_argument(
        "payload",
        help="Path to Grafana webhook JSON payload"
    )

    args = parser.parse_args()

    with open(args.payload, "r", encoding="utf-8") as file:
        webhook_payload = json.load(file)

    report = process_alert(webhook_payload)

    print("\n===== AI INCIDENT ANALYSIS =====")
    print(json.dumps(report["ai_analysis"], indent=2))

    print("\n===== EVIDENCE VALIDATION =====")
    print(json.dumps(report["evidence_validation"], indent=2))
