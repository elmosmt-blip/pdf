// ============================================================================
// Sprint 4 (v8.0) Verification Suite:
//   - EXT-10: EMI / EMC Slot Antenna, Return-Path Discontinuity & Shield Can
//   - EXT-11: Power Plane DC IR Drop ("Swiss-Cheese") & Planar Transformer
//   - Exact Published Ott (2009) & Dowell (1966) Numerical Oracles
//   - 30-Module / 6-Domain / 11-Schema Registry & Zero-NaN Guards
// ============================================================================
import test from 'node:test';
import assert from 'node:assert/strict';

import {
  calcExtEmiSlotShield,
  evalApertureSeDb,
  evalSolidBarrierSeDb,
  calcExtIrPlanarMag,
  calcDowellFr,
  EXT_LLM_TOOL_SCHEMAS,
} from '../src/engine/calculators/index.js';
import { DEFAULT_GLOBAL_OPTIONS } from '../src/engine/units.js';
import { MODULES, MODULE_IDS, DOMAIN_CATEGORIES } from '../src/registry/modules.js';
import { buildModuleKpiSummary } from '../src/engine/kpiSummary.js';

function assertNear(actual, expected, tol, label) {
  assert.ok(
    Number.isFinite(actual) && Math.abs(actual - expected) <= tol,
    `${label}: expected ${expected} ± ${tol}, got ${actual}`
  );
}

// ----------------------------------------------------------------------------
// 1. Registry & 30-Module / 6-Domain / 11-LLM-Schema Synchronization
// ----------------------------------------------------------------------------
test('v8.0+ Registry covers all 31 modules across 6 domains and 12 LLM schemas', () => {
  assert.equal(MODULES.length, 31);
  assert.equal(EXT_LLM_TOOL_SCHEMAS.length, 12);
  assert.equal(DOMAIN_CATEGORIES.length, 6);
  const mapped = DOMAIN_CATEGORIES.flatMap((c) => c.moduleIds);
  assert.equal(mapped.length, 31, 'Every module mapped exactly once across 6 domains');
  assert.equal(new Set(mapped).size, MODULE_IDS.length, 'No duplicate IDs in domains');
});

// ----------------------------------------------------------------------------
// 2. EXT-10: Ott (2009) Waveguide-Below-Cutoff Aperture SE Exact Oracles
// ----------------------------------------------------------------------------
test('EXT-10 Aperture SE matches published Ott (2009) waveguide-below-cutoff oracles', () => {
  // Oracle 1: 100 mm slot, 1.5 mm wall, N=1 @ 200 MHz -> base 17.50 dB + depth 0.41 dB = 17.91 dB
  const o1 = evalApertureSeDb({
    fHz: 200e6,
    maxDimM: 0.1,
    wallM: 0.0015,
    count: 1,
    isCircular: false,
  });
  assertNear(o1.depthTermDb, 0.41, 0.02, '100 mm slot / 1.5 mm wall depth term (dB)');
  assertNear(o1.seApertureDb, 17.91, 0.05, '100 mm slot @ 200 MHz total SE (dB)');

  // Oracle 2: 10 mm thin slot @ 1 GHz -> 23.5 dB
  const o2 = evalApertureSeDb({
    fHz: 1e9,
    maxDimM: 0.01,
    wallM: 0.0,
    count: 1,
    isCircular: false,
  });
  assertNear(o2.seApertureDb, 23.52, 0.05, '10 mm slot @ 1 GHz SE (dB)');

  // Oracle 3: 5 mm gap @ 2.4 GHz (~21.9 dB) & 5.8 GHz (~14.3 dB)
  const o3a = evalApertureSeDb({ fHz: 2.4e9, maxDimM: 0.005, wallM: 0.0, count: 1 });
  const o3b = evalApertureSeDb({ fHz: 5.8e9, maxDimM: 0.005, wallM: 0.0, count: 1 });
  assertNear(o3a.seApertureDb, 21.93, 0.08, '5 mm gap @ 2.4 GHz SE (dB)');
  assertNear(o3b.seApertureDb, 14.27, 0.08, '5 mm gap @ 5.8 GHz SE (dB)');

  // Multi-aperture scaling: N=100 reduces SE by exactly 20 dB (-10*log10(100))
  const oN1 = evalApertureSeDb({ fHz: 500e6, maxDimM: 0.01, wallM: 0.0005, count: 1 });
  const oN100 = evalApertureSeDb({ fHz: 500e6, maxDimM: 0.01, wallM: 0.0005, count: 100 });
  assertNear(oN1.seApertureDb - oN100.seApertureDb, 20.0, 0.05, '100 equal apertures = -20 dB');

  // Half-wave resonant slot (L = lambda/2 = 150 mm @ 1 GHz) collapses to 0 dB
  const oRes = evalApertureSeDb({ fHz: 1e9, maxDimM: 0.15, wallM: 0.001, count: 1 });
  assert.equal(oRes.seApertureDb, 0, 'Half-wave slot SE collapses to 0 dB');
});

