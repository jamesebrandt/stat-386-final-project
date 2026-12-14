# Decision: Streamlit app V2 design

**TL;DR:** Cut the app from 8 tabs to 4 that tell one story (the satellite rarely gets there first; it helps for big fires and overnight starts; it still shows things records can't), restyle it with an "Ember" theme, and redraw three notebook charts so they follow the sidebar filters.

- Date: 2026-12-14. Decided by James with Claude (Claude Code) in a design conversation.
- Owner: James (app). Target: merged and checked on the hosted app by Tue Dec 15, before the Dec 16 deadline.
- Status: draft for James's approval.

## Why

The draft app grew to 8 tabs and 4 filters while the analysis narrowed (S-NPP only, wildfire records only). It is hard to tell what the app is trying to say. James wants a grader who clicks through it to come away understanding three things:

1. **The satellite almost never gets there first.** It never saw 95% of Utah wildfire records, and it saw the fire before the official report for about 1 in 100 (109 of 11,419).
2. **It helps for a specific kind of fire at a specific time.** It sees most big fires (87% of 1,000+ ac, 0.5% of ≤0.25 ac); cause barely matters (~5% seen for human and lightning alike). It is first most often for fires reported 4–8 am (13 of 23 seen, 57%), versus ~15% for afternoon reports, because the ~3:15 am pass catches overnight starts.
3. **The satellite still shows interesting things records can't:** one big fire's whole life from space (Dollar Ridge 2018 splits into 10 satellite fires), and heat sources that aren't wildfires (1,189 of 4,653 satellite fires are recurring hot spots such as gas flares).

Wording rule: say "the satellite saw it first" or "seen by the satellite", never "detected by satellite". WFIGS does not record how a fire was actually found.

## Goals

- Four tabs in story order: **The short answer · When it helps · Explore a fire · About the data**.
- One color meaning everywhere: **satellite = navy, fires and people's reports = ember, not seen = warm gray, non-wildfire hot spots = plum**.
- The "Ember" look (picked from three mockups): cream page, serif headings, set with Streamlit's own theme file.
- Three notebook charts redrawn as interactive Altair charts that follow the sidebar filters: size mix (fig02), reports by hour with pass times (fig03, left panel), share seen by year (fig07, left panel).
- Every number in the app's text is computed from the filtered data, not typed in (the last stale-wording bug came from typed-in numbers).
- The app keeps importing and using `firelink` (`load_processed`, `perimeters_by_incident`, `rate_table`, `lead_time_table`, `SIZE_LABELS`).

## Non-goals

- No model (dropped from James's list 2026-12-14).
- No newer satellites, prescribed burns or weather (removed 2026-12-12).
- No changes to the `firelink` package or `data/processed/`. Everything V2 needs is already there.
- No multipage app, no custom HTML/CSS, no new chart library.

## Anti-goals (a V2 that does these has failed even if it runs)

- Static notebook PNGs pasted into the app (they ignore the filters and clash with the theme).
- A color that means "satellite" on one chart and something else on another.
- Claims the data can't support: how fires were detected, or that technology caused anything.
- A merge to `main` that breaks the hosted app. Every merge redeploys it, so merge only after the checks below pass.

## Constraints

- Streamlit 1.68 (pinned in `app/requirements.txt`), Altair 6, pydeck 0.9. Community Cloud installs `app/requirements.txt` and imports `firelink` from `../src`; keep that fallback import.
- The app is run from the repository root (`uv run streamlit run app/streamlit_app.py` locally; Community Cloud also runs from the repo root), so the theme goes in `.streamlit/config.toml` at the repository root. `.gitignore` only ignores `.streamlit/secrets.toml`, so `config.toml` can be committed. The repo-root location is not yet confirmed on Community Cloud: check the hosted app shows the cream theme after merge, and if it doesn't, fix the location before calling V2 done (the charts carry their own colors, so only page background and fonts would be missing meanwhile).
- Repo rules (`AGENTS.md`): branch + PR, merge commit, a `records/` note, `PROJECT_TLDR.md` current, tests pass.
- Deadline Dec 16. If time runs short, the by-year chart may fall back to a static image (it is a supporting view); nothing else may.

## Approaches considered

- **A. Rebuild in place: one file, 4 tabs (picked).** Restructure `app/streamlit_app.py`; most pieces already work. Smallest change and lowest risk before the deadline; 4 tabs rerun faster than today's 8.
- B. Multipage app (one file per screen). Only the open page runs, but the sidebar filters have to be shared across pages, which means more rewriting for a speed gain the 4-tab version mostly gets.
- C. One long scrolling story page. Simple to read, but two maps make it slow and the most interactive part ends up at the bottom.

James picked A. Visual direction: three mockups (Clean / Ember / Night pass) with real data; James picked **Ember**. He asked whether to paste the notebook PNGs instead; we chose to redraw them so they follow the filters and match the theme.

## Look

`.streamlit/config.toml`:

| Setting | Value |
|---|---|
| `base` | `light` |
| `backgroundColor` | `#fffaf5` (cream) |
| `secondaryBackgroundColor` | `#f6eee6` (sidebar, tiles) |
| `textColor` | `#2a211b` |
| `primaryColor` | `#e8590c` (ember: sliders, selected chips) |
| `headingFont` | `serif` |
| `font` | `sans-serif` |
| `chartCategoricalColors` | `#1c5fa8`, `#e8590c`, `#8a4fbf`, `#e0a100` |

Color roles in the app (one constant each):

| Role | Hex | Used for |
|---|---|---|
| Satellite | `#1c5fa8` navy | seen-by-satellite bars and dots, pass-time bands, "satellite first" side of lead time, satellite pixels |
| Satellite, lighter step | `#7ba7dc` | the smaller size group on the by-year chart; later pieces of a fire on the timeline |
| Fires and reports | `#e8590c` ember | reports-by-hour bars, "people first" side of lead time, wildfire-record bar in About |
| Not seen | `#d8cec3` warm gray | not-seen bars and map dots, "other unmatched" in About |
| Hot spot | `#8a4fbf` plum | recurring hot spots (bar and map) |

Validated with the data-viz palette checker on the cream surface: the categorical order passes colorblind separation (worst adjacent ΔE 23.6) and the normal-vision floor; the navy pair passes as an ordinal ramp. Gold (`#e0a100`) and ember sit under 3:1 contrast on cream, so anywhere they carry meaning the marks get direct labels or a table.

Chart style: thin marks, 2 px gaps between stacked segments, rounded bar ends, light grid, direct labels instead of a legend where there are 1–4 series, tooltips on every mark.

## Sidebar

- **Years** slider (2015–2024) and **Final fire size** multiselect (the six size classes plus "Size missing", as today). Both apply to every tab except the pass times and the hot-spot map, which describe the satellite rather than the records.
- Drop the Cause and Landowner filters (cause barely changes the answer; fewer controls keeps the story clear).
- If the filters leave no records: one `st.info` telling the user to widen them, then stop (as today).

## Tab 1 · The short answer

- Title: "Which Utah wildfires does the satellite see, and how early?" (singular, to match S-NPP only; Claude's call).
- Three metric tiles from the filtered records: **wildfire records**; **ever seen by the satellite** (%); **seen before the official report** (count and "about 1 in N", N = records ÷ count, rounded). "Seen first" means `matched` and `sat_lead_hours > 0`.
- **Size-mix chart (fig02):** one horizontal bar per size class, stacked seen (navy) and not seen (gray), labeled "7,370 · 0.5% seen". Hover shows counts.
- A three-bullet takeaway, one bullet per point in *Why*, with every number computed from the filtered data.

## Tab 2 · When it helps

In this order:

1. **Share seen by final size:** today's dot-and-whisker `rate_chart` (95% Wilson intervals from `fl.rate_table`), restyled navy. No compare-by dropdown.
2. **Reports by hour (fig03 left):** filtered wildfire records by local hour of discovery, `discovery_local_hour` floored to the hour (ember bars), with the two satellite passes as navy bands at the median day and night `acq_local_hour` of all S-NPP detections (≈3:17 am and ≈2:21 pm; pass times don't depend on the filters; Claude's call).
3. **Satellite first, by report time:** share of seen fires the satellite saw first, by 4-hour window of discovery (12–4a, 4–8a, …), from `fl.lead_time_table(seen, by=window)`. Navy bars, each labeled with its count (for example "13 of 23"). This is where the 4–8 am finding shows.
4. **Lead-time histogram:** today's histogram, fixed at ±72 h (drop the slider), bars right of zero navy (satellite first), left of zero ember (people first), with the median marked.
5. **Share seen by year (fig07 left):** one line per size group of the filtered records, 100+ ac (navy; the 100–1,000 and 1,000+ classes together) and 10–100 ac (light navy), with 95% bands from `fl.rate_table`, direct-labeled. Groups removed by the size filter disappear; if both are gone, a caption says so instead of an empty chart. Caption: no clear trend across the 10 years, and S-NPP is the same satellite all 10 years.

## Tab 3 · Explore a fire

- **Utah overview map** (merged from today's Map tab): filtered wildfire records, seen in navy and not seen in gray, dot size by final size. Drop the unmatched-satellite-fires layer (it moves to Tab 4).
- **Fire picker:** today's selectbox (seen fires, largest first, default Dollar Ridge 2018), then today's four metric tiles, pixel map with perimeter and reported origin, and the overpass timeline. Recolor: first satellite fire navy, later pieces light navy.
- Empty state as today ("No seen fires in the current selection").

## Tab 4 · About the data

- **What the satellite fires are:** today's horizontal bar (wildfire record / recurring hot spot / single pixel / other unmatched), recolored ember / plum / gray / gray, with direct count labels.
- **Hot-spot map:** recurring cells in plum (size = days with detections) plus FIRMS-flagged static sources in gray. Short caption that "likely flares" is unverified.
- **How the join works** and **limits:** today's text, shortened.
- **Download** the filtered records (CSV), and links to the project website (<https://jamesebrandt.github.io/stat-386-final-project/>) and GitHub repository (<https://github.com/jamesebrandt/stat-386-final-project>).
- Drop the S-NPP coverage tab; its pass times are shown in Tab 2.

## Checks before merging

- `tests/test_app.py` (new), using Streamlit's `AppTest`, skipped when Streamlit isn't installed so plain `uv run pytest` still works:
  - the app runs with default filters, has 4 tabs, and raises no exceptions;
  - with every size class deselected, it shows the "widen the filters" message and raises no exceptions;
  - the overview's "seen before the official report" count matches the data (109 with default filters).
- `uv run pytest` passes (19 existing tests plus the new ones).
- Look at every tab locally in a browser, including an empty selection.
- After merge, open the hosted app signed out and look at every tab again.

## Left to the builder

Chart sizes and spacing, exact caption wording (within the wording rule above), helper function names inside the app, and how the takeaway sentences are phrased, as long as every number is computed.
