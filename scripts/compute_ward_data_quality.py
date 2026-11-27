#!/usr/bin/env python3
"""
Compute per-ward data quality metrics across all 65 MCC wards for the processed historical Landsat scenes.
Computes valid observation coverage fractions per ward without altering science/modelling.
"""

import os
import json
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import rasterize
from rasterio.transform import from_bounds
from rasterio.crs import CRS

GRID_WEST = 76.55
GRID_SOUTH = 12.20
GRID_EAST = 76.78
GRID_NORTH = 12.40
GRID_WIDTH = 853
GRID_HEIGHT = 742
GRID_TRANSFORM = from_bounds(GRID_WEST, GRID_SOUTH, GRID_EAST, GRID_NORTH, GRID_WIDTH, GRID_HEIGHT)

def main():
    print("Computing per-ward data quality metrics across 65 MCC wards...")
    
    wards_geojson_path = os.path.join("data", "boundaries", "mcc_wards_65.geojson")
    with open(wards_geojson_path, "r", encoding="utf-8") as f:
        wards_data = json.load(f)
        
    features = wards_data['features']
    print(f"Loaded {len(features)} ward features.")
    
    # Rasterize each ward to find its pixel mask on the canonical grid
    ward_masks = {}
    for feat in features:
        props = feat['properties']
        w_no = int(props.get('KGISWardNo', 0))
        w_name = str(props.get('KGISWardName', f'Ward {w_no}'))
        geom = feat['geometry']
        
        mask = rasterize(
            [(geom, 1)],
            out_shape=(GRID_HEIGHT, GRID_WIDTH),
            transform=GRID_TRANSFORM,
            fill=0,
            dtype=np.uint8
        ) == 1
        
        pixel_count = int(np.sum(mask))
        ward_masks[w_no] = {
            'ward_no': w_no,
            'ward_name': w_name,
            'mask': mask,
            'total_pixels': pixel_count,
            'area_km2': props.get('area_sqkm', round(pixel_count * 0.03 * 0.03, 4))
        }
    
    print(f"Rasterized {len(ward_masks)} ward masks.")
    
    # Load scene manifest
    manifest_df = pd.read_csv("manifests/landsat_scene_manifest.csv")
    
    ward_metrics_rows = []
    
    for _, s_row in manifest_df.iterrows():
        date_str = s_row['acquisition_date']
        ym = s_row['year_month']
        sensor = s_row['sensor']
        valid_path = s_row['output_valid_path']
        lst_path = s_row['output_lst_path']
        
        with rasterio.open(valid_path) as src:
            valid_arr = src.read(1) == 1
            
        with rasterio.open(lst_path) as src:
            lst_arr = src.read(1)
            
        for w_no, w_info in ward_masks.items():
            w_mask = w_info['mask']
            tot_w_pix = w_info['total_pixels']
            if tot_w_pix == 0:
                continue
                
            w_valid_mask = w_mask & valid_arr
            valid_count = int(np.sum(w_valid_mask))
            valid_pct = round((valid_count / tot_w_pix) * 100, 2)
            
            ward_metrics_rows.append({
                'acquisition_date': date_str,
                'year_month': ym,
                'sensor': sensor,
                'ward_no': w_no,
                'ward_name': w_info['ward_name'],
                'ward_total_pixels': tot_w_pix,
                'valid_pixels': valid_count,
                'valid_coverage_pct': valid_pct,
                'data_quality_grade': 'Full (>90%)' if valid_pct >= 90 else ('Partial (50-90%)' if valid_pct >= 50 else 'Sparse (<50%)')
            })
            
    df_metrics = pd.DataFrame(ward_metrics_rows)
    out_metrics = os.path.join("manifests", "ward_data_quality_metrics.csv")
    df_metrics.to_csv(out_metrics, index=False)
    print(f"Saved all ward-date quality metrics to {out_metrics} ({len(df_metrics):,} rows)")
    
    # Summary per ward across all 25 dates
    ward_summary = df_metrics.groupby(['ward_no', 'ward_name']).agg(
        total_observations=('acquisition_date', 'count'),
        mean_valid_coverage_pct=('valid_coverage_pct', lambda c: round(c.mean(), 2)),
        full_coverage_dates_count=('valid_coverage_pct', lambda c: int((c >= 90).sum())),
        partial_coverage_dates_count=('valid_coverage_pct', lambda c: int(((c >= 50) & (c < 90)).sum())),
        sparse_coverage_dates_count=('valid_coverage_pct', lambda c: int((c < 50).sum()))
    ).reset_index()
    
    out_summary = os.path.join("manifests", "ward_data_quality_summary.csv")
    ward_summary.to_csv(out_summary, index=False)
    print(f"Saved ward data quality summary to {out_summary}")
    print("\nSample ward quality summary (first 5 wards):")
    print(ward_summary.head(5).to_string())

if __name__ == '__main__':
    main()
