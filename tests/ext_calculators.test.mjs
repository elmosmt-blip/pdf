import test from 'node:test';
import assert from 'node:assert/strict';

import {
  DEFAULT_GLOBAL_OPTIONS,
  fromDisplaySmallLen,
  toDisplaySmallLen,
  fromDisplayLargeLen,
  toDisplayLargeLen,
} from '../src/engine/units.js';
import {
  applyTrapezoidalEtch,
  calcConductorImpedance,
  calcDifferentialPairs,
  calcMinSpacing,
  calcExtStackupPlanner,
  buildDefaultStackupLayers,
  calcExtViaStitching,
  calcExtDfmMaskRing,
  calcExtLossRoughness,
  calcExtIecCreepage,
  calcExtStencilSpi,
  ROUGHNESS_FOIL_PRESETS,
  EXT_LLM_TOOL_SCHEMAS,
} from '../src/engine/calculators/index.js';
import { evalTransmissionImpedance } from '../src/engine/calculators/ext_stackup_planner.js';
import { MODULES, MODULE_MAP } from '../src/registry/modules.js';
import { buildModuleKpiSummary } from '../src/engine/kpiSummary.js';
import {
  encodeProjectHash,
  decodeProjectHash,
  captureDesignSnapshot,
  buildAbComparisonRows,
} from '../src/engine/projectState.js';

function approx(actual, expected, tol = 0.02, msg = '') {
  assert.ok(
    Number.isFinite(actual),
    `${msg} expected finite number, got ${actual}`
  );
  assert.ok(
    Math.abs(actual - expected) <= tol,
    `${msg} expected ${actual} to be within ±${tol} of ${expected}`
  );
}

function assertNoNonFiniteNumbers(obj, path = 'root') {
  if (typeof obj === 'number') {
    assert.ok(Number.isFinite(obj), `Non-finite number at ${path}: ${obj}`);
    return;
  }
  if (Array.isArray(obj)) {
    obj.forEach((v, i) => assertNoNonFiniteNumbers(v, `${path}[${i}]`));
    return;
  }
  if (obj && typeof obj === 'object') {
    for (const [k, v] of Object.entries(obj)) {
      if (v === null || v === undefined) continue;
      assertNoNonFiniteNumbers(v, `${path}.${k}`);
    }
  }
}

// ============================================================================
// 1. EXT-1: Stackup Builder & Impedance Planner
// ============================================================================
test('EXT-1 Stackup Planner: Bisection & Nelder-Mead inverse synthesis for 50Ω and 100Ω diff', () => {
  const layers4 = buildDefaultStackupLayers(4, 4.03, 0.015);
  assert.equal(layers4.filter((l) => l.type === 'Signal' || l.type === 'Plane').length, 4);

  // 50 Ω Microstrip via Bisection W
  const r50 = calcExtStackupPlanner(
    {
      layers: layers4,
      lineType: 'Microstrip',
      targetImpedance: 50,
      solveMode: 'solveW',
      prepregHeightMils: 4.8,
      widthMils: 8,
    },
    DEFAULT_GLOBAL_OPTIONS
  );
  assert.equal(r50.achievable, true);
  approx(r50.solvedImpedance, 50.0, 0.15, 'Microstrip 50Ω solveW');
  assert.ok(r50.errorPct < 0.3);
  assert.equal(r50.symmetry.isSymmetric, true);

  // 100 Ω Diff Microstrip via 2D Nelder-Mead (W & S)
  const rDiff = calcExtStackupPlanner(
    {
      layers: layers4,
      lineType: 'Diff Microstrip',
      targetImpedance: 100,
      solveMode: 'solveWS',
      prepregHeightMils: 4.8,
      widthMils: 5.5,
      spacingMils: 7.0,
    },
    DEFAULT_GLOBAL_OPTIONS
  );
  assert.equal(rDiff.achievable, true);
  approx(rDiff.solvedImpedance, 100.0, 0.5, 'Diff Microstrip 100Ω Nelder-Mead W+S');

  // 100 Ω Diff Stripline on 8-layer symmetric stackup
  const layers8 = buildDefaultStackupLayers(8, 3.8, 0.012);
  const rStrip = calcExtStackupPlanner(
    {
      layers: layers8,
      lineType: 'Diff Stripline',
      targetImpedance: 100,
      solveMode: 'solveW',
      prepregHeightMils: 5.0,
      widthMils: 4.5,
      spacingMils: 6.0,
    },
    DEFAULT_GLOBAL_OPTIONS
  );
  assert.equal(rStrip.copperLayerCount, 8);
  assert.equal(rStrip.symmetry.isSymmetric, true);
  assert.equal(rStrip.achievable, true);
  approx(rStrip.solvedImpedance, 100.0, 0.5, 'Diff Stripline 100Ω solveW');
});

