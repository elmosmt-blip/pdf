// ============================================================================
// EXT-12: 2D Quasi-Static Laplace EM Field Solver Tab (v9.0 -> Pro EDA Overhaul)
// Visual grammar: Polar Si9000e / Ansys Q2D Extractor / Simbeor SFS
// - 100% SMTInsider FieldWidgets.jsx primitives (zero truncation, zero voids)
// - Smooth Bilinear <canvas> Field Renderer + Crisp CAD Vector SVG Overlay:
//     • Mode 1: |E(x,y)| Plasma Heatmap + Sampled E = -∇V Flux Vector Arrows
//     • Mode 2: Potential V(x,y) + White Equipotential Contour Lines
//     • Mode 3: Dielectric εr(x,y) Stackup Cross-Section w/ Material Callouts
//   + Exact Trapezoidal Copper Trace Outlines, Solder Mask & Vertical Colorbar!
// ============================================================================
import React, { useEffect, useRef, useState } from 'react';
import {
  GroupBox,
  NumField,
  SelectField,
  ReadoutField,
} from '../FieldWidgets.jsx';
import { FIELD_SOLVER_TOPOLOGIES } from '../../engine/calculators/ext_field_solver_2d.js';

function plasmaRgb(norm) {
  const t = Math.max(0, Math.min(1, norm));
  if (t < 0.28) {
    const u = t / 0.28;
    return [Math.round(10 + 18 * u), Math.round(18 + 68 * u), Math.round(46 + 128 * u)];
  }
  if (t < 0.58) {
    const u = (t - 0.28) / 0.30;
    return [Math.round(28 + 184 * u), Math.round(86 + 110 * u), Math.round(174 - 110 * u)];
  }
  if (t < 0.82) {
    const u = (t - 0.58) / 0.24;
    return [Math.round(212 + 40 * u), Math.round(196 - 88 * u), Math.round(64 - 38 * u)];
  }
  const u = (t - 0.82) / 0.18;
  return [255, Math.round(108 - 70 * u), Math.round(26 + 34 * u)];
}

function voltageRgb(v) {
  const t = Math.max(-1, Math.min(1, v));
  if (t >= 0) {
    const u = t;
    return [Math.round(18 + 232 * u), Math.round(28 + 146 * u * (1 - 0.45 * u)), Math.round(52 - 22 * u)];
  }
  const u = -t;
  return [Math.round(18 + 26 * u), Math.round(28 + 158 * u), Math.round(52 + 195 * u)];
}

function dielectricRgb(er, isMask) {
  if (isMask) return [22, 138, 96];
  if (er <= 1.05) return [12, 20, 34];
  const u = Math.max(0, Math.min(1, (er - 2.0) / 8.0));
  return [Math.round(24 + 34 * u), Math.round(68 + 46 * (1 - u)), Math.round(56 + 74 * u)];
}

