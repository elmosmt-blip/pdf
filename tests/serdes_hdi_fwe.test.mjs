import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';

import { DEFAULT_GLOBAL_OPTIONS, DEFAULT_PROGRAM_OPTIONS } from '../src/engine/units.js';
import { buildExtFiberWeaveScene } from '../src/viewer3d/scenes/ext_fiber_weave.js';
import { buildExtHdiBgaScene } from '../src/viewer3d/scenes/ext_hdi_bga.js';
import { buildExtSerdesChannelScene } from '../src/viewer3d/scenes/ext_serdes_channel.js';
import {
  calcExtFiberWeave,
  GLASS_WEAVE_STYLES,
  FWE_PROTOCOL_PRESETS,
  calcExtHdiBga,
  BGA_PITCH_PRESETS,
  calcExtSerdesChannel,
  evalDjordjevicSarkar,
  exportTouchstoneS2p,
  exportTouchstoneS4p,
  SERDES_PROTOCOL_PRESETS,
} from '../src/engine/calculators/index.js';
import { DOMAIN_CATEGORIES, MODULES, MODULE_IDS } from '../src/registry/modules.js';

function approx(actual, expected, tol, label) {
  assert.ok(
    Math.abs(actual - expected) <= tol,
    `${label}: expected ${expected} ± ${tol}, got ${actual}`
  );
}

test('v7.0 Domain-Grouped Navigation covers all 28 modules uniquely across 6 categories', () => {
  assert.equal(DOMAIN_CATEGORIES.length, 6);
  const allMapped = DOMAIN_CATEGORIES.flatMap((c) => c.moduleIds);
  assert.equal(allMapped.length, MODULES.length, 'Every module mapped exactly once');
  assert.equal(new Set(allMapped).size, MODULE_IDS.length, 'No duplicate module IDs in domain categories');
  for (const id of MODULE_IDS) {
    assert.ok(allMapped.includes(id), `Module ${id} present in DOMAIN_CATEGORIES`);
  }
});

test('EXT-7 Fiber Weave Skew: coarse 7628 > spread 1078 > NE-1078, angle mitigation & half-pitch detector', () => {
  const base = {
    protocolId: 'pcie-gen5',
    routingAxis: 'Warp',
    traceWidthMils: 4.5,
    pairSpacingMils: 5.5,
    traceLengthIn: 6.0,
    routeAngleDeg: 0,
    plyCount: 1,
    resinDk: 3.1,
  };

  const r7628 = calcExtFiberWeave({ ...base, glassStyle: '7628' }, DEFAULT_GLOBAL_OPTIONS);
  const r1080 = calcExtFiberWeave({ ...base, glassStyle: '1080' }, DEFAULT_GLOBAL_OPTIONS);
  const r1078 = calcExtFiberWeave({ ...base, glassStyle: '1078' }, DEFAULT_GLOBAL_OPTIONS);
  const rNE = calcExtFiberWeave({ ...base, glassStyle: 'NE-1078' }, DEFAULT_GLOBAL_OPTIONS);

  assert.ok(r7628.totalSkewWorstPs > r1080.totalSkewWorstPs, 'Coarse 7628 has higher skew than 1080');
  assert.ok(r1080.totalSkewWorstPs > r1078.totalSkewWorstPs * 2, 'Spread 1078 strongly reduces skew vs 1080');
  assert.ok(r1078.totalSkewWorstPs > rNE.totalSkewWorstPs, 'Low-Dk NE-1078 further lowers skew vs E-glass 1078');
  assert.equal(r7628.status, 'critical', '6 in 7628 @ 0 deg fails PCIe Gen5 skew budget');
  assert.ok(r7628.dseProbPct > 30, 'Non-zero DSE exceedance probability when exceeding budget');

  // Rotating 10° drastically mitigates skew
  const r1080Rot = calcExtFiberWeave({ ...base, glassStyle: '1080', routeAngleDeg: 10 }, DEFAULT_GLOBAL_OPTIONS);
  assert.ok(r1080Rot.totalSkewWorstPs < r1080.totalSkewWorstPs * 0.25, '10 deg routing angle cuts skew > 75%');

  // Half-pitch resonance: 1080 Warp crosses Weft pitch = 1000/47 = 21.28 mil -> half pitch ≈ 10.64 mil
  const rRes = calcExtFiberWeave(
    { ...base, glassStyle: '1080', traceWidthMils: 5.0, pairSpacingMils: 5.6, routeAngleDeg: 0 },
    DEFAULT_GLOBAL_OPTIONS
  );
  assert.equal(rRes.isHalfPitchResonant, true, 'Detects half-pitch resonance at pairPitch ≈ 0.5 * P_yarn');

  // All glass styles & protocols run cleanly with 21-point angleSweep
  assert.equal(Object.keys(GLASS_WEAVE_STYLES).length, 10);
  assert.equal(Object.keys(FWE_PROTOCOL_PRESETS).length, 7);
  assert.equal(r1080.angleSweep.length, 21);
});

