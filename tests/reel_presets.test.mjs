import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import assert from 'node:assert/strict';
import {
  REEL_PRESETS,
  REEL_PRESET_MAP,
  REEL_DOMAINS,
  findReelPreset,
  getPresetsForModule,
} from '../src/data/reelPresets.js';
import {
  APPROVED_REALLAB_VIDEO_REELS,
  CASE_LAB_ITEMS,
  CASE_LAB_MAP,
  CASE_ROLES,
  buildEcoNoteText,
  computeParameterDeltas,
  findCaseLabItem,
  getCasesForModule,
} from '../src/data/caseLab.js';
import { MODULE_MAP } from '../src/registry/modules.js';
import { buildModuleKpiSummary } from '../src/engine/kpiSummary.js';
import {
  DEFAULT_GLOBAL_OPTIONS,
  DEFAULT_PROGRAM_OPTIONS,
} from '../src/engine/units.js';

test('Reel Presets registry covers all 24 active reels plus #25 preview with unique IDs & reelNumbers', () => {
  assert.ok(REEL_PRESETS.length >= 25, `Expected >=25 presets, got ${REEL_PRESETS.length}`);
  const ids = new Set();
  const nums = new Set();
  for (const preset of REEL_PRESETS) {
    assert.ok(preset.id && !ids.has(preset.id), `Duplicate or empty id: ${preset.id}`);
    assert.ok(Number.isInteger(preset.reelNumber) && !nums.has(preset.reelNumber), `Duplicate reelNumber: ${preset.reelNumber}`);
    assert.ok(REEL_PRESET_MAP[preset.id] === preset);
    assert.ok(REEL_DOMAINS.includes(preset.domain), `Invalid domain ${preset.domain} for ${preset.id}`);
    assert.ok(MODULE_MAP[preset.moduleId], `Unknown moduleId ${preset.moduleId} for ${preset.id}`);
    assert.ok(preset.presetCode.includes(`#${String(preset.reelNumber).padStart(2, '0')}`), `presetCode missing #XX: ${preset.presetCode}`);
    ids.add(preset.id);
    nums.add(preset.reelNumber);
  }
  for (let n = 1; n <= 24; n++) {
    assert.ok(nums.has(n), `Missing active Reel #${n}`);
  }
});

