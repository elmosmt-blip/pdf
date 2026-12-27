// ============================================================================
// EXT-13: IPC-7351B SMD Land Pattern & Footprint Calculator
// Active standard: IPC-7351B (June 2010; IPC-7351C never published, IPC-7352 2023)
//   - Exact Root-Sum-Square (RSS) Equations: Z_max, G_min, X_max
//   - Density Levels: Level A (Most / M), Level B (Nominal / N), Level C (Least / L)
//   - Courtyard Excess: 0.50 / 0.25 / 0.10 mm (0.15 mm Nominal for < 1608 chips)
//   - Zero Component Orientation: Level A (Pin 1 Upper-Left) vs Level B (Lower-Left)
//   - Solder Mask Dam & Multi-Pin Bridging DFM Audit
//   - IPC-7351B Naming Convention Generator
//   - Exportable JSON Schema for LLM / MCP function calling
// ============================================================================
import { MIL_TO_MM, clampPos } from '../units.js';

// Official IPC-7351B Table 3-2..3-15 Solder Joint Goals (mm) & Courtyard Excess (mm)
// Keys: M = Level A (Most), N = Level B (Nominal), L = Level C (Least)
export const IPC7351_FAMILIES = {
  chip_ge1608: {
    id: 'chip_ge1608',
    label: 'Chip Passive ≥ 1608 (0603 / 0805 / 1206)',
    prefix: 'RESC',
    isTwoTerminal: true,
    goals: {
      M: { jt: 0.55, jh: 0.00, js: 0.05, cy: 0.50 },
      N: { jt: 0.35, jh: -0.05, js: 0.00, cy: 0.25 },
      L: { jt: 0.15, jh: -0.10, js: -0.05, cy: 0.10 },
    },
    roundGridMm: 0.05,
  },
  chip_lt1608: {
    id: 'chip_lt1608',
    label: 'Small Chip Passive < 1608 (0402 / 0201 / 01005)',
    prefix: 'CAPC',
    isTwoTerminal: true,
    goals: {
      M: { jt: 0.30, jh: 0.00, js: 0.05, cy: 0.20 },
      N: { jt: 0.20, jh: 0.00, js: 0.00, cy: 0.15 },
      L: { jt: 0.10, jh: 0.00, js: -0.05, cy: 0.10 },
    },
    roundGridMm: 0.02,
  },
  gullwing_std: {
    id: 'gullwing_std',
    label: 'Gull-Wing IC > 0.625 mm Pitch (SOIC / SOP / TSSOP)',
    prefix: 'SOIC',
    isTwoTerminal: false,
    goals: {
      M: { jt: 0.55, jh: 0.45, js: 0.05, cy: 0.50 },
      N: { jt: 0.35, jh: 0.35, js: 0.03, cy: 0.25 },
      L: { jt: 0.15, jh: 0.25, js: 0.01, cy: 0.10 },
    },
    roundGridMm: 0.05,
  },
  gullwing_fine: {
    id: 'gullwing_fine',
    label: 'Fine-Pitch Gull-Wing ≤ 0.625 mm (LQFP / TQFP)',
    prefix: 'QFP',
    isTwoTerminal: false,
    goals: {
      M: { jt: 0.55, jh: 0.45, js: 0.01, cy: 0.50 },
      N: { jt: 0.35, jh: 0.35, js: -0.02, cy: 0.25 },
      L: { jt: 0.15, jh: 0.25, js: -0.04, cy: 0.10 },
    },
    roundGridMm: 0.02,
  },
  qfn_dfn: {
    id: 'qfn_dfn',
    label: 'QFN / DFN (No-Lead Perimeter + Thermal Pad)',
    prefix: 'QFN',
    isTwoTerminal: false,
    goals: {
      M: { jt: 0.40, jh: 0.00, js: -0.04, cy: 0.50 },
      N: { jt: 0.30, jh: 0.00, js: -0.04, cy: 0.25 },
      L: { jt: 0.20, jh: 0.00, js: -0.04, cy: 0.10 },
    },
    roundGridMm: 0.02,
  },
  jlead: {
    id: 'jlead',
    label: 'J-Lead (SOJ / PLCC)',
    prefix: 'SOJ',
    isTwoTerminal: false,
    goals: {
      M: { jt: 0.55, jh: 0.10, js: 0.05, cy: 0.50 },
      N: { jt: 0.35, jh: 0.00, js: 0.03, cy: 0.25 },
      L: { jt: 0.15, jh: -0.10, js: 0.01, cy: 0.10 },
    },
    roundGridMm: 0.05,
  },
};

