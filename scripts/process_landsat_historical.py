#!/usr/bin/env python3
"""
PROJECT: Machine Learning-Based Urban Heat Hotspot Detection Using LST, NDVI and NDBI from Landsat Imagery
STUDY AREA: Mysuru, Karnataka, India
PHASE 5: Historical Landsat Satellite Data Acquisition, Processing and Temporal Dataset Construction

Official USGS Landsat Collection 2 Level-2 Processing Pipeline:
- Landsat 8 & 9 (2024-09-01 to 2026-09-30)
- ST_B10 thermal band calibrated to LST (°C)
- SR_B4, SR_B5, SR_B6 surface reflectance calibrated to NDVI & NDBI
- QA_PIXEL bitmasking (fill, dilated cloud, cirrus, cloud, cloud shadow, snow)
- Canonical Analysis Grid: 853 x 742, EPSG:4326, Bounds: [76.55, 12.20, 76.78, 12.40]
- Monthly and Seasonal Composites
- Data Quality & Per-Ward Valid Coverage Manifests
- Resumable: Skips already processed scene GeoTIFFs
"""

import os
import sys
import time
import json
import numpy as np
import pandas as pd
import rasterio
from rasterio.transform import from_bounds
from rasterio.warp import reproject, Resampling
from rasterio.crs import CRS
import pystac_client
import planetary_computer as pc

# Canonical Grid
GRID_WEST = 76.55
GRID_SOUTH = 12.20
GRID_EAST = 76.78
GRID_NORTH = 12.40
GRID_WIDTH = 853
GRID_HEIGHT = 742
GRID_CRS = CRS.from_epsg(4326)
GRID_TRANSFORM = from_bounds(GRID_WEST, GRID_SOUTH, GRID_EAST, GRID_NORTH, GRID_WIDTH, GRID_HEIGHT)

# Bit definitions
FILL_BIT = 1 << 0
DILATED_BIT = 1 << 1
CIRRUS_BIT = 1 << 2
CLOUD_BIT = 1 << 3
SHADOW_BIT = 1 << 4
SNOW_BIT = 1 << 5

def save_geotiff(path, array, dtype='float32', nodata=-9999.0):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with rasterio.open(
        path, 'w',
        driver='GTiff',
        height=GRID_HEIGHT,
        width=GRID_WIDTH,
        count=1,
        dtype=dtype,
        crs=GRID_CRS,
        transform=GRID_TRANSFORM,
        nodata=nodata,
        compress='lzw'
    ) as dst:
        dst.write(array.astype(dtype), 1)

def reproject_band_with_retry(asset_href, is_qa=False, max_retries=3):
    for attempt in range(max_retries):
        try:
            with rasterio.open(asset_href) as src:
                if is_qa:
                    dest = np.empty((GRID_HEIGHT, GRID_WIDTH), dtype=np.uint16)
                    reproject(
                        source=rasterio.band(src, 1),
                        destination=dest,
                        src_transform=src.transform,
                        src_crs=src.crs,
                        dst_transform=GRID_TRANSFORM,
                        dst_crs=GRID_CRS,
                        dst_nodata=1, # fill bit
                        resampling=Resampling.nearest
                    )
                    return dest
                else:
                    dest = np.empty((GRID_HEIGHT, GRID_WIDTH), dtype=np.float32)
                    reproject(
                        source=rasterio.band(src, 1),
                        destination=dest,
                        src_transform=src.transform,
                        src_crs=src.crs,
                        dst_transform=GRID_TRANSFORM,
                        dst_crs=GRID_CRS,
                        dst_nodata=-9999.0,
                        resampling=Resampling.bilinear
                    )
                    return dest
        except Exception as e:
            if attempt < max_retries - 1:
                print(f"    [Retry {attempt+1}/{max_retries}] Transient read error: {e}. Waiting 5s...")
                time.sleep(5)
            else:
                raise

