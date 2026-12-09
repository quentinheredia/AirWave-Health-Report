"""Synthetic Aruba AirWave controller and AP dataset generator."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class MockController:
    name: str
    site: str
    ip: str
    ap_count: int


CONTROLLERS: list[MockController] = [
    MockController("NYCPR01WLC", "New York HQ", "10.10.0.10", 20),  # Big site: 20 APs
    MockController("CHIPR01WLC", "Chicago Hub", "10.20.0.10", 6),
    MockController("DALPR01WLC", "Dallas Branch", "10.30.0.10", 4),
    MockController("LAXPR01WLC", "Los Angeles West", "10.40.0.10", 7),
    MockController("MIAPR01WLC", "Miami South", "10.50.0.10", 3),
    MockController("SEAPR01WLC", "Seattle North", "10.60.0.10", 2),
]


def build_sample_ap_list_xml() -> str:
    """Build deterministic /ap_list.xml with 2-7 APs per controller and 20 at NYCPR01WLC."""
    models = ["AP-515", "AP-535", "AP-635"]
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<amp:amp_ap_list xmlns:amp="http://www.airwave.com" version="1">',
    ]
    ap_id = 100
    for ctrl_idx, ctrl in enumerate(CONTROLLERS):
        city_code = ctrl.name[:3]
        for idx in range(1, ctrl.ap_count + 1):
            ap_id += 1
            model = models[(idx + ctrl_idx) % len(models)]
            # Inject realistic degraded/down cases deterministically
            is_up = "false" if (idx == 2 and ctrl_idx in (0, 2)) else "true"
            clients = 0 if is_up == "false" else (64 if idx == 3 else (8 + (idx * 3) % 35))
            fw = "10.4.0.1" if (model == "AP-635" and idx % 4 == 0) else (
                "10.5.1.0" if model == "AP-635" else "8.10.0.9"
            )
            changes = 7 if (idx == 4 and ctrl_idx in (0, 3)) else (idx % 3)
            controller_name = "" if (idx == 5 and ctrl_idx == 1) else ctrl.name
            ip = f"10.{(ctrl_idx + 1) * 10}.1.{10 + idx}"
            mac = f"00:1a:1e:{ctrl_idx + 1:02x}:{idx:02x}:01"
            name = f"{city_code}-FL{(idx - 1) // 5 + 1}-AP{idx:02d}"

            lines.extend(
                [
                    f'  <ap id="{ap_id}">',
                    f"    <name>{name}</name>",
                    f"    <model>{model}</model>",
                    f"    <ip>{ip}</ip>",
                    f"    <mac>{mac}</mac>",
                    f"    <is_up>{is_up}</is_up>",
                    f"    <client_count>{clients}</client_count>",
                    f"    <firmware>{fw}</firmware>",
                    f"    <controller>{controller_name}</controller>",
                    f"    <status_changes_24h>{changes}</status_changes_24h>",
                    f"    <site>{ctrl.site}</site>",
                    "  </ap>",
                ]
            )
    lines.append("</amp:amp_ap_list>")
    return "\n".join(lines) + "\n"
