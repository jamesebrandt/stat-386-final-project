"""Streamlit app: which Utah wildfires does the satellite see, and how early?

Run from the repository root:

    uv sync --extra app
    uv run streamlit run app/streamlit_app.py

Hosted on Streamlit Community Cloud with entrypoint ``app/streamlit_app.py``; it installs
``app/requirements.txt`` and imports firelink from ``src/``.

Reads the project's committed processed tables in data/processed/ and uses the
firelink package for every summary it shows. The page theme is in .streamlit/config.toml;
the design is records/decisions/2026-12-14-app-v2-design.md.
"""

from __future__ import annotations

import sys
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import pydeck as pdk
import streamlit as st

try:
    import firelink as fl
except ModuleNotFoundError:  # hosted copy (e.g. Streamlit Community Cloud): use the package in ../src
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    import firelink as fl

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "processed"
# One meaning per color, on every chart (validated for colorblind separation on the cream page).
SAT = "#1c5fa8"  # the satellite: seen fires, pass times, satellite-first
SAT_LIGHT = "#7ba7dc"  # lighter satellite step: smaller size group, later pieces of a fire
FIRE = "#e8590c"  # fires and people's reports
UNSEEN = "#d8cec3"  # not seen / other
HOTSPOT = "#8a4fbf"  # recurring non-wildfire hot spots

LABELS = {
    "wildfire record": "Wildfire record",
    "recurring hot spot": "Recurring hot spot (flare/industry?)",
    "single pixel": "Single pixel, unmatched",
    "unmatched": "Other unmatched",
}

st.set_page_config(page_title="Which wildfires does the satellite see?", page_icon="🛰️", layout="wide")


# --------------------------------------------------------------------------- data
@st.cache_data(show_spinner="Loading data…")
def load():
    d = fl.load_processed(DATA_DIR)
    inc = d["incidents"]
    d["wf"] = inc[inc["type_category"] == "WF"].copy()
    d["perims"] = {k: v for k, v in fl.perimeters_by_incident(d["perimeters"]).items()}
    return d


def rgb(hex_color: str, alpha: int = 200) -> list[int]:
    h = hex_color.lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)] + [alpha]


def rate_chart(table: pd.DataFrame, x: str, title: str, sort=None) -> alt.Chart:
    """Dots with 95% interval rules for a firelink.rate_table result."""
    t = table.reset_index().rename(columns={table.index.name or "index": x})
    t[x] = t[x].astype(str)
    t["pct"], t["lo_pct"], t["hi_pct"] = t["rate"] * 100, t["lo"] * 100, t["hi"] * 100
    base = alt.Chart(t).encode(x=alt.X(f"{x}:N", sort=sort or list(t[x]), title=None, axis=alt.Axis(labelAngle=0)))
    tip = [alt.Tooltip(f"{x}:N", title="Group"), alt.Tooltip("n:Q", title="Fires", format=","),
           alt.Tooltip("k:Q", title="Seen", format=","), alt.Tooltip("pct:Q", title="Share seen (%)", format=".1f"),
           alt.Tooltip("lo_pct:Q", title="95% low", format=".1f"), alt.Tooltip("hi_pct:Q", title="95% high", format=".1f")]
    rules = base.mark_rule(color=SAT, opacity=0.5, strokeWidth=2).encode(y="lo_pct:Q", y2="hi_pct:Q")
    dots = base.mark_circle(size=110, color=SAT, stroke="white", strokeWidth=2, opacity=1).encode(
        y=alt.Y("pct:Q", title="Share seen by the satellite (%)", scale=alt.Scale(domain=[0, 100])), tooltip=tip)
    line = base.mark_line(color=SAT, strokeWidth=2, opacity=0.5).encode(y="pct:Q")
    return (rules + line + dots).properties(height=300, title=title)


def clock(hour: float) -> str:
    """Local decimal hour as a clock time, e.g. 3.28 -> '3:17 am'."""
    h, m = int(hour), int(round((hour % 1) * 60))
    return f"{(h - 1) % 12 + 1}:{m:02d} {'am' if h < 12 else 'pm'}"


