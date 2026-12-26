// ============================================================================
// 3D CAD Scene: Return Path & Via Stitching Advisor (ext-via-stitching)
// - Solid 270° cutaway cylinder with capped cross-section walls (ZERO hollow shell)
// - Signal via with unused stub OR backdrill counterbore cavity
// - Reference GND planes with exact Anti-Pad cutout & status contour
// - Ring of GND stitching vias + animated radial return-current arrows
// ============================================================================
import * as THREE from 'three';

export function buildExtViaStitchingScene(ctx, inputs, res, globalOpts) {
  const isMetric = globalOpts?.units === 'Metric';
  const fmtLen = (mils) =>
    isMetric ? `${(mils * 0.0254).toFixed(3)} mm` : `${Number(mils).toFixed(1)} mils`;

  const boardR = 3.1;
  const boardH = Math.min(2.4, Math.max(1.25, (res.boardThicknessMils || 62) * 0.024));
  const topY = boardH / 2;
  const botY = -boardH / 2;

  const viaR = Math.min(0.26, Math.max(0.11, (res.viaHoleMils || 10) * 0.013));
  const padR = Math.max(viaR + 0.1, Math.min(0.44, (res.viaPadMils || 20) * 0.013));
  const antiPadR = Math.max(padR + 0.14, Math.min(1.02, (res.antiPadMils || 36) * 0.015));
  const stitchR = Math.min(boardR - 0.45, Math.max(antiPadR + 0.36, (res.stitchRadiusMils || 45) * 0.032));

  const stubFrac = Math.min(0.76, Math.max(0, (res.rawStubMils || 0) / Math.max(10, res.boardThicknessMils || 62)));
  const exitY = botY + stubFrac * boardH;
  const remStubFrac = Math.min(stubFrac, (res.effectiveStubMils || 0) / Math.max(10, res.boardThicknessMils || 62));
  const backdrillTopY = exitY - remStubFrac * boardH;

  // 1. Solid 270° Dielectric Cylinder (ExtrudeGeometry arc guarantees CLOSED solid cutaway walls!)
  const dieShape = new THREE.Shape();
  if (ctx.cutaway) {
    dieShape.moveTo(0, 0);
    dieShape.absarc(0, 0, boardR, Math.PI * 0.28, Math.PI * 1.72, false);
    dieShape.closePath();
  } else {
    dieShape.absarc(0, 0, boardR, 0, Math.PI * 2, false);
  }
  const coreGeo = new THREE.ExtrudeGeometry(dieShape, {
    depth: boardH - 0.08,
    bevelEnabled: false,
    curveSegments: 48,
  });
  coreGeo.rotateX(-Math.PI / 2);
  const coreMat = new THREE.MeshPhysicalMaterial({
    map: ctx.coreTex,
    color: '#6b7b43',
    roughness: 0.65,
    transparent: true,
    opacity: ctx.cutaway ? 0.78 : 0.44,
  });
  const body = ctx.addMesh(coreGeo, coreMat, [0, -(boardH - 0.08) / 2, 0], [0, 0, 0], false);
  body.userData.probe = {
    label: 'PCB Dielectric Stack',
    value: `H=${fmtLen(res.boardThicknessMils)} · Er=${res.er.toFixed(2)} · λ=${fmtLen(res.wavelengthMils)}`,
  };

  // Helper: Annular copper reference plane with exact Anti-Pad cutout
  const mkPlaneWithHole = (outerR, holeR, y, mat, probe) => {
    const sh = new THREE.Shape();
    if (ctx.cutaway) {
      sh.absarc(0, 0, outerR, Math.PI * 0.28, Math.PI * 1.72, false);
      sh.absarc(0, 0, holeR, Math.PI * 1.72, Math.PI * 0.28, true);
    } else {
      sh.absarc(0, 0, outerR, 0, Math.PI * 2, false);
      const hole = new THREE.Path();
      hole.absarc(0, 0, holeR, 0, Math.PI * 2, true);
      sh.holes.push(hole);
    }
    const geo = new THREE.ExtrudeGeometry(sh, { depth: 0.048, bevelEnabled: false, curveSegments: 42 });
    geo.rotateX(-Math.PI / 2);
    const m = ctx.addMesh(geo, mat, [0, y - 0.024, 0]);
    if (probe) m.userData.probe = probe;
    return m;
  };

  const gndUpperY = topY - boardH * 0.22;
  const gndLowerY = botY + boardH * 0.14;
  const planeProbe = {
    label: 'GND Reference Plane & Anti-Pad Void',
    value: `Anti-Pad Ø${fmtLen(res.antiPadMils)} · Clearance ${fmtLen(res.antiPadClearanceMils)} (${res.antiPadStatus})`,
  };
  mkPlaneWithHole(boardR + 0.015, antiPadR, gndUpperY, ctx.mats.copperDark, planeProbe);
  mkPlaneWithHole(boardR + 0.015, antiPadR, gndLowerY, ctx.mats.copperDark, planeProbe);

  // Highlight contour around Anti-Pad reference-plane discontinuity void
  const voidColor =
    res.antiPadStatus === 'OPTIMAL'
      ? '#53d1cc'
      : res.antiPadStatus === 'EXCESSIVE_INDUCTIVE'
      ? '#f44336'
      : '#f6c343';
  const voidPts = [];
  for (let i = 0; i < 40; i++) {
    const a0 = (i / 40) * Math.PI * 2;
    const a1 = ((i + 1) / 40) * Math.PI * 2;
    voidPts.push(
      new THREE.Vector3(Math.cos(a0) * antiPadR, gndUpperY + 0.032, Math.sin(a0) * antiPadR),
      new THREE.Vector3(Math.cos(a1) * antiPadR, gndUpperY + 0.032, Math.sin(a1) * antiPadR)
    );
  }
  ctx.addLineSegments(voidPts, voidColor, 0.88);

  // 2. Active Signal Via Barrel + Input/Exit Traces
  const activeH = Math.max(0.18, topY - exitY);
  const activeBarrel = ctx.addMesh(
    new THREE.CylinderGeometry(viaR + 0.032, viaR + 0.032, activeH, 28),
    ctx.mats.copper,
    [0, exitY + activeH / 2, 0]
  );
  activeBarrel.userData.probe = {
    label: 'Signal Via (Active Span)',
    value: `Drill Ø${fmtLen(res.viaHoleMils)} · Pad Ø${fmtLen(res.viaPadMils)} · L_ret=${res.returnInductanceNh.toFixed(2)} nH`,
  };
  ctx.addMesh(new THREE.CylinderGeometry(padR, padR, 0.055, 28), ctx.mats.gold, [0, topY + 0.015, 0]);
  ctx.addMesh(new THREE.BoxGeometry(boardR - 0.1, 0.045, 0.24), ctx.mats.copper, [-(boardR - 0.1) / 2, topY + 0.02, 0]);
  ctx.addMesh(new THREE.CylinderGeometry(padR, padR, 0.05, 28), ctx.mats.copper, [0, exitY, 0]);
  ctx.addMesh(new THREE.BoxGeometry(boardR - 0.1, 0.042, 0.24), ctx.mats.copper, [(boardR - 0.1) / 2, exitY, 0]);

  // 3. Unused Stub OR Backdrill Counterbore Cavity
  if (stubFrac > 0.02) {
    if (res.backdrillEnabled) {
      const remH = Math.max(0.04, exitY - backdrillTopY);
      const remStub = ctx.addMesh(
        new THREE.CylinderGeometry(viaR + 0.032, viaR + 0.032, remH, 24),
        ctx.mats.copper,
        [0, backdrillTopY + remH / 2, 0]
      );
      remStub.userData.probe = {
        label: 'Backdrilled Residual Stub',
        value: `L_rem=${fmtLen(res.effectiveStubMils)} · f_q=${res.stubQuarterWaveGHz ? `${res.stubQuarterWaveGHz.toFixed(2)} GHz` : 'None'}`,
      };
      const cavH = Math.max(0.08, backdrillTopY - botY);
      const cav = ctx.addMesh(
        new THREE.CylinderGeometry(viaR + 0.11, viaR + 0.11, cavH, 26),
        new THREE.MeshPhysicalMaterial({ color: '#53d1cc', roughness: 0.25, transparent: true, opacity: 0.3 }),
        [0, botY + cavH / 2, 0],
        [0, 0, 0],
        false
      );
      cav.userData.probe = {
        label: 'Backdrill Counterbore Cavity',
        value: `Removed ${fmtLen(res.rawStubMils - res.effectiveStubMils)} stub · Notch shifted up`,
      };
    } else {
      const stubH = Math.max(0.1, exitY - botY);
      const stubHot = res.backdrillRecommendation === 'REQUIRED';
      const stubMat = new THREE.MeshStandardMaterial({
        color: stubHot ? '#ef6345' : '#d97b38',
        emissive: stubHot ? '#f44336' : '#f6c343',
        emissiveIntensity: ctx.showFields ? (stubHot ? 0.52 : 0.22) : 0.0,
        roughness: 0.3,
        metalness: 0.78,
      });
      const stubMesh = ctx.addMesh(
        new THREE.CylinderGeometry(viaR + 0.032, viaR + 0.032, stubH, 26),
        stubMat,
        [0, botY + stubH / 2, 0]
      );
      stubMesh.userData.probe = {
        label: 'Unused Via Stub (Quarter-Wave Resonator)',
        value: `L_stub=${fmtLen(res.rawStubMils)} · f_q=${res.stubQuarterWaveGHz ? `${res.stubQuarterWaveGHz.toFixed(2)} GHz` : '—'} · Backdrill ${res.backdrillRecommendation}`,
      };
      ctx.addMesh(new THREE.CylinderGeometry(padR, padR, 0.045, 24), ctx.mats.gold, [0, botY - 0.015, 0]);
    }
  }

  // 4. Ring of GND Stitching Vias + Animated Radial Return-Current Vectors
  const returnFlows = [];
  const nStitch = res.stitchCount || 0;
  for (let i = 0; i < nStitch; i++) {
    const ang = (i / nStitch) * Math.PI * 2 + Math.PI / 4;
    const vx = Math.cos(ang) * stitchR;
    const vz = Math.sin(ang) * stitchR;

    const gv = ctx.addMesh(
      new THREE.CylinderGeometry(viaR * 0.85, viaR * 0.85, boardH + 0.04, 20),
      ctx.mats.copper,
      [vx, 0, vz]
    );
    gv.userData.probe = {
      label: `GND Stitching Via #${i + 1}`,
      value: `Radius ${fmtLen(res.stitchRadiusMils)} · ${res.stitchCompliance} · λ/10=${fmtLen(res.pitchLambda10Mils)}`,
    };
    ctx.addMesh(new THREE.CylinderGeometry(padR * 0.78, padR * 0.78, 0.05, 20), ctx.mats.gold, [vx, topY + 0.015, vz]);
    ctx.addMesh(new THREE.CylinderGeometry(padR * 0.78, padR * 0.78, 0.05, 20), ctx.mats.gold, [vx, botY - 0.015, vz]);

    if (ctx.showFields) {
      const rx0 = Math.cos(ang) * (antiPadR + 0.06);
      const rz0 = Math.sin(ang) * (antiPadR + 0.06);
      const fl = ctx.addCurvedFieldLine(
        [
          new THREE.Vector3(rx0, gndUpperY + 0.06, rz0),
          new THREE.Vector3(vx, gndUpperY + 0.06, vz),
          new THREE.Vector3(vx, (gndUpperY + gndLowerY) / 2, vz),
          new THREE.Vector3(vx, gndLowerY - 0.06, vz),
          new THREE.Vector3(rx0, gndLowerY - 0.06, rz0),
        ],
        '#53d1cc',
        0.72,
        0.016
      );
      if (fl) {
        const arrow = ctx.addMesh(
          new THREE.ConeGeometry(0.05, 0.13, 10),
          new THREE.MeshBasicMaterial({ color: '#6edcd8' }),
          [vx, 0, vz],
          [0, 0, 0],
          false
        );
        returnFlows.push({ curve: fl.curve, arrow, phase: i / Math.max(1, nStitch) });
      }
    }
  }

  if (ctx.showFields && nStitch > 0) {
    const rPts = [];
    for (let i = 0; i < 48; i++) {
      const a0 = (i / 48) * Math.PI * 2;
      const a1 = ((i + 1) / 48) * Math.PI * 2;
      rPts.push(
        new THREE.Vector3(Math.cos(a0) * stitchR, topY + 0.05, Math.sin(a0) * stitchR),
        new THREE.Vector3(Math.cos(a1) * stitchR, topY + 0.05, Math.sin(a1) * stitchR)
      );
    }
    const ringCol =
      res.stitchRadiusMils <= res.pitchLambda20Mils
        ? '#53d1cc'
        : res.stitchRadiusMils <= res.pitchLambda10Mils
        ? '#f6c343'
        : '#f44336';
    ctx.addLineSegments(rPts, ringCol, 0.65);
  }

  if (returnFlows.length > 0) {
    const up = new THREE.Vector3(0, 1, 0);
    ctx.addAnimator((t) => {
      for (const rf of returnFlows) {
        const u = (t * 0.42 + rf.phase) % 1.0;
        const pos = rf.curve.getPointAt(u);
        const tan = rf.curve.getTangentAt(u).normalize();
        rf.arrow.position.copy(pos);
        rf.arrow.quaternion.setFromUnitVectors(up, tan);
      }
    });
  }

  // External Non-Occluding CAD Dimensions (projected cleanly above and outside cylinder!)
  ctx.addCadDimension(
    [0, topY + 0.45, 0],
    [stitchR, topY + 0.45, 0],
    `R_stitch = ${fmtLen(res.stitchRadiusMils)}`,
    [0, 0.2, 0]
  );
  if (res.effectiveStubMils > 0.1) {
    ctx.addCadDimension(
      [boardR + 0.35, botY, 0],
      [boardR + 0.35, exitY, 0],
      `Stub = ${fmtLen(res.effectiveStubMils)}`,
      [0.65, 0, 0]
    );
  }

  return { pos: [4.6, 3.6, 5.8], target: [0, 0.05, 0] };
}
