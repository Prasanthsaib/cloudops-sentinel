# CloudOps Sentinel
### AI-Assisted Infrastructure Monitoring and Incident Analysis

CloudOps Sentinel is a hands-on CloudOps/AIOps learning and portfolio project. It combines Linux health checks, infrastructure observability, threshold-based alerting, incident runbooks, and AI-assisted initial incident analysis in a local lab.

> **Project type:** Personal learning and portfolio project
> **Lab:** Ubuntu 24.04 LTS VM in VirtualBox with a Windows 11 host
> **Languages:** Bash and Python
> **Monitoring:** Prometheus, Node Exporter, Grafana
> **AI:** Ollama with Qwen 2.5 1.5B
> **CI:** GitHub Actions

AI output is advisory. Engineers remain responsible for validating findings and approving operational actions.

---

## 1. Project Objectives

- Monitor Linux infrastructure health and identify CPU, memory, disk, and system-load conditions.
- Collect and visualize infrastructure metrics.
- Generate alerts when configured thresholds are exceeded.
- Route alert notifications to a Python webhook receiver.
- Use a locally hosted language model to assist with initial incident analysis.
- Compare percentage claims in AI output against values in the source alert payload.
- Maintain version-controlled scripts, runbooks, and CI validation.

## 2. Architecture

The lab uses two machines on a local network:

- **Windows 11 host:** Runs Ollama and the Qwen 2.5 1.5B model.
- **Ubuntu 24.04 LTS VM:** Runs Linux monitoring, Grafana alerting, the Python webhook receiver, and incident-processing scripts.

```text
Ubuntu Linux VM
    |
    v
Node Exporter (9100)
    |
    v
Prometheus (9090)
    |
    v
Grafana dashboards and alert rules
    |
    v
Grafana contact point
    |
    v
Python AI webhook receiver (9101)
    |
    v
Incident processor ------> Ollama API on Windows host (11434)
    |                                  |
    |                                  v
    |                             Qwen 2.5 1.5B
    |                                  |
    <----------------------------------+
    |
    v
Percentage evidence validation
    |
    v
Structured JSON incident report
```

The Ollama API address is environment-specific and may need updating if the Windows host IP changes.

### Network communication and outputs

- Grafana sends alerts to the webhook on `127.0.0.1:9101`.
- The Ubuntu incident processor communicates with Ollama on the Windows host at port `11434`.
- The evidence validator checks percentage claims and flags cases requiring engineer review.
- Incident reports are saved under `reports/`; webhook activity is logged under `logs/`.
- The Windows host IP may change when the local network assigns a new address.

## 3. Technology Stack

| Category | Technology |
|---|---|
| Operating systems | Ubuntu 24.04 LTS, Windows 11 |
| Virtualization | Oracle VirtualBox |
| Scripting | Bash, Python |
| Metrics exporter | Prometheus Node Exporter |
| Metrics collection | Prometheus |
| Dashboards and alerting | Grafana |
| Local AI runtime | Ollama |
| Language model | Qwen 2.5 1.5B |
| Version control | Git |
| Repository hosting | GitHub |
| Continuous integration | GitHub Actions |

## 4. Linux Infrastructure Monitoring

The Bash health-check script is `scripts/health_check.sh`. It checks root filesystem utilization, CPU utilization, memory utilization, and system load. It classifies conditions as `OK`, `WARNING`, or `CRITICAL` and records timestamped alerts in `logs/alerts.log`.

### Bash health-check thresholds

| Resource | OK | WARNING | CRITICAL |
|---|---:|---:|---:|
| Root disk | Below 80% | 80–89% | 90% and above |
| CPU | Below 70% | 70–85% | Above 85% |
| Memory | Below 80% | 80–89% | 90% and above |

These are the Bash script thresholds. Grafana alert rules are configured separately.

Run the check:

```bash
chmod +x scripts/health_check.sh
./scripts/health_check.sh
```

