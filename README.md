# ChienZhangENE449FinalPaper

Replication package for the ENE 449 final paper analyzing U.S. power-sector air-quality health damages under net-zero pathways (GCAM-USA + InMAP/ISRM) and post-capture NH₃ / emission-factor sensitivity.

## Repository Structure

```
ChienZhangENE449FinalPaper/
├── README.md
├── reproduce.sh             # End-to-end reproduction script (tables + figures)
├── requirements-reproduce.txt
├── requirements-gcam-pipeline.txt
├── data/
│   ├── inputs/              # Emission factor tables, ISRM marginal values, plant locations, Census shapefiles
│   └── gcam_outputs/        # Pre-computed Reference, NZ, and NZLowCCS outputs and CO2 trajectories
├── src/
│   ├── sensitivity/         # Python scripts computing paper sensitivity tables (2050, 48 states)
│   ├── figures/             # MATLAB scripts generating Figures P1–P6 (+ pipeline.gv)
│   ├── gcam_pipeline/       # Optional upstream GCAM-USA & ISRM data pipeline
│   └── exploratory/         # Supporting diagnostic and state case-study plotting scripts
└── results/
    ├── tables/              # Generated CSV tables and markdown verification summaries
    └── figures/             # Generated 300 DPI PNG figures (P1–P6) and figure text notes
```

## Requirements and installation

- **Tables (`src/sensitivity/`)**: Python 3.10+ with `numpy` and `pandas`.
- **Figures (`src/figures/`)**: MATLAB (tested on R2023b; standard toolboxes only — shapefiles are parsed directly).
- **Upstream GCAM pipeline (`src/gcam_pipeline/`, optional)**: Not required to reproduce paper results; `data/gcam_outputs/` already contains processed plant- and state-level outputs. Running the complete pipeline requires `gcamreader`, `geopandas`, and `shapely`.

### Reproduce Figures
Create and activate a virtual environment, then install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-reproduce.txt
./reproduce.sh
```
This runs the two Python sensitivity scripts followed by all six MATLAB figure scripts, populating `results/tables/` and `results/figures/`.
The Python environment must be active or selected with `PYTHON_BIN`; MATLAB must be on `PATH` or selected with `MATLAB_BIN`.

### Step-by-Step Execution

1. **Compute sensitivity tables:**
   ```bash
   python3 src/sensitivity/compute_paper_sensitivity.py
   python3 src/sensitivity/compute_range_weighted_sensitivity.py
   ```
   *(Run `compute_paper_sensitivity.py` first; `compute_range_weighted_sensitivity.py` cross-checks against its outputs.)*

2. **Generate paper figures (MATLAB):**
   ```matlab
   addpath('src/figures');
   make_p1_sensitivity_koornneef_cesar1
   make_p2_nh3_beccs_hotspot_map
   make_p3_top5_states_generation_stacks
   make_p4_range_weighted_sensitivity
   make_p5_old_efs_trajectory
   make_p6_damage_comparison
   ```

## Optional GCAM/ISRM pipeline

Optionally, regenerate the data derived from GCAM-USA runs with the GCAM database pipeline:
```bash
python -m pip install -r requirements-gcam-pipeline.txt
```

Run the following from the project root. Run Reference, NZ, and NZLowCCS into the same GCAM database. `GCAM_DB_DIR` points to its `output` directory, which must contain both the database and `queries/`; `GCAM_DB_NAME` is the database name and has no default. Inputs and outputs use `data/inputs/` and `data/gcam_outputs/`.

Set these five variables to the database location/name and the exact scenario identifiers shown in that database:

```bash
export GCAM_DB_DIR="/path/to/gcam/output"
export GCAM_DB_NAME="your database name"
export GCAM_REFERENCE_NAME="exact Reference scenario identifier"
export GCAM_NZ_NAME="exact NZ scenario identifier"
export GCAM_NZLOWCCS_NAME="exact NZLowCCS scenario identifier"
./src/gcam_pipeline/run_pipeline.sh
```
For instance, `GCAM_DB_NAME` might be `database_basexdb_your_chosen_name` and `GCAM_REFERENCE_NAME` is the fully qualified scenario name, something like `GCAM-usa_ref +timestamp`.

The pipeline runs generation queries, aggregates generation and damages, prepares plant-level files, and writes the P5 CO2 trajectory. It requires the GCAM database and query files locally; it does not install GCAM itself.

## Figure & Output Mapping

| Output | Script | Key Inputs |
|---|---|---|
| `results/tables/national_sensitivity_2050.csv`, `state_sensitivity_factors_2050.csv`, `plant_nh3_beccs_mcneil_median_2050.csv`, `top5_states_generation_stacks_2050.csv`, `koornneef_high_minus_low_2050.csv` | `src/sensitivity/compute_paper_sensitivity.py` | `data/inputs/marginal_values.csv`, `data/gcam_outputs/emissions_and_damages_by_plant_NZ_*.csv`, `aggregated_damages_by_state_and_tech_*.csv`, `aggregated_elec_gen_by_state_NZ.csv` |
| `results/tables/range_weighted_sensitivity_national_2050.csv`, `range_weighted_sensitivity_by_state_2050.csv` | `src/sensitivity/compute_range_weighted_sensitivity.py` | `data/inputs/marginal_values.csv`, `data/gcam_outputs/emissions_and_damages_by_plant_NZ_low_gas_stack.csv` |
| `results/figures/P1_sensitivity_koornneef_cesar1_core.png` | `src/figures/make_p1_sensitivity_koornneef_cesar1.m` | `national_sensitivity_2050.csv`, `range_weighted_sensitivity_national_2050.csv` |
| `results/figures/P2_nh3_beccs_hotspot_map_core.png` | `src/figures/make_p2_nh3_beccs_hotspot_map.m` | `plant_nh3_beccs_mcneil_median_2050.csv`, `state_sensitivity_factors_2050.csv`, Census state/county `.zip` shapefiles |
| `results/figures/P3_top5_states_generation_stacks_core.png` | `src/figures/make_p3_top5_states_generation_stacks.m` | `top5_states_generation_stacks_2050.csv`, `state_sensitivity_factors_2050.csv` |
| `results/figures/P4_range_weighted_sensitivity_core.png` | `src/figures/make_p4_range_weighted_sensitivity.m` | `range_weighted_sensitivity_national_2050.csv` |
| `results/figures/P5_old_efs_trajectory_core.png` (+ `results/tables/P5_old_efs_trajectory_2021_2050.csv`) | `src/figures/make_p5_old_efs_trajectory.m` | `data/gcam_outputs/aggregated_damages_by_state_and_tech_{Reference,NZ,NZLowCCS}_low_gas_stack.csv`, `P5_co2_emissions_trajectory_2021_2050.csv` |
| `results/figures/P6_damage_comparison_core.png` (+ `results/tables/P6_damage_trajectories_2021_2050.csv`, `P6_2050_pollutant_waterfall.csv`) | `src/figures/make_p6_damage_comparison.m` | `data/gcam_outputs/figure_data/state_tech_damages_{Reference,NZ,NZLowCCS}_low_gas_stack.csv`, `aggregated_damages_by_state_and_tech_{NZ,NZLowCCS}_low_gas_stack.csv` |
| Pipeline architecture diagram source | `src/figures/pipeline.gv` | Graphviz `.gv` source |
