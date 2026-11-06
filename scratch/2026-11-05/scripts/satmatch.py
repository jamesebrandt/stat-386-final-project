"""Reusable helpers: match fire incidents to satellite fire pixels (NASA FIRMS).

match(inc_lat, inc_lon, inc_time_utc, firms, radius_km, before_h, after_h) -> DataFrame with
  lead_h  = incident time minus first matched satellite overpass, hours (positive = satellite first)
  frp_first, npix_first = total fire radiative power (MW) and pixel count at that first overpass
A placebo (shift incident times by +/-30 days) estimates coincidental matches.
"""
import numpy as np, pandas as pd
from scipy.spatial import cKDTree

def _xyz(lat, lon):
    la, lo = np.radians(np.asarray(lat, float)), np.radians(np.asarray(lon, float))
    return np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)]

def load_firms(paths, min_conf_modis=30):
    """Read FIRMS annual CSVs; keep presumed vegetation fires (type 0) with nominal+ confidence."""
    f = pd.concat([pd.read_csv(p, low_memory=False) for p in paths], ignore_index=True)
    if "type" in f: f = f[f["type"] == 0]
    conf = f.confidence
    if not pd.api.types.is_numeric_dtype(conf): f = f[conf.isin(["n", "h"])]   # VIIRS: l/n/h
    else: f = f[conf >= min_conf_modis]                                # MODIS: 0-100
    f = f.assign(t=pd.to_datetime(f.acq_date + " " + f.acq_time.astype(str).str.zfill(4), format="%Y-%m-%d %H%M"))
    return f[["latitude", "longitude", "t", "frp", "satellite"]].reset_index(drop=True)

def match(inc_lat, inc_lon, inc_time, firms, radius_km=2.0, before_h=48, after_h=72):
    tree = cKDTree(_xyz(firms.latitude, firms.longitude))
    ft = firms.t.values.astype("datetime64[s]").astype(np.int64); frp = firms.frp.values
    nbrs = tree.query_ball_point(_xyz(inc_lat, inc_lon), r=radius_km / 6371.0)
    d = pd.to_datetime(inc_time).values.astype("datetime64[s]").astype(np.int64)
    n = len(d); first = np.full(n, np.nan); frp1 = np.full(n, np.nan); npx = np.zeros(n, int)
    for i, idx in enumerate(nbrs):
        if not idx: continue
        idx = np.asarray(idx); tt = ft[idx]
        ok = (tt >= d[i] - before_h * 3600) & (tt <= d[i] + after_h * 3600)
        if not ok.any(): continue
        tt, ii = tt[ok], idx[ok]; t0 = tt.min(); m = tt == t0
        first[i] = t0; frp1[i] = frp[ii[m]].sum(); npx[i] = m.sum()
    return pd.DataFrame({"lead_h": (d - first) / 3600.0, "frp_first": frp1, "npix_first": npx})

def placebo_rate(inc_lat, inc_lon, inc_time, firms, seed=0, **kw):
    rng = np.random.default_rng(seed)
    shifted = pd.to_datetime(inc_time) + pd.to_timedelta(rng.choice([-30, 30], len(inc_time)), unit="D")
    return match(inc_lat, inc_lon, shifted, firms, **kw).lead_h.notna()

def summarize(lead_h, placebo_matched, label):
    m = lead_h.dropna()
    return {"group": label, "n_incidents": len(lead_h), "n_matched": len(m), "match_rate": round(len(m) / max(len(lead_h), 1), 3),
            "placebo_rate": round(float(placebo_matched.mean()), 3), "sat_first": round(float((m > 0).mean()), 3) if len(m) else np.nan,
            "sat_first_gt1h": round(float((m > 1).mean()), 3) if len(m) else np.nan, "sat_first_gt6h": round(float((m > 6).mean()), 3) if len(m) else np.nan,
            "median_lead_h": round(float(m.median()), 2) if len(m) else np.nan}
