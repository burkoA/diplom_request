**Request #5:** evidence of the original ping commands.

# 5. Experiment commands and procedure

# How the original measurements were obtained: evidence vs reconstruction

## Evidence directly present in the raw files

- 144 PING headers and 144 matching summary lines (100 packets transmitted each).
- The printed cloud endpoint IPv4 address, reply sequence numbers, RTTs, network category labels, and certain timeout/duplicate lines.
- Linux-like and BSD/iOS-like ping output exist.

## Reconstructed shell command

The results are consistent with a `ping` run using a count of 100 probes. The typical command is:

```sh
ping -c 100 <CURRENT_PUBLIC_IPV4>
```

A way to show and capture the output at the same time is:

```sh
ping -c 100 <CURRENT_PUBLIC_IPV4> | tee run_01.txt
```

For subsequent output *appended to the same file*:

```sh
ping -c 100 <CURRENT_PUBLIC_IPV4> | tee -a run_01.txt
```

Please note, IPs were ephemeral and may no longer correspond to those VMs.