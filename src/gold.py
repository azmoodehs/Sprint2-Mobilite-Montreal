# AI-assisted review modifications: see docs/AI_CONTRIBUTIONS.md.
"""
gold.py — silver → gold marts in PostgreSQL (Neon) or SQLite fallback.

Marts (one row per …):
  gold.daily_rides      date            rides, median/mean duration, member share (NULL when the era has no flag),
                                        weather of the day (mean temp, total precip), weekday flag
  gold.hourly_profile   season × hour   share of rides starting at that hour
  gold.station_day      station × date  departures, arrivals (keyed by code: or name: key)
  gold.weather_daily    date            mean/min/max temp, precipitation, rainy-day flag
  ops.schema_registry   file            era, columns, rows in/out (from the manifest)
  ops.dq_results        run × file      cleaning log + warnings
  ops.pipeline_runs     step            status log

Loading is idempotent: every load deletes the partition (season/month) it is about to write.
"""
from __future__ import annotations

import json

import pandas as pd
from sqlalchemy import text, inspect, Float, BigInteger, Boolean

from . import config
from .silver import read_silver_rides, read_silver_weather, iter_ride_months
from .storage import gold_engine, qualify, bronze_db
from . import storage
from .bronze import log_run


def _delete_insert(df: pd.DataFrame, table: str, key_cols: list[str]) -> int:
    """Delete rows whose key values appear in df, then append df. Works on Postgres and SQLite."""
    eng = gold_engine(); t = qualify(table)
    if df.empty:
        return 0
    schema, name = t.split(".") if "." in t else (None, t)
    with eng.begin() as con:
        if inspect(con).has_table(name, schema=schema):
            keys = df[key_cols].drop_duplicates()
            for _, row in keys.iterrows():
                cond = " AND ".join(f"{c} = :{c}" for c in key_cols)
                con.execute(text(f"DELETE FROM {t} WHERE {cond}"), {c: (row[c].item() if hasattr(row[c], 'item') else row[c]) for c in key_cols})
        df.to_sql(name, con, schema=schema, if_exists="append", index=False, chunksize=500)
    return len(df)


def build_daily_rides(rides: pd.DataFrame, weather: pd.DataFrame) -> pd.DataFrame:
    r = rides.copy(); r["date"] = r["start_ts"].dt.tz_convert(config.TZ).dt.date
    g = r.groupby("date").agg(rides=("ride_id", "count"), mean_duration_min=("duration_sec", lambda s: s.mean() / 60),
                              median_duration_min=("duration_sec", lambda s: s.median() / 60),
                              member_share=("is_member", "mean"), schema_era=("schema_era", "first")).reset_index()
    g["date"] = pd.to_datetime(g["date"]); g["season"] = g["date"].dt.year; g["month"] = g["date"].dt.month
    g["is_weekend"] = g["date"].dt.weekday >= 5
    if not weather.empty:
        w = weather.copy(); w["date"] = w["ts"].dt.tz_convert(config.TZ).dt.normalize().dt.tz_localize(None)
        wd = w.groupby("date").agg(temp_mean_c=("temp_c", "mean"), temp_max_c=("temp_c", "max"), precip_mm=("precip_mm", lambda x: x.sum(min_count=1))).reset_index()
        g = g.merge(wd, on="date", how="left")
    else:
        g["temp_mean_c"] = g["temp_max_c"] = g["precip_mm"] = None
    return g[["date", "season", "month", "is_weekend", "rides", "mean_duration_min", "median_duration_min", "member_share", "temp_mean_c", "temp_max_c", "precip_mm", "schema_era"]]


def build_hourly_profile(rides: pd.DataFrame) -> pd.DataFrame:
    r = rides.copy(); r["hour"] = r["start_ts"].dt.tz_convert(config.TZ).dt.hour; r["season"] = r["season"].astype(int)
    g = r.groupby(["season", "hour"]).size().rename("rides").reset_index()
    g["share"] = g["rides"] / g.groupby("season")["rides"].transform("sum")
    return g


def build_station_day(rides: pd.DataFrame) -> pd.DataFrame:
    r = rides.copy(); r["date"] = pd.to_datetime(r["start_ts"].dt.tz_convert(config.TZ).dt.date)
    dep = r.groupby(["date", "start_station_key"]).size().rename("departures").reset_index().rename(columns={"start_station_key": "station_key"})
    arr = r.dropna(subset=["end_station_key"]).groupby(["date", "end_station_key"]).size().rename("arrivals").reset_index().rename(columns={"end_station_key": "station_key"})
    g = dep.merge(arr, on=["date", "station_key"], how="outer").fillna({"departures": 0, "arrivals": 0})
    g["season"] = g["date"].dt.year; g["month"] = g["date"].dt.month
    return g[["date", "season", "month", "station_key", "departures", "arrivals"]]


