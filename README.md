# Firelink

Firelink is a Python package and STAT 386 project comparing Utah wildfire records with NASA FIRMS S-NPP satellite detections from 2015–2024. It groups nearby heat detections into satellite fires, matches them to NIFC WFIGS wildfire records, and summarizes match rates and timing. Fire size refers to final reported acreage, not size at first report.

## Project links

- [Project website and technical report](https://jamesebrandt.github.io/stat-386-final-project/)
- [Package tutorial](https://jamesebrandt.github.io/stat-386-final-project/tutorial.html)
- [Package reference](https://jamesebrandt.github.io/stat-386-final-project/reference.html)
- [Interactive app](https://firelink.streamlit.app/)
- [Data dictionary and sources](data/README.md)
- [GitHub repository](https://github.com/jamesebrandt/stat-386-final-project)

## Install and use the package

Follow the [package tutorial](https://jamesebrandt.github.io/stat-386-final-project/tutorial.html) to install Firelink and run an example analysis.

## Reproduce the project tables

From a clone of this repository:

```bash
uv sync
uv run firelink-build --output-dir data/processed
```

The build uses the bundled FIRMS archive and requests current WFIGS incident and perimeter data, so it requires an internet connection. Rebuilds may differ as those live sources change. Run `uv run pytest` to run the project tests.
