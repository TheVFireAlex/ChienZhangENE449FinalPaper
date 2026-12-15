#!/usr/bin/env bash
set -euo pipefail

PIPELINE_DIR="src/gcam_pipeline"
INPUT_DIR="data/inputs"
OUTPUT_DIR="data/gcam_outputs"
SCENARIOS=(Reference NZ NZLowCCS)

if [[ -z "${GCAM_DB_DIR:-}" ]]; then
    echo "ERROR: Set GCAM_DB_DIR to the GCAM output directory containing the database and queries/." >&2
    exit 1
fi
if [[ -z "${GCAM_DB_NAME:-}" ]]; then
    echo "ERROR: Set GCAM_DB_NAME to the database name within GCAM_DB_DIR." >&2
    exit 1
fi
if [[ ! -d "$GCAM_DB_DIR" ]]; then
    echo "ERROR: GCAM_DB_DIR does not exist: $GCAM_DB_DIR" >&2
    exit 1
fi
if [[ ! -d "$GCAM_DB_DIR/queries" ]]; then
    echo "ERROR: GCAM_DB_DIR must contain a queries/ directory: $GCAM_DB_DIR" >&2
    exit 1
fi
if [[ ! -f "$INPUT_DIR/IMAP_CRS.prj" ]]; then
    echo "ERROR: Missing projection file: $INPUT_DIR/IMAP_CRS.prj" >&2
    exit 1
fi

mkdir -p "$OUTPUT_DIR"
for scenario in "${SCENARIOS[@]}"; do
    case "$scenario" in
        Reference) scenario_id="${GCAM_REFERENCE_NAME:-}" ;;
        NZ) scenario_id="${GCAM_NZ_NAME:-}" ;;
        NZLowCCS) scenario_id="${GCAM_NZLOWCCS_NAME:-}" ;;
        *)
            echo "ERROR: Unsupported scenario alias '$scenario'; use Reference, NZ, or NZLowCCS." >&2
            exit 1
            ;;
    esac
    if [[ -z "$scenario_id" ]]; then
        case "$scenario" in
            Reference) env_var="GCAM_REFERENCE_NAME" ;;
            NZ) env_var="GCAM_NZ_NAME" ;;
            NZLowCCS) env_var="GCAM_NZLOWCCS_NAME" ;;
        esac
        echo "ERROR: Set $env_var to the exact scenario name in the GCAM database." >&2
        exit 1
    fi
done

for scenario in "${SCENARIOS[@]}"; do
    echo "Processing $scenario..."
    python3 "$PIPELINE_DIR/write_elec_gen_to_csv.py" "$scenario" --output-dir "$OUTPUT_DIR"
    python3 "$PIPELINE_DIR/aggregate_emissions.py" "$scenario" --output-dir "$OUTPUT_DIR"
    python3 "$PIPELINE_DIR/get_emissions_and_damages_by_plant.py" "$scenario" \
        --data-dir "$INPUT_DIR" --output-dir "$OUTPUT_DIR"
    for stack_height in low high; do
        python3 "$PIPELINE_DIR/aggregate_damages_by_state_and_tech.py" \
            "$scenario" "$stack_height" --output-dir "$OUTPUT_DIR"
    done
done

python3 "$PIPELINE_DIR/preprocess_p5_co2_emissions.py" --output-dir "$OUTPUT_DIR"

echo "GCAM pipeline complete. Outputs: $OUTPUT_DIR"
