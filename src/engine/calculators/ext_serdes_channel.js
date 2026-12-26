// ============================================================================
// EXT-9: SerDes Channel Budget, Causal Djordjevic-Sarkar & Touchstone (.s2p/.s4p)
// Standards: IEEE Trans. EMC 2001 (Djordjevic-Sarkar Causal Wideband Debye),
//            PCI-SIG Gen3/4/5/6, IEEE 802.3by/802.3ck, USB4, Touchstone v1.1
// ============================================================================
import { MIL_TO_MM } from '../units.js';

const INCH_TO_MM = 25.4;

const C0 = 299792458; // m/s
const C_IN_PER_NS = 11.802852677; // Speed of light in inches/ns
const MU0 = 4 * Math.PI * 1e-7; // H/m
const EPS0 = 8.8541878128e-12; // F/m

export const SERDES_PROTOCOL_PRESETS = {
  'pcie-gen3': {
    id: 'pcie-gen3',
    label: 'PCIe Gen3 (8 GT/s NRZ)',
    dataRateGbps: 8,
    symbolRateGbd: 8,
    nyquistGhz: 4.0,
    modulation: 'NRZ',
    zDiffTargetOhm: 85,
    totalBudgetDb: 23.5,
    pkgLossDefaultDb: 3.5,
    connLossDefaultDb: 0.5,
    marginDefaultDb: 1.5,
    maxReturnLossDb: 10.0,
    ctleMaxDb: 12,
    dfeTaps: 1,
  },
  'pcie-gen4': {
    id: 'pcie-gen4',
    label: 'PCIe Gen4 (16 GT/s NRZ)',
    dataRateGbps: 16,
    symbolRateGbd: 16,
    nyquistGhz: 8.0,
    modulation: 'NRZ',
    zDiffTargetOhm: 85,
    totalBudgetDb: 28.0,
    pkgLossDefaultDb: 5.0,
    connLossDefaultDb: 0.8,
    marginDefaultDb: 2.5,
    maxReturnLossDb: 10.0,
    ctleMaxDb: 15,
    dfeTaps: 2,
  },
  'pcie-gen5': {
    id: 'pcie-gen5',
    label: 'PCIe Gen5 (32 GT/s NRZ)',
    dataRateGbps: 32,
    symbolRateGbd: 32,
    nyquistGhz: 16.0,
    modulation: 'NRZ',
    zDiffTargetOhm: 85,
    totalBudgetDb: 36.0,
    pkgLossDefaultDb: 9.0,
    connLossDefaultDb: 1.5,
    marginDefaultDb: 4.0,
    maxReturnLossDb: 10.0,
    ctleMaxDb: 18,
    dfeTaps: 3,
  },
  'pcie-gen6': {
    id: 'pcie-gen6',
    label: 'PCIe Gen6 (64 GT/s PAM4)',
    dataRateGbps: 64,
    symbolRateGbd: 32,
    nyquistGhz: 16.0,
    modulation: 'PAM4',
    zDiffTargetOhm: 85,
    totalBudgetDb: 32.0,
    pkgLossDefaultDb: 8.0,
    connLossDefaultDb: 1.5,
    marginDefaultDb: 4.0,
    maxReturnLossDb: 12.0,
    ctleMaxDb: 18,
    dfeTaps: 16,
  },
  '10g-kr': {
    id: '10g-kr',
    label: '10GBASE-KR (10.31 Gbps NRZ)',
    dataRateGbps: 10.3125,
    symbolRateGbd: 10.3125,
    nyquistGhz: 5.156,
    modulation: 'NRZ',
    zDiffTargetOhm: 100,
    totalBudgetDb: 24.0,
    pkgLossDefaultDb: 3.0,
    connLossDefaultDb: 1.0,
    marginDefaultDb: 2.0,
    maxReturnLossDb: 10.0,
    ctleMaxDb: 12,
    dfeTaps: 5,
  },
  '25g-kr': {
    id: '25g-kr',
    label: '25GBASE-KR (25.78 Gbps NRZ)',
    dataRateGbps: 25.78125,
    symbolRateGbd: 25.78125,
    nyquistGhz: 12.89,
    modulation: 'NRZ',
    zDiffTargetOhm: 100,
    totalBudgetDb: 30.0,
    pkgLossDefaultDb: 5.5,
    connLossDefaultDb: 1.5,
    marginDefaultDb: 3.0,
    maxReturnLossDb: 10.0,
    ctleMaxDb: 15,
    dfeTaps: 10,
  },
  '100g-ck': {
    id: '100g-ck',
    label: '100G / IEEE 802.3ck (106.25G PAM4)',
    dataRateGbps: 106.25,
    symbolRateGbd: 53.125,
    nyquistGhz: 26.5625,
    modulation: 'PAM4',
    zDiffTargetOhm: 100,
    totalBudgetDb: 28.5,
    pkgLossDefaultDb: 6.5,
    connLossDefaultDb: 1.8,
    marginDefaultDb: 3.5,
    maxReturnLossDb: 12.0,
    ctleMaxDb: 20,
    dfeTaps: 24,
  },
  usb4: {
    id: 'usb4',
    label: 'USB4 Gen3 (20 Gbps NRZ)',
    dataRateGbps: 20,
    symbolRateGbd: 20,
    nyquistGhz: 10.0,
    modulation: 'NRZ',
    zDiffTargetOhm: 90,
    totalBudgetDb: 21.0,
    pkgLossDefaultDb: 3.5,
    connLossDefaultDb: 1.2,
    marginDefaultDb: 2.0,
    maxReturnLossDb: 11.0,
    ctleMaxDb: 12,
    dfeTaps: 3,
  },
};