test('EXT-1 Stackup Planner: Impossible target Z0, symmetry warp check & div-by-zero guards', () => {
  const layers4 = buildDefaultStackupLayers(4, 4.03, 0.015);

  // Impossible high target Z0 = 320 Ω
  const rImpossible = calcExtStackupPlanner(
    {
      layers: layers4,
      lineType: 'Microstrip',
      targetImpedance: 320,
      solveMode: 'solveW',
      prepregHeightMils: 4.0,
    },
    DEFAULT_GLOBAL_OPTIONS
  );
  assert.equal(rImpossible.achievable, false);
  assert.ok(rImpossible.warnings.some((w) => w.code === 'UNREACHABLE_TARGET_Z'));
  assertNoNonFiniteNumbers(rImpossible);

  // Deliberate asymmetric prepreg thickness -> warpage warning
  const asymLayers = structuredClone(layers4);
  asymLayers[1].thicknessMils = 12.0; // Top prepreg 12 mil vs bottom prepreg 4.8 mil
  const rAsym = calcExtStackupPlanner(
    { layers: asymLayers, lineType: 'Microstrip', targetImpedance: 50, solveMode: 'solveW' },
    DEFAULT_GLOBAL_OPTIONS
  );
  assert.equal(rAsym.symmetry.isSymmetric, false);
  assert.ok(rAsym.symmetry.asymmetricIndices.length >= 2);
  assert.ok(
    rAsym.warnings.some((w) => w.code === 'STACKUP_ASYMMETRY' || w.code === 'STACKUP_WARP_HIGH')
  );

  // Zero / negative edge-case guards
  const rEdge = calcExtStackupPlanner(
    {
      layers: [],
      lineType: 'Stripline',
      targetImpedance: 0,
      solveMode: 'solveWH',
      widthMils: 0,
      spacingMils: -2,
      prepregHeightMils: 0,
    },
    { ...DEFAULT_GLOBAL_OPTIONS, er: 0 }
  );
  assertNoNonFiniteNumbers(rEdge);
});

// ============================================================================
// 2. EXT-2: Return Path & Via Stitching Advisor
// ============================================================================
test('EXT-2 Via Stitching: λ/10–λ/20 pitch, stub quarter-wave resonance & backdrilling', () => {
  const opts = { ...DEFAULT_GLOBAL_OPTIONS, er: 4.0 };
  const r = calcExtViaStitching(
    {
      inputMode: 'frequency',
      freqGHz: 14.0,
      boardThicknessMils: 93,
      viaHoleMils: 10,
      viaPadMils: 20,
      antiPadMils: 36,
      stubLengthMils: 75,
      backdrillEnabled: false,
      stitchCount: 4,
      stitchRadiusMils: 20,
    },
    opts
  );

  // v = c / sqrt(4) = 1.499e8 m/s; λ @ 14 GHz = 10.71 mm = 421.5 mils -> λ/10 = 42.15 mils, λ/20 = 21.08 mils
  approx(r.pitchLambda10Mils, 42.15, 0.5, 'λ/10 pitch @ 14 GHz Er=4');
  approx(r.pitchLambda20Mils, 21.08, 0.3, 'λ/20 pitch @ 14 GHz Er=4');
  assert.equal(r.stitchCompliance, 'OPTIMAL (≤ λ/20)');

  // Quarter-wave stub resonance: v / (4 * 75 mil) ≈ 19.67 GHz <= 1.5 * 14 GHz (21 GHz) -> Backdrill REQUIRED
  approx(r.stubQuarterWaveGHz, 19.67, 0.25, 'Quarter-wave stub resonance');
  assert.equal(r.backdrillRecommendation, 'REQUIRED');
  assert.ok(r.returnInductanceNh > 0.05 && r.returnInductanceNh < 3.0);

  // Enabling backdrill with 8 mil residual pushes f_q > 180 GHz -> NONE
  const rBd = calcExtViaStitching(
    {
      inputMode: 'frequency',
      freqGHz: 14.0,
      boardThicknessMils: 93,
      viaHoleMils: 10,
      viaPadMils: 20,
      antiPadMils: 36,
      stubLengthMils: 75,
      backdrillEnabled: true,
      backdrillResidualMils: 8,
      stitchCount: 4,
      stitchRadiusMils: 20,
    },
    opts
  );
  assert.ok(rBd.stubQuarterWaveGHz > 150.0);
  assert.equal(rBd.backdrillRecommendation, 'NONE');

  // Rise time mode: tr = 70 ps -> f_knee = 0.35 / 70ps = 5.0 GHz
  const rTr = calcExtViaStitching({ inputMode: 'risetime', riseTimePs: 70 }, opts);
  approx(rTr.effectiveFreqGHz, 5.0, 0.05, 'Knee freq from 70 ps rise time');
});

test('EXT-2 Via Stitching: Div-by-zero & zero stitching via edge cases', () => {
  const rZero = calcExtViaStitching(
    {
      inputMode: 'risetime',
      riseTimePs: 0,
      freqGHz: 0,
      boardThicknessMils: 0,
      viaHoleMils: 0,
      viaPadMils: 0,
      antiPadMils: 0,
      stubLengthMils: 0,
      stitchCount: 0,
      stitchRadiusMils: 0,
    },
    { ...DEFAULT_GLOBAL_OPTIONS, er: 0 }
  );
  assertNoNonFiniteNumbers(rZero);
  assert.equal(rZero.stubQuarterWaveGHz, null);
  assert.ok(rZero.warnings.some((w) => w.code === 'NO_RETURN_VIA'));
});

