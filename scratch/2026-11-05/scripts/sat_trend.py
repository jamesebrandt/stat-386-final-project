"""Satellite-first trend across years, raw (all satellites) vs fixed instrument.
Usage: python sat_trend.py WFIGS_CSV FIRESTAT_CSV FIRMS_DIR OUT_CSV
Incidents = final size >= 10 acres (satellites rarely see smaller fires).
"""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from satmatch import load_firms, match, placebo_rate, summarize
wf_path, fs_path, fdir, out = sys.argv[1:5]
FED = ["USFS", "BLM", "NPS", "USFWS", "BIA"]
fp = lambda sat, y: os.path.join(fdir, f"{sat}_{y}_United_States.csv")
rows = []

# ---- WFIGS 2015-2025 (UTC times)
w = pd.read_csv(wf_path, parse_dates=["FireDiscoveryDateTime"], low_memory=False)
w["year"] = w.FireDiscoveryDateTime.dt.year
w = w[w.InitialLatitude.between(18, 72) & w.InitialLongitude.between(-180, -60) & (w.IncidentSize >= 10)].drop_duplicates("UniqueFireIdentifier")
for y in range(2015, 2026):
    wy = w[w.year == y]
    configs = {"VIIRS S-NPP only": [fp("viirs-snpp", y)],
               "All VIIRS available": [fp("viirs-snpp", y)] + ([fp("viirs-jpss1", y)] if y >= 2018 else [])}
    if y <= 2019: configs["MODIS only"] = [fp("modis", y)]
    for cname, paths in configs.items():
        F = load_firms(paths); r = 3.0 if cname == "MODIS only" else 2.0
        for sub, s in [("All WFIGS", wy), ("Federal lands", wy[wy.POOLandownerCategory.isin(FED)])]:
            lead = match(s.InitialLatitude, s.InitialLongitude, s.FireDiscoveryDateTime, F, radius_km=r).lead_h
            pl = placebo_rate(s.InitialLatitude, s.InitialLongitude, s.FireDiscoveryDateTime, F, radius_km=r)
            rows.append({"source": "WFIGS", "year": y, "satellites": cname, **summarize(lead, pl, sub)})
        print("WFIGS", y, cname, flush=True)

# ---- FIRESTAT (Forest Service) 2003-2019 with MODIS; local time -> UTC
fs = pd.read_csv(fs_path, low_memory=False)
fs["discovery"] = pd.to_datetime(fs.discovery, errors="coerce")
fs["year"] = pd.to_numeric(fs.discover_year, errors="coerce")
fs = fs[(fs.total_acres_burned >= 10) & (fs.prescribed_fire != "Y") & fs.discovery.notna() & fs.poo_latitude.between(18, 72) & fs.local_timezone.notna()].copy()
utc = pd.Series(pd.NaT, index=fs.index, dtype="datetime64[ns, UTC]")
for tz, g in fs.groupby("local_timezone"):
    try: utc.loc[g.index] = g.discovery.dt.tz_localize(tz, ambiguous="NaT", nonexistent="shift_forward").dt.tz_convert("UTC")
    except Exception as ex: print("tz fail", tz, ex)
fs["disc_utc"] = utc.dt.tz_localize(None); fs = fs[fs.disc_utc.notna()]
fs["code"] = fs.fire_detector.astype(str).str.split("-").str[0].str.strip()
pub = {"0","10","11","19","20","21","29","40","41","42","43","49"}; look = {"1","2","22","23"}; air = {"7","8","70","71","72","73","74","79"}
fs["detector_group"] = np.select([fs.code.isin(pub), fs.code.isin(look), fs.code.isin(air)], ["Public", "Lookout", "Aircraft"], "Staff/other")
for y in range(2003, 2020):
    s = fs[fs.year == y]
    if len(s) == 0: continue
    F = load_firms([fp("modis", y)])
    lead = match(s.poo_latitude, s.poo_longitude, s.disc_utc, F, radius_km=3.0).lead_h
    pl = placebo_rate(s.poo_latitude, s.poo_longitude, s.disc_utc, F, radius_km=3.0)
    rows.append({"source": "FIRESTAT (USFS)", "year": y, "satellites": "MODIS only", **summarize(lead, pl, "Forest Service")})
    for gname in ["Public", "Lookout", "Aircraft"]:
        k = (s.detector_group == gname).values
        rows.append({"source": "FIRESTAT (USFS)", "year": y, "satellites": "MODIS only", **summarize(lead[k].reset_index(drop=True), pl[k], f"USFS found by {gname}")})
    print("FIRESTAT", y, flush=True)
pd.DataFrame(rows).to_csv(out, index=False); print("saved", out)