function FieldCrossSectionCanvas({ result, plotMode }) {
  const canvasRef = useRef(null);
  const rows = result.fieldMap || [];
  const mapH = rows.length || 1;
  const mapW = rows[0]?.length || 1;
  const peakE = Math.max(1e-4, result.peakEFieldVPerMil || 0.2);

  // Paint crisp smooth pixel buffer into offscreen canvas & upscale with bilinear smoothing
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || mapW < 2 || mapH < 2) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const off = document.createElement('canvas');
    off.width = mapW;
    off.height = mapH;
    const octx = off.getContext('2d');
    const img = octx.createImageData(mapW, mapH);
    const data = img.data;

    for (let j = 0; j < mapH; j++) {
      const py = mapH - 1 - j;
      const rowArr = rows[j];
      for (let i = 0; i < mapW; i++) {
        const cell = rowArr[i];
        let rgb;
        if (cell.t === 2) rgb = [245, 166, 35]; // Signal A copper gold
        else if (cell.t === 3) rgb = [56, 189, 248]; // Signal B diff cyan
        else if (cell.t === 1) rgb = [184, 115, 51]; // GND copper plane
        else if (plotMode === 'voltage') {
          const av = Math.abs(cell.v);
          const onContour =
            Math.abs(av - 0.15) < 0.018 ||
            Math.abs(av - 0.30) < 0.018 ||
            Math.abs(av - 0.45) < 0.018 ||
            Math.abs(av - 0.60) < 0.018 ||
            Math.abs(av - 0.75) < 0.018 ||
            Math.abs(av - 0.90) < 0.018;
          rgb = onContour ? [240, 248, 255] : voltageRgb(cell.v);
        } else if (plotMode === 'dielectric') {
          const isMaskCell =
            result.hasMask &&
            Math.abs((cell.er || 1) - (result.erSolderMask || 3.5)) < 0.08 &&
            Math.abs((cell.er || 1) - (result.er1 || 4.2)) > 0.08;
          rgb = dielectricRgb(cell.er || 1, isMaskCell);
        } else {
          rgb = plasmaRgb(Math.pow(Math.min(1, cell.e / (peakE * 0.85)), 0.56));
        }
        const idx = (py * mapW + i) * 4;
        data[idx] = rgb[0];
        data[idx + 1] = rgb[1];
        data[idx + 2] = rgb[2];
        data[idx + 3] = 255;
      }
    }
    octx.putImageData(img, 0, 0);

    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = 'high';
    ctx.drawImage(off, 0, 0, canvas.width, canvas.height);
  }, [rows, mapW, mapH, plotMode, peakE, result.hasMask, result.erSolderMask, result.er1]);

  // Sample E = -∇V flux vector arrows directly from the solved 2D potential field!
  const vectors = [];
  if (plotMode === 'efield' && mapW >= 8 && mapH >= 8) {
    const stepX = Math.max(3, Math.round(mapW / 18));
    const stepY = Math.max(2, Math.round(mapH / 10));
    for (let j = 2; j < mapH - 2; j += stepY) {
      for (let i = 2; i < mapW - 2; i += stepX) {
        const c = rows[j]?.[i];
        if (!c || c.t !== 0) continue; // dielectric / air only
        const ex = -((rows[j]?.[i + 1]?.v ?? c.v) - (rows[j]?.[i - 1]?.v ?? c.v));
        const ey = -((rows[j + 1]?.[i]?.v ?? c.v) - (rows[j - 1]?.[i]?.v ?? c.v));
        const mag = Math.hypot(ex, ey);
        if (mag < 0.014) continue;
        const ux = ex / mag;
        const uy = -ey / mag; // flip Y for SVG coords
        const len = Math.min(13, 5.5 + Math.min(1, c.e / (peakE * 0.7)) * 7.5);
        const cx = ((i + 0.5) / mapW) * 440;
        const cy = ((mapH - 0.5 - j) / mapH) * 190;
        vectors.push({
          key: `${j}-${i}`,
          x1: cx - ux * len * 0.45,
          y1: cy - uy * len * 0.45,
          x2: cx + ux * len * 0.55,
          y2: cy + uy * len * 0.55,
          alpha: Math.min(0.88, 0.32 + (c.e / (peakE * 0.75)) * 0.56),
        });
      }
    }
  }

  // Locate horizontal dielectric interface row (where H1 meets air / mask / H2) for crisp CAD line
  let h1SvgY = 128;
  for (let j = 1; j < mapH - 1; j++) {
    const hasSig = rows[j]?.some((c) => c.t === 2 || c.t === 3);
    if (hasSig) {
      h1SvgY = ((mapH - j) / mapH) * 190;
      break;
    }
  }

  const gradId = `q2d-cbar-${plotMode}`;

  return (
    <div className="flex-1 min-h-[195px] bg-[#070c13] rounded-lg border border-[rgba(146,165,185,0.22)] p-2 flex flex-col gap-1.5">
      <div className="flex-1 min-h-[160px] flex items-stretch gap-2">
        {/* Main Smooth Field Canvas + Vector CAD Overlay */}
        <div className="relative flex-1 min-w-0 rounded overflow-hidden border border-[rgba(146,165,185,0.18)] bg-[#0a1220]">
          <canvas
            ref={canvasRef}
            width={560}
            height={240}
            className="absolute inset-0 w-full h-full block"
          />
          <svg
            viewBox="0 0 440 190"
            preserveAspectRatio="none"
            className="absolute inset-0 w-full h-full pointer-events-none"
          >
            <defs>
              <marker id="e-vec-head" viewBox="0 0 6 6" refX="4.5" refY="3" markerWidth="4.2" markerHeight="4.2" orient="auto">
                <path d="M0,0.8 L5.5,3 L0,5.2 Z" fill="rgba(255,255,255,0.88)" />
              </marker>
            </defs>

            {/* Dashed Dielectric Boundary Line (H1 Top Interface) */}
            <line
              x1="0"
              y1={h1SvgY}
              x2="440"
              y2={h1SvgY}
              stroke="rgba(221,187,131,0.58)"
              strokeWidth="0.9"
              strokeDasharray="5 3"
            />

            {/* E = -∇V Flux Vector Arrows */}
            {vectors.map((v) => (
              <line
                key={v.key}
                x1={v.x1.toFixed(1)}
                y1={v.y1.toFixed(1)}
                x2={v.x2.toFixed(1)}
                y2={v.y2.toFixed(1)}
                stroke={`rgba(255,255,255,${v.alpha.toFixed(2)})`}
                strokeWidth="0.95"
                markerEnd="url(#e-vec-head)"
              />
            ))}

            {/* Inline Engineering Material & Dimension Badges */}
            <g fontFamily="ui-monospace, monospace" fontSize="8.5" fontWeight="600">
              <rect x="6" y="6" width="112" height="16" rx="3" fill="rgba(7,11,18,0.78)" stroke="rgba(148,163,184,0.28)" strokeWidth="0.6" />
              <text x="11" y="17" fill="#cbd5e1">
                {result.isStripline
                  ? `Upper Prepreg εr2=${result.er2}`
                  : result.hasMask
                  ? `Air εr=1.0 · Mask εr=${result.erSolderMask}`
                  : 'Free Air (εr = 1.00)'}
              </text>

              <rect x="6" y={Math.min(164, h1SvgY + 6)} width="126" height="16" rx="3" fill="rgba(7,11,18,0.78)" stroke="rgba(221,187,131,0.35)" strokeWidth="0.6" />
              <text x="11" y={Math.min(175, h1SvgY + 17)} fill="#ddbb83">
                Core H1={result.h1Mils} mil · εr1={result.er1}
              </text>

              <rect x="304" y="6" width="130" height="16" rx="3" fill="rgba(7,11,18,0.78)" stroke="rgba(83,209,204,0.38)" strokeWidth="0.6" />
              <text x="310" y="17" fill="#6edcd8">
                W={result.widthMils}→{result.wTopMils.toFixed(1)} mil ({result.etchAngleDeg}°)
              </text>

              <rect x="334" y="168" width="100" height="15" rx="3" fill="rgba(7,11,18,0.82)" stroke="rgba(184,115,51,0.5)" strokeWidth="0.6" />
              <text x="340" y="178.5" fill="#f59e0b">
                GND Plane (0.0 V)
              </text>
            </g>
          </svg>
        </div>

        {/* Scientific Vertical Colorbar Scale (Ansys Q2D / CST Standard) */}
        <div className="w-[54px] shrink-0 flex flex-col items-center justify-between py-0.5 text-[8.5px] font-mono text-[#94a3b8]">
          <span className="text-[#fca5a5] font-bold">
            {plotMode === 'efield'
              ? `${peakE.toFixed(2)}`
              : plotMode === 'voltage'
              ? '+1.0V'
              : `εr ${Math.max(result.er1, result.er2 || 1).toFixed(1)}`}
          </span>
          <svg viewBox="0 0 18 120" className="w-4 flex-1 my-1 rounded overflow-hidden border border-[rgba(146,165,185,0.28)]">
            <defs>
              <linearGradient id={gradId} x1="0" y1="0" x2="0" y2="1">
                {plotMode === 'voltage' ? (
                  <>
                    <stop offset="0%" stopColor="#fa9e1e" />
                    <stop offset="50%" stopColor="#121c34" />
                    <stop offset="100%" stopColor="#2cbaf7" />
                  </>
                ) : plotMode === 'dielectric' ? (
                  <>
                    <stop offset="0%" stopColor="#3a7284" />
                    <stop offset="50%" stopColor="#168a60" />
                    <stop offset="100%" stopColor="#0c1422" />
                  </>
                ) : (
                  <>
                    <stop offset="0%" stopColor="#ff263c" />
                    <stop offset="28%" stopColor="#fb851a" />
                    <stop offset="58%" stopColor="#d4c440" />
                    <stop offset="80%" stopColor="#1c56ae" />
                    <stop offset="100%" stopColor="#0a122e" />
                  </>
                )}
              </linearGradient>
            </defs>
            <rect x="0" y="0" width="18" height="120" fill={`url(#${gradId})`} />
          </svg>
          <span className="text-[#6edcd8]">
            {plotMode === 'efield' ? '0 V/m' : plotMode === 'voltage' ? (result.isDiff ? '−1.0V' : '0.0V') : 'εr 1.0'}
          </span>
        </div>
      </div>

      {/* Crisp Footer Legend */}
      <div className="shrink-0 flex flex-wrap items-center justify-between gap-2 text-[9.5px] font-mono text-[#94a3b8]">
        <span>
          <span className="text-[#f59e0b]">■</span> Trace A (+1V)
          {result.isDiff && (
            <>
              {' · '}
              <span className="text-[#38bdf8]">■</span> Trace B (−1V)
            </>
          )}
          {' · '}
          <span className="text-[#b87333]">■</span> GND (0V)
        </span>
        <span className="text-[#cbd5e1]">
          {plotMode === 'efield'
            ? 'White Arrows = E = −∇V Fringing Flux Vectors'
            : plotMode === 'voltage'
            ? 'White Lines = 15% Equipotential V(x,y) Contours'
            : 'Material εr(x,y) Permittivity & Conformal Mask Mesh'}
        </span>
      </div>
    </div>
  );
}

