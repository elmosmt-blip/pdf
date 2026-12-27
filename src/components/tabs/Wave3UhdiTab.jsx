// ============================================================================
// EXT-16: UHDI, mSAP & SAP Ultra-Fine Feature Designer UI Tab (Wave 3)
// Full-width zero-void industrial layout:
//   - Quick UHDI Presets Strip
//   - Full-width Process, Geometry, Microvia & BGA Parameters (sm:grid-cols-3)
//   - Full-width Electrical, Thermal & DFM Audit KPIs + 3-Process Matrix
//   - Dual-Panel 2D SVG CAD Blueprint (Etch Cross-Section + BGA Channel Escape)
//   - flex-1 Live Recharts Sweep (Insertion Loss vs Freq / BGA Layers vs Pitch)
// ============================================================================
import React, { useState } from 'react';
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
import {
  GroupBox,
  NumField,
  SelectField,
  ReadoutField,
} from '../FieldWidgets.jsx';
import { formatNum } from '../../engine/units.js';
import {
  UHDI_DIELECTRIC_STYLES,
  UHDI_PRESETS,
  UHDI_PROCESS_NODES,
} from '../../engine/calculators/ext_uhdi_msap.js';

function StatusPill({ status, okText, warnText, failText }) {
  const cls =
    status === 'critical'
      ? 'bg-rose-500/15 text-rose-300 border-rose-400/40'
      : status === 'warn'
      ? 'bg-amber-500/15 text-amber-300 border-amber-400/40'
      : 'bg-emerald-500/15 text-emerald-300 border-emerald-400/40';
  const label = status === 'critical' ? failText : status === 'warn' ? warnText : okText;
  return (
    <span className={`px-2 py-0.5 rounded border text-[10px] font-mono font-bold tracking-wide uppercase whitespace-nowrap ${cls}`}>
      {label}
    </span>
  );
}

