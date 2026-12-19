# Actual deployment evidence — 19 Dec 2026

| Evidence | VM + Cron | Cloud Run + Scheduler |
|---|---|---|
| Scheduled config and successful execution | [Verified](VM_CRON_VERIFIED.md), 06:15 UTC start | [Verified](CLOUD_RUN_VERIFIED.md), 07:04 UTC trigger, execution `mobilite-etl-v8q5w` |
| Actual pipeline elapsed time | 229 seconds (scheduled) | 257.5 seconds manual; 152 seconds scheduled |
| Intentional invalid data failure | Exit 1, Atlas SchemaError | Exit 1, Atlas SchemaError, `mobilite-gate-test-z8qtm` |
| Repeated historic partition | June 2021 unchanged counts/sums | June 2021 unchanged counts/sums |
| Credentials | local .env mode 600 | Secret Manager, dedicated runtime identity |
| Idle state | VM stopped (student CLI) | Scheduled job paused (student CLI) |

Both paths reused the same tested Python pipeline and isolated Neon test branch sequentially; MongoDB databases are distinct. GCS staged real 2021 data. Actual setup/redeploy duration and idle charges were not instrumented; compare qualitatively (VM disk persists and can require patching, Cloud Run container rebuilds dependencies and uses ephemeral working storage; NAT, GCS, registry and retained disks may incur charges even when jobs are idle). Alerts beyond observed exit status and Atlas run logs, full recurring production source staging, official planted-defect sample, and fresh-clone peer verification remain to be completed if required. This evidence comprises actual student terminal outcomes and independent read-only database queries, not fabricated screenshots. No secrets included.
