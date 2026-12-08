"""Load and tidy the raw sources into consistent tables.

Two tables come out of this module:

- **incidents**: one row per WFIGS record (wildfire or prescribed fire), with UTC times,
  final size, cause, landowner, and a size class.
- **detections**: one row per satellite fire pixel from any FIRMS sensor, with a UTC
  timestamp, sensor name, confidence class, fire radiative power (FRP, megawatts) and
  the FIRMS ``type`` flag (0 = presumed vegetation fire, 2 = other static land source, 3 = offshore).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

LOCAL_TZ = "America/Denver"

SIZE_BINS = [0, 0.25, 1, 10, 100, 1000, np.inf]
SIZE_LABELS = ["≤0.25 ac", "0.25–1 ac", "1–10 ac", "10–100 ac", "100–1,000 ac", "1,000+ ac"]

FIRMS_TYPE_LABELS = {0: "vegetation fire", 1: "volcano", 2: "static land source", 3: "offshore"}

# FIRMS 'satellite' codes in the country CSVs (the archive JSON spells out 'SNPP').
SATELLITE_NAMES = {
    "N": "S-NPP", "SNPP": "S-NPP", "1": "NOAA-20", "N20": "NOAA-20", "J1": "NOAA-20",
    "T": "Terra", "Terra": "Terra", "A": "Aqua", "Aqua": "Aqua",
}

# Nominal pixel size at nadir, km (VIIRS I-band 375 m, MODIS 1 km).
PIXEL_KM = {"VIIRS": 0.375, "MODIS": 1.0}

INCIDENT_COLUMNS = {
    "IrwinID": "incident_id",
    "UniqueFireIdentifier": "unique_fire_id",
    "IncidentName": "name",
    "IncidentTypeCategory": "type_category",
    "FireDiscoveryDateTime": "discovery_utc",
    "ContainmentDateTime": "containment_utc",
    "FireOutDateTime": "out_utc",
    "IncidentSize": "final_acres",
    "DiscoveryAcres": "discovery_acres",
    "FireCause": "cause",
    "POOLandownerKind": "landowner_kind",
    "POOLandownerCategory": "landowner_category",
    "POOProtectingAgency": "protecting_agency",
    "POOCounty": "county",
    "geometry_latitude": "lat",
    "geometry_longitude": "lon",
}


def size_class(acres) -> pd.Categorical:
    """Bin final fire size (acres) into the project's six size classes."""
    return pd.cut(pd.Series(acres, dtype=float), SIZE_BINS, labels=SIZE_LABELS, include_lowest=True)


def load_wfigs_json(path: str | Path) -> pd.DataFrame:
    """Read a WFIGS JSON bundle (``{"metadata": ..., "records": [...]}``) into a DataFrame."""
    with Path(path).open(encoding="utf-8") as f:
        payload = json.load(f)
    return pd.DataFrame(payload["records"] if isinstance(payload, dict) else payload)


def clean_incidents(raw: pd.DataFrame) -> pd.DataFrame:
    """Tidy raw WFIGS records into the incidents table.

    Steps (each is a choice we document in the report):
    - keep the columns in ``INCIDENT_COLUMNS`` and give them short snake_case names;
    - parse times as UTC; add local (America/Denver) discovery hour, month and year;
    - drop records with no location or no discovery time (they cannot be matched);
    - drop exact duplicate IRWIN IDs (keep the first);
    - add ``size_class`` from final size and ``active_end_utc`` = fire-out time, else
      containment time, else discovery + 1 day (used as the end of the matching window).
    """
    keep = [c for c in INCIDENT_COLUMNS if c in raw.columns]
    df = raw[keep].rename(columns=INCIDENT_COLUMNS).copy()
    for col in ("discovery_utc", "containment_utc", "out_utc"):
        if col in df:
            df[col] = pd.to_datetime(df[col], utc=True, errors="coerce")
    df["final_acres"] = pd.to_numeric(df["final_acres"], errors="coerce")
    df = df.dropna(subset=["lat", "lon", "discovery_utc"])
    df = df.drop_duplicates(subset="incident_id", keep="first").reset_index(drop=True)

    local = df["discovery_utc"].dt.tz_convert(LOCAL_TZ)
    df["discovery_local_hour"] = local.dt.hour + local.dt.minute / 60
    df["month"] = local.dt.month
    df["year"] = local.dt.year
    df["size_class"] = size_class(df["final_acres"]).values
    end = df["out_utc"].fillna(df["containment_utc"])
    end = end.where(end >= df["discovery_utc"])  # a few records end before they start
    df["active_end_utc"] = end.fillna(df["discovery_utc"] + pd.Timedelta(days=1))
    df["active_days"] = (df["active_end_utc"] - df["discovery_utc"]).dt.total_seconds() / 86400
    return df


