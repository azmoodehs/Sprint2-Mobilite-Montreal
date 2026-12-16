"""AI-generated tiny synthetic regression fixture. NOT instructor data or real BIXI.
Writes only to a new directory specified by MOBILITE_DATA_DIR; refuses overwrite.
"""
import os, json
from pathlib import Path
import pandas as pd

def make():
    root = Path(os.environ["MOBILITE_DATA_DIR"])
    if root.exists() and any(root.iterdir()):
        raise RuntimeError("Choose a new empty demo directory")
    b = root / "bronze/bixi"; w = root / "bronze/weather"
    b.mkdir(parents=True); w.mkdir(parents=True)
    for y in (2019, 2021, 2023, 2024):
        ride_rows = []
        for m in (6, 7, 11):
            for i in range(8):
                ts = pd.Timestamp(y,m,3+i,8+i%3)
                end = ts + pd.Timedelta(minutes=10+i+(3 if y==2024 else 0))
                if y < 2022:
                    start, stop = ("start_station_code","end_station_code") if y==2019 else ("emplacement_pk_start","emplacement_pk_end")
                    row = {"start_date":str(ts), "end_date":str(end), start:101, stop:102, "duration_sec":(end-ts).total_seconds(), "is_member":i%2}
                else:
                    row = {"STARTSTATIONNAME":"Métro A" if i%2 else "METRO A","ENDSTATIONNAME":"Station B" if i!=7 else None,
                           "STARTSTATIONARRONDISSEMENT":"X","ENDSTATIONARRONDISSEMENT":"X",
                           "STARTSTATIONLATITUDE":45.5 if i!=2 else -73.6,"STARTSTATIONLONGITUDE":-73.6 if i!=2 else 45.5,
                           "ENDSTATIONLATITUDE":45.51 if i!=3 else 0,"ENDSTATIONLONGITUDE":-73.61 if i!=3 else 0,
                           "STARTTIMEMS":int(ts.tz_localize("America/Toronto").timestamp()*1000),
                           "ENDTIMEMS":int(end.tz_localize("America/Toronto").timestamp()*1000)}
                ride_rows.append(row)
            start = pd.Timestamp(y,m,1,tz="America/Toronto")
            times = pd.date_range(start,start+pd.offsets.MonthBegin(1),freq="h",inclusive="left").tz_convert("UTC")
            times=times.delete([0,7,-1]); times=times.append(times[:2])
            h={"time":times.strftime("%Y-%m-%dT%H:%M").tolist()}
            h.update({k:[v]*len(times) for k,v in {"temperature_2m":15,"precipitation":0,"rain":0,"snowfall":0,"wind_speed_10m":10,"relative_humidity_2m":55}.items()})
            (w/f"open-meteo_{y}-{m:02}.json").write_text(json.dumps({"timezone":"GMT","hourly":h}))
        # duplicate within source and across different files
        pd.DataFrame(ride_rows+[ride_rows[0]]).to_csv(b/f"synthetic_rides_{y}.csv",index=False)
        pd.DataFrame([ride_rows[0]]).to_csv(b/f"synthetic_overlap_{y}.csv",index=False)
        if y<2022:
            pd.DataFrame({("Code" if y==2019 else "pk"):[101,102],"name":["A","B"],"latitude":[45.5,45.51],"longitude":[-73.6,-73.61]}).to_csv(b/f"Stations_{y}.csv",index=False)
if __name__=="__main__": make()
