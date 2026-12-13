# NASA FIRMS S-NPP archive for Utah, 2015–2024

**TL;DR:** 56,263 S-NPP VIIRS active-fire pixels over Utah (2015-01-01 to 2025-01-01) from a NASA FIRMS archive download; a copy is bundled inside `firelink` for package builds.

- Source: NASA FIRMS archive download tool, <https://firms.modaps.eosdis.nasa.gov/download/>.
- Product: Suomi NPP VIIRS 375 m active fire, Collection 2 (standard, not near-real-time).
- Added to the repo by AJ on 2026-12-01. The FIRMS request summary is below as received.
- Columns are FIRMS' own (latitude, longitude, acq_date, acq_time in UTC, confidence l/n/h, frp in MW,
  type 0/2/3, and others). `firelink.clean_detections` turns them into the `detections` table
  described in [`data/README.md`](../../README.md).
- The archive is already the Utah request; the package uses its full contents without a second boundary clip.

## FIRMS request summary

API query info:

Here's the summary of your request:
    Download Id     : 858649
    Data Source     : SUOMI VIIRS C2
    Start Date      : 2015-01-01
    End Date        : 2025-01-01
    Output Format   : json
    Area of Interest: Utah
