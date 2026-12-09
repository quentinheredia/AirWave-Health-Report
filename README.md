# AirWave Health Report

A Python tool that pulls access point status from an Aruba AirWave server, flags APs that are down or degraded, and writes a health report plus a tidy dataset ready for Power BI.

> **Status:** Planned. Nothing is built yet.

## Planned scope

- Read-only collection from the AirWave API, reached directly or through an SSH jump host
- A mock AirWave server with sample data, so the tool runs and is tested without real infrastructure
- Checks for down APs, flapping, high client counts, outdated firmware and missing controller associations
- Output as CSV/Parquet for dashboards, plus a one-page HTML summary
- Config from YAML; credentials only from environment variables or a secrets file outside the repo
- Tests for the parsers and checks, run in GitHub Actions against the mock server

## Note

This is an independent, from-scratch project built against public Aruba documentation and synthetic data. It contains no code, data, hostnames or configuration from any employer.
