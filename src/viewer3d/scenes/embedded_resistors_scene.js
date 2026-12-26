// ============================================================================
// Dedicated 3D CAD Scene — Embedded Resistors (IPC-2316)
// High-clarity 4-layer buried PCB cutaway differentiating:
//   1. Additive Screened PTF (carbon paste stepped OVER Cu electrodes)
//   2. Subtractive NiP / NiCr Foil (etched Cu window OVER continuous foil)
//   3. Embedded Annular Coaxial Ring (radial J(r) ∝ 1/r, inner hotspot K_hot)
// Features full 3D L1->Microvia->L2->Microvia->L1 animated current streamlines,
// unit-square grid markers, clean non-overlapping CAD callouts & hover probes.
// ============================================================================
import * as THREE from 'three';

function createResistorTopTexture({
  isSubtractive,
  ohms,
  squares,
  sheetRes,
  heatRatio,
}) {
  if (typeof document === 'undefined') return null;
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 256;
  const c = canvas.getContext('2d');
  if (!c) return null;

  // Base resistive film material tone
  if (isSubtractive) {
    const grad = c.createLinearGradient(0, 0, 512, 256);
    grad.addColorStop(0, '#7c8796');
    grad.addColorStop(0.5, '#929eae');
    grad.addColorStop(1, '#758090');
    c.fillStyle = grad;
  } else {
    const grad = c.createLinearGradient(0, 0, 512, 256);
    grad.addColorStop(0, '#1e232b');
    grad.addColorStop(0.5, '#272d37');
    grad.addColorStop(1, '#1c2028');
    c.fillStyle = grad;
  }
  c.fillRect(0, 0, 512, 256);

  // Subtle fine micro-grain texture (carbon paste vs brushed metallic foil)
  c.strokeStyle = isSubtractive ? 'rgba(255,255,255,0.06)' : 'rgba(255,255,255,0.035)';
  c.lineWidth = 1;
  for (let y = 4; y < 256; y += 6) {
    c.beginPath();
    c.moveTo(0, y);
    c.lineTo(512, y);
    c.stroke();
  }

  // Subtle warm thermal tint band only under high utilization
  if (heatRatio > 0.45) {
    const alpha = Math.min(0.32, (heatRatio - 0.45) * 0.45);
    const hg = c.createRadialGradient(256, 128, 16, 256, 128, 240);
    hg.addColorStop(0, heatRatio > 0.95 ? `rgba(248, 113, 113, ${alpha})` : `rgba(251, 146, 60, ${alpha})`);
    hg.addColorStop(1, 'rgba(251, 146, 60, 0)');
    c.fillStyle = hg;
    c.fillRect(0, 0, 512, 256);
  }

  // Crisp Engineering Unit-Square Dividers (N_sq = L / W)
  const sq = Math.max(0.15, squares || 1);
  if (sq >= 1.05 && sq <= 16) {
    const stepX = 512 / sq;
    c.strokeStyle = isSubtractive ? 'rgba(15, 23, 42, 0.45)' : 'rgba(148, 210, 215, 0.36)';
    c.lineWidth = 2.5;
    c.setLineDash([10, 8]);
    for (let k = 1; k < sq - 0.04; k++) {
      const x = k * stepX;
      c.beginPath();
      c.moveTo(x, 6);
      c.lineTo(x, 250);
      c.stroke();
    }
    c.setLineDash([]);

    // Number each full unit square cleanly if <= 8 squares
    if (sq <= 8) {
      c.font = 'bold 26px ui-monospace, SFMono-Regular, monospace';
      c.textAlign = 'center';
      c.textBaseline = 'middle';
      c.fillStyle = isSubtractive ? 'rgba(15, 23, 42, 0.55)' : 'rgba(186, 230, 253, 0.5)';
      const fullSq = Math.floor(sq);
      for (let k = 0; k < fullSq; k++) {
        c.fillText(`□${k + 1}`, (k + 0.5) * stepX, 42);
      }
    }
  }

  // Crisp center silkscreen/laser readout on film
  const rLabel =
    ohms >= 1000
      ? `${(ohms / 1000).toFixed(2)} kΩ`
      : ohms >= 100
      ? `${ohms.toFixed(1)} Ω`
      : `${ohms.toFixed(2)} Ω`;
  c.font = 'bold 46px ui-monospace, SFMono-Regular, monospace';
  c.textAlign = 'center';
  c.textBaseline = 'middle';
  c.fillStyle = isSubtractive ? 'rgba(15, 23, 42, 0.85)' : 'rgba(241, 245, 249, 0.9)';
  c.fillText(rLabel, 256, 134);

  c.font = 'bold 24px ui-monospace, SFMono-Regular, monospace';
  c.fillStyle = isSubtractive ? 'rgba(30, 41, 59, 0.72)' : 'rgba(110, 220, 216, 0.82)';
  c.fillText(`${sheetRes} Ω/□ × ${sq.toFixed(2)} sq`, 256, 196);

  const tex = new THREE.CanvasTexture(canvas);
  tex.anisotropy = 4;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createAnnularTopTexture({ ohms, squares, crowdingFactor, heatRatio }) {
  if (typeof document === 'undefined') return null;
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 512;
  const c = canvas.getContext('2d');
  if (!c) return null;

  const cx = 256;
  const cy = 256;
  c.fillStyle = '#202630';
  c.fillRect(0, 0, 512, 512);

  // Radial current crowding thermal gradient peaking strongly near inner diameter
  const radG = c.createRadialGradient(cx, cy, 42, cx, cy, 248);
  const hotAlpha = Math.min(0.65, 0.22 + heatRatio * 0.42);
  radG.addColorStop(0, `rgba(249, 115, 22, ${hotAlpha})`);
  radG.addColorStop(0.35, `rgba(245, 158, 11, ${hotAlpha * 0.48})`);
  radG.addColorStop(0.75, 'rgba(83, 209, 204, 0.14)');
  radG.addColorStop(1, 'rgba(32, 38, 48, 0.0)');
  c.fillStyle = radG;
  c.fillRect(0, 0, 512, 512);

  // Equipotential concentric circles
  c.strokeStyle = 'rgba(203, 213, 225, 0.28)';
  c.lineWidth = 2;
  c.setLineDash([8, 8]);
  for (const r of [115, 165, 210]) {
    c.beginPath();
    c.arc(cx, cy, r, 0, Math.PI * 2);
    c.stroke();
  }
  c.setLineDash([]);

  // 8 Radial current direction lines
  c.strokeStyle = 'rgba(251, 191, 36, 0.35)';
  c.lineWidth = 2;
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * Math.PI * 2;
    c.beginPath();
    c.moveTo(cx + Math.cos(a) * 65, cy + Math.sin(a) * 65);
    c.lineTo(cx + Math.cos(a) * 235, cy + Math.sin(a) * 235);
    c.stroke();
  }

  // Subtle readable caption near bottom arc
  c.font = 'bold 24px ui-monospace, SFMono-Regular, monospace';
  c.textAlign = 'center';
  c.fillStyle = 'rgba(241, 245, 249, 0.85)';
  c.fillText(`${ohms.toFixed(2)} Ω · ${squares.toFixed(3)} sq · K=${crowdingFactor.toFixed(1)}×`, cx, 442);

  const tex = new THREE.CanvasTexture(canvas);
  tex.anisotropy = 4;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function buildEmbeddedResistorsScene(ctx, inputs, res, globalOpts) {
  const isMetric = globalOpts?.units === 'Metric';
  const fmtLen = (mils) =>
    isMetric ? `${(mils * 0.0254).toFixed(2)} mm` : `${Number(mils).toFixed(1)} mils`;
  const fmtR = (r) => (r >= 1000 ? `${(r / 1000).toFixed(2)} kΩ` : `${r.toFixed(2)} Ω`);

  const isAnnular = res.isAnnular || res.processType === 'Embedded Annular Resistor';
  const isSubtractive = res.isSubtractive || res.processType === 'Subtractive copper nickel';
  const pm = res.processMeta || { shortName: res.processType, overlapMils: 10 };

  const setProbe = (mesh, label, value) => {
    if (!mesh) return;
    mesh.userData.probeLabel = label;
    mesh.userData.probeValue = value;
  };

  // Normalized thermal utilization ratio (0..1.3) for visual heating & animation speed
  const heatRatio =
    res.appliedVoltageV > 0
      ? Math.min(1.3, (res.powerUtilizationPct || 0) / 100)
      : Math.min(0.45, (res.maxPowerMw || 75) / 300);

  // --------------------------------------------------------------------------
  // Clean Dark-Satin PCB Materials (High contrast vs bright copper & buried film)
  // --------------------------------------------------------------------------
  const satinMaskMat = new THREE.MeshStandardMaterial({
    color: '#0e3324',
    roughness: 0.46,
    metalness: 0.08,
  });
  const topMaskTranslucentMat = new THREE.MeshPhysicalMaterial({
    color: '#11412d',
    roughness: 0.42,
    metalness: 0.06,
    transparent: true,
    opacity: 0.34,
    depthWrite: false,
  });
  const darkCoreMat = new THREE.MeshStandardMaterial({
    ...(ctx.coreTex ? { map: ctx.coreTex } : {}),
    color: '#344c3d',
    roughness: 0.68,
    metalness: 0.04,
  });
  const prepregEdgeMat = new THREE.MeshPhysicalMaterial({
    color: '#6b7f58',
    roughness: 0.44,
    metalness: 0.04,
    transparent: true,
    opacity: ctx.cutaway ? 0.56 : 0.25,
    depthWrite: false,
  });
  const brightCuMat = new THREE.MeshStandardMaterial({
    color: '#df823c',
    roughness: 0.26,
    metalness: 0.86,
  });
  const gndCuMat = new THREE.MeshStandardMaterial({
    color: '#b0642c',
    roughness: 0.34,
    metalness: 0.82,
  });
  const goldMat = new THREE.MeshStandardMaterial({
    color: '#e5ba56',
    roughness: 0.22,
    metalness: 0.92,
  });
  const nicrMat = new THREE.MeshStandardMaterial({
    color: '#8c99a8',
    roughness: 0.34,
    metalness: 0.72,
  });
  const ptfSideMat = new THREE.MeshStandardMaterial({
    color: '#222730',
    roughness: 0.84,
    metalness: 0.08,
  });
  const overlapMat = new THREE.MeshStandardMaterial({
    color: '#7d563c',
    roughness: 0.65,
    metalness: 0.18,
  });
  const drillDarkMat = new THREE.MeshStandardMaterial({
    color: '#0b0f16',
    roughness: 0.9,
    metalness: 0.05,
  });

  // --------------------------------------------------------------------------
  // Adaptive Board & Cavity Proportions (Parametrically guarantees zero clipping!)
  // --------------------------------------------------------------------------
  const rOutAnnular = Math.min(1.52, Math.max(0.78, (res.outerDiamMils || 100) * 0.0138));
  const lVis = isAnnular
    ? rOutAnnular * 2
    : Math.min(3.8, Math.max(1.25, (res.lengthMils || 100) * 0.025));
  const wVis = isAnnular
    ? rOutAnnular * 2
    : Math.min(2.15, Math.max(0.62, (res.widthMils || 50) * 0.026));

  const padLen = 0.68;
  const overlap = Math.min(0.30, lVis * 0.22);
  const sideWidth = 1.28;
  const cavityHalfX = isAnnular
    ? Math.max(2.15, rOutAnnular + 0.62)
    : Math.max(2.25, lVis / 2 + padLen + 0.48);
  const boardL = (cavityHalfX + sideWidth) * 2;
  const viaOffsetX = cavityHalfX + sideWidth * 0.46;
  const boardW = isAnnular ? Math.max(5.6, rOutAnnular * 2 + 2.55) : Math.max(4.9, wVis + 2.65);

  const coreH = 0.52;
  const gndH = 0.075;
  const botMaskH = 0.04;
  const prepregH = 0.44;
  const topMaskH = 0.04;
  const topL1Y = prepregH + topMaskH;

  // --------------------------------------------------------------------------
  // 1. Lower Multilayer PCB Base: Bottom Mask -> L4 GND Plane -> FR-4 Core
  // --------------------------------------------------------------------------
  const botMask = ctx.addMesh(
    new THREE.BoxGeometry(boardL, botMaskH, boardW),
    satinMaskMat,
    [0, -coreH - gndH - botMaskH / 2, 0]
  );
  setProbe(botMask, 'Bottom Soldermask', 'LPI dark satin mask');

  const gndPlane = ctx.addMesh(
    new THREE.BoxGeometry(boardL + 0.015, gndH, boardW + 0.015),
    gndCuMat,
    [0, -coreH - gndH / 2, 0]
  );
  setProbe(
    gndPlane,
    'L4 Copper Reference Plane',
    `Solid GND plane · Thermal spreading sink`
  );

  const coreMesh = ctx.addMesh(
    new THREE.BoxGeometry(boardL, coreH, boardW),
    darkCoreMat,
    [0, -coreH / 2, 0]
  );
  setProbe(
    coreMesh,
    'FR-4 Core Dielectric',
    `${globalOpts?.substrate || 'FR-4'} · Er=${(globalOpts?.er ?? 4.6).toFixed(2)} · Tg=${globalOpts?.tg ?? 130}°C`
  );

  // Subtle front-edge hairline separating Core and GND plane
  ctx.addLineSegments(
    [
      new THREE.Vector3(-boardL / 2, 0.002, boardW / 2 + 0.005),
      new THREE.Vector3(boardL / 2, 0.002, boardW / 2 + 0.005),
      new THREE.Vector3(-boardL / 2, -coreH, boardW / 2 + 0.005),
      new THREE.Vector3(boardL / 2, -coreH, boardW / 2 + 0.005),
    ],
    '#64748b',
    0.55
  );

  // Helper: Laser-drilled Tapered Blind Microvia (L1 Top ENIG -> Buried L2 Cu)
  const addBlindMicrovia = (vx, vz, baseY, topY, traceDirX, portLabel) => {
    const h = topY - baseY;
    // Tapered laser microvia copper barrel
    const barrel = ctx.addMesh(
      new THREE.CylinderGeometry(0.155, 0.10, h, 24),
      brightCuMat,
      [vx, baseY + h / 2, vz]
    );
    setProbe(
      barrel,
      `Laser Blind Microvia (${portLabel})`,
      `L1 Top → L2 Buried Copper · Tapered laser-drilled barrel`
    );

    // L1 Top ENIG capture land
    const enigLand = ctx.addMesh(
      new THREE.CylinderGeometry(0.28, 0.28, 0.044, 28),
      goldMat,
      [vx, topY + 0.022, vz]
    );
    setProbe(enigLand, `L1 Top ENIG Pad (${portLabel})`, `Surface launch terminal connected to buried resistor`);

    // Via dimple center
    ctx.addMesh(
      new THREE.CylinderGeometry(0.095, 0.095, 0.05, 18),
      drillDarkMat,
      [vx, topY + 0.024, vz]
    );

    // L2 Buried capture pad on top of core
    const l2Cap = ctx.addMesh(
      new THREE.CylinderGeometry(0.24, 0.24, 0.072, 24),
      brightCuMat,
      [vx, baseY + 0.036, vz]
    );
    setProbe(l2Cap, `L2 Buried Capture Pad (${portLabel})`, `Copper landing pad under laser microvia`);

    // L1 Top 50Ω launch trace to board edge
    const exitLen = Math.max(0.45, boardL / 2 - Math.abs(vx) - 0.14);
    if (exitLen > 0.15 && traceDirX !== 0) {
      const l1Trace = ctx.addMesh(
        new THREE.BoxGeometry(exitLen, 0.038, 0.24),
        brightCuMat,
        [vx + traceDirX * (exitLen / 2 + 0.14), topY + 0.019, vz]
      );
      setProbe(l1Trace, `L1 Top Signal Trace (${portLabel})`, `Outer-layer routing into blind microvia`);

      // Subtle gold direction chevron on top trace
      const arrowX = vx + traceDirX * (exitLen * 0.55 + 0.14);
      const chevron = ctx.addMesh(
        new THREE.ConeGeometry(0.085, 0.18, 3),
        goldMat,
        [arrowX, topY + 0.048, vz],
        [0, 0, -Math.PI / 2]
      );
      setProbe(chevron, `Current Direction (${portLabel})`, `Conventional current I flow (+I → −I)`);
    }
  };

  // Streamline animated particles accumulator
  const animatedPulses = [];

  const addCurrentPath = (pointsVec3, colorHex = '#53d1cc', pulseCount = 4, speed = 0.34, radius = 0.018) => {
    const curve = new THREE.CatmullRomCurve3(pointsVec3, false, 'catmullrom', 0.18);
    // Subtle luminous streamline tube
    const tubeGeo = new THREE.TubeGeometry(curve, 36, radius, 8, false);
    const tubeMat = new THREE.MeshBasicMaterial({
      color: colorHex,
      transparent: true,
      opacity: 0.42,
    });
    ctx.addMesh(tubeGeo, tubeMat, [0, 0, 0], [0, 0, 0], false, false);

    // Moving bright charge pulses along the streamline
    const pGeo = new THREE.SphereGeometry(radius * 2.5, 10, 10);
    const pMat = new THREE.MeshBasicMaterial({ color: '#fef08a' });
    for (let i = 0; i < pulseCount; i++) {
      const phase = i / pulseCount;
      const initPos = curve.getPointAt(phase);
      const mesh = ctx.addMesh(pGeo, pMat, [initPos.x, initPos.y, initPos.z], [0, 0, 0], false, false);
      animatedPulses.push({
        curve,
        mesh,
        phase,
        speed,
      });
    }
  };

  // --------------------------------------------------------------------------
  // 2. Buried Layer 2 Construction — Distinct Physical Architecture per Process
  // --------------------------------------------------------------------------
  const activeSummary = `R=${fmtR(res.ohms)} · ${res.squares.toFixed(2)} sq · P_max=${res.maxPowerMw.toFixed(1)} mW · V_max=${res.maxVoltageV.toFixed(2)} V`;

  if (isAnnular) {
    // ========================================================================
    // EMBEDDED ANNULAR COAXIAL RESISTOR (Radial J(r) ∝ 1/r, Inner Via D_in)
    // ========================================================================
    const rOut = Math.min(1.52, Math.max(0.78, (res.outerDiamMils || 100) * 0.0138));
    const rIn = Math.max(0.28, Math.min(rOut - 0.30, (res.innerDiamMils || 40) * 0.0138));

    const mkRingGeo = (ri, ro, h, segs = 56) => {
      const sh = new THREE.Shape();
      sh.absarc(0, 0, ro, 0, Math.PI * 2, false);
      const hp = new THREE.Path();
      hp.absarc(0, 0, ri, 0, Math.PI * 2, true);
      sh.holes.push(hp);
      const g = new THREE.ExtrudeGeometry(sh, { depth: h, bevelEnabled: false, curveSegments: segs });
      g.rotateX(-Math.PI / 2);
      return g;
    };

    const cuH = 0.072;
    const filmH = 0.056;

    // Inner & Outer L2 Copper Ring Electrodes
    const innerPad = ctx.addMesh(
      new THREE.CylinderGeometry(rIn + 0.07, rIn + 0.07, cuH, 36),
      brightCuMat,
      [0, cuH / 2, 0]
    );
    setProbe(innerPad, 'Inner Coaxial Cu Electrode (D_in)', `D_in = ${fmtLen(res.innerDiamMils)} · Peak current density J_max`);

    const outerRing = ctx.addMesh(mkRingGeo(rOut - 0.07, rOut + 0.34, cuH), brightCuMat, [0, 0, 0]);
    setProbe(outerRing, 'Outer Coaxial Cu Collector (D_out)', `D_out = ${fmtLen(res.outerDiamMils)} · Collector ring to microvia`);

    // Active Resistive Annulus Body + Textured Top Face
    const annBody = ctx.addMesh(mkRingGeo(rIn, rOut, filmH), ptfSideMat, [0, 0.002, 0]);
    setProbe(annBody, 'Buried Annular Resistive Film', `${activeSummary} · Hotspot K=${res.crowdingFactor.toFixed(2)}×`);

    const annTex = createAnnularTopTexture({
      ohms: res.ohms,
      squares: res.squares,
      crowdingFactor: res.crowdingFactor,
      heatRatio,
    });
    if (annTex) {
      const topRingGeo = new THREE.RingGeometry(rIn + 0.005, rOut - 0.005, 56, 1);
      topRingGeo.rotateX(-Math.PI / 2);
      const topRingMat = new THREE.MeshStandardMaterial({
        map: annTex,
        roughness: 0.72,
        metalness: 0.1,
      });
      const topCap = ctx.addMesh(topRingGeo, topRingMat, [0, filmH + 0.005, 0], [0, 0, 0], false);
      setProbe(topCap, 'Buried Annular Resistive Film', `${activeSummary} · J(r) ∝ 1/r`);
    }

    // Stepped Inner & Outer Termination Overlap Rings
    const inOv = ctx.addMesh(mkRingGeo(Math.max(0.16, rIn - 0.07), rIn + 0.08, 0.042), overlapMat, [0, cuH, 0]);
    const outOv = ctx.addMesh(mkRingGeo(rOut - 0.08, rOut + 0.09, 0.042), overlapMat, [0, cuH, 0]);
    setProbe(inOv, 'Inner Termination Overlap', `Stepped paste overlap over D_in copper pad`);
    setProbe(outOv, 'Outer Termination Overlap', `Stepped paste overlap over D_out copper ring`);

    // Outer runner trace from outer collector ring -> right blind microvia
    const outerViaX = viaOffsetX;
    const runnerLen = Math.max(0.35, outerViaX - (rOut + 0.25));
    const runner = ctx.addMesh(
      new THREE.BoxGeometry(runnerLen, cuH, 0.26),
      brightCuMat,
      [rOut + 0.25 + runnerLen / 2, cuH / 2, 0]
    );
    setProbe(runner, 'L2 Buried Collector Trace', `Connects outer coaxial ring to blind microvia`);

    // Central Plated Through-Via passing solidly down through FR-4 Core & L4 GND
    const viaTopY = ctx.cutaway ? cuH + 0.18 : topL1Y;
    const viaBarrelH = coreH + gndH + viaTopY + 0.04;
    const viaCenterY = (-coreH - gndH + viaTopY) / 2;
    const centerVia = ctx.addMesh(
      new THREE.CylinderGeometry(0.16, 0.16, viaBarrelH, 28),
      brightCuMat,
      [0, viaCenterY, 0]
    );
    setProbe(centerVia, 'Central Coaxial Plated Via (Port 1)', `Feeds radial current into inner edge D_in = ${fmtLen(res.innerDiamMils)}`);

    ctx.addMesh(new THREE.CylinderGeometry(0.27, 0.27, 0.042, 28), goldMat, [0, viaTopY + 0.02, 0]);
    ctx.addMesh(new THREE.CylinderGeometry(0.10, 0.10, viaBarrelH + 0.05, 20), drillDarkMat, [0, viaCenterY, 0]);

    // Right blind microvia on laminated ledge
    addBlindMicrovia(outerViaX, 0, 0, topL1Y, 1, '−I OUT');

    // Fields ON: Radial current streamlines + inner-edge thermal hotspot ring!
    if (ctx.showFields) {
      // Inner-edge glowing hotspot ring (physically highlights J(r) ∝ 1/r, p(r) ∝ 1/r²)
      const hotColor = heatRatio > 0.95 ? '#f87171' : '#fb923c';
      const hotRingGeo = new THREE.RingGeometry(rIn + 0.01, rIn + (rOut - rIn) * 0.34, 48, 1);
      hotRingGeo.rotateX(-Math.PI / 2);
      const hotMat = new THREE.MeshBasicMaterial({
        color: hotColor,
        transparent: true,
        opacity: Math.min(0.58, 0.22 + heatRatio * 0.35),
        side: THREE.DoubleSide,
      });
      const hotMesh = ctx.addMesh(hotRingGeo, hotMat, [0, filmH + 0.018, 0], [0, 0, 0], false, false);
      setProbe(hotMesh, `Inner Hotspot Zone (K = ${res.crowdingFactor.toFixed(2)}×)`, `Peak power density concentrates along D_in`);

      // 6 Radial streamlines fanning out from center via -> outer ring
      const speed = 0.28 + heatRatio * 0.32;
      for (let i = 0; i < 6; i++) {
        const a = (i / 6) * Math.PI * 2;
        const pts = [
          new THREE.Vector3(Math.cos(a) * 0.14, viaTopY + 0.05, Math.sin(a) * 0.14),
          new THREE.Vector3(Math.cos(a) * (rIn + 0.04), filmH + 0.05, Math.sin(a) * (rIn + 0.04)),
          new THREE.Vector3(Math.cos(a) * ((rIn + rOut) * 0.5), filmH + 0.05, Math.sin(a) * ((rIn + rOut) * 0.5)),
          new THREE.Vector3(Math.cos(a) * (rOut + 0.08), cuH + 0.05, Math.sin(a) * (rOut + 0.08)),
        ];
        addCurrentPath(pts, '#fbbf24', 2, speed, 0.014);
      }
      // Collector return path up right microvia to L1
      addCurrentPath(
        [
          new THREE.Vector3(rOut + 0.16, cuH + 0.05, 0),
          new THREE.Vector3(outerViaX, cuH + 0.05, 0),
          new THREE.Vector3(outerViaX, topL1Y + 0.06, 0),
          new THREE.Vector3(boardL / 2 - 0.1, topL1Y + 0.06, 0),
        ],
        '#53d1cc',
        4,
        speed,
        0.018
      );
    }

    // Crisp Non-Overlapping CAD Dimensions for Annular Mode
    ctx.addCadDimension(
      [-rOut, 0.09, rOut + 0.58],
      [rOut, 0.09, rOut + 0.58],
      `D_out = ${fmtLen(res.outerDiamMils)}`,
      [0, 0.18, 0.12],
      '#6edcd8'
    );
    ctx.addCadDimension(
      [-rIn, viaTopY + 0.24, 0],
      [rIn, viaTopY + 0.24, 0],
      `D_in = ${fmtLen(res.innerDiamMils)}`,
      [0, 0.22, -0.14],
      '#f6c343'
    );
  } else if (isSubtractive) {
    // ========================================================================
    // SUBTRACTIVE COPPER-NICKEL (OhmegaPly® NiP / Ticer TCR® NiCr Foil):
    // Continuous thin metallic NiP/NiCr foil ON BOTTOM directly on FR-4 Core;
    // thick etched Copper electrodes ON TOP exposing exact window length L!
    // ========================================================================
    const filmH = 0.038;
    const cuH = 0.082;
    const padW = wVis + 0.30;
    const totalFoilL = lVis + padLen * 2 + 0.16;

    // 1. Continuous Buried NiP/NiCr Foil directly on FR-4 Core (extends UNDER both Cu pads!)
    const foilMesh = ctx.addMesh(
      new THREE.BoxGeometry(totalFoilL, filmH, wVis),
      nicrMat,
      [0, filmH / 2, 0]
    );
    setProbe(foilMesh, 'Continuous NiP / NiCr Resistive Foil', `Sits UNDER copper electrodes · ${activeSummary}`);

    // Top active exposed window textured with crisp unit-square dividers & R readout
    const resTex = createResistorTopTexture({
      isSubtractive: true,
      ohms: res.ohms,
      squares: res.squares,
      sheetRes: res.sheetRes,
      heatRatio,
    });
    if (resTex) {
      const topPlane = new THREE.PlaneGeometry(lVis - 0.02, wVis - 0.02);
      topPlane.rotateX(-Math.PI / 2);
      const topMat = new THREE.MeshStandardMaterial({
        map: resTex,
        roughness: 0.36,
        metalness: 0.58,
      });
      const activeWin = ctx.addMesh(topPlane, topMat, [0, filmH + 0.004, 0], [0, 0, 0], false);
      setProbe(activeWin, 'Exposed NiP / NiCr Etched Window (L × W)', `${activeSummary} · ${res.sheetRes} Ω/□`);
    }

    // 2. Chemically Etched Copper Electrodes ON TOP of NiP Foil (trapezoidal etch sidewalls!)
    for (const sign of [-1, 1]) {
      const bevel = 0.07;
      const innerX = sign * (lVis / 2);
      const outerX = sign * (lVis / 2 + padLen);
      const shape = new THREE.Shape();
      if (sign < 0) {
        shape.moveTo(outerX, 0);
        shape.lineTo(innerX, 0);
        shape.lineTo(innerX - bevel, cuH);
        shape.lineTo(outerX, cuH);
      } else {
        shape.moveTo(innerX, 0);
        shape.lineTo(outerX, 0);
        shape.lineTo(outerX, cuH);
        shape.lineTo(innerX + bevel, cuH);
      }
      shape.closePath();
      const geo = new THREE.ExtrudeGeometry(shape, { depth: padW, bevelEnabled: false });
      geo.translate(0, filmH, -padW / 2);
      geo.computeVertexNormals();
      const elec = ctx.addMesh(geo, brightCuMat, [0, 0, 0]);
      setProbe(
        elec,
        `Etched Copper Electrode (${sign < 0 ? 'Left +I' : 'Right −I'})`,
        `Sits ON TOP of NiP/NiCr foil · Wet-etched edge defines exact L = ${fmtLen(res.lengthMils)}`
      );

      // Buried L2 copper runner trace to blind microvia
      const traceLen = Math.max(0.22, viaOffsetX - (lVis / 2 + padLen));
      const l2Run = ctx.addMesh(
        new THREE.BoxGeometry(traceLen + 0.12, cuH, 0.26),
        brightCuMat,
        [sign * (lVis / 2 + padLen + traceLen / 2), filmH + cuH / 2, 0]
      );
      setProbe(l2Run, 'L2 Buried Copper Trace', `Routes etched electrode to blind laser microvia`);
    }

    addBlindMicrovia(-viaOffsetX, 0, 0, topL1Y, -1, '+I IN');
    addBlindMicrovia(viaOffsetX, 0, 0, topL1Y, 1, '−I OUT');

    // Fields ON: 3D L1->Microvia->L2->Window->Microvia->L1 current streamlines + Joule glow
    if (ctx.showFields) {
      const glowColor = heatRatio > 0.95 ? '#f87171' : '#fb923c';
      const glowPlane = new THREE.PlaneGeometry(lVis - 0.04, wVis - 0.04);
      glowPlane.rotateX(-Math.PI / 2);
      const glowMesh = ctx.addMesh(
        glowPlane,
        new THREE.MeshBasicMaterial({
          color: glowColor,
          transparent: true,
          opacity: Math.min(0.42, 0.10 + heatRatio * 0.26),
        }),
        [0, filmH + 0.012, 0],
        [0, 0, 0],
        false,
        false
      );
      setProbe(glowMesh, 'Active Joule Thermal Dissipation', `${res.appliedVoltageV > 0 ? `${res.appliedPowerMw.toFixed(1)} mW (${res.powerUtilizationPct.toFixed(0)}% of P_max)` : `Max ${res.maxPowerMw.toFixed(1)} mW @ ${res.powerDensityWPerSqIn} W/in²`}`);

      const speed = 0.26 + heatRatio * 0.30;
      const zOffsets = [-wVis * 0.28, 0, wVis * 0.28];
      zOffsets.forEach((zo, idx) => {
        const pts = [
          new THREE.Vector3(-boardL / 2 + 0.12, topL1Y + 0.06, 0),
          new THREE.Vector3(-viaOffsetX, topL1Y + 0.06, 0),
          new THREE.Vector3(-viaOffsetX, filmH + cuH + 0.04, 0),
          new THREE.Vector3(-lVis / 2 - 0.12, filmH + cuH + 0.05, zo),
          new THREE.Vector3(-lVis / 2 + 0.08, filmH + 0.045, zo),
          new THREE.Vector3(0, filmH + 0.045, zo),
          new THREE.Vector3(lVis / 2 - 0.08, filmH + 0.045, zo),
          new THREE.Vector3(lVis / 2 + 0.12, filmH + cuH + 0.05, zo),
          new THREE.Vector3(viaOffsetX, filmH + cuH + 0.04, 0),
          new THREE.Vector3(viaOffsetX, topL1Y + 0.06, 0),
          new THREE.Vector3(boardL / 2 - 0.12, topL1Y + 0.06, 0),
        ];
        addCurrentPath(pts, idx === 1 ? '#f6c343' : '#53d1cc', idx === 1 ? 5 : 3, speed, idx === 1 ? 0.019 : 0.014);
      });
    }

    // Crisp Non-Overlapping CAD Dimensions (guaranteed inside open cutaway!)
    ctx.addCadDimension(
      [-lVis / 2, 0.09, wVis / 2 + 0.62],
      [lVis / 2, 0.09, wVis / 2 + 0.62],
      `L = ${fmtLen(res.lengthMils)} (${res.squares.toFixed(2)} sq)`,
      [0, 0.18, 0.12],
      '#6edcd8'
    );
    ctx.addCadDimension(
      [lVis / 2 + padLen * 0.45, filmH + cuH + 0.24, -wVis / 2],
      [lVis / 2 + padLen * 0.45, filmH + cuH + 0.24, wVis / 2],
      `W = ${fmtLen(res.widthMils)}`,
      [0, 0.24, 0],
      '#f6c343'
    );
  } else {
    // ========================================================================
    // ADDITIVE SCREENED PTF (Polymer Thick Film Carbon Paste):
    // Copper electrodes ON BOTTOM directly on FR-4 Core; screen-printed carbon
    // paste spans active length L and climbs UP & OVER both copper pads!
    // ========================================================================
    const cuH = 0.075;
    const pasteH = 0.060;
    const padW = wVis + 0.34;
    const ramp = 0.095;
    const halfL = lVis / 2;

    // 1. Left & Right L2 Copper Contact Electrodes directly on FR-4 Core
    for (const sign of [-1, 1]) {
      const padCenterX = sign * (halfL + padLen / 2);
      const padMesh = ctx.addMesh(
        new THREE.BoxGeometry(padLen, cuH, padW),
        brightCuMat,
        [padCenterX, cuH / 2, 0]
      );
      setProbe(
        padMesh,
        `L2 Copper Electrode (${sign < 0 ? 'Left +I' : 'Right −I'})`,
        `Etched first on core · PTF carbon paste overlaps by ~${pm.overlapMils || 10} mils`
      );

      const traceLen = Math.max(0.22, viaOffsetX - (halfL + padLen));
      const l2Run = ctx.addMesh(
        new THREE.BoxGeometry(traceLen + 0.12, cuH, 0.26),
        brightCuMat,
        [sign * (halfL + padLen + traceLen / 2), cuH / 2, 0]
      );
      setProbe(l2Run, 'L2 Buried Copper Trace', `Connects electrode pad to laser blind microvia`);
    }

    // 2. True Stepped Extruded Profile of Screen-Printed PTF Paste climbing OVER both Cu pads
    const ptfShape = new THREE.Shape();
    ptfShape.moveTo(-halfL - overlap, cuH);
    ptfShape.lineTo(-halfL, cuH);
    ptfShape.lineTo(-halfL, 0.002);
    ptfShape.lineTo(halfL, 0.002);
    ptfShape.lineTo(halfL, cuH);
    ptfShape.lineTo(halfL + overlap, cuH);
    ptfShape.lineTo(halfL + overlap - 0.03, cuH + pasteH);
    ptfShape.lineTo(halfL - 0.01, cuH + pasteH);
    ptfShape.lineTo(halfL - ramp, pasteH);
    ptfShape.lineTo(-halfL + ramp, pasteH);
    ptfShape.lineTo(-halfL + 0.01, cuH + pasteH);
    ptfShape.lineTo(-halfL - overlap + 0.03, cuH + pasteH);
    ptfShape.closePath();

    const ptfGeo = new THREE.ExtrudeGeometry(ptfShape, { depth: wVis, bevelEnabled: false });
    ptfGeo.translate(0, 0, -wVis / 2);
    ptfGeo.computeVertexNormals();
    const ptfBody = ctx.addMesh(ptfGeo, ptfSideMat, [0, 0, 0]);
    setProbe(ptfBody, 'Screen-Printed PTF Carbon Paste', `${activeSummary} · ${res.sheetRes} Ω/□`);

    // Distinct termination overlap strips on elevated meniscus shoulders
    for (const sign of [-1, 1]) {
      const ovStrip = ctx.addMesh(
        new THREE.BoxGeometry(overlap - 0.03, 0.012, wVis + 0.008),
        overlapMat,
        [sign * (halfL + overlap / 2), cuH + pasteH + 0.005, 0]
      );
      setProbe(
        ovStrip,
        'Stepped Termination Overlap Zone',
        `Carbon paste climbs over L2 Cu pad (~${pm.overlapMils || 10} mils overlap for low contact R)`
      );
    }

    // Crisp Unit-Square Grid + Resistance Readout Texture on Active Strip
    const resTex = createResistorTopTexture({
      isSubtractive: false,
      ohms: res.ohms,
      squares: res.squares,
      sheetRes: res.sheetRes,
      heatRatio,
    });
    if (resTex) {
      const activeSpan = Math.max(0.35, lVis - ramp * 2);
      const topPlane = new THREE.PlaneGeometry(activeSpan, wVis - 0.02);
      topPlane.rotateX(-Math.PI / 2);
      const topMat = new THREE.MeshStandardMaterial({
        map: resTex,
        roughness: 0.78,
        metalness: 0.08,
      });
      const activeTop = ctx.addMesh(topPlane, topMat, [0, pasteH + 0.004, 0], [0, 0, 0], false);
      setProbe(activeTop, 'Active PTF Resistive Body (L × W)', `${activeSummary} · ${res.sheetRes} Ω/□`);
    }

    addBlindMicrovia(-viaOffsetX, 0, 0, topL1Y, -1, '+I IN');
    addBlindMicrovia(viaOffsetX, 0, 0, topL1Y, 1, '−I OUT');

    // Fields ON: Complete 3D L1->Microvia->L2->PTF->Microvia->L1 Current Streamlines + Thermal Radiance
    if (ctx.showFields) {
      const glowColor = heatRatio > 0.95 ? '#f87171' : '#fb923c';
      const activeSpan = Math.max(0.35, lVis - ramp * 2);
      const glowPlane = new THREE.PlaneGeometry(activeSpan, wVis - 0.04);
      glowPlane.rotateX(-Math.PI / 2);
      const glowMesh = ctx.addMesh(
        glowPlane,
        new THREE.MeshBasicMaterial({
          color: glowColor,
          transparent: true,
          opacity: Math.min(0.42, 0.09 + heatRatio * 0.28),
        }),
        [0, pasteH + 0.012, 0],
        [0, 0, 0],
        false,
        false
      );
      setProbe(
        glowMesh,
        'Joule Heating Thermal Field',
        res.appliedVoltageV > 0
          ? `${res.appliedPowerMw.toFixed(1)} mW (${res.powerUtilizationPct.toFixed(0)}% of ${res.maxPowerMw.toFixed(1)} mW)`
          : `Max ${res.maxPowerMw.toFixed(1)} mW @ ${res.powerDensityWPerSqIn} W/in²`
      );

      const speed = 0.26 + heatRatio * 0.30;
      const zOffsets = [-wVis * 0.28, 0, wVis * 0.28];
      zOffsets.forEach((zo, idx) => {
        const pts = [
          new THREE.Vector3(-boardL / 2 + 0.12, topL1Y + 0.06, 0),
          new THREE.Vector3(-viaOffsetX, topL1Y + 0.06, 0),
          new THREE.Vector3(-viaOffsetX, cuH + 0.04, 0),
          new THREE.Vector3(-halfL - overlap * 0.5, cuH + pasteH + 0.04, zo),
          new THREE.Vector3(-halfL + ramp, pasteH + 0.045, zo),
          new THREE.Vector3(0, pasteH + 0.045, zo),
          new THREE.Vector3(halfL - ramp, pasteH + 0.045, zo),
          new THREE.Vector3(halfL + overlap * 0.5, cuH + pasteH + 0.04, zo),
          new THREE.Vector3(viaOffsetX, cuH + 0.04, 0),
          new THREE.Vector3(viaOffsetX, topL1Y + 0.06, 0),
          new THREE.Vector3(boardL / 2 - 0.12, topL1Y + 0.06, 0),
        ];
        addCurrentPath(pts, idx === 1 ? '#f6c343' : '#53d1cc', idx === 1 ? 5 : 3, speed, idx === 1 ? 0.019 : 0.014);
      });
    }

    // Crisp Non-Overlapping CAD Dimensions
    ctx.addCadDimension(
      [-halfL, 0.09, wVis / 2 + 0.62],
      [halfL, 0.09, wVis / 2 + 0.62],
      `L = ${fmtLen(res.lengthMils)} (${res.squares.toFixed(2)} sq)`,
      [0, 0.18, 0.12],
      '#6edcd8'
    );
    ctx.addCadDimension(
      [halfL + padLen * 0.45, cuH + pasteH + 0.24, -wVis / 2],
      [halfL + padLen * 0.45, cuH + pasteH + 0.24, wVis / 2],
      `W = ${fmtLen(res.widthMils)}`,
      [0, 0.24, 0],
      '#f6c343'
    );
  }

  // --------------------------------------------------------------------------
  // 3. Upper Prepreg & L1 Top Soldermask (Machined U-Cutaway vs Full Lamination)
  // --------------------------------------------------------------------------
  if (ctx.cutaway) {
    const backDepth = Math.max(0.76, (boardW - wVis) * 0.34);
    const frontSpanZ = boardW - backDepth;

    // Back Laminated Rim (-Z)
    const backPreg = ctx.addMesh(
      new THREE.BoxGeometry(boardL, prepregH, backDepth),
      prepregEdgeMat,
      [0, prepregH / 2, -boardW / 2 + backDepth / 2],
      [0, 0, 0],
      false
    );
    setProbe(backPreg, 'Resin-Filled Prepreg Encapsulation', 'Laminates L2 buried resistor inside multilayer PCB');

    const backMask = ctx.addMesh(
      new THREE.BoxGeometry(boardL, topMaskH, backDepth),
      satinMaskMat,
      [0, prepregH + topMaskH / 2, -boardW / 2 + backDepth / 2]
    );
    setProbe(backMask, 'L1 Top Soldermask', 'Outer-layer LPI mask over prepreg');

    // Left & Right Laminated Microvia Ledges (support L1 ENIG pads & blind microvias)
    for (const sign of [-1, 1]) {
      const ledgeX = sign * (boardL / 2 - sideWidth / 2);
      const ledgeZ = backDepth / 2;
      const sidePreg = ctx.addMesh(
        new THREE.BoxGeometry(sideWidth, prepregH, frontSpanZ),
        prepregEdgeMat,
        [ledgeX, prepregH / 2, ledgeZ],
        [0, 0, 0],
        false
      );
      setProbe(sidePreg, 'Prepreg Dielectric (Microvia Zone)', 'Laser-drilled dielectric between L1 Top and L2 Buried');

      const sideMask = ctx.addMesh(
        new THREE.BoxGeometry(sideWidth, topMaskH, frontSpanZ),
        satinMaskMat,
        [ledgeX, prepregH + topMaskH / 2, ledgeZ]
      );
      setProbe(sideMask, 'L1 Top Outer Layer', 'Supports 50Ω launch trace and blind microvia capture pad');
    }

    // Crisp hairline outlining the machined cutaway opening on L1
    const winHalfX = boardL / 2 - sideWidth;
    const winBackZ = -boardW / 2 + backDepth;
    const winFrontZ = boardW / 2;
    const yTop = prepregH + topMaskH + 0.005;
    ctx.addLineSegments(
      [
        new THREE.Vector3(-winHalfX, yTop, winFrontZ),
        new THREE.Vector3(-winHalfX, yTop, winBackZ),
        new THREE.Vector3(-winHalfX, yTop, winBackZ),
        new THREE.Vector3(winHalfX, yTop, winBackZ),
        new THREE.Vector3(winHalfX, yTop, winBackZ),
        new THREE.Vector3(winHalfX, yTop, winFrontZ),
      ],
      '#53d1cc',
      0.65
    );
  } else {
    // Full Lamination Mode — translucent encapsulating prepreg & L1 soldermask
    const fullPreg = ctx.addMesh(
      new THREE.BoxGeometry(boardL, prepregH, boardW),
      prepregEdgeMat,
      [0, prepregH / 2, 0],
      [0, 0, 0],
      false
    );
    setProbe(fullPreg, 'Full Prepreg Lamination (Cutaway OFF)', 'Buried resistor fully encapsulated beneath L1');

    const fullMask = ctx.addMesh(
      new THREE.BoxGeometry(boardL, topMaskH, boardW),
      topMaskTranslucentMat,
      [0, prepregH + topMaskH / 2, 0],
      [0, 0, 0],
      false
    );
    setProbe(fullMask, 'L1 Top Soldermask (Translucent Preview)', 'Toggle Cutaway ON to inspect buried L2 layer directly');
  }

  // --------------------------------------------------------------------------
  // 4. Clean Vertical Layer Stack Callouts along Front-Left Cutaway Edge
  // --------------------------------------------------------------------------
  const lx = -boardL / 2 - 0.14;
  const lz = boardW / 2 + 0.04;
  ctx.addCadTag([lx - 0.34, topL1Y + 0.05, lz], 'L1 Top Cu', '#e5ba56', 1.05);
  ctx.addCadTag([lx - 0.36, prepregH * 0.52, lz], 'Prepreg', '#a3be8c', 0.98);
  ctx.addCadTag([lx - 0.36, 0.04, lz], 'L2 Buried', '#6edcd8', 1.05);
  ctx.addCadTag([lx - 0.36, -coreH * 0.52, lz], 'FR-4 Core', '#94a3b8', 0.98);
  ctx.addCadTag([lx - 0.34, -coreH - gndH - 0.05, lz], 'L4 GND', '#df823c', 1.0);

  // Port labels cleanly above outer traces
  if (!isAnnular) {
    ctx.addCadTag([-boardL / 2 + 0.45, topL1Y + 0.28, -0.52], '+I IN', '#6edcd8', 0.85);
    ctx.addCadTag([boardL / 2 - 0.45, topL1Y + 0.28, -0.52], '−I OUT', '#f6c343', 0.85);
  } else {
    ctx.addCadTag([0, (ctx.cutaway ? 0.30 : topL1Y) + 0.32, 0.42], '+I CENTER VIA', '#6edcd8', 1.0);
    ctx.addCadTag([boardL / 2 - 0.45, topL1Y + 0.28, -0.52], '−I RING OUT', '#f6c343', 0.98);
  }

  // Register smooth frame-rate-independent animation loop (first arg = elapsed t)
  if (animatedPulses.length > 0) {
    ctx.addAnimator((t) => {
      for (const p of animatedPulses) {
        const u = ((t * p.speed + p.phase) % 1 + 1) % 1;
        const pos = p.curve.getPointAt(u);
        p.mesh.position.copy(pos);
      }
    });
  }

  return { pos: [0.35, 4.35, 6.85], target: [0, 0.05, 0.1] };
}
