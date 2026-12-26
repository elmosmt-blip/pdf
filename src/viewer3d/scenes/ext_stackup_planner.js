// ============================================================================
// 3D CAD Scene: Stackup Builder & Impedance Planner (ext-stackup-planner)
// - Solid CAD multi-layer stackup (ZERO hollow clipping planes!)
// - Power-compressed layer heights keep thin Cu & Prepreg crisp beside thick Core
// - Stepped CAD cutaway reveals inner planes, cores & stripline traces cleanly
// - Trapezoidal etched copper traces (W, S) + external non-occluding CAD dimensions
// ============================================================================
import * as THREE from 'three';

function createTrapezoidTraceGeo(wBottom, wTop, h, length) {
  const sh = new THREE.Shape();
  sh.moveTo(-wBottom / 2, 0);
  sh.lineTo(wBottom / 2, 0);
  sh.lineTo(wTop / 2, h);
  sh.lineTo(-wTop / 2, h);
  sh.closePath();
  const geo = new THREE.ExtrudeGeometry(sh, { depth: length, bevelEnabled: false });
  geo.translate(0, 0, -length / 2);
  return geo;
}

export function buildExtStackupPlannerScene(ctx, inputs, res, globalOpts) {
  const isMetric = globalOpts?.units === 'Metric';
  const fmtLen = (mils) =>
    isMetric ? `${(mils * 0.0254).toFixed(3)} mm` : `${Number(mils).toFixed(2)} mils`;

  const layers = res.layers || [];
  const asymSet = new Set(res.symmetry?.asymmetricIndices || []);
  const boardL = 5.8;
  const boardW = 3.8;

  // Power-compressed heights (h^0.52) so 48 mil Core is visually thicker than 4.8 mil Prepreg
  // while every 0.5-1 oz copper & prepreg layer stays crisp, solid, and clearly distinguishable!
  const weights = layers.map((l) => {
    const isCu = l.type === 'Signal' || l.type === 'Plane';
    const raw = Math.max(0.5, l.thicknessMils || 1.4);
    return isCu ? Math.max(0.11, Math.pow(raw, 0.45) * 0.095) : Math.max(0.24, Math.pow(raw, 0.52) * 0.145);
  });
  const sumW = weights.reduce((a, b) => a + b, 0) || 1;
  const targetTotalH = 2.35;
  const layerHeights = weights.map((w) => (w / sumW) * targetTotalH);

  // Active layer where the synthesized trace lives
  const activeTraceLayerIdx = res.isStripline
    ? Math.max(
        1,
        layers.findIndex((l, idx) => idx > 1 && idx < layers.length - 2 && l.type === 'Signal')
      )
    : 0;

  // Solid PBR materials (fully opaque solid blocks -> zero black gaps or hollow faces)
  const mkLayerMat = (type, isAsym) => {
    if (type === 'Signal') {
      return new THREE.MeshStandardMaterial({
        color: '#df823c',
        roughness: 0.25,
        metalness: 0.88,
      });
    }
    if (type === 'Plane') {
      return new THREE.MeshStandardMaterial({
        color: '#a85a26',
        roughness: 0.34,
        metalness: 0.84,
      });
    }
    if (type === 'Prepreg') {
      return new THREE.MeshStandardMaterial({
        color: isAsym ? '#b57b42' : '#96a65e',
        roughness: 0.58,
        metalness: 0.04,
      });
    }
    // Core (FR-4 woven fiberglass core)
    return new THREE.MeshStandardMaterial({
      map: ctx.coreTex,
      color: isAsym ? '#9b643e' : '#6c7e44',
      roughness: 0.68,
      metalness: 0.03,
    });
  };

  let curY = targetTotalH / 2;
  let activeSignalTopY = targetTotalH / 2;
  let activeSignalH = 0.08;
  let activeTraceZFront = boardW / 2;

  layers.forEach((layer, idx) => {
    const h = layerHeights[idx];
    const centerY = curY - h / 2;
    const isAsym = asymSet.has(idx);
    const isCu = layer.type === 'Signal' || layer.type === 'Plane';

    // Stepped CAD Cutaway: upper layers step gently back along Z to reveal inner planes, cores & striplines
    let layerDepth = boardW;
    let centerZ = 0;
    if (ctx.cutaway) {
      if (res.isStripline && idx < activeTraceLayerIdx) {
        // Cut back upper layers cleanly to expose the internal stripline pair!
        const frac = (activeTraceLayerIdx - idx) / Math.max(1, activeTraceLayerIdx);
        layerDepth = boardW * (0.48 + (1 - frac) * 0.18);
        centerZ = -(boardW - layerDepth) / 2;
      } else {
        // Gentle architectural stair-step cutaway across full stackup
        const stepDepth = Math.min(0.11, 0.72 / Math.max(4, layers.length));
        const trim = Math.max(0, (layers.length - 1 - idx) * stepDepth * 0.45);
        layerDepth = Math.max(boardW * 0.62, boardW - trim);
        centerZ = -(boardW - layerDepth) / 2;
      }
    }

    const zFront = centerZ + layerDepth / 2;

    if (idx === activeTraceLayerIdx) {
      activeSignalTopY = curY;
      activeSignalH = h;
      activeTraceZFront = zFront;
    }

    // Outer L1 signal layer is represented by explicit etched trace(s) + subtle soldermask surround
    const isOuterTraceLayer = !res.isStripline && idx === 0;
    if (isOuterTraceLayer) {
      // Subtle translucent green LPI soldermask coat flanking the trace channel
      const maskH = Math.max(0.032, h * 0.55);
      const maskMat = new THREE.MeshPhysicalMaterial({
        color: '#1b6b3b',
        roughness: 0.42,
        clearcoat: 0.25,
        transparent: true,
        opacity: 0.88,
      });
      const mask = ctx.addMesh(
        new THREE.BoxGeometry(boardL, maskH, layerDepth),
        maskMat,
        [0, curY - h + maskH / 2, centerZ],
        [0, 0, 0],
        true,
        true
      );
      mask.userData.probe = {
        label: 'LPI Solder Mask (Top)',
        value: `Over ${layer.name} · ${layer.cuOz} oz Cu`,
      };
    } else {
      // Solid monolithic layer block + hairline bevel seam
      const mat = mkLayerMat(layer.type, isAsym);
      const m = ctx.addMesh(
        new THREE.BoxGeometry(boardL, h * 0.985, layerDepth),
        mat,
        [0, centerY, centerZ],
        [0, 0, 0],
        true,
        true
      );
      m.userData.probe = {
        label: `${layer.name} (${layer.type})`,
        value: isCu
          ? `${layer.cuOz} oz (${fmtLen(layer.thicknessMils)})${isAsym ? ' · ASYMMETRIC' : ''}`
          : `${fmtLen(layer.thicknessMils)} · Er=${layer.er} · tanδ=${layer.tanD}${isAsym ? ' · ASYMMETRIC' : ''}`,
      };

      // Subtle architectural front-edge hairline for crisp layer delineation
      const edgeCol = isAsym ? '#f44336' : isCu ? '#f3b06b' : 'rgba(200,215,230,0.45)';
      const x0 = -boardL / 2;
      const x1 = boardL / 2;
      const y0 = centerY - h * 0.49;
      const y1 = centerY + h * 0.49;
      ctx.addLineSegments(
        [
          new THREE.Vector3(x0, y0, zFront + 0.008), new THREE.Vector3(x1, y0, zFront + 0.008),
          new THREE.Vector3(x0, y1, zFront + 0.008), new THREE.Vector3(x1, y1, zFront + 0.008),
          ...(isAsym
            ? [
                new THREE.Vector3(x0, y0, zFront + 0.008), new THREE.Vector3(x0, y1, zFront + 0.008),
                new THREE.Vector3(x1, y0, zFront + 0.008), new THREE.Vector3(x1, y1, zFront + 0.008),
              ]
            : []),
        ],
        isAsym ? '#f44336' : isCu ? '#f0a75f' : '#8ea0b5',
        isAsym ? 0.95 : 0.28
      );
    }

    curY -= h;
  });

  // Centerline symmetry datum line across front face (y = 0)
  const zDatum = boardW / 2 + 0.12;
  const dashPts = [];
  for (let x = -boardL / 2 - 0.35; x < boardL / 2 + 0.35; x += 0.32) {
    dashPts.push(
      new THREE.Vector3(x, 0, zDatum),
      new THREE.Vector3(Math.min(boardL / 2 + 0.35, x + 0.18), 0, zDatum)
    );
  }
  ctx.addLineSegments(dashPts, res.symmetry?.isSymmetric ? '#53d1cc' : '#f6c343', 0.6);

  // Synthesized Target Trace / Differential Pair with Realistic Etched Trapezoidal Profile
  const wVis = Math.min(0.88, Math.max(0.2, (res.solvedWidthMils || 6) * 0.044));
  const sVis = Math.min(0.95, Math.max(0.2, (res.solvedSpacingMils || 7) * 0.044));
  const traceH = Math.max(0.085, activeSignalH * 0.95);
  const traceBaseY = res.isStripline ? activeSignalTopY - activeSignalH : targetTotalH / 2 - activeSignalH * 0.45;
  const traceLen = res.isStripline ? boardW * 0.92 : Math.max(boardW * 0.72, activeTraceZFront + boardW / 2 - 0.06);
  const traceCenterZ = activeTraceZFront - traceLen / 2 - 0.02;

  const traceOffsets = res.isDiff ? [-(wVis + sVis) / 2, +(wVis + sVis) / 2] : [0];
  traceOffsets.forEach((ox, idx) => {
    const trapGeo = createTrapezoidTraceGeo(wVis, wVis * 0.86, traceH, traceLen);
    const m = ctx.addMesh(trapGeo, ctx.mats.copper, [ox, traceBaseY, traceCenterZ]);
    m.userData.probe = {
      label: res.isDiff ? `Diff Pair Trace ${idx === 0 ? 'D+' : 'D−'}` : 'Controlled-Z Trace',
      value: `W=${fmtLen(res.solvedWidthMils)}${res.isDiff ? ` · S=${fmtLen(res.solvedSpacingMils)}` : ''} · ${res.solvedImpedance.toFixed(2)} Ω`,
    };
    // ENIG launch pads at front edge
    const pad = ctx.addMesh(
      new THREE.BoxGeometry(wVis * 1.12, traceH * 1.05, 0.3),
      ctx.mats.gold,
      [ox, traceBaseY + traceH / 2, activeTraceZFront - 0.17]
    );
    pad.userData.probe = m.userData.probe;
  });

  // Subtle E-field flux arcs around target pair when Fields ON
  if (ctx.showFields) {
    const fy = traceBaseY + traceH;
    const zSlices = [-1.0, -0.1, 0.75].filter((z) => z < activeTraceZFront - 0.3);
    for (const zf of zSlices) {
      if (res.isDiff) {
        ctx.addCurvedFieldLine(
          [
            new THREE.Vector3(traceOffsets[0], fy, zf),
            new THREE.Vector3(0, fy + 0.36, zf),
            new THREE.Vector3(traceOffsets[1], fy, zf),
          ],
          '#53d1cc',
          0.62,
          0.013
        );
      } else {
        ctx.addCurvedFieldLine(
          [
            new THREE.Vector3(-wVis * 0.7, fy, zf),
            new THREE.Vector3(0, fy + 0.3, zf),
            new THREE.Vector3(wVis * 0.7, fy, zf),
          ],
          '#53d1cc',
          0.55,
          0.012
        );
      }
    }
  }

  // External Non-Occluding CAD Dimensions (projected cleanly forward & right of the stackup!)
  const zDimW = boardW / 2 + 0.58;
  const tx0 = traceOffsets[0];
  // Witness rays from trace edges out to front dimension plane
  ctx.addLineSegments(
    [
      new THREE.Vector3(tx0 - wVis / 2, traceBaseY + traceH, activeTraceZFront),
      new THREE.Vector3(tx0 - wVis / 2, traceBaseY + traceH, zDimW + 0.08),
      new THREE.Vector3(tx0 + wVis / 2, traceBaseY + traceH, activeTraceZFront),
      new THREE.Vector3(tx0 + wVis / 2, traceBaseY + traceH, zDimW + 0.08),
    ],
    '#8ea0b5',
    0.45
  );
  ctx.addCadDimension(
    [tx0 - wVis / 2, traceBaseY + traceH, zDimW],
    [tx0 + wVis / 2, traceBaseY + traceH, zDimW],
    `W = ${fmtLen(res.solvedWidthMils)}`,
    [-0.45, 0.22, 0.14]
  );

  if (res.isDiff) {
    const zDimS = boardW / 2 + 1.02;
    ctx.addLineSegments(
      [
        new THREE.Vector3(traceOffsets[0] + wVis / 2, traceBaseY + traceH, activeTraceZFront),
        new THREE.Vector3(traceOffsets[0] + wVis / 2, traceBaseY + traceH, zDimS + 0.08),
        new THREE.Vector3(traceOffsets[1] - wVis / 2, traceBaseY + traceH, activeTraceZFront),
        new THREE.Vector3(traceOffsets[1] - wVis / 2, traceBaseY + traceH, zDimS + 0.08),
      ],
      '#8ea0b5',
      0.42
    );
    ctx.addCadDimension(
      [traceOffsets[0] + wVis / 2, traceBaseY + traceH, zDimS],
      [traceOffsets[1] - wVis / 2, traceBaseY + traceH, zDimS],
      `S = ${fmtLen(res.solvedSpacingMils)}`,
      [0.52, 0.18, 0.16]
    );
  }

  // Stackup Total Thickness on far-right witness column
  const xDimH = boardL / 2 + 0.48;
  ctx.addLineSegments(
    [
      new THREE.Vector3(boardL / 2, targetTotalH / 2, zDatum - 0.1),
      new THREE.Vector3(xDimH + 0.1, targetTotalH / 2, zDatum - 0.1),
      new THREE.Vector3(boardL / 2, -targetTotalH / 2, zDatum - 0.1),
      new THREE.Vector3(xDimH + 0.1, -targetTotalH / 2, zDatum - 0.1),
    ],
    '#8ea0b5',
    0.45
  );
  ctx.addCadDimension(
    [xDimH, -targetTotalH / 2, zDatum - 0.1],
    [xDimH, targetTotalH / 2, zDatum - 0.1],
    `H = ${fmtLen(res.totalThicknessMils)}`,
    [0.72, 0, 0]
  );

  return { pos: [4.5, 3.2, 6.2], target: [0.15, -0.05, 0.15] };
}
