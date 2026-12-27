// ============================================================================
// EXT-16: UHDI, mSAP & SAP Ultra-Fine Feature Designer (Wave 3 — Sierra UHDI)
// Standards: IPC-2226A (HDI), IPC-6012F Class 2/3, IPC-2152 (Fine-Line Current),
//            Sierra Circuits UHDI Design Guide (with physics errata corrected):
//            - Exact DC R(T) = rho(T) * L / A_trapezoid (50×10 µm = 0.876 Ω/in @ 20°C)
//            - Consistent capture pad = d_drill + 2 * annular_ring (mSAP 25 µm / Std 50 µm)
//            - Strict spread-glass vs standard-glass classification (1037/1067/1078 vs 2116/3313)
// ============================================================================
import {
  C_LIGHT,
  CU_ALPHA,
  CU_RHO_20,
  IN_TO_M,
  MIL_TO_MM,
  MU0,
  clampPos,
} from '../units.js';
import { hammerstadJensenMicrostrip } from './signalIntegrity.js';

const NP_TO_DB = 8.685889638;
const UM_TO_MIL = 1 / 25.4;

export const UHDI_PROCESS_NODES = {
  subtractive: {
    id: 'subtractive',
    label: 'Subtractive Etch (Tent-and-Etch)',
    shortLabel: 'Subtractive',
    minLineUm: 50,
    minSpaceUm: 50,
    sidewallDeg: 72,
    flashEtchLossPerSideUm: 0,
    seedLayerUm: 0,
    defaultRqUm: 1.10, // RTF / STD ED foil
    minMicroviaDrillUm: 75,
    minCaptureAnnularUm: 50,
    impedanceTolPct: 10,
    costIndex: 1.0,
    notes: 'Conventional tent-and-etch produces trapezoidal sidewalls (~72°), limiting L/S to ≥50 µm and causing +3–8 Ω etch-induced impedance shift on fine traces.',
  },
  msap: {
    id: 'msap',
    label: 'mSAP (Modified Semi-Additive Process)',
    shortLabel: 'mSAP',
    minLineUm: 15,
    minSpaceUm: 15,
    sidewallDeg: 88,
    flashEtchLossPerSideUm: 1.5,
    seedLayerUm: 2.0,
    defaultRqUm: 0.28, // HVLP-2 / electroless smooth interface
    minMicroviaDrillUm: 40,
    minCaptureAnnularUm: 25,
    impedanceTolPct: 5,
    costIndex: 1.65,
    notes: 'Pattern-plated copper over ultra-thin 1.5–3 µm seed layer + differential flash etch delivers near-vertical 88° rectangular traces down to 15–25 µm L/S with ±5% Z0 control.',
  },
  sap: {
    id: 'sap',
    label: 'SAP / IC Substrate (ABF Semi-Additive)',
    shortLabel: 'SAP (ABF)',
    minLineUm: 8,
    minSpaceUm: 8,
    sidewallDeg: 89,
    flashEtchLossPerSideUm: 0.6,
    seedLayerUm: 0.8,
    defaultRqUm: 0.16, // HVLP-3 / ultra-smooth ABF
    minMicroviaDrillUm: 25,
    minCaptureAnnularUm: 15,
    impedanceTolPct: 4,
    costIndex: 2.55,
    notes: 'Electroless 0.5–1 µm seed over glassless ABF build-up film enables 8–15 µm L/S and 25–35 µm UV-laser microvias for AI/GPU package substrates and 0.30 mm pitch CSPs.',
  },
};

