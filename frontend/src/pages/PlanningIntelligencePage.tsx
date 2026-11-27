import React, { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../services/api';
import { WardSummaryItem, WaterBodyInvestigation } from '../types';
import {
  Flame,
  Trees,
  Building2,
  Droplets,
  ShieldAlert,
  FileText,
  CheckCircle2,
  Loader2,
} from 'lucide-react';

export const PlanningIntelligencePage: React.FC = () => {
  const [wards, setWards] = useState<WardSummaryItem[]>([]);
  const [lakes, setLakes] = useState<WaterBodyInvestigation[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    Promise.all([api.getWardSummaries(), api.getHistoricalWaterbodies()])
      .then(([wRes, lRes]) => {
        if (!active) return;
        setWards(wRes.wards || []);
        setLakes(lRes.waterbodies || []);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const groups = useMemo(() => {
    const persistent = wards.filter((w) => w.persistent_hotspot_pct >= 10.0).sort((a, b) => b.persistent_hotspot_pct - a.persistent_hotspot_pct);
    const transient = wards.filter((w) => w.persistent_hotspot_pct < 10.0 && w.rf_hotspot_pct_built >= 50.0).sort((a, b) => b.rf_hotspot_pct_built - a.rf_hotspot_pct_built);
    const lowVeg = wards.filter((w) => w.mean_ndvi < 0.30).sort((a, b) => a.mean_ndvi - b.mean_ndvi);
    const highBuilt = wards.filter((w) => w.mean_ndbi >= 0.0).sort((a, b) => b.mean_ndbi - a.mean_ndbi);
    return { persistent, transient, lowVeg, highBuilt };
  }, [wards]);

  const considerations = [
    {
      title: 'Tree Plantation Assessment',
      evidence: 'Targets wards with mean NDVI < 0.40 and elevated multi-temporal LST (>= 35°C).',
      suggestion: 'Assess road medians, institutional compounds, and public open spaces for shade-tree planting feasibility.',
    },
    {
      title: 'Urban Green Corridors',
      evidence: 'Connects high-NDBI corridors with existing vegetated cold-cluster wards (e.g., Ward 21 Gangothri).',
      suggestion: 'Evaluate contiguous avenue-canopy linkages and park buffer extensions.',
    },
    {
      title: 'Vegetation Protection',
      evidence: 'Identifies wards with mean NDVI >= 0.45 or >= 10% Gi* 99% cold-cluster extent.',
      suggestion: 'Prioritise canopy-preservation audits and municipal zoning safeguards against infill vegetation loss.',
    },
    {
      title: 'Shaded Pedestrian Corridors',
      evidence: 'Targets dense built cores ranking in the top 20 for P90 LST and top 25 for NDBI (30 m Landsat).',
      suggestion: 'Assess high-footfall commercial streets for shade-structure or avenue-tree trials (street-level cooling requires local sensor verification).',
    },
    {
      title: 'Cool-Roof Feasibility Surveys',
      evidence: 'Targets built-up wards with NDBI >= -0.05 and persistent or RF-predicted surface heating (30 m resolution).',
      suggestion: 'Conduct roof-material, structural, and building-footprint surveys before proposing reflective coatings (no roof-level survey data was analysed).',
    },
    {
      title: 'Lake & Water-Body Restoration Assessment',
      evidence: 'Kukkarahalli Lake shows clean open-water detection and a 2.5–5.7°C satellite surface-temperature contrast; Karanji, Lingambudhi, and Hebbal show weed/macrophyte interference.',
      suggestion: 'Evaluate shoreline buffer demarcation and weed-clearing feasibility; satellite LST contrast does not establish proven atmospheric air cooling.',
    },
  ];

  return (
    <div className="h-full w-full overflow-y-auto p-4 sm:p-6 lg:p-8 space-y-6 max-w-7xl mx-auto text-[#F5F7FB] relative z-10">
      <section className="liquid-glass-slab rounded-2xl p-6 border border-white/16 space-y-3">
        <span className="text-[11px] font-mono font-bold uppercase px-2.5 py-0.5 rounded-full bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
          MCC Municipal Decision-Support Framework
        </span>
        <h1 className="text-2xl sm:text-3xl font-extrabold">
          MCC Urban Planning Intelligence
        </h1>
        <p className="text-xs sm:text-sm text-[#94A3B8] max-w-3xl">
          Organises satellite-derived thermal persistence, vegetation deficit, built-up density, and lake observations into candidate planning considerations for Mysuru City Corporation field inspection.
        </p>

        <div className="p-3 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-200 text-xs flex items-start gap-2">
          <ShieldAlert className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
          <span>
            <strong>Evidence vs. Intervention Boundary:</strong> All findings below are candidate planning considerations derived from 30 m remote-sensing indicators. None of the suggested interventions have been implemented by this platform, and on-site engineering, cadastre, and street-level microclimate verification are required.
          </span>
        </div>
      </section>

      {loading ? (
        <div className="liquid-glass-slab rounded-2xl p-12 flex items-center justify-center gap-3 text-sm text-[#A8B5C9]">
          <Loader2 className="w-5 h-5 animate-spin text-[#19D3C5]" />
          <span>Loading planning intelligence across 65 wards...</span>
        </div>
      ) : (
        <>
          {/* 4 Spatial Priority Buckets */}
          <section className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="liquid-glass-slab rounded-2xl p-5 border border-red-500/25 space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-bold text-red-400 flex items-center gap-2">
                  <Flame className="w-4 h-4" /> Persistent Thermal Hotspot Wards (&ge;10%)
                </h2>
                <span className="text-xs font-mono text-red-300">{groups.persistent.length} wards</span>
              </div>
              <div className="space-y-1.5 max-h-56 overflow-y-auto pr-1 text-xs">
                {groups.persistent.map((w) => (
                  <div key={w.ward_no} className="flex items-center justify-between p-2 rounded-lg bg-white/[0.04] border border-white/10">
                    <span>
                      <strong>W{w.ward_no}</strong> · {w.ward_name}
                    </span>
                    <div className="flex items-center gap-2 font-mono">
                      <span className="text-red-300 font-bold">{w.persistent_hotspot_pct.toFixed(2)}%</span>
                      <Link to={`/reports?ward=${w.ward_no}`} className="text-[#19D3C5] hover:underline">
                        Report
                      </Link>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="liquid-glass-slab rounded-2xl p-5 border border-orange-500/25 space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-bold text-orange-400 flex items-center gap-2">
                  <Flame className="w-4 h-4" /> Transient / Exploratory RF Hotspot Wards
                </h2>
                <span className="text-xs font-mono text-orange-300">{groups.transient.length} wards</span>
              </div>
              <div className="space-y-1.5 max-h-56 overflow-y-auto pr-1 text-xs">
                {groups.transient.map((w) => (
                  <div key={w.ward_no} className="flex items-center justify-between p-2 rounded-lg bg-white/[0.04] border border-white/10">
                    <span>
                      <strong>W{w.ward_no}</strong> · {w.ward_name}
                    </span>
                    <div className="flex items-center gap-2 font-mono">
                      <span className="text-orange-300">RF {w.rf_hotspot_pct_built.toFixed(1)}%</span>
                      <Link to={`/reports?ward=${w.ward_no}`} className="text-[#19D3C5] hover:underline">
                        Report
                      </Link>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="liquid-glass-slab rounded-2xl p-5 border border-emerald-500/25 space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-bold text-emerald-400 flex items-center gap-2">
                  <Trees className="w-4 h-4" /> Low Vegetation Indicator Wards (NDVI &lt; 0.30)
                </h2>
                <span className="text-xs font-mono text-emerald-300">{groups.lowVeg.length} wards</span>
              </div>
              <div className="space-y-1.5 max-h-56 overflow-y-auto pr-1 text-xs">
                {groups.lowVeg.map((w) => (
                  <div key={w.ward_no} className="flex items-center justify-between p-2 rounded-lg bg-white/[0.04] border border-white/10">
                    <span>
                      <strong>W{w.ward_no}</strong> · {w.ward_name}
                    </span>
                    <span className="font-mono text-emerald-300">NDVI {w.mean_ndvi.toFixed(4)}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="liquid-glass-slab rounded-2xl p-5 border border-amber-500/25 space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-bold text-amber-400 flex items-center gap-2">
                  <Building2 className="w-4 h-4" /> High Built-Up Indicator Wards (NDBI &ge; 0.00)
                </h2>
                <span className="text-xs font-mono text-amber-300">{groups.highBuilt.length} wards</span>
              </div>
              <div className="space-y-1.5 max-h-56 overflow-y-auto pr-1 text-xs">
                {groups.highBuilt.map((w) => (
                  <div key={w.ward_no} className="flex items-center justify-between p-2 rounded-lg bg-white/[0.04] border border-white/10">
                    <span>
                      <strong>W{w.ward_no}</strong> · {w.ward_name}
                    </span>
                    <span className="font-mono text-amber-300">NDBI {w.mean_ndbi.toFixed(4)}</span>
                  </div>
                ))}
              </div>
            </div>
          </section>

          {/* Lake Observations */}
          <section className="liquid-glass-slab rounded-2xl p-5 border border-sky-500/25 space-y-3">
            <h2 className="text-sm font-bold text-sky-400 flex items-center gap-2">
              <Droplets className="w-4 h-4" /> Lake Proximity &amp; Satellite Surface-Temperature Observations
            </h2>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3 text-xs">
              {lakes.map((lk: any) => (
                <div key={lk.water_body_name} className="bg-white/[0.04] p-3.5 rounded-xl border border-white/10 space-y-1.5">
                  <div className="font-bold text-[#F5F7FB]">{lk.water_body_name}</div>
                  <div className="text-[11px] text-[#A8B5C9]">{lk.ecological_status || lk.observation_notes}</div>
                  <div className="text-[11px] font-mono text-sky-300">
                    Dry / Wet Water: {lk.pre_monsoon_dry_area_ha ?? lk.pre_monsoon_water_ha ?? 0} ha / {lk.post_monsoon_wet_area_ha ?? lk.post_monsoon_water_ha ?? 0} ha
                  </div>
                  <div className="text-[11px] font-mono text-[#8291A8]">
                    Mean LST (Dry / Wet): {lk.pre_monsoon_mean_lst_celsius != null ? `${lk.pre_monsoon_mean_lst_celsius.toFixed(2)}°C` : 'N/A'} / {lk.post_monsoon_mean_lst_celsius != null ? `${lk.post_monsoon_mean_lst_celsius.toFixed(2)}°C` : 'N/A'} (radiometric skin temp, not proven air cooling)
                  </div>
                </div>
              ))}
            </div>
          </section>

          {/* Planning Considerations */}
          <section className="liquid-glass-slab rounded-2xl p-5 border border-white/15 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-bold text-emerald-400 flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4" /> Potential Planning Considerations (Evidence vs. Action)
              </h2>
              <Link to="/reports" className="text-xs text-[#19D3C5] hover:underline flex items-center gap-1">
                <FileText className="w-3.5 h-3.5" /> Generate Ward Planning Report
              </Link>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
              {considerations.map((c) => (
                <div key={c.title} className="bg-white/[0.04] p-4 rounded-xl border border-white/10 space-y-2">
                  <div className="font-bold text-sm text-[#F5F7FB]">{c.title}</div>
                  <div>
                    <span className="text-[10px] uppercase text-[#8291A8] font-semibold block">Satellite Evidence Basis</span>
                    <p className="text-[#D1D9E6] mt-0.5">{c.evidence}</p>
                  </div>
                  <div>
                    <span className="text-[10px] uppercase text-emerald-400 font-semibold block">Candidate Planning Assessment</span>
                    <p className="text-[#A8B5C9] mt-0.5">{c.suggestion}</p>
                  </div>
                </div>
              ))}
            </div>
          </section>
        </>
      )}
    </div>
  );
};
