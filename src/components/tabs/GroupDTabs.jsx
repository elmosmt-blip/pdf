import React, { useMemo, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Plus, Trash2 } from 'lucide-react';
import { AWG_CHOICES, OHMS_SUBTABS } from '../../engine/calculators/index.js';
import { formatNum } from '../../engine/units.js';
import {
  GroupBox,
  NumField,
  ReadoutField,
  SelectField,
} from '../FieldWidgets.jsx';

// Interactive Dark SMTInsider E-I-R-P Formula Matrix (replaces legacy white pastel wheel)
function OhmsFormulaMatrix({ solveFor, result, sep, onSelectSolve }) {
  const cards = [
    {
      sym: 'E',
      name: 'Voltage',
      solveKey: 'Volts',
      value: `${formatNum(result.volts, 4, sep)} V`,
      activeFormula: 'I · R',
      formulas: ['I · R', 'P / I', '√(P·R)'],
    },
    {
      sym: 'I',
      name: 'Current',
      solveKey: 'Amps',
      value: `${formatNum(result.amps, 4, sep)} A`,
      activeFormula: 'E / R',
      formulas: ['E / R', 'P / E', '√(P/R)'],
    },
    {
      sym: 'R',
      name: 'Resistance',
      solveKey: 'Ohms',
      value: `${formatNum(result.ohms, 4, sep)} Ω`,
      activeFormula: 'E / I',
      formulas: ['E / I', 'E² / P', 'P / I²'],
    },
    {
      sym: 'P',
      name: 'Power',
      solveKey: null,
      value: `${formatNum(result.watts, 4, sep)} W`,
      activeFormula: 'E · I',
      formulas: ['E · I', 'I² · R', 'E² / R'],
    },
  ];

  return (
    <div className="grid grid-cols-2 gap-2">
      {cards.map((c) => {
        const isSolving = c.solveKey && solveFor === c.solveKey;
        const isPower = c.solveKey === null;
        const clickable = Boolean(c.solveKey);

        const cardCls = isSolving
          ? 'bg-[#53d1cc]/10 border-[#53d1cc]/65 shadow-[0_0_0_1px_rgba(83,209,204,0.18)]'
          : isPower
          ? 'bg-[#ddbb83]/[0.07] border-[#ddbb83]/40'
          : 'bg-[#0b1119] border-[rgba(146,165,185,0.18)] hover:border-[rgba(83,209,204,0.42)] hover:bg-[#101824]';

        const badgeCls = isSolving
          ? 'bg-[#53d1cc]/20 text-[#6edcd8] border-[#53d1cc]/50'
          : isPower
          ? 'bg-[#ddbb83]/15 text-[#ddbb83] border-[#ddbb83]/45'
          : 'bg-[#111820] text-[#94a3b8] border-[rgba(146,165,185,0.2)]';

        const valCls = isSolving
          ? 'text-[#53d1cc]'
          : isPower
          ? 'text-[#ddbb83]'
          : 'text-[#edf2f7]';

        const Tag = clickable ? 'button' : 'div';

        return (
          <Tag
            key={c.sym}
            type={clickable ? 'button' : undefined}
            onClick={clickable ? () => onSelectSolve(c.solveKey) : undefined}
            title={clickable ? `Click to solve for ${c.name} (${c.solveKey})` : 'Auto-computed power dissipation'}
            className={`text-left rounded-lg border p-2.5 flex flex-col gap-1.5 transition ${cardCls} ${
              clickable ? 'cursor-pointer' : ''
            }`}
          >
            <div className="flex items-center justify-between gap-1.5">
              <div className="flex items-center gap-1.5 min-w-0">
                <span
                  className={`w-5 h-5 rounded-md font-mono text-[11px] font-bold flex items-center justify-center shrink-0 border ${badgeCls}`}
                >
                  {c.sym}
                </span>
                <span className="text-[11px] font-semibold text-[#eceae4] truncate">
                  {c.name}
                </span>
              </div>
              <span
                className={`font-mono text-[9px] font-semibold uppercase tracking-wider px-1.5 py-0.5 rounded border shrink-0 ${badgeCls}`}
              >
                {isSolving ? 'Solve' : isPower ? 'Auto' : 'Input'}
              </span>
            </div>

            <div className={`font-mono text-[13.5px] font-bold tabular-nums leading-tight ${valCls}`}>
              {c.value}
            </div>

            <div className="flex flex-wrap gap-1 pt-0.5 border-t border-[rgba(146,165,185,0.12)]">
              {c.formulas.map((f) => {
                const highlightF = (isSolving || isPower) && f === c.activeFormula;
                return (
                  <span
                    key={f}
                    className={`font-mono text-[9.5px] px-1.5 py-[1px] rounded ${
                      highlightF
                        ? isPower
                          ? 'bg-[#ddbb83]/18 text-[#ddbb83] font-semibold'
                          : 'bg-[#53d1cc]/18 text-[#6edcd8] font-semibold'
                        : 'text-[#94a3b8] bg-[#10161e]/80'
                    }`}
                  >
                    {f}
                  </span>
                );
              })}
            </div>
          </Tag>
        );
      })}
    </div>
  );
}

