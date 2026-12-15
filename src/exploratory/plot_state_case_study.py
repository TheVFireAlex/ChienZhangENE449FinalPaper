from pathlib import Path

import gcam_utilities
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch


states_of_interest = ["FL", "ME", "MI", "TX", "IN", "DE", "NJ", "NY"]
fuel_order = (
    "coal",
    "gas",
    "refined liquids",
    "biomass",
    "nuclear",
    "geothermal",
    "hydro",
    "solar",
    "wind",
)
fuel_colors = {
    "coal": "#4E79A7",
    "gas": "#F28E2B",
    "refined liquids": "#E15759",
    "biomass": "#76B7B2",
    "nuclear": "#B07AA1",
    "geothermal": "#FF9DA7",
    "hydro": "#59A14F",
    "solar": "#EDC948",
    "wind": "#9C755F",
}

def make_state_elec_profile(conn, state):
    query = "elec gen by tech, state generation sectors v2"
    electricity_generation_by_scenario = {
        scenario_code: gcam_utilities.get_query_df(
            conn,
            query,
            scenarios=gcam_utilities.get_scenario_id(scenario_code),
            regions=[state],
        )
        for scenario_code in ("NZ", "NZLowCCS")
    }
    electricity_generation_df_S4 = gcam_utilities.get_query_df(
        conn,
        query,
        scenarios=gcam_utilities.get_scenario_id("Reference"),
        regions=[state],
    )
    fossil_fuels = set(fuel_order[:4])

    for scenario_code, scenario_label in (("NZ", "NZ2050"), ("NZLowCCS", "NZ2050 low CDR")):
        generation = electricity_generation_by_scenario[scenario_code].copy()
        generation["CCS"] = generation["technology"].str.contains(
            "ccs", case=False
        )
        generation = generation.groupby(
            ["subsector", "CCS", "Year"], as_index=False
        )["value"].sum()
        generation_pivot = generation.pivot(
            index="Year", columns=["subsector", "CCS"], values="value"
        ).fillna(0)

        unknown_fuels = {
            fuel.lower() for fuel, _ in generation_pivot.columns
        } - fuel_colors.keys()
        if unknown_fuels:
            raise ValueError(
                f"Unexpected electricity subsector(s): {', '.join(sorted(unknown_fuels))}"
            )

        ordered_columns = sorted(
            generation_pivot.columns,
            key=lambda column: (fuel_order.index(column[0].lower()), column[1]),
        )
        generation_pivot = generation_pivot.reindex(columns=ordered_columns)

        fig, ax = plt.subplots(figsize=(10, 6))
        layers = ax.stackplot(
            generation_pivot.index,
            *[generation_pivot[column].values for column in ordered_columns],
            colors=[fuel_colors[fuel.lower()] for fuel, _ in ordered_columns],
        )
        for layer, (_, ccs) in zip(layers, ordered_columns):
            if ccs:
                layer.set_hatch("///")
                layer.set_edgecolor("#222222")
                layer.set_linewidth(0.4)

        fuels_present = dict.fromkeys(fuel for fuel, _ in ordered_columns)
        legend_handles = [
            Patch(
                facecolor=fuel_colors[fuel.lower()],
                edgecolor="none",
                label=fuel,
            )
            for fuel in fuels_present
        ]
        if any(ccs for _, ccs in ordered_columns):
            legend_handles.append(
                Patch(
                    facecolor="white",
                    edgecolor="#222222",
                    hatch="///",
                    linewidth=0.4,
                    label="Hatching indicates CCS",
                )
            )

        fossil_columns = [
            column for column in ordered_columns if column[0].lower() in fossil_fuels
        ]
        non_fossil_columns = [
            column for column in ordered_columns if column[0].lower() not in fossil_fuels
        ]
        if fossil_columns and non_fossil_columns:
            fossil_total = generation_pivot[fossil_columns].sum(axis=1)
            ax.plot(
                generation_pivot.index,
                fossil_total.values,
                color="black",
                linestyle="-",
                linewidth=1.2,
            )
            legend_handles.append(
                Line2D(
                    [0],
                    [0],
                    color="black",
                    linestyle="-",
                    linewidth=1.2,
                    label="Fossil + biomass",
                )
            )

        s4_is_fossil = electricity_generation_df_S4["subsector"].str.lower().isin(
            fossil_fuels
        )
        if s4_is_fossil.any() and (~s4_is_fossil).any():
            s4_fossil_total = electricity_generation_df_S4.loc[s4_is_fossil].groupby(
                "Year"
            )["value"].sum()
            ax.plot(
                s4_fossil_total.index,
                s4_fossil_total.values,
                color="#555555",
                linestyle="--",
                linewidth=1.2,
            )
            legend_handles.append(
                Line2D(
                    [0],
                    [0],
                    color="#555555",
                    linestyle="--",
                    linewidth=1.2,
                    label="Fossil + biomass, Reference",
                )
            )

        electricity_generation_df_S4_total = electricity_generation_df_S4.groupby(
            "Year"
        )["value"].sum()
        ax.plot(
            electricity_generation_df_S4_total.index,
            electricity_generation_df_S4_total.values,
            color="black",
            linestyle=":",
            linewidth=2,
        )
        legend_handles.append(
            Line2D(
                [0],
                [0],
                color="black",
                linestyle=":",
                linewidth=2,
                label="Total generation, Reference",
            )
        )

        ax.set_title(
            f"Electricity Generation by Fuel and CCS ({scenario_label}) for {state}"
        )
        ax.set_ylabel("Electricity Generation (EJ)")
        ax.set_xlabel("Year")
        ax.set_xlim(left=2010)
        ax.legend(
            handles=legend_handles,
            title="Fuel and CCS",
            bbox_to_anchor=(1.05, 1),
            loc="upper left",
        )
        fig.tight_layout()
        output_suffix = "" if scenario_code == "NZ" else "_S6"
        fig.savefig(f"output/elec_profile_{state}{output_suffix}.png")
        plt.close(fig)