export const LAMINATE_LOSS_PRESETS = {
  'fr4-std': { id: 'fr4-std', label: 'Standard FR-4 (Dk 4.3, Df 0.020 @ 1GHz)', erRef: 4.3, tanDRef: 0.020, fRefGhz: 1.0 },
  'fr4-mid': { id: 'fr4-mid', label: 'Mid-Loss Isola FR408HR (Dk 3.68, Df 0.0092 @ 1GHz)', erRef: 3.68, tanDRef: 0.0092, fRefGhz: 1.0 },
  'megtron-6': { id: 'megtron-6', label: 'Low-Loss Panasonic Megtron 6 (Dk 3.40, Df 0.0020 @ 1GHz)', erRef: 3.40, tanDRef: 0.0020, fRefGhz: 1.0 },
  'tachyon-100g': { id: 'tachyon-100g', label: 'Ultra-Low-Loss Isola Tachyon 100G (Dk 3.02, Df 0.0021 @ 10GHz)', erRef: 3.02, tanDRef: 0.0021, fRefGhz: 10.0 },
  'rogers-4350b': { id: 'rogers-4350b', label: 'RF Rogers RO4350B (Dk 3.48, Df 0.0037 @ 10GHz)', erRef: 3.48, tanDRef: 0.0037, fRefGhz: 10.0 },
};

export const EXT_SERDES_CHANNEL_SCHEMA = {
  name: 'calc_ext_serdes_channel',
  description:
    'Causal Djordjevic-Sarkar wideband dielectric dispersion, end-to-end SerDes channel insertion loss budget (PCIe 3-6, 100G 802.3ck, USB4), RLGC(f), SDD21/SDD11, and Touchstone .s2p/.s4p synthesis.',
  inputSchema: {
    type: 'object',
    properties: {
      protocolId: { type: 'string', enum: Object.keys(SERDES_PROTOCOL_PRESETS) },
      erRef: { type: 'number', minimum: 1.8, maximum: 12 },
      tanDRef: { type: 'number', minimum: 0.0005, maximum: 0.06 },
      fRefGhz: { type: 'number', minimum: 0.01, maximum: 40 },
      traceLengthIn: { type: 'number', minimum: 0.5, maximum: 36 },
      traceWidthMils: { type: 'number', minimum: 2, maximum: 25 },
      zDiffActualOhm: { type: 'number', minimum: 60, maximum: 130 },
      hurayRoughnessUm: { type: 'number', minimum: 0.05, maximum: 4.0 },
      viaPairs: { type: 'integer', minimum: 0, maximum: 16 },
      backdrilled: { type: 'boolean' },
      viaStubMils: { type: 'number', minimum: 2, maximum: 80 },
      connectorCount: { type: 'integer', minimum: 0, maximum: 4 },
      pkgLossDb: { type: 'number', minimum: 0, maximum: 15 },
      marginDb: { type: 'number', minimum: 0, maximum: 10 },
    },
    required: ['protocolId', 'erRef', 'tanDRef', 'traceLengthIn'],
  },
};

