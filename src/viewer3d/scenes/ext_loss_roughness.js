// ============================================================================
// 3D CAD Scene: Skin Depth & Roughness Loss (ext-loss-roughness)
// Professional Dual-Scale RF + 1000× SEM Visualization (HFSS / Bogatin Style):
//  - UPPER ZONE (Macro): Solid RF Microstrip/Stripline with TX (0 dB) -> RX (-Loss dB)
//    pads, vivid attenuation gradient, damped 3D RF wave tube + decay envelope
//  - ZOOM CALLOUT RAYS: Connect the Cu-Dielectric interface of the RF trace directly
//    to the front vertical 1000× SEM cross-section window
//  - LOWER FRONT ZONE (1000× SEM Cross-Section facing camera — ZERO occlusion!):
//    * Top: Bulk Copper (J ≈ 0)
//    * Interface: Large open-profile 3D Huray Snowball pyramids OR HB sawtooth teeth
//    * Conformal glowing Teal Skin-Depth δ(f) layer whose thickness dynamically shrinks
//      with frequency + animated J_RF current pulses forced to detour around roughness!
//    * Bottom: Clear glass-resin Dielectric with E-field loss markers (tanδ)
// ============================================================================
import * as THREE from 'three';

export function buildExtLossRoughnessScene(ctx, inputs, res, globalOpts) {
  const isMetric = globalOpts?.units === 'Metric';
  const addTag = (pos, text, color, scale = 1.35, onTop = false) => {
    if (typeof ctx.addCadTag === 'function') {
      ctx.addCadTag(pos, text, color, scale, onTop);
    }
  };

  // ==========================================================================
  // ZONE A (UPPER / REAR): Macro RF Transmission Line (TX 0 dB -> RX -Loss dB)
  // ==========================================================================
  const macroY = 1.18;
  const macroZ = -0.85;
  const traceL = 6.0;
  const boardW = ctx.cutaway ? 1.55 : 2.15;
  const subH = Math.min(0.56, Math.max(0.34, (res.heightMils || 5) * 0.055));
  const traceW = Math.min(0.86, Math.max(0.34, (res.widthMils || 8.5) * 0.046));
  const traceH = Math.min(0.18, Math.max(0.085, (res.tMils || 1.4) * 0.055));

  // Solid Bottom GND Plane
  ctx.addMesh(
    new THREE.BoxGeometry(traceL, 0.08, boardW),
    ctx.mats.copperDark,
    [0, macroY - subH / 2 - 0.04, macroZ]
  );

  // Solid Dielectric Substrate
  const dielMesh = ctx.addMesh(
    new THREE.BoxGeometry(traceL, subH, boardW),
    new THREE.MeshStandardMaterial({
      map: ctx.coreTex,
      color: '#6b7b44',
      roughness: 0.65,
      metalness: 0.03,
    }),
    [0, macroY, macroZ]
  );
  dielMesh.userData.probe = {
    label: `Dielectric Substrate (${res.lineType})`,
    value: `Er=${res.er.toFixed(2)} · tanδ=${res.tanD.toFixed(4)} · α_diel=${
      isMetric ? `${res.alphaDielDbPerM.toFixed(2)} dB/m` : `${res.alphaDielDbPerIn.toFixed(3)} dB/in`
    }`,
  };

  // Optional Upper Dielectric + Top GND for Stripline (stepped back cleanly)
  if (res.lineType === 'Stripline') {
    const upD = ctx.cutaway ? boardW * 0.48 : boardW;
    const upZ = macroZ - (boardW - upD) / 2;
    ctx.addMesh(
      new THREE.BoxGeometry(traceL, subH * 0.72, upD),
      new THREE.MeshPhysicalMaterial({ color: '#8c9c5a', roughness: 0.55, transparent: true, opacity: 0.42 }),
      [0, macroY + subH * 0.86 + traceH, upZ],
      [0, 0, 0],
      false
    );
    ctx.addMesh(
      new THREE.BoxGeometry(traceL, 0.06, upD),
      ctx.mats.copperDark,
      [0, macroY + subH * 1.24 + traceH, upZ]
    );
  }

  // RF Conductor with High-Contrast TX -> RX Attenuation Gradient
  const innerL = traceL - 0.56;
  const traceGeo = new THREE.BoxGeometry(innerL, traceH, traceW, 56, 1, 1);
  const posAttr = traceGeo.attributes.position;
  const colors = [];
  const cTx = new THREE.Color('#38e0d8');
  const cMid = new THREE.Color('#ebb854');
  const cRx = new THREE.Color('#e04632');
  const tmpC = new THREE.Color();
  const refDb = Math.max(3.5, Math.min(10.0, res.totalLossDb * 1.18));

  for (let i = 0; i < posAttr.count; i++) {
    const frac = (posAttr.getX(i) + innerL / 2) / innerL;
    const norm = Math.min(1, (res.totalLossDb * frac) / refDb);
    if (norm < 0.5) tmpC.lerpColors(cTx, cMid, norm * 2);
    else tmpC.lerpColors(cMid, cRx, (norm - 0.5) * 2);
    colors.push(tmpC.r, tmpC.g, tmpC.b);
  }
  traceGeo.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));

  const traceY = macroY + subH / 2 + traceH / 2;
  const traceZ = macroZ + (ctx.cutaway ? boardW / 2 - traceW / 2 - 0.06 : 0);
  const traceMesh = ctx.addMesh(
    traceGeo,
    new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.28, metalness: 0.52 }),
    [0, traceY, traceZ]
  );
  traceMesh.userData.probe = {
    label: `RF Trace (${res.selectedFreqGHz.toFixed(2)} GHz)`,
    value: `α_tot=${
      isMetric ? `${res.alphaTotalDbPerM.toFixed(1)} dB/m` : `${res.alphaTotalDbPerIn.toFixed(3)} dB/in`
    } · Total −${res.totalLossDb.toFixed(2)} dB`,
  };

  // TX & RX ENIG Launch Pads + Crisp Port Callouts
  const txX = -(traceL - 0.3) / 2;
  const rxX = +(traceL - 0.3) / 2;
  const txPad = ctx.addMesh(new THREE.BoxGeometry(0.3, traceH * 1.25, traceW * 1.25), ctx.mats.gold, [txX, traceY, traceZ]);
  txPad.userData.probe = { label: 'TX Launch Port (Input)', value: '0.00 dB Reference Amplitude' };
  const rxPad = ctx.addMesh(new THREE.BoxGeometry(0.3, traceH * 1.25, traceW * 1.25), ctx.mats.gold, [rxX, traceY, traceZ]);
  rxPad.userData.probe = { label: 'RX Port (Attenuated Output)', value: `−${res.totalLossDb.toFixed(2)} dB @ ${res.selectedFreqGHz.toFixed(2)} GHz` };

  addTag([txX - 0.12, traceY + 0.66, traceZ], 'TX · 0 dB', '#6edcd8', 1.28);
  const rxCol = res.totalLossDb > 10 ? '#f87171' : res.totalLossDb > 5 ? '#f6c343' : '#ddbb83';
  addTag([rxX + 0.12, traceY + 0.66, traceZ], `RX · −${res.totalLossDb.toFixed(2)} dB`, rxCol, 1.48);

  // Damped 3D RF Wave (Vibrant Animated Ribbon + Bold Peak Curve + Decay Envelope e^-αx)
  if (ctx.showFields) {
    const waveN = 88;
    const baseY = traceY + traceH / 2 + 0.05;
    const decayNp = Math.min(2.5, Math.max(0.18, res.totalLossDb / 6.5));
    const cycles = Math.min(8.5, Math.max(3.0, 2.2 + res.selectedFreqGHz * 0.32));
    const spanX = innerL - 0.1;

    // Upper exponential decay envelope (dashed gold curve showing e^-αx)
    const envPts = [];
    for (let i = 0; i < 36; i++) {
      const f0 = i / 36;
      const f1 = (i + 0.55) / 36;
      envPts.push(
        new THREE.Vector3(-spanX / 2 + f0 * spanX, baseY + 0.58 * Math.exp(-decayNp * f0), traceZ),
        new THREE.Vector3(-spanX / 2 + f1 * spanX, baseY + 0.58 * Math.exp(-decayNp * f1), traceZ)
      );
    }
    ctx.addLineSegments(envPts, '#ddbb83', 0.68);

    // Translucent gradient ribbon under the wave
    const ribPos = new Float32Array(waveN * 2 * 3);
    const ribCol = new Float32Array(waveN * 2 * 3);
    const indices = [];
    for (let i = 0; i < waveN; i++) {
      const frac = i / (waveN - 1);
      const norm = Math.min(1, (res.totalLossDb * frac) / refDb);
      if (norm < 0.5) tmpC.lerpColors(cTx, cMid, norm * 2);
      else tmpC.lerpColors(cMid, cRx, (norm - 0.5) * 2);
      ribCol.set([tmpC.r, tmpC.g, tmpC.b], i * 6);
      ribCol.set([tmpC.r, tmpC.g, tmpC.b], i * 6 + 3);
      if (i < waveN - 1) {
        const a = i * 2;
        indices.push(a, a + 1, a + 2, a + 1, a + 3, a + 2);
      }
    }
    const ribGeo = new THREE.BufferGeometry();
    ribGeo.setAttribute('position', new THREE.BufferAttribute(ribPos, 3));
    ribGeo.setAttribute('color', new THREE.BufferAttribute(ribCol, 3));
    ribGeo.setIndex(indices);
    ctx.root.add(
      new THREE.Mesh(
        ribGeo,
        new THREE.MeshBasicMaterial({
          vertexColors: true,
          transparent: true,
          opacity: 0.34,
          side: THREE.DoubleSide,
          depthWrite: false,
        })
      )
    );

    // Bright crest line + traveling RF wave beads
    const crestPos = new Float32Array(waveN * 3);
    const crestCol = new Float32Array(waveN * 3);
    for (let i = 0; i < waveN; i++) {
      const frac = i / (waveN - 1);
      const norm = Math.min(1, (res.totalLossDb * frac) / refDb);
      if (norm < 0.5) tmpC.lerpColors(cTx, cMid, norm * 2);
      else tmpC.lerpColors(cMid, cRx, (norm - 0.5) * 2);
      crestCol.set([tmpC.r, tmpC.g, tmpC.b], i * 3);
    }
    const crestGeo = new THREE.BufferGeometry();
    crestGeo.setAttribute('position', new THREE.BufferAttribute(crestPos, 3));
    crestGeo.setAttribute('color', new THREE.BufferAttribute(crestCol, 3));
    ctx.root.add(new THREE.Line(crestGeo, new THREE.LineBasicMaterial({ vertexColors: true })));

    const updateWave = (t) => {
      const pR = ribGeo.attributes.position;
      const pL = crestGeo.attributes.position;
      for (let i = 0; i < waveN; i++) {
        const frac = i / (waveN - 1);
        const x = -spanX / 2 + frac * spanX;
        const env = Math.exp(-decayNp * frac);
        const h = Math.max(0.025, 0.56 * env * (0.52 + 0.48 * Math.sin(frac * Math.PI * 2 * cycles - t * 3.8)));
        pR.setXYZ(i * 2, x, baseY, traceZ);
        pR.setXYZ(i * 2 + 1, x, baseY + h, traceZ);
        pL.setXYZ(i, x, baseY + h, traceZ);
      }
      pR.needsUpdate = true;
      pL.needsUpdate = true;
    };
    updateWave(0);
    ctx.addAnimator(updateWave);
  }

  // ==========================================================================
  // ZONE B (FRONT VERTICAL 1000× SEM CROSS-SECTION — OPEN PROFILE TO CAMERA!)
  // Shows directly: Bulk Cu (J≈0) -> Roughness Peaks -> Glowing Skin Layer δ(f)
  // -> Animated J_RF Current Detouring Around Peaks -> Clear Dielectric (tanδ)
  // ==========================================================================
  const semW = 5.4;
  const semH = 1.62;
  const semD = 0.48;
  const semY = -0.68;
  const semZ = 1.15;
  const semFrontZ = semZ + semD / 2;

  const yTop = semY + semH / 2;        // +0.13
  const yBot = semY - semH / 2;        // -1.49
  const ySeam = semY + 0.22;           // Nominal bottom of bulk copper foil

  // Zoom callout target box on macro trace Cu-Dielectric interface + leader rays to SEM frame
  const seamMacroY = macroY + subH / 2;
  const seamMacroZ = traceZ + traceW / 2 + 0.015;
  ctx.addLineSegments(
    [
      // Small reticle on macro trace seam
      new THREE.Vector3(-0.26, seamMacroY - 0.06, seamMacroZ), new THREE.Vector3(0.26, seamMacroY - 0.06, seamMacroZ),
      new THREE.Vector3(0.26, seamMacroY - 0.06, seamMacroZ), new THREE.Vector3(0.26, seamMacroY + 0.1, seamMacroZ),
      new THREE.Vector3(0.26, seamMacroY + 0.1, seamMacroZ), new THREE.Vector3(-0.26, seamMacroY + 0.1, seamMacroZ),
      new THREE.Vector3(-0.26, seamMacroY + 0.1, seamMacroZ), new THREE.Vector3(-0.26, seamMacroY - 0.06, seamMacroZ),
      // Zoom rays fanning out cleanly to top-left & top-right of the 1000× SEM window
      new THREE.Vector3(-0.26, seamMacroY - 0.06, seamMacroZ), new THREE.Vector3(-semW / 2, yTop + 0.04, semFrontZ),
      new THREE.Vector3(0.26, seamMacroY - 0.06, seamMacroZ), new THREE.Vector3(semW / 2, yTop + 0.04, semFrontZ),
    ],
    '#53d1cc',
    0.58
  );

  // Subtle Precision SEM Microscope Frame Border (thin teal corner ticks + dark rear backing)
  ctx.addLineSegments(
    [
      new THREE.Vector3(-semW / 2 - 0.06, yTop + 0.04, semFrontZ), new THREE.Vector3(semW / 2 + 0.06, yTop + 0.04, semFrontZ),
      new THREE.Vector3(-semW / 2 - 0.06, yBot - 0.04, semFrontZ), new THREE.Vector3(semW / 2 + 0.06, yBot - 0.04, semFrontZ),
      new THREE.Vector3(-semW / 2 - 0.06, yBot - 0.04, semFrontZ), new THREE.Vector3(-semW / 2 - 0.06, yTop + 0.04, semFrontZ),
      new THREE.Vector3(semW / 2 + 0.06, yBot - 0.04, semFrontZ), new THREE.Vector3(semW / 2 + 0.06, yTop + 0.04, semFrontZ),
    ],
    '#53d1cc',
    0.42
  );

  // 1. Bulk Copper Foil Ceiling (Bulk Cu where J ≈ 0 at high frequencies)
  const bulkH = yTop - ySeam;
  const bulkCuMat = new THREE.MeshStandardMaterial({
    color: '#9e5628',
    roughness: 0.34,
    metalness: 0.85,
  });
  const bulkMesh = ctx.addMesh(
    new THREE.BoxGeometry(semW, bulkH, semD),
    bulkCuMat,
    [0, ySeam + bulkH / 2, semZ]
  );
  bulkMesh.userData.probe = {
    label: 'Bulk Copper Core (J ≈ 0)',
    value: `T=${(res.tMils * 25.4).toFixed(0)} µm (${res.cuOz} oz) — RF current expelled to bottom δ(f) skin`,
  };

  // 2. Open-Profile 3D Copper Micro-Roughness Relief (Facing Camera — 100% Visible!)
  const brightCuMat = new THREE.MeshStandardMaterial({
    color: '#e58a42',
    roughness: 0.22,
    metalness: 0.88,
  });
  const roughProbe = {
    label: `Copper Micro-Roughness (${res.roughnessModel})`,
    value:
      res.roughnessModel === 'Huray'
        ? `a=${res.hurayRadiusUm.toFixed(2)} µm · SR=${res.huraySurfaceRatio.toFixed(2)} · K=${res.kRough.toFixed(2)}× (+${res.roughnessPenaltyPct.toFixed(0)}%)`
        : `Rq=${res.rqUm.toFixed(2)} µm · K=${res.kRough.toFixed(2)}× (+${res.roughnessPenaltyPct.toFixed(0)}%)`,
  };

  // Continuous mathematical profile yProfile(x) matching the physical 3D relief
  const isHuray = res.roughnessModel === 'Huray';
  const peakAmp = isHuray
    ? Math.min(0.54, Math.max(0.16, 0.14 + res.hurayRadiusUm * 0.36 + res.huraySurfaceRatio * 0.055))
    : Math.min(0.54, Math.max(0.14, 0.10 + res.rqUm * 0.24));
  const numClusters = isHuray ? 7 : 9;
  const xSpanSem = semW - 0.36;
  const clusterPitch = xSpanSem / numClusters;

  const evalProfileY = (x) => {
    const u = (x + xSpanSem / 2) / clusterPitch;
    if (u < 0 || u > numClusters) return ySeam;
    const local = u - Math.floor(u); // 0..1 within cluster
    const distFromCenter = Math.abs(local - 0.5) * 2; // 0 at peak, 1 at valley
    if (isHuray) {
      // Rounded pyramidal snowball cluster envelope
      const dome = Math.pow(Math.max(0, 1 - distFromCenter * distFromCenter), 0.72);
      return ySeam - peakAmp * dome;
    }
    // Sharp Hammerstad-Bekkedahl sawtooth triangle
    return ySeam - peakAmp * Math.max(0, 1 - distFromCenter);
  };

  if (isHuray) {
    // 7 Prominent Pyramidal Huray Snowball Clusters (3-2-1 stacked copper spheres)
    const rBase = Math.min(0.115, Math.max(0.058, peakAmp * 0.24));
    const spGeo = new THREE.SphereGeometry(rBase, 14, 12);
    const zLayers = [semZ - 0.11, semZ + 0.11];
    for (let c = 0; c < numClusters; c++) {
      const cx = -xSpanSem / 2 + (c + 0.5) * clusterPitch;
      for (const zl of zLayers) {
        // Row 1 (base of pyramid: 3 nodules anchored to copper foil)
        for (const dx of [-1.25 * rBase, 0, 1.25 * rBase]) {
          const m = ctx.addMesh(spGeo, brightCuMat, [cx + dx, ySeam - rBase * 0.75, zl], [0, 0, 0], false);
          m.userData.probe = roughProbe;
        }
        // Row 2 (mid pyramid: 2 nodules)
        for (const dx of [-0.62 * rBase, 0.62 * rBase]) {
          const m = ctx.addMesh(spGeo, brightCuMat, [cx + dx, ySeam - peakAmp * 0.54, zl], [0, 0, 0], false);
          m.userData.probe = roughProbe;
        }
        // Row 3 (tip nodule protruding deepest into resin)
        const tip = ctx.addMesh(spGeo, brightCuMat, [cx, ySeam - peakAmp + rBase * 0.65, zl], [0, 0, 0], false);
        tip.userData.probe = roughProbe;
      }
    }
  } else {
    // Solid Extruded Hammerstad-Bekkedahl 3D Sawtooth Foil Teeth
    const toothShape = new THREE.Shape();
    toothShape.moveTo(-semW / 2, ySeam);
    const nPts = 120;
    for (let i = 0; i <= nPts; i++) {
      const x = -semW / 2 + (i / nPts) * semW;
      toothShape.lineTo(x, evalProfileY(x));
    }
    toothShape.lineTo(semW / 2, ySeam);
    toothShape.closePath();
    const toothGeo = new THREE.ExtrudeGeometry(toothShape, { depth: semD * 0.94, bevelEnabled: false });
    toothGeo.translate(0, 0, -semD * 0.47);
    const teeth = ctx.addMesh(toothGeo, brightCuMat, [0, 0, semZ]);
    teeth.userData.probe = roughProbe;
  }

  // 3. Conformal Glowing Teal Skin-Depth Layer δ(f) + Animated J_RF Current Pulses!
  // Physically compares δ(f) against characteristic roughness height:
  //  - Low f (δ >> roughness): thick straight teal band flooding above the nodules -> direct current path
  //  - High f (δ <= roughness): thin glowing teal ribbon tightly hugging every snowball/tooth -> long detour!
  const charRoughUm = isHuray ? Math.max(0.18, res.hurayRadiusUm * 1.45) : Math.max(0.18, res.rqUm);
  const deltaRatio = res.skinDepthUm / charRoughUm; // <1 = severe detour, >2.5 = smooth bypass
  const skinThickVis = Math.min(0.46, Math.max(0.055, 0.055 + Math.log1p(deltaRatio) * 0.175));
  const conformFactor = Math.min(1.0, Math.max(0.12, 1.15 / (0.65 + deltaRatio)));

  const skinSamples = 112;
  const skinShape = new THREE.Shape();
  const botPts = [];
  const topPts = [];
  for (let i = 0; i <= skinSamples; i++) {
    const x = -semW / 2 + (i / skinSamples) * semW;
    const yp = evalProfileY(x);
    const ySkinTop = Math.min(
      yTop - 0.02,
      THREE.MathUtils.lerp(ySeam + skinThickVis, yp + skinThickVis, conformFactor)
    );
    botPts.push([x, yp]);
    topPts.push([x, Math.max(yp + 0.045, ySkinTop)]);
  }
  skinShape.moveTo(botPts[0][0], botPts[0][1]);
  for (let i = 1; i <= skinSamples; i++) skinShape.lineTo(botPts[i][0], botPts[i][1]);
  for (let i = skinSamples; i >= 0; i--) skinShape.lineTo(topPts[i][0], topPts[i][1]);
  skinShape.closePath();

  // Crisp glowing front skin-depth ribbon (never obscured by copper!)
  const skinGeo = new THREE.ExtrudeGeometry(skinShape, { depth: 0.045, bevelEnabled: false });
  const skinMat = new THREE.MeshPhysicalMaterial({
    color: '#53d1cc',
    emissive: '#38d9d2',
    emissiveIntensity: ctx.showFields ? 0.65 : 0.25,
    roughness: 0.18,
    transparent: true,
    opacity: 0.62,
    depthWrite: false,
  });
  const skinMesh = ctx.addMesh(skinGeo, skinMat, [0, 0, semFrontZ + 0.006], [0, 0, 0], false);
  skinMesh.userData.probe = {
    label: `Skin Depth δ(${res.selectedFreqGHz.toFixed(2)} GHz)`,
    value: `δ=${res.skinDepthUm.toFixed(3)} µm vs Roughness ${charRoughUm.toFixed(2)} µm → K=${res.kRough.toFixed(2)}×`,
  };

  // Bright outline along bottom & top boundary of skin-depth band
  const skinOutline = [];
  for (let i = 0; i < skinSamples; i++) {
    skinOutline.push(
      new THREE.Vector3(botPts[i][0], botPts[i][1], semFrontZ + 0.056),
      new THREE.Vector3(botPts[i + 1][0], botPts[i + 1][1], semFrontZ + 0.056),
      new THREE.Vector3(topPts[i][0], topPts[i][1], semFrontZ + 0.056),
      new THREE.Vector3(topPts[i + 1][0], topPts[i + 1][1], semFrontZ + 0.056)
    );
  }
  ctx.addLineSegments(skinOutline, '#7ef5ef', 0.9);

  // Animated RF Current Pulses (J_RF) flowing through the center of the skin-depth band!
  if (ctx.showFields) {
    const nPulses = 18;
    const pulseGeo = new THREE.ConeGeometry(0.036, 0.11, 8);
    pulseGeo.rotateZ(-Math.PI / 2); // Point along +X
    const pulseMat = new THREE.MeshBasicMaterial({ color: '#c4fffb' });
    const pulses = [];
    for (let i = 0; i < nPulses; i++) {
      const pMesh = ctx.addMesh(pulseGeo, pulseMat, [0, ySeam, semFrontZ + 0.072], [0, 0, 0], false);
      pMesh.userData.probe = {
        label: 'RF Skin Current Path J_RF',
        value:
          deltaRatio < 1.8
            ? `Forced around roughness peaks (path stretched ${res.kRough.toFixed(2)}×)`
            : 'δ >> roughness — nearly straight low-loss current path',
      };
      pulses.push({ mesh: pMesh, phase: i / nPulses });
    }

    const evalCenterY = (x) => {
      const yp = evalProfileY(x);
      const yt = Math.min(yTop - 0.02, THREE.MathUtils.lerp(ySeam + skinThickVis, yp + skinThickVis, conformFactor));
      return (yp + Math.max(yp + 0.045, yt)) * 0.5;
    };

    ctx.addAnimator((t) => {
      const speed = 0.16;
      for (const p of pulses) {
        const u = (p.phase + t * speed) % 1.0;
        const x = -semW / 2 + 0.12 + u * (semW - 0.24);
        const y0 = evalCenterY(x);
        const y1 = evalCenterY(x + 0.04);
        p.mesh.position.set(x, y0, semFrontZ + 0.072);
        p.mesh.rotation.z = Math.atan2(y1 - y0, 0.04);
      }
    });
  }

  // 4. Clear Glass-Resin Dielectric Layer Beneath Relief (placed slightly recessed behind front plane -> ZERO occlusion!)
  const dielH = ySeam - yBot;
  const semDiel = ctx.addMesh(
    new THREE.BoxGeometry(semW, dielH, semD * 0.72),
    new THREE.MeshPhysicalMaterial({
      color: '#5a6e39',
      roughness: 0.45,
      transparent: true,
      opacity: 0.34,
      depthWrite: false,
    }),
    [0, yBot + dielH / 2, semZ - semD * 0.14],
    [0, 0, 0],
    false
  );
  semDiel.userData.probe = {
    label: `Resin Dielectric (tanδ = ${res.tanD.toFixed(4)})`,
    value: `Dielectric Loss α_diel = ${
      isMetric ? `${res.alphaDielDbPerM.toFixed(2)} dB/m` : `${res.alphaDielDbPerIn.toFixed(3)} dB/in`
    }`,
  };

  // Subtle E-field dielectric loss vectors inside the resin zone (opacity scales with tanD)
  if (ctx.showFields) {
    const ePts = [];
    const eOpacity = Math.min(0.75, Math.max(0.24, res.tanD * 32));
    for (let i = 0; i < 11; i++) {
      const ex = -semW / 2 + 0.32 + (i / 10) * (semW - 0.64);
      const eyTop = evalProfileY(ex) - 0.06;
      const eyBot = yBot + 0.08;
      if (eyTop > eyBot + 0.12) {
        ePts.push(
          new THREE.Vector3(ex, eyTop, semZ),
          new THREE.Vector3(ex, eyBot, semZ),
          new THREE.Vector3(ex - 0.04, eyBot + 0.08, semZ),
          new THREE.Vector3(ex, eyBot, semZ),
          new THREE.Vector3(ex + 0.04, eyBot + 0.08, semZ),
          new THREE.Vector3(ex, eyBot, semZ)
        );
      }
    }
    ctx.addLineSegments(ePts, '#f44336', eOpacity);
  }

  // ==========================================================================
  // 5. CRISP NON-OCCLUDING SEM ANNOTATIONS (Outside Geometry Edges!)
  // ==========================================================================
  // Top-left header badge on SEM frame
  const modelLabel = isHuray
    ? `1000× SEM · Huray (a=${res.hurayRadiusUm.toFixed(2)}µm)`
    : `1000× SEM · HB (Rq=${res.rqUm.toFixed(2)}µm)`;
  addTag([-semW / 2 + 1.15, yTop + 0.24, semFrontZ], modelLabel, '#ddbb83', 1.85);

  // Right-side vertical dimension arrow measuring exact δ(f) band thickness
  const dimX = semW / 2 + 0.26;
  const refBotY = botPts[skinSamples][1];
  const refTopY = topPts[skinSamples][1];
  ctx.addLineSegments(
    [
      new THREE.Vector3(semW / 2, refBotY, semFrontZ + 0.03), new THREE.Vector3(dimX + 0.08, refBotY, semFrontZ + 0.03),
      new THREE.Vector3(semW / 2, refTopY, semFrontZ + 0.03), new THREE.Vector3(dimX + 0.08, refTopY, semFrontZ + 0.03),
      new THREE.Vector3(dimX, refBotY, semFrontZ + 0.03), new THREE.Vector3(dimX, refTopY, semFrontZ + 0.03),
    ],
    '#6edcd8',
    0.85
  );
  addTag([dimX + 0.85, (refBotY + refTopY) * 0.5, semFrontZ + 0.03], `δ=${res.skinDepthUm.toFixed(2)}µm · K=${res.kRough.toFixed(2)}×`, '#6edcd8', 1.72);
  addTag([dimX + 0.72, yTop - 0.14, semFrontZ], 'Bulk Cu (J≈0)', '#e5a468', 1.38);
  addTag([dimX + 0.78, yBot + 0.22, semFrontZ], `Dielectric · tanδ=${res.tanD.toFixed(3)}`, '#f87171', 1.62);

  // Balanced near-frontal isometric camera: both Macro RF wave & Front SEM window crystal clear!
  return { pos: [1.55, 1.15, 7.1], target: [0.22, 0.08, 0.15] };
}
