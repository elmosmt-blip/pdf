// ============================================================================
// EXT-16 3D CAD Studio: UHDI / mSAP / SAP Ultra-Fine Feature Designer
// Flagship Semiconductor / IC-Substrate CAD Microsection Scene (extCtx):
//   - Compact 4-Layer Build-Up Coupon (L3 Cu -> HDI Core -> L2 Reference Plane
//     -> Translucent ABF / Spread-Glass Build-Up -> L1 Fine-Line Layer + Mask)
//   - Clean Non-Intersecting Architectural Layout:
//       BACK ROW (z = -1.42)       : 4 Fine-Pitch ENIG NSMD Pads + SAC305 BGA Balls
//                                    with wide dedicated inter-ball escape channels
//       LEFT CHANNEL  (x = -1.36)  : Subtractive 72° Trapezoidal Diff Pair (matte Cu)
//                                    threading cleanly BETWEEN BGA Balls #1 & #2
//       CENTER FRONT  (x = 0.00)   : Hero Copper-Filled UV-Laser Blind Microvia
//                                    (12° laser taper, L1 ENIG capture pad, L2 target
//                                    pad, 45° fanout breakout trace to BGA Ball #3)
//       RIGHT CHANNEL (x = +1.36)  : Active mSAP/SAP 88–89° Vertical-Wall Diff Pair
//                                    + visible Cyan Electroless Cu Seed Film
//                                    threading cleanly BETWEEN BGA Balls #3 & #4
//   - True Solid Half-Section Cutaway (z <= 0) slicing cleanly through:
//       Subtractive 72° trapezoid | UV-Laser Microvia barrel | mSAP/SAP 88-89° wall
//   - Fields Mode: Non-occluding skin-depth perimeter rim highlights, curved
//     differential E-field coupling arcs, slim traveling RF wave pulses (elapsed),
//     & crisp readable CAD callout tags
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
    addCurvedFieldLine(points, colorHex = '#38bdf8', opacity = 0.8, radius = 0.016) {
      const curve = new THREE.CatmullRomCurve3(points);
      const mesh = new THREE.Mesh(
        new THREE.TubeGeometry(curve, 18, radius, 6, false),
        new THREE.MeshBasicMaterial({ color: colorHex, transparent: true, opacity })
      );
      root.add(mesh);
      return { mesh, curve };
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
  const geo = new THREE.ExtrudeGeometry(sh, { depth: Math.max(0.05, lengthZ), bevelEnabled: false });
  geo.translate(0, 0, zStart);
  return geo;
}

function makeFlatRoutedTrace(ptsXZ, width, height, yBase) {
  // Build clean connected copper segments between 2D [x, z] waypoints
  const meshes = [];
  for (let i = 0; i < ptsXZ.length - 1; i++) {
    const [x0, z0] = ptsXZ[i];
    const [x1, z1] = ptsXZ[i + 1];
    const dx = x1 - x0;
    const dz = z1 - z0;
    const len = Math.hypot(dx, dz);
    if (len < 1e-4) continue;
    const ang = Math.atan2(dx, dz);
    meshes.push({
      geo: new THREE.BoxGeometry(width, height, len + width * 0.45),
      pos: [(x0 + x1) * 0.5, yBase + height * 0.5, (z0 + z1) * 0.5],
      rot: [0, ang, 0],
    });
  }
  return meshes;
}

