// ============================================================================
// EXT-4: Skin Depth & Roughness Loss (ext-loss-roughness)
// Pure deterministic RF/High-Speed insertion-loss decomposition:
//   - Temperature-adjusted copper resistivity ρ(T) & skin depth δ(f)
//   - Smooth conductor attenuation α_cond,smooth (dB/in & dB/m)
//   - Roughness factor K_rough(f): Hammerstad-Bekkedahl OR Huray Snowball model
//   - Dielectric attenuation α_diel(f) with microstrip filling factor q_fill
//   - α_total = α_cond,smooth * K_rough + α_diel + interactive frequency sweep
//   - Exportable JSON Schema for LLM-agent function calling
// ============================================================================
import {
  C_LIGHT,
  CU_ALPHA,
  CU_RHO_20,
  IN_TO_M,
  MIL_TO_M,
  MU0,
  clampPos,
} from '../units.js';
import { hammerstadJensenMicrostrip } from './signalIntegrity.js';

const NP_TO_DB = 8.685889638;
const OZ_TO_MILS = 1.4;

export const ROUGHNESS_FOIL_PRESETS = {
  STD: { label: 'STD ED Foil', rqUm: 1.8, hurayRadiusUm: 0.75, huraySurfaceRatio: 3.4 },
  RTF: { label: 'RTF Foil', rqUm: 1.1, hurayRadiusUm: 0.55, huraySurfaceRatio: 2.2 },
  VLP: { label: 'VLP Foil', rqUm: 0.65, hurayRadiusUm: 0.35, huraySurfaceRatio: 1.4 },
  HVLP: { label: 'HVLP-1 Foil', rqUm: 0.38, hurayRadiusUm: 0.22, huraySurfaceRatio: 0.85 },
  HVLP2: { label: 'HVLP-2 (56G/112G)', rqUm: 0.26, hurayRadiusUm: 0.16, huraySurfaceRatio: 0.55 },
  HVLP3: { label: 'HVLP-3 (224G / mSAP)', rqUm: 0.16, hurayRadiusUm: 0.10, huraySurfaceRatio: 0.32 },
};

export const EXT_LOSS_ROUGHNESS_SCHEMA = {
  name: 'ext_loss_roughness',
  version: '1.0.0',
  description:
    'Decomposes RF/high-speed PCB trace insertion loss into smooth conductor attenuation, copper surface roughness penalty (Hammerstad-Bekkedahl or Huray Snowball model), and dielectric loss across frequency.',
  inputSchema: {
    type: 'object',
    properties: {
      lineType: { type: 'string', enum: ['Microstrip', 'Stripline'], default: 'Microstrip' },
      freqMinGHz: { type: 'number', minimum: 0.05, maximum: 50, default: 0.5 },
      freqMaxGHz: { type: 'number', minimum: 0.2, maximum: 100, default: 20.0 },
      selectedFreqGHz: { type: 'number', minimum: 0.05, maximum: 100, default: 10.0 },
      widthMils: { type: 'number', minimum: 1, maximum: 200, default: 8.5 },
      heightMils: { type: 'number', minimum: 1, maximum: 120, default: 5.0 },
      cuOz: { type: 'number', minimum: 0.25, maximum: 6, default: 1.0 },
      tanD: { type: 'number', minimum: 0.0002, maximum: 0.1, default: 0.014 },
      roughnessModel: {
        type: 'string',
        enum: ['Hammerstad-Bekkedahl', 'Huray'],
        default: 'Huray',
      },
      rqUm: { type: 'number', minimum: 0.05, maximum: 10, default: 1.1 },
      hurayRadiusUm: { type: 'number', minimum: 0.05, maximum: 5, default: 0.55 },
      huraySurfaceRatio: { type: 'number', minimum: 0, maximum: 12, default: 2.2 },
      lengthInches: { type: 'number', minimum: 0.05, maximum: 100, default: 6.0 },
      tempRefMode: {
        type: 'string',
        enum: ['operating', 'ambient'],
        default: 'operating',
        description: 'Reference copper temperature for skin depth & resistivity: operating (Ta + dT) or ambient (Ta).',
      },
    },
  },
  outputSchema: {
    type: 'object',
    properties: {
      selectedFreqGHz: { type: 'number' },
      skinDepthUm: { type: 'number' },
      kRough: { type: 'number' },
      z0Ohms: { type: 'number' },
      erEff: { type: 'number' },
      alphaCondSmoothDbPerIn: { type: 'number' },
      alphaCondSmoothDbPerM: { type: 'number' },
      alphaCondRoughDbPerIn: { type: 'number' },
      alphaCondRoughDbPerM: { type: 'number' },
      alphaDielDbPerIn: { type: 'number' },
      alphaDielDbPerM: { type: 'number' },
      alphaTotalDbPerIn: { type: 'number' },
      alphaTotalDbPerM: { type: 'number' },
      totalLossDb: { type: 'number' },
      roughnessPenaltyPct: { type: 'number' },
      sweepData: { type: 'array' },
      warnings: { type: 'array' },
      status: { type: 'string', enum: ['ok', 'warn', 'critical'] },
      statusText: { type: 'string' },
    },
  },
};

