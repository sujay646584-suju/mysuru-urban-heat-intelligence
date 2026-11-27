import os
import rasterio
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, Any, Optional

from ..config import (
    DATA_STEP9_DIR, DATA_STEP10_DIR, DATA_REAL_DIR, RESULTS_STEP10_DIR,
    DATA_LANDSAT_SCENES_DIR, DATA_LANDSAT_MONTHLY_DIR, DATA_LANDSAT_SEASONAL_DIR,
    DATA_LANDSAT_PREDICTIONS_DIR,
    PERSISTENCE_AREAS_PATH, OBSERVATION_DATES, USE_CANDIDATE_DATA
)
from .metadata_service import MetadataService
from ..schemas.responses import (
    ZonalStatisticsResponse, HotspotStatisticsResponse,
    PersistenceStatisticsResponse, PersistenceCategoryItem,
    GiStarStatisticsResponse, GiStarClusterItem
)

# Authoritative Landsat 30m Pixel Area in UTM Zone 43N: 30m x 30m = 900 m² = 0.0009 km²
PIXEL_AREA_KM2 = 0.0009

class StatisticsService:
    LAYER_UNITS = {
        "lst": "°C",
        "ndvi": "Index",
        "ndbi": "Index",
        "rf_prob": "Probability",
        "rf_class": "Class",
        "persistence": "Recurrence",
        "continuous_persistence": "Recurrence",
        "categorical_persistence": "Category",
        "gi_star": "z-score",
        "gi_star_statistic": "z-score",
        "gi_star_clustering": "Cluster",
        "built_mask": "Mask",
        "ref_label": "Class",
    }

    @staticmethod
    def _resolve_raster_path(layer: str, date: Optional[str] = None, candidate: bool = False) -> Path:
        if candidate:
            valid_dates = [d["date"] for d in MetadataService.get_observation_dates()]
            if layer in ["lst", "ndvi", "ndbi"]:
                if not date or date not in valid_dates:
                    raise ValueError(f"Date '{date}' is invalid for layer '{layer}'")
                for candidate_path in [
                    DATA_REAL_DIR / f"{layer}_{date}.tif",
                    DATA_LANDSAT_SCENES_DIR / f"{layer}_{date}.tif",
                    DATA_LANDSAT_MONTHLY_DIR / f"{layer}_{date}.tif",
                    DATA_LANDSAT_SEASONAL_DIR / f"{layer}_{date}.tif",
                ]:
                    if candidate_path.exists():
                        return candidate_path
                return DATA_REAL_DIR / f"{layer}_{date}.tif"

            elif layer in ["valid", "ref_label"]:
                if not date or date not in valid_dates:
                    raise ValueError(f"Date '{date}' is invalid for layer '{layer}'")
                for candidate_path in [
                    DATA_REAL_DIR / f"valid_{date}.tif",
                    DATA_LANDSAT_SCENES_DIR / f"valid_{date}.tif",
                    DATA_LANDSAT_MONTHLY_DIR / f"valid_{date}.tif",
                ]:
                    if candidate_path.exists():
                        return candidate_path
                return DATA_REAL_DIR / f"valid_{date}.tif"

            elif layer in ["rf_prob", "rf_class"]:
                if not date or date not in valid_dates:
                    raise ValueError(f"Date '{date}' is invalid for layer '{layer}'")
                for candidate_path in [
                    DATA_REAL_DIR / "predictions" / f"{layer}_{date}.tif",
                    DATA_LANDSAT_PREDICTIONS_DIR / f"{layer}_{date}.tif",
                ]:
                    if candidate_path.exists():
                        return candidate_path
                return DATA_REAL_DIR / "predictions" / f"{layer}_{date}.tif"

            elif layer in ["persistence", "continuous_persistence"]:
                if date == "categorical":
                    return DATA_REAL_DIR / "persistence" / "categorical_persistence_30m.tif"
                return DATA_REAL_DIR / "persistence" / "continuous_persistence_30m.tif"

            elif layer == "categorical_persistence":
                return DATA_REAL_DIR / "persistence" / "categorical_persistence_30m.tif"

            elif layer in ["gi_star", "gi_star_statistic"]:
                if date == "clustering":
                    return DATA_REAL_DIR / "clusters" / "gi_star_clustering_30m.tif"
                return DATA_REAL_DIR / "clusters" / "gi_star_statistic_30m.tif"

            elif layer == "gi_star_clustering":
                return DATA_REAL_DIR / "clusters" / "gi_star_clustering_30m.tif"

            elif layer == "built_mask":
                return DATA_STEP9_DIR / "built_mask_30m.tif"

            else:
                raise ValueError(f"Unknown layer type '{layer}'")
        else:
            if layer in ["lst", "ndvi", "ndbi", "ref_label"]:
                if not date or date not in OBSERVATION_DATES:
                    raise ValueError(f"Date '{date}' is invalid for layer '{layer}'")
                return DATA_STEP10_DIR / f"{layer}_30m_{date}.tif"

            elif layer in ["rf_prob", "rf_class"]:
                if not date or date not in OBSERVATION_DATES:
                    raise ValueError(f"Date '{date}' is invalid for layer '{layer}'")
                return RESULTS_STEP10_DIR / f"{layer}_30m_{date}.tif"

            elif layer in ["persistence", "continuous_persistence"]:
                if date == "categorical":
                    return RESULTS_STEP10_DIR / "categorical_persistence_30m.tif"
                return RESULTS_STEP10_DIR / "continuous_persistence_30m.tif"

            elif layer == "categorical_persistence":
                return RESULTS_STEP10_DIR / "categorical_persistence_30m.tif"

            elif layer in ["gi_star", "gi_star_statistic"]:
                if date == "clustering":
                    return RESULTS_STEP10_DIR / "gi_star_clustering_30m.tif"
                return RESULTS_STEP10_DIR / "gi_star_statistic_30m.tif"

            elif layer == "gi_star_clustering":
                return RESULTS_STEP10_DIR / "gi_star_clustering_30m.tif"

            elif layer == "built_mask":
                return DATA_STEP9_DIR / "built_mask_30m.tif"

            else:
                raise ValueError(f"Unknown layer type '{layer}'")

    @staticmethod
    def get_zonal_statistics(layer: str, date: Optional[str] = None, candidate: Optional[bool] = None) -> ZonalStatisticsResponse:
        is_candidate = USE_CANDIDATE_DATA if candidate is None else candidate
        raster_path = StatisticsService._resolve_raster_path(layer, date, candidate=is_candidate)
        if not raster_path.exists():
            raise FileNotFoundError(f"Authoritative raster file missing: {raster_path}")

        with rasterio.open(raster_path) as src:
            arr = src.read(1)
            nodata_val = src.nodata

            # Robust NoData & invalid value filtering:
            # 1. Floating-point: exclude NaN, Inf, and negative sentinel NoData (-9999.0 / < -9000.0)
            if np.issubdtype(arr.dtype, np.floating):
                mask = ~np.isnan(arr) & ~np.isinf(arr)
                mask = mask & (arr != -9999.0) & (arr > -9000.0)
            else:
                mask = np.ones(arr.shape, dtype=bool)

            # 2. Byte / uint8 rasters: exclude 255 (standard geospatial uint8 NoData sentinel)
            if arr.dtype == np.uint8:
                mask = mask & (arr != 255)

            # 3. Source metadata nodata if specified
            if nodata_val is not None:
                mask = mask & (arr != nodata_val)

            valid_arr = arr[mask]
            total_pixels = int(arr.size)
            valid_pixels = int(valid_arr.size)
            nodata_pixels = total_pixels - valid_pixels

            # Calculate pixel area in km² using 30m pixel resolution (0.0009 km²)
            area_km2 = float(valid_pixels * PIXEL_AREA_KM2)
            valid_coverage_pct = round((valid_pixels / total_pixels) * 100.0, 2) if total_pixels > 0 else 0.0

            if valid_pixels == 0:
                coverage_status = "no_valid_data"
                min_val = max_val = mean_val = std_val = None
            else:
                if valid_coverage_pct < 25.0:
                    coverage_status = "insufficient_coverage"
                elif valid_coverage_pct < 50.0:
                    coverage_status = "partial_coverage"
                else:
                    coverage_status = "adequate_coverage"
                min_val = round(float(np.min(valid_arr)), 4)
                max_val = round(float(np.max(valid_arr)), 4)
                mean_val = round(float(np.mean(valid_arr)), 4)
                std_val = round(float(np.std(valid_arr)), 4)

        unit = StatisticsService.LAYER_UNITS.get(layer, "")

        return ZonalStatisticsResponse(
            layer=layer,
            date=date,
            min=min_val,
            max=max_val,
            mean=mean_val,
            std=std_val,
            valid_pixels=valid_pixels,
            nodata_pixels=nodata_pixels,
            total_pixels=total_pixels,
            valid_coverage_pct=valid_coverage_pct,
            coverage_status=coverage_status,
            area_km2=round(area_km2, 3),
            unit=unit
        )

    @staticmethod
    def get_hotspot_statistics(date: str, candidate: Optional[bool] = None) -> HotspotStatisticsResponse:
        is_candidate = USE_CANDIDATE_DATA if candidate is None else candidate
        rf_class_path = StatisticsService._resolve_raster_path("rf_class", date, candidate=is_candidate)
        if not rf_class_path.exists():
            raise FileNotFoundError(f"RF Class raster missing for date {date}: {rf_class_path}")

        with rasterio.open(rf_class_path) as src:
            arr = src.read(1)
            nodata_val = src.nodata

            if np.issubdtype(arr.dtype, np.floating):
                valid_mask = ~np.isnan(arr) & ~np.isinf(arr) & (arr != -9999.0) & (arr > -9000.0)
            else:
                valid_mask = np.ones(arr.shape, dtype=bool)

            if arr.dtype == np.uint8:
                valid_mask = valid_mask & (arr != 255)

            if nodata_val is not None:
                valid_mask = valid_mask & (arr != nodata_val)

            hotspot_count = int(np.sum((arr == 1) & valid_mask))
            non_hotspot_count = int(np.sum((arr == 0) & valid_mask))
            total_built = hotspot_count + non_hotspot_count

            hotspot_area = float(hotspot_count * PIXEL_AREA_KM2)
            non_hotspot_area = float(non_hotspot_count * PIXEL_AREA_KM2)
            total_built_area = float(total_built * PIXEL_AREA_KM2)
            hotspot_pct = (hotspot_count / total_built * 100.0) if total_built > 0 else 0.0

        return HotspotStatisticsResponse(
            date=date,
            total_built_pixels=total_built,
            hotspot_pixels=hotspot_count,
            non_hotspot_pixels=non_hotspot_count,
            hotspot_area_km2=round(hotspot_area, 3),
            non_hotspot_area_km2=round(non_hotspot_area, 3),
            total_built_area_km2=round(total_built_area, 3),
            hotspot_percentage=round(hotspot_pct, 2)
        )

    @staticmethod
    def get_persistence_statistics(candidate: Optional[bool] = None) -> PersistenceStatisticsResponse:
        is_candidate = USE_CANDIDATE_DATA if candidate is None else candidate
        if not is_candidate and PERSISTENCE_AREAS_PATH.exists():
            df = pd.read_csv(PERSISTENCE_AREAS_PATH)
            categories = []
            total_area = float(df['area_km2_utm43n'].sum())
            color_map = {
                "Category 1: 0% Recurrence (Never Hotspot)": "#1e293b",
                "Category 2: >0-25% Recurrence (Low)": "#06b6d4",
                "Category 3: >25-50% Recurrence (Moderate)": "#facc15",
                "Category 4: >50-75% Recurrence (High)": "#fb923c",
                "Category 5: >75-100% Recurrence (Persistent / Chronic)": "#ef4444",
                # Fallback keys if short names used
                "None (0 obs)": "#1e293b",
                "Transient (1-2 obs)": "#facc15",
                "Moderate (3-4 obs)": "#fb923c",
                "Persistent (5-8 obs)": "#ef4444"
            }
            range_map = {
                "None (0 obs)": "0",
                "Transient (1-2 obs)": "1-2",
                "Moderate (3-4 obs)": "3-4",
                "Persistent (5-8 obs)": "5-8"
            }
            for _, row in df.iterrows():
                cat_name = str(row['category_name'])
                area = float(row['area_km2_utm43n'])
                pct = float(row['pct_of_valid_persistence_domain'])
                categories.append(PersistenceCategoryItem(
                    category=cat_name,
                    obs_count_range=range_map.get(cat_name, str(row.get('recurrence_range', 'N/A'))),
                    area_km2=round(area, 3),
                    percentage=round(pct, 2),
                    color_hex=color_map.get(cat_name, "#06b6d4")
                ))
            return PersistenceStatisticsResponse(
                total_built_area_km2=round(total_area, 3),
                categories=categories
            )

        # Candidate or raster computation fallback
        raster_path = (DATA_REAL_DIR / "persistence" / "categorical_persistence_30m.tif") if is_candidate else (RESULTS_STEP10_DIR / "categorical_persistence_30m.tif")
        if not raster_path.exists():
            raise FileNotFoundError(f"Categorical persistence raster missing: {raster_path}")

        with rasterio.open(raster_path) as src:
            arr = src.read(1)
            valid_mask = (arr != 255) & (~np.isnan(arr))
            if src.nodata is not None:
                valid_mask = valid_mask & (arr != src.nodata)

            c1 = int(np.sum((arr == 1) & valid_mask))
            c2 = int(np.sum((arr == 2) & valid_mask))
            c3 = int(np.sum((arr == 3) & valid_mask))
            c4 = int(np.sum((arr == 4) & valid_mask))
            c5 = int(np.sum((arr == 5) & valid_mask))
            total = c1 + c2 + c3 + c4 + c5
            tot_area = total * PIXEL_AREA_KM2

            return PersistenceStatisticsResponse(
                total_built_area_km2=round(tot_area, 3),
                categories=[
                    PersistenceCategoryItem(category="Category 1: 0% Recurrence (Never Hotspot)", obs_count_range="0%", area_km2=round(c1*PIXEL_AREA_KM2, 3), percentage=round(c1/total*100, 2) if total>0 else 0.0, color_hex="#1e293b"),
                    PersistenceCategoryItem(category="Category 2: >0-25% Recurrence (Low)", obs_count_range=">0-25%", area_km2=round(c2*PIXEL_AREA_KM2, 3), percentage=round(c2/total*100, 2) if total>0 else 0.0, color_hex="#06b6d4"),
                    PersistenceCategoryItem(category="Category 3: >25-50% Recurrence (Moderate)", obs_count_range=">25-50%", area_km2=round(c3*PIXEL_AREA_KM2, 3), percentage=round(c3/total*100, 2) if total>0 else 0.0, color_hex="#facc15"),
                    PersistenceCategoryItem(category="Category 4: >50-75% Recurrence (High)", obs_count_range=">50-75%", area_km2=round(c4*PIXEL_AREA_KM2, 3), percentage=round(c4/total*100, 2) if total>0 else 0.0, color_hex="#fb923c"),
                    PersistenceCategoryItem(category="Category 5: >75-100% Recurrence (Persistent / Chronic)", obs_count_range=">75-100%", area_km2=round(c5*PIXEL_AREA_KM2, 3), percentage=round(c5/total*100, 2) if total>0 else 0.0, color_hex="#ef4444")
                ]
            )

    @staticmethod
    def get_gi_star_statistics(candidate: Optional[bool] = None) -> GiStarStatisticsResponse:
        is_candidate = USE_CANDIDATE_DATA if candidate is None else candidate
        raster_path = (DATA_REAL_DIR / "clusters" / "gi_star_clustering_30m.tif") if is_candidate else (RESULTS_STEP10_DIR / "gi_star_clustering_30m.tif")
        if not raster_path.exists():
            raise FileNotFoundError(f"Gi* clustering raster missing: {raster_path}")

        with rasterio.open(raster_path) as src:
            arr = src.read(1)
            valid_mask = (arr != 255) & (~np.isnan(arr))
            if src.nodata is not None:
                valid_mask = valid_mask & (arr != src.nodata)

            if is_candidate:
                # Candidate FDR-adjusted clustering: 1 = Hotspot, 2 = Coldspot, 0 = Not Significant
                c_hot = int(np.sum((arr == 1) & valid_mask))
                c_cold = int(np.sum((arr == 2) & valid_mask))
                c_ns = int(np.sum((arr == 0) & valid_mask))
                total = c_hot + c_cold + c_ns
                tot_area = total * PIXEL_AREA_KM2

                return GiStarStatisticsResponse(
                    total_built_area_km2=round(tot_area, 3),
                    total_nodes=total,
                    clusters=[
                        GiStarClusterItem(cluster_type="Significant Hotspot Cluster (pFDR < 0.05)", confidence_level="FDR p<0.05", area_km2=round(c_hot*PIXEL_AREA_KM2, 3), percentage=round(c_hot/total*100, 2) if total>0 else 0.0, color_hex="#f46d43"),
                        GiStarClusterItem(cluster_type="Significant Coldspot Cluster (pFDR < 0.05)", confidence_level="FDR p<0.05", area_km2=round(c_cold*PIXEL_AREA_KM2, 3), percentage=round(c_cold/total*100, 2) if total>0 else 0.0, color_hex="#38bdf8"),
                        GiStarClusterItem(cluster_type="Not Statistically Significant", confidence_level="pFDR >= 0.05", area_km2=round(c_ns*PIXEL_AREA_KM2, 3), percentage=round(c_ns/total*100, 2) if total>0 else 0.0, color_hex="#1e293b")
                    ]
                )
            else:
                c_99 = int(np.sum((arr == 3) & valid_mask))
                c_95 = int(np.sum((arr == 2) & valid_mask))
                c_90 = int(np.sum((arr == 1) & valid_mask))
                c_ns = int(np.sum((arr == 0) & valid_mask))
                c_cs = int(np.sum((arr < 0) & valid_mask))
                total = c_99 + c_95 + c_90 + c_ns + c_cs
                tot_area = total * PIXEL_AREA_KM2

                return GiStarStatisticsResponse(
                    total_built_area_km2=round(tot_area, 3),
                    total_nodes=total,
                    clusters=[
                        GiStarClusterItem(cluster_type="Hotspot 99% Confidence", confidence_level="99%", area_km2=round(c_99*PIXEL_AREA_KM2, 3), percentage=round(c_99/total*100, 2), color_hex="#990000"),
                        GiStarClusterItem(cluster_type="Hotspot 95% Confidence", confidence_level="95%", area_km2=round(c_95*PIXEL_AREA_KM2, 3), percentage=round(c_95/total*100, 2), color_hex="#d73027"),
                        GiStarClusterItem(cluster_type="Hotspot 90% Confidence", confidence_level="90%", area_km2=round(c_90*PIXEL_AREA_KM2, 3), percentage=round(c_90/total*100, 2), color_hex="#f46d43"),
                        GiStarClusterItem(cluster_type="Coldspot Cluster", confidence_level="90-99%", area_km2=round(c_cs*PIXEL_AREA_KM2, 3), percentage=round(c_cs/total*100, 2), color_hex="#38bdf8"),
                        GiStarClusterItem(cluster_type="Not Significant", confidence_level="N/A", area_km2=round(c_ns*PIXEL_AREA_KM2, 3), percentage=round(c_ns/total*100, 2), color_hex="#1e293b")
                    ]
                )
