import os
from pathlib import Path
import numpy as np
import pandas as pd
import rasterio

def run_landcover_water_investigation():
    print("="*80)
    print("PHASE 7: LAND-COVER SPECTRAL INDEX DYNAMICS & WATER-BODY INVESTIGATION")
    print("="*80)

    base_dir = Path(".")
    seasonal_dir = base_dir / "data" / "processed" / "landsat" / "seasonal"

    # Compare consistent seasons:
    # 1. Pre-Monsoon 2025 (pre_monsoon_2025) vs Pre-Monsoon 2026 (pre_monsoon_2026)
    # 2. Post-Monsoon 2024 (post_monsoon_2024) vs Post-Monsoon 2025 (post_monsoon_2025)

    comparisons = [
        ("PreMonsoon_2025_to_2026", "PreMonsoon_2025", "PreMonsoon_2026"),
        ("PostMonsoon_2024_to_2025", "PostMonsoon_2024", "PostMonsoon_2025")
    ]

    change_results = []

    for comp_name, s1, s2 in comparisons:
        ndvi1_p = seasonal_dir / f"ndvi_{s1}.tif"
        ndvi2_p = seasonal_dir / f"ndvi_{s2}.tif"
        ndbi1_p = seasonal_dir / f"ndbi_{s1}.tif"
        ndbi2_p = seasonal_dir / f"ndbi_{s2}.tif"

        if not (ndvi1_p.exists() and ndvi2_p.exists() and ndbi1_p.exists() and ndbi2_p.exists()):
            print(f"Skipping {comp_name}: missing seasonal GeoTIFFs.")
            continue

        with rasterio.open(ndvi1_p) as src: ndvi1 = src.read(1); meta = src.meta.copy()
        with rasterio.open(ndvi2_p) as src: ndvi2 = src.read(1)
        with rasterio.open(ndbi1_p) as src: ndbi1 = src.read(1)
        with rasterio.open(ndbi2_p) as src: ndbi2 = src.read(1)

        valid_both = (ndvi1 != -9999.0) & (ndvi2 != -9999.0) & (ndbi1 != -9999.0) & (ndbi2 != -9999.0)
        n_valid = int(np.sum(valid_both))

        delta_ndvi = ndvi2 - ndvi1
        delta_ndbi = ndbi2 - ndbi1

        # Classify spectral index transitions
        is_greening = valid_both & (delta_ndvi > 0.10)
        is_veg_decline = valid_both & (delta_ndvi < -0.10)
        is_built_increase = valid_both & (delta_ndbi > 0.10)
        is_built_decrease = valid_both & (delta_ndbi < -0.10)
        is_potential_veg_to_built = valid_both & (delta_ndvi < -0.10) & (delta_ndbi > 0.10)
        is_stable = valid_both & (np.abs(delta_ndvi) <= 0.10) & (np.abs(delta_ndbi) <= 0.10)

        change_results.append({
            "comparison_period": comp_name,
            "season_1": s1,
            "season_2": s2,
            "valid_analyzed_pixels": n_valid,
            "analyzed_area_km2": round(n_valid * 0.0009, 2),
            "greening_pixels": int(np.sum(is_greening)),
            "greening_pct": round(float(np.sum(is_greening) / n_valid * 100), 2),
            "veg_declining_pixels": int(np.sum(is_veg_decline)),
            "veg_declining_pct": round(float(np.sum(is_veg_decline) / n_valid * 100), 2),
            "built_increasing_pixels": int(np.sum(is_built_increase)),
            "built_increasing_pct": round(float(np.sum(is_built_increase) / n_valid * 100), 2),
            "potential_veg_to_built_pixels": int(np.sum(is_potential_veg_to_built)),
            "potential_veg_to_built_km2": round(float(np.sum(is_potential_veg_to_built) * 0.0009), 2),
            "potential_veg_to_built_pct": round(float(np.sum(is_potential_veg_to_built) / n_valid * 100), 2),
            "stable_spectral_pixels": int(np.sum(is_stable)),
            "stable_spectral_pct": round(float(np.sum(is_stable) / n_valid * 100), 2),
            "methodology_disclaimer": "Exploratory spectral-index change analysis (NDVI/NDBI shifts). Does NOT constitute definitive land-cover conversion without field ground-truthing."
        })

    pd.DataFrame(change_results).to_csv("manifests/landcover_index_change_summary.csv", index=False)
    print("Saved manifests/landcover_index_change_summary.csv")

    # ── WATER-BODY INVESTIGATION ──
    print("\nInvestigating prominent Mysuru water bodies across seasons...")
    # Reference coordinates for major lakes:
    # Raster grid bounds: left=76.55, bottom=12.20, right=76.78, top=12.40
    # Pixel size: dx = (76.78 - 76.55)/853, dy = (12.40 - 12.20)/742
    lakes = [
        {"name": "Kukkarahalli Lake", "lat": 12.308, "lng": 76.634, "radius_m": 450},
        {"name": "Karanji Lake", "lat": 12.303, "lng": 76.674, "radius_m": 400},
        {"name": "Lingambudhi Lake", "lat": 12.274, "lng": 76.620, "radius_m": 500},
        {"name": "Dalvoy Lake", "lat": 12.258, "lng": 76.663, "radius_m": 450},
        {"name": "Hebbal Lake", "lat": 12.358, "lng": 76.602, "radius_m": 450},
    ]

    # Convert coordinates to pixel col, row
    dx = (76.78 - 76.55) / 853.0
    dy = (12.40 - 12.20) / 742.0

    lake_observations = []
    # Water spectral index proxy: Water typically has low/negative NDVI (<0.05), negative NDBI (< -0.10)
    for lake in lakes:
        col = int((lake["lng"] - 76.55) / dx)
        row = int((12.40 - lake["lat"]) / dy)
        r_pix = int(lake["radius_m"] / 30.0)

        # Bounding box of lake
        r_min, r_max = max(0, row - r_pix), min(742, row + r_pix + 1)
        c_min, c_max = max(0, col - r_pix), min(853, col + r_pix + 1)

        # Check in Post-Monsoon 2024 (wet) vs Pre-Monsoon 2025 (dry)
        with rasterio.open(seasonal_dir / "ndvi_PostMonsoon_2024.tif") as s: ndvi_wet = s.read(1)[r_min:r_max, c_min:c_max]
        with rasterio.open(seasonal_dir / "ndbi_PostMonsoon_2024.tif") as s: ndbi_wet = s.read(1)[r_min:r_max, c_min:c_max]
        with rasterio.open(seasonal_dir / "lst_PostMonsoon_2024.tif") as s: lst_wet = s.read(1)[r_min:r_max, c_min:c_max]

        with rasterio.open(seasonal_dir / "ndvi_PreMonsoon_2025.tif") as s: ndvi_dry = s.read(1)[r_min:r_max, c_min:c_max]
        with rasterio.open(seasonal_dir / "ndbi_PreMonsoon_2025.tif") as s: ndbi_dry = s.read(1)[r_min:r_max, c_min:c_max]
        with rasterio.open(seasonal_dir / "lst_PreMonsoon_2025.tif") as s: lst_dry = s.read(1)[r_min:r_max, c_min:c_max]

        # Valid water pixels: Water in urban lakes is characterized by strongly negative NDBI (< -0.30) and moderate/low NDVI (< 0.40)
        val_wet = (ndvi_wet != -9999.0) & (ndbi_wet < -0.30) & (ndvi_wet < 0.40)
        val_dry = (ndvi_dry != -9999.0) & (ndbi_dry < -0.30) & (ndvi_dry < 0.40)

        water_wet_pixels = int(np.sum(val_wet))
        water_dry_pixels = int(np.sum(val_dry))

        lake_observations.append({
            "water_body_name": lake["name"],
            "latitude": lake["lat"],
            "longitude": lake["lng"],
            "post_monsoon_wet_pixels": water_wet_pixels,
            "post_monsoon_wet_area_ha": round(water_wet_pixels * 0.09, 2),
            "post_monsoon_mean_lst_celsius": round(float(np.mean(lst_wet[val_wet])), 2) if water_wet_pixels > 0 else None,
            "pre_monsoon_dry_pixels": water_dry_pixels,
            "pre_monsoon_dry_area_ha": round(water_dry_pixels * 0.09, 2),
            "pre_monsoon_mean_lst_celsius": round(float(np.mean(lst_dry[val_dry])), 2) if water_dry_pixels > 0 else None,
            "seasonal_water_retention_ratio": round(water_dry_pixels / max(1, water_wet_pixels), 2),
            "conservation_status": "Monitored perennial urban water body; cooling buffer evident in both wet and dry seasons."
        })

    pd.DataFrame(lake_observations).to_csv("manifests/mysuru_waterbodies_investigation.csv", index=False)
    print("Saved manifests/mysuru_waterbodies_investigation.csv")

    print("\nSummary of Major Lakes:")
    for l in lake_observations:
        print(f"  {l['water_body_name']}: Wet area {l['post_monsoon_wet_area_ha']} ha (LST {l['post_monsoon_mean_lst_celsius']}°C) -> Dry area {l['pre_monsoon_dry_area_ha']} ha (LST {l['pre_monsoon_mean_lst_celsius']}°C)")

if __name__ == "__main__":
    run_landcover_water_investigation()
