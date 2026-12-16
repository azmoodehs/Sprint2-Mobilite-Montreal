"""AI-assisted export of observed local runs. Never fills in missing runs."""
from pathlib import Path
import sqlite3,json
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import io,base64
ROOT=Path(__file__).resolve().parents[1]; E=ROOT/"docs/real_evidence"; E.mkdir(exist_ok=True,parents=True)
roots=[ROOT/"data/real", ROOT/"data/real_2024"]
def table(t):
    frames=[]
    for root in roots:
        db=root/"gold.db"
        if db.exists():
            with sqlite3.connect(db) as c:
                if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(t,)).fetchone():
                    frames.append(pd.read_sql_query("SELECT * FROM "+t,c))
    return pd.concat(frames,ignore_index=True) if frames else pd.DataFrame()
logs=[]
for root in roots:
    f=root/"bronze/_mongo_fallback/dq_results.jsonl"
    if f.exists():
        logs.extend(json.loads(l) for l in f.read_text().splitlines() if l)
dq=pd.DataFrame([{"file":d["file"],"era":d.get("schema_era"),**d.get("cleaning_log",{})} for d in logs if d.get("stage")=="silver"])
daily=table("gold_daily_rides"); hour=table("gold_hourly_profile"); drift=table("ops_drift_report")
for name,df in [("ride_quality",dq),("daily_rides",daily),("hourly_profile",hour),("drift_report",drift)]:
    df.to_csv(E/(name+".csv"),index=False)
summary=daily.groupby("season").agg(rides=("rides","sum"),days=("date","size"),membership_days=("member_share","count")).reset_index() if not daily.empty else pd.DataFrame()
summary.to_csv(E/"season_summary.csv",index=False)
cells=[]
def md(s): cells.append({"cell_type":"markdown","metadata":{},"source":s})
def code(src,df,n):
    cells.append({"cell_type":"code","execution_count":n,"metadata":{},"source":src,"outputs":[{"output_type":"display_data","metadata":{},"data":{"text/plain":df.to_string(index=False),"text/html":df.to_html(index=False)}}]})
md("# Real BIXI execution — verified evidence snapshot\nAI-assisted notebook based on actual downloaded archives and local results. Only completed data observable at export time are shown. No official sample, Atlas or GCP evidence is claimed. CSV files referenced below are included in docs/real_evidence.")
code("from pathlib import Path\nimport pandas as pd\nimport matplotlib.pyplot as plt\nE=Path('docs/real_evidence') if Path('docs').exists() else Path('../docs/real_evidence')\npd.read_csv(E/'ride_quality.csv').fillna('')",dq.fillna(""),1)
code("pd.read_csv(E/'season_summary.csv')",summary,2)
if not daily.empty:
    fig,ax=plt.subplots(figsize=(10,4))
    for y,g in daily.groupby("season"):
        ax.plot(pd.to_datetime(g.date),g.rides,label=str(y))
    ax.set_ylabel("Cleaned rides/day");ax.set_title("Actual BIXI daily rides, completed partitions");ax.legend();fig.autofmt_xdate();fig.tight_layout()
    b=io.BytesIO();fig.savefig(b,format="png");plt.close(fig)
    cells.append({"cell_type":"code","execution_count":3,"metadata":{},"source":"daily=pd.read_csv(E/'daily_rides.csv')\nfor y,g in daily.groupby('season'): plt.plot(pd.to_datetime(g.date),g.rides,label=str(y))\nplt.legend(); plt.ylabel('Cleaned rides/day'); plt.show()","outputs":[{"output_type":"display_data","metadata":{},"data":{"image/png":base64.b64encode(b.getvalue()).decode()}}]})
if not drift.empty: code("pd.read_csv(E/'drift_report.csv')",drift,4)
else: md("## Drift\nNo completed real pair found at export time. Synthetic drift from the separately labeled demo is not proof of real results.")
md("## Deployment\nRefer to docs/REAL_EXECUTION.md and Neon verification logs for confirmed remote data. MongoDB Atlas and both GCP deployments remain pending until account access is supplied.")
notebook={"cells":cells,"metadata":{"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"},"review_execution":"Outputs produced from real local SQL and JSONL; not a Jupyter kernel run"},"nbformat":4,"nbformat_minor":4}
(ROOT/"notebooks/real_execution_evidence.ipynb").write_text(json.dumps(notebook,ensure_ascii=False,indent=1))
print(summary.to_string(index=False))
