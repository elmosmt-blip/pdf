// ============================================================================
// 3D Scene: EXT-11 Power Plane DC IR Drop ("Swiss-Cheese") & Planar Transformer
// Visual grammar:
//   - Mode A: Cadence Sigrity PowerDC / Altium PDN Analyzer 3D Native Voltage &
//             Web-Hotspot Heatmap mapped directly onto perforated copper planes,
//             VRM->Load busbars, per-via crowding colors & animated web streamlines!
//   - Mode B: Cutaway Planar Ferrite E-Core with P/S Interleaved Spiral Windings
//             & 3D MMF Leakage Flux Curtain scaling dynamically with peak MMF!
// ============================================================================
import * as THREE from 'three';

function createPdnHeatmapTexture(result) {
  if (typeof document === 'undefined') return null;
  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 256;
  const ctx = canvas.getContext('2d');
  if (!ctx) return null;

  // Continuous Voltage Drop Gradient: Green VRM (left) -> Cyan -> Gold -> Red Load (right)
  const grad = ctx.createLinearGradient(0, 0, 256, 0);
  grad.addColorStop(0.0, '#16a34a');
  grad.addColorStop(0.32, '#0ea5e9');
  grad.addColorStop(0.68, '#f59e0b');
  grad.addColorStop(1.0, result.status === 'critical' ? '#ef4444' : '#f97316');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 256, 256);

  // Overlay subtle copper ligament J_web hotspot streaks between BGA hole rows
  const hotAlpha = Math.min(0.58, (result.webCurrentDensityAMm2 || 20) / 110);
  ctx.fillStyle = `rgba(255, 65, 45, ${hotAlpha.toFixed(2)})`;
  for (let r = 0; r < 6; r++) {
    const y = 22 + r * 42;
    ctx.fillRect(28, y - 5, 200, 10);
  }

  // Subtle metallic grid lines
  ctx.strokeStyle = 'rgba(255,255,255,0.12)';
  ctx.lineWidth = 1;
  for (let x = 0; x < 256; x += 32) {
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, 256);
    ctx.stroke();
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.ClampToEdgeWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function buildSwissCheeseScene(result) {
  const root = new THREE.Group();
  const planes = Math.min(4, Math.max(1, result.parallelPlanes || 2));
  const pitch = Math.max(0.4, result.bgaPitchMm || 0.8);
  const apRatio = Math.min(0.94, Math.max(0.22, (result.antipadDiamMm || 0.55) / pitch));

  const gridN = 5;
  const cellSpan = 1.65;
  const planeSpan = gridN * cellSpan + 1.5;
  const holeRadius = cellSpan * apRatio * 0.45;
  const hw = planeSpan * 0.5;

  // Build perforated copper plane shape with circular BGA anti-pad holes
  const shape = new THREE.Shape();
  shape.moveTo(-hw, -hw);
  shape.lineTo(hw, -hw);
  shape.lineTo(hw, hw);
  shape.lineTo(-hw, hw);
  shape.closePath();

  const holeCenters = [];
  for (let gx = 0; gx < gridN; gx++) {
    for (let gz = 0; gz < gridN; gz++) {
      const cx = (gx - (gridN - 1) * 0.5) * cellSpan;
      const cz = (gz - (gridN - 1) * 0.5) * cellSpan;
      holeCenters.push([cx, cz, gx]);
      const hPath = new THREE.Path();
      hPath.absarc(cx, cz, holeRadius, 0, Math.PI * 2, true);
      shape.holes.push(hPath);
    }
  }

  const extrudeGeo = new THREE.ExtrudeGeometry(shape, {
    depth: 0.16,
    bevelEnabled: false,
    curveSegments: 16,
  });
  // Normalize UVs across [0, 1] so the PowerDC V(x,y) heatmap aligns edge-to-edge on the copper sheet!
  const posAttr = extrudeGeo.attributes.position;
  const uvAttr = extrudeGeo.attributes.uv;
  if (posAttr && uvAttr) {
    for (let i = 0; i < posAttr.count; i++) {
      const u = (posAttr.getX(i) + hw) / planeSpan;
      const v = (posAttr.getY(i) + hw) / planeSpan;
      uvAttr.setXY(i, Math.max(0, Math.min(1, u)), Math.max(0, Math.min(1, v)));
    }
    uvAttr.needsUpdate = true;
  }
  extrudeGeo.rotateX(-Math.PI * 0.5);

  const heatTex = createPdnHeatmapTexture(result);
  const planeMat = new THREE.MeshStandardMaterial({
    map: heatTex,
    color: heatTex ? 0xffffff : result.webMerged ? 0xff4455 : 0xd9843b,
    roughness: 0.32,
    metalness: 0.52,
  });

  // Translucent FR-4 PCB Dielectric Body
  const sub = new THREE.Mesh(
    new THREE.BoxGeometry(planeSpan + 0.6, planes * 0.72 + 0.45, planeSpan + 0.6),
    new THREE.MeshStandardMaterial({
      color: 0x163829,
      transparent: true,
      opacity: 0.24,
      roughness: 0.75,
    })
  );
  sub.position.y = (planes - 1) * 0.36;
  root.add(sub);

  for (let p = 0; p < planes; p++) {
    const sheet = new THREE.Mesh(extrudeGeo, planeMat);
    sheet.position.y = p * 0.72;
    root.add(sheet);
  }

  // VRM Source Copper Busbar (Left = Green) & SoC Load Edge (Right = Red/Amber)
  const vrmBar = new THREE.Mesh(
    new THREE.BoxGeometry(0.45, planes * 0.72 + 0.25, planeSpan),
    new THREE.MeshStandardMaterial({ color: 0x22c55e, emissive: 0x15803d, emissiveIntensity: 0.45, metalness: 0.6 })
  );
  vrmBar.position.set(-hw - 0.24, (planes - 1) * 0.36 + 0.08, 0);
  root.add(vrmBar);

  const loadBar = new THREE.Mesh(
    new THREE.BoxGeometry(0.45, planes * 0.72 + 0.25, planeSpan),
    new THREE.MeshStandardMaterial({
      color: result.status === 'critical' ? 0xef4444 : 0xf59e0b,
      emissive: result.status === 'critical' ? 0xb91c1c : 0xb45309,
      emissiveIntensity: 0.5,
      metalness: 0.6,
    })
  );
  loadBar.position.set(hw + 0.24, (planes - 1) * 0.36 + 0.08, 0);
  root.add(loadBar);

  // Plated Power Vias colored by Current Crowding + BGA Solder Balls
  const viaH = planes * 0.72 + 0.48;
  const viaGeo = new THREE.CylinderGeometry(0.15, 0.15, viaH, 12);
  const ballGeo = new THREE.SphereGeometry(0.25, 14, 10);
  const ballMat = new THREE.MeshStandardMaterial({ color: 0xdbe5f0, roughness: 0.2, metalness: 0.92 });

  holeCenters.forEach(([cx, cz, gx], idx) => {
    const isPowerVia = idx % 2 === 0;
    // Nearest power vias (gx === 0 or 4 depending on entry) carry peak crowded current (red-orange!)
    const viaColor = !isPowerVia
      ? 0x64748b
      : gx === 0 && result.crowdingRatio > 1.35
      ? 0xff4d5a
      : gx <= 1
      ? 0xf59e0b
      : 0x38bdf8;
    const vMat = new THREE.MeshStandardMaterial({
      color: viaColor,
      emissive: isPowerVia && gx === 0 ? 0xdc2626 : 0x000000,
      emissiveIntensity: 0.55,
      roughness: 0.26,
      metalness: 0.82,
    });
    const via = new THREE.Mesh(viaGeo, vMat);
    via.position.set(cx, (planes - 1) * 0.36 + 0.08, cz);
    root.add(via);

    const ball = new THREE.Mesh(ballGeo, ballMat);
    ball.position.set(cx, planes * 0.72 + 0.42, cz);
    root.add(ball);
  });

  // Animated DC Current Streamline Pulses squeezing through the copper webs BETWEEN anti-pad rows!
  const webZPositions = [];
  for (let gz = 0; gz < gridN - 1; gz++) {
    webZPositions.push((gz - (gridN - 2) * 0.5) * cellSpan);
  }
  const streamPulses = [];
  const pulseGeo = new THREE.ConeGeometry(0.12, 0.32, 8);
  pulseGeo.rotateZ(-Math.PI * 0.5);
  const pulseMat = new THREE.MeshBasicMaterial({ color: 0xfef08a });

  webZPositions.forEach((wz) => {
    for (let k = 0; k < 3; k++) {
      const cone = new THREE.Mesh(pulseGeo, pulseMat);
      cone.position.set(0, (planes - 1) * 0.72 + 0.22, wz);
      root.add(cone);
      streamPulses.push({ mesh: cone, wz, phaseOffset: k / 3 });
    }
  });

  const animate = (t) => {
    streamPulses.forEach((sp) => {
      const u = ((t * 0.45 + sp.phaseOffset) % 1);
      sp.mesh.position.x = -hw + 0.4 + u * (planeSpan - 0.8);
    });
  };
  return { group: root, animate };
}

