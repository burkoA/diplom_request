# Master thesis — empirical ICMP RTT reproducibility package

| Mentor request | Folder | Contents |
|---|---|---|
| 1. Original raw data | `01_Raw_Data/` | 18 original TXT logs and `SHA256SUMS.sha256` |
| 2. Normalization | `02_Normalized_Data/` | `parse_logs.py`, packet/event/run CSVs |
| 3. Tables and calculations | `03_Summary_Tables/` | `summarize.py`, Tables 6/7, run-level diagnostics and bootstrap CIs |
| 4. Figures | `04_Figures/` | original three plots, added ECDF/CCDF plots, plotting code |
| 5. Original commands | `05_Experiment_Commands/` | evidence and reconstructed command examples; **no original shell history** |
| 6. Cloud VM information | `06_Cloud_VM_Configuration/` | reported VM settings with provenance limitations |
| 7. Automated pipeline | `07_Full_Pipeline/` | `run_all.sh`, `run_all.cmd`, `verify.py`, requirements |

## Run everything

Windows CMD, after closing any CSV files open in Excel:

```cmd
py -3 -m pip install -r 07_Full_Pipeline\requirements.txt
07_Full_Pipeline\run_all.cmd
```

Linux / macOS:

```bash
python3 -m pip install -r 07_Full_Pipeline/requirements.txt
bash 07_Full_Pipeline/run_all.sh
```

The script starts with the original logs and rebuilds all generated CSVs and
figures. The additional inference uses whole 100-probe runs as the resampling
unit and never asserts that each ping is independent. See
`03_Summary_Tables/METHODS_RUN_LEVEL.md` for definitions and caveats.

**Source data:** 144 runs × 100 requests = 14,400 sent; 14,386 unique replies,
14 missed replies, 18 duplicate responses. There were 20 timeout-message
lines but only 14 final unanswered requests.

**Limitations:** 12 runs per configuration in Warsaw, 6 in Ivano-Frankivsk;
provider measurements are not demonstrated to be paired or spread over
independent days. Original wall-clock timestamps, operator and device metadata
are not recorded in the supplied TXT logs. No new experimental data is created.
