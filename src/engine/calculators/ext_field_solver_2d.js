// ============================================================================
// EXT-12: 2D Quasi-Static Finite-Difference Laplace EM Field Solver (v9.0)
// Solves conservative ∇·(ε(x,y)∇V) = 0 on heterogeneous PCB cross-sections:
//   - Conformal Solder Mask Overcoat (t_sm, Dk_sm)
//   - Trapezoidal Copper Etch Cross-Section (W_bot vs W_top)
//   - Inhomogeneous Asymmetric Stripline (Core Dk1 ≠ Prepreg Dk2, H1 ≠ H2)
//   - Coplanar Waveguide (CBCPW) & Differential Even/Odd Modes (Z_diff, FEXT k_C/k_L)
// ============================================================================
import { MIL_TO_MM } from '../units.js';
import { hammerstadJensenMicrostrip } from './signalIntegrity.js';

const C0 = 299792458; // m/s
const EPS0 = 8.8541878128e-12; // F/m

export const FIELD_SOLVER_TOPOLOGIES = [
  'Coated Microstrip',
  'Microstrip (Uncoated)',
  'Inhomogeneous Stripline',
  'Coplanar Waveguide (CBCPW)',
];

export const EXT_FIELD_SOLVER_2D_SCHEMA = {
  name: 'calc_ext_field_solver_2d',
  description:
    '2D Quasi-Static Finite-Difference Laplace EM Field Solver (∇·(ε∇V)=0) for coated microstrip (solder mask), trapezoidal etch, inhomogeneous asymmetric stripline (Dk1≠Dk2), CBCPW, and differential Even/Odd impedance + 2D E(x,y) field map.',
  inputSchema: {
    type: 'object',
    properties: {
      topology: { type: 'string', enum: FIELD_SOLVER_TOPOLOGIES },
      pairMode: { type: 'string', enum: ['Single-Ended', 'Differential Pair'] },
      widthMils: { type: 'number', minimum: 1.5, maximum: 80 },
      spacingMils: { type: 'number', minimum: 1.5, maximum: 60 },
      copperThickMils: { type: 'number', minimum: 0.35, maximum: 6.0 },
      etchAngleDeg: { type: 'number', minimum: 55, maximum: 90 },
      h1Mils: { type: 'number', minimum: 2.0, maximum: 60 },
      er1: { type: 'number', minimum: 1.5, maximum: 12 },
      h2Mils: { type: 'number', minimum: 2.0, maximum: 60 },
      er2: { type: 'number', minimum: 1.5, maximum: 12 },
      solderMaskMils: { type: 'number', minimum: 0, maximum: 4.0 },
      erSolderMask: { type: 'number', minimum: 2.0, maximum: 6.0 },
      cpwGapMils: { type: 'number', minimum: 2.0, maximum: 50 },
      gridQuality: { type: 'string', enum: ['Fast (72×44)', 'Standard (96×56)', 'High (120×68)'] },
    },
    required: ['topology', 'widthMils', 'h1Mils'],
  },
};

/**
 * Core Conservative 2D Red-Black SOR Laplace Solver:
 *   ∇ · (ε(x,y) ∇V) = 0 with fixed Dirichlet masks (0 = interior, 1 = GND, 2 = SigA, 3 = SigB)
 * Returns { V, iterations, residual, fluxA } where fluxA is exact Gaussian charge Q/ε0 around SigA!
 */
