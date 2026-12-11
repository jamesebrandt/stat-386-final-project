# How satellites detect wildfires: it's all about heat

**TL;DR:** Satellites detect fire by heat in mid-infrared light (~4 µm); they can see small fires but miss most because they pass over only ~2x a day.

A plain-language explainer for the group. Numbers marked *computed* come from
`scratch/2026-11-05/scripts/fire_physics.py`, now deleted but in git history before 2026-12-08 (Planck's law, a simplified model:
no atmosphere, no sunlight, perfect emitters). Other numbers cite a source.

## 1. Satellites don't "see" fire. They measure heat.

Everything warm gives off infrared light. How much light, and at what wavelength,
depends on temperature (Planck's law):

- Ground and trees at ~300 K (27 °C) glow brightest at about **9.7 µm** (thermal infrared). *computed*
- Flames at ~1000 K (727 °C) glow brightest at about **2.9 µm** (mid-infrared). *computed*

So fire sensors watch a **mid-infrared band near 4 µm**: MODIS ~3.96 µm, VIIRS I4 ~3.74 µm, GOES ABI band 7 ~3.9 µm.

At 3.9 µm a 1000 K surface is about **5,600 times brighter** than 300 K ground.
At 11 µm it is only about **29 times brighter**. *computed*

## 2. Why a tiny fire can light up a huge pixel

A VIIRS pixel is 375 m × 375 m (about 35 acres). A small fire fills a tiny part of it,
but at 4 µm it outshines everything else in the pixel:

| Fire area inside one 375 m pixel | Share of pixel | Pixel looks this hot at 3.9 µm | at 11 µm | Difference |
|---|---|---|---|---|
| none | 0 | 300 K | 300 K | 0 K |
| 10 m² (a parking space) | 0.007% | 308 K | 300 K | 8 K |
| 100 m² (10 m × 10 m) | 0.07% | 345 K | 301 K | 44 K |
| 1,000 m² (~1/4 acre) | 0.7% | 430 K | 313 K | 117 K |

*computed*. The detection algorithm looks for exactly this: a pixel much hotter at ~4 µm than its
neighbors, and much hotter at 4 µm than at 11 µm. That is the "contextual" test. Real
algorithms also screen out clouds, sun glint, and hot bare ground.

Published guidance (NASA ARSET training): MODIS can see flaming fires of roughly **100 m²**
in good daytime conditions; VIIRS 375 m roughly **20 m² by day and 2 m² at night**. Smoldering
fires are cooler and much harder to see.

## 3. So why did satellites match only ~3% of fires that stayed under 1 acre?

If VIIRS can see a 100 m² fire, why do small fires get missed? In our 2023 check, the
satellite matched only 3% of fires that ended at 1 acre or less (vs. 54-58% of fires over 100 acres).
The main reasons:

1. **Timing (revisit).** Each polar satellite passes over about twice a day. Most small fires
   start and get put out between passes. *When* the satellite looks matters more than *how small* it can see.
2. **Clouds** block the infrared signal. Smoke mostly doesn't.
3. **Daytime is harder.** Sunlight reflects at 4 µm and raises the background, so the threshold goes up.
4. **Only the burning edge counts.** At the moment of the overpass, the actively flaming area
   is much smaller than the final burned area.
5. **Location and confidence filters** (we dropped low-confidence pixels).

This is why the field is moving to (a) **geostationary** satellites that look every 5 minutes
(GOES, NOAA's NGFS) but with coarser 2 km pixels, and (b) **many small satellites** with sharp
infrared sensors (FireSat aims to revisit every ~20 minutes when the constellation is complete).

## 4. What's in a FIRMS row

| Column | Meaning |
|---|---|
| `latitude`, `longitude` | Center of the fire pixel (not the fire's exact spot) |
| `acq_date`, `acq_time` | When the satellite passed over, UTC (HHMM) |
| `bright_ti4` (VIIRS) / `brightness` (MODIS) | Pixel temperature in the ~4 µm band, kelvin |
| `bright_ti5` / `bright_t31` | Pixel temperature in the ~11 µm band, kelvin |
| `frp` | **Fire radiative power**, megawatts (see below) |
| `confidence` | VIIRS: low / nominal / high. MODIS: 0-100 |
| `daynight` | D or N |
| `type` | 0 = presumed vegetation fire, 1 = volcano, 2 = other static land source (industrial), 3 = offshore |
| `satellite` | N = Suomi NPP, 1 = NOAA-20 (VIIRS); Terra / Aqua (MODIS) |

## 5. Fire radiative power (FRP): the heat number

**FRP is how much heat energy per second the fire radiates, in megawatts.** It is estimated
from the extra 4 µm light in the fire pixel. Lab and field studies show FRP tracks the rate fuel
is being burned, and adding FRP up over time (fire radiative energy) roughly tracks total fuel
burned (Wooster et al. 2005; EUMETSAT FRP factsheet). The conversion is uncertain and varies by fuel.

What FRP is good for: comparing how intense fires are, tracking growth between overpasses, and
estimating smoke emissions. What it is **not**: burned area. A small, very hot fire and a large,
cooler fire can have the same FRP. In our 2023 check, FRP at the first overpass barely tracked the
reported discovery acres (Spearman 0.17).

## 6. What this means for our project

- Satellites are good at large or growing fires and bad at fires that stay small. Any "satellite
  saw it first" analysis is really about fires that grow.
- The number of satellites changed (S-NPP 2012, NOAA-20 2018, NOAA-21 2023), so detection
  chances changed. Compare years with the same satellite, and also show the all-satellite view.
- "The satellite saw it" (overpass time) is not "someone was alerted." US alerts took ~3 hours
  until ultra real-time alerts arrived around 2022.
- FRP gives us a **measured** heat number at first sighting, which may be more trustworthy than
  the hand-entered discovery acres.

## Sources

- NASA ARSET, Intro to Fire Detection and FIRMS (2026): https://d3vpnmsr9g81nw.cloudfront.net/s3fs-public/2026-03/Intro%20to%20Fire%20Detect,%20FIRMS,%20&%20FIRMS%20Case%20Study%20(2).pdf
- FIRMS alert notes (MODIS vs VIIRS sensitivity): https://firms.modaps.eosdis.nasa.gov/alerts/notes.php
- EUMETSAT FRP/FRE factsheet: https://www-cdn.eumetsat.int/files/2020-04/pdf_frp_fre_factsheet.pdf
- Wooster et al. 2005, JGR Atmospheres (FRP and fuel consumption): https://gaftp.epa.gov/Air/aqmg/baker/info/Journal%20of%20Geophysical%20Research%20%20Atmospheres%20-%202005%20-%20Wooster.pdf
- FIRMS ultra real-time: https://www.earthdata.nasa.gov/news/blog/wildfire-detection-us-canada-within-minute-satellite-observation
