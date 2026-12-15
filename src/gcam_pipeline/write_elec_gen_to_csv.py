import gcam_utilities
import argparse
import pandas as pd
from pathlib import Path

def get_elec_gen_by_state(scenario):
    conn = gcam_utilities.get_db_connection()
    df = gcam_utilities.get_query_df(conn, "elec gen by tech, state generation sectors v2", scenarios=scenario, regions=gcam_utilities.STATES_GROUP, print_df_info=False)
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
    parser = argparse.ArgumentParser()
    parser.add_argument("scenario_name", choices=("Reference", "NZ", "NZLowCCS"))
    parser.add_argument("--output-dir", type=Path, default=Path("output"))
    args = parser.parse_args()

    df = get_elec_gen_by_state(gcam_utilities.get_scenario_id(args.scenario_name))
    classify_tech_types(df)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.output_dir / f"elec_gen_by_state_{args.scenario_name}.csv", index=False)
    