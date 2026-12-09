# AirWave Health Report — Environment & Command Reference

## 1. Local Python Environment (`.venv`)
```powershell
# Start the mock AirWave server + Clarity GUI (http://127.0.0.1:8080/)
.\.venv\Scripts\airwave-mock-server.exe

# Run the collector & generate CSV + HTML + Power BI Executive Dashboard
$env:AIRWAVE_USERNAME = "demo"
$env:AIRWAVE_PASSWORD = "demo"
.\.venv\Scripts\airwave-health-report.exe --config config.example.yaml

# Run lint & tests
.\.venv\Scripts\ruff.exe check src tests
.\.venv\Scripts\pytest.exe -v
```

## 2. Isolated Docker Compose Environment
```powershell
# Build and start airwave (isolated), jumphost (bridge), and host (external)
docker compose up -d --build

# Verify host CANNOT reach airwave directly (expected: Name or service not known)
docker compose exec host python -c "import httpx; print(httpx.get('http://airwave:8080/health', timeout=2).text)"

# Hop to a mock CITYPR##WLC controller from the jumphost
docker compose exec jumphost sh /home/netops/jumphost/commands/jump_to_controller.sh NYCPR01WLC
docker compose exec jumphost sh /home/netops/jumphost/commands/jump_to_controller.sh CHIPR01WLC

# Stop all containers
docker compose down
```

## 3. Dashboards & Outputs
- **Mock AirWave Clarity GUI:** `http://127.0.0.1:8080/`
- **Raw Dataset (Power BI / Excel):** `output/ap_health.csv`
- **Power BI-Style Executive Dashboard:** `output/powerbi_dashboard.html`
- **One-Page Summary:** `output/ap_health_summary.html`
