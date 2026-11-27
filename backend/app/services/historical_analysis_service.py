import json
import logging
from typing import Dict, List, Optional, Any
import numpy as np
import pandas as pd

from backend.app.config import (
    HISTORICAL_PERSISTENCE_SUMMARY_PATH,
    HISTORICAL_GI_STAR_SUMMARY_PATH,
    HISTORICAL_RF_VALIDATION_SUMMARY_PATH,
    HISTORICAL_RF_VALIDATION_BY_DATE_PATH,
    HISTORICAL_LANDCOVER_CHANGE_PATH,
    HISTORICAL_WATERBODIES_PATH,
    HISTORICAL_WARD_INTERMEDIATE_PATH,
    HISTORICAL_URBAN_PERIURBAN_PATH,
    HISTORICAL_CORRELATIONS_PATH
)

logger = logging.getLogger(__name__)

class HistoricalAnalysisService:
    _cached_persistence: Optional[List[Dict[str, Any]]] = None
    _cached_gi_star: Optional[List[Dict[str, Any]]] = None
    _cached_rf_summary: Optional[List[Dict[str, Any]]] = None
    _cached_rf_by_date: Optional[List[Dict[str, Any]]] = None
    _cached_landcover: Optional[List[Dict[str, Any]]] = None
    _cached_waterbodies: Optional[List[Dict[str, Any]]] = None
    _cached_ward_intermediate: Optional[List[Dict[str, Any]]] = None
    _cached_urban_periurban: Optional[List[Dict[str, Any]]] = None
    _cached_correlations: Optional[List[Dict[str, Any]]] = None

    @classmethod
    def get_persistence_summary(cls) -> List[Dict[str, Any]]:
        """Returns multi-temporal hotspot persistence category areas."""
        if cls._cached_persistence is None and HISTORICAL_PERSISTENCE_SUMMARY_PATH.exists():
            df = pd.read_csv(HISTORICAL_PERSISTENCE_SUMMARY_PATH)
            cls._cached_persistence = df.replace({np.nan: None}).to_dict(orient="records")
        return cls._cached_persistence or []

    @classmethod
    def get_gi_star_summary(cls) -> List[Dict[str, Any]]:
        """Returns Getis-Ord Gi* spatial clustering statistics for the historical composite."""
        if cls._cached_gi_star is None and HISTORICAL_GI_STAR_SUMMARY_PATH.exists():
            df = pd.read_csv(HISTORICAL_GI_STAR_SUMMARY_PATH)
            cls._cached_gi_star = df.to_dict(orient="records")
        return cls._cached_gi_star or []

    @classmethod
    def get_model_validation_summary(cls) -> Dict[str, Any]:
        """Returns Random Forest temporal transferability validation metrics (2024–2026)."""
        if cls._cached_rf_summary is None and HISTORICAL_RF_VALIDATION_SUMMARY_PATH.exists():
            df_sum = pd.read_csv(HISTORICAL_RF_VALIDATION_SUMMARY_PATH)
            cls._cached_rf_summary = df_sum.to_dict(orient="records")
        if cls._cached_rf_by_date is None and HISTORICAL_RF_VALIDATION_BY_DATE_PATH.exists():
            df_date = pd.read_csv(HISTORICAL_RF_VALIDATION_BY_DATE_PATH)
            cls._cached_rf_by_date = df_date.to_dict(orient="records")
        return {
            "model_name": "random_forest_final_step10_8",
            "model_sha256": "4cb736e53c66c78dbbcbc1cf7ca3ac965af01f1c7fae829502649b018e127280",
            "study_period": "2024-09-01 to 2026-09-30 (25 representative monthly dates)",
            "summary_metrics": cls._cached_rf_summary or [],
            "date_metrics": cls._cached_rf_by_date or []
        }

    @classmethod
    def get_landcover_change_summary(cls) -> List[Dict[str, Any]]:
        """Returns exploratory spectral-index dynamics across consistent seasonal periods."""
        if cls._cached_landcover is None and HISTORICAL_LANDCOVER_CHANGE_PATH.exists():
            df = pd.read_csv(HISTORICAL_LANDCOVER_CHANGE_PATH)
            cls._cached_landcover = df.to_dict(orient="records")
        return cls._cached_landcover or []

    @classmethod
    def get_waterbodies_investigation(cls) -> List[Dict[str, Any]]:
        """Returns seasonal surface extent and thermal conditions for major Mysuru lakes."""
        if cls._cached_waterbodies is None and HISTORICAL_WATERBODIES_PATH.exists():
            df = pd.read_csv(HISTORICAL_WATERBODIES_PATH)
            cls._cached_waterbodies = df.replace({np.nan: None}).to_dict(orient="records")
        return cls._cached_waterbodies or []

    @classmethod
    def get_urban_periurban_comparison(cls) -> List[Dict[str, Any]]:
        """Returns municipal (MCC) vs. peri-urban thermal and spectral comparisons."""
        if cls._cached_urban_periurban is None and HISTORICAL_URBAN_PERIURBAN_PATH.exists():
            df = pd.read_csv(HISTORICAL_URBAN_PERIURBAN_PATH)
            cls._cached_urban_periurban = df.replace({np.nan: None}).to_dict(orient="records")
        return cls._cached_urban_periurban or []

    @classmethod
    def get_correlation_summary(cls) -> List[Dict[str, Any]]:
        """Returns spatial correlations between LST, NDVI, and NDBI across observation dates."""
        if cls._cached_correlations is None and HISTORICAL_CORRELATIONS_PATH.exists():
            df = pd.read_csv(HISTORICAL_CORRELATIONS_PATH)
            cls._cached_correlations = df.to_dict(orient="records")
        return cls._cached_correlations or []

    @classmethod
    def get_ward_intermediate_summary(cls, ward_no: Optional[str] = None) -> List[Dict[str, Any]]:
        """Returns intermediate ward-level metrics across all 65 MCC administrative wards."""
        if cls._cached_ward_intermediate is None and HISTORICAL_WARD_INTERMEDIATE_PATH.exists():
            df = pd.read_csv(HISTORICAL_WARD_INTERMEDIATE_PATH)
            cls._cached_ward_intermediate = df.replace({np.nan: None}).to_dict(orient="records")
        if ward_no and cls._cached_ward_intermediate:
            return [w for w in cls._cached_ward_intermediate if str(w.get("ward_no")) == str(ward_no)]
        return cls._cached_ward_intermediate or []
