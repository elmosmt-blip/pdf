import React, { useMemo } from 'react';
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
import {
  BASE_COPPER_OPTIONS,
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
import { SPACING_CATEGORIES, calcViaProperties } from '../../engine/calculators/index.js';
import { FabPresetStrip } from '../FabPresetStrip.jsx';
import {
  GroupBox,
  NumField,
  ReadoutField,
  SelectField,
  SliderField,
} from '../FieldWidgets.jsx';

// ----------------------------------------------------------------------------
// 7. Via Properties (Complete IPC-2152 Electrical, Thermal, Array & Sweep View)
// ----------------------------------------------------------------------------
export function ViaPropertiesTab({ inputs, result, globalOpts, programOpts, onChange }) {
  const sep = programOpts.decimalSeparator;
  const units = globalOpts.units;
  const sUnit = smallLenUnit(units);
  const aUnit = smallAreaUnit(units);
  const isStubMode = globalOpts.viaPropertySelection === 'Via Stub Length';

  const sweepData = useMemo(() => {
    const drillsMils = [4, 6, 8, 10, 12, 16, 20, 24, 30];
    return drillsMils.map((d) => {
      const pad = Math.max(inputs.padDiamMils, d + 8);
      const anti = Math.max(inputs.antipadDiamMils, pad + 14);
      const r = calcViaProperties(
        { ...inputs, holeDiamMils: d, padDiamMils: pad, antipadDiamMils: anti },
        globalOpts,
        programOpts
      );
      return {
        drill: Number(toDisplaySmallLen(d, units).toFixed(units === 'Metric' ? 2 : 0)),
        z0: Number(r.viaImpedanceOhms.toFixed(1)),
        amps: Number(r.viaCurrentAmps.toFixed(2)),
      };
    });
  }, [inputs, globalOpts, programOpts, units]);

  return (
    <div className="flex-1 flex flex-col gap-3">
      <GroupBox title="Via Characteristics" className="shrink-0">
        <div className="flex flex-col gap-3">
          {/* Geometry Inputs */}
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
            <NumField
              label="Via Hole Diameter"
              value={Number(toDisplaySmallLen(inputs.holeDiamMils, units).toFixed(3))}
              onChange={(v) => onChange('holeDiamMils', fromDisplaySmallLen(v, units))}
              unit={sUnit}
              step={units === 'Metric' ? 0.02 : 1}
            />
            <NumField
              label="Internal Pad Diameter"
              value={Number(toDisplaySmallLen(inputs.padDiamMils, units).toFixed(3))}
              onChange={(v) => onChange('padDiamMils', fromDisplaySmallLen(v, units))}
              unit={sUnit}
              step={units === 'Metric' ? 0.05 : 1}
            />
            <NumField
              label="Ref Plane Opening Diam"
              value={Number(toDisplaySmallLen(inputs.antipadDiamMils, units).toFixed(3))}
              onChange={(v) => onChange('antipadDiamMils', fromDisplaySmallLen(v, units))}
              unit={sUnit}
              step={units === 'Metric' ? 0.05 : 2}
            />
            <NumField
              label="Via Height"
              value={Number(toDisplaySmallLen(inputs.viaHeightMils, units).toFixed(3))}
              onChange={(v) => onChange('viaHeightMils', fromDisplaySmallLen(v, units))}
              unit={sUnit}
              step={units === 'Metric' ? 0.1 : 2}
            />
            <NumField
              label="Via Plating Thickness"
              value={Number(toDisplaySmallLen(inputs.platingThicknessMils, units).toFixed(4))}
              onChange={(v) => onChange('platingThicknessMils', fromDisplaySmallLen(v, units))}
              unit={sUnit}
              step={units === 'Metric' ? 0.005 : 0.1}
            />
            <NumField
              label="Parallel Via Array (N)"
              value={inputs.viaCount ?? 10}
              onChange={(v) => onChange('viaCount', Math.max(1, Math.round(v)))}
              unit="vias"
              step={1}
              min={1}
            />
          </div>

          {isStubMode && (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 bg-[#10161e] border border-amber-500/40 rounded p-2.5">
              <NumField
                label="Unused Via Stub Length"
                value={Number(toDisplaySmallLen(inputs.stubLengthMils, units).toFixed(3))}
                onChange={(v) => onChange('stubLengthMils', fromDisplaySmallLen(v, units))}
                unit={sUnit}
                step={units === 'Metric' ? 0.05 : 2}
              />
              <ReadoutField
                label="Quarter-Wave Stub Resonance (f_stub)"
                value={result.stubResonanceGHz}
                decimals={3}
                unit="GHz"
                sep={sep}
                highlight={result.stubResonanceGHz < 12 ? 'red' : 'emerald'}
              />
            </div>
          )}

          <div className="flex items-center justify-between text-[10.5px] text-slate-400 border-b border-[rgba(146,165,185,0.18)] pb-1 gap-2 flex-wrap">
            <span>IPC-2152 w/ modifiers ({globalOpts.viaLayerSet})</span>
            <span className="font-mono text-[#53d1cc]">
              C = 1.41·Er·T·D1/(D2−D1) · L = 5.08·h·[ln(4h/d)+1]
            </span>
          </div>

          {/* Primary 3x3 Electrical Results */}
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
            <ReadoutField label="Via Capacitance" value={result.viaCapacitancePf} decimals={4} unit="pF" sep={sep} />
            <ReadoutField label="Via DC Resistance" value={result.viaDcResistanceOhms} decimals={5} unit="Ohms" sep={sep} />
            <ReadoutField label="Power Dissipation" value={result.powerDissipationW} decimals={5} unit="Watts" sep={sep} />
            <ReadoutField label="Via Inductance" value={result.viaInductanceNh} decimals={4} unit="nH" sep={sep} />
            <ReadoutField label="Resonant Frequency" value={result.resonantFreqMHz} decimals={3} unit="MHz" sep={sep} />
            <ReadoutField
              label="Cross Section"
              value={toDisplayAreaSmall(result.crossSectionSqMils, units)}
              decimals={units === 'Metric' ? 4 : 2}
              unit={aUnit}
              sep={sep}
            />
            <ReadoutField
              label="Via Impedance"
              value={result.viaImpedanceOhms}
              decimals={3}
              unit="Ohms"
              sep={sep}
              highlight={Math.abs(result.viaImpedanceOhms - 50) > 15 ? 'amber' : 'emerald'}
            />
            <ReadoutField label="Step Response" value={result.stepResponsePs} decimals={4} unit="ps" sep={sep} />
            <ReadoutField
              label="Via Current"
              value={result.viaCurrentAmps}
              decimals={4}
              unit="Amps"
              sep={sep}
              highlight="emerald"
            />
          </div>
        </div>
      </GroupBox>

      {/* Thermal, Voltage Drop, Aspect Ratio & Drill Sweep Card */}
      <GroupBox
        title="Thermal, Voltage Drop & Drill Diameter Sweep"
        className="flex-1 flex flex-col"
      >
        <div className="flex-1 min-h-0 flex flex-col gap-3">
          <div className="shrink-0 grid grid-cols-2 sm:grid-cols-3 gap-2">
            <ReadoutField
              label="Aspect Ratio"
              rawText={`${formatNum(result.aspectRatio, 2, sep)}:1`}
              highlight={result.aspectRatio > 10 ? 'red' : result.aspectRatio > 8 ? 'amber' : 'emerald'}
            />
            <ReadoutField label="Current Density (J)" value={result.currentDensityAMil2} decimals={4} unit="A/mil²" sep={sep} />
            <ReadoutField label="Via Temperature" value={result.viaTempC} decimals={1} unit="°C" sep={sep} />
            <ReadoutField label="Voltage Drop" value={result.voltageDropMv} decimals={4} unit="mV" sep={sep} />
            <ReadoutField label="Power (dBm)" value={result.powerDissipationDbm} decimals={4} unit="dBm" sep={sep} />
            <ReadoutField
              label={`Thermal Rth (1 / ${inputs.viaCount ?? 10}×)`}
              rawText={`${formatNum(result.thermalResistanceCW, 1, sep)} / ${formatNum(result.thermalResistancePerArrayCW, 1, sep)} °C/W`}
            />
          </div>

          {result.backdrillDfm && result.ipc6012f && (
            <div className="shrink-0 grid grid-cols-1 sm:grid-cols-2 gap-2 text-[10.5px] font-mono">
              <div className="px-2.5 py-1.5 rounded bg-[#0b1119] border border-[rgba(146,165,185,0.16)] flex items-center justify-between gap-2">
                <span className="text-slate-400">Backdrill Bit / Min Antipad</span>
                <span className={result.backdrillDfm.antipadOk ? 'text-[#53d1cc]' : 'text-[#f6c343]'}>
                  Ø{formatNum(toDisplaySmallLen(result.backdrillDfm.bitNomMils, units), units === 'Metric' ? 2 : 0, sep)} / ≥Ø{formatNum(toDisplaySmallLen(result.backdrillDfm.minAntipadMils, units), units === 'Metric' ? 2 : 0, sep)} {sUnit} (±2 mil depth)
                </span>
              </div>
              <div className="px-2.5 py-1.5 rounded bg-[#0b1119] border border-[rgba(146,165,185,0.16)] flex items-center justify-between gap-2">
                <span className="text-slate-400">IPC-6012F Wall ({formatNum(result.ipc6012f.platingThicknessUm, 1, sep)} µm)</span>
                <span className={result.ipc6012f.class3AvgPass ? 'text-[#4caf50]' : result.ipc6012f.class2AvgPass ? 'text-[#53d1cc]' : 'text-[#f44336]'}>
                  {result.ipc6012f.class3AvgPass ? 'Class 3 PASS (≥25µm)' : result.ipc6012f.class2AvgPass ? 'Class 2 PASS (≥20µm)' : 'Below Class 2 (<20µm)'}
                </span>
              </div>
            </div>
          )}

          <div className="flex-1 min-h-[165px] w-full bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded p-2 flex flex-col">
            <div className="shrink-0 flex items-center justify-between text-[10px] font-mono text-gray-400 mb-1">
              <span>Via Impedance (Ω) &amp; Current (A) vs Hole Diameter ({sUnit})</span>
              <span className="text-[#53d1cc]">Active Drill: {formatNum(toDisplaySmallLen(inputs.holeDiamMils, units), units === 'Metric' ? 2 : 0, sep)} {sUnit}</span>
            </div>
            <div className="relative flex-1 min-h-[135px] w-full">
              <div className="absolute inset-0">
                <ResponsiveContainer width="100%" height="100%">
              <LineChart data={sweepData} margin={{ top: 4, right: 12, left: -14, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(146,165,185,0.14)" />
                <XAxis dataKey="drill" tick={{ fill: '#9ca3af', fontSize: 10 }} />
                <YAxis yAxisId="left" tick={{ fill: '#5fd4cf', fontSize: 10 }} />
                <YAxis yAxisId="right" orientation="right" tick={{ fill: '#34d399', fontSize: 10 }} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#10161e', borderColor: 'rgba(146,165,185,0.28)', fontSize: 11 }}
                  labelFormatter={(l) => `Drill: ${l} ${sUnit}`}
                />
                <ReferenceLine yAxisId="left" y={50} stroke="#ddbb83" strokeDasharray="4 4" />
                <Line yAxisId="left" type="monotone" dataKey="z0" name="Z0 (Ω)" stroke="#53d1cc" strokeWidth={2} dot={{ r: 2.5 }} />
                <Line yAxisId="right" type="monotone" dataKey="amps" name="Current (A)" stroke="#ddbb83" strokeWidth={2} dot={{ r: 2.5 }} />
              </LineChart>
            </ResponsiveContainer>
              </div>
            </div>
          </div>
        </div>
      </GroupBox>
    </div>
  );
}

// ----------------------------------------------------------------------------
// 8. Padstack Calculator (IPC-2221/2222 Drill, Ring, Solder Mask, Thermal Spokes)
// ----------------------------------------------------------------------------
export function PadstackTab({ inputs, result, globalOpts, programOpts, onChange }) {
  const sep = programOpts.decimalSeparator;
  const units = globalOpts.units;
  const sUnit = smallLenUnit(units);
  const aUnit = smallAreaUnit(units);

  return (
    <div className="grid grid-cols-1 2xl:grid-cols-2 gap-3">
      <GroupBox title="Padstack & Thermal Relief Specification">
        <div className="grid grid-cols-2 gap-2.5">
          <SelectField
            label="Hole Type"
            value={inputs.holeType}
            onChange={(v) => onChange('holeType', v)}
            options={['PTH', 'NPTH', 'Via']}
          />
          <SelectField
            label="IPC-2222 Density Level"
            value={inputs.densityLevel}
            onChange={(v) => onChange('densityLevel', v)}
            options={['Level A (Most)', 'Level B (Nominal)', 'Level C (Least)']}
          />
          <SelectField
            label="IPC-6012F Acceptance Class"
            value={inputs.ipcClass || 'Class 2'}
            onChange={(v) => onChange('ipcClass', v)}
            options={[
              { id: 'Class 2', label: 'Class 2 (Dedicated Service)' },
              { id: 'Class 3', label: 'Class 3 (High-Rel / 0° Breakout)' },
            ]}
          />
          <SelectField
            label="PCB Layer Count"
            value={String(inputs.layerCount || 4)}
            onChange={(v) => onChange('layerCount', Number(v))}
            options={['2', '4', '6', '8', '10', '12', '16'].map((n) => ({
              id: n,
              label: `${n}L ${Number(n) > 8 ? '(>8L +2 mil)' : '(≤8L)'}`,
            }))}
          />
          <NumField
            label={inputs.holeType === 'Via' ? 'Target Finished Hole' : 'Component Lead Diam'}
            value={Number(toDisplaySmallLen(inputs.leadDiamMils, units).toFixed(3))}
            onChange={(v) => onChange('leadDiamMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Board Thickness"
            value={Number(toDisplaySmallLen(inputs.boardThicknessMils, units).toFixed(2))}
            onChange={(v) => onChange('boardThicknessMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Solder Mask Expansion"
            value={Number(toDisplaySmallLen(inputs.solderMaskExpMils, units).toFixed(3))}
            onChange={(v) => onChange('solderMaskExpMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <SelectField
            label="Thermal Relief Spokes"
            value={String(inputs.thermalSpokes)}
            onChange={(v) => onChange('thermalSpokes', Number(v))}
            options={[
              { id: '4', label: '4 Spokes (Standard)' },
              { id: '2', label: '2 Spokes (High Isolation)' },
              { id: '0', label: '0 Spokes (Solid Plane)' },
            ]}
          />
          <NumField
            label="Thermal Spoke Width"
            value={Number(toDisplaySmallLen(inputs.spokeWidthMils, units).toFixed(3))}
            onChange={(v) => onChange('spokeWidthMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Thermal Clearance"
            value={Number(toDisplaySmallLen(inputs.thermalClearanceMils, units).toFixed(3))}
            onChange={(v) => onChange('thermalClearanceMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
        </div>
      </GroupBox>

      <GroupBox title="Calculated Padstack Dimensions">
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
          <ReadoutField
            label="Finished Hole Size"
            value={toDisplaySmallLen(result.finishedHoleMils, units)}
            decimals={units === 'Metric' ? 3 : 2}
            unit={sUnit}
            sep={sep}
          />
          <ReadoutField
            label="Drill Tool Size"
            value={toDisplaySmallLen(result.drillSizeMils, units)}
            decimals={units === 'Metric' ? 3 : 2}
            unit={sUnit}
            sep={sep}
            highlight="emerald"
          />
          <ReadoutField
            label={result.isNpthKeepout ? 'NPTH Copper Keepout Ø' : 'Pad Diameter'}
            value={toDisplaySmallLen(result.padDiamMils, units)}
            decimals={units === 'Metric' ? 3 : 2}
            unit={sUnit}
            sep={sep}
            highlight="emerald"
          />
          <ReadoutField
            label={result.isNpthKeepout ? 'Plated Annular Ring' : 'Annular Ring'}
            rawText={result.isNpthKeepout ? 'None (NPTH)' : undefined}
            value={result.isNpthKeepout ? undefined : toDisplaySmallLen(result.actualAnnularRingMils, units)}
            decimals={units === 'Metric' ? 3 : 2}
            unit={sUnit}
            sep={sep}
            highlight={!result.isNpthKeepout && result.actualAnnularRingMils < 3 ? 'red' : 'default'}
          />
          <ReadoutField
            label="Solder Mask Opening"
            value={toDisplaySmallLen(result.solderMaskOpeningMils, units)}
            decimals={units === 'Metric' ? 3 : 2}
            unit={sUnit}
            sep={sep}
          />
          <ReadoutField
            label="Antipad Diameter"
            value={toDisplaySmallLen(result.antipadDiamMils, units)}
            decimals={units === 'Metric' ? 3 : 2}
            unit={sUnit}
            sep={sep}
          />
          <ReadoutField
            label="Thermal Relief ID / OD"
            rawText={`${formatNum(toDisplaySmallLen(result.thermalIdMils, units), 1, sep)} / ${formatNum(toDisplaySmallLen(result.thermalOdMils, units), 1, sep)} ${sUnit}`}
          />
          <ReadoutField
            label="Spoke Area / Current"
            rawText={`${formatNum(toDisplayAreaSmall(result.spokeTotalAreaSqMils, units), 1, sep)} ${aUnit} (${formatNum(result.spokeCurrentCapAmps, 2, sep)} A)`}
          />
          <ReadoutField
            label="Drill Aspect Ratio"
            rawText={`${formatNum(result.aspectRatio, 2, sep)}:1`}
            highlight={result.aspectRatio > 10 ? 'amber' : 'default'}
          />
        </div>
        {result.formulaRef && (
          <div className="mt-2.5 px-2.5 py-1.5 rounded bg-[#0b1119] border border-[rgba(146,165,185,0.16)] flex flex-wrap items-center justify-between gap-2 text-[10.5px] font-mono">
            <span className="text-slate-300">{result.formulaRef}</span>
            <span className={result.teardropsRecommended ? 'text-[#f6c343]' : 'text-[#4caf50]'}>
              {result.teardropsRecommended ? 'Teardrops Recommended (Class 3 / Tight AR)' : 'Standard Pad Entry OK'}
            </span>
          </div>
        )}
      </GroupBox>
    </div>
  );
}

// ----------------------------------------------------------------------------
// 9. Mechanical Information (Stackup, Tolerances, Aspect Ratio, Mass, Area)
// ----------------------------------------------------------------------------
export function MechanicalTab({
  inputs,
  result,
  globalOpts,
  programOpts,
  onChange,
  activeFabId,
  onApplyFabPreset,
}) {
  const sep = programOpts.decimalSeparator;
  const units = globalOpts.units;
  const sUnit = smallLenUnit(units);
  const lUnit = largeLenUnit(units);

  return (
    <div className="flex flex-col gap-3">
      <FabPresetStrip activeFabId={activeFabId} onApplyFabPreset={onApplyFabPreset} compact />
      <div className="grid grid-cols-1 2xl:grid-cols-12 gap-3">
      <GroupBox title="PCB Dimensions & Stackup Build" className="2xl:col-span-5">
        <div className="grid grid-cols-2 gap-2">
          <NumField
            label="Board Length"
            value={Number(toDisplayLargeLen(inputs.boardLengthIn, units).toFixed(2))}
            onChange={(v) => onChange('boardLengthIn', fromDisplayLargeLen(v, units))}
            unit={lUnit}
          />
          <NumField
            label="Board Width"
            value={Number(toDisplayLargeLen(inputs.boardWidthIn, units).toFixed(2))}
            onChange={(v) => onChange('boardWidthIn', fromDisplayLargeLen(v, units))}
            unit={lUnit}
          />
          <SelectField
            label="Layer Count"
            value={String(inputs.layerCount)}
            onChange={(v) => onChange('layerCount', Number(v))}
            options={['2', '4', '6', '8', '10', '12', '16'].map((n) => ({
              id: n,
              label: `${n} Layers`,
            }))}
          />
          <SelectField
            label="Inner Copper Weight"
            value={inputs.innerCopperId}
            onChange={(v) => onChange('innerCopperId', v)}
            options={BASE_COPPER_OPTIONS.slice(0, 6)}
          />
          <NumField
            label="Core Thickness"
            value={Number(toDisplaySmallLen(inputs.coreThicknessMils, units).toFixed(2))}
            onChange={(v) => onChange('coreThicknessMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Prepreg Thickness"
            value={Number(toDisplaySmallLen(inputs.prepregThicknessMils, units).toFixed(2))}
            onChange={(v) => onChange('prepregThicknessMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Smallest Drill Diam"
            value={Number(toDisplaySmallLen(inputs.minDrillMils, units).toFixed(3))}
            onChange={(v) => onChange('minDrillMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Copper Coverage"
            value={inputs.copperCoveragePct}
            onChange={(v) => onChange('copperCoveragePct', v)}
            unit="%"
            step={5}
          />
          <SelectField
            label="Bow & Twist Assembly (IPC-6012)"
            value={inputs.assemblyType || 'SMT'}
            onChange={(v) => onChange('assemblyType', v)}
            options={[
              { id: 'SMT', label: 'SMT Standard (≤ 0.75%)' },
              { id: 'Fine-Pitch / BGA', label: 'Fine-Pitch / BGA (≤ 0.50%)' },
              { id: 'Non-SMT / Through-Hole', label: 'Non-SMT / THT (≤ 1.50%)' },
            ]}
          />
          <SelectField
            label="Drill Tolerance & IPC Class"
            value={`${inputs.drillTolMode || 'Standard (IPC-6012)'}|${inputs.ipcClass || 'Class 2'}`}
            onChange={(v) => {
              const [dm, cls] = v.split('|');
              onChange({ drillTolMode: dm, ipcClass: cls });
            }}
            options={[
              { id: 'Standard (IPC-6012)|Class 2', label: 'Std ±3/±2 mil · Class 2' },
              { id: 'Standard (IPC-6012)|Class 3', label: 'Std ±3/±2 mil · Class 3' },
              { id: 'Tight / Press-Fit|Class 3', label: 'Tight ±2/±1 mil · Class 3' },
            ]}
          />
          <SliderField
            label="3D Exploded View Expansion"
            value={inputs.explodeFactor ?? 0.65}
            min={0.15}
            max={1.4}
            step={0.05}
            onChange={(v) => onChange('explodeFactor', v)}
            displayText={`${Math.round((inputs.explodeFactor ?? 0.65) * 100)}%`}
            className="col-span-2"
          />
        </div>
      </GroupBox>

      <GroupBox title="Stackup Thickness, Tolerances & Mass Summary" className="2xl:col-span-7">
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 mb-2.5">
          <ReadoutField
            label="Total Stackup Thickness"
            rawText={`${formatNum(result.totalThicknessMils, 2, sep)} mils (${formatNum(result.totalThicknessMm, 2, sep)} mm)`}
            highlight="emerald"
          />
          <ReadoutField
            label="Pressing Tolerance (IPC-6012)"
            rawText={`±${formatNum(result.thicknessTolPct, result.thicknessTolPct === 10 ? 0 : 1, sep)}% (±${formatNum(toDisplaySmallLen(result.thicknessTolMils, units), 2, sep)} ${sUnit})`}
          />
          <ReadoutField
            label="Drill Aspect Ratio"
            rawText={`${formatNum(result.aspectRatio, 2, sep)}:1`}
            highlight={result.aspectRatio > 10 ? 'red' : result.aspectRatio > 8 ? 'amber' : 'emerald'}
          />
          <ReadoutField
            label="Board Area"
            rawText={
              units === 'Metric'
                ? `${formatNum(result.areaCm2, 2, sep)} cm²`
                : `${formatNum(result.areaSqIn, 2, sep)} Sq.In`
            }
          />
          <ReadoutField
            label="Total PCB Mass"
            rawText={`${formatNum(result.totalMassG, 1, sep)} g (${formatNum(result.totalMassOz, 2, sep)} oz)`}
          />
          <ReadoutField
            label={`Bow & Twist (${formatNum(result.bowTwistLimitPct ?? 0.75, 2, sep)}%)`}
            rawText={`Bow L/W ${formatNum(toDisplaySmallLen(result.maxBowLengthMils ?? result.maxBowTwistMils, units), 1, sep)}/${formatNum(toDisplaySmallLen(result.maxBowWidthMils ?? result.maxBowTwistMils, units), 1, sep)} · Twist ${formatNum(toDisplaySmallLen(result.maxTwistMils ?? result.maxBowTwistMils * 2, units), 1, sep)} ${sUnit}`}
          />
        </div>

        {/* IPC-6012F Finished Cu (Table 3-17/3-18) + Min 65 µm Dielectric + Hole Tol */}
        {result.ipc6012fOuterCu && (
          <div className="mb-2.5 grid grid-cols-1 sm:grid-cols-3 gap-2 text-[10px] font-mono">
            <div className="px-2 py-1.5 rounded bg-[#0b1119] border border-[rgba(146,165,185,0.16)]">
              <div className="text-slate-400">IPC-6012F Min Cu ({result.ipcClass})</div>
              <div className="text-[#53d1cc]">
                Ext ≥ {formatNum(result.ipc6012fOuterCu.minFinishedUm, 1, sep)} µm · Int ≥ {formatNum(result.ipc6012fInnerCu.minFinishedUm, 1, sep)} µm
              </div>
            </div>
            <div className="px-2 py-1.5 rounded bg-[#0b1119] border border-[rgba(146,165,185,0.16)]">
              <div className="text-slate-400">Hole Tol (PTH / NPTH)</div>
              <div className="text-slate-200">
                ±{formatNum(toDisplaySmallLen(result.drillTolPthMils, units), units === 'Metric' ? 3 : 1, sep)} / ±{formatNum(toDisplaySmallLen(result.drillTolNpthMils, units), units === 'Metric' ? 3 : 1, sep)} {sUnit}
              </div>
            </div>
            <div className="px-2 py-1.5 rounded bg-[#0b1119] border border-[rgba(146,165,185,0.16)]">
              <div className="text-slate-400">IPC-6012F Min Dielectric</div>
              <div className={result.ipc6012fMinDielOk ? 'text-[#4caf50]' : 'text-[#f6c343]'}>
                {formatNum(result.minDielectricLayerMils, 2, sep)} mil {result.ipc6012fMinDielOk ? '≥ 2.56 mil (65µm) OK' : '< 2.56 mil WARN'}
              </div>
            </div>
          </div>
        )}

        {/* Layer Stackup Breakdown */}
        <div className="max-h-[120px] overflow-y-auto border border-[rgba(146,165,185,0.18)] rounded bg-[#0b1119]">
          <table className="w-full text-[11px] font-mono">
            <thead className="bg-[#10161e] text-slate-400 sticky top-0">
              <tr>
                <th className="text-left px-2 py-1 font-sans">Layer</th>
                <th className="text-left px-2 py-1 font-sans">Material</th>
                <th className="text-right px-2 py-1 font-sans">Thickness</th>
              </tr>
            </thead>
            <tbody>
              {result.stackupLayers.map((l, idx) => (
                <tr key={idx} className="border-t border-[rgba(146,165,185,0.18)]">
                  <td className="px-2 py-0.5 text-slate-100 font-sans">{l.name}</td>
                  <td className="px-2 py-0.5 uppercase text-[10px] text-[#53d1cc]">{l.type}</td>
                  <td className="px-2 py-0.5 text-right text-slate-200">
                    {formatNum(toDisplaySmallLen(l.thicknessMils, units), units === 'Metric' ? 3 : 2, sep)} {sUnit}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </GroupBox>
      </div>
    </div>
  );
}

// ----------------------------------------------------------------------------
// 10. Min Conductor Spacing (IPC-2221B / IPC-9592B)
// ----------------------------------------------------------------------------
export function MinSpacingTab({ inputs, result, globalOpts, programOpts, onChange }) {
  const sep = programOpts.decimalSeparator;
  const units = globalOpts.units;
  const sUnit = smallLenUnit(units);

  return (
    <div className="grid grid-cols-1 2xl:grid-cols-2 gap-3">
      <GroupBox title="Voltage, Altitude & Coating Parameters">
        <div className="grid grid-cols-2 gap-2.5">
          <SelectField
            label="Spacing Standard"
            value={inputs.standard}
            onChange={(v) => onChange('standard', v)}
            options={['IPC-2221B', 'IPC-9592B']}
          />
          <NumField
            label="Peak / DC Voltage"
            value={inputs.voltagePeak}
            onChange={(v) => onChange('voltagePeak', v)}
            unit="V"
            step={10}
            min={0}
          />
          <SelectField
            label="Conductor Coating / Layer Category"
            value={inputs.category}
            onChange={(v) => onChange('category', v)}
            options={SPACING_CATEGORIES}
            className="col-span-2"
          />
          <NumField
            label="Operating Altitude"
            value={inputs.altitudeM}
            onChange={(v) => onChange('altitudeM', v)}
            unit="m"
            step={500}
            hint={inputs.altitudeM > 3050 ? '>3050m Paschen!' : '≤3050m'}
          />
          <NumField
            label="Actual Design Spacing"
            value={Number(toDisplaySmallLen(inputs.actualSpacingMils, units).toFixed(3))}
            onChange={(v) => onChange('actualSpacingMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
            step={units === 'Metric' ? 0.05 : 2}
          />
        </div>
      </GroupBox>

      <GroupBox title="Required Clearance & Breakdown Assessment">
        <div className="grid grid-cols-2 gap-2.5">
          <ReadoutField
            label="Minimum Clearance (mils)"
            value={result.minMils}
            decimals={2}
            unit="mils"
            sep={sep}
            highlight="emerald"
          />
          <ReadoutField
            label="Minimum Clearance (mm)"
            value={result.minMm}
            decimals={4}
            unit="mm"
            sep={sep}
            highlight="emerald"
          />
          <ReadoutField
            label="Recommended (+25% Margin)"
            rawText={`${formatNum(result.recommendedMils, 2, sep)} mils (${formatNum(result.recommendedMm, 3, sep)} mm)`}
          />
          <ReadoutField
            label="Safety Margin vs Actual"
            rawText={`${result.marginPct >= 0 ? '+' : ''}${formatNum(result.marginPct, 1, sep)} %`}
            highlight={result.status === 'critical' ? 'red' : result.status === 'warn' ? 'amber' : 'emerald'}
          />
          <ReadoutField
            label="Electric Field Stress"
            value={result.eFieldVPerMil}
            decimals={2}
            unit="V/mil"
            sep={sep}
          />
          <ReadoutField
            label="Dielectric Gradient"
            value={result.eFieldKvPerMm}
            decimals={3}
            unit="kV/mm"
            sep={sep}
            highlight={result.eFieldKvPerMm > 1.5 ? 'amber' : 'default'}
          />
        </div>
        {result.featureClearances && (
          <div className="mt-2.5 grid grid-cols-3 gap-2 text-[10px] font-mono">
            <div className="px-2 py-1.5 rounded bg-[#0b1119] border border-[rgba(146,165,185,0.16)]">
              <div className="text-slate-400">Routed Edge</div>
              <div className="text-[#53d1cc]">≥ {formatNum(toDisplaySmallLen(result.featureClearances.routedBoardEdgeMils, units), units === 'Metric' ? 2 : 1, sep)} {sUnit}</div>
            </div>
            <div className="px-2 py-1.5 rounded bg-[#0b1119] border border-[rgba(146,165,185,0.16)]">
              <div className="text-slate-400">V-Score Edge</div>
              <div className="text-[#53d1cc]">≥ {formatNum(toDisplaySmallLen(result.featureClearances.vScoreEdgeMils, units), units === 'Metric' ? 2 : 1, sep)} {sUnit}</div>
            </div>
            <div className="px-2 py-1.5 rounded bg-[#0b1119] border border-[rgba(146,165,185,0.16)]">
              <div className="text-slate-400">Drill-to-Cu</div>
              <div className="text-[#53d1cc]">≥ {formatNum(toDisplaySmallLen(result.featureClearances.drillToCopperMils, units), units === 'Metric' ? 2 : 1, sep)} {sUnit}</div>
            </div>
          </div>
        )}
        {result.cafRisk && (
          <div className="mt-2 px-2.5 py-2 rounded border bg-amber-500/10 border-amber-400/35 text-amber-200 text-[11px] leading-snug">
            <span className="font-mono font-bold mr-1.5">[CAF RISK]</span>
            {result.cafNote}
          </div>
        )}
        {result.ipc9592RegimeNote && (
          <div
            className={`mt-2.5 px-2.5 py-2 rounded border text-[11px] leading-snug ${
              result.ipc9592Regime === 'hv-linear'
                ? 'bg-amber-500/10 border-amber-400/35 text-amber-200'
                : 'bg-sky-500/10 border-sky-400/35 text-sky-200'
            }`}
          >
            <span className="font-mono font-bold mr-1.5">
              [{result.ipc9592Regime === 'hv-linear' ? 'IPC-9592B >100 V' : 'IPC-9592B ≤100 V'}]
            </span>
            {result.ipc9592RegimeNote}
          </div>
        )}
      </GroupBox>
    </div>
  );
}
