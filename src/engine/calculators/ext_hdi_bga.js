// ============================================================================
// EXT-8: HDI Microvia Reliability & Fine-Pitch BGA Fanout (v7.0)
// Standards: IPC-2226A (HDI Design), IPC-6012E, IPC-4761 Type VII (VIPPO),
//            IPC-WP-023 (Weak Microvia Interface Reliability White Paper)
// ============================================================================
import { MIL_TO_MM } from '../units.js';

export const BGA_PITCH_PRESETS = {
  '1.0': {
    id: '1.0',
    label: '1.00 mm (Standard BGA)',
    pitchMm: 1.0,
    padDiamMm: 0.45,
    ballDiamMm: 0.60,
    defaultViaDrillMm: 0.20,
    defaultViaPadMm: 0.45,
    defaultTraceMm: 0.10,
    defaultSpaceMm: 0.10,
  },
  '0.8': {
    id: '0.8',
    label: '0.80 mm (Fine-Pitch SoC/FPGA)',
    pitchMm: 0.8,
    padDiamMm: 0.40,
    ballDiamMm: 0.50,
    defaultViaDrillMm: 0.15,
    defaultViaPadMm: 0.35,
    defaultTraceMm: 0.09,
    defaultSpaceMm: 0.09,
  },
  '0.65': {
    id: '0.65',
    label: '0.65 mm (HDI 1+N+1 Class)',
    pitchMm: 0.65,
    padDiamMm: 0.32,
    ballDiamMm: 0.40,
    defaultViaDrillMm: 0.10,
    defaultViaPadMm: 0.25,
    defaultTraceMm: 0.075,
    defaultSpaceMm: 0.075,
  },
  '0.5': {
    id: '0.5',
    label: '0.50 mm (VIPPO 1+N+1 / 2+N+2)',
    pitchMm: 0.5,
    padDiamMm: 0.26,
    ballDiamMm: 0.30,
    defaultViaDrillMm: 0.10,
    defaultViaPadMm: 0.22,
    defaultTraceMm: 0.065,
    defaultSpaceMm: 0.065,
  },
  '0.4': {
    id: '0.4',
    label: '0.40 mm (Ultra-Fine 2+N+2 / ELIC)',
    pitchMm: 0.4,
    padDiamMm: 0.22,
    ballDiamMm: 0.25,
    defaultViaDrillMm: 0.075,
    defaultViaPadMm: 0.18,
    defaultTraceMm: 0.050,
    defaultSpaceMm: 0.050,
  },
  '0.35': {
    id: '0.35',
    label: '0.35 mm (CSP / Any-Layer ELIC)',
    pitchMm: 0.35,
    padDiamMm: 0.19,
    ballDiamMm: 0.22,
    defaultViaDrillMm: 0.065,
    defaultViaPadMm: 0.16,
    defaultTraceMm: 0.045,
    defaultSpaceMm: 0.045,
  },
  '0.30': {
    id: '0.30',
    label: '0.30 mm (mSAP / UHDI Package)',
    pitchMm: 0.30,
    padDiamMm: 0.15,
    ballDiamMm: 0.18,
    defaultViaDrillMm: 0.050,
    defaultViaPadMm: 0.12,
    defaultTraceMm: 0.025,
    defaultSpaceMm: 0.025,
  },
};

