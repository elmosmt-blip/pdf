import test from 'node:test';
import assert from 'node:assert/strict';

import {
  DEFAULT_GLOBAL_OPTIONS,
  DEFAULT_PROGRAM_OPTIONS,
  IPC_6012F_COPPER_TABLES,
  SUBSTRATE_PRESETS,
  getIpc6012fFinishedCopper,
  getPlatingOption,
  getTotalCopperMils,
} from '../src/engine/units.js';
import { FAB_PRESETS, FAB_PRESET_MAP, buildFabPresetPatch } from '../src/engine/fabPresets.js';
import { parseExternalStackupFile } from '../src/engine/importers/stackupImporter.js';
import { exportIpc2581Xml } from '../src/engine/exporters/edaExporters.js';
import { calcExtStackupPlanner, analyzeStackupSymmetry } from '../src/engine/calculators/ext_stackup_planner.js';
import { calcExtDfmMaskRing, IPC_DFM_CLASSES, SOLDER_MASK_COLORS } from '../src/engine/calculators/ext_dfm_mask_ring.js';
import { calcExtViaStitching } from '../src/engine/calculators/ext_via_stitching.js';
import { calcViaProperties, calcPadstack, calcMechanical, calcMinSpacing } from '../src/engine/calculators/viasPadsMech.js';
import { calcConversion } from '../src/engine/calculators/circuitsConv.js';

function approx(actual, expected, tol, msg) {
  assert.ok(
    Math.abs(actual - expected) <= tol,
    `${msg}: got ${actual}, expected ${expected} (±${tol})`
  );
}

// ============================================================================
// P0-1: Fab Presets platingId='none' bug & substrate preset sync
// ============================================================================
test('Wave 1 P0-1: getPlatingOption("none") returns 0 mils and all 9 Fab Presets resolve outer copper & substrates', () => {
  assert.equal(getPlatingOption('none').mils, 0, 'legacy "none" maps to 0.0 mil Bare PCB');
  assert.equal(getPlatingOption('').mils, 0, 'empty string maps to 0.0 mil Bare PCB');
  assert.equal(getPlatingOption('Bare PCB').mils, 0, '"Bare PCB" maps to 0.0 mil');

  const subIds = new Set(SUBSTRATE_PRESETS.map((s) => s.id));
  for (const preset of FAB_PRESETS) {
    assert.ok(subIds.has(preset.substrate.substrateId), `${preset.id} substrate "${preset.substrate.substrateId}" exists in SUBSTRATE_PRESETS`);
    const patch = buildFabPresetPatch(preset.id);
    const totalCu = getTotalCopperMils({ ...DEFAULT_GLOBAL_OPTIONS, ...patch.globalPatch });
    if (preset.id === 'ipc-class3-6l-370hr') {
      approx(totalCu, 2.1, 0.01, 'IPC-6012F Class 3 (0.5oz start + 1oz plating = 2.1 mil)');
      assert.equal(preset.dfm.ipcClass, 'Class 3');
    } else {
      approx(totalCu, 1.4, 0.01, `${preset.id} finished 1 oz outer copper must be 1.4 mil (NOT doubled 2.8 mil)`);
    }
  }
});

