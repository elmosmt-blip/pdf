import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  AlertOctagon,
  ExternalLink,
  Film,
  FlaskConical,
  GitCompare,
  Layers,
  Link2,
  Play,
  Search,
  Sparkles,
  Wrench,
  X,
} from 'lucide-react';
import {
  CASE_LAB_ITEMS,
  CASE_ROLES,
  DRIVE_LIBRARY_URL,
  VIDEO_STATUS_META,
} from '../data/caseLab.js';
import { MODULE_MAP } from '../registry/modules.js';

function roleBadgeStyle(role) {
  switch (role) {
    case 'PCB Fab / DFM':
      return 'bg-amber-500/15 text-amber-200 border-amber-400/40';
    case 'SMT / NPI Process':
      return 'bg-emerald-500/15 text-emerald-200 border-emerald-400/40';
    case 'EMC & HV Safety':
      return 'bg-rose-500/15 text-rose-200 border-rose-400/40';
    case 'Reliability / FA':
      return 'bg-orange-500/15 text-orange-200 border-orange-400/40';
    default:
      return 'bg-[#53d1cc]/14 text-[#6edcd8] border-[#53d1cc]/40';
  }
}

function statusPillStyle(videoStatus) {
  if (videoStatus === 'reallab') {
    return 'bg-[#53d1cc]/16 text-[#6edcd8] border-[#53d1cc]/50';
  }
  if (videoStatus === 'spec') {
    return 'bg-purple-500/16 text-purple-200 border-purple-400/45';
  }
  return 'bg-slate-500/14 text-slate-300 border-slate-500/35';
}

