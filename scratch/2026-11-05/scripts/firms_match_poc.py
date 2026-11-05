"""Proof of concept: match WFIGS wildfire incidents to NASA FIRMS VIIRS detections.

Usage: python firms_match_poc.py WFIGS_CSV YEAR FIRMS_CSV [FIRMS_CSV ...]

For each incident, find VIIRS fire pixels within RADIUS_KM of the reported origin
and within [discovery - BEFORE_H, discovery + AFTER_H]. Lead time = discovery time
minus first matched satellite overpass (positive = satellite saw heat first).
A placebo run shifts every incident by +/- 30 days to estimate how often we
match unrelated heat by coincidence. Exploration only; not a final method.
"""
import sys, numpy as np, pandas as pd
from scipy.spatial import cKDTree
pd.set_option("display.width", 200)
RADIUS_KM, BEFORE_H, AFTER_H = 2.0, 48, 72
wf_path, year, firms_paths = sys.argv[1], int(sys.argv[2]), sys.argv[3:]

def xyz(lat, lon):
    la, lo = np.radians(lat), np.radians(lon)
    return np.c_[np.cos(la)*np.cos(lo), np.cos(la)*np.sin(lo), np.sin(la)]

# --- incidents
w = pd.read_csv(wf_path, parse_dates=["FireDiscoveryDateTime"])
w = w[(w.FireDiscoveryDateTime.dt.year == year) & w.InitialLatitude.notna()].copy()
w = w[w.InitialLatitude.between(18, 72) & w.InitialLongitude.between(-180, -60)]
w = w.drop_duplicates("UniqueFireIdentifier").reset_index(drop=True)
west = w.POOState.isin(["US-CA","US-OR","US-WA","US-ID","US-NV","US-AZ","US-UT","US-MT"])
print(f"incidents {year}: {len(w)}")
print("Timezone check - discovery hour (as stored) for western states, share by hour:")
print((w[west].FireDiscoveryDateTime.dt.hour.value_counts(normalize=True).sort_index()*100).round(1).to_dict())

# --- FIRMS
f = pd.concat([pd.read_csv(p) for p in firms_paths], ignore_index=True)
n0 = len(f)
f = f[(f.type == 0) & (f.confidence != "l")].copy()   # presumed vegetation fire, nominal/high confidence
f["t"] = pd.to_datetime(f.acq_date + " " + f.acq_time.astype(str).str.zfill(4), format="%Y-%m-%d %H%M")
print(f"FIRMS pixels: {n0} raw -> {len(f)} after type==0 & confidence!=low")
tree = cKDTree(xyz(f.latitude.values, f.longitude.values))
ft = f.t.values.astype("datetime64[s]").astype(np.int64)
frp = f.frp.values

def match(disc_times):
    pts = xyz(w.InitialLatitude.values, w.InitialLongitude.values)
    nbrs = tree.query_ball_point(pts, r=RADIUS_KM/6371.0)
    d = disc_times.values.astype("datetime64[s]").astype(np.int64)
    first, frp_first, npix_first = [], [], []
    for i, idx in enumerate(nbrs):
        if not idx:
            first.append(np.nan); frp_first.append(np.nan); npix_first.append(0); continue
        idx = np.asarray(idx); tt = ft[idx]
        ok = (tt >= d[i]-BEFORE_H*3600) & (tt <= d[i]+AFTER_H*3600)
        if not ok.any():
            first.append(np.nan); frp_first.append(np.nan); npix_first.append(0); continue
        tt, ii = tt[ok], idx[ok]; t0 = tt.min(); m = tt == t0
        first.append(t0); frp_first.append(frp[ii[m]].sum()); npix_first.append(int(m.sum()))
    first = np.array(first, dtype=float)
    lead_h = (d - first)/3600.0
    return lead_h, np.array(frp_first), np.array(npix_first)

w["lead_h"], w["frp_first"], w["npix_first"] = match(w.FireDiscoveryDateTime)
w["matched"] = w.lead_h.notna()
w["sat_first"] = w.lead_h > 0
w["size_class"] = pd.cut(w.IncidentSize, [-.1, 1, 10, 100, 1000, np.inf], labels=["<=1 ac","1-10","10-100","100-1k",">1k"])

# placebo: shift times by +/-30 days
rng = np.random.default_rng(0)
shift = pd.to_timedelta(rng.choice([-30, 30], len(w)), unit="D")
pl, _, _ = match(w.FireDiscoveryDateTime + shift)
w["placebo_matched"] = ~np.isnan(pl)

print("\n== Match rate by final size class (real vs placebo = coincidence rate)")
g = w.groupby("size_class", observed=False)
print(pd.DataFrame({"n": g.size(), "matched": g.matched.mean().round(3), "placebo": g.placebo_matched.mean().round(3),
                    "sat_first|matched": g.apply(lambda x: x.sat_first[x.matched].mean()).round(3)}))
print("overall matched", round(w.matched.mean(),3), "placebo", round(w.placebo_matched.mean(),3))

m = w[w.matched & (w.IncidentSize >= 10)]
print(f"\n== Matched incidents with final size >=10 ac: n={len(m)}")
print("lead time (h) quantiles [positive = satellite before official discovery]:")
print(m.lead_h.quantile([.05,.1,.25,.5,.75,.9,.95]).round(2).to_dict())
print("share satellite-first:", round(m.sat_first.mean(),3), "| share sat-first by >1h:", round((m.lead_h>1).mean(),3), "| by >6h:", round((m.lead_h>6).mean(),3))
print("\nby cause (final >=10 ac, matched):")
print(m.groupby(m.FireCause.fillna("Missing")).agg(n=("lead_h","size"), sat_first=("sat_first","mean"), median_lead_h=("lead_h","median")).round(2))
print("\nsatellite-first share by state (final >=10 ac, matched, n>=40):")
s = m.groupby("POOState").agg(n=("sat_first","size"), sat_first=("sat_first","mean")).query("n>=40").sort_values("sat_first", ascending=False).round(2)
print(s.head(12).T)
print("\n== Does satellite 'size at first look' track reported DiscoveryAcres? (Spearman, matched, first overpass within +/-12h of discovery)")
c = w[w.matched & w.lead_h.abs().le(12) & (w.DiscoveryAcres > 0)]
print("n", len(c), "| rho(FRP_first, DiscoveryAcres) =", round(c.frp_first.corr(c.DiscoveryAcres, method="spearman"),3),
      "| rho(npix_first, DiscoveryAcres) =", round(c.npix_first.corr(c.DiscoveryAcres, method="spearman"),3),
      "| rho(FRP_first, IncidentSize) =", round(c.frp_first.corr(c.IncidentSize, method="spearman"),3))
w.to_csv(sys.argv[1].replace(".csv", f"_{year}_firms_matched.csv"), index=False)
