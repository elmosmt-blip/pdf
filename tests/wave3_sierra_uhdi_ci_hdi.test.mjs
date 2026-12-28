// ============================================================================
// Wave 3 Test Suite — Sierra Circuits UHDI/mSAP (EXT-16), Controlled Impedance
// Pro (EXT-1 & EXT-12), and HDI & High-Speed Material Library (EXT-8/4/7/15)
// ============================================================================
import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';

import {
  calcExtUhdiMsap,
  UHDI_PRESETS,
  UHDI_PROCESS_NODES,
  UHDI_DIELECTRIC_STYLES,
} from '../src/engine/calculators/ext_uhdi_msap.js';
import {
  calcExtStackupPlanner,
  computeMultiPlyPrepregDk,
  evalTransmissionImpedance,
  buildDefaultStackupLayers,
} from '../src/engine/calculators/ext_stackup_planner.js';
import { calcExtFieldSolver2d } from '../src/engine/calculators/ext_field_solver_2d.js';
import { calcExtHdiBga, IPC2226_TYPES, BGA_PITCH_PRESETS } from '../src/engine/calculators/ext_hdi_bga.js';
import { ROUGHNESS_FOIL_PRESETS } from '../src/engine/calculators/ext_loss_roughness.js';
import { calcExtFiberWeave, GLASS_WEAVE_STYLES } from '../src/engine/calculators/ext_fiber_weave.js';
import { IPC_LAMINATE_CATALOG } from '../src/engine/calculators/ext_laminate_cavity_qa.js';
import { buildExtUhdiMsapScene } from '../src/viewer3d/scenes/ext_uhdi_msap.js';
import { dispatchMcpToolCall } from '../src/engine/mcpTools.js';

function approx(actual, expected, tol, msg) {
  assert.ok(
    Math.abs(actual - expected) <= tol,
    `${msg}: expected ${expected} ± ${tol}, got ${actual}`
  );
}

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
    addLineSegments(points) {
      const l = new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(points), new THREE.LineBasicMaterial());
      root.add(l);
      return l;
    },
    addCadDimension() {},
    addCadTag() {},
    addAnimator(fn) {
      animators.push(fn);
    },
    animators,
  };
}

// ============================================================================
// 1. Track 1 — EXT-16 UHDI / mSAP / SAP Physics & Errata Oracles
// ============================================================================
test('Wave 3 Track 1 (EXT-16): Exact 50×10 µm DC R = 0.876 Ω/in, mSAP vs Subtractive etch, glass & capture pad audits', () => {
  // Physics oracle fixing Sierra UHDI p.51 (50 µm × 10 µm Cu @ 20°C = 0.8758 Ω/in, NOT 0.5-0.6 Ω/in!)
  const rOracle = calcExtUhdiMsap(
    { processNode: 'msap', traceWidthUm: 50, traceSpaceUm: 50, copperThickUm: 10, dielectricThickUm: 50 },
    { ambientTempC: 20, tempRiseC: 0 }
  );
  approx(rOracle.rectRdc20OhmPerIn, 0.8758, 0.003, 'Exact 20°C 50×10 µm DC R (Ω/in)');

  // Subtractive 72° trapezoid loses top width, raising Z0 and HF loss relative to vertical mSAP (88°)
  const r25 = calcExtUhdiMsap(UHDI_PRESETS.msap_25);
  assert.ok(r25.compSub.wTopUm < r25.compMsap.wTopUm, 'Subtractive top width narrows vs mSAP');
  assert.ok(r25.etchImpedanceShiftOhm > 1.0, `Subtractive shifts Z0 higher (${r25.etchImpedanceShiftOhm.toFixed(2)} Ω)`);
  assert.ok(r25.compMsap.alphaTotalDbPerIn < r25.compSub.alphaTotalDbPerIn, 'mSAP smooth vertical trace has lower HF loss');
  assert.equal(r25.compSub.feasible, false, '25/25 µm is NOT feasible in Subtractive');
  assert.equal(r25.compMsap.feasible, true, '25/25 µm IS feasible in mSAP');

  // 10/10 µm SAP ABF preset: feasible in SAP, infeasible in mSAP
  const r10 = calcExtUhdiMsap(UHDI_PRESETS.sap_10);
  assert.equal(r10.compSap.feasible, true, '10/10 µm passes SAP');
  assert.equal(r10.compMsap.feasible, false, '10/10 µm fails mSAP floor');

  // Sierra UHDI p.32 erratum fix: 2116 / 3313 flagged as NON-spread standard woven glass
  const rNonSpread = calcExtUhdiMsap({ ...UHDI_PRESETS.msap_25, dielectricId: 'glass_2116' });
  assert.ok(
    rNonSpread.warnings.some((w) => w.code === 'NON_SPREAD_GLASS_UHDI'),
    '2116 flagged as non-spread glass for UHDI'
  );
  assert.equal(UHDI_DIELECTRIC_STYLES.glass_3313.isSpreadGlass, false, '3313 classified as non-spread');
  assert.equal(UHDI_DIELECTRIC_STYLES.glass_1037.isSpreadGlass, true, '1037 classified as spread glass');

  // Consistent capture pad annular ring audit (50 µm drill + 80 µm pad = 15 µm ring < 25 µm mSAP Class 3)
  const rRingFail = calcExtUhdiMsap({ ...UHDI_PRESETS.msap_25, microviaDrillUm: 50, capturePadUm: 80, ipcClass: 'Class 3' });
  assert.ok(rRingFail.warnings.some((w) => w.code === 'CAPTURE_RING_UNDERSIZE'), 'Undersized capture pad caught');
  assert.equal(rRingFail.minRecommendedCapturePadUm, 100, '50 µm + 2×25 µm = 100 µm recommended pad');
});

