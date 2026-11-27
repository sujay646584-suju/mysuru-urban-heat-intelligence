import pytest
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)

def test_get_all_ward_summaries():
    response = client.get("/api/v1/wards/intelligence")
    assert response.status_code == 200
    data = response.json()
    assert "total_wards" in data
    assert data["total_wards"] == 65
    assert len(data["wards"]) == 65
    
    first = data["wards"][0]
    assert "ward_no" in first
    assert "ward_name" in first
    assert "mean_lst_celsius" in first
    assert "rank_mean_lst" in first

def test_get_ward_rankings():
    response = client.get("/api/v1/wards/rankings")
    assert response.status_code == 200
    data = response.json()
    assert "total_wards" in data
    assert data["total_wards"] == 65
    assert len(data["rankings"]) == 65
    
    first = data["rankings"][0]
    assert "ward_no" in first
    assert "rank_mean_lst" in first
    assert "rank_persistent_hotspot_pct" in first

def test_get_ward_profile_by_ward_no():
    # Test Ward 33 (Ajizsait Nagara - Top Hotspot Ward)
    response = client.get("/api/v1/wards/33/profile")
    assert response.status_code == 200
    data = response.json()
    assert data["identity"]["ward_no"] == 33
    assert data["identity"]["ward_name"] == "Ajizsait Nagara"
    assert data["identity"]["kgis_ward_id"] == 6418
    assert data["lst"]["mean_celsius"] > 39.0
    assert data["rankings"]["rank_mean_lst"] == 1
    assert data["rankings"]["rank_persistent_hotspot_pct"] == 1
    assert len(data["planning_opportunities"]) > 0
    assert "planning_disclaimer" in data
    assert "not constitute confirmed municipal government mandates" in data["planning_disclaimer"].lower()

def test_get_ward_profile_by_kgis_id():
    # Test Ward 1 by KGIS ID 6354
    response = client.get("/api/v1/wards/6354/profile")
    assert response.status_code == 200
    data = response.json()
    assert data["identity"]["ward_no"] == 1
    assert data["identity"]["ward_name"] == "Hebbalu Lakshmikanthanagar"

def test_get_ward_timeseries():
    response = client.get("/api/v1/wards/33/timeseries")
    assert response.status_code == 200
    data = response.json()
    assert data["ward_no"] == 33
    assert data["total_observations"] == 25
    assert len(data["timeseries"]) == 25
    
    # Check date record
    rec = data["timeseries"][0]
    assert "date" in rec
    assert "mean_lst_celsius" in rec
    assert "valid_pixels" in rec

def test_get_ward_interventions():
    response = client.get("/api/v1/wards/33/interventions")
    assert response.status_code == 200
    data = response.json()
    assert data["ward_no"] == 33
    assert len(data["interventions"]) > 0
    assert "disclaimer" in data
    assert "not constitute confirmed municipal government mandates" in data["disclaimer"].lower()

def test_invalid_ward_profile():
    response = client.get("/api/v1/wards/999/profile")
    assert response.status_code == 404

def test_historical_raster_tiles_and_stats():
    # Historical LST, NDVI, NDBI, RF Prob tiles for 2024-09-18 should return 200 PNG
    for layer in ["lst", "ndvi", "ndbi", "rf_prob"]:
        tile_res = client.get(f"/api/v1/tiles/{layer}/2024-09-18/12/2920/1912.png")
        assert tile_res.status_code == 200
        assert tile_res.headers["content-type"] == "image/png"

    # Historical zonal stats and hotspot stats should succeed for 2024-09-18
    zonal_res = client.get("/api/v1/statistics/zonal?layer=lst&date=2024-09-18")
    assert zonal_res.status_code == 200
    assert zonal_res.json()["date"] == "2024-09-18"
    assert zonal_res.json()["valid_pixels"] > 0

    hotspot_res = client.get("/api/v1/statistics/hotspot?date=2024-09-18")
    assert hotspot_res.status_code == 200
    assert hotspot_res.json()["date"] == "2024-09-18"

    # Low-coverage historical date 2025-07-11 LST should still return 200 with insufficient_coverage status
    zonal_low = client.get("/api/v1/statistics/zonal?layer=lst&date=2025-07-11")
    assert zonal_low.status_code == 200
    assert zonal_low.json()["date"] == "2025-07-11"
    assert zonal_low.json()["coverage_status"] == "insufficient_coverage"
    assert zonal_low.json()["valid_coverage_pct"] < 10.0

    # Zero-valid-pixel dates (2025-08-04, 2026-08-23) must return None (not 0.0) for temperature stats
    for zero_date in ["2025-08-04", "2026-08-23"]:
        zonal_zero = client.get(f"/api/v1/statistics/zonal?layer=lst&date={zero_date}")
        assert zonal_zero.status_code == 200
        body = zonal_zero.json()
        assert body["valid_pixels"] == 0
        assert body["coverage_status"] == "no_valid_data"
        assert body["mean"] is None
        assert body["min"] is None
        assert body["max"] is None

    # 2023-05-03 partial coverage check
    zonal_may = client.get("/api/v1/statistics/zonal?layer=lst&date=2023-05-03")
    assert zonal_may.status_code == 200
    assert zonal_may.json()["coverage_status"] == "partial_coverage"
    assert zonal_may.json()["min"] < 0.0  # Unmasked cloud-edge pixel preserved honestly
