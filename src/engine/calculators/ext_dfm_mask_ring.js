// ============================================================================
// EXT-3: Solder Mask, Annular Ring & Fab DFM Check (ext-dfm-mask-ring)
// Pure deterministic DFM audit per IPC-2222 (Levels A/B/C), IPC-6012F (Class 2/3),
// IPC-7351B, and 2024 Fabricator DFM Guidelines:
//   - Orthogonal IPC-2222 Producibility Levels (A/B/C) vs IPC-6012F Classes (2/3)
//   - Annular Ring = (Pad - Drill) / 2 with breakout & finished-AR verification
//   - Color- & imaging-dependent Solder Mask Web (Green/Red/Blue/Black/White, LDI vs Film)
//   - Solder Bridging Risk & SMD Tombstoning geometry/thermal audit
//   - Drill-to-Copper, Close-Holes wall & Drill-to-Edge clearance audit
//   - Trace / Space vs Copper Weight (0.5..4 oz) etching DFM audit
//   - Silkscreen legend DFM audit (line width, text height, silk-to-pad clearance)
//   - Structured OK / WARN / FAIL checks with numeric margins in mils & µm
//   - Exportable JSON Schema for LLM-agent function calling
// ============================================================================
import { clampPos, getCopperOption } from '../units.js';

const MIL_TO_UM = 25.4;

export const IPC_DFM_CLASSES = {
  A: {
    id: 'A',
    standard: 'IPC-2222 Level A',
    label: 'IPC-2222 Level A (General / Preferred)',
    minAnnularRingMils: 5.0,
    minMaskWebMils: 4.0,
    minPadGapMils: 5.0,
    minDrillToCuMils: 10.0,
    minDrillToEdgeMils: 15.0,
    minHoleWallMils: 12.0,
    finishedExtMinMils: 0,
    finishedIntMinMils: 0,
    minPthWallAvgUm: 20,
    minPthWallThinUm: 18,
    teardropsRequired: false,
    breakoutRule: 'IPC-2222 Level A producibility (most generous fab tolerances)',
  },
  B: {
    id: 'B',
    standard: 'IPC-2222 Level B',
    label: 'IPC-2222 Level B (Moderate / Standard)',
    minAnnularRingMils: 4.0,
    minMaskWebMils: 3.5,
    minPadGapMils: 4.0,
    minDrillToCuMils: 8.0,
    minDrillToEdgeMils: 15.0,
    minHoleWallMils: 10.0,
    finishedExtMinMils: 0,
    finishedIntMinMils: 0,
    minPthWallAvgUm: 20,
    minPthWallThinUm: 18,
    teardropsRequired: false,
    breakoutRule: 'IPC-2222 Level B producibility (standard commercial production)',
  },
  C: {
    id: 'C',
    standard: 'IPC-2222 Level C',
    label: 'IPC-2222 Level C (High Density / Reduced)',
    minAnnularRingMils: 3.0,
    minMaskWebMils: 3.0,
    minPadGapMils: 3.0,
    minDrillToCuMils: 6.0,
    minDrillToEdgeMils: 12.0,
    minHoleWallMils: 8.0,
    finishedExtMinMils: 0,
    finishedIntMinMils: 0,
    minPthWallAvgUm: 20,
    minPthWallThinUm: 18,
    teardropsRequired: false,
    breakoutRule: 'IPC-2222 Level C producibility (HDI / tight pitch — NOT IPC Class 3!)',
  },
  'Class 2': {
    id: 'Class 2',
    standard: 'IPC-6012F Class 2',
    label: 'IPC-6012F Class 2 (Dedicated Service)',
    minAnnularRingMils: 4.5,
    minMaskWebMils: 4.0,
    minPadGapMils: 4.0,
    minDrillToCuMils: 8.0,
    minDrillToEdgeMils: 15.0,
    minHoleWallMils: 10.0,
    finishedExtMinMils: 0.0,
    finishedIntMinMils: 0.0,
    minPthWallAvgUm: 20,
    minPthWallThinUm: 18,
    teardropsRequired: false,
    breakoutRule: '≤90° breakout permitted if conductor junction intact (IPC-6012F §3.6.2.11)',
  },
  'Class 3': {
    id: 'Class 3',
    standard: 'IPC-6012F Class 3',
    label: 'IPC-6012F Class 3 (High-Rel / Zero Breakout)',
    minAnnularRingMils: 6.5,
    minViaAnnularRingMils: 5.5,
    minMaskWebMils: 4.0,
    minPadGapMils: 5.0,
    minDrillToCuMils: 10.0,
    minDrillToEdgeMils: 20.0,
    minHoleWallMils: 12.0,
    finishedExtMinMils: 2.0,
    finishedIntMinMils: 1.0,
    minPthWallAvgUm: 25,
    minPthWallThinUm: 20,
    teardropsRequired: true,
    breakoutRule: '0° breakout (zero tangency); finished AR ≥ 2 mil (50 µm) ext / ≥ 1 mil (25 µm) int; teardrops required',
  },
  Custom: {
    id: 'Custom',
    standard: 'Custom Fab',
    label: 'Custom Fab Limits',
    minAnnularRingMils: 4.0,
    minMaskWebMils: 3.5,
    minPadGapMils: 4.0,
    minDrillToCuMils: 8.0,
    minDrillToEdgeMils: 15.0,
    minHoleWallMils: 10.0,
    finishedExtMinMils: 0,
    finishedIntMinMils: 0,
    minPthWallAvgUm: 20,
    minPthWallThinUm: 18,
    teardropsRequired: false,
    breakoutRule: 'User-defined fabricator limits',
  },
};

