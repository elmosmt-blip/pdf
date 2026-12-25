import {
  C_LIGHT,
  CU_ALPHA,
  CU_K_THERMAL,
  CU_MELTING_TEMP_C,
  CU_RHO_20,
  EPS0,
  MIL_TO_M,
  MIL_TO_MM,
  MU0,
  SUBSTRATE_PRESETS,
  capToFarads,
  clampPos,
  freqToHz,
  getBasePlusPlatingMils,
  getPi,
  getTotalCopperMils,
  indToHenries,
} from '../units.js';

// ============================================================================
// 11. PDN Calculator (Target Z, Plane Capacitance, Xc, Multi-Decade |Z|(f))
// ============================================================================
export function calcPdn(inputs, globalOpts, programOpts) {
  const pi = getPi(programOpts);
  const voltageRail = clampPos(inputs.voltageRail ?? 5.0, 0.1);
  const maxRipplePct = clampPos(inputs.maxRipplePct ?? 5.0, 0.1);
  const maxCurrentAmps = clampPos(inputs.maxCurrentAmps ?? 2.0, 0.001);
  const transientPct = clampPos(inputs.transientPct ?? 50.0, 1.0);

  const planeAreaSqIn = clampPos(inputs.planeAreaSqIn ?? 5.0, 0.05);
  const planeDistanceMils = clampPos(inputs.planeDistanceMils ?? 2.0, 0.2);
  const freqMHz = clampPos(inputs.freqMHz ?? 1.0, 0.0001);
  const isDc = Boolean(inputs.isDc);

  const bulkCapCount = Math.max(1, Math.round(Number(inputs.bulkCapCount ?? 4)));
  const mlccCapCount = Math.max(2, Math.round(Number(inputs.mlccCapCount ?? 12)));
  const er = clampPos(globalOpts?.er ?? 4.6, 1.0);

  // Target PDN Impedance: Z_target = (V * ripple%) / (I_max * transient%)
  const vRipple = voltageRail * (maxRipplePct / 100.0);
  const iTransient = maxCurrentAmps * (transientPct / 100.0);
  const targetImpedanceOhms = vRipple / iTransient;

  // Saturn PCB V8.48 exact parallel-plate plane capacitance:
  // C_plane [pF] = 0.225 * Er * Area[Sq.In] / d[Inches]  (gives exact 2587.50 pF at Er=4.6, A=5, d=2 mils)
  const totalPlaneCapPf = (0.225 * er * planeAreaSqIn) / (planeDistanceMils / 1000.0);
  const totalPlaneCapF = totalPlaneCapPf * 1e-12;

  const freqHz = freqMHz * 1e6;
  const capacitiveReactanceOhms = isDc ? Infinity : 1.0 / (2.0 * pi * freqHz * totalPlaneCapF);

  // Plane spreading inductance L_plane ~ mu0 * d (approx 32 pH per mil spacing, scaled by aspect)
  const planeIndH = MU0 * (planeDistanceMils * MIL_TO_M) * 2.5;
  const planeSideM = Math.sqrt(planeAreaSqIn * 0.0254 * 0.0254);
  const fCavity1 = C_LIGHT / (2 * planeSideM * Math.sqrt(er)); // First cavity mode

  // Complex impedance helper: parallel combination of R + j*(wL - 1/(wC)) branches
  const branchAdmittance = (w, R, L, C, count = 1) => {
    const x = w * L - (C > 0 ? 1.0 / (w * C) : 0);
    const denom = R * R + x * x;
    return { g: (count * R) / denom, b: (-count * x) / denom };
  };
  const parallelMag = (branches) => {
    let g = 0;
    let b = 0;
    for (const br of branches) {
      g += br.g;
      b += br.b;
    }
    const yMag = Math.hypot(g, b);
    return yMag > 1e-12 ? 1.0 / yMag : 1e6;
  };

  // Generate 55 log-spaced points from 100 kHz to 1 GHz matching Screenshot 7 plot
  const numPts = 55;
  const logMin = 5; // 100 kHz
  const logMax = 9; // 1 GHz
  const curveData = [];
  let maxOptZ = 0;
  let worstFreqMHz = 1;

  for (let i = 0; i < numPts; i++) {
    const exp = logMin + (i / (numPts - 1)) * (logMax - logMin);
    const f = 10 ** exp;
    const w = 2 * Math.PI * f;

    // Bare planes: plane capacitance + spreading inductance + cavity resonance ripple above fCavity1
    const planeR = 0.015;
    const yPlane = branchAdmittance(w, planeR, planeIndH * 8, totalPlaneCapF, 1);
    let zBare = parallelMag([yPlane]);
    // Realistic modal peaks above first cavity resonance
    if (f > fCavity1 * 0.4) {
      const modalFactor = 1 + 0.45 * Math.sin((f / fCavity1) * Math.PI * 2) ** 2;
      zBare *= modalFactor;
    }
    // Add VRM feed inductance for bare plane reference (15 nH)
    const zBareWithVrm = Math.max(0.002, Math.min(25, zBare + (w * 2.2e-9) / (1 + (f / 4e8) ** 2) * 0.35));

    // VRM model (~15 mOhm + 40 nH)
    const yVrm = branchAdmittance(w, 0.018, 35e-9, 0, 1);
    // Bulk electrolytic/tantalum bank (22 uF each, ESR 45 mOhm, ESL 2.2 nH)
    const yBulk = branchAdmittance(w, 0.045, 2.2e-9, 22e-6, bulkCapCount);
    const yPlaneHigh = branchAdmittance(w, 0.012, planeIndH * 4, totalPlaneCapF, 1);

    const zBulkOnly = Math.max(0.001, Math.min(25, parallelMag([yVrm, yBulk, yPlaneHigh])));

    // Optimized decoupling: Bulk + Mid MLCC (1uF, 15mOhm, 0.55nH) + High MLCC (0.1uF, 12mOhm, 0.35nH) + RF MLCC (10nF, 10mOhm, 0.22nH)
    const midN = Math.max(2, Math.round(mlccCapCount * 0.4));
    const hiN = Math.max(2, Math.round(mlccCapCount * 0.35));
    const rfN = Math.max(2, Math.round(mlccCapCount * 0.25));
    const yMid = branchAdmittance(w, 0.018, 0.55e-9, 1e-6, midN);
    const yHi = branchAdmittance(w, 0.015, 0.35e-9, 0.1e-6, hiN);
    const yRf = branchAdmittance(w, 0.012, 0.22e-9, 0.01e-6, rfN);
    const zOptimized = Math.max(
      0.001,
      Math.min(25, parallelMag([yVrm, yBulk, yMid, yHi, yRf, yPlaneHigh]))
    );

    if (f <= 200e6 && zOptimized > maxOptZ) {
      maxOptZ = zOptimized;
      worstFreqMHz = f / 1e6;
    }

    curveData.push({
      freqHz: f,
      logFreq: exp,
      label:
        f >= 1e9 ? '1G' : f >= 1e6 ? `${+(f / 1e6).toPrecision(2)}M` : `${Math.round(f / 1e3)}k`,
      barePlanes: Number(zBareWithVrm.toFixed(5)),
      bulkOnly: Number(zBulkOnly.toFixed(5)),
      optimized: Number(zOptimized.toFixed(5)),
      zTarget: Number(targetImpedanceOhms.toFixed(5)),
    });
  }

  let status = 'ok';
  let statusText = `Optimized PDN < Z_target (${targetImpedanceOhms.toFixed(3)}Ω) to 200 MHz`;
  if (maxOptZ > targetImpedanceOhms * 1.15) {
    status = 'critical';
    statusText = `PDN Exceeds Z_target @ ${worstFreqMHz.toFixed(1)} MHz — Add MLCCs!`;
  } else if (maxOptZ > targetImpedanceOhms * 0.85) {
    status = 'warn';
    statusText = `Tight PDN Margin @ ${worstFreqMHz.toFixed(1)} MHz`;
  }

  return {
    voltageRail,
    maxRipplePct,
    maxCurrentAmps,
    transientPct,
    vRipple,
    iTransient,
    targetImpedanceOhms,
    planeAreaSqIn,
    planeDistanceMils,
    freqMHz,
    isDc,
    totalPlaneCapPf,
    capacitiveReactanceOhms,
    planeIndPh: planeIndH * 1e12,
    firstCavityResMHz: fCavity1 / 1e6,
    bulkCapCount,
    mlccCapCount,
    maxOptZ,
    curveData,
    status,
    statusText,
  };
}

