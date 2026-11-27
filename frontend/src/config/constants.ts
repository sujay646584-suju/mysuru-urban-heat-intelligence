import { ObservationDate, LayerMetadata, ModelMetadata } from '../types';

export const MYSURU_CENTER: [number, number] = [12.305, 76.655];
export const MYSURU_DEFAULT_ZOOM = 12;

// Baseline 2023 Observation Dates (Pre-Monsoon Reference Period)
export const REFERENCE_2023_DATES: ObservationDate[] = [
  { date: '2023-04-01', satellite: 'Landsat 9', scene_id: 'LC09_144051_20230401', category: 'reference_2023', tier: 'T1', cloud_cover_pct: 0.0, valid_fraction: 1.0 },
  { date: '2023-04-09', satellite: 'Landsat 8', scene_id: 'LC08_144051_20230409', category: 'reference_2023', tier: 'T1', cloud_cover_pct: 0.0, valid_fraction: 1.0 },
  { date: '2023-04-17', satellite: 'Landsat 9', scene_id: 'LC09_144051_20230417', category: 'reference_2023', tier: 'T1', cloud_cover_pct: 0.0, valid_fraction: 1.0 },
  { date: '2023-04-25', satellite: 'Landsat 8', scene_id: 'LC08_144051_20230425', category: 'reference_2023', tier: 'T1', cloud_cover_pct: 0.0, valid_fraction: 1.0 },
  { date: '2023-05-03', satellite: 'Landsat 9', scene_id: 'LC09_144051_20230503', category: 'reference_2023', tier: 'T1', cloud_cover_pct: 0.0, valid_fraction: 1.0 },
  { date: '2023-05-11', satellite: 'Landsat 8', scene_id: 'LC08_144051_20230511', category: 'reference_2023', tier: 'T1', cloud_cover_pct: 0.0, valid_fraction: 1.0 },
  { date: '2023-05-19', satellite: 'Landsat 9', scene_id: 'LC09_144051_20230519', category: 'reference_2023', tier: 'T1', cloud_cover_pct: 0.0, valid_fraction: 1.0 },
  { date: '2023-05-27', satellite: 'Landsat 8', scene_id: 'LC08_144051_20230527', category: 'reference_2023', tier: 'T1', cloud_cover_pct: 0.0, valid_fraction: 1.0 },
];

