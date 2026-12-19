# Cloud Run Job — verified execution, 19 Dec 2026

Student deployed `mobilite-etl` to `northamerica-northeast1` using the repository Dockerfile, dedicated runtime service account, private GCS inputs, Secret Manager and VPC egress through Cloud NAT with an exact Atlas IP allowlist. Source upload used an explicitly selected clean Git archive, not credentials or raw data. The first source deploy failed 403 (Cloud Build service account could not read the staged source); granting the documented Cloud Run Builder role resolved it. Student reported build success and successful Cloud Run execution `mobilite-etl-2t8dk` (1/1 tasks complete).

Independent Atlas query of `mobilite_cloud_run.pipeline_runs`: pipeline started 2026-12-19 06:54:18 UTC, completed `ok` at 06:58:35 UTC, 257.5 s. Silver validated 5,566,351 inputs → 5,481,219 retained rides, no warnings; weather output 720 hours. Independent read-only Neon query on isolated `cloud-vm-test` branch (reused sequentially after disabling VM Cron and stopping VM):

| Mart | Rows after Cloud Run | Ride sum where applicable |
|---|---:|---:|
| daily_rides June 2021 | 30 | 791214 |
| station_day June 2021 | 19731 | 791214 departures |
| hourly_profile 2021 | 24 | 5481219 |
| weather_hourly June 2021 | 720 | — |
| weather_daily June 2021 | 30 | — |

Counts and sums match the prior VM run. This demonstrates repeatability on the same historical partition, not evidence of all months running in Cloud Run. Cloud Scheduler trigger also verified below. Intentional Cloud Run failure test also verified below. Student ran terminal commands; AI assisted with deployment guidance, diagnostics and independent database verification. No secrets included.

## Scheduled repeat execution

Student created Cloud Scheduler job `mobilite-etl-schedule` in Montréal with authenticated OAuth invocation using a dedicated service account granted `roles/run.invoker` on this job only. Temporary schedule `04 07 19 12 *` UTC triggered Cloud Run execution `mobilite-etl-v8q5w` at 07:04:00 UTC on 19 Dec 2026, with scheduler service account shown as RUN BY. Student CLI reported 1/1 complete. Independent Atlas records confirm pipeline start 07:04:12 UTC and status `ok` at 07:06:43 UTC (152 seconds), 5,566,351 → 5,481,219 validated rides and 720 weather hours. A subsequent read-only Neon query confirmed all five counts and ride totals in the table above were unchanged after the scheduled run. This is real scheduled-repeat evidence for June 2021, not a production current-month feed. Student confirmed `Job has been paused.` after demonstration to prevent accidental future runs. 

## Intentional quality-gate failure

Separate job `mobilite-gate-test` reused the built container with a Python command that created a one-row synthetic era-b input with invalid `is_member=5`. It used isolated Atlas database `mobilite_cloud_run_gate`, no Neon secret and no GCS input. Its Cloud Run execution `mobilite-gate-test-z8qtm` failed with exit code 1 as intended (student CLI). Independent Atlas query confirms pipeline `started` at 07:13:40.566 UTC and `failed` at 07:13:40.833 UTC with `error_type: SchemaError`. This is a genuine failure test on synthetic data, not the instructor's official sample. It did not load Gold. The normal scheduled job remained successful and its scheduler was paused.

## Student-provided CLI log excerpts (19 Dec 2026)
Scheduler configuration excerpt (service account address omitted):
```text
httpMethod: POST
schedule: 04 07 19 12 *
scheduleTime: '2026-12-19T07:04:00Z'
state: ENABLED
timeZone: Etc/UTC
```
Cloud Run executions list after timed trigger:
```text
JOB: mobilite-etl
EXECUTION: mobilite-etl-v8q5w
REGION: northamerica-northeast1
RUNNING: 0
COMPLETE: 1 / 1
CREATED: 2026-12-19 07:04:00 UTC
RUN BY: mobilite-scheduler@mobilite-montreal.iam.gserviceaccount.com
```
Actual separate synthetic gate-test excerpt:
```text
Task mobilite-gate-test-z8qtm-task0 failed with exit code: 1 and message: The container exited with an error.
Executing job failed
ERROR: (gcloud.run.jobs.execute) The execution failed.
```
Atlas independently confirmed SchemaError. The student subsequently confirmed: `Job has been paused.` The excerpts are from the student's CLI reports; formatting/prompt and private account details are omitted.
