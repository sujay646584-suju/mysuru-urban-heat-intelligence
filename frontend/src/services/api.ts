/// <reference types="vite/client" />
import {
  MetadataResponse,
  DatesResponse,
  LayersResponse,
  ModelInfoResponse,
  ZonalStatisticsResponse,
  HotspotStatisticsResponse,
  PersistenceStatisticsResponse,
  GiStarStatisticsResponse,
  PointQueryResponse,
  WardsGeoJSONResponse,
  MCCBoundaryResponse,
  WardAtPointResponse,
  WeatherSourcesResponse,
  SatelliteMatchedWeatherResponse,
  WardWeatherSupportResponse,
  HistoricalPersistenceResponse,
  HistoricalGiStarResponse,
  HistoricalModelValidationResponse,
  HistoricalLandcoverChangeResponse,
  HistoricalWaterbodiesResponse,
  HistoricalUrbanPeriurbanResponse,
  HistoricalWardIntermediateResponse,
  WardSummaryListResponse,
  WardRankingsResponse,
  WardClimateIntelligenceProfile,
  WardTimeseriesResponse,
  WardInterventionsResponse,
  TemporalSummaryResponse,
  CitywideReportResponse,
  LayerType
} from '../types';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api/v1';
const REQUEST_TIMEOUT_MS = 60000; // 60s timeout to accommodate Render Free cold starts

export class ApiError extends Error {
  public statusCode?: number;
  public isNetworkError: boolean;
  public isTimeout: boolean;
  public userMessage: string;

  constructor(message: string, options: { statusCode?: number; isNetworkError?: boolean; isTimeout?: boolean; userMessage?: string } = {}) {
    super(message);
    this.name = 'ApiError';
    this.statusCode = options.statusCode;
    this.isNetworkError = options.isNetworkError || false;
    this.isTimeout = options.isTimeout || false;
    this.userMessage = options.userMessage || message;
  }
}

class ApiService {
  private baseUrl: string;

  constructor(baseUrl: string = API_BASE_URL) {
    this.baseUrl = baseUrl;
  }

  private async fetchJson<T>(endpoint: string, timeoutMs: number = REQUEST_TIMEOUT_MS): Promise<T> {
    const url = `${this.baseUrl}${endpoint}`;
    const controller = new AbortController();
    const timerId = setTimeout(() => controller.abort(), timeoutMs);

    try {
      const response = await fetch(url, {
        signal: controller.signal,
        headers: {
          'Accept': 'application/json',
        },
      });

      clearTimeout(timerId);

      if (!response.ok) {
        let userMessage = 'Analysis server request failed.';
        if (response.status === 400) {
          userMessage = 'Invalid parameter in analysis request.';
        } else if (response.status === 404) {
          userMessage = 'Requested spatial layer or date product not found.';
        } else if (response.status === 408 || response.status === 504) {
          userMessage = 'Analysis request timed out. Please try again.';
        } else if (response.status === 429) {
          userMessage = 'Rate limit exceeded. Please wait a moment.';
        } else if (response.status >= 500) {
          userMessage = 'Analysis server encountered an error processing data.';
        }

        throw new ApiError(`HTTP ${response.status}: ${response.statusText}`, {
          statusCode: response.status,
          userMessage,
        });
      }

      try {
        return await response.json() as T;
      } catch (jsonErr) {
        throw new ApiError('Failed to parse server response.', {
          userMessage: 'Analysis server returned an invalid response structure.',
        });
      }
    } catch (error: any) {
      clearTimeout(timerId);

      if (error instanceof ApiError) {
        throw error;
      }

      if (error.name === 'AbortError') {
        throw new ApiError('Request timed out', {
          isTimeout: true,
          userMessage: 'The analysis server took too long to respond (it may be waking up from sleep). Please wait a moment and try again.',
        });
      }

      console.warn(`Network/API error fetching from ${url}:`, error);
      throw new ApiError('Network connection failed', {
        isNetworkError: true,
        userMessage: 'The analysis server is currently waking up or temporarily unreachable. Please retry in a few seconds.',
      });
    }
  }

  // 0. Health Check
  async checkHealth(): Promise<{ status: string; service: string }> {
    return this.fetchJson<{ status: string; service: string }>('/health');
  }

  // 1. Core Metadata
  async getMetadata(): Promise<MetadataResponse> {
    return this.fetchJson<MetadataResponse>('/metadata');
  }