// Official IPC-2226A HDI Type I - VI Classifications (Sierra HDI Design Guide)
export const IPC2226_TYPES = {
  'Type I':   { id: 'Type I',   notation: '1+C+1',    lamCycles: 2, summary: 'Single build-up microvia layer on one/both sides + through-hole vias' },
  'Type II':  { id: 'Type II',  notation: '1+N+1',    lamCycles: 2, summary: 'Single microvia layer + buried core vias + through-hole vias' },
  'Type III': { id: 'Type III', notation: '2+N+2 / 3+N+3', lamCycles: 3, summary: '≥2 sequential microvia layers + buried core vias (fine-pitch ≤0.5 mm BGA)' },
  'Type IV':  { id: 'Type IV',  notation: 'Passive+HDI', lamCycles: 3, summary: 'Build-up HDI layers over passive non-electrical structural core' },
  'Type V':   { id: 'Type V',   notation: 'Coreless', lamCycles: 4, summary: 'Coreless build-up using conductive paste or plated microvias' },
  'Type VI':  { id: 'Type VI',  notation: 'ELIC / Any-Layer', lamCycles: 5, summary: 'Every-Layer Interconnect (ELIC): copper-filled microvias on every layer pair' },
};

export const HDI_STRUCTURES = {
  'std-th': { id: 'std-th', label: 'Standard Through-Hole (0+N+0)', tiers: 0, lamCycles: 1, costIndex: 1.0 },
  '1+N+1': { id: '1+N+1', label: 'HDI Type I / II (1+N+1)', tiers: 1, lamCycles: 2, costIndex: 1.35 },
  '2+N+2': { id: '2+N+2', label: 'HDI Type III (2+N+2)', tiers: 2, lamCycles: 3, costIndex: 1.78 },
  '3+N+3': { id: '3+N+3', label: 'HDI Deep Sequential (3+N+3)', tiers: 3, lamCycles: 4, costIndex: 2.30 },
  elic: { id: 'elic', label: 'ELIC / Any-Layer HDI', tiers: 4, lamCycles: 5, costIndex: 3.15 },
};

export const EXT_HDI_BGA_SCHEMA = {
  name: 'calc_ext_hdi_bga',
  description:
    'IPC-2226A / IPC-6012E / IPC-WP-023 HDI Microvia Reliability & Fine-Pitch BGA Fanout analyzer: dogbone vs VIPPO, escape signal layers, aspect ratio, stacked vs staggered reflow fatigue.',
  inputSchema: {
    type: 'object',
    properties: {
      bgaPitchMm: { type: 'number', minimum: 0.30, maximum: 1.50 },
      bgaPadDiamMm: { type: 'number', minimum: 0.12, maximum: 0.80 },
      bgaMatrixSize: { type: 'integer', minimum: 4, maximum: 48 },
      powerGndBallPct: { type: 'number', minimum: 10, maximum: 65 },
      minTraceMm: { type: 'number', minimum: 0.03, maximum: 0.25 },
      minSpaceMm: { type: 'number', minimum: 0.03, maximum: 0.25 },
      microviaDiamMm: { type: 'number', minimum: 0.05, maximum: 0.25 },
      microviaPadMm: { type: 'number', minimum: 0.12, maximum: 0.50 },
      buildupDielMm: { type: 'number', minimum: 0.03, maximum: 0.28 },
      stackedTiers: { type: 'integer', minimum: 1, maximum: 4 },
      viaArrangement: { type: 'string', enum: ['Staggered', 'Stacked'] },
      fillType: { type: 'string', enum: ['Copper-Filled (Cu)', 'Epoxy-Filled (VIPPO)', 'Conformal Plated'] },
      reflowCycles: { type: 'integer', minimum: 1, maximum: 10 },
      laminateCteZppm: { type: 'number', minimum: 25, maximum: 95 },
    },
    required: ['bgaPitchMm', 'bgaPadDiamMm', 'bgaMatrixSize', 'microviaDiamMm', 'buildupDielMm'],
  },
};

