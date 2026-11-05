"""Federal-lands panel in WFIGS: data quality, trends, and which fires escape.
Usage: python wfigs_federal.py WFIGS_CSV OUT_PREFIX
Federal lands = POOLandownerCategory in USFS, BLM, NPS, USFWS, BIA (trust land).
'Escape' = fire discovered at < 10 acres whose final IncidentSize reached >= 100 acres.
"""
import sys, numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
pd.set_option("display.width", 220); pd.set_option("display.max_columns", 30)
src, out = sys.argv[1], sys.argv[2]
d = pd.read_csv(src, parse_dates=["FireDiscoveryDateTime"], low_memory=False)
d["year"] = d.FireDiscoveryDateTime.dt.year
FED = ["USFS", "BLM", "NPS", "USFWS", "BIA"]
print("Landowner filled, by year (all WF records):", d.groupby("year").POOLandownerCategory.apply(lambda s: s.notna().mean()).loc[2015:2026].round(2).to_dict())
f = d[d.POOLandownerCategory.isin(FED) & d.year.between(2015, 2026)].drop_duplicates("UniqueFireIdentifier").copy()
print("\n== Federal-lands records by year x landowner"); print(pd.crosstab(f.year, f.POOLandownerCategory, margins=True))
print("\n== Field completeness by year: DiscoveryAcres>0, IncidentSize, lat/lon")
print(f.groupby("year").agg(disc=("DiscoveryAcres", lambda s: (s > 0).mean()), final=("IncidentSize", lambda s: s.notna().mean()), latlon=("InitialLatitude", lambda s: s.notna().mean())).round(2).T)
print("\n== Default values in DiscoveryAcres (share of records with DiscoveryAcres>0)")
g = f[f.DiscoveryAcres > 0].groupby("year").DiscoveryAcres
print(pd.DataFrame({v: g.apply(lambda s, v=v: (s == v).mean()) for v in [0.01, 0.1, 0.25, 1.0]}).round(2).T)
print("\n== Reporting system mix (share) by year"); print((pd.crosstab(f.year, f.CreatedBySystem.fillna("NA"), normalize="index") * 100).round(0).loc[:, lambda x: x.max() > 5])

# local hour (approx from longitude; good enough for day vs night)
f["local_hour"] = ((f.FireDiscoveryDateTime.dt.hour + f.InitialLongitude / 15).round() % 24)
f["night"] = ~f.local_hour.between(7, 19)
f["month"] = f.FireDiscoveryDateTime.dt.month
f["cause"] = f.FireCause.replace({"Unknown": "Undetermined"}).fillna("Missing")
f["disc_bin"] = pd.cut(f.DiscoveryAcres, [0, 0.1, 1, 10, 100, np.inf], labels=["<=0.1", "0.1-1", "1-10", "10-100", ">100"], include_lowest=True)
print("\n== Trends by year (federal lands): share discovered >=10 ac, share final >=100 ac, n")
t = f[f.DiscoveryAcres > 0].groupby("year").agg(n=("DiscoveryAcres", "size"), disc_ge10=("DiscoveryAcres", lambda s: (s >= 10).mean()), final_ge100=("IncidentSize", lambda s: (s >= 100).mean()))
print(t.round(3).T)
print("\n== share discovered >=10 ac by landowner x year")
print(f[f.DiscoveryAcres > 0].groupby(["POOLandownerCategory", "year"]).DiscoveryAcres.apply(lambda s: (s >= 10).mean()).unstack().round(3))
print("\n== share discovered >=10 ac by GACC x year (GACCs with >=3000 recs)")
big = f.GACC.value_counts()[lambda s: s >= 3000].index
print(f[(f.DiscoveryAcres > 0) & f.GACC.isin(big)].groupby(["GACC", "year"]).DiscoveryAcres.apply(lambda s: (s >= 10).mean()).unstack().round(3))
t.to_csv(out + "_federal_trends.csv")

# ---- Which fires escape?
e = f[(f.DiscoveryAcres > 0) & (f.DiscoveryAcres < 10) & f.IncidentSize.notna()].copy()
e["escape"] = e.IncidentSize >= 100
print(f"\n== ESCAPE: discovered <10 ac, final >=100 ac. n={len(e)}, escapes={e.escape.sum()} ({e.escape.mean():.2%})")
def tab(col, min_n=300):
    r = e.groupby(col, observed=True).escape.agg(n="size", escape_rate="mean")
    r = r[r.n >= min_n].sort_values("escape_rate", ascending=False)
    r["vs_overall"] = (r.escape_rate / e.escape.mean()).round(1)
    r["escape_rate"] = (r.escape_rate * 100).round(2)
    return r
for col in ["disc_bin", "cause", "POOLandownerCategory", "GACC", "PredominantFuelGroup", "month", "night"]:
    print(f"\n-- escape rate (%) by {col}"); print(tab(col).head(14).to_string())
print("\n-- escape rate (%) by year"); print(tab("year", 0).sort_index().T)

# ---- Simple model: can discovery-time facts flag likely escapes? Train 2016-2021, test 2022-2025.
feats_cat = ["cause", "GACC", "POOLandownerCategory", "PredominantFuelGroup", "POOState"]
feats_num = ["DiscoveryAcres", "month", "local_hour", "InitialLatitude", "InitialLongitude"]
X = e[feats_cat + feats_num].copy()
for c in feats_cat: X[c] = X[c].fillna("NA").astype("category")
tr, te = e.year.between(2016, 2021), e.year.between(2022, 2025)
clf = HistGradientBoostingClassifier(categorical_features="from_dtype", max_iter=300, learning_rate=0.05, random_state=0)
clf.fit(X[tr], e.escape[tr])
p = clf.predict_proba(X[te])[:, 1]; y = e.escape[te].values
auc = roc_auc_score(y, p)
order = np.argsort(-p); top10 = order[: int(len(p) * 0.10)]
print(f"\n== MODEL (gradient boosting, no weather): train n={tr.sum()}, test n={te.sum()}, test escapes={y.sum()} ({y.mean():.2%})")
print(f"test AUC = {auc:.3f}; top 10% riskiest fires contain {y[top10].sum() / y.sum():.0%} of escapes (random would be 10%)")
# baseline: discovery size only
p0 = e.loc[te, "DiscoveryAcres"].values
print(f"baseline (rank by discovery acres only): AUC = {roc_auc_score(y, p0):.3f}")

# robustness: same model without Alaska (Alaska's limited-suppression policy inflates escapes there)
na = e.POOState != "US-AK"
clf2 = HistGradientBoostingClassifier(categorical_features="from_dtype", max_iter=300, learning_rate=0.05, random_state=0)
clf2.fit(X[tr & na], e.escape[tr & na])
p2 = clf2.predict_proba(X[te & na])[:, 1]; y2 = e.escape[te & na].values
o2 = np.argsort(-p2)[: int(len(p2) * 0.10)]
print(f"without Alaska: test AUC = {roc_auc_score(y2, p2):.3f}; top 10% contain {y2[o2].sum() / y2.sum():.0%} of escapes")