function buildPlanarTransformerScene(result) {
  const root = new THREE.Group();

  // Planar Ferrite E-Core: Solid Lower Half + Translucent Cutaway Upper Plate so Windings shine clearly!
  const ferriteBotMat = new THREE.MeshStandardMaterial({ color: 0x232933, roughness: 0.42, metalness: 0.42 });
  const ferriteTopMat = new THREE.MeshStandardMaterial({
    color: 0x334155,
    roughness: 0.38,
    metalness: 0.45,
    transparent: true,
    opacity: 0.38,
  });
  const coreW = 8.6;
  const coreD = 5.4;
  const plateH = 0.62;

  const botPlate = new THREE.Mesh(new THREE.BoxGeometry(coreW, plateH, coreD), ferriteBotMat);
  botPlate.position.y = -1.68;
  root.add(botPlate);

  const topPlate = new THREE.Mesh(new THREE.BoxGeometry(coreW, plateH, coreD), ferriteTopMat);
  topPlate.position.y = 2.08;
  root.add(topPlate);

  const legH = 3.1;
  const centerPost = new THREE.Mesh(new THREE.CylinderGeometry(1.12, 1.12, legH, 24), ferriteBotMat);
  centerPost.position.y = 0.2;
  root.add(centerPost);

  const sideLegL = new THREE.Mesh(new THREE.BoxGeometry(0.92, legH, coreD), ferriteBotMat);
  sideLegL.position.set(-coreW * 0.5 + 0.46, 0.2, 0);
  const sideLegR = sideLegL.clone();
  sideLegR.position.x = coreW * 0.5 - 0.46;
  root.add(sideLegL, sideLegR);

  // Stacked Interleaved Planar Windings matching exact engine sequence (`result.windingSeq`)
  const seq = (result.windingSeq && result.windingSeq.length > 0)
    ? result.windingSeq.slice(0, 8)
    : ['P', 'S', 'P', 'S', 'P', 'S', 'P', 'S'];

  const primMat = new THREE.MeshStandardMaterial({
    color: 0xf59e0b,
    emissive: 0x9a3412,
    emissiveIntensity: 0.32,
    roughness: 0.22,
    metalness: 0.86,
  });
  const secMat = new THREE.MeshStandardMaterial({
    color: 0x38bdf8,
    emissive: 0x0369a1,
    emissiveIntensity: 0.35,
    roughness: 0.22,
    metalness: 0.86,
  });

  const totalL = seq.length;
  const zPitch = Math.min(0.32, 2.45 / Math.max(1, totalL));
  const startY = -((totalL - 1) * zPitch) * 0.5 + 0.2;
  const turnsVis = Math.min(4, Math.max(1, result.turnsPerLayer || 2));

  seq.forEach((kind, idx) => {
    const y = startY + idx * zPitch;
    const mat = kind === 'P' ? primMat : secMat;
    for (let t = 0; t < turnsVis; t++) {
      const rMid = 1.48 + (t / Math.max(1, turnsVis)) * 1.42;
      const ring = new THREE.Mesh(new THREE.TorusGeometry(rMid, 0.088, 10, 36), mat);
      ring.rotation.x = Math.PI * 0.5;
      ring.position.y = y;
      root.add(ring);
    }
  });

  // Translucent FR-4 Planar PCB Carrier
  const pcbCarrier = new THREE.Mesh(
    new THREE.BoxGeometry(coreW * 0.76, totalL * zPitch + 0.2, coreD * 1.3),
    new THREE.MeshStandardMaterial({ color: 0x166534, transparent: true, opacity: 0.2, roughness: 0.7 })
  );
  pcbCarrier.position.y = 0.2;
  root.add(pcbCarrier);

  // 3D Leakage H-Field Intensity Curtain inside Core Window (scales with Peak MMF / Interleaving!)
  const mmfSeverity = result.interleaveMode === 'separated' ? 1.0 : result.interleaveMode === 'half' ? 0.52 : 0.22;
  const fluxColor = result.interleaveMode === 'separated' ? 0xf87171 : result.interleaveMode === 'half' ? 0xf59e0b : 0x4ade80;
  const fluxMat = new THREE.MeshStandardMaterial({
    color: fluxColor,
    emissive: fluxColor,
    emissiveIntensity: 0.4 + mmfSeverity * 0.6,
    transparent: true,
    opacity: 0.22 + mmfSeverity * 0.38,
  });
  const fluxRingL = new THREE.Mesh(new THREE.TorusGeometry(1.55, 0.04 + mmfSeverity * 0.06, 10, 32), fluxMat);
  fluxRingL.position.set(-1.95, 0.2, 0);
  const fluxRingR = fluxRingL.clone();
  fluxRingR.position.x = 1.95;
  root.add(fluxRingL, fluxRingR);

  const animate = (t) => {
    fluxMat.emissiveIntensity = 0.35 + mmfSeverity * 0.5 + 0.25 * Math.sin(t * 4.0);
  };
  return { group: root, animate };
}

export function buildExtIrPlanarMagScene(result, inputs) {
  if (result.analysisMode === 'Planar Transformer') {
    return buildPlanarTransformerScene(result, inputs);
  }
  return buildSwissCheeseScene(result, inputs);
}
