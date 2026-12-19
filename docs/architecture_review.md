# Architecture (AI-assisted, historical cloud deployments verified)

```mermaid
flowchart TD
    B[BIXI CSV ZIP] --> S[Staged GCS or local raw files]
    W[Open-Meteo GMT JSON] --> S
    S --> M[MongoDB manifest and raw weather]
    S --> A[Era adapters]
    M --> V[Weather arrays to hourly rows]
    A --> Q[Pandera gates and cleaning counts]
    V --> Q
    Q --> P[Silver Parquet by year and month]
    Q --> L[Mongo DQ and run logs]
    P --> G[Neon gold marts and ops]
    P --> D[Drift reports]
    D --> G
    G --> C[Analysts and ML]
    CR[Cloud Scheduler to Cloud Run Job] --> A
    VM[VM cron] --> A
    L --> MON[Logs and failure monitoring]
```

[Architecture.svg](architecture.svg) is a new project-specific diagram of the tested architecture, not a copy of the instructor diagram. Cloud Run copies staged GCS files to local ephemeral storage; durable silver upload remains pending. Manual raw data staging is required.