test('Case Lab: every ECO step (Rev A -> ECO #1..#N -> Rev B) executes cleanly across all 25 cases with zero NaN', () => {
  assert.equal(CASE_LAB_ITEMS.length, REEL_PRESETS.length);
  for (const item of CASE_LAB_ITEMS) {
    assert.equal(CASE_LAB_MAP[item.id], item);
    assert.ok(CASE_ROLES.includes(item.role), `Invalid engineering role ${item.role} for ${item.caseCode}`);
    assert.ok(item.ticket.symptom && item.ticket.rootCause, `Incomplete failure ticket for ${item.caseCode}`);
    assert.ok(item.steps.length >= 2, `Expected >=2 ECO steps for ${item.caseCode}`);

    const mod = MODULE_MAP[item.moduleId];
    for (const step of item.steps) {
      const inputs = { ...mod.defaultInputs, ...step.inputs };
      const res = mod.calculator(inputs, DEFAULT_GLOBAL_OPTIONS, DEFAULT_PROGRAM_OPTIONS);
      assert.ok(res && typeof res === 'object', `Empty result for ${item.caseCode} (${step.id})`);
      for (const [k, v] of Object.entries(res)) {
        if (typeof v === 'number') {
          assert.ok(!Number.isNaN(v), `NaN output ${k} in ${item.caseCode} (${step.id})`);
        }
      }
      const kpi = buildModuleKpiSummary(mod, inputs, res, DEFAULT_GLOBAL_OPTIONS, '.');
      assert.ok(kpi && kpi.release && kpi.release.signal, `Missing KPI release for ${item.caseCode} (${step.id})`);
    }

    // Verified final Rev B state must NEVER remain in critical 'red' failure
    const finalStep = item.steps[item.steps.length - 1];
    const finalInputs = { ...mod.defaultInputs, ...finalStep.inputs };
    const finalRes = mod.calculator(finalInputs, DEFAULT_GLOBAL_OPTIONS, DEFAULT_PROGRAM_OPTIONS);
    const finalKpi = buildModuleKpiSummary(mod, finalInputs, finalRes, DEFAULT_GLOBAL_OPTIONS, '.');
    assert.notEqual(
      finalKpi.release.tone,
      'red',
      `Final Rev B still critical red for ${item.caseCode}: ${finalKpi.release.note}`
    );

    // Every approved Real-Lab case must resolve to a real 9:16 MP4 master;
    // unapproved/legacy cases must NEVER expose video streams in Video Lab
    if (APPROVED_REALLAB_VIDEO_REELS.has(item.reelNumber)) {
      assert.equal(item.hasApprovedVideo, true, `Expected hasApprovedVideo=true for ${item.caseCode}`);
      assert.equal(item.videoStatus, 'reallab', `Expected videoStatus='reallab' for ${item.caseCode}`);
      assert.ok(item.localVideoFile && item.localVideoFile.endsWith('_9x16.mp4'), `Expected 9x16 MP4 for ${item.caseCode}`);
      const absPath = path.resolve('demos/ALL_REELS/01_Reels_9x16_Masters', item.localVideoFile);
      assert.ok(fs.existsSync(absPath), `Missing local MP4 master for ${item.caseCode}: ${absPath}`);
    } else {
      assert.equal(item.hasApprovedVideo, false, `Legacy/unapproved ${item.caseCode} must not expose Video Lab`);
      assert.equal(item.localVideoFile, null, `Legacy ${item.caseCode} must not set localVideoFile`);
      assert.equal(item.localVideoUrl, null, `Legacy ${item.caseCode} must not set localVideoUrl`);
      assert.equal(item.drivePreviewUrl, null, `Legacy ${item.caseCode} must not set drivePreviewUrl`);
    }
  }

  // Strictly enforce exact approved Real-Lab video set (22/26 — Wave 1 100% + Wave 2 #03, #13, #12, #10, #09!)
  const approvedNums = CASE_LAB_ITEMS.filter((c) => c.hasApprovedVideo)
    .map((c) => c.reelNumber)
    .sort((a, b) => a - b);
  assert.deepEqual(approvedNums, [1, 3, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26]);
});

