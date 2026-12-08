"""Match satellite detections to incident records.

Two methods live here:

1. :func:`match_fires_to_incidents` (the "satellite-first" join): start from satellite fires
   (see :mod:`firelink.events`) and link each one to the incident record it most likely
   belongs to. Handles big fires that move far from their reported origin and long fires
   the satellite sees in several separate pieces.
2. :func:`point_match` (the group's first join, Dec 2): for each incident point, look for any
   pixel within a fixed radius and time window around discovery.

**Sign convention (both methods):** ``sat_lead_hours = discovery time - first satellite
detection``. Positive means the satellite saw the fire *before* it was officially
discovered; negative means after.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import shapely
from scipy.spatial import cKDTree
from shapely.geometry import shape

from .geo import acres_to_radius_km, haversine_km, to_xyz_km

KM_PER_DEG = 111.0


def perimeters_by_incident(geojson: dict) -> dict:
    """Map IRWIN ID (upper case, no braces) -> shapely geometry from a perimeter GeoJSON.

    When an incident has several perimeter features, they are merged.
    """
    out: dict[str, list] = {}
    for feat in geojson.get("features", []):
        irwin = (feat.get("properties") or {}).get("IRWINID")
        if not irwin or not feat.get("geometry"):
            continue
        key = irwin.strip("{}").upper()
        geom = shape(feat["geometry"])
        if not geom.is_valid:  # server-simplified shapes can self-touch; buffer(0) repairs them
            geom = geom.buffer(0)
        if not geom.is_empty:
            out.setdefault(key, []).append(geom)
    return {k: (v[0] if len(v) == 1 else shapely.union_all(v)) for k, v in out.items()}


def _norm_id(s: pd.Series) -> pd.Series:
    return s.astype(str).str.strip("{}").str.upper()


def _ns(times: pd.Series) -> np.ndarray:
    """UTC timestamps -> int64 nanoseconds (fast, timezone-safe comparisons)."""
    return times.dt.tz_convert("UTC").dt.tz_localize(None).astype("datetime64[ns]").astype("int64").to_numpy()


def match_fires_to_incidents(
    fires: pd.DataFrame,
    detections: pd.DataFrame,
    incidents: pd.DataFrame,
    perimeters: dict | None = None,
    id_col: str = "sat_fire_id",
    base_radius_km: float = 2.0,
    size_radius_factor: float = 2.0,
    max_radius_km: float = 25.0,
    before_days: float = 3.0,
    after_days: float = 1.0,
    perimeter_buffer_km: float = 1.0,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Link satellite fires to incident records.

    A satellite fire is a *candidate* for an incident when at least one of its pixels is

    - **close enough in space**: inside the incident's mapped perimeter (grown by
      ``perimeter_buffer_km``), or within a search radius of the incident point. The radius is
      ``base_radius_km`` or ``size_radius_factor`` times the radius of a circle the size of the
      final fire, whichever is bigger (capped at ``max_radius_km``). Big fires spread far from
      where they started, so a fixed 2 km misses them.
    - **close enough in time**: between ``before_days`` before discovery and ``after_days`` after
      the fire's ``active_end_utc`` (fire-out or containment time).

    Each satellite fire is then *assigned* to the one candidate incident whose discovery time is
    closest to the satellite fire's start (ties: nearest). An incident can collect several
    satellite fires (the pieces of one long fire).

    Parameters
    ----------
    fires : output of :func:`firelink.events.summarize_satellite_fires`.
    detections : detections with an ``id_col`` column (from ``build_satellite_fires``).
    incidents : output of :func:`firelink.clean.clean_incidents`.
    perimeters : optional ``{IRWIN ID: shapely geometry}`` from :func:`perimeters_by_incident`.

    Returns
    -------
    links : one row per candidate (incident, satellite fire) pair with ``assigned`` True/False,
        ``dist_km`` (closest pixel to the incident point), ``gap_hours`` (satellite-fire start
        minus discovery) and ``via`` ("perimeter" or "radius").
    summary : one row per incident with ``matched``, ``n_sat_fires``, ``first_detection_utc``,
        ``sat_lead_hours`` (positive = satellite first), ``first_satellite``, ``frp_first``,
        ``n_detections`` and ``frp_max`` over its assigned satellite fires, plus the first
        detection time by each satellite (``first_<satellite>_utc``).
    """
    det = detections.dropna(subset=[id_col]).reset_index(drop=True)
    inc = incidents.reset_index(drop=True)
    tree = cKDTree(to_xyz_km(det["lat"], det["lon"]))
    det_t = _ns(det["acq_utc"])
    radius = np.clip(np.maximum(base_radius_km, size_radius_factor * acres_to_radius_km(inc["final_acres"])),
                     None, max_radius_km)
    inc_xyz = to_xyz_km(inc["lat"], inc["lon"])
    t0 = _ns(inc["discovery_utc"] - pd.Timedelta(days=before_days))
    t1 = _ns(inc["active_end_utc"] + pd.Timedelta(days=after_days))
    ids = _norm_id(inc["incident_id"])
    perimeters = perimeters or {}
    buf_deg = perimeter_buffer_km / KM_PER_DEG

    rows = []
    for i in range(len(inc)):
        poly = perimeters.get(ids.iat[i])
        r = radius[i]
        if poly is not None:
            minx, miny, maxx, maxy = poly.bounds
            corners_km = haversine_km(inc.at[i, "lat"], inc.at[i, "lon"],
                                      np.array([miny, miny, maxy, maxy]), np.array([minx, maxx, minx, maxx]))
            r = max(r, float(corners_km.max()) + perimeter_buffer_km)
        idx = np.asarray(tree.query_ball_point(inc_xyz[i], r=r), dtype=int)
        if idx.size == 0:
            continue
        idx = idx[(det_t[idx] >= t0[i]) & (det_t[idx] <= t1[i])]
        if idx.size == 0:
            continue
        d = haversine_km(inc.at[i, "lat"], inc.at[i, "lon"], det["lat"].to_numpy()[idx], det["lon"].to_numpy()[idx])
        via = np.full(idx.size, "radius", dtype=object)
        if poly is not None:
            inside = shapely.contains_xy(poly.buffer(buf_deg), det["lon"].to_numpy()[idx], det["lat"].to_numpy()[idx])
            near = d <= base_radius_km
            keep = inside | near
            via = np.where(inside, "perimeter", "radius")
            idx, d, via = idx[keep], d[keep], via[keep]
            if idx.size == 0:
                continue
        sub = pd.DataFrame({id_col: det[id_col].to_numpy()[idx], "dist_km": d, "via": via})
        sub = sub.sort_values("dist_km").groupby(id_col, as_index=False).first()
        sub["incident_id"] = inc.at[i, "incident_id"]
        rows.append(sub)

    cols = ["incident_id", id_col, "dist_km", "via", "gap_hours", "assigned"]
    if not rows:
        links = pd.DataFrame(columns=cols)
    else:
        links = pd.concat(rows, ignore_index=True)
        links = links.merge(fires[[id_col, "start_utc"]], on=id_col, how="left")
        links = links.merge(inc[["incident_id", "discovery_utc"]], on="incident_id", how="left")
        links["gap_hours"] = (links["start_utc"] - links["discovery_utc"]).dt.total_seconds() / 3600
        links["_abs_gap"] = links["gap_hours"].abs()
        best = links.sort_values(["_abs_gap", "dist_km"]).groupby(id_col).head(1).index
        links["assigned"] = links.index.isin(best)
        links = links[cols]

    summary = summarize_incident_matches(inc, links, det, fires, id_col=id_col)
    return links, summary