  // 2. Observation Dates Inventory
  async getDates(): Promise<DatesResponse> {
    return this.fetchJson<DatesResponse>('/dates');
  }

  // 3. Available Map Layers Metadata
  async getLayers(): Promise<LayersResponse> {
    return this.fetchJson<LayersResponse>('/layers');
  }

  // 4. Locked ML Model Information & Metrics
  async getModelInfo(): Promise<ModelInfoResponse> {
    return this.fetchJson<ModelInfoResponse>('/model');
  }

  // 5. Zonal Statistics
  async getZonalStats(layer: LayerType, date?: string): Promise<ZonalStatisticsResponse> {
    const query = new URLSearchParams();
    query.append('layer', layer);
    if (date) {
      query.append('date', date);
    }
    return this.fetchJson<ZonalStatisticsResponse>(`/statistics/zonal?${query.toString()}`);
  }

  // 6. Hotspot Statistics
  async getHotspotStats(date: string): Promise<HotspotStatisticsResponse> {
    return this.fetchJson<HotspotStatisticsResponse>(`/statistics/hotspot?date=${encodeURIComponent(date)}`);
  }

  // 7. Multi-Temporal Persistence Statistics
  async getPersistenceStats(): Promise<PersistenceStatisticsResponse> {
    return this.fetchJson<PersistenceStatisticsResponse>('/statistics/persistence');
  }

  // 8. Getis-Ord Gi* Spatial Cluster Statistics
  async getGiStarStats(): Promise<GiStarStatisticsResponse> {
    return this.fetchJson<GiStarStatisticsResponse>('/statistics/gi-star');
  }

  // 9. Map Tile URL Constructor
  getTileUrlTemplate(layer: LayerType, dateOrKey: string): string {
    return `${this.baseUrl}/tiles/${layer}/${dateOrKey}/{z}/{x}/{y}.png?v=3.10k`;
  }

  // 10. Real Geospatial Point Pixel Query
  async queryPoint(
    lat: number,
    lng: number,
    date?: string,
    layer?: string,
    candidate?: boolean
  ): Promise<PointQueryResponse> {
    const query = new URLSearchParams();
    query.append('lat', lat.toString());
    query.append('lng', lng.toString());
    if (date) query.append('date', date);
    if (layer) query.append('layer', layer);
    if (candidate !== undefined) query.append('candidate', candidate.toString());
    return this.fetchJson<PointQueryResponse>(`/query/point?${query.toString()}`);
  }

  // 11. MCC Ward Boundary Polygons (Phase 4)
  async getWardBoundaries(): Promise<WardsGeoJSONResponse> {
    return this.fetchJson<WardsGeoJSONResponse>('/boundaries/wards');
  }

  // 12. MCC Outer Boundary Extent (Phase 4)
  async getMCCBoundary(): Promise<MCCBoundaryResponse> {
    return this.fetchJson<MCCBoundaryResponse>('/boundaries/mcc');
  }

  // 13. Ward at Coordinates Query (Phase 4)
  async getWardAtPoint(lat: number, lng: number): Promise<WardAtPointResponse> {
    return this.fetchJson<WardAtPointResponse>(`/boundaries/ward-at-point?lat=${lat}&lng=${lng}`);
  }

  // 14. Weather Provenance and In-situ Station Metadata (Phase 6)
  async getWeatherSources(): Promise<WeatherSourcesResponse> {
    return this.fetchJson<WeatherSourcesResponse>('/weather/sources');
  }

  // 15. Temporally Matched Weather for Landsat Overpasses (Phase 6)
  async getSatelliteMatchedWeather(date?: string): Promise<SatelliteMatchedWeatherResponse> {
    const q = date ? `?date=${encodeURIComponent(date)}` : '';
    return this.fetchJson<SatelliteMatchedWeatherResponse>(`/weather/satellite-matched${q}`);
  }

  // 16. Weather Spatial Support for 65 MCC Administrative Wards (Phase 6)
  async getWardWeatherCoverage(wardNo?: string | number): Promise<WardWeatherSupportResponse> {
    const q = wardNo !== undefined ? `?ward_no=${encodeURIComponent(wardNo.toString())}` : '';
    return this.fetchJson<WardWeatherSupportResponse>(`/weather/coverage${q}`);
  }

