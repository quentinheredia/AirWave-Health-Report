"""Unit tests for XML parsing and AP health checks."""

from airwave_health_report.checks import evaluate_ap_health
from airwave_health_report.collector import AccessPoint, parse_ap_list_xml
from airwave_health_report.config import ChecksConfig
from airwave_health_report.mock_server import SAMPLE_AP_LIST_XML


def test_parse_sample_ap_list_xml() -> None:
    aps = parse_ap_list_xml(SAMPLE_AP_LIST_XML)
    assert len(aps) == 42
    assert aps[0].name == "NYC-FL1-AP01"
    assert aps[0].is_up is True
    assert aps[1].is_up is False


def test_healthy_ap() -> None:
    ap = AccessPoint(
        ap_id="1",
        name="AP-1",
        model="AP-515",
        ip="10.0.0.1",
        mac="00:11:22:33:44:55",
        is_up=True,
        client_count=10,
        firmware="8.10.0.9",
        controller="ctrl-1",
        status_changes_24h=0,
        site="HQ",
    )
    cfg = ChecksConfig(expected_firmware={"AP-515": "8.10.0.9"})
    res = evaluate_ap_health(ap, cfg)
    assert res.status == "healthy"
    assert res.issues == []


def test_degraded_and_down_flags() -> None:
    ap = AccessPoint(
        ap_id="2",
        name="AP-2",
        model="AP-635",
        ip="10.0.0.2",
        mac="00:11:22:33:44:66",
        is_up=True,
        client_count=75,
        firmware="10.4.0.1",
        controller="",
        status_changes_24h=6,
        site="Branch",
    )
    cfg = ChecksConfig(
        high_client_threshold=50,
        flapping_threshold_changes_24h=4,
        expected_firmware={"AP-635": "10.5.1.0"},
    )
    res = evaluate_ap_health(ap, cfg)
    assert res.status == "degraded"
    assert any("flapping" in i for i in res.issues)
    assert any("high_clients" in i for i in res.issues)
    assert any("outdated_firmware" in i for i in res.issues)
    assert "missing_controller" in res.issues
