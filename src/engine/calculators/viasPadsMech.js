import {
  C_LIGHT,
  CU_ALPHA,
  CU_DENSITY_G_CM3,
  CU_K_THERMAL,
  CU_RHO_PLATED_20,
  FR4_DENSITY_G_CM3,
  IN_TO_MM,
  MIL_TO_M,
  MIL_TO_MM,
  clampPos,
  getCopperOption,
  getIpc6012fFinishedCopper,
  getPi,
  getPlatingOption,
} from '../units.js';

// ============================================================================
// 7. Via Properties (IPC-2152 with Modifiers, LC Resonance, Thermal Array)
// ============================================================================
export function calcViaProperties(inputs, globalOpts, programOpts) {
  const pi = getPi(programOpts);
  const d = clampPos(inputs.holeDiamMils ?? 10, 1);
  const D1 = clampPos(inputs.padDiamMils ?? 20, d + 1);
  const D2 = Math.max(D1 + 2, clampPos(inputs.antipadDiamMils ?? 40, D1 + 2));
  const h = clampPos(inputs.viaHeightMils ?? 62, 2);
  const t = clampPos(inputs.platingThicknessMils ?? 1, 0.1);
  const viaCount = Math.max(1, Math.round(Number(inputs.viaCount ?? 10) || 1));
  const stubLengthMils = Math.min(h, Math.max(0, Number(inputs.stubLengthMils ?? 20) || 0));

  const er = clampPos(globalOpts?.er ?? 4.6, 1.0);
  const dT = clampPos(globalOpts?.tempRiseC ?? 20, 0.5);
  const Ta = Number(globalOpts?.ambientTempC ?? 22);
  const Tg = Number(globalOpts?.tg ?? 130);
  const layerSet = globalOpts?.viaLayerSet || 'Multi Layer';
  const propertyMode = globalOpts?.viaPropertySelection || 'Via Properties';

  // Via Capacitance (Howard Johnson / Saturn V8.48): C = 1.41 * Er * T * D1 / (D2 - D1) [pF, dims in inches]
  const viaCapacitancePf = (1.41 * er * (h / 1000) * (D1 / 1000)) / ((D2 - D1) / 1000);

  // Via Inductance (Goldfarb & Pucel): L = 5.08 * h * (ln(4*h/d) + 1) [nH, h in inches]
  // Guarded against negative log term for ultra-low-profile microvias where d >> 4*h
  const indLogTerm = Math.max(0.05, Math.log((4.0 * h) / d) + 1.0);
  const viaInductanceNh = 5.08 * (h / 1000) * indLogTerm;

  // Via Characteristic Impedance: Z0 = sqrt(L / C)
  const viaImpedanceOhms = Math.sqrt((viaInductanceNh * 1e-9) / (viaCapacitancePf * 1e-12));

  // Resonant Frequency: f_res = 1 / (2 * pi * sqrt(L * C))
  const sqrtLC = Math.sqrt(viaInductanceNh * 1e-9 * (viaCapacitancePf * 1e-12));
  const resonantFreqMHz = 1.0 / (2.0 * pi * sqrtLC) / 1e6;

  // Step Response (10-90% LC risetime): 1.1 * sqrt(L * C)
  const stepResponsePs = 1.1 * sqrtLC * 1e12;

  // Barrel Conductor Cross-Section: pi * t * (d + t) [Sq.mils]
  const crossSectionSqMils = Math.PI * t * (d + t);
  const crossSectionMm2 = crossSectionSqMils * MIL_TO_MM * MIL_TO_MM;

  // Electroplated Via Copper DC Resistance at Via Temperature (Ta + dT)
  const viaTempC = Ta + dT;
  const rhoPlated = CU_RHO_PLATED_20 * (1.0 + CU_ALPHA * (viaTempC - 20.0));
  const viaDcResistanceOhms = (rhoPlated * h) / (crossSectionSqMils * MIL_TO_M);

  // IPC-2152 with Modifiers Via Current Capacity
  // Multi Layer calibrated to Saturn PCB V8.48 exact benchmark (1.9785 A at A=34.56 sq.mils, dT=20°C, h=62 mils)
  const layerModifier =
    layerSet === '2 Layer' ? 0.875 : layerSet === 'Microvia' ? 0.82 : 1.0;
  const thicknessModifier = (h / 62.0) ** 0.06;
  const viaCurrentAmps =
    0.0405919 * layerModifier * thicknessModifier * dT ** 0.44 * crossSectionSqMils ** 0.725;

  // Power Dissipation, dBm, Voltage Drop
  const powerDissipationW = viaCurrentAmps * viaCurrentAmps * viaDcResistanceOhms;
  const powerDissipationDbm = 10.0 * Math.log10(Math.max(powerDissipationW * 1000.0, 1e-12));
  const voltageDropMv = viaCurrentAmps * viaDcResistanceOhms * 1000.0;

  // Mechanical & Thermal Info
  const aspectRatio = h / d;
  const currentDensityAMil2 = viaCurrentAmps / crossSectionSqMils;
  const thermalResistanceCW =
    (h * MIL_TO_M) / (CU_K_THERMAL * (crossSectionSqMils * MIL_TO_M * MIL_TO_M));
  const thermalResistancePerArrayCW = thermalResistanceCW / viaCount;

  // Via Stub Length Resonance: f_stub = c / (4 * L_stub * sqrt(Er))
  const stubResonanceGHz =
    stubLengthMils > 0.1
      ? C_LIGHT / (4.0 * (stubLengthMils * MIL_TO_M) * Math.sqrt(er)) / 1e9
      : 999;

  // Controlled-Depth Backdrilling DFM (Altium / IPC-6012F High-Speed Rules):
  // Bit oversize +8..10 mil over finished hole, ±2 mil depth tol, ≤10 mil target stub, ≥10 mil plane clearance
  const backdrillBitMinMils = d + 8.0;
  const backdrillBitNomMils = d + 10.0;
  const backdrillDepthTolMils = 2.0;
  const backdrillMaxStubMils = 10.0;
  const backdrillPlaneClearanceMils = 10.0;
  const backdrillMinAntipadMils = backdrillBitNomMils + 2.0 * backdrillPlaneClearanceMils;
  const backdrillDfm = {
    bitMinMils: backdrillBitMinMils,
    bitNomMils: backdrillBitNomMils,
    depthTolMils: backdrillDepthTolMils,
    targetMaxStubMils: backdrillMaxStubMils,
    minPlaneClearanceMils: backdrillPlaneClearanceMils,
    minAntipadMils: backdrillMinAntipadMils,
    antipadOk: D2 >= backdrillMinAntipadMils,
    stubExceedsLimit: stubLengthMils > backdrillMaxStubMils,
    recommended: stubResonanceGHz < 12 || stubLengthMils > backdrillMaxStubMils,
  };

  // IPC-6012F PTH / Via Barrel Plating Compliance (Class 2: 20 µm avg / 18 µm thin; Class 3: 25 µm avg / 20 µm thin)
  const platingThicknessUm = t * 25.4;
  const ipc6012f = {
    platingThicknessUm,
    annularRingMils: (D1 - d) / 2.0,
    class2AvgPass: platingThicknessUm >= 20.0,
    class2ThinPass: platingThicknessUm >= 18.0,
    class3AvgPass: platingThicknessUm >= 25.0,
    class3ThinPass: platingThicknessUm >= 20.0,
  };

  let status = 'ok';
  let statusText = `AR ${aspectRatio.toFixed(2)}:1 | Z0=${viaImpedanceOhms.toFixed(1)}Ω`;
  if (aspectRatio > 10 || viaTempC > Tg * 0.9) {
    status = 'critical';
    statusText =
      aspectRatio > 10
        ? `High Aspect Ratio (${aspectRatio.toFixed(1)}:1 > 10:1)`
        : `Overheat Risk (${viaTempC.toFixed(1)}°C near Tg)`;
  } else if (
    aspectRatio > 8 ||
    (propertyMode === 'Via Stub Length' && stubResonanceGHz < 12) ||
    Math.abs(viaImpedanceOhms - 50) > 15
  ) {
    status = 'warn';
    statusText =
      propertyMode === 'Via Stub Length' && stubResonanceGHz < 12
        ? `Stub Resonance @ ${stubResonanceGHz.toFixed(2)} GHz — Backdrill!`
        : `Check Via Impedance / Aspect Ratio`;
  }

  return {
    holeDiamMils: d,
    padDiamMils: D1,
    antipadDiamMils: D2,
    viaHeightMils: h,
    platingThicknessMils: t,
    viaCount,
    stubLengthMils,
    stubResonanceGHz,
    propertyMode,
    layerSet,
    viaCapacitancePf,
    viaInductanceNh,
    viaImpedanceOhms,
    viaDcResistanceOhms,
    resonantFreqMHz,
    stepResponsePs,
    powerDissipationW,
    powerDissipationDbm,
    crossSectionSqMils,
    crossSectionMm2,
    viaCurrentAmps,
    aspectRatio,
    currentDensityAMil2,
    viaTempC,
    thermalResistanceCW,
    thermalResistancePerArrayCW,
    voltageDropMv,
    backdrillDfm,
    ipc6012f,
    status,
    statusText,
  };
}

