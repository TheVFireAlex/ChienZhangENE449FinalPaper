# 2050 sensitivity numbers + NH3 hotspot/top-5 tables (48 states)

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
MG_KWH_TO_TG_PER_EJ = 1.0 / 3600.0
TG_TO_TONNES = 1e6
EJ_TO_TWH = 277.77777777777777

TECH_ORDER = [
    ("Coal", "PC"),
    ("Coal", "IGCC"),
    ("Gas", "NGCC"),
    ("Biomass", "conv"),
    ("Biomass", "IGCC"),
]

# mg/kWh from scenario_emission_factors_machine.csv
NH3_CASES = [
    ("cmp400_nh3_zero", "CMP-400 (NH3 = 0)", "none", {}),
    ("cesar1_mean_bio0", "CESAR1 Mean (0.10 mg/kWh, Bio=0)", "bio0", {("Coal", "PC"): 0.10, ("Gas", "NGCC"): 0.10}),
    ("cesar1_mean_bio", "CESAR1 Mean (0.10 mg/kWh, Bio=Coal proxy)", "with_bio", {("Coal", "PC"): 0.10, ("Gas", "NGCC"): 0.10, ("Biomass", "conv"): 0.10}),
    ("cesar1_high_bio0", "CESAR1 High (3.27 mg/kWh, Bio=0)", "bio0", {("Coal", "PC"): 3.27, ("Gas", "NGCC"): 3.27}),
    ("cesar1_high_bio", "CESAR1 High (3.27 mg/kWh, Bio=Coal proxy)", "with_bio", {("Coal", "PC"): 3.27, ("Gas", "NGCC"): 3.27, ("Biomass", "conv"): 3.27}),
    ("koornneef_low_bio0", "Koornneef Low (Bio=0)", "bio0", {("Coal", "PC"): 187.0, ("Gas", "NGCC"): 2.0}),
    ("koornneef_low_bio", "Koornneef Low (Bio=Coal proxy)", "with_bio", {("Coal", "PC"): 187.0, ("Gas", "NGCC"): 2.0, ("Biomass", "conv"): 187.0}),
    ("mcneil_med_bio0", "McNeil MEA Median (Bio=0)", "bio0", {("Coal", "PC"): 209.0, ("Gas", "NGCC"): 60.0}),
    ("mcneil_med_bio", "McNeil MEA Median (Bio=Coal proxy)", "with_bio", {("Coal", "PC"): 209.0, ("Gas", "NGCC"): 60.0, ("Biomass", "conv"): 209.0}),
    ("koornneef_high_bio0", "Koornneef High (Bio=0)", "bio0", {("Coal", "PC"): 230.0, ("Gas", "NGCC"): 119.0}),
    ("koornneef_high_bio", "Koornneef High (Bio=Coal proxy)", "with_bio", {("Coal", "PC"): 230.0, ("Gas", "NGCC"): 119.0, ("Biomass", "conv"): 230.0}),
]

# Koornneef table 3 spreads (mg/kWh); biomass uses coal PC / solid IGCC proxy
KOORNNEEF_RANGES_MG_KWH = {
    ("Coal", "PC"): {"SO2": (1.0, 13.0), "NOx": (205.0, 770.0), "PM2.5": (9.0, 74.0), "NH3": (187.0, 230.0)},
    ("Coal", "IGCC"): {"SO2": (10.0, 51.0), "NOx": (100.0, 550.0), "PM2.5": (34.0, 35.0), "NH3": (0.0, 0.0)},
    ("Gas", "NGCC"): {"SO2": (0.0, 0.0), "NOx": (110.0, 275.0), "PM2.5": (0.0, 0.0), "NH3": (2.0, 119.0)},
    ("Biomass", "conv"): {"SO2": (1.0, 13.0), "NOx": (205.0, 770.0), "PM2.5": (9.0, 74.0), "NH3": (187.0, 230.0)},
    ("Biomass", "IGCC"): {"SO2": (10.0, 51.0), "NOx": (100.0, 550.0), "PM2.5": (34.0, 35.0), "NH3": (0.0, 0.0)},
}


