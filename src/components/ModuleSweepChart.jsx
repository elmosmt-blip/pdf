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
  formatNum,
  smallLenUnit,
  toDisplaySmallLen,
  largeLenUnit,
  toDisplayLargeLen,
} from '../engine/units.js';

// Modules that already render their own dedicated full-height Recharts chart
export const SELF_CHARTED_MODULES = new Set([
  'via-properties',
  'er-effective',
  'pdn',
  'thermal',
  'embedded-resistors',
  'ppm-xtal',
  'xl-xc',
  'ohms-law',
  'ext-loss-roughness',
  'ext-iec-creepage',
  'ext-stencil-spi',
  'ext-fiber-weave',
  'ext-hdi-bga',
  'ext-serdes-channel',
  'ext-emi-slot-shield',
  'ext-ir-planar-mag',
  'ext-field-solver-2d',
  'ext-ipc7351-land-pattern',
  'ext-flex-rigidflex',
  'ext-laminate-cavity-qa',
  'ext-uhdi-msap',
]);

/**
 * Live Parametric Sensitivity Sweep Chart for all remaining 14 PCB modules.
 * Computes real engineering curves directly from activeModule.calculator and stretches
 * cleanly (`flex-1`) to fill the Center Calculator Pane with zero empty vertical space.
 */
