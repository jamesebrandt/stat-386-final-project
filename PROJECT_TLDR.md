# Project TLDR

**TL;DR:** Utah wildfires 2015–2024: we build "satellite fires" from NASA FIRMS heat pixels, match them to the official WFIGS records, and ask which fires satellites see and how early. Package, data, EDA and a draft app ([firelink.streamlit.app](https://firelink.streamlit.app/)) exist; the website and report are left (due Dec 16).

Last updated: 2026-12-13. Rules for changes and merging: `AGENTS.md`.
Group: James Brandt, AJ Lapicola, Jeremy Ng. Proposal: [Google Doc](https://docs.google.com/document/d/1_kJMSFQgjDgFPoTJYDHm54TkO1dlX2RLR9wVYBFjp7k/edit?tab=t.0) (group members only).
Nothing here is a group decision unless it says so.

## The question and scope

- **Scope (group decision 2026-12-03, after meeting Dr. Kerby):** Utah, 2015–2024, NIFC WFIGS incident records
  joined to NASA FIRMS active-fire detections. No raw imagery, no burned-area estimates.
  See [the decision](records/decisions/2026-12-03-scope-narrowing.md).
- **Working question on record (2026-10-29):** Are wildfires being discovered at smaller sizes over time, and how
  might detection technology relate? The analysis now measures *whether a satellite saw each fire* and
  *satellite lead time* (official discovery − first satellite detection). The group should reword the question
  to match (open question 1).
- **Prescribed burns (James, 2026-12-08):** main analysis uses wildfire records only; a with-prescribed-burns
  version is shown for comparison.

## How the join works (satellite-first, built 2026-12-08)

1. Clean WFIGS records (11,419 wildfires, 555 prescribed) and FIRMS pixels (112,154 inside Utah from S-NPP,
   NOAA-20, Terra, Aqua).
2. Chain vegetation-fire pixels into **satellite fires**: pixels within 1.5 km and 72 h of each other join up.
   The latest build gives 4,653 S-NPP satellite fires.
3. Match each satellite fire to the record it most likely belongs to: inside the mapped perimeter (+1 km), or
   within a radius that grows with final size (2 km minimum, 25 km cap), from 3 days before discovery to 1 day
   after the fire's end (out time, else containment). If several records qualify, the one discovered closest in time wins. A big fire can
   collect many satellite fires.
4. Label what's left over: recurring hot spot (same ~750 m cell lit on 8+ days across 3+ years, likely flares
   and industry), single pixel, or unmatched.

The group's first join (pixels within 2 km, 48 h before to 72 h after discovery) is kept as a comparison and
reproduces its 543 matches. Its lead-time sign was flipped in the old notebook; fixed.

## Key findings so far (exploratory)

1. **Size decides almost everything.** 65% of wildfire records end at ≤0.25 acres; satellites see ~1% of those.
   For 1,000+ acre fires: 72% (first join), 87% (satellite-first, S-NPP), 89% (all satellites).
2. **Satellites rarely beat people.** Median lead time −1.8 h (satellite after the report); the satellite is
   first for 19% of matched fires. Most fires are reported in the afternoon, after the ~2 pm pass. The satellite
   is first most often for fires reported 4–8 am (13 of 23).
3. **Overall match rate:** 4.8% (first join), 5.1% (satellite-first S-NPP), 6.4% (all satellites).
4. **Newer satellites help (2018–2024, fires 10+ ac):** seen 289 (S-NPP) → 346 (+NOAA-20) → 355 (+MODIS);
   median lead −2.5 h → −1.2 h. NOAA-21 is not in FIRMS' yearly files.
5. **Most satellite fires are not wildfire records.** Of 4,651 S-NPP satellite fires, 821 match a wildfire record;
   1,273 are recurring hot spots (Uinta Basin oil and gas, Wasatch Front; weak and mostly at night); 98 match
   prescribed-burn records (82 of 555 RX records seen, 15%).
6. **Big fires the first join missed (190 of 100+ ac):** 45 found by the satellite-first join, 38 seen only by
   NOAA-20 or MODIS, 19 contained before the next S-NPP pass, 23 cloudy at half or more of passes, 65 unexplained.
7. **One fire, many satellite fires:** Dollar Ridge (2018, 70,003 ac) splits into 10 satellite fires, all inside
   its perimeter.

Figures: `notebooks/02_satellite_fire_eda.ipynb` and `notebooks/figures/`.

## Known limitations

- `IncidentSize` is the **final** size, not the size when first reported. We do not analyze `DiscoveryAcres`
  (mostly software defaults; see [the Nov 5 data check](records/sessions/2026-11-05-data-check-and-nasa-brainstorm.md)).
- 342 wildfire records have perimeters. Fires without one use the radius over their whole active period, which can pull in
  nearby fires (East Fork 2020 collected 48 pieces this way; plausible but unchecked).
- Recurring hot spots are "likely" flares or industry; no site was checked.
- NASA POWER weather is a coarse grid; cloud results are rough.
- Polar satellites pass ~2x a day each, so small, quickly contained fires are mostly invisible by design.

## Open questions for the group

1. Reword the working question to match what we measure (seen or not, lead time)? Needs group agreement.
2. Main join: satellite-first S-NPP only (same satellite all 10 years) or all satellites? The app and notebooks
   default to S-NPP only.
3. What goes in the report vs. the app (e.g. the big-unmatched-fires weather check)?
4. Division of work through Dec 16.

## Next steps

- [ ] Group review of the satellite-first join, findings and draft app.
- [x] Deployed the app on Streamlit Community Cloud: <https://firelink.streamlit.app/> (from `main`,
      `app/streamlit_app.py`; redeploys on each merge to `main`).
- [ ] Make the app public (on the app: **Share** → **Make this app public**). Apps from a private repo start
      private, so graders can't open it yet. Community Cloud allows only one private app per workspace.
- [ ] GitHub Pages site (Quarto): outlines created in `website/` and pushed to `gh-pages` (`https://jamesebrandt.github.io/stat-386-final-project/`); still need to fill in technical report, package docs, executed tutorial, and have James enable Pages / repo visibility in GitHub Settings.
- [ ] Rewrite `README.md` (install, reproduce, links). Not yet: waiting on the site.
- [ ] Spot-check matches: perimeter-less fires with many pieces, recurring hot spots, a sample of unmatched big fires.
- [ ] Fresh-environment check: `uv sync`, `uv run firelink-build --output-dir data/processed`, `uv run pytest`.
- [ ] Verify package distribution includes bundled FIRMS JSON; tutorial build requests live WFIGS/perimeters and returns DataFrames; optional output folder reloads with `load_processed()`.
- [ ] **Dec 16:** submit the website URL.

## Where things are

| Path | What |
|---|---|
| `src/firelink/` | The package: bundled FIRMS JSON; `acquire` (WFIGS/perimeter requests), `clean`, `events` (satellite fires), `match`, `analyze`, `build` (in-memory pipeline, optional output folder), `data` (load saved tables), `plots`, `geo` |
| `tests/` | `uv run pytest` (16 tests on small synthetic data) |
| `data/README.md` | Data dictionary, sources, how to rebuild |
| `data/raw/firms_snpp_utah_archive/` | FIRMS S-NPP archive for Utah (committed) |
| `data/raw/downloads/` | Legacy local source downloads (gitignored); package builds now request WFIGS/perimeters in memory |
| `data/processed/` | Clean tables the notebooks and app read (committed; latest build has 11,419 incidents, 56,261 detections, 4,653 satellite fires, 587 matched incidents) |
| `notebooks/01_point_join_eda.ipynb` | The group's first point join, sign bug fixed |
| `notebooks/02_satellite_fire_eda.ipynb` | EDA of the satellite-first join; figures in `notebooks/figures/` |
| `app/streamlit_app.py` | Draft app, live at <https://firelink.streamlit.app/>. Locally: `uv sync --extra app`, then `uv run streamlit run app/streamlit_app.py`; reads committed `data/processed/` tables |
| `app/requirements.txt` | Dependencies Streamlit Community Cloud installs for the hosted app |
| `website/` | Quarto GitHub Pages site outlines (`_quarto.yml`, `index`, `report`, `tutorial`, `reference`); rendered site pushed to `gh-pages` |
| `docs/` | Assignment (PDF + text), proposal PDF, satellite-detection explainer |
| `records/` | Decisions, sessions, dead ends (for the technical report) |
| `scratch/<date>/` | Exploration (empty now; old folders deleted 2026-12-08, still in git history) |