// ============================================================================
// P0-2: EXT-3 separates IPC-2222 Levels (A/B/C) from IPC-6012F Classes (2/3)
//       + Color Mask Dam (LDI/Film) + Extended DFM 2024 checks
// ============================================================================
test('Wave 1 P0-2: EXT-3 separates IPC-2222 A/B/C from IPC-6012F Class 2/3, color mask dam & DFM 2024 checks', () => {
  assert.ok(IPC_DFM_CLASSES['Class 2'] && IPC_DFM_CLASSES['Class 3']);
  assert.ok(IPC_DFM_CLASSES['Class 3'].minAnnularRingMils > IPC_DFM_CLASSES['Class 2'].minAnnularRingMils);
  assert.ok(IPC_DFM_CLASSES['Class 3'].minAnnularRingMils > IPC_DFM_CLASSES.C.minAnnularRingMils);

  // Class 3 PTH needs ≥ 6.5 mil design AR; 5.0 mil AR passes Level B/C but FAILS Class 3!
  const c3Fail = calcExtDfmMaskRing({
    ipcClass: 'Class 3',
    holeFeature: 'PTH',
    drillMils: 10,
    padMils: 20, // AR = 5.0 mil < 6.5 mil Class 3 PTH
    padToPadGapMils: 14,
    maskExpansionMils: 1.5,
  });
  assert.equal(c3Fail.checks.find((c) => c.id === 'annular-ring').status, 'FAIL');
  assert.equal(c3Fail.teardropsRequired, true);
  assert.equal(c3Fail.minPthWallAvgUm, 25);
  assert.equal(c3Fail.minPthWallThinUm, 20);

  // Class 3 Via with 5.5 mil AR passes (pad=23, drill=10 -> AR=6.5 >= 5.5)
  const c3ViaPass = calcExtDfmMaskRing({
    ipcClass: 'Class 3',
    holeFeature: 'Via',
    drillMils: 10,
    padMils: 23, // AR = 6.5 mil >= 5.5 + 1.0 margin -> OK
    padToPadGapMils: 14,
    maskExpansionMils: 1.5,
    maskColor: 'Green',
    maskImaging: 'LDI',
  });
  assert.equal(c3ViaPass.checks.find((c) => c.id === 'annular-ring').status, 'OK');

  // White solder mask requires 7.0 mil dam (LDI); 5.0 mil web passes Green (4.0) but FAILS White (7.0)
  const greenWeb = calcExtDfmMaskRing({
    ipcClass: 'B',
    drillMils: 10,
    padMils: 20,
    padToPadGapMils: 9.0,
    maskExpansionMils: 2.0, // Web = 5.0 mil
    maskColor: 'Green',
    maskImaging: 'LDI',
  });
  const whiteWeb = calcExtDfmMaskRing({
    ipcClass: 'B',
    drillMils: 10,
    padMils: 20,
    padToPadGapMils: 9.0,
    maskExpansionMils: 2.0, // Web = 5.0 mil < 7.0 mil White min!
    maskColor: 'White',
    maskImaging: 'LDI',
  });
  assert.equal(greenWeb.checks.find((c) => c.id === 'mask-web').status, 'OK');
  assert.equal(whiteWeb.checks.find((c) => c.id === 'mask-web').status, 'FAIL');
  assert.equal(SOLDER_MASK_COLORS.White.minDamLdiMils, 7.0);

  // DFM 2024: 2 oz Cu requires ≥ 6 mil trace/space; 4 mil trace FAILS; silkscreen stroke 3 mil FAILS; drill-to-Cu 5 mil FAILS
  const dfmFail = calcExtDfmMaskRing({
    ipcClass: 'Class 2',
    drillMils: 10,
    padMils: 22,
    padToPadGapMils: 12,
    maskExpansionMils: 2,
    copperWeightOz: 2.0,
    traceWidthMils: 4.0,
    traceSpaceMils: 4.0,
    drillToCopperMils: 5.0,
    silkLineWidthMils: 3.0,
  });
  assert.equal(dfmFail.checks.find((c) => c.id === 'trace-cu-weight').status, 'FAIL');
  assert.equal(dfmFail.checks.find((c) => c.id === 'drill-clearance').status, 'FAIL');
  assert.equal(dfmFail.checks.find((c) => c.id === 'silkscreen-dfm').status, 'FAIL');
});

