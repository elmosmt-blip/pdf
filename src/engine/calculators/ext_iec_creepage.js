// ============================================================================
// EXT-5: IEC 60664-1 / IEC 62368-1 Creepage, Clearance & HV Air Slots
// Pure deterministic High-Voltage Safety & Insulation Coordination solver:
//   - IEC 60664-1 (Ed. 2.0 / 3.0:2020) Tables F.1, F.2, F.4/F.5, F.8 & A.2/F.10
//   - IEC 62368-1 (ICT / Server / Power Supply) Tables 10/11 & 17 clearances/creepage
//   - Separate Air Clearance (U_imp, OVC I–IV, altitude k_alt up to 10,000 m)
//     and Surface Creepage (V_rms/DC, Pollution Degree 1–3, CTI Group I/II/IIIa/IIIb)
//   - Reinforced Insulation: 2x Basic Creepage & +1 Impulse Step (IEC 60664-1)
//     or direct Table 10/11 Reinforced row (IEC 62368-1)
//   - Milled PCB Air Slot & Insulating Rib Barrier geometry with IEC dimension X
//     (PD1=0.25 mm, PD2=1.0 mm, PD3=1.5 mm) and solder-mask compliance enforcement
//   - Exportable JSON Schema for LLM-agent function calling
// ============================================================================
import { MIL_TO_MM, clampPos } from '../units.js';

export const IEC_STANDARD_MODES = ['IEC 60664-1', 'IEC 62368-1'];
export const IEC_OVC_OPTIONS = ['I', 'II', 'III', 'IV'];
export const IEC_INSULATION_TYPES = ['Functional', 'Basic', 'Supplementary', 'Reinforced'];
export const IEC_POLLUTION_DEGREES = [1, 2, 3];
export const IEC_FIELD_CONDITIONS = ['Inhomogeneous', 'Homogeneous'];
export const IEC_BARRIER_TYPES = [
  'None',
  'Air Slot (Through-Cutout)',
  'Insulating Rib / Barrier',
];
export const IEC_COATING_OPTIONS = [
  'Bare / Standard Solder Mask',
  'IEC 60664-3 Conformal Coat (PD1)',
];

export const IEC_CTI_GROUPS = {
  I: { label: 'Group I (CTI ≥ 600)', ctiRange: '≥ 600 V', typical: 'Ceramic, GPO-3, High-CTI PTFE/BT' },
  II: { label: 'Group II (400 ≤ CTI < 600)', ctiRange: '400–599 V', typical: 'High-CTI FR-4 (Isola/Shengyi 400+)' },
  IIIa: { label: 'Group IIIa (175 ≤ CTI < 400)', ctiRange: '175–399 V', typical: 'Standard FR-4 Laminate' },
  IIIb: { label: 'Group IIIb (100 ≤ CTI < 175)', ctiRange: '100–174 V', typical: 'Unspecified FR-4 / Phenolic' },
};

// IEC 60664-1 Clause 6.8 / Table 1 & IEC 62368-1 Table O.1: Minimum slot/groove width X (mm)
export const IEC_GROOVE_X_MM = {
  1: 0.25,
  2: 1.0,
  3: 1.5,
};

// IEC 60664-1 Table F.1 — Rated impulse withstand voltage (V_peak) vs Mains L-N voltage (V_rms)
export const IEC_TABLE_F1 = [
  { maxVrms: 50,   I: 330,  II: 500,  III: 800,   IV: 1500 },
  { maxVrms: 100,  I: 500,  II: 800,  III: 1500,  IV: 2500 },
  { maxVrms: 150,  I: 800,  II: 1500, III: 2500,  IV: 4000 },
  { maxVrms: 300,  I: 1500, II: 2500, III: 4000,  IV: 6000 },
  { maxVrms: 600,  I: 2500, II: 4000, III: 6000,  IV: 8000 },
  { maxVrms: 1250, I: 4000, II: 6000, III: 8000,  IV: 12000 },
  { maxVrms: 1500, I: 6000, II: 8000, III: 10000, IV: 15000 },
];

// Preferred rated impulse voltage series (V_peak) for +1 step Reinforced Insulation (IEC 60664-1 §5.2.5)
const PREFERRED_IMPULSE_SERIES_V = [
  330, 500, 800, 1500, 2500, 4000, 6000, 8000, 10000, 12000, 15000,
];

