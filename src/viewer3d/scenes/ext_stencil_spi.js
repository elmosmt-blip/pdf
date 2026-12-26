// ============================================================================
// 3D Macro CAD Scene: EXT-6 SMT Stencil Aperture, Paste Release & 3D SPI
// Visual grammar: Koh Young KY8030 3D SPI + IPC-7525B / Indium Corp Macro View
// - Real 3D SPI False-Color Height Topography Mesh on the printed paste brick
//   (emerald nominal brick vs amber dog-ear edges vs red collapsed AR<0.66!)
// - Individual metallic SAC305 Solder Powder Micro-Spheres (InstancedMesh)
//   scaled to J-STD-005 Type 3/4/5/6 proving the 5-Ball Rule visually in 3D!
// - Angled 60° Stainless-Steel Squeegee Blade + Rolling Paste Bead on stencil
// - Area Ratio A_wall (amber wall friction) vs A_open (emerald pad adhesion)
// - Step-Down Relief Cavity (ΔT pocket + K1 keepout) when stepNeeded is true
// - Dual-Projection Koh Young 3D SPI Optical Moiré Laser Scan Curtain
// ============================================================================
import * as THREE from 'three';

function makeRoundedRectPath(cx, cy, w, l, r) {
  const path = new THREE.Path();
  const hw = w * 0.5;
  const hl = l * 0.5;
  const rad = Math.min(r, hw * 0.95, hl * 0.95);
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
  const pts = path.getPoints(28);
  if (pts.length > 0) {
    sh.moveTo(pts[0].x, pts[0].y);
    for (let i = 1; i < pts.length; i++) sh.lineTo(pts[i].x, pts[i].y);
    sh.closePath();
  }
  return sh;
}

