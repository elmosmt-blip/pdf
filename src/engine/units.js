// ============================================================================
// Saturn PCB Toolkit V8.48 — Physical Constants, Materials & Unit Engine
// ============================================================================

export const C_LIGHT = 299792458; // m/s
export const PI_SATURN = 3.14159; // Matches Saturn PCB Toolkit V8.48 precision
export const EPS0 = 8.854187817e-12; // F/m
export const MU0 = 4 * Math.PI * 1e-7; // H/m
export const ETA0 = 376.730313461; // Ohms (free space impedance)

export const CU_MELTING_TEMP_C = 1084.62; // °C (pure copper melting point)
export const CU_RHO_20 = 1.7241e-8; // Ohm·m (100% IACS annealed copper at 20°C)
export const CU_RHO_PLATED_20 = 1.9935e-8; // Ohm·m (electroplated via barrel copper at 20°C)
export const CU_ALPHA = 0.00393; // 1/°C temp coefficient of resistivity
export const CU_K_THERMAL = 393.9; // W/(m·K) thermal conductivity of copper
export const CU_DENSITY_G_CM3 = 8.96; // g/cm³
export const FR4_DENSITY_G_CM3 = 1.85; // g/cm³

export const MIL_TO_MM = 0.0254;
export const MIL_TO_M = 2.54e-5;
export const IN_TO_MM = 25.4;
export const IN_TO_M = 0.0254;

export const SUBSTRATE_PRESETS = [
  { id: 'FR-4 STD', name: 'FR-4 STD', er: 4.6, tg: 130, df: 0.020, kThermal: 0.30 },
  { id: 'FR-4 High Tg', name: 'FR-4 High Tg (370HR)', er: 4.2, tg: 180, df: 0.016, kThermal: 0.35 },
  { id: 'Isola FR408HR', name: 'Isola FR408HR', er: 3.68, tg: 190, df: 0.0092, kThermal: 0.38 },
  { id: 'Megtron 6', name: 'Panasonic Megtron 6', er: 3.4, tg: 185, df: 0.002, kThermal: 0.40 },
  { id: 'Rogers RO4350B', name: 'Rogers RO4350B', er: 3.48, tg: 280, df: 0.0037, kThermal: 0.69 },
  { id: 'Rogers RO4003C', name: 'Rogers RO4003C', er: 3.38, tg: 280, df: 0.0027, kThermal: 0.71 },
  { id: 'RT/duroid 5880', name: 'Rogers RT/duroid 5880', er: 2.2, tg: 260, df: 0.0009, kThermal: 0.20 },
  { id: 'Nelco N4000-13SI', name: 'Nelco N4000-13 SI', er: 3.4, tg: 210, df: 0.008, kThermal: 0.36 },
  { id: 'Polyimide', name: 'Polyimide (Flex)', er: 3.5, tg: 250, df: 0.004, kThermal: 0.25 },
  { id: 'Alumina 96%', name: 'Alumina (96% Ceramic)', er: 9.4, tg: 1000, df: 0.0004, kThermal: 24.0 },
  { id: 'PTFE', name: 'PTFE / Teflon', er: 2.1, tg: 260, df: 0.0002, kThermal: 0.25 },
  { id: 'Custom', name: 'Custom Dielectric', er: 4.6, tg: 130, df: 0.020, kThermal: 0.30 },
];

// Saturn PCB V8.48 exact oz-to-mils mapping (0.5oz = 0.70 mils, 1oz = 1.40 mils -> total 2.10 mils)
export const BASE_COPPER_OPTIONS = [
  { id: '0.25oz', label: '0.25oz', oz: 0.25, mils: 0.35 },
  { id: '0.5oz', label: '0.5oz', oz: 0.5, mils: 0.7 },
  { id: '1oz', label: '1oz', oz: 1.0, mils: 1.4 },
  { id: '1.5oz', label: '1.5oz', oz: 1.5, mils: 2.1 },
  { id: '2oz', label: '2oz', oz: 2.0, mils: 2.8 },
  { id: '2.5oz', label: '2.5oz', oz: 2.5, mils: 3.5 },
  { id: '3oz', label: '3oz', oz: 3.0, mils: 4.2 },
  { id: '4oz', label: '4oz', oz: 4.0, mils: 5.6 },
  { id: '5oz', label: '5oz', oz: 5.0, mils: 7.0 },
];

export const PLATING_OPTIONS = [
  { id: 'Bare PCB', label: 'Bare PCB', oz: 0, mils: 0.0 },
  { id: '0.5oz', label: '0.5oz', oz: 0.5, mils: 0.7 },
  { id: '1oz', label: '1oz', oz: 1.0, mils: 1.4 },
  { id: '1.5oz', label: '1.5oz', oz: 1.5, mils: 2.1 },
  { id: '2oz', label: '2oz', oz: 2.0, mils: 2.8 },
  { id: '2.5oz', label: '2.5oz', oz: 2.5, mils: 3.5 },
  { id: '3oz', label: '3oz', oz: 3.0, mils: 4.2 },
];

export const PLANE_THICKNESS_OPTIONS = [
  { id: '0.5oz / 1oz', label: '0.5oz / 1oz', mils: 1.4 },
  { id: '2oz', label: '2oz', mils: 2.8 },
];