export const IPC7351_PRESETS = {
  '0805': {
    id: '0805',
    label: '0805 (2012M) Chip',
    family: 'chip_ge1608',
    lMinMm: 1.85,
    lMaxMm: 2.15,
    tMinMm: 0.25,
    tMaxMm: 0.65,
    wMinMm: 1.10,
    wMaxMm: 1.40,
    bodyWidthMm: 1.25,
    heightMaxMm: 0.60,
    pitchMm: 0,
    pinCount: 2,
    hasThermalPad: false,
    thermalPadMm: 0,
  },
  '0603': {
    id: '0603',
    label: '0603 (1608M) Chip',
    family: 'chip_ge1608',
    lMinMm: 1.45,
    lMaxMm: 1.75,
    tMinMm: 0.20,
    tMaxMm: 0.50,
    wMinMm: 0.70,
    wMaxMm: 0.95,
    bodyWidthMm: 0.80,
    heightMaxMm: 0.55,
    pitchMm: 0,
    pinCount: 2,
    hasThermalPad: false,
    thermalPadMm: 0,
  },
  '0402': {
    id: '0402',
    label: '0402 (1005M) Chip',
    family: 'chip_lt1608',
    lMinMm: 0.95,
    lMaxMm: 1.05,
    tMinMm: 0.15,
    tMaxMm: 0.35,
    wMinMm: 0.45,
    wMaxMm: 0.55,
    bodyWidthMm: 0.50,
    heightMaxMm: 0.40,
    pitchMm: 0,
    pinCount: 2,
    hasThermalPad: false,
    thermalPadMm: 0,
  },
  '0201': {
    id: '0201',
    label: '0201 (0603M) Chip',
    family: 'chip_lt1608',
    lMinMm: 0.57,
    lMaxMm: 0.63,
    tMinMm: 0.10,
    tMaxMm: 0.20,
    wMinMm: 0.27,
    wMaxMm: 0.33,
    bodyWidthMm: 0.30,
    heightMaxMm: 0.26,
    pitchMm: 0,
    pinCount: 2,
    hasThermalPad: false,
    thermalPadMm: 0,
  },
  'soic8': {
    id: 'soic8',
    label: 'SOIC-8 (1.27 mm Pitch)',
    family: 'gullwing_std',
    lMinMm: 5.80,
    lMaxMm: 6.20,
    tMinMm: 0.40,
    tMaxMm: 1.27,
    wMinMm: 0.31,
    wMaxMm: 0.51,
    bodyWidthMm: 4.90,
    heightMaxMm: 1.75,
    pitchMm: 1.27,
    pinCount: 8,
    hasThermalPad: false,
    thermalPadMm: 0,
  },
  'lqfp48': {
    id: 'lqfp48',
    label: 'LQFP-48 (0.50 mm Pitch)',
    family: 'gullwing_fine',
    lMinMm: 8.80,
    lMaxMm: 9.20,
    tMinMm: 0.45,
    tMaxMm: 0.75,
    wMinMm: 0.17,
    wMaxMm: 0.27,
    bodyWidthMm: 7.00,
    heightMaxMm: 1.60,
    pitchMm: 0.50,
    pinCount: 48,
    hasThermalPad: false,
    thermalPadMm: 0,
  },
  'qfn32': {
    id: 'qfn32',
    label: 'QFN-32 (5×5 mm, 0.50 mm Pitch)',
    family: 'qfn_dfn',
    lMinMm: 4.90,
    lMaxMm: 5.10,
    tMinMm: 0.30,
    tMaxMm: 0.50,
    wMinMm: 0.18,
    wMaxMm: 0.30,
    bodyWidthMm: 5.00,
    heightMaxMm: 0.90,
    pitchMm: 0.50,
    pinCount: 32,
    hasThermalPad: true,
    thermalPadMm: 3.40,
  },
};

export const IPC7351_DENSITY_LEVELS = [
  { id: 'M', label: 'Level A — Most (M) · High-Rel / Wave / Hand Rework' },
  { id: 'N', label: 'Level B — Nominal (N) · Standard Reflow Production' },
  { id: 'L', label: 'Level C — Least (L) · High-Density Portable / HDI' },
];

export const IPC7351_ZERO_ORIENTATIONS = [
  { id: 'Level A', label: 'Level A (IPC-7351B Default: Pin 1 Upper-Left, CCW)' },
  { id: 'Level B', label: 'Level B (Legacy / Pin 1 Lower-Left, CCW)' },
];

