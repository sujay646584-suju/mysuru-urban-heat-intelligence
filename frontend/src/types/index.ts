export type LayerType = 
  | 'lst' 
  | 'ndvi' 
  | 'ndbi' 
  | 'rf_prob' 
  | 'rf_class' 
  | 'persistence' 
  | 'gi_star';

export interface ObservationDate {
  date: string;
  satellite: string;
  scene_id: string;
  category?: 'reference_2023' | 'historical_scene' | 'monthly_composite' | 'seasonal_composite';
  tier?: string;
  cloud_cover_pct?: number;
  valid_fraction?: number;
}

export interface DatesResponse {
  dates: ObservationDate[];
}

export interface LayerMetadata {
  id: LayerType;
  name: string;
  shortName?: string;
  category?: 'satellite' | 'ml' | 'spatial';
  type?: string;
  description: string;
  accentColor?: string;
  unit?: string;
  is_categorical?: boolean;
  isCategorical?: boolean;
  requires_date?: boolean;
  colormap?: string;
}

export interface LayersResponse {
  layers: LayerMetadata[];
}

export interface MetadataResponse {
  project_title: string;
  study_area: string;
  crs: string;
  bbox_wgs84: number[];
  total_area_km2: number;
  built_area_km2: number;
  built_pixels_count: number;
  observation_dates_count: number;
  locked_model_sha256: string;
}

export interface LockedTestMetrics {
  accuracy: number;
  precision: number;
  recall: number;
  f1_score: number;
  cohen_kappa: number;
  roc_auc: number;
  pr_auc: number;
  brier_score: number;
  confusion_matrix: {
    tn: number;
    fp: number;
    fn: number;
    tp: number;
  };
}

export interface ModelInfoResponse {
  model_name: string;
  algorithm: string;
  sha256: string;
  predictors: string[];
  target: string;
  hyperparameters: Record<string, any>;
  feature_importances: {
    NDBI: number;
    NDVI: number;
  };
  locked_test_metrics: LockedTestMetrics;
}

export type ModelMetadata = ModelInfoResponse;

export interface ZonalStatisticsResponse {
  layer: string;
  date?: string;
  min: number | null;
  max: number | null;
  mean: number | null;
  std: number | null;
  valid_pixels: number;
  nodata_pixels: number;
  total_pixels: number;
  valid_coverage_pct?: number;
  coverage_status?: 'adequate_coverage' | 'partial_coverage' | 'insufficient_coverage' | 'no_valid_data' | string;
  area_km2: number;
  unit?: string;
}

export interface HotspotStatisticsResponse {
  date: string;
  total_built_pixels: number;
  hotspot_pixels: number;
  non_hotspot_pixels: number;
  hotspot_area_km2: number;
  non_hotspot_area_km2: number;
  total_built_area_km2: number;
  hotspot_percentage: number;
}

export interface PersistenceCategoryItem {
  category: string;
  obs_count_range: string;
  area_km2: number;
  percentage: number;
  color_hex: string;
}

export interface PersistenceStatisticsResponse {
  total_built_area_km2: number;
  categories: PersistenceCategoryItem[];
}

export interface GiStarClusterItem {
  cluster_type: string;
  confidence_level: string;
  area_km2: number;
  percentage: number;
  color_hex: string;
}

export interface GiStarStatisticsResponse {
  total_built_area_km2: number;
  total_nodes?: number;
  clusters: GiStarClusterItem[];
}

export interface ToastMessage {
  id: string;
  type: 'info' | 'warning' | 'error' | 'success';
  message: string;
  title?: string;
  duration?: number;
}

export interface PointLayerSample {
  layer: string;
  layer_name: string;
  value: number | null;
  unit?: string | null;
  valid: boolean;
  status: 'valid' | 'nodata' | 'out_of_bounds' | 'missing_raster' | 'georeference_error' | string;
  explanation: string;
  raster_file: string;
  raster_crs: string;
  pixel_row?: number | null;
  pixel_col?: number | null;
  projected_x?: number | null;
  projected_y?: number | null;
  pixel_center_lng?: number | null;
  pixel_center_lat?: number | null;
}

export interface PointQueryResponse {
  longitude: number;
  latitude: number;
  date?: string | null;
  inside_study_area: boolean;
  layers: Record<string, PointLayerSample>;
  primary_sample?: PointLayerSample | null;
}

// ── Phase 4: MCC Ward Boundaries ─────────────────────────────────────────────