// IEC 60664-1 Table F.2 — Minimum air clearances up to 2000 m (mm): [kV_peak, caseA_inhomog, caseB_homog]
export const IEC_TABLE_F2 = [
  [0.33, 0.01, 0.01],
  [0.40, 0.02, 0.02],
  [0.50, 0.04, 0.04],
  [0.60, 0.06, 0.06],
  [0.80, 0.10, 0.10],
  [1.00, 0.15, 0.15],
  [1.20, 0.25, 0.20],
  [1.50, 0.50, 0.30],
  [2.00, 1.00, 0.45],
  [2.50, 1.50, 0.60],
  [3.00, 2.00, 0.80],
  [4.00, 3.00, 1.20],
  [5.00, 4.00, 1.50],
  [6.00, 5.50, 2.00],
  [8.00, 8.00, 3.00],
  [10.0, 11.0, 3.50],
  [12.0, 14.0, 4.50],
  [15.0, 18.0, 5.50],
];

// IEC 62368-1 Table 10 / Table 11 clearances (mm, ≤2000 m): [kV_peak, basicMm, reinforcedMm]
export const IEC_62368_CLEARANCE_TABLE = [
  [0.50, 0.04, 0.08],
  [0.80, 0.10, 0.20],
  [1.00, 0.26, 0.52],
  [1.50, 0.76, 1.52],
  [2.00, 1.27, 2.54],
  [2.50, 1.80, 3.60],
  [3.00, 2.40, 4.80],
  [4.00, 3.80, 7.60],
  [5.00, 5.70, 11.0],
  [6.00, 7.90, 15.8],
  [8.00, 11.4, 22.8],
  [10.0, 15.2, 30.4],
  [12.0, 19.0, 38.0],
  [15.0, 24.5, 49.0],
];

// IEC 60664-1:2020 Table F.8 — Clearances for steady-state peak voltage (Case A, mm, ≤2000 m)
const IEC_TABLE_F8_STEADY = [
  [0.33, 0.01],
  [0.50, 0.04],
  [1.00, 0.26],
  [1.50, 0.76],
  [2.00, 1.27],
  [2.50, 1.80],
  [3.00, 2.40],
  [4.00, 3.80],
  [5.00, 5.70],
  [6.00, 7.90],
  [8.00, 11.4],
  [10.0, 15.2],
];

// IEC 60664-1 Table A.2 / Ed.3 Table F.10 — Altitude correction factors (> 2000 m)
export const IEC_TABLE_A2_ALTITUDE = [
  [2000, 1.00],
  [3000, 1.14],
  [4000, 1.29],
  [5000, 1.48],
  [6000, 1.70],
  [7000, 1.95],
  [8000, 2.25],
  [9000, 2.62],
  [10000, 3.02],
];

// IEC 60664-1 Table F.4 (Ed.2) / Table F.5 (Ed.3) — Minimum Creepage Distances (mm, Basic Insulation)
// Format: [Vrms, pd1_all, pd2_I, pd2_II, pd2_III, pd3_I, pd3_II, pd3_III]
export const IEC_TABLE_F4_CREEPAGE = [
  [10,   0.08,  0.40,  0.40,  0.40,  1.00,  1.00,  1.00],
  [12.5, 0.09,  0.42,  0.42,  0.42,  1.05,  1.05,  1.05],
  [16,   0.10,  0.45,  0.45,  0.45,  1.10,  1.10,  1.10],
  [20,   0.11,  0.48,  0.48,  0.48,  1.20,  1.20,  1.20],
  [25,   0.125, 0.50,  0.50,  0.50,  1.25,  1.25,  1.25],
  [32,   0.14,  0.53,  0.53,  0.53,  1.30,  1.30,  1.30],
  [40,   0.16,  0.56,  0.80,  1.10,  1.40,  1.60,  1.80],
  [50,   0.18,  0.60,  0.85,  1.20,  1.50,  1.70,  1.90],
  [63,   0.20,  0.63,  0.90,  1.25,  1.60,  1.80,  2.00],
  [80,   0.22,  0.67,  0.95,  1.30,  1.70,  1.90,  2.10],
  [100,  0.25,  0.71,  1.00,  1.40,  1.80,  2.00,  2.20],
  [125,  0.28,  0.75,  1.05,  1.50,  1.90,  2.10,  2.40],
  [160,  0.32,  0.80,  1.10,  1.60,  2.00,  2.20,  2.50],
  [200,  0.42,  1.00,  1.40,  2.00,  2.50,  2.80,  3.20],
  [250,  0.56,  1.25,  1.80,  2.50,  3.20,  3.60,  4.00],
  [320,  0.75,  1.60,  2.20,  3.20,  4.00,  4.50,  5.00],
  [400,  1.00,  2.00,  2.80,  4.00,  5.00,  5.60,  6.30],
  [500,  1.30,  2.50,  3.60,  5.00,  6.30,  7.10,  8.00],
  [630,  1.80,  3.20,  4.50,  6.30,  8.00,  9.00,  10.0],
  [800,  2.40,  4.00,  5.60,  8.00,  10.0,  11.0,  12.5],
  [1000, 3.20,  5.00,  7.10,  10.0,  12.5,  14.0,  16.0],
  [1250, 4.20,  6.30,  9.00,  12.5,  16.0,  18.0,  20.0],
  [1600, 5.60,  8.00,  11.0,  16.0,  20.0,  22.0,  25.0],
  [2000, 7.50,  10.0,  14.0,  20.0,  25.0,  28.0,  32.0],
  [2500, 10.0,  12.5,  18.0,  25.0,  32.0,  36.0,  40.0],
  [3200, 12.5,  16.0,  22.0,  32.0,  40.0,  45.0,  50.0],
];

