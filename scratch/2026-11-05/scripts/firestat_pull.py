"""Pull Forest Service FIRESTAT fire reports (1986-2019 well covered) for exploration.
Usage: python firestat_pull.py OUT_CSV
"""
import requests, pandas as pd, sys, time, concurrent.futures as cf
URL = "https://apps.fs.usda.gov/arcx/rest/services/EDW/EDW_FireOccurrenceFIRESTAT_YRLY_01/MapServer/0/query"
FIELDS = ("objectid,discover_year,ignition,discovery,initial_response,contained,fire_out,fire_detector,"
          "statistical_cause,total_acres_burned,fire_size_class,poo_latitude,poo_longitude,state_code,"
          "local_timezone,wui_fire,cover_class,nfdrs_fuel_model,protecting_agency_at_origin,"
          "ownership_agency_at_origin,prescribed_fire,fire_intensity_level,slope,elevation")
ids = requests.get(URL, params={"where": "1=1", "returnIdsOnly": "true", "f": "json"}, timeout=300).json()["objectIds"]
ids.sort(); print("records:", len(ids))
def page(chunk):
    for a in range(5):
        try:
            r = requests.post(URL, data={"objectIds": ",".join(map(str, chunk)), "outFields": FIELDS,
                                         "returnGeometry": "false", "f": "json"}, timeout=300)
            return [f["attributes"] for f in r.json()["features"]]
        except Exception as e:
            time.sleep(2 ** a)
    raise RuntimeError(chunk[0])
chunks = [ids[i:i + 1000] for i in range(0, len(ids), 1000)]
rows = []
with cf.ThreadPoolExecutor(4) as ex:
    for res in ex.map(page, chunks): rows.extend(res)
df = pd.DataFrame(rows)
for c in ["ignition", "discovery", "initial_response", "contained", "fire_out"]:
    df[c] = pd.to_datetime(df[c], unit="ms", errors="coerce")
df.to_csv(sys.argv[1], index=False); print(df.shape, df.objectid.nunique())