// ============================================================================
// 12. Fusing Current (Onderdonk's Equation + Trapezoidal Etch Factor)
// ============================================================================
export function calcFusingCurrent(inputs, globalOpts) {
  const W = clampPos(inputs.widthMils ?? 10, 0.5);
  const timeSec = clampPos(inputs.timeSeconds ?? 1.0, 0.001);
  const etchFactor = clampPos(inputs.etchFactor ?? 2.0, 0.5);
  const multiplier = clampPos(inputs.multiplier ?? 1.0, 0.1);
  const testCurrentAmps = Math.max(0, Number(inputs.testCurrentAmps ?? 2.0));

  const Ta = Number(globalOpts?.ambientTempC ?? 22);
  const Tm = CU_MELTING_TEMP_C; // 1084.62°C
  // Matches Screenshot 4: Base Copper (0.5oz = 0.7) + Plating (1oz = 1.4) = 2.10 mils
  const totalCopperMils = getBasePlusPlatingMils(globalOpts);

  // Trapezoidal etched cross-section: W_top = W - 2*(T / etchFactor) -> A = W*T - T^2 / etchFactor
  const topWidthMils = Math.max(0.2, W - (2.0 * totalCopperMils) / etchFactor);
  const crossSectionSqMils = ((W + topWidthMils) / 2.0) * totalCopperMils;

  // Cross-section in circular mils: A_cmil = A_sqmil * (4 / pi)
  const crossSectionCircularMils = crossSectionSqMils * (4.0 / Math.PI);

  // Onderdonk's Equation: I = M * A_cmil * sqrt( log10(1 + (Tm - Ta)/(234 + Ta)) / (33 * s) )
  const logTerm = Math.log10(1.0 + (Tm - Ta) / (234.0 + Ta));
  const fusingCurrentAmps =
    multiplier * crossSectionCircularMils * Math.sqrt(logTerm / (33.0 * timeSec));

  // Time to fuse at testCurrentAmps (inverse Onderdonk)
  const timeToFuseSec =
    testCurrentAmps > 0.01
      ? logTerm / (33.0 * (testCurrentAmps / (multiplier * crossSectionCircularMils)) ** 2)
      : Infinity;

  const stressRatio = testCurrentAmps / Math.max(fusingCurrentAmps, 1e-6);
  const estimatedTempC = Math.min(Tm, Ta + (Tm - Ta) * Math.min(1.0, stressRatio * stressRatio));

  let status = 'ok';
  let statusText = `I_fuse = ${fusingCurrentAmps.toFixed(2)} A (Test ${stressRatio < 0.7 ? 'Safe' : 'Warm'})`;
  if (stressRatio >= 1.0) {
    status = 'critical';
    statusText = `TRACE FUSED / MELTED! (${testCurrentAmps.toFixed(2)}A ≥ ${fusingCurrentAmps.toFixed(2)}A)`;
  } else if (stressRatio >= 0.75 || timeSec > 5) {
    status = 'warn';
    statusText =
      timeSec > 5
        ? 'Note: Onderdonk not intended for > 5 seconds'
        : `Near Fusing Threshold (${(stressRatio * 100).toFixed(0)}%)`;
  }

  return {
    widthMils: W,
    topWidthMils,
    totalCopperMils,
    etchFactor,
    timeSeconds: timeSec,
    multiplier,
    meltingTempC: Tm,
    ambientTempC: Ta,
    crossSectionSqMils,
    crossSectionMm2: crossSectionSqMils * MIL_TO_MM * MIL_TO_MM,
    crossSectionCircularMils,
    fusingCurrentAmps,
    testCurrentAmps,
    timeToFuseSec,
    stressRatio,
    estimatedTempC,
    status,
    statusText,
  };
}