def make_state_dac_profile(conn, state):
    scenarios = (
        ("Reference", "Reference", "#555555"),
        ("NZ", "NZ2050", "#E15759"),
    )
    fig, ax = plt.subplots(figsize=(10, 6))

    for scenario_code, scenario_label, color in scenarios:
        scenario = gcam_utilities.get_scenario_id(scenario_code)
        emissions_df = gcam_utilities.get_query_df(
            conn,
            "CO2 emissions by region",
            scenarios=scenario,
            regions=[state],
        )
        emissions_by_year = emissions_df.groupby("Year")["value"].sum()

        sequestration_df = gcam_utilities.get_query_df(
            conn,
            "CO2 sequestration by tech",
            scenarios=scenario,
            regions=[state],
        )
        dac_by_year = (
            sequestration_df.loc[
                sequestration_df["subsector"].str.casefold() == "dac"
            ]
            .groupby("Year")["value"]
            .sum()
        )
        emissions_including_dac = emissions_by_year

        if scenario_code == "NZ" and not dac_by_year.empty:
            emissions_excluding_dac = emissions_including_dac.add(
                dac_by_year, fill_value=0
            )
            ax.plot(
                emissions_excluding_dac.index,
                emissions_excluding_dac.values,
                color=color,
                linestyle="-",
                label=f"Net CO2 emissions (excluding DAC, {scenario_label})",
            )

        
        if scenario_code == "NZ" and not dac_by_year.empty:
            linestyle = "-."
        else:
            linestyle = "-"
        ax.plot(
            emissions_including_dac.index,
            emissions_including_dac.values,
            color=color,
            linestyle=linestyle,
            label=f"Net CO2 emissions (including DAC, {scenario_label})",
        )

    ax.set_title(f"Net CO2 Emissions and DAC Sequestration for {state}")
    ax.set_ylabel("CO2 emissions / sequestration (MtCO2)")
    ax.set_xlabel("Year")
    ax.set_ylim(bottom=0)
    ax.set_xlim(left=2010)
    ax.legend(title="Scenario and measure", loc="best")
    fig.tight_layout()
    fig.savefig(
        f"output/dac_profile_{state}.png"
    )
    plt.close(fig)

