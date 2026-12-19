# Database and Google Cloud reproduction steps
See REAL_EXECUTION.md for the actual dedicated Neon project, verified results, and local real runs; Atlas now contains 176 verified real Bronze records imported from the local run; both GCP deployments, actual Atlas-backed runs and failure tests have now been verified. See deploy_evidence/README.md. Instructions below are for reproduction and production follow-up.
## 1. Official sample and database connections
If required, obtain the official extracted sample folders from the instructor (the instructor clarified they were distributed unzipped). Extract to data/bronze. Use MongoDB Atlas cluster with a dedicated database user, scoped network access; use a separate Neon database/branch for sample; the real project Mobilite-Montreal already exists and its database is mobilite. Use your own credentials locally; never send passwords in chat. Copy .env.example to .env and populate MONGODB_URI, MONGO_DB, DATABASE_URL. For Neon copy the Python/psycopg URL; use sslmode=require; PostgreSQL URL is converted to postgresql+psycopg internally. Do not paste surrounding quotes or shell prompt; URL-encode special password characters. In Neon SQL Editor select intended database and execute all sql/schema.sql. Make sure both connections work before pipeline. Configured connection failure now stops rather than silently using local.
Run python -m src.run_pipeline --sample --drift 2021 2023 then python -m src.run_pipeline --drift 2023 2024. Confirm terminal names Atlas and Neon, inspect collections and SQL; record sample counts and run logs.

## 2. Real seasons
Use separate .env credentials/database names and fresh dedicated data directory; do not mix synthetic/sample and real. Run from project root:
```bash
python -m src.download_bixi --list
python -m src.download_bixi --seasons 2021 2023 2024
python -m src.run_pipeline --season 2021
python -m src.run_pipeline --season 2023
python -m src.run_pipeline --season 2024
python -m src.run_pipeline --drift 2021 2023
python -m src.run_pipeline --drift 2023 2024
```
If headers differ, inspect actual CSV column names and adjust adapters deliberately; do not bypass gate. The final code requests all 12 months of weather for 2023 onward. Verify actual ride coverage. Benchmark RAM and disk; if full season fails, document honestly and optimize partition reads. SQL:
```sql
SELECT season, month, COUNT(*) AS days, SUM(rides) AS rides
FROM gold.daily_rides GROUP BY season,month ORDER BY season,month;
SELECT season, COUNT(member_share) AS member_nonnull FROM gold.daily_rides GROUP BY season;
SELECT COUNT(*) FROM gold.station_day WHERE season=2024 AND month=6;
SELECT * FROM ops.drift_report ORDER BY ref_season,cur_season,metric;
SELECT step,status,at FROM ops.pipeline_runs ORDER BY at DESC LIMIT 20;
```
For fixed-month idempotency run python -m src.run_pipeline --season 2024 --month 6 twice and record rows and sums before/after. Inspect Atlas file_manifest, weather_raw, dq_results, pipeline_runs, drift_reports. Update notebook with actual queries, dates and charts.

## 3. Cloud prerequisites
Use authorized GCP project; verify billing/cost and approvals first. Stage extracted BIXI CSV files (including pre-2022 station files) under gs://YOUR_BUCKET/bronze/bixi/<year>/ and weather JSON if available under bronze/weather/. For example gcloud storage cp --recursive data/bronze/bixi gs://YOUR_BUCKET/bronze/ (check actual object layout). Runtime service identity gets bucket object viewer (not admin), restricted Atlas/Neon access, and Secret Manager accessor on specific secrets. GCS helper copies objects into local ephemeral job storage. Stage updated raw files externally before scheduled month; no auto-publisher. Use a fixed historical month for demonstrations before enabling live previous-month scheduling. If no source exists for last month, job fails with exit 1. Archive weather availability may lag early-month schedule.

