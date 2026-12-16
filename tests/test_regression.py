"""AI-generated regression tests, separate from the instructor's seven tests."""
import os, sys, subprocess, sqlite3
from pathlib import Path
import pandas as pd
import pytest
from src.drift import psi

ROOT = Path(__file__).resolve().parents[1]

def test_psi_constant_shift():
    assert psi([1]*10,[2]*10)>0.25

def test_demo_end_to_end(tmp_path):
    env = dict(os.environ, MOBILITE_DATA_DIR=str(tmp_path), MONGODB_URI="", DATABASE_URL="", GCS_BUCKET="")
    def run(*args, expected=0):
        r=subprocess.run([sys.executable,*args],cwd=ROOT,env=env,capture_output=True,text=True)
        assert r.returncode==expected, r.stdout+r.stderr
        return r.stdout
    run("tools/make_demo_fixture.py")
    run("-m","src.run_pipeline","--sample","--drift","2021","2023")
    run("-m","src.run_pipeline","--drift","2023","2024")
    with sqlite3.connect(tmp_path/"gold.db") as c:
        def counts():
            return [c.execute("SELECT count(*) FROM "+t).fetchone()[0] for t in ("gold_daily_rides","gold_station_day","gold_weather_daily","gold_weather_hourly","gold_hourly_profile")]
        before=counts()
        assert c.execute("SELECT count(*) FROM gold_daily_rides WHERE season>=2022 AND member_share IS NOT NULL").fetchone()[0]==0
        for i in range(2):
            run("-m","src.run_pipeline","--season","2024","--month","6")
            assert before==counts()
        assert c.execute("SELECT count(*) FROM ops_drift_report").fetchone()[0]==18
    w=pd.read_parquet(tmp_path/"silver/weather/weather_2024-11.parquet")
    assert len(w)==721 and w.ts.is_unique and w.temp_c.isna().sum()==3
    fake=tmp_path/"bronze/bixi/unknown_2024.csv"
    fake.write_text("unknown,header\n1,2\n")
    for i in range(2):
        assert "PIPELINE STOPPED" in run("-m","src.run_pipeline","--season","2024","--month","6",expected=1)
    fake.unlink()
    bad=tmp_path/"bronze/bixi/synthetic_rides_2021.csv"
    x=pd.read_csv(bad); x["is_member"]=5; x.to_csv(bad,index=False)
    assert "PIPELINE STOPPED" in run("-m","src.run_pipeline","--season","2021","--month","6",expected=1)


def test_discover_uses_filename_not_upload_directory(monkeypatch):
    """Classmate's year parsing fix: archive name is the season, not upload date."""
    from src import download_bixi
    class Fake:
        text = ('https://cdn.bixi.com/wp-content/uploads/2023/06/Historique-BIXI-2021.zip '
                'https://cdn.bixi.com/wp-content/uploads/2024/01/DonneesOuvertes2023_12.zip '
                'https://cdn.bixi.com/wp-content/uploads/2025/01/DonneesOuvertes2024_0102.zip')
        def raise_for_status(self): pass
    monkeypatch.setattr(download_bixi.requests,"get",lambda *args,**kwargs:Fake())
    got=download_bixi.discover()
    assert set(got)=={2021,2023,2024}
    assert "Historique-BIXI-2021" in got[2021]
