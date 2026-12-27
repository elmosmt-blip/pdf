// ============================================================================
// Sprint 5 (v9.0) Grand Finale Verification Suite:
//   - EXT-12: 2D Quasi-Static Finite-Difference Laplace EM Field Solver
//   - 32-Tool Model Context Protocol (MCP) JSON-RPC 2.0 Stdio Server
//   - Real .kicad_pcb (S-Expression) & IPC-2581 (.xml) Stackup Importer
//   - EN / RU / DE / ZH Localization & Offline PWA Assets
//   - 31-Module / 6-Domain / 12 EXT Schema Synchronization & Zero-NaN Guards
// ============================================================================
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { spawnSync } from 'node:child_process';

import {
  calcExtFieldSolver2d,
  EXT_LLM_TOOL_SCHEMAS,
} from '../src/engine/calculators/index.js';
import { DEFAULT_GLOBAL_OPTIONS } from '../src/engine/units.js';
import { MODULES, MODULE_IDS, DOMAIN_CATEGORIES } from '../src/registry/modules.js';
import { buildModuleKpiSummary } from '../src/engine/kpiSummary.js';
import { MCP_TOOL_CATALOG, dispatchMcpToolCall } from '../src/engine/mcpTools.js';
import { handleMcpRequest } from '../mcp/server.mjs';
import {
  parseExternalStackupFile,
  parseIpc2581Stackup,
  parseKicadPcbStackup,
} from '../src/engine/importers/stackupImporter.js';
import { exportIpc2581Xml } from '../src/engine/exporters/edaExporters.js';
import { FAB_PRESET_MAP } from '../src/engine/fabPresets.js';
import { SUPPORTED_LANGUAGES, t } from '../src/engine/i18n.js';

function assertNear(actual, expected, tol, label) {
  assert.ok(
    Number.isFinite(actual) && Math.abs(actual - expected) <= tol,
    `${label}: expected ${expected} ± ${tol}, got ${actual}`
  );
}

// ----------------------------------------------------------------------------
// 1. Registry: 31 Modules / 6 Domains / 12 EXT Schemas / 32 MCP Tools
// ----------------------------------------------------------------------------
test('v9.0+ Registry covers 34 modules across 6 domains, 15 EXT schemas, and 35 MCP tools', () => {
  assert.equal(MODULES.length, 34);
  assert.equal(EXT_LLM_TOOL_SCHEMAS.length, 15);
  assert.equal(MCP_TOOL_CATALOG.length, 35, '34 calculators + 1 CAD stackup importer');
  assert.equal(DOMAIN_CATEGORIES.length, 6);
  const mapped = DOMAIN_CATEGORIES.flatMap((d) => d.moduleIds);
  assert.equal(mapped.length, 34);
  assert.equal(new Set(mapped).size, MODULE_IDS.length);
});

