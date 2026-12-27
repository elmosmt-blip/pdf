// ============================================================================
// EXT-7: Fiber Weave Effect (FWE) & Intra-Pair Skew Calculator (v7.0)
// Standards: IPC-4412C Woven E-Glass Fabrics, PCI-SIG Gen4/5/6, IEEE 802.3ck, USB4
// ============================================================================
import { MIL_TO_MM } from '../units.js';

const C_IN_PER_NS = 11.802852677; // Speed of light in inches / ns

export const GLASS_WEAVE_STYLES = {
  '106': {
    id: '106',
    label: '106 (Std E-Glass · 56×56 · 70% Resin)',
    family: 'Standard E-Glass',
    spread: false,
    warpEndsPerIn: 56,
    weftPicksPerIn: 56,
    warpPitchMils: 1000 / 56, // 17.86 mil
    weftPitchMils: 1000 / 56,
    bundleFillRatio: 0.44,
    resinPct: 70,
    dkGlass: 6.2,
    dkResin: 3.1,
    thicknessMils: 2.0,
    skewMitigationFactor: 1.0,
    costPremiumPct: 0,
  },
  '1080': {
    id: '1080',
    label: '1080 (Std E-Glass · 60×47 · Asymmetric)',
    family: 'Standard E-Glass',
    spread: false,
    warpEndsPerIn: 60,
    weftPicksPerIn: 47,
    warpPitchMils: 1000 / 60, // 16.67 mil
    weftPitchMils: 1000 / 47, // 21.28 mil
    bundleFillRatio: 0.50,
    resinPct: 62,
    dkGlass: 6.2,
    dkResin: 3.1,
    thicknessMils: 2.8,
    skewMitigationFactor: 1.0,
    costPremiumPct: 0,
  },
  '2116': {
    id: '2116',
    label: '2116 (Std E-Glass · 60×58 · Mid-Pitch)',
    family: 'Standard E-Glass',
    spread: false,
    warpEndsPerIn: 60,
    weftPicksPerIn: 58,
    warpPitchMils: 1000 / 60,
    weftPitchMils: 1000 / 58,
    bundleFillRatio: 0.56,
    resinPct: 54,
    dkGlass: 6.2,
    dkResin: 3.1,
    thicknessMils: 4.5,
    skewMitigationFactor: 0.92,
    costPremiumPct: 0,
  },
  '7628': {
    id: '7628',
    label: '7628 (Coarse E-Glass · 44×31 · High Skew)',
    family: 'Standard E-Glass',
    spread: false,
    warpEndsPerIn: 44,
    weftPicksPerIn: 31,
    warpPitchMils: 1000 / 44, // 22.73 mil
    weftPitchMils: 1000 / 31, // 32.26 mil
    bundleFillRatio: 0.46,
    resinPct: 46,
    dkGlass: 6.2,
    dkResin: 3.1,
    thicknessMils: 7.5,
    skewMitigationFactor: 1.55,
    costPremiumPct: 0,
  },
  '1035': {
    id: '1035',
    label: '1035 (Spread Glass · 65×67 · Ultra-Flat)',
    family: 'Spread E-Glass',
    spread: true,
    warpEndsPerIn: 65,
    weftPicksPerIn: 67,
    warpPitchMils: 1000 / 65,
    weftPitchMils: 1000 / 67,
    bundleFillRatio: 0.78,
    resinPct: 63,
    dkGlass: 6.2,
    dkResin: 3.1,
    thicknessMils: 2.4,
    skewMitigationFactor: 0.34,
    costPremiumPct: 18,
  },
  '1067': {
    id: '1067',
    label: '1067 (Spread Glass · 70×70 · Micro-Window)',
    family: 'Spread E-Glass',
    spread: true,
    warpEndsPerIn: 70,
    weftPicksPerIn: 70,
    warpPitchMils: 1000 / 70,
    weftPitchMils: 1000 / 70,
    bundleFillRatio: 0.84,
    resinPct: 68,
    dkGlass: 6.2,
    dkResin: 3.1,
    thicknessMils: 1.9,
    skewMitigationFactor: 0.25,
    costPremiumPct: 22,
  },
  '1078': {
    id: '1078',
    label: '1078 (Spread Glass · 54×54 · Flat Bundle)',
    family: 'Spread E-Glass',
    spread: true,
    warpEndsPerIn: 54,
    weftPicksPerIn: 54,
    warpPitchMils: 1000 / 54,
    weftPitchMils: 1000 / 54,
    bundleFillRatio: 0.82,
    resinPct: 60,
    dkGlass: 6.2,
    dkResin: 3.1,
    thicknessMils: 2.6,
    skewMitigationFactor: 0.28,
    costPremiumPct: 18,
  },
  '3313': {
    id: '3313',
    label: '3313 (Spread Glass · 60×62 · High-Speed Std)',
    family: 'Spread E-Glass',
    spread: true,
    warpEndsPerIn: 60,
    weftPicksPerIn: 62,
    warpPitchMils: 1000 / 60,
    weftPitchMils: 1000 / 62,
    bundleFillRatio: 0.76,
    resinPct: 57,
    dkGlass: 6.2,
    dkResin: 3.1,
    thicknessMils: 3.9,
    skewMitigationFactor: 0.36,
    costPremiumPct: 12,
  },
  '2113': {
    id: '2113',
    label: '2113 (Spread Glass · 60×56 · Tight Weave)',
    family: 'Spread E-Glass',
    spread: true,
    warpEndsPerIn: 60,
    weftPicksPerIn: 56,
    warpPitchMils: 1000 / 60,
    weftPitchMils: 1000 / 56,
    bundleFillRatio: 0.79,
    resinPct: 56,
    dkGlass: 6.2,
    dkResin: 3.1,
    thicknessMils: 3.7,
    skewMitigationFactor: 0.32,
    costPremiumPct: 15,
  },
  '1037': {
    id: '1037',
    label: '1037 (Ultra-Thin Spread · 70×73 · UHDI)',
    family: 'Spread E-Glass',
    spread: true,
    warpEndsPerIn: 70,
    weftPicksPerIn: 73,
    warpPitchMils: 1000 / 70,
    weftPitchMils: 1000 / 73,
    bundleFillRatio: 0.86,
    resinPct: 73,
    dkGlass: 6.2,
    dkResin: 3.1,
    thicknessMils: 1.4,
    skewMitigationFactor: 0.23,
    costPremiumPct: 26,
  },
  '1086': {
    id: '1086',
    label: '1086 (Spread Glass · 60×60 · Balanced)',
    family: 'Spread E-Glass',
    spread: true,
    warpEndsPerIn: 60,
    weftPicksPerIn: 60,
    warpPitchMils: 1000 / 60,
    weftPitchMils: 1000 / 60,
    bundleFillRatio: 0.80,
    resinPct: 62,
    dkGlass: 6.2,
    dkResin: 3.1,
    thicknessMils: 2.6,
    skewMitigationFactor: 0.29,
    costPremiumPct: 18,
  },
  'NE-1078': {
    id: 'NE-1078',
    label: 'NE-1078 (Low-Dk NE-Glass Spread · Dk_g 4.6)',
    family: 'Low-Dk NE-Glass (Spread)',
    spread: true,
    warpEndsPerIn: 54,
    weftPicksPerIn: 54,
    warpPitchMils: 1000 / 54,
    weftPitchMils: 1000 / 54,
    bundleFillRatio: 0.84,
    resinPct: 60,
    dkGlass: 4.6,
    dkResin: 3.0,
    thicknessMils: 2.6,
    skewMitigationFactor: 0.24,
    costPremiumPct: 38,
  },
  'Q-1078': {
    id: 'Q-1078',
    label: 'Q-1078 (Quartz Glass Spread · Dk_g 3.7 · 224G)',
    family: 'Ultra-Low-Dk Quartz (Spread)',
    spread: true,
    warpEndsPerIn: 54,
    weftPicksPerIn: 54,
    warpPitchMils: 1000 / 54,
    weftPitchMils: 1000 / 54,
    bundleFillRatio: 0.85,
    resinPct: 60,
    dkGlass: 3.7,
    dkResin: 2.9,
    thicknessMils: 2.6,
    skewMitigationFactor: 0.16,
    costPremiumPct: 85,
  },
};

