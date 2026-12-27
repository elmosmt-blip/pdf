// ============================================================================
// Wave 2 IPC Engineering Studio Tabs:
//   - EXT-13: IPC-7351B SMD Land Pattern & Footprint Calculator
//   - EXT-14: IPC-2223E/F & IPC-6013E Flex & Rigid-Flex Calculator
//   - EXT-15: IPC-4101/4103/4202 Laminates, IPC-6012F Cavities & IPC-TM-650 QA
// ============================================================================
import React from 'react';
import {
  GroupBox,
  NumField,
  SelectField,
  ReadoutField,
  ToggleSwitch,
} from '../FieldWidgets.jsx';
import { formatNum, smallLenUnit, toDisplaySmallLen, fromDisplaySmallLen } from '../../engine/units.js';
import {
  IPC7351_DENSITY_LEVELS,
  IPC7351_FAMILIES,
  IPC7351_PRESETS,
  IPC7351_ZERO_ORIENTATIONS,
} from '../../engine/calculators/ext_ipc7351_land_pattern.js';
import {
  FLEX_ADHESIVE_MODES,
  FLEX_APPLICATION_MODES,
  FLEX_COPPER_FOILS,
  FLEX_TYPES,
} from '../../engine/calculators/ext_flex_rigidflex.js';
import { CAVITY_TYPES } from '../../engine/calculators/ext_laminate_cavity_qa.js';

function WarningList({ warnings }) {
  if (!warnings || warnings.length === 0) return null;
  return (
    <div className="flex flex-col gap-1.5">
      {warnings.map((w, i) => (
        <div
          key={`${w.code}-${i}`}
          className={`px-2.5 py-1.5 rounded border text-[11px] leading-snug ${
            w.severity === 'FAIL'
              ? 'bg-[#f44336]/12 border-[#f44336]/40 text-red-200'
              : 'bg-[#ff9800]/12 border-[#ff9800]/40 text-amber-200'
          }`}
        >
          <span className="font-mono font-bold mr-1.5">[{w.severity}]</span>
          {w.message}
        </div>
      ))}
    </div>
  );
}