// ============================================================================
// 3. EXT-3: Solder Mask & Annular Ring DFM Check
// ============================================================================
test('EXT-3 Mask & Annular Ring DFM: Exact mils + µm margins, OK/WARN/FAIL & tombstoning', () => {
  // Clean passing Class B geometry
  const rOk = calcExtDfmMaskRing({
    ipcClass: 'B',
    drillMils: 10,
    padMils: 20, // AR = 5.0 mil (limit 4.0) -> +1.0 mil OK
    maskExpansionMils: 2.0,
    minMaskWebMils: 3.5,
    padToPadGapMils: 12.0, // Web = 12 - 4 = 8.0 mil -> OK
    smdPackage: '0402',
    padImbalancePct: 8,
  });
  approx(rOk.annularRingMils, 5.0, 0.001, 'Annular ring mils');
  approx(rOk.annularRingUm, 127.0, 0.1, 'Annular ring µm');
  approx(rOk.maskWebMils, 8.0, 0.001, 'Mask web mils');
  approx(rOk.maskWebUm, 203.2, 0.1, 'Mask web µm');
  assert.equal(rOk.checks.find((c) => c.id === 'annular-ring').status, 'OK');
  assert.equal(rOk.checks.find((c) => c.id === 'mask-web').status, 'OK');
  for (const c of rOk.checks) {
    approx(c.actualUm, c.actualMils * 25.4, 0.05, `${c.id} actualUm`);
    approx(c.marginUm, c.marginMils * 25.4, 0.05, `${c.id} marginUm`);
  }

  // Drill breakout + gang-opened solder mask + high tombstoning imbalance on 01005
  const rFail = calcExtDfmMaskRing({
    ipcClass: 'A',
    drillMils: 12,
    padMils: 10, // Drill breakout -> AR = -1.0 mil -> FAIL
    maskExpansionMils: 3.0,
    minMaskWebMils: 4.0,
    padToPadGapMils: 5.0, // Web = -1.0 mil -> FAIL
    smdPackage: '01005',
    padImbalancePct: 85,
  });
  assert.equal(rFail.status, 'critical');
  assert.equal(rFail.checks.find((c) => c.id === 'annular-ring').status, 'FAIL');
  assert.equal(rFail.checks.find((c) => c.id === 'mask-web').status, 'FAIL');
  assert.equal(rFail.checks.find((c) => c.id === 'tombstoning').status, 'FAIL');

  // Extreme zero / negative inputs -> no NaN
  const rEdge = calcExtDfmMaskRing({
    ipcClass: 'Custom',
    drillMils: -5,
    padMils: 0,
    maskExpansionMils: -2,
    minMaskWebMils: 0,
    minAnnularRingMils: 0,
    padToPadGapMils: 0,
    padImbalancePct: 250,
  });
  assertNoNonFiniteNumbers(rEdge);
});

// ============================================================================
// 4. EXT-4: Skin Depth & Roughness Loss
// ============================================================================
test('EXT-4 Skin Depth & Roughness Loss: δ(f), α_total decomposition, HB vs Huray & sweep', () => {
  const base = {
    lineType: 'Microstrip',
    freqMinGHz: 0.5,
    freqMaxGHz: 20,
    selectedFreqGHz: 10.0,
    widthMils: 8.5,
    heightMils: 5.0,
    cuOz: 1.0,
    tanD: 0.014,
    lengthInches: 6.0,
  };

  // Huray model with RTF vs HVLP foil
  const rRtf = calcExtLossRoughness(
    { ...base, roughnessModel: 'Huray', ...ROUGHNESS_FOIL_PRESETS.RTF },
    DEFAULT_GLOBAL_OPTIONS
  );
  const rHvlp = calcExtLossRoughness(
    { ...base, roughnessModel: 'Huray', ...ROUGHNESS_FOIL_PRESETS.HVLP },
    DEFAULT_GLOBAL_OPTIONS
  );

  // Skin depth of copper at 10 GHz (~42°C) ≈ 0.68 µm
  approx(rRtf.skinDepthUm, 0.68, 0.06, 'Copper skin depth @ 10 GHz');
  // α_total = α_cond,smooth * K_rough + α_diel
  approx(
    rRtf.alphaTotalDbPerIn,
    rRtf.alphaCondSmoothDbPerIn * rRtf.kRough + rRtf.alphaDielDbPerIn,
    1e-6,
    'α_total exact decomposition'
  );
  // Unit conversion dB/m vs dB/in
  approx(rRtf.alphaTotalDbPerM, rRtf.alphaTotalDbPerIn / 0.0254, 1e-4, 'dB/m vs dB/in');
  // Smoother HVLP foil must exhibit lower roughness factor & lower total loss than RTF
  assert.ok(rHvlp.kRough < rRtf.kRough, 'HVLP K_rough < RTF K_rough');
  assert.ok(rHvlp.totalLossDb < rRtf.totalLossDb, 'HVLP total loss < RTF total loss');
  assert.equal(rRtf.sweepData.length, 25);

  // Hammerstad-Bekkedahl model sanity (bounded in [1, 2])
  const rHb = calcExtLossRoughness(
    { ...base, roughnessModel: 'Hammerstad-Bekkedahl', rqUm: 1.8 },
    DEFAULT_GLOBAL_OPTIONS
  );
  assert.ok(rHb.kRough > 1.4 && rHb.kRough <= 2.0, 'HB K_rough in (1.4, 2.0]');

  // Extreme edge-case guards
  const rEdge = calcExtLossRoughness(
    {
      lineType: 'Stripline',
      freqMinGHz: 0,
      freqMaxGHz: -1,
      selectedFreqGHz: 0,
      widthMils: 0,
      heightMils: 0,
      cuOz: 0,
      tanD: 0,
      roughnessModel: 'Huray',
      hurayRadiusUm: 0,
      huraySurfaceRatio: -5,
      lengthInches: 0,
    },
    { ...DEFAULT_GLOBAL_OPTIONS, er: 0 }
  );
  assertNoNonFiniteNumbers(rEdge);
});

