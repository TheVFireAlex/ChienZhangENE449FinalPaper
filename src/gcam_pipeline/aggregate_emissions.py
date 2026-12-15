import gcam_utilities
import pandas as pd
import sys

if __name__ == "__main__":
    # pass scenario name as command line argument
    if len(sys.argv) != 2:
        print("Usage: python script.py <scenario_name>")
        sys.exit(1)

    scenario_name = sys.argv[1]
    elec_gen_df = pd.read_csv(f"output/elec_gen_by_state_{scenario_name}.csv")

    aggregated_df = pd.DataFrame(columns=['State', 'Subsector', 'Tech Type', 'CCS', 'Year', 'Generation (EJ)'])
    states = gcam_utilities.STATES_GROUP
    subsectors = elec_gen_df['subsector'].unique()
    tech_types = elec_gen_df['Tech Type'].unique()
    ccs_options = [True, False]
    years = gcam_utilities.YEARS
    num_rows = len(states) * len(subsectors) * len(tech_types) * len(ccs_options) * len(years)

    for (state, subsector, tech_type, ccs, year) in pd.MultiIndex.from_product([states, subsectors, tech_types, ccs_options, years]):
        filtered_df = elec_gen_df[
            (elec_gen_df['region'] == state) &
            (elec_gen_df['subsector'] == subsector) &
            (elec_gen_df['Tech Type'] == tech_type) &
            (elec_gen_df['CCS'] == ccs) &
            (elec_gen_df['Year'] == year)
        ]
        total_generation = filtered_df['value'].sum()
        aggregated_df = pd.concat([aggregated_df, pd.DataFrame([{
            'State': state,
            'Subsector': subsector,
            'Tech Type': tech_type,
            'CCS': ccs,
            'Year': year,
            'Generation (EJ)': total_generation
        }])], ignore_index=True)
        if len(aggregated_df) % 1000 == 0:
            print(f"Processed {len(aggregated_df)}/{num_rows} rows")
    aggregated_df.to_csv(f"output/aggregated_elec_gen_by_state_{scenario_name}.csv", index=False)