export const IEC_PRESETS = {
  euMainsReinf: {
    label: '230V EU Mains (OVC II Reinf)',
    patch: {
      standardMode: 'IEC 60664-1',
      mainsVoltageVrms: 230,
      workingVoltageVrms: 400,
      useManualImpulse: false,
      overvoltageCategory: 'II',
      insulationType: 'Reinforced',
      pollutionDegree: 2,
      materialGroup: 'IIIa',
      altitudeM: 2000,
      conductorGapMm: 5.0,
      padLengthMm: 6.0,
      barrierType: 'Air Slot (Through-Cutout)',
      slotWidthMm: 1.5,
      slotLengthMm: 14.0,
    },
  },
  telecom5000m: {
    label: 'Telecom PSU @ 5000m (62368-1)',
    patch: {
      standardMode: 'IEC 62368-1',
      mainsVoltageVrms: 230,
      workingVoltageVrms: 400,
      useManualImpulse: false,
      overvoltageCategory: 'II',
      insulationType: 'Reinforced',
      pollutionDegree: 2,
      materialGroup: 'IIIa',
      altitudeM: 5000,
      conductorGapMm: 6.0,
      padLengthMm: 6.0,
      barrierType: 'Air Slot (Through-Cutout)',
      slotWidthMm: 1.5,
      slotLengthMm: 14.0,
    },
  },
  ev800v: {
    label: '800V DC EV Inverter (PD2)',
    patch: {
      standardMode: 'IEC 60664-1',
      mainsVoltageVrms: 600,
      workingVoltageVrms: 800,
      useManualImpulse: true,
      manualImpulseVkV: 6.0,
      overvoltageCategory: 'III',
      insulationType: 'Basic',
      pollutionDegree: 2,
      materialGroup: 'I',
      altitudeM: 3000,
      conductorGapMm: 6.5,
      padLengthMm: 8.0,
      barrierType: 'Air Slot (Through-Cutout)',
      slotWidthMm: 1.5,
      slotLengthMm: 16.0,
    },
  },
  indMotorPd3: {
    label: '400V Industrial Drive (OVC III PD3)',
    patch: {
      standardMode: 'IEC 60664-1',
      mainsVoltageVrms: 300,
      workingVoltageVrms: 400,
      useManualImpulse: false,
      overvoltageCategory: 'III',
      insulationType: 'Reinforced',
      pollutionDegree: 3,
      materialGroup: 'IIIa',
      altitudeM: 2000,
      conductorGapMm: 6.5,
      padLengthMm: 6.0,
      barrierType: 'Insulating Rib / Barrier',
      slotWidthMm: 1.5,
      slotLengthMm: 16.0,
      ribHeightMm: 4.0,
    },
  },
};