test('EXT-10 Return-Path Split, Stitching Capacitor Shunt & CISPR 32 Margins', () => {
  const base = {
    emiStandard: 'cispr32-b-3m',
    evalFreqMhz: 300,
    slotLengthMm: 35,
    slotWidthMm: 1.5,
    traceHeightMils: 5.0,
    traceLengthMm: 50,
    signalCurrentMa: 15,
    commonModeCurrentUa: 10,
    cableLengthM: 1.0,
    hasStitchCap: false,
    stitchCapNf: 10,
    stitchCapEslNh: 1.0,
    stitchCapEsrOhm: 0.04,
    shieldMaterial: 'nickel-silver',
    shieldWallMm: 0.25,
    apertureShape: 'Rectangular Slot',
    apertureMaxDimMm: 10,
    apertureCount: 1,
  };

  const rOpen = calcExtEmiSlotShield(base, DEFAULT_GLOBAL_OPTIONS);
  const rCap = calcExtEmiSlotShield({ ...base, hasStitchCap: true }, DEFAULT_GLOBAL_OPTIONS);

  assert.ok(rOpen.radiationSurgeRawDb > 3, 'Split plane produces significant radiation surge');
  assert.ok(
    rCap.radiationSurgeEffectiveDb < rOpen.radiationSurgeEffectiveDb,
    'Stitching cap reduces effective split radiation surge'
  );
  assert.ok(rCap.stitchReductionDb > 0, 'Positive dB reduction from stitching cap');
  assert.equal(rOpen.freqSweep.length, 30, '30-point frequency sweep');
  for (const pt of rOpen.freqSweep) {
    assert.ok(
      Number.isFinite(pt.eDmDbUvM) && Number.isFinite(pt.eCmDbUvM) && Number.isFinite(pt.limitDbUvM),
      'CISPR/FCC emission-vs-limit sweep points are finite'
    );
  }

  // Solid barrier SE should exceed aperture SE for typical shield cans with mm-scale openings
  const b = evalSolidBarrierSeDb({ fHz: 500e6, wallM: 0.00025, sigmaRel: 0.06, muRel: 1.0 });
  assert.ok(b.barrierSeDb > 100, 'Solid nickel-silver 0.25 mm wall > 100 dB at 500 MHz');

  // Class A limit is 10 dB higher than Class B at 3 m
  const rClassA = calcExtEmiSlotShield({ ...base, emiStandard: 'cispr32-a-3m' }, DEFAULT_GLOBAL_OPTIONS);
  assertNear(rClassA.limitDbUvM - rOpen.limitDbUvM, 10.0, 1e-6, 'Class A vs Class B limit delta');
});

