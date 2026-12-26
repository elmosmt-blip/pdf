import test from 'node:test';
import assert from 'node:assert/strict';

import {
  MODULES,
  MODULE_IDS,
  MODULE_MAP,
  UNSUPPORTED_FUNCTIONS,
  createInitialModuleInputs,
} from '../src/registry/modules.js';
import {
  DEFAULT_GLOBAL_OPTIONS,
  DEFAULT_PROGRAM_OPTIONS,
  cToF,
  deltaCToDeltaF,
  getBasePlusPlatingMils,
} from '../src/engine/units.js';

function assertNear(actual, expected, tol, label = '') {
  assert.ok(
    Number.isFinite(actual),
    `${label}: expected finite number, got ${actual}`
  );
  assert.ok(
    Math.abs(actual - expected) <= tol,
    `${label}: expected ${expected} ± ${tol}, got ${actual} (diff ${Math.abs(actual - expected)})`
  );
}

// ============================================================================
// 1. Registry Integrity & Smoke Test Across All 30 Modules (19 Base + 11 Ext)
// ============================================================================
test('Registry contains exactly 30 synchronized modules across 4 tab rows (5 + 7 + 7 + 11)', () => {
  assert.equal(MODULES.length, 30);
  assert.equal(new Set(MODULE_IDS).size, 30);
  assert.equal(new Set(MODULES.map((m) => m.tabLabel)).size, 30);
  assert.equal(new Set(MODULES.map((m) => m.menuLabel)).size, 30);
  assert.equal(new Set(MODULES.map((m) => m.sceneKey)).size, 30);

  const row1 = MODULES.filter((m) => m.tabRow === 1);
  const row2 = MODULES.filter((m) => m.tabRow === 2);
  const row3 = MODULES.filter((m) => m.tabRow === 3);
  const row4 = MODULES.filter((m) => m.tabRow === 4);
  assert.equal(row1.length, 5);
  assert.equal(row2.length, 7);
  assert.equal(row3.length, 7);
  assert.equal(row4.length, 11);
  assert.ok(UNSUPPORTED_FUNCTIONS.length >= 3);
});

test('Smoke test: every single one of the 30 registry calculators executes cleanly in Imperial and Metric', () => {
  const initialInputs = createInitialModuleInputs();
  for (const mod of MODULES) {
    for (const units of ['Imperial', 'Metric']) {
      const globalOpts = { ...DEFAULT_GLOBAL_OPTIONS, units };
      const res = mod.calculator(initialInputs[mod.id], globalOpts, DEFAULT_PROGRAM_OPTIONS);
      assert.ok(res && typeof res === 'object', `${mod.id} (${units}) returned invalid object`);
      assert.ok(
        ['ok', 'warn', 'critical'].includes(res.status),
        `${mod.id} (${units}) missing valid status: ${res.status}`
      );
      assert.ok(typeof res.statusText === 'string' && res.statusText.length > 0, `${mod.id} missing statusText`);
    }
  }
});

// ============================================================================
// 2. Global Options Benchmark (Temp Conversions & Total Copper)
// ============================================================================
test('Global Options: Temp Rise 20°C -> 36.0°F, Ambient 22°C -> 71.6°F, Total Copper 0.5oz+1oz = 2.10 mils', () => {
  assertNear(deltaCToDeltaF(20), 36.0, 1e-6, 'Delta °F');
  assertNear(cToF(22), 71.6, 1e-6, 'Ambient °F');
  assertNear(getBasePlusPlatingMils(DEFAULT_GLOBAL_OPTIONS), 2.10, 1e-9, 'Total Copper mils');
});

// ============================================================================
// 3. Screenshot 1 Control Values — Via Properties
// ============================================================================
test('Screenshot 1 Benchmark: Via Properties matches Saturn PCB V8.48 exact outputs', () => {
  const mod = MODULE_MAP['via-properties'];
  const res = mod.calculator(mod.defaultInputs, DEFAULT_GLOBAL_OPTIONS, DEFAULT_PROGRAM_OPTIONS);

  assertNear(res.viaCapacitancePf, 0.4021, 0.0005, 'Via Capacitance (pF)');
  assertNear(res.viaInductanceNh, 1.3262, 0.0005, 'Via Inductance (nH)');
  assertNear(res.viaImpedanceOhms, 57.429, 0.005, 'Via Impedance (Ohms)');
  assertNear(res.viaDcResistanceOhms, 0.00153, 0.00001, 'Via DC Resistance (Ohms)');
  assertNear(res.resonantFreqMHz, 6891.661, 0.05, 'Resonant Frequency (MHz)');
  assertNear(res.stepResponsePs, 25.4032, 0.005, 'Step Response (ps)');
  assertNear(res.powerDissipationW, 0.00599, 0.00005, 'Power Dissipation (W)');
  assertNear(res.crossSectionSqMils, 34.56, 0.01, 'Conductor Cross Section (Sq.mils)');
  assertNear(res.viaCurrentAmps, 1.9785, 0.002, 'Via Current (Amps)');
  assertNear(res.powerDissipationDbm, 7.7739, 0.02, 'Power Dissipation (dBm)');
  assertNear(res.aspectRatio, 6.20, 0.01, 'Aspect Ratio');
  assertNear(res.currentDensityAMil2, 0.0573, 0.0005, 'Current Density J');
  assertNear(res.viaTempC, 42.0, 0.01, 'Via Temp (°C)');
  assertNear(res.thermalResistanceCW, 179.3, 0.2, 'Via Thermal Resistance (°C/W)');
  assertNear(res.thermalResistancePerArrayCW, 17.93, 0.05, 'Thermal Resistance 10-via array');
  assertNear(res.voltageDropMv, 3.0273, 0.005, 'Via Voltage Drop (mV)');
});

