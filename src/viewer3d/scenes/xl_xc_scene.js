// ============================================================================
// 3D CAD Scene: XL-XC Reactance & LC Resonance Lab (xl-xc)
// Industry-Grade Physical Visualization (Murata/TDK MLCC Cutaway + Maxwell LC Loop):
//  - Closed Series AC Loop on dark precision PCB: [AC ~ Source] -> [C] -> [L] -> back
//  - Left (C): Authentic 3D MLCC with clean Quarter-Cutaway (front-top 1/4 open)
//    exposing 7 alternating Ni internal electrodes + BaTiO3 ceramic dielectric +
//    vivid internal Electric Field E vectors (#53d1cc) & oscillating +/- charge polarity!
//  - Right (L): 10-turn helical Cu solenoid over translucent ferrite core + 6 true
//    closed solenoidal Magnetic Field B flux loops (#f6c343) with animated 3D arrows
//    reversing direction in phase with AC current i(t)!
//  - True Bidirectional AC Current Arrows i(t) = I0 * sin(wt) oscillating around the
//    closed copper loop, peaking dramatically at Resonance (f ≈ f0) with E <-> B swap!
//  - Looks crisp, iconic, and unmistakable from EVERY angle (ISO, TOP, FRONT, SIDE)
// ============================================================================
import * as THREE from 'three';

function fmtOhmsShort(val) {
  if (!Number.isFinite(val)) return '—';
  if (val >= 1e6) return `${(val / 1e6).toFixed(2)} MΩ`;
  if (val >= 1e3) return `${(val / 1e3).toFixed(2)} kΩ`;
  if (val >= 10) return `${val.toFixed(1)} Ω`;
  if (val >= 1) return `${val.toFixed(2)} Ω`;
  return `${val.toFixed(3)} Ω`;
}

function fmtHzShort(hz) {
  if (!Number.isFinite(hz)) return '—';
  if (hz >= 1e9) return `${(hz / 1e9).toFixed(2)} GHz`;
  if (hz >= 1e6) return `${(hz / 1e6).toFixed(2)} MHz`;
  if (hz >= 1e3) return `${(hz / 1e3).toFixed(2)} kHz`;
  return `${hz.toFixed(0)} Hz`;
}