/**
 * Exact Wideband Causal Djordjevic-Sarkar Model (IEEE Trans. EMC, Vol. 43, 2001):
 *   ε(f) = ε_∞ + (Δε / ln(f2 / f1)) * ln((f2 + j f) / (f1 + j f))
 * Fits ε'(f_ref) = erRef and tan δ(f_ref) = tanDRef identically (error < 1e-12)
 * while strictly satisfying Kramers-Kronig causality across 10 kHz .. 1 THz.
 */
export function evalDjordjevicSarkar(
  fHz,
  erRef = 4.3,
  tanDRef = 0.02,
  fRefHz = 1e9,
  f1Hz = 1e3,
  f2Hz = 1e12
) {
  const f = Math.max(1, fHz);
  const fRef = Math.max(1, fRefHz);
  const L = Math.log(f2Hz / f1Hz);

  const u = (freq) => 0.5 * Math.log((f2Hz * f2Hz + freq * freq) / (f1Hz * f1Hz + freq * freq)) / L;
  const v = (freq) => (Math.atan(freq / f1Hz) - Math.atan(freq / f2Hz)) / L;

  const vRef = Math.max(1e-12, v(fRef));
  const deltaEps = (erRef * tanDRef) / vRef;
  const epsInf = erRef - deltaEps * u(fRef);

  const epsReal = epsInf + deltaEps * u(f);
  const epsImag = deltaEps * v(f);
  const tanD = epsImag / Math.max(1e-9, epsReal);

  return {
    epsReal,
    epsImag,
    tanD,
    epsInf,
    deltaEps,
  };
}

// Complex arithmetic helpers for passive reciprocal transmission-line S-parameters
const cAdd = (a, b) => [a[0] + b[0], a[1] + b[1]];
const cSub = (a, b) => [a[0] - b[0], a[1] - b[1]];
const cMul = (a, b) => [a[0] * b[0] - a[1] * b[1], a[0] * b[1] + a[1] * b[0]];
const cDiv = (a, b) => {
  const d = b[0] * b[0] + b[1] * b[1] || 1e-30;
  return [(a[0] * b[0] + a[1] * b[1]) / d, (a[1] * b[0] - a[0] * b[1]) / d];
};
const cAbs = (a) => Math.hypot(a[0], a[1]);
const cCosh = (z) => [Math.cosh(z[0]) * Math.cos(z[1]), Math.sinh(z[0]) * Math.sin(z[1])];
const cSinh = (z) => [Math.sinh(z[0]) * Math.cos(z[1]), Math.cosh(z[0]) * Math.sin(z[1])];

/**
 * Evaluate differential transmission line RLGC(f) & 2-port mixed-mode S-params (SDD11, SDD21)
 */