export default function ModuleSweepChart({
  activeModule,
  inputs,
  globalOpts,
  programOpts,
}) {
  const id = activeModule?.id;
  const units = globalOpts.units;
  const sUnit = smallLenUnit(units);
  const lUnit = largeLenUnit(units);
  const sep = programOpts?.decimalSeparator || '.';

  const sweep = useMemo(() => {
    if (!activeModule || SELF_CHARTED_MODULES.has(id)) return null;
    const calc = (patch) => activeModule.calculator({ ...inputs, ...patch }, globalOpts, programOpts);

    switch (id) {
      case 'planar-inductors': {
        const turns = [2, 3, 4, 5, 6, 7, 8, 9, 10];
        return {
          title: 'Inductance (nH) & Quality Factor (Q) vs Turns (N)',
          badge: `Active N = ${inputs.turns} turns`,
          xLabel: 'N',
          line1: { key: 'y1', name: 'L (nH)', color: '#53d1cc' },
          line2: { key: 'y2', name: 'Q Factor', color: '#ddbb83' },
          data: turns.map((n) => {
            const r = calc({ turns: n });
            return { x: n, y1: Number(r.inductanceNh.toFixed(1)), y2: Number(r.qFactor.toFixed(1)) };
          }),
        };
      }

      case 'conductor-impedance': {
        const baseW = Math.max(3, inputs.widthMils || 17);
        const mults = [0.4, 0.55, 0.7, 0.85, 1.0, 1.2, 1.45, 1.75, 2.1];
        return {
          title: `Impedance Z0 (Ω) vs Conductor Width (${sUnit})`,
          badge: `Target Z0 = ${inputs.targetZ0 ?? 50} Ω`,
          xLabel: sUnit,
          refY: inputs.targetZ0 ?? 50,
          line1: { key: 'y1', name: 'Z0 (Ω)', color: '#53d1cc' },
          line2: { key: 'y2', name: 'Er_eff', color: '#a78bfa' },
          data: mults.map((m) => {
            const w = Math.max(2, baseW * m);
            const r = calc({ widthMils: w });
            return {
              x: Number(toDisplaySmallLen(w, units).toFixed(units === 'Metric' ? 2 : 1)),
              y1: Number(r.z0.toFixed(2)),
              y2: Number(r.erEff.toFixed(3)),
            };
          }),
        };
      }

      case 'conductor-properties': {
        const widths = [4, 6, 8, 10, 15, 20, 30, 40, 60];
        return {
          title: `IPC-2152 Current Capacity (A) & DC Resistance (mΩ) vs Width (${sUnit})`,
          badge: `ΔT = ${globalOpts.tempRiseC}°C`,
          xLabel: sUnit,
          line1: { key: 'y1', name: 'Max Current (A)', color: '#ddbb83' },
          line2: { key: 'y2', name: 'R_DC (mΩ)', color: '#f6c343' },
          data: widths.map((w) => {
            const r = calc({ widthMils: w });
            return {
              x: Number(toDisplaySmallLen(w, units).toFixed(units === 'Metric' ? 2 : 0)),
              y1: Number(r.maxCurrentAmps.toFixed(2)),
              y2: Number((r.rDcOhms * 1000).toFixed(2)),
            };
          }),
        };
      }

      case 'differential-pairs': {
        const spacings = [3, 4, 5, 6, 8, 10, 14, 18, 24];
        return {
          title: `Differential Zdiff (Ω) & NEXT Crosstalk (%) vs Spacing (${sUnit})`,
          badge: `Target Zdiff = ${inputs.targetZdiff ?? 100} Ω`,
          xLabel: sUnit,
          refY: inputs.targetZdiff ?? 100,
          line1: { key: 'y1', name: 'Zdiff (Ω)', color: '#53d1cc' },
          line2: { key: 'y2', name: 'NEXT (%)', color: '#f6c343' },
          data: spacings.map((sp) => {
            const r = calc({ spacingMils: sp });
            return {
              x: Number(toDisplaySmallLen(sp, units).toFixed(units === 'Metric' ? 2 : 0)),
              y1: Number(r.zDiff.toFixed(1)),
              y2: Number(r.nextPct.toFixed(2)),
            };
          }),
        };
      }

      case 'bandwidth': {
        const rts = [0.1, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 5.0];
        return {
          title: `Max Critical Trace Length (${lUnit}) & Knee BW (MHz) vs Risetime (ns)`,
          badge: `Sr = ${inputs.srFactor} · ${globalOpts.passiveCircuit}`,
          xLabel: 'ns',
          line1: { key: 'y1', name: `L_max (${lUnit})`, color: '#ddbb83' },
          line2: { key: 'y2', name: 'BW (MHz)', color: '#53d1cc' },
          data: rts.map((tr) => {
            const r = calc({ inputMethod: 'Signal Risetime', risetimeNs: tr });
            return {
              x: tr,
              y1: Number(toDisplayLargeLen(r.maxLengthIpcInches, units).toFixed(2)),
              y2: Number(Math.min(4000, r.bandwidthMHz).toFixed(0)),
            };
          }),
        };
      }

      case 'wavelength': {
        const freqs = [100, 250, 500, 1000, 2400, 5000, 10000, 15000, 20000];
        return {
          title: 'Guided Quarter-Wave (λ/4) & Half-Wave (λ/2) vs Frequency (MHz)',
          badge: `Er = ${formatNum(inputs.useCustomEr ? inputs.customEr : globalOpts.er, 2, sep)}`,
          xLabel: 'MHz',
          line1: { key: 'y1', name: 'λ/4 (mm)', color: '#53d1cc' },
          line2: { key: 'y2', name: 'λ/2 (mm)', color: '#a78bfa' },
          data: freqs.map((f) => {
            const r = calc({ freqVal: f, freqUnit: 'MHz' });
            return {
              x: f >= 1000 ? `${f / 1000}G` : `${f}M`,
              y1: Number(r.quarterWaveMm.toFixed(2)),
              y2: Number(r.halfWaveMm.toFixed(2)),
            };
          }),
        };
      }

      case 'padstack': {
        const leads = [12, 16, 20, 24, 28, 34, 40, 48, 56];
        return {
          title: `Finished Pad & Antipad Diameter (${sUnit}) vs Lead / Hole Size`,
          badge: `${inputs.densityLevel} · ${inputs.holeType}`,
          xLabel: sUnit,
          line1: { key: 'y1', name: `Pad (${sUnit})`, color: '#ddbb83' },
          line2: { key: 'y2', name: `Antipad (${sUnit})`, color: '#53d1cc' },
          data: leads.map((ld) => {
            const r = calc({ leadDiamMils: ld });
            return {
              x: Number(toDisplaySmallLen(ld, units).toFixed(units === 'Metric' ? 2 : 0)),
              y1: Number(toDisplaySmallLen(r.padDiamMils, units).toFixed(2)),
              y2: Number(toDisplaySmallLen(r.antipadDiamMils, units).toFixed(2)),
            };
          }),
        };
      }

      case 'mechanical': {
        const layers = [2, 4, 6, 8, 10, 12, 14, 16];
        return {
          title: `Total Stack-up Thickness (${sUnit}) & Board Weight (g) vs Layer Count`,
          badge: `Active: ${inputs.layerCount} Layers`,
          xLabel: 'L',
          line1: { key: 'y1', name: `Thickness (${sUnit})`, color: '#53d1cc' },
          line2: { key: 'y2', name: 'Mass (g)', color: '#f6c343' },
          data: layers.map((lc) => {
            const r = calc({ layerCount: lc });
            return {
              x: `${lc}L`,
              y1: Number(toDisplaySmallLen(r.totalThicknessMils, units).toFixed(units === 'Metric' ? 2 : 1)),
              y2: Number(r.totalMassG.toFixed(1)),
            };
          }),
        };
      }

      case 'min-spacing': {
        const volts = [30, 50, 100, 150, 250, 400, 600, 800, 1000];
        return {
          title: `IPC Minimum Clearance (${sUnit}) vs Peak Working Voltage (V)`,
          badge: `${inputs.standard} · Alt ${inputs.altitudeM}m`,
          xLabel: 'V',
          line1: { key: 'y1', name: `Min (${sUnit})`, color: '#f6c343' },
          line2: { key: 'y2', name: `Rec. (${sUnit})`, color: '#ddbb83' },
          data: volts.map((v) => {
            const r = calc({ voltagePeak: v });
            return {
              x: `${v}V`,
              y1: Number(toDisplaySmallLen(r.minMils, units).toFixed(2)),
              y2: Number(toDisplaySmallLen(r.recommendedMils, units).toFixed(2)),
            };
          }),
        };
      }

      case 'fusing-current': {
        const times = [0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 3.0, 4.0, 5.0];
        return {
          title: 'Onderdonk Fusing Current (A) vs Fault Pulse Duration (s)',
          badge: `Width = ${formatNum(toDisplaySmallLen(inputs.widthMils, units), 1, sep)} ${sUnit}`,
          xLabel: 's',
          line1: { key: 'y1', name: 'I_fuse (A)', color: '#f6c343' },
          line2: null,
          data: times.map((t) => {
            const r = calc({ timeSeconds: t });
            return { x: `${t}s`, y1: Number(r.fusingCurrentAmps.toFixed(2)) };
          }),
        };
      }

      case 'embedded-resistors': {
        const ratios = [0.5, 1, 2, 3, 4, 6, 8, 10, 12];
        const w = Math.max(5, inputs.widthMils || 50);
        return {
          title: 'Buried Film Resistance (Ω) & Max Power Rating (W) vs Aspect Ratio (L/W)',
          badge: `${inputs.sheetResistance} Ω/sq`,
          xLabel: 'sq',
          line1: { key: 'y1', name: 'Resistance (Ω)', color: '#53d1cc' },
          line2: { key: 'y2', name: 'Max Power (W)', color: '#ddbb83' },
          data: ratios.map((sq) => {
            const r = calc({ lengthMils: w * sq, widthMils: w });
            return { x: `${sq}×`, y1: Number(r.ohms.toFixed(1)), y2: Number(r.maxPowerW.toFixed(3)) };
          }),
        };
      }

      case 'ppm-xtal': {
        const yrs = [1, 2, 3, 5, 7, 10, 12, 15, 20];
        return {
          title: 'Cumulative Crystal Drift (PPM) & Annual Timing Error (s/yr) vs Operating Life',
          badge: `${inputs.nominalFreq} ${inputs.freqUnit}`,
          xLabel: 'yr',
          line1: { key: 'y1', name: 'Total PPM', color: '#53d1cc' },
          line2: { key: 'y2', name: 'Drift (s/yr)', color: '#f6c343' },
          data: yrs.map((y) => {
            const r = calc({ years: y });
            return { x: `${y}y`, y1: Number(r.totalPpm.toFixed(1)), y2: Number(r.driftSecPerYear.toFixed(1)) };
          }),
        };
      }

      case 'ohms-law': {
        const R = Math.max(0.1, Number(inputs.ohms) || 12);
        const maxV = Math.max(12, Math.ceil((Number(inputs.volts) || 12) * 2));
        return {
          title: `Load Power Curve P(W) & Current I(A) vs Voltage at R = ${formatNum(R, 2, sep)} Ω`,
          badge: `E-I-R-P Characteristic`,
          xLabel: 'V',
          line1: { key: 'y1', name: 'Power (W)', color: '#f6c343' },
          line2: { key: 'y2', name: 'Current (A)', color: '#ddbb83' },
          data: Array.from({ length: 9 }, (_, i) => {
            const v = Number(((maxV * (i + 1)) / 9).toFixed(1));
            const curr = v / R;
            return { x: `${v}V`, y1: Number((v * curr).toFixed(2)), y2: Number(curr.toFixed(2)) };
          }),
        };
      }

      case 'conversion': {
        const awgs = [10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30];
        return {
          title: 'ASTM B258 Wire Gauge Reference — Diameter (mm) & Resistance (Ω/km)',
          badge: `Selected AWG ${inputs.awgNum}`,
          xLabel: 'AWG',
          line1: { key: 'y1', name: 'Diam (mm)', color: '#53d1cc' },
          line2: { key: 'y2', name: 'Ω/km', color: '#f6c343' },
          data: awgs.map((g) => {
            const r = calc({ awgNum: g });
            return {
              x: `#${g}`,
              y1: Number(r.awg.diamMm.toFixed(3)),
              y2: Number(r.awg.ohmPerKm.toFixed(1)),
            };
          }),
        };
      }

      case 'ext-stackup-planner': {
        const hs = [2.5, 3.5, 4.5, 5.5, 7.0, 9.0, 12.0, 16.0];
        return {
          title: `Synthesized Trace Width (${sUnit}) & Er_eff vs Prepreg Dielectric H (${sUnit})`,
          badge: `Target ${inputs.targetImpedance} Ω (${inputs.lineType})`,
          xLabel: sUnit,
          line1: { key: 'y1', name: `Solved W (${sUnit})`, color: '#53d1cc' },
          line2: { key: 'y2', name: 'Er_eff', color: '#ddbb83' },
          data: hs.map((h) => {
            const r = calc({ prepregHeightMils: h, solveMode: 'solveW' });
            return {
              x: Number(toDisplaySmallLen(h, units).toFixed(units === 'Metric' ? 2 : 1)),
              y1: Number(toDisplaySmallLen(r.solvedWidthMils, units).toFixed(units === 'Metric' ? 3 : 2)),
              y2: Number(r.erEff.toFixed(3)),
            };
          }),
        };
      }

      case 'ext-via-stitching': {
        const stubs = [5, 10, 18, 26, 35, 45, 55, 65];
        return {
          title: `Stub Quarter-Wave Resonance f_q (GHz) vs Stub Length (${sUnit})`,
          badge: `f_knee = ${inputs.inputMode === 'risetime' ? `${(350 / Math.max(5, inputs.riseTimePs)).toFixed(1)}` : inputs.freqGHz} GHz`,
          xLabel: sUnit,
          refY: inputs.inputMode === 'risetime' ? Number((350 / Math.max(5, inputs.riseTimePs)).toFixed(2)) : inputs.freqGHz,
          line1: { key: 'y1', name: 'f_quarter (GHz)', color: '#53d1cc' },
          line2: null,
          data: stubs.map((st) => {
            const r = calc({ stubLengthMils: st, backdrillEnabled: false });
            return {
              x: Number(toDisplaySmallLen(st, units).toFixed(units === 'Metric' ? 2 : 0)),
              y1: Number((r.stubQuarterWaveGHz || 0).toFixed(2)),
            };
          }),
        };
      }

      case 'ext-dfm-mask-ring': {
        const exps = [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0];
        return {
          title: `Residual Solder Mask Web (${sUnit}) & Bridging Risk (%) vs Mask Expansion`,
          badge: `Pad Gap = ${formatNum(toDisplaySmallLen(inputs.padToPadGapMils, units), units === 'Metric' ? 2 : 1, sep)} ${sUnit}`,
          xLabel: sUnit,
          refY: Number(toDisplaySmallLen(inputs.minMaskWebMils, units).toFixed(2)),
          line1: { key: 'y1', name: `Mask Web (${sUnit})`, color: '#53d1cc' },
          line2: { key: 'y2', name: 'Bridging (%)', color: '#f6c343' },
          data: exps.map((ex) => {
            const r = calc({ maskExpansionMils: ex });
            return {
              x: Number(toDisplaySmallLen(ex, units).toFixed(units === 'Metric' ? 3 : 1)),
              y1: Number(toDisplaySmallLen(r.maskWebMils, units).toFixed(units === 'Metric' ? 3 : 2)),
              y2: Number(r.bridgingRiskPct.toFixed(0)),
            };
          }),
        };
      }

      default:
        return null;
    }
  }, [activeModule, id, inputs, globalOpts, programOpts, units, sUnit, lUnit, sep]);

  if (!sweep) return null;

  return (
    <div className="flex-1 min-h-[205px] smt-card p-3.5 flex flex-col gap-2">
      <div className="flex items-center justify-between gap-2 pb-1.5 border-b border-[rgba(146,165,185,0.16)]">
        <span className="smt-section-title truncate">{sweep.title}</span>
        <span className="smt-gold-badge px-2 py-0.5 shrink-0">
          {sweep.badge}
        </span>
      </div>

      <div className="flex-1 min-h-[160px] w-full bg-[#0b1119] border border-[rgba(146,165,185,0.16)] rounded-lg p-2 flex flex-col">
        <div className="relative flex-1 min-h-[144px] w-full">
          <div className="absolute inset-0">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={sweep.data} margin={{ top: 6, right: 12, left: -12, bottom: 2 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(146,165,185,0.14)" />
                <XAxis dataKey="x" tick={{ fill: '#94a3b8', fontSize: 10 }} stroke="rgba(146,165,185,0.22)" />
                <YAxis
                  yAxisId="left"
                  domain={['auto', 'auto']}
                  padding={{ top: 10, bottom: 10 }}
                  tick={{ fill: sweep.line1.color, fontSize: 10 }}
                  stroke="rgba(146,165,185,0.22)"
                />
                {sweep.line2 && (
                  <YAxis
                    yAxisId="right"
                    orientation="right"
                    domain={['auto', 'auto']}
                    padding={{ top: 10, bottom: 10 }}
                    tick={{ fill: sweep.line2.color, fontSize: 10 }}
                    stroke="rgba(146,165,185,0.22)"
                  />
                )}
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#10161e',
                    borderColor: 'rgba(146,165,185,0.28)',
                    borderRadius: '8px',
                    fontSize: 11,
                    color: '#edf2f7',
                  }}
                />
                {sweep.refY !== undefined && (
                  <ReferenceLine yAxisId="left" y={sweep.refY} stroke="#ddbb83" strokeDasharray="4 4" />
                )}
                <Line
                  yAxisId="left"
                  type="monotone"
                  dataKey={sweep.line1.key}
                  name={sweep.line1.name}
                  stroke={sweep.line1.color}
                  strokeWidth={2}
                  dot={{ r: 2.5 }}
                />
                {sweep.line2 && (
                  <Line
                    yAxisId="right"
                    type="monotone"
                    dataKey={sweep.line2.key}
                    name={sweep.line2.name}
                    stroke={sweep.line2.color}
                    strokeWidth={2}
                    dot={{ r: 2 }}
                  />
                )}
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}
