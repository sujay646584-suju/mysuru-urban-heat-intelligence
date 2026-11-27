import React from 'react';
import { useAppStore } from '../../store/useAppStore';
import { OBSERVATION_DATES, REFERENCE_2023_DATES, HISTORICAL_LANDSAT_DATES } from '../../config/constants';
import { Calendar, Play, Pause, ChevronLeft, ChevronRight } from 'lucide-react';

export const TimelineSlider: React.FC = () => {
  const { selectedDate, setSelectedDate, backendConnected, addToast } = useAppStore();
  const [isPlaying, setIsPlaying] = React.useState(false);
  const [datasetFilter, setDatasetFilter] = React.useState<'all' | 'reference' | 'historical'>('all');

  const visibleDates = React.useMemo(() => {
    if (datasetFilter === 'reference') return REFERENCE_2023_DATES;
    if (datasetFilter === 'historical') return HISTORICAL_LANDSAT_DATES;
    return OBSERVATION_DATES;
  }, [datasetFilter]);

  const currentIndex = visibleDates.findIndex((d) => d.date === selectedDate);
  const currentItem = OBSERVATION_DATES.find((d) => d.date === selectedDate);

  const handleSelectDate = (date: string) => {
    setSelectedDate(date);
    if (!backendConnected) {
      addToast({
        type: 'warning',
        title: 'Offline Date Selection',
        message: `Date updated to ${date}. Start FastAPI server for live satellite tiles & statistics.`,
      });
    }
  };

  const handlePrev = () => {
    if (currentIndex > 0) {
      handleSelectDate(visibleDates[currentIndex - 1].date);
    }
  };

  const handleNext = () => {
    if (currentIndex < visibleDates.length - 1) {
      handleSelectDate(visibleDates[currentIndex + 1].date);
    }
  };

  React.useEffect(() => {
    let interval: NodeJS.Timeout;
    if (isPlaying && backendConnected) {
      interval = setInterval(() => {
        const nextIndex = (currentIndex + 1) % visibleDates.length;
        setSelectedDate(visibleDates[nextIndex].date);
      }, 2000);
    } else if (isPlaying && !backendConnected) {
      setIsPlaying(false);
      addToast({
        type: 'warning',
        title: 'Playback Paused',
        message: 'Timeline playback paused because analysis server is offline.',
      });
    }
    return () => clearInterval(interval);
  }, [isPlaying, currentIndex, backendConnected, setSelectedDate, addToast, visibleDates]);

  // Format date display: e.g., '2023-04-01' -> '01 Apr 23'
  const formatDateLabel = (dateStr: string) => {
    const parts = dateStr.split('-');
    if (parts.length !== 3) return dateStr;
    const monthNames = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    const mIdx = parseInt(parts[1], 10) - 1;
    const yr = parts[0].slice(2);
    return `${parts[2]} ${monthNames[mIdx] || parts[1]} '${yr}`;
  };

  return (
    <div className="liquid-glass-slab rounded-2xl p-2 sm:p-2.5 flex items-center space-x-1.5 sm:space-x-3 select-none max-w-full shadow-2xl border border-white/16 backdrop-blur-2xl">
      {/* Play / Pause Toggle */}
      <button
        onClick={() => setIsPlaying(!isPlaying)}
        className="w-7 h-7 sm:w-8 sm:h-8 rounded-xl liquid-glass-chip text-[#19D3C5] flex items-center justify-center hover:bg-white/10 focus-visible:ring-2 focus-visible:ring-[#19D3C5] focus-visible:outline-hidden transition-colors shadow-2xs shrink-0 cursor-pointer"
        title={isPlaying ? 'Pause Timeline Playback' : 'Start Timeline Playback'}
        aria-label={isPlaying ? 'Pause Timeline Playback' : 'Start Timeline Playback'}
        aria-pressed={isPlaying}
      >
        {isPlaying ? <Pause className="w-3.5 h-3.5 sm:w-4 sm:h-4" /> : <Play className="w-3.5 h-3.5 sm:w-4 sm:h-4 ml-0.5" />}
      </button>

      {/* Dataset Filter Selector */}
      <div className="flex items-center space-x-1 border-r border-white/10 pr-1.5 shrink-0">
        <button
          onClick={() => {
            setDatasetFilter('reference');
            if (!REFERENCE_2023_DATES.some(d => d.date === selectedDate)) {
              handleSelectDate(REFERENCE_2023_DATES[0].date);
            }
          }}
          className={`px-1.5 py-0.5 rounded text-[10px] font-medium transition-colors cursor-pointer ${
            datasetFilter === 'reference' ? 'bg-[#19D3C5]/20 text-[#19D3C5] border border-[#19D3C5]/40' : 'text-[#8291A8] hover:text-[#F5F7FB]'
          }`}
          title="2023 Reference Observations"
        >
          '23 Ref
        </button>
        <button
          onClick={() => {
            setDatasetFilter('historical');
            if (!HISTORICAL_LANDSAT_DATES.some(d => d.date === selectedDate)) {
              handleSelectDate(HISTORICAL_LANDSAT_DATES[0].date);
            }
          }}
          className={`px-1.5 py-0.5 rounded text-[10px] font-medium transition-colors cursor-pointer ${
            datasetFilter === 'historical' ? 'bg-[#19D3C5]/20 text-[#19D3C5] border border-[#19D3C5]/40' : 'text-[#8291A8] hover:text-[#F5F7FB]'
          }`}
          title="2024-2026 Historical Study Observations"
        >
          '24-'26 Hist
        </button>
        <button
          onClick={() => setDatasetFilter('all')}
          className={`px-1.5 py-0.5 rounded text-[10px] font-medium transition-colors cursor-pointer ${
            datasetFilter === 'all' ? 'bg-[#19D3C5]/20 text-[#19D3C5] border border-[#19D3C5]/40' : 'text-[#8291A8] hover:text-[#F5F7FB]'
          }`}
          title="All Observations"
        >
          All
        </button>
      </div>

      {/* Step Left / Right */}
      <div className="flex items-center space-x-0.5 sm:space-x-1 shrink-0">
        <button
          onClick={handlePrev}
          disabled={currentIndex <= 0}
          className="p-1 rounded-lg text-[#8291A8] hover:text-[#F5F7FB] focus-visible:ring-2 focus-visible:ring-[#19D3C5] focus-visible:outline-hidden disabled:opacity-30 disabled:hover:text-[#8291A8] transition-colors cursor-pointer"
          title="Previous Observation"
          aria-label="Previous Observation"
        >
          <ChevronLeft className="w-3.5 h-3.5 sm:w-4 sm:h-4" />
        </button>

        {/* Current Date Badge */}
        <div className="flex items-center space-x-1 sm:space-x-1.5 px-2 py-1 rounded-lg liquid-glass-chip font-mono text-[11px] sm:text-xs font-bold text-[#F5F7FB] shadow-2xs shrink-0">
          <Calendar className="w-3 h-3 sm:w-3.5 sm:h-3.5 text-[#8291A8]" />
          <span>{selectedDate}</span>
          <span className="text-[10px] font-sans font-medium text-[#19D3C5] px-1.5 py-0.2 rounded bg-white/[0.08] border border-white/15 hidden sm:inline">
            {currentItem?.satellite || 'Landsat'}
          </span>
          {currentItem?.category === 'historical_scene' && (
            <span className="text-[9px] font-sans font-medium text-amber-400 px-1 py-0.2 rounded bg-amber-400/10 border border-amber-400/20 hidden md:inline">
              Phase 5 Hist
            </span>
          )}
        </div>

        <button
          onClick={handleNext}
          disabled={currentIndex === -1 || currentIndex >= visibleDates.length - 1}
          className="p-1 rounded-lg text-[#8291A8] hover:text-[#F5F7FB] focus-visible:ring-2 focus-visible:ring-[#19D3C5] focus-visible:outline-hidden disabled:opacity-30 disabled:hover:text-[#8291A8] transition-colors cursor-pointer"
          title="Next Observation"
          aria-label="Next Observation"
        >
          <ChevronRight className="w-3.5 h-3.5 sm:w-4 sm:h-4" />
        </button>
      </div>

      {/* Discrete Timeline Nodes */}
      <div className="flex items-center space-x-2 pl-1.5 sm:pl-2 border-l border-white/10 overflow-x-auto min-w-0 max-w-[420px] scrollbar-thin" role="group" aria-label="Timeline dates">
        {visibleDates.map((item) => {
          const isSelected = item.date === selectedDate;
          const isHist = item.category === 'historical_scene';
          return (
            <button
              key={item.date}
              onClick={() => handleSelectDate(item.date)}
              className="group relative flex flex-col items-center py-0.5 focus-visible:ring-2 focus-visible:ring-[#19D3C5] focus-visible:outline-hidden rounded-md transition-all shrink-0 cursor-pointer"
              title={`${item.date} (${item.satellite} - ${isHist ? 'Historical' : '2023 Baseline'})`}
              aria-label={`Select observation date ${item.date}`}
              aria-pressed={isSelected}
            >
              <div
                className={`w-2.5 h-2.5 rounded-full border transition-all ${
                  isSelected
                    ? 'bg-[#19D3C5] border-[#19D3C5] scale-125 shadow-[0_0_8px_#19D3C5] ring-2 ring-[#19D3C5]/40'
                    : isHist
                    ? 'bg-amber-400/20 border-amber-400/40 group-hover:bg-amber-400/40'
                    : 'bg-white/10 border-white/20 group-hover:bg-white/20'
                }`}
              />
              <span className={`text-[9px] font-mono mt-0.5 whitespace-nowrap ${isSelected ? 'text-[#19D3C5] font-bold' : 'text-[#8291A8] group-hover:text-[#A8B5C9]'}`}>
                {formatDateLabel(item.date)}
              </span>
            </button>
          );
        })}
      </div>
    </div>
  );
};
