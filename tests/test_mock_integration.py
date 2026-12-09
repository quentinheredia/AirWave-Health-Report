"""Integration test against the local mock AirWave server."""

from __future__ import annotations

import threading
from pathlib import Path

import pytest

from airwave_health_report.cli import run_report
from airwave_health_report.mock_server import create_server


def test_end_to_end_against_mock_server(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    server = create_server("127.0.0.1", 0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        config_path = tmp_path / "config.yaml"
        out_dir = tmp_path / "out"
        config_path.write_text(
            f"""
airwave:
  base_url: "http://127.0.0.1:{port}"
  verify_tls: false
  timeout_seconds: 5

checks:
  high_client_threshold: 50
  flapping_threshold_changes_24h: 4
  expected_firmware:
    "AP-515": "8.10.0.9"
    "AP-535": "8.10.0.9"
    "AP-635": "10.5.1.0"

output:
  directory: "{out_dir.as_posix()}"
  formats:
    - "csv"
    - "html"
""",
            encoding="utf-8",
        )

        monkeypatch.setenv("AIRWAVE_USERNAME", "mock-user")
        monkeypatch.setenv("AIRWAVE_PASSWORD", "mock-pass")

        exit_code = run_report(str(config_path))
        assert exit_code == 0

        csv_file = out_dir / "ap_health.csv"
        html_file = out_dir / "ap_health_summary.html"
        assert csv_file.exists()
        assert html_file.exists()
        assert "NYC-FL1-AP02" in csv_file.read_text(encoding="utf-8")
        assert "AirWave Health Report" in html_file.read_text(encoding="utf-8")
    finally:
        server.shutdown()
        server.server_close()