// ============================================================================
// 4. Screenshot 2 Control Values — Bandwidth & Max Conductor Length
// ============================================================================
test('Screenshot 2 Benchmark: Bandwidth & Max Conductor Length matches Saturn PCB V8.48 exact outputs', () => {
  const mod = MODULE_MAP['bandwidth'];
  const res = mod.calculator(mod.defaultInputs, DEFAULT_GLOBAL_OPTIONS, DEFAULT_PROGRAM_OPTIONS);

  assertNear(res.bandwidthMHz, 350.0, 1e-5, 'Bandwidth (MHz)');
  assertNear(res.propagationSpeedMs, 139778954.280, 0.01, 'Propagation Speed (m/s)');
  assertNear(res.maxLengthIpcInches, 1.77221, 0.0001, 'IPC-2251 Max Conductor Length (Inches)');
  assertNear(res.fullWavelengthAirInches, 33.72244, 0.0001, 'Full Wavelength in Air (Inches)');
  assertNear(res.maxLengthFreqInches, 4.81749, 0.0001, 'Freq Domain Max Conductor Length (Inches)');

  // Verify Frequency input mode inverse symmetry
  const resFreq = mod.calculator(
    { ...mod.defaultInputs, inputMethod: 'Frequency', frequencyMHz: 350 },
    DEFAULT_GLOBAL_OPTIONS,
    DEFAULT_PROGRAM_OPTIONS
  );
  assertNear(resFreq.risetimeNs, 1.0, 1e-6, 'Inverse Risetime (ns)');
});

// ============================================================================
// 5. Screenshot 3 Control Values — Er Effective (Hammerstad & Jensen)
// ============================================================================
test('Screenshot 3 Benchmark: Er Effective matches Saturn PCB V8.48 Hammerstad & Jensen model', () => {
  const mod = MODULE_MAP['er-effective'];
  const res = mod.calculator(mod.defaultInputs, DEFAULT_GLOBAL_OPTIONS, DEFAULT_PROGRAM_OPTIONS);

  assertNear(res.totalCopperMils, 2.10, 1e-6, 'Total Copper Thickness');
  assertNear(res.erEff, 3.2802, 0.005, 'Er Effective (Hammerstad & Jensen)');

  // Verify positive frequency dispersion (higher freq -> higher Er_eff approaching bulk Er)
  const resHigh = mod.calculator(
    { ...mod.defaultInputs, freqMHz: 15000 },
    DEFAULT_GLOBAL_OPTIONS,
    DEFAULT_PROGRAM_OPTIONS
  );
  assert.ok(resHigh.erEff > res.erEff && resHigh.erEff < 4.6, 'High-freq dispersion moves toward bulk Er');
});

// ============================================================================
// 6. Screenshot 4 Control Values — Fusing Current (Onderdonk)
// ============================================================================
test('Screenshot 4 Benchmark: Fusing Current matches Saturn PCB V8.48 Onderdonk outputs', () => {
  const mod = MODULE_MAP['fusing-current'];
  const res = mod.calculator(mod.defaultInputs, DEFAULT_GLOBAL_OPTIONS, DEFAULT_PROGRAM_OPTIONS);

  assertNear(res.meltingTempC, 1084.62, 0.001, 'Copper Melting Temp');
  assert.equal(res.crossSectionSqMils.toFixed(2), '18.79', 'Cross Section Sq.mils');
  assertNear(res.crossSectionCircularMils, 23.93, 0.01, 'Cross Section circular mils');
  assertNear(res.fusingCurrentAmps, 3.5147, 0.001, 'Fusing Current (Amps)');
});

// ============================================================================
// 7. Screenshot 5 Control Values — Ohm's Law & All 9 Subtabs
// ============================================================================
test('Screenshot 5 Benchmark: Ohm\'s Law E-I-R-P & LED Bias + all 9 subtabs', () => {
  const mod = MODULE_MAP['ohms-law'];
  const res = mod.calculator(mod.defaultInputs, DEFAULT_GLOBAL_OPTIONS, DEFAULT_PROGRAM_OPTIONS);

  assertNear(res.volts, 12.0, 1e-6, 'Volts');
  assertNear(res.watts, 12.0, 1e-6, 'Wattage');
  assertNear(res.led.resistorOhms, 1000.0, 0.01, 'LED Bias Resistor (Ohms)');
  assertNear(res.led.resistorPowerW, 0.1, 0.0001, 'LED Bias Power (Watts)');

  // Verify remaining 8 subtabs
  assertNear(res.rSeries.totalOhms, 1790, 1e-6, 'R Series');
  assertNear(res.rParallel.totalOhms, 1 / (1 / 100 + 1 / 220 + 1 / 470 + 1 / 1000), 1e-6, 'R Parallel');
  // 6 dB 50-ohm Pi & T attenuators standard RF values (Pi: R1≈150.48Ω, R2≈37.35Ω; T: R1≈16.61Ω, R2≈66.93Ω)
  assertNear(res.atten.piR1Shunt, 150.476, 0.05, 'PI Atten R1 Shunt');
  assertNear(res.atten.piR2Series, 37.352, 0.05, 'PI Atten R2 Series');
  assertNear(res.atten.tR1Series, 16.614, 0.05, 'T Atten R1 Series');
  assertNear(res.atten.tR2Shunt, 66.931, 0.05, 'T Atten R2 Shunt');
  assertNear(res.cap.parallelTotal, 179, 1e-6, 'C Parallel');
  assert.ok(res.cap.seriesTotal < 10 && res.cap.seriesTotal > 0, 'C Series < smallest cap');
  assertNear(res.ind.seriesTotal, 179, 1e-6, 'L Series');
  assert.ok(res.ind.parallelTotal < 10 && res.ind.parallelTotal > 0, 'L Parallel < smallest ind');
});

