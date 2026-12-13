# Firelink

**TL;DR:** Firelink is a Python package and STAT 386 project for studying which Utah wildfire records are seen by NASA FIRMS satellites and how early the satellite detections occur.

## Project

The analysis covers Utah wildfires from 2015 through 2024. It combines NIFC WFIGS incident records with NASA FIRMS S-NPP VIIRS active-fire detections. A satellite fire is a group of nearby detections; the package matches those groups to incident records and summarizes detection rates and lead times.

The project's main question is how often satellites see Utah wildfires and whether they detect them before or after official discovery. The analysis uses **final reported fire size**, not the size at first report, and describes associations rather than claiming technology caused changes.

- Project website and technical report: <https://jamesebrandt.github.io/stat-386-final-project/>
- Interactive app: <https://firelink.streamlit.app/>
- GitHub repository: <https://github.com/jamesebrandt/stat-386-final-project>

## Install the package

After a wheel is attached to a GitHub Release, download it from the [Releases page](https://github.com/jamesebrandt/stat-386-final-project/releases) and add it to a new `uv` project. In this example, the downloaded wheel is beside the new project folder; update the filename and path to match the release you downloaded.

```bash
uv init wildfire-analysis
cd wildfire-analysis
uv add ../firelink-0.1.0-py3-none-any.whl
```

The wheel includes the project's FIRMS S-NPP JSON archive. You do not need to download that satellite file separately.

## Build and analyze the tables

```python
import firelink as fl

tables = fl.build()
incidents = tables["incidents"]
matches = tables["incident_matches"]

by_size = incidents.merge(matches, on="incident_id")
rates = fl.rate_table(by_size, "size_class")
rates
```

`fl.build()` returns a dictionary containing pandas DataFrames for incidents, detections, satellite fires, incident matches, match links, and recurring hot-spot cells, plus perimeter GeoJSON. Tables stay in memory unless you pass an `output_dir` or save a DataFrame with a method of your choice.

Building requests current WFIGS incident records and NIFC fire perimeters, so it requires an internet connection. Those sources can change over time. FIRMS data is bundled with the package. For a step-by-step workflow, see the [package tutorial](https://jamesebrandt.github.io/stat-386-final-project/tutorial.html); function details are in the [package reference](https://jamesebrandt.github.io/stat-386-final-project/reference.html).

## Rebuild the project's saved tables

To work on the repository and regenerate `data/processed/`:

```bash
git clone https://github.com/jamesebrandt/stat-386-final-project.git
cd stat-386-final-project
uv sync
uv run firelink-build --output-dir data/processed
```

The build uses the bundled FIRMS archive and requests current WFIGS and perimeter data. The committed processed tables let the app and notebooks run without rebuilding or downloading those live sources.

Run the package tests from the repository with:

```bash
uv run pytest
```

## Project files

- `src/firelink/` — installable Python package and bundled FIRMS JSON.
- `data/raw/` — the original FIRMS archive.
- `data/processed/` — committed tables used by the app and notebooks.
- `notebooks/` — exploratory analysis and figures.
- `app/` — Streamlit application.
- `website/` — Quarto sources for the report, tutorial, and package reference.
- `records/` — project decisions and short AI-use notes.

For data sources, definitions, and column descriptions, see [`data/README.md`](data/README.md).
