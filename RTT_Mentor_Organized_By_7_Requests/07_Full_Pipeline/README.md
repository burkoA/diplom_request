# Complete reproducibility pipeline

This version adds a run-level supplementary analysis and four descriptive
ECDF/CCDF graphics without changing original raw TXT logs.

## Windows CMD

```cmd
py -3.13 -m pip install -r 07_Full_Pipeline\requirements.txt
07_Full_Pipeline\run_all.cmd
```

`run_all.cmd` uses `py -3` to select the installed default Python 3
interpreter. Check its packages with `py -3 -m pip list` if necessary.

## Linux or Git Bash

```bash
python3 -m pip install -r 07_Full_Pipeline/requirements.txt
bash 07_Full_Pipeline/run_all.sh
```

The pipeline performs parsing, original Tables 6/7, run-level diagnostics,
run-cluster bootstrap CIs, original Figures 4/5/6, added ECDF/CCDF plots,
then verifies the outputs. All 18 original TXT logs are read-only inputs.

The bootstrap uses a fixed random seed for computational reproducibility;
its scientific limitations are described in
`03_Summary_Tables/METHODS_RUN_LEVEL.md`.
