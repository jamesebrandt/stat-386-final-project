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
COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
GRAY = "#b5b5b5"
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
    rules = base.mark_rule(color=COLORS[0], opacity=0.5, strokeWidth=2).encode(y="lo_pct:Q", y2="hi_pct:Q")
    dots = base.mark_circle(size=110, color=COLORS[0], stroke="white", strokeWidth=2, opacity=1).encode(
        y=alt.Y("pct:Q", title="Share seen by satellite (%)", scale=alt.Scale(domain=[0, 100])), tooltip=tip)
    line = base.mark_line(color=COLORS[0], strokeWidth=2, opacity=0.5).encode(y="pct:Q")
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
    return (bars + labels).properties(height=40 * len(g) + 20,
                                      title="Most records are tiny, and the satellite misses them")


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
    c[2].metric("Seen before the official report", f"{first_n:,} (about 1 in {round(n / first_n):,})" if first_n else "0",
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

# --------------------------------------------------------------------------- who gets seen
with tabs[1]:
    st.subheader("Share of wildfire records seen by satellite")
    by = st.selectbox("Compare by", ["Final size", "Cause", "Landowner at origin", "Month", "Year"])
    col = {"Final size": "size_class", "Cause": "cause", "Landowner at origin": "landowner_kind",
           "Month": "month", "Year": "year"}[by]
    g = f.assign(**{col: f[col].fillna("Missing") if f[col].dtype == object else f[col]})
    t = fl.rate_table(g, col)
    sort = [s for s in fl.SIZE_LABELS if s in t.index] if col == "size_class" else None
    st.altair_chart(rate_chart(t, by, f"Share seen by {by.lower()} · whiskers: 95% intervals", sort=sort),
                    width="stretch")
    small = t[t["n"] < 20]
    if len(small):
        st.caption(f"Groups with fewer than 20 fires ({', '.join(map(str, small.index))}) have wide intervals.")
    with st.expander("Table"):
        st.dataframe(t.assign(rate=lambda x: (x["rate"] * 100).round(1), lo=lambda x: (x["lo"] * 100).round(1),
                              hi=lambda x: (x["hi"] * 100).round(1)).rename(
            columns={"n": "fires", "k": "seen", "rate": "% seen", "lo": "95% low", "hi": "95% high"}))

# --------------------------------------------------------------------------- lead time
with tabs[1]:
    seen = f[f["matched"]].copy()
    if seen.empty:
        st.info("None of the selected fires were seen by a satellite.")
    else:
        st.subheader("How early did the satellite see the fire?")
        clip = st.slider("Show lead times between ± (hours)", 12, 168, 72, step=12)
        seen["lead"] = seen["sat_lead_hours"].clip(-clip, clip)
        lt = fl.lead_time_table(seen)
        c = st.columns(3)
        c[0].metric("Seen fires", f"{len(seen):,}")
        c[1].metric("Median lead", f"{lt['median_h'].iloc[0]:+.1f} h")
        c[2].metric("Satellite first", f"{lt['share_satellite_first'].iloc[0]:.0%}")
        hist = alt.Chart(seen).mark_bar(color=COLORS[0], cornerRadiusTopLeft=3, cornerRadiusTopRight=3).encode(
            x=alt.X("lead:Q", bin=alt.Bin(step=max(clip / 24, 1)), title="Lead time (hours, + = satellite first)"),
            y=alt.Y("count():Q", title="Fires"), tooltip=[alt.Tooltip("count():Q", title="Fires")])
        zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color="#191919").encode(x="x:Q")
        st.altair_chart((hist + zero).properties(height=280), width="stretch")
        st.caption(f"Values beyond ±{clip} h are piled into the end bars. Fires first seen weeks later are usually "
                   "long fires whose early days the satellite missed.")

        st.subheader("Lead time by time of official discovery")
        seen["hour"] = (seen["discovery_local_hour"] // 2 * 2).astype(int)
        hh = seen.groupby("hour")["sat_lead_hours"].agg(median="median", q25=lambda s: s.quantile(.25),
                                                       q75=lambda s: s.quantile(.75), n="size").reset_index()
        base = alt.Chart(hh).encode(x=alt.X("hour:Q", title="Local hour of discovery (2-hour bins)",
                                            scale=alt.Scale(domain=[0, 24])))
        chart = (base.mark_rule(color=COLORS[0], opacity=0.5, strokeWidth=2).encode(y="q25:Q", y2="q75:Q")
                 + base.mark_line(color=COLORS[0], strokeWidth=2).encode(y=alt.Y("median:Q", title="Median lead (h)"))
                 + base.mark_circle(size=90, color=COLORS[0], opacity=1).encode(
                     y="median:Q", tooltip=["hour", alt.Tooltip("median:Q", format=".1f"), "n"]) + zero.encode(y="x:Q"))
        st.altair_chart(chart.properties(height=260), width="stretch")
        st.caption("S-NPP crosses Utah around 2:20 pm and 3:20 am local time. Fires reported in the "
                   "late afternoon wait for the night pass; satellite-first cases are mostly morning reports.")

# --------------------------------------------------------------------------- map
with tabs[2]:
    st.subheader("Fire records and satellite fires")
    show = st.multiselect("Layers", ["Wildfire records seen", "Wildfire records not seen", "Unmatched satellite fires"],
                          default=["Wildfire records seen", "Wildfire records not seen"])
    layers = []
    pts = f.assign(acres=f["final_acres"].fillna(0), radius=np.clip(np.sqrt(f["final_acres"].fillna(0.1)) * 30, 300, 6000),
                   date=f["discovery_utc"].dt.strftime("%Y-%m-%d"))[["lon", "lat", "name", "acres", "radius", "date", "matched"]]
    if "Wildfire records not seen" in show:
        layers.append(pdk.Layer("ScatterplotLayer", pts[~pts["matched"]], get_position=["lon", "lat"], get_radius="radius",
                                get_fill_color=rgb(GRAY, 140), pickable=True, stroked=False, radius_min_pixels=2))
    if "Wildfire records seen" in show:
        layers.append(pdk.Layer("ScatterplotLayer", pts[pts["matched"]], get_position=["lon", "lat"], get_radius="radius",
                                get_fill_color=rgb(COLORS[0], 200), pickable=True, line_width_min_pixels=1,
                                get_line_color=[255, 255, 255], stroked=True, radius_min_pixels=3))
    if "Unmatched satellite fires" in show:
        um = fires[fires["label"] != "wildfire record"].assign(
            name=lambda x: x["label"].map(LABELS), acres=np.nan, date=lambda x: x["start_utc"].dt.strftime("%Y-%m-%d"))
        layers.append(pdk.Layer("ScatterplotLayer", um[["lon", "lat", "name", "date", "n_detections"]], get_position=["lon", "lat"],
                                get_radius=600, radius_min_pixels=2, get_fill_color=rgb(COLORS[1], 170), pickable=True))
    if not layers:
        st.info("Pick at least one layer.")
    else:
        st.pydeck_chart(pdk.Deck(layers=layers, initial_view_state=pdk.ViewState(latitude=39.4, longitude=-111.6, zoom=5.6),
                                 tooltip={"text": "{name}\n{date}\n{acres} acres"}, map_style=None), height=560)
        st.caption("Blue: records matched to a satellite fire. Gray: never seen. Orange: satellite fires with no "
                   "wildfire record (hover for the likely explanation). Dot size grows with final fire size.")

# --------------------------------------------------------------------------- fire explorer
with tabs[2]:
    st.subheader("Explore one fire")
    pool = f[f["matched"]].sort_values("final_acres", ascending=False)
    if pool.empty:
        st.info("No seen fires in the current selection.")
    else:
        opts = {f"{r['name']} ({r['year']}, {r['final_acres']:,.0f} ac)": r["incident_id"] for _, r in pool.head(400).iterrows()}
        default = next((k for k in opts if k.startswith("Dollar Ridge (2018")), list(opts)[0])
        pick = st.selectbox("Fire (largest first, seen fires only)", list(opts), index=list(opts).index(default))
        inc_id = opts[pick]
        rec = pool[pool["incident_id"] == inc_id].iloc[0]
        ids = links[(links["incident_id"] == inc_id) & links["assigned"]]["sat_fire_id"].tolist()
        px = det[det[fire_col].isin(ids)].copy()
        order = {sid: i + 1 for i, sid in enumerate(fires.set_index("sat_fire_id").loc[ids].sort_values("start_utc").index)} \
            if ids else {}
        px["piece"] = px[fire_col].map(order)
        px["days"] = (px["acq_utc"] - rec["discovery_utc"]).dt.total_seconds() / 86400
        c = st.columns(4)
        c[0].metric("Final size", f"{rec['final_acres']:,.0f} ac")
        c[1].metric("Satellite fires", f"{len(ids)}", help="Gaps of more than 72 h between detections start a new satellite fire.")
        c[2].metric("Lead time", f"{rec['sat_lead_hours']:+.1f} h")
        c[3].metric("Pixels", f"{len(px):,}")
        st.caption(f"Discovered {rec['discovery_utc']:%Y-%m-%d %H:%M} UTC · cause: {rec['cause']} · matched "
                   f"{'inside its mapped perimeter' if rec.get('via') == 'perimeter' else 'by search radius'}.")
        if px.empty:
            st.info("No satellite detections are available for this matched record.")
        else:
            px["color"] = [rgb(COLORS[0] if p == 1 else COLORS[1]) for p in px["piece"]]
            px["label"] = "Satellite fire " + px["piece"].astype(int).astype(str) + " · " + px["satellite"] + " · " + \
                px["acq_utc"].dt.strftime("%Y-%m-%d %H:%M")
            layers = [pdk.Layer("ScatterplotLayer", px[["lon", "lat", "color", "label", "frp"]], get_position=["lon", "lat"],
                                get_fill_color="color", get_radius=190, pickable=True)]
            geom = d["perims"].get(str(inc_id).strip("{}").upper())
            if geom is not None:
                layers.insert(0, pdk.Layer("GeoJsonLayer", {"type": "Feature", "geometry": geom.__geo_interface__},
                                           stroked=True, filled=False, get_line_color=[90, 90, 90], line_width_min_pixels=2))
            layers.append(pdk.Layer("ScatterplotLayer", pd.DataFrame({"lon": [rec["lon"]], "lat": [rec["lat"]], "label": ["Reported origin"]}),
                                    get_position=["lon", "lat"], get_fill_color=[25, 25, 25, 255], get_radius=420, pickable=True))
            span = max(px["lat"].max() - px["lat"].min(), (px["lon"].max() - px["lon"].min()) * 0.77, 0.01)
            view = pdk.ViewState(latitude=(px["lat"].max() + px["lat"].min()) / 2, longitude=(px["lon"].max() + px["lon"].min()) / 2,
                                 zoom=float(np.clip(9.3 - np.log2(span / 0.3), 6, 12)))
            st.pydeck_chart(pdk.Deck(layers=layers, initial_view_state=view, tooltip={"text": "{label}"}, map_style=None), height=430)
            per = px.groupby(["piece", "acq_utc", "days", "satellite"]).agg(pixels=("lat", "size"), frp=("frp", "sum")).reset_index()
            per["piece_name"] = "Satellite fire " + per["piece"].astype(int).astype(str)
            per["kind"] = np.where(per["piece"] == 1, "first satellite fire", "later satellite fires")
            tl = alt.Chart(per).mark_circle(opacity=0.8, stroke="white", strokeWidth=1).encode(
                x=alt.X("days:Q", title="Days since official discovery"),
                y=alt.Y("piece_name:N", title=None, sort=sorted(per["piece_name"].unique(), key=lambda s: int(s.split()[-1]))),
                size=alt.Size("pixels:Q", title="Pixels", scale=alt.Scale(range=[20, 600])),
                color=alt.Color("kind:N", scale=alt.Scale(domain=["first satellite fire", "later satellite fires"],
                                                           range=COLORS[:2]), legend=alt.Legend(orient="top", title=None)),
                tooltip=["piece_name", "satellite", alt.Tooltip("acq_utc:T", title="Overpass (UTC)"), "pixels",
                         alt.Tooltip("frp:Q", title="FRP (MW)", format=".1f")])
            st.altair_chart((tl + alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color="#191919").encode(x="x:Q"))
                            .properties(height=max(120, 28 * per["piece"].nunique()), title="Each dot is one overpass"),
                            width="stretch")
            st.caption("Blue = the first satellite fire, orange = later satellite fires (after a gap of more than 72 h). "
                       "Gray outline = mapped perimeter, black dot = reported origin.")