export interface WardFeatureProperties {
  ward_no: string;
  ward_id: number;
  ward_code: string;
  ward_name: string;
  lgd_code: number;
  area_km2: number;
  kgis_area_km2: number;
  bbox?: [number, number, number, number] | null;
  pct_in_raster: number;
  coverage_status: 'fully_inside' | 'partial' | 'outside' | string;
}

export interface WardGeoJSONFeature {
  type: 'Feature';
  properties: WardFeatureProperties;
  geometry: {
    type: string;
    coordinates: any;
  };
}

export interface WardsGeoJSONResponse {
  type: 'FeatureCollection';
  features: WardGeoJSONFeature[];
  dataset_meta: {
    source: string;
    dataset_name: string;
    licence: string;
    attribution: string;
    kgis_town_code: string;
    jurisdiction: string;
    created_date: string;
    last_edited_date: string;
    crs: string;
    provenance_note: string;
    status: string;
  };
  ward_count: number;
  total_area_km2: number;
  raster_extent: {
    west: number;
    south: number;
    east: number;
    north: number;
    width_px: number;
    height_px: number;
    crs: string;
  };
}

export interface MCCBoundaryResponse {
  type: 'Feature';
  geometry: {
    type: string;
    coordinates: any;
  };
  properties: Record<string, any>;
  bbox: [number, number, number, number];
  west: number;
  south: number;
  east: number;
  north: number;
  area_km2: number;
  ward_count: number;
  dataset_meta: Record<string, any>;
  raster_extent: Record<string, any>;
}

export interface WardAtPointResponse {
  latitude: number;
  longitude: number;
  inside_mcc: boolean;
  ward?: WardFeatureProperties | null;
  dataset_meta: Record<string, any>;
}

// ── Phase 6: Weather & Climate Context Types ───────────────────────────────

export interface WeatherSourcesResponse {
  study_period: {
    start_date: string;
    end_date: string;
    total_calendar_days: number;
    timezone: string;
  };
  primary_source: {
    id: string;
    name: string;
    native_resolution: string;
    temporal_support: string;
    completeness_pct: number;
    total_records: number;
    variables: string[];
  };
  validation_source: {
    id: string;
    name: string;
    native_resolution: string;
    temporal_support: string;
    completeness_pct: number;
    total_records: number;
    variables: string[];
  };
  in_situ_reference: {
    station_name: string;
    station_id: number;
    latitude: number;
    longitude: number;
    elevation_m: number;
    distance_to_mcc_centroid_km: number;
    [key: string]: any;
  };
  cross_source_validation?: Array<{
    variable: string;
    matched_days: number;
    mae: number;
    rmse: number;
    pearson_r: number;
    bias_era5_minus_nasa: number;
  }>;
  inter_product_agreement?: Array<{
    variable: string;
    matched_days: number;
    mae: number;
    rmse: number;
    pearson_r: number;
    bias_era5_minus_nasa: number;
  }>;
  data_limitations?: {
    imd_daily_observations: string;
    cross_source_evaluation: string;
    ward_spatial_support: string;
    exploratory_threshold: string;
  };
  physical_clarification: {
    land_surface_temperature_definition: string;
    air_temperature_definition: string;
    surface_to_air_contrast_definition?: string;
    relationship: string;
  };
}

export interface SatelliteMatchedWeather {
  acquisition_date: string;
  year_month: string;
  sensor: string;
  landsat_lst_mean_celsius: number;
  air_tmax_celsius: number;
  air_tmin_celsius: number;
  air_tmean_celsius: number;
  surface_air_offset_celsius: number;
  relative_humidity_pct: number;
  same_day_rain_mm: number;
  antecedent_3d_rain_mm: number;
  antecedent_3d_tmax_mean_celsius: number;
  wind_speed_ms: number;
  satellite_valid_fraction: number;
  weather_source: string;
}

export interface SatelliteMatchedWeatherResponse {
  total_matched: number;
  matched_observations: SatelliteMatchedWeather[];
}

export interface WardWeatherSupport {
  ward_no: string | number;
  ward_name: string;
  ward_centroid_lat: number;
  ward_centroid_lng: number;
  primary_weather_source: string;
  supporting_grid_cell_id: string;
  grid_resolution: string;
  imd_reference_station: string;
  distance_to_imd_station_km: number;
  historical_days_available: number;
  historical_days_missing: number;
  weather_completeness_pct: number;
  spatial_note: string;
}

export interface WardWeatherSupportResponse {
  total_wards: number;
  wards: WardWeatherSupport[];
}

// ── Phase 7: Historical Spatial & ML Validation Interfaces ─────────────────

