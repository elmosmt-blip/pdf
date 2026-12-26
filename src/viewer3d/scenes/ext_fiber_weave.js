// ============================================================================
// 3D CAD/EM Scene: EXT-7 Fiber Weave Effect (FWE) & Intra-Pair Skew
// Visual grammar: Signal Integrity Journal (Eric Bogatin) / Ansys HFSS / Isola
// - True sinusoidal over-under woven fiberglass yarn bundles (elliptical
//   flattened TubeGeometry ribbons — crowned cords w/ open resin windows for
//   106/1080/7628 vs wide flat spread-glass ribbons for 1078/3313/NE-1078!)
// - Local Dk(x,z) Resin-vs-Glass Permittivity Contrast Plane under the traces
// - Rotated D+/D- differential traces with tall glowing Gaussian signal crests
//   & live phase-skew Δt bridge visibly collapsing as you rotate θ = 0°→15°!
// ============================================================================
import * as THREE from 'three';

function createLocalDkTexture(isSpread, glassStyle) {
  if (typeof document === 'undefined') return null;
  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 256;
  const ctx = canvas.getContext('2d');
  if (!ctx) return null;

  // Low-Dk Epoxy Resin Matrix base (deep emerald-teal = FAST propagation)
  ctx.fillStyle = '#0d3b32';
  ctx.fillRect(0, 0, 256, 256);

  const cells = 6;
  const step = 256 / cells;
  const band = isSpread ? step * 0.72 : step * 0.36;

  // High-Dk Glass Warp & Weft bands (bright ice-blue/indigo = SLOW propagation)
  const bandColor =
    glassStyle === 'NE-1078' ? 'rgba(56, 189, 248, 0.32)' : 'rgba(99, 149, 245, 0.42)';
  const knuckleColor =
    glassStyle === 'NE-1078' ? 'rgba(125, 211, 252, 0.48)' : 'rgba(165, 180, 252, 0.72)';

  ctx.fillStyle = bandColor;
  for (let i = 0; i < cells; i++) {
    const c = (i + 0.5) * step;
    ctx.fillRect(0, c - band * 0.5, 256, band);
    ctx.fillRect(c - band * 0.5, 0, band, 256);
  }
  // Glass-over-glass crossover knuckles (peak local Dk ≈ 6.0-6.7!)
  ctx.fillStyle = knuckleColor;
  for (let i = 0; i < cells; i++) {
    for (let j = 0; j < cells; j++) {
      const cx = (i + 0.5) * step;
      const cz = (j + 0.5) * step;
      ctx.beginPath();
      ctx.arc(cx, cz, band * 0.52, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createWovenYarnGeo(length, pitch, amplitude, radius, flattenY, phaseSign, alongZ) {
  const segs = 44;
  const pts = [];
  for (let s = 0; s <= segs; s++) {
    const u = -0.5 + s / segs;
    const coord = u * length;
    const waveY = phaseSign * amplitude * Math.cos((Math.PI * coord) / pitch);
    pts.push(alongZ ? new THREE.Vector3(0, waveY, coord) : new THREE.Vector3(coord, waveY, 0));
  }
  const curve = new THREE.CatmullRomCurve3(pts);
  const geo = new THREE.TubeGeometry(curve, segs, radius, 10, false);
  // Flatten cross-section into an authentic spun fiberglass yarn ribbon!
  geo.scale(alongZ ? 1.55 : 1.0, flattenY, alongZ ? 1.0 : 1.55);
  geo.computeVertexNormals();
  return geo;
}

export function buildExtFiberWeaveScene(ctx, inputs, res) {
  const boardL = 7.6;
  const boardW = 5.6;
  const gndH = 0.09;
  const dielH = 0.48;
  const gndY = -dielH / 2 - gndH / 2;
  const topY = dielH / 2;

  // 1. Solid Copper L2 Reference Ground Plane
  const gnd = ctx.addMesh(
    new THREE.BoxGeometry(boardL, gndH, boardW),
    ctx.mats.copper,
    [0, gndY, 0]
  );
  gnd.userData.probe = {
    label: 'Reference Ground Plane (L2 GND)',
    value: `Uniform return plane beneath ${res.glassStyle} laminate`,
  };

  // 2. Local Dk(x,z) Permittivity Contrast Floor (Resin Windows = Dark Teal, Glass Knuckles = Ice Blue)
  const dkTex = createLocalDkTexture(res.isSpreadGlass, res.glassStyle);
  const dkPlane = ctx.addMesh(
    new THREE.PlaneGeometry(boardL - 0.06, boardW - 0.06),
    new THREE.MeshBasicMaterial({
      map: dkTex,
      color: dkTex ? 0xffffff : 0x164e3e,
      transparent: true,
      opacity: 0.72,
    }),
    [0, -dielH * 0.47, 0],
    [-Math.PI * 0.5, 0, 0],
    false
  );
  dkPlane.userData.probe = {
    label: 'Local Dielectric Constant Map Dk(x,z)',
    value: `Glass Knuckle Dk ≈ ${res.dkHigh.toFixed(2)} (SLOW) vs Resin Window Dk ≈ ${res.dkLow.toFixed(2)} (FAST)`,
  };

  // 3. Translucent Epoxy Resin Matrix Slab
  const resinMat = new THREE.MeshPhysicalMaterial({
    color: res.isSpreadGlass ? '#123e36' : '#144434',
    roughness: 0.22,
    metalness: 0.0,
    transparent: true,
    opacity: ctx.cutaway ? 0.22 : 0.38,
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

  // 4. True Sinusoidal Over-Under Woven Fiberglass Yarn Bundles!
  const pitchVis = Math.max(0.54, Math.min(1.18, (res.yarnPitchMils || 18) * 0.038));
  const yarnRadius = res.isSpreadGlass ? pitchVis * 0.23 : pitchVis * 0.145;
  const yarnFlatten = res.isSpreadGlass ? 0.22 : 0.48;
  const crimpAmp = res.isSpreadGlass ? 0.022 : 0.048;

  const warpMat = new THREE.MeshPhysicalMaterial({
    color: res.glassStyle === 'NE-1078' ? '#bae6fd' : '#eef4fa',
    roughness: 0.32,
    metalness: 0.08,
    emissive: res.glassStyle === 'NE-1078' ? '#0369a1' : '#3b4f70',
    emissiveIntensity: 0.2,
    transparent: true,
    opacity: 0.9,
  });
  const weftMat = new THREE.MeshPhysicalMaterial({
    color: res.glassStyle === 'NE-1078' ? '#93c5fd' : '#d5e1ee',
    roughness: 0.36,
    metalness: 0.06,
    emissive: res.glassStyle === 'NE-1078' ? '#075985' : '#2e415e',
    emissiveIntensity: 0.16,
    transparent: true,
    opacity: 0.88,
  });

  // Pre-build reusable over/under geometries for fast rendering
  const warpGeoEven = createWovenYarnGeo(boardL - 0.18, pitchVis, crimpAmp, yarnRadius, yarnFlatten, 1, false);
  const warpGeoOdd = createWovenYarnGeo(boardL - 0.18, pitchVis, crimpAmp, yarnRadius, yarnFlatten, -1, false);
  const weftGeoEven = createWovenYarnGeo(boardW - 0.18, pitchVis, crimpAmp, yarnRadius, yarnFlatten, -1, true);
  const weftGeoOdd = createWovenYarnGeo(boardW - 0.18, pitchVis, crimpAmp, yarnRadius, yarnFlatten, 1, true);

  const plyOffsets = res.plyCount === 2 ? [-0.095, 0.095] : [0];
  const bundleProbe = {
    label: `IPC-4412 Woven Glass ${res.glassStyle} (${res.glassFamily})`,
    value: `Pitch ${res.yarnPitchMils.toFixed(1)} mil (${res.yarnPitchMm.toFixed(2)} mm) · Dk_glass=${res.dkHigh.toFixed(2)}`,
  };

  for (let pIdx = 0; pIdx < plyOffsets.length; pIdx++) {
    const yBase = plyOffsets[pIdx];
    const phaseShift = pIdx === 1 ? pitchVis * 0.5 : 0;

    const nWarp = Math.floor((boardW - 0.45) / pitchVis);
    for (let i = -Math.floor(nWarp / 2); i <= Math.floor(nWarp / 2); i++) {
      const zPos = i * pitchVis + phaseShift * 0.5;
      if (Math.abs(zPos) > boardW * 0.46) continue;
      const geo = Math.abs(i) % 2 === 0 ? warpGeoEven : warpGeoOdd;
      const m = ctx.addMesh(geo, warpMat, [0, yBase, zPos], [0, 0, 0], false);
      m.userData.probe = bundleProbe;
    }

    const nWeft = Math.floor((boardL - 0.45) / pitchVis);
    for (let j = -Math.floor(nWeft / 2); j <= Math.floor(nWeft / 2); j++) {
      const xPos = j * pitchVis + phaseShift * 0.5;
      if (Math.abs(xPos) > boardL * 0.46) continue;
      const geo = Math.abs(j) % 2 === 0 ? weftGeoEven : weftGeoOdd;
      const m = ctx.addMesh(geo, weftMat, [xPos, yBase, 0], [0, 0, 0], false);
      m.userData.probe = bundleProbe;
    }
  }

  // 5. Rotated Differential Pair Copper Traces (D+ Cyan-Tinted Copper, D- Warm Gold)
  const angleRad = ((res.angleDeg || 0) * Math.PI) / 180;
  const traceWVis = Math.max(0.14, Math.min(0.32, (inputs.traceWidthMils || 4.5) * 0.036));
  const gapVis = Math.max(0.14, Math.min(0.48, (inputs.pairSpacingMils || 5.5) * 0.036));
  const traceH = 0.075;
  const pairOffsetZ = (traceWVis + gapVis) * 0.5;
  const traceLenVis = Math.min(boardL - 0.35, (boardL - 0.5) / Math.max(0.75, Math.cos(angleRad)));

  const traceGroup = new THREE.Group();
  traceGroup.position.set(0, topY + traceH / 2 + 0.015, 0);
  traceGroup.rotation.y = -angleRad;
  ctx.root.add(traceGroup);

  const dpMat = new THREE.MeshStandardMaterial({
    color: 0x53d1cc,
    emissive: 0x0e7490,
    emissiveIntensity: 0.25,
    roughness: 0.22,
    metalness: 0.85,
  });
  const dmMat = new THREE.MeshStandardMaterial({
    color: 0xf59e0b,
    emissive: 0x92400e,
    emissiveIntensity: 0.22,
    roughness: 0.22,
    metalness: 0.88,
  });

  const dpMesh = new THREE.Mesh(new THREE.BoxGeometry(traceLenVis, traceH, traceWVis), dpMat);
  dpMesh.position.set(0, 0, -pairOffsetZ);
  dpMesh.castShadow = true;
  dpMesh.userData.probe = {
    label: `Differential Trace D+ (θ = ${res.angleDeg.toFixed(1)}°)`,
    value: `Pair Pitch ${res.pairPitchMils.toFixed(1)} mil · Skew ${res.effectiveSkewPerInPs.toFixed(2)} ps/in`,
  };
  traceGroup.add(dpMesh);

  const dmMesh = new THREE.Mesh(new THREE.BoxGeometry(traceLenVis, traceH, traceWVis), dmMat);
  dmMesh.position.set(0, 0, pairOffsetZ);
  dmMesh.castShadow = true;
  dmMesh.userData.probe = {
    label: `Differential Trace D- (Worst Skew ${res.totalSkewWorstPs.toFixed(2)} ps)`,
    value: `Budget ≤ ${res.maxSkewPs} ps (${res.protocolLabel}) · DSE ${res.dseProbPct.toFixed(1)}%`,
  };
  traceGroup.add(dmMesh);

  // 6. Live Traveling 3D Gaussian Signal Pulses + Vivid Phase-Skew Δt Bridge!
  if (ctx.showFields) {
    const pulseColorPos = 0x53d1cc;
    const pulseColorNeg =
      res.status === 'critical' ? 0xf43f5e : res.status === 'warn' ? 0xf59e0b : 0x34d399;

    // Sculpted Gaussian pulse crest geometry (clearly visible in 3D from any angle!)
    const crestShape = new THREE.Shape();
    crestShape.moveTo(-0.42, 0);
    for (let k = -10; k <= 10; k++) {
      const px = (k / 10) * 0.42;
      const py = 0.48 * Math.exp(-(px * px) / 0.038);
      crestShape.lineTo(px, py);
    }
    crestShape.lineTo(0.42, 0);
    crestShape.closePath();

    const crestGeo = new THREE.ExtrudeGeometry(crestShape, {
      depth: traceWVis * 1.18,
      bevelEnabled: false,
    });
    crestGeo.translate(0, 0, -traceWVis * 0.59);

    const pPlus = new THREE.Mesh(
      crestGeo,
      new THREE.MeshStandardMaterial({
        color: pulseColorPos,
        emissive: pulseColorPos,
        emissiveIntensity: 0.75,
        transparent: true,
        opacity: 0.88,
      })
    );
    const pMinus = new THREE.Mesh(
      crestGeo,
      new THREE.MeshStandardMaterial({
        color: pulseColorNeg,
        emissive: pulseColorNeg,
        emissiveIntensity: 0.75,
        transparent: true,
        opacity: 0.88,
      })
    );
    pPlus.position.set(0, traceH * 0.5, -pairOffsetZ);
    pMinus.position.set(0, traceH * 0.5, pairOffsetZ);
    traceGroup.add(pPlus, pMinus);

    // Phase-skew Δt bridge ribbon spanning between the two Gaussian pulse peaks!
    const skewFrac = Math.min(
      0.34,
      ((res.totalSkewWorstPs || 0) / Math.max(8, res.uiPs || 31.25)) * 0.82
    );
    const skewBar = new THREE.Mesh(
      new THREE.BoxGeometry(1.0, 0.045, pairOffsetZ * 2.15),
      new THREE.MeshBasicMaterial({ color: pulseColorNeg, transparent: true, opacity: 0.75 })
    );
    traceGroup.add(skewBar);

    ctx.addAnimator((t) => {
      const u = (t * 0.30) % 1;
      const xStart = -traceLenVis * 0.44;
      const xSpan = traceLenVis * 0.88;
      const xPlus = xStart + u * xSpan;
      const xMinus = xStart + Math.max(0, u * (1 - skewFrac)) * xSpan;
      pPlus.position.x = xPlus;
      pMinus.position.x = xMinus;
      skewBar.position.set((xPlus + xMinus) * 0.5, traceH * 0.5 + 0.44, 0);
      skewBar.scale.x = Math.max(0.06, Math.abs(xPlus - xMinus));
    });
  }

  // 7. Crisp Authoritative CAD Callout Tags (Glass Knuckle vs Resin Pocket vs Skew Δt)
  if (typeof ctx.addCadTag === 'function') {
    ctx.addCadTag(
      [-boardL * 0.32, topY + 0.88, -boardW * 0.36],
      `HIGH-Dk GLASS (${res.dkHigh.toFixed(1)} · SLOW)`,
      '#93c5fd',
      1.85
    );
    ctx.addCadTag(
      [boardL * 0.28, topY + 0.88, boardW * 0.38],
      `LOW-Dk RESIN (${res.dkLow.toFixed(1)} · FAST)`,
      '#6ee7b7',
      1.85
    );
    ctx.addCadTag(
      [0, topY + 1.18, 0],
      `Δt SKEW = ${res.totalSkewWorstPs.toFixed(2)} ps (θ = ${res.angleDeg.toFixed(1)}° · ${res.glassStyle})`,
      res.status === 'critical' ? '#fca5a5' : res.status === 'warn' ? '#fde68a' : '#6ee7b7',
      2.25
    );
  }

  return { pos: [5.4, 4.5, 5.8], target: [0, 0.15, 0] };
}
