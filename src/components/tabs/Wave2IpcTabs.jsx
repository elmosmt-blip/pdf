// ============================================================================
// Wave 2 IPC Engineering Studio Tabs (Flagship Full-Width CAD + Recharts Edition):
//   - EXT-13: IPC-7351B SMD Land Pattern & Footprint Calculator
//   - EXT-14: IPC-2223E/F & IPC-6013E Flex & Rigid-Flex Calculator
//   - EXT-15: IPC-4101/4103/4202 Laminates, IPC-6012F Cavities & IPC-TM-650 QA
// ============================================================================
import React, { useMemo } from 'react';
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
import {
  GroupBox,
  NumField,
  SelectField,
  ReadoutField,
  ToggleSwitch,
} from '../FieldWidgets.jsx';
import {
  formatNum,
  smallLenUnit,
  toDisplaySmallLen,
  fromDisplaySmallLen,
} from '../../engine/units.js';
import {
  IPC7351_DENSITY_LEVELS,
  IPC7351_FAMILIES,
  IPC7351_PRESETS,
  IPC7351_ZERO_ORIENTATIONS,
  calcExtIpc7351LandPattern,
} from '../../engine/calculators/ext_ipc7351_land_pattern.js';
import {
  FLEX_ADHESIVE_MODES,
  FLEX_APPLICATION_MODES,
  FLEX_COPPER_FOILS,
  FLEX_TYPES,
  calcExtFlexRigidFlex,
} from '../../engine/calculators/ext_flex_rigidflex.js';
import {
  CAVITY_TYPES,
  IPC_LAMINATE_CATALOG,
} from '../../engine/calculators/ext_laminate_cavity_qa.js';