// ============================================================================
// 13. Thermal Management (Convection, Radiation, Via Array, Tj/Tc/Tb)
// ============================================================================
export function calcThermal(inputs, globalOpts) {
  const powerW = clampPos(inputs.powerWatts ?? 3.0, 0.01);
  const sourceAreaMm2 = clampPos(inputs.sourceAreaMm2 ?? 36, 1);
  const boardAreaSqIn = clampPos(inputs.boardAreaSqIn ?? 9.0, 0.25);
  const boardThickMils = clampPos(inputs.boardThicknessMils ?? 62, 10);
  const viaCount = Math.max(0, Math.round(Number(inputs.thermalViaCount ?? 16)));
  const viaDrillMils = clampPos(inputs.viaDrillMils ?? 12, 4);
  const viaPlatingMils = clampPos(inputs.viaPlatingMils ?? 1.0, 0.2);
  const coolingMode = inputs.coolingMode || 'Natural Convection';
  const airflowMs = clampPos(inputs.airflowMs ?? 2.0, 0.1);
  const rJcCW = Math.max(0, Number(inputs.rJcCW ?? 3.5));
  const rTimCW = Math.max(0, Number(inputs.rTimCW ?? 0.6));
  const emissivity = Math.min(1, Math.max(0.05, Number(inputs.emissivity ?? 0.85)));
  const maxTjC = clampPos(inputs.maxTjC ?? 125, 50);

  const Ta = Number(globalOpts?.ambientTempC ?? 22);
  const Tg = Number(globalOpts?.tg ?? 130);
  const cuThickMils = getTotalCopperMils(globalOpts);
  const subPreset = SUBSTRATE_PRESETS.find((s) => s.id === globalOpts?.substrateId);
  const kSub = subPreset?.kThermal ?? 0.30; // W/(m*K) — FR-4: 0.30, RO4003C: 0.71, Alumina: 24.0

  const boardAreaM2 = boardAreaSqIn * 0.0254 * 0.0254;
  const sourceAreaM2 = sourceAreaMm2 * 1e-6;
  const charLenM = Math.sqrt(boardAreaM2);

  // Through-board thermal resistance: parallel combination of substrate under pad + thermal via array
  const hBoardM = boardThickMils * MIL_TO_M;
  const rSubCW = hBoardM / (kSub * sourceAreaM2);

  let rViaSingleCW = Infinity;
  let rViaArrayCW = Infinity;
  if (viaCount > 0) {
    const viaAreaM2 = Math.PI * (viaPlatingMils * MIL_TO_M) * ((viaDrillMils + viaPlatingMils) * MIL_TO_M);
    rViaSingleCW = hBoardM / (CU_K_THERMAL * viaAreaM2);
    rViaArrayCW = rViaSingleCW / viaCount;
  }
  const rThroughBoardCW =
    viaCount > 0 ? 1.0 / (1.0 / rSubCW + 1.0 / rViaArrayCW) : rSubCW;

  // 2D radial copper spreading resistance from source pad into copper plane: ln(R_board/R_pad) / (2*pi*k*t)
  const radRatio = Math.max(1.4, Math.sqrt(boardAreaM2 / Math.max(sourceAreaM2, 1e-6)));
  const rSpreadingCW =
    Math.log(radRatio) / (2.0 * Math.PI * CU_K_THERMAL * (cuThickMils * MIL_TO_M) * 2.2);

  // Effective copper spreading area factor on board surfaces
  const copperSpreadingEff = Math.min(0.95, 0.42 + 0.14 * Math.log(1 + cuThickMils));
  const topAreaM2 = Math.max(boardAreaM2 * copperSpreadingEff, 1e-4);
  const botAreaM2 = Math.max(0.85 * boardAreaM2 * copperSpreadingEff, 1e-4);

  // Self-consistent iterative solver for convection + Stefan-Boltzmann radiation (3 passes)
  const sigma = 5.670374e-8;
  let dTBoardEst = Math.min(90, Math.max(5, powerW * 12));
  let hConv = 8;
  let hRad = 5;
  let hTotal = 13;
  let rTopAmbCW = 20;
  let rBotAmbCW = 24;
  let rBoardAmbCW = 11;
  let rBoardNetCW = 15;

  for (let iter = 0; iter < 3; iter++) {
    if (coolingMode === 'Forced Air') {
      hConv = 10.45 - airflowMs + 10.0 * Math.sqrt(airflowMs);
      hConv = Math.max(12, hConv * (0.1 / Math.max(charLenM, 0.03)) ** 0.2);
    } else if (coolingMode === 'Heatsink') {
      hConv = 45.0 + 12.0 * Math.sqrt(airflowMs);
    } else {
      hConv = 1.42 * (Math.max(1, dTBoardEst) / Math.max(charLenM, 0.02)) ** 0.25;
    }

    const tAvgK = Ta + 273.15 + dTBoardEst * 0.5;
    hRad = 4.0 * emissivity * sigma * tAvgK ** 3;
    hTotal = hConv + hRad;

    const topScale = coolingMode === 'Heatsink' ? 0.50 : 1.0;
    rTopAmbCW = topScale / (hTotal * topAreaM2);
    rBotAmbCW = 1.0 / (hTotal * botAreaM2);
    rBoardAmbCW = 1.0 / (1.0 / rTopAmbCW + 1.0 / rBotAmbCW);

    // True dual-sided parallel thermal network:
    // Top path: pad -> top copper spreading -> top convection/radiation
    // Bottom path: pad -> through-board (substrate || thermal vias) -> bottom spreading -> bottom convection/radiation
    const rTopBranch = rSpreadingCW + rTopAmbCW;
    const rBotBranch = rThroughBoardCW + rSpreadingCW + rBotAmbCW;
    rBoardNetCW = 1.0 / (1.0 / rTopBranch + 1.0 / rBotBranch);

    const nextDt = Math.min(180, Math.max(1, powerW * rBoardAmbCW));
    dTBoardEst = 0.5 * dTBoardEst + 0.5 * nextDt;
  }

  const rCaEffectiveCW = rTimCW + rBoardNetCW;
  const rJaTotalCW = rJcCW + rCaEffectiveCW;

  const boardTempC = Ta + powerW * Math.min(rBoardAmbCW, rBoardNetCW * 0.85);
  const copperTempC = Ta + powerW * rCaEffectiveCW;
  const junctionTempC = Ta + powerW * rJaTotalCW;
  const tempRiseTotalC = junctionTempC - Ta;

  let status = 'ok';
  let statusText = `Tj=${junctionTempC.toFixed(1)}°C | Tb=${boardTempC.toFixed(1)}°C`;
  if (junctionTempC > maxTjC || boardTempC > Tg) {
    status = 'critical';
    statusText =
      junctionTempC > maxTjC
        ? `OVERTEMP! Tj=${junctionTempC.toFixed(1)}°C > ${maxTjC}°C`
        : `Board Exceeds Tg (${boardTempC.toFixed(1)}°C > ${Tg}°C)`;
  } else if (junctionTempC > maxTjC * 0.85 || boardTempC > Tg * 0.85) {
    status = 'warn';
    statusText = `Elevated Thermal Stress (Tj=${junctionTempC.toFixed(1)}°C)`;
  }

  return {
    powerW,
    sourceAreaMm2,
    boardAreaSqIn,
    viaCount,
    coolingMode,
    airflowMs,
    hConv,
    hRad,
    hTotal,
    rViaSingleCW,
    rViaArrayCW,
    rThroughBoardCW,
    rSpreadingCW,
    rBoardAmbCW,
    rCaEffectiveCW,
    rJaTotalCW,
    boardTempC,
    copperTempC,
    junctionTempC,
    tempRiseTotalC,
    maxTjC,
    status,
    statusText,
  };
}

