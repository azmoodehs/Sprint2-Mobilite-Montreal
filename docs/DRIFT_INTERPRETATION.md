# Distribution drift — interpretation and ownership (final audit)

Source: `docs/real_evidence/drift_report.csv`, `hourly_profile.csv` and `daily_rides.csv` from actual BIXI execution. Pipeline PSI thresholds: < 0.10 stable; 0.10–0.25 moderate; ≥ 0.25 major. These are operational heuristics, not statistically universal cut-offs: review high PSI with analysts rather than interpreting a statistically significant p-value alone as operational deterioration. For numeric duration KS p-values are in the existing report (3.7e-13 for 2021→2023; 0.0039 for 2023→2024); large samples make small shifts significant.

| Pair | Duration PSI | Hour PSI | Weekday PSI | Station mix PSI |
|---|---:|---:|---:|---|
| 2021→2023 | 0.000877 | 0.010013 | 0.000782 | Not comparable (code vs name) |
| 2023→2024 | 0.000322 | 0.002343 | 0.001137 | 0.106738 (moderate) |

Supplemental descriptive empirical KS D statistics were calculated on 19 Dec from the **full observed aggregate ride counts** by local hour and weekday, by normalizing cumulative counts and taking the maximum absolute CDF difference. They are not additional pipeline-stored KS results and do not have inferential p-values (discrete/circular variables have ties and boundary dependence).

| Pair | Hour CDF D | Weekday CDF D |
|---|---:|---:|
| 2021→2023 | 0.014290 | 0.012188 |
| 2023→2024 | 0.011031 | 0.008964 |

Station labels are nominal; KS would invent an arbitrary order. Use categorical PSI and investigate changes in station coverage, name matching or real station demand; cross-era identifiers cannot be reconciled without a stable mapping. Daily levels compare observed days only; unequal coverage makes annual growth misleading. No causal conclusions from these metrics.

| Flag | Responsible reviewer | Action |
|---|---|---|
| Unknown schema | Data engineer | Stop ingestion, register compatible adapter and retest. |
| Lost membership KPI | Data owner / product analyst | Update metric contract and dashboards; keep NULL, request replacement data. |
| Moderate station mix | Mobility analyst with data engineer | Compare station coverage, renames, openings and comparable months before interpreting change. |
| Material behavioral shift | Analyst / ML owner | Check source quality, validate features on recent comparable observations, review model performance before retraining. |

Remaining limitation: the existing automatic drift report computes KS for duration only; it uses PSI for hour, weekday and station mix. The supplemental hour/day D values are reproducible from the included actual CSV exports, but are not persisted automatically by the pipeline. No fake sample or fabricated metrics.