// ============================================================================
// Dual-Panel 2D SVG Engineering Blueprint:
//   Left  -> Subtractive 72° Trapezoid vs Active mSAP/SAP Vertical Wall
//   Right -> Fine-Pitch BGA Inter-Ball Escape Channel Top-View
// ============================================================================
function UhdiDualBlueprint({ result, sep }) {
  const active = result.active || {};
  const sub = result.compSub || {};
  const node = result.processNode || {};

  // Left panel coordinates (0..268)
  const subBaseY = 128;
  const maxW = Math.max(10, result.traceWidthUm || 25);
  const cuScale = Math.min(44, Math.max(20, ((result.copperThickUm || 15) / maxW) * 52));
  const wScale = 64 / maxW;

  const subBotPx = Math.max(26, Math.min(68, (sub.wBotUm || 25) * wScale));
  const subTopPx = Math.max(12, Math.min(subBotPx, (sub.wTopUm || 16) * wScale));
  const actBotPx = Math.max(24, Math.min(68, (active.wBotUm || 23) * wScale));
  const actTopPx = Math.max(20, Math.min(actBotPx, (active.wTopUm || 22) * wScale));

  const lx1 = 68;
  const lx2 = 196;
  const seedPx = node.seedLayerUm > 0 ? 4 : 0;

  // Right panel coordinates (284..548): 2x2 BGA Ball Escape Channel
  const rpX0 = 286;
  const rpMidX = 418;
  const rpMidY = 82;
  const pitchPx = 88;
  const padRatio = Math.min(0.75, Math.max(0.32, (result.bgaPadMm || 0.21) / Math.max(0.2, result.bgaPitchMm || 0.40)));
  const padR = (pitchPx * padRatio) / 2;
  const gapPx = pitchPx - 2 * padR;
  const trkCount = Math.min(4, Math.max(0, active.tracksPerChannel || 0));

  return (
    <div className="bg-[#0b1119] border border-[rgba(146,165,185,0.18)] rounded-lg p-2">
      <svg viewBox="0 0 556 168" className="w-full h-auto block select-none">
        <defs>
          <linearGradient id="uhdiCuGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#f6ad55" />
            <stop offset="100%" stopColor="#c05621" />
          </linearGradient>
          <linearGradient id="uhdiSubGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#c47a42" />
            <stop offset="100%" stopColor="#7c3d15" />
          </linearGradient>
        </defs>

        {/* LEFT PANEL: Etch Sidewall Cross-Section */}
        <rect x="4" y="4" width="268" height="160" rx="6" fill="#0f1722" stroke="rgba(146,165,185,0.18)" />
        <text x="14" y="19" fill="#ddbb83" fontSize="9.5" fontFamily="monospace" fontWeight="700">
          ETCH CROSS-SECTION: SUBTRACTIVE vs {String(node.shortLabel || 'mSAP').toUpperCase()}
        </text>

        {/* Shared Dielectric Substrate */}
        <rect x="14" y={subBaseY} width="248" height="24" rx="2" fill="rgba(46,106,79,0.45)" stroke="#38a169" strokeWidth="0.9" />
        <text x="138" y={subBaseY + 15} textAnchor="middle" fill="#a7f3d0" fontSize="8.5" fontFamily="monospace">
          {result.dielectric?.glassType || 'Build-Up'} · h={result.dielectricThickUm} µm · Dk {result.dielectric?.dk}
        </text>

        {/* Divider */}
        <line x1="134" y1="26" x2="134" y2={subBaseY - 2} stroke="rgba(83,209,204,0.28)" strokeDasharray="3 3" />

        {/* Subtractive 72° Trapezoid */}
        <polygon
          points={`${lx1 - subBotPx / 2},${subBaseY} ${lx1 + subBotPx / 2},${subBaseY} ${lx1 + subTopPx / 2},${subBaseY - cuScale} ${lx1 - subTopPx / 2},${subBaseY - cuScale}`}
          fill="url(#uhdiSubGrad)"
          stroke="#f59e0b"
          strokeWidth="1.2"
        />
        <text x={lx1} y="38" textAnchor="middle" fill="#fbbf24" fontSize="9" fontFamily="monospace" fontWeight="700">
          Subtractive (72°)
        </text>
        <text x={lx1} y="51" textAnchor="middle" fill="#cbd5e1" fontSize="8.2" fontFamily="monospace">
          Top {formatNum(sub.wTopUm, 1, sep)} / Bot {formatNum(sub.wBotUm, 1, sep)} µm
        </text>
        <text x={lx1} y="63" textAnchor="middle" fill="#f59e0b" fontSize="8.2" fontFamily="monospace">
          Z0 {formatNum(sub.z0Ohm, 1, sep)} Ω · {formatNum(sub.rDcOhmPerIn, 2, sep)} Ω/in
        </text>

        {/* Active mSAP / SAP Vertical Wall + Seed Layer */}
        {seedPx > 0 && (
          <rect
            x={lx2 - actBotPx / 2}
            y={subBaseY - seedPx}
            width={actBotPx}
            height={seedPx}
            fill="#67e8f9"
          />
        )}
        <polygon
          points={`${lx2 - actBotPx / 2},${subBaseY - seedPx} ${lx2 + actBotPx / 2},${subBaseY - seedPx} ${lx2 + actTopPx / 2},${subBaseY - seedPx - cuScale} ${lx2 - actTopPx / 2},${subBaseY - seedPx - cuScale}`}
          fill="url(#uhdiCuGrad)"
          stroke="#53d1cc"
          strokeWidth="1.3"
        />
        <text x={lx2} y="38" textAnchor="middle" fill="#53d1cc" fontSize="9" fontFamily="monospace" fontWeight="700">
          {node.shortLabel || 'mSAP'} ({active.sidewallDeg || 88}°)
        </text>
        <text x={lx2} y="51" textAnchor="middle" fill="#cbd5e1" fontSize="8.2" fontFamily="monospace">
          Top {formatNum(active.wTopUm, 1, sep)} / Bot {formatNum(active.wBotUm, 1, sep)} µm
        </text>
        <text x={lx2} y="63" textAnchor="middle" fill="#53d1cc" fontSize="8.2" fontFamily="monospace">
          Z0 {formatNum(active.z0Ohm, 1, sep)} Ω · {formatNum(active.rDcOhmPerIn, 2, sep)} Ω/in
        </text>
        {seedPx > 0 && (
          <text x={lx2} y={subBaseY - cuScale - 10} textAnchor="middle" fill="#67e8f9" fontSize="7.6" fontFamily="monospace">
            Seed {node.seedLayerUm} µm · ΔZ {formatNum(Math.abs(result.etchImpedanceShiftOhm), 1, sep)} Ω saved
          </text>
        )}

        {/* RIGHT PANEL: Fine-Pitch BGA Inter-Ball Routing Channel */}
        <rect x={rpX0} y="4" width="266" height="160" rx="6" fill="#0f1722" stroke="rgba(146,165,185,0.18)" />
        <text x={rpX0 + 10} y="19" fill="#ddbb83" fontSize="9.5" fontFamily="monospace" fontWeight="700">
          BGA ESCAPE CHANNEL ({formatNum(result.bgaPitchMm, 2, sep)} mm PITCH)
        </text>

        {/* 2x2 BGA Pads + VIPPO Microvias */}
        {[-1, 1].map((sx) =>
          [-1, 1].map((sy) => {
            const cx = rpMidX + sx * (pitchPx / 2);
            const cy = rpMidY + sy * (pitchPx / 2 - 8);
            return (
              <g key={`${sx}_${sy}`}>
                <circle cx={cx} cy={cy} r={padR} fill="rgba(234,185,73,0.22)" stroke="#eab949" strokeWidth="1.4" />
                <circle cx={cx} cy={cy} r={Math.max(4.5, padR * 0.34)} fill="#e2843c" stroke="#0b1119" strokeWidth="1" />
              </g>
            );
          })
        )}

        {/* Routed Fine-Line Tracks Threading the Inter-Ball Channel */}
        {trkCount > 0 ? (
          Array.from({ length: trkCount }).map((_, idx) => {
            const frac = (idx + 1) / (trkCount + 1);
            const tx = rpMidX - gapPx / 2 + frac * gapPx;
            const tw = Math.max(2.6, Math.min(7, gapPx / (trkCount * 2.1)));
            return (
              <line
                key={idx}
                x1={tx}
                y1="28"
                x2={tx}
                y2="136"
                stroke="#53d1cc"
                strokeWidth={tw}
                strokeLinecap="round"
              />
            );
          })
        ) : (
          <text x={rpMidX} y={rpMidY + 3} textAnchor="middle" fill="#f43f5e" fontSize="8.5" fontFamily="monospace" fontWeight="700">
            0 TRK/CH
          </text>
        )}

        {/* Channel & Escape Callout Footer */}
        <text x={rpMidX} y="154" textAnchor="middle" fill="#cbd5e1" fontSize="8.5" fontFamily="monospace">
          Gap {formatNum(result.channelGapMm, 3, sep)} mm · {active.tracksPerChannel} trk/ch · {active.escapeSignalLayers} Escape Sig Layers
        </text>
      </svg>
    </div>
  );
}

