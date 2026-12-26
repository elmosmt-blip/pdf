import {
  C_LIGHT,
  CU_ALPHA,
  CU_DENSITY_G_CM3,
  CU_RHO_20,
  ETA0,
  IN_TO_M,
  IN_TO_MM,
  MIL_TO_M,
  MIL_TO_MM,
  MU0,
  clampPos,
  getBasePlusPlatingMils,
  getPi,
  getTotalCopperMils,
} from '../units.js';

// ----------------------------------------------------------------------------
// Shared Hammerstad & Jensen (1980) + Kirschning & Jansen (1982) Microstrip
// ----------------------------------------------------------------------------
export function hammerstadJensenMicrostrip(W_mils, H_mils, T_mils, Er, f_MHz = 500) {
  const W = clampPos(W_mils, 0.1);
  const H = clampPos(H_mils, 0.1);
  const T = Math.max(0, Number(T_mils) || 0);
  const er = clampPos(Er, 1.0001);
  const f_GHz = Math.max(0, Number(f_MHz) || 0) / 1000;

  const u = W / H;
  let u1 = u;
  let ur = u;

  if (T > 0) {
    const th = T / H;
    const cothVal = 1.0 / Math.tanh(Math.sqrt(6.517 * u));
    const du1 = (th / Math.PI) * Math.log(1.0 + (4.0 * Math.E) / (th * cothVal * cothVal));
    const dur = 0.5 * (1.0 + 1.0 / Math.cosh(Math.sqrt(er - 1.0))) * du1;
    u1 = u + du1;
    ur = u + dur;
  }

  const aFn = (x) =>
    1.0 +
    (1.0 / 49.0) * Math.log((x ** 4 + (x / 52.0) ** 2) / (x ** 4 + 0.432)) +
    (1.0 / 18.7) * Math.log(1.0 + (x / 18.1) ** 3);

  const bFn = (e) => 0.564 * ((e - 0.9) / (e + 3.0)) ** 0.053;

  const erEffZero = (x, e) =>
    (e + 1.0) / 2.0 + ((e - 1.0) / 2.0) * (1.0 + 10.0 / x) ** (-aFn(x) * bFn(e));

  const z0Air = (x) => {
    const fu = 6.0 + (2.0 * Math.PI - 6.0) * Math.exp(-((30.666 / x) ** 0.7528));
    return (ETA0 / (2.0 * Math.PI)) * Math.log(fu / x + Math.sqrt(1.0 + (2.0 / x) ** 2));
  };

  const ee0 = erEffZero(ur, er);
  const eeStatic = T > 0 ? ee0 * (z0Air(u1) / z0Air(ur)) ** 2 : ee0;
  const z0Static = z0Air(ur) / Math.sqrt(eeStatic);

  // Kirschning & Jansen (1982) frequency dispersion model
  let erEffFreq = eeStatic;
  if (f_GHz > 0) {
    const f_n = f_GHz * (H * MIL_TO_MM); // GHz * mm
    const P1 =
      0.27488 +
      (0.6315 + 0.525 / (1.0 + 0.0157 * f_n) ** 20) * ur -
      0.065683 * Math.exp(-8.7513 * ur);
    const P2 = 0.33622 * (1.0 - Math.exp(-0.03442 * er));
    const P3 = 0.0363 * Math.exp(-4.6 * ur) * (1.0 - Math.exp(-((f_n / 38.7) ** 4.97)));
    const P4 = 1.0 + 2.751 * (1.0 - Math.exp(-((er / 15.916) ** 8)));
    const P = P1 * P2 * ((0.1844 + P3 * P4) * f_n) ** 1.5763;
    erEffFreq = er - (er - eeStatic) / (1.0 + P);
  }

  const z0Freq = z0Air(ur) / Math.sqrt(erEffFreq);
  const erEffIpc2141 = 0.475 * er + 0.67;

  return {
    erEffStatic: eeStatic,
    erEff: erEffFreq,
    erEffIpc2141,
    z0Static,
    z0: z0Freq,
    u,
    ur,
  };
}

// ----------------------------------------------------------------------------
// Shared IPC-A-600G / Polar Si9000 Trapezoidal Etch Factor & 3σ Tolerance Engine
// ----------------------------------------------------------------------------
export function applyTrapezoidalEtch(wBottomMils, tMils, etchFactor = 0) {
  const wBot = clampPos(wBottomMils, 0.5);
  const t = Math.max(0, Number(tMils) || 0);
  const ef = Number(etchFactor) || 0;
  if (!Number.isFinite(ef) || ef <= 0 || t <= 0) {
    return {
      etchFactor: 0,
      wBottomMils: wBot,
      wTopMils: wBot,
      wEffMils: wBot,
      etchLossPerSideMils: 0,
    };
  }
  const efClamped = Math.max(0.5, Math.min(50, ef));
  const rawPerSide = t / efClamped;
  const wTop = Math.max(wBot * 0.25, wBot - 2.0 * rawPerSide);
  const actualPerSide = 0.5 * (wBot - wTop);
  const wEff = 0.5 * (wBot + wTop);
  return {
    etchFactor: efClamped,
    wBottomMils: wBot,
    wTopMils: wTop,
    wEffMils: wEff,
    etchLossPerSideMils: actualPerSide,
  };
}

