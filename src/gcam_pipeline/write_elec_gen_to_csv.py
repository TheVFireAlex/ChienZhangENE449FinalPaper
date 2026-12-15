import gcam_utilities
import pandas as pd
import sys

def get_elec_gen_by_state(scenario):
    conn = gcam_utilities.get_db_connection(version="8.2")
    df = gcam_utilities.get_query_df(conn, "elec gen by tech, state generation sectors v2", scenarios=scenario, regions=gcam_utilities.STATES_GROUP, print_df_info=False, version="8.2")
    return df

def classify_tech_types(df):
#     =IFS(
#   ISNUMBER(SEARCH("conv pul", G2)), "PC",
#   ISNUMBER(SEARCH("conv", G2)), "conv",
#   ISNUMBER(SEARCH("IGCC", G2)), "IGCC",
#   ISNUMBER(SEARCH("gas (CC", G2)), "NGCC",
#   ISNUMBER(SEARCH("gas (steam", G2)), "NA - gas (ST)",
#   OR(E2="solar", E2="wind", E2="hydro"), "NA - renewable",
#   E2="refined liquids", "NA - refined liquids",
#   E2="nuclear", "NA - nuclear", E2="geothermal", "NA - geothermal",
#   ISNUMBER(SEARCH("refined liquids", G2)), "NA - oil",
#   TRUE, "failed"
# )

    for row in df.itertuples():
        if "conv pul" in row.technology.lower():
            df.at[row.Index, 'Tech Type'] = "PC"
        elif "conv" in row.technology.lower():
            df.at[row.Index, 'Tech Type'] = "conv"
        elif "igcc" in row.technology.lower():
            df.at[row.Index, 'Tech Type'] = "IGCC"
        elif "gas (cc" in row.technology.lower():
            df.at[row.Index, 'Tech Type'] = "NGCC"
        elif "gas (steam" in row.technology.lower():
            df.at[row.Index, 'Tech Type'] = "NA - gas (ST)"
        elif row.subsector.lower() in ["solar", "wind", "hydro"]:
            df.at[row.Index, 'Tech Type'] = "NA - renewable"
        elif row.subsector.lower() == "refined liquids":
            df.at[row.Index, 'Tech Type'] = "NA - refined liquids"
        elif row.subsector.lower() == "nuclear":
            df.at[row.Index, 'Tech Type'] = "NA - nuclear"
        elif row.subsector.lower() == "geothermal":
            df.at[row.Index, 'Tech Type'] = "NA - geothermal"
        elif "refined liquids" in row.technology.lower():
            df.at[row.Index, 'Tech Type'] = "NA - oil"
        else:
            df.at[row.Index, 'Tech Type'] = "failed"
        df.at[row.Index, 'CCS'] = True if "ccs" in row.technology.lower() else False


if __name__ == "__main__":
    # scenario name
    if len(sys.argv) != 2:
        print("Usage: python script.py <scenario_name>")
        sys.exit(1)
    scenario_name = gcam_utilities.SCENARIO_CODE_SHORT.get(sys.argv[1], "Unknown scenario")
    if scenario_name == "Unknown scenario":
        print(f"Error: Unknown scenario '{sys.argv[1]}'. Please provide a valid scenario name.")
        sys.exit(1)

    df = get_elec_gen_by_state(scenario_name)
    classify_tech_types(df)
    df.to_csv(f"output/elec_gen_by_state_{sys.argv[1]}.csv", index=False)
    