function evalLossAtFreq({
  freqGHz,
  lineType,
  widthMils,
  heightMils,
  tMils,
  er,
  tanD,
  rhoCu,
  roughnessModel,
  rqUm,
  hurayRadiusUm,
  huraySurfaceRatio,
}) {
  const fGHz = clampPos(freqGHz, 0.001);
  const fHz = fGHz * 1e9;

  // Skin depth δ(f) = sqrt(ρ / (π * f * μ0))
  const deltaM = Math.sqrt(rhoCu / (Math.PI * fHz * MU0));
  const skinDepthUm = deltaM * 1e6;

  // Transmission line Z0 and Er_eff
  let z0Ohms;
  let erEff;
  let qFill;
  if (lineType === 'Stripline') {
    const b = 2 * heightMils + tMils;
    const bw = Math.max(0.2, b - tMils);
    const ratio = widthMils / bw;
    const we = ratio >= 0.35 ? widthMils : widthMils - bw * (0.35 - ratio) ** 2;
    const tb = Math.min(0.85, tMils / b);
    const cf =
      (2.0 / Math.PI) * Math.log(1.0 / (1.0 - tb) + 1.0) -
      (tb / Math.PI) * Math.log(Math.max(1e-6, 1.0 / (1.0 - tb) ** 2 - 1.0));
    z0Ohms = (30.0 * Math.PI) / (Math.sqrt(er) * Math.max(0.05, we / bw + Math.max(0, cf)));
    erEff = er;
    qFill = 1.0;
  } else {
    const ms = hammerstadJensenMicrostrip(widthMils, heightMils, tMils, er, fGHz * 1000);
    z0Ohms = ms.z0;
    erEff = ms.erEff;
    qFill = er > 1.005 ? (er * (erEff - 1)) / (erEff * (er - 1)) : 1.0;
  }

  // Smooth conductor resistance per meter (signal trace + return plane sharing)
  const wM = widthMils * MIL_TO_M;
  const tM = tMils * MIL_TO_M;
  const rDcPerM = rhoCu / Math.max(1e-12, wM * tM);
  const rSheet = Math.sqrt(Math.PI * fHz * MU0 * rhoCu);
  // Signal trace HF resistance (both faces + edges) + return plane (~0.35x trace resistance for microstrip, 0.5x for stripline)
  const retFactor = lineType === 'Stripline' ? 1.45 : 1.32;
  const perimEff = Math.max(1e-6, 2 * wM + 1.5 * tM);
  const rAcPerM = (rSheet / perimEff) * 2.0 * retFactor;
  const rSmoothPerM = Math.sqrt(rDcPerM * rDcPerM + rAcPerM * rAcPerM);

  const alphaCondSmoothNpM = rSmoothPerM / (2.0 * Math.max(1, z0Ohms));
  const alphaCondSmoothDbPerM = alphaCondSmoothNpM * NP_TO_DB;
  const alphaCondSmoothDbPerIn = alphaCondSmoothDbPerM * IN_TO_M;

  // Copper roughness correction factor K_rough(f)
  let kRough = 1.0;
  if (roughnessModel === 'Hammerstad-Bekkedahl') {
    const ratio = rqUm / Math.max(1e-6, skinDepthUm);
    kRough = 1.0 + (2.0 / Math.PI) * Math.atan(1.4 * ratio * ratio);
  } else {
    // Huray (2010) Snowball Model: K = 1 + 1.5 * SR / (1 + δ/a + δ²/(2a²))
    const aUm = clampPos(hurayRadiusUm, 0.02);
    const sr = Math.max(0, huraySurfaceRatio);
    const dOverA = skinDepthUm / aUm;
    kRough = 1.0 + (1.5 * sr) / (1.0 + dOverA + 0.5 * dOverA * dOverA);
  }

  const alphaCondRoughDbPerM = alphaCondSmoothDbPerM * kRough;
  const alphaCondRoughDbPerIn = alphaCondSmoothDbPerIn * kRough;

  // Dielectric loss α_diel = (π * f * sqrt(Er_eff) / c) * q_fill * tanD [Np/m]
  const alphaDielNpM = ((Math.PI * fHz * Math.sqrt(erEff)) / C_LIGHT) * qFill * tanD;
  const alphaDielDbPerM = alphaDielNpM * NP_TO_DB;
  const alphaDielDbPerIn = alphaDielDbPerM * IN_TO_M;

  const alphaTotalDbPerM = alphaCondRoughDbPerM + alphaDielDbPerM;
  const alphaTotalDbPerIn = alphaCondRoughDbPerIn + alphaDielDbPerIn;

  return {
    freqGHz: fGHz,
    skinDepthUm,
    kRough,
    z0Ohms,
    erEff,
    alphaCondSmoothDbPerM,
    alphaCondSmoothDbPerIn,
    alphaCondRoughDbPerM,
    alphaCondRoughDbPerIn,
    alphaDielDbPerM,
    alphaDielDbPerIn,
    alphaTotalDbPerM,
    alphaTotalDbPerIn,
  };
}