// ----------------------------------------------------------------------------
// 3. EXT-11: Dowell (1966) Exact Numerical Oracles & Interleaving Physics
// ----------------------------------------------------------------------------
test('EXT-11 Dowell F_R matches published NovaSolver / Dowell (1966) numerical oracles', () => {
  // Using rho = 1.72e-8 Ohm*m -> delta(500 kHz) = 93.3 um, delta(1 MHz) = 66.0 um
  const d500_70 = 70 / 93.3;
  assertNear(calcDowellFr(d500_70, 4), 1.55, 0.04, '500 kHz, 70 um Cu, m=4');
  assertNear(calcDowellFr(d500_70, 2), 1.13, 0.03, '500 kHz, 70 um Cu, m=2');
  assertNear(calcDowellFr(d500_70, 1), 1.03, 0.02, '500 kHz, 70 um Cu, m=1');

  const d500_140 = 140 / 93.3;
  assertNear(calcDowellFr(d500_140, 4), 8.38, 0.15, '500 kHz, 140 um Cu, m=4');
  assertNear(calcDowellFr(d500_140, 2), 2.78, 0.06, '500 kHz, 140 um Cu, m=2');
  assertNear(calcDowellFr(d500_140, 1), 1.38, 0.04, '500 kHz, 140 um Cu, m=1');

  const d1000_140 = 140 / 66.0;
  assertNear(calcDowellFr(d1000_140, 4), 20.7, 0.35, '1 MHz, 140 um Cu, m=4');
  assertNear(calcDowellFr(d1000_140, 2), 5.77, 0.12, '1 MHz, 140 um Cu, m=2');
  assertNear(calcDowellFr(d1000_140, 1), 2.04, 0.06, '1 MHz, 140 um Cu, m=1');

  // Extreme low & high Δ numerical stability (no NaN / Infinity)
  assertNear(calcDowellFr(0, 4), 1.0, 1e-9, 'DC limit Δ=0 -> F_R=1');
  assert.ok(Number.isFinite(calcDowellFr(30, 4)) && calcDowellFr(30, 4) > 30, 'Large-Δ asymptotic guard');
});

test('EXT-11 Planar Transformer interleaving collapses L_lk ~11x and raises C_ps', () => {
  const base = {
    analysisMode: 'Planar Transformer',
    switchingFreqKhz: 500,
    windingCopperOz: 4.0, // ~140 um
    layersPerWinding: 4,
    turnsPerLayer: 2,
    meanTurnLengthMm: 65,
    windowBreadthMm: 8.0,
    insulationGapMm: 0.15,
    coreAreaMm2: 64,
    coreEffPathMm: 42,
    coreMuEff: 1800,
    windingRmsAmps: 8.0,
  };
  const rSep = calcExtIrPlanarMag({ ...base, interleaveMode: 'separated' }, DEFAULT_GLOBAL_OPTIONS);
  const rHalf = calcExtIrPlanarMag({ ...base, interleaveMode: 'half' }, DEFAULT_GLOBAL_OPTIONS);
  const rFull = calcExtIrPlanarMag({ ...base, interleaveMode: 'full' }, DEFAULT_GLOBAL_OPTIONS);

  assert.ok(rSep.frActive > rHalf.frActive && rHalf.frActive > rFull.frActive, 'F_R drops with interleaving');
  assertNear(rSep.lLeakNh / rFull.lLeakNh, 1 / 0.091, 0.25, 'Full interleaving cuts L_lk ~11x');
  assert.ok(rFull.cPsPf > rHalf.cPsPf && rHalf.cPsPf > rSep.cPsPf, 'Interleaving increases C_ps');
  assert.ok(rFull.couplingK > rSep.couplingK, 'Interleaving improves magnetic coupling k');
  assert.equal(rFull.dowellSweep.length, 20, '20-point Dowell frequency sweep');
  assert.equal(rSep.peakMmfUnits, 4, 'PPPPSSSS peak MMF = 4 NI');
  assert.equal(rHalf.peakMmfUnits, 2, 'PPSSPPSS peak MMF = 2 NI');
  assert.equal(rFull.peakMmfUnits, 1, 'PSPSPSPS peak MMF = 1 NI');
  assert.equal(rFull.windingSeq.join(''), 'PSPSPSPS', 'Full interleave winding sequence');
  assert.equal(rFull.mmfProfile.length, 8, 'MMF stair-step profile covers all 8 winding layers');
  assert.equal(rFull.mmfProfile[0].mmfStart, 0, 'Ampere window boundary starts at 0 NI');
  assert.equal(rFull.mmfProfile[7].mmfEnd, 0, 'Ampere window boundary closes back to 0 NI');
});

