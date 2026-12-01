# Scratch: NASA FIRMS pull script and sample CSV (2026-11-30)

**TL;DR:** Added a cross-platform Python script to pull public NASA FIRMS annual US CSVs and exported a 75-row sample preview + inventory CSV.

## Files

- `scripts/pull_firms.py`: Downloads public NASA FIRMS annual US CSVs (`viirs-snpp`, `viirs-jpss1`, `modis`) into `data/` (gitignored) and generates `outputs/firms_inventory.csv` and `outputs/firms_sample.csv`.
- `outputs/firms_inventory.csv`: Row counts, sizes, and column names for the pulled files.
- `outputs/firms_sample.csv`: 75 sample rows (25 per pulled file) across VIIRS S-NPP (2025), VIIRS NOAA-20 (2025), and MODIS (2019).

## Reproduce

```bash
# Starter pull (latest default year per sensor)
uv run --python 3.12 --with pandas --with requests python scratch/2026-11-30/scripts/pull_firms.py

# Full historical pull (~1 GB across 2003-2025)
uv run --python 3.12 --with pandas --with requests python scratch/2026-11-30/scripts/pull_firms.py --all-years
```
