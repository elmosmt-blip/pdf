import {
  CU_RHO_20,
  IPC_6012F_COPPER_TABLES,
  MIL_TO_MM,
  clampPos,
  getIpc6012fFinishedCopper,
} from '../units.js';

// Standard E24 (5%/1%) & E96 (1%) resistor decade lookup helpers
const E24_BASE = [
  1.0, 1.1, 1.2, 1.3, 1.5, 1.6, 1.8, 2.0, 2.2, 2.4, 2.7, 3.0,
  3.3, 3.6, 3.9, 4.3, 4.7, 5.1, 5.6, 6.2, 6.8, 7.5, 8.2, 9.1,
];

function findNearestE24(ohms) {
  if (!Number.isFinite(ohms) || ohms <= 0) return 0;
  const exp = Math.floor(Math.log10(ohms));
  const pow = 10 ** exp;
  let best = E24_BASE[0] * pow;
  let bestErr = Math.abs(ohms - best);
  for (const mult of [pow / 10, pow, pow * 10]) {
    for (const b of E24_BASE) {
      const cand = b * mult;
      const err = Math.abs(ohms - cand);
      if (err < bestErr) {
        bestErr = err;
        best = cand;
      }
    }
  }
  return Number(best.toPrecision(4));
}

function findNearestE96(ohms) {
  if (!Number.isFinite(ohms) || ohms <= 0) return 0;
  const exp = Math.floor(Math.log10(ohms));
  const norm = ohms / 10 ** exp;
  const k = Math.round(96 * Math.log10(norm));
  const val = 10 ** (k / 96) * 10 ** exp;
  return Number(val.toPrecision(3));
}

function recommendSmdResistorPkg(powerW) {
  // 2x thermal derating per IPC-2221 / standard reliability practice
  const reqW = powerW * 2;
  if (reqW <= 0.0625) return { pkg: '0402', ratingW: 0.063, label: '0402 (1/16W)' };
  if (reqW <= 0.1) return { pkg: '0603', ratingW: 0.1, label: '0603 (1/10W)' };
  if (reqW <= 0.125) return { pkg: '0805', ratingW: 0.125, label: '0805 (1/8W)' };
  if (reqW <= 0.25) return { pkg: '1206', ratingW: 0.25, label: '1206 (1/4W)' };
  if (reqW <= 0.5) return { pkg: '1210', ratingW: 0.5, label: '1210 (1/2W)' };
  if (reqW <= 1.0) return { pkg: '2512', ratingW: 1.0, label: '2512 (1W)' };
  return { pkg: 'Power THT', ratingW: Math.ceil(reqW), label: `Power (${Math.ceil(reqW)}W+)` };
}

function classifyLedColorByVf(vf) {
  if (vf < 1.65) return { name: 'IR / Deep Red', hex: '#dc2626', glow: '#f87171' };
  if (vf <= 2.05) return { name: 'Red', hex: '#ef4444', glow: '#ff6b6b' };
  if (vf <= 2.25) return { name: 'Amber / Yellow', hex: '#f59e0b', glow: '#fcd34d' };
  if (vf <= 2.75) return { name: 'Green', hex: '#22c55e', glow: '#4ade80' };
  if (vf <= 3.15) return { name: 'Blue', hex: '#3b82f6', glow: '#60a5fa' };
  return { name: 'White / UV', hex: '#e0f2fe', glow: '#bae6fd' };
}

// ============================================================================
// 18. Ohm's Law (E-I-R-P Wheel + All 9 Circuit Subtabs)
// ============================================================================
export const OHMS_SUBTABS = [
  'LED Bias',
  'R Series',
  'R Parallel',
  'PI Atten',
  'T Atten',
  'C Series',
  'C Parallel',
  'L Series',
  'L Parallel',
];

