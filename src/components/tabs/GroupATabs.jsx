import React, { useMemo, useState } from 'react';
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceDot,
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
import { ImpedanceEtchToleranceCard } from '../ImpedanceEtchToleranceCard.jsx';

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
            <Info className="w-3.5 h-3.5 text-[#53d1cc]" />
            Speed of Light
          </button>
          {showLightInfo ? (
            <div className="mt-1.5 text-[10.5px] font-mono text-[#53d1cc] bg-[#0b1119] border border-[rgba(146,165,185,0.18)] rounded p-1.5">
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

      <ImpedanceEtchToleranceCard
        inputs={inputs}
        etchInfo={result.etchInfo}
        tolerance3Sigma={result.tolerance3Sigma}
        isDifferential={false}
        units={units}
        sep={sep}
        onChange={onChange}
        zLabel="Z₀"
        className="2xl:col-span-2"
      />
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

      <ImpedanceEtchToleranceCard
        inputs={inputs}
        etchInfo={result.etchInfo}
        tolerance3Sigma={result.tolerance3Sigma}
        isDifferential={true}
        units={units}
        sep={sep}
        onChange={onChange}
        zLabel="Z_diff"
        className="2xl:col-span-2"
      />
    </div>
  );
}

// ----------------------------------------------------------------------------
// 5. Er Effective (Hammerstad & Jensen — Quasi-TEM Field Split & Dispersion)
// ----------------------------------------------------------------------------
const ER_EFF_PRESETS = [
  { id: 'std50', label: '50Ω FR-4 Std (17/10 mil)', patch: { widthMils: 17, heightMils: 10, freqMHz: 500 } },
  { id: 'hdi50', label: '50Ω HDI Thin (7.5/4.5 mil)', patch: { widthMils: 7.5, heightMils: 4.5, freqMHz: 2500 } },
  { id: 'highz', label: 'High-Z Narrow (5/12 mil)', patch: { widthMils: 5, heightMils: 12, freqMHz: 1000 } },
  { id: 'wide', label: 'Wide Bus (55/10 mil)', patch: { widthMils: 55, heightMils: 10, freqMHz: 500 } },
];

