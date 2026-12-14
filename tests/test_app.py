"""Smoke and edge tests for the Streamlit app, run headless with Streamlit's AppTest.

Skipped when Streamlit isn't installed (install it with `uv sync --extra app`).
"""

from pathlib import Path

import pandas as pd
import pytest

import firelink as fl

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app" / "streamlit_app.py"
DATA = ROOT / "data" / "processed"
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


def metric(at: AppTest, label: str) -> str:
    return next(m.value for m in at.metric if m.label == label)


def wildfire_records(year: int) -> pd.DataFrame:
    """Wildfire records for one year joined to their S-NPP match, straight from the processed tables."""
    d = fl.load_processed(DATA)
    wf = d["incidents"].query("type_category == 'WF' and year == @year")
    return wf.merge(d["incident_matches"].query("scenario == 'snpp'"), on="incident_id", how="left")


def test_short_answer_counts_match_data():
    at = run_app()
    assert metric(at, "Wildfire records") == "11,419"
    first = next(m for m in at.metric if m.label == "Seen before the official report")
    assert (first.value, first.delta) == ("109", "about 1 in 105 records")  # 11,419 / 109

    at = run_app(years=(2015, 2015))
    j = wildfire_records(2015)
    first = int((j["matched"].fillna(False).astype(bool) & (j["sat_lead_hours"] > 0)).sum())
    assert metric(at, "Seen before the official report") == f"{first:,}"
    tiny = j[j["size_class"].astype(str) == "≤0.25 ac"]
    tiny_pct = 100 * tiny["matched"].fillna(False).astype(bool).mean()
    takeaway = " ".join(m.value for m in at.tabs[0].markdown)
    assert f"{tiny_pct:.1f}%" in takeaway  # the prose numbers follow the filters


def test_when_it_helps_has_no_extra_controls_and_explains_year_gaps():
    at = run_app()
    tab = at.tabs[1]
    assert len(tab.selectbox) == 0 and len(tab.slider) == 0
    text = " ".join(c.value for c in tab.caption)
    assert "13 of 23" in text  # satellite first for fires reported 4–8 am, all years and sizes

    at = run_app(sizes=["≤0.25 ac"])
    assert any("10+ acre" in c.value for c in at.tabs[1].caption)


def test_explore_and_about():
    at = run_app()
    explore, about = at.tabs[2], at.tabs[3]
    assert explore.selectbox[0].value.startswith("Dollar Ridge (2018")
    assert len(explore.multiselect) == 0  # one overview map, no layer picker
    assert len(about.get("download_button")) == 1
    assert any("jamesebrandt.github.io/stat-386-final-project" in m.value for m in about.markdown)

    at = run_app(years=(2019, 2024))
    d = fl.load_processed(DATA)
    wf = d["incidents"].query("type_category == 'WF' and 2019 <= year <= 2024")
    seen = wf.merge(d["incident_matches"].query("scenario == 'snpp' and matched"), on="incident_id")
    top = seen.sort_values("final_acres", ascending=False).iloc[0]
    assert at.tabs[2].selectbox[0].value.startswith(f"{top['name']} ({top['year']},")


def test_explore_fire_whose_satellite_fire_starts_after_the_selected_years():
    # Bear (2021) has a satellite fire that starts in 2022, outside a slider that ends at 2021.
    at = run_app(years=(2021, 2021))
    pick = at.tabs[2].selectbox[0]
    bear = next(o for o in pick.options if o.startswith("Bear (2021"))
    pick.set_value(bear).run()
    assert not at.exception, [e.value for e in at.exception]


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