  // 17. Daily Weather Records (Phase 6)
  async getDailyWeather(options: { date?: string; startDate?: string; endDate?: string; source?: string } = {}): Promise<any> {
    const query = new URLSearchParams();
    if (options.date) query.append('date', options.date);
    if (options.startDate) query.append('start_date', options.startDate);
    if (options.endDate) query.append('end_date', options.endDate);
    if (options.source) query.append('source', options.source);
    const qs = query.toString() ? `?${query.toString()}` : '';
    return this.fetchJson<any>(`/weather/daily${qs}`);
  }

  // 18. Historical Persistence Analysis (Phase 7)
  async getHistoricalPersistence(): Promise<HistoricalPersistenceResponse> {
    return this.fetchJson<HistoricalPersistenceResponse>('/analysis/persistence');
  }

  // 19. Historical Gi* Spatial Clustering Analysis (Phase 7)
  async getHistoricalGiStar(): Promise<HistoricalGiStarResponse> {
    return this.fetchJson<HistoricalGiStarResponse>('/analysis/gi-star');
  }

  // 20. Historical Random Forest Temporal Validation (Phase 7)
  async getHistoricalModelValidation(): Promise<HistoricalModelValidationResponse> {
    return this.fetchJson<HistoricalModelValidationResponse>('/analysis/model-validation');
  }

  // 21. Historical Land-Cover Spectral Shifts (Phase 7)
  async getHistoricalLandcoverChange(): Promise<HistoricalLandcoverChangeResponse> {
    return this.fetchJson<HistoricalLandcoverChangeResponse>('/analysis/landcover-change');
  }

  // 22. Historical Water Body Cooling Buffer Investigation (Phase 7)
  async getHistoricalWaterbodies(): Promise<HistoricalWaterbodiesResponse> {
    return this.fetchJson<HistoricalWaterbodiesResponse>('/analysis/waterbodies');
  }

  // 23. Historical Urban vs. Peri-Urban Comparison (Phase 7)
  async getHistoricalUrbanPeriurban(): Promise<HistoricalUrbanPeriurbanResponse> {
    return this.fetchJson<HistoricalUrbanPeriurbanResponse>('/analysis/urban-periurban');
  }

  // 24. Historical Ward Intermediate Summary (Phase 7 / Phase 8 Bridge)
  async getHistoricalWardIntermediate(wardNo?: number | string): Promise<HistoricalWardIntermediateResponse> {
    const q = wardNo !== undefined ? `?ward_no=${encodeURIComponent(wardNo.toString())}` : '';
    return this.fetchJson<HistoricalWardIntermediateResponse>(`/analysis/ward-intermediate${q}`);
  }

  // 25. Phase 8: MCC Ward Climate Intelligence (All 65 Ward Summaries)
  async getWardSummaries(): Promise<WardSummaryListResponse> {
    return this.fetchJson<WardSummaryListResponse>('/wards/intelligence');
  }

  // 26. Phase 8: MCC Ward Environmental Rankings
  async getWardRankings(): Promise<WardRankingsResponse> {
    return this.fetchJson<WardRankingsResponse>('/wards/rankings');
  }

  // 27. Phase 8: Full Ward Climate Intelligence Profile
  async getWardProfile(wardId: number): Promise<WardClimateIntelligenceProfile> {
    return this.fetchJson<WardClimateIntelligenceProfile>(`/wards/${wardId}/profile`);
  }

  // 28. Phase 8: Multi-Temporal Ward Timeseries
  async getWardTimeseries(wardId: number): Promise<WardTimeseriesResponse> {
    return this.fetchJson<WardTimeseriesResponse>(`/wards/${wardId}/timeseries`);
  }

  // 29. Phase 8: Evidence-Based Municipal Planning Interventions
  async getWardInterventions(wardId: number): Promise<WardInterventionsResponse> {
    return this.fetchJson<WardInterventionsResponse>(`/wards/${wardId}/interventions`);
  }

  // 30. Phase 9: Verified Temporal & Seasonal Summary (8 ref + 25 historical)
  async getTemporalSummary(): Promise<TemporalSummaryResponse> {
    return this.fetchJson<TemporalSummaryResponse>('/analysis/temporal-summary');
  }

  // 31. Phase 9: Citywide Research Summary Report
  async getCitywideReport(): Promise<CitywideReportResponse> {
    return this.fetchJson<CitywideReportResponse>('/reports/citywide');
  }

  // 32. Phase 9: CSV & Excel Export URLs
  getCsvExportUrl(dataset: string): string {
    return `${this.baseUrl}/export/csv/${encodeURIComponent(dataset)}`;
  }

  getExcelExportUrl(): string {
    return `${this.baseUrl}/export/excel`;
  }
}

export const api = new ApiService();
