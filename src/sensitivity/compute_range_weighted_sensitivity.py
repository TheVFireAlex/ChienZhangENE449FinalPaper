# range-weighted sensitivity (2050, 48 states)

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data" / "gcam_outputs"
MARGINAL_CSV = REPO_ROOT / "data" / "inputs" / "marginal_values.csv"
OUT_DIR = REPO_ROOT / "results" / "tables"
OUT_DIR.mkdir(parents=True, exist_ok=True)

NON_CONTIGUOUS_48 = {"AK", "HI", "PR", "DC", "USA", ""}
EJ_TO_TWH = 1e6 / 3600.0  # 1 TWh * 1 mg/kWh = 1 metric tonne

TECH_ORDER = [
    ("Coal", "PC"),
    ("Coal", "IGCC"),
    ("Gas", "NGCC"),
    ("Biomass", "conv"),
    ("Biomass", "IGCC"),
]

POLLUTANT_ORDER = ["SO2", "NOx", "PM2.5", "NH3"]

# full post-CMP-400 bracket (NH3 0 to koornneef high)
FULL_POST_CMP400_RANGES = {
    ("Coal", "PC"): {"SO2": (1.0, 13.0), "NOx": (205.0, 770.0), "PM2.5": (9.0, 74.0), "NH3": (0.0, 230.0)},
    ("Coal", "IGCC"): {"SO2": (10.0, 51.0), "NOx": (100.0, 550.0), "PM2.5": (34.0, 35.0), "NH3": (0.0, 0.0)},
    ("Gas", "NGCC"): {"SO2": (0.0, 0.0), "NOx": (110.0, 275.0), "PM2.5": (0.0, 0.0), "NH3": (0.0, 119.0)},
    ("Biomass", "conv"): {"SO2": (1.0, 13.0), "NOx": (205.0, 770.0), "PM2.5": (9.0, 74.0), "NH3": (0.0, 230.0)},
    ("Biomass", "IGCC"): {"SO2": (10.0, 51.0), "NOx": (100.0, 550.0), "PM2.5": (34.0, 35.0), "NH3": (0.0, 0.0)},
}

# koornneef min-max only (to match compute_paper_sensitivity.py)
KOORNNEEF_ONLY_RANGES = {
    ("Coal", "PC"): {"SO2": (1.0, 13.0), "NOx": (205.0, 770.0), "PM2.5": (9.0, 74.0), "NH3": (187.0, 230.0)},
    ("Coal", "IGCC"): {"SO2": (10.0, 51.0), "NOx": (100.0, 550.0), "PM2.5": (34.0, 35.0), "NH3": (0.0, 0.0)},
    ("Gas", "NGCC"): {"SO2": (0.0, 0.0), "NOx": (110.0, 275.0), "PM2.5": (0.0, 0.0), "NH3": (2.0, 119.0)},
    ("Biomass", "conv"): {"SO2": (1.0, 13.0), "NOx": (205.0, 770.0), "PM2.5": (9.0, 74.0), "NH3": (187.0, 230.0)},
    ("Biomass", "IGCC"): {"SO2": (10.0, 51.0), "NOx": (100.0, 550.0), "PM2.5": (34.0, 35.0), "NH3": (0.0, 0.0)},
}

# same as above but biomass conv NH3 = 0 on low end
KOORNNEEF_BIO0_RANGES = {
    **KOORNNEEF_ONLY_RANGES,
    ("Biomass", "conv"): {"SO2": (1.0, 13.0), "NOx": (205.0, 770.0), "PM2.5": (9.0, 74.0), "NH3": (0.0, 230.0)},
}

BRACKETS = {
    "full_post_cmp400": FULL_POST_CMP400_RANGES,
    "koornneef_only": KOORNNEEF_ONLY_RANGES,
    "koornneef_bio0": KOORNNEEF_BIO0_RANGES,
}