export const EXT_IPC7351_LAND_PATTERN_SCHEMA = {
  name: 'calc_ext_ipc7351_land_pattern',
  version: '1.0.0',
  description:
    'Computes exact IPC-7351B SMD land pattern dimensions (Z_max, G_min, X_max, pad length/width/span, courtyard excess, IPC naming, Zero Orientation Level A/B, and solder mask dam check) using Root-Sum-Square (RSS) tolerance analysis.',
  inputSchema: {
    type: 'object',
    properties: {
      presetId: { type: 'string', enum: Object.keys(IPC7351_PRESETS), default: '0603' },
      family: { type: 'string', enum: Object.keys(IPC7351_FAMILIES), default: 'chip_ge1608' },
      densityLevel: { type: 'string', enum: ['M', 'N', 'L'], default: 'N' },
      zeroOrientation: { type: 'string', enum: ['Level A', 'Level B'], default: 'Level A' },
      lMinMm: { type: 'number', minimum: 0.2, maximum: 60, default: 1.45 },
      lMaxMm: { type: 'number', minimum: 0.2, maximum: 60, default: 1.75 },
      tMinMm: { type: 'number', minimum: 0.05, maximum: 10, default: 0.20 },
      tMaxMm: { type: 'number', minimum: 0.05, maximum: 10, default: 0.50 },
      wMinMm: { type: 'number', minimum: 0.05, maximum: 15, default: 0.70 },
      wMaxMm: { type: 'number', minimum: 0.05, maximum: 15, default: 0.95 },
      bodyWidthMm: { type: 'number', minimum: 0.2, maximum: 60, default: 0.80 },
      heightMaxMm: { type: 'number', minimum: 0.1, maximum: 25, default: 0.55 },
      pitchMm: { type: 'number', minimum: 0, maximum: 5, default: 0 },
      pinCount: { type: 'number', minimum: 2, maximum: 256, default: 2 },
      fabTolMm: { type: 'number', minimum: 0, maximum: 0.5, default: 0.10 },
      placeTolMm: { type: 'number', minimum: 0, maximum: 0.5, default: 0.05 },
      maskExpansionMm: { type: 'number', minimum: 0, maximum: 0.25, default: 0.05 },
      hasThermalPad: { type: 'boolean', default: false },
      thermalPadMm: { type: 'number', minimum: 0, maximum: 25, default: 0 },
    },
  },
};

function roundToGrid(val, grid = 0.05) {
  return Math.round(val / grid) * grid;
}

function ceilToGrid(val, grid = 0.05) {
  return Math.ceil((val - 1e-9) / grid) * grid;
}

