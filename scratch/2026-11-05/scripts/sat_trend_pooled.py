"""Pool satellite-first results into periods with 95% confidence intervals (Wilson).
Usage: python sat_trend_pooled.py SAT_TREND_CSV"""
import sys, numpy as np, pandas as pd
t = pd.read_csv(sys.argv[1])
def wilson(k, n, z=1.96):
    if n == 0: return (np.nan, np.nan, np.nan)
    p = k / n; den = 1 + z**2 / n; c = (p + z**2 / (2 * n)) / den; h = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / den
    return round(100 * p, 1), round(100 * (c - h), 1), round(100 * (c + h), 1)
def pool(g, col):
    n = g.n_matched.sum(); k = (g.n_matched * g[col]).round().sum(); return n, wilson(k, n)
rows = []
def add(label, sel):
    g = t[sel]
    for col in ["sat_first", "sat_first_gt6h"]:
        n, (p, lo, hi) = pool(g, col); rows.append({"comparison": label, "measure": col, "n_matched": int(n), "pct": p, "ci95": f"{lo}-{hi}"})
S, Y, G, A = t.source, t.year, t.group, t.satellites
add("USFS+MODIS 2003-2010", (S == "FIRESTAT (USFS)") & (G == "Forest Service") & Y.between(2003, 2010))
add("USFS+MODIS 2011-2019", (S == "FIRESTAT (USFS)") & (G == "Forest Service") & Y.between(2011, 2019))
for gname in ["Public", "Lookout", "Aircraft"]:
    add(f"USFS+MODIS 2003-2019, found by {gname}", (S == "FIRESTAT (USFS)") & (G == f"USFS found by {gname}"))
for grp in ["All WFIGS", "Federal lands"]:
    for sat in ["VIIRS S-NPP only", "All VIIRS available"]:
        add(f"WFIGS {grp}, {sat}, 2015-2017", (S == "WFIGS") & (G == grp) & (A == sat) & Y.between(2015, 2017))
        add(f"WFIGS {grp}, {sat}, 2023-2025", (S == "WFIGS") & (G == grp) & (A == sat) & Y.between(2023, 2025))
r = pd.DataFrame(rows)
print(r.pivot_table(index="comparison", columns="measure", values=["pct", "ci95", "n_matched"], aggfunc="first").to_string())