def load_firms(path: str | Path) -> pd.DataFrame:
    """Read a FIRMS file (archive JSON or country CSV) without changing it."""
    path = Path(path)
    if path.suffix == ".json":
        return pd.read_json(path, dtype={"acq_time": str, "type": int})
    return pd.read_csv(path, dtype={"acq_time": str, "satellite": str})


def _confidence_class(conf: pd.Series) -> pd.Series:
    """VIIRS uses l/n/h; MODIS uses 0-100 (FIRMS: <30 low, 30-79 nominal, >=80 high)."""
    as_num = pd.to_numeric(conf, errors="coerce")
    num_class = pd.cut(as_num, [-1, 29, 79, 100], labels=["low", "nominal", "high"]).astype(object)
    letter = conf.astype(str).str.lower().map({"l": "low", "n": "nominal", "h": "high"})
    return letter.fillna(pd.Series(num_class, index=conf.index))


def clean_detections(raw: pd.DataFrame) -> pd.DataFrame:
    """Tidy one FIRMS file into the detections table.

    Adds ``acq_utc`` (timestamp), ``satellite`` (S-NPP, NOAA-20, Terra, Aqua), ``instrument``
    (VIIRS or MODIS), ``confidence_class``, ``brightness_k`` (mid-infrared brightness
    temperature, kelvin), ``pixel_km``, local acquisition hour, and ``firms_type`` label.
    """
    df = raw.copy()
    hhmm = df["acq_time"].astype(str).str.zfill(4)
    df["acq_utc"] = pd.to_datetime(df["acq_date"].astype(str) + " " + hhmm, format="%Y-%m-%d %H%M", utc=True)
    df["satellite"] = df["satellite"].astype(str).map(SATELLITE_NAMES).fillna(df["satellite"].astype(str))
    df["instrument"] = np.where(df["satellite"].isin(["Terra", "Aqua"]), "MODIS", "VIIRS")
    df["confidence_class"] = _confidence_class(df["confidence"])
    bright_col = "bright_ti4" if "bright_ti4" in df else "brightness"
    df["brightness_k"] = pd.to_numeric(df[bright_col], errors="coerce")
    df["pixel_km"] = df["instrument"].map(PIXEL_KM)
    df["type"] = pd.to_numeric(df["type"], errors="coerce").astype("Int64")
    df["firms_type"] = df["type"].map(FIRMS_TYPE_LABELS)
    local = df["acq_utc"].dt.tz_convert(LOCAL_TZ)
    df["acq_local_hour"] = local.dt.hour + local.dt.minute / 60
    df["month"] = local.dt.month
    df["year"] = local.dt.year
    cols = ["latitude", "longitude", "acq_utc", "satellite", "instrument", "confidence_class", "frp",
            "brightness_k", "scan", "track", "daynight", "type", "firms_type", "pixel_km",
            "acq_local_hour", "month", "year"]
    return df[cols].rename(columns={"latitude": "lat", "longitude": "lon"}).reset_index(drop=True)


def combine_detections(frames: list[pd.DataFrame]) -> pd.DataFrame:
    """Stack cleaned detection tables, drop exact duplicates, sort by time, and add ``detection_id``."""
    df = pd.concat(frames, ignore_index=True)
    df = df.drop_duplicates(subset=["lat", "lon", "acq_utc", "satellite"]).sort_values("acq_utc")
    df = df.reset_index(drop=True)
    df.insert(0, "detection_id", np.arange(len(df)))
    return df
