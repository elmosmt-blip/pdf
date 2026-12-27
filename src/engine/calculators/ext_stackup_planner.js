// ============================================================================
// EXT-1: Stackup Builder & Impedance Planner (ext-stackup-planner)
// Pure deterministic engineering solver:
//   - Inverse synthesis (Bisection + 2D Nelder-Mead) for W, S, or Prepreg H
//   - Supports Microstrip, Stripline, Diff Microstrip, Diff Stripline
//   - Full layer-by-layer symmetry & press-lamination warp-risk analyzer
//   - Exportable JSON Schema for LLM-agent function calling
// ============================================================================
import {
  MIL_TO_MM,
  clampPos,
  getTotalCopperMils,
} from '../units.js';
import {
  applyTrapezoidalEtch,
  cohnStriplineZ0,
  computeImpedanceTolerance3Sigma,
  edgeCoupledStriplineFactor,
  hammerstadJensenMicrostrip,
} from './signalIntegrity.js';

const OZ_TO_MILS = 1.4;

export const EXT_STACKUP_PLANNER_SCHEMA = {
  name: 'ext_stackup_planner',
  version: '1.0.0',
  description:
    'Inverse geometry synthesis (width W, spacing S, or prepreg height H) for target single-ended Z0 or differential Zdiff across a 2–16+ layer PCB stackup, plus centerline symmetry and lamination warp-risk audit.',
  inputSchema: {
    type: 'object',
    properties: {
      layerCount: { type: 'integer', minimum: 2, maximum: 24, default: 6 },
      lineType: {
        type: 'string',
        enum: ['Microstrip', 'Stripline', 'Diff Microstrip', 'Diff Stripline'],
        default: 'Diff Microstrip',
      },
      targetImpedance: { type: 'number', minimum: 10, maximum: 300, default: 100 },
      tolerancePct: { type: 'number', minimum: 0.5, maximum: 25, default: 5 },
      optimizeTarget: {
        type: 'string',
        enum: ['Width (W)', 'Spacing (S)', 'Prepreg (H)', 'Auto (W+S)'],
        default: 'Width (W)',
      },
      initialWidthMils: { type: 'number', minimum: 1, maximum: 200, default: 5.5 },
      initialSpacingMils: { type: 'number', minimum: 1, maximum: 200, default: 7.0 },
      freqMHz: { type: 'number', minimum: 1, maximum: 100000, default: 1000 },
      activeSignalLayerIdx: { type: 'integer', minimum: 0, default: 0 },
      layers: {
        type: 'array',
        description: 'Ordered top-to-bottom stackup layers (Signal, Prepreg, Plane, Core)',
        items: {
          type: 'object',
          properties: {
            name: { type: 'string' },
            type: { type: 'string', enum: ['Signal', 'Plane', 'Prepreg', 'Core'] },
            thicknessMils: { type: 'number' },
            er: { type: 'number' },
            tanD: { type: 'number' },
            cuOz: { type: 'number' },
          },
          required: ['name', 'type', 'thicknessMils'],
        },
      },
    },
  },
  outputSchema: {
    type: 'object',
    properties: {
      lineType: { type: 'string' },
      isDiff: { type: 'boolean' },
      targetImpedance: { type: 'number' },
      solvedImpedance: { type: 'number' },
      errorPct: { type: 'number' },
      achievable: { type: 'boolean' },
      withinTolerance: { type: 'boolean' },
      solvedWidthMils: { type: 'number' },
      solvedSpacingMils: { type: 'number' },
      solvedHeightMils: { type: 'number' },
      solvedHeight2Mils: { type: 'number' },
      erEff: { type: 'number' },
      totalThicknessMils: { type: 'number' },
      totalThicknessMm: { type: 'number' },
      symmetry: {
        type: 'object',
        properties: {
          isSymmetric: { type: 'boolean' },
          warpRisk: { type: 'string', enum: ['LOW', 'MODERATE', 'HIGH'] },
          asymmetricIndices: { type: 'array', items: { type: 'integer' } },
          copperBalancePct: { type: 'number' },
          dielectricDeltaMils: { type: 'number' },
          issues: { type: 'array', items: { type: 'string' } },
        },
      },
      warnings: {
        type: 'array',
        items: {
          type: 'object',
          properties: {
            code: { type: 'string' },
            severity: { type: 'string', enum: ['OK', 'WARN', 'FAIL'] },
            message: { type: 'string' },
          },
        },
      },
      status: { type: 'string', enum: ['ok', 'warn', 'critical'] },
      statusText: { type: 'string' },
    },
  },
};

