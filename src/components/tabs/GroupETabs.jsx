import React from 'react';
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceDot,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Plus, Trash2, CheckCircle2 } from 'lucide-react';
import {
  GroupBox,
  NumField,
  SelectField,
  ReadoutField,
  RadioList,
  SliderField,
  ToggleSwitch,
  ActionButton,
} from '../FieldWidgets.jsx';
import {
  formatNum,
  smallLenUnit,
  largeLenUnit,
  toDisplaySmallLen,
  fromDisplaySmallLen,
  toDisplayLargeLen,
  fromDisplayLargeLen,
} from '../../engine/units.js';
import {
  buildDefaultStackupLayers,
  PREPREG_PLY_CATALOG,
} from '../../engine/calculators/ext_stackup_planner.js';
import {
  IPC_DFM_CLASSES,
  MASK_IMAGING_MODES,
  SMD_PACKAGE_PRESETS,
  SOLDER_MASK_COLORS,
} from '../../engine/calculators/ext_dfm_mask_ring.js';
import { ROUGHNESS_FOIL_PRESETS } from '../../engine/calculators/ext_loss_roughness.js';
import {
  IEC_STANDARD_MODES,
  IEC_OVC_OPTIONS,
  IEC_INSULATION_TYPES,
  IEC_POLLUTION_DEGREES,
  IEC_FIELD_CONDITIONS,
  IEC_BARRIER_TYPES,
  IEC_COATING_OPTIONS,
  IEC_CTI_GROUPS,
  IEC_PRESETS,
} from '../../engine/calculators/ext_iec_creepage.js';
import {
  APERTURE_SHAPES,
  STENCIL_TECH_OPTIONS,
  POWDER_TYPES,
  SMT_COMPONENT_PRESETS,
} from '../../engine/calculators/ext_stencil_spi.js';
import { ImpedanceEtchToleranceCard } from '../ImpedanceEtchToleranceCard.jsx';
import { FabPresetStrip, EdaQuickExportBar } from '../FabPresetStrip.jsx';

