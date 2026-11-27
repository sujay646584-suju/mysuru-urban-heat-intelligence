import os
import glob
import json
import hashlib
from pathlib import Path
import numpy as np
import pandas as pd
import rasterio
import joblib
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, roc_auc_score, average_precision_score, brier_score_loss
)

def get_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(8192):
            h.update(chunk)
    return h.hexdigest().lower()

def run_rf_temporal_validation():
    print("="*80)
    print("PHASE 7: RANDOM FOREST TEMPORAL TRANSFERABILITY VALIDATION")
    print("="*80)

    base_dir = Path(".")
    model_path = base_dir / "models" / "random_forest_final_step10_8.joblib"
    expected_hash = "4cb736e53c66c78dbbcbc1cf7ca3ac965af01f1c7fae829502649b018e127280"
    actual_hash = get_sha256(model_path)
    assert actual_hash == expected_hash, f"Model checksum mismatch: {actual_hash} != {expected_hash}"
    print(f"Verified locked model SHA256: {actual_hash} (100% UNTOUCHED MATCH)")

    model = joblib.load(model_path)
    print(f"Loaded locked Random Forest model (estimators: {len(model.estimators_)}, max_depth: {model.max_depth})")

    # Load built mask (Step 9)
    built_mask_path = base_dir / "data" / "step9" / "built_mask_30m.tif"
    with rasterio.open(built_mask_path) as s_b:
        arr_built = s_b.read(1)
        is_built = (arr_built == 1)

    predictions_dir = base_dir / "data" / "processed" / "landsat" / "predictions"
    predictions_dir.mkdir(parents=True, exist_ok=True)

    scene_manifest_path = base_dir / "manifests" / "landsat_scene_manifest.csv"
    df_scenes = pd.read_csv(scene_manifest_path)

    first_lst_path = df_scenes.iloc[0]["output_lst_path"]
    with rasterio.open(first_lst_path) as src:
        meta_float = src.meta.copy()
        meta_float.update(dtype=rasterio.float32, nodata=-9999.0)
        meta_int = src.meta.copy()
        meta_int.update(dtype=rasterio.int16, nodata=-9999)
        height, width = src.shape

    date_metrics_list = []
    all_y_true = []
    all_y_prob = []
    all_y_pred = []
    sensor_groups = {"Landsat 8": {"y_true": [], "y_prob": [], "y_pred": []},
                     "Landsat 9": {"y_true": [], "y_prob": [], "y_pred": []}}
    seasonal_groups = {}

    # Define season mapper
    def get_season(ym):
        m = int(ym.split("-")[1])
        if m in (3, 4, 5): return "Pre-Monsoon (Summer)"
        elif m in (6, 7, 8, 9): return "Monsoon"
        elif m in (10, 11): return "Post-Monsoon"
        else: return "Winter"

    for idx, row in df_scenes.iterrows():
        date = row["acquisition_date"]
        sensor = row["sensor"]
        ym = row["year_month"]
        season = get_season(ym)

        lst_path = base_dir / row["output_lst_path"]
        ndvi_path = base_dir / row["output_ndvi_path"]
        ndbi_path = base_dir / row["output_ndbi_path"]
        valid_path = base_dir / row["output_valid_path"]

        with rasterio.open(lst_path) as s_l: arr_lst = s_l.read(1)
        with rasterio.open(ndvi_path) as s_v: arr_ndvi = s_v.read(1)
        with rasterio.open(ndbi_path) as s_b: arr_ndbi = s_b.read(1)
        with rasterio.open(valid_path) as s_val: arr_val = s_val.read(1)

        valid_mask = (arr_val == 1) & (arr_lst != -9999.0) & (~np.isnan(arr_lst)) & \
                     (arr_ndvi != -9999.0) & (~np.isnan(arr_ndvi)) & \
                     (arr_ndbi != -9999.0) & (~np.isnan(arr_ndbi))
        valid_built_mask = valid_mask & is_built
        n_valid_built = int(np.sum(valid_built_mask))

        if n_valid_built < 100:
            print(f"  {date}: Insufficient valid built pixels ({n_valid_built}). Skipping inference.")
            continue

        # Extract features in exact order: ["NDVI", "NDBI"]
        v_ndvi = arr_ndvi[valid_built_mask]
        v_ndbi = arr_ndbi[valid_built_mask]
        v_lst = arr_lst[valid_built_mask]

        X_test = pd.DataFrame({"NDVI": v_ndvi, "NDBI": v_ndbi})

        # Ground truth label: LST-derived top-quintile P80 threshold
        p80_thresh = float(np.percentile(v_lst, 80))
        y_true = (v_lst >= p80_thresh).astype(int)

        # Model Inference
        y_prob = model.predict_proba(X_test)[:, 1]
        y_pred = (y_prob >= 0.5).astype(int)

        # Save continuous probability & binary classification rasters
        rf_prob_map = np.full((height, width), -9999.0, dtype=np.float32)
        rf_class_map = np.full((height, width), -9999, dtype=np.int16)
        rf_prob_map[valid_built_mask] = y_prob
        rf_class_map[valid_built_mask] = y_pred

        prob_out_path = predictions_dir / f"rf_prob_{date}.tif"
        class_out_path = predictions_dir / f"rf_class_{date}.tif"
        with rasterio.open(prob_out_path, "w", **meta_float) as dst: dst.write(rf_prob_map, 1)
        with rasterio.open(class_out_path, "w", **meta_int) as dst: dst.write(rf_class_map, 1)

        # Metrics for single observation
        acc = accuracy_score(y_true, y_pred)
        prec = precision_score(y_true, y_pred, zero_division=0)
        rec = recall_score(y_true, y_pred, zero_division=0)
        f1 = f1_score(y_true, y_pred, zero_division=0)
        roc = roc_auc_score(y_true, y_prob)
        pr_auc = average_precision_score(y_true, y_prob)
        brier = brier_score_loss(y_true, y_prob)
        tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()

        date_metrics_list.append({
            "acquisition_date": date,
            "year_month": ym,
            "sensor": sensor,
            "season": season,
            "test_sample_count": n_valid_built,
            "class_1_prevalence": round(float(np.mean(y_true)), 4),
            "accuracy": round(acc, 4),
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1_score": round(f1, 4),
            "roc_auc": round(roc, 4),
            "pr_auc": round(pr_auc, 4),
            "brier_score": round(brier, 4),
            "true_negatives": int(tn),
            "false_positives": int(fp),
            "false_negatives": int(fn),
            "true_positives": int(tp),
        })

        all_y_true.extend(y_true)
        all_y_prob.extend(y_prob)
        all_y_pred.extend(y_pred)

        if sensor in sensor_groups:
            sensor_groups[sensor]["y_true"].extend(y_true)
            sensor_groups[sensor]["y_prob"].extend(y_prob)
            sensor_groups[sensor]["y_pred"].extend(y_pred)

        if season not in seasonal_groups:
            seasonal_groups[season] = {"y_true": [], "y_prob": [], "y_pred": []}
        seasonal_groups[season]["y_true"].extend(y_true)
        seasonal_groups[season]["y_prob"].extend(y_prob)
        seasonal_groups[season]["y_pred"].extend(y_pred)

    df_date_metrics = pd.DataFrame(date_metrics_list)
    df_date_metrics.to_csv("manifests/rf_temporal_validation_by_date.csv", index=False)
    print("Saved manifests/rf_temporal_validation_by_date.csv")

    # Aggregate Overall, Sensor, and Seasonal Metrics
    def calc_group_metrics(name, yt, yp, ypred):
        yt = np.array(yt)
        yp = np.array(yp)
        ypred = np.array(ypred)
        tn, fp, fn, tp = confusion_matrix(yt, ypred).ravel()
        return {
            "evaluation_scope": name,
            "sample_count": len(yt),
            "accuracy": round(accuracy_score(yt, ypred), 4),
            "precision": round(precision_score(yt, ypred, zero_division=0), 4),
            "recall": round(recall_score(yt, ypred, zero_division=0), 4),
            "f1_score": round(f1_score(yt, ypred, zero_division=0), 4),
            "roc_auc": round(roc_auc_score(yt, yp), 4),
            "pr_auc": round(average_precision_score(yt, yp), 4),
            "brier_score": round(brier_score_loss(yt, yp), 4),
            "true_negatives": int(tn),
            "false_positives": int(fp),
            "false_negatives": int(fn),
            "true_positives": int(tp),
        }

    summary_list = []
    summary_list.append(calc_group_metrics("Full 2024-2026 Historical Study Period", all_y_true, all_y_prob, all_y_pred))
    for sens, data in sensor_groups.items():
        if len(data["y_true"]) > 0:
            summary_list.append(calc_group_metrics(f"Sensor: {sens}", data["y_true"], data["y_prob"], data["y_pred"]))
    for seas, data in seasonal_groups.items():
        if len(data["y_true"]) > 0:
            summary_list.append(calc_group_metrics(f"Season: {seas}", data["y_true"], data["y_prob"], data["y_pred"]))

    pd.DataFrame(summary_list).to_csv("manifests/rf_temporal_validation_summary.csv", index=False)
    print("Saved manifests/rf_temporal_validation_summary.csv")

    # Distribution Shift Analysis (NDVI & NDBI mean and std over time)
    dist_shift_list = []
    for idx, row in df_scenes.iterrows():
        date = row["acquisition_date"]
        ym = row["year_month"]
        ndvi_path = base_dir / row["output_ndvi_path"]
        ndbi_path = base_dir / row["output_ndbi_path"]
        valid_path = base_dir / row["output_valid_path"]

        with rasterio.open(ndvi_path) as s_v: arr_ndvi = s_v.read(1)
        with rasterio.open(ndbi_path) as s_b: arr_ndbi = s_b.read(1)
        with rasterio.open(valid_path) as s_val: arr_val = s_val.read(1)

        v_mask = (arr_val == 1) & (arr_ndvi != -9999.0) & (arr_ndbi != -9999.0) & is_built
        if np.sum(v_mask) < 100: continue

        dist_shift_list.append({
            "acquisition_date": date,
            "year_month": ym,
            "sensor": row["sensor"],
            "built_ndvi_mean": round(float(np.mean(arr_ndvi[v_mask])), 4),
            "built_ndvi_std": round(float(np.std(arr_ndvi[v_mask])), 4),
            "built_ndbi_mean": round(float(np.mean(arr_ndbi[v_mask])), 4),
            "built_ndbi_std": round(float(np.std(arr_ndbi[v_mask])), 4),
        })

    pd.DataFrame(dist_shift_list).to_csv("manifests/rf_distribution_shift_analysis.csv", index=False)
    print("Saved manifests/rf_distribution_shift_analysis.csv")

    # Print summary highlights
    overall = summary_list[0]
    print("\n" + "="*80)
    print("RANDOM FOREST TEMPORAL VALIDATION RESULTS (2024–2026):")
    print("="*80)
    print(f"Total Valid Test Pixels Analyzed: {overall['sample_count']:,}")
    print(f"Overall Accuracy:  {overall['accuracy']*100:.2f}%")
    print(f"Overall Precision: {overall['precision']*100:.2f}%")
    print(f"Overall Recall:    {overall['recall']*100:.2f}%")
    print(f"Overall F1-Score:  {overall['f1_score']:.4f}")
    print(f"Overall ROC-AUC:   {overall['roc_auc']:.4f}")
    print(f"Overall PR-AUC:    {overall['pr_auc']:.4f}")
    print(f"Overall Brier:     {overall['brier_score']:.4f}")
    print("="*80)

    # Post-run checksum check
    post_hash = get_sha256(model_path)
    assert post_hash == expected_hash, "MODEL HAS BEEN MODIFIED POST-INFERENCE!"
    print(f"Post-inference model SHA256 verified untouched: {post_hash}")

if __name__ == "__main__":
    run_rf_temporal_validation()