// ============================================================================
// EXT-13: IPC-7351B SMD Land Pattern & Footprint Calculator
// ============================================================================
export function ExtIpc7351Tab({ inputs, result, programOpts, onChange }) {
  const sep = programOpts.decimalSeparator || '.';

  const applyPreset = (pid) => {
    const p = IPC7351_PRESETS[pid];
    if (!p) return;
    onChange({
      presetId: pid,
      family: p.family,
      lMinMm: p.lMinMm,
      lMaxMm: p.lMaxMm,
      tMinMm: p.tMinMm,
      tMaxMm: p.tMaxMm,
      wMinMm: p.wMinMm,
      wMaxMm: p.wMaxMm,
      bodyWidthMm: p.bodyWidthMm,
      heightMaxMm: p.heightMaxMm,
      pitchMm: p.pitchMm,
      pinCount: p.pinCount,
      hasThermalPad: p.hasThermalPad,
      thermalPadMm: p.thermalPadMm,
    });
  };

  return (
    <div className="flex flex-col gap-3">
      {/* Quick Package Presets */}
      <div className="flex flex-wrap items-center gap-1.5 px-2.5 py-2 rounded-lg bg-[#0b1119] border border-[rgba(146,165,185,0.18)]">
        <span className="text-[10px] font-mono uppercase tracking-wider text-slate-400 mr-1">
          IPC-7351B Presets:
        </span>
        {Object.values(IPC7351_PRESETS).map((p) => {
          const active = inputs.presetId === p.id;
          return (
            <button
              key={p.id}
              type="button"
              onClick={() => applyPreset(p.id)}
              className={`px-2 py-0.5 rounded text-[10.5px] font-mono border transition cursor-pointer ${
                active
                  ? 'bg-[#53d1cc]/18 border-[#53d1cc]/65 text-[#6edcd8] font-semibold'
                  : 'bg-[#10161e] border-[rgba(146,165,185,0.2)] text-slate-300 hover:border-[#53d1cc]/50 hover:text-white'
              }`}
            >
              {p.label}
            </button>
          );
        })}
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-3">
        <GroupBox title="Component Dimensions & IPC-7351B Rules (mm)" className="xl:col-span-6">
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
            <SelectField
              label="Package Family"
              value={inputs.family}
              onChange={(v) => onChange('family', v)}
              options={Object.values(IPC7351_FAMILIES).map((f) => ({ id: f.id, label: f.label }))}
              className="col-span-2 sm:col-span-3"
            />
            <SelectField
              label="Density Level (A/B/C)"
              value={inputs.densityLevel}
              onChange={(v) => onChange('densityLevel', v)}
              options={IPC7351_DENSITY_LEVELS}
              className="col-span-2 sm:col-span-3"
            />
            <SelectField
              label="Zero Orientation (Pin 1)"
              value={inputs.zeroOrientation || 'Level A'}
              onChange={(v) => onChange('zeroOrientation', v)}
              options={IPC7351_ZERO_ORIENTATIONS}
              className="col-span-2 sm:col-span-3"
            />
            <NumField label="L min (Overall)" value={inputs.lMinMm} onChange={(v) => onChange('lMinMm', v)} unit="mm" step={0.05} />
            <NumField label="L max (Overall)" value={inputs.lMaxMm} onChange={(v) => onChange('lMaxMm', v)} unit="mm" step={0.05} />
            <NumField label="Body Width" value={inputs.bodyWidthMm} onChange={(v) => onChange('bodyWidthMm', v)} unit="mm" step={0.05} />
            <NumField label="T min (Lead Len)" value={inputs.tMinMm} onChange={(v) => onChange('tMinMm', v)} unit="mm" step={0.05} />
            <NumField label="T max (Lead Len)" value={inputs.tMaxMm} onChange={(v) => onChange('tMaxMm', v)} unit="mm" step={0.05} />
            <NumField label="Height max" value={inputs.heightMaxMm} onChange={(v) => onChange('heightMaxMm', v)} unit="mm" step={0.05} />
            <NumField label="W min (Lead Wid)" value={inputs.wMinMm} onChange={(v) => onChange('wMinMm', v)} unit="mm" step={0.02} />
            <NumField label="W max (Lead Wid)" value={inputs.wMaxMm} onChange={(v) => onChange('wMaxMm', v)} unit="mm" step={0.02} />
            <NumField label="Fab / Place Tol (F)" value={inputs.fabTolMm} onChange={(v) => onChange('fabTolMm', v)} unit="mm" step={0.01} />
            {!result.isTwoTerminal && (
              <>
                <NumField label="Lead Pitch (e)" value={inputs.pitchMm} onChange={(v) => onChange('pitchMm', v)} unit="mm" step={0.05} />
                <NumField label="Pin Count" value={inputs.pinCount} onChange={(v) => onChange('pinCount', v)} step={2} />
                <NumField label="Mask Expansion" value={inputs.maskExpansionMm} onChange={(v) => onChange('maskExpansionMm', v)} unit="mm" step={0.01} />
              </>
            )}
            {inputs.family === 'qfn_dfn' && (
              <>
                <ToggleSwitch
                  label="Exposed Thermal Pad"
                  checked={Boolean(inputs.hasThermalPad)}
                  onChange={(v) => onChange('hasThermalPad', v)}
                />
                {inputs.hasThermalPad && (
                  <NumField label="Thermal Pad □" value={inputs.thermalPadMm} onChange={(v) => onChange('thermalPadMm', v)} unit="mm" step={0.1} />
                )}
              </>
            )}
          </div>
        </GroupBox>

        <GroupBox title="IPC-7351B RSS Land Pattern Outputs" badge={result.ipcName} className="xl:col-span-6">
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 mb-2.5">
            <ReadoutField label="Z_max (Outer Span)" value={result.zMaxMm} decimals={2} unit="mm" sep={sep} highlight="emerald" />
            <ReadoutField label="G_min (Inner Gap)" value={result.gMinMm} decimals={2} unit="mm" sep={sep} highlight="emerald" />
            <ReadoutField label="X_max (Pad Width)" value={result.xMaxMm} decimals={2} unit="mm" sep={sep} highlight="emerald" />
            <ReadoutField
              label="Pad Size (L × W)"
              rawText={`${formatNum(result.padLengthMm, 2, sep)} × ${formatNum(result.padWidthMm, 2, sep)} mm`}
              highlight="gold"
            />
            <ReadoutField
              label="Pad Size (mils)"
              rawText={`${formatNum(result.padLengthMils, 1, sep)} × ${formatNum(result.padWidthMils, 1, sep)} mil`}
            />
            <ReadoutField label="Pad Center Span" value={result.padCenterSpanMm} decimals={2} unit="mm" sep={sep} />
            <ReadoutField
              label="Courtyard (L × W)"
              rawText={`${formatNum(result.courtyardLengthMm, 2, sep)} × ${formatNum(result.courtyardWidthMm, 2, sep)} mm`}
              highlight="emerald"
            />
            <ReadoutField label="Courtyard Excess" value={result.courtyardExcessMm} decimals={2} unit="mm" sep={sep} />
            <ReadoutField
              label="Adj. Mask Web"
              value={result.adjMaskWebMm}
              decimals={3}
              unit="mm"
              sep={sep}
              highlight={result.adjMaskWebMm < 0.10 ? 'amber' : 'default'}
            />
          </div>

          <div className="px-2.5 py-2 rounded bg-[#0b1119] border border-[rgba(146,165,185,0.16)] text-[10.5px] font-mono text-slate-300 space-y-1 mb-2.5">
            <div>
              <span className="text-slate-400">Solder Goals (J_T / J_H / J_S): </span>
              <span className="text-[#53d1cc]">
                {result.goals.jt.toFixed(2)} / {result.goals.jh.toFixed(2)} / {result.goals.js.toFixed(2)} mm
              </span>
            </div>
            <div>
              <span className="text-slate-400">Zero Orientation: </span>
              <span className="text-slate-100">{result.pin1Location}</span>
            </div>
            <div>
              <span className="text-slate-400">IPC-7351B Footprint Name: </span>
              <span className="text-[#f6c343] font-bold">{result.ipcName}</span>
            </div>
            {result.hasThermalPad && (
              <div>
                <span className="text-slate-400">Thermal Pad Paste: </span>
                <span className="text-[#53d1cc]">
                  {result.epWindowGrid}×{result.epWindowGrid} Window-Pane (~{result.epPasteCoveragePct}% cov) · Clear {formatNum(result.epClearanceToLeadsMm, 2, sep)} mm
                </span>
              </div>
            )}
          </div>

          <WarningList warnings={result.warnings} />
        </GroupBox>
      </div>
    </div>
  );
}

