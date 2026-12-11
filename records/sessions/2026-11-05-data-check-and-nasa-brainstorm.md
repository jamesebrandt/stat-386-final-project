# Session: Check the incident data and brainstorm NASA satellite ideas

- Date: 2026-11-05
- Who: James
- Tool: Claude Code (cloud session)

## What we asked

Review the repo, judge the potential of the planned data, explore reading NASA satellite
data, and brainstorm what it could tell us about catching wildfires earlier. James allowed
a dated scratch folder for anything useful.

## What we did

- Pulled all WFIGS wildfire records (392k, 2014-2026) and checked `DiscoveryAcres` by year.
- Tested access: FIRMS annual US files are public with no key; FIRMS API needs a free key;
  NOAA GOES fire product is public on AWS.
- Matched WFIGS incidents to FIRMS VIIRS detections for 2016, 2019, 2023 as a proof of concept,
  with a placebo (dates shifted 30 days) to estimate coincidental matches.
- Researched current detection tech (NGFS, FireSat, ALERTCalifornia, FIRMS ultra real-time, DL spread models).
- Wrote everything to `scratch/2026-11-05/` (README, scripts, outputs, figures). Raw data not committed.

## Findings that matter for the proposal

- `DiscoveryAcres` is dominated by software defaults: 0.1 ac is 45% of values; CA dispatch systems
  record 0.01 ac (92% of CA fires 2023-25); WildCAD recorded 1.0 ac for 45% of federal fires in 2021.
- Records per year double 2015-2025 as agencies join, so a naive national trend would be an artifact.
- In a federal-only panel the share first reported at >=10 ac is flat (~6-7%), 2016-2026. Exploratory.
- Satellites rarely see fires that stay small (3% match for <=1 ac vs 54-58% for >100 ac).
- For matched fires >=10 ac in 2023, the satellite saw heat before official discovery in 41% (two satellites)
  or 33% (S-NPP only). Adding satellites changes this, so year comparisons must hold the satellite fixed.

## Dead ends

- A national discovery-size trend from WFIGS is not usable as is (software defaults, changing coverage).
- FIRMS API without a `MAP_KEY` returns "Invalid MAP_KEY"; the public annual files avoid this.
- NOAA-20 FIRMS files live under `viirs-jpss1`, not `viirs-noaa20`.

## Not decided

No change to the question, data, or claims. The group needs to decide whether to keep
`DiscoveryAcres` as the outcome or add satellite-based measures (see scratch README section 5).
