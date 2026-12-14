"""Smoke and edge tests for the Streamlit app, run headless with Streamlit's AppTest.

Skipped when Streamlit isn't installed (install it with `uv sync --extra app`).
"""

from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = Path(__file__).resolve().parents[1] / "app" / "streamlit_app.py"
TABS = ["The short answer", "When it helps", "Explore a fire", "About the data"]


def run_app(years=None, sizes=None) -> AppTest:
    """Run the app once with the default filters, then again with any sidebar changes."""
    at = AppTest.from_file(str(APP), default_timeout=180).run()
    if years is not None:
        at.sidebar.slider[0].set_value(years)
    if sizes is not None:
        at.sidebar.multiselect[0].set_value(sizes)
    if years is not None or sizes is not None:
        at.run()
    return at


def test_default_run_has_four_story_tabs():
    at = run_app()
    assert not at.exception
    assert [t.label for t in at.tabs] == TABS
    assert len(at.sidebar.slider) == 1
    assert len(at.sidebar.multiselect) == 1


def test_no_sizes_shows_widen_message():
    at = run_app(sizes=[])
    assert not at.exception
    assert any("Widen" in i.value for i in at.info)


@pytest.mark.parametrize(
    "years, sizes",
    [
        ((2023, 2023), None),  # one year
        (None, ["≤0.25 ac"]),  # tiny fires only: few seen, no 10+ acre groups
        (None, ["Size missing"]),  # no final size at all
        ((2019, 2024), None),  # default fire (Dollar Ridge 2018) filtered out
        ((2015, 2015), ["≤0.25 ac"]),  # very few or no seen fires
    ],
)
def test_edge_selections_run_cleanly(years, sizes):
    at = run_app(years=years, sizes=sizes)
    assert not at.exception, [e.value for e in at.exception]
