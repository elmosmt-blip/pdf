// ============================================================================
// Group G Tabs: Sprint 4 (v8.0+) Advanced EMC & Power / Magnetics
// Redesigned with SMTInsider FieldWidgets + Ansys SIwave / Sigrity PowerDC /
// Altium PDN Analyzer / NovaSolver MMF engineering visual grammar.
//   - EXT-10: EMI / EMC Slot Antenna, Return-Path Discontinuity & Shield Can
//   - EXT-11: Power Plane DC IR Drop ("Swiss-Cheese") & Planar Transformer
// ============================================================================
import React, { useState } from 'react';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ReferenceLine,
  ReferenceDot,
  Legend,
} from 'recharts';
import {
  GroupBox,
  NumField,
  SelectField,
  ReadoutField,
  ToggleSwitch,
} from '../FieldWidgets.jsx';
import {
  SHIELD_MATERIALS,
  EMI_LIMIT_STANDARDS,
} from '../../engine/calculators/ext_emi_slot_shield.js';
import { WINDING_INTERLEAVE_MODES } from '../../engine/calculators/ext_ir_planar_mag.js';

function statusBadgeTone(status) {
  if (status === 'critical') return 'red';
  if (status === 'warn') return 'amber';
  return 'emerald';
}

function StatusBanner({ status, text }) {
  const cls =
    status === 'critical'
      ? 'bg-[#f44336]/14 border-[#f44336]/50 text-[#fca5a5]'
      : status === 'warn'
      ? 'bg-[#f6c343]/14 border-[#f6c343]/45 text-[#fde68a]'
      : 'bg-[#4caf50]/14 border-[#4caf50]/45 text-[#86efac]';
  const dotCls =
    status === 'critical' ? 'bg-[#f44336]' : status === 'warn' ? 'bg-[#f6c343]' : 'bg-[#4caf50]';
  return (
    <div className={`rounded-lg border px-3 py-2 flex items-center gap-2 text-[11.5px] font-mono ${cls}`}>
      <span className={`w-2 h-2 rounded-full shrink-0 ${dotCls}`} />
      <span className="font-semibold leading-snug">{text}</span>
    </div>
  );
}

