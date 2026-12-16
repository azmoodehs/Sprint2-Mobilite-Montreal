# AI-assisted review modifications: see docs/AI_CONTRIBUTIONS.md.
"""
run_pipeline.py — the orchestrator. One command, idempotent, re-runnable for any month.

  python -m src.run_pipeline --sample                 # process every file in data/bronze/bixi + weather JSON on disk
  python -m src.run_pipeline --season 2023            # process the raw files whose name contains 2023, fetch weather Apr–Nov 2023
  python -m src.run_pipeline --season 2024 --month 6  # one month of weather + the 2024 file(s)
  python -m src.run_pipeline --drift 2021 2023        # drift report only

Steps: bronze (register + weather) → silver (transform, validate, parquet) → gold (marts) → drift.
Exit code 1 on a hard failure (schema drift, quality gate) so a scheduler can alert.
"""
from __future__ import annotations

import argparse
import sys
import time
import traceback
from pathlib import Path

from . import config
from .bronze import fetch_weather, load_weather_file, log_run
from .silver import process_rides_file, process_weather, QualityGateError
from .gold import load_gold, sync_ops
from .drift import drift_report
from .schema_registry import SchemaDriftError


def find_station_file(rides_file: Path) -> Path | None:
    """Pre-2022 files come with a Stations_<year>.csv next to them."""
    year = next((y for y in range(2014, 2022) if str(y) in rides_file.name or str(y) in rides_file.parts), None)
    if year is None:
        return None
    for cand in sorted(rides_file.parent.glob("*.csv")):
        if "tation" in cand.name.lower() and str(year) in cand.name:
            return cand
    return None


def rides_files(season: int | None) -> list[Path]:
    files = sorted(p for p in (config.BRONZE / "bixi").rglob("*.csv") if "tation" not in p.name.lower())
    if season:
        files = [f for f in files if str(season) in f.name or str(season) in f.parts]
    return files


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", action="store_true", help="process everything already in data/bronze (no network)")
    ap.add_argument("--season", type=int); ap.add_argument("--month", type=int)
    ap.add_argument("--drift", nargs=2, type=int, metavar=("REF", "CUR"))
    ap.add_argument("--skip-weather", action="store_true")
    ap.add_argument("--previous-month", action="store_true")
    a = ap.parse_args(argv)
    if a.previous_month:
        import pandas as pd
        prev = pd.Timestamp.now(tz=config.TZ).normalize().replace(day=1) - pd.Timedelta(days=1)
        a.season, a.month = prev.year, prev.month
    if not (a.sample or a.season or a.drift) or (a.month and not 1 <= a.month <= 12):
        ap.error("Choose --sample, --season YYYY, --previous-month or --drift REF CUR; month must be 1–12")
    t0 = time.time()
    try:
        log_run("pipeline", "started", args=vars(a))
        if a.drift and not (a.sample or a.season):
            print(drift_report(*a.drift).to_string(index=False)); return 0
        if config.GCS_BUCKET:
            from .gcs_input import pull_bronze
            pull_bronze(a.season)
        # ---- bronze: weather
        if not a.skip_weather:
            if a.sample:
                for f in sorted((config.BRONZE / "weather").glob("*.json")):
                    d = load_weather_file(f); process_weather(d["year"], d["month"])
            else:
                months = [a.month] if a.month else list(range(1,13)) if a.season >= 2023 else config.SEASON_MONTHS
                for m in months:
                    d = fetch_weather(a.season, m); process_weather(d["year"], d["month"])
        # ---- bronze → silver: rides
        files = rides_files(None if a.sample else a.season)
        if not files:
            raise FileNotFoundError("No ride files: obtain official sample ZIP or download BIXI seasons")
        for f in files:
            res = process_rides_file(f, find_station_file(f))
            print(f"silver ← {f.name} [{res['schema_era']}] {res['rows_in']:,} → {res['rows_out']:,} rows; warnings: {res['warnings'] or 'none'}")
        # ---- gold
        counts = load_gold(None if a.sample else [a.season], a.month); print("gold:", counts)
        # ---- drift
        if a.drift:
            print(drift_report(*a.drift).to_string(index=False))
        log_run("pipeline", "ok", seconds=round(time.time() - t0, 1)); sync_ops(); print(f"done in {time.time()-t0:.1f}s")
        return 0
    except (SchemaDriftError, QualityGateError) as exc:
        log_run("pipeline", "failed", error=str(exc)); print("PIPELINE STOPPED:", exc); return 1
    except Exception as exc:  # noqa: BLE001
        try: log_run("pipeline", "failed", error_type=type(exc).__name__)
        except Exception: pass
        print("PIPELINE STOPPED:", type(exc).__name__); return 1


if __name__ == "__main__":
    sys.exit(main())
