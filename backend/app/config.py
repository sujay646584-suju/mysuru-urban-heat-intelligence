import os
from pathlib import Path

# Project Base Directory
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Data Paths
DATA_STEP9_DIR = BASE_DIR / "data" / "step9"
DATA_STEP10_DIR = BASE_DIR / "data" / "step10"
DATA_REAL_DIR = DATA_STEP10_DIR / "real"
DATA_PROCESSED_LANDSAT_DIR = BASE_DIR / "data" / "processed" / "landsat"
DATA_LANDSAT_SCENES_DIR = DATA_PROCESSED_LANDSAT_DIR / "scenes"
DATA_LANDSAT_MONTHLY_DIR = DATA_PROCESSED_LANDSAT_DIR / "monthly"
DATA_LANDSAT_SEASONAL_DIR = DATA_PROCESSED_LANDSAT_DIR / "seasonal"
DATA_LANDSAT_PREDICTIONS_DIR = DATA_PROCESSED_LANDSAT_DIR / "predictions"
DATA_LANDSAT_HOTSPOTS_DIR = DATA_PROCESSED_LANDSAT_DIR / "hotspots"
DATA_PROCESSED_WEATHER_DIR = BASE_DIR / "data" / "processed" / "weather"
WEATHER_DAILY_DIR = DATA_PROCESSED_WEATHER_DIR / "daily"
WEATHER_MONTHLY_DIR = DATA_PROCESSED_WEATHER_DIR / "monthly"
WEATHER_SEASONAL_DIR = DATA_PROCESSED_WEATHER_DIR / "seasonal"
WEATHER_DAILY_ERA5_PATH = WEATHER_DAILY_DIR / "daily_weather_era5_mysuru.csv"
WEATHER_DAILY_NASA_PATH = WEATHER_DAILY_DIR / "daily_weather_nasa_power_mysuru.csv"
WEATHER_MONTHLY_ERA5_PATH = WEATHER_MONTHLY_DIR / "monthly_weather_era5_mysuru.csv"
WEATHER_SEASONAL_ERA5_PATH = WEATHER_SEASONAL_DIR / "seasonal_weather_era5_mysuru.csv"
IMD_METADATA_PATH = BASE_DIR / "data" / "raw" / "weather" / "imd" / "imd_mysore_station_metadata.json"
MANIFESTS_DIR = BASE_DIR / "manifests"
SATELLITE_WEATHER_MATCHED_PATH = MANIFESTS_DIR / "satellite_weather_matched_observations.csv"
WEATHER_WARD_SUPPORT_PATH = MANIFESTS_DIR / "weather_ward_spatial_support.csv"
WEATHER_COMPARISON_PATH = MANIFESTS_DIR / "weather_cross_source_comparison.csv"
HISTORICAL_MANIFEST_PATH = MANIFESTS_DIR / "landsat_scene_manifest.csv"
HISTORICAL_PERSISTENCE_SUMMARY_PATH = MANIFESTS_DIR / "historical_persistence_summary.csv"
HISTORICAL_GI_STAR_SUMMARY_PATH = MANIFESTS_DIR / "historical_gi_star_summary.csv"
HISTORICAL_RF_VALIDATION_SUMMARY_PATH = MANIFESTS_DIR / "rf_temporal_validation_summary.csv"
HISTORICAL_RF_VALIDATION_BY_DATE_PATH = MANIFESTS_DIR / "rf_temporal_validation_by_date.csv"
HISTORICAL_LANDCOVER_CHANGE_PATH = MANIFESTS_DIR / "landcover_index_change_summary.csv"
HISTORICAL_WATERBODIES_PATH = MANIFESTS_DIR / "mysuru_waterbodies_investigation.csv"
HISTORICAL_WARD_INTERMEDIATE_PATH = MANIFESTS_DIR / "historical_ward_intermediate_summary.csv"
HISTORICAL_URBAN_PERIURBAN_PATH = MANIFESTS_DIR / "historical_urban_vs_periurban_comparison.csv"
HISTORICAL_CORRELATIONS_PATH = MANIFESTS_DIR / "historical_correlation_summary.csv"
WARD_CLIMATE_INTELLIGENCE_PATH = MANIFESTS_DIR / "ward_climate_intelligence.json"
WARD_SUMMARY_TABLE_PATH = MANIFESTS_DIR / "ward_summary_table.csv"
WARD_RANKINGS_PATH = MANIFESTS_DIR / "ward_rankings.csv"
WARD_TIMESERIES_PATH = MANIFESTS_DIR / "ward_timeseries.json"
WARD_PLANNING_RECOMMENDATIONS_PATH = MANIFESTS_DIR / "ward_planning_recommendations.json"
RESULTS_STEP10_DIR = BASE_DIR / "results" / "step10"
RESULTS_STEP10_9_DIR = BASE_DIR / "results" / "step10_9"
MODELS_DIR = BASE_DIR / "models"
TILE_CACHE_DIR = BASE_DIR / ".tile_cache"

# Candidate vs Production Data Flag
USE_CANDIDATE_DATA = os.getenv("USE_CANDIDATE_DATA", "true").lower() in ("true", "1", "yes") and DATA_REAL_DIR.exists()

# Model File
LOCKED_MODEL_PATH = MODELS_DIR / "random_forest_final_step10_8.joblib"
LOCKED_MODEL_METADATA_PATH = MODELS_DIR / "random_forest_final_step10_8_metadata.json"
LOCKED_METRICS_PATH = RESULTS_STEP10_9_DIR / "final_locked_evaluation_metrics.csv"
PERSISTENCE_AREAS_PATH = RESULTS_STEP10_DIR / "persistence_category_areas_utm43n.csv"

# Verified Observation Dates
OBSERVATION_DATES = [
    "2023-04-01",
    "2023-04-09",
    "2023-04-17",
    "2023-04-25",
    "2023-05-03",
    "2023-05-11",
    "2023-05-19",
    "2023-05-27"
]

# CORS Origins (configurable via environment variable, comma-separated; normalized without trailing slashes or wildcards)
def _parse_cors_origins(raw: str) -> list[str]:
    origins: list[str] = []
    for item in raw.split(","):
        cleaned = item.strip().rstrip("/")
        if cleaned and cleaned != "*" and cleaned not in origins:
            origins.append(cleaned)
    return origins


_cors_env = os.getenv("CORS_ORIGINS", "").strip()
_parsed_cors = _parse_cors_origins(_cors_env) if _cors_env else []
if _parsed_cors:
    CORS_ORIGINS = _parsed_cors
else:
    CORS_ORIGINS = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000"
    ]

# Ensure cache directory exists
os.makedirs(TILE_CACHE_DIR, exist_ok=True)
