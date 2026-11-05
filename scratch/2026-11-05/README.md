# Scratch: data check and NASA brainstorm (2026-11-05)

Exploration only. Nothing here is a project decision. Delete whenever.
Written with Claude Code; every number below came from the scripts in `scripts/`,
run on data downloaded 2026-11-05. Raw outputs are in `outputs/`.

## 1. What we found in the incident data (WFIGS)

Source: NIFC WFIGS Incident Locations feature service (the public feed built on IRWIN),
wildfires only (`IncidentTypeCategory = 'WF'`), 392,133 records.

| Finding | Number | Why it matters |
|---|---|---|
| Records start in 2014 (IRWIN launch); 2014 is partial | ~11 usable years (2015-2026) | "Over time" is short. Cell phones were already common by 2015. |
| Wildfire records per year double | ~20k (2015-16) to ~41k (2024-25) | More agencies joined the feed. Who is in the data changes every year. |
| `DiscoveryAcres` filled in | 58% (2015) to 90% (2025) | Missingness changes over time too. |
| Median discovery size | 0.1 acres **every year** | The median cannot move. 45% of all values are exactly 0.1. |
| Exactly 0.01 acres | 0% before 2021, ~35% in 2022-25 | California dispatch software (`cfcad`, `lacocad`) defaults to 0.01. 92% of CA fires 2023-25 are 0.01. See `figures/fig1`. |
| Exactly 1.0 acre in 2021 (federal fires) | 45% (vs 12.5% in 2020) | Another default, from WildCAD, for one year. |
| Federal-only panel, share first reported at >=10 acres | ~6-7% each year 2016-2026 (2021: 3%, the WildCAD year) | In a more stable subset, no obvious trend. Exploratory only. |
| `DiscoveryAcres` equals `IncidentSize` | 63% of records | Could be real (fire stayed small) or back-filled. Can't tell yet. |
| Discovery size larger than final size | 7% | Data-quality issue to handle. |
| Duplicate `UniqueFireIdentifier` | 351 | Need de-duplication. |
| Cause unknown/undetermined/missing | ~43% | Cause comparisons need care. |
| No public "how was it detected" field | none of 97 fields | Matches the 11-01 note. |
| Discovery times are UTC | Western fires peak 20-23 UTC (1-4 pm local) | Needed to compare with satellite times. |

**Bottom line:** a naive national plot of discovery size over time would show fires
"caught smaller," and that drop would come from new software defaults and new agencies,
not from better detection. `DiscoveryAcres` is closer to a coarse category than a measurement.

## 2. NASA / NOAA satellite data: what we can get

| Source | What it is | Access (tested today) |
|---|---|---|
| NASA FIRMS annual country files | One row per fire pixel: lat, lon, time (UTC), brightness, fire radiative power (FRP), confidence | **Public, no key.** e.g. `https://firms.modaps.eosdis.nasa.gov/data/country/viirs-snpp/2023/viirs-snpp_2023_United_States.csv` (31 MB). NOAA-20 is folder `viirs-jpss1`. MODIS files go back to at least 2005. |
| NASA FIRMS API | Same data, by area/date, plus near real time | Needs a free `MAP_KEY` (email signup). |
| NOAA GOES-16/18/19 fire product (`ABI-L2-FDCC`) | Geostationary fire detections every 5 min over CONUS, ~2 km pixels | **Public on AWS, no key** (`noaa-goes16`, `noaa-goes19` buckets), from 2018. NetCDF, bigger to process. |
| NASA VIIRS swaths (VNP14IMG) | Raw 375 m fire swaths since 2012 | Free Earthdata login to download. |
| NASA FEDS fire tracking | Fire perimeters every 12 h from VIIRS (Chen et al. 2022) | Public ArcGIS layers (experimental); covers fires > 4 km^2. |

Things to know when reading FIRMS:
- Polar satellites pass over ~2x a day each (S-NPP since 2012, NOAA-20 since 2018,
  NOAA-21 since 2023). More satellites = more chances to see a fire, so **hold the
  satellite fixed** when comparing years.
