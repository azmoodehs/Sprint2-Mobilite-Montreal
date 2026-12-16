"""Publish local *real* Gold marts to Neon over authenticated HTTPS.
AI-assisted. Only use a dedicated Sprint 2 database. The SQL schema must exist.
Upserts on the primary key; no deletions. Stale rows need manual reconciliation.
Run: python tools/publish_neon_http.py path/to/gold.db --season 2021
DATABASE_URL is read from environment (never logged).
"""
import argparse, json, os, sqlite3
from pathlib import Path
import pandas as pd
from urllib.parse import urlparse
import requests
TABLES = {
    "daily_rides": ("date",),
    "hourly_profile": ("season","hour"),
    "station_day": ("date","station_key"),
    "weather_daily": ("date",),
    "weather_hourly": ("ts",),
}
def send(session, endpoint, sql, params):
    r=session.post(endpoint,json={"query":sql,"params":params},timeout=90)
    if not r.ok:
        # do not leak request headers or URL credentials
        raise RuntimeError(f"Neon HTTP returned {r.status_code}: {r.text[:300]}")
    return r.json()
def main():
    p=argparse.ArgumentParser(); p.add_argument("sqlite"); p.add_argument("--season",type=int,required=True); p.add_argument("--batch",type=int,default=5000); p.add_argument("--only",choices=list(TABLES),nargs="+"); a=p.parse_args()
    url=os.environ["DATABASE_URL"]
    host=urlparse(url).hostname
    if not host or not host.endswith(".neon.tech"): raise ValueError("Only Neon hosts supported")
    endpoint="https://" + host.replace("-pooler","") + "/sql"
    s=requests.Session(); s.headers["Neon-Connection-String"]=url
    with sqlite3.connect(a.sqlite) as c:
        c.row_factory=sqlite3.Row
        for name,keys in TABLES.items():
            if a.only and name not in a.only: continue
            if name=="weather_hourly":
                files=sorted((Path(a.sqlite).parent/"silver/weather").glob(f"weather_{a.season}-*.parquet"))
                if not files: raise RuntimeError("No timezone-preserving weather parquet available")
                df=pd.concat([pd.read_parquet(f) for f in files],ignore_index=True).drop_duplicates("ts")
                df["season"]=df.ts.dt.year; df["month"]=df.ts.dt.month
                df["source_month"]=df.ts.dt.strftime("%Y-%m")
                df["ts"]=df.ts.map(lambda t:t.isoformat())
                cols=list(df.columns)
                all_rows=df.astype(object).where(df.notna(),None).to_dict("records")
                batches=(all_rows[i:i+a.batch] for i in range(0,len(all_rows),a.batch))
            else:
                rows=c.execute(f"SELECT * FROM gold_{name} WHERE season=?", (a.season,))
                cols=[d[0] for d in rows.description]
                batches=iter(lambda:rows.fetchmany(a.batch),[])

            quoted=", ".join('"'+x+'"' for x in cols)
            updates=", ".join(f'"{x}"=EXCLUDED."{x}"' for x in cols if x not in keys)
            sql=f"INSERT INTO gold.{name} ({quoted}) SELECT {quoted} FROM json_populate_recordset(NULL::gold.{name},$1::json) ON CONFLICT ({','.join(keys)}) DO UPDATE SET {updates}"
            n=0
            for batch in batches:
                records = [dict(row) for row in batch]
                for row in records:
                    for field in ("season","month","hour","rides","departures","arrivals","hours_observed"):
                        if field in row and row[field] is not None: row[field]=int(row[field])
                    for field in ("is_weekend","rainy_day"):
                        if field in row and row[field] is not None: row[field]=bool(row[field])
                send(s,endpoint,sql,[json.dumps(records,ensure_ascii=False)])
                n+=len(batch)
                if n % (a.batch*10)==0: print(name,n,flush=True)
            result=send(s,endpoint,f"SELECT count(*) AS n FROM gold.{name} WHERE season=$1",[a.season])
            actual=int(result["rows"][0]["n"])
            print(name,"local:",n,"Neon:",actual,flush=True)
            if actual!=n: raise RuntimeError("Neon count differs from local count; investigate stale rows")
if __name__=="__main__": main()