// ============================================================================
// 2. Track 2 — Controlled Impedance Pro (EXT-1 & EXT-12)
// ============================================================================
test('Wave 3 Track 2 (EXT-1 & EXT-12): Multi-ply Harmonic Dk, LPI Mask Drop, CPWG, BGA Neckdown & RSS 3σ Budget', () => {
  // Exact series-capacitor harmonic Dk_eff strictly less than arithmetic mean for unequal Dk plies
  const mp = computeMultiPlyPrepregDk(['1037', '7628']);
  const expectedHarm = 1 / ((1.4 / 8.9) / 3.55 + (7.5 / 8.9) / 4.38);
  approx(mp.dkHarmonic, expectedHarm, 0.001, 'Series-capacitor harmonic Dk');
  assert.ok(mp.dkHarmonic < mp.dkArithmetic, 'Harmonic Dk strictly < Arithmetic mean (Cauchy-Schwarz)');
  approx(mp.totalThicknessMils, 8.9, 0.01, '2-ply total pressed thickness');

  // Conformal LPI solder mask drops outer Microstrip Z0 (and does NOT shift buried Stripline)
  const msBare = evalTransmissionImpedance({ lineType: 'Microstrip', W: 8, S: 8, H1: 5, H2: 5, T: 1.4, er: 4.0, freqMHz: 1000, solderMaskMils: 0 });
  const msMask = evalTransmissionImpedance({ lineType: 'Microstrip', W: 8, S: 8, H1: 5, H2: 5, T: 1.4, er: 4.0, freqMHz: 1000, solderMaskMils: 1.0, solderMaskDk: 3.5 });
  assert.ok(msMask.z < msBare.z - 1.2 && msMask.z > msBare.z - 5.5, `1 mil LPI mask drops Z0 by ${(msMask.z - msBare.z).toFixed(2)} Ω`);

  // CPWG lateral GND loading lowers Z0 relative to bare Microstrip
  const cpwg = evalTransmissionImpedance({ lineType: 'CPWG', W: 8, S: 8, H1: 5, H2: 5, T: 1.4, er: 4.0, freqMHz: 1000, cpwGapMils: 5 });
  assert.ok(cpwg.z < msBare.z - 2.0, 'CPWG tight gap lowers Z0 vs bare Microstrip');

  // BGA Neckdown TDR audit: short 40 mil neckdown @ 50 ps is transparent; long 450 mil is NOT
  const layers = buildDefaultStackupLayers(6, 4.0, 0.012);
  const rShort = calcExtStackupPlanner({ layerCount: 6, layers, lineType: 'Microstrip', targetImpedance: 50, neckdownWidthMils: 4.0, neckdownLengthMils: 40, risetimePs: 50 });
  const rLong = calcExtStackupPlanner({ layerCount: 6, layers, lineType: 'Microstrip', targetImpedance: 50, neckdownWidthMils: 4.0, neckdownLengthMils: 450, risetimePs: 50 });
  assert.equal(rShort.neckdownAudit.transparent, true, '40 mil neckdown transparent @ 50 ps tr');
  assert.equal(rLong.neckdownAudit.transparent, false, '450 mil neckdown NOT transparent @ 50 ps tr');
  assert.ok(
    Math.abs(rLong.neckdownAudit.tdrEffectiveDeltaZOhm) > Math.abs(rShort.neckdownAudit.tdrEffectiveDeltaZOhm),
    'Long neckdown creates larger effective TDR impedance bump'
  );

  // EXT-12 2D Laplace Field Solver: RSS ±3σ sensitivity budget + Return Loss + Harmonic Stripline Dk
  const r12 = calcExtFieldSolver2d({
    topology: 'Inhomogeneous Stripline',
    pairMode: 'Single-Ended',
    widthMils: 6.0,
    h1Mils: 5.0,
    er1: 3.6,
    h2Mils: 5.0,
    er2: 4.4,
    gridQuality: 'Fast (72×44)',
  });
  assert.ok(r12.sensitivityBudget && r12.sensitivityBudget.rssDeltaZOhm > 0.5, 'EXT-12 RSS 3σ budget computed');
  assert.ok(Number.isFinite(r12.returnLossDb) && r12.returnLossDb > 0, 'EXT-12 TDR Return Loss finite');
  approx(r12.erHarmonicStrip, 10 / (5 / 3.6 + 5 / 4.4), 0.001, 'Inhomogeneous stripline exact harmonic Dk');
});