test('EXT-8 HDI Microvia & Fine-Pitch BGA: Dogbone vs VIPPO, Aspect Ratio IPC-2226A & WP-023 Stacked vs Staggered', () => {
  // 1.0 mm BGA supports dogbone; 0.4 mm BGA mandates VIPPO
  const r10 = calcExtHdiBga(
    {
      bgaPitchMm: 1.0,
      bgaPadDiamMm: 0.45,
      bgaMatrixSize: 16,
      powerGndBallPct: 35,
      minTraceMm: 0.10,
      minSpaceMm: 0.10,
      microviaDiamMm: 0.15,
      microviaPadMm: 0.35,
      buildupDielMm: 0.09,
      stackedTiers: 1,
      viaArrangement: 'Staggered',
      fillType: 'Copper-Filled (Cu)',
      reflowCycles: 3,
      laminateCteZppm: 50,
    },
    DEFAULT_GLOBAL_OPTIONS
  );
  assert.equal(r10.dogboneFeasible, true, '1.0 mm pitch supports dogbone');
  approx(r10.aspectRatio, 0.09 / 0.15, 1e-6, 'Aspect ratio = h / d');
  assert.equal(r10.status, 'ok');

  // 0.4 mm BGA with 3-tier Stacked microvias triggers IPC-WP-023 CRITICAL warning
  const r04Stacked = calcExtHdiBga(
    {
      bgaPitchMm: 0.40,
      bgaPadDiamMm: 0.22,
      bgaMatrixSize: 20,
      powerGndBallPct: 35,
      minTraceMm: 0.05,
      minSpaceMm: 0.05,
      microviaDiamMm: 0.075,
      microviaPadMm: 0.18,
      buildupDielMm: 0.06,
      stackedTiers: 3,
      viaArrangement: 'Stacked',
      fillType: 'Copper-Filled (Cu)',
      reflowCycles: 6,
      laminateCteZppm: 60,
    },
    DEFAULT_GLOBAL_OPTIONS
  );
  assert.equal(r04Stacked.dogboneFeasible, false, '0.4 mm pitch cannot use dogbone');
  assert.equal(r04Stacked.status, 'critical', '3-tier stacked microvia triggers IPC-WP-023 critical alert');

  // Same 3-tier geometry switched to Staggered lowers risk dramatically
  const r04Staggered = calcExtHdiBga(
    {
      ...r04Stacked,
      viaArrangement: 'Staggered',
      laminateCteZppm: 60,
    },
    DEFAULT_GLOBAL_OPTIONS
  );
  assert.ok(r04Staggered.riskScore < r04Stacked.riskScore * 0.65, 'Staggered microvias sharply reduce WP-023 risk vs Stacked');

  // AR > 1.0 exceeds IPC-2226A ceiling
  const rArFail = calcExtHdiBga(
    { ...r10, microviaDiamMm: 0.08, buildupDielMm: 0.10 },
    DEFAULT_GLOBAL_OPTIONS
  );
  assert.equal(rArFail.status, 'critical', 'AR 1.25:1 fails IPC-2226A 1.0:1 limit');
  assert.equal(Object.keys(BGA_PITCH_PRESETS).length, 6);
});