// ============================================================================
// Dual-Panel Ansys SIwave / HFSS Return-Path Split + Shield Wall J_surf Diagram
// ============================================================================
function ReturnPathSplitDiagram({ result, inputs }) {
  const hasCap = Boolean(inputs.hasStitchCap);
  const isCirc = inputs.apertureShape === 'Circular Vent Hole';
  const visCount = Math.min(4, Math.max(1, Math.round(Number(inputs.apertureCount) || 1)));
  const slotPx = Math.min(20, Math.max(8, (Number(inputs.slotWidthMm) || 1) * 4.2));
  const slotLenPx = Math.min(72, Math.max(36, (Number(inputs.slotLengthMm) || 25) * 1.25));
  const midX = 104;
  const traceY = 44;
  const slotBottomY = Math.min(106, traceY + slotLenPx * 0.72);
  const leakColor = result.effectiveSeDb < 12 ? '#f87171' : result.effectiveSeDb < 22 ? '#f59e0b' : '#53d1cc';

  return (
    <div className="bg-[#080d14] border border-[rgba(146,165,185,0.2)] rounded-lg p-2.5 flex-1 flex flex-col justify-between">
      <div className="flex items-center justify-between gap-2 mb-1.5">
        <span className="text-[10px] font-mono uppercase tracking-wider text-[#ddbb83] font-semibold">
          SIwave Return-Path Loop &amp; HFSS Shield Wall Current (J_surf)
        </span>
        <span className="text-[10px] font-mono text-[#94a3b8]">
          ΔA={result.loopAreaRatio.toFixed(1)}× · SE={result.effectiveSeDb.toFixed(1)} dB
        </span>
      </div>

      <svg viewBox="0 0 430 144" className="w-full h-[156px] block">
        <defs>
          <marker id="arrCyan" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="5" markerHeight="5" orient="auto">
            <path d="M0,1 L7,4 L0,7 Z" fill="#53d1cc" />
          </marker>
          <marker id="arrRed" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="5" markerHeight="5" orient="auto">
            <path d="M0,1 L7,4 L0,7 Z" fill="#f87171" />
          </marker>
          <marker id="arrGreen" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="5" markerHeight="5" orient="auto">
            <path d="M0,1 L7,4 L0,7 Z" fill="#4ade80" />
          </marker>
          <marker id="arrGold" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="4.5" markerHeight="4.5" orient="auto">
            <path d="M0,1 L7,4 L0,7 Z" fill="#fbbf24" />
          </marker>
        </defs>

        {/* ===== PANEL A (LEFT): TOP-DOWN PCB RETURN-PATH SPLIT ===== */}
        <text x="104" y="11" textAnchor="middle" fill="#94a3b8" fontSize="8.5" fontFamily="monospace" fontWeight="bold">
          A. PCB GND SPLIT (TOP VIEW)
        </text>

        {/* Left & Right Copper GND Planes */}
        <rect x="10" y="18" width={midX - slotPx * 0.5 - 10} height="106" rx="4" fill="#2c2419" stroke="#b87333" strokeOpacity="0.7" />
        <rect x={midX + slotPx * 0.5} y="18" width={198 - (midX + slotPx * 0.5)} height="106" rx="4" fill="#2c2419" stroke="#b87333" strokeOpacity="0.7" />
        <rect x={midX - slotPx * 0.5 - 2} y={slotBottomY + 4} width={slotPx + 4} height={Math.max(8, 124 - (slotBottomY + 4))} fill="#2c2419" />

        {/* Glowing Slot Antenna Cavity */}
        <rect
          x={midX - slotPx * 0.5}
          y="18"
          width={slotPx}
          height={slotBottomY - 14}
          fill={hasCap ? 'rgba(245,158,11,0.22)' : 'rgba(244,67,54,0.34)'}
          stroke={hasCap ? '#f59e0b' : '#f44336'}
          strokeDasharray="3 2"
        />
        {/* Shaded Loop Area ΔA */}
        <rect
          x={midX - slotPx * 0.5 - 8}
          y={traceY}
          width={slotPx + 16}
          height={slotBottomY - traceY}
          fill={hasCap ? 'rgba(245,158,11,0.1)' : 'rgba(244,67,54,0.22)'}
          rx="2"
        />

        {/* Forced Return Current Detour (Red) */}
        <path
          d={`M 188 ${traceY + 6} L ${midX + slotPx * 0.5 + 7} ${traceY + 6} L ${midX + slotPx * 0.5 + 7} ${slotBottomY + 7} L ${midX - slotPx * 0.5 - 7} ${slotBottomY + 7} L ${midX - slotPx * 0.5 - 7} ${traceY + 6} L 22 ${traceY + 6}`}
          fill="none"
          stroke={hasCap ? '#fb923c' : '#f87171'}
          strokeWidth={hasCap ? '1.5' : '2.3'}
          strokeDasharray={hasCap ? '4 3' : 'none'}
          markerEnd="url(#arrRed)"
        />

        {/* High-Speed Signal Trace (Cyan) */}
        <line x1="18" y1={traceY} x2="190" y2={traceY} stroke="#53d1cc" strokeWidth="3" markerEnd="url(#arrCyan)" />

        {/* Stitching Capacitor Shunt Path */}
        {hasCap && (
          <g>
            <rect x={midX - slotPx * 0.5 - 7} y={traceY + 12} width={slotPx + 14} height="9" rx="2" fill="#8b6239" stroke="#e2e8f0" strokeWidth="0.9" />
            <line x1={midX + slotPx * 0.5 + 18} y1={traceY + 16.5} x2={midX - slotPx * 0.5 - 18} y2={traceY + 16.5} stroke="#4ade80" strokeWidth="2" markerEnd="url(#arrGreen)" />
          </g>
        )}

        <text x="16" y="30" fill="#cbd5e1" fontSize="8" fontFamily="monospace">GND A</text>
        <text x="158" y="30" fill="#cbd5e1" fontSize="8" fontFamily="monospace">GND B</text>
        <text x="18" y={traceY - 5} fill="#53d1cc" fontSize="8" fontFamily="monospace" fontWeight="bold">I_sig</text>
        <text x={midX} y="138" textAnchor="middle" fill={hasCap ? '#4ade80' : '#fca5a5'} fontSize="8.5" fontFamily="monospace">
          {hasCap ? `Stitch −${result.stitchReductionDb.toFixed(1)} dB` : `Detour +${result.lDetourNh.toFixed(1)} nH (+${result.radiationSurgeEffectiveDb.toFixed(1)} dB)`}
        </text>

        {/* Center Divider */}
        <line x1="212" y1="12" x2="212" y2="138" stroke="rgba(148,163,184,0.22)" strokeDasharray="3 3" />

        {/* ===== PANEL B (RIGHT): SHIELD WALL APERTURE J_surf DIVERSION ===== */}
        <text x="322" y="11" textAnchor="middle" fill="#94a3b8" fontSize="8.5" fontFamily="monospace" fontWeight="bold">
          B. SHIELD WALL J_surf (FRONT VIEW)
        </text>

        {/* Metallic Shield Can Front Wall */}
        <rect x="226" y="20" width="192" height="96" rx="4" fill="#1e293b" stroke="#94a3b8" strokeWidth="1.4" />
        {/* GND Fence Stitching Vias along bottom foot */}
        {[238, 266, 294, 322, 350, 378, 406].map((vx) => (
          <circle key={vx} cx={vx} cy="116" r="3" fill="#ddbb83" stroke="#080d14" strokeWidth="0.9" />
        ))}

        {/* Aperture Cutout(s) + Induced Surface Current Diversion Lines */}
        {isCirc ? (
          Array.from({ length: visCount }).map((_, idx) => {
            const cx = 322 + (idx - (visCount - 1) * 0.5) * (visCount > 1 ? 36 : 0);
            const r = visCount > 2 ? 10 : 14;
            return (
              <g key={idx}>
                <circle cx={cx} cy="68" r={r} fill="#080d14" stroke={leakColor} strokeWidth="1.8" />
                <path
                  d={`M ${cx - r - 12} 42 Q ${cx} ${68 - r - 12} ${cx + r + 12} 42`}
                  fill="none"
                  stroke="#fbbf24"
                  strokeWidth="1.3"
                  markerEnd="url(#arrGold)"
                />
                <path
                  d={`M ${cx - r - 12} 94 Q ${cx} ${68 + r + 12} ${cx + r + 12} 94`}
                  fill="none"
                  stroke="#fbbf24"
                  strokeWidth="1.3"
                  markerEnd="url(#arrGold)"
                />
              </g>
            );
          })
        ) : (
          <g>
            {/* Long Horizontal Slot interrupting vertical wall currents (Babinet Dipole!) */}
            <rect x="262" y="61" width="120" height="14" rx="2" fill="#080d14" stroke={leakColor} strokeWidth="2" />
            {/* E-field dipole voltage vectors across narrow gap */}
            {[282, 302, 322, 342, 362].map((ex) => (
              <line key={ex} x1={ex} y1="62" x2={ex} y2="74" stroke={leakColor} strokeWidth="1.4" strokeDasharray="2 1" />
            ))}
            {/* Diverted vertical J_surf currents forced around slot ends */}
            <path d="M 304 28 C 304 46, 250 48, 250 68 C 250 88, 304 90, 304 108" fill="none" stroke="#fbbf24" strokeWidth="1.6" markerEnd="url(#arrGold)" />
            <path d="M 340 28 C 340 46, 394 48, 394 68 C 394 88, 340 90, 340 108" fill="none" stroke="#fbbf24" strokeWidth="1.6" markerEnd="url(#arrGold)" />
            <text x="322" y="55" textAnchor="middle" fill={leakColor} fontSize="8" fontFamily="monospace" fontWeight="bold">
              L_max = {inputs.apertureMaxDimMm} mm (Babinet E-Slot)
            </text>
          </g>
        )}

        <text x="322" y="138" textAnchor="middle" fill="#ddbb83" fontSize="8.5" fontFamily="monospace">
          f_c = {(result.apertureCutoffMhz / 1000).toFixed(2)} GHz · N={inputs.apertureCount} · Via ≤ {result.maxViaPitchMm.toFixed(1)} mm
        </text>
      </svg>
    </div>
  );
}