export function ExtUhdiMsapTab({ inputs = {}, result, programOpts = {}, onChange }) {
  const sep = programOpts.decimalSeparator || '.';
  const [chartView, setChartView] = useState('loss');

  const applyPreset = (pid) => {
    const p = UHDI_PRESETS[pid];
    if (!p) return;
    onChange({
      processNode: p.processNode,
      traceWidthUm: p.traceWidthUm,
      traceSpaceUm: p.traceSpaceUm,
      copperThickUm: p.copperThickUm,
      dielectricThickUm: p.dielectricThickUm,
      dielectricId: p.dielectricId,
      microviaDrillUm: p.microviaDrillUm,
      capturePadUm: p.capturePadUm,
      bgaPitchMm: p.bgaPitchMm,
      bgaPadMm: p.bgaPadMm,
      bgaMatrixSize: p.bgaMatrixSize,
      freqGHz: p.freqGHz,
      traceLengthIn: p.traceLengthIn,
      currentAmps: p.currentAmps,
      ipcClass: p.ipcClass,
    });
  };

  const active = result.active || {};
  const arTone = result.microviaAR > 1.0 ? 'red' : result.microviaAR > 0.8 ? 'amber' : 'emerald';
  const ringTone = result.captureAnnularRingUm < result.reqCaptureAnnularUm ? 'red' : 'emerald';

  return (
    <div className="flex-1 flex flex-col gap-3">
      {/* Quick UHDI / mSAP / SAP Presets Strip */}
      <div className="bg-[#0d1520] border border-[rgba(83,209,204,0.25)] rounded-xl p-2 flex flex-wrap items-center gap-1.5">
        <span className="text-[10px] font-mono uppercase text-[#ddbb83] font-bold px-1.5">UHDI Presets:</span>
        {Object.values(UHDI_PRESETS).map((p) => (
          <button
            key={p.id}
            type="button"
            onClick={() => applyPreset(p.id)}
            className={`px-2 py-0.5 rounded border text-[10.5px] font-mono transition cursor-pointer ${
              inputs.processNode === p.processNode && Math.abs((inputs.traceWidthUm ?? 25) - p.traceWidthUm) < 0.5
                ? 'bg-[#53d1cc]/20 border-[#53d1cc] text-white font-semibold'
                : 'bg-[#101824] border-[rgba(146,165,185,0.2)] text-slate-300 hover:border-[#ddbb83]/60'
            }`}
          >
            {p.label}
          </button>
        ))}
      </div>

      {/* Full-Width Process, Geometry, Microvia & BGA Controls */}
      <GroupBox
        title="UHDI / mSAP / SAP Process & Fine-Feature Geometry"
        badge={`${result.processNode?.shortLabel || 'mSAP'} · ${result.ipcClass}`}
        headerRight={
          <StatusPill
            status={result.status}
            okText="UHDI DFM PASS"
            warnText="REVIEW MARGIN"
            failText="CAPABILITY FAIL"
          />
        }
      >
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
          <SelectField
            label="Fabrication Process Node"
            value={inputs.processNode || 'msap'}
            onChange={(v) => onChange('processNode', v)}
            options={Object.values(UHDI_PROCESS_NODES).map((n) => ({ value: n.id, label: n.label }))}
            className="col-span-2"
          />
          <SelectField
            label="IPC-6012F Class"
            value={inputs.ipcClass || 'Class 3'}
            onChange={(v) => onChange('ipcClass', v)}
            options={['Class 2', 'Class 3']}
          />
          <SelectField
            label="Build-Up Dielectric / Glass Style"
            value={inputs.dielectricId || 'glass_1037'}
            onChange={(v) => {
              const d = UHDI_DIELECTRIC_STYLES[v];
              onChange({ dielectricId: v, ...(d ? { dielectricThickUm: d.typicalThicknessUm } : {}) });
            }}
            options={Object.values(UHDI_DIELECTRIC_STYLES).map((d) => ({ value: d.id, label: d.label }))}
            className="col-span-2 sm:col-span-3"
          />
          <NumField label="Trace Width (W)" value={inputs.traceWidthUm ?? 25} onChange={(v) => onChange('traceWidthUm', v)} unit="µm" step={1} min={6} />
          <NumField label="Trace Spacing (S)" value={inputs.traceSpaceUm ?? 25} onChange={(v) => onChange('traceSpaceUm', v)} unit="µm" step={1} min={6} />
          <NumField label="Copper Thickness (T)" value={inputs.copperThickUm ?? 15} onChange={(v) => onChange('copperThickUm', v)} unit="µm" step={1} min={5} />
          <NumField label="Build-Up Dielectric (h)" value={inputs.dielectricThickUm ?? 35} onChange={(v) => onChange('dielectricThickUm', v)} unit="µm" step={2} min={12} />
          <NumField label="UV-Laser Microvia Ø" value={inputs.microviaDrillUm ?? 50} onChange={(v) => onChange('microviaDrillUm', v)} unit="µm" step={5} min={20} />
          <NumField label="Capture Land Pad Ø" value={inputs.capturePadUm ?? 110} onChange={(v) => onChange('capturePadUm', v)} unit="µm" step={5} min={50} />
          <NumField label="BGA Ball Pitch" value={inputs.bgaPitchMm ?? 0.40} onChange={(v) => onChange('bgaPitchMm', v)} unit="mm" step={0.05} min={0.25} />
          <NumField label="BGA Pad Ø (NSMD)" value={inputs.bgaPadMm ?? 0.21} onChange={(v) => onChange('bgaPadMm', v)} unit="mm" step={0.01} min={0.12} />
          <NumField label="BGA Matrix (N×N)" value={inputs.bgaMatrixSize ?? 20} onChange={(v) => onChange('bgaMatrixSize', v)} unit="rows" step={2} min={6} />
          <NumField label="Signal Frequency" value={inputs.freqGHz ?? 16} onChange={(v) => onChange('freqGHz', v)} unit="GHz" step={1} min={0.5} />
          <NumField label="Trace Length" value={inputs.traceLengthIn ?? 4.0} onChange={(v) => onChange('traceLengthIn', v)} unit="in" step={0.5} min={0.2} />
          <NumField label="DC Load Current" value={inputs.currentAmps ?? 0.25} onChange={(v) => onChange('currentAmps', v)} unit="A" step={0.05} min={0.01} />
        </div>
      </GroupBox>

      {/* Full-Width Electrical, Thermal & UV-Microvia KPI Summary + Dual Blueprint */}
      <GroupBox
        title="Electrical, Etch Geometry & UV-Laser Microvia Audit"
        badge={`Tol ±${active.impedanceTolPct}% · δ=${formatNum(active.skinDepthUm, 2, sep)} µm`}
      >
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 mb-2.5">
          <ReadoutField label="Single-Ended Z0" value={active.z0Ohm} decimals={2} unit="Ω" sep={sep} highlight="emerald" />
          <ReadoutField label="Differential Z_diff" value={active.zDiffOhm} decimals={2} unit="Ω" sep={sep} highlight="teal" />
          <ReadoutField
            label="Etch ΔZ0 vs Subtractive"
            rawText={`${result.etchImpedanceShiftOhm >= 0 ? '+' : ''}${formatNum(result.etchImpedanceShiftOhm, 2, sep)} Ω`}
            highlight={Math.abs(result.etchImpedanceShiftOhm) >= 3 ? 'amber' : 'emerald'}
          />
          <ReadoutField
            label="Exact DC Resistance"
            rawText={`${formatNum(active.rDcOhmPerIn, 3, sep)} Ω/in`}
            highlight="teal"
          />
          <ReadoutField
            label={`Loss @ ${result.freqGHz} GHz (${result.traceLengthIn} in)`}
            rawText={`${formatNum(result.totalLossDb, 2, sep)} dB (${formatNum(active.alphaTotalDbPerIn, 2, sep)} /in)`}
            highlight={result.totalLossDb > 8 ? 'amber' : 'emerald'}
          />
          <ReadoutField
            label="IPC-2152 Current / Drop"
            rawText={`${formatNum(result.ipcMaxCurrentAmps, 2, sep)} A · ${formatNum(result.dcVoltageDropMv, 1, sep)} mV`}
            highlight={result.currentAmps > result.ipcMaxCurrentAmps ? 'red' : 'emerald'}
          />
          <ReadoutField label="Microvia Aspect Ratio" rawText={`${formatNum(result.microviaAR, 2, sep)}:1`} highlight={arTone} />
          <ReadoutField
            label={`Capture Ring (≥${result.reqCaptureAnnularUm} µm)`}
            rawText={`${formatNum(result.captureAnnularRingUm, 1, sep)} µm`}
            highlight={ringTone}
          />
          <ReadoutField
            label="BGA Escape Capacity"
            rawText={`${active.tracksPerChannel} trk/ch · ${active.escapeSignalLayers} Sig L`}
            highlight="emerald"
          />
        </div>

        <UhdiDualBlueprint result={result} sep={sep} />

        {/* Full-Width Unclipped 3-Process Engineering Comparison Table */}
        <div className="mt-2.5 overflow-x-auto border border-[rgba(146,165,185,0.18)] rounded-lg bg-[#0b1119]">
          <table className="w-full text-[10.5px] font-mono border-collapse">
            <thead>
              <tr className="bg-[#111c2b] text-[#ddbb83] border-b border-[rgba(146,165,185,0.2)]">
                <th className="text-left px-2 py-1.5 whitespace-nowrap">Process</th>
                <th className="text-right px-2 py-1.5 whitespace-nowrap">Wall</th>
                <th className="text-right px-2 py-1.5 whitespace-nowrap">W_top</th>
                <th className="text-right px-2 py-1.5 whitespace-nowrap">Z0 (Ω)</th>
                <th className="text-right px-2 py-1.5 whitespace-nowrap">R_DC/in</th>
                <th className="text-right px-2 py-1.5 whitespace-nowrap">dB/in</th>
                <th className="text-right px-2 py-1.5 whitespace-nowrap">Escape</th>
                <th className="text-right px-2 py-1.5 whitespace-nowrap">Cost</th>
              </tr>
            </thead>
            <tbody>
              {(result.comparison || []).map((row) => {
                const isSel = row.id === result.processNodeId;
                return (
                  <tr
                    key={row.id}
                    onClick={() => onChange('processNode', row.id)}
                    className={`border-b border-[rgba(146,165,185,0.1)] cursor-pointer transition ${
                      isSel ? 'bg-[#53d1cc]/15 text-white font-semibold' : 'text-slate-300 hover:bg-white/5'
                    }`}
                  >
                    <td className="px-2 py-1.5 whitespace-nowrap">
                      <span className={row.feasible ? 'text-emerald-300 mr-1' : 'text-rose-400 mr-1'}>
                        {row.feasible ? '●' : '✕'}
                      </span>
                      {row.label}
                    </td>
                    <td className="text-right px-2 py-1.5 whitespace-nowrap">{row.sidewallDeg}°</td>
                    <td className="text-right px-2 py-1.5 whitespace-nowrap">{formatNum(row.wTopUm, 1, sep)} µm</td>
                    <td className="text-right px-2 py-1.5 whitespace-nowrap">{formatNum(row.z0Ohm, 1, sep)}</td>
                    <td className="text-right px-2 py-1.5 whitespace-nowrap">{formatNum(row.rDcOhmPerIn, 2, sep)} Ω</td>
                    <td className="text-right px-2 py-1.5 whitespace-nowrap">{formatNum(row.alphaTotalDbPerIn, 2, sep)}</td>
                    <td className="text-right px-2 py-1.5 whitespace-nowrap">{row.tracksPerChannel}t / {row.escapeSignalLayers}L</td>
                    <td className="text-right px-2 py-1.5 whitespace-nowrap">{formatNum(row.costIndex, 2, sep)}×</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {/* Warnings */}
        {result.warnings?.length > 0 && (
          <div className="mt-2 space-y-1">
            {result.warnings.map((w, idx) => (
              <div
                key={idx}
                className={`text-[11px] rounded px-2.5 py-1.5 border leading-snug ${
                  w.severity === 'FAIL'
                    ? 'bg-rose-500/10 border-rose-400/35 text-rose-200'
                    : 'bg-amber-500/10 border-amber-400/35 text-amber-200'
                }`}
              >
                <span className="font-mono font-bold mr-1.5">[{w.severity}]</span>
                {w.message}
              </div>
            ))}
          </div>
        )}
      </GroupBox>

      {/* flex-1 Live Recharts Engineering Sweep (Zero Black Voids!) */}
      <GroupBox
        title={
          chartView === 'loss'
            ? 'Insertion Loss α (dB/in) vs Frequency — mSAP vs Subtractive Etch'
            : 'Required BGA Escape Signal Layers vs Ball Pitch (mm)'
        }
        badge={chartView === 'loss' ? `Saving ${formatNum(result.lossSavingDb, 2, sep)} dB` : `${result.bgaMatrixSize}×${result.bgaMatrixSize} BGA`}
        headerRight={
          <div className="flex gap-1">
            <button
              type="button"
              onClick={() => setChartView('loss')}
              className={`px-2 py-0.5 rounded text-[10px] font-mono border cursor-pointer ${
                chartView === 'loss'
                  ? 'bg-[#53d1cc]/20 border-[#53d1cc] text-white font-semibold'
                  : 'bg-[#101824] border-[rgba(146,165,185,0.2)] text-slate-300'
              }`}
            >
              Loss (GHz)
            </button>
            <button
              type="button"
              onClick={() => setChartView('pitch')}
              className={`px-2 py-0.5 rounded text-[10px] font-mono border cursor-pointer ${
                chartView === 'pitch'
                  ? 'bg-[#53d1cc]/20 border-[#53d1cc] text-white font-semibold'
                  : 'bg-[#101824] border-[rgba(146,165,185,0.2)] text-slate-300'
              }`}
            >
              BGA Pitch
            </button>
          </div>
        }
        className="flex-1 min-h-[225px] flex flex-col"
      >
        <div className="flex-1 min-h-[170px] w-full bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded-lg p-2 flex flex-col">
          <div className="relative flex-1 min-h-[155px] w-full">
            <div className="absolute inset-0">
              <ResponsiveContainer width="100%" height="100%">
                {chartView === 'loss' ? (
                  <LineChart data={result.freqLossSweep || []} margin={{ top: 10, right: 16, left: -10, bottom: 2 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(146,165,185,0.14)" />
                    <XAxis
                      dataKey="freqGHz"
                      stroke="#94a3b8"
                      tick={{ fontSize: 10, fill: '#94a3b8' }}
                      tickFormatter={(v) => `${v}G`}
                    />
                    <YAxis stroke="#94a3b8" tick={{ fontSize: 10, fill: '#94a3b8' }} />
                    <Tooltip
                      contentStyle={{ background: '#0b1119', border: '1px solid rgba(83,209,204,0.35)', fontSize: 11 }}
                      formatter={(val, name) => [`${val} dB/in`, name]}
                      labelFormatter={(f) => `Frequency: ${f} GHz`}
                    />
                    <ReferenceLine x={result.freqGHz} stroke="#ddbb83" strokeDasharray="3 3" />
                    <Line type="monotone" dataKey="subDbIn" name="Subtractive (72°)" stroke="#f59e0b" strokeWidth={2} dot={false} />
                    <Line type="monotone" dataKey="msapDbIn" name="mSAP (88°)" stroke="#53d1cc" strokeWidth={2.4} dot={false} />
                    <Line type="monotone" dataKey="sapDbIn" name="SAP ABF (89°)" stroke="#a78bfa" strokeWidth={2} strokeDasharray="4 2" dot={false} />
                    <ReferenceDot
                      x={result.freqGHz}
                      y={Number((active.alphaTotalDbPerIn || 0).toFixed(3))}
                      r={4.5}
                      fill="#ddbb83"
                      stroke="#0b1119"
                      strokeWidth={2}
                    />
                  </LineChart>
                ) : (
                  <LineChart data={result.pitchSweep || []} margin={{ top: 10, right: 16, left: -10, bottom: 2 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(146,165,185,0.14)" />
                    <XAxis
                      dataKey="pitchMm"
                      stroke="#94a3b8"
                      tick={{ fontSize: 10, fill: '#94a3b8' }}
                      tickFormatter={(v) => `${v}mm`}
                    />
                    <YAxis stroke="#94a3b8" tick={{ fontSize: 10, fill: '#94a3b8' }} allowDecimals={false} />
                    <Tooltip
                      contentStyle={{ background: '#0b1119', border: '1px solid rgba(83,209,204,0.35)', fontSize: 11 }}
                      formatter={(val, name) => [`${val} sig layers`, name]}
                      labelFormatter={(p) => `BGA Pitch: ${p} mm`}
                    />
                    <ReferenceLine x={result.bgaPitchMm} stroke="#ddbb83" strokeDasharray="3 3" />
                    <Line type="stepAfter" dataKey="subLayers" name="Subtractive Layers" stroke="#f59e0b" strokeWidth={2} />
                    <Line type="stepAfter" dataKey="msapLayers" name="mSAP Layers" stroke="#53d1cc" strokeWidth={2.4} />
                    <Line type="stepAfter" dataKey="sapLayers" name="SAP (ABF) Layers" stroke="#a78bfa" strokeWidth={2} strokeDasharray="4 2" />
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
