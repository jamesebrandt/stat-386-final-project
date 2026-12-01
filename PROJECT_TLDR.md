# Project TLDR

A living one-page summary: where the project is, what we've learned, what we're
deciding, and what's next. Update it as things change. Details live in the
linked files. Last updated: 2026-12-01. Rules for changes and merging: `AGENTS.md`.
Group: James Brandt, AJ Lapicola, Jeremy Ng. Proposal draft: [Google Doc](https://docs.google.com/document/d/1_kJMSFQgjDgFPoTJYDHm54TkO1dlX2RLR9wVYBFjp7k/edit?tab=t.0) (group members only).

## In one paragraph

We're studying how detection technology (cell phones, lookouts, aircraft, satellites)
relates to how early wildfires get found. The first data check showed that the obvious
measure, `DiscoveryAcres` in the federal incident feed (WFIGS, 2014 onward), is mostly software
defaults, so a naive "fires are caught smaller" trend would be fake. Better signals are
**who discovered the fire** (Forest Service records back to 1986) and **when a satellite first
saw the fire's heat compared with the official discovery time** (NASA FIRMS, 2003 onward).
Nothing below is a group decision yet unless it says so.

## The question

- **Approved working question (2026-10-29):** Are wildfires being discovered at smaller sizes
  over time, and how might improvements in detection and communication technology relate to that trend?
- **James's current leaning (2026-11-05, not yet group-approved):** look at the long history
  (cell phone era), focus on federal lands, keep both the raw technology trend and fair
  fixed-satellite comparisons, look at which fires grow large and where detection matters most,
  and find ways to support the coming generation of satellite detection.
- **Proposal draft questions (2026-11-06, from AJ in group chat; narrow as we go):**
  1. How has technology improved our ability to recognize wildfires quickly?
  2. As part of that, can we look at satellite imagery and determine if there's a fire?
- **Jeremy's idea (2026-11-06):** satellite layers show things records can't (vegetation health, burned area).
  How accurately can imagery estimate burned area or severity, and what affects that accuracy?

## Key discoveries so far

1. **`DiscoveryAcres` is mostly defaults.** 45% of values are exactly 0.1 ac; CA dispatch software
   records 0.01 ac (92% of CA fires 2023-25); WildCAD recorded 1.0 ac for 45% of federal fires in 2021.
2. **WFIGS coverage doubles 2015-2025** as agencies join. National trends mix in new reporters.
3. **Federal lands are steadier** (~10-13k fires/yr, mostly one dispatch system). Share first
   reported at >=10 ac: ~5%, flat. Share ending >=100 ac: 5-8%, flat.
4. **Pre-2014 data exists, but not discovery size.** Forest Service FIRESTAT (1986-2019,
   ~320k fires) has who-discovered-it, ignition and discovery times, and final size.
5. **The public replaced lookouts.** For Forest Service fires, public reports rose from 31% (1986-90)
   to 45% (2016-19); lookouts fell from 27% to 14%. For lightning fires: public 16% to 31%, lookouts 40% to 26%.
6. **But fires aren't ending smaller.** Forest Service fires reaching 100+ ac rose from 3% to 5.5%.
   Ignition-to-discovery time is flat (median ~1 h human-caused, ~4-6 h lightning).
7. **Satellites see heat, and mostly big fires.** A 100 m² fire makes a 375 m pixel look 44 K hotter
   at 4 µm but only 1 K hotter at 11 µm. That's how detection works. Satellites match 3% of fires that
   stay under 1 ac vs 54-58% of fires over 100 ac, mainly because they pass over only ~2x a day.
   See [docs/how-satellites-detect-fire.md](docs/how-satellites-detect-fire.md).
8. **Satellite vs. official discovery (fires >=10 ac):**
   - Raw, all satellites: satellite first 32% (2015-17) to 40% (2023-25). Mostly from adding NOAA-20 in 2018.
   - Fixed satellite (S-NPP only): 32% to 35%. Federal lands: 25% to 30%.
   - Forest Service vs MODIS 2003-2019: satellite first flat (~28-30%), but satellite >6 h ahead fell
     from 7.5% to 5.1%. Long-hidden fires became rarer.
   - Lookouts beat the satellite more often than public callers (satellite first 21% vs 32%).
9. **Which fires escape?** Of fires caught under 10 ac on federal land, 3.9% grow past 100 ac.
   Lightning 5.9% vs human 2.2%; Alaska ~35% (monitoring policy); June-Aug riskiest.
   A simple model using discovery-time facts (no weather) puts 44% of escapes in its riskiest 10% (AUC 0.79; 0.76 without Alaska).

Evidence, scripts, and figures: [scratch/2026-11-05/README.md](scratch/2026-11-05/README.md).

## Where the field is (Nov 2026)

- **Free satellite data we can use:** NASA FIRMS fire pixels (MODIS 2000s on, VIIRS 2012 on; yearly US files need no key)
  and NOAA GOES fire detections every 5 minutes since 2018 (public on AWS). US alerts from FIRMS went from ~3 h to under
  a minute around 2022.
- **NOAA Next Generation Fire System (NGFS):** AI on GOES imagery, flags fires ~5-30 min after ignition; moving to operations late 2026.
- **FireSat** (Earth Fire Alliance, Google, Muon Space): satellites built for fires as small as ~5 × 5 m. First 3 launched July 2026;
  50+ planned by ~2029-30.
- **AI cameras:** ALERTCalifornia, 1,200+ cameras, AI alerts in all CAL FIRE dispatch centers since Sept 2023.
- **Deep learning research:** next-day fire spread prediction, smoke detection, burned-area mapping. Too big for our timeline; good "next steps."
- **Gap we could fill:** no study we found compares satellite first detection with official discovery time across many fires.
  Sources: scratch README sections 4 and "Sources".

## Directions we're weighing

- **A. Satellite detection report card (baseline before FireSat).** For every fire: did a satellite
  see it, how early, how hot? Trends raw and fixed-satellite. A reusable yardstick to score new systems later.
- **B. Who finds fires, 1986-2019.** The cell phone and lookout story from Forest Service records.
- **C. Where detection matters most.** Combine escape risk with "satellite first" (places where people
  find fires late and fires tend to grow). A map for where faster detection would pay off.
- **D. Optional ML:** escape-risk model, or a classifier that sorts new satellite fire pixels into
  "likely new wildfire" vs. farm burn / known fire.
- **Not recommended as the core:** training a new image-based detector for tiny fires. Existing satellites
  miss small fires mainly because of timing, not image analysis. Good "next steps" material.

## Open questions for James and the group

1. Which direction (A-D, or a mix) should be the core? A + B + C fit together well.
2. Scope: whole US, the West, or one state such as Utah?
3. Is a historical chapter from Forest Service FIRESTAT (1986-2019) worth adding?
4. What does "vulnerable" mean to us: near homes (needs a wildland-urban interface map), likely to escape, or likely to be found late?
5. Do we want the ML piece? If so, escape risk or satellite-alert triage?
6. Is the outcome still "discovery size," or do we add satellite lead time and "who discovered it"? (Needs group agreement per AGENTS.md.)
7. Who is the audience: fire managers, policy readers, or the public? This shapes the Streamlit app.
8. Division of work for the proposal and after.
9. The repo is private. GitHub Pages and enforced merge rules need a public repo or GitHub Pro (free with the GitHub Student Developer Pack). Which do we want?

## Next steps

- [ ] **Nov 6:** Proposal (1-2 pages): question, sources, plan, package, app, website, roles, schedule. Drafting in the [Google Doc](https://docs.google.com/document/d/1_kJMSFQgjDgFPoTJYDHm54TkO1dlX2RLR9wVYBFjp7k/edit?tab=t.0); AI-suggested revision in `docs/proposal-draft-by-claude.md`.
- [ ] Decide core direction and scope (questions 1-2, 6).
- [ ] Check BLM's apparent drop in fires reported at >=10 ac (2015-19 vs 2021-26): real or reporting?
- [ ] Sensitivity checks for satellite matching (radius, time window, confidence filter).
- [ ] Check FIRESTAT ignition times (how many are estimates) and the 2001-05 detector code change.
- [ ] Look at weather data (gridMET or Open-Meteo) for escape risk.
- [ ] Look at GOES 5-minute fire data for one region (bigger lift).
- [ ] **Nov 13:** Consultation (bring proposal, repo link, data sample, questions).
- [ ] Start the Python package: data pulls, cleaning, satellite matching, summaries.
- [ ] **Dec 4:** Progress update with preliminary figures and Streamlit prototype.
- [ ] **Dec 16:** Final project website.

## Where things are

| Path | What |
|---|---|
| `docs/final-project-instructions.md` | Assignment text |
| `docs/how-satellites-detect-fire.md` | Heat and satellite detection explainer |
| `docs/proposal-draft-by-claude.md` | Proposal revision suggested by Claude (reference; Google Doc is the working copy) |
| `data/wfigs_utah_2015_2024/` | Script to pull Utah 2015–2024 WFIGS wildfire incidents (JSON output gitignored) |
| `scratch/2026-11-05/` | Exploration scripts, outputs, figures (delete later if not needed) |
| `records/` | Decisions, sessions, dead ends (for the technical report) |
| [Proposal Google Doc](https://docs.google.com/document/d/1_kJMSFQgjDgFPoTJYDHm54TkO1dlX2RLR9wVYBFjp7k/edit?tab=t.0) | Proposal draft (outside the repo; shared with group members) |
