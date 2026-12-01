# Session: WFIGS Utah (2015–2024) API pull script and JSON snapshot

**TL;DR:** Added a documented standard-library Python script to pull Utah wildfire incidents (2015–2024) from the NIFC WFIGS API and saved the 11,419-record JSON output in `data/wfigs_utah_2015_2024/`.

- Date: 2026-12-01
- Who: AJ
- Tool: Antigravity

## What we asked

Inspect `data/DL_FIRE_SV-C2_858649/` (`NASA FIRMS INFO` + `fire_archive_SV-C2_858649.json`) and create a human-readable, well-documented script in a new subfolder under `data/` to pull matching WFIGS fire incident records for Utah covering 2015–2024, then run it and save the JSON output.

## What we did

- Read `data/DL_FIRE_SV-C2_858649/NASA FIRMS INFO` (Area of Interest: `Utah`, Start Date: `2015-01-01`, End Date: `2025-01-01`, Data Source: `SUOMI VIIRS C2`, Format: `json`).
- Created `data/wfigs_utah_2015_2024/pull_wfigs_utah.py` using only the Python standard library to query the public NIFC `WFIGS_Incident_Locations` ArcGIS FeatureServer API (`POOState = 'US-UT' AND IncidentTypeCategory = 'WF' AND FireDiscoveryDateTime >= DATE '2015-01-01' AND FireDiscoveryDateTime < DATE '2025-01-01'`), paginate in 2,000-record batches, convert epoch-millisecond date fields to ISO-8601 UTC strings, and include WGS84 `geometry_longitude` / `geometry_latitude`.
- Ran `pull_wfigs_utah.py` and saved `11,419` wildfire records (`41.27 MB`) to `data/wfigs_utah_2015_2024/wfigs_utah_2015_2024.json`.
