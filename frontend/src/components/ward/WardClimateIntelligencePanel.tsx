import React, { useState } from 'react';
import { useAppStore } from '../../store/useAppStore';
import {
  X,
  Building2,
  ThermometerSun,
  Leaf,
  Layers,
  Flame,
  Award,
  AlertTriangle,
  Info,
  CheckCircle2,
  Droplets,
  ShieldAlert,
  Loader2,
} from 'lucide-react';

export const WardClimateIntelligencePanel: React.FC = () => {
  const {
    isWardPanelOpen,
    closeWardPanel,
    selectedWardProfile,
    selectedWardTimeseries,
    isLoadingWardProfile,
    wardProfileError,
    selectedWardNo,
  } = useAppStore();

  const [activeTab, setActiveTab] = useState<'indicators' | 'rankings' | 'timeseries' | 'interventions'>('indicators');

  // Reset active tab to 'indicators' whenever a new ward is selected
  React.useEffect(() => {
    setActiveTab('indicators');
  }, [selectedWardNo]);

  if (!isWardPanelOpen) return null;

  return (
    <div className="absolute top-3 right-3 bottom-[88px] w-[min(420px,calc(100%-24px))] z-[1060] bg-slate-900/95 backdrop-blur-md border border-slate-700/80 rounded-2xl shadow-2xl flex flex-col overflow-hidden text-slate-100 animate-in fade-in slide-in-from-right duration-300">
      {/* Panel Header */}
      <div className="p-4 bg-gradient-to-r from-slate-900 via-slate-800 to-slate-900 border-b border-slate-700/80 flex items-start justify-between">
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-blue-500/10 border border-blue-500/30 rounded-xl text-blue-400">
            <Building2 className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="px-2 py-0.5 text-xs font-semibold uppercase tracking-wider bg-blue-900/60 text-blue-300 rounded border border-blue-700/40">
                MCC Ward {selectedWardProfile?.identity.ward_no ?? selectedWardNo}
              </span>
              <span className="text-xs text-slate-400">
                KGIS ID: {selectedWardProfile?.identity.kgis_ward_id ?? '—'}
              </span>
            </div>
            <h2 className="text-base font-bold text-white mt-0.5 truncate max-w-[320px]">
              {selectedWardProfile?.identity.ward_name ?? `Ward ${selectedWardNo}`}
            </h2>
          </div>
        </div>
        <button
          onClick={closeWardPanel}
          className="p-1.5 text-slate-400 hover:text-white hover:bg-slate-800 rounded-lg transition-colors"
          title="Close ward panel"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      {/* Loading & Error States */}
      {isLoadingWardProfile && (
        <div className="flex-1 flex flex-col items-center justify-center p-8 text-center text-slate-400 gap-3">
          <Loader2 className="w-8 h-8 text-blue-400 animate-spin" />
          <p className="text-sm">Synthesizing Ward Climate Intelligence...</p>
        </div>
      )}

      {wardProfileError && (
        <div className="flex-1 flex flex-col items-center justify-center p-6 text-center text-red-400 gap-3">
          <AlertTriangle className="w-8 h-8 text-red-400" />
          <p className="text-sm font-medium">{wardProfileError}</p>
          <button
            onClick={closeWardPanel}
            className="px-4 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs rounded-lg transition"
          >
            Dismiss
          </button>
        </div>
      )}

      {/* Main Content */}
      {!isLoadingWardProfile && !wardProfileError && selectedWardProfile && (
        <>
          {/* Navigation Sub-Tabs */}
          <div className="flex border-b border-slate-800 bg-slate-950/40 px-2 pt-1">
            <button
              onClick={() => setActiveTab('indicators')}
              className={`flex-1 py-2 text-xs font-medium border-b-2 transition-colors ${
                activeTab === 'indicators'
                  ? 'border-blue-500 text-blue-400'
                  : 'border-transparent text-slate-400 hover:text-slate-200'
              }`}
            >
              Indicators
            </button>
            <button
              onClick={() => setActiveTab('rankings')}
              className={`flex-1 py-2 text-xs font-medium border-b-2 transition-colors ${
                activeTab === 'rankings'
                  ? 'border-blue-500 text-blue-400'
                  : 'border-transparent text-slate-400 hover:text-slate-200'
              }`}
            >
              MCC Rankings
            </button>
            <button
              onClick={() => setActiveTab('timeseries')}
              className={`flex-1 py-2 text-xs font-medium border-b-2 transition-colors ${
                activeTab === 'timeseries'
                  ? 'border-blue-500 text-blue-400'
                  : 'border-transparent text-slate-400 hover:text-slate-200'
              }`}
            >
              Timeseries
            </button>
            <button
              onClick={() => setActiveTab('interventions')}
              className={`flex-1 py-2 text-xs font-medium border-b-2 transition-colors ${
                activeTab === 'interventions'
                  ? 'border-emerald-500 text-emerald-400'
                  : 'border-transparent text-slate-400 hover:text-slate-200'
              }`}
            >
              Planning
            </button>
          </div>

          <div className="flex-1 overflow-y-auto p-4 space-y-4 text-xs scrollbar-thin scrollbar-thumb-slate-700">
            {/* Identity & Cadastral Overview Banner */}
            <div className="grid grid-cols-3 gap-2 bg-slate-800/60 p-2.5 rounded-xl border border-slate-700/60">
              <div>
                <span className="text-[10px] text-slate-400 uppercase font-semibold">Area</span>
                <p className="text-xs font-bold text-white mt-0.5">
                  {selectedWardProfile.identity.vector_area_km2.toFixed(3)} km²
                </p>
                <p className="text-[10px] text-slate-400">{selectedWardProfile.identity.total_pixels_30m} pixels</p>
              </div>
              <div>
                <span className="text-[10px] text-slate-400 uppercase font-semibold">Built Footprint</span>
                <p className="text-xs font-bold text-amber-300 mt-0.5">
                  {selectedWardProfile.identity.built_area_pct.toFixed(1)}%
                </p>
                <p className="text-[10px] text-slate-400">{selectedWardProfile.identity.built_area_km2.toFixed(3)} km²</p>
              </div>
              <div>
                <span className="text-[10px] text-slate-400 uppercase font-semibold">IMD Station</span>
                <p className="text-xs font-bold text-sky-300 mt-0.5">
                  {selectedWardProfile.identity.distance_to_imd_station_km.toFixed(1)} km
                </p>
                <p className="text-[10px] text-slate-400">Mysore Stn 43286</p>
              </div>
            </div>

            {/* TAB 1: ENVIRONMENTAL INDICATORS */}
            {activeTab === 'indicators' && (
              <div className="space-y-3">
                {/* 1. LST Card */}
                <div className="bg-slate-800/40 p-3 rounded-xl border border-orange-500/20 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="flex items-center gap-1.5 font-bold text-orange-400 text-xs">
                      <ThermometerSun className="w-4 h-4" /> Land Surface Temperature (LST)
                    </span>
                    <span className="text-[10px] px-2 py-0.5 bg-orange-950/60 text-orange-300 border border-orange-800/40 rounded font-semibold">
                      Rank #{selectedWardProfile.rankings.rank_mean_lst} of 65
                    </span>
                  </div>
                  <div className="grid grid-cols-4 gap-2 pt-1 text-center">
                    <div className="bg-slate-900/50 p-1.5 rounded-lg border border-slate-800">
                      <span className="text-[10px] text-slate-400">Mean</span>
                      <p className="text-sm font-extrabold text-white mt-0.5">
                        {selectedWardProfile.lst.mean_celsius.toFixed(2)}°C
                      </p>
                    </div>
                    <div className="bg-slate-900/50 p-1.5 rounded-lg border border-slate-800">
                      <span className="text-[10px] text-slate-400">Median</span>
                      <p className="text-sm font-extrabold text-white mt-0.5">
                        {selectedWardProfile.lst.median_celsius.toFixed(2)}°C
                      </p>
                    </div>
                    <div className="bg-slate-900/50 p-1.5 rounded-lg border border-slate-800">
                      <span className="text-[10px] text-slate-400">P90 Peak</span>
                      <p className="text-sm font-extrabold text-orange-300 mt-0.5">
                        {selectedWardProfile.lst.p90_celsius.toFixed(2)}°C
                      </p>
                    </div>
                    <div className="bg-slate-900/50 p-1.5 rounded-lg border border-slate-800">
                      <span className="text-[10px] text-slate-400">Range</span>
                      <p className="text-[11px] font-semibold text-slate-300 mt-1">
                        {selectedWardProfile.lst.min_celsius.toFixed(0)} - {selectedWardProfile.lst.max_celsius.toFixed(0)}°C
                      </p>
                    </div>
                  </div>
                  {/* Spatial Per-Pixel Temporal Mean Row */}
                  {selectedWardProfile.lst.spatial_per_pixel_mean && (
                    <div className="bg-slate-900/40 p-2 rounded-lg border border-slate-800/80 space-y-1">
                      <div className="flex items-center justify-between text-[10px] text-slate-400">
                        <span className="font-semibold text-slate-300">Spatial (Per-Pixel Temporal Mean)</span>
                        {selectedWardProfile.lst.observation_counts && (
                          <span>
                            {selectedWardProfile.lst.observation_counts.min_per_pixel}–
                            {selectedWardProfile.lst.observation_counts.max_per_pixel} obs/px
                          </span>
                        )}
                      </div>
                      <div className="grid grid-cols-3 gap-2 text-center text-[11px]">
                        <div>
                          <span className="text-[9px] text-slate-500 block">Spatial Mean</span>
                          <span className="font-bold text-slate-200">
                            {selectedWardProfile.lst.spatial_per_pixel_mean.mean_celsius.toFixed(2)}°C
                          </span>
                        </div>
                        <div>
                          <span className="text-[9px] text-slate-500 block">Spatial Median</span>
                          <span className="font-bold text-slate-200">
                            {selectedWardProfile.lst.spatial_per_pixel_mean.median_celsius.toFixed(2)}°C
                          </span>
                        </div>
                        <div>
                          <span className="text-[9px] text-slate-500 block">Spatial P90</span>
                          <span className="font-bold text-orange-200">
                            {selectedWardProfile.lst.spatial_per_pixel_mean.p90_celsius.toFixed(2)}°C
                          </span>
                        </div>
                      </div>
                      <p className="text-[9px] text-slate-500 leading-snug">
                        Top cards show pooled pixel-date observations ({selectedWardProfile.lst.sample_pixel_observations.toLocaleString()} obs); per-pixel observation counts vary by cloud cover.
                      </p>
                    </div>
                  )}
                  {/* Seasonal Averages */}
                  <div className="pt-1">
                    <span className="text-[10px] text-slate-400 uppercase font-semibold">Seasonal Breakdown</span>
                    <div className="grid grid-cols-4 gap-1 mt-1 text-[11px] text-center">
                      <div className="bg-slate-900/30 p-1 rounded">
                        <span className="text-[9px] text-amber-400 block">Pre-Monsoon</span>
                        <span className="font-bold text-white">
                          {selectedWardProfile.lst.seasonal_means['Pre-Monsoon']?.mean_lst_celsius?.toFixed(1) ?? '—'}°C
                        </span>
                      </div>
                      <div className="bg-slate-900/30 p-1 rounded">
                        <span className="text-[9px] text-emerald-400 block">Monsoon</span>
                        <span className="font-bold text-white">
                          {selectedWardProfile.lst.seasonal_means['Monsoon']?.mean_lst_celsius?.toFixed(1) ?? '—'}°C
                        </span>
                      </div>
                      <div className="bg-slate-900/30 p-1 rounded">
                        <span className="text-[9px] text-cyan-400 block">Post-Monsoon</span>
                        <span className="font-bold text-white">
                          {selectedWardProfile.lst.seasonal_means['Post-Monsoon']?.mean_lst_celsius?.toFixed(1) ?? '—'}°C
                        </span>
                      </div>
                      <div className="bg-slate-900/30 p-1 rounded">
                        <span className="text-[9px] text-blue-300 block">Winter</span>
                        <span className="font-bold text-white">
                          {selectedWardProfile.lst.seasonal_means['Winter']?.mean_lst_celsius?.toFixed(1) ?? '—'}°C
                        </span>
                      </div>
                    </div>
                  </div>
                </div>

                {/* 2. NDVI & NDBI Duo Card */}
                <div className="grid grid-cols-2 gap-2">
                  {/* NDVI */}
                  <div className="bg-slate-800/40 p-3 rounded-xl border border-emerald-500/20 space-y-1.5">
                    <div className="flex items-center justify-between">
                      <span className="flex items-center gap-1 font-bold text-emerald-400 text-xs">
                        <Leaf className="w-3.5 h-3.5" /> NDVI (Vegetation)
                      </span>
                    </div>
                    <div className="flex items-baseline justify-between pt-1">
                      <span className="text-sm font-extrabold text-white">
                        {selectedWardProfile.ndvi.mean.toFixed(3)}
                      </span>
                      <span className="text-[10px] text-emerald-300">
                        Low Veg: {selectedWardProfile.ndvi.low_vegetation_pct.toFixed(1)}%
                      </span>
                    </div>
                    <p className="text-[10px] text-slate-400">
                      MCC Rank: #{selectedWardProfile.rankings.rank_lowest_ndvi} (1 = least canopy)
                    </p>
                  </div>

                  {/* NDBI */}
                  <div className="bg-slate-800/40 p-3 rounded-xl border border-amber-500/20 space-y-1.5">
                    <div className="flex items-center justify-between">
                      <span className="flex items-center gap-1 font-bold text-amber-400 text-xs">
                        <Layers className="w-3.5 h-3.5" /> NDBI (Built-Up)
                      </span>
                    </div>
                    <div className="flex items-baseline justify-between pt-1">
                      <span className="text-sm font-extrabold text-white">
                        {selectedWardProfile.ndbi.mean.toFixed(3)}
                      </span>
                      <span className="text-[10px] text-amber-300">
                        Dense: {selectedWardProfile.ndbi.high_built_indicator_pct.toFixed(1)}%
                      </span>
                    </div>
                    <p className="text-[10px] text-slate-400">
                      MCC Rank: #{selectedWardProfile.rankings.rank_highest_ndbi} (1 = most impervious)
                    </p>
                  </div>
                </div>

                {/* 3. ML Hotspot & Spatial Persistence */}
                <div className="bg-slate-800/40 p-3 rounded-xl border border-red-500/20 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="flex items-center gap-1.5 font-bold text-red-400 text-xs">
                      <Flame className="w-4 h-4" /> ML Hotspot & Thermal Persistence
                    </span>
                    <span className="text-[10px] px-2 py-0.5 bg-red-950/60 text-red-300 border border-red-800/40 rounded font-semibold">
                      Persistent Rank #{selectedWardProfile.rankings.rank_persistent_hotspot_pct}
                    </span>
                  </div>
                  <div className="grid grid-cols-3 gap-2 text-center pt-1">
                    <div className="bg-slate-900/50 p-2 rounded-lg border border-slate-800">
                      <span className="text-[10px] text-slate-400">RF Hotspot %</span>
                      <p className="text-xs font-extrabold text-red-300 mt-0.5">
                        {selectedWardProfile.random_forest_hotspots.predicted_hotspot_pct_built.toFixed(1)}%
                      </p>
                      <span className="text-[9px] text-slate-500">of built area</span>
                    </div>
                    <div className="bg-slate-900/50 p-2 rounded-lg border border-slate-800">
                      <span className="text-[10px] text-slate-400">Persistent Hotspot</span>
                      <p className="text-xs font-extrabold text-red-400 mt-0.5">
                        {selectedWardProfile.persistence.persistent_pct_ward.toFixed(1)}%
                      </p>
                      <span className="text-[9px] text-slate-500">
                        {selectedWardProfile.persistence.persistent_area_km2.toFixed(3)} km²
                      </span>
                    </div>
                    <div className="bg-slate-900/50 p-2 rounded-lg border border-slate-800">
                      <span className="text-[10px] text-slate-400">Gi* 99% Hotspot</span>
                      <p className="text-xs font-extrabold text-orange-400 mt-0.5">
                        {selectedWardProfile.gi_star_clusters.hotspot_99_pct_ward.toFixed(1)}%
                      </p>
                      <span className="text-[9px] text-slate-500">of ward area</span>
                    </div>
                  </div>
                </div>

                {/* 4. Lakes & Water Bodies */}
                {selectedWardProfile.water_bodies && selectedWardProfile.water_bodies.length > 0 && (
                  <div className="bg-blue-950/30 p-2.5 rounded-xl border border-blue-500/30 space-y-1">
                    <span className="flex items-center gap-1.5 font-bold text-sky-400 text-[11px]">
                      <Droplets className="w-3.5 h-3.5" /> Proximity to Major Water Bodies
                    </span>
                    {selectedWardProfile.water_bodies.map((wb, idx) => (
                      <div key={idx} className="flex items-center justify-between text-[11px] text-slate-300 pt-0.5">
                        <span className="font-medium text-white">{wb.lake_name}</span>
                        <span className="text-slate-400">
                          {wb.relationship} ({Math.round(wb.distance_m)}m)
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            {/* TAB 2: COMPARATIVE MCC RANKINGS */}
            {activeTab === 'rankings' && (
              <div className="space-y-3">
                <div className="bg-slate-800/60 p-3 rounded-xl border border-slate-700/60">
                  <div className="flex items-center gap-2 text-xs font-bold text-white mb-2">
                    <Award className="w-4 h-4 text-amber-400" />
                    MCC Comparative Position (Out of 65 Wards)
                  </div>
                  <p className="text-[11px] text-slate-400 mb-3">
                    Rankings reflect empirical multi-temporal satellite analyses. Rank 1 indicates highest thermal stress, lowest vegetation canopy, or highest built imperviousness.
                  </p>

                  <div className="space-y-2">
                    {[
                      { label: 'Mean LST (°C)', rank: selectedWardProfile.rankings.rank_mean_lst, desc: 'Rank 1 = Highest mean surface temperature' },
                      { label: 'Median LST (°C)', rank: selectedWardProfile.rankings.rank_median_lst, desc: 'Rank 1 = Highest median temperature' },
                      { label: 'P90 Peak LST (°C)', rank: selectedWardProfile.rankings.rank_p90_lst, desc: 'Rank 1 = Highest 90th percentile temperature' },
                      { label: 'Lowest NDVI (Canopy Deficit)', rank: selectedWardProfile.rankings.rank_lowest_ndvi, desc: 'Rank 1 = Least vegetation density' },
                      { label: 'Highest NDBI (Impervious Built)', rank: selectedWardProfile.rankings.rank_highest_ndbi, desc: 'Rank 1 = Most built-up and paved' },
                      { label: 'RF Hotspot % of Built', rank: selectedWardProfile.rankings.rank_rf_hotspot_pct, desc: 'Rank 1 = Highest ML model classification rate' },
                      { label: 'Persistent Hotspot Area %', rank: selectedWardProfile.rankings.rank_persistent_hotspot_pct, desc: 'Rank 1 = Highest multi-date thermal persistence' },
                      { label: 'Getis-Ord Gi* 99% Hotspot %', rank: selectedWardProfile.rankings.rank_gi_hot99_pct, desc: 'Rank 1 = Largest spatial hotspot cluster extent' },
                    ].map((item, idx) => {
                      const isHighRisk = item.rank <= 10;
                      const isMediumRisk = item.rank > 10 && item.rank <= 30;
                      return (
                        <div key={idx} className="flex items-center justify-between p-2 rounded-lg bg-slate-900/60 border border-slate-800">
                          <div>
                            <span className="font-semibold text-slate-200 block text-[11px]">{item.label}</span>
                            <span className="text-[9px] text-slate-500">{item.desc}</span>
                          </div>
                          <div className="text-right">
                            <span
                              className={`px-2 py-0.5 rounded text-xs font-bold border ${
                                isHighRisk
                                  ? 'bg-red-950/80 text-red-300 border-red-700/60'
                                  : isMediumRisk
                                  ? 'bg-amber-950/60 text-amber-300 border-amber-700/50'
                                  : 'bg-slate-800 text-slate-300 border-slate-700'
                              }`}
                            >
                              Rank #{item.rank}
                            </span>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              </div>
            )}

            {/* TAB 3: TIMESERIES & WEATHER */}
            {activeTab === 'timeseries' && (
              <div className="space-y-3">
                <div className="bg-slate-800/40 p-2.5 rounded-xl border border-slate-700/60">
                  <span className="text-[10px] text-slate-400 block mb-1">
                    Multi-temporal Observations ({selectedWardTimeseries?.length ?? 0} dates across 2024–2026)
                  </span>
                  <div className="max-h-72 overflow-y-auto space-y-1.5 pr-1">
                    {selectedWardTimeseries?.map((obs, idx) => (
                      <div
                        key={idx}
                        className="p-2 rounded-lg bg-slate-900/60 border border-slate-800 flex items-center justify-between text-[11px]"
                      >
                        <div>
                          <div className="flex items-center gap-1.5">
                            <span className="font-bold text-white">{obs.date}</span>
                            <span className="text-[9px] px-1 py-0.2 bg-slate-800 text-slate-400 rounded">
                              {obs.sensor}
                            </span>
                            <span className="text-[9px] text-slate-400">({obs.season})</span>
                          </div>
                          <div className="text-[10px] text-slate-400 mt-0.5">
                            Valid coverage: {obs.valid_coverage_pct.toFixed(0)}% • Hotspot Area:{' '}
                            {obs.predicted_hotspot_area_km2.toFixed(3)} km²
                          </div>
                        </div>
                        <div className="text-right">
                          <span className="font-extrabold text-orange-400 text-xs">
                            {obs.mean_lst_celsius ? `${obs.mean_lst_celsius.toFixed(1)}°C` : 'Cloud/NaN'}
                          </span>
                          {obs.weather_air_tmax_celsius && (
                            <span className="text-[10px] text-sky-300 block">
                              Air: {obs.weather_air_tmax_celsius.toFixed(1)}°C
                            </span>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Weather Support Note */}
                <div className="bg-slate-900/60 p-2.5 rounded-lg border border-slate-800 text-[10px] text-slate-400 flex items-start gap-2">
                  <Info className="w-4 h-4 text-blue-400 shrink-0 mt-0.5" />
                  <span>
                    Weather values represent shared regional gridded atmospheric context (ERA5-Land & NASA POWER) at Mysuru grid cell, not independent in-situ sensors in each ward.
                  </span>
                </div>
              </div>
            )}

            {/* TAB 4: EVIDENCE-BASED PLANNING OPPORTUNITIES */}
            {activeTab === 'interventions' && (
              <div className="space-y-3">
                <div className="flex items-center gap-2 text-xs font-bold text-emerald-400">
                  <CheckCircle2 className="w-4 h-4" /> Evidence-Based Planning Opportunities
                </div>

                <div className="space-y-2.5">
                  {selectedWardProfile.planning_opportunities.map((opp, idx) => (
                    <div
                      key={idx}
                      className="bg-slate-800/50 p-3 rounded-xl border border-slate-700/80 space-y-2"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-slate-100 text-xs">{opp.action_type}</span>
                        <span className="text-[9px] px-1.5 py-0.5 bg-emerald-950/60 text-emerald-300 border border-emerald-800/40 rounded font-semibold">
                          {opp.confidence_level.split(' ')[0]} Confidence
                        </span>
                      </div>

                      <div>
                        <span className="text-[10px] text-slate-400 font-semibold block uppercase">Evidence Basis</span>
                        <p className="text-[11px] text-slate-300 mt-0.5">{opp.evidence_basis}</p>
                      </div>

                      <div>
                        <span className="text-[10px] text-slate-400 font-semibold block uppercase">Confidence &amp; Scope</span>
                        <p className="text-[10px] text-slate-300 mt-0.5">{opp.confidence_level}</p>
                      </div>

                      <div className="bg-slate-900/60 p-2 rounded-lg border border-slate-800/60 space-y-1">
                        <div>
                          <span className="text-[9px] text-sky-400 font-semibold block uppercase">Target Location</span>
                          <p className="text-[10px] text-slate-300">{opp.target_priority_location}</p>
                        </div>
                        <div className="pt-1 border-t border-slate-800">
                          <span className="text-[9px] text-amber-400 font-semibold block uppercase">Required Field Assessment</span>
                          <p className="text-[10px] text-slate-400">{opp.required_field_assessment}</p>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>

                {/* Mandatory Non-Governmental Planning Disclaimer */}
                <div className="bg-amber-950/30 p-3 rounded-xl border border-amber-600/40 text-amber-200/90 space-y-1">
                  <div className="flex items-center gap-1.5 font-bold text-amber-300 text-[11px]">
                    <ShieldAlert className="w-4 h-4 text-amber-400 shrink-0" /> Non-Governmental Planning Support Disclaimer
                  </div>
                  <p className="text-[10px] leading-relaxed text-amber-200/80">
                    {selectedWardProfile.planning_disclaimer}
                  </p>
                </div>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
};
