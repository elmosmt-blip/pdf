import test from 'node:test';
import assert from 'node:assert/strict';

import { DEFAULT_GLOBAL_OPTIONS, DEFAULT_PROGRAM_OPTIONS } from '../src/engine/units.js';
import { FAB_PRESETS, FAB_PRESET_MAP, buildFabPresetPatch } from '../src/engine/fabPresets.js';
import {
  exportAltiumStackupXml,
  exportIpc2581Xml,
  exportKiCadDru,
  exportKiCadStackupJson,
  exportStackupBomCsv,
  normalizeStackupForExport,
} from '../src/engine/exporters/edaExporters.js';
import { buildSignOffReportHtml } from '../src/engine/exporters/signOffReport.js';
import { calcExtStackupPlanner, calcExtIecCreepage } from '../src/engine/calculators/index.js';
import { MODULE_MAP } from '../src/registry/modules.js';
import { buildModuleKpiSummary } from '../src/engine/kpiSummary.js';

function assertBalancedSexpr(text, label) {
  let depth = 0;
  let inStr = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (ch === '"' && text[i - 1] !== '\\') inStr = !inStr;
    if (inStr) continue;
    if (ch === '(') depth++;
    if (ch === ')') depth--;
    assert.ok(depth >= 0, `${label}: unexpected ')' at char ${i}`);
  }
  assert.equal(depth, 0, `${label}: unbalanced parentheses (depth=${depth})`);
}

function assertXmlTagsBalanced(xml, label) {
  // Strip XML declaration and comments
  const body = xml.replace(/<\?xml[\s\S]*?\?>/g, '').replace(/<!--[\s\S]*?-->/g, '');
  const stack = [];
  const tagRe = /<\/?([A-Za-z0-9_:-]+)(?:\s[^>]*?)?(\/?)>/g;
  let m;
  while ((m = tagRe.exec(body)) !== null) {
    const [full, tagName, selfClose] = m;
    if (selfClose === '/') continue;
    if (full.startsWith('</')) {
      const top = stack.pop();
      assert.equal(top, tagName, `${label}: mismatched closing tag </${tagName}> (expected </${top}>)`);
    } else {
      stack.push(tagName);
    }
  }
  assert.equal(stack.length, 0, `${label}: unclosed XML tags: ${stack.join(', ')}`);
}

test('Fab Presets: all 9 verified fab stackups are symmetric, realistic thickness, and solve cleanly in EXT-1', () => {
  assert.equal(FAB_PRESETS.length, 9);
  for (const preset of FAB_PRESETS) {
    assert.equal(FAB_PRESET_MAP[preset.id], preset);
    const patch = buildFabPresetPatch(preset.id);
    assert.ok(patch, `patch created for ${preset.id}`);

    const copperLayers = preset.layers.filter((l) => l.type === 'Signal' || l.type === 'Plane');
    assert.equal(copperLayers.length, preset.layerCount, `${preset.id} copper count matches`);

    const gOpts = { ...DEFAULT_GLOBAL_OPTIONS, ...patch.globalPatch };
    const ext1Inputs = {
      ...MODULE_MAP['ext-stackup-planner'].defaultInputs,
      ...patch.modulePatches['ext-stackup-planner'],
    };
    const res = calcExtStackupPlanner(ext1Inputs, gOpts, DEFAULT_PROGRAM_OPTIONS);
    assert.equal(res.symmetry.isSymmetric, true, `${preset.id} must be mirror symmetric`);
    assert.equal(res.symmetry.asymmetricIndices.length, 0, `${preset.id} has zero asymmetric indices`);
    assert.ok(
      res.totalThicknessMm >= 1.40 && res.totalThicknessMm <= 1.75,
      `${preset.id} board thickness ${res.totalThicknessMm} mm should be near 1.55–1.60 mm`
    );
    assert.ok(Number.isFinite(res.solvedWidthMils) && res.solvedWidthMils > 0);
  }
});

