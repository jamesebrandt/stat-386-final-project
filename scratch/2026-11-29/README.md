# Scratch: FIRESTAT `fire_detector` reliability audit (2026-11-29)

**TL;DR:** Pulled 329,480 USFS FIRESTAT records from the public ArcGIS API and audited `fire_detector`; it is usable and consistent across balanced units (1986–2019), but requires handling a slow 2005–2019 1-digit to 2-digit code transition (`0 - Others`) and cannot separate public reporting growth from lookout staffing cuts.

## Scripts and outputs

- `scripts/pull_firestat.py`: Downloads all records (`329,480` rows x `30` cols) from the public USFS EDW ArcGIS REST API (`EDW_FireOccurrenceFIRESTAT_YRLY_01/MapServer/0/query`), no key required.
- `scripts/explore_fire_detector_reliability.py`: Audits missingness, 1-digit vs 2-digit code transition, free-text `discovered_by_descr` cross-checks, balanced-panel `admin_unit` stability, and construct validity (cause, time of day, size).
- `outputs/firestat_reliability.txt`: Full text output of the audit.
- `outputs/firestat_yearly_coding_audit.csv`, `outputs/firestat_detector_vs_descr.csv`, `outputs/firestat_construct_validity.csv`: Summary tables.

## Reproduce

```bash
uv run --python 3.12 --with pandas --with requests python scratch/2026-11-29/scripts/pull_firestat.py scratch/2026-11-29/data/firestat.csv
uv run --python 3.12 --with pandas python scratch/2026-11-29/scripts/explore_fire_detector_reliability.py scratch/2026-11-29/data/firestat.csv scratch/2026-11-29/outputs
```
