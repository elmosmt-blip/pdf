// ============================================================================
// 3D Scene: EXT-12 2D Quasi-Static Laplace EM Field Solver Cross-Section
// Renders trapezoidal copper trace(s), conformal solder mask, heterogeneous
// dielectrics, and a live vertex-colored 3D |E(x,y)| field & voltage curtain!
// ============================================================================
import * as THREE from 'three';

function heatmapRgb(norm) {
  const t = Math.max(0, Math.min(1, norm));
  // Scientific plasma-like ramp: deep navy -> cyan -> amber -> crimson
  if (t < 0.33) {
    const u = t / 0.33;
    return [0.06 + 0.08 * u, 0.14 + 0.56 * u, 0.34 + 0.52 * u];
  }
  if (t < 0.66) {
    const u = (t - 0.33) / 0.33;
    return [0.14 + 0.82 * u, 0.70 + 0.06 * u, 0.86 - 0.66 * u];
  }
  const u = (t - 0.66) / 0.34;
  return [0.96 + 0.04 * u, 0.76 - 0.56 * u, 0.20 - 0.06 * u];
}

function buildTrapezoidMesh(wBot, wTop, thick, lengthZ, material) {
  const shape = new THREE.Shape();
  shape.moveTo(-wBot * 0.5, 0);
  shape.lineTo(wBot * 0.5, 0);
  shape.lineTo(wTop * 0.5, thick);
  shape.lineTo(-wTop * 0.5, thick);
  shape.closePath();
  const geo = new THREE.ExtrudeGeometry(shape, { depth: lengthZ, bevelEnabled: false });
  geo.translate(0, 0, -lengthZ * 0.5);
  return new THREE.Mesh(geo, material);
}