export function computeImpedanceTolerance3Sigma(evalZFn, nominalParams, tolInputs = {}) {
  const clampTol = (v, def, maxV = 30) => {
    const n = Number(v);
    return (Number.isFinite(n) && n > 0 ? Math.min(maxV, Math.max(0.5, n)) : def) / 100;
  };
  const tolW = clampTol(tolInputs.tolWidthPct, 10);
  const tolH = clampTol(tolInputs.tolHeightPct, 10);
  const tolDk = clampTol(tolInputs.tolDkPct, 5, 25);
  const tolT = clampTol(tolInputs.tolCopperPct, 10);
  const hasS = Number.isFinite(nominalParams.S) && nominalParams.S > 0;
  const tolS = hasS ? clampTol(tolInputs.tolSpacingPct, 10) : 0;

  const zNom = Math.max(1, evalZFn(nominalParams));
  const specList = [
    { key: 'W', label: 'Trace Width (W)', tol: tolW },
    { key: 'H', label: 'Dielectric (H)', tol: tolH },
    { key: 'er', label: 'Substrate Dk', tol: tolDk },
    { key: 'T', label: 'Copper (T)', tol: tolT },
  ];
  if (hasS) {
    specList.push({ key: 'S', label: 'Pair Spacing (S)', tol: tolS });
  }

  const wcLow = { ...nominalParams };
  const wcHigh = { ...nominalParams };
  const partials = [];
  let sumSq = 0;

  for (const sp of specList) {
    const baseVal = nominalParams[sp.key];
    const minFloor = sp.key === 'er' ? 1.001 : 0.1;
    const pHi = baseVal * (1 + sp.tol);
    const pLo = Math.max(minFloor, baseVal * (1 - sp.tol));
    const zHi = evalZFn({ ...nominalParams, [sp.key]: pHi });
    const zLo = evalZFn({ ...nominalParams, [sp.key]: pLo });
    const halfSpan = Math.abs(zHi - zLo) * 0.5;
    const sign = zHi >= zLo ? 1 : -1;

    wcHigh[sp.key] = sign > 0 ? pHi : pLo;
    wcLow[sp.key] = sign > 0 ? pLo : pHi;

    sumSq += halfSpan * halfSpan;
    partials.push({
      key: sp.key,
      label: sp.label,
      tolPct: Number((sp.tol * 100).toFixed(1)),
      deltaZOhms: halfSpan,
      sign,
    });
  }

  const deltaZ3Sigma = Math.sqrt(sumSq);
  const z3SigmaMin = Math.max(1, zNom - deltaZ3Sigma);
  const z3SigmaMax = zNom + deltaZ3Sigma;
  const tol3SigmaPct = (deltaZ3Sigma / zNom) * 100;
  const zWcMin = Math.max(1, evalZFn(wcLow));
  const zWcMax = Math.max(zNom, evalZFn(wcHigh));
  const wcPct = (Math.max(Math.abs(zWcMax - zNom), Math.abs(zNom - zWcMin)) / zNom) * 100;

  const sensitivities = partials
    .map((p) => ({
      ...p,
      sharePct: sumSq > 1e-12 ? ((p.deltaZOhms * p.deltaZOhms) / sumSq) * 100 : 0,
    }))
    .sort((a, b) => b.sharePct - a.sharePct);

  let verdict = 'PASS ±5%';
  let verdictTone = 'ok';
  if (tol3SigmaPct > 10.0) {
    verdict = 'FAIL >10%';
    verdictTone = 'critical';
  } else if (tol3SigmaPct > 5.0) {
    verdict = 'PASS ±10%';
    verdictTone = 'warn';
  }

  return {
    zNom,
    deltaZ3Sigma,
    z3SigmaMin,
    z3SigmaMax,
    tol3SigmaPct,
    zWcMin,
    zWcMax,
    wcPct,
    verdict,
    verdictTone,
    sensitivities,
    tolConfig: {
      tolWidthPct: Number((tolW * 100).toFixed(1)),
      tolHeightPct: Number((tolH * 100).toFixed(1)),
      tolDkPct: Number((tolDk * 100).toFixed(1)),
      tolCopperPct: Number((tolT * 100).toFixed(1)),
      ...(hasS ? { tolSpacingPct: Number((tolS * 100).toFixed(1)) } : {}),
    },
  };
}

// Complete elliptic integral ratio K(k) / K'(k) via Hilberg / AGM approximation
function ellipticRatioK(k) {
  const kc = Math.min(Math.max(k, 1e-9), 1 - 1e-9);
  const kp = Math.sqrt(1 - kc * kc);
  if (kc <= Math.SQRT1_2) {
    return Math.PI / Math.log((2 * (1 + Math.sqrt(kp))) / (1 - Math.sqrt(kp)));
  }
  return Math.log((2 * (1 + Math.sqrt(kc))) / (1 - Math.sqrt(kc))) / Math.PI;
}

// Accurate Symmetric Stripline Impedance (Cohn 1955 / Wadell Eq. 3.3.1.1)
export function cohnStriplineZ0(W, H, T, er) {
  const b = 2 * H + T;
  const bw = Math.max(0.2, b - T);
  const ratio = W / bw;
  const we = ratio >= 0.35 ? W : W - bw * (0.35 - ratio) ** 2;
  const tb = Math.min(0.85, T / b);
  const cf =
    (2.0 / Math.PI) * Math.log(1.0 / (1.0 - tb) + 1.0) -
    (tb / Math.PI) * Math.log(Math.max(1e-6, 1.0 / (1.0 - tb) ** 2 - 1.0));
  const denom = Math.max(0.05, we / bw + Math.max(0, cf));
  return (30.0 * Math.PI) / (Math.sqrt(er) * denom);
}

// Shared Edge-Coupled Stripline Coupling Factor (unified across Diff Pairs & EXT-1 Stackup Planner)
export function edgeCoupledStriplineFactor(S, H1, H2, T) {
  const hEff = 0.5 * (H1 + H2);
  const b = H1 + H2 + T;
  return Math.min(
    0.72,
    0.347 * Math.exp(-2.9 * (S / Math.max(1, b))) + 0.14 * Math.exp(-0.85 * (S / Math.max(0.5, hEff)))
  );
}

