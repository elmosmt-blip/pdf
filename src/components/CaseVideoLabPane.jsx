import React, { useEffect, useRef, useState } from 'react';
import {
  Clock,
  ExternalLink,
  Film,
  FlaskConical,
  Layers,
  Play,
  Radio,
  RotateCcw,
} from 'lucide-react';
import {
  VIDEO_STATUS_META,
  formatTimecode,
} from '../data/caseLab.js';

/**
 * Embedded Case Lab Video Player rendered directly inside the right-hand Studio panel
 * (either Split 3D + Video or full Video Lab mode).
 *
 * Playback strategy:
 *   1. Local HD MP4 stream (/media/cases/*.mp4 via Vite HTTP 206 Range middleware) — instant
 *      millisecond-accurate chapter seeking (`video.currentTime = step.tSec`) + playback rate controls.
 *   2. Automatic or user-selected Google Drive embedded iframe (/preview) — works in cloud/static builds
 *      without leaving the Workbench.
 *   3. Honest Spec-Case view when a case's companion video is still in production (e.g. CASE-25).
 */
export default function CaseVideoLabPane({
  caseItem,
  activeStepIndex = 0,
  seekRequest = null,
  compact = false,
  onSelectStep,
  onOpenCaseCatalog,
}) {
  const videoRef = useRef(null);
  const [sourceMode, setSourceMode] = useState('local'); // 'local' | 'drive'
  const [localFailed, setLocalFailed] = useState(false);
  const [playbackRate, setPlaybackRate] = useState(1.0);
  const [currentTimeSec, setCurrentTimeSec] = useState(0);

  // Reset source state when switching to a different case
  useEffect(() => {
    setLocalFailed(false);
    setSourceMode(caseItem?.localVideoUrl ? 'local' : 'drive');
    setCurrentTimeSec(0);
  }, [caseItem?.id, caseItem?.localVideoUrl]);

  // Apply playback rate to HTML5 <video>
  useEffect(() => {
    if (videoRef.current) {
      videoRef.current.playbackRate = playbackRate;
    }
  }, [playbackRate, sourceMode]);

  // Seek HTML5 <video> whenever a step/chapter seek request fires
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
        // ignore if metadata not loaded yet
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
            Open <span className="text-[#ddbb83] font-semibold">Case Lab</span> to watch synchronized hardware tear-downs, FLIR thermograms &amp; microsections side-by-side with the live 3D solver.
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

  const isSpecOnly = caseItem.videoStatus === 'spec' || (!caseItem.localVideoUrl && !caseItem.drivePreviewUrl);
  const effectiveSource =
    !isSpecOnly && sourceMode === 'local' && caseItem.localVideoUrl && !localFailed
      ? 'local'
      : 'drive';
  const statusMeta = VIDEO_STATUS_META[caseItem.videoStatus] || VIDEO_STATUS_META.companion;

  return (
    <div className="h-full w-full bg-[#080d14] flex flex-col overflow-hidden">
      {/* Top Player Control Strip */}
      <div className="shrink-0 px-3 py-1.5 bg-[#0d141f] border-b border-[rgba(146,165,185,0.18)] flex items-center justify-between gap-2 flex-wrap">
        <div className="flex items-center gap-2 min-w-0">
          <span className="font-mono text-[10px] font-bold px-1.5 py-0.5 rounded bg-[#ddbb83]/15 text-[#f2d69f] border border-[#ddbb83]/45 shrink-0">
            {caseItem.caseCode}
          </span>
          <span className="text-[11.5px] font-semibold text-white truncate">
            {caseItem.title}
          </span>
        </div>

        <div className="flex items-center gap-1.5 shrink-0">
          {!isSpecOnly && effectiveSource === 'local' && (
            <div className="flex items-center rounded-md overflow-hidden border border-[rgba(146,165,185,0.22)] bg-[#090e15]">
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
          )}

          {!isSpecOnly && caseItem.localVideoUrl && caseItem.drivePreviewUrl && (
            <button
              type="button"
              onClick={() => {
                setLocalFailed(false);
                setSourceMode((m) => (m === 'local' ? 'drive' : 'local'));
              }}
              className="px-2 py-0.5 rounded-md font-mono text-[9.5px] bg-[#111924] border border-[rgba(146,165,185,0.25)] text-slate-300 hover:text-white hover:border-[#53d1cc]/50 transition cursor-pointer"
              title="Toggle between Local HD MP4 stream (exact chapter seek) and Google Drive Embedded Preview"
            >
              {effectiveSource === 'local' ? 'HD Stream · Seek' : 'Drive Embed'}
            </button>
          )}

          {caseItem.videoUrl && !isSpecOnly && (
            <a
              href={caseItem.videoUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="px-2 py-0.5 rounded-md text-[10px] font-medium bg-[#111924] border border-[rgba(146,165,185,0.22)] text-[#ddbb83] hover:text-white inline-flex items-center gap-1 transition"
              title="Open full video on Google Drive in a new tab"
            >
              <ExternalLink className="w-3 h-3" />
              Drive
            </a>
          )}
        </div>
      </div>

      {/* Main Video Canvas (or Honest Spec Case Card) */}
      <div className="flex-1 min-h-0 relative bg-[#05080d] flex items-center justify-center overflow-hidden">
        {isSpecOnly ? (
          <div className="max-w-md mx-auto p-5 text-center space-y-3">
            <div className="w-11 h-11 mx-auto rounded-xl bg-purple-500/15 border border-purple-400/45 text-purple-300 flex items-center justify-center">
              <FlaskConical className="w-5 h-5" />
            </div>
            <div className="space-y-1">
              <div className="inline-flex items-center gap-1.5 font-mono text-[10px] font-bold uppercase px-2 py-0.5 rounded-full bg-purple-500/15 text-purple-200 border border-purple-400/40">
                <Radio className="w-3 h-3" />
                {statusMeta.label}
              </div>
              <h3 className="text-[14px] font-bold text-white">
                {caseItem.caseCode}: Interactive Physics Model Ready
              </h3>
              <p className="text-[11.5px] text-slate-300 leading-relaxed">
                This engineering case is fully calibrated against <span className="text-[#53d1cc] font-mono">{caseItem.standard}</span> with all {caseItem.steps.length} ECO steps below. The companion Real-Lab v6.0 breakdown video is scheduled next in the production queue.
              </p>
            </div>
            <div className="text-left rounded-lg bg-[#0d141f] border border-[rgba(146,165,185,0.2)] p-3 space-y-1.5 text-[11px]">
              <div className="font-mono text-[9.5px] uppercase text-[#ddbb83] font-bold">
                Planned Lab Plates &amp; Measurements
              </div>
              <div className="text-slate-300">• Act 1: 112G PAM4 Receiver Eye Collapse (-34 dB IL @ 28 GHz)</div>
              <div className="text-slate-300">• Act 2: VNA SDD21 Stub Resonance + 4-Level PAM4 Eye Bench Split</div>
              <div className="text-slate-300">• Act 3: 500x Backdrill Stub Microsection &amp; HVLP4 Copper SEM</div>
              <div className="text-slate-300">• Act 4: 3-Step ECO Surgery (Backdrill → Megtron-Class → 100 Ω Trim)</div>
            </div>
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
            className="w-full h-full object-contain bg-black"
          />
        ) : (
          <iframe
            key={caseItem.drivePreviewUrl}
            src={caseItem.drivePreviewUrl}
            title={caseItem.title}
            allow="autoplay; fullscreen"
            className="w-full h-full border-0 bg-black"
          />
        )}
      </div>

      {/* Interactive Synchronized ECO Chapters Strip */}
      <div className="shrink-0 bg-[#0c121b] border-t border-[rgba(146,165,185,0.18)] px-2.5 py-2 space-y-1.5">
        <div className="flex items-center justify-between gap-2 text-[10px] font-mono">
          <span className="text-[#ddbb83] font-semibold uppercase tracking-wider flex items-center gap-1">
            <Layers className="w-3 h-3" />
            Synchronized ECO Chapters {effectiveSource === 'local' ? '(Click to Seek Video + Load Step)' : '(Click to Load Step)'}
          </span>
          {!isSpecOnly && effectiveSource === 'local' && (
            <span className="text-[#53d1cc] flex items-center gap-1">
              <Clock className="w-3 h-3" />
              {formatTimecode(currentTimeSec)}
            </span>
          )}
        </div>

        <div className={`grid gap-1 ${compact ? 'grid-cols-2' : 'grid-cols-2 sm:grid-cols-4'}`}>
          {caseItem.steps.map((step, idx) => {
            const isActive = idx === activeStepIndex;
            const isFinal = idx === caseItem.steps.length - 1;
            const isBase = idx === 0;
            return (
              <button
                key={step.id}
                type="button"
                onClick={() => onSelectStep?.(idx, { seekVideo: true, autoPlay: true })}
                className={`text-left px-2 py-1.5 rounded-lg border transition cursor-pointer flex flex-col gap-0.5 ${
                  isActive
                    ? 'bg-[#53d1cc]/18 border-[#53d1cc]/70 text-white shadow-[0_0_0_1px_rgba(83,209,204,0.2)]'
                    : 'bg-[#111924] border-[rgba(146,165,185,0.18)] text-slate-300 hover:border-[rgba(146,165,185,0.45)] hover:text-white'
                }`}
                title={step.rationale}
              >
                <div className="flex items-center justify-between gap-1 font-mono text-[9.5px]">
                  <span
                    className={`font-bold ${
                      isBase
                        ? 'text-[#f87171]'
                        : isFinal
                        ? 'text-[#4ade80]'
                        : 'text-[#ddbb83]'
                    }`}
                  >
                    {step.tag}
                  </span>
                  {!isSpecOnly && (
                    <span className="text-slate-400 inline-flex items-center gap-0.5">
                      <Play className="w-2.5 h-2.5" />
                      {formatTimecode(step.tSec)}
                    </span>
                  )}
                </div>
                <span className="text-[10.5px] font-medium truncate leading-tight">
                  {step.label}
                </span>
              </button>
            );
          })}
        </div>

        {!isSpecOnly && effectiveSource === 'drive' && localFailed && (
          <div className="flex items-center justify-between text-[10px] text-slate-400 pt-0.5">
            <span>Using Google Drive embed (local MP4 stream unavailable in this host).</span>
            <button
              type="button"
              onClick={() => {
                setLocalFailed(false);
                setSourceMode('local');
              }}
              className="text-[#53d1cc] hover:underline inline-flex items-center gap-1 cursor-pointer"
            >
              <RotateCcw className="w-3 h-3" />
              Retry HD
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
