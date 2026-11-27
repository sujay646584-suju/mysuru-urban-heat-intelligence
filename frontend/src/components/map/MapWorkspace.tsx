import React from 'react';
import { MapContainer, TileLayer, Polygon, CircleMarker, Marker, GeoJSON, useMapEvents, useMap } from 'react-leaflet';
import L from 'leaflet';
import { useAppStore } from '../../store/useAppStore';
import { MYSURU_CENTER, MYSURU_DEFAULT_ZOOM, MYSURU_AOI_BOUNDS, LAYERS } from '../../config/constants';
import { api } from '../../services/api';
import { MapLegend } from './MapLegend';
import { MapContextOverlay } from './MapContextOverlay';
import { SelectedLocationPanel } from './SelectedLocationPanel';
import { WardClimateIntelligencePanel } from '../ward/WardClimateIntelligencePanel';
import { TimelineSlider } from '../controls/TimelineSlider';
import { Crosshair, Globe, AlertCircle, RefreshCw, Building2 } from 'lucide-react';

// Automatically invalidate Leaflet size when sidebars open/collapse, container resizes, or window/orientation changes
const MapResizer: React.FC<{ isSidebarOpen?: boolean; isAnalyticsOpen?: boolean }> = ({ isSidebarOpen, isAnalyticsOpen }) => {
  const map = useMap();

  React.useEffect(() => {
    map.invalidateSize();
    const t1 = setTimeout(() => {
      map.invalidateSize();
    }, 150);
    const t2 = setTimeout(() => {
      map.invalidateSize();
    }, 250);
    return () => {
      clearTimeout(t1);
      clearTimeout(t2);
    };
  }, [map, isSidebarOpen, isAnalyticsOpen]);

  React.useEffect(() => {
    const handleOrientation = () => {
      map.invalidateSize();
      setTimeout(() => map.invalidateSize(), 200);
    };
    window.addEventListener('orientationchange', handleOrientation);

    const container = map.getContainer();
    if (!container || typeof ResizeObserver === 'undefined') {
      const handleResize = () => map.invalidateSize();
      window.addEventListener('resize', handleResize);
      return () => {
        window.removeEventListener('resize', handleResize);
        window.removeEventListener('orientationchange', handleOrientation);
      };
    }

    let rafId: number | null = null;
    const observer = new ResizeObserver(() => {
      if (rafId) cancelAnimationFrame(rafId);
      rafId = requestAnimationFrame(() => {
        map.invalidateSize();
      });
    });

    observer.observe(container);

    return () => {
      if (rafId) cancelAnimationFrame(rafId);
      observer.disconnect();
      window.removeEventListener('orientationchange', handleOrientation);
    };
  }, [map]);

  return null;
};

// Map Event Listener Component for Hover Coordinates and Click Inspection
const MapEventHandler: React.FC = () => {
  const { setHoveredCoordinates, setSelectedLocation } = useAppStore();
  
  useMapEvents({
    mousemove(e) {
      setHoveredCoordinates({ lat: e.latlng.lat, lng: e.latlng.lng });
    },
    mouseout() {
      setHoveredCoordinates(null);
    },
    click(e) {
      if ((e.originalEvent as any)?._wardClickHandled) return;
      setSelectedLocation({ lat: e.latlng.lat, lng: e.latlng.lng });
    }
  });

  return null;
};

// Authoritative northern midpoint of the official Mysuru AOI bounding polygon [lat, lng]
const AOI_NORTH_MIDPOINT: [number, number] = [12.40, 76.665];

export interface MapWorkspaceProps {
  showTimeline?: boolean;
  showLegend?: boolean;
  isSidebarOpen?: boolean;
  className?: string;
  children?: React.ReactNode;
}

