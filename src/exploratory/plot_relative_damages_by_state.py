# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "matplotlib>=3.8",
#   "pandas>=2.0",
# ]
# ///

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch


STATES = ("MI", "ME", "TX")
STATE_LABELS = {"ME": "Maine", "MI": "Michigan", "TX": "Texas"}
POLLUTANTS_WITHOUT_NH3 = ("SO2", "NOx", "PM2.5")
POLLUTANTS_WITH_NH3 = (*POLLUTANTS_WITHOUT_NH3, "NH3")
EF_VERSIONS = ("old", "new")
NH3_OPTIONS = ("with", "without")
STATE_COLUMN = "State"
GAS_STACK_HEIGHT = "low"
NH3_CASE = "amine_med"


def load_state_damages(
    analysis_dir: Path, scenario: str, pollutants: tuple[str, ...]
) -> dict[str, dict[str, dict[str, float]]]:
    path = (
        analysis_dir
        / "output"
        / "figure_data"
        / f"state_tech_damages_{scenario}_"
        f"{GAS_STACK_HEIGHT}_gas_stack.csv"
    )
    damage_columns = [
        f"{pollutant} Damages (2050) ({version} EFs) ($2011)"
        for pollutant in pollutants
        if pollutant != "NH3"
        for version in EF_VERSIONS
    ]
    nh3_column = f"NH3 Damages (2050) ({NH3_CASE}) ($2011)"
    if "NH3" in pollutants:
        damage_columns.append(nh3_column)
    damages = pd.read_csv(path, usecols=[STATE_COLUMN, *damage_columns])
    damages = damages.loc[damages[STATE_COLUMN].isin(STATES)]
    missing_states = sorted(set(STATES) - set(damages[STATE_COLUMN]))
    if missing_states:
        raise ValueError(f"{path} is missing data for: {', '.join(missing_states)}")

    aggregated = damages.groupby(STATE_COLUMN)[damage_columns].sum()
    return {
        state: {
            version: {
                pollutant: float(
                    aggregated.loc[
                        state,
                        nh3_column
                        if pollutant == "NH3"
                        else f"{pollutant} Damages (2050) ({version} EFs) ($2011)",
                    ]
                )
                for pollutant in pollutants
            }
            for version in EF_VERSIONS
        }
        for state in STATES
    }


