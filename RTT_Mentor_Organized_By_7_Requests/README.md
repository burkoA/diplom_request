# Master thesis

| Request | Open this folder | What is there |
|---|---|---|
| **1. Raw data (unmodified)** | `01_Raw_Data/` | 18 original TXT logs + SHA-256 integrity list |
| **2. Normalized data + parser** | `02_Normalized_Data/` | packet/event/run CSV and `parse_logs.py` |
| **3. Table 6/7 CSV + calculations** | `03_Summary_Tables/` | summary CSV, table CSVs, `summarize.py`, expected checks |
| **4. Figures 4/5/6 + source** | `04_Figures/` | original/rebuilt PNG, `plot_figures.py` |
| **5. Experiment commands** | `05_Experiment_Commands/` | |
| **6. VM configuration** | `06_Cloud_VM_Configuration/` | documented settings and observed IPs |
| **7. One-command pipeline** | `07_Full_Pipeline/` | `run_all.sh`, `run_all.cmd`, verifier and dependency list |

## Rebuild and verify from the raw original files

Open a terminal in **this top-level folder** (the folder containing this README), then run:

```bash
python3 -m pip install -r 07_Full_Pipeline/requirements.txt
bash 07_Full_Pipeline/run_all.sh
```

The run regenerates all derived CSVs and three plots.

## Key totals

144 × 100 = **14,400 transmitted ICMP requests**; **14,386** unique replies; **14** non-replies; **18** extra duplicate responses; **20** printed timeout messages.