// ============================================================================
// EXT-14: IPC-2223E/F & IPC-6013E Flex & Rigid-Flex Calculator
// Verified official rules:
//   - IPC-2223E/F Minimum Bend Radius Multipliers:
//       Static (Flex-to-Install): 1L = 6×t, 2L = 12×t, ≥3L = 24×t
//       Dynamic (Continuous):     1L = 100×t, 2L = 150×t, ≥3L = 200×t
//   - Bending Strain: ε = t / (2·R + t) (RA vs ED Cu fatigue limits; Acrylic ≤ 10%)
//   - IPC-6013E PTH Wall Plating:
//       Type 2 (2L Flex): Class 2 = 10 µm (8 min), Class 3 = 12 µm (10 min)
//       Type 3/4 (ML Flex / Rigid-Flex): Class 2 = 20/18 µm, Class 3 = 25/20 µm
//       Rigid-Flex > 1.5 mm low-Tg: 35 µm avg / 30 µm min
//   - IPC-6013E Copper Wrap Plating: Class 2 ≥ 5 µm, Class 3 ≥ 12 µm
//   - Bend Zone DFM: Via-to-Bend ≥ 1.27 mm (50 mil), Neutral Axis, Staggered Traces
//   - Exportable JSON Schema for LLM / MCP function calling
// ============================================================================
import { MIL_TO_MM, clampPos } from '../units.js';

export const FLEX_TYPES = [
  { id: 'Type 1', label: 'Type 1 — Single-Sided Flex (1L)', defaultLayers: 1 },
  { id: 'Type 2', label: 'Type 2 — Double-Sided Flex (2L)', defaultLayers: 2 },
  { id: 'Type 3', label: 'Type 3 — Multilayer Flex (≥3L)', defaultLayers: 4 },
  { id: 'Type 4', label: 'Type 4 — Rigid-Flex Multilayer', defaultLayers: 4 },
];

export const FLEX_APPLICATION_MODES = [
  { id: 'Static', label: 'Static (Flex-to-Install / Service Fold)' },
  { id: 'Dynamic', label: 'Dynamic (Continuous Flexing — RA Cu Required)' },
];

export const FLEX_COPPER_FOILS = [
  { id: 'RA', label: 'RA — Rolled Annealed (High Ductility, Dynamic Rated)' },
  { id: 'ED', label: 'ED — Electrodeposited (Static Only, Lower Ductility)' },
];

export const FLEX_ADHESIVE_MODES = [
  { id: 'Adhesiveless', label: 'Adhesiveless Polyimide (Thinnest, High Rel)' },
  { id: 'Acrylic', label: 'Acrylic Adhesive (25 µm/bondline, Strain ≤ 10%)' },
];

export const EXT_FLEX_RIGIDFLEX_SCHEMA = {
  name: 'calc_ext_flex_rigidflex',
  version: '1.0.0',
  description:
    'Computes IPC-2223E/F flex/rigid-flex stackup thickness, minimum bend radius (static 6×/12×/24× vs dynamic 100×/150×/200×), bending strain ε=t/(2R+t), RA vs ED copper fatigue life, acrylic adhesive 10% strain cap, and IPC-6013E Type 2/3/4 PTH & wrap plating compliance.',
  inputSchema: {
    type: 'object',
    properties: {
      flexType: { type: 'string', enum: ['Type 1', 'Type 2', 'Type 3', 'Type 4'], default: 'Type 2' },
      applicationMode: { type: 'string', enum: ['Static', 'Dynamic'], default: 'Static' },
      ipcClass: { type: 'string', enum: ['Class 2', 'Class 3'], default: 'Class 2' },
      copperLayerCount: { type: 'number', minimum: 1, maximum: 8, default: 2 },
      bendRadiusMm: { type: 'number', minimum: 0.2, maximum: 150, default: 3.0 },
      bendAngleDeg: { type: 'number', minimum: 15, maximum: 180, default: 180 },
      copperWeightOz: { type: 'number', minimum: 0.25, maximum: 3, default: 0.5 },
      copperFoilType: { type: 'string', enum: ['RA', 'ED'], default: 'RA' },
      polyimideCoreUm: { type: 'number', minimum: 12.5, maximum: 125, default: 25 },
      adhesiveMode: { type: 'string', enum: ['Adhesiveless', 'Acrylic'], default: 'Adhesiveless' },
      coverlayPiUm: { type: 'number', minimum: 12.5, maximum: 50, default: 25 },
      coverlayAdhUm: { type: 'number', minimum: 0, maximum: 50, default: 25 },
      unbondedAirGap: { type: 'boolean', default: false },
      rigidBoardThicknessMm: { type: 'number', minimum: 0.4, maximum: 4.0, default: 1.6 },
      lowTgRigid: { type: 'boolean', default: false },
      pthWallPlatingUm: { type: 'number', minimum: 5, maximum: 60, default: 22 },
      cuWrapUm: { type: 'number', minimum: 0, maximum: 30, default: 12 },
      viaToBendMm: { type: 'number', minimum: 0, maximum: 20, default: 2.5 },
    },
  },
};

