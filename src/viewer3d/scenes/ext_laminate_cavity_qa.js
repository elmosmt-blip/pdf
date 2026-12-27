// ============================================================================
// 3D CAD Scene: EXT-15 IPC-4101/4103/4202 Laminates, IPC-6012F §3.3.10 Cavities
// & IPC-TM-650 / IPC-2221 Appendix A Test Coupons
// Flagship CAD Studio integration via SceneManager extCtx:
//   - 'Laminates': Multi-layer sinusoidal over-under woven E-glass bundles,
//                  family-authentic resin matrix, internal Cu planes w/ antipad,
//                  solid half-sectionable center PTH barrel, animated Z-CTE
//                  reflow expansion & barrel-knee thermal stress vectors
//   - 'Cavities':  Multi-layer PCB stack w/ true parametric rounded-corner
//                  milled pocket (Types 1/2/3), recessed RF GaN/MMIC die,
//                  12 curved 3D gold wirebonds to RF shelf microstrips,
//                  perimeter PTH shielding vias & IPC-6012F keepout rings
//   - 'QA & Coupons': Manufacturing panel rail w/ fiducials, tooling holes &
//                  mouse-bite tabs holding silkscreened Coupon A/B (PTH),
//                  Coupon Z (GSG TDR w/ glowing EM wavefront & reflection echo),
//                  and Coupon S (IST serpentine daisy-chain + Kelvin pads)
// ============================================================================
import * as THREE from 'three';

function createStandaloneCtx() {
  const root = new THREE.Group();
  root.name = 'ext-laminate-cavity-qa';
  const animators = [];
  const mats = {
    fr4Mask: new THREE.MeshStandardMaterial({ color: '#1b5c37', roughness: 0.5, metalness: 0.04 }),
    fr4Core: new THREE.MeshStandardMaterial({ color: '#7c8c4c', roughness: 0.72, metalness: 0.02 }),
    copper: new THREE.MeshStandardMaterial({ color: '#d97b38', roughness: 0.24, metalness: 0.88 }),
    copperDark: new THREE.MeshStandardMaterial({ color: '#a85a24', roughness: 0.32, metalness: 0.84 }),
    gold: new THREE.MeshStandardMaterial({ color: '#e5b842', roughness: 0.2, metalness: 0.94 }),
    solder: new THREE.MeshStandardMaterial({ color: '#cfd6de', roughness: 0.22, metalness: 0.9 }),
    icEpoxy: new THREE.MeshStandardMaterial({ color: '#24262b', roughness: 0.55, metalness: 0.08 }),
  };
  return {
    root,
    activeGroup: root,
    mats,
    coreTex: null,
    fr4Tex: null,
    cutaway: false,
    showFields: true,
    addMesh(geo, mat, pos = [0, 0, 0], rot = [0, 0, 0], cast = true, receive = true) {
      const m = new THREE.Mesh(geo, mat);
      m.position.set(pos[0], pos[1], pos[2]);
      m.rotation.set(rot[0], rot[1], rot[2]);
      m.castShadow = cast;
      m.receiveShadow = receive;
      root.add(m);
      return m;
    },
    addLineSegments(points, colorHex = '#94a3b8', opacity = 0.72) {
      const geo = new THREE.BufferGeometry().setFromPoints(points);
      const mat = new THREE.LineBasicMaterial({ color: colorHex, transparent: true, opacity });
      const lines = new THREE.LineSegments(geo, mat);
      root.add(lines);
      return lines;
    },
    addCadDimension() {},
    addCadTag() {},
    addAnimator(fn) {
      animators.push(fn);
    },
    _animators: animators,
  };
}

function createWovenYarnGeo(length, pitch, amplitude, radius, flattenY, phaseSign, alongZ) {
  const segs = 40;
  const pts = [];
  for (let s = 0; s <= segs; s++) {
    const u = -0.5 + s / segs;
    const coord = u * length;
    const waveY = phaseSign * amplitude * Math.cos((Math.PI * coord) / pitch);
    pts.push(alongZ ? new THREE.Vector3(0, waveY, coord) : new THREE.Vector3(coord, waveY, 0));
  }
  const curve = new THREE.CatmullRomCurve3(pts);
  const geo = new THREE.TubeGeometry(curve, segs, radius, 8, false);
  geo.scale(alongZ ? 1.55 : 1.0, flattenY, alongZ ? 1.0 : 1.55);
  geo.computeVertexNormals();
  return geo;
}

function makeRoundedRectPath(cx, cy, w, h, r) {
  const path = new THREE.Path();
  const hw = w * 0.5;
  const hh = h * 0.5;
  const rad = Math.min(r, hw * 0.85, hh * 0.85);
  path.moveTo(cx - hw + rad, cy - hh);
  path.lineTo(cx + hw - rad, cy - hh);
  if (rad > 1e-4) path.quadraticCurveTo(cx + hw, cy - hh, cx + hw, cy - hh + rad);
  path.lineTo(cx + hw, cy + hh - rad);
  if (rad > 1e-4) path.quadraticCurveTo(cx + hw, cy + hh, cx + hw - rad, cy + hh);
  path.lineTo(cx - hw + rad, cy + hh);
  if (rad > 1e-4) path.quadraticCurveTo(cx - hw, cy + hh, cx - hw, cy + hh - rad);
  path.lineTo(cx - hw, cy - hh + rad);
  if (rad > 1e-4) path.quadraticCurveTo(cx - hw, cy - hh, cx - hw + rad, cy - hh);
  path.closePath();
  return path;
}

