# Scratch: data check and NASA brainstorm (2026-11-05)

**TL;DR:** `DiscoveryAcres` is mostly software defaults; better signals are who discovered fires (USFS 1986-2019) and when satellites first saw them (FIRMS).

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

---

# Part 2 (same day): history, federal lands, satellite trend, escape risk

## 7. Is there data before 2014?

| Source | Years | Discovery size? | What it does have | Status |
|---|---|---|---|---|
| **Forest Service FIRESTAT** (EDW `EDW_FireOccurrenceFIRESTAT_YRLY_01`) | 1986-2019 well covered (~7-15k fires/yr), sparse 1960-85 | No | **Who discovered it** (`fire_detector`), ignition + discovery + initial response + containment times, final acres, cause, WUI flag, local timezone | Public, pulled (329k rows) |
| FPA FOD 6th ed. (Short 2022) | 1992-2020, all agencies | No | Discovery date/time, final size, cause, location | EDW service was down today; NIFC hosts a 1992-2018 copy |
| InFORM Fire Occurrence (NIFC) | records from 2000 | Field exists but empty in public view (every year checked) | Discovery date, sizes | Dead end for discovery size |
| NASA MODIS fire pixels | 2000/2003-present | n/a | Satellite yardstick that stayed the same | Public, pulled 2003-2019 |

So the cell phone era can be studied through **who discovered fires** and **satellite timing**,
not through discovery size.

## 8. Forest Service fires 1986-2019 (`scripts/firestat_explore.py`, `figures/fig4`)

- Discovery times are local (afternoon peak 14-17 h); `local_timezone` given. Converted to UTC for satellite matching.
- Detector codes changed 2001-05 (one-digit to two-digit). Grouped into Public, Lookout, Aircraft,
  Agency/coop staff, Automated/IR/satellite, Unknown. Unknown < 1%.

| Who discovered (share of known) | 1986-90 | 1996-00 | 2006-10 | 2016-19 |
|---|---|---|---|---|
| Public | 31.3% | 32.9% | 38.2% | 45.0% |
| Lookout | 27.2% | 22.4% | 19.5% | 13.6% |
| Aircraft | 13.5% | 13.4% | 12.7% | 9.7% |
| Agency/coop staff | 28.0% | 31.2% | 29.6% | 31.4% |
| Automated/IR/satellite | 0.1% | 0.1% | 0.1% | 0.3% |

- Lightning fires: public 16% to 31%, lookouts 40% to 26%. Human-caused: public ~50% to 56%.
- Only 16 fires in 34 years list "Satellite detection" as the discoverer.
- Ignition-to-discovery median: ~1 h human, ~4-6 h lightning, no clear trend. (Ignition is often an estimate.)
- Share >= 100 ac rose 3.0% to 5.5%; lightning fires >= 10 ac rose 6% to 12%. Fires are not ending smaller.
- Records per year fall from ~12k (late 1980s) to ~6k (late 2010s); 2016-19 has 39% missing ignition times. Treat late years carefully.
- Caution: fewer lookouts may reflect staffing cuts, not better public reporting. The data can't separate the two.

## 9. Federal lands in WFIGS (`scripts/wfigs_federal.py`)

Federal = landowner USFS, BLM, NPS, USFWS, BIA.
- ~10-13k fires/yr; WildCAD dominates (new version "wildcade" from 2023).
- Landowner is only filled for 51-64% of all WFIGS records before 2020 (100% after), so earlier panel membership is less certain.
- Defaults still present: 0.1 ac ~60-70%; 1.0 ac 43% in 2021; 0.01 ac creeping in (~8%) from 2022.
- Share discovered >= 10 ac ~5% flat (2021 artifact 2.6%). Share final >= 100 ac 5-8% flat.
- BLM: share discovered >= 10 ac fell from ~10% (2015-19) to ~5% (2021-26). Unexplained; check before believing.
- USFWS refuges ~20% (many in the Southeast and Alaska). California GACCs lowest (~1-2%).

### Which fires escape? (`figures/fig6`)
Escape = discovered < 10 ac, final >= 100 ac. n = 105,827; 3.86% escape.
- Discovery size: 1-10 ac 9.2%, 0.1-1 ac 4.5%, <= 0.1 ac 3.0%.
- Cause: lightning 5.9%, undetermined 3.4%, human 2.2%.
- Region: Alaska ~35% (policy of monitoring remote fires), Southern 5.5%, N. Rockies 4.8% ... Eastern 1.3%.
- Month: June 5.0%, Aug 4.6%, July 4.4%; Dec 1.6%. Night discoveries 2.9% vs day 4.0%.
- Fuel group recorded for only 21%; no sign it leaks the outcome.
- Gradient boosting with discovery-time facts only (no weather), train 2016-21 / test 2022-25:
  AUC 0.787; riskiest 10% hold 44% of escapes. Without Alaska: AUC 0.756, 36%. Discovery acres alone: AUC 0.58.

