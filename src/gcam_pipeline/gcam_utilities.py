import gcamreader
from pathlib import Path
import pandas as pd
import geopandas as gpd
from shapely.geometry import Point, box

USA_GROUP = ["USA", "AK", "AL", "AR", "AZ", "CA", "CO", "CT", "DC", "DE", "FL",
"GA", "HI", "IA", "ID", "IL", "IN", "KS", "KY", "LA", "MA", "MD", "ME", "MI",
"MN", "MO", "MS", "MT", "NC", "ND", "NE", "NH", "NJ", "NM", "NV", "NY", "OH",
"OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VA", "VT", "WA", "WI", "WV", "WY" ]
STATES_GROUP = [state for state in USA_GROUP if state != "USA" and state != "DC"]  # all regions except USA and DC
USA_SCENARIOS = ["usa_ref", "usa_NZ2050_ROW_BAU", "usa_NZ2050_ROW_BAU_LOW_CDR"]
SCENARIO_CODE_SHORT = {
    "S4": "GCAM-usa_ref 2026-24-11T20:38:11+19:00",
    "S5": "GCAM-usa_NZ2050-ROW_BAU 2026-24-11T22:05:52+19:00",
    "S6": "GCAM-usa_NZ2050-ROW_BAU_LOW_CDR 2026-24-11T23:55:50+19:00"
}
YEARS = [1990, 2005, 2010, 2015, 2021, 2025, 2030, 2035, 2040, 2045, 2050]
SECTOR_TECH_COMBOS = [("Coal", "PC"), ("Coal", "IGCC"), ("Gas", "NGCC"), ("Biomass", "conv"), ("Biomass", "IGCC")]
with open("/scratch/network/mc7656/GCAM/final/analysis/IMAP_CRS.prj") as f:
    ISRM_CRS = f.read()

#update once 9.1 runs are done
def get_db_connection(version = "8.2"):
    gcam_dir = Path(f"/scratch/network/mc7656/GCAM/gcam-core-gcam-v{version}")
    try:
        return gcamreader.LocalDBConn(gcam_dir / "output", "database_basexdb_final")
    except OSError:
        print(f"WARNING: Database failed to initialize at {gcam_dir / 'output' / 'database_basexdb_final'}.")


def get_query_df(conn, query_title, scenarios = None, regions = None, print_df_info=False, version = "8.2", query_file = "Main_queries.xml"):
    # helper method for reading the db
    gcam_dir = Path(f"/scratch/network/mc7656/GCAM/gcam-core-gcam-v{version}")
    query_path = gcam_dir / f"output/queries/{query_file}"
    queries = gcamreader.parse_batch_query(str(query_path))
    filter_matches = [q for q in queries if query_title == q.title]
    if len(filter_matches) == 0:
        raise KeyError(f"No match found for title {query_title}")
    if len(filter_matches) > 1:
        print([q.title for q in filter_matches])
        raise ValueError(f"Too many queries matched.")
    if scenarios is None:
        print("Warning: no scenario specified, gcamreader defaults to the last scenario in the database.")
    df = conn.runQuery(filter_matches[0], scenarios= scenarios, regions=regions)
    if print_df_info:
        for column in df.columns:
            print(f"{column}: {df[column].unique()}")
    return df

def get_ccs_ef_df():
    csv_path = Path(f"/scratch/network/mc7656/GCAM/final/analysis/A53.USA_elec_gen_CCS_EFs_water.csv")
    ef_df = pd.read_csv(str(csv_path))
    # keep only the supplysector, stub.technology, Non.CO2, and NSPS_em_coeff columns
    ef_df = ef_df[['supplysector', 'stub.technology', 'Non.CO2', 'NSPS_em_coeff']]
    return ef_df

def get_non_ccs_ef_df():
    csv_path = Path(f"/scratch/network/mc7656/GCAM/final/analysis/A41.tech_coeff.csv")
    ef_df = pd.read_csv(str(csv_path))
    ef_df = ef_df[ef_df['supplysector'] == 'electricity']
    # keep only the supplysector, stub.technology, Non.CO2, and NSPS_em_coeff columns
    ef_df = ef_df[['stub.technology', 'SO2', "NOx", "CO", "CH4", "N2O", "BC", "OC", "NMVOC"]]
    # rename so2 to SO2_1
    ef_df = ef_df.rename(columns={"SO2": "SO2_1"})
    return ef_df

def get_ef(ccs_ef_df, non_ccs_ef_df, supplysector, technology, pollutant):
    if "coal" not in technology.lower() and "gas" not in technology.lower() and "biomass" not in technology.lower() and "refined liquids" not in technology.lower():
        return 0
    if "ccs" in technology.lower():
        if ccs_ef_df is None:
            raise ValueError(f"ccs_ef_df is None, please provide a valid ccs_ef_df")
        ef = ccs_ef_df[(ccs_ef_df['supplysector'] == supplysector) & (ccs_ef_df['stub.technology'] == technology) & (ccs_ef_df['Non.CO2'] == pollutant)]
        if len(ef) == 0:
            raise ValueError(f"No match found for supplysector {supplysector}, technology {technology}, pollutant {pollutant}")
        if len(ef) > 1:
            raise ValueError(f"Too many matches found for supplysector {supplysector}, technology {technology}, pollutant {pollutant}")
        return ef['NSPS_em_coeff'].values[0]
    else:
        if non_ccs_ef_df is None:
            raise ValueError(f"non_ccs_ef_df is None, please provide a valid non_ccs_ef_df")
        ef = non_ccs_ef_df[non_ccs_ef_df['stub.technology'].apply(lambda x: x in technology)]  # technologies will have an extra parenthetical for cooling type, we need to ignore this
        if len(ef) == 0:
            raise ValueError(f"No match found for technology {technology}")
        if len(ef) > 1:
            raise ValueError(f"Too many matches found for technology {technology}")
        # get the column name for the pollutant
        pollutant_col = pollutant
        if pollutant_col not in ef.columns:
            raise ValueError(f"Pollutant {pollutant} not found in non_ccs_ef_df columns")
        return ef[pollutant_col].values[0]

def get_grid_gdf():
    
    csv_path = Path(f"/scratch/network/mc7656/GCAM/final/analysis/marginal_values.csv")
    grid_df = pd.read_csv(str(csv_path))
    grid_df = grid_df[['cell_ID', 'Location_N', 'Location_S', 'Location_E', 'Location_W']]

    cells = [
        box(w, s, e, n)
        for w, s, e, n in zip(grid_df["Location_W"], grid_df["Location_S"], grid_df["Location_E"], grid_df["Location_N"])
    ]
    grid_gdf = gpd.GeoDataFrame(
        {"cell_ID": grid_df["cell_ID"]}, geometry=cells, crs=ISRM_CRS
    )
    return grid_gdf

def locate_grid(lat, lon, name, grid_gdf):
    pts_gdf = gpd.GeoDataFrame(
        {"name": [name]},
        geometry=[Point(lon, lat)],  # (Longitude, Latitude)
        crs="EPSG:4326",
    ).to_crs(ISRM_CRS)

    matched = gpd.sjoin(pts_gdf, grid_gdf, how="left", predicate="within")
    cell_id = matched["cell_ID"].iloc[0]
    if pd.isna(cell_id):
        raise ValueError(f"No grid cell found for {name} at latitude {lat}, longitude {lon}")
    # print(matched[["name", "cell_ID"]])
    return cell_id

def print_scenario_names(conn):
    for scenario in conn.listScenariosInDB().itertuples():
        print(scenario)