"""Calculate plant emissions, damages, amine-CCS NH3 bounds, mortality, and figure data.

The legacy wide file (`efs.csv`) provides non-CCS and "CCS, old EFs" baselines,
and by default also provides "CCS, new EFs" (CMP-400 with NH3=0, matching the
published output CSVs). Pass `--ef-source scenario_table` to resolve "CCS, new EFs"
from `scenario_emission_factors_machine.csv` and `cmp400_emission_factors_year_cooling.csv`.

In addition to all 333 original plant columns, this script computes:
1. Ex-post amine-CCS NH3 emissions and damages across Koornneef low/high and
   McNeil MEA median emission factors (both bio0 and biomass coal-proxy bounds).
2. Year-2050 physical mortality (deaths/yr) using ISRM low-stack `MM_*_low`.
3. Ready-to-render presentation tables under `output/figure_data/` so downstream
   plotting scripts (e.g., MATLAB) only need to render figures.
"""

from __future__ import annotations

import argparse
import re
import time
from pathlib import Path

import numpy as np
import pandas as pd

DEFAULT_INPUT_DIR = Path("data/inputs")
DEFAULT_OUTPUT_DIR = Path("data/gcam_outputs")
DEFAULT_SCENARIO_EFS = DEFAULT_INPUT_DIR / "scenario_emission_factors_machine.csv"
DEFAULT_YEAR_COOLING_EFS = DEFAULT_INPUT_DIR / "cmp400_emission_factors_year_cooling.csv"
DEFAULT_LEGACY_EFS = DEFAULT_INPUT_DIR / "efs.csv"

POLLUTANTS = ("SO2", "NOx", "PM2.5", "NH3")
NH3_OPTIONS = ("Koornneef", "McNeil_MEA", "McNeil_CESAR1", "IEAGHG")
COOLING_OPTIONS = ("once through", "seawater", "recirculating", "dry cooling")

# Contiguous + AK/HI 50-state list (matches gcam_utilities.STATES_GROUP without importing cluster paths)
STATES_50 = (
    "AK", "AL", "AR", "AZ", "CA", "CO", "CT", "DE", "FL", "GA",
    "HI", "IA", "ID", "IL", "IN", "KS", "KY", "LA", "MA", "MD",
    "ME", "MI", "MN", "MO", "MS", "MT", "NC", "ND", "NE", "NH",
    "NJ", "NM", "NV", "NY", "OH", "OK", "OR", "PA", "RI", "SC",
    "SD", "TN", "TX", "UT", "VA", "VT", "WA", "WI", "WV", "WY",
)
NON_CONTIGUOUS_48 = {"AK", "HI", "PR", "DC", "USA", ""}
SECTOR_TECH_COMBOS = (
    ("Coal", "PC"),
    ("Coal", "IGCC"),
    ("Gas", "NGCC"),
    ("Biomass", "conv"),
    ("Biomass", "IGCC"),
)

# Ex-post amine-CCS NH3 slip factors in mg/kWh (converted to Tg/EJ via / 3600.0).
# Coal IGCC and Biomass IGCC have 0 amine NH3 slip.
AMINE_CASES = ("amine_low", "amine_med", "amine_high")
AMINE_NH3_MG_KWH: dict[str, dict[tuple[str, str], float]] = {
    "amine_low": {("Coal", "PC"): 187.0, ("Gas", "NGCC"): 2.0, ("Biomass", "conv"): 187.0},
    "amine_med": {("Coal", "PC"): 209.0, ("Gas", "NGCC"): 60.0, ("Biomass", "conv"): 209.0},
    "amine_high": {("Coal", "PC"): 230.0, ("Gas", "NGCC"): 119.0, ("Biomass", "conv"): 230.0},
}
MG_KWH_TO_TG_PER_EJ = 1.0 / 3600.0
TG_TO_TONNES = 1e6


class FactorLookupError(ValueError):
    """A factor exists in neither a usable nor an unambiguous form."""


class MissingFactorError(FactorLookupError):
    """A requested factor is absent or explicitly not reported."""


def parse_ccs(value) -> bool:
    """Parse boolean or string CCS indicator."""
    if pd.isna(value):
        raise FactorLookupError("Blank CCS? value")
    if isinstance(value, str):
        normalized = value.strip().casefold()
        if normalized == "true":
            return True
        if normalized == "false":
            return False
        raise FactorLookupError(f"Invalid CCS? value: {value!r}")
    return bool(value)


def normalize_fuel(value: str) -> str:
    """Normalize fuel labels across legacy and scenario EF tables."""
    fuel = re.sub(r"\s+", " ", str(value).strip()).casefold()
    aliases = {
        "coal": "coal",
        "gas": "gas",
        "natural gas": "gas",
        "biomass": "biomass",
        "solid": "solid",
        "solid fuel": "solid",
        "liquids": "liquids",
        "refined liquids": "liquids",
        "coal_gas": "coal_gas",
        "coal and gas": "coal_gas",
    }
    try:
        return aliases[fuel]
    except KeyError as exc:
        raise FactorLookupError(f"Unsupported fuel label: {value!r}") from exc


def normalize_tech(value: str) -> str:
    """Normalize technology labels across legacy and scenario EF tables."""
    tech = re.sub(r"\s+", " ", str(value).strip()).casefold()
    aliases = {
        "pc": "PC",
        "igcc": "IGCC",
        "ngcc": "NGCC",
        "gc": "GC",
        "cc": "CC",
        "conv": "conv",
        "coal_ngcc": "coal_NGCC",
        "coal and ngcc": "coal_NGCC",
    }
    try:
        return aliases[tech]
    except KeyError as exc:
        raise FactorLookupError(f"Unsupported technology label: {value!r}") from exc


