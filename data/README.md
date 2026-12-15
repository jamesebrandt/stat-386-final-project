# Data

Scope: Utah, 2015–2024. The committed FIRMS archive was added on 2026-12-01. WFIGS incidents and perimeters were requested live for the 2026-12-13 rebuild; later rebuilds may return updated records.

## Rebuild

```python
import firelink as fl
tables = fl.build()
```

The FIRMS JSON is included in the installed package. `build()` requests WFIGS wildfire records and fire
perimeters, returns a dictionary of DataFrames plus GeoJSON, and does not save files by default. To save
Parquet tables and the perimeter GeoJSON, pass a destination such as `fl.build(output_dir="results")`.
The CLI equivalent is `uv run firelink-build --output-dir results`.

## Folders

| Path | In git? | What |
|---|---|---|
| `raw/firms_snpp_utah_archive/` | yes | Original NASA FIRMS S-NPP VIIRS archive for Utah, 2015–2024. |
| `src/firelink/data/fire_archive_SV-C2_858649.json` | yes | Package copy of the FIRMS archive, included in built distributions. |
| `processed/` | yes | Project's saved analysis tables used by the app and notebooks; a package user's build does not write here automatically. |

The raw archive and prepared tables are available in the repository's [`data/` folder](https://github.com/jamesebrandt/stat-386-final-project/tree/main/data); the table files are in [`data/processed/`](https://github.com/jamesebrandt/stat-386-final-project/tree/main/data/processed). The raw FIRMS archive is also duplicated under `src/firelink/data/` so an installed package can build without a separate satellite-data download.

## Sources

