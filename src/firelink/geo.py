"""Small geometry helpers: distances, 3-D coordinates for fast neighbor search, and Utah's outline.

All coordinates are WGS84 longitude/latitude in decimal degrees.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry import Polygon

EARTH_RADIUS_KM = 6371.0088

# Utah's border as (longitude, latitude) vertices, including the notch where
# Wyoming takes the northeast corner (north of 41 N and east of 111.047 W).
UTAH_POLYGON = Polygon(
    [
        (-114.0528, 37.0000),
        (-109.0452, 37.0000),
        (-109.0452, 41.0000),
        (-111.0469, 41.0000),
        (-111.0469, 42.0016),
        (-114.0528, 42.0016),
    ]
)


def to_xyz_km(lat, lon) -> np.ndarray:
    """Convert latitude/longitude (degrees) to 3-D Cartesian points on a sphere, in km.

    Straight-line (chord) distance between two of these points is within 0.01% of the
    great-circle distance for points closer than ~50 km, so a KD-tree on these points
    gives fast, accurate "everything within r km" searches.

    Returns an array of shape (n, 3).
    """
    lat_r = np.radians(np.asarray(lat, dtype=float))
    lon_r = np.radians(np.asarray(lon, dtype=float))
    return EARTH_RADIUS_KM * np.column_stack(
        [np.cos(lat_r) * np.cos(lon_r), np.cos(lat_r) * np.sin(lon_r), np.sin(lat_r)]
    )


def haversine_km(lat1, lon1, lat2, lon2):
    """Great-circle distance in km between points (scalars or arrays, degrees)."""
    lat1, lon1, lat2, lon2 = (np.radians(np.asarray(v, dtype=float)) for v in (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(a))


def in_polygon(lon, lat, polygon=UTAH_POLYGON, buffer_deg: float = 0.0) -> np.ndarray:
    """Return a boolean array: is each (lon, lat) point inside ``polygon``?

    ``buffer_deg`` grows the polygon by that many degrees (about 1.1 km per 0.01 degree)
    to tolerate points that fall right on a border.
    """
    shape = polygon.buffer(buffer_deg) if buffer_deg else polygon
    return shapely.contains_xy(shape, np.asarray(lon, dtype=float), np.asarray(lat, dtype=float))


def acres_to_radius_km(acres) -> np.ndarray:
    """Radius (km) of a circle with the given area in acres. Missing or negative areas give 0."""
    area_km2 = np.clip(np.nan_to_num(np.asarray(acres, dtype=float)), 0, None) * 0.00404686
    return np.sqrt(area_km2 / np.pi)
