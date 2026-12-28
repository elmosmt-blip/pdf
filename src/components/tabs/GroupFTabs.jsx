// ============================================================================
// High-Speed SerDes, Fiber Weave Skew & HDI BGA Extension Tabs (v7.0)
//   - EXT-7: Fiber Weave Effect (FWE) & Intra-Pair Skew (IPC-4412C)
//   - EXT-8: HDI Microvia Reliability & Fine-Pitch BGA Fanout (IPC-2226A / WP-023)
//   - EXT-9: SerDes Channel Budget, Causal Djordjevic-Sarkar & Touchstone (.s2p/.s4p)
// ============================================================================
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
import { Download } from 'lucide-react';
import {
  GroupBox,
  NumField,
  SelectField,
  ReadoutField,
  SliderField,
  ToggleSwitch,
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
  GLASS_WEAVE_STYLES,
  FWE_PROTOCOL_PRESETS,
} from '../../engine/calculators/ext_fiber_weave.js';
import { BGA_PITCH_PRESETS } from '../../engine/calculators/ext_hdi_bga.js';
import {
  SERDES_PROTOCOL_PRESETS,
  LAMINATE_LOSS_PRESETS,
  exportTouchstoneS2p,
  exportTouchstoneS4p,
} from '../../engine/calculators/ext_serdes_channel.js';

