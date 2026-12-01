"""Download NIFC WFIGS wildfire incident records for Utah (2015-2024) as JSON.

This script mirrors the geographic area and timeframe of the NASA FIRMS
Suomi NPP VIIRS dataset in ``data/DL_FIRE_SV-C2_858649/``:
- Area of interest: Utah (``POOState = 'US-UT'``)
- Timeframe: 2015-01-01 through 2024-12-31 (inclusive)
- Incident category: Wildfire incidents (``IncidentTypeCategory = 'WF'``)

No API key or third-party packages are required; it uses only the Python
standard library to query the public NIFC ArcGIS FeatureServer REST API,
paginate through all matching records, convert ArcGIS epoch-millisecond
timestamps to readable ISO-8601 UTC strings, and write a JSON file next to
this script.

Usage:
    python data/wfigs_utah_2015_2024/pull_wfigs_utah.py
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import time
import urllib.parse
import urllib.request

# ---------------------------------------------------------------------------
# Configuration: WFIGS API endpoint and query parameters
# ---------------------------------------------------------------------------

WFIGS_QUERY_URL = (
    "https://services3.arcgis.com/T4QMspbfLg3qTGWY/arcgis/rest/services/"
    "WFIGS_Incident_Locations/FeatureServer/0/query"
)

STATE_CODE = "US-UT"
START_DATE = "2015-01-01"       # Inclusive start date (UTC)
END_DATE_EXCLUSIVE = "2025-01-01"  # Exclusive upper bound -> covers through 2024-12-31
INCIDENT_CATEGORY = "WF"        # Wildfire incidents only (excludes RX prescribed, etc.)

# ArcGIS SQL WHERE clause sent to the FeatureServer.
# Using >= 2015-01-01 and < 2025-01-01 captures all timestamps in calendar years 2015-2024.
WHERE_CLAUSE = (
    f"POOState = '{STATE_CODE}' "
    f"AND IncidentTypeCategory = '{INCIDENT_CATEGORY}' "
    f"AND FireDiscoveryDateTime >= DATE '{START_DATE}' "
    f"AND FireDiscoveryDateTime < DATE '{END_DATE_EXCLUSIVE}'"
)

# The WFIGS FeatureServer caps each response at 2,000 records (maxRecordCount = 2000).
PAGE_SIZE = 2000
MAX_RETRIES = 4
REQUEST_TIMEOUT_SECONDS = 60

# Save the output JSON in the same folder as this script.
OUTPUT_PATH = Path(__file__).resolve().parent / "wfigs_utah_2015_2024.json"

# ArcGIS date fields returned as Unix epoch milliseconds; converted to ISO-8601 UTC strings.
DATE_FIELDS = {
    "ContainmentDateTime",
    "ControlDateTime",
    "CreatedOnDateTime_dt",
    "FinalFireReportApprovedDate",
    "FireDiscoveryDateTime",
    "FireOutDateTime",
    "ICS209ReportDateTime",
    "ICS209ReportForTimePeriodFrom",
    "ICS209ReportForTimePeriodTo",
    "InitialResponseDateTime",
    "ModifiedOnDateTime_dt",
    "StrategicDecisionPublishDate",
}


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def fetch_json(params: dict[str, str | int]) -> dict:
    """Send a GET request to the WFIGS query endpoint with retries and parse JSON."""
    query_string = urllib.parse.urlencode(params)
    url = f"{WFIGS_QUERY_URL}?{query_string}"

    for attempt in range(MAX_RETRIES):
        try:
            with urllib.request.urlopen(url, timeout=REQUEST_TIMEOUT_SECONDS) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            if "error" in payload:
                raise RuntimeError(f"ArcGIS API error: {payload['error']}")
            return payload
        except Exception as exc:
            is_last_attempt = attempt == MAX_RETRIES - 1
            if is_last_attempt:
                raise RuntimeError(f"Request failed after {MAX_RETRIES} attempts: {exc}") from exc
            wait_seconds = 2 ** attempt
            print(f"  Request failed ({exc}); retrying in {wait_seconds}s...")
            time.sleep(wait_seconds)

    raise RuntimeError("Unreachable retry state")


def get_matching_record_count(where_clause: str) -> int:
    """Ask the API how many total records match the WHERE filter."""
    payload = fetch_json(
        {
            "where": where_clause,
            "returnCountOnly": "true",
            "f": "json",
        }
    )
    return int(payload["count"])


def epoch_ms_to_iso_utc(epoch_ms: int | float | None) -> str | None:
    """Convert ArcGIS epoch milliseconds to an ISO-8601 UTC string (or None)."""
    if epoch_ms is None:
        return None
    dt = datetime.fromtimestamp(epoch_ms / 1000.0, tz=timezone.utc)
    return dt.isoformat().replace("+00:00", "Z")


def clean_feature(feature: dict) -> dict:
    """Flatten one ArcGIS feature into a readable attribute dict with WGS84 coordinates."""
    attrs = dict(feature.get("attributes") or {})

    # Convert date fields from raw epoch milliseconds into human-readable ISO UTC timestamps.
    for field in DATE_FIELDS:
        if field in attrs:
            attrs[field] = epoch_ms_to_iso_utc(attrs[field])

    # Include the FeatureServer point geometry (longitude/latitude in EPSG:4326) explicitly.
    geom = feature.get("geometry") or {}
    attrs["geometry_longitude"] = geom.get("x")
    attrs["geometry_latitude"] = geom.get("y")
    return attrs


def download_all_records(where_clause: str) -> list[dict]:
    """Paginate through all matching WFIGS records in chunks of PAGE_SIZE."""
    total_count = get_matching_record_count(where_clause)
    print(f"Found {total_count:,} matching WFIGS records.")

    records: list[dict] = []
    for offset in range(0, total_count, PAGE_SIZE):
        print(f"Fetching records {offset + 1:,} to {min(offset + PAGE_SIZE, total_count):,}...")
        payload = fetch_json(
            {
                "where": where_clause,
                "outFields": "*",
                "returnGeometry": "true",
                "outSR": "4326",
                "orderByFields": "OBJECTID ASC",
                "resultOffset": offset,
                "resultRecordCount": PAGE_SIZE,
                "f": "json",
            }
        )
        features = payload.get("features", [])
        records.extend(clean_feature(feat) for feat in features)

    return records


# ---------------------------------------------------------------------------
# Main execution
# ---------------------------------------------------------------------------

def main() -> None:
    """Query WFIGS for Utah 2015-2024 wildfire incidents and save the JSON output."""
    print("Querying NIFC WFIGS Incident Locations API...")
    print(f"Filter: {WHERE_CLAUSE}\n")

    records = download_all_records(WHERE_CLAUSE)

    output_bundle = {
        "metadata": {
            "source": "NIFC WFIGS Incident Locations FeatureServer",
            "endpoint": WFIGS_QUERY_URL,
            "area_of_interest": "Utah (US-UT)",
            "timeframe_utc": "2015-01-01 to 2024-12-31",
            "incident_type_category": INCIDENT_CATEGORY,
            "where_clause": WHERE_CLAUSE,
            "retrieved_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "record_count": len(records),
            "notes": (
                "Date fields were converted from ArcGIS Unix epoch milliseconds to ISO-8601 UTC strings. "
                "Coordinates in geometry_longitude / geometry_latitude use WGS84 (EPSG:4326)."
            ),
        },
        "records": records,
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", encoding="utf-8") as f:
        json.dump(output_bundle, f, indent=2)

    size_mb = OUTPUT_PATH.stat().st_size / (1024 * 1024)
    print(f"\nSaved {len(records):,} records to {OUTPUT_PATH} ({size_mb:.2f} MB).")


if __name__ == "__main__":
    main()
