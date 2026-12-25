import React, { useMemo, useState } from 'react';
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Flame } from 'lucide-react';
import { calcThermal } from '../../engine/calculators/index.js';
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
          <div className="flex-1 min-h-[210px] 2xl:col-span-7 bg-[#1c1d1f] border border-[#3c3e42] rounded p-2 flex flex-col">
            <div className="shrink-0 text-[11px] font-semibold text-slate-300 mb-1 flex items-center justify-between">
              <span>PDN |Z|(f) Profile (100 kHz – 1 GHz)</span>
              <span className="text-[10px] font-mono text-emerald-400">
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

          <div className="flex items-center gap-3 bg-[#232427] border border-[#3c3e42] rounded p-2">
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
            <div className="text-[10.5px] text-slate-300 bg-[#1c1d1f] border border-[#3c3e42] rounded p-2">
              Use Multiplier = 1.0 for standard bare copper Onderdonk calculation, or derate (e.g.
              0.7–0.85) for safety margin or substrate heat-sinking adjustments. Not intended for
              durations &gt; 5 seconds.
            </div>
          )}

          {/* Interactive 3D Blow Simulator Slider */}
          <div className="bg-[#232427] border border-amber-500/40 rounded p-2">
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

          <div className="bg-[#1c1d1f] border border-[#3c3e42] rounded p-2.5 text-[11px] font-mono space-y-1 text-slate-300">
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
            <div className="pt-1 border-t border-[#3c3e42] text-[10.5px] text-emerald-400">
              I = A · (log₁₀(1 + (Tm − Ta) / (234 + Ta)) / (33 · s))^0.5
            </div>
          </div>
        </div>
      </div>
    </GroupBox>
  );
}