export interface HistoricalPersistenceCategory {
  category_id: number;
  category: string;
  persistence_range: string;
  pixel_count: number;
  area_km2: number;
  percentage_of_built_area: number;
}

export interface HistoricalPersistenceResponse {
  total_categories: number;
  categories: HistoricalPersistenceCategory[];
}

export interface HistoricalGiStarCluster {
  cluster_id?: number;
  cluster_type: string;
  code?: number;
  significance_level?: string;
  z_score_range?: string;
  pixel_count?: number;
  pixels?: number;
  area_km2: number;
  percentage?: number;
  percentage_of_built_area?: number;
  pct_valid_domain?: number;
  pct_raster_footprint?: number;
  color_hex?: string;
}

export interface HistoricalGiStarResponse {
  total_clusters: number;
  clusters: HistoricalGiStarCluster[];
}

export interface RFValidationMetricSummary {
  aggregation_type: string;
  aggregation_name: string;
  date_count: number;
  sample_size_pixels: number;
  accuracy: number;
  roc_auc: number;
  pr_auc: number;
  f1_score: number;
  precision: number;
  recall: number;
  brier_score: number;
  true_positive_rate: number;
  false_positive_rate: number;
}

export interface RFValidationDateMetric {
  date: string;
  sensor: string;
  season: string;
  sample_size_pixels: number;
  accuracy: number;
  roc_auc: number;
  pr_auc: number;
  f1_score: number;
  precision: number;
  recall: number;
  brier_score: number;
  mean_predicted_prob: number;
  positive_rate: number;
}

export interface HistoricalModelValidationResponse {
  model_name: string;
  model_sha256: string;
  study_period: string;
  summary_metrics: RFValidationMetricSummary[];
  date_metrics: RFValidationDateMetric[];
}

export interface HistoricalLandcoverComparison {
  comparison_period: string;
  period_start_date: string;
  period_end_date: string;
  total_valid_pixels: number;
  stable_spectral_pixels: number;
  stable_spectral_pct: number;
  potential_veg_to_built_pixels: number;
  potential_veg_to_built_pct: number;
  potential_built_to_veg_pixels: number;
  potential_built_to_veg_pct: number;
  other_spectral_shift_pixels: number;
  other_spectral_shift_pct: number;
  methodology_disclaimer: string;
}

export interface HistoricalLandcoverChangeResponse {
  total_comparisons: number;
  comparisons: HistoricalLandcoverComparison[];
}

export interface WaterBodyInvestigation {
  water_body_name: string;
  approx_center_lat: number;
  approx_center_lng: number;
  study_dates_investigated: number;
  pre_monsoon_water_pixels: number;
  pre_monsoon_water_ha: number;
  post_monsoon_water_pixels: number;
  post_monsoon_water_ha: number;
  surface_water_area_change_ha: number;
  lake_surface_lst_celsius: number;
  surrounding_urban_lst_celsius: number;
  lake_thermal_buffer_effect_celsius: number;
  ecological_status: string;
}

export interface HistoricalWaterbodiesResponse {
  total_waterbodies: number;
  waterbodies: WaterBodyInvestigation[];
}

export interface UrbanPeriurbanRecord {
  date: string;
  sensor: string;
  season: string;
  mcc_lst_mean: number;
  periurban_lst_mean: number;
  lst_difference_mcc_minus_periurban: number;
  mcc_ndvi_mean: number;
  periurban_ndvi_mean: number;
  mcc_ndbi_mean: number;
  periurban_ndbi_mean: number;
}

export interface HistoricalUrbanPeriurbanResponse {
  total_dates: number;
  records: UrbanPeriurbanRecord[];
}

export interface WardIntermediateSummary {
  ward_no: number | string;
  ward_name: string;
  ward_area_km2: number;
  total_pixels: number;
  persistent_hotspot_pixels: number;
  persistent_hotspot_km2: number;
  persistent_hotspot_pct: number;
  gistar_hotspot_99_pixels: number;
  gistar_hotspot_99_km2: number;
  gistar_hotspot_99_pct: number;
  gistar_coldspot_99_pixels: number;
  gistar_coldspot_99_km2: number;
  distance_to_imd_station_km: number;
}

export interface HistoricalWardIntermediateResponse {
  total_wards: number;
  wards: WardIntermediateSummary[];
}

// ── Phase 8: MCC Ward Climate Intelligence Interfaces ───────────────────────

