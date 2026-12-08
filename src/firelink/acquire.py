"""Download the public source data: WFIGS incidents, NASA FIRMS detections, fire perimeters, weather.

None of these sources needs an API key. Every function takes its region and dates as
arguments, so the same code works for other states or years.

Sources
-------
- WFIGS Incident Locations (NIFC): one point per reported fire, with discovery time and final size.
- NASA FIRMS yearly country files: satellite active-fire detections (VIIRS S-NPP, VIIRS NOAA-20, MODIS).
- InterAgency Fire Perimeter History (NIFC): mapped burn perimeters for larger fires, linked by IRWIN ID.
- NASA POWER hourly point data: modeled cloud cover, wind and humidity (MERRA-2 based, ~50 km grid).
"""

from __future__ import annotations

import csv
import io
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from .geo import UTAH_POLYGON, in_polygon

WFIGS_LOCATIONS_URL = (
    "https://services3.arcgis.com/T4QMspbfLg3qTGWY/arcgis/rest/services/"
    "WFIGS_Incident_Locations/FeatureServer/0/query"
)
PERIMETER_HISTORY_URL = (
    "https://services3.arcgis.com/T4QMspbfLg3qTGWY/arcgis/rest/services/"
    "InterAgencyFirePerimeterHistory_All_Years_View/FeatureServer/0/query"
)
FIRMS_COUNTRY_URL = "https://firms.modaps.eosdis.nasa.gov/data/country"
POWER_HOURLY_URL = "https://power.larc.nasa.gov/api/temporal/hourly/point"

# FIRMS file names use these sensor codes.
FIRMS_SENSORS = {
    "viirs-snpp": "VIIRS S-NPP",
    "viirs-jpss1": "VIIRS NOAA-20",
    "modis": "MODIS (Terra + Aqua)",
}

# WFIGS date fields arrive as epoch milliseconds.
WFIGS_DATE_FIELDS = {
    "ContainmentDateTime", "ControlDateTime", "CreatedOnDateTime_dt", "FinalFireReportApprovedDate",
    "FireDiscoveryDateTime", "FireOutDateTime", "ICS209ReportDateTime", "ICS209ReportForTimePeriodFrom",
    "ICS209ReportForTimePeriodTo", "InitialResponseDateTime", "ModifiedOnDateTime_dt",
    "StrategicDecisionPublishDate",
}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _get_json(url: str, params: dict, retries: int = 4, timeout: int = 120) -> dict:
    """GET a JSON endpoint with simple exponential-backoff retries."""
    for attempt in range(retries):
        try:
            resp = requests.get(url, params=params, timeout=timeout)
            resp.raise_for_status()
            payload = resp.json()
            if isinstance(payload, dict) and "error" in payload and payload["error"]:
                raise RuntimeError(f"API error: {payload['error']}")
            return payload
        except Exception as exc:  # noqa: BLE001 - retry any network/API failure
            if attempt == retries - 1:
                raise RuntimeError(f"Request to {url} failed after {retries} tries: {exc}") from exc
            time.sleep(2**attempt)
    raise RuntimeError("unreachable")


def _epoch_ms_to_iso(value):
    if value is None:
        return None
    return datetime.fromtimestamp(value / 1000.0, tz=timezone.utc).isoformat().replace("+00:00", "Z")


