// ============================================================================
// EXT-12 Tab: 2D Quasi-Static Finite-Volume Laplace EM Field Solver (v9.0)
// Styled 100% with SMTInsider FieldWidgets + Ansys Q2D-style Equipotential
// Contours & |E(x,y)| Electric Field Cross-Section Heatmap.
// ============================================================================
import React, { useState } from 'react';
import {
  GroupBox,
  NumField,
  SelectField,
  ReadoutField,
} from '../FieldWidgets.jsx';
import { FIELD_SOLVER_TOPOLOGIES } from '../../engine/calculators/ext_field_solver_2d.js';

function heatCssColor(norm) {
  const t = Math.max(0, Math.min(1, norm));
  let r, g, b;
  if (t < 0.33) {
    const u = t / 0.33;
    r = Math.round((0.06 + 0.08 * u) * 255);
    g = Math.round((0.12 + 0.56 * u) * 255);
    b = Math.round((0.30 + 0.56 * u) * 255);
  } else if (t < 0.66) {
    const u = (t - 0.33) / 0.33;
    r = Math.round((0.14 + 0.82 * u) * 255);
    g = Math.round((0.68 + 0.08 * u) * 255);
    b = Math.round((0.86 - 0.66 * u) * 255);
  } else {
    const u = (t - 0.66) / 0.34;
    r = Math.round((0.96 + 0.04 * u) * 255);
    g = Math.round((0.76 - 0.56 * u) * 255);
    b = Math.round((0.20 - 0.08 * u) * 255);
  }
  return `rgb(${r},${g},${b})`;
}

function voltageCssColor(v) {
  // Diverging colormap for Even/Odd voltage V in [-1, +1]
  const t = Math.max(-1, Math.min(1, v));
  if (t >= 0) {
    const r = Math.round(16 + t * 230);
    const g = Math.round(28 + t * 145);
    const b = Math.round(48 + (1 - t) * 40);
    return `rgb(${r},${g},${b})`;
  }
  const u = -t;
  const r = Math.round(16 + (1 - u) * 20);
  const g = Math.round(28 + u * 165);
  const b = Math.round(52 + u * 195);
  return `rgb(${r},${g},${b})`;
}