def summarize_incident_matches(incidents, links, detections, fires, id_col: str = "sat_fire_id") -> pd.DataFrame:
    """Per-incident satellite summary from assigned links (see :func:`match_fires_to_incidents`)."""
    inc = incidents[["incident_id", "discovery_utc"]].copy()
    a = links[links["assigned"]] if len(links) else links
    if len(a) == 0:
        inc["matched"] = False
        inc["n_sat_fires"] = 0
        return inc.drop(columns="discovery_utc")
    d = detections.merge(a[["incident_id", id_col]], on=id_col)
    first_t = d.groupby("incident_id")["acq_utc"].min().rename("first_detection_utc")
    d = d.join(first_t, on="incident_id")
    first = d[d["acq_utc"] == d["first_detection_utc"]].groupby("incident_id")
    agg = pd.DataFrame({
        "n_sat_fires": a.groupby("incident_id")[id_col].nunique(),
        "first_detection_utc": first_t,
        "first_satellite": first["satellite"].agg(lambda s: "+".join(sorted(set(s)))),
        "frp_first": first["frp"].sum(),
        "n_pixels_first": first.size(),
        "daynight_first": first["daynight"].first(),
        "n_detections": d.groupby("incident_id").size(),
        "frp_max": d.groupby("incident_id")["frp"].max(),
        "nearest_km": a.groupby("incident_id")["dist_km"].min(),
        "via": a.groupby("incident_id")["via"].agg(lambda s: "perimeter" if (s == "perimeter").any() else "radius"),
    })
    for sat, grp in d.groupby("satellite"):
        col = "first_" + sat.lower().replace("-", "") + "_utc"
        agg[col] = grp.groupby("incident_id")["acq_utc"].min()
    out = inc.merge(agg, left_on="incident_id", right_index=True, how="left")
    out["matched"] = out["first_detection_utc"].notna()
    out["n_sat_fires"] = out["n_sat_fires"].fillna(0).astype(int)
    out["sat_lead_hours"] = (out["discovery_utc"] - out["first_detection_utc"]).dt.total_seconds() / 3600
    return out.drop(columns="discovery_utc")


