import React, { useState } from 'react';
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { ArrowRight, Info } from 'lucide-react';
import {
  C_LIGHT,
  formatNum,
  fromDisplayLargeLen,
  fromDisplaySmallLen,
  largeLenUnit,
  smallAreaUnit,
  smallLenUnit,
  toDisplayAreaSmall,
  toDisplayLargeLen,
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
// 1. Bandwidth & Max Conductor Length (IPC-2251 + Frequency Domain)
// ----------------------------------------------------------------------------
export function BandwidthTab({ inputs, result, globalOpts, programOpts, onChange }) {
  const [showLightInfo, setShowLightInfo] = useState(false);
  const sep = programOpts.decimalSeparator;
  const units = globalOpts.units;
  const lUnit = largeLenUnit(units);

  return (
    <div className="flex flex-col gap-3">
      <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
        <GroupBox title="Input Method">
          <RadioList
            value={inputs.inputMethod}
            onChange={(v) => onChange('inputMethod', v)}
            options={['Signal Risetime', 'Frequency']}
          />
        </GroupBox>

        <GroupBox title={inputs.inputMethod === 'Frequency' ? 'Signal Frequency' : 'Signal Risetime'}>
          {inputs.inputMethod === 'Frequency' ? (
            <NumField
              label="Signal Bandwidth / Frequency"
              value={inputs.frequencyMHz}
              onChange={(v) => onChange('frequencyMHz', v)}
              unit="MHz"
              step={10}
              min={0.01}
            />
          ) : (
            <NumField
              label="Signal Risetime (10–90%)"
              value={inputs.risetimeNs}
              onChange={(v) => onChange('risetimeNs', v)}
              unit="ns"
              step={0.1}
              min={0.01}
            />
          )}
        </GroupBox>

        <GroupBox title="Reference Constants">
          <button
            type="button"
            onClick={() => setShowLightInfo((s) => !s)}
            className="smt-btn w-full py-1.5 px-2.5 text-[11.5px] flex items-center justify-center gap-1.5"
          >
            <Info className="w-3.5 h-3.5 text-emerald-400" />
            Speed of Light
          </button>
          {showLightInfo ? (
            <div className="mt-1.5 text-[10.5px] font-mono text-emerald-400 bg-[#1c1d1f] border border-[#3c3e42] rounded p-1.5">
              c = {C_LIGHT.toLocaleString()} m/s (11.803 in/ns)
            </div>
          ) : (
            <div className="mt-1.5 text-[10.5px] text-slate-400 font-mono">
              Mode: {result.circuit} · Er_eff = {formatNum(result.erEff, 4, sep)}
            </div>
          )}
        </GroupBox>
      </div>

      <div className="grid grid-cols-1 2xl:grid-cols-2 gap-3">
        <GroupBox title="IPC-2251 Method">
          <div className="flex flex-col gap-2.5">
            <ReadoutField
              label="Bandwidth (BW = 0.35 / tr)"
              value={result.bandwidthMHz}
              decimals={5}
              unit="MHz"
              sep={sep}
              highlight="emerald"
            />
            <ReadoutField
              label="Propagation Speed (C / Sqrt(Er))"
              value={result.propagationSpeedMs}
              decimals={3}
              unit="m/s"
              sep={sep}
            />
            <SliderField
              label="Sr Divide by Factor"
              value={inputs.srFactor}
              min={0.1}
              max={1.0}
              step={0.05}
              onChange={(v) => onChange('srFactor', v)}
              displayText={`${formatNum(inputs.srFactor, 2, sep)}Sr`}
            />
            <ReadoutField
              label="Maximum Conductor Length"
              value={toDisplayLargeLen(result.maxLengthIpcInches, units)}
              decimals={5}
              unit={lUnit}
              sep={sep}
              highlight={result.status === 'critical' ? 'red' : result.status === 'warn' ? 'amber' : 'emerald'}
            />
          </div>
        </GroupBox>

        <GroupBox title="Frequency Domain Method">
          <div className="flex flex-col gap-2.5">
            <ReadoutField
              label="Full Wavelength (In Air)"
              value={toDisplayLargeLen(result.fullWavelengthAirInches, units)}
              decimals={5}
              unit={lUnit}
              sep={sep}
            />
            <ReadoutField
              label="Propagation Delay (tpd)"
              value={units === 'Metric' ? result.tpdPsPerIn / 25.4 : result.tpdPsPerIn}
              decimals={2}
              unit={units === 'Metric' ? 'ps/mm' : 'ps/in'}
              sep={sep}
            />
            <SliderField
              label="Lambda Divide by Factor"
              value={inputs.lambdaDivisor}
              min={2}
              max={20}
              step={1}
              onChange={(v) => onChange('lambdaDivisor', v)}
              displayText={`1/${inputs.lambdaDivisor}`}
            />
            <ReadoutField
              label="Maximum Conductor Length"
              value={toDisplayLargeLen(result.maxLengthFreqInches, units)}
              decimals={5}
              unit={lUnit}
              sep={sep}
              highlight="emerald"
            />
          </div>
        </GroupBox>
      </div>
    </div>
  );
}

// ----------------------------------------------------------------------------
// 2. Conductor Impedance (Microstrip / Stripline / Coplanar Waveguide)
// ----------------------------------------------------------------------------
export function ConductorImpedanceTab({ inputs, result, globalOpts, programOpts, onChange }) {
  const sep = programOpts.decimalSeparator;
  const units = globalOpts.units;
  const sUnit = smallLenUnit(units);
  const topo = inputs.topology;

  return (
    <div className="grid grid-cols-1 2xl:grid-cols-2 gap-3">
      <GroupBox title="Transmission Line Geometry">
        <div className="grid grid-cols-2 gap-2.5">
          <SelectField
            label="Line Topology"
            value={topo}
            onChange={(v) => onChange('topology', v)}
            options={[
              'Microstrip',
              'Embedded Microstrip',
              'Stripline',
              'Asymmetric Stripline',
              'Coplanar Waveguide',
            ]}
            className="col-span-2"
          />
          <NumField
            label="Conductor Width (W)"
            value={Number(toDisplaySmallLen(inputs.widthMils, units).toFixed(3))}
            onChange={(v) => onChange('widthMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
            step={units === 'Metric' ? 0.02 : 0.5}
          />
          <NumField
            label="Dielectric Height (H)"
            value={Number(toDisplaySmallLen(inputs.heightMils, units).toFixed(3))}
            onChange={(v) => onChange('heightMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
            step={units === 'Metric' ? 0.02 : 0.5}
          />
          {(topo === 'Asymmetric Stripline' || topo === 'Embedded Microstrip') && (
            <NumField
              label={topo === 'Embedded Microstrip' ? 'Cover Height (H2)' : 'Upper Height (H2)'}
              value={Number(toDisplaySmallLen(inputs.height2Mils, units).toFixed(3))}
              onChange={(v) => onChange('height2Mils', fromDisplaySmallLen(v, units))}
              unit={sUnit}
              step={units === 'Metric' ? 0.02 : 0.5}
            />
          )}
          {topo === 'Coplanar Waveguide' && (
            <NumField
              label="Coplanar Gap (G)"
              value={Number(toDisplaySmallLen(inputs.gapMils, units).toFixed(3))}
              onChange={(v) => onChange('gapMils', fromDisplaySmallLen(v, units))}
              unit={sUnit}
              step={units === 'Metric' ? 0.02 : 0.5}
            />
          )}
          <NumField
            label="Frequency"
            value={inputs.freqMHz}
            onChange={(v) => onChange('freqMHz', v)}
            unit="MHz"
            step={50}
          />
          <NumField
            label="Target Impedance (Z0)"
            value={inputs.targetZ0}
            onChange={(v) => onChange('targetZ0', v)}
            unit="Ohms"
            step={5}
          />
        </div>
      </GroupBox>

      <GroupBox title="Solved Impedance & Transmission Parameters">
        <div className="grid grid-cols-2 gap-2.5">
          <ReadoutField
            label="Characteristic Impedance (Z0)"
            value={result.z0}
            decimals={3}
            unit="Ohms"
            sep={sep}
            highlight={result.status === 'critical' ? 'red' : result.status === 'warn' ? 'amber' : 'emerald'}
          />
          <ReadoutField
            label="IPC-2141A Reference Z0"
            value={result.z0Ipc2141}
            decimals={3}
            unit="Ohms"
            sep={sep}
          />
          <ReadoutField
            label="Effective Dielectric (Er_eff)"
            value={result.erEff}
            decimals={4}
            sep={sep}
          />
          <ReadoutField
            label="Impedance Mismatch vs Target"
            rawText={`${result.mismatchPct >= 0 ? '+' : ''}${formatNum(result.mismatchPct, 2, sep)} %`}
            highlight={result.status === 'critical' ? 'red' : result.status === 'warn' ? 'amber' : 'emerald'}
          />
          <ReadoutField
            label="Propagation Delay (tpd)"
            value={units === 'Metric' ? result.tpdPsPerMm : result.tpdPsPerIn}
            decimals={2}
            unit={units === 'Metric' ? 'ps/mm' : 'ps/in'}
            sep={sep}
          />
          <ReadoutField
            label="Inductance (L0)"
            value={units === 'Metric' ? result.lNhPerMm : result.lNhPerIn}
            decimals={3}
            unit={units === 'Metric' ? 'nH/mm' : 'nH/in'}
            sep={sep}
          />
          <ReadoutField
            label="Capacitance (C0)"
            value={units === 'Metric' ? result.cPfPerMm : result.cPfPerIn}
            decimals={3}
            unit={units === 'Metric' ? 'pF/mm' : 'pF/in'}
            sep={sep}
          />
          <ReadoutField
            label="Phase Velocity"
            value={result.vpMs / 1e8}
            decimals={4}
            unit="×10⁸ m/s"
            sep={sep}
          />
        </div>
      </GroupBox>
    </div>
  );
}

// ----------------------------------------------------------------------------
// 3. Conductor Properties (DC/AC Resistance, Skin Depth, IPC-2152, L/C)
// ----------------------------------------------------------------------------
export function ConductorPropertiesTab({ inputs, result, globalOpts, programOpts, onChange }) {
  const sep = programOpts.decimalSeparator;
  const units = globalOpts.units;
  const sUnit = smallLenUnit(units);
  const lUnit = largeLenUnit(units);
  const aUnit = smallAreaUnit(units);

  return (
    <div className="grid grid-cols-1 2xl:grid-cols-2 gap-3">
      <GroupBox title="Conductor Inputs">
        <div className="grid grid-cols-2 gap-2.5">
          <NumField
            label="Conductor Width (W)"
            value={Number(toDisplaySmallLen(inputs.widthMils, units).toFixed(3))}
            onChange={(v) => onChange('widthMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
            step={units === 'Metric' ? 0.02 : 0.5}
          />
          <NumField
            label="Conductor Length (L)"
            value={Number(toDisplayLargeLen(inputs.lengthInches, units).toFixed(3))}
            onChange={(v) => onChange('lengthInches', fromDisplayLargeLen(v, units))}
            unit={lUnit}
            step={units === 'Metric' ? 1 : 0.1}
          />
          <NumField
            label="Conductor Current (I)"
            value={inputs.currentAmps}
            onChange={(v) => onChange('currentAmps', v)}
            unit="Amps"
            step={0.25}
          />
          <NumField
            label="Signal Frequency (f)"
            value={inputs.freqMHz}
            onChange={(v) => onChange('freqMHz', v)}
            unit="MHz"
            step={25}
          />
          <SliderField
            label="Etch Factor (Trapezoid)"
            value={inputs.etchFactor}
            min={1}
            max={4}
            step={0.5}
            onChange={(v) => onChange('etchFactor', v)}
            displayText={`${inputs.etchFactor}:1`}
            className="col-span-2"
          />
        </div>
      </GroupBox>

      <GroupBox title="Electrical, Skin-Effect & Thermal Results">
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
          <ReadoutField
            label="DC Resistance"
            value={result.rDcOhms}
            decimals={5}
            unit="Ω"
            sep={sep}
          />
          <ReadoutField
            label="AC Resistance (Skin)"
            value={result.rAcOhms}
            decimals={5}
            unit="Ω"
            sep={sep}
            highlight={result.acDcRatio > 2 ? 'amber' : 'default'}
          />
          <ReadoutField
            label="Skin Depth (δ)"
            value={units === 'Metric' ? result.skinDepthUm : result.skinDepthMils}
            decimals={3}
            unit={units === 'Metric' ? 'µm' : 'mils'}
            sep={sep}
            highlight="emerald"
          />
          <ReadoutField
            label="Cross Section (A)"
            value={toDisplayAreaSmall(result.areaSqMils, units)}
            decimals={3}
            unit={aUnit}
            sep={sep}
          />
          <ReadoutField
            label="IPC-2152 Max Current"
            value={result.maxCurrentAmps}
            decimals={3}
            unit="A"
            sep={sep}
            highlight="emerald"
          />
          <ReadoutField
            label="Conductor Temp"
            value={result.conductorTempC}
            decimals={1}
            unit="°C"
            sep={sep}
            highlight={result.status === 'critical' ? 'red' : result.status === 'warn' ? 'amber' : 'default'}
          />
          <ReadoutField
            label="Voltage Drop"
            value={result.voltageDropMv}
            decimals={2}
            unit="mV"
            sep={sep}
          />
          <ReadoutField
            label="Trace Inductance (L)"
            value={result.indNh}
            decimals={2}
            unit="nH"
            sep={sep}
          />
          <ReadoutField
            label="Trace Capacitance (C)"
            value={result.capTotalPf}
            decimals={2}
            unit="pF"
            sep={sep}
          />
        </div>
      </GroupBox>
    </div>
  );
}

// ----------------------------------------------------------------------------
// 4. Differential Pairs / XTALK (Zdiff, Zodd, Zeven, NEXT, FEXT)
// ----------------------------------------------------------------------------
export function DifferentialPairsTab({ inputs, result, globalOpts, programOpts, onChange }) {
  const sep = programOpts.decimalSeparator;
  const units = globalOpts.units;
  const sUnit = smallLenUnit(units);
  const lUnit = largeLenUnit(units);

  return (
    <div className="grid grid-cols-1 2xl:grid-cols-2 gap-3">
      <GroupBox title="Differential Pair & Coupling Parameters">
        <div className="grid grid-cols-2 gap-2.5">
          <SelectField
            label="Coupled Topology"
            value={inputs.topology}
            onChange={(v) => onChange('topology', v)}
            options={[
              'Edge-Coupled Microstrip',
              'Edge-Coupled Stripline',
              'Broadside Stripline',
              'Coplanar Differential',
            ]}
            className="col-span-2"
          />
          <NumField
            label="Trace Width (W)"
            value={Number(toDisplaySmallLen(inputs.widthMils, units).toFixed(3))}
            onChange={(v) => onChange('widthMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Pair Spacing (S)"
            value={Number(toDisplaySmallLen(inputs.spacingMils, units).toFixed(3))}
            onChange={(v) => onChange('spacingMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Dielectric Height (H)"
            value={Number(toDisplaySmallLen(inputs.heightMils, units).toFixed(3))}
            onChange={(v) => onChange('heightMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Target Z_diff"
            value={inputs.targetZdiff}
            onChange={(v) => onChange('targetZdiff', v)}
            unit="Ω"
            step={5}
          />
          <NumField
            label="Coupled Length"
            value={Number(toDisplayLargeLen(inputs.coupledLengthIn, units).toFixed(3))}
            onChange={(v) => onChange('coupledLengthIn', fromDisplayLargeLen(v, units))}
            unit={lUnit}
          />
          <NumField
            label="Signal Risetime (tr)"
            value={inputs.risetimeNs}
            onChange={(v) => onChange('risetimeNs', v)}
            unit="ns"
            step={0.05}
          />
          <NumField
            label="Aggressor Swing"
            value={inputs.aggressorVoltage}
            onChange={(v) => onChange('aggressorVoltage', v)}
            unit="V"
            step={0.1}
            className="col-span-2"
          />
        </div>
      </GroupBox>

      <GroupBox title="Differential Impedance & NEXT / FEXT Crosstalk">
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
          <ReadoutField
            label="Z_diff (2 × Z_odd)"
            value={result.zDiff}
            decimals={2}
            unit="Ω"
            sep={sep}
            highlight={Math.abs(result.mismatchPct) > 10 ? 'red' : 'emerald'}
          />
          <ReadoutField
            label="Z_odd (Odd Mode)"
            value={result.zOdd}
            decimals={2}
            unit="Ω"
            sep={sep}
          />
          <ReadoutField
            label="Z_even (Even Mode)"
            value={result.zEven}
            decimals={2}
            unit="Ω"
            sep={sep}
          />
          <ReadoutField
            label="Single-Ended Z0"
            value={result.z0}
            decimals={2}
            unit="Ω"
            sep={sep}
          />
          <ReadoutField
            label="Common-Mode Z_cm"
            value={result.zCommon}
            decimals={2}
            unit="Ω"
            sep={sep}
          />
          <ReadoutField
            label="Coupling Factor (k)"
            value={result.couplingK}
            decimals={4}
            sep={sep}
          />
          <ReadoutField
            label="NEXT Amplitude"
            value={result.nextMv}
            decimals={1}
            unit="mV"
            sep={sep}
            highlight={result.nextPct > 8 ? 'red' : result.nextPct > 4 ? 'amber' : 'emerald'}
          />
          <ReadoutField
            label="NEXT (% / dB)"
            rawText={`${formatNum(result.nextPct, 2, sep)}% (${formatNum(result.nextDb, 1, sep)} dB)`}
          />
          <ReadoutField
            label="FEXT (% / mV)"
            rawText={`${formatNum(result.fextPct, 2, sep)}% (${formatNum(result.fextMv, 1, sep)} mV)`}
          />
        </div>
      </GroupBox>
    </div>
  );
}

// ----------------------------------------------------------------------------
// 5. Er Effective (Hammerstad & Jensen + Dispersion + Send to Wavelength)
// ----------------------------------------------------------------------------
export function ErEffectiveTab({
  inputs,
  result,
  globalOpts,
  programOpts,
  onChange,
  onSendToWavelength,
}) {
  const [showInfo, setShowInfo] = useState(false);
  const sep = programOpts.decimalSeparator;
  const units = globalOpts.units;
  const sUnit = smallLenUnit(units);

  return (
    <div className="flex-1 flex flex-col 2xl:grid 2xl:grid-cols-12 gap-3">
      <GroupBox title="Er Effective — Hammerstad & Jensen" className="2xl:col-span-5 shrink-0">
        <div className="flex flex-col gap-2.5">
          <div className="flex items-end justify-between gap-2">
            <NumField
              label="Conductor Width (W)"
              value={Number(toDisplaySmallLen(inputs.widthMils, units).toFixed(3))}
              onChange={(v) => onChange('widthMils', fromDisplaySmallLen(v, units))}
              unit={sUnit}
              className="flex-1"
            />
            <button
              type="button"
              onClick={() => setShowInfo((v) => !v)}
              className="smt-btn px-2.5 py-1.5 text-[11px] shrink-0"
            >
              Er Effective Info
            </button>
          </div>
          <NumField
            label="Conductor Height (H)"
            value={Number(toDisplaySmallLen(inputs.heightMils, units).toFixed(3))}
            onChange={(v) => onChange('heightMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Frequency (MHz)"
            value={inputs.freqMHz}
            onChange={(v) => onChange('freqMHz', v)}
            unit="MHz"
            step={100}
          />

          <div className="text-[11px] text-slate-400 bg-[#232427] border border-[#3c3e42] rounded p-2 leading-snug">
            <strong className="text-slate-100">Note:</strong> This calculator uses the complex
            Hammerstad &amp; Jensen (1980) model with copper thickness &amp; Kirschning–Jansen
            frequency dispersion, not the simplified IPC-2141A formula (
            <span className="font-mono text-amber-300">
              {formatNum(result.erEffIpc2141, 4, sep)}
            </span>
            ).
            {showInfo && (
              <div className="mt-1.5 pt-1.5 border-t border-[#3c3e42] text-emerald-400 font-mono text-[10.5px]">
                Static Er_eff = {formatNum(result.erEffStatic, 4, sep)} · Microstrip Z0 ≈{' '}
                {formatNum(result.z0Ohms, 2, sep)} Ω · Total Cu ={' '}
                {formatNum(toDisplaySmallLen(result.totalCopperMils, units), units === 'Metric' ? 3 : 2, sep)} {sUnit}
              </div>
            )}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 items-end pt-1">
            <ReadoutField
              label="Er Effective"
              value={result.erEff}
              decimals={4}
              sep={sep}
              highlight="emerald"
            />
            <button
              type="button"
              onClick={() => onSendToWavelength(result.erEff, inputs.freqMHz)}
              className="smt-btn smt-btn-primary py-1.5 px-3 text-[11.5px] flex items-center justify-center gap-1.5"
            >
              <span>Send to Wavelength Calculator</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </GroupBox>

      <GroupBox
        title="Frequency Dispersion Curve — Er_eff(f) (10 MHz – 20 GHz)"
        className="flex-1 flex flex-col 2xl:col-span-7"
      >
        <div className="relative flex-1 min-h-[210px] w-full">
          <div className="absolute inset-0">
            <ResponsiveContainer width="100%" height="100%">
            <LineChart data={result.dispersionCurve} margin={{ top: 10, right: 16, left: -10, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
              <XAxis dataKey="label" stroke="#64748b" tick={{ fontSize: 10 }} />
              <YAxis
                stroke="#64748b"
                tick={{ fontSize: 10 }}
                domain={[
                  (d) => Math.max(1, Number((d - 0.15).toFixed(2))),
                  () => Number((result.erBulk + 0.15).toFixed(2)),
                ]}
              />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#0a0f17', borderRadius: '8px',
                  borderColor: 'rgba(148,163,184,0.22)',
                  fontSize: '11px',
                }}
              />
              <ReferenceLine
                y={result.erBulk}
                stroke="#e69f28"
                strokeDasharray="4 4"
                label={{ value: `Bulk Er (${result.erBulk})`, fill: '#e69f28', fontSize: 10, position: 'insideTopRight' }}
              />
              <Line
                type="monotone"
                dataKey="erEff"
                name="Er Effective"
                stroke="#5fd4cf"
                strokeWidth={2.5}
                dot={{ r: 3, fill: '#8b7bff' }}
              />
            </LineChart>
          </ResponsiveContainer>
          </div>
        </div>
      </GroupBox>
    </div>
  );
}

// ----------------------------------------------------------------------------
// 6. Wavelength Calculator (Lambda_0, Lambda_eff, Electrical Length)
// ----------------------------------------------------------------------------
export function WavelengthTab({ inputs, result, globalOpts, programOpts, onChange }) {
  const sep = programOpts.decimalSeparator;
  const units = globalOpts.units;
  const lUnit = units === 'Metric' ? 'mm' : 'mils';

  return (
    <div className="grid grid-cols-1 2xl:grid-cols-2 gap-3">
      <GroupBox title="Frequency & Dielectric Inputs">
        <div className="grid grid-cols-2 gap-2.5">
          <NumField
            label="Frequency"
            value={inputs.freqVal}
            onChange={(v) => onChange('freqVal', v)}
            step={10}
          />
          <SelectField
            label="Frequency Units"
            value={inputs.freqUnit}
            onChange={(v) => onChange('freqUnit', v)}
            options={['Hz', 'KHz', 'MHz', 'GHz']}
          />

          <div className="col-span-2 flex items-center justify-between bg-[#232427] border border-[#3c3e42] rounded px-2.5 py-1.5">
            <label className="flex items-center gap-2 text-[11.5px] cursor-pointer">
              <input
                type="checkbox"
                checked={Boolean(inputs.useCustomEr)}
                onChange={(e) => onChange('useCustomEr', e.target.checked)}
                className="smt-checkbox"
              />
              <span>Use Custom / Transferred Er_eff</span>
            </label>
            <input
              type="number"
              step="0.01"
              min="1"
              disabled={!inputs.useCustomEr}
              value={inputs.useCustomEr ? Number(inputs.customEr.toFixed(4)) : globalOpts.er}
              onChange={(e) => {
                const v = Number(e.target.value);
                if (Number.isFinite(v) && v >= 1) onChange('customEr', v);
              }}
              className={`smt-input w-24 px-2 py-0.5 text-[12px] text-right ${
                !inputs.useCustomEr ? 'opacity-50' : 'border-emerald-500/70'
              }`}
            />
          </div>

          <NumField
            label="Physical Trace Length"
            value={Number(toDisplaySmallLen(inputs.physicalLengthMils, units).toFixed(2))}
            onChange={(v) => onChange('physicalLengthMils', fromDisplaySmallLen(v, units))}
            unit={lUnit}
          />
          <NumField
            label="Target Phase Angle"
            value={inputs.targetDegrees}
            onChange={(v) => onChange('targetDegrees', v)}
            unit="deg"
            step={15}
          />
          <div className="col-span-2">
            <RadioList
              label="3D Wave Visualization Mode"
              value={inputs.waveMode || 'Traveling'}
              onChange={(v) => onChange('waveMode', v)}
              options={['Traveling', 'Standing']}
              inline
            />
          </div>
        </div>
      </GroupBox>

      <GroupBox title="Wavelength & Electrical Length Readouts">
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
          <ReadoutField
            label="Free-Space λ₀"
            value={units === 'Metric' ? result.lambda0Mm : result.lambda0In}
            decimals={3}
            unit={units === 'Metric' ? 'mm' : 'in'}
            sep={sep}
          />
          <ReadoutField
            label="Substrate λ_eff"
            value={units === 'Metric' ? result.lambdaEffMm : result.lambdaEffIn}
            decimals={3}
            unit={units === 'Metric' ? 'mm' : 'in'}
            sep={sep}
            highlight="emerald"
          />
          <ReadoutField
            label="Velocity Factor (VF)"
            value={result.velocityFactor}
            decimals={4}
            sep={sep}
          />
          <ReadoutField
            label="Half Wave (λ/2)"
            value={units === 'Metric' ? result.halfWaveMm : result.halfWaveMils}
            decimals={2}
            unit={lUnit}
            sep={sep}
          />
          <ReadoutField
            label="Quarter Wave (λ/4)"
            value={units === 'Metric' ? result.quarterWaveMm : result.quarterWaveMils}
            decimals={2}
            unit={lUnit}
            sep={sep}
            highlight="emerald"
          />
          <ReadoutField
            label="λ/10 Critical Stub"
            value={units === 'Metric' ? result.tenthWaveMm : result.lambdaEffMils / 10}
            decimals={2}
            unit={lUnit}
            sep={sep}
          />
          <ReadoutField
            label="Electrical Length (Deg)"
            value={result.electricalLengthDeg}
            decimals={2}
            unit="°"
            sep={sep}
            highlight={result.status === 'warn' ? 'amber' : 'default'}
          />
          <ReadoutField
            label="Electrical Length (Rad)"
            value={result.electricalLengthRad}
            decimals={3}
            unit="rad"
            sep={sep}
          />
          <ReadoutField
            label={`Len for ${inputs.targetDegrees}°`}
            value={units === 'Metric' ? result.targetLenMm : result.targetLenMils}
            decimals={2}
            unit={lUnit}
            sep={sep}
          />
        </div>
      </GroupBox>
    </div>
  );
}
