#!/usr/bin/env python3
from pathlib import Path
import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
FIG=ROOT/'04_Figures'/'Figures';FIG.mkdir(parents=True,exist_ok=True)
with (ROOT/'03_Summary_Tables'/'group_summary.csv').open(newline='',encoding='utf-8') as f:
    rows={(r['location'],r['network'],r['provider']):r for r in csv.DictReader(f)}
PROVIDERS=['AWS','Azure','GCP']
COLORS=['#2c6e8f','#7084b1','#2c9381']
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})


def comparison(city, networks, filename):
    fig,axes=plt.subplots(1,len(networks),figsize=(14,4.7),layout='constrained')
    axes=np.atleast_1d(axes)
    width=.34
    for ax,net in zip(axes,networks):
        x=np.arange(len(PROVIDERS))
        med=np.array([float(rows[(city,net,p)]['median_ms']) for p in PROVIDERS])
        p95=np.array([float(rows[(city,net,p)]['p95_ms']) for p in PROVIDERS])
        for i,col in enumerate(COLORS):
            ax.bar(x[i]-width/2,med[i],width,color=col,alpha=.96)
            ax.bar(x[i]+width/2,p95[i],width,color=col,alpha=.42)
            ax.text(x[i]-width/2,med[i]+max(p95)*.015,f'{med[i]:.1f}',fontsize=8,ha='center')
            ax.text(x[i]+width/2,p95[i]+max(p95)*.015,f'{p95[i]:.1f}',fontsize=8,ha='center')
        ax.set_xticks(x,PROVIDERS)
        ax.set_ylim(0,max(p95)*1.25)
        ax.set_title(net,fontweight='bold',pad=10)
        ax.grid(axis='y',alpha=.2)
        ax.set_axisbelow(True)
        if ax==axes[0]:ax.set_ylabel('RTT (ms)')
    fig.suptitle(f'Client-to-cloud RTT from {city}: median vs 95th percentile',fontsize=15,fontweight='bold')
    from matplotlib.patches import Patch
    fig.legend(handles=[Patch(facecolor='#637a8b',label='Median',alpha=.95),
                        Patch(facecolor='#637a8b',label='P95',alpha=.4)],
               loc='outside lower center',ncol=2)
    fig.savefig(FIG/filename,dpi=160,bbox_inches='tight')
    plt.close(fig)


def exceedance():
    fig,axes=plt.subplots(1,2,figsize=(13.6,4.7),layout='constrained')
    for ax,city,nets in zip(axes,['Warsaw','Ivano-Frankivsk'],[['Wi-Fi','4G','5G'],['Wi-Fi','4G']]):
        keys=[(n,p) for n in nets for p in PROVIDERS]
        vals=[float(rows[(city,n,p)]['pct_rtt_over100']) for n,p in keys]
        ax.bar(np.arange(len(keys)),vals,color=[COLORS[PROVIDERS.index(p)] for n,p in keys])
        ax.set_xticks(np.arange(len(keys)),[f'{n}\n{p}' for n,p in keys],fontsize=8)
        ax.set_ylabel('Successful RTT observations > 100 ms (%)')
        ax.set_title(city,fontweight='bold')
        ax.grid(axis='y',alpha=.22)
        ax.set_axisbelow(True)
    fig.suptitle('Frequency of high RTT observations (> 100 ms)',fontsize=15,fontweight='bold')
    fig.savefig(FIG/'fig_exceedance.png',dpi=160,bbox_inches='tight')
    plt.close(fig)


comparison('Warsaw',['Wi-Fi','4G','5G'],'fig_warsaw.png')
comparison('Ivano-Frankivsk',['Wi-Fi','4G'],'fig_ivano.png')
exceedance()
print('Generated Figures 4, 5, 6 from 03_Summary_Tables/group_summary.csv')