def fetch_wfigs_incidents(
    state: str = "US-UT",
    start: str = "2015-01-01",
    end_exclusive: str = "2025-01-01",
    categories: tuple[str, ...] = ("WF",),
    out_path: str | Path | None = None,
    page_size: int = 2000,
) -> pd.DataFrame:
    """Download WFIGS incident points for one state and date range.

    Parameters
    ----------
    state : point-of-origin state code as WFIGS stores it, e.g. ``"US-UT"``.
    start, end_exclusive : discovery-date bounds (UTC, ``YYYY-MM-DD``); ``end_exclusive`` is not included.
    categories : ``IncidentTypeCategory`` codes. ``"WF"`` = wildfire, ``"RX"`` = prescribed fire.
    out_path : if given, also save ``{"metadata": ..., "records": [...]}`` JSON there
        (the same layout as the group's original Utah pull).

    Returns
    -------
    DataFrame with one row per WFIGS record, all source fields, ISO-8601 UTC date strings,
    and ``geometry_longitude`` / ``geometry_latitude`` (WGS84).
    """
    cats = ", ".join(f"'{c}'" for c in categories)
    where = (
        f"POOState = '{state}' AND IncidentTypeCategory IN ({cats}) "
        f"AND FireDiscoveryDateTime >= DATE '{start}' AND FireDiscoveryDateTime < DATE '{end_exclusive}'"
    )
    total = int(_get_json(WFIGS_LOCATIONS_URL, {"where": where, "returnCountOnly": "true", "f": "json"})["count"])
    records: list[dict] = []
    for offset in range(0, total, page_size):
        payload = _get_json(
            WFIGS_LOCATIONS_URL,
            {
                "where": where, "outFields": "*", "returnGeometry": "true", "outSR": "4326",
                "orderByFields": "OBJECTID ASC", "resultOffset": offset, "resultRecordCount": page_size,
                "f": "json",
            },
        )
        for feat in payload.get("features", []):
            attrs = dict(feat.get("attributes") or {})
            for field in WFIGS_DATE_FIELDS & attrs.keys():
                attrs[field] = _epoch_ms_to_iso(attrs[field])
            geom = feat.get("geometry") or {}
            attrs["geometry_longitude"] = geom.get("x")
            attrs["geometry_latitude"] = geom.get("y")
            records.append(attrs)

    if out_path is not None:
        out_path = Path(out_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        bundle = {
            "metadata": {
                "source": "NIFC WFIGS Incident Locations FeatureServer",
                "endpoint": WFIGS_LOCATIONS_URL,
                "where_clause": where,
                "retrieved_utc": _utc_now(),
                "record_count": len(records),
            },
            "records": records,
        }
        out_path.write_text(json.dumps(bundle), encoding="utf-8")
    return pd.DataFrame(records)


def fetch_firms_country_year(
    sensor: str,
    year: int,
    out_dir: str | Path,
    polygon=UTAH_POLYGON,
    country: str = "United_States",
    buffer_deg: float = 0.01,
    overwrite: bool = False,
) -> Path | None:
    """Download one NASA FIRMS yearly country CSV and keep only detections inside ``polygon``.

    The full US file (tens of MB) is streamed and filtered line by line, so only the
    clipped file is written to ``out_dir`` as ``{sensor}_{year}_clipped.csv``.

    Parameters
    ----------
    sensor : ``"viirs-snpp"``, ``"viirs-jpss1"`` (NOAA-20, 2018 on) or ``"modis"``.
    year : calendar year.
    polygon : shapely polygon (lon/lat) to keep; defaults to Utah.
    buffer_deg : grow the polygon slightly so border pixels are kept (0.01 degree is ~1 km).

    Returns the clipped CSV path, or ``None`` if FIRMS has no file for that sensor and year.
    """
    out_dir = Path(out_dir)
    dest = out_dir / f"{sensor}_{year}_clipped.csv"
    if dest.exists() and not overwrite:
        return dest
    url = f"{FIRMS_COUNTRY_URL}/{sensor}/{year}/{sensor}_{year}_{country}.csv"
    with requests.get(url, stream=True, timeout=300) as resp:
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        lines = resp.iter_lines(decode_unicode=True)
        header = next(lines)
        reader_cols = next(csv.reader([header]))
        i_lat, i_lon = reader_cols.index("latitude"), reader_cols.index("longitude")
        minx, miny, maxx, maxy = polygon.buffer(buffer_deg).bounds
        kept = [header]
        for line in lines:
            if not line:
                continue
            parts = line.split(",")
            lat, lon = float(parts[i_lat]), float(parts[i_lon])
            if miny <= lat <= maxy and minx <= lon <= maxx:
                kept.append(line)
    df = pd.read_csv(io.StringIO("\n".join(kept)))
    df = df[in_polygon(df["longitude"], df["latitude"], polygon, buffer_deg)]
    out_dir.mkdir(parents=True, exist_ok=True)
    df.to_csv(dest, index=False)
    return dest


def fetch_perimeters(
    bbox: tuple[float, float, float, float] = UTAH_POLYGON.bounds,
    start_year: int = 2015,
    end_year: int = 2024,
    out_path: str | Path | None = None,
    simplify_deg: float = 0.0005,
    page_size: int = 100,
) -> dict:
    """Download fire perimeters (GeoJSON) from the InterAgency Fire Perimeter History service.

    Keeps perimeters whose fire year is in ``[start_year, end_year]`` and that touch ``bbox``
    (min lon, min lat, max lon, max lat). ``simplify_deg`` lets the server simplify shapes
    (0.0005 degree is ~50 m), which keeps the file small without changing matches.

    Returns a GeoJSON FeatureCollection dict; ``IRWINID`` links each perimeter to WFIGS.
    """
    params = {
        "where": f"FIRE_YEAR_INT >= {start_year} AND FIRE_YEAR_INT <= {end_year}",
        "geometry": ",".join(str(v) for v in bbox),
        "geometryType": "esriGeometryEnvelope",
        "inSR": "4326",
        "spatialRel": "esriSpatialRelIntersects",
    }
    total = int(_get_json(PERIMETER_HISTORY_URL, {**params, "returnCountOnly": "true", "f": "json"})["count"])
    features = []
    for offset in range(0, total, page_size):
        page = _get_json(
            PERIMETER_HISTORY_URL,
            {
                **params,
                "outFields": "IRWINID,INCIDENT,GIS_ACRES,FIRE_YEAR_INT,DATE_CUR,UNQE_FIRE_ID,FEATURE_CA,SOURCE",
                "outSR": "4326", "maxAllowableOffset": simplify_deg, "orderByFields": "OBJECTID ASC",
                "resultOffset": offset, "resultRecordCount": page_size, "f": "geojson",
            },
        )
        features.extend(page.get("features", []))
    collection = {"type": "FeatureCollection", "features": features,
                  "metadata": {"source": PERIMETER_HISTORY_URL, "retrieved_utc": _utc_now()}}
    if out_path is not None:
        Path(out_path).parent.mkdir(parents=True, exist_ok=True)
        Path(out_path).write_text(json.dumps(collection), encoding="utf-8")
    return collection


def fetch_power_hourly(
    lat: float,
    lon: float,
    start: str,
    end: str,
    parameters: tuple[str, ...] = ("CLOUD_AMT", "WS10M", "RH2M"),
) -> pd.DataFrame:
    """Hourly NASA POWER weather for one point, in UTC.

    ``start`` and ``end`` are ``YYYYMMDD`` (inclusive). Default parameters: cloud amount (%),
    10 m wind speed (m/s) and 2 m relative humidity (%). POWER values come from a ~50 km
    reanalysis grid, so they describe the area around a fire, not the fire itself.

    Returns a DataFrame indexed by UTC hour with one column per parameter.
    """
    payload = _get_json(
        POWER_HOURLY_URL,
        {"parameters": ",".join(parameters), "community": "RE", "latitude": round(lat, 4),
         "longitude": round(lon, 4), "start": start, "end": end, "format": "JSON",
         "time-standard": "UTC"},
    )
    data = payload["properties"]["parameter"]
    df = pd.DataFrame(data)
    df.index = pd.to_datetime(df.index, format="%Y%m%d%H", utc=True)
    return df.replace(-999.0, np.nan)


__all__ = [
    "FIRMS_SENSORS", "fetch_wfigs_incidents", "fetch_firms_country_year", "fetch_perimeters",
    "fetch_power_hourly",
]
