# Actual deployment evidence — pending
Do NOT submit local logs as GCP evidence.
| Evidence | VM + cron | Cloud Run + Scheduler |
|---|---|---|
| Scheduled job config (no secret values) | pending | pending |
| Successful scheduled execution timestamp, exit 0 | pending | pending |
| Intentional gate failure timestamp, exit 1 (isolated test DB) | pending | pending |
| Two runs same historical month, before/after counts & sums | pending | pending |
| Hands-on setup, redeploy time, idle costs, secrets, failure detection, dependency upgrades | pending | pending |
Use actual logs from the relevant cloud console and Neon queries. Redact URI passwords, access tokens, service account keys and personal identifiers. Do not stage a fake ride file in the production bucket; use a separate test prefix/bucket and database.
