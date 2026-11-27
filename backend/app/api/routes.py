from typing import Optional
from fastapi import APIRouter, HTTPException, Query, Response
from fastapi.responses import Response, StreamingResponse
import io

from ..schemas.responses import (
    MetadataResponse, DatesResponse, LayersResponse, LayerMetadataItem,
    ModelInfoResponse, ZonalStatisticsResponse, HotspotStatisticsResponse,
    PersistenceStatisticsResponse, GiStarStatisticsResponse,
    PointQueryResponse, PointLayerSample,
    WardsGeoJSONResponse, WardGeoJSONFeature, WardFeatureProperties,
    MCCBoundaryResponse, WardAtPointResponse,
    WeatherSourcesResponse, DailyWeatherResponse,
    SatelliteMatchedWeatherResponse, WardWeatherSupportResponse,
    WeatherAggregationsResponse,
    HistoricalPersistenceResponse, HistoricalGiStarResponse,
    HistoricalModelValidationResponse, HistoricalLandcoverChangeResponse,
    HistoricalWaterbodiesResponse, HistoricalUrbanPeriurbanResponse,
    HistoricalWardIntermediateResponse,
    WardIntelligenceProfileResponse, WardSummaryListResponse,
    WardRankingsResponse, WardTimeseriesResponse, WardInterventionsResponse
)
from ..services.metadata_service import MetadataService
from ..services.statistics_service import StatisticsService
from ..services.raster_service import RasterService
from ..services.boundary_service import BoundaryService
from ..services.weather_service import WeatherService
from ..services.historical_analysis_service import HistoricalAnalysisService
from ..services.ward_intelligence_service import WardIntelligenceService
from ..services.reporting_export_service import ReportingExportService
from ..config import OBSERVATION_DATES

router = APIRouter(prefix="/api/v1", tags=["v1"])

@router.get("/health")
def get_health():
    """Health check endpoint for API consumers."""
    return {"status": "ok", "service": "urban-heat-hotspot-api"}

@router.get("/metadata", response_model=MetadataResponse)
def get_metadata():
    """Returns overall project, spatial AOI, CRS, and locked model metadata."""
    return MetadataService.get_project_metadata()

@router.get("/dates", response_model=DatesResponse)
def get_dates():
    """Returns inventory of verified Landsat observation dates."""
    dates_list = MetadataService.get_observation_dates()
    return DatesResponse(dates=dates_list)

@router.get("/layers", response_model=LayersResponse)
def get_layers():
    """Returns metadata for all available satellite, ML, and spatial analysis layers."""
    layers = [
        LayerMetadataItem(
            id="lst",
            name="Land Surface Temperature (LST)",
            type="satellite",
            description="Landsat 8/9 ST_B10 surface temperature (°C)",
            unit="°C",
            is_categorical=False,
            requires_date=True,
            colormap="YlOrRd"
        ),
        LayerMetadataItem(
            id="ndvi",
            name="Normalized Difference Vegetation Index (NDVI)",
            type="satellite",
            description="Vegetation canopy density (-0.2 to +0.8)",
            unit="Index",
            is_categorical=False,
            requires_date=True,
            colormap="YlGn"
        ),
        LayerMetadataItem(
            id="ndbi",
            name="Normalized Difference Built-up Index (NDBI)",
            type="satellite",
            description="Built-up surface & pavement index (-0.4 to +0.6)",
            unit="Index",
            is_categorical=False,
            requires_date=True,
            colormap="YlOrBr"
        ),
        LayerMetadataItem(
            id="rf_prob",
            name="RF Hotspot Probability",
            type="ml",
            description="Random Forest Class 1 probability gradient (0.0 to 1.0)",
            unit="Probability",
            is_categorical=False,
            requires_date=True,
            colormap="Reds"
        ),
        LayerMetadataItem(
            id="rf_class",
            name="RF Hotspot Classification",
            type="ml",
            description="Binary hotspot classification (1 = Hotspot, 0 = Non-Hotspot)",
            unit="Class",
            is_categorical=True,
            requires_date=True,
            colormap="Crimson"
        ),
        LayerMetadataItem(
            id="persistence",
            name="Multi-Temporal Hotspot Persistence",
            type="spatial",
            description="Categorical hotspot stability across 8 observations (None, Transient, Moderate, Persistent)",
            unit="Category",
            is_categorical=True,
            requires_date=False,
            colormap="Amber-Red"
        ),
        LayerMetadataItem(
            id="gi_star",
            name="Getis-Ord Gi* Spatial Clusters",
            type="spatial",
            description="Spatial hotspot/coldspot clustering confidence levels (99%, 95%, 90% Hotspots, Coldspots)",
            unit="Cluster",
            is_categorical=True,
            requires_date=False,
            colormap="Red-Blue"
        ),
    ]
    return LayersResponse(layers=layers)