test('Case Lab deep links (?case= / ?reel=), Parameter Deltas & ECO Review Note generator work accurately', () => {
  assert.equal(findReelPreset('24')?.id, 'reel-24-swiss-cheese');
  assert.equal(findCaseLabItem('CASE-24')?.id, 'reel-24-swiss-cheese');
  assert.equal(findCaseLabItem('01')?.videoStatus, 'reallab');
  assert.equal(findCaseLabItem('03')?.videoStatus, 'reallab');
  assert.equal(findCaseLabItem('09')?.videoStatus, 'reallab');
  assert.equal(findCaseLabItem('10')?.videoStatus, 'reallab');
  assert.equal(findCaseLabItem('12')?.videoStatus, 'reallab');
  assert.equal(findCaseLabItem('13')?.videoStatus, 'reallab');
  assert.equal(findCaseLabItem('07')?.caseCode, 'CASE-07');
  assert.equal(findCaseLabItem('08')?.videoStatus, 'reallab');
  assert.equal(findCaseLabItem('11')?.videoStatus, 'reallab');
  assert.equal(findCaseLabItem('14')?.videoStatus, 'reallab');
  assert.equal(findCaseLabItem('15')?.videoStatus, 'reallab');
  assert.equal(findCaseLabItem('16')?.videoStatus, 'reallab');
  assert.equal(findCaseLabItem('17')?.videoStatus, 'reallab');
  assert.equal(findCaseLabItem('21')?.videoStatus, 'reallab');
  assert.equal(findCaseLabItem('22')?.videoStatus, 'reallab');
  assert.equal(findCaseLabItem('25')?.videoStatus, 'reallab');
  assert.equal(findCaseLabItem('26')?.videoStatus, 'reallab');
  assert.equal(findCaseLabItem('06')?.videoStatus, 'queued');
  assert.equal(findCaseLabItem(''), null);

  const c24 = findCaseLabItem('24');
  assert.equal(c24.steps.length, 4);
  const deltas = computeParameterDeltas(c24.steps[0].inputs, c24.steps[3].inputs);
  assert.ok(deltas.some((d) => d.key === 'antipadDiamMm' && d.before === 0.77 && d.after === 0.45));
  assert.ok(deltas.some((d) => d.key === 'powerViaCount' && d.before === 8 && d.after === 40));

  // Strict zero-undefined & UI-subtab isolation regression across ALL 25 cases (e.g. CASE-19 Cavities subtab!)
  const c19 = findCaseLabItem('19');
  const mod19 = MODULE_MAP[c19.moduleId];
  const c19SubtabOnly = computeParameterDeltas(
    c19.steps[0].inputs,
    { ...mod19.defaultInputs, ...c19.steps[0].inputs, activeSubtab: 'Cavities' },
    mod19.defaultInputs
  );
  assert.equal(c19SubtabOnly.length, 0, 'Switching activeSubtab must produce 0 engineering parameter deltas');
  for (const c of CASE_LAB_ITEMS) {
    const mod = MODULE_MAP[c.moduleId];
    const revA = c.steps[0].inputs;
    const revB = c.steps[c.steps.length - 1].inputs;
    const dAll = computeParameterDeltas(revA, { ...mod.defaultInputs, ...revB }, mod.defaultInputs);
    for (const d of dAll) {
      assert.notEqual(d.before, undefined, `Undefined before value on ${c.caseCode}.${d.key}`);
      assert.notEqual(d.after, undefined, `Undefined after value on ${c.caseCode}.${d.key}`);
      assert.notEqual(d.key, 'activeSubtab', `UI key activeSubtab leaked into ${c.caseCode} deltas`);
    }
  }

  // Verify flagship Real-Lab cases reach full green PASS in Rev B
  for (const n of [24, 23, 7, 20, 25, 26]) {
    const c = findCaseLabItem(String(n));
    const mod = MODULE_MAP[c.moduleId];
    const lastInp = { ...mod.defaultInputs, ...c.steps[c.steps.length - 1].inputs };
    const lastKpi = buildModuleKpiSummary(
      mod,
      lastInp,
      mod.calculator(lastInp, DEFAULT_GLOBAL_OPTIONS, DEFAULT_PROGRAM_OPTIONS),
      DEFAULT_GLOBAL_OPTIONS,
      '.'
    );
    assert.equal(lastKpi.release.tone, 'green', `Expected green PASS for ${c.caseCode} Rev B, got ${lastKpi.release.tone}: ${lastKpi.release.note}`);
  }

  const mod24 = MODULE_MAP[c24.moduleId];
  const note = buildEcoNoteText({
    caseItem: c24,
    moduleMeta: mod24,
    stepIndex: 3,
    activeInputs: c24.steps[3].inputs,
    kpiSummary: { release: { signal: 'PASS', note: 'IR Drop 11.6 mV' } },
    originUrl: 'https://toolkit.smtinsider.dev/',
  });
  assert.ok(note.includes('CASE-24'));
  assert.ok(note.includes('antipadDiamMm: 0.77 -> 0.45'));
  assert.ok(note.includes('?case=24&step=3'));

  assert.ok(getPresetsForModule('pdn').some((p) => p.reelNumber === 7));
  assert.ok(getCasesForModule('ext-ir-planar-mag').some((c) => c.caseCode === 'CASE-24'));
});

