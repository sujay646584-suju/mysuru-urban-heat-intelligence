import React, { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../services/api';
import { WardSummaryItem } from '../types';
import {
  Search,
  Award,
  Flame,
  Trees,
  Building2,
  ArrowUpDown,
  FileText,
  Info,
  CheckSquare,
  Square,
  Loader2,
  AlertTriangle,
} from 'lucide-react';

type SortField =
  | 'rank_persistent_hotspot_pct'
  | 'rank_mean_lst'
  | 'rank_lowest_ndvi'
  | 'rank_highest_ndbi'
  | 'rank_rf_hotspot_pct'
  | 'rank_gi_hot99_pct'
  | 'ward_no';

export const WardComparisonPage: React.FC = () => {
  const [wards, setWards] = useState<WardSummaryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState('');
  const [sortBy, setSortBy] = useState<SortField>('rank_persistent_hotspot_pct');
  const [selectedWardNos, setSelectedWardNos] = useState<number[]>([33, 21, 51]);

  useEffect(() => {
    let active = true;
    setLoading(true);
    api
      .getWardSummaries()
      .then((res) => {
        if (!active) return;
        setWards(res.wards || []);
        setError(null);
      })
      .catch((err) => {
        if (!active) return;
        setError(err?.userMessage || 'Failed to load 65 ward intelligence profiles.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const filteredWards = useMemo(() => {
    const q = search.trim().toLowerCase();
    const list = q
      ? wards.filter(
          (w) =>
            String(w.ward_no).includes(q) ||
            w.ward_name.toLowerCase().includes(q) ||
            String(w.kgis_ward_id).includes(q)
        )
      : [...wards];
    list.sort((a, b) => Number(a[sortBy]) - Number(b[sortBy]));
    return list;
  }, [wards, search, sortBy]);

  const comparedWards = useMemo(
    () => wards.filter((w) => selectedWardNos.includes(w.ward_no)),
    [wards, selectedWardNos]
  );

  const toggleSelectWard = (wardNo: number) => {
    setSelectedWardNos((prev) => {
      if (prev.includes(wardNo)) {
        return prev.length > 1 ? prev.filter((x) => x !== wardNo) : prev;
      }
      if (prev.length >= 6) return [...prev.slice(1), wardNo];
      return [...prev, wardNo];
    });
  };

  return (
    <div className="h-full w-full overflow-y-auto p-4 sm:p-6 lg:p-8 space-y-6 max-w-7xl mx-auto text-[#F5F7FB] relative z-10">
      {/* Header */}
      <section className="liquid-glass-slab rounded-2xl p-6 border border-white/16 space-y-2">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <span className="text-[11px] font-mono font-bold uppercase px-2.5 py-0.5 rounded-full bg-[#19D3C5]/15 text-[#19D3C5] border border-[#19D3C5]/30">
              65 MCC Wards · KGIS Cadastre
            </span>
            <h1 className="text-2xl sm:text-3xl font-extrabold mt-2">
              Ward Comparison &amp; Ranking Dashboard
            </h1>
            <p className="text-xs sm:text-sm text-[#94A3B8] mt-1 max-w-3xl">
              Compare all 65 Mysuru City Corporation wards using validated Phase 8 environmental indicators and pandas <code className="text-[#19D3C5]">method=&quot;min&quot;</code> rankings.
            </p>
          </div>
          <Link
            to="/reports"
            className="px-3.5 py-2 rounded-xl bg-[#19D3C5]/15 hover:bg-[#19D3C5]/25 text-[#19D3C5] border border-[#19D3C5]/40 text-xs font-semibold flex items-center gap-1.5 transition"
          >
            <FileText className="w-4 h-4" />
            <span>Open Ward Reports &amp; Export</span>
          </Link>
        </div>

        {/* Scientific Ranking Caveat */}
        <div className="p-3 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-200 text-xs flex items-start gap-2 mt-2">
          <Info className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
          <span>
            <strong>Ranking Direction &amp; Scope:</strong> Rank #1 indicates the highest thermal stress (highest LST, highest NDBI, highest hotspot persistence) or lowest vegetation index (lowest NDVI). Lower LST/NDBI/persistence and higher NDVI are desirable for heat mitigation, but <strong>a lower NDVI or higher LST is NOT a definitive measure of a ward&apos;s overall liveability</strong>.
          </span>
        </div>
      </section>

      {loading && (
        <div className="liquid-glass-slab rounded-2xl p-12 flex items-center justify-center gap-3 text-sm text-[#A8B5C9]">
          <Loader2 className="w-5 h-5 animate-spin text-[#19D3C5]" />
          <span>Loading 65 MCC ward profiles...</span>
        </div>
      )}

      {error && (
        <div className="liquid-glass-slab rounded-2xl p-6 border border-red-500/40 text-red-300 flex items-center gap-2 text-sm">
          <AlertTriangle className="w-5 h-5 text-red-400" />
          <span>{error}</span>
        </div>
      )}

      {!loading && !error && (
        <>
          {/* Multi-Ward Comparison Charts */}
          <section className="liquid-glass-slab rounded-2xl p-5 border border-white/15 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="text-sm font-bold uppercase tracking-wider text-[#F5F7FB] flex items-center gap-2">
                  <Award className="w-4 h-4 text-[#19D3C5]" />
                  <span>Side-by-Side Ward Comparison ({comparedWards.length} selected, max 6)</span>
                </h2>
                <p className="text-[11px] text-[#8291A8]">
                  Select any 2 or more wards from the table below to compare LST, vegetation, imperviousness, and persistence.
                </p>
              </div>
              <div className="flex flex-wrap gap-1.5">
                {comparedWards.map((w) => (
                  <button
                    key={w.ward_no}
                    onClick={() => toggleSelectWard(w.ward_no)}
                    className="px-2.5 py-1 rounded-lg bg-[#19D3C5]/15 text-[#19D3C5] border border-[#19D3C5]/40 text-xs font-semibold hover:bg-[#19D3C5]/25 transition cursor-pointer"
                    title="Click to remove from comparison"
                  >
                    Ward {w.ward_no}: {w.ward_name} ×
                  </button>
                ))}
              </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              {/* Chart 1: Mean LST (°C) */}
              <div className="bg-white/[0.03] p-4 rounded-xl border border-white/10 space-y-2.5">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-bold text-orange-400 flex items-center gap-1.5">
                    <Flame className="w-4 h-4" /> Mean Surface Temp (LST °C)
                  </span>
                  <span className="text-[10px] text-[#8291A8]">Lower is cooler</span>
                </div>
                <div className="space-y-2">
                  {comparedWards.map((w) => {
                    const pct = Math.min(100, Math.max(10, ((w.mean_lst_celsius - 30) / 12) * 100));
                    return (
                      <div key={w.ward_no} className="space-y-1 text-xs">
                        <div className="flex justify-between">
                          <span className="text-[#D1D9E6] truncate max-w-[240px]">
                            W{w.ward_no} · {w.ward_name}
                          </span>
                          <span className="font-mono font-bold text-orange-300">
                            {w.mean_lst_celsius.toFixed(2)} °C (Rank #{w.rank_mean_lst})
                          </span>
                        </div>
                        <div className="h-2 rounded-full bg-white/10 overflow-hidden">
                          <div className="h-full bg-gradient-to-r from-amber-400 to-red-500 rounded-full" style={{ width: `${pct}%` }} />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Chart 2: Persistent Hotspot % */}
              <div className="bg-white/[0.03] p-4 rounded-xl border border-white/10 space-y-2.5">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-bold text-red-400 flex items-center gap-1.5">
                    <Flame className="w-4 h-4" /> Persistent Hotspot Share (% of Ward)
                  </span>
                  <span className="text-[10px] text-[#8291A8]">Lower is desirable</span>
                </div>
                <div className="space-y-2">
                  {comparedWards.map((w) => (
                    <div key={w.ward_no} className="space-y-1 text-xs">
                      <div className="flex justify-between">
                        <span className="text-[#D1D9E6] truncate max-w-[240px]">
                          W{w.ward_no} · {w.ward_name}
                        </span>
                        <span className="font-mono font-bold text-red-300">
                          {w.persistent_hotspot_pct.toFixed(2)}% (Rank #{w.rank_persistent_hotspot_pct})
                        </span>
                      </div>
                      <div className="h-2 rounded-full bg-white/10 overflow-hidden">
                        <div className="h-full bg-red-500 rounded-full" style={{ width: `${Math.max(2, w.persistent_hotspot_pct)}%` }} />
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Chart 3: Mean NDVI */}
              <div className="bg-white/[0.03] p-4 rounded-xl border border-white/10 space-y-2.5">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-bold text-emerald-400 flex items-center gap-1.5">
                    <Trees className="w-4 h-4" /> Mean NDVI (Vegetation Index)
                  </span>
                  <span className="text-[10px] text-[#8291A8]">Higher = denser canopy</span>
                </div>
                <div className="space-y-2">
                  {comparedWards.map((w) => (
                    <div key={w.ward_no} className="space-y-1 text-xs">
                      <div className="flex justify-between">
                        <span className="text-[#D1D9E6] truncate max-w-[240px]">
                          W{w.ward_no} · {w.ward_name}
                        </span>
                        <span className="font-mono font-bold text-emerald-300">
                          {w.mean_ndvi.toFixed(4)} (Low-Veg Rank #{w.rank_lowest_ndvi})
                        </span>
                      </div>
                      <div className="h-2 rounded-full bg-white/10 overflow-hidden">
                        <div className="h-full bg-emerald-500 rounded-full" style={{ width: `${Math.min(100, Math.max(4, w.mean_ndvi * 160))}%` }} />
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Chart 4: Built Area % & Mean NDBI */}
              <div className="bg-white/[0.03] p-4 rounded-xl border border-white/10 space-y-2.5">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-bold text-amber-400 flex items-center gap-1.5">
                    <Building2 className="w-4 h-4" /> Built-Up Domain % &amp; Mean NDBI
                  </span>
                  <span className="text-[10px] text-[#8291A8]">Lower NDBI = less impervious</span>
                </div>
                <div className="space-y-2">
                  {comparedWards.map((w) => (
                    <div key={w.ward_no} className="space-y-1 text-xs">
                      <div className="flex justify-between">
                        <span className="text-[#D1D9E6] truncate max-w-[220px]">
                          W{w.ward_no} · {w.ward_name}
                        </span>
                        <span className="font-mono font-bold text-amber-300">
                          {w.built_area_pct.toFixed(1)}% built · NDBI {w.mean_ndbi.toFixed(4)}
                        </span>
                      </div>
                      <div className="h-2 rounded-full bg-white/10 overflow-hidden">
                        <div className="h-full bg-amber-500 rounded-full" style={{ width: `${Math.min(100, w.built_area_pct)}%` }} />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </section>

          {/* Search, Sort & 65-Ward Table */}
          <section className="liquid-glass-slab rounded-2xl p-5 border border-white/15 space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div className="relative flex-1 max-w-md">
                <Search className="w-4 h-4 text-[#8291A8] absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search by ward number, ward name, or KGIS ID..."
                  className="w-full pl-9 pr-3 py-2 rounded-xl bg-white/[0.06] border border-white/15 text-xs text-[#F5F7FB] placeholder:text-[#8291A8] focus:outline-none focus:ring-1 focus:ring-[#19D3C5]"
                />
              </div>

              <div className="flex items-center gap-2 text-xs">
                <ArrowUpDown className="w-3.5 h-3.5 text-[#19D3C5]" />
                <span className="text-[#8291A8]">Rank / Sort by:</span>
                <select
                  value={sortBy}
                  onChange={(e) => setSortBy(e.target.value as SortField)}
                  className="bg-white/[0.06] border border-white/15 rounded-xl px-3 py-1.5 text-xs text-[#F5F7FB] focus:outline-none focus:ring-1 focus:ring-[#19D3C5]"
                >
                  <option value="rank_persistent_hotspot_pct" className="bg-[#030611]">Persistent Hotspot % (Rank 1 = highest)</option>
                  <option value="rank_mean_lst" className="bg-[#030611]">Mean LST °C (Rank 1 = hottest)</option>
                  <option value="rank_lowest_ndvi" className="bg-[#030611]">Lowest NDVI (Rank 1 = least canopy)</option>
                  <option value="rank_highest_ndbi" className="bg-[#030611]">Highest NDBI (Rank 1 = most impervious)</option>
                  <option value="rank_rf_hotspot_pct" className="bg-[#030611]">RF Hotspot % Built (Rank 1 = highest)</option>
                  <option value="rank_gi_hot99_pct" className="bg-[#030611]">Gi* 99% Hot Cluster % (Rank 1 = largest)</option>
                  <option value="ward_no" className="bg-[#030611]">Ward Number (1–65)</option>
                </select>
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs border-collapse">
                <thead>
                  <tr className="border-b border-white/15 text-[#8291A8] uppercase text-[10px]">
                    <th className="py-2.5 px-2">Compare</th>
                    <th className="py-2.5 px-2">Ward</th>
                    <th className="py-2.5 px-2">Area (km²)</th>
                    <th className="py-2.5 px-2">Mean LST</th>
                    <th className="py-2.5 px-2">NDVI</th>
                    <th className="py-2.5 px-2">NDBI</th>
                    <th className="py-2.5 px-2">RF Hotspot %</th>
                    <th className="py-2.5 px-2">Persistent %</th>
                    <th className="py-2.5 px-2">Gi* 99%</th>
                    <th className="py-2.5 px-2 text-right">Profile</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/10">
                  {filteredWards.map((w) => {
                    const isSelected = selectedWardNos.includes(w.ward_no);
                    return (
                      <tr key={w.ward_no} className={`hover:bg-white/[0.04] transition-colors ${isSelected ? 'bg-[#19D3C5]/[0.06]' : ''}`}>
                        <td className="py-2 px-2">
                          <button
                            onClick={() => toggleSelectWard(w.ward_no)}
                            className="text-[#19D3C5] hover:opacity-80 cursor-pointer"
                            aria-label={`Toggle Ward ${w.ward_no} comparison`}
                          >
                            {isSelected ? <CheckSquare className="w-4 h-4" /> : <Square className="w-4 h-4 text-[#8291A8]" />}
                          </button>
                        </td>
                        <td className="py-2 px-2">
                          <div className="font-bold text-[#F5F7FB]">
                            #{w.ward_no} · {w.ward_name}
                          </div>
                          <div className="text-[10px] text-[#8291A8] font-mono">
                            KGIS {w.kgis_ward_id} · {w.built_area_pct.toFixed(1)}% built
                          </div>
                        </td>
                        <td className="py-2 px-2 font-mono">{w.vector_area_km2.toFixed(3)}</td>
                        <td className="py-2 px-2 font-mono">
                          <span className="text-orange-300 font-bold">{w.mean_lst_celsius.toFixed(2)}°C</span>
                          <span className="block text-[10px] text-[#8291A8]">Rank #{w.rank_mean_lst}</span>
                        </td>
                        <td className="py-2 px-2 font-mono">
                          <span className="text-emerald-300 font-bold">{w.mean_ndvi.toFixed(4)}</span>
                          <span className="block text-[10px] text-[#8291A8]">Rank #{w.rank_lowest_ndvi}</span>
                        </td>
                        <td className="py-2 px-2 font-mono">
                          <span className="text-amber-300 font-bold">{w.mean_ndbi.toFixed(4)}</span>
                          <span className="block text-[10px] text-[#8291A8]">Rank #{w.rank_highest_ndbi}</span>
                        </td>
                        <td className="py-2 px-2 font-mono">
                          <span>{w.rf_hotspot_pct_built.toFixed(1)}%</span>
                          <span className="block text-[10px] text-[#8291A8]">Rank #{w.rank_rf_hotspot_pct}</span>
                        </td>
                        <td className="py-2 px-2 font-mono">
                          <span className="text-red-300 font-bold">{w.persistent_hotspot_pct.toFixed(2)}%</span>
                          <span className="block text-[10px] text-[#8291A8]">Rank #{w.rank_persistent_hotspot_pct}</span>
                        </td>
                        <td className="py-2 px-2 font-mono">
                          <span>{w.gi_star_hot99_pct.toFixed(1)}%</span>
                          <span className="block text-[10px] text-[#8291A8]">Rank #{w.rank_gi_hot99_pct}</span>
                        </td>
                        <td className="py-2 px-2 text-right">
                          <Link
                            to={`/reports?ward=${w.ward_no}`}
                            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-white/[0.06] hover:bg-[#19D3C5]/20 text-[#19D3C5] border border-white/15 text-[11px] font-semibold transition"
                          >
                            <FileText className="w-3 h-3" />
                            <span>Report</span>
                          </Link>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </div>
  );
};