// ----------------------------------------------------------------------------
// 2. EXT-12: 2D Laplace PDE Field Solver Physics & Analytical Verification
// ----------------------------------------------------------------------------
test('EXT-12 2D Laplace EM Solver: microstrip benchmark, solder mask shift, trapezoidal etch & inhomogeneous stripline', () => {
  // 1. Bare Microstrip Benchmark vs Hammerstad-Jensen (~50 Ohm for W=17, H=10, T=1.4, Er=4.6)
  const bare = calcExtFieldSolver2d(
    {
      topology: 'Microstrip (Uncoated)',
      pairMode: 'Single-Ended',
      widthMils: 17,
      copperThickMils: 1.4,
      etchAngleDeg: 90,
      h1Mils: 10,
      er1: 4.6,
      gridQuality: 'Standard (96×56)',
    },
    DEFAULT_GLOBAL_OPTIONS
  );
  assertNear(bare.z0Ohm, bare.analyticalRefZ0, 3.8, '2D PDE bare microstrip matches Hammerstad-Jensen within ~7%');
  assert.ok(bare.erEff > 2.8 && bare.erEff < 4.6, 'Effective Er bounded between air and FR-4');
  assert.equal(bare.fieldMap.length, 28, '28 rows in 2D field heatmap');
  assert.equal(bare.fieldMap[0].length, 48, '48 cols in 2D field heatmap');
  assert.ok(bare.peakEFieldVPerMil > 0, 'Positive peak electric field magnitude');

  // 2. Conformal Solder Mask strictly lowers Z0 and raises Er_eff
  const coated = calcExtFieldSolver2d(
    {
      topology: 'Coated Microstrip',
      pairMode: 'Single-Ended',
      widthMils: 17,
      copperThickMils: 1.4,
      etchAngleDeg: 90,
      h1Mils: 10,
      er1: 4.6,
      solderMaskMils: 1.0,
      erSolderMask: 3.6,
      gridQuality: 'Standard (96×56)',
    },
    DEFAULT_GLOBAL_OPTIONS
  );
  assert.ok(coated.z0Ohm < bare.z0Ohm, `Solder mask lowers Z0 (${coated.z0Ohm.toFixed(2)} < ${bare.z0Ohm.toFixed(2)})`);
  assert.ok(coated.erEff > bare.erEff, 'Solder mask raises effective Er');

  // 3. Trapezoidal Etch (60 deg) narrows W_top and strictly raises Z0 vs rectangular 90 deg
  const etched = calcExtFieldSolver2d(
    {
      topology: 'Microstrip (Uncoated)',
      pairMode: 'Single-Ended',
      widthMils: 10,
      copperThickMils: 2.0,
      etchAngleDeg: 60,
      h1Mils: 6,
      er1: 4.2,
      gridQuality: 'Standard (96×56)',
    },
    DEFAULT_GLOBAL_OPTIONS
  );
  const rect = calcExtFieldSolver2d(
    {
      topology: 'Microstrip (Uncoated)',
      pairMode: 'Single-Ended',
      widthMils: 10,
      copperThickMils: 2.0,
      etchAngleDeg: 90,
      h1Mils: 6,
      er1: 4.2,
      gridQuality: 'Standard (96×56)',
    },
    DEFAULT_GLOBAL_OPTIONS
  );
  assert.ok(etched.wTopMils < rect.wTopMils, 'Trapezoidal etch narrows top trace width');
  assert.ok(etched.z0Ohm > rect.z0Ohm, 'Trapezoidal undercut raises Z0');

  // 4. Inhomogeneous Asymmetric Stripline (Dk1 != Dk2)
  const slLow = calcExtFieldSolver2d({
    topology: 'Inhomogeneous Stripline',
    pairMode: 'Single-Ended',
    widthMils: 6,
    copperThickMils: 1.4,
    etchAngleDeg: 85,
    h1Mils: 6,
    er1: 4.2,
    h2Mils: 6,
    er2: 3.2,
    gridQuality: 'Fast (72×44)',
  });
  const slHigh = calcExtFieldSolver2d({
    topology: 'Inhomogeneous Stripline',
    pairMode: 'Single-Ended',
    widthMils: 6,
    copperThickMils: 1.4,
    etchAngleDeg: 85,
    h1Mils: 6,
    er1: 4.2,
    h2Mils: 6,
    er2: 4.8,
    gridQuality: 'Fast (72×44)',
  });
  assert.ok(slHigh.erEff > slLow.erEff, 'Higher upper prepreg Dk2 raises stripline Er_eff');
  assert.ok(slHigh.z0Ohm < slLow.z0Ohm, 'Higher upper prepreg Dk2 lowers stripline Z0');
});

