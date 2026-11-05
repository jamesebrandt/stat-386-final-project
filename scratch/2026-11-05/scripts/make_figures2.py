"""Figures 4-6. Usage: python make_figures2.py OUTPUTS_DIR WFIGS_CSV FIG_DIR"""
import sys, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
od, wf_path, fd = sys.argv[1:4]
C = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]
INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": SURF, "axes.facecolor": SURF,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True})
def foot(fig, s): fig.text(0.01, 0.005, s, fontsize=8, color=INK2)

# Fig 4: who discovers Forest Service fires
y = pd.read_csv(f"{od}/firestat_detector_share_by_year.csv", index_col=0)
fig, ax = plt.subplots(figsize=(8.5, 4.4))
ax.axvspan(2001, 2005, color=GRID, alpha=0.6, lw=0)
ax.text(2003, 49, "detector codes\nchanged", ha="center", va="top", fontsize=8, color=INK2)
for col, c in zip(["Public", "Agency/coop staff", "Lookout", "Aircraft"], C):
    s = y[col].rolling(3, center=True, min_periods=1).mean()
    ax.plot(y.index, s, color=c, lw=2)
    ax.annotate({"Agency/coop staff": "Agency staff"}.get(col, col), (y.index[-1], s.iloc[-1]), xytext=(6, 0), textcoords="offset points", va="center", color=INK)
ax.set_xlim(1986, 2023.5); ax.set_ylim(0, 50); ax.set_ylabel("% of fires with known detector")
ax.set_title("Who discovers Forest Service fires: the public replaced lookouts", loc="left", color=INK, fontweight="bold")
foot(fig, "USDA Forest Service FIRESTAT fire reports 1986-2019 (n=319,857), 3-year rolling mean. Codes grouped into consistent categories across the 2001-05 change.")
fig.tight_layout(rect=(0, 0.04, 1, 1)); fig.savefig(f"{fd}/fig4_who_discovers_usfs_fires.png", dpi=200); plt.close(fig)

# Fig 5: satellite-first trend
t = pd.read_csv(f"{od}/sat_trend.csv")
def ci(k, n, z=1.96):
    p = k / n; den = 1 + z**2 / n; c = (p + z**2 / (2 * n)) / den; h = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / den
    return 100 * (c - h), 100 * (c + h)
fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
u = t[(t.source == "FIRESTAT (USFS)") & (t.group == "Forest Service")].sort_values("year")
for col, c, lab in [("sat_first", C[0], "Satellite first"), ("sat_first_gt6h", C[1], "Satellite first by >6 h")]:
    lo, hi = ci(u.n_matched * u[col], u.n_matched)
    a.fill_between(u.year, lo, hi, color=c, alpha=0.15, lw=0); a.plot(u.year, u[col] * 100, color=c, lw=2, marker="o", ms=4)
    a.annotate(lab, (u.year.iloc[0], u[col].iloc[0] * 100), xytext=(0, 34 if col == "sat_first" else 26), textcoords="offset points", ha="left", color=INK)
a.set_title("Forest Service fires vs. MODIS (one instrument), 2003-2019", loc="left", color=INK, fontsize=10)
a.set_ylabel("% of matched fires (final size >= 10 ac)"); a.set_ylim(0, 55)
w = t[(t.source == "WFIGS") & (t.group == "All WFIGS")]
for sat, c, lab in [("All VIIRS available", C[0], "All VIIRS satellites"), ("VIIRS S-NPP only", C[2], "S-NPP only (fixed)")]:
    s = w[w.satellites == sat].sort_values("year"); lo, hi = ci(s.n_matched * s.sat_first, s.n_matched)
    b.fill_between(s.year, lo, hi, color=c, alpha=0.15, lw=0); b.plot(s.year, s.sat_first * 100, color=c, lw=2, marker="o", ms=4)
    b.annotate(lab, (s.year.iloc[-1], s.sat_first.iloc[-1] * 100), xytext=(-4, 12 if sat.startswith("All") else -26), textcoords="offset points", ha="right", color=INK)
b.axvline(2017.9, color=INK2, lw=1, ls=":"); b.text(2018.05, 52, "NOAA-20 added", fontsize=8, color=INK2)
b.set_title("All WFIGS wildfires vs. VIIRS, 2015-2025", loc="left", color=INK, fontsize=10)
fig.suptitle("How often did a satellite see the fire before the official discovery time?", x=0.01, ha="left", fontsize=12, color=INK, fontweight="bold")
foot(fig, "Shaded bands = 95% intervals. Match: pixel within 2 km (VIIRS) / 3 km (MODIS), 48 h before to 72 h after discovery. 'Saw' = overpass time, not an alert.")
fig.tight_layout(rect=(0, 0.04, 1, 0.94)); fig.savefig(f"{fd}/fig5_satellite_first_trend.png", dpi=200); plt.close(fig)

# Fig 6: which fires escape
d = pd.read_csv(wf_path, parse_dates=["FireDiscoveryDateTime"], low_memory=False); d["year"] = d.FireDiscoveryDateTime.dt.year
e = d[d.POOLandownerCategory.isin(["USFS", "BLM", "NPS", "USFWS", "BIA"]) & d.year.between(2015, 2026) & (d.DiscoveryAcres > 0) & (d.DiscoveryAcres < 10) & d.IncidentSize.notna()].drop_duplicates("UniqueFireIdentifier").copy()
e["escape"] = e.IncidentSize >= 100
names = {"AICC": "Alaska", "AKCC": "Alaska", "SACC": "Southern", "NRCC": "Northern Rockies", "GBCC": "Great Basin", "ONCC": "N. California",
         "NWCC": "Northwest", "SWCC": "Southwest", "OSCC": "S. California", "RMCC": "Rocky Mountain", "EACC": "Eastern"}
e["region"] = e.GACC.map(names)
e["cause"] = e.FireCause.replace({"Natural": "Lightning (natural)", "Unknown": "Undetermined"})
fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.4), gridspec_kw={"width_ratios": [1, 1.5]})
for ax, col, title in [(a, "cause", "By cause"), (b, "region", "By region")]:
    r = e.groupby(col).escape.agg(["mean", "size"]); r = r[r["size"] >= 300].sort_values("mean")
    ax.barh(r.index, r["mean"] * 100, color=C[0], height=0.6)
    for i, (v, n) in enumerate(zip(r["mean"] * 100, r["size"])):
        ax.text(v + 0.4, i, f"{v:.1f}%  (n={n:,})", va="center", fontsize=8, color=INK)
    ax.axvline(e.escape.mean() * 100, color=INK2, lw=1, ls=":")
    ax.set_title(title, loc="left", color=INK, fontsize=10); ax.set_xlabel("% that grew to 100+ acres"); ax.grid(axis="y", visible=False)
    ax.set_xlim(0, r["mean"].max() * 100 * 1.45)
fig.suptitle(f"Which fires caught under 10 acres still grew past 100 acres? (federal lands, 2015-2026; overall {e.escape.mean():.1%})", x=0.01, ha="left", fontsize=12, color=INK, fontweight="bold")
foot(fig, "WFIGS wildfires on USFS, BLM, NPS, USFWS, BIA land. Dotted line = overall rate. Alaska's high rate partly reflects its policy of monitoring remote fires rather than suppressing them.")
fig.tight_layout(rect=(0, 0.04, 1, 0.94)); fig.savefig(f"{fd}/fig6_escape_rates.png", dpi=200); plt.close(fig)
print("ok")