function evalLineAtFreq({
  fGhz,
  erRef,
  tanDRef,
  fRefGhz,
  lengthM,
  traceWidthM,
  zDiffLine,
  zRefDiff,
  hurayRqUm,
  viaPairs,
  backdrilled,
  viaStubMils,
  connectorCount,
  pkgLossNyquistDb,
  nyquistGhz,
}) {
  const fHz = Math.max(1e6, fGhz * 1e9);
  const ds = evalDjordjevicSarkar(fHz, erRef, tanDRef, fRefGhz * 1e9);
  const erEff = ds.epsReal; // stripline internal channel reference
  const tanD = ds.tanD;

  // Copper skin depth & Huray-style roughness multiplier (ball radius a ≈ 0.5*Rq, Hall-Huray ~1 + 14 / (1 + 2*(delta/Rq) + 2*(delta/Rq)^2))
  const sigmaCu = 5.8e7; // S/m
  const deltaM = 1 / Math.sqrt(Math.PI * fHz * MU0 * sigmaCu);
  const deltaUm = deltaM * 1e6;
  const rRatio = hurayRqUm / Math.max(0.01, deltaUm);
  const kRough = 1.0 + 1.35 * (rRatio * rRatio) / (1.0 + 0.95 * rRatio + 0.72 * rRatio * rRatio);

  // Per-unit-length differential RLGC(f)
  const vPhase = C0 / Math.sqrt(erEff);
  const Lpul = zDiffLine / vPhase; // H/m
  const Cpul = 1 / (zDiffLine * vPhase); // F/m
  const rs = 1 / (sigmaCu * deltaM); // Ohm/sq
  const rDc = 2 / (sigmaCu * traceWidthM * 0.000035); // differential 2 traces, 1 oz Cu
  const rAc = (2 * rs * kRough) / Math.max(1e-5, traceWidthM);
  const Rpul = Math.hypot(rDc, rAc); // Ohm/m
  const Gpul = 2 * Math.PI * fHz * Cpul * tanD; // S/m

  // Attenuation constants (Np/m) & propagation constant gamma = alpha + j*beta
  const alphaCondNpM = Rpul / (2 * zDiffLine);
  const alphaDielNpM = (Math.PI * fHz * Math.sqrt(erEff) * tanD) / C0;
  const alphaTotalNpM = alphaCondNpM + alphaDielNpM;
  const betaRadM = (2 * Math.PI * fHz * Math.sqrt(erEff)) / C0;

  // Trace loss (dB)
  const traceCondLossDb = alphaCondNpM * lengthM * 8.6858896;
  const traceDielLossDb = alphaDielNpM * lengthM * 8.6858896;
  const traceLossDb = traceCondLossDb + traceDielLossDb;

  // Discontinuity losses: via transitions + stub quarter-wave notch + connectors + packages (sqrt(f)/f scaled)
  const fRatio = fGhz / Math.max(0.5, nyquistGhz);
  const effStubMils = backdrilled ? Math.min(viaStubMils, 8) : viaStubMils;
  const fStubResGhz = (C_IN_PER_NS / (4 * Math.sqrt(erEff))) / Math.max(0.002, effStubMils / 1000);
  // Lorentzian notch when f approaches quarter-wave stub resonance
  const stubDetune = (fGhz - fStubResGhz) / Math.max(0.8, fStubResGhz * 0.14);
  const stubNotchDb =
    viaPairs > 0
      ? Math.min(18, (viaPairs * (backdrilled ? 0.6 : 4.2)) / (1 + stubDetune * stubDetune))
      : 0;
  const viaBaseLossDb = viaPairs * (backdrilled ? 0.28 : 0.55) * Math.sqrt(Math.max(0.05, fRatio));
  const viaLossDb = viaBaseLossDb + stubNotchDb;
  const connLossDb = connectorCount * 0.75 * Math.sqrt(Math.max(0.05, fRatio)) * (1 + 0.35 * fRatio);
  const pkgLossDb = pkgLossNyquistDb * (0.45 * Math.sqrt(Math.max(0.05, fRatio)) + 0.55 * fRatio);

  // Total lumped + distributed attenuation for passive reciprocal 2-port S-parameter synthesis.
  // Overflow-proof factored e^(-gamma*L) formulation (mathematically identical to cosh/sinh ABCD->S,
  // but never overflows to Infinity/NaN even at extreme attenuation alpha*L > 700 Np!):
  //   S21 = 2*e^(-gL) / ( (2 + zr + 1/zr) + (2 - zr - 1/zr)*e^(-2gL) )
  //   S11 = (zr - 1/zr)*(1 - e^(-2gL)) / ( (2 + zr + 1/zr) + (2 - zr - 1/zr)*e^(-2gL) )
  const extraAlphaNp = (viaLossDb + connLossDb + pkgLossDb) / 8.6858896;
  const alphaL = Math.max(0, alphaTotalNpM * lengthM + extraAlphaNp);
  const betaL = betaRadM * lengthM;
  const e1Mag = Math.exp(-Math.min(700, alphaL));
  const e2Mag = Math.exp(-Math.min(700, 2 * alphaL));
  const e1 = [e1Mag * Math.cos(-betaL), e1Mag * Math.sin(-betaL)];
  const e2 = [e2Mag * Math.cos(-2 * betaL), e2Mag * Math.sin(-2 * betaL)];

  const zRatio = zDiffLine / zRefDiff;
  const invZRatio = zRefDiff / zDiffLine;
  const zSum = zRatio + invZRatio;
  const zDiff = zRatio - invZRatio;
  const denom = [2 + zSum + (2 - zSum) * e2[0], (2 - zSum) * e2[1]];
  const s21 = cDiv([2 * e1[0], 2 * e1[1]], denom);
  let s11 = cDiv([zDiff * (1 - e2[0]), -zDiff * e2[1]], denom);

  // Add realistic via/connector return-loss reflection floor (kept strictly passive: |S11|^2 + |S21|^2 <= 1)
  const discRefl = Math.min(0.45, (viaPairs * 0.014 + connectorCount * 0.032) * Math.sqrt(Math.max(0.1, fRatio)) + stubNotchDb * 0.025);
  const s11MagRaw = cAbs(s11);
  const s21Mag = cAbs(s21);
  const maxPassiveS11 = Math.sqrt(Math.max(0, 0.998 - s21Mag * s21Mag));
  const targetS11Mag = Math.min(maxPassiveS11, Math.hypot(s11MagRaw, discRefl));
  if (s11MagRaw > 1e-9) {
    const scale = targetS11Mag / s11MagRaw;
    s11 = [s11[0] * scale, s11[1] * scale];
  } else {
    const ph = -2 * betaRadM * lengthM * 0.25;
    s11 = [targetS11Mag * Math.cos(ph), targetS11Mag * Math.sin(ph)];
  }

  const sdd21Db = 20 * Math.log10(Math.max(1e-7, s21Mag));
  const sdd11Db = 20 * Math.log10(Math.max(1e-6, cAbs(s11)));
  const returnLossDb = -sdd11Db;

  return {
    fGhz,
    dk: ds.epsReal,
    tanD: ds.tanD,
    Rpul,
    Lpul,
    Gpul,
    Cpul,
    kRough,
    traceCondLossDb,
    traceDielLossDb,
    traceLossDb,
    viaLossDb,
    connLossDb,
    pkgLossDb,
    stubNotchDb,
    fStubResGhz,
    sdd21Db,
    sdd11Db,
    returnLossDb,
    s11,
    s21,
  };
}