// ============================================================================
// EXT-14: IPC-2223E/F & IPC-6013E Flex & Rigid-Flex Calculator
// ============================================================================
export function ExtFlexRigidFlexTab({ inputs, result, programOpts, onChange }) {
  const sep = programOpts.decimalSeparator || '.';

  const handleTypeChange = (ft) => {
    const spec = FLEX_TYPES.find((t) => t.id === ft);
    onChange({
      flexType: ft,
      copperLayerCount: spec ? spec.defaultLayers : inputs.copperLayerCount,
    });
  };

  return (
    <div className="flex flex-col gap-3">
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-3">
        <GroupBox title="Flex / Rigid-Flex Stackup & Bend Geometry" className="xl:col-span-6">
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
            <SelectField
              label="IPC-6013E Construction Type"
              value={inputs.flexType}
              onChange={handleTypeChange}
              options={FLEX_TYPES}
              className="col-span-2 sm:col-span-3"
            />
            <SelectField
              label="Application Mode (IPC-2223E/F)"
              value={inputs.applicationMode}
              onChange={(v) => onChange('applicationMode', v)}
              options={FLEX_APPLICATION_MODES}
              className="col-span-2"
            />
            <SelectField
              label="IPC-6013E Class"
              value={inputs.ipcClass}
              onChange={(v) => onChange('ipcClass', v)}
              options={['Class 2', 'Class 3']}
            />
            <SelectField
              label="Copper Foil Ductility"
              value={inputs.copperFoilType}
              onChange={(v) => onChange('copperFoilType', v)}
              options={FLEX_COPPER_FOILS}
              className="col-span-2"
            />
            <NumField
              label="Flex Cu Layers"
              value={result.copperLayerCount}
              onChange={(v) => onChange('copperLayerCount', v)}
              min={1}
              max={8}
              step={1}
            />
            <SelectField
              label="Base Laminate Adhesive"
              value={inputs.adhesiveMode}
              onChange={(v) => onChange('adhesiveMode', v)}
              options={FLEX_ADHESIVE_MODES}
              className="col-span-2"
            />
            <NumField label="Copper Weight" value={inputs.copperWeightOz} onChange={(v) => onChange('copperWeightOz', v)} unit="oz" step={0.25} />
            <NumField label="Design Bend Radius (R)" value={inputs.bendRadiusMm} onChange={(v) => onChange('bendRadiusMm', v)} unit="mm" step={0.5} />
            <NumField label="Bend Angle (θ)" value={inputs.bendAngleDeg} onChange={(v) => onChange('bendAngleDeg', v)} unit="deg" step={15} />
            <NumField label="PI Core Thickness" value={inputs.polyimideCoreUm} onChange={(v) => onChange('polyimideCoreUm', v)} unit="µm" step={12.5} />
            <NumField label="Coverlay PI" value={inputs.coverlayPiUm} onChange={(v) => onChange('coverlayPiUm', v)} unit="µm" step={12.5} />
            <NumField label="Coverlay Adhesive" value={inputs.coverlayAdhUm} onChange={(v) => onChange('coverlayAdhUm', v)} unit="µm" step={5} />
            <NumField label="Via-to-Bend Keepout" value={inputs.viaToBendMm} onChange={(v) => onChange('viaToBendMm', v)} unit="mm" step={0.25} />
            <NumField label="PTH Wall Plating" value={inputs.pthWallPlatingUm} onChange={(v) => onChange('pthWallPlatingUm', v)} unit="µm" step={1} />
            <NumField label="Surface Cu Wrap" value={inputs.cuWrapUm} onChange={(v) => onChange('cuWrapUm', v)} unit="µm" step={1} />
            {inputs.flexType === 'Type 4' && (
              <NumField label="Rigid Thickness" value={inputs.rigidBoardThicknessMm} onChange={(v) => onChange('rigidBoardThicknessMm', v)} unit="mm" step={0.2} />
            )}
            {result.copperLayerCount >= 3 && (
              <ToggleSwitch
                label="Unbonded Air-Gap (Bookbinder)"
                checked={Boolean(inputs.unbondedAirGap)}
                onChange={(v) => onChange('unbondedAirGap', v)}
                className="col-span-2"
              />
            )}
            {inputs.flexType === 'Type 4' && (
              <ToggleSwitch
                label="Low-Tg Rigid (>1.5mm → 35µm PTH)"
                checked={Boolean(inputs.lowTgRigid)}
                onChange={(v) => onChange('lowTgRigid', v)}
                className="col-span-2"
              />
            )}
          </div>
        </GroupBox>

        <GroupBox title="IPC-2223E/F Strain & IPC-6013E Plating Audit" className="xl:col-span-6">
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 mb-2.5">
            <ReadoutField
              label="Total Flex Thickness"
              rawText={`${formatNum(result.totalFlexThicknessUm, 0, sep)} µm (${formatNum(result.totalFlexThicknessMils, 2, sep)} mil)`}
              highlight="emerald"
            />
            <ReadoutField
              label={`IPC-2223 Min Radius (${result.minRadiusMultiplier}×t)`}
              value={result.minBendRadiusMm}
              decimals={2}
              unit="mm"
              sep={sep}
              highlight={result.bendRadiusOk ? 'emerald' : 'red'}
            />
            <ReadoutField
              label="Actual Ratio (R / t)"
              rawText={`${formatNum(result.bendRatioActual, 1, sep)}×`}
              highlight={result.bendRadiusOk ? 'emerald' : 'red'}
            />
            <ReadoutField
              label="Cu Bending Strain (ε)"
              value={result.cuStrainPct}
              decimals={2}
              unit="%"
              sep={sep}
              highlight={result.strainOk ? 'emerald' : 'red'}
            />
            <ReadoutField
              label="Max Cu Strain Limit"
              value={result.maxCuStrainLimitPct}
              decimals={2}
              unit="%"
              sep={sep}
            />
            <ReadoutField
              label="Est. Flex Life (Cycles)"
              rawText={result.estFlexCycles >= 1e6 ? `${(result.estFlexCycles / 1e6).toFixed(1)}M+` : result.estFlexCycles.toLocaleString()}
              highlight="gold"
            />
            <ReadoutField label="Bend Arc Length" value={result.bendArcLengthMm} decimals={2} unit="mm" sep={sep} />
            <ReadoutField
              label="IPC-6013E PTH Min"
              rawText={result.minPthAvgUm > 0 ? `${result.minPthAvgUm} avg / ${result.minPthThinUm} µm` : 'N/A (Type 1)'}
              highlight={result.pthPlatingOk ? 'emerald' : 'red'}
            />
            <ReadoutField
              label="IPC-6013E Wrap Min"
              rawText={result.minWrapUm > 0 ? `≥ ${result.minWrapUm} µm` : 'N/A (Type 1)'}
              highlight={result.wrapPlatingOk ? 'emerald' : 'amber'}
            />
          </div>

          <div className="px-2.5 py-2 rounded bg-[#0b1119] border border-[rgba(146,165,185,0.16)] text-[10.5px] font-mono text-slate-300 mb-2">
            <div className="text-[#53d1cc] mb-1">{result.ipc6013eRule}</div>
            <ul className="list-disc pl-4 space-y-0.5 text-[10.5px] font-sans text-slate-300">
              {result.dfmChecklist.map((item, idx) => (
                <li key={idx}>{item}</li>
              ))}
            </ul>
          </div>

          <WarningList warnings={result.warnings} />
        </GroupBox>
      </div>
    </div>
  );
}