def load_agg_totals(scenario: str, stack: str = "low") -> tuple[float, float]:
    df = pd.read_csv(DATA_DIR / f"aggregated_damages_by_state_and_tech_{scenario}_{stack}_gas_stack.csv")
    df["State"] = df["State"].astype(str).str.strip()
    df48 = df[~df["State"].isin(NON_CONTIGUOUS_48)]
    old_b = df48["Total Damages (2050) (old EFs) ($2011)"].sum() / 1e9
    new_b = df48["Total Damages (2050) (new EFs) ($2011)"].sum() / 1e9
    return old_b, new_b


def main() -> None:
    print("Loading marginal_values.csv and NZ plant data...")
    mv = pd.read_csv(MARGINAL_CSV).set_index("cell_ID")
    nz_plant_low = pd.read_csv(DATA_DIR / "emissions_and_damages_by_plant_NZ_low_gas_stack.csv")
    nz_plant_high = pd.read_csv(DATA_DIR / "emissions_and_damages_by_plant_NZ_high_gas_stack.csv")

    # 48 contiguous states + 5 CCS techs only
    for df in (nz_plant_low, nz_plant_high):
        df["State_clean"] = df["Plant state abbreviation"].astype(str).str.strip()
        df["Fuel_clean"] = df["Fuel Category"].astype(str).str.strip()
        df["Tech_clean"] = df["Tech Type"].astype(str).str.strip()

    def filter_ccs48(df: pd.DataFrame) -> pd.DataFrame:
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

    # sanity check plant totals vs state agg
    p48_all = nz_plant_low[~nz_plant_low["State_clean"].isin(NON_CONTIGUOUS_48) & (nz_plant_low["Plant Latitude"] >= 24) & (nz_plant_low["Plant Latitude"] <= 50) & (nz_plant_low["Plant Longitude"] >= -126) & (nz_plant_low["Plant Longitude"] <= -66)].copy()
    ccs_old_all_b = p48_all["Total Damages (CCS, old EFs) 2050 ($2011)"].fillna(0).sum() / 1e9
    ccs_new_all_b = p48_all["Total Damages (CCS, new EFs) 2050 ($2011)"].fillna(0).sum() / 1e9
    nonccs_all_b = p48_all["Total Damages (non CCS) 2050 ($2011)"].fillna(0).sum() / 1e9

    reference_old_b, reference_new_b = load_agg_totals("Reference", "low")
    nz_old_b, nz_new_b = load_agg_totals("NZ", "low")
    nz_high_old_b, nz_high_new_b = load_agg_totals("NZ", "high")
    nzlowccs_old_b, nzlowccs_new_b = load_agg_totals("NZLowCCS", "low")

    cmp400_gain_b = nz_old_b - nz_new_b  # $15.06B

    p5 = filter_ccs48(nz_plant_low)
    p5_high = filter_ccs48(nz_plant_high)
    assert p5["ISRM cell ID"].isin(mv.index).all(), "Missing ISRM cell IDs!"

    gen2050 = p5["Generation (CCS) 2050 (EJ)"].fillna(0.0).to_numpy()
    cell_ids = p5["ISRM cell ID"].to_numpy()

    md_nh3_low = mv.loc[cell_ids, "MD_NH3_low"].to_numpy()
    mm_nh3_low = mv.loc[cell_ids, "MM_NH3_low"].to_numpy()
    md_so2_low = mv.loc[cell_ids, "MD_SO2_low"].to_numpy()
    md_nox_low = mv.loc[cell_ids, "MD_NOx_low"].to_numpy()
    md_pm_low = mv.loc[cell_ids, "MD_PM2.5_low"].to_numpy()

    # only gas plants use high stack
    is_gas = (p5["Fuel_clean"] == "Gas").to_numpy()
    md_nh3_gas_high = np.where(is_gas, mv.loc[cell_ids, "MD_NH3_high"].to_numpy(), md_nh3_low)
    mm_nh3_gas_high = np.where(is_gas, mv.loc[cell_ids, "MM_NH3_high"].to_numpy(), mm_nh3_low)

    # national sensitivity table
    nat_rows = [
        {
            "case_id": "reference",
            "label": "Reference (2050)",
            "bio_mode": "n/a",
            "stack_mode": "low_gas_stack",
            "nh3_added_B": 0.0,
            "nh3_deaths_yr": 0.0,
            "total_damages_B": reference_new_b,
            "offset_pct_of_cmp400_gain": np.nan,
            "ratio_to_reference": 1.0,
        },
        {
            "case_id": "nz_old_efs",
            "label": "NZ (Old GCAM v8.2 EFs)",
            "bio_mode": "n/a",
            "stack_mode": "low_gas_stack",
            "nh3_added_B": 0.0,
            "nh3_deaths_yr": 0.0,
            "total_damages_B": nz_old_b,
            "offset_pct_of_cmp400_gain": np.nan,
            "ratio_to_reference": nz_old_b / reference_new_b,
        },
        {
            "case_id": "nzlowccs_cmp400",
            "label": "NZLowCCS High CDR Cost (CMP-400, NH3=0)",
            "bio_mode": "n/a",
            "stack_mode": "low_gas_stack",
            "nh3_added_B": 0.0,
            "nh3_deaths_yr": 0.0,
            "total_damages_B": nzlowccs_new_b,
            "offset_pct_of_cmp400_gain": np.nan,
            "ratio_to_reference": nzlowccs_new_b / reference_new_b,
        },
    ]

    for case_id, label, bio_mode, ef_map in NH3_CASES:
        ef_vec = np.array([ef_map.get((f, t), 0.0) for f, t in zip(p5["Fuel_clean"], p5["Tech_clean"])])
        e_tg = gen2050 * (ef_vec * MG_KWH_TO_TG_PER_EJ)
        dmg_b = float(np.sum(e_tg * TG_TO_TONNES * md_nh3_low) / 1e9)
        deaths = float(np.sum(e_tg * TG_TO_TONNES * mm_nh3_low))
        tot_b = nz_new_b + dmg_b
        offset_pct = 100.0 * dmg_b / cmp400_gain_b if cmp400_gain_b > 0 else np.nan
        nat_rows.append(
            {
                "case_id": case_id,
                "label": label,
                "bio_mode": bio_mode,
                "stack_mode": "low_gas_stack",
                "nh3_added_B": dmg_b,
                "nh3_deaths_yr": deaths,
                "total_damages_B": tot_b,
                "offset_pct_of_cmp400_gain": offset_pct,
                "ratio_to_reference": tot_b / reference_new_b,
            }
        )

    # high gas stack case for mcneil median
    ef_med = np.array([
        {("Coal", "PC"): 209.0, ("Gas", "NGCC"): 60.0, ("Biomass", "conv"): 209.0}.get((f, t), 0.0)
        for f, t in zip(p5["Fuel_clean"], p5["Tech_clean"])
    ])
    e_med_tg = gen2050 * (ef_med * MG_KWH_TO_TG_PER_EJ)
    dmg_med_highstack_b = float(np.sum(e_med_tg * TG_TO_TONNES * md_nh3_gas_high) / 1e9)
    deaths_med_highstack = float(np.sum(e_med_tg * TG_TO_TONNES * mm_nh3_gas_high))
    nat_rows.append(
        {
            "case_id": "mcneil_med_bio_high_gas_stack",
            "label": "McNeil MEA Median (Bio=Coal proxy, High Gas Stack)",
            "bio_mode": "with_bio",
            "stack_mode": "high_gas_stack",
            "nh3_added_B": dmg_med_highstack_b,
            "nh3_deaths_yr": deaths_med_highstack,
            "total_damages_B": nz_high_new_b + dmg_med_highstack_b,
            "offset_pct_of_cmp400_gain": 100.0 * dmg_med_highstack_b / (nz_high_old_b - nz_high_new_b),
            "ratio_to_reference": (nz_high_new_b + dmg_med_highstack_b) / reference_new_b,
        }
    )

    # all 4 pollutants using Koornneef bounds (bio NH3=0 in low, coal proxy in high)
    for case_id, label, bio_mode, idx_bound, bio_nh3_zero in [
        ("koornneef_low_all4_bio0", "Koornneef Low (All 4 Pollutants, Bio NH3=0)", "bio0", 0, True),
        ("koornneef_high_all4_bio", "Koornneef High (All 4 Pollutants, Bio=Coal proxy)", "with_bio", 1, False),
    ]:
        ccs_4pol_b = 0.0
        nh3_4pol_b = 0.0
        nh3_4pol_deaths = 0.0
        for f, t in TECH_ORDER:
            m = ((p5["Fuel_clean"] == f) & (p5["Tech_clean"] == t)).to_numpy()
            g_m = gen2050[m]
            ranges = KOORNNEEF_RANGES_MG_KWH[(f, t)]
            for pol, md_arr in [
                ("SO2", md_so2_low[m]),
                ("NOx", md_nox_low[m]),
                ("PM2.5", md_pm_low[m]),
                ("NH3", md_nh3_low[m]),
            ]:
                ef_val = 0.0 if (bio_nh3_zero and f == "Biomass" and t == "conv" and pol == "NH3") else ranges[pol][idx_bound]
                e_tg = g_m * (ef_val * MG_KWH_TO_TG_PER_EJ)
                pol_dmg_b = float(np.sum(e_tg * TG_TO_TONNES * md_arr) / 1e9)
                ccs_4pol_b += pol_dmg_b
                if pol == "NH3":
                    nh3_4pol_b += pol_dmg_b
                    nh3_4pol_deaths += float(np.sum(e_tg * TG_TO_TONNES * mm_nh3_low[m]))
        tot_4pol_b = nonccs_all_b + ccs_4pol_b
        nat_rows.append(
            {
                "case_id": case_id,
                "label": label,
                "bio_mode": bio_mode,
                "stack_mode": "low_gas_stack",
                "nh3_added_B": nh3_4pol_b,
                "nh3_deaths_yr": nh3_4pol_deaths,
                "total_damages_B": tot_4pol_b,
                "offset_pct_of_cmp400_gain": 100.0 * (tot_4pol_b - nz_new_b) / cmp400_gain_b if cmp400_gain_b > 0 else np.nan,
                "ratio_to_reference": tot_4pol_b / reference_new_b,
            }
        )

    df_nat = pd.DataFrame(nat_rows)
    df_nat.to_csv(OUT_DIR / "national_sensitivity_2050.csv", index=False)

    # koornneef high minus low by tech & pollutant
    k_rows = []
    for f, t in TECH_ORDER:
        m = ((p5["Fuel_clean"] == f) & (p5["Tech_clean"] == t)).to_numpy()
        g_m = gen2050[m]
        ranges = KOORNNEEF_RANGES_MG_KWH[(f, t)]
        for pol, md_arr in [
            ("SO2", md_so2_low[m]),
            ("NOx", md_nox_low[m]),
            ("PM2.5", md_pm_low[m]),
            ("NH3", md_nh3_low[m]),
        ]:
            lo_ef, hi_ef = ranges[pol]
            d_ef = hi_ef - lo_ef
            de_tg = g_m * (d_ef * MG_KWH_TO_TG_PER_EJ)
            dmg_spread_b = float(np.sum(de_tg * TG_TO_TONNES * md_arr) / 1e9)
            k_rows.append(
                {
                    "fuel": f,
                    "tech": t,
                    "tech_label": f"{f} {t}",
                    "pollutant": pol,
                    "ef_low_mg_kwh": lo_ef,
                    "ef_high_mg_kwh": hi_ef,
                    "ef_spread_mg_kwh": d_ef,
                    "gen_2050_EJ": float(np.sum(g_m)),
                    "gen_2050_TWh": float(np.sum(g_m) * EJ_TO_TWH),
                    "delta_emissions_kt": float(np.sum(de_tg) * 1000.0),
                    "damage_spread_high_minus_low_B": dmg_spread_b,
                }
            )
    df_koornneef = pd.DataFrame(k_rows)
    df_koornneef.to_csv(OUT_DIR / "koornneef_high_minus_low_2050.csv", index=False)

    # state sensitivity & NH3 + BECCS at McNeil median
    p5["d_nh3_med_tg"] = gen2050 * (ef_med * MG_KWH_TO_TG_PER_EJ)
    p5["d_nh3_med_dmg_2011"] = p5["d_nh3_med_tg"] * TG_TO_TONNES * md_nh3_low
    p5["d_nh3_med_deaths"] = p5["d_nh3_med_tg"] * TG_TO_TONNES * mm_nh3_low

    # split bio vs fossil NH3
    is_bio = (p5["Fuel_clean"] == "Biomass").to_numpy()
    p5["d_nh3_med_bio_dmg_2011"] = np.where(is_bio, p5["d_nh3_med_dmg_2011"], 0.0)
    p5["d_nh3_med_fossil_dmg_2011"] = np.where(~is_bio, p5["d_nh3_med_dmg_2011"], 0.0)
    p5["d_nh3_med_bio_deaths"] = np.where(is_bio, p5["d_nh3_med_deaths"], 0.0)
    p5["d_nh3_med_fossil_deaths"] = np.where(~is_bio, p5["d_nh3_med_deaths"], 0.0)

    # state-level Koornneef spread across all 4 pollutants
    k_spread_plant_2011 = np.zeros(len(p5))
    k_nh3_spread_plant_2011 = np.zeros(len(p5))
    for f, t in TECH_ORDER:
        m = ((p5["Fuel_clean"] == f) & (p5["Tech_clean"] == t)).to_numpy()
        ranges = KOORNNEEF_RANGES_MG_KWH[(f, t)]
        for pol, md_arr in [("SO2", md_so2_low), ("NOx", md_nox_low), ("PM2.5", md_pm_low), ("NH3", md_nh3_low)]:
            d_ef = ranges[pol][1] - ranges[pol][0]
            spread = gen2050[m] * (d_ef * MG_KWH_TO_TG_PER_EJ) * TG_TO_TONNES * md_arr[m]
            k_spread_plant_2011[m] += spread
            if pol == "NH3":
                k_nh3_spread_plant_2011[m] += spread

    p5["k_allpol_spread_2011"] = k_spread_plant_2011
    p5["k_nh3_spread_2011"] = k_nh3_spread_plant_2011

    # state potency factors at 2050 NZ gen
    st_rows = []
    for st, grp in p5.groupby("State_clean"):
        nh3_tonnes = grp["d_nh3_med_tg"].sum() * TG_TO_TONNES
        dmg_m = grp["d_nh3_med_dmg_2011"].sum() / 1e6
        deaths = grp["d_nh3_med_deaths"].sum()
        potency_deaths_per_kt = (deaths / (nh3_tonnes / 1000.0)) if nh3_tonnes > 0 else 0.0
        potency_usd_per_tonne = (grp["d_nh3_med_dmg_2011"].sum() / nh3_tonnes) if nh3_tonnes > 0 else 0.0

    # amine CCS gen only
        amine_gen_ej = grp.loc[
            (grp["Fuel_clean"].isin(["Coal", "Biomass"]) & grp["Tech_clean"].isin(["PC", "conv"]))
            | ((grp["Fuel_clean"] == "Gas") & (grp["Tech_clean"] == "NGCC")),
            "Generation (CCS) 2050 (EJ)",
        ].fillna(0.0).sum()
        st_rows.append(
            {
                "state": st,
                "ccs_gen_2050_EJ": grp["Generation (CCS) 2050 (EJ)"].fillna(0.0).sum(),
                "amine_ccs_gen_2050_EJ": amine_gen_ej,
                "nh3_mcneil_med_kt": nh3_tonnes / 1000.0,
                "nh3_mcneil_med_dmg_M": dmg_m,
                "nh3_mcneil_med_deaths": deaths,
                "nh3_fossil_deaths": grp["d_nh3_med_fossil_deaths"].sum(),
                "nh3_bio_deaths": grp["d_nh3_med_bio_deaths"].sum(),
                "nh3_fossil_dmg_M": grp["d_nh3_med_fossil_dmg_2011"].sum() / 1e6,
                "nh3_bio_dmg_M": grp["d_nh3_med_bio_dmg_2011"].sum() / 1e6,
                "state_sensitivity_usd_per_tonne_nh3": potency_usd_per_tonne,
                "state_sensitivity_deaths_per_kt_nh3": potency_deaths_per_kt,
                "state_sensitivity_deaths_per_tonne_nh3": potency_deaths_per_kt / 1000.0,
                "koornneef_allpol_spread_M": grp["k_allpol_spread_2011"].sum() / 1e6,
                "koornneef_nh3_spread_M": grp["k_nh3_spread_2011"].sum() / 1e6,
            }
        )
    df_states = pd.DataFrame(st_rows).sort_values("nh3_mcneil_med_dmg_M", ascending=False).reset_index(drop=True)
    df_states.to_csv(OUT_DIR / "state_sensitivity_factors_2050.csv", index=False)

    # plant-level NH3, deduped by ORIS
    plant_grp = p5.groupby("Plant ORIS code", as_index=False).agg(
        plant_name=("Plant name", "first"),
        state=("State_clean", "first"),
        lat=("Plant Latitude", "first"),
        lon=("Plant Longitude", "first"),
        ccs_gen_2050_EJ=("Generation (CCS) 2050 (EJ)", lambda s: s.fillna(0).sum()),
        nh3_mcneil_med_kt=("d_nh3_med_tg", lambda s: s.sum() * 1000.0),
        nh3_mcneil_med_dmg_M=("d_nh3_med_dmg_2011", lambda s: s.sum() / 1e6),
        nh3_mcneil_med_deaths=("d_nh3_med_deaths", "sum"),
        nh3_fossil_dmg_M=("d_nh3_med_fossil_dmg_2011", lambda s: s.sum() / 1e6),
        nh3_bio_dmg_M=("d_nh3_med_bio_dmg_2011", lambda s: s.sum() / 1e6),
    )
    # dominant fuel per plant
    fuel_dmg = (
        p5.groupby(["Plant ORIS code", "Fuel_clean"], as_index=False)["d_nh3_med_dmg_2011"]
        .sum()
        .sort_values(["Plant ORIS code", "d_nh3_med_dmg_2011"], ascending=[True, False])
        .drop_duplicates("Plant ORIS code")
        .rename(columns={"Fuel_clean": "dominant_nh3_fuel"})
    )
    plant_grp = plant_grp.merge(fuel_dmg[["Plant ORIS code", "dominant_nh3_fuel"]], on="Plant ORIS code", how="left")
    plant_grp = plant_grp.sort_values("nh3_mcneil_med_dmg_M", ascending=False).reset_index(drop=True)
    plant_grp.to_csv(OUT_DIR / "plant_nh3_beccs_mcneil_median_2050.csv", index=False)

    # top 5 state gen stacks
    top5_states = df_states.head(5)["state"].tolist()
    df_gen = pd.read_csv(DATA_DIR / "aggregated_elec_gen_by_state_NZ.csv")
    df_gen["State"] = df_gen["State"].astype(str).str.strip()
    df_gen_top5 = df_gen[(df_gen["State"].isin(top5_states)) & (df_gen["Year"] == 2050)].copy()
    df_gen_top5["Generation (TWh)"] = df_gen_top5["Generation (EJ)"] * EJ_TO_TWH
    df_gen_top5.to_csv(OUT_DIR / "top5_states_generation_stacks_2050.csv", index=False)

    # write summary markdown
    top5_plants = plant_grp.head(5)
    top5_st_df = df_states.head(5)
    tot_nh3_med_dmg_m = df_states["nh3_mcneil_med_dmg_M"].sum()
    tot_nh3_med_deaths = df_states["nh3_mcneil_med_deaths"].sum()
    top5_st_share_pct = 100.0 * top5_st_df["nh3_mcneil_med_dmg_M"].sum() / tot_nh3_med_dmg_m

    lines = [
        "# ENE 449 Paper Sensitivity & Spatial Exposure Summary (2050, 48 Contiguous States)",
        "",
        "Generated by `final_paper_yiying/scripts/compute_paper_sensitivity.py`.",
        "",
        "## 1. Baseline & National NH3 Sensitivity (2050)",
        "",
        f"- **Reference (2050)**: `${reference_new_b:.2f}B/yr`",
        f"- **NZ Old GCAM v8.2 EFs (2050)**: `${nz_old_b:.2f}B/yr`",
        f"- **NZ CMP-400 (NH3 = 0, 2050)**: `${nz_new_b:.2f}B/yr` (reduction of `-${cmp400_gain_b:.2f}B/yr`, `-{100*cmp400_gain_b/nz_old_b:.1f}%`)",
        f"- **NZLowCCS High CDR Cost (CMP-400, 2050)**: `${nzlowccs_new_b:.2f}B/yr`",
        "",
        "| Case | NH3 Added ($B/yr) | NH3 Deaths/yr | Total 2050 NZ Damages ($B/yr) | % of CMP-400 Gain Offset | Ratio to Reference |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for _, r in df_nat.iloc[3:].iterrows():
        off_str = f"{r['offset_pct_of_cmp400_gain']:.1f}%" if pd.notna(r["offset_pct_of_cmp400_gain"]) else "—"
        lines.append(
            f"| {r['label']} | +${r['nh3_added_B']:.3f}B | {r['nh3_deaths_yr']:.1f} | ${r['total_damages_B']:.3f}B | {off_str} | {r['ratio_to_reference']:.2f}× |"
        )

    lines += [
        "",
        "## 2. Koornneef High Minus Low Damage Spread by Technology & Pollutant (2050 NZ)",
        "",
        "| Technology | Gen (TWh) | SO2 ($B/yr) | NOx ($B/yr) | PM2.5 ($B/yr) | NH3 ($B/yr) | Total Spread ($B/yr) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    piv = df_koornneef.pivot(index="tech_label", columns="pollutant", values="damage_spread_high_minus_low_B")
    gen_twh_by_tech = df_koornneef.groupby("tech_label")["gen_2050_TWh"].first()
    for tl in ["Coal PC", "Coal IGCC", "Gas NGCC", "Biomass conv", "Biomass IGCC"]:
        so2 = piv.loc[tl, "SO2"]
        nox = piv.loc[tl, "NOx"]
        pm = piv.loc[tl, "PM2.5"]
        nh3 = piv.loc[tl, "NH3"]
        tot = so2 + nox + pm + nh3
        lines.append(
            f"| {tl} | {gen_twh_by_tech[tl]:.1f} | ${so2:.3f}B | ${nox:.3f}B | ${pm:.3f}B | ${nh3:.3f}B | ${tot:.3f}B |"
        )

    lines += [
        "",
        f"## 3. Top 5 Most Exposed States (NH3 + BECCS at McNeil MEA Median, Total = ${tot_nh3_med_dmg_m/1000:.2f}B/yr, {tot_nh3_med_deaths:.1f} deaths/yr)",
        f"Top 5 states share of national NH3 + BECCS damages: **{top5_st_share_pct:.1f}%**",
        "",
        "| Rank | State | NH3+BECCS Damage ($M/yr) | Deaths/yr | Fossil NH3 Deaths | Biomass NH3 Deaths | Sensitivity ($/t NH3) | Sensitivity (deaths/kt NH3) | Koornneef All-Pol Spread ($M/yr) |",
        "|---:|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for i, r in top5_st_df.iterrows():
        lines.append(
            f"| {i+1} | {r['state']} | ${r['nh3_mcneil_med_dmg_M']:.1f}M | {r['nh3_mcneil_med_deaths']:.1f} | {r['nh3_fossil_deaths']:.1f} | {r['nh3_bio_deaths']:.1f} | ${r['state_sensitivity_usd_per_tonne_nh3']:,.0f} | {r['state_sensitivity_deaths_per_kt_nh3']:.2f} | ${r['koornneef_allpol_spread_M']:.1f}M |"
        )

    lines += [
        "",
        "## 4. Top 5 Plants (NH3 + BECCS at McNeil MEA Median)",
        "",
        "| Rank | ORIS | Plant Name | State | Dominant Fuel | NH3+BECCS Damage ($M/yr) | Deaths/yr | Lat | Lon |",
        "|---:|---:|---|---|---|---:|---:|---:|---:|",
    ]
    for i, r in top5_plants.iterrows():
        lines.append(
            f"| {i+1} | {int(r['Plant ORIS code'])} | {r['plant_name']} | {r['state']} | {r['dominant_nh3_fuel']} | ${r['nh3_mcneil_med_dmg_M']:.1f}M | {r['nh3_mcneil_med_deaths']:.1f} | {r['lat']:.3f} | {r['lon']:.3f} |"
        )

    lines += [
        "",
        "## 5. Generation Stacks of Top 5 Most Exposed States (2050 NZ, TWh/yr)",
        "",
    ]
    piv_gen = df_gen_top5.pivot_table(
        index=["State", "CCS"], columns=["Subsector", "Tech Type"], values="Generation (TWh)", aggfunc="sum", fill_value=0.0
    )
    lines.append("```")
    lines.append(piv_gen.round(2).to_string())
    lines.append("```")

    (OUT_DIR / "paper_sensitivity_summary.md").write_text("\n".join(lines) + "\n")
    print("Done! Wrote summary to", OUT_DIR / "paper_sensitivity_summary.md")


if __name__ == "__main__":
    main()