export function ErEffectiveTab({
  inputs,
  result,
  globalOpts,
  programOpts,
  onChange,
  onSendToWavelength,
}) {
  const [chartView, setChartView] = useState('dispersion');
  const sep = programOpts.decimalSeparator;
  const units = globalOpts.units;
  const isMetric = units === 'Metric';
  const sUnit = smallLenUnit(units);
  const subName = globalOpts?.substrateId || 'FR-4 STD';

  const airPct = Math.max(0, Math.min(100, result.airFieldPct ?? 37));
  const subPct = Math.max(0, Math.min(100, result.subFieldPct ?? 63));
  const wh = result.whRatio ?? (inputs.widthMils / Math.max(0.1, inputs.heightMils));
  const dispPct = result.dispersionDeltaPct ?? 0;

  // Insert active freqMHz into dispersion curve when between 10 MHz and 25 GHz so operating marker always aligns
  const { dispData, activeFreqLabel, dispMinY, dispMaxY } = useMemo(() => {
    const base = Array.isArray(result.dispersionCurve) ? result.dispersionCurve : [];
    const fm = Number(inputs.freqMHz ?? 500);
    const fmtLabel = (f) =>
      f >= 1000
        ? `${Number((f / 1000).toFixed(2))}G`
        : `${Number(f.toFixed(1))}M`;

    let merged = base.map((pt) => ({ ...pt }));
    let activeLbl = null;
    if (fm >= 10 && fm <= 25000) {
      const existing = merged.find((pt) => Math.abs(pt.freqMHz - fm) < Math.max(1, fm * 0.005));
      if (existing) {
        activeLbl = existing.label;
      } else {
        activeLbl = fmtLabel(fm);
        merged.push({
          freqMHz: fm,
          label: activeLbl,
          erEff: Number((result.erEff ?? 3.28).toFixed(4)),
          erBulk: result.erBulk ?? 4.6,
          z0: Number((result.z0Ohms ?? 50).toFixed(2)),
          tpdPsPerIn: Number((result.tpdPsPerIn ?? 153).toFixed(2)),
        });
        merged.sort((a, b) => a.freqMHz - b.freqMHz);
      }
    }

    const erVals = merged.map((d) => d.erEff).filter(Number.isFinite);
    const minVal = erVals.length ? Math.min(...erVals, result.erEffStatic ?? 3) : 2.5;
    const maxVal = erVals.length ? Math.max(...erVals, result.erEff ?? 3.3) : 4.0;
    const pad = Math.max(0.03, (maxVal - minVal) * 0.25);
    return {
      dispData: merged,
      activeFreqLabel: activeLbl,
      dispMinY: Number(Math.max(1, minVal - pad).toFixed(3)),
      dispMaxY: Number((maxVal + pad).toFixed(3)),
    };
  }, [result.dispersionCurve, result.erEff, result.erEffStatic, result.erBulk, result.z0Ohms, result.tpdPsPerIn, inputs.freqMHz]);

  const geomData = Array.isArray(result.geometryCurve) ? result.geometryCurve : [];
  const applyPreset = (patch) => {
    Object.entries(patch).forEach(([k, v]) => onChange(k, v));
  };

  return (
    <div className="flex-1 flex flex-col gap-3">
      {/* 1. Microstrip Geometry, Presets & Operating Frequency */}
      <GroupBox title="Microstrip Geometry & Operating Frequency" className="shrink-0">
        {/* Quick Microstrip Presets */}
        <div className="flex flex-wrap items-center gap-1.5 mb-2.5 pb-2 border-b border-[rgba(146,165,185,0.14)]">
          <span className="text-[10px] font-mono uppercase tracking-wide text-slate-400 mr-1">
            Presets:
          </span>
          {ER_EFF_PRESETS.map((pr) => {
            const matched =
              Math.abs((inputs.widthMils || 0) - pr.patch.widthMils) < 0.2 &&
              Math.abs((inputs.heightMils || 0) - pr.patch.heightMils) < 0.2;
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

        {/* Clean 3-Column Inputs */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
          <NumField
            label="Conductor Width (W)"
            value={Number(toDisplaySmallLen(inputs.widthMils, units).toFixed(3))}
            onChange={(v) => onChange('widthMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Dielectric Height (H)"
            value={Number(toDisplaySmallLen(inputs.heightMils, units).toFixed(3))}
            onChange={(v) => onChange('heightMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Operating Frequency"
            value={inputs.freqMHz}
            onChange={(v) => onChange('freqMHz', Math.max(0, v))}
            unit="MHz"
            step={100}
            min={0}
          />
        </div>

        {/* Geometry Context Strip + Send to Wavelength CTA */}
        <div className="mt-2.5 pt-2 border-t border-[rgba(146,165,185,0.14)] flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-[10.5px] font-mono text-slate-300">
            <span>
              W/H = <strong className="text-[#6edcd8]">{formatNum(wh, 2, sep)}</strong>
            </span>
            <span>
              Cu t ={' '}
              <strong className="text-[#f5b076]">
                {formatNum(toDisplaySmallLen(result.totalCopperMils, units), isMetric ? 3 : 2, sep)} {sUnit}
              </strong>
            </span>
            <span>
              Core: <strong className="text-white">{subName}</strong>{' '}
              <span className="text-slate-400">(Dk {formatNum(result.erBulk, 2, sep)})</span>
            </span>
          </div>
          <button
            type="button"
            onClick={() => onSendToWavelength(result.erEff, inputs.freqMHz)}
            className="smt-btn smt-btn-primary py-1 px-3 text-[11px] flex items-center gap-1.5 cursor-pointer"
          >
            <span>Send to Wavelength</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>
      </GroupBox>

      {/* 2. Quasi-TEM Electric-Field Partition & Model Comparison */}
      <GroupBox title="Quasi-TEM E-Field Partition & Propagation Physics" className="shrink-0">
        {/* Visual Air vs Substrate Energy Weighting Panel */}
        <div className="bg-[#080d14] border border-[rgba(146,165,185,0.22)] rounded-md p-2.5">
          <div className="flex flex-wrap items-center justify-between gap-2 text-[10.5px] font-mono mb-2">
            <span className="text-slate-300 font-semibold">
              FIELD WEIGHTING:{' '}
              <span className="text-sky-300">1.00 × {formatNum(airPct, 1, sep)}%</span> +{' '}
              <span className="text-amber-300">
                {formatNum(result.erBulk, 2, sep)} × {formatNum(subPct, 1, sep)}%
              </span>{' '}
              ={' '}
              <span className="text-[#6edcd8] font-bold">
                {formatNum(result.erEff, 4, sep)}
              </span>
            </span>
            <span className="text-slate-400">
              Filling Factor q = <strong className="text-white">{formatNum(result.fillingFactorQ ?? 0.63, 3, sep)}</strong>
            </span>
          </div>

          {/* Bold Two-Tone Proportional Split Bar */}
          <div className="h-6 w-full rounded overflow-hidden border border-[rgba(146,165,185,0.25)] flex bg-[#111923] font-mono text-[10.5px] font-bold">
            <div
              style={{ width: `${airPct}%` }}
              className="h-full bg-gradient-to-r from-sky-600 to-sky-400 text-[#06131f] flex items-center justify-center px-1.5 overflow-hidden whitespace-nowrap"
              title={`Air Fringing Field: ${airPct.toFixed(1)}% (Dk = 1.0)`}
            >
              {airPct >= 22 ? `Air ${formatNum(airPct, 1, sep)}%` : ''}
            </div>
            <div
              style={{ width: `${subPct}%` }}
              className="h-full bg-gradient-to-r from-amber-500 to-orange-400 text-[#1b0e02] flex items-center justify-center px-1.5 overflow-hidden whitespace-nowrap"
              title={`${subName} Substrate Field: ${subPct.toFixed(1)}% (Dk = ${result.erBulk})`}
            >
              {subPct >= 22 ? `${subName} ${formatNum(subPct, 1, sep)}%` : ''}
            </div>
          </div>

          <div className="mt-1.5 flex items-center justify-between text-[10px] font-mono">
            <span className="text-sky-300">
              ↑ Air Fringing (Dk 1.00): <strong>{formatNum(airPct, 1, sep)}%</strong>
            </span>
            <span className="text-amber-300">
              ↓ Core Confinement (Dk {formatNum(result.erBulk, 2, sep)}): <strong>{formatNum(subPct, 1, sep)}%</strong>
            </span>
          </div>
        </div>

        {/* 4 Core SI/RF Readout Cards */}
        <div className="mt-2.5 grid grid-cols-2 sm:grid-cols-4 gap-2">
          <ReadoutField
            label="Er Effective"
            value={result.erEff}
            decimals={4}
            sep={sep}
            highlight={result.status === 'warn' ? 'amber' : 'emerald'}
          />
          <ReadoutField
            label="Microstrip Z0"
            value={result.z0Ohms}
            decimals={2}
            unit="Ω"
            sep={sep}
          />
          <ReadoutField
            label="Prop Delay (t_pd)"
            value={isMetric ? result.tpdPsPerMm : result.tpdPsPerIn}
            decimals={isMetric ? 2 : 1}
            unit={isMetric ? 'ps/mm' : 'ps/in'}
            sep={sep}
          />
          <ReadoutField
            label="Phase Vel (v_p)"
            rawText={`${formatNum((result.velocityFactor ?? 0.55) * 100, 1, sep)}% c`}
          />
        </div>

        {/* 4-Column Model Comparison Strip (Why Hammerstad–Jensen Beats IPC-2141A) */}
        <div className="mt-2.5 grid grid-cols-2 sm:grid-cols-4 gap-1.5 text-[10.5px] font-mono">
          <div className="bg-[#0e1f26] border border-[#53d1cc]/45 rounded px-2 py-1.5">
            <div className="text-[9px] text-[#6edcd8] uppercase">Hammerstad–Jensen</div>
            <div className="text-[13px] font-bold text-white">{formatNum(result.erEff, 4, sep)}</div>
            <div className="text-[9px] text-slate-300">+{formatNum(dispPct, 2, sep)}% disp</div>
          </div>
          <div className="bg-[#0b1119] border border-[rgba(146,165,185,0.18)] rounded px-2 py-1.5">
            <div className="text-[9px] text-slate-400 uppercase">Static (DC)</div>
            <div className="text-[13px] font-bold text-slate-100">{formatNum(result.erEffStatic, 4, sep)}</div>
            <div className="text-[9px] text-slate-400">
              Skew +{formatNum(result.dispersionSkewPsPerIn ?? 0, 2, sep)} ps/in
            </div>
          </div>
          <div className="bg-[#1b150d] border border-amber-500/35 rounded px-2 py-1.5">
            <div className="text-[9px] text-amber-300 uppercase">IPC-2141A Fit</div>
            <div className="text-[13px] font-bold text-amber-200">{formatNum(result.erEffIpc2141, 4, sep)}</div>
            <div className="text-[9px] text-amber-300/85">
              {formatNum(result.ipc2141DelayErrorPct ?? 0, 1, sep)}% t_pd err
            </div>
          </div>
          <div className="bg-[#0b1119] border border-[rgba(146,165,185,0.18)] rounded px-2 py-1.5">
            <div className="text-[9px] text-slate-400 uppercase">Bulk Core / f_TE1</div>
            <div className="text-[13px] font-bold text-slate-100">{formatNum(result.erBulk, 2, sep)}</div>
            <div className="text-[9px] text-slate-400">
              f_TE1 {formatNum(result.cutoffSurfaceWaveGHz ?? 0, 1, sep)} GHz
            </div>
          </div>
        </div>
      </GroupBox>

      {/* 3. Switchable Engineering Charts: Frequency Dispersion vs W/H Geometry Sensitivity */}
      <GroupBox title="Dispersion & Geometry Sensitivity Curves" className="flex-1 flex flex-col">
        <div className="shrink-0 flex flex-wrap items-center justify-between gap-2 mb-2">
          <div className="inline-flex rounded-md bg-[#0b1119] p-0.5 border border-[rgba(146,165,185,0.2)]">
            <button
              type="button"
              onClick={() => setChartView('dispersion')}
              className={`px-2.5 py-1 rounded text-[10.5px] font-mono transition-colors cursor-pointer ${
                chartView === 'dispersion'
                  ? 'bg-[#53d1cc]/20 text-[#6edcd8] font-semibold'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              Frequency Dispersion (10M–25G)
            </button>
            <button
              type="button"
              onClick={() => setChartView('geometry')}
              className={`px-2.5 py-1 rounded text-[10.5px] font-mono transition-colors cursor-pointer ${
                chartView === 'geometry'
                  ? 'bg-[#53d1cc]/20 text-[#6edcd8] font-semibold'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              Geometry Sweep (Er_eff vs W/H)
            </button>
          </div>
          <span className="text-[10px] font-mono text-slate-400">
            {chartView === 'dispersion'
              ? `@ ${formatNum(inputs.freqMHz, 0, sep)} MHz · ΔEr = +${formatNum(dispPct, 2, sep)}% · Z0 = ${formatNum(result.z0Ohms, 1, sep)} Ω`
              : `Active W/H = ${formatNum(wh, 2, sep)} · Core Share = ${formatNum(subPct, 1, sep)}%`}
          </span>
        </div>

        <div className="flex-1 min-h-[195px] w-full bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded p-2 flex flex-col">
          <div className="relative flex-1 min-h-[170px] w-full">
            <div className="absolute inset-0">
              <ResponsiveContainer width="100%" height="100%">
                {chartView === 'dispersion' ? (
                  <LineChart data={dispData} margin={{ top: 8, right: 8, left: -12, bottom: 2 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.14)" />
                    <XAxis dataKey="label" stroke="#64748b" tick={{ fill: '#9ca3af', fontSize: 10 }} />
                    <YAxis
                      yAxisId="left"
                      stroke="#5fd4cf"
                      tick={{ fill: '#9ca3af', fontSize: 10 }}
                      domain={[dispMinY, dispMaxY]}
                      tickFormatter={(v) => Number(v).toFixed(2)}
                    />
                    <YAxis
                      yAxisId="right"
                      orientation="right"
                      stroke="#ddbb83"
                      tick={{ fill: '#d6bc88', fontSize: 10 }}
                      domain={['dataMin - 1', 'dataMax + 1']}
                      tickFormatter={(v) => `${Number(v).toFixed(0)}Ω`}
                    />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#0a0f17',
                        borderRadius: '8px',
                        borderColor: 'rgba(148,163,184,0.28)',
                        fontSize: '11px',
                      }}
                    />
                    <Legend wrapperStyle={{ fontSize: 10, paddingTop: 2 }} />
                    <ReferenceLine
                      yAxisId="left"
                      y={Number((result.erEffStatic ?? 3.27).toFixed(4))}
                      stroke="#64748b"
                      strokeDasharray="3 3"
                      label={{ value: 'Static Er', fill: '#94a3b8', fontSize: 9, position: 'insideBottomLeft' }}
                    />
                    {activeFreqLabel && (
                      <ReferenceLine
                        yAxisId="left"
                        x={activeFreqLabel}
                        stroke="#fde047"
                        strokeDasharray="3 3"
                      />
                    )}
                    <Line
                      yAxisId="left"
                      type="monotone"
                      dataKey="erEff"
                      name="Er_eff(f)"
                      stroke="#5fd4cf"
                      strokeWidth={2.4}
                      dot={{ r: 2.5, fill: '#5fd4cf' }}
                    />
                    <Line
                      yAxisId="right"
                      type="monotone"
                      dataKey="z0"
                      name="Z0(f) [Ω]"
                      stroke="#ddbb83"
                      strokeWidth={1.7}
                      strokeDasharray="4 2"
                      dot={false}
                    />
                    {activeFreqLabel && (
                      <ReferenceDot
                        yAxisId="left"
                        x={activeFreqLabel}
                        y={Number((result.erEff ?? 3.28).toFixed(4))}
                        r={4.5}
                        fill="#fde047"
                        stroke="#0b1119"
                        strokeWidth={1.5}
                      />
                    )}
                  </LineChart>
                ) : (
                  <LineChart data={geomData} margin={{ top: 8, right: 8, left: -12, bottom: 2 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.14)" />
                    <XAxis
                      dataKey="wh"
                      type="number"
                      domain={[0, 8]}
                      stroke="#64748b"
                      tick={{ fill: '#9ca3af', fontSize: 10 }}
                    />
                    <YAxis
                      yAxisId="left"
                      stroke="#5fd4cf"
                      tick={{ fill: '#9ca3af', fontSize: 10 }}
                      domain={[
                        (d) => Math.max(1, Number((d - 0.15).toFixed(2))),
                        () => Number((result.erBulk + 0.15).toFixed(2)),
                      ]}
                    />
                    <YAxis
                      yAxisId="right"
                      orientation="right"
                      stroke="#f59e0b"
                      tick={{ fill: '#fbbf24', fontSize: 10 }}
                      domain={[0, 100]}
                      unit="%"
                    />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#0a0f17',
                        borderRadius: '8px',
                        borderColor: 'rgba(148,163,184,0.28)',
                        fontSize: '11px',
                      }}
                      labelFormatter={(l) => `Aspect Ratio W/H: ${l}`}
                    />
                    <Legend wrapperStyle={{ fontSize: 10, paddingTop: 2 }} />
                    <ReferenceLine
                      yAxisId="left"
                      y={result.erBulk}
                      stroke="#e69f28"
                      strokeDasharray="4 4"
                      label={{ value: `Bulk Dk (${result.erBulk})`, fill: '#e69f28', fontSize: 9.5, position: 'insideTopRight' }}
                    />
                    <Line
                      yAxisId="left"
                      type="monotone"
                      dataKey="erEff"
                      name="Er_eff(W/H)"
                      stroke="#5fd4cf"
                      strokeWidth={2.4}
                      dot={{ r: 2.5 }}
                    />
                    <Line
                      yAxisId="right"
                      type="monotone"
                      dataKey="subFieldPct"
                      name="Core Field Share q (%)"
                      stroke="#f59e0b"
                      strokeWidth={1.8}
                      strokeDasharray="4 2"
                      dot={false}
                    />
                    {wh <= 8 && (
                      <ReferenceDot
                        yAxisId="left"
                        x={Number(wh.toFixed(2))}
                        y={Number((result.erEff ?? 3.28).toFixed(4))}
                        r={4.5}
                        fill="#fde047"
                        stroke="#0b1119"
                        strokeWidth={1.5}
                      />
                    )}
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

          <div className="col-span-2 flex items-center justify-between bg-[#10161e] border border-[rgba(146,165,185,0.18)] rounded px-2.5 py-1.5">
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
                !inputs.useCustomEr ? 'opacity-50' : 'border-[#53d1cc]/65'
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