// ============================================================================
// 5. Imperial <-> Metric Round-Trip & LLM Tool Schemas Registry Check
// ============================================================================
test('Imperial <-> Metric conversion invariance & LLM JSON schemas for all 4 extension modules', () => {
  // Small length round-trip (mils <-> mm)
  for (const mils of [3.5, 8.0, 19.0, 62.0]) {
    const mm = toDisplaySmallLen(mils, 'Metric');
    const back = fromDisplaySmallLen(mm, 'Metric');
    approx(back, mils, 1e-9, `mils->mm->mils (${mils})`);
  }
  // Large length round-trip (in <-> cm)
  for (const inches of [1.5, 6.0, 12.0]) {
    const cm = toDisplayLargeLen(inches, 'Metric');
    const back = fromDisplayLargeLen(cm, 'Metric');
    approx(back, inches, 1e-9, `in->cm->in (${inches})`);
  }

  // Metric vs Imperial globalOpts must yield identical physical answers in all 6 extension calculators
  const extIds = [
    'ext-stackup-planner',
    'ext-via-stitching',
    'ext-dfm-mask-ring',
    'ext-loss-roughness',
    'ext-iec-creepage',
    'ext-stencil-spi',
  ];
  for (const id of extIds) {
    const mod = MODULE_MAP[id];
    assert.ok(mod, `Module ${id} registered in MODULE_MAP`);
    assert.ok(mod.llmSchema, `Module ${id} exposes llmSchema`);
    assert.equal(mod.llmSchema.inputSchema.type, 'object');
    assert.equal(mod.llmSchema.outputSchema.type, 'object');

    const resImp = mod.calculator(mod.defaultInputs, { ...DEFAULT_GLOBAL_OPTIONS, units: 'Imperial' });
    const resMet = mod.calculator(mod.defaultInputs, { ...DEFAULT_GLOBAL_OPTIONS, units: 'Metric' });
    assertNoNonFiniteNumbers(resImp, `${id}.imperial`);
    assertNoNonFiniteNumbers(resMet, `${id}.metric`);
    assert.equal(resImp.status, resMet.status, `${id} status invariant across Imperial/Metric`);
  }

  assert.equal(EXT_LLM_TOOL_SCHEMAS.length, 11);
  assert.equal(MODULES.length, 30);
});

test('EXT Modern 2026 Compliance: Symmetric Prepreg(H) Mirroring, Diff Stripline Sync & Dedicated SMD Gap', () => {
  const g = DEFAULT_GLOBAL_OPTIONS;

  // 1. EXT-1 Prepreg(H) optimization mirrors thickness symmetrically -> preserves IPC-6012 LOW warp risk
  const rSymH = calcExtStackupPlanner(
    {
      ...MODULE_MAP['ext-stackup-planner'].defaultInputs,
      solveMode: 'solveWH',
      targetImpedance: 65,
    },
    g
  );
  assert.equal(rSymH.symmetry.warpRisk, 'LOW', 'Prepreg(H) solver mirrors opposite prepreg layer symmetrically');
  const topPP = rSymH.layers[1];
  const botPP = rSymH.layers[rSymH.layers.length - 2];
  approx(topPP.thicknessMils, botPP.thicknessMils, 1e-6, 'Mirrored outer prepreg layers stay identical');

  // 2. EXT-1 Diff Stripline matches Differential Pairs module identically (zero discrepancy)
  const dpSl = MODULE_MAP['differential-pairs'].calculator(
    { topology: 'Edge-Coupled Stripline', widthMils: 7, spacingMils: 7, heightMils: 5 },
    g
  );
  const extSl = evalTransmissionImpedance({
    lineType: 'Diff Stripline',
    W: 7,
    S: 7,
    H1: 5,
    H2: 5,
    T: 2.1,
    er: 4.6,
    freqMHz: 1000,
  });
  approx(extSl.z, dpSl.zDiff, 1e-6, 'EXT-1 Diff Stripline Zdiff === Differential Pairs Zdiff');

  // 3. EXT-3 separates adjacent via/pad gap (mask web) from IPC-7351B SMD inner pad gap (tombstoning)
  const rSep = calcExtDfmMaskRing({
    ipcClass: 'B',
    drillMils: 10,
    padMils: 19,
    maskExpansionMils: 2.0,
    minMaskWebMils: 3.5,
    padToPadGapMils: 7.5, // tight via/adj gap -> mask web 3.5 mil
    smdPackage: '0402',
    smdPadGapMils: 16.0, // nominal IPC-7351B 0402 inner gap -> OK tombstoning
    padImbalancePct: 10,
  });
  approx(rSep.maskWebMils, 3.5, 1e-6, 'Mask web computed from padToPadGapMils');
  approx(rSep.smdPadGapMils, 16.0, 1e-6, 'SMD tombstoning uses dedicated smdPadGapMils');
  assert.equal(rSep.checks.find((c) => c.id === 'tombstoning').status, 'OK');
});