export const EXT_IEC_CREEPAGE_SCHEMA = {
  name: 'ext_iec_creepage',
  version: '1.0.0',
  description:
    'Calculates certified High-Voltage PCB Air Clearance and Surface Creepage per IEC 60664-1 (Ed. 2/3) and IEC 62368-1, including OVC I–IV impulse voltage, altitude correction above 2000 m, CTI material group interpolation, reinforced insulation rules, and milled air slot / barrier rib geometry.',
  inputSchema: {
    type: 'object',
    properties: {
      standardMode: { type: 'string', enum: IEC_STANDARD_MODES, default: 'IEC 60664-1' },
      mainsVoltageVrms: { type: 'number', minimum: 10, maximum: 1500, default: 230 },
      workingVoltageVrms: { type: 'number', minimum: 10, maximum: 3200, default: 400 },
      useManualImpulse: { type: 'boolean', default: false },
      manualImpulseVkV: { type: 'number', minimum: 0.33, maximum: 15, default: 4.0 },
      overvoltageCategory: { type: 'string', enum: IEC_OVC_OPTIONS, default: 'II' },
      insulationType: { type: 'string', enum: IEC_INSULATION_TYPES, default: 'Reinforced' },
      pollutionDegree: { type: 'integer', enum: IEC_POLLUTION_DEGREES, default: 2 },
      materialGroup: { type: 'string', enum: ['I', 'II', 'IIIa', 'IIIb'], default: 'IIIa' },
      fieldCondition: { type: 'string', enum: IEC_FIELD_CONDITIONS, default: 'Inhomogeneous' },
      altitudeM: { type: 'number', minimum: 0, maximum: 10000, default: 2000 },
      surfaceCoating: { type: 'string', enum: IEC_COATING_OPTIONS, default: 'Bare / Standard Solder Mask' },
      conductorGapMm: { type: 'number', minimum: 0.2, maximum: 60, default: 5.0 },
      padLengthMm: { type: 'number', minimum: 0.5, maximum: 60, default: 6.0 },
      barrierType: { type: 'string', enum: IEC_BARRIER_TYPES, default: 'Air Slot (Through-Cutout)' },
      slotWidthMm: { type: 'number', minimum: 0.1, maximum: 20, default: 1.5 },
      slotLengthMm: { type: 'number', minimum: 0.5, maximum: 80, default: 14.0 },
      ribHeightMm: { type: 'number', minimum: 0.5, maximum: 30, default: 3.0 },
      pcbThicknessMm: { type: 'number', minimum: 0.4, maximum: 6.0, default: 1.6 },
    },
  },
  outputSchema: {
    type: 'object',
    properties: {
      baseImpulseV: { type: 'number' },
      effectiveImpulseV: { type: 'number' },
      altitudeFactor: { type: 'number' },
      requiredClearanceMm: { type: 'number' },
      requiredCreepageMm: { type: 'number' },
      minSlotWidthXMm: { type: 'number' },
      actualClearanceMm: { type: 'number' },
      actualCreepageMm: { type: 'number' },
      clearancePass: { type: 'boolean' },
      creepagePass: { type: 'boolean' },
      slotCountsForCreepage: { type: 'boolean' },
      recommendedMinSlotLengthMm: { type: 'number' },
      warnings: { type: 'array' },
      status: { type: 'string', enum: ['ok', 'warn', 'critical'] },
      statusText: { type: 'string' },
    },
  },
};

function interpLinear(table, x, xIdx = 0, yIdx = 1) {
  if (x <= table[0][xIdx]) return table[0][yIdx];
  const last = table[table.length - 1];
  if (x >= last[xIdx]) {
    const prev = table[table.length - 2];
    const slope = (last[yIdx] - prev[yIdx]) / Math.max(1e-9, last[xIdx] - prev[xIdx]);
    return last[yIdx] + slope * (x - last[xIdx]);
  }
  for (let i = 0; i < table.length - 1; i++) {
    const a = table[i];
    const b = table[i + 1];
    if (x >= a[xIdx] && x <= b[xIdx]) {
      const frac = (x - a[xIdx]) / Math.max(1e-9, b[xIdx] - a[xIdx]);
      return a[yIdx] + frac * (b[yIdx] - a[yIdx]);
    }
  }
  return last[yIdx];
}

function lookupAltitudeFactor(altitudeM) {
  const alt = Math.max(0, Number(altitudeM) || 0);
  if (alt <= 2000) return 1.0;
  return interpLinear(IEC_TABLE_A2_ALTITUDE, Math.min(10000, alt), 0, 1);
}

function lookupBaseImpulseV(mainsVrms, ovc) {
  const v = Math.max(10, Number(mainsVrms) || 230);
  const row = IEC_TABLE_F1.find((r) => v <= r.maxVrms) || IEC_TABLE_F1[IEC_TABLE_F1.length - 1];
  return row[ovc] || row.II;
}

function stepUpImpulseV(impulseV) {
  for (let i = 0; i < PREFERRED_IMPULSE_SERIES_V.length; i++) {
    if (impulseV <= PREFERRED_IMPULSE_SERIES_V[i]) {
      return PREFERRED_IMPULSE_SERIES_V[Math.min(PREFERRED_IMPULSE_SERIES_V.length - 1, i + 1)];
    }
  }
  return PREFERRED_IMPULSE_SERIES_V[PREFERRED_IMPULSE_SERIES_V.length - 1];
}

