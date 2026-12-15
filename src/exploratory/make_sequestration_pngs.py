from pathlib import Path

import gcam_utilities
import matplotlib.pyplot as plt
import pandas as pd

if __name__ == "__main__":
    conn = gcam_utilities.get_db_connection()
    output_dir = Path(__file__).resolve().parents[2] / "results" / "figures"
    output_dir.mkdir(parents=True, exist_ok=True)
    # print(conn.listScenariosInDB())
    df = gcam_utilities.get_query_df(conn, "CO2 sequestration by tech", scenarios=gcam_utilities.get_scenario_id("S5"), regions=gcam_utilities.STATES_GROUP, print_df_info=True)
    df = df[df['Year'] == 2050]
    # take out only DAC from this and aggregate dac into one category
    df = df[df['subsector'] == "dac"]
    df = df.groupby(['region'])['value'].sum().reset_index()
    # rename "value" to "DAC"
    df = df.rename(columns={"value": "DAC"})
    print(df)
    #now, get fossil/biomass CCS
    elec_df = gcam_utilities.get_query_df(conn, "CO2 sequestration by base load generation tech", scenarios=gcam_utilities.get_scenario_id("S5"), regions=gcam_utilities.STATES_GROUP, print_df_info=True)
    elec_df = elec_df[elec_df['Year'] == 2050]

    for (fuel, tech) in gcam_utilities.SECTOR_TECH_COMBOS:
        if fuel == "Gas":
            q_tech = "" # all gas here is NGCC
        elif fuel == "Coal" and tech == "PC":
            q_tech = "conv"
        else:
            q_tech = tech
        temp_df = elec_df[(elec_df['subsector'].str.lower() == fuel.lower())]
        # check if tech is in the string for technology
        temp_df = temp_df[temp_df['technology'].str.contains(q_tech, case=False)]
        temp_df = temp_df.groupby(['region'])['value'].sum().reset_index()
        print(f"Fuel: {fuel}, Tech: {tech}, Rows: {len(temp_df)}")
        print(temp_df)
        # combine into df
        df = df.merge(temp_df, on='region', how='left', suffixes=('', f'_{fuel}_{tech}'))
        df = df.rename(columns={"value": f"{fuel} {tech}"})
    
    # make stacked % chart of sequestration by technology for each state
    df = df.set_index('region')
    df_percent = df.div(df.sum(axis=1), axis=0)
    df_percent.plot(kind='bar', stacked=True, figsize=(10, 6))
    plt.title("CO2 Sequestration by Technology in 2050 (stacked %)")
    plt.ylabel("Percentage of Total Sequestration")
    plt.xlabel("State")
    plt.legend(title="Technology", bbox_to_anchor=(1.05, 1), loc='upper left')
    plt.tight_layout()
    plt.savefig(output_dir / "sequestration_by_tech_2050.png")
    plt.close()


    # now, remove dac and aggregate to fuel type
    df = df.drop(columns=['DAC'])
    df = df.groupby(df.columns.str.split(' ').str[0], axis=1).sum()
    df_percent = df.div(df.sum(axis=1), axis=0)
    df_percent.plot(kind='bar', stacked=True, figsize=(10, 6))
    plt.title("CO2 Sequestration by Fuel Type in 2050 (stacked %)")
    plt.ylabel("Percentage of Total Sequestration")
    plt.xlabel("State")
    plt.legend(title="Fuel Type", bbox_to_anchor=(1.05, 1), loc='upper left')
    plt.tight_layout()
    plt.savefig(output_dir / "sequestration_by_fuel_2050.png")
    plt.close()