// ============================================================================
// EXT-1: Stackup Builder & Impedance Planner
// ============================================================================
export function ExtStackupPlannerTab({
  inputs,
  result,
  globalOpts,
  programOpts,
  onChange,
  activeFabId,
  onApplyFabPreset,
  onExportEda,
  onOpenSignOff,
}) {
  const units = globalOpts.units;
  const sUnit = smallLenUnit(units);
  const sep = programOpts.decimalSeparator || '.';
  const layers = result.layers || inputs.layers || [];
  const asymSet = new Set(result.symmetry?.asymmetricIndices || []);

  const handlePresetCount = (countStr) => {
    const count = Number(countStr) || 4;
    const nextLayers = buildDefaultStackupLayers(count, globalOpts.er, globalOpts.df);
    onChange({ layerCountPreset: count, layers: nextLayers });
  };

  const updateLayerField = (idx, field, val) => {
    const next = layers.map((l, i) => {
      if (i !== idx) return l;
      const updated = { ...l, [field]: val };
      if (field === 'cuOz') {
        updated.thicknessMils = Number((Number(val) * 1.4).toFixed(2));
      }
      return updated;
    });
    onChange({ layers: next });
  };

  const addSymmetricCorePair = () => {
    if (layers.length >= 35) return;
    const mid = Math.floor(layers.length / 2);
    const sigCount = layers.filter((l) => l.type === 'Signal' || l.type === 'Plane').length;
    const newCore = {
      id: `core-${Date.now()}`,
      name: `Core ${mid}`,
      type: 'Core',
      thicknessMils: 8.0,
      er: globalOpts.er,
      tanD: globalOpts.df,
      cuOz: 0,
    };
    const newCu = {
      id: `cu-${Date.now() + 1}`,
      name: `L${sigCount + 1} Signal`,
      type: 'Signal',
      thicknessMils: 1.4,
      er: 1,
      tanD: 0,
      cuOz: 1.0,
    };
    const next = [...layers.slice(0, mid), newCore, newCu, ...layers.slice(mid)];
    onChange({ layers: next });
  };

  const removeLayerAt = (idx) => {
    if (layers.length <= 3) return;
    onChange({ layers: layers.filter((_, i) => i !== idx) });
  };

  const applySolvedPrepregToStack = () => {
    const next = layers.map((l, i) =>
      i === 1 && (l.type === 'Prepreg' || l.type === 'Core')
        ? { ...l, thicknessMils: Number(result.solvedHeightMils.toFixed(2)) }
        : l
    );
    onChange({
      layers: next,
      widthMils: Number(result.solvedWidthMils.toFixed(2)),
      spacingMils: Number(result.solvedSpacingMils.toFixed(2)),
      prepregHeightMils: Number(result.solvedHeightMils.toFixed(2)),
    });
  };

  const errHighlight = !result.achievable ? 'red' : Math.abs(result.errorPct) > 2 ? 'amber' : 'emerald';

  return (
    <div className="flex flex-col gap-3">
      {/* v6.5 Verified Fabricator Preset Strip & Direct EDA Export Bar */}
      <FabPresetStrip activeFabId={activeFabId} onApplyFabPreset={onApplyFabPreset} />
      <EdaQuickExportBar onExportEda={onExportEda} onOpenSignOff={onOpenSignOff} />

      {/* Full-Width Impedance Synthesis Target (Zero Truncated Dropdowns or Inputs!) */}
      <GroupBox
        title="Impedance Synthesis Target"
        badge={result.lineType}
        headerRight={
          <ActionButton onClick={applySolvedPrepregToStack} className="text-[11px] py-0.5 px-2.5">
            <CheckCircle2 className="w-3.5 h-3.5 text-[#53d1cc]" />
            Apply Solved W/S/H
          </ActionButton>
        }
      >
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
          <SelectField
            label="Line Type"
            value={inputs.lineType}
            onChange={(v) => {
              const isDiff = v.startsWith('Diff');
              onChange({ lineType: v, targetImpedance: isDiff ? 100 : 50 });
            }}
            options={['Microstrip', 'Stripline', 'Diff Microstrip', 'Diff Stripline', 'CPWG', 'Diff CPWG']}
          />
          <SelectField
            label="Inverse Solver Mode"
            value={inputs.solveMode}
            onChange={(v) => onChange('solveMode', v)}
            options={[
              { value: 'solveW', label: 'Bisection: Solve W' },
              { value: 'solveH', label: 'Bisection: Solve H' },
              { value: 'solveWS', label: 'Nelder-Mead: W & S' },
              { value: 'solveWH', label: 'Nelder-Mead: W & H' },
            ]}
          />
          <NumField
            label={result.isDiff ? 'Target Zdiff' : 'Target Z0'}
            value={inputs.targetImpedance}
            onChange={(v) => onChange('targetImpedance', v)}
            unit="Ω"
            min={15}
            max={200}
            step={1}
          />
          <NumField
            label="Initial Width W"
            value={Number(toDisplaySmallLen(inputs.widthMils, units).toFixed(units === 'Metric' ? 3 : 2))}
            onChange={(v) => onChange('widthMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
            step="any"
          />
          <NumField
            label="Diff Spacing S"
            value={Number(toDisplaySmallLen(inputs.spacingMils, units).toFixed(units === 'Metric' ? 3 : 2))}
            onChange={(v) => onChange('spacingMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
            disabled={!result.isDiff}
            step="any"
          />
          <NumField
            label="Prepreg H"
            value={Number(toDisplaySmallLen(inputs.prepregHeightMils, units).toFixed(units === 'Metric' ? 3 : 2))}
            onChange={(v) => onChange('prepregHeightMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
            step="any"
          />
        </div>

        <div className="mt-2.5 pt-2 border-t border-[rgba(146,165,185,0.14)] flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-1.5 flex-wrap">
            <span className="text-[11px] text-[#94a3b8] mr-1">Stack Preset:</span>
            {[2, 4, 6, 8, 12, 16].map((cnt) => (
              <button
                key={cnt}
                type="button"
                onClick={() => handlePresetCount(cnt)}
                className={`px-2 py-0.5 rounded text-[10.5px] font-mono border transition ${
                  result.copperLayerCount === cnt
                    ? 'bg-[#53d1cc]/18 border-[#53d1cc]/60 text-[#6edcd8] font-bold'
                    : 'bg-[#0b1119] border-[rgba(146,165,185,0.2)] text-[#a6b2be] hover:text-white'
                }`}
              >
                {cnt}L
              </button>
            ))}
          </div>
          <span className="text-[10.5px] font-mono text-[#94a3b8]">
            Solver: <span className="text-[#eceae4]">{result.solverMethod}</span> · Er_eff={formatNum(result.erEff, 3, sep)}
          </span>
        </div>
      </GroupBox>

      {/* Clean 3x2 Inverse Solver Readout Grid */}
      <GroupBox
        title="Inverse Solver Results"
        badge={result.achievable ? 'Converged' : 'Out of Bounds'}
      >
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
          <ReadoutField
            label={result.isDiff ? 'Solved Zdiff' : 'Solved Z0'}
            value={result.solvedImpedance}
            digits={2}
            unit="Ω"
            highlight={errHighlight}
            sep={sep}
          />
          <ReadoutField
            label="Target Error"
            value={result.errorPct}
            digits={2}
            unit="%"
            highlight={errHighlight}
            sep={sep}
          />
          <ReadoutField
            label="Solved Width W"
            value={toDisplaySmallLen(result.solvedWidthMils, units)}
            digits={units === 'Metric' ? 3 : 2}
            unit={sUnit}
            highlight="teal"
            sep={sep}
          />
          <ReadoutField
            label={result.isDiff ? 'Solved Spacing S' : 'Solved Prepreg H'}
            value={toDisplaySmallLen(
              result.isDiff ? result.solvedSpacingMils : result.solvedHeightMils,
              units
            )}
            digits={units === 'Metric' ? 3 : 2}
            unit={sUnit}
            highlight="gold"
            sep={sep}
          />
          <ReadoutField
            label="Total Stack Thickness"
            value={toDisplaySmallLen(result.totalThicknessMils, units)}
            digits={units === 'Metric' ? 3 : 2}
            unit={sUnit}
            sep={sep}
          />
          <ReadoutField
            label="Centerline Symmetry"
            rawText={
              result.symmetry.isSymmetric
                ? 'Balanced (0% skew)'
                : `${result.symmetry.asymmetricIndices.length} asym · ${result.symmetry.skewPct.toFixed(1)}%`
            }
            highlight={result.symmetry.isSymmetric ? 'emerald' : 'red'}
          />
        </div>
      </GroupBox>

      {/* v5.1 Trapezoidal Etch Factor & 3σ Process Tolerance */}
      <ImpedanceEtchToleranceCard
        inputs={inputs}
        etchInfo={result.etchInfo}
        tolerance3Sigma={result.tolerance3Sigma}
        isDifferential={result.isDiff}
        units={units}
        sep={sep}
        onChange={onChange}
        zLabel={result.isDiff ? 'Z_diff' : 'Z₀'}
      />

      {/* Wave 3 Sierra Controlled Impedance Pro: Multi-Ply Harmonic Dk, LPI Mask Drop & BGA Neckdown TDR */}
      <GroupBox
        title="Controlled Impedance Pro (Multi-Ply Dk, Mask Drop & BGA Neckdown)"
        badge={result.neckdownAudit?.transparent ? 'NECKDOWN TRANSPARENT' : `TDR ΔZ ${formatNum(result.neckdownAudit?.tdrEffectiveDeltaZOhm ?? 0, 1, sep)} Ω`}
      >
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 mb-2">
          <SelectField
            label="Prepreg Ply 1"
            value={(inputs.prepregPlies && inputs.prepregPlies[0]) || '1080'}
            onChange={(v) => {
              const p2 = (inputs.prepregPlies && inputs.prepregPlies[1]) || '2116';
              onChange({ prepregPlies: [v, p2] });
            }}
            options={Object.values(PREPREG_PLY_CATALOG).map((p) => ({ value: p.id, label: p.label }))}
          />
          <SelectField
            label="Prepreg Ply 2"
            value={(inputs.prepregPlies && inputs.prepregPlies[1]) || '2116'}
            onChange={(v) => {
              const p1 = (inputs.prepregPlies && inputs.prepregPlies[0]) || '1080';
              onChange({ prepregPlies: [p1, v] });
            }}
            options={Object.values(PREPREG_PLY_CATALOG).map((p) => ({ value: p.id, label: p.label }))}
          />
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 mb-2">
          <NumField
            label="LPI Mask Overcoat"
            value={inputs.solderMaskMils ?? 0}
            onChange={(v) => onChange('solderMaskMils', v)}
            unit="mil"
            step={0.1}
            min={0}
            max={3.0}
          />
          <NumField
            label="BGA Neckdown W"
            value={inputs.neckdownWidthMils ?? Number(Math.max(2.5, result.solvedWidthMils * 0.72).toFixed(2))}
            onChange={(v) => onChange('neckdownWidthMils', v)}
            unit="mil"
            step={0.25}
            min={1.5}
          />
          <NumField
            label="Neckdown Length"
            value={inputs.neckdownLengthMils ?? 120}
            onChange={(v) => onChange('neckdownLengthMils', v)}
            unit="mil"
            step={20}
            min={10}
          />
          <NumField
            label="Signal Risetime (tr)"
            value={inputs.risetimePs ?? 50}
            onChange={(v) => onChange('risetimePs', v)}
            unit="ps"
            step={5}
            min={5}
          />
        </div>
        <div className="flex items-center justify-between gap-2 pb-2 mb-2 border-b border-[rgba(146,165,185,0.14)]">
          <ToggleSwitch
            label="Use Exact Multi-Ply Harmonic Dk_eff in Solver"
            checked={Boolean(inputs.useMultiPlyDk)}
            onChange={(v) => onChange('useMultiPlyDk', v)}
          />
          <span className="text-[10px] font-mono text-[#94a3b8]">
            Mask ΔZ: <span className="text-[#53d1cc]">{formatNum(result.deltaZMaskOhms || 0, 2, sep)} Ω</span>
          </span>
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
          <ReadoutField
            label="Harmonic vs Arith Dk"
            rawText={`${formatNum(result.multiPlyAudit?.dkHarmonic, 3, sep)} vs ${formatNum(result.multiPlyAudit?.dkArithmetic, 3, sep)}`}
            highlight="teal"
          />
          <ReadoutField
            label="2-Ply Pressed H / RC"
            rawText={`${formatNum(result.multiPlyAudit?.totalThicknessMils, 1, sep)} mil · ${formatNum(result.multiPlyAudit?.avgResinPct, 0, sep)}%`}
          />
          <ReadoutField
            label="Neckdown Z / TDR ΔZ"
            rawText={`${formatNum(result.neckdownAudit?.zNeckOhm, 1, sep)} Ω (+${formatNum(result.neckdownAudit?.tdrEffectiveDeltaZOhm, 1, sep)})`}
            highlight={result.neckdownAudit?.transparent ? 'emerald' : 'amber'}
          />
          <ReadoutField
            label="Neckdown RL / Γ"
            rawText={`${formatNum(result.neckdownAudit?.returnLossDb, 1, sep)} dB · Γ=${formatNum(result.neckdownAudit?.reflectionGamma, 3, sep)}`}
          />
          <ReadoutField
            label="Max Transparent Neck"
            rawText={`≤ ${result.neckdownAudit?.maxTransparentLengthMils ?? 0} mil (tr/6)`}
            highlight={result.neckdownAudit?.transparent ? 'emerald' : 'amber'}
          />
          <ReadoutField
            label="Harmonic ΔZ Correction"
            rawText={`${(result.multiPlyAudit?.deltaZMethodOhm ?? 0) >= 0 ? '+' : ''}${formatNum(result.multiPlyAudit?.deltaZMethodOhm ?? 0, 2, sep)} Ω`}
            highlight="gold"
          />
        </div>
      </GroupBox>

      {/* Compact Full-Fit Multi-Layer Stackup Table Editor (All 8 Columns Fit Cleanly!) */}
      <GroupBox
        title={`Stackup Layer Editor (${result.copperLayerCount} Cu · ${layers.length} Layers)`}
        headerRight={
          <ActionButton onClick={addSymmetricCorePair} className="text-[11px] py-0.5 px-2">
            <Plus className="w-3 h-3 text-[#53d1cc]" />
            Add Layer
          </ActionButton>
        }
      >
        <div className="max-h-[195px] overflow-y-auto border border-[rgba(146,165,185,0.16)] rounded-lg bg-[#0b1119]">
          <table className="w-full text-[10.5px] font-mono border-collapse">
            <thead className="sticky top-0 bg-[#10161e] text-[#94a3b8] border-b border-[rgba(146,165,185,0.18)]">
              <tr>
                <th className="py-1.5 px-1.5 text-left w-6">#</th>
                <th className="py-1.5 px-1.5 text-left">Name</th>
                <th className="py-1.5 px-1 text-left w-20">Type</th>
                <th className="py-1.5 px-1 text-right w-16">Thick ({sUnit})</th>
                <th className="py-1.5 px-1 text-right w-12">Cu</th>
                <th className="py-1.5 px-1 text-right w-12">Er</th>
                <th className="py-1.5 px-1 text-right w-14">tanδ</th>
                <th className="py-1.5 px-1 text-center w-6"></th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[rgba(146,165,185,0.1)]">
              {layers.map((layer, idx) => {
                const isCu = layer.type === 'Signal' || layer.type === 'Plane';
                const isAsym = asymSet.has(idx);
                return (
                  <tr
                    key={layer.id || idx}
                    className={
                      isAsym
                        ? 'bg-[#f44336]/10 text-[#fecaca]'
                        : isCu
                        ? 'bg-[#ddbb83]/[0.04] text-[#eceae4]'
                        : 'text-[#a6b2be]'
                    }
                  >
                    <td className="py-1 px-1.5 text-[#94a3b8]">{idx + 1}</td>
                    <td className="py-1 px-1.5">
                      <input
                        type="text"
                        value={layer.name}
                        onChange={(e) => updateLayerField(idx, 'name', e.target.value)}
                        className="bg-transparent border-b border-transparent focus:border-[#53d1cc] outline-none w-full min-w-[76px] text-[10.5px]"
                      />
                    </td>
                    <td className="py-1 px-1">
                      <select
                        value={layer.type}
                        onChange={(e) => updateLayerField(idx, 'type', e.target.value)}
                        className="w-full bg-[#111820] border border-[rgba(146,165,185,0.2)] rounded px-1 py-0.5 text-[10px] text-[#eceae4]"
                      >
                        <option value="Signal">Signal</option>
                        <option value="Plane">Plane</option>
                        <option value="Prepreg">Prepreg</option>
                        <option value="Core">Core</option>
                      </select>
                    </td>
                    <td className="py-1 px-1 text-right">
                      <input
                        type="number"
                        step="any"
                        value={Number(toDisplaySmallLen(layer.thicknessMils, units).toFixed(units === 'Metric' ? 3 : 2))}
                        onChange={(e) => {
                          const v = parseFloat(e.target.value);
                          if (Number.isFinite(v) && v > 0) {
                            updateLayerField(idx, 'thicknessMils', fromDisplaySmallLen(v, units));
                          }
                        }}
                        className="w-14 text-right bg-[#111820] border border-[rgba(146,165,185,0.2)] rounded px-1 py-0.5 text-[10.5px]"
                      />
                    </td>
                    <td className="py-1 px-1 text-right">
                      {isCu ? (
                        <input
                          type="number"
                          step="0.5"
                          min="0.25"
                          value={layer.cuOz}
                          onChange={(e) => {
                            const v = parseFloat(e.target.value);
                            if (Number.isFinite(v) && v > 0) updateLayerField(idx, 'cuOz', v);
                          }}
                          className="w-11 text-right bg-[#111820] border border-[rgba(146,165,185,0.2)] rounded px-1 py-0.5 text-[10.5px]"
                        />
                      ) : (
                        <span className="text-[#475569]">—</span>
                      )}
                    </td>
                    <td className="py-1 px-1 text-right">
                      {!isCu ? (
                        <input
                          type="number"
                          step="0.05"
                          min="1.05"
                          value={layer.er}
                          onChange={(e) => {
                            const v = parseFloat(e.target.value);
                            if (Number.isFinite(v) && v >= 1.05) updateLayerField(idx, 'er', v);
                          }}
                          className="w-11 text-right bg-[#111820] border border-[rgba(146,165,185,0.2)] rounded px-1 py-0.5 text-[10.5px]"
                        />
                      ) : (
                        <span className="text-[#475569]">—</span>
                      )}
                    </td>
                    <td className="py-1 px-1 text-right">
                      {!isCu ? (
                        <input
                          type="number"
                          step="0.001"
                          min="0.0002"
                          value={layer.tanD}
                          onChange={(e) => {
                            const v = parseFloat(e.target.value);
                            if (Number.isFinite(v) && v > 0) updateLayerField(idx, 'tanD', v);
                          }}
                          className="w-[52px] text-right bg-[#111820] border border-[rgba(146,165,185,0.2)] rounded px-1 py-0.5 text-[10.5px]"
                        />
                      ) : (
                        <span className="text-[#475569]">—</span>
                      )}
                    </td>
                    <td className="py-1 px-1 text-center">
                      <button
                        type="button"
                        onClick={() => removeLayerAt(idx)}
                        disabled={layers.length <= 3}
                        title="Remove layer"
                        className="p-0.5 text-[#94a3b8] hover:text-[#f44336] disabled:opacity-30"
                      >
                        <Trash2 className="w-3 h-3" />
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </GroupBox>
    </div>
  );
}

// ============================================================================
// EXT-2: Return Path & Via Stitching Advisor
// ============================================================================
export function ExtViaStitchingTab({ inputs, result, globalOpts, programOpts, onChange }) {
  const units = globalOpts.units;
  const sUnit = smallLenUnit(units);
  const sep = programOpts.decimalSeparator || '.';

  const stubTone =
    result.backdrillRecommendation === 'REQUIRED'
      ? 'red'
      : result.backdrillRecommendation === 'RECOMMENDED'
      ? 'amber'
      : 'emerald';

  const stitchTone =
    result.stitchCount === 0 || result.stitchRadiusMils > result.pitchLambda10Mils
      ? 'red'
      : result.stitchRadiusMils > result.pitchLambda20Mils
      ? 'amber'
      : 'emerald';

  return (
    <div className="flex flex-col gap-3">
      <GroupBox title="Signal & Via Transition Geometry">
        <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2">
          <RadioList
            horizontal
            value={inputs.inputMode}
            onChange={(v) => onChange('inputMode', v)}
            options={[
              { value: 'frequency', label: 'Frequency (GHz)' },
              { value: 'risetime', label: 'Rise Time t_r (ps)' },
            ]}
          />
          <ToggleSwitch
            checked={Boolean(inputs.backdrillEnabled)}
            onChange={(v) => onChange('backdrillEnabled', v)}
            label="Enable Backdrilling"
          />
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
          {inputs.inputMode === 'risetime' ? (
            <NumField
              label="Signal Rise Time t_r"
              value={inputs.riseTimePs}
              onChange={(v) => onChange('riseTimePs', v)}
              unit="ps"
              min={5}
              max={10000}
            />
          ) : (
            <NumField
              label="Max Frequency f_max"
              value={inputs.freqGHz}
              onChange={(v) => onChange('freqGHz', v)}
              unit="GHz"
              min={0.05}
              max={80}
              step={0.1}
            />
          )}
          <NumField
            label="Board Thickness"
            value={Number(toDisplaySmallLen(inputs.boardThicknessMils, units).toFixed(units === 'Metric' ? 3 : 1))}
            onChange={(v) => onChange('boardThicknessMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Via Drill Hole"
            value={Number(toDisplaySmallLen(inputs.viaHoleMils, units).toFixed(units === 'Metric' ? 3 : 1))}
            onChange={(v) => onChange('viaHoleMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Via Capture Pad"
            value={Number(toDisplaySmallLen(inputs.viaPadMils, units).toFixed(units === 'Metric' ? 3 : 1))}
            onChange={(v) => onChange('viaPadMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Anti-Pad Diameter"
            value={Number(toDisplaySmallLen(inputs.antiPadMils, units).toFixed(units === 'Metric' ? 3 : 1))}
            onChange={(v) => onChange('antiPadMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Unused Stub Length"
            value={Number(toDisplaySmallLen(inputs.stubLengthMils, units).toFixed(units === 'Metric' ? 3 : 1))}
            onChange={(v) => onChange('stubLengthMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Stitching Radius R"
            value={Number(toDisplaySmallLen(inputs.stitchRadiusMils, units).toFixed(units === 'Metric' ? 3 : 1))}
            onChange={(v) => onChange('stitchRadiusMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Backdrill Residual"
            value={Number(toDisplaySmallLen(inputs.backdrillResidualMils, units).toFixed(units === 'Metric' ? 3 : 1))}
            onChange={(v) => onChange('backdrillResidualMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
            disabled={!inputs.backdrillEnabled}
          />
          <SliderField
            label="GND Stitch Vias"
            value={inputs.stitchCount}
            min={0}
            max={8}
            step={1}
            onChange={(v) => onChange('stitchCount', Math.round(v))}
            displayText={`${inputs.stitchCount} vias`}
          />
        </div>
      </GroupBox>

      <GroupBox title="EM Return Path & Resonance Audit">
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
          <ReadoutField label="Effective f_knee" value={result.effectiveFreqGHz} digits={2} unit="GHz" highlight="teal" sep={sep} />
          <ReadoutField
            label="Stub Quarter-Wave f_q"
            rawText={result.stubQuarterWaveGHz !== null ? `${formatNum(result.stubQuarterWaveGHz, 2, sep)} GHz` : 'No Stub'}
            highlight={stubTone}
          />
          <ReadoutField
            label="λ/10 Max Stitch Pitch"
            value={toDisplaySmallLen(result.pitchLambda10Mils, units)}
            digits={units === 'Metric' ? 2 : 1}
            unit={sUnit}
            highlight={stitchTone}
            sep={sep}
          />
          <ReadoutField
            label="λ/20 Strict Pitch"
            value={toDisplaySmallLen(result.pitchLambda20Mils, units)}
            digits={units === 'Metric' ? 2 : 1}
            unit={sUnit}
            sep={sep}
          />
          <ReadoutField label="Return Inductance L" value={result.returnInductanceNh} digits={3} unit="nH" highlight="gold" sep={sep} />
          <ReadoutField
            label="Reactive |X_L|"
            value={result.returnReactanceOhms}
            digits={2}
            unit="Ω"
            highlight={result.returnReactanceOhms > 15 ? 'amber' : 'emerald'}
            sep={sep}
          />
        </div>

        <div className="mt-2.5 grid grid-cols-1 md:grid-cols-2 gap-2.5 text-[11.5px]">
          <div className="bg-[#0b1119] border border-[rgba(146,165,185,0.18)] rounded-lg p-2.5">
            <div className="flex items-center justify-between mb-1">
              <span className="font-mono text-[10px] uppercase tracking-wider text-[#ddbb83]">Stub Resonance / Backdrill</span>
              <span
                className={`font-mono text-[9.5px] font-bold px-1.5 py-0.5 rounded border ${
                  stubTone === 'red'
                    ? 'bg-[#f44336]/15 text-[#f44336] border-[#f44336]/40'
                    : stubTone === 'amber'
                    ? 'bg-[#ff9800]/15 text-[#f6c343] border-[#ff9800]/40'
                    : 'bg-[#4caf50]/15 text-[#4caf50] border-[#4caf50]/40'
                }`}
              >
                {result.backdrillRecommendation}
              </span>
            </div>
            <p className="text-[#a6b2be] leading-snug text-[11px]">{result.backdrillAdvice}</p>
            {result.backdrillDfm && (
              <div className="mt-1.5 pt-1.5 border-t border-[rgba(146,165,185,0.14)] flex flex-wrap gap-x-3 gap-y-0.5 font-mono text-[10px] text-[#94a3b8]">
                <span>
                  Bit: <b className="text-[#53d1cc]">Ø{formatNum(toDisplaySmallLen(result.backdrillDfm.bitNomMils, units), units === 'Metric' ? 2 : 0, sep)} {sUnit}</b> (+10 mil)
                </span>
                <span>Depth Tol: ±2 mil</span>
                <span>
                  Min Antipad:{' '}
                  <b className={result.backdrillDfm.antipadOk ? 'text-[#4caf50]' : 'text-[#f6c343]'}>
                    Ø{formatNum(toDisplaySmallLen(result.backdrillDfm.minAntipadMils, units), units === 'Metric' ? 2 : 0, sep)} {sUnit}
                  </b>
                </span>
              </div>
            )}
          </div>

          <div className="bg-[#0b1119] border border-[rgba(146,165,185,0.18)] rounded-lg p-2.5">
            <div className="flex items-center justify-between mb-1">
              <span className="font-mono text-[10px] uppercase tracking-wider text-[#53d1cc]">Anti-Pad &amp; Stitching</span>
              <span className="font-mono text-[10px] text-[#eceae4]">
                Rec Ø{formatNum(toDisplaySmallLen(result.recommendedAntiPadMinMils, units), units === 'Metric' ? 2 : 0, sep)}–
                {formatNum(toDisplaySmallLen(result.recommendedAntiPadMaxMils, units), units === 'Metric' ? 2 : 0, sep)} {sUnit}
              </span>
            </div>
            <p className="text-[#a6b2be] leading-snug text-[11px]">
              {result.antiPadAdvice} ({result.stitchCompliance})
            </p>
          </div>
        </div>
      </GroupBox>
    </div>
  );
}

// ============================================================================
// EXT-3: Solder Mask & Annular Ring DFM Check
// ============================================================================
export function ExtDfmMaskRingTab({
  inputs,
  result,
  globalOpts,
  programOpts,
  onChange,
  activeFabId,
  onApplyFabPreset,
}) {
  const units = globalOpts.units;
  const sUnit = smallLenUnit(units);
  const sep = programOpts.decimalSeparator || '.';

  const handleClassChange = (cls) => {
    const spec = IPC_DFM_CLASSES[cls];
    if (spec && cls !== 'Custom') {
      const colorSpec = SOLDER_MASK_COLORS[inputs.maskColor || 'Green'];
      const colorDam =
        (inputs.maskImaging || 'LDI') === 'Film'
          ? colorSpec.minDamFilmMils
          : colorSpec.minDamLdiMils;
      onChange({
        ipcClass: cls,
        minAnnularRingMils:
          cls === 'Class 3' && (inputs.holeFeature || 'PTH') === 'Via'
            ? spec.minViaAnnularRingMils
            : spec.minAnnularRingMils,
        minMaskWebMils: Math.max(spec.minMaskWebMils, colorDam),
      });
    } else {
      onChange('ipcClass', cls);
    }
  };

  const handleMaskColorOrImagingChange = (nextColor, nextImaging) => {
    const colorSpec = SOLDER_MASK_COLORS[nextColor] || SOLDER_MASK_COLORS.Green;
    const imgSpec = MASK_IMAGING_MODES[nextImaging] || MASK_IMAGING_MODES.LDI;
    const colorDam = nextImaging === 'Film' ? colorSpec.minDamFilmMils : colorSpec.minDamLdiMils;
    onChange({
      maskColor: nextColor,
      maskImaging: nextImaging,
      minMaskWebMils: colorDam,
      maskExpansionMils: imgSpec.recommendedExpansionMils,
    });
  };

  const handlePackageChange = (pkg) => {
    const p = SMD_PACKAGE_PRESETS[pkg];
    if (p) {
      onChange({
        smdPackage: pkg,
        smdPadLengthMils: p.padLenMils,
        smdPadWidthMils: p.padWidthMils,
        smdPadGapMils: p.padGapMils,
      });
    }
  };

  const fmtMilsUm = (mils) =>
    `${formatNum(mils, 2, sep)} mil / ${formatNum(mils * 25.4, 0, sep)} µm`;

  return (
    <div className="flex flex-col gap-3">
      <FabPresetStrip activeFabId={activeFabId} onApplyFabPreset={onApplyFabPreset} compact />

      <GroupBox title="Annular Ring & Solder Mask Rules" badge={result.ipcStandard || `Class ${result.ipcClass}`}>
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
          <SelectField
            label="IPC-2222 Level / IPC-6012F Class"
            value={inputs.ipcClass}
            onChange={handleClassChange}
            options={Object.values(IPC_DFM_CLASSES).map((c) => ({ value: c.id, label: c.label }))}
            className="col-span-2 sm:col-span-3"
          />
          <div className="col-span-2 sm:col-span-3 grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            <SelectField
              label="Hole Feature"
              value={inputs.holeFeature || 'PTH'}
              onChange={(v) => onChange('holeFeature', v)}
              options={[
                { value: 'PTH', label: 'PTH (Component Lead)' },
                { value: 'Via', label: 'Via (Interconnect)' },
              ]}
            />
            <SelectField
              label="Mask Color (Dam Floor)"
              value={inputs.maskColor || 'Green'}
              onChange={(v) => handleMaskColorOrImagingChange(v, inputs.maskImaging || 'LDI')}
              options={Object.values(SOLDER_MASK_COLORS).map((c) => ({ value: c.id, label: c.label }))}
            />
          </div>
          <SelectField
            label="Mask Imaging Process"
            value={inputs.maskImaging || 'LDI'}
            onChange={(v) => handleMaskColorOrImagingChange(inputs.maskColor || 'Green', v)}
            options={Object.values(MASK_IMAGING_MODES).map((m) => ({ value: m.id, label: m.label }))}
            className="col-span-2 sm:col-span-3"
          />
          <NumField
            label="Finished Drill Ø"
            value={Number(toDisplaySmallLen(inputs.drillMils, units).toFixed(units === 'Metric' ? 3 : 2))}
            onChange={(v) => onChange('drillMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Copper Pad Ø"
            value={Number(toDisplaySmallLen(inputs.padMils, units).toFixed(units === 'Metric' ? 3 : 2))}
            onChange={(v) => onChange('padMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Mask Expansion"
            value={Number(toDisplaySmallLen(inputs.maskExpansionMils, units).toFixed(units === 'Metric' ? 3 : 2))}
            onChange={(v) => onChange('maskExpansionMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Min Mask Web"
            value={Number(toDisplaySmallLen(inputs.minMaskWebMils, units).toFixed(units === 'Metric' ? 3 : 2))}
            onChange={(v) => onChange('minMaskWebMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Via / Adj. Pad Gap"
            value={Number(toDisplaySmallLen(inputs.padToPadGapMils, units).toFixed(units === 'Metric' ? 3 : 2))}
            onChange={(v) => onChange('padToPadGapMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
            className={inputs.ipcClass === 'Custom' ? '' : 'sm:col-span-2'}
          />
          {inputs.ipcClass === 'Custom' && (
            <NumField
              label="Custom Min Annular Ring"
              value={Number(toDisplaySmallLen(inputs.minAnnularRingMils, units).toFixed(units === 'Metric' ? 3 : 2))}
              onChange={(v) => onChange('minAnnularRingMils', fromDisplaySmallLen(v, units))}
              unit={sUnit}
            />
          )}
        </div>
        {result.breakoutRule && (
          <div className="mt-2 px-2.5 py-1.5 rounded bg-[#0b1119] border border-[rgba(146,165,185,0.16)] text-[10.5px] font-mono text-slate-300 flex flex-wrap items-center justify-between gap-1.5">
            <span>{result.breakoutRule}</span>
            <span className="text-[#53d1cc]">
              PTH Wall ≥ {result.minPthWallAvgUm} µm avg / {result.minPthWallThinUm} µm min
            </span>
          </div>
        )}
      </GroupBox>

      <GroupBox
        title="SMD Package & Tombstoning"
        badge={`Tombstone ${Math.round(result.tombstoneRiskPct ?? 0)}% · Bridge ${Math.round(result.bridgingRiskPct ?? 0)}%`}
      >
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
          <SelectField
            label="SMD Chip Package"
            value={inputs.smdPackage}
            onChange={handlePackageChange}
            options={Object.values(SMD_PACKAGE_PRESETS).map((p) => ({ value: p.id, label: p.label }))}
            className="col-span-2"
          />
          <NumField
            label="SMD Inner Pad Gap"
            value={Number(toDisplaySmallLen(inputs.smdPadGapMils ?? result.smdPadGapMils, units).toFixed(units === 'Metric' ? 3 : 2))}
            onChange={(v) => onChange('smdPadGapMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="SMD Pad Length"
            value={Number(toDisplaySmallLen(inputs.smdPadLengthMils, units).toFixed(units === 'Metric' ? 3 : 2))}
            onChange={(v) => onChange('smdPadLengthMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="SMD Pad Width"
            value={Number(toDisplaySmallLen(inputs.smdPadWidthMils, units).toFixed(units === 'Metric' ? 3 : 2))}
            onChange={(v) => onChange('smdPadWidthMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <ReadoutField
            label="SMD Mask Web"
            rawText={fmtMilsUm(result.smdMaskWebMils ?? result.maskWebMils)}
            highlight={(result.smdMaskWebMils ?? result.maskWebMils) >= result.minMaskWebMils ? 'emerald' : 'amber'}
          />
          <SliderField
            label="Thermal / Wetting Pad Imbalance"
            value={inputs.padImbalancePct}
            min={0}
            max={100}
            step={2}
            onChange={(v) => onChange('padImbalancePct', v)}
            displayText={`${inputs.padImbalancePct}%`}
            className="col-span-2 sm:col-span-3"
          />
        </div>
      </GroupBox>

      {/* Extended DFM 2024: Drill Proximity, Trace/Space vs Copper Weight & Silkscreen */}
      <GroupBox title="Fab DFM 2024: Drill Proximity, Etching & Silkscreen">
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
          <NumField
            label="Drill-to-Cu"
            value={Number(toDisplaySmallLen(inputs.drillToCopperMils ?? 12, units).toFixed(units === 'Metric' ? 3 : 1))}
            onChange={(v) => onChange('drillToCopperMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Hole Wall"
            value={Number(toDisplaySmallLen(inputs.holeToHoleWallMils ?? 14, units).toFixed(units === 'Metric' ? 3 : 1))}
            onChange={(v) => onChange('holeToHoleWallMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Drill-to-Edge"
            value={Number(toDisplaySmallLen(inputs.drillToEdgeMils ?? 22, units).toFixed(units === 'Metric' ? 3 : 1))}
            onChange={(v) => onChange('drillToEdgeMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Copper Wt"
            value={inputs.copperWeightOz ?? 1.0}
            onChange={(v) => onChange('copperWeightOz', v)}
            unit="oz"
            step={0.5}
          />
          <NumField
            label="Trace Width"
            value={Number(toDisplaySmallLen(inputs.traceWidthMils ?? 5, units).toFixed(units === 'Metric' ? 3 : 1))}
            onChange={(v) => onChange('traceWidthMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Trace Space"
            value={Number(toDisplaySmallLen(inputs.traceSpaceMils ?? 5, units).toFixed(units === 'Metric' ? 3 : 1))}
            onChange={(v) => onChange('traceSpaceMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Silk Stroke"
            value={Number(toDisplaySmallLen(inputs.silkLineWidthMils ?? 5, units).toFixed(units === 'Metric' ? 3 : 1))}
            onChange={(v) => onChange('silkLineWidthMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Silk Height"
            value={Number(toDisplaySmallLen(inputs.silkTextHeightMils ?? 32, units).toFixed(units === 'Metric' ? 2 : 0))}
            onChange={(v) => onChange('silkTextHeightMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Silk-to-Pad"
            value={Number(toDisplaySmallLen(inputs.silkToPadMils ?? 6, units).toFixed(units === 'Metric' ? 3 : 1))}
            onChange={(v) => onChange('silkToPadMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
        </div>
      </GroupBox>

      {/* Clean Full-Width 2-Line CAD DFM Audit Rows (Zero Squashed Vertical Columns!) */}
      <GroupBox title="DFM Rules & Numeric Margins (mils & µm)" badge={result.ipcStandard || `Class ${result.ipcClass}`}>
        <div className="border border-[rgba(146,165,185,0.16)] rounded-lg bg-[#0b1119] divide-y divide-[rgba(146,165,185,0.12)]">
          {result.checks.map((chk) => {
            const badgeCls =
              chk.status === 'FAIL'
                ? 'bg-[#f44336]/15 text-[#f44336] border-[#f44336]/45'
                : chk.status === 'WARN'
                ? 'bg-[#ff9800]/15 text-[#f6c343] border-[#ff9800]/45'
                : 'bg-[#4caf50]/15 text-[#4caf50] border-[#4caf50]/45';
            const sign = chk.marginMils >= 0 ? '+' : '';
            const marginColor =
              chk.status === 'FAIL' || chk.marginMils < 0
                ? 'text-[#f44336]'
                : chk.status === 'WARN'
                ? 'text-[#f6c343]'
                : 'text-[#53d1cc]';

            return (
              <div key={chk.id} className="px-3 py-2 hover:bg-[#131b26] transition">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2 min-w-0">
                    <span className={`px-1.5 py-0.5 rounded border font-mono text-[9.5px] font-bold shrink-0 ${badgeCls}`}>
                      {chk.status}
                    </span>
                    <span className="text-[12px] font-semibold text-[#eceae4] truncate">
                      {chk.name}
                    </span>
                  </div>
                  <div className="flex flex-wrap items-center gap-x-3 gap-y-0.5 font-mono text-[10.5px]">
                    <span className="text-[#edf2f7]">
                      <span className="text-[#64748b] mr-1">Act</span>
                      {fmtMilsUm(chk.actualMils)}
                    </span>
                    <span className="text-[#94a3b8]">
                      <span className="text-[#64748b] mr-1">Lim</span>
                      {fmtMilsUm(chk.limitMils)}
                    </span>
                    <span className={`font-semibold ${marginColor}`}>
                      <span className="text-[#64748b] font-normal mr-1">Δ</span>
                      {sign}
                      {fmtMilsUm(chk.marginMils)}
                    </span>
                  </div>
                </div>
                <div className="text-[10.5px] text-[#94a3b8] mt-1 leading-snug">
                  {chk.message}
                </div>
              </div>
            );
          })}
        </div>
      </GroupBox>
    </div>
  );
}

// ============================================================================
// EXT-4: Skin Depth & Roughness Loss (Interactive 2D Chart Synced to 3D)
// ============================================================================
export function ExtLossRoughnessTab({ inputs, result, globalOpts, programOpts, onChange }) {
  const units = globalOpts.units;
  const isMetric = units === 'Metric';
  const sUnit = smallLenUnit(units);
  const lUnit = largeLenUnit(units);
  const sep = programOpts.decimalSeparator || '.';
  const attenUnit = isMetric ? 'dB/m' : 'dB/in';

  const applyFoilPreset = (key) => {
    const p = ROUGHNESS_FOIL_PRESETS[key];
    if (!p) return;
    onChange({
      rqUm: p.rqUm,
      hurayRadiusUm: p.hurayRadiusUm,
      huraySurfaceRatio: p.huraySurfaceRatio,
    });
  };

  // Transform sweep points for Metric (dB/m) or Imperial (dB/in) display
  const chartData = result.sweepData.map((pt) =>
    isMetric
      ? {
          freqGHz: pt.freqGHz,
          total: Number((pt.totalDbIn / 0.0254).toFixed(2)),
          condRough: Number((pt.condRoughDbIn / 0.0254).toFixed(2)),
          condSmooth: Number((pt.condSmoothDbIn / 0.0254).toFixed(2)),
          diel: Number((pt.dielDbIn / 0.0254).toFixed(2)),
        }
      : {
          freqGHz: pt.freqGHz,
          total: pt.totalDbIn,
          condRough: pt.condRoughDbIn,
          condSmooth: pt.condSmoothDbIn,
          diel: pt.dielDbIn,
        }
  );

  const selectedYVal = isMetric
    ? Number(result.alphaTotalDbPerM.toFixed(2))
    : Number(result.alphaTotalDbPerIn.toFixed(4));

  const handleChartClick = (state) => {
    const f = Number(state?.activeLabel);
    if (Number.isFinite(f) && f >= result.freqMinGHz && f <= result.freqMaxGHz) {
      onChange('selectedFreqGHz', Number(f.toFixed(2)));
    }
  };

  return (
    <div className="flex flex-col gap-3 flex-1 min-h-0">
      {/* Full-Width Conductor & Roughness Model Card (Zero Truncated Select/Number Inputs!) */}
      <GroupBox
        title="Conductor & Roughness Model"
        badge={`Z0 = ${formatNum(result.z0Ohms, 1, sep)} Ω`}
        headerRight={
          <div className="flex items-center gap-1">
            {Object.keys(ROUGHNESS_FOIL_PRESETS).map((key) => (
              <button
                key={key}
                type="button"
                onClick={() => applyFoilPreset(key)}
                className="px-2 py-0.5 rounded text-[10px] font-mono bg-[#0b1119] border border-[rgba(146,165,185,0.2)] text-[#a6b2be] hover:text-[#6edcd8] hover:border-[#53d1cc]/50 transition"
              >
                {key}
              </button>
            ))}
          </div>
        }
      >
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
          <SelectField
            label="Line Type"
            value={inputs.lineType}
            onChange={(v) => onChange('lineType', v)}
            options={['Microstrip', 'Stripline']}
          />
          <SelectField
            label="Roughness Model"
            value={inputs.roughnessModel}
            onChange={(v) => onChange('roughnessModel', v)}
            options={['Huray', 'Hammerstad-Bekkedahl']}
            className="sm:col-span-2"
          />
          <NumField
            label="Loss Tangent tanδ"
            value={inputs.tanD}
            onChange={(v) => onChange('tanD', v)}
            step={0.001}
            min={0.0002}
            max={0.1}
          />
          <NumField
            label="Trace Width W"
            value={Number(toDisplaySmallLen(inputs.widthMils, units).toFixed(units === 'Metric' ? 3 : 2))}
            onChange={(v) => onChange('widthMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Dielectric Height H"
            value={Number(toDisplaySmallLen(inputs.heightMils, units).toFixed(units === 'Metric' ? 3 : 2))}
            onChange={(v) => onChange('heightMils', fromDisplaySmallLen(v, units))}
            unit={sUnit}
          />
          <NumField
            label="Trace Length L"
            value={Number(toDisplayLargeLen(inputs.lengthInches, units).toFixed(2))}
            onChange={(v) => onChange('lengthInches', fromDisplayLargeLen(v, units))}
            unit={lUnit}
          />
          <NumField
            label="Copper Weight"
            value={inputs.cuOz}
            onChange={(v) => onChange('cuOz', v)}
            unit="oz"
            step={0.5}
            min={0.25}
          />
          <SelectField
            label="Cu Temp Reference"
            value={inputs.tempRefMode || 'operating'}
            onChange={(v) => onChange('tempRefMode', v)}
            options={[
              {
                value: 'operating',
                label: `Operating (T_a+ΔT = ${Math.round((globalOpts.ambientTempC ?? 22) + (globalOpts.tempRiseC ?? 20))}°C)`,
              },
              {
                value: 'ambient',
                label: `Ambient (T_a = ${Math.round(globalOpts.ambientTempC ?? 22)}°C)`,
              },
            ]}
            className="sm:col-span-2"
          />
          {inputs.roughnessModel === 'Hammerstad-Bekkedahl' ? (
            <NumField
              label="RMS Roughness Rq"
              value={inputs.rqUm}
              onChange={(v) => onChange('rqUm', v)}
              unit="µm"
              step={0.05}
              min={0.05}
              className="sm:col-span-2"
            />
          ) : (
            <>
              <NumField
                label="Huray Sphere a"
                value={inputs.hurayRadiusUm}
                onChange={(v) => onChange('hurayRadiusUm', v)}
                unit="µm"
                step={0.05}
                min={0.05}
              />
              <NumField
                label="Huray Ratio SR"
                value={inputs.huraySurfaceRatio}
                onChange={(v) => onChange('huraySurfaceRatio', v)}
                step={0.1}
                min={0}
              />
            </>
          )}
        </div>
      </GroupBox>

      {/* Clean Loss Breakdown Card with Live Frequency Slider & Unclipped Readouts */}
      <GroupBox
        title={`Loss Breakdown @ ${formatNum(result.selectedFreqGHz, 2, sep)} GHz`}
        headerRight={
          <div className="flex items-center gap-1.5 text-[10px] font-mono text-[#94a3b8]">
            <span>Range</span>
            <input
              type="number"
              step="0.5"
              value={inputs.freqMinGHz}
              onChange={(e) => {
                const v = parseFloat(e.target.value);
                if (Number.isFinite(v) && v > 0) onChange('freqMinGHz', v);
              }}
              className="w-11 text-right bg-[#0b1119] border border-[rgba(146,165,185,0.2)] rounded px-1 py-0.5 text-[#eceae4]"
            />
            <span>–</span>
            <input
              type="number"
              step="1"
              value={inputs.freqMaxGHz}
              onChange={(e) => {
                const v = parseFloat(e.target.value);
                if (Number.isFinite(v) && v > 0.2) onChange('freqMaxGHz', v);
              }}
              className="w-11 text-right bg-[#0b1119] border border-[rgba(146,165,185,0.2)] rounded px-1 py-0.5 text-[#eceae4]"
            />
            <span>GHz</span>
          </div>
        }
      >
        <div className="mb-2.5">
          <SliderField
            label="Selected Frequency (Synced to 2D Chart & 3D Skin Depth)"
            value={result.selectedFreqGHz}
            min={result.freqMinGHz}
            max={result.freqMaxGHz}
            step={0.25}
            onChange={(v) => onChange('selectedFreqGHz', v)}
            displayText={`${formatNum(result.selectedFreqGHz, 2, sep)} GHz`}
          />
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
          <ReadoutField label="Skin Depth δ(f)" value={result.skinDepthUm} digits={3} unit="µm" highlight="teal" sep={sep} />
          <ReadoutField
            label="Roughness Factor K"
            value={result.kRough}
            digits={3}
            unit="×"
            highlight={result.kRough > 1.75 ? 'amber' : 'gold'}
            sep={sep}
          />
          <ReadoutField
            label="Total Channel Loss"
            value={result.totalLossDb}
            digits={2}
            unit="dB"
            highlight={result.totalLossDb > 12 ? 'red' : result.totalLossDb > 6 ? 'amber' : 'emerald'}
            sep={sep}
          />
          <ReadoutField
            label="Total Attenuation α"
            value={isMetric ? result.alphaTotalDbPerM : result.alphaTotalDbPerIn}
            digits={isMetric ? 2 : 3}
            unit={attenUnit}
            highlight="teal"
            sep={sep}
          />
          <ReadoutField
            label="Conductor α_cond,rough"
            value={isMetric ? result.alphaCondRoughDbPerM : result.alphaCondRoughDbPerIn}
            digits={isMetric ? 2 : 3}
            unit={attenUnit}
            highlight="gold"
            sep={sep}
          />
          <ReadoutField
            label="Dielectric α_diel"
            value={isMetric ? result.alphaDielDbPerM : result.alphaDielDbPerIn}
            digits={isMetric ? 2 : 3}
            unit={attenUnit}
            highlight={result.alphaDielDbPerIn > result.alphaCondRoughDbPerIn ? 'red' : undefined}
            sep={sep}
          />
        </div>

        {/* Visual Loss Budget Bar & δ(f) vs Roughness Physical Interpretation */}
        {(() => {
          const tot = Math.max(1e-9, result.alphaTotalDbPerIn);
          const smoothPct = Math.min(100, (result.alphaCondSmoothDbPerIn / tot) * 100);
          const roughAdded = Math.max(0, result.alphaCondRoughDbPerIn - result.alphaCondSmoothDbPerIn);
          const roughPct = Math.min(100 - smoothPct, (roughAdded / tot) * 100);
          const dielPct = Math.max(0, 100 - smoothPct - roughPct);
          const roughRefUm =
            result.roughnessModel === 'Huray' ? result.hurayRadiusUm : result.rqUm;
          const roughRefLbl =
            result.roughnessModel === 'Huray' ? `a=${result.hurayRadiusUm.toFixed(2)} µm` : `Rq=${result.rqUm.toFixed(2)} µm`;
          const regimeText =
            result.skinDepthUm <= roughRefUm * 1.6
              ? `δ (${formatNum(result.skinDepthUm, 2, sep)} µm) ≈ ${roughRefLbl} → RF current detours around peaks (+${formatNum(result.roughnessPenaltyPct, 0, sep)}% loss)`
              : `δ (${formatNum(result.skinDepthUm, 2, sep)} µm) > ${roughRefLbl} → Skin deeper than nodules (moderate roughness impact)`;

          return (
            <div className="mt-2.5 pt-2 border-t border-[rgba(146,165,185,0.14)]">
              <div className="flex flex-wrap items-center justify-between gap-2 text-[10px] font-mono mb-1">
                <span className="text-[#94a3b8]">Loss Share @ {formatNum(result.selectedFreqGHz, 2, sep)} GHz</span>
                <div className="flex items-center gap-2.5">
                  <span className="text-[#cbd5e1]">Smooth Cu {smoothPct.toFixed(0)}%</span>
                  <span className="text-[#f6c343]">+Roughness {roughPct.toFixed(0)}%</span>
                  <span className="text-[#f87171]">Dielectric {dielPct.toFixed(0)}%</span>
                </div>
              </div>
              <div className="h-2 w-full rounded-full overflow-hidden flex bg-[#0b1119] border border-[rgba(146,165,185,0.18)]">
                <div style={{ width: `${smoothPct}%` }} className="bg-[#94a3b8] h-full transition-all" />
                <div style={{ width: `${roughPct}%` }} className="bg-[#f6c343] h-full transition-all" />
                <div style={{ width: `${dielPct}%` }} className="bg-[#f44336] h-full transition-all" />
              </div>
              <div className="mt-1.5 text-[10.5px] font-mono text-[#a6b2be]">
                <span className="text-[#53d1cc] font-semibold mr-1.5">Physics:</span>
                {regimeText}
              </div>
            </div>
          );
        })()}
      </GroupBox>

      {/* Interactive 2D Frequency-Loss Decomposition Chart Synced with 3D */}
      <GroupBox
        title={`Attenuation Spectrum α(f) [${attenUnit}] — Click Chart to Sync 3D`}
        badge={`Roughness +${formatNum(result.roughnessPenaltyPct, 1, sep)}%`}
        className="flex-1 min-h-[215px] flex flex-col"
      >
        <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-[10px] font-mono text-[#94a3b8] mb-1.5">
          <span className="inline-flex items-center gap-1.5">
            <span className="w-3 h-0.5 bg-[#53d1cc] inline-block" /> Total α
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="w-3 h-0.5 bg-[#f6c343] inline-block" /> Cond Rough
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="w-3 h-0.5 border-t border-dashed border-[#94a3b8] inline-block" /> Cond Smooth
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="w-3 h-0.5 bg-[#f44336] inline-block" /> Dielectric
          </span>
        </div>

        <div className="flex-1 min-h-[155px] w-full bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded-lg p-2 flex flex-col">
          <div className="relative flex-1 min-h-[138px] w-full">
            <div className="absolute inset-0">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart
                  data={chartData}
                  margin={{ top: 8, right: 14, left: -8, bottom: 2 }}
                  onClick={handleChartClick}
                  style={{ cursor: 'crosshair' }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(146,165,185,0.14)" />
                  <XAxis
                    dataKey="freqGHz"
                    type="number"
                    domain={[result.freqMinGHz, result.freqMaxGHz]}
                    tickCount={7}
                    tickFormatter={(v) => `${Number(Number(v).toFixed(1))}G`}
                    tick={{ fill: '#94a3b8', fontSize: 10 }}
                    stroke="rgba(146,165,185,0.22)"
                  />
                  <YAxis
                    tick={{ fill: '#53d1cc', fontSize: 10 }}
                    stroke="rgba(146,165,185,0.22)"
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#10161e',
                      borderColor: 'rgba(146,165,185,0.28)',
                      borderRadius: '8px',
                      fontSize: 11,
                      color: '#edf2f7',
                    }}
                    formatter={(val, name) => [`${val} ${attenUnit}`, name]}
                    labelFormatter={(f) => `f = ${Number(f).toFixed(2)} GHz (click to inspect in 3D)`}
                  />
                  <ReferenceLine
                    x={Number(result.selectedFreqGHz.toFixed(2))}
                    stroke="#ddbb83"
                    strokeDasharray="4 3"
                    strokeWidth={1.5}
                  />
                  <Line type="monotone" dataKey="total" name="α_total" stroke="#53d1cc" strokeWidth={2.2} dot={false} />
                  <Line type="monotone" dataKey="condRough" name="α_cond,rough" stroke="#f6c343" strokeWidth={1.6} dot={false} />
                  <Line type="monotone" dataKey="condSmooth" name="α_cond,smooth" stroke="#94a3b8" strokeDasharray="4 3" strokeWidth={1.3} dot={false} />
                  <Line type="monotone" dataKey="diel" name="α_diel" stroke="#f44336" strokeWidth={1.6} dot={false} />
                  <ReferenceDot
                    x={Number(result.selectedFreqGHz.toFixed(2))}
                    y={selectedYVal}
                    r={4.5}
                    fill="#ddbb83"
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

// ============================================================================
// EXT-5: IEC 60664-1 / IEC 62368-1 Creepage, Clearance & HV Air Slots
// ============================================================================
export function ExtIecCreepageTab({ inputs, result, globalOpts, programOpts, onChange }) {
  const units = globalOpts.units;
  const isMetric = units === 'Metric';
  const sUnit = smallLenUnit(units);
  const sep = programOpts.decimalSeparator || '.';

  const fmtDist = (mm) =>
    isMetric
      ? `${formatNum(mm, 2, sep)} mm`
      : `${formatNum(mm / 0.0254, 1, sep)} mil (${formatNum(mm, 2, sep)} mm)`;

  const applyPreset = (p) => {
    onChange({ ...p.patch });
  };

  const pdLabels = {
    1: 'PD1 (Clean/Sealed)',
    2: 'PD2 (Office/Lab)',
    3: 'PD3 (Industrial)',
  };

  return (
    <div className="flex-1 flex flex-col gap-3">
      {/* Quick HV Safety Certification Presets */}
      <GroupBox
        title="IEC 60664-1 / IEC 62368-1 Safety & Isolation Parameters"
        badge={`${result.standardMode} · ${result.insulationType}`}
        headerRight={
          <span
            className={`px-2 py-0.5 rounded-full text-[10px] font-bold font-mono border ${
              result.clearancePass && result.creepagePass
                ? 'bg-emerald-500/20 text-emerald-300 border-emerald-400/40'
                : 'bg-rose-500/20 text-rose-300 border-rose-400/40'
            }`}
          >
            {result.clearancePass && result.creepagePass ? 'CERTIFIED PASS' : 'CLEARANCE/CREEPAGE FAIL'}
          </span>
        }
      >
        <div className="flex flex-wrap gap-1.5 mb-2.5">
          {Object.entries(IEC_PRESETS).map(([key, p]) => (
            <button
              key={key}
              type="button"
              onClick={() => applyPreset(p)}
              className="px-2 py-1 rounded text-[10.5px] font-mono bg-[#0b1119] border border-[rgba(146,165,185,0.22)] text-[#cbd5e1] hover:border-[#53d1cc] hover:text-white transition"
            >
              {p.label}
            </button>
          ))}
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 mb-2">
          <SelectField
            label="Safety Standard"
            value={inputs.standardMode}
            onChange={(v) => onChange('standardMode', v)}
            options={IEC_STANDARD_MODES}
          />
          <SelectField
            label="Insulation Type"
            value={inputs.insulationType}
            onChange={(v) => onChange('insulationType', v)}
            options={IEC_INSULATION_TYPES}
          />
          <SelectField
            label="Overvoltage Cat."
            value={inputs.overvoltageCategory}
            onChange={(v) => onChange('overvoltageCategory', v)}
            options={IEC_OVC_OPTIONS.map((o) => ({ value: o, label: `OVC ${o}` }))}
          />
          <SelectField
            label="Pollution Degree"
            value={String(inputs.pollutionDegree)}
            onChange={(v) => onChange('pollutionDegree', Number(v))}
            options={IEC_POLLUTION_DEGREES.map((pd) => ({
              value: String(pd),
              label: pdLabels[pd] || `PD${pd}`,
            }))}
          />
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
          <NumField
            label="Mains Voltage"
            value={inputs.mainsVoltageVrms}
            onChange={(v) => onChange('mainsVoltageVrms', Math.max(0, v))}
            unit="Vrms"
            step={10}
          />
          <NumField
            label="Working Voltage"
            value={inputs.workingVoltageVrms}
            onChange={(v) => onChange('workingVoltageVrms', Math.max(0, v))}
            unit="Vrms"
            step={10}
          />
          <SelectField
            label="CTI Material Group"
            value={inputs.materialGroup}
            onChange={(v) => onChange('materialGroup', v)}
            options={Object.entries(IEC_CTI_GROUPS).map(([key, g]) => ({
              value: key,
              label: `${key} (${g.ctiRange})`,
            }))}
          />
          <NumField
            label="Operating Altitude"
            value={inputs.altitudeM}
            onChange={(v) => onChange('altitudeM', Math.max(0, Math.min(10000, v)))}
            unit="m"
            step={500}
            hint={`${result.altitudeFactor.toFixed(2)}×`}
          />
          <SelectField
            label="Surface Coating"
            value={inputs.surfaceCoating}
            onChange={(v) => onChange('surfaceCoating', v)}
            options={IEC_COATING_OPTIONS}
            className="col-span-2"
          />
          <SelectField
            label="Electric Field"
            value={inputs.fieldCondition}
            onChange={(v) => onChange('fieldCondition', v)}
            options={IEC_FIELD_CONDITIONS}
          />
          <div className="flex flex-col justify-end gap-1">
            <ToggleSwitch
              label="Manual U_imp (kV)"
              checked={Boolean(inputs.useManualImpulse)}
              onChange={(v) => onChange('useManualImpulse', v)}
            />
            {inputs.useManualImpulse && (
              <NumField
                value={inputs.manualImpulseVkV}
                onChange={(v) => onChange('manualImpulseVkV', Math.max(0.33, v))}
                unit="kV"
                step={0.5}
              />
            )}
          </div>
        </div>
      </GroupBox>

      {/* PCB Geometry & Milled Air Slot / Barrier Rib Controls */}
      <div className="flex flex-col gap-3">
        <GroupBox title="PCB Isolation Geometry & Milled Slot / Rib">
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
            <SelectField
              label="Barrier / Slot Type"
              value={inputs.barrierType}
              onChange={(v) => onChange('barrierType', v)}
              options={IEC_BARRIER_TYPES}
              className="col-span-2 sm:col-span-3"
            />
            <NumField
              label="Conductor Gap (Air)"
              value={inputs.conductorGapMm}
              onChange={(v) => onChange('conductorGapMm', Math.max(0.1, v))}
              unit="mm"
              step={0.25}
            />
            <NumField
              label="HV Pad Length"
              value={inputs.padLengthMm}
              onChange={(v) => onChange('padLengthMm', Math.max(0.5, v))}
              unit="mm"
              step={0.5}
            />
            {inputs.barrierType !== 'None' && (
              <>
                <NumField
                  label={
                    inputs.barrierType === 'Air Slot (Through-Cutout)'
                      ? `Slot Width W (X≥${result.minSlotWidthXMm}mm)`
                      : 'Barrier Thickness'
                  }
                  value={inputs.slotWidthMm}
                  onChange={(v) => onChange('slotWidthMm', Math.max(0.1, v))}
                  unit="mm"
                  step={0.1}
                  hint={
                    inputs.barrierType === 'Air Slot (Through-Cutout)'
                      ? inputs.slotWidthMm >= result.minSlotWidthXMm
                        ? 'W ≥ X OK'
                        : 'W < X FAIL'
                      : ''
                  }
                />
                <NumField
                  label={
                    inputs.barrierType === 'Air Slot (Through-Cutout)'
                      ? 'Milled Slot Length L'
                      : 'Barrier Length L'
                  }
                  value={inputs.slotLengthMm}
                  onChange={(v) => onChange('slotLengthMm', Math.max(0.5, v))}
                  unit="mm"
                  step={0.5}
                />
              </>
            )}
            {inputs.barrierType === 'Insulating Rib / Barrier' && (
              <NumField
                label="Barrier Height H"
                value={inputs.ribHeightMm}
                onChange={(v) => onChange('ribHeightMm', Math.max(0.2, v))}
                unit="mm"
                step={0.5}
              />
            )}
            <NumField
              label="PCB Thickness"
              value={inputs.pcbThicknessMm}
              onChange={(v) => onChange('pcbThicknessMm', Math.max(0.4, v))}
              unit="mm"
              step={0.2}
            />
          </div>
        </GroupBox>

        <GroupBox title="Solved Clearance & Creepage Verification">
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
            <ReadoutField
              label="Required Clearance"
              rawText={fmtDist(result.requiredClearanceMm)}
              highlight="teal"
            />
            <ReadoutField
              label={`Actual Clearance (${result.clearancePass ? 'PASS' : 'FAIL'})`}
              rawText={fmtDist(result.actualClearanceMm)}
              highlight={result.clearancePass ? 'emerald' : 'red'}
            />
            <ReadoutField
              label="Required Creepage"
              rawText={fmtDist(result.requiredCreepageMm)}
              highlight="teal"
            />
            <ReadoutField
              label={`Actual Creepage (${result.creepagePass ? 'PASS' : 'FAIL'})`}
              rawText={fmtDist(result.actualCreepageMm)}
              highlight={result.creepagePass ? 'emerald' : 'red'}
            />
            <ReadoutField
              label="Rated Impulse U_imp"
              rawText={`${formatNum(result.effectiveImpulseV / 1000, 2, sep)} kV (Base ${formatNum(result.baseImpulseV / 1000, 2, sep)} kV)`}
            />
            <ReadoutField
              label="Min Slot Width X (PD)"
              rawText={`${formatNum(result.minSlotWidthXMm, 2, sep)} mm · ${result.slotCountsForCreepage ? `+${formatNum(result.slotCreepageGainMm, 2, sep)} mm gain` : 'No gain'}`}
              highlight={
                inputs.barrierType === 'Air Slot (Through-Cutout)'
                  ? result.slotCountsForCreepage
                    ? 'emerald'
                    : 'red'
                  : 'default'
              }
            />
          </div>
          <div className="mt-2 pt-2 border-t border-[rgba(146,165,185,0.14)] text-[10.5px] font-mono text-[#a6b2be] flex flex-wrap justify-between gap-2">
            <span>Clr Path: <strong className="text-[#eceae4]">{result.governingClearancePath}</strong></span>
            <span>Crp Path: <strong className="text-[#53d1cc]">{result.governingCreepagePath}</strong></span>
          </div>
        </GroupBox>
      </div>

      {/* Interactive Recharts Voltage vs Required Creepage & Clearance Curve */}
      <GroupBox
        title="Working Voltage vs Required Creepage & Clearance [mm]"
        badge={`PD${result.effectivePd} · Group ${result.materialGroup} · ${result.altitudeM}m`}
        className="flex-1 min-h-[210px] flex flex-col"
      >
        <div className="flex-1 min-h-[155px] w-full bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded-lg p-2 flex flex-col">
          <div className="relative flex-1 min-h-[140px] w-full">
            <div className="absolute inset-0">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart
                  data={result.voltageSweep}
                  margin={{ top: 8, right: 14, left: -8, bottom: 2 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(146,165,185,0.14)" />
                  <XAxis
                    dataKey="voltageVrms"
                    type="number"
                    tickFormatter={(v) => `${v}V`}
                    tick={{ fill: '#94a3b8', fontSize: 10 }}
                    stroke="rgba(146,165,185,0.22)"
                  />
                  <YAxis
                    tick={{ fill: '#53d1cc', fontSize: 10 }}
                    stroke="rgba(146,165,185,0.22)"
                    unit="mm"
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#10161e',
                      borderColor: 'rgba(146,165,185,0.28)',
                      borderRadius: '8px',
                      fontSize: 11,
                      color: '#edf2f7',
                    }}
                    formatter={(val, name) => [`${val} mm`, name]}
                    labelFormatter={(v) => `Working Voltage = ${v} Vrms`}
                  />
                  <ReferenceLine
                    y={result.actualCreepageMm}
                    stroke="#34d399"
                    strokeDasharray="4 3"
                    label={{ value: `Actual Crp ${result.actualCreepageMm.toFixed(1)}mm`, fill: '#34d399', fontSize: 10, position: 'insideTopRight' }}
                  />
                  <ReferenceLine
                    y={result.actualClearanceMm}
                    stroke="#fb923c"
                    strokeDasharray="3 3"
                    label={{ value: `Actual Clr ${result.actualClearanceMm.toFixed(1)}mm`, fill: '#fb923c', fontSize: 10, position: 'insideBottomRight' }}
                  />
                  <Line type="monotone" dataKey="reqCreepageMm" name="Req. Creepage" stroke="#38bdf8" strokeWidth={2.2} dot={false} />
                  <Line type="monotone" dataKey="reqClearanceMm" name="Req. Clearance" stroke="#f59e0b" strokeWidth={1.8} dot={false} />
                  <ReferenceDot
                    x={result.workingVoltageVrms}
                    y={result.requiredCreepageMm}
                    r={4.5}
                    fill="#ddbb83"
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

// ============================================================================
// EXT-6: SMT Stencil Aperture, Paste Volume & 3D SPI (IPC-7525B / J-STD-005)
// ============================================================================
export function ExtStencilSpiTab({ inputs, result, globalOpts, programOpts, onChange }) {
  const units = globalOpts.units;
  const isMetric = units === 'Metric';
  const sep = programOpts.decimalSeparator || '.';

  const applyPreset = (p) => {
    onChange({ ...p.patch });
  };

  return (
    <div className="flex-1 flex flex-col gap-3">
      {/* Component Presets + Core Aperture & Stencil Geometry */}
      <GroupBox
        title="IPC-7525B Aperture Geometry & Stencil Technology"
        badge={`AR = ${formatNum(result.areaRatio, 3, sep)} (≥${result.arMinRequired})`}
        headerRight={
          <span
            className={`px-2 py-0.5 rounded-full text-[10px] font-bold font-mono border ${
              result.arPass && result.aspectPass && result.fiveBallPass
                ? 'bg-emerald-500/20 text-emerald-300 border-emerald-400/40'
                : 'bg-rose-500/20 text-rose-300 border-rose-400/40'
            }`}
          >
            {result.arPass && result.aspectPass && result.fiveBallPass
              ? `RELEASE PASS (TE ${result.transferEfficiencyPct.toFixed(0)}%)`
              : 'PASTE RELEASE RISK'}
          </span>
        }
      >
        <div className="flex flex-wrap gap-1.5 mb-2.5">
          {Object.entries(SMT_COMPONENT_PRESETS).map(([key, p]) => (
            <button
              key={key}
              type="button"
              onClick={() => applyPreset(p)}
              className="px-2 py-1 rounded text-[10.5px] font-mono bg-[#0b1119] border border-[rgba(146,165,185,0.22)] text-[#cbd5e1] hover:border-[#53d1cc] hover:text-white transition"
            >
              {p.label}
            </button>
          ))}
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 mb-2">
          <SelectField
            label="Aperture Shape"
            value={inputs.apertureShape}
            onChange={(v) => onChange('apertureShape', v)}
            options={APERTURE_SHAPES}
          />
          <SelectField
            label="Solder Powder (J-STD-005)"
            value={inputs.powderType}
            onChange={(v) => onChange('powderType', v)}
            options={[
              { value: 'Auto', label: `Auto (${result.recommendedPowder})` },
              ...Object.values(POWDER_TYPES).map((p) => ({
                value: p.id,
                label: `${p.id} (${p.rangeUm})`,
              })),
            ]}
          />
          <SelectField
            label="Stencil Technology"
            value={inputs.stencilTech}
            onChange={(v) => onChange('stencilTech', v)}
            options={Object.entries(STENCIL_TECH_OPTIONS).map(([name, t]) => ({
              value: name,
              label: `${name} (AR≥${t.arMin})`,
            }))}
            className="sm:col-span-2"
          />
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
          <NumField
            label={inputs.apertureShape === 'Circle' ? 'Diameter D' : inputs.apertureShape === 'QFN Window-Pane' ? 'Thermal Pad W' : 'Aperture Width W'}
            value={inputs.apertureWidthMm}
            onChange={(v) => onChange('apertureWidthMm', Math.max(0.04, v))}
            unit="mm"
            step={0.02}
          />
          {inputs.apertureShape !== 'Circle' && (
            <NumField
              label={inputs.apertureShape === 'QFN Window-Pane' ? 'Thermal Pad L' : 'Aperture Length L'}
              value={inputs.apertureLengthMm}
              onChange={(v) => onChange('apertureLengthMm', Math.max(0.04, v))}
              unit="mm"
              step={0.05}
            />
          )}
          <NumField
            label="Foil Thickness T"
            value={inputs.stencilThicknessMm}
            onChange={(v) => onChange('stencilThicknessMm', Math.max(0.04, v))}
            unit="mm"
            step={0.01}
            hint={`${(inputs.stencilThicknessMm / 0.0254).toFixed(1)} mil`}
          />
          {inputs.apertureShape === 'Rounded Rectangle' && (
            <NumField
              label="Corner Radius R"
              value={inputs.cornerRadiusMm}
              onChange={(v) => onChange('cornerRadiusMm', Math.max(0, v))}
              unit="mm"
              step={0.01}
            />
          )}
          {inputs.apertureShape === 'Home-Plate' && (
            <NumField
              label="Chamfer Trim"
              value={inputs.homePlateTrimPct}
              onChange={(v) => onChange('homePlateTrimPct', Math.max(5, Math.min(40, v)))}
              unit="%"
              step={5}
            />
          )}
          {inputs.apertureShape === 'QFN Window-Pane' && (
            <>
              <NumField
                label="Grid Columns (Nx)"
                value={inputs.qfnGridX}
                onChange={(v) => onChange('qfnGridX', Math.max(1, Math.min(8, Math.round(v))))}
                step={1}
              />
              <NumField
                label="Grid Rows (Ny)"
                value={inputs.qfnGridY}
                onChange={(v) => onChange('qfnGridY', Math.max(1, Math.min(8, Math.round(v))))}
                step={1}
              />
              <NumField
                label="Web Bridge Width"
                value={inputs.qfnWebWidthMm}
                onChange={(v) => onChange('qfnWebWidthMm', Math.max(0.1, v))}
                unit="mm"
                step={0.05}
              />
              <NumField
                label="Edge Pullback"
                value={inputs.qfnEdgeMarginMm}
                onChange={(v) => onChange('qfnEdgeMarginMm', Math.max(0, v))}
                unit="mm"
                step={0.05}
              />
            </>
          )}
        </div>
      </GroupBox>

      {/* Paste Volume, 3D SPI Readouts + Step Stencil Keepout Panel */}
      <div className="flex flex-col gap-3">
        <GroupBox title="Paste Release, 3D SPI & 5-Ball Check">
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
            <ReadoutField
              label="Area Ratio (AR)"
              value={result.areaRatio}
              decimals={3}
              sep={sep}
              highlight={result.arPass ? 'emerald' : 'red'}
            />
            <ReadoutField
              label="Aspect Ratio (W/T)"
              rawText={`${formatNum(result.aspectRatio, 2, sep)}:1`}
              highlight={result.aspectPass ? 'emerald' : 'red'}
            />
            <ReadoutField
              label="Transfer Eff. (TE%)"
              rawText={`${formatNum(result.transferEfficiencyPct, 1, sep)}%`}
              hint={`±${formatNum(result.estimatedCovPct, 1, sep)}% CoV`}
              highlight={result.spiWindowPass ? 'emerald' : 'amber'}
            />
            <ReadoutField
              label="Predicted Paste Vol."
              rawText={`${formatNum(result.predictedVolumeNl, 2, sep)} nL`}
              hint={`${formatNum(result.predictedVolumeMm3, 4, sep)} mm³`}
              highlight="teal"
            />
            <ReadoutField
              label="Deposit Height (SPI)"
              rawText={`${formatNum(result.predictedDepositHeightUm, 0, sep)} µm`}
              hint={`T=${formatNum(result.stencilThicknessMm * 1000, 0, sep)} µm`}
            />
            <ReadoutField
              label={`5-Ball (${result.selectedPowder})`}
              rawText={`${formatNum(result.ballsAcrossWidth, 1, sep)} balls`}
              hint={`≥${formatNum(result.powderInfo.minAperture5BallUm, 0, sep)} µm`}
              highlight={result.fiveBallPass ? 'emerald' : 'red'}
            />
          </div>
          {result.qfnWindow && (
            <div className="mt-2 pt-2 border-t border-[rgba(146,165,185,0.14)] grid grid-cols-3 gap-2 text-[10.5px] font-mono">
              <ReadoutField
                label="QFN Coverage"
                rawText={`${formatNum(result.qfnWindow.actualCoveragePct, 1, sep)}% (50–75%)`}
                highlight={result.qfnWindow.coveragePass ? 'emerald' : 'amber'}
              />
              <ReadoutField
                label="Single Pane Size"
                rawText={`${formatNum(result.qfnWindow.paneWidthMm, 2, sep)}×${formatNum(result.qfnWindow.paneLengthMm, 2, sep)} mm`}
              />
              <ReadoutField
                label="IPC-7095D Void Risk"
                rawText={result.qfnWindow.voidingRisk}
                highlight={result.qfnWindow.voidingRisk === 'LOW' ? 'emerald' : 'amber'}
              />
            </div>
          )}
        </GroupBox>

        <GroupBox
          title="Step-Down Stencil & Keepout (IPC-7525B)"
          badge={result.stepAnalysis.stepNeeded ? 'STEP NEEDED' : 'FLAT FOIL OK'}
        >
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
            <NumField
              label="Coarse Pad Foil T"
              value={inputs.coarsePadTargetThicknessMm}
              onChange={(v) => onChange('coarsePadTargetThicknessMm', Math.max(0.05, v))}
              unit="mm"
              step={0.01}
            />
            <NumField
              label="Available Keepout"
              value={inputs.availableKeepoutMm}
              onChange={(v) => onChange('availableKeepoutMm', Math.max(0.1, v))}
              unit="mm"
              step={0.25}
            />
            <ReadoutField
              label="Max Safe Foil T"
              rawText={`${formatNum(result.stepAnalysis.maxSafeThicknessMm, 3, sep)} mm`}
              hint={`${formatNum(result.stepAnalysis.maxSafeThicknessMils, 1, sep)} mil`}
              highlight={result.stepAnalysis.stepNeeded ? 'amber' : 'emerald'}
            />
            <ReadoutField
              label="Step Depth ΔT"
              rawText={`${formatNum(result.stepAnalysis.stepDeltaMm, 3, sep)} mm`}
              hint={`${formatNum(result.stepAnalysis.stepDeltaMm * 1000, 0, sep)} µm`}
              highlight={result.stepAnalysis.stepDepthPass ? 'default' : 'red'}
            />
            <ReadoutField
              label="Req. Keepout K1"
              rawText={`${formatNum(result.stepAnalysis.requiredK1Mm, 2, sep)} mm`}
              highlight={result.stepAnalysis.keepoutPass ? 'emerald' : 'red'}
            />
            <ReadoutField
              label="Inner Edge K2"
              rawText={`≥ ${formatNum(result.stepAnalysis.requiredK2Mm, 2, sep)} mm`}
            />
          </div>
        </GroupBox>
      </div>

      {/* Interactive Recharts Transfer Efficiency (TE%) vs Area Ratio & SPI Control Limits */}
      <GroupBox
        title="3D SPI Transfer Efficiency (TE%) vs Area Ratio (AR)"
        badge={`SPI Window ${result.spiLowerPct}–${result.spiUpperPct}%`}
        className="flex-1 min-h-[205px] flex flex-col"
      >
        <div className="flex-1 min-h-[150px] w-full bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded-lg p-2 flex flex-col">
          <div className="relative flex-1 min-h-[136px] w-full">
            <div className="absolute inset-0">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart
                  data={result.arCurve}
                  margin={{ top: 8, right: 14, left: -8, bottom: 2 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(146,165,185,0.14)" />
                  <XAxis
                    dataKey="areaRatio"
                    type="number"
                    domain={[0.35, 1.3]}
                    tick={{ fill: '#94a3b8', fontSize: 10 }}
                    stroke="rgba(146,165,185,0.22)"
                  />
                  <YAxis
                    domain={[20, 110]}
                    tick={{ fill: '#53d1cc', fontSize: 10 }}
                    stroke="rgba(146,165,185,0.22)"
                    unit="%"
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#10161e',
                      borderColor: 'rgba(146,165,185,0.28)',
                      borderRadius: '8px',
                      fontSize: 11,
                      color: '#edf2f7',
                    }}
                    formatter={(val, name) => [`${val}%`, name]}
                    labelFormatter={(v) => `Area Ratio AR = ${v}`}
                  />
                  <ReferenceLine
                    x={result.arMinRequired}
                    stroke="#f59e0b"
                    strokeDasharray="4 3"
                    label={{ value: `AR_min ${result.arMinRequired}`, fill: '#f59e0b', fontSize: 10, position: 'insideTopRight' }}
                  />
                  <ReferenceLine
                    y={result.spiLowerPct}
                    stroke="#f43f5e"
                    strokeDasharray="3 3"
                    label={{ value: `SPI Low ${result.spiLowerPct}%`, fill: '#f43f5e', fontSize: 10, position: 'insideBottomRight' }}
                  />
                  <Line type="monotone" dataKey="transferEfficiencyPct" name="Transfer Efficiency" stroke="#53d1cc" strokeWidth={2.3} dot={false} />
                  <Line type="monotone" dataKey="covPct" name="Est. CoV Scatter" stroke="#ddbb83" strokeDasharray="4 3" strokeWidth={1.4} dot={false} />
                  <ReferenceDot
                    x={Math.min(1.3, Math.max(0.35, Number(result.areaRatio.toFixed(2))))}
                    y={Number(result.transferEfficiencyPct.toFixed(1))}
                    r={5}
                    fill={result.arPass ? '#34d399' : '#ef4444'}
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

