// ============================================================================
// 3D Scene: EXT-10 EMI / EMC Slot Antenna, Return-Path Split & Shield Can
// ============================================================================
import * as THREE from 'three';

function createBoardSubstrate(w, h, d) {
  const geo = new THREE.BoxGeometry(w, h, d);
  const mat = new THREE.MeshStandardMaterial({
    color: 0x163829,
    roughness: 0.72,
    metalness: 0.08,
  });
  return new THREE.Mesh(geo, mat);
}

export function buildExtEmiSlotShieldScene(result, inputs) {
  const root = new THREE.Group();
  root.name = 'ext-emi-slot-shield';

  // 1. FR-4 PCB Substrate
  const boardW = 14.0;
  const boardH = 0.85;
  const boardD = 8.4;
  const board = createBoardSubstrate(boardW, boardH, boardD);
  board.position.y = -boardH * 0.5;
  root.add(board);

  // ==========================================================================
  // LEFT ZONE: Split Ground Plane + Crossing Trace + Return-Current Detour Loop
  // ==========================================================================
  const copperMat = new THREE.MeshStandardMaterial({
    color: 0xd98643,
    roughness: 0.3,
    metalness: 0.82,
  });
  const slotW = Math.min(1.1, Math.max(0.25, (Number(inputs.slotWidthMm) || 1.0) * 0.25));
  const slotLen = Math.min(5.6, Math.max(1.8, (Number(inputs.slotLengthMm) || 25) * 0.14));

  // Left and Right plane halves around the slot
  const leftPlane = new THREE.Mesh(new THREE.BoxGeometry(2.8, 0.07, 6.8), copperMat);
  leftPlane.position.set(-4.9, 0.04, 0);
  root.add(leftPlane);

  const rightPlane = new THREE.Mesh(new THREE.BoxGeometry(2.8, 0.07, 6.8), copperMat);
  rightPlane.position.set(-4.9 + 2.8 + slotW, 0.04, 0);
  root.add(rightPlane);

  // Solid copper bridge at the bottom end of the slot (so slot has finite length)
  const slotBridgeZ = slotLen * 0.5 + 0.45;
  const bottomBridge = new THREE.Mesh(
    new THREE.BoxGeometry(slotW + 0.12, 0.07, Math.max(0.8, 3.4 - slotLen * 0.5)),
    copperMat
  );
  bottomBridge.position.set(-4.9 + 1.4 + slotW * 0.5, 0.04, slotBridgeZ + 0.35);
  root.add(bottomBridge);

  // Glowing Slot Antenna Aperture marker
  const slotCenterX = -4.9 + 1.4 + slotW * 0.5;
  const slotGlowMat = new THREE.MeshStandardMaterial({
    color: result.radiationSurgeEffectiveDb > 12 ? 0xff4d6d : 0xf59e0b,
    emissive: result.radiationSurgeEffectiveDb > 12 ? 0xd9264a : 0xb45309,
    emissiveIntensity: 0.65,
    transparent: true,
    opacity: 0.72,
  });
  const slotGlow = new THREE.Mesh(new THREE.BoxGeometry(slotW * 0.85, 0.05, slotLen), slotGlowMat);
  slotGlow.position.set(slotCenterX, 0.035, -0.35);
  root.add(slotGlow);

  // High-Speed Signal Trace crossing straight over the split
  const traceMat = new THREE.MeshStandardMaterial({
    color: 0x38bdf8,
    emissive: 0x0369a1,
    emissiveIntensity: 0.4,
    roughness: 0.25,
    metalness: 0.75,
  });
  const trace = new THREE.Mesh(new THREE.BoxGeometry(6.0, 0.09, 0.24), traceMat);
  trace.position.set(slotCenterX, 0.38, -0.8);
  root.add(trace);

  // Return-current detour tube forced around the slot end!
  const detourPoints = [
    new THREE.Vector3(slotCenterX - 2.6, 0.13, -0.8),
    new THREE.Vector3(slotCenterX - slotW * 0.55, 0.13, -0.8),
    new THREE.Vector3(slotCenterX - slotW * 0.55, 0.13, slotLen * 0.5 - 0.1),
    new THREE.Vector3(slotCenterX + slotW * 0.55, 0.13, slotLen * 0.5 - 0.1),
    new THREE.Vector3(slotCenterX + slotW * 0.55, 0.13, -0.8),
    new THREE.Vector3(slotCenterX + 2.6, 0.13, -0.8),
  ];
  const detourCurve = new THREE.CatmullRomCurve3(detourPoints, false, 'catmullrom', 0.08);
  const detourMat = new THREE.MeshStandardMaterial({
    color: inputs.hasStitchCap ? 0x34d399 : 0xff5a5f,
    emissive: inputs.hasStitchCap ? 0x059669 : 0xdc2626,
    emissiveIntensity: inputs.hasStitchCap ? 0.35 : 0.75,
    transparent: true,
    opacity: inputs.hasStitchCap ? 0.5 : 0.92,
  });
  const detourTube = new THREE.Mesh(new THREE.TubeGeometry(detourCurve, 44, 0.065, 8, false), detourMat);
  root.add(detourTube);

  // Optional 0402 SMD Stitching Capacitor bridging the split right beside the trace
  if (inputs.hasStitchCap) {
    const capGroup = new THREE.Group();
    const capBody = new THREE.Mesh(
      new THREE.BoxGeometry(slotW + 0.5, 0.24, 0.32),
      new THREE.MeshStandardMaterial({ color: 0xb08052, roughness: 0.45, metalness: 0.2 })
    );
    const termMat = new THREE.MeshStandardMaterial({ color: 0xdbe4ee, roughness: 0.2, metalness: 0.9 });
    const tL = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.26, 0.34), termMat);
    tL.position.x = -(slotW + 0.42) * 0.5;
    const tR = tL.clone();
    tR.position.x = (slotW + 0.42) * 0.5;
    capGroup.add(capBody, tL, tR);
    capGroup.position.set(slotCenterX, 0.2, -0.15);
    root.add(capGroup);
  }

  // ==========================================================================
  // RIGHT ZONE: Metallic EMI Shield Can + Apertures + Fence Vias + Leakage Lobe
  // ==========================================================================
  const canX = 3.2;
  const canW = 5.4;
  const canH = 1.95;
  const canD = 5.8;
  const wallT = 0.16;

  const canColor =
    inputs.shieldMaterial === 'copper'
      ? 0xd48448
      : inputs.shieldMaterial === 'aluminum'
      ? 0xcbd5e1
      : inputs.shieldMaterial === 'tin-steel'
      ? 0x94a3b8
      : 0xbec8d6; // nickel-silver
  const canMat = new THREE.MeshStandardMaterial({
    color: canColor,
    roughness: 0.26,
    metalness: 0.88,
  });

  // Top lid, back, left, right walls (front wall split around aperture(s)!)
  const lid = new THREE.Mesh(new THREE.BoxGeometry(canW, wallT, canD), canMat);
  lid.position.set(canX, canH, 0);
  root.add(lid);

  const backWall = new THREE.Mesh(new THREE.BoxGeometry(canW, canH, wallT), canMat);
  backWall.position.set(canX, canH * 0.5, -canD * 0.5);
  root.add(backWall);

  const leftWall = new THREE.Mesh(new THREE.BoxGeometry(wallT, canH, canD), canMat);
  leftWall.position.set(canX - canW * 0.5, canH * 0.5, 0);
  root.add(leftWall);

  const rightWall = new THREE.Mesh(new THREE.BoxGeometry(wallT, canH, canD), canMat);
  rightWall.position.set(canX + canW * 0.5, canH * 0.5, 0);
  root.add(rightWall);

  // Front wall with realistic aperture cutout
  const apW = Math.min(canW * 0.72, Math.max(0.45, (Number(inputs.apertureMaxDimMm) || 12) * 0.16));
  const apH = inputs.apertureShape === 'Circular Vent Hole' ? Math.min(1.1, apW * 0.75) : 0.34;
  const frontTop = new THREE.Mesh(new THREE.BoxGeometry(canW, (canH - apH) * 0.5, wallT), canMat);
  frontTop.position.set(canX, canH - (canH - apH) * 0.25, canD * 0.5);
  root.add(frontTop);
  const frontBot = new THREE.Mesh(new THREE.BoxGeometry(canW, (canH - apH) * 0.5, wallT), canMat);
  frontBot.position.set(canX, (canH - apH) * 0.25, canD * 0.5);
  root.add(frontBot);

  const sideSegW = Math.max(0.25, (canW - apW) * 0.5);
  const frontL = new THREE.Mesh(new THREE.BoxGeometry(sideSegW, apH, wallT), canMat);
  frontL.position.set(canX - (apW + sideSegW) * 0.5, canH * 0.5, canD * 0.5);
  root.add(frontL);
  const frontR = new THREE.Mesh(new THREE.BoxGeometry(sideSegW, apH, wallT), canMat);
  frontR.position.set(canX + (apW + sideSegW) * 0.5, canH * 0.5, canD * 0.5);
  root.add(frontR);

  // Perimeter GND stitching vias around shield base
  const viaMat = new THREE.MeshStandardMaterial({ color: 0xf0c254, roughness: 0.25, metalness: 0.9 });
  const viaGeo = new THREE.CylinderGeometry(0.11, 0.11, boardH + 0.1, 10);
  const perimCount = 7;
  for (let i = 0; i < perimCount; i++) {
    const frac = -0.5 + i / (perimCount - 1);
    const vF = new THREE.Mesh(viaGeo, viaMat);
    vF.position.set(canX + frac * (canW + 0.45), -boardH * 0.5, canD * 0.5 + 0.28);
    root.add(vF);
    const vB = vF.clone();
    vB.position.z = -canD * 0.5 - 0.28;
    root.add(vB);
  }

  // Translucent EM Leakage Lobe radiating through the aperture (scales inversely with effective SE!)
  const leakScale = Math.max(0.35, Math.min(2.2, (42 - result.effectiveSeDb) / 18));
  const lobeColor = result.effectiveSeDb < 12 ? 0xff3b5c : result.effectiveSeDb < 22 ? 0xf59e0b : 0x38bdf8;
  const lobeMat = new THREE.MeshStandardMaterial({
    color: lobeColor,
    emissive: lobeColor,
    emissiveIntensity: 0.45,
    transparent: true,
    opacity: 0.28,
    side: THREE.DoubleSide,
  });
  const lobe = new THREE.Mesh(new THREE.SphereGeometry(0.85, 20, 14), lobeMat);
  lobe.scale.set(0.75 * leakScale, 0.55 * leakScale, 1.35 * leakScale);
  lobe.position.set(canX, canH * 0.5, canD * 0.5 + 0.55 * leakScale);
  root.add(lobe);

  // Subtle animation callback
  const animate = (t) => {
    const pulse = 1 + 0.08 * Math.sin(t * 3.0);
    lobe.scale.set(0.75 * leakScale * pulse, 0.55 * leakScale * pulse, 1.35 * leakScale * pulse);
    slotGlowMat.emissiveIntensity = 0.5 + 0.25 * Math.sin(t * 4.0);
  };

  return { group: root, animate };
}