def study_damages(conn, state):
    years = gcam_utilities.YEARS
    pollutants = ("SO2", "NOx", "PM2.5", "NH3")
    ccs_ef_versions = ("old", "new")
    gas_stack_height = "low"
    analysis_dir = Path(__file__).resolve().parent
    damages_by_ef_version = {version: {} for version in ccs_ef_versions}

    for scenario in ("Reference", "NZ", "NZLowCCS"):
        columns = ["Plant state abbreviation"]
        for year in years:
            for pollutant in pollutants:
                columns.extend(
                    [
                        f"{pollutant} Damages (non CCS) {year} ($2011)",
                        f"{pollutant} Damages (CCS, old EFs) {year} ($2011)",
                        (
                            f"NH3 Damages (CCS, amine_med) {year} ($2011)"
                            if pollutant == "NH3"
                            else f"{pollutant} Damages (CCS, new EFs) {year} ($2011)"
                        ),
                    ]
                )
        plant_damages = pd.read_csv(
            analysis_dir
            / "output"
            / f"emissions_and_damages_by_plant_{scenario}_{gas_stack_height}_gas_stack.csv",
            usecols=columns,
        )
        state_damages = plant_damages.loc[
            plant_damages["Plant state abbreviation"] == state
        ]
        for version in ccs_ef_versions:
            damages = pd.DataFrame(index=years, columns=pollutants, dtype=float)
            for year in years:
                for pollutant in pollutants:
                    non_ccs_column = (
                        f"{pollutant} Damages (non CCS) {year} ($2011)"
                    )
                    ccs_column = (
                        f"{pollutant} Damages (CCS, old EFs) {year} ($2011)"
                        if version == "old"
                        else (
                            f"NH3 Damages (CCS, amine_med) {year} ($2011)"
                            if pollutant == "NH3"
                            else f"{pollutant} Damages (CCS, new EFs) {year} ($2011)"
                        )
                    )
                    damages.loc[year, pollutant] = (
                        state_damages[non_ccs_column].sum()
                        + state_damages[ccs_column].sum()
                    )
            damages_by_ef_version[version][scenario] = damages

    differences_by_version = {}
    for version, damages_by_scenario in damages_by_ef_version.items():
        damages_difference = (
            damages_by_scenario["NZ"].subtract(damages_by_scenario["Reference"]) / 1e9
        )
        differences_by_version[version] = damages_difference

    pollutant_colors = {
        "SO2": "#4E79A7",
        "NOx": "#F28E2B",
        "PM2.5": "#59A14F",
        "NH3": "#B07AA1",
    }
    ef_version_labels = {
        "old": "old CCS EFs",
        "new": "new CCS EFs + amine_med NH3",
    }
    nh3_plot_variants = {
        "with": pollutants,
        "without": pollutants[:-1],
    }
    for nh3_option, plotted_pollutants in nh3_plot_variants.items():
        nh3_label = "with NH3" if nh3_option == "with" else "without NH3"
        for version in ccs_ef_versions:
            version_label = ef_version_labels[version]
            if nh3_option == "without":
                version_label = version_label.replace(" + amine_med NH3", "")
            scenario_damages = damages_by_ef_version[version]["NZ"] / 1e9
            fig, ax = plt.subplots(figsize=(10, 6))
            ax.stackplot(
                years,
                *[
                    1000 * scenario_damages[pollutant].to_numpy()
                    for pollutant in plotted_pollutants
                ],
                labels=plotted_pollutants,
                colors=[pollutant_colors[pollutant] for pollutant in plotted_pollutants],
            )
            ax.set_title(
                f"Air-Pollution Damages by Pollutant\n"
                f"(NZ2050, {version_label}, {nh3_label}) for {state}"
            )
            ax.set_ylabel("Damages ($2011 million)")
            ax.set_xlabel("Year")
            ax.set_xlim(left=2010)
            ax.legend(title="Pollutant", loc="upper left")
            fig.tight_layout()
            fig.savefig(
                analysis_dir
                / "output"
                / f"damages_stackplot_{state}_{version}_ccs_efs_{nh3_option}_nh3.png"
            )
            plt.close(fig)

    bar_years = [year for year in years if year >= 2030]
    reductions_by_scenario = {
        version: {
            scenario: (
                damages_by_ef_version[version]["Reference"]
                .subtract(damages_by_ef_version[version][scenario])
                / 1e6
            )
            for scenario in ("NZ", "NZLowCCS")
        }
        for version in ccs_ef_versions
    }
    for nh3_option, plotted_pollutants in nh3_plot_variants.items():
        nh3_label = "with NH3" if nh3_option == "with" else "without NH3"
        for version in ccs_ef_versions:
            version_label = ef_version_labels[version]
            if nh3_option == "without":
                version_label = version_label.replace(" + amine_med NH3", "")
            fig, ax = plt.subplots(figsize=(12, 6))
            x = range(len(bar_years))
            bar_width = 0.36
            for scenario, offset in (("NZ", -bar_width / 2), ("NZLowCCS", bar_width / 2)):
                positive_bottom = [0.0] * len(bar_years)
                negative_bottom = [0.0] * len(bar_years)
                for pollutant in plotted_pollutants:
                    values = reductions_by_scenario[version][scenario].loc[
                        bar_years, pollutant
                    ].to_numpy()
                    positive_values = values.clip(min=0)
                    negative_values = values.clip(max=0)
                    ax.bar(
                        [position + offset for position in x],
                        positive_values,
                        bar_width,
                        bottom=positive_bottom,
                        color=pollutant_colors[pollutant],
                        edgecolor="#555555" if scenario == "NZLowCCS" else "none",
                        linewidth=0.3,
                        hatch="///" if scenario == "NZLowCCS" else None,
                    )
                    ax.bar(
                        [position + offset for position in x],
                        negative_values,
                        bar_width,
                        bottom=negative_bottom,
                        color=pollutant_colors[pollutant],
                        edgecolor="#555555" if scenario == "NZLowCCS" else "none",
                        linewidth=0.3,
                        hatch="///" if scenario == "NZLowCCS" else None,
                    )
                    positive_bottom = [
                        bottom + value
                        for bottom, value in zip(positive_bottom, positive_values)
                    ]
                    negative_bottom = [
                        bottom + value
                        for bottom, value in zip(negative_bottom, negative_values)
                    ]

            legend_handles = [
                Patch(facecolor=pollutant_colors[pollutant], label=pollutant)
                for pollutant in plotted_pollutants
            ]
            legend_handles.extend(
                [
                    Patch(facecolor="white", edgecolor="none", label="S5"),
                    Patch(
                        facecolor="white",
                        edgecolor="#555555",
                        hatch="///",
                        label="S6",
                    ),
                ]
            )
            ax.axhline(0, color="black", linewidth=0.8)
            ax.set_xticks(list(x), bar_years)
            ax.set_title(
                f"Air-Pollution Damage Reductions vs Reference "
                f"(S5 vs S6, {version_label}, {nh3_label}) for {state}"
            )
            ax.set_ylabel("Reduction in damages ($2011 million)")
            ax.set_xlabel("Year (S5 left, S6 right)")
            ax.legend(handles=legend_handles, title="Pollutant / scenario")
            fig.tight_layout()
            fig.savefig(
                analysis_dir
                / "output"
                / f"damages_reduction_comparison_{state}_{version}_ccs_efs_{nh3_option}_nh3.png"
            )
            plt.close(fig)

        fig, ax = plt.subplots(figsize=(12, 6))
        x = range(len(bar_years))
        bar_width = 0.36

        for version, offset in (("old", -bar_width / 2), ("new", bar_width / 2)):
            negative_bottom = [0.0] * len(bar_years)
            positive_bottom = [0.0] * len(bar_years)
            for pollutant in plotted_pollutants:
                values = (
                    1000
                    * differences_by_version[version]
                    .loc[bar_years, pollutant]
                    .to_numpy()
                )
                positive_values = values.clip(min=0)
                negative_values = values.clip(max=0)
                ax.bar(
                    [position + offset for position in x],
                    positive_values,
                    bar_width,
                    bottom=positive_bottom,
                    color=pollutant_colors[pollutant],
                    edgecolor="#555555" if version == "new" else "none",
                    linewidth=0.3,
                    hatch="///" if version == "new" else None,
                )
                ax.bar(
                    [position + offset for position in x],
                    negative_values,
                    bar_width,
                    bottom=negative_bottom,
                    color=pollutant_colors[pollutant],
                    edgecolor="#555555" if version == "new" else "none",
                    linewidth=0.3,
                    hatch="///" if version == "new" else None,
                )
                positive_bottom = [
                    bottom + value
                    for bottom, value in zip(positive_bottom, positive_values)
                ]
                negative_bottom = [
                    bottom + value
                    for bottom, value in zip(negative_bottom, negative_values)
                ]

        legend_handles = [
            Patch(facecolor=pollutant_colors[pollutant], label=pollutant)
            for pollutant in plotted_pollutants
        ]
        legend_handles.extend(
            [
                Patch(facecolor="white", edgecolor="#555555", label="Old CCS EFs (left)"),
                Patch(
                    facecolor="white",
                    edgecolor="#555555",
                    hatch="///",
                    label=(
                        "New CCS EFs + amine_med NH3 (right)"
                        if nh3_option == "with"
                        else "New CCS EFs (right)"
                    ),
                ),
            ]
        )
        ax.axhline(0, color="black", linewidth=0.8)
        ax.set_xticks(list(x), bar_years)
        ax.set_title(
            f"Reductions in Monetized Air-Pollution Damages Under NZ2050 "
            f"({nh3_label})\n{state}"
        )
        ax.set_ylabel("Change in damages ($2011 million)")
        ax.set_xlabel("Year (paired bars: old CCS EFs left, new CCS EFs right)")
        ax.legend(handles=legend_handles, title="Pollutant / CCS EF version")
        fig.tight_layout()
        fig.savefig(
            analysis_dir
            / "output"
            / f"damages_profile_{state}_{gas_stack_height}_gas_stack_old_vs_new_ccs_efs_{nh3_option}_nh3.png"
        )
        plt.close(fig)

if __name__ == "__main__":
    conn = gcam_utilities.get_db_connection()
    for state in states_of_interest:
        make_state_elec_profile(conn, state)
        make_state_dac_profile(conn, state)
        study_damages(conn, state)
    

