// ============================================================================
// EXT-2: Return Path & Via Stitching Advisor (ext-via-stitching)
// Pure deterministic SI/PI solver:
//   - λ/10 & λ/20 dielectric stitching pitch criterion
//   - Inductive return-path discontinuity & loop reactance X_ret(f)
//   - Via stub quarter-wave resonance f_quarter = v / (4 * L_stub)
//   - Backdrilling & anti-pad clearance advisor
//   - Exportable JSON Schema for LLM-agent function calling
// ============================================================================
import {
  C_LIGHT,
  MIL_TO_M,
  MIL_TO_MM,
  MU0,
  clampPos,
} from '../units.js';

export const EXT_VIA_STITCHING_SCHEMA = {
  name: 'ext_via_stitching',
  version: '1.0.0',
  description:
    'Evaluates high-speed via return-path inductance, λ/10–λ/20 GND stitching via pitch, anti-pad clearance balance, and quarter-wave stub resonance to advise on backdrilling.',
  inputSchema: {
    type: 'object',
    properties: {
      inputMode: { type: 'string', enum: ['Frequency', 'Risetime'], default: 'Frequency' },
      freqGHz: { type: 'number', minimum: 0.01, maximum: 100, default: 5.0 },
      risetimePs: { type: 'number', minimum: 5, maximum: 10000, default: 70 },
      boardThicknessMils: { type: 'number', minimum: 4, maximum: 300, default: 62 },
      viaHoleMils: { type: 'number', minimum: 3, maximum: 60, default: 10 },
      viaPadMils: { type: 'number', minimum: 6, maximum: 100, default: 20 },
      antiPadMils: { type: 'number', minimum: 10, maximum: 160, default: 36 },
      stubLengthMils: { type: 'number', minimum: 0, maximum: 250, default: 38 },
      backdrillEnabled: { type: 'boolean', default: false },
      backdrillResidualMils: { type: 'number', minimum: 0, maximum: 40, default: 8 },
      stitchCount: { type: 'integer', minimum: 0, maximum: 8, default: 4 },
      stitchRadiusMils: { type: 'number', minimum: 12, maximum: 500, default: 45 },
    },
  },
  outputSchema: {
    type: 'object',
    properties: {
      effectiveFreqGHz: { type: 'number' },
      wavelengthMils: { type: 'number' },
      wavelengthMm: { type: 'number' },
      pitchLambda10Mils: { type: 'number' },
      pitchLambda20Mils: { type: 'number' },
      returnInductanceNh: { type: 'number' },
      returnReactanceOhms: { type: 'number' },
      effectiveStubMils: { type: 'number' },
      stubQuarterWaveGHz: { type: ['number', 'null'] },
      rawStubQuarterWaveGHz: { type: ['number', 'null'] },
      backdrillRecommendation: { type: 'string', enum: ['NONE', 'RECOMMENDED', 'REQUIRED'] },
      antiPadStatus: { type: 'string', enum: ['OPTIMAL', 'TIGHT_CAPACITIVE', 'EXCESSIVE_INDUCTIVE'] },
      warnings: { type: 'array' },
      status: { type: 'string', enum: ['ok', 'warn', 'critical'] },
      statusText: { type: 'string' },
    },
  },
};