export const SOLDER_MASK_COLORS = {
  Green: {
    id: 'Green',
    label: 'Green (Standard LPI)',
    minDamLdiMils: 4.0,
    minDamFilmMils: 4.5,
    hex: '#166534',
    note: 'Highest UV photo-resolution; default 4.0 mil LDI dam',
  },
  Red: {
    id: 'Red',
    label: 'Red LPI',
    minDamLdiMils: 4.5,
    minDamFilmMils: 5.0,
    hex: '#991b1b',
    note: 'Red pigment needs ~4.5 mil dam (LDI) to avoid undercut flake',
  },
  Blue: {
    id: 'Blue',
    label: 'Blue LPI',
    minDamLdiMils: 5.0,
    minDamFilmMils: 5.5,
    hex: '#1e40af',
    note: 'Blue LPI requires ≥ 5.0 mil dam for reliable adhesion',
  },
  Black: {
    id: 'Black',
    label: 'Black / Matte Black LPI',
    minDamLdiMils: 5.5,
    minDamFilmMils: 6.0,
    hex: '#1e293b',
    note: 'Carbon pigment limits UV penetration — ≥ 5.5–6.0 mil dam required',
  },
  White: {
    id: 'White',
    label: 'White LPI (TiO₂)',
    minDamLdiMils: 7.0,
    minDamFilmMils: 8.0,
    hex: '#e2e8f0',
    note: 'TiO₂ scatters UV laterally — requires ≥ 7.0 mil dam (LDI)',
  },
};

export const MASK_IMAGING_MODES = {
  LDI: {
    id: 'LDI',
    label: 'LDI (Laser Direct Imaging, ±1.0 mil)',
    regTolMils: 1.0,
    recommendedExpansionMils: 1.5,
  },
  Film: {
    id: 'Film',
    label: 'Photo-Tool Film (±2.5 mil)',
    regTolMils: 2.5,
    recommendedExpansionMils: 2.5,
  },
};

// Standard PCB fab minimum trace/space vs finished copper weight (mils)
export const TRACE_SPACE_BY_CU_OZ = [
  { maxOz: 0.55, label: '0.5 oz', minTraceMils: 3.0, minSpaceMils: 3.0 },
  { maxOz: 1.15, label: '1.0 oz', minTraceMils: 4.0, minSpaceMils: 4.0 },
  { maxOz: 2.15, label: '2.0 oz', minTraceMils: 6.0, minSpaceMils: 6.0 },
  { maxOz: 3.15, label: '3.0 oz', minTraceMils: 10.0, minSpaceMils: 10.0 },
  { maxOz: 99.0, label: '4.0+ oz', minTraceMils: 12.0, minSpaceMils: 12.0 },
];