// ============================================================================
// 3. Track 3 — HDI Pro (EXT-8) & Material / Copper Libraries (EXT-4/7/15)
// ============================================================================
test('Wave 3 Track 3 (EXT-8/4/7/15): Exact NEXT L_sat = tr·vp/2, IPC-2226A Types I-VI, HVLP-2/3, Q-Glass & Megtron 7/8', () => {
  // Exact NEXT saturation length oracle fixing Sierra HDI p.40 missing /2:
  // tr = 100 ps (0.1 ns), Er = 4.0 -> vp = 5.9014 in/ns -> L_sat = 0.2951 in (7.49 mm)
  const rHdi = calcExtHdiBga(
    { bgaPitchMm: 0.35, bgaPadDiamMm: 0.19, bgaMatrixSize: 16, microviaDiamMm: 0.06, buildupDielMm: 0.05, signalRisetimePs: 100 },
    { er: 4.0 }
  );
  approx(rHdi.crosstalkAudit.nextSatLengthIn, 0.295, 0.003, 'Exact NEXT L_sat = tr*vp/2 (in)');
  assert.equal(rHdi.ipc2226Type, 'Type VI', '0.35 mm pitch maps to IPC-2226A Type VI ELIC');
  assert.ok(rHdi.crosstalkAudit.laserSystem.includes('UV Laser'), '<75 µm microvia mandates UV Laser');
  assert.ok(IPC2226_TYPES['Type III'] && BGA_PITCH_PRESETS['0.30'], 'IPC-2226A Types I-VI & 0.30 mm BGA preset exported');

  // EXT-4 Copper Foil Library: HVLP-3 < HVLP-2 < HVLP < VLP < RTF < STD
  assert.ok(
    ROUGHNESS_FOIL_PRESETS.HVLP3.rqUm < ROUGHNESS_FOIL_PRESETS.HVLP2.rqUm &&
      ROUGHNESS_FOIL_PRESETS.HVLP2.rqUm < ROUGHNESS_FOIL_PRESETS.HVLP.rqUm &&
      ROUGHNESS_FOIL_PRESETS.HVLP.rqUm < ROUGHNESS_FOIL_PRESETS.VLP.rqUm,
    'HVLP-3/HVLP-2 foil roughness ordering'
  );

  // EXT-7 Fiber Weave: 1037, 1086, Q-1078 Quartz spread glass
  assert.ok(GLASS_WEAVE_STYLES['1037'] && GLASS_WEAVE_STYLES['1086'] && GLASS_WEAVE_STYLES['Q-1078']);
  const fQ = calcExtFiberWeave({ glassStyle: 'Q-1078', protocolId: '112g-pam4', traceWidthMils: 4, pairSpacingMils: 5, traceLengthIn: 8 });
  const fNE = calcExtFiberWeave({ glassStyle: 'NE-1078', protocolId: '112g-pam4', traceWidthMils: 4, pairSpacingMils: 5, traceLengthIn: 8 });
  assert.ok(fQ.totalSkewWorstPs < fNE.totalSkewWorstPs, 'Quartz Q-1078 reduces FWE skew below NE-1078');

  // EXT-15 Laminates: Megtron 7, Megtron 8, Tachyon 100G, I-Tera MT40, RO3003, ABF GX-92
  const ids = new Set(IPC_LAMINATE_CATALOG.map((m) => m.id));
  for (const id of ['megtron7', 'megtron8', 'isola-tachyon100g', 'isola-itera-mt40', 'rogers-ro3003', 'abf-gx92']) {
    assert.ok(ids.has(id), `EXT-15 catalog includes ${id}`);
  }
});

