// ============================================================================
// EXT-3: Solder Mask & Annular Ring DFM Check (ext-dfm-mask-ring)
// Pure deterministic DFM audit per IPC-2222 / IPC-7351B / Fab Class A/B/C:
//   - Annular Ring = (Pad - Drill) / 2 with breakout detection
//   - Solder Mask Web = PadToPadGap - 2 * MaskExpansion
//   - Solder Bridging Risk index
//   - SMD Tombstoning thermal/wetting imbalance & pad-gap geometry audit
//   - Structured OK / WARN / FAIL checks with numeric margins in mils & µm
//   - Exportable JSON Schema for LLM-agent function calling
// ============================================================================
import { clampPos } from '../units.js';

const MIL_TO_UM = 25.4;

export const IPC_DFM_CLASSES = {
  A: {
    id: 'A',
    label: 'Class A (Standard Fab)',
    minAnnularRingMils: 5.0,
    minMaskWebMils: 4.0,
    minPadGapMils: 5.0,
  },
  B: {
    id: 'B',
    label: 'Class B (Production / IPC-2)',
    minAnnularRingMils: 4.0,
    minMaskWebMils: 3.5,
    minPadGapMils: 4.0,
  },
  C: {
    id: 'C',
    label: 'Class C (HDI / Tight IPC-3)',
    minAnnularRingMils: 3.0,
    minMaskWebMils: 3.0,
    minPadGapMils: 3.0,
  },
  Custom: {
    id: 'Custom',
    label: 'Custom Fab Limits',
    minAnnularRingMils: 4.0,
    minMaskWebMils: 3.5,
    minPadGapMils: 4.0,
  },
};

export const SMD_PACKAGE_PRESETS = {
  '0603': {
    id: '0603',
    label: '0603 (1608M)',
    bodyLenMils: 63,
    bodyWidthMils: 31.5,
    padLenMils: 35,
    padWidthMils: 35,
    padGapMils: 28,
  },
  '0402': {
    id: '0402',
    label: '0402 (1005M)',
    bodyLenMils: 39.4,
    bodyWidthMils: 19.7,
    padLenMils: 24,
    padWidthMils: 22,
    padGapMils: 16,
  },
  '0201': {
    id: '0201',
    label: '0201 (0603M)',
    bodyLenMils: 23.6,
    bodyWidthMils: 11.8,
    padLenMils: 14,
    padWidthMils: 13,
    padGapMils: 9.5,
  },
  '01005': {
    id: '01005',
    label: '01005 (0402M)',
    bodyLenMils: 15.7,
    bodyWidthMils: 7.9,
    padLenMils: 9.5,
    padWidthMils: 8.5,
    padGapMils: 6.5,
  },
};

export const EXT_DFM_MASK_RING_SCHEMA = {
  name: 'ext_dfm_mask_ring',
  version: '1.0.0',
  description:
    'Performs IPC/fab DFM audit of plated annular ring, residual solder mask web, solder bridging risk, and fine-pitch SMD tombstoning geometry with margins in both mils and micrometers.',
  inputSchema: {
    type: 'object',
    properties: {
      ipcClass: { type: 'string', enum: ['A', 'B', 'C', 'Custom'], default: 'B' },
      drillMils: { type: 'number', minimum: 1, maximum: 200, default: 10 },
      padMils: { type: 'number', minimum: 1, maximum: 250, default: 19 },
      maskExpansionMils: { type: 'number', minimum: 0, maximum: 15, default: 2.0 },
      minMaskWebMils: { type: 'number', minimum: 0.5, maximum: 15, default: 3.5 },
      minAnnularRingMils: { type: 'number', minimum: 0.5, maximum: 15, default: 4.0 },
      padToPadGapMils: { type: 'number', minimum: 0.5, maximum: 80, default: 8.0 },
      smdPackage: { type: 'string', enum: ['0603', '0402', '0201', '01005'], default: '0402' },
      smdPadGapMils: { type: 'number', minimum: 1, maximum: 80, default: 16.0 },
      smdPadLengthMils: { type: 'number', minimum: 3, maximum: 120, default: 24 },
      smdPadWidthMils: { type: 'number', minimum: 3, maximum: 120, default: 22 },
      padImbalancePct: {
        type: 'number',
        minimum: 0,
        maximum: 100,
        default: 12,
        description: 'Thermal/area asymmetry (%) between left and right SMD pads (e.g. direct plane pour on one pad)',
      },
    },
  },
  outputSchema: {
    type: 'object',
    properties: {
      annularRingMils: { type: 'number' },
      annularRingUm: { type: 'number' },
      maskWebMils: { type: 'number' },
      maskWebUm: { type: 'number' },
      bridgingRiskPct: { type: 'number' },
      tombstoneRiskPct: { type: 'number' },
      checks: {
        type: 'array',
        items: {
          type: 'object',
          properties: {
            id: { type: 'string' },
            name: { type: 'string' },
            status: { type: 'string', enum: ['OK', 'WARN', 'FAIL'] },
            actualMils: { type: 'number' },
            actualUm: { type: 'number' },
            limitMils: { type: 'number' },
            limitUm: { type: 'number' },
            marginMils: { type: 'number' },
            marginUm: { type: 'number' },
            message: { type: 'string' },
          },
        },
      },
      warnings: { type: 'array' },
      status: { type: 'string', enum: ['ok', 'warn', 'critical'] },
      statusText: { type: 'string' },
    },
  },
};

