"""Probe older fire-record services: fields, year coverage, and completeness of key fields."""
import requests, json
def get(url, **p):
    p.setdefault("f", "json"); return requests.get(url, params=p, timeout=120).json()
def count(url, where):
    j = get(url + "/query", where=where, returnCountOnly="true"); return j.get("count", j)

print("######## Forest Service FIRESTAT yearly")
base = "https://apps.fs.usda.gov/arcx/rest/services/EDW/EDW_FireOccurrenceFIRESTAT_YRLY_01/MapServer"
svc = get(base); print([(l["id"], l["name"]) for l in svc.get("layers", [])])
lyr = base + "/" + str(svc["layers"][0]["id"])
m = get(lyr); print("maxRecordCount", m.get("maxRecordCount")); print([f["name"] for f in m.get("fields", [])])
s = get(lyr + "/query", where="1=1", outStatistics=json.dumps([{"statisticType":"min","onStatisticField":"DISCOVER_YEAR","outStatisticFieldName":"mn"},{"statisticType":"max","onStatisticField":"DISCOVER_YEAR","outStatisticFieldName":"mx"},{"statisticType":"count","onStatisticField":"OBJECTID","outStatisticFieldName":"n"}]))
print("years/count:", s.get("features", s))
g = get(lyr + "/query", where="1=1", groupByFieldsForStatistics="discovered_by_descr", outStatistics=json.dumps([{"statisticType":"count","onStatisticField":"OBJECTID","outStatisticFieldName":"n"}]))
print("DISCOVERED_BY_DESCR values:", sorted([(f["attributes"]["discovered_by_descr"], f["attributes"]["n"]) for f in g.get("features", [])], key=lambda x: -x[1])[:25])
g = get(lyr + "/query", where="1=1", groupByFieldsForStatistics="fire_detector", outStatistics=json.dumps([{"statisticType":"count","onStatisticField":"OBJECTID","outStatisticFieldName":"n"}]))
print("FIRE_DETECTOR values:", sorted([(f["attributes"]["fire_detector"], f["attributes"]["n"]) for f in g.get("features", [])], key=lambda x: -x[1])[:25])

g = get(lyr + "/query", where="1=1", groupByFieldsForStatistics="discover_year", outStatistics=json.dumps([{"statisticType":"count","onStatisticField":"objectid","outStatisticFieldName":"n"}]))
yr = sorted([(f["attributes"]["discover_year"], f["attributes"]["n"]) for f in g.get("features", [])])
print("records per discover_year:", [y for y in yr if y[0] and y[0] >= "1960"])
for y in ["1975","1985","1995","2000","2005","2010","2015","2020","2023"]:
    w = f"discover_year = '{y}'"
    print(y, "n=", count(lyr, w), "| ignition:", count(lyr, w+" AND ignition IS NOT NULL"), "| discovery:", count(lyr, w+" AND discovery IS NOT NULL"), "| discovered_by:", count(lyr, w+" AND discovered_by_descr IS NOT NULL"), "| lat:", count(lyr, w+" AND poo_latitude IS NOT NULL"))
print("\n######## InFORM Fire Occurrence (NIFC)")
base = "https://services3.arcgis.com/T4QMspbfLg3qTGWY/arcgis/rest/services/InFORM_FireOccurrence_Public/FeatureServer"
svc = get(base); print([(l["id"], l["name"]) for l in svc.get("layers", [])])
lyr = base + "/" + str(svc["layers"][0]["id"])
m = get(lyr); print("maxRecordCount", m.get("maxRecordCount")); flds = [f["name"] for f in m.get("fields", [])]; print(len(flds), flds)
datef = [f for f in flds if "Discovery" in f and "Date" in f]
print("date fields:", datef)
if datef:
    df_ = datef[0]
    for y in [1970, 1980, 1990, 2000, 2005, 2010, 2013, 2014, 2016, 2020, 2024]:
        w = f"{df_} >= DATE '{y}-01-01' AND {df_} < DATE '{y+1}-01-01'"
        print(y, "n=", count(lyr, w), "| with DiscoveryAcres:", count(lyr, w + " AND DiscoveryAcres IS NOT NULL") if "DiscoveryAcres" in flds else "-")
