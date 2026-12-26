// ============================================================================
// 3D Macro CAD Scene: EXT-6 SMT Stencil Aperture, 5-Ball Rule & 3D SPI
// Crystal-Clear Two-Stage Left-to-Right Process Bench (ZERO overlapping clutter!):
//   STAGE 1 (LEFT): Cutaway Stainless-Steel Stencil seated on PCB exposing
//                   the aperture cavity (W × T), wall friction A_wall vs
//                   pad A_open, visible chrome SAC305 powder spheres proving
//                   the J-STD-005 5-Ball Rule, and 60° squeegee blade.
//   STAGE 2 (RIGHT): Unobstructed printed solder paste deposit on matching
//                   ENIG pad with Koh Young 3D SPI rainbow height topography
//                   (nominal vs dog-ear vs scooped defect) + dual-projection
//                   overhead 3D SPI Moiré laser scan sheets.
// ============================================================================
import * as THREE from 'three';

function makeRoundedRectPath(cx, cy, w, l, r) {
  const path = new THREE.Path();
  const hw = w * 0.5;
  const hl = l * 0.5;
  const rad = Math.min(r, hw * 0.92, hl * 0.92);
  path.moveTo(cx - hw + rad, cy - hl);
  path.lineTo(cx + hw - rad, cy - hl);
  if (rad > 1e-4) path.quadraticCurveTo(cx + hw, cy - hl, cx + hw, cy - hl + rad);
  path.lineTo(cx + hw, cy + hl - rad);
  if (rad > 1e-4) path.quadraticCurveTo(cx + hw, cy + hl, cx + hw - rad, cy + hl);
  path.lineTo(cx - hw + rad, cy + hl);
  if (rad > 1e-4) path.quadraticCurveTo(cx - hw, cy + hl, cx - hw, cy + hl - rad);
  path.lineTo(cx - hw, cy - hl + rad);
  if (rad > 1e-4) path.quadraticCurveTo(cx - hw, cy - hl, cx - hw + rad, cy - hl);
  path.closePath();
  return path;
}

function makeHomePlatePath(cx, cy, w, l, trimFrac) {
  const path = new THREE.Path();
  const hw = w * 0.5;
  const hl = l * 0.5;
  const c = Math.min(hw * 0.85, hl * 0.85, trimFrac * Math.min(w, l));
  path.moveTo(cx - hw, cy - hl);
  path.lineTo(cx + hw - c, cy - hl);
  path.lineTo(cx + hw, cy - hl + c);
  path.lineTo(cx + hw, cy + hl - c);
  path.lineTo(cx + hw - c, cy + hl);
  path.lineTo(cx - hw, cy + hl);
  path.closePath();
  return path;
}

function makeShapeFromPath(path) {
  const sh = new THREE.Shape();
  const pts = path.getPoints(24);
  if (pts.length > 0) {
    sh.moveTo(pts[0].x, pts[0].y);
    for (let i = 1; i < pts.length; i++) sh.lineTo(pts[i].x, pts[i].y);
    sh.closePath();
  }
  return sh;
}