| Source | What we use and acquisition | Link |
|---|---|---|
| NIFC WFIGS Incident Locations | Utah wildfire (`WF`) records with discovery dates from 2015-01-01 through 2024-12-31; requested by `firelink` during each build. Latest committed-table rebuild: 2026-12-13. | [FeatureServer](https://services3.arcgis.com/T4QMspbfLg3qTGWY/arcgis/rest/services/WFIGS_Incident_Locations/FeatureServer/0) |
| NIFC InterAgency Fire Perimeter History | Mapped perimeters for the study years, linked to incidents by IRWIN ID; requested by `firelink` during each build. Latest committed-table rebuild: 2026-12-13. | [FeatureServer](https://services3.arcgis.com/T4QMspbfLg3qTGWY/arcgis/rest/services/InterAgencyFirePerimeterHistory_All_Years_View/FeatureServer/0) |
| NASA FIRMS | Suomi NPP VIIRS 375 m standard Collection 2 archive, requested for Utah from 2015-01-01 through 2025-01-01 (end date excluded), JSON format; downloaded and added to the repository on 2026-12-01. | [FIRMS download tool](https://firms.modaps.eosdis.nasa.gov/download/) |

The sources are publicly accessible without an API key in this workflow. The following citations identify the datasets used in this repository; the WFIGS and perimeter services are live and may change after the recorded retrieval date.

## Source citations

- National Interagency Fire Center (NIFC). *WFIGS Incident Locations*, FeatureServer layer 0. Utah wildfire incident records retrieved 2026-12-13. [Dataset service](https://services3.arcgis.com/T4QMspbfLg3qTGWY/arcgis/rest/services/WFIGS_Incident_Locations/FeatureServer/0).
- National Interagency Fire Center (NIFC). *InterAgency Fire Perimeter History*, FeatureServer layer 0. Utah fire perimeters retrieved 2026-12-13. [Dataset service](https://services3.arcgis.com/T4QMspbfLg3qTGWY/arcgis/rest/services/InterAgencyFirePerimeterHistory_All_Years_View/FeatureServer/0).
- NASA Fire Information for Resource Management System (FIRMS). *Suomi NPP VIIRS 375 m Active Fire/Hotspot Data, Collection 2, standard archive*, request 858649; Utah; 2015-01-01 through 2025-01-01 (end date excluded); JSON download added 2026-12-01. [FIRMS archive download tool](https://firms.modaps.eosdis.nasa.gov/download/).

## Curation and coverage

- WFIGS requests use Utah (`US-UT`), wildfire category (`WF`), and a discovery-date interval with an exclusive end of 2025-01-01. Cleaning drops records without coordinates or a discovery time and keeps the first record for each duplicate IRWIN ID. The resulting table contains 11,419 records.
- The FIRMS request is already limited to Utah. Cleaning standardizes timestamps to UTC, derives local time fields in `America/Denver`, and retains the selected local years 2015–2024. The source archive has 56,263 rows; the prepared `detections.parquet` has 56,261 because the build filters to those local years. These counts refer to rows, not confirmed fires.
- `IncidentSize` is final reported acreage; it is not fire size at first report. `DiscoveryAcres` is retained in the incident table but not used in the analysis because it often contains software defaults.
- A detection is a satellite pixel, an incident is a WFIGS record, and a satellite fire is a group of vegetation-fire pixels linked within 1.5 km and 72 hours. See the [package code](../src/firelink/) and [technical report](https://jamesebrandt.github.io/stat-386-final-project/report.html) for full cleaning, matching, limitations, and interpretation.

The analysis uses public incident and thermal-detection data and does not include personal information. Matches and recurring-hot-spot labels are rule-based interpretations; they are not field verification.
S-NPP observes Utah only during satellite overpasses, roughly twice daily, so small or short-lived fires may not be observed. An unmatched record does not establish that no satellite detected the fire.

## Processed tables (`data/processed/`)

Load them all with `firelink.load_processed()`. Times are UTC unless the column name says local
(America/Denver). Sign convention: **`sat_lead_hours` = official discovery − first satellite
detection**, so positive means the satellite saw the fire first.

### `incidents.parquet` — one row per WFIGS wildfire record (11,419)

| Column | Meaning |
|---|---|
| `incident_id` | IRWIN ID, as WFIGS gives it (in braces) |
| `name`, `type_category` | Incident name; records are wildfires (`WF`) |
| `discovery_utc`, `containment_utc`, `out_utc` | Reported times |
| `active_end_utc`, `active_days` | Fire-out time, else containment, else discovery + 1 day; and its length |
| `final_acres` | Final reported size (`IncidentSize`). Not the size when first reported. |
| `discovery_acres` | Size when first reported. Often a software default; we do not analyze it. |
| `size_class` | Bins of `final_acres`: ≤0.25, 0.25–1, 1–10, 10–100, 100–1,000, 1,000+ ac (missing for 95 wildfires) |
| `cause`, `landowner_kind`, `landowner_category`, `protecting_agency`, `county` | As reported |
| `lat`, `lon` | Reported point of origin |
| `discovery_local_hour`, `month`, `year` | From `discovery_utc` in local time |

### `detections.parquet` — one row per S-NPP satellite pixel in the selected Utah years (56,261 in the latest build; the bundled archive has 56,263 records)

| Column | Meaning |
|---|---|
| `detection_id` | Row id |
| `lat`, `lon`, `acq_utc` | Pixel center and overpass time |
| `satellite`, `instrument` | S-NPP (VIIRS, nominal 375 m) |
| `pixel_km`, `scan`, `track` | Nominal and actual pixel size (km) |
| `confidence_class` | low / nominal / high |
| `frp` | Fire radiative power (MW): how much heat the pixel gives off |
| `brightness_k` | Brightness temperature (K) |
| `daynight` | `D` or `N` |
| `type`, `firms_type` | FIRMS flag: 0 vegetation fire, 2 static land source (e.g. gas flare), 3 offshore |
| `acq_local_hour`, `month`, `year` | Local time parts |
| `sat_fire_snpp` | Which S-NPP satellite fire the pixel belongs to; blank if not used |
| `recurring_cell` | True if the pixel sits in a recurring hot-spot cell (see `hotspot_cells`) |

### `sat_fires_snpp.parquet` — one row per S-NPP satellite fire

A satellite fire is a group of vegetation-fire pixels (`type` 0) chained together when each is
within 1.5 km and 72 hours of another.

| Column | Meaning |
|---|---|
| `sat_fire_id` | Id, numbered by start time |
| `start_utc`, `end_utc`, `duration_h` | First and last pixel |
| `n_detections`, `n_overpasses` | Pixels and distinct overpasses |
| `frp_sum`, `frp_max`, `frp_first` | Heat totals; `frp_first` is from the first overpass only |
| `n_pixels_first`, `lat_first`, `lon_first`, `daynight_first`, `first_satellite` | First overpass details |
| `lat`, `lon`, `extent_km` | Center and largest pixel-to-pixel distance |
| `any_high_conf`, `all_low_conf` | Confidence summaries |
| `satellites` | Satellite that saw it (S-NPP) |
| `start_local_hour`, `month`, `year` | Local time parts |
| `incident_id` | WFIGS wildfire it was assigned to, if any |
| `label` | wildfire record / recurring hot spot / single pixel / unmatched |

### `incident_matches.parquet` — one row per wildfire record (11,419)

| `scenario` | What |
|---|---|
| `snpp` | Satellite-first join, S-NPP |

Columns: `incident_id`, `matched`, `n_sat_fires`, `first_detection_utc`, `sat_lead_hours`,
`first_satellite`, `frp_first`, `n_pixels_first`, `daynight_first`, `n_detections`, `frp_max`,
`nearest_km`, `via` (`perimeter` or `radius`), and `first_snpp_utc`.

### `links_snpp.parquet`

Every candidate pair of record and satellite fire: `incident_id`, `sat_fire_id`, `dist_km`, `via`,
`gap_hours` (satellite fire start − discovery; negative = it started before discovery), and `assigned` (the pair kept: each satellite fire
goes to the candidate closest in time).

### `hotspot_cells.parquet` — ~750 m grid cells with any pixel

`n_detections`, `n_days`, `n_years`, `first_year`, `last_year`, `lat`, `lon`, `frp_median`,
`static_flag_share` (share of pixels FIRMS flagged as static), and `recurring` (8+ days across
3+ years).

### `perimeters_ut.geojson` — 367 final perimeters

Properties: `IRWINID`, `INCIDENT`, `GIS_ACRES`, `FIRE_YEAR_INT`, `DATE_CUR`, `UNQE_FIRE_ID`,
`FEATURE_CA`, `SOURCE`. Simplified to about 50 m.