export function buildExtUhdiMsapScene(ctxOrRes, inputsArg, resArg, globalOpts = {}) {
  const isCtx = ctxOrRes && typeof ctxOrRes.addMesh === 'function';
  const ctx = isCtx ? ctxOrRes : createStandaloneCtx();
  const res = isCtx ? resArg || {} : ctxOrRes || {};

  const active = res.active || {};
  const compSub = res.compSub || {};
  const diel = res.dielectric || {};
  const node = res.processNode || {};

  // Compact hero coupon proportions so it fills ~70% of the 3D CAD viewport!
  const boardW = 5.4;
  const fullD = 4.2;
  const zBack = -fullD / 2;              // -2.10
  const zFront = ctx.cutaway ? 0.0 : fullD / 2; // 0.00 (cutaway) or +2.10 (full)
  const slabD = zFront - zBack;          // 2.10 (cutaway) or 4.20 (full)
  const zMid = 0.5 * (zBack + zFront);

  // Authentic bold 4-layer HDI / IC-substrate stackup heights (total H ≈ 1.44)
  const l3PlaneH = 0.09;
  const coreH = 0.46;
  const l2PlaneH = 0.11;
  const dielH = Math.max(0.42, Math.min(0.68, ((res.dielectricThickUm || 35) / 35) * 0.52));
  const cuH = Math.max(0.16, Math.min(0.28, ((res.copperThickUm || 15) / 15) * 0.21));
  const seedH = node.seedLayerUm > 0 ? 0.036 : 0;

  const yDielTop = 0.0;
  const yDielMid = -dielH / 2;
  const yL2Mid = -dielH - l2PlaneH / 2;
  const yCoreMid = -dielH - l2PlaneH - coreH / 2;
  const yL3Mid = -dielH - l2PlaneH - coreH - l3PlaneH / 2;

  const isGlassless = diel.id === 'abf_gx92' || diel.id === 'rcc_lowloss';
  const abfColor = isGlassless ? '#25768e' : diel.isSpreadGlass ? '#2f8764' : '#6e8244';

  const coreMat = new THREE.MeshStandardMaterial({
    color: '#4e6042',
    roughness: 0.68,
    metalness: 0.06,
    map: ctx.coreTex || null,
  });
  const buildupMat = new THREE.MeshStandardMaterial({
    color: abfColor,
    roughness: 0.28,
    metalness: 0.08,
    transparent: true,
    opacity: 0.72,
  });
  const maskBorderMat = new THREE.MeshStandardMaterial({
    color: '#134730',
    roughness: 0.50,
    metalness: 0.05,
  });
  const seedMat = new THREE.MeshStandardMaterial({
    color: '#38e8ff',
    emissive: '#0e7490',
    emissiveIntensity: 0.35,
    roughness: 0.20,
    metalness: 0.85,
  });
  const subCuMat = new THREE.MeshStandardMaterial({
    color: '#b8642c',
    roughness: 0.44,
    metalness: 0.78,
  });
  const msapCuMat = new THREE.MeshStandardMaterial({
    color: '#f2994a',
    roughness: 0.16,
    metalness: 0.94,
  });
  const cutCuMat = new THREE.MeshStandardMaterial({
    color: '#f7b267',
    roughness: 0.20,
    metalness: 0.90,
    side: THREE.DoubleSide,
  });

  // --------------------------------------------------------------------------
  // 1. MULTI-LAYER HDI / IC-SUBSTRATE BUILD-UP STACKUP (L3 -> Core -> L2 -> ABF)
  // --------------------------------------------------------------------------
  const l3Mesh = ctx.addMesh(
    new THREE.BoxGeometry(boardW - 0.04, l3PlaneH, slabD - 0.02),
    ctx.mats.copperDark,
    [0, yL3Mid, zMid]
  );
  l3Mesh.userData.probe = {
    label: 'L3 Bottom Ground / Balance Plane',
    value: `Symmetric HDI stackup balance · IPC-6012F ${res.ipcClass || 'Class 3'}`,
  };

  const coreMesh = ctx.addMesh(
    new THREE.BoxGeometry(boardW, coreH, slabD),
    coreMat,
    [0, yCoreMid, zMid]
  );
  coreMesh.userData.probe = {
    label: 'HDI Rigid Core Substrate (L2–L3)',
    value: `Process: ${node.shortLabel || 'mSAP'} · Glassless/Spread build-up carrier`,
  };

  const l2Mesh = ctx.addMesh(
    new THREE.BoxGeometry(boardW - 0.02, l2PlaneH, slabD - 0.01),
    ctx.mats.copperDark,
    [0, yL2Mid, zMid]
  );
  l2Mesh.userData.probe = {
    label: 'L2 Solid Copper Reference & Microvia Target Plane',
    value: `Continuous return path under ${res.traceWidthUm || 25}/${res.traceSpaceUm || 25} µm fine lines`,
  };

  const dielMesh = ctx.addMesh(
    new THREE.BoxGeometry(boardW, dielH, slabD),
    buildupMat,
    [0, yDielMid, zMid]
  );
  dielMesh.userData.probe = {
    label: `Build-Up Dielectric: ${diel.label || '1037 Spread Glass'}`,
    value: `h = ${res.dielectricThickUm || 35} µm · Dk ${diel.dk || 3.65} · Df ${diel.df || 0.0045} · ${diel.glassType || 'Spread Glass'}`,
  };

  // Perimeter LPI Solder Mask Frame Strips (left & right outer rails so traces sit in a recessed inspection bay!)
  const railW = 0.24;
  for (const sx of [-1, 1]) {
    ctx.addMesh(
      new THREE.BoxGeometry(railW, 0.045, slabD),
      maskBorderMat,
      [sx * (boardW / 2 - railW / 2), yDielTop + 0.0225, zMid]
    );
  }

  // Embedded orthogonal Spread-Glass fiber weave inside build-up (when glass-reinforced)
  if (!isGlassless) {
    const yarnMat = new THREE.MeshStandardMaterial({
      color: diel.isSpreadGlass ? '#a7f3d0' : '#fde68a',
      roughness: 0.42,
      metalness: 0.04,
      transparent: true,
      opacity: 0.42,
    });
    const yarnR = diel.isSpreadGlass ? 0.024 : 0.042;
    const yarnStep = diel.isSpreadGlass ? 0.56 : 0.85;
    for (let zx = zBack + 0.32; zx <= zFront - 0.14; zx += yarnStep) {
      ctx.addMesh(
        new THREE.CylinderGeometry(yarnR, yarnR, boardW - 0.16, 8),
        yarnMat,
        [0, yDielMid, zx],
        [0, 0, Math.PI / 2]
      );
    }
    for (let xx = -boardW / 2 + 0.42; xx <= boardW / 2 - 0.42; xx += yarnStep * 1.15) {
      ctx.addMesh(
        new THREE.CylinderGeometry(yarnR * 0.85, yarnR * 0.85, slabD - 0.12, 8),
        yarnMat,
        [xx, yDielMid - yarnR * 1.1, zMid],
        [Math.PI / 2, 0, 0]
      );
    }
  }

  // Subtle center comparison split line along the top surface (x = 0)
  ctx.addLineSegments(
    [
      new THREE.Vector3(0, yDielTop + 0.012, zBack + 0.12),
      new THREE.Vector3(0, yDielTop + 0.012, zFront - 0.02),
    ],
    '#53d1cc',
    0.55
  );

  // --------------------------------------------------------------------------
  // 2. BACK ROW (z = -1.38): 4 FINE-PITCH BGA LANDS + SAC305 SOLDER BALLS
  //    Balls placed at x = -2.04, -0.68, +0.68, +2.04 -> CLEAN 0.84-wide
  //    inter-ball escape channels at x = -1.36 (Left) and x = +1.36 (Right)!
  // --------------------------------------------------------------------------
  const bgaZ = -1.38;
  const ballXs = [-2.04, -0.68, 0.68, 2.04];
  const ballR = Math.max(0.20, Math.min(0.28, ((res.bgaPadMm || 0.21) / 0.21) * 0.24));
  const padR = ballR * 1.14;
  const bgaProbe = {
    label: `${Number(res.bgaPitchMm || 0.40).toFixed(2)} mm Fine-Pitch BGA Escape Array`,
    value: `Gap ${Number(res.channelGapMm || 0.19).toFixed(3)} mm · ${active.tracksPerChannel ?? 2} trk/ch · ${active.escapeSignalLayers ?? 4} Escape Signal Layers`,
  };

  for (const bx of ballXs) {
    // Dark NSMD solder-mask clearance ring around pad
    ctx.addMesh(
      new THREE.RingGeometry(padR * 1.04, padR * 1.32, 24),
      maskBorderMat,
      [bx, yDielTop + 0.008, bgaZ],
      [-Math.PI / 2, 0, 0]
    );
    // ENIG Gold NSMD Land Pad
    const pMesh = ctx.addMesh(
      new THREE.CylinderGeometry(padR, padR, 0.038, 24),
      ctx.mats.gold,
      [bx, yDielTop + 0.019, bgaZ]
    );
    pMesh.userData.probe = bgaProbe;
    // Metallic SAC305 Solder Ball sitting cleanly on pad
    const bMesh = ctx.addMesh(
      new THREE.SphereGeometry(ballR, 24, 16),
      ctx.mats.solder,
      [bx, yDielTop + 0.038 + ballR * 0.78, bgaZ]
    );
    bMesh.userData.probe = bgaProbe;
  }

  // --------------------------------------------------------------------------
  // 3. TRACE DIMENSIONS — STRICTLY INSIDE THE 0.84-WIDE INTER-BALL CHANNELS!
  //    ZERO INTERSECTION WITH ANY BGA SOLDER BALL!
  // --------------------------------------------------------------------------
  const channelClearW = 1.36 - 2 * padR * 1.32; // ~0.64..0.78 clear channel
  const wNom = Math.max(8, Number(res.traceWidthUm) || 25);
  const sNom = Math.max(8, Number(res.traceSpaceUm) || 25);
  const ratioS = Math.max(0.6, Math.min(1.6, sNom / wNom));

  // Keep each pair comfortably inside 75% of the inter-ball gap
  const maxPairSpan = channelClearW * 0.74;
  const baseW = Math.max(0.15, Math.min(0.24, maxPairSpan / (2 + ratioS)));
  const pairGap = Math.max(0.11, Math.min(0.22, baseW * ratioS));

  // Authentic sidewall ratios from actual calculator physics:
  // Subtractive ~72° trapezoid (clearly sloped crown!) vs mSAP/SAP 88–89° vertical wall!
  const subRatio = Math.max(0.42, Math.min(0.76, (compSub.wTopUm || 15) / Math.max(1, compSub.wBotUm || 25)));
  const subWBot = baseW * 1.08;
  const subWTop = subWBot * subRatio;

  const msapRatio = Math.max(0.86, Math.min(0.99, (active.wTopUm || 22) / Math.max(1, active.wBotUm || 23)));
  const msapWBot = baseW * 0.96;
  const msapWTop = msapWBot * msapRatio;

  const traceZStart = zBack + 0.14;
  const traceLenZ = zFront - traceZStart; // Runs cleanly from back edge RIGHT TO zFront cutaway face!

  // --------------------------------------------------------------------------
  // 4. LEFT CHANNEL (x = -1.36): SUBTRACTIVE 72° TRAPEZOIDAL DIFF PAIR
  // --------------------------------------------------------------------------
  const leftX = -1.36;
  const subOffsets = [-(subWBot + pairGap) * 0.5, (subWBot + pairGap) * 0.5];
  const subProbe = {
    label: `Subtractive Tent-and-Etch (72° Trapezoid · Rq 1.1 µm)`,
    value: `W_bot ${Number(compSub.wBotUm || 25).toFixed(1)} → W_top ${Number(compSub.wTopUm || 16).toFixed(1)} µm · Z0 ${Number(compSub.z0Ohm || 55).toFixed(1)} Ω · ${Number(compSub.alphaTotalDbPerIn || 0.8).toFixed(2)} dB/in`,
  };

  for (const dx of subOffsets) {
    const tGeo = makeTrapezoidTraceGeo(subWBot, subWTop, cuH, traceLenZ, traceZStart);
    const m = ctx.addMesh(tGeo, subCuMat, [leftX + dx, yDielTop, 0]);
    m.userData.probe = subProbe;
  }

  // --------------------------------------------------------------------------
  // 5. RIGHT CHANNEL (x = +1.36): ACTIVE mSAP / SAP 88–89° VERTICAL-WALL PAIR
  //    WITH VISIBLE CYAN ELECTROLESS CU SEED LAYER AT BASE!
  // --------------------------------------------------------------------------
  const rightX = 1.36;
  const msapOffsets = [-(msapWBot + pairGap) * 0.5, (msapWBot + pairGap) * 0.5];
  const msapProbe = {
    label: `${node.shortLabel || 'mSAP'} Vertical-Wall Trace (${active.sidewallDeg || 88}° · Rq ${node.defaultRqUm || 0.28} µm)`,
    value: `W_bot ${Number(active.wBotUm || 23).toFixed(1)} → W_top ${Number(active.wTopUm || 22).toFixed(1)} µm · Z0 ${Number(active.z0Ohm || 50).toFixed(1)} Ω · R_DC ${Number(active.rDcOhmPerIn || 1.2).toFixed(2)} Ω/in`,
  };

  for (const dx of msapOffsets) {
    if (seedH > 0) {
      const sMesh = ctx.addMesh(
        new THREE.BoxGeometry(msapWBot + 0.018, seedH, traceLenZ),
        seedMat,
        [rightX + dx, yDielTop + seedH / 2, traceZStart + traceLenZ / 2]
      );
      sMesh.userData.probe = {
        label: `Electroless / Sputtered Cu Seed Film (${node.seedLayerUm} µm)`,
        value: `Flash-etched between traces (~${node.flashEtchLossPerSideUm} µm/side undercut)`,
      };
    }
    const tGeo = makeTrapezoidTraceGeo(msapWBot, msapWTop, cuH, traceLenZ, traceZStart);
    const m = ctx.addMesh(tGeo, msapCuMat, [rightX + dx, yDielTop + seedH, 0]);
    m.userData.probe = msapProbe;
  }

  // --------------------------------------------------------------------------
  // 6. CENTER HERO FEATURE (x = 0.00, z = 0.00):
  //    UV-LASER COPPER-FILLED BLIND MICROVIA + 45° FANOUT TRACE FROM BGA BALL #3!
  //    In Cutaway (z <= 0), this sits DEAD-CENTER on the front SEM slice plane!
  // --------------------------------------------------------------------------
  const viaX = 0.0;
  const viaZ = 0.0;
  const uViaRTop = Math.max(0.16, Math.min(0.26, ((res.microviaDrillUm || 50) / 50) * 0.21));
  const uViaRBot = uViaRTop * 0.76; // Authentic 12° UV-laser ablation taper
  const capPadR = Math.max(
    uViaRTop + 0.09,
    Math.min(0.39, uViaRTop * ((res.capturePadUm || 110) / Math.max(1, res.microviaDrillUm || 50)))
  );

  const thetaStart = ctx.cutaway ? Math.PI / 2 : 0;
  const thetaLen = ctx.cutaway ? Math.PI : Math.PI * 2;

  const viaProbe = {
    label: `UV-Laser Copper-Filled Blind Microvia (AR ${Number(res.microviaAR || 0.7).toFixed(2)}:1)`,
    value: `Drill ${res.microviaDrillUm || 50} µm · Capture Pad ${res.capturePadUm || 110} µm (Ring ${Number(res.captureAnnularRingUm || 30).toFixed(0)} µm)`,
  };

  // Solid tapered copper-filled microvia barrel (z <= 0 in cutaway!)
  const viaBarrel = ctx.addMesh(
    new THREE.CylinderGeometry(uViaRTop, uViaRBot, dielH + 0.03, 32, 1, false, thetaStart, thetaLen),
    msapCuMat,
    [viaX, yDielMid, viaZ]
  );
  viaBarrel.userData.probe = viaProbe;

  // Flat polished cross-section faces on the cutaway plane z = 0 (barrel + capture pad + target pad)
  if (ctx.cutaway) {
    const faceSh = new THREE.Shape();
    faceSh.moveTo(-uViaRBot, -dielH / 2 - 0.015);
    faceSh.lineTo(uViaRBot, -dielH / 2 - 0.015);
    faceSh.lineTo(uViaRTop, dielH / 2 + 0.015);
    faceSh.lineTo(-uViaRTop, dielH / 2 + 0.015);
    faceSh.closePath();
    const faceMesh = ctx.addMesh(new THREE.ShapeGeometry(faceSh), cutCuMat, [viaX, yDielMid, 0.002]);
    faceMesh.userData.probe = viaProbe;

    const capFace = ctx.addMesh(
      new THREE.PlaneGeometry(capPadR * 2, 0.052),
      new THREE.MeshStandardMaterial({ color: '#f0c850', roughness: 0.22, metalness: 0.92, side: THREE.DoubleSide }),
      [viaX, yDielTop + 0.026, 0.002]
    );
    capFace.userData.probe = viaProbe;

    const tgtFace = ctx.addMesh(
      new THREE.PlaneGeometry(capPadR * 2.24, 0.052),
      cutCuMat,
      [viaX, -dielH + 0.015, 0.002]
    );
    tgtFace.userData.probe = viaProbe;
  }

  // L1 ENIG Capture Land Pad & L2 Copper Target Pad
  const capPad = ctx.addMesh(
    new THREE.CylinderGeometry(capPadR, capPadR, 0.052, 32, 1, false, thetaStart, thetaLen),
    ctx.mats.gold,
    [viaX, yDielTop + 0.026, viaZ]
  );
  capPad.userData.probe = viaProbe;

  const tgtPad = ctx.addMesh(
    new THREE.CylinderGeometry(capPadR * 1.12, capPadR * 1.12, 0.052, 32, 1, false, thetaStart, thetaLen),
    ctx.mats.copper,
    [viaX, -dielH + 0.015, viaZ]
  );
  tgtPad.userData.probe = viaProbe;

  // Clean 45° fine-line copper breakout trace connecting BGA Ball #3 (+0.68, -1.38) -> Center Microvia (0, 0)
  // Stays completely inside z <= 0 so it remains pristine in BOTH Full & Cutaway modes!
  const fanoutSegs = makeFlatRoutedTrace(
    [
      [0.68, bgaZ],
      [0.68, -0.72],
      [0.0, -0.04],
    ],
    Math.max(0.08, msapWBot * 0.52),
    cuH * 0.55,
    yDielTop
  );
  for (const seg of fanoutSegs) {
    const fm = ctx.addMesh(seg.geo, msapCuMat, seg.pos, seg.rot);
    fm.userData.probe = {
      label: 'L1 BGA-to-Microvia Dogbone Breakout Trace',
      value: `Connects ${Number(res.bgaPitchMm || 0.40).toFixed(2)} mm BGA pad to L1→L2 UV-laser blind microvia`,
    };
  }

  // --------------------------------------------------------------------------
  // 7. FIELDS MODE: NON-OCCLUDING SKIN-EFFECT RIM + CURVED DIFFERENTIAL E-FIELD
  //    ARCS + SLIM TRAVELING RF WAVE RIBBONS + CRISP CAD LABELS
  // --------------------------------------------------------------------------
  if (ctx.showFields) {
    const pulseMeshes = [];

    // Helper: crisp glowing skin-depth rim outline hugging top trace corners (never hides 72° vs 88° walls!)
    const addSkinRim = (cx, wTop, yTop, colorHex) => {
      const z0 = traceZStart + 0.04;
      const z1 = zFront - 0.02;
      const y = yTop + 0.008;
      ctx.addLineSegments(
        [
          new THREE.Vector3(cx - wTop / 2, y, z0), new THREE.Vector3(cx - wTop / 2, y, z1),
          new THREE.Vector3(cx + wTop / 2, y, z0), new THREE.Vector3(cx + wTop / 2, y, z1),
        ],
        colorHex,
        0.92
      );
    };

    for (const dx of msapOffsets) {
      addSkinRim(rightX + dx, msapWTop, yDielTop + seedH + cuH, '#38bdf8');
      const pulse = ctx.addMesh(
        new THREE.BoxGeometry(msapWTop * 1.15, 0.028, 0.22),
        new THREE.MeshBasicMaterial({ color: '#53d1cc', transparent: true, opacity: 0.88 }),
        [rightX + dx, yDielTop + seedH + cuH + 0.022, traceZStart + 0.3]
      );
      pulse.userData.probe = {
        label: `RF Skin-Depth Wavefront @ ${res.freqGHz || 16} GHz (${node.shortLabel || 'mSAP'})`,
        value: `δ = ${Number(active.skinDepthUm || 0.52).toFixed(2)} µm · K_rough = ${Number(active.kRough || 1.15).toFixed(2)}×`,
      };
      pulseMeshes.push({ mesh: pulse, phase: dx > 0 ? 0.5 : 0.0 });
    }

    for (const dx of subOffsets) {
      addSkinRim(leftX + dx, subWTop, yDielTop + cuH, '#f59e0b');
      const pulse = ctx.addMesh(
        new THREE.BoxGeometry(subWTop * 1.15, 0.028, 0.22),
        new THREE.MeshBasicMaterial({ color: '#f59e0b', transparent: true, opacity: 0.82 }),
        [leftX + dx, yDielTop + cuH + 0.022, traceZStart + 0.3]
      );
      pulseMeshes.push({ mesh: pulse, phase: dx > 0 ? 0.5 : 0.0 });
    }

    // Curved Differential Odd-Mode E-Field Coupling Arcs arching between each pair!
    const arcZs = ctx.cutaway ? [-0.62, -0.18] : [-0.45, 0.55, 1.45];
    if (typeof ctx.addCurvedFieldLine === 'function') {
      for (const az of arcZs) {
        if (az >= zFront - 0.04) continue;
        // Left (Subtractive) E-field arc
        ctx.addCurvedFieldLine(
          [
            new THREE.Vector3(leftX + subOffsets[0], yDielTop + cuH + 0.02, az),
            new THREE.Vector3(leftX, yDielTop + cuH + 0.24, az),
            new THREE.Vector3(leftX + subOffsets[1], yDielTop + cuH + 0.02, az),
          ],
          '#f59e0b',
          0.62,
          0.014
        );
        // Right (mSAP/SAP) tighter E-field arc
        ctx.addCurvedFieldLine(
          [
            new THREE.Vector3(rightX + msapOffsets[0], yDielTop + seedH + cuH + 0.02, az),
            new THREE.Vector3(rightX, yDielTop + seedH + cuH + 0.22, az),
            new THREE.Vector3(rightX + msapOffsets[1], yDielTop + seedH + cuH + 0.02, az),
          ],
          '#53d1cc',
          0.74,
          0.014
        );
      }
    }

    // Clean, well-separated CAD Tags (readable size & zero overlap!)
    const tagZ = ctx.cutaway ? -0.08 : zFront - 0.28;
    ctx.addCadTag(
      [leftX, yDielTop + cuH + 0.56, tagZ],
      `SUB 72° · ${Number(compSub.z0Ohm || 55).toFixed(1)}Ω`,
      '#f6c343',
      1.65,
      true
    );
    ctx.addCadTag(
      [rightX, yDielTop + seedH + cuH + 0.56, tagZ],
      `${node.shortLabel || 'mSAP'} ${active.sidewallDeg || 88}° · ${Number(active.z0Ohm || 50).toFixed(1)}Ω`,
      '#6edcd8',
      1.75,
      true
    );
    ctx.addCadTag(
      [viaX, -dielH - 0.34, ctx.cutaway ? -0.02 : 0.45],
      `UV µVIA · AR ${Number(res.microviaAR || 0.7).toFixed(2)}:1`,
      '#eab949',
      1.55,
      true
    );

    ctx.addAnimator((elapsed) => {
      const span = Math.max(0.35, traceLenZ - 0.28);
      for (const p of pulseMeshes) {
        const u = ((elapsed * 0.45 + p.phase) % 1 + 1) % 1;
        p.mesh.position.z = traceZStart + 0.14 + u * span;
      }
    });
  }

  // Dramatic front-3/4 ISO framing & low eye-level SEM Cutaway cross-section framing
  const cam = ctx.cutaway
    ? { pos: [0.95, 1.95, 5.8], target: [0.0, -0.22, -0.82] }
    : { pos: [3.2, 3.3, 5.4], target: [0.0, -0.22, -0.10] };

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