export const MapWorkspace: React.FC<MapWorkspaceProps> = ({
  showTimeline = true,
  showLegend = true,
  isSidebarOpen: isSidebarOpenProp,
  className = '',
  children
}) => {
  const {
    showAOIBoundary,
    showWardBoundaries,
    showMCCBoundary,
    wardGeoJSON,
    mccBoundaryGeoJSON,
    hoveredWard,
    setHoveredWard,
    hoveredCoordinates,
    selectedLocation,
    isWardPanelOpen,
    selectWard,
    fetchWardBoundaries,
    activeLayer,
    selectedDate,
    layerOpacity,
    backendConnected,
    apiError,
    addToast,
    fetchInitialData,
    isLoadingMetadata,
    isSidebarOpen: storeIsSidebarOpen,
    isAnalyticsOpen
  } = useAppStore();

  const [tileErrorKey, setTileErrorKey] = React.useState<string | null>(null);

  // Resolve tile date_or_key based on layer type
  const getDateOrKey = (): string => {
    if (activeLayer === 'persistence') return 'categorical';
    if (activeLayer === 'gi_star') return 'clustering';
    return selectedDate;
  };

  const dateOrKey = getDateOrKey();
  const currentLayerKey = `${activeLayer}-${dateOrKey}`;

  React.useEffect(() => {
    setTileErrorKey(null);
  }, [currentLayerKey]);

  const effectiveSidebarOpen = isSidebarOpenProp !== undefined ? isSidebarOpenProp : storeIsSidebarOpen;
  const currentLayerObj = LAYERS.find(l => l.id === activeLayer);

  // Load MCC ward boundaries and dissolved perimeter once backend is connected
  React.useEffect(() => {
    if (backendConnected && (!wardGeoJSON || !mccBoundaryGeoJSON)) {
      fetchWardBoundaries();
    }
  }, [backendConnected, wardGeoJSON, mccBoundaryGeoJSON, fetchWardBoundaries]);

  const handleTileError = () => {
    setTileErrorKey(currentLayerKey);
    // Non-blocking toast notification on tile loading error without crashing map
    addToast({
      type: 'warning',
      title: 'Satellite Layer Notice',
      message: `No raster data available for ${currentLayerObj?.shortName || activeLayer} on ${dateOrKey}.`,
      duration: 4000,
    });
  };
  const tileUrlTemplate = api.getTileUrlTemplate(activeLayer, dateOrKey);

  const cartoApiKey = import.meta.env.VITE_CARTO_API_KEY;
  // If a CARTO API key is provided, use CARTO Voyager; otherwise fall back to clean, unwatermarked OpenStreetMap tiles for development
  const basemapUrl = cartoApiKey
    ? `https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png?key=${cartoApiKey}&api_key=${cartoApiKey}`
    : 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';

  const basemapAttribution = cartoApiKey
    ? '&copy; <a href="https://carto.com/">CARTO</a> &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    : '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';

  // Restrained study area identifier badge associated with northern AOI boundary
  const aoiLabelIcon = React.useMemo(() => {
    return L.divIcon({
      className: 'aoi-study-area-label',
      html: `
        <div style="
          transform: translate(-50%, -100%);
          margin-top: -6px;
          display: inline-flex;
          align-items: center;
          gap: 6px;
          background: rgba(8, 13, 24, 0.92);
          border: 1px solid rgba(25, 211, 197, 0.65);
          padding: 3px 8px;
          border-radius: 6px;
          box-shadow: 0 2px 8px rgba(0, 0, 0, 0.5);
          white-space: nowrap;
          pointer-events: none;
          user-select: none;
        ">
          <span style="width: 5px; height: 5px; border-radius: 50%; background-color: #19D3C5; display: inline-block;"></span>
          <span style="color: #F5F7FB; font-size: 10px; font-weight: 700; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; letter-spacing: 0.05em; text-transform: uppercase;">
            Mysuru Study Area Boundary
          </span>
          <span style="color: #8291A8; font-size: 9.5px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace;">
            (135.25 km² Valid Analysis Domain)
          </span>
        </div>
      `,
      iconSize: [0, 0],
      iconAnchor: [0, 0],
    });
  }, []);

  return (
    <main className={`relative flex-1 h-full w-full bg-[#030611] rounded-2xl overflow-hidden border border-white/15 shadow-2xl select-none ${className}`}>
      <MapContainer
        center={MYSURU_CENTER}
        zoom={MYSURU_DEFAULT_ZOOM}
        className="h-full w-full rounded-2xl overflow-hidden"
        zoomControl={true}
      >
        {/* Base Map: Authenticated CARTO Voyager or Clean OpenStreetMap Fallback */}
        <TileLayer
          url={basemapUrl}
          attribution={basemapAttribution}
          maxZoom={18}
        />

        {/* Dynamic FastAPI GeoTIFF Web Mercator Tile Layer */}
        {backendConnected && (
          <TileLayer
            key={`${activeLayer}-${dateOrKey}-${layerOpacity}`}
            url={tileUrlTemplate}
            opacity={layerOpacity}
            maxZoom={18}
            tileSize={256}
            eventHandlers={{
              tileerror: handleTileError,
            }}
          />
        )}

        {/* Mysuru AOI Polygon Boundary with high-contrast dual-stroke casing */}
        {showAOIBoundary && (
          <>
            {/* Dark background casing stroke (provides high contrast over both light basemaps & bright/saturated rasters) */}
            <Polygon
              positions={MYSURU_AOI_BOUNDS}
              pathOptions={{
                color: '#080D18',
                weight: 4.5,
                opacity: 0.8,
                dashArray: '6, 8',
                fillColor: 'transparent',
                fillOpacity: 0,
                interactive: false,
              }}
            />
            {/* Primary high-visibility cyan/teal dashed boundary */}
            <Polygon
              positions={MYSURU_AOI_BOUNDS}
              pathOptions={{
                color: '#19D3C5',
                weight: 2,
                dashArray: '6, 8',
                fillColor: '#19D3C5',
                fillOpacity: 0.035,
                interactive: false,
              }}
            />
            {/* Restrained Study Area Label pinned along northern AOI boundary */}
            <Marker
              position={AOI_NORTH_MIDPOINT}
              icon={aoiLabelIcon}
              interactive={false}
            />
          </>
        )}

        {/* MCC Actual Dissolved Outer Municipal Perimeter (Solid Sky Blue, Irregular Multi-vertex Polygon) */}
        {showMCCBoundary && mccBoundaryGeoJSON && (
          <GeoJSON
            key="mcc-dissolved-perimeter"
            data={mccBoundaryGeoJSON as any}
            style={{
              color: '#38BDF8',
              weight: 2.5,
              opacity: 0.85,
              fillColor: '#38BDF8',
              fillOpacity: 0.02,
              interactive: false,
            }}
          />
        )}

        {/* MCC 65-Ward Polygons with Hover Inspection and Click Selection */}
        {showWardBoundaries && wardGeoJSON && (
          <GeoJSON
            key={`mcc-wards-${wardGeoJSON.ward_count}`}
            data={wardGeoJSON as any}
            style={(feature) => {
              const isHovered = hoveredWard && hoveredWard.ward_no === feature?.properties?.ward_no;
              return {
                color: isHovered ? '#F59E0B' : '#60A5FA',
                weight: isHovered ? 2.5 : 1.2,
                opacity: isHovered ? 1.0 : 0.65,
                fillColor: isHovered ? '#F59E0B' : '#3B82F6',
                fillOpacity: isHovered ? 0.20 : 0.04,
              };
            }}
            onEachFeature={(feature, layer) => {
              layer.on({
                mouseover: () => {
                  if (feature?.properties) {
                    setHoveredWard(feature.properties);
                  }
                },
                mouseout: () => {
                  setHoveredWard(null);
                },
                click: (e: any) => {
                  L.DomEvent.stopPropagation(e);
                  if (e?.originalEvent) {
                    (e.originalEvent as any)._wardClickHandled = true;
                    L.DomEvent.stopPropagation(e.originalEvent);
                  }
                  if (feature?.properties?.ward_no !== undefined) {
                    selectWard(Number(feature.properties.ward_no));
                  }
                },
              });
            }}
          />
        )}

        {/* Click-Selected Location Target Pin */}
        {selectedLocation && (
          <>
            <CircleMarker
              center={[selectedLocation.lat, selectedLocation.lng]}
              radius={6}
              pathOptions={{
                color: '#19D3C5',
                fillColor: '#19D3C5',
                fillOpacity: 1,
                weight: 2,
              }}
            />
            <CircleMarker
              center={[selectedLocation.lat, selectedLocation.lng]}
              radius={16}
              pathOptions={{
                color: '#19D3C5',
                fillColor: '#19D3C5',
                fillOpacity: 0.18,
                weight: 1.5,
                dashArray: '3, 4',
              }}
            />
          </>
        )}

        <MapEventHandler />
        <MapResizer isSidebarOpen={effectiveSidebarOpen} isAnalyticsOpen={isAnalyticsOpen} />
      </MapContainer>

      {/* Top-Left Hover Coordinates & Map Telemetry Badge */}
      {/* Offset left-14 to clear Leaflet zoom controls (+ / -) and hide on narrow viewports */}
      <div
        className={`absolute left-14 z-[1000] pointer-events-none hidden lg:flex flex-col space-y-1.5 transition-all duration-200 ${
          effectiveSidebarOpen ? 'top-3' : 'top-14'
        }`}
      >
        <div className="liquid-glass-chip px-3 py-1.5 rounded-xl shadow-card flex items-center space-x-2 text-xs">
          <Crosshair className="w-3.5 h-3.5 text-[#19D3C5]" />
          <span className="text-[#8291A8] font-medium">Cursor:</span>
          {hoveredCoordinates ? (
            <span className="font-mono text-[#F5F7FB] font-bold">
              {hoveredCoordinates.lat.toFixed(5)}°N, {hoveredCoordinates.lng.toFixed(5)}°E
            </span>
          ) : (
            <span className="text-[#8291A8] italic">Hover map for coordinates</span>
          )}
        </div>

        <div className="liquid-glass-chip px-3 py-1 rounded-xl shadow-card flex items-center space-x-2 text-[11px] font-mono text-[#A8B5C9]">
          <Globe className="w-3 h-3 text-[#8291A8]" />
          <span>CRS: <strong className="text-[#F5F7FB] font-bold">EPSG:4326 (WGS84)</strong></span>
          <span className="text-[#5A6A80]">|</span>
          <span className="text-[#8291A8]">UTM: EPSG:32643</span>
        </div>

        {/* Ward Hover Inspection Badge (Phase 4) */}
        {hoveredWard && (
          <div className="liquid-glass-chip px-3 py-1.5 rounded-xl shadow-card flex items-center space-x-2 text-xs border border-blue-400/40 pointer-events-none animate-in fade-in duration-100">
            <Building2 className="w-3.5 h-3.5 text-blue-400 shrink-0" />
            <div className="flex flex-col">
              <span className="font-bold text-[#F5F7FB]">
                Ward {hoveredWard.ward_no}: {hoveredWard.ward_name}
              </span>
              <span className="text-[10px] text-[#A8B5C9] font-mono">
                Area: {hoveredWard.area_km2} km² · KGIS ID: {hoveredWard.ward_id} · MCC Municipal
              </span>
            </div>
          </div>
        )}
      </div>

      {/* On-Map Context & Layer Intelligence Overlay (Top-Right) */}
      <MapContextOverlay />

      {/* Selected Location Information Panel (Bottom-Left) */}
      <SelectedLocationPanel />

      {/* Ward Climate Intelligence Dashboard Panel (Phase 8) */}
      <WardClimateIntelligencePanel />

      {/* API Error Banner with Retry Action if connection fails */}
      {apiError && !backendConnected && (
        <div className="absolute top-14 right-3 z-[1000] max-w-sm pointer-events-auto">
          <div className="liquid-glass-slab border-amber-500/40 text-[#F5F7FB] p-3.5 rounded-xl shadow-card text-xs space-y-2">
            <div className="flex items-center justify-between gap-2">
              <span className="font-bold text-amber-400 flex items-center space-x-1.5">
                <AlertCircle className="w-3.5 h-3.5 shrink-0" />
                <span>Backend Analysis Server Offline</span>
              </span>
              <button
                onClick={() => fetchInitialData()}
                disabled={isLoadingMetadata}
                className="flex items-center space-x-1 text-[10.5px] font-semibold text-[#19D3C5] hover:text-[#39E4D5] liquid-glass-chip px-2.5 py-1 rounded-lg border-white/15 hover:border-[#19D3C5]/40 transition-colors disabled:opacity-50 cursor-pointer shadow-2xs"
                title="Retry backend connection"
                aria-label="Retry backend connection"
              >
                <RefreshCw className={`w-3 h-3 ${isLoadingMetadata ? 'animate-spin' : ''}`} />
                <span>{isLoadingMetadata ? 'Connecting...' : 'Retry'}</span>
              </button>
            </div>
            <p className="text-[11px] leading-tight text-[#8291A8]">{apiError}</p>
          </div>
        </div>
      )}

      {/* Custom Page Children Overlays */}
      {children}

      {/* Missing Raster Banner for unavailable date/layer combinations */}
      {tileErrorKey === currentLayerKey && (
        <div className="absolute top-14 left-1/2 -translate-x-1/2 z-[1010] pointer-events-none">
          <div className="liquid-glass-slab border border-amber-500/40 text-amber-200 px-3 py-1.5 rounded-xl shadow-card text-xs flex items-center gap-2">
            <AlertCircle className="w-3.5 h-3.5 text-amber-400 shrink-0" />
            <span>No raster data available for {currentLayerObj?.shortName || activeLayer} ({dateOrKey}).</span>
          </div>
        </div>
      )}

      {/* Floating Timeline Control at Bottom Center (Lifted to ensure Leaflet attribution remains visible) */}
      {showTimeline && (
        <div className="absolute bottom-5 sm:bottom-6 left-1/2 -translate-x-1/2 z-[1000] max-w-[calc(100%-24px)] pointer-events-auto">
          <TimelineSlider />
        </div>
      )}

      {/* Floating Map Legend (Stacked above Timeline so it never collides with Timeline or Ward Panel) */}
      {showLegend && (
        <div
          className={`absolute z-[1000] transition-all duration-150 ${
            showTimeline ? 'bottom-[88px]' : 'bottom-7 sm:bottom-8'
          } ${isWardPanelOpen ? 'left-3 sm:left-4' : 'right-3 sm:right-4'}`}
        >
          <MapLegend />
        </div>
      )}
    </main>
  );
};
