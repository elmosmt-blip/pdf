import React from 'react';
import { Factory, Download, FileCode2, FileSpreadsheet, ShieldCheck, Printer } from 'lucide-react';
import { FAB_PRESETS, FAB_PRESET_MAP } from '../engine/fabPresets.js';

/**
 * Compact One-Click Real-World Fabricator Preset Strip (v6.5)
 * Synchronizes JLCPCB / PCBWay / Eurocircuits / IPC-6012E Class 3 stackups & DFM rules
 * across EXT-1 Stackup, EXT-3 DFM, Mechanical, and Global Substrate settings.
 */
export function FabPresetStrip({ activeFabId, onApplyFabPreset, compact = false }) {
  const activePreset = activeFabId ? FAB_PRESET_MAP[activeFabId] : null;

  return (
    <div className="bg-[#0d1520] border border-[rgba(83,209,204,0.28)] rounded-xl p-2.5 flex flex-col gap-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-1.5">
          <Factory className="w-3.5 h-3.5 text-[#53d1cc] shrink-0" />
          <span className="text-[10.5px] font-mono font-bold uppercase tracking-wider text-[#ddbb83]">
            Verified Fab Presets (1-Click Sync)
          </span>
        </div>
        {activePreset && (
          <span className="px-2 py-0.5 rounded bg-[#53d1cc]/15 border border-[#53d1cc]/45 font-mono text-[10px] text-[#6edcd8]">
            {activePreset.vendor} · {activePreset.code}
          </span>
        )}
      </div>

      <div className="flex flex-wrap gap-1.5">
        {FAB_PRESETS.map((p) => {
          const active = p.id === activeFabId;
          return (
            <button
              key={p.id}
              type="button"
              onClick={() => onApplyFabPreset?.(p.id)}
              title={`${p.label} — ${p.dfm.notes}`}
              className={`px-2 py-1 rounded-md border text-[10.5px] font-mono transition cursor-pointer ${
                active
                  ? 'bg-[#53d1cc]/20 border-[#53d1cc] text-white font-semibold shadow-[0_0_12px_rgba(83,209,204,0.22)]'
                  : 'bg-[#101824] border-[rgba(146,165,185,0.22)] text-[#cbd5e1] hover:border-[#ddbb83]/60 hover:text-white'
              }`}
            >
              {p.shortLabel}
            </button>
          );
        })}
      </div>

      {activePreset && !compact && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-1.5 pt-1 border-t border-[rgba(146,165,185,0.14)] font-mono text-[10px]">
          <div className="bg-[#0a1018] rounded px-2 py-1 border border-[rgba(146,165,185,0.12)]">
            <span className="text-slate-400 block text-[9px]">MIN TRACE / GAP</span>
            <span className="text-[#53d1cc] font-semibold">
              {activePreset.dfm.minTraceWidthMm.toFixed(3)} mm ({(activePreset.dfm.minTraceWidthMm / 0.0254).toFixed(1)} mil)
            </span>
          </div>
          <div className="bg-[#0a1018] rounded px-2 py-1 border border-[rgba(146,165,185,0.12)]">
            <span className="text-slate-400 block text-[9px]">MIN DRILL / OAR</span>
            <span className="text-[#ddbb83] font-semibold">
              Ø{activePreset.dfm.minDrillMm.toFixed(2)} / {activePreset.dfm.minAnnularRingMm.toFixed(3)} mm
            </span>
          </div>
          <div className="bg-[#0a1018] rounded px-2 py-1 border border-[rgba(146,165,185,0.12)]">
            <span className="text-slate-400 block text-[9px]">MASK DAM / Z0 TOL</span>
            <span className="text-emerald-300 font-semibold">
              {activePreset.dfm.minMaskWebMm.toFixed(2)} mm · ±{activePreset.dfm.impedanceTolPct}%
            </span>
          </div>
          <div className="bg-[#0a1018] rounded px-2 py-1 border border-[rgba(146,165,185,0.12)]">
            <span className="text-slate-400 block text-[9px]">PLATING / POFV</span>
            <span className="text-slate-100 font-semibold">
              ≥{activePreset.dfm.minHolePlatingUm} µm · {activePreset.dfm.pofvIncluded ? 'Free POFV' : 'Std Via'}
            </span>
          </div>
          <div className="col-span-2 sm:col-span-4 text-[10.5px] font-sans text-slate-300 leading-snug pt-0.5">
            {activePreset.dfm.notes}
          </div>
        </div>
      )}
    </div>
  );
}

/**
 * Compact One-Click EDA Export Toolbar embedded inside EXT-1 Stackup Planner
 */
export function EdaQuickExportBar({ onExportEda, onOpenSignOff }) {
  const btnCls =
    'px-2.5 py-1 rounded-md bg-[#101824] border border-[rgba(146,165,185,0.24)] hover:border-[#53d1cc]/65 hover:bg-[#152233] text-[10.5px] font-mono text-[#e2e8f0] hover:text-white inline-flex items-center gap-1.5 transition cursor-pointer';

  return (
    <div className="bg-[#0d1520] border border-[rgba(221,187,131,0.28)] rounded-xl p-2.5 flex flex-col gap-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-1.5">
          <Download className="w-3.5 h-3.5 text-[#ddbb83]" />
          <span className="text-[10.5px] font-mono font-bold uppercase tracking-wider text-[#ddbb83]">
            Direct EDA Stackup &amp; DRC Export
          </span>
        </div>
        <span className="text-[10px] font-mono text-slate-400">
          IPC-2581C · Altium · KiCad 8/9 · BOM
        </span>
      </div>

      <div className="flex flex-wrap gap-1.5">
        <button type="button" onClick={() => onExportEda?.('ipc2581')} className={btnCls}>
          <FileCode2 className="w-3 h-3 text-[#53d1cc]" />
          IPC-2581C (.xml)
        </button>
        <button type="button" onClick={() => onExportEda?.('altium')} className={btnCls}>
          <FileCode2 className="w-3 h-3 text-[#ddbb83]" />
          Altium (.stackupx)
        </button>
        <button type="button" onClick={() => onExportEda?.('kicad-stackup')} className={btnCls}>
          <FileCode2 className="w-3 h-3 text-emerald-400" />
          KiCad Stackup (.json)
        </button>
        <button type="button" onClick={() => onExportEda?.('kicad-dru')} className={btnCls}>
          <ShieldCheck className="w-3 h-3 text-sky-400" />
          KiCad Rules (.kicad_dru)
        </button>
        <button type="button" onClick={() => onExportEda?.('bom-csv')} className={btnCls}>
          <FileSpreadsheet className="w-3 h-3 text-amber-300" />
          Stackup BOM (.csv)
        </button>
        <button
          type="button"
          onClick={() => onOpenSignOff?.()}
          className="px-2.5 py-1 rounded-md bg-[#53d1cc]/15 border border-[#53d1cc]/55 hover:bg-[#53d1cc]/25 text-[10.5px] font-mono font-semibold text-[#6edcd8] inline-flex items-center gap-1.5 transition cursor-pointer"
        >
          <Printer className="w-3 h-3" />
          Sign-Off Report (PDF/HTML)
        </button>
      </div>
    </div>
  );
}