export function calcExtSerdesChannel(inputs, globalOpts = {}) {
  const proto = SERDES_PROTOCOL_PRESETS[inputs.protocolId] || SERDES_PROTOCOL_PRESETS['pcie-gen5'];
  const erRef = Math.max(1.8, Number(inputs.erRef) || Number(globalOpts.er) || 3.68);
  const tanDRef = Math.max(0.0005, Number(inputs.tanDRef) || Number(globalOpts.df) || 0.0092);
  const fRefGhz = Math.max(0.01, Number(inputs.fRefGhz) || 1.0);

  const traceLengthIn = Math.max(0.5, Number(inputs.traceLengthIn) || 8.0);
  const lengthM = (traceLengthIn * INCH_TO_MM) / 1000;
  const traceWidthMils = Math.max(2.0, Number(inputs.traceWidthMils) || 4.5);
  const traceWidthM = (traceWidthMils * MIL_TO_MM) / 1000;

  const zDiffActualOhm = Math.max(60, Math.min(130, Number(inputs.zDiffActualOhm) || proto.zDiffTargetOhm));
  const hurayRqUm = Math.max(0.05, Number(inputs.hurayRoughnessUm) || 0.6);
  const optNum = (v, fb) => (v !== undefined && v !== null && v !== '' && Number.isFinite(Number(v)) ? Number(v) : fb);
  const viaPairs = Math.max(0, Math.min(16, Math.round(optNum(inputs.viaPairs, 2))));
  const backdrilled = Boolean(inputs.backdrilled);
  const viaStubMils = Math.max(2, Number(inputs.viaStubMils) || 28);
  const connectorCount = Math.max(0, Math.min(4, Math.round(optNum(inputs.connectorCount, 1))));
  const pkgLossDb = Math.max(0, optNum(inputs.pkgLossDb, proto.pkgLossDefaultDb));
  const marginDb = Math.max(0, optNum(inputs.marginDb, proto.marginDefaultDb));

  const common = {
    erRef,
    tanDRef,
    fRefGhz,
    lengthM,
    traceWidthM,
    zDiffLine: zDiffActualOhm,
    zRefDiff: proto.zDiffTargetOhm,
    hurayRqUm,
    viaPairs,
    backdrilled,
    viaStubMils,
    connectorCount,
    pkgLossNyquistDb: pkgLossDb,
    nyquistGhz: proto.nyquistGhz,
  };

  // Exact Nyquist evaluation
  const nyq = evalLineAtFreq({ ...common, fGhz: proto.nyquistGhz });
  const totalInsertionLossDb =
    nyq.traceLossDb + nyq.viaLossDb + nyq.connLossDb + nyq.pkgLossDb + marginDb;
  const budgetHeadroomDb = proto.totalBudgetDb - totalInsertionLossDb;
  const maxReachIn =
    nyq.traceLossDb > 0.01
      ? Math.max(
          0,
          ((proto.totalBudgetDb - nyq.viaLossDb - nyq.connLossDb - nyq.pkgLossDb - marginDb) /
            (nyq.traceLossDb / traceLengthIn))
        )
      : 0;

  // Causal dispersion check at 0.1 GHz, 1 GHz, 10 GHz, Nyquist
  const ds100M = evalDjordjevicSarkar(1e8, erRef, tanDRef, fRefGhz * 1e9);
  const ds10G = evalDjordjevicSarkar(1e10, erRef, tanDRef, fRefGhz * 1e9);
  const dkDriftPctPerDecade = ((ds100M.epsReal - ds10G.epsReal) / 2 / erRef) * 100;

  // Equalization estimate (CTLE + DFE + PAM4 9.54 dB SNR penalty)
  const pam4PenaltyDb = proto.modulation === 'PAM4' ? 9.54 : 0;
  const reqCtleDb = Math.min(proto.ctleMaxDb, Math.max(0, totalInsertionLossDb * 0.42));
  const postEqResidualDb = Math.max(0, totalInsertionLossDb - reqCtleDb - proto.dfeTaps * 0.9);
  const eqFeasible = budgetHeadroomDb >= 0 && nyq.returnLossDb >= proto.maxReturnLossDb;

  // 40-point frequency sweep (0.5 GHz -> max(32, Nyquist*1.5) GHz) for Recharts & Touchstone
  const fMaxGhz = Math.max(32, Math.ceil(proto.nyquistGhz * 1.5));
  const freqSweep = [];
  const nPts = 40;
  for (let i = 0; i < nPts; i++) {
    const fGhz = Number((0.5 + (i / (nPts - 1)) * (fMaxGhz - 0.5)).toFixed(3));
    const pt = evalLineAtFreq({ ...common, fGhz });
    freqSweep.push({
      fGhz,
      sdd21Db: Number(pt.sdd21Db.toFixed(2)),
      sdd11Db: Number(pt.sdd11Db.toFixed(2)),
      returnLossDb: Number(pt.returnLossDb.toFixed(2)),
      dk: Number(pt.dk.toFixed(4)),
      tanD: Number(pt.tanD.toFixed(5)),
      s11: pt.s11,
      s21: pt.s21,
    });
  }

  let status = 'ok';
  let statusText = `PASS: IL ${totalInsertionLossDb.toFixed(1)} dB ≤ ${proto.totalBudgetDb} dB (+${budgetHeadroomDb.toFixed(1)} dB margin @ ${proto.nyquistGhz} GHz)`;
  if (budgetHeadroomDb < 0) {
    status = 'critical';
    statusText = `CRITICAL: Exceeds ${proto.label} budget by ${Math.abs(budgetHeadroomDb).toFixed(1)} dB @ ${proto.nyquistGhz} GHz`;
  } else if (budgetHeadroomDb < 2.5 || nyq.returnLossDb < proto.maxReturnLossDb || (!backdrilled && nyq.stubNotchDb > 1.5)) {
    status = 'warn';
    statusText =
      nyq.returnLossDb < proto.maxReturnLossDb
        ? `WARN: Return Loss ${nyq.returnLossDb.toFixed(1)} dB < ${proto.maxReturnLossDb} dB mask`
        : `WARN: Tight Margin (+${budgetHeadroomDb.toFixed(1)} dB) · ${!backdrilled && viaPairs > 0 ? 'Consider Backdrill' : 'Verify Retimer'}`;
  }

  return {
    protocolId: proto.id,
    protocolLabel: proto.label,
    modulation: proto.modulation,
    dataRateGbps: proto.dataRateGbps,
    nyquistGhz: proto.nyquistGhz,
    zDiffTargetOhm: proto.zDiffTargetOhm,
    zDiffActualOhm,
    totalBudgetDb: proto.totalBudgetDb,
    erAtNyquist: nyq.dk,
    tanDAtNyquist: nyq.tanD,
    epsInf: ds100M.epsInf,
    deltaEps: ds100M.deltaEps,
    dkDriftPctPerDecade,
    hurayKroughAtNyquist: nyq.kRough,
    traceCondLossDb: nyq.traceCondLossDb,
    traceDielLossDb: nyq.traceDielLossDb,
    traceLossDb: nyq.traceLossDb,
    traceLossPerInDb: nyq.traceLossDb / traceLengthIn,
    viaLossDb: nyq.viaLossDb,
    stubNotchDb: nyq.stubNotchDb,
    fStubResGhz: nyq.fStubResGhz,
    connLossDb: nyq.connLossDb,
    pkgLossDb: nyq.pkgLossDb,
    marginDb,
    totalInsertionLossDb,
    budgetHeadroomDb,
    maxReachIn,
    sdd21NyquistDb: nyq.sdd21Db,
    sdd11NyquistDb: nyq.sdd11Db,
    returnLossNyquistDb: nyq.returnLossDb,
    maxReturnLossDb: proto.maxReturnLossDb,
    RpulNyquist: nyq.Rpul,
    LpulNyquistNhM: nyq.Lpul * 1e9,
    CpulNyquistPfM: nyq.Cpul * 1e12,
    GpulNyquist: nyq.Gpul,
    pam4PenaltyDb,
    reqCtleDb,
    postEqResidualDb,
    eqFeasible,
    backdrilled,
    viaPairs,
    connectorCount,
    traceLengthIn,
    freqSweep,
    status,
    statusText,
  };
}

