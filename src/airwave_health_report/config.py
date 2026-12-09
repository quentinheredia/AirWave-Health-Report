"""Configuration and credential loading."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass(slots=True)
class AirWaveConfig:
    base_url: str = "http://127.0.0.1:8080"
    verify_tls: bool = True
    timeout_seconds: int = 15


@dataclass(slots=True)
class SshJumpConfig:
    enabled: bool = False
    host: str = ""
    port: int = 22
    username: str = ""
    remote_bind_host: str = "127.0.0.1"
    remote_bind_port: int = 443


@dataclass(slots=True)
class ChecksConfig:
    high_client_threshold: int = 50
    flapping_threshold_changes_24h: int = 4
    expected_firmware: dict[str, str] = field(default_factory=dict)


@dataclass(slots=True)
class OutputConfig:
    directory: str = "output"
    formats: list[str] = field(default_factory=lambda: ["csv", "html"])


@dataclass(slots=True)
class AppConfig:
    airwave: AirWaveConfig = field(default_factory=AirWaveConfig)
    ssh_jump: SshJumpConfig = field(default_factory=SshJumpConfig)
    checks: ChecksConfig = field(default_factory=ChecksConfig)
    output: OutputConfig = field(default_factory=OutputConfig)


def load_config(path: str | Path) -> AppConfig:
    """Load application configuration from a YAML file."""
    raw: dict[str, Any] = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    aw = raw.get("airwave", {})
    ssh = raw.get("ssh_jump", {})
    chk = raw.get("checks", {})
    out = raw.get("output", {})

    return AppConfig(
        airwave=AirWaveConfig(
            base_url=str(aw.get("base_url", "http://127.0.0.1:8080")).rstrip("/"),
            verify_tls=bool(aw.get("verify_tls", True)),
            timeout_seconds=int(aw.get("timeout_seconds", 15)),
        ),
        ssh_jump=SshJumpConfig(
            enabled=bool(ssh.get("enabled", False)),
            host=str(ssh.get("host", "")),
            port=int(ssh.get("port", 22)),
            username=str(ssh.get("username", "")),
            remote_bind_host=str(ssh.get("remote_bind_host", "127.0.0.1")),
            remote_bind_port=int(ssh.get("remote_bind_port", 443)),
        ),
        checks=ChecksConfig(
            high_client_threshold=int(chk.get("high_client_threshold", 50)),
            flapping_threshold_changes_24h=int(chk.get("flapping_threshold_changes_24h", 4)),
            expected_firmware=dict(chk.get("expected_firmware", {})),
        ),
        output=OutputConfig(
            directory=str(out.get("directory", "output")),
            formats=list(out.get("formats", ["csv", "html"])),
        ),
    )


def load_credentials() -> tuple[str, str]:
    """Load AirWave credentials from environment variables or an external secrets file."""
    username = os.getenv("AIRWAVE_USERNAME")
    password = os.getenv("AIRWAVE_PASSWORD")
    if username and password:
        return username, password

    secrets_file = os.getenv("AIRWAVE_SECRETS_FILE")
    if secrets_file:
        data = yaml.safe_load(Path(secrets_file).read_text(encoding="utf-8")) or {}
        file_user = data.get("username") or data.get("AIRWAVE_USERNAME")
        file_pass = data.get("password") or data.get("AIRWAVE_PASSWORD")
        if file_user and file_pass:
            return str(file_user), str(file_pass)

    raise RuntimeError(
        "Missing AirWave credentials. Set AIRWAVE_USERNAME and AIRWAVE_PASSWORD, "
        "or set AIRWAVE_SECRETS_FILE to a YAML file containing username and password."
    )
