// ============================================================================
// 3D CAD Scene: Solder Mask & Annular Ring DFM Check (ext-dfm-mask-ring)
// - 100% Solid CAD half-section geometry when Cutaway ON (ZERO hollow clipping!)
// - Left zone: SMD footprint (0603/0402/0201/01005), copper + ENIG pads,
//   LPI solder mask & physical Mask Web Dam, concave parabolic reflow solder
//   fillets, and multi-material ceramic chip (lifts on high tombstone risk)
// - Right zone: Solid half-sectioned PTH/Via Annular Ring with capped barrel
// - Non-occluding external CAD dimensions + exact mils & µm hover-probe
// ============================================================================
import * as THREE from 'three';

function createConcaveFilletGeo(wX, hY, depthZ, flipX = false) {
  const sh = new THREE.Shape();
  if (!flipX) {
    // Rises smoothly from outer left pad toe (0,0) up to chip end-cap on right (wX, hY)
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

export function buildExtDfmMaskRingScene(ctx, inputs, res, globalOpts) {
  const isMetric = globalOpts?.units === 'Metric';
  const fmtPair = (mils) =>
    isMetric
      ? `${(mils * 25.4).toFixed(0)} µm (${Number(mils).toFixed(2)} mil)`
      : `${Number(mils).toFixed(2)} mils (${(mils * 25.4).toFixed(0)} µm)`;

  // Solid half-section: when cutaway ON, geometry lives solidly on z ∈ [-boardW/2, 0]
  // with crisp capped cross-section faces at z = 0 (ZERO hollow artifacts!)
  const fullW = 3.6;
  const boardL = 7.4;
  const boardH = 0.78;
  const topY = boardH / 2;
  const zBack = -fullW / 2;
  const zFront = ctx.cutaway ? 0 : fullW / 2;
  const activeDepth = zFront - zBack;
  const activeCenterZ = (zFront + zBack) / 2;

  // Solid FR-4 Substrate + Bottom Copper Reference Plane
  const fr4Mat = new THREE.MeshStandardMaterial({
    map: ctx.coreTex,
    color: '#6e7e46',
    roughness: 0.68,
    metalness: 0.03,
  });
  const sub = ctx.addMesh(
    new THREE.BoxGeometry(boardL, boardH, activeDepth),
    fr4Mat,
    [0, 0, activeCenterZ]
  );
  sub.userData.probe = {
    label: `FR-4 PCB Substrate (IPC Class ${res.ipcClass})`,
    value: `Min AR ${fmtPair(res.minAnnularRingMils)} · Min Web ${fmtPair(res.minMaskWebMils)}`,
  };

  // Bottom solid copper ground plane
  ctx.addMesh(
    new THREE.BoxGeometry(boardL, 0.065, activeDepth),
    ctx.mats.copperDark,
    [0, -boardH / 2 - 0.032, activeCenterZ]
  );

  const maskMat = new THREE.MeshPhysicalMaterial({
    color: '#1b6d3c',
    roughness: 0.36,
    metalness: 0.04,
    clearcoat: 0.38,
  });
  const solderMat = new THREE.MeshStandardMaterial({
    color: '#cfd7e0',
    roughness: 0.2,
    metalness: 0.94,
  });

  // Helper to clip any symmetric Z span [-halfZ, +halfZ] to our solid cutaway half-space
  const zSlice = (halfZ) => {
    const z0 = Math.max(zBack, -halfZ);
    const z1 = Math.min(zFront, halfZ);
    const d = Math.max(0.02, z1 - z0);
    return { d, cz: (z0 + z1) / 2 };
  };

  // ==========================================================================
  // ZONE 1 (LEFT, x = -1.65): SMD Pads + Mask Web Dam + Concave Fillets + Chip
  // ==========================================================================
  const smdX = -1.65;
  const scaleSmd = 0.052;
  const padL = Math.min(1.48, Math.max(0.48, (res.smdPadLengthMils || 24) * scaleSmd));
  const padW = Math.min(1.42, Math.max(0.44, (res.smdPadWidthMils || 22) * scaleSmd));
  const gapVis = Math.min(1.35, Math.max(0.18, (res.padToPadGapMils || 8) * scaleSmd));
  const expVis = Math.min(gapVis * 0.65, Math.max(0.02, (res.maskExpansionMils || 2) * scaleSmd));
  const webVis = Math.max(0, gapVis - 2 * expVis);

  const leftPadX = smdX - gapVis / 2 - padL / 2;
  const rightPadX = smdX + gapVis / 2 + padL / 2;
  const cuH = 0.052;
  const enigH = 0.014;
  const maskH = 0.046;

  const padZ = zSlice(padW / 2);

  // Left & Right Copper + ENIG SMD Pads (solid in cutaway!)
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

  // Thermal copper pour asymmetry on Right pad vs thin trace on Left pad
  const traceZ = zSlice(0.08);
  ctx.addMesh(
    new THREE.BoxGeometry(0.55, cuH * 0.72, traceZ.d),
    ctx.mats.copper,
    [leftPadX - padL / 2 - 0.275, topY + cuH * 0.36, traceZ.cz]
  );
  const pourHalfW = res.padImbalancePct > 10 ? padW * Math.min(0.95, 0.18 + res.padImbalancePct / 115) : 0.08;
  const pourZ = zSlice(pourHalfW);
  const pour = ctx.addMesh(
    new THREE.BoxGeometry(0.55, cuH * 0.72, pourZ.d),
    ctx.mats.copper,
    [rightPadX + padL / 2 + 0.275, topY + cuH * 0.36, pourZ.cz]
  );
  pour.userData.probe = {
    label: 'Pad 2 Copper Entry / Thermal Pour',
    value: `Imbalance ${res.padImbalancePct}% (${res.padImbalancePct > 25 ? 'Add thermal relief' : 'Balanced'})`,
  };

  // Solid LPI Solder Mask surround around SMD zone (back strip, front strip if full, outer flanks)
  const openHalfZ = padW / 2 + expVis;
  const smdZoneLeft = -boardL / 2;
  const smdZoneRight = 0.42;
  const smdZoneW = smdZoneRight - smdZoneLeft;
  const smdZoneCX = (smdZoneLeft + smdZoneRight) / 2;

  // Back mask strip (z ∈ [zBack, -openHalfZ])
  const backStripD = Math.max(0.05, -openHalfZ - zBack);
  ctx.addMesh(
    new THREE.BoxGeometry(smdZoneW, maskH, backStripD),
    maskMat,
    [smdZoneCX, topY + maskH / 2, zBack + backStripD / 2]
  );
  // Front mask strip (only when Cutaway OFF, z ∈ [+openHalfZ, zFront])
  if (!ctx.cutaway && zFront > openHalfZ + 0.04) {
    const frontStripD = zFront - openHalfZ;
    ctx.addMesh(
      new THREE.BoxGeometry(smdZoneW, maskH, frontStripD),
      maskMat,
      [smdZoneCX, topY + maskH / 2, openHalfZ + frontStripD / 2]
    );
  }
  // Outer left & right mask cheeks flanking the two pad openings
  const openZ = zSlice(openHalfZ);
  const leftOpenEdge = leftPadX - padL / 2 - expVis;
  if (leftOpenEdge > smdZoneLeft + 0.05) {
    const w = leftOpenEdge - smdZoneLeft;
    ctx.addMesh(
      new THREE.BoxGeometry(w, maskH, openZ.d),
      maskMat,
      [smdZoneLeft + w / 2, topY + maskH / 2, openZ.cz]
    );
  }
  const rightOpenEdge = rightPadX + padL / 2 + expVis;
  if (smdZoneRight > rightOpenEdge + 0.05) {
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
  if (webVis > 0.015) {
    const webMat = new THREE.MeshPhysicalMaterial({
      color: webCheck?.status === 'FAIL' ? '#9e3828' : webCheck?.status === 'WARN' ? '#7b7c26' : '#1b7a42',
      roughness: 0.36,
      clearcoat: 0.35,
    });
    const webMesh = ctx.addMesh(
      new THREE.BoxGeometry(webVis, maskH * 1.15, openZ.d),
      webMat,
      [smdX, topY + maskH * 0.58, openZ.cz]
    );
    webMesh.userData.probe = {
      label: `Solder Mask Web (${webCheck?.status || 'OK'})`,
      value: `${fmtPair(res.maskWebMils)} · Margin ${res.webMarginMils >= 0 ? '+' : ''}${fmtPair(res.webMarginMils)}`,
    };
  } else {
    const gapProbe = ctx.addMesh(
      new THREE.BoxGeometry(Math.max(0.14, gapVis), 0.025, openZ.d),
      new THREE.MeshBasicMaterial({ color: '#f44336', transparent: true, opacity: 0.22 }),
      [smdX, topY + 0.015, openZ.cz],
      [0, 0, 0],
      false
    );
    gapProbe.userData.probe = {
      label: 'Missing Solder Mask Dam (Gang-Opened)',
      value: `Web=${fmtPair(res.maskWebMils)} · Gap=${fmtPair(res.padToPadGapMils)} · Bridging ${res.bridgingRiskPct}%`,
    };
  }

  // Subtle contour hairline around problematic gap (only when WARN or FAIL)
  if (webCheck?.status !== 'OK' || bridgeCheck?.status !== 'OK') {
    const col = webCheck?.status === 'FAIL' || bridgeCheck?.status === 'FAIL' ? '#f44336' : '#f6c343';
    const x0 = smdX - gapVis / 2;
    const x1 = smdX + gapVis / 2;
    const z0 = Math.max(zBack, -padW / 2);
    const z1 = Math.min(zFront, padW / 2);
    const yC = topY + cuH + enigH + 0.01;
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
  const bodyL = Math.min(2.15, Math.max(0.85, (res.smdPreset?.bodyLenMils || 39.4) * scaleSmd));
  const bodyW = Math.min(1.05, Math.max(0.42, (res.smdPreset?.bodyWidthMils || 19.7) * scaleSmd));
  const bodyH = Math.min(0.48, bodyW * 0.62);
  const chipZ = zSlice(bodyW / 2);

  // Parabolic concave solder fillets on both outer toes + thin solder paste bed under terminals
  const filletW = Math.max(0.18, padL * 0.52);
  const filletH = bodyH * 0.78;
  const fLGeo = createConcaveFilletGeo(filletW, filletH, chipZ.d * 0.96, false);
  const fRGeo = createConcaveFilletGeo(filletW, filletH, chipZ.d * 0.96, true);
  const fL = ctx.addMesh(fLGeo, solderMat, [smdX - bodyL / 2 - filletW / 2 + 0.04, topY + cuH + enigH, chipZ.cz]);
  fL.userData.probe = {
    label: 'Reflow Solder Fillet (Pad 1)',
    value: `Pad Gap ${fmtPair(res.padToPadGapMils)} · Bridging Risk ${res.bridgingRiskPct}%`,
  };
  ctx.addMesh(fRGeo, solderMat, [smdX + bodyL / 2 + filletW / 2 - 0.04, topY + cuH + enigH, chipZ.cz]);
  // Solder paste under terminals
  ctx.addMesh(new THREE.BoxGeometry(padL * 0.65, 0.04, chipZ.d * 0.94), solderMat, [leftPadX + padL * 0.12, topY + cuH + enigH + 0.02, chipZ.cz]);
  ctx.addMesh(new THREE.BoxGeometry(padL * 0.65, 0.04, chipZ.d * 0.94), solderMat, [rightPadX - padL * 0.12, topY + cuH + enigH + 0.02, chipZ.cz]);

  // Solid half-sectioned SMD Chip Component (Al2O3 white ceramic core + dark glass overcoat + Ni/Sn caps)
  const tombTilt = res.tombstoneRiskPct >= 55 ? Math.min(0.55, (res.tombstoneRiskPct - 45) * 0.0085) : 0;
  const chipGroup = new THREE.Group();
  chipGroup.position.set(smdX - bodyL / 2, topY + cuH + enigH + 0.04, chipZ.cz);
  chipGroup.rotation.z = tombTilt;

  const aluminaMat = new THREE.MeshStandardMaterial({ color: '#d8dce2', roughness: 0.45, metalness: 0.05 });
  const glazeMat = new THREE.MeshStandardMaterial({ color: '#1f252e', roughness: 0.3, metalness: 0.15 });
  const ceramicCore = new THREE.Mesh(new THREE.BoxGeometry(bodyL * 0.66, bodyH * 0.84, chipZ.d), aluminaMat);
  ceramicCore.position.set(bodyL / 2, bodyH * 0.42, 0);
  ceramicCore.userData.probe = {
    label: `SMD ${res.smdPackage} Component (Al₂O₃ + Glaze)`,
    value: `Tombstone Risk ${res.tombstoneRiskPct}% · SMD Gap ${fmtPair(res.smdPadGapMils ?? res.padToPadGapMils)}`,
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
  // ZONE 2 (RIGHT, x = +2.1): Solid Half-Sectioned PTH / Via Annular Ring
  // ==========================================================================
  const viaX = 2.1;
  const viaScale = 0.048;
  const drillR = Math.min(0.62, Math.max(0.18, (res.drillMils / 2) * viaScale));
  const padR = Math.min(1.06, Math.max(0.14, (res.padMils / 2) * viaScale));
  const maskOpenR = Math.min(1.32, Math.max(padR, drillR) + (res.maskExpansionMils || 2) * viaScale);

  const viaThetaStart = ctx.cutaway ? Math.PI : 0;
  const viaThetaLen = ctx.cutaway ? Math.PI : Math.PI * 2;

  // Solder mask surround on right zone with exact circular opening (solid half when cutaway!)
  const viaMaskShape = new THREE.Shape();
  const zMinM = zBack;
  const zMaxM = zFront;
  viaMaskShape.moveTo(-1.68, zMinM);
  viaMaskShape.lineTo(1.6, zMinM);
  viaMaskShape.lineTo(1.6, zMaxM);
  viaMaskShape.lineTo(-1.68, zMaxM);
  viaMaskShape.closePath();
  if (!ctx.cutaway) {
    const holeP = new THREE.Path();
    holeP.absarc(0, 0, Math.min(1.35, maskOpenR), 0, Math.PI * 2, true);
    viaMaskShape.holes.push(holeP);
  }
  const viaMaskGeo = new THREE.ExtrudeGeometry(viaMaskShape, { depth: maskH, bevelEnabled: false, curveSegments: 36 });
  viaMaskGeo.rotateX(Math.PI / 2);
  ctx.addMesh(viaMaskGeo, maskMat, [viaX, topY + maskH, 0]);

  // Clear copper pad + ENIG Annular Ring (built with true annular ring ExtrudeGeometry so the hole is clean!)
  const arCheck = res.checks.find((c) => c.id === 'annular-ring');
  const outerPadR = Math.max(padR, drillR * 0.96);
  const barrelThick = 0.055;

  const mkAnnularDisc = (rIn, rOut, h, yBase, mat) => {
    const sh = new THREE.Shape();
    if (ctx.cutaway) {
      sh.absarc(0, 0, rOut, Math.PI, Math.PI * 2, false);
      sh.absarc(0, 0, rIn, Math.PI * 2, Math.PI, true);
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

  // Top & bottom Annular Ring ENIG pads
  const arPadMesh = mkAnnularDisc(drillR, Math.max(drillR + 0.02, outerPadR), cuH + enigH, topY, ctx.mats.gold);
  arPadMesh.userData.probe = {
    label: `Annular Ring (${arCheck?.status || 'OK'})`,
    value: `AR=${fmtPair(res.annularRingMils)} · Pad Ø${fmtPair(res.padMils)} · Drill Ø${fmtPair(res.drillMils)}`,
  };
  mkAnnularDisc(drillR, Math.max(drillR + 0.02, outerPadR), cuH, -boardH / 2 - cuH - 0.04, ctx.mats.gold);

  // Solid Plated Copper Barrel through board (with capped wall thickness in cutaway!)
  const barrelMesh = mkAnnularDisc(drillR, drillR + barrelThick, boardH + 0.06, -boardH / 2 - 0.03, ctx.mats.copper);
  barrelMesh.userData.probe = arPadMesh.userData.probe;

  // Dark inner bore lining
  ctx.addMesh(
    new THREE.CylinderGeometry(drillR * 0.985, drillR * 0.985, boardH + 0.08, 32, 1, true, viaThetaStart, viaThetaLen),
    new THREE.MeshStandardMaterial({ color: '#10161e', roughness: 0.85, side: THREE.DoubleSide }),
    [viaX, 0, 0],
    [0, 0, 0],
    false
  );

  // Subtle status contour on Annular Ring when WARN or FAIL
  if (arCheck && arCheck.status !== 'OK') {
    const col = arCheck.status === 'FAIL' ? '#f44336' : '#f6c343';
    const rPts = [];
    const rRing = outerPadR + 0.035;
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

  // External Non-Occluding CAD Dimensions (projected cleanly onto front floor margin, never over pads!)
  const zDimFront = zFront + 0.62;
  ctx.addLineSegments(
    [
      new THREE.Vector3(smdX - gapVis / 2, topY + cuH, zFront),
      new THREE.Vector3(smdX - gapVis / 2, topY + cuH, zDimFront + 0.08),
      new THREE.Vector3(smdX + gapVis / 2, topY + cuH, zFront),
      new THREE.Vector3(smdX + gapVis / 2, topY + cuH, zDimFront + 0.08),
    ],
    '#8ea0b5',
    0.45
  );
  ctx.addCadDimension(
    [smdX - gapVis / 2, topY + cuH, zDimFront],
    [smdX + gapVis / 2, topY + cuH, zDimFront],
    `Gap = ${fmtPair(res.padToPadGapMils)}`,
    [0, -0.02, 0.34]
  );

  ctx.addLineSegments(
    [
      new THREE.Vector3(viaX + drillR, topY + cuH + enigH, zFront),
      new THREE.Vector3(viaX + drillR, topY + cuH + enigH, zDimFront + 0.08),
      new THREE.Vector3(viaX + outerPadR, topY + cuH + enigH, zFront),
      new THREE.Vector3(viaX + outerPadR, topY + cuH + enigH, zDimFront + 0.08),
    ],
    '#8ea0b5',
    0.45
  );
  ctx.addCadDimension(
    [viaX + drillR, topY + cuH + enigH, zDimFront],
    [viaX + Math.max(outerPadR, drillR + 0.08), topY + cuH + enigH, zDimFront],
    `AR = ${fmtPair(res.annularRingMils)}`,
    [0.35, -0.02, 0.34]
  );

  return { pos: [0.35, 3.6, 5.8], target: [0.15, 0.12, -0.25] };
}
