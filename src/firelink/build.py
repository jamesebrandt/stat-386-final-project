"""Build analysis tables from the bundled FIRMS archive and current WFIGS sources.

``build()`` returns DataFrames in memory. Pass ``output_dir`` to also save them.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import acquire, analyze, clean, events, match

def build(start_year: int = 2015, end_year: int = 2024,
          output_dir: str | Path | None = None) -> dict[str, object]:
    """Build and return tables in memory; optionally save copies under ``output_dir``."""
    print("[firelink] requesting WFIGS wildfire records", flush=True)
    raw_incidents = acquire.fetch_wfigs_incidents(start=f"{start_year}-01-01",
        end_exclusive=f"{end_year + 1}-01-01", categories=("WF",))
    print("[firelink] requesting fire perimeters", flush=True)
    perim_geojson = acquire.fetch_perimeters(start_year=start_year, end_year=end_year)
    print("[firelink] cleaning incidents", flush=True)
    incidents = clean.clean_incidents(raw_incidents)
    incidents = incidents[incidents["year"].between(start_year, end_year)].reset_index(drop=True)
    wf = incidents[incidents["type_category"] == "WF"].reset_index(drop=True)

    keep_ids = set(match._norm_id(incidents["incident_id"]))
    perim_geojson["features"] = [
        feature for feature in perim_geojson["features"]
        if str((feature.get("properties") or {}).get("IRWINID", "")).strip("{}").upper() in keep_ids
    ]

    print("[firelink] cleaning detections", flush=True)
    det = clean.clean_detections(clean.load_firms())
    det = det.reset_index(drop=True)
    det["detection_id"] = np.arange(len(det))
    det = det[det["year"].between(start_year, end_year)].reset_index(drop=True)

    perims = match.perimeters_by_incident(perim_geojson)

    print("[firelink] building satellite fires", flush=True)
    fire_px = det["type"] == 0  # presumed vegetation fires only
    det_snpp, fires_snpp = events.build_satellite_fires(det[fire_px], link_km=1.5, link_hours=72)
    det = det.merge(det_snpp[["detection_id", "sat_fire_id"]].rename(columns={"sat_fire_id": "sat_fire_snpp"}),
                    on="detection_id", how="left")

    print("[firelink] matching", flush=True)
    links, matches = match.match_fires_to_incidents(fires_snpp, det_snpp, wf, perimeters=perims)
    matches["scenario"] = "snpp"
    print(f"[firelink] snpp: {matches['matched'].sum():,} of {len(matches):,} records matched", flush=True)

    # Label S-NPP satellite fires.
    cells, recurring_mask = analyze.recurring_hotspots(det[fire_px])
    det["recurring_cell"] = False
    det.loc[fire_px[fire_px].index, "recurring_cell"] = recurring_mask.values
    share = det.dropna(subset=["sat_fire_snpp"]).groupby("sat_fire_snpp")["recurring_cell"].mean()
    recurring_ids = share[share > 0.5].index.astype(int)
    fires_snpp["label"] = analyze.label_satellite_fires(fires_snpp, links, recurring_ids).values
    assigned = links[links["assigned"]].set_index("sat_fire_id")["incident_id"]
    fires_snpp["incident_id"] = fires_snpp["sat_fire_id"].map(assigned)

    tables = {"incidents": incidents, "detections": det, "sat_fires_snpp": fires_snpp,
              "incident_matches": matches, "links_snpp": links, "hotspot_cells": cells,
              "perimeters": perim_geojson}
    if output_dir is not None:
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        for name, table in tables.items():
            if name == "perimeters":
                import json
                (out / "perimeters_ut.geojson").write_text(json.dumps(table), encoding="utf-8")
            else:
                table.to_parquet(out / f"{name}.parquet", index=False)

    print("[firelink] done", flush=True)
    return tables


def main(argv: list[str] | None = None) -> None:
    """Command-line entry point (``firelink-build``)."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--start-year", type=int, default=2015)
    ap.add_argument("--end-year", type=int, default=2024)
    ap.add_argument("--output-dir", help="optional folder for Parquet and GeoJSON outputs")
    args = ap.parse_args(argv)
    tables = build(args.start_year, args.end_year, output_dir=args.output_dir)
    for name, table in tables.items():
        count = len(table["features"]) if name == "perimeters" else len(table)
        print(f"  {name}: {count:,} {'features' if name == 'perimeters' else 'rows'}")
    if args.output_dir:
        print(f"Saved tables to {args.output_dir}")


if __name__ == "__main__":
    main()
