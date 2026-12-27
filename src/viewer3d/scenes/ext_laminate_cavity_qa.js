// ============================================================================
// 3D Scene: EXT-15 IPC-4101/4103 Laminates, IPC-6012F §3.3.10 Cavities & QA
// Automatically adapts 3D visualization to activeSubtab:
//   - 'Cavities': Stepped PCB with milled pocket (Types 1/2/3), RF die + wirebonds,
//                 PTH 30-mil keepout boundary ring & perimeter vias
//   - 'Laminates': Laminate glass-weave cutaway + animated Z-axis CTE expansion
//   - 'QA & Coupons': IPC-2221 App. A panel with Coupon A/B, Coupon Z TDR & IST S
// ============================================================================
import * as THREE from 'three';

function buildCavityScene(root, result) {
  const cavType = result?.cavityType || 'Type 2';
  const boardThkMils = Math.max(20, Number(result?.boardThicknessMils) || 62);
  const depthMils = Math.min(boardThkMils - 6, Math.max(5, Number(result?.cavityDepthMils) || 24));
  const depthFrac = depthMils / boardThkMils;

  const boardW = 6.6;
  const boardD = 5.0;
  const boardH = 1.25;
  const cavW = 2.8;
  const cavD = 2.1;
  const cavH = Math.max(0.18, Math.min(boardH - 0.16, boardH * depthFrac));
  const floorH = boardH - cavH;

  const fr4Mat = new THREE.MeshStandardMaterial({ color: 0x165336, roughness: 0.55, metalness: 0.08 });
  const coreMat = new THREE.MeshStandardMaterial({ color: 0x8a7d4a, roughness: 0.65, metalness: 0.05 });
  const cuGoldMat = new THREE.MeshStandardMaterial({ color: 0xe6b84c, roughness: 0.25, metalness: 0.9 });
  const dieMat = new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.35, metalness: 0.25 });

  // Lower solid floor plate under cavity
  const floorMesh = new THREE.Mesh(new THREE.BoxGeometry(boardW, floorH, boardD), [
    coreMat, coreMat, fr4Mat, fr4Mat, coreMat, coreMat,
  ]);
  floorMesh.position.y = floorH / 2 - boardH / 2;
  root.add(floorMesh);

  // 4 Upper walls framing the milled cavity pocket
  const wallY = floorH + cavH / 2 - boardH / 2;
  const sideW = (boardW - cavW) / 2;
  const sideD = (boardD - cavD) / 2;

  const wallMeshes = [
    new THREE.Mesh(new THREE.BoxGeometry(sideW, cavH, boardD), fr4Mat),
    new THREE.Mesh(new THREE.BoxGeometry(sideW, cavH, boardD), fr4Mat),
    new THREE.Mesh(new THREE.BoxGeometry(cavW, cavH, sideD), fr4Mat),
    new THREE.Mesh(new THREE.BoxGeometry(cavW, cavH, sideD), fr4Mat),
  ];
  wallMeshes[0].position.set(-(cavW / 2 + sideW / 2), wallY, 0);
  wallMeshes[1].position.set(cavW / 2 + sideW / 2, wallY, 0);
  wallMeshes[2].position.set(0, wallY, -(cavD / 2 + sideD / 2));
  wallMeshes[3].position.set(0, wallY, cavD / 2 + sideD / 2);
  wallMeshes.forEach((m) => root.add(m));

  // Type 2 (Plated Floor) & Type 3 (Plated Floor + Sidewalls)
  const floorTopY = floorH - boardH / 2;
  if (cavType === 'Type 2' || cavType === 'Type 3') {
    const floorPad = new THREE.Mesh(new THREE.BoxGeometry(cavW - 0.14, 0.04, cavD - 0.14), cuGoldMat);
    floorPad.position.set(0, floorTopY + 0.02, 0);
    root.add(floorPad);
  }
  if (cavType === 'Type 3') {
    const liners = [
      { s: [0.05, cavH, cavD], p: [-cavW / 2 + 0.025, wallY, 0] },
      { s: [0.05, cavH, cavD], p: [cavW / 2 - 0.025, wallY, 0] },
      { s: [cavW, cavH, 0.05], p: [0, wallY, -cavD / 2 + 0.025] },
      { s: [cavW, cavH, 0.05], p: [0, wallY, cavD / 2 - 0.025] },
    ];
    for (const l of liners) {
      const m = new THREE.Mesh(new THREE.BoxGeometry(...l.s), cuGoldMat);
      m.position.set(...l.p);
      root.add(m);
    }
  }

  // Recessed RF Die inside cavity
  const dieH = Math.min(cavH * 0.72, 0.42);
  const die = new THREE.Mesh(new THREE.BoxGeometry(cavW * 0.56, dieH, cavD * 0.56), dieMat);
  die.position.set(0, floorTopY + 0.04 + dieH / 2, 0);
  root.add(die);

  // IPC-6012F §3.3.10 30-mil PTH Keepout Ring + Perimeter PTH Vias
  const pthOk = (Number(result?.pthKeepoutMils) || 35) >= 30;
  const keepoutColor = pthOk ? 0x53d1cc : 0xf44336;
  const koOffset = Math.max(0.22, Math.min(0.85, ((Number(result?.pthKeepoutMils) || 35) / 50) * 0.55));
  const kw = cavW + 2 * koOffset;
  const kd = cavD + 2 * koOffset;
  const pts = [
    new THREE.Vector3(-kw / 2, boardH / 2 + 0.03, -kd / 2),
    new THREE.Vector3(kw / 2, boardH / 2 + 0.03, -kd / 2),
    new THREE.Vector3(kw / 2, boardH / 2 + 0.03, kd / 2),
    new THREE.Vector3(-kw / 2, boardH / 2 + 0.03, kd / 2),
    new THREE.Vector3(-kw / 2, boardH / 2 + 0.03, -kd / 2),
  ];
  const koLine = new THREE.Line(
    new THREE.BufferGeometry().setFromPoints(pts),
    new THREE.LineBasicMaterial({ color: keepoutColor })
  );
  root.add(koLine);

  // Perimeter PTH vias outside keepout
  for (const sx of [-1, 1]) {
    for (const sz of [-1.4, 0, 1.4]) {
      const via = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.14, boardH + 0.06, 16), cuGoldMat);
      via.position.set(sx * (cavW / 2 + koOffset + 0.28), 0, sz);
      root.add(via);
    }
  }

  return null;
}

