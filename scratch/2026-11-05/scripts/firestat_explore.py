"""Explore Forest Service FIRESTAT: who detects fires, delays, and sizes, 1986-2019.
Usage: python firestat_explore.py FIRESTAT_CSV
"""
import sys, numpy as np, pandas as pd
pd.set_option("display.width", 220); pd.set_option("display.max_columns", 40); pd.set_option("display.max_rows", 80)
d = pd.read_csv(sys.argv[1], low_memory=False)
for c in ["ignition", "discovery", "initial_response", "contained", "fire_out"]:
    d[c] = pd.to_datetime(d[c], errors="coerce")
d["year"] = pd.to_numeric(d.discover_year, errors="coerce")
print("prescribed_fire values:", d.prescribed_fire.value_counts(dropna=False).head().to_dict())
d = d[d.year.between(1986, 2019)].copy()
print("rows 1986-2019:", len(d))
d["code"] = d.fire_detector.astype(str).str.split("-").str[0].str.strip()
print("\n== Detector code by year-block (counts), to spot coding changes")
d["block"] = pd.cut(d.year, [1985, 1990, 1995, 2000, 2005, 2010, 2015, 2019], labels=["86-90","91-95","96-00","01-05","06-10","11-15","16-19"])
lab = d.groupby("code").fire_detector.first().str.strip()
ct = pd.crosstab(d.code, d.block); ct.insert(0, "label", lab.reindex(ct.index))
print(ct.sort_values("86-90", ascending=False).to_string())
print("\n== Timezone check: discovery hour (as stored), all fires, share %")
print((d.discovery.dt.hour.value_counts(normalize=True).sort_index() * 100).round(1).to_dict())
print("local_timezone values:", d.local_timezone.value_counts(dropna=False).head(8).to_dict())
d["ign_to_disc_h"] = (d.discovery - d.ignition).dt.total_seconds() / 3600
d["disc_to_ia_h"] = (d.initial_response - d.discovery).dt.total_seconds() / 3600
print("\n== Ignition vs discovery: share equal, share ignition after discovery, by block")
print(d.groupby("block", observed=True).ign_to_disc_h.agg(n="size", equal=lambda s: (s == 0).mean(), negative=lambda s: (s < 0).mean(), missing=lambda s: s.isna().mean()).round(3))
print("\n== Cause values:", d.statistical_cause.value_counts().head(12).to_dict())
d["cause"] = np.where(d.statistical_cause.astype(str).str.contains("Lightning|^1", case=False, regex=True), "Lightning", "Human/other")
print("\n== Size: total_acres_burned quantiles & share thresholds by block")
g = d.groupby("block", observed=True).total_acres_burned
print(pd.DataFrame({"n": g.size(), "median": g.median(), "p90": g.quantile(.9), "<=0.25ac": g.apply(lambda s: (s <= .25).mean()), ">=10ac": g.apply(lambda s: (s >= 10).mean()), ">=100ac": g.apply(lambda s: (s >= 100).mean())}).round(3))
print("\nheaping: top total_acres values", (d.total_acres_burned.value_counts(normalize=True).head(8) * 100).round(1).to_dict())

# ---- Group detector codes into categories that are comparable across the 2001-2005 code change
GROUPS = {
    "Lookout": ["1", "2", "22", "23"],
    "Aircraft": ["7", "8", "70", "71", "72", "73", "74", "79"],
    "Agency/coop staff": ["3", "4", "5", "6", "12", "13", "24", "25", "30", "31", "32", "38", "39", "44", "45"],
    "Public": ["0", "10", "11", "19", "20", "21", "29", "40", "41", "42", "43", "49"],
    "Automated/IR/satellite": ["9", "50", "60", "75", "76", "80"],
}
cat = {c: g for g, cs in GROUPS.items() for c in cs}
d["detector_group"] = d.code.map(cat).fillna("Unknown")
print("\n== Who discovered Forest Service fires: share % by year-block (Unknown excluded from denominator)")
k = d[d.detector_group != "Unknown"]
print((pd.crosstab(k.block, k.detector_group, normalize="index") * 100).round(1))
print("Unknown share by block:", (d.groupby("block", observed=True).detector_group.apply(lambda s: (s == "Unknown").mean()) * 100).round(1).to_dict())
yr = (pd.crosstab(k.year, k.detector_group, normalize="index") * 100).round(1)
yr.to_csv(sys.argv[1].replace(".csv", "_detector_share_by_year.csv"))
print("\n== Same by single year (every 3rd year)"); print(yr.iloc[::3])
print("\n== Lightning vs human: share discovered by Public / Lookout / Aircraft, by block")
for c in ["Lightning", "Human/other"]:
    kk = k[k.cause == c]
    print(c); print((pd.crosstab(kk.block, kk.detector_group, normalize="index") * 100).round(1)[["Public", "Lookout", "Aircraft", "Agency/coop staff"]])
print("\n== Fire size by who discovered it (all years): share >=10 ac, median acres, n")
print(d.groupby("detector_group").total_acres_burned.agg(n="size", median="median", share_ge10=lambda s: (s >= 10).mean()).round(3))
print("\n== Ignition->discovery delay (h) where ignition<discovery, median & p75 by block and cause")
dd = d[(d.ign_to_disc_h > 0) & (d.ign_to_disc_h < 24 * 30)]
print(dd.groupby(["cause", "block"], observed=True).ign_to_disc_h.agg(n="size", median="median", p75=lambda s: s.quantile(.75)).round(2).unstack(0))
print("\n== Discovery->initial response (h), median by block")
ia = d[(d.disc_to_ia_h >= 0) & (d.disc_to_ia_h < 24 * 7)]
print(ia.groupby("block", observed=True).disc_to_ia_h.agg(n="size", median="median", p75=lambda s: s.quantile(.75)).round(2))
print("\n== Share >=10 ac by year-block and cause")
print(d.groupby(["block", "cause"], observed=True).total_acres_burned.apply(lambda s: (s >= 10).mean()).unstack().round(3))
