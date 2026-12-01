"""Download public NASA FIRMS annual US active-fire CSVs and build a sample preview CSV.

Usage:
    python pull_firms.py [--out-dir DIR] [--preview-out CSV] [--years SPEC] [--sensors S1 S2 ...]

Examples:
    # Download a quick 2023-2025 sample across VIIRS satellites + 2019 MODIS
    python pull_firms.py --years 2023-2025

    # Download the full historical range (MODIS 2003-2019, VIIRS S-NPP 2014-2025, NOAA-20 2018-2025)
    python pull_firms.py --all-years
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
import requests

BASE_URL = "https://firms.modaps.eosdis.nasa.gov/data/country"

DEFAULT_SENSOR_YEARS: dict[str, list[int]] = {
    "viirs-snpp": list(range(2014, 2026)),
    "viirs-jpss1": list(range(2018, 2026)),
    "modis": list(range(2003, 2020)),
}


def parse_years(spec: str) -> list[int]:
    """Parse a year specification like '2023' or '2018-2025' or '2019,2023-2025'."""
    years: set[int] = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            start_s, end_s = part.split("-", 1)
            start, end = int(start_s), int(end_s)
            years.update(range(min(start, end), max(start, end) + 1))
        else:
            years.add(int(part))
    return sorted(years)


def download_firms_file(
    sensor: str,
    year: int,
    out_dir: Path,
    overwrite: bool = False,
    timeout: int = 120,
) -> Path | None:
    """Download one annual NASA FIRMS US CSV; return local path or None if unavailable (404)."""
    filename = f"{sensor}_{year}_United_States.csv"
    dest = out_dir / filename
    if dest.exists() and dest.stat().st_size > 0 and not overwrite:
        print(f"SKIP (exists): {filename}")
        return dest

    url = f"{BASE_URL}/{sensor}/{year}/{filename}"
    resp = requests.get(url, stream=True, timeout=timeout)
    if resp.status_code == 404:
        print(f"MISSING (404): {sensor}/{year}/{filename}")
        return None
    resp.raise_for_status()

    out_dir.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".csv.part")
    with tmp.open("wb") as f:
        for chunk in resp.iter_content(chunk_size=1024 * 256):
            if chunk:
                f.write(chunk)
    tmp.replace(dest)
    size_mb = dest.stat().st_size / (1024 * 1024)
    print(f"DOWNLOADED: {filename} ({size_mb:.1f} MB)")
    return dest


def build_outputs(
    files: list[tuple[str, int, Path]],
    preview_out: Path,
    inventory_out: Path,
    combined_out: Path | None,
    rows_per_file: int = 25,
) -> None:
    """Summarize downloaded FIRMS CSVs and write a lightweight preview CSV for inspection."""
    inventory_rows: list[dict] = []
    preview_frames: list[pd.DataFrame] = []
    combined_frames: list[pd.DataFrame] = []

    for sensor, year, path in files:
        df = pd.read_csv(path, low_memory=False)
        inventory_rows.append(
            {
                "sensor": sensor,
                "year": year,
                "file": path.name,
                "rows": len(df),
                "size_mb": round(path.stat().st_size / (1024 * 1024), 2),
                "columns": ",".join(df.columns),
            }
        )

        # Sample rows evenly across the file so the preview spans different dates/locations
        take = min(rows_per_file, len(df))
        if take > 0:
            sample = df.sample(n=take, random_state=42).copy()
            sample.insert(0, "source_sensor", sensor)
            sample.insert(1, "source_year", year)
            preview_frames.append(sample)

        if combined_out is not None:
            df_tagged = df.copy()
            df_tagged.insert(0, "source_sensor", sensor)
            df_tagged.insert(1, "source_year", year)
            combined_frames.append(df_tagged)

    inventory_out.parent.mkdir(parents=True, exist_ok=True)
    inv_df = pd.DataFrame(inventory_rows)
    inv_df.to_csv(inventory_out, index=False)
    print(f"\nSaved inventory ({len(inv_df)} files) to {inventory_out}")

    if preview_frames:
        preview_out.parent.mkdir(parents=True, exist_ok=True)
        prev_df = pd.concat(preview_frames, ignore_index=True)
        prev_df.to_csv(preview_out, index=False)
        print(f"Saved preview sample ({len(prev_df):,} rows) to {preview_out}")

    if combined_out is not None and combined_frames:
        combined_out.parent.mkdir(parents=True, exist_ok=True)
        comb_df = pd.concat(combined_frames, ignore_index=True)
        comb_df.to_csv(combined_out, index=False)
        print(f"Saved combined CSV ({len(comb_df):,} rows) to {combined_out}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Pull public NASA FIRMS annual US CSVs.")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("scratch/2026-11-30/data"),
        help="Directory for raw downloaded CSVs (gitignored).",
    )
    parser.add_argument(
        "--preview-out",
        type=Path,
        default=Path("scratch/2026-11-30/outputs/firms_sample.csv"),
        help="Path for a small preview CSV so you can inspect the columns and values.",
    )
    parser.add_argument(
        "--inventory-out",
        type=Path,
        default=Path("scratch/2026-11-30/outputs/firms_inventory.csv"),
        help="Path for a per-file summary CSV (row counts, file sizes, columns).",
    )
    parser.add_argument(
        "--combined-out",
        type=Path,
        default=None,
        help="Optional path to save one combined CSV of all pulled files (can be large).",
    )
    parser.add_argument(
        "--sensors",
        nargs="+",
        default=list(DEFAULT_SENSOR_YEARS.keys()),
        choices=list(DEFAULT_SENSOR_YEARS.keys()),
        help="FIRMS sensor datasets to download.",
    )
    parser.add_argument(
        "--years",
        type=str,
        default=None,
        help="Year range/list (e.g. '2023-2025'). Overrides --all-years.",
    )
    parser.add_argument(
        "--all-years",
        action="store_true",
        help="Download each sensor's full default year range (~1 GB total).",
    )
    parser.add_argument(
        "--rows-per-file",
        type=int,
        default=25,
        help="Number of sample rows per downloaded file to include in --preview-out.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Re-download files even if they already exist locally.",
    )
    args = parser.parse_args()

    explicit_years = parse_years(args.years) if args.years else None

    targets: list[tuple[str, int]] = []
    for sensor in args.sensors:
        if explicit_years is not None:
            years = explicit_years
        elif args.all_years:
            years = DEFAULT_SENSOR_YEARS[sensor]
        else:
            # Default: pull the latest year for each selected sensor for a fast starter pull
            years = [DEFAULT_SENSOR_YEARS[sensor][-1]]
        for y in years:
            targets.append((sensor, y))

    downloaded: list[tuple[str, int, Path]] = []
    for sensor, year in targets:
        path = download_firms_file(sensor, year, args.out_dir, overwrite=args.overwrite)
        if path is not None:
            downloaded.append((sensor, year, path))

    if not downloaded:
        raise SystemExit("No FIRMS files were downloaded.")

    build_outputs(
        downloaded,
        preview_out=args.preview_out,
        inventory_out=args.inventory_out,
        combined_out=args.combined_out,
        rows_per_file=args.rows_per_file,
    )


if __name__ == "__main__":
    main()