View its alert log:

```bash
cat logs/alerts.log
```

## 5. Monitoring and Observability

Prometheus collects metrics exposed by Node Exporter. Grafana uses Prometheus as its data source.

| Component | Port |
|---|---:|
| Node Exporter | 9100 |
| Prometheus | 9090 |
| Grafana | 3000 |

The Grafana dashboard includes CPU, memory, and root disk utilization panels.

### Example PromQL

**CPU utilization**

```promql
100 * (1 - avg by(instance) (rate(node_cpu_seconds_total{mode="idle"}[5m])))
```

**Memory utilization**

```promql
100 * (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)
```

**Root disk utilization**

```promql
100 * (1 - node_filesystem_avail_bytes{mountpoint="/"} / node_filesystem_size_bytes{mountpoint="/"})
```

## 6. Alerting and Notification Integration

Grafana alert rules monitor CPU, memory, and root disk utilization. Configured thresholds are CPU above 70%, memory above 80%, and root disk above 80%.

The Grafana contact point `CloudOps-Lab-Notifications` forwards notifications to the Python AI webhook receiver:

- Endpoint: `/alerts`
- Port: `9101`
- Method: `POST`
- Payload: Grafana alert notification JSON

The receiver accepts notifications and starts background incident processing. The original webhook receiver on port `9099` is retained. Node Exporter continues to use port `9100`.

## 7. AI-Assisted Incident Analysis

The AI workflow uses:

- `scripts/ai_webhook_receiver.py` — receives Grafana notifications.
- `scripts/incident_processor.py` — extracts alert details and coordinates analysis.
- Ollama — provides local model inference.
- Qwen 2.5 1.5B — generates structured troubleshooting analysis.

### Processing workflow

1. The webhook receiver accepts a Grafana alert notification.
2. The incident processor extracts alert details and context.
3. The processor sends a prompt to the Ollama API on the Windows host.
4. Qwen generates structured troubleshooting analysis.
5. The evidence validator checks percentage claims against the original alert payload.
6. The processor saves the analysis and validation results as a JSON report under `reports/`.

The analysis can include an incident overview, severity, confirmed facts, possible causes, investigation steps, safe recommendations, recovery verification, and limitations. AI output is advisory and must be reviewed by an engineer.

## 8. Evidence Validation

The evidence validator compares percentage values in AI-generated analysis with percentage values present in the original alert payload.

- **PASS:** No unsupported percentage claims were detected by this check.
- **FAIL:** One or more percentage claims were not supported by the source payload.

**Limitation:** The validator checks percentage values only. It does not perform complete semantic fact-checking and cannot guarantee that every explanation, suspected cause, command, or recommendation is correct. A PASS result is not proof that the entire AI response is factually correct.

## 9. Continuous Integration with GitHub Actions

The workflow is `.github/workflows/ci.yml`. It runs on pushes to `master` and pull requests targeting `master`, using an Ubuntu GitHub-hosted runner.

Automated checks:

- Bash syntax validation using `bash -n`.
- Python syntax validation using `python -m py_compile`.

The initial workflow run completed successfully.

## 10. Repository Structure

```text
cloudops-sentinel/
├── .github/workflows/ci.yml
├── runbooks/
│   ├── cpu-high-usage.md
│   ├── memory-high-usage.md
│   └── disk-high-usage.md
├── scripts/
│   ├── health_check.sh
│   ├── ai_webhook_receiver.py
│   ├── evidence_validator.py
│   ├── incident_processor.py
│   ├── memory_stress.py
│   └── webhook_receiver.py
├── test-data/cpu-alert.json
├── .gitignore
└── README.md
```

Generated logs, AI incident reports, Python cache files, and the local incident-processor backup are excluded from Git tracking.

## 11. Prerequisites and Lab Setup

### Prerequisites