export function calcExtViaStitching(inputs = {}, globalOpts = {}) {
  const er = clampPos(globalOpts?.er ?? 4.2, 1.05);
  const rawMode = String(inputs.inputMode || 'Frequency').toLowerCase();
  const inputMode = rawMode === 'risetime' ? 'Risetime' : 'Frequency';
  const freqGHzIn = clampPos(inputs.freqGHz ?? 5.0, 0.01);
  const risetimePs = clampPos(inputs.risetimePs ?? inputs.riseTimePs ?? 70, 5);
  const kneeFreqGHz = 350.0 / risetimePs; // f_knee = 0.35 / tr(ns) = 350 / tr(ps) (10-90% standard)
  const effectiveFreqGHz = inputMode === 'Risetime' ? kneeFreqGHz : freqGHzIn;
  const fHz = effectiveFreqGHz * 1e9;

  const boardThicknessMils = clampPos(inputs.boardThicknessMils ?? 62, 6);
  const viaHoleMils = clampPos(inputs.viaHoleMils ?? 10, 3);
  const viaPadMils = Math.max(viaHoleMils + 4, clampPos(inputs.viaPadMils ?? 20, 6));
  const antiPadMils = Math.max(viaPadMils + 2, clampPos(inputs.antiPadMils ?? 36, 10));

  const rawStubMils = Math.min(
    boardThicknessMils,
    Math.max(0, Number(inputs.stubLengthMils ?? 38) || 0)
  );
  const backdrillEnabled = Boolean(inputs.backdrillEnabled);
  const backdrillResidualMils = Math.min(
    rawStubMils,
    Math.max(0, Number(inputs.backdrillResidualMils ?? 8) || 0)
  );
  const effectiveStubMils = backdrillEnabled ? backdrillResidualMils : rawStubMils;
  const activeSignalSpanMils = Math.max(4, boardThicknessMils - rawStubMils);

  const stitchCount = Math.max(0, Math.min(8, Math.round(Number(inputs.stitchCount ?? 4) || 0)));
  const minSafeRadius = Math.max(viaPadMils * 1.15, antiPadMils * 0.65 + viaHoleMils);
  const stitchRadiusMils = Math.max(minSafeRadius * 0.6, clampPos(inputs.stitchRadiusMils ?? 45, 8));

  // Propagation velocity & wavelength inside PCB dielectric
  const vPropMs = C_LIGHT / Math.sqrt(er);
  const lambdaM = vPropMs / fHz;
  const wavelengthMils = lambdaM / MIL_TO_M;
  const wavelengthMm = lambdaM * 1000;

  const pitchLambda10Mils = wavelengthMils / 10.0;
  const pitchLambda20Mils = wavelengthMils / 20.0;
  const pitchLambda10Mm = pitchLambda10Mils * MIL_TO_MM;
  const pitchLambda20Mm = pitchLambda20Mils * MIL_TO_MM;

  // Return-path loop inductance discontinuity (Henry -> nH)
  // Effective distance to return current: if stitchCount === 0, plane-pair spreading forces long return ~450 mils
  const hActiveM = activeSignalSpanMils * MIL_TO_M;
  const dViaM = viaHoleMils * MIL_TO_M;
  const rLoopM = (stitchCount > 0 ? stitchRadiusMils : Math.max(450, pitchLambda10Mils)) * MIL_TO_M;
  const logRatio = Math.log(Math.max(1.35, (2 * rLoopM) / dViaM));
  const lSingleLoopH = (MU0 * hActiveM / (2 * Math.PI)) * logRatio;

  // Anti-pad reference-plane clearance adds localized return detour inductance
  const antiPadClearanceMils = Math.max(1, (antiPadMils - viaPadMils) / 2);
  const lAntiPadH = (MU0 * (antiPadClearanceMils * MIL_TO_M) / (2 * Math.PI)) * 1.4;

  // Multiple symmetric GND stitching vias divide return inductance with mutual-coupling exponent 0.78
  const returnInductanceH =
    (stitchCount > 0 ? lSingleLoopH / (stitchCount ** 0.78) : lSingleLoopH * 1.85) + lAntiPadH;
  const returnInductanceNh = returnInductanceH * 1e9;
  const returnReactanceOhms = 2 * Math.PI * fHz * returnInductanceH;

  // Approximate localized return-path impedance bump ΔZ ≈ ω*L_ret / 2
  const impedanceDiscontinuityOhms = 0.5 * returnReactanceOhms;

  // Quarter-wave stub resonance: f_q = v / (4 * L_stub)
  const calcQuarterGHz = (stubMils) => {
    if (stubMils <= 0.01) return null;
    return vPropMs / (4.0 * (stubMils * MIL_TO_M)) / 1e9;
  };
  const rawStubQuarterWaveGHz = calcQuarterGHz(rawStubMils);
  const stubQuarterWaveGHz = calcQuarterGHz(effectiveStubMils);

  // Backdrill recommendation based on stub resonance proximity to effective operating frequency
  let backdrillRecommendation = 'NONE';
  if (stubQuarterWaveGHz !== null) {
    if (stubQuarterWaveGHz <= effectiveFreqGHz * 1.5) {
      backdrillRecommendation = 'REQUIRED';
    } else if (stubQuarterWaveGHz <= effectiveFreqGHz * 2.5) {
      backdrillRecommendation = 'RECOMMENDED';
    }
  }

  // Anti-pad geometry audit (capacitive coupling vs reference-plane void)
  const recommendedAntiPadMinMils = viaPadMils + 10;
  const recommendedAntiPadMaxMils = viaPadMils * 2.2;
  let antiPadStatus = 'OPTIMAL';
  let antiPadAdvice = `Anti-pad Ø${antiPadMils.toFixed(1)} mils balances via barrel capacitance and return-plane continuity.`;
  if (antiPadClearanceMils < 4.5) {
    antiPadStatus = 'TIGHT_CAPACITIVE';
    antiPadAdvice = `Radial clearance ${antiPadClearanceMils.toFixed(1)} mils is tight — widen anti-pad toward Ø${recommendedAntiPadMinMils.toFixed(0)} mils to avoid capacitive Z0 dip.`;
  } else if (antiPadMils > viaPadMils * 2.6) {
    antiPadStatus = 'EXCESSIVE_INDUCTIVE';
    antiPadAdvice = `Oversized anti-pad Ø${antiPadMils.toFixed(1)} mils creates a wide reference-plane void — shrink below Ø${recommendedAntiPadMaxMils.toFixed(0)} mils.`;
  }

  const backdrillAdvice =
    stubQuarterWaveGHz === null
      ? 'Zero unused stub — full-length signal transition has no quarter-wave stub resonance.'
      : backdrillRecommendation === 'REQUIRED'
      ? `Unused stub (${effectiveStubMils.toFixed(1)} mils) resonates at ${stubQuarterWaveGHz.toFixed(2)} GHz (≤ 1.5× f_op). Enable backdrilling to ≤ 10 mils.`
      : backdrillRecommendation === 'RECOMMENDED'
      ? `Stub resonance at ${stubQuarterWaveGHz.toFixed(2)} GHz (< 2.5× f_op). Backdrilling recommended for high-speed SerDes eye margin.`
      : `Stub resonance at ${stubQuarterWaveGHz.toFixed(2)} GHz is safely above 2.5× operating bandwidth (${effectiveFreqGHz.toFixed(2)} GHz).`;

  // Stitching pitch pass/warn/fail
  const stitchCompliance =
    stitchCount === 0
      ? 'FAIL'
      : stitchRadiusMils <= pitchLambda20Mils
      ? 'OPTIMAL (≤ λ/20)'
      : stitchRadiusMils <= pitchLambda10Mils
      ? 'MARGINAL (≤ λ/10)'
      : 'EXCEEDS λ/10';

  const warnings = [];
  if (stitchCount === 0) {
    warnings.push({
      code: 'NO_RETURN_VIA',
      severity: 'FAIL',
      message: 'No GND stitching vias adjacent to signal transition — severe return-path discontinuity & EMI radiation.',
    });
  } else if (stitchRadiusMils > pitchLambda10Mils) {
    warnings.push({
      code: 'STITCH_PITCH_EXCEEDED',
      severity: 'FAIL',
      message: `Stitching radius ${stitchRadiusMils.toFixed(1)} mils exceeds λ/10 (${pitchLambda10Mils.toFixed(1)} mils) at ${effectiveFreqGHz.toFixed(2)} GHz.`,
    });
  } else if (stitchRadiusMils > pitchLambda20Mils) {
    warnings.push({
      code: 'STITCH_PITCH_MARGINAL',
      severity: 'WARN',
      message: `Stitching radius exceeds strict λ/20 (${pitchLambda20Mils.toFixed(1)} mils); tighten via ring for >10 Gbps links.`,
    });
  }

  if (backdrillRecommendation === 'REQUIRED') {
    warnings.push({
      code: 'BACKDRILL_REQUIRED',
      severity: 'FAIL',
      message: `Stub quarter-wave notch at ${stubQuarterWaveGHz.toFixed(2)} GHz encroaches on ${effectiveFreqGHz.toFixed(2)} GHz signal — enable backdrilling.`,
    });
  } else if (backdrillRecommendation === 'RECOMMENDED') {
    warnings.push({
      code: 'BACKDRILL_RECOMMENDED',
      severity: 'WARN',
      message: `Stub resonance at ${stubQuarterWaveGHz.toFixed(2)} GHz (< 2.5× f_op) — backdrilling recommended for clean eye margin.`,
    });
  }

  if (antiPadStatus === 'TIGHT_CAPACITIVE') {
    warnings.push({
      code: 'ANTIPAD_TOO_SMALL',
      severity: 'WARN',
      message: `Anti-pad radial clearance (${antiPadClearanceMils.toFixed(1)} mils) is tight — excess via capacitance lowers local Z0.`,
    });
  } else if (antiPadStatus === 'EXCESSIVE_INDUCTIVE') {
    warnings.push({
      code: 'ANTIPAD_TOO_LARGE',
      severity: 'WARN',
      message: `Oversized anti-pad (${antiPadMils.toFixed(1)} mils) expands reference-plane void and raises return inductance.`,
    });
  }

  // Controlled-Depth Backdrilling DFM (Altium / IPC-6012F High-Speed Rules):
  const backdrillBitMinMils = viaHoleMils + 8.0;
  const backdrillBitNomMils = viaHoleMils + 10.0;
  const backdrillDepthTolMils = 2.0;
  const backdrillMaxStubMils = 10.0;
  const backdrillPlaneClearanceMils = 10.0;
  const backdrillMinAntipadMils = backdrillBitNomMils + 2.0 * backdrillPlaneClearanceMils;
  const backdrillAntipadOk = antiPadMils >= backdrillMinAntipadMils;
  const backdrillDfm = {
    bitMinMils: backdrillBitMinMils,
    bitNomMils: backdrillBitNomMils,
    depthTolMils: backdrillDepthTolMils,
    targetMaxStubMils: backdrillMaxStubMils,
    minPlaneClearanceMils: backdrillPlaneClearanceMils,
    minAntipadMils: backdrillMinAntipadMils,
    antipadOk: backdrillAntipadOk,
    stubWithin10Mil: effectiveStubMils <= backdrillMaxStubMils,
  };

  if (backdrillEnabled && !backdrillAntipadOk) {
    warnings.push({
      code: 'BACKDRILL_ANTIPAD_TIGHT',
      severity: 'WARN',
      message: `Backdrill bit Ø${backdrillBitNomMils.toFixed(0)} mil (+10 mil oversize) needs antipad ≥ Ø${backdrillMinAntipadMils.toFixed(0)} mil for 10 mil plane clearance (current Ø${antiPadMils.toFixed(0)} mil).`,
    });
  }

  const hasFail = warnings.some((w) => w.severity === 'FAIL');
  const hasWarn = warnings.some((w) => w.severity === 'WARN');
  const status = hasFail ? 'critical' : hasWarn ? 'warn' : 'ok';
  const stubLabel =
    stubQuarterWaveGHz !== null ? `f_stub=${stubQuarterWaveGHz.toFixed(2)} GHz` : 'No Stub';
  const statusText = `L_ret=${returnInductanceNh.toFixed(2)} nH · ${stubLabel} · Backdrill: ${backdrillRecommendation}`;

  return {
    inputMode,
    effectiveFreqGHz,
    kneeFreqGHz,
    er,
    boardThicknessMils,
    viaHoleMils,
    viaPadMils,
    antiPadMils,
    antiPadClearanceMils,
    rawStubMils,
    effectiveStubMils,
    backdrillEnabled,
    backdrillResidualMils,
    activeSignalSpanMils,
    stitchCount,
    stitchRadiusMils,
    vPropMs,
    wavelengthMils,
    wavelengthMm,
    pitchLambda10Mils,
    pitchLambda20Mils,
    pitchLambda10Mm,
    pitchLambda20Mm,
    returnInductanceNh,
    returnReactanceOhms,
    impedanceDiscontinuityOhms,
    rawStubQuarterWaveGHz,
    stubQuarterWaveGHz,
    backdrillRecommendation,
    backdrillAdvice,
    backdrillDfm,
    antiPadStatus,
    antiPadAdvice,
    recommendedAntiPadMinMils,
    recommendedAntiPadMaxMils,
    stitchCompliance,
    warnings,
    status,
    statusText,
  };
}