export function calcExtLossRoughness(inputs = {}, globalOpts = {}) {
  const lineType = inputs.lineType === 'Stripline' ? 'Stripline' : 'Microstrip';
  const er = clampPos(globalOpts?.er ?? 3.8, 1.05);
  const tanD = Math.min(0.1, clampPos(inputs.tanD ?? globalOpts?.df ?? 0.014, 0.0002));
  const widthMils = clampPos(inputs.widthMils ?? 8.5, 0.5);
  const heightMils = clampPos(inputs.heightMils ?? 5.0, 0.5);
  const cuOz = clampPos(inputs.cuOz ?? 1.0, 0.25);
  const tMils = cuOz * OZ_TO_MILS;
  const lengthInches = clampPos(inputs.lengthInches ?? 6.0, 0.05);
  const lengthMeters = lengthInches * IN_TO_M;

  const roughnessModel =
    inputs.roughnessModel === 'Hammerstad-Bekkedahl' ? 'Hammerstad-Bekkedahl' : 'Huray';
  const rqUm = Math.max(0, Number(inputs.rqUm ?? 1.1) || 0);
  const hurayRadiusUm = clampPos(inputs.hurayRadiusUm ?? 0.55, 0.05);
  const huraySurfaceRatio = Math.max(0, Number(inputs.huraySurfaceRatio ?? 2.2) || 0);

  const freqMinGHz = clampPos(inputs.freqMinGHz ?? 0.5, 0.05);
  const freqMaxGHz = Math.max(freqMinGHz + 0.2, clampPos(inputs.freqMaxGHz ?? 20.0, 0.25));
  const selectedFreqGHz = Math.min(
    freqMaxGHz,
    Math.max(freqMinGHz, clampPos(inputs.selectedFreqGHz ?? 10.0, 0.05))
  );

  // Temperature-adjusted copper resistivity from Global Options
  // 'operating' = Ta + dT (loaded hot trace); 'ambient' = Ta (matches Conductor Properties ambient reference)
  const tempRefMode = inputs.tempRefMode === 'ambient' ? 'ambient' : 'operating';
  const ambientC = Number(globalOpts?.ambientTempC ?? 22) || 22;
  const riseC = Number(globalOpts?.tempRiseC ?? 20) || 20;
  const tempC = tempRefMode === 'ambient' ? ambientC : ambientC + riseC;
  const rhoCu = CU_RHO_20 * (1.0 + CU_ALPHA * (tempC - 20.0));

  const shared = {
    lineType,
    widthMils,
    heightMils,
    tMils,
    er,
    tanD,
    rhoCu,
    roughnessModel,
    rqUm,
    hurayRadiusUm,
    huraySurfaceRatio,
  };

  const atSelected = evalLossAtFreq({ ...shared, freqGHz: selectedFreqGHz });
  const totalLossDb = atSelected.alphaTotalDbPerIn * lengthInches;
  const totalSmoothLossDb = (atSelected.alphaCondSmoothDbPerIn + atSelected.alphaDielDbPerIn) * lengthInches;
  const roughnessAddedDb = totalLossDb - totalSmoothLossDb;
  const roughnessPenaltyPct =
    totalSmoothLossDb > 1e-9 ? (roughnessAddedDb / totalSmoothLossDb) * 100 : 0;

  // Build 24-point frequency sweep for interactive 2D chart
  const steps = 24;
  const sweepData = [];
  for (let i = 0; i <= steps; i++) {
    const f = freqMinGHz + ((freqMaxGHz - freqMinGHz) * i) / steps;
    const pt = evalLossAtFreq({ ...shared, freqGHz: f });
    sweepData.push({
      freqGHz: Number(f.toFixed(2)),
      condSmoothDbIn: Number(pt.alphaCondSmoothDbPerIn.toFixed(4)),
      condRoughDbIn: Number(pt.alphaCondRoughDbPerIn.toFixed(4)),
      dielDbIn: Number(pt.alphaDielDbPerIn.toFixed(4)),
      totalDbIn: Number(pt.alphaTotalDbPerIn.toFixed(4)),
      totalDbM: Number(pt.alphaTotalDbPerM.toFixed(2)),
      kRough: Number(pt.kRough.toFixed(3)),
      skinDepthUm: Number(pt.skinDepthUm.toFixed(3)),
    });
  }

  // Warnings & status
  const warnings = [];
  if (totalLossDb > 12) {
    warnings.push({
      code: 'HIGH_CHANNEL_LOSS',
      severity: 'FAIL',
      message: `Total insertion loss ${totalLossDb.toFixed(2)} dB @ ${selectedFreqGHz.toFixed(1)} GHz exceeds typical 12 dB channel budget without EQ/retimer.`,
    });
  } else if (totalLossDb > 6) {
    warnings.push({
      code: 'MODERATE_CHANNEL_LOSS',
      severity: 'WARN',
      message: `Total insertion loss ${totalLossDb.toFixed(2)} dB @ ${selectedFreqGHz.toFixed(1)} GHz — verify receiver equalization margin.`,
    });
  }

  if (atSelected.kRough >= 1.75) {
    warnings.push({
      code: 'SEVERE_ROUGHNESS_PENALTY',
      severity: 'WARN',
      message: `Copper roughness factor K=${atSelected.kRough.toFixed(2)}× (δ=${atSelected.skinDepthUm.toFixed(2)} µm) — consider VLP/HVLP foil.`,
    });
  }

  if (roughnessModel === 'Hammerstad-Bekkedahl' && selectedFreqGHz > 15 && rqUm > 0.8) {
    warnings.push({
      code: 'HB_HIGH_FREQ_SATURATION',
      severity: 'WARN',
      message: 'Hammerstad-Bekkedahl saturates at 2× above ~15 GHz — switch to Huray Snowball model for mmWave accuracy.',
    });
  }

  const hasFail = warnings.some((w) => w.severity === 'FAIL');
  const hasWarn = warnings.some((w) => w.severity === 'WARN');
  const status = hasFail ? 'critical' : hasWarn ? 'warn' : 'ok';
  const isMetric = globalOpts?.units === 'Metric';
  const statusText = isMetric
    ? `α=${atSelected.alphaTotalDbPerM.toFixed(1)} dB/m · −${totalLossDb.toFixed(2)} dB @ ${selectedFreqGHz.toFixed(2)} GHz`
    : `α=${atSelected.alphaTotalDbPerIn.toFixed(2)} dB/in · −${totalLossDb.toFixed(2)} dB @ ${selectedFreqGHz.toFixed(2)} GHz`;

  return {
    lineType,
    freqMinGHz,
    freqMaxGHz,
    selectedFreqGHz,
    widthMils,
    heightMils,
    cuOz,
    tMils,
    er,
    tanD,
    tempC,
    tempRefMode,
    lengthInches,
    lengthMeters,
    roughnessModel,
    rqUm,
    hurayRadiusUm,
    huraySurfaceRatio,
    ...atSelected,
    totalLossDb,
    totalSmoothLossDb,
    roughnessAddedDb,
    roughnessPenaltyPct,
    sweepData,
    warnings,
    status,
    statusText,
  };
}
