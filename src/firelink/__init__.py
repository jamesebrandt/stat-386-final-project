"""firelink: link NASA FIRMS satellite fire detections to wildfire incident records.

Typical use::

    import firelink as fl

    incidents = fl.clean_incidents(fl.load_wfigs_json("wfigs.json"))
    detections = fl.clean_detections(fl.load_firms("firms.csv"))
    det, fires = fl.build_satellite_fires(detections[detections["type"] == 0])
    links, summary = fl.match_fires_to_incidents(fires, det, incidents)
    fl.rate_table(summary.merge(incidents, on="incident_id"), "size_class")

Sign convention: ``sat_lead_hours`` = discovery time minus first satellite detection, so
positive values mean the satellite saw the fire first.
"""

from .acquire import (
    fetch_firms_country_year,
    fetch_perimeters,
    fetch_power_hourly,
    fetch_wfigs_incidents,
)
from .analyze import (
    count_overpasses,
    label_satellite_fires,
    lead_time_table,
    overpass_local_hours,
    rate_table,
    recurring_hotspots,
    wilson_interval,
)
from .clean import (
    SIZE_LABELS,
    clean_detections,
    clean_incidents,
    combine_detections,
    load_firms,
    load_wfigs_json,
    size_class,
)
from .data import load_processed
from .events import build_satellite_fires, link_detections, summarize_satellite_fires
from .geo import UTAH_POLYGON, haversine_km, in_polygon
from .match import match_fires_to_incidents, perimeters_by_incident, point_match

__version__ = "0.1.0"

__all__ = [
    "SIZE_LABELS", "UTAH_POLYGON", "build_satellite_fires", "clean_detections", "count_overpasses", "clean_incidents",
    "combine_detections", "fetch_firms_country_year", "fetch_perimeters", "fetch_power_hourly",
    "fetch_wfigs_incidents", "haversine_km", "in_polygon", "label_satellite_fires", "lead_time_table",
    "link_detections", "load_firms", "load_processed", "load_wfigs_json", "match_fires_to_incidents",
    "overpass_local_hours", "perimeters_by_incident", "point_match", "rate_table", "recurring_hotspots",
    "size_class", "summarize_satellite_fires", "wilson_interval",
]
