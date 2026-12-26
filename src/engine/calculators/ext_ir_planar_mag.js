// ============================================================================
// EXT-11: Power Plane DC IR Drop ("Swiss-Cheese") & Planar Transformer (v8.0)
// Standards & Physics:
//   - Perforated Power Plane Effective Sheet Resistance & BGA Via Array Sharing
//   - Dowell (1966) Exact Multilayer Planar Winding AC Resistance F_R(Δ, m),
//     Interleaving (PPPPSSSS / PPSSPPSS / PSPSPSPS) & Leakage Inductance L_lk
// ============================================================================
import { MIL_TO_MM } from '../units.js';

const MU0 = 4 * Math.PI * 1e-7; // H/m
const EPS0 = 8.8541878128e-12; // F/m
const RHO_CU_20C = 1.7241e-8; // Ohm*m at 20°C
const ALPHA_CU = 0.00393; // /°C

export const WINDING_INTERLEAVE_MODES = {
  separated: {
    id: 'separated',
    label: 'Separated (P-P-P-P / S-S-S-S · High L_lk)',
    mFactor: (layersPerWinding) => Math.max(1, layersPerWinding),
    leakageMult: 1.0,
    psInterfaces: 1,
  },
  half: {
    id: 'half',
    label: 'Half-Interleaved (P-P-S-S-P-P-S-S · Balanced)',
    mFactor: (layersPerWinding) => Math.max(1, Math.ceil(layersPerWinding / 2)),
    leakageMult: 0.273,
    psInterfaces: 3,
  },
  full: {
    id: 'full',
    label: 'Fully Interleaved (P-S-P-S-P-S-P-S · Min Rac/L_lk)',
    mFactor: () => 1,
    leakageMult: 0.091,
    psInterfaces: 7,
  },
};

export const EXT_IR_PLANAR_MAG_SCHEMA = {
  name: 'calc_ext_ir_planar_mag',
  description:
    'Power Plane DC IR Drop ("Swiss-Cheese" BGA anti-pad perforation + via array current sharing) and Planar Transformer / Qi Coil (exact Dowell AC resistance, interleaving, leakage inductance & coupling k).',
  inputSchema: {
    type: 'object',
    properties: {
      analysisMode: { type: 'string', enum: ['Swiss-Cheese IR Drop', 'Planar Transformer'] },
      // Power Plane DC IR inputs
      railVoltageV: { type: 'number', minimum: 0.5, maximum: 60 },
      maxIrDropPct: { type: 'number', minimum: 0.5, maximum: 15 },
      loadCurrentAmps: { type: 'number', minimum: 0.5, maximum: 300 },
      planeLengthMm: { type: 'number', minimum: 2, maximum: 250 },
      planeWidthMm: { type: 'number', minimum: 2, maximum: 250 },
      planeCopperOz: { type: 'number', minimum: 0.5, maximum: 6 },
      parallelPlanes: { type: 'integer', minimum: 1, maximum: 6 },
      bgaPitchMm: { type: 'number', minimum: 0.4, maximum: 2.5 },
      antipadDiamMm: { type: 'number', minimum: 0.1, maximum: 2.0 },
      perforatedFracPct: { type: 'number', minimum: 0, maximum: 100 },
      powerViaCount: { type: 'integer', minimum: 1, maximum: 200 },
      viaDrillMm: { type: 'number', minimum: 0.1, maximum: 0.8 },
      viaPlatingUm: { type: 'number', minimum: 10, maximum: 50 },
      viaLengthMm: { type: 'number', minimum: 0.2, maximum: 4.0 },
      // Planar Transformer / Qi Coil inputs
      switchingFreqKhz: { type: 'number', minimum: 20, maximum: 5000 },
      windingCopperOz: { type: 'number', minimum: 0.5, maximum: 6 },
      layersPerWinding: { type: 'integer', minimum: 1, maximum: 8 },
      turnsPerLayer: { type: 'integer', minimum: 1, maximum: 20 },
      interleaveMode: { type: 'string', enum: ['separated', 'half', 'full'] },
      meanTurnLengthMm: { type: 'number', minimum: 15, maximum: 300 },
      windowBreadthMm: { type: 'number', minimum: 2, maximum: 60 },
      insulationGapMm: { type: 'number', minimum: 0.05, maximum: 1.5 },
      coreAreaMm2: { type: 'number', minimum: 10, maximum: 2000 },
      coreEffPathMm: { type: 'number', minimum: 15, maximum: 250 },
      coreMuEff: { type: 'number', minimum: 1, maximum: 5000 },
      windingRmsAmps: { type: 'number', minimum: 0.1, maximum: 100 },
    },
    required: ['analysisMode'],
  },
};