// ============================================================================
// 4. EXT-16 3D CAD Studio (Full + Cutaway + Fields + Hover Probes) & MCP Tool
// ============================================================================
test('Wave 3 EXT-16 3D CAD Scene (Full & Exact z<=0 Cutaway) & MCP Tool build with zero NaN', () => {
  for (const preset of Object.values(UHDI_PRESETS)) {
    const res = calcExtUhdiMsap(preset);

    // Standalone 1-arg fallback
    const standalone = buildExtUhdiMsapScene(res);
    assert.ok(standalone.group && standalone.group.children.length > 6, `EXT-16 standalone (${preset.id})`);
    if (standalone.animate) standalone.animate(0.8, 0.016);

    // Full extCtx CAD Studio (cutaway false & true)
    for (const cutaway of [false, true]) {
      const ctx = makeMockExtCtx({ cutaway, showFields: true });
      const cam = buildExtUhdiMsapScene(ctx, preset, res, { units: 'Metric' });
      assert.ok(Array.isArray(cam.pos) && Array.isArray(cam.target), `EXT-16 cam (${preset.id}, cut=${cutaway})`);

      let meshes = 0;
      let probes = 0;
      ctx.root.updateMatrixWorld(true);
      const box = new THREE.Box3().setFromObject(ctx.root);
      ctx.root.traverse((obj) => {
        if (obj.isMesh && obj.geometry) {
          meshes++;
          if (obj.userData?.probe) probes++;
          const arr = obj.geometry.attributes?.position?.array;
          if (arr) {
            for (let i = 0; i < arr.length; i++) {
              assert.ok(Number.isFinite(arr[i]), `EXT-16 NaN vertex (${preset.id}, cut=${cutaway})`);
            }
          }
        }
      });
      assert.ok(meshes >= 14, `EXT-16 ${preset.id} cut=${cutaway}: expected >=14 meshes, got ${meshes}`);
      assert.ok(probes >= 6, `EXT-16 ${preset.id} cut=${cutaway}: expected >=6 probes, got ${probes}`);
      if (cutaway) {
        assert.ok(box.max.z <= 0.16, `EXT-16 ${preset.id} cutaway maxZ=${box.max.z.toFixed(2)} clean near z=0`);
      }
      // Verify zero trace-vs-BGA-ball collision across every preset
      const balls = [];
      const traces = [];
      ctx.root.traverse((obj) => {
        if (!obj.isMesh || !obj.geometry) return;
        const b = new THREE.Box3().setFromObject(obj);
        if (obj.geometry.type === 'SphereGeometry') balls.push(b);
        if (obj.geometry.type === 'ExtrudeGeometry') traces.push(b);
      });
      for (const tb of traces) {
        for (const bb of balls) {
          if (tb.max.z < bb.min.z || tb.min.z > bb.max.z) continue;
          const gapX = Math.max(bb.min.x - tb.max.x, tb.min.x - bb.max.x);
          assert.ok(gapX > 0.08, `EXT-16 ${preset.id}: trace collides with BGA ball (gapX=${gapX.toFixed(3)})`);
        }
      }
      for (const fn of ctx.animators) fn(1.5, 0.016);
    }
  }

  // Verify MCP dispatch for EXT-16
  const mcp16 = dispatchMcpToolCall('calc_ext_uhdi_msap', { processNode: 'msap', traceWidthUm: 25, traceSpaceUm: 25 });
  assert.ok(Number.isFinite(mcp16.active.z0Ohm) && mcp16.active.z0Ohm > 10);
});

