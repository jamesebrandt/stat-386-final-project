# Session: Pre-2014 data, federal lands, satellite trend, and project TLDR

- Date: 2026-11-05 (second part)
- Who: James
- Tool: Claude Code (cloud session)

## What James asked / direction he gave

Thinking out loud, not group decisions yet:
- Is there data before 2014, to see the effect of cell phones?
- Look more closely at fires on federal lands.
- Could we build a satellite detector for small fires or fires in vulnerable places?
- Is there a pattern in which fires become large, so we can focus there?
- Show raw technology trends, not only fixed-satellite comparisons.
- How could we support the coming satellite detection systems?
- Keep notes, a heat/detection explainer, and a top-level TLDR with open questions and next steps.

## What we did

- Found Forest Service FIRESTAT (1986-2019, 329k fires) with who-discovered-it and ignition/discovery times. InFORM's public discovery acres are empty. FPA FOD service was down.
- Grouped FIRESTAT detector codes across the 2001-05 code change and tracked shares by year.
- Federal-lands panel in WFIGS: quality, trends, escape rates (<10 ac to >=100 ac), and a gradient-boosting escape model with a time split.
- Matched incidents to FIRMS for every year: WFIGS 2015-2025 (all VIIRS vs S-NPP only vs MODIS) and FIRESTAT 2003-2019 vs MODIS. Pooled with 95% intervals.
- Wrote `docs/how-satellites-detect-fire.md`, `PROJECT_TLDR.md`, part 2 of `scratch/2026-11-05/README.md`, figures 4-6. Added a pointer to the TLDR in `README.md`.

## Key findings

- Forest Service fires: public reports 31% to 45%, lookouts 27% to 14% (1986-90 to 2016-19). Fires >= 100 ac rose 3% to 5.5%.
- Satellite first (fires >= 10 ac): raw all-VIIRS 32% to 40% (2015-17 to 2023-25), S-NPP only 32% to 35%. USFS vs MODIS: >6 h satellite lead fell 7.5% to 5.1% (2003-10 vs 2011-19).
- Escape rate 3.9%; lightning 5.9% vs human 2.2%; Alaska ~35%. Model AUC 0.79 (0.76 without Alaska), no weather.

## Dead ends

- InFORM public `DiscoveryAcres` is empty in every year checked.
- FPA FOD EDW map service returned "not started"; NOAA-21 has no FIRMS country files.
- Pandas 3 stores text as `str`, not `object`; a dtype check had to change.

## Recommendations given (not decided)

- Don't make a new small-fire image detector the core; the limit is satellite timing and physics. Consider alert triage or escape-risk ML instead.
- Candidate core: satellite detection "report card" + who-finds-fires history + where detection matters most.