// Helper for editable component value arrays (R Series/Parallel, C Series/Parallel, L Series/Parallel)
function ComponentListEditor({ values, unit, label, onUpdate }) {
  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center justify-between">
        <span className="text-[11px] font-semibold text-slate-300">{label}</span>
        <button
          type="button"
          onClick={() => onUpdate([...values, values[values.length - 1] || 100])}
          className="smt-btn px-2 py-0.5 text-[10.5px] flex items-center gap-1"
        >
          <Plus className="w-3 h-3 text-[#53d1cc]" />
          Add
        </button>
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
        {values.map((val, idx) => (
          <div key={idx} className="flex items-center gap-1">
            <div className="relative flex-1">
              <input
                type="number"
                step="any"
                min="0.001"
                value={val}
                onChange={(e) => {
                  const n = Number(e.target.value);
                  if (Number.isFinite(n) && n > 0) {
                    const next = [...values];
                    next[idx] = n;
                    onUpdate(next);
                  }
                }}
                className="smt-input w-full px-2 py-1 pr-9 text-[12px]"
              />
              <span className="absolute right-1.5 top-1/2 -translate-y-1/2 text-[10px] text-slate-400">
                {unit}
              </span>
            </div>
            {values.length > 2 && (
              <button
                type="button"
                onClick={() => onUpdate(values.filter((_, i) => i !== idx))}
                className="p-1 text-slate-400 hover:text-red-400"
                title="Remove"
              >
                <Trash2 className="w-3.5 h-3.5" />
              </button>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

// ----------------------------------------------------------------------------
// 18. Ohm's Law (E-I-R-P Matrix + 9 Interactive Circuit Labs + Context Charts)
// ----------------------------------------------------------------------------
const LED_COLOR_PRESETS = [
  { label: 'IR 1.4V', vf: 1.4, dot: '#dc2626' },
  { label: 'Red 2.0V', vf: 2.0, dot: '#ef4444' },
  { label: 'Amber 2.1V', vf: 2.1, dot: '#f59e0b' },
  { label: 'Green 2.2V', vf: 2.2, dot: '#22c55e' },
  { label: 'Blue 3.1V', vf: 3.1, dot: '#3b82f6' },
  { label: 'White 3.2V', vf: 3.2, dot: '#e0f2fe' },
];

export function OhmsLawTab({ inputs, result, programOpts, onChange }) {
  const sep = programOpts.decimalSeparator;
  const sub = inputs.activeSubtab || 'LED Bias';
  const [chartTab, setChartTab] = useState('circuit'); // 'circuit' | 'eirp'

  const activeEqText =
    inputs.solveFor === 'Volts'
      ? `E = I·R = ${formatNum(result.amps, 2, sep)}A × ${formatNum(result.ohms, 2, sep)}Ω = ${formatNum(result.volts, 3, sep)}V`
      : inputs.solveFor === 'Amps'
      ? `I = E/R = ${formatNum(result.volts, 2, sep)}V / ${formatNum(result.ohms, 2, sep)}Ω = ${formatNum(result.amps, 3, sep)}A`
      : `R = E/I = ${formatNum(result.volts, 2, sep)}V / ${formatNum(result.amps, 2, sep)}A = ${formatNum(result.ohms, 3, sep)}Ω`;

  // Dynamic context-aware chart data matching the active subtab OR E-I-R-P sweep
  const eirpSweep = useMemo(() => {
    const R = Math.max(0.1, Number(result.ohms) || 12);
    const maxV = Math.max(12, Math.ceil((Number(result.volts) || 12) * 2));
    return Array.from({ length: 9 }, (_, i) => {
      const v = Number(((maxV * (i + 1)) / 9).toFixed(1));
      const curr = v / R;
      return {
        x: `${v}V`,
        powerW: Number((v * curr).toFixed(2)),
        currentA: Number(curr.toFixed(2)),
      };
    });
  }, [result.ohms, result.volts]);

  const ledSweep = useMemo(() => {
    const r = Math.max(1, result.led.resistorOhms || 1000);
    const vf = result.led.vf;
    const vMax = Math.max(vf + 3, Math.ceil(result.led.supplyV * 1.6));
    const vMin = Math.max(0.5, Number((vf * 0.7).toFixed(1)));
    const pts = [];
    for (let i = 0; i <= 14; i++) {
      const v = vMin + ((vMax - vMin) * i) / 14;
      const drop = Math.max(0, v - vf);
      const iMa = (drop / r) * 1000;
      const pMw = ((drop * drop) / r) * 1000;
      pts.push({
        v: Number(v.toFixed(1)),
        iMa: Number(iMa.toFixed(2)),
        pMw: Number(pMw.toFixed(1)),
      });
    }
    return pts;
  }, [result.led.resistorOhms, result.led.vf, result.led.supplyV]);

  const attenSweep = useMemo(() => {
    const z0 = result.atten.z0 || 50;
    const isPi = sub === 'PI Atten';
    const dbs = [1, 2, 3, 4, 6, 8, 10, 12, 15, 20, 25];
    return dbs.map((db) => {
      const K = 10 ** (db / 20);
      const r1 = isPi ? z0 * ((K + 1) / (K - 1)) : z0 * ((K - 1) / (K + 1));
      const r2 = isPi ? z0 * ((K * K - 1) / (2 * K)) : z0 * ((2 * K) / (K * K - 1));
      return {
        db,
        label: `${db}dB`,
        r1: Number(Math.min(5000, r1).toFixed(1)),
        r2: Number(Math.min(5000, r2).toFixed(1)),
      };
    });
  }, [result.atten.z0, sub]);

  const passiveBarData = useMemo(() => {
    if (sub === 'C Series' || sub === 'C Parallel') {
      const eq = sub === 'C Series' ? result.cap.seriesTotal : result.cap.parallelTotal;
      return [
        ...result.cap.values.map((v, i) => ({ name: `C${i + 1}`, val: Number(v.toFixed(3)), isEq: false })),
        { name: sub === 'C Series' ? 'C_ser' : 'C_par', val: Number(eq.toFixed(3)), isEq: true },
      ];
    }
    if (sub === 'L Series' || sub === 'L Parallel') {
      const eq = sub === 'L Series' ? result.ind.seriesTotal : result.ind.parallelTotal;
      return [
        ...result.ind.values.map((v, i) => ({ name: `L${i + 1}`, val: Number(v.toFixed(3)), isEq: false })),
        { name: sub === 'L Series' ? 'L_ser' : 'L_par', val: Number(eq.toFixed(3)), isEq: true },
      ];
    }
    return [];
  }, [sub, result.cap, result.ind]);

  const chartTitle =
    chartTab === 'eirp'
      ? `E·I·R·P Load Power Curve P(W) & I(A) at R = ${formatNum(result.ohms, 2, sep)} Ω`
      : sub === 'LED Bias'
      ? `LED Current (mA) & Resistor Power (mW) vs Supply +V (R = ${formatNum(result.led.resistorOhms, 0, sep)} Ω)`
      : sub === 'R Series'
      ? `Series Voltage Drop (V) & Dissipation (mW) Across R1–R${result.rSeries.values.length}`
      : sub === 'R Parallel'
      ? `Parallel Branch Current (mA) & Dissipation (mW) Across R1–R${result.rParallel.values.length}`
      : sub === 'PI Atten' || sub === 'T Atten'
      ? `${sub} Resistor Synthesis R1 & R2 (Ω) vs Attenuation (Z0 = ${result.atten.z0} Ω)`
      : `${sub} Component Values vs Total Equivalent (${sub.startsWith('C') ? result.cap.unit : result.ind.unit})`;

  return (
    <div className="flex flex-col gap-3 flex-1 min-h-0">
      {/* TOP: Interactive Dark E-I-R-P Formula Matrix & Solver */}
      <GroupBox title="Ohm's Law — E · I · R · P" badge={`Solving for ${inputs.solveFor}`}>
        <div className="grid grid-cols-1 xl:grid-cols-12 gap-3 items-stretch">
          <div className="xl:col-span-7">
            <OhmsFormulaMatrix
              solveFor={inputs.solveFor}
              result={result}
              sep={sep}
              onSelectSolve={(s) => onChange('solveFor', s)}
            />
          </div>

          <div className="xl:col-span-5 flex flex-col justify-between gap-2 bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded-lg p-2.5">
            <div className="flex flex-col gap-1">
              <span className="text-[10px] font-mono uppercase tracking-wider text-[#94a3b8]">
                Solve Target
              </span>
              <div className="grid grid-cols-3 gap-1.5">
                {[
                  { id: 'Volts', label: 'Volts (E)' },
                  { id: 'Amps', label: 'Amps (I)' },
                  { id: 'Ohms', label: 'Ohms (R)' },
                ].map((opt) => (
                  <button
                    key={opt.id}
                    type="button"
                    onClick={() => onChange('solveFor', opt.id)}
                    className={`py-1 px-1.5 rounded-md text-[11px] font-mono font-semibold border transition cursor-pointer ${
                      inputs.solveFor === opt.id
                        ? 'bg-[#53d1cc]/18 border-[#53d1cc]/65 text-[#6edcd8]'
                        : 'bg-[#10161e] border-[rgba(146,165,185,0.18)] text-[#a6b2be] hover:text-white hover:border-[rgba(83,209,204,0.4)]'
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="grid grid-cols-2 gap-2">
              {inputs.solveFor !== 'Volts' && (
                <NumField label="Voltage (E)" value={inputs.volts} onChange={(v) => onChange('volts', v)} unit="V" />
              )}
              {inputs.solveFor !== 'Amps' && (
                <NumField label="Current (I)" value={inputs.amps} onChange={(v) => onChange('amps', v)} unit="A" />
              )}
              {inputs.solveFor !== 'Ohms' && (
                <NumField label="Resistance (R)" value={inputs.ohms} onChange={(v) => onChange('ohms', v)} unit="Ω" />
              )}
            </div>

            <div className="grid grid-cols-2 gap-2">
              <ReadoutField
                label={`Solved ${inputs.solveFor}`}
                value={
                  inputs.solveFor === 'Volts'
                    ? result.volts
                    : inputs.solveFor === 'Amps'
                    ? result.amps
                    : result.ohms
                }
                decimals={4}
                unit={inputs.solveFor === 'Volts' ? 'V' : inputs.solveFor === 'Amps' ? 'A' : 'Ω'}
                sep={sep}
                highlight="emerald"
              />
              <ReadoutField
                label="Power (P)"
                value={result.watts}
                decimals={4}
                unit="W"
                sep={sep}
                highlight="gold"
              />
            </div>

            <div
              className="pt-1.5 border-t border-[rgba(146,165,185,0.14)] font-mono text-[10px] text-[#94a3b8] leading-snug"
              title={activeEqText}
            >
              {activeEqText}
            </div>
          </div>
        </div>
      </GroupBox>

      {/* MIDDLE: All 9 Working Sub-Circuits (Synced Live with 3D Evaluation Board) */}
      <div className="smt-card p-3">
        <div className="flex flex-wrap gap-1 border-b border-[rgba(146,165,185,0.18)] pb-2 mb-2.5">
          {OHMS_SUBTABS.map((t) => {
            const active = sub === t;
            return (
              <button
                key={t}
                type="button"
                onClick={() => onChange('activeSubtab', t)}
                className={`px-2.5 py-1 text-[11px] font-semibold rounded-lg border transition cursor-pointer ${
                  active
                    ? 'bg-[#53d1cc]/18 text-[#6edcd8] border-[#53d1cc]/65'
                    : 'bg-[#0b1119] text-slate-300 border-[rgba(146,165,185,0.18)] hover:border-[#53d1cc]/55 hover:text-white'
                }`}
              >
                {t}
              </button>
            );
          })}
        </div>

        {/* Subtab 1: LED Bias */}
        {sub === 'LED Bias' && (
          <div className="flex flex-col gap-2.5">
            {/* LED Color / Vf Quick Presets */}
            <div className="flex flex-wrap items-center justify-between gap-1.5">
              <div className="flex flex-wrap items-center gap-1">
                {LED_COLOR_PRESETS.map((p) => {
                  const active = Math.abs(Number(inputs.ledVf) - p.vf) < 0.05;
                  return (
                    <button
                      key={p.label}
                      type="button"
                      onClick={() => onChange('ledVf', p.vf)}
                      className={`px-2 py-0.5 rounded text-[10px] font-mono border inline-flex items-center gap-1.5 transition cursor-pointer ${
                        active
                          ? 'bg-[#53d1cc]/18 border-[#53d1cc]/60 text-[#eceae4] font-semibold'
                          : 'bg-[#0b1119] border-[rgba(146,165,185,0.2)] text-[#94a3b8] hover:text-white'
                      }`}
                    >
                      <span className="w-2 h-2 rounded-full shrink-0" style={{ backgroundColor: p.dot }} />
                      {p.label}
                    </button>
                  );
                })}
              </div>
              <span className="text-[10px] font-mono text-[#94a3b8]">
                Active Die: <span style={{ color: result.led.color.glow }}>{result.led.color.name}</span>
              </span>
            </div>

            {/* Voltage Split & Thermal Loss Bar */}
            <div className="px-2.5 py-1.5 rounded-lg bg-[#0b1119] border border-[rgba(146,165,185,0.16)]">
              <div className="flex items-center justify-between text-[10px] font-mono mb-1">
                <span className="text-[#f6c343]">
                  Resistor ΔV = {formatNum(result.led.vDropRes, 2, sep)} V ({(100 - result.led.efficiencyPct).toFixed(0)}% Heat)
                </span>
                <span style={{ color: result.led.color.glow }}>
                  LED Vf = {formatNum(result.led.vf, 2, sep)} V ({result.led.efficiencyPct.toFixed(0)}% Light)
                </span>
              </div>
              <div className="h-2 w-full rounded-full overflow-hidden flex bg-[#16202c]">
                <div
                  className="h-full bg-[#f6c343] transition-all duration-300"
                  style={{ width: `${Math.max(0, 100 - result.led.efficiencyPct)}%` }}
                />
                <div
                  className="h-full transition-all duration-300"
                  style={{
                    width: `${Math.min(100, result.led.efficiencyPct)}%`,
                    backgroundColor: result.led.color.hex,
                  }}
                />
              </div>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
              <NumField label="Supply (+V)" value={inputs.ledSupplyV} onChange={(v) => onChange('ledSupplyV', v)} unit="V" />
              <NumField label="LED Forward (Vf)" value={inputs.ledVf} onChange={(v) => onChange('ledVf', v)} unit="V" step={0.1} />
              {inputs.solveForLedCurrent ? (
                <NumField label="Bias Resistor (R)" value={inputs.ledResistorOhms} onChange={(v) => onChange('ledResistorOhms', v)} unit="Ω" />
              ) : (
                <NumField label="Target Current (If)" value={inputs.ledCurrentMa} onChange={(v) => onChange('ledCurrentMa', v)} unit="mA" />
              )}

              <ReadoutField
                label={inputs.solveForLedCurrent ? 'Solved LED Current' : 'Ideal Resistor (R)'}
                value={inputs.solveForLedCurrent ? result.led.currentMa : result.led.resistorOhms}
                decimals={inputs.solveForLedCurrent ? 2 : 1}
                unit={inputs.solveForLedCurrent ? 'mA' : 'Ω'}
                sep={sep}
                highlight="emerald"
              />
              <ReadoutField
                label={`Nearest E24 (If=${formatNum(result.led.actualCurrentMa, 1, sep)} mA)`}
                rawText={`${formatNum(result.led.nearestE24Ohms, result.led.nearestE24Ohms >= 100 ? 0 : 1, sep)} Ω`}
              />
              <ReadoutField
                label={`Resistor Power · Min ${result.led.recommendedPkg.pkg}`}
                rawText={`${formatNum(result.led.resistorPowerW * 1000, 1, sep)} mW (${result.led.recommendedPkg.label})`}
                highlight={result.led.resistorPowerW > 0.25 ? 'amber' : undefined}
              />
            </div>

            <label className="flex items-center gap-2 text-[11px] text-slate-300 cursor-pointer">
              <input
                type="checkbox"
                checked={Boolean(inputs.solveForLedCurrent)}
                onChange={(e) => onChange('solveForLedCurrent', e.target.checked)}
                className="smt-checkbox"
              />
              <span>Solve for LED Current (enter fixed Resistor Ω instead of Target Current mA)</span>
            </label>
          </div>
        )}

        {/* Subtab 2: R Series */}
        {sub === 'R Series' && (
          <div className="flex flex-col gap-2.5">
            <ComponentListEditor
              label="Series Resistors (Ω) — Updates 3D Chain Live"
              values={inputs.rValues}
              unit="Ω"
              onUpdate={(arr) => onChange('rValues', arr)}
            />
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
              <NumField label="Supply Voltage" value={inputs.rSupplyV} onChange={(v) => onChange('rSupplyV', v)} unit="V" />
              <ReadoutField label="Total Series R_eq" value={result.rSeries.totalOhms} decimals={2} unit="Ω" sep={sep} highlight="emerald" />
              <ReadoutField label="Series Current (I)" value={result.rSeries.currentA * 1000} decimals={3} unit="mA" sep={sep} />
            </div>
            {/* Per-Resistor Voltage Drop & Power Breakdown */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-1.5">
              {result.rSeries.drops.map((d) => (
                <div key={d.name} className="rounded-md bg-[#0b1119] border border-[rgba(146,165,185,0.16)] px-2 py-1 font-mono text-[10px]">
                  <div className="flex justify-between text-[#eceae4]">
                    <span className="font-semibold text-[#6edcd8]">{d.name}</span>
                    <span>{formatNum(d.r, 0, sep)} Ω</span>
                  </div>
                  <div className="flex justify-between text-[#94a3b8] mt-0.5">
                    <span>{formatNum(d.vDrop, 2, sep)} V ({d.vSharePct.toFixed(0)}%)</span>
                    <span className="text-[#f6c343]">{formatNum(d.powerW * 1000, 1, sep)} mW</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Subtab 3: R Parallel */}
        {sub === 'R Parallel' && (
          <div className="flex flex-col gap-2.5">
            <ComponentListEditor
              label="Parallel Resistors (Ω) — Updates 3D Bus Branches Live"
              values={inputs.rValues}
              unit="Ω"
              onUpdate={(arr) => onChange('rValues', arr)}
            />
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
              <NumField label="Bus Supply Voltage" value={inputs.rSupplyV} onChange={(v) => onChange('rSupplyV', v)} unit="V" />
              <ReadoutField label="Total Parallel R_eq" value={result.rParallel.totalOhms} decimals={3} unit="Ω" sep={sep} highlight="emerald" />
              <ReadoutField label="Total Bus Current" value={result.rParallel.currentA * 1000} decimals={2} unit="mA" sep={sep} />
            </div>
            {/* Per-Branch Current & Power Breakdown */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-1.5">
              {result.rParallel.branches.map((b) => (
                <div key={b.name} className="rounded-md bg-[#0b1119] border border-[rgba(146,165,185,0.16)] px-2 py-1 font-mono text-[10px]">
                  <div className="flex justify-between text-[#eceae4]">
                    <span className="font-semibold text-[#f6c343]">{b.name}</span>
                    <span>{formatNum(b.r, 0, sep)} Ω</span>
                  </div>
                  <div className="flex justify-between text-[#94a3b8] mt-0.5">
                    <span>{formatNum(b.iBranchA * 1000, 1, sep)} mA ({b.iSharePct.toFixed(0)}%)</span>
                    <span className="text-[#6edcd8]">{formatNum(b.powerW * 1000, 0, sep)} mW</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Subtab 4 & 5: PI Atten & T Atten */}
        {(sub === 'PI Atten' || sub === 'T Atten') && (
          <div className="flex flex-col gap-2.5">
            <div className="flex flex-wrap items-center justify-between gap-1.5">
              <div className="flex flex-wrap items-center gap-1">
                {[3, 6, 10, 15, 20].map((db) => (
                  <button
                    key={db}
                    type="button"
                    onClick={() => onChange('attenDb', db)}
                    className={`px-2 py-0.5 rounded text-[10px] font-mono border transition cursor-pointer ${
                      Math.abs(Number(inputs.attenDb) - db) < 0.05
                        ? 'bg-[#53d1cc]/18 border-[#53d1cc]/60 text-[#6edcd8] font-semibold'
                        : 'bg-[#0b1119] border-[rgba(146,165,185,0.2)] text-[#94a3b8] hover:text-white'
                    }`}
                  >
                    {db} dB
                  </button>
                ))}
                <span className="text-[#475569] mx-0.5">|</span>
                {[50, 75].map((z) => (
                  <button
                    key={z}
                    type="button"
                    onClick={() => onChange('attenZ0', z)}
                    className={`px-2 py-0.5 rounded text-[10px] font-mono border transition cursor-pointer ${
                      Number(inputs.attenZ0) === z
                        ? 'bg-[#ddbb83]/18 border-[#ddbb83]/60 text-[#ddbb83] font-semibold'
                        : 'bg-[#0b1119] border-[rgba(146,165,185,0.2)] text-[#94a3b8] hover:text-white'
                    }`}
                  >
                    {z} Ω
                  </button>
                ))}
              </div>
              <span className="text-[10px] font-mono text-[#94a3b8]">
                Matched Zin = Zout = {result.atten.z0} Ω
              </span>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
              <NumField label="Attenuation" value={inputs.attenDb} onChange={(v) => onChange('attenDb', v)} unit="dB" step={1} min={0.5} />
              <NumField label="System Z0" value={inputs.attenZ0} onChange={(v) => onChange('attenZ0', v)} unit="Ω" step={5} />
              <ReadoutField
                label="V_out / V_in & Power"
                rawText={`${formatNum(result.atten.voltageRatio, 3, sep)}× (${formatNum(result.atten.powerRatio * 100, 1, sep)}% P)`}
              />
              <ReadoutField
                label={sub === 'PI Atten' ? `R1 Shunt ×2 (E96: ${formatNum(result.atten.piR1E96, 1, sep)}Ω)` : `R1 Series ×2 (E96: ${formatNum(result.atten.tR1E96, 1, sep)}Ω)`}
                value={sub === 'PI Atten' ? result.atten.piR1Shunt : result.atten.tR1Series}
                decimals={2}
                unit="Ω"
                sep={sep}
                highlight="emerald"
              />
              <ReadoutField
                label={sub === 'PI Atten' ? `R2 Bridge (E96: ${formatNum(result.atten.piR2E96, 1, sep)}Ω)` : `R2 Shunt (E96: ${formatNum(result.atten.tR2E96, 1, sep)}Ω)`}
                value={sub === 'PI Atten' ? result.atten.piR2Series : result.atten.tR2Shunt}
                decimals={2}
                unit="Ω"
                sep={sep}
                highlight="gold"
              />
              <ReadoutField
                label="Loss Factor K (10^(dB/20))"
                rawText={`${formatNum(result.atten.K, 3, sep)}× V-atten`}
              />
            </div>
          </div>
        )}

        {/* Subtab 6 & 7: C Series & C Parallel */}
        {(sub === 'C Series' || sub === 'C Parallel') && (
          <div className="flex flex-col gap-2.5">
            <ComponentListEditor
              label={`Capacitors (${inputs.cUnit}) — ${sub === 'C Series' ? '1/C_ser = Σ(1/Ci)' : 'C_par = ΣCi'}`}
              values={inputs.cValues}
              unit={inputs.cUnit}
              onUpdate={(arr) => onChange('cValues', arr)}
            />
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
              <SelectField label="Capacitance Units" value={inputs.cUnit} onChange={(v) => onChange('cUnit', v)} options={['pF', 'nF', 'uF']} />
              <ReadoutField label="Series Equivalent (C_ser)" value={result.cap.seriesTotal} decimals={4} unit={inputs.cUnit} sep={sep} highlight={sub === 'C Series' ? 'emerald' : 'default'} />
              <ReadoutField label="Parallel Equivalent (C_par)" value={result.cap.parallelTotal} decimals={4} unit={inputs.cUnit} sep={sep} highlight={sub === 'C Parallel' ? 'emerald' : 'default'} />
            </div>
          </div>
        )}

        {/* Subtab 8 & 9: L Series & L Parallel */}
        {(sub === 'L Series' || sub === 'L Parallel') && (
          <div className="flex flex-col gap-2.5">
            <ComponentListEditor
              label={`Inductors (${inputs.lUnit}) — ${sub === 'L Series' ? 'L_ser = ΣLi' : '1/L_par = Σ(1/Li)'}`}
              values={inputs.lValues}
              unit={inputs.lUnit}
              onUpdate={(arr) => onChange('lValues', arr)}
            />
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
              <SelectField label="Inductance Units" value={inputs.lUnit} onChange={(v) => onChange('lUnit', v)} options={['nH', 'uH', 'mH']} />
              <ReadoutField label="Series Equivalent (L_ser)" value={result.ind.seriesTotal} decimals={4} unit={inputs.lUnit} sep={sep} highlight={sub === 'L Series' ? 'emerald' : 'default'} />
              <ReadoutField label="Parallel Equivalent (L_par)" value={result.ind.parallelTotal} decimals={4} unit={inputs.lUnit} sep={sep} highlight={sub === 'L Parallel' ? 'emerald' : 'default'} />
            </div>
          </div>
        )}
      </div>

      {/* BOTTOM: Context-Adaptive Interactive Chart (Auto-Syncs to Active Circuit Tab OR E-I-R-P Curve!) */}
      <GroupBox title={chartTitle} className="flex-1 flex flex-col min-h-[205px]">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-1.5">
          <div className="flex items-center gap-1">
            <button
              type="button"
              onClick={() => setChartTab('circuit')}
              className={`px-2 py-0.5 rounded text-[10px] font-mono border transition cursor-pointer ${
                chartTab === 'circuit'
                  ? 'bg-[#53d1cc]/18 border-[#53d1cc]/60 text-[#6edcd8] font-semibold'
                  : 'bg-[#0b1119] border-[rgba(146,165,185,0.2)] text-[#94a3b8] hover:text-[#eceae4]'
              }`}
            >
              {sub} Analysis
            </button>
            <button
              type="button"
              onClick={() => setChartTab('eirp')}
              className={`px-2 py-0.5 rounded text-[10px] font-mono border transition cursor-pointer ${
                chartTab === 'eirp'
                  ? 'bg-[#f6c343]/18 border-[#f6c343]/60 text-[#fde68a] font-semibold'
                  : 'bg-[#0b1119] border-[rgba(146,165,185,0.2)] text-[#94a3b8] hover:text-[#eceae4]'
              }`}
            >
              E·I·R·P Power Curve
            </button>
          </div>
          <span className="text-[10px] font-mono text-[#94a3b8]">
            {chartTab === 'eirp'
              ? `P = E²/R @ R = ${formatNum(result.ohms, 2, sep)} Ω`
              : sub === 'LED Bias'
              ? `0805 Limit: 125 mW · 1206 Limit: 250 mW`
              : `Synced with 3D ${sub} board`}
          </span>
        </div>

        <div className="w-full flex-1 min-h-[155px]">
          <ResponsiveContainer width="100%" height="100%">
            {chartTab === 'eirp' ? (
              <LineChart data={eirpSweep} margin={{ top: 6, right: 12, left: -8, bottom: 2 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="x" tick={{ fill: '#94a3b8', fontSize: 10 }} />
                <YAxis yAxisId="left" tick={{ fill: '#f6c343', fontSize: 10 }} unit="W" />
                <YAxis yAxisId="right" orientation="right" tick={{ fill: '#53d1cc', fontSize: 10 }} unit="A" />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', fontSize: '11px', borderRadius: '6px' }} />
                <Legend wrapperStyle={{ fontSize: '10px' }} />
                <Line yAxisId="left" type="monotone" dataKey="powerW" name="Power (W)" stroke="#f6c343" strokeWidth={2.2} dot={{ r: 2.5 }} />
                <Line yAxisId="right" type="monotone" dataKey="currentA" name="Current (A)" stroke="#53d1cc" strokeWidth={2} dot={{ r: 2.5 }} />
              </LineChart>
            ) : sub === 'LED Bias' ? (
              <LineChart data={ledSweep} margin={{ top: 6, right: 12, left: -8, bottom: 2 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="v" type="number" domain={['dataMin', 'dataMax']} tick={{ fill: '#94a3b8', fontSize: 10 }} unit="V" />
                <YAxis yAxisId="left" tick={{ fill: '#53d1cc', fontSize: 10 }} unit="mA" />
                <YAxis yAxisId="right" orientation="right" tick={{ fill: '#f6c343', fontSize: 10 }} unit="mW" />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', fontSize: '11px', borderRadius: '6px' }} />
                <Legend wrapperStyle={{ fontSize: '10px' }} />
                <ReferenceLine x={result.led.supplyV} yAxisId="left" stroke="#e2e8f0" strokeDasharray="3 3" />
                <ReferenceLine y={250} yAxisId="right" stroke="#f87171" strokeDasharray="4 3" label={{ value: '250mW (1206)', fill: '#fca5a5', fontSize: 9, position: 'insideTopRight' }} />
                <Line yAxisId="left" type="monotone" dataKey="iMa" name="LED Current (mA)" stroke="#53d1cc" strokeWidth={2.2} dot={{ r: 2.5 }} />
                <Line yAxisId="right" type="monotone" dataKey="pMw" name="Resistor Power (mW)" stroke="#f6c343" strokeWidth={2} dot={{ r: 2.5 }} />
              </LineChart>
            ) : sub === 'R Series' ? (
              <BarChart data={result.rSeries.drops.map((d) => ({ name: d.name, vDrop: Number(d.vDrop.toFixed(2)), pMw: Number((d.powerW * 1000).toFixed(1)) }))} margin={{ top: 6, right: 12, left: -8, bottom: 2 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="name" tick={{ fill: '#94a3b8', fontSize: 10 }} />
                <YAxis yAxisId="left" tick={{ fill: '#53d1cc', fontSize: 10 }} unit="V" />
                <YAxis yAxisId="right" orientation="right" tick={{ fill: '#f6c343', fontSize: 10 }} unit="mW" />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', fontSize: '11px', borderRadius: '6px' }} />
                <Legend wrapperStyle={{ fontSize: '10px' }} />
                <Bar yAxisId="left" dataKey="vDrop" name="Voltage Drop (V)" fill="#53d1cc" radius={[4, 4, 0, 0]} />
                <Bar yAxisId="right" dataKey="pMw" name="Power (mW)" fill="#f6c343" radius={[4, 4, 0, 0]} />
              </BarChart>
            ) : sub === 'R Parallel' ? (
              <BarChart data={result.rParallel.branches.map((b) => ({ name: b.name, iMa: Number((b.iBranchA * 1000).toFixed(1)), pMw: Number((b.powerW * 1000).toFixed(0)) }))} margin={{ top: 6, right: 12, left: -8, bottom: 2 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="name" tick={{ fill: '#94a3b8', fontSize: 10 }} />
                <YAxis yAxisId="left" tick={{ fill: '#f6c343', fontSize: 10 }} unit="mA" />
                <YAxis yAxisId="right" orientation="right" tick={{ fill: '#53d1cc', fontSize: 10 }} unit="mW" />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', fontSize: '11px', borderRadius: '6px' }} />
                <Legend wrapperStyle={{ fontSize: '10px' }} />
                <Bar yAxisId="left" dataKey="iMa" name="Branch Current (mA)" fill="#f6c343" radius={[4, 4, 0, 0]} />
                <Bar yAxisId="right" dataKey="pMw" name="Power (mW)" fill="#53d1cc" radius={[4, 4, 0, 0]} />
              </BarChart>
            ) : sub === 'PI Atten' || sub === 'T Atten' ? (
              <LineChart data={attenSweep} margin={{ top: 6, right: 12, left: -4, bottom: 2 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="label" tick={{ fill: '#94a3b8', fontSize: 10 }} />
                <YAxis tick={{ fill: '#94a3b8', fontSize: 10 }} unit="Ω" />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', fontSize: '11px', borderRadius: '6px' }} />
                <Legend wrapperStyle={{ fontSize: '10px' }} />
                <ReferenceLine x={`${Math.round(result.atten.attenDb)}dB`} stroke="#e2e8f0" strokeDasharray="3 3" />
                <Line type="monotone" dataKey="r1" name={sub === 'PI Atten' ? 'R1 Shunt (Ω)' : 'R1 Series (Ω)'} stroke="#53d1cc" strokeWidth={2.2} dot={{ r: 2.5 }} />
                <Line type="monotone" dataKey="r2" name={sub === 'PI Atten' ? 'R2 Bridge (Ω)' : 'R2 Shunt (Ω)'} stroke="#f6c343" strokeWidth={2.2} dot={{ r: 2.5 }} />
              </LineChart>
            ) : (
              <BarChart data={passiveBarData} margin={{ top: 6, right: 12, left: -4, bottom: 2 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="name" tick={{ fill: '#94a3b8', fontSize: 10 }} />
                <YAxis tick={{ fill: '#94a3b8', fontSize: 10 }} unit={sub.startsWith('C') ? result.cap.unit : result.ind.unit} />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', fontSize: '11px', borderRadius: '6px' }} />
                <Bar dataKey="val" name={sub.startsWith('C') ? `Capacitance (${result.cap.unit})` : `Inductance (${result.ind.unit})`} radius={[4, 4, 0, 0]}>
                  {passiveBarData.map((entry, idx) => (
                    <Cell key={idx} fill={entry.isEq ? '#53d1cc' : '#ddbb83'} />
                  ))}
                </Bar>
              </BarChart>
            )}
          </ResponsiveContainer>
        </div>
      </GroupBox>
    </div>
  );
}

// ----------------------------------------------------------------------------
// 19. Conversion Calculator (Length, Copper, Temp, RF Power, AWG, Area)
// ----------------------------------------------------------------------------
const CONV_TABS = [
  { id: 'length', label: 'Length (mils / mm / µm / in)' },
  { id: 'copper', label: 'Copper Weight (oz / µm / mils)' },
  { id: 'temperature', label: 'Temperature (°C / °F / K)' },
  { id: 'rfPower', label: 'RF Power (dBm / mW / Vrms)' },
  { id: 'awg', label: 'AWG Wire Gauge' },
  { id: 'area', label: 'Area (Sq.mils / cmil / mm²)' },
];

export function ConversionTab({ inputs, result, programOpts, onChange }) {
  const sep = programOpts.decimalSeparator;
  const cat = inputs.category || 'length';

  return (
    <GroupBox title="Engineering Unit Conversion Calculator">
      <div className="flex flex-wrap gap-1.5 pb-2.5 mb-3 border-b border-[rgba(146,165,185,0.18)]">
        {CONV_TABS.map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => onChange('category', t.id)}
            className={`px-3 py-1.5 text-[11.5px] font-semibold rounded-lg border transition ${
              cat === t.id
                ? 'bg-[#53d1cc]/15 text-[#6edcd8] border-[#53d1cc]/65'
                : 'bg-[#0b1119] text-slate-300 border-[rgba(146,165,185,0.18)] hover:border-[#53d1cc]/55 hover:text-white'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {cat === 'length' && (
        <div className="grid grid-cols-2 xl:grid-cols-4 gap-2.5">
          <NumField
            label="Input Value"
            value={inputs.lengthValue}
            onChange={(v) => onChange('lengthValue', v)}
          />
          <SelectField
            label="Input Unit"
            value={inputs.lengthUnit}
            onChange={(v) => onChange('lengthUnit', v)}
            options={['mils', 'mm', 'um', 'inch', 'cm']}
          />
          <ReadoutField label="Mils (thou)" value={result.length.mils} decimals={4} unit="mils" sep={sep} highlight="emerald" />
          <ReadoutField label="Millimeters" value={result.length.mm} decimals={4} unit="mm" sep={sep} highlight="emerald" />
          <ReadoutField label="Micrometers (µm)" value={result.length.um} decimals={2} unit="µm" sep={sep} />
          <ReadoutField label="Inches" value={result.length.inch} decimals={5} unit="in" sep={sep} />
          <ReadoutField label="Centimeters" value={result.length.cm} decimals={5} unit="cm" sep={sep} />
        </div>
      )}

      {cat === 'copper' && (
        <div className="grid grid-cols-2 xl:grid-cols-4 gap-2.5">
          <NumField
            label="Copper Value"
            value={inputs.copperValue}
            onChange={(v) => onChange('copperValue', v)}
            step={0.5}
          />
          <SelectField
            label="Copper Unit"
            value={inputs.copperUnit}
            onChange={(v) => onChange('copperUnit', v)}
            options={['oz', 'mils', 'um', 'mm']}
          />
          <ReadoutField label="Copper Weight" value={result.copper.oz} decimals={3} unit="oz/ft²" sep={sep} highlight="emerald" />
          <ReadoutField label="Thickness (1.4 mil/oz)" value={result.copper.mils} decimals={3} unit="mils" sep={sep} highlight="emerald" />
          <ReadoutField label="Thickness (µm)" value={result.copper.um} decimals={2} unit="µm" sep={sep} />
          <ReadoutField label="Thickness (mm)" value={result.copper.mm} decimals={4} unit="mm" sep={sep} />
          <ReadoutField
            label="Exact IPC Mass Ref"
            rawText={`${formatNum(result.copper.exactIpcMils, 2, sep)} mils (${formatNum(result.copper.exactIpcUm, 1, sep)} µm)`}
            className="col-span-2"
          />
          {result.copper.ipc6012f && (
            <>
              <ReadoutField
                label="IPC-6012F Table 3-17 (Internal Min)"
                rawText={`${formatNum(result.copper.ipc6012f.innerMinUm, 1, sep)} µm (${formatNum(result.copper.ipc6012f.innerMinUm / 25.4, 2, sep)} mil)`}
              />
              <ReadoutField
                label="IPC-6012F Table 3-18 (Ext Class 2)"
                rawText={`${formatNum(result.copper.ipc6012f.outerMinClass2Um, 1, sep)} µm (${formatNum(result.copper.ipc6012f.outerMinClass2Um / 25.4, 2, sep)} mil)`}
                highlight="emerald"
              />
              <ReadoutField
                label="IPC-6012F Table 3-18 (Ext Class 3)"
                rawText={`${formatNum(result.copper.ipc6012f.outerMinClass3Um, 1, sep)} µm (${formatNum(result.copper.ipc6012f.outerMinClass3Um / 25.4, 2, sep)} mil)`}
                highlight="gold"
              />
              <ReadoutField
                label="Starting Foil Nominal"
                rawText={`${formatNum(result.copper.ipc6012f.startNominalUm, 1, sep)} µm (matched ${result.copper.ipc6012f.matchedId})`}
              />
            </>
          )}
        </div>
      )}

      {cat === 'temperature' && (
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
          <NumField
            label="Temperature"
            value={inputs.tempValue}
            onChange={(v) => onChange('tempValue', v)}
          />
          <SelectField
            label="Scale"
            value={inputs.tempUnit}
            onChange={(v) => onChange('tempUnit', v)}
            options={[
              { id: 'C', label: 'Celsius (°C)' },
              { id: 'F', label: 'Fahrenheit (°F)' },
              { id: 'K', label: 'Kelvin (K)' },
            ]}
          />
          <ReadoutField label="Celsius" value={result.temperature.C} decimals={2} unit="°C" sep={sep} highlight="emerald" />
          <ReadoutField label="Fahrenheit" value={result.temperature.F} decimals={2} unit="°F" sep={sep} highlight="emerald" />
          <ReadoutField label="Kelvin" value={result.temperature.K} decimals={2} unit="K" sep={sep} />
        </div>
      )}

      {cat === 'rfPower' && (
        <div className="grid grid-cols-2 xl:grid-cols-4 gap-2.5">
          <NumField
            label="RF Value"
            value={inputs.rfValue}
            onChange={(v) => onChange('rfValue', v)}
          />
          <SelectField
            label="Input Unit"
            value={inputs.rfUnit}
            onChange={(v) => onChange('rfUnit', v)}
            options={['dBm', 'dBW', 'mW', 'W', 'Vrms', 'Vpp']}
          />
          <NumField
            label="Reference Z0"
            value={inputs.rfZ0}
            onChange={(v) => onChange('rfZ0', v)}
            unit="Ω"
          />
          <ReadoutField label="dBm" value={result.rfPower.dBm} decimals={3} unit="dBm" sep={sep} highlight="emerald" />
          <ReadoutField label="Milliwatts" value={result.rfPower.mW} decimals={4} unit="mW" sep={sep} />
          <ReadoutField label="Watts" value={result.rfPower.W} decimals={6} unit="W" sep={sep} />
          <ReadoutField label="Vrms" value={result.rfPower.Vrms} decimals={4} unit="Vrms" sep={sep} highlight="emerald" />
          <ReadoutField label="Vpp (Peak-to-Peak)" value={result.rfPower.Vpp} decimals={4} unit="Vpp" sep={sep} />
        </div>
      )}

      {cat === 'awg' && (
        <div className="grid grid-cols-2 xl:grid-cols-4 gap-2.5">
          <SelectField
            label="Select Wire Gauge (ASTM B258)"
            value={String(inputs.awgNum)}
            onChange={(v) => onChange('awgNum', Number(v))}
            options={AWG_CHOICES.map((a) => ({ id: String(a.num), label: a.label }))}
            className="col-span-2"
          />
          <ReadoutField label="Diameter (mils)" value={result.awg.diamMils} decimals={2} unit="mils" sep={sep} highlight="emerald" />
          <ReadoutField label="Diameter (mm)" value={result.awg.diamMm} decimals={4} unit="mm" sep={sep} highlight="emerald" />
          <ReadoutField label="Cross Section" value={result.awg.areaMm2} decimals={4} unit="mm²" sep={sep} />
          <ReadoutField label="Circular Mils" value={result.awg.areaCmil} decimals={1} unit="cmil" sep={sep} />
          <ReadoutField label="Resistance (Ω/km)" value={result.awg.ohmPerKm} decimals={3} unit="Ω/km" sep={sep} />
          <ReadoutField label="Chassis Ampacity" value={result.awg.maxChassisAmps} decimals={2} unit="A" sep={sep} />
        </div>
      )}

      {cat === 'area' && (
        <div className="grid grid-cols-2 xl:grid-cols-4 gap-2.5">
          <NumField
            label="Area Value"
            value={inputs.areaValue}
            onChange={(v) => onChange('areaValue', v)}
          />
          <SelectField
            label="Area Unit"
            value={inputs.areaUnit}
            onChange={(v) => onChange('areaUnit', v)}
            options={[
              { id: 'sqMils', label: 'Sq.mils' },
              { id: 'cmil', label: 'Circular mils' },
              { id: 'sqIn', label: 'Sq.In' },
              { id: 'mm2', label: 'mm²' },
              { id: 'cm2', label: 'cm²' },
            ]}
          />
          <ReadoutField label="Sq.mils" value={result.area.sqMils} decimals={2} unit="Sq.mils" sep={sep} highlight="emerald" />
          <ReadoutField label="Circular Mils" value={result.area.cmil} decimals={2} unit="cmil" sep={sep} />
          <ReadoutField label="mm²" value={result.area.mm2} decimals={5} unit="mm²" sep={sep} highlight="emerald" />
          <ReadoutField label="Sq.In" value={result.area.sqIn} decimals={6} unit="Sq.In" sep={sep} />
        </div>
      )}
    </GroupBox>
  );
}
