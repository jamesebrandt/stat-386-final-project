"""firelink: link NASA FIRMS satellite fire detections to wildfire incident records.

Typical use::

    import firelink as fl

    tables = fl.build()  # requests WFIGS/perimeters; FIRMS JSON is bundled
    by_size = tables["incidents"].merge(tables["incident_matches"], on="incident_id")
    fl.rate_table(by_size, "size_class")

Sign convention: ``sat_lead_hours`` = discovery time minus first satellite detection, so
positive values mean the satellite saw the fire first.
"""

from .acquire import fetch_perimeters, fetch_wfigs_incidents
from .analyze import (
    label_satellite_fires,
    lead_time_table,
    rate_table,
    recurring_hotspots,
    wilson_interval,
)
from .clean import (
    SIZE_LABELS,
    clean_detections,
    clean_incidents,
    load_firms,
    load_wfigs_json,
    size_class,
)
from .data import load_processed
from .events import build_satellite_fires, link_detections, summarize_satellite_fires
from .geo import UTAH_POLYGON, haversine_km, in_polygon
from .match import match_fires_to_incidents, perimeters_by_incident
from .build import build

__version__ = "0.1.0"

__all__ = [
    "SIZE_LABELS", "UTAH_POLYGON", "build_satellite_fires", "clean_detections", "clean_incidents",
    "build", "fetch_perimeters",
    "fetch_wfigs_incidents", "haversine_km", "in_polygon", "label_satellite_fires", "lead_time_table",
    "link_detections", "load_firms", "load_processed", "load_wfigs_json", "match_fires_to_incidents",
    "perimeters_by_incident", "rate_table", "recurring_hotspots",
    "size_class", "summarize_satellite_fires", "wilson_interval",
]
