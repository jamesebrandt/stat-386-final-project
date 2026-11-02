# Session: Brainstorm datasets, evaluate working question, and define analytical frameworks

- Date: 2026-11-01
- Who: User and Antigravity
- Tool: Antigravity (Gemini 3.8 Flash)

## What we asked

Brainstorm potential datasets for the project, evaluate the working research question for concerns or potential tweaks, check feasibility of joining multi-source data, and define viable analytical frameworks for the proposal.

## What we did

- Reviewed course requirements in `docs/final-project-instructions.md`, repository working questions in `records/decisions/2026-10-29-working-question-01a189c2.md`, and README context.
- Evaluated the working question: distinguished initial discovery size (`DiscoveryAcres`) from final burn size (`FIRE_SIZE`), addressed methods for measuring "technology", and highlighted confounding variables like climate and fire weather.
- Brainstormed candidate datasets: WFIGS/IRWIN (`DiscoveryAcres`), ICS-209-PLUS, Karen Short's FPA FOD (noting limitation on discovery size), NASA FIRMS (satellite detections), and NOAA/gridMET/Open-Meteo weather data.
- Evaluated spatiotemporal join feasibility: verified that WFIGS/IRWIN provides exact coordinates (`InitialLatitude`, `InitialLongitude`) and timestamps (`FireDiscoveryDateTime`) to act as the spatial-temporal anchor for joining weather and remoteness.
- Clarified the conceptual framework for NASA FIRMS satellite data: explained detection latency ($\Delta t$), why satellite-first detections in wilderness might counterintuitively correspond to larger discovery sizes due to lack of human observers, and how satellite lead-time trends over time can evaluate technological impact.
- Warned against relying on public nationwide detection method fields due to missing/inconsistent reporting across agencies, suggesting remoteness or satellite latency as more reliable technology proxies.

## Dead ends

- Identified that Karen Short's FPA FOD (RDS-2013-0009 / Kaggle Wildfires) only records final `FIRE_SIZE`, not initial `DiscoveryAcres`, so it cannot be used alone for discovery size trends without violating the project definition.
- Noted that nationwide public incident feeds often leave explicit detection methods blank, making spatiotemporal joins (weather + remoteness/satellite) a more reliable approach for custom data curation.

## Candidate Analytical Frameworks for Proposal

### Path 1: Accessibility & Weather Interaction (Incident + Remoteness + Weather)
- **Data Sources:** WFIGS / IRWIN Incidents + Road Network / Wilderness Proximity (TIGER/USGS) + Historical Fire Weather (Open-Meteo/gridMET).
- **Core Hypothesis:** Wildfires in remote areas are being caught at smaller initial sizes today than in the past due to widespread communication improvements (cell coverage, satellite communications), controlling for fire weather conditions (temperature, wind, aridity).
- **Feasibility:** High. Keeps pipeline straightforward, avoids heavy satellite point matching, and provides a clean custom dataset suitable for package creation and Streamlit exploration.

### Path 2: Satellite Lead-Time & Detection Latency (+ NASA FIRMS)
- **Data Sources:** WFIGS / IRWIN Incidents + NASA FIRMS Active Fire Detections (MODIS/VIIRS) + Remoteness + Weather.
- **Core Hypothesis:** The latency between first satellite thermal detection and official human ground discovery ($\Delta t$) has narrowed over the past decade as satellite resolution and automated alerting improved, leading to earlier intervention on backcountry fires.
- **Feasibility:** Moderate. Highly novel and quantitative, but requires writing spatiotemporal radius-matching functions ($\pm \text{distance}$, $\pm \text{time}$) across large satellite pixel tables in the Python package.
