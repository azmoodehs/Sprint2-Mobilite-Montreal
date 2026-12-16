"""AI-generated local demonstration notebook; not official data."""
from pathlib import Path
import nbformat as nb
from nbclient import NotebookClient
root=Path(__file__).resolve().parents[1]
n=nb.v4.new_notebook()
def md(s): n.cells.append(nb.v4.new_markdown_cell(s))
def code(s): n.cells.append(nb.v4.new_code_cell(s))
md("# Mobilité Montréal — pipeline walkthrough\n**AI-assisted draft: synthetic data, local JSONL/SQLite only.** Not instructor sample, real BIXI, Atlas, Neon or GCP evidence. Student: add name and review; supplement with actual required evidence.")
code('''import os, tempfile, subprocess, sys, json, sqlite3
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
(ROOT/"data").mkdir(exist_ok=True)
DEMO = Path(tempfile.mkdtemp(prefix="notebook_demo_", dir=ROOT/"data"))
env = dict(os.environ, MOBILITE_DATA_DIR=str(DEMO), MONGODB_URI="", DATABASE_URL="", GCS_BUCKET="")
def call(*args, expected=0, show=True):
    r = subprocess.run([sys.executable,*args], cwd=ROOT, env=env, capture_output=True,text=True)
    assert r.returncode == expected, r.stdout+r.stderr
    if show: print(r.stdout, "exit =",r.returncode)
    return r
call("tools/make_demo_fixture.py")
def docs(name):
    return [json.loads(line) for line in (DEMO/"bronze/_mongo_fallback"/(name+".jsonl")).read_text().splitlines()]''')
