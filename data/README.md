# Data

**TL;DR:** `raw/` holds what we download, `processed/` holds the cleaned and joined tables the notebooks and app read; rebuild everything with `uv run firelink-build`.

Scope: Utah, 2015–2024. Sources were accessed on 2026-12-08 unless noted.

## Rebuild

```bash
uv sync
```

```bash
uv run firelink-build
```

That downloads anything missing into `data/raw/downloads/` (about 45 MB, not committed), then writes
`data/processed/` in about 15 seconds. Add `--weather` to also pull NASA POWER cloud cover for fires
of 100+ acres (slow: one request per fire). Use `--no-download` to only process files already on disk.

## Folders

| Path | In git? | What |
|---|---|---|
| `raw/firms_snpp_utah_archive/` | yes | NASA FIRMS S-NPP VIIRS archive for Utah, 2015–2024 (56,263 pixels). Downloaded from FIRMS by AJ (added 2026-12-01); see its README. This is the S-NPP source for the build. |
| `raw/downloads/` | no | Everything `firelink-build` downloads: WFIGS records, NOAA-20 and MODIS pixels, perimeters. |
| `processed/` | yes (7.7 MB) | Clean tables written by `firelink-build`. Committed so the app and notebooks run without downloading. |

## Sources

| Source | What we use | Link |
|---|---|---|
| NIFC WFIGS Incident Locations | Utah wildfire (`WF`) and prescribed fire (`RX`) records, 2015–2024 | [FeatureServer](https://services3.arcgis.com/T4QMspbfLg3qTGWY/arcgis/rest/services/WFIGS_Incident_Locations/FeatureServer/0) |
| NIFC InterAgency Fire Perimeter History | Final mapped perimeters, linked to WFIGS by IRWIN ID | [FeatureServer](https://services3.arcgis.com/T4QMspbfLg3qTGWY/arcgis/rest/services/InterAgencyFirePerimeterHistory_All_Years_View/FeatureServer/0) |
| NASA FIRMS | Active-fire pixels: VIIRS S-NPP (archive above), VIIRS NOAA-20 (2018+) and MODIS Terra/Aqua, from the yearly country files | [firms.modaps.eosdis.nasa.gov](https://firms.modaps.eosdis.nasa.gov/) |
| NASA POWER | Hourly cloud amount, wind, humidity at each big fire's origin (optional) | [power.larc.nasa.gov](https://power.larc.nasa.gov/) |

All four are public US government data with no key needed. To do: copy each provider's preferred
citation text into the report.

## Processed tables (`data/processed/`)

Load them all with `firelink.load_processed()`. Times are UTC unless the column name says local
(America/Denver). Sign convention: **`sat_lead_hours` = official discovery − first satellite
detection**, so positive means the satellite saw the fire first.

### `incidents.parquet` — one row per WFIGS record (11,974: 11,419 wildfires, 555 prescribed)

| Column | Meaning |
|---|---|
| `incident_id` | IRWIN ID, as WFIGS gives it (in braces) |
| `name`, `type_category` | Incident name; `WF` wildfire or `RX` prescribed fire |
| `discovery_utc`, `containment_utc`, `out_utc` | Reported times |
| `active_end_utc`, `active_days` | Fire-out time, else containment, else discovery + 1 day; and its length |
| `final_acres` | Final reported size (`IncidentSize`). Not the size when first reported. |
| `discovery_acres` | Size when first reported. Often a software default; we do not analyze it. |
| `size_class` | Bins of `final_acres`: ≤0.25, 0.25–1, 1–10, 10–100, 100–1,000, 1,000+ ac (missing for 95 wildfires) |
| `cause`, `landowner_kind`, `landowner_category`, `protecting_agency`, `county` | As reported |
| `lat`, `lon` | Reported point of origin |
| `discovery_local_hour`, `month`, `year` | From `discovery_utc` in local time |

### `detections.parquet` — one row per satellite pixel inside Utah (112,154)

| Column | Meaning |
|---|---|
| `detection_id` | Row id |
| `lat`, `lon`, `acq_utc` | Pixel center and overpass time |
| `satellite`, `instrument` | S-NPP, NOAA-20 (VIIRS, 375 m); Terra, Aqua (MODIS, 1 km) |
| `pixel_km`, `scan`, `track` | Nominal and actual pixel size (km) |
| `confidence_class` | low / nominal / high (MODIS 0–100 is binned at 30 and 80) |
| `frp` | Fire radiative power (MW): how much heat the pixel gives off |
| `brightness_k` | Brightness temperature (K) |
| `daynight` | `D` or `N` |
| `type`, `firms_type` | FIRMS flag: 0 vegetation fire, 2 static land source (e.g. gas flare), 3 offshore |
| `acq_local_hour`, `month`, `year` | Local time parts |
| `sat_fire_snpp`, `sat_fire_multi` | Which satellite fire the pixel belongs to (S-NPP-only and all-satellite versions; blank if not used) |
| `recurring_cell` | True if the pixel sits in a recurring hot-spot cell (see `hotspot_cells`) |

### `sat_fires_snpp.parquet` and `sat_fires_multi.parquet` — one row per satellite fire

A satellite fire is a group of vegetation-fire pixels (`type` 0) chained together when each is
within 1.5 km (S-NPP) or 2 km (all satellites) and 72 hours of another.

| Column | Meaning |
|---|---|
| `sat_fire_id` | Id, numbered by start time |
| `start_utc`, `end_utc`, `duration_h` | First and last pixel |
| `n_detections`, `n_overpasses` | Pixels and distinct overpasses |
| `frp_sum`, `frp_max`, `frp_first` | Heat totals; `frp_first` is from the first overpass only |
| `n_pixels_first`, `lat_first`, `lon_first`, `daynight_first`, `first_satellite` | First overpass details |
| `lat`, `lon`, `extent_km` | Center and largest pixel-to-pixel distance |
| `any_high_conf`, `all_low_conf` | Confidence summaries |
| `satellites` | Which satellites saw it |
| `start_local_hour`, `month`, `year` | Local time parts |
| `incident_id` | WFIGS wildfire it was assigned to, if any |
| `label` | wildfire record / recurring hot spot / single pixel / unmatched |
| `label_with_rx` | Same, but also matching prescribed-burn records (S-NPP only) |

### `incident_matches.parquet` — one row per record per join scenario (long format)

| `scenario` | What |
|---|---|
| `point_2km_snpp` | The group's first join: pixels within 2 km, 48 h before to 72 h after discovery (S-NPP, low confidence dropped). Gives 543 matches. |
| `fixed_2km_snpp` | Satellite-first join with a fixed 2 km radius and no perimeters |
| `snpp` | Satellite-first join, S-NPP (default for analysis) |
| `snpp_with_rx` | Same, matching prescribed burns too |
| `multi` | Satellite-first join, all satellites |

Columns: `incident_id`, `matched`, `n_sat_fires`, `first_detection_utc`, `sat_lead_hours`,
`first_satellite`, `frp_first`, `n_pixels_first`, `daynight_first`, `n_detections`, `frp_max`,
`nearest_km`, `via` (`perimeter` or `radius`), and `first_snpp_utc`, `first_noaa20_utc`,
`first_terra_utc`, `first_aqua_utc`.

### `links_snpp.parquet`, `links_snpp_with_rx.parquet`, `links_multi.parquet`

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

### `weather_fires_100ac.parquet` — optional, fires of 100+ acres (from `--weather`)

`incident_id`, `cloud_mean` (%), `cloudy_pass_share` (share of S-NPP passes in the first 3 days
with cloud above 80%), `n_passes`, `wind_max` (m/s), `rh_min` (%). NASA POWER is a coarse grid
(tens of kilometers per cell), so treat this as a rough guide.