- Ubuntu 24.04 LTS VM, Python 3, Bash, and Git.
- Prometheus, Node Exporter, and Grafana.
- Windows 11 host with Ollama installed and the Qwen 2.5 1.5B model available.
- Local network connectivity between Ubuntu and Windows.

### Clone the repository

```bash
git clone https://github.com/Siddartharjun/cloudops-sentinel.git
cd cloudops-sentinel
```

### Run the Linux health check

```bash
chmod +x scripts/health_check.sh
./scripts/health_check.sh
```

### Python dependencies

The project scripts use Python standard-library modules only. No third-party pip packages or `requirements.txt` installation is currently needed.

### AI integration configuration


The incident processor calls the Ollama API on the Windows host. Update the `OLLAMA_URL` constant in `scripts/incident_processor.py` to use your Windows host's current LAN IP, for example `http://<WINDOWS_HOST_IP>:11434/api/generate`. Do not use the Ubuntu VM IP here. Confirm that Ollama is running, the `qwen2.5:1.5b` model is available, and the API is reachable from Ubuntu before testing AI processing.

The AI webhook receiver listens on port `9101` and is managed in this lab by the `cloudops-ai-webhook` systemd service. Useful Ubuntu checks:

```bash
sudo systemctl status cloudops-ai-webhook --no-pager
sudo ss -ltnp | grep ':9101'
sudo journalctl -u cloudops-ai-webhook -n 30 --no-pager
```

The monitoring services must also be running for the complete monitoring-to-alert workflow.

## 12. Runbooks and Incident Investigation

The `runbooks/` directory contains operational guidance for:

- `cpu-high-usage.md`
- `memory-high-usage.md`
- `disk-high-usage.md`

AI recommendations should be compared with the relevant runbook and actual environment before action is taken.

## 13. Testing and Validation

Validation performed during development included:

- Running the Bash health check and reviewing timestamped alert logs.
- Confirming Prometheus can scrape Node Exporter.
- Configuring Grafana dashboards and alert rules.
- Sending a sample Grafana-style payload to the AI webhook receiver.
- Confirming the receiver accepts the request and the incident processor generates a JSON report.
- Confirming GitHub Actions passes Bash and Python syntax checks and the unit test suite.
- Hardening the webhook systemd service with restricted privileges, filesystem protections and a localhost-only listener.
- Confirming generated incident reports have owner-only file permissions.

**Validation results:** CPU, memory and disk alert firing and recovery scenarios were tested during development. The webhook accepted simulated alert payloads and generated structured JSON incident reports. Following systemd hardening, the webhook was restarted, returned HTTP 200 for a live test request, and generated a new incident report. GitHub Actions CI completed successfully, including Bash and Python validation and unit tests.

## 14. Limitations and Future Enhancements

### Current limitations

- This is a local learning lab, not a production deployment.
- The small AI model may produce incomplete or inaccurate analysis.
- Evidence validation checks percentage claims only; it is not comprehensive fact verification.
- AI recommendations are not executed autonomously.
- Ollama depends on the Windows host being available on the local network.
- The latest post-hardening test verified direct webhook delivery; a fresh Grafana-to-webhook firing and recovery test after the hardening change remains a useful additional check.

### Future enhancements

- Repeat Grafana firing and recovery tests after service hardening.
- Improve evidence validation beyond percentage matching.
- Add structured application and system log context.
- Expand automated tests to cover additional webhook and incident-processing scenarios.
- Add optional Terraform-based cloud infrastructure, with explicit cost controls.
- Explore additional observability and AIOps integrations.

The current project does not require paid AWS infrastructure.

## 15. Project Disclaimer

CloudOps Sentinel is a personal learning and portfolio project. It is not connected to any employer's or client's production infrastructure. It demonstrates monitoring, alerting, incident investigation, and AI-assisted operational support. It does not replace engineering judgement, approved runbooks, change management, or production incident procedures.

---

**CloudOps Sentinel — Observe. Analyze. Assist. Accelerate.**