export default function FieldSolver2dTab({ inputs, onChange, result }) {
  const [plotMode, setPlotMode] = useState('efield'); // 'efield' | 'voltage' | 'dielectric'
  const setVal = (key) => (val) => onChange(key, val);

  const tpdPsIn = result.tpdPsPerIn ?? 150;
  const vpMmNs = 299.792 / Math.sqrt(Math.max(1, result.erEff || 3.2));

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
          <GroupBox title="2D Cross-Section" badge="∇·(ε∇V) = 0" className="h-full">
            <div className="grid grid-cols-2 gap-2">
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
                  { value: 'Differential Pair', label: 'Differential Pair (Even/Odd)' },
                ]}
                className="col-span-2"
              />
              <NumField
                label="Bottom Width"
                value={inputs.widthMils}
                onChange={setVal('widthMils')}
                unit="mil"
                min={1.5}
                max={80}
                step={0.5}
              />
              <NumField
                label="Copper Thick"
                value={inputs.copperThickMils}
                onChange={setVal('copperThickMils')}
                unit="mil"
                min={0.35}
                max={6.0}
                step={0.1}
              />
              {inputs.pairMode === 'Differential Pair' && (
                <NumField
                  label="Diff Edge Gap"
                  value={inputs.spacingMils}
                  onChange={setVal('spacingMils')}
                  unit="mil"
                  min={1.5}
                  max={60}
                  step={0.5}
                />
              )}
              <NumField
                label="Etch Angle"
                value={inputs.etchAngleDeg}
                onChange={setVal('etchAngleDeg')}
                unit="deg"
                hint="90°=rect"
                min={55}
                max={90}
                step={1}
              />
              <NumField
                label="Core Height H1"
                value={inputs.h1Mils}
                onChange={setVal('h1Mils')}
                unit="mil"
                min={2}
                max={60}
                step={0.5}
              />
              <NumField
                label="Core Dk1 (εr1)"
                value={inputs.er1}
                onChange={setVal('er1')}
                min={1.5}
                max={12}
                step={0.05}
              />
              {inputs.topology === 'Inhomogeneous Stripline' && (
                <>
                  <NumField
                    label="Upper H2"
                    value={inputs.h2Mils}
                    onChange={setVal('h2Mils')}
                    unit="mil"
                    min={2}
                    max={60}
                    step={0.5}
                  />
                  <NumField
                    label="Upper Dk2"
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
                    label="Mask Thick"
                    value={inputs.solderMaskMils}
                    onChange={setVal('solderMaskMils')}
                    unit="mil"
                    min={0}
                    max={4.0}
                    step={0.1}
                  />
                  <NumField
                    label="Mask Dk_sm"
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
                  label="CPW GND Gap"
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

        {/* RIGHT COLUMN: Polar Si9000e / Ansys Q2D Solved RLGC & Modal Matrix */}
        <div className="xl:col-span-7 flex flex-col">
          <GroupBox
            title="Solved Impedance & RLGC Matrix"
            badge={`${result.totalIterations} SOR iters`}
            className="h-full flex flex-col"
          >
            <div className="grid grid-cols-3 gap-2">
              <ReadoutField
                label={result.isDiff ? 'Solved Z_diff' : 'Solved Z0 (PDE)'}
                value={`${(result.isDiff ? result.zDiffOhm : result.z0Ohm).toFixed(2)}`}
                unit="Ω"
                highlight="teal"
              />
              <ReadoutField
                label="Effective Dk"
                value={result.erEff.toFixed(3)}
                highlight="emerald"
              />
              <ReadoutField
                label="Δ vs Analytical"
                value={`${result.deltaVsAnalyticalOhm >= 0 ? '+' : ''}${result.deltaVsAnalyticalOhm.toFixed(2)}`}
                unit="Ω"
                highlight={Math.abs(result.deltaVsAnalyticalOhm) > 3 ? 'amber' : 'gold'}
              />
              <ReadoutField
                label="RLGC Cap (C0)"
                value={Number(result.cPfPerM || 0).toFixed(1)}
                unit="pF/m"
              />
              <ReadoutField
                label="RLGC Ind (L0)"
                value={Number(result.lNhPerM || 0).toFixed(1)}
                unit="nH/m"
              />
              <ReadoutField
                label="Peak |E(x,y)|"
                value={Number(result.peakEFieldVPerMil || 0).toFixed(3)}
                unit="V/mil"
                highlight="amber"
              />
              <ReadoutField
                label="Prop Delay (tpd)"
                value={tpdPsIn.toFixed(1)}
                unit="ps/in"
              />
              <ReadoutField
                label="Phase Vel (vp)"
                value={vpMmNs.toFixed(1)}
                unit="mm/ns"
              />
              <ReadoutField
                label={result.isDiff ? 'Z_odd / Z_even' : 'Etch W_bot→top'}
                value={
                  result.isDiff
                    ? `${Number(result.zOddOhm || 0).toFixed(1)} / ${Number(result.zEvenOhm || 0).toFixed(1)} Ω`
                    : `${Number(result.widthMils || 0).toFixed(1)}→${Number(result.wTopMils || 0).toFixed(1)} mil`
                }
              />
            </div>

            {/* Compact Per-Unit-Length Q2D Solver Summary Table */}
            <div className="mt-2.5 bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded-lg p-2 grid grid-cols-3 gap-2 text-[10px] font-mono">
              <div className="flex flex-col">
                <span className="text-[8.5px] text-[#94a3b8] uppercase">Vacuum Cap C_air</span>
                <span className="text-[#edf2f7] font-semibold">
                  {(Number(result.cPfPerM || 0) / Math.max(1, result.erEff || 1)).toFixed(1)} pF/m
                </span>
              </div>
              <div className="flex flex-col">
                <span className="text-[8.5px] text-[#94a3b8] uppercase">
                  {result.isDiff ? 'Coupling kC / kL' : 'Mask ΔZ Shift'}
                </span>
                <span className="text-[#53d1cc] font-semibold">
                  {result.isDiff
                    ? `${(result.kC * 100).toFixed(1)}% / ${(result.kL * 100).toFixed(1)}%`
                    : `${result.hasMask ? `${result.deltaVsAnalyticalOhm >= 0 ? '+' : ''}${result.deltaVsAnalyticalOhm.toFixed(2)} Ω` : 'Bare Cu'}`}
                </span>
              </div>
              <div className="flex flex-col">
                <span className="text-[8.5px] text-[#94a3b8] uppercase">FVM Grid Cells</span>
                <span className="text-[#ddbb83] font-semibold">
                  {result.gridNx}×{result.gridNy} ({((result.gridNx * result.gridNy) / 1000).toFixed(1)}k)
                </span>
              </div>
            </div>

            {result.notes?.length > 0 && (
              <div className="mt-auto pt-2.5 border-t border-[rgba(146,165,185,0.14)] flex flex-col gap-1.5">
                {result.notes.map((n, i) => (
                  <div
                    key={i}
                    className="bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded-md px-2.5 py-1.5 text-[11px] text-[#cbd5e1] leading-snug"
                  >
                    • {n}
                  </div>
                ))}
              </div>
            )}
          </GroupBox>
        </div>
      </div>

      {/* FULL-WIDTH BOTTOM 2D FIELD MAP (Ansys Q2D / Simbeor Style) */}
      <GroupBox
        title={
          plotMode === 'efield'
            ? '2D Electric Field |E(x,y)| & Fringing Flux Vectors'
            : plotMode === 'voltage'
            ? '2D Equipotential Contours V(x,y)'
            : '2D Dielectric Permittivity εr(x,y) Stackup Mesh'
        }
        badge={`${result.gridNx}×${result.gridNy} FVM`}
        className="flex-1 min-h-[255px] flex flex-col"
        headerRight={
          <div className="flex items-center gap-1 bg-[#080d14] p-0.5 rounded-md border border-[rgba(146,165,185,0.2)]">
            {[
              ['efield', '|E| + Vectors'],
              ['voltage', 'V Contours'],
              ['dielectric', 'εr Mesh'],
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
        <FieldCrossSectionCanvas result={result} plotMode={plotMode} />
      </GroupBox>
    </div>
  );
}
