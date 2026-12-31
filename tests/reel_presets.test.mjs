import test from 'node:test';
import assert from 'node:assert/strict';
import {
  REEL_PRESETS,
  REEL_PRESET_MAP,
  REEL_DOMAINS,
  findReelPreset,
  getPresetsForModule,
} from '../src/data/reelPresets.js';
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

test('Every Reel Preset executes calculator(before) and calculator(after) cleanly with zero NaN and valid KPI', () => {
  for (const preset of REEL_PRESETS) {
    const mod = MODULE_MAP[preset.moduleId];
    for (const mode of ['before', 'after']) {
      const inputs = { ...mod.defaultInputs, ...preset[mode] };
      const res = mod.calculator(inputs, DEFAULT_GLOBAL_OPTIONS, DEFAULT_PROGRAM_OPTIONS);
      assert.ok(res && typeof res === 'object', `Empty result for ${preset.id} (${mode})`);
      for (const [k, v] of Object.entries(res)) {
        if (typeof v === 'number') {
          assert.ok(!Number.isNaN(v), `NaN output ${k} in ${preset.id} (${mode})`);
        }
      }
      const kpi = buildModuleKpiSummary(mod, inputs, res, DEFAULT_GLOBAL_OPTIONS, '.');
      assert.ok(kpi && kpi.release && kpi.release.signal, `Missing KPI release for ${preset.id} (${mode})`);
    }

    // Verified AFTER (FIXED) state must NEVER remain in critical 'red' failure
    const afterInputs = { ...mod.defaultInputs, ...preset.after };
    const afterRes = mod.calculator(afterInputs, DEFAULT_GLOBAL_OPTIONS, DEFAULT_PROGRAM_OPTIONS);
    const afterKpi = buildModuleKpiSummary(mod, afterInputs, afterRes, DEFAULT_GLOBAL_OPTIONS, '.');
    assert.notEqual(
      afterKpi.release.tone,
      'red',
      `Fixed state still critical red for ${preset.presetCode}: ${afterKpi.release.note}`
    );
  }
});

test('Deep-link resolver findReelPreset and getPresetsForModule work for numeric, padded, and slug queries', () => {
  assert.equal(findReelPreset('24')?.id, 'reel-24-swiss-cheese');
  assert.equal(findReelPreset('07')?.id, 'reel-07-buck-hotloop');
  assert.equal(findReelPreset('reel-07')?.id, 'reel-07-buck-hotloop');
  assert.equal(findReelPreset('reel-22-emi-shield-slot')?.reelNumber, 22);
  assert.equal(findReelPreset('swiss-cheese')?.reelNumber, 24);
  assert.equal(findReelPreset(''), null);

  const pdnPresets = getPresetsForModule('pdn');
  assert.ok(pdnPresets.some((p) => p.reelNumber === 7));
  assert.ok(pdnPresets.some((p) => p.reelNumber === 5));
});