@router.get("/model", response_model=ModelInfoResponse)
def get_model_info():
    """Returns read-only metadata, locked hyperparameters, feature importances, and evaluation results for the locked Random Forest model."""
    return MetadataService.get_model_info()

@router.get("/tiles/{layer}/{date_or_key}/{z}/{x}/{y}.png")
def get_raster_tile(
    layer: str,
    date_or_key: str,
    z: int,
    x: int,
    y: int,
    candidate: Optional[bool] = Query(None, description="Serve candidate real Landsat raster if true, production if false")
):
    """
    Renders dynamic 256x256 Web Mercator PNG map tiles from authoritative GeoTIFF rasters with caching.
    """
    valid_layers = ["lst", "ndvi", "ndbi", "ref_label", "rf_prob", "rf_class", "persistence", "gi_star", "built_mask"]
    if layer not in valid_layers:
        raise HTTPException(status_code=400, detail=f"Invalid layer '{layer}'. Must be one of {valid_layers}")

    if layer in ["lst", "ndvi", "ndbi", "ref_label", "rf_prob", "rf_class"]:
        valid_dates = [d["date"] for d in MetadataService.get_observation_dates()]
        if date_or_key not in valid_dates:
            raise HTTPException(status_code=400, detail=f"Invalid date '{date_or_key}'. Must be one of {valid_dates}")

    try:
        png_bytes = RasterService.get_tile_png(layer, date_or_key, z, x, y, candidate=candidate)
        return Response(
            content=png_bytes,
            media_type="image/png",
            headers={"Cache-Control": "public, max-age=3600, must-revalidate"}
        )
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Requested raster tile not found")
    except Exception:
        raise HTTPException(status_code=500, detail="Tile rendering failed")

@router.get("/statistics/zonal", response_model=ZonalStatisticsResponse)
def get_zonal_statistics(
    layer: str = Query(..., description="Layer ID (e.g. lst, ndvi, ndbi, rf_prob, continuous_persistence)"),
    date: str = Query(None, description="Observation date (YYYY-MM-DD)"),
    candidate: Optional[bool] = Query(None, description="Compute from candidate real Landsat data if true, production if false")
):
    """Calculates zonal statistics (min, max, mean, std, valid pixels, area) from real project rasters."""
    try:
        return StatisticsService.get_zonal_statistics(layer, date, candidate=candidate)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Requested raster dataset not found")

@router.get("/statistics/hotspot", response_model=HotspotStatisticsResponse)
def get_hotspot_statistics(
    date: str = Query(..., description="Observation date (YYYY-MM-DD)"),
    candidate: Optional[bool] = Query(None, description="Compute from candidate real Landsat data if true, production if false")
):
    """Returns hotspot pixel counts, area in km², and hotspot percentage for a given observation date."""
    valid_dates = [d["date"] for d in MetadataService.get_observation_dates()]
    if date not in valid_dates:
        raise HTTPException(status_code=400, detail=f"Invalid date '{date}'. Must be one of {valid_dates}")
    try:
        return StatisticsService.get_hotspot_statistics(date, candidate=candidate)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Hotspot raster dataset not found for requested date")

