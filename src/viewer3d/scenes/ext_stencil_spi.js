// ============================================================================
// 3D Macro CAD Scene: SMT Stencil Aperture, Paste Volume & 3D SPI (IPC-7525B)
// - Real THREE.ExtrudeGeometry stencil foil with physical aperture hole(s)
//   for Rectangle, Rounded Rectangle, Circle, Home-Plate & QFN Window-Pane!
// - Copper + ENIG PCB pad, LPI solder mask frame, glossy 3D solder paste deposit
//   whose height/volume dynamically scales with Transfer Efficiency (TE%)
// - Shows wall-clinging red/amber trapped paste when Area Ratio < AR_min
// - Animated gentle stencil separation lift + optional 3D SPI laser scan plane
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
  // Inverted home-plate: inner right corners chamfered at 45°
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

export function buildExtStencilSpiScene(ctx, inputs, res, globalOpts) {
  const isMetric = globalOpts?.units === 'Metric';
  const fmtLen = (mm) =>
    isMetric
      ? `${Number(mm).toFixed(3)} mm`
      : `${(mm / 0.0254).toFixed(2)} mil (${Number(mm).toFixed(3)} mm)`;

  // Normalize aperture footprint cleanly to ~2.4..3.2 scene units across
  const refSpanMm = Math.max(res.apertureWidthMm || 0.25, res.apertureLengthMm || 0.6, 0.2);
  const scale = 2.6 / refSpanMm;

  const padWVis = Math.max(0.75, Math.min(3.4, res.apertureWidthMm * scale));
  const padLVis = Math.max(0.75, Math.min(3.4, res.apertureLengthMm * scale));
  // Exaggerate foil thickness slightly for dramatic macro clarity while keeping AR visually truthful
  const foilTVis = Math.max(0.24, Math.min(1.15, res.stencilThicknessMm * scale * 0.95));

  const boardW = Math.max(5.8, padWVis + 2.8);
  const boardD = Math.max(5.0, padLVis + 2.4);
  const boardH = 0.56;
  const topY = boardH * 0.5;

  // 1. Solid PCB Substrate + LPI Solder Mask Frame + Exposed Copper/ENIG Pad
  const sub = ctx.addMesh(
    new THREE.BoxGeometry(boardW, boardH, boardD),
    ctx.mats.fr4Core,
    [0, 0, 0]
  );
  sub.userData.probe = {
    label: 'FR-4 PCB Substrate',
    value: `Pad ${fmtLen(res.apertureWidthMm)} × ${fmtLen(res.apertureLengthMm)}`,
  };

  // Solder mask surround with opening around pad
  const maskH = 0.055;
  const maskShape = new THREE.Shape();
  maskShape.moveTo(-boardW / 2, -boardD / 2);
  maskShape.lineTo(boardW / 2, -boardD / 2);
  maskShape.lineTo(boardW / 2, boardD / 2);
  maskShape.lineTo(-boardW / 2, boardD / 2);
  maskShape.closePath();
  const openMargin = 0.14;
  maskShape.holes.push(
    makeRoundedRectPath(0, 0, padWVis + openMargin * 2, padLVis + openMargin * 2, 0.08)
  );
  const maskGeo = new THREE.ExtrudeGeometry(maskShape, { depth: maskH, bevelEnabled: false });
  maskGeo.rotateX(-Math.PI / 2);
  const maskMesh = ctx.addMesh(
    maskGeo,
    ctx.mats.fr4Mask,
    [0, topY, 0],
    [0, 0, 0],
    false
  );
  maskMesh.userData.probe = {
    label: 'LPI Solder Mask Opening (NSMD)',
    value: `Pad clearance around copper land`,
  };

  // Copper + Gold ENIG Pad
  const cuH = 0.07;
  const enigH = 0.018;
  const padGeo =
    res.apertureShape === 'Circle'
      ? new THREE.CylinderGeometry(padWVis * 0.52, padWVis * 0.52, cuH, 36)
      : new THREE.BoxGeometry(padWVis * 1.04, cuH, padLVis * 1.04);
  const padMesh = ctx.addMesh(padGeo, ctx.mats.copper, [0, topY + cuH * 0.5, 0]);
  const enigGeo =
    res.apertureShape === 'Circle'
      ? new THREE.CylinderGeometry(padWVis * 0.50, padWVis * 0.50, enigH, 36)
      : new THREE.BoxGeometry(padWVis * 1.02, enigH, padLVis * 1.02);
  const enigMesh = ctx.addMesh(
    enigGeo,
    ctx.mats.gold,
    [0, topY + cuH + enigH * 0.5, 0],
    [0, 0, 0],
    false
  );
  const padProbe = {
    label: res.qfnWindow ? 'QFN Exposed Thermal Pad (ENIG)' : 'PCB SMT Copper + ENIG Land Pad',
    value: `${fmtLen(res.apertureWidthMm)} × ${fmtLen(res.apertureLengthMm)}`,
  };
  padMesh.userData.probe = padProbe;
  enigMesh.userData.probe = padProbe;

  const padTopY = topY + cuH + enigH;

  // 2. Build Aperture Path(s) matching exact selected shape
  const aperturePaths = [];
  if (res.apertureShape === 'Circle') {
    const p = new THREE.Path();
    p.absarc(0, 0, padWVis * 0.5, 0, Math.PI * 2, false);
    aperturePaths.push(p);
  } else if (res.apertureShape === 'Rounded Rectangle') {
    aperturePaths.push(
      makeRoundedRectPath(0, 0, padWVis, padLVis, (res.cornerRadiusMm || 0.05) * scale)
    );
  } else if (res.apertureShape === 'Home-Plate') {
    aperturePaths.push(
      makeHomePlatePath(0, 0, padWVis, padLVis, (res.homePlateTrimPct || 20) / 100)
    );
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

  // 3. 3D Solder Paste Deposit(s) on PCB Pad (height scales with Transfer Efficiency %)
  const teFrac = Math.max(0.18, Math.min(1.05, (res.transferEfficiencyPct || 80) / 100));
  const depositH = foilTVis * teFrac;
  const pasteMat = new THREE.MeshStandardMaterial({
    color: res.arPass ? '#b8c3ce' : '#c9a690',
    roughness: 0.42,
    metalness: 0.62,
  });

  for (const apPath of aperturePaths) {
    const sh = makeShapeFromPath(apPath);
    const pGeo = new THREE.ExtrudeGeometry(sh, {
      depth: depositH,
      bevelEnabled: true,
      bevelThickness: Math.min(0.045, depositH * 0.18),
      bevelSize: 0.025,
      bevelSegments: 3,
      curveSegments: 24,
    });
    pGeo.rotateX(-Math.PI / 2);
    const pasteMesh = ctx.addMesh(pGeo, pasteMat, [0, padTopY, 0]);
    pasteMesh.userData.probe = {
      label: `Printed Solder Paste Deposit (${res.selectedPowder})`,
      value: `TE ${res.transferEfficiencyPct.toFixed(1)}% · Vol ${res.predictedVolumeNl.toFixed(1)} nL · h=${res.predictedDepositHeightUm.toFixed(0)} µm`,
    };
  }

  // 4. Elevated 3D Stencil Foil with Real Cutout Aperture(s) (animated separation stroke!)
  const foilW = boardW * 0.92;
  const foilD = ctx.cutaway ? boardD * 0.56 : boardD * 0.9;
  const foilZOffset = ctx.cutaway ? -boardD * 0.20 : 0;

  const foilShape = new THREE.Shape();
  foilShape.moveTo(-foilW / 2, -foilD / 2 + foilZOffset);
  foilShape.lineTo(foilW / 2, -foilD / 2 + foilZOffset);
  foilShape.lineTo(foilW / 2, foilD / 2 + foilZOffset);
  foilShape.lineTo(-foilW / 2, foilD / 2 + foilZOffset);
  foilShape.closePath();

  // Only cut holes that lie inside the foil shape (in full mode all holes; in cutaway slice, still show complete foil lifted above)
  const fullFoilShape = new THREE.Shape();
  fullFoilShape.moveTo(-foilW / 2, -boardD * 0.44);
  fullFoilShape.lineTo(foilW / 2, -boardD * 0.44);
  fullFoilShape.lineTo(foilW / 2, boardD * 0.44);
  fullFoilShape.lineTo(-foilW / 2, boardD * 0.44);
  fullFoilShape.closePath();
  for (const apPath of aperturePaths) {
    fullFoilShape.holes.push(apPath);
  }

  const foilColor =
    res.stencilTech === 'Electroformed Nickel'
      ? '#dcd8cc'
      : res.stencilTech === 'Laser + Nano-Coated'
      ? '#9ac5d8'
      : '#c2ccd6';

  const foilMat = new THREE.MeshPhysicalMaterial({
    color: foilColor,
    roughness:
      res.stencilTech === 'Electroformed Nickel'
        ? 0.14
        : res.stencilTech === 'Laser + Nano-Coated'
        ? 0.18
        : 0.28,
    metalness: 0.86,
    clearcoat: res.stencilTech === 'Laser + Nano-Coated' ? 0.85 : 0.15,
    transparent: ctx.cutaway,
    opacity: ctx.cutaway ? 0.72 : 0.96,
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
  foilMesh.receiveShadow = true;
  foilMesh.userData.probe = {
    label: `${res.stencilTech} Stencil Foil`,
    value: `T=${fmtLen(res.stencilThicknessMm)} · AR=${res.areaRatio.toFixed(3)} (min ${res.arMinRequired})`,
  };
  foilGroup.add(foilMesh);

  // If Area Ratio fails (< AR_min), show glowing amber/red stuck solder paste clinging to aperture walls!
  if (!res.arPass) {
    const stuckMat = new THREE.MeshStandardMaterial({
      color: '#ef4444',
      emissive: '#dc2626',
      emissiveIntensity: 0.55,
      roughness: 0.45,
      transparent: true,
      opacity: 0.78,
    });
    for (const apPath of aperturePaths) {
      const sh = makeShapeFromPath(apPath);
      const sGeo = new THREE.ExtrudeGeometry(sh, {
        depth: foilTVis * 0.45,
        bevelEnabled: false,
        curveSegments: 20,
      });
      sGeo.rotateX(-Math.PI / 2);
      const stuck = new THREE.Mesh(sGeo, stuckMat);
      stuck.position.y = foilTVis * 0.35;
      stuck.scale.set(0.92, 1, 0.92);
      stuck.userData.probe = {
        label: 'WALL-TRAPPED PASTE (AR < Min!)',
        value: `Insufficient Area Ratio (${res.areaRatio.toFixed(3)} < ${res.arMinRequired}) — paste sticks to walls`,
      };
      foilGroup.add(stuck);
    }
  }

  const baseLiftY = padTopY + depositH + 0.55;
  foilGroup.position.y = baseLiftY;
  ctx.root.add(foilGroup);

  // Gentle cyclic stencil separation animation
  ctx.addAnimator((t) => {
    const lift = 0.5 * (1 + Math.sin(t * 1.15));
    foilGroup.position.y = padTopY + depositH + 0.32 + lift * 0.55;
  });

  // 5. Optional 3D SPI Laser Inspection Scan Plane when Fields ON
  if (ctx.showFields) {
    const spiColor = res.spiWindowPass && res.arPass ? '#34d399' : '#f59e0b';
    const scanPlane = ctx.addMesh(
      new THREE.PlaneGeometry(padWVis + 1.2, 0.65),
      new THREE.MeshBasicMaterial({
        color: spiColor,
        transparent: true,
        opacity: 0.22,
        side: THREE.DoubleSide,
      }),
      [0, padTopY + depositH * 0.5 + 0.12, 0],
      [0, 0, 0],
      false,
      false
    );
    const laserBar = ctx.addMesh(
      new THREE.BoxGeometry(padWVis + 1.2, 0.022, 0.022),
      new THREE.MeshBasicMaterial({ color: spiColor }),
      [0, padTopY + depositH + 0.04, 0],
      [0, 0, 0],
      false,
      false
    );
    ctx.addAnimator((t) => {
      const zScan = Math.sin(t * 1.6) * (padLVis * 0.55);
      scanPlane.position.z = zScan;
      laserBar.position.z = zScan;
    });
  }

  // 6. Clean External CAD Dimensions & Tags
  ctx.addCadDimension(
    [-padWVis * 0.5, topY + 0.08, boardD * 0.5 + 0.32],
    [padWVis * 0.5, topY + 0.08, boardD * 0.5 + 0.32],
    `W = ${fmtLen(res.apertureWidthMm)}`,
    [0, 0.2, 0.1],
    '#53d1cc'
  );
  ctx.addCadDimension(
    [boardW * 0.5 + 0.3, baseLiftY, 0],
    [boardW * 0.5 + 0.3, baseLiftY + foilTVis, 0],
    `T = ${fmtLen(res.stencilThicknessMm)}`,
    [0.55, 0, 0],
    '#ddbb83'
  );
  ctx.addCadTag(
    [0, baseLiftY + foilTVis + 0.65, 0],
    `AR = ${res.areaRatio.toFixed(3)} (≥ ${res.arMinRequired}) · TE ${res.transferEfficiencyPct.toFixed(0)}% · ${res.predictedVolumeNl.toFixed(1)} nL`,
    res.arPass ? '#6ee7b7' : '#fca5a5',
    2.4
  );

  return { pos: [4.8, 4.1, 6.0], target: [0, 0.55, 0] };
}