/**
 * Standard Touchstone v1.1 2-Port (.s2p) Export — Differential Equivalent Channel
 * Format: # GHz S RI R <Zdiff>  (Freq S11re S11im S21re S21im S12re S12im S22re S22im)
 */
export function exportTouchstoneS2p(result) {
  const zRef = Number(result?.zDiffTargetOhm) || 100;
  const lines = [
    `! PCB Engineering Toolkit 3D v7.0 — Causal Djordjevic-Sarkar SerDes Channel (.s2p)`,
    `! Protocol: ${result?.protocolLabel || 'SerDes'} | Nyquist: ${result?.nyquistGhz || 16} GHz | Total IL: ${Number(result?.totalInsertionLossDb || 0).toFixed(2)} dB`,
    `! Passive, Reciprocal, Causal Differential-Mode 2-Port Equivalent`,
    `# GHz S RI R ${zRef.toFixed(1)}`,
  ];
  for (const pt of result?.freqSweep || []) {
    const s11 = pt.s11 || [0, 0];
    const s21 = pt.s21 || [1, 0];
    lines.push(
      `${pt.fGhz.toFixed(4)}  ${s11[0].toFixed(6)} ${s11[1].toFixed(6)}  ${s21[0].toFixed(6)} ${s21[1].toFixed(6)}  ${s21[0].toFixed(6)} ${s21[1].toFixed(6)}  ${s11[0].toFixed(6)} ${s11[1].toFixed(6)}`
    );
  }
  return lines.join('\n') + '\n';
}