def calculate_relative_changes(
    reference: dict[str, dict[str, dict[str, float]]],
    scenario: dict[str, dict[str, dict[str, float]]],
    ef_version: str,
    pollutants: tuple[str, ...],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    contributions = []
    net_changes = []
    for state in STATES:
        baseline_total = sum(reference[state][ef_version].values())
        if baseline_total == 0:
            raise ValueError(f"Total Reference damages are zero for {state}.")

        state_contributions = []
        for pollutant in pollutants:
            percent = (
                scenario[state][ef_version][pollutant]
                - reference[state][ef_version][pollutant]
            ) / baseline_total * 100
            state_contributions.append(percent)
            contributions.append(
                {
                    "State": state,
                    "Pollutant": pollutant,
                    "Change (% of Reference total)": percent,
                }
            )
        net_changes.append(
            {
                "State": state,
                "Net change (% of Reference total)": sum(state_contributions),
            }
        )

    return pd.DataFrame(contributions), pd.DataFrame(net_changes)


def plot_relative_damages(
    contributions: pd.DataFrame,
    s5_net_changes: pd.DataFrame,
    s6_net_changes: pd.DataFrame,
    ef_version: str,
    pollutants: tuple[str, ...],
    nh3_option: str,
    output_path: Path,
) -> None:
    pollutant_colors = {
        "SO2": "#4E79A7",
        "NOx": "#F28E2B",
        "PM2.5": "#59A14F",
        "NH3": "#B07AA1",
    }
    positions = {state: index * 1.4 for index, state in enumerate(STATES)}

    fig, ax = plt.subplots(figsize=(11, 7))
    plotted_values = [0.0]
    for state in STATES:
        bar_position = positions[state] - 0.2
        s6_position = bar_position
        positive_bottom = 0.0
        negative_bottom = 0.0
        for pollutant in pollutants:
            value = contributions.loc[
                (contributions["State"] == state)
                & (contributions["Pollutant"] == pollutant),
                "Change (% of Reference total)",
            ].item()
            bottom = positive_bottom if value >= 0 else negative_bottom
            ax.bar(
                bar_position,
                value,
                0.5,
                bottom=bottom,
                color=pollutant_colors[pollutant],
            )
            if value >= 0:
                positive_bottom += value
            else:
                negative_bottom += value
        plotted_values.extend((positive_bottom, negative_bottom))

        s5_net_value = s5_net_changes.loc[
            s5_net_changes["State"] == state,
            "Net change (% of Reference total)",
        ].item()
        s6_net_value = s6_net_changes.loc[
            s6_net_changes["State"] == state,
            "Net change (% of Reference total)",
        ].item()
        ax.scatter(
            [bar_position],
            [s5_net_value],
            marker="D",
            color="#222222",
            s=28,
            zorder=5,
        )
        ax.annotate(
            f"S5 {s5_net_value:+.0f}%",
            (bar_position, s5_net_value),
            xytext=(-5, 0),
            textcoords="offset points",
            ha="right",
            va="center",
            fontsize=8,
        )
        ax.scatter(
            [s6_position],
            [s6_net_value],
            marker="D",
            facecolors="white",
            edgecolors="#D55E00",
            linewidths=1.5,
            s=34,
            zorder=5,
        )
        ax.annotate(
            f"S6 {s6_net_value:+.0f}%",
            (s6_position, s6_net_value),
            xytext=(5, 0),
            textcoords="offset points",
            ha="left",
            va="center",
            fontsize=8,
            color="#A33F00",
        )
        plotted_values.extend((s5_net_value, s6_net_value))

    y_min = min(plotted_values)
    y_max = max(plotted_values)
    lower_padding = max(abs(y_min) * 0.12, 10)
    upper_padding = max(abs(y_max) * 0.12, 10)
    ax.set_ylim(
        min(0, y_min) - lower_padding,
        max(0, y_max) + upper_padding,
    )
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_xticks(list(positions.values()), [STATE_LABELS[state] for state in STATES])
    ax.set_xlim(-0.7, positions[STATES[-1]] + 0.9)
    ax.set_ylabel("Pollutant contribution (% of total Reference damages)")
    ax.set_xlabel("State")
    legend_handles = [
        Patch(
            facecolor=pollutant_colors[pollutant],
            label=f"NH3 ({NH3_CASE})" if pollutant == "NH3" else pollutant,
        )
        for pollutant in pollutants
    ]
    legend_handles.extend(
        [
            Line2D(
                [0],
                [0],
                marker="D",
                color="none",
                markerfacecolor="#222222",
                markeredgecolor="#222222",
                markersize=5,
                label="NZ2050 net change",
            ),
            Line2D(
                [0],
                [0],
                marker="D",
                color="none",
                markerfacecolor="white",
                markeredgecolor="#D55E00",
                markersize=5,
                label="NZ2050, High CDR Cost net change",
            ),
        ]
    )
    ax.legend(
        handles=legend_handles,
        title="Pollutant / EF case",
        ncol=2,
        loc="upper right",
    )
    ax.grid(axis="y", color="#DDDDDD", linewidth=0.7)
    fig.suptitle(
        "NonCO2 Damage Relative Changes in NZ2050 Scenario\n"
        f"(2050, {ef_version.title()} CCS EFs, Low Stack, "
        f"{nh3_option} NH3)"
    )
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Plot relative changes in nonCO2 damages for ME, MI, and TX in 2050."
        )
    )
    parser.add_argument(
        "--ef-version",
        choices=EF_VERSIONS,
        required=True,
        help="CCS emission-factor case to plot.",
    )
    parser.add_argument(
        "--nh3",
        choices=NH3_OPTIONS,
        default="with",
        help="Include or exclude NH3 damages (default: with).",
    )
    args = parser.parse_args()

    analysis_dir = Path(__file__).resolve().parent
    pollutants = (
        POLLUTANTS_WITH_NH3 if args.nh3 == "with" else POLLUTANTS_WITHOUT_NH3
    )
    reference = load_state_damages(analysis_dir, "Reference", pollutants)
    s5 = load_state_damages(analysis_dir, "NZ", pollutants)
    s6 = load_state_damages(analysis_dir, "NZLowCCS", pollutants)
    contributions, s5_net_changes = calculate_relative_changes(
        reference, s5, args.ef_version, pollutants
    )
    _, s6_net_changes = calculate_relative_changes(
        reference, s6, args.ef_version, pollutants
    )
    output_path = (
        analysis_dir
        / "output"
        / f"damages_relative_change_by_pollutant_S5_2050_{'_'.join(STATES)}_"
        f"{args.ef_version}_ccs_efs_{GAS_STACK_HEIGHT}_gas_stack_"
        f"{args.nh3}_nh3.png"
    )
    plot_relative_damages(
        contributions,
        s5_net_changes,
        s6_net_changes,
        args.ef_version,
        pollutants,
        args.nh3,
        output_path,
    )
    print(f"Saved plot to {output_path}")
    for scenario_code, net_changes in (("NZ", s5_net_changes), ("NZLowCCS", s6_net_changes)):
        for _, row in net_changes.iterrows():
            print(
                f"{row['State']} {scenario_code} {args.ef_version} EFs: "
                f"{row['Net change (% of Reference total)']:+.1f}% net change "
                "versus total Reference damages"
            )


if __name__ == "__main__":
    main()