// ============================================================================
// 8. Padstack Calculator (IPC-2221B Table 9-1 / IPC-2222 / IPC-6012F Class 2/3)
// ============================================================================
export function calcPadstack(inputs, globalOpts) {
  const leadDiamMils = clampPos(inputs.leadDiamMils ?? 28, 2);
  const densityLevel = inputs.densityLevel || 'Level B (Nominal)';
  const holeType = inputs.holeType || 'PTH';
  const ipcClass = inputs.ipcClass === 'Class 3' ? 'Class 3' : 'Class 2';
  const layerCount = Math.max(2, Math.min(32, Math.round(Number(inputs.layerCount ?? 4) || 4)));
  const boardThicknessMils = clampPos(inputs.boardThicknessMils ?? 62, 10);
  const solderMaskExpMils = Math.max(0, Number(inputs.solderMaskExpMils ?? 3) || 0);
  const thermalSpokes = Math.max(0, Math.min(4, Math.round(Number(inputs.thermalSpokes ?? 4))));
  const spokeWidthMils = clampPos(inputs.spokeWidthMils ?? 10, 3);
  const thermalClearanceMils = clampPos(inputs.thermalClearanceMils ?? 12, 4);
  const planeCuMils = globalOpts?.planeThicknessId === '2oz' ? 2.8 : 1.4;

  // PTH uses IPC-2222 hole clearance + IPC-2221B Fabrication Allowance (0.60 / 0.50 / 0.40 mm = 24 / 20 / 16 mil)
  //   -> PTH Class 2 Pad = FinishedHole + 2*2 + (24 / 20 / 16) = +28 / +24 / +20 mil
  // Via uses IPC-2221B Table 9-1 Via Fabrication Allowance c = 0.40 / 0.25 / 0.20 mm (15.75 / 9.84 / 7.87 mil)
  //   -> L = a + 2*b + c (+2 mil lamination allowance when >8 layers)
  const specMap = {
    'Level A (Most)':    { holeAdd: 10, minRing: 2, fabAllowPth: 24, fabAllowVia: 0.40 / MIL_TO_MM, antipadAdd: 24 },
    'Level B (Nominal)': { holeAdd: 8,  minRing: 2, fabAllowPth: 20, fabAllowVia: 0.25 / MIL_TO_MM, antipadAdd: 20 },
    'Level C (Least)':   { holeAdd: 6,  minRing: 2, fabAllowPth: 16, fabAllowVia: 0.20 / MIL_TO_MM, antipadAdd: 16 },
  };
  const spec = specMap[densityLevel] || specMap['Level B (Nominal)'];

  const isNpth = holeType === 'NPTH';
  const isVia = holeType === 'Via';
  const isClass3 = ipcClass === 'Class 3';
  const isHighLayerCount = layerCount > 8;
  const highLayerExtraMils = isHighLayerCount ? 2.0 : 0.0;

  const finishedHoleMils = isVia ? leadDiamMils : leadDiamMils + spec.holeAdd;
  const platingAllowanceMils = isNpth ? 0 : isVia ? 3.0 : 4.0;
  const drillSizeMils = finishedHoleMils + platingAllowanceMils;

  // NPTH has no soldered copper pad — dimension represents minimum copper keepout clearance ring (+20 mil over drill)
  const keepoutDiamMils = drillSizeMils + 20;

  let padDiamMils;
  let formulaRef;
  if (isNpth) {
    padDiamMils = keepoutDiamMils;
    formulaRef = 'NPTH Keepout (Drill + 20 mil)';
  } else if (isVia) {
    // IPC-2221B Table 9-1 Via land: L = a + 2b + c (+2 mil for >8L registration)
    const viaIpc2221bPad = finishedHoleMils + 2 * spec.minRing + spec.fabAllowVia + highLayerExtraMils;
    // IPC-6012F Class 3 Via zero-breakout design AR: ≥5.5 mil (≤8L) or ≥6.5 mil (>8L) over drill
    const class3MinViaAr = isHighLayerCount ? 6.5 : 5.5;
    padDiamMils = isClass3
      ? Math.max(viaIpc2221bPad, drillSizeMils + 2 * class3MinViaAr)
      : viaIpc2221bPad;
    formulaRef = isClass3
      ? `IPC-2221B Table 9-1 + IPC-6012F Class 3 Via (${isHighLayerCount ? '>8L' : '≤8L'})`
      : `IPC-2221B Table 9-1 Via (c=${spec.fabAllowVia.toFixed(2)} mil${isHighLayerCount ? ', >8L +2 mil' : ''})`;
  } else {
    // PTH: IPC-2222 / IPC-2221B (+28 / +24 / +20 mil for Class 2; Class 3 enforces ≥6.5 / 7.5 mil design AR over drill)
    const pthBasePad = finishedHoleMils + 2 * spec.minRing + spec.fabAllowPth;
    const class3MinPthAr = isHighLayerCount ? 7.5 : 6.5;
    padDiamMils = isClass3
      ? Math.max(pthBasePad + highLayerExtraMils, drillSizeMils + 2 * class3MinPthAr)
      : pthBasePad;
    formulaRef = isClass3
      ? `IPC-2222 + IPC-6012F Class 3 PTH (${isHighLayerCount ? '>8L' : '≤8L'}, zero breakout)`
      : `IPC-2222 / IPC-2221B PTH (+${2 * spec.minRing + spec.fabAllowPth} mil over FHS)`;
  }

  const actualAnnularRingMils = isNpth ? 0 : (padDiamMils - drillSizeMils) / 2;
  const teardropsRecommended = !isNpth && (isClass3 || actualAnnularRingMils < 5.0);
  const solderMaskOpeningMils = padDiamMils + 2 * solderMaskExpMils;
  const antipadDiamMils = padDiamMils + spec.antipadAdd;

  // Thermal relief geometry on internal plane (IPC-2152 spoke ampacity; NPTH has no plated barrel -> 0 A)
  const thermalIdMils = padDiamMils;
  const thermalOdMils = thermalIdMils + 2 * thermalClearanceMils;
  const effSpokes = isNpth ? 0 : thermalSpokes;
  const spokeTotalAreaSqMils = effSpokes * spokeWidthMils * planeCuMils;
  const spokeCurrentCapAmps =
    effSpokes > 0
      ? 0.0454 * 1.06 * 1.18 * clampPos(globalOpts?.tempRiseC ?? 20, 1) ** 0.5453 * spokeTotalAreaSqMils ** 0.6533
      : 0;
  const aspectRatio = boardThicknessMils / drillSizeMils;

  let status = 'ok';
  let statusText = isNpth
    ? `NPTH Keepout Ø${keepoutDiamMils.toFixed(1)} mil | AR ${aspectRatio.toFixed(1)}:1`
    : `${ipcClass} Ring ${actualAnnularRingMils.toFixed(1)} mil | AR ${aspectRatio.toFixed(1)}:1`;
  if (!isNpth && actualAnnularRingMils < 3) {
    status = 'critical';
    statusText = `Annular Ring Breakout Risk (< 3 mils)`;
  } else if (aspectRatio > 10 || (!isNpth && thermalSpokes > 0 && spokeWidthMils < 6)) {
    status = 'warn';
    statusText = `High AR (${aspectRatio.toFixed(1)}:1) or Narrow Spokes`;
  }

  return {
    leadDiamMils,
    densityLevel,
    holeType,
    ipcClass,
    layerCount,
    formulaRef,
    teardropsRecommended,
    isNpthKeepout: isNpth,
    keepoutDiamMils,
    finishedHoleMils,
    drillSizeMils,
    padDiamMils,
    actualAnnularRingMils,
    minAnnularRingSpecMils: isClass3 ? (isVia ? (isHighLayerCount ? 6.5 : 5.5) : (isHighLayerCount ? 7.5 : 6.5)) : spec.minRing,
    solderMaskOpeningMils,
    solderMaskExpMils,
    antipadDiamMils,
    thermalSpokes,
    spokeWidthMils,
    thermalClearanceMils,
    thermalIdMils,
    thermalOdMils,
    spokeTotalAreaSqMils,
    spokeCurrentCapAmps,
    aspectRatio,
    boardThicknessMils,
    status,
    statusText,
  };
}