export interface WardIdentity {
  ward_no: number;
  ward_name: string;
  kgis_ward_id: number;
  kgis_ward_code: string;
  lgd_ward_code: number;
  vector_area_km2: number;
  raster_area_km2: number;
  total_pixels_30m: number;
  built_pixels_30m: number;
  built_area_km2: number;
  built_area_pct: number;
  centroid_lat: number;
  centroid_lng: number;
  distance_to_imd_station_km: number;
  source_boundary: string;
}

export interface WardSeasonalMean {
  mean_lst_celsius: number | null;
  mean_ndvi: number | null;
  observations_count: number;
}

export interface WardLSTObservationCounts {
  min_per_pixel: number;
  max_per_pixel: number;
  mean_per_pixel: number;
  equal_across_pixels: boolean;
}

export interface WardLSTSpatialPerPixelMean {
  mean_celsius: number;
  median_celsius: number;
  std_celsius: number;
  p20_celsius: number;
  p80_celsius: number;
  p90_celsius: number;
  valid_pixels: number;
}

export interface WardLST {
  mean_celsius: number;
  median_celsius: number;
  std_celsius: number;
  min_celsius: number;
  max_celsius: number;
  p20_celsius: number;
  p50_celsius: number;
  p80_celsius: number;
  p90_celsius: number;
  sample_pixel_observations: number;
  observation_counts?: WardLSTObservationCounts;
  spatial_per_pixel_mean?: WardLSTSpatialPerPixelMean;
  aggregation_note?: string;
  seasonal_means: Record<string, WardSeasonalMean>;
}

export interface WardNDVI {
  mean: number;
  median: number;
  std: number;
  p10: number;
  p90: number;
  low_vegetation_pct: number;
  moderate_vegetation_pct?: number;
  dense_vegetation_pct?: number;
  classification_rule?: string;
  spatial_per_pixel_mean?: {
    mean: number;
    median: number;
    std: number;
    p10: number;
    p90: number;
    valid_pixels: number;
  };
  seasonal_means?: Record<string, WardSeasonalMean>;
}

export interface WardNDBI {
  mean: number;
  median: number;
  std: number;
  high_built_indicator_pct: number;
  moderate_built_indicator_pct?: number;
  classification_rule?: string;
  spatial_per_pixel_mean?: {
    mean: number;
    median: number;
    std: number;
    valid_pixels: number;
  };
}

export interface WardRFHotspots {
  mean_predicted_probability: number;
  median_predicted_probability: number;
  predicted_hotspot_pct_built: number;
  predicted_hotspot_area_km2: number;
  model_limitations: {
    evaluation_accuracy?: number;
    evaluation_precision: number;
    evaluation_recall: number;
    evaluation_roc_auc: number;
    interpretation: string;
  };
}

export interface WardPersistence {
  persistent_pixels: number;
  persistent_area_km2: number;
  persistent_pct_ward: number;
  moderate_pixels: number;
  moderate_area_km2: number;
  transient_pixels: number;
  transient_area_km2: number;
  none_pixels: number;
  none_area_km2: number;
  definitions: string;
}

export interface WardGiStarClusters {
  hotspot_99_pixels: number;
  hotspot_99_area_km2: number;
  hotspot_99_pct_ward: number;
  coldspot_99_pixels: number;
  coldspot_99_area_km2: number;
  coldspot_99_pct_ward: number;
  status_note: string;
}

export interface WardWaterBody {
  lake_name: string;
  distance_m: number;
  relationship: string;
  status_note: string;
}

export interface WardWeatherContext {
  primary_source: string;
  note: string;
}

export interface WardRankings {
  rank_mean_lst: number;
  rank_median_lst: number;
  rank_p90_lst: number;
  rank_lowest_ndvi: number;
  rank_highest_ndbi: number;
  rank_rf_hotspot_pct: number;
  rank_persistent_hotspot_pct: number;
  rank_gi_hot99_pct: number;
  total_wards_ranked: number;
  status: string;
}

export interface WardPlanningOpportunity {
  action_type: string;
  evidence_basis: string;
  target_priority_location: string;
  required_field_assessment: string;
  confidence_level: string;
}

export interface WardClimateIntelligenceProfile {
  identity: WardIdentity;
  lst: WardLST;
  ndvi: WardNDVI;
  ndbi: WardNDBI;
  random_forest_hotspots: WardRFHotspots;
  persistence: WardPersistence;
  gi_star_clusters: WardGiStarClusters;
  water_bodies: WardWaterBody[];
  weather_context: WardWeatherContext;
  rankings: WardRankings;
  planning_opportunities: WardPlanningOpportunity[];
  planning_disclaimer: string;
}