test('EXT-9 Causal Djordjevic-Sarkar exact IEEE Trans. EMC 2001 oracle & Kramers-Kronig monotonicity', () => {
  // Exact published numerical oracle: FR-4 (eps_r = 4.3, tanD = 0.02 at 1 GHz, f1 = 1 kHz, f2 = 1 THz)
  const at1G = evalDjordjevicSarkar(1e9, 4.3, 0.02, 1e9, 1e3, 1e12);
  approx(at1G.epsReal, 4.3, 1e-10, 'Exact ε\'(f_ref) reproduction');
  approx(at1G.tanD, 0.02, 1e-10, 'Exact tan δ(f_ref) reproduction');
  approx(at1G.deltaEps, 1.135308, 1e-4, 'Published Δε oracle = 1.1353');
  approx(at1G.epsInf, 3.921564, 1e-4, 'Published ε_∞ oracle = 3.9216');

  const at100M = evalDjordjevicSarkar(1e8, 4.3, 0.02, 1e9, 1e3, 1e12);
  const at10G = evalDjordjevicSarkar(1e10, 4.3, 0.02, 1e9, 1e3, 1e12);
  approx(at100M.epsReal, 4.4261, 0.002, 'ε\'(0.1 GHz) oracle ≈ 4.4261');
  approx(at10G.epsReal, 4.1739, 0.002, 'ε\'(10 GHz) oracle ≈ 4.1739');
  assert.ok(at100M.epsReal > at1G.epsReal && at1G.epsReal > at10G.epsReal, 'Kramers-Kronig: ε\'(f) strictly decreases with frequency');
  assert.ok(at10G.tanD > at100M.tanD, 'tan δ(f) rises slightly with frequency as ε\' drops');
});

test('EXT-9 SerDes Channel Budget & Passive Reciprocal Touchstone .s2p / .s4p Export', () => {
  assert.equal(Object.keys(SERDES_PROTOCOL_PRESETS).length, 8);

  const rMeg6 = calcExtSerdesChannel(
    {
      protocolId: 'pcie-gen5',
      erRef: 3.4,
      tanDRef: 0.002,
      fRefGhz: 1.0,
      traceLengthIn: 10.0,
      traceWidthMils: 4.5,
      zDiffActualOhm: 85,
      hurayRoughnessUm: 0.4,
      viaPairs: 2,
      backdrilled: true,
      viaStubMils: 28,
      connectorCount: 1,
      pkgLossDb: 9.0,
      marginDb: 4.0,
    },
    DEFAULT_GLOBAL_OPTIONS
  );
  assert.equal(rMeg6.status, 'ok', '10 in Megtron 6 backdrilled passes PCIe Gen5 36 dB budget');
  assert.ok(rMeg6.budgetHeadroomDb > 5, 'Healthy PCIe Gen5 margin on Megtron 6');

  // Same 10 in on lossy FR-4 without backdrilling exceeds budget / warns sharply
  const rFr4 = calcExtSerdesChannel(
    {
      ...rMeg6,
      erRef: 4.3,
      tanDRef: 0.02,
      hurayRoughnessUm: 1.8,
      backdrilled: false,
      viaStubMils: 35,
    },
    DEFAULT_GLOBAL_OPTIONS
  );
  assert.ok(rFr4.totalInsertionLossDb > rMeg6.totalInsertionLossDb + 10, 'FR-4 + un-backdrilled stubs much lossier than Megtron 6');

  // Verify strict passivity (|S11|^2 + |S21|^2 <= 1.0) across all 40 sweep points
  for (const pt of rMeg6.freqSweep) {
    const pwr = pt.s11[0] ** 2 + pt.s11[1] ** 2 + pt.s21[0] ** 2 + pt.s21[1] ** 2;
    assert.ok(pwr <= 1.0001, `Passivity check at ${pt.fGhz} GHz: |S11|^2+|S21|^2=${pwr}`);
  }

  // Touchstone .s2p & .s4p format verification
  const s2p = exportTouchstoneS2p(rMeg6);
  assert.ok(s2p.includes('# GHz S RI R 85.0'));
  const s2pDataLines = s2p.split('\n').filter((l) => l.trim() && !l.startsWith('!') && !l.startsWith('#'));
  assert.equal(s2pDataLines.length, 40, '40 frequency rows in .s2p');
  assert.equal(s2pDataLines[0].trim().split(/\s+/).length, 9, 'Each .s2p row has Freq + 8 RI values');

  const s4p = exportTouchstoneS4p(rMeg6);
  assert.ok(s4p.includes('# GHz S RI R 42.5'));
  const s4pDataLines = s4p.split('\n').filter((l) => l.trim() && !l.startsWith('!') && !l.startsWith('#'));
  assert.equal(s4pDataLines.length, 40 * 4, '40 frequency blocks × 4 matrix rows in .s4p');

  // Extreme attenuation overflow guard & empty partial-input safety (no NaN / Infinity)
  const rHuge = calcExtSerdesChannel(
    { protocolId: 'eth-112g-pam4', traceLengthIn: 400, tanDRef: 0.04, viaPairs: 8 },
    DEFAULT_GLOBAL_OPTIONS
  );
  assert.ok(Number.isFinite(rHuge.sdd21NyquistDb), 'Extreme-loss SDD21 remains finite (no cosh/sinh overflow)');
  assert.ok(Number.isFinite(rHuge.sdd11NyquistDb), 'Extreme-loss SDD11 remains finite');
  assert.ok(Number.isFinite(rHuge.returnLossNyquistDb), 'Extreme-loss RL remains finite');

  const rEmpty = calcExtSerdesChannel({}, DEFAULT_GLOBAL_OPTIONS);
  assert.ok(Number.isFinite(rEmpty.viaLossDb), 'Empty inputs viaLossDb remains finite');
  assert.ok(Number.isFinite(rEmpty.connLossDb), 'Empty inputs connLossDb remains finite');
  assert.ok(Number.isFinite(rEmpty.pkgLossDb), 'Empty inputs pkgLossDb remains finite');
});

