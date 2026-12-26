// ============================================================================
// Dedicated 3D CAD Scene — Er Effective: Quasi-TEM Microstrip EM Field Studio
// HFSS / CST Port-Mode inspired 3D cutaway showing WHY Er_eff sits between
// Air (Dk = 1.0) and Substrate (Dk = Er_bulk):
//   - Front-face 2D Quasi-TEM Electric Field |E(x,y)| potential contour map
//   - Distinct dual-medium E-field lines:
//       * Sky-Cyan Air Fringing Arches (Dk = 1.0, refracting at Air/FR-4 interface)
//       * Gold-Amber Substrate Core E-Field Columns (Dk = Er_bulk, filling factor q)
//   - Orthogonal Violet H-Field loop + Traveling Quasi-TEM RF voltage wave
//     propagating at relative phase velocity v_p = c / sqrt(Er_eff)
//   - Crisp W / H / t CAD caliper dimensions, 4 large callouts, full hover probes
// ============================================================================
import * as THREE from 'three';

function eFieldRgb(tNorm) {
  const t = Math.max(0, Math.min(1, tNorm));
  // Scientific EM field intensity palette: deep dark emerald-slate -> teal -> emerald -> gold -> incandescent amber
  const stops = [
    [0.0, [14, 28, 36]],
    [0.25, [20, 66, 74]],
    [0.5, [34, 138, 108]],
    [0.75, [218, 174, 42]],
    [0.92, [249, 128, 28]],
    [1.0, [255, 242, 166]],
  ];
  for (let i = 0; i < stops.length - 1; i++) {
    const [t0, c0] = stops[i];
    const [t1, c1] = stops[i + 1];
    if (t <= t1) {
      const u = (t - t0) / Math.max(1e-6, t1 - t0);
      return [
        Math.round(c0[0] + (c1[0] - c0[0]) * u),
        Math.round(c0[1] + (c1[1] - c0[1]) * u),
        Math.round(c0[2] + (c1[2] - c0[2]) * u),
      ];
    }
  }
  return [255, 242, 166];
}

/**
 * 2D Cross-Section Quasi-TEM |E(x,y)| Field Intensity Heatmap on the front port face (z = +len/2).
 * Accurately renders parallel-plate field under the copper strip PLUS edge-singularity fringing
 * around the left/right microstrip corners and smooth decay toward the far dielectric edges.
 */
