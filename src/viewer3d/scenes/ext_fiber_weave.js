// ============================================================================
// 3D CAD/EM Scene: EXT-7 Fiber Weave Effect (FWE) & Intra-Pair Skew
// - Translucent epoxy resin laminate slab over solid copper GND reference plane
// - 3D woven orthogonal E-glass / Spread-Glass warp & weft fiber yarn bundles
//   whose pitch, bundle width, and spread flatness match the selected IPC-4412 style
// - Differential copper traces (D+ & D-) rotated by interactive routeAngleDeg
// - Animated dual wavefront pulses visibly separating in phase as skew grows!
// ============================================================================
import * as THREE from 'three';

export function buildExtFiberWeaveScene(ctx, inputs, res) {
  const boardL = 7.4;
  const boardW = 5.4;
  const gndH = 0.08;
  const dielH = 0.42;
  const gndY = -dielH / 2 - gndH / 2;
  const topY = dielH / 2;

  // 1. Bottom Copper Reference Plane (GND)
  const gnd = ctx.addMesh(
    new THREE.BoxGeometry(boardL, gndH, boardW),
    ctx.mats.copper,
    [0, gndY, 0]
  );
  gnd.userData.probe = {
    label: 'Reference Ground Plane (L2 GND)',
    value: `Uniform return path beneath ${res.glassStyle} dielectric`,
  };

  // 2. Translucent Epoxy Resin Matrix Slab (allows inspecting internal 3D woven glass bundles!)
  const resinMat = new THREE.MeshPhysicalMaterial({
    color: res.isSpreadGlass ? '#1e463b' : '#244e39',
    roughness: 0.25,
    metalness: 0.0,
    transparent: true,
    opacity: ctx.cutaway ? 0.36 : 0.56,
    transmission: 0.22,
    depthWrite: false,
  });
  const resinSlab = ctx.addMesh(
    new THREE.BoxGeometry(boardL, dielH, boardW),
    resinMat,
    [0, 0, 0],
    [0, 0, 0],
    false
  );
  resinSlab.userData.probe = {
    label: `Epoxy Resin Matrix (${res.glassFamily})`,
    value: `Dk_resin ≈ ${res.dkLow.toFixed(2)} · ΔDk = ${res.deltaDkEffective.toFixed(3)} · ${res.plyCount}-Ply`,
  };

  // 3. 3D Woven Orthogonal Glass Fiber Bundles (Warp along X, Weft along Z)
  const pitchScale = 0.036;
  const pitchVis = Math.max(0.42, Math.min(1.15, (res.yarnPitchMils || 18) * pitchScale));
  const bundleW = res.isSpreadGlass ? pitchVis * 0.72 : pitchVis * 0.40;
  const bundleH = res.isSpreadGlass ? 0.055 : 0.11;

  const glassMat = new THREE.MeshPhysicalMaterial({
    color: res.glassStyle === 'NE-1078' ? '#bae6fd' : '#e2e8f0',
    roughness: 0.28,
    metalness: 0.05,
    emissive: res.glassStyle === 'NE-1078' ? '#0284c7' : '#334155',
    emissiveIntensity: 0.16,
    transparent: true,
    opacity: 0.86,
  });

  const plyOffsets = res.plyCount === 2 ? [-0.085, 0.085] : [0];
  const bundleProbe = {
    label: `IPC-4412 Glass Style ${res.glassStyle} (${res.glassFamily})`,
    value: `Pitch ${res.yarnPitchMils.toFixed(1)} mil (${res.yarnPitchMm.toFixed(2)} mm) · Dk_high=${res.dkHigh.toFixed(2)}`,
  };

  for (let pIdx = 0; pIdx < plyOffsets.length; pIdx++) {
    const yBase = plyOffsets[pIdx];
    const phaseShift = pIdx === 1 ? pitchVis * 0.5 : 0;

    // Warp bundles along X (spaced along Z)
    const nWarp = Math.floor((boardW - 0.5) / pitchVis);
    for (let i = -Math.floor(nWarp / 2); i <= Math.floor(nWarp / 2); i++) {
      const zPos = i * pitchVis + phaseShift * 0.5;
      if (Math.abs(zPos) > boardW * 0.46) continue;
      const m = ctx.addMesh(
        new THREE.BoxGeometry(boardL - 0.18, bundleH, bundleW),
        glassMat,
        [0, yBase - bundleH * 0.3, zPos],
        [0, 0, 0],
        false
      );
      m.userData.probe = bundleProbe;
    }

    // Weft bundles along Z (spaced along X)
    const nWeft = Math.floor((boardL - 0.5) / pitchVis);
    for (let j = -Math.floor(nWeft / 2); j <= Math.floor(nWeft / 2); j++) {
      const xPos = j * pitchVis + phaseShift * 0.5;
      if (Math.abs(xPos) > boardL * 0.46) continue;
      const m = ctx.addMesh(
        new THREE.BoxGeometry(bundleW, bundleH, boardW - 0.18),
        glassMat,
        [xPos, yBase + bundleH * 0.3, 0],
        [0, 0, 0],
        false
      );
      m.userData.probe = bundleProbe;
    }
  }

  // 4. Rotated Differential Pair Copper Traces (D+ and D-) on Top Surface
  const angleRad = ((res.angleDeg || 0) * Math.PI) / 180;
  const traceWVis = Math.max(0.11, Math.min(0.32, (inputs.traceWidthMils || 4.5) * 0.032));
  const gapVis = Math.max(0.10, Math.min(0.45, (inputs.pairSpacingMils || 5.5) * 0.032));
  const traceH = 0.065;
  const pairOffsetZ = (traceWVis + gapVis) * 0.5;
  const traceLenVis = Math.min(boardL - 0.5, (boardL - 0.6) / Math.max(0.75, Math.cos(angleRad)));

  const traceGroup = new THREE.Group();
  traceGroup.position.set(0, topY + traceH / 2 + 0.01, 0);
  traceGroup.rotation.y = -angleRad;
  ctx.root.add(traceGroup);

  const dpMesh = new THREE.Mesh(new THREE.BoxGeometry(traceLenVis, traceH, traceWVis), ctx.mats.copper);
  dpMesh.position.set(0, 0, -pairOffsetZ);
  dpMesh.castShadow = true;
  dpMesh.userData.probe = {
    label: `Differential Trace D+ (Angle ${res.angleDeg.toFixed(1)}°)`,
    value: `Pair Pitch ${res.pairPitchMils.toFixed(1)} mil · Skew ${res.effectiveSkewPerInPs.toFixed(2)} ps/in`,
  };
  traceGroup.add(dpMesh);

  const dmMesh = new THREE.Mesh(new THREE.BoxGeometry(traceLenVis, traceH, traceWVis), ctx.mats.gold);
  dmMesh.position.set(0, 0, pairOffsetZ);
  dmMesh.castShadow = true;
  dmMesh.userData.probe = {
    label: `Differential Trace D- (Worst Total Skew ${res.totalSkewWorstPs.toFixed(2)} ps)`,
    value: `Budget ≤ ${res.maxSkewPs} ps (${res.protocolLabel}) · DSE ${res.dseProbPct.toFixed(1)}%`,
  };
  traceGroup.add(dmMesh);

  // 5. Animated Dual Wavefront Pulses Visualizing Live Intra-Pair Phase Skew!
  if (ctx.showFields) {
    const pulseColorPos = '#53d1cc';
    const pulseColorNeg =
      res.status === 'critical' ? '#f43f5e' : res.status === 'warn' ? '#f59e0b' : '#34d399';

    const pPlus = new THREE.Mesh(
      new THREE.BoxGeometry(0.28, 0.16, traceWVis * 1.45),
      new THREE.MeshBasicMaterial({ color: pulseColorPos, transparent: true, opacity: 0.92 })
    );
    const pMinus = new THREE.Mesh(
      new THREE.BoxGeometry(0.28, 0.16, traceWVis * 1.45),
      new THREE.MeshBasicMaterial({ color: pulseColorNeg, transparent: true, opacity: 0.92 })
    );
    pPlus.position.set(-traceLenVis * 0.45, 0.12, -pairOffsetZ);
    pMinus.position.set(-traceLenVis * 0.45, 0.12, pairOffsetZ);
    traceGroup.add(pPlus);
    traceGroup.add(pMinus);

    // Skew visual lag proportional to totalSkewWorstPs / uiPs (capped cleanly inside trace length)
    const skewFrac = Math.min(0.32, (res.totalSkewWorstPs || 0) / Math.max(8, res.uiPs || 31.25) * 0.65);

    // Connector line highlighting live phase offset delta between D+ and D-
    const skewBar = new THREE.Mesh(
      new THREE.BoxGeometry(0.05, 0.04, pairOffsetZ * 2),
      new THREE.MeshBasicMaterial({ color: pulseColorNeg, transparent: true, opacity: 0.78 })
    );
    traceGroup.add(skewBar);

    ctx.addAnimator((t) => {
      const u = (t * 0.34) % 1;
      const xStart = -traceLenVis * 0.46;
      const xSpan = traceLenVis * 0.92;
      const xPlus = xStart + u * xSpan;
      // D- propagates slower by skewFrac along the length
      const xMinus = xStart + Math.max(0, u * (1 - skewFrac)) * xSpan;
      pPlus.position.x = xPlus;
      pMinus.position.x = xMinus;
      skewBar.position.set((xPlus + xMinus) * 0.5, 0.12, 0);
      skewBar.scale.x = Math.max(1, Math.abs(xPlus - xMinus) / 0.05);
    });
  }

  return { pos: [5.4, 4.4, 5.8], target: [0, 0.1, 0] };
}
