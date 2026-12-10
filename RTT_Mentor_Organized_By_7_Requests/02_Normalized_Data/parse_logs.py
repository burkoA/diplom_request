#!/usr/bin/env python3
from __future__ import annotations
import csv
import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IN = ROOT / '01_Raw_Data'
OUT = ROOT / '02_Normalized_Data'
OUT.mkdir(exist_ok=True)

PING = re.compile(r'^\s*PING\s+(\d{1,3}(?:\.\d{1,3}){3})\b[^\n]*', re.M | re.I)
MODE = re.compile(r'^\s*(?:GCP\s*)?(WiFi|Wi-Fi|4G|5G)\s*-\s*$', re.M | re.I)
SUMMARY = re.compile(r'^\s*(\d+)\s+packets transmitted,\s*(\d+)\s+(?:packets\s+)?received\b', re.M | re.I)
REPLY = re.compile(r'icmp_seq\s*=\s*(\d+)\b.*?\btime[=<]\s*([0-9]+(?:\.[0-9]+)?)\s*ms\b', re.I)
TIMEOUT = re.compile(r'(?:Request timeout|Request timed out)', re.I)
TIMEOUT_SEQ = re.compile(r'icmp_seq\s*[= ]\s*(\d+)', re.I)


def write_csv(path, rows, columns):
    with path.open('w', newline='', encoding='utf-8') as fh:
        writer = csv.DictWriter(fh, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, '') for k in columns})


def main():
    packets, events, runs = [], [], []
    for path in sorted(IN.glob('*.txt'), key=lambda p:p.name):
        blob = path.read_bytes()
        text = blob.decode('utf-8', errors='replace')
        cloud = 'Azure' if 'Azure' in path.name else 'GCP' if 'GCP' in path.name else 'AWS'
        city = 'Ivano-Frankivsk' if path.name.startswith('Ivano-Frankisvk') else 'Warsaw'
        modes = list(MODE.finditer(text))
        matches = list(PING.finditer(text))
        if not matches:
            raise ValueError(f'No PING runs in {path.name}')
        for i, match in enumerate(matches, start=1):
            end = matches[i].start() if i < len(matches) else len(text)
            chunk = text[match.end():end]
            summaries = list(SUMMARY.finditer(chunk))
            if len(summaries) != 1:
                raise ValueError(f'{path.name} run {i}: expected one transmitted/received summary, found {len(summaries)}')
            sent, summary_received = map(int, summaries[0].groups())
            preceding = [mode for mode in modes if mode.start() < match.start()]
            if not preceding:
                raise ValueError(f'Network mode absent for {path.name} run {i}')
            network = preceding[-1].group(1).upper().replace('WIFI','Wi-Fi')
            endpoint = match.group(1)
            run_id = f'{path.stem}_r{i:02d}'
            seen = set()
            dup_count = 0
            timeout_count = 0
            for j, line in enumerate(chunk.splitlines(), start=1):
                rm = REPLY.search(line)
                if rm:
                    seq, rtt = int(rm.group(1)), float(rm.group(2))
                    is_dup = ('DUP!' in line.upper() or seq in seen)
                    kind = 'duplicate' if is_dup else 'unique_reply'
                    if is_dup:
                        dup_count += 1
                    else:
                        seen.add(seq)
                        packets.append(dict(run_id=run_id,file=path.name,run_no=i,
                            location=city,network=network,provider=cloud,endpoint=endpoint,
                            seq=seq,rtt_ms=rtt))
                    events.append(dict(run_id=run_id,file=path.name,run_no=i,event_line=j,
                        event_type=kind,seq=seq,rtt_ms=rtt,raw_line=line))
                elif TIMEOUT.search(line):
                    timeout_count+=1
                    sm = TIMEOUT_SEQ.search(line)
                    events.append(dict(run_id=run_id,file=path.name,run_no=i,event_line=j,
                        event_type='timeout_message',seq=sm.group(1) if sm else '',rtt_ms='',raw_line=line))
            if len(seen) != summary_received:
                raise ValueError(f'{path.name} run {i}: summary received {summary_received} '
                                 f'but parsed {len(seen)} unique replies')
            if sent != 100:
                raise ValueError(f'{path.name} run {i}: {sent} probes, expected 100 for thesis')
            runs.append(dict(run_id=run_id,file=path.name,run_no=i,location=city,
                network=network,provider=cloud,endpoint=endpoint,sent=sent,
                received=summary_received,lost=sent-summary_received,duplicates=dup_count,
                timeout_messages=timeout_count,raw_sha256=hashlib.sha256(blob).hexdigest()))
    columns_packets=['run_id','file','run_no','location','network','provider','endpoint','seq','rtt_ms']
    columns_events=['run_id','file','run_no','event_line','event_type','seq','rtt_ms','raw_line']
    columns_runs=['run_id','file','run_no','location','network','provider','endpoint','sent','received','lost','duplicates','timeout_messages','raw_sha256']
    write_csv(OUT/'per_packet.csv',packets,columns_packets)
    write_csv(OUT/'per_event.csv',events,columns_events)
    write_csv(OUT/'run_metadata.csv',runs,columns_runs)
    print(f'Parsed {len(runs)} runs, {sum(int(x["sent"]) for x in runs)} sent, '
          f'{len(packets)} unique replies, {sum(x["duplicates"] for x in runs)} duplicates, '
          f'{sum(x["lost"] for x in runs)} non-replies, '
          f'{sum(x["timeout_messages"] for x in runs)} timeout messages')


if __name__ == '__main__':
    main()
