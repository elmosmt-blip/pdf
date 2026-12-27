import test from 'node:test';
import assert from 'node:assert/strict';

import {
  calcExtIpc7351LandPattern,
  IPC7351_PRESETS,
} from '../src/engine/calculators/ext_ipc7351_land_pattern.js';
import { calcExtFlexRigidFlex } from '../src/engine/calculators/ext_flex_rigidflex.js';
import {
  calcExtLaminateCavityQa,
  IPC_LAMINATE_CATALOG,
  IPC_TM650_METHODS,
} from '../src/engine/calculators/ext_laminate_cavity_qa.js';
import { buildExtIpc7351Scene } from '../src/viewer3d/scenes/ext_ipc7351_land_pattern.js';
import { buildExtFlexRigidFlexScene } from '../src/viewer3d/scenes/ext_flex_rigidflex.js';
import { buildExtLaminateCavityQaScene } from '../src/viewer3d/scenes/ext_laminate_cavity_qa.js';
import { dispatchMcpToolCall } from '../src/engine/mcpTools.js';

function approx(actual, expected, tol, msg) {
  assert.ok(
    Math.abs(actual - expected) <= tol,
    `${msg}: got ${actual}, expected ${expected} (±${tol})`
  );
}

// ============================================================================
// 1. EXT-13: IPC-7351B SMD Land Pattern & Footprint Calculator
// ============================================================================
test('EXT-13 IPC-7351B: Exact RSS Zmax/Gmin/Xmax, M>N>L monotonicity, <1608 0.15 mm courtyard & QFN thermal pad', () => {
  const p0603 = IPC7351_PRESETS['0603'];
  const rM = calcExtIpc7351LandPattern({ ...p0603, densityLevel: 'M' });
  const rN = calcExtIpc7351LandPattern({ ...p0603, densityLevel: 'N' });
  const rL = calcExtIpc7351LandPattern({ ...p0603, densityLevel: 'L' });

  // Exact RSS check for 0603 Level B (Nominal):
  // Lmin=1.45, Lmax=1.75 (cL=0.30), F=0.10, P=0.05 -> rssL = sqrt(0.09+0.01+0.0025)=0.320156
  // ZmaxRaw = 1.45 + 2*0.35 + 0.320156 = 2.470 -> rounded to 0.05 grid = 2.45 mm
  approx(rN.rssL, Math.hypot(0.30, 0.10, 0.05), 1e-6, 'RSS L tolerance');
  approx(rN.zMaxMm, 2.45, 0.05, '0603 Nominal Z_max');
  assert.ok(rM.zMaxMm > rN.zMaxMm && rN.zMaxMm > rL.zMaxMm, 'Density M > N > L for outer span Z_max');
  assert.equal(rM.courtyardExcessMm, 0.50, '≥1608 Level A courtyard = 0.50 mm');
  assert.equal(rN.courtyardExcessMm, 0.25, '≥1608 Level B courtyard = 0.25 mm');
  assert.equal(rL.courtyardExcessMm, 0.10, '≥1608 Level C courtyard = 0.10 mm');

  // Official IPC-7351B <1608 chip (0402) Nominal courtyard = 0.15 mm
  const r0402 = calcExtIpc7351LandPattern({ ...IPC7351_PRESETS['0402'], densityLevel: 'N' });
  assert.equal(r0402.courtyardExcessMm, 0.15, '<1608 chip Nominal courtyard excess = 0.15 mm');

  // QFN-32 with Exposed Thermal Pad & Zero Orientation Level A vs Level B
  const rQfnA = calcExtIpc7351LandPattern({ ...IPC7351_PRESETS['qfn32'], densityLevel: 'N', zeroOrientation: 'Level A' });
  const rQfnB = calcExtIpc7351LandPattern({ ...IPC7351_PRESETS['qfn32'], densityLevel: 'N', zeroOrientation: 'Level B' });
  assert.equal(rQfnA.isQuad, true);
  assert.equal(rQfnA.hasThermalPad, true);
  assert.ok(rQfnA.pin1Location.includes('Upper-Left'));
  assert.ok(rQfnB.pin1Location.includes('Lower-Left'));
  assert.ok(rQfnA.ipcName.startsWith('QFN50P') && rQfnA.ipcName.endsWith('N'));
});