export function calcOhmsLaw(inputs) {
  const solveFor = inputs.solveFor || 'Volts'; // 'Volts' | 'Amps' | 'Ohms'
  const inAmps = clampPos(inputs.amps ?? 1, 1e-9);
  const inOhms = clampPos(inputs.ohms ?? 12, 1e-9);
  const inVolts = clampPos(inputs.volts ?? 12, 1e-9);

  let volts;
  let amps;
  let ohms;
  if (solveFor === 'Amps') {
    volts = inVolts;
    ohms = inOhms;
    amps = volts / ohms;
  } else if (solveFor === 'Ohms') {
    volts = inVolts;
    amps = inAmps;
    ohms = volts / amps;
  } else {
    // Default: Solve For Volts (matches Screenshot 5: 1 A, 12 Ω -> 12.0000 V, 12.0000 W)
    amps = inAmps;
    ohms = inOhms;
    volts = amps * ohms;
  }
  const watts = volts * amps;

  // --- Subtab 1: LED Bias ---
  const activeSubtab = inputs.activeSubtab || 'LED Bias';
  const ledSupplyV = clampPos(inputs.ledSupplyV ?? 12, 0.1);
  const ledVf = Math.max(0, Number(inputs.ledVf ?? 2));
  const solveForLedCurrent = Boolean(inputs.solveForLedCurrent);
  const ledCurrentMaIn = clampPos(inputs.ledCurrentMa ?? 10, 0.01);
  const ledResistorIn = clampPos(inputs.ledResistorOhms ?? 1000, 0.1);

  const vDropRes = Math.max(0, ledSupplyV - ledVf);
  let ledResistorOhms;
  let ledCurrentMa;
  let ledResistorPowerW;
  let ledPowerW;

  if (solveForLedCurrent) {
    ledResistorOhms = ledResistorIn;
    ledCurrentMa = (vDropRes / ledResistorOhms) * 1000;
    ledResistorPowerW = (vDropRes * vDropRes) / ledResistorOhms;
    ledPowerW = (ledVf * ledCurrentMa) / 1000;
  } else {
    ledCurrentMa = ledCurrentMaIn;
    const iA = ledCurrentMa / 1000;
    ledResistorOhms = vDropRes / iA;
    ledResistorPowerW = vDropRes * iA;
    ledPowerW = ledVf * iA;
  }
  const ledBrightness = Math.min(1.5, Math.max(0, ledCurrentMa / 20));
  const ledNearestE24 = findNearestE24(ledResistorOhms);
  const ledActualCurrentMa = ledNearestE24 > 0 ? (vDropRes / ledNearestE24) * 1000 : 0;
  const ledPkg = recommendSmdResistorPkg(ledResistorPowerW);
  const ledColor = classifyLedColorByVf(ledVf);
  const ledEfficiencyPct = ledSupplyV > 0 ? Math.min(100, (ledVf / ledSupplyV) * 100) : 0;

  // --- Subtab 2 & 3: R Series / R Parallel ---
  const rList = (Array.isArray(inputs.rValues) && inputs.rValues.length > 0
    ? inputs.rValues
    : [100, 220, 470, 1000]
  ).map((v) => clampPos(v, 0.001));
  const rSupplyV = clampPos(inputs.rSupplyV ?? 12, 0.1);
  const rSeriesTotal = rList.reduce((a, b) => a + b, 0);
  const rSeriesCurrentA = rSupplyV / rSeriesTotal;
  const rSeriesTotalPowerW = rSupplyV * rSeriesCurrentA;
  const rSeriesDrops = rList.map((r, idx) => ({
    name: `R${idx + 1}`,
    r,
    vDrop: rSeriesCurrentA * r,
    vSharePct: (r / rSeriesTotal) * 100,
    powerW: rSeriesCurrentA * rSeriesCurrentA * r,
  }));

  const rParallelTotal = 1.0 / rList.reduce((acc, r) => acc + 1.0 / r, 0);
  const rParallelCurrentA = rSupplyV / rParallelTotal;
  const rParallelTotalPowerW = rSupplyV * rParallelCurrentA;
  const rParallelBranches = rList.map((r, idx) => {
    const iBranchA = rSupplyV / r;
    return {
      name: `R${idx + 1}`,
      r,
      iBranchA,
      iSharePct: (iBranchA / rParallelCurrentA) * 100,
      powerW: (rSupplyV * rSupplyV) / r,
    };
  });

  // --- Subtab 4 & 5: PI Attenuator & T Attenuator ---
  const attenDb = Math.min(200, clampPos(inputs.attenDb ?? 6, 0.1));
  const attenZ0 = clampPos(inputs.attenZ0 ?? 50, 1);
  const K = 10 ** (attenDb / 20);
  const piR1Shunt = attenZ0 * ((K + 1) / (K - 1));
  const piR2Series = attenZ0 * ((K * K - 1) / (2 * K));
  const tR1Series = attenZ0 * ((K - 1) / (K + 1));
  const tR2Shunt = attenZ0 * ((2 * K) / (K * K - 1));
  const voltageRatio = 1 / K;
  const powerRatio = 1 / (K * K);

  // --- Subtab 6 & 7: C Series / C Parallel ---
  const cList = (Array.isArray(inputs.cValues) && inputs.cValues.length > 0
    ? inputs.cValues
    : [10, 22, 47, 100]
  ).map((v) => clampPos(v, 1e-6));
  const cUnit = inputs.cUnit || 'nF';
  const cSeriesTotal = 1.0 / cList.reduce((acc, c) => acc + 1.0 / c, 0);
  const cParallelTotal = cList.reduce((a, b) => a + b, 0);

  // --- Subtab 8 & 9: L Series / L Parallel ---
  const lList = (Array.isArray(inputs.lValues) && inputs.lValues.length > 0
    ? inputs.lValues
    : [10, 22, 47, 100]
  ).map((v) => clampPos(v, 1e-6));
  const lUnit = inputs.lUnit || 'uH';
  const lSeriesTotal = lList.reduce((a, b) => a + b, 0);
  const lParallelTotal = 1.0 / lList.reduce((acc, l) => acc + 1.0 / l, 0);

  let status = 'ok';
  let statusText = `${volts.toFixed(2)}V / ${amps.toFixed(2)}A / ${ohms.toFixed(2)}Ω (${watts.toFixed(2)}W)`;
  if (activeSubtab === 'LED Bias' && ledSupplyV <= ledVf) {
    status = 'critical';
    statusText = `Supply (${ledSupplyV}V) ≤ LED Vf (${ledVf}V) — LED Off`;
  } else if (activeSubtab === 'LED Bias' && ledResistorPowerW > 0.25) {
    status = 'warn';
    statusText = `R Power ${(ledResistorPowerW * 1000).toFixed(0)} mW (Use ${ledPkg.pkg})`;
  } else if (activeSubtab === 'PI Atten' || activeSubtab === 'T Atten') {
    statusText = `${activeSubtab}: ${attenDb} dB @ ${attenZ0}Ω (Vout ${(voltageRatio * 100).toFixed(1)}%)`;
  } else if (activeSubtab === 'R Series') {
    statusText = `R_ser = ${rSeriesTotal.toFixed(1)} Ω · I = ${(rSeriesCurrentA * 1000).toFixed(2)} mA`;
  } else if (activeSubtab === 'R Parallel') {
    statusText = `R_par = ${rParallelTotal.toFixed(2)} Ω · I = ${(rParallelCurrentA * 1000).toFixed(1)} mA`;
  } else if (activeSubtab === 'C Series' || activeSubtab === 'C Parallel') {
    const val = activeSubtab === 'C Series' ? cSeriesTotal : cParallelTotal;
    statusText = `${activeSubtab} = ${val.toFixed(2)} ${cUnit}`;
  } else if (activeSubtab === 'L Series' || activeSubtab === 'L Parallel') {
    const val = activeSubtab === 'L Series' ? lSeriesTotal : lParallelTotal;
    statusText = `${activeSubtab} = ${val.toFixed(2)} ${lUnit}`;
  }

  return {
    solveFor,
    volts,
    amps,
    ohms,
    watts,
    activeSubtab,
    led: {
      supplyV: ledSupplyV,
      vf: ledVf,
      vDropRes,
      currentMa: ledCurrentMa,
      resistorOhms: ledResistorOhms,
      nearestE24Ohms: ledNearestE24,
      actualCurrentMa: ledActualCurrentMa,
      resistorPowerW: ledResistorPowerW,
      ledPowerW,
      recommendedPkg: ledPkg,
      color: ledColor,
      efficiencyPct: ledEfficiencyPct,
      brightness: ledBrightness,
      solveForCurrent: solveForLedCurrent,
    },
    rSeries: {
      values: rList,
      supplyV: rSupplyV,
      totalOhms: rSeriesTotal,
      currentA: rSeriesCurrentA,
      totalPowerW: rSeriesTotalPowerW,
      drops: rSeriesDrops,
    },
    rParallel: {
      values: rList,
      supplyV: rSupplyV,
      totalOhms: rParallelTotal,
      currentA: rParallelCurrentA,
      totalPowerW: rParallelTotalPowerW,
      branches: rParallelBranches,
    },
    atten: {
      attenDb,
      z0: attenZ0,
      K,
      voltageRatio,
      powerRatio,
      piR1Shunt,
      piR2Series,
      piR1E96: findNearestE96(piR1Shunt),
      piR2E96: findNearestE96(piR2Series),
      tR1Series,
      tR2Shunt,
      tR1E96: findNearestE96(tR1Series),
      tR2E96: findNearestE96(tR2Shunt),
    },
    cap: {
      values: cList,
      unit: cUnit,
      seriesTotal: cSeriesTotal,
      parallelTotal: cParallelTotal,
    },
    ind: {
      values: lList,
      unit: lUnit,
      seriesTotal: lSeriesTotal,
      parallelTotal: lParallelTotal,
    },
    status,
    statusText,
  };
}