// ============================================================================
// 6. Sprint 1 (v5.1): Stackup Alternation, Etch Factor, 3σ Tolerance, tempRefMode, IPC-9592B & Project State
// ============================================================================
test('v5.1 Core Polish: Strict P-C-P alternation across 4L-20L, Trapezoidal Etch, 3σ Tolerance, tempRefMode & IPC-9592B', () => {
  // 1. Strict Prepreg/Core alternation & mirror symmetry for all even layer counts 4L..20L
  for (const n of [4, 6, 8, 10, 12, 16, 20]) {
    const layers = buildDefaultStackupLayers(n, 4.03, 0.015);
    const diel = layers.filter((l) => l.type === 'Prepreg' || l.type === 'Core');
    assert.equal(diel.length, n - 1, `${n}L dielectric count`);
    for (let i = 0; i < diel.length; i++) {
      const expected = i % 2 === 0 ? 'Prepreg' : 'Core';
      assert.equal(diel[i].type, expected, `${n}L dielectric[${i}] must be ${expected}`);
    }
    const r = calcExtStackupPlanner({ layers, lineType: 'Microstrip', targetImpedance: 50 }, DEFAULT_GLOBAL_OPTIONS);
    assert.equal(r.symmetry.isSymmetric, true, `${n}L default stackup must be 100% mirror symmetric`);
  }

  // 2. Trapezoidal Etch Factor (IPC-A-600G) & 3σ RSS Impedance Tolerance
  const e0 = applyTrapezoidalEtch(10, 1.4, 0);
  assert.equal(e0.etchFactor, 0);
  approx(e0.wEffMils, 10, 1e-9);

  const e25 = applyTrapezoidalEtch(10, 1.4, 2.5);
  assert.equal(e25.etchFactor, 2.5);
  approx(e25.wTopMils, 10 - (2 * 1.4) / 2.5, 1e-6, 'W_top = W_bot - 2*T/EF');
  approx(e25.wEffMils, 0.5 * (e25.wBottomMils + e25.wTopMils), 1e-6, 'W_eff trapezoidal average');

  const ciRect = calcConductorImpedance(
    { topology: 'Microstrip', widthMils: 10, heightMils: 6, freqMHz: 1000, targetZ0: 50, etchFactor: 0 },
    DEFAULT_GLOBAL_OPTIONS
  );
  const ciTrap = calcConductorImpedance(
    { topology: 'Microstrip', widthMils: 10, heightMils: 6, freqMHz: 1000, targetZ0: 50, etchFactor: 2.5 },
    DEFAULT_GLOBAL_OPTIONS
  );
  assert.ok(ciTrap.z0 > ciRect.z0 + 1.0, 'Trapezoidal etch narrows top trace and raises Z0');
  const t3 = ciTrap.tolerance3Sigma;
  assert.ok(t3.zWcMin <= t3.z3SigmaMin && t3.z3SigmaMin < t3.zNom);
  assert.ok(t3.zNom < t3.z3SigmaMax && t3.z3SigmaMax <= t3.zWcMax);
  const shareSum = t3.sensitivities.reduce((acc, s) => acc + s.sharePct, 0);
  approx(shareSum, 100.0, 0.2, '3σ sensitivity variance shares sum to 100%');

  const dpTrap = calcDifferentialPairs(
    { topology: 'Edge-Coupled Microstrip', widthMils: 7, spacingMils: 7, heightMils: 5, etchFactor: 3.0 },
    DEFAULT_GLOBAL_OPTIONS
  );
  assert.ok(dpTrap.etchInfo.etchFactor > 0 && dpTrap.tolerance3Sigma.tol3SigmaPct > 0);

  // 3. EXT-4 tempRefMode: ambient vs operating copper temperature
  const lossOp = calcExtLossRoughness({ selectedFreqGHz: 10, tempRefMode: 'operating' }, DEFAULT_GLOBAL_OPTIONS);
  const lossAmb = calcExtLossRoughness({ selectedFreqGHz: 10, tempRefMode: 'ambient' }, DEFAULT_GLOBAL_OPTIONS);
  approx(lossAmb.tempC, DEFAULT_GLOBAL_OPTIONS.ambientTempC, 1e-6);
  approx(lossOp.tempC, DEFAULT_GLOBAL_OPTIONS.ambientTempC + DEFAULT_GLOBAL_OPTIONS.tempRiseC, 1e-6);
  assert.ok(lossOp.alphaCondRoughDbPerIn > lossAmb.alphaCondRoughDbPerIn, 'Higher operating Cu temp increases conductor loss');

  // 4. IPC-9592B 100 V transition note
  const spLow = calcMinSpacing({ standard: 'IPC-9592B', voltagePeak: 80, category: 'B2', altitudeM: 0, actualSpacingMils: 20 });
  const spHi = calcMinSpacing({ standard: 'IPC-9592B', voltagePeak: 250, category: 'B2', altitudeM: 0, actualSpacingMils: 40 });
  assert.equal(spLow.ipc9592Regime, 'low-voltage');
  assert.equal(spHi.ipc9592Regime, 'hv-linear');
  assert.ok(spLow.ipc9592RegimeNote.includes('≤ 100 V'));
  assert.ok(spHi.ipc9592RegimeNote.includes('> 100 V'));

  // 5. #cfg= URL hash round-trip & A/B snapshot diff
  const hash = encodeProjectHash({
    activeModuleId: 'ext-iec-creepage',
    activeInputs: { workingVoltageVrms: 630, altitudeM: 5000 },
    globalOpts: { units: 'Metric', er: 4.2 },
  });
  assert.ok(hash.startsWith('#cfg='));
  const validIds = new Set(MODULES.map((m) => m.id));
  const dec = decodeProjectHash(hash, validIds);
  assert.equal(dec.activeModuleId, 'ext-iec-creepage');
  assert.equal(dec.activeInputs.workingVoltageVrms, 630);
  assert.equal(dec.globalOpts.units, 'Metric');
  assert.equal(decodeProjectHash('#cfg=!!!not-valid-base64!!!', validIds), null);
  assert.equal(decodeProjectHash('#cfg=eyJtIjoibm90LWEtbW9kdWxlIn0', validIds), null);

  const snapA = captureDesignSnapshot({
    label: 'A',
    moduleMeta: MODULE_MAP['conductor-impedance'],
    inputs: { widthMils: 10, etchFactor: 0 },
    globalOpts: DEFAULT_GLOBAL_OPTIONS,
    result: ciRect,
    kpiSummary: buildModuleKpiSummary(MODULE_MAP['conductor-impedance'], { widthMils: 10 }, ciRect, DEFAULT_GLOBAL_OPTIONS),
  });
  const snapB = captureDesignSnapshot({
    label: 'B',
    moduleMeta: MODULE_MAP['conductor-impedance'],
    inputs: { widthMils: 10, etchFactor: 2.5 },
    globalOpts: DEFAULT_GLOBAL_OPTIONS,
    result: ciTrap,
    kpiSummary: buildModuleKpiSummary(MODULE_MAP['conductor-impedance'], { widthMils: 10, etchFactor: 2.5 }, ciTrap, DEFAULT_GLOBAL_OPTIONS),
  });
  const diff = buildAbComparisonRows(snapA, snapB);
  const zRow = diff.resultDiffs.find((r) => r.key === 'z0');
  assert.ok(zRow && zRow.changed && zRow.delta > 1.0, 'A/B diff accurately reports positive Z0 delta');
});

