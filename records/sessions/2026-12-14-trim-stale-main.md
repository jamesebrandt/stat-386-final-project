# Trim stale content from main

**TL;DR:** Removed the broken point-join notebook and rewrote the TLDR and two home-page lines for the S-NPP-only analysis; turned on GitHub Pages.

- James asked Claude (Claude Code) to unblock GitHub Pages and the Streamlit app and to remove leftovers on `main` after AJ's Dec 12–13 simplification.
- GitHub Pages enabled: source `gh-pages` branch, `/ (root)`. The branch still holds the Dec 11 outline build until the site is re-rendered.
- Deleted `notebooks/01_point_join_eda.ipynb`. It filtered `incident_matches` to `scenario == 'point_2km_snpp'`, which the rebuild removed (only `snpp` remains), so it ran on empty tables. The point join was dropped on Dec 12; its history stays in git and in the Dec 8 records.
- Rewrote `PROJECT_TLDR.md` for the S-NPP-only analysis. Every number was recomputed with `firelink` from the committed `data/processed/` tables (for example 587 of 11,419 matched, 4,653 satellite fires, median lead −1.8 h, satellite first 18.6%). Removed findings that depended on the first join, NOAA-20/MODIS, prescribed burns or weather.
- `website/index.qmd`: scope line no longer lists prescribed burns; the multi-satellite highlight placeholder now refers to unmatched satellite fires. Other TBDs left for the site owner.
- Not changed: `website/report.qmd` (Jeremy's branch replaces it), older `records/` (history), and the duplicate FIRMS JSON in `data/raw/` (removing it would not shrink the repo history and `data/README.md` points to it).
- Verification: fresh `uv sync --extra app` in a new worktree; `uv run pytest` passed 19 tests. App run headless with Streamlit's `AppTest`: 8 tabs render, no exceptions or error messages.
- Follow-up (same day): James made the app public; Claude checked it loads signed out. Fixed outdated app wording: dropped "draft" from the caption, "satellites see about 1%" → "the satellite sees about 0.5%" (39 of 7,370 records ≤0.25 ac), singular satellite, and removed the reference to the removed join-method switch.