def normalize_cooling(value: str) -> str:
    """Normalize cooling-system labels."""
    cooling = re.sub(r"[_\-]+", " ", str(value).strip()).casefold()
    cooling = re.sub(r"\s+", " ", cooling)
    aliases = {
        "once through": "once through",
        "oncethrough": "once through",
        "sea water": "seawater",
        "seawater": "seawater",
        "recirculating": "recirculating",
        "recirc": "recirculating",
        "dry": "dry cooling",
        "dry cooling": "dry cooling",
    }
    try:
        return aliases[cooling]
    except KeyError as exc:
        raise FactorLookupError(
            f"Unsupported cooling option {value!r}; choose from {COOLING_OPTIONS}"
        ) from exc


def checked_value(row: pd.Series, source: str) -> float:
    """Validate unit/basis and extract non-negative numeric EF."""
    if row.get("unit_abs") != "Tg/EJ" or row.get("basis_abs") not in {
        "output",
        "electricity_output",
    }:
        raise FactorLookupError(f"Wrong standardized unit/basis in {source}")
    value = float(row["value_abs"])
    if not pd.notna(value) or not pd.api.types.is_number(value) or value < 0:
        raise FactorLookupError(f"Invalid value_abs in {source}: {row['value_abs']!r}")
    return value


class LegacyEFs:
    """Original wide efs.csv, used for non-CCS, old-EF, and default new-EF lookups."""

    def __init__(self, path: str | Path = DEFAULT_LEGACY_EFS):
        self.path = Path(path)
        self.df = pd.read_csv(self.path)
        required = {"Fuel", "Type", "CCS?"}
        missing = required.difference(self.df.columns)
        if missing:
            raise FactorLookupError(f"Legacy EF file lacks columns: {sorted(missing)}")
        self.df["_ccs"] = self.df["CCS?"].map(parse_ccs)
        self._cache: dict[tuple[str, str, bool, str], float] = {}

    def get(self, fuel: str, tech: str, ccs: bool, pollutant: str) -> float:
        key = (fuel, tech, bool(ccs), pollutant)
        if key in self._cache:
            return self._cache[key]
        column = f"{pollutant} EF"
        if column not in self.df.columns:
            raise MissingFactorError(f"Legacy EF file lacks {column!r}")
        match = self.df[
            (self.df["Fuel"] == fuel)
            & (self.df["Type"] == tech)
            & (self.df["_ccs"] == bool(ccs))
        ]
        if len(match) == 0:
            raise MissingFactorError(
                f"No legacy EF for {fuel}/{tech}, CCS={ccs}, {pollutant}"
            )
        if len(match) > 1:
            raise FactorLookupError(
                f"Duplicate legacy EFs for {fuel}/{tech}, CCS={ccs}, {pollutant}"
            )
        value = float(match.iloc[0][column])
        if not pd.notna(value) or value < 0:
            raise FactorLookupError(f"Invalid legacy EF for {key}: {value!r}")
        self._cache[key] = value
        return value


