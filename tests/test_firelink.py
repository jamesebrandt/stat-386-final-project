"""Tests for firelink's analysis functions and the new build workflow.

Source requests are mocked in build tests so the suite never needs the network.
"""

import importlib

import numpy as np
import pandas as pd
import pytest

import firelink as fl
from firelink.geo import acres_to_radius_km, to_xyz_km

T0 = pd.Timestamp("2020-07-01 20:00", tz="UTC")


def make_detections(rows):
    """rows: (lat, lon, hours after T0, frp, satellite)"""
    df = pd.DataFrame(rows, columns=["lat", "lon", "h", "frp", "satellite"])
    df["acq_utc"] = T0 + pd.to_timedelta(df["h"], unit="h")
    df["confidence_class"] = "nominal"
    df["daynight"] = "D"
    df["type"] = 0
    df["year"] = df["acq_utc"].dt.year
    df["detection_id"] = np.arange(len(df))
    return df.drop(columns="h")


def make_incidents(rows):
    """rows: (id, lat, lon, discovery hours after T0, final acres, active days)"""
    df = pd.DataFrame(rows, columns=["incident_id", "lat", "lon", "h", "final_acres", "days"])
    df["discovery_utc"] = T0 + pd.to_timedelta(df["h"], unit="h")
    df["active_end_utc"] = df["discovery_utc"] + pd.to_timedelta(df["days"], unit="D")
    return df.drop(columns=["h", "days"])


def raw_firms():
    return pd.DataFrame({
        "latitude": [40.0], "longitude": [-111.0], "acq_date": ["2020-07-01"],
        "acq_time": ["1900"], "satellite": ["N"], "confidence": ["h"], "frp": [5.0],
        "bright_ti4": [330.0], "scan": [0.4], "track": [0.4], "daynight": ["D"], "type": [0],
    })


def raw_wfigs():
    return pd.DataFrame({
        "IrwinID": ["INC-1"], "UniqueFireIdentifier": ["2020-UT-1"], "IncidentName": ["Test Fire"],
        "IncidentTypeCategory": ["WF"], "FireDiscoveryDateTime": ["2020-07-01T20:00:00Z"],
        "ContainmentDateTime": ["2020-07-02T20:00:00Z"], "FireOutDateTime": [None],
        "IncidentSize": [10.0], "DiscoveryAcres": [0.1], "FireCause": ["Unknown"],
        "POOLandownerKind": ["Private"], "POOLandownerCategory": ["Private"],
        "POOProtectingAgency": ["UT-UTDIF"], "POOCounty": ["Test"],
        "geometry_latitude": [40.0], "geometry_longitude": [-111.0],
    })


def mock_build_sources(monkeypatch):
    build_module = importlib.import_module("firelink.build")

    monkeypatch.setattr(build_module.acquire, "fetch_wfigs_incidents", lambda **kwargs: raw_wfigs())
    monkeypatch.setattr(build_module.acquire, "fetch_perimeters", lambda **kwargs: {
        "type": "FeatureCollection", "features": [], "metadata": {"source": "test"}
    })
    monkeypatch.setattr(build_module.clean, "load_firms", lambda: raw_firms())


def test_haversine_one_degree_latitude():
    assert fl.haversine_km(40, -111, 41, -111) == pytest.approx(111.2, abs=0.2)


def test_chord_distance_matches_haversine_nearby():
    a, b = to_xyz_km([40.0], [-111.0]), to_xyz_km([40.01], [-111.01])
    assert np.linalg.norm(a - b) == pytest.approx(fl.haversine_km(40.0, -111.0, 40.01, -111.01), rel=1e-4)


def test_utah_polygon_excludes_wyoming_notch():
    inside = fl.in_polygon([-112.0, -110.5, -110.5], [41.5, 41.5, 40.5])
    assert inside.tolist() == [True, False, True]


def test_acres_to_radius():
    # 1 km^2 = 247.1 acres -> radius sqrt(1/pi) = 0.564 km
    assert acres_to_radius_km(247.105) == pytest.approx(0.564, abs=0.001)


