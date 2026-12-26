import React from 'react';
import { Printer, Zap, Activity, Layers } from 'lucide-react';
import {
  SUBSTRATE_PRESETS,
  BASE_COPPER_OPTIONS,
  PLATING_OPTIONS,
  PLANE_THICKNESS_OPTIONS,
  cToF,
  deltaCToDeltaF,
  formatNum,
  getTotalCopperMils,
  milsToMm,
} from '../engine/units.js';
import { RadioOption } from './FieldWidgets.jsx';

/**
 * Full-Height Left CAD Rail — SMTInsider Circuit Theme:
 * 1) Global Options Form (shrink-0)
 * 2) Live Telemetry 6-Tile Matrix immediately below Solve!/Print (shrink-0)
 * 3) Active Stack-up & Material Summary Card stretching cleanly to the bottom (flex-1)
 */
export default function OptionsSidebar({
  globalOpts,
  programOpts,
  activeModule,
  kpiSummary,
  onChangeGlobal,
  onSolve,
  onPrint,
}) {
  const sep = programOpts?.decimalSeparator || '.';
  const flags = activeModule?.sidebar || {};

  const showUnits = flags.units !== false;
  const showSubstrate = flags.substrate !== false;
  const showCopper = flags.baseCopper === true;
  const showPlating = flags.plating === true;
  const showPlane = flags.planeThickness === true;
  const showTemps = flags.temps === true;
  const showLayer = flags.conductorLayer === true;
  const showPassive = flags.passiveCircuit === true;
  const showViaOpts = flags.viaOptions === true;

  const handleSubstrateChange = (id) => {
    const preset = SUBSTRATE_PRESETS.find((s) => s.id === id);
    if (preset && id !== 'Custom') {
      onChangeGlobal({ substrateId: id, er: preset.er, tg: preset.tg, df: preset.df });
    } else {
      onChangeGlobal({ substrateId: id });
    }
  };

  const totalCuMils = getTotalCopperMils(globalOpts);
  const totalCuText =
    globalOpts.units === 'Metric'
      ? `${formatNum(milsToMm(totalCuMils), 3, sep)} mm`
      : `${formatNum(totalCuMils, 2, sep)} mils`;

  const dtF = deltaCToDeltaF(globalOpts.tempRiseC);
  const taF = cToF(globalOpts.ambientTempC);
  const opTempC = (Number(globalOpts.ambientTempC) || 22) + (Number(globalOpts.tempRiseC) || 20);
  const erSafe = Math.max(1, Number(globalOpts.er) || 4.6);
  const rhoCuUohmCm = 1.7241 * (1 + 0.00393 * (opTempC - 20));
  const skin1GhzUm = Math.sqrt((rhoCuUohmCm * 1e-8) / (Math.PI * 1e9 * 4 * Math.PI * 1e-7)) * 1e6;
  const lambdaG1GhzMm = 299.792 / Math.sqrt(erSafe);
  const etaMatOhm = 376.73 / Math.sqrt(erSafe);

  const relTone = kpiSummary?.release?.tone;
  const relDot =
    relTone === 'red'
      ? 'bg-[#f44336]'
      : relTone === 'amber'
      ? 'bg-[#ff9800]'
      : 'bg-[#4caf50]';
  const relColor =
    relTone === 'red'
      ? 'text-[#f44336]'
      : relTone === 'amber'
      ? 'text-[#f6c343]'
      : 'text-[#4caf50]';

  const telemetryItems = (kpiSummary?.metrics || []).slice(0, 6);

  return (
    <aside className="no-print w-full lg:w-[258px] xl:w-[268px] shrink-0 lg:h-full flex flex-col bg-[#0e141c]/95 border-b lg:border-b-0 lg:border-r border-[rgba(146,165,185,0.18)] overflow-y-auto">
      {/* 1. Global Options Form */}
      <div className="shrink-0 p-2.5 flex flex-col gap-2.5">
        <div className="flex items-center justify-between pb-1.5 border-b border-[rgba(146,165,185,0.16)]">
          <span className="smt-kicker">Global Options</span>
          <span className="font-mono text-[10px] text-[#53d1cc]">
            Cu: {totalCuText}
          </span>
        </div>

        {/* Units */}
        <div className="grid grid-cols-2 gap-1.5">
          {['Imperial', 'Metric'].map((u) => (
            <button
              key={u}
              type="button"
              disabled={!showUnits}
              onClick={() => onChangeGlobal({ units: u })}
              className={`py-1 px-2 rounded-lg text-[11.5px] font-semibold border transition ${
                globalOpts.units === u
                  ? 'bg-[#53d1cc]/15 border-[#53d1cc]/70 text-[#6edcd8]'
                  : 'bg-[#070b11] border-[rgba(146,165,185,0.2)] text-[#a6b2be] hover:text-white hover:border-[rgba(146,165,185,0.38)]'
              } ${!showUnits ? 'opacity-45 cursor-not-allowed' : ''}`}
            >
              {u}
            </button>
          ))}
        </div>

        {/* Substrate + Er / Tg */}
        <div className="flex flex-col gap-1.5 pt-2 border-t border-[rgba(146,165,185,0.14)]">
          <label className="text-[10px] font-mono uppercase tracking-wider text-[#94a3b8]">
            Substrate Material
          </label>
          <select
            value={globalOpts.substrateId}
            disabled={!showSubstrate}
            onChange={(e) => handleSubstrateChange(e.target.value)}
            className={`smt-input w-full px-2 py-1 text-[11.5px] ${
              !showSubstrate ? 'opacity-45 cursor-not-allowed' : 'cursor-pointer'
            }`}
          >
            {SUBSTRATE_PRESETS.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name}
              </option>
            ))}
          </select>

          <div className="grid grid-cols-2 gap-2">
            <div className="flex flex-col gap-0.5">
              <label className="text-[10px] text-[#94a3b8]">Dielectric Er</label>
              <input
                type="number"
                step="0.05"
                min="1"
                max="20"
                disabled={!showSubstrate}
                value={globalOpts.er}
                onChange={(e) => {
                  const v = parseFloat(e.target.value);
                  if (Number.isFinite(v)) onChangeGlobal({ er: v, substrateId: 'Custom' });
                }}
                className={`smt-input w-full px-2 py-1 text-[11.5px] ${
                  !showSubstrate ? 'opacity-45 cursor-not-allowed' : ''
                }`}
              />
            </div>

            <div className="flex flex-col gap-0.5">
              <label className="text-[10px] text-[#94a3b8]">Glass Tg (°C)</label>
              <input
                type="number"
                step="5"
                min="80"
                max="350"
                disabled={!showSubstrate}
                value={globalOpts.tg}
                onChange={(e) => {
                  const v = parseFloat(e.target.value);
                  if (Number.isFinite(v)) onChangeGlobal({ tg: v });
                }}
                className={`smt-input w-full px-2 py-1 text-[11.5px] ${
                  !showSubstrate ? 'opacity-45 cursor-not-allowed' : ''
                }`}
              />
            </div>
          </div>
        </div>

        {/* Copper, Plating & Plane Thickness */}
        <div className="flex flex-col gap-1.5 pt-2 border-t border-[rgba(146,165,185,0.14)]">
          <div className="grid grid-cols-2 gap-2">
            <div className="flex flex-col gap-0.5">
              <label className="text-[10px] text-[#94a3b8]">Base Copper</label>
              <select
                value={globalOpts.baseCopperId}
                disabled={!showCopper}
                onChange={(e) => onChangeGlobal({ baseCopperId: e.target.value })}
                className={`smt-input w-full px-1.5 py-1 text-[11.5px] ${
                  !showCopper ? 'opacity-45 cursor-not-allowed' : 'cursor-pointer'
                }`}
              >
                {BASE_COPPER_OPTIONS.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="flex flex-col gap-0.5">
              <label className="text-[10px] text-[#94a3b8]">Plating</label>
              <select
                value={globalOpts.platingId}
                disabled={!showPlating}
                onChange={(e) => onChangeGlobal({ platingId: e.target.value })}
                className={`smt-input w-full px-1.5 py-1 text-[11.5px] ${
                  !showPlating ? 'opacity-45 cursor-not-allowed' : 'cursor-pointer'
                }`}
              >
                {PLATING_OPTIONS.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="flex flex-col gap-0.5">
            <label className="text-[10px] text-[#94a3b8]">Plane Thickness</label>
            <select
              value={globalOpts.planeThicknessId}
              disabled={!showPlane}
              onChange={(e) => onChangeGlobal({ planeThicknessId: e.target.value })}
              className={`smt-input w-full px-2 py-1 text-[11.5px] ${
                !showPlane ? 'opacity-45 cursor-not-allowed' : 'cursor-pointer'
              }`}
            >
              {PLANE_THICKNESS_OPTIONS.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.label}
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* Temperatures */}
        <div className="grid grid-cols-2 gap-2 pt-2 border-t border-[rgba(146,165,185,0.14)]">
          <div className="flex flex-col gap-0.5">
            <label className="text-[10px] text-[#94a3b8]">Temp Rise (°C)</label>
            <input
              type="number"
              step="1"
              min="1"
              max="200"
              disabled={!showTemps}
              value={globalOpts.tempRiseC}
              onChange={(e) => {
                const v = parseFloat(e.target.value);
                if (Number.isFinite(v)) onChangeGlobal({ tempRiseC: v });
              }}
              className={`smt-input w-full px-2 py-1 text-[11.5px] ${
                !showTemps ? 'opacity-45 cursor-not-allowed' : ''
              }`}
            />
            <span className="font-mono text-[9.5px] text-[#94a3b8]">
              ΔT = {formatNum(dtF, 1, sep)} °F
            </span>
          </div>

          <div className="flex flex-col gap-0.5">
            <label className="text-[10px] text-[#94a3b8]">Ambient (°C)</label>
            <input
              type="number"
              step="1"
              min="-55"
              max="150"
              disabled={!showTemps}
              value={globalOpts.ambientTempC}
              onChange={(e) => {
                const v = parseFloat(e.target.value);
                if (Number.isFinite(v)) onChangeGlobal({ ambientTempC: v });
              }}
              className={`smt-input w-full px-2 py-1 text-[11.5px] ${
                !showTemps ? 'opacity-45 cursor-not-allowed' : ''
              }`}
            />
            <span className="font-mono text-[9.5px] text-[#94a3b8]">
              Ta = {formatNum(taF, 1, sep)} °F
            </span>
          </div>
        </div>

        {/* Contextual Controls */}
        {showLayer && (
          <div className="pt-2 border-t border-[rgba(146,165,185,0.14)] flex flex-col gap-1">
            <span className="text-[10px] font-mono uppercase tracking-wider text-[#94a3b8]">
              Conductor Layer
            </span>
            <div className="flex flex-col gap-1">
              {['External Layer', 'Internal Layer'].map((lyr) => (
                <RadioOption
                  key={lyr}
                  name="conductorLayer"
                  label={lyr}
                  checked={globalOpts.conductorLayer === lyr}
                  onChange={() => onChangeGlobal({ conductorLayer: lyr })}
                />
              ))}
            </div>
          </div>
        )}

        {showPassive && (
          <div className="pt-2 border-t border-[rgba(146,165,185,0.14)] flex flex-col gap-1">
            <span className="text-[10px] font-mono uppercase tracking-wider text-[#94a3b8]">
              Passive Circuit
            </span>
            <div className="flex gap-3">
              {['Microstrip', 'Stripline'].map((mode) => (
                <RadioOption
                  key={mode}
                  name="passiveCircuit"
                  label={mode}
                  checked={globalOpts.passiveCircuit === mode}
                  onChange={() => onChangeGlobal({ passiveCircuit: mode })}
                />
              ))}
            </div>
          </div>
        )}

        {showViaOpts && (
          <div className="pt-2 border-t border-[rgba(146,165,185,0.14)] flex flex-col gap-1.5">
            <span className="text-[10px] font-mono uppercase tracking-wider text-[#94a3b8]">
              Via Property Selection
            </span>
            <div className="flex flex-col gap-1">
              {['Via Properties', 'Via Stub Length'].map((opt) => (
                <RadioOption
                  key={opt}
                  name="viaPropertySelection"
                  label={opt}
                  checked={globalOpts.viaPropertySelection === opt}
                  onChange={() => onChangeGlobal({ viaPropertySelection: opt })}
                />
              ))}
            </div>
            <span className="text-[10px] font-mono uppercase tracking-wider text-[#94a3b8] pt-1">
              Layer Set
            </span>
            <div className="flex flex-wrap gap-x-3 gap-y-1">
              {['2 Layer', 'Multi Layer', 'Microvia'].map((ls) => (
                <RadioOption
                  key={ls}
                  name="viaLayerSet"
                  label={ls}
                  checked={globalOpts.viaLayerSet === ls}
                  onChange={() => onChangeGlobal({ viaLayerSet: ls })}
                />
              ))}
            </div>
          </div>
        )}

        {/* Solve! (Warm Gold SMTInsider CTA) & Print */}
        <div className="pt-2 border-t border-[rgba(146,165,185,0.14)] grid grid-cols-2 gap-2">
          <button
            type="button"
            onClick={onSolve}
            className="smt-btn smt-btn-primary py-1.5 px-2 text-[12px] flex items-center justify-center gap-1.5"
          >
            <Zap className="w-3.5 h-3.5" />
            Solve!
          </button>
          <button
            type="button"
            onClick={onPrint}
            className="smt-btn py-1.5 px-2 text-[11.5px] flex items-center justify-center gap-1.5"
          >
            <Printer className="w-3.5 h-3.5" />
            Print
          </button>
        </div>
      </div>

      {/* 2. Live Telemetry Immediately Under Solve! */}
      <div className="shrink-0 p-2.5 border-t border-[rgba(146,165,185,0.16)] bg-[#0b1119] flex flex-col gap-2">
        <div className="flex items-center justify-between gap-2">
          <span className="inline-flex items-center gap-1.5 text-[10px] font-mono font-semibold uppercase tracking-wider text-[#a6b2be]">
            <Activity className="w-3 h-3 text-[#53d1cc]" />
            Live Telemetry
          </span>
          <span className={`inline-flex items-center gap-1.5 font-mono text-[10px] font-bold ${relColor}`}>
            <span className={`w-1.5 h-1.5 rounded-full ${relDot}`} />
            {kpiSummary?.release?.signal || 'READY'}
          </span>
        </div>

        <div className="grid grid-cols-2 gap-1.5">
          {telemetryItems.map((m, idx) => {
            const valCls =
              m.tone === 'red'
                ? 'text-[#f44336]'
                : m.tone === 'amber'
                ? 'text-[#f6c343]'
                : m.tone === 'green'
                ? 'text-[#53d1cc]'
                : 'text-[#edf2f7]';
            return (
              <div
                key={`${m.label}-${idx}`}
                className="bg-[#111820] border border-[rgba(146,165,185,0.15)] rounded-lg px-2 py-1 flex flex-col min-w-0"
              >
                <span className="text-[9px] font-mono uppercase tracking-wider text-[#94a3b8] truncate">
                  {m.label}
                </span>
                <span className={`text-[11.5px] font-mono font-bold tabular-nums truncate ${valCls}`}>
                  {m.value}
                </span>
              </div>
            );
          })}
        </div>
      </div>

      {/* 3. Active Stack-up & Propagation Spec Dock */}
      <div className="flex-1 p-2.5 border-t border-[rgba(146,165,185,0.16)] bg-[#090e15] flex flex-col gap-2">
        <div className="flex items-center justify-between pb-1 border-b border-[rgba(146,165,185,0.14)]">
          <span className="inline-flex items-center gap-1.5 text-[10px] font-mono font-semibold uppercase tracking-wider text-[#a6b2be]">
            <Layers className="w-3 h-3 text-[#ddbb83]" />
            Stack-up &amp; Laminate Spec
          </span>
          <span className="font-mono text-[9.5px] text-[#53d1cc]">{globalOpts.units}</span>
        </div>

        <div className="flex flex-col gap-1 text-[10.5px] font-mono">
          <div className="flex items-center justify-between border-b border-[rgba(146,165,185,0.1)] pb-1">
            <span className="text-[#94a3b8]">Laminate</span>
            <span className="text-[#edf2f7] truncate max-w-[138px]">{globalOpts.substrateId}</span>
          </div>
          <div className="flex items-center justify-between border-b border-[rgba(146,165,185,0.1)] pb-1">
            <span className="text-[#94a3b8]">Dk / Df / Tg</span>
            <span className="text-[#edf2f7]">
              {formatNum(globalOpts.er, 2, sep)} / {globalOpts.df ?? 0.02} / {globalOpts.tg}°C
            </span>
          </div>
          <div className="flex items-center justify-between border-b border-[rgba(146,165,185,0.1)] pb-1">
            <span className="text-[#94a3b8]">Copper Finish</span>
            <span className="text-[#53d1cc]">{totalCuText}</span>
          </div>
          <div className="flex items-center justify-between border-b border-[rgba(146,165,185,0.1)] pb-1">
            <span className="text-[#94a3b8]">Temp Budget</span>
            <span className="text-[#ddbb83]">
              Ta {globalOpts.ambientTempC}° + Δ{globalOpts.tempRiseC}° = {globalOpts.ambientTempC + globalOpts.tempRiseC}°C
            </span>
          </div>
          <div className="flex items-center justify-between border-b border-[rgba(146,165,185,0.1)] pb-1">
            <span className="text-[#94a3b8]">Bulk tpd (√Er/c)</span>
            <span className="text-[#6edcd8]">
              {formatNum(Math.sqrt(Math.max(1, globalOpts.er)) / 0.01180285, 1, sep)} ps/in
            </span>
          </div>
          <div className="flex items-center justify-between border-b border-[rgba(146,165,185,0.1)] pb-1">
            <span className="text-[#94a3b8]">Phase Vel (vp)</span>
            <span className="text-[#edf2f7]">
              {formatNum(299.792 / Math.sqrt(erSafe), 1, sep)} mm/ns
            </span>
          </div>
          <div className="flex flex-col gap-0.5 pt-0.5">
            <span className="text-[9.5px] uppercase tracking-wider text-[#94a3b8]">Reference Standard</span>
            <span className="text-[#ddbb83] text-[10.5px] leading-snug break-words">
              {activeModule?.standard}
            </span>
          </div>
        </div>

        {/* Bottom-Docked Physical Constants & Solver Basis (Eliminates Rail Void) */}
        <div className="mt-auto pt-2.5 border-t border-[rgba(146,165,185,0.14)] flex flex-col gap-1.5">
          <div className="flex items-center justify-between">
            <span className="text-[9.5px] font-mono uppercase tracking-wider text-[#94a3b8]">
              EM &amp; Copper Basis ({opTempC}°C)
            </span>
            <span className="text-[9px] font-mono text-[#53d1cc] uppercase">
              {activeModule?.group || 'PCB'}
            </span>
          </div>
          <div className="grid grid-cols-2 gap-1.5 font-mono">
            <div className="bg-[#111820] border border-[rgba(146,165,185,0.14)] rounded px-2 py-1 flex flex-col">
              <span className="text-[8.5px] text-[#94a3b8] uppercase">ρ_Cu(T_op)</span>
              <span className="text-[10.5px] text-[#edf2f7] font-semibold">
                {formatNum(rhoCuUohmCm, 2, sep)} µΩ·cm
              </span>
            </div>
            <div className="bg-[#111820] border border-[rgba(146,165,185,0.14)] rounded px-2 py-1 flex flex-col">
              <span className="text-[8.5px] text-[#94a3b8] uppercase">δ_Cu @ 1 GHz</span>
              <span className="text-[10.5px] text-[#53d1cc] font-semibold">
                {formatNum(skin1GhzUm, 2, sep)} µm
              </span>
            </div>
            <div className="bg-[#111820] border border-[rgba(146,165,185,0.14)] rounded px-2 py-1 flex flex-col">
              <span className="text-[8.5px] text-[#94a3b8] uppercase">λ_g @ 1 GHz</span>
              <span className="text-[10.5px] text-[#ddbb83] font-semibold">
                {formatNum(lambdaG1GhzMm, 1, sep)} mm
              </span>
            </div>
            <div className="bg-[#111820] border border-[rgba(146,165,185,0.14)] rounded px-2 py-1 flex flex-col">
              <span className="text-[8.5px] text-[#94a3b8] uppercase">η(εr) Wave Z</span>
              <span className="text-[10.5px] text-[#edf2f7] font-semibold">
                {formatNum(etaMatOhm, 1, sep)} Ω
              </span>
            </div>
          </div>
        </div>
      </div>
    </aside>
  );
}
