// ============================================================================
// 3D Scene: EXT-13 IPC-7351B SMD Land Pattern, Solder Fillets & Courtyard
// Supports 2-terminal chips (0201..1206), dual-row Gull-Wing (SOIC/TSSOP),
// and quad-sided LQFP / QFN with Exposed Thermal Pad & Zero-Orientation Pin 1
// ============================================================================
import * as THREE from 'three';

function makeDashedRectLoop(w, d, y, color) {
  const hw = w / 2;
  const hd = d / 2;
  const pts = [
    new THREE.Vector3(-hw, y, -hd),
    new THREE.Vector3(hw, y, -hd),
    new THREE.Vector3(hw, y, hd),
    new THREE.Vector3(-hw, y, hd),
    new THREE.Vector3(-hw, y, -hd),
  ];
  const geo = new THREE.BufferGeometry().setFromPoints(pts);
  const mat = new THREE.LineDashedMaterial({
    color,
    dashSize: 0.16,
    gapSize: 0.10,
  });
  const line = new THREE.Line(geo, mat);
  line.computeLineDistances();
  return line;
}

export function buildExtIpc7351Scene(result) {
  const root = new THREE.Group();
  root.name = 'ext-ipc7351-land-pattern';

  const cyL = Math.max(0.8, Number(result?.courtyardLengthMm) || 3.0);
  const cyW = Math.max(0.8, Number(result?.courtyardWidthMm) || 2.0);
  const maxDim = Math.max(cyL, cyW, 1.0);
  // Normalize physical mm into comfortable 3D viewport (~5.5 units span)
  const S = 5.4 / maxDim;

  const boardW = Math.max(6.8, cyL * S + 2.0);
  const boardD = Math.max(5.6, cyW * S + 2.0);
  const boardH = 0.42;

  // 1. PCB Substrate + Green LPI Solder Mask
  const pcbMat = new THREE.MeshStandardMaterial({
    color: 0x154d32,
    roughness: 0.55,
    metalness: 0.08,
  });
  const fr4EdgeMat = new THREE.MeshStandardMaterial({
    color: 0x7c7448,
    roughness: 0.72,
    metalness: 0.04,
  });
  const pcbMesh = new THREE.Mesh(
    new THREE.BoxGeometry(boardW, boardH, boardD),
    [fr4EdgeMat, fr4EdgeMat, pcbMat, pcbMat, fr4EdgeMat, fr4EdgeMat]
  );
  pcbMesh.position.y = -boardH / 2;
  root.add(pcbMesh);

  // Materials
  const padMat = new THREE.MeshStandardMaterial({
    color: 0xe6b84c, // ENIG Gold finish
    roughness: 0.28,
    metalness: 0.88,
  });
  const solderMat = new THREE.MeshStandardMaterial({
    color: 0xcbd5e1, // Reflowed SAC305 solder fillet
    roughness: 0.22,
    metalness: 0.85,
  });
  const maskOpenMat = new THREE.MeshStandardMaterial({
    color: 0x0b2a1b,
    roughness: 0.8,
    metalness: 0.02,
  });
  const bodyCeramicMat = new THREE.MeshStandardMaterial({
    color: 0x9c6e44,
    roughness: 0.45,
    metalness: 0.06,
  });
  const bodyEpoxyMat = new THREE.MeshStandardMaterial({
    color: 0x1e242c,
    roughness: 0.42,
    metalness: 0.14,
  });
  const leadMat = new THREE.MeshStandardMaterial({
    color: 0xd8e0ea,
    roughness: 0.24,
    metalness: 0.9,
  });

  const padL = Math.max(0.15, Number(result?.padLengthMm) || 0.8) * S;
  const padW = Math.max(0.10, Number(result?.padWidthMm) || 0.8) * S;
  const padSpan = Math.max(0.30, Number(result?.padCenterSpanMm) || 1.6) * S;
  const maskExp = Math.max(0.01, Number(result?.maskExpansionMm) || 0.05) * S;
  const bodyL = Math.max(0.3, ((Number(result?.lMinMm) || 1.5) + (Number(result?.lMaxMm) || 1.7)) * 0.5) * S;
  const bodyW = Math.max(0.25, Number(result?.bodyWidthMm) || 0.8) * S;
  const bodyH = Math.max(0.22, Math.min(1.8, (Number(result?.heightMaxMm) || 0.6) * S));
  const padH = 0.035;

  const addPad = (cx, cz, sx, sz) => {
    // Solder mask opening bed
    const mo = new THREE.Mesh(
      new THREE.BoxGeometry(sx + 2 * maskExp, 0.012, sz + 2 * maskExp),
      maskOpenMat
    );
    mo.position.set(cx, 0.006, cz);
    root.add(mo);
    // ENIG copper pad
    const p = new THREE.Mesh(new THREE.BoxGeometry(sx, padH, sz), padMat);
    p.position.set(cx, padH / 2 + 0.008, cz);
    root.add(p);
  };

  const isTwo = Boolean(result?.isTwoTerminal);
  const isQuad = Boolean(result?.isQuad) && !isTwo;
  const isQfn = result?.family === 'qfn_dfn';
  const pitch = Math.max(0.15, Number(result?.pitchMm) || 0.5) * S;
  const pinsPerSide = Math.max(1, Math.min(20, Number(result?.pinsPerSide) || 4));

  if (isTwo) {
    // 2-Terminal Chip Passive (0201 .. 1206)
    const halfSpan = padSpan / 2;
    addPad(-halfSpan, 0, padL, padW);
    addPad(halfSpan, 0, padL, padW);

    // Solder fillets on both ends
    for (const dir of [-1, 1]) {
      const fillet = new THREE.Mesh(
        new THREE.BoxGeometry(padL * 0.88, bodyH * 0.42, padW * 0.86),
        solderMat
      );
      fillet.position.set(dir * halfSpan, padH + bodyH * 0.21, 0);
      root.add(fillet);
    }

    // Component body + silver end terminations
    const termL = Math.max(0.08, ((Number(result?.tMinMm) || 0.2) + (Number(result?.tMaxMm) || 0.4)) * 0.5) * S;
    const coreL = Math.max(0.15, bodyL - 2 * termL);
    const coreMesh = new THREE.Mesh(new THREE.BoxGeometry(coreL, bodyH, bodyW), bodyCeramicMat);
    coreMesh.position.set(0, padH + bodyH / 2 + 0.02, 0);
    root.add(coreMesh);

    for (const dir of [-1, 1]) {
      const cap = new THREE.Mesh(
        new THREE.BoxGeometry(termL, bodyH * 1.01, bodyW * 1.01),
        leadMat
      );
      cap.position.set(dir * (coreL / 2 + termL / 2), padH + bodyH / 2 + 0.02, 0);
      root.add(cap);
    }
  } else {
    // Multi-pin IC (SOIC / LQFP / QFN)
    const halfSpan = padSpan / 2;
    const icBodyL = isQuad ? Math.min(bodyL, bodyW) * (isQfn ? 0.96 : 0.76) : Math.max(0.4, bodyL * 0.64);
    const icBodyW = isQuad ? icBodyL : Math.max(bodyW, (pinsPerSide - 1) * pitch + padW * 1.6);

    // Left & Right rows
    for (let i = 0; i < pinsPerSide; i++) {
      const zOff = (i - (pinsPerSide - 1) / 2) * pitch;
      for (const dir of [-1, 1]) {
        addPad(dir * halfSpan, zOff, padL, padW);
        // Lead or QFN solder meniscus
        const leadX = dir * (icBodyL / 2 + (halfSpan - icBodyL / 2) * 0.5);
        const leadLen = Math.max(0.12, Math.abs(halfSpan - icBodyL / 2) + padL * 0.35);
        const lead = new THREE.Mesh(
          new THREE.BoxGeometry(leadLen, isQfn ? 0.09 : 0.14, padW * 0.72),
          isQfn ? solderMat : leadMat
        );
        lead.position.set(leadX, padH + (isQfn ? 0.045 : 0.12), zOff);
        root.add(lead);
      }
    }

    // Top & Bottom rows for Quad packages (QFN / LQFP)
    if (isQuad) {
      for (let i = 0; i < pinsPerSide; i++) {
        const xOff = (i - (pinsPerSide - 1) / 2) * pitch;
        for (const dir of [-1, 1]) {
          addPad(xOff, dir * halfSpan, padW, padL);
          const leadZ = dir * (icBodyW / 2 + (halfSpan - icBodyW / 2) * 0.5);
          const leadLen = Math.max(0.12, Math.abs(halfSpan - icBodyW / 2) + padL * 0.35);
          const lead = new THREE.Mesh(
            new THREE.BoxGeometry(padW * 0.72, isQfn ? 0.09 : 0.14, leadLen),
            isQfn ? solderMat : leadMat
          );
          lead.position.set(xOff, padH + (isQfn ? 0.045 : 0.12), leadZ);
          root.add(lead);
        }
      }
    }

    // Optional QFN Exposed Thermal Pad with window-pane paste segments
    if (result?.hasThermalPad && result?.thermalPadMm > 0) {
      const epS = result.thermalPadMm * S;
      addPad(0, 0, epS, epS);
    }

    // IC Molded Epoxy Package (semi-translucent slightly on QFN so thermal pad peeks through)
    const icMat = isQfn
      ? new THREE.MeshStandardMaterial({
          color: 0x1e242c,
          roughness: 0.4,
          metalness: 0.16,
          transparent: true,
          opacity: 0.86,
        })
      : bodyEpoxyMat;
    const icMesh = new THREE.Mesh(new THREE.BoxGeometry(icBodyL, bodyH, icBodyW), icMat);
    icMesh.position.set(0, padH + bodyH / 2 + (isQfn ? 0.03 : 0.10), 0);
    root.add(icMesh);

    // Zero Component Orientation Pin-1 Marker (Level A = Upper-Left [-x, -z], Level B = Lower-Left [-x, +z])
    const pin1Z = result?.zeroOrientation === 'Level B' ? icBodyW * 0.34 : -icBodyW * 0.34;
    const pin1Dot = new THREE.Mesh(
      new THREE.CylinderGeometry(Math.max(0.12, icBodyL * 0.075), Math.max(0.12, icBodyL * 0.075), 0.025, 20),
      new THREE.MeshStandardMaterial({ color: 0xf8fafc, emissive: 0x53d1cc, emissiveIntensity: 0.35 })
    );
    pin1Dot.position.set(-icBodyL * 0.34, padH + bodyH + (isQfn ? 0.045 : 0.115), pin1Z);
    root.add(pin1Dot);
  }

  // 2. IPC-7351B Courtyard Boundary (glowing teal dashed rectangle)
  const cyColor = result?.status === 'critical' ? 0xf44336 : result?.status === 'warn' ? 0xf6c343 : 0x53d1cc;
  const cyLoop = makeDashedRectLoop(cyL * S, cyW * S, 0.045, cyColor);
  root.add(cyLoop);

  // Inner Silkscreen Outline around component body
  const silkLoop = makeDashedRectLoop(
    Math.max(0.4, bodyL * 1.04),
    Math.max(0.4, bodyW * 1.04),
    0.038,
    0xe2e8f0
  );
  root.add(silkLoop);

  // Subtle animation pulsing the Pin-1 / Courtyard highlight
  let tAnim = 0;
  const animate = (dt) => {
    tAnim += dt || 0.016;
    cyLoop.position.y = 0.045 + Math.sin(tAnim * 2.2) * 0.008;
  };

  return { group: root, animate };
}
