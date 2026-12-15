import gcam_utilities
import pandas as pd

if __name__ == "__main__":
    input_dir = gcam_utilities.INPUT_DIR
    gdf = gcam_utilities.get_grid_gdf()
    df = pd.read_csv(input_dir / "plant_locs.csv")
    output_df = pd.DataFrame(columns=['Generator file sequence number', 'Plant Latitude', 'Plant Longitude', 'ISRM cell ID'])
    num_plants = len(df)
    for row in df.itertuples():
        # find the closest grid cell to the plant location
        lat, lon = df.at[row.Index, 'Plant Latitude'], df.at[row.Index, 'Plant Longitude']
        name = df.at[row.Index, 'Generator file sequence number']
        try:
            cell_id = gcam_utilities.locate_grid(lat, lon, name, gdf)
        except Exception as e:
            print(f"Error occurred while processing row {row.Index}: {e}")
            cell_id = None
        new_row = {
            'Generator file sequence number': name,
            'Plant Latitude': lat,
            'Plant Longitude': lon,
            'ISRM cell ID': cell_id
        }
        output_df = pd.concat([output_df, pd.DataFrame([new_row])], ignore_index=True)
        if row.Index % 100 == 0:
            print(f"Processed {row.Index}/{num_plants} plants")
    output_df.to_csv(input_dir / "plant_locs_with_cell_id.csv", index=False)