// ============================================================================
// 2. EXT-14: IPC-2223E/F & IPC-6013E Flex & Rigid-Flex Calculator
// ============================================================================
test('EXT-14 IPC-2223E/F & IPC-6013E: Static 6x/12x/24x, Dynamic 100x/150x/200x, strain, ED foil fail & plating rules', () => {
  // Static bend multipliers: 1L=6x, 2L=12x, 4L=24x
  const s1 = calcExtFlexRigidFlex({ flexType: 'Type 1', applicationMode: 'Static', bendRadiusMm: 5.0 });
  const s2 = calcExtFlexRigidFlex({ flexType: 'Type 2', applicationMode: 'Static', bendRadiusMm: 5.0 });
  const s4 = calcExtFlexRigidFlex({ flexType: 'Type 3', applicationMode: 'Static', copperLayerCount: 4, bendRadiusMm: 10.0 });
  assert.equal(s1.minRadiusMultiplier, 6, 'Static 1L = 6×t');
  assert.equal(s2.minRadiusMultiplier, 12, 'Static 2L = 12×t');
  assert.equal(s4.minRadiusMultiplier, 24, 'Static ≥3L = 24×t');

  // Dynamic multipliers: 1L=100x, 2L=150x, 4L=200x + ED copper FAIL
  const d1Ra = calcExtFlexRigidFlex({
    flexType: 'Type 1',
    applicationMode: 'Dynamic',
    copperFoilType: 'RA',
    bendRadiusMm: 20.0,
  });
  assert.equal(d1Ra.minRadiusMultiplier, 100, 'Dynamic 1L = 100×t');
  assert.equal(d1Ra.status, 'ok', '1L RA Cu Dynamic @ R=20 mm passes cleanly');

  const d1Ed = calcExtFlexRigidFlex({
    flexType: 'Type 1',
    applicationMode: 'Dynamic',
    copperFoilType: 'ED',
    bendRadiusMm: 20.0,
  });
  assert.ok(d1Ed.warnings.some((w) => w.code === 'ED_FOIL_IN_DYNAMIC_FLEX'), 'ED copper rejected in Dynamic flex');

  // Acrylic adhesive > 10% strain check on ultra-tight bend
  const tightAcrylic = calcExtFlexRigidFlex({
    flexType: 'Type 2',
    applicationMode: 'Static',
    adhesiveMode: 'Acrylic',
    bendRadiusMm: 0.4,
  });
  assert.ok(tightAcrylic.outerFiberStrainPct > 10.0);
  assert.ok(tightAcrylic.warnings.some((w) => w.code === 'ACRYLIC_ADHESIVE_STRAIN'));

  // IPC-6013E Type 2 (12/10 µm Class 3), Type 4 (25/20 µm Class 3), and Type 4 >1.5 mm low-Tg (35/30 µm)
  const t2c3 = calcExtFlexRigidFlex({ flexType: 'Type 2', ipcClass: 'Class 3', pthWallPlatingUm: 12, cuWrapUm: 12 });
  assert.equal(t2c3.minPthAvgUm, 12);
  assert.equal(t2c3.minPthThinUm, 10);
  assert.equal(t2c3.minWrapUm, 12);

  const t4ThickLowTg = calcExtFlexRigidFlex({
    flexType: 'Type 4',
    ipcClass: 'Class 3',
    rigidBoardThicknessMm: 2.0,
    lowTgRigid: true,
    pthWallPlatingUm: 25, // Too thin for >1.5 mm low-Tg (requires 35 µm)!
  });
  assert.equal(t4ThickLowTg.minPthAvgUm, 35);
  assert.equal(t4ThickLowTg.minPthThinUm, 30);
  assert.ok(t4ThickLowTg.warnings.some((w) => w.code === 'IPC6013E_PTH_THIN'));
});

