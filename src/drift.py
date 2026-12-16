# AI-assisted review modifications: see docs/AI_CONTRIBUTIONS.md.
"""
drift.py — drift as a data-quality problem.

Three kinds, all written to ops.drift_report:
  schema drift        columns of each source file vs the registered eras (from the manifest)
  KPI continuity      a metric that stops being computable (member_share after 2021)
  distribution drift  PSI and KS between a reference season and a current season for
                      duration, hour-of-day, start-station mix, daily volume
Thresholds: PSI < 0.10 stable · 0.10–0.25 moderate · > 0.25 major.  KS p < 0.01 flags a shift
(with large n almost everything is "significant" — PSI carries the decision, KS is informative).
"""
from __future__ import annotations

from datetime import datetime, timezone

import numpy as np
import pandas as pd
from scipy import stats

from . import config
from .silver import read_silver_rides, iter_ride_months
from .storage import gold_engine, qualify, bronze_db
from . import storage
from .bronze import log_run


def psi(ref: np.ndarray, cur: np.ndarray, bins: int | np.ndarray = 10) -> float:
    ref, cur = np.asarray(ref), np.asarray(cur)
    if not len(ref) or not len(cur):
        return float("nan")
    if isinstance(bins, int):
        edges = np.unique(np.quantile(ref, np.linspace(0, 1, bins + 1)))
        if len(edges) == 1:
            edges = np.r_[-np.inf, edges[0], np.nextafter(edges[0], np.inf), np.inf]
    else:
        edges = bins
    edges = np.unique(np.r_[-np.inf, edges[1:-1], np.inf])
    r = np.histogram(ref, edges)[0] / len(ref); c = np.histogram(cur, edges)[0] / len(cur)
    r = np.clip(r, 1e-6, None); c = np.clip(c, 1e-6, None)
    return float(np.sum((c - r) * np.log(c / r)))


def psi_categorical(ref: pd.Series, cur: pd.Series, top: int = 50) -> float:
    cats = ref.value_counts().head(top).index
    r = ref.value_counts(normalize=True).reindex(cats).fillna(0).values; c = cur.value_counts(normalize=True).reindex(cats).fillna(0).values
    r = np.r_[r, max(0, 1-r.sum())]; c = np.r_[c, max(0, 1-c.sum())]
    r = np.clip(r, 1e-6, None); c = np.clip(c, 1e-6, None)
    return float(np.sum((c - r) * np.log(c / r)))


def level(p: float) -> str:
    if not np.isfinite(p): return "unavailable"
    return "stable" if p < 0.10 else "moderate" if p < 0.25 else "major"


def drift_report(ref_season: int, cur_season: int, sample: int = 200_000) -> pd.DataFrame:
    # AI-assisted bounded memory: deterministic random priority sample across
    # all rides, exact daily volume from all month partitions.
    rng = np.random.default_rng(0)
    def gather(year):
        selected = pd.DataFrame(); volumes = []
        cols=["ride_id","season","start_ts","duration_sec","schema_era","is_member","start_lat","start_station_key"]
        for chunk in iter_ride_months([year],cols):
            volumes.append(chunk.groupby(chunk["start_ts"].dt.tz_convert(config.TZ).dt.date).size())
            cur = chunk.assign(_priority=rng.random(len(chunk))).nsmallest(sample,"_priority")
            selected = pd.concat([selected,cur],ignore_index=True).nsmallest(sample,"_priority")
        if selected.empty: raise RuntimeError(f"need silver data for season {year}")
        return selected, pd.concat(volumes).groupby(level=0).sum()
    ref, vol_ref = gather(ref_season)
    cur, vol_cur = gather(cur_season)
    rows = []
    now = datetime.now(timezone.utc).isoformat()

    def add(metric, kind, value, detail, flag):
        rows.append({"ref_season": ref_season, "cur_season": cur_season, "metric": metric, "kind": kind, "value": float(value) if value is not None else None,
                     "detail": detail, "flag": flag, "computed_at": now})

    # schema drift: eras present per season
    eras_ref, eras_cur = sorted(ref["schema_era"].unique()), sorted(cur["schema_era"].unique())
    add("schema_era", "schema", None, f"{eras_ref} -> {eras_cur}", "changed" if eras_ref != eras_cur else "same")
    # KPI continuity
    for col in ["is_member", "start_lat", "duration_sec"]:
        nr, nc = ref[col].notna().mean(), cur[col].notna().mean()
        add(f"{col}_availability", "kpi_continuity", nc - nr, f"non-null share {nr:.2f} -> {nc:.2f}", "broken" if nr > 0.5 > nc or nc > 0.5 > nr else "ok")
    # distribution drift
    d_ref = ref["duration_sec"].dropna().values; d_cur = cur["duration_sec"].dropna().values
    p = psi(d_ref, d_cur); ks = stats.ks_2samp(d_ref, d_cur)
    add("duration_sec", "psi", p, f"median {np.median(d_ref)/60:.1f} -> {np.median(d_cur)/60:.1f} min; KS p={ks.pvalue:.2g}", level(p))
    h_ref = ref["start_ts"].dt.tz_convert(config.TZ).dt.hour.values; h_cur = cur["start_ts"].dt.tz_convert(config.TZ).dt.hour.values
    p = psi(h_ref, h_cur, np.arange(0, 25)); add("hour_of_day", "psi", p, f"peak hour {np.bincount(h_ref).argmax()} -> {np.bincount(h_cur).argmax()}", level(p))
    p = psi_categorical(ref["start_station_key"], cur["start_station_key"])
    add("start_station_mix", "psi", p, f"stations {ref['start_station_key'].nunique()} -> {cur['start_station_key'].nunique()} (keys differ across eras: codes vs names)", "not_comparable" if eras_ref != eras_cur else level(p))
    wr = ref["start_ts"].dt.tz_convert(config.TZ).dt.weekday.values; wc = cur["start_ts"].dt.tz_convert(config.TZ).dt.weekday.values
    p = psi(wr, wc, np.arange(0, 8)); add("weekday", "psi", p, f"weekend share {np.mean(wr>=5):.2f} -> {np.mean(wc>=5):.2f}", level(p))
    add("daily_volume", "level", vol_cur.mean() / max(vol_ref.mean(), 1) - 1, f"mean rides/day {vol_ref.mean():.0f} -> {vol_cur.mean():.0f}", "growth" if vol_cur.mean() > vol_ref.mean() else "decline" if vol_cur.mean() < vol_ref.mean() else "stable")

    rep = pd.DataFrame(rows)
    eng = gold_engine(); t = qualify("ops.drift_report")
    from sqlalchemy import text, inspect
    schema, name = t.split(".") if "." in t else (None, t)
    with eng.begin() as con:
        if inspect(con).has_table(name, schema=schema):
            con.execute(text(f"DELETE FROM {t} WHERE ref_season = :r AND cur_season = :c"), {"r": ref_season, "c": cur_season})
        rep.to_sql(name, con, schema=schema, if_exists="append", index=False)
    bronze_db()["drift_reports"].insert_one({"ref_season": ref_season, "cur_season": cur_season, "rows": rep.astype(object).where(rep.notna(), None).to_dict("records"), "at": now})
    log_run("drift", "warning" if (rep["flag"].isin(["major", "broken", "changed"])).any() else "ok", ref=ref_season, cur=cur_season)
    return rep
