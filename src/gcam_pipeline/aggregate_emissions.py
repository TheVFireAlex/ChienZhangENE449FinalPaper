import gcam_utilities
import argparse
import pandas as pd
from pathlib import Path

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("scenario_name", choices=("Reference", "NZ", "NZLowCCS"))
    parser.add_argument("--output-dir", type=Path, default=Path("output"))
    args = parser.parse_args()

    scenario_name = args.scenario_name
    elec_gen_df = pd.read_csv(args.output_dir / f"elec_gen_by_state_{scenario_name}.csv")

    states = gcam_utilities.STATES_GROUP
    subsectors = elec_gen_df['subsector'].unique()
    tech_types = elec_gen_df['Tech Type'].unique()
    ccs_options = [True, False]
    years = gcam_utilities.YEARS
    group_columns = ['region', 'subsector', 'Tech Type', 'CCS', 'Year']
    output_index = pd.MultiIndex.from_product(
        [states, subsectors, tech_types, ccs_options, years],
        names=group_columns,
    )
    aggregated_df = (
        elec_gen_df.groupby(group_columns, observed=True)['value']
        .sum()
        .reindex(output_index, fill_value=0)
        .reset_index()
        .rename(columns={
            'region': 'State',
            'subsector': 'Subsector',
            'value': 'Generation (EJ)',
        })
    )
    aggregated_df.to_csv(args.output_dir / f"aggregated_elec_gen_by_state_{scenario_name}.csv", index=False)