// Build a clean, physically realistic symmetric multilayer stackup for 2..16+ copper layers
export function buildDefaultStackupLayers(layerCount = 6, er = 4.2, tanD = 0.016) {
  const nCu = Math.max(2, Math.min(20, Math.round(layerCount / 2) * 2));
  const layers = [];

  if (nCu === 2) {
    layers.push(
      { name: 'L1 Top Signal', type: 'Signal', thicknessMils: 1.4, er: 1, tanD: 0, cuOz: 1.0 },
      { name: 'Core 1-2', type: 'Core', thicknessMils: 59.0, er, tanD, cuOz: 0 },
      { name: 'L2 Bot GND', type: 'Plane', thicknessMils: 1.4, er: 1, tanD: 0, cuOz: 1.0 }
    );
    return layers;
  }

  // Symmetric multilayer construction: alternating Prepreg / Core around center Core
  const innerCount = nCu - 2;
  const targetBoard = nCu >= 12 ? 93 : nCu >= 8 ? 62 : 62;
  const cuTotal = 2 * 1.4 + innerCount * 0.7;
  const dielCount = nCu - 1;
  const prepregH = nCu >= 8 ? 4.2 : 4.8;
  const outerPrepregs = 2 * prepregH;
  const remainingDiel = Math.max(12, targetBoard - cuTotal - outerPrepregs);
  const innerDielCount = Math.max(1, dielCount - 2);
  const innerH = Number((remainingDiel / innerDielCount).toFixed(2));

  for (let i = 0; i < nCu; i++) {
    const isOuter = i === 0 || i === nCu - 1;
    const isPlane =
      i === 1 ||
      i === nCu - 2 ||
      (nCu >= 8 && (i === Math.floor(nCu / 2) - 1 || i === Math.floor(nCu / 2)));

    layers.push({
      name: isOuter
        ? i === 0
          ? 'L1 Top Signal'
          : `L${nCu} Bot Signal`
        : isPlane
        ? `L${i + 1} ${i < nCu / 2 ? 'GND' : 'PWR'} Plane`
        : `L${i + 1} Inner Signal`,
      type: isPlane ? 'Plane' : 'Signal',
      thicknessMils: isOuter ? 1.4 : 0.7,
      er: 1,
      tanD: 0,
      cuOz: isOuter ? 1.0 : 0.5,
    });

    if (i < nCu - 1) {
      // Strictly alternating foil lamination for every even multilayer stackup (4L: P-C-P, 6L: P-C-P-C-P, 8L: P-C-P-C-P-C-P, 10L: P-C-P-C-P-C-P-C-P)
      // Guarantees zero adjacent Core layers AND exact centerline mirror symmetry (since nCu - 2 is always even)
      const isOuterGap = i === 0 || i === nCu - 2;
      const isPrepreg = i % 2 === 0;
      const h = isOuterGap ? prepregH : Number(innerH.toFixed(2));
      layers.push({
        name: isPrepreg ? `Prepreg ${i + 1}-${i + 2}` : `Core ${i + 1}-${i + 2}`,
        type: isPrepreg ? 'Prepreg' : 'Core',
        thicknessMils: h,
        er: Number((isPrepreg ? er * 0.96 : er).toFixed(2)),
        tanD: Number(tanD.toFixed(4)),
        cuOz: 0,
      });
    }
  }
  return layers;
}