// ============================================================================
// EXT-10: EMI / EMC Slot Antenna, Return-Path Discontinuity & Shield Can
// ============================================================================
export function ExtEmiSlotShieldTab({ inputs, onChange, result }) {
  const [chartView, setChartView] = useState('cispr'); // 'cispr' | 'se'
  const setVal = (key) => (val) => onChange(key, val);

  const seTone = result.effectiveSeDb < 10 ? 'red' : result.effectiveSeDb < 20 ? 'amber' : 'emerald';
  const marginTone = result.emiMarginDb < 0 ? 'red' : result.emiMarginDb < 6 ? 'amber' : 'emerald';
  const surgeTone =
    result.radiationSurgeEffectiveDb > 12
      ? 'red'
      : result.radiationSurgeEffectiveDb > 6
      ? 'amber'
      : 'emerald';

  return (
    <div className="flex-1 flex flex-col gap-2.5">
      <StatusBanner status={result.status} text={result.statusText} />

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-2.5 items-stretch">
        {/* LEFT COLUMN: Compact 3-Col Engineering Inputs (Chart stays ABOVE THE FOLD!) */}
        <div className="xl:col-span-6 flex flex-col gap-2.5">
          <GroupBox title="Return-Path Split & Slot Antenna" badge="CISPR 32 / FCC">
            <div className="grid grid-cols-3 gap-2">
              <SelectField
                label="EMC Standard"
                value={inputs.emiStandard}
                onChange={setVal('emiStandard')}
                options={Object.values(EMI_LIMIT_STANDARDS).map((s) => ({ value: s.id, label: s.label }))}
                className="col-span-2"
              />
              <NumField
                label="Eval Freq"
                value={inputs.evalFreqMhz}
                onChange={setVal('evalFreqMhz')}
                unit="MHz"
                min={10}
                max={12000}
                step={10}
              />
              <NumField
                label="Slot Length (L)"
                value={inputs.slotLengthMm}
                onChange={setVal('slotLengthMm')}
                unit="mm"
                min={1}
                max={250}
                step={1}
              />
              <NumField
                label="Slot Width (W)"
                value={inputs.slotWidthMm}
                onChange={setVal('slotWidthMm')}
                unit="mm"
                min={0.1}
                max={25}
                step={0.1}
              />
              <NumField
                label="Trace Height"
                value={inputs.traceHeightMils}
                onChange={setVal('traceHeightMils')}
                unit="mil"
                min={1.5}
                max={60}
                step={0.5}
              />
              <NumField
                label="Trace Length"
                value={inputs.traceLengthMm}
                onChange={setVal('traceLengthMm')}
                unit="mm"
                min={5}
                max={300}
                step={5}
              />
              <NumField
                label="DM Current"
                value={inputs.signalCurrentMa}
                onChange={setVal('signalCurrentMa')}
                unit="mA"
                min={0.1}
                max={500}
                step={1}
              />
              <NumField
                label="CM Current"
                value={inputs.commonModeCurrentUa}
                onChange={setVal('commonModeCurrentUa')}
                unit="µA"
                min={0.1}
                max={5000}
                step={1}
              />
              <NumField
                label="Cable Length"
                value={inputs.cableLengthM}
                onChange={setVal('cableLengthM')}
                unit="m"
                min={0.1}
                max={3.0}
                step={0.1}
              />
              <div className="col-span-2 flex items-center justify-between gap-2 bg-[#080d14] border border-[rgba(146,165,185,0.16)] rounded-md px-2.5 py-1.5">
                <ToggleSwitch
                  label="0402 Stitch Cap"
                  checked={Boolean(inputs.hasStitchCap)}
                  onChange={setVal('hasStitchCap')}
                />
                <span
                  className={`text-[9.5px] font-mono px-1.5 py-0.5 rounded border whitespace-nowrap ${
                    inputs.hasStitchCap
                      ? 'bg-[#22c55e]/15 border-[#22c55e]/40 text-[#86efac]'
                      : 'bg-[#f44336]/15 border-[#f44336]/40 text-[#fca5a5]'
                  }`}
                >
                  {inputs.hasStitchCap ? `SRF ${result.stitchSrfMhz.toFixed(0)}M` : 'Open Split'}
                </span>
              </div>
              {inputs.hasStitchCap && (
                <>
                  <NumField
                    label="Stitch C"
                    value={inputs.stitchCapNf}
                    onChange={setVal('stitchCapNf')}
                    unit="nF"
                    min={0.1}
                    max={1000}
                    step={1}
                  />
                  <NumField
                    label="Cap ESL"
                    value={inputs.stitchCapEslNh}
                    onChange={setVal('stitchCapEslNh')}
                    unit="nH"
                    min={0.2}
                    max={10}
                    step={0.1}
                  />
                  <NumField
                    label="Cap ESR"
                    value={inputs.stitchCapEsrOhm}
                    onChange={setVal('stitchCapEsrOhm')}
                    unit="Ω"
                    min={0.005}
                    max={2}
                    step={0.01}
                  />
                </>
              )}
            </div>
          </GroupBox>

          <GroupBox title="EMI Shield Can & Aperture Leakage" badge="Ott (2009) Ch. 6">
            <div className="grid grid-cols-6 gap-2">
              <SelectField
                label="Shield Material"
                value={inputs.shieldMaterial}
                onChange={setVal('shieldMaterial')}
                options={Object.values(SHIELD_MATERIALS).map((m) => ({ value: m.id, label: m.label }))}
                className="col-span-3"
              />
              <SelectField
                label="Aperture Shape"
                value={inputs.apertureShape}
                onChange={setVal('apertureShape')}
                options={[
                  { value: 'Rectangular Slot', label: 'Slot / Seam (TE10)' },
                  { value: 'Circular Vent Hole', label: 'Round Hole (TE11)' },
                ]}
                className="col-span-3"
              />
              <NumField
                label="Opening (L_max)"
                value={inputs.apertureMaxDimMm}
                onChange={setVal('apertureMaxDimMm')}
                unit="mm"
                min={0.5}
                max={150}
                step={0.5}
                className="col-span-2"
              />
              <NumField
                label="Wall Thick (t)"
                value={inputs.shieldWallMm}
                onChange={setVal('shieldWallMm')}
                unit="mm"
                min={0.08}
                max={5.0}
                step={0.05}
                className="col-span-2"
              />
              <NumField
                label="Count (N)"
                value={inputs.apertureCount}
                onChange={setVal('apertureCount')}
                hint="-10logN"
                min={1}
                max={500}
                step={1}
                className="col-span-2"
              />
            </div>
          </GroupBox>
        </div>

        {/* RIGHT COLUMN: Unclipped Single-Value Readouts + Dual SIwave/HFSS Diagram */}
        <div className="xl:col-span-6 flex flex-col">
          <GroupBox title="EMC & Shielding Telemetry" badge={`${inputs.evalFreqMhz} MHz`} className="h-full flex flex-col">
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-1.5">
              <ReadoutField
                label="Shield SE"
                value={`${result.effectiveSeDb.toFixed(1)} dB`}
                highlight={seTone}
              />
              <ReadoutField
                label="EMC Margin"
                value={`${result.emiMarginDb >= 0 ? '+' : ''}${result.emiMarginDb.toFixed(1)} dB`}
                highlight={marginTone}
              />
              <ReadoutField
                label="Slot f₀ (λ/2)"
                value={
                  result.slotResFreqMhz >= 1000
                    ? `${(result.slotResFreqMhz / 1000).toFixed(2)}G`
                    : `${result.slotResFreqMhz.toFixed(0)}M`
                }
                highlight="teal"
              />
              <ReadoutField
                label="Split Surge"
                value={`+${result.radiationSurgeEffectiveDb.toFixed(1)} dB`}
                highlight={surgeTone}
              />
              <ReadoutField
                label="DM Loop E"
                value={`${result.eDmDbUvM.toFixed(1)}`}
                unit="dBµV/m"
              />
              <ReadoutField
                label="CM Cable E"
                value={`${result.eCmDbUvM.toFixed(1)}`}
                unit="dBµV/m"
              />
              <ReadoutField
                label="Max 20dB Slot"
                value={`≤${result.maxSlotFor20DbMm.toFixed(1)}`}
                unit="mm"
              />
              <ReadoutField
                label="λ/20 Via Pitch"
                value={`≤${result.maxViaPitchMm.toFixed(1)}`}
                unit="mm"
              />
            </div>

            <div className="mt-2 flex-1 flex flex-col">
              <ReturnPathSplitDiagram result={result} inputs={inputs} />
            </div>
          </GroupBox>
        </div>
      </div>

      {/* FULL-WIDTH BOTTOM SPECTRUM / SHIELDING CHART (Above the fold, Zero Void!) */}
      <GroupBox
        title={
          chartView === 'cispr'
            ? 'Radiated Emissions vs CISPR 32 / FCC Limit Mask'
            : 'Shielding Effectiveness SE(f) vs Aperture Cutoff'
        }
        badge={chartView === 'cispr' ? `${result.emiStandardLabel}` : `f_eval ${inputs.evalFreqMhz} MHz`}
        className="flex-1 min-h-[210px] flex flex-col"
        headerRight={
          <div className="flex items-center gap-1 bg-[#080d14] p-0.5 rounded-md border border-[rgba(146,165,185,0.2)]">
            {[
              ['cispr', 'CISPR Mask'],
              ['se', 'Shield SE'],
            ].map(([id, lbl]) => (
              <button
                key={id}
                type="button"
                onClick={() => setChartView(id)}
                className={`px-2 py-0.5 rounded text-[10px] font-mono transition cursor-pointer ${
                  chartView === id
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
        <div className="flex-1 min-h-[160px] w-full bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded-lg p-2 flex flex-col">
          <div className="relative flex-1 min-h-[145px] w-full">
            <div className="absolute inset-0">
              <ResponsiveContainer width="100%" height="100%">
                {chartView === 'cispr' ? (
                  <LineChart data={result.freqSweep} margin={{ top: 8, right: 16, left: -10, bottom: 2 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.14)" />
                    <XAxis
                      dataKey="fMhz"
                      tick={{ fontSize: 10, fill: '#94a3b8' }}
                      tickFormatter={(v) => (v >= 1000 ? `${(v / 1000).toFixed(1)}G` : `${Math.round(v)}M`)}
                    />
                    <YAxis tick={{ fontSize: 10, fill: '#94a3b8' }} unit=" dB" />
                    <Tooltip
                      contentStyle={{ background: '#0b1119', border: '1px solid rgba(146,165,185,0.28)', fontSize: '11px' }}
                    />
                    <Legend wrapperStyle={{ fontSize: '10.5px' }} />
                    <ReferenceLine
                      x={Number(inputs.evalFreqMhz)}
                      stroke="#53d1cc"
                      strokeDasharray="3 3"
                      label={{ value: `${inputs.evalFreqMhz}M`, fill: '#53d1cc', fontSize: 9, position: 'insideTopRight' }}
                    />
                    <Line
                      type="stepAfter"
                      dataKey="limitDbUvM"
                      name="CISPR / FCC Limit (dBµV/m)"
                      stroke="#f44336"
                      strokeWidth={2}
                      strokeDasharray="5 3"
                      dot={false}
                    />
                    <Line
                      type="monotone"
                      dataKey="eCmDbUvM"
                      name="CM Cable Emission"
                      stroke="#ddbb83"
                      strokeWidth={2.2}
                      dot={false}
                    />
                    <Line
                      type="monotone"
                      dataKey="eDmDbUvM"
                      name="DM Split-Loop Emission"
                      stroke="#53d1cc"
                      strokeWidth={1.8}
                      dot={false}
                    />
                  </LineChart>
                ) : (
                  <LineChart data={result.freqSweep} margin={{ top: 8, right: 16, left: -10, bottom: 2 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.14)" />
                    <XAxis
                      dataKey="fMhz"
                      tick={{ fontSize: 10, fill: '#94a3b8' }}
                      tickFormatter={(v) => (v >= 1000 ? `${(v / 1000).toFixed(1)}G` : `${Math.round(v)}M`)}
                    />
                    <YAxis tick={{ fontSize: 10, fill: '#94a3b8' }} domain={[0, 100]} unit=" dB" />
                    <Tooltip
                      contentStyle={{ background: '#0b1119', border: '1px solid rgba(146,165,185,0.28)', fontSize: '11px' }}
                    />
                    <Legend wrapperStyle={{ fontSize: '10.5px' }} />
                    <ReferenceLine y={20} stroke="#f59e0b" strokeDasharray="4 4" />
                    <ReferenceLine x={Number(inputs.evalFreqMhz)} stroke="#53d1cc" strokeDasharray="3 3" />
                    <Line
                      type="monotone"
                      dataKey="seEffectiveDb"
                      name="Effective Shield SE (dB)"
                      stroke="#53d1cc"
                      strokeWidth={2.4}
                      dot={false}
                    />
                    <Line
                      type="monotone"
                      dataKey="seBarrierDb"
                      name="Solid Barrier SE (dB)"
                      stroke="#4ade80"
                      strokeWidth={1.6}
                      strokeDasharray="4 3"
                      dot={false}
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

// ============================================================================
// 2D Cadence Sigrity PowerDC / Altium PDN Analyzer Style Plane Heatmap SVG
// ============================================================================
function SwissCheesePlaneHeatmap({ result }) {
  const [mapMode, setMapMode] = useState('voltage'); // 'voltage' | 'current'
  const pitch = Math.max(0.4, result.bgaPitchMm || 0.8);
  const apRatio = Math.min(0.96, Math.max(0.18, (result.antipadDiamMm || 0.52) / pitch));

  const cols = 6;
  const rows = 4;
  const cellW = 34;
  const cellH = 24;
  const startX = 56;
  const startY = 18;
  const holeR = Math.min(cellH * 0.45, (cellW * apRatio) * 0.42);

  const vStart = result.railVoltageV;
  const vEnd = Math.max(0, result.railVoltageV - result.irDropMv / 1000);
  const jPeak = result.webCurrentDensityAMm2;

  return (
    <div className="bg-[#080d14] border border-[rgba(146,165,185,0.18)] rounded-lg p-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-1.5">
        <span className="text-[10px] font-mono uppercase tracking-wider text-[#ddbb83]">
          2D Power Plane Map (Sigrity PowerDC / Altium PDNA View)
        </span>
        <div className="flex items-center gap-1 bg-[#0c131d] p-0.5 rounded border border-[rgba(146,165,185,0.2)]">
          {[
            ['voltage', 'Voltage V(x,y)'],
            ['current', 'Current Density J'],
          ].map(([id, lbl]) => (
            <button
              key={id}
              type="button"
              onClick={() => setMapMode(id)}
              className={`px-2 py-0.5 rounded text-[9.5px] font-mono transition cursor-pointer ${
                mapMode === id
                  ? 'bg-[#53d1cc]/20 text-[#6edcd8] font-bold'
                  : 'text-[#94a3b8] hover:text-white'
              }`}
            >
              {lbl}
            </button>
          ))}
        </div>
      </div>

      <svg viewBox="0 0 320 132" className="w-full h-[140px] block">
        <defs>
          <linearGradient id="pdnVoltGrad" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="#22c55e" />
            <stop offset="40%" stopColor="#38bdf8" />
            <stop offset="75%" stopColor="#f59e0b" />
            <stop offset="100%" stopColor={result.irDropPct > result.maxIrDropPct ? '#ef4444' : '#fb923c'} />
          </linearGradient>
          <linearGradient id="pdnCurrGrad" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="#1e3a8a" />
            <stop offset="35%" stopColor="#0891b2" />
            <stop offset="70%" stopColor="#f59e0b" />
            <stop offset="100%" stopColor="#ef4444" />
          </linearGradient>
          <marker id="arrFlow" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="4.5" markerHeight="4.5" orient="auto">
            <path d="M0,1 L7,4 L0,7 Z" fill="#ffffff" fillOpacity="0.85" />
          </marker>
        </defs>

        {/* Continuous Plane Copper Layer Colored by V(x,y) or J(x,y) */}
        <rect
          x="32"
          y="12"
          width="256"
          height="96"
          rx="4"
          fill={mapMode === 'voltage' ? 'url(#pdnVoltGrad)' : 'url(#pdnCurrGrad)'}
          fillOpacity={mapMode === 'voltage' ? '0.82' : '0.78'}
          stroke="#e2e8f0"
          strokeOpacity="0.25"
        />

        {/* VRM Entry Busbar (Left) & SoC Load Edge (Right) */}
        <rect x="18" y="12" width="14" height="96" rx="2" fill="#16a34a" fillOpacity="0.85" />
        <text x="25" y="60" textAnchor="middle" fill="#fff" fontSize="7.5" fontFamily="monospace" transform="rotate(-90 25 60)">
          VRM {vStart.toFixed(2)}V
        </text>
        <rect x="288" y="12" width="14" height="96" rx="2" fill={result.status === 'critical' ? '#dc2626' : '#d97706'} fillOpacity="0.88" />
        <text x="295" y="60" textAnchor="middle" fill="#fff" fontSize="7.5" fontFamily="monospace" transform="rotate(-90 295 60)">
          {vEnd.toFixed(3)}V
        </text>

        {/* Perforated BGA Anti-Pad Void Array + Glowing Ligament Hotspots */}
        {Array.from({ length: rows }).map((_, r) =>
          Array.from({ length: cols }).map((__, c) => {
            const cx = startX + c * cellW;
            const cy = startY + r * cellH;
            const isPowerVia = (r + c) % 2 === 0;
            const crowdGlow = c === 0 && isPowerVia ? '#ef4444' : isPowerVia ? '#fbbf24' : '#64748b';
            return (
              <g key={`${r}-${c}`}>
                {/* Ligament current-necking hotspot glow in J mode */}
                {mapMode === 'current' && c < cols - 1 && (
                  <rect
                    x={cx + holeR * 0.7}
                    y={cy - 4}
                    width={Math.max(4, cellW - holeR * 1.4)}
                    height="8"
                    rx="2"
                    fill={jPeak > 45 ? '#ef4444' : '#f59e0b'}
                    fillOpacity="0.65"
                  />
                )}
                {/* Circular Anti-Pad Void */}
                <circle cx={cx} cy={cy} r={holeR} fill="#0b1119" stroke="#f8fafc" strokeOpacity="0.35" strokeWidth="0.8" />
                {/* Plated Via Barrel inside hole */}
                <circle cx={cx} cy={cy} r={Math.max(2.4, holeR * 0.36)} fill={crowdGlow} />
              </g>
            );
          })
        )}

        {/* Current Vector Streamlines Weaving Between Anti-Pads */}
        {[30, 54, 78].map((y) => (
          <line
            key={y}
            x1="44"
            y1={y}
            x2="274"
            y2={y}
            stroke="#ffffff"
            strokeOpacity="0.72"
            strokeWidth="1.2"
            strokeDasharray="6 4"
            markerEnd="url(#arrFlow)"
          />
        ))}

        {/* Calibrated Legend Bar */}
        <rect x="32" y="116" width="120" height="7" rx="2" fill={mapMode === 'voltage' ? 'url(#pdnVoltGrad)' : 'url(#pdnCurrGrad)'} />
        <text x="32" y="130" fill="#94a3b8" fontSize="8" fontFamily="monospace">
          {mapMode === 'voltage' ? `${vStart.toFixed(3)} V` : '0 A/mm²'}
        </text>
        <text x="152" y="130" textAnchor="end" fill="#fca5a5" fontSize="8" fontFamily="monospace">
          {mapMode === 'voltage' ? `${vEnd.toFixed(3)} V (−${result.irDropMv.toFixed(1)} mV)` : `Peak ${jPeak.toFixed(1)} A/mm²`}
        </text>
        <text x="302" y="128" textAnchor="end" fill="#ddbb83" fontSize="8" fontFamily="monospace">
          Web: {result.ligamentWebMm.toFixed(2)} mm · {result.porosityPct.toFixed(0)}% void
        </text>
      </svg>
    </div>
  );
}

// ============================================================================
// IEEE / NovaSolver / Payton Winding Stackup & MMF Stair-Step H-Field Diagram
// ============================================================================
function PlanarMmfDiagram({ result }) {
  const prof = result.mmfProfile || [];
  const nLayers = Math.max(1, prof.length);
  const maxScale = Math.max(result.layersPerWinding || 4, result.peakMmfUnits || 1);
  const rowH = Math.min(16, 108 / nLayers);
  const topY = 12;

  // Build exact MMF polyline points across winding stack height
  const chartLeftX = 148;
  const chartW = 145;
  const pts = [`${chartLeftX},${topY}`];
  prof.forEach((step, idx) => {
    const yEnd = topY + (idx + 1) * rowH;
    const xEnd = chartLeftX + (Math.abs(step.mmfEnd) / maxScale) * chartW;
    pts.push(`${xEnd.toFixed(1)},${yEnd.toFixed(1)}`);
  });
  const polyPoints = `${chartLeftX},${topY} ${pts.join(' ')} ${chartLeftX},${topY + nLayers * rowH}`;

  const energyRatioPct =
    result.interleaveMode === 'full' ? 9.1 : result.interleaveMode === 'half' ? 27.3 : 100.0;
  const mmfColor =
    result.interleaveMode === 'full'
      ? '#4ade80'
      : result.interleaveMode === 'half'
      ? '#f59e0b'
      : '#f87171';

  return (
    <div className="bg-[#080d14] border border-[rgba(146,165,185,0.18)] rounded-lg p-2.5">
      <div className="flex items-center justify-between gap-2 mb-1.5">
        <span className="text-[10px] font-mono uppercase tracking-wider text-[#ddbb83]">
          Winding Stackup &amp; MMF H-Field Profile (Dowell Proximity Visual)
        </span>
        <span className="text-[10px] font-mono" style={{ color: mmfColor }}>
          Peak MMF = {result.peakMmfUnits}·NI · E_leak = {energyRatioPct}%
        </span>
      </div>

      <svg viewBox="0 0 315 136" className="w-full h-[142px] block">
        {/* Left: Copper Winding Layer Stack */}
        {prof.map((step, idx) => {
          const y = topY + idx * rowH;
          const isP = step.kind === 'P';
          return (
            <g key={step.layerIndex}>
              <rect
                x="24"
                y={y + 1.5}
                width="98"
                height={Math.max(6, rowH - 3)}
                rx="2"
                fill={isP ? '#d97706' : '#0284c7'}
                fillOpacity="0.85"
                stroke={isP ? '#fbbf24' : '#38bdf8'}
                strokeWidth="0.8"
              />
              <text
                x="73"
                y={y + rowH * 0.68}
                textAnchor="middle"
                fill="#fff"
                fontSize="8"
                fontFamily="monospace"
                fontWeight="600"
              >
                L{step.layerIndex}: {isP ? 'PRIMARY (+I)' : 'SECONDARY (−I)'}
              </text>
              {/* Horizontal interface guide */}
              <line
                x1="126"
                y1={y + rowH}
                x2="300"
                y2={y + rowH}
                stroke="rgba(148,163,184,0.14)"
                strokeDasharray="2 2"
              />
            </g>
          );
        })}

        {/* Right: MMF Axis & Shaded Leakage Energy Polygon (∫H² dz) */}
        <line x1={chartLeftX} y1={topY} x2={chartLeftX} y2={topY + nLayers * rowH} stroke="#64748b" strokeWidth="1.2" />
        <polygon points={polyPoints} fill={mmfColor} fillOpacity="0.24" />
        <polyline points={pts.join(' ')} fill="none" stroke={mmfColor} strokeWidth="2.4" strokeLinejoin="round" />

        {/* Axis labels */}
        <text x={chartLeftX} y={topY + nLayers * rowH + 13} fill="#94a3b8" fontSize="8" fontFamily="monospace">
          0 NI
        </text>
        <text x={chartLeftX + chartW} y={topY + nLayers * rowH + 13} textAnchor="end" fill={mmfColor} fontSize="8" fontFamily="monospace">
          {maxScale}·NI (Peak H)
        </text>
        <text x="73" y={topY + nLayers * rowH + 13} textAnchor="middle" fill="#94a3b8" fontSize="8" fontFamily="monospace">
          PCB Layer Order
        </text>
      </svg>
    </div>
  );
}

// ============================================================================
// EXT-11: Power Plane DC IR Drop ("Swiss-Cheese") & Planar Transformer
// ============================================================================
export function ExtIrPlanarMagTab({ inputs, onChange, result }) {
  const setVal = (key) => (val) => onChange(key, val);
  const isPlanar = result.analysisMode === 'Planar Transformer';

  return (
    <div className="flex-1 flex flex-col gap-3">
      {/* Crisp Mode Switcher Bar (Drives Both 2D & 3D Scenes) */}
      <div className="smt-card p-2 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-1.5 flex-1">
          {['Swiss-Cheese IR Drop', 'Planar Transformer'].map((m) => {
            const active = inputs.analysisMode === m;
            return (
              <button
                key={m}
                type="button"
                onClick={() => onChange('analysisMode', m)}
                className={`flex-1 px-3 py-1.5 rounded-lg border text-[11.5px] font-mono font-semibold transition cursor-pointer ${
                  active
                    ? 'bg-[#53d1cc]/18 border-[#53d1cc] text-[#6edcd8] shadow-[0_0_14px_rgba(83,209,204,0.18)]'
                    : 'bg-[#0b1119] border-[rgba(146,165,185,0.2)] text-[#94a3b8] hover:text-white hover:border-[#ddbb83]/50'
                }`}
              >
                {m === 'Swiss-Cheese IR Drop'
                  ? 'Swiss-Cheese PDN DC IR Drop'
                  : 'Planar Transformer / Qi Coil (Dowell 1966)'}
              </button>
            );
          })}
        </div>
      </div>

      <StatusBanner status={result.status} text={result.statusText} />

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-3 items-stretch">
        {/* LEFT COLUMN: Clean FieldWidgets Inputs */}
        <div className="xl:col-span-5 flex flex-col">
          {!isPlanar ? (
            <GroupBox title="Power Plane & BGA Matrix" badge="DC PDN" className="h-full">
              <div className="grid grid-cols-2 gap-2.5">
                <NumField
                  label="Rail Voltage"
                  value={inputs.railVoltageV}
                  onChange={setVal('railVoltageV')}
                  unit="V"
                  min={0.5}
                  max={60}
                  step={0.1}
                />
                <NumField
                  label="Max IR Budget"
                  value={inputs.maxIrDropPct}
                  onChange={setVal('maxIrDropPct')}
                  unit="%"
                  min={0.5}
                  max={15}
                  step={0.5}
                />
                <NumField
                  label="Load Current"
                  value={inputs.loadCurrentAmps}
                  onChange={setVal('loadCurrentAmps')}
                  unit="A"
                  min={0.5}
                  max={300}
                  step={1}
                />
                <NumField
                  label="Perforated Span"
                  value={inputs.perforatedFracPct}
                  onChange={setVal('perforatedFracPct')}
                  unit="%"
                  min={0}
                  max={100}
                  step={5}
                />
                <NumField
                  label="Plane Length (L)"
                  value={inputs.planeLengthMm}
                  onChange={setVal('planeLengthMm')}
                  unit="mm"
                  min={2}
                  max={250}
                  step={1}
                />
                <NumField
                  label="Plane Width (W)"
                  value={inputs.planeWidthMm}
                  onChange={setVal('planeWidthMm')}
                  unit="mm"
                  min={2}
                  max={250}
                  step={1}
                />
                <NumField
                  label="Copper Weight"
                  value={inputs.planeCopperOz}
                  onChange={setVal('planeCopperOz')}
                  unit="oz"
                  min={0.5}
                  max={6}
                  step={0.5}
                />
                <NumField
                  label="Parallel Planes"
                  value={inputs.parallelPlanes}
                  onChange={setVal('parallelPlanes')}
                  unit="N"
                  min={1}
                  max={6}
                  step={1}
                />
                <NumField
                  label="BGA Ball Pitch"
                  value={inputs.bgaPitchMm}
                  onChange={setVal('bgaPitchMm')}
                  unit="mm"
                  min={0.4}
                  max={2.5}
                  step={0.05}
                />
                <NumField
                  label="Anti-Pad Void Ø"
                  value={inputs.antipadDiamMm}
                  onChange={setVal('antipadDiamMm')}
                  unit="mm"
                  min={0.1}
                  max={2.0}
                  step={0.05}
                />
                <NumField
                  label="Power Vias"
                  value={inputs.powerViaCount}
                  onChange={setVal('powerViaCount')}
                  unit="vias"
                  min={1}
                  max={200}
                  step={1}
                />
                <NumField
                  label="Via Drill Ø"
                  value={inputs.viaDrillMm}
                  onChange={setVal('viaDrillMm')}
                  unit="mm"
                  min={0.1}
                  max={0.8}
                  step={0.05}
                />
                <NumField
                  label="Barrel Plating"
                  value={inputs.viaPlatingUm}
                  onChange={setVal('viaPlatingUm')}
                  unit="µm"
                  min={10}
                  max={50}
                  step={5}
                />
                <NumField
                  label="Barrel Length"
                  value={inputs.viaLengthMm}
                  onChange={setVal('viaLengthMm')}
                  unit="mm"
                  min={0.2}
                  max={4.0}
                  step={0.1}
                />
              </div>
            </GroupBox>
          ) : (
            <GroupBox title="Planar Winding & Ferrite" badge="Dowell 1966" className="h-full">
              <div className="grid grid-cols-2 gap-2.5">
                <SelectField
                  label="Interleaving Topology"
                  value={inputs.interleaveMode}
                  onChange={setVal('interleaveMode')}
                  options={Object.values(WINDING_INTERLEAVE_MODES).map((m) => ({
                    value: m.id,
                    label: m.label,
                  }))}
                  className="col-span-2"
                />
                <NumField
                  label="Switching Frequency"
                  value={inputs.switchingFreqKhz}
                  onChange={setVal('switchingFreqKhz')}
                  unit="kHz"
                  min={20}
                  max={5000}
                  step={25}
                />
                <NumField
                  label="Winding Copper"
                  value={inputs.windingCopperOz}
                  onChange={setVal('windingCopperOz')}
                  unit="oz"
                  min={0.5}
                  max={6}
                  step={0.5}
                />
                <NumField
                  label="Layers / Winding"
                  value={inputs.layersPerWinding}
                  onChange={setVal('layersPerWinding')}
                  min={1}
                  max={8}
                  step={1}
                />
                <NumField
                  label="Turns / Layer"
                  value={inputs.turnsPerLayer}
                  onChange={setVal('turnsPerLayer')}
                  min={1}
                  max={20}
                  step={1}
                />
                <NumField
                  label="RMS Winding Current"
                  value={inputs.windingRmsAmps}
                  onChange={setVal('windingRmsAmps')}
                  unit="A"
                  min={0.1}
                  max={100}
                  step={0.5}
                />
                <NumField
                  label="Mean Turn Length"
                  value={inputs.meanTurnLengthMm}
                  onChange={setVal('meanTurnLengthMm')}
                  unit="mm"
                  min={15}
                  max={300}
                  step={5}
                />
                <NumField
                  label="Window Breadth"
                  value={inputs.windowBreadthMm}
                  onChange={setVal('windowBreadthMm')}
                  unit="mm"
                  min={2}
                  max={60}
                  step={0.5}
                />
                <NumField
                  label="Inter-Layer Insul. Gap"
                  value={inputs.insulationGapMm}
                  onChange={setVal('insulationGapMm')}
                  unit="mm"
                  min={0.05}
                  max={1.5}
                  step={0.02}
                />
                <NumField
                  label="Core Area A_e"
                  value={inputs.coreAreaMm2}
                  onChange={setVal('coreAreaMm2')}
                  unit="mm²"
                  min={10}
                  max={2000}
                  step={5}
                />
                <NumField
                  label="Core Eff. µ_eff"
                  value={inputs.coreMuEff}
                  onChange={setVal('coreMuEff')}
                  min={1}
                  max={5000}
                  step={50}
                />
              </div>
            </GroupBox>
          )}
        </div>

        {/* RIGHT COLUMN: Telemetry Readouts + Sigrity/MMF Visual (Height-Matched to Left Column) */}
        <div className="xl:col-span-7 flex flex-col">
          {!isPlanar ? (
            <GroupBox title="DC IR Drop & Via Crowding" badge={`${result.tempC.toFixed(0)}°C Cu`} className="h-full flex flex-col">
              <div className="grid grid-cols-3 gap-2">
                <ReadoutField
                  label="Total DC IR Drop"
                  value={`${result.irDropMv.toFixed(1)} mV`}
                  highlight={statusBadgeTone(result.status)}
                />
                <ReadoutField
                  label="Swiss-Cheese Factor"
                  value={`${result.swissCheesePenalty.toFixed(2)}×`}
                  highlight={result.swissCheesePenalty > 2.2 ? 'amber' : 'teal'}
                />
                <ReadoutField
                  label="Peak Via Current"
                  value={`${result.peakViaCurrentA.toFixed(2)} A`}
                  highlight={result.peakViaCurrentA > 2.2 ? 'red' : 'emerald'}
                />
                <ReadoutField
                  label="Total PDN R_DC"
                  value={`${result.rTotalPdnMohm.toFixed(2)} mΩ`}
                />
                <ReadoutField
                  label="Web Current J_max"
                  value={`${result.webCurrentDensityAMm2.toFixed(1)}`}
                  unit="A/mm²"
                  highlight={result.webCurrentDensityAMm2 > 45 ? 'red' : 'teal'}
                />
                <ReadoutField
                  label="Joule Heat Loss"
                  value={`${result.jouleLossW.toFixed(2)} W`}
                />
              </div>

              <div className="mt-2.5">
                <SwissCheesePlaneHeatmap result={result} />
              </div>

              <div className="mt-auto pt-2.5 border-t border-[rgba(146,165,185,0.14)] grid grid-cols-4 gap-1.5 text-[10px] font-mono">
                <div className="bg-[#0b1119] border border-[rgba(146,165,185,0.14)] rounded px-2 py-1 flex flex-col">
                  <span className="text-[8.5px] text-[#94a3b8] uppercase">Plane R</span>
                  <span className="text-[#edf2f7] font-semibold">{result.rPlaneMohm.toFixed(2)} mΩ</span>
                </div>
                <div className="bg-[#0b1119] border border-[rgba(146,165,185,0.14)] rounded px-2 py-1 flex flex-col">
                  <span className="text-[8.5px] text-[#94a3b8] uppercase">Via Bank R</span>
                  <span className="text-[#53d1cc] font-semibold">{result.rViaArrayMohm.toFixed(2)} mΩ</span>
                </div>
                <div className="bg-[#0b1119] border border-[rgba(146,165,185,0.14)] rounded px-2 py-1 flex flex-col">
                  <span className="text-[8.5px] text-[#94a3b8] uppercase">Web Width</span>
                  <span className="text-[#ddbb83] font-semibold">{result.ligamentWebMm.toFixed(2)} mm</span>
                </div>
                <div className="bg-[#0b1119] border border-[rgba(146,165,185,0.14)] rounded px-2 py-1 flex flex-col">
                  <span className="text-[8.5px] text-[#94a3b8] uppercase">Crowding</span>
                  <span className="text-[#f6c343] font-semibold">{result.crowdingRatio.toFixed(2)}×</span>
                </div>
              </div>
            </GroupBox>
          ) : (
            <GroupBox title="Dowell AC Loss & Magnetic MMF" badge={`m = ${result.mActive}`} className="h-full flex flex-col">
              <div className="grid grid-cols-3 gap-2">
                <ReadoutField
                  label="Dowell F_R (R_ac/R_dc)"
                  value={`${result.frActive.toFixed(2)}×`}
                  highlight={statusBadgeTone(result.status)}
                />
                <ReadoutField
                  label="Leakage Inductance"
                  value={`${result.lLeakNh.toFixed(1)} nH`}
                  highlight="teal"
                />
                <ReadoutField
                  label="AC Copper Loss"
                  value={`${result.windingLossW.toFixed(2)} W`}
                  highlight={result.windingLossW > 5 ? 'amber' : 'emerald'}
                />
                <ReadoutField
                  label="Sep / Half / Full F_R"
                  value={`${result.frSeparated.toFixed(1)} / ${result.frHalf.toFixed(1)} / ${result.frFull.toFixed(1)}×`}
                />
                <ReadoutField
                  label="Magnetizing L_m"
                  value={`${result.lmUh.toFixed(1)} µH`}
                />
                <ReadoutField
                  label="Parasitic C_ps"
                  value={`${result.cPsPf.toFixed(0)} pF`}
                />
              </div>

              <div className="mt-2.5">
                <PlanarMmfDiagram result={result} />
              </div>

              <div className="mt-auto pt-2.5 border-t border-[rgba(146,165,185,0.14)] grid grid-cols-4 gap-1.5 text-[10px] font-mono">
                <div className="bg-[#0b1119] border border-[rgba(146,165,185,0.14)] rounded px-2 py-1 flex flex-col">
                  <span className="text-[8.5px] text-[#94a3b8] uppercase">Skin δ</span>
                  <span className="text-[#53d1cc] font-semibold">{result.skinDepthUm.toFixed(0)} µm</span>
                </div>
                <div className="bg-[#0b1119] border border-[rgba(146,165,185,0.14)] rounded px-2 py-1 flex flex-col">
                  <span className="text-[8.5px] text-[#94a3b8] uppercase">Ratio Δ=h/δ</span>
                  <span className="text-[#ddbb83] font-semibold">{result.deltaRatio.toFixed(2)}</span>
                </div>
                <div className="bg-[#0b1119] border border-[rgba(146,165,185,0.14)] rounded px-2 py-1 flex flex-col">
                  <span className="text-[8.5px] text-[#94a3b8] uppercase">Coupling k</span>
                  <span className="text-[#4ade80] font-semibold">{result.couplingK.toFixed(4)}</span>
                </div>
                <div className="bg-[#0b1119] border border-[rgba(146,165,185,0.14)] rounded px-2 py-1 flex flex-col">
                  <span className="text-[8.5px] text-[#94a3b8] uppercase">Peak MMF</span>
                  <span className="text-[#edf2f7] font-semibold">{result.peakMmfUnits} NI</span>
                </div>
              </div>
            </GroupBox>
          )}
        </div>
      </div>

      {/* FULL-WIDTH BOTTOM SENSITIVITY CHART (Zero-Void Flex Stretch) */}
      {!isPlanar ? (
        <GroupBox
          title="IR Drop vs BGA Anti-Pad Diameter (Swiss-Cheese Knee)"
          badge={`Active Ø ${result.antipadDiamMm.toFixed(2)} mm · Budget ${(result.railVoltageV * result.maxIrDropPct * 10).toFixed(0)} mV`}
          className="flex-1 min-h-[225px] flex flex-col"
        >
          <div className="flex-1 min-h-[165px] w-full bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded-lg p-2 flex flex-col">
            <div className="relative flex-1 min-h-[150px] w-full">
              <div className="absolute inset-0">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={result.irSweep} margin={{ top: 8, right: 16, left: -8, bottom: 2 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.14)" />
                    <XAxis dataKey="antipadMm" tick={{ fontSize: 10, fill: '#94a3b8' }} unit=" mm" />
                    <YAxis tick={{ fontSize: 10, fill: '#94a3b8' }} unit=" mV" />
                    <Tooltip
                      contentStyle={{ background: '#0b1119', border: '1px solid rgba(146,165,185,0.28)', fontSize: '11px' }}
                    />
                    <Legend wrapperStyle={{ fontSize: '10.5px' }} />
                    <Line
                      type="monotone"
                      dataKey="irDropMv"
                      name="DC IR Drop (mV)"
                      stroke="#f59e0b"
                      strokeWidth={2.4}
                      dot={false}
                    />
                    <Line
                      type="monotone"
                      dataKey="budgetMv"
                      name="Rail Drop Budget (mV)"
                      stroke="#f44336"
                      strokeWidth={1.6}
                      strokeDasharray="4 4"
                      dot={false}
                    />
                    <ReferenceDot
                      x={Number(result.antipadDiamMm.toFixed(3))}
                      y={Number(result.irDropMv.toFixed(2))}
                      r={5}
                      fill="#53d1cc"
                      stroke="#0b1119"
                      strokeWidth={1.5}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </GroupBox>
      ) : (
        <GroupBox
          title="Dowell AC Resistance Factor F_R vs Switching Frequency"
          badge={`Active ${inputs.switchingFreqKhz} kHz · ${result.windingSeq?.join('') || 'PSPSPSPS'}`}
          className="flex-1 min-h-[225px] flex flex-col"
        >
          <div className="flex-1 min-h-[165px] w-full bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded-lg p-2 flex flex-col">
            <div className="relative flex-1 min-h-[150px] w-full">
              <div className="absolute inset-0">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={result.dowellSweep} margin={{ top: 8, right: 16, left: -10, bottom: 2 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.14)" />
                    <XAxis dataKey="fKhz" tick={{ fontSize: 10, fill: '#94a3b8' }} unit=" kHz" />
                    <YAxis tick={{ fontSize: 10, fill: '#94a3b8' }} unit="×" />
                    <Tooltip
                      contentStyle={{ background: '#0b1119', border: '1px solid rgba(146,165,185,0.28)', fontSize: '11px' }}
                    />
                    <Legend wrapperStyle={{ fontSize: '10.5px' }} />
                    <Line type="monotone" dataKey="frSeparated" name="Separated (PPPPSSSS)" stroke="#f87171" strokeWidth={2} dot={false} />
                    <Line type="monotone" dataKey="frHalf" name="Half (PPSSPPSS)" stroke="#f59e0b" strokeWidth={2} dot={false} />
                    <Line type="monotone" dataKey="frFull" name="Interleaved (PSPSPSPS)" stroke="#4ade80" strokeWidth={2.4} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </GroupBox>
      )}
    </div>
  );
}