def size_mix_chart(f: pd.DataFrame) -> alt.Chart | None:
    """One stacked bar per final-size class: seen by the satellite vs not seen, labeled with count and % seen."""
    g = f[f["size_class"].notna()].groupby("size_class", observed=True)["matched"].agg(n="size", seen="sum")
    if g.empty:
        return None
    g = g.reset_index().assign(size_class=lambda x: x["size_class"].astype(str), not_seen=lambda x: x["n"] - x["seen"],
                               pct=lambda x: 100 * x["seen"] / x["n"])
    g["label"] = g.apply(lambda r: f"{r['n']:,} · {r['pct']:.1f}% seen", axis=1)
    long = g.melt(id_vars=["size_class", "n", "pct"], value_vars=["seen", "not_seen"], var_name="status", value_name="fires")
    long["status"] = long["status"].map({"seen": "Seen by the satellite", "not_seen": "Not seen"})
    order = [s for s in fl.SIZE_LABELS if s in set(g["size_class"])]
    y = alt.Y("size_class:N", sort=order, title=None, axis=alt.Axis(labelLimit=200))
    bars = alt.Chart(long).mark_bar(cornerRadius=3, height=18, stroke="#fffaf5", strokeWidth=2).encode(
        y=y, x=alt.X("fires:Q", title="Wildfire records", scale=alt.Scale(domain=[0, g["n"].max() * 1.4])),
        color=alt.Color("status:N", scale=alt.Scale(domain=["Seen by the satellite", "Not seen"], range=[SAT, UNSEEN]),
                        legend=alt.Legend(orient="top", title=None)),
        order=alt.Order("status:N", sort="descending"),
        tooltip=[alt.Tooltip("size_class:N", title="Final size"), alt.Tooltip("status:N", title=" "),
                 alt.Tooltip("fires:Q", title="Records", format=","), alt.Tooltip("pct:Q", title="% seen", format=".1f")])
    labels = alt.Chart(g).mark_text(align="left", dx=6, color="#2a211b").encode(y=y, x="n:Q", text="label:N")
    return (bars + labels).properties(height=34 * len(g) + 110,  # Streamlit fits title, legend and axis inside this
                                      title="Most records are tiny, and the satellite misses them")


WINDOWS = ["12–4a", "4–8a", "8a–12p", "12–4p", "4–8p", "8p–12a"]


def report_window(hours: pd.Series) -> pd.Series:
    """Local discovery hour -> 4-hour window label (12–4a, 4–8a, ...)."""
    return pd.cut(hours, [0, 4, 8, 12, 16, 20, 24], right=False, labels=WINDOWS)


def hour_axis() -> alt.Axis:
    return alt.Axis(values=[0, 6, 12, 18, 24], labelExpr="datum.value % 24 == 0 ? '12a' : datum.value == 6 ? '6a' : "
                                                         "datum.value == 12 ? '12p' : '6p'")


def reports_by_hour_chart(f: pd.DataFrame, passes: pd.Series) -> alt.Chart:
    """Wildfire records by local hour of discovery (fires), with the satellite's two passes as bands."""
    h = f["discovery_local_hour"].dropna().astype(int).value_counts().reindex(range(24), fill_value=0)
    bars = pd.DataFrame({"start": h.index, "end": h.index + 1, "records": h.values, "zero": 0})
    top = max(int(bars["records"].max()), 1) * 1.12
    band = pd.DataFrame({"start": passes.values - 0.18, "end": passes.values + 0.18, "bottom": 0, "top": top,
                         "label": [f"satellite pass ~{clock(x)}" for x in passes.values], "mid": passes.values})
    x = alt.X("start:Q", title="Local hour of official discovery", scale=alt.Scale(domain=[0, 24]), axis=hour_axis())
    b = alt.Chart(bars).mark_bar(color=FIRE, cornerRadiusTopLeft=2, cornerRadiusTopRight=2, stroke="#fffaf5",
                                 strokeWidth=1).encode(
        x=x, x2="end:Q", y=alt.Y("records:Q", title="Wildfire records"), y2="zero:Q",  # x2 alone draws thin dashes
        tooltip=[alt.Tooltip("start:Q", title="Hour"), alt.Tooltip("records:Q", title="Records", format=",")])
    r = alt.Chart(band).mark_rect(color=SAT, opacity=0.35).encode(x="start:Q", x2="end:Q", y="bottom:Q", y2="top:Q")
    t = alt.Chart(band).mark_text(color=SAT, dy=-6, fontSize=11).encode(x="mid:Q", y="top:Q", text="label:N")
    return (r + b + t).properties(height=260)


