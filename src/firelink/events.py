"""Group satellite fire pixels into "satellite fires" (events).

A satellite sees a fire as one or more hot pixels per overpass. Two pixels belong to the
same satellite fire when they are within ``link_km`` of each other and their overpasses
are within ``link_hours`` of each other. Links chain: if A links to B and B links to C,
all three are one fire. This is single-linkage clustering in space and time (the
connected components of the "close in space and time" graph).

Trade-off: a small ``link_hours`` splits long fires whenever the satellite misses them for
a while (clouds, smoke, a quiet night); a large one merges separate fires that burn in the
same place weeks apart. The default 72 h bridges a missed day or two.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from .geo import haversine_km, to_xyz_km


def link_detections(detections: pd.DataFrame, link_km: float = 1.5, link_hours: float = 72.0) -> np.ndarray:
    """Return a satellite-fire label (0, 1, 2, ...) for each row of ``detections``.

    ``detections`` needs ``lat``, ``lon`` and ``acq_utc`` columns. Labels are numbered in
    order of each fire's first detection.
    """
    n = len(detections)
    if n == 0:
        return np.array([], dtype=int)
    xyz = to_xyz_km(detections["lat"], detections["lon"])
    hours = (detections["acq_utc"] - detections["acq_utc"].min()).dt.total_seconds().to_numpy() / 3600
    # 4-D search box: space in km, time rescaled so link_hours maps onto link_km.
    pts = np.column_stack([xyz, hours * (link_km / link_hours)])
    pairs = cKDTree(pts).query_pairs(r=link_km, p=np.inf, output_type="ndarray")
    if len(pairs):
        d_space = np.linalg.norm(xyz[pairs[:, 0]] - xyz[pairs[:, 1]], axis=1)
        pairs = pairs[d_space <= link_km]
    graph = coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])) if len(pairs) else ([], ([], [])),
                       shape=(n, n))
    _, labels = connected_components(graph, directed=False)
    # renumber so fire 0 is the earliest
    first_time = pd.Series(hours).groupby(labels).transform("min").to_numpy()
    order = pd.DataFrame({"lab": labels, "t": first_time}).drop_duplicates("lab").sort_values(["t", "lab"])
    remap = dict(zip(order["lab"], range(len(order))))
    return np.vectorize(remap.get)(labels)


def summarize_satellite_fires(detections: pd.DataFrame, id_col: str = "sat_fire_id") -> pd.DataFrame:
    """One row per satellite fire: timing, size in pixels, heat, location and sensors.

    Columns include ``start_utc``/``end_utc``, ``n_detections``, ``n_overpasses`` (distinct
    satellite passes), ``satellites`` (e.g. ``"NOAA-20+S-NPP"``), ``first_satellite``,
    ``frp_sum``/``frp_max``/``frp_first`` (megawatts; ``frp_first`` is the first pass only),
    centroid ``lat``/``lon``, ``lat_first``/``lon_first`` (first-pass centroid),
    ``extent_km`` (largest distance from the centroid), and the local start hour and month.
    """
    det = detections.dropna(subset=[id_col]).copy()
    det["_pass"] = det["satellite"].astype(str) + "@" + det["acq_utc"].astype(str)
    g = det.groupby(id_col)
    out = g.agg(
        start_utc=("acq_utc", "min"), end_utc=("acq_utc", "max"), n_detections=("acq_utc", "size"),
        n_overpasses=("_pass", "nunique"), frp_sum=("frp", "sum"), frp_max=("frp", "max"),
        lat=("lat", "mean"), lon=("lon", "mean"),
        any_high_conf=("confidence_class", lambda s: bool((s == "high").any())),
        all_low_conf=("confidence_class", lambda s: bool((s == "low").all())),
    )
    out["satellites"] = g["satellite"].agg(lambda s: "+".join(sorted(set(s))))
    first = det[det["acq_utc"] == det.groupby(id_col)["acq_utc"].transform("min")]
    fg = first.groupby(id_col)
    out["first_satellite"] = fg["satellite"].agg(lambda s: "+".join(sorted(set(s))))
    out["frp_first"] = fg["frp"].sum()
    out["n_pixels_first"] = fg.size()
    out["lat_first"] = fg["lat"].mean()
    out["lon_first"] = fg["lon"].mean()
    out["daynight_first"] = fg["daynight"].first()
    det = det.join(out[["lat", "lon"]].rename(columns={"lat": "_clat", "lon": "_clon"}), on=id_col)
    det["_dist"] = haversine_km(det["lat"], det["lon"], det["_clat"], det["_clon"])
    out["extent_km"] = det.groupby(id_col)["_dist"].max()
    out["duration_h"] = (out["end_utc"] - out["start_utc"]).dt.total_seconds() / 3600
    local = out["start_utc"].dt.tz_convert("America/Denver")
    out["start_local_hour"] = local.dt.hour + local.dt.minute / 60
    out["month"] = local.dt.month
    out["year"] = local.dt.year
    out.index = out.index.astype(int)
    return out.reset_index()


def build_satellite_fires(
    detections: pd.DataFrame,
    link_km: float = 1.5,
    link_hours: float = 72.0,
    id_col: str = "sat_fire_id",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Cluster detections into satellite fires.

    Parameters
    ----------
    detections : cleaned detections (see :func:`firelink.clean.clean_detections`). Filter it
        first to the pixels you want, usually ``type == 0`` (presumed vegetation fire).
    link_km, link_hours : how close in space and time two pixels must be to share a fire.

    Returns
    -------
    (detections with a new ``id_col`` column, satellite-fire summary table)
    """
    det = detections.reset_index(drop=True).copy()
    det[id_col] = link_detections(det, link_km=link_km, link_hours=link_hours)
    return det, summarize_satellite_fires(det, id_col=id_col)
