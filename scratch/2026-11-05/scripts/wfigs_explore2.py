import pandas as pd, numpy as np, sys
pd.set_option("display.width",200); pd.set_option("display.max_columns",30)
df=pd.read_csv(sys.argv[1],parse_dates=["FireDiscoveryDateTime"])
df["year"]=df.FireDiscoveryDateTime.dt.year
d=df[df.year.between(2015,2026)&(df.DiscoveryAcres>0)].copy()
d["is001"]=d.DiscoveryAcres==0.01; d["is01"]=d.DiscoveryAcres==0.1
print("== Share of DiscoveryAcres exactly 0.01 and exactly 0.1, by year")
print(d.groupby("year")[["is001","is01"]].mean().round(2).T)
print("\n== Share exactly 0.01 by CreatedBySystem (systems with >3000 recs)")
s=d.groupby("CreatedBySystem").agg(n=("is001","size"),share001=("is001","mean"),share01=("is01","mean"))
print(s[s.n>3000].round(2).sort_values("n",ascending=False))
print("\n== 0.01 share by state for 2023-2025 (top)")
r=d[d.year.between(2023,2025)].groupby("POOState").agg(n=("is001","size"),share001=("is001","mean"))
print(r[r.n>1500].round(2).sort_values("share001",ascending=False).head(8))
# Upper-tail metric in a 'stable' federal panel
fed=["BLM","BIA","NPS","FWS","FS","USFS"]
d["agency"]=d.POOProtectingAgency.replace({"FS":"USFS"})
p=d[d.agency.isin(["BLM","BIA","NPS","FWS","USFS"])]
print("\n== Federal-protection panel (BLM/BIA/NPS/FWS/USFS; FS relabeled USFS): n and share discovered at >=1, >=10, >=100 acres")
g=p.groupby("year").DiscoveryAcres
print(pd.DataFrame({"n":g.size(),">=1ac":g.apply(lambda s:(s>=1).mean()),">=10ac":g.apply(lambda s:(s>=10).mean()),">=100ac":g.apply(lambda s:(s>=100).mean())}).round(3).T)
print("\n== Same, by cause (federal panel, Human vs Natural), share >=10 acres")
print(p[p.FireCause.isin(["Human","Natural"])].groupby(["FireCause","year"]).DiscoveryAcres.apply(lambda s:(s>=10).mean()).unstack().round(3))
# How many fires grow large enough for satellites to plausibly see
a=df[df.year.between(2015,2026)]
print("\n== WF incidents by IncidentSize class per year (for FIRMS matching feasibility)")
a=a.assign(sz=pd.cut(a.IncidentSize,[-.1,1,10,100,1000,np.inf],labels=["<=1","1-10","10-100","100-1k",">1k"]))
print(pd.crosstab(a.year,a.sz))
print("\n== Discovery-to-initial-response gap (hours), median by year")
df2=pd.read_csv(sys.argv[1],parse_dates=["FireDiscoveryDateTime","InitialResponseDateTime"])
df2["year"]=df2.FireDiscoveryDateTime.dt.year
gap=(df2.InitialResponseDateTime-df2.FireDiscoveryDateTime).dt.total_seconds()/3600
print("non-null share:",round(gap.notna().mean(),2),"| median by year:",gap.groupby(df2.year).median().loc[2015:2026].round(2).to_dict())