// ============================================================================
// 14. Embedded Resistors (IPC-2316: Additive, Subtractive NiCr, Annular)
// ============================================================================
export function calcEmbeddedResistors(inputs) {
  const processType = inputs.processType || 'Additive screened process';
  const sheetRes = clampPos(inputs.sheetResistance ?? 25, 0.01); // Ohms/Sq
  const L = clampPos(inputs.lengthMils ?? 100, 1);
  const W = clampPos(inputs.widthMils ?? 50, 1);
  const outerDiamMils = clampPos(inputs.outerDiamMils ?? 100, 10);
  const innerDiamMils = Math.min(outerDiamMils - 4, clampPos(inputs.innerDiamMils ?? 40, 4));
  const powerDensityWPerSqIn = clampPos(inputs.powerDensityWPerSqIn ?? 15, 0.1);

  let areaSqMils;
  let squares;
  let ohms;

  if (processType === 'Embedded Annular Resistor') {
    // IPC-2316 Embedded Annular Ring Resistor (radial current between inner & outer rings)
    areaSqMils = (Math.PI / 4.0) * (outerDiamMils ** 2 - innerDiamMils ** 2);
    squares = Math.log(outerDiamMils / innerDiamMils) / (2.0 * Math.PI);
    ohms = sheetRes * squares;
  } else {
    // Additive screened process or Subtractive copper nickel (NiCr / OhmegaPly / TCR)
    areaSqMils = L * W;
    squares = L / W;
    ohms = sheetRes * squares;
  }

  const areaSqIn = areaSqMils / 1e6;
  const areaMm2 = areaSqMils * MIL_TO_MM * MIL_TO_MM;
  const maxPowerW = areaSqIn * powerDensityWPerSqIn;
  const aspectRatio = processType === 'Embedded Annular Resistor' ? outerDiamMils / innerDiamMils : L / W;

  let status = 'ok';
  let statusText = `${ohms.toFixed(2)} Ω | ${squares.toFixed(2)} sq | P_max=${(maxPowerW * 1000).toFixed(1)} mW`;
  if (aspectRatio > 10 || aspectRatio < 0.1) {
    status = 'warn';
    statusText = `Extreme Aspect Ratio (${aspectRatio.toFixed(2)}) — Tolerance Risk`;
  }

  return {
    processType,
    sheetRes,
    lengthMils: L,
    widthMils: W,
    outerDiamMils,
    innerDiamMils,
    areaSqMils,
    areaMm2,
    areaSqIn,
    squares,
    ohms,
    maxPowerW,
    aspectRatio,
    status,
    statusText,
  };
}