def first_by_window_chart(seen: pd.DataFrame) -> tuple[alt.Chart, pd.DataFrame]:
    """Share of seen fires the satellite saw first, by 4-hour window of official discovery."""
    lt = fl.lead_time_table(seen.assign(window=report_window(seen["discovery_local_hour"])), by="window")
    lt = lt.reset_index().assign(n=lambda x: x["n"].astype(int))
    lt["k"] = (lt["n"] * lt["share_satellite_first"]).round().astype(int)
    lt["pct"], lt["label"] = 100 * lt["share_satellite_first"], lt["k"].astype(str) + " of " + lt["n"].astype(str)
    lt["window"] = lt["window"].astype(str)
    x = alt.X("window:N", sort=WINDOWS, title="Official discovery time (local)", axis=alt.Axis(labelAngle=0))
    bars = alt.Chart(lt).mark_bar(color=SAT, cornerRadiusTopLeft=3, cornerRadiusTopRight=3, width=alt.RelativeBandSize(0.6)).encode(
        x=x, y=alt.Y("pct:Q", title="Satellite saw it first (%)", scale=alt.Scale(domain=[0, 100])),
        tooltip=[alt.Tooltip("window:N", title="Reported"), alt.Tooltip("label:N", title="Satellite first"),
                 alt.Tooltip("pct:Q", title="%", format=".0f")])
    text = alt.Chart(lt).mark_text(dy=-8, color="#2a211b").encode(x=x, y="pct:Q", text="label:N")
    return (bars + text).properties(height=260), lt.set_index("window")