# --------------------------------------------------------------------------- outliers
with tabs[3]:
    st.subheader("What satellites see that is not a wildfire record")
    vc = fires["label"].map(LABELS).value_counts().rename_axis("label").reset_index(name="satellite fires")
    vc["order"] = vc["label"].map({v: i for i, v in enumerate(LABELS.values())})
    lab_sort = [v for v in LABELS.values() if v in set(vc["label"])]
    bar = alt.Chart(vc).mark_bar(cornerRadiusEnd=4, height=22).encode(
        y=alt.Y("label:N", sort=lab_sort, title=None, axis=alt.Axis(labelLimit=300)), x=alt.X("satellite fires:Q"),
        color=alt.Color("label:N", scale=alt.Scale(domain=list(LABELS.values()), range=COLORS[:5]), legend=None),
        tooltip=["label", "satellite fires"])
    st.altair_chart((bar + bar.mark_text(align="left", dx=4).encode(text="satellite fires:Q", color=alt.value("#191919")))
                    .properties(height=200), width="stretch")
    st.markdown("**Recurring hot spots**: ~750 m cells that light up on 8+ days across 3+ years. Wildfires rarely do "
                "that; gas flares and industrial sites do. They cluster in the Uinta Basin oil and gas fields and along "
                "the Wasatch Front. *Likely* explanations: individual sites have not been checked.")
    cells = d["hotspot_cells"]
    rec_cells = cells[cells["recurring"]].assign(radius=lambda x: np.clip(x["n_days"], 8, 200) * 12,
                                                 label=lambda x: x["n_days"].astype(str) + " days with detections, "
                                                 + x["first_year"].astype(str) + "–" + x["last_year"].astype(str))
    static = det[det["type"].isin([2, 3])].assign(label=lambda x: "FIRMS flag: " + x["firms_type"])
    st.pydeck_chart(pdk.Deck(layers=[
        pdk.Layer("ScatterplotLayer", static[["lon", "lat", "label"]], get_position=["lon", "lat"], get_radius=250,
                  radius_min_pixels=2, get_fill_color=rgb(COLORS[1], 160), pickable=True),
        pdk.Layer("ScatterplotLayer", rec_cells[["lon", "lat", "radius", "label"]], get_position=["lon", "lat"],
                  get_radius="radius", radius_scale=6, radius_min_pixels=3, get_fill_color=rgb(COLORS[0], 170),
                  pickable=True)],
        initial_view_state=pdk.ViewState(latitude=39.6, longitude=-111.4, zoom=5.8), tooltip={"text": "{label}"},
        map_style=None), height=480)
    st.caption("Blue: recurring cells we found (size = days with detections). Orange: pixels NASA FIRMS already flags as "
               "static land sources or offshore (Great Salt Lake).")

# --------------------------------------------------------------------------- data & method
with tabs[3]:
    st.subheader("How the join works")
    st.markdown(
        """
1. **Satellite fires.** S-NPP fire pixels within 1.5 km and 72 hours of each other are
   chained into one satellite fire. Only pixels FIRMS labels as presumed vegetation fire (type 0) are used.
2. **Candidates.** A satellite fire is a candidate for a record if one of its pixels is inside the record's mapped
   perimeter (+1 km), or within a search radius of the reported origin: 2 km, or twice the radius of a circle the size
   of the final fire if that is bigger (max 25 km). It must also fall between 3 days before discovery and 1 day after
   the fire was declared out.
3. **Assignment.** Each satellite fire goes to the candidate record discovered closest in time to its first pixel. A
   long fire can collect several satellite fires.
**Limits.** WFIGS only covers agencies that report to it; origins can be off; fire-out times are often recorded late;
records with no perimeter rely on the search radius, which can sweep in nearby hot spots for very large fires.
"""
    )
    st.download_button("Download the filtered fire records (CSV)",
                       f.drop(columns=[c for c in f.columns if f[c].dtype == "category"]).to_csv(index=False).encode(),
                       file_name="utah_fires_filtered.csv", mime="text/csv")
