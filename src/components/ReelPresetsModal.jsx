import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  CheckCircle2,
  ExternalLink,
  Film,
  GitCompare,
  Link2,
  Play,
  Search,
  Sparkles,
  X,
  XCircle,
} from 'lucide-react';
import {
  DRIVE_LIBRARY_URL,
  REEL_DOMAINS,
  REEL_PRESETS,
} from '../data/reelPresets.js';
import { MODULE_MAP } from '../registry/modules.js';

function tierBadgeClass(tier = '') {
  if (tier.includes('v6.0 Real-Lab') || tier.includes('v5.7 Real-Lab')) {
    return 'bg-[#ddbb83]/18 text-[#f2d69f] border-[#ddbb83]/50';
  }
  if (tier.includes('v5.7') || tier.includes('v5.6')) {
    return 'bg-[#53d1cc]/14 text-[#6edcd8] border-[#53d1cc]/40';
  }
  if (tier.includes('Upcoming')) {
    return 'bg-purple-500/18 text-purple-300 border-purple-400/45';
  }
  return 'bg-white/[0.05] text-slate-400 border-white/15';
}

export default function ReelPresetsModal({
  activeReelId = null,
  activeReelMode = null,
  onClose,
  onLoadPreset,
  onCopyPresetLink,
}) {
  const [query, setQuery] = useState('');
  const [domain, setDomain] = useState('All');
  const [featuredOnly, setFeaturedOnly] = useState(false);
  const inputRef = useRef(null);

  useEffect(() => {
    inputRef.current?.focus();
    const onKey = (e) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onClose]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return REEL_PRESETS.filter((p) => {
      if (featuredOnly && !p.featured) return false;
      if (domain !== 'All' && p.domain !== domain) return false;
      if (!q) return true;
      const mod = MODULE_MAP[p.moduleId];
      const hay = [
        `#${p.reelNumber}`,
        `reel ${p.reelNumber}`,
        p.presetCode,
        p.summary,
        p.domain,
        p.tier,
        p.failMetric,
        p.fixedMetric,
        mod?.tabLabel || '',
        mod?.standard || '',
      ]
        .join(' ')
        .toLowerCase();
      return hay.includes(q);
    });
  }, [query, domain, featuredOnly]);

  return (
    <div
      className="fixed inset-0 z-[85] bg-black/78 backdrop-blur-sm flex items-center justify-center p-3 sm:p-4"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="w-full max-w-5xl bg-[#10161e] border border-[rgba(146,165,185,0.25)] rounded-2xl shadow-[0_24px_80px_rgba(0,0,0,0.7)] overflow-hidden flex flex-col max-h-[88vh]">
        {/* Header */}
        <div className="flex flex-wrap items-center justify-between gap-2 px-5 py-3.5 bg-[#0b1119] border-b border-[rgba(146,165,185,0.2)]">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="w-8 h-8 rounded-lg bg-[#ddbb83]/15 border border-[#ddbb83]/45 flex items-center justify-center text-[#ddbb83] shrink-0">
              <Film className="w-4 h-4" />
            </div>
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <h2 className="text-[14.5px] font-bold text-white truncate">
                  SMTInsider Reel Presets
                </h2>
                <span className="font-mono text-[10px] font-bold px-2 py-0.5 rounded-full bg-[#53d1cc]/15 text-[#6edcd8] border border-[#53d1cc]/40">
                  {REEL_PRESETS.length} Reels · 1-Click Load
                </span>
              </div>
              <p className="text-[11px] text-slate-400 truncate">
                Load exact FAIL &amp; FIXED parameters from every SMTInsider video, test your own board, or pin A/B diff.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <a
              href={DRIVE_LIBRARY_URL}
              target="_blank"
              rel="noopener noreferrer"
              className="px-2.5 py-1.5 rounded-lg text-[11px] font-medium bg-[#141d28] border border-[rgba(146,165,185,0.24)] text-[#6edcd8] hover:border-[#53d1cc]/60 hover:text-white inline-flex items-center gap-1.5 transition"
            >
              <ExternalLink className="w-3.5 h-3.5" />
              Drive Video Library
            </a>
            <button
              type="button"
              onClick={onClose}
              aria-label="Close Reel Presets"
              className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-white/[0.06] transition"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Search + Domain Filter Bar */}
        <div className="px-5 py-3 bg-[#0d131b] border-b border-[rgba(146,165,185,0.16)] space-y-2.5">
          <div className="flex flex-wrap items-center gap-2">
            <div className="relative flex-1 min-w-[220px]">
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
              <input
                ref={inputRef}
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search #24, BGA, Buck, EMI slot, 112G PAM4, Creepage, Annular ring..."
                className="w-full pl-9 pr-3 py-1.5 rounded-lg bg-[#090e15] border border-[rgba(146,165,185,0.22)] text-[12px] text-white placeholder:text-slate-500 focus:outline-none focus:border-[#53d1cc]"
              />
            </div>

            <button
              type="button"
              onClick={() => setFeaturedOnly((v) => !v)}
              className={`px-2.5 py-1.5 rounded-lg text-[11px] font-medium border inline-flex items-center gap-1.5 transition ${
                featuredOnly
                  ? 'bg-[#ddbb83]/20 border-[#ddbb83]/60 text-[#f2d69f]'
                  : 'bg-[#111820] border-[rgba(146,165,185,0.2)] text-slate-300 hover:border-[#ddbb83]/45'
              }`}
            >
              <Sparkles className="w-3.5 h-3.5" />
              Flagship v5.7 / v6.0
            </button>

            <span className="font-mono text-[10.5px] text-slate-400 ml-auto">
              Showing {filtered.length} / {REEL_PRESETS.length}
            </span>
          </div>

          <div className="flex items-center gap-1.5 flex-wrap">
            {REEL_DOMAINS.map((d) => {
              const active = domain === d;
              return (
                <button
                  key={d}
                  type="button"
                  onClick={() => setDomain(d)}
                  className={`px-2.5 py-1 rounded-full text-[11px] font-medium border transition ${
                    active
                      ? 'bg-[#53d1cc]/18 border-[#53d1cc]/60 text-[#6edcd8]'
                      : 'bg-[#111820] border-[rgba(146,165,185,0.18)] text-slate-400 hover:text-white hover:border-slate-500'
                  }`}
                >
                  {d}
                </button>
              );
            })}
          </div>
        </div>

        {/* Preset Cards Grid */}
        <div className="p-4 sm:p-5 overflow-y-auto grid grid-cols-1 md:grid-cols-2 gap-3 bg-[#0b1017]">
          {filtered.map((preset) => {
            const mod = MODULE_MAP[preset.moduleId];
            const isLoaded = activeReelId === preset.id;
            return (
              <div
                key={preset.id}
                className={`rounded-xl border p-3.5 flex flex-col justify-between gap-3 transition ${
                  isLoaded
                    ? 'bg-[#131e2b] border-[#53d1cc]/65 shadow-[0_0_0_1px_rgba(83,209,204,0.25)]'
                    : 'bg-[#111820] border-[rgba(146,165,185,0.18)] hover:border-[rgba(146,165,185,0.38)]'
                }`}
              >
                <div className="space-y-2">
                  {/* Top Meta Row */}
                  <div className="flex items-center justify-between gap-2 flex-wrap">
                    <div className="flex items-center gap-1.5 flex-wrap">
                      <span className="font-mono text-[10.5px] font-bold px-2 py-0.5 rounded bg-[#080d14] border border-[rgba(146,165,185,0.28)] text-white">
                        #{String(preset.reelNumber).padStart(2, '0')}
                      </span>
                      <span
                        className={`font-mono text-[9.5px] font-semibold px-2 py-0.5 rounded border ${tierBadgeClass(
                          preset.tier
                        )}`}
                      >
                        {preset.tier}
                      </span>
                      <span className="font-mono text-[10px] text-slate-400">
                        {preset.duration}
                      </span>
                    </div>

                    <span className="font-mono text-[10px] text-[#53d1cc] bg-[#53d1cc]/10 border border-[#53d1cc]/25 px-2 py-0.5 rounded truncate max-w-[180px]">
                      {mod?.tabLabel || preset.moduleId}
                    </span>
                  </div>

                  {/* Title & Summary */}
                  <div>
                    <div className="flex items-center gap-2">
                      <h3 className="text-[13px] font-bold text-white leading-snug">
                        {preset.presetCode}
                      </h3>
                      {isLoaded && (
                        <span className="font-mono text-[9px] font-bold uppercase px-1.5 py-0.5 rounded bg-[#53d1cc]/20 text-[#6edcd8] border border-[#53d1cc]/50">
                          Loaded ({activeReelMode || 'fail'})
                        </span>
                      )}
                    </div>
                    <p className="text-[11.5px] text-slate-300/90 mt-1 leading-relaxed">
                      {preset.summary}
                    </p>
                  </div>

                  {/* Fail vs Fixed Comparison Strip */}
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5 font-mono text-[10px]">
                    <div className="rounded-lg px-2.5 py-1.5 bg-[#f44336]/10 border border-[#f44336]/30 text-[#fca5a5] flex items-start gap-1.5">
                      <XCircle className="w-3.5 h-3.5 text-[#f87171] shrink-0 mt-0.5" />
                      <span className="leading-snug">{preset.failMetric}</span>
                    </div>
                    <div className="rounded-lg px-2.5 py-1.5 bg-[#4caf50]/10 border border-[#4caf50]/30 text-[#86efac] flex items-start gap-1.5">
                      <CheckCircle2 className="w-3.5 h-3.5 text-[#4ade80] shrink-0 mt-0.5" />
                      <span className="leading-snug">{preset.fixedMetric}</span>
                    </div>
                  </div>
                </div>

                {/* Action Footer */}
                <div className="flex items-center flex-wrap gap-1.5 pt-2 border-t border-[rgba(146,165,185,0.14)]">
                  <button
                    type="button"
                    onClick={() => onLoadPreset(preset, 'fail')}
                    className="px-2.5 py-1.5 rounded-lg text-[11px] font-semibold bg-[#f44336]/15 hover:bg-[#f44336]/25 border border-[#f44336]/45 text-[#fecaca] inline-flex items-center gap-1 transition cursor-pointer"
                    title="Load exact broken board parameters shown in Acts 1–3"
                  >
                    <Play className="w-3 h-3" />
                    Load FAIL
                  </button>

                  <button
                    type="button"
                    onClick={() => onLoadPreset(preset, 'fixed')}
                    className="px-2.5 py-1.5 rounded-lg text-[11px] font-semibold bg-[#4caf50]/15 hover:bg-[#4caf50]/25 border border-[#4caf50]/45 text-[#bbf7d0] inline-flex items-center gap-1 transition cursor-pointer"
                    title="Load verified Act 4 fixed board parameters"
                  >
                    <CheckCircle2 className="w-3 h-3" />
                    Load FIXED
                  </button>

                  <button
                    type="button"
                    onClick={() => onLoadPreset(preset, 'ab')}
                    className="px-2.5 py-1.5 rounded-lg text-[11px] font-semibold bg-[#53d1cc]/14 hover:bg-[#53d1cc]/24 border border-[#53d1cc]/45 text-[#6edcd8] inline-flex items-center gap-1 transition cursor-pointer"
                    title="Pin FAIL as Design A, load FIXED as live Design B, and open A/B Diff"
                  >
                    <GitCompare className="w-3 h-3" />
                    A/B Diff
                  </button>

                  <div className="ml-auto flex items-center gap-1">
                    <button
                      type="button"
                      onClick={() => onCopyPresetLink(preset)}
                      className="px-2 py-1.5 rounded-lg text-[10.5px] font-mono bg-[#0b1119] hover:bg-[#172231] border border-[rgba(146,165,185,0.22)] text-slate-300 hover:text-white inline-flex items-center gap-1 transition cursor-pointer"
                      title={`Copy deep link ?reel=${String(preset.reelNumber).padStart(2, '0')}&mode=fail`}
                    >
                      <Link2 className="w-3 h-3 text-[#ddbb83]" />
                      ?reel={String(preset.reelNumber).padStart(2, '0')}
                    </button>

                    {preset.videoUrl && (
                      <a
                        href={preset.videoUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="px-2 py-1.5 rounded-lg text-[10.5px] font-medium bg-[#0b1119] hover:bg-[#172231] border border-[rgba(146,165,185,0.22)] text-[#ddbb83] hover:text-white inline-flex items-center gap-1 transition"
                        title="Open video master on Google Drive"
                      >
                        <ExternalLink className="w-3 h-3" />
                        Watch
                      </a>
                    )}
                  </div>
                </div>
              </div>
            );
          })}

          {filtered.length === 0 && (
            <div className="col-span-full py-12 text-center text-slate-400 text-[13px]">
              No SMTInsider Reels match &ldquo;{query}&rdquo;. Try searching <span className="font-mono text-[#53d1cc]">#24</span>, <span className="font-mono text-[#53d1cc]">Buck</span>, <span className="font-mono text-[#53d1cc]">EMI</span>, or <span className="font-mono text-[#53d1cc]">PAM4</span>.
            </div>
          )}
        </div>

        {/* Footer tip */}
        <div className="px-5 py-2.5 bg-[#090e15] border-t border-[rgba(146,165,185,0.16)] flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-400">
          <span>
            Deep-link any video description directly to a live board:{' '}
            <code className="font-mono text-[#ddbb83]">?reel=24&amp;mode=fail</code> ·{' '}
            <code className="font-mono text-[#53d1cc]">?reel=07&amp;mode=ab</code>
          </span>
          <span className="font-mono text-[10.5px] text-slate-500">
            Shortcut: Alt+R · Esc to close
          </span>
        </div>
      </div>
    </div>
  );
}