export default function FieldSolver2dTab({ inputs, onChange, result }) {
  const [plotMode, setPlotMode] = useState('efield'); // 'efield' | 'voltage'
  const setVal = (key) => (val) => onChange(key, val);

  const rows = result.fieldMap || [];
  const mapH = rows.length;
  const mapW = mapH > 0 ? rows[0].length : 0;
  const peakE = Math.max(1e-4, result.peakEFieldVPerMil || 0.2);

  return (
    <div className="flex-1 flex flex-col gap-3">
      <div
        className={`rounded-lg border px-3 py-2 flex items-center gap-2 text-[11.5px] font-mono ${
          result.status === 'warn'
            ? 'bg-[#f6c343]/14 border-[#f6c343]/45 text-[#fde68a]'
            : 'bg-[#4caf50]/14 border-[#4caf50]/45 text-[#86efac]'
        }`}
      >
        <span
          className={`w-2 h-2 rounded-full shrink-0 ${
            result.status === 'warn' ? 'bg-[#f6c343]' : 'bg-[#4caf50]'
          }`}
        />
        <span className="font-semibold">{result.statusText}</span>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-3 items-stretch">
        {/* LEFT COLUMN: Geometry & Dielectric Setup */}
        <div className="xl:col-span-5 flex flex-col">
          <GroupBox title="2D Cross-Section Geometry" badge="∇·(ε∇V) = 0" className="h-full">
            <div className="grid grid-cols-2 gap-2.5">
              <SelectField
                label="Cross-Section Topology"
                value={inputs.topology}
                onChange={setVal('topology')}
                options={FIELD_SOLVER_TOPOLOGIES.map((top) => ({ value: top, label: top }))}
                className="col-span-2"
              />
              <SelectField
                label="Transmission Mode"
                value={inputs.pairMode}
                onChange={setVal('pairMode')}
                options={[
                  { value: 'Single-Ended', label: 'Single-Ended (Z0)' },
                  { value: 'Differential Pair', label: 'Differential Pair (Even / Odd / Z_diff)' },
                ]}
                className="col-span-2"
              />
              <NumField
                label="Bottom Width (W_bot)"
                value={inputs.widthMils}
                onChange={setVal('widthMils')}
                unit="mil"
                min={1.5}
                max={80}
                step={0.5}
              />
              <NumField
                label="Copper Thickness (T)"
                value={inputs.copperThickMils}
                onChange={setVal('copperThickMils')}
                unit="mil"
                min={0.35}
                max={6.0}
                step={0.1}
              />
              {inputs.pairMode === 'Differential Pair' && (
                <NumField
                  label="Diff Pair Edge Gap (S)"
                  value={inputs.spacingMils}
                  onChange={setVal('spacingMils')}
                  unit="mil"
                  min={1.5}
                  max={60}
                  step={0.5}
                />
              )}
              <NumField
                label="Etch Sidewall Angle"
                value={inputs.etchAngleDeg}
                onChange={setVal('etchAngleDeg')}
                unit="deg"
                hint="90°=rect"
                min={55}
                max={90}
                step={1}
              />
              <NumField
                label="Substrate H1"
                value={inputs.h1Mils}
                onChange={setVal('h1Mils')}
                unit="mil"
                min={2}
                max={60}
                step={0.5}
              />
              <NumField
                label="Substrate Dk1 (εr1)"
                value={inputs.er1}
                onChange={setVal('er1')}
                min={1.5}
                max={12}
                step={0.05}
              />
              {inputs.topology === 'Inhomogeneous Stripline' && (
                <>
                  <NumField
                    label="Upper Prepreg H2"
                    value={inputs.h2Mils}
                    onChange={setVal('h2Mils')}
                    unit="mil"
                    min={2}
                    max={60}
                    step={0.5}
                  />
                  <NumField
                    label="Upper Prepreg Dk2"
                    value={inputs.er2}
                    onChange={setVal('er2')}
                    min={1.5}
                    max={12}
                    step={0.05}
                  />
                </>
              )}
              {(inputs.topology === 'Coated Microstrip' ||
                inputs.topology === 'Coplanar Waveguide (CBCPW)') && (
                <>
                  <NumField
                    label="Solder Mask (t_sm)"
                    value={inputs.solderMaskMils}
                    onChange={setVal('solderMaskMils')}
                    unit="mil"
                    min={0}
                    max={4.0}
                    step={0.1}
                  />
                  <NumField
                    label="Solder Mask Dk_sm"
                    value={inputs.erSolderMask}
                    onChange={setVal('erSolderMask')}
                    min={2.0}
                    max={6.0}
                    step={0.1}
                  />
                </>
              )}
              {inputs.topology === 'Coplanar Waveguide (CBCPW)' && (
                <NumField
                  label="Coplanar GND Gap (G)"
                  value={inputs.cpwGapMils}
                  onChange={setVal('cpwGapMils')}
                  unit="mil"
                  min={2}
                  max={50}
                  step={0.5}
                  className="col-span-2"
                />
              )}
              <SelectField
                label="Finite-Volume Mesh Quality"
                value={inputs.gridQuality}
                onChange={setVal('gridQuality')}
                options={[
                  { value: 'Fast (72×44)', label: 'Fast (72×44 · 3.1k cells)' },
                  { value: 'Standard (96×56)', label: 'Standard (96×56 · 5.4k cells)' },
                  { value: 'High (120×68)', label: 'High (120×68 · 8.1k cells)' },
                ]}
                className="col-span-2"
              />
            </div>
          </GroupBox>
        </div>

        {/* RIGHT COLUMN: Solved RLGC + Solver Notes (Height-Matched to Left Column) */}
        <div className="xl:col-span-7 flex flex-col">
          <GroupBox title="Solved Impedance & RLGC Matrix" badge={`${result.totalIterations} SOR iters`} className="h-full flex flex-col">
            <div className="grid grid-cols-3 gap-2">
              <ReadoutField
                label={result.isDiff ? 'Solved Z_diff' : 'Solved Z0 (2D PDE)'}
                value={`${(result.isDiff ? result.zDiffOhm : result.z0Ohm).toFixed(2)} Ω`}
                highlight="teal"
                hint={
                  result.isDiff
                    ? `Odd ${result.zOddOhm.toFixed(1)} / Even ${result.zEvenOhm.toFixed(1)}`
                    : `Δ Analyt ${result.deltaVsAnalyticalOhm >= 0 ? '+' : ''}${result.deltaVsAnalyticalOhm.toFixed(2)} Ω`
                }
              />
              <ReadoutField
                label="Effective Dk (ε_eff)"
                value={result.erEff.toFixed(3)}
                highlight="emerald"
                hint={`${result.tpdPsPerIn.toFixed(1)} ps/in`}
              />
              <ReadoutField
                label="RLGC Capacitance C"
                value={`${result.cPfPerM.toFixed(1)} pF/m`}
                hint={`L = ${result.lNhPerM.toFixed(0)} nH/m`}
              />
              <ReadoutField
                label="Trapezoid W_bot / W_top"
                value={`${result.widthMils.toFixed(1)} / ${result.wTopMils.toFixed(1)}`}
                unit="mil"
              />
              <ReadoutField
                label="Peak |E(x,y)| Field"
                value={result.peakEFieldVPerMil.toFixed(3)}
                unit="V/mil"
                highlight="amber"
              />
              <ReadoutField
                label={result.isDiff ? 'Coupling k_C / k_L' : 'Mesh Resolution'}
                value={
                  result.isDiff
                    ? `${(result.kC * 100).toFixed(1)}% / ${(result.kL * 100).toFixed(1)}%`
                    : `${result.gridNx} × ${result.gridNy}`
                }
              />
            </div>

            {result.notes?.length > 0 && (
              <div className="mt-auto pt-2.5 border-t border-[rgba(146,165,185,0.14)] flex flex-col gap-1.5">
                {result.notes.map((n, i) => (
                  <div
                    key={i}
                    className="bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded-md px-2.5 py-1.5 text-[11px] text-[#cbd5e1] leading-snug"
                  >
                    {n}
                  </div>
                ))}
              </div>
            )}
          </GroupBox>
        </div>
      </div>

      {/* FULL-WIDTH BOTTOM 2D FIELD MAP (Zero-Void Flex Stretch) */}
      <GroupBox
        title={
          plotMode === 'efield'
            ? '2D Cross-Section Electric Field |E(x,y)| Heatmap'
            : '2D Equipotential Voltage Field V(x,y) Map'
        }
        badge={`${result.gridNx}×${result.gridNy} FVM`}
        className="flex-1 min-h-[245px] flex flex-col"
        headerRight={
          <div className="flex items-center gap-1 bg-[#080d14] p-0.5 rounded-md border border-[rgba(146,165,185,0.2)]">
            {[
              ['efield', '|E(x,y)| Field'],
              ['voltage', 'Potential V(x,y)'],
            ].map(([id, lbl]) => (
              <button
                key={id}
                type="button"
                onClick={() => setPlotMode(id)}
                className={`px-2 py-0.5 rounded text-[10px] font-mono transition cursor-pointer ${
                  plotMode === id
                    ? 'bg-[#53d1cc]/20 text-[#6edcd8] font-bold'
                    : 'text-[#94a3b8] hover:text-white'
                }`}
              >
                {lbl}
              </button>
            ))}
          </div>
        }
      >
        <div className="flex-1 min-h-[185px] bg-[#080d14] rounded-lg border border-[rgba(146,165,185,0.2)] p-2 flex flex-col">
          <div className="relative flex-1 min-h-[155px] w-full">
            <svg
              viewBox={`0 0 ${mapW} ${mapH}`}
              className="absolute inset-0 w-full h-full block rounded"
              preserveAspectRatio="none"
            >
              {rows.map((rowArr, j) => {
                const svgY = mapH - 1 - j;
                return rowArr.map((cell, i) => {
                  let fill;
                  if (cell.t === 2) fill = '#f59e0b';
                  else if (cell.t === 3) fill = '#38bdf8';
                  else if (cell.t === 1) fill = '#b87333';
                  else if (plotMode === 'voltage') {
                    const av = Math.abs(cell.v);
                    const onContour =
                      Math.abs(av - 0.2) < 0.022 ||
                      Math.abs(av - 0.4) < 0.022 ||
                      Math.abs(av - 0.6) < 0.022 ||
                      Math.abs(av - 0.8) < 0.022;
                    fill = onContour ? 'rgba(255,255,255,0.72)' : voltageCssColor(cell.v);
                  } else {
                    fill = heatCssColor(Math.pow(Math.min(1, cell.e / (peakE * 0.85)), 0.55));
                  }
                  return <rect key={`${j}-${i}`} x={i} y={svgY} width="1.05" height="1.05" fill={fill} />;
                });
              })}
            </svg>
          </div>
          <div className="shrink-0 flex flex-wrap items-center justify-between gap-2 text-[10px] font-mono text-[#94a3b8] mt-1.5">
            <span>{plotMode === 'efield' ? '0 V/mil (Low E)' : '−1.0 V (Sig B)'}</span>
            <span>■ Gold/Cyan = Signal Trace · Brown = GND Plane</span>
            <span className="text-[#ddbb83]">
              {plotMode === 'efield' ? `Peak ${peakE.toFixed(3)} V/mil` : '+1.0 V (Sig A) · White = Equipotentials'}
            </span>
          </div>
        </div>
      </GroupBox>
    </div>
  );
}
