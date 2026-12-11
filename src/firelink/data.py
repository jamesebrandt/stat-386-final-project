"""Load the processed tables written by ``firelink-build``."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

TABLES = ("incidents", "detections", "sat_fires_snpp", "sat_fires_multi", "incident_matches",
          "links_snpp", "links_snpp_with_rx", "links_multi", "hotspot_cells", "weather_fires_100ac")


def find_processed_dir(start: str | Path | None = None) -> Path:
    """Find ``data/processed`` by walking up from ``start`` (default: current folder)."""
    here = Path(start or Path.cwd()).resolve()
    for folder in (here, *here.parents):
        cand = folder / "data" / "processed"
        if cand.is_dir():
            return cand
    raise FileNotFoundError("Could not find data/processed. Run `uv run firelink-build` from the repo root.")


def load_processed(processed_dir: str | Path | None = None) -> dict[str, object]:
    """Load every processed table into a dict of DataFrames (plus ``"perimeters"`` as GeoJSON).

    Tables that have not been built (for example the optional weather table) are skipped.
    """
    d = Path(processed_dir) if processed_dir else find_processed_dir()
    out: dict[str, object] = {}
    for name in TABLES:
        p = d / f"{name}.parquet"
        if p.exists():
            out[name] = pd.read_parquet(p)
    perim = d / "perimeters_ut.geojson"
    if perim.exists():
        out["perimeters"] = json.loads(perim.read_text())
    return out
