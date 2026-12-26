// ============================================================================
// EXT-10: EMI / EMC Slot Antenna, Return-Path Discontinuity & Shield Can (v8.0)
// Standards: CISPR 32 / FCC Part 15 Class A & B, Ott (2009) Ch. 6 Waveguide-Below-Cutoff,
//            Schelkunoff Plane-Wave Shielding Effectiveness
// ============================================================================
import { MIL_TO_MM } from '../units.js';

const C0 = 299792458; // m/s
const MU0 = 4 * Math.PI * 1e-7; // H/m
const SIGMA_CU = 5.8e7; // S/m

export const SHIELD_MATERIALS = {
  'nickel-silver': {
    id: 'nickel-silver',
    label: 'Nickel Silver (CuNi18Zn20 · Std Shield Can)',
    sigmaRel: 0.06, // ~3.5e6 S/m
    muRel: 1.0,
  },
  'tin-steel': {
    id: 'tin-steel',
    label: 'Tin-Plated Cold-Rolled Steel (Magnetic Shield)',
    sigmaRel: 0.10,
    muRel: 200.0,
  },
  copper: {
    id: 'copper',
    label: 'Copper / Brass (High-Conductivity RF Can)',
    sigmaRel: 1.0,
    muRel: 1.0,
  },
  aluminum: {
    id: 'aluminum',
    label: 'Aluminum 5052 / 6061 Enclosure',
    sigmaRel: 0.61,
    muRel: 1.0,
  },
};

export const EMI_LIMIT_STANDARDS = {
  'cispr32-b-3m': {
    id: 'cispr32-b-3m',
    label: 'CISPR 32 / FCC Part 15 Class B (3 m Residential)',
    distM: 3,
    limitDbUvM: (fMhz) => (fMhz < 230 ? 40.0 : fMhz <= 1000 ? 47.0 : 54.0),
  },
  'cispr32-a-3m': {
    id: 'cispr32-a-3m',
    label: 'CISPR 32 / FCC Part 15 Class A (3 m Industrial)',
    distM: 3,
    limitDbUvM: (fMhz) => (fMhz < 230 ? 50.0 : fMhz <= 1000 ? 57.0 : 60.0),
  },
  'cispr32-b-10m': {
    id: 'cispr32-b-10m',
    label: 'CISPR 32 Class B (10 m Standard Chamber)',
    distM: 10,
    limitDbUvM: (fMhz) => (fMhz < 230 ? 30.0 : fMhz <= 1000 ? 37.0 : 44.0),
  },
};

export const EXT_EMI_SLOT_SHIELD_SCHEMA = {
  name: 'calc_ext_emi_slot_shield',
  description:
    'CISPR 32 / FCC Part 15 EMI Slot Antenna resonance, return-path split-plane radiation surge, stitching capacitor bridge impedance, and Schelkunoff + waveguide-below-cutoff Shield Can SE.',
  inputSchema: {
    type: 'object',
    properties: {
      emiStandard: { type: 'string', enum: Object.keys(EMI_LIMIT_STANDARDS) },
      evalFreqMhz: { type: 'number', minimum: 10, maximum: 12000 },
      slotLengthMm: { type: 'number', minimum: 1, maximum: 250 },
      slotWidthMm: { type: 'number', minimum: 0.1, maximum: 25 },
      traceHeightMils: { type: 'number', minimum: 1.5, maximum: 60 },
      traceLengthMm: { type: 'number', minimum: 5, maximum: 300 },
      signalCurrentMa: { type: 'number', minimum: 0.1, maximum: 500 },
      commonModeCurrentUa: { type: 'number', minimum: 0.1, maximum: 5000 },
      cableLengthM: { type: 'number', minimum: 0.1, maximum: 3.0 },
      hasStitchCap: { type: 'boolean' },
      stitchCapNf: { type: 'number', minimum: 0.1, maximum: 1000 },
      stitchCapEslNh: { type: 'number', minimum: 0.2, maximum: 10 },
      stitchCapEsrOhm: { type: 'number', minimum: 0.005, maximum: 2 },
      shieldMaterial: { type: 'string', enum: Object.keys(SHIELD_MATERIALS) },
      shieldWallMm: { type: 'number', minimum: 0.08, maximum: 5.0 },
      apertureShape: { type: 'string', enum: ['Rectangular Slot', 'Circular Vent Hole'] },
      apertureMaxDimMm: { type: 'number', minimum: 0.5, maximum: 150 },
      apertureCount: { type: 'integer', minimum: 1, maximum: 500 },
    },
    required: ['evalFreqMhz', 'slotLengthMm', 'apertureMaxDimMm'],
  },
};