export function calcExtHdiBga(inputs, globalOpts = {}) {
  const pitchMm = Math.max(0.30, Number(inputs.bgaPitchMm) || 0.50);
  const padDiamMm = Math.max(0.12, Math.min(pitchMm * 0.85, Number(inputs.bgaPadDiamMm) || 0.26));
  const matrixN = Math.max(4, Math.min(60, Math.round(Number(inputs.bgaMatrixSize) || 16)));
  const pwrGndPct = Math.max(10, Math.min(70, Number(inputs.powerGndBallPct) || 35));

  const traceMm = Math.max(0.03, Number(inputs.minTraceMm) || 0.065);
  const spaceMm = Math.max(0.03, Number(inputs.minSpaceMm) || 0.065);
  const uViaDiamMm = Math.max(0.05, Number(inputs.microviaDiamMm) || 0.10);
  const uViaPadMm = Math.max(uViaDiamMm + 0.06, Number(inputs.microviaPadMm) || 0.22);
  const dielMm = Math.max(0.03, Number(inputs.buildupDielMm) || 0.075);

  const stackedTiers = Math.max(1, Math.min(4, Math.round(Number(inputs.stackedTiers) || 2)));
  const arrangement = inputs.viaArrangement === 'Staggered' ? 'Staggered' : 'Stacked';
  const fillType = inputs.fillType || 'Copper-Filled (Cu)';
  const reflowCycles = Math.max(1, Math.min(12, Math.round(Number(inputs.reflowCycles) || 3)));
  const cteZAboveTg = Math.max(25, Number(inputs.laminateCteZppm) || 55); // ppm/°C typical 45-70 FR4 above Tg
  const tgC = Math.max(125, Number(globalOpts.tg) || 170);

  // 1. Dogbone feasibility check (via placed at diagonal midpoint between 4 BGA pads)
  const diagPitchMm = pitchMm * Math.SQRT2;
  // Minimum diagonal clearance between BGA pad edge and dogbone via pad edge
  const dogboneClearanceMm = (diagPitchMm - padDiamMm - uViaPadMm) / 2;
  const dogboneFeasible = dogboneClearanceMm >= spaceMm && pitchMm >= 0.65;

  // Fanout Strategy Auto-Selection
  let fanoutStrategy = 'VIPPO (IPC-4761 Type VII)';
  if (pitchMm >= 0.80 && dogboneFeasible) {
    fanoutStrategy = 'Dogbone (Standard / Hybrid)';
  } else if (pitchMm >= 0.65 && dogboneFeasible) {
    fanoutStrategy = 'Dogbone or VIPPO Microvia';
  } else if (pitchMm <= 0.40) {
    fanoutStrategy = 'VIPPO Mandatory + Any-Layer / 2+N+2';
  }

  // 2. Routing channel capacity between adjacent pads (or vias on inner layers)
  // On L1: clear channel is pitch - padDiam. On inner VIPPO layers: pitch - uViaPadMm.
  const outerChannelGapMm = Math.max(0, pitchMm - padDiamMm);
  const innerChannelGapMm = Math.max(0, pitchMm - uViaPadMm);
  const tracksPerOuterChannel = Math.max(0, Math.floor((outerChannelGapMm - spaceMm) / (traceMm + spaceMm)));
  const tracksPerInnerChannel = Math.max(0, Math.floor((innerChannelGapMm - spaceMm) / (traceMm + spaceMm)));

  // 3. Escape Signal Layers Calculation for N x N full perimeter-escape matrix
  // Deepest rings to route out = ceil(matrixN / 2).
  // Fraction of signal I/O rings scales with (1 - pwrGndPct/100) since center/interspersed PWR/GND balls drop to planes.
  const totalBalls = matrixN * matrixN;
  const signalBalls = Math.round(totalBalls * (1 - pwrGndPct / 100));
  const radialRings = Math.ceil(matrixN / 2);
  const effectiveSignalRings = Math.max(1, Math.ceil(radialRings * (1 - pwrGndPct / 140)));

  // Top layer escapes row 1 directly + tracksPerOuterChannel from row 2
  const rowsEscapedTop = 1 + Math.min(1, tracksPerOuterChannel);
  const remainingRows = Math.max(0, effectiveSignalRings - rowsEscapedTop);
  // Each inner routing layer escapes at least 1 ring (plus tracksPerInnerChannel extra rings)
  const rowsPerInnerLayer = Math.max(1, tracksPerInnerChannel + 1);
  const innerSignalLayersNeeded = remainingRows > 0 ? Math.ceil(remainingRows / rowsPerInnerLayer) : 0;
  const minSignalLayers = 1 + innerSignalLayersNeeded;
  // Total board layers (adding solid reference planes: approx 1 plane per 1-2 signal layers, rounded to even)
  const recommendedTotalLayers = Math.max(4, Math.ceil((minSignalLayers * 1.65) / 2) * 2);

  // Recommended HDI architecture & IPC-2226A Type I-VI Classification
  let recommendedHdiId = 'std-th';
  let ipc2226TypeId = 'Type I';
  if (pitchMm <= 0.35 || stackedTiers >= 4) {
    recommendedHdiId = 'elic';
    ipc2226TypeId = 'Type VI';
  } else if (pitchMm <= 0.40 || stackedTiers === 3) {
    recommendedHdiId = '3+N+3';
    ipc2226TypeId = 'Type III';
  } else if (pitchMm <= 0.50 || stackedTiers === 2 || minSignalLayers >= 4) {
    recommendedHdiId = '2+N+2';
    ipc2226TypeId = 'Type III';
  } else if (pitchMm <= 0.65 || !dogboneFeasible) {
    recommendedHdiId = '1+N+1';
    ipc2226TypeId = 'Type II';
  }
  const hdiArch = HDI_STRUCTURES[recommendedHdiId];
  const ipc2226Type = IPC2226_TYPES[ipc2226TypeId] || IPC2226_TYPES['Type II'];

  // UV vs CO2 Laser Microvia Ablation Audit (Sierra HDI Design Guide)
  const laserSystem = uViaDiamMm < 0.075 ? 'UV Laser (355 nm Required)' : 'CO₂ or UV-CO₂ Hybrid Laser';

  // Exact HDI NEXT Crosstalk Saturation Length & 3W/5W Spacing Audit
  // Exact physics: L_sat = (t_r * v_p) / 2  (explicitly corrects Sierra HDI Guide p.40 missing /2 erratum!)
  const erHdi = Math.max(2.0, Number(globalOpts.er) || 3.8);
  const vpInPerNs = 11.802852677 / Math.sqrt(erHdi);
  const risetimeNs = Math.max(0.01, (Number(inputs.signalRisetimePs) || 50) / 1000);
  const nextSatLengthIn = (risetimeNs * vpInPerNs) / 2.0;
  const nextSatLengthMm = nextSatLengthIn * 25.4;
  const spacingRatioW = spaceMm / Math.max(0.01, traceMm);
  const spacingRuleVerdict =
    spacingRatioW >= 4.0
      ? '≥4W–5W (Low Crosstalk)'
      : spacingRatioW >= 2.0
      ? '3W Center-to-Center OK'
      : 'Tight (<3W — Keep Parallel Run < L_sat)';
  const crosstalkAudit = {
    risetimePs: Math.round(risetimeNs * 1000),
    vpInPerNs: Number(vpInPerNs.toFixed(2)),
    nextSatLengthIn: Number(nextSatLengthIn.toFixed(3)),
    nextSatLengthMm: Number(nextSatLengthMm.toFixed(1)),
    spacingRatioW: Number(spacingRatioW.toFixed(2)),
    spacingRuleVerdict,
    laserSystem,
  };

  // 4. Microvia Aspect Ratio & IPC-2226A / IPC-T-50M Geometry Check
  const aspectRatio = dielMm / uViaDiamMm;
  const captureAnnularRingMm = (uViaPadMm - uViaDiamMm) / 2;
  const depthExceedsIpc = dielMm > 0.25; // IPC-2226A / IPC-T-50M max microvia depth = 0.25 mm
  const arExceedsLimit = aspectRatio > 1.0;
  const arAboveRecommended = aspectRatio > 0.80;

  // 5. IPC-WP-023 Thermo-Mechanical Reflow Strain & Weak-Interface Reliability Model
  // Lead-free SAC305 peak reflow = 260°C. Copper CTE = 17 ppm/°C.
  const cteCu = 17;
  const cteBelowTg = cteZAboveTg * 0.45;
  const tReflow = 260;
  const deltaBelow = Math.max(0, tgC - 25);
  const deltaAbove = Math.max(0, tReflow - tgC);
  // Cumulative Z-axis differential expansion strain per reflow (%)
  const zStrainPct =
    (((cteBelowTg - cteCu) * deltaBelow + (cteZAboveTg - cteCu) * deltaAbove) * 1e-6) * 100;

  // Stack geometry stress multiplier per IPC-WP-023 findings
  const stackMult =
    arrangement === 'Staggered'
      ? 1.0 + (stackedTiers - 1) * 0.14
      : stackedTiers === 1
      ? 1.0
      : stackedTiers === 2
      ? 1.62
      : stackedTiers === 3
      ? 2.75
      : 3.90;

  const fillMult =
    fillType === 'Copper-Filled (Cu)'
      ? 1.0
      : fillType === 'Epoxy-Filled (VIPPO)'
      ? arrangement === 'Stacked' && stackedTiers >= 2
        ? 1.65
        : 1.15
      : arrangement === 'Stacked' && stackedTiers >= 2
      ? 2.20
      : 1.25;

  const arPenalty = aspectRatio <= 0.75 ? 1.0 : 1.0 + Math.pow(aspectRatio - 0.75, 1.8) * 3.8;
  const cyclePenalty = 1.0 + Math.log2(reflowCycles) * 0.18;

  // Normalized IPC-WP-023 Reliability Risk Score (0 = safest, 100 = high latent open risk)
  const riskScore = Math.min(
    100,
    Math.max(4, zStrainPct * 18.5 * stackMult * fillMult * arPenalty * cyclePenalty)
  );

  let wp023Tier = 'LOW RISK (Qualified)';
  if (riskScore >= 65 || (arrangement === 'Stacked' && stackedTiers >= 3)) {
    wp023Tier = 'HIGH RISK (IPC-WP-023 Weak-Interface Alert)';
  } else if (riskScore >= 38 || arAboveRecommended) {
    wp023Tier = 'MODERATE (Verify IST / Reflow Coupons)';
  }

  // Sweep Aspect Ratio (0.4 -> 1.2) vs Plating Reliability Index for live Recharts chart
  const arReliabilitySweep = [];
  for (let ar = 0.4; ar <= 1.25; ar += 0.05) {
    const pPen = ar <= 0.75 ? 1.0 : 1.0 + Math.pow(ar - 0.75, 1.8) * 3.8;
    const scoreStacked = Math.min(100, zStrainPct * 18.5 * (stackedTiers >= 3 ? 2.75 : 1.62) * fillMult * pPen * cyclePenalty);
    const scoreStaggered = Math.min(100, zStrainPct * 18.5 * (1.0 + (stackedTiers - 1) * 0.14) * fillMult * pPen * cyclePenalty);
    arReliabilitySweep.push({
      ar: Number(ar.toFixed(2)),
      stackedRisk: Number(scoreStacked.toFixed(1)),
      staggeredRisk: Number(scoreStaggered.toFixed(1)),
    });
  }

  // Detailed DFM/Reliability advisory messages
  const warnings = [];
  if (arExceedsLimit) {
    warnings.push(`Microvia Aspect Ratio ${aspectRatio.toFixed(2)}:1 exceeds IPC-2226A 1.0:1 ceiling — plating voids at target pad likely.`);
  } else if (arAboveRecommended) {
    warnings.push(`Aspect Ratio ${aspectRatio.toFixed(2)}:1 is above 0.80:1 fab sweet spot; widen laser drill or reduce build-up dielectric.`);
  }
  if (depthExceedsIpc) {
    warnings.push(`Build-up dielectric ${dielMm.toFixed(3)} mm exceeds IPC-2226A / IPC-T-50M 0.25 mm max microvia depth.`);
  }
  if (arrangement === 'Stacked' && stackedTiers >= 3) {
    warnings.push(
      `IPC-WP-023 CRITICAL: ${stackedTiers}-tier stacked microvias exhibit high weak-interface separation risk during ${reflowCycles}× 260°C reflow. Prefer Staggered or mandate Cu-fill + IST (IPC-TM-650 2.6.27).`
    );
  }
  if (arrangement === 'Stacked' && stackedTiers >= 2 && fillType !== 'Copper-Filled (Cu)') {
    warnings.push('Stacked microvias (≥ 2 tiers) require solid electrolytic Copper Fill (Cu) rather than epoxy or conformal plating.');
  }
  if (captureAnnularRingMm < 0.05) {
    warnings.push(`Microvia capture annular ring ${(captureAnnularRingMm * 1000).toFixed(0)} µm is below 50 µm IPC-6012E Class 2/3 minimum.`);
  }
  if (warnings.length === 0) {
    warnings.push(`HDI stack (${hdiArch.label}, ${arrangement} ${stackedTiers}-tier, AR ${aspectRatio.toFixed(2)}:1) meets IPC-2226A & IPC-WP-023 guidelines.`);
  }

  let status = 'ok';
  let statusText = `PASS: ${fanoutStrategy} · AR ${aspectRatio.toFixed(2)}:1 · ${minSignalLayers} Escape Layers`;
  if (arExceedsLimit || depthExceedsIpc || (arrangement === 'Stacked' && stackedTiers >= 3) || captureAnnularRingMm < 0.04) {
    status = 'critical';
    statusText = `CRITICAL: ${arExceedsLimit ? `AR ${aspectRatio.toFixed(2)}:1 > 1.0` : `${stackedTiers}-Tier Stacked IPC-WP-023 Risk`}`;
  } else if (arAboveRecommended || riskScore >= 38 || (arrangement === 'Stacked' && fillType !== 'Copper-Filled (Cu)')) {
    status = 'warn';
    statusText = `WARN: Risk ${riskScore.toFixed(0)}/100 · AR ${aspectRatio.toFixed(2)}:1 · Verify IST Coupon`;
  }

  return {
    bgaPitchMm: pitchMm,
    bgaPadDiamMm: padDiamMm,
    bgaMatrixSize: matrixN,
    totalBalls,
    signalBalls,
    dogboneFeasible,
    dogboneClearanceMm,
    fanoutStrategy,
    outerChannelGapMm,
    innerChannelGapMm,
    tracksPerOuterChannel,
    tracksPerInnerChannel,
    minSignalLayers,
    recommendedTotalLayers,
    hdiArchitecture: hdiArch.label,
    hdiArchitectureId: hdiArch.id,
    ipc2226Type: ipc2226Type.id,
    ipc2226Notation: ipc2226Type.notation,
    ipc2226Summary: ipc2226Type.summary,
    crosstalkAudit,
    laminationCycles: hdiArch.lamCycles,
    relativeCostIndex: hdiArch.costIndex,
    microviaDiamMm: uViaDiamMm,
    microviaPadMm: uViaPadMm,
    buildupDielMm: dielMm,
    buildupDielMils: dielMm / MIL_TO_MM,
    aspectRatio,
    captureAnnularRingMm,
    captureAnnularRingUm: captureAnnularRingMm * 1000,
    viaArrangement: arrangement,
    stackedTiers,
    fillType,
    reflowCycles,
    zStrainPct,
    riskScore,
    wp023Tier,
    arReliabilitySweep,
    warnings,
    status,
    statusText,
  };
}