- The archive time is when the satellite flew over, not when anyone got an alert.
  NRT alerts took ~3 h; US "ultra real-time" alerts (under a minute) started ~2022.
- Pixels include farm burns, prescribed fires, and industrial heat. Use `type == 0`
  (vegetation fire) and check for coincidental matches (the placebo below).

## 3. Proof of concept: who saw the fire first?

`scripts/firms_match_poc.py` matches each WFIGS incident to VIIRS fire pixels within
2 km of the reported origin, from 48 h before to 72 h after the official discovery time.
Lead time = discovery time minus first satellite overpass (positive = satellite first).
A placebo shifts every incident by 30 days to measure coincidental matches.
The 2 km / 48 h / 72 h settings are arbitrary first guesses.

2023, S-NPP + NOAA-20 (`figures/fig2`, `figures/fig3`):
- Match rate rises with final size: 3% (<=1 ac), 9%, 27%, 54%, 58% (>1k ac).
  Placebo: 0.5% to 4.5%. Satellites basically never see fires that stay small.
- Among matched fires that grew to >=10 ac (n = 1,251): satellite first in 41%,
  by more than 1 h in 26%, by more than 6 h in 11%. Median: satellite ~20 min after discovery.
- Satellite-first share is high in TX, OK, MS, AK (~55%) and low in CA, AZ, NM, OR (8-17%).
  This could be real (remote areas, fewer callers) or more coincidental farm burns. Unknown.
- Lightning fires were satellite-first *less* often (33%) than human fires (46%). Surprising; worth a look.
- FRP at first overpass barely tracks reported `DiscoveryAcres` (Spearman 0.17).

Same thing with one satellite (S-NPP) so years are comparable:

| Year | n (>=10 ac, matched) | Satellite first | by >1 h | by >6 h |
|---|---|---|---|---|
| 2016 | 619 | 30% | 20% | 10% |
| 2019 | 670 | 38% | 28% | 13% |
| 2023 | 987 | 33% | 22% | 10% |

Adding NOAA-20 alone moves 2023 from 33% to 41%. No clear trend in three years,
and the incident mix changes over these years, so this is not a result yet.

## 4. Where the field is (as of Nov 2026)

- **Geostationary + AI:** NOAA/CIMSS Next Generation Fire System (NGFS) flags heat in
  GOES imagery within ~5-30 min of ignition; moving to NOAA operations late 2026.
- **Small-fire satellites:** FireSat (Earth Fire Alliance, Google Research, Muon Space).
  Prototype launched March 2025 (saw fires ~5x5 m); first 3 operational satellites
  launched July 2026; data to early users expected Q4 2026; 50+ satellites planned by ~2029-30.
  OroraTech is a similar commercial effort.
- **AI cameras on the ground:** ALERTCalifornia (UC San Diego + CAL FIRE), 1,200+ cameras,
  AI alerts in all 21 CAL FIRE dispatch centers since Sept 2023. Pano AI is a commercial version.
  Published "beat 911" figures are mostly program-reported.
