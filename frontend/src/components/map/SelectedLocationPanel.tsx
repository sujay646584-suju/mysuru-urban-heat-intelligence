import React from 'react';
import { useAppStore } from '../../store/useAppStore';
import { LAYERS, OBSERVATION_DATES } from '../../config/constants';
import {
  MapPin, X, CheckCircle, AlertTriangle, Globe, Layers,
  Calendar, Loader2, ThermometerSun, Leaf, Building2,
  BrainCircuit, Activity, BarChart3, Info, CloudRain, Droplets,
} from 'lucide-react';
import { api } from '../../services/api';
import { SatelliteMatchedWeather } from '../../types';

// ─── Helpers ──────────────────────────────────────────────────────────────────

function pointInRing(lng: number, lat: number, ring: [number, number][]): boolean {
  if (!ring || ring.length < 3) return false;
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const ptI = ring[i];
    const ptJ = ring[j];
    if (!ptI || !ptJ) continue;
    const xi = ptI[0], yi = ptI[1];
    const xj = ptJ[0], yj = ptJ[1];
    if (((yi > lat) !== (yj > lat)) && (lng < ((xj - xi) * (lat - yi)) / (yj - yi + 1e-15) + xi)) {
      inside = !inside;
    }
  }
  return inside;
}

function pointInGeom(lng: number, lat: number, geom: { type: string; coordinates: any }): boolean {
  if (!geom || !geom.coordinates) return false;
  if (geom.type === 'Polygon') {
    if (!geom.coordinates[0] || !pointInRing(lng, lat, geom.coordinates[0])) return false;
    for (let h = 1; h < geom.coordinates.length; h++) {
      if (pointInRing(lng, lat, geom.coordinates[h])) return false;
    }
    return true;
  } else if (geom.type === 'MultiPolygon') {
    for (const poly of geom.coordinates || []) {
      if (poly?.[0] && pointInRing(lng, lat, poly[0])) {
        let inHole = false;
        for (let h = 1; h < poly.length; h++) {
          if (pointInRing(lng, lat, poly[h])) { inHole = true; break; }
        }
        if (!inHole) return true;
      }
    }
  }
  return false;
}

function toDMS(deg: number, isLat: boolean): string {
  const abs = Math.abs(deg);
  const d = Math.floor(abs);
  const mNotTrunc = (abs - d) * 60;
  const m = Math.floor(mNotTrunc);
  const s = Math.floor((mNotTrunc - m) * 60);
  const dir = isLat ? (deg >= 0 ? 'N' : 'S') : deg >= 0 ? 'E' : 'W';
  return `${d}° ${m}' ${s}" ${dir}`;
}

function formatValue(value: number | null | undefined, unit?: string | null): string {
  if (value === null || value === undefined) return '—';
  const v = Math.round(value * 100) / 100;
  return unit ? `${v} ${unit}` : `${v}`;
}

function lstColor(val: number): string {
  if (val >= 42) return 'text-red-400';
  if (val >= 36) return 'text-orange-400';
  if (val >= 30) return 'text-amber-400';
  return 'text-green-400';
}

function ndviColor(val: number): string {
  if (val >= 0.3) return 'text-green-400';
  if (val >= 0.1) return 'text-lime-400';
  if (val >= 0) return 'text-yellow-400';
  return 'text-red-400';
}

function ndbiColor(val: number): string {
  if (val >= 0.1) return 'text-purple-400';
  if (val >= 0) return 'text-violet-400';
  return 'text-blue-400';
}

// ─── Sub-components ───────────────────────────────────────────────────────────

interface DataRowProps {
  icon: React.ReactNode;
  label: string;
  value: React.ReactNode;
  muted?: boolean;
}

const DataRow: React.FC<DataRowProps> = ({ icon, label, value, muted }) => (
  <div className="flex items-center justify-between gap-2">
    <span className={`flex items-center gap-1.5 text-[10.5px] shrink-0 ${muted ? 'text-[#5A6A80]' : 'text-[#8291A8]'}`}>
      {icon}
      {label}
    </span>
    <span className="text-[10.5px] font-semibold text-right truncate max-w-[160px]">{value}</span>
  </div>
);

// ─── Main Component ────────────────────────────────────────────────────────────

