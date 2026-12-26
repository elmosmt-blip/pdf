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
  const subPreset = SUBSTRATE_PRESETS.find((s) => s.id === globalOpts?.substrateId);
  const df = Math.max(0.0005, Number(globalOpts?.df ?? subPreset?.df ?? 0.02));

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
  const fCavity1 = C_LIGHT / (2 * planeSideM * Math.sqrt(er)); // First cavity mode (TM10 / TM01)
  const cavityQ = Math.min(25, Math.max(2, 1 / (2 * df + 0.04)));

  // Realistic PCB mounting + pad + via loop inductance per capacitor bank (Altium / Cadence PDN benchmarks)
  const mountIndBulkH = 0.80e-9; // Tantalum / polymer bulk pad + vias
  const mountIndMidH = 0.55e-9;  // 0603 MLCC + via pair
  const mountIndHiH = 0.45e-9;   // 0402 MLCC + tight via pair
  const mountIndRfH = 0.35e-9;   // 0201 / low-ESL MLCC + via-in-pad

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

    // Bare planes: plane capacitance + spreading inductance + dielectric-damped TM cavity modes above fCavity1
    const planeR = 0.015 + df * 0.15;
    const yPlane = branchAdmittance(w, planeR, planeIndH * 8, totalPlaneCapF, 1);
    let zBare = parallelMag([yPlane]);
    if (f > fCavity1 * 0.45) {
      // Resonant standing-wave peaks at f_mn = fCavity1 * sqrt(m^2 + n^2), damped by substrate tan(delta)
      const modalLorentz =
        1 / Math.hypot(1 - (f / fCavity1) ** 2, 1 / cavityQ) +
        0.55 / Math.hypot(1 - (f / (fCavity1 * Math.SQRT2)) ** 2, 1 / cavityQ);
      zBare *= Math.min(3.5, 1 + 0.18 * modalLorentz);
    }
    // Add VRM feed inductance for bare plane reference
    const zBareWithVrm = Math.max(0.002, Math.min(25, zBare + (w * 2.2e-9) / (1 + (f / 4e8) ** 2) * 0.35));

    // VRM model (~18 mOhm + 35 nH)
    const yVrm = branchAdmittance(w, 0.018, 35e-9, 0, 1);
    // Bulk electrolytic/tantalum bank (22 uF each, ESR 45 mOhm, package ESL 2.2 nH + mounting 0.8 nH)
    const yBulk = branchAdmittance(w, 0.045, 2.2e-9 + mountIndBulkH, 22e-6, bulkCapCount);
    const yPlaneHigh = branchAdmittance(w, 0.012 + df * 0.12, planeIndH * 4, totalPlaneCapF, 1);

    const zBulkOnly = Math.max(0.001, Math.min(25, parallelMag([yVrm, yBulk, yPlaneHigh])));

    // Optimized decoupling including realistic PCB pad+via mounting inductance (L_total = ESL_pkg + L_mount):
    const midN = Math.max(2, Math.round(mlccCapCount * 0.4));
    const hiN = Math.max(2, Math.round(mlccCapCount * 0.35));
    const rfN = Math.max(2, Math.round(mlccCapCount * 0.25));
    const yMid = branchAdmittance(w, 0.018, 0.55e-9 + mountIndMidH, 1e-6, midN);
    const yHi = branchAdmittance(w, 0.015, 0.35e-9 + mountIndHiH, 0.1e-6, hiN);
    const yRf = branchAdmittance(w, 0.012, 0.22e-9 + mountIndRfH, 0.01e-6, rfN);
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
    estimatedMountIndNh: mountIndHiH * 1e9,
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
  const packageType = inputs.packageType || 'qfn32';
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

  // Self-consistent iterative solver for flat-plate Nusselt convection + Stefan-Boltzmann radiation (4 passes)
  // + True JEDEC JESD51 parallel top heatsink path when coolingMode === 'Heatsink'
  const sigma = 5.670374e-8;
  const isHeatsink = coolingMode === 'Heatsink';
  const isForcedAir = coolingMode === 'Forced Air';
  let dTBoardEst = Math.min(90, Math.max(5, powerW * 12));
  let hConv = 8;
  let hRad = 5;
  let hTotal = 13;
  let rTopAmbCW = 20;
  let rBotAmbCW = 24;
  let rBoardAmbCW = 11;
  let rBoardNetCW = 15;
  let rTopBranchCW = 25;
  let rBotBranchCW = 35;
  let rHeatsinkBranchCW = Infinity;
  let rHeatsinkSaCW = Infinity;

  // Extruded aluminum heatsink fin geometry & package top-side R_jc_top (JEDEC JESD51)
  const hsFinAreaM2 = Math.max(0.0022, sourceAreaM2 * 18.0); // ~22 cm² min or 18× package footprint fin area
  const rJcTopCW =
    packageType === 'bga'
      ? Math.max(0.6, rJcCW * 0.75) // Flip-chip IHS lid has direct silicon contact
      : Math.max(1.2, rJcCW * 1.15);
  const rTimHsCW = Math.max(0.5, rTimCW);

  const flatPlateForcedH = (velMs, lenM, tFilmC) => {
    const tRatio = Math.max(0.7, (tFilmC + 273.15) / 300.0);
    const nuAir = 1.56e-5 * tRatio ** 1.7;
    const kAir = 0.0263 * tRatio ** 0.85;
    const pr = 0.71;
    const re = (Math.max(0.01, velMs) * Math.max(0.015, lenM)) / nuAir;
    const nuLam = 0.664 * Math.sqrt(re) * pr ** (1 / 3);
    const turbBlend = re > 5e4 ? Math.min(1.0, (re - 5e4) / 2.5e5) : 0.0;
    const nuTurb = 0.037 * re ** 0.8 * pr ** (1 / 3);
    const nu = Math.hypot(nuLam, turbBlend * nuTurb);
    return (nu * kAir) / Math.max(0.015, lenM);
  };

  for (let iter = 0; iter < 4; iter++) {
    const tFilmC = Ta + dTBoardEst * 0.5;
    const hNat = 1.42 * (Math.max(1, dTBoardEst) / Math.max(charLenM, 0.02)) ** 0.25;

    if (isForcedAir) {
      // Strictly monotonic laminar-to-turbulent flat-plate Nusselt mixed convection (W/m²·K)
      const hForced = flatPlateForcedH(airflowMs, charLenM, tFilmC);
      hConv = Math.hypot(hNat, hForced);
    } else if (isHeatsink) {
      // Board itself sees real natural/forced air convection at airflowMs (NOT bogus 62 W/m²K on PCB bottom!)
      const hForcedBoard = airflowMs > 0.25 ? flatPlateForcedH(airflowMs * 0.65, charLenM, tFilmC) : 0;
      hConv = Math.hypot(hNat, hForcedBoard);
    } else {
      hConv = hNat;
    }

    const tAvgK = tFilmC + 273.15;
    hRad = 4.0 * emissivity * sigma * tAvgK ** 3;
    hTotal = hConv + hRad;

    rTopAmbCW = 1.0 / (hTotal * topAreaM2);
    rBotAmbCW = 1.0 / (hTotal * botAreaM2);
    rBoardAmbCW = 1.0 / (1.0 / rTopAmbCW + 1.0 / rBotAmbCW);

    // Dual-sided PCB thermal network:
    // Top PCB path: pad -> top copper spreading -> top convection/radiation
    // Bottom PCB path: pad -> through-board (substrate || thermal vias) -> bottom spreading -> bottom convection/radiation
    rTopBranchCW = rSpreadingCW + rTopAmbCW;
    rBotBranchCW = rThroughBoardCW + rSpreadingCW + rBotAmbCW;
    rBoardNetCW = 1.0 / (1.0 / rTopBranchCW + 1.0 / rBotBranchCW);

    if (isHeatsink) {
      // Parallel top extruded heatsink branch: Junction -> R_jc_top -> TIM -> Extruded Fins (h_fin * A_fin) -> Ambient
      const hFinConv = Math.hypot(
        hNat * 1.15,
        flatPlateForcedH(Math.max(0.5, airflowMs), Math.sqrt(sourceAreaM2) * 1.5, tFilmC)
      );
      const hFinTotal = hFinConv + 0.55 * hRad; // fin-to-fin view factor reduces net radiation
      rHeatsinkSaCW = 1.0 / (hFinTotal * hsFinAreaM2);
      rHeatsinkBranchCW = rJcTopCW + rTimHsCW + rHeatsinkSaCW;
    } else {
      rHeatsinkSaCW = Infinity;
      rHeatsinkBranchCW = Infinity;
    }

    const rPcbPathEst = rJcCW + rTimCW + rBoardNetCW;
    const pPcbFrac = isHeatsink ? rHeatsinkBranchCW / (rPcbPathEst + rHeatsinkBranchCW) : 1.0;
    const nextDt = Math.min(180, Math.max(1, powerW * pPcbFrac * rBoardAmbCW));
    dTBoardEst = 0.5 * dTBoardEst + 0.5 * nextDt;
  }

  // Exact JEDEC JESD51 parallel dual-path thermal network (PCB path || Top Heatsink path)
  const rPcbPathTotalCW = rJcCW + rTimCW + rBoardNetCW;
  const rJaTotalCW = isHeatsink
    ? 1.0 / (1.0 / rPcbPathTotalCW + 1.0 / rHeatsinkBranchCW)
    : rPcbPathTotalCW;

  const pPcbW = isHeatsink ? powerW * (rJaTotalCW / rPcbPathTotalCW) : powerW;
  const pHeatsinkW = Math.max(0, powerW - pPcbW);

  // Exact node temperatures with ZERO artificial 0.85 clamping:
  // Junction -> (bottom PCB path: R_jc -> Case/Pad -> R_tim -> Copper Pad -> Spreading/Vias -> Board Surfaces -> Ambient)
  const junctionTempC = Ta + powerW * rJaTotalCW;
  const copperTempC = Ta + pPcbW * (rTimCW + rBoardNetCW);
  const rCaEffectiveCW = rJaTotalCW - (junctionTempC - copperTempC) / powerW;

  // Dual-sided PCB heat-flux split & exact flux-weighted board temperature Tb
  const gTop = 1.0 / Math.max(1e-6, rTopBranchCW);
  const gBot = 1.0 / Math.max(1e-6, rBotBranchCW);
  const qPcbTopW = pPcbW * (gTop / (gTop + gBot));
  const qPcbBotW = pPcbW * (gBot / (gTop + gBot));

  const tBoardTopC = Ta + qPcbTopW * rTopAmbCW;
  const tBoardBotC = Ta + qPcbBotW * rBotAmbCW;
  const boardTempC =
    pPcbW > 1e-9 ? (qPcbTopW * tBoardTopC + qPcbBotW * tBoardBotC) / pPcbW : Ta;
  const tempRiseTotalC = junctionTempC - Ta;

  // Total top-side (heatsink + top PCB surface) vs bottom PCB surface heat-flux split
  const qTopW = pHeatsinkW + qPcbTopW;
  const qBotW = qPcbBotW;
  const qTopFrac = powerW > 0 ? qTopW / powerW : 0.5;
  const qBotFrac = powerW > 0 ? qBotW / powerW : 0.5;
  const convFrac = hTotal > 0 ? hConv / hTotal : 0.5;
  const radFrac = hTotal > 0 ? hRad / hTotal : 0.5;

  // Exact temperature drop waterfall stages (sum === tempRiseTotalC identically)
  const dtDieToCaseC = Math.max(0, junctionTempC - copperTempC);
  const dtTimSolderC = pPcbW * rTimCW;
  const dtBoardToAmbC = Math.max(0, boardTempC - Ta);
  const dtPadToBoardC = Math.max(0, copperTempC - dtTimSolderC - boardTempC);

  // Max safe continuous power at current Rja & thermal via benefit vs 0 vias
  const maxSafePowerW = rJaTotalCW > 0 ? Math.max(0, (maxTjC - Ta) / rJaTotalCW) : 0;
  const marginToMaxTjC = maxTjC - junctionTempC;
  const marginToTgC = Tg - boardTempC;

  const rBotNoViaCW = rSubCW + rSpreadingCW + rBotAmbCW;
  const rBoardNetNoViaCW = 1.0 / (1.0 / rTopBranchCW + 1.0 / rBotNoViaCW);
  const rPcbNoViaTotalCW = rJcCW + rTimCW + rBoardNetNoViaCW;
  const rJaNoViaCW = isHeatsink
    ? 1.0 / (1.0 / rPcbNoViaTotalCW + 1.0 / rHeatsinkBranchCW)
    : rPcbNoViaTotalCW;
  const viaSavingsC = viaCount > 0 ? Math.max(0, powerW * (rJaNoViaCW - rJaTotalCW)) : 0;

  // Identify #1 thermal bottleneck stage
  const stages = [
    { id: 'rjc', label: 'Package Die→Case (R_jc)', dtC: dtDieToCaseC },
    { id: 'tim', label: 'Solder / TIM Interface', dtC: dtTimSolderC },
    { id: 'spread', label: 'Pad Spreading & Through-Board Vias', dtC: dtPadToBoardC },
    { id: 'amb', label: 'Board-to-Ambient Cooling', dtC: dtBoardToAmbC },
  ];
  const dominant = stages.reduce((best, s) => (s.dtC > best.dtC ? s : best), stages[0]);
  const dominantStage = {
    ...dominant,
    sharePct: tempRiseTotalC > 0 ? (dominant.dtC / tempRiseTotalC) * 100 : 0,
  };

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
    packageType,
    powerW,
    sourceAreaMm2,
    boardAreaSqIn,
    boardThickMils,
    viaCount,
    viaDrillMils,
    coolingMode,
    airflowMs,
    rJcCW,
    rTimCW,
    ambientTempC: Ta,
    substrateTgC: Tg,
    kSub,
    cuThickMils,
    hConv,
    hRad,
    hTotal,
    convFrac,
    radFrac,
    rSubCW,
    rViaSingleCW,
    rViaArrayCW,
    rThroughBoardCW,
    rSpreadingCW,
    rTopAmbCW,
    rBotAmbCW,
    rTopBranchCW,
    rBotBranchCW,
    rBoardNetCW,
    rBoardAmbCW,
    rCaEffectiveCW,
    rJaTotalCW,
    rHeatsinkSaCW,
    rHeatsinkBranchCW,
    pHeatsinkW,
    pPcbW,
    qTopFrac,
    qBotFrac,
    qTopW,
    qBotW,
    dtDieToCaseC,
    dtTimSolderC,
    dtPadToBoardC,
    dtBoardToAmbC,
    viaSavingsC,
    maxSafePowerW,
    marginToMaxTjC,
    marginToTgC,
    dominantStage,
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
// 14. Embedded Resistors (IPC-2316: Additive PTF, Subtractive NiP/NiCr, Annular)
// ============================================================================
const EMBEDDED_PROCESS_META = {
  'Additive screened process': {
    shortName: 'Additive PTF',
    techName: 'Screen-Printed Carbon-Polymer Paste over Cu',
    minFeatureMils: 15,
    overlapMils: 10,
    asFabTolPct: 15,
    laserTrimTolPct: 2,
    tcrPpmPerC: 150,
    typicalDensityWPerSqIn: 15,
    sheetPresets: [10, 25, 100, 500, 1000, 10000],
  },
  'Subtractive copper nickel': {
    shortName: 'Subtractive NiP / NiCr',
    techName: 'OhmegaPly® / Ticer TCR® Etched Cu Window over Foil',
    minFeatureMils: 5,
    overlapMils: 0,
    asFabTolPct: 8,
    laserTrimTolPct: 1,
    tcrPpmPerC: 50,
    typicalDensityWPerSqIn: 20,
    sheetPresets: [10, 25, 50, 100, 250],
  },
  'Embedded Annular Resistor': {
    shortName: 'Annular Coax',
    techName: 'Radial Coaxial Ring (Inner Via D_in → Outer Ring D_out)',
    minFeatureMils: 10,
    overlapMils: 8,
    asFabTolPct: 10,
    laserTrimTolPct: 2,
    tcrPpmPerC: 100,
    typicalDensityWPerSqIn: 15,
    sheetPresets: [10, 25, 50, 100, 250, 1000],
  },
};