def lead_time_chart(seen: pd.DataFrame, clip: float = 72, step: float = 6) -> alt.Chart:
    """Histogram of lead time, bins aligned to 0: navy = satellite first, ember = people first."""
    lead = seen["sat_lead_hours"].dropna().clip(-clip, clip - 1e-6)
    start = (lead // step) * step
    h = start.value_counts().rename_axis("start").reset_index(name="fires")
    h["end"], h["zero"] = h["start"] + step, 0
    h["side"] = np.where(h["start"] >= 0, "Satellite first", "People first")
    med = pd.DataFrame({"x": [seen["sat_lead_hours"].median()]})
    med["label"] = med["x"].map(lambda v: f"median {v:+.1f} h")
    bars = alt.Chart(h).mark_bar(cornerRadiusTopLeft=2, cornerRadiusTopRight=2, stroke="#fffaf5", strokeWidth=1).encode(
        x=alt.X("start:Q", title="Lead time (hours; + = satellite first)", scale=alt.Scale(domain=[-clip, clip], nice=False)),
        x2="end:Q", y=alt.Y("fires:Q", title="Seen fires"), y2="zero:Q",
        color=alt.Color("side:N", scale=alt.Scale(domain=["Satellite first", "People first"], range=[SAT, FIRE]),
                        legend=alt.Legend(orient="top", title=None)),
        tooltip=[alt.Tooltip("start:Q", title="From (h)"), alt.Tooltip("end:Q", title="To (h)"), "fires:Q"])
    rule = alt.Chart(med).mark_rule(color="#2a211b", strokeDash=[4, 3]).encode(x="x:Q")
    label = alt.Chart(med).mark_text(align="left", dx=4, color="#2a211b").encode(x="x:Q", y=alt.value(10), text="label:N")
    return (bars + rule + label).properties(height=320)


def seen_by_year_chart(f: pd.DataFrame) -> alt.Chart | None:
    """Share seen per year for 10–100 ac and 100+ ac fires, with 95% bands; None when neither group is selected."""
    group = f["size_class"].astype(str).map({"10–100 ac": "10–100 ac", "100–1,000 ac": "100+ ac", "1,000+ ac": "100+ ac"})
    g = f.assign(group=group).dropna(subset=["group"])
    if g.empty:
        return None
    t = fl.rate_table(g, ["group", "year"]).reset_index()
    t["pct"], t["lo_pct"], t["hi_pct"] = 100 * t["rate"], 100 * t["lo"], 100 * t["hi"]
    color = alt.Color("group:N", scale=alt.Scale(domain=["100+ ac", "10–100 ac"], range=[SAT, SAT_LIGHT]), legend=None)
    x = alt.X("year:O", title=None, axis=alt.Axis(labelAngle=0))
    band = alt.Chart(t).mark_area(opacity=0.15).encode(x=x, y="lo_pct:Q", y2="hi_pct:Q", color=color)
    line = alt.Chart(t).mark_line(strokeWidth=2, point=alt.OverlayMarkDef(size=60, filled=True)).encode(
        x=x, y=alt.Y("pct:Q", title="Share seen by the satellite (%)", scale=alt.Scale(domain=[0, 100])), color=color,
        tooltip=[alt.Tooltip("group:N", title="Final size"), "year:O", alt.Tooltip("n:Q", title="Fires"),
                 alt.Tooltip("k:Q", title="Seen"), alt.Tooltip("pct:Q", title="% seen", format=".0f")])
    last = t.sort_values("year").groupby("group").tail(1)
    labels = alt.Chart(last).mark_text(align="left", dx=8, fontWeight="bold").encode(x=x, y="pct:Q", text="group:N", color=color)
    return (band + line + labels).properties(height=280)


# --------------------------------------------------------------------------- sidebar
if not DATA_DIR.exists():
    st.error("No processed data found. Build from the repository root with `uv run firelink-build --output-dir data/processed`.")
    st.stop()
d = load()
wf, det, matches = d["wf"], d["detections"], d["incident_matches"]

st.sidebar.title("Filters")
scenario = "snpp"
years = st.sidebar.slider("Years", 2015, 2024, (2015, 2024))
SIZE_OPTS = fl.SIZE_LABELS + ["Size missing"]
sizes = st.sidebar.multiselect("Final fire size", SIZE_OPTS, default=SIZE_OPTS)
st.sidebar.caption("Source: NIFC WFIGS incident records, NASA FIRMS active-fire detections, and NIFC fire "
                   "perimeters. Utah, 2015–2024.")

f = wf[wf["year"].between(*years) & wf["size_class"].astype(object).fillna("Size missing").isin(sizes)]
f = f.merge(matches[matches["scenario"] == scenario], on="incident_id", how="left")
f["matched"] = f["matched"].fillna(False).astype(bool)
f["first"] = f["matched"] & (f["sat_lead_hours"] > 0)  # the satellite saw it before the official report
PASS_HOURS = det.groupby("daynight")["acq_local_hour"].median()  # describes the satellite, so not filtered
fires = d["sat_fires_snpp"]
fires = fires[fires["year"].between(*years)]
links = d["links_snpp"]
fire_col = "sat_fire_snpp"

st.title("Which Utah wildfires does the satellite see, and how early?")
st.caption("A STAT 386 project. Satellite fire detections (NASA FIRMS) matched to official fire records "
           "(NIFC WFIGS). **Lead time = official discovery − first satellite detection**, so positive means the "
           "satellite saw the fire first.")

if f.empty:
    st.info("No fire records match these filters. Widen the years or sizes in the sidebar.")
    st.stop()

tabs = st.tabs(["The short answer", "When it helps", "Explore a fire", "About the data"])

# --------------------------------------------------------------------------- the short answer
with tabs[0]:
    n, seen_n, first_n = len(f), int(f["matched"].sum()), int(f["first"].sum())
    c = st.columns(3)
    c[0].metric("Wildfire records", f"{n:,}")
    c[1].metric("Ever seen by the satellite", f"{100 * seen_n / n:.1f}%", help=f"{seen_n:,} of {n:,} records")
    c[2].metric("Seen before the official report", f"{first_n:,}",
                delta=f"about 1 in {round(n / first_n):,} records" if first_n else None, delta_color="off", delta_arrow="off",
                help="The satellite's first detection came before the official discovery time.")

    share = f.groupby(f["size_class"].astype(str))["matched"].agg(["size", "mean"])
    sees = []
    if "1,000+ ac" in share.index:
        sees.append(f"{100 * share.loc['1,000+ ac', 'mean']:.0f}% of fires that grow past 1,000 acres")
    if "≤0.25 ac" in share.index:
        sees.append(f"{100 * share.loc['≤0.25 ac', 'mean']:.1f}% of fires that end at a quarter acre or less "
                    f"({share.loc['≤0.25 ac', 'size'] / n:.0%} of these records)")
    early = f[f["matched"] & f["discovery_local_hour"].between(4, 8, inclusive="left")]
    helps = (f"It sees {' but '.join(sees)}. " if sees else "") + (
        f"For fires reported between 4 and 8 am it was first for {int(early['first'].sum())} of the {len(early)} it saw: "
        f"its ~{clock(PASS_HOURS['N'])} pass catches fires that start overnight." if len(early) else "")
    not_records = int((fires["label"] != "wildfire record").sum())
    st.markdown(
        f"""
- **The satellite almost never gets there first.** It saw {100 * seen_n / n:.1f}% of these {n:,} wildfire records at
  all, and only {first_n:,} before the official report.
- **It helps for big fires and overnight starts.** {helps or "Too few fires in this selection to say which ones."}
- **It still shows things the records can't.** In these years it logged {len(fires):,} satellite fires, and
  {not_records:,} of them match no wildfire record (recurring hot spots such as gas flares, and stray pixels).
  *Explore a fire* follows one fire's life from space; *About the data* maps the hot spots.
"""
    )
    chart = size_mix_chart(f)
    if chart is None:
        st.info("None of the selected records has a final size.")
    else:
        st.altair_chart(chart, width="stretch")
    st.caption(f"NASA's S-NPP satellite passes over Utah about twice a day (around {clock(PASS_HOURS['D'])} and "
               f"{clock(PASS_HOURS['N'])}) and flags 375 m pixels hotter than their surroundings. We group those pixels "
               "into satellite fires and match each one to the official record it most likely belongs to. "
               "Use the sidebar to narrow the records; every tab updates.")
    if n < 30:
        st.warning(f"Only {n} records match: rates are very uncertain.")

# --------------------------------------------------------------------------- when it helps
with tabs[1]:
    seen = f[f["matched"]]
    st.subheader("Share seen, by final size")
    sized = f[f["size_class"].notna()]
    if sized.empty:
        st.info("None of the selected records has a final size.")
    else:
        t = fl.rate_table(sized, "size_class")
        st.altair_chart(rate_chart(t, "Final size", "Dots: share seen · whiskers: 95% intervals",
                                   sort=[s for s in fl.SIZE_LABELS if s in t.index]), width="stretch")
        small = t[t["n"] < 20]
        if len(small):
            st.caption(f"Size groups with fewer than 20 fires ({', '.join(map(str, small.index))}) have wide intervals.")

    st.subheader("When fires are reported, and when the satellite passes")
    st.altair_chart(reports_by_hour_chart(f, PASS_HOURS), width="stretch")
    st.caption("Most fires are reported in the afternoon, after the day pass, so the satellite usually sees them "
               "on a later pass.")

    st.subheader("How often the satellite was first, by report time")
    if seen.empty:
        st.info("None of the selected fires was seen by the satellite.")
    else:
        chart, by_window = first_by_window_chart(seen)
        st.altair_chart(chart, width="stretch")
        notes = [f"reported {label}: first for {by_window.loc[w, 'label']}" for w, label in
                 (("4–8a", "4–8 am"), ("12–4p", "noon–4 pm")) if w in by_window.index]
        st.caption("Labels count seen fires. " + ("Fires " + "; fires ".join(notes) + ". " if notes else "")
                   + f"The ~{clock(PASS_HOURS['N'])} pass catches fires that start overnight before anyone reports them.")

        st.subheader("How early the satellite saw the fire")
        lt = fl.lead_time_table(seen)
        st.altair_chart(lead_time_chart(seen), width="stretch")
        st.caption(f"{len(seen):,} seen fires; the satellite was first for {lt['share_satellite_first'].iloc[0]:.0%}. "
                   "Lead times beyond ±72 h are piled into the end bars; fires first seen weeks later are usually long "
                   "fires whose early days the satellite missed.")

    st.subheader("Share seen, by year")
    chart = seen_by_year_chart(f)
    if chart is None:
        st.caption("No 10+ acre fires in this selection.")
    else:
        st.altair_chart(chart, width="stretch")
        st.caption("Bands are 95% intervals. S-NPP is the same satellite in all 10 years, so this tracks the fires and "
                   "the records, not newer technology; across all years there is no clear trend.")

# --------------------------------------------------------------------------- explore a fire
with tabs[2]:
    st.subheader("Where the records are, and which ones the satellite saw")
    pts = f.assign(acres=f["final_acres"].fillna(0), radius=np.clip(np.sqrt(f["final_acres"].fillna(0.1)) * 30, 300, 6000),
                   date=f["discovery_utc"].dt.strftime("%Y-%m-%d"))[["lon", "lat", "name", "acres", "radius", "date", "matched"]]
    st.pydeck_chart(pdk.Deck(layers=[
        pdk.Layer("ScatterplotLayer", pts[~pts["matched"]], get_position=["lon", "lat"], get_radius="radius",
                  get_fill_color=rgb(UNSEEN, 170), pickable=True, stroked=False, radius_min_pixels=2),
        pdk.Layer("ScatterplotLayer", pts[pts["matched"]], get_position=["lon", "lat"], get_radius="radius",
                  get_fill_color=rgb(SAT, 210), pickable=True, stroked=True, get_line_color=[255, 250, 245],
                  line_width_min_pixels=1, radius_min_pixels=3)],
        initial_view_state=pdk.ViewState(latitude=39.4, longitude=-111.6, zoom=5.6),
        tooltip={"text": "{name}\n{date}\n{acres} acres"}, map_style=None), height=520)
    st.caption("Navy: seen by the satellite. Beige: never seen. Dot size grows with final fire size; hover for the name.")

    st.subheader("One fire, seen from space")
    pool = f[f["matched"]].sort_values("final_acres", ascending=False)
    if pool.empty:
        st.info("None of the selected fires was seen by the satellite.")
    else:
        opts = {f"{r['name']} ({r['year']}, {r['final_acres']:,.0f} ac)": r["incident_id"] for _, r in pool.head(400).iterrows()}
        default = next((k for k in opts if k.startswith("Dollar Ridge (2018")), list(opts)[0])
        pick = st.selectbox("Fire (largest first, seen fires only)", list(opts), index=list(opts).index(default))
        inc_id = opts[pick]
        rec = pool[pool["incident_id"] == inc_id].iloc[0]
        ids = links[(links["incident_id"] == inc_id) & links["assigned"]]["sat_fire_id"].tolist()
        px = det[det[fire_col].isin(ids)].copy()
        # All satellite fires, not the year-filtered ones: a fire's later pieces can start after the selected years.
        starts = d["sat_fires_snpp"].set_index("sat_fire_id").loc[ids, "start_utc"].sort_values()
        order = {sid: i + 1 for i, sid in enumerate(starts.index)}
        px["piece"] = px[fire_col].map(order)
        px["days"] = (px["acq_utc"] - rec["discovery_utc"]).dt.total_seconds() / 86400
        c = st.columns(4)
        c[0].metric("Final size", f"{rec['final_acres']:,.0f} ac")
        c[1].metric("Satellite fires", f"{len(ids)}", help="Gaps of more than 72 h between detections start a new satellite fire.")
        c[2].metric("Lead time", f"{rec['sat_lead_hours']:+.1f} h", help="Positive: the satellite saw it before the official report.")
        c[3].metric("Pixels", f"{len(px):,}")
        st.caption(f"Discovered {rec['discovery_utc']:%Y-%m-%d %H:%M} UTC · cause: {rec['cause']} · matched "
                   f"{'inside its mapped perimeter' if rec.get('via') == 'perimeter' else 'by search radius'}.")
        if px.empty:
            st.info("No satellite detections are available for this matched record.")
        else:
            px["color"] = [rgb(SAT if p == 1 else SAT_LIGHT) for p in px["piece"]]
            px["label"] = "Satellite fire " + px["piece"].astype(int).astype(str) + " · " + \
                px["acq_utc"].dt.strftime("%Y-%m-%d %H:%M") + " UTC"
            layers = [pdk.Layer("ScatterplotLayer", px[["lon", "lat", "color", "label", "frp"]], get_position=["lon", "lat"],
                                get_fill_color="color", get_radius=190, pickable=True)]
            geom = d["perims"].get(str(inc_id).strip("{}").upper())
            if geom is not None:
                layers.insert(0, pdk.Layer("GeoJsonLayer", {"type": "Feature", "geometry": geom.__geo_interface__},
                                           stroked=True, filled=False, get_line_color=[90, 80, 70], line_width_min_pixels=2))
            layers.append(pdk.Layer("ScatterplotLayer", pd.DataFrame({"lon": [rec["lon"]], "lat": [rec["lat"]], "label": ["Reported origin"]}),
                                    get_position=["lon", "lat"], get_fill_color=rgb(FIRE, 255), get_line_color=[255, 250, 245],
                                    stroked=True, line_width_min_pixels=2, get_radius=420, pickable=True))
            span = max(px["lat"].max() - px["lat"].min(), (px["lon"].max() - px["lon"].min()) * 0.77, 0.01)
            view = pdk.ViewState(latitude=(px["lat"].max() + px["lat"].min()) / 2, longitude=(px["lon"].max() + px["lon"].min()) / 2,
                                 zoom=float(np.clip(9.3 - np.log2(span / 0.3), 6, 12)))
            st.pydeck_chart(pdk.Deck(layers=layers, initial_view_state=view, tooltip={"text": "{label}"}, map_style=None), height=430)
            per = px.groupby(["piece", "acq_utc", "days"]).agg(pixels=("lat", "size"), frp=("frp", "sum")).reset_index()
            per["piece_name"] = "Satellite fire " + per["piece"].astype(int).astype(str)
            per["kind"] = np.where(per["piece"] == 1, "First satellite fire", "Later satellite fires")
            tl = alt.Chart(per).mark_circle(opacity=0.85, stroke="#fffaf5", strokeWidth=1).encode(
                x=alt.X("days:Q", title="Days since official discovery"),
                y=alt.Y("piece_name:N", title=None, sort=sorted(per["piece_name"].unique(), key=lambda s: int(s.split()[-1]))),
                size=alt.Size("pixels:Q", title="Pixels", scale=alt.Scale(range=[20, 600])),
                color=alt.Color("kind:N", scale=alt.Scale(domain=["First satellite fire", "Later satellite fires"],
                                                           range=[SAT, SAT_LIGHT]), legend=alt.Legend(orient="top", title=None)),
                tooltip=["piece_name", alt.Tooltip("acq_utc:T", title="Overpass (UTC)"), "pixels",
                         alt.Tooltip("frp:Q", title="Fire power (MW)", format=".1f")])
            report = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=FIRE, strokeWidth=2).encode(x="x:Q")
            st.altair_chart((report + tl).properties(height=28 * per["piece"].nunique() + 130,
                                                     title="Each dot is one overpass; the ember line is the official report"),
                            width="stretch")
            st.caption("Dark navy = the first satellite fire; light navy = later satellite fires (after a gap of more than "
                       "72 h). Gray outline = mapped perimeter; ember dot = reported origin.")

