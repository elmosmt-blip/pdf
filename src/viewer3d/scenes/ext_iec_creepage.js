// ============================================================================
// 3D CAD/EM Scene: IEC 60664-1 / 62368-1 Creepage, Clearance & HV Air Slots
// - Solid FR-4 PCB with real carved through-board milled air slot OR solid
//   GPO-3 insulating barrier rib (zero hollow clipping, cutaway supported!)
// - Left +HV Primary copper+ENIG busbar & Right SELV/GND copper+ENIG busbar
// - Animated Clearance Air Arc (direct across slot, or over barrier rib)
// - Animated Creepage Surface Path (detours cleanly around slot end when W >= X,
//   or displays pulsing red contamination bridge straight across when W < X!)
// ============================================================================
import * as THREE from 'three';

export function buildExtIecCreepageScene(ctx, inputs, res, globalOpts) {
  const isMetric = globalOpts?.units === 'Metric';
  const fmtDist = (mm) =>
    isMetric
      ? `${Number(mm).toFixed(2)} mm`
      : `${(mm / 0.0254).toFixed(1)} mil (${Number(mm).toFixed(2)} mm)`;

  // Normalize visual coordinates cleanly around typical 2..20 mm HV geometries
  const maxRefMm = Math.max(
    res.conductorGapMm || 5,
    res.slotLengthMm || 14,
    res.padLengthMm || 6,
    10
  );
  const scale = Math.min(0.42, Math.max(0.14, 4.4 / maxRefMm));

  const gapVis = Math.max(0.75, Math.min(3.4, (res.conductorGapMm || 5) * scale));
  const padLenVis = Math.max(0.9, Math.min(3.6, (res.padLengthMm || 6) * scale));
  const padWVis = 1.25;
  const slotWVis = Math.max(0.16, Math.min(gapVis - 0.14, (res.slotWidthMm || 1.5) * scale));
  const slotLenVis = Math.max(0.6, Math.min(4.8, (res.slotLengthMm || 14) * scale));
  const ribHVis = Math.max(0.28, Math.min(2.1, (res.ribHeightMm || 3) * scale));
  const boardH = Math.max(0.28, Math.min(0.95, (res.pcbThicknessMm || 1.6) * 0.34));

  const boardL = Math.max(6.4, gapVis + padWVis * 2 + 2.0);
  const boardW = Math.max(5.2, Math.max(slotLenVis, padLenVis) + 1.5);
  const topY = boardH / 2;

  const isSlot = res.barrierType === 'Air Slot (Through-Cutout)';
  const isRib = res.barrierType === 'Insulating Rib / Barrier';

  const fr4Mat = new THREE.MeshStandardMaterial({
    map: ctx.coreTex,
    color: '#6b7d45',
    roughness: 0.68,
    metalness: 0.03,
  });
  const maskMat = new THREE.MeshPhysicalMaterial({
    color: '#176138',
    roughness: 0.42,
    metalness: 0.04,
    clearcoat: 0.28,
  });

  // 1. Solid PCB Substrate — physically carved around milled Air Slot when active
  const pcbProbe = {
    label: `FR-4 Substrate (Group ${res.materialGroup} · ${res.ctiInfo?.ctiRange || ''})`,
    value: `PD${res.effectivePd} · T=${res.pcbThicknessMm.toFixed(1)} mm · X=${res.minSlotWidthXMm.toFixed(2)} mm`,
  };

  if (isSlot) {
    // 4 solid FR-4 slabs framing the exact rectangular milled through-cutout
    const sideW = Math.max(0.3, (boardL - slotWVis) * 0.5);
    const endD = Math.max(0.25, (boardW - slotLenVis) * 0.5);

    const slabs = [
      // Left full-depth slab
      { w: sideW, d: boardW, x: -(slotWVis * 0.5 + sideW * 0.5), z: 0 },
      // Right full-depth slab
      { w: sideW, d: boardW, x: slotWVis * 0.5 + sideW * 0.5, z: 0 },
      // Rear bridge behind slot (-Z)
      { w: slotWVis, d: endD, x: 0, z: -(slotLenVis * 0.5 + endD * 0.5) },
      // Front bridge in front of slot (+Z) — hidden if cutaway slices front bridge
      ...(ctx.cutaway
        ? [{ w: slotWVis, d: Math.max(0.18, endD * 0.65), x: 0, z: slotLenVis * 0.5 + Math.max(0.18, endD * 0.65) * 0.5 }]
        : [{ w: slotWVis, d: endD, x: 0, z: slotLenVis * 0.5 + endD * 0.5 }]),
    ];

    for (const s of slabs) {
      const m = ctx.addMesh(
        new THREE.BoxGeometry(s.w, boardH, s.d),
        fr4Mat,
        [s.x, 0, s.z]
      );
      m.userData.probe = pcbProbe;

      // Top green solder mask skin on each slab
      const ms = ctx.addMesh(
        new THREE.BoxGeometry(s.w, 0.024, s.d),
        maskMat,
        [s.x, topY + 0.012, s.z],
        [0, 0, 0],
        false
      );
      ms.userData.probe = {
        label: 'LPI Solder Mask (Non-Insulating for IEC Creepage)',
        value: res.hasQualifiedConformal
          ? 'Under IEC 60664-3 Conformal Coating (PD1)'
          : 'Standard mask does NOT reduce IEC 60664-1 creepage',
      };
    }

    // Highlight milled slot inner walls with bright fiberglass routed rim
    const slotWallMat = new THREE.MeshStandardMaterial({
      color: res.slotCountsForCreepage ? '#9cb06b' : '#b85042',
      roughness: 0.78,
      metalness: 0.02,
    });
    for (const sx of [-slotWVis * 0.5, slotWVis * 0.5]) {
      const wall = ctx.addMesh(
        new THREE.BoxGeometry(0.018, boardH + 0.02, slotLenVis),
        slotWallMat,
        [sx, 0, 0],
        [0, 0, 0],
        false
      );
      wall.userData.probe = {
        label: res.slotCountsForCreepage
          ? 'Valid Milled Air Slot (W ≥ X)'
          : 'INVALID Narrow Slot (W < X — Bridged!)',
        value: `W=${fmtDist(res.slotWidthMm)} vs X=${fmtDist(res.minSlotWidthXMm)} · L=${fmtDist(res.slotLengthMm)}`,
      };
    }
  } else {
    const sub = ctx.addMesh(
      new THREE.BoxGeometry(boardL, boardH, boardW),
      fr4Mat,
      [0, 0, 0]
    );
    sub.userData.probe = pcbProbe;

    const topMask = ctx.addMesh(
      new THREE.BoxGeometry(boardL, 0.024, boardW),
      maskMat,
      [0, topY + 0.012, 0],
      [0, 0, 0],
      false
    );
    topMask.userData.probe = {
      label: 'LPI Solder Mask Surface',
      value: 'Standard mask does NOT lower IEC creepage',
    };
  }

  // Optional Insulating Barrier Rib (GPO-3 / High-CTI Polycarbonate)
  if (isRib) {
    const ribMat = new THREE.MeshPhysicalMaterial({
      color: '#e6dcc2',
      roughness: 0.34,
      metalness: 0.02,
      clearcoat: 0.25,
      transparent: ctx.cutaway,
      opacity: ctx.cutaway ? 0.76 : 0.96,
    });
    const rib = ctx.addMesh(
      new THREE.BoxGeometry(slotWVis, ribHVis, slotLenVis),
      ribMat,
      [0, topY + 0.024 + ribHVis * 0.5, 0]
    );
    rib.userData.probe = {
      label: 'Solid Insulating Barrier Rib (CTI Group I)',
      value: `H=${fmtDist(res.ribHeightMm)} · T=${fmtDist(res.slotWidthMm)} · L=${fmtDist(res.slotLengthMm)}`,
    };
  }

  // Optional IEC 60664-3 Qualified Conformal Coating Canopy
  if (res.hasQualifiedConformal) {
    const coat = ctx.addMesh(
      new THREE.BoxGeometry(boardL - 0.1, 0.09, boardW - 0.1),
      ctx.mats.conformalCoat,
      [0, topY + 0.095, 0],
      [0, 0, 0],
      false,
      false
    );
    coat.userData.probe = {
      label: 'IEC 60664-3 Qualified Conformal Coating',
      value: `Reduces microenvironment PD${res.pollutionDegree} → PD1`,
    };
  }

  // 2. Left (+HV Primary) & Right (SELV / GND) Copper + ENIG Conductors
  const cuH = 0.065;
  const enigH = 0.016;
  const padY = topY + 0.024 + cuH * 0.5;
  const leftPadX = -(gapVis * 0.5 + padWVis * 0.5);
  const rightPadX = gapVis * 0.5 + padWVis * 0.5;

  const makeHvPad = (xPos, label, val, accentHex) => {
    const cu = ctx.addMesh(
      new THREE.BoxGeometry(padWVis, cuH, padLenVis),
      ctx.mats.copper,
      [xPos, padY, 0]
    );
    const enig = ctx.addMesh(
      new THREE.BoxGeometry(padWVis * 0.96, enigH, padLenVis * 0.96),
      ctx.mats.gold,
      [xPos, topY + 0.024 + cuH + enigH * 0.5, 0],
      [0, 0, 0],
      false
    );
    // Terminal post + color collar
    const post = ctx.addMesh(
      new THREE.CylinderGeometry(0.14, 0.16, 0.42, 20),
      ctx.mats.steel,
      [xPos, topY + 0.024 + cuH + enigH + 0.21, 0]
    );
    ctx.addMesh(
      new THREE.CylinderGeometry(0.20, 0.20, 0.08, 20),
      new THREE.MeshStandardMaterial({
        color: accentHex,
        emissive: accentHex,
        emissiveIntensity: 0.35,
        roughness: 0.35,
      }),
      [xPos, topY + 0.024 + cuH + enigH + 0.05, 0]
    );
    const probe = { label, value: val };
    cu.userData.probe = probe;
    enig.userData.probe = probe;
    post.userData.probe = probe;
  };

  makeHvPad(
    leftPadX,
    `Primary +HV Conductor (${res.workingVoltageVrms} Vrms)`,
    `U_imp = ${(res.effectiveImpulseV / 1000).toFixed(2)} kV · OVC ${res.overvoltageCategory}`,
    '#ef4444'
  );
  makeHvPad(
    rightPadX,
    'Secondary SELV / PE Reference Conductor',
    `${res.standardMode} · ${res.insulationType} Insulation`,
    '#38bdf8'
  );

  // 3. Animated 3D Clearance Path (Air Breakdown Line) & Creepage Surface Path
  const xL = -gapVis * 0.5;
  const xR = gapVis * 0.5;
  const ySurf = topY + 0.024 + cuH + 0.03;

  if (ctx.showFields) {
    // --- A. AIR CLEARANCE ARC ---
    const clrColor = res.clearancePass ? '#fb923c' : '#ef4444';
    const clrPts = [];
    if (isRib && res.governingClearancePath === 'Over Barrier Top') {
      const yRibTop = topY + 0.024 + ribHVis + 0.08;
      clrPts.push(
        new THREE.Vector3(xL, ySurf + 0.04, 0),
        new THREE.Vector3(-slotWVis * 0.55, yRibTop, 0),
        new THREE.Vector3(0, yRibTop + 0.06, 0),
        new THREE.Vector3(slotWVis * 0.55, yRibTop, 0),
        new THREE.Vector3(xR, ySurf + 0.04, 0)
      );
    } else {
      // Direct air arc across gap (including straight across air slot!)
      const arcLift = 0.24;
      for (let i = 0; i <= 10; i++) {
        const u = i / 10;
        const px = THREE.MathUtils.lerp(xL, xR, u);
        const py = ySurf + 0.14 + Math.sin(u * Math.PI) * arcLift;
        const pz = (i > 0 && i < 10 ? (i % 2 === 0 ? 0.045 : -0.045) : 0);
        clrPts.push(new THREE.Vector3(px, py, pz));
      }
    }
    const clrTube = ctx.addCurvedFieldLine(clrPts, clrColor, 0.92, res.clearancePass ? 0.026 : 0.036);
    if (clrTube?.mesh) {
      clrTube.mesh.userData.probe = {
        label: `Air Clearance (${res.clearancePass ? 'PASS' : 'FAIL'})`,
        value: `Actual ${fmtDist(res.actualClearanceMm)} vs Req ${fmtDist(res.requiredClearanceMm)} (${res.governingClearancePath})`,
      };
    }

    // Animated Clearance Arc Pulse Sphere
    if (clrTube?.curve) {
      const arcSpark = ctx.addMesh(
        new THREE.SphereGeometry(0.065, 14, 14),
        new THREE.MeshBasicMaterial({ color: clrColor }),
        [xL, ySurf + 0.15, 0],
        [0, 0, 0],
        false,
        false
      );
      ctx.addAnimator((t) => {
        const u = (t * 0.72) % 1;
        arcSpark.position.copy(clrTube.curve.getPointAt(u));
      });
    }

    // --- B. SURFACE CREEPAGE PATH ---
    const crpColor = !res.creepagePass
      ? '#f43f5e'
      : res.slotCountsForCreepage
      ? '#38bdf8'
      : '#34d399';
    const crpPts = [];
    const yTrack = topY + 0.042;

    if (isSlot && res.slotCountsForCreepage) {
      // Exact shortest surface path wrapping tightly around the front (+Z) end of the milled slot!
      const zPadEnd = padLenVis * 0.5;
      const zSlotEnd = slotLenVis * 0.5 + 0.06;
      const xSlotEdge = slotWVis * 0.5 + 0.04;
      crpPts.push(
        new THREE.Vector3(xL, yTrack, zPadEnd),
        new THREE.Vector3(THREE.MathUtils.lerp(xL, -xSlotEdge, 0.5), yTrack, THREE.MathUtils.lerp(zPadEnd, zSlotEnd, 0.5)),
        new THREE.Vector3(-xSlotEdge, yTrack, zSlotEnd),
        new THREE.Vector3(0, yTrack, zSlotEnd + 0.02),
        new THREE.Vector3(xSlotEdge, yTrack, zSlotEnd),
        new THREE.Vector3(THREE.MathUtils.lerp(xSlotEdge, xR, 0.5), yTrack, THREE.MathUtils.lerp(zSlotEnd, zPadEnd, 0.5)),
        new THREE.Vector3(xR, yTrack, zPadEnd)
      );
    } else if (isRib && res.governingCreepagePath === 'Up & Over Barrier Flanks') {
      const yTopRib = topY + 0.024 + ribHVis + 0.03;
      const xRib = slotWVis * 0.5 + 0.03;
      crpPts.push(
        new THREE.Vector3(xL, yTrack, padLenVis * 0.25),
        new THREE.Vector3(-xRib, yTrack, padLenVis * 0.25),
        new THREE.Vector3(-xRib, yTopRib, padLenVis * 0.25),
        new THREE.Vector3(xRib, yTopRib, padLenVis * 0.25),
        new THREE.Vector3(xRib, yTrack, padLenVis * 0.25),
        new THREE.Vector3(xR, yTrack, padLenVis * 0.25)
      );
    } else if (isRib && res.slotCountsForCreepage) {
      const zPadEnd = padLenVis * 0.5;
      const zRibEnd = slotLenVis * 0.5 + 0.06;
      const xRib = slotWVis * 0.5 + 0.04;
      crpPts.push(
        new THREE.Vector3(xL, yTrack, zPadEnd),
        new THREE.Vector3(-xRib, yTrack, zRibEnd),
        new THREE.Vector3(xRib, yTrack, zRibEnd),
        new THREE.Vector3(xR, yTrack, zPadEnd)
      );
    } else {
      // Straight across surface (or contamination-bridged narrow slot W < X!)
      const zLine = isSlot ? 0 : padLenVis * 0.25;
      crpPts.push(
        new THREE.Vector3(xL, yTrack, zLine),
        new THREE.Vector3(0, yTrack, zLine),
        new THREE.Vector3(xR, yTrack, zLine)
      );

      // Visual red contamination bridge badge if user made slot narrower than X
      if (isSlot && res.slotWidthMm < res.minSlotWidthXMm) {
        const bridge = ctx.addMesh(
          new THREE.BoxGeometry(slotWVis + 0.04, 0.03, padLenVis * 0.45),
          ctx.mats.critGlow,
          [0, yTrack, 0],
          [0, 0, 0],
          false,
          false
        );
        bridge.userData.probe = {
          label: 'Contamination Bridge (W < IEC X)',
          value: `Slot ${res.slotWidthMm.toFixed(2)} mm < X=${res.minSlotWidthXMm.toFixed(2)} mm — bridged!`,
        };
      }
    }

    const crpTube = ctx.addCurvedFieldLine(crpPts, crpColor, 0.95, 0.032);
    if (crpTube?.mesh) {
      crpTube.mesh.userData.probe = {
        label: `Surface Creepage (${res.creepagePass ? 'PASS' : 'FAIL'})`,
        value: `Actual ${fmtDist(res.actualCreepageMm)} vs Req ${fmtDist(res.requiredCreepageMm)} (${res.governingCreepagePath})`,
      };
    }

    if (crpTube?.curve) {
      const crpBead = ctx.addMesh(
        new THREE.SphereGeometry(0.068, 14, 14),
        new THREE.MeshBasicMaterial({ color: crpColor }),
        [xL, yTrack, 0],
        [0, 0, 0],
        false,
        false
      );
      ctx.addAnimator((t) => {
        const u = (t * 0.42 + 0.5) % 1;
        crpBead.position.copy(crpTube.curve.getPointAt(u));
      });
    }
  }

  // 4. Clean Non-Occluding External CAD Dimensions
  const zRear = -boardW * 0.5 - 0.35;
  ctx.addCadDimension(
    [xL, topY + 0.08, zRear],
    [xR, topY + 0.08, zRear],
    `Gap ${fmtDist(res.conductorGapMm)}`,
    [0, 0.22, -0.1],
    '#fb923c'
  );

  if (isSlot) {
    ctx.addCadDimension(
      [-slotWVis * 0.5, topY + 0.08, -slotLenVis * 0.5],
      [-slotWVis * 0.5, topY + 0.08, slotLenVis * 0.5],
      `Slot L=${fmtDist(res.slotLengthMm)} (W=${res.slotWidthMm.toFixed(2)}mm)`,
      [0, 0.36, 0],
      res.slotCountsForCreepage ? '#38bdf8' : '#ef4444'
    );
  }

  ctx.addCadTag(
    [leftPadX, topY + 0.78, 0],
    `+HV ${res.workingVoltageVrms} Vrms`,
    '#fca5a5',
    1.55
  );
  ctx.addCadTag(
    [rightPadX, topY + 0.78, 0],
    `SELV / GND`,
    '#7dd3fc',
    1.35
  );
  ctx.addCadTag(
    [0, topY + (isRib ? ribHVis + 0.65 : 0.95), boardW * 0.5 + 0.22],
    `Clr ${res.actualClearanceMm.toFixed(2)}/${res.requiredClearanceMm.toFixed(2)}mm · Crp ${res.actualCreepageMm.toFixed(2)}/${res.requiredCreepageMm.toFixed(2)}mm`,
    res.clearancePass && res.creepagePass ? '#6ee7b7' : '#fca5a5',
    2.5
  );

  return { pos: [4.8, 4.4, 6.2], target: [0, 0.15, 0] };
}