export const SelectedLocationPanel: React.FC = () => {
  const {
    selectedLocation,
    clearSelectedLocation,
    activeLayer,
    selectedDate,
    dates,
    selectedPointData,
    isLoadingPointQuery,
    pointQueryError,
    backendConnected,
    wardGeoJSON,
    isWardPanelOpen,
  } = useAppStore();

  const lat = selectedLocation?.lat ?? null;
  const lng = selectedLocation?.lng ?? null;

  // Determine MCC ward membership from loaded KGIS ward polygons.
  // Crucial: This hook MUST run unconditionally on every render to satisfy the React Rules of Hooks.
  const selectedWard = React.useMemo(() => {
    if (lat === null || lng === null || !wardGeoJSON?.features) return null;
    for (const feat of wardGeoJSON.features) {
      const b = feat.properties?.bbox;
      if (b && (lng < b[0] || lng > b[2] || lat < b[1] || lat > b[3])) continue;
      if (pointInGeom(lng, lat, feat.geometry)) {
        return feat.properties;
      }
    }
    return null;
  }, [wardGeoJSON, lat, lng]);

  const [matchedWeather, setMatchedWeather] = React.useState<SatelliteMatchedWeather | null>(null);

  React.useEffect(() => {
    if (!selectedDate) {
      setMatchedWeather(null);
      return;
    }
    let cancelled = false;
    api.getSatelliteMatchedWeather(selectedDate)
      .then((res) => {
        if (!cancelled && res?.matched_observations?.length) {
          setMatchedWeather(res.matched_observations[0]);
        } else if (!cancelled) {
          setMatchedWeather(null);
        }
      })
      .catch(() => {
        if (!cancelled) setMatchedWeather(null);
      });
    return () => { cancelled = true; };
  }, [selectedDate]);

  if (!selectedLocation || lat === null || lng === null || isWardPanelOpen) return null;

  // Client-side bbox guard (canonical grid [76.55–76.78, 12.20–12.40])
  const isInsideAOIBbox = lat >= 12.20 && lat <= 12.40 && lng >= 76.55 && lng <= 76.78;

  // Prefer API-sourced inside_study_area if available
  const isInsideStudyArea = selectedPointData
    ? selectedPointData.inside_study_area
    : isInsideAOIBbox;

  const currentLayerObj = LAYERS.find((l) => l.id === activeLayer);
  const currentDateObj = (dates && dates.length > 0 ? dates : OBSERVATION_DATES).find((d) => d.date === selectedDate);

  const dmsStr = `${toDMS(lat, true)}, ${toDMS(lng, false)}`;

  const layers = selectedPointData?.layers ?? {};
  const lst = layers['lst'];
  const ndvi = layers['ndvi'];
  const ndbi = layers['ndbi'];
  const rfProb = layers['rf_prob'];
  const rfClass = layers['rf_class'];
  const persistence = layers['persistence'];
  const giStar = layers['gi_star'];

  // ── Render ────────────────────────────────────────────────────────────────

  return (
    <div className="absolute bottom-[88px] left-3 sm:left-4 z-[1050] w-80 max-w-[calc(100%-24px)] max-h-[calc(100%-108px)] overflow-y-auto liquid-glass-slab rounded-2xl p-3.5 shadow-floating text-xs select-none pointer-events-auto animate-in fade-in slide-in-from-bottom-2 duration-150">

      {/* ── Header ── */}
      <div className="flex items-center justify-between border-b border-white/10 pb-2 mb-2.5">
        <div className="flex items-center space-x-2">
          <div className="p-1 rounded-md bg-[#19D3C5]/15 text-[#19D3C5]">
            <MapPin className="w-3.5 h-3.5" />
          </div>
          <div>
            <h4 className="font-bold text-[#F5F7FB] text-xs">Selected Location</h4>
            <span className="text-[10px] text-[#8291A8]">Map Click Inspection</span>
          </div>
        </div>
        <button
          onClick={clearSelectedLocation}
          className="p-1 rounded-md text-[#8291A8] hover:text-[#F5F7FB] hover:bg-white/10 transition-colors cursor-pointer"
          title="Dismiss pin"
          aria-label="Dismiss pin"
        >
          <X className="w-4 h-4" />
        </button>
      </div>

      {/* ── Coordinates ── */}
      <div className="space-y-1.5 mb-2.5">
        <div className="flex items-baseline justify-between font-mono">
          <span className="text-[10px] text-[#8291A8] uppercase tracking-wider">Coordinates:</span>
          <span className="text-xs font-bold text-[#F5F7FB]">
            {lat.toFixed(5)}° N, {lng.toFixed(5)}° E
          </span>
        </div>
        <div className="flex items-center justify-between text-[10px] text-[#8291A8] font-mono">
          <span>DMS:</span>
          <span className="text-[#A8B5C9]">{dmsStr}</span>
        </div>
        <div className="flex items-center justify-between text-[10px] text-[#8291A8] font-mono">
          <span className="flex items-center space-x-1">
            <Globe className="w-3 h-3" />
            <span>Projection:</span>
          </span>
          <span className="text-[#A8B5C9]">EPSG:4326 (WGS84)</span>
        </div>
      </div>

      {/* ── Geographic Hierarchy & Administrative Domain Badge ── */}
      <div
        className={`p-2 rounded-xl border flex items-start space-x-2 mb-2.5 ${
          !isInsideStudyArea
            ? 'bg-amber-500/10 border-amber-500/30 text-amber-300'
            : selectedWard
            ? 'bg-blue-500/10 border-blue-500/30 text-blue-300'
            : 'bg-[#19D3C5]/10 border-[#19D3C5]/30 text-[#19D3C5]'
        }`}
      >
        {!isInsideStudyArea ? (
          <AlertTriangle className="w-3.5 h-3.5 shrink-0 mt-0.5 text-amber-400" />
        ) : selectedWard ? (
          <Building2 className="w-3.5 h-3.5 shrink-0 mt-0.5 text-blue-400" />
        ) : (
          <CheckCircle className="w-3.5 h-3.5 shrink-0 mt-0.5 text-[#19D3C5]" />
        )}
        <div className="text-[10.5px] leading-tight">
          <div className="font-bold">
            {!isInsideStudyArea
              ? 'Outside Study Boundary'
              : selectedWard
              ? `MCC Ward ${selectedWard.ward_no}: ${selectedWard.ward_name}`
              : 'Peri-Urban / Research Extension'}
          </div>
          <div className="text-[9.5px] text-[#A8B5C9] mt-0.5">
            {!isInsideStudyArea
              ? 'Target coordinates are outside the raster study coverage.'
              : selectedWard
              ? `Mysuru City Corporation · Ward area: ${selectedWard.area_km2} km² · KGIS ID: ${selectedWard.ward_id}`
              : 'Inside 554.5 km² satellite study domain, outside MCC municipal boundary.'}
          </div>
        </div>
      </div>

      {/* ── Active Layer / Date Context ── */}
      <div className="bg-white/[0.04] p-2 rounded-xl border border-white/10 space-y-1 text-[10.5px] mb-2.5">
        <DataRow
          icon={<Layers className="w-3 h-3 text-[#19D3C5]" />}
          label="Active Layer:"
          value={<span className="text-[#F5F7FB]">{currentLayerObj?.shortName || activeLayer}</span>}
        />
        <DataRow
          icon={<Calendar className="w-3 h-3 text-[#19D3C5]" />}
          label="Observation:"
          value={
            <span className="text-[#F5F7FB] font-mono">
              {activeLayer === 'persistence' || activeLayer === 'gi_star'
                ? '8-Date Composite'
                : `${selectedDate} (${currentDateObj?.satellite || 'Landsat'})`}
            </span>
          }
        />
      </div>

      {/* ── Pixel Values Section ── */}
      {!backendConnected ? (
        <div className="p-2 rounded-xl bg-white/[0.03] border border-white/10 text-[9.5px] text-[#8291A8]">
          <div className="flex items-center gap-1 font-semibold text-amber-400 mb-1">
            <AlertTriangle className="w-3 h-3 shrink-0" />
            Backend Offline
          </div>
          <p className="leading-relaxed">The analysis server may be waking up or temporarily unavailable. Please wait a moment and try clicking the map again.</p>
        </div>
      ) : isLoadingPointQuery ? (
        <div className="p-3 rounded-xl bg-white/[0.03] border border-white/10 flex items-center gap-2 text-[10.5px] text-[#8291A8]">
          <Loader2 className="w-4 h-4 animate-spin text-[#19D3C5] shrink-0" />
          <span>Querying satellite rasters…</span>
        </div>
      ) : pointQueryError ? (
        <div className="p-2 rounded-xl bg-amber-500/10 border border-amber-500/30 text-[10px] text-amber-300">
          <div className="flex items-center gap-1 font-semibold mb-1">
            <AlertTriangle className="w-3 h-3 shrink-0" />
            Query Error
          </div>
          <p className="leading-relaxed text-amber-200/70">{pointQueryError}</p>
        </div>
      ) : selectedPointData ? (
        <div className="bg-white/[0.04] p-2.5 rounded-xl border border-white/10 space-y-2">

          {/* LST */}
          {lst && (
            <DataRow
              icon={<ThermometerSun className="w-3 h-3 text-orange-400" />}
              label="LST:"
              value={
                lst.valid
                  ? <span className={lstColor(lst.value as number)}>{formatValue(lst.value, '°C')}</span>
                  : <span className="text-[#5A6A80]">{lst.status === 'nodata' ? 'No Data' : '—'}</span>
              }
            />
          )}

          {/* NDVI */}
          {ndvi && (
            <DataRow
              icon={<Leaf className="w-3 h-3 text-green-400" />}
              label="NDVI:"
              value={
                ndvi.valid
                  ? <span className={ndviColor(ndvi.value as number)}>{formatValue(ndvi.value)}</span>
                  : <span className="text-[#5A6A80]">{ndvi.status === 'nodata' ? 'No Data' : '—'}</span>
              }
            />
          )}

          {/* NDBI */}
          {ndbi && (
            <DataRow
              icon={<Building2 className="w-3 h-3 text-purple-400" />}
              label="NDBI:"
              value={
                ndbi.valid
                  ? <span className={ndbiColor(ndbi.value as number)}>{formatValue(ndbi.value)}</span>
                  : <span className="text-[#5A6A80]">{ndbi.status === 'nodata' ? 'No Data' : '—'}</span>
              }
            />
          )}

          {/* Divider */}
          {(rfProb || rfClass) && <div className="border-t border-white/10 my-1" />}

          {/* RF Probability */}
          {rfProb && rfProb.valid && rfProb.value !== null && (
            <div className="space-y-1">
              <DataRow
                icon={<BrainCircuit className="w-3 h-3 text-[#19D3C5]" />}
                label="RF Prob:"
                value={<span className="text-[#19D3C5]">{(rfProb.value * 100).toFixed(1)}%</span>}
              />
              {/* Probability bar */}
              <div className="w-full bg-white/10 rounded-full h-1.5 ml-4">
                <div
                  className="h-1.5 rounded-full transition-all"
                  style={{
                    width: `${Math.min(100, rfProb.value * 100).toFixed(1)}%`,
                    backgroundColor: rfProb.value >= 0.5 ? '#FF6B6B' : '#19D3C5',
                  }}
                />
              </div>
            </div>
          )}

          {/* RF Class */}
          {rfClass && (
            <DataRow
              icon={<Activity className="w-3 h-3 text-[#19D3C5]" />}
              label="RF Class:"
              value={
                rfClass.valid
                  ? (
                    <span className={rfClass.value === 1 ? 'text-red-400 font-bold' : 'text-green-400 font-bold'}>
                      {rfClass.value === 1 ? '🔴 Hotspot' : '🟢 Non-Hotspot'}
                    </span>
                  )
                  : <span className="text-[#5A6A80]">{rfClass.status === 'nodata' ? 'No Data' : '—'}</span>
              }
            />
          )}

          {/* Divider */}
          {(persistence || giStar) && <div className="border-t border-white/10 my-1" />}

          {/* Persistence */}
          {persistence && (
            <DataRow
              icon={<BarChart3 className="w-3 h-3 text-violet-400" />}
              label="Persistence:"
              value={
                persistence.valid
                  ? <span className="text-violet-300">{persistence.explanation}</span>
                  : <span className="text-[#5A6A80]">{persistence.status === 'nodata' ? 'No Data' : '—'}</span>
              }
            />
          )}

          {/* Gi* Cluster */}
          {giStar && (
            <DataRow
              icon={<Activity className="w-3 h-3 text-pink-400" />}
              label="Gi* Cluster:"
              value={
                giStar.valid
                  ? <span className="text-pink-300">{giStar.explanation}</span>
                  : <span className="text-[#5A6A80]">{giStar.status === 'nodata' ? 'No Data' : '—'}</span>
              }
            />
          )}

          {/* Pixel Metadata Footer */}
          {selectedPointData.primary_sample?.pixel_row != null && (
            <>
              <div className="border-t border-white/10 mt-1 pt-1.5 space-y-1 text-[9.5px] text-[#5A6A80] font-mono">
                <div className="flex justify-between">
                  <span>Pixel row/col:</span>
                  <span>{selectedPointData.primary_sample.pixel_row}, {selectedPointData.primary_sample.pixel_col}</span>
                </div>
                {selectedPointData.primary_sample.pixel_center_lat != null && (
                  <div className="flex justify-between">
                    <span>Pixel centre:</span>
                    <span>
                      {selectedPointData.primary_sample.pixel_center_lat?.toFixed(5)},&nbsp;
                      {selectedPointData.primary_sample.pixel_center_lng?.toFixed(5)}
                    </span>
                  </div>
                )}
                <div className="flex justify-between">
                  <span>Raster CRS:</span>
                  <span className="max-w-[160px] truncate text-right">{selectedPointData.primary_sample.raster_crs}</span>
                </div>
              </div>
            </>
          )}
        </div>
      ) : (
        /* No query yet — could be first render before querySelectedPoint fires */
        <div className="p-2 rounded-xl bg-white/[0.03] border border-white/10 text-[9.5px] text-[#8291A8] space-y-1">
          <div className="flex items-center space-x-1 font-semibold text-[#A8B5C9]">
            <Info className="w-3 h-3 text-[#19D3C5] shrink-0" />
            <span>Point Pixel Query</span>
          </div>
          <p className="leading-relaxed">
            Fetching real pixel values from satellite rasters via the geospatial API…
          </p>
        </div>
      )}

      {/* ── Concurrent Meteorological Context (Phase 6) ── */}
      {matchedWeather && (
        <div className="mt-2.5 pt-2 border-t border-white/10 space-y-1.5">
          <div className="flex items-center justify-between">
            <span className="text-[10px] uppercase font-bold tracking-wider text-[#19D3C5] flex items-center gap-1">
              <ThermometerSun className="w-3 h-3 text-[#19D3C5]" />
              Ambient Weather Context
            </span>
            <span className="text-[9px] font-mono text-[#8291A8]">ERA5-Land (IST)</span>
          </div>

          <div className="bg-white/[0.03] p-2 rounded-lg border border-white/5 space-y-1 text-[10px]">
            <div className="flex justify-between items-center">
              <span className="text-[#8291A8]">2m Ambient Air Tmax:</span>
              <span className="font-mono font-bold text-amber-300">{matchedWeather.air_tmax_celsius.toFixed(1)} °C</span>
            </div>
            {lst?.valid && lst.value != null && (
              <div className="flex justify-between items-center">
                <span className="text-[#8291A8]" title="Approximate Surface-to-Daily-Air-Temperature Contrast (Mean Landsat LST minus Daily Max Air Temp)">
                  Surface-to-Air Contrast (ΔT):
                </span>
                <span className="font-mono font-bold text-orange-400">
                  {(lst.value - matchedWeather.air_tmax_celsius) > 0 ? '+' : ''}
                  {(lst.value - matchedWeather.air_tmax_celsius).toFixed(1)} °C
                </span>
              </div>
            )}
            <div className="flex justify-between items-center">
              <span className="text-[#8291A8] flex items-center gap-1">
                <Droplets className="w-2.5 h-2.5 text-blue-400" /> Rel Humidity / Wind:
              </span>
              <span className="font-mono text-[#D1D9E6]">
                {matchedWeather.relative_humidity_pct.toFixed(0)}% | {matchedWeather.wind_speed_ms.toFixed(1)} m/s
              </span>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-[#8291A8] flex items-center gap-1">
                <CloudRain className="w-2.5 h-2.5 text-cyan-400" /> Antecedent 3-Day Rain:
              </span>
              <span className="font-mono text-[#D1D9E6]">{matchedWeather.antecedent_3d_rain_mm.toFixed(1)} mm</span>
            </div>
          </div>
          <p className="text-[8.5px] text-[#5A6A80] leading-tight italic">
            LST = radiometric skin temperature (~10:45 AM); Air T = 2 m ambient state. Contrast is an approximate comparison, not a formal rural-baseline SUHI calculation. Regional weather is shared across all wards.
          </p>
        </div>
      )}

      {/* ── Clear Pin Button ── */}
      <div className="mt-2.5 pt-2 border-t border-white/10 flex justify-end">
        <button
          onClick={clearSelectedLocation}
          className="px-3 py-1 rounded-lg liquid-glass-chip hover:border-[#19D3C5]/40 text-[11px] font-semibold text-[#F5F7FB] border border-white/15 transition-colors cursor-pointer"
        >
          Clear Pin
        </button>
      </div>
    </div>
  );
};
