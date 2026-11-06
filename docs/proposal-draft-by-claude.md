# Proposal draft (suggested revision by Claude)

**TL;DR:** AI-suggested revision of the group's proposal draft (Nov 6, 2026). The group's [Google Doc](https://docs.google.com/document/d/1_kJMSFQgjDgFPoTJYDHm54TkO1dlX2RLR9wVYBFjp7k/edit?tab=t.0) is the working copy; this file is a reference, not the submitted version.

> **Done by Claude (AI assistant, Claude Code), 2026-11-06.** Revised from Jeremy's draft of the
> Canvas proposal items, James's notes, and the 2026-11-05 data checks in `scratch/2026-11-05/`.
> Data sources were checked for access the same day. The group decides what goes into the
> submitted proposal.

## What changed from the group draft

1. Dropped "average/median size at detection by year": the discovery-size field is mostly software
   defaults (median 0.1 acres every year; 0.01 in California), so that plot would show a fake trend.
   The question stays; it is measured with shares in steadier groups (federal lands).
2. Tightened question 1 into measurable parts; dropped "respond to" (response-time data is ~90% empty).
3. Kept question 2 (Jeremy's) and named the factors that may affect accuracy.
4. Added items the assignment asks for: specific sources (access checked), Streamlit app, website,
   schedule, ethics, earlier homework, and why it fits in six weeks.
5. Draft roles are a starting point only.

---

**Group Members:** AJ Lapicola, James Brandt, Jeremy Ng

**Questions**
1. How has detection technology, especially satellites, changed how quickly wildfires are detected and reported? How often does a satellite see a fire before its official discovery time, and has that changed as more satellites launched? Are fires being reported at smaller sizes?
2. How accurately can satellite imagery estimate a fire's total burned area and severity, and what factors (fire size, vegetation, terrain, image timing, clouds) affect that accuracy?

**Data/Datasets**
All public U.S. government data, downloaded with Python and no accounts needed. We checked that each source is accessible.
- **Wildfire incident records:** NIFC WFIGS Incident Locations (2014 to present). Discovery time, location, cause, and discovery and final acres, through its ArcGIS web API.
- **Historical records:** USDA Forest Service FIRESTAT fire reports (1986–2019), which record who discovered each fire (lookout, aircraft, public).
- **Satellite fire detections:** NASA FIRMS active-fire data (MODIS 2000 on, VIIRS 2012 on), as yearly U.S. files.
- **Burned area and severity:** MTBS (Landsat-based burn perimeters and severity for larger fires since 1984) and NIFC interagency fire perimeters.
- **Satellite images:** Landsat and Sentinel-2 surface reflectance from Microsoft Planetary Computer, for a sample of fires.

Our custom dataset joins these sources: one row per fire, with its reported times and sizes, when satellites first detected it, and its satellite-estimated burned area and severity.

**Cleaning, analysis, and visualization**
- Filter to a region and period, for example the western U.S. 2015–2025, plus Forest Service history 1986–2019. Remove duplicates, and standardize agency codes, causes, and time zones.
- Flag placeholder values. Early checks show most "size at discovery" values are software defaults (0.1 or 0.01 acres), so instead of averages we'll use shares (for example, % of fires first reported at 10+ acres) in steadier groups such as federal lands.
- Line plots by year: share of fires first reported at 10+ acres, median final size, and who discovered fires (lookout, public, aircraft, satellite).
- Satellite lead time: hours between the first satellite detection and the official discovery. We'll compare years using the same satellite, so newly launched satellites don't create a fake trend.
- Burned-area accuracy: satellite-estimated vs. reported acres (scatter plot and % error), and how the error changes with fire size, vegetation, and terrain.
- Maps of fires, colored by whether a satellite saw them first.

**Functions we expect to develop**
- Download and clean incident records and satellite detections for a chosen region and time period.
- Join satellite detections or images to wildfire locations by coordinates and time.
- Filter satellite images to a region and time window.
- Calculate vegetation and burn indices (NDVI, NBR, dNBR) from spectral bands.
- Estimate burned area and severity from before and after images.
- Summarize and plot trends (lead time, size, error) by year and group.

**How the package will support our analysis**
The package holds every data step (downloading, cleaning, joining, index calculations) as reusable, tested functions. The analysis, Streamlit app, and tutorial all use the same code, and anyone can rebuild our dataset from the original sources with one command.

**Streamlit app**
An interactive map with charts. Users pick a region, years, and fire cause. They can see which fires a satellite detected first and how early, explore trends, and select a fire to compare its reported and satellite-estimated burned area.

**Website**
A Quarto site on GitHub Pages with the technical report, package documentation, a tutorial, and links to the data, repository, and app.

**Work division**
We'll split the functions and review each other's work. Draft roles:
- James: incident data and matching satellite detections to fires
- Jeremy: satellite imagery, vegetation and burn indices, burned-area estimates
- AJ: Streamlit app and website
- Everyone: report, figures, and testing

**Schedule**
- **Nov 7–13:** confirm region and years, pull data samples, consultation (Nov 13)
- **Nov 14–20:** package skeleton, cleaning and joining functions
- **Nov 21–27:** lead-time and burned-area analysis
- **Nov 28–Dec 4:** figures, Streamlit prototype, progress update (Dec 4)
- **Dec 5–11:** website, report draft, documentation, tutorial, tests
- **Dec 12–16:** polish, check from a fresh install, submit

**Potential challenges**
- Matching satellite images to a fire that spans several images or a long time period. We'll use fire perimeters to define the area and pick before and after images.
- Data quality: placeholder discovery sizes, agencies joining the records over time, and missing fields could all create fake trends.
- Satellites pass over about twice a day and miss most small fires. Adding satellites over time inflates "satellite saw it first," so we'll compare one satellite at a time.
- Clouds and smoke can block images, and image files are large, so our own image processing will use a sample of fires.
- A trend doesn't prove technology caused it, since weather and fuels change too. We'll describe associations, not causes.
- Ethics: the data is public with no personal information. We'll cite every source (NASA, USGS, USFS, NIFC).

**Earlier homework:** [Name any data-acquisition homework we'll build on, or write "none."]

**Why we believe the project can be completed within six weeks**
All our sources are public, and we've already tested access to each one. A working prototype already matches 2023 fires to NASA satellite detections, and early checks found the data problems to plan around. We'll limit our own image processing to a sample of fires and use ready-made burned-area products (MTBS) for the rest.

---

**Access checks (2026-11-06):** MTBS perimeter download (USGS) returned 200; Planetary Computer STAC
collections `landsat-c2-l2` (from 1982) and `sentinel-2-l2a` (from 2015) responded; NIFC interagency
fire perimeter history returned 98,168 records. WFIGS, FIRESTAT, and FIRMS were checked on 2026-11-05.