// ============================================================================
// EXT-15: IPC-4101/4103/4202 Laminates, IPC-6012F Cavities & IPC-TM-650 QA
// ============================================================================
export function ExtLaminateCavityQaTab({ inputs, result, globalOpts, programOpts, onChange }) {
  const sep = programOpts.decimalSeparator || '.';
  const units = globalOpts.units;
  const sUnit = smallLenUnit(units);
  const sub = result.activeSubtab || 'Laminates';

  return (
    <div className="flex flex-col gap-3">
      {/* Subtab Bar (Synced with 3D Scene!) */}
      <div className="flex flex-wrap items-center gap-1.5 px-2.5 py-2 rounded-lg bg-[#0b1119] border border-[rgba(146,165,185,0.18)]">
        {[
          { id: 'Laminates', label: 'IPC-4101 / 4103 / 4202 Laminates' },
          { id: 'Cavities', label: 'IPC-6012F §3.3.10 Embedded Cavities' },
          { id: 'QA & Coupons', label: 'IPC-TM-650 QA & IPC-2221 App. A Coupons' },
        ].map((t) => {
          const active = sub === t.id;
          return (
            <button
              key={t.id}
              type="button"
              onClick={() => onChange('activeSubtab', t.id)}
              className={`px-3 py-1 rounded-lg text-[11px] font-semibold border transition cursor-pointer ${
                active
                  ? 'bg-[#53d1cc]/18 border-[#53d1cc]/65 text-[#6edcd8]'
                  : 'bg-[#10161e] border-[rgba(146,165,185,0.2)] text-slate-300 hover:border-[#53d1cc]/50 hover:text-white'
              }`}
            >
              {t.label}
            </button>
          );
        })}
      </div>

      {/* SUBTAB 1: LAMINATE SELECTOR */}
      {sub === 'Laminates' && (
        <div className="grid grid-cols-1 xl:grid-cols-12 gap-3">
          <GroupBox title="Design Requirements & Reflow Z-CTE" className="xl:col-span-5">
            <div className="grid grid-cols-2 gap-2 mb-2.5">
              <NumField label="Target Max Freq" value={inputs.targetFreqGHz} onChange={(v) => onChange('targetFreqGHz', v)} unit="GHz" step={1} />
              <NumField label="Peak Reflow Temp" value={inputs.reflowTempC} onChange={(v) => onChange('reflowTempC', v)} unit="°C" step={5} />
              <NumField label="Minimum Tg" value={inputs.minTgC} onChange={(v) => onChange('minTgC', v)} unit="°C" step={10} />
              <NumField label="Max Loss Tangent (Df)" value={inputs.maxDf} onChange={(v) => onChange('maxDf', v)} step={0.002} />
              <NumField
                label="Board Thickness"
                value={Number(toDisplaySmallLen(inputs.boardThicknessMils, units).toFixed(2))}
                onChange={(v) => onChange('boardThicknessMils', fromDisplaySmallLen(v, units))}
                unit={sUnit}
              />
              <div className="flex flex-col justify-center gap-1">
                <ToggleSwitch label="Lead-Free (260°C)" checked={inputs.leadFreeRequired !== false} onChange={(v) => onChange('leadFreeRequired', v)} />
                <ToggleSwitch label="Halogen-Free" checked={Boolean(inputs.halogenFreeRequired)} onChange={(v) => onChange('halogenFreeRequired', v)} />
                <ToggleSwitch label="CAF-Resistant" checked={Boolean(inputs.cafResistantRequired ?? true)} onChange={(v) => onChange('cafResistantRequired', v)} />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-2 mb-2">
              <ReadoutField label="Selected Spec" rawText={result.selectedLaminate.standard} highlight="emerald" />
              <ReadoutField
                label="Z-Expansion (25→Reflow)"
                rawText={`${formatNum(result.selectedLaminate.zExpansionPct, 2, sep)}% (${formatNum(result.selectedLaminate.zExpansionUm, 0, sep)} µm)`}
                highlight={result.zExpansionRisk === 'HIGH' ? 'red' : result.zExpansionRisk === 'MODERATE' ? 'amber' : 'emerald'}
              />
              <ReadoutField label="Dk / Df" rawText={`${result.selectedLaminate.dk} / ${result.selectedLaminate.df}`} />
              <ReadoutField label="Tg / Td" rawText={`${result.selectedLaminate.tgC}°C / ${result.selectedLaminate.tdC}°C`} />
            </div>
            <p className="text-[11px] text-slate-300 leading-snug mb-2">{result.selectedLaminate.notes}</p>
            <WarningList warnings={result.warnings.filter((w) => w.code.includes('LAMINATE') || w.code.includes('CTE'))} />
          </GroupBox>

          <GroupBox title="IPC-4101 / 4103 / 4202 Material Matrix" badge={`${result.matchingCount} match`} className="xl:col-span-7">
            <div className="max-h-[300px] overflow-y-auto border border-[rgba(146,165,185,0.18)] rounded bg-[#0b1119]">
              <table className="w-full text-[11px] font-mono">
                <thead className="bg-[#10161e] text-slate-400 sticky top-0">
                  <tr>
                    <th className="text-left px-2 py-1.5 font-sans">IPC Slash Sheet</th>
                    <th className="text-left px-2 py-1.5 font-sans">Material</th>
                    <th className="text-right px-2 py-1.5">Tg</th>
                    <th className="text-right px-2 py-1.5">Dk</th>
                    <th className="text-right px-2 py-1.5">Df</th>
                    <th className="text-right px-2 py-1.5">ΔZ%</th>
                    <th className="text-center px-2 py-1.5">Fit</th>
                  </tr>
                </thead>
                <tbody>
                  {result.evaluatedLaminates.map((m) => {
                    const isSel = m.id === result.selectedLaminate.id;
                    return (
                      <tr
                        key={m.id}
                        onClick={() => onChange('selectedLaminateId', m.id)}
                        className={`border-t border-[rgba(146,165,185,0.14)] cursor-pointer transition ${
                          isSel ? 'bg-[#53d1cc]/15' : 'hover:bg-[#131c28]'
                        }`}
                      >
                        <td className="px-2 py-1 text-[#53d1cc] font-semibold whitespace-nowrap">{m.standard}</td>
                        <td className="px-2 py-1 font-sans text-slate-100">{m.commercial}</td>
                        <td className="px-2 py-1 text-right text-slate-200">{m.tgC}°</td>
                        <td className="px-2 py-1 text-right text-slate-200">{m.dk.toFixed(2)}</td>
                        <td className="px-2 py-1 text-right text-slate-200">{m.df.toFixed(4)}</td>
                        <td className="px-2 py-1 text-right text-slate-200">{m.zExpansionPct.toFixed(2)}%</td>
                        <td className="px-2 py-1 text-center">
                          <span className={m.matchAll ? 'text-[#4caf50] font-bold' : 'text-slate-500'}>
                            {m.matchAll ? 'PASS' : '—'}
                          </span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </GroupBox>
        </div>
      )}

      {/* SUBTAB 2: EMBEDDED CAVITIES (IPC-6012F §3.3.10) */}
      {sub === 'Cavities' && (
        <div className="grid grid-cols-1 xl:grid-cols-12 gap-3">
          <GroupBox title="IPC-6012F §3.3.10 Cavity Geometry" className="xl:col-span-6">
            <div className="grid grid-cols-2 gap-2.5">
              <SelectField
                label="Cavity Classification"
                value={inputs.cavityType}
                onChange={(v) => onChange('cavityType', v)}
                options={CAVITY_TYPES}
                className="col-span-2"
              />
              <SelectField
                label="Fabrication Process"
                value={inputs.cavityMethod}
                onChange={(v) => onChange('cavityMethod', v)}
                options={['Controlled-Depth Milling', 'Pre-Routed + Lamination']}
                className="col-span-2"
              />
              <NumField
                label="Board Thickness"
                value={Number(toDisplaySmallLen(inputs.boardThicknessMils, units).toFixed(2))}
                onChange={(v) => onChange('boardThicknessMils', fromDisplaySmallLen(v, units))}
                unit={sUnit}
              />
              <NumField
                label="Cavity Depth"
                value={Number(toDisplaySmallLen(inputs.cavityDepthMils, units).toFixed(2))}
                onChange={(v) => onChange('cavityDepthMils', fromDisplaySmallLen(v, units))}
                unit={sUnit}
              />
              <NumField
                label="Cavity Length"
                value={Number(toDisplaySmallLen(inputs.cavityLengthMils, units).toFixed(1))}
                onChange={(v) => onChange('cavityLengthMils', fromDisplaySmallLen(v, units))}
                unit={sUnit}
              />
              <NumField
                label="Cavity Width"
                value={Number(toDisplaySmallLen(inputs.cavityWidthMils, units).toFixed(1))}
                onChange={(v) => onChange('cavityWidthMils', fromDisplaySmallLen(v, units))}
                unit={sUnit}
              />
              <NumField
                label="Corner Milling Radius"
                value={Number(toDisplaySmallLen(inputs.cornerRadiusMils, units).toFixed(2))}
                onChange={(v) => onChange('cornerRadiusMils', fromDisplaySmallLen(v, units))}
                unit={sUnit}
              />
              <NumField
                label="Trace Keepout (≥20 mil)"
                value={Number(toDisplaySmallLen(inputs.traceKeepoutMils, units).toFixed(2))}
                onChange={(v) => onChange('traceKeepoutMils', fromDisplaySmallLen(v, units))}
                unit={sUnit}
              />
              <NumField
                label="PTH Keepout (≥30 mil)"
                value={Number(toDisplaySmallLen(inputs.pthKeepoutMils, units).toFixed(2))}
                onChange={(v) => onChange('pthKeepoutMils', fromDisplaySmallLen(v, units))}
                unit={sUnit}
                className="col-span-2"
              />
            </div>
          </GroupBox>

          <GroupBox title="IPC-6012F §3.3.10 Cavity DFM Audit" className="xl:col-span-6">
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 mb-2.5">
              <ReadoutField label="Depth Tolerance" rawText={`±${formatNum(toDisplaySmallLen(result.depthTolMils, units), 2, sep)} ${sUnit}`} highlight="emerald" />
              <ReadoutField
                label="Remaining Floor"
                value={toDisplaySmallLen(result.remainingFloorMils, units)}
                decimals={2}
                unit={sUnit}
                sep={sep}
                highlight={result.remainingFloorMils < 15 ? 'red' : 'emerald'}
              />
              <ReadoutField label="Cavity Aspect Ratio" rawText={`${formatNum(result.cavityAspectRatio, 2, sep)}:1`} />
            </div>

            <div className="border border-[rgba(146,165,185,0.16)] rounded-lg bg-[#0b1119] divide-y divide-[rgba(146,165,185,0.12)]">
              {result.cavityChecks.map((c) => {
                const badgeCls =
                  c.status === 'FAIL'
                    ? 'bg-[#f44336]/15 text-[#f44336] border-[#f44336]/45'
                    : c.status === 'WARN'
                    ? 'bg-[#ff9800]/15 text-[#f6c343] border-[#ff9800]/45'
                    : 'bg-[#4caf50]/15 text-[#4caf50] border-[#4caf50]/45';
                return (
                  <div key={c.id} className="px-3 py-2">
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span className={`px-1.5 py-0.5 rounded border font-mono text-[9.5px] font-bold ${badgeCls}`}>{c.status}</span>
                        <span className="text-[11.5px] font-semibold text-slate-100">{c.name}</span>
                      </div>
                      <span className="font-mono text-[10.5px] text-[#53d1cc]">
                        {formatNum(c.actualMils, 1, sep)} / ≥{c.limitMils} mil
                      </span>
                    </div>
                    <div className="text-[10.5px] text-slate-400 mt-1">{c.note}</div>
                  </div>
                );
              })}
            </div>
          </GroupBox>
        </div>
      )}

      {/* SUBTAB 3: IPC-TM-650 QA & IPC-2221 APPENDIX A COUPONS */}
      {sub === 'QA & Coupons' && (
        <div className="grid grid-cols-1 xl:grid-cols-12 gap-3">
          <GroupBox title="IPC-TM-650 Acceptance Calculator" className="xl:col-span-5">
            <div className="grid grid-cols-2 gap-2 mb-2.5">
              <SelectField
                label="IPC-6012F Class"
                value={inputs.ipcClass}
                onChange={(v) => onChange('ipcClass', v)}
                options={['Class 2', 'Class 3']}
                className="col-span-2"
              />
              <NumField label="IST R0 (2.6.26A)" value={inputs.istR0Ohms} onChange={(v) => onChange('istR0Ohms', v)} unit="Ω" step={0.05} />
              <NumField label="IST R_final" value={inputs.istRFinalOhms} onChange={(v) => onChange('istRFinalOhms', v)} unit="Ω" step={0.02} />
              <NumField label="Reflow R0 (2.6.27B)" value={inputs.reflowR0Ohms} onChange={(v) => onChange('reflowR0Ohms', v)} unit="Ω" step={0.05} />
              <NumField label="Reflow R_final (6×)" value={inputs.reflowRFinalOhms} onChange={(v) => onChange('reflowRFinalOhms', v)} unit="Ω" step={0.01} />
              <NumField label="TDR Target Z0 (2.5.5.7A)" value={inputs.tdrTargetOhm} onChange={(v) => onChange('tdrTargetOhm', v)} unit="Ω" step={5} />
              <NumField label="TDR Measured Z0" value={inputs.tdrMeasuredOhm} onChange={(v) => onChange('tdrMeasuredOhm', v)} unit="Ω" step={0.5} />
              <ToggleSwitch label="Impedance Control" checked={inputs.hasImpedanceControl !== false} onChange={(v) => onChange('hasImpedanceControl', v)} />
              <ToggleSwitch label="High-Speed Loss (VNA)" checked={Boolean(inputs.hasHighSpeedLoss ?? true)} onChange={(v) => onChange('hasHighSpeedLoss', v)} />
              <ToggleSwitch label="HDI Microvias" checked={Boolean(inputs.hasHdiMicrovia)} onChange={(v) => onChange('hasHdiMicrovia', v)} className="col-span-2" />
            </div>

            <div className="grid grid-cols-3 gap-2">
              <ReadoutField
                label="IST ΔR (≤10%)"
                rawText={`${result.istDeltaRPct >= 0 ? '+' : ''}${formatNum(result.istDeltaRPct, 2, sep)}%`}
                highlight={result.istPass ? 'emerald' : 'red'}
              />
              <ReadoutField
                label="Reflow ΔR (<5%)"
                rawText={`${result.reflowDeltaRPct >= 0 ? '+' : ''}${formatNum(result.reflowDeltaRPct, 2, sep)}%`}
                highlight={result.reflowPass ? 'emerald' : 'red'}
              />
              <ReadoutField
                label={`TDR (±${result.tdrLimitPct}%)`}
                rawText={`${result.tdrErrorPct >= 0 ? '+' : ''}${formatNum(result.tdrErrorPct, 2, sep)}%`}
                highlight={result.tdrPass ? 'emerald' : 'red'}
              />
            </div>
          </GroupBox>

          <GroupBox title="Official IPC-TM-650 Methods & IPC-2221 App. A Coupons" className="xl:col-span-7">
            <div className="mb-2.5 border border-[rgba(146,165,185,0.18)] rounded bg-[#0b1119] overflow-hidden">
              <table className="w-full text-[10.5px]">
                <thead className="bg-[#10161e] text-slate-400">
                  <tr>
                    <th className="text-left px-2 py-1">Coupon</th>
                    <th className="text-left px-2 py-1">Test Purpose</th>
                    <th className="text-left px-2 py-1">Method</th>
                    <th className="text-center px-2 py-1">Req</th>
                  </tr>
                </thead>
                <tbody>
                  {result.requiredCoupons.map((c) => (
                    <tr key={c.coupon} className="border-t border-[rgba(146,165,185,0.12)]">
                      <td className="px-2 py-1 font-mono font-semibold text-[#53d1cc] whitespace-nowrap">{c.coupon}</td>
                      <td className="px-2 py-1 text-slate-200">{c.purpose}</td>
                      <td className="px-2 py-1 font-mono text-slate-400 whitespace-nowrap">{c.standard}</td>
                      <td className="px-2 py-1 text-center font-mono">
                        <span className={c.mandatory ? 'text-[#4caf50] font-bold' : 'text-slate-500'}>
                          {c.mandatory ? 'REQ' : 'OPT'}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="max-h-[155px] overflow-y-auto border border-[rgba(146,165,185,0.16)] rounded bg-[#0b1119] divide-y divide-[rgba(146,165,185,0.12)]">
              {result.methods.map((m) => (
                <div key={m.code} className="px-2.5 py-1.5 text-[10.5px]">
                  <div className="flex flex-wrap items-center justify-between gap-1">
                    <span className="font-mono font-bold text-[#f6c343]">{m.code}</span>
                    <span className="font-mono text-[#53d1cc]">{m.coupon}</span>
                  </div>
                  <div className="text-slate-100 font-medium">{m.name}</div>
                  <div className="text-slate-400">{m.conditions} · <span className="text-emerald-300">{m.passCriteria}</span></div>
                </div>
              ))}
            </div>
          </GroupBox>
        </div>
      )}
    </div>
  );
}
