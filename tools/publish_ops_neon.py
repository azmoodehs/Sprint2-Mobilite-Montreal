"""AI-assisted idempotent publish of local operational evidence to dedicated Neon.
No destructive operations. Only actual SQL/JSONL results are copied.
"""
import json,os,sqlite3
from pathlib import Path
from urllib.parse import urlparse
import requests
URI=os.environ["DATABASE_URL"]; HOST=urlparse(URI).hostname
assert HOST.endswith(".neon.tech")
s=requests.Session();s.headers["Neon-Connection-String"]=URI
ENDPOINT="https://"+HOST.replace("-pooler","")+"/sql"
def send(q,params):
    r=s.post(ENDPOINT,json={"query":q,"params":params},timeout=90)
    if not r.ok: raise RuntimeError(f"Neon HTTP {r.status_code}: {r.text[:200]}")
    return r.json()
for name in ["schema_registry","dq_results","pipeline_runs","drift_report"]:
    total=0
    for db in [Path("data/real/gold.db"),Path("data/real_2024/gold.db")]:
        if not db.exists(): continue
        with sqlite3.connect(db) as c:
            c.row_factory=sqlite3.Row
            if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",("ops_"+name,)).fetchone(): continue
            rows=[dict(r) for r in c.execute("SELECT * FROM ops_"+name)]
        if not rows: continue
        if name=="schema_registry":
            for row in rows:
                if row.get("processed") is not None: row["processed"]=bool(row["processed"])
        # Compare typed rows, preventing exact duplicate inserts on rerun.
        sql=f"INSERT INTO ops.{name} SELECT DISTINCT x.* FROM json_populate_recordset(NULL::ops.{name},$1::json) x WHERE NOT EXISTS (SELECT 1 FROM ops.{name} t WHERE to_jsonb(t)=to_jsonb(x))"
        for i in range(0,len(rows),1000):
            send(sql,[json.dumps(rows[i:i+1000],ensure_ascii=False)])
        total+=len(rows)
    if total:
        print(name,"source rows",total,"Neon total",send(f"SELECT count(*) n FROM ops.{name}",[])["rows"],flush=True)
