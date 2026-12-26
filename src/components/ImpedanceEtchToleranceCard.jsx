import React from 'react';
import { GroupBox, NumField, ReadoutField } from './FieldWidgets.jsx';
import { formatNum, smallLenUnit, toDisplaySmallLen } from '../engine/units.js';

const ETCH_PRESETS = [
  { label: 'Ideal Rect (0)', value: 0 },
  { label: '1oz Outer (2.5)', value: 2.5 },
  { label: '1oz Inner (3.0)', value: 3.0 },
  { label: 'Precision (4.0)', value: 4.0 },
];

/**
 * Reusable v5.1 Panel: Trapezoidal Copper Etch Factor (IPC-A-600G) + 3σ Impedance Tolerance
 * Used by ConductorImpedanceTab, DifferentialPairsTab, and ExtStackupPlannerTab.
 */
export function ImpedanceEtchToleranceCard({
  inputs,
  etchInfo,
  tolerance3Sigma,
  isDifferential = false,
  units = 'Imperial',
  sep = '.',
  onChange,
  zLabel = 'Z₀',
  className = '',
}) {
  const sUnit = smallLenUnit(units);
  const ef = Number(inputs.etchFactor ?? 0);
  const tol = tolerance3Sigma;

  const badgeClass =
    tol?.verdict === 'PASS ±5%'
      ? 'bg-emerald-500/20 text-emerald-300 border-emerald-400/40'
      : tol?.verdict === 'PASS ±10%'
      ? 'bg-amber-500/20 text-amber-300 border-amber-400/40'
      : 'bg-rose-500/20 text-rose-300 border-rose-400/40';

  return (
    <GroupBox
      title={`Trapezoidal Etch Factor & 3σ Process Tolerance (${zLabel})`}
      badge="IPC-A-600G · 3σ RSS"
      className={className}
      headerRight={
        tol && (
          <span
            className={`px-2 py-0.5 rounded-full text-[10px] font-bold font-mono border ${badgeClass}`}
          >
            {tol.verdict} (±{formatNum(tol.tol3SigmaPct, 1, sep)}%)
          </span>
        )
      }
    >
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-3">
        {/* Left: Etch Factor Controls + W_bot / W_top readout */}
        <div className="xl:col-span-5 flex flex-col gap-2">
          <div className="flex flex-wrap gap-1">
            {ETCH_PRESETS.map((p) => {
              const active = Math.abs(ef - p.value) < 0.05;
              return (
                <button
                  key={p.label}
                  type="button"
                  onClick={() => onChange('etchFactor', p.value)}
                  className={`px-2 py-0.5 rounded text-[10px] font-mono transition border ${
                    active
                      ? 'bg-[#2a6b73] text-white border-[#53d1cc]'
                      : 'bg-[#0f1722] text-slate-300 border-slate-700 hover:border-[#53d1cc]/60'
                  }`}
                >
                  {p.label}
                </button>
              );
            })}
          </div>
          <div className="grid grid-cols-2 gap-2">
            <NumField
              label="Etch Factor (EF)"
              value={ef}
              onChange={(v) => onChange('etchFactor', Math.max(0, Math.min(20, v)))}
              step={0.5}
              min={0}
              max={20}
              hint={ef > 0 ? 'Trapezoid' : 'Rect'}
              tooltip="IPC-A-600G Etch Factor EF = T / [0.5*(W_bot - W_top)]. 0 = ideal rectangular."
            />
            <ReadoutField
              label="W_bot → W_top"
              rawText={
                etchInfo
                  ? `${formatNum(toDisplaySmallLen(etchInfo.wBottomMils, units), units === 'Metric' ? 3 : 2, sep)} → ${formatNum(toDisplaySmallLen(etchInfo.wTopMils, units), units === 'Metric' ? 3 : 2, sep)} ${sUnit}`
                  : '—'
              }
              highlight={etchInfo?.etchFactor > 0 ? 'amber' : 'default'}
            />
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 xl:grid-cols-2 gap-1.5">
            <NumField
              label="W Tol (±%)"
              value={inputs.tolWidthPct ?? 10}
              onChange={(v) => onChange('tolWidthPct', Math.max(0.5, Math.min(30, v)))}
              unit="%"
              step={1}
              min={0.5}
            />
            <NumField
              label="H Tol (±%)"
              value={inputs.tolHeightPct ?? 10}
              onChange={(v) => onChange('tolHeightPct', Math.max(0.5, Math.min(30, v)))}
              unit="%"
              step={1}
              min={0.5}
            />
            <NumField
              label="Dk Tol (±%)"
              value={inputs.tolDkPct ?? 5}
              onChange={(v) => onChange('tolDkPct', Math.max(0.5, Math.min(25, v)))}
              unit="%"
              step={1}
              min={0.5}
            />
            {isDifferential ? (
              <NumField
                label="S Tol (±%)"
                value={inputs.tolSpacingPct ?? 10}
                onChange={(v) => onChange('tolSpacingPct', Math.max(0.5, Math.min(30, v)))}
                unit="%"
                step={1}
                min={0.5}
              />
            ) : (
              <NumField
                label="Cu T Tol (±%)"
                value={inputs.tolCopperPct ?? 10}
                onChange={(v) => onChange('tolCopperPct', Math.max(0.5, Math.min(30, v)))}
                unit="%"
                step={1}
                min={0.5}
              />
            )}
          </div>
        </div>

        {/* Right: 3σ Spread Readouts + Sensitivity Variance Breakdown */}
        {tol && (
          <div className="xl:col-span-7 flex flex-col gap-2">
            <div className="grid grid-cols-3 gap-2">
              <ReadoutField
                label={`3σ Low (${zLabel})`}
                value={tol.z3SigmaMin}
                decimals={2}
                unit="Ω"
                sep={sep}
              />
              <ReadoutField
                label="3σ RSS Spread"
                rawText={`±${formatNum(tol.deltaZ3Sigma, 2, sep)} Ω (±${formatNum(tol.tol3SigmaPct, 2, sep)}%)`}
                highlight={
                  tol.verdict === 'PASS ±5%'
                    ? 'emerald'
                    : tol.verdict === 'PASS ±10%'
                    ? 'amber'
                    : 'red'
                }
              />
              <ReadoutField
                label={`3σ High (${zLabel})`}
                value={tol.z3SigmaMax}
                decimals={2}
                unit="Ω"
                sep={sep}
              />
            </div>

            <div className="grid grid-cols-2 gap-2">
              <ReadoutField
                label="Worst-Case Corner Span"
                rawText={`${formatNum(tol.zWcMin, 2, sep)} — ${formatNum(tol.zWcMax, 2, sep)} Ω`}
              />
              <ReadoutField
                label="Worst-Case Max Dev."
                rawText={`±${formatNum(tol.wcPct, 2, sep)} %`}
                highlight={tol.wcPct <= 10 ? 'emerald' : tol.wcPct <= 15 ? 'amber' : 'red'}
              />
            </div>

            {/* Variance contribution bars */}
            <div className="rounded bg-[#0d1520] border border-[rgba(146,165,185,0.16)] p-2">
              <div className="text-[10px] font-semibold uppercase tracking-wider text-[#9db4c8] mb-1.5">
                3σ Variance Sensitivity Drivers (RSS Share)
              </div>
              <div className="flex flex-col gap-1">
                {tol.sensitivities.map((s) => (
                  <div key={s.key} className="flex items-center gap-2 text-[10.5px] font-mono">
                    <span className="w-28 truncate text-slate-300 font-sans">{s.label}</span>
                    <div className="flex-1 h-1.5 rounded-full bg-slate-800 overflow-hidden">
                      <div
                        className="h-full rounded-full bg-[#53d1cc]"
                        style={{ width: `${Math.min(100, Math.max(2, s.sharePct))}%` }}
                      />
                    </div>
                    <span className="w-12 text-right text-[#ddbb83]">
                      {formatNum(s.sharePct, 0, sep)}%
                    </span>
                    <span className="w-16 text-right text-slate-400">
                      {s.sign > 0 ? '+' : '−'}
                      {formatNum(s.deltaZOhms, 2, sep)}Ω
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>
    </GroupBox>
  );
}