export default function CaseLabModal({
  activeCaseState = null,
  onClose,
  onOpenCase,
  onOpenCaseWithVideo,
  onOpenCaseAbDiff,
  onCopyCaseLink,
}) {
  const [query, setQuery] = useState('');
  const [role, setRole] = useState('All');
  const [interactiveOnly, setInteractiveOnly] = useState(false);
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
    return CASE_LAB_ITEMS.filter((item) => {
      if (interactiveOnly && !item.hasApprovedVideo) return false;
      if (role !== 'All' && item.role !== role) return false;
      if (!q) return true;
      const mod = MODULE_MAP[item.moduleId];
      const hay = [
        item.caseCode,
        `#${item.reelNumber}`,
        item.title,
        item.presetCode,
        item.role,
        item.standard,
        item.ticket.symptom,
        item.ticket.rootCause,
        mod?.tabLabel || '',
      ]
        .join(' ')
        .toLowerCase();
      return hay.includes(q);
    });
  }, [query, role, interactiveOnly]);

  const interactiveCount = useMemo(
    () => CASE_LAB_ITEMS.filter((c) => c.hasApprovedVideo).length,
    []
  );

  return (
    <div
      className="fixed inset-0 z-[85] bg-black/80 backdrop-blur-sm flex items-center justify-center p-3 sm:p-4"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="w-full max-w-6xl bg-[#10161e] border border-[rgba(146,165,185,0.26)] rounded-2xl shadow-[0_28px_90px_rgba(0,0,0,0.75)] overflow-hidden flex flex-col max-h-[90vh]">
        {/* Header */}
        <div className="flex flex-wrap items-center justify-between gap-2 px-5 py-3.5 bg-[#0b1119] border-b border-[rgba(146,165,185,0.2)]">
          <div className="flex items-center gap-3 min-w-0">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-[#ddbb83]/22 to-[#53d1cc]/18 border border-[#ddbb83]/50 flex items-center justify-center text-[#ddbb83] shrink-0">
              <FlaskConical className="w-4.5 h-4.5" />
            </div>
            <div className="min-w-0">
              <div className="flex items-center gap-2 flex-wrap">
                <h2 className="text-[15px] font-bold text-white">
                  SMTInsider Engineering Case Lab
                </h2>
                <span className="font-mono text-[10px] font-bold px-2 py-0.5 rounded-full bg-[#53d1cc]/15 text-[#6edcd8] border border-[#53d1cc]/40">
                  {CASE_LAB_ITEMS.length} Failure Cases · {interactiveCount} Real-Lab v2 Videos
                </span>
              </div>
              <p className="text-[11.5px] text-slate-400 truncate">
                Reproduce real PCB / SMT / EMC failures, step through verified ECO fixes synchronized with lab video, and test your own board.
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
              Drive Archive
            </a>
            <button
              type="button"
              onClick={onClose}
              aria-label="Close Case Lab"
              className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-white/[0.06] transition cursor-pointer"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Search + Engineering Role Filter Bar */}
        <div className="px-5 py-3 bg-[#0d131b] border-b border-[rgba(146,165,185,0.16)] space-y-2.5">
          <div className="flex flex-wrap items-center gap-2">
            <div className="relative flex-1 min-w-[240px]">
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
              <input
                ref={inputRef}
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search defect, IPC/IEC standard, or case (e.g. IPC-6012F, QFN SPI, 112G PAM4, Buck 48V, Breakout)..."
                className="w-full pl-9 pr-3 py-1.5 rounded-lg bg-[#090e15] border border-[rgba(146,165,185,0.24)] text-[12px] text-white placeholder:text-slate-500 focus:outline-none focus:border-[#53d1cc]"
              />
            </div>

            <button
              type="button"
              onClick={() => setInteractiveOnly((v) => !v)}
              className={`px-2.5 py-1.5 rounded-lg text-[11px] font-medium border inline-flex items-center gap-1.5 transition cursor-pointer ${
                interactiveOnly
                  ? 'bg-[#53d1cc]/20 border-[#53d1cc]/65 text-[#6edcd8]'
                  : 'bg-[#111820] border-[rgba(146,165,185,0.2)] text-slate-300 hover:border-[#53d1cc]/45'
              }`}
            >
              <Sparkles className="w-3.5 h-3.5" />
              Real-Lab v2 Videos ({interactiveCount})
            </button>

            <span className="font-mono text-[10.5px] text-slate-400 ml-auto">
              Showing {filtered.length} / {CASE_LAB_ITEMS.length}
            </span>
          </div>

          <div className="flex items-center gap-1.5 flex-wrap">
            <span className="font-mono text-[10px] uppercase text-slate-500 mr-1">
              Discipline:
            </span>
            {CASE_ROLES.map((r) => {
              const active = role === r;
              return (
                <button
                  key={r}
                  type="button"
                  onClick={() => setRole(r)}
                  className={`px-2.5 py-1 rounded-full text-[11px] font-medium border transition cursor-pointer ${
                    active
                      ? 'bg-[#ddbb83]/18 border-[#ddbb83]/65 text-[#f4d9a6]'
                      : 'bg-[#111820] border-[rgba(146,165,185,0.18)] text-slate-400 hover:text-white hover:border-slate-500'
                  }`}
                >
                  {r}
                </button>
              );
            })}
          </div>
        </div>

        {/* Case Cards Grid */}
        <div className="p-4 sm:p-5 overflow-y-auto grid grid-cols-1 lg:grid-cols-2 gap-3.5 bg-[#0a0f16]">
          {filtered.map((item) => {
            const mod = MODULE_MAP[item.moduleId];
            const isLoaded = activeCaseState?.id === item.id;
            const statusMeta = VIDEO_STATUS_META[item.videoStatus] || VIDEO_STATUS_META.queued;
            const hasVideo = Boolean(item.hasApprovedVideo);

            return (
              <div
                key={item.id}
                className={`rounded-xl border p-3.5 flex flex-col justify-between gap-3 transition ${
                  isLoaded
                    ? 'bg-[#131e2c] border-[#53d1cc]/70 shadow-[0_0_0_1px_rgba(83,209,204,0.25)]'
                    : 'bg-[#111821] border-[rgba(146,165,185,0.18)] hover:border-[rgba(146,165,185,0.4)]'
                }`}
              >
                <div className="space-y-2.5">
                  {/* Top Badge Row */}
                  <div className="flex items-center justify-between gap-1.5 flex-wrap">
                    <div className="flex items-center gap-1.5 flex-wrap">
                      <span className="font-mono text-[10.5px] font-bold px-2 py-0.5 rounded bg-[#080d14] border border-[rgba(146,165,185,0.3)] text-white">
                        {item.caseCode}
                      </span>
                      <span
                        className={`font-mono text-[9.5px] font-semibold px-2 py-0.5 rounded border ${roleBadgeStyle(
                          item.role
                        )}`}
                      >
                        {item.role}
                      </span>
                      <span
                        className={`font-mono text-[9.5px] font-semibold px-2 py-0.5 rounded border inline-flex items-center gap-1 ${statusPillStyle(
                          item.videoStatus
                        )}`}
                        title={statusMeta.description}
                      >
                        {hasVideo ? (
                          <Film className="w-2.5 h-2.5" />
                        ) : (
                          <FlaskConical className="w-2.5 h-2.5" />
                        )}
                        {statusMeta.label}
                        {hasVideo && item.duration ? ` · ${item.duration}` : ''}
                      </span>
                    </div>

                    <span className="font-mono text-[10px] text-[#53d1cc] bg-[#53d1cc]/10 border border-[#53d1cc]/25 px-2 py-0.5 rounded truncate max-w-[175px]">
                      {mod?.tabLabel || item.moduleId}
                    </span>
                  </div>

                  {/* Case Title + Standard */}
                  <div>
                    <h3 className="text-[13.5px] font-bold text-white leading-snug">
                      {item.title}
                    </h3>
                    <div className="mt-1 flex items-center gap-2 font-mono text-[10px] text-slate-400">
                      <span>Standard: <strong className="text-slate-200">{item.standard}</strong></span>
                      <span>·</span>
                      <span className="inline-flex items-center gap-1 text-[#ddbb83]">
                        <Layers className="w-3 h-3" />
                        {item.steps.length} ECO Stages (Rev A → Rev B)
                      </span>
                    </div>
                  </div>

                  {/* Structured Engineering Failure Ticket */}
                  <div className="space-y-1.5 text-[11px]">
                    <div className="rounded-lg px-2.5 py-1.5 bg-[#f44336]/[0.08] border border-[#f44336]/25 flex items-start gap-1.5">
                      <AlertOctagon className="w-3.5 h-3.5 text-[#f87171] shrink-0 mt-0.5" />
                      <div className="text-slate-200 leading-snug">
                        <span className="font-mono text-[9.5px] font-bold uppercase text-[#fca5a5] mr-1">
                          Symptom:
                        </span>
                        {item.ticket.symptom}
                      </div>
                    </div>
                    <div className="rounded-lg px-2.5 py-1.5 bg-[#ddbb83]/[0.06] border border-[#ddbb83]/22 flex items-start gap-1.5">
                      <Wrench className="w-3.5 h-3.5 text-[#ddbb83] shrink-0 mt-0.5" />
                      <div className="text-slate-300 leading-snug">
                        <span className="font-mono text-[9.5px] font-bold uppercase text-[#f2d69f] mr-1">
                          Root Cause:
                        </span>
                        {item.ticket.rootCause}
                      </div>
                    </div>
                  </div>
                </div>

                {/* Action Footer */}
                <div className="flex items-center flex-wrap gap-1.5 pt-2.5 border-t border-[rgba(146,165,185,0.14)]">
                  {hasVideo ? (
                    <>
                      <button
                        type="button"
                        onClick={() => onOpenCaseWithVideo(item)}
                        className="px-2.5 py-1.5 rounded-lg text-[11px] font-semibold bg-[#53d1cc]/18 hover:bg-[#53d1cc]/28 border border-[#53d1cc]/55 text-[#8cf0ec] inline-flex items-center gap-1.5 transition cursor-pointer"
                        title="Open 100% photorealistic Real-Lab v2 Video Lab synced with ECO chapters"
                      >
                        <Play className="w-3 h-3" />
                        Watch &amp; Simulate
                      </button>

                      <button
                        type="button"
                        onClick={() => onOpenCase(item, 0)}
                        className="px-2.5 py-1.5 rounded-lg text-[11px] font-semibold bg-[#131d2b] hover:bg-[#1a283b] border border-[rgba(146,165,185,0.28)] text-slate-200 hover:text-white inline-flex items-center gap-1 transition cursor-pointer"
                        title="Load Rev A (As-Built Defect) into the 3D Workbench without opening video"
                      >
                        Simulate Rev A
                      </button>
                    </>
                  ) : (
                    <button
                      type="button"
                      onClick={() => onOpenCase(item, 0)}
                      className="px-2.5 py-1.5 rounded-lg text-[11px] font-semibold bg-[#53d1cc]/14 hover:bg-[#53d1cc]/24 border border-[#53d1cc]/45 text-[#8cf0ec] inline-flex items-center gap-1.5 transition cursor-pointer"
                      title="Open 3D Workbench & Step-by-Step ECO simulation (Real-Lab v2 video remake queued)"
                    >
                      <FlaskConical className="w-3 h-3" />
                      Open 3D + ECO
                    </button>
                  )}

                  <button
                    type="button"
                    onClick={() => onOpenCaseAbDiff(item)}
                    className="px-2.5 py-1.5 rounded-lg text-[11px] font-semibold bg-[#ddbb83]/12 hover:bg-[#ddbb83]/22 border border-[#ddbb83]/45 text-[#f4d9a6] inline-flex items-center gap-1 transition cursor-pointer"
                    title="Pin Rev A (Defect) as Design A, load Rev B (Verified ECO) as Design B, and open A/B Diff"
                  >
                    <GitCompare className="w-3 h-3" />
                    Rev A vs B
                  </button>

                  <div className="ml-auto flex items-center gap-1">
                    <button
                      type="button"
                      onClick={() => onCopyCaseLink(item)}
                      className="px-2 py-1.5 rounded-lg text-[10px] font-mono bg-[#0b1119] hover:bg-[#172231] border border-[rgba(146,165,185,0.22)] text-slate-300 hover:text-white inline-flex items-center gap-1 transition cursor-pointer"
                      title={`Copy direct link ?case=${String(item.reelNumber).padStart(2, '0')}`}
                    >
                      <Link2 className="w-3 h-3 text-[#ddbb83]" />
                      ?case={String(item.reelNumber).padStart(2, '0')}
                    </button>
                  </div>
                </div>
              </div>
            );
          })}

          {filtered.length === 0 && (
            <div className="col-span-full py-12 text-center text-slate-400 text-[13px]">
              No engineering cases match &ldquo;{query}&rdquo;. Try searching <span className="font-mono text-[#53d1cc]">IPC-6012F</span>, <span className="font-mono text-[#53d1cc]">QFN</span>, <span className="font-mono text-[#53d1cc]">112G PAM4</span>, or <span className="font-mono text-[#53d1cc]">CISPR 32</span>.
            </div>
          )}
        </div>

        {/* Footer tip */}
        <div className="px-5 py-2.5 bg-[#090e15] border-t border-[rgba(146,165,185,0.16)] flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-400">
          <span>
            Shareable Case URLs for Jira / Fab Reviews / Videos:{' '}
            <code className="font-mono text-[#ddbb83]">?case=24&amp;step=1</code> ·{' '}
            <code className="font-mono text-[#53d1cc]">?case=07&amp;video=1</code> ·{' '}
            <code className="font-mono text-[#86efac]">?case=23&amp;mode=ab</code>
          </span>
          <span className="font-mono text-[10.5px] text-slate-500">
            Shortcut: Alt+R · Esc to close
          </span>
        </div>
      </div>
    </div>
  );
}