// ============================================================================
// 9. Mechanical Information (IPC-6012F Stackup, IPC-TM-650 2.4.22C Bow & Twist)
// ============================================================================
export function calcMechanical(inputs, globalOpts) {
  const boardLenIn = clampPos(inputs.boardLengthIn ?? 4.0, 0.2);
  const boardWidIn = clampPos(inputs.boardWidthIn ?? 3.0, 0.2);
  const layerCount = Math.max(2, Math.min(16, Math.round(Number(inputs.layerCount ?? 4) / 2) * 2));
  const coreThickMils = clampPos(inputs.coreThicknessMils ?? 40, 2);
  const prepregThickMils = clampPos(inputs.prepregThicknessMils ?? 8, 2);
  const solderMaskThickMils = clampPos(inputs.solderMaskMils ?? 0.8, 0.2);
  const minDrillMils = clampPos(inputs.minDrillMils ?? 8, 2);
  const copperCoveragePct = Math.min(100, Math.max(5, Number(inputs.copperCoveragePct ?? 65)));
  const assemblyType = inputs.assemblyType || 'SMT';
  const drillTolMode = inputs.drillTolMode || 'Standard (IPC-6012)';
  const ipcClass = inputs.ipcClass === 'Class 3' ? 'Class 3' : 'Class 2';

  const baseCopperId = globalOpts?.baseCopperId ?? '0.5oz';
  const platingId = globalOpts?.platingId ?? '1oz';
  const innerCopperId = inputs.innerCopperId ?? '0.5oz';
  const outerCuMils =
    getCopperOption(baseCopperId).mils +
    getPlatingOption(platingId).mils;
  const innerCuMils = getCopperOption(innerCopperId).mils;

  // IPC-6012F Table 3-17 (internal) & Table 3-18 (external) minimum finished copper
  const ipc6012fOuterCu = getIpc6012fFinishedCopper(baseCopperId, { isInternal: false, ipcClass });
  const ipc6012fInnerCu = getIpc6012fFinishedCopper(innerCopperId, { isInternal: true, ipcClass });

  // Standard industry Foil-Laminated symmetric construction (synced with EXT-1 Stackup Planner):
  // 2L: 1 Core; 4L: PP — Core — PP (1 Core + 2 Prepregs); 6L: PP — Core — PP — Core — PP (2 Cores + 3 Prepregs)
  const numCores = layerCount === 2 ? 1 : layerCount / 2 - 1;
  const numPrepregs = layerCount === 2 ? 0 : layerCount / 2;
  const dielectricMils =
    layerCount === 2
      ? coreThickMils
      : numCores * coreThickMils + numPrepregs * prepregThickMils;
  const totalCopperMils = 2 * outerCuMils + Math.max(0, layerCount - 2) * innerCuMils;
  const totalThicknessMils = dielectricMils + totalCopperMils + 2 * solderMaskThickMils;
  const totalThicknessMm = totalThicknessMils * MIL_TO_MM;

  // Official IPC-6012 board thickness tolerance: ≥31 mil (0.79 mm) -> ±10%; <31 mil -> ±3.0 mil (±0.076 mm)
  const isThickBoard = totalThicknessMils >= 31.0;
  const thicknessTolMils = isThickBoard ? totalThicknessMils * 0.10 : 3.0;
  const thicknessTolPct = isThickBoard ? 10.0 : (3.0 / Math.max(totalThicknessMils, 1)) * 100.0;
  const thicknessTolRule = isThickBoard
    ? '±10% (IPC-6012 ≥ 31 mil / 0.79 mm)'
    : '±3.0 mil (IPC-6012 < 31 mil / 0.79 mm)';

  // IPC-6012 PTH / NPTH finished hole tolerances (Standard vs Tight/Press-Fit)
  const isTightDrill = drillTolMode.toLowerCase().includes('tight') || drillTolMode.toLowerCase().includes('press');
  const drillTolPthMils = isTightDrill ? 2.0 : 3.0;
  const drillTolNpthMils = isTightDrill ? 1.0 : 2.0;
  const aspectRatio = totalThicknessMils / minDrillMils;

  // IPC-6012F (effective Jan 2024) minimum pressed dielectric spacing: 65 µm (2.56 mil)
  const minDielectricLayerMils =
    layerCount === 2 ? coreThickMils : Math.min(coreThickMils, prepregThickMils);
  const ipc6012fMinDielMils = 2.56;
  const ipc6012fMinDielOk = minDielectricLayerMils >= ipc6012fMinDielMils;

  const areaSqIn = boardLenIn * boardWidIn;
  const areaCm2 = areaSqIn * 6.4516;
  const diagonalIn = Math.hypot(boardLenIn, boardWidIn);

  // IPC-6012 Bow & Twist limits + IPC-TM-650 2.4.22C Go/No-Go Feeler Gauge formulas:
  //   Bow along Length: R_L = L * B / 100
  //   Bow along Width:  R_W = W * B / 100
  //   Twist (3 corners clamped, 4th corner lift): R = 2 * D * T / 100
  const bowTwistLimitPct =
    assemblyType === 'Fine-Pitch / BGA'
      ? 0.50
      : assemblyType === 'Non-SMT / Through-Hole'
      ? 1.50
      : 0.75;
  const maxBowLengthMils = boardLenIn * 1000 * (bowTwistLimitPct / 100);
  const maxBowWidthMils = boardWidIn * 1000 * (bowTwistLimitPct / 100);
  const maxTwistMils = 2.0 * diagonalIn * 1000 * (bowTwistLimitPct / 100);
  const maxBowTwistMils = diagonalIn * 1000 * (bowTwistLimitPct / 100);

  // Mass calculation
  const dielectricVolCm3 = areaCm2 * (dielectricMils * MIL_TO_MM * 0.1);
  const copperVolCm3 = areaCm2 * (totalCopperMils * MIL_TO_MM * 0.1) * (copperCoveragePct / 100);
  const fr4MassG = dielectricVolCm3 * FR4_DENSITY_G_CM3;
  const copperMassG = copperVolCm3 * CU_DENSITY_G_CM3;
  const totalMassG = fr4MassG + copperMassG;
  const totalMassOz = totalMassG / 28.3495;

  // Build explicit symmetric foil-laminated layer stackup list for table & 3D exploded view
  const stackupLayers = [];
  stackupLayers.push({ name: 'Top Solder Mask', type: 'mask', thicknessMils: solderMaskThickMils });
  stackupLayers.push({ name: 'L1 (Top Signal)', type: 'copper', thicknessMils: outerCuMils });
  for (let i = 1; i < layerCount; i++) {
    const isCore = layerCount === 2 ? true : i % 2 === 0;
    stackupLayers.push({
      name: isCore
        ? `Core ${layerCount === 2 ? 1 : Math.floor(i / 2)}`
        : `Prepreg ${Math.ceil(i / 2)}`,
      type: isCore ? 'core' : 'prepreg',
      thicknessMils: isCore ? coreThickMils : prepregThickMils,
    });
    const layerIdx = i + 1;
    const isBottom = layerIdx === layerCount;
    const role = isBottom
      ? `L${layerIdx} (Bottom Signal)`
      : layerIdx === 2
      ? `L${layerIdx} (GND Plane)`
      : layerIdx === layerCount - 1
      ? `L${layerIdx} (PWR Plane)`
      : `L${layerIdx} (Inner Signal)`;
    stackupLayers.push({
      name: role,
      type: isBottom ? 'copper' : layerIdx === 2 || layerIdx === layerCount - 1 ? 'plane' : 'copper',
      thicknessMils: isBottom ? outerCuMils : innerCuMils,
    });
  }
  stackupLayers.push({ name: 'Bottom Solder Mask', type: 'mask', thicknessMils: solderMaskThickMils });

  let status = 'ok';
  let statusText = `${totalThicknessMm.toFixed(2)} mm | AR ${aspectRatio.toFixed(1)}:1`;
  if (aspectRatio > 10) {
    status = 'critical';
    statusText = `Aspect Ratio ${aspectRatio.toFixed(1)}:1 Exceeds Std 10:1`;
  } else if (!ipc6012fMinDielOk) {
    status = 'warn';
    statusText = `Dielectric ${minDielectricLayerMils.toFixed(2)} mil < IPC-6012F 2.56 mil (65 µm) min`;
  } else if (aspectRatio > 8) {
    status = 'warn';
    statusText = `Tight Fab Aspect Ratio (${aspectRatio.toFixed(1)}:1)`;
  }

  return {
    boardLenIn,
    boardWidIn,
    boardLenMm: boardLenIn * IN_TO_MM,
    boardWidMm: boardWidIn * IN_TO_MM,
    layerCount,
    ipcClass,
    assemblyType,
    drillTolMode,
    totalThicknessMils,
    totalThicknessMm,
    dielectricMils,
    totalCopperMils,
    outerCuMils,
    innerCuMils,
    ipc6012fOuterCu,
    ipc6012fInnerCu,
    minDielectricLayerMils,
    ipc6012fMinDielMils,
    ipc6012fMinDielOk,
    thicknessTolPct,
    thicknessTolMils,
    thicknessTolRule,
    drillTolPthMils,
    drillTolNpthMils,
    minDrillMils,
    aspectRatio,
    areaSqIn,
    areaCm2,
    diagonalIn,
    bowTwistLimitPct,
    maxBowLengthMils,
    maxBowWidthMils,
    maxTwistMils,
    maxBowTwistMils,
    fr4MassG,
    copperMassG,
    totalMassG,
    totalMassOz,
    stackupLayers,
    status,
    statusText,
  };
}