def test_size_class_edges():
    assert fl.size_class([0.1, 0.25, 0.3, 5, 1000, 5000]).tolist() == [
        "≤0.25 ac", "≤0.25 ac", "0.25–1 ac", "1–10 ac", "100–1,000 ac", "1,000+ ac"]


def test_link_chains_nearby_pixels_and_splits_after_gap():
    det = make_detections([
        (40.000, -111.000, 0, 5, "S-NPP"),
        (40.005, -111.000, 12, 5, "S-NPP"),   # 0.56 km away, 12 h later -> same fire
        (40.010, -111.000, 24, 5, "S-NPP"),   # chains through the second pixel
        (40.010, -111.000, 24 + 100, 5, "S-NPP"),  # same place, 100 h later -> new fire (72 h link)
        (40.500, -111.000, 0, 5, "S-NPP"),    # 55 km away -> separate fire
    ])
    labels = fl.link_detections(det, link_km=1.5, link_hours=72)
    assert labels[0] == labels[1] == labels[2]
    assert labels[3] != labels[0]
    assert len(set(labels)) == 3


def test_summary_counts_and_first_pass_frp():
    det = make_detections([
        (40.000, -111.000, 0, 5, "S-NPP"),
        (40.003, -111.000, 0, 7, "S-NPP"),
        (40.006, -111.000, 12, 50, "S-NPP"),
    ])
    det, fires = fl.build_satellite_fires(det)
    f = fires.iloc[0]
    assert len(fires) == 1
    assert f["n_detections"] == 3 and f["n_overpasses"] == 2
    assert f["frp_first"] == pytest.approx(12) and f["frp_max"] == 50
    assert f["satellites"] == "S-NPP" and f["first_satellite"] == "S-NPP"


def test_sign_convention_positive_means_satellite_first():
    # satellite sees the fire 5 h before the official discovery
    det = make_detections([(40.0, -111.0, 0, 5, "S-NPP")])
    inc = make_incidents([("A", 40.001, -111.0, 5, 50, 1)])
    det, fires = fl.build_satellite_fires(det)
    _, summary = fl.match_fires_to_incidents(fires, det, inc)
    assert summary.loc[0, "sat_lead_hours"] == pytest.approx(5)


def test_big_fire_matches_beyond_2km_but_small_fire_does_not():
    # pixels 6 km from the reported origin, 1 day after discovery
    det = make_detections([(40.054, -111.0, 24, 30, "S-NPP")])
    big = make_incidents([("BIG", 40.0, -111.0, 0, 20000, 5)])   # 2x circle radius ~ 14 km
    small = make_incidents([("SMALL", 40.0, -111.0, 0, 1, 5)])
    det, fires = fl.build_satellite_fires(det)
    assert fl.match_fires_to_incidents(fires, det, big)[1].loc[0, "matched"]
    assert not fl.match_fires_to_incidents(fires, det, small)[1].loc[0, "matched"]


def test_late_fragment_of_long_fire_is_kept():
    # first piece at discovery, second piece 10 days later (after a gap): both belong to the fire
    det = make_detections([(40.0, -111.0, 2, 10, "S-NPP"), (40.01, -111.0, 240, 10, "S-NPP")])
    inc = make_incidents([("LONG", 40.0, -111.0, 0, 5000, 30)])
    det, fires = fl.build_satellite_fires(det)
    assert len(fires) == 2
    links, summary = fl.match_fires_to_incidents(fires, det, inc)
    assert summary.loc[0, "n_sat_fires"] == 2
    assert summary.loc[0, "sat_lead_hours"] == pytest.approx(-2)


def test_each_satellite_fire_goes_to_closest_in_time_incident():
    det = make_detections([(40.0, -111.0, 300, 10, "S-NPP")])
    inc = make_incidents([
        ("OLD_BIG", 40.02, -111.0, 0, 50000, 60),   # long fire nearby, discovered 300 h earlier
        ("NEW", 40.0, -111.0, 298, 2, 1),          # new start discovered 2 h before the pixel
    ])
    det, fires = fl.build_satellite_fires(det)
    links, summary = fl.match_fires_to_incidents(fires, det, inc)
    assigned = links.loc[links["assigned"], "incident_id"].tolist()
    assert assigned == ["NEW"]
    assert summary.set_index("incident_id").loc["OLD_BIG", "matched"] == False  # noqa: E712


