# Decision: Narrow project scope to Utah (2015–2024) WFIGS + FIRMS

**TL;DR:** Following the midpoint consultation with Dr. Kerby, the group narrowed the project scope to Utah wildfires over 2015–2024 using NIFC WFIGS incident records and NASA FIRMS active-fire detections, dropping raw satellite imagery and burned-area/severity estimation.

- Recorded: 2026-12-03; AJ Lapicola with Antigravity; America/Denver.
- Status: Group scope update after consultation with Dr. Kerby.
- Related session: [Midpoint progress update and scope note](../sessions/2026-12-03-progress-update.md).

## What changed and why

- **Geographic and time focus:** Narrowed to Utah wildfires across a 10-year period (`2015–2024`) to keep data volume, spatiotemporal joining, and analysis manageable within the remaining semester.
- **Detection data instead of raw imagery:** Focused on joining **NIFC WFIGS** incident records with **NASA FIRMS** active-fire detections rather than pulling and processing raw Landsat/Sentinel-2 surface reflectance imagery or MTBS burn perimeters/severity. FIRMS already provides satellite detection timestamps without requiring custom fire-detection or burned-area models from raw imagery.
- **Refining the join and small-fire coverage:** The group has a plan from the Dr. Kerby consultation to revise the WFIGS + FIRMS join and address the low satellite match rate on small fires (`4.76%` of Utah WFIGS fires matched VIIRS in the initial prototype).

## Remaining deliverables

- Clean and finalize the WFIGS + FIRMS join (fixing the lead-time sign convention, testing match buffers, and producing a tidy dataset).
- Refactor data-pull, cleaning, joining, and EDA scripts into an installable Python package with a one-command build and tests.
- Build and deploy the Streamlit app using the package.
- Compile the technical report, package docs, and tutorial on a GitHub Pages site.
