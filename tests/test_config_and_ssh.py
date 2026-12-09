"""Tests for external secrets file loading and simulated SSH jump-host tunneling."""

from __future__ import annotations

import sys
import threading
from pathlib import Path
from types import ModuleType
from typing import Any, Self

import pytest

from airwave_health_report.cli import run_report
from airwave_health_report.config import load_credentials
from airwave_health_report.mock_server import create_server


def test_load_credentials_from_secrets_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("AIRWAVE_USERNAME", raising=False)
    monkeypatch.delenv("AIRWAVE_PASSWORD", raising=False)

    secrets = tmp_path / "secrets.yaml"
    secrets.write_text("username: file-user\npassword: file-pass\n", encoding="utf-8")
    monkeypatch.setenv("AIRWAVE_SECRETS_FILE", str(secrets))

    user, pw = load_credentials()
    assert user == "file-user"
    assert pw == "file-pass"


def test_simulated_ssh_jump_host(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Simulate SSH jump-host forwarding by pointing a fake SSHTunnelForwarder at the mock server."""
    server = create_server("127.0.0.1", 0)
    mock_port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    captured_calls: list[dict[str, Any]] = []

    class FakeTunnel:
        def __init__(self, ssh_address: tuple[str, int], **kwargs: Any) -> None:
            captured_calls.append({"ssh_address": ssh_address, **kwargs})
            self.local_bind_port = mock_port

        def __enter__(self) -> Self:
            return self

        def __exit__(self, *args: object) -> None:
            return None

    fake_mod = ModuleType("sshtunnel")
    fake_mod.SSHTunnelForwarder = FakeTunnel  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "sshtunnel", fake_mod)

    # Note: _maybe_ssh_tunnel uses https://127.0.0.1:<port>, so we also patch httpx.Client
    # to rewrite https -> http for the local plain-HTTP mock server.
    import httpx

    orig_client = httpx.Client

    class LocalHttpClient(orig_client):  # type: ignore[misc, valid-type]
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            if "base_url" in kwargs and isinstance(kwargs["base_url"], str):
                kwargs["base_url"] = kwargs["base_url"].replace("https://", "http://", 1)
            super().__init__(*args, **kwargs)

    monkeypatch.setattr(httpx, "Client", LocalHttpClient)

    try:
        config_path = tmp_path / "ssh_config.yaml"
        out_dir = tmp_path / "out"
        config_path.write_text(
            f"""
airwave:
  base_url: "https://airwave.internal"
  verify_tls: false
  timeout_seconds: 5

ssh_jump:
  enabled: true
  host: "jump.example.internal"
  port: 2222
  username: "netops"
  remote_bind_host: "10.0.0.10"
  remote_bind_port: 443

output:
  directory: "{out_dir.as_posix()}"
  formats:
    - "csv"
""",
            encoding="utf-8",
        )

        monkeypatch.setenv("AIRWAVE_USERNAME", "jump-user")
        monkeypatch.setenv("AIRWAVE_PASSWORD", "jump-pass")

        exit_code = run_report(str(config_path))
        assert exit_code == 0
        assert len(captured_calls) == 1
        assert captured_calls[0]["ssh_address"] == ("jump.example.internal", 2222)
        assert captured_calls[0]["ssh_username"] == "netops"
        assert (out_dir / "ap_health.csv").exists()
    finally:
        server.shutdown()
        server.server_close()
