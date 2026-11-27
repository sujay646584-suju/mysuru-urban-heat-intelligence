from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any

class ObservationDateItem(BaseModel):
    date: str
    satellite: str
    scene_id: str
    category: Optional[str] = "reference_2023"
    tier: Optional[str] = None
    cloud_cover_pct: Optional[float] = None
    valid_fraction: Optional[float] = None

class DatesResponse(BaseModel):
    dates: List[ObservationDateItem]

class LayerMetadataItem(BaseModel):
    id: str
    name: str
    type: str
    description: str
    unit: Optional[str] = None
    is_categorical: bool
    requires_date: bool
    colormap: str

class LayersResponse(BaseModel):
    layers: List[LayerMetadataItem]

class MetadataResponse(BaseModel):
    project_title: str
    study_area: str
    crs: str
    bbox_wgs84: List[float]
    total_area_km2: float
    built_area_km2: float
    built_pixels_count: int
    observation_dates_count: int
    locked_model_sha256: str

class LockedTestMetrics(BaseModel):
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    cohen_kappa: float
    roc_auc: float
    pr_auc: float
    brier_score: float
    confusion_matrix: Dict[str, int]

class ModelInfoResponse(BaseModel):
    model_name: str
    algorithm: str
    sha256: str
    predictors: List[str]
    target: str
    hyperparameters: Dict[str, Any]
    feature_importances: Dict[str, float]
    locked_test_metrics: LockedTestMetrics

class ZonalStatisticsResponse(BaseModel):
    layer: str
    date: Optional[str] = None
    min: Optional[float] = None
    max: Optional[float] = None
    mean: Optional[float] = None
    std: Optional[float] = None
    valid_pixels: int
    nodata_pixels: int
    total_pixels: int
    valid_coverage_pct: Optional[float] = None
    coverage_status: Optional[str] = None
    area_km2: float
    unit: Optional[str] = None

class HotspotStatisticsResponse(BaseModel):
    date: str
    total_built_pixels: int
    hotspot_pixels: int
    non_hotspot_pixels: int
    hotspot_area_km2: float
    non_hotspot_area_km2: float
    total_built_area_km2: float
    hotspot_percentage: float

class PersistenceCategoryItem(BaseModel):
    category: str
    obs_count_range: str
    area_km2: float
    percentage: float
    color_hex: str

class PersistenceStatisticsResponse(BaseModel):
    total_built_area_km2: float
    categories: List[PersistenceCategoryItem]

class GiStarClusterItem(BaseModel):
    cluster_type: str
    confidence_level: str
    area_km2: float
    percentage: float
    color_hex: str

class GiStarStatisticsResponse(BaseModel):
    total_built_area_km2: float
    total_nodes: Optional[int] = None
    clusters: List[GiStarClusterItem]

class PointLayerSample(BaseModel):
    layer: str
    layer_name: str
    value: Optional[float] = None
    unit: Optional[str] = None
    valid: bool
    status: str  # "valid", "nodata", "out_of_bounds", "missing_raster", "unclassified"
    explanation: str
    raster_file: str
    raster_crs: str
    pixel_row: Optional[int] = None
    pixel_col: Optional[int] = None
    projected_x: Optional[float] = None
    projected_y: Optional[float] = None
    pixel_center_lng: Optional[float] = None
    pixel_center_lat: Optional[float] = None

class PointQueryResponse(BaseModel):
    longitude: float
    latitude: float
    date: Optional[str] = None
    inside_study_area: bool
    layers: Dict[str, PointLayerSample]
    primary_sample: Optional[PointLayerSample] = None

# ── Phase 4: Boundary / Ward Schemas ─────────────────────────────────────────

class WardFeatureProperties(BaseModel):
    ward_no: str
    ward_id: int
    ward_code: str
    ward_name: str
    lgd_code: int
    area_km2: float
    kgis_area_km2: float
    bbox: Optional[List[float]] = None
    pct_in_raster: float
    coverage_status: str

class WardGeoJSONFeature(BaseModel):
    type: str = "Feature"
    properties: WardFeatureProperties
    geometry: Dict[str, Any]

class WardsGeoJSONResponse(BaseModel):
    type: str = "FeatureCollection"
    features: List[WardGeoJSONFeature]
    dataset_meta: Dict[str, Any]
    ward_count: int
    total_area_km2: float
    raster_extent: Dict[str, Any]

class MCCBoundaryResponse(BaseModel):
    type: str = "Feature"
    geometry: Dict[str, Any]
    properties: Dict[str, Any] = Field(default_factory=dict)
    bbox: List[float]
    west: float
    south: float
    east: float
    north: float
    area_km2: float
    ward_count: int
    dataset_meta: Dict[str, Any]
    raster_extent: Dict[str, Any]

