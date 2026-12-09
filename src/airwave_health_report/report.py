"""Report writers: tidy CSV/Parquet dataset for Power BI and one-page HTML summary."""

from __future__ import annotations

import csv
from datetime import UTC, datetime
from pathlib import Path

from jinja2 import Template

from airwave_health_report.checks import APHealthResult
from airwave_health_report.dashboard import render_powerbi_dashboard

HTML_TEMPLATE = Template(
    """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>AirWave Health Report</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 2rem; color: #1f2937; }
    h1 { margin-bottom: 0.25rem; }
    .meta { color: #6b7280; margin-bottom: 1.5rem; }
    .cards { display: flex; gap: 1rem; margin-bottom: 1.5rem; }
    .card { padding: 1rem 1.25rem; border: 1px solid #e5e7eb; border-radius: 8px; min-width: 120px; }
    .card strong { display: block; font-size: 1.5rem; }
    table { border-collapse: collapse; width: 100%; }
    th, td { border: 1px solid #e5e7eb; padding: 0.5rem 0.75rem; text-align: left; }
    th { background: #f9fafb; }
    .status-healthy { color: #065f46; font-weight: 600; }
    .status-degraded { color: #92400e; font-weight: 600; }
    .status-down { color: #991b1b; font-weight: 600; }
  </style>
</head>
<body>
  <h1>AirWave Health Report</h1>
  <div class="meta">Generated at {{ generated_at }}</div>
  <div class="cards">
    <div class="card"><span>Total APs</span><strong>{{ total }}</strong></div>
    <div class="card"><span>Healthy</span><strong>{{ healthy }}</strong></div>
    <div class="card"><span>Degraded</span><strong>{{ degraded }}</strong></div>
    <div class="card"><span>Down</span><strong>{{ down }}</strong></div>
  </div>
  <table>
    <thead>
      <tr>
        <th>Name</th>
        <th>Site</th>
        <th>Model</th>
        <th>IP</th>
        <th>Status</th>
        <th>Clients</th>
        <th>Firmware</th>
        <th>Controller</th>
        <th>Issues</th>
      </tr>
    </thead>
    <tbody>
      {% for r in results %}
      <tr>
        <td>{{ r.ap.name }}</td>
        <td>{{ r.ap.site }}</td>
        <td>{{ r.ap.model }}</td>
        <td>{{ r.ap.ip }}</td>
        <td class="status-{{ r.status }}">{{ r.status }}</td>
        <td>{{ r.ap.client_count }}</td>
        <td>{{ r.ap.firmware }}</td>
        <td>{{ r.ap.controller or "-" }}</td>
        <td>{{ r.issues | join(", ") if r.issues else "none" }}</td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
</body>
</html>
"""
)


def _rows_for_dataset(results: list[APHealthResult], generated_at: str) -> list[dict[str, object]]:
    return [
        {
            "generated_at": generated_at,
            "ap_id": r.ap.ap_id,
            "name": r.ap.name,
            "site": r.ap.site,
            "model": r.ap.model,
            "ip": r.ap.ip,
            "mac": r.ap.mac,
            "is_up": r.ap.is_up,
            "status": r.status,
            "client_count": r.ap.client_count,
            "firmware": r.ap.firmware,
            "controller": r.ap.controller,
            "status_changes_24h": r.ap.status_changes_24h,
            "issues": "; ".join(r.issues),
        }
        for r in results
    ]


def write_csv(results: list[APHealthResult], out_path: Path, generated_at: str) -> Path:
    rows = _rows_for_dataset(results, generated_at)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0].keys()) if rows else [
        "generated_at", "ap_id", "name", "site", "model", "ip", "mac",
        "is_up", "status", "client_count", "firmware", "controller",
        "status_changes_24h", "issues",
    ]
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return out_path


def write_parquet(results: list[APHealthResult], out_path: Path, generated_at: str) -> Path:
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
    except ImportError as exc:
        raise RuntimeError(
            "Parquet output requires pyarrow. Install with: pip install .[parquet]"
        ) from exc

    rows = _rows_for_dataset(results, generated_at)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    table = pa.Table.from_pylist(rows)
    pq.write_table(table, out_path)
    return out_path


def write_html(results: list[APHealthResult], out_path: Path, generated_at: str) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    html = HTML_TEMPLATE.render(
        generated_at=generated_at,
        total=len(results),
        healthy=sum(1 for r in results if r.status == "healthy"),
        degraded=sum(1 for r in results if r.status == "degraded"),
        down=sum(1 for r in results if r.status == "down"),
        results=results,
    )
    out_path.write_text(html, encoding="utf-8")
    return out_path


def write_reports(
    results: list[APHealthResult],
    output_dir: str | Path,
    formats: list[str],
) -> list[Path]:
    """Write all configured report formats and return their paths."""
    out_dir = Path(output_dir)
    generated_at = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    written: list[Path] = []

    for fmt in formats:
        fmt_lower = fmt.lower()
        if fmt_lower == "csv":
            written.append(write_csv(results, out_dir / "ap_health.csv", generated_at))
        elif fmt_lower == "parquet":
            written.append(write_parquet(results, out_dir / "ap_health.parquet", generated_at))
        elif fmt_lower == "html":
            written.append(write_html(results, out_dir / "ap_health_summary.html", generated_at))
        elif fmt_lower == "powerbi":
            csv_path = out_dir / "ap_health.csv"
            if not csv_path.exists():
                write_csv(results, csv_path, generated_at)
            written.append(render_powerbi_dashboard(csv_path, out_dir / "powerbi_dashboard.html"))
        else:
            raise ValueError(f"Unsupported output format: {fmt}")

    return written