test('IPC-2581 Rev C XML exporter produces well-formed XML with Specs, Layers, and Stackup across all 9 presets', () => {
  for (const preset of FAB_PRESETS) {
    const patch = buildFabPresetPatch(preset.id);
    const gOpts = { ...DEFAULT_GLOBAL_OPTIONS, ...patch.globalPatch };
    const xml = exportIpc2581Xml({
      layers: preset.layers,
      globalOpts: gOpts,
      fabPreset: preset,
      projectName: `Test_${preset.code}`,
    });

    assert.ok(xml.startsWith('<?xml version="1.0" encoding="UTF-8"?>'));
    assert.ok(xml.includes('<IPC-2581 revision="C" xmlns="http://webstds.ipc.org/2581">'));
    assert.ok(xml.includes('<CadHeader units="MILLIMETER">'));
    assert.ok(xml.includes('layerFunction="SOLDERMASK"'));
    assert.ok(xml.includes('layerFunction="SIGNAL"'));
    assert.ok(xml.includes('layerFunction="DIELPREG"'));
    assert.ok(xml.includes('layerFunction="DIELCORE"'));
    assert.ok(xml.includes('type="DIELECTRIC_CONSTANT"'));
    assert.ok(xml.includes('type="LOSS_TANGENT"'));
    assert.ok(xml.includes('whereMeasured="MASK"'));
    assertXmlTagsBalanced(xml, `IPC-2581 ${preset.id}`);
  }
});

test('Altium Designer .stackupx XML exporter emits well-formed LayerStackup & ImpedanceProfiles', () => {
  const preset = FAB_PRESET_MAP['jlc-4l-3313'];
  const patch = buildFabPresetPatch(preset.id);
  const gOpts = { ...DEFAULT_GLOBAL_OPTIONS, ...patch.globalPatch };
  const ext1Res = calcExtStackupPlanner(
    { ...MODULE_MAP['ext-stackup-planner'].defaultInputs, ...patch.modulePatches['ext-stackup-planner'] },
    gOpts,
    DEFAULT_PROGRAM_OPTIONS
  );
  const xml = exportAltiumStackupXml({
    layers: preset.layers,
    globalOpts: gOpts,
    fabPreset: preset,
    stackupResult: ext1Res,
  });

  assert.ok(xml.includes('<LayerStackup Version="2.0"'));
  assert.ok(xml.includes('Vendor="JLCPCB"'));
  assert.ok(xml.includes('Name="DielectricConstant"'));
  assert.ok(xml.includes('Name="LossTangent"'));
  assert.ok(xml.includes('Name="CopperWeight"'));
  assert.ok(xml.includes('Modified Hammerstad'));
  assert.ok(xml.includes('<ImpedanceProfiles>'));
  assert.ok(xml.includes('Name="TraceWidth"'));
  assertXmlTagsBalanced(xml, 'Altium .stackupx');
});

test('KiCad 8/9 Stackup JSON + (stackup ...) S-expression is valid JSON with balanced S-expr & F.Cu..B.Cu naming', () => {
  const preset = FAB_PRESET_MAP['jlc-6l-3313'];
  const raw = exportKiCadStackupJson({
    layers: preset.layers,
    globalOpts: DEFAULT_GLOBAL_OPTIONS,
    fabPreset: preset,
  });
  const parsed = JSON.parse(raw);
  assert.equal(parsed.format, 'kicad-stackup-v1');
  assert.equal(parsed.copper_layers, 6);
  assert.equal(parsed.layers[0].kicad_layer, 'F.Mask');
  assert.equal(parsed.layers[1].kicad_layer, 'F.Cu');
  assert.equal(parsed.layers[parsed.layers.length - 2].kicad_layer, 'B.Cu');
  assert.equal(parsed.layers[parsed.layers.length - 1].kicad_layer, 'B.Mask');
  assertBalancedSexpr(parsed.kicad_pcb_sexpr_snippet, 'KiCad stackup sexpr');
});

