# Session: FIRESTAT "who discovered the fire" API pull and reliability audit

**TL;DR:** Confirmed `DiscoveryAcres` is mostly software defaults, pulled 329,480 USFS FIRESTAT records from the public ArcGIS API, and audited whether `fire_detector` is reliable enough to use.

- Date: 2026-11-29
- Who: AJ
- Tool: Antigravity

## What we asked

Confirm whether `DiscoveryAcres` is unreliable as an outcome, write a script to pull the Forest Service FIRESTAT "who discovered the fire" data from its API, and test whether `fire_detector` is a reliable variable.

## What we did

- Reviewed the Nov 5 WFIGS and FIRESTAT exploration outputs (`scratch/2026-11-05/`).
- Wrote `scratch/2026-11-29/scripts/pull_firestat.py` and downloaded `329,480` FIRESTAT records (`317,330` non-prescribed rows in 1986–2019) from the public USFS EDW ArcGIS REST API (no key required). Raw data stored locally in `scratch/2026-11-29/data/` (gitignored).
- Wrote and ran `scratch/2026-11-29/scripts/explore_fire_detector_reliability.py` to test missingness, the 2001–2005 code transition, free-text `discovered_by_descr` agreement, balanced-panel stability across `admin_unit`s, and construct validity.

## Key findings

- **Low missingness & strong construct validity:** Explicit blank/`98`/`99` codes are `< 0.6%` in nearly every year (1986–2019). `Lookout` (`82.9%` lightning) and `Aircraft` (`81.0%` lightning) match remote detection, while `Public_explicit` (`33.1%` lightning) and `0 - Others` (`31.0%` lightning) match public/roadside reporting.
- **Free-text cross-check (`n = 69,089` filled rows):** `1 - Agency Lookout` descriptions match real lookout names (`61.8%` lookout keywords, `0.2%` public). `0 - Others` (`n = 7,055`) mostly contains citizen/911 calls (`34.0%` public keywords, similar to `Public_explicit`'s `33.4%`), though `7.5%` match agency/patrol/dispatch terms and `2.8%` say unknown.
- **Gradual 1-digit to 2-digit shift:** 1-digit codes (`0`–`9`) were `99.5%–100%` of records through 2004; 2-digit codes (`10`–`80`) phased in slowly from `16.8%` (2005) to `62.8%` (2019), with state-level variation.
- **Not driven by unit dropouts:** In a balanced panel of `106` of `128` `admin_unit`s with >=10 fires in every 5-year block (`n = 305,160`), `Lookout` still falls from `27.2%` (1986–90) to `13.7%` (2016–19) and `Public (incl 0)` rises from `31.5%` to `44.8%`.
- **Main limits:** Records drop off after 2019 (`327` in 2020, `30` in 2021), USFS-only, and `fire_detector` cannot separate faster public reporting (e.g., cell phones) from fewer staffed lookouts.

## Not decided

No change to the project question, main dataset, or claims yet; keeping `0 - Others` grouped with Public vs separate should be noted as a sensitivity check if FIRESTAT is used.