// ----------------------------------------------------------------------------
// 4. EXT-11: Swiss-Cheese Power Plane DC IR Drop & Via Crowding Physics
// ----------------------------------------------------------------------------
test('EXT-11 Swiss-Cheese PDN DC IR Drop responds monotonically to anti-pad, planes & merging', () => {
  const base = {
    analysisMode: 'Swiss-Cheese IR Drop',
    railVoltageV: 1.0,
    maxIrDropPct: 3.0,
    loadCurrentAmps: 40,
    planeLengthMm: 35,
    planeWidthMm: 20,
    planeCopperOz: 1.0,
    parallelPlanes: 2,
    bgaPitchMm: 0.8,
    antipadDiamMm: 0.4,
    perforatedFracPct: 50,
    powerViaCount: 16,
    viaDrillMm: 0.25,
    viaPlatingUm: 25,
    viaLengthMm: 1.2,
  };

  const rSmallAp = calcExtIrPlanarMag(base, DEFAULT_GLOBAL_OPTIONS);
  const rLargeAp = calcExtIrPlanarMag({ ...base, antipadDiamMm: 0.68 }, DEFAULT_GLOBAL_OPTIONS);
  const rMerged = calcExtIrPlanarMag({ ...base, antipadDiamMm: 0.80 }, DEFAULT_GLOBAL_OPTIONS);
  const r4Planes = calcExtIrPlanarMag({ ...base, parallelPlanes: 4 }, DEFAULT_GLOBAL_OPTIONS);

  assert.ok(rLargeAp.swissCheesePenalty > rSmallAp.swissCheesePenalty, 'Larger anti-pads increase Swiss-cheese penalty');
  assert.ok(rLargeAp.irDropMv > rSmallAp.irDropMv, 'Larger anti-pads increase DC IR drop');
  assert.ok(rLargeAp.webCurrentDensityAMm2 > rSmallAp.webCurrentDensityAMm2, 'Narrower copper web raises J_web');
  assert.equal(rMerged.webMerged, true, 'Anti-pad >= BGA pitch triggers merged-void alert');
  assert.equal(rMerged.status, 'critical', 'Merged anti-pads trigger CRITICAL status');
  assertNear(rSmallAp.rPlaneMohm / r4Planes.rPlaneMohm, 2.0, 0.02, 'Doubling parallel planes halves plane R');
  assert.ok(rSmallAp.crowdingRatio > 1.0, 'Non-uniform via array current crowding > 1.0');
  assert.equal(rSmallAp.irSweep.length, 19, '19-point anti-pad IR drop sweep');
});

// ----------------------------------------------------------------------------
// 5. Imperial <-> Metric Invariance, KPI Summary & Zero-NaN Edge Guards
// ----------------------------------------------------------------------------
test('EXT-10 & EXT-11 maintain Imperial/Metric invariance, valid KPI summaries & zero-NaN edge guards', () => {
  for (const modId of ['ext-emi-slot-shield', 'ext-ir-planar-mag']) {
    const mod = MODULES.find((m) => m.id === modId);
    assert.ok(mod, `Module ${modId} registered`);

    const rImp = mod.calculator(mod.defaultInputs, { ...DEFAULT_GLOBAL_OPTIONS, units: 'Imperial' });
    const rMet = mod.calculator(mod.defaultInputs, { ...DEFAULT_GLOBAL_OPTIONS, units: 'Metric' });

    const kpiImp = buildModuleKpiSummary(mod, mod.defaultInputs, rImp, { ...DEFAULT_GLOBAL_OPTIONS, units: 'Imperial' });
    const kpiMet = buildModuleKpiSummary(mod, mod.defaultInputs, rMet, { ...DEFAULT_GLOBAL_OPTIONS, units: 'Metric' });
    assert.ok(kpiImp.primary?.value && kpiMet.primary?.value, `${modId} KPI summary valid`);

    for (const [k, v] of Object.entries(rImp)) {
      if (typeof v === 'number') {
        assert.ok(Number.isFinite(v), `${modId}.${k} finite (Imperial)`);
        assertNear(v, rMet[k], 1e-6, `${modId}.${k} Imperial/Metric invariant`);
      }
    }
  }

  // Zero-input adversarial edge-case guard
  const edgeEmi = calcExtEmiSlotShield({ evalFreqMhz: 0, slotLengthMm: 0, apertureMaxDimMm: 0 }, {});
  const edgeIr = calcExtIrPlanarMag({ analysisMode: 'Swiss-Cheese IR Drop', loadCurrentAmps: 0, bgaPitchMm: 0 }, {});
  const edgeMag = calcExtIrPlanarMag({ analysisMode: 'Planar Transformer', switchingFreqKhz: 0, layersPerWinding: 0 }, {});
  for (const res of [edgeEmi, edgeIr, edgeMag]) {
    for (const [k, v] of Object.entries(res)) {
      if (typeof v === 'number') {
        assert.ok(Number.isFinite(v), `Edge guard ${k} finite (got ${v})`);
      }
    }
  }
});
