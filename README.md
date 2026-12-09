# AirWave Health Report

A Python tool that pulls access point status from an Aruba AirWave server (directly or via an SSH jump host), flags APs that are down or degraded, and writes a tidy CSV/Parquet dataset, a one-page HTML summary, and a Power BI-style executive dashboard.

## Features

- **Read-only AirWave collector** (`/LOGIN` + `/ap_list.xml`) with optional SSH jump-host tunneling (`pip install .[ssh]`)
- **Mock AirWave server & Clarity-style GUI** with 6 synthetic `CITYPR##WLC` controllers (42 APs total, including a 20-AP HQ site)
- **Health checks** for down APs, flapping, high client counts, outdated firmware, and missing controller associations
- **Outputs:** `ap_health.csv` (plus optional Parquet via `pip install .[parquet]`), `ap_health_summary.html`, and an interactive Power BI-style `powerbi_dashboard.html`
- **Isolated Docker Compose lab** (`airwave`, `jumphost`, `host`) simulating restricted network access and controller-hop commands
- **CI:** `ruff` + `pytest` running in GitHub Actions against the mock server

## Quick Start

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"

# Terminal 1: start mock AirWave server + GUI (http://127.0.0.1:8080/)
.\.venv\Scripts\airwave-mock-server.exe

# Terminal 2: generate reports
$env:AIRWAVE_USERNAME = "demo"
$env:AIRWAVE_PASSWORD = "demo"
.\.venv\Scripts\airwave-health-report.exe --config config.example.yaml
```

See [COMMANDS.md](COMMANDS.md) for Docker Compose, jump-host, and test commands.

## Note

This is an independent, from-scratch project built against public Aruba documentation and synthetic data. It contains no code, data, hostnames, or configuration from any employer.