test('Case Lab UI components follow React Rules of Hooks across empty -> active -> spec renders', async () => {
  const { createServer } = await import('vite');
  const React = (await import('react')).default;
  const { renderToStaticMarkup } = await import('react-dom/server');

  const vite = await createServer({
    server: { middlewareMode: true },
    appType: 'custom',
    logLevel: 'silent',
  });
  try {
    const { default: ActiveCaseWorkbench } = await vite.ssrLoadModule('/src/components/ActiveCaseWorkbench.jsx');
    const { default: CaseVideoLabPane } = await vite.ssrLoadModule('/src/components/CaseVideoLabPane.jsx');
    const { default: CaseLabModal } = await vite.ssrLoadModule('/src/components/CaseLabModal.jsx');

    // Verify ActiveCaseWorkbench root sticky bar includes shrink-0 & follows React Rules of Hooks
    const src = fs.readFileSync('src/components/ActiveCaseWorkbench.jsx', 'utf8');
    assert.ok(
      src.includes('no-print shrink-0 sticky top-0'),
      'ActiveCaseWorkbench sticky bar must include shrink-0 to prevent flexbox height collapse'
    );
    const returnNullIdx = src.indexOf('if (!current) return null;');
    assert.ok(returnNullIdx > 0, 'Expected early return guard in ActiveCaseWorkbench');
    const afterEarlyReturn = src.slice(returnNullIdx);
    assert.ok(
      !/\buse(State|Effect|Memo|Callback|Ref)\s*\(/.test(afterEarlyReturn),
      'Hooks must never be called after early return in ActiveCaseWorkbench'
    );

    // Render empty module -> active CASE-24 across all 4 ECO steps -> CASE-25 spec
    const htmlEmpty = renderToStaticMarkup(
      React.createElement(ActiveCaseWorkbench, { moduleId: 'via-properties', activeInputs: {} })
    );
    assert.equal(htmlEmpty, '');

    const c24 = findCaseLabItem('24');
    for (let s = 0; s < c24.steps.length; s++) {
      const htmlStep = renderToStaticMarkup(
        React.createElement(ActiveCaseWorkbench, {
          moduleId: c24.moduleId,
          activeCaseState: { id: c24.id, stepIndex: s, isCustomBoard: false },
          activeInputs: c24.steps[s].inputs,
          rightPaneMode: 'split',
        })
      );
      assert.ok(htmlStep.includes('CASE-24'));
      assert.ok(htmlStep.includes(c24.steps[s].tag));
    }

    // Render CaseVideoLabPane for null, interactive CASE-24, and spec CASE-25
    const htmlNullVid = renderToStaticMarkup(React.createElement(CaseVideoLabPane, { caseItem: null }));
    assert.ok(htmlNullVid.includes('No Failure Analysis Case Loaded'));

    const htmlVid24 = renderToStaticMarkup(
      React.createElement(CaseVideoLabPane, { caseItem: c24, activeStepIndex: 1, compact: true })
    );
    assert.ok(htmlVid24.includes('/media/cases/24_SMTInsider_Power_Plane_IR_Drop_Swiss_Cheese_v2_9x16.mp4'));

    const c25 = findCaseLabItem('25');
    const htmlVid25 = renderToStaticMarkup(
      React.createElement(CaseVideoLabPane, { caseItem: c25, activeStepIndex: 0 })
    );
    assert.ok(htmlVid25.includes('/media/cases/25_SMTInsider_SerDes_112G_PAM4_Channel_v2_9x16.mp4'));

    const c26 = findCaseLabItem('26');
    const htmlVid26 = renderToStaticMarkup(
      React.createElement(CaseVideoLabPane, { caseItem: c26, activeStepIndex: 0 })
    );
    assert.ok(htmlVid26.includes('/media/cases/26_SMTInsider_2D_EM_Field_Solver_Impedance_v2_9x16.mp4'));

    const c22 = findCaseLabItem('22');
    const htmlVid22 = renderToStaticMarkup(
      React.createElement(CaseVideoLabPane, { caseItem: c22, activeStepIndex: 0 })
    );
    assert.ok(htmlVid22.includes('/media/cases/22_SMTInsider_EMI_Shield_Can_Slots_v2_9x16.mp4'));

    const c21 = findCaseLabItem('21');
    const htmlVid21 = renderToStaticMarkup(
      React.createElement(CaseVideoLabPane, { caseItem: c21, activeStepIndex: 0 })
    );
    assert.ok(htmlVid21.includes('/media/cases/21_SMTInsider_UHDI_mSAP_vs_Subtractive_v2_9x16.mp4'));

    const c17 = findCaseLabItem('17');
    const htmlVid17 = renderToStaticMarkup(
      React.createElement(CaseVideoLabPane, { caseItem: c17, activeStepIndex: 0 })
    );
    assert.ok(htmlVid17.includes('/media/cases/17_SMTInsider_Fiber_Weave_Skew_PAM4_v2_9x16.mp4'));

    const c16 = findCaseLabItem('16');
    const htmlVid16 = renderToStaticMarkup(
      React.createElement(CaseVideoLabPane, { caseItem: c16, activeStepIndex: 0 })
    );
    assert.ok(htmlVid16.includes('/media/cases/16_SMTInsider_Return_Vias_Backdrill_v2_9x16.mp4'));

    const c15 = findCaseLabItem('15');
    const htmlVid15 = renderToStaticMarkup(
      React.createElement(CaseVideoLabPane, { caseItem: c15, activeStepIndex: 0 })
    );
    assert.ok(htmlVid15.includes('/media/cases/15_SMTInsider_BGA_Head_in_Pillow_v3_9x16.mp4'));

    const c14 = findCaseLabItem('14');
    const htmlVid14 = renderToStaticMarkup(
      React.createElement(CaseVideoLabPane, { caseItem: c14, activeStepIndex: 0 })
    );
    assert.ok(htmlVid14.includes('/media/cases/14_SMTInsider_Copper_Roughness_HVLP4_v2_9x16.mp4'));

    const c13 = findCaseLabItem('13');
    const htmlVid13 = renderToStaticMarkup(
      React.createElement(CaseVideoLabPane, { caseItem: c13, activeStepIndex: 0 })
    );
    assert.ok(htmlVid13.includes('/media/cases/13_v2_SMTInsider_Crosstalk_3W_vs_3H_v2_9x16.mp4'));

    const c12 = findCaseLabItem('12');
    const htmlVid12 = renderToStaticMarkup(
      React.createElement(CaseVideoLabPane, { caseItem: c12, activeStepIndex: 0 })
    );
    assert.ok(htmlVid12.includes('/media/cases/12_SMTInsider_MLCC_DC_Bias_Derating_v2_9x16.mp4'));

    const c10 = findCaseLabItem('10');
    const htmlVid10 = renderToStaticMarkup(
      React.createElement(CaseVideoLabPane, { caseItem: c10, activeStepIndex: 0 })
    );
    assert.ok(htmlVid10.includes('/media/cases/10_SMTInsider_ESD_TVS_Stub_v2_9x16.mp4'));

    const c09 = findCaseLabItem('9');
    const htmlVid09 = renderToStaticMarkup(
      React.createElement(CaseVideoLabPane, { caseItem: c09, activeStepIndex: 0 })
    );
    assert.ok(htmlVid09.includes('/media/cases/09_SMTInsider_BGA_VIPPO_v2_9x16.mp4'));

    const c06 = findCaseLabItem('6');
    const htmlVid06 = renderToStaticMarkup(
      React.createElement(CaseVideoLabPane, { caseItem: c06, activeStepIndex: 0 })
    );
    assert.ok(!htmlVid06.includes('<video'));

    // Render CaseLabModal
    const htmlModal = renderToStaticMarkup(
      React.createElement(CaseLabModal, {
        activeCaseState: { id: c24.id, stepIndex: 0, isCustomBoard: false },
        onClose: () => {},
        onOpenCase: () => {},
        onOpenCaseWithVideo: () => {},
        onOpenCaseAbDiff: () => {},
        onCopyCaseLink: () => {},
      })
    );
    assert.ok(htmlModal.includes('SMTInsider Engineering Case Lab'));
    assert.ok(htmlModal.includes('CASE-24'));
    assert.ok(htmlModal.includes('CASE-07'));
    assert.ok(htmlModal.includes('CASE-25'));
    assert.ok(htmlModal.includes('CASE-26'));
  } finally {
    await vite.close();
  }
});
