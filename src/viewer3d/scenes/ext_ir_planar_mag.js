// ============================================================================
// 3D Scene: EXT-11 Power Plane DC IR Drop ("Swiss-Cheese") & Planar Transformer
// ============================================================================
import * as THREE from 'three';

function currentDensityColor(jAMm2) {
  if (jAMm2 >= 55) return 0xff3b5c;
  if (jAMm2 >= 30) return 0xf59e0b;
  if (jAMm2 >= 15) return 0x38bdf8;
  return 0x22c55e;
}

function buildSwissCheeseScene(result, inputs) {
  const root = new THREE.Group();
  const planes = Math.min(4, Math.max(1, result.parallelPlanes || 2));
  const pitch = Math.max(0.4, result.bgaPitchMm || 0.8);
  const apRatio = Math.min(0.94, Math.max(0.22, (result.antipadDiamMm || 0.55) / pitch));

  const gridN = 5;
  const cellSpan = 1.65;
  const planeSpan = gridN * cellSpan + 1.4;
  const holeRadius = (cellSpan * apRatio) * 0.46;

  // Build perforated copper sheet using THREE.Shape with circular anti-pad holes!
  const shape = new THREE.Shape();
  const hw = planeSpan * 0.5;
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
      holeCenters.push([cx, cz]);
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
  extrudeGeo.rotateX(-Math.PI * 0.5);

  const webCol = currentDensityColor(result.webCurrentDensityAMm2);
  const planeMat = new THREE.MeshStandardMaterial({
    color: result.webMerged ? 0xff4455 : 0xd9843b,
    emissive: webCol,
    emissiveIntensity: Math.min(0.55, (result.webCurrentDensityAMm2 || 10) / 90),
    roughness: 0.3,
    metalness: 0.78,
  });

  // Dielectric substrate beneath planes
  const sub = new THREE.Mesh(
    new THREE.BoxGeometry(planeSpan + 0.6, planes * 0.75 + 0.5, planeSpan + 0.6),
    new THREE.MeshStandardMaterial({
      color: 0x163829,
      transparent: true,
      opacity: 0.28,
      roughness: 0.7,
    })
  );
  sub.position.y = (planes - 1) * 0.35;
  root.add(sub);

  for (let p = 0; p < planes; p++) {
    const sheet = new THREE.Mesh(extrudeGeo, planeMat);
    sheet.position.y = p * 0.72;
    root.add(sheet);
  }

  // Plated Power Via Barrels + BGA Solder Balls sitting on top
  const viaH = planes * 0.72 + 0.45;
  const viaGeo = new THREE.CylinderGeometry(0.15, 0.15, viaH, 12);
  const ballGeo = new THREE.SphereGeometry(0.26, 14, 10);
  const ballMat = new THREE.MeshStandardMaterial({ color: 0xd8e2ec, roughness: 0.2, metalness: 0.92 });

  holeCenters.forEach(([cx, cz], idx) => {
    // Alternate signal anti-pad vias (inside hole, isolated) vs high-current power vias (bright gold)
    const isPowerVia = idx % 2 === 0;
    const vMat = new THREE.MeshStandardMaterial({
      color: isPowerVia ? 0xfbbf24 : 0x64748b,
      emissive: isPowerVia && result.peakViaCurrentA > 2.0 ? 0xd97706 : 0x000000,
      emissiveIntensity: 0.45,
      roughness: 0.25,
      metalness: 0.88,
    });
    const via = new THREE.Mesh(viaGeo, vMat);
    via.position.set(cx, (planes - 1) * 0.36 + 0.05, cz);
    root.add(via);

    const ball = new THREE.Mesh(ballGeo, ballMat);
    ball.position.set(cx, planes * 0.72 + 0.42, cz);
    root.add(ball);
  });

  // Glowing current-crowding flow bars across the plane
  const flowMat = new THREE.MeshStandardMaterial({
    color: webCol,
    emissive: webCol,
    emissiveIntensity: 0.65,
    transparent: true,
    opacity: 0.6,
  });
  const flowBars = [];
  for (let i = -2; i <= 2; i++) {
    const bar = new THREE.Mesh(new THREE.BoxGeometry(planeSpan * 0.9, 0.06, 0.12), flowMat);
    bar.position.set(0, planes * 0.72 + 0.04, i * cellSpan * 0.95);
    root.add(bar);
    flowBars.push(bar);
  }

  const animate = (t) => {
    flowMat.emissiveIntensity = 0.45 + 0.3 * Math.sin(t * 3.5);
    flowBars.forEach((b, k) => {
      b.position.x = Math.sin(t * 2.0 + k * 0.4) * 0.25;
    });
  };
  return { group: root, animate };
}

