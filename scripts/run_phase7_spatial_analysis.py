import os
import glob
import json
from pathlib import Path
import numpy as np
import pandas as pd
import rasterio
from rasterio import features

def calc_pearson_spearman(x, y):
    r = float(np.corrcoef(x, y)[0, 1])
    rx = pd.Series(x).rank().values
    ry = pd.Series(y).rank().values
    rho = float(np.corrcoef(rx, ry)[0, 1])
    return r, rho

def run_spatial_analysis():
    print("="*80)
    print("PHASE 7: HISTORICAL SPATIAL ANALYSIS (LST, NDVI, NDBI)")
    print("="*80)

    base_dir = Path(".")
    scene_manifest_path = base_dir / "manifests" / "landsat_scene_manifest.csv"
    if not scene_manifest_path.exists():
        raise FileNotFoundError("landsat_scene_manifest.csv not found!")

    df_scenes = pd.read_csv(scene_manifest_path)
    print(f"Loaded {len(df_scenes)} historical observation dates from scene manifest.")

    # Load MCC Dissolved boundary to create Urban (MCC) vs Peri-Urban (AOI non-MCC) masks
    with open("data/boundaries/mcc_boundary_dissolved.geojson", "r", encoding="utf-8") as f:
        mcc_geojson = json.load(f)

    # Reference transform from first LST raster
    first_lst_path = df_scenes.iloc[0]["output_lst_path"]
    with rasterio.open(first_lst_path) as src:
        meta = src.meta.copy()
        nodata = src.nodata

    mcc_mask = features.rasterize(
        [(mcc_geojson["geometry"], 1)],
        out_shape=(meta['height'], meta['width']),
        transform=meta['transform'],
        fill=0,
        dtype=np.uint8
    )
    is_mcc = (mcc_mask == 1)
    is_periurban = (mcc_mask == 0)

    lst_stats_list = []
    ndvi_stats_list = []
    ndbi_stats_list = []
    urban_periurban_list = []
    corr_list = []

    for idx, row in df_scenes.iterrows():
        date = row["acquisition_date"]
        sensor = row["sensor"]
        ym = row["year_month"]

        lst_path = base_dir / row["output_lst_path"]
        ndvi_path = base_dir / row["output_ndvi_path"]
        ndbi_path = base_dir / row["output_ndbi_path"]
        valid_path = base_dir / row["output_valid_path"]

        with rasterio.open(lst_path) as s_lst:
            arr_lst = s_lst.read(1)
        with rasterio.open(ndvi_path) as s_ndvi:
            arr_ndvi = s_ndvi.read(1)
        with rasterio.open(ndbi_path) as s_ndbi:
            arr_ndbi = s_ndbi.read(1)
        with rasterio.open(valid_path) as s_val:
            arr_val = s_val.read(1)

        # Spatially valid pixels (valid mask == 1, not nodata)
        valid_mask = (arr_val == 1) & (arr_lst != nodata) & (~np.isnan(arr_lst)) & \
                     (arr_ndvi != nodata) & (~np.isnan(arr_ndvi)) & \
                     (arr_ndbi != nodata) & (~np.isnan(arr_ndbi))

        total_pixels = arr_lst.size
        valid_pixels = int(np.sum(valid_mask))
        valid_fraction = valid_pixels / total_pixels

        if valid_pixels == 0:
            print(f"Warning: 0 valid pixels for {date}")
            continue

        v_lst = arr_lst[valid_mask]
        v_ndvi = arr_ndvi[valid_mask]
        v_ndbi = arr_ndbi[valid_mask]

        # 1. LST Statistics
        lst_stats = {
            "acquisition_date": date,
            "year_month": ym,
            "sensor": sensor,
            "total_pixels": total_pixels,
            "valid_pixels": valid_pixels,
            "valid_fraction": round(valid_fraction, 4),
            "mean_celsius": round(float(np.mean(v_lst)), 2),
            "median_celsius": round(float(np.median(v_lst)), 2),
            "min_celsius": round(float(np.min(v_lst)), 2),
            "max_celsius": round(float(np.max(v_lst)), 2),
            "std_celsius": round(float(np.std(v_lst)), 2),
            "p20_celsius": round(float(np.percentile(v_lst, 20)), 2),
            "p50_celsius": round(float(np.percentile(v_lst, 50)), 2),
            "p80_celsius": round(float(np.percentile(v_lst, 80)), 2),
            "p90_celsius": round(float(np.percentile(v_lst, 90)), 2),
        }
        lst_stats_list.append(lst_stats)

        # 2. NDVI Statistics
        ndvi_stats = {
            "acquisition_date": date,
            "year_month": ym,
            "sensor": sensor,
            "valid_pixels": valid_pixels,
            "mean": round(float(np.mean(v_ndvi)), 4),
            "median": round(float(np.median(v_ndvi)), 4),
            "min": round(float(np.min(v_ndvi)), 4),
            "max": round(float(np.max(v_ndvi)), 4),
            "std": round(float(np.std(v_ndvi)), 4),
            "low_veg_fraction_under_0_2": round(float(np.sum(v_ndvi < 0.2) / valid_pixels), 4),
            "high_veg_fraction_above_0_4": round(float(np.sum(v_ndvi >= 0.4) / valid_pixels), 4),
        }
        ndvi_stats_list.append(ndvi_stats)

        # 3. NDBI Statistics
        ndbi_stats = {
            "acquisition_date": date,
            "year_month": ym,
            "sensor": sensor,
            "valid_pixels": valid_pixels,
            "mean": round(float(np.mean(v_ndbi)), 4),
            "median": round(float(np.median(v_ndbi)), 4),
            "min": round(float(np.min(v_ndbi)), 4),
            "max": round(float(np.max(v_ndbi)), 4),
            "std": round(float(np.std(v_ndbi)), 4),
            "high_ndbi_fraction_above_0_0": round(float(np.sum(v_ndbi > 0.0) / valid_pixels), 4),
            "high_ndbi_fraction_above_0_1": round(float(np.sum(v_ndbi > 0.1) / valid_pixels), 4),
        }
        ndbi_stats_list.append(ndbi_stats)

        # 4. Urban (MCC) vs. Peri-Urban (AOI non-MCC)
        mcc_valid = valid_mask & is_mcc
        peri_valid = valid_mask & is_periurban

        mcc_n = int(np.sum(mcc_valid))
        peri_n = int(np.sum(peri_valid))

        mcc_lst = arr_lst[mcc_valid] if mcc_n > 0 else np.array([])
        peri_lst = arr_lst[peri_valid] if peri_n > 0 else np.array([])
        mcc_ndvi = arr_ndvi[mcc_valid] if mcc_n > 0 else np.array([])
        peri_ndvi = arr_ndvi[peri_valid] if peri_n > 0 else np.array([])
        mcc_ndbi = arr_ndbi[mcc_valid] if mcc_n > 0 else np.array([])
        peri_ndbi = arr_ndbi[peri_valid] if peri_n > 0 else np.array([])

        urban_periurban_list.append({
            "acquisition_date": date,
            "year_month": ym,
            "sensor": sensor,
            "mcc_valid_pixels": mcc_n,
            "mcc_lst_mean": round(float(np.mean(mcc_lst)), 2) if mcc_n > 0 else None,
            "mcc_ndvi_mean": round(float(np.mean(mcc_ndvi)), 4) if mcc_n > 0 else None,
            "mcc_ndbi_mean": round(float(np.mean(mcc_ndbi)), 4) if mcc_n > 0 else None,
            "periurban_valid_pixels": peri_n,
            "periurban_lst_mean": round(float(np.mean(peri_lst)), 2) if peri_n > 0 else None,
            "periurban_ndvi_mean": round(float(np.mean(peri_ndvi)), 4) if peri_n > 0 else None,
            "periurban_ndbi_mean": round(float(np.mean(peri_ndbi)), 4) if peri_n > 0 else None,
            "lst_mcc_minus_periurban": round(float(np.mean(mcc_lst) - np.mean(peri_lst)), 2) if (mcc_n > 0 and peri_n > 0) else None,
            "ndbi_mcc_minus_periurban": round(float(np.mean(mcc_ndbi) - np.mean(peri_ndbi)), 4) if (mcc_n > 0 and peri_n > 0) else None,
            "ndvi_mcc_minus_periurban": round(float(np.mean(mcc_ndvi) - np.mean(peri_ndvi)), 4) if (mcc_n > 0 and peri_n > 0) else None,
        })

        # 5. Spatial Correlations (Subsampled 10,000 points to calculate fast & handle spatial autocorrelation)
        np.random.seed(42)
        sample_size = min(10000, valid_pixels)
        sample_idx = np.random.choice(valid_pixels, size=sample_size, replace=False)
        s_lst = v_lst[sample_idx]
        s_ndvi = v_ndvi[sample_idx]
        s_ndbi = v_ndbi[sample_idx]

        r_lst_ndvi, rho_lst_ndvi = calc_pearson_spearman(s_lst, s_ndvi)
        r_lst_ndbi, rho_lst_ndbi = calc_pearson_spearman(s_lst, s_ndbi)
        r_ndvi_ndbi, rho_ndvi_ndbi = calc_pearson_spearman(s_ndvi, s_ndbi)

        corr_list.append({
            "acquisition_date": date,
            "year_month": ym,
            "sensor": sensor,
            "sampled_pixels": sample_size,
            "pearson_r_lst_ndvi": round(float(r_lst_ndvi), 4),
            "spearman_rho_lst_ndvi": round(float(rho_lst_ndvi), 4),
            "pearson_r_lst_ndbi": round(float(r_lst_ndbi), 4),
            "spearman_rho_lst_ndbi": round(float(rho_lst_ndbi), 4),
            "pearson_r_ndvi_ndbi": round(float(r_ndvi_ndbi), 4),
            "spearman_rho_ndvi_ndbi": round(float(rho_ndvi_ndbi), 4),
            "notes": "Sampled valid pixels across Mysuru AOI; spatial autocorrelation noted."
        })

    # Save to manifests
    pd.DataFrame(lst_stats_list).to_csv("manifests/historical_spatial_statistics_lst.csv", index=False)
    pd.DataFrame(ndvi_stats_list).to_csv("manifests/historical_spatial_statistics_ndvi.csv", index=False)
    pd.DataFrame(ndbi_stats_list).to_csv("manifests/historical_spatial_statistics_ndbi.csv", index=False)
    pd.DataFrame(urban_periurban_list).to_csv("manifests/historical_urban_vs_periurban_comparison.csv", index=False)
    pd.DataFrame(corr_list).to_csv("manifests/historical_correlation_summary.csv", index=False)

    print("Successfully generated all 5 spatial analysis manifests in manifests/!")
    df_u = pd.DataFrame(urban_periurban_list)
    print(f"\nMean LST (MCC Urban vs Peri-Urban):")
    print(f"  Average MCC LST:        {df_u['mcc_lst_mean'].mean():.2f} °C")
    print(f"  Average Peri-Urban LST: {df_u['periurban_lst_mean'].mean():.2f} °C")
    print(f"  Average Urban-Rural ΔT: {df_u['lst_mcc_minus_periurban'].mean():.2f} °C")

    df_c = pd.DataFrame(corr_list)
    print(f"\nAverage Spatial Correlations across 25 Observations:")
    print(f"  LST vs NDVI (Pearson r):  {df_c['pearson_r_lst_ndvi'].mean():.4f} (Vegetation cooling)")
    print(f"  LST vs NDBI (Pearson r):  {df_c['pearson_r_lst_ndbi'].mean():.4f} (Built-up heating)")
    print(f"  NDVI vs NDBI (Pearson r): {df_c['pearson_r_ndvi_ndbi'].mean():.4f} (Vegetation vs Built inverse)")

if __name__ == "__main__":
    run_spatial_analysis()