// ============================================================================
// 1. Bandwidth & Max Conductor Length (IPC-2251 + Frequency Domain)
// ============================================================================
export function calcBandwidth(inputs, globalOpts) {
  const er = clampPos(globalOpts?.er ?? 4.6, 1.0);
  const inputMethod = inputs.inputMethod || 'Signal Risetime';
  const srFactor = clampPos(inputs.srFactor ?? 0.25, 0.05);
  const lambdaDivisor = clampPos(inputs.lambdaDivisor ?? 7, 1);
  const circuit = globalOpts?.passiveCircuit || 'Microstrip';

  let risetimeNs;
  let bandwidthMHz;
  if (inputMethod === 'Frequency') {
    bandwidthMHz = clampPos(inputs.frequencyMHz ?? 350, 0.001);
    risetimeNs = 350.0 / bandwidthMHz;
  } else {
    risetimeNs = clampPos(inputs.risetimeNs ?? 1.0, 0.001);
    bandwidthMHz = 350.0 / risetimeNs;
  }

  // Bulk propagation speed shown in Saturn V8.48: C / sqrt(Er)
  const propagationSpeedMs = C_LIGHT / Math.sqrt(er);

  // Saturn PCB V8.48 exact IPC-2251 Microstrip effective Er: 0.457 * Er + 0.67
  // (yields exact 1.77221 Inches at Er=4.6, tr=1ns, 0.25Sr)
  const erEff = circuit === 'Stripline' ? er : 0.457 * er + 0.67;
  const effectiveSpeedMs = C_LIGHT / Math.sqrt(erEff);

  const maxLengthIpcMeters = effectiveSpeedMs * (risetimeNs * 1e-9) * srFactor;
  const maxLengthIpcInches = maxLengthIpcMeters / IN_TO_M;
  const maxLengthIpcMm = maxLengthIpcInches * IN_TO_MM;

  const fullWavelengthAirMeters = C_LIGHT / (bandwidthMHz * 1e6);
  const fullWavelengthAirInches = fullWavelengthAirMeters / IN_TO_M;
  const fullWavelengthAirMm = fullWavelengthAirInches * IN_TO_MM;

  const maxLengthFreqInches = fullWavelengthAirInches / lambdaDivisor;
  const maxLengthFreqMm = maxLengthFreqInches * IN_TO_MM;

  const tpdPsPerIn = (IN_TO_M / effectiveSpeedMs) * 1e12;
  const wavelengthInBoardInches = fullWavelengthAirInches / Math.sqrt(erEff);

  let status = 'ok';
  let statusText = 'Lumped / Safe Margin';
  if (bandwidthMHz >= 1000 || maxLengthIpcInches < 0.75) {
    status = 'critical';
    statusText = 'Transmission Line Controlled Z0 Required';
  } else if (bandwidthMHz >= 300 || maxLengthIpcInches < 2.0) {
    status = 'warn';
    statusText = 'Watch Critical Stub / Trace Length';
  }

  return {
    inputMethod,
    risetimeNs,
    bandwidthMHz,
    propagationSpeedMs,
    effectiveSpeedMs,
    erEff,
    srFactor,
    lambdaDivisor,
    maxLengthIpcInches,
    maxLengthIpcMm,
    fullWavelengthAirInches,
    fullWavelengthAirMm,
    maxLengthFreqInches,
    maxLengthFreqMm,
    wavelengthInBoardInches,
    tpdPsPerIn,
    circuit,
    status,
    statusText,
  };
}