export function buildExtFieldSolver2dScene(result) {
  const root = new THREE.Group();
  root.name = 'ext-field-solver-2d';

  const scale = 0.22; // 10 mils -> 2.2 units
  const wBot = Math.min(3.4, Math.max(0.45, (result.widthMils || 10) * scale));
  const wTop = Math.min(wBot, Math.max(0.25, (result.wTopMils || result.widthMils || 10) * scale));
  const tCu = Math.min(0.65, Math.max(0.16, (result.copperThickMils || 1.4) * scale * 1.15));
  const h1 = Math.min(3.2, Math.max(0.65, (result.h1Mils || 6) * scale));
  const h2 = Math.min(3.2, Math.max(0.65, (result.h2Mils || 6) * scale));
  const gap = Math.min(2.6, Math.max(0.35, (result.spacingMils || 8) * scale));
  const traceLenZ = 7.4;
  const boardW = Math.max(8.8, (result.isDiff ? 2 * wBot + gap : wBot) + 6.2);

  // 1. Bottom Reference GND Plane
  const gndMat = new THREE.MeshStandardMaterial({ color: 0xb87333, roughness: 0.34, metalness: 0.85 });
  const botGnd = new THREE.Mesh(new THREE.BoxGeometry(boardW, 0.14, traceLenZ), gndMat);
  botGnd.position.y = -0.07;
  root.add(botGnd);

  // 2. Primary Dielectric Layer (H1, Er1)
  const diel1 = new THREE.Mesh(
    new THREE.BoxGeometry(boardW, h1, traceLenZ),
    new THREE.MeshStandardMaterial({
      color: 0x1d4d3a,
      roughness: 0.65,
      metalness: 0.05,
      transparent: true,
      opacity: 0.78,
    })
  );
  diel1.position.y = h1 * 0.5;
  root.add(diel1);

  // 3. Optional Second Dielectric + Top GND Plane (Inhomogeneous Stripline)
  if (result.isStripline) {
    const diel2 = new THREE.Mesh(
      new THREE.BoxGeometry(boardW, h2, traceLenZ),
      new THREE.MeshStandardMaterial({
        color: Math.abs(result.er1 - result.er2) > 0.1 ? 0x265c6b : 0x1f5944,
        roughness: 0.65,
        transparent: true,
        opacity: 0.42,
      })
    );
    diel2.position.y = h1 + h2 * 0.5;
    root.add(diel2);

    const topGnd = new THREE.Mesh(
      new THREE.BoxGeometry(boardW, 0.12, traceLenZ),
      new THREE.MeshStandardMaterial({
        color: 0xb87333,
        roughness: 0.34,
        metalness: 0.85,
        transparent: true,
        opacity: 0.55,
      })
    );
    topGnd.position.y = h1 + h2 + 0.06;
    root.add(topGnd);
  }

  // 4. Trapezoidal Signal Trace(s)
  const sigMatA = new THREE.MeshStandardMaterial({
    color: 0xf59e0b,
    emissive: 0x92400e,
    emissiveIntensity: 0.25,
    roughness: 0.22,
    metalness: 0.9,
  });
  const sigMatB = new THREE.MeshStandardMaterial({
    color: 0x38bdf8,
    emissive: 0x075985,
    emissiveIntensity: 0.28,
    roughness: 0.22,
    metalness: 0.9,
  });

  if (result.isDiff) {
    const offset = (wBot + gap) * 0.5;
    const tA = buildTrapezoidMesh(wBot, wTop, tCu, traceLenZ, sigMatA);
    tA.position.set(-offset, h1, 0);
    const tB = buildTrapezoidMesh(wBot, wTop, tCu, traceLenZ, sigMatB);
    tB.position.set(offset, h1, 0);
    root.add(tA, tB);
  } else {
    const tA = buildTrapezoidMesh(wBot, wTop, tCu, traceLenZ, sigMatA);
    tA.position.set(0, h1, 0);
    root.add(tA);
  }

  // Coplanar Ground Rails for CBCPW
  if (result.topology === 'Coplanar Waveguide (CBCPW)') {
    const cpwGap = Math.min(2.2, Math.max(0.4, (result.cpwGapMils || 8) * scale));
    const innerEdge = (result.isDiff ? (wBot + gap) * 0.5 + wBot * 0.5 : wBot * 0.5) + cpwGap;
    const railW = Math.max(0.8, boardW * 0.5 - innerEdge);
    const railL = new THREE.Mesh(new THREE.BoxGeometry(railW, tCu, traceLenZ), gndMat);
    railL.position.set(-(innerEdge + railW * 0.5), h1 + tCu * 0.5, 0);
    const railR = railL.clone();
    railR.position.x = innerEdge + railW * 0.5;
    root.add(railL, railR);
  }

  // 5. Conformal Translucent Solder Mask Overcoat
  if (result.hasMask && result.solderMaskMils > 0) {
    const maskH = Math.min(0.42, Math.max(0.12, result.solderMaskMils * scale * 1.4));
    const maskMat = new THREE.MeshStandardMaterial({
      color: 0x10b981,
      transparent: true,
      opacity: 0.34,
      roughness: 0.4,
    });
    const baseMask = new THREE.Mesh(new THREE.BoxGeometry(boardW, maskH, traceLenZ * 0.98), maskMat);
    baseMask.position.y = h1 + maskH * 0.5;
    root.add(baseMask);

    const capW = result.isDiff ? 2 * wBot + gap + maskH * 2.5 : wBot + maskH * 2.5;
    const capMask = new THREE.Mesh(new THREE.BoxGeometry(capW, tCu + maskH, traceLenZ * 0.98), maskMat);
    capMask.position.y = h1 + (tCu + maskH) * 0.5;
    root.add(capMask);
  }

  // 6. Live Vertex-Colored 3D |E(x,y)| Cross-Section Field Curtain at Front Face (z = +traceLenZ/2 + 0.12)
  const fieldMap = result.fieldMap || [];
  const rows = fieldMap.length;
  const cols = rows > 0 ? fieldMap[0].length : 0;
  let curtainMesh = null;

  if (rows >= 4 && cols >= 4) {
    const curtainW = boardW * 0.92;
    const curtainH = result.isStripline ? h1 + h2 : h1 + tCu + 2.4;
    const planeGeo = new THREE.PlaneGeometry(curtainW, curtainH, cols - 1, rows - 1);
    const pos = planeGeo.attributes.position;
    const colors = new Float32Array(pos.count * 3);
    const peakE = Math.max(1e-4, result.peakEFieldVPerMil || 0.2);

    for (let j = 0; j < rows; j++) {
      // PlaneGeometry starts from top row (y = +H/2) down to bottom (y = -H/2)
      const mapRow = rows - 1 - j;
      for (let i = 0; i < cols; i++) {
        const vIdx = j * cols + i;
        const cell = fieldMap[mapRow][i];
        const normE = Math.pow(Math.min(1, cell.e / (peakE * 0.85)), 0.55);
        const [r, g, b] = heatmapRgb(normE);
        colors[vIdx * 3] = r;
        colors[vIdx * 3 + 1] = g;
        colors[vIdx * 3 + 2] = b;
        // Subtle 3D relief displacement proportional to |V(x,y)| so equipotentials pop in 3D!
        pos.setZ(vIdx, Math.abs(cell.v) * 0.65);
      }
    }
    planeGeo.setAttribute('color', new THREE.BufferAttribute(colors, 3));
    planeGeo.computeVertexNormals();

    curtainMesh = new THREE.Mesh(
      planeGeo,
      new THREE.MeshBasicMaterial({
        vertexColors: true,
        transparent: true,
        opacity: 0.76,
        side: THREE.DoubleSide,
      })
    );
    curtainMesh.position.set(0, curtainH * 0.5, traceLenZ * 0.5 + 0.14);
    root.add(curtainMesh);
  }

  const animate = (t) => {
    if (curtainMesh) {
      curtainMesh.material.opacity = 0.68 + 0.12 * Math.sin(t * 2.5);
    }
  };

  return { group: root, animate };
}