@router.get("/statistics/persistence", response_model=PersistenceStatisticsResponse)
def get_persistence_statistics(
    candidate: Optional[bool] = Query(None, description="Compute from candidate real Landsat data if true, production if false")
):
    """Returns 4-level categorical persistence areas (None, Transient, Moderate, Persistent)."""
    try:
        return StatisticsService.get_persistence_statistics(candidate=candidate)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Persistence analysis dataset not found")

@router.get("/statistics/gi-star", response_model=GiStarStatisticsResponse)
def get_gi_star_statistics(
    candidate: Optional[bool] = Query(None, description="Compute from candidate real Landsat data if true, production if false")
):
    """Returns Getis-Ord Gi* spatial cluster areas (99%, 95%, 90% Hotspots, Coldspots, Not Significant)."""
    try:
        return StatisticsService.get_gi_star_statistics(candidate=candidate)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Spatial clustering analysis dataset not found")

@router.get("/query/point", response_model=PointQueryResponse)
def query_point_pixel(
    lat: float = Query(..., description="Latitude in decimal degrees (e.g. 12.305, between -90 and +90)", ge=-90.0, le=90.0),
    lng: float = Query(..., description="Longitude in decimal degrees (e.g. 76.655, between -180 and +180)", ge=-180.0, le=180.0),
    date: Optional[str] = Query(None, description="Observation date (YYYY-MM-DD, e.g. 2023-04-01). Defaults to first verified date."),
    layer: Optional[str] = Query(None, description="Specific layer (lst, ndvi, ndbi, rf_prob, rf_class, persistence, gi_star, built_mask, or 'all')"),
    candidate: Optional[bool] = Query(None, description="Sample from candidate real Landsat rasters if true, production if false")
):
    """
    Retrieves real geospatial raster pixel values, CRS, pixel indices, pixel center coordinates, and validity status at (lat, lng).
    """
    # Handle direct Python calls where default may be the Query/FieldInfo object
    target_date = date if isinstance(date, str) else None
    target_layer = layer if isinstance(layer, str) else None
    target_cand = candidate if isinstance(candidate, bool) else None

    valid_dates = [d["date"] for d in MetadataService.get_observation_dates()]
    if target_date and target_date not in valid_dates:
        raise HTTPException(status_code=400, detail=f"Invalid date '{target_date}'. Must be one of {valid_dates}")

    valid_layers = ["lst", "ndvi", "ndbi", "rf_prob", "rf_class", "persistence", "gi_star", "built_mask", "ref_label", "all"]
    if target_layer and target_layer not in valid_layers:
        raise HTTPException(status_code=400, detail=f"Invalid layer '{target_layer}'. Must be one of {valid_layers}")

    try:
        return RasterService.sample_point(lat=lat, lng=lng, date=target_date, layer=target_layer, candidate=target_cand)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Point pixel query failed: {str(e)}")

# ── Phase 4: Boundary Endpoints ───────────────────────────────────────────────

RASTER_EXTENT = {"west": 76.55, "south": 12.20, "east": 76.78, "north": 12.40,
                 "width_px": 853, "height_px": 742, "crs": "EPSG:4326"}

