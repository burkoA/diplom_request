#!/usr/bin/env python3
from __future__ import annotations
import csv
from pathlib import Path
from collections import defaultdict
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "02_Normalized_Data/per_packet.csv"
TARGET = ROOT / "04_Figures/Figures"
TARGET.mkdir(parents=True, exist_ok=True)
PROVIDERS = ["AWS", "Azure", "GCP"]
COLORS = {"AWS": "#3565A3", "Azure": "#E59224", "GCP": "#349779"}
CITIES = [("Warsaw", "warsaw", ["Wi-Fi", "4G", "5G"]),
          ("Ivano-Frankivsk", "ivano", ["Wi-Fi", "4G"])]

with SOURCE.open(newline="", encoding="utf-8") as handle:
    rows = list(csv.DictReader(handle))
values = defaultdict(list)
for r in rows:
    values[(r["location"],r["network"],r["provider"])].append(float(r["rtt_ms"]))

for city, slug, networks in CITIES:
    for kind in ("ecdf", "ccdf"):
        fig, axs = plt.subplots(1,len(networks),figsize=(5*len(networks),4.3),sharey=True)
        if len(networks) == 1:
            axs = [axs]
        for ax, network in zip(axs,networks):
            for provider in PROVIDERS:
                x = np.sort(np.asarray(values[(city,network,provider)],dtype=float))
                if not len(x):
                    raise ValueError(f"Missing data for {city}/{network}/{provider}")
                # ECDF = P(RTT <= x); CCDF = P(RTT >= x).
                y = np.arange(1,len(x)+1)/len(x) if kind=="ecdf" else np.arange(len(x),0,-1)/len(x)
                ax.step(x,y,where="post",label=provider,color=COLORS[provider],linewidth=1.6)
            ax.set_xlabel("ICMP RTT (ms)")
            ax.set_title(f"{network}")
            ax.grid(alpha=0.25)
            ax.legend(loc="best",fontsize=9)
            if kind=="ccdf":
                ax.set_xscale("log")
                ax.set_yscale("log")
        axs[0].set_ylabel("P(RTT <= x)" if kind=="ecdf" else "P(RTT >= x)")
        fig.suptitle(f"{city} — {'ECDF' if kind=='ecdf' else 'CCDF'} (descriptive packet distribution)")
        fig.tight_layout()
        out = TARGET / f"fig_{kind}_{slug}.png"
        fig.savefig(out,dpi=180,bbox_inches="tight")
        plt.close(fig)
        print(out.relative_to(ROOT))