export function calcExtDfmMaskRing(inputs = {}) {
  const ipcClass = IPC_DFM_CLASSES[inputs.ipcClass] ? inputs.ipcClass : 'B';
  const clsSpec = IPC_DFM_CLASSES[ipcClass];

  const drillMils = clampPos(inputs.drillMils ?? 10, 0.5);
  const padMils = clampPos(inputs.padMils ?? 19, 0.5);
  const maskExpansionMils = Math.max(0, Number(inputs.maskExpansionMils ?? 2.0) || 0);
  const padToPadGapMils = clampPos(inputs.padToPadGapMils ?? 8.0, 0.1);

  const minAnnularRingMils =
    ipcClass === 'Custom'
      ? clampPos(inputs.minAnnularRingMils ?? 4.0, 0.5)
      : clsSpec.minAnnularRingMils;
  const minMaskWebMils =
    ipcClass === 'Custom'
      ? clampPos(inputs.minMaskWebMils ?? 3.5, 0.5)
      : Math.max(0.5, Number(inputs.minMaskWebMils ?? clsSpec.minMaskWebMils) || clsSpec.minMaskWebMils);
  const minCopperGapMils = clsSpec.minPadGapMils;

  const smdPkgId = SMD_PACKAGE_PRESETS[inputs.smdPackage] ? inputs.smdPackage : '0402';
  const smdPreset = SMD_PACKAGE_PRESETS[smdPkgId];
  const smdPadGapMils = clampPos(inputs.smdPadGapMils ?? smdPreset.padGapMils, 0.5);
  const smdPadLengthMils = clampPos(inputs.smdPadLengthMils ?? smdPreset.padLenMils, 2);
  const smdPadWidthMils = clampPos(inputs.smdPadWidthMils ?? smdPreset.padWidthMils, 2);
  const padImbalancePct = Math.min(100, Math.max(0, Number(inputs.padImbalancePct ?? 12) || 0));

  // 1. Annular Ring = (Pad - Drill) / 2
  const annularRingMils = (padMils - drillMils) / 2.0;
  const annularRingUm = annularRingMils * MIL_TO_UM;
  const arMarginMils = annularRingMils - minAnnularRingMils;
  const arMarginUm = arMarginMils * MIL_TO_UM;

  let arStatus = 'OK';
  let arMsg = `Annular ring ${annularRingMils.toFixed(2)} mils (${annularRingUm.toFixed(0)} µm) meets Class ${ipcClass} limit.`;
  if (annularRingMils <= 0) {
    arStatus = 'FAIL';
    arMsg = `Drill breakout (Pad ≤ Drill): annular ring ${annularRingMils.toFixed(2)} mils! Increase pad diameter.`;
  } else if (arMarginMils < 0) {
    arStatus = 'FAIL';
    arMsg = `Below Class ${ipcClass} minimum by ${Math.abs(arMarginMils).toFixed(2)} mils (${Math.abs(arMarginUm).toFixed(0)} µm).`;
  } else if (arMarginMils < 1.0) {
    arStatus = 'WARN';
    arMsg = `Tight annular ring margin (+${arMarginMils.toFixed(2)} mils / +${arMarginUm.toFixed(0)} µm) — vulnerable to drill wander.`;
  }

  // 2. Residual Solder Mask Web = Pad-to-Pad Gap - 2 * Mask Expansion
  const maskWebMils = padToPadGapMils - 2.0 * maskExpansionMils;
  const maskWebUm = maskWebMils * MIL_TO_UM;
  const webMarginMils = maskWebMils - minMaskWebMils;
  const webMarginUm = webMarginMils * MIL_TO_UM;

  let webStatus = 'OK';
  let webMsg = `Mask web ${maskWebMils.toFixed(2)} mils (${maskWebUm.toFixed(0)} µm) holds cleanly between pads.`;
  if (maskWebMils <= 0) {
    webStatus = 'FAIL';
    webMsg = `Zero mask dam (gang-opened by ${Math.abs(maskWebMils).toFixed(2)} mils) — high risk of solder bridging.`;
  } else if (webMarginMils < 0) {
    webStatus = 'FAIL';
    webMsg = `Slivered mask dam (${maskWebMils.toFixed(2)} mils < ${minMaskWebMils.toFixed(1)} mils min) — may flake during LPI develop.`;
  } else if (webMarginMils < 0.75) {
    webStatus = 'WARN';
    webMsg = `Marginal mask web (+${webMarginMils.toFixed(2)} mils / +${webMarginUm.toFixed(0)} µm). Consider reducing mask expansion.`;
  }

  // 3. Solder Bridging Risk Assessment (combines copper gap + mask dam presence + SMD pitch)
  const gapMarginMils = padToPadGapMils - minCopperGapMils;
  const gapMarginUm = gapMarginMils * MIL_TO_UM;
  let bridgingScore = 10;
  if (maskWebMils <= 0) bridgingScore += 55;
  else if (maskWebMils < minMaskWebMils) bridgingScore += 32;
  if (padToPadGapMils < minCopperGapMils) bridgingScore += 30;
  else if (padToPadGapMils < minCopperGapMils + 1.5) bridgingScore += 14;
  if (smdPkgId === '01005') bridgingScore += 14;
  else if (smdPkgId === '0201') bridgingScore += 8;
  const bridgingRiskPct = Math.min(100, Math.max(0, bridgingScore));

  const bridgeStatus = bridgingRiskPct >= 60 ? 'FAIL' : bridgingRiskPct >= 35 ? 'WARN' : 'OK';
  const bridgeMsg =
    bridgeStatus === 'FAIL'
      ? `High solder bridging risk (${bridgingRiskPct}%) — restore mask dam or widen pad-to-pad gap.`
      : bridgeStatus === 'WARN'
      ? `Moderate solder bridging sensitivity (${bridgingRiskPct}%) — use 85–90% stencil aperture reduction.`
      : `Low bridging risk (${bridgingRiskPct}%) with clean copper gap & solder mask dam.`;

  // 4. SMD Tombstoning Geometry & Thermal/Wetting Balance Audit (uses dedicated IPC-7351B smdPadGapMils!)
  // Safe inner gap window per IPC-7351B is ~0.20..0.62 of chip body length; excessive gap or pad thermal imbalance triggers tombstoning
  const nominalGap = smdPreset.padGapMils;
  const minSafeGap = smdPreset.bodyLenMils * 0.20;
  const maxSafeGap = smdPreset.bodyLenMils * 0.62;
  const gapRatio = smdPadGapMils / Math.max(1, smdPreset.bodyLenMils);
  const padOverhangRatio = smdPadLengthMils / Math.max(1, smdPreset.bodyLenMils);
  const widthRatio = smdPadWidthMils / Math.max(1, smdPreset.bodyWidthMils);

  let tombScore = padImbalancePct * 0.85;
  if (gapRatio > 0.62) tombScore += (gapRatio - 0.62) * 90;
  if (gapRatio < 0.20) tombScore += (0.20 - gapRatio) * 85;
  if (padOverhangRatio > 0.85) tombScore += 15;
  if (widthRatio > 1.35) tombScore += 12;
  if (smdPkgId === '0201' || smdPkgId === '01005') tombScore *= 1.15;
  const tombstoneRiskPct = Math.min(100, Math.max(0, Math.round(tombScore)));

  // Margin to nearest IPC-7351B gap boundary (positive whenever gap is inside [minSafeGap, maxSafeGap]!)
  const tombMarginMils = Math.min(smdPadGapMils - minSafeGap, maxSafeGap - smdPadGapMils);
  const tombStatus =
    tombstoneRiskPct >= 55 || tombMarginMils < -1.0
      ? 'FAIL'
      : tombstoneRiskPct >= 28 || tombMarginMils < 0
      ? 'WARN'
      : 'OK';
  const tombMsg =
    tombStatus === 'FAIL'
      ? `High tombstoning risk (${tombstoneRiskPct}%) on ${smdPkgId}: pad imbalance ${padImbalancePct}%, gap ratio ${gapRatio.toFixed(2)}. Add thermal reliefs & balance pad areas.`
      : tombStatus === 'WARN'
      ? `Moderate tombstoning risk (${tombstoneRiskPct}%) on ${smdPkgId}: verify symmetric copper trace entry and reflow soak.`
      : `Balanced ${smdPkgId} pad geometry (risk ${tombstoneRiskPct}%, gap ratio ${gapRatio.toFixed(2)}) — symmetric wetting forces during reflow.`;

  const checks = [
    {
      id: 'annular-ring',
      name: 'Plated Annular Ring',
      status: arStatus,
      actualMils: annularRingMils,
      actualUm: annularRingUm,
      limitMils: minAnnularRingMils,
      limitUm: minAnnularRingMils * MIL_TO_UM,
      marginMils: arMarginMils,
      marginUm: arMarginUm,
      message: arMsg,
    },
    {
      id: 'mask-web',
      name: 'Solder Mask Web (Dam)',
      status: webStatus,
      actualMils: maskWebMils,
      actualUm: maskWebUm,
      limitMils: minMaskWebMils,
      limitUm: minMaskWebMils * MIL_TO_UM,
      marginMils: webMarginMils,
      marginUm: webMarginUm,
      message: webMsg,
    },
    {
      id: 'solder-bridging',
      name: 'Pad Gap & Bridging Margin',
      status: bridgeStatus,
      actualMils: padToPadGapMils,
      actualUm: padToPadGapMils * MIL_TO_UM,
      limitMils: minCopperGapMils,
      limitUm: minCopperGapMils * MIL_TO_UM,
      marginMils: gapMarginMils,
      marginUm: gapMarginUm,
      message: bridgeMsg,
    },
    {
      id: 'tombstoning',
      name: `SMD ${smdPkgId} Tombstone Balance`,
      status: tombStatus,
      actualMils: smdPadGapMils,
      actualUm: smdPadGapMils * MIL_TO_UM,
      limitMils: nominalGap,
      limitUm: nominalGap * MIL_TO_UM,
      marginMils: tombMarginMils,
      marginUm: tombMarginMils * MIL_TO_UM,
      message: tombMsg,
    },
  ];

  const warnings = checks
    .filter((c) => c.status !== 'OK')
    .map((c) => ({
      code: c.id.toUpperCase().replace(/-/g, '_'),
      severity: c.status,
      message: c.message,
    }));

  const hasFail = checks.some((c) => c.status === 'FAIL');
  const hasWarn = checks.some((c) => c.status === 'WARN');
  const status = hasFail ? 'critical' : hasWarn ? 'warn' : 'ok';
  const statusText = `AR=${annularRingMils.toFixed(1)} mil (${annularRingUm.toFixed(0)}µm) · Web=${maskWebMils.toFixed(1)} mil · Tombstone ${tombstoneRiskPct}%`;

  return {
    ipcClass,
    drillMils,
    padMils,
    maskExpansionMils,
    minAnnularRingMils,
    minMaskWebMils,
    minCopperGapMils,
    padToPadGapMils,
    smdPadGapMils,
    smdPackage: smdPkgId,
    smdPreset,
    smdPadLengthMils,
    smdPadWidthMils,
    padImbalancePct,
    annularRingMils,
    annularRingUm,
    arMarginMils,
    arMarginUm,
    maskWebMils,
    maskWebUm,
    webMarginMils,
    webMarginUm,
    bridgingRiskPct,
    tombstoneRiskPct,
    checks,
    warnings,
    status,
    statusText,
  };
}