// ============================================================================
// 19. Conversion Calculator (Length, Copper, Temp, RF Power, AWG, Area)
// ============================================================================
export const AWG_CHOICES = [
  { label: '0000 (4/0)', num: -3 },
  { label: '000 (3/0)', num: -2 },
  { label: '00 (2/0)', num: -1 },
  { label: '0 (1/0)', num: 0 },
  ...Array.from({ length: 40 }, (_, i) => ({ label: `AWG ${i + 1}`, num: i + 1 })),
];

export function calcConversion(inputs) {
  const category = inputs.category || 'length';

  // 1. Length (canonical: mils)
  const lenVal = Number(inputs.lengthValue ?? 100);
  const lenUnit = inputs.lengthUnit || 'mils';
  const toMilsFactor = {
    mils: 1,
    mm: 1 / MIL_TO_MM,
    um: 1 / 25.4,
    inch: 1000,
    cm: 10 / MIL_TO_MM,
  };
  const lenMils = lenVal * (toMilsFactor[lenUnit] || 1);
  const length = {
    mils: lenMils,
    mm: lenMils * MIL_TO_MM,
    um: lenMils * 25.4,
    inch: lenMils / 1000,
    cm: (lenMils * MIL_TO_MM) / 10,
  };

  // 2. Copper Weight (canonical: oz; Saturn V8.48 standard 1 oz = 1.40 mils = 35.56 um; also show exact IPC mass 1.378 mils = 35 um)
  const cuVal = clampPos(inputs.copperValue ?? 1, 0.001);
  const cuUnit = inputs.copperUnit || 'oz';
  const cuToOz = {
    oz: 1,
    mils: 1 / 1.4,
    um: 1 / 35.56,
    mm: 1 / 0.03556,
  };
  const cuOz = cuVal * (cuToOz[cuUnit] || 1);
  const copper = {
    oz: cuOz,
    mils: cuOz * 1.4,
    um: cuOz * 35.56,
    mm: cuOz * 0.03556,
    exactIpcUm: cuOz * 34.798,
    exactIpcMils: cuOz * 1.37,
    ipc6012f: {
      ...getIpc6012fFinishedCopper(cuOz, { isInternal: false, ipcClass: 'Class 2' }),
      tables: IPC_6012F_COPPER_TABLES,
    },
  };

  // 3. Temperature (canonical: °C)
  const tempVal = Number(inputs.tempValue ?? 25);
  const tempUnit = inputs.tempUnit || 'C';
  const tempC =
    tempUnit === 'F' ? (tempVal - 32) / 1.8 : tempUnit === 'K' ? tempVal - 273.15 : tempVal;
  const temperature = {
    C: tempC,
    F: tempC * 1.8 + 32,
    K: tempC + 273.15,
  };

  // 4. RF Power / Voltage (canonical: mW at z0)
  const rfValRaw = Number(inputs.rfValue ?? 0);
  const rfVal = Number.isFinite(rfValRaw) ? rfValRaw : 0;
  const rfUnit = inputs.rfUnit || 'dBm';
  const rfZ0 = clampPos(inputs.rfZ0 ?? 50, 1);
  let mw;
  if (rfUnit === 'dBm') mw = 10 ** (Math.max(-300, Math.min(300, rfVal)) / 10);
  else if (rfUnit === 'dBW') mw = 10 ** ((Math.max(-330, Math.min(270, rfVal)) + 30) / 10);
  else if (rfUnit === 'W') mw = Math.min(1e30, Math.max(1e-12, rfVal * 1000));
  else if (rfUnit === 'Vrms') mw = Math.min(1e30, Math.max(1e-12, ((rfVal * rfVal) / rfZ0) * 1000));
  else if (rfUnit === 'Vpp') {
    const vrms = rfVal / (2 * Math.SQRT2);
    mw = Math.min(1e30, Math.max(1e-12, ((vrms * vrms) / rfZ0) * 1000));
  } else {
    mw = Math.min(1e30, Math.max(1e-12, rfVal));
  }
  const watts = mw / 1000;
  const vrms = Math.sqrt(watts * rfZ0);
  const rfPower = {
    dBm: 10 * Math.log10(mw),
    dBW: 10 * Math.log10(watts),
    mW: mw,
    W: watts,
    Vrms: vrms,
    Vpp: vrms * 2 * Math.SQRT2,
    z0: rfZ0,
  };

  // 5. AWG Wire Gauge (ASTM B258 exact formula)
  const awgNum = Math.max(-3, Math.min(40, Math.round(Number(inputs.awgNum ?? 22))));
  const diamMm = 0.127 * 92 ** ((36 - awgNum) / 39);
  const diamMils = diamMm / MIL_TO_MM;
  const areaMm2 = (Math.PI / 4) * diamMm * diamMm;
  const areaSqMils = (Math.PI / 4) * diamMils * diamMils;
  const areaCmil = diamMils * diamMils;
  const ohmPerKm = (CU_RHO_20 * 1000) / (areaMm2 * 1e-6);
  const ohmPer1000Ft = ohmPerKm * 0.3048;
  // Standard open-air chassis wiring ampacity (matches Handbook of Electronic Tables: AWG22 ~4.6A, AWG10 ~34A)
  const maxChassisAmps = Math.max(0.05, 0.042 * areaCmil ** 0.725);
  const awg = {
    awgNum,
    diamMm,
    diamMils,
    areaMm2,
    areaSqMils,
    areaCmil,
    ohmPerKm,
    ohmPer1000Ft,
    maxChassisAmps,
  };

  // 6. Area (canonical: sq.mils)
  const areaVal = clampPos(inputs.areaValue ?? 1000, 1e-9);
  const areaUnit = inputs.areaUnit || 'sqMils';
  const areaToSqMils = {
    sqMils: 1,
    cmil: Math.PI / 4,
    sqIn: 1e6,
    mm2: 1 / (MIL_TO_MM * MIL_TO_MM),
    cm2: 100 / (MIL_TO_MM * MIL_TO_MM),
  };
  const aSqMils = areaVal * (areaToSqMils[areaUnit] || 1);
  const area = {
    sqMils: aSqMils,
    cmil: aSqMils * (4 / Math.PI),
    sqIn: aSqMils / 1e6,
    mm2: aSqMils * MIL_TO_MM * MIL_TO_MM,
    cm2: (aSqMils * MIL_TO_MM * MIL_TO_MM) / 100,
  };

  return {
    category,
    length,
    copper,
    temperature,
    rfPower,
    awg,
    area,
    status: 'ok',
    statusText: `${length.mils.toFixed(1)} mils = ${length.mm.toFixed(3)} mm | AWG ${awgNum}`,
  };
}