function lookupTableF2Clearance(impulseVkV, fieldCondition, pd) {
  const colIdx = fieldCondition === 'Homogeneous' ? 2 : 1;
  const row =
    IEC_TABLE_F2.find((r) => impulseVkV <= r[0] + 1e-6) ||
    IEC_TABLE_F2[IEC_TABLE_F2.length - 1];
  const pdFloor = pd === 3 ? 0.8 : pd === 2 ? 0.2 : 0.01;
  return Math.max(row[colIdx], pdFloor);
}

function lookupIec62368Clearance(impulseVkV, isReinforced, pd) {
  const colIdx = isReinforced ? 2 : 1;
  const row =
    IEC_62368_CLEARANCE_TABLE.find((r) => impulseVkV <= r[0] + 1e-6) ||
    IEC_62368_CLEARANCE_TABLE[IEC_62368_CLEARANCE_TABLE.length - 1];
  const pdFloor = pd === 3 ? 0.8 : pd === 2 ? 0.2 : 0.04;
  return Math.max(row[colIdx], isReinforced ? pdFloor * 2 : pdFloor);
}

function lookupCreepageBasicMm(vRms, effectivePd, materialGroup) {
  const v = Math.max(0, Number(vRms) || 0);
  if (v <= 0) return 0.08;
  let colIdx = 1; // PD1 all groups
  if (effectivePd === 2) {
    colIdx = materialGroup === 'I' ? 2 : materialGroup === 'II' ? 3 : 4;
  } else if (effectivePd >= 3) {
    colIdx = materialGroup === 'I' ? 5 : materialGroup === 'II' ? 6 : 7;
  }
  return interpLinear(IEC_TABLE_F4_CREEPAGE, v, 0, colIdx);
}