// ============================================================================
// 7. EXT-5: IEC 60664-1 / IEC 62368-1 Creepage, Clearance & HV Air Slots
// ============================================================================
test('EXT-5 IEC Creepage & Air Slots: Tables F.1/F.2/F.4/A.2, IEC 62368-1 Table 10, Slot X & Coating', () => {
  // 1. 230 Vrms OVC II Reinforced, 400 Vrms working, PD2, Material Group IIIa (IEC 60664-1 <= 2000 m)
  const r230 = calcExtIecCreepage({
    standardMode: 'IEC 60664-1',
    mainsVoltageVrms: 230,
    workingVoltageVrms: 400,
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
  });
  assert.equal(r230.baseImpulseV, 2500);
  assert.equal(r230.effectiveImpulseV, 4000, 'Reinforced advances 2.5 kV -> 4.0 kV');
  approx(r230.requiredClearanceMm, 3.0, 0.01, 'Table F.2 Case A 4 kV = 3.00 mm');
  approx(r230.requiredCreepageMm, 8.0, 0.01, 'Table F.4 400V PD2 IIIa Reinforced = 2 × 4.0 = 8.00 mm');
  assert.equal(r230.minSlotWidthXMm, 1.0, 'PD2 minimum slot width X = 1.0 mm');
  assert.equal(r230.slotCountsForCreepage, true);
  approx(r230.actualClearanceMm, 5.0, 1e-6, 'Air slot NEVER increases air clearance');
  assert.ok(r230.actualCreepageMm > 8.0, '14mm slot around 6mm pad gives > 8.0mm creepage');
  assert.equal(r230.clearancePass, true);
  assert.equal(r230.creepagePass, true);
  assert.equal(r230.status, 'ok');

  // 2. High-altitude 5000 m IEC 62368-1 Table 10 (230 V OVC II Reinforced = 3.60 mm × 1.48 = 5.328 mm)
  const rAlt = calcExtIecCreepage({
    standardMode: 'IEC 62368-1',
    mainsVoltageVrms: 230,
    workingVoltageVrms: 250,
    overvoltageCategory: 'II',
    insulationType: 'Reinforced',
    pollutionDegree: 2,
    materialGroup: 'IIIa',
    altitudeM: 5000,
    conductorGapMm: 6.0,
    barrierType: 'None',
  });
  approx(rAlt.altitudeFactor, 1.48, 0.005, 'Table A.2 altitude factor at 5000 m = 1.48×');
  approx(rAlt.requiredClearanceMm, 3.6 * 1.48, 0.02, 'IEC 62368-1 230V OVC II Reinf @ 5000m = 5.33 mm');
  assert.ok(rAlt.requiredCreepageMm >= rAlt.requiredClearanceMm, 'Creepage >= Clearance invariant');

  // 3. Narrow Air Slot W < X (0.8 mm < 1.0 mm for PD2) -> Bridged by pollution!
  const rNarrow = calcExtIecCreepage({
    standardMode: 'IEC 60664-1',
    mainsVoltageVrms: 230,
    workingVoltageVrms: 400,
    overvoltageCategory: 'II',
    insulationType: 'Reinforced',
    pollutionDegree: 2,
    materialGroup: 'IIIa',
    conductorGapMm: 5.0,
    padLengthMm: 6.0,
    barrierType: 'Air Slot (Through-Cutout)',
    slotWidthMm: 0.8,
    slotLengthMm: 14.0,
  });
  assert.equal(rNarrow.slotCountsForCreepage, false);
  approx(rNarrow.actualCreepageMm, 5.0, 1e-6, 'Slot narrower than X is bridged -> no creepage gain');
  assert.ok(rNarrow.warnings.some((w) => w.code === 'SLOT_NARROWER_THAN_X'));

  // 4. Conformal coating IEC 60664-3 reduces PD3 -> PD1, whereas standard solder mask does not
  const rMask = calcExtIecCreepage({
    workingVoltageVrms: 400,
    pollutionDegree: 3,
    surfaceCoating: 'Bare / Standard Solder Mask',
  });
  const rCoat = calcExtIecCreepage({
    workingVoltageVrms: 400,
    pollutionDegree: 3,
    surfaceCoating: 'IEC 60664-3 Conformal Coat (PD1)',
  });
  assert.equal(rMask.effectivePd, 3);
  assert.equal(rCoat.effectivePd, 1);
  assert.ok(rCoat.requiredCreepageMm < rMask.requiredCreepageMm);
  assert.equal(r230.voltageSweep.length, 21);

  // 5. Extreme edge-case guards -> no NaN
  assertNoNonFiniteNumbers(
    calcExtIecCreepage({
      mainsVoltageVrms: 0,
      workingVoltageVrms: 0,
      altitudeM: 12000,
      conductorGapMm: 0,
      slotWidthMm: -1,
      slotLengthMm: 0,
    })
  );
});