export const DEFAULT_GLOBAL_OPTIONS = {
  units: 'Imperial', // 'Imperial' | 'Metric'
  substrateId: 'FR-4 STD',
  er: 4.6,
  tg: 130,
  df: 0.02,
  baseCopperId: '0.5oz',
  platingId: '1oz',
  planeThicknessId: '0.5oz / 1oz',
  conductorLayer: 'External Layer', // 'Internal Layer' | 'External Layer'
  passiveCircuit: 'Microstrip', // 'Microstrip' | 'Stripline'
  viaPropertySelection: 'Via Properties', // 'Via Properties' | 'Via Stub Length'
  viaLayerSet: 'Multi Layer', // '2 Layer' | 'Multi Layer' | 'Microvia'
  tempRiseC: 20,
  ambientTempC: 22,
};

export const DEFAULT_PROGRAM_OPTIONS = {
  decimalSeparator: '.', // '.' or ','
  useSaturnPi: true,
  autoSolve: true,
  highQuality3D: true,
  showFieldLines: true,
};

export function getCopperOption(id) {
  return BASE_COPPER_OPTIONS.find((o) => o.id === id) || BASE_COPPER_OPTIONS[1];
}

export function getPlatingOption(id) {
  return PLATING_OPTIONS.find((o) => o.id === id) || PLATING_OPTIONS[2];
}

export function getTotalCopperMils(globalOpts) {
  const base = getCopperOption(globalOpts?.baseCopperId ?? '0.5oz').mils;
  const plating =
    globalOpts?.conductorLayer === 'Internal Layer'
      ? 0
      : getPlatingOption(globalOpts?.platingId ?? '1oz').mils;
  return base + plating;
}

export function getBasePlusPlatingMils(globalOpts) {
  const base = getCopperOption(globalOpts?.baseCopperId ?? '0.5oz').mils;
  const plating = getPlatingOption(globalOpts?.platingId ?? '1oz').mils;
  return base + plating;
}

export function getPi(programOpts) {
  return programOpts?.useSaturnPi === false ? Math.PI : PI_SATURN;
}

// Length / Area / Temperature helpers
export const milsToMm = (mils) => mils * MIL_TO_MM;
export const mmToMils = (mm) => mm / MIL_TO_MM;
export const milsToIn = (mils) => mils / 1000;
export const inToMils = (inches) => inches * 1000;
export const milsToUm = (mils) => mils * 25.4;
export const umToMils = (um) => um / 25.4;
export const inToMm = (inches) => inches * IN_TO_MM;
export const mmToIn = (mm) => mm / IN_TO_MM;
export const sqMilsToMm2 = (sqMils) => sqMils * (MIL_TO_MM * MIL_TO_MM);
export const mm2ToSqMils = (mm2) => mm2 / (MIL_TO_MM * MIL_TO_MM);
export const sqInToCm2 = (sqIn) => sqIn * 6.4516;
export const cm2ToSqIn = (cm2) => cm2 / 6.4516;

export const cToF = (c) => c * 1.8 + 32;
export const fToC = (f) => (f - 32) / 1.8;
export const deltaCToDeltaF = (dc) => dc * 1.8;
export const cToK = (c) => c + 273.15;

export function toDisplaySmallLen(mils, units) {
  return units === 'Metric' ? milsToMm(mils) : mils;
}

export function fromDisplaySmallLen(val, units) {
  return units === 'Metric' ? mmToMils(val) : val;
}

export function smallLenUnit(units) {
  return units === 'Metric' ? 'mm' : 'mils';
}

export function toDisplayLargeLen(inches, units) {
  return units === 'Metric' ? inToMm(inches) : inches;
}

export function fromDisplayLargeLen(val, units) {
  return units === 'Metric' ? mmToIn(val) : val;
}

export function largeLenUnit(units) {
  return units === 'Metric' ? 'mm' : 'Inches';
}

export function toDisplayAreaSmall(sqMils, units) {
  return units === 'Metric' ? sqMilsToMm2(sqMils) : sqMils;
}

export function smallAreaUnit(units) {
  return units === 'Metric' ? 'mm²' : 'Sq.mils';
}

export function toDisplayAreaLarge(sqIn, units) {
  return units === 'Metric' ? sqInToCm2(sqIn) : sqIn;
}

export function fromDisplayAreaLarge(val, units) {
  return units === 'Metric' ? cm2ToSqIn(val) : val;
}

export function largeAreaUnit(units) {
  return units === 'Metric' ? 'cm²' : 'Sq.In';
}

export function freqToHz(val, unit) {
  const map = { Hz: 1, KHz: 1e3, kHz: 1e3, MHz: 1e6, GHz: 1e9 };
  return val * (map[unit] || 1);
}

export function capToFarads(val, unit) {
  const map = { F: 1, mF: 1e-3, uF: 1e-6, nF: 1e-9, pF: 1e-12, fF: 1e-15 };
  return val * (map[unit] || 1e-6);
}

export function indToHenries(val, unit) {
  const map = { H: 1, mH: 1e-3, uH: 1e-6, nH: 1e-9, pH: 1e-12 };
  return val * (map[unit] || 1e-3);
}

export function safeNum(val, fallback = 0) {
  const n = Number(val);
  return Number.isFinite(n) ? n : fallback;
}

export function clampPos(val, min = 1e-9) {
  const n = Number(val);
  if (!Number.isFinite(n) || n < min) return min;
  return n;
}

export function formatNum(val, decimals = 4, sep = '.') {
  if (!Number.isFinite(val)) return 'N/A';
  const s = val.toFixed(decimals);
  return sep === ',' ? s.replace('.', ',') : s;
}