function createPortEFieldTexture({ traceWidthFrac, qFrac }) {
  if (typeof document === 'undefined') return null;
  const w = 256;
  const h = 96;
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const c = canvas.getContext('2d');
  if (!c) return null;

  const img = c.createImageData(w, h);
  const data = img.data;
  const halfW = Math.max(14, (traceWidthFrac * w) / 2);

  for (let y = 0; y < h; y++) {
    const v = y / (h - 1); // 0 = top dielectric surface under trace, 1 = bottom GND plane
    for (let x = 0; x < w; x++) {
      const dx = Math.abs(x - w / 2);
      // Distance from closest edge of the copper strip at y = 0 (models microstrip edge singularity)
      const edgeDistX = Math.max(0, dx - halfW) / (w * 0.24);
      const underTrace = dx <= halfW;

      // Parallel-plate intensity directly under trace + edge boost near strip corners
      const cornerDist = Math.hypot((dx - halfW) / (w * 0.08), v * 1.6);
      const cornerHot = 0.26 * Math.exp(-cornerDist * cornerDist * 1.4);

      let eMag;
      if (underTrace) {
        // Strong uniform vertical E-field directly under trace, intensifying with qFrac
        eMag = 0.62 + 0.18 * qFrac + 0.12 * (1 - v) + cornerHot;
      } else {
        // Lateral fringing decay spreads wider as depth v approaches GND plane
        const spread = 0.65 + 0.75 * v;
        eMag = (0.58 + 0.16 * qFrac) * Math.exp(-(edgeDistX * edgeDistX) / (spread * spread)) + cornerHot * 0.85;
      }

      const [r, g, b] = eFieldRgb(Math.min(1, Math.max(0, eMag)));
      const idx = (y * w + x) * 4;
      data[idx] = r;
      data[idx + 1] = g;
      data[idx + 2] = b;
      data[idx + 3] = 255;
    }
  }
  c.putImageData(img, 0, 0);

  // Subtle equipotential contour lines (horizontal near trace, curving up near edges)
  c.strokeStyle = 'rgba(255, 255, 255, 0.18)';
  c.lineWidth = 1;
  for (const lvl of [0.28, 0.56, 0.82]) {
    c.beginPath();
    for (let x = 0; x <= w; x += 6) {
      const dx = Math.abs(x - w / 2);
      const excess = Math.max(0, dx - halfW) / (w * 0.26);
      const yCurve = h * lvl * Math.exp(-excess * excess * 0.55);
      if (x === 0) c.moveTo(x, yCurve);
      else c.lineTo(x, yCurve);
    }
    c.stroke();
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.anisotropy = 4;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function buildErEffectiveScene(ctx, inputs, res, globalOpts) {
  const units = globalOpts?.units || 'Imperial';
  const isMetric = units === 'Metric';
  const subName = globalOpts?.substrateId || 'FR-4 STD';
  const fmtLen = (mils) =>
    isMetric ? `${(mils * 0.0254).toFixed(3)} mm` : `${mils.toFixed(1)} mil`;

  const W = res.widthMils ?? inputs.widthMils ?? 17;
  const H = res.heightMils ?? inputs.heightMils ?? 10;
  const T = res.totalCopperMils ?? 2.1;
  const wh = W / Math.max(0.2, H);
  const erBulk = res.erBulk ?? globalOpts?.er ?? 4.6;
  const erEff = res.erEff ?? 3.2776;
  const qFrac = res.fillingFactorQ ?? Math.max(0, Math.min(1, (erEff - 1) / Math.max(0.01, erBulk - 1)));
  const subPct = res.subFieldPct ?? qFrac * 100;
  const airPct = res.airFieldPct ?? (1 - qFrac) * 100;
  const vFactor = res.velocityFactor ?? 1 / Math.sqrt(erEff);

  const setProbe = (mesh, label, value) => {
    if (!mesh) return;
    mesh.userData.probeLabel = label;
    mesh.userData.probeValue = value;
  };

  // Bold, well-proportioned CAD geometry keeping boundingSphere compact (~2.7)
  const boardW = 4.6;
  const len = 3.5;
  const halfLen = len / 2;
  const hVis = Math.min(1.18, Math.max(0.56, 0.45 + Math.log10(1 + H) * 0.44));
  const wVis = Math.min(2.35, Math.max(0.46, hVis * Math.min(3.2, Math.max(0.45, wh * 0.72))));
  const tVis = Math.min(0.24, Math.max(0.11, 0.085 + T * 0.04));
  const gndH = 0.14;

  // Materials
  const copperMat = new THREE.MeshStandardMaterial({
    color: '#e68a40',
    roughness: 0.24,
    metalness: 0.88,
  });
  const gndCopperMat = new THREE.MeshStandardMaterial({
    color: '#b86a30',
    roughness: 0.34,
    metalness: 0.84,
  });
  const dielColor =
    subName.includes('Alumina')
      ? '#6b7280'
      : subName.includes('Rogers') || subName.includes('PTFE') || subName.includes('duroid')
      ? '#2b6f78'
      : '#246643';
  const dielBodyMat = new THREE.MeshPhysicalMaterial({
    ...(ctx.coreTex ? { map: ctx.coreTex } : {}),
    color: dielColor,
    roughness: 0.42,
    metalness: 0.04,
    transparent: ctx.cutaway,
    opacity: ctx.cutaway ? 0.56 : 0.96,
  });

  // --------------------------------------------------------------------------
  // 1. Solid Copper Reference Ground Plane (L2)
  // --------------------------------------------------------------------------
  const gndY = -hVis / 2 - gndH / 2;
  const gndMesh = ctx.addMesh(
    new THREE.BoxGeometry(boardW + 0.04, gndH, len + 0.04),
    gndCopperMat,
    [0, gndY, 0]
  );
  setProbe(
    gndMesh,
    'Solid Copper GND Reference Plane',
    `Image return current mirrors microstrip directly beneath trace · Z0 ≈ ${res.z0Ohms.toFixed(2)} Ω`
  );

  // Subtle glowing return-current sheet on top of GND right under the trace
  const retStripMat = new THREE.MeshBasicMaterial({
    color: '#f59e0b',
    transparent: true,
    opacity: ctx.cutaway ? 0.42 : 0.2,
  });
  const retStrip = ctx.addMesh(
    new THREE.BoxGeometry(Math.min(boardW * 0.8, wVis * 1.45), 0.015, len - 0.04),
    retStripMat,
    [0, -hVis / 2 + 0.009, 0],
    [0, 0, 0],
    false
  );
  setProbe(retStrip, 'RF Return-Current Distribution', `Concentrated directly under microstrip trace on GND plane`);

  // --------------------------------------------------------------------------
  // 2. Dielectric Substrate Core + Front-Face 2D HFSS |E(x,y)| Port Heatmap
  // --------------------------------------------------------------------------
  const dielMesh = ctx.addMesh(
    new THREE.BoxGeometry(boardW, hVis, len),
    dielBodyMat,
    [0, 0, 0]
  );
  setProbe(
    dielMesh,
    `Dielectric Substrate (${subName})`,
    `Bulk Dk = ${erBulk.toFixed(2)} · Holds ${subPct.toFixed(1)}% of E-field energy (q = ${qFrac.toFixed(3)})`
  );

  if (ctx.cutaway) {
    // 2D Quasi-TEM |E(x,y)| intensity map on the front port section (z = +halfLen + 0.008)
    const portTex = createPortEFieldTexture({
      traceWidthFrac: wVis / boardW,
      qFrac,
    });
    const portMat = new THREE.MeshStandardMaterial({
      ...(portTex ? { map: portTex } : { color: '#228a6c' }),
      roughness: 0.46,
      metalness: 0.06,
      transparent: true,
      opacity: 0.9,
    });
    const portFace = ctx.addMesh(
      new THREE.PlaneGeometry(boardW, hVis),
      portMat,
      [0, 0, halfLen + 0.008],
      [0, 0, 0],
      false
    );
    setProbe(
      portFace,
      'Quasi-TEM Port |E(x,y)| Contour Map',
      `Er_eff = ${erEff.toFixed(4)} = 1.0×${airPct.toFixed(1)}% (Air) + ${erBulk.toFixed(2)}×${subPct.toFixed(1)}% (${subName})`
    );

    // Crisp hairline border around front port face
    ctx.addLineSegments(
      [
        new THREE.Vector3(-boardW / 2, hVis / 2, halfLen + 0.012),
        new THREE.Vector3(boardW / 2, hVis / 2, halfLen + 0.012),
        new THREE.Vector3(-boardW / 2, -hVis / 2, halfLen + 0.012),
        new THREE.Vector3(boardW / 2, -hVis / 2, halfLen + 0.012),
        new THREE.Vector3(-boardW / 2, hVis / 2, halfLen + 0.012),
        new THREE.Vector3(-boardW / 2, -hVis / 2, halfLen + 0.012),
        new THREE.Vector3(boardW / 2, hVis / 2, halfLen + 0.012),
        new THREE.Vector3(boardW / 2, -hVis / 2, halfLen + 0.012),
      ],
      '#53d1cc',
      0.55
    );
  }

  // --------------------------------------------------------------------------
  // 3. Solid Copper Microstrip Trace (L1) + Air/Substrate Interface Horizon
  // --------------------------------------------------------------------------
  const traceY = hVis / 2 + tVis / 2;
  const traceMesh = ctx.addMesh(
    new THREE.BoxGeometry(wVis, tVis, len + 0.02),
    copperMat,
    [0, traceY, 0]
  );
  setProbe(
    traceMesh,
    `Copper Microstrip Trace (W = ${fmtLen(W)})`,
    `Thickness t = ${fmtLen(T)} · W/H = ${wh.toFixed(2)} · Z0 = ${res.z0Ohms.toFixed(2)} Ω`
  );

  // Subtle top highlight strip representing copper plating crown
  ctx.addMesh(
    new THREE.BoxGeometry(wVis * 0.94, 0.016, len + 0.025),
    new THREE.MeshStandardMaterial({ color: '#f3ae6a', roughness: 0.2, metalness: 0.92 }),
    [0, hVis / 2 + tVis + 0.006, 0]
  );

  // --------------------------------------------------------------------------
  // 4. Dual-Medium EM Fields (Air Dk=1.0 vs Substrate Dk=Er) + H-Field + Wave
  // --------------------------------------------------------------------------
  const animArrows = [];
  const coneGeo = new THREE.ConeGeometry(0.038, 0.115, 8);
  const upAxis = new THREE.Vector3(0, 1, 0);

  const addFieldStream = (pts, colorHex, arrowColorHex, probeLabel, probeVal, arrowCount = 1, speed = 0.55, radius = 0.017) => {
    const curve = new THREE.CatmullRomCurve3(pts, false, 'catmullrom', 0.25);
    const tubeGeo = new THREE.TubeGeometry(curve, 24, radius, 6, false);
    const tubeMat = new THREE.MeshBasicMaterial({ color: colorHex, transparent: true, opacity: 0.85 });
    const tube = ctx.addMesh(tubeGeo, tubeMat, [0, 0, 0], [0, 0, 0], false, false);
    setProbe(tube, probeLabel, probeVal);

    const aMat = new THREE.MeshBasicMaterial({ color: arrowColorHex });
    for (let i = 0; i < arrowCount; i++) {
      const phase = (i + 0.25) / Math.max(1, arrowCount);
      const p0 = curve.getPointAt(phase);
      const t0 = curve.getTangentAt(phase).normalize();
      const cone = ctx.addMesh(coneGeo, aMat, [p0.x, p0.y, p0.z], [0, 0, 0], false, false);
      cone.quaternion.setFromUnitVectors(upAxis, t0);
      animArrows.push({ curve, mesh: cone, phase, speed });
    }
  };

  let wavePulseMesh = null;
  let waveRingMesh = null;

  if (ctx.showFields) {
    const fieldPlanes = ctx.cutaway ? [halfLen + 0.035, 0] : [halfLen + 0.035, -0.3];

    for (let pIdx = 0; pIdx < fieldPlanes.length; pIdx++) {
      const z = fieldPlanes[pIdx];
      const isFront = pIdx === 0;

      // A. Dense Gold-Amber E-Field Lines INSIDE Substrate (Dk = Er_bulk, filling factor q)
      // Count scales dynamically with W/H so wide traces visibly lock more field inside the core!
      const coreCount = Math.min(7, Math.max(3, Math.round(2.5 + qFrac * 4.5)));
      if (isFront || ctx.cutaway) {
        for (let i = 0; i < coreCount; i++) {
          const frac = coreCount === 1 ? 0 : (i / (coreCount - 1)) * 2 - 1; // -1 .. +1
          const xTop = frac * (wVis * 0.44);
          const xMid = frac * (wVis * 0.50);
          const xBot = frac * (wVis * 0.58);
          addFieldStream(
            [
              new THREE.Vector3(xTop, hVis / 2 - 0.01, z),
              new THREE.Vector3(xMid, 0, z),
              new THREE.Vector3(xBot, -hVis / 2 + 0.01, z),
            ],
            '#f59e0b',
            '#fef08a',
            `Substrate E-Field (${subName} · Dk ${erBulk.toFixed(2)})`,
            `Carries ${subPct.toFixed(1)}% of total electric field energy (filling factor q = ${qFrac.toFixed(3)})`,
            isFront ? 1 : 0,
            0.55,
            isFront ? 0.017 : 0.012
          );
        }
      }

      // B. Refracted Sky-Cyan Fringing Air E-Field Arches (Dk = 1.0 above board -> bend sharply into dielectric!)
      // Two crisp symmetrical tiers on each side (inner & outer fringing arches)
      const archTiers = isFront ? [1.0, 1.55] : [1.15];
      for (const side of [-1, 1]) {
        archTiers.forEach((tier, tIdx) => {
          const airPeakY = hVis / 2 + tVis + 0.28 + tier * (0.28 + (1 - qFrac) * 0.22);
          const xLaunch = side * (wVis * (tIdx === 0 ? 0.46 : 0.22));
          const yLaunch = tIdx === 0 ? traceY : hVis / 2 + tVis;
          const xEntry = side * (wVis * 0.5 + 0.36 * tier + 0.14);
          // Snell refraction at Air (1.0) -> Substrate (Er_bulk) makes the field dive steeper inside the dielectric!
          const xLand = xEntry + side * (0.14 / Math.sqrt(Math.max(1, erBulk / 2.2)));
          addFieldStream(
            [
              new THREE.Vector3(xLaunch, yLaunch, z),
              new THREE.Vector3(side * (wVis * 0.5 + 0.18 * tier), airPeakY, z),
              new THREE.Vector3(xEntry, hVis / 2 + 0.02, z),
              new THREE.Vector3((xEntry + xLand) / 2, 0, z),
              new THREE.Vector3(xLand, -hVis / 2 + 0.01, z),
            ],
            '#38bdf8',
            '#e0f2fe',
            `Air Fringing E-Field (Air Dk = 1.0 → ${subName})`,
            `${airPct.toFixed(1)}% of E-field travels through Air (Dk = 1.0), reducing Er_eff from ${erBulk.toFixed(2)} to ${erEff.toFixed(4)}`,
            isFront ? 1 : 0,
            0.48,
            isFront ? 0.019 : 0.013
          );
        });
      }
    }

    // C. Orthogonal Violet Magnetic H-Field Loop encircling the microstrip on front port face!
    const hLoopPts = [];
    const hRx = wVis * 0.78 + 0.26;
    const hRy = tVis * 0.8 + 0.28;
    const hCy = hVis / 2 + tVis * 0.35;
    for (let i = 0; i <= 32; i++) {
      const a = (i / 32) * Math.PI * 2;
      hLoopPts.push(new THREE.Vector3(Math.cos(a) * hRx, hCy + Math.sin(a) * hRy, halfLen + 0.06));
    }
    const hCurve = new THREE.CatmullRomCurve3(hLoopPts, true);
    const hTube = ctx.addMesh(
      new THREE.TubeGeometry(hCurve, 44, 0.013, 8, true),
      new THREE.MeshBasicMaterial({ color: '#a78bfa', transparent: true, opacity: 0.75 }),
      [0, 0, 0],
      [0, 0, 0],
      false,
      false
    );
    setProbe(
      hTube,
      'Magnetic H-Field Loop (Quasi-TEM Mode)',
      `Orthogonal to E-field (E ⊥ H) · Drives phase velocity v_p = ${(vFactor * 100).toFixed(1)}% c (${res.phaseVelocityMmNs.toFixed(1)} mm/ns)`
    );

    // D. Traveling Quasi-TEM RF Wave Pulse gliding along the microstrip at relative speed v_p = 1/sqrt(Er_eff)!
    wavePulseMesh = ctx.addMesh(
      new THREE.BoxGeometry(wVis * 1.06, tVis * 1.35, 0.36),
      new THREE.MeshBasicMaterial({ color: '#6edcd8', transparent: true, opacity: 0.42 }),
      [0, traceY, 0],
      [0, 0, 0],
      false,
      false
    );
    setProbe(
      wavePulseMesh,
      `Traveling Quasi-TEM Wave (v_p = ${(vFactor * 100).toFixed(1)}% c)`,
      `Delay t_pd = ${res.tpdPsPerIn.toFixed(1)} ps/in (${res.tpdPsPerMm.toFixed(2)} ps/mm) · λ_eff = ${Number.isFinite(res.lambdaEffMm) ? `${res.lambdaEffMm.toFixed(1)} mm` : 'DC'}`
    );

    waveRingMesh = ctx.addMesh(
      new THREE.BoxGeometry(wVis * 1.24, 0.025, 0.14),
      new THREE.MeshBasicMaterial({ color: '#fde047', transparent: true, opacity: 0.75 }),
      [0, hVis / 2 + tVis + 0.025, 0],
      [0, 0, 0],
      false,
      false
    );
  }

  // --------------------------------------------------------------------------
  // 5. Crisp Front-Face CAD Dimension Caliper Brackets (W & H)
  // --------------------------------------------------------------------------
  const zCal = halfLen + 0.05;
  const xH = -boardW / 2 + 0.18;
  const yW = hVis / 2 + tVis + 0.22;
  ctx.addLineSegments(
    [
      // Height H vertical caliper on left of front section
      new THREE.Vector3(xH, -hVis / 2, zCal),
      new THREE.Vector3(xH, hVis / 2, zCal),
      new THREE.Vector3(xH - 0.09, -hVis / 2, zCal),
      new THREE.Vector3(xH + 0.09, -hVis / 2, zCal),
      new THREE.Vector3(xH - 0.09, hVis / 2, zCal),
      new THREE.Vector3(xH + 0.09, hVis / 2, zCal),
      // Width W horizontal caliper directly above copper trace
      new THREE.Vector3(-wVis / 2, yW, zCal),
      new THREE.Vector3(wVis / 2, yW, zCal),
      new THREE.Vector3(-wVis / 2, yW - 0.07, zCal),
      new THREE.Vector3(-wVis / 2, yW + 0.07, zCal),
      new THREE.Vector3(wVis / 2, yW - 0.07, zCal),
      new THREE.Vector3(wVis / 2, yW + 0.07, zCal),
    ],
    '#e2e8f0',
    0.72
  );

  // --------------------------------------------------------------------------
  // 6. 4 Large, Crisp, Non-Overlapping CAD Callouts (Strictly Inside Frame!)
  // --------------------------------------------------------------------------
  ctx.addCadTag(
    [wVis * 0.5 + 0.85, hVis / 2 + tVis + 0.72, halfLen * 0.4],
    `Air Dk 1.0 (${airPct.toFixed(1)}%)`,
    '#38bdf8',
    1.3
  );
  ctx.addCadTag(
    [boardW * 0.31, -0.05, halfLen + 0.16],
    `${subName} Dk ${erBulk.toFixed(2)} (${subPct.toFixed(1)}%)`,
    '#fbbf24',
    1.35
  );
  ctx.addCadTag(
    [0, yW + 0.24, zCal],
    `W = ${fmtLen(W)} · t = ${fmtLen(T)}`,
    '#f5b076',
    1.28,
    true
  );
  ctx.addCadTag(
    [-boardW * 0.33, 0, halfLen + 0.16],
    `H = ${fmtLen(H)} · Er_eff = ${erEff.toFixed(3)}`,
    '#6edcd8',
    1.32
  );

  // Deterministic frame-rate-independent animator (first arg = elapsed seconds t)
  const waveSpeed = 0.28 + vFactor * 0.48; // Visually reflects true relative phase velocity v_p!
  ctx.addAnimator((t) => {
    for (const a of animArrows) {
      const u = ((t * a.speed + a.phase) % 1 + 1) % 1;
      a.mesh.position.copy(a.curve.getPointAt(u));
      const tang = a.curve.getTangentAt(u).normalize();
      a.mesh.quaternion.setFromUnitVectors(upAxis, tang);
    }
    if (wavePulseMesh && waveRingMesh) {
      const zWave = -halfLen + 0.25 + (((t * waveSpeed) % 1 + 1) % 1) * (len - 0.5);
      wavePulseMesh.position.z = zWave;
      waveRingMesh.position.z = zWave;
    }
  });

  return {
    pos: [2.85, 2.15, 4.35],
    target: [0, 0.12, 0.15],
  };
}
