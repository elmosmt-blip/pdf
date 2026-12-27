// ============================================================================
// 3D CAD Scene: EXT-13 IPC-7351B SMD Land Pattern, Concave Fillets & Courtyard
// Flagship CAD Studio integration via SceneManager extCtx:
//   - True solid CAD half-section when Cutaway ON (slices PCB, pads, concave
//     SAC305 solder fillets, ceramic/epoxy body, QFN thermal pad & thermal vias!)
//   - Supports 2-terminal chips (0201..1206), dual-row S-bend Gull-Wing
//     (SOIC/TSSOP), quad LQFP, and QFN/DFN with Window-Pane Thermal Pad
//   - Real LPI solder mask openings & physical mask dam webs (color-coded DFM)
//   - Non-occluding CAD dimensions (Z_max, G_min, X_max, Courtyard) when Fields ON
//   - Full hover-probe inspection telemetry + Pin-1 Zero Orientation (Level A/B)
// ============================================================================
import * as THREE from 'three';

function createStandaloneCtx() {
  const root = new THREE.Group();
  root.name = 'ext-ipc7351-land-pattern';
  const animators = [];
  const mats = {
    fr4Mask: new THREE.MeshStandardMaterial({ color: '#1b5c37', roughness: 0.5, metalness: 0.04 }),
    fr4Core: new THREE.MeshStandardMaterial({ color: '#7c8c4c', roughness: 0.72, metalness: 0.02 }),
    copper: new THREE.MeshStandardMaterial({ color: '#d97b38', roughness: 0.24, metalness: 0.88 }),
    copperDark: new THREE.MeshStandardMaterial({ color: '#a85a24', roughness: 0.32, metalness: 0.84 }),
    gold: new THREE.MeshStandardMaterial({ color: '#e5b842', roughness: 0.2, metalness: 0.94 }),
    solder: new THREE.MeshStandardMaterial({ color: '#cfd6de', roughness: 0.22, metalness: 0.9 }),
    icEpoxy: new THREE.MeshStandardMaterial({ color: '#24262b', roughness: 0.55, metalness: 0.08 }),
  };
  return {
    root,
    activeGroup: root,
    mats,
    coreTex: null,
    fr4Tex: null,
    cutaway: false,
    showFields: true,
    addMesh(geo, mat, pos = [0, 0, 0], rot = [0, 0, 0], cast = true, receive = true) {
      const m = new THREE.Mesh(geo, mat);
      m.position.set(pos[0], pos[1], pos[2]);
      m.rotation.set(rot[0], rot[1], rot[2]);
      m.castShadow = cast;
      m.receiveShadow = receive;
      root.add(m);
      return m;
    },
    addLineSegments(points, colorHex = '#94a3b8', opacity = 0.72) {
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

function createConcaveFilletGeo(wX, hY, depthZ, flipX = false) {
  const sh = new THREE.Shape();
  if (!flipX) {
    // Smooth concave wetting meniscus rising from left outer toe (0,0) up to termination at (wX, hY)
    sh.moveTo(0, 0);
    sh.lineTo(wX, 0);
    sh.lineTo(wX, hY);
    sh.quadraticCurveTo(wX * 0.44, hY * 0.24, 0, Math.min(0.024, hY * 0.14));
    sh.closePath();
  } else {
    sh.moveTo(0, 0);
    sh.lineTo(wX, 0);
    sh.lineTo(wX, Math.min(0.024, hY * 0.14));
    sh.quadraticCurveTo(wX * 0.56, hY * 0.24, 0, hY);
    sh.closePath();
  }
  const geo = new THREE.ExtrudeGeometry(sh, {
    depth: Math.max(0.02, depthZ),
    bevelEnabled: false,
    curveSegments: 14,
  });
  geo.translate(-wX * 0.5, 0, -Math.max(0.02, depthZ) * 0.5);
  return geo;
}

function createGullWingLeadGeo(standoffY, bodyMidY, reachX, footLenX, leadW, thick = 0.042, dir = 1) {
  // Smooth S-bend gull-wing profile from package shoulder down to solder foot
  const pts = [
    new THREE.Vector3(0, bodyMidY, 0),
    new THREE.Vector3(dir * reachX * 0.26, bodyMidY, 0),
    new THREE.Vector3(dir * reachX * 0.44, bodyMidY * 0.65, 0),
    new THREE.Vector3(dir * reachX * 0.58, standoffY + thick * 0.55, 0),
    new THREE.Vector3(dir * (reachX * 0.58 + footLenX), standoffY + thick * 0.5, 0),
  ];
  const shape = new THREE.Shape();
  // Build thick ribbon polygon around spine pts
  const topPts = [];
  const botPts = [];
  for (let i = 0; i < pts.length; i++) {
    const p = pts[i];
    const pPrev = pts[Math.max(0, i - 1)];
    const pNext = pts[Math.min(pts.length - 1, i + 1)];
    const tx = pNext.x - pPrev.x;
    const ty = pNext.y - pPrev.y;
    const tl = Math.hypot(tx, ty) || 1;
    // Normal pointing upward/outward
    let nx = -ty / tl;
    let ny = tx / tl;
    if (dir < 0) {
      nx = -nx;
      ny = -ny;
    }
    topPts.push(new THREE.Vector2(p.x + nx * thick * 0.5, p.y + ny * thick * 0.5));
    botPts.push(new THREE.Vector2(p.x - nx * thick * 0.5, p.y - ny * thick * 0.5));
  }
  shape.moveTo(topPts[0].x, topPts[0].y);
  for (let i = 1; i < topPts.length; i++) shape.lineTo(topPts[i].x, topPts[i].y);
  for (let i = botPts.length - 1; i >= 0; i--) shape.lineTo(botPts[i].x, botPts[i].y);
  shape.closePath();

  const geo = new THREE.ExtrudeGeometry(shape, {
    depth: Math.max(0.03, leadW),
    bevelEnabled: false,
    curveSegments: 8,
  });
  geo.translate(0, 0, -Math.max(0.03, leadW) * 0.5);
  return geo;
}

function createIcLaserMarkingTexture(title, subtitle, pin1Corner = 'UL') {
  if (typeof document === 'undefined') return null;
  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 256;
  const c = canvas.getContext('2d');
  if (!c) return null;

  // Matte laser-etched dark epoxy mold compound
  c.fillStyle = '#1b1f26';
  c.fillRect(0, 0, 256, 256);

  // Subtle mold texture speckle
  let seed = 1337;
  const rand = () => {
    seed = (seed * 16807) % 2147483647;
    return (seed - 1) / 2147483646;
  };
  for (let i = 0; i < 1200; i++) {
    const v = Math.round(24 + rand() * 16);
    c.fillStyle = `rgb(${v},${v + 2},${v + 5})`;
    c.fillRect(Math.floor(rand() * 256), Math.floor(rand() * 256), 2, 2);
  }

  // Mold bevel border
  c.strokeStyle = 'rgba(148, 163, 184, 0.22)';
  c.lineWidth = 5;
  c.strokeRect(8, 8, 240, 240);

  // Pin 1 dimple (Level A = Upper-Left, Level B = Lower-Left)
  const p1y = pin1Corner === 'LL' ? 214 : 42;
  c.fillStyle = '#cbd5e1';
  c.beginPath();
  c.arc(42, p1y, 13, 0, Math.PI * 2);
  c.fill();
  c.strokeStyle = '#53d1cc';
  c.lineWidth = 3;
  c.stroke();

  // Laser-marked IPC designation
  c.fillStyle = '#cbd5e1';
  c.font = '700 22px "IBM Plex Mono", Consolas, monospace';
  c.textAlign = 'center';
  c.textBaseline = 'middle';
  c.fillText(title.slice(0, 14), 128, 114);

  c.fillStyle = '#94a3b8';
  c.font = '600 17px "IBM Plex Mono", Consolas, monospace';
  c.fillText(subtitle.slice(0, 18), 128, 148);

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function makeDashedRectLoop(w, d, y, color, zMin = -Infinity, zMax = Infinity) {
  const hw = w / 2;
  const hd = d / 2;
  const z0 = Math.max(-hd, zMin);
  const z1 = Math.min(hd, zMax);
  if (z1 <= z0) return null;
  const pts = [
    new THREE.Vector3(-hw, y, z0),
    new THREE.Vector3(hw, y, z0),
    new THREE.Vector3(hw, y, z1),
    new THREE.Vector3(-hw, y, z1),
    new THREE.Vector3(-hw, y, z0),
  ];
  const geo = new THREE.BufferGeometry().setFromPoints(pts);
  const mat = new THREE.LineDashedMaterial({
    color,
    dashSize: 0.16,
    gapSize: 0.09,
  });
  const line = new THREE.Line(geo, mat);
  line.computeLineDistances();
  return line;
}

export function buildExtIpc7351Scene(ctxOrRes, maybeInputs, maybeRes, maybeGlobalOpts) {
  const isExtCtx = Boolean(ctxOrRes && typeof ctxOrRes.addMesh === 'function');
  const ctx = isExtCtx ? ctxOrRes : createStandaloneCtx();
  const res = isExtCtx ? maybeRes : ctxOrRes;
  const globalOpts = isExtCtx ? maybeGlobalOpts : null;
  const isMetric = globalOpts?.units !== 'Imperial';

  const fmtDim = (mm) =>
    isMetric ? `${Number(mm).toFixed(2)} mm` : `${(Number(mm) / 0.0254).toFixed(1)} mil`;

  const cyL = Math.max(0.8, Number(res?.courtyardLengthMm) || 3.0);
  const cyW = Math.max(0.8, Number(res?.courtyardWidthMm) || 2.0);
  const maxDim = Math.max(cyL, cyW, 1.0);
  const S = 5.2 / maxDim;

  const boardW = Math.max(6.8, cyL * S + 2.2);
  const boardD = Math.max(5.6, cyW * S + 2.0);
  const boardH = 0.56;
  const topY = 0;

  // Solid CAD half-section bounds along Z when Cutaway ON
  const zBack = -boardD / 2;
  const zFront = ctx.cutaway ? 0 : boardD / 2;
  const activeD = Math.max(0.2, zFront - zBack);
  const activeCZ = (zFront + zBack) / 2;

  const zClip = (cz, lenZ) => {
    const a = Math.max(zBack, cz - lenZ / 2);
    const b = Math.min(zFront, cz + lenZ / 2);
    if (b <= a + 0.004) return null;
    return { d: b - a, cz: (a + b) / 2 };
  };

  // 1. Multi-layer FR-4 Substrate + Internal Copper Planes + LPI Solder Mask
  const maskTopMat = new THREE.MeshPhysicalMaterial({
    map: ctx.fr4Tex || null,
    color: '#175a35',
    roughness: 0.44,
    metalness: 0.04,
    clearcoat: 0.24,
    clearcoatRoughness: 0.42,
  });
  const coreMat = ctx.mats.fr4Core;

  const pcbMesh = ctx.addMesh(
    new THREE.BoxGeometry(boardW, boardH, activeD),
    [coreMat, coreMat, maskTopMat, maskTopMat, coreMat, coreMat],
    [0, -boardH / 2, activeCZ]
  );
  pcbMesh.userData.probe = {
    label: `FR-4 4-Layer PCB (${res?.ipcName || 'IPC-7351B'})`,
    value: `Courtyard ${fmtDim(cyL)} × ${fmtDim(cyW)} · Excess ${fmtDim(res?.courtyardExcessMm || 0.25)}`,
  };

  // Internal L2 GND & L3 PWR copper planes visible along cutaway edge
  for (const yPlane of [-boardH * 0.3, -boardH * 0.72]) {
    ctx.addMesh(
      new THREE.BoxGeometry(boardW + 0.006, 0.026, activeD + 0.006),
      ctx.mats.copperDark,
      [0, yPlane, activeCZ],
      [0, 0, 0],
      false
    );
  }
  // Bottom copper return plane
  ctx.addMesh(
    new THREE.BoxGeometry(boardW, 0.04, activeD),
    ctx.mats.copperDark,
    [0, -boardH - 0.02, activeCZ]
  );

  // Materials
  const maskOpenMat = new THREE.MeshStandardMaterial({
    color: '#0e331f',
    roughness: 0.78,
    metalness: 0.02,
  });
  const maskWebColor =
    (res?.adjMaskWebMm ?? 0.15) < 0.06
      ? '#b91c1c'
      : (res?.adjMaskWebMm ?? 0.15) < 0.10
      ? '#b45309'
      : '#1b6d3e';
  const maskWebMat = new THREE.MeshPhysicalMaterial({
    color: maskWebColor,
    roughness: 0.38,
    clearcoat: 0.25,
  });

  const padL = Math.max(0.18, Number(res?.padLengthMm) || 0.8) * S;
  const padW = Math.max(0.12, Number(res?.padWidthMm) || 0.8) * S;
  const padSpan = Math.max(0.35, Number(res?.padCenterSpanMm) || 1.6) * S;
  const maskExp = Math.min(0.16, Math.max(0.015, Number(res?.maskExpansionMm) || 0.05) * S);
  const bodyL = Math.max(0.36, ((Number(res?.lMinMm) || 1.5) + (Number(res?.lMaxMm) || 1.7)) * 0.5) * S;
  const bodyW = Math.max(0.28, Number(res?.bodyWidthMm) || 0.8) * S;
  const bodyH = Math.max(0.28, Math.min(1.55, (Number(res?.heightMaxMm) || 0.6) * S));
  const cuH = 0.036;
  const enigH = 0.012;
  const padTopY = topY + cuH + enigH;

  const addSmdPad = (cx, cz, sx, sz, probeLabel, probeVal) => {
    const slOpen = zClip(cz, sz + 2 * maskExp);
    if (slOpen) {
      ctx.addMesh(
        new THREE.BoxGeometry(sx + 2 * maskExp, 0.008, slOpen.d),
        maskOpenMat,
        [cx, topY + 0.004, slOpen.cz],
        [0, 0, 0],
        false
      );
    }
    const sl = zClip(cz, sz);
    if (!sl) return null;
    ctx.addMesh(
      new THREE.BoxGeometry(sx, cuH, sl.d),
      ctx.mats.copper,
      [cx, topY + cuH / 2, sl.cz]
    );
    const enig = ctx.addMesh(
      new THREE.BoxGeometry(sx, enigH, sl.d),
      ctx.mats.gold,
      [cx, topY + cuH + enigH / 2, sl.cz]
    );
    enig.userData.probe = { label: probeLabel, value: probeVal };
    return enig;
  };

  const isTwo = Boolean(res?.isTwoTerminal);
  const isQuad = Boolean(res?.isQuad) && !isTwo;
  const isQfn = res?.family === 'qfn_dfn';
  const pitch = Math.max(0.16, Number(res?.pitchMm) || 0.5) * S;
  const pinsPerSide = Math.max(1, Math.min(16, Number(res?.pinsPerSide) || 4));
  const halfSpan = padSpan / 2;

  if (isTwo) {
    // =========================================================================
    // 2-TERMINAL CHIP PASSIVE (0201 .. 1206) WITH CONCAVE REFLOW SOLDER FILLETS
    // =========================================================================
    const padVal = `${fmtDim(res?.padLengthMm)} × ${fmtDim(res?.padWidthMm)} · Z_max ${fmtDim(res?.zMaxMm)} · G_min ${fmtDim(res?.gMinMm)}`;
    addSmdPad(-halfSpan, 0, padL, padW, 'IPC-7351B Land Pad 1 (ENIG)', padVal);
    addSmdPad(halfSpan, 0, padL, padW, 'IPC-7351B Land Pad 2 (ENIG)', padVal);

    // Physical LPI Solder Mask Web between pads
    const webSpanX = Math.max(0, (res?.gMinMm || 0.5) * S - 2 * maskExp);
    const webZ = zClip(0, padW + 2 * maskExp);
    if (webSpanX > 0.025 && webZ) {
      const web = ctx.addMesh(
        new THREE.BoxGeometry(webSpanX, 0.032, webZ.d),
        maskWebMat,
        [0, topY + 0.016, webZ.cz]
      );
      web.userData.probe = {
        label: 'Solder Mask Dam Web',
        value: `G_min ${fmtDim(res?.gMinMm)} · Residual Web ${fmtDim(res?.adjMaskWebMm)}`,
      };
    }

    // Escape traces leaving outer pad edges
    const escZ = zClip(0, Math.max(0.14, padW * 0.22));
    if (escZ) {
      for (const dir of [-1, 1]) {
        ctx.addMesh(
          new THREE.BoxGeometry(0.7, cuH * 0.85, escZ.d),
          ctx.mats.copper,
          [dir * (halfSpan + padL / 2 + 0.35), topY + cuH * 0.42, escZ.cz]
        );
      }
    }

    // True Concave Parabolic SAC305 Solder Fillets on both outer toes + paste bed
    const chipZ = zClip(0, bodyW);
    const termL = Math.max(0.12, ((Number(res?.tMinMm) || 0.25) + (Number(res?.tMaxMm) || 0.45)) * 0.5) * S;
    const coreL = Math.max(0.24, bodyL - 2 * termL);

    if (chipZ) {
      const outerPadEdge = halfSpan + padL / 2;
      const filletW = Math.max(0.16, Math.min(padL * 0.72, outerPadEdge - bodyL / 2 + 0.08));
      const filletH = Math.min(bodyH * 0.78, Math.max(0.2, bodyH * 0.65));

      const fL = ctx.addMesh(
        createConcaveFilletGeo(filletW, filletH, chipZ.d * 0.96, false),
        ctx.mats.solder,
        [-bodyL / 2 - filletW / 2 + 0.02, padTopY, chipZ.cz]
      );
      fL.userData.probe = {
        label: 'SAC305 Concave Toe Solder Fillet',
        value: `Toe Goal J_T = ${fmtDim(res?.goals?.jt)} · Heel J_H = ${fmtDim(res?.goals?.jh)}`,
      };
      ctx.addMesh(
        createConcaveFilletGeo(filletW, filletH, chipZ.d * 0.96, true),
        ctx.mats.solder,
        [bodyL / 2 + filletW / 2 - 0.02, padTopY, chipZ.cz]
      );

      // Reflowed solder joint beneath terminals
      for (const dir of [-1, 1]) {
        ctx.addMesh(
          new THREE.BoxGeometry(termL * 0.95, 0.032, chipZ.d * 0.94),
          ctx.mats.solder,
          [dir * (coreL / 2 + termL / 2), padTopY + 0.016, chipZ.cz]
        );
      }

      // Al2O3 Ceramic Core + Matte Dark Resistive Overcoat + Ni/Sn Wrap-Around End Caps
      const chipBaseY = padTopY + 0.032;
      const aluminaMat = new THREE.MeshStandardMaterial({
        color: '#dde2e8',
        roughness: 0.42,
        metalness: 0.05,
      });
      const glazeMat = new THREE.MeshStandardMaterial({
        color: '#1b2029',
        roughness: 0.28,
        metalness: 0.16,
      });
      const coreMesh = ctx.addMesh(
        new THREE.BoxGeometry(coreL, bodyH * 0.84, chipZ.d),
        aluminaMat,
        [0, chipBaseY + bodyH * 0.42, chipZ.cz]
      );
      coreMesh.userData.probe = {
        label: `SMD Chip Body (${res?.ipcName || 'Chip'})`,
        value: `L ${fmtDim(res?.lMinMm)}–${fmtDim(res?.lMaxMm)} · W ${fmtDim(res?.bodyWidthMm)} · H ${fmtDim(res?.heightMaxMm)}`,
      };
      ctx.addMesh(
        new THREE.BoxGeometry(coreL, bodyH * 0.18, chipZ.d * 1.005),
        glazeMat,
        [0, chipBaseY + bodyH * 0.91, chipZ.cz]
      );
      for (const dir of [-1, 1]) {
        ctx.addMesh(
          new THREE.BoxGeometry(termL, bodyH * 1.03, chipZ.d * 1.02),
          ctx.mats.solder,
          [dir * (coreL / 2 + termL / 2), chipBaseY + bodyH * 0.5, chipZ.cz]
        );
      }
    }
  } else {
    // =========================================================================
    // MULTI-PIN IC (SOIC / LQFP S-BEND GULL-WING OR QFN WITH THERMAL PAD)
    // =========================================================================
    const icBodyL = isQuad
      ? Math.min(bodyL, bodyW) * (isQfn ? 0.94 : 0.74)
      : Math.max(0.5, bodyL * 0.62);
    const icBodyW = isQuad
      ? icBodyL
      : Math.max(bodyW, (pinsPerSide - 1) * pitch + padW * 1.8);

    const standoffY = isQfn ? 0.032 : 0.11;
    const bodyMidY = standoffY + bodyH * 0.46;
    const leadReachX = Math.max(0.18, halfSpan - icBodyL / 2);
    const footLenX = Math.max(0.12, padL * 0.46);
    const leadThick = Math.max(0.034, Math.min(0.055, bodyH * 0.08));
    const leadW = Math.max(0.06, padW * 0.72);

    const leftLeadGeo = !isQfn
      ? createGullWingLeadGeo(standoffY, bodyMidY, leadReachX, footLenX, leadW, leadThick, -1)
      : null;
    const rightLeadGeo = !isQfn
      ? createGullWingLeadGeo(standoffY, bodyMidY, leadReachX, footLenX, leadW, leadThick, 1)
      : null;

    const padVal = `${fmtDim(res?.padLengthMm)} × ${fmtDim(res?.padWidthMm)} · Pitch ${fmtDim(res?.pitchMm)} · Web ${fmtDim(res?.adjMaskWebMm)}`;

    // Left & Right pin rows
    for (let i = 0; i < pinsPerSide; i++) {
      const zOff = (i - (pinsPerSide - 1) / 2) * pitch;
      for (const dir of [-1, 1]) {
        const pad = addSmdPad(dir * halfSpan, zOff, padL, padW, `Pin Row Land Pad (IPC-7351B)`, padVal);
        if (!pad) continue;

        const slLead = zClip(zOff, leadW);
        if (!slLead) continue;

        if (isQfn) {
          // QFN wettable flank + concave outer solder meniscus
          const qLeadLen = Math.max(0.12, padL * 0.65);
          ctx.addMesh(
            new THREE.BoxGeometry(qLeadLen, 0.045, slLead.d),
            ctx.mats.solder,
            [dir * (icBodyL / 2 - qLeadLen * 0.35), padTopY + 0.022, slLead.cz]
          );
          const fW = Math.max(0.09, padL * 0.38);
          ctx.addMesh(
            createConcaveFilletGeo(fW, 0.14, slLead.d * 0.92, dir > 0),
            ctx.mats.solder,
            [dir * (icBodyL / 2 + fW * 0.45), padTopY, slLead.cz]
          );
        } else {
          // Authentic S-bend Gull-Wing lead + concave toe solder fillet
          const leadMesh = ctx.addMesh(
            dir < 0 ? leftLeadGeo : rightLeadGeo,
            ctx.mats.solder,
            [dir * (icBodyL / 2), padTopY, zOff]
          );
          if (ctx.cutaway && zOff > -leadW * 0.25) {
            leadMesh.visible = false;
          }
          const toeX = dir * (icBodyL / 2 + leadReachX * 0.58 + footLenX);
          const fW = Math.max(0.09, padL * 0.3);
          ctx.addMesh(
            createConcaveFilletGeo(fW, Math.max(0.09, leadThick * 2.2), slLead.d * 0.92, dir > 0),
            ctx.mats.solder,
            [toeX + dir * fW * 0.25, padTopY, slLead.cz]
          );
        }
      }

      // Physical Solder Mask Web between adjacent pads
      if (i < pinsPerSide - 1) {
        const zMid = zOff + pitch / 2;
        const webGap = Math.max(0, pitch - padW - 2 * maskExp);
        const slWeb = zClip(zMid, webGap);
        if (webGap > 0.014 && slWeb) {
          for (const dir of [-1, 1]) {
            const wM = ctx.addMesh(
              new THREE.BoxGeometry(padL + 2 * maskExp, 0.03, slWeb.d),
              maskWebMat,
              [dir * halfSpan, topY + 0.015, slWeb.cz],
              [0, 0, 0],
              false
            );
            wM.userData.probe = {
              label: 'Adjacent Pin Solder Mask Dam',
              value: `Web ${fmtDim(res?.adjMaskWebMm)} (Min 0.10 mm / 4 mil)`,
            };
          }
        }
      }
    }

    // Top & Bottom pin rows for Quad packages (LQFP / QFN)
    if (isQuad) {
      for (let i = 0; i < pinsPerSide; i++) {
        const xOff = (i - (pinsPerSide - 1) / 2) * pitch;
        for (const dir of [-1, 1]) {
          const zPad = dir * halfSpan;
          const pad = addSmdPad(xOff, zPad, padW, padL, `Quad Pin Land Pad (IPC-7351B)`, padVal);
          if (!pad) continue;
          if (ctx.cutaway && zPad > 0) continue;

          if (isQfn) {
            const qLeadLen = Math.max(0.12, padL * 0.65);
            ctx.addMesh(
              new THREE.BoxGeometry(leadW, 0.045, qLeadLen),
              ctx.mats.solder,
              [xOff, padTopY + 0.022, dir * (icBodyW / 2 - qLeadLen * 0.35)]
            );
          } else {
            const qLead = ctx.addMesh(
              rightLeadGeo,
              ctx.mats.solder,
              [xOff, padTopY, dir * (icBodyW / 2)],
              [0, dir > 0 ? -Math.PI / 2 : Math.PI / 2, 0]
            );
            qLead.userData.probe = { label: 'Gull-Wing Lead', value: `Pitch ${fmtDim(res?.pitchMm)}` };
          }
        }
      }
    }

    // QFN Exposed Thermal Pad + Window-Pane Paste Grid + Thermal Vias!
    if (res?.hasThermalPad && res?.thermalPadMm > 0) {
      const epS = res.thermalPadMm * S;
      addSmdPad(
        0,
        0,
        epS,
        epS,
        `QFN Exposed Thermal Pad (${res.epWindowGrid}×${res.epWindowGrid} Window-Pane)`,
        `${fmtDim(res.thermalPadMm)} sq · ~${res.epPasteCoveragePct}% paste · Clear ${fmtDim(res.epClearanceToLeadsMm)}`
      );

      // Segmented Window-Pane SAC305 Solder Paste islands
      const nGrid = Math.max(2, Number(res.epWindowGrid) || 2);
      const cellPitch = (epS * 0.86) / nGrid;
      const cellSize = cellPitch * 0.78;
      for (let gx = 0; gx < nGrid; gx++) {
        for (let gz = 0; gz < nGrid; gz++) {
          const px = (gx - (nGrid - 1) / 2) * cellPitch;
          const pz = (gz - (nGrid - 1) / 2) * cellPitch;
          const slP = zClip(pz, cellSize);
          if (!slP) continue;
          ctx.addMesh(
            new THREE.BoxGeometry(cellSize, 0.028, slP.d),
            ctx.mats.solder,
            [px, padTopY + 0.014, slP.cz]
          );
          // Plated copper thermal vias penetrating PCB under thermal pad
          if (!ctx.cutaway || pz <= 0) {
            ctx.addMesh(
              new THREE.CylinderGeometry(0.065, 0.065, boardH + 0.04, 14),
              ctx.mats.copper,
              [px, -boardH / 2, pz]
            );
          }
        }
      }
    }

    // Molded IC Epoxy Body (solidly half-sectioned in Cutaway mode!)
    const slBody = zClip(0, icBodyW);
    if (slBody) {
      const pin1Tag = res?.zeroOrientation === 'Level B' ? 'LL' : 'UL';
      const topTex = createIcLaserMarkingTexture(
        res?.ipcName || 'IPC-7351B',
        `${res?.pinCount || 8}P · ${res?.densityLevel || 'N'}`,
        pin1Tag
      );
      const topFaceMat = new THREE.MeshStandardMaterial({
        map: topTex,
        color: '#ffffff',
        roughness: 0.44,
        metalness: 0.1,
      });
      const sideFaceMat = new THREE.MeshStandardMaterial({
        color: '#1f232b',
        roughness: 0.5,
        metalness: 0.12,
      });
      const bodyMats = [
        sideFaceMat,
        sideFaceMat,
        topFaceMat,
        sideFaceMat,
        sideFaceMat,
        sideFaceMat,
      ];
      const icMesh = ctx.addMesh(
        new THREE.BoxGeometry(icBodyL, bodyH, slBody.d),
        bodyMats,
        [0, padTopY + standoffY + bodyH / 2, slBody.cz]
      );
      icMesh.userData.probe = {
        label: `${res?.ipcName || 'SMD IC'} (${res?.zeroOrientation || 'Level A'})`,
        value: `Body ${fmtDim(res?.lMaxMm)} × ${fmtDim(res?.bodyWidthMm)} · Pin 1 ${res?.pin1Location || 'UL'}`,
      };

      // Internal Silicon Die + Leadframe revealed when Cutaway ON!
      if (ctx.cutaway) {
        const dieW = icBodyL * 0.48;
        const dieD = Math.min(slBody.d * 0.65, icBodyW * 0.42);
        ctx.addMesh(
          new THREE.BoxGeometry(dieW, bodyH * 0.22, dieD),
          new THREE.MeshStandardMaterial({ color: '#475569', roughness: 0.22, metalness: 0.85 }),
          [0, padTopY + standoffY + bodyH * 0.52, -dieD / 2 + 0.008]
        );
      }
    }
  }

  // 2. Crisp Silkscreen Outline + Pin-1 Polarity Marker on PCB
  const silkLoop = makeDashedRectLoop(
    Math.max(0.45, bodyL * 1.05),
    Math.max(0.45, bodyW * 1.05),
    topY + 0.022,
    0xe2e8f0,
    zBack,
    zFront
  );
  if (silkLoop) ctx.root.add(silkLoop);

  // Pin-1 Silkscreen Polarity Dot on PCB (outside body corner per Zero Component Orientation!)
  const p1Z = res?.zeroOrientation === 'Level B' ? cyW * S * 0.42 : -cyW * S * 0.42;
  if (!ctx.cutaway || p1Z <= 0) {
    const p1Dot = ctx.addMesh(
      new THREE.CylinderGeometry(0.11, 0.11, 0.018, 20),
      new THREE.MeshStandardMaterial({ color: '#f8fafc', emissive: '#53d1cc', emissiveIntensity: 0.35 }),
      [-cyL * S * 0.44, topY + 0.015, p1Z]
    );
    p1Dot.userData.probe = {
      label: `Zero Orientation Pin 1 (${res?.zeroOrientation || 'Level A'})`,
      value: res?.pin1Location || 'Upper-Left, CCW',
    };
  }

  // 3. IPC-7351B Courtyard Boundary (glowing teal/amber/red dashed rectangle)
  const cyColor =
    res?.status === 'critical' ? 0xf44336 : res?.status === 'warn' ? 0xf6c343 : 0x53d1cc;
  const cyLoop = makeDashedRectLoop(cyL * S, cyW * S, topY + 0.036, cyColor, zBack, zFront);
  if (cyLoop) ctx.root.add(cyLoop);

  // 4. Non-Occluding External CAD Dimensions when Fields ON
  if (ctx.showFields) {
    const zDim = zFront + 0.58;
    const zMaxHalf = ((Number(res?.zMaxMm) || 2.4) * S) / 2;
    const gMinHalf = ((Number(res?.gMinMm) || 0.8) * S) / 2;

    ctx.addLineSegments(
      [
        new THREE.Vector3(-zMaxHalf, padTopY, zFront),
        new THREE.Vector3(-zMaxHalf, padTopY, zDim + 0.1),
        new THREE.Vector3(zMaxHalf, padTopY, zFront),
        new THREE.Vector3(zMaxHalf, padTopY, zDim + 0.1),
      ],
      '#53d1cc',
      0.45
    );
    ctx.addCadDimension(
      [-zMaxHalf, padTopY, zDim],
      [zMaxHalf, padTopY, zDim],
      `Z_max = ${fmtDim(res?.zMaxMm)}`,
      [0, 0.16, 0.28],
      '#53d1cc'
    );

    ctx.addCadDimension(
      [-gMinHalf, padTopY + 0.04, zDim - 0.34],
      [gMinHalf, padTopY + 0.04, zDim - 0.34],
      `G_min = ${fmtDim(res?.gMinMm)}`,
      [0, 0.2, 0],
      '#ddbb83'
    );

    // Courtyard X span on back edge
    ctx.addCadDimension(
      [-(cyL * S) / 2, topY + 0.04, zBack - 0.42],
      [(cyL * S) / 2, topY + 0.04, zBack - 0.42],
      `CY ${fmtDim(cyL)} × ${fmtDim(cyW)}`,
      [0, 0.18, -0.18],
      '#94a3b8'
    );
  }

  // Subtle courtyard breathing pulse (proper elapsed signature!)
  const animate = (elapsed) => {
    if (cyLoop) {
      cyLoop.position.y = Math.sin((elapsed || 0) * 2.2) * 0.008;
    }
  };
  ctx.addAnimator(animate);

  if (isExtCtx) {
    return { pos: [4.8, 4.6, 5.8], target: [0.0, 0.2, -0.15] };
  }
  return { group: ctx.root, animate };
}