@router.get("/boundaries/wards", response_model=WardsGeoJSONResponse)
def get_ward_boundaries():
    """
    Returns all 65 MCC ward polygons as a GeoJSON FeatureCollection.
    Includes ward name, KGIS ward number, area, raster coverage status, and dataset provenance.
    Data source: KGIS / OpenCity (ODbL-1.0). Candidate dataset — see dataset_meta.status.
    """
    err = BoundaryService.get_load_error()
    if err:
        raise HTTPException(status_code=503, detail=f"Ward boundary data unavailable: {err}")
    try:
        wards = BoundaryService.get_all_wards(include_geometry=True)
        meta = BoundaryService.get_dataset_meta()
        features = []
        for w in wards:
            props = WardFeatureProperties(
                ward_no=w["ward_no"],
                ward_id=w["ward_id"],
                ward_code=w["ward_code"],
                ward_name=w["ward_name"],
                lgd_code=w["lgd_code"],
                area_km2=w["area_km2"],
                kgis_area_km2=w["kgis_area_km2"],
                bbox=w["bbox"],
                pct_in_raster=w["pct_in_raster"],
                coverage_status=w["coverage_status"],
            )
            features.append(WardGeoJSONFeature(
                properties=props,
                geometry=w["geometry"],
            ))
        total_area = round(sum(w["area_km2"] for w in wards), 4)
        return WardsGeoJSONResponse(
            features=features,
            dataset_meta=meta,
            ward_count=len(features),
            total_area_km2=total_area,
            raster_extent=RASTER_EXTENT,
        )
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ward boundary query failed: {str(e)}")


@router.get("/boundaries/mcc", response_model=MCCBoundaryResponse)
def get_mcc_boundary():
    """
    Returns the approximate bounding extent of the Mysuru City Corporation (MCC) derived
    from the KGIS ward dataset. Includes dataset provenance and comparison with raster extent.
    Data source: KGIS / OpenCity (ODbL-1.0). Candidate dataset — see dataset_meta.status.
    """
    err = BoundaryService.get_load_error()
    if err:
        raise HTTPException(status_code=503, detail=f"Ward boundary data unavailable: {err}")
    try:
        mcc = BoundaryService.get_mcc_boundary()
        meta = BoundaryService.get_dataset_meta()
        return MCCBoundaryResponse(
            type="Feature",
            geometry=mcc["geometry"],
            properties=mcc.get("properties", {}),
            bbox=mcc["bbox"],
            west=mcc["west"],
            south=mcc["south"],
            east=mcc["east"],
            north=mcc["north"],
            area_km2=mcc["area_km2"],
            ward_count=mcc["ward_count"],
            dataset_meta=meta,
            raster_extent=RASTER_EXTENT,
        )
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"MCC boundary query failed: {str(e)}")


@router.get("/boundaries/ward-at-point", response_model=WardAtPointResponse)
def get_ward_at_point(
    lat: float = Query(..., description="Latitude in decimal degrees", ge=-90.0, le=90.0),
    lng: float = Query(..., description="Longitude in decimal degrees", ge=-180.0, le=180.0),
):
    """
    Returns the MCC ward containing the given (lat, lng) point, or indicates outside MCC.
    Uses exact polygon ray-casting test on the KGIS ward boundaries.
    """
    meta = BoundaryService.get_dataset_meta()
    try:
        ward_dict = BoundaryService.get_ward_at_point(lat=lat, lng=lng)
        if ward_dict:
            ward_props = WardFeatureProperties(**{k: ward_dict[k] for k in WardFeatureProperties.model_fields})
            return WardAtPointResponse(latitude=lat, longitude=lng, inside_mcc=True,
                                       ward=ward_props, dataset_meta=meta)
        else:
            return WardAtPointResponse(latitude=lat, longitude=lng, inside_mcc=False,
                                       ward=None, dataset_meta=meta)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ward point query failed: {str(e)}")

# ── Phase 6: Weather & Climate Endpoints ─────────────────────────────────────

@router.get("/weather/sources", response_model=WeatherSourcesResponse)
def get_weather_sources():
    """
    Returns provenance, metadata, inter-product agreement metrics for ERA5-Land and
    NASA POWER, IMD Mysore station (43286) reference metadata, and documented limitations.
    """
    try:
        return WeatherService.get_weather_sources()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch weather sources: {str(e)}")


