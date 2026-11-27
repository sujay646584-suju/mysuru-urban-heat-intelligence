import { create } from 'zustand';
import {
  LayerType,
  ObservationDate,
  MetadataResponse,
  ModelInfoResponse,
  ZonalStatisticsResponse,
  HotspotStatisticsResponse,
  PersistenceStatisticsResponse,
  GiStarStatisticsResponse,
  PointQueryResponse,
  WardsGeoJSONResponse,
  MCCBoundaryResponse,
  WardFeatureProperties,
  ToastMessage,
  WardClimateIntelligenceProfile,
  WardTimeseriesRecord
} from '../types';
import { OBSERVATION_DATES } from '../config/constants';
import { api, ApiError } from '../services/api';

// Request sequence counter to prevent stale asynchronous race conditions
let selectedPointReqSeq = 0;

interface AppState {
  // UI State
  selectedDate: string;
  activeLayer: LayerType;
  layerOpacity: number;
  showAOIBoundary: boolean;
  showWardBoundaries: boolean;
  showMCCBoundary: boolean;
  activeTab: 'overview' | 'thermal' | 'ml' | 'environment' | 'persistence' | 'clusters' | 'methodology';
  hoveredCoordinates: { lat: number; lng: number } | null;
  selectedLocation: { lat: number; lng: number } | null;
  hoveredWard: WardFeatureProperties | null;
  isMethodologyModalOpen: boolean;
  isSidebarOpen: boolean;
  isAnalyticsOpen: boolean;

  // Toast Notification System
  toasts: ToastMessage[];

  // Backend Integration State
  backendConnected: boolean;
  isLoadingMetadata: boolean;
  isLoadingStats: boolean;
  isLoadingWards: boolean;
  apiError: string | null;

  // API Data Products
  metadata: MetadataResponse | null;
  dates: ObservationDate[];
  modelInfo: ModelInfoResponse | null;
  zonalStats: ZonalStatisticsResponse | null;
  hotspotStats: HotspotStatisticsResponse | null;
  persistenceStats: PersistenceStatisticsResponse | null;
  giStarStats: GiStarStatisticsResponse | null;
  wardGeoJSON: WardsGeoJSONResponse | null;
  mccBoundaryGeoJSON: MCCBoundaryResponse | null;

  // Point Query State (Phase 2 API → Phase 3 panel)
  selectedPointData: PointQueryResponse | null;
  isLoadingPointQuery: boolean;
  pointQueryError: string | null;

  // Phase 8: MCC Ward Climate Intelligence State
  selectedWardNo: number | null;
  selectedWardProfile: WardClimateIntelligenceProfile | null;
  selectedWardTimeseries: WardTimeseriesRecord[] | null;
  isLoadingWardProfile: boolean;
  wardProfileError: string | null;
  isWardPanelOpen: boolean;

  // UI & Toast Actions
  setSelectedDate: (date: string) => void;
  setActiveLayer: (layer: LayerType) => void;
  setLayerOpacity: (opacity: number) => void;
  setShowAOIBoundary: (show: boolean) => void;
  setShowWardBoundaries: (show: boolean) => void;
  setShowMCCBoundary: (show: boolean) => void;
  setHoveredWard: (ward: WardFeatureProperties | null) => void;
  setActiveTab: (tab: AppState['activeTab']) => void;
  setHoveredCoordinates: (coords: { lat: number; lng: number } | null) => void;
  setSelectedLocation: (coords: { lat: number; lng: number } | null) => void;
  setIsMethodologyModalOpen: (open: boolean) => void;
  setIsSidebarOpen: (open: boolean) => void;
  setIsAnalyticsOpen: (open: boolean) => void;
  toggleSidebar: () => void;
  toggleAnalytics: () => void;
  addToast: (toast: Omit<ToastMessage, 'id'>) => void;
  removeToast: (id: string) => void;
  querySelectedPoint: (coords: { lat: number; lng: number }) => Promise<void>;
  clearSelectedLocation: () => void;
  selectWard: (wardNo: number) => Promise<void>;
  closeWardPanel: () => void;

  // Integration & Recovery Actions
  fetchInitialData: () => Promise<void>;
  fetchLayerStats: () => Promise<void>;
  fetchWardBoundaries: () => Promise<void>;
  checkServerRecovery: () => Promise<void>;
}