- **Faster alerts from existing satellites:** FIRMS ultra real-time for the US (~2022).
- **Deep learning research:** next-day fire spread prediction (Google "Next Day Wildfire
  Spread", WildfireSpreadTS / WSTS+), smoke detection in camera and GOES imagery,
  burned-area segmentation. Results are hard to compare across papers (evaluation choices vary).
- **Gap:** I found no published study that measures satellite first-detection against
  official discovery time across many fires. That is roughly what section 3 does.

## 5. Brainstorm: project directions

Ranked by fit for this class (custom dataset + package + Streamlit + website in ~6 weeks).

1. **The race: satellite vs. official discovery.** One custom dataset: each incident plus
   its first satellite sighting (time, FRP, pixels). Questions: How often does the satellite
   see the fire first? Where and for which causes? Has that changed (fixed satellite)?
   Good package functions (matching, placebo), good Streamlit map. Builds on Path 2 from 11-01.
2. **Satellite "size at first sighting."** Use FRP or pixel count at first overpass as a
   measured alternative to the heaped `DiscoveryAcres`. Keeps the "caught smaller?" spirit.
   Caveat: only covers fires big enough to see; FRP is heat output, not area.
3. **What can satellites see?** Detection probability vs. fire size, day/night, land cover
   (logistic regression; light ML). Shows the limits that FireSat and cameras try to fix.
4. **California AI cameras as a natural experiment.** Compare CA with neighbors before/after
   Sept 2023 on satellite-first share. If cameras work, CA's satellite-first share should drop.
   Interesting but short post-period, and CA's discovery acres are unusable (0.01 default).
5. **Does earlier discovery go with smaller final fires?** The "why it matters" question.
   Heavily confounded by weather, fuel, and response. Association only. Could be the optional ML piece
   (predict escape past 100 ac from discovery-time features, train on early years, test on later).
6. **Longer history.** FPA FOD (1992-2020, no discovery size) matched to MODIS (2001-2020)
   would give ~20 years with one instrument. Need to check how often FPA FOD has discovery time.
7. **Deep learning on imagery.** The flashy frontier, but probably too big for 6 weeks and
   not what the rubric rewards. Better as "next steps" in the report.

## 6. Statistical cautions to carry forward

- Composition changes (agencies, states, software) can create trends. Use stable panels
  (fixed agencies or states) or stratify; show counts with every rate.
- Heavy tails and heaping: use shares above thresholds (>=1, >=10, >=100 ac) and quantiles, not means.
- Instrument changes (new satellites) can create trends. Hold the instrument fixed.
- Coincidental matches: report the placebo rate next to every match rate.
- "Satellite saw it" is not "satellite alerted someone."
- Trend is not cause. Weather and fire seasons vary a lot by year.

## Reproduce

```bash
python scripts/wfigs_pull.py wfigs_wf.csv          # ~1 min, ~60 MB, not committed
python scripts/wfigs_explore.py wfigs_wf.csv
python scripts/wfigs_explore2.py wfigs_wf.csv
# download FIRMS files (URLs in section 2), then:
python scripts/firms_match_poc.py wfigs_wf.csv 2023 viirs-snpp_2023_United_States.csv viirs-jpss1_2023_United_States.csv
python scripts/make_figures.py wfigs_wf.csv wfigs_wf_2023_firms_matched.csv figures
```

Needs pandas, numpy, scipy, matplotlib, requests.

## Sources

- WFIGS Incident Locations: https://services3.arcgis.com/T4QMspbfLg3qTGWY/arcgis/rest/services/WFIGS_Incident_Locations/FeatureServer/0 (accessed 2026-11-05)
- NASA FIRMS country archive: https://firms.modaps.eosdis.nasa.gov/data/country/ (accessed 2026-11-05)
- NOAA GOES on AWS: https://noaa-goes19.s3.amazonaws.com/ (accessed 2026-11-05)
- FIRMS ultra real-time: https://www.earthdata.nasa.gov/news/blog/wildfire-detection-us-canada-within-minute-satellite-observation
- NGFS: https://www.nesdis.noaa.gov/news/noaas-wildfire-detection-system-game-changer-nebraskas-record-breaking-morrill-fire ; https://cimss.ssec.wisc.edu/ngfs
- FireSat: https://www.muonspace.com/muon-space-deploys-first-three-operational-firesat-satellites-for-earth-fire-alliance/ ; https://sites.research.google/gr/wildfires/firesat/
- ALERTCalifornia: https://www.sdmmag.com/articles/105553-statewide-camera-network-and-ai-advance-early-wildfire-detection-across-california
- FEDS (Chen et al. 2022, Scientific Data, doi:10.1038/s41597-022-01343-0): https://gis.earthdata.nasa.gov/image/rest/services/FireTracking/Fire_Events_Data_Suite_Fire_Perimeters_NRT/MapServer/0
- WSTS+ benchmark: https://arxiv.org/abs/2502.12003
- FPA FOD 6th edition (Short 2022): https://www.fs.usda.gov/rds/archive/catalog/RDS-2013-0009.6
- CAL FIRE initial attack study using IRWIN 2020-23: https://connectsci.au/wf/article/34/12/WF24160/266073/Assessing-the-suppression-difficulty-of-wildland
