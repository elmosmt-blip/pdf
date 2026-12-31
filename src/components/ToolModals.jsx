import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  ArrowRight,
  Calculator,
  Copy,
  Download,
  FileCode2,
  GitCompare,
  HelpCircle,
  Info,
  Link2,
  Printer,
  RotateCcw,
  Search,
  Settings,
  X,
} from 'lucide-react';
import { MODULES, MODULE_GROUPS, UNSUPPORTED_FUNCTIONS } from '../registry/modules.js';
import {
  buildAbComparisonRows,
  captureDesignSnapshot,
  formatEngineeringKey,
} from '../engine/projectState.js';
import { FAB_PRESETS, FAB_PRESET_MAP } from '../engine/fabPresets.js';
import {
  exportAltiumStackupXml,
  exportIpc2581Xml,
  exportKiCadDru,
  exportKiCadStackupJson,
  exportStackupBomCsv,
} from '../engine/exporters/edaExporters.js';
import { getMcpClientConfigSnippet, MCP_TOOL_CATALOG } from '../engine/mcpTools.js';
import { FabPresetStrip } from './FabPresetStrip.jsx';
import CaseLabModal from './CaseLabModal.jsx';

function ModalFrame({ title, icon: Icon, onClose, widthClass = 'max-w-xl', children }) {
  useEffect(() => {
    const onKey = (e) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onClose]);

  return (
    <div
      className="fixed inset-0 z-[80] bg-black/75 backdrop-blur-sm flex items-center justify-center p-4"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div
        className={`w-full ${widthClass} bg-[#111820] border border-[rgba(146,165,185,0.22)] rounded-2xl shadow-2xl overflow-hidden flex flex-col max-h-[86vh]`}
      >
        <div className="flex items-center justify-between px-5 py-3.5 bg-[#0b1119] border-b border-[rgba(146,165,185,0.18)]">
          <div className="flex items-center gap-2.5 text-[14px] font-semibold text-white">
            {Icon && <Icon className="w-4 h-4 text-[#53d1cc]" />}
            <span>{title}</span>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-white/[0.06] transition"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
        <div className="p-5 overflow-y-auto text-[13px] text-slate-200">{children}</div>
      </div>
    </div>
  );
}