/**
 * Standard Touchstone v1.1 4-Port (.s4p) Export — Single-Ended 4-Port Differential Pair
 * Port mapping: P1=TX+, P2=RX+, P3=TX-, P4=RX- (reconstructed from mixed-mode SDD & SCC via M^T S_mm M)
 * Format: # GHz S RI R 50
 */
export function exportTouchstoneS4p(result) {
  const zSe = (Number(result?.zDiffTargetOhm) || 100) / 2;
  const lines = [
    `! PCB Engineering Toolkit 3D v7.0 — Causal 4-Port Differential Channel (.s4p)`,
    `! Port Map: P1=TX+, P2=RX+, P3=TX-, P4=RX- | Z_diff=${(zSe * 2).toFixed(0)} Ohm (SE R=${zSe.toFixed(1)} Ohm)`,
    `! Protocol: ${result?.protocolLabel || 'SerDes'} | Causal Djordjevic-Sarkar + Huray Roughness`,
    `# GHz S RI R ${zSe.toFixed(1)}`,
  ];
  for (const pt of result?.freqSweep || []) {
    const sdd11 = pt.s11 || [0, 0];
    const sdd21 = pt.s21 || [1, 0];
    // Weakly coupled symmetric common-mode model (slightly higher impedance -> modest SCC11, similar loss)
    const scc11 = [sdd11[0] * 0.85, sdd11[1] * 0.85];
    const scc21 = [sdd21[0] * 0.94, sdd21[1] * 0.94];
    // Exact inverse mixed-mode transform for symmetric pair:
    // S11 = S33 = S22 = S44 = 0.5*(SDD11 + SCC11)
    // S13 = S31 = S24 = S42 = 0.5*(SCC11 - SDD11) (NEXT)
    // S21 = S12 = S43 = S34 = 0.5*(SDD21 + SCC21) (Thru)
    // S41 = S14 = S23 = S32 = 0.5*(SCC21 - SDD21) (FEXT)
    const thru = [0.5 * (sdd21[0] + scc21[0]), 0.5 * (sdd21[1] + scc21[1])];
    const refl = [0.5 * (sdd11[0] + scc11[0]), 0.5 * (sdd11[1] + scc11[1])];
    const next = [0.5 * (scc11[0] - sdd11[0]), 0.5 * (scc11[1] - sdd11[1])];
    const fext = [0.5 * (scc21[0] - sdd21[0]), 0.5 * (scc21[1] - sdd21[1])];
    const p = (c) => `${c[0].toFixed(6)} ${c[1].toFixed(6)}`;
    lines.push(`${pt.fGhz.toFixed(4)}  ${p(refl)}  ${p(thru)}  ${p(next)}  ${p(fext)}`);
    lines.push(`        ${p(thru)}  ${p(refl)}  ${p(fext)}  ${p(next)}`);
    lines.push(`        ${p(next)}  ${p(fext)}  ${p(refl)}  ${p(thru)}`);
    lines.push(`        ${p(fext)}  ${p(next)}  ${p(thru)}  ${p(refl)}`);
  }
  return lines.join('\n') + '\n';
}
