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

Counts and sums match the prior VM run. This demonstrates repeatability on the same historical partition, not evidence of all months running in Cloud Run. Cloud Scheduler trigger and intentional Cloud Run failure test are not yet verified. Student ran terminal commands; AI assisted with deployment guidance, diagnostics and independent database verification. No secrets included.