export const useAppStore = create<AppState>((set, get) => ({
  // UI Defaults
  selectedDate: OBSERVATION_DATES[0].date,
  activeLayer: 'lst',
  layerOpacity: 0.85,
  showAOIBoundary: true,
  showWardBoundaries: true,
  showMCCBoundary: true,
  activeTab: 'overview',
  hoveredCoordinates: null,
  selectedLocation: null,
  hoveredWard: null,
  isMethodologyModalOpen: false,
  isSidebarOpen: typeof window !== 'undefined' ? window.innerWidth >= 1024 : true,
  isAnalyticsOpen: typeof window !== 'undefined' ? window.innerWidth >= 1280 : true,

  // Toast Queue
  toasts: [],

  // Backend Defaults
  backendConnected: false,
  isLoadingMetadata: false,
  isLoadingStats: false,
  isLoadingWards: false,
  apiError: null,

  metadata: null,
  dates: OBSERVATION_DATES,
  modelInfo: null,
  zonalStats: null,
  hotspotStats: null,
  persistenceStats: null,
  giStarStats: null,
  wardGeoJSON: null,
  mccBoundaryGeoJSON: null,

  // Point Query Defaults
  selectedPointData: null,
  isLoadingPointQuery: false,
  pointQueryError: null,

  // Phase 8: Ward Climate Intelligence Defaults
  selectedWardNo: null,
  selectedWardProfile: null,
  selectedWardTimeseries: null,
  isLoadingWardProfile: false,
  wardProfileError: null,
  isWardPanelOpen: false,

  // Toast Actions
  addToast: (toast) => {
    // Avoid spamming duplicate toast notifications
    const currentToasts = get().toasts;
    const isDuplicate = currentToasts.some(
      (t) => t.title === toast.title && t.message === toast.message
    );
    if (isDuplicate) return;

    const id = Math.random().toString(36).substring(2, 9);
    const newToast: ToastMessage = { id, duration: 5000, ...toast };
    set((state) => ({ toasts: [...state.toasts, newToast] }));

    if (newToast.duration && newToast.duration > 0) {
      setTimeout(() => {
        get().removeToast(id);
      }, newToast.duration);
    }
  },

  removeToast: (id) => {
    set((state) => ({ toasts: state.toasts.filter((t) => t.id !== id) }));
  },

  // Setters
  setSelectedDate: (date) => {
    set({ selectedDate: date, zonalStats: null, hotspotStats: null });
    get().fetchLayerStats();
    const loc = get().selectedLocation;
    if (loc && get().backendConnected) get().querySelectedPoint(loc);
  },
  setActiveLayer: (layer) => {
    const currentTab = get().activeTab;
    let targetTab = currentTab;

    switch (layer) {
      case 'lst':
        if (targetTab !== 'overview') {
          targetTab = 'thermal';
        }
        break;
      case 'rf_prob':
      case 'rf_class':
        targetTab = 'ml';
        break;
      case 'ndvi':
      case 'ndbi':
        targetTab = 'environment';
        break;
      case 'persistence':
        targetTab = 'persistence';
        break;
      case 'gi_star':
        targetTab = 'clusters';
        break;
    }

    set({ activeLayer: layer, activeTab: targetTab });
    get().fetchLayerStats();
    const loc = get().selectedLocation;
    if (loc && get().backendConnected) get().querySelectedPoint(loc);
  },
  setLayerOpacity: (opacity) => set({ layerOpacity: opacity }),
  setShowAOIBoundary: (show) => set({ showAOIBoundary: show }),
  setShowWardBoundaries: (show) => set({ showWardBoundaries: show }),
  setShowMCCBoundary: (show) => set({ showMCCBoundary: show }),
  setHoveredWard: (ward) => set({ hoveredWard: ward }),
  setActiveTab: (tab) => {
    if (tab === 'methodology') {
      set({ isMethodologyModalOpen: true });
      return;
    }

    const currentLayer = get().activeLayer;
    let targetLayer: LayerType = currentLayer;

    switch (tab) {
      case 'overview':
        targetLayer = 'lst';
        break;
      case 'thermal':
        targetLayer = 'lst';
        break;
      case 'ml':
        targetLayer = currentLayer === 'rf_class' ? 'rf_class' : 'rf_prob';
        break;
      case 'environment':
        targetLayer = currentLayer === 'ndbi' ? 'ndbi' : 'ndvi';
        break;
      case 'persistence':
        targetLayer = 'persistence';
        break;
      case 'clusters':
        targetLayer = 'gi_star';
        break;
    }

    set({ activeTab: tab, activeLayer: targetLayer });
    get().fetchLayerStats();
  },
  setHoveredCoordinates: (coords) => set({ hoveredCoordinates: coords }),
  setSelectedLocation: (coords) => {
    set((state) => ({
      selectedLocation: coords,
      selectedPointData: null,
      pointQueryError: null,
      isWardPanelOpen: coords ? false : state.isWardPanelOpen,
    }));
    if (coords && get().backendConnected) {
      get().querySelectedPoint(coords);
    }
  },
  setIsMethodologyModalOpen: (open) => set({ isMethodologyModalOpen: open }),
  setIsSidebarOpen: (open) => set({ isSidebarOpen: open }),
  setIsAnalyticsOpen: (open) => set({ isAnalyticsOpen: open }),
  toggleSidebar: () => set((state) => ({ isSidebarOpen: !state.isSidebarOpen })),
  toggleAnalytics: () => set((state) => ({ isAnalyticsOpen: !state.isAnalyticsOpen })),

  // Clear pinned location and all associated query state
  clearSelectedLocation: () => set({
    selectedLocation: null,
    selectedPointData: null,
    pointQueryError: null,
    isLoadingPointQuery: false,
  }),

  // Phase 8: Select an MCC Ward and load its full Climate Intelligence Profile
  selectWard: async (wardNo: number) => {
    set({
      selectedWardNo: wardNo,
      isWardPanelOpen: true,
      isLoadingWardProfile: true,
      wardProfileError: null,
      selectedWardProfile: null,
      selectedWardTimeseries: null,
      selectedLocation: null,
      selectedPointData: null,
      pointQueryError: null,
      isLoadingPointQuery: false,
    });
    try {
      const [profileRes, timeseriesRes] = await Promise.all([
        api.getWardProfile(wardNo),
        api.getWardTimeseries(wardNo).catch((e) => {
          console.warn("Failed to load ward timeseries:", e);
          return null;
        }),
      ]);
      set({
        selectedWardProfile: profileRes,
        selectedWardTimeseries: timeseriesRes?.timeseries || null,
        isLoadingWardProfile: false,
        wardProfileError: null,
      });
    } catch (err: any) {
      console.error("Failed to load ward profile:", err);
      const msg = err instanceof ApiError ? err.userMessage : `Failed to load intelligence profile for Ward ${wardNo}.`;
      set({
        isLoadingWardProfile: false,
        wardProfileError: msg,
      });
      get().addToast({
        type: 'error',
        title: 'Ward Intelligence Error',
        message: msg,
      });
    }
  },

  closeWardPanel: () => set({
    isWardPanelOpen: false,
    selectedWardNo: null,
    selectedWardProfile: null,
    selectedWardTimeseries: null,
    wardProfileError: null,
    isLoadingWardProfile: false,
  }),

  // Query the backend point-pixel API for the pinned location (Phase 2 endpoint)
  querySelectedPoint: async (coords) => {
    const mySeq = ++selectedPointReqSeq;
    const { selectedDate, activeLayer, backendConnected } = get();
    if (!backendConnected) return;

    set({ isLoadingPointQuery: true, pointQueryError: null });
    try {
      const isDateDependent = ['lst', 'ndvi', 'ndbi', 'rf_prob', 'rf_class'].includes(activeLayer);
      const dateParam = isDateDependent ? selectedDate : undefined;
      const result = await api.queryPoint(coords.lat, coords.lng, dateParam);
      if (mySeq !== selectedPointReqSeq) return; // stale response guard
      set({ selectedPointData: result, isLoadingPointQuery: false, pointQueryError: null });
    } catch (err: any) {
      if (mySeq !== selectedPointReqSeq) return;
      const msg = err instanceof ApiError ? err.userMessage : 'Point query failed. Check backend connection.';
      set({ isLoadingPointQuery: false, pointQueryError: msg, selectedPointData: null });
    }
  },

  // Fetch initial project metadata, dates, and locked model specs
  fetchInitialData: async () => {
    set({ isLoadingMetadata: true, apiError: null });
    try {
      const [metadataRes, datesRes, modelRes] = await Promise.all([
        api.getMetadata(),
        api.getDates(),
        api.getModelInfo(),
      ]);

      set({
        metadata: metadataRes,
        dates: datesRes.dates,
        modelInfo: modelRes,
        backendConnected: true,
        isLoadingMetadata: false,
        apiError: null,
      });

      // Fetch layer stats and ward boundaries after initial metadata
      await Promise.all([
        get().fetchLayerStats(),
        get().fetchWardBoundaries(),
      ]);
    } catch (err: any) {
      const userMessage = err instanceof ApiError ? err.userMessage : 'Analysis server is offline. Start the FastAPI backend to continue.';
      console.warn("Backend API unavailable. Application operating in disconnected state.", err);

      set({
        backendConnected: false,
        isLoadingMetadata: false,
        apiError: userMessage,
      });
    }
  },

  // Fetch dynamic zonal, hotspot, persistence, and Gi* statistics for selected date/layer
  fetchLayerStats: async () => {
    const { activeLayer, selectedDate, backendConnected, addToast } = get();
    if (!backendConnected) return;

    set({ isLoadingStats: true });
    try {
      const isDateDependent = ['lst', 'ndvi', 'ndbi', 'rf_prob', 'rf_class'].includes(activeLayer);
      const targetDate = isDateDependent ? selectedDate : undefined;

      const zonalPromise = api.getZonalStats(activeLayer, targetDate).catch((err) => {
        console.warn("Failed to fetch zonal stats:", err);
        return null;
      });

      let hotspotPromise = Promise.resolve(null as HotspotStatisticsResponse | null);
      if (['rf_prob', 'rf_class', 'lst'].includes(activeLayer)) {
        hotspotPromise = api.getHotspotStats(selectedDate).catch((err) => {
          console.warn("Failed to fetch hotspot stats:", err);
          return null;
        });
      }

      let persistencePromise = Promise.resolve(null as PersistenceStatisticsResponse | null);
      if (activeLayer === 'persistence' || !get().persistenceStats) {
        persistencePromise = api.getPersistenceStats().catch((err) => {
          console.warn("Failed to fetch persistence stats:", err);
          return null;
        });
      }

      let giStarPromise = Promise.resolve(null as GiStarStatisticsResponse | null);
      if (activeLayer === 'gi_star' || !get().giStarStats) {
        giStarPromise = api.getGiStarStats().catch((err) => {
          console.warn("Failed to fetch Gi* stats:", err);
          return null;
        });
      }

      const [zonalRes, hotspotRes, persistenceRes, giStarRes] = await Promise.all([
        zonalPromise,
        hotspotPromise,
        persistencePromise,
        giStarPromise,
      ]);

      set((state) => ({
        zonalStats: zonalRes,
        hotspotStats: hotspotRes,
        persistenceStats: persistenceRes || state.persistenceStats,
        giStarStats: giStarRes || state.giStarStats,
        isLoadingStats: false,
      }));
    } catch (err: any) {
      console.error("Error fetching statistics from backend:", err);
      const msg = err instanceof ApiError ? err.userMessage : "Unable to load statistics for the selected layer.";
      addToast({ type: 'error', title: 'Statistics Request Error', message: msg });
      set({ isLoadingStats: false });
    }
  },

  // Fetch MCC 65-Ward GeoJSON boundary data and dissolved outer perimeter (Phase 4)
  fetchWardBoundaries: async () => {
    const { backendConnected, wardGeoJSON, mccBoundaryGeoJSON } = get();
    if (!backendConnected) return;
    if (wardGeoJSON && mccBoundaryGeoJSON) return;

    set({ isLoadingWards: true });
    try {
      const [wardsRes, mccRes] = await Promise.all([
        wardGeoJSON ? Promise.resolve(wardGeoJSON) : api.getWardBoundaries().catch((err) => {
          console.warn("Failed to load MCC ward boundaries:", err);
          return null;
        }),
        mccBoundaryGeoJSON ? Promise.resolve(mccBoundaryGeoJSON) : api.getMCCBoundary().catch((err) => {
          console.warn("Failed to load MCC dissolved outer boundary:", err);
          return null;
        }),
      ]);

      set({
        wardGeoJSON: wardsRes || wardGeoJSON,
        mccBoundaryGeoJSON: mccRes || mccBoundaryGeoJSON,
        isLoadingWards: false,
      });
    } catch (err: any) {
      console.warn("Failed to load MCC boundaries:", err);
      set({ isLoadingWards: false });
    }
  },

  // Check if offline backend server has returned online and auto-recover
  checkServerRecovery: async () => {
    if (get().backendConnected) return;

    try {
      await api.checkHealth();
      // Server returned online! Re-fetch initial data & notify user
      await get().fetchInitialData();
      get().addToast({
        type: 'success',
        title: 'Backend Server Connected',
        message: 'Analysis server is online. Real satellite rasters and statistics connected.',
      });
    } catch (e) {
      // Still offline, will retry on next poll interval
    }
  },
}));
