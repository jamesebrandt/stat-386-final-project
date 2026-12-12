"""One-off synchronization of processed outputs and EDA to S-NPP only."""

import ast
import json
import sys
import types
from pathlib import Path

import pandas as pd

# Import the analysis module without running firelink.__init__ (the external runtime
# used for this data edit does not include all acquisition dependencies).
package = types.ModuleType("firelink")
package.__path__ = [str(Path("src/firelink").resolve())]
sys.modules["firelink"] = package
from firelink.analyze import label_satellite_fires, recurring_hotspots

root = Path(".")
processed = root / "data" / "processed"

detections = pd.read_parquet(processed / "detections.parquet")
detections = detections.loc[detections["satellite"].eq("S-NPP")].copy().reset_index(drop=True)
detections = detections.drop(columns=["sat_fire_multi"], errors="ignore")
detections["detection_id"] = range(len(detections))

fire_pixels = detections["type"].eq(0)
hotspot_cells, recurring_mask = recurring_hotspots(detections.loc[fire_pixels])
detections["recurring_cell"] = False
detections.loc[detections.loc[fire_pixels].index, "recurring_cell"] = recurring_mask.to_numpy()
detections.to_parquet(processed / "detections.parquet", index=False)
hotspot_cells.to_parquet(processed / "hotspot_cells.parquet", index=False)

fires = pd.read_parquet(processed / "sat_fires_snpp.parquet")
links = pd.read_parquet(processed / "links_snpp.parquet")
recurring_share = detections.dropna(subset=["sat_fire_snpp"]).groupby("sat_fire_snpp")["recurring_cell"].mean()
recurring_ids = recurring_share[recurring_share > 0.5].index.astype(int)
fires["label"] = label_satellite_fires(fires, links, recurring_ids).to_numpy()
fires.to_parquet(processed / "sat_fires_snpp.parquet", index=False)

matches = pd.read_parquet(processed / "incident_matches.parquet")
matches = matches.loc[matches["scenario"].eq("snpp")].copy()
matches = matches.drop(columns=["first_noaa20_utc", "first_terra_utc", "first_aqua_utc"], errors="ignore")
matches.to_parquet(processed / "incident_matches.parquet", index=False)

for name in ("sat_fires_multi.parquet", "links_multi.parquet"):
    obsolete = processed / name
    if obsolete.exists():
        obsolete.unlink()

notebook_path = root / "notebooks" / "02_satellite_fire_eda.ipynb"
notebook = json.loads(notebook_path.read_text(encoding="utf-8"))
kept = []
skip = False
for cell in notebook["cells"]:
    source = "".join(cell.get("source", []))
    if cell["cell_type"] == "markdown" and source.startswith("## 8. What the newer satellites add"):
        skip = True
        continue
    if skip and cell["cell_type"] == "markdown" and source.startswith("## 9. The join space:"):
        skip = False
        source = source.replace("## 9. The join space:", "## 8. The join space:")
        cell["source"] = source.splitlines(keepends=True)
        kept.append(cell)
        continue
    if not skip:
        kept.append(cell)

for cell in kept:
    source = "".join(cell.get("source", []))
    if cell["cell_type"] == "markdown":
        source = source.replace(
            "VIIRS NOAA-20 and MODIS detections, and NIFC fire perimeters).",
            "and NIFC fire perimeters).",
        )
    else:
        source = source.replace(
            'fs, fm = d["sat_fires_snpp"], d["sat_fires_multi"]',
            'fs = d["sat_fires_snpp"]',
        )
        source = source.replace('snpp, multi = scen("snpp"), scen("multi")', 'snpp = scen("snpp")')
        source = source.replace(
            'pd.DataFrame({s: [scen(s)["matched"].sum()] for s in ("snpp", "multi")}, index=["records matched"])',
            'pd.DataFrame({"snpp": [snpp["matched"].sum()]}, index=["records matched"])',
        )
        source = source.replace(
            'tabs = {"Satellite-first join (S-NPP)": fl.rate_table(snpp, "size_class"),\n'
            '        "Satellite-first, all satellites*": fl.rate_table(multi, "size_class")}',
            'tabs = {"Satellite-first join (S-NPP)": fl.rate_table(snpp, "size_class")}',
        )
        source = source.replace(
            'ax.set_xlabel("Final fire size   ·   whiskers: 95% intervals   ·   *NOAA-20 only from 2018")',
            'ax.set_xlabel("Final fire size   ·   whiskers: 95% intervals")',
        )
        source = source.replace(
            'passes = det.groupby(["satellite", "daynight"])["acq_local_hour"].median().unstack()',
            'passes = det.groupby("daynight")["acq_local_hour"].median()',
        )
        old = '''for lo, hi, lab in ((passes.loc[["S-NPP", "NOAA-20", "Aqua"], "D"].min(), passes.loc[["S-NPP", "NOAA-20", "Aqua"], "D"].max(), "VIIRS + Aqua"),
                    (passes.loc[["S-NPP", "NOAA-20", "Aqua"], "N"].min(), passes.loc[["S-NPP", "NOAA-20", "Aqua"], "N"].max(), "VIIRS + Aqua"),
                    (passes.loc["Terra", "D"] - 0.05, passes.loc["Terra", "D"] + 0.05, "Terra"),
                    (passes.loc["Terra", "N"] - 0.05, passes.loc["Terra", "N"] + 0.05, "Terra")):
    ax.axvspan(lo - 0.1, hi + 0.1, color=C[1], alpha=0.25, lw=0)
    ax.text((lo + hi) / 2, h.max() * (1.10 if lab == "Terra" else 1.03), lab, ha="center", fontsize=8, color=fp.TEXT2)'''
        new = '''for dn, lab in (("D", "S-NPP day"), ("N", "S-NPP night")):
    hour = passes.loc[dn]
    ax.axvspan(hour - 0.1, hour + 0.1, color=C[1], alpha=0.25, lw=0)
    ax.text(hour, h.max() * 1.05, lab, ha="center", fontsize=8, color=fp.TEXT2)'''
        source = source.replace(old, new)
    cell["source"] = source.splitlines(keepends=True)
    if cell["cell_type"] == "code":
        cell["outputs"] = []
        cell["execution_count"] = None

notebook["cells"] = kept
for index, cell in enumerate(cell for cell in kept if cell["cell_type"] == "code"):
    ast.parse("".join(cell["source"]), filename=f"notebook-cell-{index}")
notebook_path.write_text(json.dumps(notebook, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

obsolete_figure = root / "notebooks" / "figures" / "fig11_new_satellites.png"
if obsolete_figure.exists():
    obsolete_figure.unlink()

print("S-NPP detections:", len(detections))
print("hotspot cells:", len(hotspot_cells))
print("S-NPP match rows:", len(matches))
print("labels:", fires["label"].value_counts().to_dict())
print("notebook code cells parsed:", sum(cell["cell_type"] == "code" for cell in kept))