test('Full Workbench SSR Integrity: <App />, <Viewport3D />, <TabWorkspace />, <ModuleSweepChart /> across all 35 modules', async () => {
  const React = (await import('react')).default;
  const { renderToStaticMarkup } = await import('react-dom/server');
  const { createServer } = await import('vite');

  const server = await createServer({
    server: { middlewareMode: true },
    appType: 'custom',
    logLevel: 'error',
    ssr: { external: ['react', 'react-dom', 'recharts', 'lucide-react', 'three'] },
  });

  try {
    const pick = (m, k) => m[k] || m.default;
    const App = (await server.ssrLoadModule('/src/App.jsx')).default;
    const appHtml = renderToStaticMarkup(React.createElement(App));
    assert.ok(appHtml.length > 10000, 'Full <App /> root rendered');
    assert.equal(appHtml.includes('WORKBENCH RENDER RECOVERY'), false, 'No ErrorBoundary recovery screen on <App />');
    assert.equal(/\bNaN\b/.test(appHtml), false, 'No NaN in <App />');
    assert.equal(/\bundefined\b/.test(appHtml), false, 'No undefined in <App />');

    const { MODULES } = await server.ssrLoadModule('/src/registry/modules.js');
    const TabWorkspace = pick(await server.ssrLoadModule('/src/components/TabWorkspace.jsx'), 'TabWorkspace');
    const Viewport3D = pick(await server.ssrLoadModule('/src/components/Viewport3D.jsx'), 'Viewport3D');
    const ModuleSweepChart = pick(await server.ssrLoadModule('/src/components/ModuleSweepChart.jsx'), 'ModuleSweepChart');
    const { DEFAULT_GLOBAL_OPTIONS, DEFAULT_PROGRAM_OPTIONS } = await server.ssrLoadModule('/src/engine/units.js');

    const noop = () => {};
    for (const mod of MODULES) {
      const inputs = structuredClone(mod.defaultInputs);
      const result = mod.calculator(inputs, DEFAULT_GLOBAL_OPTIONS, DEFAULT_PROGRAM_OPTIONS);
      for (const [name, Comp] of [
        ['TabWorkspace', TabWorkspace],
        ['Viewport3D', Viewport3D],
        ['ModuleSweepChart', ModuleSweepChart],
      ]) {
        const html = renderToStaticMarkup(
          React.createElement(Comp, {
            activeModule: mod,
            inputs,
            result,
            globalOpts: DEFAULT_GLOBAL_OPTIONS,
            programOpts: DEFAULT_PROGRAM_OPTIONS,
            onChange: noop,
            onGlobalChange: noop,
            onResetModule: noop,
          })
        );
        assert.equal(/\bNaN\b/.test(html), false, `No NaN in ${mod.id} ${name}`);
        assert.equal(/\bundefined\b/.test(html), false, `No undefined in ${mod.id} ${name}`);
      }
    }
  } finally {
    await server.close();
  }
});