export const UHDI_DIELECTRIC_STYLES = {
  abf_gx92: {
    id: 'abf_gx92',
    label: 'ABF Ajinomoto GX-92 (Glassless Build-Up)',
    glassType: 'Glassless (Resin Film)',
    isSpreadGlass: true,
    uvLaserQuality: 'Excellent (Zero Glass Stop)',
    dk: 3.20,
    df: 0.0040,
    typicalThicknessUm: 25,
    skewRisk: 'ZERO',
  },
  rcc_lowloss: {
    id: 'rcc_lowloss',
    label: 'Low-Loss RCC (Resin-Coated Copper)',
    glassType: 'Glassless (RCC)',
    isSpreadGlass: true,
    uvLaserQuality: 'Excellent (Uniform Ablation)',
    dk: 3.35,
    df: 0.0055,
    typicalThicknessUm: 35,
    skewRisk: 'ZERO',
  },
  glass_1037: {
    id: 'glass_1037',
    label: '1037 Spread E-Glass (Ultra-Thin 28 µm)',
    glassType: 'Spread E-Glass',
    isSpreadGlass: true,
    uvLaserQuality: 'Very Good (UV Laser)',
    dk: 3.65,
    df: 0.0045,
    typicalThicknessUm: 30,
    skewRisk: 'LOW',
  },
  glass_1067: {
    id: 'glass_1067',
    label: '1067 Spread E-Glass (70×70 Micro-Window)',
    glassType: 'Spread E-Glass',
    isSpreadGlass: true,
    uvLaserQuality: 'Good (UV Laser)',
    dk: 3.72,
    df: 0.0050,
    typicalThicknessUm: 45,
    skewRisk: 'LOW',
  },
  glass_1078: {
    id: 'glass_1078',
    label: '1078 / NE-1078 Spread Flat-Bundle',
    glassType: 'Spread Flat-Glass',
    isSpreadGlass: true,
    uvLaserQuality: 'Good (UV / Hybrid Laser)',
    dk: 3.55,
    df: 0.0032,
    typicalThicknessUm: 55,
    skewRisk: 'LOW',
  },
  glass_3313: {
    id: 'glass_3313',
    label: '3313 Standard E-Glass (Non-Spread · 100 µm)',
    glassType: 'Standard Woven (NOT Spread)',
    isSpreadGlass: false,
    uvLaserQuality: 'Fair (Glass-Protrusion Risk)',
    dk: 3.95,
    df: 0.0090,
    typicalThicknessUm: 98,
    skewRisk: 'MODERATE',
  },
  glass_2116: {
    id: 'glass_2116',
    label: '2116 Standard E-Glass (Non-Spread · 115 µm)',
    glassType: 'Standard Woven (NOT Spread)',
    isSpreadGlass: false,
    uvLaserQuality: 'Poor for <60 µm UV Microvia',
    dk: 4.10,
    df: 0.0120,
    typicalThicknessUm: 115,
    skewRisk: 'HIGH',
  },
};

export const UHDI_PRESETS = {
  msap_25: {
    id: 'msap_25',
    label: '25/25 µm mSAP · 0.40 mm BGA',
    processNode: 'msap',
    traceWidthUm: 25,
    traceSpaceUm: 25,
    copperThickUm: 15,
    dielectricThickUm: 35,
    dielectricId: 'glass_1037',
    microviaDrillUm: 50,
    capturePadUm: 110,
    bgaPitchMm: 0.40,
    bgaPadMm: 0.21,
    bgaMatrixSize: 20,
    freqGHz: 16,
    traceLengthIn: 4.0,
    currentAmps: 0.25,
    ipcClass: 'Class 3',
  },
  msap_15: {
    id: 'msap_15',
    label: '15/15 µm Ultra-Fine mSAP · 0.35 mm CSP',
    processNode: 'msap',
    traceWidthUm: 15,
    traceSpaceUm: 15,
    copperThickUm: 12,
    dielectricThickUm: 25,
    dielectricId: 'abf_gx92',
    microviaDrillUm: 40,
    capturePadUm: 95,
    bgaPitchMm: 0.35,
    bgaPadMm: 0.18,
    bgaMatrixSize: 24,
    freqGHz: 28,
    traceLengthIn: 3.0,
    currentAmps: 0.15,
    ipcClass: 'Class 3',
  },
  sap_10: {
    id: 'sap_10',
    label: '10/10 µm SAP ABF Substrate · 0.30 mm SoC',
    processNode: 'sap',
    traceWidthUm: 10,
    traceSpaceUm: 10,
    copperThickUm: 10,
    dielectricThickUm: 20,
    dielectricId: 'abf_gx92',
    microviaDrillUm: 30,
    capturePadUm: 65,
    bgaPitchMm: 0.30,
    bgaPadMm: 0.15,
    bgaMatrixSize: 28,
    freqGHz: 32,
    traceLengthIn: 2.0,
    currentAmps: 0.10,
    ipcClass: 'Class 3',
  },
  sub_50: {
    id: 'sub_50',
    label: '50/50 µm Subtractive Baseline · 0.50 mm BGA',
    processNode: 'subtractive',
    traceWidthUm: 50,
    traceSpaceUm: 50,
    copperThickUm: 18,
    dielectricThickUm: 55,
    dielectricId: 'glass_1078',
    microviaDrillUm: 75,
    capturePadUm: 180,
    bgaPitchMm: 0.50,
    bgaPadMm: 0.25,
    bgaMatrixSize: 16,
    freqGHz: 10,
    traceLengthIn: 4.0,
    currentAmps: 0.35,
    ipcClass: 'Class 2',
  },
};

