# 7. Automated end-to-end reproduction

**Request #7:** generate the analysis outputs from the raw measurement logs.

## Files

- `run_all.sh` — Bash/Linux/macOS/Git Bash pipeline: parser → statistics/tables → plots → independent verification.
- `run_all.cmd` — equivalent **Windows CMD** pipeline; uses `py -3` for every stage.
- `verify.py` — validates the newly generated files without relying on precomputed thesis/expected CSVs. It checks hashes recorded by the parser, event and packet accounting, independently recalculates statistics, confirms Table 6/7 formatting, and checks that all three PNGs exist and have valid headers.
- `requirements.txt` — Python packages required for `summarize.py` and `plot_figures.py`.

## Windows (Command Prompt)

Open CMD in the **top-level project folder** (the folder containing `01_Raw_Data`). Close any CSV files open in Excel before running.

```cmd
py -3 -m pip install -r 07_Full_Pipeline\requirements.txt
07_Full_Pipeline\run_all.cmd
```

Or run the Python files individually:

```cmd
py -3 02_Normalized_Data\parse_logs.py
py -3 03_Summary_Tables\summarize.py
py -3 04_Figures\plot_figures.py
py -3 07_Full_Pipeline\verify.py
```

## Linux/macOS/Bash

```bash
python3 -m pip install -r 07_Full_Pipeline/requirements.txt
bash 07_Full_Pipeline/run_all.sh
```

Git Bash on Windows with Python 3.13:

```bash
PYTHON='py -3.13' bash 07_Full_Pipeline/run_all.sh
```