function buildLaminateScene(root, result) {
  const mat = result?.selectedLaminate;
  const zExpPct = Number(mat?.zExpansionPct) || 2.5;
  const riskColor =
    result?.zExpansionRisk === 'HIGH'
      ? 0xf44336
      : result?.zExpansionRisk === 'MODERATE'
      ? 0xf6c343
      : 0x34d399;

  const isPtfe = (mat?.standard || '').includes('4103');
  const isFlex = (mat?.standard || '').includes('4202');
  const resinColor = isFlex ? 0xd97706 : isPtfe ? 0xcbd5e1 : 0x6b7c3f;

  // Translucent laminate dielectric block
  const dielGroup = new THREE.Group();
  root.add(dielGroup);

  const dielMesh = new THREE.Mesh(
    new THREE.BoxGeometry(5.6, 1.5, 4.2),
    new THREE.MeshStandardMaterial({
      color: resinColor,
      transparent: true,
      opacity: 0.55,
      roughness: 0.45,
    })
  );
  dielGroup.add(dielMesh);

  // Woven E-glass yarns inside laminate
  const yarnMat = new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.3, metalness: 0.1 });
  for (let i = -2; i <= 2; i++) {
    const warp = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.055, 5.4, 10), yarnMat);
    warp.rotation.z = Math.PI / 2;
    warp.position.set(0, 0.2, i * 0.72);
    dielGroup.add(warp);

    const fill = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.055, 4.0, 10), yarnMat);
    fill.rotation.x = Math.PI / 2;
    fill.position.set(i * 0.95, -0.2, 0);
    dielGroup.add(fill);
  }

  // Top & Bottom Copper Foils + Center PTH Barrel experiencing Z-axis thermal stress
  const cuMat = new THREE.MeshStandardMaterial({ color: 0xe89b5a, roughness: 0.25, metalness: 0.88 });
  const topCu = new THREE.Mesh(new THREE.BoxGeometry(5.6, 0.12, 4.2), cuMat);
  topCu.position.y = 0.82;
  dielGroup.add(topCu);
  const botCu = new THREE.Mesh(new THREE.BoxGeometry(5.6, 0.12, 4.2), cuMat);
  botCu.position.y = -0.82;
  dielGroup.add(botCu);

  const barrel = new THREE.Mesh(
    new THREE.CylinderGeometry(0.32, 0.32, 1.82, 24, 1, true),
    new THREE.MeshStandardMaterial({
      color: riskColor,
      emissive: riskColor,
      emissiveIntensity: 0.35,
      side: THREE.DoubleSide,
      metalness: 0.7,
      roughness: 0.25,
    })
  );
  dielGroup.add(barrel);

  // Animate gentle Z-axis reflow expansion proportional to zExpansionPct
  let tAnim = 0;
  const maxStretch = Math.min(0.24, Math.max(0.04, zExpPct * 0.032));
  return (dt) => {
    tAnim += dt || 0.016;
    const stretch = 1.0 + ((Math.sin(tAnim * 2.0) + 1.0) * 0.5) * maxStretch;
    dielGroup.scale.y = stretch;
  };
}

