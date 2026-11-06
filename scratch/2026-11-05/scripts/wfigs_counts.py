import requests, sys
URL="https://services3.arcgis.com/T4QMspbfLg3qTGWY/arcgis/rest/services/WFIGS_Incident_Locations/FeatureServer/0/query"
def count(where):
    r=requests.get(URL,params={"where":where,"returnCountOnly":"true","f":"json"},timeout=60)
    j=r.json()
    return j.get("count", j)
print("year | all WF | WF w/ DiscoveryAcres | WF w/ DiscAcres>0 | WF w/ FinalAcres | WF w/ lat/lon")
for y in range(2010, 2027):
    d=f"FireDiscoveryDateTime >= DATE '{y}-01-01' AND FireDiscoveryDateTime < DATE '{y+1}-01-01' AND IncidentTypeCategory='WF'"
    a=count(d); b=count(d+" AND DiscoveryAcres IS NOT NULL"); c=count(d+" AND DiscoveryAcres > 0")
    f=count(d+" AND FinalAcres IS NOT NULL"); g=count(d+" AND InitialLatitude IS NOT NULL")
    print(y, a, b, c, f, g, sep=" | ")
print("total all categories:", count("1=1"))
print("min year check (before 2010):", count("FireDiscoveryDateTime < DATE '2010-01-01'"))
