// ============================================================================
// 3D CAD Scene: Solder Mask & Annular Ring DFM Check (ext-dfm-mask-ring)
// - 100% Solid CAD half-section geometry when Cutaway ON (strictly z <= 0,
//   ZERO hollow clipping, ZERO +Z protrusion, ZERO Z-fighting!)
// - Left zone: SMD footprint (0603/0402/0201/01005), copper + ENIG pads,
//   mask-color-accurate LPI solder mask & physical Mask Web Dam, concave
//   parabolic reflow solder fillets, and multi-material ceramic chip
// - Right zone: Truly drilled FR-4 + inner plane anti-pad + capped solid
//   half-sectioned PTH/Via copper barrel + ENIG annular rings + exact
//   semicircular solder mask opening
// - Non-occluding CAD dimensions, showFields DFM overlay & exact hover-probes
// ============================================================================
import * as THREE from 'three';

const MASK_COLOR_HEX = {
  Green: '#1b6d3c',
  Blue: '#1c4d8f',
  Red: '#9e2626',
  Black: '#20262e',
  'Matte Black': '#171c22',
  White: '#cfd6df',
};

function createConcaveFilletGeo(wX, hY, depthZ, flipX = false) {
  const sh = new THREE.Shape();
  if (!flipX) {
    sh.moveTo(0, 0);
    sh.lineTo(wX, 0);
    sh.lineTo(wX, hY);
    sh.quadraticCurveTo(wX * 0.48, hY * 0.28, 0, 0.025);
    sh.closePath();
  } else {
    sh.moveTo(0, 0);
    sh.lineTo(wX, 0);
    sh.lineTo(wX, 0.025);
    sh.quadraticCurveTo(wX * 0.52, hY * 0.28, 0, hY);
    sh.closePath();
  }
  const geo = new THREE.ExtrudeGeometry(sh, { depth: depthZ, bevelEnabled: false, curveSegments: 14 });
  geo.translate(-wX / 2, 0, -depthZ / 2);
  return geo;
}

/**
 * Builds a solid horizontal slab spanning x ∈ [xMin, xMax], z ∈ [zBack, zFront],
 * extruded upward from yBase by height h, with an exact circular drill hole
 * (full mode) or exact semicircular notch along z = 0 (cutaway mode) centered
 * at (holeX, 0) of radius holeR.
 *
 * Orientation proof: Shape lies in (x, y); rotateX(-PI/2) maps (x, y, z_ext) -> (x, +z_ext, -y).
 * Therefore y = -z_world, so y ∈ [-zFront, -zBack] maps strictly to z_world ∈ [zBack, zFront].
 * In cutaway (zFront = 0), y ∈ [0, -zBack] maps strictly to z_world ∈ [zBack, 0] (z <= 0).
 */
function createDrilledSlabGeo(xMin, xMax, zBack, zFront, h, holeX, holeR, cutaway) {
  const yMin = -zFront; // 0 when cutaway
  const yMax = -zBack;  // +fullW/2
  const r = Math.min(holeR, (xMax - holeX) - 0.04, (holeX - xMin) - 0.04, yMax - 0.06);
  const sh = new THREE.Shape();

  if (cutaway) {
    sh.moveTo(xMin, 0);
    if (r > 0.02 && holeX - r > xMin + 0.01 && holeX + r < xMax - 0.01) {
      sh.lineTo(holeX - r, 0);
      // Clockwise arc through y > 0 -> maps to z_world = -y < 0
      sh.absarc(holeX, 0, r, Math.PI, 0, true);
    }
    sh.lineTo(xMax, 0);
    sh.lineTo(xMax, yMax);
    sh.lineTo(xMin, yMax);
    sh.closePath();
  } else {
    sh.moveTo(xMin, yMin);
    sh.lineTo(xMax, yMin);
    sh.lineTo(xMax, yMax);
    sh.lineTo(xMin, yMax);
    sh.closePath();
    if (r > 0.02 && holeX - r > xMin + 0.01 && holeX + r < xMax - 0.01) {
      const hole = new THREE.Path();
      hole.absarc(holeX, 0, r, 0, Math.PI * 2, true);
      sh.holes.push(hole);
    }
  }

  const geo = new THREE.ExtrudeGeometry(sh, { depth: h, bevelEnabled: false, curveSegments: 36 });
  geo.rotateX(-Math.PI / 2);
  return geo;
}