def test_perimeter_match():
    from shapely.geometry import Polygon
    det = make_detections([(40.10, -111.0, 10, 10, "S-NPP")])           # 11 km north of the point
    inc = make_incidents([("P", 40.0, -111.0, 0, 300, 3)])              # small radius would miss it
    perims = {"P": Polygon([(-111.05, 39.98), (-110.95, 39.98), (-110.95, 40.12), (-111.05, 40.12)])}
    det, fires = fl.build_satellite_fires(det)
    links, summary = fl.match_fires_to_incidents(fires, det, inc, perimeters=perims)
    assert summary.loc[0, "matched"] and links.loc[0, "via"] == "perimeter"


def test_wilson_interval_bounds():
    lo, hi = fl.wilson_interval(5, 10)
    assert 0 < lo < 0.5 < hi < 1


def test_recurring_hotspots_flags_repeat_location():
    rows = [(40.0, -110.0, 24 * 365 * y + 24 * d, 3, "S-NPP") for y in range(4) for d in range(3)]
    rows.append((38.0, -112.0, 0, 3, "S-NPP"))
    det = make_detections(rows)
    det["year"] = det["acq_utc"].dt.year
    cells, mask = fl.recurring_hotspots(det, min_years=3, min_days=8)
    assert mask.iloc[:-1].all() and not mask.iloc[-1]


def test_clean_detections_keeps_s_npp_viirs():
    viirs = pd.DataFrame({"latitude": [40.0], "longitude": [-111.0], "acq_date": ["2020-07-01"],
                          "acq_time": ["930"], "satellite": ["N"], "confidence": ["h"], "frp": [3.0],
                          "bright_ti4": [330.0], "scan": [0.4], "track": [0.4], "daynight": ["N"], "type": [0]})
    cleaned = fl.clean_detections(viirs)
    assert cleaned.loc[0, "satellite"] == "S-NPP" and cleaned.loc[0, "instrument"] == "VIIRS"
    assert cleaned.loc[0, "confidence_class"] == "high"
    assert cleaned.loc[0, "acq_utc"] == pd.Timestamp("2020-07-01 09:30", tz="UTC")


def test_load_firms_reads_bundled_archive():
    raw = fl.load_firms()
    assert len(raw) > 50_000
    assert {"latitude", "longitude", "acq_date", "acq_time"}.issubset(raw.columns)


def test_load_firms_reads_user_json(tmp_path):
    path = tmp_path / "firms.json"
    path.write_text(raw_firms().to_json(orient="records"), encoding="utf-8")
    loaded = fl.load_firms(path)
    assert len(loaded) == 1 and loaded.loc[0, "latitude"] == pytest.approx(40.0)


def test_build_returns_tables_without_saving_by_default(monkeypatch, tmp_path):
    mock_build_sources(monkeypatch)
    monkeypatch.chdir(tmp_path)

    tables = fl.build()

    assert set(tables) == {
        "incidents", "detections", "sat_fires_snpp", "incident_matches",
        "links_snpp", "hotspot_cells", "perimeters",
    }
    assert isinstance(tables["incidents"], pd.DataFrame)
    assert tables["incident_matches"].loc[0, "matched"]
    assert tables["incident_matches"].loc[0, "sat_lead_hours"] == pytest.approx(1.0)
    assert list(tmp_path.iterdir()) == []


def test_build_saves_only_when_output_dir_is_requested(monkeypatch, tmp_path):
    mock_build_sources(monkeypatch)
    out = tmp_path / "my-results"

    tables = fl.build(output_dir=out)
    loaded = fl.load_processed(out)

    assert (out / "incidents.parquet").exists()
    assert (out / "perimeters_ut.geojson").exists()
    assert len(loaded["incidents"]) == len(tables["incidents"]) == 1
    assert loaded["perimeters"]["type"] == "FeatureCollection"