## 4. VM (no Docker)
Create approved Compute Engine VM in northamerica-northeast1 with sufficient RAM/disk, attached service account authorized to read bucket. SSH, install Python 3.12/venv and git, clone repository; configure .env with GCS_BUCKET and DB URLs (chmod 600). Install requirements in venv. Run fixed historical month twice, inspect exit status, compare Neon. Schedule via crontab, using real repo path and a lock to prevent VM overlap:
```cron
CRON_TZ=America/Toronto
15 6 1 * * cd /home/USER/REPO && flock -n /tmp/mobilite.lock .venv/bin/python -m src.run_pipeline --previous-month >> data/logs/cron.log 2>&1
```
Confirm VM cron supports CRON_TZ or set VM timezone and verify actual schedule. Ensure log directory exists. Verify cron log and Mongo run events. Use isolated test database and staged bad CSV for intentional gate failure, not production.

## 5. Cloud Run Job + Cloud Scheduler
Use console or gcloud; the source deployment builds with Dockerfile. Enable Run, Cloud Build, Artifact Registry, Cloud Scheduler, Secret Manager APIs. Create runtime service account and separate scheduler invoker with job-scoped roles/run.invoker. Put DB URLs in Secret Manager using console (no passwords printed). Grant runtime account secret accessor on those two secrets. Use secret versions, region, project, bucket and account you actually created. Example Bash command, placeholders:
```bash
gcloud run jobs deploy mobilite-etl --source . --region northamerica-northeast1 \
  --service-account RUNTIME_SA_EMAIL \
  --set-secrets MONGODB_URI=mobilite-mongo:1,DATABASE_URL=mobilite-pg:1 \
  --set-env-vars GCS_BUCKET=YOUR_BUCKET,MONGO_DB=mobilite_bronze \
  --args=--season,2024,--month,6 --memory=8Gi --task-timeout=3600s --max-retries=0
gcloud run jobs execute mobilite-etl --region northamerica-northeast1 --wait
```
Adjust memory/time to measured size and budget. Verify real output, then execute again and compare Neon. Test failed gate in isolated test job/bucket/database. Update normal job args to --previous-month before scheduling:
```bash
gcloud run jobs update mobilite-etl --region northamerica-northeast1 --args=--previous-month
gcloud scheduler jobs create http mobilite-monthly --location northamerica-northeast1 \
  --schedule="15 6 1 * *" --time-zone=America/Toronto \
  --uri="https://run.googleapis.com/v2/projects/YOUR_PROJECT/locations/northamerica-northeast1/jobs/mobilite-etl:run" \
  --http-method=POST --oauth-service-account-email=SCHEDULER_SA_EMAIL
```
Configure Cloud Logging alerts for failed job execution, not merely Scheduler request success. Avoid simultaneous execution on VM and Cloud Run with the same DB; use separate branches for comparison. Pause schedules and stop/delete unused resources when finished, subject to course requirements.
Official references (example commands are templates; actual executed results in deployment evidence): https://docs.cloud.google.com/run/docs/execute/jobs-on-schedule ; https://docs.cloud.google.com/run/docs/configuring/jobs/secrets

## 6. Evidence required
Fill docs/deploy_evidence/README.md from own observations. Capture sanitized scheduler config, successful and failing logs, two same-month runs row counts and sums for each path, actual elapsed setup/redeploy time, idle state, secret location, failure handling and upgrade risk. Update architecture with actual services and complete fresh-clone peer verification. Never label the local synthetic notebook as actual cloud results.

## Actual tested networking and build
The historical Cloud Run test used Direct VPC egress `--network=default --subnet=default --vpc-egress=all-traffic`, a regional Cloud NAT with static egress IP allowlisted on Atlas, and a clean Git archive containing only Dockerfile, requirements, src, sql and .dockerignore. Cloud Build needed `roles/run.builder` on the build service account after a source storage 403. Runtime had read-only GCS and per-secret access. The successful fixed-month job used 2 CPU, 8 GiB, one task, no retries and 1800 s timeout. Do not enable previous-month scheduling until inputs are actually staged for the target period. Pause the test schedule and retain/delete resources as agreed with instructor and account owner; unused NAT, IPs, registry, disks and buckets can consume credit.