// ============================================================================
// 15. Planar Inductors (Modified Wheeler Spiral & Meander — Mohan et al.)
// ============================================================================
const WHEELER_COEFFS = {
  'Square Spiral': { k1: 2.34, k2: 2.75, sides: 4 },
  'Hexagonal Spiral': { k1: 2.33, k2: 3.82, sides: 6 },
  'Octagonal Spiral': { k1: 2.25, k2: 3.55, sides: 8 },
  'Circular Spiral': { k1: 2.21, k2: 3.46, sides: 32 },
  'Meander Line': { k1: 2.0, k2: 3.0, sides: 2 },
};

export function calcPlanarInductors(inputs, globalOpts, programOpts) {
  const pi = getPi(programOpts);
  const geometry = inputs.geometry || 'Square Spiral';
  const N = Math.max(1, Math.min(30, Number(inputs.turns ?? 5)));
  const W = clampPos(inputs.traceWidthMils ?? 10, 2);
  const S = clampPos(inputs.traceSpacingMils ?? 10, 2);
  const requestedDout = clampPos(inputs.outerDiamMils ?? 400, 40);
  const minRequiredDout = 2 * N * (W + S) + 20;
  const geomClamped = geometry !== 'Meander Line' && requestedDout < minRequiredDout;
  const Dout = geometry === 'Meander Line' ? requestedDout : Math.max(minRequiredDout, requestedDout);
  const freqMHz = clampPos(inputs.freqMHz ?? 100, 0.1);
  const er = clampPos(globalOpts?.er ?? 4.6, 1.0);
  const T = clampPos(getTotalCopperMils(globalOpts), 0.35);

  const Din = Math.max(10, Dout - 2 * N * (W + S) + 2 * S);
  const Davg = 0.5 * (Dout + Din);
  const fillRatio = (Dout - Din) / (Dout + Din);

  const DavgM = Davg * MIL_TO_M;
  const W_m = W * MIL_TO_M;
  const S_m = S * MIL_TO_M;
  const T_m = T * MIL_TO_M;

  let L_H;
  let totalLenM;

  if (geometry === 'Meander Line') {
    // Meander PCB inductor (total length minus adjacent antiparallel mutual reduction)
    const segLenM = Dout * MIL_TO_M;
    const pitchM = (W + S) * MIL_TO_M;
    totalLenM = N * segLenM + (N - 1) * pitchM;
    const lSelf =
      2e-7 *
      totalLenM *
      (Math.log((2 * segLenM) / Math.max(W_m + T_m, 1e-6)) + 0.5 + (0.2235 * (W_m + T_m)) / segLenM);
    // Mutual subtraction between opposing adjacent legs
    const mutualFactor = Math.max(0.25, 1.0 - 0.55 * Math.exp(-S / Math.max(W, 1)));
    L_H = lSelf * mutualFactor;
  } else {
    // Modified Wheeler equation (Mohan, Hershenson, Boyd, Lee — IEEE JSSC 1999)
    const { k1, k2, sides } = WHEELER_COEFFS[geometry] || WHEELER_COEFFS['Square Spiral'];
    L_H = (k1 * MU0 * N * N * DavgM) / (1.0 + k2 * fillRatio);
    const perimFactor = sides >= 32 ? Math.PI : sides * Math.tan(Math.PI / sides);
    totalLenM = N * DavgM * perimFactor;
  }

  const inductanceNh = L_H * 1e9;
  const inductanceUh = L_H * 1e6;

  // DC & AC Resistance with physically accurate DC-to-HF perimeter skin effect
  const fHz = freqMHz * 1e6;
  const areaM2 = W_m * T_m;
  const rDcOhms = (CU_RHO_20 * totalLenM) / areaM2;
  const skinDepthM = Math.sqrt(CU_RHO_20 / (Math.PI * fHz * MU0));
  const perimM = 2 * (W_m + T_m);
  const rHfOhms = (CU_RHO_20 * totalLenM) / Math.max(perimM * skinDepthM, 1e-18);
  const rAcOhms = Math.hypot(rDcOhms, rHfOhms);

  // Parasitic inter-turn + substrate capacitance estimate -> SRF
  const cInterTurnF = EPS0 * ((er + 1) / 2) * (T_m / Math.max(S_m, 1e-6)) * totalLenM * 1.4;
  const cSubF = EPS0 * er * (W_m * totalLenM) / (62 * MIL_TO_M) * 0.35;
  const parasiticCapPf = Math.max(0.05, (cInterTurnF + cSubF) * 1e12);

  const srfMHz = 1.0 / (2.0 * pi * Math.sqrt(L_H * parasiticCapPf * 1e-12)) / 1e6;
  const xlOhms = 2.0 * pi * fHz * L_H;
  // Effective Q degrades near SRF: Q_eff = (wL/R) * (1 - (f/SRF)^2)
  const srfFactor = Math.max(0, 1.0 - (freqMHz / srfMHz) ** 2);
  const qFactor = (xlOhms / Math.max(rAcOhms, 1e-6)) * srfFactor;

  let status = 'ok';
  let statusText = `L=${inductanceNh.toFixed(1)} nH | Q=${qFactor.toFixed(1)} | SRF=${srfMHz.toFixed(0)} MHz`;
  if (freqMHz >= srfMHz * 0.9) {
    status = 'critical';
    statusText = `Above/At SRF (${srfMHz.toFixed(1)} MHz) — Capacitive!`;
  } else if (geomClamped) {
    status = 'warn';
    statusText = `Turns exceed D_out (expanded to ${Dout.toFixed(0)} mils)`;
  } else if (freqMHz >= srfMHz * 0.65 || qFactor < 10) {
    status = 'warn';
    statusText = `Approaching SRF or Low Q (${qFactor.toFixed(1)})`;
  }

  return {
    geometry,
    turns: N,
    traceWidthMils: W,
    traceSpacingMils: S,
    outerDiamMils: Dout,
    innerDiamMils: Din,
    avgDiamMils: Davg,
    fillRatio,
    geomClamped,
    totalLengthMm: totalLenM * 1000,
    totalLengthIn: totalLenM / 0.0254,
    inductanceNh,
    inductanceUh,
    rDcOhms,
    rAcOhms,
    xlOhms,
    qFactor,
    parasiticCapPf,
    srfMHz,
    freqMHz,
    status,
    statusText,
  };
}

