"""Build the analysis dataset from the public sources with one command.

    uv run firelink-build                 # download what is missing, then process
    uv run firelink-build --no-download   # process files already in data/raw/
    uv run firelink-build --weather       # also pull NASA POWER cloud cover for fires >= 100 acres

Outputs go to ``data/processed/`` (see ``data/README.md`` for the data dictionary).
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from . import acquire, analyze, clean, events, match
from .geo import in_polygon

SNPP_ARCHIVE = Path("raw/firms_snpp_utah_archive/fire_archive_SV-C2_858649.json")

# Scenario name -> (description) for the incident_matches table.
SCENARIOS = {
    "point_2km_snpp": "Group's Dec 2 join: S-NPP pixels within 2 km of the point, 48 h before to 72 h after discovery",
    "fixed_2km_snpp": "Satellite-first join, S-NPP, fixed 2 km radius, no perimeters",
    "snpp": "Satellite-first join, S-NPP, size-scaled radius + perimeters (main analysis)",
    "snpp_with_rx": "Same as snpp, but wildfire and prescribed-fire records compete for each satellite fire",
    "multi": "Satellite-first join, S-NPP + NOAA-20 + MODIS, size-scaled radius + perimeters",
}


def _log(msg: str) -> None:
    print(f"[firelink] {msg}", flush=True)


def download_sources(data_dir: Path, start_year: int, end_year: int) -> None:
    """Download any raw source file that is not already in ``data_dir/raw/downloads``."""
    dl = data_dir / "raw" / "downloads"
    wfigs_path = dl / "wfigs_ut_wf_rx.json"
    if not wfigs_path.exists():
        _log("downloading WFIGS wildfire + prescribed-fire records")
        acquire.fetch_wfigs_incidents(start=f"{start_year}-01-01", end_exclusive=f"{end_year + 1}-01-01",
                                      categories=("WF", "RX"), out_path=wfigs_path)
    for sensor, first_year in (("viirs-jpss1", 2018), ("modis", start_year), ("viirs-snpp", start_year)):
        for year in range(max(first_year, start_year), end_year + 1):
            p = acquire.fetch_firms_country_year(sensor, year, dl / "firms")
            _log(f"FIRMS {sensor} {year}: {'ok' if p else 'not available'}")
    perim_path = dl / "perimeters_ut.geojson"
    if not perim_path.exists():
        _log("downloading fire perimeters")
        acquire.fetch_perimeters(start_year=start_year, end_year=end_year, out_path=perim_path)


def load_detections(data_dir: Path) -> pd.DataFrame:
    """Clean and combine every FIRMS file: the committed S-NPP archive plus downloaded NOAA-20 and MODIS.

    S-NPP comes from the archive snapshot when it exists (the group's original download);
    the downloaded S-NPP country files are then only used to check it.
    """
    frames = []
    archive = data_dir / SNPP_ARCHIVE
    if archive.exists():
        frames.append(clean.clean_detections(clean.load_firms(archive)))
    for p in sorted((data_dir / "raw" / "downloads" / "firms").glob("*_clipped.csv")):
        if p.name.startswith("viirs-snpp") and archive.exists():
            continue
        frames.append(clean.clean_detections(clean.load_firms(p)))
    det = clean.combine_detections(frames)
    # same footprint for every sensor: the exact Utah outline (the downloads keep a 1 km margin)
    det = det[in_polygon(det["lon"], det["lat"])].reset_index(drop=True)
    det["detection_id"] = np.arange(len(det))
    return det


def weather_for_incidents(incidents: pd.DataFrame, detections: pd.DataFrame, days: int = 3,
                          pause_s: float = 0.3) -> pd.DataFrame:
    """Cloud cover at S-NPP overpass times over each fire's first ``days`` days (NASA POWER).

    Overpass hours are the median S-NPP day and night acquisition hours (UTC) in ``detections``.
    Returns one row per incident: ``cloud_mean`` (%), ``cloudy_pass_share`` (share of passes
    with cloud > 80%), ``wind_max`` (m/s), ``rh_min`` (%).
    """
    snpp = detections[detections["satellite"] == "S-NPP"]
    hours = snpp.groupby("daynight")["acq_utc"].apply(lambda s: int(round(s.dt.hour.median()))).to_dict()
    rows = []
    for _, r in incidents.iterrows():
        start = r["discovery_utc"].floor("D")
        end = start + pd.Timedelta(days=days)
        try:
            w = acquire.fetch_power_hourly(r["lat"], r["lon"], start.strftime("%Y%m%d"), end.strftime("%Y%m%d"))
        except RuntimeError as exc:
            _log(f"weather failed for {r['incident_id']}: {exc}")
            continue
        w = w[(w.index >= r["discovery_utc"]) & (w.index <= r["discovery_utc"] + pd.Timedelta(days=days))]
        passes = w[w.index.hour.isin(list(hours.values()))]
        rows.append({"incident_id": r["incident_id"], "cloud_mean": passes["CLOUD_AMT"].mean(),
                     "cloudy_pass_share": (passes["CLOUD_AMT"] > 80).mean(), "n_passes": len(passes),
                     "wind_max": w["WS10M"].max(), "rh_min": w["RH2M"].min()})
        time.sleep(pause_s)
    return pd.DataFrame(rows)


def build(data_dir: str | Path = "data", start_year: int = 2015, end_year: int = 2024,
          download: bool = True, weather: bool = False) -> dict[str, Path]:
    """Run the whole pipeline and write the processed tables. Returns {name: path}."""
    data_dir = Path(data_dir)
    out = data_dir / "processed"
    out.mkdir(parents=True, exist_ok=True)
    if download:
        download_sources(data_dir, start_year, end_year)
    dl = data_dir / "raw" / "downloads"

    _log("cleaning incidents")
    incidents = clean.clean_incidents(clean.load_wfigs_json(dl / "wfigs_ut_wf_rx.json"))
    incidents = incidents[incidents["year"].between(start_year, end_year)].reset_index(drop=True)
    wf = incidents[incidents["type_category"] == "WF"].reset_index(drop=True)

    _log("cleaning detections")
    det = load_detections(data_dir)
    det = det[det["year"].between(start_year, end_year)].reset_index(drop=True)

    perim_geojson = json.loads((dl / "perimeters_ut.geojson").read_text())
    perims = match.perimeters_by_incident(perim_geojson)

    _log("building satellite fires")
    fire_px = det["type"] == 0  # presumed vegetation fires only
    snpp_px = fire_px & (det["satellite"] == "S-NPP")
    det_snpp, fires_snpp = events.build_satellite_fires(det[snpp_px], link_km=1.5, link_hours=72)
    det_multi, fires_multi = events.build_satellite_fires(det[fire_px], link_km=2.0, link_hours=72)
    det = det.merge(det_snpp[["detection_id", "sat_fire_id"]].rename(columns={"sat_fire_id": "sat_fire_snpp"}),
                    on="detection_id", how="left")
    det = det.merge(det_multi[["detection_id", "sat_fire_id"]].rename(columns={"sat_fire_id": "sat_fire_multi"}),
                    on="detection_id", how="left")

    _log("matching")
    results, links_out = [], {}
    # the group's Dec 2 join also dropped low-confidence pixels; keep that so it is a faithful baseline
    pm = match.point_match(wf, det[snpp_px & (det["confidence_class"] != "low")])
    results.append(pm.assign(scenario="point_2km_snpp"))
    runs = {
        "fixed_2km_snpp": (fires_snpp, det_snpp, wf, dict(size_radius_factor=0.0, perimeters=None)),
        "snpp": (fires_snpp, det_snpp, wf, dict(perimeters=perims)),
        "snpp_with_rx": (fires_snpp, det_snpp, incidents, dict(perimeters=perims)),
        "multi": (fires_multi, det_multi, wf, dict(perimeters=perims)),
    }
    for name, (fires, d, inc, kw) in runs.items():
        links, summary = match.match_fires_to_incidents(fires, d, inc, **kw)
        links_out[name] = links
        results.append(summary.assign(scenario=name))
        _log(f"{name}: {summary['matched'].sum():,} of {len(summary):,} records matched")
    matches = pd.concat(results, ignore_index=True)

    # labels for satellite fires (S-NPP and multi-sensor)
    cells, recurring_mask = analyze.recurring_hotspots(det[fire_px])
    det["recurring_cell"] = False
    det.loc[fire_px[fire_px].index, "recurring_cell"] = recurring_mask.values
    for fires, col, links_wf, links_all in ((fires_snpp, "sat_fire_snpp", links_out["snpp"], links_out["snpp_with_rx"]),
                                            (fires_multi, "sat_fire_multi", links_out["multi"], None)):
        share = det.dropna(subset=[col]).groupby(col)["recurring_cell"].mean()
        recurring_ids = share[share > 0.5].index.astype(int)
        rx_ids = incidents.loc[incidents["type_category"] == "RX", "incident_id"]
        rx_links = None
        if links_all is not None:
            rx_links = links_all[links_all["incident_id"].isin(rx_ids)]
        fires["label"] = analyze.label_satellite_fires(fires, links_wf, None, recurring_ids).values
        if rx_links is not None:
            fires["label_with_rx"] = analyze.label_satellite_fires(fires, links_wf, rx_links, recurring_ids).values
        a = links_wf[links_wf["assigned"]].set_index("sat_fire_id")["incident_id"]
        fires["incident_id"] = fires["sat_fire_id"].map(a)

    paths = {
        "incidents": out / "incidents.parquet",
        "detections": out / "detections.parquet",
        "sat_fires_snpp": out / "sat_fires_snpp.parquet",
        "sat_fires_multi": out / "sat_fires_multi.parquet",
        "incident_matches": out / "incident_matches.parquet",
        "links_snpp": out / "links_snpp.parquet",
        "links_snpp_with_rx": out / "links_snpp_with_rx.parquet",
        "links_multi": out / "links_multi.parquet",
        "hotspot_cells": out / "hotspot_cells.parquet",
        "perimeters": out / "perimeters_ut.geojson",
    }
    incidents.to_parquet(paths["incidents"], index=False)
    det.to_parquet(paths["detections"], index=False)
    fires_snpp.to_parquet(paths["sat_fires_snpp"], index=False)
    fires_multi.to_parquet(paths["sat_fires_multi"], index=False)
    matches.to_parquet(paths["incident_matches"], index=False)
    for name in ("snpp", "snpp_with_rx", "multi"):
        links_out[name].to_parquet(paths[f"links_{name}"], index=False)
    cells.to_parquet(paths["hotspot_cells"], index=False)
    keep_ids = set(match._norm_id(incidents["incident_id"]))
    perim_geojson["features"] = [f for f in perim_geojson["features"]
                                 if str((f.get("properties") or {}).get("IRWINID", "")).strip("{}").upper() in keep_ids]
    paths["perimeters"].write_text(json.dumps(perim_geojson))

    if weather:
        big = wf[wf["final_acres"] >= 100]
        _log(f"pulling NASA POWER weather for {len(big)} fires >= 100 acres (slow)")
        w = weather_for_incidents(big, det)
        paths["weather"] = out / "weather_fires_100ac.parquet"
        w.to_parquet(paths["weather"], index=False)
    _log("done")
    return paths


def main(argv: list[str] | None = None) -> None:
    """Command-line entry point (``firelink-build``)."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-dir", default="data")
    ap.add_argument("--start-year", type=int, default=2015)
    ap.add_argument("--end-year", type=int, default=2024)
    ap.add_argument("--no-download", action="store_true", help="only use files already downloaded")
    ap.add_argument("--weather", action="store_true", help="also pull NASA POWER weather for fires >= 100 acres")
    args = ap.parse_args(argv)
    paths = build(args.data_dir, args.start_year, args.end_year, download=not args.no_download, weather=args.weather)
    for k, p in paths.items():
        print(f"  {k}: {p}")


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