// Crisp Koh Young 3D SPI Rainbow Height-Map Texture (blue=low -> green=nominal -> red=dog-ear peak)
function createSpiTopographyTexture(arPass, teFrac) {
  if (typeof document === 'undefined') return null;
  const canvas = document.createElement('canvas');
  canvas.width = 128;
  canvas.height = 128;
  const ctx = canvas.getContext('2d');
  if (!ctx) return null;

  const img = ctx.createImageData(128, 128);
  const d = img.data;
  for (let y = 0; y < 128; y++) {
    const ny = (y / 127) * 2 - 1;
    for (let x = 0; x < 128; x++) {
      const nx = (x / 127) * 2 - 1;
      const edge = Math.max(Math.abs(nx), Math.abs(ny));
      let h;
      if (arPass && teFrac >= 0.84) {
        // Clean flat nominal brick plateau (emerald-lime with crisp bevel)
        h = edge > 0.85 ? 0.58 + (1 - edge) * 2.2 : 0.82 + 0.06 * Math.cos(nx * 1.8) * Math.cos(ny * 1.8);
      } else if (arPass) {
        // Borderline release: bright orange/red dog-ear ridges near outer wall
        const dogEar = Math.exp(-Math.pow((edge - 0.78) / 0.13, 2)) * 0.36;
        h = 0.68 + dogEar - (edge > 0.91 ? (edge - 0.91) * 3.5 : 0);
      } else {
        // Failed AR: deep blue-cyan collapsed hollow scoop in center!
        const valley = (1 - edge * edge) * 0.54;
        h = Math.max(0.10, 0.56 - valley + (edge > 0.74 && edge < 0.9 ? 0.28 : 0));
      }

      let r, g, b;
      if (h < 0.35) {
        const u = h / 0.35;
        r = 20; g = Math.round(75 + 145 * u); b = 245;
      } else if (h < 0.68) {
        const u = (h - 0.35) / 0.33;
        r = Math.round(20 + 45 * u); g = Math.round(220 + 25 * u); b = Math.round(245 - 160 * u);
      } else if (h < 0.92) {
        const u = (h - 0.68) / 0.24;
        r = Math.round(65 + 185 * u); g = Math.round(245 - 45 * u); b = Math.round(85 - 65 * u);
      } else {
        const u = Math.min(1, (h - 0.92) / 0.2);
        r = 252; g = Math.round(200 - 145 * u); b = 24;
      }

      const idx = (y * 128 + x) * 4;
      d[idx] = r; d[idx + 1] = g; d[idx + 2] = b; d[idx + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function buildExtStencilSpiScene(ctx, inputs, res, globalOpts) {
  const isMetric = globalOpts?.units === 'Metric';
  const fmtLen = (mm) =>
    isMetric ? `${Number(mm).toFixed(2)} mm` : `${(mm / 0.0254).toFixed(1)} mil`;

  // Normalized macro dimensions so both stages sit side-by-side cleanly on ONE PCB!
  const wRaw = Math.max(0.08, res.apertureWidthMm || 0.25);
  const lRaw = Math.max(0.08, res.apertureLengthMm || 0.6);
  const tRaw = Math.max(0.04, res.stencilThicknessMm || 0.12);

  // Keep pad proportions readable while reflecting true W/L/T geometry
  const maxSpan = Math.max(wRaw, lRaw);
  const padW = Math.max(1.05, Math.min(2.15, (wRaw / maxSpan) * 2.0 + 0.55));
  const padL = Math.max(1.15, Math.min(2.45, (lRaw / maxSpan) * 2.15 + 0.45));
  const foilH = Math.max(0.42, Math.min(1.05, (tRaw / wRaw) * padW * 0.95));

  const stage1X = -2.45;
  const stage2X = 2.45;
  const boardW = 9.8;
  const boardD = 4.4;
  const boardH = 0.52;
  const topY = boardH * 0.5;
  const cuH = 0.08;
  const padTopY = topY + cuH + 0.015;

  // ==========================================================================
  // SHARED BASE: Crisp FR-4 PCB Substrate + Green LPI Solder Mask + Flow Arrow
  // ==========================================================================
  const pcb = ctx.addMesh(
    new THREE.BoxGeometry(boardW, boardH, boardD),
    ctx.mats.fr4Core,
    [0, 0, 0]
  );
  pcb.userData.probe = {
    label: 'FR-4 PCB Substrate (Two-Stage SMT Process Bench)',
    value: `Aperture ${fmtLen(wRaw)} × ${fmtLen(lRaw)} · Foil T = ${fmtLen(tRaw)}`,
  };

  // Thin green LPI solder mask top coat
  ctx.addMesh(
    new THREE.BoxGeometry(boardW - 0.04, 0.04, boardD - 0.04),
    ctx.mats.fr4Mask,
    [0, topY + 0.02, 0],
    [0, 0, 0],
    false
  );

  // Subtle center divider line + golden process flow arrow (Stage 1 -> Stage 2)
  ctx.addMesh(
    new THREE.BoxGeometry(0.04, 0.025, boardD - 0.5),
    new THREE.MeshBasicMaterial({ color: 0x334155 }),
    [0, topY + 0.05, 0],
    [0, 0, 0],
    false
  );
  const arrowShaft = ctx.addMesh(
    new THREE.BoxGeometry(0.68, 0.04, 0.14),
    new THREE.MeshBasicMaterial({ color: 0xddbb83 }),
    [-0.08, topY + 0.07, 0],
    [0, 0, 0],
    false
  );
  const arrowHead = ctx.addMesh(
    new THREE.ConeGeometry(0.22, 0.36, 4),
    new THREE.MeshBasicMaterial({ color: 0xddbb83 }),
    [0.34, topY + 0.07, 0],
    [0, 0, -Math.PI * 0.5],
    false
  );
  arrowShaft.userData.probe = {
    label: 'SMT Print → Release → 3D SPI Inspection Flow',
    value: `Left: Stencil Print & 5-Ball Aperture · Right: Printed Brick & 3D SPI Metrology`,
  };
  arrowHead.userData.probe = arrowShaft.userData.probe;

  // Helper: place matching ENIG copper SMT pad on either stage
  const addEnigPad = (cx, probeTitle) => {
    const isCirc = res.apertureShape === 'Circle';
    const gCu = isCirc
      ? new THREE.CylinderGeometry(padW * 0.52, padW * 0.52, cuH, 32)
      : new THREE.BoxGeometry(padW * 1.06, cuH, padL * 1.06);
    const gAu = isCirc
      ? new THREE.CylinderGeometry(padW * 0.50, padW * 0.50, 0.02, 32)
      : new THREE.BoxGeometry(padW * 1.02, 0.02, padL * 1.02);
    const m1 = ctx.addMesh(gCu, ctx.mats.copper, [cx, topY + cuH * 0.5, 0]);
    const m2 = ctx.addMesh(gAu, ctx.mats.gold, [cx, topY + cuH + 0.01, 0], [0, 0, 0], false);
    const pr = {
      label: probeTitle,
      value: `Pad ${fmtLen(wRaw)} × ${fmtLen(lRaw)} (A_open adhesion surface)`,
    };
    m1.userData.probe = pr;
    m2.userData.probe = pr;
  };

  addEnigPad(stage1X, 'Stage 1 — ENIG Copper SMT Pad (A_open)');
  addEnigPad(stage2X, 'Stage 2 — ENIG Copper SMT Pad under 3D SPI');

  // ==========================================================================
  // STAGE 1 (LEFT): SOLID CUTAWAY STAINLESS STENCIL + 5-BALL RULE + 60° BLADE
  // Seated directly on the PCB — front wall sectioned open so you SEE INSIDE!
  // ==========================================================================
  const foilColor =
    res.stencilTech === 'Electroformed Nickel'
      ? '#dcd4be'
      : res.stencilTech === 'Laser + Nano-Coated'
      ? '#8ac7e8'
      : '#b9c6d4';

  const steelMat = new THREE.MeshStandardMaterial({
    color: foilColor,
    roughness: 0.24,
    metalness: 0.88,
  });

  const stageFoilW = 4.1;
  const stageFoilD = 3.5;
  const sideWallW = Math.max(0.55, (stageFoilW - padW) * 0.5);
  const backWallD = Math.max(0.5, (stageFoilD - padL) * 0.5);

  // Left & Right solid stainless stencil blocks framing the aperture opening W (front open cutaway!)
  const leftBlock = ctx.addMesh(
    new THREE.BoxGeometry(sideWallW, foilH, stageFoilD),
    steelMat,
    [stage1X - padW * 0.5 - sideWallW * 0.5, padTopY + foilH * 0.5, 0]
  );
  const rightBlock = ctx.addMesh(
    new THREE.BoxGeometry(sideWallW, foilH, stageFoilD),
    steelMat,
    [stage1X + padW * 0.5 + sideWallW * 0.5, padTopY + foilH * 0.5, 0]
  );
  // Rear stencil bridge closing the back of the aperture slot
  const rearBlock = ctx.addMesh(
    new THREE.BoxGeometry(padW, foilH, backWallD),
    steelMat,
    [stage1X, padTopY + foilH * 0.5, -padL * 0.5 - backWallD * 0.5]
  );
  const foilProbe = {
    label: `Stage 1 — ${res.stencilTech} Stencil Foil (Cutaway)`,
    value: `T = ${fmtLen(tRaw)} · AR = ${res.areaRatio.toFixed(3)} (min ${res.arMinRequired})`,
  };
  leftBlock.userData.probe = foilProbe;
  rightBlock.userData.probe = foilProbe;
  rearBlock.userData.probe = foilProbe;

  // Color-coded Aperture Sidewall Strips (A_wall Friction Cue: Teal=Clean Release, Crimson=Wall Cling!)
  const wallColor = res.arPass ? 0x53d1cc : 0xf43f5e;
  const wallMat = new THREE.MeshStandardMaterial({
    color: wallColor,
    emissive: wallColor,
    emissiveIntensity: 0.45,
    roughness: 0.3,
    metalness: 0.4,
  });
  for (const sgn of [-1, 1]) {
    const strip = ctx.addMesh(
      new THREE.BoxGeometry(0.032, foilH - 0.02, padL),
      wallMat,
      [stage1X + sgn * (padW * 0.5 - 0.016), padTopY + foilH * 0.5, 0],
      [0, 0, 0],
      false
    );
    strip.userData.probe = {
      label: res.arPass ? 'Aperture Wall (A_wall — Clean Release)' : 'Aperture Wall (A_wall — High Wall Friction!)',
      value: `Area Ratio AR = A_open / A_wall = ${res.areaRatio.toFixed(3)}`,
    };
  }

  // Optional Machined Step-Down Flange cleanly on the far outer-left edge (ZERO collision!)
  if (res.stepAnalysis?.stepNeeded) {
    const stepAddH = Math.max(0.14, foilH * 0.35);
    const stepFlange = ctx.addMesh(
      new THREE.BoxGeometry(0.62, stepAddH, stageFoilD),
      new THREE.MeshStandardMaterial({ color: 0xddbb83, roughness: 0.28, metalness: 0.85 }),
      [stage1X - stageFoilW * 0.5 + 0.31, padTopY + foilH + stepAddH * 0.5, 0]
    );
    stepFlange.userData.probe = {
      label: 'Step-Down Relief Flange (IPC-7525B)',
      value: `ΔT = ${Number(res.stepAnalysis.stepDeltaMm || 0).toFixed(3)} mm · Keepout K1 ≥ ${Number(res.stepAnalysis.requiredK1Mm || 0).toFixed(2)} mm`,
    };
  }

  // VISIBLE METALLIC CHROME SAC305 SOLDER POWDER SPHERES INSIDE THE CUTAWAY APERTURE!
  // Literally shows how many balls fit side-by-side across width W (J-STD-005 5-Ball Rule!)
  const ballsAcross = Math.max(2, Math.min(9, Math.round(res.ballsAcrossWidth || 5)));
  const fiveBallPass = Boolean(res.fiveBallPass);
  const ballR = Math.min(foilH * 0.24, (padW * 0.92) / (ballsAcross * 2));
  const layersY = Math.max(1, Math.min(3, Math.floor((foilH * 0.92) / (ballR * 1.95))));
  const rowsZ = Math.max(2, Math.min(6, Math.floor((padL * 0.85) / (ballR * 2.15))));

  const sphereGeo = new THREE.SphereGeometry(ballR, 14, 12);
  const sphereMat = new THREE.MeshStandardMaterial({
    color: fiveBallPass ? 0xe2e8f0 : 0xfb7185,
    emissive: fiveBallPass ? 0x1e293b : 0xb91c1c,
    emissiveIntensity: fiveBallPass ? 0.14 : 0.48,
    roughness: 0.16,
    metalness: 0.92,
  });

  const totalBalls = ballsAcross * layersY * rowsZ;
  const instBalls = new THREE.InstancedMesh(sphereGeo, sphereMat, totalBalls);
  const dummy = new THREE.Object3D();
  let bIdx = 0;
  for (let ly = 0; ly < layersY; ly++) {
    const yPos = padTopY + ballR + ly * ballR * 1.82;
    for (let rz = 0; rz < rowsZ; rz++) {
      const zPos =
        rowsZ === 1 ? 0 : -padL * 0.36 + (rz / (rowsZ - 1)) * (padL * 0.72);
      for (let cx = 0; cx < ballsAcross; cx++) {
        const xPos =
          stage1X -
          padW * 0.46 +
          ballR +
          (ballsAcross === 1 ? 0 : (cx / (ballsAcross - 1)) * (padW * 0.92 - ballR * 2));
        dummy.position.set(xPos, yPos, zPos);
        dummy.updateMatrix();
        instBalls.setMatrixAt(bIdx++, dummy.matrix);
      }
    }
  }
  instBalls.instanceMatrix.needsUpdate = true;
  instBalls.userData.probe = {
    label: `J-STD-005 ${res.selectedPowder} Solder Powder (5-Ball Rule)`,
    value: `Max Ø ${res.powderMaxMicron} µm · ${res.ballsAcrossWidth.toFixed(1)} balls across W (${fiveBallPass ? 'PASS ≥ 5' : 'JAM RISK < 5'})`,
  };
  ctx.root.add(instBalls);

  // Clean Compact 60° Stainless-Steel Squeegee Blade + Rolling Paste Bead at Rear of Stage 1
  const sqGroup = new THREE.Group();
  const blade = new THREE.Mesh(
    new THREE.BoxGeometry(padW + 0.75, 0.72, 0.055),
    new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.16, metalness: 0.95 })
  );
  blade.rotation.x = -Math.PI / 6; // 60° print attack angle
  blade.position.set(0, 0.32, 0);
  const bead = new THREE.Mesh(
    new THREE.CylinderGeometry(0.11, 0.11, padW + 0.55, 16),
    new THREE.MeshStandardMaterial({ color: 0x94a3b8, roughness: 0.38, metalness: 0.7 })
  );
  bead.rotation.z = Math.PI * 0.5;
  bead.position.set(0, 0.11, 0.11);
  sqGroup.add(blade, bead);
  sqGroup.position.set(stage1X, padTopY + foilH, -stageFoilD * 0.32);
  sqGroup.userData.probe = {
    label: '60° Stainless-Steel Squeegee Blade',
    value: 'Rolls paste bead cleanly across aperture opening to fill cavity',
  };
  ctx.root.add(sqGroup);

  // Gentle back-and-forth printing stroke behind the cutaway opening (never obscuring spheres!)
  ctx.addAnimator((t) => {
    sqGroup.position.z = -stageFoilD * 0.34 + 0.22 * Math.sin(t * 1.4);
  });

  // ==========================================================================
  // STAGE 2 (RIGHT): UNOBSTRUCTED PRINTED PASTE BRICK + KOH YOUNG 3D SPI SCAN
  // ==========================================================================
  const teFrac = Math.max(0.24, Math.min(1.02, (res.transferEfficiencyPct || 88) / 100));
  const depositH = foilH * teFrac;
  const spiTex = ctx.showFields ? createSpiTopographyTexture(res.arPass, teFrac) : null;

  // Build exact aperture shape(s) for Stage 2 printed paste brick
  const apPaths = [];
  if (res.apertureShape === 'Circle') {
    const p = new THREE.Path();
    p.absarc(0, 0, padW * 0.48, 0, Math.PI * 2, false);
    apPaths.push(p);
  } else if (res.apertureShape === 'Rounded Rectangle') {
    apPaths.push(makeRoundedRectPath(0, 0, padW * 0.96, padL * 0.96, 0.18));
  } else if (res.apertureShape === 'Home-Plate') {
    apPaths.push(makeHomePlatePath(0, 0, padW * 0.96, padL * 0.96, (res.homePlateTrimPct || 20) / 100));
  } else if (res.apertureShape === 'QFN Window-Pane' && res.qfnWindow) {
    const gx = Math.min(4, Math.max(2, res.qfnWindow.gridX || 3));
    const gy = Math.min(4, Math.max(2, res.qfnWindow.gridY || 3));
    const web = 0.12;
    const pw = (padW * 0.92 - (gx - 1) * web) / gx;
    const pl = (padL * 0.92 - (gy - 1) * web) / gy;
    const sx = gx * pw + (gx - 1) * web;
    const sz = gy * pl + (gy - 1) * web;
    for (let ix = 0; ix < gx; ix++) {
      for (let iy = 0; iy < gy; iy++) {
        apPaths.push(
          makeRoundedRectPath(-sx * 0.5 + pw * 0.5 + ix * (pw + web), -sz * 0.5 + pl * 0.5 + iy * (pl + web), pw, pl, 0.04)
        );
      }
    }
  } else {
    apPaths.push(makeRoundedRectPath(0, 0, padW * 0.96, padL * 0.96, 0.03));
  }

  const pasteSideMat = new THREE.MeshStandardMaterial({
    color: ctx.showFields ? (res.arPass ? '#22c55e' : '#38bdf8') : '#9aa6b2',
    roughness: 0.34,
    metalness: ctx.showFields ? 0.22 : 0.68,
  });

  for (const ap of apPaths) {
    const sh = makeShapeFromPath(ap);
    const pGeo = new THREE.ExtrudeGeometry(sh, {
      depth: depositH,
      bevelEnabled: true,
      bevelThickness: Math.min(0.035, depositH * 0.14),
      bevelSize: 0.02,
      bevelSegments: 2,
      curveSegments: 20,
    });
    pGeo.rotateX(-Math.PI * 0.5);
    const m = ctx.addMesh(pGeo, pasteSideMat, [stage2X, padTopY, 0]);
    m.userData.probe = {
      label: `Stage 2 — Printed Solder Paste Deposit (${res.apertureShape})`,
      value: `TE ${res.transferEfficiencyPct.toFixed(1)}% · Vol ${res.predictedVolumeNl.toFixed(2)} nL · h=${res.predictedDepositHeightUm.toFixed(0)} µm`,
    };
  }

  // Vertex-Displaced Koh Young 3D SPI Rainbow Height Surface on Top of the Paste Brick!
  if (ctx.showFields && res.apertureShape !== 'QFN Window-Pane') {
    const topGeo = new THREE.PlaneGeometry(padW * 0.94, padL * 0.94, 20, 20);
    topGeo.rotateX(-Math.PI * 0.5);
    const pos = topGeo.attributes.position;
    for (let i = 0; i < pos.count; i++) {
      const nx = pos.getX(i) / (padW * 0.47);
      const nz = pos.getZ(i) / (padL * 0.47);
      const edge = Math.max(Math.abs(nx), Math.abs(nz));
      let dh = 0;
      if (!res.arPass) {
        // Dramatic collapsed central scooping crater + raised outer edge
        dh = -0.18 * (1 - edge * edge) + (edge > 0.72 && edge < 0.92 ? 0.09 : 0);
      } else if (teFrac < 0.84) {
        // Borderline dog-ear peaks around rim
        dh = edge > 0.74 && edge < 0.92 ? 0.075 : 0;
      } else {
        // Nominal flat emerald plateau
        dh = 0.014 * Math.cos(nx * 1.4) * Math.cos(nz * 1.4);
      }
      pos.setY(i, dh);
    }
    topGeo.computeVertexNormals();
    const spiCap = ctx.addMesh(
      topGeo,
      new THREE.MeshStandardMaterial({
        map: spiTex,
        color: spiTex ? 0xffffff : 0x34d399,
        roughness: 0.28,
        metalness: 0.12,
      }),
      [stage2X, padTopY + depositH + 0.038, 0],
      [0, 0, 0],
      false
    );
    spiCap.userData.probe = {
      label: 'Koh Young 3D SPI Rainbow Height Topography',
      value: res.arPass
        ? `PASS · Nominal brick height ${res.predictedDepositHeightUm.toFixed(0)} µm (${res.transferEfficiencyPct.toFixed(1)}% TE)`
        : `FAIL · Scooped / Insufficient Volume (AR ${res.areaRatio.toFixed(3)} < ${res.arMinRequired})`,
    };
  }

  // Sleek Overhead Koh Young 3D SPI Optical Sensor Head + Dual Angled Laser Sheets
  if (ctx.showFields) {
    const spiY = padTopY + 2.35;
    const spiHead = ctx.addMesh(
      new THREE.BoxGeometry(2.1, 0.26, 0.56),
      new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.35, metalness: 0.75 }),
      [stage2X, spiY, 0],
      [0, 0, 0],
      false
    );
    spiHead.userData.probe = {
      label: 'Koh Young 3D SPI Dual-Projection Moiré Optical Head',
      value: `Active shadow-free structured-light height/volume profilometry (Window 70–130%)`,
    };
    // Center camera lens barrel
    ctx.addMesh(
      new THREE.CylinderGeometry(0.14, 0.17, 0.14, 18),
      new THREE.MeshStandardMaterial({ color: 0x38bdf8, emissive: 0x0284c7, emissiveIntensity: 0.6 }),
      [stage2X, spiY - 0.17, 0],
      [0, 0, 0],
      false
    );

    const laserColor = res.arPass && res.spiWindowPass ? 0x34d399 : 0xf59e0b;
    const sheetMat = new THREE.MeshBasicMaterial({
      color: laserColor,
      transparent: true,
      opacity: 0.13,
      side: THREE.DoubleSide,
      depthWrite: false,
    });

    // Dual-projection angled laser curtains converging onto the paste deposit
    const sheetL = ctx.addMesh(new THREE.PlaneGeometry(padW + 0.9, 2.2), sheetMat, [stage2X - 0.48, spiY * 0.56, 0], [0, 0, -0.22], false, false);
    const sheetR = ctx.addMesh(new THREE.PlaneGeometry(padW + 0.9, 2.2), sheetMat, [stage2X + 0.48, spiY * 0.56, 0], [0, 0, 0.22], false, false);
    const laserLine = ctx.addMesh(
      new THREE.BoxGeometry(padW + 0.75, 0.028, 0.028),
      new THREE.MeshBasicMaterial({ color: laserColor }),
      [stage2X, padTopY + depositH + 0.06, 0],
      [0, 0, 0],
      false,
      false
    );
    ctx.addAnimator((t) => {
      const zScan = Math.sin(t * 1.6) * (padL * 0.46);
      sheetL.position.z = zScan;
      sheetR.position.z = zScan;
      laserLine.position.z = zScan;
    });
  }

  // ==========================================================================
  // CRISP, WELL-SPACED, ZERO-OVERLAP CAD DIMENSIONS & STAGE LABELS
  // ==========================================================================
  ctx.addCadDimension(
    [stage1X - padW * 0.5, topY + 0.08, boardD * 0.5 + 0.32],
    [stage1X + padW * 0.5, topY + 0.08, boardD * 0.5 + 0.32],
    `W = ${fmtLen(wRaw)} (${res.ballsAcrossWidth.toFixed(1)} balls)`,
    [0, 0.18, 0.14],
    '#53d1cc'
  );
  ctx.addCadDimension(
    [stage1X - stageFoilW * 0.5 - 0.32, padTopY, 0],
    [stage1X - stageFoilW * 0.5 - 0.32, padTopY + foilH, 0],
    `T = ${fmtLen(tRaw)}`,
    [-0.65, 0, 0],
    '#ddbb83'
  );

  ctx.addCadTag(
    [stage1X, padTopY + foilH + 1.18, 0],
    `1. STENCIL APERTURE · AR ${res.areaRatio.toFixed(2)} · ${res.selectedPowder}`,
    res.fiveBallPass && res.arPass ? '#53d1cc' : '#fca5a5',
    2.55
  );
  ctx.addCadTag(
    [stage2X, padTopY + 2.88, 0],
    `2. 3D SPI BRICK · TE ${res.transferEfficiencyPct.toFixed(0)}% · ${res.predictedDepositHeightUm.toFixed(0)} µm`,
    res.arPass && res.spiWindowPass ? '#6ee7b7' : '#fde68a',
    2.55
  );

  return { pos: [0.4, 4.9, 8.6], target: [0, 0.65, 0] };
}