function createCouponSilkscreenTexture(title, sub1, sub2, pass) {
  if (typeof document === 'undefined') return null;
  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 512;
  const c = canvas.getContext('2d');
  if (!c) return null;

  // Deep matte emerald LPI solder mask with subtle fiberglass micro-weave
  c.fillStyle = '#155433';
  c.fillRect(0, 0, 256, 512);
  c.strokeStyle = 'rgba(72, 175, 108, 0.14)';
  c.lineWidth = 2;
  for (let i = 0; i < 512; i += 10) {
    c.beginPath();
    c.moveTo(0, i);
    c.lineTo(256, i);
    c.stroke();
  }
  for (let i = 0; i < 256; i += 10) {
    c.beginPath();
    c.moveTo(i, 0);
    c.lineTo(i, 512);
    c.stroke();
  }

  // Crisp white silkscreen border frame
  c.strokeStyle = 'rgba(241, 245, 249, 0.72)';
  c.lineWidth = 3;
  c.strokeRect(10, 10, 236, 492);

  // Header band
  c.fillStyle = 'rgba(8, 16, 22, 0.55)';
  c.fillRect(14, 14, 228, 76);

  c.fillStyle = '#f8fafc';
  c.font = '700 22px "IBM Plex Mono", Consolas, monospace';
  c.textAlign = 'center';
  c.fillText(title, 128, 44);

  c.fillStyle = '#cbd5e1';
  c.font = '600 15px "IBM Plex Mono", Consolas, monospace';
  c.fillText(sub1, 128, 72);

  // Bottom status silkscreen pill
  c.fillStyle = pass ? 'rgba(16, 185, 129, 0.25)' : 'rgba(244, 63, 94, 0.28)';
  c.fillRect(22, 438, 212, 48);
  c.strokeStyle = pass ? '#34d399' : '#f43f5e';
  c.lineWidth = 2.5;
  c.strokeRect(22, 438, 212, 48);

  c.fillStyle = pass ? '#6ee7b7' : '#fda4af';
  c.font = '700 18px "IBM Plex Mono", Consolas, monospace';
  c.fillText(sub2, 128, 468);

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

// ============================================================================
// SUBTAB 1: IPC-4101 / 4103 / 4202 LAMINATE Z-CTE WEAVE & PTH BARREL STRESS
// ============================================================================
function buildLaminateStudio(ctx, res) {
  const mat = res?.selectedLaminate;
  const zExpPct = Number(mat?.zExpansionPct) || 2.5;
  const riskColor =
    res?.zExpansionRisk === 'HIGH'
      ? '#f44336'
      : res?.zExpansionRisk === 'MODERATE'
      ? '#f6c343'
      : '#34d399';

  const std = mat?.standard || 'IPC-4101/126';
  const isPtfe = std.includes('4103');
  const isFlex = std.includes('4202');

  const resinColor = isFlex ? '#c46a10' : isPtfe ? '#94a3b8' : '#4a6b38';
  const yarnColor = isPtfe ? '#e2e8f0' : isFlex ? '#fde68a' : '#eef4fa';

  const boardW = 5.8;
  const boardD = 4.4;
  const boardH = 1.65;

  // Solid half-section when Cutaway ON so you look straight into the woven glass & center PTH barrel!
  const zBack = -boardD / 2;
  const zFront = ctx.cutaway ? 0 : boardD / 2;
  const activeD = zFront - zBack;
  const activeCZ = (zFront + zBack) / 2;

  const expGroup = new THREE.Group();
  ctx.root.add(expGroup);

  const addExp = (geo, material, pos = [0, 0, 0], rot = [0, 0, 0], probe = null, cast = true) => {
    const m = new THREE.Mesh(geo, material);
    m.position.set(pos[0], pos[1], pos[2]);
    m.rotation.set(rot[0], rot[1], rot[2]);
    m.castShadow = cast;
    m.receiveShadow = true;
    if (probe) m.userData.probe = probe;
    expGroup.add(m);
    return m;
  };

  // 1. Translucent Resin Dielectric Block (sliced cleanly at zFront)
  const resinMat = new THREE.MeshPhysicalMaterial({
    color: resinColor,
    roughness: 0.28,
    metalness: 0.02,
    transparent: true,
    opacity: ctx.cutaway ? 0.34 : 0.48,
    depthWrite: false,
  });
  addExp(
    new THREE.BoxGeometry(boardW, boardH, activeD),
    resinMat,
    [0, 0, activeCZ],
    [0, 0, 0],
    {
      label: `${std} (${mat?.commercial || 'High-Tg Laminate'})`,
      value: `Dk ${mat?.dk ?? 3.92} · Df ${mat?.df ?? 0.016} · Tg ${mat?.tgC ?? 180}°C · α1/α2 ${mat?.cteZ1Ppm ?? 45}/${mat?.cteZ2Ppm ?? 230} ppm`,
    },
    false
  );

  // 2. Two Stacked Sinusoidal Over-Under Woven E-Glass Prepreg Plies!
  const yarnMat = new THREE.MeshPhysicalMaterial({
    color: yarnColor,
    roughness: 0.34,
    metalness: 0.08,
    emissive: isPtfe ? '#334155' : '#263829',
    emissiveIntensity: 0.18,
  });
  const pitch = 0.72;
  const warpEven = createWovenYarnGeo(boardW - 0.14, pitch, 0.042, 0.095, 0.36, 1, false);
  const warpOdd = createWovenYarnGeo(boardW - 0.14, pitch, 0.042, 0.095, 0.36, -1, false);
  const weftEven = createWovenYarnGeo(activeD - 0.12, pitch, 0.042, 0.095, 0.36, -1, true);
  const weftOdd = createWovenYarnGeo(activeD - 0.12, pitch, 0.042, 0.095, 0.36, 1, true);

  const glassProbe = {
    label: `Woven Fiberglass / Reinforcement (${mat?.family || 'Laminate'})`,
    value: `2-Ply Stack · Reflow ΔZ = ${zExpPct.toFixed(2)}% (${Number(mat?.zExpansionUm || 40).toFixed(0)} µm)`,
  };

  for (const yPly of [-0.36, 0.36]) {
    for (let i = -3; i <= 3; i++) {
      const zPos = i * pitch;
      if (zPos < zBack + 0.15 || zPos > zFront - 0.12) continue;
      addExp(Math.abs(i) % 2 === 0 ? warpEven : warpOdd, yarnMat, [0, yPly, zPos], [0, 0, 0], glassProbe, false);
    }
    for (let j = -3; j <= 3; j++) {
      const xPos = j * pitch;
      if (Math.abs(xPos) > boardW * 0.45) continue;
      addExp(Math.abs(j) % 2 === 0 ? weftEven : weftOdd, yarnMat, [xPos, yPly, activeCZ], [0, 0, 0], glassProbe, false);
    }
  }

  // 3. Outer Electrodeposited Copper Foils + LPI Solder Mask Rim + Internal Copper Planes w/ Antipad!
  const makePlaneWithAntipad = (yPlane, thick, rHole, material, probe) => {
    const sh = new THREE.Shape();
    const hw = boardW / 2;
    if (ctx.cutaway) {
      // Half-plane on z ∈ [zBack, 0] with clean semicircular antipad cutout around center PTH!
      sh.moveTo(-hw, 0);
      sh.lineTo(-rHole, 0);
      sh.absarc(0, 0, rHole, Math.PI, Math.PI * 2, false);
      sh.lineTo(hw, 0);
      sh.lineTo(hw, zBack);
      sh.lineTo(-hw, zBack);
      sh.closePath();
    } else {
      sh.moveTo(-hw, zBack);
      sh.lineTo(hw, zBack);
      sh.lineTo(hw, zFront);
      sh.lineTo(-hw, zFront);
      sh.closePath();
      const hole = new THREE.Path();
      hole.absarc(0, 0, rHole, 0, Math.PI * 2, true);
      sh.holes.push(hole);
    }
    const geo = new THREE.ExtrudeGeometry(sh, { depth: thick, bevelEnabled: false, curveSegments: 32 });
    geo.rotateX(Math.PI / 2);
    return addExp(geo, material, [0, yPlane + thick / 2, 0], [0, 0, 0], probe);
  };

  makePlaneWithAntipad(boardH / 2 + 0.04, 0.075, 0.68, ctx.mats.copper, {
    label: 'Top Copper Foil (1 oz ED/VLP)',
    value: `T260 ${mat?.t260Min ?? 60} min · T288 ${mat?.t288Min ?? 15} min`,
  });
  makePlaneWithAntipad(-boardH / 2 - 0.04, 0.075, 0.68, ctx.mats.copperDark);

  // 2 Internal Ground/Power Planes with generous antipad clearance around center PTH
  for (const yInt of [-0.04, 0.06]) {
    makePlaneWithAntipad(yInt, 0.032, 0.78, ctx.mats.copperDark, {
      label: 'Internal Copper Plane (L2/L3 w/ Antipad)',
      value: 'Subject to Z-axis CTE shear stress during 6× Lead-Free Reflow',
    });
  }

  // Subtle green LPI solder mask skin over top foil (outside pad opening)
  if (!isFlex) {
    makePlaneWithAntipad(boardH / 2 + 0.095, 0.032, 0.76, ctx.mats.fr4Mask);
  }

  // 4. Hero Center Plated Through-Hole (PTH) Barrel (true solid half-section on z <= 0 in Cutaway!)
  const drillR = 0.34;
  const barrelOuterR = 0.43;
  const padOuterR = 0.66;
  const mkAnnular = (rIn, rOut, h, yBase, material, probe = null) => {
    const sh = new THREE.Shape();
    if (ctx.cutaway) {
      sh.absarc(0, 0, rOut, 0, Math.PI, false);
      sh.absarc(0, 0, rIn, Math.PI, 0, true);
    } else {
      sh.absarc(0, 0, rOut, 0, Math.PI * 2, false);
      const hole = new THREE.Path();
      hole.absarc(0, 0, rIn, 0, Math.PI * 2, true);
      sh.holes.push(hole);
    }
    const geo = new THREE.ExtrudeGeometry(sh, { depth: h, bevelEnabled: false, curveSegments: 32 });
    geo.rotateX(-Math.PI / 2);
    return addExp(geo, material, [0, yBase, 0], [0, 0, 0], probe);
  };

  const pthProbe = {
    label: `PTH Copper Barrel (CTE 17 ppm/°C vs Laminate α2 ${mat?.cteZ2Ppm ?? 230} ppm/°C)`,
    value: `Z-Expansion ${zExpPct.toFixed(2)}% (${Number(mat?.zExpansionUm || 40).toFixed(0)} µm) · Risk: ${res?.zExpansionRisk || 'LOW'}`,
  };
  mkAnnular(drillR, barrelOuterR, boardH + 0.16, -boardH / 2 - 0.08, ctx.mats.copper, pthProbe);
  mkAnnular(drillR, padOuterR, 0.075, boardH / 2 + 0.02, ctx.mats.gold, pthProbe);
  mkAnnular(drillR, padOuterR, 0.075, -boardH / 2 - 0.095, ctx.mats.gold, pthProbe);

  // Dark inner drilled bore (exact z <= 0 half-cylinder when cutaway ON!)
  addExp(
    new THREE.CylinderGeometry(
      drillR * 0.985,
      drillR * 0.985,
      boardH + 0.18,
      28,
      1,
      true,
      ctx.cutaway ? Math.PI / 2 : 0,
      ctx.cutaway ? Math.PI : Math.PI * 2
    ),
    new THREE.MeshStandardMaterial({ color: '#0d1117', roughness: 0.9, side: THREE.DoubleSide }),
    [0, 0, 0],
    [0, 0, 0],
    null,
    false
  );

  // 5. Fields Mode: Barrel-Knee Thermal Stress Halos + Z-Axis Expansion Vectors + CAD Dimensions
  if (ctx.showFields) {
    const stressMat = new THREE.MeshBasicMaterial({
      color: riskColor,
      transparent: true,
      opacity: 0.72,
      side: THREE.DoubleSide,
    });
    // Stress rings at top/bottom barrel knees (primary IPC-TM-650 2.6.26A corner-crack zone!)
    for (const sy of [-1, 1]) {
      const ring = new THREE.Mesh(
        new THREE.TorusGeometry(barrelOuterR + 0.04, 0.035, 12, 32, ctx.cutaway ? Math.PI : Math.PI * 2),
        stressMat
      );
      ring.rotation.x = -Math.PI / 2;
      ring.position.y = sy * (boardH / 2 - 0.04);
      expGroup.add(ring);
    }

    // Glowing Z-axis thermal expansion vector arrows (+ΔZ↑ / -ΔZ↓) on left/right edges
    const arrowMat = new THREE.MeshBasicMaterial({ color: riskColor });
    for (const sx of [-1, 1]) {
      const ax = sx * (boardW / 2 + 0.36);
      // Shaft
      ctx.addMesh(
        new THREE.CylinderGeometry(0.03, 0.03, boardH * 0.95, 10),
        arrowMat,
        [ax, 0, activeCZ],
        [0, 0, 0],
        false
      );
      // Top & bottom arrowheads
      ctx.addMesh(
        new THREE.ConeGeometry(0.11, 0.24, 12),
        arrowMat,
        [ax, boardH * 0.54, activeCZ],
        [0, 0, 0],
        false
      );
      ctx.addMesh(
        new THREE.ConeGeometry(0.11, 0.24, 12),
        arrowMat,
        [ax, -boardH * 0.54, activeCZ],
        [Math.PI, 0, 0],
        false
      );
    }

    ctx.addCadDimension(
      [boardW / 2 + 0.65, -boardH / 2, activeCZ],
      [boardW / 2 + 0.65, boardH / 2, activeCZ],
      `ΔZ = ${zExpPct.toFixed(2)}% (${Number(mat?.zExpansionUm || 40).toFixed(0)} µm)`,
      [0.65, 0.12, 0],
      riskColor
    );
    ctx.addCadDimension(
      [-boardW / 2, boardH / 2 + 0.35, zFront + 0.35],
      [boardW / 2, boardH / 2 + 0.35, zFront + 0.35],
      `${std} · Tg ${mat?.tgC ?? 180}°C · Dk ${mat?.dk ?? 3.92}`,
      [0, 0.24, 0],
      '#53d1cc'
    );
  }

  // Smooth reflow thermal expansion pulse (uses elapsed cleanly — never accelerates!)
  const maxStretch = Math.min(0.22, Math.max(0.04, zExpPct * 0.03));
  const animate = (elapsed) => {
    const stretch = 1.0 + ((Math.sin((elapsed || 0) * 1.9) + 1.0) * 0.5) * maxStretch;
    expGroup.scale.y = stretch;
  };
  ctx.addAnimator(animate);

  return {
    cam: { pos: [5.2, 3.8, 6.2], target: [0.2, 0.0, -0.15] },
    animate,
  };
}

// ============================================================================
// SUBTAB 2: IPC-6012F §3.3.10 MULTI-LAYER MILLED EMBEDDED CAVITY STUDIO
// ============================================================================
function buildCavityStudio(ctx, res, globalOpts) {
  const isMetric = globalOpts?.units === 'Metric';
  const fmtMils = (mils) =>
    isMetric ? `${(Number(mils) * 0.0254).toFixed(2)} mm` : `${Number(mils).toFixed(1)} mil`;

  const cavType = res?.cavityType || 'Type 2';
  const boardThkMils = Math.max(20, Number(res?.boardThicknessMils) || 62);
  const depthMils = Math.min(boardThkMils - 6, Math.max(5, Number(res?.cavityDepthMils) || 24));
  const depthFrac = depthMils / boardThkMils;

  const boardW = 6.8;
  const boardD = 5.2;
  const boardH = 1.38;
  const cavW = 2.9;
  const cavD = 2.2;
  const cavH = Math.max(0.24, Math.min(boardH - 0.18, boardH * depthFrac));
  const floorH = boardH - cavH;

  // Parametric milled corner radius matching cornerRadiusMils!
  const cRadNorm = Math.max(
    0.09,
    Math.min(0.46, ((Number(res?.cornerRadiusMils) || 32) / Math.max(100, Number(res?.cavityWidthMils) || 300)) * cavD)
  );

  const zBack = -boardD / 2;
  const zFront = ctx.cutaway ? 0 : boardD / 2;
  const activeD = zFront - zBack;
  const activeCZ = (zFront + zBack) / 2;
  const botY = -boardH / 2;
  const floorTopY = botY + floorH;
  const topY = boardH / 2;

  // 1. Solid Lower Floor Plate (underneath milled cavity) + Bottom Copper Plane
  const floorMesh = ctx.addMesh(
    new THREE.BoxGeometry(boardW, floorH, activeD),
    [
      ctx.mats.fr4Core,
      ctx.mats.fr4Core,
      ctx.mats.fr4Core,
      ctx.mats.fr4Mask,
      ctx.mats.fr4Core,
      ctx.mats.fr4Core,
    ],
    [0, botY + floorH / 2, activeCZ]
  );
  floorMesh.userData.probe = {
    label: `Remaining Cavity Floor (${cavType})`,
    value: `Floor ${fmtMils(res?.remainingFloorMils)} (Min ≥ ${fmtMils(15)}) · Depth Tol ±${fmtMils(res?.depthTolMils)}`,
  };
  ctx.addMesh(
    new THREE.BoxGeometry(boardW, 0.04, activeD),
    ctx.mats.copperDark,
    [0, botY - 0.02, activeCZ]
  );

  // 2. Upper Milled PCB Frame with True Rounded-Corner Cavity Cutout (sliced solidly at z=0 in Cutaway!)
  const upperShape = new THREE.Shape();
  if (ctx.cutaway) {
    // Solid U-shaped half-frame on z ∈ [zBack, 0] with rounded back-left & back-right milled corners!
    const hw = boardW / 2;
    const cw = cavW / 2;
    const cd = cavD / 2;
    const r = cRadNorm;
    upperShape.moveTo(-hw, 0);
    upperShape.lineTo(-hw, zBack);
    upperShape.lineTo(hw, zBack);
    upperShape.lineTo(hw, 0);
    upperShape.lineTo(cw, 0);
    upperShape.lineTo(cw, -cd + r);
    upperShape.quadraticCurveTo(cw, -cd, cw - r, -cd);
    upperShape.lineTo(-cw + r, -cd);
    upperShape.quadraticCurveTo(-cw, -cd, -cw, -cd + r);
    upperShape.lineTo(-cw, 0);
    upperShape.closePath();
  } else {
    const hw = boardW / 2;
    const hd = boardD / 2;
    upperShape.moveTo(-hw, -hd);
    upperShape.lineTo(hw, -hd);
    upperShape.lineTo(hw, hd);
    upperShape.lineTo(-hw, hd);
    upperShape.closePath();
    upperShape.holes.push(makeRoundedRectPath(0, 0, cavW, cavD, cRadNorm));
  }

  // Note: ExtrudeGeometry along +Z then rotateX(-PI/2) maps shape (x, y) -> world (x, yBase..yBase+cavH, -y)!
  // So invert shape Y by rotating +PI/2 around X and shifting yBase to topY
  const upperGeo = new THREE.ExtrudeGeometry(upperShape, {
    depth: cavH,
    bevelEnabled: false,
    curveSegments: 24,
  });
  upperGeo.rotateX(Math.PI / 2);
  const upperWalls = ctx.addMesh(upperGeo, [ctx.mats.fr4Mask, ctx.mats.fr4Core], [0, topY, 0]);
  upperWalls.userData.probe = {
    label: `IPC-6012F §3.3.10 Milled Cavity Wall (${res?.cavityMethod || 'Milling'})`,
    value: `Depth ${fmtMils(depthMils)} ± ${fmtMils(res?.depthTolMils)} · Corner R ${fmtMils(res?.cornerRadiusMils)}`,
  };

  // Visible internal copper reference planes sandwiched inside the PCB walls (exposed on edges & cutaway!)
  for (const frac of [0.28, 0.58, 0.82]) {
    const yL = botY + boardH * frac;
    const isWallLayer = yL > floorTopY + 0.04;
    if (isWallLayer) {
      const planeGeo = new THREE.ExtrudeGeometry(upperShape, { depth: 0.022, bevelEnabled: false, curveSegments: 16 });
      planeGeo.rotateX(Math.PI / 2);
      ctx.addMesh(planeGeo, ctx.mats.copperDark, [0, yL, 0], [0, 0, 0], false);
    } else {
      ctx.addMesh(
        new THREE.BoxGeometry(boardW + 0.008, 0.022, activeD + 0.008),
        ctx.mats.copperDark,
        [0, yL, activeCZ],
        [0, 0, 0],
        false
      );
    }
  }

  // 3. Type 2 (Plated Conductive Floor) & Type 3 (Plated Floor + Conformal Sidewalls)
  if (cavType === 'Type 2' || cavType === 'Type 3') {
    const fShape = new THREE.Shape();
    const fw = cavW - 0.14;
    const fd = cavD - 0.14;
    const fr = Math.max(0.05, cRadNorm - 0.04);
    if (ctx.cutaway) {
      fShape.moveTo(-fw / 2, 0);
      fShape.lineTo(-fw / 2, -fd / 2 + fr);
      fShape.quadraticCurveTo(-fw / 2, -fd / 2, -fw / 2 + fr, -fd / 2);
      fShape.lineTo(fw / 2 - fr, -fd / 2);
      fShape.quadraticCurveTo(fw / 2, -fd / 2, fw / 2, -fd / 2 + fr);
      fShape.lineTo(fw / 2, 0);
      fShape.closePath();
    } else {
      const p = makeRoundedRectPath(0, 0, fw, fd, fr).getPoints(28);
      fShape.moveTo(p[0].x, p[0].y);
      for (let i = 1; i < p.length; i++) fShape.lineTo(p[i].x, p[i].y);
      fShape.closePath();
    }
    const floorPadGeo = new THREE.ExtrudeGeometry(fShape, { depth: 0.036, bevelEnabled: false, curveSegments: 20 });
    floorPadGeo.rotateX(Math.PI / 2);
    const floorPad = ctx.addMesh(floorPadGeo, ctx.mats.gold, [0, floorTopY + 0.036, 0]);
    floorPad.userData.probe = {
      label: `${cavType} ENIG Conductive Cavity Floor`,
      value: 'Direct low-inductance RF/thermal ground plane with embedded floor vias',
    };

    // Embedded thermal vias descending from plated floor to bottom copper ground!
    for (const vx of [-0.65, 0, 0.65]) {
      for (const vz of [-0.45, 0.45]) {
        if (ctx.cutaway && vz > 0) continue;
        ctx.addMesh(
          new THREE.CylinderGeometry(0.07, 0.07, floorH + 0.04, 14),
          ctx.mats.copper,
          [vx, botY + floorH / 2, vz]
        );
      }
    }
  }

  if (cavType === 'Type 3') {
    // Conformal ENIG plated sidewalls lining the milled pocket!
    const wallT = 0.04;
    const zBackWall = -cavD / 2 + wallT / 2;
    const sideDepth = ctx.cutaway ? cavD / 2 : cavD;
    const sideCZ = ctx.cutaway ? -cavD / 4 : 0;
    const wallProbe = {
      label: 'Type 3 Conformal Plated RF Shield Sidewalls',
      value: 'Continuous EMI waveguide cavity shielding (floor + walls plated)',
    };
    const mBack = ctx.addMesh(
      new THREE.BoxGeometry(cavW - 2 * cRadNorm * 0.5, cavH, wallT),
      ctx.mats.gold,
      [0, floorTopY + cavH / 2, zBackWall]
    );
    mBack.userData.probe = wallProbe;
    if (!ctx.cutaway) {
      ctx.addMesh(
        new THREE.BoxGeometry(cavW - 2 * cRadNorm * 0.5, cavH, wallT),
        ctx.mats.gold,
        [0, floorTopY + cavH / 2, cavD / 2 - wallT / 2]
      );
    }
    for (const sx of [-1, 1]) {
      const mSide = ctx.addMesh(
        new THREE.BoxGeometry(wallT, cavH, sideDepth),
        ctx.mats.gold,
        [sx * (cavW / 2 - wallT / 2), floorTopY + cavH / 2, sideCZ]
      );
      mSide.userData.probe = wallProbe;
    }
  }

  // 4. Recessed GaN / MMIC RF Die + Conductive Attach + Curved 3D Gold Wirebonds!
  const dieW = cavW * 0.52;
  const dieD = cavD * 0.52;
  const dieH = Math.min(cavH * 0.68, 0.34);
  const dieZ0 = Math.max(-dieD / 2, zBack);
  const dieZ1 = Math.min(dieD / 2, zFront);
  const dieActiveD = Math.max(0.1, dieZ1 - dieZ0);
  const dieCZ = (dieZ0 + dieZ1) / 2;

  // Silver epoxy die attach bed
  ctx.addMesh(
    new THREE.BoxGeometry(dieW + 0.14, 0.035, dieActiveD + 0.1),
    ctx.mats.solder,
    [0, floorTopY + 0.052, dieCZ]
  );

  // Silicon / GaN RF MMIC die body
  const dieMat = new THREE.MeshStandardMaterial({
    color: '#1e293b',
    roughness: 0.25,
    metalness: 0.65,
  });
  const die = ctx.addMesh(
    new THREE.BoxGeometry(dieW, dieH, dieActiveD),
    dieMat,
    [0, floorTopY + 0.07 + dieH / 2, dieCZ]
  );
  die.userData.probe = {
    label: 'Recessed RF MMIC / GaN Die',
    value: `Wirebond length minimized by ${fmtMils(depthMils)} recessed pocket`,
  };

  // Gold metallization bond pads on die + top-shelf 50Ω RF microstrip pads + curved gold wirebonds!
  const traceKoNorm = Math.max(0.18, Math.min(0.65, ((Number(res?.traceKeepoutMils) || 25) / 50) * 0.45));
  const shelfPadX = cavW / 2 + traceKoNorm + 0.18;
  const dieTopY = floorTopY + 0.07 + dieH;

  for (const sx of [-1, 1]) {
    for (const bz of [-0.42, -0.14, 0.14, 0.42]) {
      if (ctx.cutaway && bz > 0.02) continue;
      // Die gold bond pad
      ctx.addMesh(
        new THREE.BoxGeometry(0.11, 0.018, 0.11),
        ctx.mats.gold,
        [sx * (dieW / 2 - 0.1), dieTopY + 0.009, bz]
      );
      // Top PCB RF launch pad + microstrip trace respecting traceKeepoutMils
      const traceLen = boardW / 2 - shelfPadX - 0.12;
      if (traceLen > 0.12) {
        ctx.addMesh(
          new THREE.BoxGeometry(0.24, 0.032, 0.14),
          ctx.mats.gold,
          [sx * shelfPadX, topY + 0.016, bz]
        );
        ctx.addMesh(
          new THREE.BoxGeometry(traceLen, 0.028, 0.11),
          ctx.mats.copper,
          [sx * (shelfPadX + 0.12 + traceLen / 2), topY + 0.014, bz]
        );
      }

      // Curved 3D Gold Wirebond arching smoothly from die pad up to shelf launch pad!
      const p0 = new THREE.Vector3(sx * (dieW / 2 - 0.1), dieTopY + 0.02, bz);
      const p1 = new THREE.Vector3(sx * (dieW / 2 + 0.06), Math.max(topY + 0.24, dieTopY + 0.34), bz);
      const p2 = new THREE.Vector3(sx * (cavW / 2 + traceKoNorm * 0.45), topY + 0.26, bz);
      const p3 = new THREE.Vector3(sx * shelfPadX, topY + 0.032, bz);
      const wbCurve = new THREE.CatmullRomCurve3([p0, p1, p2, p3]);
      ctx.addMesh(new THREE.TubeGeometry(wbCurve, 18, 0.018, 7, false), ctx.mats.gold, [0, 0, 0], [0, 0, 0], false);
    }
  }

  // 5. Perimeter PTH Shielding Via Fence strictly at pthKeepoutMils!
  const pthKoNorm = Math.max(0.28, Math.min(0.95, ((Number(res?.pthKeepoutMils) || 35) / 50) * 0.56));
  const viaRingX = cavW / 2 + pthKoNorm + 0.22;
  const viaProbe = {
    label: `Perimeter PTH Via (Keepout ${fmtMils(res?.pthKeepoutMils)})`,
    value: `IPC-6012F §3.3.10 requires ≥ 30 mil (0.76 mm) from cavity edge`,
  };
  for (const sx of [-1, 1]) {
    for (const vz of [-1.55, -0.78, 0, 0.78, 1.55]) {
      if (ctx.cutaway && vz > 0.04) continue;
      const sliced = ctx.cutaway && Math.abs(vz) < 0.04;
      const t0 = sliced ? Math.PI / 2 : 0;
      const tLen = sliced ? Math.PI : Math.PI * 2;
      const vx = sx * Math.min(boardW / 2 - 0.32, viaRingX);
      ctx.addMesh(
        new THREE.CylinderGeometry(0.18, 0.18, 0.025, 18, 1, false, t0, tLen),
        ctx.mats.gold,
        [vx, topY + 0.014, vz]
      ).userData.probe = viaProbe;
      ctx.addMesh(
        new THREE.CylinderGeometry(0.11, 0.11, boardH + 0.04, 16, 1, false, t0, tLen),
        ctx.mats.copper,
        [vx, 0, vz]
      );
      ctx.addMesh(
        new THREE.CylinderGeometry(0.068, 0.068, boardH + 0.055, 14, 1, false, t0, tLen),
        new THREE.MeshStandardMaterial({ color: '#0d1117', roughness: 0.9 }),
        [vx, 0, vz]
      );
    }
  }

  // 6. Fields Mode: IPC-6012F Keepout Perimeters + External Non-Occluding CAD Dimensions
  if (ctx.showFields) {
    const addRectLoop = (w, d, y, col) => {
      const z0 = Math.max(-d / 2, zBack);
      const z1 = Math.min(d / 2, zFront);
      ctx.addLineSegments(
        [
          new THREE.Vector3(-w / 2, y, z0), new THREE.Vector3(w / 2, y, z0),
          new THREE.Vector3(w / 2, y, z0), new THREE.Vector3(w / 2, y, z1),
          new THREE.Vector3(w / 2, y, z1), new THREE.Vector3(-w / 2, y, z1),
          new THREE.Vector3(-w / 2, y, z1), new THREE.Vector3(-w / 2, y, z0),
        ],
        col,
        0.92
      );
    };

    const pthOk = (Number(res?.pthKeepoutMils) || 35) >= 30;
    const trOk = (Number(res?.traceKeepoutMils) || 25) >= 20;
    addRectLoop(cavW + 2 * pthKoNorm, cavD + 2 * pthKoNorm, topY + 0.045, pthOk ? '#53d1cc' : '#f44336');
    addRectLoop(cavW + 2 * traceKoNorm, cavD + 2 * traceKoNorm, topY + 0.036, trOk ? '#ddbb83' : '#f44336');

    ctx.addCadDimension(
      [boardW / 2 + 0.45, floorTopY, activeCZ],
      [boardW / 2 + 0.45, topY, activeCZ],
      `Depth = ${fmtMils(depthMils)} ± ${fmtMils(res?.depthTolMils)}`,
      [0.65, 0.08, 0],
      '#53d1cc'
    );
    ctx.addCadDimension(
      [boardW / 2 + 0.45, botY, activeCZ],
      [boardW / 2 + 0.45, floorTopY, activeCZ],
      `Floor = ${fmtMils(res?.remainingFloorMils)}`,
      [0.62, -0.06, 0],
      (res?.remainingFloorMils || 38) < 15 ? '#f44336' : '#ddbb83'
    );
  }

  return {
    cam: { pos: [5.4, 4.6, 6.2], target: [0.15, 0.05, -0.2] },
    animate: null,
  };
}

// ============================================================================
// SUBTAB 3: IPC-2221 APPENDIX A PANEL RAIL & QUALIFICATION TEST COUPONS
// ============================================================================
function buildQaCouponsStudio(ctx, res) {
  const boardH = 0.42;
  const coupW = 1.95;
  const coupD = 4.35;
  const topY = boardH / 2;
  const zBack = -coupD / 2;
  const zFront = ctx.cutaway ? 0.35 : coupD / 2;
  const activeD = zFront - zBack;
  const activeCZ = (zFront + zBack) / 2;

  const tdrPass = res?.tdrPass !== false;
  const istPass = res?.istPass !== false;
  const reflowPass = res?.reflowPass !== false;

  // 1. PCB Manufacturing Panel Breakaway Rails (Top & Bottom) + Tooling Holes + Optical Fiducials!
  const panelSpanW = 8.4;
  const railD = 0.56;
  const railPositionsZ = ctx.cutaway ? [zBack - 0.52] : [zBack - 0.52, coupD / 2 + 0.52];
  for (const rz of railPositionsZ) {
    const rail = ctx.addMesh(
      new THREE.BoxGeometry(panelSpanW, boardH, railD),
      [
        ctx.mats.fr4Core,
        ctx.mats.fr4Core,
        ctx.mats.fr4Mask,
        ctx.mats.fr4Mask,
        ctx.mats.fr4Core,
        ctx.mats.fr4Core,
      ],
      [0, 0, rz]
    );
    rail.userData.probe = {
      label: 'IPC-2221 Appendix A Panel Qualification Rail',
      value: 'Contains breakaway coupons A/B, Z (TDR) & S (IST) with optical fiducials',
    };

    // Optical ENIG Fiducials & Tooling Holes on rail ends
    for (const sx of [-1, 1]) {
      ctx.addMesh(
        new THREE.CylinderGeometry(0.14, 0.14, 0.02, 20),
        ctx.mats.gold,
        [sx * (panelSpanW / 2 - 0.62), topY + 0.01, rz]
      );
      ctx.addMesh(
        new THREE.CylinderGeometry(0.16, 0.16, boardH + 0.04, 18),
        new THREE.MeshStandardMaterial({ color: '#0b1119', roughness: 0.9 }),
        [sx * (panelSpanW / 2 - 0.25), 0, rz]
      );
    }
  }

  // Coupon Specs
  const specs = [
    {
      x: -2.65,
      title: 'COUPON A/B',
      sub1: 'PTH · 2.6.27B',
      sub2: `REFLOW ${reflowPass ? 'PASS' : 'FAIL'} (${Number(res?.reflowDeltaRPct || 0).toFixed(1)}%)`,
      pass: reflowPass,
      probe: {
        label: `Coupon A/B — PTH Microsection & Reflow Stress (${reflowPass ? 'PASS' : 'FAIL'})`,
        value: `IPC-TM-650 2.6.27B (6× Reflow): ΔR = ${Number(res?.reflowDeltaRPct || 0).toFixed(2)}% (Limit < 5%)`,
      },
    },
    {
      x: 0.0,
      title: 'COUPON Z',
      sub1: `TDR ${Number(res?.tdrTargetOhm || 50).toFixed(0)}Ω · 2.5.5.7A`,
      sub2: `TDR ${tdrPass ? 'PASS' : 'FAIL'} (${Number(res?.tdrErrorPct || 0) >= 0 ? '+' : ''}${Number(res?.tdrErrorPct || 0).toFixed(1)}%)`,
      pass: tdrPass,
      probe: {
        label: `Coupon Z — TDR Controlled Impedance (${tdrPass ? 'PASS' : 'FAIL'})`,
        value: `IPC-TM-650 2.5.5.7A: Measured ${Number(res?.tdrMeasuredOhm || 51.8).toFixed(1)} Ω vs ${Number(res?.tdrTargetOhm || 50).toFixed(0)} Ω (±${res?.tdrLimitPct || 5}%)`,
      },
    },
    {
      x: 2.65,
      title: 'COUPON S',
      sub1: 'IST · 2.6.26A',
      sub2: `IST ${istPass ? 'PASS' : 'FAIL'} (${Number(res?.istDeltaRPct || 0).toFixed(1)}%)`,
      pass: istPass,
      probe: {
        label: `Coupon S / IST — Thermal Cycling Daisy-Chain (${istPass ? 'PASS' : 'FAIL'})`,
        value: `IPC-TM-650 2.6.26A (250+ cyc): ΔR = ${Number(res?.istDeltaRPct || 0).toFixed(2)}% (Limit ≤ 10%)`,
      },
    },
  ];

  // Build each coupon substrate + silkscreen top + mouse-bite routing tabs
  for (const sp of specs) {
    const topTex = createCouponSilkscreenTexture(sp.title, sp.sub1, sp.sub2, sp.pass);
    const topMat = new THREE.MeshPhysicalMaterial({
      map: topTex,
      color: '#ffffff',
      roughness: 0.42,
      metalness: 0.04,
      clearcoat: 0.16,
    });
    const body = ctx.addMesh(
      new THREE.BoxGeometry(coupW, boardH, activeD),
      [
        ctx.mats.fr4Core,
        ctx.mats.fr4Core,
        topMat,
        ctx.mats.fr4Mask,
        ctx.mats.fr4Core,
        ctx.mats.fr4Core,
      ],
      [sp.x, 0, activeCZ]
    );
    body.userData.probe = sp.probe;

    // Visible internal copper reference planes along cutaway edges
    for (const dy of [-0.08, 0.08]) {
      ctx.addMesh(
        new THREE.BoxGeometry(coupW + 0.008, 0.02, activeD + 0.008),
        ctx.mats.copperDark,
        [sp.x, dy, activeCZ],
        [0, 0, 0],
        false
      );
    }

    // Breakaway Mouse-Bite Routing Tabs connecting coupon to panel rails
    for (const rz of railPositionsZ) {
      const tabZ = rz < 0 ? zBack - 0.12 : coupD / 2 + 0.12;
      ctx.addMesh(new THREE.BoxGeometry(0.46, boardH * 0.96, 0.28), ctx.mats.fr4Mask, [sp.x, 0, tabZ]);
    }
  }

  // ---------------------------------------------------------------------------
  // COUPON A/B (x = -2.65): 3×3 Drilled PTH Array + Daisy-Chain + Cut Plane
  // ---------------------------------------------------------------------------
  const xA = specs[0].x;
  const rowsA = [-0.95, 0.0, 0.95];
  const colsA = [-0.5, 0.0, 0.5];
  for (const rz of rowsA) {
    if (ctx.cutaway && rz > zFront - 0.15) continue;
    for (const cx of colsA) {
      // ENIG annular ring + plated copper barrel + drilled dark bore
      ctx.addMesh(new THREE.CylinderGeometry(0.16, 0.16, 0.025, 18), ctx.mats.gold, [xA + cx, topY + 0.015, rz]);
      ctx.addMesh(new THREE.CylinderGeometry(0.10, 0.10, boardH + 0.04, 16), ctx.mats.copper, [xA + cx, 0, rz]);
      ctx.addMesh(
        new THREE.CylinderGeometry(0.062, 0.062, boardH + 0.06, 14),
        new THREE.MeshStandardMaterial({ color: '#0d1117', roughness: 0.9 }),
        [xA + cx, 0, rz]
      );
    }
    // Horizontal daisy-chain linking traces
    ctx.addMesh(new THREE.BoxGeometry(1.0, 0.022, 0.08), ctx.mats.copper, [xA, topY + 0.011, rz]);
  }
  if (ctx.showFields) {
    // Translucent cyan microsection cut-plane indicator across middle row
    ctx.addMesh(
      new THREE.PlaneGeometry(coupW + 0.28, boardH + 0.42),
      new THREE.MeshBasicMaterial({
        color: '#53d1cc',
        transparent: true,
        opacity: 0.18,
        side: THREE.DoubleSide,
        depthWrite: false,
      }),
      [xA, 0.06, 0.0],
      [0, 0, 0],
      false
    );
  }

  // ---------------------------------------------------------------------------
  // COUPON Z (x = 0.0): GSG RF Probe Launch Pads + Coupled Microstrip TDR Pair
  // ---------------------------------------------------------------------------
  const xZ = specs[1].x;
  const traceZStart = -1.25;
  const traceZEnd = Math.min(1.25, zFront - 0.12);
  const traceLenZ = Math.max(0.4, traceZEnd - traceZStart);
  const traceMidZ = (traceZStart + traceZEnd) / 2;

  // Differential / Microstrip copper transmission lines
  for (const dx of [-0.18, 0.18]) {
    ctx.addMesh(
      new THREE.BoxGeometry(0.11, 0.032, traceLenZ),
      ctx.mats.gold,
      [xZ + dx, topY + 0.016, traceMidZ]
    );
  }
  // Coplanar Ground Guard Rails + Stitching Vias on both sides of TDR pair
  for (const gx of [-0.62, 0.62]) {
    ctx.addMesh(
      new THREE.BoxGeometry(0.24, 0.026, traceLenZ),
      ctx.mats.copper,
      [xZ + gx, topY + 0.013, traceMidZ]
    );
    for (let vz = traceZStart + 0.18; vz <= traceZEnd - 0.12; vz += 0.48) {
      ctx.addMesh(new THREE.CylinderGeometry(0.06, 0.06, boardH + 0.04, 12), ctx.mats.gold, [xZ + gx, 0, vz]);
    }
  }
  // GSG (Ground-Signal-Ground) Micro-Probe Launch Pads at probe entry (and far end if not cutaway)
  const gsgEnds = ctx.cutaway ? [traceZStart - 0.14] : [traceZStart - 0.14, traceZEnd + 0.14];
  for (const gz of gsgEnds) {
    for (const px of [-0.62, -0.18, 0.18, 0.62]) {
      ctx.addMesh(new THREE.BoxGeometry(0.2, 0.036, 0.28), ctx.mats.gold, [xZ + px, topY + 0.018, gz]);
    }
  }

  // Sleek Glowing EM TDR Step-Wavefront Ribbon + Mismatch Reflection Echo (NO goofy ball!)
  let tdrWave = null;
  let tdrEcho = null;
  if (ctx.showFields) {
    const waveColor = tdrPass ? '#53d1cc' : '#f44336';
    const errMag = Math.min(1.0, Math.abs(Number(res?.tdrErrorPct) || 0) / 10.0);

    // Sculpted Gaussian EM pulse ribbon straddling the coupled pair
    const waveShape = new THREE.Shape();
    waveShape.moveTo(-0.34, 0);
    for (let k = -8; k <= 8; k++) {
      const u = k / 8;
      waveShape.lineTo(u * 0.34, 0.32 * Math.exp(-u * u * 5.0));
    }
    waveShape.lineTo(0.34, 0);
    waveShape.closePath();
    const waveGeo = new THREE.ExtrudeGeometry(waveShape, { depth: 0.62, bevelEnabled: false });
    waveGeo.rotateY(Math.PI / 2);
    waveGeo.translate(-0.31, 0, 0);

    tdrWave = new THREE.Mesh(
      waveGeo,
      new THREE.MeshBasicMaterial({
        color: waveColor,
        transparent: true,
        opacity: 0.68,
        side: THREE.DoubleSide,
        depthWrite: false,
      })
    );
    tdrWave.position.set(xZ, topY + 0.035, traceZStart);
    ctx.root.add(tdrWave);

    // Reflected mismatch echo wave (amplitude scales directly with |TDR error|!)
    if (errMag > 0.08) {
      tdrEcho = new THREE.Mesh(
        waveGeo.clone(),
        new THREE.MeshBasicMaterial({
          color: '#f59e0b',
          transparent: true,
          opacity: 0.45 + 0.35 * errMag,
          side: THREE.DoubleSide,
          depthWrite: false,
        })
      );
      tdrEcho.scale.set(1.0, 0.25 + 0.75 * errMag, 0.7);
      tdrEcho.position.set(xZ, topY + 0.035, traceMidZ);
      ctx.root.add(tdrEcho);
    }
  }

  // ---------------------------------------------------------------------------
  // COUPON S / IST (x = +2.65): Kelvin 4-Wire Pads + Serpentine Daisy-Chain
  // ---------------------------------------------------------------------------
  const xS = specs[2].x;
  const nRungs = 6;
  const rungZ0 = -1.1;
  const rungStep = 0.42;
  const istGlowMat = new THREE.MeshStandardMaterial({
    color: istPass ? '#e59a4a' : '#f44336',
    emissive: istPass ? '#b45309' : '#dc2626',
    emissiveIntensity: ctx.showFields ? 0.38 : 0.08,
    roughness: 0.26,
    metalness: 0.85,
  });

  for (let r = 0; r < nRungs; r++) {
    const rz = rungZ0 + r * rungStep;
    if (ctx.cutaway && rz > zFront - 0.1) continue;
    // Horizontal serpentine copper track
    ctx.addMesh(new THREE.BoxGeometry(1.18, 0.028, 0.095), istGlowMat, [xS, topY + 0.015, rz]);
    // End plated vias for each daisy-chain rung
    for (const sx of [-0.6, 0.6]) {
      ctx.addMesh(new THREE.CylinderGeometry(0.10, 0.10, 0.028, 14), ctx.mats.gold, [xS + sx, topY + 0.015, rz]);
      ctx.addMesh(new THREE.CylinderGeometry(0.065, 0.065, boardH + 0.04, 12), ctx.mats.copper, [xS + sx, 0, rz]);
    }
    // Alternating side return connector to next rung
    if (r < nRungs - 1 && (!ctx.cutaway || rz + rungStep <= zFront - 0.1)) {
      const sideX = r % 2 === 0 ? 0.6 : -0.6;
      ctx.addMesh(
        new THREE.BoxGeometry(0.095, 0.028, rungStep),
        istGlowMat,
        [xS + sideX, topY + 0.015, rz + rungStep / 2]
      );
    }
  }
  // Kelvin 4-wire gold sense/power probe pads on top of Coupon S
  for (const px of [-0.58, -0.2, 0.2, 0.58]) {
    ctx.addMesh(new THREE.BoxGeometry(0.22, 0.035, 0.26), ctx.mats.gold, [xS + px, topY + 0.018, -1.5]);
  }

  // Smooth TDR step propagation & IST thermal shimmer (proper elapsed signature!)
  const animate = (elapsed) => {
    const t = elapsed || 0;
    if (tdrWave) {
      const frac = (t * 0.42) % 1.0;
      tdrWave.position.z = traceZStart + frac * traceLenZ;
    }
    if (tdrEcho) {
      const frac = (t * 0.42 + 0.5) % 1.0;
      tdrEcho.position.z = traceZEnd - frac * traceLenZ;
    }
    if (ctx.showFields) {
      istGlowMat.emissiveIntensity = (istPass ? 0.25 : 0.42) + 0.22 * (0.5 + 0.5 * Math.sin(t * 2.6));
    }
  };
  ctx.addAnimator(animate);

  return {
    cam: { pos: [0.4, 5.4, 6.8], target: [0.0, 0.0, -0.1] },
    animate,
  };
}

export function buildExtLaminateCavityQaScene(ctxOrRes, maybeInputs, maybeRes, maybeGlobalOpts) {
  const isExtCtx = Boolean(ctxOrRes && typeof ctxOrRes.addMesh === 'function');
  const ctx = isExtCtx ? ctxOrRes : createStandaloneCtx();
  const res = isExtCtx ? maybeRes : ctxOrRes;
  const globalOpts = isExtCtx ? maybeGlobalOpts : null;

  const sub = res?.activeSubtab || 'Laminates';
  let built;
  if (sub === 'Cavities') {
    built = buildCavityStudio(ctx, res, globalOpts);
  } else if (sub === 'QA & Coupons') {
    built = buildQaCouponsStudio(ctx, res);
  } else {
    built = buildLaminateStudio(ctx, res);
  }

  if (isExtCtx) {
    return built.cam;
  }
  return { group: ctx.root, animate: built.animate };
}