function solveLaplace2D({
  nx,
  ny,
  dx,
  dy,
  erGrid,
  nodeType,
  vSigA,
  vSigB,
  maxIter = 520,
  tol = 1e-5,
  useVacuum = false,
}) {
  const size = nx * ny;
  const V = new Float64Array(size);

  // Initialize Dirichlet nodes (outer boundary box defaults to 0 V far-field shield)
  for (let j = 0; j < ny; j++) {
    const row = j * nx;
    for (let i = 0; i < nx; i++) {
      const idx = row + i;
      const t = nodeType[idx];
      if (t === 1) V[idx] = 0.0;
      else if (t === 2) V[idx] = vSigA;
      else if (t === 3) V[idx] = vSigB;
      else V[idx] = 0.0;
    }
  }

  // Precompute strictly conservative finite-volume interface conductances
  // Key rule: across a dielectric-to-metal face, the field lives 100% in the dielectric cell!
  const invDiag = new Float64Array(size);
  const aE = new Float64Array(size);
  const aW = new Float64Array(size);
  const aN = new Float64Array(size);
  const aS = new Float64Array(size);

  const rx = dy / dx;
  const ry = dx / dy;

  const faceEr = (cIdx, nIdx) => {
    if (useVacuum) return 1.0;
    const ec = erGrid[cIdx];
    if (nodeType[nIdx] !== 0) return ec; // Dielectric-to-metal interface uses dielectric's Er!
    const en = erGrid[nIdx];
    return (2 * ec * en) / (ec + en);
  };

  for (let j = 1; j < ny - 1; j++) {
    const row = j * nx;
    for (let i = 1; i < nx - 1; i++) {
      const idx = row + i;
      if (nodeType[idx] !== 0) continue;
      aE[idx] = faceEr(idx, idx + 1) * rx;
      aW[idx] = faceEr(idx, idx - 1) * rx;
      aN[idx] = faceEr(idx, idx + nx) * ry;
      aS[idx] = faceEr(idx, idx - nx) * ry;
      invDiag[idx] = 1.0 / (aE[idx] + aW[idx] + aN[idx] + aS[idx]);
    }
  }

  // Optimal SOR relaxation factor for rectangular Dirichlet box
  const rhoJac = 0.5 * (Math.cos(Math.PI / nx) + Math.cos(Math.PI / ny));
  const omega = Math.min(1.90, Math.max(1.5, 2.0 / (1.0 + Math.sqrt(Math.max(1e-6, 1 - rhoJac * rhoJac)))));

  let iter = 0;
  let maxDelta = 1.0;

  for (iter = 1; iter <= maxIter; iter++) {
    maxDelta = 0.0;
    for (let parity = 0; parity < 2; parity++) {
      for (let j = 1; j < ny - 1; j++) {
        const row = j * nx;
        const iStart = 1 + ((j + parity) & 1);
        for (let i = iStart; i < nx - 1; i += 2) {
          const idx = row + i;
          if (nodeType[idx] !== 0) continue;
          const vNew =
            (aE[idx] * V[idx + 1] +
              aW[idx] * V[idx - 1] +
              aN[idx] * V[idx + nx] +
              aS[idx] * V[idx - nx]) *
            invDiag[idx];
          const diff = omega * (vNew - V[idx]);
          V[idx] += diff;
          const ad = Math.abs(diff);
          if (ad > maxDelta) maxDelta = ad;
        }
      }
    }
    if (iter > 30 && maxDelta < tol) break;
  }

  // Exact algebraically matching Gauss surface charge integral Q/ε0 around SigA (nodeType === 2)
  let fluxA = 0.0;
  for (let j = 1; j < ny - 1; j++) {
    const row = j * nx;
    for (let i = 1; i < nx - 1; i++) {
      const idx = row + i;
      if (nodeType[idx] !== 2) continue;
      const v0 = V[idx];
      const neighbors = [
        [idx + 1, rx],
        [idx - 1, rx],
        [idx + nx, ry],
        [idx - nx, ry],
      ];
      for (const [nIdx, geomFactor] of neighbors) {
        if (nodeType[nIdx] !== 2) {
          const erFace = useVacuum ? 1.0 : erGrid[nIdx];
          fluxA += erFace * (v0 - V[nIdx]) * geomFactor;
        }
      }
    }
  }

  return { V, iterations: iter, residual: maxDelta, fluxA };
}

/**
 * Rasterize PCB cross-section onto (nx x ny) mesh & run dual dielectric/vacuum Laplace solves
 */
