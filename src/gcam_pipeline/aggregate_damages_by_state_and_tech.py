import gcam_utilities
import pandas as pd
import sys

if __name__ == "__main__":
    # pass scenario name as command line argument
    if len(sys.argv) != 3:
        print("Usage: python script.py <scenario_name> <gas stack height>")
        sys.exit(1)

    scenario_name = sys.argv[1]
    gas_stack_height = sys.argv[2]
    damages_df = pd.read_csv(f"output/emissions_and_damages_by_plant_{scenario_name}_{gas_stack_height}_gas_stack.csv")

    columns = ['State', 'Subsector', 'Tech Type']
    for year in gcam_utilities.YEARS:
        columns.append(f'SO2 Damages ({year}) (old EFs) ($2011)')
        columns.append(f'NOx Damages ({year}) (old EFs) ($2011)')
        columns.append(f'PM2.5 Damages ({year}) (old EFs) ($2011)')
        columns.append(f'NH3 Damages ({year}) (old EFs) ($2011)')
        columns.append(f'SO2 Damages ({year}) (new EFs) ($2011)')
        columns.append(f'NOx Damages ({year}) (new EFs) ($2011)')
        columns.append(f'PM2.5 Damages ({year}) (new EFs) ($2011)')
        columns.append(f'NH3 Damages ({year}) (new EFs) ($2011)')
        columns.append(f'Total Damages ({year}) (old EFs) ($2011)')
        columns.append(f'Total Damages ({year}) (new EFs) ($2011)')

    aggregated_df = pd.DataFrame(columns=columns)
    states = gcam_utilities.STATES_GROUP
    sector_tech_combinations = gcam_utilities.SECTOR_TECH_COMBOS
    num_rows = len(states) * len(sector_tech_combinations)
    print(f"Total number of rows to process: {num_rows}")
    for state in states:
        for subsector, tech_type in sector_tech_combinations:
            computed_values = {
                "State": state,
                "Subsector": subsector,
                "Tech Type": tech_type,
            }
            matching_generators = damages_df[
                        (damages_df['Plant state abbreviation'] == state) &
                        (damages_df['Fuel Category'] == subsector) &
                        (damages_df['Tech Type'] == tech_type)
                    ]
            if len(matching_generators) == 0:
                for year in gcam_utilities.YEARS:
                    for pollutant in ['SO2', 'NOx', 'PM2.5', 'NH3']:
                        computed_values[f"{pollutant} Damages ({year}) (old EFs) ($2011)"] = 0
                        computed_values[f"{pollutant} Damages ({year}) (new EFs) ($2011)"] = 0
                    computed_values[f'Total Damages ({year}) (old EFs) ($2011)'] = 0
                    computed_values[f'Total Damages ({year}) (new EFs) ($2011)'] = 0
                print(f"No matching generators found for state: {state}, subsector: {subsector}, tech_type: {tech_type}. Filling with zeros.")
            else:
                for year in gcam_utilities.YEARS:
                    for pollutant in ['SO2', 'NOx', 'PM2.5', 'NH3']:
                        non_ccs_col = f'{pollutant} Damages (non CCS) {year} ($2011)'
                        old_ef_col = f'{pollutant} Damages (CCS, old EFs) {year} ($2011)'
                        if pollutant == 'NH3':
                            # The new-EF case uses the median amine NH3 estimate.
                            new_ef_col = f'NH3 Damages (CCS, amine_med) {year} ($2011)'
                        else:
                            new_ef_col = f'{pollutant} Damages (CCS, new EFs) {year} ($2011)'
                        total_non_ccs_damages = matching_generators[non_ccs_col].sum()
                        total_ccs_old_damages = matching_generators[old_ef_col].sum()
                        total_ccs_new_damages = matching_generators[new_ef_col].sum()
                        computed_values[f"{pollutant} Damages ({year}) (old EFs) ($2011)"] = total_ccs_old_damages + total_non_ccs_damages
                        computed_values[f"{pollutant} Damages ({year}) (new EFs) ($2011)"] = total_ccs_new_damages + total_non_ccs_damages
                    computed_values[f'Total Damages ({year}) (old EFs) ($2011)'] = sum(computed_values[f"{pollutant} Damages ({year}) (old EFs) ($2011)"] for pollutant in ['SO2', 'NOx', 'PM2.5', 'NH3'])
                    computed_values[f'Total Damages ({year}) (new EFs) ($2011)'] = sum(computed_values[f"{pollutant} Damages ({year}) (new EFs) ($2011)"] for pollutant in ['SO2', 'NOx', 'PM2.5', 'NH3'])
            row = pd.DataFrame([computed_values])
            aggregated_df = pd.concat([aggregated_df, row], ignore_index=True)
            if len(aggregated_df) % 1000 == 0:
                print(f"Processed {len(aggregated_df)}/{num_rows} rows")
    aggregated_df.to_csv(f"output/aggregated_damages_by_state_and_tech_{scenario_name}_{gas_stack_height}_gas_stack.csv", index=False)