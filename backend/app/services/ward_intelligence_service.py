import json
import logging
from typing import Dict, List, Optional, Any
import pandas as pd

from backend.app.config import (
    WARD_CLIMATE_INTELLIGENCE_PATH,
    WARD_SUMMARY_TABLE_PATH,
    WARD_RANKINGS_PATH,
    WARD_TIMESERIES_PATH,
    WARD_PLANNING_RECOMMENDATIONS_PATH
)

logger = logging.getLogger(__name__)

class WardIntelligenceService:
    _cached_profiles: Optional[List[Dict[str, Any]]] = None
    _cached_profile_by_ward_no: Optional[Dict[int, Dict[str, Any]]] = None
    _cached_profile_by_kgis_id: Optional[Dict[int, Dict[str, Any]]] = None
    _cached_summaries: Optional[List[Dict[str, Any]]] = None
    _cached_rankings: Optional[List[Dict[str, Any]]] = None
    _cached_timeseries: Optional[Dict[str, Any]] = None
    _cached_recommendations: Optional[Dict[int, Dict[str, Any]]] = None

    @classmethod
    def _ensure_profiles_loaded(cls):
        if cls._cached_profiles is not None:
            return

        if WARD_CLIMATE_INTELLIGENCE_PATH.exists():
            with open(WARD_CLIMATE_INTELLIGENCE_PATH, "r", encoding="utf-8") as f:
                cls._cached_profiles = json.load(f)
            
            cls._cached_profile_by_ward_no = {}
            cls._cached_profile_by_kgis_id = {}
            for p in cls._cached_profiles:
                wn = int(p["identity"]["ward_no"])
                kid = int(p["identity"]["kgis_ward_id"])
                cls._cached_profile_by_ward_no[wn] = p
                cls._cached_profile_by_kgis_id[kid] = p
        else:
            cls._cached_profiles = []
            cls._cached_profile_by_ward_no = {}
            cls._cached_profile_by_kgis_id = {}

    @classmethod
    def get_all_ward_summaries(cls) -> List[Dict[str, Any]]:
        """Returns summary metrics and rankings for all 65 MCC wards."""
        if cls._cached_summaries is not None:
            return cls._cached_summaries

        if WARD_SUMMARY_TABLE_PATH.exists():
            df = pd.read_csv(WARD_SUMMARY_TABLE_PATH)
            df = df.where(pd.notnull(df), None)
            cls._cached_summaries = df.to_dict(orient="records")
            return cls._cached_summaries
        return []

    @classmethod
    def get_ward_rankings(cls) -> List[Dict[str, Any]]:
        """Returns MCC comparative rankings table."""
        if cls._cached_rankings is not None:
            return cls._cached_rankings

        if WARD_RANKINGS_PATH.exists():
            df = pd.read_csv(WARD_RANKINGS_PATH)
            df = df.where(pd.notnull(df), None)
            cls._cached_rankings = df.to_dict(orient="records")
            return cls._cached_rankings
        return []

    @classmethod
    def get_ward_profile(cls, ward_identifier: int) -> Optional[Dict[str, Any]]:
        """
        Resolves ward profile by either ward_no (1-65) or kgis_ward_id (e.g. 6354-6484).
        """
        cls._ensure_profiles_loaded()
        if cls._cached_profile_by_ward_no and ward_identifier in cls._cached_profile_by_ward_no:
            return cls._cached_profile_by_ward_no[ward_identifier]
        if cls._cached_profile_by_kgis_id and ward_identifier in cls._cached_profile_by_kgis_id:
            return cls._cached_profile_by_kgis_id[ward_identifier]
        return None

    @classmethod
    def get_ward_timeseries(cls, ward_identifier: int) -> Optional[Dict[str, Any]]:
        """Returns date-wise timeseries records for a ward."""
        if cls._cached_timeseries is None:
            if WARD_TIMESERIES_PATH.exists():
                with open(WARD_TIMESERIES_PATH, "r", encoding="utf-8") as f:
                    cls._cached_timeseries = json.load(f)
            else:
                cls._cached_timeseries = {}

        profile = cls.get_ward_profile(ward_identifier)
        if not profile:
            return None
        
        ward_no = profile["identity"]["ward_no"]
        ward_no_str = str(ward_no)
        timeseries_list = cls._cached_timeseries.get(ward_no_str, [])
        return {
            "ward_no": ward_no,
            "ward_name": profile["identity"]["ward_name"],
            "kgis_ward_id": profile["identity"]["kgis_ward_id"],
            "total_observations": len(timeseries_list),
            "timeseries": timeseries_list
        }

    @classmethod
    def get_ward_interventions(cls, ward_identifier: int) -> Optional[Dict[str, Any]]:
        """Returns evidence-based planning interventions for a ward."""
        if cls._cached_recommendations is None:
            if WARD_PLANNING_RECOMMENDATIONS_PATH.exists():
                with open(WARD_PLANNING_RECOMMENDATIONS_PATH, "r", encoding="utf-8") as f:
                    raw_list = json.load(f)
                cls._cached_recommendations = {int(item["ward_no"]): item for item in raw_list}
            else:
                cls._cached_recommendations = {}

        profile = cls.get_ward_profile(ward_identifier)
        if not profile:
            return None

        ward_no = profile["identity"]["ward_no"]
        item = cls._cached_recommendations.get(ward_no)
        if not item:
            return None

        return {
            "ward_no": ward_no,
            "ward_name": profile["identity"]["ward_name"],
            "kgis_ward_id": profile["identity"]["kgis_ward_id"],
            "interventions": item.get("opportunities", []),
            "disclaimer": item.get("disclaimer", "Research-derived evidence-based planning opportunities.")
        }