export function calcEmbeddedResistors(inputs) {
  const processType = EMBEDDED_PROCESS_META[inputs.processType]
    ? inputs.processType
    : 'Additive screened process';
  const processMeta = EMBEDDED_PROCESS_META[processType];
  const isAnnular = processType === 'Embedded Annular Resistor';
  const isSubtractive = processType === 'Subtractive copper nickel';

  const sheetRes = clampPos(inputs.sheetResistance ?? 25, 0.01); // Ohms/Sq
  const L = clampPos(inputs.lengthMils ?? 100, 1);
  const W = clampPos(inputs.widthMils ?? 50, 1);
  const outerDiamMils = clampPos(inputs.outerDiamMils ?? 100, 10);
  const innerDiamMils = Math.min(outerDiamMils - 4, clampPos(inputs.innerDiamMils ?? 40, 4));
  const powerDensityWPerSqIn = clampPos(inputs.powerDensityWPerSqIn ?? 15, 0.1);
  const appliedVoltageV = Math.max(0, Number(inputs.appliedVoltageV ?? 0) || 0);

  let areaSqMils;
  let squares;
  let ohms;

  if (isAnnular) {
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
  const maxPowerMw = maxPowerW * 1000;

  // Geometry, DFM & Annular Current Crowding physics (NIST PDR inner-edge power density)
  const aspectRatio = isAnnular ? outerDiamMils / innerDiamMils : L / W;
  const radialGapMils = isAnnular ? (outerDiamMils - innerDiamMils) / 2 : 0;
  const minFeatureActualMils = isAnnular ? radialGapMils : Math.min(L, W);
  const featureBelowMin = minFeatureActualMils < processMeta.minFeatureMils;

  // Annular radial current crowding: J(r) ∝ 1/r, local p(r) ∝ 1/r²
  // Peak-to-average power density at inner edge r = r_in: K_hot = ((D_out/D_in)^2 - 1) / (2 * ln(D_out/D_in))
  const ratio = outerDiamMils / innerDiamMils;
  const crowdingFactor = isAnnular
    ? (ratio * ratio - 1) / Math.max(1e-6, 2 * Math.log(ratio))
    : 1.0;
  const effectiveMaxPowerW = isAnnular && crowdingFactor > 1
    ? maxPowerW / crowdingFactor
    : maxPowerW;
  const effectiveMaxPowerMw = effectiveMaxPowerW * 1000;

  // Evaluate safe voltage/current & utilization against effectiveMaxPowerW (inner-edge limit for annular!)
  const maxVoltageV = Math.sqrt(Math.max(0, effectiveMaxPowerW * ohms));
  const maxCurrentMa = ohms > 0 ? Math.sqrt(Math.max(0, effectiveMaxPowerW / ohms)) * 1000 : 0;

  // Operating point electrical & thermal utilization
  const appliedCurrentMa = appliedVoltageV > 0 && ohms > 0 ? (appliedVoltageV / ohms) * 1000 : 0;
  const appliedPowerW = appliedVoltageV > 0 && ohms > 0 ? (appliedVoltageV * appliedVoltageV) / ohms : 0;
  const appliedPowerMw = appliedPowerW * 1000;
  const appliedPowerDensityWPerSqIn = areaSqIn > 0 ? appliedPowerW / areaSqIn : 0;
  const peakInnerDensityWPerSqIn = isAnnular
    ? appliedPowerDensityWPerSqIn * crowdingFactor
    : appliedPowerDensityWPerSqIn;
  const powerUtilizationPct = effectiveMaxPowerW > 0 ? (appliedPowerW / effectiveMaxPowerW) * 100 : 0;

  // IPC-2316 tolerance envelopes (as-fabricated vs laser-trimmed)
  const rMinAsFab = ohms * (1 - processMeta.asFabTolPct / 100);
  const rMaxAsFab = ohms * (1 + processMeta.asFabTolPct / 100);
  const rMinTrim = ohms * (1 - processMeta.laserTrimTolPct / 100);
  const rMaxTrim = ohms * (1 + processMeta.laserTrimTolPct / 100);

  // Aspect ratio classification
  const aspectOutOfSpec = isAnnular
    ? aspectRatio > 6.0 || aspectRatio < 1.15
    : aspectRatio > 10 || aspectRatio < 0.1;
  const aspectSubOptimal = isAnnular
    ? !aspectOutOfSpec && (aspectRatio > 4.0 || aspectRatio < 1.3)
    : !aspectOutOfSpec && (aspectRatio > 5.0 || aspectRatio < 0.5);

  // Status evaluation
  let status = 'ok';
  let statusText = `${ohms.toFixed(2)} Ω | ${squares.toFixed(2)} sq | P_eff=${effectiveMaxPowerMw.toFixed(1)} mW`;

  if (appliedVoltageV > 0 && powerUtilizationPct > 100) {
    status = 'critical';
    statusText = isAnnular
      ? `Inner-Edge Burnout (${powerUtilizationPct.toFixed(0)}% of ${effectiveMaxPowerMw.toFixed(1)} mW derated)`
      : `Thermal Overload (${powerUtilizationPct.toFixed(0)}% of ${maxPowerMw.toFixed(1)} mW)`;
  } else if (aspectOutOfSpec) {
    status = 'warn';
    statusText = isAnnular
      ? `Severe Inner Crowding (D_out/D_in=${aspectRatio.toFixed(2)}, K=${crowdingFactor.toFixed(1)}×)`
      : `Extreme Aspect Ratio (${aspectRatio.toFixed(2)}:1) — Tolerance Risk`;
  } else if (featureBelowMin) {
    status = 'warn';
    statusText = `Min Feature Violation (${minFeatureActualMils.toFixed(1)} < ${processMeta.minFeatureMils} mils)`;
  } else if (appliedVoltageV > 0 && powerUtilizationPct > 80) {
    status = 'warn';
    statusText = `High Thermal Load (${powerUtilizationPct.toFixed(0)}% of P_max)`;
  }

  return {
    processType,
    processMeta,
    isAnnular,
    isSubtractive,
    sheetRes,
    lengthMils: L,
    widthMils: W,
    outerDiamMils,
    innerDiamMils,
    radialGapMils,
    powerDensityWPerSqIn,
    appliedVoltageV,
    appliedCurrentMa,
    appliedPowerW,
    appliedPowerMw,
    appliedPowerDensityWPerSqIn,
    powerUtilizationPct,
    areaSqMils,
    areaMm2,
    areaSqIn,
    squares,
    ohms,
    maxPowerW,
    maxPowerMw,
    effectiveMaxPowerW,
    maxVoltageV,
    maxCurrentMa,
    aspectRatio,
    aspectOutOfSpec,
    aspectSubOptimal,
    minFeatureActualMils,
    featureBelowMin,
    crowdingFactor,
    peakInnerDensityWPerSqIn,
    rMinAsFab,
    rMaxAsFab,
    rMinTrim,
    rMaxTrim,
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

  // Temperature-adjusted resistivity + DC-to-HF perimeter skin effect + multi-turn proximity crowding (Kuhn-Ibrahim / Mohan)
  const fHz = freqMHz * 1e6;
  const Ta = Number(globalOpts?.ambientTempC ?? 22);
  const subPreset = SUBSTRATE_PRESETS.find((s) => s.id === globalOpts?.substrateId);
  const df = Math.max(0.0002, Number(globalOpts?.df ?? subPreset?.df ?? 0.02));
  const rhoT = CU_RHO_20 * (1 + CU_ALPHA * (Ta - 20));

  const areaM2 = W_m * T_m;
  const rDcOhms = (rhoT * totalLenM) / areaM2;
  const skinDepthM = Math.sqrt(rhoT / (Math.PI * fHz * MU0));
  const perimM = 2 * (W_m + T_m);
  const rHfOhms = (rhoT * totalLenM) / Math.max(perimM * skinDepthM, 1e-18);
  const rSkinOhms = Math.hypot(rDcOhms, rHfOhms);

  // Proximity effect / inner-turn eddy current crowding (Kuhn & Ibrahim 2001):
  // Scales as (f / f_crit)^2 at low frequency (vanishing cleanly when delta >> T) and transitions smoothly at HF
  const fillPitch = W / Math.max(1, W + S);
  const fCritProxHz =
    (3.1 / (2 * Math.PI * MU0)) *
    ((W_m + S_m) / Math.max(W_m * W_m, 1e-10)) *
    (rhoT / Math.max(T_m, 1e-6));
  const fNorm = fHz / Math.max(fCritProxHz, 1e5);
  const proxCurve = (fNorm * fNorm) / (1.0 + 0.45 * fNorm ** 1.65);
  const proximityFactor =
    geometry === 'Meander Line'
      ? Math.min(0.6, 0.06 * fillPitch * proxCurve)
      : Math.min(2.2, 0.28 * Math.max(0, N - 1) * fillPitch * Math.min(4.0, proxCurve));
  const rAcOhms = rSkinOhms * (1 + proximityFactor);

  // Parasitic inter-turn + substrate capacitance estimate -> SRF
  const cInterTurnF = EPS0 * ((er + 1) / 2) * (T_m / Math.max(S_m, 1e-6)) * totalLenM * 1.4;
  const cSubF = EPS0 * er * ((W_m * totalLenM) / (62 * MIL_TO_M)) * 0.35;
  const parasiticCapPf = Math.max(0.05, (cInterTurnF + cSubF) * 1e12);

  const srfMHz = 1.0 / (2.0 * pi * Math.sqrt(L_H * parasiticCapPf * 1e-12)) / 1e6;
  const xlOhms = 2.0 * pi * fHz * L_H;

  // Complete RF Planar Inductor Quality Factor: 1/Q = 1/Q_cond + 1/Q_diel, degraded by (1 - (f/SRF)^2)
  // Accounts for FR-4 tan(delta) substrate dielectric dissipation at HF/VHF/UHF!
  const freqRatioSq = (freqMHz / srfMHz) ** 2;
  const srfFactor = Math.max(0, 1.0 - freqRatioSq);
  const qCond = xlOhms / Math.max(rAcOhms, 1e-6);
  const subEnergyFrac = (cSubF + 0.55 * cInterTurnF) / Math.max(cSubF + cInterTurnF, 1e-18);
  const tanDEff = df * subEnergyFrac;
  const qDiel = freqRatioSq > 1e-9 ? 1.0 / Math.max(1e-9, tanDEff * freqRatioSq) : 1e6;
  const qFactor = (1.0 / (1.0 / Math.max(qCond, 1e-6) + 1.0 / qDiel)) * srfFactor;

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
    qCond,
    qDiel,
    proximityFactor,
    dfUsed: df,
    parasiticCapPf,
    srfMHz,
    freqMHz,
    status,
    statusText,
  };
}

// ============================================================================
// 16. PPM-XTAL Calculator (Crystal Drift, Timing Error, Load Capacitors & Specs)
// ============================================================================
const E24_CAPS_PF = [
  1.0, 1.2, 1.5, 1.8, 2.0, 2.2, 2.4, 2.7, 3.0, 3.3, 3.6, 3.9, 4.3, 4.7, 5.1, 5.6,
  6.2, 6.8, 7.5, 8.2, 9.1, 10, 11, 12, 13, 15, 16, 18, 20, 22, 24, 27, 30, 33, 36,
  39, 43, 47, 51, 56, 62, 68, 75, 82, 91, 100,
];

function findNearestE24Pf(valPf) {
  if (!Number.isFinite(valPf) || valPf <= 0) return 0;
  let best = E24_CAPS_PF[0];
  let bestDiff = Math.abs(valPf - best);
  for (const c of E24_CAPS_PF) {
    const d = Math.abs(valPf - c);
    if (d < bestDiff) {
      bestDiff = d;
      best = c;
    }
  }
  return best;
}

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
  const agingTotalPpm = agingPpmYr * years;
  const totalPpm = ppmTolerance + tempDriftPpm + agingTotalPpm;

  const deltaFreqTolHz = (nominalHz * ppmTolerance) / 1e6;
  const deltaFreqTempHz = (nominalHz * tempDriftPpm) / 1e6;
  const deltaFreqAgingHz = (nominalHz * agingTotalPpm) / 1e6;
  const deltaFreqTotalHz = (nominalHz * totalPpm) / 1e6;
  const minFreqHz = nominalHz - deltaFreqTotalHz;
  const maxFreqHz = nominalHz + deltaFreqTotalHz;
  const peakToPeakHz = 2 * deltaFreqTotalHz;

  // Budget share decomposition
  const denomPpm = Math.max(totalPpm, 1e-9);
  const initSharePct = (ppmTolerance / denomPpm) * 100;
  const tempSharePct = (tempDriftPpm / denomPpm) * 100;
  const agingSharePct = (agingTotalPpm / denomPpm) * 100;
  const dominantSource =
    ppmTolerance >= tempDriftPpm && ppmTolerance >= agingTotalPpm
      ? 'Initial Tolerance'
      : tempDriftPpm >= agingTotalPpm
      ? 'Temp Stability'
      : 'Long-Term Aging';

  // Clock timing drift
  const driftSecPerDay = (totalPpm / 1e6) * 86400;
  const driftSecPerMonth = driftSecPerDay * 30.4375;
  const driftSecPerYear = driftSecPerDay * 365.25;
  const driftNsPerMs = (totalPpm / 1e6) * 1e6;

  const periodNs = 1e9 / nominalHz;
  const periodDeltaPs = periodNs * 1000 * (totalPpm / 1e6);

  // Required external crystal load capacitors: C1 = C2 = 2 * (CL - Cstray)
  const rawRequiredLoadCapPf = 2 * (loadCapPf - strayCapPf);
  const requiredLoadCapPf = Math.max(0, rawRequiredLoadCapPf);
  const strayExceedsCL = strayCapPf >= loadCapPf;

  // Nearest standard E24 C0G/NP0 capacitor & crystal pullability estimation
  // Typical AT-cut quartz motional capacitance Cm ≈ 10 fF (32.768 kHz tuning fork ≈ 2.2 fF) & C0 ≈ 3 pF
  const isTuningFork = nominalHz < 100e3;
  const c0Pf = isTuningFork ? 1.3 : 3.0;
  const cmFf = isTuningFork ? 2.2 : 12.0; // femtofarads
  // Pullability sensitivity TS (ppm/pF) = -Cm / (2 * (C0 + CL)^2) * 1e6
  const pullSensitivityPpmPerPf = ((cmFf * 1e-3) / (2 * (c0Pf + loadCapPf) ** 2)) * 1e6;
  const nearestE24Pf = findNearestE24Pf(requiredLoadCapPf);
  const actualClPf = nearestE24Pf / 2 + strayCapPf;
  const clMismatchPf = actualClPf - loadCapPf;
  const loadPullErrorPpm = -pullSensitivityPpmPerPf * clMismatchPf;

  // Industry protocol compliance matrix (exact IEEE / USB-IF / PCI-SIG / Bluetooth specs)
  const protocolSpecs = [
    { id: 'wifi', name: 'Wi-Fi 802.11', std: 'IEEE 802.11', limitPpm: 20 },
    { id: 'eth-ble', name: 'Ethernet / BLE', std: 'IEEE 802.3 / BT 5', limitPpm: 50 },
    { id: 'can-fd', name: 'CAN-FD 5M', std: 'ISO 11898-2', limitPpm: 100 },
    { id: 'pcie', name: 'PCIe / SATA', std: 'PCI-SIG RefClk', limitPpm: 300 },
    { id: 'usb2', name: 'USB 2.0 HS', std: 'USB-IF 480M', limitPpm: 500 },
  ];
  const protocolCompliance = protocolSpecs.map((p) => {
    const marginPpm = p.limitPpm - totalPpm;
    const pass = totalPpm <= p.limitPpm;
    const tight = pass && marginPpm < p.limitPpm * 0.12;
    return { ...p, marginPpm, pass, tight };
  });

  // Years until crossing ±50 ppm (Ethernet/BLE) & ±100 ppm (CAN-FD)
  const basePpm = ppmTolerance + tempDriftPpm;
  const yearsTo50Ppm =
    agingPpmYr > 0 ? Math.max(0, (50 - basePpm) / agingPpmYr) : basePpm <= 50 ? Infinity : 0;
  const yearsTo100Ppm =
    agingPpmYr > 0 ? Math.max(0, (100 - basePpm) / agingPpmYr) : basePpm <= 100 ? Infinity : 0;

  // Stacked operating-life drift sweep (0..20 yr, always including current `years`)
  const lifeSet = new Set([0, 1, 2, 3, 5, 7, 10, 12, 15, 20]);
  if (years >= 0 && years <= 25) lifeSet.add(Number(years.toFixed(1)));
  const lifeSweep = Array.from(lifeSet)
    .sort((a, b) => a - b)
    .map((yr) => {
      const ag = agingPpmYr * yr;
      const tot = basePpm + ag;
      return {
        year: yr,
        label: `${yr}y`,
        initPpm: Number(ppmTolerance.toFixed(2)),
        tempPpm: Number(tempDriftPpm.toFixed(2)),
        agingPpm: Number(ag.toFixed(2)),
        totalPpm: Number(tot.toFixed(2)),
        driftSecPerYear: Number(((tot / 1e6) * 86400 * 365.25).toFixed(1)),
      };
    });

  // Crystal load-capacitance pulling sweep (how C1=C2 deviation pulls Δf in ppm)
  const cCenter = Math.max(4, requiredLoadCapPf || 12);
  const cMin = Math.max(2, Math.floor(cCenter * 0.45));
  const cMax = Math.max(cMin + 12, Math.ceil(cCenter * 1.65));
  const loadSweep = [];
  const nPts = 17;
  for (let i = 0; i < nPts; i++) {
    const cExt = cMin + ((cMax - cMin) * i) / (nPts - 1);
    const clEff = cExt / 2 + strayCapPf;
    // Exact parallel resonance pull relative to nominal CL:
    // Δf/f0 = (Cm / 2) * (1/(C0 + clEff) - 1/(C0 + loadCapPf))
    const pullPpm =
      (cmFf * 1e-3 * 0.5) * (1 / (c0Pf + clEff) - 1 / (c0Pf + loadCapPf)) * 1e6;
    loadSweep.push({
      cExtPf: Number(cExt.toFixed(1)),
      clEffPf: Number(clEff.toFixed(2)),
      pullPpm: Number(pullPpm.toFixed(2)),
    });
  }

  let status = 'ok';
  let statusText = `±${totalPpm.toFixed(1)} ppm (±${deltaFreqTotalHz.toFixed(1)} Hz)`;
  if (strayExceedsCL) {
    status = 'critical';
    statusText = `C_stray (${strayCapPf} pF) ≥ CL (${loadCapPf} pF)`;
  } else if (totalPpm > 100) {
    status = 'critical';
    statusText = `±${totalPpm.toFixed(1)} ppm (> ±100 ppm limit)`;
  } else if (totalPpm > 50) {
    status = 'warn';
    statusText = `±${totalPpm.toFixed(1)} ppm (> ±50 ppm ETH/BLE)`;
  }

  return {
    nominalFreq,
    freqUnit,
    nominalHz,
    ppmTolerance,
    tempDriftPpm,
    agingPpmYr,
    years,
    agingTotalPpm,
    totalPpm,
    initSharePct,
    tempSharePct,
    agingSharePct,
    dominantSource,
    deltaFreqTolHz,
    deltaFreqTempHz,
    deltaFreqAgingHz,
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
    strayExceedsCL,
    nearestE24Pf,
    actualClPf,
    clMismatchPf,
    pullSensitivityPpmPerPf,
    loadPullErrorPpm,
    isTuningFork,
    protocolCompliance,
    yearsTo50Ppm,
    yearsTo100Ppm,
    lifeSweep,
    loadSweep,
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
  const freqRatio = fHz / Math.max(resonantFreqHz, 1e-12);
  // Ideal series LC phase angle with small realistic parasitic ESR (~1.5% of Z0) for smooth resonance crossing
  const rParasitic = Math.max(1e-6, charImpedanceLC * 0.015);
  const phaseDeg = (Math.atan2(netReactanceOhms, rParasitic) * 180) / Math.PI;
  const xcShare = xcOhms / Math.max(xlOhms + xcOhms, 1e-15);
  const xlShare = xlOhms / Math.max(xlOhms + xcOhms, 1e-15);

  const dominantMode =
    Math.abs(xlOhms - xcOhms) / Math.max(xlOhms, xcOhms) < 0.05
      ? 'Resonant'
      : xlOhms > xcOhms
      ? 'Inductive'
      : 'Capacitive';

  // Smart log-frequency span: ALWAYS encompasses BOTH f0 (±2 decades) AND active operating f (±0.5 decade)!
  const logF0 = Math.log10(Math.max(resonantFreqHz, 1e-3));
  const logF = Math.log10(Math.max(fHz, 1e-3));
  const logMin = Math.floor(Math.min(logF0 - 1.8, logF - 0.6));
  const logMax = Math.ceil(Math.max(logF0 + 1.8, logF + 0.6));

  const fmtFreqTick = (f) => {
    if (f >= 1e9) return `${Number((f / 1e9).toFixed(1))}G`;
    if (f >= 1e6) return `${Number((f / 1e6).toFixed(1))}M`;
    if (f >= 1e3) return `${Number((f / 1e3).toFixed(1))}k`;
    if (f >= 1) return `${Number(f.toFixed(0))}`;
    return `${f.toExponential(0)}`;
  };

  // Build crisp decade ticks so X-axis labels are always clean powers of 10 (100, 1k, 10k, 100k, 1M, ...)
  const decadeTicks = [];
  for (let d = logMin; d <= logMax; d++) {
    decadeTicks.push(d);
  }

  const expSet = [];
  const steps = 76;
  for (let i = 0; i <= steps; i++) {
    expSet.push(logMin + (i / steps) * (logMax - logMin));
  }
  // Inject exact resonance logF0 and active logF so the V-notch at f0 and active markers align with zero error
  expSet.push(logF0, logF);
  expSet.sort((a, b) => a - b);

  const reactanceCurve = [];
  for (const exp of expSet) {
    if (reactanceCurve.length > 0 && Math.abs(exp - reactanceCurve[reactanceCurve.length - 1].logF) < 1e-4) {
      continue;
    }
    const f = 10 ** exp;
    const xl = 2 * pi * f * lH;
    const xc = 1 / (2 * pi * f * cF);
    const zSeries = Math.hypot(rParasitic, xl - xc);
    reactanceCurve.push({
      logF: Number(exp.toFixed(5)),
      freqHz: f,
      label: fmtFreqTick(f),
      xl: Number(xl.toPrecision(6)),
      xc: Number(xc.toPrecision(6)),
      zSeries: Number(zSeries.toPrecision(6)),
    });
  }

  let status = 'ok';
  let statusText = `${dominantMode} · f₀ = ${
    resonantFreqHz >= 1e6
      ? `${(resonantFreqHz / 1e6).toFixed(2)} MHz`
      : resonantFreqHz >= 1e3
      ? `${(resonantFreqHz / 1e3).toFixed(2)} kHz`
      : `${resonantFreqHz.toFixed(1)} Hz`
  }`;
  if (dominantMode === 'Resonant') {
    status = 'warn';
    statusText = `RESONANCE f ≈ f₀ (${
      resonantFreqHz >= 1e6
        ? `${(resonantFreqHz / 1e6).toFixed(2)} MHz`
        : resonantFreqHz >= 1e3
        ? `${(resonantFreqHz / 1e3).toFixed(2)} kHz`
        : `${resonantFreqHz.toFixed(1)} Hz`
    })`;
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
    freqRatio,
    phaseDeg,
    xcShare,
    xlShare,
    logF,
    logF0,
    logMin,
    logMax,
    decadeTicks,
    dominantMode,
    reactanceCurve,
    status,
    statusText,
  };
}