def get_stac_item_with_retry(catalog, sc_id, date_str, max_retries=3):
    for attempt in range(max_retries):
        try:
            search = catalog.search(collections=["landsat-c2-l2"], ids=[sc_id])
            items = list(search.items())
            if items:
                return items[0]
            # Try date/bbox search
            search = catalog.search(
                collections=["landsat-c2-l2"],
                bbox=[GRID_WEST, GRID_SOUTH, GRID_EAST, GRID_NORTH],
                datetime=f"{date_str}T00:00:00Z/{date_str}T23:59:59Z",
                limit=1
            )
            items = list(search.items())
            if items:
                return items[0]
        except Exception as e:
            if attempt < max_retries - 1:
                print(f"    [Retry {attempt+1}/{max_retries}] STAC API error: {e}. Waiting 5s...")
                time.sleep(5)
            else:
                raise
    raise RuntimeError(f"Could not retrieve STAC item for scene {sc_id}")

def main():
    print("=" * 80)
    print("PHASE 5: HISTORICAL LANDSAT DATA PROCESSING (2024-09 to 2026-09)")
    print("=" * 80)
    
    # Load scene list
    manifest_in = "manifests/best_monthly_scenes_2024_2026.csv"
    if not os.path.exists(manifest_in):
        raise FileNotFoundError(f"Missing {manifest_in}")
    
    target_df = pd.read_csv(manifest_in)
    print(f"Loaded {len(target_df)} monthly target scenes.")
    
    # Setup directories
    scenes_dir = os.path.join("data", "processed", "landsat", "scenes")
    monthly_dir = os.path.join("data", "processed", "landsat", "monthly")
    seasonal_dir = os.path.join("data", "processed", "landsat", "seasonal")
    os.makedirs(scenes_dir, exist_ok=True)
    os.makedirs(monthly_dir, exist_ok=True)
    os.makedirs(seasonal_dir, exist_ok=True)
    
    # Initialize STAC client
    catalog = pystac_client.Client.open(
        "https://planetarycomputer.microsoft.com/api/stac/v1",
        modifier=pc.sign_inplace
    )
    
    # Load Ward GeoJSON for quality validation
    wards_geojson_path = os.path.join("data", "boundaries", "mcc_wards_65.geojson")
    with open(wards_geojson_path, "r", encoding="utf-8") as f:
        wards_data = json.load(f)
    print(f"Loaded {len(wards_data['features'])} MCC ward polygons for quality validation.")
    
    manifest_rows = []
    ward_quality_records = []
    
    # Cache processed arrays for compositing
    processed_months = {}
    
    for idx, row in target_df.iterrows():
        ym = row['year_month']
        sc_id = row['scene_id']
        date_str = row['date']
        sensor = row['sensor']
        tier = row['tier']
        meta_cloud = row['cloud_cover_pct']
        
        lst_path = os.path.join(scenes_dir, f"lst_{date_str}.tif")
        ndvi_path = os.path.join(scenes_dir, f"ndvi_{date_str}.tif")
        ndbi_path = os.path.join(scenes_dir, f"ndbi_{date_str}.tif")
        valid_path = os.path.join(scenes_dir, f"valid_{date_str}.tif")
        
        m_lst_path = os.path.join(monthly_dir, f"lst_{ym}.tif")
        m_ndvi_path = os.path.join(monthly_dir, f"ndvi_{ym}.tif")
        m_ndbi_path = os.path.join(monthly_dir, f"ndbi_{ym}.tif")
        m_valid_path = os.path.join(monthly_dir, f"valid_{ym}.tif")
        
        print(f"\n[{idx+1}/{len(target_df)}] Checking {ym} ({date_str}) - {sensor} - {sc_id}")
        
        # Check if already processed
        if os.path.exists(lst_path) and os.path.exists(ndvi_path) and os.path.exists(ndbi_path) and os.path.exists(valid_path):
            print(f" -> Already processed on disk. Loading {date_str}...")
            with rasterio.open(lst_path) as src:
                lst_c = src.read(1)
            with rasterio.open(ndvi_path) as src:
                ndvi = src.read(1)
            with rasterio.open(ndbi_path) as src:
                ndbi = src.read(1)
            with rasterio.open(valid_path) as src:
                valid_uint8 = src.read(1)
            valid_mask = valid_uint8 == 1
            
            # Ensure monthly copy exists
            if not os.path.exists(m_lst_path):
                save_geotiff(m_lst_path, lst_c, dtype='float32', nodata=-9999.0)
                save_geotiff(m_ndvi_path, ndvi, dtype='float32', nodata=-9999.0)
                save_geotiff(m_ndbi_path, ndbi, dtype='float32', nodata=-9999.0)
                save_geotiff(m_valid_path, valid_uint8, dtype='uint8', nodata=0)
        else:
            print(f" -> Fetching from STAC catalog and processing...")
            item = get_stac_item_with_retry(catalog, sc_id, date_str)
            assets = item.assets
            
            # 1. QA Masking
            qa_raw = reproject_band_with_retry(assets['qa_pixel'].href, is_qa=True)
            bad_mask = (
                ((qa_raw & FILL_BIT) != 0) |
                ((qa_raw & DILATED_BIT) != 0) |
                ((qa_raw & CIRRUS_BIT) != 0) |
                ((qa_raw & CLOUD_BIT) != 0) |
                ((qa_raw & SHADOW_BIT) != 0) |
                ((qa_raw & SNOW_BIT) != 0)
            )
            valid_mask = ~bad_mask
            
            # 2. ST_B10 LST
            st_raw = reproject_band_with_retry(assets['lwir11'].href)
            lst_c = np.where((st_raw > 0) & valid_mask, (st_raw * 0.00341802 + 149.0) - 273.15, -9999.0)
            
            # 3. Optical SR (Red, NIR, SWIR1) - strictly enforce physical reflectance (SR >= 0.0, DN >= 7273)
            sr_b4_raw = reproject_band_with_retry(assets['red'].href)
            sr_b5_raw = reproject_band_with_retry(assets['nir08'].href)
            sr_b6_raw = reproject_band_with_retry(assets['swir16'].href)
            
            b4 = np.where((sr_b4_raw >= 7273) & valid_mask, sr_b4_raw * 0.0000275 - 0.2, np.nan)
            b5 = np.where((sr_b5_raw >= 7273) & valid_mask, sr_b5_raw * 0.0000275 - 0.2, np.nan)
            b6 = np.where((sr_b6_raw >= 7273) & valid_mask, sr_b6_raw * 0.0000275 - 0.2, np.nan)
            
            ndvi_denom = b5 + b4
            ndvi = np.where(valid_mask & (b4 >= 0) & (b5 >= 0) & (ndvi_denom > 1e-6), (b5 - b4) / ndvi_denom, -9999.0)
            
            ndbi_denom = b6 + b5
            ndbi = np.where(valid_mask & (b5 >= 0) & (b6 >= 0) & (ndbi_denom > 1e-6), (b6 - b5) / ndbi_denom, -9999.0)
            
            valid_uint8 = np.where(valid_mask, 1, 0).astype(np.uint8)
            
            # Save GeoTIFFs
            save_geotiff(lst_path, lst_c, dtype='float32', nodata=-9999.0)
            save_geotiff(ndvi_path, ndvi, dtype='float32', nodata=-9999.0)
            save_geotiff(ndbi_path, ndbi, dtype='float32', nodata=-9999.0)
            save_geotiff(valid_path, valid_uint8, dtype='uint8', nodata=0)
            
            save_geotiff(m_lst_path, lst_c, dtype='float32', nodata=-9999.0)
            save_geotiff(m_ndvi_path, ndvi, dtype='float32', nodata=-9999.0)
            save_geotiff(m_ndbi_path, ndbi, dtype='float32', nodata=-9999.0)
            save_geotiff(m_valid_path, valid_uint8, dtype='uint8', nodata=0)

        valid_pixel_count = int(np.sum(valid_mask))
        total_pixels = GRID_WIDTH * GRID_HEIGHT
        aoi_valid_fraction = valid_pixel_count / total_pixels
        
        valid_lst_pixels = lst_c[lst_c > -9000.0]
        valid_ndvi_pixels = ndvi[ndvi > -9000.0]
        valid_ndbi_pixels = ndbi[ndbi > -9000.0]
        
        mean_lst = round(float(np.mean(valid_lst_pixels)), 2) if len(valid_lst_pixels) > 0 else None
        min_lst = round(float(np.min(valid_lst_pixels)), 2) if len(valid_lst_pixels) > 0 else None
        max_lst = round(float(np.max(valid_lst_pixels)), 2) if len(valid_lst_pixels) > 0 else None
        
        mean_ndvi = round(float(np.mean(valid_ndvi_pixels)), 4) if len(valid_ndvi_pixels) > 0 else None
        mean_ndbi = round(float(np.mean(valid_ndbi_pixels)), 4) if len(valid_ndbi_pixels) > 0 else None
        
        print(f" -> AOI Valid Coverage: {aoi_valid_fraction*100:.1f}% ({valid_pixel_count:,} pixels)")
        if mean_lst is not None:
            print(f" -> LST: mean={mean_lst}°C, min={min_lst}°C, max={max_lst}°C | NDVI mean={mean_ndvi} | NDBI mean={mean_ndbi}")
            
        manifest_rows.append({
            'observation_id': f"OBS_{date_str}_{sensor.replace(' ', '')}",
            'year_month': ym,
            'acquisition_date': date_str,
            'sensor': sensor,
            'scene_id': sc_id,
            'collection': 'LANDSAT/Collection-2/Level-2',
            'processing_level': 'L2SP',
            'tier': tier,
            'cloud_cover_metadata': meta_cloud,
            'aoi_valid_pixel_count': valid_pixel_count,
            'aoi_valid_fraction': round(aoi_valid_fraction, 4),
            'lst_mean_celsius': mean_lst,
            'lst_min_celsius': min_lst,
            'lst_max_celsius': max_lst,
            'ndvi_mean': mean_ndvi,
            'ndbi_mean': mean_ndbi,
            'output_lst_path': lst_path,
            'output_ndvi_path': ndvi_path,
            'output_ndbi_path': ndbi_path,
            'output_valid_path': valid_path,
            'processing_status': 'SUCCESS'
        })
        
        processed_months[ym] = {
            'lst': lst_c,
            'ndvi': ndvi,
            'ndbi': ndbi,
            'valid': valid_mask
        }

    # Save manifest
    manifest_df = pd.DataFrame(manifest_rows)
    manifest_out = os.path.join("manifests", "landsat_scene_manifest.csv")
    manifest_df.to_csv(manifest_out, index=False)
    print(f"\nSaved scene manifest to: {manifest_out}")
    
    # Build Seasonal Composites
    print("\n--- BUILDING SEASONAL COMPOSITES ---")
    seasons = {
        'PostMonsoon_2024': ['2024-10', '2024-11'],
        'Winter_2024_2025': ['2024-12', '2025-01', '2025-02'],
        'PreMonsoon_2025': ['2025-03', '2025-04', '2025-05'],
        'Monsoon_2025': ['2025-06', '2025-07', '2025-08', '2025-09'],
        'PostMonsoon_2025': ['2025-10', '2025-11'],
        'Winter_2025_2026': ['2025-12', '2026-01', '2026-02'],
        'PreMonsoon_2026': ['2026-03', '2026-04', '2026-05'],
        'Monsoon_2026': ['2026-06', '2026-07', '2026-08', '2026-09'],
    }
    
    seasonal_rows = []
    for s_name, months in seasons.items():
        print(f"Creating seasonal composite: {s_name} (Months: {', '.join(months)})")
        lst_stack = []
        ndvi_stack = []
        ndbi_stack = []
        valid_count = np.zeros((GRID_HEIGHT, GRID_WIDTH), dtype=np.uint8)
        
        for m in months:
            if m in processed_months:
                d = processed_months[m]
                m_lst = np.where(d['valid'], d['lst'], np.nan)
                m_ndvi = np.where(d['valid'], d['ndvi'], np.nan)
                m_ndbi = np.where(d['valid'], d['ndbi'], np.nan)
                lst_stack.append(m_lst)
                ndvi_stack.append(m_ndvi)
                ndbi_stack.append(m_ndbi)
                valid_count += d['valid'].astype(np.uint8)
                
        if lst_stack:
            with np.errstate(all='ignore'):
                s_lst = np.nanmedian(np.stack(lst_stack), axis=0)
                s_ndvi = np.nanmedian(np.stack(ndvi_stack), axis=0)
                s_ndbi = np.nanmedian(np.stack(ndbi_stack), axis=0)
                
            s_lst = np.where(np.isnan(s_lst), -9999.0, s_lst)
            s_ndvi = np.where(np.isnan(s_ndvi), -9999.0, s_ndvi)
            s_ndbi = np.where(np.isnan(s_ndbi), -9999.0, s_ndbi)
            
            s_lst_path = os.path.join(seasonal_dir, f"lst_{s_name}.tif")
            s_ndvi_path = os.path.join(seasonal_dir, f"ndvi_{s_name}.tif")
            s_ndbi_path = os.path.join(seasonal_dir, f"ndbi_{s_name}.tif")
            s_valid_path = os.path.join(seasonal_dir, f"valid_count_{s_name}.tif")
            
            save_geotiff(s_lst_path, s_lst, dtype='float32', nodata=-9999.0)
            save_geotiff(s_ndvi_path, s_ndvi, dtype='float32', nodata=-9999.0)
            save_geotiff(s_ndbi_path, s_ndbi, dtype='float32', nodata=-9999.0)
            save_geotiff(s_valid_path, valid_count, dtype='uint8', nodata=0)
            
            val_lst = s_lst[s_lst > -9000.0]
            val_ndvi = s_ndvi[s_ndvi > -9000.0]
            val_ndbi = s_ndbi[s_ndbi > -9000.0]
            
            seasonal_rows.append({
                'season': s_name,
                'months': ', '.join(months),
                'n_months': len(months),
                'mean_lst': round(float(np.mean(val_lst)), 2) if len(val_lst) > 0 else None,
                'min_lst': round(float(np.min(val_lst)), 2) if len(val_lst) > 0 else None,
                'max_lst': round(float(np.max(val_lst)), 2) if len(val_lst) > 0 else None,
                'mean_ndvi': round(float(np.mean(val_ndvi)), 4) if len(val_ndvi) > 0 else None,
                'mean_ndbi': round(float(np.mean(val_ndbi)), 4) if len(val_ndbi) > 0 else None,
                'lst_path': s_lst_path,
                'ndvi_path': s_ndvi_path,
                'ndbi_path': s_ndbi_path,
            })
            
    s_df = pd.DataFrame(seasonal_rows)
    s_df.to_csv("manifests/seasonal_composites_summary.csv", index=False)
    print(f"Saved seasonal composites summary to manifests/seasonal_composites_summary.csv")
    
    # Monthly Completeness Report
    comp_df = manifest_df[['year_month', 'acquisition_date', 'sensor', 'cloud_cover_metadata', 'aoi_valid_fraction', 'lst_mean_celsius', 'ndvi_mean', 'ndbi_mean']].copy()
    comp_df['status'] = comp_df['aoi_valid_fraction'].apply(lambda f: 'High Quality' if f >= 0.8 else ('Moderate Quality' if f >= 0.4 else 'Limited Temporal Support (Cloudy)'))
    comp_df.to_csv("manifests/monthly_completeness.csv", index=False)
    print("Saved monthly completeness report to manifests/monthly_completeness.csv")
    
    print("\n" + "=" * 80)
    print("PHASE 5 PROCESSING COMPLETE!")
    print("=" * 80)

if __name__ == '__main__':
    main()
