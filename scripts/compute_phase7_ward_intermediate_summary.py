import json
from pathlib import Path
import numpy as np
import pandas as pd
import rasterio
from rasterio import features

def compute_ward_intermediate_summary():
    print("="*80)
    print("PHASE 7: INTERMEDIATE WARD SUMMARY TABLE (PREPARATION FOR PHASE 8)")
    print("="*80)

    base_dir = Path(".")
    with open("data/boundaries/mcc_wards_65.geojson", "r", encoding="utf-8") as f:
        wards_data = json.load(f)

    # Reference raster metadata
    with rasterio.open("data/processed/landsat/persistence/historical_persistence_categorical_30m.tif") as s_p:
        arr_pers = s_p.read(1)
        meta = s_p.meta.copy()

    with rasterio.open("data/processed/landsat/clusters/historical_gi_star_clusters_30m.tif") as s_g:
        arr_gi = s_g.read(1)

    # Load LST statistics
    df_lst_stats = pd.read_csv("manifests/historical_spatial_statistics_lst.csv")
    df_ward_weather = pd.read_csv("manifests/weather_ward_spatial_support.csv")

    ward_summaries = []

    for feat in wards_data["features"]:
        props = feat["properties"]
        geom = feat["geometry"]
        ward_no = str(props.get("ward_no") or props.get("KGISWardNo") or "")
        ward_name = str(props.get("ward_name") or props.get("KGISWardName") or "")
        raw_area = float(props.get("SHAPE.STArea()", 0)) if "SHAPE.STArea()" in props else 0.0
        area_km2 = float(props.get("area_km2", round(raw_area / 1e6, 3) if raw_area > 0 else 0.0))

        # Rasterize ward
        ward_mask = features.rasterize(
            [(geom, 1)],
            out_shape=(meta['height'], meta['width']),
            transform=meta['transform'],
            fill=0,
            dtype=np.uint8
        )
        is_ward = (ward_mask == 1)
        total_ward_pixels = int(np.sum(is_ward))

        # Persistent hotspot pixels in ward
        pers_pixels = int(np.sum(is_ward & (arr_pers == 3)))
        mod_pixels = int(np.sum(is_ward & (arr_pers == 2)))
        gi_hot_pixels = int(np.sum(is_ward & (arr_gi == 3)))

        # Weather support
        w_support = df_ward_weather[df_ward_weather["ward_no"].astype(str) == str(ward_no)]
        dist_imd = float(w_support["distance_to_imd_station_km"].iloc[0]) if len(w_support) > 0 else None

        ward_summaries.append({
            "ward_no": ward_no,
            "ward_name": ward_name,
            "area_km2": area_km2,
            "total_pixels_30m": total_ward_pixels,
            "persistent_hotspot_pixels": pers_pixels,
            "persistent_hotspot_km2": round(pers_pixels * 0.0009, 3),
            "persistent_hotspot_pct_ward": round(pers_pixels / max(1, total_ward_pixels) * 100, 2),
            "moderate_hotspot_pixels": mod_pixels,
            "gi_star_99pct_hotspot_pixels": gi_hot_pixels,
            "distance_to_imd_station_km": dist_imd,
            "status": "Intermediate Phase 7 analysis output for Phase 8 preparation. Not a final intervention ranking."
        })

    df_ws = pd.DataFrame(ward_summaries)
    df_ws.to_csv("manifests/historical_ward_intermediate_summary.csv", index=False)
    print(f"Saved intermediate summary for {len(df_ws)} wards to manifests/historical_ward_intermediate_summary.csv")
    print(f"Top 5 Wards by Persistent Hotspot Area:")
    print(df_ws.sort_values(by="persistent_hotspot_km2", ascending=False)[['ward_no', 'ward_name', 'persistent_hotspot_km2', 'persistent_hotspot_pct_ward']].head(5))

if __name__ == "__main__":
    compute_ward_intermediate_summary()
