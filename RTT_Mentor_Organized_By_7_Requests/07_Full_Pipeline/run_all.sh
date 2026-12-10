#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

read -r -a PYTHON_CMD <<< "${PYTHON:-python3}"

"${PYTHON_CMD[@]}" 02_Normalized_Data/parse_logs.py
"${PYTHON_CMD[@]}" 03_Summary_Tables/summarize.py
"${PYTHON_CMD[@]}" 04_Figures/plot_figures.py
"${PYTHON_CMD[@]}" 07_Full_Pipeline/verify.py
printf '\nPASS: Rebuilt all normalized CSVs, Tables 6/7 and Figures 4/5/6.\n'