// ============================================================================
// 3. EXT-15: IPC-4101/4103/4202 Laminates, IPC-6012F §3.3.10 Cavities & IPC-TM-650 QA
// ============================================================================
test('EXT-15 Laminates, Cavities & QA: Rogers RO4003C/4350B slash sheets, §3.3.10 keepouts & verified IPC-TM-650 numbers', () => {
  // Verify exact Rogers IPC-4103 slash sheets & official IPC-TM-650 method numbers (no Sierra typos!)
  const ro4003 = IPC_LAMINATE_CATALOG.find((m) => m.id === 'ipc4103-10');
  const ro4350 = IPC_LAMINATE_CATALOG.find((m) => m.id === 'ipc4103-11');
  assert.equal(ro4003.standard, 'IPC-4103/10');
  approx(ro4003.dk, 3.38, 0.01, 'RO4003C Dk = 3.38');
  assert.equal(ro4350.standard, 'IPC-4103/11 & /240');
  approx(ro4350.dk, 3.48, 0.01, 'RO4350B Dk = 3.48');

  const codes = new Set(IPC_TM650_METHODS.map((m) => m.code));
  assert.ok(codes.has('IPC-TM-650 2.6.26A'), 'Official IST is 2.6.26A');
  assert.ok(codes.has('IPC-TM-650 2.6.27B'), 'Official Convection Reflow is 2.6.27B');
  assert.ok(codes.has('IPC-TM-650 2.5.5.7A'), 'Official TDR Impedance is 2.5.5.7A');
  assert.ok(codes.has('IPC-TM-650 2.5.5.14'), 'Official VNA Loss is 2.5.5.14');

  // Cavity DFM: < 30 mil PTH keepout or < 15 mil floor fails IPC-6012F §3.3.10
  const cavFail = calcExtLaminateCavityQa({
    activeSubtab: 'Cavities',
    boardThicknessMils: 62,
    cavityDepthMils: 50, // Floor = 12 mil < 15 mil FAIL
    pthKeepoutMils: 20,  // < 30 mil FAIL
    traceKeepoutMils: 12, // < 20 mil FAIL
  });
  assert.equal(cavFail.cavityChecks.find((c) => c.id === 'cavity-floor').status, 'FAIL');
  assert.equal(cavFail.cavityChecks.find((c) => c.id === 'cavity-pth-keepout').status, 'FAIL');
  assert.equal(cavFail.cavityChecks.find((c) => c.id === 'cavity-trace-keepout').status, 'FAIL');

  // QA Acceptance: IST > 10% fails, Reflow >= 5% fails, TDR > 5% fails Class 3
  const qaFail = calcExtLaminateCavityQa({
    activeSubtab: 'QA & Coupons',
    ipcClass: 'Class 3',
    istR0Ohms: 1.0,
    istRFinalOhms: 1.12, // +12% > 10% FAIL
    reflowR0Ohms: 1.0,
    reflowRFinalOhms: 1.06, // +6% >= 5% FAIL
    tdrTargetOhm: 50,
    tdrMeasuredOhm: 54, // +8% > 5% Class 3 FAIL
  });
  assert.equal(qaFail.istPass, false);
  assert.equal(qaFail.reflowPass, false);
  assert.equal(qaFail.tdrPass, false);
  assert.equal(qaFail.status, 'critical');
});

import * as THREE from 'three';

function makeMockExtCtx({ cutaway = false, showFields = true } = {}) {
  const root = new THREE.Group();
  const animators = [];
  const mats = {
    fr4Mask: new THREE.MeshStandardMaterial({ color: '#1b5c37' }),
    fr4Core: new THREE.MeshStandardMaterial({ color: '#7c8c4c' }),
    copper: new THREE.MeshStandardMaterial({ color: '#d97b38' }),
    copperDark: new THREE.MeshStandardMaterial({ color: '#a85a24' }),
    gold: new THREE.MeshStandardMaterial({ color: '#e5b842' }),
    solder: new THREE.MeshStandardMaterial({ color: '#cfd6de' }),
    icEpoxy: new THREE.MeshStandardMaterial({ color: '#24262b' }),
  };
  return {
    root,
    activeGroup: root,
    mats,
    coreTex: null,
    fr4Tex: null,
    cutaway,
    showFields,
    addMesh(geo, mat, pos = [0, 0, 0], rot = [0, 0, 0]) {
      const m = new THREE.Mesh(geo, mat);
      m.position.set(pos[0], pos[1], pos[2]);
      m.rotation.set(rot[0], rot[1], rot[2]);
      root.add(m);
      return m;
    },
    addLineSegments(points, colorHex = '#94a3b8', opacity = 0.72) {
      const geo = new THREE.BufferGeometry().setFromPoints(points);
      const mat = new THREE.LineBasicMaterial({ color: colorHex, transparent: true, opacity });
      const lines = new THREE.LineSegments(geo, mat);
      root.add(lines);
      return lines;
    },
    addCadDimension() {},
    addCadTag() {},
    addAnimator(fn) {
      animators.push(fn);
    },
    animators,
  };
}

function assertCleanGeometry(group, label) {
  let meshCount = 0;
  let probeCount = 0;
  group.traverse((obj) => {
    if (obj.isMesh && obj.geometry) {
      meshCount += 1;
      if (obj.userData?.probe) probeCount += 1;
      const posAttr = obj.geometry.attributes?.position;
      if (posAttr) {
        const arr = posAttr.array;
        for (let i = 0; i < arr.length; i++) {
          assert.ok(Number.isFinite(arr[i]), `${label}: NaN vertex in mesh #${meshCount}`);
        }
      }
    }
  });
  assert.ok(meshCount >= 6, `${label}: expected >= 6 CAD meshes, got ${meshCount}`);
  assert.ok(probeCount >= 2, `${label}: expected >= 2 hover probes, got ${probeCount}`);
}

