import React, { useEffect, useMemo, useState } from 'react';
import {
  AlertOctagon,
  ChevronDown,
  ChevronUp,
  ClipboardCopy,
  Film,
  GitCompare,
  RotateCcw,
  Sliders,
  Wrench,
} from 'lucide-react';
import {
  CASE_LAB_ITEMS,
  computeParameterDeltas,
  formatTimecode,
  getCasesForModule,
} from '../data/caseLab.js';
import {
  formatEngineeringKey,
  formatEngineeringValue,
} from '../engine/projectState.js';
import { MODULE_MAP } from '../registry/modules.js';

/**
 * Ultra-compact sticky top engineering bar (~38px collapsed) mounted above the active calculator.
 * Keeps calculator inputs immediately accessible while keeping ECO stage progression,
 * Real-Lab v2 Video Lab toggle, A/B Diff, and ECO Note export one click away.
 * The on-demand details drawer auto-collapses on tab switch and uses a clean tabular parameter diff.
 */
export default function ActiveCaseWorkbench({
  moduleId,
  activeCaseState = null,
  activeInputs = {},
  rightPaneMode = '3d',
  onSelectCaseStep,
  onStartCheckMyBoard,
  onOpenAbCompare,
  onCopyEcoNote,
  onToggleVideoLab,
  onOpenCaseCatalog,
}) {
  const matching = useMemo(() => getCasesForModule(moduleId), [moduleId]);
  const [detailsOpen, setDetailsOpen] = useState(false);
  const [showMyBoardChecklist, setShowMyBoardChecklist] = useState(false);

  // Auto-collapse drawer whenever user switches calculator module
  useEffect(() => {
    setDetailsOpen(false);
    setShowMyBoardChecklist(false);
  }, [moduleId]);

  const current =
    matching.find((c) => c.id === activeCaseState?.id) || matching[0] || null;
  const isLoaded = Boolean(current && activeCaseState?.id === current.id);
  const activeStepIdx = isLoaded ? (activeCaseState.stepIndex ?? 0) : -1;
  const isCustom = isLoaded && Boolean(activeCaseState.isCustomBoard);

  const modDefaults = useMemo(
    () => (current ? MODULE_MAP[current.moduleId]?.defaultInputs || {} : {}),
    [current]
  );

  const revAInputs = useMemo(
    () => (current ? { ...modDefaults, ...(current.steps[0]?.inputs || current.before || {}) } : {}),
    [current, modDefaults]
  );

  const liveDeltas = useMemo(() => {
    if (!isLoaded || !current) return [];
    return computeParameterDeltas(revAInputs, activeInputs, modDefaults);
  }, [isLoaded, current, revAInputs, activeInputs, modDefaults]);

  if (!current) return null;

  const isVideoActive = rightPaneMode === 'video' && Boolean(current.hasApprovedVideo);

  return (
    <div className="no-print shrink-0 sticky top-0 z-20 -mt-1 mb-1 rounded-xl bg-[#0e1520]/95 backdrop-blur-md border border-[rgba(221,187,131,0.3)] shadow-[0_8px_24px_rgba(0,0,0,0.38)] overflow-hidden">
      {/* Compact 1-Row Control Strip (~38px) */}
      <div className="px-2.5 py-1.5 flex flex-wrap items-center gap-2 justify-between">
        {/* Left: Case Selector + Segmented ECO Stepper */}
        <div className="flex items-center gap-2 min-w-0 flex-wrap">
          {matching.length > 1 ? (
            <select
              value={current.id}
              onChange={(e) => {
                const picked = matching.find((c) => c.id === e.target.value);
                if (picked) onSelectCaseStep?.(picked, 0, { seekVideo: false });
              }}
              aria-label="Select engineering case"
              className="bg-[#090e15] border border-[#ddbb83]/45 rounded-md px-2 py-0.5 font-mono text-[10.5px] font-bold text-[#f4d9a6] focus:outline-none focus:border-[#53d1cc] max-w-[175px]"
            >
              {matching.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.caseCode} · {c.title.slice(0, 26)}
                </option>
              ))}
            </select>
          ) : (
            <button
              type="button"
              onClick={() => setDetailsOpen((v) => !v)}
              className="font-mono text-[10.5px] font-bold px-2 py-0.5 rounded-md bg-[#ddbb83]/16 text-[#f4d9a6] border border-[#ddbb83]/45 hover:border-[#ddbb83] transition cursor-pointer shrink-0"
              title={`${current.title} (${current.standard})`}
            >
              {current.caseCode}
            </button>
          )}

          {/* Compact Segmented ECO Stepper */}
          <div className="inline-flex items-center rounded-lg bg-[#080d14] border border-[rgba(146,165,185,0.22)] p-0.5 gap-0.5">
            {current.steps.map((step, idx) => {
              const isActive = isLoaded && !isCustom && activeStepIdx === idx;
              const isRevA = idx === 0;
              const isRevB = idx === current.steps.length - 1;
              const activeCls = isRevA
                ? 'bg-[#f44336]/25 text-[#fecaca] border-[#f87171]/70'
                : isRevB
                ? 'bg-[#4caf50]/25 text-[#bbf7d0] border-[#4ade80]/70'
                : 'bg-[#53d1cc]/22 text-[#8cf0ec] border-[#53d1cc]/65';

              return (
                <button
                  key={step.id}
                  type="button"
                  onClick={() => onSelectCaseStep?.(current, idx, { seekVideo: isVideoActive })}
                  className={`px-2 py-0.5 rounded-md font-mono text-[10px] font-semibold border transition cursor-pointer whitespace-nowrap ${
                    isActive
                      ? activeCls
                      : 'border-transparent text-slate-400 hover:text-white hover:bg-white/[0.04]'
                  }`}
                  title={`${step.tag}: ${step.label} — ${step.rationale}${current.hasApprovedVideo ? ` (Real-Lab v2 Video @ ${formatTimecode(step.tSec)})` : ''}`}
                >
                  {step.tag}
                </button>
              );
            })}
          </div>

          {isCustom && liveDeltas.length > 0 && (
            <span className="font-mono text-[9.5px] font-bold px-1.5 py-0.5 rounded bg-amber-500/18 text-amber-200 border border-amber-400/45">
              Custom ({liveDeltas.length})
            </span>
          )}
        </div>

        {/* Right: Concise Action Buttons */}
        <div className="flex items-center gap-1 shrink-0">
          <button
            type="button"
            onClick={() => setDetailsOpen((v) => !v)}
            className={`px-2 py-1 rounded-md text-[10.5px] font-mono border inline-flex items-center gap-1 transition cursor-pointer ${
              detailsOpen
                ? 'bg-[#1a2535] border-[#53d1cc]/50 text-white'
                : 'bg-[#0a1018] border-[rgba(146,165,185,0.22)] text-slate-300 hover:text-white'
            }`}
            title="Show Failure Ticket, Parameter Diff Table & Test My Board"
          >
            <span>{liveDeltas.length > 0 ? `Δ ${liveDeltas.length}` : 'Ticket'}</span>
            {detailsOpen ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
          </button>

          <button
            type="button"
            onClick={() => onOpenAbCompare?.(current)}
            className="px-2 py-1 rounded-md text-[10.5px] font-semibold bg-[#0a1018] hover:bg-[#162233] border border-[rgba(146,165,185,0.24)] text-[#6edcd8] inline-flex items-center gap-1 transition cursor-pointer"
            title="Compare Rev A (Defect) vs Rev B (Verified ECO) or your Custom Board"
          >
            <GitCompare className="w-3 h-3" />
            <span className="hidden sm:inline">A/B</span>
          </button>

          {current.hasApprovedVideo && (
            <button
              type="button"
              onClick={() => onToggleVideoLab?.(current)}
              className={`px-2 py-1 rounded-md text-[10.5px] font-semibold border inline-flex items-center gap-1 transition cursor-pointer ${
                isVideoActive && isLoaded
                  ? 'bg-[#ddbb83]/22 border-[#ddbb83] text-white'
                  : 'bg-[#53d1cc]/12 border-[#53d1cc]/45 text-[#6edcd8] hover:bg-[#53d1cc]/22'
              }`}
              title="Switch right studio panel between full 3D Studio and Real-Lab v2 Video Lab"
            >
              <Film className="w-3 h-3" />
              <span>{isVideoActive && isLoaded ? '3D View' : 'Video Lab'}</span>
            </button>
          )}

          <button
            type="button"
            onClick={() => onCopyEcoNote?.(current, Math.max(0, activeStepIdx))}
            className="px-2 py-1 rounded-md text-[10.5px] font-mono bg-[#0a1018] hover:bg-[#162233] border border-[rgba(146,165,185,0.22)] text-[#ddbb83] hover:text-white inline-flex items-center gap-1 transition cursor-pointer"
            title="Copy structured ECO / DFM Review Note for Jira, Altium, or PCB Fab Query"
          >
            <ClipboardCopy className="w-3 h-3" />
            <span className="hidden xl:inline">ECO</span>
          </button>
        </div>
      </div>

      {/* Compact Bounded Drawer (max-h-240px so calculator inputs ALWAYS remain visible) */}
      {detailsOpen && (
        <div className="max-h-[240px] overflow-y-auto px-3 py-2.5 bg-[#0a1018] border-t border-[rgba(146,165,185,0.16)] space-y-2.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="text-[11.5px] font-bold text-white leading-snug min-w-0">
              {current.title}{' '}
              <span className="font-mono text-[10px] font-normal text-slate-400 ml-1">
                · {current.standard}
              </span>
            </div>
            <div className="flex items-center gap-1.5 shrink-0">
              <button
                type="button"
                onClick={() => {
                  setShowMyBoardChecklist((v) => !v);
                  onStartCheckMyBoard?.(current);
                }}
                className="px-2 py-0.5 rounded text-[10px] font-semibold bg-amber-500/14 hover:bg-amber-500/24 border border-amber-400/40 text-amber-200 inline-flex items-center gap-1 cursor-pointer"
              >
                <Sliders className="w-3 h-3" />
                Test My Board
              </button>
              <button
                type="button"
                onClick={onOpenCaseCatalog}
                className="px-2 py-0.5 rounded text-[10px] font-mono bg-[#111924] border border-[rgba(146,165,185,0.22)] text-slate-300 hover:text-white cursor-pointer"
              >
                All {CASE_LAB_ITEMS.length} Cases
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 xl:grid-cols-2 gap-2 text-[10.5px]">
            <div className="rounded-lg bg-[#f44336]/[0.06] border border-[#f44336]/22 px-2.5 py-1.5 flex items-start gap-2">
              <AlertOctagon className="w-3.5 h-3.5 text-[#f87171] shrink-0 mt-0.5" />
              <div className="text-slate-200 leading-snug">
                <span className="font-mono text-[9px] font-bold uppercase text-[#fca5a5] mr-1">
                  Symptom:
                </span>
                {current.ticket.symptom}
              </div>
            </div>
            <div className="rounded-lg bg-[#ddbb83]/[0.05] border border-[#ddbb83]/22 px-2.5 py-1.5 flex items-start gap-2">
              <Wrench className="w-3.5 h-3.5 text-[#ddbb83] shrink-0 mt-0.5" />
              <div className="text-slate-200 leading-snug">
                <span className="font-mono text-[9px] font-bold uppercase text-[#f2d69f] mr-1">
                  Root Cause:
                </span>
                {current.ticket.rootCause}
              </div>
            </div>
          </div>

          {/* Clean Tabular Engineering Parameter Diff (Zero raw camelCase, Zero undefined) */}
          {liveDeltas.length > 0 && (
            <div className="rounded-lg border border-[rgba(146,165,185,0.18)] bg-[#0d141f] overflow-hidden">
              <div className="px-2.5 py-1 bg-[#111a27] border-b border-[rgba(146,165,185,0.14)] flex items-center justify-between text-[9.5px] font-mono">
                <span className="uppercase tracking-wider text-[#53d1cc] font-bold">
                  Parameter Diff vs Rev A ({liveDeltas.length})
                </span>
                <button
                  type="button"
                  onClick={() => onSelectCaseStep?.(current, 0, { seekVideo: false })}
                  className="text-slate-400 hover:text-white inline-flex items-center gap-1 cursor-pointer"
                >
                  <RotateCcw className="w-2.5 h-2.5" />
                  Reset Rev A
                </button>
              </div>
              <table className="w-full text-left border-collapse font-mono text-[10px]">
                <thead>
                  <tr className="text-slate-500 border-b border-[rgba(146,165,185,0.1)]">
                    <th className="py-1 px-2.5 font-medium">Parameter</th>
                    <th className="py-1 px-2.5 font-medium text-right">Rev A</th>
                    <th className="py-1 px-2.5 font-medium text-right">Current</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[rgba(146,165,185,0.08)]">
                  {liveDeltas.map((d) => (
                    <tr key={d.key} className="hover:bg-white/[0.02]">
                      <td className="py-1 px-2.5 text-slate-300 font-sans text-[10.5px]">
                        {formatEngineeringKey(d.key)}
                      </td>
                      <td className="py-1 px-2.5 text-right text-[#fca5a5]/85 tabular-nums">
                        {formatEngineeringValue(d.before)}
                      </td>
                      <td className="py-1 px-2.5 text-right text-[#86efac] font-semibold tabular-nums">
                        {formatEngineeringValue(d.after)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {showMyBoardChecklist && current.ticket.criticalFields?.length > 0 && (
            <div className="rounded-lg bg-amber-500/[0.06] border border-amber-400/30 px-2.5 py-2 space-y-1.5">
              <div className="flex items-center justify-between text-[9.5px] font-mono text-amber-200 font-bold uppercase">
                <span>Check Your Own PCB — Key Inputs Below (Rev A Pinned as Design A)</span>
                <button
                  type="button"
                  onClick={() => setShowMyBoardChecklist(false)}
                  className="text-slate-400 hover:text-white cursor-pointer"
                >
                  Hide
                </button>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5 text-[10px]">
                {current.ticket.criticalFields.map((f) => (
                  <div
                    key={f.key}
                    className="rounded bg-[#0d141f] border border-[rgba(146,165,185,0.18)] px-2 py-1"
                  >
                    <div className="flex items-center justify-between font-mono text-[10px]">
                      <span className="text-[#53d1cc] font-semibold">{f.label}</span>
                      <span className="text-white font-bold">
                        {formatEngineeringValue(activeInputs[f.key])}
                      </span>
                    </div>
                    <div className="text-[9.5px] text-slate-400 leading-snug">{f.hint}</div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