test('Real SceneManager 3D Integrity: ALL 35 scenes × cutaway × showFields have finite camera, Box3, sprites & 0 errors', async () => {
  const prevDoc = globalThis.document;
  globalThis.document = {
    createElement() {
      return {
        width: 512,
        height: 128,
        getContext() {
          const ctx2d = {
            clearRect() {}, fillRect() {}, strokeRect() {}, beginPath() {}, roundRect() {},
            moveTo() {}, lineTo() {}, closePath() {}, fill() {}, stroke() {}, arc() {},
            ellipse() {}, quadraticCurveTo() {}, bezierCurveTo() {}, setLineDash() {},
            save() {}, restore() {}, translate() {}, rotate() {}, scale() {}, clip() {},
            drawImage() {}, putImageData() {},
            createImageData(w, h) { return { width: w, height: h, data: new Uint8ClampedArray(w * h * 4) }; },
            measureText(s) { return { width: (s?.length || 5) * 14 }; },
            fillText() {}, strokeText() {},
            createLinearGradient() { return { addColorStop() {} }; },
            createRadialGradient() { return { addColorStop() {} }; },
          };
          return new Proxy(ctx2d, {
            get(t, p) { return p in t ? t[p] : () => {}; },
            set(t, p, v) { t[p] = v; return true; },
          });
        },
      };
    },
  };
  const origErr = console.error;
  const sceneErrors = [];
  console.error = (...args) => sceneErrors.push(args.map(String).join(' '));

  try {
    const { SceneManager } = await import('../src/viewer3d/SceneManager.js');
    const { MODULES } = await import('../src/registry/modules.js');
    const { DEFAULT_GLOBAL_OPTIONS, DEFAULT_PROGRAM_OPTIONS } = await import('../src/engine/units.js');

    const mgr = Object.create(SceneManager.prototype);
    mgr.fr4Tex = null; mgr.coreTex = null; mgr.ptfTex = null;
    mgr.nicrTex = null; mgr.graniteTex = null; mgr.brushedSteelTex = null;
    mgr.mats = mgr._createSharedMaterials();
    mgr.activeGroup = new THREE.Group();
    mgr.animators = [];
    mgr.wireframe = false;
    mgr.sceneKey = null;
    mgr.defaultCamPos = new THREE.Vector3();
    mgr.defaultTarget = new THREE.Vector3();
    mgr.camera = new THREE.PerspectiveCamera(40, 1.33, 0.1, 100);
    mgr.controls = { target: new THREE.Vector3(), update() {} };

    for (const mod of MODULES) {
      const inputs = structuredClone(mod.defaultInputs);
      const res = mod.calculator(inputs, DEFAULT_GLOBAL_OPTIONS, DEFAULT_PROGRAM_OPTIONS);
      for (const cutaway of [false, true]) {
        for (const showFields of [true, false]) {
          mgr.cutaway = cutaway;
          mgr.showFields = showFields;
          mgr.sceneKey = null;
          mgr.updateScene(mod.sceneKey, inputs, res, DEFAULT_GLOBAL_OPTIONS, true);
          mgr.activeGroup.updateMatrixWorld(true);

          assert.ok(mgr.activeGroup.children.length > 0, `${mod.sceneKey} empty activeGroup`);
          const box = new THREE.Box3().setFromObject(mgr.activeGroup);
          assert.equal(box.isEmpty(), false, `${mod.sceneKey} empty Box3`);
          for (const v of [box.min.x, box.min.y, box.min.z, box.max.x, box.max.y, box.max.z]) {
            assert.ok(typeof v === 'number' && Number.isFinite(v), `${mod.sceneKey} non-finite Box3`);
          }
          for (const v of [
            mgr.camera.position.x, mgr.camera.position.y, mgr.camera.position.z,
            mgr.controls.target.x, mgr.controls.target.y, mgr.controls.target.z,
          ]) {
            assert.ok(typeof v === 'number' && Number.isFinite(v), `${mod.sceneKey} camera NaN (cut=${cutaway}, fields=${showFields})`);
          }
          mgr.activeGroup.traverse((o) => {
            for (const v of [o.position.x, o.position.y, o.position.z, o.scale.x, o.scale.y, o.scale.z]) {
              assert.ok(typeof v === 'number' && Number.isFinite(v), `${mod.sceneKey} bad transform on ${o.type}: ${v}`);
            }
          });
          for (const fn of mgr.animators) fn(1.25, 0.016);
        }
      }
    }
    assert.equal(sceneErrors.length, 0, `SceneManager errors: ${sceneErrors.join(' | ')}`);
  } finally {
    console.error = origErr;
    globalThis.document = prevDoc;
  }
});

