# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "matplotlib>=3.8",
#   "pandas>=2.0",
# ]
# ///

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D


YEARS = (2010, 2015, 2021, 2025, 2030, 2035, 2040, 2045, 2050)
STATES = (
    "AL", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA", "ID", "IL", "IN",
    "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT",
    "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA",
    "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY",
)
POLLUTANT_COLORS = {
    "SO2": "#4E79A7",
    "NOx": "#F28E2B",
    "PM2.5": "#59A14F",
}


def main() -> None:
    analysis_dir = Path(__file__).resolve().parent
    data_path = (
        analysis_dir
        / "output"
        / "figure_data"
        / "state_tech_damages_NZ_low_gas_stack.csv"
    )
    damage_columns = {
        pollutant: {
            year: f"{pollutant} Damages ({year}) (new EFs) ($2011)"
            for year in YEARS
        }
        for pollutant in POLLUTANT_COLORS
    }
    all_damage_columns = [
        column
        for year_columns in damage_columns.values()
        for column in year_columns.values()
    ]
    damages = pd.read_csv(data_path, usecols=["State", *all_damage_columns])
    damages = damages.loc[damages["State"].isin(STATES)]
    missing_states = sorted(set(STATES) - set(damages["State"]))
    if missing_states:
        raise ValueError(
            f"{data_path} is missing data for: {', '.join(missing_states)}"
        )
    if damages[all_damage_columns].isna().any().any():
        raise ValueError(f"{data_path} contains missing damage values.")

    state_damages = damages.groupby("State")[all_damage_columns].sum().reindex(STATES)
    national_damages = pd.DataFrame(
        index=YEARS, columns=POLLUTANT_COLORS, dtype=float
    )
    for pollutant, columns_by_year in damage_columns.items():
        for year, column in columns_by_year.items():
            national_damages.loc[year, pollutant] = (
                state_damages[column].sum() / 1e9
            )

    fig, ax = plt.subplots(figsize=(12, 7))
    ax.stackplot(
        YEARS,
        *[
            national_damages[pollutant].to_numpy()
            for pollutant in POLLUTANT_COLORS
        ],
        labels=list(POLLUTANT_COLORS),
        colors=list(POLLUTANT_COLORS.values()),
    )
    ax.plot(
        YEARS,
        national_damages.sum(axis=1).to_numpy(),
        color="#222222",
        linewidth=1.6,
        label="Total",
    )
    ax.set_title(
        "S5 Air-Pollution Damages by Pollutant\n"
        "Contiguous U.S. (48 states), new CCS EFs, low gas stack, excluding NH3"
    )
    ax.set_xlabel("Year")
    ax.set_ylabel("Damages ($2011 billion/year)")
    ax.set_xlim(min(YEARS), max(YEARS))
    ax.set_ylim(bottom=0)
    ax.legend(title="Pollutant", loc="upper right")
    ax.grid(axis="y", color="#DDDDDD", linewidth=0.7)

    output_path = (
        analysis_dir
        / "output"
        / "damages_stackplot_S5_contiguous_states_by_pollutant_"
        "new_ccs_efs_without_nh3_2010_2050.png"
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(output_path, dpi=200)
    plt.close(fig)
    print(f"Saved plot to {output_path}")


if __name__ == "__main__":
    main()
