#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$REPO_ROOT"

PYTHON_BIN="${PYTHON_BIN:-python3}"

echo "[1/2] Computing sensitivity and spatial exposure tables..."
"$PYTHON_BIN" src/sensitivity/compute_paper_sensitivity.py
"$PYTHON_BIN" src/sensitivity/compute_range_weighted_sensitivity.py

MATLAB_BIN="${MATLAB_BIN:-}"
if [ -z "$MATLAB_BIN" ]; then
    if command -v matlab >/dev/null 2>&1; then
        MATLAB_BIN="matlab"
    elif [ -x "/Applications/MATLAB_R2023b.app/bin/matlab" ]; then
        MATLAB_BIN="/Applications/MATLAB_R2023b.app/bin/matlab"
    else
        echo "ERROR: MATLAB not found on PATH or at /Applications/MATLAB_R2023b.app/bin/matlab." >&2
        echo "Set MATLAB_BIN=/path/to/matlab and re-run to regenerate figures." >&2
        exit 1
    fi
fi

echo "[2/2] Generating figures P1-P6 via MATLAB ($MATLAB_BIN)..."
"$MATLAB_BIN" -batch "addpath('$REPO_ROOT/src/figures'); \
    make_p1_sensitivity_koornneef_cesar1; \
    make_p2_nh3_beccs_hotspot_map; \
    make_p3_top5_states_generation_stacks; \
    make_p4_range_weighted_sensitivity; \
    make_p5_old_efs_trajectory; \
    make_p6_damage_comparison;"

echo "Done. Tables in results/tables/ and figures in results/figures/."