// ============================================================================
// 10. Min Conductor Spacing (IPC-2221B Table 6-1 & IPC-9592B)
// ============================================================================
// IPC-2221B Table 6-1 base clearances in mm for voltage brackets
const IPC2221_TABLE_MM = [
  // [maxV, B1,    B2,    B3,    B4,    A5,    A6,    A7]
  [15,   0.05,  0.10,  0.10,  0.05,  0.13,  0.13,  0.13],
  [30,   0.05,  0.10,  0.10,  0.05,  0.13,  0.25,  0.13],
  [50,   0.10,  0.60,  0.60,  0.13,  0.13,  0.40,  0.13],
  [100,  0.10,  0.60,  1.50,  0.13,  0.13,  0.50,  0.13],
  [150,  0.20,  0.60,  3.20,  0.40,  0.40,  0.80,  0.40],
  [170,  0.20,  1.25,  3.20,  0.40,  0.40,  0.80,  0.40],
  [250,  0.20,  1.25,  6.40,  0.40,  0.40,  0.80,  0.40],
  [300,  0.20,  1.25,  12.50, 0.40,  0.40,  0.80,  0.80],
  [500,  0.25,  2.50,  12.50, 0.80,  0.80,  1.50,  0.80],
];
// Above 500V: mm per additional volt per column (exact IPC-2221B Table 6-1)
const IPC2221_PER_V_MM = {
  B1: 0.0025,
  B2: 0.005,
  B3: 0.025,
  B4: 0.00305,
  A5: 0.00305,
  A6: 0.00305,
  A7: 0.00305,
};
const COL_INDEX = { B1: 1, B2: 2, B3: 3, B4: 4, A5: 5, A6: 6, A7: 7 };