@router.get("/weather/daily", response_model=DailyWeatherResponse)
def get_daily_weather(
    date: Optional[str] = Query(None, description="Specific date YYYY-MM-DD"),
    start_date: Optional[str] = Query(None, description="Start date YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="End date YYYY-MM-DD"),
    source: str = Query("era5_land", description="Weather data source ('era5_land' or 'nasa_power')")
):
    """
    Returns daily meteorological variables (Tmax, Tmin, Tmean, RH, Precip, Wind speed)
    for Mysuru over the historical study window (2024-09-01 to 2026-09-30).
    Represents regional atmospheric context.
    """
    if source.lower() not in ("era5_land", "nasa_power"):
        raise HTTPException(status_code=400, detail="Source must be 'era5_land' or 'nasa_power'")
    try:
        records = WeatherService.get_daily_weather(
            start_date=start_date, end_date=end_date, date=date, source=source
        )
        return DailyWeatherResponse(
            source=source,
            total_records=len(records),
            records=records
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch daily weather: {str(e)}")


@router.get("/weather/satellite-matched", response_model=SatelliteMatchedWeatherResponse)
def get_satellite_matched_weather(
    date: Optional[str] = Query(None, description="Optional Landsat acquisition date (YYYY-MM-DD)")
):
    """
    Returns temporally matched meteorological conditions (same-day weather, 3-day antecedent rainfall,
    3-day antecedent mean Tmax, and Approximate Surface-to-Daily-Air-Temperature Contrast) for Landsat overpass dates.
    """
    try:
        matched = WeatherService.get_satellite_matched_weather(date=date)
        return SatelliteMatchedWeatherResponse(
            total_matched=len(matched),
            matched_observations=matched
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch matched weather: {str(e)}")


@router.get("/weather/coverage", response_model=WardWeatherSupportResponse)
def get_ward_weather_coverage(
    ward_no: Optional[str] = Query(None, description="Optional MCC ward number")
):
    """
    Returns shared regional weather spatial support mapping across all 65 MCC administrative wards,
    including distance to the reference IMD Mysore station and regional grid assignment.
    Does not create artificial ward-level weather differences.
    """
    try:
        support = WeatherService.get_ward_spatial_support(ward_no=ward_no)
        return WardWeatherSupportResponse(
            total_wards=len(support),
            wards=support
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch ward weather support: {str(e)}")


@router.get("/weather/aggregations", response_model=WeatherAggregationsResponse)
def get_weather_aggregations(
    granularity: str = Query("monthly", description="'monthly' or 'seasonal'")
):
    """
    Returns monthly or seasonal weather summaries including 32°C air temperature threshold statistics
    (exploratory ambient 2m air metric, distinct from satellite LST and ML hotspot predictions).
    """
    if granularity.lower() not in ("monthly", "seasonal"):
        raise HTTPException(status_code=400, detail="Granularity must be 'monthly' or 'seasonal'")
    try:
        records = WeatherService.get_weather_aggregations(granularity=granularity)
        return WeatherAggregationsResponse(
            granularity=granularity,
            total_periods=len(records),
            records=records
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch weather aggregations: {str(e)}")

# ── Phase 7: Historical Spatial & ML Validation Endpoints ───────────────────

@router.get("/analysis/persistence", response_model=HistoricalPersistenceResponse)
def get_historical_persistence():
    """
    Returns multi-temporal thermal hotspot persistence category areas across the
    2024-09 to 2026-09 historical observation series.
    """
    try:
        categories = HistoricalAnalysisService.get_persistence_summary()
        return HistoricalPersistenceResponse(
            total_categories=len(categories),
            categories=categories
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch persistence summary: {str(e)}")


@router.get("/analysis/gi-star", response_model=HistoricalGiStarResponse)
def get_historical_gi_star():
    """
    Returns Getis-Ord Gi* spatial clustering statistics for the multi-temporal mean LST composite.
    """
    try:
        clusters = HistoricalAnalysisService.get_gi_star_summary()
        return HistoricalGiStarResponse(
            total_clusters=len(clusters),
            clusters=clusters
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch Gi* summary: {str(e)}")


@router.get("/analysis/model-validation", response_model=HistoricalModelValidationResponse)
def get_historical_model_validation():
    """
    Returns temporal transferability evaluation of the locked Random Forest model across
    2024-2026 historical Landsat observations, including sensor and seasonal breakdowns.
    """
    try:
        return HistoricalAnalysisService.get_model_validation_summary()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch model validation summary: {str(e)}")


@router.get("/analysis/landcover-change", response_model=HistoricalLandcoverChangeResponse)
def get_historical_landcover_change():
    """
    Returns exploratory spectral-index dynamics (greening, vegetation decline, built increase,
    potential vegetation-to-built-up transitions) across consistent seasonal periods.
    """
    try:
        comparisons = HistoricalAnalysisService.get_landcover_change_summary()
        return HistoricalLandcoverChangeResponse(
            total_comparisons=len(comparisons),
            comparisons=comparisons
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch land-cover change summary: {str(e)}")


@router.get("/analysis/waterbodies", response_model=HistoricalWaterbodiesResponse)
def get_historical_waterbodies():
    """
    Returns multi-temporal monitoring results and thermal conditions for major Mysuru lakes.
    """
    try:
        waterbodies = HistoricalAnalysisService.get_waterbodies_investigation()
        return HistoricalWaterbodiesResponse(
            total_waterbodies=len(waterbodies),
            waterbodies=waterbodies
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch waterbodies investigation: {str(e)}")


@router.get("/analysis/urban-periurban", response_model=HistoricalUrbanPeriurbanResponse)
def get_historical_urban_periurban():
    """
    Returns municipal (MCC) vs. surrounding peri-urban thermal and spectral comparisons
    across the 25 observation dates.
    """
    try:
        records = HistoricalAnalysisService.get_urban_periurban_comparison()
        return HistoricalUrbanPeriurbanResponse(
            total_dates=len(records),
            records=records
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch urban vs peri-urban comparison: {str(e)}")


@router.get("/analysis/ward-intermediate", response_model=HistoricalWardIntermediateResponse)
def get_historical_ward_intermediate(
    ward_no: Optional[str] = Query(None, description="Optional MCC ward number")
):
    """
    Returns intermediate ward-level statistics across all 65 MCC administrative wards
    (Phase 7 intermediate outputs for Phase 8 preparation; not final intervention rankings).
    """
    try:
        wards = HistoricalAnalysisService.get_ward_intermediate_summary(ward_no=ward_no)
        return HistoricalWardIntermediateResponse(
            total_wards=len(wards),
            wards=wards
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch intermediate ward summary: {str(e)}")


# ── Phase 8: MCC Ward Climate Intelligence Endpoints ─────────────────────────

@router.get("/wards/intelligence", response_model=WardSummaryListResponse)
def get_all_ward_summaries():
    """
    Returns environmental indicator summaries and comparative rankings for all 65 MCC wards.
    """
    try:
        summaries = WardIntelligenceService.get_all_ward_summaries()
        return WardSummaryListResponse(
            total_wards=len(summaries),
            wards=summaries
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch ward summaries: {str(e)}")


@router.get("/wards/rankings", response_model=WardRankingsResponse)
def get_ward_rankings():
    """
    Returns MCC comparative rankings across all 8 environmental indicators (1 to 65).
    """
    try:
        rankings = WardIntelligenceService.get_ward_rankings()
        return WardRankingsResponse(
            total_wards=len(rankings),
            rankings=rankings
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch ward rankings: {str(e)}")


@router.get("/wards/{ward_id}/profile", response_model=WardIntelligenceProfileResponse)
@router.get("/wards/{ward_id}", response_model=WardIntelligenceProfileResponse)
def get_ward_profile(ward_id: int):
    """
    Returns full Climate Intelligence Profile for an MCC ward (accepts ward_no 1-65 or KGIS ward ID).
    """
    try:
        profile = WardIntelligenceService.get_ward_profile(ward_id)
        if not profile:
            raise HTTPException(status_code=404, detail=f"Ward identifier {ward_id} not found among 65 MCC wards.")
        return profile
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch ward profile: {str(e)}")


@router.get("/wards/{ward_id}/timeseries", response_model=WardTimeseriesResponse)
def get_ward_timeseries(ward_id: int):
    """
    Returns date-wise timeseries (LST, NDVI, NDBI, Hotspot %, ERA5 air Tmax, Delta T) for an MCC ward.
    """
    try:
        ts = WardIntelligenceService.get_ward_timeseries(ward_id)
        if not ts:
            raise HTTPException(status_code=404, detail=f"Timeseries for ward {ward_id} not found.")
        return WardTimeseriesResponse(
            ward_no=ts["ward_no"],
            ward_name=ts["ward_name"],
            kgis_ward_id=ts["kgis_ward_id"],
            total_observations=ts["total_observations"],
            timeseries=ts["timeseries"]
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch ward timeseries: {str(e)}")


@router.get("/wards/{ward_id}/interventions", response_model=WardInterventionsResponse)
def get_ward_interventions(ward_id: int):
    """
    Returns evidence-based municipal planning interventions for an MCC ward,
    accompanied by non-governmental planning disclosure.
    """
    try:
        recs = WardIntelligenceService.get_ward_interventions(ward_id)
        if not recs:
            raise HTTPException(status_code=404, detail=f"Interventions for ward {ward_id} not found.")
        return WardInterventionsResponse(
            ward_no=recs["ward_no"],
            ward_name=recs["ward_name"],
            kgis_ward_id=recs["kgis_ward_id"],
            interventions=recs["interventions"],
            disclaimer=recs.get("disclaimer", "Research-derived evidence-based planning opportunities.")
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch ward interventions: {str(e)}")


# ── Phase 9: Temporal Summary, Citywide Report & Data Export Endpoints ────────

@router.get("/analysis/temporal-summary")
def get_temporal_summary():
    """
    Returns verified temporal statistics separating the 8 reference 2023 observations
    and the 25 historical 2024-2026 observations, plus seasonal summaries from adequate-coverage dates.
    """
    try:
        return ReportingExportService.get_temporal_summary()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to compute temporal summary: {str(e)}")


@router.get("/reports/citywide")
def get_citywide_report():
    """Returns verified citywide executive research summary for reporting."""
    try:
        return ReportingExportService.get_citywide_report_summary()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate citywide report: {str(e)}")


@router.get("/export/csv/{dataset}")
def export_csv_dataset(dataset: str):
    """Exports verified Phase 8/9 datasets as downloadable UTF-8 CSV."""
    valid_datasets = [
        "ward_intelligence",
        "ward_rankings",
        "historical_observations",
        "temporal_indicators",
        "observation_coverage",
        "planning_assessments",
    ]
    if dataset not in valid_datasets:
        raise HTTPException(status_code=400, detail=f"Invalid export dataset '{dataset}'. Must be one of {valid_datasets}")
    try:
        csv_text = ReportingExportService.export_csv(dataset)
        return StreamingResponse(
            io.BytesIO(csv_text.encode("utf-8")),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="mysuru_{dataset}.csv"'},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"CSV export failed: {str(e)}")


@router.get("/export/excel")
def export_excel_workbook():
    """Exports a multi-worksheet .xlsx workbook with executive summary, 65 wards, rankings, observations, coverage, and methodology notes."""
    try:
        xlsx_bytes = ReportingExportService.export_excel_workbook()
        return StreamingResponse(
            io.BytesIO(xlsx_bytes),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": 'attachment; filename="mysuru_urban_heat_intelligence_phase9.xlsx"'},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Excel export failed: {str(e)}")




