"""Phase 9 Reporting, Temporal Summary, and CSV/Excel Export Service.
Uses verified Phase 5-8 manifests and rasters only; never fabricates missing data.
"""
import csv
import io
import json
import zipfile
from xml.sax.saxutils import escape
from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd
import rasterio

from ..config import (
    MANIFESTS_DIR,
    OBSERVATION_DATES,
    DATA_REAL_DIR,
    WARD_CLIMATE_INTELLIGENCE_PATH,
    WARD_SUMMARY_TABLE_PATH,
    WARD_RANKINGS_PATH,
    WARD_PLANNING_RECOMMENDATIONS_PATH,
    HISTORICAL_MANIFEST_PATH,
    HISTORICAL_PERSISTENCE_SUMMARY_PATH,
    HISTORICAL_GI_STAR_SUMMARY_PATH,
    HISTORICAL_RF_VALIDATION_SUMMARY_PATH,
    SATELLITE_WEATHER_MATCHED_PATH,
)
from .metadata_service import MetadataService
from .ward_intelligence_service import WardIntelligenceService


def _classify_season(month: int) -> str:
    if month in (3, 4, 5):
        return "Pre-Monsoon"
    if month in (6, 7, 8, 9):
        return "Monsoon"
    if month in (10, 11):
        return "Post-Monsoon"
    return "Winter"


def _coverage_status(valid_pixels: int, total_pixels: int) -> str:
    if valid_pixels == 0 or total_pixels == 0:
        return "no_valid_data"
    pct = (valid_pixels / total_pixels) * 100.0
    if pct < 25.0:
        return "insufficient_coverage"
    if pct < 50.0:
        return "partial_coverage"
    return "adequate_coverage"


def _col_letter(idx: int) -> str:
    """1-indexed column number to Excel column letters (1 -> A, 27 -> AA)."""
    res = ""
    while idx > 0:
        idx, rem = divmod(idx - 1, 26)
        res = chr(65 + rem) + res
    return res