// ============================================================================
// 2. Conductor Impedance (Microstrip / Embedded / Stripline / Asym / CPW)
// ============================================================================
export function calcConductorImpedance(inputs, globalOpts) {
  const er = clampPos(globalOpts?.er ?? 4.6, 1.01);
  const topology = inputs.topology || 'Microstrip';
  const W_raw = clampPos(inputs.widthMils ?? 17, 0.5);
  const H = clampPos(inputs.heightMils ?? 10, 0.5);
  const H2 = clampPos(inputs.height2Mils ?? 10, 0.5);
  const G = clampPos(inputs.gapMils ?? 8, 0.5);
  const T = clampPos(inputs.copperOverrideMils ?? getTotalCopperMils(globalOpts), 0.1);
  const freqMHz = clampPos(inputs.freqMHz ?? 500, 1);
  const targetZ0 = clampPos(inputs.targetZ0 ?? 50, 5);
  const etchFactorInput = Number(inputs.etchFactor ?? 0);

  const evalSingleZ = ({ W: wIn, H: hIn, er: dkIn, T: tIn, ef: efIn }) => {
    const etch = applyTrapezoidalEtch(wIn, tIn, efIn);
    const wEff = etch.wEffMils;
    const h2Ratio = H2 / Math.max(0.5, H);
    const h2Scaled = Math.max(0, hIn * h2Ratio);
    let zVal = 50;
    let zIpc = 50;
    let eEff = dkIn;

    if (topology === 'Microstrip') {
      const hj = hammerstadJensenMicrostrip(wEff, hIn, tIn, dkIn, freqMHz);
      zVal = hj.z0;
      eEff = hj.erEff;
      zIpc = (87.0 / Math.sqrt(dkIn + 1.41)) * Math.log((5.98 * hIn) / (0.8 * wEff + tIn));
    } else if (topology === 'Embedded Microstrip') {
      const hj = hammerstadJensenMicrostrip(wEff, hIn, tIn, dkIn, freqMHz);
      const hCover = Math.max(0, Number(inputs.height2Mils ?? 10) || 0) * (hIn / H);
      const decay = Math.exp((-2.0 * hCover) / hIn);
      eEff = hj.erEff * decay + dkIn * (1.0 - decay);
      zVal = hj.z0 * Math.sqrt(hj.erEff / eEff);
      zIpc = (60.0 / Math.sqrt(eEff)) * Math.log((5.98 * hIn) / (0.8 * wEff + tIn));
    } else if (topology === 'Stripline') {
      eEff = dkIn;
      zVal = cohnStriplineZ0(wEff, hIn, tIn, dkIn);
      zIpc = (60.0 / Math.sqrt(dkIn)) * Math.log((1.9 * (2 * hIn + tIn)) / (0.8 * wEff + tIn));
    } else if (topology === 'Asymmetric Stripline') {
      eEff = dkIn;
      const z1 = cohnStriplineZ0(wEff, hIn, tIn, dkIn);
      const z2 = cohnStriplineZ0(wEff, Math.max(0.5, h2Scaled), tIn, dkIn);
      zVal = (2.0 * z1 * z2) / (z1 + z2);
      zIpc = zVal;
    } else {
      // Coplanar Waveguide with Ground (CBCPW — Ghione & Naldi elliptic model + sidewall copper capacitance)
      const gEff = G + etch.etchLossPerSideMils;
      const k0 = wEff / (wEff + 2 * gEff);
      const k1 =
        Math.tanh((Math.PI * wEff) / (4 * hIn)) /
        Math.tanh((Math.PI * (wEff + 2 * gEff)) / (4 * hIn));
      const r0 = ellipticRatioK(k0);
      const r1 = ellipticRatioK(k1);
      const tWall = tIn / Math.max(gEff, 0.25);
      eEff = (r0 + dkIn * r1 + tWall) / (r0 + r1 + tWall);
      zVal = (60.0 * Math.PI) / (Math.sqrt(eEff) * (r0 + r1 + tWall));
      zIpc = zVal;
    }

    return { z0: Math.max(1, zVal), z0Ipc2141: Math.max(1, zIpc), erEff: eEff, etch };
  };

  const nomEval = evalSingleZ({ W: W_raw, H, er, T, ef: etchFactorInput });
  const rectEval =
    etchFactorInput > 0 ? evalSingleZ({ W: W_raw, H, er, T, ef: 0 }) : nomEval;
  const z0 = nomEval.z0;
  const z0Ipc2141 = nomEval.z0Ipc2141;
  const erEff = nomEval.erEff;

  const etchInfo = {
    ...nomEval.etch,
    z0NoEtch: rectEval.z0,
    deltaZEtchOhms: z0 - rectEval.z0,
  };

  const tolerance3Sigma = computeImpedanceTolerance3Sigma(
    (p) => evalSingleZ({ W: p.W, H: p.H, er: p.er, T: p.T, ef: etchFactorInput }).z0,
    { W: W_raw, H, er, T },
    inputs
  );

  const vpMs = C_LIGHT / Math.sqrt(erEff);
  const tpdPsPerIn = (IN_TO_M / vpMs) * 1e12;
  const tpdPsPerMm = tpdPsPerIn / IN_TO_MM;
  // Z0 = sqrt(L/C), tpd = sqrt(L*C) => L = Z0*tpd, C = tpd/Z0
  const lNhPerIn = (z0 * tpdPsPerIn) / 1000.0;
  const cPfPerIn = tpdPsPerIn / z0;
  const lNhPerMm = lNhPerIn / IN_TO_MM;
  const cPfPerMm = cPfPerIn / IN_TO_MM;

  const mismatchPct = ((z0 - targetZ0) / targetZ0) * 100;
  const absMis = Math.abs(mismatchPct);
  let status = 'ok';
  let statusText = `Matched within ${absMis.toFixed(1)}% of ${targetZ0}Ω`;
  if (absMis > 12) {
    status = 'critical';
    statusText = `Impedance Mismatch (${mismatchPct > 0 ? '+' : ''}${mismatchPct.toFixed(1)}%)`;
  } else if (absMis > 5) {
    status = 'warn';
    statusText = `Marginal Z0 Deviation (${mismatchPct > 0 ? '+' : ''}${mismatchPct.toFixed(1)}%)`;
  }

  return {
    topology,
    z0,
    z0Ipc2141,
    erEff,
    vpMs,
    tpdPsPerIn,
    tpdPsPerMm,
    cPfPerIn,
    lNhPerIn,
    cPfPerMm,
    lNhPerMm,
    copperThicknessMils: T,
    targetZ0,
    mismatchPct,
    etchInfo,
    tolerance3Sigma,
    status,
    statusText,
  };
}

