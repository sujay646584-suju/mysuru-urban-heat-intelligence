import io
import zipfile
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


def test_temporal_summary_endpoint():
    res = client.get("/api/v1/analysis/temporal-summary")
    assert res.status_code == 200
    data = res.json()
    assert len(data["reference_2023"]) == 8
    assert len(data["historical_2024_2026"]) == 25
    assert len(data["seasonal_summary_adequate_only"]) == 4

    # Verify zero-valid-pixel dates have None (not 0.0)
    by_date = {r["date"]: r for r in data["historical_2024_2026"]}
    assert by_date["2025-08-04"]["coverage_status"] == "no_valid_data"
    assert by_date["2025-08-04"]["lst_mean_celsius"] is None
    assert by_date["2026-08-23"]["coverage_status"] == "no_valid_data"
    assert by_date["2026-08-23"]["lst_mean_celsius"] is None
    assert by_date["2025-07-11"]["coverage_status"] == "insufficient_coverage"


def test_citywide_report_endpoint():
    res = client.get("/api/v1/reports/citywide")
    assert res.status_code == 200
    data = res.json()
    assert data["wards_analysed"] == 65
    assert data["historical_observations_total"] == 25
    assert data["reference_2023_observations"] == 8
    assert data["top_persistent_ward"]["ward_no"] == 33


def test_csv_exports():
    datasets = [
        "ward_intelligence",
        "ward_rankings",
        "historical_observations",
        "temporal_indicators",
        "observation_coverage",
        "planning_assessments",
    ]
    for ds in datasets:
        res = client.get(f"/api/v1/export/csv/{ds}")
        assert res.status_code == 200
        assert "text/csv" in res.headers["content-type"]
        lines = [ln for ln in res.text.strip().splitlines() if ln]
        assert len(lines) > 10

    bad = client.get("/api/v1/export/csv/invalid_name")
    assert bad.status_code == 400


def test_excel_workbook_export():
    res = client.get("/api/v1/export/excel")
    assert res.status_code == 200
    assert "spreadsheetml.sheet" in res.headers["content-type"]
    with zipfile.ZipFile(io.BytesIO(res.content), "r") as zf:
        names = zf.namelist()
        assert "xl/workbook.xml" in names
        assert "xl/worksheets/sheet1.xml" in names
        assert "xl/worksheets/sheet6.xml" in names
        wb_xml = zf.read("xl/workbook.xml").decode("utf-8")
        assert "Executive Summary" in wb_xml
        assert "All 65 Wards" in wb_xml
        assert "Rankings" in wb_xml
        assert "Data Quality &amp; Coverage" in wb_xml