def build_xlsx_bytes(sheets: List[Dict[str, Any]]) -> bytes:
    """Builds a genuine multi-worksheet .xlsx OpenXML workbook using stdlib zipfile."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        # [Content_Types].xml
        ct_overrides = "".join(
            f'<Override PartName="/xl/worksheets/sheet{i+1}.xml" '
            f'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            for i in range(len(sheets))
        )
        content_types = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
            f"{ct_overrides}"
            "</Types>"
        )
        zf.writestr("[Content_Types].xml", content_types)

        # _rels/.rels
        zf.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            "</Relationships>",
        )

        # xl/styles.xml (style 0 = normal, style 1 = bold header)
        zf.writestr(
            "xl/styles.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<fonts count="2">'
            '<font><sz val="11"/><name val="Calibri"/></font>'
            '<font><b/><sz val="11"/><name val="Calibri"/></font>'
            "</fonts>"
            '<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>'
            '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
            '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
            '<cellXfs count="2">'
            '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
            '<xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/>'
            "</cellXfs>"
            "</styleSheet>",
        )

        # xl/workbook.xml & xl/_rels/workbook.xml.rels
        wb_sheets = "".join(
            f'<sheet name="{escape(s["name"][:31])}" sheetId="{i+1}" r:id="rId{i+1}"/>'
            for i, s in enumerate(sheets)
        )
        zf.writestr(
            "xl/workbook.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            f"<sheets>{wb_sheets}</sheets>"
            "</workbook>",
        )
        wb_rels = "".join(
            f'<Relationship Id="rId{i+1}" '
            f'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
            f'Target="worksheets/sheet{i+1}.xml"/>'
            for i in range(len(sheets))
        ) + '<Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        zf.writestr(
            "xl/_rels/workbook.xml.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f"{wb_rels}</Relationships>",
        )

        # Individual worksheets
        for i, sheet in enumerate(sheets):
            rows_xml = []
            all_rows = [sheet["headers"]] + sheet["rows"]
            for r_idx, row in enumerate(all_rows, start=1):
                cells_xml = []
                style_attr = ' s="1"' if r_idx == 1 else ""
                for c_idx, val in enumerate(row, start=1):
                    ref = f"{_col_letter(c_idx)}{r_idx}"
                    if val is None or val == "":
                        continue
                    if isinstance(val, (int, float)) and not isinstance(val, bool) and np.isfinite(val):
                        cells_xml.append(f'<c r="{ref}"{style_attr}><v>{val}</v></c>')
                    else:
                        txt = escape(str(val))
                        cells_xml.append(f'<c r="{ref}" t="inlineStr"{style_attr}><is><t>{txt}</t></is></c>')
                rows_xml.append(f'<row r="{r_idx}">{"".join(cells_xml)}</row>')
            ws_xml = (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                f'<sheetData>{"".join(rows_xml)}</sheetData>'
                "</worksheet>"
            )
            zf.writestr(f"xl/worksheets/sheet{i+1}.xml", ws_xml)

    return buf.getvalue()


class ReportingExportService:
    _cached_temporal_summary: Optional[Dict[str, Any]] = None

    @classmethod
    def get_temporal_summary(cls) -> Dict[str, Any]:
        """Returns verified temporal statistics for the 8 reference 2023 dates and
        25 historical 2024-2026 dates, plus seasonal aggregations over adequate-coverage dates.
        """
        if cls._cached_temporal_summary is not None:
            return cls._cached_temporal_summary

        # 1. Reference 2023 observations (from data/step10/real/*.tif)
        ref_meta = {
            d["date"]: d
            for d in MetadataService.get_observation_dates(include_historical=False)
        }
        reference_records: List[Dict[str, Any]] = []
        for date_str in OBSERVATION_DATES:
            lst_p = DATA_REAL_DIR / f"lst_{date_str}.tif"
            ndvi_p = DATA_REAL_DIR / f"ndvi_{date_str}.tif"
            ndbi_p = DATA_REAL_DIR / f"ndbi_{date_str}.tif"
            rec: Dict[str, Any] = {
                "date": date_str,
                "year_month": date_str[:7],
                "season": _classify_season(int(date_str.split("-")[1])),
                "sensor": ref_meta.get(date_str, {}).get("satellite", "Landsat"),
                "category": "reference_2023",
                "total_pixels": 632926,
                "valid_pixels": 0,
                "valid_coverage_pct": 0.0,
                "coverage_status": "no_valid_data",
                "lst_mean_celsius": None,
                "lst_median_celsius": None,
                "lst_min_celsius": None,
                "lst_max_celsius": None,
                "lst_p90_celsius": None,
                "ndvi_mean": None,
                "ndbi_mean": None,
                "cloud_edge_anomaly": False,
            }
            if lst_p.exists():
                with rasterio.open(lst_p) as src:
                    arr = src.read(1)
                    mask = ~np.isnan(arr) & ~np.isinf(arr) & (arr != -9999.0) & (arr > -9000.0)
                    if src.nodata is not None:
                        mask &= arr != src.nodata
                    v = arr[mask]
                    total_px = int(arr.size)
                    valid_px = int(v.size)
                    rec["total_pixels"] = total_px
                    rec["valid_pixels"] = valid_px
                    rec["valid_coverage_pct"] = round((valid_px / total_px) * 100.0, 2) if total_px else 0.0
                    rec["coverage_status"] = _coverage_status(valid_px, total_px)
                    if valid_px > 0:
                        lst_mean = round(float(np.mean(v)), 2)
                        lst_min = round(float(np.min(v)), 2)
                        rec["lst_mean_celsius"] = lst_mean
                        rec["lst_median_celsius"] = round(float(np.median(v)), 2)
                        rec["lst_min_celsius"] = lst_min
                        rec["lst_max_celsius"] = round(float(np.max(v)), 2)
                        rec["lst_p90_celsius"] = round(float(np.percentile(v, 90)), 2)
                        rec["cloud_edge_anomaly"] = bool(lst_min < 10.0 and lst_mean > 25.0)
            if ndvi_p.exists():
                with rasterio.open(ndvi_p) as src:
                    arr = src.read(1)
                    mask = ~np.isnan(arr) & ~np.isinf(arr) & (arr != -9999.0) & (arr > -9000.0)
                    if src.nodata is not None:
                        mask &= arr != src.nodata
                    if np.any(mask):
                        rec["ndvi_mean"] = round(float(np.mean(arr[mask])), 4)
            if ndbi_p.exists():
                with rasterio.open(ndbi_p) as src:
                    arr = src.read(1)
                    mask = ~np.isnan(arr) & ~np.isinf(arr) & (arr != -9999.0) & (arr > -9000.0)
                    if src.nodata is not None:
                        mask &= arr != src.nodata
                    if np.any(mask):
                        rec["ndbi_mean"] = round(float(np.mean(arr[mask])), 4)
            reference_records.append(rec)

        # 2. Historical 2024-2026 observations (all 25 from landsat_scene_manifest.csv + verified Phase 7 spatial CSVs)
        scene_df = pd.read_csv(HISTORICAL_MANIFEST_PATH)
        lst_df = pd.read_csv(MANIFESTS_DIR / "historical_spatial_statistics_lst.csv")
        ndvi_df = pd.read_csv(MANIFESTS_DIR / "historical_spatial_statistics_ndvi.csv")
        ndbi_df = pd.read_csv(MANIFESTS_DIR / "historical_spatial_statistics_ndbi.csv")
        weather_df = (
            pd.read_csv(SATELLITE_WEATHER_MATCHED_PATH)
            if SATELLITE_WEATHER_MATCHED_PATH.exists()
            else pd.DataFrame()
        )

        lst_map = {str(r["acquisition_date"]): r for _, r in lst_df.iterrows()}
        ndvi_map = {str(r["acquisition_date"]): r for _, r in ndvi_df.iterrows()}
        ndbi_map = {str(r["acquisition_date"]): r for _, r in ndbi_df.iterrows()}
        weather_map = (
            {str(r["acquisition_date"]): r for _, r in weather_df.iterrows()}
            if not weather_df.empty
            else {}
        )

        historical_records: List[Dict[str, Any]] = []
        for _, sc in scene_df.iterrows():
            d = str(sc["acquisition_date"])
            r = lst_map.get(d)
            total_px = int(r["total_pixels"]) if r is not None else 632926
            valid_px = int(r["valid_pixels"]) if r is not None else 0
            cov_pct = round((valid_px / total_px) * 100.0, 2) if total_px else 0.0
            status = _coverage_status(valid_px, total_px)

            def _opt_float(val, digits=2):
                if valid_px == 0 or val is None or pd.isna(val):
                    return None
                return round(float(val), digits)

            lst_mean = _opt_float(r["mean_celsius"], 2) if r is not None else None
            lst_min = _opt_float(r["min_celsius"], 2) if r is not None else None
            ndvi_row = ndvi_map.get(d)
            ndbi_row = ndbi_map.get(d)
            w_row = weather_map.get(d)

            historical_records.append({
                "date": d,
                "year_month": str(sc["year_month"]),
                "season": _classify_season(int(d.split("-")[1])),
                "sensor": str(sc["sensor"]),
                "category": "historical_scene",
                "total_pixels": total_px,
                "valid_pixels": valid_px,
                "valid_coverage_pct": cov_pct,
                "coverage_status": status,
                "lst_mean_celsius": lst_mean,
                "lst_median_celsius": _opt_float(r["median_celsius"], 2) if r is not None else None,
                "lst_min_celsius": lst_min,
                "lst_max_celsius": _opt_float(r["max_celsius"], 2) if r is not None else None,
                "lst_p90_celsius": _opt_float(r["p90_celsius"], 2) if r is not None else None,
                "ndvi_mean": _opt_float(ndvi_row["mean"], 4) if ndvi_row is not None else None,
                "ndbi_mean": _opt_float(ndbi_row["mean"], 4) if ndbi_row is not None else None,
                "air_tmax_celsius": round(float(w_row["air_tmax_celsius"]), 2) if w_row is not None and not pd.isna(w_row["air_tmax_celsius"]) else None,
                "cloud_edge_anomaly": bool(lst_min is not None and lst_mean is not None and lst_min < 10.0 and lst_mean > 25.0),
            })

        # 3. Seasonal summaries computed strictly from adequate_coverage historical dates (>=50%)
        seasonal_summary: List[Dict[str, Any]] = []
        for s_name in ["Pre-Monsoon", "Monsoon", "Post-Monsoon", "Winter"]:
            adequate = [
                r for r in historical_records
                if r["season"] == s_name and r["coverage_status"] == "adequate_coverage" and r["lst_mean_celsius"] is not None
            ]
            partial = [r for r in historical_records if r["season"] == s_name and r["coverage_status"] == "partial_coverage"]
            excluded = [r for r in historical_records if r["season"] == s_name and r["coverage_status"] in ("insufficient_coverage", "no_valid_data")]
            seasonal_summary.append({
                "season": s_name,
                "adequate_scene_count": len(adequate),
                "partial_scene_count": len(partial),
                "excluded_low_or_nodata_count": len(excluded),
                "mean_lst_celsius": round(float(np.mean([r["lst_mean_celsius"] for r in adequate])), 2) if adequate else None,
                "mean_p90_lst_celsius": round(float(np.mean([r["lst_p90_celsius"] for r in adequate])), 2) if adequate else None,
                "mean_ndvi": round(float(np.mean([r["ndvi_mean"] for r in adequate if r["ndvi_mean"] is not None])), 4) if adequate else None,
                "mean_ndbi": round(float(np.mean([r["ndbi_mean"] for r in adequate if r["ndbi_mean"] is not None])), 4) if adequate else None,
            })

        result = {
            "coverage_threshold_rule": {
                "adequate_coverage": ">= 50.0% valid pixels of 632,926 canonical grid",
                "partial_coverage": "25.0% to < 50.0% valid pixels (inspect with warning)",
                "insufficient_coverage": "> 0.0% to < 25.0% valid pixels (excluded from default aggregate)",
                "no_valid_data": "0.0% valid pixels (No Data)",
            },
            "reference_2023": reference_records,
            "historical_2024_2026": historical_records,
            "seasonal_summary_adequate_only": seasonal_summary,
        }
        cls._cached_temporal_summary = result
        return result

    @classmethod
    def get_citywide_report_summary(cls) -> Dict[str, Any]:
        """Aggregates verified citywide Phase 7 + Phase 8 executive metrics."""
        temporal = cls.get_temporal_summary()
        summaries = WardIntelligenceService.get_all_ward_summaries()
        rankings = WardIntelligenceService.get_ward_rankings()

        if HISTORICAL_PERSISTENCE_SUMMARY_PATH.exists():
            df_p = pd.read_csv(HISTORICAL_PERSISTENCE_SUMMARY_PATH)
            persistence_rows = df_p.astype(object).where(pd.notnull(df_p), None).to_dict(orient="records")
        else:
            persistence_rows = []
        if HISTORICAL_GI_STAR_SUMMARY_PATH.exists():
            df_g = pd.read_csv(HISTORICAL_GI_STAR_SUMMARY_PATH)
            gi_rows = df_g.astype(object).where(pd.notnull(df_g), None).to_dict(orient="records")
        else:
            gi_rows = []

        valid_hist_count = sum(1 for r in temporal["historical_2024_2026"] if r["valid_pixels"] > 0)
        adequate_hist_rows = [
            r for r in temporal["historical_2024_2026"]
            if r["coverage_status"] == "adequate_coverage" and r["lst_mean_celsius"] is not None
        ]
        adequate_hist_count = len(adequate_hist_rows)
        hist_adequate_mean_lst = (
            round(float(np.mean([r["lst_mean_celsius"] for r in adequate_hist_rows])), 2)
            if adequate_hist_rows
            else None
        )

        # Valid built-up persistence domain (excludes Insufficient Support <5 obs)
        valid_built_km2 = round(
            sum(
                float(r["area_km2"])
                for r in persistence_rows
                if r.get("area_km2") is not None and "Insufficient" not in str(r.get("category", ""))
            ),
            2,
        )

        # Historical RF temporal transferability summary
        rf_hist_f1 = rf_hist_prec = rf_hist_rec = None
        if HISTORICAL_RF_VALIDATION_SUMMARY_PATH.exists():
            df_rf = pd.read_csv(HISTORICAL_RF_VALIDATION_SUMMARY_PATH)
            full_row = df_rf[df_rf["evaluation_scope"].astype(str).str.contains("Full 2024-2026", na=False)]
            if not full_row.empty:
                rf_hist_f1 = round(float(full_row.iloc[0]["f1_score"]) * 100.0, 2)
                rf_hist_prec = round(float(full_row.iloc[0]["precision"]) * 100.0, 2)
                rf_hist_rec = round(float(full_row.iloc[0]["recall"]) * 100.0, 2)

        top_persistence_ward = max(summaries, key=lambda w: float(w.get("persistent_hotspot_pct", 0.0))) if summaries else None
        top_lst_ward = max(summaries, key=lambda w: float(w.get("mean_lst_celsius", 0.0))) if summaries else None
        coolest_ward = min(summaries, key=lambda w: float(w.get("mean_lst_celsius", 999.0))) if summaries else None

        return {
            "project_title": "Machine Learning-Based Urban Heat Hotspot Detection Using LST, NDVI and NDBI from Landsat Imagery",
            "application_name": "Mysuru Urban Heat Intelligence and Climate Action Platform",
            "study_period_historical": "2024-09-01 to 2026-09-30",
            "reference_period": "April–May 2023 (8 observations)",
            "wards_analysed": len(summaries),
            "historical_observations_total": len(temporal["historical_2024_2026"]),
            "historical_observations_with_valid_pixels": valid_hist_count,
            "historical_observations_adequate_coverage": adequate_hist_count,
            "historical_adequate_mean_lst_celsius": hist_adequate_mean_lst,
            "valid_built_domain_km2": valid_built_km2,
            "rf_historical_transfer_f1_pct": rf_hist_f1,
            "rf_historical_precision_pct": rf_hist_prec,
            "rf_historical_recall_pct": rf_hist_rec,
            "reference_2023_observations": len(temporal["reference_2023"]),
            "persistence_summary": persistence_rows,
            "gi_star_summary": gi_rows,
            "top_persistent_ward": top_persistence_ward,
            "hottest_mean_lst_ward": top_lst_ward,
            "coolest_mean_lst_ward": coolest_ward,
            "top_10_ranked_wards": rankings[:10],
            "seasonal_summary": temporal["seasonal_summary_adequate_only"],
            "coverage_threshold_rule": temporal["coverage_threshold_rule"],
        }

    @classmethod
    def export_csv(cls, dataset: str) -> str:
        """Returns UTF-8 CSV string for the requested verified dataset."""
        buf = io.StringIO()
        writer = csv.writer(buf)

        if dataset == "ward_intelligence":
            with open(WARD_CLIMATE_INTELLIGENCE_PATH, "r", encoding="utf-8") as f:
                profiles = json.load(f)
            headers = [
                "ward_no", "ward_name", "kgis_ward_id", "vector_area_km2", "raster_area_km2",
                "total_pixels_30m", "built_pixels_30m", "built_area_km2", "built_area_pct",
                "lst_pooled_mean_c", "lst_pooled_median_c", "lst_pooled_p90_c",
                "lst_spatial_px_mean_c", "lst_spatial_px_median_c", "lst_spatial_px_p90_c",
                "obs_min_per_pixel", "obs_max_per_pixel", "obs_mean_per_pixel",
                "ndvi_mean", "low_veg_pct", "ndbi_mean", "high_built_indicator_pct",
                "rf_predicted_hotspot_pct_built", "persistent_hotspot_km2", "persistent_hotspot_pct",
                "gi_star_hot99_pct", "rank_mean_lst", "rank_persistent_hotspot_pct",
                "rank_lowest_ndvi", "rank_highest_ndbi",
            ]
            writer.writerow(headers)
            for p in sorted(profiles, key=lambda x: x["identity"]["ward_no"]):
                ident = p["identity"]
                lst = p["lst"]
                sp_lst = lst.get("spatial_per_pixel_mean", {})
                obs = lst.get("observation_counts", {})
                rk = p["rankings"]
                writer.writerow([
                    ident["ward_no"], ident["ward_name"], ident["kgis_ward_id"],
                    ident["vector_area_km2"], ident["raster_area_km2"],
                    ident["total_pixels_30m"], ident["built_pixels_30m"], ident["built_area_km2"], ident["built_area_pct"],
                    lst["mean_celsius"], lst["median_celsius"], lst["p90_celsius"],
                    sp_lst.get("mean_celsius"), sp_lst.get("median_celsius"), sp_lst.get("p90_celsius"),
                    obs.get("min_per_pixel"), obs.get("max_per_pixel"), obs.get("mean_per_pixel"),
                    p["ndvi"]["mean"], p["ndvi"]["low_vegetation_pct"],
                    p["ndbi"]["mean"], p["ndbi"]["high_built_indicator_pct"],
                    p["random_forest_hotspots"]["predicted_hotspot_pct_built"],
                    p["persistence"]["persistent_area_km2"], p["persistence"]["persistent_pct_ward"],
                    p["gi_star_clusters"]["hotspot_99_pct_ward"],
                    rk["rank_mean_lst"], rk["rank_persistent_hotspot_pct"],
                    rk["rank_lowest_ndvi"], rk["rank_highest_ndbi"],
                ])
            return buf.getvalue()

        if dataset == "ward_rankings":
            return WARD_RANKINGS_PATH.read_text(encoding="utf-8")

        if dataset in ("historical_observations", "temporal_indicators", "observation_coverage"):
            temporal = cls.get_temporal_summary()
            all_rows = temporal["reference_2023"] + temporal["historical_2024_2026"]
            if dataset == "observation_coverage":
                headers = [
                    "date", "category", "sensor", "season", "total_pixels",
                    "valid_pixels", "valid_coverage_pct", "coverage_status", "cloud_edge_anomaly",
                ]
                writer.writerow(headers)
                for r in all_rows:
                    writer.writerow([r.get(h) for h in headers])
            else:
                headers = [
                    "date", "year_month", "season", "sensor", "category",
                    "valid_pixels", "total_pixels", "valid_coverage_pct", "coverage_status",
                    "lst_mean_celsius", "lst_median_celsius", "lst_min_celsius", "lst_max_celsius", "lst_p90_celsius",
                    "ndvi_mean", "ndbi_mean", "air_tmax_celsius", "cloud_edge_anomaly",
                ]
                writer.writerow(headers)
                for r in all_rows:
                    writer.writerow([r.get(h) for h in headers])
            return buf.getvalue()

        if dataset == "planning_assessments":
            with open(WARD_PLANNING_RECOMMENDATIONS_PATH, "r", encoding="utf-8") as f:
                plans = json.load(f)
            headers = [
                "ward_no", "ward_name", "action_type", "confidence_level",
                "evidence_basis", "target_priority_location", "required_field_assessment",
            ]
            writer.writerow(headers)
            for wp in sorted(plans, key=lambda x: x["ward_no"]):
                for opp in wp.get("opportunities", []):
                    writer.writerow([
                        wp["ward_no"], wp["ward_name"], opp.get("action_type"),
                        opp.get("confidence_level"), opp.get("evidence_basis"),
                        opp.get("target_priority_location"), opp.get("required_field_assessment"),
                    ])
            return buf.getvalue()

        raise ValueError(f"Unsupported CSV export dataset: {dataset}")

    @classmethod
    def export_excel_workbook(cls) -> bytes:
        """Builds a 6-worksheet Excel (.xlsx) workbook with verified Phase 7/8 outputs."""
        city = cls.get_citywide_report_summary()
        temporal = cls.get_temporal_summary()
        all_obs = temporal["reference_2023"] + temporal["historical_2024_2026"]

        with open(WARD_CLIMATE_INTELLIGENCE_PATH, "r", encoding="utf-8") as f:
            profiles = sorted(json.load(f), key=lambda x: x["identity"]["ward_no"])

        df_rank = pd.read_csv(WARD_RANKINGS_PATH)

        # Sheet 1: Executive Summary
        exec_rows = [
            ["Academic Project Title", city["project_title"]],
            ["Application Name", city["application_name"]],
            ["Primary Geography", "Mysuru City Corporation (65 KGIS Wards)"],
            ["Secondary Geography", "554.5 km2 Mysuru Research AOI"],
            ["Historical Study Period", city["study_period_historical"]],
            ["Reference Period", city["reference_period"]],
            ["MCC Wards Analysed", city["wards_analysed"]],
            ["Historical Observations (Total)", city["historical_observations_total"]],
            ["Historical Observations (Valid Pixels > 0)", city["historical_observations_with_valid_pixels"]],
            ["Historical Observations (Adequate >= 50%)", city["historical_observations_adequate_coverage"]],
            ["2023 Reference Observations", city["reference_2023_observations"]],
            ["Top Persistent Hotspot Ward", f"Ward {city['top_persistent_ward']['ward_no']} ({city['top_persistent_ward']['ward_name']}): {city['top_persistent_ward']['persistent_hotspot_pct']}%"],
            ["Hottest Mean LST Ward", f"Ward {city['hottest_mean_lst_ward']['ward_no']} ({city['hottest_mean_lst_ward']['ward_name']}): {city['hottest_mean_lst_ward']['mean_lst_celsius']} C"],
            ["Coolest Mean LST Ward", f"Ward {city['coolest_mean_lst_ward']['ward_no']} ({city['coolest_mean_lst_ward']['ward_name']}): {city['coolest_mean_lst_ward']['mean_lst_celsius']} C"],
        ]

        # Sheet 2: All 65 Wards
        wards_headers = [
            "ward_no", "ward_name", "kgis_ward_id", "vector_area_km2", "raster_area_km2",
            "built_area_km2", "built_area_pct", "lst_pooled_mean_c", "lst_spatial_px_mean_c",
            "lst_p90_c", "obs_min_px", "obs_max_px", "ndvi_mean", "ndbi_mean",
            "rf_hotspot_pct_built", "persistent_hotspot_km2", "persistent_hotspot_pct", "gi_star_hot99_pct",
        ]
        wards_rows = [
            [
                p["identity"]["ward_no"], p["identity"]["ward_name"], p["identity"]["kgis_ward_id"],
                p["identity"]["vector_area_km2"], p["identity"]["raster_area_km2"],
                p["identity"]["built_area_km2"], p["identity"]["built_area_pct"],
                p["lst"]["mean_celsius"],
                p["lst"].get("spatial_per_pixel_mean", {}).get("mean_celsius"),
                p["lst"]["p90_celsius"],
                p["lst"].get("observation_counts", {}).get("min_per_pixel"),
                p["lst"].get("observation_counts", {}).get("max_per_pixel"),
                p["ndvi"]["mean"], p["ndbi"]["mean"],
                p["random_forest_hotspots"]["predicted_hotspot_pct_built"],
                p["persistence"]["persistent_area_km2"], p["persistence"]["persistent_pct_ward"],
                p["gi_star_clusters"]["hotspot_99_pct_ward"],
            ]
            for p in profiles
        ]

        # Sheet 3: Rankings
        rank_headers = list(df_rank.columns)
        rank_rows = df_rank.where(pd.notnull(df_rank), None).values.tolist()

        # Sheet 4: Historical Observations
        hist_headers = [
            "date", "category", "sensor", "season", "lst_mean_celsius", "lst_median_celsius",
            "lst_min_celsius", "lst_max_celsius", "lst_p90_celsius", "ndvi_mean", "ndbi_mean", "air_tmax_celsius",
        ]
        hist_rows = [[r.get(h) for h in hist_headers] for r in all_obs]

        # Sheet 5: Data Quality & Coverage
        cov_headers = [
            "date", "category", "sensor", "total_pixels", "valid_pixels",
            "valid_coverage_pct", "coverage_status", "cloud_edge_anomaly",
        ]
        cov_rows = [[r.get(h) for h in cov_headers] for r in all_obs]

        # Sheet 6: Methodology Notes
        notes_rows = [
            ["LST Definition", "Landsat 8/9 ST_B10 radiometric surface skin temperature (~10:45 AM IST overpass), NOT 2 m ambient air temperature."],
            ["Thermal Resolution", "Native Landsat TIRS thermal band (~100 m) resampled to the 30 m analytical grid; resampling does not create extra thermal detail."],
            ["NDVI/NDBI", "Spectral indices alone indicate vegetation/built-up characteristics and do not independently prove formal land-cover conversion."],
            ["Weather Context", "ERA5-Land grid cell shared across all 65 MCC wards; IMD station data is metadata reference only, not continuous daily observations."],
            ["Random Forest Model", "Locked model (SHA-256 4cb736e5...7280) evaluated against LST P80 proxy labels, not independent ground truth."],
            ["Getis-Ord Gi*", "Exploratory spatial autocorrelation without spatial FDR correction."],
            ["Coverage Thresholds", "Adequate >=50%, Partial 25-50%, Insufficient <25%, No Valid Data = 0% of 632,926 canonical grid pixels."],
            ["Temporal Scope", "Two-year historical period (Sep 2024-Sep 2026) + 8 Apr-May 2023 reference scenes; does not establish a long-term climate trend."],
        ]

        sheets = [
            {"name": "Executive Summary", "headers": ["Metric", "Value"], "rows": exec_rows},
            {"name": "All 65 Wards", "headers": wards_headers, "rows": wards_rows},
            {"name": "Rankings", "headers": rank_headers, "rows": rank_rows},
            {"name": "Historical Observations", "headers": hist_headers, "rows": hist_rows},
            {"name": "Data Quality & Coverage", "headers": cov_headers, "rows": cov_rows},
            {"name": "Methodology Notes", "headers": ["Topic", "Scientific Disclosure"], "rows": notes_rows},
        ]
        return build_xlsx_bytes(sheets)