# --------------------------------------------------------------------------- about the data
with tabs[3]:
    st.subheader("Satellite fires, by what they match")
    vc = fires["label"].map(LABELS).value_counts().rename_axis("label").reset_index(name="satellite fires")
    lab_sort = [v for v in LABELS.values() if v in set(vc["label"])]
    bar = alt.Chart(vc).mark_bar(cornerRadiusEnd=4, height=22).encode(
        y=alt.Y("label:N", sort=lab_sort, title=None, axis=alt.Axis(labelLimit=300)),
        x=alt.X("satellite fires:Q", scale=alt.Scale(domain=[0, max(int(vc["satellite fires"].max()), 1) * 1.15])),
        color=alt.Color("label:N", scale=alt.Scale(domain=list(LABELS.values()), range=[FIRE, HOTSPOT, UNSEEN, UNSEEN]),
                        legend=None),
        tooltip=["label", "satellite fires"])
    st.altair_chart((bar + bar.mark_text(align="left", dx=4).encode(text=alt.Text("satellite fires:Q", format=","),
                                                         color=alt.value("#2a211b")))
                    .properties(height=200), width="stretch")
    n_wf = int((fires["label"] == "wildfire record").sum())
    st.caption(f"{n_wf:,} of {len(fires):,} satellite fires in {years[0]}–{years[1]} match a wildfire record. "
               "The rest are recurring hot spots, single stray pixels, and other fires with no record (possibly prescribed "
               "burns, which this project leaves out, or fires reported outside WFIGS).")
    st.markdown("**Recurring hot spots** are ~750 m cells that light up on 8+ days across 3+ years. Wildfires rarely do "
                "that; gas flares and industrial sites do. They cluster in the Uinta Basin oil and gas fields and along "
                "the Wasatch Front. These are *likely* explanations: individual sites have not been checked.")
    cells = d["hotspot_cells"]
    rec_cells = cells[cells["recurring"]].assign(radius=lambda x: np.clip(x["n_days"], 8, 200) * 12,
                                                 label=lambda x: x["n_days"].astype(str) + " days with detections, "
                                                 + x["first_year"].astype(str) + "–" + x["last_year"].astype(str))
    static = det[det["type"].isin([2, 3])].assign(label=lambda x: "FIRMS flag: " + x["firms_type"])
    st.pydeck_chart(pdk.Deck(layers=[
        pdk.Layer("ScatterplotLayer", static[["lon", "lat", "label"]], get_position=["lon", "lat"], get_radius=250,
                  radius_min_pixels=2, get_fill_color=rgb(UNSEEN, 200), pickable=True),
        pdk.Layer("ScatterplotLayer", rec_cells[["lon", "lat", "radius", "label"]], get_position=["lon", "lat"],
                  get_radius="radius", radius_scale=6, radius_min_pixels=3, get_fill_color=rgb(HOTSPOT, 180),
                  pickable=True)],
        initial_view_state=pdk.ViewState(latitude=39.6, longitude=-111.4, zoom=5.8), tooltip={"text": "{label}"},
        map_style=None), height=460)
    st.caption("Plum: recurring cells we found, 2015–2024 (size = days with detections). Beige: pixels NASA FIRMS "
               "already flags as static land sources or offshore (Great Salt Lake).")

    st.subheader("How the match works")
    st.markdown(
        """
1. **Satellite fires.** S-NPP fire pixels within 1.5 km and 72 hours of each other are chained into one satellite
   fire. Only pixels FIRMS labels as presumed vegetation fire are used.
2. **Candidates.** A satellite fire can match a record if one of its pixels is inside the record's mapped perimeter
   (+1 km) or within a search radius of the reported origin (2 km, wider for big fires, at most 25 km), between
   3 days before discovery and 1 day after the fire was declared out.
3. **Assignment.** Each satellite fire goes to the candidate discovered closest in time to its first pixel. A long
   fire can collect several satellite fires.

**Limits.** WFIGS covers only agencies that report to it; reported origins and fire-out times can be off; for very
large fires the search radius can sweep in nearby hot spots. A match is an association in space and time: it does not
show who or what found the fire.
"""
    )
    st.download_button("Download the selected fire records (CSV)",
                       f.drop(columns=[c for c in f.columns if f[c].dtype == "category"]).to_csv(index=False).encode(),
                       file_name="utah_fires_filtered.csv", mime="text/csv")
    st.markdown("[Project website and report](https://jamesebrandt.github.io/stat-386-final-project/) · "
                "[Code and data on GitHub](https://github.com/jamesebrandt/stat-386-final-project)")