def filter_ccs48(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["State_clean"] = df["Plant state abbreviation"].astype(str).str.strip()
    df["Fuel_clean"] = df["Fuel Category"].astype(str).str.strip()
    df["Tech_clean"] = df["Tech Type"].astype(str).str.strip()
    tech_mask = pd.Series(False, index=df.index)
    for f, t in TECH_ORDER:
        tech_mask |= (df["Fuel_clean"] == f) & (df["Tech_clean"] == t)
    state_mask = ~df["State_clean"].isin(NON_CONTIGUOUS_48)
    coord_mask = (
        (df["Plant Latitude"] >= 24)
        & (df["Plant Latitude"] <= 50)
        & (df["Plant Longitude"] >= -126)
        & (df["Plant Longitude"] <= -66)
    )
    return df[tech_mask & state_mask & coord_mask].copy()


def compute_subset_rows(
    sub_df: pd.DataFrame,
    mv: pd.DataFrame,
    ranges_map: dict,
    bracket_mode: str,
    state_label: str | None = None,
) -> list[dict]:
    rows = []
    for f, t in TECH_ORDER:
        m = ((sub_df["Fuel_clean"] == f) & (sub_df["Tech_clean"] == t)).to_numpy()
        g_twh = sub_df.loc[m, "Generation (CCS) 2050 (EJ)"].fillna(0.0).to_numpy() * EJ_TO_TWH
        gen_sum_twh = float(np.sum(g_twh))
        cids = sub_df.loc[m, "ISRM cell ID"].to_numpy()

        for pol in POLLUTANT_ORDER:
            md_arr = mv.loc[cids, f"MD_{pol}_low"].to_numpy() if len(cids) > 0 else np.array([], dtype=float)
            mm_arr = mv.loc[cids, f"MM_{pol}_low"].to_numpy() if len(cids) > 0 else np.array([], dtype=float)

            # convert to $M/yr per (mg/kWh)
            weighted_md_sum = float(np.sum(g_twh * md_arr)) if len(g_twh) > 0 else 0.0
            weighted_mm_sum = float(np.sum(g_twh * mm_arr)) if len(g_twh) > 0 else 0.0

            d_dmg_d_ef_m = weighted_md_sum / 1e6
            d_deaths_d_ef = weighted_mm_sum
            siting_potency_usd_t = (weighted_md_sum / gen_sum_twh) if gen_sum_twh > 0 else 0.0

            ef_lo, ef_hi = ranges_map[(f, t)][pol]
            delta_ef = ef_hi - ef_lo
            delta_dmg_m = d_dmg_d_ef_m * delta_ef
            delta_dmg_b = delta_dmg_m / 1000.0
            delta_deaths = d_deaths_d_ef * delta_ef

            row = {
                "bracket_mode": bracket_mode,
                "fuel": f,
                "tech": t,
                "tech_label": f"{f} {t}",
                "pollutant": pol,
                "pair_label": f"{f} {t} {pol}",
                "gen_2050_TWh": gen_sum_twh,
                "ef_low_mg_kwh": ef_lo,
                "ef_high_mg_kwh": ef_hi,
                "delta_ef_mg_kwh": delta_ef,
                "d_dmg_d_ef_M_per_mgkwh": d_dmg_d_ef_m,
                "d_deaths_d_ef_per_mgkwh": d_deaths_d_ef,
                "siting_potency_usd_per_t": siting_potency_usd_t,
                "delta_dmg_M": delta_dmg_m,
                "delta_dmg_B": delta_dmg_b,
                "delta_deaths_yr": delta_deaths,
            }
            if state_label is not None:
                row["state"] = state_label
            rows.append(row)

    total_abs = sum(abs(r["delta_dmg_M"]) for r in rows)
    for r in rows:
        r["importance_share_pct"] = (100.0 * abs(r["delta_dmg_M"]) / total_abs) if total_abs > 0 else 0.0
    return rows


def main() -> None:
    mv = pd.read_csv(MARGINAL_CSV).set_index("cell_ID")
    p_s5_low = pd.read_csv(DATA_DIR / "emissions_and_damages_by_plant_S5_low_gas_stack.csv")
    p5 = filter_ccs48(p_s5_low)
    assert p5["ISRM cell ID"].isin(mv.index).all(), "Missing ISRM cell IDs in marginal_values.csv!"

    # make sure no NaNs in marginal values
    for pol in POLLUTANT_ORDER:
        assert not mv.loc[p5["ISRM cell ID"].to_numpy(), f"MD_{pol}_low"].isna().any(), f"NaN in MD_{pol}_low"
        assert not mv.loc[p5["ISRM cell ID"].to_numpy(), f"MM_{pol}_low"].isna().any(), f"NaN in MM_{pol}_low"

    # national table
    nat_rows = []
    for b_mode, r_map in BRACKETS.items():
        nat_rows.extend(compute_subset_rows(p5, mv, r_map, b_mode))
    df_nat = pd.DataFrame(nat_rows).sort_values(
        ["bracket_mode", "delta_dmg_M"], ascending=[True, False]
    ).reset_index(drop=True)

    # check linearity and share sums
    lin_err_nat = np.max(np.abs(df_nat["d_dmg_d_ef_M_per_mgkwh"] * df_nat["delta_ef_mg_kwh"] - df_nat["delta_dmg_M"]))
    assert lin_err_nat < 1e-12, f"Linearity error {lin_err_nat} >= 1e-12"
    for b_mode in BRACKETS:
        s_pct = df_nat.loc[df_nat["bracket_mode"] == b_mode, "importance_share_pct"].sum()
        assert abs(s_pct - 100.0) < 1e-9, f"{b_mode} shares sum to {s_pct}"

    # cross-check against compute_paper_sensitivity outputs
    k_existing = pd.read_csv(OUT_DIR / "koornneef_high_minus_low_2050.csv")
    k_sum_existing = k_existing["damage_spread_high_minus_low_B"].sum()
    k_sum_new = df_nat.loc[df_nat["bracket_mode"] == "koornneef_only", "delta_dmg_B"].sum()
    assert abs(k_sum_new - k_sum_existing) < 1e-9, (
        f"Koornneef reconciliation mismatch: {k_sum_new} vs {k_sum_existing}"
    )

    nat_existing = pd.read_csv(OUT_DIR / "national_sensitivity_2050.csv")
    k_high_bio_existing = nat_existing.loc[nat_existing["case_id"] == "koornneef_high_bio", "nh3_added_B"].iloc[0]
    nh3_full_new = df_nat.loc[
        (df_nat["bracket_mode"] == "full_post_cmp400") & (df_nat["pollutant"] == "NH3"), "delta_dmg_B"
    ].sum()
    assert abs(nh3_full_new - k_high_bio_existing) < 1e-9, (
        f"NH3 reconciliation mismatch: {nh3_full_new} vs {k_high_bio_existing}"
    )

    k_low_all4 = nat_existing.loc[nat_existing["case_id"] == "koornneef_low_all4_bio0", "total_damages_B"].iloc[0]
    k_high_all4 = nat_existing.loc[nat_existing["case_id"] == "koornneef_high_all4_bio", "total_damages_B"].iloc[0]
    k_bio0_new = df_nat.loc[df_nat["bracket_mode"] == "koornneef_bio0", "delta_dmg_B"].sum()
    assert abs(k_bio0_new - (k_high_all4 - k_low_all4)) < 1e-9, (
        f"Koornneef bio0 reconciliation mismatch: {k_bio0_new} vs {k_high_all4 - k_low_all4}"
    )

    df_nat.to_csv(OUT_DIR / "range_weighted_sensitivity_national_2050.csv", index=False)

    # state-level table
    st_rows = []
    for b_mode_st, r_map_st in [("full_post_cmp400", FULL_POST_CMP400_RANGES), ("koornneef_bio0", KOORNNEEF_BIO0_RANGES)]:
        for st, grp in p5.groupby("State_clean"):
            rows_st = compute_subset_rows(grp, mv, r_map_st, b_mode_st, state_label=st)
            st_rows.extend(rows_st)
            tot_st_dmg = sum(r["delta_dmg_M"] for r in rows_st)
            if tot_st_dmg > 0:
                s_st = sum(r["importance_share_pct"] for r in rows_st)
                assert abs(s_st - 100.0) < 1e-9, f"State {st} ({b_mode_st}) shares sum to {s_st}"

    df_st = pd.DataFrame(st_rows)
    # put state col first
    cols = ["state"] + [c for c in df_st.columns if c != "state"]
    df_st = df_st[cols].sort_values(["bracket_mode", "state", "delta_dmg_M"], ascending=[True, True, False]).reset_index(drop=True)
    lin_err_st = np.max(np.abs(df_st["d_dmg_d_ef_M_per_mgkwh"] * df_st["delta_ef_mg_kwh"] - df_st["delta_dmg_M"]))
    assert lin_err_st < 1e-12, f"State linearity error {lin_err_st} >= 1e-12"
    df_st.to_csv(OUT_DIR / "range_weighted_sensitivity_by_state_2050.csv", index=False)

    # write summary md
    df_full = df_nat[df_nat["bracket_mode"] == "full_post_cmp400"].copy()
    df_koor = df_nat[df_nat["bracket_mode"] == "koornneef_only"].copy()
    full_tot_b = df_full["delta_dmg_B"].sum()
    koor_tot_b = df_koor["delta_dmg_B"].sum()

    lines = [
        "# Range-Weighted Sensitivity Summary (2050 S5, 48 Contiguous States)",
        "",
        "Generated by `final_paper_yiying/scripts/compute_range_weighted_sensitivity.py`.",
        "",
        "Exact linear-model propagation identity:",
        "$$\\Delta\\text{dmg}_{p,t} = \\frac{\\partial\\,\\text{dmg}}{\\partial\\,EF_{p,t}} \\times \\Delta EF_{p,t}, \\qquad I_{p,t} = \\frac{|\\Delta\\text{dmg}_{p,t}|}{\\sum_{p',t'} |\\Delta\\text{dmg}_{p',t'}|}$$",
        "",
        "Reconciliation checks passed:",
        f"- `koornneef_only` total spread = `${k_sum_new:.6f}B/yr` (matches `koornneef_high_minus_low_2050.csv` = `${k_sum_existing:.6f}B/yr`)",
        f"- `full_post_cmp400` NH3 total = `${nh3_full_new:.6f}B/yr` (matches `koornneef_high_bio` `nh3_added_B` = `${k_high_bio_existing:.6f}B/yr`)",
        f"- Max linearity error = `{lin_err_nat:.2e}` (national), `{lin_err_st:.2e}` (state)",
        "",
        f"## 1. National Ranking — `full_post_cmp400` Bracket (Total Spread = `${full_tot_b:.2f}B/yr`)",
        "",
        "| Rank | Pair (Tech + Pollutant) | Gen (TWh) | Siting Potency ($/t) | dDmg/dEF ($M/(mg/kWh)) | Delta EF (mg/kWh) | Delta Dmg ($B/yr) | Delta Deaths/yr | Share I_{p,t} (%) |",
        "|---:|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for rank, (_, r) in enumerate(df_full[df_full["delta_dmg_M"] > 0].iterrows(), start=1):
        lines.append(
            f"| {rank} | {r['pair_label']} | {r['gen_2050_TWh']:.1f} | ${r['siting_potency_usd_per_t']:,.0f} | "
            f"{r['d_dmg_d_ef_M_per_mgkwh']:.3f} | {r['delta_ef_mg_kwh']:.0f} | ${r['delta_dmg_B']:.3f}B | "
            f"{r['delta_deaths_yr']:.1f} | {r['importance_share_pct']:.2f}% |"
        )

    lines += [
        "",
        "### Pollutant-Grouped Totals (`full_post_cmp400` vs. `koornneef_only`)",
        "",
        "| Pollutant | `full_post_cmp400` ($B/yr) | `full_post_cmp400` Share (%) | `koornneef_only` ($B/yr) | `koornneef_only` Share (%) |",
        "|---|---:|---:|---:|---:|",
    ]
    for pol in ["NH3", "NOx", "PM2.5", "SO2"]:
        f_sub = df_full[df_full["pollutant"] == pol]
        k_sub = df_koor[df_koor["pollutant"] == pol]
        lines.append(
            f"| {pol} | ${f_sub['delta_dmg_B'].sum():.3f}B | {f_sub['importance_share_pct'].sum():.2f}% | "
            f"${k_sub['delta_dmg_B'].sum():.3f}B | {k_sub['importance_share_pct'].sum():.2f}% |"
        )
    lines.append(
        f"| **Total** | **${full_tot_b:.3f}B** | **100.00%** | **${koor_tot_b:.3f}B** | **100.00%** |"
    )

    lines += [
        "",
        f"## 2. National Ranking — `koornneef_only` Bracket (Total Spread = `${koor_tot_b:.2f}B/yr`)",
        "",
        "| Rank | Pair (Tech + Pollutant) | dDmg/dEF ($M/(mg/kWh)) | Delta EF (mg/kWh) | Delta Dmg ($B/yr) | Share I_{p,t} (%) |",
        "|---:|---|---:|---:|---:|---:|",
    ]
    for rank, (_, r) in enumerate(df_koor[df_koor["delta_dmg_M"] > 0].iterrows(), start=1):
        lines.append(
            f"| {rank} | {r['pair_label']} | {r['d_dmg_d_ef_M_per_mgkwh']:.3f} | {r['delta_ef_mg_kwh']:.0f} | "
            f"${r['delta_dmg_B']:.3f}B | {r['importance_share_pct']:.2f}% |"
        )

    lines += [
        "",
        "## 3. State-Level Breakdown for Key Hotspot & Benchmark States (`full_post_cmp400`)",
        "",
        "| State | Total Delta Dmg ($M/yr) | NH3 Delta Dmg ($M/yr) | NH3 Share I_NH3 (%) | Biomass conv NH3 dDmg/dEF ($M/(mg/kWh)) | Gas NGCC NH3 dDmg/dEF ($M/(mg/kWh)) | Deployment-Weighted NH3 Potency ($/t) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    st_ref = pd.read_csv(OUT_DIR / "state_sensitivity_factors_2050.csv").set_index("state")
    for st in ["PA", "NJ", "NY", "TX", "IL", "FL"]:
        sub = df_st[(df_st["bracket_mode"] == "full_post_cmp400") & (df_st["state"] == st)]
        tot_m = sub["delta_dmg_M"].sum()
        nh3_m = sub.loc[sub["pollutant"] == "NH3", "delta_dmg_M"].sum()
        nh3_pct = sub.loc[sub["pollutant"] == "NH3", "importance_share_pct"].sum()
        bio_deriv = sub.loc[sub["pair_label"] == "Biomass conv NH3", "d_dmg_d_ef_M_per_mgkwh"].iloc[0]
        gas_deriv = sub.loc[sub["pair_label"] == "Gas NGCC NH3", "d_dmg_d_ef_M_per_mgkwh"].iloc[0]
        pot_usd_t = st_ref.loc[st, "state_sensitivity_usd_per_tonne_nh3"] if st in st_ref.index else 0.0
        lines.append(
            f"| {st} | ${tot_m:,.1f}M | ${nh3_m:,.1f}M | {nh3_pct:.1f}% | "
            f"{bio_deriv:.3f} | {gas_deriv:.3f} | ${pot_usd_t:,.0f} |"
        )

    (OUT_DIR / "range_weighted_sensitivity_summary.md").write_text("\n".join(lines) + "\n")
    print("Done! Wrote range-weighted sensitivity outputs to", OUT_DIR)


if __name__ == "__main__":
    main()
