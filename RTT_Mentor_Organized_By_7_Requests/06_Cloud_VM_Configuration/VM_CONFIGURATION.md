# VM configuration and provenance

| Field | Amazon Web Services | Microsoft Azure | Google Cloud |
|---|---|---|---|
| VM display name | `aws-vm-thesis` | `azure-vm-thesis` | `gcp-vm-thesis` |
| Provider product | EC2 | Azure Virtual Machines | Compute Engine |
| Region | `eu-central-1` (Frankfurt) | `Germany West Central` | `europe-west3` (Frankfurt) |
| Zone | `eu-central-1b` | None | `europe-west3-a` |
| Instance type | `t3.micro` | `Standard_D2ls_v7` (2 vCPU / 4 GiB) | `e2-micro`|
| OS image | Ubuntu Server 24.04 LTS | Ubuntu 24.04 LTS | Ubuntu minimal 24.04 LTS |
| Boot disk | 8 GiB gp3 EBS | Standard_LRS | Persistent boot disk |
| Network | Default VPC/subnet; public IPv4 | VNet `azure-rtt-vnet`, default subnet; public IPv4 | Default VPC/subnet; Premium network tier; public ephemeral IPv4 |
| ICMP policy | SG ingress IPv4 ICMP Echo Request/All ICMP allowed during test | NSG ICMPv4 ingress `Allow-ICMPv4` priority 310 | VPC firewall rule `allow-icmp-rtt` target tag `rtt-test`, IPv4 ICMP allowed |
| Destination IPs in logs | `52.59.7.13`, `63.180.13.147` | `20.79.32.160` | `34.159.149.91`, `35.246.140.128` |

IP reassignment can occur on stop/start.