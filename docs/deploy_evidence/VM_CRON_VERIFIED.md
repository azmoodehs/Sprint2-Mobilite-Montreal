# VM + Cron execution evidence — 19 Dec 2026

The student created a Google Compute Engine Debian 12 VM (e2-standard-2, Montréal region), private GCS bucket with official 2021 BIXI ZIP and two extracted CSVs, and a restricted service account. The VM connected to the real Atlas database `mobilite_cloud_vm` and isolated Neon branch `cloud-vm-test`. The main Gold database was not changed.

The initial VM execution reached Silver and failed during operational Gold synchronization with SQLSTATE 42804 (nullable numeric field inferred as text). A code fix was committed; the Gold-only retry succeeded. The verified Cron schedule was configured for 19 Dec 2026 06:15 UTC (student-provided terminal output). Atlas independently returned a pipeline start at 06:15:04 UTC and completion with status ok at 06:18:52 UTC, 229 seconds. No fabricated screenshots or execution logs.

| Mart | Before scheduled run | After scheduled run | Verified after sum |
|---|---:|---:|---:|
| daily_rides (June 2021) | 30 | 30 | 791214 rides |
| station_day (June 2021) | 19731 | 19731 | 791214 departures |
| hourly_profile (2021) | 24 | 24 | 5481219 rides |
| weather_hourly (June 2021) | 720 | 720 | — |
| weather_daily (June 2021) | 30 | 30 | — |

Atlas logs independently confirm 5,566,351 input and 5,481,219 validated rides, plus 720 weather hours. This shows repeat loading of the chosen historical partition with unchanged counts and ride sums (not a proof of byte-identical all fields or a full automated recurring monthly feed). Capture VM cron journal for additional trigger evidence. Intentional failing quality-gate run on VM and Cloud Run/Scheduler execution remain pending. Stop VM after demonstration and remove one-time cron entry to prevent unintended usage. AI-assisted fix and independent verification; original commands executed by student.