def point_match(
    incidents: pd.DataFrame,
    detections: pd.DataFrame,
    radius_km: float = 2.0,
    before_hours: float = 48.0,
    after_hours: float = 72.0,
) -> pd.DataFrame:
    """The group's first join: pixels within ``radius_km`` of each incident point and between
    ``before_hours`` before and ``after_hours`` after discovery.

    Ported from ``scratch/2026-12-01/join_utah_wfigs_firms.py`` with the same defaults.
    Returns one row per incident with ``matched``, ``first_detection_utc``, ``sat_lead_hours``
    (positive = satellite first), ``frp_first``, ``n_pixels_first``, ``daynight_first`` and
    ``n_detections`` (all pixels in the window).
    """
    det = detections.reset_index(drop=True)
    inc = incidents.reset_index(drop=True)
    tree = cKDTree(to_xyz_km(det["lat"], det["lon"]))
    neighbors = tree.query_ball_point(to_xyz_km(inc["lat"], inc["lon"]), r=radius_km)
    det_t = _ns(det["acq_utc"])
    disc_t = _ns(inc["discovery_utc"])
    before_ns, after_ns = int(before_hours * 3.6e12), int(after_hours * 3.6e12)
    rows = []
    for i, idx in enumerate(neighbors):
        rec = {"incident_id": inc.at[i, "incident_id"], "matched": False}
        if idx:
            idx = np.asarray(idx)
            ok = (det_t[idx] >= disc_t[i] - before_ns) & (det_t[idx] <= disc_t[i] + after_ns)
            idx = idx[ok]
            if idx.size:
                sub = det.iloc[idx]
                t_first = sub["acq_utc"].min()
                first = sub[sub["acq_utc"] == t_first]
                rec.update(matched=True, first_detection_utc=t_first,
                           sat_lead_hours=(inc.at[i, "discovery_utc"] - t_first).total_seconds() / 3600,
                           frp_first=first["frp"].sum(), n_pixels_first=len(first),
                           daynight_first=first["daynight"].iloc[0], n_detections=len(sub))
        rows.append(rec)
    return pd.DataFrame(rows)