// ============================================================================
// 8. Screenshot 6 Control Values — Embedded Resistors (IPC-2316)
// ============================================================================
test('Screenshot 6 Benchmark: Embedded Resistors matches Saturn PCB V8.48 IPC-2316 outputs', () => {
  const mod = MODULE_MAP['embedded-resistors'];
  const res = mod.calculator(mod.defaultInputs, DEFAULT_GLOBAL_OPTIONS, DEFAULT_PROGRAM_OPTIONS);

  assertNear(res.areaSqMils, 5000.0, 0.01, 'Resistor Area (Sq.mils)');
  assertNear(res.ohms, 50.0, 0.001, 'Resistor Ohms');

  // Verify Annular Resistor mode
  const resAnn = mod.calculator(
    { ...mod.defaultInputs, processType: 'Embedded Annular Resistor', outerDiamMils: 100, innerDiamMils: 40 },
    DEFAULT_GLOBAL_OPTIONS,
    DEFAULT_PROGRAM_OPTIONS
  );
  assert.ok(resAnn.areaSqMils > 0 && resAnn.ohms > 0, 'Annular resistor computes positive area & resistance');
});

// ============================================================================
// 9. Screenshot 7 Control Values — PDN Calculator
// ============================================================================
test('Screenshot 7 Benchmark: PDN Calculator matches Saturn PCB V8.48 Target Z, Plane C & Xc', () => {
  const mod = MODULE_MAP['pdn'];
  const res = mod.calculator(mod.defaultInputs, DEFAULT_GLOBAL_OPTIONS, DEFAULT_PROGRAM_OPTIONS);

  assertNear(res.targetImpedanceOhms, 0.25, 0.0001, 'Target PDN Impedance (Ohms)');
  assertNear(res.totalPlaneCapPf, 2587.50, 0.05, 'Total Plane Capacitance (pF)');
  assertNear(res.capacitiveReactanceOhms, 61.5092, 0.002, 'Capacitive Reactance (Ohms)');
  assert.ok(res.curveData.length >= 40, 'PDN curve has rich frequency sweep');
  assert.ok(
    res.curveData.every((pt) => pt.barePlanes > 0 && pt.bulkOnly > 0 && pt.optimized > 0),
    'All PDN curve impedances positive'
  );
});

// ============================================================================
// 10. Screenshot 11 Control Values — XL-XC Reactance
// ============================================================================
test('Screenshot 11 Benchmark: XL-XC Reactance matches Saturn PCB V8.48 exact outputs', () => {
  const mod = MODULE_MAP['xl-xc'];
  const res = mod.calculator(mod.defaultInputs, DEFAULT_GLOBAL_OPTIONS, DEFAULT_PROGRAM_OPTIONS);

  assertNear(res.xcOhms, 0.1592, 0.0002, 'Xc (Ohms)');
  assertNear(res.xlOhms, 6283.1800, 0.001, 'Xl (Ohms)');
  assertNear(res.resonantFreqHz, 5032.9255, 0.001, 'Resonant Frequency (Hz)');
});