/**
 * Compute Waveguide-Below-Cutoff Aperture Shielding Effectiveness (Ott 2009, Ch. 6)
 *   SE_ap = 20*log10(lambda / (2*L)) - 10*log10(N) + K*(t/L)*sqrt(1 - (f/fc)^2)
 */
export function evalApertureSeDb({
  fHz,
  maxDimM,
  wallM,
  count,
  isCircular = false,
}) {
  const f = Math.max(1e5, fHz);
  const lambdaM = C0 / f;
  const L = Math.max(1e-5, maxDimM);
  const fcHz = isCircular ? C0 / (1.706 * L) : C0 / (2 * L);
  const kDepth = isCircular ? 31.98 : 27.29;
  const nPenalty = 10 * Math.log10(Math.max(1, count));

  // Above half-wave aperture cutoff, small-aperture shielding collapses to 0 dB
  if (L >= lambdaM * 0.5) {
    return { seApertureDb: 0, fcHz, depthTermDb: 0, nPenaltyDb: nPenalty };
  }
  const baseSe = 20 * Math.log10(lambdaM / (2 * L));
  const depthTerm =
    f < fcHz ? kDepth * (wallM / L) * Math.sqrt(Math.max(0, 1 - (f / fcHz) ** 2)) : 0;
  const seApertureDb = Math.max(0, baseSe - nPenalty + depthTerm);
  return { seApertureDb, fcHz, depthTermDb: depthTerm, nPenaltyDb: nPenalty };
}

/**
 * Schelkunoff plane-wave solid metal barrier SE = R + A (dB)
 */
export function evalSolidBarrierSeDb({ fHz, wallM, sigmaRel, muRel }) {
  const f = Math.max(1e5, fHz);
  const sigma = Math.max(1e3, sigmaRel * SIGMA_CU);
  // Magnetic permeability rolls off above ~10 MHz in steel; model realistic HF drop gently
  const muEff = muRel > 1 ? 1 + (muRel - 1) / Math.sqrt(1 + (f / 2e7) ** 2) : 1.0;
  const deltaM = 1 / Math.sqrt(Math.PI * f * MU0 * muEff * sigma);
  const absorptionDb = 8.6858896 * (wallM / deltaM);
  const reflectionDb = Math.max(0, 168 - 10 * Math.log10((muEff * f) / Math.max(1e-4, sigmaRel)));
  return {
    barrierSeDb: absorptionDb + reflectionDb,
    absorptionDb,
    reflectionDb,
    skinDepthUm: deltaM * 1e6,
  };
}