test('KiCad .kicad_dru exporter preserves reverse-order precedence (Fab Floor first, Impedance & IEC HV overrides last)', () => {
  const preset = FAB_PRESET_MAP['ipc-class3-6l-370hr'];
  const patch = buildFabPresetPatch(preset.id);
  const gOpts = { ...DEFAULT_GLOBAL_OPTIONS, ...patch.globalPatch };
  const ext1Res = calcExtStackupPlanner(
    {
      ...MODULE_MAP['ext-stackup-planner'].defaultInputs,
      ...patch.modulePatches['ext-stackup-planner'],
      lineType: 'Diff Microstrip',
      targetImpedance: 100,
    },
    gOpts,
    DEFAULT_PROGRAM_OPTIONS
  );
  const iecRes = calcExtIecCreepage(
    { ...MODULE_MAP['ext-iec-creepage'].defaultInputs, workingVoltageVrms: 400 },
    gOpts
  );

  const dru = exportKiCadDru({
    fabPreset: preset,
    stackupResult: ext1Res,
    iecResult: iecRes,
  });

  assert.ok(dru.startsWith('(version 1)'));
  assertBalancedSexpr(dru, 'KiCad .kicad_dru');
  const idxFloor = dru.indexOf('Fab Min Track Width');
  const idxImp = dru.indexOf('Impedance_100Ohm_Width');
  const idxHv = dru.indexOf('IEC_HV_Clearance_And_Creepage');
  assert.ok(idxFloor > 0 && idxImp > idxFloor && idxHv > idxImp, 'Reverse-order rule precedence enforced');
  assert.ok(dru.includes(`(constraint clearance (min ${iecRes.requiredClearanceMm.toFixed(2)}mm))`));
  assert.ok(dru.includes(`(constraint creepage (min ${iecRes.requiredCreepageMm.toFixed(2)}mm))`));
  assert.ok(dru.includes('diff_pair_gap'));
});

test('Stackup BOM CSV & normalizeStackupForExport emit N + 2 rows including Top/Bottom Solder Mask', () => {
  const preset = FAB_PRESET_MAP['eurocircuits-6l-8d'];
  const norm = normalizeStackupForExport({
    layers: preset.layers,
    globalOpts: DEFAULT_GLOBAL_OPTIONS,
    fabPreset: preset,
  });
  assert.equal(norm.allLayers.length, preset.layers.length + 2);
  const csv = exportStackupBomCsv({
    layers: preset.layers,
    globalOpts: DEFAULT_GLOBAL_OPTIONS,
    fabPreset: preset,
  });
  const lines = csv.trim().split('\n');
  assert.equal(lines.length, preset.layers.length + 3); // header + topMask + layers + botMask
  assert.ok(lines[0].startsWith('Seq,Layer_Name,Type,Material,Construction,Thickness_mm'));
  assert.ok(lines[1].includes('Top Solder Mask'));
  assert.ok(lines[lines.length - 1].includes('Bottom Solder Mask'));
});

test('Design Sign-Off Report HTML builds standalone print-ready sheet with embedded 3D snapshot & XSS escaping', () => {
  const preset = FAB_PRESET_MAP['jlc-4l-7628'];
  const mod = MODULE_MAP['ext-stackup-planner'];
  const inputs = { ...mod.defaultInputs, layers: preset.layers };
  const res = mod.calculator(inputs, DEFAULT_GLOBAL_OPTIONS, DEFAULT_PROGRAM_OPTIONS);
  const kpi = buildModuleKpiSummary(mod, inputs, res, DEFAULT_GLOBAL_OPTIONS, '.');

  const html = buildSignOffReportHtml({
    activeModule: mod,
    activeInputs: inputs,
    activeResult: res,
    globalOpts: DEFAULT_GLOBAL_OPTIONS,
    kpiSummary: kpi,
    fabPreset: preset,
    stackupLayers: preset.layers,
    stackupResult: res,
    snapshotDataUrl: 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAAB',
    documentTitle: 'Board Rev <A> & Sign-Off',
  });

  assert.ok(html.startsWith('<!DOCTYPE html>'));
  assert.ok(html.includes('Board Rev &lt;A&gt; &amp; Sign-Off'), 'HTML title safely escaped');
  assert.ok(html.includes('data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAAB'));
  assert.ok(html.includes('JLC04161H-7628'));
  assert.ok(html.includes('Automated Design Verification'));
  assert.ok(html.includes('Prepared By (Hardware Eng.)'));
});
