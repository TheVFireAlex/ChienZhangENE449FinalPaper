import gcamreader
from pathlib import Path
import os
import pandas as pd
import geopandas as gpd
from shapely.geometry import Point, box

USA_GROUP = ["USA", "AK", "AL", "AR", "AZ", "CA", "CO", "CT", "DC", "DE", "FL",
"GA", "HI", "IA", "ID", "IL", "IN", "KS", "KY", "LA", "MA", "MD", "ME", "MI",
"MN", "MO", "MS", "MT", "NC", "ND", "NE", "NH", "NJ", "NM", "NV", "NY", "OH",
"OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VA", "VT", "WA", "WI", "WV", "WY" ]
STATES_GROUP = [state for state in USA_GROUP if state != "USA" and state != "DC"]  # all regions except USA and DC
YEARS = [1990, 2005, 2010, 2015, 2021, 2025, 2030, 2035, 2040, 2045, 2050]
SECTOR_TECH_COMBOS = [("Coal", "PC"), ("Coal", "IGCC"), ("Gas", "NGCC"), ("Biomass", "conv"), ("Biomass", "IGCC")]

INPUT_DIR = Path("data/inputs")
ISRM_CRS_FILE = INPUT_DIR / "IMAP_CRS.prj"
with ISRM_CRS_FILE.open() as f:
    ISRM_CRS = f.read()

def get_scenario_id(scenario_name):
    env_var = f"GCAM_{scenario_name.upper()}_NAME"
    scenario_id = os.environ.get(env_var)
    if not scenario_id:
        raise RuntimeError(
            f"Set {env_var} to the exact scenario name in the GCAM database."
        )
    return scenario_id

def get_db_connection():
    db_dir = os.environ.get("GCAM_DB_DIR")
    if not db_dir:
        raise RuntimeError("Set GCAM_DB_DIR to the GCAM output directory.")
    db_path = Path(db_dir)
    if not db_path.is_dir():
        raise FileNotFoundError(f"GCAM_DB_DIR does not exist: {db_path}")
    db_name = os.environ.get("GCAM_DB_NAME")
    if not db_name:
        raise RuntimeError("Set GCAM_DB_NAME to the database name within GCAM_DB_DIR.")
    return gcamreader.LocalDBConn(db_path, db_name)

def get_query_df(conn, query_title, scenarios=None, regions=None, print_df_info=False, query_file="Main_queries.xml"):
    db_dir = os.environ.get("GCAM_DB_DIR")
    if not db_dir:
        raise RuntimeError("Set GCAM_DB_DIR to the GCAM output directory.")
    query_dir = Path(db_dir) / "queries"
    query_path = query_dir / query_file
    if not query_path.is_file():
        raise FileNotFoundError(f"GCAM query file does not exist: {query_path}")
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
    csv_path = INPUT_DIR / "A53.USA_elec_gen_CCS_EFs_water.csv"
    ef_df = pd.read_csv(str(csv_path))
    # keep only the supplysector, stub.technology, Non.CO2, and NSPS_em_coeff columns
    ef_df = ef_df[['supplysector', 'stub.technology', 'Non.CO2', 'NSPS_em_coeff']]
    return ef_df

def get_non_ccs_ef_df():
    csv_path = INPUT_DIR / "A41.tech_coeff.csv"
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
    csv_path = INPUT_DIR / "marginal_values.csv"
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