// ============================================================================
// 11. Engineering Validation for Remaining 11 Modules
// ============================================================================
test('Engineering checks across remaining SI, Mechanical, Thermal, RF & Conversion modules', () => {
  // Conductor Impedance: 17 mil trace over 10 mil FR-4 -> ~50 Ohm microstrip
  const imp = MODULE_MAP['conductor-impedance'].calculator(
    MODULE_MAP['conductor-impedance'].defaultInputs,
    DEFAULT_GLOBAL_OPTIONS
  );
  assertNear(imp.z0, 51.3, 3.0, '50-ohm Microstrip Z0');
  for (const topo of ['Embedded Microstrip', 'Stripline', 'Asymmetric Stripline', 'Coplanar Waveguide']) {
    const tRes = MODULE_MAP['conductor-impedance'].calculator(
      { ...MODULE_MAP['conductor-impedance'].defaultInputs, topology: topo },
      DEFAULT_GLOBAL_OPTIONS
    );
    assert.ok(tRes.z0 > 5 && tRes.z0 < 200, `${topo} Z0 realistic: ${tRes.z0}`);
  }

  // Conductor Properties: skin depth at 100 MHz in copper ~ 6.6-6.9 um
  const cp = MODULE_MAP['conductor-properties'].calculator(
    MODULE_MAP['conductor-properties'].defaultInputs,
    DEFAULT_GLOBAL_OPTIONS
  );
  assertNear(cp.skinDepthUm, 6.9, 0.6, 'Copper skin depth at 100 MHz');
  assert.ok(cp.rAcOhms >= cp.rDcOhms, 'AC resistance >= DC resistance');

  // Differential Pairs: Zdiff = 2 * Zodd and Zeven > Zodd
  const diff = MODULE_MAP['differential-pairs'].calculator(
    MODULE_MAP['differential-pairs'].defaultInputs,
    DEFAULT_GLOBAL_OPTIONS
  );
  assertNear(diff.zDiff, 2 * diff.zOdd, 1e-6, 'Zdiff = 2*Zodd');
  assert.ok(diff.zEven > diff.zOdd, 'Zeven > Zodd');
  assert.ok(diff.nextPct > 0 && diff.fextPct >= 0, 'XTALK computed');

  // Wavelength: 500 MHz in free space ~ 599.58 mm
  const wl = MODULE_MAP['wavelength'].calculator(
    MODULE_MAP['wavelength'].defaultInputs,
    DEFAULT_GLOBAL_OPTIONS,
    DEFAULT_PROGRAM_OPTIONS
  );
  assertNear(wl.lambda0Mm, 599.58, 0.1, '500 MHz free-space wavelength (mm)');
  assertNear(wl.lambdaEffMm, wl.lambda0Mm / Math.sqrt(4.6), 0.05, 'Substrate wavelength');

  // Min Conductor Spacing: IPC-2221B Table 6-1 at 120V B4 = 0.40 mm (~15.75 mils)
  const sp = MODULE_MAP['min-spacing'].calculator(
    { voltagePeak: 120, standard: 'IPC-2221B', category: 'B4', altitudeM: 1000, actualSpacingMils: 20 },
    DEFAULT_GLOBAL_OPTIONS
  );
  assertNear(sp.minMm, 0.40, 1e-6, 'IPC-2221B 120V B4 exact table value (0.40 mm)');

  // Padstack: pad > drill > finishedHole (for PTH)
  const pad = MODULE_MAP['padstack'].calculator(
    MODULE_MAP['padstack'].defaultInputs,
    DEFAULT_GLOBAL_OPTIONS
  );
  assert.ok(pad.padDiamMils > pad.drillSizeMils && pad.drillSizeMils > pad.finishedHoleMils);

  // Mechanical: 4-layer stackup has 9 stackup elements (2 masks + 4 copper + 3 dielectric)
  const mech = MODULE_MAP['mechanical'].calculator(
    MODULE_MAP['mechanical'].defaultInputs,
    DEFAULT_GLOBAL_OPTIONS
  );
  assert.equal(mech.stackupLayers.length, 9);
  assert.ok(mech.totalMassG > 0 && mech.aspectRatio > 1);

  // Thermal: Tj > Tc > Tb > Ta
  const th = MODULE_MAP['thermal'].calculator(
    MODULE_MAP['thermal'].defaultInputs,
    DEFAULT_GLOBAL_OPTIONS
  );
  assert.ok(th.junctionTempC > th.copperTempC && th.copperTempC >= th.boardTempC && th.boardTempC > 22);

  // Planar Inductors: 5-turn 400 mil square spiral yields realistic hundreds of nH & positive Q, SRF
  const ind = MODULE_MAP['planar-inductors'].calculator(
    MODULE_MAP['planar-inductors'].defaultInputs,
    DEFAULT_GLOBAL_OPTIONS,
    DEFAULT_PROGRAM_OPTIONS
  );
  assert.ok(ind.inductanceNh > 50 && ind.inductanceNh < 1500, `Planar L realistic: ${ind.inductanceNh} nH`);
  assert.ok(ind.srfMHz > 100 && ind.qFactor > 0);

  // PPM-XTAL: 16 MHz @ 20ppm -> 320 Hz tolerance delta
  const xtal = MODULE_MAP['ppm-xtal'].calculator(
    MODULE_MAP['ppm-xtal'].defaultInputs,
    DEFAULT_GLOBAL_OPTIONS
  );
  assertNear(xtal.deltaFreqTolHz, 320.0, 1e-6, '16 MHz @ 20ppm = 320 Hz');
  assertNear(xtal.requiredLoadCapPf, 30.0, 1e-6, '2*(18 - 3) = 30 pF');

  // Conversion: 100 mils = 2.54 mm, 0 dBm = 1 mW, 25°C = 77°F, AWG 22 ≈ 0.6438 mm
  const conv = MODULE_MAP['conversion'].calculator(
    MODULE_MAP['conversion'].defaultInputs,
    DEFAULT_GLOBAL_OPTIONS
  );
  assertNear(conv.length.mm, 2.54, 1e-6, '100 mils = 2.54 mm');
  assertNear(conv.rfPower.mW, 1.0, 1e-6, '0 dBm = 1 mW');
  assertNear(conv.temperature.F, 77.0, 1e-6, '25°C = 77°F');
  assertNear(conv.awg.diamMm, 0.6438, 0.002, 'AWG 22 diameter');
});