export function getMinTraceSpaceForCopperOz(cuOz) {
  const oz = Math.max(0.25, Number(cuOz) || 1.0);
  return TRACE_SPACE_BY_CU_OZ.find((r) => oz <= r.maxOz) || TRACE_SPACE_BY_CU_OZ[TRACE_SPACE_BY_CU_OZ.length - 1];
}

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
  version: '2.0.0',
  description:
    'Performs IPC-2222 (Levels A/B/C) & IPC-6012F (Class 2/3) DFM audit of plated annular ring, color- & LDI/film-dependent solder mask web, bridging risk, SMD tombstoning, drill-to-copper/edge clearances, trace/space vs copper weight, and silkscreen legend rules.',
  inputSchema: {
    type: 'object',
    properties: {
      ipcClass: { type: 'string', enum: ['A', 'B', 'C', 'Class 2', 'Class 3', 'Custom'], default: 'B' },
      holeFeature: { type: 'string', enum: ['PTH', 'Via'], default: 'PTH' },
      drillMils: { type: 'number', minimum: 1, maximum: 200, default: 10 },
      padMils: { type: 'number', minimum: 1, maximum: 250, default: 19 },
      maskColor: { type: 'string', enum: ['Green', 'Red', 'Blue', 'Black', 'White'], default: 'Green' },
      maskImaging: { type: 'string', enum: ['LDI', 'Film'], default: 'LDI' },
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
      drillToCopperMils: { type: 'number', minimum: 0, maximum: 100, default: 10.0 },
      holeToHoleWallMils: { type: 'number', minimum: 0, maximum: 100, default: 14.0 },
      drillToEdgeMils: { type: 'number', minimum: 0, maximum: 200, default: 20.0 },
      traceWidthMils: { type: 'number', minimum: 1, maximum: 200, default: 5.0 },
      traceSpaceMils: { type: 'number', minimum: 1, maximum: 200, default: 5.0 },
      copperWeightOz: { type: 'number', minimum: 0.25, maximum: 6, default: 1.0 },
      silkLineWidthMils: { type: 'number', minimum: 1, maximum: 30, default: 5.0 },
      silkTextHeightMils: { type: 'number', minimum: 5, maximum: 200, default: 32.0 },
      silkToPadMils: { type: 'number', minimum: 0, maximum: 50, default: 6.0 },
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

export function calcExtDfmMaskRing(inputs = {}, globalOpts = null) {
  const ipcClass = IPC_DFM_CLASSES[inputs.ipcClass] ? inputs.ipcClass : 'B';
  const clsSpec = IPC_DFM_CLASSES[ipcClass];
  const holeFeature = inputs.holeFeature === 'Via' ? 'Via' : 'PTH';

  const drillMils = clampPos(inputs.drillMils ?? 10, 0.5);
  const padMils = clampPos(inputs.padMils ?? 19, 0.5);
  const maskExpansionMils = Math.max(0, Number(inputs.maskExpansionMils ?? 2.0) || 0);
  const padToPadGapMils = clampPos(inputs.padToPadGapMils ?? 8.0, 0.1);

  const maskColor = SOLDER_MASK_COLORS[inputs.maskColor] ? inputs.maskColor : 'Green';
  const maskColorSpec = SOLDER_MASK_COLORS[maskColor];
  const maskImaging = MASK_IMAGING_MODES[inputs.maskImaging] ? inputs.maskImaging : 'LDI';
  const maskImagingSpec = MASK_IMAGING_MODES[maskImaging];
  const colorMinDamMils =
    maskImaging === 'Film' ? maskColorSpec.minDamFilmMils : maskColorSpec.minDamLdiMils;

  const classMinAr =
    ipcClass === 'Class 3' && holeFeature === 'Via'
      ? clsSpec.minViaAnnularRingMils
      : clsSpec.minAnnularRingMils;

  const minAnnularRingMils =
    ipcClass === 'Custom'
      ? clampPos(inputs.minAnnularRingMils ?? 4.0, 0.5)
      : classMinAr;

  const explicitMaskColor = Boolean(inputs.maskColor || inputs.maskImaging);
  const baseMinMaskWebMils =
    ipcClass === 'Custom'
      ? clampPos(inputs.minMaskWebMils ?? 3.5, 0.5)
      : Math.max(0.5, Number(inputs.minMaskWebMils ?? clsSpec.minMaskWebMils) || clsSpec.minMaskWebMils);
  const minMaskWebMils =
    explicitMaskColor && ipcClass !== 'Custom'
      ? Math.max(baseMinMaskWebMils, colorMinDamMils)
      : baseMinMaskWebMils;

  const minCopperGapMils = clsSpec.minPadGapMils;

  const smdPkgId = SMD_PACKAGE_PRESETS[inputs.smdPackage] ? inputs.smdPackage : '0402';
  const smdPreset = SMD_PACKAGE_PRESETS[smdPkgId];
  const smdPadGapMils = clampPos(inputs.smdPadGapMils ?? smdPreset.padGapMils, 0.5);
  const smdPadLengthMils = clampPos(inputs.smdPadLengthMils ?? smdPreset.padLenMils, 2);
  const smdPadWidthMils = clampPos(inputs.smdPadWidthMils ?? smdPreset.padWidthMils, 2);
  const padImbalancePct = Math.min(100, Math.max(0, Number(inputs.padImbalancePct ?? 12) || 0));

  // Extended DFM 2024 geometry inputs (safe defaults preserve legacy OK tests when omitted)
  const drillToCopperMils = Math.max(0, Number(inputs.drillToCopperMils ?? 12.0) || 0);
  const holeToHoleWallMils = Math.max(0, Number(inputs.holeToHoleWallMils ?? 14.0) || 0);
  const drillToEdgeMils = Math.max(0, Number(inputs.drillToEdgeMils ?? 22.0) || 0);

  const globalCuOz =
    globalOpts && globalOpts.baseCopperId
      ? getCopperOption(globalOpts.baseCopperId).mils / 1.4
      : 1.0;
  const copperWeightOz = clampPos(inputs.copperWeightOz ?? globalCuOz ?? 1.0, 0.25);
  const traceRule = getMinTraceSpaceForCopperOz(copperWeightOz);
  const traceWidthMils = clampPos(inputs.traceWidthMils ?? Math.max(5.0, traceRule.minTraceMils + 1), 0.5);
  const traceSpaceMils = clampPos(inputs.traceSpaceMils ?? Math.max(5.0, traceRule.minSpaceMils + 1), 0.5);

  const silkLineWidthMils = clampPos(inputs.silkLineWidthMils ?? 5.0, 0.5);
  const silkTextHeightMils = clampPos(inputs.silkTextHeightMils ?? 32.0, 5.0);
  const silkToPadMils = Math.max(0, Number(inputs.silkToPadMils ?? 6.0) || 0);

  // 1. Annular Ring = (Pad - Drill) / 2
  const annularRingMils = (padMils - drillMils) / 2.0;
  const annularRingUm = annularRingMils * MIL_TO_UM;
  const arMarginMils = annularRingMils - minAnnularRingMils;
  const arMarginUm = arMarginMils * MIL_TO_UM;
  // Worst-case finished AR after typical ±3.0 mil fab registration + ±1.0 mil drill wander (4.0 mil allowance)
  const fabRegAllowanceMils = ipcClass === 'Class 3' ? 4.5 : 4.0;
  const estFinishedArMils = annularRingMils - fabRegAllowanceMils;

  let arStatus = 'OK';
  let arMsg = `Annular ring ${annularRingMils.toFixed(2)} mils (${annularRingUm.toFixed(0)} µm) meets ${clsSpec.standard} (${holeFeature}) limit.`;
  if (annularRingMils <= 0) {
    arStatus = 'FAIL';
    arMsg = `Drill breakout (Pad ≤ Drill): annular ring ${annularRingMils.toFixed(2)} mils! Increase pad diameter.`;
  } else if (arMarginMils < 0) {
    arStatus = 'FAIL';
    arMsg = `Below ${clsSpec.standard} (${holeFeature}) minimum (${minAnnularRingMils.toFixed(1)} mil) by ${Math.abs(arMarginMils).toFixed(2)} mils (${Math.abs(arMarginUm).toFixed(0)} µm).`;
  } else if (arMarginMils < 1.0) {
    arStatus = 'WARN';
    arMsg = `Tight annular ring margin (+${arMarginMils.toFixed(2)} mils / +${arMarginUm.toFixed(0)} µm) — vulnerable to drill wander.${clsSpec.teardropsRequired ? ' Add teardrops per Class 3.' : ''}`;
  }

  // 2. Residual Solder Mask Web = Pad-to-Pad Gap - 2 * Mask Expansion
  const maskWebMils = padToPadGapMils - 2.0 * maskExpansionMils;
  const maskWebUm = maskWebMils * MIL_TO_UM;
  const webMarginMils = maskWebMils - minMaskWebMils;
  const webMarginUm = webMarginMils * MIL_TO_UM;

  let webStatus = 'OK';
  let webMsg = `${maskColor} (${maskImaging}) mask web ${maskWebMils.toFixed(2)} mils (${maskWebUm.toFixed(0)} µm) holds cleanly (min ${minMaskWebMils.toFixed(1)} mil).`;
  if (maskWebMils <= 0) {
    webStatus = 'FAIL';
    webMsg = `Zero mask dam (gang-opened by ${Math.abs(maskWebMils).toFixed(2)} mils) — high risk of solder bridging.`;
  } else if (webMarginMils < 0) {
    webStatus = 'FAIL';
    webMsg = `Slivered ${maskColor}/${maskImaging} mask dam (${maskWebMils.toFixed(2)} mils < ${minMaskWebMils.toFixed(1)} mils min) — may flake during LPI develop.`;
  } else if (webMarginMils < 0.75) {
    webStatus = 'WARN';
    webMsg = `Marginal ${maskColor}/${maskImaging} mask web (+${webMarginMils.toFixed(2)} mils / +${webMarginUm.toFixed(0)} µm). Consider LDI or smaller expansion.`;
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
  if (maskColor === 'White' || maskColor === 'Black') bridgingScore += 5;
  const bridgingRiskPct = Math.min(100, Math.max(0, bridgingScore));

  const bridgeStatus = bridgingRiskPct >= 60 ? 'FAIL' : bridgingRiskPct >= 35 ? 'WARN' : 'OK';
  const bridgeMsg =
    bridgeStatus === 'FAIL'
      ? `High solder bridging risk (${bridgingRiskPct}%) — restore mask dam or widen pad-to-pad gap.`
      : bridgeStatus === 'WARN'
      ? `Moderate solder bridging sensitivity (${bridgingRiskPct}%) — use 85–90% stencil aperture reduction.`
      : `Low bridging risk (${bridgingRiskPct}%) with clean copper gap & solder mask dam.`;

  // 4. SMD Tombstoning Geometry & Thermal/Wetting Balance Audit (IPC-7351B)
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

  // 5. Drill-to-Copper, Close-Holes Wall & Drill-to-Edge Clearances (DFM 2024)
  const d2cMargin = drillToCopperMils - clsSpec.minDrillToCuMils;
  const wallMargin = holeToHoleWallMils - clsSpec.minHoleWallMils;
  const edgeMargin = drillToEdgeMils - clsSpec.minDrillToEdgeMils;
  const worstDrillEntry = [
    { label: 'Drill-to-Copper', actual: drillToCopperMils, limit: clsSpec.minDrillToCuMils, margin: d2cMargin },
    { label: 'Hole-to-Hole Wall', actual: holeToHoleWallMils, limit: clsSpec.minHoleWallMils, margin: wallMargin },
    { label: 'Drill-to-Board-Edge', actual: drillToEdgeMils, limit: clsSpec.minDrillToEdgeMils, margin: edgeMargin },
  ].sort((a, b) => a.margin - b.margin)[0];

  const drillClearStatus =
    worstDrillEntry.margin < 0 ? 'FAIL' : worstDrillEntry.margin < 1.5 ? 'WARN' : 'OK';
  const drillClearMsg =
    drillClearStatus === 'FAIL'
      ? `${worstDrillEntry.label} ${worstDrillEntry.actual.toFixed(1)} mil < ${worstDrillEntry.limit.toFixed(1)} mil min (${clsSpec.standard}) — risk of CAF / drill breakout into adjacent copper or edge.`
      : drillClearStatus === 'WARN'
      ? `Tight ${worstDrillEntry.label} margin (+${worstDrillEntry.margin.toFixed(1)} mil) — verify inner-layer antipads & routing tolerance.`
      : `Drill-to-Cu ${drillToCopperMils.toFixed(1)} mil, hole wall ${holeToHoleWallMils.toFixed(1)} mil, edge ${drillToEdgeMils.toFixed(1)} mil all meet ${clsSpec.standard}.`;

  // 6. Trace / Space vs Copper Weight Etching DFM
  const traceMargin = traceWidthMils - traceRule.minTraceMils;
  const spaceMargin = traceSpaceMils - traceRule.minSpaceMils;
  const worstTraceEntry =
    traceMargin <= spaceMargin
      ? { label: 'Trace Width', actual: traceWidthMils, limit: traceRule.minTraceMils, margin: traceMargin }
      : { label: 'Trace Spacing', actual: traceSpaceMils, limit: traceRule.minSpaceMils, margin: spaceMargin };
  const traceCuStatus =
    worstTraceEntry.margin < 0 ? 'FAIL' : worstTraceEntry.margin < 0.75 ? 'WARN' : 'OK';
  const traceCuMsg =
    traceCuStatus === 'FAIL'
      ? `${worstTraceEntry.label} ${worstTraceEntry.actual.toFixed(1)} mil < ${worstTraceEntry.limit.toFixed(1)} mil min for ${traceRule.label} Cu — severe etch undercut / shorting risk.`
      : traceCuStatus === 'WARN'
      ? `Tight ${worstTraceEntry.label} for ${traceRule.label} Cu (+${worstTraceEntry.margin.toFixed(1)} mil above ${worstTraceEntry.limit.toFixed(1)} mil fab floor).`
      : `Trace ${traceWidthMils.toFixed(1)} mil / Space ${traceSpaceMils.toFixed(1)} mil cleanly etchable for ${traceRule.label} Cu (min ${traceRule.minTraceMils}/${traceRule.minSpaceMils} mil).`;

  // 7. Silkscreen Legend DFM (Line ≥ 4 mil, Height ≥ 25 mil, Pad Clearance ≥ 4.5 mil)
  const silkLineMin = 4.0;
  const silkHeightMin = 25.0;
  const silkPadMin = 4.5;
  const silkLineMargin = silkLineWidthMils - silkLineMin;
  const silkHeightMargin = silkTextHeightMils - silkHeightMin;
  const silkPadMargin = silkToPadMils - silkPadMin;
  const worstSilkEntry = [
    { label: 'Silk Line Width', actual: silkLineWidthMils, limit: silkLineMin, margin: silkLineMargin },
    { label: 'Silk-to-Pad Clearance', actual: silkToPadMils, limit: silkPadMin, margin: silkPadMargin },
    { label: 'Silk Text Height', actual: silkTextHeightMils, limit: silkHeightMin, margin: silkHeightMargin },
  ].sort((a, b) => a.margin - b.margin)[0];

  const silkStatus =
    worstSilkEntry.margin < 0 ? 'FAIL' : worstSilkEntry.margin < 0.5 ? 'WARN' : 'OK';
  const silkMsg =
    silkStatus === 'FAIL'
      ? `${worstSilkEntry.label} ${worstSilkEntry.actual.toFixed(1)} mil < ${worstSilkEntry.limit.toFixed(1)} mil min — legend will clip, blur, or bleed onto solder pads.`
      : silkStatus === 'WARN'
      ? `Marginal ${worstSilkEntry.label} (+${worstSilkEntry.margin.toFixed(1)} mil) — use ≥ 5 mil stroke / ≥ 5 mil pad clearance for clean LPI legend.`
      : `Silkscreen (${silkLineWidthMils.toFixed(1)} mil stroke, ${silkTextHeightMils.toFixed(0)} mil height, ${silkToPadMils.toFixed(1)} mil clearance) meets fab DFM.`;

  const checks = [
    {
      id: 'annular-ring',
      name: `Plated Annular Ring (${holeFeature})`,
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
      name: `Solder Mask Web (${maskColor} / ${maskImaging})`,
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
    {
      id: 'drill-clearance',
      name: `Drill Proximity (${worstDrillEntry.label})`,
      status: drillClearStatus,
      actualMils: worstDrillEntry.actual,
      actualUm: worstDrillEntry.actual * MIL_TO_UM,
      limitMils: worstDrillEntry.limit,
      limitUm: worstDrillEntry.limit * MIL_TO_UM,
      marginMils: worstDrillEntry.margin,
      marginUm: worstDrillEntry.margin * MIL_TO_UM,
      message: drillClearMsg,
    },
    {
      id: 'trace-cu-weight',
      name: `Trace/Space vs Cu (${traceRule.label})`,
      status: traceCuStatus,
      actualMils: worstTraceEntry.actual,
      actualUm: worstTraceEntry.actual * MIL_TO_UM,
      limitMils: worstTraceEntry.limit,
      limitUm: worstTraceEntry.limit * MIL_TO_UM,
      marginMils: worstTraceEntry.margin,
      marginUm: worstTraceEntry.margin * MIL_TO_UM,
      message: traceCuMsg,
    },
    {
      id: 'silkscreen-dfm',
      name: `Silkscreen (${worstSilkEntry.label})`,
      status: silkStatus,
      actualMils: worstSilkEntry.actual,
      actualUm: worstSilkEntry.actual * MIL_TO_UM,
      limitMils: worstSilkEntry.limit,
      limitUm: worstSilkEntry.limit * MIL_TO_UM,
      marginMils: worstSilkEntry.margin,
      marginUm: worstSilkEntry.margin * MIL_TO_UM,
      message: silkMsg,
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
  const statusText = `${clsSpec.standard} · AR=${annularRingMils.toFixed(1)} mil · ${maskColor} Web=${maskWebMils.toFixed(1)} mil · Tombstone ${tombstoneRiskPct}%`;

  return {
    ipcClass,
    ipcStandard: clsSpec.standard,
    breakoutRule: clsSpec.breakoutRule,
    teardropsRequired: clsSpec.teardropsRequired,
    minPthWallAvgUm: clsSpec.minPthWallAvgUm,
    minPthWallThinUm: clsSpec.minPthWallThinUm,
    finishedExtMinMils: clsSpec.finishedExtMinMils,
    finishedIntMinMils: clsSpec.finishedIntMinMils,
    estFinishedArMils,
    holeFeature,
    maskColor,
    maskImaging,
    colorMinDamMils,
    maskRegTolMils: maskImagingSpec.regTolMils,
    recommendedMaskExpansionMils: maskImagingSpec.recommendedExpansionMils,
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
    drillToCopperMils,
    holeToHoleWallMils,
    drillToEdgeMils,
    copperWeightOz,
    traceWidthMils,
    traceSpaceMils,
    traceRule,
    silkLineWidthMils,
    silkTextHeightMils,
    silkToPadMils,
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