export const FWE_PROTOCOL_PRESETS = {
  'pcie-gen4': {
    id: 'pcie-gen4',
    label: 'PCIe Gen4 (16 GT/s NRZ)',
    dataRateGbps: 16,
    modulation: 'NRZ',
    uiPs: 62.5,
    targetSkewPs: 10.0,
    maxSkewPs: 15.0,
  },
  'pcie-gen5': {
    id: 'pcie-gen5',
    label: 'PCIe Gen5 (32 GT/s NRZ)',
    dataRateGbps: 32,
    modulation: 'NRZ',
    uiPs: 31.25,
    targetSkewPs: 4.0,
    maxSkewPs: 8.0,
  },
  'pcie-gen6': {
    id: 'pcie-gen6',
    label: 'PCIe Gen6 (64 GT/s PAM4)',
    dataRateGbps: 64,
    modulation: 'PAM4',
    uiPs: 31.25,
    targetSkewPs: 3.0,
    maxSkewPs: 6.0,
  },
  '56g-pam4': {
    id: '56g-pam4',
    label: '56G PAM4 (28 GBd)',
    dataRateGbps: 56,
    modulation: 'PAM4',
    uiPs: 35.71,
    targetSkewPs: 4.0,
    maxSkewPs: 7.0,
  },
  '112g-pam4': {
    id: '112g-pam4',
    label: '112G PAM4 / 802.3ck (53.1 GBd)',
    dataRateGbps: 106.25,
    modulation: 'PAM4',
    uiPs: 18.82,
    targetSkewPs: 2.0,
    maxSkewPs: 4.0,
  },
  usb4: {
    id: 'usb4',
    label: 'USB4 Gen3 (20 Gbps NRZ)',
    dataRateGbps: 20,
    modulation: 'NRZ',
    uiPs: 50.0,
    targetSkewPs: 6.0,
    maxSkewPs: 10.0,
  },
  ddr5: {
    id: 'ddr5',
    label: 'DDR5-6400 (DQS/DQ)',
    dataRateGbps: 6.4,
    modulation: 'NRZ',
    uiPs: 156.25,
    targetSkewPs: 10.0,
    maxSkewPs: 20.0,
  },
};