// ============================================================================
// 3. Conductor Properties (IPC-2152 / Skin Depth / DC & AC Resistance / L / C)
// ============================================================================
export function calcConductorProperties(inputs, globalOpts) {
  const W = clampPos(inputs.widthMils ?? 10, 0.5);
  const L_in = clampPos(inputs.lengthInches ?? 1.0, 0.01);
  const I_amps = clampPos(inputs.currentAmps ?? 1.0, 0.001);
  const freqMHz = clampPos(inputs.freqMHz ?? 100, 0.0001);
  const etchFactor = Number(inputs.etchFactor ?? 2.0);
  const isInternal = globalOpts?.conductorLayer === 'Internal Layer';
  const dT = clampPos(globalOpts?.tempRiseC ?? 20, 0.5);
  const Ta = Number(globalOpts?.ambientTempC ?? 22);
  const Tg = Number(globalOpts?.tg ?? 130);
  const er = clampPos(globalOpts?.er ?? 4.6, 1.0);

  const T = getTotalCopperMils(globalOpts);
  const areaSqMils =
    etchFactor > 0 ? Math.max(0.1, W * T - (T * T) / etchFactor) : W * T;
  const areaMm2 = areaSqMils * MIL_TO_MM * MIL_TO_MM;
  const areaM2 = areaSqMils * MIL_TO_M * MIL_TO_M;
  const L_m = L_in * IN_TO_M;

  // IPC-2152 (2009) Brooks & Adam Universal Chart + Board/Plane Thermal Modifiers
  // Replaces legacy IPC-2221 external/internal split (IPC-2152 proves internal FR-4 traces cool >= external in still air)
  const kUniversal = 0.0454;
  const expTemp = 0.5453;
  const expArea = 0.6533;
  const layerMod = isInternal ? 1.06 : 1.0;
  const planeMod = globalOpts?.planeThicknessId === '2oz' ? 1.34 : 1.18;
  const kEff = kUniversal * layerMod * planeMod;
  const maxCurrentAmps = kEff * dT ** expTemp * areaSqMils ** expArea;

  // Solved actual temperature rise for the user's input current
  const actualTempRiseC = (I_amps / (kEff * areaSqMils ** expArea)) ** (1 / expTemp);
  const conductorTempC = Ta + actualTempRiseC;

  // Self-consistent copper resistivity evaluated at the ACTUAL solved trace temperature
  const evalTempC = Math.min(350, Math.max(-40, conductorTempC));
  const rhoT = CU_RHO_20 * (1 + CU_ALPHA * (evalTempC - 20));
  const rDcOhms = (rhoT * L_m) / areaM2;

  // Skin depth delta = sqrt(rho / (pi * f * mu0))
  const fHz = freqMHz * 1e6;
  const skinDepthM = Math.sqrt(rhoT / (Math.PI * fHz * MU0));
  const skinDepthUm = skinDepthM * 1e6;
  const skinDepthMils = skinDepthM / MIL_TO_M;

  // AC Resistance with smooth DC-to-HF skin-effect asymptote across rectangular perimeter
  const T_m = T * MIL_TO_M;
  const W_m = W * MIL_TO_M;
  const perimM = 2 * (W_m + T_m);
  const rHfOhms = (rhoT * L_m) / Math.max(perimM * skinDepthM, 1e-18);
  const rAcOhms = Math.hypot(rDcOhms, rHfOhms);
  const acDcRatio = rAcOhms / rDcOhms;

  const voltageDropV = I_amps * rDcOhms;
  const voltageDropMv = voltageDropV * 1000;
  const voltageDropAcMv = I_amps * rAcOhms * 1000;
  const powerLossW = I_amps * I_amps * rDcOhms;
  const powerLossAcW = I_amps * I_amps * rAcOhms;
  const currentDensityAMil2 = I_amps / areaSqMils;

  // Straight rectangular conductor partial self-inductance (Grover / Rosa)
  const L_cm = L_in * 2.54;
  const W_cm = W * 0.00254;
  const T_cm = T * 0.00254;
  const indNh =
    2.0 * L_cm * (Math.log((2 * L_cm) / Math.max(W_cm + T_cm, 1e-5)) + 0.5 + (0.2235 * (W_cm + T_cm)) / L_cm);
  const indNhPerIn = indNh / L_in;

  // Reference capacitance estimate (H = 10 mils nominal: Cohn stripline for internal, Hammerstad-Jensen microstrip for external)
  let capPfPerIn;
  if (isInternal) {
    const z0Strip = cohnStriplineZ0(W, 10, T, er);
    const tpdStrip = (IN_TO_M / (C_LIGHT / Math.sqrt(er))) * 1e12;
    capPfPerIn = tpdStrip / Math.max(1, z0Strip);
  } else {
    const hj = hammerstadJensenMicrostrip(W, 10, T, er, freqMHz);
    const tpdMicro = (IN_TO_M / (C_LIGHT / Math.sqrt(hj.erEff))) * 1e12;
    capPfPerIn = tpdMicro / Math.max(1, hj.z0);
  }
  const capTotalPf = capPfPerIn * L_in;

  // Copper mass (mg)
  const volumeCm3 = areaM2 * 1e4 * (L_m * 100);
  const copperMassMg = volumeCm3 * CU_DENSITY_G_CM3 * 1000;

  let status = 'ok';
  let statusText = `IPC-2152 Safe (${conductorTempC.toFixed(1)}°C, I ≤ I_max)`;
  if (conductorTempC >= Tg * 0.9 || actualTempRiseC > 50) {
    status = 'critical';
    statusText = `Thermal Overload (${conductorTempC.toFixed(1)}°C near Tg ${Tg}°C)`;
  } else if (I_amps > maxCurrentAmps) {
    status = 'warn';
    statusText = `Exceeds ΔT=${dT}°C Limit (I_max=${maxCurrentAmps.toFixed(2)}A)`;
  }

  return {
    areaSqMils,
    areaMm2,
    copperThicknessMils: T,
    rDcOhms,
    rAcOhms,
    acDcRatio,
    skinDepthUm,
    skinDepthMils,
    voltageDropV,
    voltageDropMv,
    voltageDropAcMv,
    powerLossW,
    powerLossAcW,
    maxCurrentAmps,
    actualTempRiseC,
    conductorTempC,
    currentDensityAMil2,
    indNh,
    indNhPerIn,
    capTotalPf,
    capPfPerIn,
    copperMassMg,
    ipc2152Model: true,
    status,
    statusText,
  };
}