test('EXT-7/8/9 3D Scenes build cleanly against SceneManager ctx.root with zero NaNs', () => {
  const mkCtx = () => {
    const root = new THREE.Group();
    const anims = [];
    const mats = new Proxy({}, { get: () => new THREE.MeshStandardMaterial({ color: 0xcc8844 }) });
    return {
      root,
      mats,
      coreTex: null,
      fr4Tex: null,
      cutaway: false,
      showFields: true,
      addMesh(geo, mat, pos = [0, 0, 0], rot = [0, 0, 0]) {
        const m = new THREE.Mesh(geo, mat);
        m.position.set(...pos);
        m.rotation.set(...rot);
        root.add(m);
        return m;
      },
      addCurvedFieldLine() {},
      addLineSegments() {},
      addCadDimension() {},
      addCadTag() {},
      addAnimator(fn) { anims.push(fn); },
      anims,
    };
  };

  for (const [id, builder] of [
    ['ext-fiber-weave', buildExtFiberWeaveScene],
    ['ext-hdi-bga', buildExtHdiBgaScene],
    ['ext-serdes-channel', buildExtSerdesChannelScene],
  ]) {
    const mod = MODULES.find((m) => m.id === id);
    const res = mod.calculator(mod.defaultInputs, DEFAULT_GLOBAL_OPTIONS);
    const ctx = mkCtx();
    builder(ctx, mod.defaultInputs, res, DEFAULT_GLOBAL_OPTIONS);
    for (const fn of ctx.anims) fn(1.5);
    let meshes = 0;
    let nans = 0;
    ctx.root.traverse((o) => {
      if (o.isMesh && o.geometry?.attributes?.position) {
        meshes++;
        const a = o.geometry.attributes.position.array;
        for (let i = 0; i < a.length; i++) if (!Number.isFinite(a[i])) nans++;
      }
    });
    assert.ok(meshes > 5, `${id} creates 3D meshes (${meshes})`);
    assert.equal(nans, 0, `${id} has zero NaN vertices`);
  }
});
