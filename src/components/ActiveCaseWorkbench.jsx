import React, { useMemo, useState } from 'react';
import {
  AlertOctagon,
  ArrowRight,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  ClipboardCopy,
  Film,
  FlaskConical,
  GitCompare,
  Play,
  RotateCcw,
  Sliders,
  Wrench,
} from 'lucide-react';
import {
  CASE_LAB_ITEMS,
  VIDEO_STATUS_META,
  computeParameterDeltas,
  formatTimecode,
  getCasesForModule,
} from '../data/caseLab.js';

function statusBadgeStyle(videoStatus) {
  if (videoStatus === 'interactive') {
    return 'bg-[#53d1cc]/15 text-[#6edcd8] border-[#53d1cc]/45';
  }
  if (videoStatus === 'spec') {
    return 'bg-purple-500/15 text-purple-200 border-purple-400/40';
  }
  return 'bg-[#ddbb83]/14 text-[#f2d69f] border-[#ddbb83]/40';
}

function fmtDeltaVal(v) {
  if (typeof v === 'boolean') return v ? 'ON' : 'OFF';
  if (typeof v === 'number') return Number(v.toPrecision(4)).toString();
  return String(v);
}

/**
 * Engineering Failure Analysis & ECO Workbench strip mounted directly above the active calculator.
 * Replaces ambiguous FAIL/FIXED toggles with:
 *   1. Structured Failure Ticket (Symptom, Root Cause, Governing Standard, Role)
 *   2. Step-by-Step ECO Stepper (Rev A -> ECO #1 -> ECO #2 -> Rev B) synced to video chapters
 *   3. Transparent Parameter Delta Inspector (exact changed parameters vs Rev A)
 *   4. "Test My Board" workflow (pins Rev A as Design A & surfaces the 3-5 fields to enter from your PCB)
 *   5. 1-click "Copy ECO / DFM Note" for Jira / Altium / Fab Engineering Query
 */
