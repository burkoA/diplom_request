#!/usr/bin/env python3
from __future__ import annotations
import csv
from collections import defaultdict
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
INPUT=ROOT/'02_Normalized_Data'; OUT=ROOT/'03_Summary_Tables';OUT.mkdir(exist_ok=True)
PROVIDERS=['AWS','Azure','GCP']; NETWORKS=['Wi-Fi','4G','5G']


def read_rows(path):
    with path.open(newline='',encoding='utf-8') as f:return list(csv.DictReader(f))

def dump(path,fields,rows):
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)

def pct(values,n):return float(np.percentile(values,n,method='linear'))

def main():
    probes=read_rows(INPUT/'per_packet.csv')
    runs=read_rows(INPUT/'run_metadata.csv')
    readings=defaultdict(list)
    run_readings=defaultdict(list)
    for row in probes:
        value=float(row['rtt_ms']);readings[(row['location'],row['network'],row['provider'])].append(value)
        run_readings[row['run_id']].append((int(row['seq']),value))
    by_group=defaultdict(list)
    run_detail=[]
    for r in runs:
        seq_pairs=sorted(run_readings[r['run_id']])
        values=np.asarray([v for _,v in seq_pairs],dtype=float)
        if len(values)!=int(r['received']):raise AssertionError(r['run_id'])
        if not len(values):raise AssertionError(f'No RTT replies in {r["run_id"]}')
        deltas=np.asarray([abs(seq_pairs[i+1][1]-seq_pairs[i][1])
                           for i in range(len(seq_pairs)-1) if seq_pairs[i+1][0]-seq_pairs[i][0]==1], dtype=float)
        v=dict(run_id=r['run_id'],file=r['file'],run_no=r['run_no'],
            location=r['location'],network=r['network'],provider=r['provider'],endpoint=r['endpoint'],
            sent=r['sent'],received=r['received'],lost=r['lost'],loss_pct=100*int(r['lost'])/int(r['sent']),
            duplicates=r['duplicates'],timeout_messages=r['timeout_messages'],
            n_rtt=len(values),min_ms=float(np.min(values)),mean_ms=float(np.mean(values)),
            median_ms=float(np.median(values)),p95_ms=pct(values,95),p99_ms=pct(values,99),
            max_ms=float(np.max(values)),sd_ms=float(np.std(values,ddof=1)),
            pct_rtt_over100=100*float(np.mean(values>100)),
            mean_abs_consec_delta_ms=float(np.mean(deltas)) if len(deltas) else '',
            median_abs_consec_delta_ms=float(np.median(deltas)) if len(deltas) else '')
        run_detail.append(v)
        by_group[(r['location'],r['network'],r['provider'])].append(v)
    groups=[]
    for key in sorted(readings):
        loc,network,provider=key
        a=np.array(readings[key],dtype=float)
        gr=by_group[key]
        sent=sum(int(x['sent']) for x in gr)
        replies=sum(int(x['received']) for x in gr)
        lost=sum(int(x['lost']) for x in gr)
        mean_of_runs=np.array([x['mean_ms'] for x in gr],dtype=float)
        
        diffs=np.array([abs(q[i+1][1]-q[i][1]) for r in runs if (r['location'],r['network'],r['provider'])==key
                        for q in [sorted(run_readings[r['run_id']])]
                        for i in range(len(q)-1) if q[i+1][0]-q[i][0]==1], dtype=float)
        groups.append(dict(location=loc,network=network,provider=provider,
            runs=len(gr),sent=sent,received=replies,lost=lost,loss_pct=100*lost/sent,
            duplicates=sum(int(x['duplicates']) for x in gr),
            median_ms=float(np.median(a)),mean_ms=float(np.mean(a)),p95_ms=pct(a,95),p99_ms=pct(a,99),
            min_ms=float(np.min(a)),max_ms=float(np.max(a)),sd_ms=float(np.std(a,ddof=1)),
            run_mean_median_ms=float(np.median(mean_of_runs)),run_mean_sd_ms=float(np.std(mean_of_runs,ddof=1)),
            pct_rtt_over100=100*float(np.mean(a>100)),
            mean_abs_consec_delta_ms=float(np.mean(diffs)) if len(diffs) else '',
            median_abs_consec_delta_ms=float(np.median(diffs)) if len(diffs) else '',
            max_run_mean_ms=float(max(mean_of_runs))))
    fields=list(groups[0]);dump(OUT/'group_summary.csv',fields,groups)
    dump(OUT/'per_run.csv',list(run_detail[0]),run_detail)
    for location,filename in [('Warsaw','table6_warsaw'),('Ivano-Frankivsk','table7_ivano_frankivsk')]:
        subset=sorted((r for r in groups if r['location']==location),
                      key=lambda x:(NETWORKS.index(x['network']),PROVIDERS.index(x['provider'])))
        table=[dict(Network=r['network'],Cloud=r['provider'],Runs=r['runs'],
                    Mean=f'{r["mean_ms"]:.1f}',Median=f'{r["median_ms"]:.1f}',
                    P95=f'{r["p95_ms"]:.1f}',P99=f'{r["p99_ms"]:.1f}',
                    Loss=f'{r["loss_pct"]:.2f}%',DUP=r['duplicates']) for r in subset]
        cols=['Network','Cloud','Runs','Mean','Median','P95','P99','Loss','DUP']
        dump(OUT/(filename+'.csv'),cols,table)
    print(f'Computed {len(groups)} condition rows and Warsaw (Table 6) / Ivano-Frankivsk (Table 7)')

if __name__=='__main__':main()