// Historical Landsat Observation Dates (Phase 5 Study Period: 2024-09-01 to 2026-09-30)
export const HISTORICAL_LANDSAT_DATES: ObservationDate[] = [
  { date: '2024-09-18', satellite: 'Landsat 8', scene_id: 'LC08_L2SP_144051_20240918_02_T1', category: 'historical_scene', tier: 'T1', cloud_cover_pct: 4.24, valid_fraction: 0.9902 },
  { date: '2024-10-28', satellite: 'Landsat 9', scene_id: 'LC09_L2SP_144051_20241028_02_T1', category: 'historical_scene', tier: 'T1', cloud_cover_pct: 4.48, valid_fraction: 0.7742 },
  { date: '2024-11-05', satellite: 'Landsat 8', scene_id: 'LC08_L2SP_144051_20241105_02_T1', category: 'historical_scene', tier: 'T1', cloud_cover_pct: 11.05, valid_fraction: 0.9509 },
  { date: '2024-12-31', satellite: 'Landsat 9', scene_id: 'LC09_L2SP_144051_20241231_02_T1', category: 'historical_scene', tier: 'T1', cloud_cover_pct: 0.12, valid_fraction: 0.9981 },
  { date: '2025-01-08', satellite: 'Landsat 8', scene_id: 'LC08_L2SP_144051_20250108_02_T1', category: 'historical_scene', tier: 'T1', cloud_cover_pct: 2.67, valid_fraction: 0.5946 },
  { date: '2025-02-17', satellite: 'Landsat 9', scene_id: 'LC09_L2SP_144051_20250217_02_T1', category: 'historical_scene', tier: 'T1', cloud_cover_pct: 0.0, valid_fraction: 1.0 },
  { date: '2025-03-29', satellite: 'Landsat 8', scene_id: 'LC08_L2SP_144051_20250329_02_T1', category: 'historical_scene', tier: 'T1', cloud_cover_pct: 0.28, valid_fraction: 0.9489 },
  { date: '2025-04-14', satellite: 'Landsat 8', scene_id: 'LC08_L2SP_144051_20250414_02_T1', category: 'historical_scene', tier: 'T1', cloud_cover_pct: 0.92, valid_fraction: 0.9273 },
  { date: '2025-05-08', satellite: 'Landsat 9', scene_id: 'LC09_L2SP_144051_20250508_02_T1', category: 'historical_scene', tier: 'T1', cloud_cover_pct: 5.73, valid_fraction: 0.7491 },
  { date: '2025-06-01', satellite: 'Landsat 8', scene_id: 'LC08_L2SP_144051_20250601_02_T1', category: 'historical_scene', tier: 'T1', cloud_cover_pct: 33.93, valid_fraction: 0.5691 },
  { date: '2025-07-11', satellite: 'Landsat 9', scene_id: 'LC09_L2SP_144051_20250711_02_T1', category: 'historical_scene', tier: 'T1', cloud_cover_pct: 55.3, valid_fraction: 0.203 },
  { date: '2025-08-04', satellite: 'Landsat 8', scene_id: 'LC08_L2SP_144051_20250804_02_T1', category: 'historical_scene', tier: 'T1', cloud_cover_pct: 59.4, valid_fraction: 0.1566 },
  { date: '2025-09-29', satellite: 'Landsat 9', scene_id: 'LC09_L2SP_144051_20250929_02_T1', category: 'historical_scene', tier: 'T1', cloud_cover_pct: 59.75, valid_fraction: 0.1362 },
  { date: '2025-10-07', satellite: 'Landsat 8', scene_id: 'LC08_L2SP_144051_20251007_02_T1', category: 'historical_scene', tier: 'T1', cloud_cover_pct: 13.42, valid_fraction: 0.6149 },
  { date: '2025-11-16', satellite: 'Landsat 9', scene_id: 'LC09_L2SP_144051_20251116_02_T1', category: 'historical_scene', tier: 'T1', cloud_cover_pct: 13.56, valid_fraction: 0.6812 },
  { date: '2025-12-10', satellite: 'Landsat 8', scene_id: 'LC08_L2SP_144051_20251210_02_T1', category: 'historical_scene', tier: 'T1', cloud_cover_pct: 0.1, valid_fraction: 0.9988 },
  { date: '2026-01-19', satellite: 'Landsat 9', scene_id: 'LC09_L2SP_144051_20260119_02_T1', category: 'historical_scene', tier: 'T1', cloud_cover_pct: 0.54, valid_fraction: 0.972 },
  { date: '2026-02-12', satellite: 'Landsat 8', scene_id: 'LC08_L2SP_144051_20260212_02_T1', category: 'historical_scene', tier: 'T1', cloud_cover_pct: 0.05, valid_fraction: 0.9988 },
  { date: '2026-03-08', satellite: 'Landsat 9', scene_id: 'LC09_L2SP_144051_20260308_02_T1', category: 'historical_scene', tier: 'T1', cloud_cover_pct: 0.96, valid_fraction: 0.8764 },
  { date: '2026-04-01', satellite: 'Landsat 8', scene_id: 'LC08_L2SP_144051_20260401_02_T1', category: 'historical_scene', tier: 'T1', cloud_cover_pct: 0.23, valid_fraction: 0.9991 },
  { date: '2026-05-03', satellite: 'Landsat 8', scene_id: 'LC08_L2SP_144051_20260503_02_T1', category: 'historical_scene', tier: 'T1', cloud_cover_pct: 14.38, valid_fraction: 0.9957 },
  { date: '2026-06-04', satellite: 'Landsat 8', scene_id: 'LC08_L2SP_144051_20260604_02_T1', category: 'historical_scene', tier: 'T1', cloud_cover_pct: 14.37, valid_fraction: 0.7361 },
  { date: '2026-07-14', satellite: 'Landsat 9', scene_id: 'LC09_L2SP_144051_20260714_02_T1', category: 'historical_scene', tier: 'T1', cloud_cover_pct: 25.51, valid_fraction: 0.4593 },
  { date: '2026-08-23', satellite: 'Landsat 8', scene_id: 'LC08_L2SP_144051_20260823_02_T1', category: 'historical_scene', tier: 'T1', cloud_cover_pct: 81.97, valid_fraction: 0.1535 },
  { date: '2026-09-08', satellite: 'Landsat 8', scene_id: 'LC08_L2SP_144051_20260908_02_T1', category: 'historical_scene', tier: 'T1', cloud_cover_pct: 15.7, valid_fraction: 0.9399 },
];

// Unified Observation Dates: 8 Reference Dates (2023) + 25 Historical Observation Dates (2024-2026)
export const OBSERVATION_DATES: ObservationDate[] = [
  ...REFERENCE_2023_DATES,
  ...HISTORICAL_LANDSAT_DATES,
];