export default function ActiveCaseWorkbench({
  moduleId,
  activeCaseState = null, // { id, stepIndex, isCustomBoard }
  activeInputs = {},
  rightPaneMode = '3d',
  onSelectCaseStep,
  onStartCheckMyBoard,
  onOpenAbCompare,
  onCopyEcoNote,
  onToggleVideoSplit,
  onOpenCaseCatalog,
}) {
  const matching = useMemo(() => getCasesForModule(moduleId), [moduleId]);
  const [expanded, setExpanded] = useState(true);
  const [showMyBoardChecklist, setShowMyBoardChecklist] = useState(false);

  const current =
    matching.find((c) => c.id === activeCaseState?.id) || matching[0] || null;
  const isLoaded = Boolean(current && activeCaseState?.id === current.id);
  const activeStepIdx = isLoaded ? (activeCaseState.stepIndex ?? 0) : -1;
  const isCustom = isLoaded && Boolean(activeCaseState.isCustomBoard);

  const revAInputs = useMemo(
    () => (current ? current.steps[0]?.inputs || current.before || {} : {}),
    [current]
  );

  const liveDeltas = useMemo(() => {
    if (!isLoaded || !current) return [];
    return computeParameterDeltas(revAInputs, activeInputs);
  }, [isLoaded, current, revAInputs, activeInputs]);

  if (!current) return null;

  const activeStepObj =
    activeStepIdx >= 0 ? current.steps[activeStepIdx] || current.steps[0] : null;
  const statusMeta = VIDEO_STATUS_META[current.videoStatus] || VIDEO_STATUS_META.companion;
  const isVideoOpen = rightPaneMode === 'split' || rightPaneMode === 'video';

  return (
    <div className="no-print mb-2.5 rounded-xl bg-[#101722] border border-[rgba(221,187,131,0.34)] shadow-[0_10px_28px_rgba(0,0,0,0.28)] overflow-hidden">
      {/* Compact Header Bar */}
      <div className="px-3 py-2 bg-gradient-to-r from-[#131d2b] via-[#101823] to-[#121a25] border-b border-[rgba(146,165,185,0.16)] flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0 flex-1">
          <span className="font-mono text-[10px] font-bold px-2 py-0.5 rounded bg-[#ddbb83]/18 text-[#f4d9a6] border border-[#ddbb83]/50 shrink-0">
            {current.caseCode}
          </span>

          {matching.length > 1 ? (
            <select
              value={current.id}
              onChange={(e) => {
                const picked = matching.find((c) => c.id === e.target.value);
                if (picked) onSelectCaseStep?.(picked, 0, { seekVideo: false });
              }}
              aria-label="Select engineering failure case for this module"
              className="bg-[#090e15] border border-[rgba(146,165,185,0.3)] rounded-md px-2 py-0.5 text-[11.5px] font-semibold text-white focus:outline-none focus:border-[#53d1cc] max-w-[320px]"
            >
              {matching.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.caseCode} — {c.title}
                </option>
              ))}
            </select>
          ) : (
            <span className="text-[12px] font-bold text-white truncate">
              {current.title}
            </span>
          )}

          <span className="hidden xl:inline font-mono text-[9.5px] px-1.5 py-0.5 rounded bg-[#090e15] border border-[rgba(146,165,185,0.2)] text-slate-300 shrink-0">
            {current.standard}
          </span>

          <span
            className={`hidden sm:inline-flex items-center gap-1 font-mono text-[9.5px] font-semibold px-1.5 py-0.5 rounded border shrink-0 ${statusBadgeStyle(
              current.videoStatus
            )}`}
            title={statusMeta.description}
          >
            {current.videoStatus === 'spec' ? (
              <FlaskConical className="w-2.5 h-2.5" />
            ) : (
              <Film className="w-2.5 h-2.5" />
            )}
            {statusMeta.shortLabel}
          </span>

          {isCustom && (
            <span className="font-mono text-[9.5px] font-bold uppercase px-1.5 py-0.5 rounded bg-amber-500/20 text-amber-200 border border-amber-400/50 shrink-0">
              My Board (Custom)
            </span>
          )}
        </div>

        <div className="flex items-center gap-1.5 shrink-0">
          <button
            type="button"
            onClick={() => onToggleVideoSplit?.(current)}
            className={`px-2 py-1 rounded-md text-[10.5px] font-semibold border inline-flex items-center gap-1 transition cursor-pointer ${
              isVideoOpen && isLoaded
                ? 'bg-[#53d1cc]/22 border-[#53d1cc] text-white'
                : 'bg-[#53d1cc]/10 border-[#53d1cc]/40 text-[#6edcd8] hover:bg-[#53d1cc]/20'
            }`}
            title="Open docked video player side-by-side with 3D studio & calculator"
          >
            <Play className="w-3 h-3" />
            {isVideoOpen && isLoaded ? 'Video Open' : 'Watch & Simulate'}
          </button>

          <button
            type="button"
            onClick={onOpenCaseCatalog}
            className="px-2 py-1 rounded-md text-[10.5px] font-mono bg-[#0a1018] hover:bg-[#172231] border border-[rgba(146,165,185,0.24)] text-slate-300 hover:text-white transition cursor-pointer"
          >
            All {CASE_LAB_ITEMS.length}
          </button>

          <button
            type="button"
            onClick={() => setExpanded((v) => !v)}
            aria-label={expanded ? 'Collapse case details' : 'Expand case details'}
            className="p-1 rounded-md bg-[#0a1018] border border-[rgba(146,165,185,0.2)] text-slate-400 hover:text-white transition cursor-pointer"
          >
            {expanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
          </button>
        </div>
      </div>

      {/* Expandable Engineering Failure Ticket + ECO Stepper + Delta Inspector */}
      {expanded && (
        <div className="p-3 space-y-2.5">
          {/* 1. Failure Ticket: Symptom & Root Cause */}
          <div className="grid grid-cols-1 xl:grid-cols-2 gap-2 text-[11px]">
            <div className="rounded-lg bg-[#f44336]/[0.07] border border-[#f44336]/25 px-2.5 py-1.5 flex items-start gap-2">
              <AlertOctagon className="w-3.5 h-3.5 text-[#f87171] shrink-0 mt-0.5" />
              <div className="min-w-0">
                <span className="font-mono text-[9.5px] font-bold uppercase text-[#fca5a5] mr-1.5">
                  Field / Fab Symptom:
                </span>
                <span className="text-slate-200 leading-snug">{current.ticket.symptom}</span>
              </div>
            </div>

            <div className="rounded-lg bg-[#ddbb83]/[0.06] border border-[#ddbb83]/25 px-2.5 py-1.5 flex items-start gap-2">
              <Wrench className="w-3.5 h-3.5 text-[#ddbb83] shrink-0 mt-0.5" />
              <div className="min-w-0">
                <span className="font-mono text-[9.5px] font-bold uppercase text-[#f2d69f] mr-1.5">
                  Root Cause:
                </span>
                <span className="text-slate-200 leading-snug">{current.ticket.rootCause}</span>
              </div>
            </div>
          </div>

          {/* 2. Step-by-Step ECO Stepper */}
          <div className="space-y-1.5">
            <div className="flex items-center justify-between gap-2 text-[10px] font-mono">
              <span className="text-slate-400 uppercase tracking-wider font-semibold">
                Engineering Change Order (ECO) Progression — Click any stage to simulate
              </span>
              {activeStepObj && (
                <span className="text-[#53d1cc] truncate max-w-[320px]">
                  {activeStepObj.rationale}
                </span>
              )}
            </div>

            <div className="flex items-stretch gap-1.5 flex-wrap">
              {current.steps.map((step, idx) => {
                const isActive = isLoaded && !isCustom && activeStepIdx === idx;
                const isRevA = idx === 0;
                const isRevB = idx === current.steps.length - 1;
                const toneCls = isActive
                  ? isRevA
                    ? 'bg-[#f44336]/24 border-[#f87171] text-white shadow-[0_0_0_1px_rgba(248,113,113,0.25)]'
                    : isRevB
                    ? 'bg-[#4caf50]/24 border-[#4ade80] text-white shadow-[0_0_0_1px_rgba(74,222,128,0.25)]'
                    : 'bg-[#53d1cc]/22 border-[#53d1cc] text-white shadow-[0_0_0_1px_rgba(83,209,204,0.25)]'
                  : 'bg-[#0b1119] border-[rgba(146,165,185,0.22)] text-slate-300 hover:border-[rgba(146,165,185,0.48)] hover:text-white';

                return (
                  <React.Fragment key={step.id}>
                    <button
                      type="button"
                      onClick={() => onSelectCaseStep?.(current, idx, { seekVideo: isVideoOpen })}
                      className={`px-2.5 py-1.5 rounded-lg border text-left transition cursor-pointer flex items-center gap-2 ${toneCls}`}
                      title={step.rationale}
                    >
                      <span
                        className={`font-mono text-[9.5px] font-bold uppercase px-1.5 py-0.5 rounded bg-black/35 ${
                          isRevA
                            ? 'text-[#fca5a5]'
                            : isRevB
                            ? 'text-[#86efac]'
                            : 'text-[#ddbb83]'
                        }`}
                      >
                        {step.tag}
                      </span>
                      <div className="leading-tight">
                        <div className="text-[11px] font-semibold whitespace-nowrap">
                          {step.label}
                        </div>
                        {current.videoStatus !== 'spec' && (
                          <div className="font-mono text-[9px] text-slate-400">
                            Video @ {formatTimecode(step.tSec)}
                          </div>
                        )}
                      </div>
                    </button>
                    {idx < current.steps.length - 1 && (
                      <ArrowRight className="w-3.5 h-3.5 text-slate-600 self-center shrink-0 hidden sm:block" />
                    )}
                  </React.Fragment>
                );
              })}
            </div>
          </div>

          {/* 3. Transparent Parameter Delta Strip (shows EXACT parameters modified vs Rev A) */}
          {isLoaded && liveDeltas.length > 0 && (
            <div className="rounded-lg bg-[#090e15] border border-[rgba(83,209,204,0.25)] px-2.5 py-1.5 space-y-1">
              <div className="flex items-center justify-between text-[9.5px] font-mono">
                <span className="uppercase tracking-wider text-[#53d1cc] font-bold">
                  Parameter Delta vs Rev A ({liveDeltas.length} changed)
                </span>
                <button
                  type="button"
                  onClick={() => onSelectCaseStep?.(current, 0, { seekVideo: false })}
                  className="text-slate-400 hover:text-white inline-flex items-center gap-1 cursor-pointer"
                >
                  <RotateCcw className="w-2.5 h-2.5" />
                  Reset to Rev A
                </button>
              </div>
              <div className="flex flex-wrap gap-1.5 font-mono text-[10px]">
                {liveDeltas.slice(0, 8).map((d) => (
                  <span
                    key={d.key}
                    className="px-2 py-0.5 rounded bg-[#111924] border border-[rgba(146,165,185,0.2)] text-slate-200 inline-flex items-center gap-1"
                  >
                    <span className="text-slate-400">{d.key}:</span>
                    <span className="text-[#fca5a5] line-through opacity-80">
                      {fmtDeltaVal(d.before)}
                    </span>
                    <span className="text-slate-500">→</span>
                    <span className="text-[#86efac] font-bold">{fmtDeltaVal(d.after)}</span>
                  </span>
                ))}
                {liveDeltas.length > 8 && (
                  <span className="px-2 py-0.5 text-slate-400">
                    +{liveDeltas.length - 8} more (see A/B Diff)
                  </span>
                )}
              </div>
            </div>
          )}

          {/* 4. Check My Board Guided Checklist (toggled when user clicks "Test My Board") */}
          {showMyBoardChecklist && current.ticket.criticalFields?.length > 0 && (
            <div className="rounded-lg bg-amber-500/[0.06] border border-amber-400/35 px-3 py-2 space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-[10px] font-bold uppercase text-amber-200 flex items-center gap-1.5">
                  <Sliders className="w-3.5 h-3.5" />
                  Check Your Own PCB — Enter these {current.ticket.criticalFields.length} parameters in the calculator below (Rev A is pinned as Design A):
                </span>
                <button
                  type="button"
                  onClick={() => setShowMyBoardChecklist(false)}
                  className="text-[10px] font-mono text-slate-400 hover:text-white cursor-pointer"
                >
                  Hide
                </button>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-1.5 text-[10.5px]">
                {current.ticket.criticalFields.map((f) => (
                  <div
                    key={f.key}
                    className="rounded bg-[#0a1018] border border-[rgba(146,165,185,0.2)] px-2 py-1.5"
                  >
                    <div className="flex items-center justify-between gap-1 font-mono text-[10px]">
                      <span className="text-[#53d1cc] font-semibold truncate">{f.label}</span>
                      <span className="text-white font-bold shrink-0">
                        {activeInputs[f.key] !== undefined ? fmtDeltaVal(activeInputs[f.key]) : '—'}
                      </span>
                    </div>
                    <div className="text-[10px] text-slate-400 mt-0.5 leading-snug">{f.hint}</div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* 5. Engineer Action Toolbar */}
          <div className="flex flex-wrap items-center gap-1.5 pt-1 border-t border-[rgba(146,165,185,0.14)]">
            <button
              type="button"
              onClick={() => {
                setShowMyBoardChecklist(true);
                onStartCheckMyBoard?.(current);
              }}
              className="px-2.5 py-1 rounded-md text-[11px] font-semibold bg-amber-500/15 hover:bg-amber-500/25 border border-amber-400/45 text-amber-200 inline-flex items-center gap-1.5 transition cursor-pointer"
              title="Pin Rev A (Defect) as Design A baseline and enter your own PCB specs below"
            >
              <Sliders className="w-3 h-3" />
              Test My Board
            </button>

            <button
              type="button"
              onClick={() => onOpenAbCompare?.(current)}
              className="px-2.5 py-1 rounded-md text-[11px] font-semibold bg-[#53d1cc]/12 hover:bg-[#53d1cc]/22 border border-[#53d1cc]/45 text-[#6edcd8] inline-flex items-center gap-1.5 transition cursor-pointer"
              title="Pin Rev A as Design A, load Rev B (Verified) as Design B, and open side-by-side A/B Diff"
            >
              <GitCompare className="w-3 h-3" />
              Rev A vs Rev B (A/B)
            </button>

            <button
              type="button"
              onClick={() => onCopyEcoNote?.(current, Math.max(0, activeStepIdx))}
              className="px-2.5 py-1 rounded-md text-[11px] font-semibold bg-[#131d2b] hover:bg-[#1a2739] border border-[rgba(146,165,185,0.28)] text-slate-200 hover:text-white inline-flex items-center gap-1.5 transition cursor-pointer"
              title="Copy formatted engineering ECO / DFM review note for Jira, Altium, or PCB Fab Query"
            >
              <ClipboardCopy className="w-3 h-3 text-[#ddbb83]" />
              Copy ECO / DFM Note
            </button>

            {!isLoaded && (
              <button
                type="button"
                onClick={() => onSelectCaseStep?.(current, 0, { seekVideo: false })}
                className="ml-auto px-2.5 py-1 rounded-md text-[11px] font-semibold bg-[#4caf50]/15 hover:bg-[#4caf50]/25 border border-[#4caf50]/45 text-[#bbf7d0] inline-flex items-center gap-1 transition cursor-pointer"
              >
                <CheckCircle2 className="w-3 h-3" />
                Load Case Baseline
              </button>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