test('EXT-12 2D Laplace EM Solver: Differential Even/Odd modes, CBCPW gap & KPI / Edge Guards', () => {
  const diff = calcExtFieldSolver2d(
    {
      topology: 'Coated Microstrip',
      pairMode: 'Differential Pair',
      widthMils: 8,
      spacingMils: 6,
      copperThickMils: 1.4,
      etchAngleDeg: 80,
      h1Mils: 6,
      er1: 4.2,
      solderMaskMils: 0.8,
      erSolderMask: 3.5,
      gridQuality: 'Fast (72×44)',
    },
    DEFAULT_GLOBAL_OPTIONS
  );
  assert.ok(diff.zOddOhm < diff.zEvenOhm, 'Z_odd strictly lower than Z_even');
  assertNear(diff.zDiffOhm, 2 * diff.zOddOhm, 1e-6, 'Z_diff = 2 * Z_odd');
  assertNear(diff.zCommOhm, 0.5 * diff.zEvenOhm, 1e-6, 'Z_comm = Z_even / 2');
  assert.ok(diff.kC > 0 && diff.kL > 0, 'Positive capacitive & inductive differential coupling');

  // CBCPW: tighter coplanar gap lowers Z0
  const cpwTight = calcExtFieldSolver2d({
    topology: 'Coplanar Waveguide (CBCPW)',
    pairMode: 'Single-Ended',
    widthMils: 10,
    copperThickMils: 1.4,
    h1Mils: 8,
    er1: 4.2,
    cpwGapMils: 4,
    solderMaskMils: 0,
    gridQuality: 'Fast (72×44)',
  });
  const cpwWide = calcExtFieldSolver2d({
    topology: 'Coplanar Waveguide (CBCPW)',
    pairMode: 'Single-Ended',
    widthMils: 10,
    copperThickMils: 1.4,
    h1Mils: 8,
    er1: 4.2,
    cpwGapMils: 20,
    solderMaskMils: 0,
    gridQuality: 'Fast (72×44)',
  });
  assert.ok(cpwTight.z0Ohm < cpwWide.z0Ohm, 'Tighter CBCPW GND gap lowers Z0');

  // KPI & zero-input edge guard
  const mod = MODULES.find((m) => m.id === 'ext-field-solver-2d');
  const kpi = buildModuleKpiSummary(mod, mod.defaultInputs, diff, DEFAULT_GLOBAL_OPTIONS);
  assert.ok(kpi.primary.value.includes('Ω'));

  const edge = calcExtFieldSolver2d({ topology: 'Coated Microstrip', widthMils: 0, h1Mils: 0 }, {});
  assert.ok(Number.isFinite(edge.z0Ohm) && edge.z0Ohm > 0, 'Edge guard produces finite Z0');
});

// ----------------------------------------------------------------------------
// 3. Model Context Protocol (MCP) JSON-RPC 2.0 Server (In-Process + Real Stdio)
// ----------------------------------------------------------------------------
test('MCP Server handles initialize, ping, tools/list (35 tools), tools/call & live stdio subprocess', () => {
  const initResp = handleMcpRequest({ jsonrpc: '2.0', id: 1, method: 'initialize', params: {} });
  assert.equal(initResp.result.serverInfo.version, '9.0.0');

  const listResp = handleMcpRequest({ jsonrpc: '2.0', id: 2, method: 'tools/list' });
  assert.equal(listResp.result.tools.length, 35);

  // Execute tool call via dispatcher for both a core Saturn module and EXT-12
  const viaOut = dispatchMcpToolCall('calc_via_properties', { holeDiamMils: 12, padDiamMils: 24 });
  assert.ok(Number.isFinite(viaOut.viaCurrentAmps) && viaOut.viaCurrentAmps > 0);

  const callResp = handleMcpRequest({
    jsonrpc: '2.0',
    id: 3,
    method: 'tools/call',
    params: {
      name: 'calc_ext_field_solver_2d',
      arguments: { topology: 'Coated Microstrip', widthMils: 10, h1Mils: 6, gridQuality: 'Fast (72×44)' },
    },
  });
  const parsed = JSON.parse(callResp.result.content[0].text);
  assert.ok(Number.isFinite(parsed.z0Ohm) && parsed.z0Ohm > 20 && parsed.z0Ohm < 120);

  // Real subprocess stdio JSON-RPC pipe test against `node mcp/server.mjs`
  const payload = [
    JSON.stringify({ jsonrpc: '2.0', id: 10, method: 'initialize', params: {} }),
    JSON.stringify({ jsonrpc: '2.0', id: 11, method: 'ping' }),
    JSON.stringify({ jsonrpc: '2.0', id: 12, method: 'tools/list' }),
  ].join('\n') + '\n';

  const proc = spawnSync(process.execPath, ['mcp/server.mjs'], {
    input: payload,
    encoding: 'utf8',
    timeout: 8000,
  });
  assert.equal(proc.status, 0, `MCP stdio exited cleanly: ${proc.stderr}`);
  const lines = proc.stdout.trim().split('\n').map((l) => JSON.parse(l));
  assert.equal(lines.length, 3, 'Received 3 JSON-RPC responses over stdio');
  assert.equal(lines[2].result.tools.length, 35, 'Stdio tools/list returns all 35 tools');
});