## 10. Satellite-first trend, every year (`scripts/satmatch.py`, `scripts/sat_trend.py`, `figures/fig5`)

Fires with final size >= 10 ac. Match radius 2 km (VIIRS) / 3 km (MODIS); window 48 h before to 72 h after discovery.
Placebo (coincidence) rates 0.2-3.8% for the main groups, higher in small subgroups. Pooled with 95% Wilson intervals (`outputs/sat_trend_pooled.txt`):

| Comparison | Satellite first | >6 h first |
|---|---|---|
| WFIGS all, all VIIRS, 2015-17 → 2023-25 | 32.1% → 40.1% | 12.9% → 11.7% |
| WFIGS all, S-NPP only, 2015-17 → 2023-25 | 32.1% → 34.7% | 12.9% → 11.0% |
| WFIGS federal, S-NPP only, 2015-17 → 2023-25 | 25.0% → 30.0% | 12.2% → 12.1% |
| Forest Service + MODIS, 2003-10 → 2011-19 | 29.9% (27.9-32.0) → 27.2% (25.2-29.2) | **7.5% (6.4-8.8) → 5.1% (4.3-6.2)** |
| Forest Service + MODIS 2003-19, found by lookout / public / aircraft | 20.6% / 31.6% / 23.6% | 3.6% / 3.8% / 8.4% |

Reading it:
- More satellites = satellite wins more often (raw +8 points, mostly NOAA-20).
- With a fixed satellite, official discovery did not get relatively faster 2015-2025 (if anything slightly slower on federal land; could be reporting changes).
- 2003-2019: fires the satellite saw more than 6 h before anyone reported them became rarer. Consistent with faster public reporting, not proof.
- NOAA-21 has no FIRMS country files yet (folder `viirs-jpss2` returned nothing).

## 11. Heat and detection physics

See `docs/how-satellites-detect-fire.md` and `scripts/fire_physics.py`. Key computed numbers:
flames (1000 K) are ~5,600x brighter than ground at 3.9 µm but only ~29x at 11 µm; a 100 m² fire in a
375 m pixel raises its 3.9 µm temperature by 45 K and its 11 µm temperature by 1.3 K.

## 12. James's ideas from 2026-11-05 and my take

- **Satellite detector for small fires:** Not a good core project. With public satellites the limit is
  physics and timing (2 passes/day; GOES pixels are 2 km). Feasible ML instead: (a) triage of new satellite
  fire pixels (new wildfire vs farm burn/known fire), trained by matching FIRMS to incidents; (b) escape-risk
  ranking at discovery. Either one supports operations.
- **Vulnerable places:** we can map where fires are both likely to escape and likely to be found late
  (high satellite-first share). Near-homes (WUI) needs an extra public layer (e.g., SILVIS WUI maps).
- **Supporting near-future satellites (NGFS, FireSat):** build a documented baseline of "who saw which fire
  when" for 2003-2025, plus an open matching package, so new systems can be scored on the same yardstick.

## Reproduce (part 2)

```bash
python scripts/wfigs_pull.py wfigs_wf.csv
python scripts/firestat_pull.py firestat.csv
python scripts/probe_history_sources.py
python scripts/firestat_explore.py firestat.csv
python scripts/wfigs_federal.py wfigs_wf.csv wfigs
bash scripts/get_firms.sh FIRMS_DIR   # downloads ~1 GB of public FIRMS files
python scripts/sat_trend.py wfigs_wf.csv firestat.csv FIRMS_DIR sat_trend.csv   # ~15 min
python scripts/sat_trend_pooled.py sat_trend.csv
python scripts/fire_physics.py
python scripts/make_figures2.py outputs wfigs_wf.csv figures
```

Extra package needed: scikit-learn.

## More sources

- FIRESTAT yearly metadata: https://data.fs.usda.gov/geodata/edw/edw_resources/meta/S_USA.Fire_Occurrence_FIRESTAT_YRLY.xml
- FIRESTAT service: https://apps.fs.usda.gov/arcx/rest/services/EDW/EDW_FireOccurrenceFIRESTAT_YRLY_01/MapServer/0
- InFORM Fire Occurrence: https://data-nifc.opendata.arcgis.com/datasets/nifc::inform-fire-occurrence-data-records/about
- CAL FIRE / Ontario / Alberta initial-attack literature: https://connectsci.au/wf/article/34/12/WF24160/266073/Assessing-the-suppression-difficulty-of-wildland ; https://www.publish.csiro.au/wf/fulltext/WF24104 ; https://pmc.ncbi.nlm.nih.gov/articles/PMC5761846/