function buildQaCouponsScene(root, result) {
  const panelMat = new THREE.MeshStandardMaterial({ color: 0x154d32, roughness: 0.55, metalness: 0.08 });
  const goldMat = new THREE.MeshStandardMaterial({ color: 0xe6b84c, roughness: 0.25, metalness: 0.9 });
  const okMat = new THREE.MeshStandardMaterial({ color: 0x34d399, emissive: 0x34d399, emissiveIntensity: 0.4 });
  const failMat = new THREE.MeshStandardMaterial({ color: 0xf44336, emissive: 0xf44336, emissiveIntensity: 0.5 });

  // 3 Side-by-side IPC-2221 App. A Test Coupons: A/B (PTH), Z (TDR), S (IST)
  const coupons = [
    { x: -2.5, pass: result?.reflowPass !== false },
    { x: 0.0, pass: result?.tdrPass !== false },
    { x: 2.5, pass: result?.istPass !== false },
  ];

  let tdrPulse = null;
  for (let idx = 0; idx < coupons.length; idx++) {
    const c = coupons[idx];
    const strip = new THREE.Mesh(new THREE.BoxGeometry(1.9, 0.35, 4.4), panelMat);
    strip.position.set(c.x, 0, 0);
    root.add(strip);

    // Status LED strip at top of coupon
    const led = new THREE.Mesh(new THREE.BoxGeometry(1.6, 0.06, 0.22), c.pass ? okMat : failMat);
    led.position.set(c.x, 0.21, -1.85);
    root.add(led);

    if (idx === 0) {
      // Coupon A/B: PTH Microsection Array
      for (let r = -1; r <= 1; r++) {
        for (let k = -1; k <= 1; k++) {
          const v = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.14, 0.42, 16), goldMat);
          v.position.set(c.x + k * 0.45, 0.02, r * 0.9 + 0.2);
          root.add(v);
        }
      }
    } else if (idx === 1) {
      // Coupon Z: Differential TDR Transmission Line + Animated TDR Step Pulse
      for (const dx of [-0.22, 0.22]) {
        const tr = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.04, 3.2), goldMat);
        tr.position.set(c.x + dx, 0.2, 0.25);
        root.add(tr);
      }
      tdrPulse = new THREE.Mesh(
        new THREE.SphereGeometry(0.14, 16, 16),
        new THREE.MeshStandardMaterial({ color: 0x53d1cc, emissive: 0x53d1cc, emissiveIntensity: 0.9 })
      );
      tdrPulse.position.set(c.x, 0.28, -1.2);
      root.add(tdrPulse);
    } else {
      // Coupon S: IST Daisy-Chain Thermal Cycling Traces
      for (let r = -2; r <= 2; r++) {
        const bar = new THREE.Mesh(new THREE.BoxGeometry(1.3, 0.04, 0.12), goldMat);
        bar.position.set(c.x, 0.2, r * 0.55 + 0.25);
        root.add(bar);
      }
    }
  }

  let tAnim = 0;
  return (dt) => {
    tAnim += dt || 0.016;
    if (tdrPulse) {
      tdrPulse.position.z = -1.2 + ((tAnim * 1.4) % 2.8);
    }
  };
}

export function buildExtLaminateCavityQaScene(result) {
  const root = new THREE.Group();
  root.name = 'ext-laminate-cavity-qa';

  const sub = result?.activeSubtab || 'Laminates';
  let animate = null;
  if (sub === 'Cavities') {
    animate = buildCavityScene(root, result);
  } else if (sub === 'QA & Coupons') {
    animate = buildQaCouponsScene(root, result);
  } else {
    animate = buildLaminateScene(root, result);
  }

  return { group: root, animate };
}
