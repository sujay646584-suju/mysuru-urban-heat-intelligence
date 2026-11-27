import React, { useEffect, useMemo, useState } from 'react';
import { api } from '../services/api';
import { TemporalSummaryResponse, TemporalObservationRecord } from '../types';
import {
  Calendar,
  TrendingUp,
  AlertTriangle,
  Info,
  Loader2,
  Sun,
  CloudRain,
} from 'lucide-react';

type MetricKey = 'lst_mean_celsius' | 'ndvi_mean' | 'ndbi_mean' | 'valid_coverage_pct';

const SimpleTimeSeriesChart: React.FC<{
  records: TemporalObservationRecord[];
  metric: MetricKey;
  title: string;
  unit: string;
  color: string;
}> = ({ records, metric, title, unit, color }) => {
  const validPoints = records
    .map((r, idx) => ({ r, idx, val: r[metric] as number | null }))
    .filter((p) => p.val !== null && p.val !== undefined);

  if (validPoints.length === 0) {
    return (
      <div className="p-6 text-center text-xs text-[#8291A8]">
        No valid observations available for {title}.
      </div>
    );
  }

  const values = validPoints.map((p) => p.val as number);
  const minV = Math.min(...values);
  const maxV = Math.max(...values);
  const span = maxV - minV || 1;

  const width = 760;
  const height = 210;
  const padX = 48;
  const padY = 24;
  const plotW = width - padX * 2;
  const plotH = height - padY * 2;

  const getX = (idx: number) =>
    records.length <= 1 ? padX + plotW / 2 : padX + (idx / (records.length - 1)) * plotW;
  const getY = (val: number) => padY + plotH - ((val - minV) / span) * plotH;

  const pathD = validPoints
    .map((p, i) => `${i === 0 ? 'M' : 'L'} ${getX(p.idx).toFixed(1)} ${getY(p.val as number).toFixed(1)}`)
    .join(' ');

  return (
    <div className="bg-white/[0.03] rounded-xl border border-white/10 p-4 space-y-2">
      <div className="flex items-center justify-between text-xs">
        <span className="font-bold text-[#F5F7FB]">{title}</span>
        <span className="font-mono text-[10px] text-[#8291A8]">
          Range: {minV.toFixed(2)} – {maxV.toFixed(2)} {unit} ({validPoints.length}/{records.length} plotted)
        </span>
      </div>
      <div className="overflow-x-auto">
        <svg viewBox={`0 0 ${width} ${height}`} className="w-full min-w-[300px] h-52">
          {/* Grid lines */}
          {[0, 0.5, 1].map((frac) => {
            const y = padY + plotH * (1 - frac);
            const labelVal = minV + span * frac;
            return (
              <g key={frac}>
                <line x1={padX} y1={y} x2={width - padX} y2={y} stroke="rgba(255,255,255,0.08)" strokeDasharray="3,3" />
                <text x={padX - 6} y={y + 3} textAnchor="end" fill="#8291A8" fontSize="10" fontFamily="monospace">
                  {labelVal.toFixed(metric === 'lst_mean_celsius' || metric === 'valid_coverage_pct' ? 1 : 2)}
                </text>
              </g>
            );
          })}
          {/* Path */}
          <path d={pathD} fill="none" stroke={color} strokeWidth="2.5" strokeLinejoin="round" />
          {/* Points */}
          {validPoints.map((p) => {
            const x = getX(p.idx);
            const y = getY(p.val as number);
            const isPartial = p.r.coverage_status === 'partial_coverage';
            return (
              <g key={p.r.date}>
                <circle
                  cx={x}
                  cy={y}
                  r={isPartial ? 5 : 4}
                  fill={isPartial ? '#f59e0b' : color}
                  stroke="#030611"
                  strokeWidth="1.5"
                >
                  <title>{`${p.r.date} (${p.r.sensor}): ${(p.val as number).toFixed(2)} ${unit} | Coverage: ${p.r.valid_coverage_pct}%`}</title>
                </circle>
              </g>
            );
          })}
          {/* Start/End X labels */}
          {records.length > 0 && (
            <>
              <text x={padX} y={height - 4} textAnchor="start" fill="#8291A8" fontSize="10" fontFamily="monospace">
                {records[0].date}
              </text>
              <text x={width - padX} y={height - 4} textAnchor="end" fill="#8291A8" fontSize="10" fontFamily="monospace">
                {records[records.length - 1].date}
              </text>
            </>
          )}
        </svg>
      </div>
    </div>
  );
};

