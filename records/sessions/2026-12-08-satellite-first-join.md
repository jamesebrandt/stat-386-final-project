# Session: Satellite-first join, package, EDA, draft app and repo cleanup

**TL;DR:** Built the `firelink` package and a one-command build, replaced the point join with a satellite-first join (old join kept and its sign bug fixed), made EDA figures and a draft Streamlit app, and cleaned up the repo for the Utah scope.

- Date: 2026-12-08
- Who: James
- Tool: Claude Code (cloud session)

## What we asked (short)

1. Catch me up. The group wants to build fires from the NASA pixels first, then match them to the fire records.
2. Fix the bug, draft the Streamlit site, do EDA: which fires satellites see and their limits (size, time of day,
   season, heat), gas flares and outliers, an example of one fire splitting into satellite fires, weather for big
   unmatched fires, what the newer satellites add, prescribed burns with and without. Don't put James's name on
   the app or site yet.
3. Cleanup: delete out-of-scope scratch folders, rewrite `PROJECT_TLDR.md`, ignore the join's output file, delete
   3 old branches, use the assignment's folder layout, don't rewrite `README.md` yet, OK to make the repo public.

## What we did

- Package `src/firelink/` (acquire, clean, events, match, analyze, build, data, plots, geo), `pyproject.toml`,
  `uv.lock`, 16 tests. `uv run firelink-build` downloads and rebuilds `data/processed/` in about 15 s.
- Satellite-first join; the old point join ported as `point_match` and reproduces 543. See the
  [decision note](../decisions/2026-12-08-satellite-first-join.md).
- `notebooks/01_point_join_eda.ipynb` (the group's notebook, sign fixed) and `notebooks/02_satellite_fire_eda.ipynb`
  (14 figures).
- Draft `app/streamlit_app.py` (8 tabs). Checked with Streamlit's AppTest and browser screenshots.
- `data/README.md` (data dictionary and sources). New folders: `data/raw`, `data/processed`, `notebooks`, `app`,
  `tests`. Deleted `scratch/2026-11-05` through `2026-12-02`, the old proposal draft and the old WFIGS pull script
  (ported into `firelink.acquire`). The PDF moved to `docs/`.

## Dead ends and fixes

- Open-Meteo rate-limited the weather pulls; switched to NASA POWER.
- First port gave 571 matches, not 543: the original script also dropped low-confidence pixels.
- FIRMS yearly S-NPP files differ from the committed archive by 1–2% (rounding, our border buffer); used the
  archive and clipped everything to the Utah border.
- Shapely errors merging perimeters (fixed with `buffer(0)`); a daylight-saving error counting overpasses.
- NOAA-21 is not in the FIRMS yearly files.
- Review caught AI-written text the data did not support: "satellite is first mainly for overnight fires" (it is
  18% day vs 19% night), "about half of non-wildfire detections are flares/burns" (about a third), and "big fires
  burn far from their origin" (true for 11% of 1,000+ acre fires). All reworded. Check AI summaries against numbers.
- This session could not delete branches or change repo visibility: the GitHub proxy only allows pushing to the
  session branch.

## Not decided / next

- Group review of the join parameters and of S-NPP-only vs all satellites as the default.
- Reword the working question to match what we measure.
- Deploy the app; build the website. Delete the 3 merged branches and decide on going public (commit emails become
  visible) from github.com.

## Follow-up: deploy setup (same day)

- Asked: deploy the app; how many matches now?
- Added `app/requirements.txt` (Community Cloud reads a dependency file next to the app before the root
  `uv.lock`) and made the app import `firelink` from `src/` when it is not installed. Tested in a clean Python 3.12
  env from a fresh copy of the repo: all tabs load, AppTest passes.
- Claude cannot sign in to Streamlit Community Cloud, so a repo admin has to click deploy.
- Matches (wildfire records, 11,419): point join 543 (4.8%), satellite-first S-NPP 587 (5.1%), all satellites
  731 (6.4%).
- Deploy: the first attempt said "repository does not exist" because Streamlit had no access to private repos;
  fixed by linking GitHub with private-repo access. Live at https://firelink.streamlit.app/, but private by
  default (private repo), so it still needs to be made public for graders.
