// ============================================================================
// EXT-16 3D CAD Studio: UHDI / mSAP / SAP Ultra-Fine Feature Designer
// Full extCtx industrial CAD scene:
//   - Side-by-side Split Comparison on Multi-Layer Build-Up Substrate:
//       LEFT  -> Subtractive Tent-and-Etch (72° Trapezoidal Sidewall, Rough Cu)
//       RIGHT -> Active mSAP / SAP (88-89° Vertical Wall, Electroless Seed Layer,
//                Copper-Filled UV-Laser Blind Microvia & Capture/Target Pads)
//   - Fine-Pitch BGA Escape Ball Row + Inter-Ball Channel Traces (z < 0)
//   - True Solid Half-Section Cutaway (z <= 0) slicing cleanly through BOTH trace
//     profiles, seed film, ABF/Spread-Glass build-up, UV-laser microvia & L2 plane
//   - Fields Mode: Skin-Effect Current Density Rim, Traveling RF Wavefront (elapsed),
//     & CAD Dimension Callouts (W_top/W_bot, T_cu, AR, ΔZ_etch)
// ============================================================================
import * as THREE from 'three';

function createStandaloneCtx() {
  const root = new THREE.Group();
  const animators = [];
  const mats = {
    fr4Mask: new THREE.MeshStandardMaterial({ color: '#1b5c37', roughness: 0.48, metalness: 0.08 }),
    fr4Core: new THREE.MeshStandardMaterial({ color: '#6b7e48', roughness: 0.65, metalness: 0.05 }),
    copper: new THREE.MeshStandardMaterial({ color: '#e2843c', roughness: 0.24, metalness: 0.88 }),
    copperDark: new THREE.MeshStandardMaterial({ color: '#a85a24', roughness: 0.42, metalness: 0.78 }),
    gold: new THREE.MeshStandardMaterial({ color: '#eab949', roughness: 0.22, metalness: 0.92 }),
    solder: new THREE.MeshStandardMaterial({ color: '#d0d7de', roughness: 0.25, metalness: 0.82 }),
    icEpoxy: new THREE.MeshStandardMaterial({ color: '#24272d', roughness: 0.55, metalness: 0.12 }),
  };
  return {
    root,
    mats,
    coreTex: null,
    fr4Tex: null,
    cutaway: false,
    showFields: true,
    addMesh(geo, mat, pos = [0, 0, 0], rot = [0, 0, 0]) {
      const m = new THREE.Mesh(geo, mat);
      m.position.set(pos[0], pos[1], pos[2]);
      m.rotation.set(rot[0], rot[1], rot[2]);
      root.add(m);
      return m;
    },
    addLineSegments(points, colorHex = '#94a3b8', opacity = 0.7) {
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

function makeTrapezoidTraceGeo(wBot, wTop, h, lengthZ, zStart) {
  const sh = new THREE.Shape();
  sh.moveTo(-wBot / 2, 0);
  sh.lineTo(wBot / 2, 0);
  sh.lineTo(wTop / 2, h);
  sh.lineTo(-wTop / 2, h);
  sh.closePath();
  const geo = new THREE.ExtrudeGeometry(sh, { depth: lengthZ, bevelEnabled: false });
  // Extrude goes along +Z from 0..lengthZ; shift to zStart..zStart+lengthZ
  geo.translate(0, 0, zStart);
  return geo;
}

export function buildExtUhdiMsapScene(ctxOrRes, inputsArg, resArg, globalOpts = {}) {
  const isCtx = ctxOrRes && typeof ctxOrRes.addMesh === 'function';
  const ctx = isCtx ? ctxOrRes : createStandaloneCtx();
  const res = isCtx ? resArg || {} : ctxOrRes || {};

  const active = res.active || {};
  const compSub = res.compSub || {};
  const diel = res.dielectric || {};
  const node = res.processNode || {};

  const boardW = 7.6;
  const fullD = 4.6;
  const zBack = -fullD / 2;
  const zFront = ctx.cutaway ? 0.0 : fullD / 2;
  const slabD = zFront - zBack;
  const zMid = 0.5 * (zBack + zFront);

  // Visually scaled heights so micro-features read crisply in 3D CAD studio
  const coreH = 0.42;
  const l2PlaneH = 0.065;
  const dielH = Math.max(0.28, Math.min(0.68, ((res.dielectricThickUm || 35) / 45) * 0.44));
  const cuH = Math.max(0.14, Math.min(0.32, ((res.copperThickUm || 15) / 18) * 0.22));

  const yCoreMid = -coreH / 2 - l2PlaneH - dielH;
  const yL2Mid = -l2PlaneH / 2 - dielH;
  const yDielTop = 0.0;
  const yDielMid = -dielH / 2;

  const isGlassless = diel.id === 'abf_gx92' || diel.id === 'rcc_lowloss';
  const abfColor = isGlassless ? '#1e4e5f' : diel.isSpreadGlass ? '#2e6a4f' : '#5f6f3b';

  const coreMat = new THREE.MeshStandardMaterial({
    color: '#3c4a35',
    roughness: 0.72,
    metalness: 0.05,
    map: ctx.coreTex || null,
  });
  const buildupMat = new THREE.MeshStandardMaterial({
    color: abfColor,
    roughness: 0.36,
    metalness: 0.06,
    transparent: true,
    opacity: 0.78,
  });
  const seedMat = new THREE.MeshStandardMaterial({
    color: '#67e8f9',
    roughness: 0.25,
    metalness: 0.85,
  });
  const subCuMat = new THREE.MeshStandardMaterial({
    color: '#b86830',
    roughness: 0.45,
    metalness: 0.78,
  });
  const msapCuMat = new THREE.MeshStandardMaterial({
    color: '#f09446',
    roughness: 0.18,
    metalness: 0.92,
  });

  // 1. Base Rigid Core Layer
  const coreMesh = ctx.addMesh(
    new THREE.BoxGeometry(boardW, coreH, slabD),
    coreMat,
    [0, yCoreMid, zMid]
  );
  coreMesh.userData.probe = {
    label: 'HDI Core Substrate (L2–L3 Support)',
    value: `Process: ${node.shortLabel || 'mSAP'} · IPC ${res.ipcClass || 'Class 3'}`,
  };

  // 2. Internal L2 Copper Reference Plane (with target pad for UV-laser microvia)
  const l2Mesh = ctx.addMesh(
    new THREE.BoxGeometry(boardW - 0.08, l2PlaneH, slabD - 0.06),
    ctx.mats.copperDark,
    [0, yL2Mid, zMid]
  );
  l2Mesh.userData.probe = {
    label: 'L2 Solid Reference / Target Plane',
    value: `Continuous return path under ${res.traceWidthUm || 25}/${res.traceSpaceUm || 25} µm differential lines`,
  };

  // 3. Build-Up Dielectric Layer (ABF / RCC / Spread-Glass 1037/1067/1078)
  const dielMesh = ctx.addMesh(
    new THREE.BoxGeometry(boardW, dielH, slabD),
    buildupMat,
    [0, yDielMid, zMid]
  );
  dielMesh.userData.probe = {
    label: `Build-Up Dielectric: ${diel.label || '1037 Spread Glass'}`,
    value: `h = ${res.dielectricThickUm || 35} µm · Dk ${diel.dk || 3.65} · Df ${diel.df || 0.0045} · ${diel.glassType || 'Spread Glass'}`,
  };

  // Subtle embedded spread-glass warp strands inside build-up when glass-reinforced
  if (!isGlassless) {
    const yarnMat = new THREE.MeshStandardMaterial({
      color: diel.isSpreadGlass ? '#a7f3d0' : '#fde68a',
      roughness: 0.45,
      metalness: 0.05,
      transparent: true,
      opacity: 0.36,
    });
    const yarnR = diel.isSpreadGlass ? 0.022 : 0.038;
    const yarnStep = diel.isSpreadGlass ? 0.62 : 0.92;
    for (let zx = zBack + 0.35; zx <= zFront - 0.15; zx += yarnStep) {
      ctx.addMesh(
        new THREE.CylinderGeometry(yarnR, yarnR, boardW - 0.2, 8),
        yarnMat,
        [0, yDielMid, zx],
        [0, 0, Math.PI / 2]
      );
    }
  }

  // 4. Center Comparison Divider Line on Top Surface (x = 0)
  ctx.addLineSegments(
    [
      new THREE.Vector3(0, yDielTop + 0.015, zBack + 0.08),
      new THREE.Vector3(0, yDielTop + 0.015, zFront - 0.04),
    ],
    '#53d1cc',
    0.75
  );

  // Normalized visual trace widths
  const baseScale = 0.48 / Math.max(12, res.traceWidthUm || 25);
  const subWBot = Math.max(0.28, Math.min(0.74, (compSub.wBotUm || 25) * baseScale * 1.15));
  const subWTop = Math.max(0.14, subWBot * ((compSub.wTopUm || 16) / Math.max(1, compSub.wBotUm || 25)));
  const msapWBot = Math.max(0.26, Math.min(0.70, (active.wBotUm || 23) * baseScale * 1.15));
  const msapWTop = Math.max(0.22, msapWBot * ((active.wTopUm || 22) / Math.max(1, active.wBotUm || 23)));
  const pairGapSub = Math.max(0.28, Math.min(0.68, ((res.traceSpaceUm || 25) * baseScale) * 1.15));
  const pairGapMsap = Math.max(0.22, Math.min(0.58, ((res.traceSpaceUm || 25) * baseScale) * 0.95));

  const traceLenZ = Math.max(0.6, slabD - 0.45);
  const traceZStart = zBack + 0.42;

  // 5. LEFT HALF (x ≈ -1.85): SUBTRACTIVE TENT-AND-ETCH TRAPEZOIDAL DIFF PAIR
  const leftCenter = -1.85;
  const subOffsets = [-(subWBot + pairGapSub) * 0.5, (subWBot + pairGapSub) * 0.5];
  const subProbe = {
    label: `Subtractive Baseline (72° Trapezoid · Rq 1.1 µm)`,
    value: `W_bot ${Number(compSub.wBotUm || 25).toFixed(1)} → W_top ${Number(compSub.wTopUm || 16).toFixed(1)} µm · Z0 ${Number(compSub.z0Ohm || 55).toFixed(1)} Ω · ${Number(compSub.alphaTotalDbPerIn || 0.8).toFixed(2)} dB/in`,
  };

  for (const dx of subOffsets) {
    const tGeo = makeTrapezoidTraceGeo(subWBot, subWTop, cuH, traceLenZ, traceZStart);
    const m = ctx.addMesh(tGeo, subCuMat, [leftCenter + dx, yDielTop, 0]);
    m.userData.probe = subProbe;
  }

  // 6. RIGHT HALF (x ≈ +1.55): ACTIVE mSAP / SAP VERTICAL-WALL DIFF PAIR + SEED LAYER
  const rightCenter = 1.45;
  const msapOffsets = [-(msapWBot + pairGapMsap) * 0.5, (msapWBot + pairGapMsap) * 0.5];
  const msapProbe = {
    label: `${node.shortLabel || 'mSAP'} Vertical-Wall Trace (${active.sidewallDeg || 88}° · Rq ${node.defaultRqUm || 0.28} µm)`,
    value: `W_bot ${Number(active.wBotUm || 23).toFixed(1)} → W_top ${Number(active.wTopUm || 22).toFixed(1)} µm · Z0 ${Number(active.z0Ohm || 50).toFixed(1)} Ω · R_DC ${Number(active.rDcOhmPerIn || 1.2).toFixed(2)} Ω/in`,
  };
  const seedH = node.seedLayerUm > 0 ? 0.024 : 0;

  for (const dx of msapOffsets) {
    if (seedH > 0) {
      const sMesh = ctx.addMesh(
        new THREE.BoxGeometry(msapWBot + 0.015, seedH, traceLenZ),
        seedMat,
        [rightCenter + dx, yDielTop + seedH / 2, traceZStart + traceLenZ / 2]
      );
      sMesh.userData.probe = {
        label: `Electroless / Sputtered Cu Seed Layer (${node.seedLayerUm} µm)`,
        value: `Removed between traces by differential flash etch (~${node.flashEtchLossPerSideUm} µm/side)`,
      };
    }
    const tGeo = makeTrapezoidTraceGeo(msapWBot, msapWTop, cuH, traceLenZ, traceZStart);
    const m = ctx.addMesh(tGeo, msapCuMat, [rightCenter + dx, yDielTop + seedH, 0]);
    m.userData.probe = msapProbe;
  }

  // 7. UV-LASER COPPER-FILLED BLIND MICROVIA (Hero Cutaway Feature at x = +2.85, z = 0!)
  const viaX = 2.88;
  const viaZ = 0.0; // Sits directly on the cutaway plane so Cutaway slices it cleanly in half!
  const uViaRTop = Math.max(0.14, Math.min(0.28, ((res.microviaDrillUm || 50) / 50) * 0.20));
  const uViaRBot = uViaRTop * 0.78; // Authentic UV-laser 12° taper!
  const capPadR = Math.max(uViaRTop + 0.08, Math.min(0.42, uViaRTop * ((res.capturePadUm || 110) / Math.max(1, res.microviaDrillUm || 50))));

  const thetaStart = ctx.cutaway ? Math.PI / 2 : 0;
  const thetaLen = ctx.cutaway ? Math.PI : Math.PI * 2;

  const viaProbe = {
    label: `UV-Laser Copper-Filled Blind Microvia (AR ${Number(res.microviaAR || 0.7).toFixed(2)}:1)`,
    value: `Drill ${res.microviaDrillUm || 50} µm · Capture Pad ${res.capturePadUm || 110} µm (Ring ${Number(res.captureAnnularRingUm || 30).toFixed(0)} µm)`,
  };

  // Solid tapered copper-filled barrel (z <= 0 in cutaway!)
  const viaBarrel = ctx.addMesh(
    new THREE.CylinderGeometry(uViaRTop, uViaRBot, dielH + 0.04, 28, 1, false, thetaStart, thetaLen),
    msapCuMat,
    [viaX, yDielMid, viaZ]
  );
  viaBarrel.userData.probe = viaProbe;

  // Flat cutaway face cap on barrel if cutaway ON (so solid Cu cross-section reads like an actual microsection!)
  if (ctx.cutaway) {
    const faceSh = new THREE.Shape();
    faceSh.moveTo(-uViaRBot, -dielH / 2 - 0.02);
    faceSh.lineTo(uViaRBot, -dielH / 2 - 0.02);
    faceSh.lineTo(uViaRTop, dielH / 2 + 0.02);
    faceSh.lineTo(-uViaRTop, dielH / 2 + 0.02);
    faceSh.closePath();
    const faceGeo = new THREE.ShapeGeometry(faceSh);
    const faceMesh = ctx.addMesh(
      faceGeo,
      new THREE.MeshStandardMaterial({ color: '#f6ad55', roughness: 0.22, metalness: 0.88, side: THREE.DoubleSide }),
      [viaX, yDielMid, 0.004]
    );
    faceMesh.userData.probe = viaProbe;
  }

  // Top Capture Pad & Bottom L2 Target Pad
  const capPad = ctx.addMesh(
    new THREE.CylinderGeometry(capPadR, capPadR, 0.045, 28, 1, false, thetaStart, thetaLen),
    ctx.mats.gold,
    [viaX, yDielTop + 0.022, viaZ]
  );
  capPad.userData.probe = viaProbe;

  const tgtPad = ctx.addMesh(
    new THREE.CylinderGeometry(capPadR * 1.05, capPadR * 1.05, 0.045, 28, 1, false, thetaStart, thetaLen),
    ctx.mats.copper,
    [viaX, -dielH + 0.012, viaZ]
  );
  tgtPad.userData.probe = viaProbe;

  // 8. FINE-PITCH BGA ESCAPE SOLDER BALL ROW ALONG BACK EDGE (z ≈ -1.65)
  const bgaZ = zBack + 0.56;
  const ballPitch = Math.max(0.72, Math.min(1.18, (res.bgaPitchMm || 0.40) * 2.35));
  const ballR = Math.max(0.18, Math.min(0.32, (res.bgaPadMm || 0.21) * 1.12));
  const padR = ballR * 1.08;
  const bgaProbe = {
    label: `${Number(res.bgaPitchMm || 0.40).toFixed(2)} mm Fine-Pitch BGA Escape Array`,
    value: `Channel ${Number(res.channelGapMm || 0.19).toFixed(3)} mm · ${active.tracksPerChannel ?? 2} trk/ch · ${active.escapeSignalLayers ?? 4} Escape Signal Layers`,
  };

  for (let i = -2; i <= 2; i++) {
    const bx = i * ballPitch;
    if (Math.abs(bx) > boardW * 0.43) continue;
    const pMesh = ctx.addMesh(
      new THREE.CylinderGeometry(padR, padR, 0.032, 20),
      ctx.mats.gold,
      [bx, yDielTop + 0.016, bgaZ]
    );
    pMesh.userData.probe = bgaProbe;
    const bMesh = ctx.addMesh(
      new THREE.SphereGeometry(ballR, 20, 14),
      ctx.mats.solder,
      [bx, yDielTop + 0.032 + ballR * 0.82, bgaZ]
    );
    bMesh.userData.probe = bgaProbe;
  }

  // 9. FIELDS MODE: Skin-Effect Current Density Rim + Animated Traveling RF Wavefront + CAD Dimensions
  if (ctx.showFields) {
    const skinMsapMat = new THREE.MeshBasicMaterial({
      color: '#38bdf8',
      transparent: true,
      opacity: 0.34,
      side: THREE.DoubleSide,
    });
    const skinSubMat = new THREE.MeshBasicMaterial({
      color: '#f59e0b',
      transparent: true,
      opacity: 0.34,
      side: THREE.DoubleSide,
    });

    const pulseMeshes = [];
    for (const dx of msapOffsets) {
      const skinShell = ctx.addMesh(
        new THREE.BoxGeometry(msapWBot + 0.045, cuH + 0.04, traceLenZ * 0.98),
        skinMsapMat,
        [rightCenter + dx, yDielTop + seedH + cuH / 2, traceZStart + traceLenZ / 2]
      );
      skinShell.userData.probe = {
        label: `Skin-Depth Current Envelope @ ${res.freqGHz || 16} GHz`,
        value: `δ = ${Number(active.skinDepthUm || 0.52).toFixed(2)} µm · K_rough = ${Number(active.kRough || 1.15).toFixed(2)}× (${node.shortLabel || 'mSAP'})`,
      };
      const pulse = ctx.addMesh(
        new THREE.BoxGeometry(msapWBot + 0.07, cuH + 0.06, 0.24),
        new THREE.MeshBasicMaterial({ color: '#53d1cc', transparent: true, opacity: 0.72 }),
        [rightCenter + dx, yDielTop + seedH + cuH / 2, traceZStart + 0.3]
      );
      pulseMeshes.push({ mesh: pulse, phase: dx > 0 ? 0.5 : 0.0 });
    }

    for (const dx of subOffsets) {
      ctx.addMesh(
        new THREE.BoxGeometry(subWBot + 0.05, cuH + 0.04, traceLenZ * 0.98),
        skinSubMat,
        [leftCenter + dx, yDielTop + cuH / 2, traceZStart + traceLenZ / 2]
      );
      const pulse = ctx.addMesh(
        new THREE.BoxGeometry(subWBot + 0.07, cuH + 0.06, 0.24),
        new THREE.MeshBasicMaterial({ color: '#f59e0b', transparent: true, opacity: 0.65 }),
        [leftCenter + dx, yDielTop + cuH / 2, traceZStart + 0.3]
      );
      pulseMeshes.push({ mesh: pulse, phase: dx > 0 ? 0.5 : 0.0 });
    }

    // CAD Dimensions
    ctx.addCadDimension(
      new THREE.Vector3(leftCenter - subWBot / 2 - pairGapSub / 2 - subWBot / 2, yDielTop + cuH + 0.32, zFront - 0.12),
      new THREE.Vector3(leftCenter + subWBot / 2 + pairGapSub / 2 + subWBot / 2, yDielTop + cuH + 0.32, zFront - 0.12),
      `Sub 72° · Z0=${Number(compSub.z0Ohm || 55).toFixed(1)}Ω`,
      '#f59e0b'
    );
    ctx.addCadDimension(
      new THREE.Vector3(rightCenter - msapWBot / 2 - pairGapMsap / 2 - msapWBot / 2, yDielTop + cuH + 0.32, zFront - 0.12),
      new THREE.Vector3(rightCenter + msapWBot / 2 + pairGapMsap / 2 + msapWBot / 2, yDielTop + cuH + 0.32, zFront - 0.12),
      `${node.shortLabel || 'mSAP'} ${active.sidewallDeg || 88}° · Z0=${Number(active.z0Ohm || 50).toFixed(1)}Ω`,
      '#53d1cc'
    );
    ctx.addCadDimension(
      new THREE.Vector3(viaX + capPadR + 0.25, -dielH, viaZ),
      new THREE.Vector3(viaX + capPadR + 0.25, yDielTop, viaZ),
      `µVia AR ${Number(res.microviaAR || 0.7).toFixed(2)}:1`,
      '#eab949'
    );

    ctx.addAnimator((elapsed) => {
      const span = Math.max(0.4, traceLenZ - 0.3);
      for (const p of pulseMeshes) {
        const u = ((elapsed * 0.42 + p.phase) % 1 + 1) % 1;
        p.mesh.position.z = traceZStart + 0.15 + u * span;
      }
    });
  }

  const cam = {
    pos: ctx.cutaway ? [0.6, 2.35, 6.2] : [3.2, 3.6, 6.2],
    target: [0.15, -0.08, ctx.cutaway ? -0.85 : -0.15],
  };

  if (!isCtx) {
    return {
      group: ctx.root,
      cameraPos: cam.pos,
      cameraTarget: cam.target,
      animate: (elapsed, dt) => {
        for (const fn of ctx._animators) fn(elapsed, dt);
      },
    };
  }
  return cam;
}