export function buildXlXcScene(ctx, inputs, res) {
  const addTag = (pos, text, color, scale = 1.35) => {
    if (typeof ctx.addCadTag === 'function') {
      ctx.addCadTag(pos, text, color, scale, false);
    }
  };

  const isRes = res.dominantMode === 'Resonant';
  const isInd = res.dominantMode === 'Inductive';
  const isCap = res.dominantMode === 'Capacitive';

  // Log-compressed visual dominance (0.18..1.0) so even extreme 1000:1 ratios remain clear
  const logDiff = Math.log10(Math.max(res.xlOhms, 1e-12) / Math.max(res.xcOhms, 1e-12));
  const xcDom = isRes ? 1.0 : THREE.MathUtils.clamp(0.55 - logDiff * 0.22, 0.16, 1.0);
  const xlDom = isRes ? 1.0 : THREE.MathUtils.clamp(0.55 + logDiff * 0.22, 0.16, 1.0);

  // ==========================================================================
  // 1. DARK MATTE PRECISION LAB PCB + CLOSED SERIES AC LOOP (Source -> C -> L)
  // ==========================================================================
  const boardL = 7.4;
  const boardW = 4.2;
  const boardH = 0.3;
  const topY = 0;

  // FR-4 core + bottom copper ground + deep satin emerald solder mask (high contrast for glowing E/B fields!)
  ctx.addMesh(
    new THREE.BoxGeometry(boardL, boardH, boardW),
    new THREE.MeshStandardMaterial({ map: ctx.coreTex, color: '#455432', roughness: 0.72 }),
    [0, -boardH / 2 - 0.03, 0]
  );
  ctx.addMesh(
    new THREE.BoxGeometry(boardL, 0.05, boardW),
    ctx.mats.copperDark,
    [0, -boardH - 0.055, 0]
  );
  const pcbMask = ctx.addMesh(
    new THREE.BoxGeometry(boardL, 0.035, boardW),
    new THREE.MeshPhysicalMaterial({ color: '#113a27', roughness: 0.48, clearcoat: 0.2 }),
    [0, -0.018, 0]
  );
  pcbMask.userData.probe = {
    label: `Series LC Circuit (${res.dominantMode})`,
    value: `f=${fmtHzShort(res.fHz)} · f₀=${fmtHzShort(res.resonantFreqHz)} · |Z|=${fmtOhmsShort(res.seriesImpedanceOhms)}`,
  };

  // Closed rectangular copper AC circuit loop:
  //   Back rail (z = -0.35): C (-1.9) <---> L (+1.9)
  //   Left return (x = -3.15): C left end -> Front AC Source
  //   Right return (x = +3.15): L right end -> Front AC Source
  //   Front rail (z = +1.35): Left -> [AC ~ Source at x=0] -> Right
  const zComp = -0.35;
  const zFront = 1.38;
  const xLoopL = -3.15;
  const xLoopR = +3.15;
  const capX = -1.78;
  const indX = +1.78;
  const trY = topY + 0.022;
  const trW = 0.22;

  const traceSegments = [
    // Center bridge between C and L
    { pos: [0, trY, zComp], size: [1.56, 0.044, trW] },
    // Left arm from C to left corner
    { pos: [(xLoopL + (capX - 0.96)) / 2, trY, zComp], size: [Math.abs(capX - 0.96 - xLoopL) + trW, 0.044, trW] },
    // Right arm from L to right corner
    { pos: [(xLoopR + (indX + 0.96)) / 2, trY, zComp], size: [Math.abs(xLoopR - (indX + 0.96)) + trW, 0.044, trW] },
    // Left vertical leg
    { pos: [xLoopL, trY, (zComp + zFront) / 2], size: [trW, 0.044, zFront - zComp + trW] },
    // Right vertical leg
    { pos: [xLoopR, trY, (zComp + zFront) / 2], size: [trW, 0.044, zFront - zComp + trW] },
    // Front bottom legs into AC Source terminals
    { pos: [(xLoopL - 0.52) / 2, trY, zFront], size: [Math.abs(xLoopL + 0.52) + trW, 0.044, trW] },
    { pos: [(xLoopR + 0.52) / 2, trY, zFront], size: [Math.abs(xLoopR - 0.52) + trW, 0.044, trW] },
  ];
  for (const seg of traceSegments) {
    const m = ctx.addMesh(new THREE.BoxGeometry(...seg.size), ctx.mats.copper, seg.pos);
    m.userData.probe = {
      label: 'Closed Series AC Current Loop',
      value: `i(t) = I₀·sin(2πft) · Phase φ = ${res.phaseDeg >= 0 ? '+' : ''}${(res.phaseDeg || 0).toFixed(1)}°`,
    };
  }

  // AC ~ Source Generator Module at front center (x = 0, z = zFront)
  const srcBody = ctx.addMesh(
    new THREE.CylinderGeometry(0.42, 0.45, 0.24, 32),
    new THREE.MeshStandardMaterial({ color: '#1b2636', roughness: 0.35, metalness: 0.65 }),
    [0, 0.12, zFront]
  );
  srcBody.userData.probe = {
    label: `AC Sine Generator (${fmtHzShort(res.fHz)})`,
    value: `f / f₀ = ${(res.freqRatio || 1).toFixed(3)}× · Mode: ${res.dominantMode}`,
  };
  ctx.addMesh(new THREE.TorusGeometry(0.42, 0.028, 10, 32), ctx.mats.gold, [0, 0.24, zFront], [Math.PI / 2, 0, 0]);
  // Gold sinewave (~) emblem on top of AC Source
  const sinePts = [];
  for (let i = 0; i <= 24; i++) {
    const u = i / 24;
    sinePts.push(new THREE.Vector3(-0.2 + u * 0.4, 0.265, zFront + Math.sin(u * Math.PI * 2) * 0.11));
  }
  ctx.addMesh(
    new THREE.TubeGeometry(new THREE.CatmullRomCurve3(sinePts), 28, 0.018, 6, false),
    new THREE.MeshBasicMaterial({ color: '#6edcd8' }),
    [0, 0, 0],
    [0, 0, 0],
    false
  );
  // Gold terminal lugs on AC source
  ctx.addMesh(new THREE.BoxGeometry(0.24, 0.1, 0.26), ctx.mats.gold, [-0.52, 0.05, zFront]);
  ctx.addMesh(new THREE.BoxGeometry(0.24, 0.1, 0.26), ctx.mats.gold, [+0.52, 0.05, zFront]);

  // ENIG SMD Pads for C and L
  ctx.addMesh(new THREE.BoxGeometry(0.44, 0.05, 1.32), ctx.mats.gold, [capX - 0.88, trY, zComp]);
  ctx.addMesh(new THREE.BoxGeometry(0.44, 0.05, 1.32), ctx.mats.gold, [capX + 0.88, trY, zComp]);
  ctx.addMesh(new THREE.BoxGeometry(0.44, 0.05, 1.32), ctx.mats.gold, [indX - 0.88, trY, zComp]);
  ctx.addMesh(new THREE.BoxGeometry(0.44, 0.05, 1.32), ctx.mats.gold, [indX + 0.88, trY, zComp]);

  // ==========================================================================
  // 2. LEFT COMPONENT — ROUND CYLINDRICAL SMD ELECTROLYTIC CAPACITOR (C)
  // Authentic V-Chip Aluminum Can with clean 270° Solid Quarter-Cutaway exposing
  // concentric rolled Anode/Cathode foil layers + radial internal E-Field (#53d1cc)!
  // ==========================================================================
  const capR = 0.78;
  const capBaseH = 0.16;
  const canH = 1.28;
  const capH = capBaseH + canH;
  const capY0 = trY + 0.025;
  const capProbe = {
    label: `Cylindrical Capacitor C (${inputs.capVal} ${inputs.capUnit})`,
    value: `XC = ${fmtOhmsShort(res.xcOhms)} (−90°) · ${isCap ? 'DOMINANT (Blocks AC)' : isRes ? 'RESONANT MATCH (XC = XL)' : 'LOW IMPEDANCE (Near Short)'}`,
  };

  const termMat = new THREE.MeshStandardMaterial({ color: '#cfd8e3', roughness: 0.2, metalness: 0.92 });
  const alMat = new THREE.MeshStandardMaterial({ color: '#d4dce6', roughness: 0.22, metalness: 0.92 });
  const alInnerMatA = new THREE.MeshStandardMaterial({ color: '#eef4fa', roughness: 0.2, metalness: 0.92 });
  const alInnerMatB = new THREE.MeshStandardMaterial({ color: '#8ea8c4', roughness: 0.26, metalness: 0.88 });
  const blueCapMat = new THREE.MeshStandardMaterial({ color: '#2b6cb0', roughness: 0.35, metalness: 0.35 });

  // SMD V-Chip Black Molded Base Plate with Chamfered Cathode Corners
  const baseHalf = capR * 1.06;
  const ch = 0.22;
  const baseShape = new THREE.Shape();
  baseShape.moveTo(-baseHalf + ch, -baseHalf);
  baseShape.lineTo(baseHalf, -baseHalf);
  baseShape.lineTo(baseHalf, baseHalf);
  baseShape.lineTo(-baseHalf + ch, baseHalf);
  baseShape.lineTo(-baseHalf, baseHalf - ch);
  baseShape.lineTo(-baseHalf, -baseHalf + ch);
  baseShape.closePath();
  const baseGeo = new THREE.ExtrudeGeometry(baseShape, { depth: capBaseH, bevelEnabled: false });
  baseGeo.rotateX(-Math.PI / 2);
  const vChipBase = ctx.addMesh(
    baseGeo,
    new THREE.MeshStandardMaterial({ color: '#1b2028', roughness: 0.55, metalness: 0.12 }),
    [capX, capY0, zComp]
  );
  vChipBase.userData.probe = capProbe;

  // Left & Right Silver SMD Solder Lead Tabs connecting can to ENIG PCB pads
  const leadL = ctx.addMesh(new THREE.BoxGeometry(0.36, 0.06, 0.44), termMat, [capX - capR - 0.12, capY0 + 0.03, zComp]);
  const leadR = ctx.addMesh(new THREE.BoxGeometry(0.36, 0.06, 0.44), termMat, [capX + capR + 0.12, capY0 + 0.03, zComp]);
  leadL.userData.probe = capProbe;
  leadR.userData.probe = capProbe;

  // Helper: Solid 360° or 270° Quarter-Cutaway Annular Cylinder facing camera (+Z)!
  // After rotateX(-PI/2), 2D angle -PI/2 maps directly to +Z (towards camera).
  // Cutaway removes front quadrant [-3π/4 .. -π/4] -> keeps solid arc [-π/4 .. +5π/4] (270°)!
  const arcStart = -Math.PI * 0.25;
  const arcEnd = Math.PI * 1.25;
  const mkArcRing = (rIn, rOut, h, yBottom, mat, full360 = false) => {
    const sh = new THREE.Shape();
    if (full360) {
      sh.absarc(0, 0, rOut, 0, Math.PI * 2, false);
      if (rIn > 0.005) {
        const hole = new THREE.Path();
        hole.absarc(0, 0, rIn, 0, Math.PI * 2, true);
        sh.holes.push(hole);
      }
    } else {
      sh.absarc(0, 0, rOut, arcStart, arcEnd, false);
      if (rIn > 0.005) {
        sh.absarc(0, 0, rIn, arcEnd, arcStart, true);
      } else {
        sh.lineTo(0, 0);
      }
      sh.closePath();
    }
    const geo = new THREE.ExtrudeGeometry(sh, { depth: h, bevelEnabled: false, curveSegments: 42 });
    geo.rotateX(-Math.PI / 2);
    return ctx.addMesh(geo, mat, [capX, yBottom, zComp]);
  };

  const canY0 = capY0 + capBaseH;

  if (!ctx.cutaway) {
    // Full 360° Glossy Round Aluminum Can + Crimped Rim + Blue Polarity Band
    const fullCan = mkArcRing(0, capR, canH, canY0, alMat, true);
    fullCan.userData.probe = capProbe;
    ctx.addMesh(new THREE.TorusGeometry(capR * 0.96, 0.032, 12, 42), alMat, [capX, canY0 + canH - 0.02, zComp], [Math.PI / 2, 0, 0]);
    const stripeSh = new THREE.Shape();
    stripeSh.absarc(0, 0, capR * 0.92, Math.PI * 0.65, Math.PI * 1.35, false);
    stripeSh.closePath();
    const stripeGeo = new THREE.ExtrudeGeometry(stripeSh, { depth: 0.028, bevelEnabled: false, curveSegments: 24 });
    stripeGeo.rotateX(-Math.PI / 2);
    ctx.addMesh(stripeGeo, blueCapMat, [capX, canY0 + canH, zComp]);
  } else {
    // Solid 270° Outer Aluminum Can Wall + Top Lid + Blue Cathode Polarity Sector
    const outerShell = mkArcRing(capR - 0.075, capR, canH, canY0, alMat, false);
    outerShell.userData.probe = capProbe;
    const topLid = mkArcRing(0, capR * 0.98, 0.055, canY0 + canH - 0.055, alMat, false);
    topLid.userData.probe = capProbe;
    const stripeSh = new THREE.Shape();
    stripeSh.absarc(0, 0, capR * 0.92, Math.PI * 0.68, Math.PI * 1.24, false);
    stripeSh.lineTo(0, 0);
    stripeSh.closePath();
    const stripeGeo = new THREE.ExtrudeGeometry(stripeSh, { depth: 0.026, bevelEnabled: false, curveSegments: 22 });
    stripeGeo.rotateX(-Math.PI / 2);
    ctx.addMesh(stripeGeo, blueCapMat, [capX, canY0 + canH + 0.002, zComp]);

    // Concentric Rolled Internal Anode (+) / Cathode (-) Foil Windings (Stepped Cutaway!)
    const corePin = ctx.addMesh(
      new THREE.CylinderGeometry(0.11, 0.11, canH * 0.92, 20),
      alInnerMatA,
      [capX, canY0 + (canH * 0.92) / 2, zComp]
    );
    corePin.userData.probe = capProbe;

    const foilRadii = [0.22, 0.36, 0.50, 0.63];
    const foilHeights = [canH * 0.88, canH * 0.82, canH * 0.76, canH * 0.70];
    foilRadii.forEach((rF, idx) => {
      const stepTrim = (3 - idx) * 0.06;
      const sh = new THREE.Shape();
      sh.absarc(0, 0, rF, arcStart - stepTrim, arcEnd + stepTrim, false);
      sh.absarc(0, 0, rF - 0.026, arcEnd + stepTrim, arcStart - stepTrim, true);
      sh.closePath();
      const geo = new THREE.ExtrudeGeometry(sh, { depth: foilHeights[idx], bevelEnabled: false, curveSegments: 36 });
      geo.rotateX(-Math.PI / 2);
      const fm = ctx.addMesh(geo, idx % 2 === 0 ? alInnerMatA : alInnerMatB, [capX, canY0 + 0.02, zComp], [0, 0, 0], false);
      fm.userData.probe = capProbe;
    });

    // Glowing Concentric Dielectric Electric Field (E-Field) Slabs + Radial 3D E-Arrows!
    const eGlowMat = new THREE.MeshBasicMaterial({
      color: '#38e8e0',
      transparent: true,
      opacity: ctx.showFields ? 0.16 + 0.6 * xcDom : 0.05,
      depthWrite: false,
    });
    const eFieldArrows = [];
    const eGapPairs = [
      { rIn: 0.22, rOut: 0.33, h: canH * 0.80 },
      { rIn: 0.36, rOut: 0.47, h: canH * 0.74 },
      { rIn: 0.50, rOut: 0.60, h: canH * 0.68 },
    ];
    for (let g = 0; g < eGapPairs.length; g++) {
      const gp = eGapPairs[g];
      const eSh = new THREE.Shape();
      eSh.absarc(0, 0, gp.rOut, -Math.PI * 0.82, -Math.PI * 0.18, false);
      eSh.absarc(0, 0, gp.rIn, -Math.PI * 0.18, -Math.PI * 0.82, true);
      eSh.closePath();
      const eGeo = new THREE.ExtrudeGeometry(eSh, { depth: gp.h, bevelEnabled: false, curveSegments: 24 });
      eGeo.rotateX(-Math.PI / 2);
      const eRing = ctx.addMesh(eGeo, eGlowMat, [capX, canY0 + 0.03, zComp], [0, 0, 0], false);
      eRing.userData.probe = {
        label: 'Radial Internal Electric Field E (½CV²)',
        value: `XC = ${fmtOhmsShort(res.xcOhms)} · Voltage Drop Share ${(res.xcShare * 100).toFixed(1)}%`,
      };

      if (ctx.showFields) {
        const rMid = (gp.rIn + gp.rOut) * 0.5;
        const coneGeo = new THREE.ConeGeometry(0.026, 0.068, 8);
        const coneMat = new THREE.MeshBasicMaterial({ color: '#9cfcf7', transparent: true, opacity: 0.25 + 0.75 * xcDom });
        const azAngles = [-Math.PI * 0.68, -Math.PI * 0.5, -Math.PI * 0.32];
        const yRows = [canY0 + gp.h * 0.3, canY0 + gp.h * 0.68];
        for (const az of azAngles) {
          const rx = Math.cos(az);
          const rz = -Math.sin(az);
          const outward = g % 2 === 0;
          const dir = new THREE.Vector3(rx, 0, rz).multiplyScalar(outward ? 1 : -1).normalize();
          for (const yr of yRows) {
            const arrow = ctx.addMesh(coneGeo, coneMat, [capX + rx * rMid, yr, zComp + rz * rMid], [0, 0, 0], false);
            eFieldArrows.push({ mesh: arrow, baseDir: dir, mat: coneMat });
          }
        }
      }
    }

    ctx._xlxcE = { glowMat: eGlowMat, arrows: eFieldArrows };
  }

  // Dynamic +/- Charge Polarity Glow Indicators on Left & Right Lead Pads
  const polLMat = new THREE.MeshBasicMaterial({ color: '#53d1cc', transparent: true, opacity: 0.85 });
  const polRMat = new THREE.MeshBasicMaterial({ color: '#f87171', transparent: true, opacity: 0.85 });
  const polL = ctx.addMesh(new THREE.CylinderGeometry(0.09, 0.09, 0.035, 16), polLMat, [capX - capR - 0.14, capY0 + 0.07, zComp], [0, 0, 0], false);
  const polR = ctx.addMesh(new THREE.CylinderGeometry(0.09, 0.09, 0.035, 16), polRMat, [capX + capR + 0.14, capY0 + 0.07, zComp], [0, 0, 0], false);
  polL.userData.probe = capProbe;
  polR.userData.probe = capProbe;

  // ==========================================================================
  // 3. RIGHT COMPONENT — 3D WIREWOUND FERRITE INDUCTOR (L) + TRUE B-FIELD LOOPS!
  // 10 dense copper helical turns + translucent ferrite core + 6 closed dipolar
  // solenoidal Magnetic Flux B loops with animated 3D directional arrowheads!
  // ==========================================================================
  const indW = 1.96;
  const indH = 1.04;
  const indD = 1.1;
  const indCY = trY + 0.025 + indH / 2;
  const indProbe = {
    label: `Wirewound Inductor L (${inputs.indVal} ${inputs.indUnit})`,
    value: `XL = ${fmtOhmsShort(res.xlOhms)} (+90°) · ${isInd ? 'DOMINANT (Blocks AC)' : isRes ? 'RESONANT MATCH (XL = XC)' : 'LOW IMPEDANCE (Passes AC)'}`,
  };

  // End Flanges (Silver-Tin Solderable Terminals)
  const flW = 0.28;
  const flL = ctx.addMesh(new THREE.BoxGeometry(flW, indH, indD), termMat, [indX - indW / 2 + flW / 2, indCY, zComp]);
  const flR = ctx.addMesh(new THREE.BoxGeometry(flW, indH, indD), termMat, [indX + indW / 2 - flW / 2, indCY, zComp]);
  flL.userData.probe = indProbe;
  flR.userData.probe = indProbe;

  // Cylindrical Ferrite Core (Semi-transparent in Cutaway so inner B-flux axis glows through!)
  const coreLen = indW - flW * 2;
  const coreR = indH * 0.34;
  const coreMat = new THREE.MeshPhysicalMaterial({
    color: '#293444',
    roughness: 0.38,
    metalness: 0.25,
    transparent: ctx.cutaway,
    opacity: ctx.cutaway ? 0.52 : 0.96,
  });
  const coreCyl = ctx.addMesh(
    new THREE.CylinderGeometry(coreR, coreR, coreLen, 28),
    coreMat,
    [indX, indCY, zComp],
    [0, 0, Math.PI / 2]
  );
  coreCyl.userData.probe = indProbe;

  // Glowing Inner Core Flux Beam (shows concentrated magnetic flux Φ_B inside ferrite!)
  const innerFluxMat = new THREE.MeshBasicMaterial({
    color: '#f6c343',
    transparent: true,
    opacity: ctx.showFields ? 0.16 + 0.55 * xlDom : 0,
    depthWrite: false,
  });
  ctx.addMesh(
    new THREE.CylinderGeometry(coreR * 0.42, coreR * 0.42, coreLen * 1.06, 20),
    innerFluxMat,
    [indX, indCY, zComp],
    [0, 0, Math.PI / 2],
    false
  );

  // 10 Glossy Helical Copper Windings around Ferrite Core
  const turns = 10;
  const helixPts = [];
  const coilR = coreR + 0.085;
  for (let i = 0; i <= 200; i++) {
    const u = i / 200;
    const ang = u * turns * Math.PI * 2;
    const x = indX - coreLen * 0.46 + u * coreLen * 0.92;
    const y = indCY + Math.sin(ang) * coilR;
    const z = zComp + Math.cos(ang) * coilR;
    helixPts.push(new THREE.Vector3(x, y, z));
  }
  const coilMat = new THREE.MeshStandardMaterial({
    color: '#e5883e',
    emissive: '#f59e0b',
    emissiveIntensity: ctx.showFields ? 0.06 + 0.44 * xlDom : 0,
    roughness: 0.2,
    metalness: 0.9,
  });
  const coilMesh = ctx.addMesh(
    new THREE.TubeGeometry(new THREE.CatmullRomCurve3(helixPts), 200, 0.046, 10, false),
    coilMat,
    [0, 0, 0]
  );
  coilMesh.userData.probe = indProbe;

  // 6 True Closed Solenoidal Magnetic Flux B Loops + Animated 3D Flux Arrows!
  const bLoops = [];
  if (ctx.showFields) {
    // 6 symmetric radial planes around the X-axis of the solenoid (clearly visible from ISO, TOP, FRONT, SIDE!)
    const angles = [0, Math.PI / 3, (2 * Math.PI) / 3, Math.PI, (4 * Math.PI) / 3, (5 * Math.PI) / 3];
    const loopRadius = 0.72 + 0.24 * xlDom;
    const bBaseOp = 0.16 + 0.74 * xlDom;
    const bTubeR = 0.015 + 0.02 * xlDom;
    const arrowGeo = new THREE.ConeGeometry(0.045 + 0.025 * xlDom, 0.13, 10);

    for (let k = 0; k < angles.length; k++) {
      const a = angles[k];
      // Keep bottom loops slightly tighter so they don't clip deep below the PCB
      const rEff = Math.sin(a) < -0.35 ? loopRadius * 0.52 : loopRadius;
      const ny = Math.sin(a);
      const nz = Math.cos(a);

      const pts = [
        new THREE.Vector3(indX - 0.52, indCY, zComp),
        new THREE.Vector3(indX, indCY, zComp),
        new THREE.Vector3(indX + 0.52, indCY, zComp),
        new THREE.Vector3(indX + 1.08, indCY + ny * rEff * 0.55, zComp + nz * rEff * 0.55),
        new THREE.Vector3(indX + 0.62, indCY + ny * rEff, zComp + nz * rEff),
        new THREE.Vector3(indX - 0.62, indCY + ny * rEff, zComp + nz * rEff),
        new THREE.Vector3(indX - 1.08, indCY + ny * rEff * 0.55, zComp + nz * rEff * 0.55),
      ];
      const curve = new THREE.CatmullRomCurve3(pts, true);
      const bMat = new THREE.MeshBasicMaterial({
        color: '#f6c343',
        transparent: true,
        opacity: bBaseOp,
        depthWrite: false,
      });
      const lm = ctx.addMesh(new THREE.TubeGeometry(curve, 56, bTubeR, 8, true), bMat, [0, 0, 0], [0, 0, 0], false);
      lm.userData.probe = {
        label: 'Solenoidal Magnetic Field B (½LI²)',
        value: `XL = ${fmtOhmsShort(res.xlOhms)} · Voltage Drop Share ${(res.xlShare * 100).toFixed(1)}%`,
      };

      const aMat = new THREE.MeshBasicMaterial({ color: '#fef08a', transparent: true, opacity: bBaseOp });
      const arrow = ctx.addMesh(arrowGeo, aMat, [indX, indCY, zComp], [0, 0, 0], false);
      bLoops.push({ curve, mat: bMat, aMat, arrow, baseOp: bBaseOp, phase: k / angles.length });
    }
  }

  // ==========================================================================
  // 4. TRUE BIDIRECTIONAL AC CURRENT ARROWS AROUND CLOSED LOOP + RESONANCE ARC
  // ==========================================================================
  const loopWaypoints = [
    new THREE.Vector3(-0.55, trY + 0.055, zFront),
    new THREE.Vector3(xLoopL, trY + 0.055, zFront),
    new THREE.Vector3(xLoopL, trY + 0.055, zComp),
    new THREE.Vector3(capX - 0.96, trY + 0.055, zComp),
    new THREE.Vector3(capX + 0.96, trY + 0.055, zComp),
    new THREE.Vector3(indX - 0.96, trY + 0.055, zComp),
    new THREE.Vector3(indX + 0.96, trY + 0.055, zComp),
    new THREE.Vector3(xLoopR, trY + 0.055, zComp),
    new THREE.Vector3(xLoopR, trY + 0.055, zFront),
    new THREE.Vector3(+0.55, trY + 0.055, zFront),
  ];
  // Build piecewise linear path lengths for crisp orthogonal PCB current arrows
  const segLens = [];
  let totalLoopLen = 0;
  for (let i = 0; i < loopWaypoints.length - 1; i++) {
    const l = loopWaypoints[i].distanceTo(loopWaypoints[i + 1]);
    segLens.push(l);
    totalLoopLen += l;
  }
  const sampleLoop = (uRaw) => {
    const u = ((uRaw % 1) + 1) % 1;
    let d = u * totalLoopLen;
    for (let i = 0; i < segLens.length; i++) {
      if (d <= segLens[i] || i === segLens.length - 1) {
        const f = Math.min(1, Math.max(0, d / Math.max(segLens[i], 1e-5)));
        const p = new THREE.Vector3().lerpVectors(loopWaypoints[i], loopWaypoints[i + 1], f);
        const dir = new THREE.Vector3().subVectors(loopWaypoints[i + 1], loopWaypoints[i]).normalize();
        return { p, dir };
      }
      d -= segLens[i];
    }
    return { p: loopWaypoints[0].clone(), dir: new THREE.Vector3(1, 0, 0) };
  };

  const curArrows = [];
  if (ctx.showFields) {
    const curAmp = isRes ? 1.0 : Math.max(0.32, 1.0 / (1.0 + Math.abs(logDiff) * 0.45));
    const curGeo = new THREE.ConeGeometry(isRes ? 0.085 : 0.064, isRes ? 0.2 : 0.15, 10);
    const curMat = new THREE.MeshBasicMaterial({
      color: isRes ? '#ffffff' : isInd ? '#fde68a' : '#a7f3f0',
      transparent: true,
      opacity: 0.45 + 0.55 * curAmp,
    });
    for (let i = 0; i < 14; i++) {
      const m = ctx.addMesh(curGeo, curMat, [0, trY + 0.06, zFront], [0, 0, 0], false);
      curArrows.push({ mesh: m, baseU: i / 14, mat: curMat, curAmp });
    }
  }

  // Resonant E <-> B Energy Pendulum Arc (only at Resonance f ≈ f0!)
  let resBead = null;
  let resCurve = null;
  if (isRes && ctx.showFields) {
    const arcFl = ctx.addCurvedFieldLine(
      [
        new THREE.Vector3(capX, capY0 + capH + 0.14, zComp),
        new THREE.Vector3(0, 2.08, zComp),
        new THREE.Vector3(indX, indCY + indH / 2 + 0.14, zComp),
      ],
      '#ddbb83',
      0.85,
      0.026
    );
    if (arcFl) {
      resCurve = arcFl.curve;
      resBead = ctx.addMesh(
        new THREE.SphereGeometry(0.11, 14, 12),
        new THREE.MeshBasicMaterial({ color: '#ffffff' }),
        [0, 2.08, zComp],
        [0, 0, 0],
        false
      );
    }
  }

  // ==========================================================================
  // 5. CRISP NON-OCCLUDING CAD TAGS (Positioned Cleanly Outside Components!)
  // ==========================================================================
  addTag([capX, capY0 + capH + 0.52, zComp - 0.55], `C · XC = ${fmtOhmsShort(res.xcOhms)}`, '#6edcd8', 1.48);
  addTag([indX, indCY + indH / 2 + 0.56, zComp - 0.55], `L · XL = ${fmtOhmsShort(res.xlOhms)}`, '#f6c343', 1.48);
  addTag([0, 0.52, zFront + 0.52], `AC ~ ${fmtHzShort(res.fHz)}`, '#d8e3ee', 1.28);

  // ==========================================================================
  // 6. PHYSICALLY ACCURATE 90° QUADRATURE ANIMATION:
  //    i(t) = I0·sin(wt)  <->  B-field ~ sin(wt)  <->  E-field ~ cos(wt)!
  // ==========================================================================
  const upVec = new THREE.Vector3(0, 1, 0);
  ctx.addAnimator((t) => {
    const omega = isRes ? 3.8 : 2.3;
    const s = Math.sin(t * omega);   // Current i(t) and Magnetic Field B(t)
    const c = Math.cos(t * omega);   // Capacitor Voltage V_C(t) and Electric Field E(t)
    const absS = Math.abs(s);
    const absC = Math.abs(c);

    // Capacitor internal radial E-field & +/- charge polarity oscillation (in phase with cos(wt))
    if (ctx._xlxcE && ctx.showFields) {
      ctx._xlxcE.glowMat.opacity = (0.08 + 0.62 * xcDom) * (0.2 + 0.8 * absC);
      const eSign = c >= 0 ? 1 : -1;
      for (const a of ctx._xlxcE.arrows) {
        a.mesh.quaternion.setFromUnitVectors(upVec, a.baseDir.clone().multiplyScalar(eSign));
        a.mat.opacity = (0.18 + 0.78 * xcDom) * (0.15 + 0.85 * absC);
      }
    }
    polLMat.color.set(c >= 0 ? '#53d1cc' : '#f87171');
    polRMat.color.set(c >= 0 ? '#f87171' : '#53d1cc');
    polLMat.opacity = (0.25 + 0.75 * absC) * xcDom;
    polRMat.opacity = (0.25 + 0.75 * absC) * xcDom;

    // Inductor magnetic flux B loops + directional arrowheads (in phase with sin(wt)!)
    if (ctx.showFields) {
      innerFluxMat.opacity = (0.08 + 0.56 * xlDom) * (0.18 + 0.82 * absS);
      coilMat.emissiveIntensity = (0.04 + 0.46 * xlDom) * (0.2 + 0.8 * absS);
      const bDir = s >= 0 ? 1 : -1;
      for (const bl of bLoops) {
        const op = bl.baseOp * (0.2 + 0.8 * absS);
        bl.mat.opacity = op;
        bl.aMat.opacity = Math.min(1, op * 1.25);
        const u = ((bl.phase + t * 0.24 * bDir) % 1 + 1) % 1;
        const pos = bl.curve.getPointAt(u);
        const tan = bl.curve.getTangentAt(u).multiplyScalar(bDir).normalize();
        bl.arrow.position.copy(pos);
        bl.arrow.quaternion.setFromUnitVectors(upVec, tan);
      }
    }

    // Bidirectional AC current arrows oscillating along closed loop (i(t) ~ sin(wt)!)
    const swing = 0.045 * (isRes ? 1.5 : 1.0) * (1 - c); // Integral of sin(wt) -> true AC charge displacement!
    const iSign = s >= 0 ? 1 : -1;
    for (const ca of curArrows) {
      const { p, dir } = sampleLoop(ca.baseU + swing);
      ca.mesh.position.copy(p);
      ca.mesh.quaternion.setFromUnitVectors(upVec, dir.clone().multiplyScalar(iSign));
      ca.mat.opacity = (0.18 + 0.82 * absS) * (0.45 + 0.55 * ca.curAmp);
    }

    // Resonant energy exchange bead (shuttles C <-> L at f0)
    if (resBead && resCurve) {
      const u = 0.5 + 0.5 * s;
      resBead.position.copy(resCurve.getPointAt(u));
    }
  });

  // Clean horizontal studio isometric angle: C cleanly on LEFT, L cleanly on RIGHT, AC Source in FRONT!
  return { pos: [0.35, 3.65, 6.45], target: [0, 0.42, 0.15] };
}
