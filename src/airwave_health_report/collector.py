"""Read-only Aruba AirWave API collector and XML parser."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass

import httpx

from airwave_health_report.config import AirWaveConfig


@dataclass(slots=True)
class AccessPoint:
    ap_id: str
    name: str
    model: str
    ip: str
    mac: str
    is_up: bool
    client_count: int
    firmware: str
    controller: str
    status_changes_24h: int
    site: str


def _text(element: ET.Element, tag: str, default: str = "") -> str:
    child = element.find(tag)
    if child is None or child.text is None:
        return default
    return child.text.strip()


def parse_ap_list_xml(xml_text: str) -> list[AccessPoint]:
    """Parse AirWave /ap_list.xml payload into AccessPoint records."""
    root = ET.fromstring(xml_text)
    aps: list[AccessPoint] = []
    for ap_el in root.findall("ap"):
        aps.append(
            AccessPoint(
                ap_id=ap_el.attrib.get("id", ""),
                name=_text(ap_el, "name"),
                model=_text(ap_el, "model"),
                ip=_text(ap_el, "ip"),
                mac=_text(ap_el, "mac"),
                is_up=_text(ap_el, "is_up", "false").lower() == "true",
                client_count=int(_text(ap_el, "client_count", "0") or 0),
                firmware=_text(ap_el, "firmware"),
                controller=_text(ap_el, "controller"),
                status_changes_24h=int(_text(ap_el, "status_changes_24h", "0") or 0),
                site=_text(ap_el, "site"),
            )
        )
    return aps


def fetch_access_points(
    config: AirWaveConfig,
    username: str,
    password: str,
) -> list[AccessPoint]:
    """Authenticate to AirWave and fetch the AP list (read-only)."""
    with httpx.Client(
        base_url=config.base_url,
        verify=config.verify_tls,
        timeout=config.timeout_seconds,
    ) as client:
        login_resp = client.post(
            "/LOGIN",
            data={
                "credential_0": username,
                "credential_1": password,
                "destination": "/",
            },
        )
        login_resp.raise_for_status()

        ap_resp = client.get("/ap_list.xml")
        ap_resp.raise_for_status()
        return parse_ap_list_xml(ap_resp.text)