export const EXT_UHDI_MSAP_SCHEMA = {
  name: 'calc_ext_uhdi_msap',
  description:
    'UHDI / mSAP / SAP Ultra-Fine Feature Designer (IPC-2226A, IPC-6012F, Sierra UHDI Guide): trapezoidal vs vertical-wall trace geometry, exact DC/AC skin-effect resistance & insertion loss, Z0/Zdiff etch shift, UV-laser microvia capture pad audit, and fine-pitch BGA escape capacity.',
  inputSchema: {
    type: 'object',
    properties: {
      processNode: { type: 'string', enum: ['subtractive', 'msap', 'sap'], default: 'msap' },
      traceWidthUm: { type: 'number', minimum: 6, maximum: 200, default: 25 },
      traceSpaceUm: { type: 'number', minimum: 6, maximum: 200, default: 25 },
      copperThickUm: { type: 'number', minimum: 5, maximum: 50, default: 15 },
      dielectricThickUm: { type: 'number', minimum: 12, maximum: 200, default: 35 },
      dielectricId: { type: 'string', enum: Object.keys(UHDI_DIELECTRIC_STYLES), default: 'glass_1037' },
      microviaDrillUm: { type: 'number', minimum: 20, maximum: 150, default: 50 },
      capturePadUm: { type: 'number', minimum: 50, maximum: 350, default: 110 },
      bgaPitchMm: { type: 'number', minimum: 0.25, maximum: 1.0, default: 0.40 },
      bgaPadMm: { type: 'number', minimum: 0.12, maximum: 0.55, default: 0.21 },
      bgaMatrixSize: { type: 'integer', minimum: 6, maximum: 48, default: 20 },
      freqGHz: { type: 'number', minimum: 0.5, maximum: 60, default: 16 },
      traceLengthIn: { type: 'number', minimum: 0.2, maximum: 20, default: 4.0 },
      currentAmps: { type: 'number', minimum: 0.01, maximum: 5.0, default: 0.25 },
      ipcClass: { type: 'string', enum: ['Class 2', 'Class 3'], default: 'Class 3' },
    },
  },
};