test('Center-Pane Layout & Dropdown Lint: ZERO viewport-breakpoint card splits across all 35 tabs', async () => {
  const fs = await import('node:fs');
  const path = await import('node:path');
  const tabsDir = path.resolve('src/components/tabs');
  const files = fs.readdirSync(tabsDir).filter((f) => f.endsWith('.jsx')).sort();
  assert.ok(files.length >= 10, `Expected >= 10 tab files, found ${files.length}`);

  const forbiddenPatterns = [
    /\bxl:grid-cols-(12|9|5|4)\b/,
    /\b2xl:grid-cols-(12|2)\b/,
    /\b(xl|2xl):col-span-\d+\b/,
    /\bmd:grid-cols-3\b/,
  ];

  const violations = [];
  for (const file of files) {
    const content = fs.readFileSync(path.join(tabsDir, file), 'utf8');
    const lines = content.split('\n');
    lines.forEach((line, idx) => {
      for (const re of forbiddenPatterns) {
        if (re.test(line)) {
          violations.push(`${file}:${idx + 1} matched ${re}: ${line.trim()}`);
        }
      }
      // Also guard against <SelectField> placed directly inside a 4-column grid container
      if (/<SelectField\b/.test(line)) {
        for (let j = idx - 1; j >= Math.max(0, idx - 12); j--) {
          if (/\b(?:sm:|md:|lg:|xl:)?grid-cols-4\b/.test(lines[j])) {
            violations.push(`${file}:${idx + 1} <SelectField> inside cramped 4-column grid at line ${j + 1}`);
            break;
          }
          if (/\bgrid-cols-[123]\b/.test(lines[j])) break;
        }
      }
    });
  }
  assert.deepEqual(violations, [], `Layout/dropdown violations found:\n${violations.join('\n')}`);
});

