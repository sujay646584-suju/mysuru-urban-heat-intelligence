import json
import logging
from pathlib import Path
import numpy as np
import pandas as pd
import pyproj
import rasterio
import rasterio.features
import shapely.geometry
import shapely.ops

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("phase8_ward_intelligence")

def run_phase8_ward_intelligence():
    base_dir = Path(".")
    wards_geojson_path = base_dir / "data" / "boundaries" / "mcc_wards_65.geojson"
    scene_manifest_path = base_dir / "manifests" / "landsat_scene_manifest.csv"
    built_mask_path = base_dir / "data" / "step9" / "built_mask_30m.tif"
    persistence_cat_path = base_dir / "data" / "processed" / "landsat" / "persistence" / "historical_persistence_categorical_30m.tif"
    persistence_obs_path = base_dir / "data" / "processed" / "landsat" / "persistence" / "historical_valid_observation_count_30m.tif"
    gi_star_cat_path = base_dir / "data" / "processed" / "landsat" / "clusters" / "historical_gi_star_clusters_30m.tif"
    weather_matched_path = base_dir / "manifests" / "historical_satellite_matched_weather.csv"

    # Verify input existence
    for p in [wards_geojson_path, scene_manifest_path, persistence_cat_path, gi_star_cat_path]:
        if not p.exists():
            raise FileNotFoundError(f"Missing required input file: {p}")

    # 1. Load canonical raster metadata & build WGS-84 ellipsoidal cell area grid
    with rasterio.open(persistence_cat_path) as src:
        cat_arr = src.read(1)
        transform = src.transform
        height, width = src.shape
        dx = transform.a
        dy = abs(transform.e)

    geod = pyproj.Geod(ellps="WGS84")
    row_areas_km2 = np.zeros(height, dtype=np.float64)
    for r in range(height):
        lat_top = transform.f - r * dy
        lat_bottom = lat_top - dy
        poly = shapely.geometry.box(transform.c, lat_bottom, transform.c + dx, lat_top)
        area_m2, _ = geod.geometry_area_perimeter(poly)
        row_areas_km2[r] = abs(area_m2) / 1e6

    cell_area_grid = np.repeat(row_areas_km2[:, np.newaxis], width, axis=1)
    logger.info(f"Loaded canonical grid: {height}x{width}, total grid area: {np.sum(cell_area_grid):.2f} km²")

    # 2. Load layers
    with rasterio.open(built_mask_path) as s_b:
        arr_built = s_b.read(1)
    with rasterio.open(persistence_obs_path) as s_obs:
        arr_obs = s_obs.read(1)
    with rasterio.open(gi_star_cat_path) as s_gi:
        arr_gi = s_gi.read(1)

    # Load scenes manifest
    df_scenes = pd.read_csv(scene_manifest_path)
    df_weather_matched = pd.read_csv(weather_matched_path) if weather_matched_path.exists() else None

    # Load 65 wards GeoJSON
    with open(wards_geojson_path, "r", encoding="utf-8") as f:
        wards_geojson = json.load(f)

    transformer_utm = pyproj.Transformer.from_crs("EPSG:4326", "EPSG:32643", always_xy=True)
    imd_lat, imd_lng = 12.305, 76.655 # Mysuru IMD reference station

    # 3. Known major lakes and their approximate centers for proximity/intersection
    major_lakes = [
        {"name": "Kukkarahalli Lake", "lat": 12.308, "lng": 76.634, "radius_m": 500, "status": "Clean water surface detected (18.37 ha wet / 17.40 ha dry)"},
        {"name": "Karanji Lake", "lat": 12.303, "lng": 76.674, "radius_m": 450, "status": "Partial detection (3.59 ha dry); wet season weed/hyacinth cover"},
        {"name": "Lingambudhi Lake", "lat": 12.274, "lng": 76.620, "radius_m": 600, "status": "Marginal detection (1.75 ha); weed canopy present"},
        {"name": "Dalvoy Lake", "lat": 12.258, "lng": 76.663, "radius_m": 500, "status": "Undetected by optical threshold due to complete weed/hyacinth cover"},
        {"name": "Hebbal Lake", "lat": 12.358, "lng": 76.602, "radius_m": 500, "status": "Undetected by optical threshold due to macrophyte weed cover"},
    ]

    # Pre-load all scene rasters for fast ward-level extraction
    logger.info("Pre-loading historical scene rasters into memory...")
    scene_arrays = []
    for idx, row in df_scenes.iterrows():
        date = row["acquisition_date"]
        lst_path = base_dir / row["output_lst_path"]
        ndvi_path = base_dir / row["output_ndvi_path"]
        ndbi_path = base_dir / row["output_ndbi_path"]
        val_path = base_dir / row["output_valid_path"]
        prob_path = base_dir / "data" / "processed" / "landsat" / "predictions" / f"rf_prob_{date}.tif"
        hotspot_path = base_dir / "data" / "processed" / "landsat" / "hotspots" / f"hotspot_{date}.tif"

        if not (lst_path.exists() and val_path.exists()):
            continue

        with rasterio.open(lst_path) as s_l:
            a_lst = s_l.read(1)
        with rasterio.open(ndvi_path) as s_v:
            a_ndvi = s_v.read(1)
        with rasterio.open(ndbi_path) as s_b:
            a_ndbi = s_b.read(1)
        with rasterio.open(val_path) as s_m:
            a_val = s_m.read(1)
        
        a_prob = None
        if prob_path.exists():
            with rasterio.open(prob_path) as s_p:
                a_prob = s_p.read(1)
        
        a_hotspot = None
        if hotspot_path.exists():
            with rasterio.open(hotspot_path) as s_h:
                a_hotspot = s_h.read(1)

        # Get matched weather
        w_tmax = None
        w_rain = None
        w_rh = None
        if df_weather_matched is not None:
            m_w = df_weather_matched[df_weather_matched["acquisition_date"] == date]
            if not m_w.empty:
                w_tmax = float(m_w.iloc[0]["air_tmax_celsius"])
                w_rain = float(m_w.iloc[0]["same_day_rain_mm"])
                w_rh = float(m_w.iloc[0]["relative_humidity_pct"])

        # Seasonal classification
        month = int(date.split("-")[1])
        if month in [3, 4, 5]:
            season_name = "Pre-Monsoon"
        elif month in [6, 7, 8, 9]:
            season_name = "Monsoon"
        elif month in [10, 11]:
            season_name = "Post-Monsoon"
        else:
            season_name = "Winter"

        scene_arrays.append({
            "date": date,
            "year_month": row["year_month"],
            "sensor": row["sensor"],
            "season": season_name,
            "a_lst": a_lst,
            "a_ndvi": a_ndvi,
            "a_ndbi": a_ndbi,
            "a_val": a_val,
            "a_prob": a_prob,
            "a_hotspot": a_hotspot,
            "weather_tmax": w_tmax,
            "weather_rain": w_rain,
            "weather_rh": w_rh
        })

    logger.info(f"Loaded {len(scene_arrays)} scenes into memory.")

    # 4. Process each of the 65 MCC wards
    ward_profiles = []
    ward_summary_rows = []
    ward_timeseries_dict = {}

    for feat in wards_geojson["features"]:
        props = feat["properties"]
        geom = feat["geometry"]
        w_no = int(props.get("KGISWardNo"))
        w_name = str(props.get("KGISWardName")).strip()
        w_id = props.get("KGISWardID")
        lgd_code = props.get("LGD_WardCode")
        w_code = props.get("KGISWardCode")

        # Planar vector area
        geom_wgs = shapely.geometry.shape(geom)
        geom_utm = shapely.ops.transform(transformer_utm.transform, geom_wgs)
        vector_area_km2 = float(geom_utm.area / 1e6)

        # Centroid & IMD distance
        cent = geom_wgs.centroid
        dist_imd_km = float(geod.inv(cent.x, cent.y, imd_lng, imd_lat)[2]) / 1000.0

        # Rasterize ward boundary
        ward_mask = rasterio.features.geometry_mask(
            [geom],
            out_shape=(height, width),
            transform=transform,
            invert=True
        )

        total_pixels = int(np.sum(ward_mask))
        raster_area_km2 = float(np.sum(cell_area_grid[ward_mask]))

        # Built pixels inside ward
        built_in_ward = ward_mask & (arr_built == 1)
        built_pixels = int(np.sum(built_in_ward))
        built_area_km2 = float(np.sum(cell_area_grid[built_in_ward]))
        built_pct = round((built_area_km2 / max(1e-6, raster_area_km2)) * 100, 2)

        # Hotspot Persistence in ward
        pers_in_ward = ward_mask & (cat_arr == 3)
        px_pers = int(np.sum(pers_in_ward))
        area_pers_km2 = float(np.sum(cell_area_grid[pers_in_ward]))
        pct_pers = round((area_pers_km2 / max(1e-6, raster_area_km2)) * 100, 2)

        mod_in_ward = ward_mask & (cat_arr == 2)
        px_mod = int(np.sum(mod_in_ward))
        area_mod_km2 = float(np.sum(cell_area_grid[mod_in_ward]))

        trans_in_ward = ward_mask & (cat_arr == 1)
        px_trans = int(np.sum(trans_in_ward))
        area_trans_km2 = float(np.sum(cell_area_grid[trans_in_ward]))

        none_in_ward = ward_mask & (cat_arr == 0)
        px_none = int(np.sum(none_in_ward))
        area_none_km2 = float(np.sum(cell_area_grid[none_in_ward]))

        # Getis-Ord Gi* clusters in ward
        gi_hot99_mask = ward_mask & (arr_gi == 3)
        px_gi_hot99 = int(np.sum(gi_hot99_mask))
        area_gi_hot99 = float(np.sum(cell_area_grid[gi_hot99_mask]))
        pct_gi_hot99 = round((area_gi_hot99 / max(1e-6, raster_area_km2)) * 100, 2)

        gi_cold99_mask = ward_mask & (arr_gi == -3)
        px_gi_cold99 = int(np.sum(gi_cold99_mask))
        area_gi_cold99 = float(np.sum(cell_area_grid[gi_cold99_mask]))
        pct_gi_cold99 = round((area_gi_cold99 / max(1e-6, raster_area_km2)) * 100, 2)

        # Time-series collection & per-date extraction
        timeseries_records = []
        all_valid_lst_vals = []
        all_valid_ndvi_vals = []
        all_valid_ndbi_vals = []
        all_valid_prob_vals = []
        
        seasonal_stats = {
            "Pre-Monsoon": {"lst": [], "ndvi": [], "ndbi": []},
            "Monsoon": {"lst": [], "ndvi": [], "ndbi": []},
            "Post-Monsoon": {"lst": [], "ndvi": [], "ndbi": []},
            "Winter": {"lst": [], "ndvi": [], "ndbi": []}
        }

        for sc in scene_arrays:
            date = sc["date"]
            ym = sc["year_month"]
            season = sc["season"]
            a_val = sc["a_val"]
            a_lst = sc["a_lst"]
            a_ndvi = sc["a_ndvi"]
            a_ndbi = sc["a_ndbi"]
            a_prob = sc["a_prob"]
            a_hot = sc["a_hotspot"]

            # Mask of valid data inside ward
            val_in_ward = ward_mask & (a_val == 1) & (a_lst != -9999.0) & (~np.isnan(a_lst))
            n_val = int(np.sum(val_in_ward))

            if n_val == 0:
                timeseries_records.append({
                    "date": date,
                    "year_month": ym,
                    "sensor": sc["sensor"],
                    "season": season,
                    "valid_pixels": 0,
                    "valid_coverage_pct": 0.0,
                    "mean_lst_celsius": None,
                    "median_lst_celsius": None,
                    "mean_ndvi": None,
                    "mean_ndbi": None,
                    "predicted_hotspot_pixels": 0,
                    "predicted_hotspot_area_km2": 0.0,
                    "p80_hotspot_pixels": 0,
                    "weather_air_tmax_celsius": sc["weather_tmax"],
                    "weather_rainfall_mm": sc["weather_rain"],
                    "data_status": "cloud_obscured"
                })
                continue

            lst_v = a_lst[val_in_ward]
            ndvi_v = a_ndvi[val_in_ward]
            ndbi_v = a_ndbi[val_in_ward]

            # Filter valid ranges
            lst_v = lst_v[(lst_v > -10.0) & (lst_v < 70.0)]
            ndvi_v = ndvi_v[(ndvi_v >= -1.0) & (ndvi_v <= 1.0)]
            ndbi_v = ndbi_v[(ndbi_v >= -1.0) & (ndbi_v <= 1.0)]

            mean_l = float(np.mean(lst_v)) if len(lst_v) > 0 else None
            med_l = float(np.median(lst_v)) if len(lst_v) > 0 else None
            mean_v = float(np.mean(ndvi_v)) if len(ndvi_v) > 0 else None
            mean_b = float(np.mean(ndbi_v)) if len(ndbi_v) > 0 else None

            # ML predictions in ward
            px_pred = 0
            area_pred = 0.0
            if a_prob is not None:
                prob_v = a_prob[val_in_ward & built_in_ward]
                prob_v = prob_v[(prob_v >= 0.0) & (prob_v <= 1.0)]
                all_valid_prob_vals.extend(prob_v.tolist())
                hot_pred_mask = val_in_ward & built_in_ward & (a_prob >= 0.50)
                px_pred = int(np.sum(hot_pred_mask))
                area_pred = float(np.sum(cell_area_grid[hot_pred_mask]))

            px_p80_hot = 0
            if a_hot is not None:
                px_p80_hot = int(np.sum(val_in_ward & built_in_ward & (a_hot == 1)))

            cov_pct = round((n_val / total_pixels) * 100, 2)

            timeseries_records.append({
                "date": date,
                "year_month": ym,
                "sensor": sc["sensor"],
                "season": season,
                "valid_pixels": n_val,
                "valid_coverage_pct": cov_pct,
                "mean_lst_celsius": round(mean_l, 2) if mean_l is not None else None,
                "median_lst_celsius": round(med_l, 2) if med_l is not None else None,
                "mean_ndvi": round(mean_v, 4) if mean_v is not None else None,
                "mean_ndbi": round(mean_b, 4) if mean_b is not None else None,
                "predicted_hotspot_pixels": px_pred,
                "predicted_hotspot_area_km2": round(area_pred, 4),
                "p80_hotspot_pixels": px_p80_hot,
                "weather_air_tmax_celsius": sc["weather_tmax"],
                "weather_rainfall_mm": sc["weather_rain"],
                "data_status": "valid"
            })

            if mean_l is not None:
                all_valid_lst_vals.extend(lst_v.tolist())
                if season in seasonal_stats:
                    seasonal_stats[season]["lst"].extend(lst_v.tolist())
            if mean_v is not None:
                all_valid_ndvi_vals.extend(ndvi_v.tolist())
                if season in seasonal_stats:
                    seasonal_stats[season]["ndvi"].extend(ndvi_v.tolist())
            if mean_b is not None:
                all_valid_ndbi_vals.extend(ndbi_v.tolist())
                if season in seasonal_stats:
                    seasonal_stats[season]["ndbi"].extend(ndbi_v.tolist())

        # Store timeseries
        ward_timeseries_dict[str(w_no)] = timeseries_records

        # Multi-temporal overall aggregations
        arr_lst_all = np.array(all_valid_lst_vals)
        arr_ndvi_all = np.array(all_valid_ndvi_vals)
        arr_ndbi_all = np.array(all_valid_ndbi_vals)
        arr_prob_all = np.array(all_valid_prob_vals)

        # LST stats
        lst_mean = float(np.mean(arr_lst_all)) if len(arr_lst_all) > 0 else 0.0
        lst_median = float(np.median(arr_lst_all)) if len(arr_lst_all) > 0 else 0.0
        lst_std = float(np.std(arr_lst_all)) if len(arr_lst_all) > 0 else 0.0
        lst_min = float(np.min(arr_lst_all)) if len(arr_lst_all) > 0 else 0.0
        lst_max = float(np.max(arr_lst_all)) if len(arr_lst_all) > 0 else 0.0
        lst_p20 = float(np.percentile(arr_lst_all, 20)) if len(arr_lst_all) > 0 else 0.0
        lst_p50 = lst_median
        lst_p80 = float(np.percentile(arr_lst_all, 80)) if len(arr_lst_all) > 0 else 0.0
        lst_p90 = float(np.percentile(arr_lst_all, 90)) if len(arr_lst_all) > 0 else 0.0

        # NDVI stats & classification
        ndvi_mean = float(np.mean(arr_ndvi_all)) if len(arr_ndvi_all) > 0 else 0.0
        ndvi_median = float(np.median(arr_ndvi_all)) if len(arr_ndvi_all) > 0 else 0.0
        ndvi_std = float(np.std(arr_ndvi_all)) if len(arr_ndvi_all) > 0 else 0.0
        ndvi_p10 = float(np.percentile(arr_ndvi_all, 10)) if len(arr_ndvi_all) > 0 else 0.0
        ndvi_p90 = float(np.percentile(arr_ndvi_all, 90)) if len(arr_ndvi_all) > 0 else 0.0
        # Vegetation classes
        pct_low_veg = round(float(np.mean(arr_ndvi_all < 0.20)) * 100, 2) if len(arr_ndvi_all) > 0 else 0.0
        pct_mod_veg = round(float(np.mean((arr_ndvi_all >= 0.20) & (arr_ndvi_all < 0.40))) * 100, 2) if len(arr_ndvi_all) > 0 else 0.0
        pct_dense_veg = round(float(np.mean(arr_ndvi_all >= 0.40)) * 100, 2) if len(arr_ndvi_all) > 0 else 0.0

        # NDBI stats & classification
        ndbi_mean = float(np.mean(arr_ndbi_all)) if len(arr_ndbi_all) > 0 else 0.0
        ndbi_median = float(np.median(arr_ndbi_all)) if len(arr_ndbi_all) > 0 else 0.0
        ndbi_std = float(np.std(arr_ndbi_all)) if len(arr_ndbi_all) > 0 else 0.0
        pct_high_built = round(float(np.mean(arr_ndbi_all >= 0.00)) * 100, 2) if len(arr_ndbi_all) > 0 else 0.0
        pct_mod_built = round(float(np.mean((arr_ndbi_all >= -0.15) & (arr_ndbi_all < 0.00))) * 100, 2) if len(arr_ndbi_all) > 0 else 0.0

        # ML Random Forest hotspot stats
        prob_mean = float(np.mean(arr_prob_all)) if len(arr_prob_all) > 0 else 0.0
        prob_median = float(np.median(arr_prob_all)) if len(arr_prob_all) > 0 else 0.0
        # Fraction of built observations predicted as hotspot
        pct_pred_hotspot_built = round(float(np.mean(arr_prob_all >= 0.50)) * 100, 2) if len(arr_prob_all) > 0 else 0.0
        # Approximate predicted hotspot area in km² (based on persistent predicted fraction * built area)
        pred_hotspot_area_km2 = round((pct_pred_hotspot_built / 100.0) * built_area_km2, 4)

        # Seasonal LST means
        seasonal_summary = {}
        for s_name, s_data in seasonal_stats.items():
            s_lst = np.array(s_data["lst"])
            s_ndvi = np.array(s_data["ndvi"])
            seasonal_summary[s_name] = {
                "mean_lst_celsius": round(float(np.mean(s_lst)), 2) if len(s_lst) > 0 else None,
                "mean_ndvi": round(float(np.mean(s_ndvi)), 4) if len(s_ndvi) > 0 else None,
                "observations_count": len(s_lst)
            }

        # Check proximity to known lakes
        intersecting_lakes = []
        for lake in major_lakes:
            p_lake = shapely.geometry.Point(lake["lng"], lake["lat"])
            # buffer of lake in degrees (~500m is ~0.0045 deg)
            dist_m = float(geod.inv(cent.x, cent.y, lake["lng"], lake["lat"])[2])
            if dist_m < 2000.0 or geom_wgs.contains(p_lake) or geom_wgs.distance(p_lake) < 0.005:
                intersecting_lakes.append({
                    "lake_name": lake["name"],
                    "distance_m": round(dist_m, 1),
                    "relationship": "Intersects / Contains" if geom_wgs.contains(p_lake) or geom_wgs.distance(p_lake) < 0.001 else "Adjacent buffer (<2km)",
                    "status_note": lake["status"]
                })

        # Compile rich ward profile
        profile = {
            "identity": {
                "ward_no": w_no,
                "ward_name": w_name,
                "kgis_ward_id": w_id,
                "kgis_ward_code": w_code,
                "lgd_ward_code": lgd_code,
                "vector_area_km2": round(vector_area_km2, 4),
                "raster_area_km2": round(raster_area_km2, 4),
                "total_pixels_30m": total_pixels,
                "built_pixels_30m": built_pixels,
                "built_area_km2": round(built_area_km2, 4),
                "built_area_pct": built_pct,
                "centroid_lat": round(cent.y, 6),
                "centroid_lng": round(cent.x, 6),
                "distance_to_imd_station_km": round(dist_imd_km, 2),
                "source_boundary": "Karnataka GIS (KGIS) Official MCC 65-Ward Cadastre"
            },
            "lst": {
                "mean_celsius": round(lst_mean, 2),
                "median_celsius": round(lst_median, 2),
                "std_celsius": round(lst_std, 2),
                "min_celsius": round(lst_min, 2),
                "max_celsius": round(lst_max, 2),
                "p20_celsius": round(lst_p20, 2),
                "p50_celsius": round(lst_p50, 2),
                "p80_celsius": round(lst_p80, 2),
                "p90_celsius": round(lst_p90, 2),
                "sample_pixel_observations": len(arr_lst_all),
                "seasonal_means": seasonal_summary
            },
            "ndvi": {
                "mean": round(ndvi_mean, 4),
                "median": round(ndvi_median, 4),
                "std": round(ndvi_std, 4),
                "p10": round(ndvi_p10, 4),
                "p90": round(ndvi_p90, 4),
                "low_vegetation_pct": pct_low_veg,
                "moderate_vegetation_pct": pct_mod_veg,
                "dense_vegetation_pct": pct_dense_veg,
                "classification_rule": "Dense >= 0.40, Moderate 0.20-0.40, Sparse/Low < 0.20"
            },
            "ndbi": {
                "mean": round(ndbi_mean, 4),
                "median": round(ndbi_median, 4),
                "std": round(ndbi_std, 4),
                "high_built_indicator_pct": pct_high_built,
                "moderate_built_indicator_pct": pct_mod_built,
                "classification_rule": "High Impervious/Built >= 0.00, Moderate -0.15 to 0.00"
            },
            "random_forest_hotspots": {
                "mean_predicted_probability": round(prob_mean, 4),
                "median_predicted_probability": round(prob_median, 4),
                "predicted_hotspot_pct_built": pct_pred_hotspot_built,
                "predicted_hotspot_area_km2": pred_hotspot_area_km2,
                "model_limitations": {
                    "evaluation_accuracy": 71.72,
                    "evaluation_precision": 37.54,
                    "evaluation_recall": 62.36,
                    "evaluation_roc_auc": 0.7424,
                    "interpretation": "Moderate exploratory transferability evaluated against LST P80 proxy; false alarm rate is ~62%. Predicted hotspots indicate relative thermal-built susceptibility, not verified ground truth."
                }
            },
            "persistence": {
                "persistent_pixels": px_pers,
                "persistent_area_km2": round(area_pers_km2, 4),
                "persistent_pct_ward": pct_pers,
                "moderate_pixels": px_mod,
                "moderate_area_km2": round(area_mod_km2, 4),
                "transient_pixels": px_trans,
                "transient_area_km2": round(area_trans_km2, 4),
                "none_pixels": px_none,
                "none_area_km2": round(area_none_km2, 4),
                "definitions": "None: 0%, Transient: 1-39%, Moderate: 40-69%, Persistent: >=70%"
            },
            "gi_star_clusters": {
                "hotspot_99_pixels": px_gi_hot99,
                "hotspot_99_area_km2": round(area_gi_hot99, 4),
                "hotspot_99_pct_ward": pct_gi_hot99,
                "coldspot_99_pixels": px_gi_cold99,
                "coldspot_99_area_km2": round(area_gi_cold99, 4),
                "coldspot_99_pct_ward": pct_gi_cold99,
                "status_note": "Exploratory spatial autocorrelation clusters evaluated on multi-temporal mean LST without spatial FDR correction."
            },
            "water_bodies": intersecting_lakes,
            "weather_context": {
                "primary_source": "ERA5-Land & NASA POWER (Reanalysis / Assimilation)",
                "note": "Shared regional gridded meteorological context; not independent microclimatic station observations."
            }
        }

        ward_profiles.append(profile)

        ward_summary_rows.append({
            "ward_no": w_no,
            "ward_name": w_name,
            "kgis_ward_id": w_id,
            "vector_area_km2": round(vector_area_km2, 4),
            "raster_area_km2": round(raster_area_km2, 4),
            "built_area_km2": round(built_area_km2, 4),
            "built_area_pct": built_pct,
            "mean_lst_celsius": round(lst_mean, 2),
            "median_lst_celsius": round(lst_median, 2),
            "p90_lst_celsius": round(lst_p90, 2),
            "mean_ndvi": round(ndvi_mean, 4),
            "low_veg_pct": pct_low_veg,
            "mean_ndbi": round(ndbi_mean, 4),
            "high_built_pct": pct_high_built,
            "rf_hotspot_pct_built": pct_pred_hotspot_built,
            "persistent_hotspot_km2": round(area_pers_km2, 4),
            "persistent_hotspot_pct": pct_pers,
            "gi_star_hot99_pct": pct_gi_hot99
        })

    logger.info(f"Computed profiles for all {len(ward_profiles)} wards.")

    # 5. Compute Comparative Rankings (1 to 65)
    df_summary = pd.DataFrame(ward_summary_rows)

    # 1. Highest Mean LST (Rank 1 = Hottest)
    df_summary["rank_mean_lst"] = df_summary["mean_lst_celsius"].rank(ascending=False, method="min").astype(int)
    # 2. Highest Median LST
    df_summary["rank_median_lst"] = df_summary["median_lst_celsius"].rank(ascending=False, method="min").astype(int)
    # 3. Highest P90 LST
    df_summary["rank_p90_lst"] = df_summary["p90_lst_celsius"].rank(ascending=False, method="min").astype(int)
    # 4. Lowest Mean NDVI (Rank 1 = Most vegetation-deprived)
    df_summary["rank_lowest_ndvi"] = df_summary["mean_ndvi"].rank(ascending=True, method="min").astype(int)
    # 5. Highest Mean NDBI (Rank 1 = Most built-up / impervious)
    df_summary["rank_highest_ndbi"] = df_summary["mean_ndbi"].rank(ascending=False, method="min").astype(int)
    # 6. Highest Predicted RF Hotspot Percentage
    df_summary["rank_rf_hotspot_pct"] = df_summary["rf_hotspot_pct_built"].rank(ascending=False, method="min").astype(int)
    # 7. Highest Persistent Hotspot Percentage
    df_summary["rank_persistent_hotspot_pct"] = df_summary["persistent_hotspot_pct"].rank(ascending=False, method="min").astype(int)
    # 8. Highest Gi* 99% Hot Cluster Share
    df_summary["rank_gi_hot99_pct"] = df_summary["gi_star_hot99_pct"].rank(ascending=False, method="min").astype(int)

    # Attach rankings back to each ward profile
    for p in ward_profiles:
        wno = p["identity"]["ward_no"]
        row = df_summary[df_summary["ward_no"] == wno].iloc[0]
        p["rankings"] = {
            "rank_mean_lst": int(row["rank_mean_lst"]),
            "rank_median_lst": int(row["rank_median_lst"]),
            "rank_p90_lst": int(row["rank_p90_lst"]),
            "rank_lowest_ndvi": int(row["rank_lowest_ndvi"]),
            "rank_highest_ndbi": int(row["rank_highest_ndbi"]),
            "rank_rf_hotspot_pct": int(row["rank_rf_hotspot_pct"]),
            "rank_persistent_hotspot_pct": int(row["rank_persistent_hotspot_pct"]),
            "rank_gi_hot99_pct": int(row["rank_gi_hot99_pct"]),
            "total_wards_ranked": 65,
            "status": "Ranked across all 65 valid MCC wards"
        }

    # 6. Formulate Evidence-Based Planning Opportunities per Ward
    ward_planning_list = []
    for p in ward_profiles:
        ident = p["identity"]
        wno = ident["ward_no"]
        wname = ident["ward_name"]
        lst_m = p["lst"]["mean_celsius"]
        ndvi_m = p["ndvi"]["mean"]
        ndbi_m = p["ndbi"]["mean"]
        pers_pct = p["persistence"]["persistent_pct_ward"]
        rf_pct = p["random_forest_hotspots"]["predicted_hotspot_pct_built"]
        lakes = p["water_bodies"]

        opportunities = []

        # Opportunity A: Tree Planting / Canopy Enhancement
        if ndvi_m < 0.40 and lst_m >= 35.0:
            opportunities.append({
                "action_type": "Tree Planting & Canopy Enhancement",
                "evidence_basis": f"Low vegetation index (mean NDVI: {ndvi_m:.4f}) and elevated land surface temperature ({lst_m:.2f}°C).",
                "target_priority_location": "Road medians, institutional compounds, and public vacant spaces.",
                "required_field_assessment": "Verify ground soil suitability, utility line conflicts, and municipal right-of-way permissions.",
                "confidence_level": "Medium (exploratory remote-sensing indicator; land-use zoning verification required)."
            })

        # Opportunity B: Cool Roofs & Surface Albedo Modification
        if ndbi_m >= -0.05 and (pers_pct >= 5.0 or rf_pct >= 20.0):
            opportunities.append({
                "action_type": "Cool Roofs & High-Albedo Building Interventions",
                "evidence_basis": f"High impervious built-up signature (mean NDBI: {ndbi_m:.4f}) with persistent heat hotspot concentration ({pers_pct:.2f}% of ward) at 30 m satellite resolution.",
                "target_priority_location": "Commercial flat roofs, municipal facilities, and dense industrial roofing.",
                "required_field_assessment": "Structural roof suitability, roof material/albedo survey, private building owner consent, and high-resolution building footprint mapping.",
                "confidence_level": "Medium (satellite NDBI and 30 m thermal persistence indicate built-up surface heating; no roof-material or building-level survey data was analyzed — roof-level suitability requires field verification)."
            })

        # Opportunity C: Green Space & Urban Canopy Protection
        if ndvi_m >= 0.45 or p["gi_star_clusters"]["coldspot_99_pct_ward"] >= 10.0:
            opportunities.append({
                "action_type": "Existing Green Space & Canopy Protection",
                "evidence_basis": f"Substantial vegetative presence (mean NDVI: {ndvi_m:.4f}) or spatial cold-cluster buffering ({p['gi_star_clusters']['coldspot_99_pct_ward']:.2f}% cold cluster).",
                "target_priority_location": "Urban parks, mature avenue trees, and educational campus grounds.",
                "required_field_assessment": "Zoning ordinance protections against infill vegetation loss and tree health audits.",
                "confidence_level": "High (persistent cooling buffer evident across both wet and dry seasons)."
            })

        # Opportunity D: Shaded Pedestrian Corridors
        if p["rankings"]["rank_p90_lst"] <= 20 and p["rankings"]["rank_highest_ndbi"] <= 25:
            opportunities.append({
                "action_type": "Shaded Pedestrian Corridors & Urban Cool Corridors",
                "evidence_basis": f"Extreme localized peak surface temperatures (P90 LST: {p['lst']['p90_celsius']}°C, Rank {p['rankings']['rank_p90_lst']}) in dense built core (Mysuru 30 m Landsat observation).",
                "target_priority_location": "High-footfall commercial thoroughfares and transit-adjacent streets.",
                "required_field_assessment": "Pedestrian footfall counts, road right-of-way widths, and underground utility alignment.",
                "confidence_level": "Medium (based on Mysuru 30 m satellite P90 LST and NDBI; street-level pedestrian thermal comfort or air-temperature cooling magnitudes are general urban-climatology principles, not Mysuru-specific street-sensor measurements)."
            })

        # Opportunity E: Lake & Water-Body Microclimatic Buffer Restoration
        if len(lakes) > 0:
            for lk in lakes:
                # Determine confidence based on actual detection status
                lake_status = lk.get("status_note", "")
                if "Clean water surface detected" in lake_status:
                    lake_confidence = "Medium-High (clean open-water surface detected; satellite LST shows 2.5°C to 5.7°C lower surface temperature than surrounding built pixels — this is a radiometric surface-temperature contrast, not proven atmospheric air-temperature cooling)."
                elif "Partial detection" in lake_status:
                    lake_confidence = "Medium (partial water surface detected in dry season only; seasonal weed/hyacinth cover limits thermal analysis confidence)."
                elif "Marginal detection" in lake_status:
                    lake_confidence = "Exploratory (marginal water detection; extensive macrophyte/weed canopy prevents reliable radiometric cooling quantification — field verification required)."
                else:
                    lake_confidence = "Exploratory (water surface undetected by satellite optical threshold due to complete weed/macrophyte cover — proximity-based candidate only; field verification required)."
                opportunities.append({
                    "action_type": f"Water Body Restoration & Buffer Assessment: {lk['lake_name']}",
                    "evidence_basis": f"Ward intersects or buffers {lk['lake_name']} ({lk['relationship']}). {lk['status_note']}.",
                    "target_priority_location": f"Shoreline buffer zone and catchment inlets of {lk['lake_name']}.",
                    "required_field_assessment": "In-situ limnological water quality testing, macrophyte/weed clearing feasibility, and wetland buffer demarcation.",
                    "confidence_level": lake_confidence
                })

        p["planning_opportunities"] = opportunities
        p["planning_disclaimer"] = (
            "These evidence-based planning opportunities represent data-driven decision-support candidates "
            "derived from multi-temporal satellite observations. They do NOT constitute confirmed municipal government mandates, "
            "legal zoning orders, or official MCC budget allocations. Detailed on-site municipal engineering, cadastre verification, "
            "and public consultation are required prior to any civic intervention."
        )

        ward_planning_list.append({
            "ward_no": wno,
            "ward_name": wname,
            "opportunities_count": len(opportunities),
            "opportunities": opportunities,
            "disclaimer": p["planning_disclaimer"]
        })

    # 7. Write structured manifests
    manifests_dir = base_dir / "manifests"
    manifests_dir.mkdir(parents=True, exist_ok=True)

    # A. Full rich profiles (JSON)
    intelligence_json_path = manifests_dir / "ward_climate_intelligence.json"
    with open(intelligence_json_path, "w", encoding="utf-8") as f:
        json.dump(ward_profiles, f, indent=2)
    logger.info(f"Saved {intelligence_json_path}")

    # B. Tabular summary (CSV)
    summary_csv_path = manifests_dir / "ward_summary_table.csv"
    df_summary.sort_values("ward_no").to_csv(summary_csv_path, index=False)
    logger.info(f"Saved {summary_csv_path}")

    # C. Rankings table (CSV)
    rankings_cols = [
        "ward_no", "ward_name", "kgis_ward_id",
        "rank_mean_lst", "mean_lst_celsius",
        "rank_median_lst", "median_lst_celsius",
        "rank_p90_lst", "p90_lst_celsius",
        "rank_lowest_ndvi", "mean_ndvi",
        "rank_highest_ndbi", "mean_ndbi",
        "rank_rf_hotspot_pct", "rf_hotspot_pct_built",
        "rank_persistent_hotspot_pct", "persistent_hotspot_pct",
        "rank_gi_hot99_pct", "gi_star_hot99_pct"
    ]
    rankings_csv_path = manifests_dir / "ward_rankings.csv"
    df_summary[rankings_cols].sort_values("rank_mean_lst").to_csv(rankings_csv_path, index=False)
    logger.info(f"Saved {rankings_csv_path}")

    # D. Timeseries dictionary (JSON)
    timeseries_json_path = manifests_dir / "ward_timeseries.json"
    with open(timeseries_json_path, "w", encoding="utf-8") as f:
        json.dump(ward_timeseries_dict, f, indent=2)
    logger.info(f"Saved {timeseries_json_path}")

    # E. Planning recommendations (JSON)
    recommendations_json_path = manifests_dir / "ward_planning_recommendations.json"
    with open(recommendations_json_path, "w", encoding="utf-8") as f:
        json.dump(ward_planning_list, f, indent=2)
    logger.info(f"Saved {recommendations_json_path}")

    print("\n" + "="*80)
    print("PHASE 8 WARD CLIMATE INTELLIGENCE COMPUTATION COMPLETE")
    print("="*80)
    print(f"Total Wards Profiled: {len(ward_profiles)}")
    print(f"Top 5 Wards by Mean LST:")
    print(df_summary.sort_values("rank_mean_lst")[["ward_no", "ward_name", "mean_lst_celsius", "rank_mean_lst", "rank_lowest_ndvi", "rank_highest_ndbi"]].head(5).to_string())
    print(f"\nTop 5 Wards by Persistent Hotspot %:")
    print(df_summary.sort_values("rank_persistent_hotspot_pct")[["ward_no", "ward_name", "persistent_hotspot_pct", "persistent_hotspot_km2", "rank_persistent_hotspot_pct"]].head(5).to_string())

if __name__ == "__main__":
    run_phase8_ward_intelligence()
