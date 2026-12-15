from pathlib import Path
import sys

import pandas as pd
import argparse


ANALYSIS_DIR = Path(__file__).resolve().parents[2]
if str(ANALYSIS_DIR) not in sys.path:
    sys.path.insert(0, str(ANALYSIS_DIR))

import gcam_utilities


YEARS = [2021, 2025, 2030, 2035, 2040, 2045, 2050]
EXCLUDED_REGIONS = {"AK", "HI", "PR", "DC", "USA", ""}
CARBON_TO_CO2 = 44 / 12


def main(output_dir):
    regions = [
        region for region in gcam_utilities.STATES_GROUP
        if region not in EXCLUDED_REGIONS
    ]
    if len(regions) != 48:
        raise ValueError(f"Expected 48 contiguous states, found {len(regions)} regions.")

    conn = gcam_utilities.get_db_connection()

    scenario_columns = {
        "Reference": "Reference",
        "NZ": "NZ",
        "NZLowCCS": "NZLowCCS",
    }
    emissions = pd.DataFrame({"Year": YEARS})
    for scenario_code, column in scenario_columns.items():
        df = gcam_utilities.get_query_df(
            conn,
            "CO2 emissions by region",
            scenarios=gcam_utilities.get_scenario_id(scenario_code),
            regions=regions,
            query_file="co2_emissions.xml",
        )
        required_columns = {"Units", "region", "Year", "value"}
        missing_columns = required_columns.difference(df.columns)
        if missing_columns:
            raise ValueError(
                f"{scenario_code} CO2 query is missing columns: "
                f"{sorted(missing_columns)}"
            )

        units = set(df["Units"].dropna().astype(str).str.upper())
        if units != {"MTC"}:
            raise ValueError(f"Expected MTC query units for {scenario_code}; found {units}.")

        df = df[df["region"].isin(regions) & df["Year"].isin(YEARS)]
        expected_rows = len(regions) * len(YEARS)
        if len(df) != expected_rows or df.duplicated(["region", "Year"]).any():
            raise ValueError(
                f"{scenario_code} CO2 query should have one row per requested "
                f"region and year ({expected_rows} rows); got {len(df)}."
            )
        if df["value"].isna().any():
            raise ValueError(f"{scenario_code} CO2 query contains missing values.")
        totals = df.groupby("Year")["value"].sum()
        missing_years = sorted(set(YEARS).difference(totals.index))
        if missing_years:
            raise ValueError(
                f"{scenario_code} CO2 query has no data for years {missing_years}."
            )
        emissions[column] = (
            emissions["Year"].map(totals).astype(float) * CARBON_TO_CO2
        )

    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "P5_co2_emissions_trajectory_2021_2050.csv"
    emissions.to_csv(output_path, index=False)
    print(f"Saved {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("data/gcam_outputs"),
    )
    args = parser.parse_args()
    main(args.output_dir)
