# Review against Brief and interactive roadmap — 2026-12-16
Status: initial findings below are dated 16 Dec; current verification includes official real seasons and actual GCP runs (19 Dec). Brief says checkpoint Dec 14, roadmap says Dec 12; both agree on Dec 20 23:59 submission. Ask instructor which checkpoint date applies. No official sample ZIP, ground truth or generator in upload.

| Component | Finding in original | Adjustment / status |
|---|---|---|
| config.py & .env.example | fixed data dir; placeholder credentials treated as real; GCS setting unused | isolated data dir via environment; empty credentials; GCS pull option |
| storage.py | configured failures silently used local storage; default PostgreSQL driver may not match psycopg installed | fail closed; explicit psycopg driver; local mode only if empty; later verified real cloud connection |
| bronze.py | unknown manifest returned on subsequent attempts; JSON reserialized and mutated | unknown rejected repeatedly; new weather saved from response bytes; GMT request; filename identifies month |
| schema_registry.py | missing station codes became literal nan; name null became sentinel | preserve nullable keys; normalized code strings; original fingerprints accepted as subsets (additive columns not detected) |
| silver.py | schema coercion result discarded; output log inconsistent after cross-chunk duplicates; incomplete edge-hour reindex | use validated frame; correct cross-chunk totals; full calendar hourly range with UTC-aware DST; local ambiguous hour infer or null; unequal arrays hard stop |
| gold.py | delete then append separate transactions; broad catch; inconsistent ops columns; month flag ignored | per-table transactional delete/insert; explicit ops projection; daily and station marts filtered by month; annual hourly profile retained; hourly weather and run-log projection added |
| drift.py | tails outside histogram ignored; top categories excluded new stations; station mix across break misleading | open tails; other bucket; incomparable flag across era; constant-reference handling; transaction; remaining methodological limits below |
| download_bixi.py | interrupted download could persist truncated ZIP; missing requested year printed then succeeded | temporary file then rename; HTTP status; absent year exits nonzero; later verified download of 2021, 2023, 2024 |
| run_pipeline.py | fixed schedule/fallback, no GCS retrieval, month didn't scope marts, missing file no failed log | previous-month mode; pulls GCS staged files; monthly gold; failure exits nonzero; still processes whole raw season |
| Dockerfile | copies pipeline but no way to obtain raw files from bucket | GCS helper now copies staged objects; later built and deployed successfully in Cloud Run |
| sql/schema.sql | mismatched ops projection and no hourly weather or run log | additional tables; PostgreSQL marts verified in Neon |
| tests | 6 original tests pass; instructor ground truth skip; no real end-to-end test | independent integration test executes synthetic CLI, both drift pairs, month reruns, unknown header twice, invalid member gate, DST |
| notebook | blank sections | executed synthetic draft, not official sample evidence |
| docs/architecture.svg | starter diagram provided | retain instructor baseline, decisions plus changes in DESIGN_DECISIONS.md; adapt actual deployment |
| docs/deploy_guide.md | static month in Cloud Scheduler; GCS not used by pipeline; notes only | supplemental corrected deployment steps, evidence template; original kept |
| app/ | empty | no application required by brief |
| requirements.txt | pandas/Pandera compatibility unbounded | limit major pandas and Pandera, add GCS; tested versions in log |
| deliverables | limitations, design decisions, executive summary, deployment evidence missing | documents included; actual cloud evidence added 19 Dec |

## Final verification addendum
Instructor clarified the archive was distributed as folders, not as ZIP; no identifiable official sample/ground truth was available in the reviewed student material and no waiver is confirmed. Both scheduled deployments and isolated gate failure tests are independently verified: see [evidence](deploy_evidence/README.md). The actual seasonal and cloud trials do not establish all planted-defect checks, continuous production scheduling or peer fresh-clone validation.