// ============================================================================
// P0-3 & P0-6: Stackup Importer emits cuOz + lossless Er/tanD & IPC-2581C IPC-4101 tol
// ============================================================================
test('Wave 1 P0-3 & P0-6: Importer emits cuOz (not copperOz), preserves Er/tanD, and IPC-2581C uses IPC-4101 Core ±10% / Prepreg ±15%', () => {
  const preset = FAB_PRESET_MAP['jlc-6l-3313'];
  const xml = exportIpc2581Xml({
    layers: preset.layers,
    globalOpts: DEFAULT_GLOBAL_OPTIONS,
    fabPreset: preset,
  });

  // Verify IPC-4101 Core ±10% vs Prepreg ±15% tolerances in exported XML
  const prepregMatch = xml.match(/<StackupLayer layerOrGroupRef="Prepreg_[^"]+" thickness="([0-9.]+)" tolPlus="([0-9.]+)"/);
  assert.ok(prepregMatch, 'Prepreg StackupLayer found in IPC-2581C XML');
  const ppThk = parseFloat(prepregMatch[1]);
  const ppTol = parseFloat(prepregMatch[2]);
  approx(ppTol / ppThk, 0.15, 0.002, 'Prepreg thickness tolerance must be ±15% (IPC-4101)');

  const coreMatch = xml.match(/<StackupLayer layerOrGroupRef="Core_[^"]+" thickness="([0-9.]+)" tolPlus="([0-9.]+)"/);
  assert.ok(coreMatch, 'Core StackupLayer found in IPC-2581C XML');
  const cThk = parseFloat(coreMatch[1]);
  const cTol = parseFloat(coreMatch[2]);
  approx(cTol / cThk, 0.10, 0.002, 'Core thickness tolerance must be ±10% (IPC-4101)');

  // Round-trip IPC-2581C XML -> cuOz present on every layer & Er preserved!
  const imported = parseExternalStackupFile(xml, 'jlc6l.xml');
  for (const l of imported.layers) {
    assert.ok(typeof l.cuOz === 'number', `Imported layer ${l.name} has numeric cuOz`);
    assert.equal(l.copperOz, undefined, `Legacy copperOz key removed from ${l.name}`);
  }
  const firstPrepreg = imported.layers.find((l) => l.type === 'Prepreg');
  approx(firstPrepreg.er, 4.1, 0.02, 'Prepreg Dk round-tripped cleanly via child <SpecRef>');
  approx(firstPrepreg.tanD, 0.02, 0.002, 'Prepreg Df round-tripped cleanly via child <SpecRef>');

  // Verify analyzeStackupSymmetry reads cuOz cleanly and also falls back to legacy copperOz if given
  const sym = analyzeStackupSymmetry(imported.layers);
  assert.equal(sym.isSymmetric, true, 'Imported symmetric 6L stackup remains symmetric');
  const asymLegacy = analyzeStackupSymmetry([
    { name: 'L1', type: 'Signal', thicknessMils: 2.8, copperOz: 2.0 },
    { name: 'C1', type: 'Core', thicknessMils: 40, er: 4.4 },
    { name: 'L2', type: 'Signal', thicknessMils: 1.4, copperOz: 1.0 },
  ]);
  assert.equal(asymLegacy.isSymmetric, false, 'Planner guard catches copperOz imbalance too');
});

// ============================================================================
// P0-4: Padstack IPC-2221B Table 9-1 Via + IPC-6012F Class 3 (≤8L / >8L)
// ============================================================================
test('Wave 1 P0-4: calcPadstack preserves PTH +28/+24/+20, upgrades Via to IPC-2221B Table 9-1 & IPC-6012F Class 3', () => {
  // PTH Class 2 backward compatibility
  const pthB = calcPadstack({ leadDiamMils: 28, densityLevel: 'Level B (Nominal)', holeType: 'PTH' }, DEFAULT_GLOBAL_OPTIONS);
  approx(pthB.padDiamMils - pthB.finishedHoleMils, 24.0, 0.01, 'PTH Level B remains +24 mil');

  // Via uses IPC-2221B Table 9-1 (c = 0.40 / 0.25 / 0.20 mm = 15.75 / 9.84 / 7.87 mil)
  const viaA = calcPadstack({ leadDiamMils: 10, densityLevel: 'Level A (Most)', holeType: 'Via' }, DEFAULT_GLOBAL_OPTIONS);
  const viaB = calcPadstack({ leadDiamMils: 10, densityLevel: 'Level B (Nominal)', holeType: 'Via' }, DEFAULT_GLOBAL_OPTIONS);
  const viaC = calcPadstack({ leadDiamMils: 10, densityLevel: 'Level C (Least)', holeType: 'Via' }, DEFAULT_GLOBAL_OPTIONS);
  approx(viaA.padDiamMils, 10 + 4 + 0.40 / 0.0254, 0.05, 'Via Level A = a + 2b + 0.40 mm');
  approx(viaB.padDiamMils, 10 + 4 + 0.25 / 0.0254, 0.05, 'Via Level B = a + 2b + 0.25 mm');
  approx(viaC.padDiamMils, 10 + 4 + 0.20 / 0.0254, 0.05, 'Via Level C = a + 2b + 0.20 mm');

  // IPC-6012F Class 3 Via enforces ≥5.5 mil AR (≤8L) and ≥6.5 mil AR (>8L) + teardrops
  const viaC3_4L = calcPadstack({ leadDiamMils: 10, densityLevel: 'Level C (Least)', holeType: 'Via', ipcClass: 'Class 3', layerCount: 4 }, DEFAULT_GLOBAL_OPTIONS);
  const viaC3_12L = calcPadstack({ leadDiamMils: 10, densityLevel: 'Level C (Least)', holeType: 'Via', ipcClass: 'Class 3', layerCount: 12 }, DEFAULT_GLOBAL_OPTIONS);
  assert.ok(viaC3_4L.actualAnnularRingMils >= 5.5 - 1e-6, 'Class 3 Via ≤8L AR ≥ 5.5 mil');
  assert.ok(viaC3_12L.actualAnnularRingMils >= 6.5 - 1e-6, 'Class 3 Via >8L AR ≥ 6.5 mil');
  assert.equal(viaC3_4L.teardropsRecommended, true);
});