export function evalTransmissionImpedance({ lineType, W, S, H1, H2, T, er, freqMHz, etchFactor = 0 }) {
  const wRaw = clampPos(W, 0.5);
  const sRaw = clampPos(S, 0.5);
  const h1 = clampPos(H1, 0.5);
  const h2 = clampPos(H2 ?? H1, 0.5);
  const t = Math.max(0.2, T);
  const dk = clampPos(er, 1.001);
  const etch = applyTrapezoidalEtch(wRaw, t, etchFactor);
  const w = etch.wEffMils;
  const s = sRaw + etch.etchLossPerSideMils;

  if (lineType === 'Microstrip' || lineType === 'Diff Microstrip') {
    const ms = hammerstadJensenMicrostrip(w, h1, t, dk, freqMHz);
    if (lineType === 'Microstrip') {
      return { z: ms.z0, z0: ms.z0, erEff: ms.erEff, etch };
    }
    const kCouple = Math.min(0.72, 0.48 * Math.exp(-0.96 * (s / h1)));
    const zOdd = ms.z0 * Math.sqrt((1 - kCouple) / (1 + kCouple));
    const zDiff = 2 * zOdd;
    return { z: zDiff, z0: ms.z0, erEff: ms.erEff, etch };
  }

  // Stripline / Diff Stripline (unified with signalIntegrity.js Cohn + edgeCoupledStriplineFactor)
  const zSym1 = cohnStriplineZ0(w, h1, t, dk);
  const zSym2 = cohnStriplineZ0(w, h2, t, dk);
  const z0 = Math.abs(h1 - h2) < 1e-6 ? zSym1 : 2.0 / (1.0 / zSym1 + 1.0 / zSym2);
  if (lineType === 'Stripline') {
    return { z: z0, z0, erEff: dk, etch };
  }
  const kCouple = edgeCoupledStriplineFactor(s, h1, h2, t);
  const zOdd = z0 * Math.sqrt((1 - kCouple) / (1 + kCouple));
  const zDiff = 2 * zOdd;
  return { z: zDiff, z0, erEff: dk, etch };
}

// Monotonic 1D bisection solver with explicit achievability detection
function bisectSolve(evalFn, target, lo, hi, iters = 48) {
  const fLo = evalFn(lo) - target;
  const fHi = evalFn(hi) - target;

  // Check if target lies outside physically manufacturable bounds [lo, hi]
  if (fLo * fHi > 0) {
    const pickLo = Math.abs(fLo) < Math.abs(fHi);
    return { x: pickLo ? lo : hi, achievable: false };
  }

  let a = lo;
  let b = hi;
  let fa = fLo;
  for (let i = 0; i < iters; i++) {
    const mid = 0.5 * (a + b);
    const fm = evalFn(mid) - target;
    if (Math.abs(fm) < 1e-5 || Math.abs(b - a) < 1e-5) {
      return { x: mid, achievable: true };
    }
    if (fa * fm <= 0) {
      b = mid;
    } else {
      a = mid;
      fa = fm;
    }
  }
  return { x: 0.5 * (a + b), achievable: true };
}