function buildPlanarTransformerScene(result) {
  const root = new THREE.Group();

  // Ferrite E-Core (Upper & Lower Planar Halves with Center Post + Outer Legs)
  const ferriteMat = new THREE.MeshStandardMaterial({
    color: 0x262c36,
    roughness: 0.42,
    metalness: 0.38,
  });
  const coreW = 8.4;
  const coreD = 5.4;
  const plateH = 0.65;

  const botPlate = new THREE.Mesh(new THREE.BoxGeometry(coreW, plateH, coreD), ferriteMat);
  botPlate.position.y = -1.65;
  root.add(botPlate);

  const topPlate = new THREE.Mesh(new THREE.BoxGeometry(coreW, plateH, coreD), ferriteMat);
  topPlate.position.y = 2.05;
  root.add(topPlate);

  // Center magnetic post + outer side legs
  const legH = 3.05;
  const centerPost = new THREE.Mesh(new THREE.CylinderGeometry(1.15, 1.15, legH, 24), ferriteMat);
  centerPost.position.y = 0.2;
  root.add(centerPost);

  const sideLegL = new THREE.Mesh(new THREE.BoxGeometry(0.95, legH, coreD), ferriteMat);
  sideLegL.position.set(-coreW * 0.5 + 0.48, 0.2, 0);
  root.add(sideLegL);
  const sideLegR = sideLegL.clone();
  sideLegR.position.x = coreW * 0.5 - 0.48;
  root.add(sideLegR);

  // Build Interleaved Planar Winding Stack around the center post!
  // Determine P / S sequence matching selected interleaveMode
  const nLayers = Math.min(4, Math.max(1, result.layersPerWinding || 4));
  const seq = [];
  if (result.interleaveMode === 'full') {
    for (let i = 0; i < nLayers; i++) {
      seq.push('P', 'S');
    }
  } else if (result.interleaveMode === 'half') {
    const half = Math.max(1, Math.ceil(nLayers / 2));
    for (let i = 0; i < half; i++) seq.push('P');
    for (let i = 0; i < half; i++) seq.push('S');
    for (let i = half; i < nLayers; i++) seq.push('P');
    for (let i = half; i < nLayers; i++) seq.push('S');
  } else {
    for (let i = 0; i < nLayers; i++) seq.push('P');
    for (let i = 0; i < nLayers; i++) seq.push('S');
  }

  const primMat = new THREE.MeshStandardMaterial({
    color: 0xe67e22,
    emissive: 0x9a3412,
    emissiveIntensity: 0.28,
    roughness: 0.25,
    metalness: 0.85,
  });
  const secMat = new THREE.MeshStandardMaterial({
    color: 0x38bdf8,
    emissive: 0x0369a1,
    emissiveIntensity: 0.32,
    roughness: 0.25,
    metalness: 0.85,
  });

  // Concentric planar spiral rings per winding layer
  const totalL = seq.length;
  const zPitch = Math.min(0.32, 2.35 / Math.max(1, totalL));
  const startY = -((totalL - 1) * zPitch) * 0.5 + 0.2;
  const turnsVis = Math.min(4, Math.max(1, result.turnsPerLayer || 2));

  seq.forEach((kind, idx) => {
    const y = startY + idx * zPitch;
    const mat = kind === 'P' ? primMat : secMat;
    for (let t = 0; t < turnsVis; t++) {
      const rMid = 1.48 + (t / Math.max(1, turnsVis)) * 1.42;
      const ring = new THREE.Mesh(new THREE.TorusGeometry(rMid, 0.085, 10, 36), mat);
      ring.rotation.x = Math.PI * 0.5;
      ring.position.y = y;
      root.add(ring);
    }
  });

  // Translucent FR-4 Planar PCB Carrier Frame
  const pcbCarrier = new THREE.Mesh(
    new THREE.BoxGeometry(coreW * 0.76, totalL * zPitch + 0.22, coreD * 1.32),
    new THREE.MeshStandardMaterial({
      color: 0x166534,
      transparent: true,
      opacity: 0.22,
      roughness: 0.7,
    })
  );
  pcbCarrier.position.y = 0.2;
  root.add(pcbCarrier);

  // Glowing Magnetic Flux Loops inside the E-Core window
  const fluxMat = new THREE.MeshStandardMaterial({
    color: 0xa78bfa,
    emissive: 0x7c3aed,
    emissiveIntensity: 0.75,
    transparent: true,
    opacity: 0.55,
  });
  const fluxRingL = new THREE.Mesh(new THREE.TorusGeometry(1.55, 0.06, 8, 32), fluxMat);
  fluxRingL.position.set(-1.95, 0.2, 0);
  const fluxRingR = fluxRingL.clone();
  fluxRingR.position.x = 1.95;
  root.add(fluxRingL, fluxRingR);

  const animate = (t) => {
    fluxMat.emissiveIntensity = 0.55 + 0.35 * Math.sin(t * 4.0);
  };
  return { group: root, animate };
}

export function buildExtIrPlanarMagScene(result, inputs) {
  if (result.analysisMode === 'Planar Transformer') {
    return buildPlanarTransformerScene(result, inputs);
  }
  return buildSwissCheeseScene(result, inputs);
}