// ============================================================================
// 8. EXT-6: SMT Stencil Aperture, Paste Volume & 3D SPI (IPC-7525B / J-STD-005)
// ============================================================================
test('EXT-6 SMT Stencil & 3D SPI: AR/Aspect, 5-Ball Powder Rule, QFN Window-Pane & Step Keepout', () => {
  // 1. Standard 0.5mm QFP rectangle: W=0.25, L=0.60, T=0.12 mm -> AR = 0.15 / (1.70*0.12) = 0.7353
  const rQfp = calcExtStencilSpi({
    apertureShape: 'Rectangle',
    apertureWidthMm: 0.25,
    apertureLengthMm: 0.60,
    stencilThicknessMm: 0.12,
    stencilTech: 'Laser Stainless Steel',
    powderType: 'Auto',
  });
  approx(rQfp.areaRatio, 0.25 * 0.6 / (2 * (0.25 + 0.6) * 0.12), 1e-4, 'Rectangle AR exact');
  approx(rQfp.aspectRatio, 0.25 / 0.12, 1e-4, 'Aspect ratio W/T exact');
  assert.equal(rQfp.arPass, true);
  assert.equal(rQfp.aspectPass, true);
  assert.equal(rQfp.fiveBallPass, true);
  assert.ok(rQfp.transferEfficiencyPct > 80 && rQfp.transferEfficiencyPct < 100);
  approx(rQfp.theoreticalVolumeNl, 0.25 * 0.6 * 0.12 * 1000, 1e-4, 'Theoretical paste volume nL');
  assert.equal(rQfp.arCurve.length, 20);

  // 2. Fine 0.4mm BGA Circle D=0.24, T=0.10 -> AR = 0.24/(4*0.10) = 0.60 -> FAILS Laser SS (0.66), PASSES Nano-Coated (0.55)
  const rBgaSs = calcExtStencilSpi({
    apertureShape: 'Circle',
    apertureWidthMm: 0.24,
    stencilThicknessMm: 0.10,
    stencilTech: 'Laser Stainless Steel',
    powderType: 'Type 3', // min 225 µm -> OK for 240 µm (5.33 balls)
  });
  approx(rBgaSs.areaRatio, 0.60, 1e-4, 'Circle AR = D / (4*T) = 0.60');
  assert.equal(rBgaSs.arPass, false);
  assert.ok(rBgaSs.warnings.some((w) => w.code === 'AREA_RATIO_FAIL'));

  const rBgaNano = calcExtStencilSpi({
    apertureShape: 'Circle',
    apertureWidthMm: 0.24,
    stencilThicknessMm: 0.10,
    stencilTech: 'Laser + Nano-Coated',
    powderType: 'Auto',
  });
  assert.equal(rBgaNano.arPass, true);

  // 3. J-STD-005 5-Ball Rule violation: 0.18 mm (180 µm) with Type 3 (max 45 µm -> min 225 µm)
  const r5BallFail = calcExtStencilSpi({
    apertureShape: 'Rectangle',
    apertureWidthMm: 0.18,
    apertureLengthMm: 0.30,
    stencilThicknessMm: 0.08,
    stencilTech: 'Laser + Nano-Coated',
    powderType: 'Type 3',
  });
  assert.equal(r5BallFail.fiveBallPass, false);
  assert.ok(r5BallFail.warnings.some((w) => w.code === 'FIVE_BALL_RULE_FAIL'));
  assert.equal(r5BallFail.recommendedPowder, 'Type 5', '180 µm recommends Type 5 (min 125 µm)');

  // 4. QFN-32 Window-Pane thermal pad (4.5×4.5 mm, 2×2 grid, 0.35 mm web) -> 50-75% coverage, low voiding
  const rQfn = calcExtStencilSpi({
    apertureShape: 'QFN Window-Pane',
    apertureWidthMm: 4.5,
    apertureLengthMm: 4.5,
    stencilThicknessMm: 0.12,
    qfnGridX: 2,
    qfnGridY: 2,
    qfnWebWidthMm: 0.35,
    qfnEdgeMarginMm: 0.25,
    qfnTargetCoveragePct: 64,
  });
  assert.ok(rQfn.qfnWindow !== null);
  assert.ok(rQfn.qfnWindow.actualCoveragePct >= 50 && rQfn.qfnWindow.actualCoveragePct <= 75);
  assert.equal(rQfn.qfnWindow.voidingRisk, 'LOW');

  // 5. Step-Down Stencil analysis (fine 0.24mm circle vs 0.15mm coarse pad foil)
  const rStep = calcExtStencilSpi({
    apertureShape: 'Circle',
    apertureWidthMm: 0.24,
    stencilThicknessMm: 0.10,
    stencilTech: 'Laser Stainless Steel',
    enableStepCheck: true,
    coarsePadTargetThicknessMm: 0.15,
    availableKeepoutMm: 1.2, // tighter than required K1 >= 1.5mm!
  });
  assert.equal(rStep.stepAnalysis.stepNeeded, true);
  assert.ok(rStep.stepAnalysis.requiredK1Mm >= 1.5);
  assert.equal(rStep.stepAnalysis.keepoutPass, false);
  assert.ok(rStep.warnings.some((w) => w.code === 'STEP_KEEPOUT_VIOLATION'));

  // 6. Extreme edge cases -> zero NaN
  assertNoNonFiniteNumbers(
    calcExtStencilSpi({
      apertureShape: 'Home-Plate',
      apertureWidthMm: 0,
      apertureLengthMm: -1,
      stencilThicknessMm: 0,
    })
  );
});