// ----------------------------------------------------------------------------
// 4. Real .kicad_pcb (S-Expression) & IPC-2581 (.xml) Stackup Importer
// ----------------------------------------------------------------------------
test('Stackup Importer performs lossless IPC-2581C XML round-trip and parses KiCad 8/9 .kicad_pcb', () => {
  // 1. Round-trip IPC-2581C XML from JLCPCB 6L preset
  const preset = FAB_PRESET_MAP['jlc-6l-3313'];
  const xml = exportIpc2581Xml({
    layers: preset.layers,
    globalOpts: DEFAULT_GLOBAL_OPTIONS,
    fabPreset: preset,
  });
  const importedXml = parseExternalStackupFile(xml, 'jlc6l.xml');
  assert.equal(importedXml.format, 'ipc2581_xml');
  assert.equal(importedXml.copperCount, 6, 'Exact 6 copper layers recovered from IPC-2581C XML');
  assert.equal(importedXml.layers.length, preset.layers.length, 'Exact copper + dielectric layer count');

  // 2. Real KiCad 8/9 .kicad_pcb S-expression stackup block
  const kicadSample = `(kicad_pcb (version 20240108)
  (setup
    (stackup
      (layer "F.SilkS" (type "Top Silk Screen"))
      (layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))
      (layer "F.Cu" (type "copper") (thickness 0.035))
      (layer "dielectric 1" (type "prepreg") (thickness 0.1) (material "FR4-2116") (epsilon_r 4.1) (loss_tangent 0.018))
      (layer "In1.Cu" (type "copper") (thickness 0.0175))
      (layer "dielectric 2" (type "core") (thickness 1.2) (material "FR4-Core") (epsilon_r 4.4) (loss_tangent 0.02))
      (layer "In2.Cu" (type "copper") (thickness 0.0175))
      (layer "dielectric 3" (type "prepreg") (thickness 0.1) (material "FR4-2116") (epsilon_r 4.1) (loss_tangent 0.018))
      (layer "B.Cu" (type "copper") (thickness 0.035))
      (layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))
    )
  )
)`;
  const importedKicad = parseExternalStackupFile(kicadSample, 'board.kicad_pcb');
  assert.equal(importedKicad.format, 'kicad_pcb');
  assert.equal(importedKicad.copperCount, 4, '4 copper layers parsed from .kicad_pcb');
  assert.equal(importedKicad.layers.length, 7, '4 copper + 3 dielectric layers (masks/silk excluded)');
  assertNear(importedKicad.layers[1].er, 4.1, 1e-6, 'Prepreg Er parsed accurately');
  assertNear(importedKicad.layers[3].er, 4.4, 1e-6, 'Core Er parsed accurately');
});

// ----------------------------------------------------------------------------
// 5. Localization (EN / RU / DE / ZH) & Offline PWA Manifest Verification
// ----------------------------------------------------------------------------
test('EN / RU / DE / ZH localization & Offline PWA manifest / SW / SVG icon are valid', () => {
  assert.equal(SUPPORTED_LANGUAGES.length, 4);
  for (const l of SUPPORTED_LANGUAGES) {
    assert.ok(t(l.id, 'menuFile').length > 0);
    for (const dom of DOMAIN_CATEGORIES) {
      const lbl = t(l.id, `domains.${dom.id}`);
      assert.ok(lbl && !lbl.startsWith('domains.'), `${l.id} missing translation for ${dom.id}`);
    }
  }
  const manifest = JSON.parse(fs.readFileSync('public/manifest.webmanifest', 'utf8'));
  assert.equal(manifest.display, 'standalone');
  assert.ok(Array.isArray(manifest.icons) && manifest.icons.length >= 1);
  assert.ok(fs.existsSync('public/sw.js') && fs.existsSync('public/icon.svg'));
});