// ============================================================================
// P0-5: Mechanical IPC-6012 31 mil cutoff, IPC-TM-650 2.4.22C Bow/Twist, 2.56 mil min diel
// ============================================================================
test('Wave 1 P0-5: calcMechanical enforces 31 mil tol cutoff, IPC-TM-650 2.4.22C feeler gauge, and 2.56 mil min dielectric', () => {
  // Thin 2L board (< 31 mil): ±3.0 mil fixed tolerance!
  const thin = calcMechanical(
    { boardLengthIn: 4, boardWidthIn: 3, layerCount: 2, coreThicknessMils: 20, prepregThicknessMils: 5 },
    { ...DEFAULT_GLOBAL_OPTIONS, baseCopperId: '1oz', platingId: 'Bare PCB' }
  );
  assert.ok(thin.totalThicknessMils < 31, 'Thin board is < 31 mil');
  approx(thin.thicknessTolMils, 3.0, 1e-6, 'IPC-6012 < 31 mil uses ±3.0 mil tolerance');

  // 35 mil board (between 31 and 39 mil!): must use ±10%, NOT old 39-mil ±12% bug!
  const mid = calcMechanical(
    { boardLengthIn: 4, boardWidthIn: 3, layerCount: 2, coreThicknessMils: 31, prepregThicknessMils: 5 },
    { ...DEFAULT_GLOBAL_OPTIONS, baseCopperId: '1oz', platingId: 'Bare PCB' }
  );
  assert.ok(mid.totalThicknessMils >= 31 && mid.totalThicknessMils < 39);
  approx(mid.thicknessTolPct, 10.0, 1e-6, 'IPC-6012 ≥ 31 mil uses ±10% tolerance');

  // IPC-TM-650 2.4.22C Go/No-Go Feeler Gauge formulas:
  //   RL = L * B / 100, RW = W * B / 100, Twist R = 2 * D * T / 100
  const smt = calcMechanical({ boardLengthIn: 4.0, boardWidthIn: 3.0, assemblyType: 'SMT' }, DEFAULT_GLOBAL_OPTIONS);
  const bga = calcMechanical({ boardLengthIn: 4.0, boardWidthIn: 3.0, assemblyType: 'Fine-Pitch / BGA' }, DEFAULT_GLOBAL_OPTIONS);
  const tht = calcMechanical({ boardLengthIn: 4.0, boardWidthIn: 3.0, assemblyType: 'Non-SMT / Through-Hole' }, DEFAULT_GLOBAL_OPTIONS);
  approx(smt.maxBowLengthMils, 30.0, 1e-6, 'SMT 0.75% Bow L on 4 in = 30 mil');
  approx(smt.maxBowWidthMils, 22.5, 1e-6, 'SMT 0.75% Bow W on 3 in = 22.5 mil');
  approx(smt.maxTwistMils, 75.0, 1e-6, 'IPC-TM-650 2.4.22C Twist = 2 * 5000 * 0.75% = 75 mil');
  approx(bga.bowTwistLimitPct, 0.50, 1e-6, 'Fine-Pitch/BGA uses 0.50%');
  approx(tht.bowTwistLimitPct, 1.50, 1e-6, 'Non-SMT uses 1.50%');

  // IPC-6012F 2.56 mil (65 µm) minimum pressed dielectric check
  const thinDiel = calcMechanical({ layerCount: 4, coreThicknessMils: 40, prepregThicknessMils: 2.2 }, DEFAULT_GLOBAL_OPTIONS);
  assert.equal(thinDiel.ipc6012fMinDielOk, false);
  assert.equal(thinDiel.status, 'warn');

  // EXT-1 Stackup Planner also flags IPC-6012F < 2.56 mil dielectric
  const ext1Thin = calcExtStackupPlanner(
    {
      layers: [
        { name: 'L1', type: 'Signal', thicknessMils: 1.4, cuOz: 1, er: 1, tanD: 0 },
        { name: 'PP1', type: 'Prepreg', thicknessMils: 2.2, cuOz: 0, er: 4.1, tanD: 0.02 },
        { name: 'L2', type: 'Plane', thicknessMils: 0.7, cuOz: 0.5, er: 1, tanD: 0 },
        { name: 'Core', type: 'Core', thicknessMils: 40, cuOz: 0, er: 4.4, tanD: 0.02 },
        { name: 'L3', type: 'Plane', thicknessMils: 0.7, cuOz: 0.5, er: 1, tanD: 0 },
        { name: 'PP2', type: 'Prepreg', thicknessMils: 2.2, cuOz: 0, er: 4.1, tanD: 0.02 },
        { name: 'L4', type: 'Signal', thicknessMils: 1.4, cuOz: 1, er: 1, tanD: 0 },
      ],
      targetImpedance: 50,
      optimizeTarget: 'Width (W)',
    },
    DEFAULT_GLOBAL_OPTIONS,
    DEFAULT_PROGRAM_OPTIONS
  );
  assert.ok(ext1Thin.warnings.some((w) => w.code === 'IPC6012F_MIN_DIELECTRIC'));
});

