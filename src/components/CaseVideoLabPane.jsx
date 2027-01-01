import React, { useEffect, useRef, useState } from 'react';
import {
  AlertOctagon,
  Box,
  ClipboardCopy,
  Clock,
  ExternalLink,
  Film,
  FlaskConical,
  GitCompare,
  PictureInPicture2,
  Play,
  Radio,
  RotateCcw,
  Sliders,
  Wrench,
} from 'lucide-react';
import {
  VIDEO_STATUS_META,
  formatTimecode,
} from '../data/caseLab.js';

/**
 * Full-width Right-Studio Video Lab Workspace (100% of the right column — NEVER crushes 3D).
 *
 * Layout:
 *   Left column:  Exact 9:16 vertical HD video frame (zero letterbox bloat, clean speed/source bar).
 *   Right column: Spacious Failure Ticket + Vertical Synchronized ECO Timeline + Engineer Actions
 *                 ("Test My Board", "Compare A/B", "Copy ECO Note", "Pop-out PiP -> 3D Studio").
 */
export default function CaseVideoLabPane({
  caseItem,
  activeStepIndex = 0,
  seekRequest = null,
  onSelectStep,
  onStartCheckMyBoard,
  onOpenAbCompare,
  onCopyEcoNote,
  onPopOutPip,
  onBackTo3d,
  onOpenCaseCatalog,
}) {
  const videoRef = useRef(null);
  const [sourceMode, setSourceMode] = useState('local'); // 'local' | 'drive'
  const [localFailed, setLocalFailed] = useState(false);
  const [playbackRate, setPlaybackRate] = useState(1.0);
  const [currentTimeSec, setCurrentTimeSec] = useState(0);

  useEffect(() => {
    setLocalFailed(false);
    setSourceMode(caseItem?.localVideoUrl ? 'local' : 'drive');
    setCurrentTimeSec(0);
  }, [caseItem?.id, caseItem?.localVideoUrl]);

  useEffect(() => {
    if (videoRef.current) {
      videoRef.current.playbackRate = playbackRate;
    }
  }, [playbackRate, sourceMode]);

  useEffect(() => {
    if (!seekRequest || sourceMode !== 'local' || !videoRef.current) return;
    const vid = videoRef.current;
    const target = Math.max(0, Number(seekRequest.tSec) || 0);
    const applySeek = () => {
      try {
        vid.currentTime = target;
        if (seekRequest.autoPlay) {
          vid.play().catch(() => {});
        }
      } catch {
        // ignore if metadata not ready
      }
    };
    if (vid.readyState >= 1) {
      applySeek();
    } else {
      const onLoaded = () => {
        applySeek();
        vid.removeEventListener('loadedmetadata', onLoaded);
      };
      vid.addEventListener('loadedmetadata', onLoaded);
      return () => vid.removeEventListener('loadedmetadata', onLoaded);
    }
  }, [seekRequest, sourceMode]);

  if (!caseItem) {
    return (
      <div className="h-full w-full bg-[#090e15] flex flex-col items-center justify-center p-6 text-center gap-3">
        <div className="w-11 h-11 rounded-xl bg-[#ddbb83]/12 border border-[#ddbb83]/40 text-[#ddbb83] flex items-center justify-center">
          <Film className="w-5 h-5" />
        </div>
        <div className="max-w-sm space-y-1">
          <h3 className="text-[13.5px] font-bold text-white">
            No Failure Analysis Case Loaded
          </h3>
          <p className="text-[11.5px] text-slate-400">
            Open <span className="text-[#ddbb83] font-semibold">Case Lab</span> to watch synchronized hardware tear-downs &amp; step through ECO fixes live.
          </p>
        </div>
        <button
          type="button"
          onClick={onOpenCaseCatalog}
          className="px-3 py-1.5 rounded-lg bg-[#53d1cc]/15 hover:bg-[#53d1cc]/25 border border-[#53d1cc]/50 text-[11.5px] font-semibold text-[#6edcd8] transition cursor-pointer"
        >
          Browse 25 Engineering Cases
        </button>
      </div>
    );
  }

  const isSpecOnly =
    !caseItem.hasApprovedVideo ||
    caseItem.videoStatus === 'spec' ||
    (!caseItem.localVideoUrl && !caseItem.drivePreviewUrl);
  const effectiveSource =
    !isSpecOnly && sourceMode === 'local' && caseItem.localVideoUrl && !localFailed
      ? 'local'
      : 'drive';
  const statusMeta = VIDEO_STATUS_META[caseItem.videoStatus] || VIDEO_STATUS_META.queued;

  return (
    <div className="h-full w-full bg-[#090e15] flex flex-col md:flex-row overflow-hidden">
      {/* LEFT: Crisp 9:16 Vertical Video Column (Zero side letterbox bloat) */}
      <div className="shrink-0 md:w-[270px] xl:w-[310px] bg-[#060a10] border-b md:border-b-0 md:border-r border-[rgba(146,165,185,0.18)] flex flex-col overflow-hidden">
        {/* Minimal Video Controls Header */}
        <div className="shrink-0 px-2.5 py-1.5 bg-[#0c121b] border-b border-[rgba(146,165,185,0.16)] flex items-center justify-between gap-1.5">
          {!isSpecOnly && effectiveSource === 'local' ? (
            <div className="inline-flex items-center rounded bg-[#070b11] border border-[rgba(146,165,185,0.2)] overflow-hidden">
              {[1.0, 1.25, 1.5].map((rate) => (
                <button
                  key={rate}
                  type="button"
                  onClick={() => setPlaybackRate(rate)}
                  className={`px-1.5 py-0.5 font-mono text-[9.5px] transition cursor-pointer ${
                    playbackRate === rate
                      ? 'bg-[#53d1cc]/25 text-[#6edcd8] font-bold'
                      : 'text-slate-400 hover:text-white'
                  }`}
                >
                  {rate}x
                </button>
              ))}
            </div>
          ) : (
            <span className="font-mono text-[10px] text-slate-400">
              {isSpecOnly ? 'Spec Case' : 'Drive Embed'}
            </span>
          )}

          <div className="flex items-center gap-1">
            {!isSpecOnly && effectiveSource === 'local' && (
              <span className="font-mono text-[10px] text-[#53d1cc] inline-flex items-center gap-1 mr-1">
                <Clock className="w-3 h-3" />
                {formatTimecode(currentTimeSec)}
              </span>
            )}

            {!isSpecOnly && caseItem.localVideoUrl && caseItem.drivePreviewUrl && (
              <button
                type="button"
                onClick={() => {
                  setLocalFailed(false);
                  setSourceMode((m) => (m === 'local' ? 'drive' : 'local'));
                }}
                className="px-1.5 py-0.5 rounded font-mono text-[9.5px] bg-[#111924] border border-[rgba(146,165,185,0.22)] text-slate-300 hover:text-white cursor-pointer"
                title="Switch between local HD stream and Google Drive embed"
              >
                {effectiveSource === 'local' ? 'HD' : 'Drive'}
              </button>
            )}

            {!isSpecOnly && onPopOutPip && (
              <button
                type="button"
                onClick={() => onPopOutPip(currentTimeSec)}
                className="px-1.5 py-0.5 rounded font-mono text-[9.5px] bg-[#111924] border border-[rgba(83,209,204,0.35)] text-[#6edcd8] hover:text-white inline-flex items-center gap-1 cursor-pointer"
                title="Pop out video into a floating mini-player & restore full 3D Studio"
              >
                <PictureInPicture2 className="w-3 h-3" />
                PiP
              </button>
            )}
          </div>
        </div>

        {/* Exact Video Frame */}
        <div className="flex-1 min-h-[260px] bg-black flex items-center justify-center overflow-hidden p-1.5">
          {isSpecOnly ? (
            <div className="p-4 text-center space-y-2.5">
              <div className="w-10 h-10 mx-auto rounded-xl bg-purple-500/15 border border-purple-400/45 text-purple-300 flex items-center justify-center">
                <FlaskConical className="w-5 h-5" />
              </div>
              <div className="inline-flex items-center gap-1 font-mono text-[9.5px] font-bold uppercase px-2 py-0.5 rounded-full bg-purple-500/15 text-purple-200 border border-purple-400/40">
                <Radio className="w-3 h-3" />
                {statusMeta.shortLabel}
              </div>
              <div className="text-[12px] font-semibold text-white">
                Real-Lab Video Scheduled Next
              </div>
              <p className="text-[11px] text-slate-400 leading-relaxed">
                All {caseItem.steps.length} ECO stages on the right are live and calibrated against {caseItem.standard}.
              </p>
            </div>
          ) : effectiveSource === 'local' ? (
            <video
              key={caseItem.localVideoUrl}
              ref={videoRef}
              src={caseItem.localVideoUrl}
              controls
              playsInline
              preload="metadata"
              onTimeUpdate={(e) => setCurrentTimeSec(e.currentTarget.currentTime || 0)}
              onError={() => {
                setLocalFailed(true);
                if (caseItem.drivePreviewUrl) setSourceMode('drive');
              }}
              className="h-full max-h-full w-auto max-w-full rounded-lg bg-black shadow-[0_8px_24px_rgba(0,0,0,0.65)]"
            />
          ) : (
            <iframe
              key={caseItem.drivePreviewUrl}
              src={caseItem.drivePreviewUrl}
              title={caseItem.title}
              allow="autoplay; fullscreen"
              className="w-full h-full rounded-lg border-0 bg-black"
            />
          )}
        </div>

        {!isSpecOnly && effectiveSource === 'drive' && localFailed && (
          <div className="px-2.5 py-1 bg-[#0c121b] border-t border-[rgba(146,165,185,0.16)] flex items-center justify-between text-[9.5px] text-slate-400">
            <span>Google Drive Embed</span>
            <button
              type="button"
              onClick={() => {
                setLocalFailed(false);
                setSourceMode('local');
              }}
              className="text-[#53d1cc] hover:underline inline-flex items-center gap-1 cursor-pointer"
            >
              <RotateCcw className="w-2.5 h-2.5" />
              Retry HD
            </button>
          </div>
        )}
      </div>

      {/* RIGHT: Spacious Failure Analysis & Synchronized ECO Timeline */}
      <div className="flex-1 min-w-0 flex flex-col overflow-hidden bg-[#0b111a]">
        <div className="flex-1 overflow-y-auto p-3.5 space-y-3">
          {/* Case Title & Standard */}
          <div className="space-y-1">
            <div className="flex items-center justify-between gap-2 flex-wrap">
              <div className="flex items-center gap-1.5">
                <span className="font-mono text-[10px] font-bold px-2 py-0.5 rounded bg-[#ddbb83]/18 text-[#f4d9a6] border border-[#ddbb83]/45">
                  {caseItem.caseCode}
                </span>
                <span className="font-mono text-[10px] text-[#53d1cc]">
                  {caseItem.standard}
                </span>
              </div>
              {caseItem.videoUrl && !isSpecOnly && (
                <a
                  href={caseItem.videoUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="font-mono text-[10px] text-slate-400 hover:text-[#ddbb83] inline-flex items-center gap-1"
                >
                  <ExternalLink className="w-3 h-3" />
                  Drive
                </a>
              )}
            </div>
            <h3 className="text-[13.5px] font-bold text-white leading-snug">
              {caseItem.title}
            </h3>
          </div>

          {/* Compact Failure Ticket */}
          <div className="space-y-1.5 text-[11px]">
            <div className="rounded-lg bg-[#f44336]/[0.08] border border-[#f44336]/25 px-2.5 py-2 flex items-start gap-2">
              <AlertOctagon className="w-3.5 h-3.5 text-[#f87171] shrink-0 mt-0.5" />
              <div className="text-slate-200 leading-snug">
                <span className="font-mono text-[9.5px] font-bold uppercase text-[#fca5a5] mr-1">
                  Symptom:
                </span>
                {caseItem.ticket.symptom}
              </div>
            </div>
            <div className="rounded-lg bg-[#ddbb83]/[0.06] border border-[#ddbb83]/25 px-2.5 py-2 flex items-start gap-2">
              <Wrench className="w-3.5 h-3.5 text-[#ddbb83] shrink-0 mt-0.5" />
              <div className="text-slate-300 leading-snug">
                <span className="font-mono text-[9.5px] font-bold uppercase text-[#f2d69f] mr-1">
                  Root Cause:
                </span>
                {caseItem.ticket.rootCause}
              </div>
            </div>
          </div>

          {/* Vertical Synchronized ECO Timeline (Never Truncated!) */}
          <div className="space-y-1.5">
            <div className="font-mono text-[10px] uppercase tracking-wider text-slate-400 font-semibold">
              Synchronized ECO Progression (Click to Seek Video + Update Solver)
            </div>
            <div className="space-y-1.5">
              {caseItem.steps.map((step, idx) => {
                const isActive = idx === activeStepIndex;
                const isRevA = idx === 0;
                const isRevB = idx === caseItem.steps.length - 1;

                return (
                  <button
                    key={step.id}
                    type="button"
                    onClick={() => onSelectStep?.(idx, { seekVideo: true, autoPlay: true })}
                    className={`w-full text-left px-3 py-2 rounded-lg border transition cursor-pointer space-y-0.5 ${
                      isActive
                        ? 'bg-[#142233] border-[#53d1cc]/70 shadow-[0_0_0_1px_rgba(83,209,204,0.2)]'
                        : 'bg-[#101722] border-[rgba(146,165,185,0.18)] hover:border-[rgba(146,165,185,0.42)]'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-2 min-w-0">
                        <span
                          className={`font-mono text-[9.5px] font-bold uppercase px-1.5 py-0.5 rounded bg-black/40 shrink-0 ${
                            isRevA
                              ? 'text-[#f87171]'
                              : isRevB
                              ? 'text-[#4ade80]'
                              : 'text-[#ddbb83]'
                          }`}
                        >
                          {step.tag}
                        </span>
                        <span className="text-[11.5px] font-semibold text-white truncate">
                          {step.label}
                        </span>
                      </div>
                      {!isSpecOnly && (
                        <span className="font-mono text-[10px] text-[#53d1cc] inline-flex items-center gap-1 shrink-0">
                          <Play className="w-2.5 h-2.5" />
                          {formatTimecode(step.tSec)}
                        </span>
                      )}
                    </div>
                    <p className="text-[10.5px] text-slate-400 leading-snug">
                      {step.rationale}
                    </p>
                  </button>
                );
              })}
            </div>
          </div>
        </div>

        {/* Bottom Engineer Action Footer */}
        <div className="shrink-0 px-3 py-2 bg-[#0d131c] border-t border-[rgba(146,165,185,0.18)] flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            onClick={onStartCheckMyBoard}
            className="px-2.5 py-1 rounded-md text-[10.5px] font-semibold bg-amber-500/15 hover:bg-amber-500/25 border border-amber-400/45 text-amber-200 inline-flex items-center gap-1 transition cursor-pointer"
          >
            <Sliders className="w-3 h-3" />
            Test My Board
          </button>

          <button
            type="button"
            onClick={onOpenAbCompare}
            className="px-2.5 py-1 rounded-md text-[10.5px] font-semibold bg-[#53d1cc]/14 hover:bg-[#53d1cc]/24 border border-[#53d1cc]/45 text-[#6edcd8] inline-flex items-center gap-1 transition cursor-pointer"
          >
            <GitCompare className="w-3 h-3" />
            A/B Diff
          </button>

          <button
            type="button"
            onClick={onCopyEcoNote}
            className="px-2.5 py-1 rounded-md text-[10.5px] font-mono bg-[#121a26] hover:bg-[#1a2636] border border-[rgba(146,165,185,0.26)] text-[#ddbb83] inline-flex items-center gap-1 transition cursor-pointer"
          >
            <ClipboardCopy className="w-3 h-3" />
            Copy ECO
          </button>

          {onBackTo3d && (
            <button
              type="button"
              onClick={onBackTo3d}
              className="ml-auto px-2.5 py-1 rounded-md text-[10.5px] font-semibold bg-[#121a26] hover:bg-[#1a2636] border border-[rgba(146,165,185,0.26)] text-slate-200 inline-flex items-center gap-1 transition cursor-pointer"
            >
              <Box className="w-3 h-3 text-[#53d1cc]" />
              3D Studio
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
