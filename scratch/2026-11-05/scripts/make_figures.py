"""Exploration figures for the 2026-11-05 data check.
Usage: python make_figures.py WFIGS_CSV MATCHED_2023_CSV OUT_DIR
"""
import sys, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
wf_path, matched_path, out = sys.argv[1:4]
BLUE, ORANGE = "#2a78d6", "#eb6834"
INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2,
    "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": SURF,
    "axes.facecolor": SURF, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True})

w = pd.read_csv(wf_path, parse_dates=["FireDiscoveryDateTime"])
w["year"] = w.FireDiscoveryDateTime.dt.year
w = w[w.year.between(2015, 2025)]
w["region"] = np.where(w.POOState == "US-CA", "California", "All other states")

# Figure 1: the 0.01-acre default and California's arrival in the feed
fig, (a, b) = plt.subplots(1, 2, figsize=(10, 3.8))
for reg, c in [("California", BLUE), ("All other states", ORANGE)]:
    s = w[w.region == reg]
    n = s.groupby("year").size()
    a.plot(n.index, n.values / 1000, color=c, lw=2, marker="o", ms=4)
    a.annotate(reg, (n.index[-1], n.values[-1] / 1000), xytext=(-4, 8), textcoords="offset points", ha="right", color=INK)
    d = s[s.DiscoveryAcres > 0]
    sh = d.groupby("year").DiscoveryAcres.apply(lambda x: (x == 0.01).mean() * 100)
    b.plot(sh.index, sh.values, color=c, lw=2, marker="o", ms=4)
    b.annotate(reg, (sh.index[-1], sh.values[-1]), xytext=(-4, 8), textcoords="offset points", ha="right", color=INK)
a.set_title("Wildfire records per year (thousands)", loc="left", color=INK)
b.set_title("% of discovery sizes recorded as exactly 0.01 acres", loc="left", color=INK)
a.set_ylim(0); b.set_ylim(0, 100)
fig.suptitle("A national trend in discovery size would be mostly a software artifact", x=0.01, ha="left", fontsize=12, color=INK, fontweight="bold")
fig.text(0.01, 0.005, "Source: NIFC WFIGS Incident Locations (wildfires only), accessed 2026-11-05. California dispatch systems (cfcad, lacocad) default to 0.01 acres.", fontsize=8, color=INK2)
fig.tight_layout(rect=(0, 0.04, 1, 0.95)); fig.savefig(f"{out}/fig1_discovery_size_artifact.png", dpi=200); plt.close(fig)

# Figure 2: satellite match rate by final size (real vs coincidence)
m = pd.read_csv(matched_path)
m["size_class"] = pd.Categorical(m.size_class, ["<=1 ac", "1-10", "10-100", "100-1k", ">1k"], ordered=True)
g = m.groupby("size_class", observed=False)[["matched", "placebo_matched"]].mean() * 100
x = np.arange(len(g)); wd = 0.38
fig, ax = plt.subplots(figsize=(7.5, 4))
r1 = ax.bar(x - wd / 2 - 0.01, g.matched, wd, color=BLUE, label="Matched to a VIIRS fire pixel")
r2 = ax.bar(x + wd / 2 + 0.01, g.placebo_matched, wd, color=ORANGE, label="Placebo (dates shifted 30 days)")
for rect, v in zip(r1, g.matched):
    ax.annotate(f"{v:.0f}%", (rect.get_x() + rect.get_width() / 2, v), xytext=(0, 3), textcoords="offset points", ha="center", color=INK, fontsize=9)
ax.set_xticks(x, [f"{c}\n(n={n:,})" for c, n in zip(g.index, m.groupby('size_class', observed=False).size())])
ax.set_xlabel("Final fire size (acres)"); ax.set_ylabel("% of incidents"); ax.set_ylim(0, 70)
ax.legend(frameon=False, loc="upper left")
ax.set_title("Satellites see big fires, almost never small ones (2023)", loc="left", color=INK, fontweight="bold")
fig.text(0.01, 0.005, "WFIGS 2023 wildfires matched to NASA FIRMS VIIRS (S-NPP + NOAA-20) within 2 km and 48 h before to 72 h after discovery.", fontsize=8, color=INK2)
fig.tight_layout(rect=(0, 0.04, 1, 1)); fig.savefig(f"{out}/fig2_match_rate_by_size.png", dpi=200); plt.close(fig)

# Figure 3: lead time distribution
k = m[m.matched & (m.IncidentSize >= 10)].lead_h
fig, ax = plt.subplots(figsize=(7.5, 3.8))
bins = np.arange(-72, 49, 2)
ax.hist(k[k <= 0], bins=bins, color=ORANGE, edgecolor=SURF, linewidth=1)
ax.hist(k[k > 0], bins=bins, color=BLUE, edgecolor=SURF, linewidth=1)
ax.axvline(0, color=INK, lw=1)
ax.text(2, ax.get_ylim()[1] * 0.9, f"Satellite first: {(k > 0).mean():.0%}", color=INK)
ax.text(-2, ax.get_ylim()[1] * 0.9, f"Official discovery first: {(k <= 0).mean():.0%}", color=INK, ha="right")
ax.set_xlabel("Hours from first satellite overpass to official discovery (positive = satellite earlier)")
ax.set_ylabel("Incidents")
ax.set_title(f"When did the satellite 'see' fires that grew to 10+ acres? (2023, n={len(k):,})", loc="left", color=INK, fontweight="bold")
fig.text(0.01, 0.005, "Search window: satellite pixels from 48 h before to 72 h after discovery. 'See' = archive overpass time, not when an alert reached anyone.", fontsize=8, color=INK2)
fig.tight_layout(rect=(0, 0.04, 1, 1)); fig.savefig(f"{out}/fig3_lead_time.png", dpi=200); plt.close(fig)
print("ok")