export const SPACING_CATEGORIES = [
  { id: 'B1', label: 'B1 — Internal Conductors' },
  { id: 'B2', label: 'B2 — External Uncoated (≤ 3050 m)' },
  { id: 'B3', label: 'B3 — External Uncoated (> 3050 m)' },
  { id: 'B4', label: 'B4 — External Permanent Polymer / Solder Mask' },
  { id: 'A5', label: 'A5 — External Conformal Coating (Over Assembly)' },
  { id: 'A6', label: 'A6 — External Component Leads Uncoated' },
  { id: 'A7', label: 'A7 — External Component Leads w/ Conformal Coat' },
];

export function calcMinSpacing(inputs) {
  const voltage = Math.max(0, Number(inputs.voltagePeak ?? 120));
  const standard = inputs.standard || 'IPC-2221B';
  const category = inputs.category || 'B4';
  const altitudeM = Math.max(0, Number(inputs.altitudeM ?? 2000));
  const actualSpacingMils = clampPos(inputs.actualSpacingMils ?? 20, 0.5);

  let minMm = 0.05;
  let effectiveCategory = category;
  let ipc9592Regime = null;
  let ipc9592RegimeNote = '';
  if (standard === 'IPC-9592B') {
    // IPC-9592B Power Conversion Equipment spacing:
    // Linear power-conversion formula (0.6 + 0.005*V mm) applies above 100V; <= 100V uses IPC-9592B / IPC-2221B low-voltage brackets
    if (voltage <= 100) {
      ipc9592Regime = 'low-voltage';
      ipc9592RegimeNote =
        'IPC-9592B Low-Voltage Table (≤ 100 V). Above 100 V switches to linear power-conversion rule (0.6 + 0.005·V mm coated / 1.0 + 0.005·V mm uncoated).';
    } else {
      ipc9592Regime = 'hv-linear';
      ipc9592RegimeNote =
        category === 'B1'
          ? 'IPC-9592B Internal > 100 V linear rule: 0.25 + 0.0025·V mm.'
          : category === 'B4' || category === 'A5' || category === 'A7'
          ? 'IPC-9592B Coated > 100 V linear rule: 0.60 + 0.005·V mm (step transition occurs at 100 V boundary).'
          : 'IPC-9592B Uncoated > 100 V linear rule: 1.00 + 0.005·V mm (step transition occurs at 100 V boundary).';
    }
    if (category === 'B1') {
      minMm = voltage <= 100 ? Math.max(0.10, 0.10 + voltage * 0.0015) : 0.25 + voltage * 0.0025;
    } else if (category === 'B4' || category === 'A5' || category === 'A7') {
      if (voltage <= 30) minMm = 0.13;
      else if (voltage <= 50) minMm = 0.25;
      else if (voltage <= 100) minMm = 0.40;
      else minMm = 0.6 + voltage * 0.005;
    } else {
      if (voltage <= 30) minMm = 0.25;
      else if (voltage <= 100) minMm = 0.60;
      else minMm = 1.0 + voltage * 0.005;
    }
    if (altitudeM > 3050) {
      // Paschen altitude multiplier above 3050m
      const altMult = 1.0 + ((altitudeM - 3050) / 1000) * 0.14;
      minMm *= altMult;
    }
  } else {
    // Exact IPC-2221B Table 6-1 lookup
    effectiveCategory = category === 'B2' && altitudeM > 3050 ? 'B3' : category;
    const idx = COL_INDEX[effectiveCategory] || 4;
    if (voltage <= 500) {
      const row = IPC2221_TABLE_MM.find((r) => voltage <= r[0]) || IPC2221_TABLE_MM[IPC2221_TABLE_MM.length - 1];
      minMm = row[idx];
    } else {
      const base500 = IPC2221_TABLE_MM[IPC2221_TABLE_MM.length - 1][idx];
      minMm = base500 + (voltage - 500) * (IPC2221_PER_V_MM[effectiveCategory] || 0.00305);
    }
    if (altitudeM > 3050 && effectiveCategory !== 'B3' && effectiveCategory !== 'B1') {
      const altMult = 1.0 + ((altitudeM - 3050) / 1000) * 0.12;
      minMm *= altMult;
    }
  }

  const minMils = minMm / MIL_TO_MM;
  const recommendedMils = minMils * 1.25;
  const recommendedMm = minMm * 1.25;
  const eFieldVPerMil = voltage / Math.max(actualSpacingMils, 0.1);
  const eFieldKvPerMm = voltage / Math.max(actualSpacingMils * MIL_TO_MM, 0.001) / 1000;
  const marginPct = ((actualSpacingMils - minMils) / Math.max(minMils, 0.01)) * 100;

  // IPC-2221B / Fab DFM Feature Clearances & CAF (Conductive Anodic Filament) Advisory
  const featureClearances = {
    routedBoardEdgeMils: Math.max(10.0, minMils),
    vScoreEdgeMils: Math.max(20.0, minMils * 1.25),
    innerPlaneEdgePullbackMils: Math.max(15.0, minMils),
    drillToCopperMils: Math.max(8.0, minMils),
    cafRecommendedHoleWallMils: voltage >= 50 ? Math.max(15.0, minMils) : 10.0,
  };
  const cafRisk =
    voltage >= 50 && (actualSpacingMils < 15.0 || (effectiveCategory === 'B1' && eFieldVPerMil > 15.0));
  const cafNote = cafRisk
    ? `CAF Advisory (${voltage}V DC/Peak, ${eFieldVPerMil.toFixed(1)} V/mil): Specify CAF-resistant laminate (IPC-4101/126–129), keep hole-to-hole wall ≥ ${featureClearances.cafRecommendedHoleWallMils.toFixed(0)} mil, and avoid inline bias along glass warp/fill.`
    : `Low CAF risk at ${voltage}V / ${actualSpacingMils.toFixed(1)} mil spacing.`;

  const altNote = effectiveCategory !== category ? ` [${category}→${effectiveCategory} >3050m]` : '';
  let status = 'ok';
  let statusText = `Compliant (+${marginPct.toFixed(0)}% Margin)${altNote}`;
  if (actualSpacingMils < minMils) {
    status = 'critical';
    statusText = `Breakdown Risk! Need ≥ ${minMils.toFixed(1)} mils${altNote}`;
  } else if (actualSpacingMils < recommendedMils) {
    status = 'warn';
    statusText = `Tight Safety Margin (< 25%)${altNote}`;
  }

  return {
    voltage,
    standard,
    category,
    effectiveCategory,
    ipc9592Regime,
    ipc9592RegimeNote,
    altitudeM,
    actualSpacingMils,
    actualSpacingMm: actualSpacingMils * MIL_TO_MM,
    minMils,
    minMm,
    recommendedMils,
    recommendedMm,
    eFieldVPerMil,
    eFieldKvPerMm,
    marginPct,
    featureClearances,
    cafRisk,
    cafNote,
    status,
    statusText,
  };
}