export function calcExtIpc7351LandPattern(inputs = {}) {
  const familyId = IPC7351_FAMILIES[inputs.family] ? inputs.family : 'chip_ge1608';
  const familySpec = IPC7351_FAMILIES[familyId];
  const densityLevel = ['M', 'N', 'L'].includes(inputs.densityLevel) ? inputs.densityLevel : 'N';
  const zeroOrientation = inputs.zeroOrientation === 'Level B' ? 'Level B' : 'Level A';
  const goals = familySpec.goals[densityLevel];

  const lMinMm = clampPos(inputs.lMinMm ?? 1.45, 0.2);
  const lMaxMm = Math.max(lMinMm, clampPos(inputs.lMaxMm ?? 1.75, lMinMm));
  const tMinMm = clampPos(inputs.tMinMm ?? 0.20, 0.03);
  const tMaxMm = Math.max(tMinMm, clampPos(inputs.tMaxMm ?? 0.50, tMinMm));
  const wMinMm = clampPos(inputs.wMinMm ?? 0.70, 0.05);
  const wMaxMm = Math.max(wMinMm, clampPos(inputs.wMaxMm ?? 0.95, wMinMm));
  const bodyWidthMm = clampPos(inputs.bodyWidthMm ?? 0.80, 0.15);
  const heightMaxMm = clampPos(inputs.heightMaxMm ?? 0.55, 0.1);
  const pitchMm = Math.max(0, Number(inputs.pitchMm ?? 0) || 0);
  const pinCount = Math.max(2, Math.round(Number(inputs.pinCount ?? (familySpec.isTwoTerminal ? 2 : 8)) || 2));
  const fabTolMm = Math.max(0, Number(inputs.fabTolMm ?? 0.10) || 0);
  const placeTolMm = Math.max(0, Number(inputs.placeTolMm ?? 0.05) || 0);
  const maskExpansionMm = Math.max(0, Number(inputs.maskExpansionMm ?? 0.05) || 0);
  const hasThermalPad = Boolean(inputs.hasThermalPad);
  const thermalPadMm = hasThermalPad ? clampPos(inputs.thermalPadMm ?? 3.4, 0.5) : 0;

  // Component dimensional tolerances (IPC-7351B §3.1.5)
  const cL = lMaxMm - lMinMm;
  const cT = tMaxMm - tMinMm;
  const cW = wMaxMm - wMinMm;

  // Inner terminal span S: S_max = L_max - 2*T_min, S_min = L_min - 2*T_max
  const sMaxMm = Math.max(0.05, lMaxMm - 2.0 * tMinMm);
  const sMinMm = Math.max(0.02, lMinMm - 2.0 * tMaxMm);
  // IPC-7351B RSS inner-span tolerance: C_S = sqrt(C_L^2 + 2 * C_T^2)
  const cS = Math.hypot(cL, Math.SQRT2 * cT);

  // Root-Sum-Square combined manufacturing tolerances
  const rssL = Math.hypot(cL, fabTolMm, placeTolMm);
  const rssS = Math.hypot(cS, fabTolMm, placeTolMm);
  const rssW = Math.hypot(cW, fabTolMm, placeTolMm);

  // Exact IPC-7351B Land Pattern Formulas
  const zMaxRawMm = lMinMm + 2.0 * goals.jt + rssL;
  const gMinRawMm = Math.max(0.10, sMaxMm - 2.0 * goals.jh - rssS);
  const xMaxRawMm = Math.max(wMinMm * 0.85, wMinMm + 2.0 * goals.js + rssW);

  const grid = familySpec.roundGridMm;
  const zMaxMm = roundToGrid(zMaxRawMm, grid);
  const gMinMm = Math.max(0.10, roundToGrid(gMinRawMm, grid));
  const xMaxMm = Math.max(0.10, roundToGrid(xMaxRawMm, grid));

  const padLengthMm = Math.max(0.15, (zMaxMm - gMinMm) / 2.0);
  const padWidthMm = xMaxMm;
  const padCenterSpanMm = (zMaxMm + gMinMm) / 2.0;

  // Multi-pin pitch clearance & solder mask dam audit (IPC-7351B / DFM)
  const isQuad = familyId === 'qfn_dfn' || familyId === 'gullwing_fine' || pinCount >= 24;
  const pinsPerSide = familySpec.isTwoTerminal
    ? 1
    : isQuad
    ? Math.max(2, Math.round(pinCount / 4))
    : Math.max(2, Math.round(pinCount / 2));

  const pinSpanAlongSideMm =
    !familySpec.isTwoTerminal && pitchMm > 0
      ? (pinsPerSide - 1) * pitchMm + padWidthMm
      : Math.max(bodyWidthMm, padWidthMm);

  const adjPadGapMm =
    !familySpec.isTwoTerminal && pitchMm > 0 ? pitchMm - padWidthMm : gMinMm;
  const adjMaskWebMm = adjPadGapMm - 2.0 * maskExpansionMm;
  const minMaskWebMm = 0.10; // 4.0 mil standard green LPI dam

  // Courtyard Excess (V1/V2) & Total Courtyard Bounding Box rounded up to 0.05 mm per IPC-7351B
  const courtyardExcessMm = goals.cy;
  const rawCyLengthMm = Math.max(lMaxMm, zMaxMm) + 2.0 * courtyardExcessMm;
  const rawCyWidthMm =
    (isQuad
      ? Math.max(bodyWidthMm, zMaxMm)
      : Math.max(bodyWidthMm, pinSpanAlongSideMm)) +
    2.0 * courtyardExcessMm;
  const courtyardLengthMm = ceilToGrid(rawCyLengthMm, 0.05);
  const courtyardWidthMm = ceilToGrid(rawCyWidthMm, 0.05);

  // Exposed Thermal Pad window-pane paste recommendation (QFN/DFN)
  const epPasteCoveragePct = hasThermalPad ? 65 : 0;
  const epWindowGrid = hasThermalPad ? (thermalPadMm >= 4.0 ? 3 : 2) : 0;
  const epClearanceToLeadsMm = hasThermalPad ? (gMinMm - thermalPadMm) / 2.0 : null;

  // IPC-7351B Standard Footprint Naming Convention
  const lNom100 = Math.round(((lMinMm + lMaxMm) / 2) * 100);
  const wNom100 = Math.round(bodyWidthMm * 100);
  const hNom100 = Math.round(heightMaxMm * 100);
  const pitch100 = Math.round(pitchMm * 100);
  const ipcName = familySpec.isTwoTerminal
    ? `${familySpec.prefix}${String(Math.round(((lMinMm + lMaxMm) / 2) * 10)).padStart(2, '0')}${String(Math.round(bodyWidthMm * 10)).padStart(2, '0')}X${hNom100}${densityLevel}`
    : `${familySpec.prefix}${pitch100}P${lNom100}X${wNom100}X${hNom100}-${pinCount + (hasThermalPad ? 1 : 0)}${densityLevel}`;

  const pin1Location =
    zeroOrientation === 'Level A'
      ? 'Upper-Left (Quadrant II) · Counter-Clockwise'
      : 'Lower-Left (Quadrant III) · Counter-Clockwise';

  // DFM Warnings
  const warnings = [];
  if (adjPadGapMm <= 0.12) {
    warnings.push({
      code: 'PAD_OVERLAP_OR_BRIDGE',
      severity: 'FAIL',
      message: `Adjacent pad gap (${adjPadGapMm.toFixed(3)} mm) is critically small — risk of immediate solder bridging.`,
    });
  } else if (adjMaskWebMm < minMaskWebMm) {
    warnings.push({
      code: 'MASK_WEB_SLIVER',
      severity: 'WARN',
      message: `Residual solder mask dam (${adjMaskWebMm.toFixed(3)} mm < 0.10 mm min) — switch to gang-opened mask or reduce mask expansion to 0.035 mm.`,
    });
  }
  if (hasThermalPad && epClearanceToLeadsMm !== null && epClearanceToLeadsMm < 0.25) {
    warnings.push({
      code: 'EP_TO_LEAD_TIGHT',
      severity: epClearanceToLeadsMm < 0.15 ? 'FAIL' : 'WARN',
      message: `Thermal pad to perimeter lead clearance (${epClearanceToLeadsMm.toFixed(3)} mm < 0.25 mm) risks solder bridging under QFN.`,
    });
  }
  if (gMinMm < 0.20) {
    warnings.push({
      code: 'INNER_GAP_TIGHT',
      severity: 'WARN',
      message: `Inner heel-to-heel gap G_min = ${gMinMm.toFixed(3)} mm (< 0.20 mm) — verify solder mask web under component body.`,
    });
  }

  const hasFail = warnings.some((w) => w.severity === 'FAIL');
  const hasWarn = warnings.some((w) => w.severity === 'WARN');
  const status = hasFail ? 'critical' : hasWarn ? 'warn' : 'ok';
  const statusText = `${ipcName} · Pad ${padLengthMm.toFixed(2)}×${padWidthMm.toFixed(2)} mm · CY ${courtyardLengthMm.toFixed(2)}×${courtyardWidthMm.toFixed(2)} mm`;

  return {
    family: familyId,
    familyLabel: familySpec.label,
    isTwoTerminal: familySpec.isTwoTerminal,
    isQuad,
    densityLevel,
    zeroOrientation,
    pin1Location,
    ipcName,
    goals,
    lMinMm,
    lMaxMm,
    tMinMm,
    tMaxMm,
    wMinMm,
    wMaxMm,
    bodyWidthMm,
    heightMaxMm,
    pitchMm,
    pinCount,
    pinsPerSide,
    fabTolMm,
    placeTolMm,
    maskExpansionMm,
    sMinMm,
    sMaxMm,
    cL,
    cT,
    cW,
    cS,
    rssL,
    rssS,
    rssW,
    zMaxRawMm,
    gMinRawMm,
    xMaxRawMm,
    zMaxMm,
    gMinMm,
    xMaxMm,
    padLengthMm,
    padWidthMm,
    padCenterSpanMm,
    padLengthMils: padLengthMm / MIL_TO_MM,
    padWidthMils: padWidthMm / MIL_TO_MM,
    zMaxMils: zMaxMm / MIL_TO_MM,
    gMinMils: gMinMm / MIL_TO_MM,
    courtyardExcessMm,
    courtyardLengthMm,
    courtyardWidthMm,
    courtyardAreaMm2: courtyardLengthMm * courtyardWidthMm,
    adjPadGapMm,
    adjMaskWebMm,
    minMaskWebMm,
    hasThermalPad,
    thermalPadMm,
    epPasteCoveragePct,
    epWindowGrid,
    epClearanceToLeadsMm,
    warnings,
    status,
    statusText,
  };
}