// ============================================================================
// 12. Structural Synchronization Check: Registry <-> SceneManager <-> TabWorkspace
// ============================================================================
import fs from 'node:fs';
import path from 'node:path';

test('All 19 registry modules have dedicated 3D scene builders in SceneManager.js and UI panels in TabWorkspace.jsx', () => {
  const sceneCode = fs.readFileSync(path.resolve('src/viewer3d/SceneManager.js'), 'utf8');
  const workspaceCode = fs.readFileSync(path.resolve('src/components/TabWorkspace.jsx'), 'utf8');

  for (const mod of MODULES) {
    const keyDouble = `'${mod.sceneKey}':`;
    const keyBare = `${mod.sceneKey}:`;
    assert.ok(
      sceneCode.includes(keyDouble) || sceneCode.includes(keyBare),
      `SceneManager.js missing 3D builder for sceneKey="${mod.sceneKey}"`
    );
    assert.ok(
      workspaceCode.includes(`'${mod.id}':`) || workspaceCode.includes(`${mod.id}:`),
      `TabWorkspace.jsx missing UI component mapping for id="${mod.id}"`
    );
  }
});

// ============================================================================
// 13. Deep Engineering Physics Audit & Cross-Consistency Verification
// ============================================================================
test('Deep engineering physics: Cohn stripline, asym/CBCPW/embedded limits, skin effect, thermal vias/substrate, mechanical stackup, edge guards', () => {
  const g = DEFAULT_GLOBAL_OPTIONS;
  const p = DEFAULT_PROGRAM_OPTIONS;

  // 1. Cohn Stripline exact impedance & Asymmetric Stripline harmonic superposition
  const sl10 = MODULE_MAP['conductor-impedance'].calculator(
    { topology: 'Stripline', widthMils: 10, heightMils: 10, freqMHz: 500, targetZ0: 50 },
    g
  );
  assertNear(sl10.z0, 43.103, 0.05, 'Cohn Stripline W=10 H=10 T=2.1 Er=4.6');

  const asymEq = MODULE_MAP['conductor-impedance'].calculator(
    { topology: 'Asymmetric Stripline', widthMils: 10, heightMils: 10, height2Mils: 10, freqMHz: 500, targetZ0: 50 },
    g
  );
  assertNear(asymEq.z0, sl10.z0, 1e-6, 'Asymmetric Stripline reduces exactly to Symmetric at H1=H2');

  const asymOff = MODULE_MAP['conductor-impedance'].calculator(
    { topology: 'Asymmetric Stripline', widthMils: 10, heightMils: 5, height2Mils: 50, freqMHz: 500, targetZ0: 50 },
    g
  );
  const sl5 = MODULE_MAP['conductor-impedance'].calculator(
    { topology: 'Stripline', widthMils: 10, heightMils: 5, freqMHz: 500, targetZ0: 50 },
    g
  );
  assert.ok(asymOff.z0 > sl5.z0 && asymOff.z0 < 50, `Asym(5,50) physically bounded: ${asymOff.z0}`);

  // Embedded Microstrip at H2=0 equals bare Microstrip
  const ms17 = MODULE_MAP['conductor-impedance'].calculator(
    { topology: 'Microstrip', widthMils: 17, heightMils: 10, freqMHz: 500, targetZ0: 50 },
    g
  );
  const emb0 = MODULE_MAP['conductor-impedance'].calculator(
    { topology: 'Embedded Microstrip', widthMils: 17, heightMils: 10, height2Mils: 0, freqMHz: 500, targetZ0: 50 },
    g
  );
  assertNear(emb0.z0, ms17.z0, 1e-6, 'Embedded Microstrip H2=0 matches Microstrip');

  // CBCPW smooth monotonic decrease as gap narrows without collapse
  const cpw8 = MODULE_MAP['conductor-impedance'].calculator({ topology: 'Coplanar Waveguide', widthMils: 17, heightMils: 10, gapMils: 8 }, g);
  const cpw5 = MODULE_MAP['conductor-impedance'].calculator({ topology: 'Coplanar Waveguide', widthMils: 17, heightMils: 10, gapMils: 5 }, g);
  const cpw2 = MODULE_MAP['conductor-impedance'].calculator({ topology: 'Coplanar Waveguide', widthMils: 17, heightMils: 10, gapMils: 2 }, g);
  assert.ok(cpw8.z0 > cpw5.z0 && cpw5.z0 > cpw2.z0 && cpw2.z0 > 25, 'CBCPW smooth monotonic');

  // Differential Pairs Stripline matches Conductor Impedance Stripline when uncoupled
  const dpFar = MODULE_MAP['differential-pairs'].calculator(
    { topology: 'Edge-Coupled Stripline', widthMils: 10, spacingMils: 300, heightMils: 10 },
    g
  );
  assertNear(dpFar.z0, sl10.z0, 1e-6, 'Diff Pair Stripline Z0 synced with Conductor Impedance');

  // 2. Conductor Properties smooth DC -> HF skin-effect asymptote
  const cpDc = MODULE_MAP['conductor-properties'].calculator({ widthMils: 10, lengthInches: 1, currentAmps: 1, freqMHz: 0.001, etchFactor: 2 }, g);
  const cpHf = MODULE_MAP['conductor-properties'].calculator({ widthMils: 10, lengthInches: 1, currentAmps: 1, freqMHz: 100, etchFactor: 2 }, g);
  assertNear(cpDc.acDcRatio, 1.0, 0.01, 'DC limit R_AC ≈ R_DC');
  assert.ok(cpHf.acDcRatio > 3.0 && cpHf.acDcRatio < 3.8, `100MHz skin-effect ratio: ${cpHf.acDcRatio}`);

  // 3. Via Properties extreme low-profile microvia guard (no NaN)
  const microVia = MODULE_MAP['via-properties'].calculator(
    { holeDiamMils: 25, padDiamMils: 35, antipadDiamMils: 55, viaHeightMils: 2, platingThicknessMils: 1, viaCount: 4, stubLengthMils: 0 },
    g,
    p
  );
  assert.ok(Number.isFinite(microVia.viaImpedanceOhms) && microVia.viaInductanceNh > 0, 'Microvia finite non-NaN');

  // 4. Padstack NPTH has 0 A spoke current
  const npth = MODULE_MAP['padstack'].calculator({ ...MODULE_MAP['padstack'].defaultInputs, holeType: 'NPTH' }, g);
  assert.equal(npth.spokeCurrentCapAmps, 0, 'NPTH has zero spoke current');

  // 5. Mechanical stackup exact sum, un-doubled prepreg, and plating sensitivity
  const m1 = MODULE_MAP['mechanical'].calculator(MODULE_MAP['mechanical'].defaultInputs, { ...g, platingId: '1oz' });
  const mBare = MODULE_MAP['mechanical'].calculator(MODULE_MAP['mechanical'].defaultInputs, { ...g, platingId: 'Bare PCB' });
  const sumThick = m1.stackupLayers.reduce((s, l) => s + l.thicknessMils, 0);
  assertNear(sumThick, m1.totalThicknessMils, 1e-6, 'Stackup layer sum === total thickness');
  const prepreg = m1.stackupLayers.find((l) => l.type === 'prepreg');
  assertNear(prepreg.thicknessMils, 8.0, 1e-6, 'Prepreg matches 8 mil input');
  assert.ok(m1.totalThicknessMils > mBare.totalThicknessMils, 'Plating affects total thickness');

  // 6. Thermal dual-sided network responds to via count, substrate kThermal, and forced air
  const th16 = MODULE_MAP['thermal'].calculator(MODULE_MAP['thermal'].defaultInputs, g);
  const th0 = MODULE_MAP['thermal'].calculator({ ...MODULE_MAP['thermal'].defaultInputs, thermalViaCount: 0 }, g);
  const thAl = MODULE_MAP['thermal'].calculator(
    { ...MODULE_MAP['thermal'].defaultInputs, thermalViaCount: 0 },
    { ...g, substrateId: 'Alumina 96%', er: 9.4, tg: 1000 }
  );
  const thAir = MODULE_MAP['thermal'].calculator(
    { ...MODULE_MAP['thermal'].defaultInputs, coolingMode: 'Forced Air', airflowMs: 2.0 },
    g
  );
  assert.ok(th0.junctionTempC - th16.junctionTempC > 10, 'Thermal vias strongly reduce Tj');
  assert.ok(th0.junctionTempC - thAl.junctionTempC > 15, 'Alumina substrate strongly reduces Tj vs FR-4');
  assert.ok(th16.junctionTempC - thAir.junctionTempC > 10, 'Forced Air strongly reduces Tj');

  // 7. Planar Inductors skin effect rises with frequency & geomClamped warning
  const indLo = MODULE_MAP['planar-inductors'].calculator({ ...MODULE_MAP['planar-inductors'].defaultInputs, freqMHz: 0.1 }, g, p);
  const indHi = MODULE_MAP['planar-inductors'].calculator({ ...MODULE_MAP['planar-inductors'].defaultInputs, freqMHz: 100 }, g, p);
  assert.ok(indHi.rAcOhms > indLo.rAcOhms * 2 && indLo.rAcOhms >= indLo.rDcOhms && indLo.rAcOhms < indLo.rDcOhms * 1.05, 'Planar inductor skin effect');
  const indClamp = MODULE_MAP['planar-inductors'].calculator(
    { ...MODULE_MAP['planar-inductors'].defaultInputs, turns: 12, outerDiamMils: 400, freqMHz: 10 },
    g,
    p
  );
  assert.equal(indClamp.geomClamped, true, 'Planar geomClamped detected');
  assert.equal(indClamp.status, 'warn', 'Planar geomClamped sets warn status below SRF');

  // 8. Ohm's Law PI & T attenuators exact Z0 input impedance match
  const ohm = MODULE_MAP['ohms-law'].calculator({ attenDb: 6, attenZ0: 50 });
  const par = (a, b) => (a * b) / (a + b);
  const zinPi = par(ohm.atten.piR1Shunt, ohm.atten.piR2Series + par(ohm.atten.piR1Shunt, 50));
  const zinT = ohm.atten.tR1Series + par(ohm.atten.tR2Shunt, ohm.atten.tR1Series + 50);
  assertNear(zinPi, 50.0, 1e-6, 'PI attenuator exact Z0 match');
  assertNear(zinT, 50.0, 1e-6, 'T attenuator exact Z0 match');

  // 9. Conversion ASTM B258 AWG chassis ampacity sanity
  const awg10 = MODULE_MAP['conversion'].calculator({ awgNum: 10 });
  const awg22 = MODULE_MAP['conversion'].calculator({ awgNum: 22 });
  assert.ok(awg10.awg.maxChassisAmps >= 25 && awg10.awg.maxChassisAmps <= 50, 'AWG 10 chassis ampacity');
  assert.ok(awg22.awg.maxChassisAmps >= 3 && awg22.awg.maxChassisAmps <= 7, 'AWG 22 chassis ampacity');
});