export function calcExtFieldSolver2d(inputs, globalOpts = {}) {
  const topology = FIELD_SOLVER_TOPOLOGIES.includes(inputs.topology)
    ? inputs.topology
    : 'Coated Microstrip';
  const isDiff = inputs.pairMode === 'Differential Pair';

  const wMils = Math.max(1.5, Number(inputs.widthMils) || 10.0);
  const sMils = Math.max(1.5, Number(inputs.spacingMils) || 8.0);
  const tMils = Math.max(0.35, Number(inputs.copperThickMils) || 1.4);
  const etchDeg = Math.min(90, Math.max(55, Number(inputs.etchAngleDeg) || 78));

  const h1Mils = Math.max(2.0, Number(inputs.h1Mils) || 6.0);
  const er1 = Math.max(1.2, Number(inputs.er1) || Number(globalOpts.er) || 4.2);
  const h2Mils = Math.max(2.0, Number(inputs.h2Mils) || 6.0);
  const er2 = Math.max(1.2, Number(inputs.er2) || 3.8);

  const isStripline = topology === 'Inhomogeneous Stripline';
  const isCpw = topology === 'Coplanar Waveguide (CBCPW)';
  const rawMaskVal =
    inputs.solderMaskMils === undefined || inputs.solderMaskMils === null
      ? 0.8
      : Number(inputs.solderMaskMils);
  const safeMask = Number.isFinite(rawMaskVal) ? Math.max(0, rawMaskVal) : 0.8;
  const hasMask = topology === 'Coated Microstrip' || (isCpw && safeMask > 0);
  const maskMils = hasMask ? safeMask : 0;
  const erMask = Math.max(1.5, Number(inputs.erSolderMask) || 3.5);
  const cpwGapMils = Math.max(2.0, Number(inputs.cpwGapMils) || 8.0);

  // Trapezoidal etch: top narrower than bottom
  const etchInset = etchDeg >= 89.5 ? 0 : tMils / Math.tan((etchDeg * Math.PI) / 180);
  const wTopMils = Math.max(wMils * 0.35, wMils - 2 * etchInset);

  // Grid resolution selection
  let nx = 96;
  let ny = 56;
  if (inputs.gridQuality === 'Fast (72×44)') {
    nx = 72;
    ny = 44;
  } else if (inputs.gridQuality === 'High (120×68)') {
    nx = 120;
    ny = 68;
  }

  // Physical domain sizing (mils) — generous margin around traces so outer walls don't perturb Z0
  const traceSpanX = isDiff ? 2 * wMils + sMils : wMils;
  const marginX = Math.max(traceSpanX * 2.2, h1Mils * 4.5, isCpw ? cpwGapMils * 2.5 + 18 : 24);
  const domW = traceSpanX + 2 * marginX;
  const domH = isStripline
    ? h1Mils + tMils + h2Mils
    : h1Mils + tMils + Math.max(h1Mils * 4.2, wMils * 2.6, 28);

  const dx = domW / (nx - 1);
  const dy = domH / (ny - 1);

  const size = nx * ny;
  const erGrid = new Float64Array(size);
  const nodeType = new Uint8Array(size); // 0=diel/air, 1=GND, 2=SigA, 3=SigB

  // Signal X-centers (centered around domW/2)
  const midX = domW * 0.5;
  const cxA = isDiff ? midX - (wMils + sMils) * 0.5 : midX;
  const cxB = isDiff ? midX + (wMils + sMils) * 0.5 : -9999;

  // Rasterize dielectric permittivity & conductor masks
  for (let j = 0; j < ny; j++) {
    const y = j * dy;
    const row = j * nx;
    for (let i = 0; i < nx; i++) {
      const x = i * dx;
      const idx = row + i;

      // 1. Dielectric regions
      if (isStripline) {
        erGrid[idx] = y <= h1Mils ? er1 : er2;
      } else {
        if (y <= h1Mils) {
          erGrid[idx] = er1;
        } else if (hasMask && maskMils > 0) {
          // Conformal solder mask: flat thickness maskMils over substrate + wraps over trace top/sides
          const distToA = Math.max(0, Math.abs(x - cxA) - wMils * 0.5);
          const distToB = isDiff ? Math.max(0, Math.abs(x - cxB) - wMils * 0.5) : 1e6;
          const dTrace = Math.min(distToA, distToB);
          const localMaskTop =
            dTrace <= maskMils
              ? h1Mils + tMils + maskMils * Math.sqrt(Math.max(0, 1 - (dTrace / (maskMils * 1.35)) ** 2))
              : h1Mils + maskMils;
          erGrid[idx] = y <= localMaskTop ? erMask : 1.0;
        } else {
          erGrid[idx] = 1.0; // Air
        }
      }

      // 2. Reference Ground Planes
      if (j === 0) {
        nodeType[idx] = 1; // Bottom GND plane
        continue;
      }
      if (isStripline && j === ny - 1) {
        nodeType[idx] = 1; // Top GND plane
        continue;
      }

      // 3. Signal Conductor(s) with exact Trapezoidal Etch profile
      // Guarantee at least 2 grid cells vertically so copper thickness is always resolved cleanly
      const yMinCu = h1Mils;
      const yMaxCu = Math.max(h1Mils + tMils, h1Mils + dy * 1.5);
      if (y >= yMinCu && y <= yMaxCu) {
        const fracY = Math.min(1, Math.max(0, (y - yMinCu) / Math.max(1e-6, yMaxCu - yMinCu)));
        const halfW = (wMils + (wTopMils - wMils) * fracY) * 0.5;
        if (Math.abs(x - cxA) <= halfW) {
          nodeType[idx] = 2; // Signal A
          continue;
        }
        if (isDiff && Math.abs(x - cxB) <= halfW) {
          nodeType[idx] = 3; // Signal B
          continue;
        }
        // Coplanar top GND rails for CBCPW
        if (isCpw) {
          const outerEdge = isDiff ? (wMils + sMils) * 0.5 + wMils * 0.5 : wMils * 0.5;
          if (Math.abs(x - midX) >= outerEdge + cpwGapMils) {
            nodeType[idx] = 1;
            continue;
          }
        }
      }
    }
  }

  // Solve Single-Ended OR Differential (Even + Odd) modes!
  let z0Ohm = 0;
  let zOddOhm = 0;
  let zEvenOhm = 0;
  let zDiffOhm = 0;
  let zCommOhm = 0;
  let cPfPerM = 0;
  let lNhPerM = 0;
  let erEff = er1;
  let kC = 0;
  let kL = 0;
  let modalSkewPsPerIn = 0;
  let totalIterations = 0;
  let finalResidual = 0;
  let visV = null;

  if (!isDiff) {
    const sDiel = solveLaplace2D({ nx, ny, dx, dy, erGrid, nodeType, vSigA: 1.0, vSigB: 0.0, useVacuum: false });
    const sVac = solveLaplace2D({ nx, ny, dx, dy, erGrid, nodeType, vSigA: 1.0, vSigB: 0.0, useVacuum: true });

    const cDiel = Math.max(1e-13, EPS0 * Math.abs(sDiel.fluxA));
    const cVac = Math.max(1e-13, EPS0 * Math.abs(sVac.fluxA));
    erEff = cDiel / cVac;
    z0Ohm = 1.0 / (C0 * Math.sqrt(cDiel * cVac));
    cPfPerM = cDiel * 1e12;
    lNhPerM = (1.0 / (C0 * C0 * cVac)) * 1e9;
    totalIterations = sDiel.iterations + sVac.iterations;
    finalResidual = Math.max(sDiel.residual, sVac.residual);
    visV = sDiel.V;
  } else {
    // Odd mode (+1, -1) -> Z_odd, Z_diff = 2*Z_odd
    const oddD = solveLaplace2D({ nx, ny, dx, dy, erGrid, nodeType, vSigA: 1.0, vSigB: -1.0, useVacuum: false });
    const oddV = solveLaplace2D({ nx, ny, dx, dy, erGrid, nodeType, vSigA: 1.0, vSigB: -1.0, useVacuum: true });
    // Even mode (+1, +1) -> Z_even, Z_comm = Z_even/2
    const evD = solveLaplace2D({ nx, ny, dx, dy, erGrid, nodeType, vSigA: 1.0, vSigB: 1.0, useVacuum: false });
    const evV = solveLaplace2D({ nx, ny, dx, dy, erGrid, nodeType, vSigA: 1.0, vSigB: 1.0, useVacuum: true });

    const cOdd = Math.max(1e-13, EPS0 * Math.abs(oddD.fluxA));
    const c0Odd = Math.max(1e-13, EPS0 * Math.abs(oddV.fluxA));
    const cEven = Math.max(1e-13, EPS0 * Math.abs(evD.fluxA));
    const c0Even = Math.max(1e-13, EPS0 * Math.abs(evV.fluxA));

    zOddOhm = 1.0 / (C0 * Math.sqrt(cOdd * c0Odd));
    zEvenOhm = 1.0 / (C0 * Math.sqrt(cEven * c0Even));
    zDiffOhm = 2.0 * zOddOhm;
    zCommOhm = 0.5 * zEvenOhm;
    z0Ohm = Math.sqrt(zOddOhm * zEvenOhm);

    const erEffOdd = cOdd / c0Odd;
    const erEffEven = cEven / c0Even;
    erEff = erEffOdd;
    cPfPerM = cOdd * 1e12;
    const lOdd = 1.0 / (C0 * C0 * c0Odd);
    const lEven = 1.0 / (C0 * C0 * c0Even);
    lNhPerM = lOdd * 1e9;

    kC = (cOdd - cEven) / Math.max(1e-15, cOdd + cEven);
    kL = (lEven - lOdd) / Math.max(1e-15, lEven + lOdd);
    // Modal propagation velocity mismatch -> FEXT metric (ps/in)
    const tpdEvenPsIn = (Math.sqrt(erEffEven) / C0) * 0.0254 * 1e12;
    const tpdOddPsIn = (Math.sqrt(erEffOdd) / C0) * 0.0254 * 1e12;
    modalSkewPsPerIn = tpdEvenPsIn - tpdOddPsIn;

    totalIterations = oddD.iterations + oddV.iterations + evD.iterations + evV.iterations;
    finalResidual = Math.max(oddD.residual, evD.residual);
    visV = oddD.V;
  }

  // Extract 2D E-Field Magnitude |E(x,y)| (V/mil) and downsample to compact 48x28 map for 2D/3D visuals
  let peakEFieldVPerMil = 0;
  const mapW = 48;
  const mapH = 28;
  const fieldMap = new Array(mapH);

  // Crop central ROI around trace(s) so visualization focuses tightly on the high-field zone!
  const roiHalfX = Math.min(domW * 0.45, Math.max(traceSpanX * 1.45, h1Mils * 2.2, 16));
  const roiMinX = midX - roiHalfX;
  const roiMaxX = midX + roiHalfX;
  const roiMaxY = isStripline ? domH : Math.min(domH, h1Mils + tMils + Math.max(h1Mils * 1.8, maskMils * 3 + 8));

  for (let mj = 0; mj < mapH; mj++) {
    const rowArr = new Array(mapW);
    const y = (mj / (mapH - 1)) * roiMaxY;
    const gj = Math.min(ny - 2, Math.max(1, Math.round(y / dy)));
    for (let mi = 0; mi < mapW; mi++) {
      const x = roiMinX + (mi / (mapW - 1)) * (roiMaxX - roiMinX);
      const gi = Math.min(nx - 2, Math.max(1, Math.round(x / dx)));
      const idx = gj * nx + gi;
      const ex = -(visV[idx + 1] - visV[idx - 1]) / (2 * dx);
      const ey = -(visV[idx + nx] - visV[idx - nx]) / (2 * dy);
      const emag = Math.hypot(ex, ey);
      if (nodeType[idx] === 0 && emag > peakEFieldVPerMil) peakEFieldVPerMil = emag;
      rowArr[mi] = {
        v: Number(visV[idx].toFixed(3)),
        e: Number(emag.toFixed(4)),
        t: nodeType[idx],
        er: Number(erGrid[idx].toFixed(2)),
      };
    }
    fieldMap[mj] = rowArr;
  }

  // Analytical reference comparison (Hammerstad-Jensen bare microstrip)
  const hj = hammerstadJensenMicrostrip(wMils, h1Mils, tMils, er1);
  const analyticalRefZ0 = isStripline
    ? (60 / Math.sqrt((er1 + er2) * 0.5)) *
      Math.log((1.9 * (h1Mils + h2Mils + tMils)) / (0.8 * wMils + tMils))
    : hj.z0;
  const deltaVsAnalyticalOhm = (isDiff ? zOddOhm : z0Ohm) - analyticalRefZ0;

  const tpdPsPerIn = (Math.sqrt(erEff) / C0) * 0.0254 * 1e12;
  const tpdPsPerMm = tpdPsPerIn / 25.4;

  // Target impedance TDR reflection & Sierra Controlled Impedance Tolerance Budget (RSS ±3σ)
  const activeZ = isDiff ? zDiffOhm : z0Ohm;
  const targetRef = Number(inputs.targetImpedanceOhm) > 5 ? Number(inputs.targetImpedanceOhm) : isDiff ? 100 : 50;
  const errPct = ((activeZ - targetRef) / targetRef) * 100;
  const reflectionGamma = (activeZ - targetRef) / Math.max(1, activeZ + targetRef);
  const returnLossDb = Math.abs(reflectionGamma) > 1e-6 ? Math.min(60, -20 * Math.log10(Math.abs(reflectionGamma))) : 60;

  // Fast analytical finite-difference Jacobian scaled to PDE activeZ (zero extra PDE cost!)
  const evalFastZ = (wV, hV, erV, tV, mV) => {
    const base = isStripline
      ? (60 / Math.sqrt(Math.max(1.1, 0.5 * (erV + er2)))) *
        Math.log(Math.max(1.05, (1.9 * (hV + h2Mils + tV)) / Math.max(0.4, 0.8 * wV + tV)))
      : hammerstadJensenMicrostrip(Math.max(0.5, wV), Math.max(0.5, hV), Math.max(0.2, tV), Math.max(1.1, erV)).z0;
    const maskFactor = hasMask && mV > 0 ? 1.0 - Math.min(0.18, 0.045 * (mV / Math.max(1.5, hV)) * (erMask - 1)) : 1.0;
    return base * maskFactor;
  };
  const f0 = Math.max(1, evalFastZ(wMils, h1Mils, er1, tMils, maskMils));
  const scaleZ = activeZ / f0;
  const tolWMils = Math.min(0.8, Math.max(0.35, wMils * 0.08)); // ±8% etch tol (capped 0.35..0.8 mil)
  const tolHMils = h1Mils * 0.10; // IPC-4101 ±10% pressed dielectric
  const tolEr = er1 * 0.02;       // ±2% glass/resin Dk variation
  const tolMask = hasMask && maskMils > 0 ? Math.min(0.3, maskMils * 0.25) : 0;

  const dZw = Math.abs(evalFastZ(wMils + tolWMils, h1Mils, er1, tMils, maskMils) - f0) * scaleZ;
  const dZh = Math.abs(evalFastZ(wMils, h1Mils + tolHMils, er1, tMils, maskMils) - f0) * scaleZ;
  const dZer = Math.abs(evalFastZ(wMils, h1Mils, er1 + tolEr, tMils, maskMils) - f0) * scaleZ;
  const dZmask = tolMask > 0 ? Math.abs(evalFastZ(wMils, h1Mils, er1, tMils, maskMils + tolMask) - f0) * scaleZ : 0;
  const rssDeltaZOhm = Math.hypot(dZw, dZh, dZer, dZmask);
  const rssDeltaZPct = (rssDeltaZOhm / Math.max(1, activeZ)) * 100;
  const toleranceGrade =
    rssDeltaZPct <= 5.0
      ? '±5% Tight (Class 3 Ready)'
      : rssDeltaZPct <= 7.0
      ? '±7% Precision High-Speed'
      : rssDeltaZPct <= 10.0
      ? '±10% Standard Fab'
      : '>10% (Tighten Etch / Prepreg)';

  const sensitivityBudget = {
    targetImpedanceOhm: targetRef,
    errorPct: Number(errPct.toFixed(2)),
    reflectionGamma: Number(reflectionGamma.toFixed(4)),
    returnLossDb: Number(returnLossDb.toFixed(1)),
    dZwOhm: Number(dZw.toFixed(2)),
    dZhOhm: Number(dZh.toFixed(2)),
    dZerOhm: Number(dZer.toFixed(2)),
    dZmaskOhm: Number(dZmask.toFixed(2)),
    rssDeltaZOhm: Number(rssDeltaZOhm.toFixed(2)),
    rssDeltaZPct: Number(rssDeltaZPct.toFixed(2)),
    zMin3SigmaOhm: Number((activeZ - rssDeltaZOhm).toFixed(2)),
    zMax3SigmaOhm: Number((activeZ + rssDeltaZOhm).toFixed(2)),
    toleranceGrade,
  };

  // Exact series-capacitor harmonic Dk for inhomogeneous stripline (h1/er1 + h2/er2)
  const erHarmonicStrip = isStripline
    ? (h1Mils + h2Mils) / (h1Mils / er1 + h2Mils / er2)
    : er1;

  let status = 'ok';
  let statusText = isDiff
    ? `SOLVED (2D PDE): Z_diff = ${zDiffOhm.toFixed(2)} Ω (Z_odd ${zOddOhm.toFixed(1)} / Z_even ${zEvenOhm.toFixed(1)} Ω) · ε_eff = ${erEff.toFixed(3)}`
    : `SOLVED (2D PDE): Z0 = ${z0Ohm.toFixed(2)} Ω · ε_eff = ${erEff.toFixed(3)} · ${totalIterations} iters`;

  if (Math.abs(errPct) > 15) {
    status = 'warn';
  }

  const notes = [];
  if (hasMask && maskMils > 0) {
    notes.push(
      `Conformal solder mask (${maskMils.toFixed(2)} mil, Dk ${erMask}) shifts impedance by ${deltaVsAnalyticalOhm.toFixed(2)} Ω vs bare analytical model.`
    );
  }
  if (etchDeg < 88) {
    notes.push(
      `Trapezoidal etch (${etchDeg}° sidewall) narrows top trace width from ${wMils.toFixed(2)} mil to ${wTopMils.toFixed(2)} mil.`
    );
  }
  if (isStripline && Math.abs(er1 - er2) > 0.05) {
    notes.push(
      `Inhomogeneous stripline (Core Dk ${er1} ≠ Prepreg Dk ${er2}) resolved directly via 2D finite-volume interface averaging.`
    );
  }
  if (isDiff) {
    notes.push(
      `Coupling balance: k_C = ${(kC * 100).toFixed(1)}%, k_L = ${(kL * 100).toFixed(1)}% · Even/Odd modal skew = ${modalSkewPsPerIn.toFixed(2)} ps/in.`
    );
  }

  return {
    topology,
    pairMode: isDiff ? 'Differential Pair' : 'Single-Ended',
    isDiff,
    isStripline,
    isCpw,
    hasMask,
    widthMils: wMils,
    wTopMils,
    spacingMils: sMils,
    copperThickMils: tMils,
    etchAngleDeg: etchDeg,
    h1Mils,
    er1,
    h2Mils,
    er2,
    solderMaskMils: maskMils,
    erSolderMask: erMask,
    cpwGapMils,
    roiHalfX,
    roiMaxY,
    gridNx: nx,
    gridNy: ny,
    totalIterations,
    finalResidual,
    z0Ohm,
    zOddOhm,
    zEvenOhm,
    zDiffOhm,
    zCommOhm,
    erEff,
    cPfPerM,
    lNhPerM,
    kC,
    kL,
    modalSkewPsPerIn,
    tpdPsPerIn,
    tpdPsPerMm,
    peakEFieldVPerMil,
    analyticalRefZ0,
    deltaVsAnalyticalOhm,
    erHarmonicStrip,
    reflectionGamma,
    returnLossDb,
    sensitivityBudget,
    widthMm: wMils * MIL_TO_MM,
    fieldMap,
    mapW,
    mapH,
    notes,
    status,
    statusText,
  };
}