function evaluateProcessMetrics({
  node,
  traceWidthUm,
  traceSpaceUm,
  copperThickUm,
  dielectricThickUm,
  dk,
  df,
  freqGHz,
  rhoCu,
  bgaPitchMm,
  bgaPadMm,
  bgaMatrixSize,
}) {
  const thetaRad = (node.sidewallDeg * Math.PI) / 180;
  const wallInsetUm = node.sidewallDeg >= 89.8 ? 0 : copperThickUm / Math.tan(thetaRad);

  // For mSAP/SAP: flash etch slightly trims bottom foot by flashEtchLossPerSideUm;
  // For Subtractive: top is narrowed by 2*wallInsetUm relative to nominal base width.
  const wBotUm = Math.max(2.0, traceWidthUm - 2 * node.flashEtchLossPerSideUm);
  const wTopUm = Math.max(1.5, wBotUm - 2 * wallInsetUm);
  const wEffUm = 0.5 * (wBotUm + wTopUm);
  const effSpaceUm = Math.max(2.0, traceSpaceUm + (traceWidthUm - wEffUm));
  const areaUm2 = wEffUm * copperThickUm;
  const areaM2 = areaUm2 * 1e-12;

  // Exact DC resistance per inch & per mm (corrects Sierra UHDI p.51 50×10 µm error: exact = 0.876 Ω/in @ 20°C!)
  const rDcOhmPerM = rhoCu / Math.max(1e-14, areaM2);
  const rDcOhmPerIn = rDcOhmPerM * IN_TO_M;
  const rDcOhmPerMm = rDcOhmPerM * 1e-3;

  // Transmission line Z0 & Zdiff via Hammerstad-Jensen
  const wEffMil = wEffUm * UM_TO_MIL;
  const sEffMil = effSpaceUm * UM_TO_MIL;
  const hMil = dielectricThickUm * UM_TO_MIL;
  const tMil = copperThickUm * UM_TO_MIL;
  const ms = hammerstadJensenMicrostrip(Math.max(0.25, wEffMil), Math.max(0.4, hMil), Math.max(0.15, tMil), dk, freqGHz * 1000);
  const z0Ohm = ms.z0;
  const erEff = ms.erEff;
  const kCouple = Math.min(0.75, 0.48 * Math.exp(-0.96 * (sEffMil / Math.max(0.4, hMil))));
  const zOddOhm = z0Ohm * Math.sqrt((1 - kCouple) / (1 + kCouple));
  const zDiffOhm = 2 * zOddOhm;

  // High-frequency skin depth + Hammerstad-Bekkedahl roughness loss
  const fHz = Math.max(1e6, freqGHz * 1e9);
  const skinDepthUm = Math.sqrt(rhoCu / (Math.PI * fHz * MU0)) * 1e6;
  const rSheet = Math.sqrt(Math.PI * fHz * MU0 * rhoCu);
  const perimM = Math.max(1e-7, (wBotUm + wTopUm + 2 * Math.hypot(copperThickUm, wallInsetUm)) * 1e-6);
  // Signal trace HF resistance + return plane sharing (~1.30x for fine microstrip)
  const rAcSmoothPerM = (rSheet / perimM) * 2.0 * 1.30;
  const rSmoothPerM = Math.sqrt(rDcOhmPerM * rDcOhmPerM + rAcSmoothPerM * rAcSmoothPerM);

  // Hammerstad-Bekkedahl roughness factor (mSAP/SAP has ultra-smooth HVLP/seed interface!)
  const ratioRq = node.defaultRqUm / Math.max(1e-4, skinDepthUm);
  const kRough = 1.0 + (2.0 / Math.PI) * Math.atan(1.4 * ratioRq * ratioRq);
  const rAcRoughPerM = rSmoothPerM * kRough;
  const acDcRatio = rAcRoughPerM / Math.max(1e-9, rDcOhmPerM);

  const alphaCondDbPerM = (rAcRoughPerM / (2 * Math.max(1, z0Ohm))) * NP_TO_DB;
  const alphaCondDbPerIn = alphaCondDbPerM * IN_TO_M;

  const qFill = dk > 1.005 ? (dk * (erEff - 1)) / (erEff * (dk - 1)) : 1.0;
  const alphaDielDbPerM = (((Math.PI * fHz * Math.sqrt(erEff)) / C_LIGHT) * qFill * df) * NP_TO_DB;
  const alphaDielDbPerIn = alphaDielDbPerM * IN_TO_M;
  const alphaTotalDbPerIn = alphaCondDbPerIn + alphaDielDbPerIn;

  // BGA escape routing channel capacity using this process node's design rule (or user rule if larger)
  const ruleW = Math.max(traceWidthUm, node.minLineUm) / 1000; // mm
  const ruleS = Math.max(traceSpaceUm, node.minSpaceUm) / 1000; // mm
  const channelGapMm = Math.max(0, bgaPitchMm - bgaPadMm);
  const tracksPerChannel = Math.max(0, Math.floor((channelGapMm - ruleS) / Math.max(0.005, ruleW + ruleS)));
  const radialRings = Math.ceil(bgaMatrixSize / 2);
  const effSignalRings = Math.max(1, Math.ceil(radialRings * 0.72)); // ~28% PWR/GND balls
  const rowsTop = 1 + Math.min(1, tracksPerChannel);
  const innerRows = Math.max(0, effSignalRings - rowsTop);
  const escapeSignalLayers = 1 + (innerRows > 0 ? Math.ceil(innerRows / Math.max(1, tracksPerChannel + 1)) : 0);

  const feasible = traceWidthUm >= node.minLineUm && traceSpaceUm >= node.minSpaceUm;

  return {
    id: node.id,
    label: node.shortLabel,
    fullLabel: node.label,
    feasible,
    sidewallDeg: node.sidewallDeg,
    wBotUm,
    wTopUm,
    wEffUm,
    areaUm2,
    rDcOhmPerIn,
    rDcOhmPerMm,
    skinDepthUm,
    kRough,
    acDcRatio,
    z0Ohm,
    zDiffOhm,
    erEff,
    alphaCondDbPerIn,
    alphaDielDbPerIn,
    alphaTotalDbPerIn,
    tracksPerChannel,
    escapeSignalLayers,
    impedanceTolPct: node.impedanceTolPct,
    costIndex: node.costIndex,
  };
}