/**
 * Exact Dowell (1966) closed-form AC/DC resistance ratio F_R = R_ac / R_dc:
 *   F_R = Δ * [ (sinh(2Δ) + sin(2Δ)) / (cosh(2Δ) - cos(2Δ))
 *               + (2*(m^2 - 1)/3) * (sinh(Δ) - sin(Δ)) / (cosh(Δ) + cos(Δ)) ]
 * Numerically stabilized for both tiny Δ -> 0 (F_R -> 1) and large Δ > 20.
 */
export function calcDowellFr(deltaRatio, mLayers = 1) {
  const d = Math.max(0, Number(deltaRatio) || 0);
  const m = Math.max(1, Number(mLayers) || 1);
  if (d < 1e-3) return 1.0;

  let skinTerm;
  let proxTerm;
  if (d > 18) {
    // Asymptotic large-Δ limit: sinh(x)/cosh(x) -> 1
    skinTerm = 1.0;
    proxTerm = 1.0;
  } else {
    const sh2 = Math.sinh(2 * d);
    const ch2 = Math.cosh(2 * d);
    const s2 = Math.sin(2 * d);
    const c2 = Math.cos(2 * d);
    skinTerm = (sh2 + s2) / Math.max(1e-15, ch2 - c2);

    const sh1 = Math.sinh(d);
    const ch1 = Math.cosh(d);
    const s1 = Math.sin(d);
    const c1 = Math.cos(d);
    proxTerm = (sh1 - s1) / Math.max(1e-15, ch1 + c1);
  }

  return Math.max(1.0, d * (skinTerm + ((2 * (m * m - 1)) / 3) * proxTerm));
}