test('Modern 2026 IPC / JEDEC / IEEE Standards Compliance across all remediated modules', () => {
  const g = DEFAULT_GLOBAL_OPTIONS;
  const p = DEFAULT_PROGRAM_OPTIONS;

  // 1. IPC-2152 Conductor Properties: Equal-copper internal trace cools >= external + self-consistent R(T)
  const cpEqExt = MODULE_MAP['conductor-properties'].calculator(
    { widthMils: 10, lengthInches: 1, currentAmps: 1.5, freqMHz: 100 },
    { ...g, baseCopperId: '1oz', platingId: 'Bare PCB', conductorLayer: 'External Layer' }
  );
  const cpEqInt = MODULE_MAP['conductor-properties'].calculator(
    { widthMils: 10, lengthInches: 1, currentAmps: 1.5, freqMHz: 100 },
    { ...g, baseCopperId: '1oz', platingId: 'Bare PCB', conductorLayer: 'Internal Layer' }
  );
  assert.ok(cpEqInt.maxCurrentAmps >= cpEqExt.maxCurrentAmps, 'IPC-2152: Internal trace I_max >= External at equal copper');
  const cpHot = MODULE_MAP['conductor-properties'].calculator(
    { widthMils: 10, lengthInches: 1, currentAmps: 3.5, freqMHz: 100 },
    { ...g, conductorLayer: 'External Layer' }
  );
  assert.ok(cpHot.rDcOhms > cpEqExt.rDcOhms * 0.5 && cpHot.conductorTempC > 60, 'Self-consistent R_dc rises with actual trace temp');
  assert.ok(cpEqInt.capTotalPf > cpEqExt.capTotalPf * 1.4, 'Internal stripline capacitance > external microstrip capacitance');

  // 2. Differential Pairs: Exact geometric identity sqrt(Zeven*Zodd)==Z0 & Air microstrip FEXT -> 0
  const dpMs = MODULE_MAP['differential-pairs'].calculator(
    { topology: 'Edge-Coupled Microstrip', widthMils: 7, spacingMils: 7, heightMils: 5 },
    g
  );
  const dpAir = MODULE_MAP['differential-pairs'].calculator(
    { topology: 'Edge-Coupled Microstrip', widthMils: 7, spacingMils: 7, heightMils: 5 },
    { ...g, er: 1.0001 }
  );
  assertNear(Math.sqrt(dpMs.zEven * dpMs.zOdd), dpMs.z0, 1e-6, 'Exact mode impedance sqrt(Zeven*Zodd)==Z0');
  assert.ok(Math.abs(dpAir.fextMv) < Math.abs(dpMs.fextMv) * 0.02, 'Microstrip FEXT vanishes in homogeneous air (Er->1)');

  // 3. Thermal Management: Flat-plate Nusselt monotonic up to 40 m/s + JEDEC JESD51 parallel top heatsink
  const th2 = MODULE_MAP['thermal'].calculator({ ...MODULE_MAP['thermal'].defaultInputs, coolingMode: 'Forced Air', airflowMs: 2 }, g);
  const th15 = MODULE_MAP['thermal'].calculator({ ...MODULE_MAP['thermal'].defaultInputs, coolingMode: 'Forced Air', airflowMs: 15 }, g);
  const th40 = MODULE_MAP['thermal'].calculator({ ...MODULE_MAP['thermal'].defaultInputs, coolingMode: 'Forced Air', airflowMs: 40 }, g);
  assert.ok(th40.hConv > th15.hConv && th15.hConv > th2.hConv, 'Flat-plate Nusselt h_conv strictly increases with airflow');
  const thHs = MODULE_MAP['thermal'].calculator({ ...MODULE_MAP['thermal'].defaultInputs, coolingMode: 'Heatsink', airflowMs: 2 }, g);
  assert.ok(thHs.pHeatsinkW > 0.5 && thHs.pPcbW > 0.5, 'JEDEC dual-path heatsink shares heat between top fins and PCB');
  assertNear(thHs.pHeatsinkW + thHs.pPcbW, thHs.powerW, 1e-6, 'Thermal energy conservation P_hs + P_pcb == P');
  assertNear(
    thHs.dtDieToCaseC + thHs.dtTimSolderC + thHs.dtPadToBoardC + thHs.dtBoardToAmbC,
    thHs.tempRiseTotalC,
    1e-6,
    'Thermal waterfall exact sum in Heatsink mode'
  );
  assert.ok(thHs.junctionTempC > thHs.copperTempC && thHs.copperTempC >= thHs.boardTempC && thHs.boardTempC > thHs.ambientTempC);

  // 4. Planar Inductors: FR-4 dielectric tan(delta) + proximity losses realistically cap Q vs low-loss substrate
  const piFr4 = MODULE_MAP['planar-inductors'].calculator({ ...MODULE_MAP['planar-inductors'].defaultInputs, freqMHz: 100 }, g, p);
  const piLowDf = MODULE_MAP['planar-inductors'].calculator(
    { ...MODULE_MAP['planar-inductors'].defaultInputs, freqMHz: 100 },
    { ...g, er: 4.6, df: 0.001 },
    p
  );
  assert.ok(piFr4.qFactor > 20 && piFr4.qFactor < 95, 'FR-4 100 MHz spiral Q realistically bounded by proximity + tan(delta)');
  assert.ok(piLowDf.qFactor > piFr4.qFactor, 'Low-loss dielectric improves planar inductor Q');

  // 5. Embedded Annular Resistor: NIST PDR inner-edge crowding triggers critical burnout before area-averaged P_max
  const erAnn = MODULE_MAP['embedded-resistors'].calculator(
    {
      processType: 'Embedded Annular Resistor',
      sheetRes: 25,
      outerDiamMils: 200,
      innerDiamMils: 40,
      powerDensityWPerSqIn: 10,
      appliedVoltageV: 1.0,
    },
    g,
    p
  );
  assert.ok(erAnn.appliedPowerW < erAnn.maxPowerW && erAnn.appliedPowerW > erAnn.effectiveMaxPowerW, 'Annular power between P_eff and P_avg');
  assert.equal(erAnn.status, 'critical', 'Annular inner-edge burnout caught even when P < average P_max');

  // 6. Mechanical 4L Foil Construction: Prepreg-Core-Prepreg ~1.60 mm standard thickness
  const mech4 = MODULE_MAP['mechanical'].calculator(MODULE_MAP['mechanical'].defaultInputs, g);
  assert.equal(mech4.stackupLayers[2].type, 'prepreg', '4L foil construction puts Prepreg 1 between L1 and L2');
  assert.equal(mech4.stackupLayers[4].type, 'core', '4L foil construction puts central Core between L2 and L3');
  assert.equal(mech4.stackupLayers[6].type, 'prepreg', '4L foil construction puts Prepreg 2 between L3 and L4');
  assert.ok(mech4.totalThicknessMm > 1.5 && mech4.totalThicknessMm < 1.7, 'Default 4L PCB matches standard 1.6 mm thickness');

  // 7. Min Spacing: Exact IPC-2221B Table 6-1 fixes (300V A7 = 0.80mm, >500V A6 = 0.00305 mm/V) & IPC-9592B low-V floor
  const sp300A7 = MODULE_MAP['min-spacing'].calculator({ voltagePeak: 300, standard: 'IPC-2221B', category: 'A7', altitudeM: 2000, actualSpacingMils: 40 });
  assertNear(sp300A7.minMm, 0.80, 1e-6, 'IPC-2221B Table 6-1: 300V A7 == 0.80 mm');
  const sp1000A6 = MODULE_MAP['min-spacing'].calculator({ voltagePeak: 1000, standard: 'IPC-2221B', category: 'A6', altitudeM: 2000, actualSpacingMils: 150 });
  assertNear(sp1000A6.minMm, 1.50 + 500 * 0.00305, 1e-6, 'IPC-2221B Table 6-1: >500V A6 uses 0.00305 mm/V');
  const sp9592Low = MODULE_MAP['min-spacing'].calculator({ voltagePeak: 12, standard: 'IPC-9592B', category: 'B2', altitudeM: 2000, actualSpacingMils: 15 });
  assert.ok(sp9592Low.minMm <= 0.30, 'IPC-9592B 12V low-voltage bracket does not demand >1.5 mm');

  // 8. Padstack: IPC-2221 FabAllowance (24/20/16 mil) & NPTH copper keepout
  const psA = MODULE_MAP['padstack'].calculator({ leadDiamMils: 28, densityLevel: 'Level A (Most)', holeType: 'PTH' }, g);
  const psB = MODULE_MAP['padstack'].calculator({ leadDiamMils: 28, densityLevel: 'Level B (Nominal)', holeType: 'PTH' }, g);
  const psC = MODULE_MAP['padstack'].calculator({ leadDiamMils: 28, densityLevel: 'Level C (Least)', holeType: 'PTH' }, g);
  assertNear(psA.padDiamMils - psA.finishedHoleMils, 28, 1e-6, 'IPC-2221 Level A: Pad = Hole + 28 mil');
  assertNear(psB.padDiamMils - psB.finishedHoleMils, 24, 1e-6, 'IPC-2221 Level B: Pad = Hole + 24 mil');
  assertNear(psC.padDiamMils - psC.finishedHoleMils, 20, 1e-6, 'IPC-2221 Level C: Pad = Hole + 20 mil');
  const psNpth = MODULE_MAP['padstack'].calculator({ leadDiamMils: 100, densityLevel: 'Level B (Nominal)', holeType: 'NPTH' }, g);
  assert.equal(psNpth.isNpthKeepout, true, 'NPTH flagged as copper keepout');
  assert.equal(psNpth.actualAnnularRingMils, 0, 'NPTH has 0 mil plated annular ring');
});
