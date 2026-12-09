"""Power BI-inspired executive web dashboard generated from ap_health.csv."""

from __future__ import annotations

import csv
import json
from pathlib import Path


def render_powerbi_dashboard(csv_path: str | Path, out_path: str | Path) -> Path:
    """Read ap_health.csv and write an interactive Power BI-style executive HTML dashboard."""
    csv_file = Path(csv_path)
    with csv_file.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    data_json = json.dumps(rows)
    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>AirWave Executive Health Dashboard — Power BI Style</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: "Segoe UI", system-ui, sans-serif; background: #f3f2f1; color: #252423; }}
    .pbi-header {{ background: #1b1a19; color: #fff; padding: 0.75rem 1.5rem; display: flex; justify-content: space-between; align-items: center; border-bottom: 3px solid #f2c811; }}
    .pbi-header h1 {{ margin: 0; font-size: 1.15rem; font-weight: 600; }}
    .pbi-header span {{ font-size: 0.85rem; color: #c8c6c4; }}
    .canvas {{ padding: 1.25rem 1.5rem; max-width: 1320px; margin: 0 auto; }}
    .slicers {{ display: flex; gap: 1rem; flex-wrap: wrap; margin-bottom: 1rem; background: #fff; padding: 0.75rem 1rem; border-radius: 4px; box-shadow: 0 1px 3px rgba(0,0,0,0.08); align-items: center; }}
    .slicers label {{ font-size: 12px; font-weight: 600; color: #605e5c; margin-right: 0.35rem; }}
    .slicers select {{ padding: 0.3rem 0.5rem; border: 1px solid #8a8886; border-radius: 2px; font-size: 13px; }}
    .kpis {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; margin-bottom: 1rem; }}
    .kpi {{ background: #fff; padding: 1rem 1.25rem; border-radius: 4px; box-shadow: 0 1px 3px rgba(0,0,0,0.08); border-top: 4px solid #118dff; }}
    .kpi.warn {{ border-top-color: #e66c37; }}
    .kpi.good {{ border-top-color: #107c10; }}
    .kpi.purple {{ border-top-color: #6b007b; }}
    .kpi small {{ display: block; font-size: 12px; color: #605e5c; text-transform: uppercase; }}
    .kpi strong {{ display: block; font-size: 1.85rem; margin-top: 0.25rem; font-weight: 700; }}
    .charts {{ display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; margin-bottom: 1rem; }}
    .card {{ background: #fff; padding: 1rem 1.25rem; border-radius: 4px; box-shadow: 0 1px 3px rgba(0,0,0,0.08); }}
    .card h2 {{ margin: 0 0 0.75rem 0; font-size: 14px; font-weight: 600; color: #323130; }}
    .bar-row {{ display: flex; align-items: center; margin-bottom: 0.5rem; font-size: 12px; }}
    .bar-label {{ width: 130px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
    .bar-track {{ flex: 1; background: #edebe9; height: 16px; border-radius: 2px; overflow: hidden; margin: 0 0.5rem; }}
    .bar-fill {{ height: 100%; background: #118dff; }}
    .bar-fill.bad {{ background: #e66c37; }}
    .table-wrap {{ max-height: 360px; overflow-y: auto; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 12px; }}
    th, td {{ padding: 0.5rem 0.6rem; border-bottom: 1px solid #edebe9; text-align: left; }}
    th {{ background: #faf9f8; position: sticky; top: 0; font-weight: 600; color: #323130; }}
    .pill {{ padding: 0.15rem 0.45rem; border-radius: 2px; font-weight: 600; font-size: 11px; }}
    .pill.healthy {{ background: #dff6dd; color: #107c10; }}
    .pill.degraded {{ background: #fff4ce; color: #8a5100; }}
    .pill.down {{ background: #fde7e9; color: #a80000; }}
  </style>
</head>
<body>
  <div class="pbi-header">
    <h1>Wireless Fleet Executive Health Dashboard</h1>
    <span>Source: ap_health.csv</span>
  </div>
  <div class="canvas">
    <div class="slicers">
      <div><label for="siteFilter">Site</label><select id="siteFilter"><option value="">All Sites</option></select></div>
      <div><label for="ctrlFilter">Controller</label><select id="ctrlFilter"><option value="">All Controllers</option></select></div>
      <div><label for="statusFilter">Status</label><select id="statusFilter"><option value="">All Statuses</option><option value="down">Down</option><option value="degraded">Degraded</option><option value="healthy">Healthy</option></select></div>
    </div>
    <div class="kpis">
      <div class="kpi good"><small>Fleet Availability</small><strong id="kpiAvail">-</strong></div>
      <div class="kpi"><small>Total Access Points</small><strong id="kpiTotal">-</strong></div>
      <div class="kpi warn"><small>Actionable APs (Down/Degraded)</small><strong id="kpiAction">-</strong></div>
      <div class="kpi purple"><small>Active Clients</small><strong id="kpiClients">-</strong></div>
    </div>
    <div class="charts">
      <div class="card"><h2>APs by Site</h2><div id="siteChart"></div></div>
      <div class="card"><h2>Actionable Issues by Controller</h2><div id="ctrlChart"></div></div>
    </div>
    <div class="card">
      <h2>Executive Action Table</h2>
      <div class="table-wrap">
        <table>
          <thead><tr><th>AP Name</th><th>Site</th><th>Controller</th><th>Status</th><th>Clients</th><th>Firmware</th><th>Issues</th></tr></thead>
          <tbody id="apTableBody"></tbody>
        </table>
      </div>
    </div>
  </div>
  <script>
    const RAW_DATA = {data_json};
    const siteSel = document.getElementById("siteFilter");
    const ctrlSel = document.getElementById("ctrlFilter");
    const statusSel = document.getElementById("statusFilter");

    [...new Set(RAW_DATA.map(r => r.site).filter(Boolean))].sort().forEach(s => {{
      siteSel.add(new Option(s, s));
    }});
    [...new Set(RAW_DATA.map(r => r.controller || "Unassigned"))].sort().forEach(c => {{
      ctrlSel.add(new Option(c, c));
    }});

    function renderBars(elId, counts, isBad) {{
      const el = document.getElementById(elId);
      const entries = Object.entries(counts).sort((a, b) => b[1] - a[1]);
      const maxVal = Math.max(1, ...entries.map(e => e[1]));
      el.innerHTML = entries.map(([k, v]) => `
        <div class="bar-row">
          <div class="bar-label" title="${{k}}">${{k}}</div>
          <div class="bar-track"><div class="bar-fill ${{isBad ? 'bad' : ''}}" style="width:${{(v/maxVal)*100}}%"></div></div>
          <div><strong>${{v}}</strong></div>
        </div>`).join("") || "<small>No matching records</small>";
    }}

    function update() {{
      const fSite = siteSel.value;
      const fCtrl = ctrlSel.value;
      const fStatus = statusSel.value;
      const filtered = RAW_DATA.filter(r =>
        (!fSite || r.site === fSite) &&
        (!fCtrl || (r.controller || "Unassigned") === fCtrl) &&
        (!fStatus || r.status === fStatus)
      );

      const total = filtered.length;
      const up = filtered.filter(r => r.is_up === "True" || r.is_up === "true").length;
      const actionable = filtered.filter(r => r.status !== "healthy").length;
      const clients = filtered.reduce((acc, r) => acc + Number(r.client_count || 0), 0);

      document.getElementById("kpiAvail").textContent = total ? `${{Math.round((up / total) * 100)}}%` : "0%";
      document.getElementById("kpiTotal").textContent = total;
      document.getElementById("kpiAction").textContent = actionable;
      document.getElementById("kpiClients").textContent = clients;

      const siteCounts = {{}};
      const ctrlIssues = {{}};
      filtered.forEach(r => {{
        siteCounts[r.site || "Unknown"] = (siteCounts[r.site || "Unknown"] || 0) + 1;
        if (r.status !== "healthy") {{
          const c = r.controller || "Unassigned";
          ctrlIssues[c] = (ctrlIssues[c] || 0) + 1;
        }}
      }});
      renderBars("siteChart", siteCounts, false);
      renderBars("ctrlChart", ctrlIssues, true);

      document.getElementById("apTableBody").innerHTML = filtered.map(r => `
        <tr>
          <td>${{r.name}}</td>
          <td>${{r.site}}</td>
          <td>${{r.controller || "Unassigned"}}</td>
          <td><span class="pill ${{r.status}}">${{r.status}}</span></td>
          <td>${{r.client_count}}</td>
          <td>${{r.firmware}}</td>
          <td>${{r.issues || "none"}}</td>
        </tr>`).join("");
    }}

    siteSel.addEventListener("change", update);
    ctrlSel.addEventListener("change", update);
    statusSel.addEventListener("change", update);
    update();
  </script>
</body>
</html>
"""
    out_file = Path(out_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(html_doc, encoding="utf-8")
    return out_file
