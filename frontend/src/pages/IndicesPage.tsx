import React, { useEffect, useState } from 'react';
import { useAppStore } from '../store/useAppStore';
import { MapWorkspace } from '../components/map/MapWorkspace';
import { MapDisplayControls } from '../components/controls/MapDisplayControls';
import { StatCard } from '../components/common/StatCard';
import { OBSERVATION_DATES } from '../config/constants';
import {
  Trees,
  Building2,
  Calendar,
  Layers,
  Activity,
  Sliders,
  ChevronLeft,
  ChevronRight,
  X,
  Info,
  AlertCircle,
  Binary
} from 'lucide-react';

export const IndicesPage: React.FC = () => {
  const {
    activeLayer,
    setActiveLayer,
    selectedDate,
    setSelectedDate,
    zonalStats,
    isLoadingStats,
    backendConnected
  } = useAppStore();

  // Desktop defaults to open (>=768px), mobile defaults to closed (<768px)
  const [isSidebarOpen, setIsSidebarOpen] = useState(() => {
    if (typeof window !== 'undefined') {
      return window.innerWidth >= 768;
    }
    return true;
  });

  // Default to ndvi if activeLayer is not an environmental index
  useEffect(() => {
    if (activeLayer !== 'ndvi' && activeLayer !== 'ndbi') {
      setActiveLayer('ndvi');
    }
  }, [activeLayer, setActiveLayer]);

  const isNdvi = activeLayer === 'ndvi';
  const currentIndex = OBSERVATION_DATES.findIndex((d) => d.date === selectedDate);
  const currentDateObj = OBSERVATION_DATES[currentIndex] || OBSERVATION_DATES[0];

  const handlePrevDate = () => {
    if (currentIndex > 0) {
      setSelectedDate(OBSERVATION_DATES[currentIndex - 1].date);
    }
  };

  const handleNextDate = () => {
    if (currentIndex < OBSERVATION_DATES.length - 1) {
      setSelectedDate(OBSERVATION_DATES[currentIndex + 1].date);
    }
  };

  return (
    <div className="flex h-full w-full p-2.5 sm:p-3.5 gap-2.5 sm:gap-3.5 overflow-hidden relative z-10">
      {/* Mobile Drawer Backdrop */}
      {isSidebarOpen && (
        <div
          onClick={() => setIsSidebarOpen(false)}
          className="fixed inset-0 bg-[#030611]/80 backdrop-blur-md z-[1150] md:hidden cursor-pointer"
          aria-hidden="true"
        />
      )}

      {/* Floating Toggle Controls (Top-Left over Map) */}
      {!isSidebarOpen && (
        <div className="absolute top-6 left-6 z-[1100] flex items-center space-x-2 pointer-events-auto">
          <button
            onClick={() => setIsSidebarOpen(true)}
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-xl liquid-glass-chip shadow-card text-xs font-semibold text-[#F5F7FB] hover:text-[#19D3C5] focus-visible:ring-2 focus-visible:ring-[#19D3C5] focus-visible:outline-hidden transition-colors cursor-pointer"
            title="Open Environmental Indices Controls"
            aria-label="Open Environmental Indices Controls"
            aria-expanded={isSidebarOpen}
          >
            <Sliders className="w-3.5 h-3.5 text-[#19D3C5]" />
            <span>Index Controls</span>
          </button>
        </div>
      )}

      {/* COMPACT ENVIRONMENTAL INDICES SIDEBAR (Floating Liquid-Glass Console) */}
      <aside
        className={`liquid-glass-slab rounded-2xl border border-white/15 shadow-2xl flex flex-col h-full shrink-0 select-none transition-transform duration-200 overflow-hidden
          fixed md:relative inset-y-2.5 sm:inset-y-3.5 left-2.5 sm:left-3.5 md:left-0 md:inset-y-0 w-[310px] max-w-[85vw] lg:w-[325px] z-[1200] md:z-20
          ${isSidebarOpen ? 'translate-x-0 pointer-events-auto' : '-translate-x-full md:hidden md:w-0 pointer-events-none'}
        `}
      >
        {/* Header */}
        <div className="p-3.5 border-b border-white/10 flex items-center justify-between bg-white/[0.02] shrink-0">
          <div className="flex items-center space-x-2">
            <div className={`p-1.5 rounded-lg liquid-glass-chip border border-white/15 shadow-[0_0_10px_rgba(16,185,129,0.2)] ${isNdvi ? 'text-emerald-400' : 'text-amber-400'}`}>
              {isNdvi ? <Trees className="w-4 h-4" /> : <Building2 className="w-4 h-4" />}
            </div>
            <div>
              <h1 className="text-xs font-bold text-[#F5F7FB] uppercase tracking-wider leading-snug">
                Environmental Indices
              </h1>
              <p className="text-[10px] text-[#8291A8] font-medium leading-tight">
                Landsat-8/9 OLI Spectral Predictors
              </p>
            </div>
          </div>
          <button
            onClick={() => setIsSidebarOpen(false)}
            className="p-1.5 rounded-lg text-[#8291A8] hover:text-[#F5F7FB] hover:bg-white/10 focus-visible:ring-2 focus-visible:ring-[#19D3C5] focus-visible:outline-hidden transition-colors cursor-pointer"
            title="Collapse sidebar"
            aria-label="Collapse sidebar"
            aria-expanded={isSidebarOpen}
          >
            <ChevronLeft className="w-4 h-4 hidden md:block" />
            <X className="w-4 h-4 md:hidden" />
          </button>
        </div>

        {/* Scrollable Body */}
        <div className="flex-1 overflow-y-auto p-3.5 space-y-4 min-h-0">
          {/* Index Switcher Tabs */}
          <div className="space-y-1.5">
            <div className="text-[11px] font-bold uppercase tracking-wider text-[#8291A8] px-1">
              Select Spectral Index
            </div>
            <div className="grid grid-cols-2 gap-1.5 p-1 liquid-glass-subtle rounded-xl">
              <button
                onClick={() => setActiveLayer('ndvi')}
                className={`flex items-center justify-center space-x-1.5 py-2 px-2 rounded-lg text-xs font-semibold focus-visible:ring-2 focus-visible:ring-[#19D3C5] focus-visible:outline-hidden transition-all cursor-pointer ${
                  isNdvi
                    ? 'bg-white/[0.14] text-[#F5F7FB] shadow-xs border border-white/20'
                    : 'text-[#8291A8] hover:text-[#F5F7FB]'
                }`}
                aria-pressed={isNdvi}
              >
                <Trees className="w-3.5 h-3.5 text-emerald-400" />
                <span>NDVI (Vegetation)</span>
              </button>

              <button
                onClick={() => setActiveLayer('ndbi')}
                className={`flex items-center justify-center space-x-1.5 py-2 px-2 rounded-lg text-xs font-semibold focus-visible:ring-2 focus-visible:ring-[#19D3C5] focus-visible:outline-hidden transition-all cursor-pointer ${
                  !isNdvi
                    ? 'bg-white/[0.14] text-[#F5F7FB] shadow-xs border border-white/20'
                    : 'text-[#8291A8] hover:text-[#F5F7FB]'
                }`}
                aria-pressed={!isNdvi}
              >
                <Building2 className="w-3.5 h-3.5 text-amber-400" />
                <span>NDBI (Built-up)</span>
              </button>
            </div>
          </div>

          {/* Integrated Legend Card */}
          <div className="liquid-glass-subtle p-3 rounded-xl space-y-2 shadow-2xs">
            <div className="flex items-center justify-between text-xs">
              <span className="text-[11px] font-bold uppercase tracking-wider text-[#F5F7FB]">
                {isNdvi ? 'NDVI Vegetation Legend' : 'NDBI Built-Up Legend'}
              </span>
              <span className="text-[10px] font-mono text-[#8291A8]">
                {isNdvi ? '[-0.2, +0.8]' : '[-0.4, +0.6]'}
              </span>
            </div>

            {isNdvi ? (
              <div className="space-y-1.5 pt-1">
                <div className="h-3 rounded-md w-full bg-gradient-to-r from-amber-900 via-emerald-600 to-emerald-400 border border-white/15" />
                <div className="flex justify-between text-[10px] font-mono text-[#A8B5C9]">
                  <span>-0.2 (Non-Veg)</span>
                  <span className="text-emerald-400">+0.3</span>
                  <span>+0.8 (Canopy)</span>
                </div>
              </div>
            ) : (
              <div className="space-y-1.5 pt-1">
                <div className="h-3 rounded-md w-full bg-gradient-to-r from-slate-900 via-amber-700 to-amber-500 border border-white/15" />
                <div className="flex justify-between text-[10px] font-mono text-[#A8B5C9]">
                  <span>-0.4 (Pervious)</span>
                  <span className="text-amber-400">0.0</span>
                  <span>+0.6 (Built)</span>
                </div>
              </div>
            )}
          </div>

            {/* Active Context Banner with Observation Stepper */}
            <div className="liquid-glass-subtle p-3 rounded-xl space-y-2.5 shadow-2xs">
              <div className="flex items-center justify-between text-xs">
                <span className="text-[11px] font-bold uppercase tracking-wider text-[#F5F7FB] flex items-center space-x-1.5">
                  <Calendar className="w-3.5 h-3.5 text-[#19D3C5]" />
                  <span>Observation Date</span>
                </span>
                <span className="text-[10px] font-mono text-[#19D3C5] px-1.5 py-0.5 rounded bg-white/[0.08] border border-white/15">
                  {currentDateObj?.satellite || 'Landsat'}
                </span>
              </div>

              {/* Stepper + Dropdown */}
              <div className="flex items-center space-x-1.5">
                <button
                  onClick={handlePrevDate}
                  disabled={currentIndex <= 0}
                  className="p-1.5 rounded-lg liquid-glass-chip text-[#8291A8] hover:text-[#F5F7FB] disabled:opacity-30 disabled:cursor-not-allowed transition-colors cursor-pointer"
                  title="Previous observation"
                  aria-label="Previous observation"
                >
                  <ChevronLeft className="w-3.5 h-3.5" />
                </button>

                <select
                  value={selectedDate}
                  onChange={(e) => setSelectedDate(e.target.value)}
                  className="flex-1 bg-white/[0.06] border border-white/15 rounded-lg px-2.5 py-1.5 text-xs font-mono font-semibold text-[#F5F7FB] focus:outline-none focus:ring-1 focus:ring-[#19D3C5] cursor-pointer shadow-2xs"
                  aria-label="Select observation date"
                >
                  {OBSERVATION_DATES.map((d) => (
                    <option key={d.date} value={d.date} className="bg-[#030611] text-[#F5F7FB]">
                      {d.date} • {d.satellite}
                    </option>
                  ))}
                </select>

                <button
                  onClick={handleNextDate}
                  disabled={currentIndex >= OBSERVATION_DATES.length - 1}
                  className="p-1.5 rounded-lg liquid-glass-chip text-[#8291A8] hover:text-[#F5F7FB] disabled:opacity-30 disabled:cursor-not-allowed transition-colors cursor-pointer"
                  title="Next observation"
                  aria-label="Next observation"
                >
                  <ChevronRight className="w-3.5 h-3.5" />
                </button>
              </div>

              <div className="pt-2 border-t border-white/10 flex items-center justify-between text-[10.5px]">
                <span className="text-[#8291A8]">Index Domain:</span>
                <span className="font-mono font-bold text-[#19D3C5]">
                  {isNdvi ? 'NDVI Range [-0.20, +0.80]' : 'NDBI Range [-0.40, +0.60]'}
                </span>
              </div>
            </div>

            {/* Zonal Statistics for Active Index */}
            <div className="space-y-1.5">
              <div className="text-[11px] font-bold uppercase tracking-wider text-[#8291A8] px-1 flex items-center justify-between">
                <span>Zonal Index Statistics</span>
                <span className="font-mono text-[10px] text-[#19D3C5]">Built Domain</span>
              </div>
              <div className="grid grid-cols-2 gap-2">
                <StatCard
                  title={isNdvi ? "Mean NDVI" : "Mean NDBI"}
                  value={isLoadingStats ? "—" : zonalStats?.mean != null ? zonalStats.mean.toFixed(3) : (backendConnected ? "No Data" : (isNdvi ? "0.268" : "0.042"))}
                  subtitle={zonalStats?.mean == null && backendConnected && !isLoadingStats ? `0 valid pixels (${selectedDate})` : (isNdvi ? "Average vegetation canopy" : "Average impervious density")}
                  icon={isNdvi ? Trees : Building2}
                  accentColor={isNdvi ? "#10b981" : "#d97706"}
                  isLoading={isLoadingStats}
                  isError={!backendConnected && !zonalStats}
                />

                <StatCard
                  title="Peak Index"
                  value={isLoadingStats ? "—" : zonalStats?.max != null ? zonalStats.max.toFixed(3) : (backendConnected ? "No Data" : (isNdvi ? "0.742" : "0.485"))}
                  subtitle={zonalStats?.max == null && backendConnected && !isLoadingStats ? "Unavailable" : (isNdvi ? "Maximum dense vegetation" : "Highest built density")}
                  icon={Activity}
                  accentColor={isNdvi ? "#059669" : "#b45309"}
                  isLoading={isLoadingStats}
                  isError={!backendConnected && !zonalStats}
                />

                <StatCard
                  title="Minimum Index"
                  value={isLoadingStats ? "—" : zonalStats?.min != null ? zonalStats.min.toFixed(3) : (backendConnected ? "No Data" : (isNdvi ? "-0.150" : "-0.320"))}
                  subtitle={zonalStats?.min == null && backendConnected && !isLoadingStats ? "Unavailable" : (isNdvi ? "Barren or paved surface" : "Pervious/vegetated surface")}
                  icon={Layers}
                  accentColor="#8291A8"
                  isLoading={isLoadingStats}
                  isError={!backendConnected && !zonalStats}
                />

                <StatCard
                  title="Std Dev"
                  value={isLoadingStats ? "—" : zonalStats?.std != null ? `±${zonalStats.std.toFixed(3)}` : (backendConnected ? "No Data" : (isNdvi ? "±0.095" : "±0.088"))}
                  subtitle="Spatial index variability"
                  icon={Binary}
                  accentColor="#8291A8"
                  isLoading={isLoadingStats}
                  isError={!backendConnected && !zonalStats}
                />
              </div>
            </div>

            {/* Spectral Formulation & Physical Meaning */}
            <div className="p-3.5 rounded-xl border border-white/10 bg-white/[0.04] space-y-2 text-xs">
              <div className="flex items-center space-x-1.5 font-bold text-[#F5F7FB]">
                <Info className="w-4 h-4 text-[#19D3C5] shrink-0" />
                <span>{isNdvi ? 'NDVI Formulation & Bands' : 'NDBI Formulation & Bands'}</span>
              </div>
              {isNdvi ? (
                <>
                  <div className="bg-white/[0.04] p-2.5 rounded-lg border border-white/10 font-mono text-[11px] text-center text-emerald-400 font-semibold shadow-2xs">
                    NDVI = (NIR [B5] - Red [B4]) / (NIR [B5] + Red [B4])
                  </div>
                  <p className="text-[11px] leading-relaxed text-[#8291A8]">
                    Captures photosynthetic chlorophyll absorption. Healthy vegetation strongly absorbs Red light (0.64–0.67 µm) and reflects Near-Infrared (0.85–0.88 µm), creating high NDVI values that provide natural evaporative cooling.
                  </p>
                </>
              ) : (
                <>
                  <div className="bg-white/[0.04] p-2.5 rounded-lg border border-white/10 font-mono text-[11px] text-center text-amber-400 font-semibold shadow-2xs">
                    NDBI = (SWIR₁ [B6] - NIR [B5]) / (SWIR₁ [B6] + NIR [B5])
                  </div>
                  <p className="text-[11px] leading-relaxed text-[#8291A8]">
                    Captures impervious built structures. Concrete, asphalt, and roofing materials reflect Shortwave-Infrared (1.57–1.65 µm) more strongly than NIR, yielding positive NDBI values linked to higher thermal retention.
                  </p>
                </>
              )}
            </div>

            {/* Feature Importance Weighting */}
            <div className="space-y-1.5">
              <div className="text-[11px] font-bold uppercase tracking-wider text-[#8291A8] px-1">
                Random Forest Feature Importance
              </div>
              <div className="p-3 rounded-xl border border-white/10 bg-white/[0.04] space-y-2.5 text-xs">
                <div>
                  <div className="flex justify-between font-mono text-[11px] mb-1">
                    <span className="font-medium text-[#A8B5C9]">NDBI (Built-up Factor):</span>
                    <span className="font-bold text-amber-400">61.03%</span>
                  </div>
                  <div className="w-full bg-white/10 h-2 rounded-full overflow-hidden">
                    <div className="bg-amber-500 h-full rounded-full" style={{ width: '61.03%' }} />
                  </div>
                </div>

                <div>
                  <div className="flex justify-between font-mono text-[11px] mb-1">
                    <span className="font-medium text-[#A8B5C9]">NDVI (Vegetation Factor):</span>
                    <span className="font-bold text-emerald-400">38.97%</span>
                  </div>
                  <div className="w-full bg-white/10 h-2 rounded-full overflow-hidden">
                    <div className="bg-emerald-500 h-full rounded-full" style={{ width: '38.97%' }} />
                  </div>
                </div>
              </div>
            </div>

            {/* Map Display Options */}
            <div className="space-y-1.5">
              <div className="text-[11px] font-bold uppercase tracking-wider text-[#8291A8] px-1">
                Map View Options
              </div>
              <MapDisplayControls />
            </div>

            {/* Scientific Caveat Notice */}
            <div className="p-3.5 rounded-xl border border-amber-500/30 bg-amber-500/10 text-amber-200 space-y-1.5 text-xs">
              <div className="flex items-center space-x-1.5 font-bold text-amber-400">
                <AlertCircle className="w-4 h-4 text-amber-400 shrink-0" />
                <span>Correlation vs Mechanical Causation</span>
              </div>
              <p className="text-[11px] leading-relaxed text-amber-200/90">
                While high NDBI and low NDVI correlate strongly with elevated surface temperatures, <strong>neither index alone establishes the cause of an urban heat hotspot</strong>.
              </p>
              <p className="text-[11px] leading-relaxed text-amber-200/90">
                Surface thermal hotspots result from multi-factor interactions between solar insolation, building materials, thermal inertia, urban canyon morphology, and anthropogenic heat emissions.
              </p>
            </div>
          </div>
        </aside>

      {/* Map Workspace (Takes all remaining width) */}
      <MapWorkspace showLegend={true} showTimeline={true} isSidebarOpen={isSidebarOpen} className="flex-1 h-full" />
    </div>
  );
};
