import * as THREE from 'three';

function fmtFreqTag(val, unit) {
  const n = Number(val);
  if (!Number.isFinite(n)) return `— ${unit}`;
  return `${Number(n.toFixed(3))} ${unit}`;
}

/**
 * Dedicated 3D CAD Scene for Module 16: PPM-XTAL Calculator
 * Authentic Pierce Oscillator PCB Assembly:
 *  - Dark satin RF PCB (#113a27) with visible internal copper GND reference plane
 *  - Continuous ENIG GND Guard Ring + 10 stitched GND Vias surrounding XTAL island
 *  - 4-Pin SMD Ceramic Quartz Crystal Y1 (3225/5032) with solid 270° L-cutaway metallic lid:
 *      • AT-Cut horizontal SiO2 quartz plate with Au keyhole electrodes & thickness-shear oscillation
 *      • Automatic 32.768 kHz Tuning-Fork resonator geometry when nominalHz < 100 kHz!
 *  - Dual SMD 0603 C0G/NP0 Load Capacitors C1 & C2 connected from XTAL_IN / XTAL_OUT to GND Vias
 *  - MCU Pierce Oscillator IC edge block (XTAL_IN / GND / XTAL_OUT pins) with symmetric copper traces
 *  - Physically accurate Fields: Piezo E-field inside quartz, 180° Pierce clock pulses, and vertical
 *    Trace-to-GND stray capacitance (C_stray) field columns linking XTAL traces to the GND plane!
 */