// ============================================================================
// 4. Differential Pairs / XTALK (Zdiff, Zodd, Zeven, NEXT, FEXT)
// ============================================================================
export function calcDifferentialPairs(inputs, globalOpts) {
  const er = clampPos(globalOpts?.er ?? 4.6, 1.01);
  const topology = inputs.topology || 'Edge-Coupled Microstrip';
  const W_raw = clampPos(inputs.widthMils ?? 7, 0.5);
  const S_raw = clampPos(inputs.spacingMils ?? 7, 0.5);
  const H = clampPos(inputs.heightMils ?? 5, 0.5);
  const T = clampPos(getTotalCopperMils(globalOpts), 0.1);
  const coupledLenIn = clampPos(inputs.coupledLengthIn ?? 2.0, 0.05);
  const risetimeNs = clampPos(inputs.risetimeNs ?? 0.5, 0.01);
  const vAggressor = clampPos(inputs.aggressorVoltage ?? 3.3, 0.1);
  const targetZdiff = clampPos(inputs.targetZdiff ?? 100, 10);
  const etchFactorInput = Number(inputs.etchFactor ?? 0);

  const evalDiff = ({ W: wIn, S: sIn, H: hIn, er: dkIn, T: tIn, ef: efIn }) => {
    const etch = applyTrapezoidalEtch(wIn, tIn, efIn);
    const wEff = etch.wEffMils;
    const isBroadside = topology === 'Broadside Stripline';
    // For edge-coupled pairs, narrowing trace top widens average gap by 1 * etchLossPerSide on each facing edge
    const sEff = isBroadside ? sIn : sIn + 2.0 * (0.5 * etch.etchLossPerSideMils);

    let z0Val = 55;
    let eEff = dkIn;
    let cFactor = 0.1;
    let isHomogeneous = false;

    if (topology === 'Edge-Coupled Stripline') {
      isHomogeneous = true;
      eEff = dkIn;
      z0Val = cohnStriplineZ0(wEff, hIn, tIn, dkIn);
      cFactor = edgeCoupledStriplineFactor(sEff, hIn, hIn, tIn);
    } else if (topology === 'Broadside Stripline') {
      isHomogeneous = true;
      eEff = dkIn;
      const z1 = cohnStriplineZ0(wEff, hIn, tIn, dkIn);
      const z2 = cohnStriplineZ0(wEff, hIn + sEff + tIn, tIn, dkIn);
      z0Val = (2.0 * z1 * z2) / (z1 + z2);
      cFactor = Math.min(0.78, 0.72 * Math.exp(-0.85 * (sEff / Math.max(0.5, hIn))) * (wEff / (wEff + 0.5 * sEff)));
    } else if (topology === 'Coplanar Differential') {
      const hj = hammerstadJensenMicrostrip(wEff, hIn, tIn, dkIn, 1000);
      z0Val = hj.z0 * 0.92;
      eEff = hj.erEff;
      cFactor = Math.min(0.65, 0.45 * Math.exp(-0.92 * (sEff / hIn)));
    } else {
      const hj = hammerstadJensenMicrostrip(wEff, hIn, tIn, dkIn, 1000);
      z0Val = hj.z0;
      eEff = hj.erEff;
      cFactor = Math.min(0.72, 0.48 * Math.exp(-0.96 * (sEff / hIn)));
    }

    const modeRatio = Math.sqrt((1 + cFactor) / Math.max(0.05, 1 - cFactor));
    const zEvenVal = z0Val * modeRatio;
    const zOddVal = z0Val / modeRatio;
    const zDiffVal = 2 * zOddVal;
    return { z0: z0Val, zEven: zEvenVal, zOdd: zOddVal, zDiff: zDiffVal, erEff: eEff, isHomogeneous, etch, sEff };
  };

  const nom = evalDiff({ W: W_raw, S: S_raw, H, er, T, ef: etchFactorInput });
  const rect =
    etchFactorInput > 0 ? evalDiff({ W: W_raw, S: S_raw, H, er, T, ef: 0 }) : nom;

  const { z0, zEven, zOdd, zDiff, erEff, isHomogeneous } = nom;
  const zCommon = zEven / 2;
  const couplingK = (zEven - zOdd) / (zEven + zOdd);

  const etchInfo = {
    ...nom.etch,
    sEffMils: nom.sEff,
    zDiffNoEtch: rect.zDiff,
    deltaZEtchOhms: zDiff - rect.zDiff,
  };

  const tolerance3Sigma = computeImpedanceTolerance3Sigma(
    (p) => evalDiff({ W: p.W, S: p.S, H: p.H, er: p.er, T: p.T, ef: etchFactorInput }).zDiff,
    { W: W_raw, S: S_raw, H, er, T },
    inputs
  );

  const vpMs = C_LIGHT / Math.sqrt(erEff);
  const tpdPsPerIn = (IN_TO_M / vpMs) * 1e12;
  const tdTotalNs = (tpdPsPerIn * coupledLenIn) / 1000;
  const satLenIn = (risetimeNs * 1000) / (2 * tpdPsPerIn);

  // Crosstalk (NEXT & FEXT) derived from physical even/odd mode velocity inhomogeneity:
  // In homogeneous media (Stripline) OR air (er -> 1), v_even == v_odd => kL == kC => FEXT -> 0.
  // In inhomogeneous microstrip (er > 1), odd-mode E-field sits more in air (er_odd < er_even), so kL > kC.
  const inhomDelta = isHomogeneous ? 0 : ((er - 1) / (er + 1)) * 0.42;
  const kL = isHomogeneous ? couplingK : Math.min(0.95, couplingK * (1 + 0.5 * inhomDelta));
  const kC = isHomogeneous ? couplingK : Math.max(0.0, couplingK * (1 - 0.5 * inhomDelta));

  const kb = 0.25 * (kC + kL);
  const nextScale = Math.min(1.0, (2 * tdTotalNs) / risetimeNs);
  const nextRatio = kb * nextScale;
  const nextMv = nextRatio * vAggressor * 1000;
  const nextPct = nextRatio * 100;
  const nextDb = nextRatio > 1e-6 ? 20 * Math.log10(nextRatio) : -120;

  // FEXT = 0.5 * (kC - kL) * (td / tr)
  const fextRatio = isHomogeneous
    ? 0.0005 * couplingK // tiny residual non-ideal stripline FEXT
    : Math.min(0.5, 0.5 * Math.abs(kL - kC) * (tdTotalNs / risetimeNs));
  const fextMv = fextRatio * vAggressor * 1000;
  const fextPct = fextRatio * 100;
  const fextDb = fextRatio > 1e-6 ? 20 * Math.log10(fextRatio) : -120;

  const mismatchPct = ((zDiff - targetZdiff) / targetZdiff) * 100;
  let status = 'ok';
  let statusText = `Zdiff=${zDiff.toFixed(1)}Ω | XTALK=${nextPct.toFixed(1)}%`;
  if (nextPct > 8 || Math.abs(mismatchPct) > 12) {
    status = 'critical';
    statusText = nextPct > 8 ? `High Crosstalk (${nextPct.toFixed(1)}%)` : `Zdiff Mismatch (${mismatchPct.toFixed(1)}%)`;
  } else if (nextPct > 4 || Math.abs(mismatchPct) > 6) {
    status = 'warn';
    statusText = `Moderate Coupling / Deviation`;
  }

  return {
    topology,
    z0,
    zOdd,
    zEven,
    zDiff,
    zCommon,
    couplingK,
    erEff,
    tpdPsPerIn,
    satLenIn,
    nextMv,
    nextPct,
    nextDb,
    fextMv,
    fextPct,
    fextDb,
    mismatchPct,
    targetZdiff,
    etchInfo,
    tolerance3Sigma,
    status,
    statusText,
  };
}

