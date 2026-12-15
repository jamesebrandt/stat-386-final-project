# Firelink

Firelink is a Python package and STAT 386 project comparing Utah wildfire records with satellite heat detections. It groups nearby NASA FIRMS S-NPP VIIRS pixels into satellite fires, matches those groups to NIFC WFIGS wildfire records, and summarizes match rates and timing.

The analysis covers Utah from 2015 through 2024. Fire size means **final reported size**, not size at first report. A match is an association under the project's spatial and timing rules; it does not confirm that a detection is a wildfire or that every unmatched incident went unseen.

## Project links

- [Project website and report](https://jamesebrandt.github.io/stat-386-final-project/)
- [Interactive Streamlit app](https://firelink.streamlit.app/)
- [GitHub repository](https://github.com/jamesebrandt/stat-386-final-project)
- [Data dictionary and sources](data/README.md)
- [Package tutorial](https://jamesebrandt.github.io/stat-386-final-project/tutorial.html) · [API reference](https://jamesebrandt.github.io/stat-386-final-project/reference.html)

## Install the package

Download the wheel from the project's [GitHub Releases](https://github.com/jamesebrandt/stat-386-final-project/releases), then add it to a new `uv` project. Replace the example wheel name with the file you downloaded:

```bash
uv init wildfire-analysis
cd wildfire-analysis
uv add ../firelink-X.Y.Z-py3-none-any.whl
```

The wheel includes the FIRMS S-NPP archive. Building the tables also requests current WFIGS incident and perimeter data, so it requires an internet connection; results may change as those sources are updated.

## Build and analyze

```python
import firelink as fl

tables = fl.build()
incidents = tables["incidents"]
matches = tables["incident_matches"]

by_size = incidents.merge(matches, on="incident_id", validate="one_to_one")
rates = fl.rate_table(by_size.dropna(subset=["size_class"]), "size_class")
print(rates[["n", "k", "rate", "lo", "hi"]])
```

`fl.build()` returns DataFrames for incidents, detections, satellite fires, matches, candidate links, and recurring hot-spot cells, plus perimeter GeoJSON. Results remain in memory unless you pass `output_dir` to save Parquet and GeoJSON files. The [tutorial](https://jamesebrandt.github.io/stat-386-final-project/tutorial.html) walks through installation and this analysis.

## Reproduce the repository analysis

From a clone of this repository, install the locked environment and rebuild the saved tables:

```bash
git clone https://github.com/jamesebrandt/stat-386-final-project.git
cd stat-386-final-project
uv sync
uv run firelink-build --output-dir data/processed
uv run pytest
```

The build uses the bundled FIRMS archive and downloads current WFIGS and perimeter records. The committed `data/processed/` tables let the app and notebooks run without rebuilding or requesting those live sources.

## Repository map

- `src/firelink/` — installable package and bundled FIRMS archive.
- `data/raw/` and `data/processed/` — source snapshot and prepared analysis tables.
- `notebooks/` — exploratory analysis and figures.
- `app/` — Streamlit application.
- `website/` — Quarto source for the site, report, tutorial, and reference.
- `records/` — project decisions and short AI-use notes.
