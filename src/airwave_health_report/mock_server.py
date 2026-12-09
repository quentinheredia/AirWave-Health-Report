"""Lightweight mock Aruba AirWave server for local runs, GUI preview, and CI tests."""

from __future__ import annotations

import argparse
import html
import xml.etree.ElementTree as ET
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from airwave_health_report.mock_data import CONTROLLERS, build_sample_ap_list_xml

SAMPLE_AP_LIST_XML = build_sample_ap_list_xml()


def _donut_svg(pct: int, color: str) -> str:
    radius = 36
    circumference = 2 * 3.14159 * radius
    dash = (pct / 100) * circumference
    return (
        f'<svg width="96" height="96" viewBox="0 0 96 96">'
        f'<circle cx="48" cy="48" r="{radius}" fill="none" stroke="#e5e7eb" stroke-width="8"/>'
        f'<circle cx="48" cy="48" r="{radius}" fill="none" stroke="{color}" stroke-width="8" '
        f'stroke-dasharray="{dash:.1f} {circumference:.1f}" '
        f'transform="rotate(-90 48 48)" stroke-linecap="round"/>'
        f'<text x="48" y="53" text-anchor="middle" font-size="18" font-weight="700" '
        f'fill="#111827">{pct}%</text></svg>'
    )


def render_mock_gui_html() -> str:
    """Render a full Aruba AirWave Clarity-inspired mock console."""
    root = ET.fromstring(SAMPLE_AP_LIST_XML)
    aps = root.findall("ap")

    up_count = 0
    down_count = 0
    total_clients = 0
    ap_rows: list[str] = []

    for ap in aps:
        name = html.escape(ap.findtext("name", ""))
        is_up = ap.findtext("is_up", "false").lower() == "true"
        clients = int(ap.findtext("client_count", "0") or 0)
        fw = html.escape(ap.findtext("firmware", ""))
        ctrl = html.escape(ap.findtext("controller", "") or "Unassigned")
        changes = int(ap.findtext("status_changes_24h", "0") or 0)

        total_clients += clients
        if is_up:
            up_count += 1
        else:
            down_count += 1

        assoc_dot = '<span class="dot green"></span>' if is_up else '<span class="dot red"></span>'
        auth_dot = '<span class="dot orange"></span>' if changes >= 4 else '<span class="dot green"></span>'
        dhcp_dot = '<span class="dot green"></span>' if ctrl != "Unassigned" else '<span class="dot red"></span>'

        ap_rows.append(
            f"<tr><td><a href='#'>{name}</a></td><td>{assoc_dot}</td>"
            f"<td>{auth_dot}</td><td>{dhcp_dot}</td><td>{clients}</td><td>{fw}</td><td>{ctrl}</td></tr>"
        )

    ctrl_rows = "".join(
        f"<tr><td><a href='#'>{c.name}</a></td><td>{c.site}</td><td>{c.ip}</td>"
        f"<td>{c.ap_count}</td><td><span class='dot green'></span> Online</td></tr>"
        for c in CONTROLLERS
    )

    total_aps = up_count + down_count
    assoc_fail_pct = round((down_count / max(total_aps, 1)) * 100)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Aruba AirWave — Clarity (Mock)</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{ font-family: "Segoe UI", system-ui, sans-serif; margin: 0; background: #eef1f4; color: #1f2937; font-size: 13px; }}
    .topbar {{ background: #ffffff; border-bottom: 1px solid #d1d5db; padding: 0.5rem 1rem; display: flex; align-items: center; justify-content: space-between; }}
    .brand {{ display: flex; align-items: center; gap: 0.75rem; }}
    .brand-logo {{ color: #ff8300; font-weight: 800; font-size: 1.25rem; letter-spacing: -0.5px; }}
    .brand-sub {{ color: #6b7280; font-size: 1rem; border-left: 1px solid #d1d5db; padding-left: 0.75rem; }}
    .pills {{ display: flex; gap: 0.5rem; flex-wrap: wrap; }}
    .pill {{ border: 1px solid #d1d5db; border-radius: 4px; padding: 0.25rem 0.6rem; text-align: center; background: #fafafa; min-width: 78px; }}
    .pill small {{ display: block; font-size: 10px; color: #6b7280; text-transform: uppercase; }}
    .pill strong {{ font-size: 14px; color: #111827; }}
    .pill.down strong {{ color: #b91c1c; }}
    .pill.up strong {{ color: #047857; }}
    .layout {{ display: flex; min-height: calc(100vh - 54px); }}
    .sidebar {{ width: 200px; background: #f8fafc; border-right: 1px solid #d1d5db; padding: 0.5rem 0; }}
    .nav-group {{ padding: 0.45rem 1rem; font-weight: 600; color: #374151; border-bottom: 1px solid #e5e7eb; }}
    .nav-item {{ padding: 0.35rem 1.5rem; color: #4b5563; display: block; text-decoration: none; }}
    .nav-item:hover {{ background: #e5e7eb; }}
    .nav-item.active {{ background: #ff8300; color: #fff; font-weight: 600; }}
    .content {{ flex: 1; padding: 1rem 1.25rem; }}
    .page-head {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem; }}
    .page-head h1 {{ margin: 0; font-size: 1.25rem; font-weight: 600; }}
    .time-tabs span {{ border: 1px solid #d1d5db; padding: 0.2rem 0.5rem; background: #fff; font-size: 11px; }}
    .time-tabs span.active {{ background: #ff8300; color: #fff; border-color: #ff8300; }}
    .gauges {{ background: #fff; border: 1px solid #d1d5db; border-radius: 4px; padding: 1rem; display: grid; grid-template-columns: repeat(4, 1fr); text-align: center; margin-bottom: 1rem; }}
    .gauge-title {{ font-size: 11px; color: #4b5563; margin-top: 0.25rem; text-transform: uppercase; letter-spacing: 0.5px; }}
    .grid {{ display: grid; grid-template-columns: 1.3fr 1fr; gap: 1rem; }}
    .panel {{ background: #fff; border: 1px solid #d1d5db; border-radius: 4px; overflow: hidden; }}
    .panel-head {{ background: #374151; color: #fff; padding: 0.45rem 0.75rem; font-weight: 600; display: flex; justify-content: space-between; }}
    .panel-body {{ max-height: 420px; overflow-y: auto; }}
    table {{ width: 100%; border-collapse: collapse; }}
    th, td {{ padding: 0.45rem 0.6rem; border-bottom: 1px solid #e5e7eb; text-align: left; }}
    th {{ background: #f3f4f6; font-size: 11px; text-transform: uppercase; color: #4b5563; position: sticky; top: 0; }}
    a {{ color: #0284c7; text-decoration: none; }}
    .dot {{ display: inline-block; width: 10px; height: 10px; border-radius: 50%; }}
    .dot.green {{ background: #10b981; }}
    .dot.orange {{ background: #f59e0b; }}
    .dot.red {{ background: #ef4444; }}
  </style>
</head>
<body>
  <div class="topbar">
    <div class="brand">
      <span class="brand-logo">aruba</span>
      <span class="brand-sub">AirWave</span>
    </div>
    <div class="pills">
      <div class="pill"><small>Controllers</small><strong>{len(CONTROLLERS)}</strong></div>
      <div class="pill up"><small>Wireless Up</small><strong>{up_count}</strong></div>
      <div class="pill down"><small>Wireless Down</small><strong>{down_count}</strong></div>
      <div class="pill"><small>Clients</small><strong>{total_clients}</strong></div>
      <div class="pill"><small>API</small><strong><a href="/ap_list.xml">XML</a></strong></div>
    </div>
  </div>
  <div class="layout">
    <aside class="sidebar">
      <div class="nav-group">Home</div>
      <a class="nav-item" href="/">Overview</a>
      <a class="nav-item active" href="/">Clarity</a>
      <a class="nav-item" href="/">RF Performance</a>
      <div class="nav-group">Groups</div>
      <div class="nav-group">APs/Devices</div>
      <div class="nav-group">Clients</div>
      <div class="nav-group">Reports</div>
      <div class="nav-group">System</div>
      <div class="nav-group">VisualRF</div>
    </aside>
    <main class="content">
      <div class="page-head">
        <h1>Clarity</h1>
        <div class="time-tabs"><span class="active">2h</span><span>1d</span><span>1w</span><span>2w</span></div>
      </div>
      <div class="gauges">
        <div>{_donut_svg(assoc_fail_pct, "#10b981")}<div class="gauge-title">Association</div></div>
        <div>{_donut_svg(18, "#f59e0b")}<div class="gauge-title">Authentication</div></div>
        <div>{_donut_svg(0, "#10b981")}<div class="gauge-title">DHCP</div></div>
        <div>{_donut_svg(20, "#f59e0b")}<div class="gauge-title">DNS</div></div>
      </div>
      <div class="grid">
        <div class="panel">
          <div class="panel-head"><span>Summary ({total_aps} APs)</span><span>Status</span></div>
          <div class="panel-body">
            <table>
              <thead><tr><th>AP Name</th><th>Assoc</th><th>Auth</th><th>DHCP</th><th>Clients</th><th>Firmware</th><th>Controller</th></tr></thead>
              <tbody>{"".join(ap_rows)}</tbody>
            </table>
          </div>
        </div>
        <div class="panel">
          <div class="panel-head"><span>Controllers (CITYPR##WLC)</span><span>{len(CONTROLLERS)}</span></div>
          <div class="panel-body">
            <table>
              <thead><tr><th>Controller</th><th>Site</th><th>IP</th><th>APs</th><th>State</th></tr></thead>
              <tbody>{ctrl_rows}</tbody>
            </table>
          </div>
        </div>
      </div>
    </main>
  </div>
</body>
</html>"""


class MockAirWaveHandler(BaseHTTPRequestHandler):
    """HTTP handler simulating AirWave login, GUI, and AP list endpoints."""

    def do_POST(self) -> None:
        if self.path == "/LOGIN":
            length = int(self.headers.get("Content-Length", "0"))
            _ = self.rfile.read(length)
            self.send_response(200)
            self.send_header("Set-Cookie", "MercurySESSID=mock-session-token; Path=/")
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(b"OK")
            return
        self.send_error(404, "Not Found")

    def do_GET(self) -> None:
        if self.path in ("/", "/dashboard"):
            payload = render_mock_gui_html().encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return
        if self.path == "/ap_list.xml":
            payload = SAMPLE_AP_LIST_XML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/xml; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return
        if self.path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"status":"ok"}')
            return
        self.send_error(404, "Not Found")

    def log_message(self, format: str, *args: Any) -> None:
        return


def create_server(host: str = "127.0.0.1", port: int = 8080) -> ThreadingHTTPServer:
    """Create a ThreadingHTTPServer bound to host:port."""
    return ThreadingHTTPServer((host, port), MockAirWaveHandler)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the mock AirWave server.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()

    server = create_server(args.host, args.port)
    print(f"Mock AirWave server listening on http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