// ============================================================================
// P0-7 + Backdrill DFM + CAF Advisory
// ============================================================================
test('Wave 1 P0-7, Backdrill DFM & CAF: IPC-6012F Tables 3-17/3-18 exact lookup, backdrill bit/antipad & CAF check', () => {
  assert.ok(IPC_6012F_COPPER_TABLES.length >= 8);

  // Exact official IPC-6012F Table 3-17 (internal) & Table 3-18 (external Class 2 / Class 3)
  approx(getIpc6012fFinishedCopper('0.5oz', { isInternal: true }).minFinishedUm, 11.4, 0.05, 'Table 3-17 0.5oz internal = 11.4 µm');
  approx(getIpc6012fFinishedCopper('1oz', { isInternal: true }).minFinishedUm, 24.9, 0.05, 'Table 3-17 1oz internal = 24.9 µm');
  approx(getIpc6012fFinishedCopper('1oz', { isInternal: false, ipcClass: 'Class 2' }).minFinishedUm, 47.9, 0.05, 'Table 3-18 1oz ext Class 2 = 47.9 µm');
  approx(getIpc6012fFinishedCopper('1oz', { isInternal: false, ipcClass: 'Class 3' }).minFinishedUm, 52.9, 0.05, 'Table 3-18 1oz ext Class 3 = 52.9 µm');
  approx(getIpc6012fFinishedCopper('2oz', { isInternal: false, ipcClass: 'Class 3' }).minFinishedUm, 83.7, 0.05, 'Table 3-18 2oz ext Class 3 = 83.7 µm');

  // Conversion module exposes IPC-6012F lookup
  const conv = calcConversion({ category: 'copper', copperValue: 1, copperUnit: 'oz' });
  approx(conv.copper.ipc6012f.outerMinClass2Um, 47.9, 0.05, 'calcConversion exposes Table 3-18 Class 2');
  approx(conv.copper.ipc6012f.outerMinClass3Um, 52.9, 0.05, 'calcConversion exposes Table 3-18 Class 3');

  // Backdrill DFM in Via Properties & EXT-2 Via Stitching
  const via = calcViaProperties({ holeDiamMils: 10, padDiamMils: 20, antipadDiamMils: 36, platingThicknessMils: 1.0 }, DEFAULT_GLOBAL_OPTIONS, DEFAULT_PROGRAM_OPTIONS);
  approx(via.backdrillDfm.bitNomMils, 20, 0.01, 'Backdrill nominal bit = drill + 10 mil');
  approx(via.backdrillDfm.minAntipadMils, 40, 0.01, 'Backdrill min antipad = bit + 2*10 mil clearance');
  assert.equal(via.backdrillDfm.antipadOk, false, '36 mil antipad < 40 mil backdrill clearance');
  assert.equal(via.ipc6012f.class3AvgPass, true, '1.0 mil (25.4 µm) passes IPC-6012F Class 3 ≥ 25 µm');

  const ext2 = calcExtViaStitching({ viaHoleMils: 10, antiPadMils: 32, backdrillEnabled: true }, DEFAULT_GLOBAL_OPTIONS);
  assert.ok(ext2.warnings.some((w) => w.code === 'BACKDRILL_ANTIPAD_TIGHT'));

  // Min Spacing CAF advisory
  const spCaf = calcMinSpacing({ voltagePeak: 250, category: 'B1', actualSpacingMils: 10 });
  assert.equal(spCaf.cafRisk, true, '250V at 10 mil triggers CAF advisory');
  assert.ok(spCaf.featureClearances.routedBoardEdgeMils >= 10);
});
