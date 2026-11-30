"""Audit the reliability of FIRESTAT's 'who discovered the fire' variables.

Tests:
1. Annual record coverage (1960-2024), wildfire vs prescribed fire, agency mix.
2. Balanced-panel check: do detector trends hold when restricting to admin units
   that report consistently across 1986-2019 (or did unit dropouts drive trends)?
3. Missingness, blank/unclassified codes, and the 2001-2005 1-digit -> 2-digit
   code transition (including how individual states/units switched).
4. Cross-check of `fire_detector` codes against free-text `discovered_by_descr`,
   specifically testing whether `0 - Others` is truly "Public" or a mixed catch-all.
5. Sensitivity of the 1986-2019 trend to grouping `0 - Others` with Public vs
   keeping it separate.
6. Construct validity: detector group vs cause (Lightning vs Human), discovery hour
   of day, WUI flag, and final fire size.

Usage:
    python explore_fire_detector_reliability.py FIRESTAT_CSV [OUT_DIR]
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 40)
pd.set_option("display.max_rows", 120)

# Two groupings to compare sensitivity of `0 - Others`:
# - GROUP_WITH_0_IN_PUBLIC matches the 2026-11-05 exploration.
# - GROUP_SEPARATE_0 isolates `0 - Others` as its own bucket.
BASE_GROUPS = {
    "Lookout": ["1", "2", "22", "23"],
    "Aircraft": ["7", "8", "70", "71", "72", "73", "74", "79"],
    "Agency/coop staff": [
        "3", "4", "5", "6", "12", "13", "24", "25",
        "30", "31", "32", "38", "39", "44", "45",
    ],
    "Public_explicit": ["10", "11", "19", "20", "21", "29", "40", "41", "42", "43", "49"],
    "Zero_Others": ["0"],
    "Automated/IR/satellite": ["9", "50", "60", "75", "76", "80"],
}

CODE_TO_SEP = {code: grp for grp, codes in BASE_GROUPS.items() for code in codes}

# Regex classifiers for auditing free-text `discovered_by_descr`
DESCR_PATTERNS = [
    ("Lookout_kw", re.compile(r"\b(l\.?o\.?|lookout|look\s*out|tower|butte|mtn|mountain|peak)\b", re.I)),
    ("Aircraft_kw", re.compile(r"\b(air|aa\d*|air\s*attack|aerial|pilot|plane|heli|helo|flight|faa|aviation|detection\s*flight)\b", re.I)),
    ("Agency_patrol_kw", re.compile(r"\b(usfs|fs|patrol|engine|crew|bc\d*|div|prevention|guard|ranger|sheriff|scso|deputy|fire\s*dept|fd|vfd|employee|staff|contractor|coop|forest\s*service|blm|bia|nps)\b", re.I)),
    ("Public_kw", re.compile(r"\b(public|caller|911|passerby|passer\s*by|camper|visitor|hiker|resident|neighbor|land\s*owner|landowner|motorist|driver|citizen|hunter|fisher|tourist|reporting\s*party|rp)\b", re.I)),
    ("Unknown_kw", re.compile(r"^(unk|unknown|n/?a|none|\?+|-+)$", re.I)),
]


def classify_descr(text: object) -> str:
    """Classify free-text `discovered_by_descr` into broad keyword buckets."""
    if not isinstance(text, str) or not text.strip():
        return "Missing"
    cleaned = text.strip()
    for label, pat in DESCR_PATTERNS:
        if pat.search(cleaned):
            return label
    return "Other_text"


def section(title: str) -> None:
    print(f"\n{'=' * 80}\n{title}\n{'=' * 80}")


def main(csv_path: Path, out_dir: Path | None = None) -> None:
    df = pd.read_csv(csv_path, low_memory=False)
    for col in ["ignition", "discovery", "initial_response", "contained", "fire_out"]:
        df[col] = pd.to_datetime(df[col], errors="coerce")

    df["year"] = pd.to_numeric(df["discover_year"], errors="coerce")
    df["code"] = df["fire_detector"].fillna("").astype(str).str.split("-").str[0].str.strip()
    df["code_clean"] = df["code"].where(df["code"] != "", "<BLANK>")
    df["group_sep0"] = df["code"].map(CODE_TO_SEP).fillna("Unknown/Unclassified")
    df["group_pub0"] = df["group_sep0"].replace(
        {"Public_explicit": "Public (incl 0)", "Zero_Others": "Public (incl 0)"}
    )
    df["is_2digit"] = df["code"].isin(
        [c for c in CODE_TO_SEP if len(c) == 2] + ["98", "99"]
    )
    df["is_1digit"] = df["code"].isin([str(i) for i in range(10)])

    # 1. Coverage & volume
    section("1. ANNUAL RECORD COVERAGE & PRESCRIBED FIRE CHECK")
    yr_counts = df.groupby("year", dropna=False).size()
    print("Total rows:", len(df))
    print("Years < 1986 rows:", int(yr_counts[yr_counts.index < 1986].sum()))
    print("Years 1986-2019 rows:", int(yr_counts[(yr_counts.index >= 1986) & (yr_counts.index <= 2019)].sum()))
    print("Years >= 2020 rows:", yr_counts[yr_counts.index >= 2020].to_dict())
    print("Prescribed fire counts (all years):", df["prescribed_fire"].value_counts(dropna=False).to_dict())

    d = df[df["year"].between(1986, 2019)].copy()
    d["block"] = pd.cut(
        d["year"],
        [1985, 1990, 1995, 2000, 2005, 2010, 2015, 2019],
        labels=["86-90", "91-95", "96-00", "01-05", "06-10", "11-15", "16-19"],
    )

    print("\nPrescribed fire == 'Y' detector group breakdown (1986-2019):")
    rx = d[d["prescribed_fire"] == "Y"]
    print(rx["group_sep0"].value_counts(dropna=False).to_dict())

    # Focus reliability analysis on non-prescribed fires (prescribed_fire != 'Y')
    wf = d[d["prescribed_fire"] != "Y"].copy()
    print(f"\nNon-prescribed rows 1986-2019: {len(wf):,} (excluded {len(d) - len(wf):,} prescribed)")

    # 2. Missingness, blanks, unclassified, and 1-digit vs 2-digit transition
    section("2. CODING TRANSITION (1-DIGIT vs 2-DIGIT) & UNCLASSIFIED SHARES")
    trans = wf.groupby("year").agg(
        n=("objectid", "size"),
        pct_1digit=("is_1digit", lambda s: round(s.mean() * 100, 1)),
        pct_2digit=("is_2digit", lambda s: round(s.mean() * 100, 1)),
        pct_zero_others=("code", lambda s: round((s == "0").mean() * 100, 1)),
        pct_blank_or_98_99=("code", lambda s: round(s.isin(["", "98", "99"]).mean() * 100, 2)),
        pct_descr_filled=("discovered_by_descr", lambda s: round(s.notna().mean() * 100, 1)),
    )
    print(trans.to_string())

    # Check state-level adoption of 2-digit codes in 2005-2019
    late = wf[wf["year"] >= 2006]
    state_coding = late.groupby("state_name").agg(
        n=("objectid", "size"),
        pct_2digit=("is_2digit", lambda s: round(s.mean() * 100, 1)),
        pct_zero=("code", lambda s: round((s == "0").mean() * 100, 1)),
        pct_unknown=("group_sep0", lambda s: round((s == "Unknown/Unclassified").mean() * 100, 1)),
    ).sort_values("n", ascending=False)
    print("\nTop 15 states (2006-2019) - 2-digit adoption vs still using '0 - Others':")
    print(state_coding.head(15).to_string())

    # 3. Cross-check fire_detector vs discovered_by_descr
    section("3. CROSS-CHECK: `fire_detector` vs FREE-TEXT `discovered_by_descr`")
    wf["descr_bucket"] = wf["discovered_by_descr"].apply(classify_descr)
    has_descr = wf[wf["descr_bucket"] != "Missing"].copy()
    print(f"Rows with non-empty discovered_by_descr (1986-2019): {len(has_descr):,}")

    ct_descr = pd.crosstab(has_descr["group_sep0"], has_descr["descr_bucket"], normalize="index") * 100
    ct_descr_cnt = has_descr.groupby("group_sep0").size().rename("n_with_descr")
    ct_out = ct_descr.round(1).join(ct_descr_cnt)
    print("\nRow % of keyword matches in `discovered_by_descr` by detector group:")
    print(ct_out.to_string())

    print("\nTop 20 raw `discovered_by_descr` values when `fire_detector` == '0 - Others':")
    z_descr = has_descr[has_descr["code"] == "0"]["discovered_by_descr"].str.strip()
    print(z_descr.value_counts().head(20).to_string())

    print("\nTop 15 raw `discovered_by_descr` values when `fire_detector` == '41 - Passerby':")
    p_descr = has_descr[has_descr["code"] == "41"]["discovered_by_descr"].str.strip()
    print(p_descr.value_counts().head(15).to_string())

    print("\nTop 15 raw `discovered_by_descr` values when `fire_detector` == '1 - Agency Lookout':")
    l_descr = has_descr[has_descr["code"] == "1"]["discovered_by_descr"].str.strip()
    print(l_descr.value_counts().head(15).to_string())

    # 4. Sensitivity of trend to `0 - Others`
    section("4. TREND SENSITIVITY: `0 - Others` SEPARATE vs GROUPED INTO PUBLIC")
    known = wf[wf["group_sep0"] != "Unknown/Unclassified"]
    print("A) Keeping `0 - Others` separate (% of known):")
    print((pd.crosstab(known["block"], known["group_sep0"], normalize="index") * 100).round(1).to_string())
    print("\nB) Grouping `0 - Others` with Public (% of known):")
    print((pd.crosstab(known["block"], known["group_pub0"], normalize="index") * 100).round(1).to_string())

    # 5. Balanced-panel check for admin_unit dropout
    section("5. BALANCED-PANEL CHECK: DO ADMIN UNIT DROPOUTS DRIVE THE TREND?")
    unit_block_counts = wf.groupby(["admin_unit", "block"], observed=True).size().unstack(fill_value=0)
    consistent_units = unit_block_counts[(unit_block_counts >= 10).all(axis=1)].index
    all_units = unit_block_counts.index
    bal = known[known["admin_unit"].isin(consistent_units)]
    print(
        f"Admin units with >=10 fires in EVERY 5-year block (1986-2019): "
        f"{len(consistent_units)} of {len(all_units)} total units "
        f"({len(bal):,} of {len(known):,} known-detector rows)"
    )
    print("\nYearly counts in balanced panel vs all units by block:")
    print(
        pd.DataFrame({
            "all_rows": wf.groupby("block", observed=True).size(),
            "balanced_panel_rows": wf[wf["admin_unit"].isin(consistent_units)].groupby("block", observed=True).size(),
        }).to_string()
    )
    print("\nBalanced-panel detector shares (% of known, `0 - Others` separate):")
    print((pd.crosstab(bal["block"], bal["group_sep0"], normalize="index") * 100).round(1).to_string())
    print("\nBalanced-panel detector shares (% of known, `0 - Others` in Public):")
    print((pd.crosstab(bal["block"], bal["group_pub0"], normalize="index") * 100).round(1).to_string())

    # 6. Construct validity checks
    section("6. CONSTRUCT VALIDITY: CAUSE, TIME OF DAY, WUI, AND FINAL SIZE")
    wf["is_lightning"] = wf["statistical_cause"].astype(str).str.contains("Lightning|^1", case=False, regex=True)
    wf["disc_hour"] = wf["discovery"].dt.hour
    wf["is_daytime_10_19"] = wf["disc_hour"].between(10, 19)
    wf["is_wui"] = wf["wui_fire"].eq("Y")
    wf["is_ge10ac"] = wf["total_acres_burned"].ge(10)

    validity = wf.groupby("group_sep0").agg(
        n=("objectid", "size"),
        pct_lightning=("is_lightning", lambda s: round(s.mean() * 100, 1)),
        pct_day_10_19=("is_daytime_10_19", lambda s: round(s.mean() * 100, 1)),
        pct_wui=("is_wui", lambda s: round(s.mean() * 100, 1)),
        pct_ge10ac=("is_ge10ac", lambda s: round(s.mean() * 100, 1)),
        median_acres=("total_acres_burned", "median"),
    ).sort_values("n", ascending=False)
    print(validity.to_string())

    # Check if 0 - Others shifts in cause/WUI between 1986-2000 and 2006-2019
    print("\nConstruct check for `0 - Others` pre-2001 vs post-2005:")
    z = wf[wf["code"] == "0"].copy()
    z["era"] = np.where(z["year"] <= 2000, "1986-2000", np.where(z["year"] >= 2006, "2006-2019", "2001-2005"))
    print(
        z.groupby("era").agg(
            n=("objectid", "size"),
            pct_lightning=("is_lightning", lambda s: round(s.mean() * 100, 1)),
            pct_day_10_19=("is_daytime_10_19", lambda s: round(s.mean() * 100, 1)),
            pct_ge10ac=("is_ge10ac", lambda s: round(s.mean() * 100, 1)),
        ).to_string()
    )

    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
        trans.to_csv(out_dir / "firestat_yearly_coding_audit.csv")
        ct_out.to_csv(out_dir / "firestat_detector_vs_descr.csv")
        validity.to_csv(out_dir / "firestat_construct_validity.csv")
        print(f"\nSaved audit CSVs to {out_dir}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python explore_fire_detector_reliability.py FIRESTAT_CSV [OUT_DIR]")
    out = Path(sys.argv[2]) if len(sys.argv) >= 3 else None
    main(Path(sys.argv[1]), out)
