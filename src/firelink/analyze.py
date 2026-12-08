"""Summaries used by the report, notebooks and app."""

from __future__ import annotations

import numpy as np
import pandas as pd


def wilson_interval(k, n, z: float = 1.96):
    """95% Wilson score interval for a proportion k/n. Works on scalars or arrays; n=0 gives NaN."""
    k = np.asarray(k, dtype=float)
    n = np.asarray(n, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        p = k / n
        denom = 1 + z**2 / n
        center = (p + z**2 / (2 * n)) / denom
        half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denom
    return center - half, center + half


def rate_table(df: pd.DataFrame, by, flag: str = "matched") -> pd.DataFrame:
    """Share of rows where ``flag`` is True, by group, with counts and a 95% Wilson interval.

    Returns columns ``n``, ``k``, ``rate``, ``lo``, ``hi`` indexed by ``by``.
    """
    g = df.groupby(by, observed=True)[flag]
    out = pd.DataFrame({"n": g.size(), "k": g.sum().astype(int)})
    out["rate"] = out["k"] / out["n"]
    out["lo"], out["hi"] = wilson_interval(out["k"], out["n"])
    return out


def lead_time_table(df: pd.DataFrame, by=None, col: str = "sat_lead_hours") -> pd.DataFrame:
    """Median, quartiles and share satellite-first of ``sat_lead_hours`` (positive = satellite first)."""
    d = df.dropna(subset=[col])
    g = d.groupby(by, observed=True)[col] if by is not None else d[col]

    def stats(s):
        return pd.Series({"n": s.size, "median_h": s.median(), "q25_h": s.quantile(0.25),
                          "q75_h": s.quantile(0.75), "share_satellite_first": (s > 0).mean()})

    return g.apply(stats).unstack() if by is not None else stats(g).to_frame().T


def recurring_hotspots(
    detections: pd.DataFrame,
    cell_km: float = 0.75,
    min_years: int = 3,
    min_days: int = 8,
) -> tuple[pd.DataFrame, pd.Series]:
    """Find places that light up again and again across years, which wildfires rarely do.

    Pixels are binned into a grid of ~``cell_km`` cells. A cell is *recurring* when it has
    detections on at least ``min_days`` different days spread over at least ``min_years``
    different years. In Utah these are mostly gas flares, smelters, power plants and
    other industry, plus some farm fields burned every year.

    Returns (cell table with counts and centroid, boolean Series over ``detections`` marking
    pixels in recurring cells).
    """
    lat_step = cell_km / 111.0
    lon_step = cell_km / (111.0 * np.cos(np.radians(detections["lat"].mean())))
    cell = (np.floor(detections["lat"] / lat_step).astype(int).astype(str) + "_"
            + np.floor(detections["lon"] / lon_step).astype(int).astype(str))
    d = detections.assign(_cell=cell.values, _day=detections["acq_utc"].dt.date)
    cells = d.groupby("_cell").agg(n_detections=("lat", "size"), n_days=("_day", "nunique"),
                                   n_years=("year", "nunique"), lat=("lat", "mean"), lon=("lon", "mean"),
                                   frp_median=("frp", "median"), first_year=("year", "min"),
                                   last_year=("year", "max"),
                                   static_flag_share=("type", lambda s: float((s == 2).mean())))
    cells["recurring"] = (cells["n_years"] >= min_years) & (cells["n_days"] >= min_days)
    mask = d["_cell"].map(cells["recurring"]).fillna(False).astype(bool)
    mask.index = detections.index
    return cells.reset_index().rename(columns={"_cell": "cell"}), mask


def label_satellite_fires(
    fires: pd.DataFrame,
    wildfire_links: pd.DataFrame,
    rx_links: pd.DataFrame | None = None,
    recurring_fire_ids=None,
    id_col: str = "sat_fire_id",
) -> pd.Series:
    """Give each satellite fire one label, checked in this order:

    1. ``"wildfire record"`` - assigned to a WFIGS wildfire;
    2. ``"prescribed burn record"`` - assigned to a WFIGS prescribed fire (if ``rx_links`` given);
    3. ``"recurring hot spot"`` - most pixels sit in a recurring cell (likely industry/flare);
    4. ``"single pixel"`` - one detection, nothing matched;
    5. ``"unmatched"`` - everything else.
    """
    lab = pd.Series("unmatched", index=fires[id_col].values, name="label", dtype=object)
    lab[fires["n_detections"].values == 1] = "single pixel"
    if recurring_fire_ids is not None:
        lab[lab.index.isin(list(recurring_fire_ids))] = "recurring hot spot"
    if rx_links is not None and len(rx_links):
        lab[lab.index.isin(rx_links.loc[rx_links["assigned"], id_col])] = "prescribed burn record"
    if len(wildfire_links):
        lab[lab.index.isin(wildfire_links.loc[wildfire_links["assigned"], id_col])] = "wildfire record"
    return lab


def overpass_local_hours(detections: pd.DataFrame) -> pd.DataFrame:
    """Typical local overpass hours for each satellite (median of day and night passes)."""
    d = detections.assign(_dn=np.where(detections["daynight"].eq("D"), "day", "night"))
    return d.groupby(["satellite", "_dn"])["acq_local_hour"].median().unstack()


def count_overpasses(start_utc: pd.Series, end_utc: pd.Series, local_hours=(3.3, 14.35),
                     tz: str = "America/Denver") -> pd.Series:
    """How many nominal overpasses fall between ``start_utc`` and ``end_utc`` for each row.

    ``local_hours`` are the satellite's typical local crossing times (S-NPP over Utah: about
    3:20 am and 2:20 pm; see :func:`overpass_local_hours`). Real passes drift by about an hour
    over the orbit cycle, so treat a count of 0 as "probably contained before the satellite came by".
    Missing end times give NaN.
    """
    out = []
    for s, e in zip(start_utc, end_utc):
        if pd.isna(s) or pd.isna(e) or e < s:
            out.append(np.nan)
            continue
        # naive local clock times avoid daylight-saving edge cases
        s_loc, e_loc = s.tz_convert(tz).tz_localize(None), e.tz_convert(tz).tz_localize(None)
        days = pd.date_range(s_loc.normalize() - pd.Timedelta(days=1), e_loc.normalize(), freq="D")
        times = [day + pd.Timedelta(hours=h) for day in days for h in local_hours]
        out.append(sum(s_loc <= t <= e_loc for t in times))
    return pd.Series(out, index=getattr(start_utc, "index", None), dtype=float)