def build_weather_daily(weather: pd.DataFrame) -> pd.DataFrame:
    if weather.empty:
        return pd.DataFrame()
    w = weather.copy(); w["date"] = w["ts"].dt.tz_convert(config.TZ).dt.normalize().dt.tz_localize(None)
    g = w.groupby("date").agg(temp_mean_c=("temp_c", "mean"), temp_min_c=("temp_c", "min"), temp_max_c=("temp_c", "max"),
                              precip_mm=("precip_mm", lambda x: x.sum(min_count=1)), snow_cm=("snow_cm", lambda x: x.sum(min_count=1)), wind_max_kmh=("wind_kmh", "max"),
                              hours_observed=("temp_c", "count")).reset_index()
    g["rainy_day"] = g["precip_mm"] >= 1.0; g["season"] = g["date"].dt.year; g["month"] = g["date"].dt.month
    return g


def load_gold(seasons: list[int] | None = None, month: int | None = None) -> dict:
    weather = read_silver_weather()
    if not weather.empty:
        if seasons: weather = weather[weather["ts"].dt.year.isin(seasons)]
        if month: weather = weather[weather["ts"].dt.month == month]
    counts = {"gold.daily_rides":0,"gold.station_day":0}
    hourly = []; found = False
    cols = ["ride_id","season","month","start_ts","duration_sec","is_member","schema_era","start_station_key","end_station_key"]
    for rides in iter_ride_months(seasons,cols):
        hourly.append(build_hourly_profile(rides)[["season","hour","rides"]])
        if month is not None and int(rides["month"].iloc[0]) != month: continue
        found = True
        daily = build_daily_rides(rides,weather)
        counts["gold.daily_rides"] += _delete_insert(daily,"gold.daily_rides",["season","month"])
        sd = build_station_day(rides)
        counts["gold.station_day"] += _delete_insert(sd,"gold.station_day",["season","month"])
    if not found: raise RuntimeError("No rides for requested period")
    hp = pd.concat(hourly).groupby(["season","hour"],as_index=False)["rides"].sum()
    hp["share"] = hp["rides"] / hp.groupby("season")["rides"].transform("sum")
    counts["gold.hourly_profile"] = _delete_insert(hp,"gold.hourly_profile",["season"])
    if not weather.empty:
        wh = weather.copy(); wh["season"] = wh["ts"].dt.year; wh["month"] = wh["ts"].dt.month
        wh["source_month"] = wh["ts"].dt.strftime("%Y-%m")
        counts["gold.weather_hourly"] = _delete_insert(wh, "gold.weather_hourly", ["season", "month"])
    wd = build_weather_daily(weather)
    if not wd.empty:
        counts["gold.weather_daily"] = _delete_insert(wd, "gold.weather_daily", ["season", "month"])
    sync_ops()
    log_run("gold.load", "ok", **counts)
    return counts


def sync_ops():
    """AI-assisted: stable projections of variable-shaped Mongo documents."""
    cols = {
        "file_manifest": ("schema_registry", "file_name path kind sha256 size_bytes columns schema_era registered_at processed rows_in rows_out processed_at".split()),
        "dq_results": ("dq_results", "stage file schema_era rows_in rows_out cleaning_log warnings partitions year month partition seasons cross_file_duplicates_dropped note".split()),
        "pipeline_runs": ("pipeline_runs", "step status at detail".split()),
    }
    eng = gold_engine()
    for collection, (name, columns) in cols.items():
        rows = []
        for d in bronze_db()[collection].find({}):
            row = {k:d.get(k) for k in columns}
            if collection == "pipeline_runs":
                row["detail"] = {k:v for k,v in d.items() if k not in ("_id","step","status","at")}
            rows.append({k:json.dumps(v, default=str) if isinstance(v,(list,dict)) else v for k,v in row.items()})
        if not rows: continue
        df = pd.DataFrame(rows, columns=columns)
        # Preserve SQL types even when a whole optional column is NULL (PostgreSQL).
        numeric = {"schema_registry": ["rows_in", "rows_out"],
                   "dq_results": ["rows_in", "rows_out", "year", "month",
                                  "cross_file_duplicates_dropped"]}.get(name, [])
        types = {}
        for field in numeric:
            df[field] = pd.to_numeric(df[field], errors="raise").astype("float64")
            types[field] = Float()
        if name == "schema_registry":
            df["size_bytes"] = pd.to_numeric(df["size_bytes"], errors="raise").astype("Int64")
            df["processed"] = df["processed"].astype("boolean")
            types.update(size_bytes=BigInteger(), processed=Boolean())
        table = qualify("ops."+name)
        schema, target = table.split(".") if "." in table else (None, table)
        with eng.begin() as con:
            if inspect(con).has_table(target, schema=schema):
                con.execute(text(f"DELETE FROM {table}"))
            df.to_sql(target, con, schema=schema, if_exists="append", index=False, chunksize=500, dtype=types)