export const EXT_FIBER_WEAVE_SCHEMA = {
  name: 'calc_ext_fiber_weave',
  description:
    'IPC-4412C Fiber Weave Effect (FWE) & differential intra-pair skew solver with half-pitch resonance detector, routing rotation / zig-zag synthesis, and DSE probability.',
  inputSchema: {
    type: 'object',
    properties: {
      glassStyle: { type: 'string', enum: Object.keys(GLASS_WEAVE_STYLES) },
      protocolId: { type: 'string', enum: Object.keys(FWE_PROTOCOL_PRESETS) },
      routingAxis: { type: 'string', enum: ['Warp', 'Weft'] },
      traceWidthMils: { type: 'number', minimum: 1.5, maximum: 40 },
      pairSpacingMils: { type: 'number', minimum: 2, maximum: 60 },
      traceLengthIn: { type: 'number', minimum: 0.25, maximum: 40 },
      routeAngleDeg: { type: 'number', minimum: 0, maximum: 45 },
      plyCount: { type: 'integer', enum: [1, 2] },
      resinDk: { type: 'number', minimum: 2.1, maximum: 4.5 },
    },
    required: ['glassStyle', 'protocolId', 'traceWidthMils', 'pairSpacingMils', 'traceLengthIn'],
  },
};

// Compute effective skew attenuation factor at trace rotation angle thetaDeg
function angleMitigationFactor(thetaDeg, pitchMils, lengthIn) {
  const rad = (Math.abs(thetaDeg) * Math.PI) / 180;
  const sinT = Math.sin(rad);
  if (sinT < 1e-5) return 1.0;
  const lengthMils = Math.max(10, lengthIn * 1000);
  // Number of full yarn pitch cycles crossed by the trace over its length
  const cyclesCrossed = (lengthMils * sinT) / Math.max(1, pitchMils);
  // Analytical integral of sin(2*pi*x/P) over L yields |sin(pi*cycles)|/(pi*cycles) envelope <= 1/(pi*cycles)
  if (cyclesCrossed < 0.25) {
    return 1.0 - 0.35 * (cyclesCrossed / 0.25);
  }
  const envelope = Math.min(1.0, 1.0 / (1.0 + 1.85 * cyclesCrossed));
  // Residual localized variation floor (~8% from non-uniform bundle crimp & resin flow)
  return Math.max(0.08, envelope);
}

// Compute glass/resin spatial averaging factor for a finite trace width W over pitch P
function traceWidthAveraging(widthMils, pitchMils) {
  const ratio = Math.max(0.05, widthMils / Math.max(1, pitchMils));
  if (ratio >= 1.0) return 0.22;
  // sinc-like averaging: narrower trace sees full resin/glass contrast; wider trace averages over both
  return Math.max(0.22, Math.abs(Math.sin(Math.PI * ratio * 0.65) / (Math.PI * ratio * 0.65)));
}