function StatusPill({ status, okText, warnText = 'DFM WARNING', failText = 'SPEC VIOLATION' }) {
  const cls =
    status === 'critical'
      ? 'bg-[#f44336]/18 text-[#fca5a5] border-[#f44336]/50'
      : status === 'warn'
      ? 'bg-[#f6c343]/18 text-[#fde68a] border-[#f6c343]/50'
      : 'bg-[#4caf50]/18 text-[#86efac] border-[#4caf50]/50';
  const label = status === 'critical' ? failText : status === 'warn' ? warnText : okText;
  return (
    <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold font-mono border shrink-0 ${cls}`}>
      {label}
    </span>
  );
}

function WarningList({ warnings }) {
  if (!warnings || warnings.length === 0) return null;
  return (
    <div className="flex flex-col gap-1.5 mt-2">
      {warnings.map((w, i) => (
        <div
          key={`${w.code}-${i}`}
          className={`px-2.5 py-1.5 rounded border text-[11px] leading-snug ${
            w.severity === 'FAIL'
              ? 'bg-[#f44336]/12 border-[#f44336]/45 text-red-200'
              : 'bg-[#ff9800]/12 border-[#ff9800]/45 text-amber-200'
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
// EXT-13 Helper: Live 2D Dimensioned IPC-7351B Footprint CAD Blueprint (SVG)
// ============================================================================
function Ipc7351FootprintBlueprint({ result }) {
  const cyL = Math.max(0.8, result.courtyardLengthMm || 3.0);
  const cyW = Math.max(0.8, result.courtyardWidthMm || 2.0);
  const scale = Math.min(230 / cyL, 102 / cyW);
  const cx = 195;
  const cy = 78;

  const drawCyL = cyL * scale;
  const drawCyW = cyW * scale;
  const drawZ = Math.max(20, (result.zMaxMm || 2.4) * scale);
  const drawG = Math.max(8, (result.gMinMm || 0.8) * scale);
  const drawPadL = Math.max(6, (result.padLengthMm || 0.8) * scale);
  const drawPadW = Math.max(4, (result.padWidthMm || 0.8) * scale);
  const drawBodyL = Math.max(14, (((result.lMinMm || 1.5) + (result.lMaxMm || 1.7)) / 2) * scale);
  const drawBodyW = Math.max(12, (result.bodyWidthMm || 0.8) * scale);
  const halfSpan = ((result.padCenterSpanMm || 1.6) * scale) / 2;
  const pitchPx = (result.pitchMm || 0.5) * scale;
  const nSide = Math.min(12, Math.max(1, result.pinsPerSide || 1));

  const cyColor =
    result.status === 'critical' ? '#f44336' : result.status === 'warn' ? '#f6c343' : '#53d1cc';
  const pin1Y = result.zeroOrientation === 'Level B' ? cy + drawCyW * 0.42 : cy - drawCyW * 0.42;

  const pads = [];
  if (result.isTwoTerminal) {
    pads.push({ x: cx - halfSpan - drawPadL / 2, y: cy - drawPadW / 2, w: drawPadL, h: drawPadW });
    pads.push({ x: cx + halfSpan - drawPadL / 2, y: cy - drawPadW / 2, w: drawPadL, h: drawPadW });
  } else {
    for (let i = 0; i < nSide; i++) {
      const off = (i - (nSide - 1) / 2) * pitchPx;
      pads.push({ x: cx - halfSpan - drawPadL / 2, y: cy + off - drawPadW / 2, w: drawPadL, h: drawPadW });
      pads.push({ x: cx + halfSpan - drawPadL / 2, y: cy + off - drawPadW / 2, w: drawPadL, h: drawPadW });
      if (result.isQuad) {
        pads.push({ x: cx + off - drawPadW / 2, y: cy - halfSpan - drawPadL / 2, w: drawPadW, h: drawPadL });
        pads.push({ x: cx + off - drawPadW / 2, y: cy + halfSpan - drawPadL / 2, w: drawPadW, h: drawPadL });
      }
    }
  }

  return (
    <div className="bg-[#080d14] border border-[rgba(146,165,185,0.2)] rounded-lg p-2.5">
      <div className="flex items-center justify-between gap-2 mb-1.5">
        <span className="text-[10px] font-mono uppercase tracking-wider text-[#ddbb83] font-semibold">
          IPC-7351B 2D Dimensioned Land Pattern Blueprint (Top View)
        </span>
        <span className="text-[10px] font-mono text-[#94a3b8]">
          {result.ipcName} · Pin 1 {result.zeroOrientation === 'Level B' ? 'Lower-Left' : 'Upper-Left'}
        </span>
      </div>
      <svg viewBox="0 0 460 156" className="w-full h-[146px] block">
        {/* PCB grid background */}
        <rect x="6" y="6" width="380" height="144" rx="5" fill="#0b1510" stroke="rgba(83,209,204,0.18)" />

        {/* Courtyard Dashed Boundary */}
        <rect
          x={cx - drawCyL / 2}
          y={cy - drawCyW / 2}
          width={drawCyL}
          height={drawCyW}
          fill="rgba(83,209,204,0.05)"
          stroke={cyColor}
          strokeWidth="1.2"
          strokeDasharray="4 3"
        />

        {/* Exposed QFN Thermal Pad */}
        {result.hasThermalPad && result.thermalPadMm > 0 && (
          <rect
            x={cx - (result.thermalPadMm * scale) / 2}
            y={cy - (result.thermalPadMm * scale) / 2}
            width={result.thermalPadMm * scale}
            height={result.thermalPadMm * scale}
            rx="1.5"
            fill="rgba(229,184,66,0.32)"
            stroke="#e5b842"
            strokeWidth="1"
          />
        )}

        {/* ENIG Copper Land Pads */}
        {pads.map((p, idx) => (
          <rect
            key={idx}
            x={p.x}
            y={p.y}
            width={p.w}
            height={p.h}
            rx="1"
            fill="rgba(229,184,66,0.78)"
            stroke="#f8e08e"
            strokeWidth="0.7"
          />
        ))}

        {/* Silkscreen Component Body Outline */}
        <rect
          x={cx - drawBodyL / 2}
          y={cy - drawBodyW / 2}
          width={drawBodyL}
          height={drawBodyW}
          fill="rgba(30,41,59,0.45)"
          stroke="#e2e8f0"
          strokeWidth="1"
        />

        {/* Zero Orientation Pin 1 Dot */}
        <circle cx={cx - drawCyL * 0.44} cy={pin1Y} r="3.6" fill="#53d1cc" stroke="#ffffff" strokeWidth="0.9" />
        <text x={cx - drawCyL * 0.44 - 16} y={pin1Y + 3} fill="#53d1cc" fontSize="8" fontFamily="monospace" fontWeight="bold">
          P1
        </text>

        {/* Z_max Top Dimension Line */}
        <line x1={cx - drawZ / 2} y1="18" x2={cx + drawZ / 2} y2="18" stroke="#53d1cc" strokeWidth="1.2" />
        <line x1={cx - drawZ / 2} y1="14" x2={cx - drawZ / 2} y2="24" stroke="#53d1cc" strokeWidth="1" />
        <line x1={cx + drawZ / 2} y1="14" x2={cx + drawZ / 2} y2="24" stroke="#53d1cc" strokeWidth="1" />
        <text x={cx} y="15" textAnchor="middle" fill="#6edcd8" fontSize="8.5" fontFamily="monospace" fontWeight="bold">
          Z_max = {result.zMaxMm.toFixed(2)} mm
        </text>

        {/* G_min Bottom Dimension Line */}
        <line x1={cx - drawG / 2} y1="140" x2={cx + drawG / 2} y2="140" stroke="#ddbb83" strokeWidth="1.2" />
        <line x1={cx - drawG / 2} y1="135" x2={cx - drawG / 2} y2="145" stroke="#ddbb83" strokeWidth="1" />
        <line x1={cx + drawG / 2} y1="135" x2={cx + drawG / 2} y2="145" stroke="#ddbb83" strokeWidth="1" />
        <text x={cx} y="148" textAnchor="middle" fill="#ddbb83" fontSize="8.5" fontFamily="monospace" fontWeight="bold">
          G_min = {result.gMinMm.toFixed(2)} mm
        </text>

        {/* Right Telemetry Legend Box */}
        <g transform="translate(394, 14)">
          <text x="0" y="10" fill="#ddbb83" fontSize="8.5" fontFamily="monospace" fontWeight="bold">RSS GOALS</text>
          <text x="0" y="26" fill="#cbd5e1" fontSize="8" fontFamily="monospace">J_T: {result.goals.jt.toFixed(2)}</text>
          <text x="0" y="39" fill="#cbd5e1" fontSize="8" fontFamily="monospace">J_H: {result.goals.jh.toFixed(2)}</text>
          <text x="0" y="52" fill="#cbd5e1" fontSize="8" fontFamily="monospace">J_S: {result.goals.js.toFixed(2)}</text>
          <line x1="0" y1="62" x2="60" y2="62" stroke="rgba(148,163,184,0.25)" />
          <text x="0" y="76" fill="#53d1cc" fontSize="8.5" fontFamily="monospace" fontWeight="bold">RSS TOL</text>
          <text x="0" y="91" fill="#94a3b8" fontSize="7.8" fontFamily="monospace">L:{result.rssL.toFixed(2)}</text>
          <text x="0" y="104" fill="#94a3b8" fontSize="7.8" fontFamily="monospace">S:{result.rssS.toFixed(2)}</text>
          <text x="0" y="117" fill="#94a3b8" fontSize="7.8" fontFamily="monospace">W:{result.rssW.toFixed(2)}</text>
          <text x="0" y="133" fill="#e5b842" fontSize="7.8" fontFamily="monospace">X:{result.xMaxMm.toFixed(2)}</text>
        </g>
      </svg>
    </div>
  );
}

// ============================================================================
// EXT-13: IPC-7351B SMD Land Pattern & Footprint Calculator
// ============================================================================
export function ExtIpc7351Tab({ inputs = {}, result, programOpts = {}, onChange }) {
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

  // Live Parametric Sweep: Fab+Place Combined Tolerance vs Land Pattern Pad Length & Mask Web
  const tolSweep = useMemo(() => {
    const tols = [0.02, 0.04, 0.06, 0.08, 0.10, 0.12, 0.15, 0.18, 0.22, 0.25];
    return tols.map((fabT) => {
      const rM = calcExtIpc7351LandPattern({ ...inputs, fabTolMm: fabT, densityLevel: 'M' });
      const rN = calcExtIpc7351LandPattern({ ...inputs, fabTolMm: fabT, densityLevel: 'N' });
      const rL = calcExtIpc7351LandPattern({ ...inputs, fabTolMm: fabT, densityLevel: 'L' });
      const cur = inputs.densityLevel === 'M' ? rM : inputs.densityLevel === 'L' ? rL : rN;
      return {
        fabTolMm: fabT,
        zMost: Number(rM.zMaxMm.toFixed(3)),
        zNom: Number(rN.zMaxMm.toFixed(3)),
        zLeast: Number(rL.zMaxMm.toFixed(3)),
        maskWeb: Number(Math.max(0, cur.adjMaskWebMm).toFixed(3)),
      };
    });
  }, [inputs]);

  return (
    <div className="flex-1 flex flex-col gap-3">
      {/* CARD 1 (Full-Width): Presets & Component Geometry */}
      <GroupBox
        title="IPC-7351B Component Geometry & RSS Tolerance Rules (mm)"
        badge={result.ipcName}
        headerRight={
          <StatusPill
            status={result.status}
            okText={`LEVEL ${result.densityLevel} · PASS`}
            warnText="MASK WEB / GAP WARN"
            failText="BRIDGING RISK"
          />
        }
      >
        <div className="flex flex-wrap items-center gap-1.5 mb-2.5 pb-2 border-b border-[rgba(146,165,185,0.14)]">
          <span className="text-[10px] font-mono uppercase tracking-wider text-slate-400 mr-1">
            Presets:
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

        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
          <SelectField
            label="Package Family (IPC-7351B Table 3)"
            value={inputs.family}
            onChange={(v) => onChange('family', v)}
            options={Object.values(IPC7351_FAMILIES).map((f) => ({ id: f.id, label: f.label }))}
            className="col-span-2 sm:col-span-3"
          />
          <div className="col-span-2 sm:col-span-3 grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            <SelectField
              label="Density Level (A / B / C)"
              value={inputs.densityLevel}
              onChange={(v) => onChange('densityLevel', v)}
              options={IPC7351_DENSITY_LEVELS}
            />
            <SelectField
              label="Zero Orientation (Pin 1)"
              value={inputs.zeroOrientation || 'Level A'}
              onChange={(v) => onChange('zeroOrientation', v)}
              options={IPC7351_ZERO_ORIENTATIONS}
            />
          </div>
          <NumField label="L min (Overall)" value={inputs.lMinMm} onChange={(v) => onChange('lMinMm', v)} unit="mm" step={0.05} />
          <NumField label="L max (Overall)" value={inputs.lMaxMm} onChange={(v) => onChange('lMaxMm', v)} unit="mm" step={0.05} />
          <NumField label="Body Width" value={inputs.bodyWidthMm} onChange={(v) => onChange('bodyWidthMm', v)} unit="mm" step={0.05} />
          <NumField label="T min (Lead Len)" value={inputs.tMinMm} onChange={(v) => onChange('tMinMm', v)} unit="mm" step={0.05} />
          <NumField label="T max (Lead Len)" value={inputs.tMaxMm} onChange={(v) => onChange('tMaxMm', v)} unit="mm" step={0.05} />
          <NumField label="Height max" value={inputs.heightMaxMm} onChange={(v) => onChange('heightMaxMm', v)} unit="mm" step={0.05} />
          <NumField label="W min (Lead Wid)" value={inputs.wMinMm} onChange={(v) => onChange('wMinMm', v)} unit="mm" step={0.02} />
          <NumField label="W max (Lead Wid)" value={inputs.wMaxMm} onChange={(v) => onChange('wMaxMm', v)} unit="mm" step={0.02} />
          <NumField label="PCB Fab Tol (F)" value={inputs.fabTolMm} onChange={(v) => onChange('fabTolMm', v)} unit="mm" step={0.01} />
          <NumField label="Placement Tol (P)" value={inputs.placeTolMm ?? 0.05} onChange={(v) => onChange('placeTolMm', v)} unit="mm" step={0.01} />
          <NumField label="Mask Expansion" value={inputs.maskExpansionMm} onChange={(v) => onChange('maskExpansionMm', v)} unit="mm" step={0.01} />
          {!result.isTwoTerminal && (
            <>
              <NumField label="Lead Pitch (e)" value={inputs.pitchMm} onChange={(v) => onChange('pitchMm', v)} unit="mm" step={0.05} />
              <NumField label="Pin Count" value={inputs.pinCount} onChange={(v) => onChange('pinCount', v)} step={2} />
            </>
          )}
          {inputs.family === 'qfn_dfn' && (
            <div className="col-span-2 sm:col-span-3 flex flex-wrap items-center gap-4 pt-1 border-t border-[rgba(146,165,185,0.12)]">
              <ToggleSwitch
                label="Exposed Thermal Pad (Window-Pane Paste)"
                checked={Boolean(inputs.hasThermalPad)}
                onChange={(v) => onChange('hasThermalPad', v)}
              />
              {inputs.hasThermalPad && (
                <NumField
                  label="Thermal Pad □"
                  value={inputs.thermalPadMm}
                  onChange={(v) => onChange('thermalPadMm', v)}
                  unit="mm"
                  step={0.1}
                  className="w-36"
                />
              )}
            </div>
          )}
        </div>
      </GroupBox>

      {/* CARD 2 (Full-Width): RSS Outputs + 2D Footprint CAD Blueprint */}
      <GroupBox title="IPC-7351B RSS Land Pattern Synthesis & 2D Blueprint" badge={`CY Excess ${result.courtyardExcessMm.toFixed(2)} mm`}>
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 mb-2.5">
          <ReadoutField label="Z_max (Outer Span)" value={result.zMaxMm} decimals={2} unit="mm" sep={sep} highlight="emerald" />
          <ReadoutField label="G_min (Inner Gap)" value={result.gMinMm} decimals={2} unit="mm" sep={sep} highlight="emerald" />
          <ReadoutField label="X_max (Pad Width)" value={result.xMaxMm} decimals={2} unit="mm" sep={sep} highlight="emerald" />
          <ReadoutField
            label="Pad Size (L × W mm)"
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
          <ReadoutField
            label="Adj. Solder Mask Web"
            value={result.adjMaskWebMm}
            decimals={3}
            unit="mm"
            sep={sep}
            highlight={result.adjMaskWebMm < 0.10 ? 'amber' : 'emerald'}
          />
          <ReadoutField
            label="Zero Orientation"
            rawText={result.zeroOrientation === 'Level B' ? 'Level B (LL)' : 'Level A (UL)'}
          />
        </div>

        <Ipc7351FootprintBlueprint result={result} />

        {result.hasThermalPad && (
          <div className="mt-2 px-2.5 py-1.5 rounded bg-[#0b1119] border border-[rgba(146,165,185,0.16)] text-[11px] font-mono text-slate-300">
            <span className="text-slate-400">QFN Thermal Pad Paste: </span>
            <span className="text-[#53d1cc]">
              {result.epWindowGrid}×{result.epWindowGrid} Window-Pane (~{result.epPasteCoveragePct}% cov) · Clear {formatNum(result.epClearanceToLeadsMm, 2, sep)} mm to perimeter leads
            </span>
          </div>
        )}
        <WarningList warnings={result.warnings} />
      </GroupBox>

      {/* CARD 3 (Flex-1 Stretched): Live Recharts Density M/N/L & Mask Web Sensitivity */}
      <GroupBox
        title="IPC-7351B Density Level (M / N / L) Outer Span Z_max & Residual Mask Dam vs Fab Tolerance (F)"
        badge={`Active F = ${Number(inputs.fabTolMm ?? 0.1).toFixed(2)} mm`}
        className="flex-1 min-h-[225px] flex flex-col"
      >
        <div className="flex-1 min-h-[168px] w-full bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded-lg p-2 flex flex-col">
          <div className="relative flex-1 min-h-[152px] w-full">
            <div className="absolute inset-0">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={tolSweep} margin={{ top: 8, right: 16, left: -10, bottom: 2 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(146,165,185,0.14)" />
                  <XAxis
                    dataKey="fabTolMm"
                    type="number"
                    domain={[0.02, 0.25]}
                    unit="mm"
                    tick={{ fill: '#94a3b8', fontSize: 10 }}
                  />
                  <YAxis yAxisId="left" unit="mm" domain={['auto', 'auto']} tick={{ fill: '#53d1cc', fontSize: 10 }} />
                  <YAxis yAxisId="right" orientation="right" unit="mm" domain={[0, 'auto']} tick={{ fill: '#ddbb83', fontSize: 10 }} />
                  <Tooltip
                    contentStyle={{ backgroundColor: '#10161e', borderColor: 'rgba(146,165,185,0.28)', fontSize: 11 }}
                    labelFormatter={(v) => `PCB Fab Tolerance F = ${v} mm`}
                  />
                  <Legend wrapperStyle={{ fontSize: 10 }} />
                  <ReferenceLine
                    yAxisId="right"
                    y={0.10}
                    stroke="#f59e0b"
                    strokeDasharray="4 3"
                    label={{ value: 'Min Dam 0.10 mm', fill: '#f59e0b', fontSize: 9.5, position: 'insideBottomRight' }}
                  />
                  <Line yAxisId="left" type="monotone" dataKey="zMost" name="Z_max Level A (M)" stroke="#6edcd8" strokeWidth={1.8} strokeDasharray="4 2" dot={false} />
                  <Line yAxisId="left" type="monotone" dataKey="zNom" name="Z_max Level B (N)" stroke="#53d1cc" strokeWidth={2.4} dot={false} />
                  <Line yAxisId="left" type="monotone" dataKey="zLeast" name="Z_max Level C (L)" stroke="#38bdf8" strokeWidth={1.6} strokeDasharray="2 2" dot={false} />
                  <Line yAxisId="right" type="monotone" dataKey="maskWeb" name="Residual Mask Web (mm)" stroke="#ddbb83" strokeWidth={2} dot={false} />
                  <ReferenceDot
                    yAxisId="left"
                    x={Number(inputs.fabTolMm ?? 0.1)}
                    y={Number(result.zMaxMm.toFixed(3))}
                    r={4.5}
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

// ============================================================================
// EXT-14 Helper: Dual-Panel Flex Stackup Breakdown + Neutral-Axis Bend SVG
// ============================================================================
function FlexStackupBendDiagram({ result }) {
  const tot = Math.max(1, result.totalFlexThicknessUm || 160);
  const covUm = (result.coverlayPiUm || 25) + (result.coverlayAdhUm || 25);
  const cuUm = result.totalCopperUm || 35;
  const piUm = result.totalPiCoreUm || 25;
  const adhUm = result.totalBaseAdhUm || 0;

  // Normalized visual heights summing to 96 px inside left stackup column
  const H = 96;
  const segs = [
    { label: `Top Coverlay (${covUm.toFixed(0)} µm)`, h: (covUm / tot) * H, fill: '#b45309', stroke: '#f59e0b' },
    { label: `Cu Foil ×${result.copperLayerCount} (${cuUm.toFixed(0)} µm)`, h: (cuUm / tot) * H, fill: '#d97b38', stroke: '#fbbf24' },
    { label: `PI Core (${piUm.toFixed(0)} µm)`, h: (piUm / tot) * H, fill: '#d97706', stroke: '#fde68a' },
    ...(adhUm > 0 ? [{ label: `Bondply / Adh (${adhUm.toFixed(0)} µm)`, h: (adhUm / tot) * H, fill: '#78350f', stroke: '#f59e0b' }] : []),
    { label: `Bot Coverlay (${covUm.toFixed(0)} µm)`, h: (covUm / tot) * H, fill: '#b45309', stroke: '#f59e0b' },
  ];

  const rOk = result.bendRadiusOk;
  const strainColor = !result.strainOk ? '#f44336' : !rOk ? '#f6c343' : '#34d399';
  let curY = 24;

  return (
    <div className="bg-[#080d14] border border-[rgba(146,165,185,0.2)] rounded-lg p-2.5">
      <div className="flex items-center justify-between gap-2 mb-1.5">
        <span className="text-[10px] font-mono uppercase tracking-wider text-[#ddbb83] font-semibold">
          IPC-2223 Stackup Cross-Section &amp; Neutral-Axis Strain Profile
        </span>
        <span className="text-[10px] font-mono text-[#94a3b8]">
          t = {tot.toFixed(0)} µm · R/t = {result.bendRatioActual.toFixed(1)}× (Min {result.minRadiusMultiplier}×)
        </span>
      </div>
      <svg viewBox="0 0 460 136" className="w-full h-[132px] block">
        {/* PANEL A: Layer Stackup Thickness Breakdown */}
        <text x="108" y="13" textAnchor="middle" fill="#94a3b8" fontSize="8.5" fontFamily="monospace" fontWeight="bold">
          A. LAYER STACKUP (t = {tot.toFixed(0)} µm)
        </text>
        {segs.map((s, idx) => {
          const y0 = curY;
          const drawH = Math.max(10, s.h);
          curY += drawH;
          return (
            <g key={idx}>
              <rect x="14" y={y0} width="84" height={drawH} fill={s.fill} stroke={s.stroke} strokeWidth="0.7" />
              <line x1="98" y1={y0 + drawH / 2} x2="108" y2={y0 + drawH / 2} stroke="rgba(148,163,184,0.45)" strokeWidth="0.8" />
              <text x="112" y={y0 + drawH / 2 + 3} fill="#cbd5e1" fontSize="8" fontFamily="monospace">
                {s.label}
              </text>
            </g>
          );
        })}
        {/* Neutral Axis dashed line through middle of stack */}
        <line x1="8" y1="72" x2="104" y2="72" stroke="#53d1cc" strokeWidth="1.2" strokeDasharray="3 2" />
        <text x="14" y="131" fill="#53d1cc" fontSize="7.8" fontFamily="monospace">
          --- Neutral Bend Axis (ε = 0)
        </text>

        {/* Divider */}
        <line x1="234" y1="12" x2="234" y2="130" stroke="rgba(148,163,184,0.2)" strokeDasharray="3 3" />

        {/* PANEL B: U-Fold Bend Geometry & Tensile/Compressive Strain */}
        <text x="348" y="13" textAnchor="middle" fill="#94a3b8" fontSize="8.5" fontFamily="monospace" fontWeight="bold">
          B. BEND ARC &amp; STRAIN (θ = {result.bendAngleDeg}°)
        </text>

        {/* Horizontal base arm & curved U-bend */}
        <path
          d="M 254 102 L 352 102 A 36 36 0 0 0 352 30 L 254 30"
          fill="none"
          stroke="#c96a14"
          strokeWidth="12"
          strokeLinecap="butt"
        />
        {/* Outer-fiber tensile strain highlight arc */}
        <path
          d="M 352 108 A 42 42 0 0 0 352 24"
          fill="none"
          stroke={strainColor}
          strokeWidth="2.8"
        />
        {/* Neutral axis centerline */}
        <path
          d="M 254 102 L 352 102 A 36 36 0 0 0 352 30 L 254 30"
          fill="none"
          stroke="#53d1cc"
          strokeWidth="1.2"
          strokeDasharray="4 3"
        />
        {/* Rigid or Stiffener end blocks */}
        <rect
          x="246"
          y={result.flexType === 'Type 4' ? 92 : 108}
          width="48"
          height={result.flexType === 'Type 4' ? 20 : 8}
          rx="2"
          fill={result.flexType === 'Type 4' ? '#165336' : '#3b2b1a'}
          stroke="#94a3b8"
          strokeWidth="0.9"
        />
        <rect
          x="246"
          y={result.flexType === 'Type 4' ? 20 : 16}
          width="48"
          height={result.flexType === 'Type 4' ? 20 : 8}
          rx="2"
          fill={result.flexType === 'Type 4' ? '#165336' : '#3b2b1a'}
          stroke="#94a3b8"
          strokeWidth="0.9"
        />

        {/* Bend Radius R arrow */}
        <circle cx="352" cy="66" r="2.2" fill="#53d1cc" />
        <line x1="352" y1="66" x2="379" y2="50" stroke="#53d1cc" strokeWidth="1.3" />
        <text x="348" y="69" textAnchor="end" fill="#6edcd8" fontSize="8.5" fontFamily="monospace" fontWeight="bold">
          R={result.bendRadiusMm.toFixed(1)}mm
        </text>
        <text x="398" y="54" fill={strainColor} fontSize="8" fontFamily="monospace" fontWeight="bold">
          +ε {result.cuStrainPct.toFixed(2)}%
        </text>
        <text x="398" y="66" fill="#94a3b8" fontSize="7.5" fontFamily="monospace">
          Lim ≤{result.maxCuStrainLimitPct}%
        </text>
        <text x="398" y="82" fill="#ddbb83" fontSize="7.8" fontFamily="monospace">
          Rmin {result.minBendRadiusMm.toFixed(2)}
        </text>

        {/* Via-to-bend keepout callout */}
        <line x1="296" y1="118" x2="352" y2="118" stroke="#ddbb83" strokeWidth="1" />
        <text x="324" y="130" textAnchor="middle" fill="#ddbb83" fontSize="7.8" fontFamily="monospace">
          Via Keepout {result.viaToBendMm.toFixed(1)} mm (≥{result.minViaToBendMm.toFixed(2)})
        </text>
      </svg>
    </div>
  );
}

// ============================================================================
// EXT-14: IPC-2223E/F & IPC-6013E Flex & Rigid-Flex Calculator
// ============================================================================
export function ExtFlexRigidFlexTab({ inputs = {}, result, programOpts = {}, onChange }) {
  const sep = programOpts.decimalSeparator || '.';

  const handleTypeChange = (ft) => {
    const spec = FLEX_TYPES.find((t) => t.id === ft);
    onChange({
      flexType: ft,
      copperLayerCount: spec ? spec.defaultLayers : inputs.copperLayerCount,
    });
  };

  // Live Recharts Engineering Sweep: Copper Bending Strain ε (%) & Flex Life vs Bend Radius R (mm)
  const radiusSweep = useMemo(() => {
    const rMin = Math.max(0.4, result.minBendRadiusMm || 2.0);
    const rMax = Math.max(rMin * 2.6, (inputs.bendRadiusMm || 3.0) * 1.65, 4.0);
    const rLo = Math.max(0.25, Math.min(rMin * 0.35, (inputs.bendRadiusMm || 3.0) * 0.5));
    const pts = [];
    const steps = 18;
    for (let i = 0; i <= steps; i++) {
      const rVal = rLo + ((rMax - rLo) * i) / steps;
      const calc = calcExtFlexRigidFlex({ ...inputs, bendRadiusMm: rVal });
      pts.push({
        rMm: Number(rVal.toFixed(2)),
        cuStrainPct: Number(calc.cuStrainPct.toFixed(3)),
        logCycles: Number(Math.log10(Math.max(10, calc.estFlexCycles)).toFixed(2)),
        cycles: calc.estFlexCycles,
      });
    }
    return pts;
  }, [inputs, result.minBendRadiusMm]);

  return (
    <div className="flex-1 flex flex-col gap-3">
      {/* CARD 1 (Full-Width): Flex / Rigid-Flex Stackup & Bend Geometry */}
      <GroupBox
        title="IPC-2223E/F & IPC-6013E Flex / Rigid-Flex Stackup & Bend Geometry"
        badge={`${result.flexType} · ${result.applicationMode}`}
        headerRight={
          <StatusPill
            status={result.status}
            okText={`R/t = ${result.bendRatioActual.toFixed(1)}× · PASS`}
            warnText="PLATING / DFM WARN"
            failText="BEND / STRAIN FAIL"
          />
        }
      >
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
          <SelectField
            label="IPC-6013E Construction Type"
            value={inputs.flexType}
            onChange={handleTypeChange}
            options={FLEX_TYPES}
            className="col-span-2"
          />
          <SelectField
            label="IPC-6013E Class"
            value={inputs.ipcClass}
            onChange={(v) => onChange('ipcClass', v)}
            options={['Class 2', 'Class 3']}
          />

          <SelectField
            label="Application Mode (IPC-2223E/F)"
            value={inputs.applicationMode}
            onChange={(v) => onChange('applicationMode', v)}
            options={FLEX_APPLICATION_MODES}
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
            label="Copper Foil Ductility (RA vs ED)"
            value={inputs.copperFoilType}
            onChange={(v) => onChange('copperFoilType', v)}
            options={FLEX_COPPER_FOILS}
            className="col-span-2"
          />
          <NumField
            label="Copper Weight"
            value={inputs.copperWeightOz}
            onChange={(v) => onChange('copperWeightOz', v)}
            unit="oz"
            step={0.25}
          />

          <SelectField
            label="Base Laminate Adhesive"
            value={inputs.adhesiveMode}
            onChange={(v) => onChange('adhesiveMode', v)}
            options={FLEX_ADHESIVE_MODES}
            className="col-span-2"
          />
          <NumField
            label="Via-to-Bend Keepout"
            value={inputs.viaToBendMm}
            onChange={(v) => onChange('viaToBendMm', v)}
            unit="mm"
            step={0.25}
          />

          <NumField label="Design Bend Radius (R)" value={inputs.bendRadiusMm} onChange={(v) => onChange('bendRadiusMm', v)} unit="mm" step={0.5} />
          <NumField label="Bend Angle (θ)" value={inputs.bendAngleDeg} onChange={(v) => onChange('bendAngleDeg', v)} unit="deg" step={15} />
          <NumField label="PI Core Thickness" value={inputs.polyimideCoreUm} onChange={(v) => onChange('polyimideCoreUm', v)} unit="µm" step={12.5} />

          <NumField label="Coverlay PI" value={inputs.coverlayPiUm} onChange={(v) => onChange('coverlayPiUm', v)} unit="µm" step={12.5} />
          <NumField label="Coverlay Adhesive" value={inputs.coverlayAdhUm} onChange={(v) => onChange('coverlayAdhUm', v)} unit="µm" step={5} />
          <NumField label="PTH Wall Plating" value={inputs.pthWallPlatingUm} onChange={(v) => onChange('pthWallPlatingUm', v)} unit="µm" step={1} />

          <NumField label="Surface Cu Wrap" value={inputs.cuWrapUm} onChange={(v) => onChange('cuWrapUm', v)} unit="µm" step={1} />
          {inputs.flexType === 'Type 4' && (
            <NumField label="Rigid Thickness" value={inputs.rigidBoardThicknessMm} onChange={(v) => onChange('rigidBoardThicknessMm', v)} unit="mm" step={0.2} />
          )}
        </div>

        {(result.copperLayerCount >= 3 || inputs.flexType === 'Type 4') && (
          <div className="flex flex-wrap items-center gap-4 mt-2.5 pt-2 border-t border-[rgba(146,165,185,0.14)]">
            {result.copperLayerCount >= 3 && (
              <ToggleSwitch
                label="Unbonded Air-Gap (Bookbinder Construction)"
                checked={Boolean(inputs.unbondedAirGap)}
                onChange={(v) => onChange('unbondedAirGap', v)}
              />
            )}
            {inputs.flexType === 'Type 4' && (
              <ToggleSwitch
                label="Low-Tg Rigid > 1.5 mm (IPC-6013E 35 µm PTH)"
                checked={Boolean(inputs.lowTgRigid)}
                onChange={(v) => onChange('lowTgRigid', v)}
              />
            )}
          </div>
        )}
      </GroupBox>

      {/* CARD 2 (Full-Width): Mechanical Strain, Stackup Diagram & IPC-6013E Plating Audit */}
      <GroupBox title="IPC-2223E/F Bending Strain, Stackup Cross-Section & IPC-6013E Plating Audit" badge={`t = ${formatNum(result.totalFlexThicknessUm, 0, sep)} µm`}>
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 mb-2.5">
          <ReadoutField
            label="Total Flex Thickness"
            rawText={`${formatNum(result.totalFlexThicknessUm, 0, sep)} µm (${formatNum(result.totalFlexThicknessMils, 2, sep)} mil)`}
            highlight="emerald"
          />
          <ReadoutField
            label={`Min Bend Radius (${result.minRadiusMultiplier}×t)`}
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
            label="Est. Flex Endurance"
            rawText={
              result.estFlexCycles >= 1e6
                ? `${(result.estFlexCycles / 1e6).toFixed(1)}M+ cyc`
                : `${result.estFlexCycles.toLocaleString()} cyc`
            }
            highlight="gold"
          />
          <ReadoutField label="Neutral-Axis Arc Len" value={result.bendArcLengthMm} decimals={2} unit="mm" sep={sep} />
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

        <FlexStackupBendDiagram result={result} />

        <div className="mt-2.5 px-2.5 py-2 rounded bg-[#0b1119] border border-[rgba(146,165,185,0.16)]">
          <div className="text-[10.5px] font-mono text-[#53d1cc] font-semibold mb-1">
            {result.ipc6013eRule}
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-x-4 gap-y-0.5 text-[10.5px] text-slate-300">
            {result.dfmChecklist.map((item, idx) => (
              <div key={idx} className="leading-snug">• {item}</div>
            ))}
          </div>
        </div>

        <WarningList warnings={result.warnings} />
      </GroupBox>

      {/* CARD 3 (Flex-1 Stretched): Live Recharts Bending Strain & Flex Endurance vs Bend Radius */}
      <GroupBox
        title="Copper Bending Strain ε (%) & Log₁₀ Flex Life vs Design Bend Radius R (mm)"
        badge={`IPC-2223 R_min = ${formatNum(result.minBendRadiusMm, 2, sep)} mm`}
        className="flex-1 min-h-[230px] flex flex-col"
      >
        <div className="flex-1 min-h-[172px] w-full bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded-lg p-2 flex flex-col">
          <div className="relative flex-1 min-h-[156px] w-full">
            <div className="absolute inset-0">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={radiusSweep} margin={{ top: 8, right: 16, left: -10, bottom: 2 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(146,165,185,0.14)" />
                  <XAxis
                    dataKey="rMm"
                    type="number"
                    domain={['dataMin', 'dataMax']}
                    unit=" mm"
                    tick={{ fill: '#94a3b8', fontSize: 10 }}
                  />
                  <YAxis yAxisId="left" unit="%" domain={[0, 'auto']} tick={{ fill: '#53d1cc', fontSize: 10 }} />
                  <YAxis yAxisId="right" orientation="right" domain={[1, 8]} tickFormatter={(v) => `10^${v}`} tick={{ fill: '#ddbb83', fontSize: 10 }} />
                  <Tooltip
                    contentStyle={{ backgroundColor: '#10161e', borderColor: 'rgba(146,165,185,0.28)', fontSize: 11 }}
                    labelFormatter={(r) => `Bend Radius R = ${r} mm`}
                    formatter={(val, name, props) =>
                      name.includes('Life')
                        ? [`${Number(props.payload.cycles).toLocaleString()} cycles (10^${val})`, 'Est. Flex Endurance']
                        : [`${val}%`, name]
                    }
                  />
                  <Legend wrapperStyle={{ fontSize: 10 }} />
                  <ReferenceLine
                    yAxisId="left"
                    x={Number(result.minBendRadiusMm.toFixed(2))}
                    stroke="#f43f5e"
                    strokeDasharray="4 3"
                    label={{ value: `R_min ${result.minBendRadiusMm.toFixed(2)}mm`, fill: '#f43f5e', fontSize: 9.5, position: 'insideTopRight' }}
                  />
                  {result.maxCuStrainLimitPct <= 10 && (
                    <ReferenceLine
                      yAxisId="left"
                      y={result.maxCuStrainLimitPct}
                      stroke="#f59e0b"
                      strokeDasharray="3 3"
                      label={{ value: `Max ε ${result.maxCuStrainLimitPct}%`, fill: '#f59e0b', fontSize: 9.5, position: 'insideTopLeft' }}
                    />
                  )}
                  <Line yAxisId="left" type="monotone" dataKey="cuStrainPct" name="Cu Strain ε (%)" stroke="#53d1cc" strokeWidth={2.3} dot={false} />
                  <Line yAxisId="right" type="monotone" dataKey="logCycles" name="Est. Flex Life (Cycles)" stroke="#ddbb83" strokeWidth={2} dot={false} />
                  <ReferenceDot
                    yAxisId="left"
                    x={Number(inputs.bendRadiusMm)}
                    y={Number(result.cuStrainPct.toFixed(3))}
                    r={4.5}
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

// ============================================================================
// EXT-15 Helper: 2D Dimensioned IPC-6012F §3.3.10 Cavity Cross-Section (SVG)
// ============================================================================
function CavityCrossSectionBlueprint({ result }) {
  const H = Math.max(20, result.boardThicknessMils || 62);
  const D = Math.min(H - 4, Math.max(4, result.cavityDepthMils || 24));
  const floorPx = Math.max(12, ((H - D) / H) * 74);
  const cavPx = Math.max(16, 74 - floorPx);
  const boardTopY = 34;
  const floorTopY = boardTopY + cavPx;
  const boardBotY = boardTopY + 74;

  const pthOk = (result.pthKeepoutMils || 35) >= 30;
  const trOk = (result.traceKeepoutMils || 25) >= 20;
  const flOk = (result.remainingFloorMils || 38) >= 15;
  const hasPlatedFloor = result.cavityType === 'Type 2' || result.cavityType === 'Type 3';
  const hasPlatedWalls = result.cavityType === 'Type 3';

  return (
    <div className="bg-[#080d14] border border-[rgba(146,165,185,0.2)] rounded-lg p-2.5 mb-2.5">
      <div className="flex items-center justify-between gap-2 mb-1.5">
        <span className="text-[10px] font-mono uppercase tracking-wider text-[#ddbb83] font-semibold">
          IPC-6012F §3.3.10 Cross-Section &amp; Keepout Clearances ({result.cavityType})
        </span>
        <span className="text-[10px] font-mono text-[#94a3b8]">
          Depth {D.toFixed(1)} ± {result.depthTolMils} mil · Floor {result.remainingFloorMils.toFixed(1)} mil
        </span>
      </div>
      <svg viewBox="0 0 460 132" className="w-full h-[126px] block">
        {/* PCB Left & Right Solid Shoulders + Continuous Floor */}
        <path
          d={`M 38 ${boardTopY} L 154 ${boardTopY} L 154 ${floorTopY} L 306 ${floorTopY} L 306 ${boardTopY} L 422 ${boardTopY} L 422 ${boardBotY} L 38 ${boardBotY} Z`}
          fill="#2d3b22"
          stroke="#4ade80"
          strokeOpacity="0.65"
          strokeWidth="1.2"
        />
        {/* Top LPI green mask strips */}
        <rect x="38" y={boardTopY - 3} width="116" height="3.5" fill="#1b6d3c" />
        <rect x="306" y={boardTopY - 3} width="116" height="3.5" fill="#1b6d3c" />
        {/* Bottom copper ground plane */}
        <rect x="38" y={boardBotY} width="384" height="3.5" fill="#d97b38" />

        {/* Type 2/3 ENIG Plated Floor & Sidewalls */}
        {hasPlatedFloor && (
          <rect x="155" y={floorTopY - 3} width="150" height="3.5" fill="#e5b842" />
        )}
        {hasPlatedWalls && (
          <>
            <rect x="153.5" y={boardTopY} width="3.5" height={cavPx} fill="#e5b842" />
            <rect x="303" y={boardTopY} width="3.5" height={cavPx} fill="#e5b842" />
          </>
        )}

        {/* Recessed RF MMIC Die + Gold Wirebonds to Top Shelf Pads */}
        <rect x="190" y={floorTopY - 19} width="80" height="16" rx="1.5" fill="#1e293b" stroke="#94a3b8" strokeWidth="1" />
        <text x="230" y={floorTopY - 8} textAnchor="middle" fill="#cbd5e1" fontSize="7.5" fontFamily="monospace">
          RF MMIC DIE
        </text>
        <path d={`M 194 ${floorTopY - 19} Q 168 ${boardTopY - 18} 136 ${boardTopY - 3}`} fill="none" stroke="#e5b842" strokeWidth="1.5" />
        <path d={`M 266 ${floorTopY - 19} Q 292 ${boardTopY - 18} 324 ${boardTopY - 3}`} fill="none" stroke="#e5b842" strokeWidth="1.5" />

        {/* Top Traces stopping at Trace Keepout (≥20 mil) */}
        <rect x="98" y={boardTopY - 5} width="38" height="3" fill={trOk ? '#ddbb83' : '#f44336'} />
        <rect x="324" y={boardTopY - 5} width="38" height="3" fill={trOk ? '#ddbb83' : '#f44336'} />

        {/* Perimeter PTH Vias at PTH Keepout (≥30 mil) */}
        {[82, 378].map((vx) => (
          <g key={vx}>
            <rect x={vx - 6} y={boardTopY - 4} width="12" height={74 + 8} fill="#d97b38" />
            <rect x={vx - 3} y={boardTopY - 4} width="6" height={74 + 8} fill="#080d14" />
            <rect x={vx - 9} y={boardTopY - 5} width="18" height="3" fill="#e5b842" />
          </g>
        ))}

        {/* Keepout Dimension Brackets */}
        <line x1="88" y1="18" x2="154" y2="18" stroke={pthOk ? '#53d1cc' : '#f44336'} strokeWidth="1.2" />
        <text x="121" y="14" textAnchor="middle" fill={pthOk ? '#6edcd8' : '#fca5a5'} fontSize="8" fontFamily="monospace" fontWeight="bold">
          PTH {result.pthKeepoutMils}m (≥30)
        </text>
        <line x1="306" y1="18" x2="348" y2="18" stroke={trOk ? '#ddbb83' : '#f44336'} strokeWidth="1.2" />
        <text x="336" y="14" textAnchor="middle" fill={trOk ? '#ddbb83' : '#fca5a5'} fontSize="8" fontFamily="monospace" fontWeight="bold">
          Tr {result.traceKeepoutMils}m (≥20)
        </text>

        {/* Right Side Depth D & Floor F Callouts */}
        <line x1="432" y1={boardTopY} x2="432" y2={floorTopY} stroke="#53d1cc" strokeWidth="1.3" />
        <text x="437" y={boardTopY + cavPx / 2 + 3} fill="#53d1cc" fontSize="8" fontFamily="monospace">
          D={D.toFixed(0)}
        </text>
        <line x1="432" y1={floorTopY} x2="432" y2={boardBotY} stroke={flOk ? '#4ade80' : '#f44336'} strokeWidth="1.3" />
        <text x="437" y={floorTopY + floorPx / 2 + 3} fill={flOk ? '#4ade80' : '#fca5a5'} fontSize="8" fontFamily="monospace">
          F={result.remainingFloorMils.toFixed(0)}
        </text>

        {/* Bottom total thickness caption */}
        <text x="230" y="124" textAnchor="middle" fill="#94a3b8" fontSize="8" fontFamily="monospace">
          Total PCB H = {H.toFixed(1)} mil · Milling Corner Radius R_c = {result.cornerRadiusMils} mil (≥20 mil)
        </text>
      </svg>
    </div>
  );
}

// ============================================================================
// EXT-15 Helper: Compact QA Tolerance Gauge Bar
// ============================================================================
function QaToleranceGauge({ label, actualText, ratio, pass }) {
  const pct = Math.min(100, Math.max(4, ratio * 100));
  const barCol = !pass ? 'bg-[#f44336]' : ratio > 0.78 ? 'bg-[#f6c343]' : 'bg-[#53d1cc]';
  return (
    <div className="bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded-lg px-2.5 py-2">
      <div className="flex items-center justify-between gap-2 text-[10.5px] font-mono mb-1">
        <span className="text-slate-300">{label}</span>
        <span className={pass ? 'text-[#53d1cc] font-bold' : 'text-[#fca5a5] font-bold'}>
          {actualText} · {pass ? 'PASS' : 'FAIL'}
        </span>
      </div>
      <div className="w-full h-1.5 rounded-full bg-[#16202e] overflow-hidden">
        <div className={`h-full rounded-full transition-all ${barCol}`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}

// ============================================================================
// EXT-15: IPC-4101/4103/4202 Laminates, IPC-6012F Cavities & IPC-TM-650 QA
// ============================================================================
export function ExtLaminateCavityQaTab({ inputs = {}, result, globalOpts = {}, programOpts = {}, onChange }) {
  const sep = programOpts.decimalSeparator || '.';
  const units = globalOpts.units || 'Imperial';
  const sUnit = smallLenUnit(units);
  const sub = result.activeSubtab || 'Laminates';

  // Live Recharts Curve 1 (Laminates): Bilinear Z-Axis CTE Expansion ΔZ(%) vs Temp (25°C -> 280°C)
  const cteCurve = useMemo(() => {
    const sel = result.selectedLaminate;
    const fr4Std = IPC_LAMINATE_CATALOG[0]; // IPC-4101/21 baseline comparison
    const temps = [25, 50, 75, 100, 125, 130, 150, 175, 180, 190, 210, 230, 250, 260, 280];
    const uniqueTemps = Array.from(new Set([...temps, sel.tgC, result.reflowTempC])).sort((a, b) => a - b);

    const calcZ = (mat, T) => {
      const dT1 = Math.max(0, Math.min(T, mat.tgC) - 25);
      const dT2 = Math.max(0, T - mat.tgC);
      return Number(((dT1 * mat.cteZ1Ppm + dT2 * mat.cteZ2Ppm) * 1e-4).toFixed(3));
    };

    return uniqueTemps.map((T) => ({
      tempC: T,
      selZ: calcZ(sel, T),
      fr4Z: calcZ(fr4Std, T),
      cuZ: Number(((Math.max(0, T - 25) * 17) * 1e-4).toFixed(3)),
    }));
  }, [result.selectedLaminate, result.reflowTempC]);

  // Live Recharts Curve 2 (Cavities): Nominal & Worst-Case Floor Thickness vs Cavity Depth
  const cavitySweep = useMemo(() => {
    const H = Math.max(20, result.boardThicknessMils || 62);
    const tol = result.depthTolMils || 5.0;
    const maxD = Math.max(12, H - 8);
    const pts = [];
    for (let i = 0; i <= 14; i++) {
      const d = 6 + ((maxD - 6) * i) / 14;
      const nomFloor = Math.max(0, H - d);
      const worstFloor = Math.max(0, H - d - tol);
      pts.push({
        depth: Number(toDisplaySmallLen(d, units).toFixed(2)),
        nomFloor: Number(toDisplaySmallLen(nomFloor, units).toFixed(2)),
        worstFloor: Number(toDisplaySmallLen(worstFloor, units).toFixed(2)),
      });
    }
    return pts;
  }, [result.boardThicknessMils, result.depthTolMils, units]);

  // Live Recharts Curve 3 (QA): Simulated IST Thermal-Cycle Resistance Drift Profile (0..500 cyc)
  const istCurve = useMemo(() => {
    const finalDrift = Math.abs(result.istDeltaRPct || 4.0);
    const refCycles = 250;
    const pts = [];
    for (let cyc = 0; cyc <= 500; cyc += 25) {
      // Realistic Coffin-Manson accelerating barrel fatigue curve anchored to measured ΔR at 250 cyc
      const norm = cyc / refCycles;
      const drift = finalDrift * (0.38 * norm + 0.62 * Math.pow(norm, 1.55));
      pts.push({
        cycles: cyc,
        deltaRPct: Number(drift.toFixed(2)),
      });
    }
    return pts;
  }, [result.istDeltaRPct]);

  return (
    <div className="flex-1 flex flex-col gap-3">
      {/* Crisp Single-Row 3-Segment Studio Selector (Synced with 3D Scene!) */}
      <div className="grid grid-cols-3 gap-1.5 p-1.5 rounded-lg bg-[#0b1119] border border-[rgba(146,165,185,0.18)]">
        {[
          { id: 'Laminates', label: 'IPC-4101/4103 Laminates' },
          { id: 'Cavities', label: 'IPC-6012F §3.3.10 Cavities' },
          { id: 'QA & Coupons', label: 'IPC-TM-650 QA & Coupons' },
        ].map((t) => {
          const active = sub === t.id;
          return (
            <button
              key={t.id}
              type="button"
              onClick={() => onChange('activeSubtab', t.id)}
              className={`px-2 py-1.5 rounded-md text-[11px] font-semibold border transition cursor-pointer truncate ${
                active
                  ? 'bg-[#53d1cc]/18 border-[#53d1cc]/65 text-[#6edcd8]'
                  : 'bg-[#10161e] border-[rgba(146,165,185,0.18)] text-slate-300 hover:border-[#53d1cc]/45 hover:text-white'
              }`}
            >
              {t.label}
            </button>
          );
        })}
      </div>

      {/* ==================================================================== */}
      {/* SUBTAB 1: IPC-4101 / 4103 / 4202 LAMINATES & Z-AXIS CTE              */}
      {/* ==================================================================== */}
      {sub === 'Laminates' && (
        <>
          <GroupBox
            title="Design Requirements, Reflow Budget & Selected IPC Slash Sheet"
            badge={result.selectedLaminate.standard}
            headerRight={
              <StatusPill
                status={result.zExpansionRisk === 'HIGH' ? 'critical' : result.selectedLaminate.matchAll ? 'ok' : 'warn'}
                okText={`Z-CTE ${result.zExpansionRisk} RISK`}
                warnText="CRITERIA MISMATCH"
                failText="HIGH PTH CRACK RISK"
              />
            }
          >
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 mb-2">
              <NumField label="Target Max Freq" value={inputs.targetFreqGHz} onChange={(v) => onChange('targetFreqGHz', v)} unit="GHz" step={1} />
              <NumField label="Peak Reflow Temp" value={inputs.reflowTempC} onChange={(v) => onChange('reflowTempC', v)} unit="°C" step={5} />
              <NumField label="Minimum Tg" value={inputs.minTgC} onChange={(v) => onChange('minTgC', v)} unit="°C" step={10} />
              <NumField label="Max Loss Tangent (Df)" value={inputs.maxDf} onChange={(v) => onChange('maxDf', v)} step={0.002} />
              <NumField
                label="Board Thickness"
                value={Number(toDisplaySmallLen(inputs.boardThicknessMils ?? 62, units).toFixed(2))}
                onChange={(v) => onChange('boardThicknessMils', fromDisplaySmallLen(v, units))}
                unit={sUnit}
              />
            </div>

            <div className="flex flex-wrap items-center gap-4 pb-2 mb-2 border-b border-[rgba(146,165,185,0.14)]">
              <ToggleSwitch label="Lead-Free (260°C)" checked={inputs.leadFreeRequired !== false} onChange={(v) => onChange('leadFreeRequired', v)} />
              <ToggleSwitch label="Halogen-Free (<900 ppm)" checked={Boolean(inputs.halogenFreeRequired)} onChange={(v) => onChange('halogenFreeRequired', v)} />
              <ToggleSwitch label="CAF-Resistant" checked={Boolean(inputs.cafResistantRequired ?? true)} onChange={(v) => onChange('cafResistantRequired', v)} />
            </div>

            <div className="grid grid-cols-2 gap-2 mb-1.5">
              <ReadoutField label="Selected IPC Slash Sheet" rawText={result.selectedLaminate.standard} highlight="emerald" />
              <ReadoutField
                label={`Z-Expansion (25→${result.reflowTempC}°C)`}
                rawText={`${formatNum(result.selectedLaminate.zExpansionPct, 2, sep)}% (${formatNum(result.selectedLaminate.zExpansionUm, 0, sep)} µm)`}
                highlight={result.zExpansionRisk === 'HIGH' ? 'red' : result.zExpansionRisk === 'MODERATE' ? 'amber' : 'emerald'}
              />
              <ReadoutField label="Dk / Df (@ 10 GHz)" rawText={`${result.selectedLaminate.dk.toFixed(2)} / ${result.selectedLaminate.df.toFixed(4)}`} />
              <ReadoutField label="Tg / Td · Z-CTE α1 / α2" rawText={`${result.selectedLaminate.tgC}° / ${result.selectedLaminate.tdC}° · ${result.selectedLaminate.cteZ1Ppm}/${result.selectedLaminate.cteZ2Ppm} ppm`} />
            </div>
            <p className="text-[11px] text-slate-300 leading-snug">{result.selectedLaminate.notes}</p>
            <WarningList warnings={result.warnings.filter((w) => w.code.includes('LAMINATE') || w.code.includes('CTE'))} />
          </GroupBox>

          {/* FULL-WIDTH Material Comparison Matrix — ZERO horizontal clipping! */}
          <GroupBox title="IPC-4101 / 4103 / 4202 Material Comparison Matrix (Click Row to Inspect in 3D)" badge={`${result.matchingCount} / ${result.evaluatedLaminates.length} match`}>
            <div className="max-h-[215px] overflow-y-auto border border-[rgba(146,165,185,0.18)] rounded bg-[#0b1119]">
              <table className="w-full text-[11px] font-mono">
                <thead className="bg-[#10161e] text-slate-400 sticky top-0">
                  <tr>
                    <th className="text-left px-2 py-1.5 font-sans">IPC Spec</th>
                    <th className="text-left px-2 py-1.5 font-sans">Commercial Laminate</th>
                    <th className="text-right px-1.5 py-1.5">Tg</th>
                    <th className="text-right px-1.5 py-1.5">Dk</th>
                    <th className="text-right px-1.5 py-1.5">Df</th>
                    <th className="text-right px-1.5 py-1.5">ΔZ%</th>
                    <th className="text-center px-1.5 py-1.5">Fit</th>
                  </tr>
                </thead>
                <tbody>
                  {result.evaluatedLaminates.map((m) => {
                    const isSel = m.id === result.selectedLaminate.id;
                    return (
                      <tr
                        key={m.id}
                        onClick={() => onChange('selectedLaminateId', m.id)}
                        className={`border-t border-[rgba(146,165,185,0.12)] cursor-pointer transition ${
                          isSel ? 'bg-[#53d1cc]/18' : 'hover:bg-[#131c28]'
                        }`}
                      >
                        <td className="px-2 py-1 text-[#53d1cc] font-semibold whitespace-nowrap">{m.standard}</td>
                        <td className="px-2 py-1 font-sans text-slate-100">{m.commercial}</td>
                        <td className="px-1.5 py-1 text-right text-slate-200 whitespace-nowrap">{m.tgC}°</td>
                        <td className="px-1.5 py-1 text-right text-slate-200">{m.dk.toFixed(2)}</td>
                        <td className="px-1.5 py-1 text-right text-slate-200">{m.df.toFixed(4)}</td>
                        <td className="px-1.5 py-1 text-right text-slate-200">{m.zExpansionPct.toFixed(2)}%</td>
                        <td className="px-1.5 py-1 text-center">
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

          {/* Flex-1 Stretched Bilinear Z-CTE Expansion Curve (Pre-Tg α1 vs Post-Tg α2) */}
          <GroupBox
            title="Z-Axis Thermal Expansion ΔZ (%) vs Temperature (25°C → 280°C) — α1/α2 Knee vs Copper PTH"
            badge={`Tg = ${result.selectedLaminate.tgC}°C · Reflow ${result.reflowTempC}°C`}
            className="flex-1 min-h-[215px] flex flex-col"
          >
            <div className="flex-1 min-h-[158px] w-full bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded-lg p-2 flex flex-col">
              <div className="relative flex-1 min-h-[144px] w-full">
                <div className="absolute inset-0">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={cteCurve} margin={{ top: 8, right: 16, left: -12, bottom: 2 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(146,165,185,0.14)" />
                      <XAxis dataKey="tempC" type="number" domain={[25, 280]} unit="°C" tick={{ fill: '#94a3b8', fontSize: 10 }} />
                      <YAxis unit="%" domain={[0, 'auto']} tick={{ fill: '#53d1cc', fontSize: 10 }} />
                      <Tooltip
                        contentStyle={{ backgroundColor: '#10161e', borderColor: 'rgba(146,165,185,0.28)', fontSize: 11 }}
                        labelFormatter={(t) => `Temperature = ${t}°C`}
                      />
                      <Legend wrapperStyle={{ fontSize: 10 }} />
                      <ReferenceLine
                        x={result.selectedLaminate.tgC}
                        stroke="#f6c343"
                        strokeDasharray="3 3"
                        label={{ value: `Tg ${result.selectedLaminate.tgC}°`, fill: '#f6c343', fontSize: 9.5, position: 'insideTopLeft' }}
                      />
                      <ReferenceLine
                        x={result.reflowTempC}
                        stroke="#f43f5e"
                        strokeDasharray="4 3"
                        label={{ value: `Reflow ${result.reflowTempC}°`, fill: '#f43f5e', fontSize: 9.5, position: 'insideTopRight' }}
                      />
                      <ReferenceLine y={4.5} stroke="#f43f5e" strokeDasharray="2 2" />
                      <Line type="linear" dataKey="selZ" name={`${result.selectedLaminate.standard} ΔZ (%)`} stroke="#53d1cc" strokeWidth={2.4} dot={false} />
                      <Line type="linear" dataKey="fr4Z" name="Std FR-4 (/21) Baseline" stroke="#f87171" strokeWidth={1.5} strokeDasharray="4 3" dot={false} />
                      <Line type="linear" dataKey="cuZ" name="Copper PTH (17 ppm/°C)" stroke="#ddbb83" strokeWidth={1.8} strokeDasharray="2 2" dot={false} />
                      <ReferenceDot
                        x={result.reflowTempC}
                        y={Number(result.selectedLaminate.zExpansionPct.toFixed(3))}
                        r={4.5}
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
        </>
      )}

      {/* ==================================================================== */}
      {/* SUBTAB 2: EMBEDDED CAVITIES (IPC-6012F §3.3.10)                      */}
      {/* ==================================================================== */}
      {sub === 'Cavities' && (
        <>
          <GroupBox
            title="IPC-6012F §3.3.10 Embedded Cavity Geometry & Fabrication Process"
            badge={result.cavityType}
            headerRight={
              <StatusPill
                status={
                  result.cavityChecks.some((c) => c.status === 'FAIL')
                    ? 'critical'
                    : result.cavityChecks.some((c) => c.status === 'WARN')
                    ? 'warn'
                    : 'ok'
                }
                okText={`FLOOR ${formatNum(toDisplaySmallLen(result.remainingFloorMils, units), 1, sep)} ${sUnit} · PASS`}
                warnText="TIGHT MARGIN"
                failText="§3.3.10 FAIL"
              />
            }
          >
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
              <div className="col-span-2 sm:col-span-3 grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                <SelectField
                  label="Cavity Classification (Types 1 / 2 / 3)"
                  value={inputs.cavityType}
                  onChange={(v) => onChange('cavityType', v)}
                  options={CAVITY_TYPES}
                />
                <SelectField
                  label="Fabrication Process"
                  value={inputs.cavityMethod}
                  onChange={(v) => onChange('cavityMethod', v)}
                  options={['Controlled-Depth Milling', 'Pre-Routed + Lamination']}
                />
              </div>
              <NumField
                label="Board Thickness (H)"
                value={Number(toDisplaySmallLen(inputs.boardThicknessMils ?? 62, units).toFixed(2))}
                onChange={(v) => onChange('boardThicknessMils', fromDisplaySmallLen(v, units))}
                unit={sUnit}
              />
              <NumField
                label="Cavity Depth (D)"
                value={Number(toDisplaySmallLen(inputs.cavityDepthMils ?? 28, units).toFixed(2))}
                onChange={(v) => onChange('cavityDepthMils', fromDisplaySmallLen(v, units))}
                unit={sUnit}
              />
              <NumField
                label="Corner Milling Radius"
                value={Number(toDisplaySmallLen(inputs.cornerRadiusMils ?? 25, units).toFixed(2))}
                onChange={(v) => onChange('cornerRadiusMils', fromDisplaySmallLen(v, units))}
                unit={sUnit}
              />
              <NumField
                label="Cavity Length"
                value={Number(toDisplaySmallLen(inputs.cavityLengthMils ?? 350, units).toFixed(1))}
                onChange={(v) => onChange('cavityLengthMils', fromDisplaySmallLen(v, units))}
                unit={sUnit}
              />
              <NumField
                label="Cavity Width"
                value={Number(toDisplaySmallLen(inputs.cavityWidthMils ?? 250, units).toFixed(1))}
                onChange={(v) => onChange('cavityWidthMils', fromDisplaySmallLen(v, units))}
                unit={sUnit}
              />
              <NumField
                label="Trace Keepout (≥20 mil)"
                value={Number(toDisplaySmallLen(inputs.traceKeepoutMils ?? 12, units).toFixed(2))}
                onChange={(v) => onChange('traceKeepoutMils', fromDisplaySmallLen(v, units))}
                unit={sUnit}
              />
              <NumField
                label="PTH Keepout (≥30 mil)"
                value={Number(toDisplaySmallLen(inputs.pthKeepoutMils ?? 25, units).toFixed(2))}
                onChange={(v) => onChange('pthKeepoutMils', fromDisplaySmallLen(v, units))}
                unit={sUnit}
              />
            </div>
          </GroupBox>

          <GroupBox title="IPC-6012F §3.3.10 DFM Audit & Cross-Section Blueprint" badge={`Tol ±${formatNum(toDisplaySmallLen(result.depthTolMils, units), 2, sep)} ${sUnit}`}>
            <div className="grid grid-cols-2 gap-2 mb-2.5">
              <ReadoutField label="Depth Tolerance" rawText={`±${formatNum(toDisplaySmallLen(result.depthTolMils, units), 2, sep)} ${sUnit}`} highlight="emerald" />
              <ReadoutField
                label="Nominal Remaining Floor"
                value={toDisplaySmallLen(result.remainingFloorMils, units)}
                decimals={2}
                unit={sUnit}
                sep={sep}
                highlight={result.remainingFloorMils < 15 ? 'red' : 'emerald'}
              />
              <ReadoutField
                label="Worst-Case Floor (−Tol)"
                value={toDisplaySmallLen(Math.max(0, result.remainingFloorMils - result.depthTolMils), units)}
                decimals={2}
                unit={sUnit}
                sep={sep}
                highlight={result.remainingFloorMils - result.depthTolMils < 15 ? 'amber' : 'emerald'}
              />
              <ReadoutField label="Cavity Aspect Ratio (D / W)" rawText={`${formatNum(result.cavityAspectRatio, 2, sep)}:1`} />
            </div>

            <CavityCrossSectionBlueprint result={result} />

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              {result.cavityChecks.map((c) => {
                const badgeCls =
                  c.status === 'FAIL'
                    ? 'bg-[#f44336]/15 text-[#f44336] border-[#f44336]/45'
                    : c.status === 'WARN'
                    ? 'bg-[#ff9800]/15 text-[#f6c343] border-[#ff9800]/45'
                    : 'bg-[#4caf50]/15 text-[#4caf50] border-[#4caf50]/45';
                return (
                  <div key={c.id} className="px-2.5 py-2 rounded-lg bg-[#0b1119] border border-[rgba(146,165,185,0.16)]">
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-1.5 min-w-0">
                        <span className={`px-1.5 py-0.5 rounded border font-mono text-[9.5px] font-bold shrink-0 ${badgeCls}`}>
                          {c.status}
                        </span>
                        <span className="text-[11px] font-semibold text-slate-100 truncate">{c.name}</span>
                      </div>
                      <span className="font-mono text-[10px] text-[#53d1cc] shrink-0">
                        {formatNum(c.actualMils, 1, sep)} / ≥{c.limitMils}m
                      </span>
                    </div>
                    <div className="text-[10px] text-slate-400 mt-1 leading-snug">{c.note}</div>
                  </div>
                );
              })}
            </div>
          </GroupBox>

          {/* Flex-1 Stretched Cavity Floor Margin Sweep Chart */}
          <GroupBox
            title={`Nominal & Worst-Case Remaining Floor (${sUnit}) vs Cavity Depth (${sUnit})`}
            badge={`Min Floor ≥ ${formatNum(toDisplaySmallLen(15, units), 2, sep)} ${sUnit}`}
            className="flex-1 min-h-[210px] flex flex-col"
          >
            <div className="flex-1 min-h-[152px] w-full bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded-lg p-2 flex flex-col">
              <div className="relative flex-1 min-h-[138px] w-full">
                <div className="absolute inset-0">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={cavitySweep} margin={{ top: 8, right: 16, left: -10, bottom: 2 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(146,165,185,0.14)" />
                      <XAxis dataKey="depth" type="number" domain={['dataMin', 'dataMax']} unit={` ${sUnit}`} tick={{ fill: '#94a3b8', fontSize: 10 }} />
                      <YAxis unit={` ${sUnit}`} domain={[0, 'auto']} tick={{ fill: '#53d1cc', fontSize: 10 }} />
                      <Tooltip
                        contentStyle={{ backgroundColor: '#10161e', borderColor: 'rgba(146,165,185,0.28)', fontSize: 11 }}
                        labelFormatter={(d) => `Cavity Depth = ${d} ${sUnit}`}
                      />
                      <Legend wrapperStyle={{ fontSize: 10 }} />
                      <ReferenceLine
                        y={Number(toDisplaySmallLen(15, units).toFixed(2))}
                        stroke="#f43f5e"
                        strokeDasharray="4 3"
                        label={{ value: `IPC Min Floor (${toDisplaySmallLen(15, units).toFixed(1)} ${sUnit})`, fill: '#f43f5e', fontSize: 9.5, position: 'insideTopRight' }}
                      />
                      <Line type="linear" dataKey="nomFloor" name={`Nominal Floor (${sUnit})`} stroke="#53d1cc" strokeWidth={2.3} dot={false} />
                      <Line type="linear" dataKey="worstFloor" name={`Worst-Case (−Tol) (${sUnit})`} stroke="#ddbb83" strokeWidth={2} strokeDasharray="4 3" dot={false} />
                      <ReferenceDot
                        x={Number(toDisplaySmallLen(result.cavityDepthMils, units).toFixed(2))}
                        y={Number(toDisplaySmallLen(result.remainingFloorMils, units).toFixed(2))}
                        r={4.5}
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
        </>
      )}

      {/* ==================================================================== */}
      {/* SUBTAB 3: IPC-TM-650 QA ACCEPTANCE & IPC-2221 APPENDIX A COUPONS     */}
      {/* ==================================================================== */}
      {sub === 'QA & Coupons' && (
        <>
          <GroupBox
            title="IPC-TM-650 Reliability & Impedance Qualification Calculator"
            badge={`${result.ipcClass} · ${result.requiredCoupons.filter((c) => c.mandatory).length}/${result.requiredCoupons.length} Coupons`}
            headerRight={
              <StatusPill
                status={result.istPass && result.reflowPass && result.tdrPass ? 'ok' : 'critical'}
                okText="ALL 3 QA TESTS PASS"
                failText="QA TEST FAILURE"
              />
            }
          >
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 mb-2.5">
              <SelectField
                label="IPC-6012F Qualification Class"
                value={inputs.ipcClass}
                onChange={(v) => onChange('ipcClass', v)}
                options={['Class 2', 'Class 3']}
              />
              <NumField label="TDR Target Z0 (2.5.5.7A)" value={inputs.tdrTargetOhm} onChange={(v) => onChange('tdrTargetOhm', v)} unit="Ω" step={5} />
              <NumField label="TDR Measured Z0" value={inputs.tdrMeasuredOhm} onChange={(v) => onChange('tdrMeasuredOhm', v)} unit="Ω" step={0.5} />
              <NumField label="IST R0 (2.6.26A)" value={inputs.istR0Ohms} onChange={(v) => onChange('istR0Ohms', v)} unit="Ω" step={0.05} />
              <NumField label="IST R_final" value={inputs.istRFinalOhms} onChange={(v) => onChange('istRFinalOhms', v)} unit="Ω" step={0.02} />
              <NumField label="Reflow R0 (2.6.27B)" value={inputs.reflowR0Ohms} onChange={(v) => onChange('reflowR0Ohms', v)} unit="Ω" step={0.05} />
              <NumField label="Reflow R_final (6×)" value={inputs.reflowRFinalOhms} onChange={(v) => onChange('reflowRFinalOhms', v)} unit="Ω" step={0.01} />
            </div>

            <div className="flex flex-wrap items-center gap-4 pb-2.5 mb-2.5 border-b border-[rgba(146,165,185,0.14)]">
              <ToggleSwitch label="Impedance Control (Coupon Z)" checked={inputs.hasImpedanceControl !== false} onChange={(v) => onChange('hasImpedanceControl', v)} />
              <ToggleSwitch label="High-Speed VNA Loss (Delta-L)" checked={Boolean(inputs.hasHighSpeedLoss ?? true)} onChange={(v) => onChange('hasHighSpeedLoss', v)} />
              <ToggleSwitch label="HDI Microvias (IST Coupon S)" checked={Boolean(inputs.hasHdiMicrovia)} onChange={(v) => onChange('hasHdiMicrovia', v)} />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
              <QaToleranceGauge
                label="IST 2.6.26A (≤10%)"
                actualText={`${result.istDeltaRPct >= 0 ? '+' : ''}${formatNum(result.istDeltaRPct, 2, sep)}%`}
                ratio={Math.abs(result.istDeltaRPct) / result.istLimitPct}
                pass={result.istPass}
              />
              <QaToleranceGauge
                label="Reflow 2.6.27B (<5%)"
                actualText={`${result.reflowDeltaRPct >= 0 ? '+' : ''}${formatNum(result.reflowDeltaRPct, 2, sep)}%`}
                ratio={Math.abs(result.reflowDeltaRPct) / result.reflowLimitPct}
                pass={result.reflowPass}
              />
              <QaToleranceGauge
                label={`TDR 2.5.5.7A (±${result.tdrLimitPct}%)`}
                actualText={`${result.tdrErrorPct >= 0 ? '+' : ''}${formatNum(result.tdrErrorPct, 2, sep)}%`}
                ratio={Math.abs(result.tdrErrorPct) / result.tdrLimitPct}
                pass={result.tdrPass}
              />
            </div>
          </GroupBox>

          {/* FULL-WIDTH IPC-2221 Appendix A Test Coupon Matrix — ZERO cramped columns or vertical word wrapping! */}
          <GroupBox title="IPC-2221 Appendix A Mandatory Panel Test Coupon Matrix" badge={`${result.requiredCoupons.filter((c) => c.mandatory).length} Mandatory`}>
            <div className="border border-[rgba(146,165,185,0.18)] rounded bg-[#0b1119] overflow-hidden">
              <table className="w-full text-[11px]">
                <thead className="bg-[#10161e] text-slate-400">
                  <tr>
                    <th className="text-left px-2.5 py-1.5 whitespace-nowrap">Coupon</th>
                    <th className="text-left px-2.5 py-1.5">Qualification Purpose</th>
                    <th className="text-left px-2.5 py-1.5 whitespace-nowrap">IPC Standard / Method</th>
                    <th className="text-center px-2 py-1.5 whitespace-nowrap">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {result.requiredCoupons.map((c) => (
                    <tr key={c.coupon} className="border-t border-[rgba(146,165,185,0.12)] hover:bg-[#131c28] transition">
                      <td className="px-2.5 py-1.5 font-mono font-semibold text-[#53d1cc] whitespace-nowrap">{c.coupon}</td>
                      <td className="px-2.5 py-1.5 text-slate-200 leading-snug">{c.purpose}</td>
                      <td className="px-2.5 py-1.5 font-mono text-slate-300 whitespace-nowrap">{c.standard}</td>
                      <td className="px-2 py-1.5 text-center font-mono whitespace-nowrap">
                        <span
                          className={`px-1.5 py-0.5 rounded text-[9.5px] font-bold border ${
                            c.mandatory
                              ? 'bg-[#4caf50]/15 text-[#86efac] border-[#4caf50]/40'
                              : 'bg-slate-800/70 text-slate-400 border-slate-700'
                          }`}
                        >
                          {c.mandatory ? 'REQ' : 'OPT'}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </GroupBox>

          {/* Flex-1 Stretched IST Reliability Curve + Clean 2-Column Official IPC-TM-650 Methods */}
          <GroupBox
            title="IPC-TM-650 2.6.26A IST Thermal Cycling Drift Profile (0 → 500 Cycles) & Official Reference Methods"
            badge="Class 3 Gate = 250 cyc"
            className="flex-1 min-h-[260px] flex flex-col gap-2.5"
          >
            <div className="h-[155px] shrink-0 w-full bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded-lg p-2 flex flex-col">
              <div className="relative flex-1 w-full">
                <div className="absolute inset-0">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={istCurve} margin={{ top: 8, right: 16, left: -12, bottom: 2 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(146,165,185,0.14)" />
                      <XAxis dataKey="cycles" type="number" domain={[0, 500]} unit=" cyc" tick={{ fill: '#94a3b8', fontSize: 10 }} />
                      <YAxis unit="%" domain={[0, Math.max(12, Math.ceil(Math.abs(result.istDeltaRPct) * 1.4))]} tick={{ fill: '#53d1cc', fontSize: 10 }} />
                      <Tooltip
                        contentStyle={{ backgroundColor: '#10161e', borderColor: 'rgba(146,165,185,0.28)', fontSize: 11 }}
                        labelFormatter={(c) => `IST Cycle #${c}`}
                      />
                      <ReferenceLine
                        y={10}
                        stroke="#f43f5e"
                        strokeDasharray="4 3"
                        label={{ value: 'IPC-TM-650 Fail Limit (10%)', fill: '#f43f5e', fontSize: 9.5, position: 'insideTopLeft' }}
                      />
                      <ReferenceLine
                        x={250}
                        stroke="#ddbb83"
                        strokeDasharray="3 3"
                        label={{ value: '250 cyc (Class 3)', fill: '#ddbb83', fontSize: 9.5, position: 'insideBottomRight' }}
                      />
                      <Line type="monotone" dataKey="deltaRPct" name="Projected IST ΔR (%)" stroke="#53d1cc" strokeWidth={2.3} dot={false} />
                      <ReferenceDot
                        x={250}
                        y={Number(Math.abs(result.istDeltaRPct).toFixed(2))}
                        r={4.5}
                        fill={result.istPass ? '#34d399' : '#f43f5e'}
                        stroke="#0b1119"
                        strokeWidth={1.5}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5">
              {result.methods.map((m) => (
                <div
                  key={m.code}
                  className="px-2.5 py-1.5 rounded bg-[#0b1119] border border-[rgba(146,165,185,0.14)] text-[10.5px]"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono font-bold text-[#f6c343]">{m.code}</span>
                    <span className="font-mono text-[#53d1cc] text-[10px]">{m.coupon}</span>
                  </div>
                  <div className="text-slate-100 font-medium leading-tight mt-0.5">{m.name}</div>
                  <div className="text-slate-400 text-[10px] leading-snug mt-0.5">
                    {m.conditions} · <span className="text-emerald-300">{m.passCriteria}</span>
                  </div>
                </div>
              ))}
            </div>
          </GroupBox>
        </>
      )}
    </div>
  );
}