// ============================================================================
// 16. PPM-XTAL Calculator (Crystal Drift, Timing Error, Load Capacitors)
// ============================================================================
export function calcPpmXtal(inputs) {
  const nominalFreq = clampPos(inputs.nominalFreq ?? 16, 0.0001);
  const freqUnit = inputs.freqUnit || 'MHz';
  const ppmTolerance = Math.max(0, Number(inputs.ppmTolerance ?? 20));
  const tempDriftPpm = Math.max(0, Number(inputs.tempDriftPpm ?? 15));
  const agingPpmYr = Math.max(0, Number(inputs.agingPpmYr ?? 3));
  const years = Math.max(0, Number(inputs.years ?? 5));
  const loadCapPf = clampPos(inputs.loadCapPf ?? 18, 2);
  const strayCapPf = Math.max(0, Number(inputs.strayCapPf ?? 3));

  const nominalHz = freqToHz(nominalFreq, freqUnit);
  const totalPpm = ppmTolerance + tempDriftPpm + agingPpmYr * years;

  const deltaFreqTolHz = (nominalHz * ppmTolerance) / 1e6;
  const deltaFreqTotalHz = (nominalHz * totalPpm) / 1e6;
  const minFreqHz = nominalHz - deltaFreqTotalHz;
  const maxFreqHz = nominalHz + deltaFreqTotalHz;
  const peakToPeakHz = 2 * deltaFreqTotalHz;

  // Clock timing drift
  const driftSecPerDay = (totalPpm / 1e6) * 86400;
  const driftSecPerMonth = driftSecPerDay * 30.4375;
  const driftSecPerYear = driftSecPerDay * 365.25;
  const driftNsPerMs = (totalPpm / 1e6) * 1e6; // ns per second = ppm * 1000 -> ns per ms = ppm

  const periodNs = 1e9 / nominalHz;
  const periodDeltaPs = periodNs * 1000 * (totalPpm / 1e6);

  // Required external crystal load capacitors: C1 = C2 = 2 * (CL - Cstray)
  const requiredLoadCapPf = Math.max(0, 2 * (loadCapPf - strayCapPf));

  let status = 'ok';
  let statusText = `±${totalPpm.toFixed(1)} ppm (±${deltaFreqTotalHz.toFixed(1)} Hz)`;
  if (totalPpm > 100) {
    status = 'critical';
    statusText = `High Total Drift (±${totalPpm.toFixed(0)} ppm) — Fails USB/CAN/Ethernet`;
  } else if (totalPpm > 50) {
    status = 'warn';
    statusText = `Moderate Drift (±${totalPpm.toFixed(0)} ppm > ±50 ppm Ethernet Spec)`;
  }

  return {
    nominalFreq,
    freqUnit,
    nominalHz,
    ppmTolerance,
    tempDriftPpm,
    agingPpmYr,
    years,
    totalPpm,
    deltaFreqTolHz,
    deltaFreqTotalHz,
    minFreqHz,
    maxFreqHz,
    peakToPeakHz,
    driftSecPerDay,
    driftSecPerMonth,
    driftSecPerYear,
    driftNsPerMs,
    periodNs,
    periodDeltaPs,
    loadCapPf,
    strayCapPf,
    requiredLoadCapPf,
    status,
    statusText,
  };
}

