# Real execution record — 16 Dec 2026
Official BIXI data (attribution: BIXI Montréal, CC-BY 4.0, https://bixi.com/en/open-data/) downloaded as archive for 2021, 2023, 2024. Open-Meteo historical weather: https://archive-api.open-meteo.com/v1/archive. Official instructor sample unavailable in supplied ZIP; classmate proposed direct data use, not verified instructor waiver. Real runs use local JSONL (Atlas not connected) and SQLite for transformation/marts followed by HTTPS upload of verified aggregates to dedicated Neon project Mobilite-Montreal (database mobilite). No passwords in package.
2021 initial full pipeline exited 0: 5,566,351 input → 5,481,219 silver rides; 221 daily records, 24 hourly-profile rows, 146,197 station-day rows, 244 weather days, 5,857 hourly weather. Verified independently via Neon SQL counts after upload. Initial weather upload revealed SQLite naive datetime collisions; actual timezone-preserving Parquet used then four stale hours removed with user approval, final count matches.
2023 and 2024 initial attempts failed on missing required start station. Added explicit drop and counted rule (no guessing); new pipeline spills validated data to monthly staging and aggregates one partition at a time. See individual logs for final status. All real data are separate from synthetic fixture. 2021 ran previous revision (before mixed-format timestamp parsing improvement), so reprocessing it with final code may change numbers. Do not claim full 2021 idempotency from the synthetic test.
At the time of the original runs, neither Atlas nor GCP was connected. The source repository has since been published; see the Atlas verification update below. GCP subsequently executed successfully; see 19 Dec addendum.

Completed real seasonal processing:
- 2023 pipeline exit 0: 11,790,840 input → 11,523,690 Silver, 264 daily records, 177,256 station-day, 24 hourly-profile, 8,760 weather hours, 365 weather days. Neon HTTPS upload exit 0 verified all five counts. Drift 2021→2023 completed; membership availability broken, cross-era station mix not comparable.
- 2024 pipeline exit 0: 13,275,326 input → 13,028,484 Silver, 366 daily records, 219,790 station-day, 24 hourly-profile, 8,784 weather hours, 366 weather days. See publish logs and independent counts for remote status. Weather year-round includes leap-year day.
- Real input total 30,632,517 rows; valid Silver total 30,033,393. These are explicit pipeline rules, not total BIXI published ridership comparisons. 2021–2023 operating periods differ; 2024 is full calendar year.

- All five Neon Gold mart counts verified independently for all three seasons (docs/real_evidence/neon_verified_counts.csv), including total rides and station departures. Gold counts exactly equal cleaned ride counts.
- Drift 2023→2024 exit 0: same schema; duration PSI 0.000322, hour PSI 0.002343 (stable); station mix PSI 0.106738 (moderate). Daily ride average is not directly comparable across different calendar coverage. Both real drift pairs in docs/real_evidence/drift_report.csv.
- Gold-only idempotency on real June 2024: 30 daily rows and 1,862,510 rides; 25,021 station-day rows; annual hour profile 24 rows/13,028,484 rides; weather 720 hours; recompute returned identical counts and sums. This is not a whole-pipeline or cloud-schedule test.
- Regression verification: 8 passed + one skipped instructor ground-truth test; the new filename regression separately passed (9 passing checks total).

## Atlas verification — 19 Dec 2026 (Montréal time)
A dedicated free Atlas cluster `MobiliteCluster` in project `Mobilite-Montreal` was connected through the authorized Atlas connector. The previously generated **actual local** Bronze documents for all three real seasons were imported into `mobilite_bronze`, with independent remote count queries after insertion. The initial multi-document weather request exceeded the connector's payload limit (HTTP 413); individual-document requests succeeded.

| Collection | Imported | Independently verified remote count |
|---|---:|---:|
| file_manifest | 7 | 7 |
| weather_raw | 32 | 32 |
| pipeline_runs | 76 | 76 |
| dq_results | 59 | 59 |
| drift_reports | 2 | 2 |

Total: 176 documents. These records include prior local failures and retries. They are not evidence that the original pipeline ran against Atlas or that either GCP deployment executed. A later authenticated end-to-end test was completed separately, as recorded below. No credentials, IP addresses, or infrastructure IDs are published.

## 19 Dec deployment update
The student completed actual VM/Cron and Cloud Run/Scheduler executions using real 2021 inputs staged in GCS, directly connected Atlas and isolated Neon test branch. Both scheduled executions and synthetic invalid-input exit-1 tests are documented in [deployment evidence](deploy_evidence/README.md). Counts/sums after repeat loads stayed unchanged for the historic June 2021 partition; the original independently verified three-season Gold results were not replaced. No live production feed is claimed.