export function calcExtUhdiMsap(inputs = {}, globalOpts = {}) {
  const processNodeId = UHDI_PROCESS_NODES[inputs.processNode] ? inputs.processNode : 'msap';
  const node = UHDI_PROCESS_NODES[processNodeId];
  const diel = UHDI_DIELECTRIC_STYLES[inputs.dielectricId] || UHDI_DIELECTRIC_STYLES.glass_1037;

  const traceWidthUm = clampPos(inputs.traceWidthUm ?? 25, 6);
  const traceSpaceUm = clampPos(inputs.traceSpaceUm ?? 25, 6);
  const copperThickUm = clampPos(inputs.copperThickUm ?? 15, 5);
  const dielectricThickUm = clampPos(inputs.dielectricThickUm ?? diel.typicalThicknessUm, 12);
  const microviaDrillUm = clampPos(inputs.microviaDrillUm ?? 50, 20);
  const capturePadUm = clampPos(inputs.capturePadUm ?? 110, 45);
  const bgaPitchMm = Math.max(0.25, Math.min(1.2, Number(inputs.bgaPitchMm) || 0.40));
  const bgaPadMm = Math.max(0.10, Math.min(bgaPitchMm * 0.80, Number(inputs.bgaPadMm) || 0.21));
  const bgaMatrixSize = Math.max(6, Math.min(48, Math.round(Number(inputs.bgaMatrixSize) || 20)));
  const freqGHz = clampPos(inputs.freqGHz ?? 16, 0.5);
  const traceLengthIn = clampPos(inputs.traceLengthIn ?? 4.0, 0.1);
  const currentAmps = clampPos(inputs.currentAmps ?? 0.25, 0.005);
  const ipcClass = inputs.ipcClass === 'Class 2' ? 'Class 2' : 'Class 3';

  const ambientC = Number(globalOpts?.ambientTempC ?? 22) || 22;
  const riseC = Number(globalOpts?.tempRiseC ?? 20) || 20;
  const operatingTempC = ambientC + riseC;
  const rhoCu = CU_RHO_20 * (1.0 + CU_ALPHA * (operatingTempC - 20.0));
  const rhoCu20 = CU_RHO_20;

  // Evaluate ALL 3 process nodes side by side for engineering comparison
  const shared = {
    traceWidthUm,
    traceSpaceUm,
    copperThickUm,
    dielectricThickUm,
    dk: diel.dk,
    df: diel.df,
    freqGHz,
    rhoCu,
    bgaPitchMm,
    bgaPadMm,
    bgaMatrixSize,
  };
  const compSub = evaluateProcessMetrics({ ...shared, node: UHDI_PROCESS_NODES.subtractive });
  const compMsap = evaluateProcessMetrics({ ...shared, node: UHDI_PROCESS_NODES.msap });
  const compSap = evaluateProcessMetrics({ ...shared, node: UHDI_PROCESS_NODES.sap });
  const comparison = [compSub, compMsap, compSap];

  const active =
    processNodeId === 'subtractive' ? compSub : processNodeId === 'sap' ? compSap : compMsap;

  // Exact 20°C rectangular baseline DC resistance (oracle check: 50 µm × 10 µm = 0.8758 Ω/in!)
  const rectAreaM2 = traceWidthUm * copperThickUm * 1e-12;
  const rectRdc20OhmPerIn = (rhoCu20 / Math.max(1e-14, rectAreaM2)) * IN_TO_M;

  // Impedance shift eliminated by mSAP vs Subtractive trapezoid
  const etchImpedanceShiftOhm = compSub.z0Ohm - compMsap.z0Ohm;
  const totalLossDb = active.alphaTotalDbPerIn * traceLengthIn;
  const subTotalLossDb = compSub.alphaTotalDbPerIn * traceLengthIn;
  const lossSavingDb = subTotalLossDb - totalLossDb;

  // Fine-line thermal current capacity (IPC-2152 external trace: I = 0.048 * dT^0.44 * A_mil2^0.725)
  const areaSqMils = active.areaUm2 * UM_TO_MIL * UM_TO_MIL;
  const ipcMaxCurrentAmps = 0.048 * Math.pow(Math.max(1, riseC), 0.44) * Math.pow(Math.max(0.01, areaSqMils), 0.725);
  const dcVoltageDropMv = currentAmps * active.rDcOhmPerIn * traceLengthIn * 1000;
  const dcPowerLossMw = currentAmps * currentAmps * active.rDcOhmPerIn * traceLengthIn * 1000;

  // UV-Laser Microvia & Capture Pad Audit (IPC-2226A / IPC-6012F — consistent single-source formula)
  const microviaAR = dielectricThickUm / Math.max(1, microviaDrillUm);
  const captureAnnularRingUm = (capturePadUm - microviaDrillUm) / 2;
  const reqCaptureAnnularUm =
    processNodeId === 'sap' ? 15 : processNodeId === 'msap' ? (ipcClass === 'Class 3' ? 25 : 20) : ipcClass === 'Class 3' ? 50 : 35;
  const minRecommendedCapturePadUm = microviaDrillUm + 2 * reqCaptureAnnularUm;
  const channelGapMm = Math.max(0, bgaPitchMm - bgaPadMm);

  // Live Recharts Sweep 1: Frequency (1 -> 40 GHz) Insertion Loss mSAP vs Subtractive
  const freqLossSweep = [];
  for (let f = 1; f <= 40; f += 3) {
    const sPt = evaluateProcessMetrics({ ...shared, freqGHz: f, node: UHDI_PROCESS_NODES.subtractive });
    const mPt = evaluateProcessMetrics({ ...shared, freqGHz: f, node: UHDI_PROCESS_NODES.msap });
    const aPt = evaluateProcessMetrics({ ...shared, freqGHz: f, node: UHDI_PROCESS_NODES.sap });
    freqLossSweep.push({
      freqGHz: f,
      subDbIn: Number(sPt.alphaTotalDbPerIn.toFixed(3)),
      msapDbIn: Number(mPt.alphaTotalDbPerIn.toFixed(3)),
      sapDbIn: Number(aPt.alphaTotalDbPerIn.toFixed(3)),
    });
  }

  // Live Recharts Sweep 2: BGA Pitch (0.25 -> 0.80 mm) Escape Signal Layers (Subtractive vs mSAP vs SAP)
  const pitchSweep = [];
  for (const p of [0.25, 0.30, 0.35, 0.40, 0.50, 0.65, 0.80]) {
    const padEst = Number((p * 0.52).toFixed(3));
    const sP = evaluateProcessMetrics({ ...shared, bgaPitchMm: p, bgaPadMm: padEst, node: UHDI_PROCESS_NODES.subtractive });
    const mP = evaluateProcessMetrics({ ...shared, bgaPitchMm: p, bgaPadMm: padEst, node: UHDI_PROCESS_NODES.msap });
    const aP = evaluateProcessMetrics({ ...shared, bgaPitchMm: p, bgaPadMm: padEst, node: UHDI_PROCESS_NODES.sap });
    pitchSweep.push({
      pitchMm: p,
      subLayers: sP.escapeSignalLayers,
      msapLayers: mP.escapeSignalLayers,
      sapLayers: aP.escapeSignalLayers,
      msapTracks: mP.tracksPerChannel,
    });
  }

  // Engineering DFM / SI Warnings
  const warnings = [];
  if (!active.feasible) {
    warnings.push({
      code: 'LINE_SPACE_BELOW_NODE_FLOOR',
      severity: 'FAIL',
      message: `${traceWidthUm}/${traceSpaceUm} µm is below ${node.shortLabel} capability floor (${node.minLineUm}/${node.minSpaceUm} µm). Upgrade to ${traceWidthUm < 15 ? 'SAP (ABF)' : 'mSAP'}.`,
    });
  }
  if (microviaDrillUm < node.minMicroviaDrillUm) {
    warnings.push({
      code: 'MICROVIA_DRILL_BELOW_CAPABILITY',
      severity: 'FAIL',
      message: `Microvia drill ${microviaDrillUm} µm is below ${node.shortLabel} UV-laser minimum (${node.minMicroviaDrillUm} µm).`,
    });
  }
  if (microviaAR > 1.0) {
    warnings.push({
      code: 'MICROVIA_AR_EXCEEDS_IPC',
      severity: 'FAIL',
      message: `Microvia Aspect Ratio ${microviaAR.toFixed(2)}:1 exceeds IPC-2226A 1.0:1 limit — reduce dielectric or widen UV drill.`,
    });
  } else if (microviaAR > 0.80) {
    warnings.push({
      code: 'MICROVIA_AR_TIGHT',
      severity: 'WARN',
      message: `Microvia AR ${microviaAR.toFixed(2)}:1 exceeds 0.80:1 UHDI sweet spot — verify copper-fill voiding via microsection.`,
    });
  }
  if (captureAnnularRingUm < reqCaptureAnnularUm) {
    warnings.push({
      code: 'CAPTURE_RING_UNDERSIZE',
      severity: 'FAIL',
      message: `Capture annular ring ${captureAnnularRingUm.toFixed(1)} µm < ${reqCaptureAnnularUm} µm minimum (${node.shortLabel} ${ipcClass}). Raise capture pad to ≥ ${minRecommendedCapturePadUm.toFixed(0)} µm.`,
    });
  }
  if (!diel.isSpreadGlass && (traceWidthUm <= 40 || microviaDrillUm <= 60)) {
    warnings.push({
      code: 'NON_SPREAD_GLASS_UHDI',
      severity: 'WARN',
      message: `${diel.label} is standard woven E-glass (NOT spread glass): causes glass-protrusion during <60 µm UV-laser drilling & high FWE skew. Switch to 1037/1067/1078 or ABF.`,
    });
  }
  if (currentAmps > ipcMaxCurrentAmps) {
    warnings.push({
      code: 'FINE_LINE_CURRENT_OVERLOAD',
      severity: 'WARN',
      message: `Applied ${currentAmps.toFixed(2)} A exceeds IPC-2152 fine-line capacity (${ipcMaxCurrentAmps.toFixed(2)} A @ ΔT=${riseC}°C) — widen power stub or double copper.`,
    });
  }
  if (processNodeId === 'subtractive' && Math.abs(etchImpedanceShiftOhm) >= 3.0) {
    warnings.push({
      code: 'SUBTRACTIVE_ETCH_Z0_SHIFT',
      severity: 'WARN',
      message: `Subtractive 72° trapezoid shifts Z0 by +${etchImpedanceShiftOhm.toFixed(1)} Ω vs vertical mSAP — apply pre-etch artwork bias or migrate to mSAP.`,
    });
  }

  const hasFail = warnings.some((w) => w.severity === 'FAIL');
  const hasWarn = warnings.some((w) => w.severity === 'WARN');
  const status = hasFail ? 'critical' : hasWarn ? 'warn' : 'ok';
  const statusText = `${node.shortLabel} ${traceWidthUm}/${traceSpaceUm} µm · Z0=${active.z0Ohm.toFixed(1)} Ω · R_DC=${active.rDcOhmPerIn.toFixed(2)} Ω/in · ${active.tracksPerChannel} trk/ch (${active.escapeSignalLayers}L)`;

  return {
    processNodeId,
    processNode: node,
    dielectric: diel,
    ipcClass,
    traceWidthUm,
    traceSpaceUm,
    copperThickUm,
    dielectricThickUm,
    microviaDrillUm,
    capturePadUm,
    captureAnnularRingUm,
    reqCaptureAnnularUm,
    minRecommendedCapturePadUm,
    microviaAR,
    bgaPitchMm,
    bgaPadMm,
    bgaMatrixSize,
    channelGapMm,
    freqGHz,
    traceLengthIn,
    currentAmps,
    operatingTempC,
    active,
    comparison,
    compSub,
    compMsap,
    compSap,
    rectRdc20OhmPerIn,
    etchImpedanceShiftOhm,
    totalLossDb,
    subTotalLossDb,
    lossSavingDb,
    areaSqMils,
    ipcMaxCurrentAmps,
    dcVoltageDropMv,
    dcPowerLossMw,
    freqLossSweep,
    pitchSweep,
    warnings,
    status,
    statusText,
  };
}