// ============================================================================
// 9. Global All-30-Module KPI Summary & Zero-NaN Smoke Verification
// ============================================================================
test('All 30 registered modules execute cleanly and emit valid KPI summaries', () => {
  assert.equal(MODULES.length, 30);
  for (const mod of MODULES) {
    const res = mod.calculator(mod.defaultInputs, DEFAULT_GLOBAL_OPTIONS);
    // Allow intentional Infinity for open-circuit heatsink parallel path when heatsink is disabled
    const sanitized =
      mod.id === 'thermal'
        ? {
            ...res,
            rHeatsinkSaCW: res.rHeatsinkSaCW === Infinity ? 999999 : res.rHeatsinkSaCW,
            rHeatsinkBranchCW: res.rHeatsinkBranchCW === Infinity ? 999999 : res.rHeatsinkBranchCW,
          }
        : res;
    assertNoNonFiniteNumbers(sanitized, `${mod.id}.result`);
    const kpi = buildModuleKpiSummary(mod, mod.defaultInputs, res, DEFAULT_GLOBAL_OPTIONS, '.');
    assert.ok(kpi && kpi.primary && kpi.secondary && kpi.release, `${mod.id} KPI summary complete`);
    assert.ok(kpi.primary.value && !String(kpi.primary.value).includes('NaN'), `${mod.id} primary KPI valid`);
    assert.ok(kpi.secondary.value && !String(kpi.secondary.value).includes('NaN'), `${mod.id} secondary KPI valid`);
  }
});