export function buildExtDfmMaskRingScene(ctx, inputs, res, globalOpts) {
  const isMetric = globalOpts?.units === 'Metric';
  const fmtPair = (mils) =>
    isMetric
      ? `${(mils * 25.4).toFixed(0)} µm (${Number(mils).toFixed(2)} mil)`
      : `${Number(mils).toFixed(2)} mils (${(mils * 25.4).toFixed(0)} µm)`;

  // Compact, bold CAD specimen proportions for strong viewport fill in both Full & Cutaway
  const fullW = 3.2;
  const boardL = 5.0;
  const boardH = 1.24;
  const topY = boardH / 2;
  const botY = -boardH / 2;
  const zBack = -fullW / 2;
  const zFront = ctx.cutaway ? 0 : fullW / 2;

  // Right-zone PTH coordinates (computed early so FR-4 + planes are genuinely drilled!)
  const viaX = 1.36;
  const viaScale = 0.042;
  const drillR = Math.min(0.46, Math.max(0.18, ((res.drillMils || 12) / 2) * viaScale));
  const padR = Math.min(0.8, Math.max(0.22, ((res.padMils || 24) / 2) * viaScale));
  const barrelThick = 0.058;
  const outerPadR = Math.max(padR, drillR + barrelThick + 0.015);
  const maskOpenR = Math.min(
    0.98,
    outerPadR + Math.max(0.035, (res.maskExpansionMils || 2) * viaScale)
  );
  const antiPadR = Math.min(1.0, drillR + barrelThick + 0.22);

  // Truly drilled 4-layer FR-4 upper + lower cores straddling the inner reference plane
  // (eliminates any coplanar front-face Z-fighting in cutaway mode!)
  const fr4Mat = new THREE.MeshStandardMaterial({
    map: ctx.coreTex,
    color: '#6e7e46',
    roughness: 0.66,
    metalness: 0.03,
  });
  const planeH = 0.048;
  const halfCoreH = (boardH - planeH) / 2;
  const upperCoreGeo = createDrilledSlabGeo(
    -boardL / 2,
    boardL / 2,
    zBack,
    zFront,
    halfCoreH,
    viaX,
    drillR + barrelThick,
    ctx.cutaway
  );
  const sub = ctx.addMesh(upperCoreGeo, fr4Mat, [0, planeH / 2, 0]);
  const lowerCoreGeo = createDrilledSlabGeo(
    -boardL / 2,
    boardL / 2,
    zBack,
    zFront,
    halfCoreH,
    viaX,
    drillR + barrelThick,
    ctx.cutaway
  );
  ctx.addMesh(lowerCoreGeo, fr4Mat, [0, botY, 0]);
  sub.userData.probe = {
    label: `FR-4 PCB Substrate (${res.ipcStandard || `IPC Class ${res.ipcClass}`})`,
    value: `Min AR ${fmtPair(res.minAnnularRingMils)} · Min Web ${fmtPair(res.minMaskWebMils)}`,
  };

  // Truly drilled internal reference plane (crisp copper seam + anti-pad clearance around PTH barrel)
  const midPlaneGeo = createDrilledSlabGeo(
    -boardL / 2,
    boardL / 2,
    zBack,
    zFront,
    planeH,
    viaX,
    antiPadR,
    ctx.cutaway
  );
  const midPlane = ctx.addMesh(midPlaneGeo, ctx.mats.copperDark, [0, -planeH / 2, 0]);
  midPlane.userData.probe = {
    label: 'Inner Copper Reference Plane (Anti-Pad Clearance)',
    value: `Anti-pad Ø${fmtPair((res.drillMils || 12) + 16)} around PTH barrel`,
  };

  // Resin/prepreg ring filling the anti-pad dielectric void between barrel and inner plane
  const antiPadFillGeo = (() => {
    const sh = new THREE.Shape();
    const rOut = Math.max(drillR + barrelThick + 0.02, antiPadR);
    const rIn = drillR + barrelThick;
    if (ctx.cutaway) {
      sh.absarc(0, 0, rOut, 0, Math.PI, false);
      sh.absarc(0, 0, rIn, Math.PI, 0, true);
      sh.closePath();
    } else {
      sh.absarc(0, 0, rOut, 0, Math.PI * 2, false);
      const hole = new THREE.Path();
      hole.absarc(0, 0, rIn, 0, Math.PI * 2, true);
      sh.holes.push(hole);
    }
    const g = new THREE.ExtrudeGeometry(sh, { depth: planeH, bevelEnabled: false, curveSegments: 36 });
    g.rotateX(-Math.PI / 2);
    return g;
  })();
  ctx.addMesh(antiPadFillGeo, fr4Mat, [viaX, -planeH / 2, 0]);

  // Truly drilled bottom solid copper ground plane
  const botPlaneGeo = createDrilledSlabGeo(
    -boardL / 2,
    boardL / 2,
    zBack,
    zFront,
    0.068,
    viaX,
    outerPadR + 0.14,
    ctx.cutaway
  );
  ctx.addMesh(botPlaneGeo, ctx.mats.copperDark, [0, botY - 0.068, 0]);

  const maskHex = MASK_COLOR_HEX[inputs?.maskColor || res.maskColor] || '#1b6d3c';
  const maskMat = new THREE.MeshPhysicalMaterial({
    color: maskHex,
    roughness: inputs?.maskColor === 'Matte Black' ? 0.62 : 0.34,
    metalness: 0.04,
    clearcoat: inputs?.maskColor === 'Matte Black' ? 0.1 : 0.42,
  });
  const solderMat = new THREE.MeshStandardMaterial({
    color: '#d2dae3',
    roughness: 0.19,
    metalness: 0.94,
  });

  // Helper to clip any symmetric Z span [-halfZ, +halfZ] strictly to z ∈ [zBack, zFront]
  const zSlice = (halfZ) => {
    const z0 = Math.max(zBack, -halfZ);
    const z1 = Math.min(zFront, halfZ);
    const d = Math.max(0.02, z1 - z0);
    return { d, cz: (z0 + z1) / 2 };
  };

  // ==========================================================================
  // ZONE 1 (LEFT, x = -1.06): SMD Pads + Mask Web Dam + Concave Fillets + Chip
  // ==========================================================================
  const smdX = -1.06;
  const scaleSmd = 0.044;
  const padL = Math.min(0.94, Math.max(0.42, (res.smdPadLengthMils || 24) * scaleSmd));
  const padW = Math.min(1.2, Math.max(0.44, (res.smdPadWidthMils || 22) * scaleSmd));
  const smdGapMils = res.smdPadGapMils ?? res.padToPadGapMils ?? 12;
  const gapVis = Math.min(0.82, Math.max(0.16, smdGapMils * scaleSmd));
  const expVis = Math.min(gapVis * 0.62, Math.max(0.02, (res.maskExpansionMils || 2) * scaleSmd));
  const webVis = Math.max(0, gapVis - 2 * expVis);

  const leftPadX = smdX - gapVis / 2 - padL / 2;
  const rightPadX = smdX + gapVis / 2 + padL / 2;
  const cuH = 0.064;
  const enigH = 0.018;
  const maskH = 0.056;

  const padZ = zSlice(padW / 2);

  // Left & Right Copper + ENIG SMD Pads (strictly z <= 0 in cutaway!)
  const padLMesh = ctx.addMesh(
    new THREE.BoxGeometry(padL, cuH, padZ.d),
    ctx.mats.copper,
    [leftPadX, topY + cuH / 2, padZ.cz]
  );
  ctx.addMesh(
    new THREE.BoxGeometry(padL, enigH, padZ.d),
    ctx.mats.gold,
    [leftPadX, topY + cuH + enigH / 2, padZ.cz]
  );
  padLMesh.userData.probe = {
    label: `SMD ${res.smdPackage} Pad 1 (Left)`,
    value: `${fmtPair(res.smdPadLengthMils)} × ${fmtPair(res.smdPadWidthMils)}`,
  };

  const padRMesh = ctx.addMesh(
    new THREE.BoxGeometry(padL, cuH, padZ.d),
    ctx.mats.copper,
    [rightPadX, topY + cuH / 2, padZ.cz]
  );
  ctx.addMesh(
    new THREE.BoxGeometry(padL, enigH, padZ.d),
    ctx.mats.gold,
    [rightPadX, topY + cuH + enigH / 2, padZ.cz]
  );
  padRMesh.userData.probe = {
    label: `SMD ${res.smdPackage} Pad 2 (Right)`,
    value: `Thermal Imbalance ${res.padImbalancePct}% · Tombstone Risk ${res.tombstoneRiskPct}%`,
  };

  // Thermal copper pour asymmetry on Right pad vs thin trace on Left pad (clamped strictly inside board edge!)
  const traceZ = zSlice(0.085);
  const availLeft = Math.max(0, leftPadX - padL / 2 - (-boardL / 2 + 0.06));
  const traceLenL = Math.min(0.36, availLeft);
  if (traceLenL > 0.03) {
    ctx.addMesh(
      new THREE.BoxGeometry(traceLenL, cuH * 0.72, traceZ.d),
      ctx.mats.copper,
      [leftPadX - padL / 2 - traceLenL / 2, topY + cuH * 0.36, traceZ.cz]
    );
  }
  const pourHalfW =
    res.padImbalancePct > 10
      ? padW * Math.min(0.92, 0.2 + res.padImbalancePct / 115)
      : 0.085;
  const pourZ = zSlice(pourHalfW);
  const availRight = Math.max(0.04, 0.22 - (rightPadX + padL / 2));
  const pourLenR = Math.min(0.38, availRight);
  const pour = ctx.addMesh(
    new THREE.BoxGeometry(pourLenR, cuH * 0.72, pourZ.d),
    ctx.mats.copper,
    [rightPadX + padL / 2 + pourLenR / 2, topY + cuH * 0.36, pourZ.cz]
  );
  pour.userData.probe = {
    label: 'Pad 2 Copper Entry / Thermal Pour',
    value: `Imbalance ${res.padImbalancePct}% (${res.padImbalancePct > 25 ? 'Add thermal relief' : 'Balanced'})`,
  };

  // Solid LPI Solder Mask surround around SMD zone (strictly z <= 0 in cutaway!)
  const openHalfZ = padW / 2 + expVis;
  const smdZoneLeft = -boardL / 2;
  const smdZoneRight = 0.20;
  const smdZoneW = smdZoneRight - smdZoneLeft;
  const smdZoneCX = (smdZoneLeft + smdZoneRight) / 2;

  const backStripD = Math.max(0.06, -openHalfZ - zBack);
  ctx.addMesh(
    new THREE.BoxGeometry(smdZoneW, maskH, backStripD),
    maskMat,
    [smdZoneCX, topY + maskH / 2, zBack + backStripD / 2]
  );
  if (!ctx.cutaway && zFront > openHalfZ + 0.04) {
    const frontStripD = zFront - openHalfZ;
    ctx.addMesh(
      new THREE.BoxGeometry(smdZoneW, maskH, frontStripD),
      maskMat,
      [smdZoneCX, topY + maskH / 2, openHalfZ + frontStripD / 2]
    );
  }
  const openZ = zSlice(openHalfZ);
  const leftOpenEdge = leftPadX - padL / 2 - expVis;
  if (leftOpenEdge > smdZoneLeft + 0.04) {
    const w = leftOpenEdge - smdZoneLeft;
    ctx.addMesh(
      new THREE.BoxGeometry(w, maskH, openZ.d),
      maskMat,
      [smdZoneLeft + w / 2, topY + maskH / 2, openZ.cz]
    );
  }
  const rightOpenEdge = rightPadX + padL / 2 + expVis;
  if (smdZoneRight > rightOpenEdge + 0.04) {
    const w = smdZoneRight - rightOpenEdge;
    ctx.addMesh(
      new THREE.BoxGeometry(w, maskH, openZ.d),
      maskMat,
      [rightOpenEdge + w / 2, topY + maskH / 2, openZ.cz]
    );
  }

  // Physical Solder Mask Web (Dam) between the two SMD pads
  const webCheck = res.checks.find((c) => c.id === 'mask-web');
  const bridgeCheck = res.checks.find((c) => c.id === 'solder-bridging');
  const smdWebMils = res.smdMaskWebMils ?? res.maskWebMils;
  if (webVis > 0.015) {
    const webColor =
      webCheck?.status === 'FAIL'
        ? '#b83227'
        : webCheck?.status === 'WARN'
        ? '#9e8f24'
        : '#1f8a4c';
    const webMat = new THREE.MeshPhysicalMaterial({
      color: webColor,
      roughness: 0.34,
      clearcoat: 0.38,
    });
    const webMesh = ctx.addMesh(
      new THREE.BoxGeometry(webVis, maskH * 1.18, openZ.d),
      webMat,
      [smdX, topY + maskH * 0.59, openZ.cz]
    );
    webMesh.userData.probe = {
      label: `Solder Mask Web Dam (${webCheck?.status || 'OK'})`,
      value: `SMD Web ${fmtPair(smdWebMils)} · Via Web ${fmtPair(res.maskWebMils)} (min ${fmtPair(res.minMaskWebMils)})`,
    };
  } else {
    const gapProbe = ctx.addMesh(
      new THREE.BoxGeometry(Math.max(0.14, gapVis), 0.03, openZ.d),
      new THREE.MeshBasicMaterial({ color: '#f44336', transparent: true, opacity: 0.28 }),
      [smdX, topY + 0.016, openZ.cz],
      [0, 0, 0],
      false
    );
    gapProbe.userData.probe = {
      label: 'Missing Solder Mask Dam (Gang-Opened)',
      value: `Web=${fmtPair(smdWebMils)} · Gap=${fmtPair(smdGapMils)} · Bridging ${res.bridgingRiskPct}%`,
    };
  }

  // Status contour around problematic SMD gap when WARN or FAIL
  if (webCheck?.status !== 'OK' || bridgeCheck?.status !== 'OK') {
    const col = webCheck?.status === 'FAIL' || bridgeCheck?.status === 'FAIL' ? '#f44336' : '#f6c343';
    const x0 = smdX - gapVis / 2;
    const x1 = smdX + gapVis / 2;
    const z0 = Math.max(zBack, -padW / 2);
    const z1 = Math.min(zFront, padW / 2);
    const yC = topY + cuH + enigH + 0.012;
    ctx.addLineSegments(
      [
        new THREE.Vector3(x0, yC, z0), new THREE.Vector3(x1, yC, z0),
        new THREE.Vector3(x1, yC, z0), new THREE.Vector3(x1, yC, z1),
        new THREE.Vector3(x1, yC, z1), new THREE.Vector3(x0, yC, z1),
        new THREE.Vector3(x0, yC, z1), new THREE.Vector3(x0, yC, z0),
      ],
      col,
      0.88
    );
  }

  // Realistic Multi-Material Ceramic SMD Chip + Concave Parabolic Reflow Solder Fillets
  const bodyL = Math.min(1.68, Math.max(0.76, (res.smdPreset?.bodyLenMils || 39.4) * scaleSmd));
  const bodyW = Math.min(0.96, Math.max(0.42, (res.smdPreset?.bodyWidthMils || 19.7) * scaleSmd));
  const bodyH = Math.min(0.56, Math.max(0.32, bodyW * 0.66));
  const chipZ = zSlice(bodyW / 2);

  const filletW = Math.max(0.16, padL * 0.46);
  const filletH = bodyH * 0.8;
  const fLGeo = createConcaveFilletGeo(filletW, filletH, chipZ.d * 0.96, false);
  const fRGeo = createConcaveFilletGeo(filletW, filletH, chipZ.d * 0.96, true);
  const fL = ctx.addMesh(fLGeo, solderMat, [smdX - bodyL / 2 - filletW / 2 + 0.04, topY + cuH + enigH, chipZ.cz]);
  fL.userData.probe = {
    label: 'Reflow Solder Fillet (Pad 1)',
    value: `SMD Gap ${fmtPair(smdGapMils)} · Bridging Risk ${res.bridgingRiskPct}%`,
  };
  ctx.addMesh(fRGeo, solderMat, [smdX + bodyL / 2 + filletW / 2 - 0.04, topY + cuH + enigH, chipZ.cz]);

  // Thin reflowed solder bed under component end-caps
  ctx.addMesh(
    new THREE.BoxGeometry(padL * 0.62, 0.042, chipZ.d * 0.94),
    solderMat,
    [leftPadX + padL * 0.12, topY + cuH + enigH + 0.021, chipZ.cz]
  );
  ctx.addMesh(
    new THREE.BoxGeometry(padL * 0.62, 0.042, chipZ.d * 0.94),
    solderMat,
    [rightPadX - padL * 0.12, topY + cuH + enigH + 0.021, chipZ.cz]
  );

  // Solid half-sectioned SMD Chip Component (Al2O3 core + resistive glaze + Ni/Sn end-caps)
  const tombTilt = res.tombstoneRiskPct >= 55 ? Math.min(0.52, (res.tombstoneRiskPct - 45) * 0.0085) : 0;
  const chipGroup = new THREE.Group();
  chipGroup.position.set(smdX - bodyL / 2, topY + cuH + enigH + 0.042, chipZ.cz);
  chipGroup.rotation.z = tombTilt;

  const aluminaMat = new THREE.MeshStandardMaterial({ color: '#dce0e6', roughness: 0.42, metalness: 0.05 });
  const glazeMat = new THREE.MeshStandardMaterial({ color: '#1b212a', roughness: 0.28, metalness: 0.18 });
  const ceramicCore = new THREE.Mesh(new THREE.BoxGeometry(bodyL * 0.66, bodyH * 0.84, chipZ.d), aluminaMat);
  ceramicCore.position.set(bodyL / 2, bodyH * 0.42, 0);
  ceramicCore.userData.probe = {
    label: `SMD ${res.smdPackage} Chip (Al₂O₃ + Glaze)`,
    value: `Tombstone Risk ${res.tombstoneRiskPct}% · SMD Gap ${fmtPair(smdGapMils)}`,
  };
  const topGlaze = new THREE.Mesh(new THREE.BoxGeometry(bodyL * 0.66, bodyH * 0.18, chipZ.d * 1.005), glazeMat);
  topGlaze.position.set(bodyL / 2, bodyH * 0.91, 0);

  const capL = new THREE.Mesh(new THREE.BoxGeometry(bodyL * 0.19, bodyH * 1.03, chipZ.d * 1.02), solderMat);
  capL.position.set(bodyL * 0.095, bodyH / 2, 0);
  const capR = new THREE.Mesh(new THREE.BoxGeometry(bodyL * 0.19, bodyH * 1.03, chipZ.d * 1.02), solderMat);
  capR.position.set(bodyL * 0.905, bodyH / 2, 0);

  chipGroup.add(ceramicCore, topGlaze, capL, capR);
  ctx.root.add(chipGroup);

  // ==========================================================================
  // ZONE 2 (RIGHT, x = +1.48): Solid Half-Sectioned PTH / Via Annular Ring
  // All circular/annular geometry strictly satisfies z <= 0 in cutaway mode!
  // ==========================================================================

  // Exact Solder Mask surround on right zone with circular (full) or semicircular (cutaway) opening!
  const viaMaskGeo = createDrilledSlabGeo(
    smdZoneRight,
    boardL / 2,
    zBack,
    zFront,
    maskH,
    viaX,
    maskOpenR,
    ctx.cutaway
  );
  const viaMaskMesh = ctx.addMesh(viaMaskGeo, maskMat, [0, topY, 0]);
  viaMaskMesh.userData.probe = {
    label: `LPI Solder Mask (${inputs?.maskColor || res.maskColor || 'Green'} · ${inputs?.maskImaging || 'LDI'})`,
    value: `Mask Expansion ${fmtPair(res.maskExpansionMils)} · Opening Ø${fmtPair((res.padMils || 24) + 2 * (res.maskExpansionMils || 2))}`,
  };

  // True annular ring helper: rotateX(-PI/2) maps (x, y, z_ext) -> (x, +z_ext, -y).
  // Angles [0, PI] have y >= 0 -> z_world = -y ∈ [-rOut, 0] (STRICTLY z <= 0!).
  const mkAnnularDisc = (rIn, rOut, h, yBase, mat) => {
    const sh = new THREE.Shape();
    if (ctx.cutaway) {
      sh.absarc(0, 0, rOut, 0, Math.PI, false);
      sh.absarc(0, 0, rIn, Math.PI, 0, true);
      sh.closePath();
    } else {
      sh.absarc(0, 0, rOut, 0, Math.PI * 2, false);
      const hole = new THREE.Path();
      hole.absarc(0, 0, rIn, 0, Math.PI * 2, true);
      sh.holes.push(hole);
    }
    const geo = new THREE.ExtrudeGeometry(sh, { depth: h, bevelEnabled: false, curveSegments: 36 });
    geo.rotateX(-Math.PI / 2);
    return ctx.addMesh(geo, mat, [viaX, yBase, 0]);
  };

  const arCheck = res.checks.find((c) => c.id === 'annular-ring');

  // Top & Bottom ENIG Annular Ring Pads + Mid-Layer Capture Ring (all strictly z <= 0 in cutaway!)
  const arPadMesh = mkAnnularDisc(
    drillR,
    Math.max(drillR + barrelThick + 0.015, outerPadR),
    cuH + enigH,
    topY,
    ctx.mats.gold
  );
  arPadMesh.userData.probe = {
    label: `Annular Ring (${arCheck?.status || 'OK'})`,
    value: `AR=${fmtPair(res.annularRingMils)} · Pad Ø${fmtPair(res.padMils)} · Drill Ø${fmtPair(res.drillMils)}`,
  };
  mkAnnularDisc(
    drillR,
    Math.max(drillR + barrelThick + 0.015, outerPadR),
    cuH,
    botY - cuH - 0.02,
    ctx.mats.gold
  );
  // Inner-layer copper capture pad at y = 0 (visible in cutaway inside the anti-pad!)
  mkAnnularDisc(
    drillR,
    Math.min(antiPadR - 0.05, Math.max(drillR + barrelThick + 0.04, outerPadR * 0.86)),
    0.048,
    -0.024,
    ctx.mats.copper
  );

  // Solid Plated Copper Barrel through full board thickness (capped wall in cutaway, z <= 0!)
  const barrelMesh = mkAnnularDisc(
    drillR,
    drillR + barrelThick,
    boardH + cuH + 0.03,
    botY - cuH * 0.6,
    ctx.mats.copper
  );
  barrelMesh.userData.probe = {
    label: `Plated Through-Hole Barrel (${inputs?.holeFeature || 'PTH'})`,
    value: `Finished Drill Ø${fmtPair(res.drillMils)} · Barrel Wall 1.0 mil Cu (IPC-6012F)`,
  };

  // Dark inner bore lining: CylinderGeometry vertex z = r*cos(theta) <= 0 for theta ∈ [PI/2, 3*PI/2]!
  const boreThetaStart = ctx.cutaway ? Math.PI / 2 : 0;
  const boreThetaLen = ctx.cutaway ? Math.PI : Math.PI * 2;
  ctx.addMesh(
    new THREE.CylinderGeometry(
      drillR * 0.99,
      drillR * 0.99,
      boardH + cuH + 0.04,
      32,
      1,
      true,
      boreThetaStart,
      boreThetaLen
    ),
    new THREE.MeshStandardMaterial({ color: '#0d131b', roughness: 0.85, side: THREE.DoubleSide }),
    [viaX, 0, 0],
    [0, 0, 0],
    false
  );

  // Status contour around Annular Ring when WARN or FAIL (angles [PI, 2*PI] -> sin(a) <= 0 -> z <= 0!)
  if (arCheck && arCheck.status !== 'OK') {
    const col = arCheck.status === 'FAIL' ? '#f44336' : '#f6c343';
    const rPts = [];
    const rRing = outerPadR + 0.032;
    const steps = 28;
    const aStart = ctx.cutaway ? Math.PI : 0;
    const aSpan = ctx.cutaway ? Math.PI : Math.PI * 2;
    for (let i = 0; i < steps; i++) {
      const a0 = aStart + (i / steps) * aSpan;
      const a1 = aStart + ((i + 1) / steps) * aSpan;
      rPts.push(
        new THREE.Vector3(viaX + Math.cos(a0) * rRing, topY + cuH + enigH + 0.015, Math.sin(a0) * rRing),
        new THREE.Vector3(viaX + Math.cos(a1) * rRing, topY + cuH + enigH + 0.015, Math.sin(a1) * rRing)
      );
    }
    ctx.addLineSegments(rPts, col, 0.9);
  }

  // Optional showFields overlay: DFM thermal-imbalance & mask registration tolerance envelope
  if (ctx.showFields) {
    const tolR = outerPadR + Math.max(0.05, ((res.maskExpansionMils || 2) * 1.15) * viaScale);
    const tolPts = [];
    const steps = 32;
    const aStart = ctx.cutaway ? Math.PI : 0;
    const aSpan = ctx.cutaway ? Math.PI : Math.PI * 2;
    for (let i = 0; i < steps; i += 2) {
      const a0 = aStart + (i / steps) * aSpan;
      const a1 = aStart + ((i + 1) / steps) * aSpan;
      tolPts.push(
        new THREE.Vector3(viaX + Math.cos(a0) * tolR, topY + maskH + 0.03, Math.sin(a0) * tolR),
        new THREE.Vector3(viaX + Math.cos(a1) * tolR, topY + maskH + 0.03, Math.sin(a1) * tolR)
      );
    }
    ctx.addLineSegments(tolPts, '#38bdf8', 0.78);

    // Thermal-imbalance heat glow over asymmetric Pad 2 pour
    const heatOp = Math.min(0.45, 0.14 + (res.padImbalancePct || 0) / 140);
    ctx.addMesh(
      new THREE.BoxGeometry(padL + pourLenR, 0.025, padZ.d),
      new THREE.MeshBasicMaterial({ color: '#f59e0b', transparent: true, opacity: heatOp, depthWrite: false }),
      [rightPadX + pourLenR * 0.4, topY + cuH + enigH + 0.025, padZ.cz],
      [0, 0, 0],
      false
    );
  }

  // Compact External Non-Occluding CAD Dimensions (tight margin so board fills viewport!)
  const zDimFront = zFront + 0.36;
  ctx.addLineSegments(
    [
      new THREE.Vector3(smdX - gapVis / 2, topY + cuH, zFront),
      new THREE.Vector3(smdX - gapVis / 2, topY + cuH, zDimFront + 0.06),
      new THREE.Vector3(smdX + gapVis / 2, topY + cuH, zFront),
      new THREE.Vector3(smdX + gapVis / 2, topY + cuH, zDimFront + 0.06),
    ],
    '#8ea0b5',
    0.45
  );
  ctx.addCadDimension(
    [smdX - gapVis / 2, topY + cuH, zDimFront],
    [smdX + gapVis / 2, topY + cuH, zDimFront],
    `SMD Gap ${fmtPair(smdGapMils)}`,
    [0, -0.02, 0.24]
  );

  ctx.addLineSegments(
    [
      new THREE.Vector3(viaX + drillR, topY + cuH + enigH, zFront),
      new THREE.Vector3(viaX + drillR, topY + cuH + enigH, zDimFront + 0.06),
      new THREE.Vector3(viaX + outerPadR, topY + cuH + enigH, zFront),
      new THREE.Vector3(viaX + outerPadR, topY + cuH + enigH, zDimFront + 0.06),
    ],
    '#8ea0b5',
    0.45
  );
  ctx.addCadDimension(
    [viaX + drillR, topY + cuH + enigH, zDimFront],
    [viaX + Math.max(outerPadR, drillR + 0.08), topY + cuH + enigH, zDimFront],
    `AR ${fmtPair(res.annularRingMils)}`,
    [0.24, -0.02, 0.24]
  );

  // Subtle tombstone thermal-oscillation preview when risk >= 55%
  if (tombTilt > 0.01 && typeof ctx.addAnimator === 'function') {
    ctx.addAnimator((elapsed) => {
      chipGroup.rotation.z = tombTilt + Math.sin(elapsed * 2.4) * 0.025;
    });
  }

  return {
    pos: ctx.cutaway ? [0.25, 3.35, 4.35] : [0.3, 3.55, 4.75],
    target: [0.1, 0.08, ctx.cutaway ? -0.58 : -0.08],
  };
}