// Compact 2D Nelder-Mead simplex optimizer for joint (W, S) differential synthesis
function nelderMead2D(costFn, x0, y0, bounds, maxIter = 90) {
  const clamp = (x, y) => [
    Math.min(bounds.xMax, Math.max(bounds.xMin, x)),
    Math.min(bounds.yMax, Math.max(bounds.yMin, y)),
  ];
  let simplex = [
    clamp(x0, y0),
    clamp(x0 + 2.5, y0),
    clamp(x0, y0 + 2.5),
  ].map(([x, y]) => ({ x, y, f: costFn(x, y) }));

  for (let iter = 0; iter < maxIter; iter++) {
    simplex.sort((a, b) => a.f - b.f);
    if (simplex[0].f < 1e-6) break;
    const cx = 0.5 * (simplex[0].x + simplex[1].x);
    const cy = 0.5 * (simplex[0].y + simplex[1].y);

    const [rx, ry] = clamp(cx + (cx - simplex[2].x), cy + (cy - simplex[2].y));
    const rf = costFn(rx, ry);
    if (rf < simplex[1].f && rf >= simplex[0].f) {
      simplex[2] = { x: rx, y: ry, f: rf };
      continue;
    }
    if (rf < simplex[0].f) {
      const [ex, ey] = clamp(cx + 2 * (rx - cx), cy + 2 * (ry - cy));
      const ef = costFn(ex, ey);
      simplex[2] = ef < rf ? { x: ex, y: ey, f: ef } : { x: rx, y: ry, f: rf };
      continue;
    }
    const [kx, ky] = clamp(cx + 0.5 * (simplex[2].x - cx), cy + 0.5 * (simplex[2].y - cy));
    const kf = costFn(kx, ky);
    if (kf < simplex[2].f) {
      simplex[2] = { x: kx, y: ky, f: kf };
    } else {
      for (let i = 1; i < 3; i++) {
        const [sx, sy] = clamp(
          simplex[0].x + 0.5 * (simplex[i].x - simplex[0].x),
          simplex[0].y + 0.5 * (simplex[i].y - simplex[0].y)
        );
        simplex[i] = { x: sx, y: sy, f: costFn(sx, sy) };
      }
    }
  }
  simplex.sort((a, b) => a.f - b.f);
  return simplex[0];
}

// Centerline stackup symmetry & warp-risk evaluation
export function analyzeStackupSymmetry(layers) {
  const n = layers.length;
  const asymmetricIndices = new Set();
  const issues = [];
  let topCuOz = 0;
  let botCuOz = 0;
  let topDielMils = 0;
  let botDielMils = 0;

  const mid = n / 2;
  for (let i = 0; i < n; i++) {
    const l = layers[i];
    const isCu = l.type === 'Signal' || l.type === 'Plane';
    const cuOz = isCu ? Number(l.cuOz ?? l.copperOz ?? l.thicknessMils / OZ_TO_MILS) : 0;
    const thk = clampPos(l.thicknessMils, 0.1);
    if (i < Math.floor(mid)) {
      if (isCu) topCuOz += cuOz;
      else topDielMils += thk;
    } else if (i >= Math.ceil(mid)) {
      if (isCu) botCuOz += cuOz;
      else botDielMils += thk;
    }
  }

  for (let i = 0; i < Math.floor(n / 2); i++) {
    const j = n - 1 - i;
    const a = layers[i];
    const b = layers[j];
    const aCu = a.type === 'Signal' || a.type === 'Plane';
    const bCu = b.type === 'Signal' || b.type === 'Plane';

    if (aCu !== bCu || (!aCu && a.type !== b.type)) {
      asymmetricIndices.add(i);
      asymmetricIndices.add(j);
      issues.push(`Layer type mismatch: "${a.name}" (${a.type}) vs "${b.name}" (${b.type})`);
      continue;
    }

    if (aCu) {
      const cuA = Number(a.cuOz ?? a.copperOz ?? a.thicknessMils / OZ_TO_MILS);
      const cuB = Number(b.cuOz ?? b.copperOz ?? b.thicknessMils / OZ_TO_MILS);
      if (Math.abs(cuA - cuB) > 0.12) {
        asymmetricIndices.add(i);
        asymmetricIndices.add(j);
        issues.push(`Copper imbalance: ${a.name} (${cuA} oz) vs ${b.name} (${cuB} oz)`);
      }
    } else {
      if (Math.abs(a.thicknessMils - b.thicknessMils) > 0.5) {
        asymmetricIndices.add(i);
        asymmetricIndices.add(j);
        issues.push(
          `Dielectric thickness asymmetry: ${a.name} (${a.thicknessMils} mil) vs ${b.name} (${b.thicknessMils} mil)`
        );
      }
      if (Math.abs((a.er || 4.2) - (b.er || 4.2)) > 0.2) {
        asymmetricIndices.add(i);
        asymmetricIndices.add(j);
        issues.push(`Dk mismatch: ${a.name} (Er=${a.er}) vs ${b.name} (Er=${b.er})`);
      }
    }
  }

  const cuTotal = Math.max(0.01, topCuOz + botCuOz);
  const copperBalancePct = Math.abs(topCuOz - botCuOz) / cuTotal * 100;
  const dielectricDeltaMils = Math.abs(topDielMils - botDielMils);
  const isSymmetric = asymmetricIndices.size === 0 && copperBalancePct < 5 && dielectricDeltaMils < 0.8;

  let warpRisk = 'LOW';
  if (copperBalancePct > 18 || dielectricDeltaMils > 4.0 || asymmetricIndices.size >= 4) {
    warpRisk = 'HIGH';
  } else if (!isSymmetric) {
    warpRisk = 'MODERATE';
  }

  return {
    isSymmetric,
    warpRisk,
    asymmetricIndices: Array.from(asymmetricIndices).sort((a, b) => a - b),
    copperBalancePct,
    dielectricDeltaMils,
    topCuOz,
    botCuOz,
    topDielMils,
    botDielMils,
    issues,
  };
}