// Safe scientific expression parser (supports scientific notation 1e6 / 1e-6 and Euler's constant e)
function evalScientific(expr, ansVal = 0) {
  const cleaned = expr
    .replace(/\bAns\b/gi, `(${ansVal})`)
    .replace(/\bpi\b/gi, `(${Math.PI})`)
    .replace(/(?<![0-9.])\be\b(?![+\-0-9])/gi, `(${Math.E})`)
    .replace(/×/g, '*')
    .replace(/÷/g, '/')
    .replace(/\^/g, '**')
    .replace(/\bsqrt\(/gi, 'Math.sqrt(')
    .replace(/\bsin\(/gi, 'Math.sin(')
    .replace(/\bcos\(/gi, 'Math.cos(')
    .replace(/\btan\(/gi, 'Math.tan(')
    .replace(/\blog10\(/gi, 'Math.log10(')
    .replace(/\blog\(/gi, 'Math.log10(')
    .replace(/\bln\(/gi, 'Math.log(')
    .replace(/\babs\(/gi, 'Math.abs(');

  if (!/^[0-9eE+\-*/().,\sMathsqrtincoalgb]+$/.test(cleaned)) {
    throw new Error('Invalid characters in expression');
  }
  // eslint-disable-next-line no-new-func
  const res = Function(`"use strict"; return (${cleaned});`)();
  if (typeof res !== 'number' || !Number.isFinite(res)) {
    throw new Error('Result is not finite');
  }
  return res;
}

function ScientificCalculatorModal({ onClose }) {
  const [expr, setExpr] = useState('1/(2*pi*1e6*1e-6)');
  const [ans, setAns] = useState(0.159155);
  const [error, setError] = useState('');
  const [history, setHistory] = useState([
    { expr: '0.35 / 1e-9 / 1e6', res: '350' },
  ]);

  const runEval = () => {
    try {
      const val = evalScientific(expr, ans);
      setAns(val);
      setError('');
      setHistory((h) => [{ expr, res: String(Number(val.toPrecision(10))) }, ...h.slice(0, 7)]);
    } catch (e) {
      setError(e.message);
    }
  };

  const keys = [
    ['7', '8', '9', '/', 'sqrt('],
    ['4', '5', '6', '*', 'log('],
    ['1', '2', '3', '-', 'ln('],
    ['0', '.', 'e', '+', 'pi'],
    ['(', ')', '^', 'Ans', 'C'],
  ];

  return (
    <ModalFrame title="Engineering Scientific Calculator" icon={Calculator} onClose={onClose} widthClass="max-w-md">
      <div className="flex flex-col gap-3">
        <div className="smt-card-deep p-3">
          <input
            type="text"
            value={expr}
            onChange={(e) => setExpr(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && runEval()}
            className="w-full bg-transparent text-white font-mono text-[14px] focus:outline-none"
            placeholder="Enter expression e.g. 2*pi*1e6*1e-3"
          />
          <div className="mt-1.5 flex items-center justify-between text-[12px] font-mono">
            <span className="text-[#f87171]">{error}</span>
            <span className="text-[#53d1cc] font-bold text-[16px]">
              = {Number.isFinite(ans) ? Number(ans.toPrecision(10)) : 'Err'}
            </span>
          </div>
        </div>

        <div className="grid grid-cols-5 gap-1.5">
          {keys.flat().map((k) => (
            <button
              key={k}
              type="button"
              onClick={() => {
                if (k === 'C') {
                  setExpr('');
                  setError('');
                } else {
                  setExpr((prev) => prev + k);
                }
              }}
              className="smt-btn py-2 text-[12px] font-mono"
            >
              {k}
            </button>
          ))}
        </div>

        <button
          type="button"
          onClick={runEval}
          className="smt-btn smt-btn-primary py-2.5 text-[13px]"
        >
          = Evaluate
        </button>

        {history.length > 0 && (
          <div className="smt-card-deep p-2.5 max-h-32 overflow-y-auto">
            <div className="font-mono text-[10px] uppercase tracking-wider text-slate-500 mb-1.5">
              History
            </div>
            {history.map((item, i) => (
              <button
                key={i}
                type="button"
                onClick={() => setExpr(item.expr)}
                className="w-full flex justify-between text-[11.5px] font-mono py-0.5 hover:text-[#53d1cc]"
              >
                <span className="truncate text-slate-400">{item.expr}</span>
                <span className="text-[#53d1cc] ml-2">{item.res}</span>
              </button>
            ))}
          </div>
        )}
      </div>
    </ModalFrame>
  );
}

function AsciiEditorModal({ onClose }) {
  const [text, setText] = useState('PCB Engineering Toolkit PCB Workbench — Stack-up Notes\nFR-4 STD | Dk=4.6 | Tg=130C');
  const [copied, setCopied] = useState(false);

  const hex = Array.from(text)
    .map((ch) => ch.charCodeAt(0).toString(16).toUpperCase().padStart(2, '0'))
    .join(' ');
  const dec = Array.from(text)
    .map((ch) => ch.charCodeAt(0))
    .join(' ');

  const downloadTxt = () => {
    const blob = new Blob([text], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'pcb-workbench-notes.txt';
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <ModalFrame title="ASCII Editor & Hex / Dec Inspector" icon={FileCode2} onClose={onClose} widthClass="max-w-2xl">
      <div className="flex flex-col gap-3">
        <div className="flex items-center justify-between">
          <span className="font-mono text-[11px] text-slate-400">
            Length: {text.length} chars · {text.split('\n').length} lines
          </span>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => {
                navigator.clipboard?.writeText(hex);
                setCopied(true);
                setTimeout(() => setCopied(false), 1200);
              }}
              className="smt-btn px-3 py-1.5 text-[11.5px] flex items-center gap-1.5"
            >
              <Copy className="w-3.5 h-3.5" />
              {copied ? 'Copied Hex!' : 'Copy Hex'}
            </button>
            <button
              type="button"
              onClick={downloadTxt}
              className="smt-btn smt-btn-primary px-3 py-1.5 text-[11.5px] flex items-center gap-1.5"
            >
              <Download className="w-3.5 h-3.5" />
              Save .TXT
            </button>
          </div>
        </div>

        <textarea
          rows={5}
          value={text}
          onChange={(e) => setText(e.target.value)}
          className="smt-input w-full p-3 text-[12.5px] font-mono resize-y"
        />

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <div className="text-[11px] font-semibold text-slate-300 mb-1.5">Hexadecimal (ASCII)</div>
            <div className="smt-readout p-2.5 text-[11px] h-24 overflow-y-auto break-all text-[#53d1cc]">
              {hex || '—'}
            </div>
          </div>
          <div>
            <div className="text-[11px] font-semibold text-slate-300 mb-1.5">Decimal Codes</div>
            <div className="smt-readout p-2.5 text-[11px] h-24 overflow-y-auto break-all text-[#a78bfa]">
              {dec || '—'}
            </div>
          </div>
        </div>

        <div className="smt-card-deep p-3">
          <div className="text-[11px] font-semibold text-slate-300 mb-2">
            Printable ASCII Quick Reference (Click to Insert)
          </div>
          <div className="grid grid-cols-8 sm:grid-cols-12 gap-1 max-h-32 overflow-y-auto font-mono text-[10.5px]">
            {Array.from({ length: 95 }, (_, i) => i + 32).map((code) => (
              <button
                key={code}
                type="button"
                onClick={() => setText((t) => t + String.fromCharCode(code))}
                className="bg-[#111820] hover:bg-[#53d1cc]/20 border border-[rgba(146,165,185,0.18)] hover:border-[#53d1cc]/55 rounded px-1 py-0.5 text-center transition"
                title={`Dec ${code} | Hex 0x${code.toString(16).toUpperCase()}`}
              >
                <div className="text-white font-bold">{code === 32 ? 'SP' : String.fromCharCode(code)}</div>
                <div className="text-[9px] text-slate-500">{code.toString(16).toUpperCase()}</div>
              </button>
            ))}
          </div>
        </div>
      </div>
    </ModalFrame>
  );
}

function CommandPaletteModal({
  onClose,
  onSelectModule,
  onCopyShareLink,
  onExportJSON,
  onPinDesignA,
  onOpenAbCompare,
  onToggleUnits,
  onApplyFabPreset,
  onOpenEdaExport,
  onOpenSignOff,
  globalOpts,
}) {
  const [query, setQuery] = useState('');
  const [selIdx, setSelIdx] = useState(0);
  const inputRef = useRef(null);

  useEffect(() => {
    inputRef.current?.focus();
  }, []);

  const items = useMemo(() => {
    const q = query.trim().toLowerCase();
    const modItems = MODULES.map((m) => ({
      id: `mod:${m.id}`,
      kind: 'module',
      title: m.tabLabel,
      subtitle: `${m.menuLabel} · ${m.standard}`,
      badge: MODULE_GROUPS[m.group]?.split('—')[0]?.trim() || m.group,
      keywords: `${m.id} ${m.tabLabel} ${m.menuLabel} ${m.standard} ${m.group}`.toLowerCase(),
      run: () => {
        onSelectModule(m.id);
        onClose();
      },
    }));

    const quickActions = [
      {
        id: 'act:share',
        kind: 'action',
        title: 'Copy Shareable URL (#cfg=)',
        subtitle: 'Encode active module inputs & global substrate into shareable link',
        badge: 'ACTION',
        keywords: 'share link url hash cfg copy',
        run: () => {
          onCopyShareLink?.();
          onClose();
        },
      },
      {
        id: 'act:pin-a',
        kind: 'action',
        title: 'Pin Current State as Design A (Baseline)',
        subtitle: 'Freeze current inputs and KPIs for A/B comparison',
        badge: 'ACTION',
        keywords: 'pin baseline design a snapshot compare',
        run: () => {
          onPinDesignA?.();
          onClose();
        },
      },
      {
        id: 'act:ab',
        kind: 'action',
        title: 'Open A/B Design Comparison Diff',
        subtitle: 'Compare pinned Baseline A vs Live Candidate B side-by-side',
        badge: 'ACTION',
        keywords: 'ab compare diff snapshot baseline candidate',
        run: () => {
          onOpenAbCompare?.();
        },
      },
      {
        id: 'act:units',
        kind: 'action',
        title: `Switch Units to ${globalOpts?.units === 'Metric' ? 'Imperial (mils/in)' : 'Metric (mm/µm)'}`,
        subtitle: 'Toggle global engineering measurement system across all 34 modules',
        badge: 'ACTION',
        keywords: 'units metric imperial mils mm toggle',
        run: () => {
          onToggleUnits?.();
          onClose();
        },
      },
      {
        id: 'act:eda-export',
        kind: 'action',
        title: 'Open EDA Export Studio (IPC-2581 / Altium / KiCad / BOM)',
        subtitle: 'Preview, copy, or download IPC-2581C XML, Altium .stackupx, KiCad .kicad_dru & BOM CSV',
        badge: 'EDA',
        keywords: 'eda export ipc2581 ipc-2581 altium stackupx kicad dru bom csv xml',
        run: () => {
          onOpenEdaExport?.();
        },
      },
      {
        id: 'act:signoff',
        kind: 'action',
        title: 'Open Engineering Design Sign-Off Report (PDF / HTML + 3D Snapshot)',
        subtitle: 'Generate 1-page release sign-off sheet with embedded WebGL 3D view & audit table',
        badge: 'REPORT',
        keywords: 'signoff sign-off report pdf html print snapshot 3d',
        run: () => {
          onOpenSignOff?.();
        },
      },
      {
        id: 'act:export',
        kind: 'action',
        title: 'Export Project Configuration (JSON)',
        subtitle: 'Download complete 34-module project snapshot as JSON file',
        badge: 'ACTION',
        keywords: 'export json save backup download',
        run: () => {
          onExportJSON?.();
          onClose();
        },
      },
      ...FAB_PRESETS.map((p) => ({
        id: `fab:${p.id}`,
        kind: 'action',
        title: `Apply Fab Preset: ${p.label}`,
        subtitle: `${p.tier} — Min ${p.dfm.minTraceWidthMm}mm track, Ø${p.dfm.minDrillMm}mm drill`,
        badge: 'FAB',
        keywords: `fab preset ${p.vendor} ${p.code} ${p.label} ${p.tier}`.toLowerCase(),
        run: () => {
          onApplyFabPreset?.(p.id);
          onClose();
        },
      })),
    ];

    const all = [...modItems, ...quickActions];
    if (!q) return all;
    return all.filter((it) => it.keywords.includes(q) || it.title.toLowerCase().includes(q));
  }, [
    query,
    onSelectModule,
    onClose,
    onCopyShareLink,
    onPinDesignA,
    onOpenAbCompare,
    onToggleUnits,
    onExportJSON,
    onApplyFabPreset,
    onOpenEdaExport,
    onOpenSignOff,
    globalOpts,
  ]);

  useEffect(() => {
    setSelIdx(0);
  }, [query]);

  const handleKeyDown = (e) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setSelIdx((i) => Math.min(items.length - 1, i + 1));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setSelIdx((i) => Math.max(0, i - 1));
    } else if (e.key === 'Enter' && items[selIdx]) {
      e.preventDefault();
      items[selIdx].run();
    }
  };

  return (
    <ModalFrame
      title={`Command Palette — ${MODULES.length} Engineering Modules & Actions`}
      icon={Search}
      onClose={onClose}
      widthClass="max-w-2xl"
    >
      <div className="flex flex-col gap-3">
        <div className="relative">
          <Search className="w-4 h-4 text-[#53d1cc] absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Type module name, IPC/IEC standard (e.g. 'IEC 60664', 'stencil', 'impedance', 'via') or action..."
            className="w-full pl-9 pr-3 py-2.5 rounded-lg bg-[#0b1119] border border-[#53d1cc]/45 text-[13px] text-white outline-none focus:border-[#53d1cc]"
          />
        </div>

        <div className="max-h-[360px] overflow-y-auto divide-y divide-[rgba(146,165,185,0.12)] border border-[rgba(146,165,185,0.16)] rounded-lg bg-[#0b1119]">
          {items.length === 0 ? (
            <div className="p-6 text-center text-slate-400 text-[12px]">
              No matching modules or actions for &ldquo;{query}&rdquo;
            </div>
          ) : (
            items.map((item, idx) => (
              <button
                key={item.id}
                type="button"
                onMouseEnter={() => setSelIdx(idx)}
                onClick={item.run}
                className={`w-full px-3.5 py-2 text-left flex items-center justify-between gap-3 transition cursor-pointer ${
                  idx === selIdx ? 'bg-[#53d1cc]/18 text-white' : 'text-slate-200 hover:bg-[#14202d]'
                }`}
              >
                <div className="min-w-0">
                  <div className="text-[12.5px] font-semibold truncate">{item.title}</div>
                  <div className="text-[10.5px] text-slate-400 truncate">{item.subtitle}</div>
                </div>
                <span
                  className={`px-2 py-0.5 rounded text-[9.5px] font-mono shrink-0 border ${
                    item.kind === 'action'
                      ? 'bg-[#ddbb83]/15 text-[#ddbb83] border-[#ddbb83]/40'
                      : 'bg-[#53d1cc]/10 text-[#6edcd8] border-[#53d1cc]/35'
                  }`}
                >
                  {item.badge}
                </span>
              </button>
            ))
          )}
        </div>
        <div className="flex items-center justify-between text-[10.5px] font-mono text-slate-400">
          <span>↑↓ Navigate · Enter Open · Esc Close</span>
          <span>Shortcut: Ctrl+K / ⌘K</span>
        </div>
      </div>
    </ModalFrame>
  );
}

function AbCompareModal({
  onClose,
  designA,
  activeModule,
  activeInputs,
  activeResult,
  globalOpts,
  kpiSummary,
  onPinDesignA,
  onRestoreDesignA,
}) {
  const liveB = useMemo(
    () =>
      captureDesignSnapshot({
        label: 'Live Design B',
        moduleMeta: activeModule,
        inputs: activeInputs,
        globalOpts,
        result: activeResult,
        kpiSummary,
      }),
    [activeModule, activeInputs, globalOpts, activeResult, kpiSummary]
  );

  const [showUnchanged, setShowUnchanged] = useState(false);

  const sameModule = designA && designA.moduleId === liveB.moduleId;
  const { inputDiffs, resultDiffs } = useMemo(
    () => (sameModule ? buildAbComparisonRows(designA, liveB) : { inputDiffs: [], resultDiffs: [] }),
    [sameModule, designA, liveB]
  );

  const META_OUTPUT_KEYS = new Set(['status', 'statusText', 'analysisMode', 'ipcStandard', 'breakoutRule']);
  const changedInputs = useMemo(() => inputDiffs.filter((r) => r.changed), [inputDiffs]);
  const numericOutputs = useMemo(
    () => resultDiffs.filter((r) => !META_OUTPUT_KEYS.has(r.key)),
    [resultDiffs]
  );
  const changedOutputs = useMemo(
    () => numericOutputs.filter((r) => r.changed),
    [numericOutputs]
  );
  const visibleOutputs = showUnchanged ? numericOutputs : changedOutputs;

  const fmtVal = (v) => {
    if (v === undefined || v === null) return '—';
    if (typeof v === 'boolean') return v ? 'ON' : 'OFF';
    if (typeof v === 'number') return Number(v.toPrecision(5));
    return String(v);
  };

  const signalToneClass = (sig = '') => {
    const s = sig.toUpperCase();
    if (s.includes('CRITICAL') || s.includes('FAIL')) return 'text-[#f87171]';
    if (s.includes('OK') || s.includes('PASS')) return 'text-[#4ade80]';
    return 'text-[#f6c343]';
  };

  return (
    <ModalFrame
      title="A/B Design Snapshot Comparison"
      icon={GitCompare}
      onClose={onClose}
      widthClass="max-w-3xl"
    >
      {!designA ? (
        <div className="smt-card-deep p-6 text-center space-y-3">
          <div className="text-[14px] font-semibold text-white">No Baseline Design A Pinned Yet</div>
          <p className="text-[12px] text-slate-400 max-w-md mx-auto">
            Pin your current module parameters as <strong>Design A</strong>, tweak substrate, etch
            factor, slot geometry, or stencil thickness, then re-open <strong>A/B Compare</strong> to
            inspect exact side-by-side deltas.
          </p>
          <button
            type="button"
            onClick={() => onPinDesignA?.()}
            className="smt-btn smt-btn-primary px-4 py-2 text-[12px]"
          >
            Pin Current &ldquo;{activeModule.tabLabel}&rdquo; as Design A
          </button>
        </div>
      ) : (
        <div className="space-y-3.5">
          {/* Header Actions + Summary Cards */}
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="text-[11.5px] font-mono text-slate-300">
              Baseline A: <span className="text-[#ddbb83] font-semibold">{designA.moduleLabel}</span> ({designA.substrate})
              {!sameModule && (
                <span className="ml-2 text-amber-400">
                  (Live B is on {liveB.moduleLabel} — switch back to {designA.moduleLabel} for row-by-row diff)
                </span>
              )}
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => onPinDesignA?.()}
                className="smt-btn px-2.5 py-1 text-[11px] font-mono"
              >
                Re-Pin Current as A
              </button>
              <button
                type="button"
                onClick={() => {
                  onRestoreDesignA?.();
                  onClose();
                }}
                className="smt-btn px-2.5 py-1 text-[11px] font-mono text-[#ddbb83] flex items-center gap-1"
              >
                <RotateCcw className="w-3 h-3" />
                Restore A
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div className="smt-card-deep p-3 border-l-2 border-l-[#ddbb83]">
              <div className="flex items-center justify-between gap-2 text-[10px] font-mono uppercase mb-1">
                <span className="text-[#ddbb83]">{designA.label || 'Design A'} (Baseline)</span>
                <span className={`font-bold ${signalToneClass(designA.releaseSignal)}`}>
                  {designA.releaseSignal}
                </span>
              </div>
              <div className="text-[13px] font-mono font-bold text-white">
                {designA.kpiPrimary?.label}: <span className="text-[#ddbb83]">{designA.kpiPrimary?.value}</span>
              </div>
              <div className="text-[11.5px] font-mono text-slate-300 mt-0.5">
                {designA.kpiSecondary?.label}: {designA.kpiSecondary?.value}
              </div>
            </div>
            <div className="smt-card-deep p-3 border-l-2 border-l-[#53d1cc]">
              <div className="flex items-center justify-between gap-2 text-[10px] font-mono uppercase mb-1">
                <span className="text-[#53d1cc]">Design B (Live Candidate)</span>
                <span className={`font-bold ${signalToneClass(liveB.releaseSignal)}`}>
                  {liveB.releaseSignal}
                </span>
              </div>
              <div className="text-[13px] font-mono font-bold text-white">
                {liveB.kpiPrimary?.label}: <span className="text-[#53d1cc]">{liveB.kpiPrimary?.value}</span>
              </div>
              <div className="text-[11.5px] font-mono text-slate-300 mt-0.5">
                {liveB.kpiSecondary?.label}: {liveB.kpiSecondary?.value}
              </div>
            </div>
          </div>

          {sameModule && (
            <>
              <div className="smt-card-deep p-3">
                <div className="smt-kicker text-[10px] mb-2">
                  CHANGED INPUT PARAMETERS ({changedInputs.length} changed)
                </div>
                <div className="max-h-56 overflow-y-auto font-mono text-[11px]">
                  {changedInputs.length === 0 ? (
                    <div className="text-slate-400">No input differences yet — modify any parameter to compare!</div>
                  ) : (
                    <table className="w-full border-collapse">
                      <thead className="text-slate-400 border-b border-slate-700 sticky top-0 bg-[#0b1119]">
                        <tr>
                          <th className="py-1 text-left">Parameter</th>
                          <th className="py-1 text-right">Design A</th>
                          <th className="py-1 text-right">Design B</th>
                          <th className="py-1 text-right">Delta (B−A)</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-800">
                        {changedInputs.map((r) => (
                          <tr key={r.key}>
                            <td className="py-1.5 text-slate-200">{formatEngineeringKey(r.key)}</td>
                            <td className="py-1.5 text-right text-[#ddbb83]">{fmtVal(r.a)}</td>
                            <td className="py-1.5 text-right text-[#53d1cc] font-semibold">{fmtVal(r.b)}</td>
                            <td className="py-1.5 text-right text-slate-200">
                              {r.delta !== null
                                ? `${r.delta >= 0 ? '+' : ''}${fmtVal(r.delta)}${r.deltaPct !== null ? ` (${r.deltaPct >= 0 ? '+' : ''}${r.deltaPct.toFixed(1)}%)` : ''}`
                                : 'Changed'}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  )}
                </div>
              </div>

              <div className="smt-card-deep p-3">
                <div className="flex items-center justify-between gap-2 mb-2">
                  <div className="smt-kicker text-[10px]">
                    SOLVED OUTPUT DELTAS ({changedOutputs.length} changed)
                  </div>
                  {numericOutputs.length > changedOutputs.length && (
                    <button
                      type="button"
                      onClick={() => setShowUnchanged((v) => !v)}
                      className="font-mono text-[10px] text-slate-400 hover:text-[#53d1cc] transition cursor-pointer"
                    >
                      {showUnchanged
                        ? 'Hide unchanged'
                        : `Show unchanged (${numericOutputs.length - changedOutputs.length})`}
                    </button>
                  )}
                </div>
                <div className="max-h-64 overflow-y-auto font-mono text-[11px]">
                  {visibleOutputs.length === 0 ? (
                    <div className="text-slate-400">All solved outputs match Design A.</div>
                  ) : (
                    <table className="w-full border-collapse">
                      <thead className="text-slate-400 border-b border-slate-700 sticky top-0 bg-[#0b1119]">
                        <tr>
                          <th className="py-1 text-left">Metric</th>
                          <th className="py-1 text-right">Design A</th>
                          <th className="py-1 text-right">Design B</th>
                          <th className="py-1 text-right">Delta (B−A)</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-800">
                        {visibleOutputs.map((r) => (
                          <tr key={r.key} className={r.changed ? 'bg-[#53d1cc]/[0.05]' : 'opacity-55'}>
                            <td className="py-1.5 text-slate-200">{formatEngineeringKey(r.key)}</td>
                            <td className="py-1.5 text-right text-[#ddbb83]">{fmtVal(r.a)}</td>
                            <td className="py-1.5 text-right text-[#53d1cc] font-semibold">{fmtVal(r.b)}</td>
                            <td className="py-1.5 text-right text-slate-200">
                              {r.delta !== null
                                ? `${r.delta >= 0 ? '+' : ''}${fmtVal(r.delta)}${r.deltaPct !== null ? ` (${r.deltaPct >= 0 ? '+' : ''}${r.deltaPct.toFixed(1)}%)` : ''}`
                                : r.changed
                                ? 'Changed'
                                : '—'}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  )}
                </div>
              </div>
            </>
          )}
        </div>
      )}
    </ModalFrame>
  );
}

function EdaExportModal({
  onClose,
  activeFabId,
  onApplyFabPreset,
  stackupLayers,
  stackupResult,
  iecResult,
  globalOpts,
  onExportEda,
}) {
  const [format, setFormat] = useState('ipc2581');
  const [copied, setCopied] = useState(false);
  const fabPreset = activeFabId ? FAB_PRESET_MAP[activeFabId] : null;

  const formats = [
    { id: 'ipc2581', label: 'IPC-2581C (.xml)', desc: 'Cadence Allegro / Altium / Siemens / Ansys SIwave' },
    { id: 'altium', label: 'Altium (.stackupx)', desc: 'Altium Designer Layer Stack Manager XML' },
    { id: 'kicad-stackup', label: 'KiCad Stackup (.json)', desc: 'KiCad 8/9/10 normalized JSON + (stackup ...) S-expr' },
    { id: 'kicad-dru', label: 'KiCad DRC (.kicad_dru)', desc: 'Reverse-order custom rules (Fab + Impedance + IEC HV)' },
    { id: 'bom-csv', label: 'Stackup BOM (.csv)', desc: 'Fabrication drawing layer & dielectric BOM' },
    { id: 'mcp-server', label: `MCP Server (${MCP_TOOL_CATALOG.length} Tools)`, desc: 'JSON-RPC 2.0 stdio server config + 34 calculators & importer for AI Agents' },
  ];

  const previewText = useMemo(() => {
    const params = {
      layers: stackupLayers || [],
      globalOpts,
      fabPreset,
      stackupResult,
    };
    if (format === 'ipc2581') return exportIpc2581Xml(params);
    if (format === 'altium') return exportAltiumStackupXml(params);
    if (format === 'kicad-stackup') return exportKiCadStackupJson(params);
    if (format === 'kicad-dru') return exportKiCadDru({ fabPreset, stackupResult, iecResult });
    if (format === 'mcp-server') {
      const toolLines = MCP_TOOL_CATALOG.map((tl, idx) => `  ${String(idx + 1).padStart(2, ' ')}. ${tl.name} — ${tl.description}`).join('\n');
      return `// Add to Claude Desktop / Cursor / VS Code MCP config:\n${getMcpClientConfigSnippet()}\n\n// Registered Deterministic Engineering Tools (${MCP_TOOL_CATALOG.length}):\n${toolLines}`;
    }
    return exportStackupBomCsv(params);
  }, [format, stackupLayers, globalOpts, fabPreset, stackupResult, iecResult]);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(previewText);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      /* clipboard may be unavailable in non-secure context */
    }
  };

  return (
    <ModalFrame
      title="EDA Stackup, DRC Rules & BOM Export Studio"
      icon={FileCode2}
      onClose={onClose}
      widthClass="max-w-4xl"
    >
      <div className="space-y-3">
        <FabPresetStrip activeFabId={activeFabId} onApplyFabPreset={onApplyFabPreset} compact />

        <div className="flex flex-wrap gap-1.5">
          {formats.map((f) => (
            <button
              key={f.id}
              type="button"
              onClick={() => setFormat(f.id)}
              className={`px-2.5 py-1.5 rounded-lg border text-[11px] font-mono transition cursor-pointer ${
                format === f.id
                  ? 'bg-[#53d1cc]/18 border-[#53d1cc] text-white font-semibold'
                  : 'bg-[#0b1119] border-[rgba(146,165,185,0.22)] text-slate-300 hover:border-[#ddbb83]/60'
              }`}
            >
              {f.label}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2 bg-[#0b1119] border border-[rgba(146,165,185,0.18)] rounded-lg px-3 py-2">
          <div className="text-[11.5px] text-slate-300">
            <strong className="text-[#ddbb83]">{formats.find((f) => f.id === format)?.label}</strong>
            <span className="mx-2 text-slate-600">·</span>
            <span>{formats.find((f) => f.id === format)?.desc}</span>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={handleCopy}
              className="smt-btn smt-btn-subtle px-3 py-1.5 text-[11.5px] flex items-center gap-1.5"
            >
              <Copy className="w-3.5 h-3.5" />
              {copied ? 'Copied!' : 'Copy'}
            </button>
            <button
              type="button"
              onClick={() => onExportEda?.(format)}
              className="smt-btn smt-btn-primary px-3.5 py-1.5 text-[11.5px] flex items-center gap-1.5"
            >
              <Download className="w-3.5 h-3.5" />
              Download File
            </button>
          </div>
        </div>

        <pre className="bg-[#080d14] border border-[rgba(146,165,185,0.18)] rounded-lg p-3 text-[11px] font-mono text-[#cbd5e1] max-h-[340px] overflow-auto whitespace-pre leading-relaxed">
          {previewText}
        </pre>
      </div>
    </ModalFrame>
  );
}

export default function ToolModals({
  modal,
  onClose,
  programOpts,
  onChangeProgramOpts,
  activeModule,
  activeInputs,
  activeResult,
  globalOpts,
  kpiSummary,
  designA,
  activeFabId,
  stackupLayers,
  stackupResult,
  iecResult,
  snapshotDataUrl,
  onApplyFabPreset,
  onExportEda,
  onDownloadSignOffHtml,
  onRefreshSnapshot,
  onPinDesignA,
  onRestoreDesignA,
  onCopyShareLink,
  onExportJSON,
  onToggleUnits,
  onSelectModule,
  activeCaseState = null,
  onOpenCase = null,
  onOpenCaseWithVideo = null,
  onOpenCaseAbDiff = null,
  onCopyCaseLink = null,
}) {
  if (!modal) return null;
  if (modal === 'case-lab' || modal === 'reel-presets') {
    return (
      <CaseLabModal
        activeCaseState={activeCaseState}
        onClose={onClose}
        onOpenCase={onOpenCase}
        onOpenCaseWithVideo={onOpenCaseWithVideo}
        onOpenCaseAbDiff={onOpenCaseAbDiff}
        onCopyCaseLink={onCopyCaseLink}
      />
    );
  }
  if (modal === 'command-palette') {
    return (
      <CommandPaletteModal
        onClose={onClose}
        onSelectModule={onSelectModule}
        onCopyShareLink={onCopyShareLink}
        onExportJSON={onExportJSON}
        onPinDesignA={onPinDesignA}
        onOpenAbCompare={() => onSelectModule?.('__open_ab__')}
        onOpenEdaExport={() => onSelectModule?.('__open_eda__')}
        onOpenSignOff={() => onSelectModule?.('__open_print__')}
        onApplyFabPreset={onApplyFabPreset}
        onToggleUnits={onToggleUnits}
        globalOpts={globalOpts}
      />
    );
  }
  if (modal === 'eda-export') {
    return (
      <EdaExportModal
        onClose={onClose}
        activeFabId={activeFabId}
        onApplyFabPreset={onApplyFabPreset}
        stackupLayers={stackupLayers}
        stackupResult={stackupResult}
        iecResult={iecResult}
        globalOpts={globalOpts}
        onExportEda={onExportEda}
      />
    );
  }
  if (modal === 'ab-compare') {
    return (
      <AbCompareModal
        onClose={onClose}
        designA={designA}
        activeModule={activeModule}
        activeInputs={activeInputs}
        activeResult={activeResult}
        globalOpts={globalOpts}
        kpiSummary={kpiSummary}
        onPinDesignA={onPinDesignA}
        onRestoreDesignA={onRestoreDesignA}
      />
    );
  }

  if (modal === 'calculator') return <ScientificCalculatorModal onClose={onClose} />;
  if (modal === 'ascii') return <AsciiEditorModal onClose={onClose} />;

  if (modal === 'options') {
    return (
      <ModalFrame title="Program Options" icon={Settings} onClose={onClose} widthClass="max-w-md">
        <div className="flex flex-col gap-3">
          <div className="flex items-center justify-between smt-card-deep p-3">
            <div>
              <div className="font-semibold text-white">Decimal Separator</div>
              <div className="text-[11px] text-slate-400">Match US (.) or EU/RU (,) notation</div>
            </div>
            <div className="flex gap-1.5">
              {['.', ','].map((s) => (
                <button
                  key={s}
                  type="button"
                  onClick={() => onChangeProgramOpts({ decimalSeparator: s })}
                  className={`px-3 py-1 rounded-lg text-[12px] font-mono font-semibold border transition ${
                    programOpts.decimalSeparator === s
                      ? 'bg-[#53d1cc]/15 border-[#53d1cc]/65 text-[#6edcd8]'
                      : 'bg-[#111820] border-[rgba(146,165,185,0.22)] text-slate-300'
                  }`}
                >
                  {s === '.' ? 'Dot (.)' : 'Comma (,)'}
                </button>
              ))}
            </div>
          </div>

          <label className="flex items-center justify-between smt-card-deep p-3 cursor-pointer">
            <div>
              <div className="font-semibold text-white">5-Digit Engineering π Precision (3.14159)</div>
              <div className="text-[11px] text-slate-400">
                Use 3.14159 for deterministic LC resonance &amp; reactance parity
              </div>
            </div>
            <input
              type="checkbox"
              checked={programOpts.useSaturnPi}
              onChange={(e) => onChangeProgramOpts({ useSaturnPi: e.target.checked })}
              className="smt-checkbox w-4 h-4"
            />
          </label>

          <label className="flex items-center justify-between smt-card-deep p-3 cursor-pointer">
            <div>
              <div className="font-semibold text-white">Real-Time Auto-Solve</div>
              <div className="text-[11px] text-slate-400">
                Recalculate &amp; update 3D geometry immediately on every input edit
              </div>
            </div>
            <input
              type="checkbox"
              checked={programOpts.autoSolve}
              onChange={(e) => onChangeProgramOpts({ autoSolve: e.target.checked })}
              className="smt-checkbox w-4 h-4"
            />
          </label>

          <label className="flex items-center justify-between smt-card-deep p-3 cursor-pointer">
            <div>
              <div className="font-semibold text-white">Show 3D E/B Field Lines by Default</div>
              <div className="text-[11px] text-slate-400">
                Display animated electric &amp; magnetic flux overlays in WebGL viewport
              </div>
            </div>
            <input
              type="checkbox"
              checked={programOpts.showFieldLines}
              onChange={(e) => onChangeProgramOpts({ showFieldLines: e.target.checked })}
              className="smt-checkbox w-4 h-4"
            />
          </label>
        </div>
      </ModalFrame>
    );
  }

  if (modal === 'unsupported') {
    return (
      <ModalFrame title="Legacy / Deprecated Calculations" icon={Info} onClose={onClose}>
        <p className="text-slate-400 mb-3.5 leading-relaxed">
          Legacy PCB calculations superseded by updated IPC standards are listed below with direct
          links to their modern replacements:
        </p>
        <div className="flex flex-col gap-2.5">
          {UNSUPPORTED_FUNCTIONS.map((uf) => (
            <div
              key={uf.id}
              className="smt-card-deep p-3.5 flex flex-col gap-1.5"
            >
              <div className="font-semibold text-[#f0b355]">{uf.name}</div>
              <div className="text-[12px] text-slate-300 leading-relaxed">{uf.reason}</div>
              <button
                type="button"
                onClick={() => {
                  onSelectModule(uf.replacementId);
                  onClose();
                }}
                className="self-start mt-1.5 smt-btn smt-btn-primary px-3 py-1.5 text-[11.5px] flex items-center gap-1.5"
              >
                Open Modern Replacement
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
            </div>
          ))}
        </div>
      </ModalFrame>
    );
  }

  if (modal === 'help' || modal === 'about') {
    return (
      <ModalFrame title="Engineering Standards & Formula Reference" icon={HelpCircle} onClose={onClose} widthClass="max-w-2xl">
        <div className="space-y-2.5 text-[12.5px]">
          {[
            ['IPC-2251 (Bandwidth & Max Length)', 'BW = 0.35 / tr; Microstrip propagation speed & λ/k frequency-domain critical trace length.'],
            ['IPC-2141A & Hammerstad–Jensen (Impedance & Er_eff)', 'Accurate microstrip, embedded microstrip, stripline, asymmetric stripline, and grounded coplanar waveguide Z0 & Kirschning–Jansen frequency dispersion.'],
            ['IPC-2152 w/ Modifiers (Via & Conductor Current)', 'Current-carrying capacity, electroplated via barrel DC resistance, thermal array Rth, LC resonance, and copper skin-depth AC resistance.'],
            ['IPC-2221B & IPC-9592B (Min Spacing & Padstack)', 'Table 6-1 peak-voltage clearance with >3050m Paschen altitude derating and IPC-2222 density level padstacks & thermal relief spokes.'],
            ['Onderdonk Equation (Fusing Current)', 'Short-duration copper fusing current (< 5s) with trapezoidal etch factor cross-section.'],
            ['IPC-2316 (Embedded Resistors)', 'PTF additive screened, subtractive NiCr, and embedded annular ring resistors.'],
            ['Modified Wheeler (Planar Inductors)', 'Mohan et al. (1999) square, hexagonal, octagonal, circular spiral & meander PCB inductor inductance, Q(f), and SRF.'],
            ['Stackup Impedance Synthesis & Symmetry', 'Multi-layer stackup editor with bisection / Nelder-Mead inverse solver (W, S, H) and centerline bow/warp symmetry audit.'],
            ['Return Path, Via Stitching & Stub Resonance', 'λ/10–λ/20 GND stitching pitch, loop return inductance, quarter-wave stub resonance f_q ≈ v / (4·L_stub), backdrill & anti-pad advisor.'],
            ['IPC-2222 / IPC-6012F Mask & Annular Ring DFM', 'Separates IPC-2222 A/B/C design targets from IPC-6012F Class 2/3 acceptance, color-aware LDI/Film solder mask web dam, copper-to-edge, silkscreen legibility, and SMT tombstoning audit.'],
            ['Hammerstad-Bekkedahl & Huray Roughness Loss', 'Skin depth δ(f), smooth + copper roughness factor K_rough(f), dielectric loss α_diel in dB/in & dB/m synced across 2D spectrum and 3D viewport.'],
            ['IEC 60664-1:2020 & IEC 62368-1 HV Creepage & Slots', 'Tables F.1/F.2/F.4/F.5/F.8/A.2 & Table 10 impulse clearance, altitude derating (2–10 km), CTI material groups, PD slot width X, and air slot/barrier creepage routing.'],
            ['IPC-7525B / J-STD-005 / IPC-7095D SMT Stencil & 3D SPI', 'Area Ratio & Aspect Ratio release limits, J-STD-005 5-ball powder screening, SPI Transfer Efficiency & CoV, QFN window-pane voiding, and step-down keepout K1/K2.'],
            ['IPC-4412C Fiber Weave Skew (FWE)', 'Standard, Spread-Glass & Low-Dk NE-Glass bundle pitches, half-pitch resonance detector, DSE exceedance probability, and optimal trace rotation / zig-zag synthesis.'],
            ['IPC-2226A / IPC-6012E / IPC-WP-023 HDI Microvia & BGA', 'Fine-pitch BGA (0.35–1.0 mm) dogbone vs VIPPO fanout, escape signal layers, microvia aspect ratio (≤ 0.8/1.0:1), and staggered vs stacked reflow Z-CTE weak-interface risk.'],
            ['Djordjevic-Sarkar Causal SerDes & Touchstone (.s2p/.s4p)', 'Kramers-Kronig wideband causal Dk(f)/tanδ(f), PCIe Gen3–6 / 100G 802.3ck / USB4 Nyquist loss budgets, RLGC(f), mixed-mode SDD21/SDD11, and passive Touchstone v1.1 export.'],
            ['CISPR 32 / FCC Part 15 EMI Slot Antenna & Shield Can (Ott 2009)', 'Half-wave slot resonance, split-plane return-current detour loop inductance & stitching cap shunting, Schelkunoff barrier SE, and waveguide-below-cutoff aperture leakage SE.'],
            ['Swiss-Cheese PDN DC IR Drop & Planar Transformer (Dowell 1966)', 'BGA anti-pad porosity & ligament web current crowding, non-uniform via array sharing, exact Dowell AC resistance F_R(Δ, m), winding interleaving (PPPPSSSS/PPSSPPSS/PSPSPSPS), and leakage inductance.'],
            ['2D Quasi-Static Finite-Volume EM Field Solver (∇·(ε∇V)=0)', 'Solves heterogeneous PCB cross-sections with conformal solder mask overcoat, trapezoidal copper etch angle, inhomogeneous asymmetric stripline (Core Dk1 ≠ Prepreg Dk2), CBCPW, and Differential Even/Odd modes + live |E(x,y)| heatmap.'],
            ['IPC-7351B SMD Land Pattern & Footprint Calculator', 'Exact RSS Z_max / G_min / X_max pad synthesis across Density Levels M/N/L, Courtyard excess (0.50/0.25/0.10 mm & 0.15 mm <1608), Zero Orientation Level A/B, QFN thermal pad & IPC footprint naming.'],
            ['IPC-2223E/F & IPC-6013E Flex & Rigid-Flex Calculator', 'Static (6×/12×/24×) vs Dynamic (100×/150×/200×) bend radius, ε = t/(2R+t) strain for RA vs ED foil, acrylic ≤10% adhesive cap, Type 1–4 PTH & copper wrap plating (incl. >1.5 mm low-Tg 35/30 µm).'],
            ['IPC-4101/4103/4202 Laminates, IPC-6012F §3.3.10 Cavities & IPC-TM-650 QA', 'Material selector with Z-axis α1/α2 reflow expansion, Type 1–3 milled cavity depth/keepout DFM (30 mil PTH / 20 mil trace), official IPC-TM-650 (2.6.26A IST, 2.6.27B Reflow, 2.5.5.7A TDR, 2.5.5.14 VNA) & IPC-2221 App. A coupon matrix.'],
            ['Model Context Protocol (MCP) Server & CAD Stackup Importer', '35-tool JSON-RPC 2.0 stdio MCP server (`node mcp/server.mjs`), lossless .kicad_pcb / IPC-2581C (IPC-4101 tolerances) stackup importer, and offline PWA support.'],
          ].map(([title, desc]) => (
            <div key={title} className="smt-card-deep p-3">
              <div className="font-semibold text-[#53d1cc]">{title}</div>
              <div className="text-slate-300 mt-0.5 leading-relaxed">{desc}</div>
            </div>
          ))}
        </div>
      </ModalFrame>
    );
  }

  if (modal === 'print') {
    const fabPreset = activeFabId ? FAB_PRESET_MAP[activeFabId] : null;
    const scalarResults = Object.entries(activeResult || {}).filter(
      ([k, v]) =>
        k !== 'statusText' &&
        (typeof v === 'number' || typeof v === 'string' || typeof v === 'boolean')
    );
    const fmtPrintVal = (v) => {
      if (Array.isArray(v)) {
        if (v.length === 0) return '[]';
        if (typeof v[0] === 'object' && v[0] !== null) {
          return `${v.length} items (${v.map((x) => x.name || x.id || '').filter(Boolean).slice(0, 4).join(', ')}${v.length > 4 ? '…' : ''})`;
        }
        return v.join(', ');
      }
      if (typeof v === 'object' && v !== null) return JSON.stringify(v);
      return String(v);
    };
    const sigTone = kpiSummary?.release?.tone;
    const sigCls =
      sigTone === 'red'
        ? 'bg-[#f44336]/20 text-[#fca5a5] border-[#f44336]/55'
        : sigTone === 'amber'
        ? 'bg-[#ff9800]/20 text-[#fde68a] border-[#ff9800]/55'
        : 'bg-[#4caf50]/20 text-[#86efac] border-[#4caf50]/55';

    return (
      <ModalFrame
        title={`Design Sign-Off Report — ${activeModule.tabLabel}`}
        icon={Printer}
        onClose={onClose}
        widthClass="max-w-3xl"
      >
        <div className="space-y-3.5">
          <div className="flex flex-wrap items-center justify-between gap-2 smt-card-deep p-3">
            <div className="min-w-0">
              <div className="flex items-center gap-2 flex-wrap">
                <span className="font-bold text-white text-[15px]">{activeModule.tabLabel}</span>
                {kpiSummary?.release?.signal && (
                  <span className={`px-2 py-0.5 rounded border font-mono text-[10px] font-bold ${sigCls}`}>
                    {kpiSummary.release.signal}
                  </span>
                )}
              </div>
              <div className="text-[11px] font-mono text-[#53d1cc] mt-0.5">
                {activeModule.standard} · {globalOpts.substrateId} (Dk={globalOpts.er}, Tg={globalOpts.tg}°C) ·{' '}
                {fabPreset ? `${fabPreset.vendor} ${fabPreset.code}` : 'Custom Stackup'}
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-1.5">
              <button
                type="button"
                onClick={() => onDownloadSignOffHtml?.()}
                className="smt-btn smt-btn-subtle px-3 py-1.5 text-[11.5px] flex items-center gap-1.5"
              >
                <Download className="w-3.5 h-3.5 text-[#ddbb83]" />
                Download HTML Sheet
              </button>
              <button
                type="button"
                onClick={() => window.print()}
                className="smt-btn smt-btn-primary px-3.5 py-1.5 text-[11.5px] flex items-center gap-1.5"
              >
                <Printer className="w-3.5 h-3.5" />
                Print / Save PDF
              </button>
            </div>
          </div>

          {snapshotDataUrl ? (
            <div className="smt-card-deep p-2.5 space-y-1.5">
              <div className="flex items-center justify-between">
                <span className="smt-kicker text-[10px]">EMBEDDED 3D CAD / EM VIEWPORT SNAPSHOT</span>
                <button
                  type="button"
                  onClick={() => onRefreshSnapshot?.()}
                  className="text-[10.5px] font-mono text-[#53d1cc] hover:underline cursor-pointer"
                >
                  Re-capture 3D View
                </button>
              </div>
              <img
                src={snapshotDataUrl}
                alt="Live 3D CAD Viewport Snapshot"
                className="w-full max-h-[220px] object-contain rounded-lg bg-[#080d14] border border-[rgba(146,165,185,0.2)]"
              />
            </div>
          ) : null}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div className="smt-card-deep p-3">
              <div className="smt-kicker text-[10px] mb-2">ACTIVE INPUTS</div>
              <div className="space-y-1 font-mono text-[11px] max-h-56 overflow-y-auto">
                {Object.entries(activeInputs || {}).map(([k, v]) => (
                  <div key={k} className="flex justify-between gap-2 border-b border-[#34363a] pb-1">
                    <span className="text-slate-400 shrink-0">{k}</span>
                    <span className="text-slate-100 text-right truncate">{fmtPrintVal(v)}</span>
                  </div>
                ))}
              </div>
            </div>
            <div className="smt-card-deep p-3">
              <div className="smt-kicker text-[10px] mb-2">SOLVED OUTPUTS</div>
              <div className="space-y-1 font-mono text-[11px] max-h-56 overflow-y-auto">
                {scalarResults.map(([k, v]) => (
                  <div key={k} className="flex justify-between gap-2 border-b border-[#34363a] pb-1">
                    <span className="text-slate-400 shrink-0">{k}</span>
                    <span className="text-[#53d1cc] text-right truncate">
                      {typeof v === 'number' ? Number(v.toPrecision(6)) : String(v)}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {kpiSummary?.actions?.length > 0 && (
            <div className="smt-card-deep p-3">
              <div className="smt-kicker text-[10px] mb-2">AUTOMATED DESIGN VERIFICATION AUDIT</div>
              <div className="space-y-1.5 text-[11px]">
                {kpiSummary.actions.map((a, idx) => (
                  <div key={idx} className="flex items-start gap-2 border-b border-[#26303d] pb-1.5 last:border-b-0">
                    <span className="font-mono text-[9.5px] font-bold px-1.5 py-0.5 rounded bg-[#0a1018] border border-slate-700 text-[#ddbb83] shrink-0">
                      {a.level}
                    </span>
                    <div>
                      <span className="font-semibold text-white">{a.title}:</span>{' '}
                      <span className="text-slate-300">{a.detail}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </ModalFrame>
    );
  }

  return null;
}
