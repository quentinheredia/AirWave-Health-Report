"""CLI entrypoint for AirWave Health Report."""

from __future__ import annotations

import argparse
from collections.abc import Iterator
from contextlib import contextmanager

from airwave_health_report.checks import evaluate_fleet
from airwave_health_report.collector import fetch_access_points
from airwave_health_report.config import AirWaveConfig, AppConfig, load_config, load_credentials
from airwave_health_report.report import write_reports


@contextmanager
def _maybe_ssh_tunnel(cfg: AppConfig) -> Iterator[AirWaveConfig]:
    """Open an SSH jump-host tunnel if enabled, yielding the effective AirWaveConfig."""
    if not cfg.ssh_jump.enabled:
        yield cfg.airwave
        return

    try:
        from sshtunnel import SSHTunnelForwarder
    except ImportError as exc:
        raise RuntimeError(
            "SSH jump host requires sshtunnel. Install with: pip install .[ssh]"
        ) from exc

    with SSHTunnelForwarder(
        (cfg.ssh_jump.host, cfg.ssh_jump.port),
        ssh_username=cfg.ssh_jump.username,
        remote_bind_address=(cfg.ssh_jump.remote_bind_host, cfg.ssh_jump.remote_bind_port),
    ) as tunnel:
        yield AirWaveConfig(
            base_url=f"https://127.0.0.1:{tunnel.local_bind_port}",
            verify_tls=cfg.airwave.verify_tls,
            timeout_seconds=cfg.airwave.timeout_seconds,
        )


def run_report(config_path: str) -> int:
    """Run collection, health checks, and report generation."""
    cfg = load_config(config_path)
    username, password = load_credentials()

    with _maybe_ssh_tunnel(cfg) as effective_aw:
        aps = fetch_access_points(effective_aw, username, password)

    results = evaluate_fleet(aps, cfg.checks)
    written = write_reports(results, cfg.output.directory, cfg.output.formats)

    down_count = sum(1 for r in results if r.status == "down")
    degraded_count = sum(1 for r in results if r.status == "degraded")
    print(
        f"Evaluated {len(results)} APs "
        f"(down={down_count}, degraded={degraded_count}, "
        f"healthy={len(results) - down_count - degraded_count})."
    )
    for path in written:
        print(f"Wrote {path}")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Aruba AirWave AP health report.")
    parser.add_argument(
        "--config",
        default="config.example.yaml",
        help="Path to YAML configuration file (default: config.example.yaml)",
    )
    args = parser.parse_args()
    raise SystemExit(run_report(args.config))


if __name__ == "__main__":
    main()