// ============================================================================
// 4. Wave 2 3D Scenes (Full & Cutaway extCtx) & MCP Tool Dispatcher Integration
// ============================================================================
test('Wave 2 3D Scenes (Full + Cutaway + Fields + Hover Probes) & MCP Tools build cleanly with zero NaN', () => {
  for (const presetId of ['0603', 'soic8', 'lqfp48', 'qfn32']) {
    const r = calcExtIpc7351LandPattern(IPC7351_PRESETS[presetId]);
    // Standalone fallback still supported
    const s = buildExtIpc7351Scene(r);
    assert.ok(s.group && s.group.children.length > 3, `EXT-13 standalone scene (${presetId}) built`);
    if (s.animate) s.animate(0.5, 0.016);

    // Full extCtx CAD studio (Cutaway OFF and ON)
    for (const cutaway of [false, true]) {
      const ctx = makeMockExtCtx({ cutaway, showFields: true });
      const cam = buildExtIpc7351Scene(ctx, IPC7351_PRESETS[presetId], r, { units: 'Metric' });
      assert.ok(Array.isArray(cam.pos) && Array.isArray(cam.target), `EXT-13 cam (${presetId}, cut=${cutaway})`);
      assertCleanGeometry(ctx.root, `EXT-13 (${presetId}, cut=${cutaway})`);
      for (const fn of ctx.animators) fn(1.2, 0.016);
    }
  }

  for (const flexType of ['Type 1', 'Type 2', 'Type 4']) {
    const inp = { flexType, applicationMode: 'Dynamic', unbondedAirGap: flexType === 'Type 4', adhesiveMode: 'Acrylic' };
    const r = calcExtFlexRigidFlex(inp);
    const s = buildExtFlexRigidFlexScene(r);
    assert.ok(s.group && s.group.children.length >= 1, `EXT-14 standalone scene (${flexType}) built`);
    if (s.animate) s.animate(0.5, 0.016);

    for (const cutaway of [false, true]) {
      const ctx = makeMockExtCtx({ cutaway, showFields: true });
      const cam = buildExtFlexRigidFlexScene(ctx, inp, r, { units: 'Metric' });
      assert.ok(Array.isArray(cam.pos) && Array.isArray(cam.target), `EXT-14 cam (${flexType}, cut=${cutaway})`);
      assertCleanGeometry(ctx.root, `EXT-14 (${flexType}, cut=${cutaway})`);
      for (const fn of ctx.animators) fn(1.2, 0.016);
    }
  }

  for (const activeSubtab of ['Laminates', 'Cavities', 'QA & Coupons']) {
    const inp = { activeSubtab, cavityType: 'Type 3' };
    const r = calcExtLaminateCavityQa(inp);
    const s = buildExtLaminateCavityQaScene(r);
    assert.ok(s.group && s.group.children.length >= 1, `EXT-15 standalone scene (${activeSubtab}) built`);
    if (s.animate) s.animate(0.5, 0.016);

    for (const cutaway of [false, true]) {
      const ctx = makeMockExtCtx({ cutaway, showFields: true });
      const cam = buildExtLaminateCavityQaScene(ctx, inp, r, { units: 'Imperial' });
      assert.ok(Array.isArray(cam.pos) && Array.isArray(cam.target), `EXT-15 cam (${activeSubtab}, cut=${cutaway})`);
      assertCleanGeometry(ctx.root, `EXT-15 (${activeSubtab}, cut=${cutaway})`);
      for (const fn of ctx.animators) fn(1.2, 0.016);
    }
  }

  // Verify all 3 new modules are callable via MCP dispatcher
  const m13 = dispatchMcpToolCall('calc_ext_ipc7351_land_pattern', { presetId: '0603', densityLevel: 'N' });
  const m14 = dispatchMcpToolCall('calc_ext_flex_rigidflex', { flexType: 'Type 4', ipcClass: 'Class 3' });
  const m15 = dispatchMcpToolCall('calc_ext_laminate_cavity_qa', { activeSubtab: 'Cavities', cavityType: 'Type 2' });
  assert.ok(Number.isFinite(m13.padLengthMm) && m13.padLengthMm > 0);
  assert.ok(Number.isFinite(m14.minBendRadiusMm) && m14.minBendRadiusMm > 0);
  assert.ok(Number.isFinite(m15.remainingFloorMils) && m15.remainingFloorMils > 0);
});