class WardAtPointResponse(BaseModel):
    latitude: float
    longitude: float
    inside_mcc: bool
    ward: Optional[WardFeatureProperties] = None
    dataset_meta: Dict[str, Any]

# ── Phase 6: Weather & Climate Schemas ──────────────────────────────────────

class WeatherSourcesResponse(BaseModel):
    study_period: Dict[str, Any]
    primary_source: Dict[str, Any]
    validation_source: Dict[str, Any]
    in_situ_reference: Dict[str, Any]
    inter_product_agreement: Optional[List[Dict[str, Any]]] = None
    cross_source_validation: Optional[List[Dict[str, Any]]] = None
    data_limitations: Optional[Dict[str, str]] = None
    physical_clarification: Dict[str, str]

class DailyWeatherRecord(BaseModel):
    date: str
    year: int
    month: int
    day: int
    tmax_celsius: float
    tmin_celsius: float
    tmean_celsius: float
    relative_humidity_pct: float
    precipitation_mm: float
    wind_speed_ms: float
    source: Optional[str] = None

class DailyWeatherResponse(BaseModel):
    source: str
    total_records: int
    records: List[Dict[str, Any]]

class SatelliteMatchedWeatherItem(BaseModel):
    acquisition_date: str
    year_month: str
    sensor: str
    landsat_lst_mean_celsius: float
    air_tmax_celsius: float
    air_tmin_celsius: float
    air_tmean_celsius: float
    surface_air_offset_celsius: float
    relative_humidity_pct: float
    same_day_rain_mm: float
    antecedent_3d_rain_mm: float
    antecedent_3d_tmax_mean_celsius: float
    wind_speed_ms: float
    satellite_valid_fraction: float
    weather_source: str

class SatelliteMatchedWeatherResponse(BaseModel):
    total_matched: int
    matched_observations: List[SatelliteMatchedWeatherItem]

class WardWeatherSupportItem(BaseModel):
    ward_no: Any
    ward_name: str
    ward_centroid_lat: float
    ward_centroid_lng: float
    primary_weather_source: str
    supporting_grid_cell_id: str
    grid_resolution: str
    imd_reference_station: str
    distance_to_imd_station_km: float
    historical_days_available: int
    historical_days_missing: int
    weather_completeness_pct: float
    spatial_note: str

class WardWeatherSupportResponse(BaseModel):
    total_wards: int
    wards: List[WardWeatherSupportItem]

class WeatherAggregationsResponse(BaseModel):
    granularity: str
    total_periods: int
    records: List[Dict[str, Any]]

# ── Phase 7: Historical Spatial & ML Validation Schemas ─────────────────────

class HistoricalPersistenceResponse(BaseModel):
    total_categories: int
    categories: List[Dict[str, Any]]

class HistoricalGiStarResponse(BaseModel):
    total_clusters: int
    clusters: List[Dict[str, Any]]

class HistoricalModelValidationResponse(BaseModel):
    model_name: str
    model_sha256: str
    study_period: str
    summary_metrics: List[Dict[str, Any]]
    date_metrics: List[Dict[str, Any]]

class HistoricalLandcoverChangeResponse(BaseModel):
    total_comparisons: int
    comparisons: List[Dict[str, Any]]

class HistoricalWaterbodiesResponse(BaseModel):
    total_waterbodies: int
    waterbodies: List[Dict[str, Any]]

class HistoricalUrbanPeriurbanResponse(BaseModel):
    total_dates: int
    records: List[Dict[str, Any]]

class HistoricalWardIntermediateResponse(BaseModel):
    total_wards: int
    wards: List[Dict[str, Any]]

# ── Phase 8: MCC Ward Climate Intelligence Schemas ──────────────────────────

class WardIntelligenceProfileResponse(BaseModel):
    identity: Dict[str, Any]
    lst: Dict[str, Any]
    ndvi: Dict[str, Any]
    ndbi: Dict[str, Any]
    random_forest_hotspots: Dict[str, Any]
    persistence: Dict[str, Any]
    gi_star_clusters: Dict[str, Any]
    water_bodies: List[Dict[str, Any]]
    weather_context: Dict[str, Any]
    rankings: Dict[str, Any]
    planning_opportunities: List[Dict[str, Any]]
    planning_disclaimer: str

class WardSummaryListResponse(BaseModel):
    total_wards: int
    wards: List[Dict[str, Any]]

class WardRankingsResponse(BaseModel):
    total_wards: int
    rankings: List[Dict[str, Any]]

class WardTimeseriesResponse(BaseModel):
    ward_no: int
    ward_name: str
    kgis_ward_id: int
    total_observations: int
    timeseries: List[Dict[str, Any]]

class WardInterventionsResponse(BaseModel):
    ward_no: int
    ward_name: str
    kgis_ward_id: int
    interventions: List[Dict[str, Any]]
    disclaimer: str


