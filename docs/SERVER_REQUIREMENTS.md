# Server Requirements

| Tier | CPU | RAM | Disk | Concurrent Apps |
|---|---|---|---|---|
| Development / Evaluation | 2 vCPU | 2 GB | 20 GB SSD | 3–5 |
| Small Production VPS | 4 vCPU | 8 GB | 80 GB NVMe | 10–25 |
| Medium Cluster Node | 8+ vCPU | 16–32 GB | 200+ GB NVMe | 30–80 |

## Operating System
- Linux (Ubuntu 22.04 LTS / 24.04 LTS or Debian 12) with cgroups v2 enabled for Docker CPU/memory/PID quotas.
- Ports `80` and `443` open in firewall (`ufw allow 80,443/tcp`). Do NOT expose internal container ports (`10000–19999`) publicly; route all traffic through Nginx/reverse proxy.
