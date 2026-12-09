"""Health checks for Aruba AirWave access points."""

from __future__ import annotations

from dataclasses import dataclass

from airwave_health_report.collector import AccessPoint
from airwave_health_report.config import ChecksConfig


@dataclass(slots=True)
class APHealthResult:
    ap: AccessPoint
    issues: list[str]

    @property
    def status(self) -> str:
        if not self.ap.is_up:
            return "down"
        if self.issues:
            return "degraded"
        return "healthy"


def evaluate_ap_health(ap: AccessPoint, config: ChecksConfig) -> APHealthResult:
    """Run all configured health checks against a single AccessPoint."""
    issues: list[str] = []

    if not ap.is_up:
        issues.append("ap_down")

    if ap.status_changes_24h >= config.flapping_threshold_changes_24h:
        issues.append(f"flapping ({ap.status_changes_24h} changes/24h)")

    if ap.client_count >= config.high_client_threshold:
        issues.append(f"high_clients ({ap.client_count})")

    expected_fw = config.expected_firmware.get(ap.model)
    if expected_fw and ap.firmware != expected_fw:
        issues.append(f"outdated_firmware ({ap.firmware} != {expected_fw})")

    if not ap.controller:
        issues.append("missing_controller")

    return APHealthResult(ap=ap, issues=issues)


def evaluate_fleet(
    aps: list[AccessPoint],
    config: ChecksConfig,
) -> list[APHealthResult]:
    """Evaluate health checks across all access points."""
    return [evaluate_ap_health(ap, config) for ap in aps]