export function calcExtStackupPlanner(inputs = {}, globalOpts = {}) {
  const erGlobal = clampPos(globalOpts?.er ?? 4.2, 1.05);
  const tanDGlobal = Math.max(0.0005, Number(globalOpts?.df ?? 0.016));
  const layerCount = Math.max(
    2,
    Math.min(20, Math.round(Number(inputs.layerCount ?? inputs.layerCountPreset ?? 6) / 2) * 2)
  );
  const lineType = inputs.lineType || 'Diff Microstrip';
  const isDiff = lineType.startsWith('Diff');
  const isStripline = lineType.includes('Stripline');
  const targetImpedance = clampPos(inputs.targetImpedance ?? (isDiff ? 100 : 50), 1);
  const tolerancePct = Math.min(25, clampPos(inputs.tolerancePct ?? 5, 0.5));
  const solveModeAlias = {
    solveW: 'Width (W)',
    solveS: 'Spacing (S)',
    solveH: 'Prepreg (H)',
    solveWS: 'Auto (W+S)',
    solveWH: 'Prepreg (H)',
  };
  const optimizeTarget =
    solveModeAlias[inputs.solveMode] || inputs.optimizeTarget || 'Width (W)';
  const freqMHz = clampPos(inputs.freqMHz ?? inputs.frequencyMHz ?? 1000, 1);
  const etchFactor = Number(inputs.etchFactor ?? 0);

  const rawLayers =
    Array.isArray(inputs.layers) && inputs.layers.length >= 3
      ? inputs.layers
      : buildDefaultStackupLayers(layerCount, erGlobal, tanDGlobal);

  // Normalize layer entries
  const layers = rawLayers.map((l, idx) => {
    const isCu = l.type === 'Signal' || l.type === 'Plane';
    const cuOz = isCu ? clampPos(l.cuOz ?? (l.thicknessMils || 1.4) / OZ_TO_MILS, 0.25) : 0;
    const thicknessMils = isCu
      ? Number((cuOz * OZ_TO_MILS).toFixed(3))
      : clampPos(l.thicknessMils ?? 5.0, 0.5);
    return {
      id: l.id || `layer-${idx}`,
      name: l.name || `Layer ${idx + 1}`,
      type: l.type || 'Core',
      thicknessMils,
      er: isCu ? 1 : clampPos(l.er ?? erGlobal, 1.05),
      tanD: isCu ? 0 : Math.max(0.0002, Number(l.tanD ?? tanDGlobal)),
      cuOz,
    };
  });

  // Extract reference dielectric heights & copper thickness from stackup for the active line type
  let h1 = 4.8;
  let h2 = 4.8;
  let dkActive = erGlobal;
  let tCu = getTotalCopperMils(globalOpts) || 1.4;
  let targetDielectricIdx = 1;

  if (isStripline) {
    // Pick first inner Signal layer sandwiched between two dielectrics
    const innerSigIdx = layers.findIndex(
      (l, idx) => idx > 1 && idx < layers.length - 2 && l.type === 'Signal'
    );
    const sigIdx = innerSigIdx > 0 ? innerSigIdx : Math.min(2, layers.length - 2);
    const above = layers[sigIdx - 1];
    const below = layers[sigIdx + 1];
    h1 = clampPos(above?.thicknessMils ?? 5.0, 1.0);
    h2 = clampPos(below?.thicknessMils ?? h1, 1.0);
    dkActive = 0.5 * ((above?.er || erGlobal) + (below?.er || erGlobal));
    tCu = clampPos(layers[sigIdx]?.thicknessMils ?? 0.7, 0.35);
    targetDielectricIdx = Math.max(1, sigIdx - 1);
  } else {
    // Outer Microstrip on L1 over Prepreg 1-2
    const topDiel = layers[1];
    h1 = clampPos(topDiel?.thicknessMils ?? 4.8, 1.0);
    h2 = h1;
    dkActive = clampPos(topDiel?.er ?? erGlobal, 1.05);
    tCu = clampPos(layers[0]?.thicknessMils ?? 1.4, 0.5);
    targetDielectricIdx = 1;
  }

  // Optional explicit prepreg height override (used by parametric sweep & quick override input)
  if (Number.isFinite(inputs.prepregHeightMils) && inputs.prepregHeightMils > 0) {
    const ratio = h2 / Math.max(0.5, h1);
    h1 = clampPos(inputs.prepregHeightMils, 1.0);
    h2 = isStripline ? h1 * ratio : h1;
  }

  let solvedW = clampPos(inputs.initialWidthMils ?? inputs.widthMils ?? 5.5, 2.0);
  let solvedS = clampPos(inputs.initialSpacingMils ?? inputs.spacingMils ?? 7.0, 2.5);
  let solvedH1 = h1;
  let solvedH2 = h2;
  let achievable = true;
  let solverMethod = 'Bisection';

  const W_BOUNDS = [2.5, 120.0];
  const S_BOUNDS = [3.0, 80.0];
  const H_BOUNDS = [2.0, 65.0];

  if (optimizeTarget === 'Spacing (S)' && isDiff) {
    const sol = bisectSolve(
      (s) =>
        evalTransmissionImpedance({
          lineType,
          W: solvedW,
          S: s,
          H1: solvedH1,
          H2: solvedH2,
          T: tCu,
          er: dkActive,
          freqMHz,
          etchFactor,
        }).z,
      targetImpedance,
      S_BOUNDS[0],
      S_BOUNDS[1]
    );
    solvedS = sol.x;
    achievable = sol.achievable;
  } else if (optimizeTarget === 'Prepreg (H)') {
    const ratioH2 = solvedH2 / Math.max(0.5, solvedH1);
    const sol = bisectSolve(
      (h) =>
        evalTransmissionImpedance({
          lineType,
          W: solvedW,
          S: solvedS,
          H1: h,
          H2: isStripline ? h * ratioH2 : h,
          T: tCu,
          er: dkActive,
          freqMHz,
          etchFactor,
        }).z,
      targetImpedance,
      H_BOUNDS[0],
      H_BOUNDS[1]
    );
    solvedH1 = sol.x;
    solvedH2 = isStripline ? sol.x * ratioH2 : sol.x;
    achievable = sol.achievable;
  } else if (optimizeTarget === 'Auto (W+S)' && isDiff) {
    solverMethod = 'Nelder-Mead 2D';
    const nm = nelderMead2D(
      (w, s) => {
        const z = evalTransmissionImpedance({
          lineType,
          W: w,
          S: s,
          H1: solvedH1,
          H2: solvedH2,
          T: tCu,
          er: dkActive,
          freqMHz,
          etchFactor,
        }).z;
        const relErr = (z - targetImpedance) / targetImpedance;
        // Soft regularization encouraging manufacturable S ≈ 1.25 * W
        const geomReg = 0.0008 * ((s / Math.max(1, w) - 1.25) ** 2);
        return relErr * relErr + geomReg;
      },
      solvedW,
      solvedS,
      { xMin: W_BOUNDS[0], xMax: W_BOUNDS[1], yMin: S_BOUNDS[0], yMax: S_BOUNDS[1] }
    );
    solvedW = nm.x;
    solvedS = nm.y;
    const zCheck = evalTransmissionImpedance({
      lineType,
      W: solvedW,
      S: solvedS,
      H1: solvedH1,
      H2: solvedH2,
      T: tCu,
      er: dkActive,
      freqMHz,
      etchFactor,
    }).z;
    achievable = Math.abs(zCheck - targetImpedance) / targetImpedance <= Math.max(tolerancePct / 100, 0.02);
  } else {
    // Default: bisect Trace Width W (monotonic decreasing Z(W))
    const sol = bisectSolve(
      (w) =>
        evalTransmissionImpedance({
          lineType,
          W: w,
          S: solvedS,
          H1: solvedH1,
          H2: solvedH2,
          T: tCu,
          er: dkActive,
          freqMHz,
          etchFactor,
        }).z,
      targetImpedance,
      W_BOUNDS[0],
      W_BOUNDS[1]
    );
    solvedW = sol.x;
    achievable = sol.achievable;
  }

  const finalEval = evalTransmissionImpedance({
    lineType,
    W: solvedW,
    S: solvedS,
    H1: solvedH1,
    H2: solvedH2,
    T: tCu,
    er: dkActive,
    freqMHz,
    etchFactor,
  });

  const rectEval =
    etchFactor > 0
      ? evalTransmissionImpedance({
          lineType,
          W: solvedW,
          S: solvedS,
          H1: solvedH1,
          H2: solvedH2,
          T: tCu,
          er: dkActive,
          freqMHz,
          etchFactor: 0,
        })
      : finalEval;

  const etchInfo = {
    ...finalEval.etch,
    zNoEtch: rectEval.z,
    deltaZEtchOhms: finalEval.z - rectEval.z,
  };

  const h2RatioFinal = solvedH2 / Math.max(0.5, solvedH1);
  const tolerance3Sigma = computeImpedanceTolerance3Sigma(
    (p) =>
      evalTransmissionImpedance({
        lineType,
        W: p.W,
        S: isDiff ? p.S : solvedS,
        H1: p.H,
        H2: isStripline ? p.H * h2RatioFinal : p.H,
        T: p.T,
        er: p.er,
        freqMHz,
        etchFactor,
      }).z,
    isDiff
      ? { W: solvedW, S: solvedS, H: solvedH1, er: dkActive, T: tCu }
      : { W: solvedW, H: solvedH1, er: dkActive, T: tCu },
    inputs
  );

  const solvedImpedance = finalEval.z;
  const errorPct = ((solvedImpedance - targetImpedance) / targetImpedance) * 100;
  const withinTolerance = Math.abs(errorPct) <= tolerancePct;

  // Apply solved prepreg thickness symmetrically to target AND mirrored twin dielectric layer (IPC-6012 warp-balanced lamination!)
  const mirrorDielectricIdx = layers.length - 1 - targetDielectricIdx;
  const shouldMirrorDielectric =
    optimizeTarget === 'Prepreg (H)' &&
    mirrorDielectricIdx >= 0 &&
    mirrorDielectricIdx < layers.length &&
    mirrorDielectricIdx !== targetDielectricIdx &&
    layers[mirrorDielectricIdx]?.type === layers[targetDielectricIdx]?.type;

  const previewLayers = layers.map((l, idx) =>
    optimizeTarget === 'Prepreg (H)' &&
    (idx === targetDielectricIdx || (shouldMirrorDielectric && idx === mirrorDielectricIdx))
      ? { ...l, thicknessMils: Number(solvedH1.toFixed(2)) }
      : l
  );

  const symmetry = analyzeStackupSymmetry(previewLayers);
  const symmetryWithSkew = { ...symmetry, skewPct: symmetry.copperBalancePct };
  const copperLayerCount = previewLayers.filter((l) => l.type === 'Signal' || l.type === 'Plane').length;
  const totalThicknessMils = previewLayers.reduce((acc, l) => acc + l.thicknessMils, 0);
  const totalThicknessMm = totalThicknessMils * MIL_TO_MM;

  const warnings = [];
  if (!achievable || !withinTolerance) {
    warnings.push({
      code: 'UNREACHABLE_TARGET_Z',
      severity: 'FAIL',
      message: `Target ${targetImpedance.toFixed(1)} Ω cannot be reached within fab limits (best ${solvedImpedance.toFixed(2)} Ω, err ${errorPct.toFixed(2)}%). Adjust Prepreg H or Er.`,
    });
  }
  if (solvedW < 3.5) {
    warnings.push({
      code: 'FINE_TRACE_WIDTH',
      severity: 'WARN',
      message: `Synthesized width W=${solvedW.toFixed(2)} mils (< 3.5 mils) requires tight HDI etching.`,
    });
  }
  // IPC-6012F (effective Jan 2024): minimum pressed dielectric spacing 65 µm (2.56 mil)
  const thinDielLayers = previewLayers.filter(
    (l) => (l.type === 'Prepreg' || l.type === 'Core') && Number(l.thicknessMils) < 2.56
  );
  if (thinDielLayers.length > 0) {
    warnings.push({
      code: 'IPC6012F_MIN_DIELECTRIC',
      severity: 'WARN',
      message: `${thinDielLayers[0].name} (${thinDielLayers[0].thicknessMils.toFixed(2)} mil / ${(thinDielLayers[0].thicknessMils * 25.4).toFixed(0)} µm) is below IPC-6012F 65 µm (2.56 mil) minimum pressed dielectric.`,
    });
  }
  if (symmetry.warpRisk === 'HIGH') {
    warnings.push({
      code: 'STACKUP_WARP_HIGH',
      severity: 'FAIL',
      message: `High lamination warp risk: ${symmetry.issues[0] || `Cu balance Δ=${symmetry.copperBalancePct.toFixed(1)}%`}`,
    });
  } else if (symmetry.warpRisk === 'MODERATE') {
    warnings.push({
      code: 'STACKUP_ASYMMETRY',
      severity: 'WARN',
      message: `Stackup asymmetry detected (${symmetry.issues.length} mismatch${symmetry.issues.length > 1 ? 'es' : ''}) — rebalance mirrored layers.`,
    });
  }

  let status = 'ok';
  if (!achievable || !withinTolerance || symmetry.warpRisk === 'HIGH') {
    status = 'critical';
  } else if (warnings.length > 0) {
    status = 'warn';
  }

  const statusText = `${lineType}: ${solvedImpedance.toFixed(2)} Ω (err ${errorPct >= 0 ? '+' : ''}${errorPct.toFixed(2)}%) · W=${solvedW.toFixed(2)} mil · Warp ${symmetry.warpRisk}`;

  return {
    lineType,
    isDiff,
    isStripline,
    optimizeTarget,
    solverMethod,
    copperLayerCount,
    targetImpedance,
    tolerancePct,
    solvedImpedance,
    singleEndedZ0: finalEval.z0,
    errorPct,
    achievable,
    withinTolerance,
    solvedWidthMils: solvedW,
    solvedSpacingMils: solvedS,
    solvedHeightMils: solvedH1,
    solvedHeight2Mils: solvedH2,
    copperThicknessMils: tCu,
    erActive: dkActive,
    erEff: finalEval.erEff,
    freqMHz,
    layers: previewLayers,
    targetDielectricIdx,
    totalThicknessMils,
    totalThicknessMm,
    etchInfo,
    tolerance3Sigma,
    symmetry: symmetryWithSkew,
    warnings,
    status,
    statusText,
  };
}
