import os
import glob
from pathlib import Path
import numpy as np
import pandas as pd
import rasterio

def window_sum_2d(arr, pad_w=2):
    """Computes moving window sum of size (2*pad_w + 1) using 2D prefix sum (integral image)."""
    h, w = arr.shape
    # Pad array with zeros
    padded = np.pad(arr, pad_w, mode='constant', constant_values=0)
    # Integral image
    integ = np.pad(padded, ((1, 0), (1, 0)), mode='constant', constant_values=0).cumsum(0).cumsum(1)
    
    # Coordinates in integral image:
    # For pixel (r, c) in original image, padded indices are (r + pad_w, c + pad_w)
    # Window spans [r: r + 2*pad_w + 1, c: c + 2*pad_w + 1] in padded coords
    r1 = np.arange(h)
    r2 = r1 + 2 * pad_w + 1
    c1 = np.arange(w)
    c2 = c1 + 2 * pad_w + 1
    
    R1, C1 = np.meshgrid(r1, c1, indexing='ij')
    R2, C2 = np.meshgrid(r2, c2, indexing='ij')
    
    w_sum = integ[R2, C2] - integ[R1, C2] - integ[R2, C1] + integ[R1, C1]
    return w_sum.astype(np.float64)

def run_hotspots_persistence_gistar():
    print("="*80)
    print("PHASE 7: THERMAL HOTSPOT IDENTIFICATION, PERSISTENCE & GETIS-ORD GI*")
    print("="*80)

    base_dir = Path(".")
    scene_manifest_path = base_dir / "manifests" / "landsat_scene_manifest.csv"
    df_scenes = pd.read_csv(scene_manifest_path)

    # Load built-up mask (Step 9)
    built_mask_path = base_dir / "data" / "step9" / "built_mask_30m.tif"
    with rasterio.open(built_mask_path) as s_b:
        arr_built = s_b.read(1)
        is_built = (arr_built == 1)

    # Setup directories
    hotspots_dir = base_dir / "data" / "processed" / "landsat" / "hotspots"
    persistence_dir = base_dir / "data" / "processed" / "landsat" / "persistence"
    clusters_dir = base_dir / "data" / "processed" / "landsat" / "clusters"
    hotspots_dir.mkdir(parents=True, exist_ok=True)
    persistence_dir.mkdir(parents=True, exist_ok=True)
    clusters_dir.mkdir(parents=True, exist_ok=True)

    # Reference metadata from first LST
    first_lst_path = df_scenes.iloc[0]["output_lst_path"]
    with rasterio.open(first_lst_path) as src:
        meta_float = src.meta.copy()
        meta_float.update(dtype=rasterio.float32, nodata=-9999.0)
        meta_int = src.meta.copy()
        meta_int.update(dtype=rasterio.int16, nodata=-9999)
        height, width = src.shape

    valid_obs_count = np.zeros((height, width), dtype=np.int16)
    hotspot_obs_count = np.zeros((height, width), dtype=np.int16)
    lst_sum = np.zeros((height, width), dtype=np.float64)
    lst_count = np.zeros((height, width), dtype=np.int32)

    hotspot_manifest_list = []

    print(f"Processing 25 historical dates for thermal hotspot identification...")
    for idx, row in df_scenes.iterrows():
        date = row["acquisition_date"]
        sensor = row["sensor"]
        ym = row["year_month"]

        lst_path = base_dir / row["output_lst_path"]
        valid_path = base_dir / row["output_valid_path"]

        with rasterio.open(lst_path) as s_l:
            arr_lst = s_l.read(1)
        with rasterio.open(valid_path) as s_v:
            arr_val = s_v.read(1)

        valid_mask = (arr_val == 1) & (arr_lst != -9999.0) & (~np.isnan(arr_lst))
        valid_built_mask = valid_mask & is_built

        n_valid_built = int(np.sum(valid_built_mask))

        if n_valid_built < 100:
            print(f"  {date}: Insufficient valid built pixels ({n_valid_built}). Skipping date.")
            hotspot_manifest_list.append({
                "acquisition_date": date,
                "year_month": ym,
                "sensor": sensor,
                "valid_built_pixels": n_valid_built,
                "p80_threshold_celsius": None,
                "hotspot_pixels": 0,
                "hotspot_pct_built": 0.0,
                "status": "cloud_obscured"
            })
            continue

        # Compute P80 on valid built pixels
        built_lst = arr_lst[valid_built_mask]
        p80_thresh = float(np.percentile(built_lst, 80))

        # Binary hotspot map: 1 if LST >= P80 on built, 0 if LST < P80 on built, -9999 otherwise
        arr_hotspot = np.full((height, width), -9999, dtype=np.int16)
        arr_hotspot[valid_built_mask & (arr_lst >= p80_thresh)] = 1
        arr_hotspot[valid_built_mask & (arr_lst < p80_thresh)] = 0

        # Save single-date hotspot raster
        hotspot_out_path = hotspots_dir / f"hotspot_{date}.tif"
        with rasterio.open(hotspot_out_path, "w", **meta_int) as dst:
            dst.write(arr_hotspot, 1)

        # Accumulate persistence on valid built pixels
        valid_obs_count[valid_built_mask] += 1
        hotspot_obs_count[valid_built_mask & (arr_lst >= p80_thresh)] += 1

        # Accumulate mean LST across valid pixels for Gi* analysis
        lst_sum[valid_mask] += arr_lst[valid_mask]
        lst_count[valid_mask] += 1

        n_hotspots = int(np.sum(arr_hotspot == 1))
        hotspot_pct = round((n_hotspots / n_valid_built) * 100, 2)

        hotspot_manifest_list.append({
            "acquisition_date": date,
            "year_month": ym,
            "sensor": sensor,
            "valid_built_pixels": n_valid_built,
            "p80_threshold_celsius": round(p80_thresh, 2),
            "hotspot_pixels": n_hotspots,
            "hotspot_pct_built": hotspot_pct,
            "status": "valid"
        })

    # Save hotspot manifest
    pd.DataFrame(hotspot_manifest_list).to_csv("manifests/historical_hotspot_thresholds.csv", index=False)
    print("Saved manifests/historical_hotspot_thresholds.csv")

    # ── HOTSPOT PERSISTENCE CALCULATION ──
    print("\nComputing multi-temporal hotspot persistence...")
    # Denominator is valid_obs_count!
    has_valid_obs = (valid_obs_count >= 5) # require at least 5 valid observations (~20%)

    arr_persistence_cont = np.full((height, width), -9999.0, dtype=np.float32)
    arr_persistence_cont[has_valid_obs] = (
        hotspot_obs_count[has_valid_obs].astype(np.float32) / valid_obs_count[has_valid_obs].astype(np.float32)
    ) * 100.0

    # Categorical persistence: 0=None (0%), 1=Transient (1-39%), 2=Moderate (40-69%), 3=Persistent (>=70%)
    arr_persistence_cat = np.full((height, width), -9999, dtype=np.int16)
    arr_persistence_cat[has_valid_obs & (arr_persistence_cont == 0)] = 0
    arr_persistence_cat[has_valid_obs & (arr_persistence_cont > 0) & (arr_persistence_cont < 40)] = 1
    arr_persistence_cat[has_valid_obs & (arr_persistence_cont >= 40) & (arr_persistence_cont < 70)] = 2
    arr_persistence_cat[has_valid_obs & (arr_persistence_cont >= 70)] = 3

    # Save persistence rasters
    p_cont_path = persistence_dir / "historical_persistence_continuous_30m.tif"
    p_cat_path = persistence_dir / "historical_persistence_categorical_30m.tif"
    p_val_path = persistence_dir / "historical_valid_observation_count_30m.tif"

    with rasterio.open(p_cont_path, "w", **meta_float) as dst:
        dst.write(arr_persistence_cont, 1)
    with rasterio.open(p_cat_path, "w", **meta_int) as dst:
        dst.write(arr_persistence_cat, 1)
    with rasterio.open(p_val_path, "w", **meta_int) as dst:
        dst.write(valid_obs_count, 1)

    # Persistence summary
    n_analyzed = int(np.sum(has_valid_obs))
    n_none = int(np.sum(arr_persistence_cat == 0))
    n_trans = int(np.sum(arr_persistence_cat == 1))
    n_mod = int(np.sum(arr_persistence_cat == 2))
    n_pers = int(np.sum(arr_persistence_cat == 3))
    n_insuf = int(np.sum((is_built) & (~has_valid_obs)))

    persistence_summary = [
        {"category": "None (0%)", "code": 0, "pixels": n_none, "area_km2": round(n_none * 0.0009, 2), "pct": round(n_none / n_analyzed * 100, 2)},
        {"category": "Transient (1-39%)", "code": 1, "pixels": n_trans, "area_km2": round(n_trans * 0.0009, 2), "pct": round(n_trans / n_analyzed * 100, 2)},
        {"category": "Moderate (40-69%)", "code": 2, "pixels": n_mod, "area_km2": round(n_mod * 0.0009, 2), "pct": round(n_mod / n_analyzed * 100, 2)},
        {"category": "Persistent (>=70%)", "code": 3, "pixels": n_pers, "area_km2": round(n_pers * 0.0009, 2), "pct": round(n_pers / n_analyzed * 100, 2)},
        {"category": "Insufficient Support (<5 obs)", "code": -9999, "pixels": n_insuf, "area_km2": round(n_insuf * 0.0009, 2), "pct": None}
    ]
    pd.DataFrame(persistence_summary).to_csv("manifests/historical_persistence_summary.csv", index=False)
    print("Saved manifests/historical_persistence_summary.csv")

    # ── GETIS-ORD GI* SPATIAL CLUSTERING ──
    print("\nComputing Getis-Ord Gi* spatial clustering on multi-temporal mean LST...")
    has_lst = (lst_count >= 5)
    mean_lst = np.zeros((height, width), dtype=np.float64)
    mean_lst[has_lst] = (lst_sum[has_lst] / lst_count[has_lst])

    valid_vals = mean_lst[has_lst]
    global_mean = float(np.mean(valid_vals))
    global_std = float(np.std(valid_vals))
    n_total = float(len(valid_vals))

    # Local sum of x and local sum of weights (5x5 window, pad_w = 2)
    # Mask of valid data
    mask_float = has_lst.astype(np.float64)
    val_float = np.where(has_lst, mean_lst, 0.0)

    sum_x_local = window_sum_2d(val_float, pad_w=2)
    sum_w_local = window_sum_2d(mask_float, pad_w=2)
    sum_w2_local = sum_w_local # Since w_ij in binary window is 1, w_ij^2 = 1, so sum(w_ij^2) == sum(w_ij)

    # Compute Gi* Z-score
    # Gi* = (sum_x - global_mean * sum_w) / (global_std * sqrt( (n * sum_w2 - sum_w^2) / (n - 1) ))
    denom_inner = (n_total * sum_w2_local - (sum_w_local ** 2)) / (n_total - 1.0)
    denom_inner = np.maximum(denom_inner, 0.0)
    denom = global_std * np.sqrt(denom_inner)

    gi_zscore = np.full((height, width), -9999.0, dtype=np.float32)
    valid_gi = has_lst & (sum_w_local >= 5) & (denom > 1e-6)
    gi_zscore[valid_gi] = (sum_x_local[valid_gi] - global_mean * sum_w_local[valid_gi]) / denom[valid_gi]

    # Cluster classification:
    # +3: Hotspot 99% (Z > 2.58)
    # +2: Hotspot 95% (1.96 < Z <= 2.58)
    # +1: Hotspot 90% (1.65 < Z <= 1.96)
    #  0: Not Significant (-1.65 <= Z <= 1.65)
    # -1: Coldspot 90% (-1.96 <= Z < -1.65)
    # -2: Coldspot 95% (-2.58 <= Z < -1.96)
    # -3: Coldspot 99% (Z < -2.58)
    gi_clusters = np.full((height, width), -9999, dtype=np.int16)
    z = gi_zscore

    gi_clusters[valid_gi & (z > 2.58)] = 3
    gi_clusters[valid_gi & (z > 1.96) & (z <= 2.58)] = 2
    gi_clusters[valid_gi & (z > 1.65) & (z <= 1.96)] = 1
    gi_clusters[valid_gi & (z >= -1.65) & (z <= 1.65)] = 0
    gi_clusters[valid_gi & (z >= -1.96) & (z < -1.65)] = -1
    gi_clusters[valid_gi & (z >= -2.58) & (z < -1.96)] = -2
    gi_clusters[valid_gi & (z < -2.58)] = -3

    # Save Gi* rasters
    gi_stat_path = clusters_dir / "historical_gi_star_statistic_30m.tif"
    gi_clust_path = clusters_dir / "historical_gi_star_clusters_30m.tif"

    with rasterio.open(gi_stat_path, "w", **meta_float) as dst:
        dst.write(gi_zscore, 1)
    with rasterio.open(gi_clust_path, "w", **meta_int) as dst:
        dst.write(gi_clusters, 1)

    # Gi* Cluster Summary
    n_gi_valid = int(np.sum(valid_gi))
    cluster_definitions = [
        {"cluster_type": "Hotspot 99% (p < 0.01)", "code": 3, "color_hex": "#b91c1c"},
        {"cluster_type": "Hotspot 95% (p < 0.05)", "code": 2, "color_hex": "#ef4444"},
        {"cluster_type": "Hotspot 90% (p < 0.10)", "code": 1, "color_hex": "#f97316"},
        {"cluster_type": "Not Significant", "code": 0, "color_hex": "#94a3b8"},
        {"cluster_type": "Coldspot 90% (p < 0.10)", "code": -1, "color_hex": "#38bdf8"},
        {"cluster_type": "Coldspot 95% (p < 0.05)", "code": -2, "color_hex": "#3b82f6"},
        {"cluster_type": "Coldspot 99% (p < 0.01)", "code": -3, "color_hex": "#1d4ed8"},
    ]
    gi_summary_list = []
    for c in cluster_definitions:
        code = c["code"]
        px = int(np.sum(gi_clusters == code))
        area = round(px * 0.0009, 2)
        pct = round(px / n_gi_valid * 100, 2)
        gi_summary_list.append({
            "cluster_type": c["cluster_type"],
            "code": code,
            "pixels": px,
            "area_km2": area,
            "percentage": pct,
            "color_hex": c["color_hex"]
        })

    pd.DataFrame(gi_summary_list).to_csv("manifests/historical_gi_star_summary.csv", index=False)
    print("Saved manifests/historical_gi_star_summary.csv")

    print("\nSummary Results:")
    print(f"  Persistent Hotspots (>=70% recurrence): {n_pers} pixels ({round(n_pers*0.0009, 2)} km²)")
    print(f"  Statistically Significant Gi* Hotspots (99%): {int(np.sum(gi_clusters == 3))} pixels")
    print(f"  Statistically Significant Gi* Coldspots (99%): {int(np.sum(gi_clusters == -3))} pixels")

if __name__ == "__main__":
    run_hotspots_persistence_gistar()
