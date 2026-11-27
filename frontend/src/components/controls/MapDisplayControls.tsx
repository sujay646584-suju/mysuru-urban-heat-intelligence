import React from 'react';
import { useAppStore } from '../../store/useAppStore';
import { Eye, MapPin, Building2, Square } from 'lucide-react';

export const MapDisplayControls: React.FC<{ className?: string }> = ({ className = '' }) => {
  const {
    layerOpacity,
    setLayerOpacity,
    showAOIBoundary,
    setShowAOIBoundary,
    showWardBoundaries,
    setShowWardBoundaries,
    showMCCBoundary,
    setShowMCCBoundary,
  } = useAppStore();

  return (
    <div className={`p-3 rounded-xl liquid-glass-subtle space-y-3 ${className}`}>
      {/* Opacity Slider */}
      <div className="space-y-1.5">
        <div className="flex items-center justify-between text-xs">
          <span className="text-[#A8B5C9] font-medium flex items-center space-x-1.5">
            <Eye className="w-3.5 h-3.5 text-[#8291A8]" />
            <span>Layer Opacity</span>
          </span>
          <span className="font-mono text-[#19D3C5] text-[11px] font-bold">
            {Math.round(layerOpacity * 100)}%
          </span>
        </div>
        <input
          type="range"
          min="0.1"
          max="1.0"
          step="0.05"
          value={layerOpacity}
          onChange={(e) => setLayerOpacity(parseFloat(e.target.value))}
          className="w-full h-1.5 bg-white/10 rounded-lg appearance-none cursor-pointer accent-[#19D3C5]"
          aria-label="Adjust map layer opacity"
        />
      </div>

      {/* AOI Boundary Switch */}
      <div className="flex items-center justify-between pt-2 border-t border-white/10">
        <span className="text-xs text-[#F5F7FB] font-medium flex items-center space-x-1.5">
          <MapPin className="w-3.5 h-3.5 text-[#19D3C5]" />
          <span>Research AOI Boundary</span>
        </span>
        <button
          onClick={() => setShowAOIBoundary(!showAOIBoundary)}
          className={`w-9 h-5 rounded-full transition-colors relative p-0.5 focus-visible:ring-2 focus-visible:ring-[#19D3C5] focus-visible:outline-hidden cursor-pointer ${
            showAOIBoundary ? 'bg-[#19D3C5]' : 'bg-white/10 border border-white/20'
          }`}
          role="switch"
          aria-checked={showAOIBoundary}
          title={showAOIBoundary ? "Hide AOI boundary" : "Show AOI boundary"}
          aria-label={showAOIBoundary ? "Hide AOI boundary" : "Show AOI boundary"}
        >
          <div
            className={`w-4 h-4 rounded-full bg-white shadow-xs transition-transform ${
              showAOIBoundary ? 'translate-x-4' : 'translate-x-0'
            }`}
          />
        </button>
      </div>

      {/* MCC Ward Boundaries Switch */}
      <div className="flex items-center justify-between pt-2 border-t border-white/10">
        <span className="text-xs text-[#F5F7FB] font-medium flex items-center space-x-1.5">
          <Building2 className="w-3.5 h-3.5 text-blue-400" />
          <span>MCC 65 Wards</span>
        </span>
        <button
          onClick={() => setShowWardBoundaries(!showWardBoundaries)}
          className={`w-9 h-5 rounded-full transition-colors relative p-0.5 focus-visible:ring-2 focus-visible:ring-blue-400 focus-visible:outline-hidden cursor-pointer ${
            showWardBoundaries ? 'bg-blue-500' : 'bg-white/10 border border-white/20'
          }`}
          role="switch"
          aria-checked={showWardBoundaries}
          title={showWardBoundaries ? "Hide MCC wards" : "Show MCC wards"}
          aria-label={showWardBoundaries ? "Hide MCC wards" : "Show MCC wards"}
        >
          <div
            className={`w-4 h-4 rounded-full bg-white shadow-xs transition-transform ${
              showWardBoundaries ? 'translate-x-4' : 'translate-x-0'
            }`}
          />
        </button>
      </div>

      {/* MCC Outer Boundary Switch */}
      <div className="flex items-center justify-between pt-2 border-t border-white/10">
        <span className="text-xs text-[#F5F7FB] font-medium flex items-center space-x-1.5">
          <Square className="w-3.5 h-3.5 text-sky-400" />
          <span>MCC Municipal Extent</span>
        </span>
        <button
          onClick={() => setShowMCCBoundary(!showMCCBoundary)}
          className={`w-9 h-5 rounded-full transition-colors relative p-0.5 focus-visible:ring-2 focus-visible:ring-sky-400 focus-visible:outline-hidden cursor-pointer ${
            showMCCBoundary ? 'bg-sky-500' : 'bg-white/10 border border-white/20'
          }`}
          role="switch"
          aria-checked={showMCCBoundary}
          title={showMCCBoundary ? "Hide MCC boundary" : "Show MCC boundary"}
          aria-label={showMCCBoundary ? "Hide MCC boundary" : "Show MCC boundary"}
        >
          <div
            className={`w-4 h-4 rounded-full bg-white shadow-xs transition-transform ${
              showMCCBoundary ? 'translate-x-4' : 'translate-x-0'
            }`}
          />
        </button>
      </div>
    </div>
  );
};