export function calcExtEmiSlotShield(inputs, globalOpts = {}) {
  const std = EMI_LIMIT_STANDARDS[inputs.emiStandard] || EMI_LIMIT_STANDARDS['cispr32-b-3m'];
  const mat = SHIELD_MATERIALS[inputs.shieldMaterial] || SHIELD_MATERIALS['nickel-silver'];

  const fMhz = Math.max(10, Number(inputs.evalFreqMhz) || 500);
  const fHz = fMhz * 1e6;
  const er = Math.max(1.0, Number(globalOpts.er) || 4.2);
  // Effective permittivity for a PCB slot in a copper plane (half-air / half-FR4 for outer, full-FR4 for inner)
  const erSlotEff = (er + 1) * 0.5;

  const slotLengthMm = Math.max(1, Number(inputs.slotLengthMm) || 25);
  const slotWidthMm = Math.max(0.1, Number(inputs.slotWidthMm) || 1.0);
  const traceHeightMils = Math.max(1.5, Number(inputs.traceHeightMils) || 5.0);
  const traceHeightMm = traceHeightMils * MIL_TO_MM;
  const traceLengthMm = Math.max(5, Number(inputs.traceLengthMm) || 60);

  const iDmMa = Math.max(0.1, Number(inputs.signalCurrentMa) || 10);
  const iCmUa = Math.max(0.1, Number(inputs.commonModeCurrentUa) || 15);
  const cableLenM = Math.max(0.05, Number(inputs.cableLengthM) || 1.0);

  const hasStitchCap = Boolean(inputs.hasStitchCap);
  const cStitchF = Math.max(1e-12, (Number(inputs.stitchCapNf) || 10) * 1e-9);
  const eslH = Math.max(0.2e-9, (Number(inputs.stitchCapEslNh) || 1.2) * 1e-9);
  const esrOhm = Math.max(0.005, Number(inputs.stitchCapEsrOhm) || 0.05);

  const wallMm = Math.max(0.05, Number(inputs.shieldWallMm) || 0.25);
  const isCircular = inputs.apertureShape === 'Circular Vent Hole';
  const apMaxMm = Math.max(0.3, Number(inputs.apertureMaxDimMm) || 12);
  const apCount = Math.max(1, Math.round(Number(inputs.apertureCount) || 1));

  // 1. PCB Slot Antenna Resonance (Half-Wave Slot in Ground Plane)
  const slotResFreqMhz = (C0 / (2 * (slotLengthMm / 1000) * Math.sqrt(erSlotEff))) / 1e6;
  const lambdaAirMm = (C0 / fHz) * 1000;
  const lambdaDielMm = lambdaAirMm / Math.sqrt(er);
  const maxViaPitchMm = lambdaDielMm / 20; // λ/20 shield perimeter fence via spacing

  // 2. Return-Path Split Discontinuity: Loop Area, Inductance Jump & Radiation Surge
  const nomLoopAreaMm2 = traceLengthMm * traceHeightMm;
  // Worst-case crossing at slot center forces return current detour of L_slot/2 around end and back
  const detourPathMm = slotLengthMm;
  const splitExtraAreaMm2 = (slotLengthMm * 0.5) * Math.max(slotWidthMm, traceHeightMm * 2.5);
  const splitLoopAreaMm2 = nomLoopAreaMm2 + splitExtraAreaMm2;
  const loopAreaRatio = splitLoopAreaMm2 / Math.max(0.01, nomLoopAreaMm2);
  const radiationSurgeRawDb = 20 * Math.log10(Math.max(1, loopAreaRatio));

  // Detour loop inductance (~0.8 nH/mm for planar return loop detour around slot)
  const lDetourNh = detourPathMm * 0.65;
  const omega = 2 * Math.PI * fHz;
  const zDetourOhm = omega * (lDetourNh * 1e-9);

  // Stitching Capacitor Impedance & Shunt Mitigation across Split
  const xCap = omega * eslH - 1 / (omega * cStitchF);
  const zCapOhm = Math.hypot(esrOhm, xCap);
  const stitchSrfMhz = 1 / (2 * Math.PI * Math.sqrt(eslH * cStitchF)) / 1e6;
  // Current divider: fraction of return current still forced around slot = |Z_cap| / |Z_cap + Z_detour|
  const bypassFactor = hasStitchCap ? zCapOhm / Math.hypot(zCapOhm, zDetourOhm) : 1.0;
  const effectiveAreaRatio = 1 + (loopAreaRatio - 1) * bypassFactor;
  const radiationSurgeEffectiveDb = 20 * Math.log10(Math.max(1, effectiveAreaRatio));
  const stitchReductionDb = Math.max(0, radiationSurgeRawDb - radiationSurgeEffectiveDb);

  // 3. Far-Field Differential-Mode & Common-Mode Radiation Estimates (Ott 2009 / Paul EMC)
  // DM small loop: E_dm (V/m) = 1.316e-14 * I(A) * f(Hz)^2 * A(m^2) / r(m) (with ground reflection factor 2)
  const areaEffM2 = (nomLoopAreaMm2 * effectiveAreaRatio) * 1e-6;
  const eDmVm = (2 * 1.316e-14 * (iDmMa * 1e-3) * (fHz * fHz) * areaEffM2) / std.distM;
  const eDmDbUvM = 20 * Math.log10(Math.max(1e-9, eDmVm * 1e6));

  // CM monopole/cable: E_cm (V/m) = 1.257e-6 * I_cm(A) * f(Hz) * L_eff(m) / r(m) (capped at half-wave dipole L_eff <= lambda/2)
  const lEffM = Math.min(cableLenM, (C0 / fHz) * 0.5);
  const eCmVm = (2 * 1.257e-6 * (iCmUa * 1e-6) * fHz * lEffM) / std.distM;
  const eCmDbUvM = 20 * Math.log10(Math.max(1e-9, eCmVm * 1e6));

  const limitDbUvM = std.limitDbUvM(fMhz);
  const dominantEmDbUvM = Math.max(eDmDbUvM, eCmDbUvM);
  const emiMarginDb = limitDbUvM - dominantEmDbUvM;

  // 4. Shield Can Barrier & Aperture SE
  const barrier = evalSolidBarrierSeDb({
    fHz,
    wallM: wallMm / 1000,
    sigmaRel: mat.sigmaRel,
    muRel: mat.muRel,
  });
  const ap = evalApertureSeDb({
    fHz,
    maxDimM: apMaxMm / 1000,
    wallM: wallMm / 1000,
    count: apCount,
    isCircular,
  });
  const effectiveSeDb = Math.min(barrier.barrierSeDb, ap.seApertureDb);
  const apertureCutoffMhz = ap.fcHz / 1e6;
  // Max aperture length allowed to preserve >= 20 dB SE at fMhz
  const maxSlotFor20DbMm = (lambdaAirMm / 20) / Math.sqrt(apCount);

  // 5. 30-Point Logarithmic Frequency Sweep (30 MHz -> 6 GHz) for Recharts
  //    Includes BOTH Shielding Effectiveness SE(f) AND CISPR 32 / FCC Emission vs Limit Mask!
  const freqSweep = [];
  const fMin = 30;
  const fMax = Math.max(6000, fMhz * 1.4);
  for (let i = 0; i < 30; i++) {
    const fm = fMin * Math.pow(fMax / fMin, i / 29);
    const fh = fm * 1e6;
    const bSw = evalSolidBarrierSeDb({ fHz: fh, wallM: wallMm / 1000, sigmaRel: mat.sigmaRel, muRel: mat.muRel });
    const aSw = evalApertureSeDb({ fHz: fh, maxDimM: apMaxMm / 1000, wallM: wallMm / 1000, count: apCount, isCircular });

    // Evaluate frequency-dependent stitching shunt & DM / CM radiated fields vs CISPR 32 mask
    const omSw = 2 * Math.PI * fh;
    const zDetSw = omSw * (lDetourNh * 1e-9);
    const xCapSw = omSw * eslH - 1 / (omSw * cStitchF);
    const zCapSw = Math.hypot(esrOhm, xCapSw);
    const bypSw = hasStitchCap ? zCapSw / Math.hypot(zCapSw, zDetSw) : 1.0;
    const effAreaSwM2 = nomLoopAreaMm2 * (1 + (loopAreaRatio - 1) * bypSw) * 1e-6;
    // Harmonic envelope roll-off above ~300 MHz (-20 dB/dec realistic clock harmonic slope above corner)
    const harmRoll = 1 / Math.sqrt(1 + (fm / 450) ** 2);
    const eDmSw = 20 * Math.log10(Math.max(1e-9, ((2 * 1.316e-14 * (iDmMa * 1e-3) * harmRoll * (fh * fh) * effAreaSwM2) / std.distM) * 1e6));
    const lEffSw = Math.min(cableLenM, (C0 / fh) * 0.5);
    const eCmSw = 20 * Math.log10(Math.max(1e-9, ((2 * 1.257e-6 * (iCmUa * 1e-6) * harmRoll * fh * lEffSw) / std.distM) * 1e6));

    freqSweep.push({
      fMhz: Number(fm.toFixed(1)),
      seEffectiveDb: Number(Math.min(bSw.barrierSeDb, aSw.seApertureDb).toFixed(1)),
      seApertureDb: Number(aSw.seApertureDb.toFixed(1)),
      seBarrierDb: Number(Math.min(120, bSw.barrierSeDb).toFixed(1)),
      eDmDbUvM: Number(Math.max(0, eDmSw).toFixed(1)),
      eCmDbUvM: Number(Math.max(0, eCmSw).toFixed(1)),
      limitDbUvM: std.limitDbUvM(fm),
    });
  }

  let status = 'ok';
  let statusText = `PASS: Shield SE ${effectiveSeDb.toFixed(1)} dB · EMI Margin +${emiMarginDb.toFixed(1)} dB (${std.id.toUpperCase()})`;
  if (effectiveSeDb < 10 || emiMarginDb < 0 || Math.abs(fMhz - slotResFreqMhz) / slotResFreqMhz < 0.12) {
    status = 'critical';
    statusText =
      emiMarginDb < 0
        ? `CRITICAL: Exceeds ${std.id.toUpperCase()} by ${Math.abs(emiMarginDb).toFixed(1)} dB (CM ${eCmDbUvM.toFixed(1)} dBµV/m)`
        : effectiveSeDb < 10
        ? `CRITICAL: Aperture Leakage SE = ${effectiveSeDb.toFixed(1)} dB (< 10 dB @ ${fMhz} MHz)`
        : `CRITICAL: Eval Freq Near Slot Resonance (${slotResFreqMhz.toFixed(0)} MHz)`;
  } else if (effectiveSeDb < 20 || emiMarginDb < 6 || radiationSurgeEffectiveDb > 12) {
    status = 'warn';
    statusText = `WARN: SE ${effectiveSeDb.toFixed(1)} dB · Split Surge +${radiationSurgeEffectiveDb.toFixed(1)} dB`;
  }

  const recommendations = [];
  if (radiationSurgeEffectiveDb > 8) {
    recommendations.push(
      hasStitchCap
        ? `Split-plane crossing still causes +${radiationSurgeEffectiveDb.toFixed(1)} dB surge (cap SRF ${stitchSrfMhz.toFixed(0)} MHz). Route over solid GND plane or add parallel 100 pF + 10 nF low-ESL stitching caps.`
        : `Trace crossing ${slotLengthMm} mm plane split boosts loop radiation by +${radiationSurgeRawDb.toFixed(1)} dB. Re-route over continuous plane or bridge with low-ESL stitching cap.`
    );
  }
  if (effectiveSeDb < 20) {
    recommendations.push(
      `Shield aperture (${apMaxMm} mm × ${apCount}) limits SE to ${effectiveSeDb.toFixed(1)} dB at ${fMhz} MHz. Reduce max opening ≤ ${maxSlotFor20DbMm.toFixed(1)} mm or split slot into small circular vents.`
    );
  }
  if (eCmDbUvM > limitDbUvM - 6) {
    recommendations.push(
      `Common-mode cable radiation (${eCmDbUvM.toFixed(1)} dBµV/m) approaches ${limitDbUvM} dBµV/m limit. Add CM choke & 360° shield-to-chassis bond (no pigtails).`
    );
  }
  if (recommendations.length === 0) {
    recommendations.push(
      `Healthy EMC margin (+${emiMarginDb.toFixed(1)} dB) & Shield SE (${effectiveSeDb.toFixed(1)} dB). Keep shield fence GND via pitch ≤ ${maxViaPitchMm.toFixed(2)} mm (λ/20 in FR-4).`
    );
  }

  return {
    emiStandardLabel: std.label,
    evalFreqMhz: fMhz,
    slotLengthMm,
    slotWidthMm,
    slotResFreqMhz,
    lambdaAirMm,
    lambdaDielMm,
    maxViaPitchMm,
    nomLoopAreaMm2,
    splitLoopAreaMm2,
    loopAreaRatio,
    lDetourNh,
    radiationSurgeRawDb,
    radiationSurgeEffectiveDb,
    stitchReductionDb,
    stitchSrfMhz,
    zCapOhm,
    zDetourOhm,
    hasStitchCap,
    eDmDbUvM,
    eCmDbUvM,
    limitDbUvM,
    emiMarginDb,
    shieldMaterialLabel: mat.label,
    barrierSeDb: barrier.barrierSeDb,
    absorptionDb: barrier.absorptionDb,
    reflectionDb: barrier.reflectionDb,
    skinDepthUm: barrier.skinDepthUm,
    apertureSeDb: ap.seApertureDb,
    effectiveSeDb,
    apertureCutoffMhz,
    maxSlotFor20DbMm,
    apertureMaxDimMm: apMaxMm,
    apertureCount: apCount,
    isCircular,
    freqSweep,
    recommendations,
    status,
    statusText,
  };
}