// Procedural Koh Young 3D SPI Height-Map False-Color Texture!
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
      // Simulate real 3D SPI height profile:
      // - Clean AR: flat emerald plateau (100%) tapering softly at bevel
      // - Low AR / marginal: dog-ear ridges near perimeter + scooped central valley!
      let h;
      if (arPass && teFrac >= 0.85) {
        h = edge > 0.86 ? 0.65 + (1 - edge) * 2.2 : 0.92 + 0.06 * Math.cos(nx * 2) * Math.cos(ny * 2);
      } else if (arPass) {
        // Mild dog-ear rim
        const dogEar = Math.exp(-Math.pow((edge - 0.78) / 0.14, 2)) * 0.28;
        h = 0.72 + dogEar - (edge > 0.9 ? (edge - 0.9) * 3.0 : 0);
      } else {
        // Insufficient release / scooped center!
        const valley = (1 - edge * edge) * 0.45;
        h = Math.max(0.15, 0.55 - valley + (edge > 0.75 && edge < 0.9 ? 0.22 : 0));
      }

      // Koh Young rainbow SPI colormap: blue (low) -> cyan -> emerald (nominal) -> amber/red (dog-ear peak)
      let r, g, b;
      if (h < 0.38) {
        const u = h / 0.38;
        r = 25; g = Math.round(70 + 130 * u); b = 235;
      } else if (h < 0.72) {
        const u = (h - 0.38) / 0.34;
        r = Math.round(25 + 35 * u); g = Math.round(200 + 35 * u); b = Math.round(235 - 140 * u);
      } else if (h < 0.96) {
        const u = (h - 0.72) / 0.24;
        r = Math.round(60 + 190 * u); g = Math.round(235 - 35 * u); b = Math.round(95 - 70 * u);
      } else {
        const u = Math.min(1, (h - 0.96) / 0.2);
        r = 250; g = Math.round(200 - 140 * u); b = 25;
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
    isMetric
      ? `${Number(mm).toFixed(3)} mm`
      : `${(mm / 0.0254).toFixed(2)} mil (${Number(mm).toFixed(3)} mm)`;

  const refSpanMm = Math.max(res.apertureWidthMm || 0.25, res.apertureLengthMm || 0.6, 0.2);
  const scale = 2.65 / refSpanMm;

  const padWVis = Math.max(0.8, Math.min(3.3, res.apertureWidthMm * scale));
  const padLVis = Math.max(0.8, Math.min(3.3, res.apertureLengthMm * scale));
  const foilTVis = Math.max(0.28, Math.min(1.1, res.stencilThicknessMm * scale * 0.95));

  const boardW = Math.max(6.2, padWVis + 3.0);
  const boardD = Math.max(5.4, padLVis + 2.6);
  const boardH = 0.56;
  const topY = boardH * 0.5;

  // 1. Solid PCB Substrate + LPI Solder Mask Frame + Copper/ENIG Pad
  const sub = ctx.addMesh(
    new THREE.BoxGeometry(boardW, boardH, boardD),
    ctx.mats.fr4Core,
    [0, 0, 0]
  );
  sub.userData.probe = {
    label: 'FR-4 PCB Substrate',
    value: `Pad ${fmtLen(res.apertureWidthMm)} × ${fmtLen(res.apertureLengthMm)}`,
  };

  const maskH = 0.055;
  const maskShape = new THREE.Shape();
  maskShape.moveTo(-boardW / 2, -boardD / 2);
  maskShape.lineTo(boardW / 2, -boardD / 2);
  maskShape.lineTo(boardW / 2, boardD / 2);
  maskShape.lineTo(-boardW / 2, boardD / 2);
  maskShape.closePath();
  maskShape.holes.push(makeRoundedRectPath(0, 0, padWVis + 0.28, padLVis + 0.28, 0.08));
  const maskGeo = new THREE.ExtrudeGeometry(maskShape, { depth: maskH, bevelEnabled: false });
  maskGeo.rotateX(-Math.PI / 2);
  ctx.addMesh(maskGeo, ctx.mats.fr4Mask, [0, topY, 0], [0, 0, 0], false);

  const cuH = 0.07;
  const enigH = 0.02;
  const padGeo =
    res.apertureShape === 'Circle'
      ? new THREE.CylinderGeometry(padWVis * 0.52, padWVis * 0.52, cuH, 36)
      : new THREE.BoxGeometry(padWVis * 1.04, cuH, padLVis * 1.04);
  const padMesh = ctx.addMesh(padGeo, ctx.mats.copper, [0, topY + cuH * 0.5, 0]);
  const enigGeo =
    res.apertureShape === 'Circle'
      ? new THREE.CylinderGeometry(padWVis * 0.50, padWVis * 0.50, enigH, 36)
      : new THREE.BoxGeometry(padWVis * 1.02, enigH, padLVis * 1.02);
  const enigMesh = ctx.addMesh(enigGeo, ctx.mats.gold, [0, topY + cuH + enigH * 0.5, 0], [0, 0, 0], false);
  const padProbe = {
    label: res.qfnWindow ? 'QFN Exposed Thermal Pad (A_open)' : 'ENIG Copper SMT Pad (A_open Adhesion)',
    value: `${fmtLen(res.apertureWidthMm)} × ${fmtLen(res.apertureLengthMm)}`,
  };
  padMesh.userData.probe = padProbe;
  enigMesh.userData.probe = padProbe;

  // Emerald pad adhesion perimeter glow ring (A_open)
  const padTopY = topY + cuH + enigH;

  // 2. Build Aperture Path(s)
  const aperturePaths = [];
  if (res.apertureShape === 'Circle') {
    const p = new THREE.Path();
    p.absarc(0, 0, padWVis * 0.5, 0, Math.PI * 2, false);
    aperturePaths.push(p);
  } else if (res.apertureShape === 'Rounded Rectangle') {
    aperturePaths.push(makeRoundedRectPath(0, 0, padWVis, padLVis, (res.cornerRadiusMm || 0.05) * scale));
  } else if (res.apertureShape === 'Home-Plate') {
    aperturePaths.push(makeHomePlatePath(0, 0, padWVis, padLVis, (res.homePlateTrimPct || 20) / 100));
  } else if (res.apertureShape === 'QFN Window-Pane' && res.qfnWindow) {
    const q = res.qfnWindow;
    const pw = Math.max(0.14, q.paneWidthMm * scale);
    const pl = Math.max(0.14, q.paneLengthMm * scale);
    const web = Math.max(0.06, q.webWidthMm * scale);
    const spanX = q.gridX * pw + (q.gridX - 1) * web;
    const spanZ = q.gridY * pl + (q.gridY - 1) * web;
    for (let ix = 0; ix < q.gridX; ix++) {
      for (let iy = 0; iy < q.gridY; iy++) {
        const cx = -spanX * 0.5 + pw * 0.5 + ix * (pw + web);
        const cy = -spanZ * 0.5 + pl * 0.5 + iy * (pl + web);
        aperturePaths.push(makeRoundedRectPath(cx, cy, pw, pl, Math.min(pw, pl) * 0.12));
      }
    }
  } else {
    aperturePaths.push(makeRoundedRectPath(0, 0, padWVis, padLVis, 0.02));
  }

  // 3. 3D Solder Paste Brick with Real Koh Young 3D SPI False-Color Topography!
  const teFrac = Math.max(0.22, Math.min(1.05, (res.transferEfficiencyPct || 85) / 100));
  const depositH = foilTVis * teFrac;
  const spiTex = ctx.showFields ? createSpiTopographyTexture(res.arPass, teFrac) : null;

  const pasteSideMat = new THREE.MeshStandardMaterial({
    color: ctx.showFields ? (res.arPass ? '#34d399' : '#f59e0b') : '#9aa6b2',
    roughness: 0.36,
    metalness: ctx.showFields ? 0.25 : 0.68,
  });

  for (const apPath of aperturePaths) {
    const sh = makeShapeFromPath(apPath);
    const pGeo = new THREE.ExtrudeGeometry(sh, {
      depth: depositH,
      bevelEnabled: true,
      bevelThickness: Math.min(0.04, depositH * 0.16),
      bevelSize: 0.022,
      bevelSegments: 3,
      curveSegments: 24,
    });
    pGeo.rotateX(-Math.PI / 2);
    const pasteMesh = ctx.addMesh(pGeo, pasteSideMat, [0, padTopY, 0]);
    pasteMesh.userData.probe = {
      label: `3D SPI Solder Paste Deposit (${res.selectedPowder})`,
      value: `TE ${res.transferEfficiencyPct.toFixed(1)}% · Vol ${res.predictedVolumeNl.toFixed(1)} nL · h=${res.predictedDepositHeightUm.toFixed(0)} µm`,
    };
  }

  // Vertex-displaced 3D SPI Height Topography Surface capping the main paste deposit!
  if (ctx.showFields && res.apertureShape !== 'QFN Window-Pane') {
    const topGeo = new THREE.PlaneGeometry(padWVis * 0.96, padLVis * 0.96, 18, 18);
    topGeo.rotateX(-Math.PI / 2);
    const pos = topGeo.attributes.position;
    for (let i = 0; i < pos.count; i++) {
      const nx = pos.getX(i) / (padWVis * 0.48);
      const nz = pos.getZ(i) / (padLVis * 0.48);
      const edge = Math.max(Math.abs(nx), Math.abs(nz));
      let dh = 0;
      if (!res.arPass) {
        // Pronounced central scooping valley + sharp dog-ear edge ridges
        dh = -0.14 * (1 - edge * edge) + (edge > 0.72 && edge < 0.92 ? 0.08 : 0);
      } else if (teFrac < 0.85) {
        dh = edge > 0.74 && edge < 0.92 ? 0.055 : 0;
      } else {
        dh = 0.015 * Math.cos(nx * 1.4) * Math.cos(nz * 1.4);
      }
      pos.setY(i, dh);
    }
    topGeo.computeVertexNormals();
    const spiCap = ctx.addMesh(
      topGeo,
      new THREE.MeshStandardMaterial({
        map: spiTex,
        color: spiTex ? 0xffffff : 0x34d399,
        roughness: 0.3,
        metalness: 0.18,
      }),
      [0, padTopY + depositH + 0.044, 0],
      [0, 0, 0],
      false
    );
    spiCap.userData.probe = {
      label: 'Koh Young 3D SPI Height Topography',
      value: res.arPass
        ? `Nominal brick release · h=${res.predictedDepositHeightUm.toFixed(0)} µm (${res.transferEfficiencyPct.toFixed(0)}% TE)`
        : `Scooped / Dog-Ear Defect Risk (AR ${res.areaRatio.toFixed(3)} < ${res.arMinRequired})`,
    };
  }

  // 4. Individual Metallic SAC305 Solder Powder Micro-Spheres (IPC-7525B 5-Ball Rule!)
  const ballDiamUm = res.powderMaxMicron || 45;
  const ballsAcross = Math.max(2, Math.min(10, Math.round(res.ballsAcrossWidth || 5)));
  const ballR = Math.max(0.05, Math.min(0.16, (padWVis / ballsAcross) * 0.44));
  const fiveBallPass = ballsAcross >= 5;

  const sphereGeo = new THREE.SphereGeometry(ballR, 12, 10);
  const sphereMat = new THREE.MeshStandardMaterial({
    color: fiveBallPass ? 0xe2e8f0 : 0xfb7185,
    emissive: fiveBallPass ? 0x1e293b : 0xb91c1c,
    emissiveIntensity: fiveBallPass ? 0.12 : 0.45,
    roughness: 0.18,
    metalness: 0.92,
  });

  // Pack a crisp showcase row + cluster of solder powder micro-spheres right across width W!
  const sphereCount = ballsAcross * 3;
  const instBalls = new THREE.InstancedMesh(sphereGeo, sphereMat, sphereCount);
  const dummy = new THREE.Object3D();
  let bIdx = 0;
  for (let row = 0; row < 3; row++) {
    const zRow = (row - 1) * ballR * 2.15;
    for (let col = 0; col < ballsAcross; col++) {
      const xCol = -padWVis * 0.46 + ballR + (col / Math.max(1, ballsAcross - 1)) * (padWVis * 0.92 - ballR * 2);
      dummy.position.set(xCol, padTopY + depositH + ballR * 1.15, zRow);
      dummy.updateMatrix();
      instBalls.setMatrixAt(bIdx++, dummy.matrix);
    }
  }
  instBalls.instanceMatrix.needsUpdate = true;
  instBalls.userData.probe = {
    label: `J-STD-005 ${res.selectedPowder} Solder Powder (5-Ball Rule)`,
    value: `Max Ø ${ballDiamUm} µm · ${res.ballsAcrossWidth.toFixed(1)} balls fit across W (${fiveBallPass ? 'PASS ≥ 5' : 'CLOG RISK < 5'})`,
  };
  ctx.root.add(instBalls);

  // 5. Elevated Stainless-Steel Stencil Foil + Step-Down Cavity + 60° Squeegee Blade!
  const foilW = boardW * 0.94;
  const foilD = boardD * 0.88;
  const fullFoilShape = new THREE.Shape();
  fullFoilShape.moveTo(-foilW / 2, -foilD / 2);
  fullFoilShape.lineTo(foilW / 2, -foilD / 2);
  fullFoilShape.lineTo(foilW / 2, foilD / 2);
  fullFoilShape.lineTo(-foilW / 2, foilD / 2);
  fullFoilShape.closePath();
  for (const apPath of aperturePaths) {
    fullFoilShape.holes.push(apPath);
  }

  const foilColor =
    res.stencilTech === 'Electroformed Nickel'
      ? '#e2dccb'
      : res.stencilTech === 'Laser + Nano-Coated'
      ? '#7dd3fc'
      : '#b8c4d0';

  const foilMat = new THREE.MeshPhysicalMaterial({
    color: foilColor,
    roughness: res.stencilTech === 'Electroformed Nickel' ? 0.14 : 0.24,
    metalness: 0.88,
    clearcoat: res.stencilTech === 'Laser + Nano-Coated' ? 0.88 : 0.2,
    transparent: true,
    opacity: ctx.cutaway ? 0.56 : 0.82,
  });

  const foilGroup = new THREE.Group();
  const foilGeo = new THREE.ExtrudeGeometry(fullFoilShape, {
    depth: foilTVis,
    bevelEnabled: false,
    curveSegments: 24,
  });
  foilGeo.rotateX(-Math.PI / 2);
  const foilMesh = new THREE.Mesh(foilGeo, foilMat);
  foilMesh.castShadow = true;
  foilMesh.userData.probe = {
    label: `${res.stencilTech} Stencil Foil`,
    value: `T=${fmtLen(res.stencilThicknessMm)} · AR=${res.areaRatio.toFixed(3)} (min ${res.arMinRequired})`,
  };
  foilGroup.add(foilMesh);

  // Glowing Area-Ratio Wall Friction Rim lining the aperture opening (shows A_wall!)
  const wallRimColor = res.arPass ? 0x53d1cc : 0xff4455;
  const wallRimMat = new THREE.MeshBasicMaterial({
    color: wallRimColor,
    transparent: true,
    opacity: res.arPass ? 0.55 : 0.85,
  });
  const rimFrame = new THREE.Mesh(
    new THREE.BoxGeometry(padWVis + 0.06, foilTVis + 0.02, 0.03),
    wallRimMat
  );
  rimFrame.position.set(0, foilTVis * 0.5, padLVis * 0.5 + 0.02);
  const rimFrameB = rimFrame.clone();
  rimFrameB.position.z = -(padLVis * 0.5 + 0.02);
  foilGroup.add(rimFrame, rimFrameB);

  // Step-Down Stencil Relief Shoulder (visible when stepAnalysis.stepNeeded is true!)
  if (res.stepAnalysis?.stepNeeded) {
    const stepH = Math.max(0.12, foilTVis * 0.42);
    const stepShoulder = new THREE.Mesh(
      new THREE.BoxGeometry(foilW * 0.22, stepH, foilD),
      new THREE.MeshStandardMaterial({ color: 0xddbb83, roughness: 0.28, metalness: 0.85 })
    );
    stepShoulder.position.set(foilW * 0.39, foilTVis + stepH * 0.5, 0);
    stepShoulder.userData.probe = {
      label: 'Step-Down Foil Relief Shoulder (IPC-7525B)',
      value: `ΔT = ${Number(res.stepAnalysis.stepDeltaMm || 0).toFixed(3)} mm · Keepout K1 ≥ ${Number(res.stepAnalysis.requiredK1Mm || 0).toFixed(2)} mm`,
    };
    foilGroup.add(stepShoulder);
  }

  // Angled 60° Stainless-Steel Squeegee Blade + Rolling Solder Paste Bead on the rear stencil edge!
  const blade = new THREE.Mesh(
    new THREE.BoxGeometry(foilW * 0.72, 0.85, 0.065),
    new THREE.MeshStandardMaterial({ color: 0xdbe4ee, roughness: 0.18, metalness: 0.94 })
  );
  blade.rotation.x = -Math.PI / 6; // classic 60° print attack angle
  blade.position.set(0, foilTVis + 0.38, -foilD * 0.36);
  blade.userData.probe = {
    label: '60° Stainless-Steel Squeegee Blade',
    value: 'Rolls solder paste bead smoothly into aperture opening before lift separation',
  };
  foilGroup.add(blade);

  const pasteBead = new THREE.Mesh(
    new THREE.CylinderGeometry(0.16, 0.16, foilW * 0.68, 16),
    new THREE.MeshStandardMaterial({ color: 0x94a3b8, roughness: 0.38, metalness: 0.68 })
  );
  pasteBead.rotation.z = Math.PI * 0.5;
  pasteBead.position.set(0, foilTVis + 0.16, -foilD * 0.25);
  foilGroup.add(pasteBead);

  const baseLiftY = padTopY + depositH + 0.62;
  foilGroup.position.y = baseLiftY;
  ctx.root.add(foilGroup);

  ctx.addAnimator((t) => {
    const lift = 0.5 * (1 + Math.sin(t * 1.1));
    foilGroup.position.y = padTopY + depositH + 0.42 + lift * 0.48;
  });

  // 6. Dual-Projection Koh Young 3D SPI Structured-Light Laser Scan Curtain
  if (ctx.showFields) {
    const spiColor = res.spiWindowPass && res.arPass ? 0x34d399 : 0xf59e0b;
    const scanPlane = ctx.addMesh(
      new THREE.PlaneGeometry(padWVis + 1.35, 0.72),
      new THREE.MeshBasicMaterial({
        color: spiColor,
        transparent: true,
        opacity: 0.20,
        side: THREE.DoubleSide,
      }),
      [0, padTopY + depositH * 0.5 + 0.18, 0],
      [0, 0, 0],
      false,
      false
    );
    const laserBar = ctx.addMesh(
      new THREE.BoxGeometry(padWVis + 1.35, 0.024, 0.024),
      new THREE.MeshBasicMaterial({ color: spiColor }),
      [0, padTopY + depositH + 0.08, 0],
      [0, 0, 0],
      false,
      false
    );
    ctx.addAnimator((t) => {
      const zScan = Math.sin(t * 1.5) * (padLVis * 0.54);
      scanPlane.position.z = zScan;
      laserBar.position.z = zScan;
    });
  }

  // 7. Crisp CAD Dimensions & Callout Tags
  ctx.addCadDimension(
    [-padWVis * 0.5, topY + 0.08, boardD * 0.5 + 0.34],
    [padWVis * 0.5, topY + 0.08, boardD * 0.5 + 0.34],
    `W = ${fmtLen(res.apertureWidthMm)} (${res.ballsAcrossWidth.toFixed(1)} balls)`,
    [0, 0.22, 0.12],
    '#53d1cc'
  );
  ctx.addCadDimension(
    [boardW * 0.5 + 0.34, baseLiftY, 0],
    [boardW * 0.5 + 0.34, baseLiftY + foilTVis, 0],
    `T = ${fmtLen(res.stencilThicknessMm)}`,
    [0.58, 0, 0],
    '#ddbb83'
  );
  ctx.addCadTag(
    [0, baseLiftY + foilTVis + 1.02, 0],
    `AR = ${res.areaRatio.toFixed(3)} (≥ ${res.arMinRequired}) · TE ${res.transferEfficiencyPct.toFixed(0)}% · ${res.selectedPowder}`,
    res.arPass ? '#6ee7b7' : '#fca5a5',
    2.45
  );

  return { pos: [5.1, 4.4, 6.2], target: [0, 0.65, 0] };
}
