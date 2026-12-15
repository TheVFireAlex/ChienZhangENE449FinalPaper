import gcam_utilities
import matplotlib.pyplot as plt
import pandas as pd
from pathlib import Path


YEAR = 2050


def _at_year(df, group_columns):
    return (
        df.loc[df["Year"] == YEAR]
        .groupby(group_columns, as_index=False)["value"]
        .sum()
    )


if __name__ == "__main__":
    conn = gcam_utilities.get_db_connection()
    scenario_s4 = gcam_utilities.get_scenario_id("Reference")
    scenario_s5 = gcam_utilities.get_scenario_id("NZ")

    emissions_s4 = gcam_utilities.get_query_df(
        conn,
        "CO2 emissions by region",
        scenarios=scenario_s4,
        regions=gcam_utilities.STATES_GROUP,
    )
    emissions_s5 = gcam_utilities.get_query_df(
        conn,
        "CO2 emissions by region",
        scenarios=scenario_s5,
        regions=gcam_utilities.STATES_GROUP,
    )
    total_emissions = _at_year(emissions_s4, ["region"]).merge(
        _at_year(emissions_s5, ["region"]),
        on="region",
        how="outer",
        suffixes=("_s4", "_s5"),
    ).fillna(0)
    total_emissions["emissions_reduction"] = (
        total_emissions["value_s4"] - total_emissions["value_s5"]
    )

    generation_s4 = gcam_utilities.get_query_df(
        conn,
        "CO2 emissions by subsector (generation sectors only)",
        scenarios=scenario_s4,
        regions=gcam_utilities.STATES_GROUP,
        query_file="custom_queries.xml",
    )
    generation_s5 = gcam_utilities.get_query_df(
        conn,
        "CO2 emissions by subsector (generation sectors only)",
        scenarios=scenario_s5,
        regions=gcam_utilities.STATES_GROUP,
        query_file="custom_queries.xml",
    )
    generation_s4 = _at_year(generation_s4, ["region", "subsector"])
    generation_s5 = _at_year(generation_s5, ["region", "subsector"])
    generation = generation_s4.merge(
        generation_s5,
        on=["region", "subsector"],
        how="outer",
        suffixes=("_s4", "_s5"),
    ).fillna(0)
    generation["fuel"] = generation["subsector"].str.casefold()
    generation["emissions_reduction"] = (
        generation["value_s4"] - generation["value_s5"]
    )

    sequestration_s4 = gcam_utilities.get_query_df(
        conn,
        "CO2 sequestration by tech",
        scenarios=scenario_s4,
        regions=gcam_utilities.STATES_GROUP,
    )
    sequestration_s5 = gcam_utilities.get_query_df(
        conn,
        "CO2 sequestration by tech",
        scenarios=scenario_s5,
        regions=gcam_utilities.STATES_GROUP,
    )
    sequestration_s4 = _at_year(sequestration_s4, ["region", "subsector"])
    sequestration_s5 = _at_year(sequestration_s5, ["region", "subsector"])
    sequestration = sequestration_s4.merge(
        sequestration_s5,
        on=["region", "subsector"],
        how="outer",
        suffixes=("_s4", "_s5"),
    ).fillna(0)
    sequestration["fuel"] = sequestration["subsector"].str.casefold()
    sequestration["sequestration_increase"] = (
        sequestration["value_s5"] - sequestration["value_s4"]
    )

    total_sequestration = sequestration.groupby("region")[
        "sequestration_increase"
    ].sum()
    total_reductions = total_emissions.set_index("region")[
        "emissions_reduction"
    ].add(total_sequestration, fill_value=0)
    total_reductions.name = "total_reduction"

    fuel_emissions = generation.groupby(["region", "fuel"])[
        "emissions_reduction"
    ].sum()
    fuel_sequestration = sequestration[
        sequestration["fuel"].isin(generation["fuel"].unique())
    ].groupby(["region", "fuel"])["sequestration_increase"].sum()
    fuel_reductions = fuel_emissions.add(fuel_sequestration, fill_value=0)
    fuel_reductions.name = "reduction"
    fuel_reductions = fuel_reductions.reset_index().rename(
        columns={"fuel": "category"}
    )

    dac_reductions = (
        sequestration[sequestration["fuel"] == "dac"]
        .groupby("region")["value_s5"]
        .sum()
        .rename("reduction")
        .reset_index()
    )
    dac_reductions["category"] = "DAC sequestration (S5)"

    attributed_reductions = pd.concat(
        [
            fuel_reductions,
            dac_reductions,
        ],
        ignore_index=True,
    )
    attributed_by_region = attributed_reductions.groupby("region")[
        "reduction"
    ].sum()
    other_reductions = (
        total_reductions.subtract(attributed_by_region, fill_value=0)
        .rename("reduction")
        .reset_index()
    )
    other_reductions["category"] = "other"

    all_reductions = pd.concat(
        [attributed_reductions, other_reductions],
        ignore_index=True,
    )
    print(
        total_reductions.rename("total_reduction")
        .reset_index()
        .sort_values("region")
    )

    reductions_pivot = all_reductions.pivot_table(
        index="region",
        columns="category",
        values="reduction",
        fill_value=0,
    )
    reductions_pivot.plot(kind="bar", stacked=True, figsize=(10, 6))
    plt.title("Net CO2 Reductions by Fuel in 2050 (S5 vs S4)")
    plt.ylabel("Net CO2 Reduction (MtCO2)")
    plt.xlabel("State")
    plt.legend(title="Reduction category", bbox_to_anchor=(1.05, 1), loc="upper left")
    plt.tight_layout()
    output_dir = Path(__file__).resolve().parents[2] / "results" / "figures"
    output_dir.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_dir / "co2_emissions_reductions_by_subsector_2050_S5_vs_S4.png")
    plt.close()
