import React from 'react';
import {
  CheckCircle2,
  ExternalLink,
  Film,
  GitCompare,
  Play,
} from 'lucide-react';
import { getPresetsForModule, REEL_PRESETS } from '../data/reelPresets.js';

/**
 * Compact Product-Loop strip rendered directly above any calculator module that has
 * one or more companion SMTInsider engineering reels. Allows 1-click toggling between
 * the exact video FAIL (Before), FIXED (After), and A/B Compare states while the user
 * drags sliders to check their own board.
 */
export default function ActiveReelBanner({
  moduleId,
  activeReelId = null,
  activeReelMode = null,
  onLoadPreset,
  onOpenAllPresets,
}) {
  const matching = getPresetsForModule(moduleId);
  if (!matching.length) return null;

  const current =
    matching.find((p) => p.id === activeReelId) || matching[0];
  const isLoaded = activeReelId === current.id;

  return (
    <div className="no-print mb-3 rounded-xl bg-gradient-to-r from-[#121a26] via-[#101722] to-[#131b24] border border-[#ddbb83]/35 px-3 py-2 flex flex-wrap items-center justify-between gap-2 shadow-[0_8px_24px_rgba(0,0,0,0.22)]">
      <div className="flex items-center gap-2 min-w-0 flex-1">
        <span className="w-6 h-6 rounded-md bg-[#ddbb83]/15 border border-[#ddbb83]/45 text-[#ddbb83] flex items-center justify-center shrink-0">
          <Film className="w-3.5 h-3.5" />
        </span>

        <div className="min-w-0 flex items-center gap-2 flex-wrap">
          <span className="font-mono text-[9.5px] font-bold uppercase tracking-wider text-[#ddbb83] shrink-0">
            Video Preset
          </span>

          {matching.length > 1 ? (
            <select
              value={current.id}
              onChange={(e) => {
                const picked = matching.find((p) => p.id === e.target.value);
                if (picked) onLoadPreset(picked, 'fail');
              }}
              aria-label="Select SMTInsider video preset for this calculator"
              className="bg-[#0a1018] border border-[rgba(146,165,185,0.28)] rounded-md px-2 py-0.5 text-[11.5px] font-semibold text-white focus:outline-none focus:border-[#53d1cc] max-w-[260px]"
            >
              {matching.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.presetCode}
                </option>
              ))}
            </select>
          ) : (
            <span className="text-[12px] font-semibold text-white truncate">
              {current.presetCode}
            </span>
          )}

          {isLoaded && (
            <span
              className={`font-mono text-[9.5px] font-bold uppercase px-1.5 py-0.5 rounded border ${
                activeReelMode === 'fixed'
                  ? 'bg-[#4caf50]/15 text-[#86efac] border-[#4caf50]/40'
                  : activeReelMode === 'ab'
                  ? 'bg-[#53d1cc]/15 text-[#6edcd8] border-[#53d1cc]/45'
                  : 'bg-[#f44336]/15 text-[#fca5a5] border-[#f44336]/40'
              }`}
            >
              {activeReelMode === 'fixed'
                ? 'FIXED Loaded'
                : activeReelMode === 'ab'
                ? 'A/B Diff Active'
                : 'FAIL Loaded'}
            </span>
          )}
        </div>
      </div>

      <div className="flex items-center gap-1.5 flex-wrap">
        <button
          type="button"
          onClick={() => onLoadPreset(current, 'fail')}
          className={`px-2 py-1 rounded-md text-[10.5px] font-semibold border inline-flex items-center gap-1 transition cursor-pointer ${
            isLoaded && activeReelMode === 'fail'
              ? 'bg-[#f44336]/28 border-[#f87171] text-white'
              : 'bg-[#f44336]/12 border-[#f44336]/38 text-[#fecaca] hover:bg-[#f44336]/22'
          }`}
          title={current.failMetric}
        >
          <Play className="w-3 h-3" />
          FAIL
        </button>

        <button
          type="button"
          onClick={() => onLoadPreset(current, 'fixed')}
          className={`px-2 py-1 rounded-md text-[10.5px] font-semibold border inline-flex items-center gap-1 transition cursor-pointer ${
            isLoaded && activeReelMode === 'fixed'
              ? 'bg-[#4caf50]/28 border-[#4ade80] text-white'
              : 'bg-[#4caf50]/12 border-[#4caf50]/38 text-[#bbf7d0] hover:bg-[#4caf50]/22'
          }`}
          title={current.fixedMetric}
        >
          <CheckCircle2 className="w-3 h-3" />
          FIXED
        </button>

        <button
          type="button"
          onClick={() => onLoadPreset(current, 'ab')}
          className="px-2 py-1 rounded-md text-[10.5px] font-semibold bg-[#53d1cc]/12 hover:bg-[#53d1cc]/22 border border-[#53d1cc]/40 text-[#6edcd8] inline-flex items-center gap-1 transition cursor-pointer"
          title="Pin FAIL as Design A, load FIXED as Design B, and open A/B Compare"
        >
          <GitCompare className="w-3 h-3" />
          A/B
        </button>

        {current.videoUrl && (
          <a
            href={current.videoUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="px-2 py-1 rounded-md text-[10.5px] font-medium bg-[#0a1018] hover:bg-[#172231] border border-[rgba(146,165,185,0.22)] text-[#ddbb83] hover:text-white inline-flex items-center gap-1 transition"
            title="Watch companion video on Google Drive"
          >
            <ExternalLink className="w-3 h-3" />
            Watch
          </a>
        )}

        <button
          type="button"
          onClick={onOpenAllPresets}
          className="px-2 py-1 rounded-md text-[10.5px] font-mono bg-[#0a1018] hover:bg-[#172231] border border-[rgba(146,165,185,0.22)] text-slate-300 hover:text-white transition cursor-pointer"
        >
          All {REEL_PRESETS.length}
        </button>
      </div>
    </div>
  );
}
