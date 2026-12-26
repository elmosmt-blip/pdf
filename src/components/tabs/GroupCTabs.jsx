import React, { useMemo, useState } from 'react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceArea,
  ReferenceDot,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Flame, Zap } from 'lucide-react';
import { calcEmbeddedResistors, calcThermal } from '../../engine/calculators/index.js';
import {
  formatNum,
  fromDisplayAreaLarge,
  fromDisplaySmallLen,
  largeAreaUnit,
  smallAreaUnit,
  smallLenUnit,
  toDisplayAreaLarge,
  toDisplayAreaSmall,
  toDisplaySmallLen,
} from '../../engine/units.js';
import {
  GroupBox,
  NumField,
  RadioList,
  ReadoutField,
  SelectField,
  SliderField,
} from '../FieldWidgets.jsx';

// ----------------------------------------------------------------------------
// 11. PDN Calculator (Exact Screenshot 7 + Live Recharts Log-Log |Z|(f))
// ----------------------------------------------------------------------------
export function PdnTab({ inputs, result, globalOpts, programOpts, onChange }) {
  const sep = programOpts.decimalSeparator;
  const units = globalOpts.units;
  const sUnit = smallLenUnit(units);
  const aLargeUnit = largeAreaUnit(units);

  return (
    <div className="flex-1 flex flex-col gap-3">
      <GroupBox title="Power Delivery Network Impedance" className="flex-1 flex flex-col">
        <div className="flex-1 min-h-0 flex flex-col 2xl:grid 2xl:grid-cols-12 gap-3">
          {/* Left PDN Inputs */}
          <div className="shrink-0 2xl:col-span-5 grid grid-cols-2 gap-2.5">
            <NumField
              label="Voltage Rail"
              value={inputs.voltageRail}
              onChange={(v) => onChange('voltageRail', v)}
              unit="VDC"
              step={0.1}
            />
            <NumField
              label="Max AC Ripple"
              value={inputs.maxRipplePct}
              onChange={(v) => onChange('maxRipplePct', v)}
              unit="%"
              step={0.5}
            />
            <NumField
              label="Maximum Current"
              value={inputs.maxCurrentAmps}
              onChange={(v) => onChange('maxCurrentAmps', v)}
              unit="Amps"
              step={0.5}
            />
            <NumField
              label="Transient Percentage"
              value={inputs.transientPct}
              onChange={(v) => onChange('transientPct', v)}
              unit="%"
              step={5}
            />
            <ReadoutField
              label="Target PDN Impedance (Z_target)"
              value={result.targetImpedanceOhms}
              decimals={4}
              unit="Ohms"
              sep={sep}
              highlight={result.status === 'critical' ? 'red' : 'emerald'}
              className="col-span-2"
            />
            <SliderField
              label="Bulk Caps"
              value={inputs.bulkCapCount}
              min={1}
              max={8}
              step={1}
              onChange={(v) => onChange('bulkCapCount', v)}
              displayText={`${inputs.bulkCapCount}× 22µF`}
            />
            <SliderField
              label="MLCC Array"
              value={inputs.mlccCapCount}
              min={2}
              max={24}
              step={2}
              onChange={(v) => onChange('mlccCapCount', v)}
              displayText={`${inputs.mlccCapCount} pcs`}
            />
          </div>

          {/* Right Live Recharts Log-Log |Z|(f) Plot (Matching Screenshot 7!) */}
          <div className="flex-1 min-h-[210px] 2xl:col-span-7 bg-[#0b1119] border border-[rgba(146,165,185,0.18)] rounded p-2 flex flex-col">
            <div className="shrink-0 text-[11px] font-semibold text-slate-300 mb-1 flex items-center justify-between">
              <span>PDN |Z|(f) Profile (100 kHz – 1 GHz)</span>
              <span className="text-[10px] font-mono text-[#53d1cc]">
                1st Cavity Mode: {formatNum(result.firstCavityResMHz, 0, sep)} MHz
              </span>
            </div>
            <div className="relative flex-1 min-h-[175px] w-full">
              <div className="absolute inset-0">
                <ResponsiveContainer width="100%" height="100%">
                <LineChart data={result.curveData} margin={{ top: 6, right: 12, left: -8, bottom: 2 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                  <XAxis
                    dataKey="label"
                    stroke="#64748b"
                    tick={{ fontSize: 10 }}
                    interval={8}
                  />
                  <YAxis
                    scale="log"
                    domain={[0.001, 20]}
                    allowDataOverflow
                    stroke="#64748b"
                    tick={{ fontSize: 10 }}
                    tickFormatter={(v) => (v < 1 ? `${v * 1000}m` : `${v}`)}
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0a0f17', borderRadius: '8px',
                      borderColor: '#4e525a',
                      fontSize: '11px',
                    }}
                    formatter={(val) => `${Number(val).toFixed(4)} Ω`}
                  />
                  <Legend wrapperStyle={{ fontSize: '10.5px' }} />
                  <ReferenceLine
                    y={result.targetImpedanceOhms}
                    stroke="#e69f28"
                    strokeDasharray="4 4"
                    label={{ value: 'Z target', fill: '#e69f28', fontSize: 10, position: 'insideBottomRight' }}
                  />
                  <Line
                    type="monotone"
                    dataKey="barePlanes"
                    name="Bare planes"
                    stroke="#a78bfa"
                    strokeWidth={2}
                    dot={false}
                  />
                  <Line
                    type="monotone"
                    dataKey="bulkOnly"
                    name="Bulk caps only"
                    stroke="#d8b56c"
                    strokeWidth={2}
                    dot={false}
                  />
                  <Line
                    type="monotone"
                    dataKey="optimized"
                    name="Optimized decoupling"
                    stroke="#5fd4cf"
                    strokeWidth={2.5}
                    dot={false}
                  />
                </LineChart>
              </ResponsiveContainer>
              </div>
            </div>
          </div>
        </div>
      </GroupBox>

      {/* Plane Capacitance Section */}
      <GroupBox title="Plane Capacitance" className="shrink-0">
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5 items-end">
          <NumField
            label="Area of Plane"
            value={Number(toDisplayAreaLarge(inputs.planeAreaSqIn, units).toFixed(3))}
            onChange={(v) => onChange('planeAreaSqIn', fromDisplayAreaLarge(v, units))}
            unit={aLargeUnit}
          />
          <NumField
            label="Distance Between Planes"
            value={Number(toDisplaySmallLen(inputs.planeDistanceMils, units).toFixed(3))}
            onChange={(v) => onChange('planeDistanceMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="text-[11px] font-medium text-slate-200">Frequency</label>
              <label className="flex items-center gap-1 text-[10.5px] text-slate-300 cursor-pointer">
                <input
                  type="checkbox"
                  checked={Boolean(inputs.isDc)}
                  onChange={(e) => onChange('isDc', e.target.checked)}
                  className="smt-checkbox"
                />
                DC
              </label>
            </div>
            <div className="relative flex items-center">
              <input
                type="number"
                disabled={Boolean(inputs.isDc)}
                value={inputs.freqMHz}
                onChange={(e) => {
                  const v = Number(e.target.value);
                  if (Number.isFinite(v) && v > 0) onChange('freqMHz', v);
                }}
                className={`smt-input w-full px-2 py-1 pr-12 text-[13px] ${
                  inputs.isDc ? 'opacity-40' : ''
                }`}
              />
              <span className="absolute right-2 text-[11px] font-semibold text-slate-300">MHz</span>
            </div>
          </div>
          <ReadoutField
            label="Capacitive Reactance (Xc)"
            rawText={
              inputs.isDc
                ? '∞ (Open Circuit)'
                : `${formatNum(result.capacitiveReactanceOhms, 4, sep)} Ohms`
            }
          />
          <ReadoutField
            label="Total Plane Capacitance"
            value={result.totalPlaneCapPf}
            decimals={2}
            unit="pF"
            sep={sep}
            highlight="emerald"
          />
        </div>
      </GroupBox>
    </div>
  );
}

// ----------------------------------------------------------------------------
// 12. Fusing Current (Onderdonk + Trapezoidal Etch Factor + Blow Simulator)
// ----------------------------------------------------------------------------
export function FusingCurrentTab({ inputs, result, globalOpts, programOpts, onChange }) {
  const [showMultHelp, setShowMultHelp] = useState(false);
  const sep = programOpts.decimalSeparator;
  const units = globalOpts.units;
  const sUnit = smallLenUnit(units);
  const aUnit = smallAreaUnit(units);

  const trapTopPct = Math.max(20, Math.min(95, (result.topWidthMils / Math.max(result.widthMils, 0.1)) * 100));

  return (
    <GroupBox title="Fusing Current — Onderdonk's Equation">
      <div className="grid grid-cols-1 2xl:grid-cols-12 gap-3">
        <div className="2xl:col-span-6 flex flex-col gap-2.5">
          <div className="grid grid-cols-2 gap-2.5">
            <NumField
              label="Conductor Width"
              value={Number(toDisplaySmallLen(inputs.widthMils, units).toFixed(3))}
              onChange={(v) => onChange('widthMils', fromDisplaySmallLen(v, units))}
              unit={sUnit}
            />
            <NumField
              label="Time"
              value={inputs.timeSeconds}
              onChange={(v) => onChange('timeSeconds', v)}
              unit="Seconds"
              step={0.1}
              min={0.001}
            />
          </div>

          <div className="flex items-center gap-3 bg-[#10161e] border border-[rgba(146,165,185,0.18)] rounded p-2">
            <SliderField
              label="Etch Factor"
              value={inputs.etchFactor}
              min={1}
              max={4}
              step={0.5}
              onChange={(v) => onChange('etchFactor', v)}
              displayText={`${inputs.etchFactor}:1`}
              className="flex-1"
            />
            {/* Live SVG Trapezoid Profile Preview */}
            <svg viewBox="0 0 80 34" className="w-20 h-9 shrink-0">
              <polygon
                points={`${40 - trapTopPct * 0.36},4 ${40 + trapTopPct * 0.36},4 74,30 6,30`}
                fill="#d97b38"
                stroke="#f5b971"
                strokeWidth="1.5"
              />
            </svg>
          </div>

          <div className="grid grid-cols-2 gap-2 items-end">
            <button
              type="button"
              onClick={() => setShowMultHelp((s) => !s)}
              className="smt-btn py-1.5 px-2.5 text-[11.5px]"
            >
              Onderdonk Multiplier
            </button>
            <NumField
              label="Multiplier"
              value={inputs.multiplier}
              onChange={(v) => onChange('multiplier', v)}
              step={0.05}
              min={0.1}
            />
          </div>
          {showMultHelp && (
            <div className="text-[10.5px] text-slate-300 bg-[#0b1119] border border-[rgba(146,165,185,0.18)] rounded p-2">
              Use Multiplier = 1.0 for standard bare copper Onderdonk calculation, or derate (e.g.
              0.7–0.85) for safety margin or substrate heat-sinking adjustments. Not intended for
              durations &gt; 5 seconds.
            </div>
          )}

          {/* Interactive 3D Blow Simulator Slider */}
          <div className="bg-[#10161e] border border-amber-500/40 rounded p-2">
            <SliderField
              label="3D Test Current Simulation (Trigger Melt)"
              value={inputs.testCurrentAmps}
              min={0}
              max={Number((result.fusingCurrentAmps * 1.45).toFixed(2))}
              step={0.05}
              onChange={(v) => onChange('testCurrentAmps', v)}
              displayText={`${formatNum(inputs.testCurrentAmps, 2, sep)} A (${Math.round(
                result.stressRatio * 100
              )}%)`}
            />
            <div className="mt-1 flex items-center justify-between text-[10.5px]">
              <span className="text-amber-300 flex items-center gap-1">
                <Flame className="w-3 h-3" />
                Est. Trace Temp: {formatNum(result.estimatedTempC, 0, sep)}°C
              </span>
              <span className="font-mono text-slate-300">
                {result.stressRatio >= 1
                  ? 'FUSED / OPEN!'
                  : Number.isFinite(result.timeToFuseSec)
                  ? `t_fuse ≈ ${formatNum(result.timeToFuseSec, 2, sep)} s`
                  : 't_fuse = ∞ (No Load)'}
              </span>
            </div>
          </div>
        </div>

        <div className="2xl:col-span-6 flex flex-col justify-between gap-2.5">
          <div className="grid grid-cols-2 gap-2.5">
            <ReadoutField
              label="Conductor Cross Section"
              value={toDisplayAreaSmall(result.crossSectionSqMils, units)}
              decimals={units === 'Metric' ? 4 : 2}
              unit={aUnit}
              sep={sep}
            />
            <ReadoutField
              label="Cross Section (Circular Mils)"
              value={result.crossSectionCircularMils}
              decimals={2}
              unit="cmil"
              sep={sep}
            />
            <ReadoutField
              label="Conductor Fusing Current"
              value={result.fusingCurrentAmps}
              decimals={4}
              unit="Amps"
              sep={sep}
              highlight={result.status === 'critical' ? 'red' : 'emerald'}
              className="col-span-2"
            />
          </div>

          <div className="bg-[#0b1119] border border-[rgba(146,165,185,0.18)] rounded p-2.5 text-[11px] font-mono space-y-1 text-slate-300">
            <div className="flex justify-between">
              <span className="font-sans text-slate-400">Melting Temperature of Copper:</span>
              <span className="text-amber-300 font-semibold">
                {formatNum(result.meltingTempC, 2, sep)}°C
              </span>
            </div>
            <div className="flex justify-between">
              <span className="font-sans text-slate-400">Total Copper Thickness:</span>
              <span className="text-white">
                {formatNum(toDisplaySmallLen(result.totalCopperMils, units), units === 'Metric' ? 3 : 2, sep)} {sUnit}
              </span>
            </div>
            <div className="pt-1 border-t border-[rgba(146,165,185,0.18)] text-[10.5px] text-[#53d1cc]">
              I = A · (log₁₀(1 + (Tm − Ta) / (234 + Ta)) / (33 · s))^0.5
            </div>
          </div>
        </div>
      </div>
    </GroupBox>
  );
}

// ----------------------------------------------------------------------------
// 13. Thermal Management (FLIR Network, ΔT Waterfall, Cooling Studio & Sweeps)
// ----------------------------------------------------------------------------
const THERMAL_COOLING_CARDS = [
  {
    id: 'Natural Convection',
    title: 'Natural Air',
    badge: 'Passive · 0 m/s',
    desc: 'Buoyancy + radiation',
  },
  {
    id: 'Forced Air',
    title: 'Forced Air',
    badge: 'Active Fan',
    desc: 'Airflow · hc ∝ √v',
  },
  {
    id: 'Heatsink',
    title: 'Heatsink',
    badge: 'Al Fins · 2.6×',
    desc: 'Extruded fins + TIM',
  },
];

const THERMAL_PACKAGE_PRESETS = [
  {
    id: 'qfn32',
    label: 'QFN-32 · 3W',
    patch: {
      packageType: 'qfn32',
      powerWatts: 3,
      sourceAreaMm2: 36,
      boardAreaSqIn: 9,
      thermalViaCount: 16,
      rJcCW: 3.5,
      rTimCW: 0.6,
      maxTjC: 125,
    },
  },
  {
    id: 'd2pak',
    label: 'D2PAK FET · 6W',
    patch: {
      packageType: 'd2pak',
      powerWatts: 6,
      sourceAreaMm2: 100,
      boardAreaSqIn: 12,
      thermalViaCount: 25,
      rJcCW: 1.5,
      rTimCW: 0.5,
      maxTjC: 150,
    },
  },
  {
    id: 'bga',
    label: 'BGA SoC · 8W',
    patch: {
      packageType: 'bga',
      powerWatts: 8,
      sourceAreaMm2: 225,
      boardAreaSqIn: 16,
      thermalViaCount: 36,
      rJcCW: 1.2,
      rTimCW: 0.4,
      maxTjC: 105,
    },
  },
  {
    id: 'sot223',
    label: 'SOT-223 · 1.5W',
    patch: {
      packageType: 'sot223',
      powerWatts: 1.5,
      sourceAreaMm2: 20,
      boardAreaSqIn: 4,
      thermalViaCount: 9,
      rJcCW: 12,
      rTimCW: 0.8,
      maxTjC: 125,
    },
  },
];

function CoolingModeGlyph({ id, active }) {
  const stroke = active ? '#6edcd8' : '#8da0b4';
  if (id === 'Natural Convection') {
    return (
      <svg viewBox="0 0 28 20" className="w-6 h-4 shrink-0" aria-hidden="true">
        <path d="M5 17 C3 12, 7 8, 5 3" fill="none" stroke={stroke} strokeWidth="1.8" strokeLinecap="round" />
        <path d="M14 17 C12 12, 16 8, 14 3" fill="none" stroke={stroke} strokeWidth="1.8" strokeLinecap="round" />
        <path d="M23 17 C21 12, 25 8, 23 3" fill="none" stroke={stroke} strokeWidth="1.8" strokeLinecap="round" />
      </svg>
    );
  }
  if (id === 'Forced Air') {
    return (
      <svg viewBox="0 0 28 20" className="w-6 h-4 shrink-0" aria-hidden="true">
        <path d="M2 6 H21 M17 3 L22 6 L17 9" fill="none" stroke={stroke} strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
        <path d="M4 11 H25 M21 8 L26 11 L21 14" fill="none" stroke={stroke} strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
        <path d="M2 16 H18 M14 13.5 L19 16 L14 18.5" fill="none" stroke={stroke} strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    );
  }
  return (
    <svg viewBox="0 0 28 20" className="w-6 h-4 shrink-0" aria-hidden="true">
      <rect x="3" y="14" width="22" height="3.5" rx="0.8" fill={stroke} opacity="0.85" />
      {[5, 9.5, 14, 18.5, 23].map((x) => (
        <line key={x} x1={x} y1="3" x2={x} y2="14" stroke={stroke} strokeWidth="2.1" strokeLinecap="round" />
      ))}
    </svg>
  );
}

function ThermalNetworkBlueprint({ inputs, result, sep }) {
  const Ta = result.ambientTempC ?? 22;
  const Tj = result.junctionTempC ?? Ta;
  const Tc = result.copperTempC ?? Ta;
  const Tb = result.boardTempC ?? Ta;
  const powerW = result.powerW ?? inputs.powerWatts ?? 3;
  const dT = Math.max(0.1, result.tempRiseTotalC ?? (Tj - Ta));
  const dTjc = result.dtDieToCaseC ?? 0;
  const dTtim = result.dtTimSolderC ?? 0;
  const dTpcb = result.dtPadToBoardC ?? 0;
  const dTba = result.dtBoardToAmbC ?? 0;
  const domId = result.dominantStage?.id || '';
  const hasVias = (result.viaCount || 0) > 0 && Number.isFinite(result.rViaArrayCW);
  const convPct = Math.round((result.convFrac ?? 0.6) * 100);
  const radPct = Math.max(0, 100 - convPct);
  const overMax = Tj > (result.maxTjC || 125);
  const boardHot = Tb > (result.substrateTgC || 130) - 20;

  // Waterfall bar proportional percentages (handles any Ta including sub-zero ambient cleanly)
  const baseMin = Math.min(0, Ta);
  const scaleMax = Math.max(Tj, (result.maxTjC || 125) * 1.05, Ta + 30);
  const span = Math.max(10, scaleMax - baseMin);
  const segPct = (delta) => Math.max(0, Math.min(100, (Math.max(0, delta) / span) * 100));
  const taPct = segPct(Ta - baseMin);
  const baPct = segPct(dTba);
  const pcbPct = segPct(dTpcb);
  const timPct = segPct(dTtim);
  const jcPct = segPct(dTjc);
  const tjMaxPos = Math.max(2, Math.min(99, (((result.maxTjC || 125) - baseMin) / span) * 100));

  const stages = [
    {
      id: 'rjc',
      step: '1',
      title: 'Die → Case (R_jc)',
      formula: `Package internal resistance`,
      rText: `${formatNum(inputs.rJcCW, 2, sep)} °C/W`,
      dt: dTjc,
      sharePct: Math.round((dTjc / dT) * 100),
      barClass: 'bg-amber-400',
      accentText: 'text-amber-300',
      badge: null,
    },
    {
      id: 'tim',
      step: '2',
      title: 'Solder / TIM Bond',
      formula: `Interface gap pad / solder`,
      rText: `${formatNum(inputs.rTimCW ?? 0.6, 2, sep)} °C/W`,
      dt: dTtim,
      sharePct: Math.round((dTtim / dT) * 100),
      barClass: 'bg-purple-400',
      accentText: 'text-purple-300',
      badge: null,
    },
    {
      id: 'spread',
      step: '3',
      title: 'PCB Vias ∥ Core',
      formula: hasVias
        ? `${result.viaCount} Vias (${formatNum(result.rViaArrayCW, 2, sep)}) ∥ Core (${formatNum(result.rSubCW || 0, 1, sep)})`
        : `No vias · Bare core k=${formatNum(result.kSub || 0.3, 2, sep)} (${formatNum(result.rSubCW || 0, 1, sep)} °C/W)`,
      rText: `${formatNum(result.rThroughBoardCW || 0, 2, sep)} °C/W`,
      dt: dTpcb,
      sharePct: Math.round((dTpcb / dT) * 100),
      barClass: 'bg-[#df823c]',
      accentText: 'text-[#f5b076]',
      badge:
        (result.viaSavingsC || 0) >= 0.5
          ? { text: `Vias save −${formatNum(result.viaSavingsC, 1, sep)}°C`, tone: 'emerald' }
          : !hasVias
          ? { text: 'Add thermal vias', tone: 'rose' }
          : null,
    },
    {
      id: 'amb',
      step: '4',
      title: 'Board → Ambient',
      formula: `Conv ${convPct}% (hc ${formatNum(result.hConv, 1, sep)}) ∥ Rad ${radPct}% (hr ${formatNum(result.hRad, 1, sep)})`,
      rText: `${formatNum(result.rBoardAmbCW, 2, sep)} °C/W`,
      dt: dTba,
      sharePct: Math.round((dTba / dT) * 100),
      barClass: 'bg-[#53d1cc]',
      accentText: 'text-[#6edcd8]',
      badge: null,
    },
  ];

  return (
    <div className="flex flex-col gap-2.5">
      {/* Tier 1: High-Contrast 4-Node Heat Flow Chain (DIE -> PAD -> PCB -> AMBIENT) */}
      <div className="bg-[#080d14] border border-[rgba(146,165,185,0.22)] rounded-md p-2.5">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-2 text-[10.5px] font-mono">
          <span className="text-slate-300 font-semibold tracking-wide">
            HEAT FLOW PATH · <span className="text-white">{formatNum(powerW, 2, sep)} W</span> →{' '}
            <span className="text-[#6edcd8]">{formatNum(result.rJaTotalCW, 2, sep)} °C/W</span>
          </span>
          <span className="text-slate-400">
            Top ↑{Math.round((result.qTopFrac ?? 0.5) * 100)}% ({formatNum(result.qTopW || 0, 2, sep)}W) · Vias ↓
            {Math.round((result.qBotFrac ?? 0.5) * 100)}% ({formatNum(result.qBotW || 0, 2, sep)}W)
          </span>
        </div>

        <div className="grid grid-cols-4 gap-1.5 sm:gap-2">
          {/* Node 1: DIE Tj */}
          <div
            className={`rounded-md px-2 py-2 border ${
              overMax
                ? 'bg-rose-950/40 border-rose-500/60'
                : 'bg-gradient-to-br from-orange-950/45 to-amber-950/25 border-orange-400/50'
            }`}
          >
            <div className="flex items-center justify-between text-[9.5px] font-mono text-orange-300">
              <span>1 · DIE Tj</span>
              <span className="text-slate-400">→</span>
            </div>
            <div className={`mt-0.5 text-[16px] font-bold font-mono leading-tight ${overMax ? 'text-rose-300' : 'text-[#fde047]'}`}>
              {formatNum(Tj, 1, sep)}°C
            </div>
            <div className="mt-0.5 text-[9.5px] font-mono text-orange-200/80">
              {formatNum(powerW, 2, sep)} W source
            </div>
          </div>

          {/* Node 2: PAD Tc */}
          <div className="rounded-md px-2 py-2 border bg-[#1b1510]/80 border-[#df823c]/45">
            <div className="flex items-center justify-between text-[9.5px] font-mono text-[#f5b076]">
              <span>2 · PAD Tc</span>
              <span className="text-slate-400">→</span>
            </div>
            <div className="mt-0.5 text-[16px] font-bold font-mono leading-tight text-white">
              {formatNum(Tc, 1, sep)}°C
            </div>
            <div className="mt-0.5 text-[9.5px] font-mono text-amber-300/90">
              −{formatNum(dTjc, 1, sep)}° (Rjc)
            </div>
          </div>

          {/* Node 3: PCB Tb */}
          <div
            className={`rounded-md px-2 py-2 border ${
              boardHot
                ? 'bg-amber-950/35 border-amber-400/55'
                : 'bg-[#0d1c24]/85 border-[#53d1cc]/45'
            }`}
          >
            <div className="flex items-center justify-between text-[9.5px] font-mono text-[#6edcd8]">
              <span>3 · PCB Tb</span>
              <span className="text-slate-400">→</span>
            </div>
            <div className={`mt-0.5 text-[16px] font-bold font-mono leading-tight ${boardHot ? 'text-amber-300' : 'text-[#6edcd8]'}`}>
              {formatNum(Tb, 1, sep)}°C
            </div>
            <div className="mt-0.5 text-[9.5px] font-mono text-slate-300">
              −{formatNum(dTtim + dTpcb, 1, sep)}° (PCB)
            </div>
          </div>

          {/* Node 4: AMB Ta */}
          <div className="rounded-md px-2 py-2 border bg-[#0c1a2e]/85 border-sky-400/45">
            <div className="flex items-center justify-between text-[9.5px] font-mono text-sky-300">
              <span>4 · AMB Ta</span>
              <span className="text-sky-400">❄</span>
            </div>
            <div className="mt-0.5 text-[16px] font-bold font-mono leading-tight text-sky-200">
              {formatNum(Ta, 1, sep)}°C
            </div>
            <div className="mt-0.5 text-[9.5px] font-mono text-sky-300/80">
              −{formatNum(dTba, 1, sep)}° (Air)
            </div>
          </div>
        </div>

        {/* Tier 2: Crisp 4-Stage Physical Thermal Resistance Breakdown */}
        <div className="mt-2.5 flex flex-col gap-1.5">
          {stages.map((st) => {
            const isDom = domId === st.id;
            return (
              <div
                key={st.id}
                className={`rounded px-2.5 py-1.5 border ${
                  isDom
                    ? 'bg-amber-500/10 border-amber-400/45'
                    : 'bg-[#0d141e]/80 border-[rgba(146,165,185,0.14)]'
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-x-2 gap-y-0.5">
                  <div className="flex items-center gap-1.5 min-w-0">
                    <span className="w-4 h-4 rounded-full bg-slate-800 border border-slate-600 flex items-center justify-center text-[9.5px] font-mono text-slate-200 shrink-0">
                      {st.step}
                    </span>
                    <span className={`text-[11.5px] font-semibold ${st.accentText}`}>
                      {st.title}
                    </span>
                    {isDom && (
                      <span className="px-1.5 py-0.5 rounded bg-amber-500/20 border border-amber-400/50 text-amber-200 text-[9px] font-mono font-semibold">
                        #1 BOTTLENECK
                      </span>
                    )}
                    {st.badge && (
                      <span
                        className={`px-1.5 py-0.5 rounded text-[9px] font-mono font-semibold border ${
                          st.badge.tone === 'emerald'
                            ? 'bg-emerald-500/15 border-emerald-400/40 text-emerald-300'
                            : 'bg-rose-500/15 border-rose-400/40 text-rose-300'
                        }`}
                      >
                        {st.badge.text}
                      </span>
                    )}
                  </div>
                  <div className="flex items-center gap-2.5 text-[11px] font-mono shrink-0">
                    <span className="text-slate-300">{st.rText}</span>
                    <span className="text-white font-bold">
                      +{formatNum(st.dt, 1, sep)}°C
                    </span>
                    <span className="w-8 text-right text-slate-400">{st.sharePct}%</span>
                  </div>
                </div>
                <div className="mt-1 flex items-center gap-2.5">
                  <span className="text-[10px] font-mono text-slate-400 truncate flex-1">
                    {st.formula}
                  </span>
                  <div className="w-24 sm:w-32 h-1.5 bg-slate-800/90 rounded-full overflow-hidden shrink-0">
                    <div
                      className={`h-full rounded-full ${st.barClass}`}
                      style={{ width: `${Math.max(3, Math.min(100, st.sharePct))}%` }}
                    />
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Tier 3: Segmented ΔT Waterfall Temperature Budget Bar with Tj_max Limit */}
      <div className="bg-[#0b1119] border border-[rgba(146,165,185,0.18)] rounded-md px-2.5 py-2">
        <div className="flex flex-wrap items-center justify-between gap-2 text-[10.5px] font-mono mb-1.5">
          <span className="text-slate-300">
            TEMPERATURE BUDGET (Ta → Tj):{' '}
            <span className={overMax ? 'text-rose-400 font-bold' : 'text-[#fde047] font-semibold'}>
              {formatNum(Tj, 1, sep)}°C
            </span>{' '}
            <span className="text-slate-400">
              (ΔT = +{formatNum(dT, 1, sep)}°C)
            </span>
          </span>
          <span className={overMax ? 'text-rose-400 font-semibold' : 'text-emerald-300'}>
            {overMax
              ? `EXCEEDS Tj_max by +${formatNum(Tj - (result.maxTjC || 125), 1, sep)}°C`
              : `Margin +${formatNum(result.marginToMaxTjC || 0, 1, sep)}°C to ${result.maxTjC}°C`}
          </span>
        </div>

        <div className="relative h-3.5 w-full bg-[#111923] rounded overflow-hidden border border-[rgba(146,165,185,0.2)] flex">
          <div style={{ width: `${taPct}%` }} className="h-full bg-slate-600/70" title={`Ambient Ta: ${Ta.toFixed(1)}°C`} />
          <div style={{ width: `${baPct}%` }} className="h-full bg-[#53d1cc]" title={`Board→Ambient ΔT: +${dTba.toFixed(1)}°C`} />
          <div style={{ width: `${pcbPct}%` }} className="h-full bg-[#df823c]" title={`Vias||Core ΔT: +${dTpcb.toFixed(1)}°C`} />
          <div style={{ width: `${timPct}%` }} className="h-full bg-purple-400" title={`TIM/Solder ΔT: +${dTtim.toFixed(1)}°C`} />
          <div style={{ width: `${jcPct}%` }} className="h-full bg-amber-400" title={`Die→Case ΔT: +${dTjc.toFixed(1)}°C`} />
          <div
            className="absolute top-0 bottom-0 w-0.5 bg-rose-500 shadow-[0_0_6px_#f43f5e]"
            style={{ left: `${tjMaxPos}%` }}
            title={`Tj_max limit: ${result.maxTjC}°C`}
          />
        </div>
      </div>
    </div>
  );
}

export function ThermalTab({ inputs, result, globalOpts, programOpts, onChange }) {
  const [chartView, setChartView] = useState('derating');
  const sep = programOpts.decimalSeparator;
  const units = globalOpts.units;
  const aLargeUnit = largeAreaUnit(units);

  const powerCurve = useMemo(() => {
    const maxSafe = Number.isFinite(result.maxSafePowerW) ? result.maxSafePowerW : 6;
    const maxSweepW = Math.max(4, Math.ceil(Math.max((inputs.powerWatts || 3) * 2.0, maxSafe * 1.3)));
    const steps = 16;
    return Array.from({ length: steps + 1 }, (_, i) => {
      const p = Number(((maxSweepW * i) / steps).toFixed(2));
      if (p <= 0) {
        const ta = Number((result.ambientTempC ?? 22).toFixed(1));
        return { p: 0, tj: ta, tc: ta, tb: ta };
      }
      const r = calcThermal({ ...inputs, powerWatts: p }, globalOpts);
      return {
        p,
        tj: Number(r.junctionTempC.toFixed(1)),
        tc: Number(r.copperTempC.toFixed(1)),
        tb: Number(r.boardTempC.toFixed(1)),
      };
    });
  }, [inputs, globalOpts, result.ambientTempC, result.maxSafePowerW]);

  const viaCurve = useMemo(() => {
    const counts = [0, 1, 2, 4, 6, 9, 12, 16, 20, 25, 32, 40, 49, 64];
    return counts.map((n) => {
      const r = calcThermal({ ...inputs, thermalViaCount: n }, globalOpts);
      return {
        vias: n,
        tj: Number(r.junctionTempC.toFixed(1)),
        tb: Number(r.boardTempC.toFixed(1)),
        dTpcb: Number((r.dtPadToBoardC || 0).toFixed(1)),
      };
    });
  }, [inputs, globalOpts]);

  const maxPowerCurveTj = powerCurve.length ? powerCurve[powerCurve.length - 1].tj : inputs.maxTjC;
  const showTgLine =
    Number.isFinite(result.substrateTgC) &&
    result.substrateTgC <= Math.max(inputs.maxTjC * 1.45, maxPowerCurveTj * 1.15);

  const activePkg = inputs.packageType || 'qfn32';
  const applyPreset = (patch) => {
    onChange(patch);
  };

  const marginHighlight =
    (result.marginToMaxTjC ?? 0) < 0
      ? 'red'
      : (result.marginToMaxTjC ?? 0) < 15
      ? 'amber'
      : 'emerald';

  return (
    <div className="flex-1 flex flex-col gap-3">
      {/* 1. Cooling Strategy Cards + Package Presets + Clean 4×2 Parameter Grid */}
      <GroupBox title="Cooling Strategy, Package & Via Array" className="shrink-0">
        {/* 3 Visual Cooling Mode Cards */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 mb-2.5">
          {THERMAL_COOLING_CARDS.map((card) => {
            const active = inputs.coolingMode === card.id;
            return (
              <button
                key={card.id}
                type="button"
                onClick={() => onChange('coolingMode', card.id)}
                className={`text-left rounded-md px-2.5 py-2 border transition-all cursor-pointer ${
                  active
                    ? 'bg-[#122634] border-[#53d1cc] shadow-[0_0_0_1px_rgba(83,209,204,0.35)]'
                    : 'bg-[#0c121b] border-[rgba(146,165,185,0.18)] hover:border-[rgba(146,165,185,0.38)]'
                }`}
              >
                <div className="flex items-center gap-1.5">
                  <CoolingModeGlyph id={card.id} active={active} />
                  <span className={`text-[12px] font-semibold whitespace-nowrap ${active ? 'text-[#e6f7f6]' : 'text-slate-100'}`}>
                    {card.title}
                  </span>
                </div>
                <div className="mt-1 flex items-center justify-between gap-1 text-[10px]">
                  <span className={active ? 'text-[#6edcd8] font-mono' : 'text-slate-400 font-mono'}>
                    {card.badge}
                  </span>
                </div>
              </button>
            );
          })}
        </div>

        {/* 3D SMD Package Selector & Thermal Presets */}
        <div className="flex flex-wrap items-center gap-1.5 mb-2.5 pb-2 border-b border-[rgba(146,165,185,0.14)]">
          <span className="text-[10px] font-mono uppercase tracking-wide text-slate-400 mr-1">
            Package:
          </span>
          {THERMAL_PACKAGE_PRESETS.map((pr) => {
            const matched = activePkg === pr.id;
            return (
              <button
                key={pr.id}
                type="button"
                onClick={() => applyPreset(pr.patch)}
                className={`px-2 py-0.5 rounded text-[10.5px] font-mono border transition-colors cursor-pointer ${
                  matched
                    ? 'bg-[#53d1cc]/18 border-[#53d1cc]/60 text-[#6edcd8]'
                    : 'bg-[#0b1119] border-[rgba(146,165,185,0.2)] text-slate-300 hover:border-[#53d1cc]/45 hover:text-white'
                }`}
              >
                {pr.label}
              </button>
            );
          })}
        </div>

        {/* Clean 4×2 Parameter Grid */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
          <NumField
            label="Power Dissipation"
            value={inputs.powerWatts}
            onChange={(v) => onChange('powerWatts', v)}
            unit="W"
            step={0.25}
            min={0.05}
          />
          <NumField
            label="Package Pad Area"
            value={inputs.sourceAreaMm2}
            onChange={(v) => onChange('sourceAreaMm2', v)}
            unit="mm²"
            step={4}
            min={1}
          />
          <NumField
            label="Board Spreader Area"
            value={Number(toDisplayAreaLarge(inputs.boardAreaSqIn, units).toFixed(2))}
            onChange={(v) => onChange('boardAreaSqIn', fromDisplayAreaLarge(v, units))}
            unit={aLargeUnit}
            min={0.2}
          />
          <NumField
            label="Thermal Vias"
            value={inputs.thermalViaCount}
            onChange={(v) => onChange('thermalViaCount', Math.max(0, Math.min(100, Math.round(v))))}
            unit="vias"
            step={4}
            min={0}
          />
          <NumField
            label="Junction–Case (Rjc)"
            value={inputs.rJcCW}
            onChange={(v) => onChange('rJcCW', v)}
            unit="°C/W"
            step={0.5}
            min={0}
          />
          <NumField
            label="Solder / TIM (Rtim)"
            value={inputs.rTimCW ?? 0.6}
            onChange={(v) => onChange('rTimCW', v)}
            unit="°C/W"
            step={0.1}
            min={0}
          />
          <NumField
            label="Max Junction (Tj_max)"
            value={inputs.maxTjC}
            onChange={(v) => onChange('maxTjC', v)}
            unit="°C"
            step={5}
            min={50}
          />
          <NumField
            label="Airflow Velocity"
            value={inputs.airflowMs}
            onChange={(v) => onChange('airflowMs', v)}
            unit="m/s"
            step={0.5}
            min={0}
            disabled={inputs.coolingMode === 'Natural Convection'}
          />
        </div>
      </GroupBox>

      {/* 2. Thermal Network Schematic, ΔT Waterfall & Core Telemetry */}
      <GroupBox title="Thermal Network, ΔT Waterfall & Readouts" className="shrink-0">
        <ThermalNetworkBlueprint inputs={inputs} result={result} sep={sep} />

        {/* 4 Hero Readouts */}
        <div className="mt-2.5 grid grid-cols-2 sm:grid-cols-4 gap-2">
          <ReadoutField
            label="Junction Temp (Tj)"
            value={result.junctionTempC}
            decimals={1}
            unit="°C"
            sep={sep}
            highlight={result.status === 'critical' ? 'red' : result.status === 'warn' ? 'amber' : 'emerald'}
          />
          <ReadoutField
            label="Margin to Tj_max"
            rawText={`${(result.marginToMaxTjC ?? 0) >= 0 ? '+' : ''}${formatNum(result.marginToMaxTjC ?? 0, 1, sep)} °C`}
            highlight={marginHighlight}
          />
          <ReadoutField
            label="Total Rth (Rja)"
            value={result.rJaTotalCW}
            decimals={2}
            unit="°C/W"
            sep={sep}
          />
          <ReadoutField
            label="Max Safe Power"
            value={result.maxSafePowerW}
            decimals={2}
            unit="W"
            sep={sep}
            highlight={(result.powerW ?? inputs.powerWatts ?? 0) > (result.maxSafePowerW || 0) ? 'red' : undefined}
          />
        </div>

        {/* Compact Secondary Telemetry Strip */}
        <div className="mt-2 bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded px-2.5 py-1.5 flex flex-wrap items-center justify-between gap-x-4 gap-y-1 text-[10.5px] font-mono text-slate-300">
          <span>
            Tc <strong className="text-[#fdba74]">{formatNum(result.copperTempC, 1, sep)}°C</strong>
          </span>
          <span>
            Tb <strong className="text-[#6edcd8]">{formatNum(result.boardTempC, 1, sep)}°C</strong>{' '}
            <span className="text-slate-500">(Tg {result.substrateTgC || 135}°)</span>
          </span>
          <span>
            R_via{' '}
            <strong className="text-[#f5b076]">
              {Number.isFinite(result.rViaArrayCW) ? `${formatNum(result.rViaArrayCW, 2, sep)} °C/W` : 'None'}
            </strong>
          </span>
          <span>
            R_ba <strong className="text-white">{formatNum(result.rBoardAmbCW, 2, sep)} °C/W</strong>
          </span>
          <span>
            hc/hr{' '}
            <strong className="text-sky-300">
              {formatNum(result.hConv, 1, sep)} / {formatNum(result.hRad, 1, sep)}
            </strong>{' '}
            W/m²K
          </span>
          <span>
            Flux{' '}
            <strong className="text-slate-100">
              ↑{Math.round((result.qTopFrac ?? 0.5) * 100)}% / ↓{Math.round((result.qBotFrac ?? 0.5) * 100)}%
            </strong>
          </span>
        </div>
      </GroupBox>

      {/* 3. Switchable Engineering Charts: Power Derating vs Via Array Optimization */}
      <GroupBox title="Thermal Curves & Via Array Optimization" className="flex-1 flex flex-col">
        <div className="shrink-0 flex flex-wrap items-center justify-between gap-2 mb-2">
          <div className="inline-flex rounded-md bg-[#0b1119] p-0.5 border border-[rgba(146,165,185,0.2)]">
            <button
              type="button"
              onClick={() => setChartView('derating')}
              className={`px-2.5 py-1 rounded text-[10.5px] font-mono transition-colors cursor-pointer ${
                chartView === 'derating'
                  ? 'bg-[#53d1cc]/20 text-[#6edcd8] font-semibold'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              Power Derating (Tj vs W)
            </button>
            <button
              type="button"
              onClick={() => setChartView('vias')}
              className={`px-2.5 py-1 rounded text-[10.5px] font-mono transition-colors cursor-pointer ${
                chartView === 'vias'
                  ? 'bg-[#53d1cc]/20 text-[#6edcd8] font-semibold'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              Via Optimization (Tj vs Vias)
            </button>
          </div>
          <span className="text-[10px] font-mono text-slate-400">
            {chartView === 'derating'
              ? `Active: ${formatNum(inputs.powerWatts, 2, sep)} W · P_max = ${formatNum(result.maxSafePowerW, 2, sep)} W`
              : `Active: ${inputs.thermalViaCount} vias · Saves −${formatNum(result.viaSavingsC || 0, 1, sep)}°C vs 0 vias`}
          </span>
        </div>

        <div className="flex-1 min-h-[185px] w-full bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded p-2 flex flex-col">
          <div className="relative flex-1 min-h-[160px] w-full">
            <div className="absolute inset-0">
              <ResponsiveContainer width="100%" height="100%">
                {chartView === 'derating' ? (
                  <LineChart data={powerCurve} margin={{ top: 8, right: 16, left: -12, bottom: 2 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(146,165,185,0.14)" />
                    <XAxis
                      dataKey="p"
                      type="number"
                      domain={[0, 'dataMax']}
                      tick={{ fill: '#9ca3af', fontSize: 10 }}
                      unit="W"
                    />
                    <YAxis tick={{ fill: '#9ca3af', fontSize: 10 }} unit="°" />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#10161e',
                        borderColor: 'rgba(146,165,185,0.28)',
                        fontSize: 11,
                      }}
                      labelFormatter={(l) => `Power: ${l} W`}
                    />
                    <Legend wrapperStyle={{ fontSize: 10, paddingTop: 2 }} />
                    <ReferenceLine
                      y={inputs.maxTjC}
                      stroke="#f43f5e"
                      strokeDasharray="4 4"
                      label={{ value: `Tj_max ${inputs.maxTjC}°C`, position: 'insideTopRight', fill: '#fb7185', fontSize: 9.5 }}
                    />
                    {showTgLine && (
                      <ReferenceLine
                        y={result.substrateTgC}
                        stroke="#f59e0b"
                        strokeDasharray="2 3"
                        label={{ value: `Tg ${result.substrateTgC}°C`, position: 'insideBottomRight', fill: '#fbbf24', fontSize: 9 }}
                      />
                    )}
                    {Number.isFinite(result.maxSafePowerW) && result.maxSafePowerW > 0 && (
                      <ReferenceLine
                        x={Number(result.maxSafePowerW.toFixed(2))}
                        stroke="#10b981"
                        strokeDasharray="3 3"
                        label={{ value: `P_max`, position: 'top', fill: '#34d399', fontSize: 9 }}
                      />
                    )}
                    <Line type="monotone" dataKey="tj" name="Junction Tj (°C)" stroke="#fb923c" strokeWidth={2.2} dot={false} />
                    <Line type="monotone" dataKey="tc" name="Pad Tc (°C)" stroke="#ddbb83" strokeWidth={1.6} strokeDasharray="4 2" dot={false} />
                    <Line type="monotone" dataKey="tb" name="Board Tb (°C)" stroke="#53d1cc" strokeWidth={2} dot={false} />
                    <ReferenceDot
                      x={Number((inputs.powerWatts || 0).toFixed(2))}
                      y={Number((result.junctionTempC || 0).toFixed(1))}
                      r={4.5}
                      fill="#fde047"
                      stroke="#0b1119"
                      strokeWidth={1.5}
                    />
                  </LineChart>
                ) : (
                  <LineChart data={viaCurve} margin={{ top: 8, right: 16, left: -12, bottom: 2 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(146,165,185,0.14)" />
                    <XAxis
                      dataKey="vias"
                      type="number"
                      domain={[0, 64]}
                      tick={{ fill: '#9ca3af', fontSize: 10 }}
                    />
                    <YAxis tick={{ fill: '#9ca3af', fontSize: 10 }} unit="°" />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#10161e',
                        borderColor: 'rgba(146,165,185,0.28)',
                        fontSize: 11,
                      }}
                      labelFormatter={(l) => `Thermal Vias: ${l}`}
                    />
                    <Legend wrapperStyle={{ fontSize: 10, paddingTop: 2 }} />
                    <ReferenceLine
                      y={inputs.maxTjC}
                      stroke="#f43f5e"
                      strokeDasharray="4 4"
                      label={{ value: `Tj_max ${inputs.maxTjC}°C`, position: 'insideTopRight', fill: '#fb7185', fontSize: 9.5 }}
                    />
                    <Line type="monotone" dataKey="tj" name="Junction Tj (°C)" stroke="#fb923c" strokeWidth={2.2} dot={{ r: 2.5 }} />
                    <Line type="monotone" dataKey="dTpcb" name="PCB Via Drop ΔT_pcb (°C)" stroke="#df823c" strokeWidth={1.8} strokeDasharray="4 2" dot={false} />
                    <Line type="monotone" dataKey="tb" name="Board Tb (°C)" stroke="#53d1cc" strokeWidth={1.6} dot={false} />
                    <ReferenceDot
                      x={Math.min(64, Math.max(0, inputs.thermalViaCount || 0))}
                      y={Number((result.junctionTempC || 0).toFixed(1))}
                      r={4.5}
                      fill="#6edcd8"
                      stroke="#0b1119"
                      strokeWidth={1.5}
                    />
                  </LineChart>
                )}
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      </GroupBox>
    </div>
  );
}

// ----------------------------------------------------------------------------
// 14. Embedded Resistors (IPC-2316 — Interactive Blueprint, 3 Processes, DFM & Charts)
// ----------------------------------------------------------------------------
const EMBEDDED_PROCESS_CARDS = [
  {
    id: 'Additive screened process',
    title: 'Additive PTF Paste',
    badge: '±15% (±2% trim)',
    desc: 'Carbon paste over Cu · min 15 mil',
  },
  {
    id: 'Subtractive copper nickel',
    title: 'Subtractive NiP / NiCr',
    badge: '±8% (±1% trim)',
    desc: 'Etched Cu over foil · min 5 mil',
  },
  {
    id: 'Embedded Annular Resistor',
    title: 'Annular Coaxial Ring',
    badge: 'Radial J ∝ 1/r',
    desc: 'Via-in-pad ring · min 10 mil gap',
  },
];

function ProcessMicroIcon({ id, active }) {
  const stroke = active ? '#53d1cc' : '#94a3b8';
  if (id === 'Subtractive copper nickel') {
    return (
      <svg width="44" height="22" viewBox="0 0 44 22" className="shrink-0">
        <rect x="2" y="15" width="40" height="5" rx="1" fill="#1e2d24" />
        <rect x="4" y="12.5" width="36" height="2.5" fill="#94a3b8" />
        <rect x="4" y="8.5" width="11" height="4" fill="#df823c" />
        <rect x="29" y="8.5" width="11" height="4" fill="#df823c" />
        <line x1="15" y1="6" x2="29" y2="6" stroke={stroke} strokeWidth="1.2" />
      </svg>
    );
  }
  if (id === 'Embedded Annular Resistor') {
    return (
      <svg width="44" height="22" viewBox="0 0 44 22" className="shrink-0">
        <circle cx="22" cy="11" r="9.5" fill="none" stroke="#df823c" strokeWidth="2.2" />
        <circle cx="22" cy="11" r="6.2" fill="none" stroke="#64748b" strokeWidth="4.2" />
        <circle cx="22" cy="11" r="3.4" fill="#df823c" />
        <circle cx="22" cy="11" r="1.4" fill="#0b1119" />
      </svg>
    );
  }
  return (
    <svg width="44" height="22" viewBox="0 0 44 22" className="shrink-0">
      <rect x="2" y="15" width="40" height="5" rx="1" fill="#1e2d24" />
      <rect x="4" y="11" width="11" height="4" fill="#df823c" />
      <rect x="29" y="11" width="11" height="4" fill="#df823c" />
      <path
        d="M11,11 L11,8 L15,8 L17,11 L27,11 L29,8 L33,8 L33,11 L29,11 L29,15 L15,15 L15,11 Z"
        fill="#334155"
        stroke={stroke}
        strokeWidth="0.8"
      />
    </svg>
  );
}

export function EmbeddedResistorsTab({ inputs, result, globalOpts, programOpts, onChange }) {
  const [chartView, setChartView] = useState('geometry'); // 'geometry' | 'thermal'

  const sep = programOpts.decimalSeparator;
  const units = globalOpts.units;
  const sUnit = smallLenUnit(units);
  const aUnit = smallAreaUnit(units);

  const isAnnular = result.isAnnular || inputs.processType === 'Embedded Annular Resistor';
  const isSubtractive = result.isSubtractive || inputs.processType === 'Subtractive copper nickel';
  const pm = result.processMeta || {
    shortName: inputs.processType,
    minFeatureMils: 15,
    overlapMils: 10,
    asFabTolPct: 15,
    laserTrimTolPct: 2,
    tcrPpmPerC: 150,
    sheetPresets: [10, 25, 100, 500, 1000],
  };

  const fmtLen = (mils) =>
    `${formatNum(toDisplaySmallLen(mils, units), units === 'Metric' ? 2 : 1, sep)} ${sUnit}`;

  const fmtR = (val) =>
    val >= 1000 ? `${formatNum(val / 1000, 2, sep)} kΩ` : `${formatNum(val, val >= 100 ? 1 : 2, sep)} Ω`;

  // Synthesize exact geometry to hit a common standard target resistance (33/50/75/100 Ω)
  const applyTargetResistance = (targetOhms) => {
    const rSq = Math.max(0.01, Number(inputs.sheetResistance) || 25);
    if (isAnnular) {
      const dIn = Math.max(10, Number(inputs.innerDiamMils) || 40);
      const ratio = Math.exp((2 * Math.PI * targetOhms) / rSq);
      const dOut = Math.min(1000, Math.max(dIn + 8, Number((dIn * ratio).toFixed(1))));
      onChange('outerDiamMils', dOut);
    } else {
      const w = Math.max(5, Number(inputs.widthMils) || 50);
      const reqL = Math.min(2000, Math.max(5, Number(((targetOhms / rSq) * w).toFixed(1))));
      onChange('lengthMils', reqL);
    }
  };

  // Interactive Chart Data (Geometry Sweep vs Thermal / Radial Profile)
  const chartModel = useMemo(() => {
    const rSq = Math.max(0.01, Number(inputs.sheetResistance) || 25);
    const pDens = Math.max(0.1, Number(inputs.powerDensityWPerSqIn) || 15);

    if (chartView === 'geometry') {
      if (isAnnular) {
        const dIn = Math.max(8, Number(inputs.innerDiamMils) || 40);
        const ratios = [1.2, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0, 6.0, 7.0];
        const data = ratios.map((k) => {
          const r = calcEmbeddedResistors({
            ...inputs,
            outerDiamMils: dIn * k,
            innerDiamMils: dIn,
          });
          return {
            xNum: k,
            x: `${k.toFixed(1)}×`,
            ohms: Number(r.ohms.toFixed(2)),
            crowding: Number(r.crowdingFactor.toFixed(2)),
            powerMw: Number(r.maxPowerMw.toFixed(1)),
          };
        });
        // Find nearest tick label for active ratio marker
        const nearest = data.reduce((best, pt) =>
          Math.abs(pt.xNum - result.aspectRatio) < Math.abs(best.xNum - result.aspectRatio) ? pt : best
        );
        return {
          title: 'Annular Resistance (Ω) & Inner Hotspot K_hot (×) vs D_out / D_in',
          badge: `D_in = ${fmtLen(dIn)} · Active ${formatNum(result.aspectRatio, 2, sep)}×`,
          data,
          activeX: nearest.x,
          optStart: '1.5×',
          optEnd: '4.0×',
          leftKey: 'ohms',
          leftName: 'Resistance (Ω)',
          leftColor: '#53d1cc',
          rightKey: 'crowding',
          rightName: 'Hotspot K (×)',
          rightColor: '#fb923c',
        };
      }

      const w = Math.max(5, Number(inputs.widthMils) || 50);
      const ratios = [0.25, 0.5, 1, 1.5, 2, 3, 4, 5, 7, 10, 12];
      const data = ratios.map((sq) => {
        const r = calcEmbeddedResistors({
          ...inputs,
          lengthMils: w * sq,
          widthMils: w,
        });
        return {
          xNum: sq,
          x: `${sq}×`,
          ohms: Number(r.ohms.toFixed(2)),
          powerMw: Number(r.maxPowerMw.toFixed(1)),
        };
      });
      const nearest = data.reduce((best, pt) =>
        Math.abs(pt.xNum - result.squares) < Math.abs(best.xNum - result.squares) ? pt : best
      );
      return {
        title: 'Buried Resistance (Ω) & Max Power (mW) vs Aspect Ratio (L / W)',
        badge: `${formatNum(rSq, 1, sep)} Ω/□ · Fixed W = ${fmtLen(w)}`,
        data,
        activeX: nearest.x,
        optStart: '0.5×',
        optEnd: '5×',
        leftKey: 'ohms',
        leftName: 'Resistance (Ω)',
        leftColor: '#53d1cc',
        rightKey: 'powerMw',
        rightName: 'Max Power (mW)',
        rightColor: '#ddbb83',
      };
    }

    // View 2: Thermal / Power Profile
    if (isAnnular) {
      // Exact local radial power density p(r) = p_avg * ((r_out^2 - r_in^2) / (2 * r^2 * ln(r_out/r_in)))
      const rIn = Math.max(2, (result.innerDiamMils || 40) / 2);
      const rOut = Math.max(rIn + 2, (result.outerDiamMils || 100) / 2);
      const refPavg =
        result.appliedVoltageV > 0
          ? result.appliedPowerDensityWPerSqIn
          : pDens / Math.max(1, result.crowdingFactor);
      const lnR = Math.max(1e-6, Math.log(rOut / rIn));
      const data = Array.from({ length: 13 }, (_, idx) => {
        const frac = idx / 12;
        const r = rIn + frac * (rOut - rIn);
        const factor = (rOut * rOut - rIn * rIn) / (2 * r * r * lnR);
        const localDens = refPavg * factor;
        return {
          x: `${formatNum(toDisplaySmallLen(r, units), units === 'Metric' ? 2 : 0, sep)}`,
          localDens: Number(localDens.toFixed(2)),
          avgDens: Number(refPavg.toFixed(2)),
        };
      });
      return {
        isThermalArea: true,
        isAnnularProfile: true,
        title: `Radial Power Density p(r) ∝ 1/r² across Annulus (${sUnit} radius)`,
        badge:
          result.appliedVoltageV > 0
            ? `@ V_op=${formatNum(result.appliedVoltageV, 2, sep)}V · Peak ${formatNum(result.peakInnerDensityWPerSqIn, 1, sep)} W/in²`
            : `At derated P_max · Peak K=${formatNum(result.crowdingFactor, 2, sep)}× at r_in`,
        data,
        yKey: 'localDens',
        yName: 'Local p(r) (W/in²)',
        yColor: '#fb923c',
        limitVal: pDens,
        limitLabel: `Limit ${pDens} W/in²`,
        avgVal: refPavg,
      };
    }

    // Rectangular Thermal Load Curve: P(V) = V^2 / R vs Applied Voltage
    const vMax = Math.max(0.5, result.maxVoltageV || 1.9);
    const vTop = Math.max(vMax * 1.25, (result.appliedVoltageV || 0) * 1.15);
    const steps = 12;
    const data = Array.from({ length: steps + 1 }, (_, i) => {
      const v = (vTop * i) / steps;
      const pMw = result.ohms > 0 ? ((v * v) / result.ohms) * 1000 : 0;
      return {
        vNum: v,
        x: `${v.toFixed(2)}V`,
        pMw: Number(pMw.toFixed(1)),
      };
    });
    const nearestV =
      result.appliedVoltageV > 0
        ? data.reduce((best, pt) =>
            Math.abs(pt.vNum - result.appliedVoltageV) < Math.abs(best.vNum - result.appliedVoltageV) ? pt : best
          ).x
        : null;
    return {
      isThermalArea: true,
      isAnnularProfile: false,
      title: `Joule Power Dissipation P(V) = V² / R (mW) vs Operating Voltage`,
      badge: `V_max = ${formatNum(result.maxVoltageV, 2, sep)} V · P_max = ${formatNum(result.maxPowerMw, 1, sep)} mW`,
      data,
      yKey: 'pMw',
      yName: 'Dissipated Power (mW)',
      yColor: '#f6c343',
      limitVal: Number(result.maxPowerMw.toFixed(1)),
      limitLabel: `P_max ${result.maxPowerMw.toFixed(0)}mW`,
      deratedVal: Number((result.maxPowerMw * 0.8).toFixed(1)),
      activeX: nearestV,
    };
  }, [chartView, inputs, result, units, sep, isAnnular, sUnit]);

  // Blueprint visual geometry for Plan View
  const planGeom = useMemo(() => {
    if (isAnnular) {
      const ratio = Math.max(1.15, Math.min(6, result.aspectRatio || 2.5));
      const rOutPx = 46;
      const rInPx = Math.max(11, Math.min(34, rOutPx / ratio));
      return { rOutPx, rInPx };
    }
    const ar = Math.max(0.25, Math.min(6.0, result.squares || 2));
    const maxW = 140;
    const maxH = 56;
    let rectW = maxW;
    let rectH = rectW / ar;
    if (rectH > maxH) {
      rectH = maxH;
      rectW = Math.max(24, rectH * ar);
    }
    const fullSquares = Math.min(10, Math.floor(result.squares || 1));
    const exactSq = result.squares || 1;
    const divCount = exactSq >= 1.05 && exactSq <= 10 ? Math.floor(exactSq - 0.001) : 0;
    return { rectW, rectH, divCount, exactSq, fullSquares };
  }, [isAnnular, result.aspectRatio, result.squares]);

  const utilPct = Math.max(0, result.powerUtilizationPct || 0);
  const utilBarColor =
    utilPct > 100
      ? 'bg-rose-500'
      : utilPct > 80
      ? 'bg-amber-400'
      : utilPct > 55
      ? 'bg-yellow-400'
      : 'bg-emerald-400';

  return (
    <div className="flex-1 flex flex-col gap-3">
      <GroupBox title="Embedded Resistors (IPC-2316) — Architecture & Physics">
        <div className="flex flex-col gap-3">
          {/* 1. Visual 3-Card Process Architecture Selector */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
            {EMBEDDED_PROCESS_CARDS.map((card) => {
              const active = inputs.processType === card.id;
              return (
                <button
                  key={card.id}
                  type="button"
                  onClick={() => onChange('processType', card.id)}
                  className={`text-left rounded-lg p-2 border transition flex items-center gap-2.5 ${
                    active
                      ? 'bg-[#53d1cc]/12 border-[#53d1cc]/70 shadow-[0_0_0_1px_rgba(83,209,204,0.2)]'
                      : 'bg-[#10161e] border-[rgba(146,165,185,0.18)] hover:border-[rgba(146,165,185,0.38)]'
                  }`}
                >
                  <ProcessMicroIcon id={card.id} active={active} />
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center justify-between gap-1">
                      <span className={`text-[11px] font-semibold truncate ${active ? 'text-[#6edcd8]' : 'text-slate-200'}`}>
                        {card.title}
                      </span>
                    </div>
                    <div className="text-[9.5px] font-mono text-[#ddbb83] truncate">{card.badge}</div>
                    <div className="text-[9.5px] text-slate-400 truncate">{card.desc}</div>
                  </div>
                </button>
              );
            })}
          </div>

          {/* 2. Quick Material Sheet Resistivity & Target-R Synthesizer Bar */}
          <div className="flex flex-wrap items-center justify-between gap-2 bg-[#0d131b] border border-[rgba(146,165,185,0.16)] rounded-md px-2.5 py-1.5">
            <div className="flex flex-wrap items-center gap-1">
              <span className="text-[10px] font-mono text-slate-400 mr-1">FOIL Ω/□:</span>
              {pm.sheetPresets.map((ohmsSq) => {
                const isSel = Math.abs((Number(inputs.sheetResistance) || 0) - ohmsSq) < 0.01;
                return (
                  <button
                    key={ohmsSq}
                    type="button"
                    onClick={() => onChange('sheetResistance', ohmsSq)}
                    className={`px-1.5 py-0.5 rounded text-[10px] font-mono transition border ${
                      isSel
                        ? 'bg-[#53d1cc]/20 text-[#6edcd8] border-[#53d1cc]/60 font-semibold'
                        : 'bg-[#111820] text-slate-300 border-[rgba(146,165,185,0.18)] hover:border-[#53d1cc]/40'
                    }`}
                  >
                    {ohmsSq >= 1000 ? `${ohmsSq / 1000}k` : ohmsSq}
                  </button>
                );
              })}
            </div>

            <div className="flex flex-wrap items-center gap-1">
              <span className="text-[10px] font-mono text-slate-400 mr-1">SYNTH R:</span>
              {[33, 50, 75, 100].map((targetR) => (
                <button
                  key={targetR}
                  type="button"
                  onClick={() => applyTargetResistance(targetR)}
                  title={`Auto-size ${isAnnular ? 'D_out' : 'Length L'} for ${targetR} Ω`}
                  className="px-1.5 py-0.5 rounded text-[10px] font-mono bg-[#111820] text-[#ddbb83] border border-[rgba(221,187,131,0.28)] hover:bg-[#ddbb83]/15 transition"
                >
                  {targetR}Ω
                </button>
              ))}
            </div>
          </div>

          {/* 3. Live Dual 2D CAD Blueprint: Plan View (Squares) + Section A-A (Vertical Stackup) */}
          <div className="grid grid-cols-1 xl:grid-cols-2 gap-2.5">
            {/* Left: Plan View showing exact Squares / Annular Geometry */}
            <div className="bg-[#080d14] border border-[rgba(146,165,185,0.2)] rounded-lg p-2 flex flex-col gap-1">
              <div className="flex items-center justify-between text-[10px] font-mono px-1">
                <span className="text-slate-300 font-semibold">
                  {isAnnular ? 'PLAN VIEW · COAXIAL RING' : 'PLAN VIEW · SQUARES (N = L / W)'}
                </span>
                <span className="text-[#6edcd8]">
                  {isAnnular
                    ? `N = ln(Do/Di)/2π = ${formatNum(result.squares, 3, sep)}□`
                    : `R = ${formatNum(result.sheetRes, 0, sep)} × ${formatNum(result.squares, 2, sep)}□ = ${fmtR(result.ohms)}`}
                </span>
              </div>

              <svg viewBox="0 0 280 116" className="w-full h-[112px]">
                <defs>
                  <radialGradient id="embAnnHeat" cx="50%" cy="50%" r="50%">
                    <stop offset="28%" stopColor="#fb923c" stopOpacity="0.82" />
                    <stop offset="65%" stopColor="#53d1cc" stopOpacity="0.32" />
                    <stop offset="100%" stopColor="#334155" stopOpacity="0.65" />
                  </radialGradient>
                </defs>

                {isAnnular ? (
                  <>
                    {/* Outer Copper Ring */}
                    <circle cx="105" cy="58" r={planGeom.rOutPx + 8} fill="#df823c" fillOpacity="0.88" />
                    {/* Active Resistive Annulus with Radial Current Crowding Gradient */}
                    <circle cx="105" cy="58" r={planGeom.rOutPx} fill="url(#embAnnHeat)" stroke="#94a3b8" strokeWidth="1" />
                    {/* Inner Copper Pad & Via Bore */}
                    <circle cx="105" cy="58" r={planGeom.rInPx} fill="#df823c" stroke="#fef08a" strokeWidth="1" />
                    <circle cx="105" cy="58" r={Math.max(4, planGeom.rInPx * 0.42)} fill="#080d14" stroke="#e5ba56" strokeWidth="1" />

                    {/* 8 Radial Current Arrows J(r) ∝ 1/r */}
                    {[0, 45, 90, 135, 180, 225, 270, 315].map((deg) => {
                      const rad = (deg * Math.PI) / 180;
                      const r1 = planGeom.rInPx + 3;
                      const r2 = planGeom.rOutPx - 4;
                      return (
                        <line
                          key={deg}
                          x1={105 + Math.cos(rad) * r1}
                          y1={58 + Math.sin(rad) * r1}
                          x2={105 + Math.cos(rad) * r2}
                          y2={58 + Math.sin(rad) * r2}
                          stroke="#fde047"
                          strokeWidth="1.1"
                          strokeDasharray="3 2"
                        />
                      );
                    })}

                    {/* Callout Specs on Right Side */}
                    <text x="172" y="24" fill="#6edcd8" fontSize="9.5" fontFamily="monospace">
                      D_out = {fmtLen(result.outerDiamMils)}
                    </text>
                    <text x="172" y="40" fill="#f6c343" fontSize="9.5" fontFamily="monospace">
                      D_in  = {fmtLen(result.innerDiamMils)}
                    </text>
                    <text x="172" y="56" fill="#cbd5e1" fontSize="9" fontFamily="monospace">
                      Gap   = {fmtLen(result.radialGapMils)}
                    </text>
                    <text x="172" y="74" fill="#fb923c" fontSize="9.5" fontFamily="monospace" fontWeight="bold">
                      Hotspot K = {formatNum(result.crowdingFactor, 2, sep)}×
                    </text>
                    <text x="172" y="88" fill="#94a3b8" fontSize="8" fontFamily="monospace">
                      Peak p(r_in) = K · p_avg
                    </text>
                    <text x="172" y="102" fill="#94a3b8" fontSize="8" fontFamily="monospace">
                      J_in / J_out = {formatNum(result.aspectRatio, 2, sep)}×
                    </text>
                  </>
                ) : (
                  (() => {
                    const cx = 140;
                    const cy = 54;
                    const x0 = cx - planGeom.rectW / 2;
                    const y0 = cy - planGeom.rectH / 2;
                    const padW = 28;
                    const ovW = isSubtractive ? 0 : 9;
                    const stepPx = planGeom.rectW / Math.max(0.05, planGeom.exactSq);
                    return (
                      <>
                        {/* Left & Right Copper Electrode Pads */}
                        <rect x={x0 - padW} y={y0 - 6} width={padW} height={planGeom.rectH + 12} rx="2" fill="#df823c" />
                        <rect x={x0 + planGeom.rectW} y={y0 - 6} width={padW} height={planGeom.rectH + 12} rx="2" fill="#df823c" />
                        {/* Via Landing Dots on Pads */}
                        <circle cx={x0 - padW + 9} cy={cy} r="4.5" fill="#e5ba56" stroke="#080d14" strokeWidth="1.2" />
                        <circle cx={x0 + planGeom.rectW + padW - 9} cy={cy} r="4.5" fill="#e5ba56" stroke="#080d14" strokeWidth="1.2" />

                        {/* Stepped Termination Overlap Zones (Additive Only) */}
                        {!isSubtractive && (
                          <>
                            <rect x={x0 - ovW} y={y0} width={ovW} height={planGeom.rectH} fill="#7d563c" stroke="#ddbb83" strokeWidth="0.6" />
                            <rect x={x0 + planGeom.rectW} y={y0} width={ovW} height={planGeom.rectH} fill="#7d563c" stroke="#ddbb83" strokeWidth="0.6" />
                          </>
                        )}

                        {/* Active Buried Resistive Strip */}
                        <rect
                          x={x0}
                          y={y0}
                          width={planGeom.rectW}
                          height={planGeom.rectH}
                          fill={isSubtractive ? '#7c8796' : '#252c38'}
                          stroke="#53d1cc"
                          strokeWidth="1.1"
                        />

                        {/* Live Unit-Square Divisions (□1, □2, ...) */}
                        {planGeom.divCount > 0 &&
                          Array.from({ length: planGeom.divCount }, (_, idx) => {
                            const dx = x0 + (idx + 1) * stepPx;
                            return (
                              <line
                                key={idx}
                                x1={dx}
                                y1={y0}
                                x2={dx}
                                y2={y0 + planGeom.rectH}
                                stroke={isSubtractive ? '#0f172a' : '#6edcd8'}
                                strokeWidth="1"
                                strokeDasharray="3 2"
                              />
                            );
                          })}
                        {planGeom.exactSq >= 1 && planGeom.exactSq <= 6 &&
                          Array.from({ length: Math.floor(planGeom.exactSq) }, (_, idx) => (
                            <text
                              key={idx}
                              x={x0 + (idx + 0.5) * stepPx}
                              y={cy + 3.5}
                              textAnchor="middle"
                              fill={isSubtractive ? '#0f172a' : '#cbd5e1'}
                              fontSize="9"
                              fontFamily="monospace"
                              fontWeight="bold"
                            >
                              □{idx + 1}
                            </text>
                          ))}
                        {(planGeom.exactSq < 1 || planGeom.exactSq > 6) && (
                          <text
                            x={cx}
                            y={cy + 3.5}
                            textAnchor="middle"
                            fill={isSubtractive ? '#0f172a' : '#e2e8f0'}
                            fontSize="9.5"
                            fontFamily="monospace"
                            fontWeight="bold"
                          >
                            {formatNum(planGeom.exactSq, 2, sep)} sq
                          </text>
                        )}

                        {/* Current Flow Arrow I -> above strip */}
                        <line x1={x0 - 16} y1={14} x2={x0 + planGeom.rectW + 14} y2={14} stroke="#f6c343" strokeWidth="1.2" />
                        <polygon
                          points={`${x0 + planGeom.rectW + 18},14 ${x0 + planGeom.rectW + 11},11 ${x0 + planGeom.rectW + 11},17`}
                          fill="#f6c343"
                        />
                        <text x={cx} y={11} textAnchor="middle" fill="#f6c343" fontSize="8.5" fontFamily="monospace">
                          Current I → {isSubtractive ? '(Cu etched window)' : `(+${pm.overlapMils} mil Cu overlap)`}
                        </text>

                        {/* Dimension L (Bottom) */}
                        <line x1={x0} y1={y0 + planGeom.rectH + 14} x2={x0 + planGeom.rectW} y2={y0 + planGeom.rectH + 14} stroke="#6edcd8" strokeWidth="1" />
                        <line x1={x0} y1={y0 + planGeom.rectH + 9} x2={x0} y2={y0 + planGeom.rectH + 18} stroke="#6edcd8" strokeWidth="1" />
                        <line x1={x0 + planGeom.rectW} y1={y0 + planGeom.rectH + 9} x2={x0 + planGeom.rectW} y2={y0 + planGeom.rectH + 18} stroke="#6edcd8" strokeWidth="1" />
                        <text x={cx} y={y0 + planGeom.rectH + 26} textAnchor="middle" fill="#6edcd8" fontSize="9" fontFamily="monospace">
                          L = {fmtLen(result.lengthMils)}
                        </text>

                        {/* Dimension W (Right Margin) */}
                        <line x1={x0 + planGeom.rectW + padW + 8} y1={y0} x2={x0 + planGeom.rectW + padW + 8} y2={y0 + planGeom.rectH} stroke="#ddbb83" strokeWidth="1" />
                        <line x1={x0 + planGeom.rectW + padW + 4} y1={y0} x2={x0 + planGeom.rectW + padW + 12} y2={y0} stroke="#ddbb83" strokeWidth="1" />
                        <line x1={x0 + planGeom.rectW + padW + 4} y1={y0 + planGeom.rectH} x2={x0 + planGeom.rectW + padW + 12} y2={y0 + planGeom.rectH} stroke="#ddbb83" strokeWidth="1" />
                        <text x={x0 + planGeom.rectW + padW + 15} y={cy + 3} fill="#ddbb83" fontSize="8.5" fontFamily="monospace">
                          W
                        </text>
                        <text x={x0 + planGeom.rectW + padW + 15} y={cy + 13} fill="#cbd5e1" fontSize="7.5" fontFamily="monospace">
                          {formatNum(toDisplaySmallLen(result.widthMils, units), units === 'Metric' ? 2 : 0, sep)}
                        </text>
                      </>
                    );
                  })()
                )}
              </svg>
            </div>

            {/* Right: Vertical Stackup Cross-Section A-A (IPC-2316 Layer Anatomy) */}
            <div className="bg-[#080d14] border border-[rgba(146,165,185,0.2)] rounded-lg p-2 flex flex-col gap-1">
              <div className="flex items-center justify-between text-[10px] font-mono px-1">
                <span className="text-slate-300 font-semibold">SECTION A-A · 4-LAYER STACKUP</span>
                <span className="text-[#ddbb83]">{pm.shortName}</span>
              </div>

              <svg viewBox="0 0 280 116" className="w-full h-[112px]">
                {/* Horizontal Stackup Bands */}
                <rect x="46" y="18" width="222" height="28" fill="rgba(107,127,88,0.22)" stroke="rgba(146,165,185,0.16)" strokeWidth="0.6" />
                <rect x="46" y="54" width="222" height="26" fill="rgba(52,76,61,0.52)" stroke="rgba(146,165,185,0.16)" strokeWidth="0.6" />
                <rect x="46" y="80" width="222" height="7" fill="#b0642c" />

                {/* Left Layer Labels */}
                <text x="41" y="17" textAnchor="end" fill="#e5ba56" fontSize="8" fontFamily="monospace">L1 Cu</text>
                <text x="41" y="34" textAnchor="end" fill="#a3be8c" fontSize="7.5" fontFamily="monospace">Prepreg</text>
                <text x="41" y="53" textAnchor="end" fill="#6edcd8" fontSize="8" fontFamily="monospace" fontWeight="bold">L2 Film</text>
                <text x="41" y="70" textAnchor="end" fill="#94a3b8" fontSize="7.5" fontFamily="monospace">Core</text>
                <text x="41" y="86" textAnchor="end" fill="#df823c" fontSize="8" fontFamily="monospace">L4 GND</text>

                {isAnnular ? (
                  <>
                    {/* Central Plated Through-Via */}
                    <rect x="145" y="12" width="12" height="75" fill="#df823c" />
                    <rect x="149" y="12" width="4" height="75" fill="#080d14" />
                    <rect x="139" y="12" width="24" height="5" fill="#e5ba56" />
                    {/* L2 Inner & Outer Cu Rings */}
                    <rect x="137" y="46" width="28" height="8" fill="#df823c" />
                    <rect x="88" y="46" width="18" height="8" fill="#df823c" />
                    <rect x="196" y="46" width="46" height="8" fill="#df823c" />
                    {/* Radial Resistive Annulus on Left & Right of Via */}
                    <rect x="104" y="48" width="35" height="6" fill="#334155" stroke="#fb923c" strokeWidth="0.9" />
                    <rect x="163" y="48" width="35" height="6" fill="#334155" stroke="#fb923c" strokeWidth="0.9" />
                    {/* Right Blind Microvia to L1 */}
                    <polygon points="222,18 234,18 231,46 225,46" fill="#df823c" />
                    <rect x="220" y="13" width="46" height="5" fill="#e5ba56" />
                    <text x="157" y="103" textAnchor="middle" fill="#cbd5e1" fontSize="8" fontFamily="monospace">
                      Current enters Central Via (D_in) → radiates to Outer Ring (D_out)
                    </text>
                  </>
                ) : isSubtractive ? (
                  <>
                    {/* L1 Outer Traces & Tapered Laser Blind Microvias */}
                    <rect x="48" y="13" width="46" height="5" fill="#e5ba56" />
                    <rect x="220" y="13" width="46" height="5" fill="#e5ba56" />
                    <polygon points="80,18 92,18 89,45 83,45" fill="#df823c" />
                    <polygon points="222,18 234,18 231,45 225,45" fill="#df823c" />
                    {/* Continuous NiP/NiCr Foil UNDERNEATH both copper electrodes */}
                    <rect x="74" y="50.5" width="166" height="3.5" fill="#94a3b8" />
                    {/* Chemically Etched Copper Electrodes ON TOP with beveled etch edges */}
                    <polygon points="74,44 122,44 126,50.5 74,50.5" fill="#df823c" />
                    <polygon points="192,44 240,44 240,50.5 188,50.5" fill="#df823c" />
                    {/* Etched Window Callout */}
                    <line x1="126" y1="38" x2="188" y2="38" stroke="#6edcd8" strokeWidth="1" />
                    <text x="157" y="34" textAnchor="middle" fill="#6edcd8" fontSize="8" fontFamily="monospace">
                      Etched Cu Window = L
                    </text>
                    <text x="157" y="103" textAnchor="middle" fill="#cbd5e1" fontSize="8" fontFamily="monospace">
                      Continuous NiP/NiCr foil sits UNDER etched Cu electrodes (no step)
                    </text>
                  </>
                ) : (
                  <>
                    {/* L1 Outer Traces & Tapered Laser Blind Microvias */}
                    <rect x="48" y="13" width="46" height="5" fill="#e5ba56" />
                    <rect x="220" y="13" width="46" height="5" fill="#e5ba56" />
                    <polygon points="80,18 92,18 89,46 83,46" fill="#df823c" />
                    <polygon points="222,18 234,18 231,46 225,46" fill="#df823c" />
                    {/* L2 Copper Electrodes ON BOTTOM */}
                    <rect x="74" y="46" width="50" height="8" fill="#df823c" />
                    <rect x="190" y="46" width="50" height="8" fill="#df823c" />
                    {/* Stepped Screen-Printed PTF Paste climbing UP & OVER both Cu pads */}
                    <path
                      d="M110,46 L110,41 L124,41 L130,47 L184,47 L190,41 L204,41 L204,46 L190,46 L190,54 L124,54 L124,46 Z"
                      fill="#2e3645"
                      stroke="#94a3b8"
                      strokeWidth="0.9"
                    />
                    <rect x="110" y="40" width="14" height="2.8" fill="#b07a52" />
                    <rect x="190" y="40" width="14" height="2.8" fill="#b07a52" />
                    <text x="157" y="34" textAnchor="middle" fill="#f6c343" fontSize="8" fontFamily="monospace">
                      Stepped PTF Overlap over Cu Pads
                    </text>
                    <text x="157" y="103" textAnchor="middle" fill="#cbd5e1" fontSize="8" fontFamily="monospace">
                      Carbon paste screen-printed OVER etched Cu pads, laminated under prepreg
                    </text>
                  </>
                )}
              </svg>
            </div>
          </div>

          {/* 4. Compact Parameters Row (5 Engineering Inputs) */}
          <div className="grid grid-cols-2 sm:grid-cols-3 xl:grid-cols-5 gap-2">
            <NumField
              label="Sheet R"
              value={inputs.sheetResistance}
              onChange={(v) => onChange('sheetResistance', v)}
              unit="Ω/□"
              step={5}
            />
            {isAnnular ? (
              <>
                <NumField
                  label="Outer D_out"
                  value={Number(toDisplaySmallLen(inputs.outerDiamMils, units).toFixed(2))}
                  onChange={(v) => onChange('outerDiamMils', fromDisplaySmallLen(v, units))}
                  unit={sUnit}
                />
                <NumField
                  label="Inner D_in"
                  value={Number(toDisplaySmallLen(inputs.innerDiamMils, units).toFixed(2))}
                  onChange={(v) => onChange('innerDiamMils', fromDisplaySmallLen(v, units))}
                  unit={sUnit}
                />
              </>
            ) : (
              <>
                <NumField
                  label="Length (L)"
                  value={Number(toDisplaySmallLen(inputs.lengthMils, units).toFixed(2))}
                  onChange={(v) => onChange('lengthMils', fromDisplaySmallLen(v, units))}
                  unit={sUnit}
                />
                <NumField
                  label="Width (W)"
                  value={Number(toDisplaySmallLen(inputs.widthMils, units).toFixed(2))}
                  onChange={(v) => onChange('widthMils', fromDisplaySmallLen(v, units))}
                  unit={sUnit}
                />
              </>
            )}
            <NumField
              label="Power Limit"
              value={inputs.powerDensityWPerSqIn ?? 15}
              onChange={(v) => onChange('powerDensityWPerSqIn', v)}
              unit="W/in²"
              step={1}
            />
            <NumField
              label="Operating V"
              value={inputs.appliedVoltageV ?? 0}
              onChange={(v) => onChange('appliedVoltageV', Math.max(0, v))}
              unit="V_rms"
              step={0.1}
            />
          </div>

          {/* 5. Primary Readouts Grid */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
            <ReadoutField
              label="Resistance (R)"
              value={result.ohms}
              decimals={3}
              unit="Ω"
              sep={sep}
              highlight="emerald"
            />
            <ReadoutField
              label="Number of Squares"
              value={result.squares}
              decimals={3}
              unit="sq"
              sep={sep}
            />
            <ReadoutField
              label="Active Area"
              value={toDisplayAreaSmall(result.areaSqMils, units)}
              decimals={units === 'Metric' ? 4 : 2}
              unit={aUnit}
              sep={sep}
            />
            <ReadoutField
              label={`Max Power (${formatNum(result.powerDensityWPerSqIn, 0, sep)} W/in²)`}
              value={result.maxPowerMw}
              decimals={2}
              unit="mW"
              sep={sep}
              highlight="amber"
            />
          </div>

          {/* 6. Electrical Envelope, Tolerance Window & Thermal Utilization Bar */}
          <div className="grid grid-cols-1 xl:grid-cols-12 gap-2.5 bg-[#0d131b] border border-[rgba(146,165,185,0.18)] rounded-lg p-2.5 text-[10.5px] font-mono">
            <div className="xl:col-span-7 flex flex-wrap items-center gap-x-4 gap-y-1 text-slate-300">
              <span>
                <span className="text-slate-500">V_max:</span>{' '}
                <strong className="text-[#6edcd8]">{formatNum(result.maxVoltageV, 2, sep)} V</strong>
              </span>
              <span>
                <span className="text-slate-500">I_max:</span>{' '}
                <strong className="text-[#6edcd8]">{formatNum(result.maxCurrentMa, 1, sep)} mA</strong>
              </span>
              <span>
                <span className="text-slate-500">As-Fab (±{pm.asFabTolPct}%):</span>{' '}
                <strong className="text-slate-200">
                  {fmtR(result.rMinAsFab)} – {fmtR(result.rMaxAsFab)}
                </strong>
              </span>
              <span>
                <span className="text-slate-500">Trim (±{pm.laserTrimTolPct}%):</span>{' '}
                <strong className="text-[#ddbb83]">
                  {fmtR(result.rMinTrim)} – {fmtR(result.rMaxTrim)}
                </strong>
              </span>
            </div>

            <div className="xl:col-span-5 flex flex-col justify-center gap-1">
              <div className="flex items-center justify-between text-[10px]">
                <span className="text-slate-400">
                  {result.appliedVoltageV > 0
                    ? `LOAD @ ${formatNum(result.appliedVoltageV, 2, sep)}V (${formatNum(result.appliedCurrentMa, 1, sep)} mA)`
                    : 'THERMAL LOAD (SET V_rms TO CHECK)'}
                </span>
                <span
                  className={
                    utilPct > 100
                      ? 'text-rose-400 font-bold'
                      : utilPct > 80
                      ? 'text-amber-300 font-bold'
                      : 'text-emerald-300 font-semibold'
                  }
                >
                  {formatNum(result.appliedPowerMw, 1, sep)} / {formatNum(result.maxPowerMw, 1, sep)} mW ({formatNum(utilPct, 0, sep)}%)
                </span>
              </div>
              <div className="w-full h-1.5 rounded-full bg-slate-800 overflow-hidden">
                <div
                  className={`h-full rounded-full transition-all duration-300 ${utilBarColor}`}
                  style={{ width: `${Math.min(100, utilPct)}%` }}
                />
              </div>
            </div>
          </div>
        </div>
      </GroupBox>

      {/* 7. Context-Adaptive Interactive Engineering Chart (Geometry Sweep vs Thermal Profile) */}
      <section className="flex-1 min-h-[230px] flex flex-col bg-[#111820] border border-[rgba(146,165,185,0.2)] rounded-xl overflow-hidden shadow-sm">
        <div className="shrink-0 px-3 py-2 bg-[#10161e] border-b border-[rgba(146,165,185,0.16)] flex flex-wrap items-center justify-between gap-2">
          <div className="min-w-0">
            <div className="text-[11.5px] font-semibold text-[#eceae4] truncate">
              {chartModel.title}
            </div>
            <div className="text-[10px] font-mono text-slate-400">{chartModel.badge}</div>
          </div>

          <div className="flex items-center gap-1.5">
            <button
              type="button"
              onClick={() => setChartView('geometry')}
              className={`px-2 py-0.5 rounded text-[10px] font-mono transition border ${
                chartView === 'geometry'
                  ? 'bg-[#53d1cc]/20 text-[#6edcd8] border-[#53d1cc]/60 font-semibold'
                  : 'bg-[#0b1119] text-slate-400 border-[rgba(146,165,185,0.18)] hover:text-slate-200'
              }`}
            >
              Geometry Sweep
            </button>
            <button
              type="button"
              onClick={() => setChartView('thermal')}
              className={`px-2 py-0.5 rounded text-[10px] font-mono transition border ${
                chartView === 'thermal'
                  ? 'bg-[#ddbb83]/20 text-[#f6c343] border-[#ddbb83]/60 font-semibold'
                  : 'bg-[#0b1119] text-slate-400 border-[rgba(146,165,185,0.18)] hover:text-slate-200'
              }`}
            >
              {isAnnular ? 'Radial p(r) Profile' : 'Power P(V) Curve'}
            </button>
          </div>
        </div>

        {/* Explicit Color Key Bar above Chart */}
        <div className="shrink-0 px-3 pt-1.5 flex flex-wrap items-center gap-3 text-[10px] font-mono text-slate-400">
          {chartModel.isThermalArea ? (
            <>
              <span className="inline-flex items-center gap-1.5">
                <span className="w-2.5 h-0.5 rounded" style={{ backgroundColor: chartModel.yColor }} />
                {chartModel.yName}
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="w-2.5 h-0.5 border-t border-dashed border-rose-400" />
                {chartModel.limitLabel}
              </span>
              {!chartModel.isAnnularProfile && (
                <span className="inline-flex items-center gap-1.5">
                  <span className="w-2.5 h-0.5 border-t border-dashed border-amber-400" />
                  80% Safe Derating
                </span>
              )}
            </>
          ) : (
            <>
              <span className="inline-flex items-center gap-1.5">
                <span className="w-2.5 h-2 rounded-sm" style={{ backgroundColor: chartModel.leftColor }} />
                {chartModel.leftName}
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="w-2.5 h-2 rounded-sm" style={{ backgroundColor: chartModel.rightColor }} />
                {chartModel.rightName}
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="w-2.5 h-2 rounded-sm bg-[#53d1cc]/20 border border-[#53d1cc]/40" />
                IPC-2316 Optimal Zone
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="w-2.5 h-0.5 border-t border-dashed border-emerald-400" />
                Active Design
              </span>
            </>
          )}
        </div>

        <div className="flex-1 min-h-[175px] px-2 pb-2 pt-1">
          <ResponsiveContainer width="100%" height="100%">
            {chartModel.isThermalArea ? (
              <AreaChart data={chartModel.data} margin={{ top: 8, right: 16, left: 4, bottom: 2 }}>
                <defs>
                  <linearGradient id="embThermalFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor={chartModel.yColor} stopOpacity={0.42} />
                    <stop offset="95%" stopColor={chartModel.yColor} stopOpacity={0.03} />
                  </linearGradient>
                </defs>
                <CartesianGrid stroke="rgba(146,165,185,0.12)" strokeDasharray="3 3" />
                <XAxis dataKey="x" tick={{ fill: '#94a3b8', fontSize: 10 }} stroke="rgba(146,165,185,0.22)" />
                <YAxis tick={{ fill: '#94a3b8', fontSize: 10 }} stroke="rgba(146,165,185,0.22)" width={44} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0b1119',
                    borderColor: 'rgba(83,209,204,0.35)',
                    borderRadius: 8,
                    fontSize: 11,
                  }}
                />
                <ReferenceLine
                  y={chartModel.limitVal}
                  stroke="#f87171"
                  strokeDasharray="4 3"
                  label={{ value: chartModel.limitLabel, position: 'insideTopRight', fill: '#fca5a5', fontSize: 10 }}
                />
                {!chartModel.isAnnularProfile && chartModel.deratedVal > 0 && (
                  <ReferenceLine y={chartModel.deratedVal} stroke="#fbbf24" strokeDasharray="3 3" />
                )}
                {chartModel.isAnnularProfile && chartModel.avgVal > 0 && (
                  <ReferenceLine
                    y={chartModel.avgVal}
                    stroke="#53d1cc"
                    strokeDasharray="3 3"
                    label={{ value: `p_avg`, position: 'insideBottomRight', fill: '#6edcd8', fontSize: 10 }}
                  />
                )}
                {chartModel.activeX && (
                  <ReferenceLine
                    x={chartModel.activeX}
                    stroke="#34d399"
                    strokeDasharray="4 3"
                    label={{ value: 'V_op', position: 'insideTopLeft', fill: '#6ee7b7', fontSize: 10 }}
                  />
                )}
                <Area
                  type="monotone"
                  dataKey={chartModel.yKey}
                  name={chartModel.yName}
                  stroke={chartModel.yColor}
                  strokeWidth={2}
                  fill="url(#embThermalFill)"
                />
              </AreaChart>
            ) : (
              <LineChart data={chartModel.data} margin={{ top: 8, right: 12, left: 4, bottom: 2 }}>
                <CartesianGrid stroke="rgba(146,165,185,0.12)" strokeDasharray="3 3" />
                <XAxis dataKey="x" tick={{ fill: '#94a3b8', fontSize: 10 }} stroke="rgba(146,165,185,0.22)" />
                <YAxis
                  yAxisId="left"
                  tick={{ fill: chartModel.leftColor, fontSize: 10 }}
                  stroke="rgba(83,209,204,0.3)"
                  width={44}
                />
                <YAxis
                  yAxisId="right"
                  orientation="right"
                  tick={{ fill: chartModel.rightColor, fontSize: 10 }}
                  stroke="rgba(221,187,131,0.3)"
                  width={44}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0b1119',
                    borderColor: 'rgba(83,209,204,0.35)',
                    borderRadius: 8,
                    fontSize: 11,
                  }}
                />
                <ReferenceArea
                  yAxisId="left"
                  x1={chartModel.optStart}
                  x2={chartModel.optEnd}
                  fill="#53d1cc"
                  fillOpacity={0.07}
                />
                {chartModel.activeX && (
                  <ReferenceLine
                    yAxisId="left"
                    x={chartModel.activeX}
                    stroke="#34d399"
                    strokeDasharray="4 3"
                    label={{ value: 'Active', position: 'insideTopRight', fill: '#6ee7b7', fontSize: 10 }}
                  />
                )}
                <Line
                  yAxisId="left"
                  type="monotone"
                  dataKey={chartModel.leftKey}
                  name={chartModel.leftName}
                  stroke={chartModel.leftColor}
                  strokeWidth={2}
                  dot={{ r: 2.5 }}
                />
                <Line
                  yAxisId="right"
                  type="monotone"
                  dataKey={chartModel.rightKey}
                  name={chartModel.rightName}
                  stroke={chartModel.rightColor}
                  strokeWidth={2}
                  dot={{ r: 2.5 }}
                />
              </LineChart>
            )}
          </ResponsiveContainer>
        </div>
      </section>
    </div>
  );
}

// ----------------------------------------------------------------------------
// 15. Planar Inductors (Modified Wheeler Spiral / Meander, L, Q, SRF)
// ----------------------------------------------------------------------------
export function PlanarInductorsTab({ inputs, result, globalOpts, programOpts, onChange }) {
  const sep = programOpts.decimalSeparator;
  const units = globalOpts.units;
  const sUnit = smallLenUnit(units);

  return (
    <div className="grid grid-cols-1 2xl:grid-cols-2 gap-3">
      <GroupBox title="Planar Coil Geometry (Modified Wheeler)">
        <div className="grid grid-cols-2 gap-2.5">
          <SelectField
            label="Inductor Geometry"
            value={inputs.geometry}
            onChange={(v) => onChange('geometry', v)}
            options={[
              'Square Spiral',
              'Hexagonal Spiral',
              'Octagonal Spiral',
              'Circular Spiral',
              'Meander Line',
            ]}
            className="col-span-2"
          />
          <NumField
            label="Number of Turns (N)"
            value={inputs.turns}
            onChange={(v) => onChange('turns', Math.max(1, Math.min(25, v)))}
            step={1}
          />
          <NumField
            label="Outer Diameter (D_out)"
            value={Number(toDisplaySmallLen(inputs.outerDiamMils, units).toFixed(2))}
            onChange={(v) => onChange('outerDiamMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Trace Width (W)"
            value={Number(toDisplaySmallLen(inputs.traceWidthMils, units).toFixed(3))}
            onChange={(v) => onChange('traceWidthMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Turn Spacing (S)"
            value={Number(toDisplaySmallLen(inputs.traceSpacingMils, units).toFixed(3))}
            onChange={(v) => onChange('traceSpacingMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Operating Frequency"
            value={inputs.freqMHz}
            onChange={(v) => onChange('freqMHz', v)}
            unit="MHz"
            step={10}
            className="col-span-2"
          />
        </div>
      </GroupBox>

      <GroupBox
        title="Inductance, Quality Factor (Q) & SRF"
        badge={result.geomClamped ? `D_out expanded → ${formatNum(toDisplaySmallLen(result.outerDiamMils, units), 1, sep)} ${sUnit}` : undefined}
      >
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
          <ReadoutField
            label="Inductance (nH)"
            value={result.inductanceNh}
            decimals={2}
            unit="nH"
            sep={sep}
            highlight="emerald"
          />
          <ReadoutField
            label="Inductance (µH)"
            value={result.inductanceUh}
            decimals={4}
            unit="µH"
            sep={sep}
          />
          <ReadoutField
            label="Quality Factor (Q)"
            value={result.qFactor}
            decimals={2}
            sep={sep}
            highlight={result.qFactor < 10 ? 'amber' : 'emerald'}
          />
          <ReadoutField
            label="Self-Resonant Freq (SRF)"
            value={result.srfMHz}
            decimals={1}
            unit="MHz"
            sep={sep}
            highlight={result.status === 'critical' ? 'red' : 'default'}
          />
          <ReadoutField
            label="Parasitic Cap (Cp)"
            value={result.parasiticCapPf}
            decimals={3}
            unit="pF"
            sep={sep}
          />
          <ReadoutField
            label="Fill Ratio (ρ)"
            value={result.fillRatio}
            decimals={3}
            sep={sep}
          />
          <ReadoutField
            label="DC / AC Resistance"
            rawText={`${formatNum(result.rDcOhms, 3, sep)} / ${formatNum(result.rAcOhms, 3, sep)} Ω`}
          />
          <ReadoutField
            label="Inner Diam (D_in)"
            value={toDisplaySmallLen(result.innerDiamMils, units)}
            decimals={1}
            unit={sUnit}
            sep={sep}
          />
          <ReadoutField
            label="Total Trace Length"
            value={units === 'Metric' ? result.totalLengthMm : result.totalLengthIn}
            decimals={2}
            unit={units === 'Metric' ? 'mm' : 'in'}
            sep={sep}
          />
        </div>
      </GroupBox>
    </div>
  );
}

// ----------------------------------------------------------------------------
// 16. PPM-XTAL Calculator — Error Budget, Protocol Matrix, Load Cap & 3D Lab
// ----------------------------------------------------------------------------
const XTAL_PRESETS = [
  {
    label: '16 MHz MCU',
    patch: { nominalFreq: 16, freqUnit: 'MHz', ppmTolerance: 20, tempDriftPpm: 15, agingPpmYr: 3, years: 5, loadCapPf: 18, strayCapPf: 3 },
  },
  {
    label: '32.768 kHz RTC',
    patch: { nominalFreq: 32.768, freqUnit: 'KHz', ppmTolerance: 20, tempDriftPpm: 25, agingPpmYr: 3, years: 5, loadCapPf: 12.5, strayCapPf: 2.5 },
  },
  {
    label: '25 MHz Ethernet',
    patch: { nominalFreq: 25, freqUnit: 'MHz', ppmTolerance: 15, tempDriftPpm: 20, agingPpmYr: 2, years: 5, loadCapPf: 12, strayCapPf: 3 },
  },
  {
    label: '32 MHz BLE RF',
    patch: { nominalFreq: 32, freqUnit: 'MHz', ppmTolerance: 10, tempDriftPpm: 15, agingPpmYr: 2, years: 5, loadCapPf: 8, strayCapPf: 2 },
  },
  {
    label: '24 MHz USB HS',
    patch: { nominalFreq: 24, freqUnit: 'MHz', ppmTolerance: 30, tempDriftPpm: 30, agingPpmYr: 3, years: 5, loadCapPf: 10, strayCapPf: 3 },
  },
  {
    label: '26 MHz GPS TCXO',
    patch: { nominalFreq: 26, freqUnit: 'MHz', ppmTolerance: 0.5, tempDriftPpm: 1.5, agingPpmYr: 0.5, years: 5, loadCapPf: 10, strayCapPf: 2 },
  },
];

export function PpmXtalTab({ inputs, result, programOpts, onChange }) {
  const sep = programOpts.decimalSeparator;
  const [chartMode, setChartMode] = useState('life'); // 'life' | 'load'

  const unitScale = inputs.freqUnit === 'MHz' ? 1e6 : inputs.freqUnit === 'KHz' ? 1e3 : 1;
  const minFreqDisp = result.minFreqHz / unitScale;
  const maxFreqDisp = result.maxFreqHz / unitScale;

  const initPct = Math.max(0, Math.min(100, result.initSharePct ?? 0));
  const tempPct = Math.max(0, Math.min(100, result.tempSharePct ?? 0));
  const agingPct = Math.max(0, Math.min(100, result.agingSharePct ?? 0));

  const fmtHzClean = (hz) => {
    if (!Number.isFinite(hz)) return '—';
    if (Math.abs(hz) >= 1e3) return `${formatNum(hz / 1e3, 3, sep)} kHz`;
    return `${formatNum(hz, 2, sep)} Hz`;
  };

  const handleLifeChartClick = (state) => {
    const yr = state?.activePayload?.[0]?.payload?.year;
    if (Number.isFinite(yr)) {
      onChange('years', yr);
    }
  };

  return (
    <div className="flex flex-col gap-3 flex-1 min-h-0">
      {/* TOP: Crystal Specification + Quick Industry Presets */}
      <GroupBox title="Crystal Oscillator Specification & Pierce Circuit Inputs">
        <div className="flex flex-wrap items-center justify-between gap-1.5 mb-2.5 pb-2 border-b border-[rgba(146,165,185,0.14)]">
          <div className="flex flex-wrap items-center gap-1">
            {XTAL_PRESETS.map((p) => {
              const active =
                Math.abs(Number(inputs.nominalFreq) - p.patch.nominalFreq) < 1e-3 &&
                inputs.freqUnit === p.patch.freqUnit &&
                Number(inputs.loadCapPf) === p.patch.loadCapPf;
              return (
                <button
                  key={p.label}
                  type="button"
                  onClick={() => onChange(p.patch)}
                  className={`px-2 py-0.5 rounded text-[10px] font-mono border transition cursor-pointer ${
                    active
                      ? 'bg-[#53d1cc]/18 border-[#53d1cc]/60 text-[#6edcd8] font-semibold'
                      : 'bg-[#0b1119] border-[rgba(146,165,185,0.2)] text-[#94a3b8] hover:text-[#eceae4] hover:border-[rgba(83,209,204,0.45)]'
                  }`}
                >
                  {p.label}
                </button>
              );
            })}
          </div>
          <span className="text-[10px] font-mono text-[#94a3b8]">
            {result.isTuningFork ? '32 kHz Tuning Fork' : 'AT-Cut Quartz'} · C1 = C2 = 2·(CL − Cstray)
          </span>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
          <NumField
            label="Nominal Frequency"
            value={inputs.nominalFreq}
            onChange={(v) => onChange('nominalFreq', v)}
            step={1}
          />
          <SelectField
            label="Frequency Unit"
            value={inputs.freqUnit}
            onChange={(v) => onChange('freqUnit', v)}
            options={['Hz', 'KHz', 'MHz']}
          />
          <NumField
            label="Initial Tolerance"
            value={inputs.ppmTolerance}
            onChange={(v) => onChange('ppmTolerance', v)}
            unit="±ppm"
            step={5}
          />
          <NumField
            label="Temp Stability"
            value={inputs.tempDriftPpm}
            onChange={(v) => onChange('tempDriftPpm', v)}
            unit="±ppm"
            step={5}
          />
          <NumField
            label="Aging Rate"
            value={inputs.agingPpmYr}
            onChange={(v) => onChange('agingPpmYr', v)}
            unit="ppm/yr"
            step={0.5}
          />
          <NumField
            label="Product Lifetime"
            value={inputs.years}
            onChange={(v) => onChange('years', v)}
            unit="years"
            step={1}
          />
          <NumField
            label="Crystal Load Cap (CL)"
            value={inputs.loadCapPf}
            onChange={(v) => onChange('loadCapPf', v)}
            unit="pF"
            step={1}
          />
          <NumField
            label="PCB Stray Cap (C_stray)"
            value={inputs.strayCapPf}
            onChange={(v) => onChange('strayCapPf', v)}
            unit="pF"
            step={0.5}
          />
        </div>
      </GroupBox>

      {/* MIDDLE: PPM Error Budget Breakdown + Key Readouts + Protocol Compliance Matrix */}
      <GroupBox title="PPM Error Budget, Pierce Load Caps & Protocol Compliance">
        {/* Proportional 3-Part Error Budget Stacked Bar */}
        <div className="mb-2.5 px-2.5 py-2 rounded-lg bg-[#0b1119] border border-[rgba(146,165,185,0.16)]">
          <div className="flex flex-wrap items-center justify-between gap-2 text-[10px] font-mono mb-1.5">
            <span className="text-[#eceae4] font-semibold">
              TOTAL DRIFT BUDGET:{' '}
              <span
                className={
                  result.status === 'critical'
                    ? 'text-[#f87171]'
                    : result.status === 'warn'
                    ? 'text-[#fbbf24]'
                    : 'text-[#53d1cc]'
                }
              >
                ±{formatNum(result.totalPpm, 1, sep)} ppm
              </span>{' '}
              <span className="text-[#94a3b8]">(±{fmtHzClean(result.deltaFreqTotalHz)})</span>
            </span>
            <span className="text-[#94a3b8]">
              Dominant: <span className="text-[#eceae4]">{result.dominantSource}</span>
            </span>
          </div>

          <div className="h-2.5 w-full rounded-full overflow-hidden flex bg-[#16202c] border border-[rgba(146,165,185,0.18)]">
            <div
              className="h-full bg-[#53d1cc] transition-all duration-300"
              style={{ width: `${initPct}%` }}
              title={`Initial Tolerance: ±${result.ppmTolerance} ppm (${initPct.toFixed(0)}%)`}
            />
            <div
              className="h-full bg-[#f6c343] transition-all duration-300"
              style={{ width: `${tempPct}%` }}
              title={`Temperature Stability: ±${result.tempDriftPpm} ppm (${tempPct.toFixed(0)}%)`}
            />
            <div
              className="h-full bg-[#fb923c] transition-all duration-300"
              style={{ width: `${agingPct}%` }}
              title={`Aging (${result.years} yr): ±${result.agingTotalPpm.toFixed(1)} ppm (${agingPct.toFixed(0)}%)`}
            />
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 text-[9.5px] font-mono text-[#94a3b8] mt-1.5">
            <span className="inline-flex items-center gap-1.5">
              <span className="w-2 h-2 rounded-full bg-[#53d1cc]" />
              Init ±{formatNum(result.ppmTolerance, 1, sep)} ppm ({Math.round(initPct)}%)
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="w-2 h-2 rounded-full bg-[#f6c343]" />
              Temp ±{formatNum(result.tempDriftPpm, 1, sep)} ppm ({Math.round(tempPct)}%)
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="w-2 h-2 rounded-full bg-[#fb923c]" />
              Aging ({result.years}y) ±{formatNum(result.agingTotalPpm, 1, sep)} ppm ({Math.round(agingPct)}%)
            </span>
          </div>
        </div>

        {/* Clean 3x2 Engineering Readouts — concise non-truncating values */}
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 mb-2.5">
          <ReadoutField
            label="Frequency Window (Min – Max)"
            rawText={`${formatNum(minFreqDisp, 4, sep)} – ${formatNum(maxFreqDisp, 4, sep)} ${inputs.freqUnit}`}
          />
          <ReadoutField
            label={`Pk-Pk Span · Tol ±${fmtHzClean(result.deltaFreqTolHz)}`}
            rawText={fmtHzClean(result.peakToPeakHz)}
          />
          <ReadoutField
            label="Clock Period ± Window"
            rawText={`${formatNum(result.periodNs, 3, sep)} ns ± ${formatNum(result.periodDeltaPs, 2, sep)} ps`}
          />
          <ReadoutField
            label="External C1 = C2 (Ideal)"
            rawText={
              result.strayExceedsCL
                ? 'INVALID (Cs ≥ CL)'
                : `${formatNum(result.requiredLoadCapPf, 1, sep)} pF`
            }
            highlight={result.strayExceedsCL ? 'red' : 'emerald'}
          />
          <ReadoutField
            label={
              result.strayExceedsCL
                ? 'Load Cap Action'
                : `E24 C0G/NP0 (CL=${formatNum(result.actualClPf, 1, sep)} pF)`
            }
            rawText={
              result.strayExceedsCL
                ? 'Lower C_stray / Raise CL'
                : `${formatNum(result.nearestE24Pf, 1, sep)} pF (${result.loadPullErrorPpm >= 0 ? '+' : ''}${formatNum(result.loadPullErrorPpm, 1, sep)} ppm)`
            }
            highlight={Math.abs(result.loadPullErrorPpm) > 10 ? 'amber' : undefined}
          />
          <ReadoutField
            label="RTC Drift (Day / Year)"
            rawText={`±${formatNum(result.driftSecPerDay, 2, sep)} s/d · ±${formatNum(result.driftSecPerYear / 60, 1, sep)} m/y`}
          />
        </div>

        {/* Industry Protocol Compliance Matrix (Zero-Truncation PASS / TIGHT / FAIL Cards) */}
        <div className="grid grid-cols-2 sm:grid-cols-3 xl:grid-cols-5 gap-1.5">
          {(result.protocolCompliance || []).map((p) => {
            const shortNames = {
              wifi: 'Wi-Fi 11',
              'eth-ble': 'ETH / BLE',
              'can-fd': 'CAN-FD',
              pcie: 'PCIe/SATA',
              usb2: 'USB 2.0',
            };
            const cls = !p.pass
              ? 'bg-[#f44336]/10 border-[#f44336]/35 text-[#fca5a5]'
              : p.tight
              ? 'bg-[#f6c343]/10 border-[#f6c343]/40 text-[#fde68a]'
              : 'bg-[#4caf50]/10 border-[#4caf50]/35 text-[#86efac]';
            const badge = !p.pass ? 'FAIL' : p.tight ? 'TIGHT' : 'PASS';
            return (
              <div
                key={p.id}
                className={`rounded-md border px-2 py-1.5 flex flex-col justify-between gap-0.5 min-w-0 ${cls}`}
                title={`${p.name} (${p.std}): max ±${p.limitPpm} ppm · Margin: ${p.marginPpm >= 0 ? '+' : ''}${p.marginPpm.toFixed(1)} ppm`}
              >
                <div className="flex items-center justify-between gap-1">
                  <span className="text-[10px] font-semibold text-[#eceae4] whitespace-nowrap">
                    {shortNames[p.id] || p.name}
                  </span>
                  <span className="text-[8.5px] font-mono font-bold px-1 rounded bg-black/35 shrink-0">
                    {badge}
                  </span>
                </div>
                <div className="flex items-center justify-between gap-1 text-[9px] font-mono opacity-95 whitespace-nowrap">
                  <span>≤±{p.limitPpm}</span>
                  <span>
                    {p.marginPpm >= 0 ? `+${formatNum(p.marginPpm, 0, sep)}` : formatNum(p.marginPpm, 0, sep)}
                  </span>
                </div>
              </div>
            );
          })}
        </div>
      </GroupBox>

      {/* BOTTOM: Dual-Mode Interactive Recharts Analysis (Operating Life Stack OR Load Cap Pullability) */}
      <GroupBox
        title={
          chartMode === 'life'
            ? 'Cumulative PPM Drift Budget vs Operating Life (Click to Set Years)'
            : 'Crystal Frequency Pullability (Δf ppm) vs External Load Caps C1 = C2'
        }
        className="flex-1 flex flex-col min-h-[215px]"
      >
        <div className="flex flex-wrap items-center justify-between gap-2 mb-1.5">
          <div className="flex items-center gap-1">
            <button
              type="button"
              onClick={() => setChartMode('life')}
              className={`px-2 py-0.5 rounded text-[10px] font-mono border transition cursor-pointer ${
                chartMode === 'life'
                  ? 'bg-[#53d1cc]/18 border-[#53d1cc]/60 text-[#6edcd8] font-semibold'
                  : 'bg-[#0b1119] border-[rgba(146,165,185,0.2)] text-[#94a3b8] hover:text-[#eceae4]'
              }`}
            >
              Drift vs Life (0–20y)
            </button>
            <button
              type="button"
              onClick={() => setChartMode('load')}
              className={`px-2 py-0.5 rounded text-[10px] font-mono border transition cursor-pointer ${
                chartMode === 'load'
                  ? 'bg-[#f6c343]/18 border-[#f6c343]/60 text-[#fde68a] font-semibold'
                  : 'bg-[#0b1119] border-[rgba(146,165,185,0.2)] text-[#94a3b8] hover:text-[#eceae4]'
              }`}
            >
              Load Cap Pullability (C1=C2)
            </button>
          </div>
          <span className="text-[10px] font-mono text-[#94a3b8]">
            {chartMode === 'life'
              ? Number.isFinite(result.yearsTo50Ppm)
                ? `±50 ppm crossed @ ${formatNum(result.yearsTo50Ppm, 1, sep)} yr`
                : 'Stays within ±50 ppm'
              : `Pull Sensitivity ≈ ${formatNum(result.pullSensitivityPpmPerPf, 1, sep)} ppm/pF`}
          </span>
        </div>

        <div className="w-full flex-1 min-h-[168px]">
          <ResponsiveContainer width="100%" height="100%">
            {chartMode === 'life' ? (
              <AreaChart
                data={result.lifeSweep || []}
                margin={{ top: 8, right: 16, left: -8, bottom: 2 }}
                onClick={handleLifeChartClick}
                style={{ cursor: 'pointer' }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis
                  dataKey="label"
                  tick={{ fill: '#94a3b8', fontSize: 10 }}
                />
                <YAxis
                  tick={{ fill: '#94a3b8', fontSize: 10 }}
                  unit=" ppm"
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    borderColor: '#334155',
                    fontSize: '11px',
                    borderRadius: '6px',
                  }}
                  formatter={(val, name) => [`±${Number(val).toFixed(1)} ppm`, name]}
                />
                <Legend wrapperStyle={{ fontSize: '10px', paddingTop: '2px' }} />
                <ReferenceLine
                  y={50}
                  stroke="#f87171"
                  strokeDasharray="4 3"
                  label={{ value: 'ETH/BLE ±50', fill: '#fca5a5', fontSize: 9.5, position: 'insideTopRight' }}
                />
                <ReferenceLine
                  y={100}
                  stroke="#fb923c"
                  strokeDasharray="3 3"
                  label={{ value: 'CAN-FD ±100', fill: '#fdba74', fontSize: 9.5, position: 'insideTopRight' }}
                />
                <ReferenceLine
                  x={`${Number(result.years.toFixed(1))}y`}
                  stroke="#e2e8f0"
                  strokeWidth={1.5}
                />
                <Area
                  type="monotone"
                  dataKey="initPpm"
                  stackId="1"
                  name="Initial Tol"
                  stroke="#53d1cc"
                  fill="rgba(83,209,204,0.34)"
                  strokeWidth={1.8}
                />
                <Area
                  type="monotone"
                  dataKey="tempPpm"
                  stackId="1"
                  name="Temp Stability"
                  stroke="#f6c343"
                  fill="rgba(246,195,67,0.30)"
                  strokeWidth={1.8}
                />
                <Area
                  type="monotone"
                  dataKey="agingPpm"
                  stackId="1"
                  name="Aging"
                  stroke="#fb923c"
                  fill="rgba(251,146,60,0.34)"
                  strokeWidth={1.8}
                />
              </AreaChart>
            ) : (
              <LineChart
                data={result.loadSweep || []}
                margin={{ top: 8, right: 16, left: -4, bottom: 2 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis
                  dataKey="cExtPf"
                  type="number"
                  domain={['dataMin', 'dataMax']}
                  tick={{ fill: '#94a3b8', fontSize: 10 }}
                  unit=" pF"
                />
                <YAxis
                  tick={{ fill: '#94a3b8', fontSize: 10 }}
                  unit=" ppm"
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    borderColor: '#334155',
                    fontSize: '11px',
                    borderRadius: '6px',
                  }}
                  labelFormatter={(v) => `C1 = C2 = ${Number(v).toFixed(1)} pF (CL_eff = ${(Number(v) / 2 + result.strayCapPf).toFixed(1)} pF)`}
                  formatter={(val) => [`${Number(val) >= 0 ? '+' : ''}${Number(val).toFixed(1)} ppm`, 'Freq Pull Δf']}
                />
                <ReferenceLine y={0} stroke="#475569" strokeDasharray="3 3" />
                {!result.strayExceedsCL && (
                  <ReferenceLine
                    x={Number(result.requiredLoadCapPf.toFixed(1))}
                    stroke="#53d1cc"
                    strokeDasharray="4 3"
                    label={{
                      value: `Ideal ${result.requiredLoadCapPf.toFixed(1)} pF`,
                      fill: '#6edcd8',
                      fontSize: 9.5,
                      position: 'top',
                    }}
                  />
                )}
                <Line
                  type="monotone"
                  dataKey="pullPpm"
                  name="Frequency Pull (ppm)"
                  stroke="#f6c343"
                  strokeWidth={2.2}
                  dot={{ r: 2.5, fill: '#f6c343' }}
                />
              </LineChart>
            )}
          </ResponsiveContainer>
        </div>
      </GroupBox>
    </div>
  );
}

// ----------------------------------------------------------------------------
// 17. XL-XC Reactance (Exact Screenshot 11 Layout + Live Crossover Chart)
// ----------------------------------------------------------------------------
// 17. XL-XC Reactance — Synchronized VNA Bode Plot + Phase Balance + 3D Lab
// ----------------------------------------------------------------------------
export function XlXcTab({ inputs, result, programOpts, onChange }) {
  const sep = programOpts.decimalSeparator;

  const setFreqFromHz = (hz) => {
    const f = Math.max(1e-3, hz);
    if (f >= 1e9) {
      onChange({ freqVal: Number((f / 1e9).toFixed(3)), freqUnit: 'GHz' });
    } else if (f >= 1e6) {
      onChange({ freqVal: Number((f / 1e6).toFixed(3)), freqUnit: 'MHz' });
    } else if (f >= 1e3) {
      onChange({ freqVal: Number((f / 1e3).toFixed(3)), freqUnit: 'KHz' });
    } else {
      onChange({ freqVal: Number(f.toFixed(2)), freqUnit: 'Hz' });
    }
  };

  const fmtHzClean = (hz) => {
    if (!Number.isFinite(hz)) return '—';
    if (hz >= 1e9) return `${formatNum(hz / 1e9, 2, sep)} GHz`;
    if (hz >= 1e6) return `${formatNum(hz / 1e6, 2, sep)} MHz`;
    if (hz >= 1e3) return `${formatNum(hz / 1e3, 2, sep)} kHz`;
    return `${formatNum(hz, 2, sep)} Hz`;
  };

  const fmtOhmCompact = (val) => {
    if (!Number.isFinite(val)) return '—';
    if (val >= 1e6) return `${formatNum(val / 1e6, 2, sep)} MΩ`;
    if (val >= 1e3) return `${formatNum(val / 1e3, 2, sep)} kΩ`;
    if (val >= 10) return `${formatNum(val, 2, sep)} Ω`;
    return `${formatNum(val, 4, sep)} Ω`;
  };

  const fmtDecadeTick = (exp) => {
    const f = 10 ** exp;
    if (f >= 1e9) return `${Number((f / 1e9).toFixed(0))}G`;
    if (f >= 1e6) return `${Number((f / 1e6).toFixed(0))}M`;
    if (f >= 1e3) return `${Number((f / 1e3).toFixed(0))}k`;
    if (f >= 1) return `${Number(f.toFixed(0))}Hz`;
    return `1e${exp}`;
  };

  const presets = [
    { label: '5 kHz LC', patch: { freqVal: 1, freqUnit: 'MHz', capVal: 1, capUnit: 'uF', indVal: 1, indUnit: 'mH' } },
    { label: '13.56 MHz RF', patch: { freqVal: 13.56, freqUnit: 'MHz', capVal: 100, capUnit: 'pF', indVal: 1.378, indUnit: 'uH' } },
    { label: '100 MHz MLCC', patch: { freqVal: 100, freqUnit: 'MHz', capVal: 10, capUnit: 'nF', indVal: 0.45, indUnit: 'nH' } },
  ];

  // Position of the operating point on the Capacitive (-1) <-> Resonance (0) <-> Inductive (+1) gauge
  const logRatio = Math.log10(Math.max(result.xlOhms, 1e-12) / Math.max(result.xcOhms, 1e-12));
  const balancePct = Math.max(3, Math.min(97, 50 + (Math.max(-4, Math.min(4, logRatio)) / 4) * 47));

  const behaviorText =
    result.dominantMode === 'Resonant'
      ? `Series Resonance (f ≈ f₀): XL = XC = ${fmtOhmCompact(result.charImpedanceLC)} — opposite +90°/−90° reactances cancel (|Z_series| → 0 Ω), E↔B energy oscillates at peak current.`
      : result.dominantMode === 'Inductive'
      ? `Inductive Zone (f = ${formatNum(result.freqRatio, 2, sep)}× f₀): L blocks AC (XL = ${fmtOhmCompact(result.xlOhms)}) while C acts nearly as a short (XC = ${fmtOhmCompact(result.xcOhms)}).`
      : `Capacitive Zone (f = ${formatNum(result.freqRatio, 3, sep)}× f₀): C blocks low-frequency AC (XC = ${fmtOhmCompact(result.xcOhms)}) while L passes current freely (XL = ${fmtOhmCompact(result.xlOhms)}).`;

  const handleChartClick = (state) => {
    const exp = Number(state?.activeLabel);
    if (Number.isFinite(exp)) {
      setFreqFromHz(10 ** exp);
    }
  };

  return (
    <div className="flex flex-col gap-3 flex-1 min-h-0">
      {/* Compact Input & Tuning Card */}
      <GroupBox
        title="LC Parameters & Frequency Sweep"
        headerRight={
          <div className="flex items-center gap-1 flex-wrap">
            {presets.map((p) => (
              <button
                key={p.label}
                type="button"
                onClick={() => onChange(p.patch)}
                className="px-2 py-0.5 rounded text-[10px] font-mono bg-[#0b1119] border border-[rgba(146,165,185,0.2)] text-[#a6b2be] hover:text-[#6edcd8] hover:border-[#53d1cc]/50 transition"
              >
                {p.label}
              </button>
            ))}
            <button
              type="button"
              onClick={() => setFreqFromHz(result.resonantFreqHz)}
              className="px-2 py-0.5 rounded text-[10px] font-mono font-semibold bg-[#ddbb83]/15 border border-[#ddbb83]/55 text-[#ddbb83] hover:bg-[#ddbb83]/25 transition inline-flex items-center gap-1"
              title="Set operating frequency to exact LC resonance f₀"
            >
              <Zap className="w-3 h-3" />
              Tune f₀
            </button>
          </div>
        }
      >
        <div className="flex flex-col gap-2">
          <div className="grid grid-cols-12 gap-2 items-center bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded-lg px-2.5 py-1.5">
            <NumField
              label="Frequency f"
              value={inputs.freqVal}
              onChange={(v) => onChange('freqVal', v)}
              unit={inputs.freqUnit}
              className="col-span-6 sm:col-span-7"
            />
            <div className="col-span-6 sm:col-span-5">
              <RadioList
                value={inputs.freqUnit}
                onChange={(v) => onChange('freqUnit', v)}
                options={['GHz', 'MHz', 'KHz', 'Hz']}
                inline
              />
            </div>
          </div>

          <div className="grid grid-cols-1 xl:grid-cols-2 gap-2">
            <div className="grid grid-cols-12 gap-2 items-center bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded-lg px-2.5 py-1.5">
              <NumField
                label="Capacitance C"
                value={inputs.capVal}
                onChange={(v) => onChange('capVal', v)}
                unit={inputs.capUnit}
                className="col-span-7"
              />
              <div className="col-span-5">
                <RadioList
                  value={inputs.capUnit}
                  onChange={(v) => onChange('capUnit', v)}
                  options={['uF', 'nF', 'pF']}
                  inline
                />
              </div>
            </div>

            <div className="grid grid-cols-12 gap-2 items-center bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded-lg px-2.5 py-1.5">
              <NumField
                label="Inductance L"
                value={inputs.indVal}
                onChange={(v) => onChange('indVal', v)}
                unit={inputs.indUnit}
                className="col-span-7"
              />
              <div className="col-span-5">
                <RadioList
                  value={inputs.indUnit}
                  onChange={(v) => onChange('indUnit', v)}
                  options={['mH', 'uH', 'nH']}
                  inline
                />
              </div>
            </div>
          </div>

          {/* Smooth Logarithmic Frequency Scrubber (Slide Straight Through Resonance f0!) */}
          <div className="pt-1">
            <SliderField
              label="Log Frequency Scrubber (Sweep Across Resonance f₀ → Synced to 2D & 3D)"
              value={result.logF}
              min={result.logMin}
              max={result.logMax}
              step={0.02}
              onChange={(exp) => setFreqFromHz(10 ** exp)}
              displayText={`${fmtHzClean(result.fHz)} (${formatNum(result.freqRatio, 2, sep)}× f₀)`}
            />
          </div>
        </div>
      </GroupBox>

      {/* Reactance Breakdown & Visual Phase Balance */}
      <GroupBox
        title="Reactance & Phase Analysis"
        badge={`${result.dominantMode} · φ=${result.phaseDeg >= 0 ? '+' : ''}${formatNum(result.phaseDeg, 1, sep)}°`}
      >
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
          <ReadoutField
            label="Xc = 1 / (2πfC)"
            value={result.xcOhms}
            digits={4}
            unit="Ω"
            sep={sep}
            highlight={result.dominantMode === 'Capacitive' ? 'teal' : undefined}
          />
          <ReadoutField
            label="Xl = 2πfL"
            value={result.xlOhms}
            digits={4}
            unit="Ω"
            sep={sep}
            highlight={result.dominantMode === 'Inductive' ? 'gold' : undefined}
          />
          <ReadoutField
            label="Resonant Freq f₀"
            value={result.resonantFreqHz}
            digits={4}
            unit="Hz"
            sep={sep}
            highlight={result.dominantMode === 'Resonant' ? 'red' : 'emerald'}
          />
          <ReadoutField
            label="Series |XL − XC|"
            rawText={fmtOhmCompact(result.seriesImpedanceOhms)}
            highlight={result.dominantMode === 'Resonant' ? 'red' : 'teal'}
          />
          <ReadoutField
            label="Tank Z₀ = √(L/C)"
            rawText={fmtOhmCompact(result.charImpedanceLC)}
            highlight="gold"
          />
          <ReadoutField
            label="Operating Ratio f / f₀"
            rawText={`${formatNum(result.freqRatio, result.freqRatio < 1 ? 3 : 2, sep)}× · ${
              result.phaseDeg >= 0 ? '+' : ''
            }${formatNum(result.phaseDeg, 1, sep)}°`}
          />
        </div>

        {/* Visual Capacitive (-90°) <-> Resonance f0 (0°) <-> Inductive (+90°) Balance Gauge */}
        <div className="mt-2.5 pt-2 border-t border-[rgba(146,165,185,0.14)]">
          <div className="flex items-center justify-between text-[10px] font-mono mb-1">
            <span className="text-[#53d1cc]">← Capacitive (XC &gt; XL, −90°)</span>
            <span className="text-[#ddbb83] font-semibold">f₀ = {fmtHzClean(result.resonantFreqHz)}</span>
            <span className="text-[#f6c343]">Inductive (XL &gt; XC, +90°) →</span>
          </div>
          <div className="relative h-2.5 w-full rounded-full bg-gradient-to-r from-[#53d1cc]/45 via-[#182230] to-[#f6c343]/45 border border-[rgba(146,165,185,0.22)]">
            {/* Center resonance tick */}
            <div className="absolute left-1/2 top-0 bottom-0 w-0.5 bg-[#ddbb83]/80 -translate-x-1/2" />
            {/* Active frequency marker bead */}
            <div
              style={{ left: `${balancePct}%` }}
              className={`absolute top-1/2 -translate-y-1/2 -translate-x-1/2 w-3.5 h-3.5 rounded-full border-2 border-[#0b1119] shadow transition-all ${
                result.dominantMode === 'Resonant'
                  ? 'bg-[#f44336]'
                  : result.dominantMode === 'Inductive'
                  ? 'bg-[#f6c343]'
                  : 'bg-[#53d1cc]'
              }`}
            />
          </div>
          <div className="mt-1.5 text-[10.5px] font-mono text-[#a6b2be] leading-snug">
            <span className="text-[#53d1cc] font-semibold mr-1.5">Behavior:</span>
            {behaviorText}
          </div>
        </div>
      </GroupBox>

      {/* Interactive VNA Bode Plot: XL(f), XC(f) & Series |Z(f)| — Click to Sync 3D! */}
      <GroupBox
        title="Reactance & Series Impedance Bode Plot — Click Chart to Set f"
        badge={`|Z| = ${fmtOhmCompact(result.seriesImpedanceOhms)}`}
        className="flex-1 min-h-[215px] flex flex-col"
      >
        <div className="flex flex-wrap items-center justify-between gap-2 text-[10px] font-mono text-[#94a3b8] mb-1.5">
          <div className="flex flex-wrap items-center gap-x-3.5 gap-y-1">
            <span className="inline-flex items-center gap-1.5">
              <span className="w-3 h-0.5 bg-[#53d1cc] inline-block" /> XC = 1/(2πfC)
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="w-3 h-0.5 bg-[#f6c343] inline-block" /> XL = 2πfL
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="w-3 h-0.5 border-t border-dashed border-[#e2e8f0] inline-block" /> |Z_series|
            </span>
          </div>
          <div className="flex items-center gap-2.5">
            <span className="text-[#ddbb83]">┆ f₀</span>
            <span className="text-[#f87171]">│ f ({fmtHzClean(result.fHz)})</span>
          </div>
        </div>

        <div className="flex-1 min-h-[160px] bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded-lg p-2 flex flex-col">
          <div className="relative flex-1 min-h-[145px] w-full">
            <div className="absolute inset-0">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart
                  data={result.reactanceCurve}
                  margin={{ top: 8, right: 14, left: -4, bottom: 2 }}
                  onClick={handleChartClick}
                  style={{ cursor: 'crosshair' }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(146,165,185,0.14)" />
                  {/* Subtle Capacitive vs Inductive Background Zones */}
                  <ReferenceArea
                    x1={result.logMin}
                    x2={result.logF0}
                    fill="#53d1cc"
                    fillOpacity={0.045}
                  />
                  <ReferenceArea
                    x1={result.logF0}
                    x2={result.logMax}
                    fill="#f6c343"
                    fillOpacity={0.045}
                  />
                  <XAxis
                    dataKey="logF"
                    type="number"
                    domain={[result.logMin, result.logMax]}
                    ticks={result.decadeTicks}
                    tickFormatter={fmtDecadeTick}
                    stroke="rgba(146,165,185,0.22)"
                    tick={{ fill: '#94a3b8', fontSize: 10 }}
                  />
                  <YAxis
                    scale="log"
                    domain={['auto', 'auto']}
                    allowDataOverflow={false}
                    stroke="rgba(146,165,185,0.22)"
                    tick={{ fill: '#94a3b8', fontSize: 10 }}
                    tickFormatter={(v) =>
                      v >= 1e6
                        ? `${(v / 1e6).toFixed(0)}M`
                        : v >= 1e3
                        ? `${(v / 1e3).toFixed(0)}k`
                        : v >= 1
                        ? `${Number(v.toFixed(0))}`
                        : `${Number(v.toPrecision(1))}`
                    }
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#10161e',
                      borderColor: 'rgba(146,165,185,0.28)',
                      borderRadius: '8px',
                      fontSize: '11px',
                      color: '#edf2f7',
                    }}
                    formatter={(val, name) => [fmtOhmCompact(Number(val)), name]}
                    labelFormatter={(exp) => `f = ${fmtHzClean(10 ** Number(exp))} (click to set)`}
                  />
                  {/* Exact Resonance Vertical Marker f0 */}
                  <ReferenceLine
                    x={Number(result.logF0.toFixed(5))}
                    stroke="#ddbb83"
                    strokeDasharray="4 3"
                    strokeWidth={1.4}
                  />
                  {/* Exact Active Operating Frequency Vertical Marker f */}
                  <ReferenceLine
                    x={Number(result.logF.toFixed(5))}
                    stroke="#f87171"
                    strokeWidth={1.6}
                  />
                  <Line type="monotone" dataKey="xc" name="XC (Capacitive)" stroke="#53d1cc" strokeWidth={2.1} dot={false} />
                  <Line type="monotone" dataKey="xl" name="XL (Inductive)" stroke="#f6c343" strokeWidth={2.1} dot={false} />
                  <Line type="monotone" dataKey="zSeries" name="|Z_series|" stroke="#e2e8f0" strokeDasharray="4 3" strokeWidth={1.5} dot={false} />
                  {/* Glowing Operating Point Markers on XC(f) and XL(f) */}
                  <ReferenceDot
                    x={Number(result.logF.toFixed(5))}
                    y={Number(result.xcOhms.toPrecision(6))}
                    r={4}
                    fill="#53d1cc"
                    stroke="#0b1119"
                    strokeWidth={1.5}
                  />
                  <ReferenceDot
                    x={Number(result.logF.toFixed(5))}
                    y={Number(result.xlOhms.toPrecision(6))}
                    r={4}
                    fill="#f6c343"
                    stroke="#0b1119"
                    strokeWidth={1.5}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      </GroupBox>
    </div>
  );
}
