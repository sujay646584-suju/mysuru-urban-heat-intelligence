import pytest
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)

def test_weather_sources_endpoint():
    response = client.get("/api/v1/weather/sources")
    assert response.status_code == 200
    data = response.json()
    assert "primary_source" in data
    assert data["primary_source"]["id"] == "era5_land"
    assert data["primary_source"]["total_records"] == 760
    assert "in_situ_reference" in data
    assert data["in_situ_reference"]["station_id"] == 43286
    assert data["in_situ_reference"].get("daily_observations_downloaded") is False
    assert "inter_product_agreement" in data
    assert "cross_source_validation" in data
    assert len(data["cross_source_validation"]) >= 3
    assert "data_limitations" in data
    assert "physical_clarification" in data
    assert "land_surface_temperature_definition" in data["physical_clarification"]
    assert "surface_to_air_contrast_definition" in data["physical_clarification"]

def test_daily_weather_endpoint():
    # Specific date
    response = client.get("/api/v1/weather/daily?date=2024-09-18")
    assert response.status_code == 200
    data = response.json()
    assert data["total_records"] == 1
    assert data["records"][0]["date"] == "2024-09-18"
    assert "tmax_celsius" in data["records"][0]

    # Date range
    response = client.get("/api/v1/weather/daily?start_date=2024-09-01&end_date=2024-09-30")
    assert response.status_code == 200
    data = response.json()
    assert data["total_records"] == 30

def test_satellite_matched_weather_endpoint():
    # All 25 matched dates
    response = client.get("/api/v1/weather/satellite-matched")
    assert response.status_code == 200
    data = response.json()
    assert data["total_matched"] == 25
    first = data["matched_observations"][0]
    assert "landsat_lst_mean_celsius" in first
    assert "air_tmax_celsius" in first
    assert "surface_air_offset_celsius" in first
    assert "antecedent_3d_rain_mm" in first

    # Specific date filter
    response = client.get("/api/v1/weather/satellite-matched?date=2024-09-18")
    assert response.status_code == 200
    data = response.json()
    assert data["total_matched"] == 1
    assert data["matched_observations"][0]["acquisition_date"] == "2024-09-18"

def test_ward_weather_coverage_endpoint():
    response = client.get("/api/v1/weather/coverage")
    assert response.status_code == 200
    data = response.json()
    assert data["total_wards"] == 65
    first_ward = data["wards"][0]
    assert first_ward["distance_to_imd_station_km"] > 0
    assert first_ward["weather_completeness_pct"] == 100.0

def test_weather_aggregations_endpoint():
    # Monthly
    response = client.get("/api/v1/weather/aggregations?granularity=monthly")
    assert response.status_code == 200
    data = response.json()
    assert data["total_periods"] == 25

    # Seasonal
    response = client.get("/api/v1/weather/aggregations?granularity=seasonal")
    assert response.status_code == 200
    data = response.json()
    assert data["total_periods"] == 8