export function calcExtFlexRigidFlex(inputs = {}) {
  const flexType = ['Type 1', 'Type 2', 'Type 3', 'Type 4'].includes(inputs.flexType)
    ? inputs.flexType
    : 'Type 2';
  const applicationMode = inputs.applicationMode === 'Dynamic' ? 'Dynamic' : 'Static';
  const ipcClass = inputs.ipcClass === 'Class 3' ? 'Class 3' : 'Class 2';

  const rawLayers = Math.max(1, Math.min(8, Math.round(Number(inputs.copperLayerCount ?? 2) || 2)));
  const copperLayerCount =
    flexType === 'Type 1'
      ? 1
      : flexType === 'Type 2'
      ? 2
      : Math.max(3, rawLayers);

  const bendRadiusMm = clampPos(inputs.bendRadiusMm ?? 3.0, 0.2);
  const bendAngleDeg = Math.max(10, Math.min(180, Number(inputs.bendAngleDeg ?? 180) || 180));
  const copperWeightOz = clampPos(inputs.copperWeightOz ?? 0.5, 0.25);
  const copperFoilType = inputs.copperFoilType === 'ED' ? 'ED' : 'RA';
  const polyimideCoreUm = clampPos(inputs.polyimideCoreUm ?? 25, 12.5);
  const adhesiveMode = inputs.adhesiveMode === 'Acrylic' ? 'Acrylic' : 'Adhesiveless';
  const coverlayPiUm = clampPos(inputs.coverlayPiUm ?? 25, 12.5);
  const coverlayAdhUm = Math.max(0, Number(inputs.coverlayAdhUm ?? 25) || 0);
  const unbondedAirGap = Boolean(inputs.unbondedAirGap) && copperLayerCount >= 3;
  const rigidBoardThicknessMm = clampPos(inputs.rigidBoardThicknessMm ?? 1.6, 0.4);
  const lowTgRigid = Boolean(inputs.lowTgRigid);
  const pthWallPlatingUm = clampPos(inputs.pthWallPlatingUm ?? 22, 1);
  const cuWrapUm = Math.max(0, Number(inputs.cuWrapUm ?? 12) || 0);
  const viaToBendMm = Math.max(0, Number(inputs.viaToBendMm ?? 2.5) || 0);

  // Stackup thickness buildup (µm & mm)
  const cuLayerUm = copperWeightOz * 34.8; // IPC-4562 1 oz ≈ 34.8 µm
  const baseAdhPerSideUm = adhesiveMode === 'Acrylic' ? 25.0 : 0.0;
  const coreCount = Math.max(1, Math.ceil(copperLayerCount / 2));
  const bondPlyCount = Math.max(0, coreCount - 1);
  const bondPlyUm = unbondedAirGap ? 0 : 50.0; // 2 mil acrylic/epoxy bondply if bonded
  const totalCopperUm = copperLayerCount * cuLayerUm;
  const totalPiCoreUm = coreCount * polyimideCoreUm;
  const totalBaseAdhUm = copperLayerCount * baseAdhPerSideUm + bondPlyCount * bondPlyUm;
  const totalCoverlayUm = 2.0 * (coverlayPiUm + coverlayAdhUm);

  const totalFlexThicknessUm = totalCopperUm + totalPiCoreUm + totalBaseAdhUm + totalCoverlayUm;
  const totalFlexThicknessMm = totalFlexThicknessUm / 1000.0;
  const totalFlexThicknessMils = totalFlexThicknessMm / MIL_TO_MM;

  // In unbonded (bookbinder / air-gap) ≥3L construction, each 2L sub-circuit bends independently
  const effectiveBendThickMm = unbondedAirGap
    ? (2.0 * cuLayerUm + polyimideCoreUm + 2.0 * baseAdhPerSideUm + totalCoverlayUm) / 1000.0
    : totalFlexThicknessMm;

  // Official IPC-2223E/F Minimum Bend Radius Multipliers
  let minRadiusMultiplier;
  if (applicationMode === 'Dynamic') {
    minRadiusMultiplier = copperLayerCount === 1 ? 100 : copperLayerCount === 2 ? 150 : 200;
  } else {
    minRadiusMultiplier = copperLayerCount === 1 ? 6 : copperLayerCount === 2 ? 12 : 24;
  }
  const minBendRadiusMm = minRadiusMultiplier * effectiveBendThickMm;
  const minBendRadiusMils = minBendRadiusMm / MIL_TO_MM;
  const bendRatioActual = bendRadiusMm / Math.max(effectiveBendThickMm, 0.001);
  const bendRadiusOk = bendRadiusMm >= minBendRadiusMm;

  // IPC-2223 Bending Strain ε = t / (2R + t) (outer fiber) & Cu-layer neutral-axis strain
  const outerFiberStrainPct = (effectiveBendThickMm / (2.0 * bendRadiusMm + effectiveBendThickMm)) * 100.0;
  // For symmetric 1L flex, copper sits on neutral axis -> ε_cu = t_cu / (2R + t_flex)
  const cuStrainPct =
    copperLayerCount === 1
      ? ((cuLayerUm / 1000.0) / (2.0 * bendRadiusMm + effectiveBendThickMm)) * 100.0
      : outerFiberStrainPct * (totalCopperUm / Math.max(totalFlexThicknessUm, 1) + 0.55);
  const boundedCuStrainPct = Math.min(outerFiberStrainPct, cuStrainPct);

  const maxCuStrainLimitPct =
    applicationMode === 'Dynamic'
      ? copperFoilType === 'RA'
        ? 0.30
        : 0.15
      : copperFoilType === 'RA'
      ? 10.0
      : 3.0;
  const acrylicStrainLimitPct = 10.0;
  const strainOk = boundedCuStrainPct <= maxCuStrainLimitPct;
  const acrylicStrainOk = adhesiveMode !== 'Acrylic' || outerFiberStrainPct <= acrylicStrainLimitPct;

  // Approximate Coffin-Manson flex endurance estimate (cycles) for RA vs ED copper
  const ductilityCoeff = copperFoilType === 'RA' ? 0.35 : 0.10;
  const strainFrac = Math.max(boundedCuStrainPct / 100.0, 1e-4);
  const estFlexCycles = Math.min(
    1e8,
    Math.max(10, Math.round(0.5 * (ductilityCoeff / strainFrac) ** 2.15))
  );

  // Neutral-axis bend arc length for mechanical enclosure layout
  const bendArcLengthMm = (bendAngleDeg / 180.0) * Math.PI * (bendRadiusMm + effectiveBendThickMm / 2.0);

  // Official IPC-6013E PTH Wall Plating & Copper Wrap Requirements
  const isType4ThickLowTg = flexType === 'Type 4' && rigidBoardThicknessMm > 1.5 && lowTgRigid;
  let minPthAvgUm = 0;
  let minPthThinUm = 0;
  let minWrapUm = 0;
  let ipc6013eRule = 'Type 1 single-sided flex has no plated through-holes';

  if (flexType === 'Type 2') {
    minPthAvgUm = ipcClass === 'Class 3' ? 12 : 10;
    minPthThinUm = ipcClass === 'Class 3' ? 10 : 8;
    minWrapUm = ipcClass === 'Class 3' ? 12 : 5;
    ipc6013eRule = `IPC-6013E Type 2 ${ipcClass}: PTH ≥ ${minPthAvgUm} µm avg (${minPthThinUm} µm min), Wrap ≥ ${minWrapUm} µm`;
  } else if (flexType === 'Type 3' || flexType === 'Type 4') {
    if (isType4ThickLowTg) {
      minPthAvgUm = 35;
      minPthThinUm = 30;
      minWrapUm = ipcClass === 'Class 3' ? 12 : 5;
      ipc6013eRule = `IPC-6013E Type 4 (>1.5 mm low-Tg): PTH ≥ 35 µm avg (30 µm min), Wrap ≥ ${minWrapUm} µm`;
    } else {
      minPthAvgUm = ipcClass === 'Class 3' ? 25 : 20;
      minPthThinUm = ipcClass === 'Class 3' ? 20 : 18;
      minWrapUm = ipcClass === 'Class 3' ? 12 : 5;
      ipc6013eRule = `IPC-6013E ${flexType} ${ipcClass}: PTH ≥ ${minPthAvgUm} µm avg (${minPthThinUm} µm min), Wrap ≥ ${minWrapUm} µm`;
    }
  }

  const pthPlatingOk = flexType === 'Type 1' || pthWallPlatingUm >= minPthAvgUm;
  const wrapPlatingOk = flexType === 'Type 1' || cuWrapUm >= minWrapUm;

  // Bend-zone DFM keepouts
  const minViaToBendMm = flexType === 'Type 4' ? 2.54 : 1.27; // 100 mil rigid-flex transition / 50 mil flex
  const viaToBendOk = flexType === 'Type 1' || viaToBendMm >= minViaToBendMm;

  const warnings = [];
  if (!bendRadiusOk) {
    warnings.push({
      code: 'BEND_RADIUS_VIOLATION',
      severity: 'FAIL',
      message: `Bend radius R=${bendRadiusMm.toFixed(2)} mm (${bendRatioActual.toFixed(1)}×t) violates IPC-2223E/F ${applicationMode} ${copperLayerCount}L minimum ${minBendRadiusMm.toFixed(2)} mm (${minRadiusMultiplier}×t).`,
    });
  }
  if (applicationMode === 'Dynamic' && copperFoilType === 'ED') {
    warnings.push({
      code: 'ED_FOIL_IN_DYNAMIC_FLEX',
      severity: 'FAIL',
      message: 'Electrodeposited (ED) copper fractures rapidly under dynamic flexing — IPC-2223 mandates Rolled Annealed (RA) copper.',
    });
  }
  if (applicationMode === 'Dynamic' && copperLayerCount > 1 && !unbondedAirGap) {
    warnings.push({
      code: 'MULTILAYER_DYNAMIC_WARN',
      severity: 'WARN',
      message: `Dynamic ${copperLayerCount}L flex moves copper off the neutral axis — use 1L RA Cu or unbonded air-gap construction.`,
    });
  }
  if (!strainOk) {
    warnings.push({
      code: 'COPPER_STRAIN_EXCEEDED',
      severity: 'FAIL',
      message: `Copper bending strain ${boundedCuStrainPct.toFixed(2)}% exceeds ${applicationMode} ${copperFoilType} limit (${maxCuStrainLimitPct.toFixed(2)}%).`,
    });
  }
  if (!acrylicStrainOk) {
    warnings.push({
      code: 'ACRYLIC_ADHESIVE_STRAIN',
      severity: 'FAIL',
      message: `Outer-fiber strain ${outerFiberStrainPct.toFixed(2)}% exceeds 10% acrylic adhesive cracking limit — switch to Adhesiveless PI.`,
    });
  }
  if (!pthPlatingOk) {
    warnings.push({
      code: 'IPC6013E_PTH_THIN',
      severity: 'FAIL',
      message: `PTH plating ${pthWallPlatingUm.toFixed(1)} µm < IPC-6013E minimum ${minPthAvgUm} µm avg (${flexType} ${ipcClass}).`,
    });
  }
  if (!wrapPlatingOk) {
    warnings.push({
      code: 'IPC6013E_WRAP_THIN',
      severity: 'WARN',
      message: `Surface copper wrap ${cuWrapUm.toFixed(1)} µm < IPC-6013E ${ipcClass} requirement (≥ ${minWrapUm} µm).`,
    });
  }
  if (!viaToBendOk) {
    warnings.push({
      code: 'VIA_TOO_CLOSE_TO_BEND',
      severity: 'WARN',
      message: `Via / stiffener keepout ${viaToBendMm.toFixed(2)} mm < ${minViaToBendMm.toFixed(2)} mm recommended from bend tangent.`,
    });
  }

  const dfmChecklist = [
    'Route traces perpendicular (90°) to bend axis; avoid 90° corners or vias inside bend region.',
    copperLayerCount >= 2 ? 'Stagger traces between adjacent flex layers to prevent I-beam stiffness & cracking.' : '1L copper placed on neutral axis minimizes cyclic bending strain.',
    'Use 45° cross-hatched ground planes (30–50% Cu) in bend zones and teardrops at all pad exits.',
    flexType === 'Type 4' ? 'Add strain-relief epoxy bead at rigid-to-flex interface & button-plate PTH only in rigid zones.' : 'Add polyimide stiffener under ZIF fingers / connectors.',
  ];

  const hasFail = warnings.some((w) => w.severity === 'FAIL');
  const hasWarn = warnings.some((w) => w.severity === 'WARN');
  const status = hasFail ? 'critical' : hasWarn ? 'warn' : 'ok';
  const statusText = `${flexType} ${applicationMode} · t=${totalFlexThicknessUm.toFixed(0)}µm · R_min=${minBendRadiusMm.toFixed(2)}mm (${minRadiusMultiplier}×) · ε=${boundedCuStrainPct.toFixed(2)}%`;

  return {
    flexType,
    applicationMode,
    ipcClass,
    copperLayerCount,
    bendRadiusMm,
    bendAngleDeg,
    copperWeightOz,
    copperFoilType,
    polyimideCoreUm,
    adhesiveMode,
    coverlayPiUm,
    coverlayAdhUm,
    unbondedAirGap,
    rigidBoardThicknessMm,
    lowTgRigid,
    totalCopperUm,
    totalPiCoreUm,
    totalBaseAdhUm,
    totalCoverlayUm,
    totalFlexThicknessUm,
    totalFlexThicknessMm,
    totalFlexThicknessMils,
    effectiveBendThickMm,
    minRadiusMultiplier,
    minBendRadiusMm,
    minBendRadiusMils,
    bendRatioActual,
    bendRadiusOk,
    outerFiberStrainPct,
    cuStrainPct: boundedCuStrainPct,
    maxCuStrainLimitPct,
    acrylicStrainLimitPct,
    strainOk,
    acrylicStrainOk,
    estFlexCycles,
    bendArcLengthMm,
    minPthAvgUm,
    minPthThinUm,
    minWrapUm,
    pthWallPlatingUm,
    cuWrapUm,
    pthPlatingOk,
    wrapPlatingOk,
    ipc6013eRule,
    viaToBendMm,
    minViaToBendMm,
    viaToBendOk,
    dfmChecklist,
    warnings,
    status,
    statusText,
  };
}
