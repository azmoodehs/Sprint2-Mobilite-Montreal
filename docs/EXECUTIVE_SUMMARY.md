# Mobilité Montréal — executive summary
**For the city's mobility director | Real-data verification, 16 December 2026**

The proposed monthly pipeline combines BIXI trip files with Montréal hourly weather into daily ride volumes, time-of-day patterns, station activity and weather metrics. It preserves raw data, maps historical formats to one data contract, validates records and creates queryable SQL marts.

**Actual results.** Three official BIXI archives (2021, 2023, 2024) were downloaded. From 30,632,517 source rides, 30,033,393 passed the pipeline's rules: 5,481,219 (2021), 11,523,690 (2023), 13,028,484 (2024). All five Gold marts for all seasons were uploaded to a dedicated Neon PostgreSQL database and independently reconciled. June 2024 Gold-only reprocessing retained identical counts and sums (1,862,510 rides). These are cleaned records, not official total ridership.

**Drift.** Membership availability breaks in 2023 because the newer source removes the field; the KPI must remain NULL, not zero. Across eras, station identifiers are not directly comparable. In the new format, 2023→2024 duration and hour-of-day PSI are stable, while start-station mix is moderate (PSI 0.107). Annual volumes and daily averages have differing coverage (2021/2023 seasonal vs 2024 full year), so they should not be interpreted as like-for-like growth without aligning months.

**Next decisions.** Obtain stable station identifiers and native ride IDs, request bike type/e-bike flag and station capacity, and validate operational coverage. Official sample data was not supplied in the reviewed package; a synthetic regression fixture was created separately. Atlas and both GCP scheduled deployments are pending authorized accounts. No cloud scheduling or official sample verification is claimed. See the real execution evidence and limitation documents.
