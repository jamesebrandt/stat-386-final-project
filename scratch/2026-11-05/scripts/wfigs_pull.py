"""Pull WFIGS wildfire (WF) incident records 2014+ with a few columns, for exploration only."""
import requests, pandas as pd, sys, concurrent.futures as cf, time
URL="https://services3.arcgis.com/T4QMspbfLg3qTGWY/arcgis/rest/services/WFIGS_Incident_Locations/FeatureServer/0/query"
FIELDS="OBJECTID,UniqueFireIdentifier,IncidentName,FireDiscoveryDateTime,DiscoveryAcres,IncidentSize,FinalAcres,InitialResponseAcres,InitialResponseDateTime,InitialLatitude,InitialLongitude,POOState,POOProtectingAgency,POOLandownerCategory,FireCause,FireCauseGeneral,CreatedBySystem,GACC,CreatedOnDateTime_dt,PredominantFuelGroup,PrimaryFuelModel,POOLandownerKind,ContainmentDateTime,FireOutDateTime,POOCounty"
WHERE="IncidentTypeCategory='WF' AND FireDiscoveryDateTime >= DATE '2014-01-01'"
out=sys.argv[1]
n=requests.get(URL,params={"where":WHERE,"returnCountOnly":"true","f":"json"},timeout=60).json()["count"]
print("records:",n)
def page(off):
    for attempt in range(4):
        try:
            r=requests.get(URL,params={"where":WHERE,"outFields":FIELDS,"returnGeometry":"false","orderByFields":"OBJECTID","resultOffset":off,"resultRecordCount":2000,"f":"json"},timeout=120)
            return [f["attributes"] for f in r.json()["features"]]
        except Exception as e:
            time.sleep(2**attempt)
    raise RuntimeError(off)
rows=[]
with cf.ThreadPoolExecutor(4) as ex:
    for chunk in ex.map(page, range(0,n,2000)):
        rows.extend(chunk)
df=pd.DataFrame(rows)
for c in ["FireDiscoveryDateTime","InitialResponseDateTime","CreatedOnDateTime_dt","ContainmentDateTime","FireOutDateTime"]:
    df[c]=pd.to_datetime(df[c],unit="ms",errors="coerce")
df.to_parquet(out) if out.endswith(".parquet") else df.to_csv(out,index=False)
print(df.shape, df.OBJECTID.nunique())
