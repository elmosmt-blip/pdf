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

    // Every case with localVideoFile must resolve to a real MP4 master in demos/ALL_REELS/01_Reels_9x16_Masters
    if (item.localVideoFile) {
      const absPath = path.resolve('demos/ALL_REELS/01_Reels_9x16_Masters', item.localVideoFile);
      assert.ok(fs.existsSync(absPath), `Missing local MP4 master for ${item.caseCode}: ${absPath}`);
    }
  }
});

test('Case Lab deep links (?case= / ?reel=), Parameter Deltas & ECO Review Note generator work accurately', () => {
  assert.equal(findReelPreset('24')?.id, 'reel-24-swiss-cheese');
  assert.equal(findCaseLabItem('CASE-24')?.id, 'reel-24-swiss-cheese');
  assert.equal(findCaseLabItem('07')?.caseCode, 'CASE-07');
  assert.equal(findCaseLabItem('25')?.videoStatus, 'spec');
  assert.equal(findCaseLabItem(''), null);

  const c24 = findCaseLabItem('24');
  assert.equal(c24.steps.length, 4);
  const deltas = computeParameterDeltas(c24.steps[0].inputs, c24.steps[3].inputs);
  assert.ok(deltas.some((d) => d.key === 'antipadDiamMm' && d.before === 0.77 && d.after === 0.45));
  assert.ok(deltas.some((d) => d.key === 'powerViaCount' && d.before === 8 && d.after === 32));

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