function triggerDownload(filename, text, mime = 'text/plain;charset=utf-8') {
  const blob = new Blob([text], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

// ============================================================================
// EXT-7: Fiber Weave Effect (FWE) & Intra-Pair Skew
// ============================================================================
export function ExtFiberWeaveTab({ inputs, result, globalOpts, programOpts, onChange }) {
  const units = globalOpts.units;
  const sUnit = smallLenUnit(units);
  const lUnit = largeLenUnit(units);
  const sep = programOpts.decimalSeparator || '.';

  const skewHighlight =
    result.status === 'critical' ? 'red' : result.status === 'warn' ? 'amber' : 'emerald';

  return (
    <div className="flex-1 flex flex-col gap-3">
      <div className="flex flex-col gap-3">
        <GroupBox title="IPC-4412 Glass Fabric & Pair Geometry" badge={result.glassFamily}>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
            <SelectField
              label="Glass Weave Style (IPC-4412C)"
              value={inputs.glassStyle}
              onChange={(v) => onChange('glassStyle', v)}
              options={Object.values(GLASS_WEAVE_STYLES).map((g) => ({ value: g.id, label: g.label }))}
              className="col-span-2 sm:col-span-3"
            />
            <SelectField
              label="Serial Protocol Budget"
              value={inputs.protocolId}
              onChange={(v) => onChange('protocolId', v)}
              options={Object.values(FWE_PROTOCOL_PRESETS).map((p) => ({ value: p.id, label: p.label }))}
              className="col-span-2 sm:col-span-3"
            />
            <div className="col-span-2 sm:col-span-3 grid grid-cols-1 sm:grid-cols-2 gap-2.5">
              <SelectField
                label="Routing Axis"
                value={inputs.routingAxis}
                onChange={(v) => onChange('routingAxis', v)}
                options={[
                  { value: 'Warp', label: 'Along Warp (Crosses Weft)' },
                  { value: 'Weft', label: 'Along Weft (Crosses Warp)' },
                ]}
              />
              <SelectField
                label="Prepreg Ply Count"
                value={String(inputs.plyCount)}
                onChange={(v) => onChange('plyCount', Number(v))}
                options={[
                  { value: '1', label: '1-Ply (Single Glass)' },
                  { value: '2', label: '2-Ply (Phase-Averaged)' },
                ]}
              />
            </div>
            <NumField
              label="Trace Width (W)"
              value={Number(toDisplaySmallLen(inputs.traceWidthMils, units).toFixed(units === 'Metric' ? 3 : 2))}
              onChange={(v) => onChange('traceWidthMils', fromDisplaySmallLen(v, units))}
              unit={sUnit}
              step={units === 'Metric' ? 0.01 : 0.25}
            />
            <NumField
              label="Pair Edge Gap (S)"
              value={Number(toDisplaySmallLen(inputs.pairSpacingMils, units).toFixed(units === 'Metric' ? 3 : 2))}
              onChange={(v) => onChange('pairSpacingMils', fromDisplaySmallLen(v, units))}
              unit={sUnit}
              step={units === 'Metric' ? 0.01 : 0.25}
            />
            <NumField
              label="Channel Length (L)"
              value={Number(toDisplayLargeLen(inputs.traceLengthIn, units).toFixed(2))}
              onChange={(v) => onChange('traceLengthIn', fromDisplayLargeLen(v, units))}
              unit={lUnit}
              step={units === 'Metric' ? 10 : 0.5}
            />
            <NumField
              label="Resin Matrix Dk"
              value={inputs.resinDk}
              onChange={(v) => onChange('resinDk', v)}
              step={0.1}
              min={2.1}
              max={4.5}
            />
            <SliderField
              label="Trace Rotation Angle vs Weave (θ)"
              value={inputs.routeAngleDeg}
              min={0}
              max={30}
              step={0.5}
              onChange={(v) => onChange('routeAngleDeg', v)}
              displayText={`${formatNum(inputs.routeAngleDeg, 1, sep)}°`}
              className="col-span-2"
            />
          </div>
        </GroupBox>

        <GroupBox title="Intra-Pair Skew & Mitigation Synthesis" badge={result.modulation}>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
            <ReadoutField
              label="Worst-Case Total Skew"
              value={result.totalSkewWorstPs}
              decimals={2}
              unit="ps"
              sep={sep}
              highlight={skewHighlight}
            />
            <ReadoutField
              label="Protocol Max / Target"
              rawText={`${formatNum(result.maxSkewPs, 1, sep)} / ${formatNum(result.targetSkewPs, 1, sep)} ps`}
              highlight={result.totalSkewWorstPs <= result.targetSkewPs ? 'emerald' : 'amber'}
            />
            <ReadoutField
              label="Effective Skew Rate"
              value={result.effectiveSkewPerInPs}
              decimals={2}
              unit="ps/in"
              sep={sep}
            />
            <ReadoutField
              label="Skew % of UI"
              value={result.skewUiPct}
              decimals={1}
              unit="% UI"
              sep={sep}
            />
            <ReadoutField
              label="DSE Exceedance Risk"
              value={result.dseProbPct}
              decimals={1}
              unit="%"
              sep={sep}
              highlight={result.dseProbPct > 10 ? 'red' : result.dseProbPct > 0 ? 'amber' : 'emerald'}
            />
            <ReadoutField
              label="Half-Pitch Resonance"
              rawText={result.isHalfPitchResonant ? `HIT (${formatNum(result.pitchRatio, 2)})` : `Clear (${formatNum(result.pitchRatio, 2)})`}
              highlight={result.isHalfPitchResonant ? 'amber' : 'emerald'}
            />
            <ReadoutField
              label="Optimal Rotation Angle"
              rawText={result.recommendedAngleDeg > 0 ? `≥ ${result.recommendedAngleDeg}°` : '0° OK'}
              highlight="emerald"
            />
            <ReadoutField
              label="Zig-Zag Leg (±10°)"
              rawText={`${formatNum(result.zigZagLegMm, 1, sep)} mm`}
            />
          </div>

          <div className="mt-2.5 space-y-1.5 border-t border-[rgba(146,165,185,0.16)] pt-2">
            {result.recommendations.map((rec, i) => (
              <div key={i} className="text-[11px] text-slate-300 bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded px-2.5 py-1.5 leading-snug">
                • {rec}
              </div>
            ))}
          </div>
        </GroupBox>
      </div>

      {/* Live Recharts Curve: Total Intra-Pair Skew vs Trace Rotation Angle (0°..30°) */}
      <GroupBox
        title="Intra-Pair Skew vs Trace Rotation Angle (0° → 30°)"
        badge={`Glass ${result.glassStyle}`}
        className="flex-1 min-h-[225px] flex flex-col"
      >
        <div className="flex-1 min-h-[165px] w-full bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded-lg p-2 flex flex-col">
          <div className="relative flex-1 min-h-[150px] w-full">
            <div className="absolute inset-0">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={result.angleSweep} margin={{ top: 8, right: 16, left: -8, bottom: 2 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(146,165,185,0.14)" />
                  <XAxis
                    dataKey="angleDeg"
                    type="number"
                    domain={[0, 30]}
                    unit="°"
                    tick={{ fill: '#94a3b8', fontSize: 10 }}
                  />
                  <YAxis unit=" ps" tick={{ fill: '#53d1cc', fontSize: 10 }} />
                  <Tooltip
                    contentStyle={{ backgroundColor: '#10161e', borderColor: 'rgba(146,165,185,0.28)', fontSize: 11 }}
                    labelFormatter={(a) => `Route Angle θ = ${a}°`}
                  />
                  <ReferenceLine
                    y={result.maxSkewPs}
                    stroke="#f43f5e"
                    strokeDasharray="4 3"
                    label={{ value: `Max ${result.maxSkewPs} ps`, fill: '#f43f5e', fontSize: 10, position: 'insideTopRight' }}
                  />
                  <ReferenceLine
                    y={result.targetSkewPs}
                    stroke="#f59e0b"
                    strokeDasharray="3 3"
                    label={{ value: `Target ${result.targetSkewPs} ps`, fill: '#f59e0b', fontSize: 10, position: 'insideBottomRight' }}
                  />
                  <Line type="monotone" dataKey="totalSkewPs" name="Worst Skew (ps)" stroke="#53d1cc" strokeWidth={2.3} dot={false} />
                  <ReferenceDot
                    x={Number(result.angleDeg.toFixed(1))}
                    y={Number(result.totalSkewWorstPs.toFixed(2))}
                    r={5}
                    fill="#ddbb83"
                    stroke="#0b1119"
                    strokeWidth={2}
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
// EXT-8: HDI Microvia Reliability & Fine-Pitch BGA Fanout (IPC-2226A / WP-023)
// ============================================================================
export function ExtHdiBgaTab({ inputs, result, programOpts, onChange }) {
  const sep = programOpts.decimalSeparator || '.';

  const applyPitchPreset = (pitchKey) => {
    const p = BGA_PITCH_PRESETS[pitchKey];
    if (!p) return;
    onChange({
      bgaPitchMm: p.pitchMm,
      bgaPadDiamMm: p.padDiamMm,
      microviaDiamMm: p.defaultViaDrillMm,
      microviaPadMm: p.defaultViaPadMm,
      minTraceMm: p.defaultTraceMm,
      minSpaceMm: p.defaultSpaceMm,
    });
  };

  const arHighlight =
    result.aspectRatio > 1.0 ? 'red' : result.aspectRatio > 0.8 ? 'amber' : 'emerald';
  const riskHighlight =
    result.riskScore >= 65 ? 'red' : result.riskScore >= 38 ? 'amber' : 'emerald';

  return (
    <div className="flex-1 flex flex-col gap-3">
      {/* Quick BGA Pitch Selector */}
      <div className="bg-[#0d1520] border border-[rgba(83,209,204,0.25)] rounded-xl p-2 flex flex-wrap items-center gap-1.5">
        <span className="text-[10px] font-mono uppercase text-[#ddbb83] font-bold px-1.5">BGA Pitch Presets:</span>
        {Object.values(BGA_PITCH_PRESETS).map((p) => (
          <button
            key={p.id}
            type="button"
            onClick={() => applyPitchPreset(p.id)}
            className={`px-2 py-0.5 rounded border text-[10.5px] font-mono transition cursor-pointer ${
              Math.abs(inputs.bgaPitchMm - p.pitchMm) < 0.01
                ? 'bg-[#53d1cc]/20 border-[#53d1cc] text-white font-semibold'
                : 'bg-[#101824] border-[rgba(146,165,185,0.2)] text-slate-300 hover:border-[#ddbb83]/60'
            }`}
          >
            {p.pitchMm.toFixed(2)} mm
          </button>
        ))}
      </div>

      <div className="flex flex-col gap-3">
        <GroupBox title="BGA Matrix & Microvia Stack Parameters">
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
            <NumField
              label="BGA Ball Pitch"
              value={inputs.bgaPitchMm}
              onChange={(v) => onChange('bgaPitchMm', v)}
              unit="mm"
              step={0.05}
              min={0.30}
            />
            <NumField
              label="BGA Pad Ø (NSMD)"
              value={inputs.bgaPadDiamMm}
              onChange={(v) => onChange('bgaPadDiamMm', v)}
              unit="mm"
              step={0.01}
              min={0.12}
            />
            <NumField
              label="Matrix Size (N × N)"
              value={inputs.bgaMatrixSize}
              onChange={(v) => onChange('bgaMatrixSize', v)}
              unit="rows"
              step={2}
              min={4}
              max={48}
            />
            <NumField
              label="PWR / GND Ball Share"
              value={inputs.powerGndBallPct}
              onChange={(v) => onChange('powerGndBallPct', v)}
              unit="%"
              step={5}
              min={10}
              max={65}
            />
            <NumField
              label="Min Trace / Space"
              value={inputs.minTraceMm}
              onChange={(v) => onChange({ minTraceMm: v, minSpaceMm: v })}
              unit="mm"
              step={0.005}
              min={0.03}
            />
            <NumField
              label="Build-Up Dielectric (h)"
              value={inputs.buildupDielMm}
              onChange={(v) => onChange('buildupDielMm', v)}
              unit="mm"
              step={0.005}
              min={0.03}
            />
            <NumField
              label="Laser Microvia Ø"
              value={inputs.microviaDiamMm}
              onChange={(v) => onChange('microviaDiamMm', v)}
              unit="mm"
              step={0.005}
              min={0.05}
            />
            <NumField
              label="Capture Land Pad Ø"
              value={inputs.microviaPadMm}
              onChange={(v) => onChange('microviaPadMm', v)}
              unit="mm"
              step={0.01}
              min={0.12}
            />
            <SelectField
              label="Microvia Arrangement"
              value={inputs.viaArrangement}
              onChange={(v) => onChange('viaArrangement', v)}
              options={['Staggered', 'Stacked']}
            />
            <SelectField
              label="Microvia Tiers"
              value={String(inputs.stackedTiers)}
              onChange={(v) => onChange('stackedTiers', Number(v))}
              options={[
                { value: '1', label: '1 Tier (1+N+1)' },
                { value: '2', label: '2 Tiers (2+N+2)' },
                { value: '3', label: '3 Tiers (3+N+3)' },
                { value: '4', label: '4 Tiers (ELIC)' },
              ]}
            />
            <SelectField
              label="Via Fill Technology"
              value={inputs.fillType}
              onChange={(v) => onChange('fillType', v)}
              options={['Copper-Filled (Cu)', 'Epoxy-Filled (VIPPO)', 'Conformal Plated']}
            />
            <NumField
              label="Reflow Cycles (260°C)"
              value={inputs.reflowCycles}
              onChange={(v) => onChange('reflowCycles', v)}
              unit="×"
              step={1}
              min={1}
              max={10}
            />
          </div>
        </GroupBox>

        <GroupBox title="Fanout & WP-023 Audit" badge={result.hdiArchitecture}>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
            <ReadoutField
              label="Microvia Aspect Ratio"
              rawText={`${formatNum(result.aspectRatio, 2, sep)}:1`}
              highlight={arHighlight}
            />
            <ReadoutField
              label="WP-023 Reflow Risk"
              rawText={`${formatNum(result.riskScore, 0, sep)} / 100`}
              highlight={riskHighlight}
            />
            <ReadoutField
              label="Fanout Strategy"
              rawText={result.fanoutStrategy}
              className="col-span-2"
            />
            <ReadoutField
              label="Escape Signal Layers"
              rawText={`${result.minSignalLayers} Sig (${result.recommendedTotalLayers}L Total)`}
              highlight="emerald"
            />
            <ReadoutField
              label="Tracks / Channel"
              rawText={`L1: ${result.tracksPerOuterChannel} · Inner: ${result.tracksPerInnerChannel}`}
            />
            <ReadoutField
              label="Capture Annular Ring"
              value={result.captureAnnularRingUm}
              decimals={0}
              unit="µm"
              sep={sep}
              highlight={result.captureAnnularRingUm < 50 ? 'red' : 'emerald'}
            />
            <ReadoutField
              label="Rel. Fab Cost / Lam"
              rawText={`${formatNum(result.relativeCostIndex, 2, sep)}× (${result.laminationCycles} lam)`}
            />
            <ReadoutField
              label="Routing Channel Gap"
              rawText={`L1: ${formatNum(result.outerChannelGapMm, 3, sep)} · In: ${formatNum(result.innerChannelGapMm, 3, sep)} mm`}
            />
            <ReadoutField
              label="Z-CTE Reflow Strain"
              value={result.zStrainPct}
              decimals={2}
              unit="%"
              sep={sep}
              highlight={result.zStrainPct > 1.0 ? 'amber' : 'teal'}
            />
            <ReadoutField
              label="Signal / Total Balls"
              rawText={`${result.signalBalls} / ${result.totalBalls} balls`}
            />
            <ReadoutField
              label="IPC-WP-023 Tier"
              rawText={result.wp023Tier}
              highlight={riskHighlight}
            />
          </div>

          {result.crosstalkAudit && (
            <div className="mt-2 bg-[#0b1119] border border-[rgba(83,209,204,0.22)] rounded-lg p-2 grid grid-cols-2 gap-1.5 text-[10px] font-mono">
              <div>
                <span className="text-[#94a3b8] block text-[8.5px] uppercase">IPC-2226A Class</span>
                <span className="text-[#53d1cc] font-semibold">
                  {result.ipc2226Type} ({result.ipc2226Notation})
                </span>
              </div>
              <div>
                <span className="text-[#94a3b8] block text-[8.5px] uppercase">Laser Ablation</span>
                <span className="text-[#ddbb83] font-semibold">{result.crosstalkAudit.laserSystem}</span>
              </div>
              <div>
                <span className="text-[#94a3b8] block text-[8.5px] uppercase">NEXT L_sat (tr·vp/2)</span>
                <span className="text-white font-semibold">
                  {formatNum(result.crosstalkAudit.nextSatLengthIn, 3, sep)} in ({formatNum(result.crosstalkAudit.nextSatLengthMm, 1, sep)} mm)
                </span>
              </div>
              <div>
                <span className="text-[#94a3b8] block text-[8.5px] uppercase">Spacing Rule ({result.crosstalkAudit.spacingRatioW}W)</span>
                <span className={result.crosstalkAudit.spacingRatioW >= 2 ? 'text-emerald-300 font-semibold' : 'text-amber-300 font-semibold'}>
                  {result.crosstalkAudit.spacingRuleVerdict}
                </span>
              </div>
            </div>
          )}

          <div className="mt-auto space-y-1.5 border-t border-[rgba(146,165,185,0.16)] pt-2">
            {result.warnings.map((w, i) => (
              <div key={i} className="text-[11px] text-slate-300 bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded px-2.5 py-1.5 leading-snug">
                • {w}
              </div>
            ))}
          </div>
        </GroupBox>
      </div>

      {/* Live Recharts Curve: Stacked vs Staggered WP-023 Risk vs Aspect Ratio */}
      <GroupBox
        title="IPC-WP-023 Reflow Fatigue Risk vs Microvia Aspect Ratio (Stacked vs Staggered)"
        badge={`Active AR ${formatNum(result.aspectRatio, 2, sep)}:1`}
        className="flex-1 min-h-[225px] flex flex-col"
      >
        <div className="flex-1 min-h-[165px] w-full bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded-lg p-2 flex flex-col">
          <div className="relative flex-1 min-h-[150px] w-full">
            <div className="absolute inset-0">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={result.arReliabilitySweep} margin={{ top: 10, right: 16, left: -10, bottom: 2 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(146,165,185,0.14)" />
                  <XAxis dataKey="ar" type="number" domain={[0.4, 1.25]} tick={{ fill: '#94a3b8', fontSize: 10 }} />
                  <YAxis domain={[0, 100]} tick={{ fill: '#53d1cc', fontSize: 10 }} />
                  <Tooltip
                    contentStyle={{ backgroundColor: '#10161e', borderColor: 'rgba(146,165,185,0.28)', fontSize: 11 }}
                    labelFormatter={(a) => `Aspect Ratio = ${a}:1`}
                  />
                  <ReferenceLine
                    x={0.8}
                    stroke="#f59e0b"
                    strokeDasharray="3 3"
                    label={{ value: '0.8:1 Fab Sweet Spot', fill: '#f59e0b', fontSize: 9.5, position: 'insideTopRight', dx: -4 }}
                  />
                  <ReferenceLine
                    x={1.0}
                    stroke="#f43f5e"
                    strokeDasharray="4 3"
                    label={{ value: '1.0:1 IPC-2226A Max', fill: '#f43f5e', fontSize: 9.5, position: 'insideTopLeft', dx: 4 }}
                  />
                  <Line type="monotone" dataKey="stackedRisk" name="Stacked Risk" stroke="#f43f5e" strokeWidth={2.2} dot={false} />
                  <Line type="monotone" dataKey="staggeredRisk" name="Staggered Risk" stroke="#53d1cc" strokeWidth={2.2} dot={false} />
                  <ReferenceDot
                    x={Number(Math.min(1.25, Math.max(0.4, result.aspectRatio)).toFixed(2))}
                    y={Number(result.riskScore.toFixed(1))}
                    r={5}
                    fill="#ddbb83"
                    stroke="#0b1119"
                    strokeWidth={2}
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
// EXT-9: SerDes Channel Budget, Causal Djordjevic-Sarkar & Touchstone (.s2p/.s4p)
// ============================================================================
export function ExtSerdesChannelTab({ inputs, result, globalOpts, programOpts, onChange }) {
  const units = globalOpts.units;
  const lUnit = largeLenUnit(units);
  const sep = programOpts.decimalSeparator || '.';

  const handleProtocolChange = (id) => {
    const p = SERDES_PROTOCOL_PRESETS[id];
    if (!p) return;
    onChange({
      protocolId: id,
      zDiffActualOhm: p.zDiffTargetOhm,
      pkgLossDb: p.pkgLossDefaultDb,
      marginDb: p.marginDefaultDb,
    });
  };

  const applyLaminatePreset = (id) => {
    const l = LAMINATE_LOSS_PRESETS[id];
    if (!l) return;
    onChange({ erRef: l.erRef, tanDRef: l.tanDRef, fRefGhz: l.fRefGhz });
  };

  const ilHighlight =
    result.budgetHeadroomDb < 0 ? 'red' : result.budgetHeadroomDb < 2.5 ? 'amber' : 'emerald';

  return (
    <div className="flex-1 flex flex-col gap-3">
      {/* Quick Low-Loss Laminate + Touchstone Export Bar */}
      <div className="bg-[#0d1520] border border-[rgba(221,187,131,0.28)] rounded-xl p-2 flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-1">
          <span className="text-[10px] font-mono uppercase text-[#ddbb83] font-bold px-1">Laminate:</span>
          {Object.values(LAMINATE_LOSS_PRESETS).map((l) => (
            <button
              key={l.id}
              type="button"
              onClick={() => applyLaminatePreset(l.id)}
              className="px-2 py-0.5 rounded bg-[#101824] border border-[rgba(146,165,185,0.22)] hover:border-[#53d1cc]/65 text-[10px] font-mono text-slate-200 cursor-pointer"
            >
              {l.id.toUpperCase()}
            </button>
          ))}
        </div>
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() =>
              triggerDownload(
                `serdes-${result.protocolId}.s2p`,
                exportTouchstoneS2p(result)
              )
            }
            className="px-2.5 py-1 rounded-md bg-[#53d1cc]/15 border border-[#53d1cc]/55 hover:bg-[#53d1cc]/25 text-[10.5px] font-mono font-semibold text-[#6edcd8] inline-flex items-center gap-1 cursor-pointer"
          >
            <Download className="w-3 h-3" />
            Export .s2p
          </button>
          <button
            type="button"
            onClick={() =>
              triggerDownload(
                `serdes-${result.protocolId}.s4p`,
                exportTouchstoneS4p(result)
              )
            }
            className="px-2.5 py-1 rounded-md bg-[#ddbb83]/15 border border-[#ddbb83]/55 hover:bg-[#ddbb83]/25 text-[10.5px] font-mono font-semibold text-[#ddbb83] inline-flex items-center gap-1 cursor-pointer"
          >
            <Download className="w-3 h-3" />
            Export .s4p
          </button>
        </div>
      </div>

      <div className="flex flex-col gap-3">
        <GroupBox title="SerDes Protocol & Causal Djordjevic-Sarkar Inputs">
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
            <SelectField
              label="SerDes Standard"
              value={inputs.protocolId}
              onChange={handleProtocolChange}
              options={Object.values(SERDES_PROTOCOL_PRESETS).map((p) => ({ value: p.id, label: p.label }))}
              className="col-span-2 sm:col-span-3"
            />
            <NumField
              label="Datasheet Dk @ f_ref"
              value={inputs.erRef}
              onChange={(v) => onChange('erRef', v)}
              step={0.05}
              min={1.8}
            />
            <NumField
              label="Datasheet tan δ @ f_ref"
              value={inputs.tanDRef}
              onChange={(v) => onChange('tanDRef', v)}
              step={0.0005}
              min={0.0005}
            />
            <NumField
              label="Channel Trace Length"
              value={Number(toDisplayLargeLen(inputs.traceLengthIn, units).toFixed(2))}
              onChange={(v) => onChange('traceLengthIn', fromDisplayLargeLen(v, units))}
              unit={lUnit}
              step={units === 'Metric' ? 10 : 0.5}
            />
            <NumField
              label="Actual Diff Z_diff"
              value={inputs.zDiffActualOhm}
              onChange={(v) => onChange('zDiffActualOhm', v)}
              unit="Ω"
              step={1}
            />
            <NumField
              label="Copper Roughness Rq"
              value={inputs.hurayRoughnessUm}
              onChange={(v) => onChange('hurayRoughnessUm', v)}
              unit="µm"
              step={0.1}
              min={0.05}
            />
            <NumField
              label="Transition Via Pairs"
              value={inputs.viaPairs}
              onChange={(v) => onChange('viaPairs', v)}
              step={1}
              min={0}
              max={16}
            />
            <NumField
              label="Connectors (CEM/B2B)"
              value={inputs.connectorCount}
              onChange={(v) => onChange('connectorCount', v)}
              step={1}
              min={0}
              max={4}
            />
            <NumField
              label="IC Package Loss (TX+RX)"
              value={inputs.pkgLossDb}
              onChange={(v) => onChange('pkgLossDb', v)}
              unit="dB"
              step={0.5}
              min={0}
            />
            <ToggleSwitch
              label="Backdrill Via Stubs (≤ 8 mil)"
              checked={Boolean(inputs.backdrilled)}
              onChange={(v) => onChange('backdrilled', v)}
              className="col-span-2 sm:col-span-3"
            />
          </div>
        </GroupBox>

        <GroupBox title={`Channel Loss Budget @ ${result.nyquistGhz} GHz Nyquist`} badge={result.modulation}>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
            <ReadoutField
              label="Total Channel IL"
              value={result.totalInsertionLossDb}
              decimals={2}
              unit="dB"
              sep={sep}
              highlight={ilHighlight}
            />
            <ReadoutField
              label="Budget Headroom"
              rawText={`${result.budgetHeadroomDb >= 0 ? '+' : ''}${formatNum(result.budgetHeadroomDb, 2, sep)} dB`}
              highlight={ilHighlight}
            />
            <ReadoutField
              label="SDD21 / Return Loss"
              rawText={`${formatNum(result.sdd21NyquistDb, 1, sep)} / ${formatNum(result.returnLossNyquistDb, 1, sep)} dB`}
              highlight={result.returnLossNyquistDb < result.maxReturnLossDb ? 'amber' : 'emerald'}
            />
            <ReadoutField
              label="Max Compliant Reach"
              value={toDisplayLargeLen(result.maxReachIn, units)}
              decimals={1}
              unit={lUnit}
              sep={sep}
            />
            <ReadoutField
              label="Causal Dk / tan δ (Nyq)"
              rawText={`${formatNum(result.erAtNyquist, 3, sep)} / ${formatNum(result.tanDAtNyquist, 4, sep)}`}
            />
            <ReadoutField
              label="Trace Loss (Cond + Diel)"
              rawText={`${formatNum(result.traceLossDb, 2, sep)} dB (${formatNum(result.traceLossPerInDb, 2, sep)}/in)`}
            />
            <ReadoutField
              label="Via / Conn / Pkg Loss"
              rawText={`${formatNum(result.viaLossDb, 1, sep)} + ${formatNum(result.connLossDb, 1, sep)} + ${formatNum(result.pkgLossDb, 1, sep)} dB`}
            />
            <ReadoutField
              label="Est. CTLE Boost"
              rawText={`${formatNum(result.reqCtleDb, 1, sep)} dB${result.pam4PenaltyDb > 0 ? ' (PAM4 −9.5dB)' : ''}`}
            />
          </div>
          <div className="mt-2 text-[10.5px] font-mono text-slate-400 bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded px-2.5 py-1.5">
            RLGC({result.nyquistGhz}GHz): R={formatNum(result.RpulNyquist, 1, sep)} Ω/m · L={formatNum(result.LpulNyquistNhM, 0, sep)} nH/m · C={formatNum(result.CpulNyquistPfM, 1, sep)} pF/m · G={formatNum(result.GpulNyquist, 3, sep)} S/m
          </div>
        </GroupBox>
      </div>

      {/* Live Recharts Mixed-Mode SDD21 Insertion Loss & SDD11 Return Loss Sweep */}
      <GroupBox
        title="Causal Mixed-Mode S-Parameters: SDD21 (IL) & SDD11 (RL) vs Frequency (GHz)"
        badge={`Nyquist ${result.nyquistGhz} GHz`}
        className="flex-1 min-h-[225px] flex flex-col"
      >
        <div className="flex-1 min-h-[165px] w-full bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded-lg p-2 flex flex-col">
          <div className="relative flex-1 min-h-[150px] w-full">
            <div className="absolute inset-0">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={result.freqSweep} margin={{ top: 8, right: 16, left: -10, bottom: 2 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(146,165,185,0.14)" />
                  <XAxis dataKey="fGhz" type="number" unit=" GHz" tick={{ fill: '#94a3b8', fontSize: 10 }} />
                  <YAxis domain={[-45, 0]} unit=" dB" tick={{ fill: '#53d1cc', fontSize: 10 }} />
                  <Tooltip
                    contentStyle={{ backgroundColor: '#10161e', borderColor: 'rgba(146,165,185,0.28)', fontSize: 11 }}
                    labelFormatter={(f) => `Frequency = ${f} GHz`}
                  />
                  <ReferenceLine
                    x={result.nyquistGhz}
                    stroke="#ddbb83"
                    strokeDasharray="4 3"
                    label={{ value: `Nyquist ${result.nyquistGhz} GHz`, fill: '#ddbb83', fontSize: 10, position: 'insideTopRight' }}
                  />
                  <ReferenceLine
                    y={-result.totalBudgetDb}
                    stroke="#f43f5e"
                    strokeDasharray="3 3"
                    label={{ value: `Budget −${result.totalBudgetDb} dB`, fill: '#f43f5e', fontSize: 10, position: 'insideBottomLeft' }}
                  />
                  <Line type="monotone" dataKey="sdd21Db" name="SDD21 (dB)" stroke="#53d1cc" strokeWidth={2.3} dot={false} />
                  <Line type="monotone" dataKey="sdd11Db" name="SDD11 (dB)" stroke="#f59e0b" strokeWidth={1.8} strokeDasharray="4 2" dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      </GroupBox>
    </div>
  );
}