export function buildPpmXtalScene(ctx, inputs, res) {
  const addTag = (pos, text, color = '#eceae4', scale = 1.35) => {
    if (typeof ctx.addCadTag === 'function') ctx.addCadTag(pos, text, color, scale);
  };

  const statusColor =
    res.status === 'critical' ? '#f87171' : res.status === 'warn' ? '#fbbf24' : '#53d1cc';

  const isTuningFork = Boolean(res.isTuningFork);
  const strayExcess = Boolean(res.strayExceedsCL);
  const c1Val = res.requiredLoadCapPf ?? 30;
  const e24Val = res.nearestE24Pf ?? 30;
  const strayPf = res.strayCapPf ?? 3;

  // ==========================================================================
  // 1. DARK RF PCB SUBSTRATE + VISIBLE INTERNAL GND PLANE + GND GUARD RING
  // ==========================================================================
  const pcbW = 7.6;
  const pcbD = 5.6;
  const pcbTopH = 0.2;
  const pcbBotH = 0.22;

  const maskMat = new THREE.MeshStandardMaterial({
    color: '#113a27',
    roughness: 0.56,
    metalness: 0.08,
  });
  const coreSubMat = new THREE.MeshStandardMaterial({
    color: '#1e2c26',
    roughness: 0.65,
    metalness: 0.04,
  });
  const gndPlaneMat = new THREE.MeshStandardMaterial({
    color: '#b86c32',
    roughness: 0.34,
    metalness: 0.85,
  });
  const traceCuMat = new THREE.MeshStandardMaterial({
    color: '#d98845',
    roughness: 0.26,
    metalness: 0.88,
  });
  const guardGoldMat = new THREE.MeshStandardMaterial({
    color: '#d8b45c',
    roughness: 0.28,
    metalness: 0.9,
  });
  const solderSilverMat = new THREE.MeshStandardMaterial({
    color: '#cfd8e3',
    roughness: 0.22,
    metalness: 0.92,
  });

  // Top prepreg + soldermask layer (y: -0.20 .. 0.0)
  const pcbTop = ctx.addMesh(new THREE.BoxGeometry(pcbW, pcbTopH, pcbD), maskMat, [0, -pcbTopH / 2, 0]);
  pcbTop.userData.probe = {
    label: 'RF PCB Top Layer & Prepreg',
    value: `C_stray = ${strayPf.toFixed(1)} pF · Short symmetric XTAL traces over GND reference`,
  };

  // Visible Internal Solid Copper GND Reference Plane (y: -0.235 .. -0.20)
  const gndPlane = ctx.addMesh(
    new THREE.BoxGeometry(pcbW + 0.02, 0.036, pcbD + 0.02),
    gndPlaneMat,
    [0, -pcbTopH - 0.018, 0]
  );
  gndPlane.userData.probe = {
    label: 'Internal Reference GND Plane (Layer 2)',
    value: `Return path for C1/C2 & source of trace-to-GND C_stray (${strayPf.toFixed(1)} pF)`,
  };

  // Lower FR-4 Core (y: -0.46 .. -0.236)
  ctx.addMesh(new THREE.BoxGeometry(pcbW, pcbBotH, pcbD), coreSubMat, [0, -pcbTopH - 0.036 - pcbBotH / 2, 0]);

  const trY = 0.018;

  // GND Guard Ring surrounding Y1 + C1 + C2 (open at front only for MCU XTAL_IN/OUT entry)
  const guardProbe = {
    label: 'GND Guard Ring & Stitching Vias',
    value: 'Shields high-impedance XTAL_IN / XTAL_OUT island from EMI & digital crosstalk',
  };
  const grW = 6.7;
  const grZBack = -2.25;
  const grZFront = 1.48;
  const grBarT = 0.14;

  // Back, Left, Right guard rails + front wing segments leaving central corridor for XTAL traces
  const grMeshes = [
    ctx.addMesh(new THREE.BoxGeometry(grW, 0.024, grBarT), guardGoldMat, [0, trY, grZBack]),
    ctx.addMesh(new THREE.BoxGeometry(grBarT, 0.024, grZFront - grZBack), guardGoldMat, [-grW / 2, trY, (grZBack + grZFront) / 2]),
    ctx.addMesh(new THREE.BoxGeometry(grBarT, 0.024, grZFront - grZBack), guardGoldMat, [+grW / 2, trY, (grZBack + grZFront) / 2]),
    ctx.addMesh(new THREE.BoxGeometry(2.05, 0.024, grBarT), guardGoldMat, [-grW / 2 + 1.02, trY, grZFront]),
    ctx.addMesh(new THREE.BoxGeometry(2.05, 0.024, grBarT), guardGoldMat, [+grW / 2 - 1.02, trY, grZFront]),
  ];
  grMeshes.forEach((m) => {
    m.userData.probe = guardProbe;
  });

  // 10 Stitched GND Vias around Guard Ring
  const viaCoords = [
    [-3.35, -2.25], [-1.7, -2.25], [0, -2.25], [1.7, -2.25], [3.35, -2.25],
    [-3.35, -0.55], [3.35, -0.55],
    [-3.35, 1.48], [3.35, 1.48],
    [-1.45, 1.48], [1.45, 1.48],
  ];
  const viaPadGeo = new THREE.CylinderGeometry(0.11, 0.11, 0.032, 16);
  const viaHoleGeo = new THREE.CylinderGeometry(0.052, 0.052, 0.04, 12);
  const darkHoleMat = new THREE.MeshBasicMaterial({ color: '#05080c' });
  for (const [vx, vz] of viaCoords) {
    const vp = ctx.addMesh(viaPadGeo, ctx.mats.gold, [vx, trY + 0.004, vz], [0, 0, 0], false);
    vp.userData.probe = guardProbe;
    ctx.addMesh(viaHoleGeo, darkHoleMat, [vx, trY + 0.008, vz], [0, 0, 0], false);
  }

  // ==========================================================================
  // 2. SYMMETRIC PIERCE OSCILLATOR COPPER ROUTING (MCU <-> Y1 <-> C1 & C2)
  // ==========================================================================
  const xtalZ = -0.35;
  const capX = 2.42;
  const capZ = 0.55;
  const mcuZ = 2.25;
  const padX = 1.24;
  const padZFront = xtalZ + 0.78; // +0.43
  const padZBack = xtalZ - 0.78;  // -1.13

  const traceProbeL = {
    label: 'XTAL_IN Trace (Oscillator Input)',
    value: `Connects MCU XTAL_IN ↔ Y1 Pin 1 ↔ C1 (${c1Val.toFixed(1)} pF) · Keep short & matched`,
  };
  const traceProbeR = {
    label: 'XTAL_OUT Trace (Oscillator Drive)',
    value: `Connects MCU XTAL_OUT ↔ Y1 Pin 3 ↔ C2 (${c1Val.toFixed(1)} pF) · 180° inverted from XTAL_IN`,
  };

  // Left trace (XTAL_IN): MCU pin (-0.65, 1.85) -> corner (-0.65, 0.55) -> Y1 pad (-1.24, 0.43) -> C1 inner pad (-2.02, 0.55)
  const addTraceSeg = (x1, z1, x2, z2, w, probe) => {
    const dx = x2 - x1;
    const dz = z2 - z1;
    const len = Math.hypot(dx, dz);
    const m = ctx.addMesh(
      new THREE.BoxGeometry(len + w * 0.65, 0.032, w),
      traceCuMat,
      [(x1 + x2) / 2, trY + 0.004, (z1 + z2) / 2],
      [0, -Math.atan2(dz, dx), 0]
    );
    m.userData.probe = probe;
    return m;
  };

  addTraceSeg(-0.62, mcuZ - 0.4, -0.62, 0.55, 0.16, traceProbeL);
  addTraceSeg(-0.62, 0.55, -capX + 0.4, capZ, 0.16, traceProbeL);
  addTraceSeg(-padX, 0.55, -padX, padZFront, 0.18, traceProbeL);

  addTraceSeg(+0.62, mcuZ - 0.4, +0.62, 0.55, 0.16, traceProbeR);
  addTraceSeg(+0.62, 0.55, +capX - 0.4, capZ, 0.16, traceProbeR);
  addTraceSeg(+padX, 0.55, +padX, padZFront, 0.18, traceProbeR);

  // Back GND pads of Y1 tied directly into Guard Ring back rail
  addTraceSeg(-padX, padZBack, -padX, grZBack, 0.22, guardProbe);
  addTraceSeg(+padX, padZBack, +padX, grZBack, 0.22, guardProbe);

  // Outer GND pads of C1 & C2 tied straight into Guard Ring side rails
  addTraceSeg(-capX - 0.4, capZ, -grW / 2, capZ, 0.26, guardProbe);
  addTraceSeg(+capX + 0.4, capZ, +grW / 2, capZ, 0.26, guardProbe);
  // Dedicated GND vias right beside C1 & C2 ground pads
  for (const gx of [-3.12, +3.12]) {
    const vp = ctx.addMesh(viaPadGeo, ctx.mats.gold, [gx, trY + 0.005, capZ], [0, 0, 0], false);
    vp.userData.probe = guardProbe;
    ctx.addMesh(viaHoleGeo, darkHoleMat, [gx, trY + 0.009, capZ], [0, 0, 0], false);
  }

  // ==========================================================================
  // 3. CENTER: 4-PIN SMD QUARTZ CRYSTAL RESONATOR Y1 (Solid 270° L-Cutaway!)
  // ==========================================================================
  const pkgW = 3.04;
  const pkgD = 2.08;
  const baseH = 0.28;
  const wallH = 0.56;
  const lidT = 0.075;
  const pkgY0 = trY + 0.02;

  const pkgProbe = {
    label: `SMD Quartz Crystal Y1 (${fmtFreqTag(res.nominalFreq, res.freqUnit)})`,
    value: `±${res.totalPpm.toFixed(1)} ppm (±${res.deltaFreqTotalHz.toFixed(1)} Hz) · CL = ${res.loadCapPf} pF · ${isTuningFork ? 'Tuning-Fork Mode' : 'AT-Cut Shear Mode'}`,
  };
  const quartzProbe = {
    label: isTuningFork ? '32.768 kHz Quartz Tuning Fork (Flexural)' : 'AT-Cut SiO₂ Quartz Blank (Thickness-Shear)',
    value: `f₀ = ${fmtFreqTag(res.nominalFreq, res.freqUnit)} · Span ${res.peakToPeakHz.toFixed(1)} Hz · Period ${res.periodNs.toFixed(3)} ns`,
  };

  // 4 ENIG PCB Solder Pads under Y1
  for (const sx of [-padX, padX]) {
    for (const sz of [padZBack, padZFront]) {
      const p = ctx.addMesh(new THREE.BoxGeometry(0.72, 0.045, 0.56), ctx.mats.gold, [sx, trY + 0.01, sz]);
      p.userData.probe = pkgProbe;
    }
  }

  // Ceramic Alumina Base + Recessed Cavity + Corner Gold Castellations
  const ceramicBaseMat = new THREE.MeshStandardMaterial({ color: '#272d38', roughness: 0.48, metalness: 0.12 });
  const baseBottom = ctx.addMesh(
    new THREE.BoxGeometry(pkgW, baseH * 0.55, pkgD),
    ceramicBaseMat,
    [0, pkgY0 + baseH * 0.275, xtalZ]
  );
  baseBottom.userData.probe = pkgProbe;

  // Gold Corner Castellations (4 corners of ceramic package)
  for (const sx of [-1, 1]) {
    for (const sz of [-1, 1]) {
      ctx.addMesh(
        new THREE.CylinderGeometry(0.11, 0.11, baseH * 0.92, 12),
        ctx.mats.gold,
        [sx * (pkgW / 2 - 0.02), pkgY0 + baseH * 0.46, xtalZ + sz * (pkgD / 2 - 0.02)],
        [0, 0, 0],
        false
      );
    }
  }

  // Ceramic Rim Walls + Au-Sn Seam Seal Ring (Cutaway opens front-right 90° bay!)
  const rimT = 0.22;
  const rimY = pkgY0 + baseH * 0.55;
  const rimH = baseH * 0.45;
  const sealMat = new THREE.MeshStandardMaterial({ color: '#e5c158', roughness: 0.22, metalness: 0.94 });

  if (!ctx.cutaway) {
    // Intact full ceramic rim & seam ring
    ctx.addMesh(new THREE.BoxGeometry(pkgW, rimH, rimT), ceramicBaseMat, [0, rimY + rimH / 2, xtalZ - pkgD / 2 + rimT / 2]);
    ctx.addMesh(new THREE.BoxGeometry(pkgW, rimH, rimT), ceramicBaseMat, [0, rimY + rimH / 2, xtalZ + pkgD / 2 - rimT / 2]);
    ctx.addMesh(new THREE.BoxGeometry(rimT, rimH, pkgD - rimT * 2), ceramicBaseMat, [-pkgW / 2 + rimT / 2, rimY + rimH / 2, xtalZ]);
    ctx.addMesh(new THREE.BoxGeometry(rimT, rimH, pkgD - rimT * 2), ceramicBaseMat, [+pkgW / 2 - rimT / 2, rimY + rimH / 2, xtalZ]);
  } else {
    // Rear & Left ceramic rim intact, Front-Right low plinth so internal quartz blank is 100% unobstructed!
    ctx.addMesh(new THREE.BoxGeometry(pkgW, rimH, rimT), ceramicBaseMat, [0, rimY + rimH / 2, xtalZ - pkgD / 2 + rimT / 2]);
    ctx.addMesh(new THREE.BoxGeometry(rimT, rimH, pkgD - rimT), ceramicBaseMat, [-pkgW / 2 + rimT / 2, rimY + rimH / 2, xtalZ + rimT / 2]);
    ctx.addMesh(new THREE.BoxGeometry(pkgW * 0.34, rimH, rimT), ceramicBaseMat, [-pkgW * 0.33, rimY + rimH / 2, xtalZ + pkgD / 2 - rimT / 2]);
  }

  // Hermetic Metallic Kovar/Ni Lid (Solid Full Lid OR Clean Solid 270° L-Cutaway Lid — ZERO hollow boxes!)
  const lidY0 = pkgY0 + baseH;
  const lidMat = new THREE.MeshStandardMaterial({ color: '#cfd8e3', roughness: 0.22, metalness: 0.92 });
  const lidWallT = 0.14;

  if (!ctx.cutaway) {
    // Full hermetic gold seam ring + solid metallic lid + chamfered top cap + Pin 1 index dot
    ctx.addMesh(new THREE.BoxGeometry(pkgW * 0.98, 0.04, pkgD * 0.98), sealMat, [0, lidY0 + 0.02, xtalZ]);
    const fullLid = ctx.addMesh(
      new THREE.BoxGeometry(pkgW * 0.94, wallH, pkgD * 0.94),
      lidMat,
      [0, lidY0 + 0.04 + wallH / 2, xtalZ]
    );
    fullLid.userData.probe = pkgProbe;
    // Beveled top crown + Pin 1 laser dot
    ctx.addMesh(new THREE.BoxGeometry(pkgW * 0.88, 0.05, pkgD * 0.88), lidMat, [0, lidY0 + 0.04 + wallH + 0.025, xtalZ]);
    ctx.addMesh(
      new THREE.CylinderGeometry(0.11, 0.11, 0.02, 16),
      new THREE.MeshBasicMaterial({ color: '#53d1cc' }),
      [-pkgW * 0.34, lidY0 + 0.04 + wallH + 0.055, xtalZ + pkgD * 0.3],
      [0, 0, 0],
      false
    );
  } else {
    // Clean Solid L-Shaped 270° Cutaway Lid (Rear half + Left wing intact; Front-Right bay fully open to camera!)
    const lw = pkgW * 0.94;
    const ld = pkgD * 0.94;
    const halfW = lw / 2;
    const halfD = ld / 2;

    // Gold Au-Sn Seam Seal Ring along intact back & left edges
    ctx.addMesh(new THREE.BoxGeometry(lw, 0.042, 0.16), sealMat, [0, lidY0 + 0.021, xtalZ - halfD + 0.08]);
    ctx.addMesh(new THREE.BoxGeometry(0.16, 0.042, ld), sealMat, [-halfW + 0.08, lidY0 + 0.021, xtalZ]);

    // Back metallic lid wall
    const backWall = ctx.addMesh(
      new THREE.BoxGeometry(lw, wallH, lidWallT),
      lidMat,
      [0, lidY0 + 0.04 + wallH / 2, xtalZ - halfD + lidWallT / 2]
    );
    backWall.userData.probe = pkgProbe;

    // Left metallic lid wall
    const leftWall = ctx.addMesh(
      new THREE.BoxGeometry(lidWallT, wallH, ld),
      lidMat,
      [-halfW + lidWallT / 2, lidY0 + 0.04 + wallH / 2, xtalZ]
    );
    leftWall.userData.probe = pkgProbe;

    // Partial Right-Back corner wall for structural solidity
    ctx.addMesh(
      new THREE.BoxGeometry(lidWallT, wallH, ld * 0.36),
      lidMat,
      [+halfW - lidWallT / 2, lidY0 + 0.04 + wallH / 2, xtalZ - halfD + ld * 0.18]
    );

    // Solid L-Shaped Top Roof (ExtrudeGeometry covers back strip + left strip, leaving big front-right viewing window!)
    const roofShape = new THREE.Shape();
    roofShape.moveTo(-halfW, -halfD);
    roofShape.lineTo(+halfW, -halfD);
    roofShape.lineTo(+halfW, -halfD + ld * 0.36);
    roofShape.lineTo(-halfW + lw * 0.34, -halfD + ld * 0.36);
    roofShape.lineTo(-halfW + lw * 0.34, +halfD);
    roofShape.lineTo(-halfW, +halfD);
    roofShape.closePath();
    const roofGeo = new THREE.ExtrudeGeometry(roofShape, { depth: lidT, bevelEnabled: false });
    roofGeo.rotateX(Math.PI / 2); // maps 2D (x, y) -> (x, 0, y) cleanly!
    const roofMesh = ctx.addMesh(roofGeo, lidMat, [0, lidY0 + 0.04 + wallH + lidT, xtalZ]);
    roofMesh.userData.probe = pkgProbe;
  }

  // ==========================================================================
  // 4. INTERNAL VIBRATING QUARTZ RESONATOR (AT-Cut Plate OR 32.768 kHz Fork!)
  // ==========================================================================
  const cavityFloorY = pkgY0 + baseH * 0.55;
  const quartzY = cavityFloorY + 0.24;

  // Two Conductive Silver-Epoxy Mounting Pedestals on Left Side (Cantilever Mount)
  const agEpoxyMat = new THREE.MeshStandardMaterial({ color: '#b4c2d1', roughness: 0.3, metalness: 0.85 });
  for (const dz of [-0.36, 0.36]) {
    const ped = ctx.addMesh(
      new THREE.CylinderGeometry(0.14, 0.18, 0.22, 14),
      agEpoxyMat,
      [-0.86, cavityFloorY + 0.11, xtalZ + dz]
    );
    ped.userData.probe = {
      label: 'Conductive Ag-Epoxy Mounts',
      value: 'Mechanically suspends quartz blank & routes XTAL_IN / XTAL_OUT to electrodes',
    };
  }

  // Quartz SiO2 crystalline material
  const quartzMat = new THREE.MeshPhysicalMaterial({
    color: '#bae6fd',
    roughness: 0.08,
    metalness: 0.05,
    transmission: 0.45,
    transparent: true,
    opacity: 0.86,
    emissive: '#38bdf8',
    emissiveIntensity: 0.12,
  });
  const auElecMat = new THREE.MeshStandardMaterial({
    color: '#f5c542',
    roughness: 0.16,
    metalness: 0.96,
    emissive: '#b45309',
    emissiveIntensity: 0.12,
  });

  // Animated handles
  let qTopHalf = null;
  let qBotHalf = null;
  let forkTineA = null;
  let forkTineB = null;
  const piezoArrows = [];
  let piezoGlowMat = null;

  if (!isTuningFork) {
    // --- HORIZONTAL AT-CUT QUARTZ PLATE (Thickness-Shear Mode!) ---
    const qW = 2.04;
    const qD = 1.18;
    const qH = 0.11;

    // Split crystal into lower & upper shear halves so thickness-shear displacement is genuinely visible!
    qBotHalf = new THREE.Group();
    qBotHalf.position.set(0.06, quartzY - qH * 0.25, xtalZ);
    const botPlate = new THREE.Mesh(new THREE.BoxGeometry(qW, qH * 0.5, qD), quartzMat);
    botPlate.userData.probe = quartzProbe;
    const botElec = new THREE.Mesh(new THREE.CylinderGeometry(0.46, 0.46, 0.022, 28), auElecMat);
    botElec.position.set(0.14, -qH * 0.26, 0);
    botElec.userData.probe = quartzProbe;
    const botTab = new THREE.Mesh(new THREE.BoxGeometry(0.95, 0.018, 0.16), auElecMat);
    botTab.position.set(-0.42, -qH * 0.26, -0.34);
    botTab.rotation.y = -0.32;
    qBotHalf.add(botPlate, botElec, botTab);
    ctx.root.add(qBotHalf);

    qTopHalf = new THREE.Group();
    qTopHalf.position.set(0.06, quartzY + qH * 0.25, xtalZ);
    const topPlate = new THREE.Mesh(new THREE.BoxGeometry(qW, qH * 0.5, qD), quartzMat);
    topPlate.userData.probe = quartzProbe;
    const topElec = new THREE.Mesh(new THREE.CylinderGeometry(0.46, 0.46, 0.024, 28), auElecMat);
    topElec.position.set(0.14, +qH * 0.26, 0);
    topElec.userData.probe = quartzProbe;
    const topTab = new THREE.Mesh(new THREE.BoxGeometry(0.95, 0.018, 0.16), auElecMat);
    topTab.position.set(-0.42, +qH * 0.26, +0.34);
    topTab.rotation.y = +0.32;
    qTopHalf.add(topPlate, topElec, topTab);
    ctx.root.add(qTopHalf);

    // Piezoelectric Shear Field & Vertical E-Field Vectors inside the Quartz Blank (when Fields ON!)
    if (ctx.showFields) {
      piezoGlowMat = new THREE.MeshBasicMaterial({
        color: '#38e8e0',
        transparent: true,
        opacity: 0.45,
        depthWrite: false,
      });
      const piezoHalo = ctx.addMesh(
        new THREE.CylinderGeometry(0.52, 0.52, 0.14, 28),
        piezoGlowMat,
        [0.2, quartzY, xtalZ],
        [0, 0, 0],
        false
      );
      piezoHalo.userData.probe = {
        label: 'Piezoelectric Shear E-Field',
        value: `Thickness-shear standing acoustic wave @ ${fmtFreqTag(res.nominalFreq, res.freqUnit)}`,
      };

      // Ring of crisp 3D E-field arrows above top electrode showing alternating piezoelectric polarization
      const arrowGeo = new THREE.ConeGeometry(0.036, 0.11, 8);
      const arrowMat = new THREE.MeshBasicMaterial({ color: '#8efcf5', transparent: true, opacity: 0.85 });
      for (let i = 0; i < 6; i++) {
        const ang = (i / 6) * Math.PI * 2;
        const ax = 0.2 + Math.cos(ang) * 0.34;
        const az = xtalZ + Math.sin(ang) * 0.34;
        const aMesh = ctx.addMesh(arrowGeo, arrowMat, [ax, quartzY + 0.17, az], [0, 0, 0], false);
        piezoArrows.push({ mesh: aMesh, mat: arrowMat, baseY: quartzY + 0.17 });
      }
    }
  } else {
    // --- 32.768 kHz QUARTZ TUNING FORK (Flexural Mode!) ---
    const baseStem = ctx.addMesh(new THREE.BoxGeometry(0.68, 0.1, 0.72), quartzMat, [-0.56, quartzY, xtalZ]);
    baseStem.userData.probe = quartzProbe;
    ctx.addMesh(new THREE.BoxGeometry(0.56, 0.115, 0.56), auElecMat, [-0.56, quartzY, xtalZ], [0, 0, 0], false);

    forkTineA = new THREE.Group();
    forkTineA.position.set(-0.24, quartzY, xtalZ - 0.24);
    const tA = new THREE.Mesh(new THREE.BoxGeometry(1.36, 0.1, 0.2), quartzMat);
    tA.position.x = 0.68;
    tA.userData.probe = quartzProbe;
    const tAE = new THREE.Mesh(new THREE.BoxGeometry(1.05, 0.115, 0.13), auElecMat);
    tAE.position.x = 0.56;
    forkTineA.add(tA, tAE);
    ctx.root.add(forkTineA);

    forkTineB = new THREE.Group();
    forkTineB.position.set(-0.24, quartzY, xtalZ + 0.24);
    const tB = new THREE.Mesh(new THREE.BoxGeometry(1.36, 0.1, 0.2), quartzMat);
    tB.position.x = 0.68;
    tB.userData.probe = quartzProbe;
    const tBE = new THREE.Mesh(new THREE.BoxGeometry(1.05, 0.115, 0.13), auElecMat);
    tBE.position.x = 0.56;
    forkTineB.add(tB, tBE);
    ctx.root.add(forkTineB);

    if (ctx.showFields) {
      piezoGlowMat = new THREE.MeshBasicMaterial({
        color: '#38e8e0',
        transparent: true,
        opacity: 0.45,
        depthWrite: false,
      });
      ctx.addMesh(new THREE.BoxGeometry(1.25, 0.09, 0.22), piezoGlowMat, [0.42, quartzY, xtalZ], [0, 0, 0], false);
    }
  }

  // ==========================================================================
  // 5. DUAL SMD 0603 C0G/NP0 LOAD CAPACITORS C1 & C2 (C1 = C2 = 2*(CL-Cstray))
  // ==========================================================================
  const c0gMat = new THREE.MeshStandardMaterial({
    color: strayExcess ? '#7f1d1d' : '#cfa06e',
    roughness: 0.4,
    metalness: 0.06,
    transparent: strayExcess,
    opacity: strayExcess ? 0.5 : 1.0,
  });

  const buildLoadCap = (xPos, name, sideSign) => {
    const capProbe = {
      label: `Load Capacitor ${name} (0603 C0G/NP0)`,
      value: strayExcess
        ? `DNP ERROR! C_stray (${strayPf} pF) ≥ CL (${res.loadCapPf} pF)`
        : `${c1Val.toFixed(1)} pF ideal · Nearest E24: ${e24Val} pF (CL_act = ${res.actualClPf.toFixed(1)} pF)`,
    };
    const w = 0.94;
    const h = 0.42;
    const d = 0.52;
    const y0 = trY + 0.02;

    // Two ENIG solder pads
    ctx.addMesh(new THREE.BoxGeometry(0.32, 0.04, 0.62), ctx.mats.gold, [xPos - 0.36, trY + 0.01, capZ]);
    ctx.addMesh(new THREE.BoxGeometry(0.32, 0.04, 0.62), ctx.mats.gold, [xPos + 0.36, trY + 0.01, capZ]);

    // C0G Ceramic Body + Silver-Tin End Terminations
    const body = ctx.addMesh(new THREE.BoxGeometry(w * 0.58, h, d), c0gMat, [xPos, y0 + h / 2, capZ]);
    body.userData.probe = capProbe;
    const endL = ctx.addMesh(new THREE.BoxGeometry(w * 0.22, h * 1.02, d * 1.02), solderSilverMat, [xPos - w * 0.39, y0 + h / 2, capZ]);
    const endR = ctx.addMesh(new THREE.BoxGeometry(w * 0.22, h * 1.02, d * 1.02), solderSilverMat, [xPos + w * 0.39, y0 + h / 2, capZ]);
    endL.userData.probe = capProbe;
    endR.userData.probe = capProbe;

    // Subtle glowing capacitive energy band on top of C1/C2 when Fields ON
    let glowMat = null;
    if (ctx.showFields && !strayExcess) {
      glowMat = new THREE.MeshBasicMaterial({
        color: '#f6c343',
        transparent: true,
        opacity: 0.42,
        depthWrite: false,
      });
      ctx.addMesh(new THREE.BoxGeometry(w * 0.52, 0.04, d * 0.85), glowMat, [xPos, y0 + h + 0.025, capZ], [0, 0, 0], false);
    }

    // Small polarity/label offset check
    addTag(
      [xPos + sideSign * 0.12, y0 + h + 0.34, capZ + 0.18],
      strayExcess ? `${name}: DNP!` : `${name} = ${c1Val.toFixed(1)} pF`,
      strayExcess ? '#f87171' : '#f6c343',
      1.18
    );
    return glowMat;
  };

  const c1GlowMat = buildLoadCap(-capX, 'C1', -1);
  const c2GlowMat = buildLoadCap(+capX, 'C2', +1);

  // ==========================================================================
  // 6. FRONT EDGE: MCU PIERCE OSCILLATOR IC BLOCK (XTAL_IN / GND / XTAL_OUT)
  // ==========================================================================
  const mcuProbe = {
    label: 'MCU Pierce Oscillator Block (IC1)',
    value: `Internal inverting amplifier (180° phase) · Tank Y1+C1+C2 provides remaining 180°`,
  };
  const mcuMat = new THREE.MeshStandardMaterial({ color: '#171d26', roughness: 0.55, metalness: 0.18 });
  const mcuBody = ctx.addMesh(new THREE.BoxGeometry(2.35, 0.46, 0.92), mcuMat, [0, trY + 0.24, mcuZ + 0.1]);
  mcuBody.userData.probe = mcuProbe;

  // Metallic QFN/Gull-Wing leads on MCU back edge facing Y1
  for (const [lx, isGnd] of [[-0.62, false], [0, true], [+0.62, false]]) {
    const lead = ctx.addMesh(
      new THREE.BoxGeometry(0.18, 0.12, 0.28),
      isGnd ? ctx.mats.gold : solderSilverMat,
      [lx, trY + 0.06, mcuZ - 0.42]
    );
    lead.userData.probe = mcuProbe;
  }
  // Subtle inverter triangle emblem on top of MCU package
  const invShape = new THREE.Shape();
  invShape.moveTo(-0.24, -0.16);
  invShape.lineTo(+0.18, 0);
  invShape.lineTo(-0.24, +0.16);
  invShape.closePath();
  const invGeo = new THREE.ExtrudeGeometry(invShape, { depth: 0.015, bevelEnabled: false });
  invGeo.rotateX(Math.PI / 2);
  ctx.addMesh(invGeo, new THREE.MeshBasicMaterial({ color: '#6edcd8' }), [0, trY + 0.48, mcuZ + 0.1], [0, 0, 0], false);
  ctx.addMesh(new THREE.TorusGeometry(0.05, 0.014, 8, 16), new THREE.MeshBasicMaterial({ color: '#6edcd8' }), [0.25, trY + 0.48, mcuZ + 0.1], [Math.PI / 2, 0, 0], false);

  // ==========================================================================
  // 7. FIELDS: 180° CLOCK PULSES + VERTICAL TRACE-TO-GND C_STRAY FIELD LINES
  // ==========================================================================
  const pulseOrbs = [];
  const strayBars = [];
  const strayIntensity = Math.min(1, Math.max(0.18, strayPf / 8));

  if (ctx.showFields) {
    // 180° Out-of-Phase Pierce Clock Wave Pulses traveling along XTAL_IN & XTAL_OUT traces
    const orbGeo = new THREE.SphereGeometry(0.075, 12, 10);
    const orbMatL = new THREE.MeshBasicMaterial({ color: '#53d1cc', transparent: true, opacity: 0.92 });
    const orbMatR = new THREE.MeshBasicMaterial({ color: '#fde047', transparent: true, opacity: 0.92 });
    const leftWaypoints = [
      new THREE.Vector3(-0.62, trY + 0.07, mcuZ - 0.35),
      new THREE.Vector3(-0.62, trY + 0.07, 0.55),
      new THREE.Vector3(-padX, trY + 0.07, 0.55),
      new THREE.Vector3(-capX + 0.42, trY + 0.07, 0.55),
    ];
    const rightWaypoints = [
      new THREE.Vector3(+0.62, trY + 0.07, mcuZ - 0.35),
      new THREE.Vector3(+0.62, trY + 0.07, 0.55),
      new THREE.Vector3(+padX, trY + 0.07, 0.55),
      new THREE.Vector3(+capX - 0.42, trY + 0.07, 0.55),
    ];
    const leftCurve = new THREE.CatmullRomCurve3(leftWaypoints);
    const rightCurve = new THREE.CatmullRomCurve3(rightWaypoints);

    for (let i = 0; i < 3; i++) {
      const mL = ctx.addMesh(orbGeo, orbMatL, [0, trY + 0.07, 0], [0, 0, 0], false);
      const mR = ctx.addMesh(orbGeo, orbMatR, [0, trY + 0.07, 0], [0, 0, 0], false);
      pulseOrbs.push({ mesh: mL, curve: leftCurve, offset: i / 3, dir: 1 });
      pulseOrbs.push({ mesh: mR, curve: rightCurve, offset: i / 3, dir: -1 });
    }

    // Vertical C_stray Electric Flux Columns between XTAL traces and Internal GND Plane
    const strayMat = new THREE.MeshBasicMaterial({
      color: strayExcess ? '#f87171' : '#60a5fa',
      transparent: true,
      opacity: 0.25 + 0.55 * strayIntensity,
      depthWrite: false,
    });
    const strayProbe = {
      label: `PCB Stray Capacitance (C_stray = ${strayPf.toFixed(1)} pF)`,
      value: `Parasitic coupling from XTAL_IN/OUT traces & MCU pins to Layer 2 GND plane`,
    };
    const strayPositions = [
      [-0.62, 1.35], [-0.62, 0.92], [-1.05, 0.55], [-1.68, 0.55],
      [+0.62, 1.35], [+0.62, 0.92], [+1.05, 0.55], [+1.68, 0.55],
    ];
    for (const [sx, sz] of strayPositions) {
      const col = ctx.addMesh(
        new THREE.CylinderGeometry(0.022 + 0.018 * strayIntensity, 0.036 + 0.018 * strayIntensity, pcbTopH + 0.06, 8),
        strayMat,
        [sx, -pcbTopH / 2 + 0.01, sz],
        [0, 0, 0],
        false
      );
      col.userData.probe = strayProbe;
      // Glowing little capacitive E-field arc rising subtly above trace edge to make C_stray readable from ISO!
      const capRing = ctx.addMesh(
        new THREE.TorusGeometry(0.09, 0.014, 6, 16),
        strayMat,
        [sx, trY + 0.015, sz],
        [Math.PI / 2, 0, 0],
        false
      );
      capRing.userData.probe = strayProbe;
      strayBars.push(strayMat);
    }
  }

  // ==========================================================================
  // 8. CRISP NON-OCCLUDING CAD TAGS
  // ==========================================================================
  addTag(
    [0, lidY0 + wallH + 0.62, xtalZ - 0.35],
    `Y1 · ${fmtFreqTag(res.nominalFreq, res.freqUnit)} (±${res.totalPpm.toFixed(1)} ppm)`,
    statusColor,
    1.5
  );
  addTag([0, trY + 0.68, mcuZ + 0.25], 'MCU Pierce Osc (180°)', '#d8e3ee', 1.2);
  if (ctx.showFields) {
    addTag([0, trY + 0.22, 1.18], `C_stray = ${strayPf.toFixed(1)} pF → GND`, strayExcess ? '#f87171' : '#93c5fd', 1.06);
  }

  // ==========================================================================
  // 9. CONTINUOUS PHYSICS ANIMATION (AT-Cut Shear / Tuning Fork / 180° Clock)
  // ==========================================================================
  ctx.addAnimator((t) => {
    const s = Math.sin(t * 9.5);
    const absS = Math.abs(s);

    // 1. Quartz resonator mechanical mode
    if (!isTuningFork && qTopHalf && qBotHalf) {
      // Authentic AT-cut thickness-shear: top half shears opposite to bottom half!
      const shear = 0.048 * s;
      qTopHalf.position.x = 0.06 + shear;
      qBotHalf.position.x = 0.06 - shear;
    } else if (isTuningFork && forkTineA && forkTineB) {
      // Authentic 32.768 kHz tuning-fork anti-phase flexural vibration!
      const flex = 0.07 * s;
      forkTineA.rotation.y = +flex;
      forkTineB.rotation.y = -flex;
    }

    // 2. Piezoelectric E-field oscillation & polarity flip
    if (piezoGlowMat) {
      piezoGlowMat.opacity = 0.14 + 0.52 * absS;
    }
    const flipRot = s >= 0 ? 0 : Math.PI;
    for (const pa of piezoArrows) {
      pa.mesh.rotation.x = flipRot;
      pa.mesh.position.y = pa.baseY + 0.025 * s;
      pa.mat.opacity = 0.22 + 0.72 * absS;
    }

    // 3. C1 / C2 opposite-phase capacitive energy pulsation (180° Pierce oscillator phase!)
    if (c1GlowMat && c2GlowMat) {
      c1GlowMat.opacity = 0.18 + 0.55 * (0.5 + 0.5 * s);
      c2GlowMat.opacity = 0.18 + 0.55 * (0.5 - 0.5 * s);
    }

    // 4. 180° Pierce clock pulses traveling along symmetric XTAL traces
    for (const po of pulseOrbs) {
      const u = ((po.offset + t * 0.55 * po.dir) % 1 + 1) % 1;
      po.mesh.position.copy(po.curve.getPointAt(u));
    }

    // 5. Subtle breathing on C_stray electric coupling columns
    if (strayBars.length > 0) {
      strayBars[0].opacity = (0.2 + 0.5 * strayIntensity) * (0.65 + 0.35 * absS);
    }
  });

  return { pos: [0.3, 4.15, 6.25], target: [0, 0.32, 0.25] };
}
