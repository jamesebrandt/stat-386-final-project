# Project TLDR

**TL;DR:** Utah wildfires 2015–2024: we build "satellite fires" from NASA FIRMS S-NPP heat pixels, match them to the official WFIGS wildfire records, and ask which fires the satellite sees and how early. Package, data, EDA and the app ([firelink.streamlit.app](https://firelink.streamlit.app/)) exist; the report, tutorial and final site are being finished (due Dec 16).

Last updated: 2026-12-14. Rules for changes and merging: `AGENTS.md`.
Group: James Brandt, AJ Lapicola, Jeremy Ng. Proposal: [Google Doc](https://docs.google.com/document/d/1_kJMSFQgjDgFPoTJYDHm54TkO1dlX2RLR9wVYBFjp7k/edit?tab=t.0) (group members only).
Nothing here is a group decision unless it says so.

## The question and scope

- **Scope (group decision 2026-12-03, after meeting Dr. Kerby):** Utah, 2015–2024, NIFC WFIGS incident records
  joined to NASA FIRMS active-fire detections. No raw imagery, no burned-area estimates.
  See [the decision](records/decisions/2026-12-03-scope-narrowing.md).
- **Simplified analysis (group decision 2026-12-12, AJ):** wildfire records only, S-NPP only (the one satellite
  with all 10 years), satellite-first join only. Weather, prescribed burns, the original point join and the newer
  satellites (NOAA-20, MODIS) were dropped. See [the session note](records/sessions/2026-12-12-package-simplification.md).
- **Working question on record (2026-10-29):** Are wildfires being discovered at smaller sizes over time, and how
  might detection technology relate? The analysis measures *whether the satellite saw each fire* and
  *satellite lead time* (official discovery − first satellite detection). The group should reword the question
  to match (open question 1).

## How the join works (satellite-first)

1. Clean WFIGS wildfire records (11,419) and FIRMS S-NPP pixels inside Utah (56,261).
2. Chain vegetation-fire pixels into **satellite fires**: pixels within 1.5 km and 72 h of each other join up.
   This gives 4,653 satellite fires.
3. Match each satellite fire to the record it most likely belongs to: inside the mapped perimeter (+1 km), or
   within a radius that grows with final size (2 km minimum, 25 km cap), from 3 days before discovery to 1 day
   after the fire's end (out time, else containment). If several records qualify, the one discovered closest in
   time wins. A big fire can collect many satellite fires.
4. Label what's left over: recurring hot spot (same ~750 m cell lit on 8+ days across 3+ years, likely flares
   and industry), single pixel, or unmatched.

## Key findings (exploratory; numbers from the committed `data/processed/` tables, 2026-12-14)

1. **Size decides almost everything.** 64.5% of wildfire records end at ≤0.25 acres; the satellite sees 0.5% of
   those. It sees 23% of 10–100 ac fires, 55% of 100–1,000 ac fires and 87% of 1,000+ ac fires.
2. **Overall match rate:** 587 of 11,419 wildfire records (5.1%); 171 matched by perimeter, 416 by radius.
3. **The satellite rarely beats people.** Median lead time −1.8 h (satellite after the report; middle half
   −10.5 h to −0.2 h). The satellite is first for 18.6% of matched fires.
4. **Most satellite fires are not wildfire records.** Of 4,653 satellite fires, 821 match a wildfire record,
   1,189 are recurring hot spots (Uinta Basin oil and gas, Wasatch Front), 1,421 are single unmatched pixels and
   1,222 are other unmatched.
5. **Big fires the satellite missed:** 151 of 438 wildfire records of 100+ ac have no matched satellite fire.
6. **One fire, many satellite fires:** Dollar Ridge (2018, 70,003 ac) collects 10 satellite fires, all inside its
   perimeter.

Figures: `notebooks/02_satellite_fire_eda.ipynb` and `notebooks/figures/`.

## Known limitations

- `IncidentSize` is the **final** size, not the size when first reported. We do not analyze `DiscoveryAcres`
  (mostly software defaults; see [the Nov 5 data check](records/sessions/2026-11-05-data-check-and-nasa-brainstorm.md)).
- 342 wildfire records have perimeters. Fires without one use the radius over their whole active period, which can
  pull in nearby fires (East Fork 2020 collected 48 pieces this way; plausible but unchecked).
- Recurring hot spots are "likely" flares or industry; no site was checked.
- S-NPP passes ~2x a day, so small, quickly contained fires are mostly invisible by design.
- WFIGS and perimeters are requested live at build time, so a rebuild can differ slightly from the committed tables.

## Open questions for the group

1. Reword the working question to match what we measure (seen or not, lead time)? Needs group agreement.
2. Division of the last work through Dec 16 (see next steps).

## Next steps

- [x] App on Streamlit Community Cloud: <https://firelink.streamlit.app/> (from `main`, `app/streamlit_app.py`;
      redeploys on each merge to `main`).
- [x] App made public (2026-12-14, James); loads signed out with current numbers. It sleeps when idle, so open
      it once shortly before grading.
- [x] App V2 (2026-12-14, James with Claude): four story tabs (The short answer · When it helps · Explore a fire ·
      About the data), two sidebar filters, the "Ember" theme in `.streamlit/config.toml`, notebook charts redrawn in
      Altair. Design: `records/decisions/2026-12-14-app-v2-design.md`.
- [x] GitHub Pages turned on (2026-12-14): source `gh-pages` branch, `/ (root)`, at
      <https://jamesebrandt.github.io/stat-386-final-project/>. The branch still holds the Dec 11 outline build.
- [ ] Technical report (Jeremy, branch `write-technical-report`): update counts to the Dec 13 rebuild, fill in
      references and the contribution/AI section, merge.
- [ ] Package reference and executed tutorial (AJ), then re-render the site and publish it to `gh-pages`.
- [ ] Fresh-environment check: `uv sync` and `uv run pytest` passed in a new worktree on 2026-12-14 (19 tests);
      `uv run firelink-build` (needs internet) and the tutorial walkthrough are still to do.
- [ ] Spot-check matches: perimeter-less fires with many pieces, recurring hot spots, a sample of unmatched big fires.
- [ ] Tag the final release after the report merges (v0.1.0 predates it).
- [ ] **Dec 16:** click every link on the live site, then submit the website URL.

## Where things are

| Path | What |
|---|---|
| `src/firelink/` | The package: bundled FIRMS JSON; `acquire` (WFIGS/perimeter requests), `clean`, `events` (satellite fires), `match`, `analyze`, `build` (in-memory pipeline, optional output folder), `data` (load saved tables), `plots`, `geo` |
| `tests/` | `uv run pytest` (30 tests: package and mocked build/save workflow tests, plus headless app tests in `tests/test_app.py`, skipped without the `app` extra) |
| `data/README.md` | Data dictionary, sources, how to rebuild |
| `data/raw/firms_snpp_utah_archive/` | FIRMS S-NPP archive for Utah (committed; same file the package bundles) |
| `data/processed/` | Clean tables the notebook and app read (committed) |
| `notebooks/02_satellite_fire_eda.ipynb` | EDA of the satellite-first join; figures in `notebooks/figures/` |
| `.streamlit/config.toml` | The app's theme (cream page, navy = satellite, ember = fires and reports) |
| `app/streamlit_app.py` | The app, live at <https://firelink.streamlit.app/>. Locally: `uv sync --extra app`, then `uv run streamlit run app/streamlit_app.py`; reads committed `data/processed/` tables |
| `app/requirements.txt` | Dependencies Streamlit Community Cloud installs for the hosted app |
| `website/` | Quarto site sources (`_quarto.yml`, `index`, `report`, `tutorial`, `reference`); rendered site goes to `gh-pages` |
| `docs/` | Assignment (PDF + text), proposal PDF, satellite-detection explainer |
| `records/` | Decisions, sessions, dead ends (for the technical report) |
