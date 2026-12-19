# Sprint 2 · Mobilité Montréal — corrected project and verified deployments

420-977-VA · Vanier College · Due 20 Dec 2026, 23:59 Montréal time.
This is the corrected student project with real seasonal processing and independently verified historical cloud execution. Review the remaining limitations before submission. All modifications and new deliverables were AI-assisted; the original instructor material is retained where appropriate. Student must review and be able to explain every layer. See docs/AI_CONTRIBUTIONS.md.

## Quick start (Windows PowerShell)
Clone or extract the project, open the project folder (the one with src and requirements.txt).
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
```
On Linux/macOS use python3.12 -m venv .venv and .venv/bin/python instead.

## Local smoke demo ONLY (no accounts needed)
Do not set real database credentials for this test. Use a new empty directory.
```powershell
$env:MOBILITE_DATA_DIR = "$PWD/data/demo"
$env:MONGODB_URI = ""
$env:DATABASE_URL = ""
$env:GCS_BUCKET = ""
.\.venv\Scripts\python.exe tools/make_demo_fixture.py
.\.venv\Scripts\python.exe -m src.run_pipeline --sample --drift 2021 2023
.\.venv\Scripts\python.exe -m src.run_pipeline --drift 2023 2024
.\.venv\Scripts\python.exe tools/build_demo_notebook.py
```
The notebook executes only synthetic data, with a fresh isolated data directory. The notebook output is evidence of local verification, not cloud or actual BIXI. Remove the local demo environment variables before running official data (new terminal is easiest). Do not commit data or .env.

## Official instructor sample (not verified)
The instructor clarified that the sample archive had been uploaded as already-extracted folders rather than a ZIP. The reviewed materials did not contain an identifiable official sample fixture or ground truth; a classmate suggested downloading real BIXI archives instead. Real BIXI was used, but an explicit instructor waiver of the planted-defect sample requirement has not been confirmed. The instructor generator and ground truth are not included. Do not label the separate synthetic regression fixture as the official sample.
Extract sample so data/bronze/bixi and data/bronze/weather contain CSV and JSON. Configure a separate sample Atlas database and Neon database/branch. Then execute:
```bash
python -m src.run_pipeline --sample --drift 2021 2023
python -m src.run_pipeline --drift 2023 2024
```
Record actual counts for all planted defects from the official sample.

## Real seasons and cloud
See docs/DEPLOYMENT_STEPS.md for database setup, real downloads, SQL, GCP, and evidence.
Use separate real-data storage and DB from demo/sample. Never mix sample and real ride records.
Inspect docs/AUDIT.md for remaining gaps and docs/LIMITATIONS.md for methodological caveats.
The course brief, roadmap and instructor-only files are intentionally omitted from this public repository; consult the course platform.

## Data/privacy and contribution
BIXI Montréal open trip data (CC BY 4.0, Ville de Montréal); Open-Meteo historical weather (CC BY 4.0). The supplied categories contain no personal data; if a user ID were added, minimize collection, pseudonymize, restrict access, define retention and consult privacy requirements. No real secrets belong in the repo.
Original starter: instructor. AI review, patch, regression fixture/tests, demo notebook and documentation: ChatGPT. Student executed the actual GCP deployment, Cron and Scheduler commands and reviewed terminal results; AI assisted with code, instructions, diagnostics, independent database verification and drafting.

## Real data verification revision (16 Dec 2026)
The classmate's filename-only year detection fix is applied to both discovery and explicit URLs. Nested season paths are already supported. The official BIXI archives downloaded successfully for 2021, 2023 and 2024; raw multi-GB data is not bundled. See docs/REAL_EXECUTION.md and docs/real_evidence for verified counts. Full local execution logs are retained in the private submission package. A dedicated Neon project Mobilite-Montreal was created with the student's approval. Direct TCP is unavailable in the review environment; tools/publish_neon_http.py uses authenticated Neon HTTPS to upload real aggregate marts. It is not a substitute for both required GCP deployments.

## Atlas status — 19 Dec 2026
176 real Bronze documents were imported into Atlas and independently counted. See [real execution record](docs/REAL_EXECUTION.md). This is a transfer of earlier local execution records, not a fresh Atlas-backed pipeline run. GCP deployment subsequently succeeded; see below.

## Actual GCP deployment — 19 Dec 2026
- [VM + Cron](docs/deploy_evidence/VM_CRON_VERIFIED.md): real successful scheduled run, isolated synthetic quality-gate failure, repeated Gold counts and sums.
- [Cloud Run + Scheduler](docs/deploy_evidence/CLOUD_RUN_VERIFIED.md): successful manual and time-triggered runs, independent Atlas/Neon verification and isolated synthetic failure with exit 1. One historical June 2021 partition was exercised, not a continuous live monthly feed.
- [Evidence and remaining checks](docs/deploy_evidence/README.md).
- VM stopped, temporary Scheduler paused after demonstration. Raw data and secrets are not in GitHub. Remaining checks: official sample/ground truth if required, peer fresh-clone verification, measured cost/operational metrics and production automation improvements. Do not claim these are complete.

## Deployment comparison (observed tests)

| Operational question | VM + Cron | Cloud Run + Scheduler |
|---|---|---|
| Manual setup | Created VM, SSH, venv, private .env, crontab, GCS access | Secret Manager, service accounts, static outbound IP/NAT, source build, job and scheduler |
| Change/redeploy | Pull code and rerun with venv; fixed a SQL typing error during testing | Build a new image and deploy Job; resolved source-build IAM 403 |
| Observed scheduled runtime | 229.5 s | 152 s (also 257.5 s manual) |
| Idle resources | VM stopped; retained disk and bucket may cost | Scheduler paused; NAT, reserved IP, registry and bucket may cost; no idle job compute |
| Secrets | .env with mode 600, not in Git | Secret Manager, job-scoped service account access |
| Failure detection | Cron log exit 1 and Atlas SchemaError record | Failed Cloud Run execution exit 1 and Atlas SchemaError record |
| Host Python upgrades | VM Python/venv can change; pin and retest dependencies | Python 3.12 image isolates host runtime; rebuild/retest image for upgrades |

No measured setup time or itemized cloud cost claimed. Runtime comparisons are from one historical partition each; caching and infrastructure differ. See [actual evidence](docs/deploy_evidence/README.md).

## Contributions

| Contributor | Work |
|---|---|
| Somayeh Azmoodeh (student) | Supplied assignment, configured accounts and cloud resources, ran the VM and Cloud Run deployment and scheduled/gate tests, supplied actual terminal outcomes. |
| Instructor | Original starter and course requirements. |
| Classmate | Suggested direct BIXI download and filename-only year detection correction. |
| ChatGPT (AI assistant) | Reviewed and modified pipeline, created regression fixtures and notebooks, assisted troubleshooting and deployment commands, independently queried databases, drafted documentation and original architecture diagram. |

See [AI contributions](docs/AI_CONTRIBUTIONS.md). Student should be able to explain all code and decisions.

[Final architecture diagram](docs/architecture.svg) · [Pipeline walkthrough](notebooks/pipeline_walkthrough.ipynb) · [Real execution notebook](notebooks/real_execution_evidence.ipynb).

## Final requirement review
[Final brief/roadmap audit](docs/FINAL_AUDIT.md) · [Drift interpretation and action owners](docs/DRIFT_INTERPRETATION.md). Official sample, independent fresh-clone peer test and automatic KS coverage gaps are disclosed, not represented as completed.
