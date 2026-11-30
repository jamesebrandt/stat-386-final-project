"""Pull Forest Service FIRESTAT fire occurrence records from the USFS EDW ArcGIS REST API.

Usage:
    python pull_firestat.py OUT_CSV
"""

from __future__ import annotations

import concurrent.futures as cf
import sys
import time
from pathlib import Path

import pandas as pd
import requests

SERVICE_URL = (
    "https://apps.fs.usda.gov/arcx/rest/services/EDW/"
    "EDW_FireOccurrenceFIRESTAT_YRLY_01/MapServer/0/query"
)

FIELDS = (
    "objectid,discover_year,ignition,discovery,initial_response,contained,fire_out,"
    "fire_detector,discovered_by_descr,statistical_cause,total_acres_burned,"
    "fire_size_class,poo_latitude,poo_longitude,state_code,state_name,"
    "admin_unit,admin_unit_name,report_unit,report_unit_name,"
    "protecting_agency_at_origin,ownership_agency_at_origin,prescribed_fire,"
    "local_timezone,wui_fire,cover_class,nfdrs_fuel_model,"
    "record_entry_date,submitted_date,approved_date"
)

DATE_COLUMNS = [
    "ignition",
    "discovery",
    "initial_response",
    "contained",
    "fire_out",
    "record_entry_date",
    "submitted_date",
    "approved_date",
]


def fetch_chunk(object_ids: list[int], retries: int = 5) -> list[dict]:
    """Fetch attribute rows for a batch of ArcGIS objectIds with exponential backoff."""
    payload = {
        "objectIds": ",".join(map(str, object_ids)),
        "outFields": FIELDS,
        "returnGeometry": "false",
        "f": "json",
    }
    for attempt in range(retries):
        try:
            resp = requests.post(SERVICE_URL, data=payload, timeout=300)
            resp.raise_for_status()
            data = resp.json()
            if "features" not in data:
                raise ValueError(f"Unexpected API response: {data.get('error', data)}")
            return [feat["attributes"] for feat in data["features"]]
        except Exception as exc:
            if attempt == retries - 1:
                raise RuntimeError(
                    f"Failed fetching chunk starting at objectid {object_ids[0]}: {exc}"
                ) from exc
            time.sleep(2**attempt)
    return []


def pull_firestat(out_csv: Path, chunk_size: int = 1000, max_workers: int = 4) -> pd.DataFrame:
    """Download all FIRESTAT records from the USFS API and write them to CSV."""
    resp = requests.get(
        SERVICE_URL,
        params={"where": "1=1", "returnIdsOnly": "true", "f": "json"},
        timeout=300,
    )
    resp.raise_for_status()
    ids = sorted(resp.json()["objectIds"])
    print(f"Total objectIds in FIRESTAT API: {len(ids):,}")

    chunks = [ids[i : i + chunk_size] for i in range(0, len(ids), chunk_size)]
    rows: list[dict] = []
    with cf.ThreadPoolExecutor(max_workers=max_workers) as executor:
        for i, result in enumerate(executor.map(fetch_chunk, chunks), start=1):
            rows.extend(result)
            if i % 50 == 0 or i == len(chunks):
                print(f"Fetched {i}/{len(chunks)} chunks ({len(rows):,} rows)")

    df = pd.DataFrame(rows)
    for col in DATE_COLUMNS:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], unit="ms", errors="coerce")

    out_csv.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_csv, index=False)
    print(f"Saved {df.shape[0]:,} rows x {df.shape[1]} cols to {out_csv}")
    print(f"Unique objectids: {df['objectid'].nunique():,}")
    return df


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python pull_firestat.py OUT_CSV")
    pull_firestat(Path(sys.argv[1]))