class ScenarioEFs:
    """Resolve updated CCS factors from the long-form scenario table."""

    def __init__(
        self,
        path: str | Path = DEFAULT_SCENARIO_EFS,
        year_cooling_path: str | Path = DEFAULT_YEAR_COOLING_EFS,
        nh3_option: str | None = None,
        nh3_variant: str = "reported",
    ):
        if nh3_option is None:
            raise FactorLookupError(
                "No default NH3 case: explicitly select one of " + ", ".join(NH3_OPTIONS)
            )
        if nh3_option not in NH3_OPTIONS:
            raise FactorLookupError(f"Unknown NH3 option: {nh3_option!r}")
        if nh3_variant not in {"reported", "derived"}:
            raise FactorLookupError("nh3_variant must be reported or derived")
        self.path = Path(path)
        self.year_cooling_path = Path(year_cooling_path)
        self.nh3_option = nh3_option
        self.nh3_variant = nh3_variant
        self.df = pd.read_csv(self.path)
        required = {
            "factor_id", "scenario_key", "conversion_readiness", "nh3_option",
            "Fuel", "Type", "CCS?", "pollutant", "value_abs", "unit_abs",
            "basis_abs", "conversion_method",
        }
        missing = required.difference(self.df.columns)
        if missing:
            raise FactorLookupError(f"Scenario EF file lacks columns: {sorted(missing)}")
        self.df["_fuel"] = self.df["Fuel"].map(normalize_fuel)
        self.df["_tech"] = self.df["Type"].map(normalize_tech)
        self.df["_ccs"] = self.df["CCS?"].map(parse_ccs)

        self.conversions = pd.read_csv(self.year_cooling_path)
        conversion_required = {
            "factor_id", "model_year", "cooling_option", "value_abs", "unit_abs",
            "basis_abs", "conversion_status",
        }
        missing = conversion_required.difference(self.conversions.columns)
        if missing:
            raise FactorLookupError(
                f"Year/cooling EF file lacks columns: {sorted(missing)}"
            )
        self.conversions["_cooling"] = self.conversions["cooling_option"].map(
            normalize_cooling
        )
        self.conversions["model_year"] = self.conversions["model_year"].astype(int)
        self._cache: dict[tuple, float] = {}

    @staticmethod
    def _one_match(match: pd.DataFrame, description: str) -> pd.Series:
        if len(match) == 0:
            raise MissingFactorError(f"No usable EF for {description}")
        if len(match) > 1:
            ids = ", ".join(match["factor_id"].astype(str))
            raise FactorLookupError(f"Ambiguous EFs for {description}: {ids}")
        return match.iloc[0]

    def _nh3(self, fuel: str, tech: str) -> float:
        base = self.df[
            (self.df["scenario_key"] == self.nh3_option)
            & (self.df["nh3_option"] == self.nh3_option)
            & (self.df["pollutant"] == "NH3")
            & self.df["_ccs"]
            & (self.df["conversion_readiness"] == "ready")
        ]
        exact = (base["_fuel"] == fuel) & (base["_tech"] == tech)
        # McNeil's reported CESAR1 row explicitly assumes applicability to coal
        # and NGCC. The scenario table encodes that as coal_gas/coal_NGCC.
        combined = (
            (base["_fuel"] == "coal_gas")
            & (base["_tech"] == "coal_NGCC")
            & (
                ((fuel == "coal") & (tech == "PC"))
                | ((fuel == "gas") & (tech == "NGCC"))
            )
        )
        match = base[exact | combined]
        if self.nh3_variant == "reported":
            match = match[match["conversion_method"] != "input_eff"]
        else:
            match = match[match["conversion_method"] == "input_eff"]
        description = (
            f"{self.nh3_option} {self.nh3_variant} NH3, {fuel}/{tech}, CCS=True"
        )
        row = self._one_match(match, description)
        return checked_value(row, f"scenario row {row['factor_id']}")

    def _cmp400(self, fuel: str, tech: str, pollutant: str, year: int, cooling: str) -> float:
        description = f"CMP400 {fuel}/{tech}, CCS=True, {pollutant}"
        match = self.df[
            (self.df["scenario_key"] == "CMP400")
            & (self.df["_fuel"] == fuel)
            & (self.df["_tech"] == tech)
            & self.df["_ccs"]
            & (self.df["pollutant"] == pollutant)
        ]
        row = self._one_match(match, description)
        readiness = row["conversion_readiness"]
        if readiness == "ready":
            return checked_value(row, f"scenario row {row['factor_id']}")
        if readiness == "not_reported":
            raise MissingFactorError(f"CMP400 does not report {description}")
        if readiness != "needs_year_cooling":
            raise FactorLookupError(f"Unknown readiness {readiness!r} for {description}")
        if cooling is None:
            raise FactorLookupError(
                f"{description} needs model year and cooling; supply --cooling-option "
                "or --cooling-column"
            )
        year = int(year)
        cooling = normalize_cooling(cooling)
        converted = self.conversions[
            (self.conversions["factor_id"] == row["factor_id"])
            & (self.conversions["model_year"] == year)
            & (self.conversions["_cooling"] == cooling)
        ]
        conversion_description = f"{row['factor_id']}, year={year}, cooling={cooling}"
        converted_row = self._one_match(converted, conversion_description)
        if converted_row["conversion_status"] != "converted_year_cooling_efficiency":
            raise FactorLookupError(f"Unverified conversion status for {conversion_description}")
        return checked_value(converted_row, f"year/cooling row {converted_row.name}")

    def get_new_ccs(
        self,
        fuel: str,
        tech: str,
        pollutant: str,
        year: int,
        cooling: str | None,
    ) -> float:
        fuel_code = normalize_fuel(fuel)
        tech_code = normalize_tech(tech)
        cooling_code = normalize_cooling(cooling) if cooling is not None else None
        key = (
            fuel_code, tech_code, pollutant, int(year), cooling_code,
            self.nh3_option, self.nh3_variant,
        )
        if key not in self._cache:
            if pollutant == "NH3":
                value = self._nh3(fuel_code, tech_code)
            else:
                value = self._cmp400(
                    fuel_code, tech_code, pollutant, int(year), cooling_code
                )
            self._cache[key] = value
        return self._cache[key]


