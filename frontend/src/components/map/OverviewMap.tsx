import React from 'react';
import { MapContainer, TileLayer, Polygon, useMapEvents, useMap } from 'react-leaflet';
import { MYSURU_CENTER, MYSURU_AOI_BOUNDS } from '../../config/constants';
import { Crosshair, Globe } from 'lucide-react';

const OverviewMapResizer: React.FC = () => {
  const map = useMap();
  React.useEffect(() => {
    const timer = setTimeout(() => {
      map.invalidateSize();
    }, 100);
    return () => clearTimeout(timer);
  }, [map]);
  return null;
};

const OverviewMapEventHandler: React.FC<{ onHover: (coords: { lat: number; lng: number } | null) => void }> = ({ onHover }) => {
  useMapEvents({
    mousemove(e) {
      onHover({ lat: e.latlng.lat, lng: e.latlng.lng });
    },
    mouseout() {
      onHover(null);
    }
  });
  return null;
};

export const OverviewMap: React.FC = () => {
  const [coords, setCoords] = React.useState<{ lat: number; lng: number } | null>(null);

  const cartoApiKey = import.meta.env.VITE_CARTO_API_KEY;
  // If a CARTO API key is provided, use CARTO Voyager; otherwise fall back to clean, unwatermarked OpenStreetMap tiles for development
  const basemapUrl = cartoApiKey
    ? `https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png?key=${cartoApiKey}&api_key=${cartoApiKey}`
    : 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';

  const basemapAttribution = cartoApiKey
    ? '&copy; <a href="https://carto.com/">CARTO</a> &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    : '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';

  return (
    <div className="relative w-full h-[420px] sm:h-[480px] rounded-2xl overflow-hidden border border-white/12 shadow-card bg-[#030611] select-none">
      <MapContainer
        center={MYSURU_CENTER}
        zoom={11}
        style={{ height: '100%', width: '100%' }}
        className="h-full w-full"
        zoomControl={true}
      >
        <OverviewMapResizer />
        {/* Base Map: Authenticated CARTO Voyager or Clean OpenStreetMap Fallback */}
        <TileLayer
          url={basemapUrl}
          attribution={basemapAttribution}
          maxZoom={18}
        />

        {/* Mysuru AOI Polygon Boundary with high-contrast dual-stroke casing */}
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

        <OverviewMapEventHandler onHover={setCoords} />
      </MapContainer>

      {/* Floating Coordinate & CRS Badges */}
      <div className="absolute top-3 left-3 z-[1000] pointer-events-none flex flex-col space-y-1.5">
        <div className="liquid-glass-chip px-2.5 py-1 rounded-xl shadow-xs flex items-center space-x-1.5 text-xs text-[#A8B5C9]">
          <Crosshair className="w-3.5 h-3.5 text-[#19D3C5]" />
          <span className="text-[#8291A8] font-medium">Cursor:</span>
          {coords ? (
            <span className="font-mono text-[#F5F7FB] font-bold">
              {coords.lat.toFixed(4)}°N, {coords.lng.toFixed(4)}°E
            </span>
          ) : (
            <span className="text-[#8291A8] italic text-[11px]">Hover map</span>
          )}
        </div>

        <div className="liquid-glass-chip px-2.5 py-0.5 rounded-xl shadow-xs flex items-center space-x-1 text-[10.5px] font-mono text-[#A8B5C9]">
          <Globe className="w-3 h-3 text-[#8291A8]" />
          <span>CRS: <strong className="text-[#F5F7FB]">EPSG:32643</strong></span>
        </div>
      </div>

      {/* Study Area Identifier Pill */}
      <div className="absolute bottom-3 left-3 z-[1000] pointer-events-none">
        <div className="bg-[#080D18]/90 border border-[#26354A] text-[#19D3C5] backdrop-blur-md px-3 py-1 rounded-xl shadow-xs text-xs font-medium">
          Mysuru AOI: <strong className="text-[#F5F7FB] font-bold">461.50 km²</strong> Extent (135.25 km² Valid Domain)
        </div>
      </div>
    </div>
  );
};