export function calcExtIrPlanarMag(inputs, globalOpts = {}) {
  const mode =
    inputs.analysisMode === 'Planar Transformer' ? 'Planar Transformer' : 'Swiss-Cheese IR Drop';
  const tempC = (Number(globalOpts.ambientTempC) || 25) + (Number(globalOpts.tempRiseC) || 30);
  const rhoCu = RHO_CU_20C * (1 + ALPHA_CU * (tempC - 20));

  // ==========================================================================
  // SUB-ENGINE A: Power Plane DC IR Drop ("Swiss-Cheese") & Via Current Sharing
  // ==========================================================================
  const vRail = Math.max(0.5, Number(inputs.railVoltageV) || 1.0);
  const maxDropPct = Math.max(0.5, Number(inputs.maxIrDropPct) || 3.0);
  const iLoad = Math.max(0.5, Number(inputs.loadCurrentAmps) || 40);
  const planeLenMm = Math.max(2, Number(inputs.planeLengthMm) || 35);
  const planeWidthMm = Math.max(2, Number(inputs.planeWidthMm) || 20);
  const planeCuOz = Math.max(0.5, Number(inputs.planeCopperOz) || 1.0);
  const parallelPlanes = Math.max(1, Math.round(Number(inputs.parallelPlanes) || 2));

  const bgaPitchMm = Math.max(0.4, Number(inputs.bgaPitchMm) || 0.8);
  const antipadDiamMm = Math.max(0.05, Number(inputs.antipadDiamMm) || 0.55);
  const rawPerf = inputs.perforatedFracPct === undefined || inputs.perforatedFracPct === null ? 45 : Number(inputs.perforatedFracPct);
  const perfFrac = Math.max(0, Math.min(1, (Number.isFinite(rawPerf) ? rawPerf : 45) / 100));

  const viaCount = Math.max(1, Math.round(Number(inputs.powerViaCount) || 16));
  const viaDrillMm = Math.max(0.1, Number(inputs.viaDrillMm) || 0.25);
  const viaPlatingUm = Math.max(10, Number(inputs.viaPlatingUm) || 25);
  const viaLenMm = Math.max(0.2, Number(inputs.viaLengthMm) || 1.2);

  // Sheet resistance of one plane (mΩ/sq)
  const cuThickM = planeCuOz * 34.798e-6; // 1 oz = 34.8 µm
  const rSheetOhmSq = rhoCu / cuThickM;
  const rSheetMohmSq = rSheetOhmSq * 1000;

  // Anti-pad perforation porosity & web neck-down inside BGA field
  const ligamentWebMm = bgaPitchMm - antipadDiamMm;
  const webMerged = ligamentWebMm <= 0.04;
  const porosity = Math.min(0.96, (Math.PI * (antipadDiamMm * 0.5) ** 2) / (bgaPitchMm * bgaPitchMm));
  const webRatio = Math.max(0.04, ligamentWebMm / bgaPitchMm);
  // Effective conductivity factor k_eff (Maxwell-Garnett * web constriction factor)
  const kEffPerf = webMerged ? 0.04 : Math.max(0.05, ((1 - porosity) / (1 + porosity)) * Math.pow(webRatio, 0.35));
  const swissCheesePenalty = 1 / kEffPerf;

  const squaresTotal = planeLenMm / planeWidthMm;
  const rSolidPlaneOhm = (rSheetOhmSq * squaresTotal) / parallelPlanes;
  const rPerfZoneOhm = rSolidPlaneOhm * perfFrac * swissCheesePenalty;
  const rSolidZoneOhm = rSolidPlaneOhm * (1 - perfFrac);
  const rPlaneTotalOhm = rPerfZoneOhm + rSolidZoneOhm;

  // Single via barrel DC resistance + array sharing with crowding factor
  const rInner = (viaDrillMm * 1e-3) * 0.5;
  const rOuter = rInner + viaPlatingUm * 1e-6;
  const viaCuAreaM2 = Math.PI * (rOuter * rOuter - rInner * rInner);
  const rSingleViaOhm = (rhoCu * (viaLenMm * 1e-3)) / Math.max(1e-12, viaCuAreaM2);
  // Non-uniform current sharing: higher ratio of plane sheet resistance to single-via R increases nearest-via crowding
  const crowdingRatio = Math.min(2.2, 1.0 + 0.35 * Math.sqrt(Math.max(0, (rPlaneTotalOhm * viaCount) / Math.max(1e-6, rSingleViaOhm))));
  const rViaArrayOhm = (rSingleViaOhm / viaCount) * (1 + (crowdingRatio - 1) * 0.25);

  const rTotalPdnMohm = (rPlaneTotalOhm + rViaArrayOhm) * 1000;
  const irDropMv = iLoad * rTotalPdnMohm;
  const irDropPct = (irDropMv / (vRail * 1000)) * 100;
  const planeDropMv = iLoad * rPlaneTotalOhm * 1000;
  const viaDropMv = iLoad * rViaArrayOhm * 1000;
  const jouleLossW = iLoad * iLoad * (rTotalPdnMohm / 1000);

  const avgViaCurrentA = iLoad / viaCount;
  const peakViaCurrentA = avgViaCurrentA * crowdingRatio;
  // Local copper current density inside the narrowest perforated ligament web (A/mm²)
  const effectiveCopperWidthMm = Math.max(0.2, planeWidthMm * webRatio);
  const webCurrentDensityAMm2 = iLoad / (effectiveCopperWidthMm * (cuThickM * 1000) * parallelPlanes);

  // Sweep Anti-Pad Diameter (0.2*pitch -> 0.94*pitch) vs IR Drop (mV) for Recharts
  const irSweep = [];
  for (let i = 0; i <= 18; i++) {
    const frac = 0.2 + (i / 18) * 0.74;
    const dAp = bgaPitchMm * frac;
    const web = Math.max(0.03, bgaPitchMm - dAp);
    const phi = Math.min(0.95, (Math.PI * (dAp * 0.5) ** 2) / (bgaPitchMm * bgaPitchMm));
    const kEff = Math.max(0.05, ((1 - phi) / (1 + phi)) * Math.pow(web / bgaPitchMm, 0.35));
    const rP = rSolidPlaneOhm * (1 - perfFrac + perfFrac / kEff);
    const dropMv = iLoad * (rP + rViaArrayOhm) * 1000;
    irSweep.push({
      antipadMm: Number(dAp.toFixed(3)),
      irDropMv: Number(dropMv.toFixed(2)),
      budgetMv: Number((vRail * 1000 * (maxDropPct / 100)).toFixed(1)),
    });
  }

  // ==========================================================================
  // SUB-ENGINE B: Planar Transformer / Qi Coil (Dowell AC Loss & Leakage L_lk)
  // ==========================================================================
  const fKhz = Math.max(20, Number(inputs.switchingFreqKhz) || 500);
  const fHz = fKhz * 1e3;
  const wCuOz = Math.max(0.5, Number(inputs.windingCopperOz) || 2.0);
  const hCuM = wCuOz * 34.798e-6; // 2 oz = 69.6 µm (~70 µm)
  const layersPerWinding = Math.max(1, Math.min(8, Math.round(Number(inputs.layersPerWinding) || 4)));
  const turnsPerLayer = Math.max(1, Math.min(20, Math.round(Number(inputs.turnsPerLayer) || 2)));
  const interleave = WINDING_INTERLEAVE_MODES[inputs.interleaveMode] || WINDING_INTERLEAVE_MODES.full;

  const mtlM = Math.max(0.015, (Number(inputs.meanTurnLengthMm) || 65) * 1e-3);
  const breadthM = Math.max(0.002, (Number(inputs.windowBreadthMm) || 8.0) * 1e-3);
  const insGapM = Math.max(5e-5, (Number(inputs.insulationGapMm) || 0.15) * 1e-3);
  const coreAreaM2 = Math.max(1e-5, (Number(inputs.coreAreaMm2) || 64) * 1e-6);
  const corePathM = Math.max(0.015, (Number(inputs.coreEffPathMm) || 42) * 1e-3);
  const muEff = Math.max(1, Number(inputs.coreMuEff) || 1800);
  const iRmsA = Math.max(0.1, Number(inputs.windingRmsAmps) || 8.0);

  const skinDepthM = Math.sqrt(rhoCu / (Math.PI * fHz * MU0));
  const skinDepthUm = skinDepthM * 1e6;
  const deltaRatio = hCuM / skinDepthM;
  const mActive = interleave.mFactor(layersPerWinding);

  const frActive = calcDowellFr(deltaRatio, mActive);
  const frSeparated = calcDowellFr(deltaRatio, layersPerWinding);
  const frHalf = calcDowellFr(deltaRatio, Math.max(1, Math.ceil(layersPerWinding / 2)));
  const frFull = calcDowellFr(deltaRatio, 1);

  const totalTurns = layersPerWinding * turnsPerLayer;
  const traceWidthM = Math.max(0.0004, (breadthM / turnsPerLayer) * 0.85);
  const rDcWindingOhm = (rhoCu * totalTurns * mtlM) / (traceWidthM * hCuM);
  const rAcWindingOhm = rDcWindingOhm * frActive;
  const windingLossW = iRmsA * iRmsA * rAcWindingOhm;

  // Magnetizing Inductance L_m = μ0 * μ_eff * N^2 * A_e / l_e
  const lmUh = ((MU0 * muEff * totalTurns * totalTurns * coreAreaM2) / corePathM) * 1e6;

  // Primary-referred Leakage Inductance (grouped baseline scaled by interleaving MMF^2 factor)
  const totalWindowH = layersPerWinding * 2 * (hCuM + insGapM);
  const lLeakGroupedH =
    ((MU0 * totalTurns * totalTurns * mtlM) / (3 * breadthM)) * (totalWindowH * 0.5 + insGapM);
  const lLeakNh = lLeakGroupedH * interleave.leakageMult * 1e9;
  const couplingK = Math.sqrt(Math.max(0, Math.min(0.99999, 1 - (lLeakNh * 1e-9) / Math.max(1e-9, lmUh * 1e-6))));

  // Inter-winding parasitic capacitance C_ps (scales with P-S interface count!)
  const erDiel = Math.max(2.2, Number(globalOpts.er) || 4.2);
  const overlapAreaM2 = mtlM * breadthM * 0.85;
  const cPsPf = ((EPS0 * erDiel * overlapAreaM2) / insGapM) * interleave.psInterfaces * 1e12;

  // Build exact winding sequence & Magnetomotive Force (MMF) stair-step profile for IEEE/NovaSolver diagram
  const windingSeq = [];
  if (interleave.id === 'full') {
    for (let i = 0; i < layersPerWinding; i++) windingSeq.push('P', 'S');
  } else if (interleave.id === 'half') {
    const half = Math.max(1, Math.ceil(layersPerWinding / 2));
    for (let i = 0; i < half; i++) windingSeq.push('P');
    for (let i = 0; i < half; i++) windingSeq.push('S');
    for (let i = half; i < layersPerWinding; i++) windingSeq.push('P');
    for (let i = half; i < layersPerWinding; i++) windingSeq.push('S');
  } else {
    for (let i = 0; i < layersPerWinding; i++) windingSeq.push('P');
    for (let i = 0; i < layersPerWinding; i++) windingSeq.push('S');
  }
  const mmfProfile = [];
  let cumMmf = 0;
  let peakMmfUnits = 0;
  for (let i = 0; i < windingSeq.length; i++) {
    const startMmf = cumMmf;
    cumMmf += windingSeq[i] === 'P' ? 1 : -1;
    if (Math.abs(cumMmf) > peakMmfUnits) peakMmfUnits = Math.abs(cumMmf);
    mmfProfile.push({
      layerIndex: i + 1,
      kind: windingSeq[i],
      mmfStart: startMmf,
      mmfEnd: cumMmf,
    });
  }

  // 20-point Frequency Sweep of Dowell F_R (Separated vs Half vs Interleaved)
  const dowellSweep = [];
  const fMinK = 50;
  const fMaxK = Math.max(2000, fKhz * 1.8);
  for (let i = 0; i < 20; i++) {
    const fk = fMinK * Math.pow(fMaxK / fMinK, i / 19);
    const del = hCuM / Math.sqrt(rhoCu / (Math.PI * fk * 1e3 * MU0));
    dowellSweep.push({
      fKhz: Number(fk.toFixed(0)),
      frSeparated: Number(calcDowellFr(del, layersPerWinding).toFixed(2)),
      frHalf: Number(calcDowellFr(del, Math.max(1, Math.ceil(layersPerWinding / 2))).toFixed(2)),
      frFull: Number(calcDowellFr(del, 1).toFixed(2)),
    });
  }

  // Overall status reflects active analysis mode
  let status = 'ok';
  let statusText = '';
  const recommendations = [];

  if (mode === 'Swiss-Cheese IR Drop') {
    if (irDropPct > maxDropPct || webMerged) {
      status = 'critical';
      statusText = webMerged
        ? `CRITICAL: Anti-Pads Merge (Web ${ligamentWebMm.toFixed(2)} mm) — Power Plane Cut!`
        : `CRITICAL: DC IR Drop ${irDropMv.toFixed(1)} mV (${irDropPct.toFixed(2)}% > ${maxDropPct}% budget)`;
    } else if (irDropPct > maxDropPct * 0.75 || webCurrentDensityAMm2 > 45 || peakViaCurrentA > 2.2) {
      status = 'warn';
      statusText = `WARN: IR Drop ${irDropMv.toFixed(1)} mV (${irDropPct.toFixed(2)}%) · Web J=${webCurrentDensityAMm2.toFixed(0)} A/mm²`;
    } else {
      statusText = `PASS: DC IR Drop ${irDropMv.toFixed(1)} mV (${irDropPct.toFixed(2)}% ≤ ${maxDropPct}%) · R=${rTotalPdnMohm.toFixed(2)} mΩ`;
    }
    if (swissCheesePenalty > 2.2) {
      recommendations.push(
        `Swiss-cheese BGA anti-pad perforation increases plane resistance by ${swissCheesePenalty.toFixed(2)}× (web ${ligamentWebMm.toFixed(2)} mm). Shrink anti-pads or add a parallel power plane.`
      );
    }
    if (peakViaCurrentA > 2.0) {
      recommendations.push(
        `Crowding factor ${crowdingRatio.toFixed(2)}× drives ${peakViaCurrentA.toFixed(2)} A through nearest power vias. Distribute vias symmetrically across the BGA core.`
      );
    }
    if (recommendations.length === 0) {
      recommendations.push(`Clean PDN DC margin (${irDropMv.toFixed(1)} mV / ${irDropPct.toFixed(2)}%) with ${parallelPlanes}× ${planeCuOz} oz copper plane(s).`);
    }
  } else {
    if (frActive > 4.0) {
      status = 'critical';
      statusText = `CRITICAL: Dowell F_R = ${frActive.toFixed(2)}× (${windingLossW.toFixed(2)} W Cu loss) — Interleave Windings!`;
    } else if (frActive > 2.0 || couplingK < 0.95) {
      status = 'warn';
      statusText = `WARN: F_R = ${frActive.toFixed(2)}× (Δ=${deltaRatio.toFixed(2)}) · k=${couplingK.toFixed(4)} · L_lk=${lLeakNh.toFixed(0)} nH`;
    } else {
      statusText = `PASS: Dowell F_R = ${frActive.toFixed(2)}× · L_lk = ${lLeakNh.toFixed(1)} nH · k = ${couplingK.toFixed(4)}`;
    }
    if (inputs.interleaveMode !== 'full' && frActive > 1.8) {
      recommendations.push(
        `Switching to Fully Interleaved (P-S-P-S) cuts Dowell F_R from ${frActive.toFixed(2)}× to ${frFull.toFixed(2)}× and lowers leakage inductance ~11× (watch C_ps common-mode rise).`
      );
    }
    if (deltaRatio > 1.3) {
      recommendations.push(
        `Copper thickness ${(hCuM * 1e6).toFixed(0)} µm exceeds skin depth δ=${skinDepthUm.toFixed(0)} µm (Δ=${deltaRatio.toFixed(2)}). Thinner parallel layers reduce proximity loss.`
      );
    }
    if (recommendations.length === 0) {
      recommendations.push(`Optimal planar magnetics: Δ=${deltaRatio.toFixed(2)} (≤ 1.3), F_R=${frActive.toFixed(2)}×, k=${couplingK.toFixed(4)}.`);
    }
  }

  return {
    analysisMode: mode,
    tempC,
    // Sub-Engine A (IR Drop)
    railVoltageV: vRail,
    maxIrDropPct: maxDropPct,
    loadCurrentAmps: iLoad,
    rSheetMohmSq,
    bgaPitchMm,
    antipadDiamMm,
    ligamentWebMm,
    webMerged,
    porosityPct: porosity * 100,
    swissCheesePenalty,
    rPlaneMohm: rPlaneTotalOhm * 1000,
    rViaArrayMohm: rViaArrayOhm * 1000,
    rTotalPdnMohm,
    irDropMv,
    irDropPct,
    planeDropMv,
    viaDropMv,
    jouleLossW,
    crowdingRatio,
    avgViaCurrentA,
    peakViaCurrentA,
    webCurrentDensityAMm2,
    parallelPlanes,
    planeCuOz,
    irSweep,
    // Sub-Engine B (Planar Transformer)
    switchingFreqKhz: fKhz,
    windingCopperOz: wCuOz,
    cuThickUm: hCuM * 1e6,
    skinDepthUm,
    deltaRatio,
    layersPerWinding,
    turnsPerLayer,
    totalTurns,
    interleaveMode: interleave.id,
    interleaveLabel: interleave.label,
    mActive,
    frActive,
    frSeparated,
    frHalf,
    frFull,
    rDcWindingMohm: rDcWindingOhm * 1000,
    rAcWindingMohm: rAcWindingOhm * 1000,
    windingLossW,
    lmUh,
    lLeakNh,
    couplingK,
    cPsPf,
    windingSeq,
    mmfProfile,
    peakMmfUnits,
    dowellSweep,
    recommendations,
    status,
    statusText,
  };
}
