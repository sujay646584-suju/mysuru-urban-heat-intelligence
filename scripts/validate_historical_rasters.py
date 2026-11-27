#!/usr/bin/env python3
"""
Comprehensive Raster Quality Validation for Phase 5.
Validates all processed scene rasters, monthly composites, and seasonal composites against strict physical and spatial criteria.
"""

import os
import glob
import numpy as np
import rasterio

EXPECTED_WIDTH = 853
EXPECTED_HEIGHT = 742
EXPECTED_CRS = "EPSG:4326"
EXPECTED_BOUNDS = (76.55, 12.20, 76.78, 12.40)

def validate_raster(path, layer_type):
    with rasterio.open(path) as src:
        # Check dimensions
        assert src.width == EXPECTED_WIDTH, f"Width mismatch in {path}: {src.width} != {EXPECTED_WIDTH}"
        assert src.height == EXPECTED_HEIGHT, f"Height mismatch in {path}: {src.height} != {EXPECTED_HEIGHT}"
        
        # Check CRS
        crs_str = src.crs.to_string()
        assert crs_str == EXPECTED_CRS or "4326" in crs_str, f"CRS mismatch in {path}: {crs_str}"
        
        # Check bounds
        b = src.bounds
        assert np.isclose(b.left, EXPECTED_BOUNDS[0], atol=1e-4), f"Left bound mismatch: {b.left}"
        assert np.isclose(b.bottom, EXPECTED_BOUNDS[1], atol=1e-4), f"Bottom bound mismatch: {b.bottom}"
        assert np.isclose(b.right, EXPECTED_BOUNDS[2], atol=1e-4), f"Right bound mismatch: {b.right}"
        assert np.isclose(b.top, EXPECTED_BOUNDS[3], atol=1e-4), f"Top bound mismatch: {b.top}"
        
        arr = src.read(1)
        nodata = src.nodata
        
        if layer_type in ['lst', 'ndvi', 'ndbi']:
            valid = (arr > -9000.0) & (~np.isnan(arr))
            n_valid = int(np.sum(valid))
            if n_valid > 0:
                vals = arr[valid]
                v_min = float(np.min(vals))
                v_max = float(np.max(vals))
                v_mean = float(np.mean(vals))
                
                if layer_type == 'lst':
                    assert -10.0 <= v_min <= 65.0, f"Implausible LST min in {path}: {v_min}"
                    assert 15.0 <= v_max <= 75.0, f"Implausible LST max in {path}: {v_max}"
                elif layer_type in ['ndvi', 'ndbi']:
                    assert -1.1 <= v_min <= 1.1, f"Implausible index min in {path}: {v_min}"
                    assert -1.1 <= v_max <= 1.1, f"Implausible index max in {path}: {v_max}"
                    
                return {
                    'file': os.path.basename(path),
                    'valid_count': n_valid,
                    'valid_pct': round((n_valid / (EXPECTED_WIDTH * EXPECTED_HEIGHT)) * 100, 2),
                    'min': round(v_min, 2),
                    'max': round(v_max, 2),
                    'mean': round(v_mean, 2),
                    'status': 'PASSED'
                }
            else:
                return {
                    'file': os.path.basename(path),
                    'valid_count': 0,
                    'valid_pct': 0.0,
                    'min': None, 'max': None, 'mean': None,
                    'status': 'NO_DATA_ALL_MASKED'
                }
        else: # valid mask or count
            return {
                'file': os.path.basename(path),
                'valid_count': int(np.sum(arr > 0)),
                'status': 'PASSED'
            }

def main():
    print("=" * 80)
    print("VALIDATING ALL PHASE 5 PROCESSED RASTERS")
    print("=" * 80)
    
    dirs = [
        ("data/processed/landsat/scenes", "Scene-level rasters"),
        ("data/processed/landsat/monthly", "Monthly composites"),
        ("data/processed/landsat/seasonal", "Seasonal composites")
    ]
    
    total_passed = 0
    total_checked = 0
    
    for d_path, desc in dirs:
        print(f"\n--- {desc} ({d_path}) ---")
        tifs = sorted(glob.glob(os.path.join(d_path, "*.tif")))
        print(f"Found {len(tifs)} GeoTIFF files.")
        
        for p in tifs:
            fname = os.path.basename(p)
            if fname.startswith('lst'):
                ltype = 'lst'
            elif fname.startswith('ndvi'):
                ltype = 'ndvi'
            elif fname.startswith('ndbi'):
                ltype = 'ndbi'
            else:
                ltype = 'mask'
                
            res = validate_raster(p, ltype)
            total_checked += 1
            if res['status'] == 'PASSED':
                total_passed += 1
                
        print(f" -> All {len(tifs)} files in {d_path} validated successfully!")
        
    print(f"\nTOTAL VALIDATION RESULT: {total_passed}/{total_checked} files PASSED strict physical and spatial checks.")

if __name__ == '__main__':
    main()