export interface WardSummaryItem {
  ward_no: number;
  ward_name: string;
  kgis_ward_id: number;
  vector_area_km2: number;
  raster_area_km2: number;
  built_area_km2: number;
  built_area_pct: number;
  mean_lst_celsius: number;
  median_lst_celsius: number;
  p90_lst_celsius: number;
  mean_ndvi: number;
  low_veg_pct: number;
  mean_ndbi: number;
  high_built_pct: number;
  rf_hotspot_pct_built: number;
  persistent_hotspot_km2: number;
  persistent_hotspot_pct: number;
  gi_star_hot99_pct: number;
  rank_mean_lst: number;
  rank_median_lst: number;
  rank_p90_lst: number;
  rank_lowest_ndvi: number;
  rank_highest_ndbi: number;
  rank_rf_hotspot_pct: number;
  rank_persistent_hotspot_pct: number;
  rank_gi_hot99_pct: number;
}

export interface WardSummaryListResponse {
  total_wards: number;
  wards: WardSummaryItem[];
}

export interface WardRankingsResponse {
  total_wards: number;
  rankings: WardSummaryItem[];
}

export interface WardTimeseriesRecord {
  date: string;
  year_month: string;
  sensor: string;
  season: string;
  valid_pixels: number;
  valid_coverage_pct: number;
  mean_lst_celsius: number | null;
  median_lst_celsius: number | null;
  mean_ndvi: number | null;
  mean_ndbi: number | null;
  predicted_hotspot_pixels: number;
  predicted_hotspot_area_km2: number;
  p80_hotspot_pixels: number;
  weather_air_tmax_celsius: number | null;
  weather_rainfall_mm: number | null;
  weather_relative_humidity_pct?: number | null;
  approx_surface_to_air_contrast_celsius?: number | null;
  data_status: string;
}

export interface WardTimeseriesResponse {
  ward_no: number;
  ward_name: string;
  kgis_ward_id: number;
  total_observations: number;
  timeseries: WardTimeseriesRecord[];
}

export interface WardInterventionsResponse {
  ward_no: number;
  ward_name: string;
  kgis_ward_id: number;
  interventions: WardPlanningOpportunity[];
  disclaimer: string;
}

// ── Phase 9: Temporal Summary & Citywide Report Interfaces ──────────────────

export interface TemporalObservationRecord {
  date: string;
  year_month: string;
  season: string;
  sensor: string;
  category: 'reference_2023' | 'historical_scene' | string;
  total_pixels: number;
  valid_pixels: number;
  valid_coverage_pct: number;
  coverage_status: 'adequate_coverage' | 'partial_coverage' | 'insufficient_coverage' | 'no_valid_data' | string;
  lst_mean_celsius: number | null;
  lst_median_celsius: number | null;
  lst_min_celsius: number | null;
  lst_max_celsius: number | null;
  lst_p90_celsius: number | null;
  ndvi_mean: number | null;
  ndbi_mean: number | null;
  air_tmax_celsius?: number | null;
  cloud_edge_anomaly: boolean;
}

export interface SeasonalSummaryRecord {
  season: string;
  adequate_scene_count: number;
  partial_scene_count: number;
  excluded_low_or_nodata_count: number;
  mean_lst_celsius: number | null;
  mean_p90_lst_celsius: number | null;
  mean_ndvi: number | null;
  mean_ndbi: number | null;
}

export interface TemporalSummaryResponse {
  coverage_threshold_rule: Record<string, string>;
  reference_2023: TemporalObservationRecord[];
  historical_2024_2026: TemporalObservationRecord[];
  seasonal_summary_adequate_only: SeasonalSummaryRecord[];
}

export interface CitywideReportResponse {
  project_title: string;
  application_name: string;
  study_period_historical: string;
  reference_period: string;
  wards_analysed: number;
  historical_observations_total: number;
  historical_observations_with_valid_pixels: number;
  historical_observations_adequate_coverage: number;
  historical_adequate_mean_lst_celsius?: number | null;
  valid_built_domain_km2?: number;
  rf_historical_transfer_f1_pct?: number | null;
  rf_historical_precision_pct?: number | null;
  rf_historical_recall_pct?: number | null;
  reference_2023_observations: number;
  persistence_summary: Array<Record<string, any>>;
  gi_star_summary: Array<Record<string, any>>;
  top_persistent_ward: WardSummaryItem | null;
  hottest_mean_lst_ward: WardSummaryItem | null;
  coolest_mean_lst_ward: WardSummaryItem | null;
  top_10_ranked_wards: WardSummaryItem[];
  seasonal_summary: SeasonalSummaryRecord[];
  coverage_threshold_rule: Record<string, string>;
}