// ============================================================================
// 5. Er Effective (Hammerstad & Jensen + Frequency Dispersion)
// ============================================================================
export function calcErEffective(inputs, globalOpts) {
  const W = clampPos(inputs.widthMils ?? 17, 0.2);
  const H = clampPos(inputs.heightMils ?? 10, 0.2);
  const freqMHz = Math.max(0, Number(inputs.freqMHz ?? 500));
  const er = clampPos(globalOpts?.er ?? 4.6, 1.01);
  // Matches Screenshot 3: Base Copper (0.5oz = 0.7) + Plating (1oz = 1.4) = 2.10 mils
  const totalCopperMils = getBasePlusPlatingMils(globalOpts);

  const hj = hammerstadJensenMicrostrip(W, H, totalCopperMils, er, freqMHz);
  const hjStatic = hammerstadJensenMicrostrip(W, H, totalCopperMils, er, 0);

  // Exact Quasi-TEM electric-field filling factor q: Er_eff = 1*(1-q) + Er_bulk*q
  const whRatio = W / H;
  const fillingFactorQ = Math.max(0, Math.min(1, (hj.erEff - 1.0) / Math.max(0.01, er - 1.0)));
  const subFieldPct = fillingFactorQ * 100.0;
  const airFieldPct = (1.0 - fillingFactorQ) * 100.0;

  // Signal propagation physics derived directly from Er_eff
  const velocityFactor = 1.0 / Math.sqrt(hj.erEff);
  const phaseVelocityMmNs = (C_LIGHT * velocityFactor) / 1e6; // mm/ns
  const tpdPsPerIn = (IN_TO_M / (C_LIGHT * velocityFactor)) * 1e12;
  const tpdPsPerMm = tpdPsPerIn / 25.4;
  const tpdStaticPsPerIn = (IN_TO_M / (C_LIGHT / Math.sqrt(hj.erEffStatic))) * 1e12;
  const dispersionSkewPsPerIn = tpdPsPerIn - tpdStaticPsPerIn;
  const lambdaEffMm = freqMHz > 0 ? ((C_LIGHT * velocityFactor) / (freqMHz * 1e6)) * 1000 : Infinity;

  // Model deviation vs simplified IPC-2141A formula (both Dk error and propagation-delay error)
  const ipc2141ErrorPct = ((hj.erEffIpc2141 - hj.erEff) / hj.erEff) * 100;
  const ipc2141DelayErrorPct = ((Math.sqrt(hj.erEffIpc2141) - Math.sqrt(hj.erEff)) / Math.sqrt(hj.erEff)) * 100;

  // First TE1 surface-wave cutoff frequency: f_TE1 = c / (4 * H * sqrt(Er - 1))
  const hMeters = H * MIL_TO_M;
  const cutoffSurfaceWaveGHz = C_LIGHT / (4.0 * hMeters * Math.sqrt(Math.max(0.01, er - 1.0))) / 1e9;

  // Build frequency dispersion curve (10 MHz to 25 GHz) with Er_eff(f), Z0(f), tpd(f)
  const freqPointsMHz = [10, 50, 100, 250, 500, 1000, 2500, 5000, 10000, 15000, 20000, 25000];
  const dispersionCurve = freqPointsMHz.map((fm) => {
    const res = hammerstadJensenMicrostrip(W, H, totalCopperMils, er, fm);
    const vf = 1.0 / Math.sqrt(res.erEff);
    const tpd = (IN_TO_M / (C_LIGHT * vf)) * 1e12;
    return {
      freqMHz: fm,
      label: fm >= 1000 ? `${fm / 1000}G` : `${fm}M`,
      erEff: Number(res.erEff.toFixed(4)),
      erBulk: er,
      z0: Number(res.z0.toFixed(2)),
      tpdPsPerIn: Number(tpd.toFixed(2)),
    };
  });

  // Geometry sensitivity sweep: Er_eff, Substrate Field Share q%, and Z0 vs W/H ratio (0.15 .. 8.0)
  const whSweepPts = [0.15, 0.3, 0.5, 0.8, 1.1, 1.5, 2.0, 2.6, 3.3, 4.2, 5.2, 6.5, 8.0];
  const geometryCurve = whSweepPts.map((wh) => {
    const res = hammerstadJensenMicrostrip(wh * H, H, totalCopperMils, er, freqMHz);
    const q = Math.max(0, Math.min(1, (res.erEff - 1.0) / Math.max(0.01, er - 1.0)));
    return {
      wh,
      erEff: Number(res.erEff.toFixed(4)),
      subFieldPct: Number((q * 100).toFixed(1)),
      z0: Number(res.z0.toFixed(1)),
    };
  });

  const dispersionDeltaPct = ((hj.erEff - hj.erEffStatic) / hj.erEffStatic) * 100;
  let status = 'ok';
  let statusText = `Er_eff = ${hj.erEff.toFixed(4)} (Z0 ≈ ${hj.z0.toFixed(1)}Ω)`;
  if (dispersionDeltaPct > 5) {
    status = 'warn';
    statusText = `Strong High-Freq Dispersion (+${dispersionDeltaPct.toFixed(1)}%)`;
  }

  return {
    widthMils: W,
    heightMils: H,
    whRatio,
    freqMHz,
    erBulk: er,
    totalCopperMils,
    erEff: hj.erEff,
    erEffStatic: hj.erEffStatic,
    erEffIpc2141: hj.erEffIpc2141,
    z0Ohms: hj.z0,
    z0StaticOhms: hjStatic.z0,
    fillingFactorQ,
    airFieldPct,
    subFieldPct,
    velocityFactor,
    phaseVelocityMmNs,
    tpdPsPerIn,
    tpdPsPerMm,
    tpdStaticPsPerIn,
    dispersionSkewPsPerIn,
    lambdaEffMm,
    ipc2141ErrorPct,
    ipc2141DelayErrorPct,
    cutoffSurfaceWaveGHz,
    dispersionDeltaPct,
    dispersionCurve,
    geometryCurve,
    status,
    statusText,
  };
}