export const TemporalAnalysisPage: React.FC = () => {
  const [data, setData] = useState<TemporalSummaryResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [includePartial, setIncludePartial] = useState(false);
  const [selectedMetric, setSelectedMetric] = useState<MetricKey>('lst_mean_celsius');

  useEffect(() => {
    let active = true;
    setLoading(true);
    api
      .getTemporalSummary()
      .then((res) => {
        if (!active) return;
        setData(res);
        setError(null);
      })
      .catch((err) => {
        if (!active) return;
        setError(err?.userMessage || 'Failed to load temporal analysis data.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const filteredHistorical = useMemo(() => {
    if (!data) return [];
    return data.historical_2024_2026.filter((r) =>
      includePartial
        ? r.coverage_status === 'adequate_coverage' || r.coverage_status === 'partial_coverage'
        : r.coverage_status === 'adequate_coverage'
    );
  }, [data, includePartial]);

  const filteredReference = useMemo(() => {
    if (!data) return [];
    return data.reference_2023.filter((r) =>
      includePartial
        ? r.coverage_status === 'adequate_coverage' || r.coverage_status === 'partial_coverage'
        : r.coverage_status === 'adequate_coverage'
    );
  }, [data, includePartial]);

  return (
    <div className="h-full w-full overflow-y-auto p-4 sm:p-6 lg:p-8 space-y-6 max-w-7xl mx-auto text-[#F5F7FB] relative z-10">
      <section className="liquid-glass-slab rounded-2xl p-6 border border-white/16 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <span className="text-[11px] font-mono font-bold uppercase px-2.5 py-0.5 rounded-full bg-[#19D3C5]/15 text-[#19D3C5] border border-[#19D3C5]/30">
              8 Reference (2023) + 25 Historical (2024–2026)
            </span>
            <h1 className="text-2xl sm:text-3xl font-extrabold mt-2">
              Temporal &amp; Seasonal Analysis
            </h1>
            <p className="text-xs sm:text-sm text-[#94A3B8] mt-1 max-w-3xl">
              Separates the 8 April–May 2023 reference observations from the 25 historical observations (Sep 2024–Sep 2026), enforcing explicit valid-pixel coverage thresholds.
            </p>
          </div>
        </div>

        {/* Scientific Disclosures */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
          <div className="p-3 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-200 flex items-start gap-2">
            <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
            <span>
              <strong>Coverage Rule:</strong> Default primary series uses <strong>adequate-coverage scenes (&ge;50% valid pixels)</strong>. Insufficient-coverage (&lt;25%) and zero-valid-pixel (0%) scenes are excluded from aggregate seasonal comparisons and never backfilled.
            </span>
          </div>
          <div className="p-3 rounded-xl bg-sky-500/10 border border-sky-500/30 text-sky-200 flex items-start gap-2">
            <Info className="w-4 h-4 text-sky-400 shrink-0 mt-0.5" />
            <span>
              <strong>Interpretation Guard:</strong> Satellite LST is radiometric surface skin temperature (~10:45 AM IST), <strong>not 2-metre atmospheric air temperature</strong>. Two years of observations do <strong>not</strong> establish a long-term climate-change trend.
            </span>
          </div>
        </div>
      </section>

      {loading && (
        <div className="liquid-glass-slab rounded-2xl p-12 flex items-center justify-center gap-3 text-sm text-[#A8B5C9]">
          <Loader2 className="w-5 h-5 animate-spin text-[#19D3C5]" />
          <span>Loading 33 observation dates...</span>
        </div>
      )}

      {error && (
        <div className="liquid-glass-slab rounded-2xl p-6 border border-red-500/40 text-red-300 text-sm">
          {error}
        </div>
      )}

      {!loading && !error && data && (
        <>
          {/* Controls */}
          <section className="liquid-glass-slab rounded-2xl p-4 border border-white/15 flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <TrendingUp className="w-4 h-4 text-[#19D3C5]" />
              <span className="text-[#8291A8] font-semibold">Metric:</span>
              {(
                [
                  ['lst_mean_celsius', 'Mean LST (°C)'],
                  ['ndvi_mean', 'Mean NDVI'],
                  ['ndbi_mean', 'Mean NDBI'],
                  ['valid_coverage_pct', 'Valid Coverage (%)'],
                ] as const
              ).map(([key, label]) => (
                <button
                  key={key}
                  onClick={() => setSelectedMetric(key)}
                  className={`px-3 py-1.5 rounded-lg font-semibold transition cursor-pointer ${
                    selectedMetric === key
                      ? 'bg-[#19D3C5]/20 text-[#19D3C5] border border-[#19D3C5]/50'
                      : 'bg-white/[0.05] text-[#A8B5C9] border border-white/10 hover:text-white'
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>

            <label className="flex items-center gap-2 text-xs text-[#D1D9E6] cursor-pointer">
              <input
                type="checkbox"
                checked={includePartial}
                onChange={(e) => setIncludePartial(e.target.checked)}
                className="accent-[#19D3C5]"
              />
              <span>Include partial-coverage dates (25–50% valid) with amber warning markers</span>
            </label>
          </section>

          {/* Historical Series Chart (2024-2026) & Reference Series Chart (2023) */}
          <section className="grid grid-cols-1 xl:grid-cols-3 gap-4">
            <div className="xl:col-span-2">
              <SimpleTimeSeriesChart
                records={filteredHistorical}
                metric={selectedMetric}
                title={`Historical Study Series (Sep 2024 – Sep 2026) · ${includePartial ? 'Adequate + Partial' : 'Adequate Only (≥50%)'}`}
                unit={selectedMetric === 'lst_mean_celsius' ? '°C' : selectedMetric === 'valid_coverage_pct' ? '%' : 'Index'}
                color={selectedMetric === 'ndvi_mean' ? '#10b981' : selectedMetric === 'ndbi_mean' ? '#f59e0b' : '#f97316'}
              />
            </div>
            <div>
              <SimpleTimeSeriesChart
                records={filteredReference}
                metric={selectedMetric}
                title="2023 Reference Series (Apr–May 2023)"
                unit={selectedMetric === 'lst_mean_celsius' ? '°C' : selectedMetric === 'valid_coverage_pct' ? '%' : 'Index'}
                color="#38bdf8"
              />
            </div>
          </section>

          {/* Seasonal Summary (Adequate-Coverage Historical Only) */}
          <section className="liquid-glass-slab rounded-2xl p-5 border border-white/15 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-bold uppercase tracking-wider flex items-center gap-2">
                <Sun className="w-4 h-4 text-amber-400" />
                <span>Seasonal Comparison (Adequate-Coverage Historical Dates Only)</span>
              </h2>
              <span className="text-[11px] font-mono text-[#8291A8]">Excludes &lt;50% coverage &amp; NoData dates</span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
              {data.seasonal_summary_adequate_only.map((s) => (
                <div key={s.season} className="bg-white/[0.04] p-4 rounded-xl border border-white/10 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-sm text-[#F5F7FB]">{s.season}</span>
                    <CloudRain className="w-4 h-4 text-[#19D3C5]" />
                  </div>
                  <div className="text-xs space-y-1">
                    <div className="flex justify-between">
                      <span className="text-[#8291A8]">Mean LST:</span>
                      <span className="font-mono font-bold text-orange-300">
                        {s.mean_lst_celsius != null ? `${s.mean_lst_celsius.toFixed(2)} °C` : 'No Adequate Data'}
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-[#8291A8]">Mean P90 LST:</span>
                      <span className="font-mono text-[#D1D9E6]">
                        {s.mean_p90_lst_celsius != null ? `${s.mean_p90_lst_celsius.toFixed(2)} °C` : '—'}
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-[#8291A8]">Mean NDVI:</span>
                      <span className="font-mono text-emerald-300">
                        {s.mean_ndvi != null ? s.mean_ndvi.toFixed(4) : '—'}
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-[#8291A8]">Mean NDBI:</span>
                      <span className="font-mono text-amber-300">
                        {s.mean_ndbi != null ? s.mean_ndbi.toFixed(4) : '—'}
                      </span>
                    </div>
                  </div>
                  <div className="pt-2 border-t border-white/10 text-[10px] text-[#8291A8] font-mono">
                    {s.adequate_scene_count} adequate · {s.partial_scene_count} partial · {s.excluded_low_or_nodata_count} excluded
                  </div>
                </div>
              ))}
            </div>
          </section>

          {/* Complete 33-Date Observation Table */}
          <section className="liquid-glass-slab rounded-2xl p-5 border border-white/15 space-y-3">
            <h2 className="text-sm font-bold uppercase tracking-wider flex items-center gap-2">
              <Calendar className="w-4 h-4 text-[#19D3C5]" />
              <span>All 33 Observation Dates (8 Reference 2023 + 25 Historical 2024–2026)</span>
            </h2>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs border-collapse">
                <thead>
                  <tr className="border-b border-white/15 text-[#8291A8] uppercase text-[10px]">
                    <th className="py-2 px-2">Date</th>
                    <th className="py-2 px-2">Series</th>
                    <th className="py-2 px-2">Sensor</th>
                    <th className="py-2 px-2">Season</th>
                    <th className="py-2 px-2">Valid Coverage</th>
                    <th className="py-2 px-2">LST Mean</th>
                    <th className="py-2 px-2">LST Min / Max</th>
                    <th className="py-2 px-2">NDVI</th>
                    <th className="py-2 px-2">NDBI</th>
                    <th className="py-2 px-2">Quality Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/10">
                  {[...data.reference_2023, ...data.historical_2024_2026].map((r) => (
                    <tr key={`${r.category}-${r.date}`} className="hover:bg-white/[0.04]">
                      <td className="py-2 px-2 font-mono font-bold">{r.date}</td>
                      <td className="py-2 px-2 text-[11px]">{r.category === 'reference_2023' ? '2023 Ref' : '24–26 Hist'}</td>
                      <td className="py-2 px-2">{r.sensor}</td>
                      <td className="py-2 px-2">{r.season}</td>
                      <td className="py-2 px-2 font-mono">
                        {r.valid_coverage_pct.toFixed(2)}% ({r.valid_pixels.toLocaleString()} px)
                      </td>
                      <td className="py-2 px-2 font-mono font-bold text-orange-300">
                        {r.lst_mean_celsius != null ? `${r.lst_mean_celsius.toFixed(2)} °C` : 'No Data'}
                      </td>
                      <td className="py-2 px-2 font-mono text-[11px]">
                        {r.lst_min_celsius != null && r.lst_max_celsius != null
                          ? `${r.lst_min_celsius.toFixed(1)} / ${r.lst_max_celsius.toFixed(1)} °C`
                          : 'No Data'}
                        {r.cloud_edge_anomaly && (
                          <span className="ml-1 text-[9px] px-1 py-0.5 rounded bg-amber-500/20 text-amber-300">
                            Cloud-edge min
                          </span>
                        )}
                      </td>
                      <td className="py-2 px-2 font-mono text-emerald-300">
                        {r.ndvi_mean != null ? r.ndvi_mean.toFixed(4) : 'No Data'}
                      </td>
                      <td className="py-2 px-2 font-mono text-amber-300">
                        {r.ndbi_mean != null ? r.ndbi_mean.toFixed(4) : 'No Data'}
                      </td>
                      <td className="py-2 px-2">
                        <span
                          className={`text-[10px] px-2 py-0.5 rounded font-semibold ${
                            r.coverage_status === 'adequate_coverage'
                              ? 'bg-emerald-500/15 text-emerald-300'
                              : r.coverage_status === 'partial_coverage'
                              ? 'bg-amber-500/20 text-amber-300'
                              : 'bg-red-500/20 text-red-300'
                          }`}
                        >
                          {r.coverage_status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </div>
  );
};