test('EXT-3 Solid Cutaway 3D Integrity: strict z <= 0.02 half-section, zero overhang & bold framing', async () => {
  const prevDoc = globalThis.document;
  globalThis.document = {
    createElement() {
      return {
        width: 512,
        height: 128,
        getContext() {
          return new Proxy({}, {
            get(_, p) {
              if (p === 'measureText') return (s) => ({ width: (s?.length || 5) * 14 });
              if (p === 'createLinearGradient' || p === 'createRadialGradient') return () => ({ addColorStop() {} });
              if (p === 'createImageData') return (w, h) => ({ width: w, height: h, data: new Uint8ClampedArray(w * h * 4) });
              return () => {};
            },
            set(t, p, v) { t[p] = v; return true; },
          });
        },
      };
    },
  };
  try {
    const { SceneManager } = await import('../src/viewer3d/SceneManager.js');
    const { MODULES } = await import('../src/registry/modules.js');
    const { DEFAULT_GLOBAL_OPTIONS, DEFAULT_PROGRAM_OPTIONS } = await import('../src/engine/units.js');

    const mgr = Object.create(SceneManager.prototype);
    mgr.fr4Tex = null; mgr.coreTex = null; mgr.ptfTex = null;
    mgr.nicrTex = null; mgr.graniteTex = null; mgr.brushedSteelTex = null;
    mgr.mats = mgr._createSharedMaterials();
    mgr.activeGroup = new THREE.Group();
    mgr.animators = [];
    mgr.wireframe = false;
    mgr.sceneKey = null;
    mgr.defaultCamPos = new THREE.Vector3();
    mgr.defaultTarget = new THREE.Vector3();
    mgr.camera = new THREE.PerspectiveCamera(40, 560 / 480, 0.1, 100);
    mgr.controls = { target: new THREE.Vector3(), update() { mgr.camera.lookAt(this.target); } };

    const mod = MODULES.find((m) => m.sceneKey === 'ext-dfm-mask-ring');
    for (const variant of [
      { maskColor: 'Green', smdPackage: '0402', ipcClass: 'Class 2' },
      { maskColor: 'Matte Black', smdPackage: '0201', ipcClass: 'Class 3' },
      { maskColor: 'Blue', smdPackage: '0603', ipcClass: 'Level A' },
    ]) {
      const inputs = { ...structuredClone(mod.defaultInputs), ...variant };
      const res = mod.calculator(inputs, DEFAULT_GLOBAL_OPTIONS, DEFAULT_PROGRAM_OPTIONS);
      mgr.cutaway = true;
      mgr.showFields = true;
      mgr.sceneKey = null;
      mgr.updateScene(mod.sceneKey, inputs, res, DEFAULT_GLOBAL_OPTIONS, true);
      mgr.activeGroup.updateMatrixWorld(true);
      mgr.camera.lookAt(mgr.controls.target);
      mgr.camera.updateMatrixWorld(true);
      mgr.camera.updateProjectionMatrix();

      const meshBox = new THREE.Box3();
      mgr.activeGroup.traverse((o) => {
        if (o.isMesh && o.geometry) {
          o.updateWorldMatrix(true, false);
          o.geometry.computeBoundingBox();
          if (o.geometry.boundingBox && !o.geometry.boundingBox.isEmpty()) {
            meshBox.union(o.geometry.boundingBox.clone().applyMatrix4(o.matrixWorld));
          }
        }
      });
      assert.ok(meshBox.max.z <= 0.02, `EXT-3 ${variant.maskColor} cutaway leaked +Z: ${meshBox.max.z}`);
      assert.ok(meshBox.min.x >= -2.75 && meshBox.max.x <= 2.75, `EXT-3 X overhang: [${meshBox.min.x}, ${meshBox.max.x}]`);

      const corners = [
        new THREE.Vector3(meshBox.min.x, meshBox.min.y, meshBox.min.z),
        new THREE.Vector3(meshBox.max.x, meshBox.min.y, meshBox.min.z),
        new THREE.Vector3(meshBox.min.x, meshBox.max.y, meshBox.min.z),
        new THREE.Vector3(meshBox.max.x, meshBox.max.y, meshBox.min.z),
        new THREE.Vector3(meshBox.min.x, meshBox.min.y, meshBox.max.z),
        new THREE.Vector3(meshBox.max.x, meshBox.min.y, meshBox.max.z),
        new THREE.Vector3(meshBox.min.x, meshBox.max.y, meshBox.max.z),
        new THREE.Vector3(meshBox.max.x, meshBox.max.y, meshBox.max.z),
      ];
      let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
      for (const c of corners) {
        c.project(mgr.camera);
        minX = Math.min(minX, c.x); maxX = Math.max(maxX, c.x);
        minY = Math.min(minY, c.y); maxY = Math.max(maxY, c.y);
      }
      const wPct = ((maxX - minX) / 2) * 100;
      const hPct = ((maxY - minY) / 2) * 100;
      assert.ok(wPct >= 65 && hPct >= 35, `EXT-3 weak framing: ${wPct.toFixed(0)}%W × ${hPct.toFixed(0)}%H`);
    }
  } finally {
    globalThis.document = prevDoc;
  }
});