// ============================================================================
// 6. Wavelength Calculator (Lambda_0, Lambda_eff, Electrical Length)
// ============================================================================
export function calcWavelength(inputs, globalOpts, programOpts) {
  const pi = getPi(programOpts);
  const freqVal = clampPos(inputs.freqVal ?? 500, 1e-6);
  const freqUnit = inputs.freqUnit || 'MHz';
  const mult = { Hz: 1, KHz: 1e3, kHz: 1e3, MHz: 1e6, GHz: 1e9 }[freqUnit] || 1e6;
  const freqHz = freqVal * mult;

  const erUsed = clampPos(
    inputs.useCustomEr ? inputs.customEr : globalOpts?.er ?? 4.6,
    1.0
  );
  const physicalLenMils = clampPos(inputs.physicalLengthMils ?? 1000, 0.1);
  const targetDeg = clampPos(inputs.targetDegrees ?? 90, 0.1);

  const lambda0M = C_LIGHT / freqHz;
  const lambda0In = lambda0M / IN_TO_M;
  const lambda0Mm = lambda0M * 1000;
  const lambda0Mils = lambda0In * 1000;

  const velocityFactor = 1.0 / Math.sqrt(erUsed);
  const phaseVelocityMs = C_LIGHT * velocityFactor;

  const lambdaEffM = lambda0M * velocityFactor;
  const lambdaEffIn = lambdaEffM / IN_TO_M;
  const lambdaEffMm = lambdaEffM * 1000;
  const lambdaEffMils = lambdaEffIn * 1000;

  const physicalLenM = physicalLenMils * MIL_TO_M;
  const electricalLengthWaves = physicalLenM / lambdaEffM;
  const electricalLengthDeg = electricalLengthWaves * 360.0;
  const electricalLengthRad = electricalLengthWaves * 2.0 * pi;
  const phaseConstantBeta = (2.0 * pi) / lambdaEffM; // rad/m

  const targetLenMm = (targetDeg / 360.0) * lambdaEffMm;
  const targetLenMils = (targetDeg / 360.0) * lambdaEffMils;
  const targetLenIn = targetLenMils / 1000;

  let status = 'ok';
  let statusText = `λ_eff = ${lambdaEffMm.toFixed(1)} mm (${electricalLengthDeg.toFixed(1)}°)`;
  if (Math.abs((electricalLengthDeg % 180) - 90) < 10 && electricalLengthDeg >= 80) {
    status = 'warn';
    statusText = `Near Quarter-Wave Resonance (${electricalLengthDeg.toFixed(1)}°)`;
  }

  return {
    freqHz,
    freqVal,
    freqUnit,
    erUsed,
    velocityFactor,
    phaseVelocityMs,
    lambda0M,
    lambda0In,
    lambda0Mm,
    lambda0Mils,
    lambdaEffM,
    lambdaEffIn,
    lambdaEffMm,
    lambdaEffMils,
    quarterWaveMm: lambdaEffMm / 4,
    quarterWaveMils: lambdaEffMils / 4,
    halfWaveMm: lambdaEffMm / 2,
    halfWaveMils: lambdaEffMils / 2,
    eighthWaveMm: lambdaEffMm / 8,
    tenthWaveMm: lambdaEffMm / 10,
    twentiethWaveMm: lambdaEffMm / 20,
    electricalLengthDeg,
    electricalLengthRad,
    electricalLengthWaves,
    phaseConstantBeta,
    targetDeg,
    targetLenMm,
    targetLenMils,
    targetLenIn,
    status,
    statusText,
  };
}