md("## 1 · Sources and bronze\nTiny synthetic files across three eras; JSONL represents Mongo locally.")
code('''call("-m","src.run_pipeline","--sample","--drift","2021","2023")
manifest=pd.DataFrame(docs("file_manifest"))
display(manifest[["file_name","size_bytes","sha256","schema_era","processed"]])
weather=docs("weather_raw")[0]
print({k:v for k,v in weather.items() if k!="payload"})
print({k:v[:3] for k,v in weather["payload"]["hourly"].items()})
before=len(manifest)
call("-m","src.run_pipeline","--sample",show=False)
print("Manifest before / after:",before,len(docs("file_manifest")))
assert before==len(docs("file_manifest"))''')
md("## 2 · Schema registry and adapters\n2019 code keys and station lookup; 2021 emplacement keys; 2022+ normalized name keys, inline coordinates and UTC epoch-ms. Membership unavailable after 2021.")
code('''fake=DEMO/"bronze/bixi/unknown_2024.csv"
fake.write_text("unknown,header\\n1,2\\n")
for _ in range(2): call("-m","src.run_pipeline","--season","2024","--month","6",expected=1)
fake.unlink()''')
md("## 3 · Silver cleaning and gates\nSynthetic counts do not represent instructor planted defects. Deliberately invalid membership demonstrates the hard gate.")
code('''display(pd.DataFrame([{"file":d.get("file"),**d["cleaning_log"]} for d in docs("dq_results") if d.get("stage")=="silver"]).fillna(""))
print("Parquet partitions:",len(list((DEMO/"silver/rides").rglob("*.parquet"))))
nov=pd.read_parquet(DEMO/"silver/weather/weather_2024-11.parquet")
print("November hours:",len(nov),"distinct:",nov.ts.nunique(),"missing temp:",nov.temp_c.isna().sum())
bad=DEMO/"bronze/bixi/synthetic_rides_2021.csv"
original=bad.read_bytes()
try:
    x=pd.read_csv(bad); x["is_member"]=5; x.to_csv(bad,index=False)
    call("-m","src.run_pipeline","--season","2021","--month","6",expected=1)
finally: bad.write_bytes(original)
call("-m","src.run_pipeline","--season","2021","--month","6",show=False)''')
md("## 4 · Gold and idempotency\nLocal fallback; monthly loads twice. Annual hourly profile is rebuilt from staged season.")
code('''def query(sql):
    with sqlite3.connect(DEMO/"gold.db") as c: return pd.read_sql_query(sql,c)
tables=["gold_daily_rides","gold_hourly_profile","gold_station_day","gold_weather_daily","gold_weather_hourly"]
def snapshot(): return {t:int(query("SELECT count(*) AS n FROM "+t).iloc[0,0]) for t in tables}
counts=[snapshot()]
for i in range(2):
    call("-m","src.run_pipeline","--season","2024","--month","6",show=False)
    counts.append(snapshot())
display(pd.DataFrame(counts,index=["before","run 1","run 2"]))
assert counts[0]==counts[1]==counts[2]
display(query("SELECT season,count(*) AS days,count(member_share) AS member_nonnull FROM gold_daily_rides GROUP BY season"))''')
code('''daily=query("SELECT * FROM gold_daily_rides WHERE season=2024 ORDER BY date")
hourly=query("SELECT * FROM gold_hourly_profile ORDER BY season,hour")
station=query("SELECT * FROM gold_station_day WHERE season=2024 AND station_key='name:metro a' ORDER BY date")
fig,axes=plt.subplots(3,1,figsize=(9,9))
axes[0].plot(pd.to_datetime(daily.date),daily.rides); a=axes[0].twinx(); a.plot(pd.to_datetime(daily.date),daily.temp_mean_c,color="orange"); axes[0].set_title("Synthetic daily rides and temperature")
for year,g in hourly.groupby("season"): axes[1].plot(g.hour,g.share,marker="o",label=str(year))
axes[1].legend(); axes[1].set_title("Synthetic hourly profile")
axes[2].plot(pd.to_datetime(station.date),station.departures); axes[2].set_title("Synthetic station departures")
fig.tight_layout(); plt.show()''')
md("## 5 · Drift report\nCode/name station keys are incomparable across eras. Missing membership is KPI discontinuity. Synthetic behavior is not actual BIXI behavior.")
code('''call("-m","src.run_pipeline","--drift","2023","2024")
for pair in [(2021,2023),(2023,2024)]:
    display(query(f"SELECT metric,kind,value,flag,detail FROM ops_drift_report WHERE ref_season={pair[0]} AND cur_season={pair[1]}"))
for year in (2023,2024):
    parts=list((DEMO/"silver/rides"/f"season={year}").rglob("*.parquet"))
    r=pd.concat([pd.read_parquet(p) for p in parts]).drop_duplicates("ride_id")
    plt.hist(r.duration_sec/60,alpha=.5,label=str(year))
plt.xlabel("Minutes"); plt.title("Synthetic duration distributions"); plt.legend(); plt.show()''')
md("## 6 · Orchestration and deployment\nLocal run log only. Real Atlas/Neon and both GCP paths remain pending. See docs/DEPLOYMENT_STEPS.md.")
code('''display(pd.DataFrame(docs("pipeline_runs")).tail(12)[["step","status","at"]])''')
md("## 7 · Architecture and decisions\nInstructor diagram is retained. See docs/DESIGN_DECISIONS.md. Review against actual deployment.")
md("## 8 · Limitations and data to collect\nSee docs/LIMITATIONS.md. Request native ride IDs, station IDs and bike type.")
n.metadata.kernelspec={"name":"python3","display_name":"Python 3","language":"python"}
path=root/"notebooks/pipeline_walkthrough.ipynb"
nb.write(n,path)
# On the normal student machine, use the standard Jupyter kernel. The review
# sandbox blocks kernel sockets, so --in-process executes each Python cell
# directly and captures real stdout, DataFrame display and Matplotlib PNGs.
import sys
if "--in-process" not in sys.argv:
    NotebookClient(n,timeout=120,kernel_name="python3",resources={"metadata":{"path":str(root)}}).execute()
else:
    import io, contextlib, base64, os
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    os.chdir(root)
    namespace = {}
    count=0
    for cell in n.cells:
        if cell.cell_type != "code": continue
        count+=1
        outputs=[]
        def display(value):
            data={"text/plain":str(value)}
            if hasattr(value,"to_html"): data["text/html"]=value.to_html()
            outputs.append(nb.v4.new_output("display_data",data=data,metadata={}))
        def show():
            for f in list(plt.get_fignums()):
                buf=io.BytesIO(); plt.figure(f).savefig(buf,format="png",bbox_inches="tight")
                outputs.append(nb.v4.new_output("display_data",data={"image/png":base64.b64encode(buf.getvalue()).decode()},metadata={}))
            plt.close("all")
        namespace["display"]=display
        plt.show=show
        buf=io.StringIO()
        with contextlib.redirect_stdout(buf):
            exec(compile(cell.source,f"notebook cell {count}","exec"),namespace)
        if buf.getvalue(): outputs.insert(0,nb.v4.new_output("stream",name="stdout",text=buf.getvalue()))
        cell.execution_count=count
        cell.outputs=outputs
    n.metadata["review_execution"]="Direct in-process Python cell execution; Jupyter kernel sockets blocked in review sandbox."
nb.write(n,path)
print("Executed notebook successfully; mode:", "in-process" if "--in-process" in sys.argv else "Jupyter kernel")