export const LAYERS: LayerMetadata[] = [
  {
    id: 'lst',
    name: 'Land Surface Temperature (LST)',
    shortName: 'LST Map',
    category: 'satellite',
    description: 'Landsat 8/9 ST_B10 surface temperature (°C)',
    accentColor: '#f97316', // Reserved Thermal Accent
    unit: '°C',
    isCategorical: false,
  },
  {
    id: 'ndvi',
    name: 'Normalized Difference Vegetation Index (NDVI)',
    shortName: 'NDVI Vegetation',
    category: 'satellite',
    description: 'Vegetation canopy density (-0.2 to +0.8)',
    accentColor: '#10b981', // Emerald Green
    unit: '',
    isCategorical: false,
  },
  {
    id: 'ndbi',
    name: 'Normalized Difference Built-up Index (NDBI)',
    shortName: 'NDBI Built-up',
    category: 'satellite',
    description: 'Built-up surface & pavement index (-0.4 to +0.6)',
    accentColor: '#a855f7', // Purple
    unit: '',
    isCategorical: false,
  },
  {
    id: 'rf_prob',
    name: 'RF Hotspot Probability',
    shortName: 'ML Hotspot Prob',
    category: 'ml',
    description: 'Random Forest Class 1 probability gradient',
    accentColor: '#06b6d4', // Cyan
    unit: 'Prob',
    isCategorical: false,
  },
  {
    id: 'rf_class',
    name: 'RF Hotspot Classification',
    shortName: 'ML Hotspot Class',
    category: 'ml',
    description: 'Binary hotspot classification (1 = Hotspot)',
    accentColor: '#ef4444', // Red/Crimson
    unit: 'Class',
    isCategorical: true,
  },
  {
    id: 'persistence',
    name: 'Multi-Temporal Persistence',
    shortName: 'Heat Persistence',
    category: 'spatial',
    description: 'Categorical hotspot stability across 8 dates',
    accentColor: '#f59e0b', // Amber
    unit: 'Recurrence',
    isCategorical: true,
  },
  {
    id: 'gi_star',
    name: 'Getis-Ord Gi* Clusters',
    shortName: 'Gi* Clusters',
    category: 'spatial',
    description: 'Benjamini-Hochberg FDR spatial hotspot clusters (pFDR < 0.05)',
    accentColor: '#0891b2', // Teal
    unit: 'Cluster',
    isCategorical: true,
  },
];

// Locked Model Metadata (Step 10.8 & 10.9 Verified)
export const LOCKED_MODEL_METADATA: ModelMetadata = {
  model_name: 'random_forest_final_step10_8',
  algorithm: 'RandomForestClassifier (100 Trees)',
  sha256: '4cb736e53c66c78dbbcbc1cf7ca3ac965af01f1c7fae829502649b018e127280',
  predictors: ['NDVI', 'NDBI'],
  target: 'LST-derived thermal hotspot reference labels',
  hyperparameters: {
    n_estimators: 100,
    criterion: 'gini',
    max_depth: 5,
    min_samples_split: 10,
    min_samples_leaf: 5,
    max_features: 'sqrt',
    random_state: 42,
  },
  locked_test_metrics: {
    accuracy: 0.866667,
    precision: 0.865979,
    recall: 0.865979,
    f1_score: 0.865979,
    cohen_kappa: 0.733326,
    roc_auc: 0.933673,
    pr_auc: 0.936654,
    brier_score: 0.105892,
    confusion_matrix: {
      tn: 85,
      fp: 13,
      fn: 13,
      tp: 84,
    },
  },
  feature_importances: {
    NDBI: 0.610315,
    NDVI: 0.389685,
  },
};

// Canonical Research Area of Interest (AOI) Bounding Box Polygon [lat, lng]
// Authoritative grid: 76.55°E - 76.78°E, 12.20°N - 12.40°N (~554.5 km²)
export const MYSURU_AOI_BOUNDS: [number, number][] = [
  [12.40, 76.55],
  [12.40, 76.78],
  [12.20, 76.78],
  [12.20, 76.55],
];

// Approximate Mysuru City Corporation (MCC) 65-ward Extent [lat, lng]
// Derived from authoritative KGIS 65-ward boundary dataset (~86.57 km²)
export const MCC_BOUNDS: [number, number][] = [
  [12.35503, 76.59841],
  [12.35503, 76.70565],
  [12.25322, 76.70565],
  [12.25322, 76.59841],
];
