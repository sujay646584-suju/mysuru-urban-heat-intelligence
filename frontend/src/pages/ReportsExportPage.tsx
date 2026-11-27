import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { api } from '../services/api';
import {
  CitywideReportResponse,
  WardClimateIntelligenceProfile,
  WardSummaryItem,
  WardTimeseriesRecord,
} from '../types';
import {
  FileText,
  Download,
  Printer,
  FileSpreadsheet,
  Building2,
  Globe,
  ShieldAlert,
  Loader2,
} from 'lucide-react';

export const ReportsExportPage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialWardParam = Number(searchParams.get('ward') || 33);

  const [reportMode, setReportMode] = useState<'citywide' | 'ward'>(
    searchParams.get('ward') ? 'ward' : 'citywide'
  );
  const [selectedWardNo, setSelectedWardNo] = useState<number>(
    initialWardParam >= 1 && initialWardParam <= 65 ? initialWardParam : 33
  );
  const [wards, setWards] = useState<WardSummaryItem[]>([]);
  const [cityReport, setCityReport] = useState<CitywideReportResponse | null>(null);
  const [wardProfile, setWardProfile] = useState<WardClimateIntelligenceProfile | null>(null);
  const [wardTimeseries, setWardTimeseries] = useState<WardTimeseriesRecord[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    Promise.all([api.getCitywideReport(), api.getWardSummaries()])
      .then(([cRes, wRes]) => {
        if (!active) return;
        setCityReport(cRes);
        setWards(wRes.wards || []);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (reportMode !== 'ward') return;
    let active = true;
    Promise.all([api.getWardProfile(selectedWardNo), api.getWardTimeseries(selectedWardNo)])
      .then(([pRes, tRes]) => {
        if (!active) return;
        setWardProfile(pRes);
        setWardTimeseries(tRes.timeseries || []);
      })
      .catch(() => {
        if (active) {
          setWardProfile(null);
          setWardTimeseries([]);
        }
      });
    return () => {
      active = false;
    };
  }, [reportMode, selectedWardNo]);

  const handleSelectWard = (wno: number) => {
    setSelectedWardNo(wno);
    setReportMode('ward');
    setSearchParams({ ward: String(wno) });
  };

  const csvExports = [
    { key: 'ward_intelligence', label: 'Ward Intelligence (65 Wards)' },
    { key: 'ward_rankings', label: 'Ward Rankings Table' },
    { key: 'historical_observations', label: 'Historical Observations (33 Dates)' },
    { key: 'temporal_indicators', label: 'Temporal Indicators + Weather' },
    { key: 'observation_coverage', label: 'Observation Coverage & Quality' },
    { key: 'planning_assessments', label: 'Planning Assessments (161 Records)' },
  ];

  return (
    <div className="h-full w-full overflow-y-auto p-4 sm:p-6 lg:p-8 space-y-6 max-w-6xl mx-auto text-[#F5F7FB] relative z-10 print:h-auto print:overflow-visible print:p-0 print:text-black">
      {/* Data Export Center (Hidden when printing PDF) */}
      <section className="liquid-glass-slab rounded-2xl p-6 border border-white/16 space-y-4 print:hidden">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <span className="text-[11px] font-mono font-bold uppercase px-2.5 py-0.5 rounded-full bg-[#19D3C5]/15 text-[#19D3C5] border border-[#19D3C5]/30">
              Phase 9 Reporting &amp; Data Export
            </span>
            <h1 className="text-2xl sm:text-3xl font-extrabold mt-2">
              Research Reports &amp; Data Export
            </h1>
            <p className="text-xs sm:text-sm text-[#94A3B8] mt-1">
              Download verified CSV tables, a 6-worksheet Excel (.xlsx) workbook, or export formatted Ward &amp; Citywide academic reports to PDF.
            </p>
          </div>
          <button
            onClick={() => window.print()}
            className="px-4 py-2.5 rounded-xl bg-[#19D3C5] text-[#030611] font-bold text-xs flex items-center gap-2 hover:opacity-90 transition cursor-pointer shadow-lg"
          >
            <Printer className="w-4 h-4" />
            <span>Export Current Report as PDF</span>
          </button>
        </div>

        {/* Excel + CSV Downloads */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-2.5 pt-2 border-t border-white/10">
          <a
            href={api.getExcelExportUrl()}
            download="mysuru_urban_heat_intelligence_phase9.xlsx"
            className="md:col-span-2 lg:col-span-1 flex items-center justify-center gap-2 px-3 py-2.5 rounded-xl bg-emerald-500/20 hover:bg-emerald-500/30 text-emerald-300 border border-emerald-500/40 text-xs font-bold transition"
          >
            <FileSpreadsheet className="w-4 h-4 shrink-0" />
            <span>Excel Workbook (.xlsx)</span>
          </a>
          {csvExports.map((item) => (
            <a
              key={item.key}
              href={api.getCsvExportUrl(item.key)}
              download={`mysuru_${item.key}.csv`}
              className="flex items-center justify-between gap-2 px-3 py-2.5 rounded-xl bg-white/[0.05] hover:bg-white/[0.1] text-[#D1D9E6] border border-white/12 text-xs font-medium transition"
            >
              <span className="truncate">{item.label}</span>
              <Download className="w-3.5 h-3.5 text-[#19D3C5] shrink-0" />
            </a>
          ))}
        </div>

        {/* Report Mode Switcher */}
        <div className="flex flex-wrap items-center gap-3 pt-2 border-t border-white/10 text-xs">
          <button
            onClick={() => {
              setReportMode('citywide');
              setSearchParams({});
            }}
            className={`px-3.5 py-2 rounded-xl font-semibold flex items-center gap-1.5 cursor-pointer transition ${
              reportMode === 'citywide'
                ? 'bg-[#19D3C5]/20 text-[#19D3C5] border border-[#19D3C5]/50'
                : 'bg-white/[0.05] text-[#A8B5C9] border border-white/10'
            }`}
          >
            <Globe className="w-4 h-4" />
            <span>Citywide Research Summary Report</span>
          </button>

          <button
            onClick={() => setReportMode('ward')}
            className={`px-3.5 py-2 rounded-xl font-semibold flex items-center gap-1.5 cursor-pointer transition ${
              reportMode === 'ward'
                ? 'bg-[#19D3C5]/20 text-[#19D3C5] border border-[#19D3C5]/50'
                : 'bg-white/[0.05] text-[#A8B5C9] border border-white/10'
            }`}
          >
            <Building2 className="w-4 h-4" />
            <span>Individual Ward Report</span>
          </button>

          {reportMode === 'ward' && (
            <select
              value={selectedWardNo}
              onChange={(e) => handleSelectWard(Number(e.target.value))}
              className="bg-white/[0.06] border border-white/15 rounded-xl px-3 py-2 text-xs text-[#F5F7FB] focus:outline-none focus:ring-1 focus:ring-[#19D3C5]"
            >
              {wards
                .slice()
                .sort((a, b) => a.ward_no - b.ward_no)
                .map((w) => (
                  <option key={w.ward_no} value={w.ward_no} className="bg-[#030611]">
                    Ward {w.ward_no}: {w.ward_name}
                  </option>
                ))}
            </select>
          )}
        </div>
      </section>

      {loading && (
        <div className="liquid-glass-slab rounded-2xl p-12 flex items-center justify-center gap-3 text-sm text-[#A8B5C9]">
          <Loader2 className="w-5 h-5 animate-spin text-[#19D3C5]" />
          <span>Generating research report...</span>
        </div>
      )}

      {/* Printable Citywide Report */}
      {!loading && reportMode === 'citywide' && cityReport && (
        <article className="liquid-glass-slab rounded-2xl p-6 sm:p-8 border border-white/16 space-y-6 print:bg-white print:text-black print:border-0 print:shadow-none">
          <header className="border-b border-white/15 pb-4 space-y-1 print:border-slate-300">
            <div className="text-[11px] font-mono uppercase text-[#19D3C5] print:text-slate-600">
              {cityReport.application_name} · Citywide Research Report
            </div>
            <h2 className="text-xl sm:text-2xl font-extrabold">{cityReport.project_title}</h2>
            <p className="text-xs text-[#A8B5C9] print:text-slate-600">
              Geography: 65 MCC Wards &amp; 554.5 km² Research AOI · Historical Period: {cityReport.study_period_historical} · Reference: {cityReport.reference_period}
            </p>
          </header>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
            <div className="p-3 rounded-xl bg-white/[0.04] border border-white/10 print:border-slate-300">
              <div className="text-[#8291A8]">MCC Wards Analysed</div>
              <div className="text-lg font-extrabold font-mono mt-0.5">{cityReport.wards_analysed}</div>
            </div>
            <div className="p-3 rounded-xl bg-white/[0.04] border border-white/10 print:border-slate-300">
              <div className="text-[#8291A8]">Historical Scenes</div>
              <div className="text-lg font-extrabold font-mono mt-0.5">
                {cityReport.historical_observations_with_valid_pixels} / {cityReport.historical_observations_total} valid
              </div>
            </div>
            <div className="p-3 rounded-xl bg-white/[0.04] border border-white/10 print:border-slate-300">
              <div className="text-[#8291A8]">Adequate Coverage (&ge;50%)</div>
              <div className="text-lg font-extrabold font-mono mt-0.5">{cityReport.historical_observations_adequate_coverage} scenes</div>
            </div>
            <div className="p-3 rounded-xl bg-white/[0.04] border border-white/10 print:border-slate-300">
              <div className="text-[#8291A8]">2023 Reference</div>
              <div className="text-lg font-extrabold font-mono mt-0.5">{cityReport.reference_2023_observations} scenes</div>
            </div>
          </div>

          <div className="space-y-2 text-xs">
            <h3 className="font-bold uppercase tracking-wider text-sm flex items-center gap-2">
              <FileText className="w-4 h-4 text-[#19D3C5]" /> Top 10 MCC Wards by Mean LST
            </h3>
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="border-b border-white/15 text-[10px] uppercase text-[#8291A8] print:border-slate-300">
                    <th className="py-2 px-2">Rank</th>
                    <th className="py-2 px-2">Ward</th>
                    <th className="py-2 px-2">Mean LST</th>
                    <th className="py-2 px-2">Mean NDVI</th>
                    <th className="py-2 px-2">Mean NDBI</th>
                    <th className="py-2 px-2">Persistent %</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/10 print:divide-slate-200">
                  {cityReport.top_10_ranked_wards.map((w) => (
                    <tr key={w.ward_no}>
                      <td className="py-1.5 px-2 font-mono font-bold">#{w.rank_mean_lst}</td>
                      <td className="py-1.5 px-2">W{w.ward_no} · {w.ward_name}</td>
                      <td className="py-1.5 px-2 font-mono">{w.mean_lst_celsius.toFixed(2)} °C</td>
                      <td className="py-1.5 px-2 font-mono">{w.mean_ndvi.toFixed(4)}</td>
                      <td className="py-1.5 px-2 font-mono">{w.mean_ndbi.toFixed(4)}</td>
                      <td className="py-1.5 px-2 font-mono">{w.persistent_hotspot_pct.toFixed(2)}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="p-3.5 rounded-xl bg-amber-500/10 border border-amber-500/30 text-xs space-y-1 print:border-slate-400">
            <div className="font-bold flex items-center gap-1.5">
              <ShieldAlert className="w-4 h-4 text-amber-400" /> Methodology &amp; Limitations Summary
            </div>
            <p className="leading-relaxed">
              Satellite LST reflects ~10:45 AM IST surface skin temperature (not 2 m air temperature). Random Forest predictions are evaluated against P80 LST proxy labels; Gi* clusters are exploratory without spatial FDR correction; weather context is shared regional ERA5-Land gridded data; and the 2-year observation window (2024–2026) does not establish a long-term climate trend.
            </p>
          </div>
        </article>
      )}

      {/* Printable Individual Ward Report */}
      {!loading && reportMode === 'ward' && wardProfile && (
        <article className="liquid-glass-slab rounded-2xl p-6 sm:p-8 border border-white/16 space-y-5 print:bg-white print:text-black print:border-0 print:shadow-none">
          <header className="border-b border-white/15 pb-4 space-y-1 print:border-slate-300">
            <div className="text-[11px] font-mono uppercase text-[#19D3C5] print:text-slate-600">
              MCC Ward Climate Intelligence Report · KGIS ID {wardProfile.identity.kgis_ward_id}
            </div>
            <h2 className="text-xl sm:text-2xl font-extrabold">
              Ward {wardProfile.identity.ward_no}: {wardProfile.identity.ward_name}
            </h2>
            <p className="text-xs text-[#A8B5C9] print:text-slate-600">
              Vector Area: {wardProfile.identity.vector_area_km2.toFixed(4)} km² · Raster Area: {wardProfile.identity.raster_area_km2.toFixed(4)} km² ({wardProfile.identity.total_pixels_30m} pixels) · Built Area: {wardProfile.identity.built_area_pct.toFixed(2)}% ({wardProfile.identity.built_area_km2.toFixed(4)} km²)
            </p>
          </header>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
            <div className="p-3 rounded-xl bg-white/[0.04] border border-white/10 print:border-slate-300">
              <div className="text-[#8291A8]">Mean LST (Pooled / Spatial)</div>
              <div className="font-mono font-bold mt-0.5">
                {wardProfile.lst.mean_celsius.toFixed(2)}°C / {wardProfile.lst.spatial_per_pixel_mean?.mean_celsius.toFixed(2) ?? '—'}°C
              </div>
              <div className="text-[10px] text-[#8291A8]">Rank #{wardProfile.rankings.rank_mean_lst} of 65</div>
            </div>
            <div className="p-3 rounded-xl bg-white/[0.04] border border-white/10 print:border-slate-300">
              <div className="text-[#8291A8]">Mean NDVI / NDBI</div>
              <div className="font-mono font-bold mt-0.5">
                {wardProfile.ndvi.mean.toFixed(4)} / {wardProfile.ndbi.mean.toFixed(4)}
              </div>
              <div className="text-[10px] text-[#8291A8]">
                NDVI Rank #{wardProfile.rankings.rank_lowest_ndvi} · NDBI #{wardProfile.rankings.rank_highest_ndbi}
              </div>
            </div>
            <div className="p-3 rounded-xl bg-white/[0.04] border border-white/10 print:border-slate-300">
              <div className="text-[#8291A8]">Persistent Hotspot</div>
              <div className="font-mono font-bold mt-0.5">
                {wardProfile.persistence.persistent_pct_ward.toFixed(2)}% ({wardProfile.persistence.persistent_area_km2.toFixed(4)} km²)
              </div>
              <div className="text-[10px] text-[#8291A8]">Rank #{wardProfile.rankings.rank_persistent_hotspot_pct} of 65</div>
            </div>
            <div className="p-3 rounded-xl bg-white/[0.04] border border-white/10 print:border-slate-300">
              <div className="text-[#8291A8]">Valid Obs / Pixel</div>
              <div className="font-mono font-bold mt-0.5">
                {wardProfile.lst.observation_counts?.min_per_pixel ?? '—'}–{wardProfile.lst.observation_counts?.max_per_pixel ?? '—'} scenes
              </div>
              <div className="text-[10px] text-[#8291A8]">{wardTimeseries.length} historical dates</div>
            </div>
          </div>

          <div className="space-y-2 text-xs">
            <h3 className="font-bold uppercase tracking-wider text-sm">Planning Considerations &amp; Evidence</h3>
            <div className="space-y-2">
              {wardProfile.planning_opportunities.map((opp, i) => (
                <div key={i} className="p-3 rounded-xl bg-white/[0.04] border border-white/10 print:border-slate-300 space-y-1">
                  <div className="font-bold">{opp.action_type}</div>
                  <div className="text-[#D1D9E6] print:text-slate-700">Evidence: {opp.evidence_basis}</div>
                  <div className="text-[#A8B5C9] print:text-slate-600">Confidence &amp; Scope: {opp.confidence_level}</div>
                  <div className="text-[#8291A8] print:text-slate-600">Field Verification: {opp.required_field_assessment}</div>
                </div>
              ))}
            </div>
          </div>

          <div className="p-3 rounded-xl bg-amber-500/10 border border-amber-500/30 text-xs print:border-slate-400">
            <strong>Disclaimer:</strong> {wardProfile.planning_disclaimer}
          </div>
        </article>
      )}
    </div>
  );
};