// ============================================================================
// 17. XL-XC Reactance (Xc, Xl, Resonance f0, Crossover Sweep)
// ============================================================================
export function calcXlXc(inputs, globalOpts, programOpts) {
  const pi = getPi(programOpts);
  const freqVal = clampPos(inputs.freqVal ?? 1, 1e-9);
  const freqUnit = inputs.freqUnit || 'MHz';
  const capVal = clampPos(inputs.capVal ?? 1, 1e-9);
  const capUnit = inputs.capUnit || 'uF';
  const indVal = clampPos(inputs.indVal ?? 1, 1e-9);
  const indUnit = inputs.indUnit || 'mH';

  const fHz = freqToHz(freqVal, freqUnit);
  const cF = capToFarads(capVal, capUnit);
  const lH = indToHenries(indVal, indUnit);

  // Exact Saturn PCB V8.48 formulas (with PI_SATURN = 3.14159):
  // Xc = 1 / (2*pi*f*C) -> 0.1592 Ohms
  // Xl = 2*pi*f*L       -> 6283.1800 Ohms
  // f0 = 1 / (2*pi*sqrt(L*C)) -> 5032.9255 Hz
  const xcOhms = 1.0 / (2.0 * pi * fHz * cF);
  const xlOhms = 2.0 * pi * fHz * lH;
  const resonantFreqHz = 1.0 / (2.0 * pi * Math.sqrt(lH * cF));

  const netReactanceOhms = xlOhms - xcOhms;
  const seriesImpedanceOhms = Math.abs(netReactanceOhms);
  const charImpedanceLC = Math.sqrt(lH / cF);
  const dominantMode =
    Math.abs(xlOhms - xcOhms) / Math.max(xlOhms, xcOhms) < 0.05
      ? 'Resonant'
      : xlOhms > xcOhms
      ? 'Inductive'
      : 'Capacitive';

  // Sweep around resonant frequency (±2 decades) for live Recharts Xl vs Xc plot
  const logF0 = Math.log10(Math.max(resonantFreqHz, 1));
  const reactanceCurve = [];
  for (let i = 0; i < 41; i++) {
    const exp = logF0 - 2.0 + (i / 40) * 4.0;
    const f = 10 ** exp;
    reactanceCurve.push({
      freqHz: f,
      label:
        f >= 1e9
          ? `${(f / 1e9).toFixed(1)}G`
          : f >= 1e6
          ? `${(f / 1e6).toFixed(1)}M`
          : f >= 1e3
          ? `${(f / 1e3).toFixed(1)}k`
          : `${f.toFixed(0)}`,
      xl: Number((2 * pi * f * lH).toFixed(4)),
      xc: Number((1 / (2 * pi * f * cF)).toFixed(4)),
    });
  }

  let status = 'ok';
  let statusText = `${dominantMode} | f₀ = ${resonantFreqHz >= 1e6 ? `${(resonantFreqHz / 1e6).toFixed(3)} MHz` : `${resonantFreqHz.toFixed(2)} Hz`}`;
  if (dominantMode === 'Resonant') {
    status = 'warn';
    statusText = `AT LC RESONANCE (f ≈ f₀ = ${resonantFreqHz.toFixed(1)} Hz)!`;
  }

  return {
    freqVal,
    freqUnit,
    capVal,
    capUnit,
    indVal,
    indUnit,
    fHz,
    cF,
    lH,
    xcOhms,
    xlOhms,
    resonantFreqHz,
    netReactanceOhms,
    seriesImpedanceOhms,
    charImpedanceLC,
    dominantMode,
    reactanceCurve,
    status,
    statusText,
  };
}