def parse_args() -> argparse.Namespace:
    """Parse CLI options while preserving one-argument scenario invocation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario_name", choices=("Reference", "NZ", "NZLowCCS"))
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DEFAULT_INPUT_DIR,
        help="Directory containing generators.csv and marginal_values.csv.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Directory for generated CSVs.",
    )
    parser.add_argument(
        "--ef-source",
        choices=("efs_csv", "scenario_table"),
        default="efs_csv",
        help="Source for 'CCS, new EFs': efs.csv (default, CMP-400 with NH3=0) or long-form scenario_table.",
    )
    parser.add_argument(
        "--stack-heights",
        nargs="+",
        choices=("low", "high"),
        default=["low", "high"],
        help="Gas stack height variants to compute (default: low high).",
    )
    parser.add_argument(
        "--export-figure-data",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Export ready-to-render presentation CSVs under output/figure_data/.",
    )
    parser.add_argument("--efs", type=Path, default=DEFAULT_SCENARIO_EFS)
    parser.add_argument("--year-cooling-efs", type=Path, default=DEFAULT_YEAR_COOLING_EFS)
    parser.add_argument("--legacy-efs", type=Path, default=DEFAULT_LEGACY_EFS)
    parser.add_argument("--nh3-option", choices=NH3_OPTIONS, default=None)
    parser.add_argument(
        "--nh3-variant",
        choices=("reported", "derived"),
        default="reported",
        help="Used with --ef-source scenario_table.",
    )
    parser.add_argument(
        "--nh3-missing",
        choices=("error", "legacy"),
        default="error",
        help="Used with --ef-source scenario_table.",
    )
    cooling = parser.add_mutually_exclusive_group(required=False)
    cooling.add_argument(
        "--cooling-option",
        help="Cooling applied to every plant when --ef-source scenario_table is used.",
    )
    cooling.add_argument(
        "--cooling-column",
        help="generators.csv column containing each plant's cooling option.",
    )
    return parser.parse_args()


def legacy_333_columns(years: list[int]) -> list[str]:
    """Return the exact 333 calculated column names in their legacy order."""
    columns: list[str] = []
    for year in years:
        columns.extend([
            f"Generation (non CCS) {year} (EJ)",
            f"Generation (CCS) {year} (EJ)",
        ])
        for pollutant in POLLUTANTS:
            columns.extend([
                f"{pollutant} (non CCS) {year} (Tg)",
                f"{pollutant} (CCS, old EFs) {year} (Tg)",
                f"{pollutant} (CCS, new EFs) {year} (Tg)",
            ])
        for pollutant in POLLUTANTS:
            columns.extend([
                f"{pollutant} Damages (non CCS) {year} ($2011)",
                f"{pollutant} Damages (CCS, old EFs) {year} ($2011)",
                f"{pollutant} Damages (CCS, new EFs) {year} ($2011)",
            ])
        columns.extend([
            f"Total Damages (non CCS) {year} ($2011)",
            f"Total Damages (CCS, old EFs) {year} ($2011)",
            f"Total Damages (CCS, new EFs) {year} ($2011)",
        ])
    return columns


def build_generation_lookup(
    aggregated_gen_df: pd.DataFrame,
) -> dict[tuple[str, str, str, int, bool], float]:
    """Build (state, subsector_lower, tech_type, year, ccs) -> generation (EJ)."""
    generation_by_key: dict[tuple[str, str, str, int, bool], float] = {}
    required = ["State", "Subsector", "Tech Type", "Year", "CCS", "Generation (EJ)"]
    for state, subsector, tech_type, year, ccs, generation in aggregated_gen_df[
        required
    ].itertuples(index=False, name=None):
        key = (state, str(subsector).casefold(), tech_type, int(year), parse_ccs(ccs))
        if key in generation_by_key:
            raise ValueError(f"Duplicate generation match for key {key}")
        generation_by_key[key] = float(generation)
    return generation_by_key


def build_isrm_lookup(
    generators: pd.DataFrame,
    damage_factors_df: pd.DataFrame,
) -> tuple[np.ndarray, np.ndarray]:
    """Map each generator to its 0-based position in `damage_factors_df` via `cell_ID`.

    Returns (valid_damage_mask, factor_positions) where invalid rows (AK/HI or NaN
    `ISRM cell ID`) have `valid_damage_mask == False` and `factor_positions == 0`.
    """
    states = generators["Plant state abbreviation"].fillna("").astype(str).to_numpy()
    raw_cell_ids = pd.to_numeric(generators["ISRM cell ID"], errors="coerce").to_numpy()
    valid_damage = (~np.isin(states, ["AK", "HI"])) & np.isfinite(raw_cell_ids)

    pos_map = damage_factors_df.index.get_indexer(
        raw_cell_ids[valid_damage].astype(np.int64)
    )
    if np.any(pos_map < 0):
        bad = np.unique(raw_cell_ids[valid_damage][pos_map < 0].astype(np.int64))
        raise KeyError(
            f"ISRM cell ID(s) not found in marginal_values.csv cell_ID index: {bad[:10]}"
        )
    factor_positions = np.zeros(len(generators), dtype=np.int64)
    factor_positions[valid_damage] = pos_map
    return valid_damage, factor_positions


def export_state_tech_figure_data(
    plant_df: pd.DataFrame,
    years: list[int],
    out_path: Path,
) -> None:
    """Export 50-state x 5-tech damages table including amine NH3 bounds."""
    rows: list[dict[str, float | str]] = []
    grouped = {
        key: grp
        for key, grp in plant_df.groupby(
            ["Plant state abbreviation", "Fuel Category", "Tech Type"], dropna=False
        )
    }
    for state in STATES_50:
        for subsector, tech_type in SECTOR_TECH_COMBOS:
            grp = grouped.get((state, subsector, tech_type))
            record: dict[str, float | str] = {
                "State": state,
                "Subsector": subsector,
                "Tech Type": tech_type,
            }
            for year in years:
                for pollutant in POLLUTANTS:
                    if grp is None:
                        old_val = 0.0
                        new_val = 0.0
                    else:
                        non_ccs = grp[f"{pollutant} Damages (non CCS) {year} ($2011)"].sum(min_count=0)
                        ccs_old = grp[f"{pollutant} Damages (CCS, old EFs) {year} ($2011)"].sum(min_count=0)
                        ccs_new = grp[f"{pollutant} Damages (CCS, new EFs) {year} ($2011)"].sum(min_count=0)
                        old_val = float(ccs_old + non_ccs)
                        new_val = float(ccs_new + non_ccs)
                    record[f"{pollutant} Damages ({year}) (old EFs) ($2011)"] = old_val
                    record[f"{pollutant} Damages ({year}) (new EFs) ($2011)"] = new_val

                tot_old = sum(record[f"{p} Damages ({year}) (old EFs) ($2011)"] for p in POLLUTANTS)
                tot_new = sum(record[f"{p} Damages ({year}) (new EFs) ($2011)"] for p in POLLUTANTS)
                record[f"Total Damages ({year}) (old EFs) ($2011)"] = tot_old
                record[f"Total Damages ({year}) (new EFs) ($2011)"] = tot_new

                for case in AMINE_CASES:
                    if grp is None:
                        nh3_amine = 0.0
                    else:
                        nh3_amine = float(
                            grp[f"NH3 Damages (CCS, {case}) {year} ($2011)"].sum(min_count=0)
                        )
                    record[f"NH3 Damages ({year}) ({case}) ($2011)"] = nh3_amine
                    bio0_add = 0.0 if subsector == "Biomass" else nh3_amine
                    record[f"Total Damages ({year}) (new EFs + {case} bio0) ($2011)"] = (
                        tot_new + bio0_add
                    )
                    record[f"Total Damages ({year}) (new EFs + {case} with_bio) ($2011)"] = (
                        tot_new + nh3_amine
                    )
            rows.append(record)

    pd.DataFrame(rows).to_csv(out_path, index=False)


def export_state_nh3_mechanism_2050(
    plant_df: pd.DataFrame,
    out_path: Path,
) -> None:
    """Export 2050 48-state NH3 mass vs. deployment-weighted potency (D19 data)."""
    states = plant_df["Plant state abbreviation"].fillna("").astype(str).str.strip()
    fuel = plant_df["Fuel Category"].fillna("").astype(str).str.strip()
    tech = plant_df["Tech Type"].fillna("").astype(str).str.strip()

    scope_mask = (
        (~states.isin(NON_CONTIGUOUS_48))
        & (
            ((fuel == "Coal") & tech.isin(["PC", "IGCC"]))
            | ((fuel == "Gas") & (tech == "NGCC"))
            | ((fuel == "Biomass") & tech.isin(["conv", "IGCC"]))
        )
    )
    sub = plant_df.loc[scope_mask].copy()
    sub["_state"] = states.loc[scope_mask]
    sub["_fuel"] = fuel.loc[scope_mask]
    sub["_tech"] = tech.loc[scope_mask]

    dnh3_tg = (
        sub["NH3 (CCS, amine_med) 2050 (Tg)"].fillna(0.0)
        - sub["NH3 (CCS, old EFs) 2050 (Tg)"].fillna(0.0)
    )
    dnh3_deaths = (
        sub["NH3 Deaths (CCS, amine_med) 2050 (deaths/yr)"].fillna(0.0)
        - sub["NH3 Deaths (CCS, old EFs) 2050 (deaths/yr)"].fillna(0.0)
    )
    dso2_deaths = (
        sub["SO2 Deaths (CCS, new EFs) 2050 (deaths/yr)"].fillna(0.0)
        - sub["SO2 Deaths (CCS, old EFs) 2050 (deaths/yr)"].fillna(0.0)
    )
    dnox_deaths = (
        sub["NOx Deaths (CCS, new EFs) 2050 (deaths/yr)"].fillna(0.0)
        - sub["NOx Deaths (CCS, old EFs) 2050 (deaths/yr)"].fillna(0.0)
    )
    dpm_deaths = (
        sub["PM2.5 Deaths (CCS, new EFs) 2050 (deaths/yr)"].fillna(0.0)
        - sub["PM2.5 Deaths (CCS, old EFs) 2050 (deaths/yr)"].fillna(0.0)
    )

    is_coal_pc = (sub["_fuel"] == "Coal") & (sub["_tech"] == "PC")
    is_gas_ngcc = (sub["_fuel"] == "Gas") & (sub["_tech"] == "NGCC")
    is_bio_conv = (sub["_fuel"] == "Biomass") & (sub["_tech"] == "conv")

    work = pd.DataFrame({
        "State": sub["_state"],
        "dNH3_kt_yr": dnh3_tg * 1000.0,
        "dNH3_Coal_PC_kt_yr": np.where(is_coal_pc, dnh3_tg * 1000.0, 0.0),
        "dNH3_Gas_NGCC_kt_yr": np.where(is_gas_ngcc, dnh3_tg * 1000.0, 0.0),
        "dNH3_Biomass_conv_kt_yr": np.where(is_bio_conv, dnh3_tg * 1000.0, 0.0),
        "nh3_deaths_yr": dnh3_deaths,
        "nh3_deaths_Coal_PC_yr": np.where(is_coal_pc, dnh3_deaths, 0.0),
        "nh3_deaths_Gas_NGCC_yr": np.where(is_gas_ngcc, dnh3_deaths, 0.0),
        "nh3_deaths_Biomass_conv_yr": np.where(is_bio_conv, dnh3_deaths, 0.0),
        "dSO2_deaths_yr": dso2_deaths,
        "dNOx_deaths_yr": dnox_deaths,
        "dPM25_deaths_yr": dpm_deaths,
    })

    agg = work.groupby("State", as_index=False).sum()
    agg["gross_abs_deaths_yr"] = (
        agg["dSO2_deaths_yr"].abs()
        + agg["dNOx_deaths_yr"].abs()
        + agg["dPM25_deaths_yr"].abs()
        + agg["nh3_deaths_yr"].abs()
    )
    agg["deaths_per_tonne_nh3"] = np.where(
        agg["dNH3_kt_yr"] > 0.0,
        agg["nh3_deaths_yr"] / (agg["dNH3_kt_yr"] * 1000.0),
        0.0,
    )
    agg["nh3_share_pct"] = np.where(
        agg["gross_abs_deaths_yr"] > 0.0,
        100.0 * agg["nh3_deaths_yr"] / agg["gross_abs_deaths_yr"],
        0.0,
    )
    agg = agg.sort_values("nh3_deaths_yr", ascending=False, kind="mergesort")
    agg.to_csv(out_path, index=False)


def export_plant_hotspots_2050(
    plant_df: pd.DataFrame,
    out_path: Path,
) -> None:
    """Export physical-plant deduplicated 2050 CCS delta table (D14 & D17 data)."""
    states = plant_df["Plant state abbreviation"].fillna("").astype(str).str.strip()
    lat = pd.to_numeric(plant_df["Plant Latitude"], errors="coerce")
    lon = pd.to_numeric(plant_df["Plant Longitude"], errors="coerce")
    oris = pd.to_numeric(plant_df["Plant ORIS code"], errors="coerce")
    pname = plant_df["Plant name"].fillna("").astype(str).str.strip()
    fuel = plant_df["Fuel Category"].fillna("").astype(str).str.strip()

    mask = (~states.isin(NON_CONTIGUOUS_48)) & (lat >= 24.0) & (lat <= 50.0) & (lon >= -126.0) & (lon <= -66.0)
    sub = plant_df.loc[mask].copy()

    plant_key = [
        f"{int(round(o))}|{la:.6f}|{lo:.6f}"
        if np.isfinite(o)
        else f"NA_{nm}|{la:.6f}|{lo:.6f}|{st}"
        for o, la, lo, nm, st in zip(
            oris.loc[mask], lat.loc[mask], lon.loc[mask], pname.loc[mask], states.loc[mask]
        )
    ]
    old_ccs = sub["Total Damages (CCS, old EFs) 2050 ($2011)"].fillna(0.0).to_numpy()
    new_ccs = sub["Total Damages (CCS, new EFs) 2050 ($2011)"].fillna(0.0).to_numpy()
    non_ccs = sub["Total Damages (non CCS) 2050 ($2011)"].fillna(0.0).to_numpy()
    nh3_med = sub["NH3 Damages (CCS, amine_med) 2050 ($2011)"].fillna(0.0).to_numpy()
    delta = new_ccs - old_ccs
    sub_fuel = fuel.loc[mask].to_numpy()

    work = pd.DataFrame({
        "plant_key": plant_key,
        "Plant ORIS code": oris.loc[mask].to_numpy(),
        "Plant name": pname.loc[mask].to_numpy(),
        "State": states.loc[mask].to_numpy(),
        "Lat": lat.loc[mask].to_numpy(),
        "Lon": lon.loc[mask].to_numpy(),
        "Old_CCS_M": old_ccs / 1e6,
        "New_CCS_M": new_ccs / 1e6,
        "Non_CCS_M": non_ccs / 1e6,
        "Delta_CCS_M": delta / 1e6,
        "NH3_Amine_Med_M": nh3_med / 1e6,
        "dBio_M": np.where(sub_fuel == "Biomass", delta / 1e6, 0.0),
        "dCoal_M": np.where(sub_fuel == "Coal", delta / 1e6, 0.0),
        "dGas_M": np.where(sub_fuel == "Gas", delta / 1e6, 0.0),
    })

    agg = work.groupby("plant_key", sort=False, as_index=False).agg({
        "Plant ORIS code": "first",
        "Plant name": "first",
        "State": "first",
        "Lat": "first",
        "Lon": "first",
        "Old_CCS_M": "sum",
        "New_CCS_M": "sum",
        "Non_CCS_M": "sum",
        "Delta_CCS_M": "sum",
        "NH3_Amine_Med_M": "sum",
        "dBio_M": "sum",
        "dCoal_M": "sum",
        "dGas_M": "sum",
    })
    agg["AbsDelta_CCS_M"] = agg["Delta_CCS_M"].abs()
    dom_idx = np.argmax(
        np.abs(agg[["dBio_M", "dCoal_M", "dGas_M"]].to_numpy()), axis=1
    )
    dom_names = np.array(["Biomass", "Coal", "Gas"])
    agg["DomFuel"] = dom_names[dom_idx]
    agg["Active_001M"] = agg["AbsDelta_CCS_M"] > 0.01
    agg["Active_Any"] = agg["AbsDelta_CCS_M"] > 0.0
    agg = agg.sort_values("AbsDelta_CCS_M", ascending=False, kind="mergesort")
    agg.drop(columns=["plant_key"]).to_csv(out_path, index=False)


def main() -> None:
    args = parse_args()
    start_time = time.time()
    scenario_name = args.scenario_name
    data_dir = args.data_dir
    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    figure_data_dir = output_dir / "figure_data"
    if args.export_figure_data:
        figure_data_dir.mkdir(parents=True, exist_ok=True)

    aggregated_gen_df = pd.read_csv(
        output_dir / f"aggregated_elec_gen_by_state_{scenario_name}.csv"
    )
    damage_factors_df = pd.read_csv(data_dir / "marginal_values.csv").set_index("cell_ID")
    generators = pd.read_csv(data_dir / "generators.csv")

    years = sorted(aggregated_gen_df["Year"].astype(int).unique().tolist())
    if not years:
        raise ValueError("No model years found in aggregated generation input")

    legacy = LegacyEFs(args.legacy_efs)
    updated: ScenarioEFs | None = None
    fixed_cooling: str | None = None
    if args.ef_source == "scenario_table":
        if args.cooling_column and args.cooling_column not in generators.columns:
            raise FactorLookupError(
                f"Cooling column {args.cooling_column!r} is not in generators.csv"
            )
        if not args.cooling_column and not args.cooling_option:
            raise FactorLookupError(
                "--ef-source scenario_table requires --cooling-option or --cooling-column"
            )
        updated = ScenarioEFs(
            args.efs, args.year_cooling_efs, args.nh3_option, args.nh3_variant
        )
        fixed_cooling = (
            normalize_cooling(args.cooling_option) if args.cooling_option else None
        )

    generation_by_key = build_generation_lookup(aggregated_gen_df)
    valid_damage, factor_positions = build_isrm_lookup(generators, damage_factors_df)

    n_plants = len(generators)
    gen_shares = pd.to_numeric(
        generators["Generator share of state production matching fuel and tech"],
        errors="coerce",
    ).to_numpy(dtype=np.float64)
    states = generators["Plant state abbreviation"].fillna("").astype(str).to_numpy()
    fuels = generators["Fuel Category"].fillna("").astype(str).to_numpy()
    techs = generators["Tech Type"].fillna("").astype(str).to_numpy()
    supported_mask = techs != "not supported"
    supported_damage_mask = supported_mask & valid_damage

    # Pre-resolve non-CCS and CCS EFs per unique (fuel, tech, cooling) tuple
    fuel_tech_pairs = set(zip(fuels[supported_mask], techs[supported_mask]))
    ef_non_ccs_map: dict[tuple[str, str, str], float] = {}
    for f_cat, t_typ in fuel_tech_pairs:
        for pol in POLLUTANTS:
            ef_non_ccs_map[(f_cat, t_typ, pol)] = legacy.get(f_cat, t_typ, False, pol)

    nh3_legacy_fallbacks: set[tuple[str, str]] = set()

    def resolve_ccs_ef(f_cat: str, t_typ: str, pol: str, yr: int, cooling_val: str | None) -> float:
        if args.ef_source == "efs_csv":
            return legacy.get(f_cat, t_typ, True, pol)
        assert updated is not None
        try:
            return updated.get_new_ccs(f_cat, t_typ, pol, yr, cooling_val)
        except MissingFactorError as exc:
            if pol == "NH3" and args.nh3_missing == "legacy":
                nh3_legacy_fallbacks.add((f_cat, t_typ))
                return legacy.get(f_cat, t_typ, True, pol)
            if pol == "NH3":
                raise MissingFactorError(
                    f"{exc}. Select another --nh3-option or pass --nh3-missing legacy."
                ) from exc
            raise

    # Vectorized amine-CCS NH3 factors (Tg/EJ) per plant
    amine_ef_vectors: dict[str, np.ndarray] = {}
    is_biomass = fuels == "Biomass"
    for case in AMINE_CASES:
        ef_table = AMINE_NH3_MG_KWH[case]
        vec = np.array(
            [ef_table.get((f_cat, t_typ), 0.0) * MG_KWH_TO_TG_PER_EJ for f_cat, t_typ in zip(fuels, techs)],
            dtype=np.float64,
        )
        vec[~supported_mask] = np.nan
        amine_ef_vectors[case] = vec

    # Low-stack NH3 marginal damage ($/Tg) and mortality (deaths/Tg) used for ex-post amine & D19
    md_nh3_low_tg = np.full(n_plants, np.nan, dtype=np.float64)
    md_nh3_low_tg[supported_damage_mask] = (
        damage_factors_df["MD_NH3_low"].to_numpy(dtype=np.float64)[factor_positions[supported_damage_mask]]
        * TG_TO_TONNES
    )
    mm_low_tg: dict[str, np.ndarray] = {}
    for pol in POLLUTANTS:
        arr = np.full(n_plants, np.nan, dtype=np.float64)
        arr[supported_damage_mask] = (
            damage_factors_df[f"MM_{pol}_low"].to_numpy(dtype=np.float64)[factor_positions[supported_damage_mask]]
            * TG_TO_TONNES
        )
        mm_low_tg[pol] = arr

    print(
        f"Scenario={scenario_name} | ef_source={args.ef_source} | "
        f"stack_heights={args.stack_heights} | years={years}"
    )

    is_gas_plant = np.char.find(np.char.lower(fuels.astype(str)), "gas") >= 0
    plant_coolings = (
        generators[args.cooling_column].astype(str).tolist()
        if args.cooling_column
        else [fixed_cooling] * n_plants
    )

    for gas_stack_height in args.stack_heights:
        col_data: dict[str, np.ndarray] = {}

        # Stack-height-dependent marginal damages ($/Tg)
        md_stack_tg: dict[str, np.ndarray] = {}
        for pol in POLLUTANTS:
            md_low = damage_factors_df[f"MD_{pol}_low"].to_numpy(dtype=np.float64)
            md_high = damage_factors_df[f"MD_{pol}_high"].to_numpy(dtype=np.float64)
            chosen_md = np.where(
                is_gas_plant & (gas_stack_height == "high"),
                md_high[factor_positions],
                md_low[factor_positions],
            )
            arr = np.full(n_plants, np.nan, dtype=np.float64)
            arr[supported_damage_mask] = chosen_md[supported_damage_mask] * TG_TO_TONNES
            md_stack_tg[pol] = arr

        for year in years:
            gen_non_ccs = np.array(
                [
                    generation_by_key[k] * sh
                    if (k := (st, f_cat.casefold(), t_typ, year, False)) in generation_by_key
                    else 0.0
                    for st, f_cat, t_typ, sh in zip(states, fuels, techs, gen_shares)
                ],
                dtype=np.float64,
            )
            gen_ccs = np.array(
                [
                    generation_by_key[k] * sh
                    if (k := (st, f_cat.casefold(), t_typ, year, True)) in generation_by_key
                    else 0.0
                    for st, f_cat, t_typ, sh in zip(states, fuels, techs, gen_shares)
                ],
                dtype=np.float64,
            )
            col_data[f"Generation (non CCS) {year} (EJ)"] = gen_non_ccs
            col_data[f"Generation (CCS) {year} (EJ)"] = gen_ccs

            # Pollutant emissions & damages (preserving exact legacy 333-column structure)
            damages_by_suffix: dict[str, list[np.ndarray]] = {
                "non CCS": [],
                "CCS, old EFs": [],
                "CCS, new EFs": [],
            }
            for pol in POLLUTANTS:
                ef_non_arr = np.full(n_plants, np.nan, dtype=np.float64)
                ef_ccs_arr = np.full(n_plants, np.nan, dtype=np.float64)
                for idx in np.flatnonzero(supported_mask):
                    f_cat = fuels[idx]
                    t_typ = techs[idx]
                    ef_non_arr[idx] = ef_non_ccs_map[(f_cat, t_typ, pol)]
                    ef_ccs_arr[idx] = resolve_ccs_ef(
                        f_cat, t_typ, pol, year, plant_coolings[idx]
                    )

                e_non = gen_non_ccs * ef_non_arr
                e_old = gen_ccs * ef_non_arr
                e_new = gen_ccs * ef_ccs_arr
                col_data[f"{pol} (non CCS) {year} (Tg)"] = e_non
                col_data[f"{pol} (CCS, old EFs) {year} (Tg)"] = e_old
                col_data[f"{pol} (CCS, new EFs) {year} (Tg)"] = e_new

                d_non = md_stack_tg[pol] * e_non
                d_old = md_stack_tg[pol] * e_old
                d_new = md_stack_tg[pol] * e_new
                col_data[f"{pol} Damages (non CCS) {year} ($2011)"] = d_non
                col_data[f"{pol} Damages (CCS, old EFs) {year} ($2011)"] = d_old
                col_data[f"{pol} Damages (CCS, new EFs) {year} ($2011)"] = d_new
                damages_by_suffix["non CCS"].append(d_non)
                damages_by_suffix["CCS, old EFs"].append(d_old)
                damages_by_suffix["CCS, new EFs"].append(d_new)

            for suffix in ("non CCS", "CCS, old EFs", "CCS, new EFs"):
                tot = damages_by_suffix[suffix][0].copy()
                for arr in damages_by_suffix[suffix][1:]:
                    tot = tot + arr
                col_data[f"Total Damages ({suffix}) {year} ($2011)"] = tot

            # Appended ex-post amine-CCS NH3 emissions & bounded total damages
            tot_ccs_new = col_data[f"Total Damages (CCS, new EFs) {year} ($2011)"]
            for case in AMINE_CASES:
                e_nh3 = gen_ccs * amine_ef_vectors[case]
                d_nh3 = md_nh3_low_tg * e_nh3
                col_data[f"NH3 (CCS, {case}) {year} (Tg)"] = e_nh3
                col_data[f"NH3 Damages (CCS, {case}) {year} ($2011)"] = d_nh3
                d_nh3_bio0 = np.where(is_biomass, 0.0, d_nh3)
                col_data[f"Total Damages (CCS, new EFs + {case} bio0) {year} ($2011)"] = (
                    tot_ccs_new + d_nh3_bio0
                )
                col_data[f"Total Damages (CCS, new EFs + {case} with_bio) {year} ($2011)"] = (
                    tot_ccs_new + d_nh3
                )

            # Year-2050 physical mortality columns (low-stack MM_*_low)
            if year == 2050:
                for pol in ("SO2", "NOx", "PM2.5"):
                    col_data[f"{pol} Deaths (CCS, old EFs) 2050 (deaths/yr)"] = (
                        mm_low_tg[pol] * col_data[f"{pol} (CCS, old EFs) 2050 (Tg)"]
                    )
                    col_data[f"{pol} Deaths (CCS, new EFs) 2050 (deaths/yr)"] = (
                        mm_low_tg[pol] * col_data[f"{pol} (CCS, new EFs) 2050 (Tg)"]
                    )
                col_data["NH3 Deaths (CCS, old EFs) 2050 (deaths/yr)"] = (
                    mm_low_tg["NH3"] * col_data["NH3 (CCS, old EFs) 2050 (Tg)"]
                )
                for case in AMINE_CASES:
                    col_data[f"NH3 Deaths (CCS, {case}) 2050 (deaths/yr)"] = (
                        mm_low_tg["NH3"] * col_data[f"NH3 (CCS, {case}) 2050 (Tg)"]
                    )

        # Order columns: 333 legacy columns first, then appended amine/mortality columns
        ordered_legacy = legacy_333_columns(years)
        extra_cols = [c for c in col_data.keys() if c not in set(ordered_legacy)]
        calculated_df = pd.DataFrame(
            {c: col_data[c] for c in ordered_legacy + extra_cols},
            index=generators.index,
        )
        emissions_by_plant_df = pd.concat([generators, calculated_df], axis=1)

        destination = (
            output_dir
            / f"emissions_and_damages_by_plant_{scenario_name}_{gas_stack_height}_gas_stack.csv"
        )
        emissions_by_plant_df.to_csv(destination, index=False)
        print(f"Wrote {destination}")

        if args.export_figure_data:
            state_tech_path = (
                figure_data_dir
                / f"state_tech_damages_{scenario_name}_{gas_stack_height}_gas_stack.csv"
            )
            export_state_tech_figure_data(emissions_by_plant_df, years, state_tech_path)
            print(f"Wrote {state_tech_path}")

            if 2050 in years:
                mech_path = (
                    figure_data_dir
                    / f"state_nh3_mechanism_2050_{scenario_name}_{gas_stack_height}_gas_stack.csv"
                )
                export_state_nh3_mechanism_2050(emissions_by_plant_df, mech_path)
                print(f"Wrote {mech_path}")

                hotspots_path = (
                    figure_data_dir
                    / f"plant_hotspots_2050_{scenario_name}_{gas_stack_height}_gas_stack.csv"
                )
                export_plant_hotspots_2050(emissions_by_plant_df, hotspots_path)
                print(f"Wrote {hotspots_path}")

    if nh3_legacy_fallbacks:
        print(
            "Explicit legacy NH3 fallbacks used for: "
            + ", ".join(f"{f}/{t}" for f, t in sorted(nh3_legacy_fallbacks))
        )
    print(f"Finished {scenario_name} in {time.time() - start_time:.3f} seconds")


if __name__ == "__main__":
    main()
