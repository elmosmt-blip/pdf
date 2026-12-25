import { CU_RHO_20, MIL_TO_MM, clampPos } from '../units.js';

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
  const ledBrightness = Math.min(1.5, Math.max(0, ledCurrentMa / 20)); // Normalized visual intensity

  // --- Subtab 2 & 3: R Series / R Parallel ---
  const rList = (Array.isArray(inputs.rValues) && inputs.rValues.length > 0
    ? inputs.rValues
    : [100, 220, 470, 1000]
  ).map((v) => clampPos(v, 0.001));
  const rSupplyV = clampPos(inputs.rSupplyV ?? 12, 0.1);
  const rSeriesTotal = rList.reduce((a, b) => a + b, 0);
  const rSeriesCurrentA = rSupplyV / rSeriesTotal;
  const rSeriesDrops = rList.map((r) => ({
    r,
    vDrop: rSeriesCurrentA * r,
    powerW: rSeriesCurrentA * rSeriesCurrentA * r,
  }));

  const rParallelTotal = 1.0 / rList.reduce((acc, r) => acc + 1.0 / r, 0);
  const rParallelCurrentA = rSupplyV / rParallelTotal;
  const rParallelBranches = rList.map((r) => ({
    r,
    iBranchA: rSupplyV / r,
    powerW: (rSupplyV * rSupplyV) / r,
  }));

  // --- Subtab 4 & 5: PI Attenuator & T Attenuator ---
  const attenDb = clampPos(inputs.attenDb ?? 6, 0.1);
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
    statusText = `Supply (+V=${ledSupplyV}V) ≤ LED Vf (${ledVf}V) — LED Off!`;
  } else if (activeSubtab === 'LED Bias' && ledResistorPowerW > 0.25) {
    status = 'warn';
    statusText = `Resistor Power ${(ledResistorPowerW * 1000).toFixed(0)} mW (> 1/4W SMD 0805)`;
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
      currentMa: ledCurrentMa,
      resistorOhms: ledResistorOhms,
      resistorPowerW: ledResistorPowerW,
      ledPowerW,
      brightness: ledBrightness,
      solveForCurrent: solveForLedCurrent,
    },
    rSeries: {
      values: rList,
      supplyV: rSupplyV,
      totalOhms: rSeriesTotal,
      currentA: rSeriesCurrentA,
      drops: rSeriesDrops,
    },
    rParallel: {
      values: rList,
      supplyV: rSupplyV,
      totalOhms: rParallelTotal,
      currentA: rParallelCurrentA,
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
      tR1Series,
      tR2Shunt,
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
    exactIpcUm: cuOz * 34.79,
    exactIpcMils: cuOz * 1.37,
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
  const rfVal = Number(inputs.rfValue ?? 0);
  const rfUnit = inputs.rfUnit || 'dBm';
  const rfZ0 = clampPos(inputs.rfZ0 ?? 50, 1);
  let mw;
  if (rfUnit === 'dBm') mw = 10 ** (rfVal / 10);
  else if (rfUnit === 'dBW') mw = 10 ** ((rfVal + 30) / 10);
  else if (rfUnit === 'W') mw = Math.max(1e-12, rfVal * 1000);
  else if (rfUnit === 'Vrms') mw = Math.max(1e-12, ((rfVal * rfVal) / rfZ0) * 1000);
  else if (rfUnit === 'Vpp') {
    const vrms = rfVal / (2 * Math.SQRT2);
    mw = Math.max(1e-12, ((vrms * vrms) / rfZ0) * 1000);
  } else {
    mw = Math.max(1e-12, rfVal);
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