export function calcExtFiberWeave(inputs, globalOpts = {}) {
  const style = GLASS_WEAVE_STYLES[inputs.glassStyle] || GLASS_WEAVE_STYLES['1080'];
  const proto = FWE_PROTOCOL_PRESETS[inputs.protocolId] || FWE_PROTOCOL_PRESETS['pcie-gen5'];
  const axis = inputs.routingAxis === 'Weft' ? 'Weft' : 'Warp';

  const wMils = Math.max(1.5, Number(inputs.traceWidthMils) || 4.5);
  const sMils = Math.max(2.0, Number(inputs.pairSpacingMils) || 5.5);
  const lenIn = Math.max(0.25, Number(inputs.traceLengthIn) || 6.0);
  const angleDeg = Math.max(0, Math.min(45, Number(inputs.routeAngleDeg) || 0));
  const plyCount = Number(inputs.plyCount) === 2 ? 2 : 1;

  const dkResin = Math.max(2.1, Number(inputs.resinDk) || style.dkResin);
  const dkGlass = style.dkGlass;
  const erNom = Math.max(2.2, Number(globalOpts.er) || 4.1);

  // Yarn pitch perpendicular to trace travel direction governs differential Dk contrast
  const yarnPitchMils = axis === 'Warp' ? style.weftPitchMils : style.warpPitchMils;
  const pairPitchMils = wMils + sMils;

  // Half-pitch resonance: worst when pairPitch / yarnPitch = n + 0.5 (|sin(pi * ratio)| = 1)
  const pitchRatio = pairPitchMils / Math.max(1, yarnPitchMils);
  const halfPitchCoupling = Math.abs(Math.sin(Math.PI * pitchRatio));
  const nearestHalfInt = Math.floor(pitchRatio) + 0.5;
  const distToHalfPitch = Math.abs(pitchRatio - nearestHalfInt);
  const isHalfPitchResonant = distToHalfPitch <= 0.14 && angleDeg < 4;

  // Local Dk contrast between glass-rich bundle zone and resin-rich window
  const rawContrast = Math.max(0.05, dkGlass - dkResin);
  const openWindowFactor = Math.max(0.15, 1.0 - style.bundleFillRatio * 0.55);
  const wAvg = traceWidthAveraging(wMils, yarnPitchMils);
  const plyFactor = plyCount === 2 ? 0.68 : 1.0; // 2-ply random phase offset cuts worst-case ~32%

  // Max local delta-Dk between D+ and D- at 0 deg alignment
  const deltaDkRaw =
    rawContrast *
    0.34 *
    openWindowFactor *
    style.skewMitigationFactor *
    wAvg *
    plyFactor *
    Math.max(0.22, halfPitchCoupling);

  const dkLow = Math.max(dkResin, erNom - deltaDkRaw * 0.5);
  const dkHigh = Math.min(dkGlass, erNom + deltaDkRaw * 0.5);

  // Propagation delay difference at 0 deg (ps/in)
  const skewPerIn0DegPs = (1000 / C_IN_PER_NS) * (Math.sqrt(dkHigh) - Math.sqrt(dkLow));
  const angleFactor = angleMitigationFactor(angleDeg, yarnPitchMils, lenIn);
  const effectiveSkewPerInPs = skewPerIn0DegPs * angleFactor;
  const totalSkewWorstPs = effectiveSkewPerInPs * lenIn;

  // Typical RMS (1-sigma random alignment across production panels ~0.46 * worst case)
  const totalSkewRmsPs = totalSkewWorstPs * 0.46;
  const skewUiPct = (totalSkewWorstPs / Math.max(1, proto.uiPs)) * 100;

  // DSE (Differential Skew Exceedance Probability %): P(|skew| > maxSkewPs) assuming bounded sinusoidal phase alignment
  // Under uniform phase phi in [0, 2*pi), skew = totalSkewWorstPs * |cos(phi)|
  // Exceedance probability = (2/pi) * arccos(budget / worst) when worst > budget, else 0%
  const dseProbPct =
    totalSkewWorstPs > proto.maxSkewPs
      ? (2 / Math.PI) * Math.acos(Math.min(1, proto.maxSkewPs / totalSkewWorstPs)) * 100
      : 0;
  const dseTargetProbPct =
    totalSkewWorstPs > proto.targetSkewPs
      ? (2 / Math.PI) * Math.acos(Math.min(1, proto.targetSkewPs / totalSkewWorstPs)) * 100
      : 0;

  // Countermeasure synthesis: optimal routing angle & zig-zag leg length
  let recommendedAngleDeg = 0;
  for (let a = 5; a <= 20; a += 1) {
    const sk = skewPerIn0DegPs * angleMitigationFactor(a, yarnPitchMils, lenIn) * lenIn;
    if (sk <= proto.targetSkewPs) {
      recommendedAngleDeg = a;
      break;
    }
  }
  if (recommendedAngleDeg === 0 && totalSkewWorstPs > proto.targetSkewPs) {
    recommendedAngleDeg = 12;
  }
  const zigZagAngleRad = (10 * Math.PI) / 180;
  const zigZagLegMils = yarnPitchMils / Math.sin(zigZagAngleRad);
  const zigZagLegMm = zigZagLegMils * MIL_TO_MM;

  // Angle sweep (0°..30°) for live Recharts chart
  const angleSweep = [];
  for (let a = 0; a <= 30; a += 1.5) {
    const factor = angleMitigationFactor(a, yarnPitchMils, lenIn);
    const totalPs = skewPerIn0DegPs * factor * lenIn;
    angleSweep.push({
      angleDeg: Number(a.toFixed(1)),
      totalSkewPs: Number(totalPs.toFixed(2)),
      skewPerInPs: Number((skewPerIn0DegPs * factor).toFixed(2)),
      targetBudgetPs: proto.targetSkewPs,
      maxBudgetPs: proto.maxSkewPs,
    });
  }

  let status = 'ok';
  let statusText = `PASS: Worst Skew ${totalSkewWorstPs.toFixed(2)} ps ≤ ${proto.targetSkewPs} ps (${proto.label})`;
  if (totalSkewWorstPs > proto.maxSkewPs) {
    status = 'critical';
    statusText = `CRITICAL: Skew ${totalSkewWorstPs.toFixed(2)} ps > ${proto.maxSkewPs} ps max (${dseProbPct.toFixed(0)}% DSE risk)`;
  } else if (totalSkewWorstPs > proto.targetSkewPs || isHalfPitchResonant) {
    status = 'warn';
    statusText = isHalfPitchResonant
      ? `WARN: Half-Pitch Resonance (P_pair/P_yarn=${pitchRatio.toFixed(2)}) · Rotate ≥ ${Math.max(8, recommendedAngleDeg)}°`
      : `WARN: Skew ${totalSkewWorstPs.toFixed(2)} ps exceeds ${proto.targetSkewPs} ps target margin`;
  }

  const recommendations = [];
  if (isHalfPitchResonant) {
    recommendations.push(
      `Pair pitch (${pairPitchMils.toFixed(1)} mil) is near half-integer multiple of ${style.id} ${axis} yarn pitch (${yarnPitchMils.toFixed(1)} mil). Adjust W/S or rotate ≥ 10°.`
    );
  }
  if (totalSkewWorstPs > proto.targetSkewPs) {
    recommendations.push(
      `Route differential pair at ${recommendedAngleDeg}° (or zig-zag with ${zigZagLegMm.toFixed(1)} mm legs at ±10°) to cross ≥ 3 yarn cycles.`
    );
  }
  if (!style.spread && proto.dataRateGbps >= 25) {
    recommendations.push(
      `Upgrade from standard ${style.id} to Spread Glass (1078 / 3313) or Low-Dk NE-1078 for ${proto.label} compliance.`
    );
  }
  if (plyCount === 1 && totalSkewWorstPs > proto.targetSkewPs) {
    recommendations.push('Use 2-ply prepreg construction (2×1067 or 2×1078) to statistically cancel resin-window alignment.');
  }
  if (recommendations.length === 0) {
    recommendations.push(`Clean margin: ${style.id} (${plyCount}-ply) at ${angleDeg}° meets ${proto.label} intra-pair skew budget.`);
  }

  return {
    glassStyle: style.id,
    glassFamily: style.family,
    isSpreadGlass: style.spread,
    protocolLabel: proto.label,
    modulation: proto.modulation,
    dataRateGbps: proto.dataRateGbps,
    uiPs: proto.uiPs,
    targetSkewPs: proto.targetSkewPs,
    maxSkewPs: proto.maxSkewPs,
    routingAxis: axis,
    yarnPitchMils,
    yarnPitchMm: yarnPitchMils * MIL_TO_MM,
    pairPitchMils,
    pitchRatio,
    halfPitchCoupling,
    isHalfPitchResonant,
    dkLow,
    dkHigh,
    deltaDkEffective: dkHigh - dkLow,
    skewPerIn0DegPs,
    effectiveSkewPerInPs,
    totalSkewWorstPs,
    totalSkewRmsPs,
    skewUiPct,
    dseProbPct,
    dseTargetProbPct,
    recommendedAngleDeg,
    zigZagLegMils,
    zigZagLegMm,
    costPremiumPct: style.costPremiumPct,
    angleDeg,
    plyCount,
    angleSweep,
    recommendations,
    status,
    statusText,
  };
}
