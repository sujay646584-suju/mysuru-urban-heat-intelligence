import pytest
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)

def test_historical_persistence_endpoint():
    response = client.get("/api/v1/analysis/persistence")
    assert response.status_code == 200
    data = response.json()
    assert "categories" in data
    assert data["total_categories"] >= 4
    # Check that Persistent category exists
    cat_names = [c["category"] for c in data["categories"]]
    assert any("Persistent" in name for name in cat_names)

def test_historical_gi_star_endpoint():
    response = client.get("/api/v1/analysis/gi-star")
    assert response.status_code == 200
    data = response.json()
    assert "clusters" in data
    assert data["total_clusters"] == 7
    types = [c["cluster_type"] for c in data["clusters"]]
    assert any("Hotspot 99%" in t for t in types)
    assert any("Coldspot 99%" in t for t in types)

def test_historical_model_validation_endpoint():
    response = client.get("/api/v1/analysis/model-validation")
    assert response.status_code == 200
    data = response.json()
    assert data["model_sha256"] == "4cb736e53c66c78dbbcbc1cf7ca3ac965af01f1c7fae829502649b018e127280"
    assert len(data["summary_metrics"]) >= 1
    overall = data["summary_metrics"][0]
    assert overall["accuracy"] > 0.5
    assert overall["roc_auc"] > 0.5
    assert len(data["date_metrics"]) >= 20

def test_historical_landcover_change_endpoint():
    response = client.get("/api/v1/analysis/landcover-change")
    assert response.status_code == 200
    data = response.json()
    assert data["total_comparisons"] >= 1
    first = data["comparisons"][0]
    assert "potential_veg_to_built_pct" in first
    assert "stable_spectral_pct" in first
    assert "methodology_disclaimer" in first

def test_historical_waterbodies_endpoint():
    response = client.get("/api/v1/analysis/waterbodies")
    assert response.status_code == 200
    data = response.json()
    assert data["total_waterbodies"] == 5
    lake_names = [wb["water_body_name"] for wb in data["waterbodies"]]
    assert "Kukkarahalli Lake" in lake_names
    assert "Lingambudhi Lake" in lake_names

def test_historical_urban_periurban_endpoint():
    response = client.get("/api/v1/analysis/urban-periurban")
    assert response.status_code == 200
    data = response.json()
    # Exactly 23 cloud-free dates with valid observational comparisons
    assert data["total_dates"] == 23
    first = data["records"][0]
    assert "mcc_lst_mean" in first
    assert "periurban_lst_mean" in first

def test_historical_ward_intermediate_endpoint():
    # All 65 wards
    response = client.get("/api/v1/analysis/ward-intermediate")
    assert response.status_code == 200
    data = response.json()
    assert data["total_wards"] == 65
    first = data["wards"][0]
    assert "ward_no" in first
    assert "persistent_hotspot_km2" in first

    # Filter single ward
    r_single = client.get("/api/v1/analysis/ward-intermediate?ward_no=1")
    assert r_single.status_code == 200
    d_single = r_single.json()
    assert d_single["total_wards"] == 1
    assert str(d_single["wards"][0]["ward_no"]) == "1"
