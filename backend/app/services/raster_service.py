import os
import io
import hashlib
import numpy as np
import rasterio
from rasterio.transform import from_bounds as transform_from_bounds
from rasterio.windows import from_bounds as window_from_bounds
from PIL import Image
import matplotlib
from pathlib import Path
from typing import Optional, Dict, Any, List
from pyproj import Transformer

from ..config import (
    TILE_CACHE_DIR, DATA_STEP9_DIR, DATA_STEP10_DIR, DATA_REAL_DIR,
    DATA_LANDSAT_SCENES_DIR, DATA_LANDSAT_MONTHLY_DIR, DATA_LANDSAT_SEASONAL_DIR,
    DATA_LANDSAT_PREDICTIONS_DIR,
    RESULTS_STEP10_DIR, OBSERVATION_DATES, USE_CANDIDATE_DATA
)
from ..utils.crs import tile_to_wgs84_bbox
from ..schemas.responses import PointLayerSample, PointQueryResponse

class RasterService:
    # Authoritative WGS84 Spatial Grid for Mysuru Urban Study Area
    GRID_WEST = 76.55
    GRID_SOUTH = 12.20
    GRID_EAST = 76.78
    GRID_NORTH = 12.40
    GRID_WIDTH = 853
    GRID_HEIGHT = 742
    GRID_TRANSFORM = transform_from_bounds(GRID_WEST, GRID_SOUTH, GRID_EAST, GRID_NORTH, GRID_WIDTH, GRID_HEIGHT)

    @staticmethod
    def get_tile_png(layer: str, date_or_key: str, z: int, x: int, y: int, candidate: Optional[bool] = None) -> bytes:
        is_candidate = USE_CANDIDATE_DATA if candidate is None else candidate

        # Check LRU disk cache with candidate/production prefix to avoid cross-contamination
        cache_key = f"{'cand_v1' if is_candidate else 'v3'}_{layer}_{date_or_key}_{z}_{x}_{y}.png"
        cache_file = TILE_CACHE_DIR / cache_key
        if cache_file.exists():
            with open(cache_file, "rb") as f:
                return f.read()

        # Resolve GeoTIFF raster path
        raster_path = RasterService._resolve_raster_path(layer, date_or_key, candidate=is_candidate)
        if not raster_path.exists():
            raise FileNotFoundError(f"Raster file missing for layer '{layer}' and date/key '{date_or_key}': {raster_path}")

        # Calculate bounding box in WGS84
        min_lng, min_lat, max_lng, max_lat = tile_to_wgs84_bbox(z, x, y)

        # Read GeoTIFF window using Rasterio
        png_bytes = RasterService._render_tile_from_geotiff(raster_path, layer, min_lng, min_lat, max_lng, max_lat)

        # Save to disk cache
        try:
            with open(cache_file, "wb") as f:
                f.write(png_bytes)
        except Exception:
            pass  # Non-blocking cache write failure fallback

        return png_bytes

    @staticmethod
    def _resolve_raster_path(layer: str, date_or_key: str, candidate: bool = False) -> Path:
        # Prevent arbitrary path navigation
        if ".." in layer or ".." in date_or_key or "/" in layer or "\\" in layer or "/" in date_or_key or "\\" in date_or_key:
            raise ValueError(f"Invalid characters in layer '{layer}' or date/key '{date_or_key}'")

        if candidate:
            if layer in ["lst", "ndvi", "ndbi"]:
                real_p = DATA_REAL_DIR / f"{layer}_{date_or_key}.tif"
                if real_p.exists():
                    return real_p
                scene_p = DATA_LANDSAT_SCENES_DIR / f"{layer}_{date_or_key}.tif"
                if scene_p.exists():
                    return scene_p
                monthly_p = DATA_LANDSAT_MONTHLY_DIR / f"{layer}_{date_or_key}.tif"
                if monthly_p.exists():
                    return monthly_p
                seasonal_p = DATA_LANDSAT_SEASONAL_DIR / f"{layer}_{date_or_key}.tif"
                if seasonal_p.exists():
                    return seasonal_p
                return real_p
            elif layer in ["valid", "ref_label"]:
                real_p = DATA_REAL_DIR / f"valid_{date_or_key}.tif"
                if real_p.exists():
                    return real_p
                scene_p = DATA_LANDSAT_SCENES_DIR / f"valid_{date_or_key}.tif"
                if scene_p.exists():
                    return scene_p
                monthly_p = DATA_LANDSAT_MONTHLY_DIR / f"valid_{date_or_key}.tif"
                if monthly_p.exists():
                    return monthly_p
                return real_p
            elif layer in ["rf_prob", "rf_class"]:
                real_p = DATA_REAL_DIR / "predictions" / f"{layer}_{date_or_key}.tif"
                if real_p.exists():
                    return real_p
                hist_p = DATA_LANDSAT_PREDICTIONS_DIR / f"{layer}_{date_or_key}.tif"
                if hist_p.exists():
                    return hist_p
                return real_p
            elif layer == "persistence":
                if date_or_key == "categorical":
                    return DATA_REAL_DIR / "persistence" / "categorical_persistence_30m.tif"
                elif date_or_key == "observation_count":
                    return DATA_REAL_DIR / "persistence" / "valid_observation_count_30m.tif"
                elif date_or_key == "eligibility":
                    return DATA_REAL_DIR / "persistence" / "persistence_eligibility_mask_30m.tif"
                else:
                    return DATA_REAL_DIR / "persistence" / "continuous_persistence_30m.tif"
            elif layer == "gi_star":
                if date_or_key == "clustering":
                    return DATA_REAL_DIR / "clusters" / "gi_star_clustering_30m.tif"
                elif date_or_key == "pvalue_fdr":
                    return DATA_REAL_DIR / "clusters" / "gi_star_pvalue_fdr_30m.tif"
                else:
                    return DATA_REAL_DIR / "clusters" / "gi_star_statistic_30m.tif"
            elif layer == "built_mask":
                return DATA_STEP9_DIR / "built_mask_30m.tif"
            else:
                raise ValueError(f"Unsupported tile layer type '{layer}'")
        else:
            if layer in ["lst", "ndvi", "ndbi", "ref_label"]:
                return DATA_STEP10_DIR / f"{layer}_30m_{date_or_key}.tif"
            elif layer in ["rf_prob", "rf_class"]:
                return RESULTS_STEP10_DIR / f"{layer}_30m_{date_or_key}.tif"
            elif layer == "persistence":
                if date_or_key == "categorical":
                    return RESULTS_STEP10_DIR / "categorical_persistence_30m.tif"
                return RESULTS_STEP10_DIR / "continuous_persistence_30m.tif"
            elif layer == "gi_star":
                if date_or_key == "clustering":
                    return RESULTS_STEP10_DIR / "gi_star_clustering_30m.tif"
                return RESULTS_STEP10_DIR / "gi_star_statistic_30m.tif"
            elif layer == "built_mask":
                return DATA_STEP9_DIR / "built_mask_30m.tif"
            else:
                raise ValueError(f"Unsupported tile layer type '{layer}'")

    @staticmethod
    def _render_tile_from_geotiff(raster_path: Path, layer: str, min_lng: float, min_lat: float, max_lng: float, max_lat: float) -> bytes:
        west = RasterService.GRID_WEST
        south = RasterService.GRID_SOUTH
        east = RasterService.GRID_EAST
        north = RasterService.GRID_NORTH

        # Check if requested tile intersects the authoritative raster extent in WGS84
        if max_lng <= west or min_lng >= east or max_lat <= south or min_lat >= north:
            return RasterService._create_empty_transparent_png()

        # Window extraction using authoritative WGS84 geotransform
        window = window_from_bounds(min_lng, min_lat, max_lng, max_lat, transform=RasterService.GRID_TRANSFORM)

        # Nearest-neighbor resampling strictly preserves source pixel values without edge-erosion or NaN contamination
        resampling = rasterio.enums.Resampling.nearest
        try:
            with rasterio.open(raster_path) as src:
                fill_val = np.nan if np.issubdtype(src.dtypes[0], np.floating) else (255 if src.dtypes[0] == np.uint8 else 0)
                arr = src.read(1, window=window, out_shape=(256, 256), resampling=resampling, boundless=True, fill_value=fill_val)
                nodata = src.nodata
        except Exception:
            return RasterService._create_empty_transparent_png()

        if arr is None or arr.size == 0:
            return RasterService._create_empty_transparent_png()

        # Mask NoData
        if np.issubdtype(arr.dtype, np.floating):
            valid_mask = ~np.isnan(arr) & ~np.isinf(arr) & (arr != -9999.0) & (arr > -9000.0)
        else:
            valid_mask = np.ones(arr.shape, dtype=bool)

        if arr.dtype == np.uint8:
            valid_mask = valid_mask & (arr != 255)

        if nodata is not None:
            valid_mask = valid_mask & (arr != nodata)

        if not np.any(valid_mask):
            return RasterService._create_empty_transparent_png()

        # Render RGBA image based on layer colormap
        rgba = np.zeros((256, 256, 4), dtype=np.uint8)

        if layer == "lst":
            # LST temperature scale: 30°C to 55°C
            safe_arr = np.where(valid_mask, arr, 30.0)
            norm = np.clip((safe_arr - 30.0) / (55.0 - 30.0), 0.0, 1.0)
            cmap = matplotlib.colormaps['YlOrRd']
            colored = (cmap(norm) * 255).astype(np.uint8)
            rgba[valid_mask] = colored[valid_mask]
            rgba[~valid_mask] = [0, 0, 0, 0]

        elif layer == "ndvi":
            # NDVI scale: -0.2 to +0.8
            safe_arr = np.where(valid_mask, arr, -0.2)
            norm = np.clip((safe_arr - (-0.2)) / (0.8 - (-0.2)), 0.0, 1.0)
            cmap = matplotlib.colormaps['YlGn']
            colored = (cmap(norm) * 255).astype(np.uint8)
            rgba[valid_mask] = colored[valid_mask]
            rgba[~valid_mask] = [0, 0, 0, 0]

        elif layer == "ndbi":
            # NDBI scale: -0.4 to +0.6
            safe_arr = np.where(valid_mask, arr, -0.4)
            norm = np.clip((safe_arr - (-0.4)) / (0.6 - (-0.4)), 0.0, 1.0)
            cmap = matplotlib.colormaps['YlOrBr']
            colored = (cmap(norm) * 255).astype(np.uint8)
            rgba[valid_mask] = colored[valid_mask]
            rgba[~valid_mask] = [0, 0, 0, 0]

        elif layer == "rf_prob":
            # RF Probability: 0.0 to 1.0
            safe_arr = np.where(valid_mask, arr, 0.0)
            norm = np.clip(safe_arr, 0.0, 1.0)
            cmap = matplotlib.colormaps['Reds']
            colored = (cmap(norm) * 255).astype(np.uint8)
            # Make low probabilities translucent
            alpha = (norm * 255).astype(np.uint8)
            colored[:, :, 3] = alpha
            rgba[valid_mask] = colored[valid_mask]
            rgba[~valid_mask] = [0, 0, 0, 0]

        elif layer == "rf_class":
            # Binary Hotspot Mask: 1 = Red (#dc2626), 0 = Transparent
            hotspot_mask = (arr == 1) & valid_mask
            rgba[hotspot_mask] = [220, 38, 38, 200]  # Crimson Red with 78% opacity
            rgba[~hotspot_mask] = [0, 0, 0, 0]

        elif layer == "persistence":
            if np.issubdtype(arr.dtype, np.floating):
                # Continuous Persistence: 0.0 to 1.0
                norm = np.clip(arr, 0.0, 1.0)
                cmap = matplotlib.colormaps['YlOrRd']
                colored = (cmap(norm) * 255).astype(np.uint8)
                rgba[valid_mask] = colored[valid_mask]
                rgba[~valid_mask] = [0, 0, 0, 0]
            else:
                # 5-Tier Categorical Persistence:
                # 5 = >75-100% Recurrence (Chronic / Persistent): Red #ef4444
                # 4 = >50-75% Recurrence (High): Orange #fb923c
                # 3 = >25-50% Recurrence (Moderate): Yellow #facc15
                # 2 = >0-25% Recurrence (Low): Cyan #06b6d4
                # 1 = 0% Recurrence (Never Hotspot): Subtle Slate #1e293b
                rgba[valid_mask & (arr == 5)] = [239, 68, 68, 220]    # Cat 5: Persistent (Red)
                rgba[valid_mask & (arr == 4)] = [251, 146, 60, 200]   # Cat 4: High (Orange)
                rgba[valid_mask & (arr == 3)] = [250, 204, 21, 180]   # Cat 3: Moderate (Yellow)
                rgba[valid_mask & (arr == 2)] = [6, 182, 212, 160]    # Cat 2: Low (Cyan)
                rgba[valid_mask & (arr == 1)] = [30, 41, 59, 100]     # Cat 1: Never Hotspot (Slate)
                rgba[~valid_mask | (arr == 0) | (arr == 255)] = [0, 0, 0, 0]

        elif layer == "gi_star":
            if np.issubdtype(arr.dtype, np.floating):
                # Continuous Gi* z-score: -2.0 to +4.0
                norm = np.clip((arr - (-2.0)) / (4.0 - (-2.0)), 0.0, 1.0)
                cmap = matplotlib.colormaps['RdYlBu_r']
                colored = (cmap(norm) * 255).astype(np.uint8)
                rgba[valid_mask] = colored[valid_mask]
                rgba[~valid_mask] = [0, 0, 0, 0]
            else:
                # Gi* Clusters:
                # 1 = Significant Hotspot Cluster (Orange #f46d43)
                # 2 = Significant Coldspot Cluster (Sky Blue #38bdf8)
                # 3 = Legacy 99% Hotspot (Dark Red #990000)
                # 0 = Not Significant (Transparent)
                rgba[valid_mask & (arr == 3)] = [153, 0, 0, 220]      # Legacy 99% Hotspot (Dark Red)
                rgba[valid_mask & (arr == 1)] = [244, 109, 67, 220]   # Significant Hotspot (Orange)
                rgba[valid_mask & (arr == 2)] = [56, 189, 248, 200]   # Significant Coldspot (Sky Blue)
                rgba[valid_mask & (arr < 0)] = [69, 117, 180, 200]    # Legacy Coldspot (Navy Blue)
                rgba[~valid_mask | (arr == 0) | (arr == 255)] = [0, 0, 0, 0]

        else:
            norm = np.clip(arr, 0.0, 1.0)
            cmap = matplotlib.colormaps['viridis']
            colored = (cmap(norm) * 255).astype(np.uint8)
            rgba[valid_mask] = colored[valid_mask]
            rgba[~valid_mask] = [0, 0, 0, 0]

        img = Image.fromarray(rgba, mode="RGBA")
        buf = io.BytesIO()
        img.save(buf, format="PNG", optimize=True)
        return buf.getvalue()

    @staticmethod
    def _create_empty_transparent_png() -> bytes:
        img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()

    LAYER_TITLES = {
        "lst": "Land Surface Temperature (LST)",
        "ndvi": "Normalized Difference Vegetation Index (NDVI)",
        "ndbi": "Normalized Difference Built-up Index (NDBI)",
        "rf_prob": "RF Hotspot Probability",
        "rf_class": "RF Hotspot Classification",
        "persistence": "Multi-Temporal Persistence",
        "gi_star": "Getis-Ord Gi* Spatial Clusters",
        "built_mask": "Built-up Domain Mask",
        "ref_label": "Reference Hotspot Label",
    }

    LAYER_UNITS = {
        "lst": "°C",
        "ndvi": "Index",
        "ndbi": "Index",
        "rf_prob": "Probability",
        "rf_class": "Class",
        "persistence": "Category",
        "gi_star": "Cluster",
        "built_mask": "Mask",
        "ref_label": "Class",
    }

    @staticmethod
    def _sample_single_layer(
        raster_path: Path,
        layer: str,
        date_or_key: str,
        lat: float,
        lng: float
    ) -> PointLayerSample:
        """
        Samples a single GeoTIFF raster at (lat, lng) using its native CRS, Affine transform, and NoData sentinels.
        """
        title = RasterService.LAYER_TITLES.get(layer, layer)
        unit = RasterService.LAYER_UNITS.get(layer, "")

        if not raster_path.exists():
            return PointLayerSample(
                layer=layer,
                layer_name=title,
                value=None,
                unit=unit,
                valid=False,
                status="missing_raster",
                explanation=f"Raster dataset file '{raster_path.name}' not found on server.",
                raster_file=raster_path.name,
                raster_crs="Unknown",
                projected_x=None,
                projected_y=None,
                pixel_row=None,
                pixel_col=None,
            )

        try:
            with rasterio.open(raster_path) as src:
                # Determine native georeferencing vs authoritative Mysuru canonical grid fallback
                has_native_georef = (
                    src.crs is not None and
                    src.transform is not None and
                    not src.transform.is_identity
                )

                if has_native_georef:
                    effective_crs = src.crs
                    effective_transform = src.transform
                    effective_bounds = src.bounds
                    raster_crs_str = str(src.crs)
                elif src.width == RasterService.GRID_WIDTH and src.height == RasterService.GRID_HEIGHT:
                    # Safe explicit fallback for unreferenced 853x742 Mysuru urban domain rasters
                    effective_crs = rasterio.crs.CRS.from_epsg(4326)
                    effective_transform = RasterService.GRID_TRANSFORM
                    effective_bounds = rasterio.coords.BoundingBox(
                        RasterService.GRID_WEST,
                        RasterService.GRID_SOUTH,
                        RasterService.GRID_EAST,
                        RasterService.GRID_NORTH,
                    )
                    raster_crs_str = "EPSG:4326 (canonical fallback)"
                else:
                    return PointLayerSample(
                        layer=layer,
                        layer_name=title,
                        value=None,
                        unit=unit,
                        valid=False,
                        status="georeference_error",
                        explanation=(
                            f"Raster dataset '{raster_path.name}' lacks embedded CRS/geotransform "
                            f"and dimensions ({src.width}x{src.height}) do not match "
                            f"the canonical Mysuru grid ({RasterService.GRID_WIDTH}x{RasterService.GRID_HEIGHT})."
                        ),
                        raster_file=raster_path.name,
                        raster_crs="None",
                    )

                # Project (lng, lat) from EPSG:4326 into effective CRS if needed
                if not (effective_crs.to_epsg() == 4326 or str(effective_crs).upper() == "EPSG:4326"):
                    transformer = Transformer.from_crs("EPSG:4326", effective_crs, always_xy=True)
                    proj_x, proj_y = transformer.transform(lng, lat)
                else:
                    proj_x, proj_y = lng, lat

                # Verify that the projected point falls within the spatial bounding box
                b_left, b_bottom, b_right, b_top = (
                    effective_bounds.left,
                    effective_bounds.bottom,
                    effective_bounds.right,
                    effective_bounds.top,
                )
                if not (b_left <= proj_x <= b_right and b_bottom <= proj_y <= b_top):
                    return PointLayerSample(
                        layer=layer,
                        layer_name=title,
                        value=None,
                        unit=unit,
                        valid=False,
                        status="out_of_bounds",
                        explanation="Target coordinates fall outside the raster bounding box.",
                        raster_file=raster_path.name,
                        raster_crs=raster_crs_str,
                        projected_x=round(float(proj_x), 4),
                        projected_y=round(float(proj_y), 4),
                    )

                # Convert projected coordinates to pixel row and column using effective transform
                row, col = rasterio.transform.rowcol(effective_transform, proj_x, proj_y)
                if row < 0 or row >= src.height or col < 0 or col >= src.width:
                    return PointLayerSample(
                        layer=layer,
                        layer_name=title,
                        value=None,
                        unit=unit,
                        valid=False,
                        status="out_of_bounds",
                        explanation="Target coordinates fall outside the raster pixel grid extent.",
                        raster_file=raster_path.name,
                        raster_crs=raster_crs_str,
                        projected_x=round(float(proj_x), 4),
                        projected_y=round(float(proj_y), 4),
                    )

                # Compute the ground coordinates at pixel center using effective transform
                center_x, center_y = rasterio.transform.xy(effective_transform, row, col)
                if not (effective_crs.to_epsg() == 4326 or str(effective_crs).upper() == "EPSG:4326"):
                    rev_transformer = Transformer.from_crs(effective_crs, "EPSG:4326", always_xy=True)
                    center_lng, center_lat = rev_transformer.transform(center_x, center_y)
                else:
                    center_lng, center_lat = center_x, center_y

                # Read a 1x1 window
                window = rasterio.windows.Window(col_off=col, row_off=row, width=1, height=1)
                val_arr = src.read(1, window=window)
                raw_val = val_arr[0, 0]
                nodata = src.nodata

                # Detect NoData, NaN, Inf, and negative sentinels
                is_nodata = False
                if nodata is not None and np.isclose(raw_val, nodata):
                    is_nodata = True
                if np.issubdtype(raw_val.dtype, np.floating):
                    if np.isnan(raw_val) or np.isinf(raw_val) or raw_val == -9999.0 or raw_val < -9000.0:
                        is_nodata = True
                if raw_val.dtype == np.uint8 and raw_val == 255:
                    is_nodata = True
                if np.issubdtype(raw_val.dtype, np.integer) and (raw_val == -1 or raw_val == -9999):
                    is_nodata = True

                if is_nodata:
                    return PointLayerSample(
                        layer=layer,
                        layer_name=title,
                        value=None,
                        unit=unit,
                        valid=False,
                        status="nodata",
                        explanation="Pixel has no valid observation (e.g. masked by QA cloud/shadow or non-domain pixel).",
                        raster_file=raster_path.name,
                        raster_crs=raster_crs_str,
                        pixel_row=int(row),
                        pixel_col=int(col),
                        projected_x=round(float(proj_x), 4),
                        projected_y=round(float(proj_y), 4),
                        pixel_center_lng=round(float(center_lng), 6),
                        pixel_center_lat=round(float(center_lat), 6),
                    )

                # Format valid numerical observation and generate human-readable explanation
                formatted_val = float(raw_val)
                explanation = "Valid satellite observation pixel."

                if layer == "lst":
                    formatted_val = round(formatted_val, 2)
                    explanation = f"Land Surface Temperature: {formatted_val}°C"
                elif layer in ["ndvi", "ndbi"]:
                    formatted_val = round(formatted_val, 4)
                    explanation = f"{title}: {formatted_val}"
                elif layer == "rf_prob":
                    formatted_val = round(formatted_val, 4)
                    explanation = f"Hotspot probability: {round(formatted_val * 100, 1)}%"
                elif layer == "rf_class":
                    formatted_val = int(raw_val)
                    explanation = "Thermal Hotspot (Class 1)" if formatted_val == 1 else "Non-Hotspot / Cooler (Class 0)"
                elif layer == "persistence":
                    formatted_val = int(raw_val) if np.issubdtype(raw_val.dtype, np.integer) else round(formatted_val, 4)
                    pers_map = {
                        1: "Category 1: 0% Recurrence (Never Hotspot)",
                        2: "Category 2: >0-25% Recurrence (Low)",
                        3: "Category 3: >25-50% Recurrence (Moderate)",
                        4: "Category 4: >50-75% Recurrence (High)",
                        5: "Category 5: >75-100% Recurrence (Persistent / Chronic)",
                    }
                    explanation = pers_map.get(int(raw_val), f"Persistence Category {int(raw_val)}")
                elif layer == "gi_star":
                    formatted_val = int(raw_val) if np.issubdtype(raw_val.dtype, np.integer) else round(formatted_val, 4)
                    if np.issubdtype(raw_val.dtype, np.integer):
                        gi_map = {
                            1: "Statistically Significant Hotspot Cluster (pFDR < 0.05)",
                            2: "Statistically Significant Coldspot Cluster (pFDR < 0.05)",
                            3: "Hotspot Cluster 99% Confidence",
                            0: "Not Statistically Significant",
                        }
                        explanation = gi_map.get(int(raw_val), "Not Significant")
                    else:
                        explanation = f"Getis-Ord Gi* z-score: {formatted_val}"
                elif layer == "built_mask":
                    formatted_val = int(raw_val)
                    explanation = "Mapped Built-Up Domain" if formatted_val == 1 else "Non-Built Land Surface"
                elif layer == "ref_label":
                    formatted_val = int(raw_val)
                    explanation = "LST Reference Hotspot (Class 1)" if formatted_val == 1 else "LST Reference Non-Hotspot (Class 0)"

                return PointLayerSample(
                    layer=layer,
                    layer_name=title,
                    value=formatted_val,
                    unit=unit,
                    valid=True,
                    status="valid",
                    explanation=explanation,
                    raster_file=raster_path.name,
                    raster_crs=raster_crs_str,
                    pixel_row=int(row),
                    pixel_col=int(col),
                    projected_x=round(float(proj_x), 4),
                    projected_y=round(float(proj_y), 4),
                    pixel_center_lng=round(float(center_lng), 6),
                    pixel_center_lat=round(float(center_lat), 6),
                )
        except Exception as err:
            return PointLayerSample(
                layer=layer,
                layer_name=title,
                value=None,
                unit=unit,
                valid=False,
                status="read_error",
                explanation=f"Error reading raster pixel: {str(err)}",
                raster_file=raster_path.name,
                raster_crs="Unknown",
                pixel_row=None,
                pixel_col=None,
                projected_x=None,
                projected_y=None,
            )

    @staticmethod
    def sample_point(
        lat: float,
        lng: float,
        date: Optional[str] = None,
        layer: Optional[str] = None,
        candidate: Optional[bool] = None
    ) -> PointQueryResponse:
        """
        Samples real geospatial pixel values across project rasters at (lat, lng) for a given date.
        Supports single layer query or composite multi-layer query (layer=None or 'all').
        """
        if lat < -90.0 or lat > 90.0:
            raise ValueError(f"Latitude must be between -90.0 and 90.0 degrees, got {lat}")
        if lng < -180.0 or lng > 180.0:
            raise ValueError(f"Longitude must be between -180.0 and 180.0 degrees, got {lng}")

        is_candidate = USE_CANDIDATE_DATA if candidate is None else candidate

        # Resolve observation date
        if date:
            is_valid_date = (date in OBSERVATION_DATES)
            if not is_valid_date:
                from .metadata_service import MetadataService
                all_dates = [d["date"] for d in MetadataService.get_observation_dates()]
                is_valid_date = (date in all_dates)
            if not is_valid_date:
                raise ValueError(f"Invalid observation date '{date}'. Must be one of verified observation dates.")
            target_date = date
        else:
            target_date = OBSERVATION_DATES[0]

        # Determine inside study bounding box flag
        inside_study_area = (
            RasterService.GRID_WEST <= lng <= RasterService.GRID_EAST and
            RasterService.GRID_SOUTH <= lat <= RasterService.GRID_NORTH
        )

        # Determine layers to sample
        valid_layers = ["lst", "ndvi", "ndbi", "rf_prob", "rf_class", "persistence", "gi_star", "built_mask", "ref_label"]
        if layer and layer != "all":
            if layer not in valid_layers:
                raise ValueError(f"Invalid layer '{layer}'. Must be one of {valid_layers} or 'all'")
            layers_to_sample = [layer]
        else:
            layers_to_sample = ["lst", "ndvi", "ndbi", "rf_prob", "rf_class", "persistence", "gi_star", "built_mask"]

        samples: Dict[str, PointLayerSample] = {}
        for lyr in layers_to_sample:
            if lyr in ["lst", "ndvi", "ndbi", "rf_prob", "rf_class", "ref_label"]:
                date_or_key = target_date
            elif lyr == "persistence":
                date_or_key = "categorical"
            elif lyr == "gi_star":
                date_or_key = "clustering"
            elif lyr == "built_mask":
                date_or_key = "built_mask"
            else:
                date_or_key = target_date

            try:
                raster_path = RasterService._resolve_raster_path(lyr, date_or_key, candidate=is_candidate)
                sample = RasterService._sample_single_layer(raster_path, lyr, date_or_key, lat, lng)
            except Exception as e:
                sample = PointLayerSample(
                    layer=lyr,
                    layer_name=RasterService.LAYER_TITLES.get(lyr, lyr),
                    value=None,
                    unit=RasterService.LAYER_UNITS.get(lyr, ""),
                    valid=False,
                    status="error",
                    explanation=f"Sampling error: {str(e)}",
                    raster_file="unknown",
                    raster_crs="unknown",
                )
            samples[lyr] = sample

        primary_sample = samples.get(layer) if (layer and layer != "all") else samples.get("lst")

        return PointQueryResponse(
            longitude=round(lng, 6),
            latitude=round(lat, 6),
            date=target_date,
            inside_study_area=inside_study_area,
            layers=samples,
            primary_sample=primary_sample,
        )
