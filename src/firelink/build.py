"""Build the analysis dataset from the public sources with one command.

    uv run firelink-build                 # download what is missing, then process
    uv run firelink-build --no-download   # process files already in data/raw/

Outputs go to ``data/processed/`` (see ``data/README.md`` for the data dictionary).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import acquire, analyze, clean, events, match
from .geo import in_polygon

SNPP_ARCHIVE = Path("raw/firms_snpp_utah_archive/fire_archive_SV-C2_858649.json")

OBSOLETE_OUTPUTS = ("sat_fires_multi.parquet", "links_multi.parquet", "links_snpp_with_rx.parquet",
                    "weather_fires_100ac.parquet")


def _log(msg: str) -> None:
    print(f"[firelink] {msg}", flush=True)


def download_sources(data_dir: Path, start_year: int, end_year: int) -> None:
    """Download any raw source file that is not already in ``data_dir/raw/downloads``."""
    dl = data_dir / "raw" / "downloads"
    wfigs_path = dl / "wfigs_ut_wf.json"
    if not wfigs_path.exists():
        _log("downloading WFIGS wildfire records")
        acquire.fetch_wfigs_incidents(start=f"{start_year}-01-01", end_exclusive=f"{end_year + 1}-01-01",
                                      categories=("WF",), out_path=wfigs_path)
    perim_path = dl / "perimeters_ut.geojson"
    if not perim_path.exists():
        _log("downloading fire perimeters")
        acquire.fetch_perimeters(start_year=start_year, end_year=end_year, out_path=perim_path)


def load_detections(data_dir: Path) -> pd.DataFrame:
    """Load AJ's committed Utah S-NPP archive and clean it for analysis."""
    archive = data_dir / SNPP_ARCHIVE
    if not archive.exists():
        raise FileNotFoundError(f"Required S-NPP archive not found: {archive}")
    det = clean.clean_detections(clean.load_firms(archive))
    det = det[in_polygon(det["lon"], det["lat"])].reset_index(drop=True)
    det["detection_id"] = np.arange(len(det))
    return det


def build(data_dir: str | Path = "data", start_year: int = 2015, end_year: int = 2024,
          download: bool = True) -> dict[str, Path]:
    """Run the whole pipeline and write the processed tables. Returns {name: path}."""
    data_dir = Path(data_dir)
    out = data_dir / "processed"
    out.mkdir(parents=True, exist_ok=True)
    for name in OBSOLETE_OUTPUTS:
        stale = out / name
        if stale.exists():
            stale.unlink()
    if download:
        download_sources(data_dir, start_year, end_year)
    dl = data_dir / "raw" / "downloads"

    _log("cleaning incidents")
    incidents = clean.clean_incidents(clean.load_wfigs_json(dl / "wfigs_ut_wf.json"))
    incidents = incidents[incidents["year"].between(start_year, end_year)].reset_index(drop=True)
    wf = incidents[incidents["type_category"] == "WF"].reset_index(drop=True)

    _log("cleaning detections")
    det = load_detections(data_dir)
    det = det[det["year"].between(start_year, end_year)].reset_index(drop=True)

    perim_geojson = json.loads((dl / "perimeters_ut.geojson").read_text())
    perims = match.perimeters_by_incident(perim_geojson)

    _log("building satellite fires")
    fire_px = det["type"] == 0  # presumed vegetation fires only
    snpp_px = fire_px
    det_snpp, fires_snpp = events.build_satellite_fires(det[snpp_px], link_km=1.5, link_hours=72)
    det = det.merge(det_snpp[["detection_id", "sat_fire_id"]].rename(columns={"sat_fire_id": "sat_fire_snpp"}),
                    on="detection_id", how="left")

    _log("matching")
    results, links_out = [], {}
    runs = {"snpp": (fires_snpp, det_snpp, wf, dict(perimeters=perims))}
    for name, (fires, d, inc, kw) in runs.items():
        links, summary = match.match_fires_to_incidents(fires, d, inc, **kw)
        links_out[name] = links
        results.append(summary.assign(scenario=name))
        _log(f"{name}: {summary['matched'].sum():,} of {len(summary):,} records matched")
    matches = pd.concat(results, ignore_index=True)

    # Label S-NPP satellite fires.
    cells, recurring_mask = analyze.recurring_hotspots(det[fire_px])
    det["recurring_cell"] = False
    det.loc[fire_px[fire_px].index, "recurring_cell"] = recurring_mask.values
    for fires, col, links_wf in ((fires_snpp, "sat_fire_snpp", links_out["snpp"]),):
        share = det.dropna(subset=[col]).groupby(col)["recurring_cell"].mean()
        recurring_ids = share[share > 0.5].index.astype(int)
        fires["label"] = analyze.label_satellite_fires(fires, links_wf, recurring_ids).values
        a = links_wf[links_wf["assigned"]].set_index("sat_fire_id")["incident_id"]
        fires["incident_id"] = fires["sat_fire_id"].map(a)

    paths = {
        "incidents": out / "incidents.parquet",
        "detections": out / "detections.parquet",
        "sat_fires_snpp": out / "sat_fires_snpp.parquet",
        "incident_matches": out / "incident_matches.parquet",
        "links_snpp": out / "links_snpp.parquet",
        "hotspot_cells": out / "hotspot_cells.parquet",
        "perimeters": out / "perimeters_ut.geojson",
    }
    incidents.to_parquet(paths["incidents"], index=False)
    det.to_parquet(paths["detections"], index=False)
    fires_snpp.to_parquet(paths["sat_fires_snpp"], index=False)
    matches.to_parquet(paths["incident_matches"], index=False)
    links_out["snpp"].to_parquet(paths["links_snpp"], index=False)
    cells.to_parquet(paths["hotspot_cells"], index=False)
    keep_ids = set(match._norm_id(incidents["incident_id"]))
    perim_geojson["features"] = [f for f in perim_geojson["features"]
                                 if str((f.get("properties") or {}).get("IRWINID", "")).strip("{}").upper() in keep_ids]
    paths["perimeters"].write_text(json.dumps(perim_geojson))

    _log("done")
    return paths


def main(argv: list[str] | None = None) -> None:
    """Command-line entry point (``firelink-build``)."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-dir", default="data")
    ap.add_argument("--start-year", type=int, default=2015)
    ap.add_argument("--end-year", type=int, default=2024)
    ap.add_argument("--no-download", action="store_true", help="only use files already downloaded")
    args = ap.parse_args(argv)
    paths = build(args.data_dir, args.start_year, args.end_year, download=not args.no_download)
    for k, p in paths.items():
        print(f"  {k}: {p}")


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
