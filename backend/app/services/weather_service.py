import json
import logging
from typing import Dict, List, Optional, Any
import pandas as pd

from backend.app.config import (
    WEATHER_DAILY_ERA5_PATH,
    WEATHER_DAILY_NASA_PATH,
    WEATHER_MONTHLY_ERA5_PATH,
    WEATHER_SEASONAL_ERA5_PATH,
    IMD_METADATA_PATH,
    SATELLITE_WEATHER_MATCHED_PATH,
    WEATHER_WARD_SUPPORT_PATH,
    WEATHER_COMPARISON_PATH
)

logger = logging.getLogger(__name__)

class WeatherService:
    _cached_sources: Optional[Dict[str, Any]] = None
    _cached_daily_era5: Optional[pd.DataFrame] = None
    _cached_daily_nasa: Optional[pd.DataFrame] = None
    _cached_matched: Optional[pd.DataFrame] = None
    _cached_ward_support: Optional[pd.DataFrame] = None
    _cached_monthly: Optional[pd.DataFrame] = None
    _cached_seasonal: Optional[pd.DataFrame] = None

    @classmethod
    def get_weather_sources(cls) -> Dict[str, Any]:
        """Returns provenance and metadata for ERA5-Land, NASA POWER, and IMD Mysore station."""
        if cls._cached_sources is not None:
            return cls._cached_sources

        # Load IMD Station metadata
        imd_meta = {}
        if IMD_METADATA_PATH.exists():
            with open(IMD_METADATA_PATH, "r", encoding="utf-8") as f:
                imd_meta = json.load(f)

        # Load Cross-source comparisons
        comparison_metrics = []
        if WEATHER_COMPARISON_PATH.exists():
            df_comp = pd.read_csv(WEATHER_COMPARISON_PATH)
            comparison_metrics = df_comp.to_dict(orient="records")

        sources_data = {
            "study_period": {
                "start_date": "2024-09-01",
                "end_date": "2026-09-30",
                "total_calendar_days": 760,
                "timezone": "IST (UTC+05:30)"
            },
            "primary_source": {
                "id": "era5_land",
                "name": "ECMWF ERA5-Land Reanalysis",
                "native_resolution": "0.1° (~9 km)",
                "temporal_support": "Hourly aggregated to daily local standard time (IST)",
                "completeness_pct": 100.0,
                "total_records": 760,
                "spatial_representation": "Shared regional gridded meteorological context over Mysuru; not independent ward-specific micro-sensors.",
                "variables": ["tmax_celsius", "tmin_celsius", "tmean_celsius", "relative_humidity_pct", "precipitation_mm", "wind_speed_ms"]
            },
            "validation_source": {
                "id": "nasa_power",
                "name": "NASA Prediction Of Worldwide Energy Resources (POWER)",
                "native_resolution": "0.5° x 0.625°",
                "temporal_support": "Daily observations",
                "completeness_pct": 100.0,
                "total_records": 760,
                "spatial_representation": "Regional coarse-grid meteorological reference.",
                "variables": ["tmax_celsius", "tmin_celsius", "tmean_celsius", "relative_humidity_pct", "precipitation_mm", "wind_speed_ms"]
            },
            "in_situ_reference": imd_meta,
            "inter_product_agreement": comparison_metrics,
            "cross_source_validation": comparison_metrics,
            "data_limitations": {
                "imd_daily_observations": "Actual continuous daily ground observations (760 days) were not downloaded from IMD Pune NDC; IMD Mysore station (43286) is provided as geographical and climate normals reference metadata only.",
                "cross_source_evaluation": "The comparison between ERA5-Land and NASA POWER represents inter-product / inter-reanalysis agreement, not independent ground-truth validation against in-situ station observations.",
                "ward_spatial_support": "Meteorological data represents shared regional gridded context across all 65 MCC wards. Individual wards do not have distinct weather stations; artificial ward-level microclimate differences are strictly avoided.",
                "exploratory_threshold": "The 32°C air temperature metric represents exploratory ambient 2m thermal days and is strictly distinct from Landsat radiometric LST and Random Forest urban heat hotspot classifications."
            },
            "physical_clarification": {
                "land_surface_temperature_definition": "Radiometric skin temperature of the topmost urban surface layer (roofs, roads, canopy) measured by Landsat TIRS at ~10:45 AM local solar time.",
                "air_temperature_definition": "Thermodynamic temperature of ambient air at standard 2-meter screen height measured by weather stations and atmospheric models.",
                "surface_to_air_contrast_definition": "Approximate Surface-to-Daily-Air-Temperature Contrast (ΔT = Mean Landsat LST - Daily Maximum Air Temperature). An exploratory comparison contrasting instantaneous morning skin temperature with afternoon maximum ambient air temperature. It is NOT a formally defined SUHI intensity measurement, which would require rural baseline reference subtractions.",
                "relationship": "During daytime, urban impervious surfaces absorb intense solar radiation, resulting in substantial positive surface-to-air contrasts."
            }
        }
        cls._cached_sources = sources_data
        return sources_data

    @classmethod
    def get_daily_weather(
        cls,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        date: Optional[str] = None,
        source: str = "era5_land"
    ) -> List[Dict[str, Any]]:
        """Returns daily weather records filtered by date or range."""
        path = WEATHER_DAILY_ERA5_PATH if source.lower() == "era5_land" else WEATHER_DAILY_NASA_PATH
        if not path.exists():
            return []

        if source.lower() == "era5_land":
            if cls._cached_daily_era5 is None:
                cls._cached_daily_era5 = pd.read_csv(path)
            df = cls._cached_daily_era5
        else:
            if cls._cached_daily_nasa is None:
                cls._cached_daily_nasa = pd.read_csv(path)
            df = cls._cached_daily_nasa

        if date:
            filtered = df[df["date"] == date]
        elif start_date and end_date:
            filtered = df[(df["date"] >= start_date) & (df["date"] <= end_date)]
        elif start_date:
            filtered = df[df["date"] >= start_date]
        elif end_date:
            filtered = df[df["date"] <= end_date]
        else:
            filtered = df

        return filtered.to_dict(orient="records")

    @classmethod
    def get_satellite_matched_weather(cls, date: Optional[str] = None) -> List[Dict[str, Any]]:
        """Returns concurrent weather context for Landsat overpass dates."""
        if not SATELLITE_WEATHER_MATCHED_PATH.exists():
            return []

        if cls._cached_matched is None:
            cls._cached_matched = pd.read_csv(SATELLITE_WEATHER_MATCHED_PATH)
        df = cls._cached_matched

        if date:
            filtered = df[df["acquisition_date"] == date]
        else:
            filtered = df

        return filtered.to_dict(orient="records")

    @classmethod
    def get_ward_spatial_support(cls, ward_no: Optional[str] = None) -> List[Dict[str, Any]]:
        """Returns weather spatial grid assignment and IMD station distance for MCC wards."""
        if not WEATHER_WARD_SUPPORT_PATH.exists():
            return []

        if cls._cached_ward_support is None:
            cls._cached_ward_support = pd.read_csv(WEATHER_WARD_SUPPORT_PATH)
        df = cls._cached_ward_support

        if ward_no:
            filtered = df[df["ward_no"].astype(str) == str(ward_no)]
        else:
            filtered = df

        return filtered.to_dict(orient="records")

    @classmethod
    def get_weather_aggregations(cls, granularity: str = "monthly") -> List[Dict[str, Any]]:
        """Returns monthly or seasonal weather aggregations."""
        if granularity.lower() == "seasonal":
            if not WEATHER_SEASONAL_ERA5_PATH.exists():
                return []
            if cls._cached_seasonal is None:
                cls._cached_seasonal = pd.read_csv(WEATHER_SEASONAL_ERA5_PATH)
            return cls._cached_seasonal.to_dict(orient="records")
        else:
            if not WEATHER_MONTHLY_ERA5_PATH.exists():
                return []
            if cls._cached_monthly is None:
                cls._cached_monthly = pd.read_csv(WEATHER_MONTHLY_ERA5_PATH)
            return cls._cached_monthly.to_dict(orient="records")
