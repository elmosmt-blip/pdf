// ============================================================================
// 3D Scene: EXT-10 EMI / EMC Slot Antenna, Return-Path Split & Shield Can
// Visual grammar: Ansys SIwave Near-Field E-Heatmap + Animated Signal/Return
// Current Pulses + Multi-Aperture Shield Can w/ Expanding EM Wavefront Lobes.
// ============================================================================
import * as THREE from 'three';

function createNearFieldTexture(highSeverity) {
  if (typeof document === 'undefined') return null;
  const canvas = document.createElement('canvas');
  canvas.width = 128;
  canvas.height = 128;
  const ctx = canvas.getContext('2d');
  if (!ctx) return null;
  const grad = ctx.createRadialGradient(64, 64, 4, 64, 64, 62);
  if (highSeverity) {
    grad.addColorStop(0.0, 'rgba(255, 55, 75, 0.92)');
    grad.addColorStop(0.32, 'rgba(255, 145, 0, 0.68)');
    grad.addColorStop(0.65, 'rgba(250, 204, 21, 0.28)');
    grad.addColorStop(1.0, 'rgba(15, 23, 42, 0.0)');
  } else {
    grad.addColorStop(0.0, 'rgba(52, 211, 153, 0.72)');
    grad.addColorStop(0.42, 'rgba(56, 189, 248, 0.38)');
    grad.addColorStop(1.0, 'rgba(15, 23, 42, 0.0)');
  }
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 128, 128);
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function buildExtEmiSlotShieldScene(result, inputs) {
  const root = new THREE.Group();
  root.name = 'ext-emi-slot-shield';

  const hasCap = Boolean(inputs.hasStitchCap);

  // 1. Dark Emerald FR-4 PCB Substrate
  const boardW = 14.4;
  const boardH = 0.85;
  const boardD = 8.6;
  const board = new THREE.Mesh(
    new THREE.BoxGeometry(boardW, boardH, boardD),
    new THREE.MeshStandardMaterial({ color: 0x153a2a, roughness: 0.7, metalness: 0.08 })
  );
  board.position.y = -boardH * 0.5;
  root.add(board);

  // ==========================================================================
  // LEFT ZONE: Split Ground Plane + SIwave Near-Field Hotspot + Animated Loops
  // ==========================================================================
  const copperMat = new THREE.MeshStandardMaterial({
    color: 0xd98643,
    roughness: 0.28,
    metalness: 0.84,
  });
  const slotW = Math.min(1.05, Math.max(0.28, (Number(inputs.slotWidthMm) || 1.0) * 0.26));
  const slotLen = Math.min(5.6, Math.max(2.0, (Number(inputs.slotLengthMm) || 25) * 0.14));

  const leftPlane = new THREE.Mesh(new THREE.BoxGeometry(2.85, 0.08, 6.9), copperMat);
  leftPlane.position.set(-4.95, 0.04, 0);
  root.add(leftPlane);

  const rightPlane = new THREE.Mesh(new THREE.BoxGeometry(2.85, 0.08, 6.9), copperMat);
  rightPlane.position.set(-4.95 + 2.85 + slotW, 0.04, 0);
  root.add(rightPlane);

  const slotCenterX = -4.95 + 1.425 + slotW * 0.5;
  const slotEndZ = slotLen * 0.5 - 0.1;

  // Copper bridge closing the bottom end of the finite slot
  const bottomBridge = new THREE.Mesh(
    new THREE.BoxGeometry(slotW + 0.16, 0.08, Math.max(0.9, 3.45 - slotEndZ)),
    copperMat
  );
  bottomBridge.position.set(slotCenterX, 0.04, (slotEndZ + 3.45) * 0.5);
  root.add(bottomBridge);

  // Glowing Slot Antenna Dielectric Cavity
  const slotGlowMat = new THREE.MeshStandardMaterial({
    color: hasCap ? 0xf59e0b : 0xff3b5c,
    emissive: hasCap ? 0xb45309 : 0xe11d48,
    emissiveIntensity: hasCap ? 0.35 : 0.8,
    transparent: true,
    opacity: hasCap ? 0.45 : 0.78,
  });
  const slotGlow = new THREE.Mesh(new THREE.BoxGeometry(slotW * 0.88, 0.06, slotLen), slotGlowMat);
  slotGlow.position.set(slotCenterX, 0.04, -0.35);
  root.add(slotGlow);

  // SIwave Near-Field E-Field Heatmap Overlay hovering over the crossing hotspot!
  const nfTex = createNearFieldTexture(!hasCap && result.radiationSurgeEffectiveDb > 6);
  const nfPlane = new THREE.Mesh(
    new THREE.PlaneGeometry(hasCap ? 2.4 : 4.2, hasCap ? 2.8 : 4.8),
    new THREE.MeshBasicMaterial({
      map: nfTex,
      color: nfTex ? 0xffffff : hasCap ? 0x34d399 : 0xff4d6d,
      transparent: true,
      opacity: hasCap ? 0.42 : 0.82,
      depthWrite: false,
      side: THREE.DoubleSide,
    })
  );
  nfPlane.rotation.x = -Math.PI * 0.5;
  nfPlane.position.set(slotCenterX, 0.56, -0.25);
  root.add(nfPlane);

  // High-Speed Signal Trace (Cyan) crossing above the split
  const traceY = 0.38;
  const traceZ = -0.95;
  const trace = new THREE.Mesh(
    new THREE.BoxGeometry(6.1, 0.1, 0.26),
    new THREE.MeshStandardMaterial({
      color: 0x53d1cc,
      emissive: 0x0e7490,
      emissiveIntensity: 0.45,
      roughness: 0.22,
      metalness: 0.78,
    })
  );
  trace.position.set(slotCenterX, traceY, traceZ);
  root.add(trace);

  // Forced Return-Current Detour Loop Tube around slot end
  const detourPts = [
    new THREE.Vector3(slotCenterX + 2.75, 0.14, traceZ),
    new THREE.Vector3(slotCenterX + slotW * 0.62, 0.14, traceZ),
    new THREE.Vector3(slotCenterX + slotW * 0.62, 0.14, slotEndZ + 0.18),
    new THREE.Vector3(slotCenterX - slotW * 0.62, 0.14, slotEndZ + 0.18),
    new THREE.Vector3(slotCenterX - slotW * 0.62, 0.14, traceZ),
    new THREE.Vector3(slotCenterX - 2.75, 0.14, traceZ),
  ];
  const detourCurve = new THREE.CatmullRomCurve3(detourPts, false, 'catmullrom', 0.06);
  const detourTube = new THREE.Mesh(
    new THREE.TubeGeometry(detourCurve, 56, hasCap ? 0.045 : 0.075, 8, false),
    new THREE.MeshStandardMaterial({
      color: hasCap ? 0xfb923c : 0xff4d6d,
      emissive: hasCap ? 0xc2410c : 0xdc2626,
      emissiveIntensity: hasCap ? 0.35 : 0.85,
      transparent: true,
      opacity: hasCap ? 0.48 : 0.95,
    })
  );
  root.add(detourTube);

  // Animated Signal & Return Current Pulse Spheres
  const sigPulses = [];
  const retPulses = [];
  const sigPulseGeo = new THREE.SphereGeometry(0.11, 10, 10);
  const sigPulseMat = new THREE.MeshBasicMaterial({ color: 0x7dd3fc });
  const retPulseMat = new THREE.MeshBasicMaterial({ color: hasCap ? 0xfdba74 : 0xff5a7a });

  for (let i = 0; i < 4; i++) {
    const sp = new THREE.Mesh(sigPulseGeo, sigPulseMat);
    root.add(sp);
    sigPulses.push(sp);

    const rp = new THREE.Mesh(sigPulseGeo, retPulseMat);
    root.add(rp);
    retPulses.push(rp);
  }

  // Optional 0402 SMD Stitching Capacitor + Fast Green HF Bypass Pulse
  let capPulse = null;
  if (hasCap) {
    const capZ = traceZ + 0.68;
    const capGroup = new THREE.Group();
    const capBody = new THREE.Mesh(
      new THREE.BoxGeometry(slotW + 0.52, 0.26, 0.34),
      new THREE.MeshStandardMaterial({ color: 0xb08052, roughness: 0.4, metalness: 0.2 })
    );
    const termMat = new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.18, metalness: 0.92 });
    const tL = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.28, 0.36), termMat);
    tL.position.x = -(slotW + 0.44) * 0.5;
    const tR = tL.clone();
    tR.position.x = (slotW + 0.44) * 0.5;
    capGroup.add(capBody, tL, tR);
    capGroup.position.set(slotCenterX, 0.2, capZ);
    root.add(capGroup);

    // Green bypass path tube through the stitching cap
    const shuntTube = new THREE.Mesh(
      new THREE.CylinderGeometry(0.055, 0.055, slotW + 1.4, 8),
      new THREE.MeshStandardMaterial({ color: 0x4ade80, emissive: 0x16a34a, emissiveIntensity: 0.7 })
    );
    shuntTube.rotation.z = Math.PI * 0.5;
    shuntTube.position.set(slotCenterX, 0.15, capZ);
    root.add(shuntTube);

    capPulse = new THREE.Mesh(new THREE.SphereGeometry(0.11, 10, 10), new THREE.MeshBasicMaterial({ color: 0x86efac }));
    capPulse.position.set(slotCenterX, 0.18, capZ);
    root.add(capPulse);
  }

  // ==========================================================================
  // RIGHT ZONE: Metallic EMI Shield Can + Real Aperture Array + EM Wavefronts
  // ==========================================================================
  const canX = 3.35;
  const canW = 5.4;
  const canH = 2.05;
  const canD = 5.8;
  const wallT = 0.16;

  const canColor =
    inputs.shieldMaterial === 'copper'
      ? 0xd48448
      : inputs.shieldMaterial === 'aluminum'
      ? 0xcbd5e1
      : inputs.shieldMaterial === 'tin-steel'
      ? 0x94a3b8
      : 0xc2cddb;
  const canMat = new THREE.MeshStandardMaterial({ color: canColor, roughness: 0.24, metalness: 0.88 });

  // Solder Foot Ring on PCB + Shield Lid, Back, Left, Right Walls
  const footRing = new THREE.Mesh(
    new THREE.BoxGeometry(canW + 0.36, 0.07, canD + 0.36),
    new THREE.MeshStandardMaterial({ color: 0xe6b85c, roughness: 0.25, metalness: 0.9 })
  );
  footRing.position.set(canX, 0.035, 0);
  root.add(footRing);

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

  // Front Wall with real single or multi-aperture cutout(s) using THREE.Shape holes!
  const frontShape = new THREE.Shape();
  frontShape.moveTo(-canW * 0.5, 0);
  frontShape.lineTo(canW * 0.5, 0);
  frontShape.lineTo(canW * 0.5, canH);
  frontShape.lineTo(-canW * 0.5, canH);
  frontShape.closePath();

  const visCount = Math.min(5, Math.max(1, Math.round(Number(inputs.apertureCount) || 1)));
  const isCirc = inputs.apertureShape === 'Circular Vent Hole';
  const apW = Math.min((canW * 0.72) / visCount, Math.max(0.32, (Number(inputs.apertureMaxDimMm) || 10) * 0.14));
  const apH = isCirc ? apW : Math.min(0.45, Math.max(0.24, apW * 0.25));
  const pitchX = visCount > 1 ? Math.min(canW * 0.76 / visCount, apW + 0.35) : 0;

  for (let k = 0; k < visCount; k++) {
    const ox = (k - (visCount - 1) * 0.5) * pitchX;
    const oy = canH * 0.5;
    const h = new THREE.Path();
    if (isCirc) {
      h.absarc(ox, oy, Math.min(0.46, apW * 0.45), 0, Math.PI * 2, true);
    } else {
      const hw = apW * 0.48;
      const hh = apH * 0.5;
      h.moveTo(ox - hw, oy - hh);
      h.lineTo(ox - hw, oy + hh);
      h.lineTo(ox + hw, oy + hh);
      h.lineTo(ox + hw, oy - hh);
      h.closePath();
    }
    frontShape.holes.push(h);
  }
  const frontGeo = new THREE.ExtrudeGeometry(frontShape, { depth: wallT, bevelEnabled: false, curveSegments: 16 });
  const frontWall = new THREE.Mesh(frontGeo, canMat);
  frontWall.position.set(canX, 0, canD * 0.5 - wallT * 0.5);
  root.add(frontWall);

  // Full 4-Sided Perimeter GND Stitching Via Fence (λ/20)
  const viaMat = new THREE.MeshStandardMaterial({ color: 0xf4c552, roughness: 0.24, metalness: 0.9 });
  const viaGeo = new THREE.CylinderGeometry(0.11, 0.11, boardH + 0.14, 10);
  const perimN = 7;
  for (let i = 0; i < perimN; i++) {
    const f = -0.5 + i / (perimN - 1);
    const vF = new THREE.Mesh(viaGeo, viaMat);
    vF.position.set(canX + f * (canW + 0.52), -boardH * 0.5, canD * 0.5 + 0.32);
    const vB = vF.clone();
    vB.position.z = -canD * 0.5 - 0.32;
    root.add(vF, vB);
    if (i > 0 && i < perimN - 1) {
      const vL = new THREE.Mesh(viaGeo, viaMat);
      vL.position.set(canX - canW * 0.5 - 0.32, -boardH * 0.5, f * (canD + 0.52));
      const vR = vL.clone();
      vR.position.x = canX + canW * 0.5 + 0.32;
      root.add(vL, vR);
    }
  }

  // 3D Aperture EM Radiation Lobe + Expanding Wavefront Rings (scales inversely with SE!)
  const leakScale = Math.max(0.45, Math.min(2.3, (44 - result.effectiveSeDb) / 16));
  const lobeColor = result.effectiveSeDb < 12 ? 0xff3b5c : result.effectiveSeDb < 22 ? 0xf59e0b : 0x53d1cc;

  const lobe = new THREE.Mesh(
    new THREE.SphereGeometry(0.78, 22, 16),
    new THREE.MeshStandardMaterial({
      color: lobeColor,
      emissive: lobeColor,
      emissiveIntensity: 0.55,
      transparent: true,
      opacity: 0.28,
      side: THREE.DoubleSide,
    })
  );
  lobe.scale.set(0.85 * leakScale, 0.55 * leakScale, 1.45 * leakScale);
  lobe.position.set(canX, canH * 0.5, canD * 0.5 + 0.62 * leakScale);
  root.add(lobe);

  // 3 Concentric Expanding EM Wavefront Arcs radiating out of the aperture
  const waveRings = [];
  for (let w = 0; w < 3; w++) {
    const ring = new THREE.Mesh(
      new THREE.TorusGeometry(0.55 + w * 0.36, 0.032, 8, 28, Math.PI),
      new THREE.MeshBasicMaterial({
        color: lobeColor,
        transparent: true,
        opacity: 0.55 - w * 0.14,
      })
    );
    ring.rotation.x = Math.PI * 0.5;
    ring.position.set(canX, canH * 0.5, canD * 0.5 + 0.15);
    root.add(ring);
    waveRings.push(ring);
  }

  const animate = (t) => {
    const pulse = 1 + 0.07 * Math.sin(t * 3.2);
    lobe.scale.set(0.85 * leakScale * pulse, 0.55 * leakScale * pulse, 1.45 * leakScale * pulse);
    slotGlowMat.emissiveIntensity = (hasCap ? 0.3 : 0.65) + 0.22 * Math.sin(t * 4.2);

    // Animate expanding EM wavefronts
    waveRings.forEach((ring, idx) => {
      const phase = ((t * 0.75 + idx / 3) % 1);
      const s = 0.5 + phase * (1.2 + leakScale * 0.6);
      ring.scale.set(s, s, s);
      ring.position.z = canD * 0.5 + 0.18 + phase * 1.65 * leakScale;
      ring.material.opacity = (1 - phase) * 0.65;
    });

    // Animate signal trace pulses (left -> right) & return detour pulses (right -> around slot -> left)
    sigPulses.forEach((sp, i) => {
      const u = ((t * 0.55 + i / sigPulses.length) % 1);
      sp.position.set(slotCenterX - 2.8 + u * 5.6, traceY + 0.07, traceZ);
    });
    retPulses.forEach((rp, i) => {
      const u = ((t * 0.42 + i / retPulses.length) % 1);
      const pt = detourCurve.getPointAt(u);
      rp.position.copy(pt);
    });
    if (capPulse) {
      const u = ((t * 1.1) % 1);
      capPulse.position.x = slotCenterX + (0.5 - u) * (slotW + 1.2);
    }
  };

  return { group: root, animate };
}