// ----------------------------------------------------------------------------
// 13. Thermal Management (Convection, Radiation, Via Array, Tj/Tc/Tb)
// ----------------------------------------------------------------------------
export function ThermalTab({ inputs, result, globalOpts, programOpts, onChange }) {
  const sep = programOpts.decimalSeparator;
  const units = globalOpts.units;
  const aLargeUnit = largeAreaUnit(units);

  const powerCurve = useMemo(() => {
    const maxSweepW = Math.max(5, Math.ceil((inputs.powerWatts || 3) * 2.2));
    return Array.from({ length: 9 }, (_, i) => {
      const p = Number(((maxSweepW * (i + 1)) / 9).toFixed(2));
      const r = calcThermal({ ...inputs, powerWatts: p }, globalOpts);
      return { p, tj: Number(r.junctionTempC.toFixed(1)), tb: Number(r.boardTempC.toFixed(1)) };
    });
  }, [inputs, globalOpts]);

  return (
    <div className="flex-1 flex flex-col gap-3">
      <GroupBox title="Heat Source, Via Array & Cooling" className="shrink-0">
        <div className="grid grid-cols-2 gap-2">
          <NumField
            label="Power Dissipation"
            value={inputs.powerWatts}
            onChange={(v) => onChange('powerWatts', v)}
            unit="W"
            step={0.25}
          />
          <NumField
            label="Heat Source Area"
            value={inputs.sourceAreaMm2}
            onChange={(v) => onChange('sourceAreaMm2', v)}
            unit="mm²"
            step={4}
          />
          <NumField
            label="Board Area"
            value={Number(toDisplayAreaLarge(inputs.boardAreaSqIn, units).toFixed(2))}
            onChange={(v) => onChange('boardAreaSqIn', fromDisplayAreaLarge(v, units))}
            unit={aLargeUnit}
          />
          <NumField
            label="Thermal Via Count"
            value={inputs.thermalViaCount}
            onChange={(v) => onChange('thermalViaCount', Math.max(0, Math.round(v)))}
            unit="vias"
            step={4}
          />
          <SelectField
            label="Cooling Mode"
            value={inputs.coolingMode}
            onChange={(v) => onChange('coolingMode', v)}
            options={['Natural Convection', 'Forced Air', 'Heatsink']}
          />
          <NumField
            label="Airflow Velocity"
            value={inputs.airflowMs}
            onChange={(v) => onChange('airflowMs', v)}
            unit="m/s"
            step={0.5}
            disabled={inputs.coolingMode === 'Natural Convection'}
          />
          <NumField
            label="Junction-to-Case (Rjc)"
            value={inputs.rJcCW}
            onChange={(v) => onChange('rJcCW', v)}
            unit="°C/W"
            step={0.5}
          />
          <NumField
            label="Max Junction Spec (Tj_max)"
            value={inputs.maxTjC}
            onChange={(v) => onChange('maxTjC', v)}
            unit="°C"
            step={5}
          />
        </div>
      </GroupBox>

      <GroupBox title="Thermal Network & Temperatures" className="flex-1 flex flex-col">
        <div className="shrink-0 grid grid-cols-2 sm:grid-cols-3 gap-2">
          <ReadoutField
            label="Junction Temp (Tj)"
            value={result.junctionTempC}
            decimals={1}
            unit="°C"
            sep={sep}
            highlight={result.status === 'critical' ? 'red' : result.status === 'warn' ? 'amber' : 'emerald'}
          />
          <ReadoutField
            label="Copper Pad Temp (Tc)"
            value={result.copperTempC}
            decimals={1}
            unit="°C"
            sep={sep}
          />
          <ReadoutField
            label="Board Temp (Tb)"
            value={result.boardTempC}
            decimals={1}
            unit="°C"
            sep={sep}
          />
          <ReadoutField
            label="Total Rth (Rja)"
            value={result.rJaTotalCW}
            decimals={2}
            unit="°C/W"
            sep={sep}
          />
          <ReadoutField
            label="Via Array Rth"
            rawText={
              Number.isFinite(result.rViaArrayCW)
                ? `${formatNum(result.rViaArrayCW, 2, sep)} °C/W`
                : 'No Vias'
            }
          />
          <ReadoutField
            label="Board-to-Amb Rth"
            value={result.rBoardAmbCW}
            decimals={2}
            unit="°C/W"
            sep={sep}
          />
          <ReadoutField
            label="Convection Coeff (hc)"
            value={result.hConv}
            decimals={2}
            unit="W/m²K"
            sep={sep}
          />
          <ReadoutField
            label="Radiation Coeff (hr)"
            value={result.hRad}
            decimals={2}
            unit="W/m²K"
            sep={sep}
          />
          <ReadoutField
            label="Temp Rise (ΔTj)"
            value={result.tempRiseTotalC}
            decimals={1}
            unit="°C"
            sep={sep}
          />
        </div>

        <div className="mt-3 flex-1 min-h-[170px] w-full bg-[#1c1d1f] border border-[#35373b] rounded p-2 flex flex-col">
          <div className="shrink-0 flex items-center justify-between text-[10px] font-mono text-gray-400 mb-1">
            <span>Thermal Derating Curve — Tj &amp; Tb (°C) vs Power (W)</span>
            <span className="text-amber-300">Tj_max = {inputs.maxTjC}°C</span>
          </div>
          <div className="relative flex-1 min-h-[140px] w-full">
            <div className="absolute inset-0">
              <ResponsiveContainer width="100%" height="100%">
            <LineChart data={powerCurve} margin={{ top: 4, right: 12, left: -14, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#2f3238" />
              <XAxis dataKey="p" tick={{ fill: '#9ca3af', fontSize: 10 }} unit="W" />
              <YAxis tick={{ fill: '#9ca3af', fontSize: 10 }} unit="°" />
              <Tooltip
                contentStyle={{ backgroundColor: '#1f2023', borderColor: '#45484f', fontSize: 11 }}
                labelFormatter={(l) => `Power: ${l} W`}
              />
              <ReferenceLine y={inputs.maxTjC} stroke="#f87171" strokeDasharray="4 4" />
              <Line type="monotone" dataKey="tj" name="Junction Tj (°C)" stroke="#f59e0b" strokeWidth={2} dot={{ r: 2.5 }} />
              <Line type="monotone" dataKey="tb" name="Board Tb (°C)" stroke="#5fd4cf" strokeWidth={2} dot={{ r: 2 }} />
            </LineChart>
          </ResponsiveContainer>
            </div>
          </div>
        </div>
      </GroupBox>
    </div>
  );
}

// ----------------------------------------------------------------------------
// 14. Embedded Resistors (Exact Screenshot 6 IPC-2316 Layout)
// ----------------------------------------------------------------------------
export function EmbeddedResistorsTab({ inputs, result, globalOpts, programOpts, onChange }) {
  const sep = programOpts.decimalSeparator;
  const units = globalOpts.units;
  const sUnit = smallLenUnit(units);
  const aUnit = smallAreaUnit(units);
  const isAnnular = inputs.processType === 'Embedded Annular Resistor';
  const isSubtractive = inputs.processType === 'Subtractive copper nickel';

  return (
    <GroupBox title="PTF Embedded Resistors (IPC-2316)">
      <div className="grid grid-cols-1 2xl:grid-cols-12 gap-3">
        <div className="2xl:col-span-6 flex flex-col gap-2.5">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            <GroupBox title="PTF Embedded Type" className="!p-2.5 !pt-3.5">
              <RadioList
                value={inputs.processType}
                onChange={(v) => onChange('processType', v)}
                options={[
                  'Additive screened process',
                  'Subtractive copper nickel',
                  'Embedded Annular Resistor',
                ]}
              />
            </GroupBox>
            <div className="flex flex-col justify-center gap-2 bg-[#232427] border border-[#3c3e42] rounded p-2.5 text-[11px]">
              <div className="flex items-center gap-2">
                <span className="w-8 h-4 rounded-sm bg-[#d97b38] border border-white/20 shrink-0" />
                <span>Copper electrode / blind microvia</span>
              </div>
              <div className="flex items-center gap-2">
                <span
                  className="w-8 h-4 rounded-sm border border-white/20 shrink-0"
                  style={{ backgroundColor: isSubtractive ? '#7a8391' : '#343942' }}
                />
                <span>
                  {isSubtractive
                    ? 'NiP / NiCr foil (under etched Cu)'
                    : 'PTF carbon resistive paste'}
                </span>
              </div>
              <div className="flex items-center gap-2">
                <span className="w-8 h-4 rounded-sm bg-[#6e4f3c] border border-white/20 shrink-0" />
                <span>
                  {isSubtractive
                    ? 'Cu-to-NiP etch boundary (L window)'
                    : 'Stepped termination overlap over Cu'}
                </span>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-3 gap-2">
            <NumField
              label="Resistance / Sq"
              value={inputs.sheetResistance}
              onChange={(v) => onChange('sheetResistance', v)}
              unit="Ω/□"
            />
            {isAnnular ? (
              <>
                <NumField
                  label="Outer Diam (D_out)"
                  value={Number(toDisplaySmallLen(inputs.outerDiamMils, units).toFixed(2))}
                  onChange={(v) => onChange('outerDiamMils', fromDisplaySmallLen(v, units))}
                  unit={sUnit}
                />
                <NumField
                  label="Inner Diam (D_in)"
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
          </div>
        </div>

        <div className="2xl:col-span-6 flex flex-col justify-between gap-2.5">
          <div className="grid grid-cols-2 gap-2.5">
            <ReadoutField
              label="Resistor Area"
              value={toDisplayAreaSmall(result.areaSqMils, units)}
              decimals={units === 'Metric' ? 4 : 2}
              unit={aUnit}
              sep={sep}
            />
            <ReadoutField
              label="Ohms"
              value={result.ohms}
              decimals={3}
              unit="Ohms"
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
              label="Max Power Rating (15 W/in²)"
              value={result.maxPowerW * 1000}
              decimals={2}
              unit="mW"
              sep={sep}
            />
          </div>
          <div className="text-[11px] text-slate-400 bg-[#232427] border border-[#3c3e42] rounded p-2">
            <strong className="text-white">IPC-2316:</strong>{' '}
            {isAnnular
              ? 'Coaxial annular buried resistor — radial current density J(r) ∝ 1/r peaks at inner microvia D_in.'
              : isSubtractive
              ? 'Subtractive OhmegaPly/NiCr — copper foil is etched away over length L to expose the underlying continuous resistive film.'
              : 'Additive PTF — carbon-polymer paste is screen-printed over copper pads with stepped termination overlap and laminated under prepreg.'}
          </div>
        </div>
      </div>
    </GroupBox>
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
// 16. PPM-XTAL Calculator (Quartz Drift, Timing Error, Load Capacitors)
// ----------------------------------------------------------------------------
export function PpmXtalTab({ inputs, result, programOpts, onChange }) {
  const sep = programOpts.decimalSeparator;

  return (
    <div className="grid grid-cols-1 2xl:grid-cols-2 gap-3">
      <GroupBox title="Crystal Oscillator Specification">
        <div className="grid grid-cols-2 gap-2.5">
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
            label="Temperature Stability"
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
            step={1}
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

      <GroupBox title="Frequency Drift, Clock Error & Load Caps">
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
          <ReadoutField
            label="Total Drift Budget"
            rawText={`±${formatNum(result.totalPpm, 1, sep)} ppm`}
            highlight={result.status === 'critical' ? 'red' : result.status === 'warn' ? 'amber' : 'emerald'}
          />
          <ReadoutField
            label="Tolerance Δf"
            value={result.deltaFreqTolHz}
            decimals={2}
            unit="Hz"
            sep={sep}
          />
          <ReadoutField
            label="Total Δf (Tol+Temp+Age)"
            value={result.deltaFreqTotalHz}
            decimals={2}
            unit="Hz"
            sep={sep}
            highlight="emerald"
          />
          <ReadoutField
            label="Min Frequency"
            value={result.minFreqHz / (inputs.freqUnit === 'MHz' ? 1e6 : inputs.freqUnit === 'KHz' ? 1e3 : 1)}
            decimals={6}
            unit={inputs.freqUnit}
            sep={sep}
          />
          <ReadoutField
            label="Max Frequency"
            value={result.maxFreqHz / (inputs.freqUnit === 'MHz' ? 1e6 : inputs.freqUnit === 'KHz' ? 1e3 : 1)}
            decimals={6}
            unit={inputs.freqUnit}
            sep={sep}
          />
          <ReadoutField
            label="Peak-to-Peak Window"
            value={result.peakToPeakHz}
            decimals={2}
            unit="Hz"
            sep={sep}
          />
          <ReadoutField
            label="Clock Drift / Day"
            value={result.driftSecPerDay}
            decimals={3}
            unit="sec"
            sep={sep}
          />
          <ReadoutField
            label="Clock Drift / Year"
            value={result.driftSecPerYear}
            decimals={1}
            unit="sec"
            sep={sep}
          />
          <ReadoutField
            label="External C1 = C2"
            value={result.requiredLoadCapPf}
            decimals={1}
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
// 17. XL-XC Reactance (Exact Screenshot 11 Layout + Live Crossover Chart)
// ----------------------------------------------------------------------------
export function XlXcTab({ inputs, result, programOpts, onChange }) {
  const sep = programOpts.decimalSeparator;

  return (
    <GroupBox title="XC XL Reactance" className="flex-1 flex flex-col">
      <div className="flex-1 min-h-0 flex flex-col 2xl:grid 2xl:grid-cols-12 gap-3">
        {/* Left: Exact V8.48 Frequency / Capacitance / Inductance + Unit Radios */}
        <div className="shrink-0 2xl:col-span-5 grid grid-cols-1 sm:grid-cols-3 lg:grid-cols-1 gap-2.5">
          <div className="grid grid-cols-12 gap-2 items-center bg-[#232427] border border-[#3c3e42] rounded p-2">
            <NumField
              label="Frequency"
              value={inputs.freqVal}
              onChange={(v) => onChange('freqVal', v)}
              unit={inputs.freqUnit}
              className="col-span-7"
            />
            <div className="col-span-5">
              <RadioList
                value={inputs.freqUnit}
                onChange={(v) => onChange('freqUnit', v)}
                options={['GHz', 'MHz', 'KHz', 'Hz']}
                inline
              />
            </div>
          </div>

          <div className="grid grid-cols-12 gap-2 items-center bg-[#232427] border border-[#3c3e42] rounded p-2">
            <NumField
              label="Capacitance"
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

          <div className="grid grid-cols-12 gap-2 items-center bg-[#232427] border border-[#3c3e42] rounded p-2">
            <NumField
              label="Inductance"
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

        {/* Right: Exact V8.48 Readouts + Formula + Live Recharts Crossover */}
        <div className="flex-1 min-h-0 2xl:col-span-7 flex flex-col gap-2.5">
          <div className="shrink-0 grid grid-cols-1 sm:grid-cols-3 gap-2">
            <ReadoutField
              label="Xc = 1 / (2πfC)"
              value={result.xcOhms}
              decimals={4}
              unit="Ohms"
              sep={sep}
              highlight="emerald"
            />
            <ReadoutField
              label="Xl = 2πfL"
              value={result.xlOhms}
              decimals={4}
              unit="Ohms"
              sep={sep}
              highlight="amber"
            />
            <ReadoutField
              label="Resonant Frequency (f₀)"
              value={result.resonantFreqHz}
              decimals={4}
              unit="Hz"
              sep={sep}
              highlight={result.dominantMode === 'Resonant' ? 'red' : 'emerald'}
            />
          </div>

          <div className="flex-1 min-h-[180px] bg-[#1c1d1f] border border-[#3c3e42] rounded p-2 flex flex-col">
            <div className="shrink-0 text-[10.5px] font-semibold text-slate-300 mb-1 flex justify-between">
              <span>Reactance Crossover: XL(f) vs XC(f)</span>
              <span className="font-mono text-sky-300">
                Mode: {result.dominantMode} · |XL − XC| = {formatNum(result.seriesImpedanceOhms, 2, sep)} Ω
              </span>
            </div>
            <div className="relative flex-1 min-h-[148px] w-full">
              <div className="absolute inset-0">
                <ResponsiveContainer width="100%" height="100%">
                <LineChart data={result.reactanceCurve} margin={{ top: 5, right: 10, left: -8, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                  <XAxis dataKey="label" stroke="#64748b" tick={{ fontSize: 10 }} interval={7} />
                  <YAxis
                    scale="log"
                    domain={['auto', 'auto']}
                    stroke="#64748b"
                    tick={{ fontSize: 10 }}
                    tickFormatter={(v) => (v >= 1000 ? `${(v / 1000).toFixed(0)}k` : `${v}`)}
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0a0f17', borderRadius: '8px',
                      borderColor: '#4e525a',
                      fontSize: '11px',
                    }}
                    formatter={(v) => `${Number(v).toFixed(3)} Ω`}
                  />
                  <Line type="monotone" dataKey="xl" name="XL (Ω)" stroke="#e69f28" strokeWidth={2} dot={false} />
                  <Line type="monotone" dataKey="xc" name="XC (Ω)" stroke="#5fd4cf" strokeWidth={2} dot={false} />
                </LineChart>
              </ResponsiveContainer>
              </div>
            </div>
          </div>
        </div>
      </div>
    </GroupBox>
  );
}