export function calcExtIecCreepage(inputs = {}, globalOpts = {}) {
  const standardMode =
    inputs.standardMode === 'IEC 62368-1' ? 'IEC 62368-1' : 'IEC 60664-1';
  const mainsVoltageVrms = clampPos(inputs.mainsVoltageVrms ?? 230, 10);
  const workingVoltageVrms = clampPos(inputs.workingVoltageVrms ?? 400, 10);
  const useManualImpulse = Boolean(inputs.useManualImpulse);
  const manualImpulseVkV = Math.min(15, clampPos(inputs.manualImpulseVkV ?? 4.0, 0.33));
  const overvoltageCategory = IEC_OVC_OPTIONS.includes(inputs.overvoltageCategory)
    ? inputs.overvoltageCategory
    : 'II';
  const insulationType = IEC_INSULATION_TYPES.includes(inputs.insulationType)
    ? inputs.insulationType
    : 'Reinforced';
  const isReinforced = insulationType === 'Reinforced';

  const rawPd = [1, 2, 3].includes(Number(inputs.pollutionDegree))
    ? Number(inputs.pollutionDegree)
    : 2;
  const surfaceCoating = IEC_COATING_OPTIONS.includes(inputs.surfaceCoating)
    ? inputs.surfaceCoating
    : 'Bare / Standard Solder Mask';
  const hasQualifiedConformal = surfaceCoating === 'IEC 60664-3 Conformal Coat (PD1)';
  const effectivePd = hasQualifiedConformal ? 1 : rawPd;

  const materialGroup = IEC_CTI_GROUPS[inputs.materialGroup] ? inputs.materialGroup : 'IIIa';
  const fieldCondition =
    inputs.fieldCondition === 'Homogeneous' ? 'Homogeneous' : 'Inhomogeneous';
  const altitudeM = Math.min(10000, Math.max(0, Number(inputs.altitudeM ?? 2000) || 0));

  const conductorGapMm = clampPos(inputs.conductorGapMm ?? 5.0, 0.2);
  const padLengthMm = clampPos(inputs.padLengthMm ?? 6.0, 0.5);
  const barrierType = IEC_BARRIER_TYPES.includes(inputs.barrierType)
    ? inputs.barrierType
    : 'Air Slot (Through-Cutout)';
  const slotWidthMm = clampPos(inputs.slotWidthMm ?? 1.5, 0.1);
  const slotLengthMm = clampPos(inputs.slotLengthMm ?? 14.0, 0.5);
  const ribHeightMm = clampPos(inputs.ribHeightMm ?? 3.0, 0.2);
  const pcbThicknessMm = clampPos(inputs.pcbThicknessMm ?? 1.6, 0.4);

  // 1. Rated Impulse Withstand Voltage (Table F.1) & Reinforced Step-Up
  const baseImpulseV = useManualImpulse
    ? Math.round(manualImpulseVkV * 1000)
    : lookupBaseImpulseV(mainsVoltageVrms, overvoltageCategory);

  const effectiveImpulseV =
    standardMode === 'IEC 60664-1' && isReinforced
      ? stepUpImpulseV(baseImpulseV)
      : baseImpulseV;

  // 2. Minimum Air Clearance at ≤ 2000 m + Altitude Correction Factor (Table A.2)
  const altitudeFactor = lookupAltitudeFactor(altitudeM);
  const baseImpulseClearanceMm =
    standardMode === 'IEC 62368-1'
      ? lookupIec62368Clearance(baseImpulseV / 1000, isReinforced, effectivePd)
      : lookupTableF2Clearance(effectiveImpulseV / 1000, fieldCondition, effectivePd);

  // IEC 60664-1:2020 §5.2.2.4 steady-state peak voltage check (Table F.8)
  const workingPeakKv = (workingVoltageVrms * Math.SQRT2) / 1000;
  const steadyPeakClearanceMm =
    interpLinear(IEC_TABLE_F8_STEADY, workingPeakKv, 0, 1) * (isReinforced ? 2.0 : 1.0);
  const baseClearance2000mMm = Math.max(baseImpulseClearanceMm, steadyPeakClearanceMm);
  const requiredClearanceMm = baseClearance2000mMm * altitudeFactor;
  const requiredClearanceMils = requiredClearanceMm / MIL_TO_MM;

  // 3. Minimum Surface Creepage (Table F.4 / F.5, linear interpolation, 2x for Reinforced)
  const basicCreepageMm = lookupCreepageBasicMm(workingVoltageVrms, effectivePd, materialGroup);
  const rawCreepageMm = basicCreepageMm * (isReinforced ? 2.0 : 1.0);
  // Fundamental IEC rule: Creepage can NEVER be smaller than Clearance
  const creepageClampedByClearance = rawCreepageMm < requiredClearanceMm;
  const requiredCreepageMm = Math.max(rawCreepageMm, requiredClearanceMm);
  const requiredCreepageMils = requiredCreepageMm / MIL_TO_MM;

  // 4. Actual PCB Clearance & Creepage Geometry (None / Air Slot / Insulating Barrier Rib)
  const minSlotWidthXMm = IEC_GROOVE_X_MM[effectivePd] ?? 1.0;
  const copperToSlotMm = (conductorGapMm - slotWidthMm) * 0.5;
  const slotOverhangEachEndMm = Math.max(0, (slotLengthMm - padLengthMm) * 0.5);

  let actualClearanceMm = conductorGapMm;
  let actualCreepageMm = conductorGapMm;
  let slotCountsForCreepage = false;
  let governingCreepagePath = 'Direct Surface';
  let governingClearancePath = 'Direct Air Gap';

  if (barrierType === 'Air Slot (Through-Cutout)') {
    // An air slot does NOT extend air clearance — line-of-sight arcs directly across the slot!
    actualClearanceMm = conductorGapMm;
    governingClearancePath = 'Direct Air Across Slot';

    if (slotWidthMm >= minSlotWidthXMm && copperToSlotMm > 0 && slotOverhangEachEndMm > 0) {
      slotCountsForCreepage = true;
      actualCreepageMm = 2.0 * Math.hypot(copperToSlotMm, slotOverhangEachEndMm) + slotWidthMm;
      governingCreepagePath = 'Detour Around Slot End';
    } else {
      slotCountsForCreepage = false;
      actualCreepageMm = conductorGapMm;
      governingCreepagePath =
        slotWidthMm < minSlotWidthXMm
          ? `Bridged Straight Across (W < X=${minSlotWidthXMm} mm)`
          : 'Unblocked (Slot Shorter Than Pad)';
    }
  } else if (barrierType === 'Insulating Rib / Barrier') {
    const halfClearSpan = Math.max(0.05, copperToSlotMm);
    const overRibClearance = 2.0 * Math.hypot(halfClearSpan, ribHeightMm) + slotWidthMm;
    const aroundEndPath =
      slotOverhangEachEndMm > 0
        ? 2.0 * Math.hypot(halfClearSpan, slotOverhangEachEndMm) + slotWidthMm
        : conductorGapMm;

    if (overRibClearance <= aroundEndPath) {
      actualClearanceMm = overRibClearance;
      governingClearancePath = 'Over Barrier Top';
    } else {
      actualClearanceMm = aroundEndPath;
      governingClearancePath = 'Around Barrier End';
    }

    const overRibCreepage = conductorGapMm + 2.0 * ribHeightMm;
    if (overRibCreepage <= aroundEndPath) {
      actualCreepageMm = overRibCreepage;
      governingCreepagePath = 'Up & Over Barrier Flanks';
    } else {
      actualCreepageMm = aroundEndPath;
      governingCreepagePath = 'Around Barrier End (Extend Length!)';
    }
    slotCountsForCreepage = actualCreepageMm > conductorGapMm + 1e-4;
  }

  const slotCreepageGainMm = Math.max(0, actualCreepageMm - conductorGapMm);

  // Analytical inverse: minimum slot length needed to reach requiredCreepageMm at current Gap & Slot W
  let recommendedMinSlotLengthMm = padLengthMm;
  if (requiredCreepageMm > conductorGapMm && copperToSlotMm > 0) {
    const halfHypNeeded = Math.max(copperToSlotMm, (requiredCreepageMm - slotWidthMm) * 0.5);
    const reqOverhang = Math.sqrt(Math.max(0, halfHypNeeded * halfHypNeeded - copperToSlotMm * copperToSlotMm));
    recommendedMinSlotLengthMm = padLengthMm + 2.0 * reqOverhang;
  }

  const clearanceMarginMm = actualClearanceMm - requiredClearanceMm;
  const creepageMarginMm = actualCreepageMm - requiredCreepageMm;
  const clearanceMarginPct = (clearanceMarginMm / Math.max(0.01, requiredClearanceMm)) * 100;
  const creepageMarginPct = (creepageMarginMm / Math.max(0.01, requiredCreepageMm)) * 100;

  const clearancePass = actualClearanceMm >= requiredClearanceMm - 1e-6;
  const creepagePass = actualCreepageMm >= requiredCreepageMm - 1e-6;

  // Structured Engineering Warnings
  const warnings = [];
  if (!clearancePass) {
    warnings.push({
      code: 'CLEARANCE_FAIL',
      severity: 'FAIL',
      message: `Air Clearance ${actualClearanceMm.toFixed(2)} mm < required ${requiredClearanceMm.toFixed(2)} mm (${standardMode}, U_imp=${(effectiveImpulseV / 1000).toFixed(2)} kV, k_alt=${altitudeFactor.toFixed(2)}×). Air slots do not increase clearance — widen gap or add a solid barrier.`,
    });
  }
  if (!creepagePass) {
    warnings.push({
      code: 'CREEPAGE_FAIL',
      severity: 'FAIL',
      message: `Surface Creepage ${actualCreepageMm.toFixed(2)} mm < required ${requiredCreepageMm.toFixed(2)} mm (PD${effectivePd}, Group ${materialGroup}, ${insulationType}). Extend slot length to ≥ ${recommendedMinSlotLengthMm.toFixed(1)} mm or switch to higher-CTI laminate.`,
    });
  }
  if (barrierType === 'Air Slot (Through-Cutout)' && slotWidthMm < minSlotWidthXMm) {
    warnings.push({
      code: 'SLOT_NARROWER_THAN_X',
      severity: 'FAIL',
      message: `Milled slot width ${slotWidthMm.toFixed(2)} mm < IEC dimension X = ${minSlotWidthXMm.toFixed(2)} mm for PD${effectivePd} — contamination bridges the slot, so it adds 0 mm creepage!`,
    });
  }
  if (barrierType !== 'None' && copperToSlotMm < 0.5) {
    warnings.push({
      code: 'COPPER_TO_SLOT_DFM',
      severity: copperToSlotMm <= 0 ? 'FAIL' : 'WARN',
      message:
        copperToSlotMm <= 0
          ? `Slot width (${slotWidthMm.toFixed(2)} mm) collides with copper pads (gap ${conductorGapMm.toFixed(2)} mm)!`
          : `Copper-to-slot-edge clearance is only ${copperToSlotMm.toFixed(2)} mm (< 0.50 mm standard CNC routing keep-out).`,
    });
  }
  if (barrierType === 'Air Slot (Through-Cutout)' && slotLengthMm <= padLengthMm) {
    warnings.push({
      code: 'SLOT_NO_OVERHANG',
      severity: 'WARN',
      message: `Slot length (${slotLengthMm.toFixed(1)} mm) ≤ pad overlap (${padLengthMm.toFixed(1)} mm) — creepage bypasses slot ends directly.`,
    });
  }
  if (materialGroup === 'IIIb' && effectivePd === 3 && workingVoltageVrms > 630) {
    warnings.push({
      code: 'CTI_IIIB_PD3_LIMIT',
      severity: 'WARN',
      message: 'IEC 60664-1 discourages Material Group IIIb (CTI < 175) above 630 V in Pollution Degree 3.',
    });
  }
  if (!hasQualifiedConformal) {
    warnings.push({
      code: 'SOLDER_MASK_RULE',
      severity: 'INFO',
      message:
        'Standard LPI solder mask does NOT reduce IEC 60664-1 / 62368-1 creepage; only qualified IEC 60664-3 conformal coating lowers microenvironment to PD1.',
    });
  }

  const hasFail = warnings.some((w) => w.severity === 'FAIL');
  const hasWarn = warnings.some((w) => w.severity === 'WARN');
  const tightMargin =
    clearancePass &&
    creepagePass &&
    (clearanceMarginPct < 15 || creepageMarginPct < 15);
  const status = hasFail ? 'critical' : hasWarn || tightMargin ? 'warn' : 'ok';

  const statusText = !clearancePass
    ? `Clearance FAIL (${actualClearanceMm.toFixed(2)} / ${requiredClearanceMm.toFixed(2)} mm)`
    : !creepagePass
    ? `Creepage FAIL (${actualCreepageMm.toFixed(2)} / ${requiredCreepageMm.toFixed(2)} mm)`
    : `Certified PASS · Clr ${actualClearanceMm.toFixed(2)} mm · Crp ${actualCreepageMm.toFixed(2)} mm`;

  // 20-point voltage sweep curve for live Recharts chart
  const maxSweepV = Math.max(1000, Math.ceil((workingVoltageVrms * 1.4) / 100) * 100);
  const voltageSweep = [];
  for (let i = 0; i <= 20; i++) {
    const v = Math.round(50 + ((maxSweepV - 50) * i) / 20);
    const vPeakKv = (v * Math.SQRT2) / 1000;
    const vSteadyClr =
      interpLinear(IEC_TABLE_F8_STEADY, vPeakKv, 0, 1) * (isReinforced ? 2.0 : 1.0);
    const reqClr = Math.max(baseImpulseClearanceMm, vSteadyClr) * altitudeFactor;
    const reqCrp = Math.max(
      lookupCreepageBasicMm(v, effectivePd, materialGroup) * (isReinforced ? 2.0 : 1.0),
      reqClr
    );
    voltageSweep.push({
      voltageVrms: v,
      reqClearanceMm: Number(reqClr.toFixed(3)),
      reqCreepageMm: Number(reqCrp.toFixed(3)),
    });
  }

  return {
    standardMode,
    mainsVoltageVrms,
    workingVoltageVrms,
    workingPeakKv,
    overvoltageCategory,
    insulationType,
    isReinforced,
    pollutionDegree: rawPd,
    effectivePd,
    surfaceCoating,
    hasQualifiedConformal,
    materialGroup,
    ctiInfo: IEC_CTI_GROUPS[materialGroup],
    fieldCondition,
    altitudeM,
    altitudeFactor,
    baseImpulseV,
    effectiveImpulseV,
    baseClearance2000mMm,
    requiredClearanceMm,
    requiredClearanceMils,
    basicCreepageMm,
    rawCreepageMm,
    creepageClampedByClearance,
    requiredCreepageMm,
    requiredCreepageMils,
    conductorGapMm,
    padLengthMm,
    barrierType,
    slotWidthMm,
    slotLengthMm,
    ribHeightMm,
    pcbThicknessMm,
    minSlotWidthXMm,
    copperToSlotMm,
    slotOverhangEachEndMm,
    slotCountsForCreepage,
    slotCreepageGainMm,
    recommendedMinSlotLengthMm,
    actualClearanceMm,
    actualClearanceMils: actualClearanceMm / MIL_TO_MM,
    actualCreepageMm,
    actualCreepageMils: actualCreepageMm / MIL_TO_MM,
    governingClearancePath,
    governingCreepagePath,
    clearanceMarginMm,
    creepageMarginMm,
    clearanceMarginPct,
    creepageMarginPct,
    clearancePass,
    creepagePass,
    voltageSweep,
    warnings,
    status,
    statusText,
    units: globalOpts?.units || 'Imperial',
  };
}
