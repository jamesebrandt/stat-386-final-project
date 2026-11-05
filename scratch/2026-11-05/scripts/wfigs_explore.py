import pandas as pd, numpy as np, sys
pd.set_option("display.width",200); pd.set_option("display.max_columns",30)
df=pd.read_csv(sys.argv[1],parse_dates=["FireDiscoveryDateTime","InitialResponseDateTime","CreatedOnDateTime_dt"])
df["year"]=df.FireDiscoveryDateTime.dt.year
d=df[df.year.between(2015,2026)].copy()
print("== Duplicates: UniqueFireIdentifier repeated:", d.UniqueFireIdentifier.duplicated().sum())
print("\n== DiscoveryAcres quantiles by year (acres), records with DiscoveryAcres>0")
g=d[d.DiscoveryAcres>0].groupby("year").DiscoveryAcres
t=pd.DataFrame({"n":g.size(),"p25":g.quantile(.25),"median":g.median(),"p75":g.quantile(.75),"p90":g.quantile(.9),"p99":g.quantile(.99),
 "share<=0.1ac":g.apply(lambda s:(s<=0.1).mean()).round(3),"share<=1ac":g.apply(lambda s:(s<=1).mean()).round(3),"share>=100ac":g.apply(lambda s:(s>=100).mean()).round(4)})
print(t.round(2))
print("\n== Heaping: 15 most common DiscoveryAcres values (share of non-null)")
print((d.DiscoveryAcres.value_counts(normalize=True).head(15)*100).round(1).to_string())
print("\n== DiscoveryAcres vs IncidentSize (both present)")
b=d.dropna(subset=["DiscoveryAcres","IncidentSize"])
b=b[b.DiscoveryAcres>0]
print("n",len(b),"| equal:",round((b.DiscoveryAcres==b.IncidentSize).mean(),3),"| Disc>IncidentSize:",round((b.DiscoveryAcres>b.IncidentSize).mean(),3),"| Disc<IncidentSize:",round((b.DiscoveryAcres<b.IncidentSize).mean(),3))
print("equal-share by year:",(b.assign(eq=b.DiscoveryAcres==b.IncidentSize).groupby("year").eq.mean().round(2)).to_dict())
print("\n== Discovery time precision: share of FireDiscoveryDateTime exactly at 00:00:00 UTC, and at :00 minutes")
t=d.FireDiscoveryDateTime
print("midnight:",round(((t.dt.hour==0)&(t.dt.minute==0)&(t.dt.second==0)).mean(),3),"| on-the-hour:",round(((t.dt.minute==0)&(t.dt.second==0)).mean(),3))
print("\n== Cause mix by year (share)")
print(pd.crosstab(d.year,d.FireCauseGeneral.fillna(d.FireCause).fillna("Missing"),normalize="index").round(2).iloc[:, :8])
print("\n== FireCause raw values:", d.FireCause.value_counts(dropna=False).head(8).to_dict())
print("\n== Records by protecting agency by year (top 8)")
top=d.POOProtectingAgency.value_counts().head(8).index
print(pd.crosstab(d.year,d.POOProtectingAgency.where(d.POOProtectingAgency.isin(top),"Other")))
print("\n== Records by state by year (top 10 states overall)")
tops=d.POOState.value_counts().head(10).index
print(pd.crosstab(d.year,d.POOState.where(d.POOState.isin(tops),"Other")))
print("\n== CreatedBySystem by year")
print(pd.crosstab(d.year,d.CreatedBySystem.fillna("NA")).loc[:, lambda x: x.sum()>2000])
