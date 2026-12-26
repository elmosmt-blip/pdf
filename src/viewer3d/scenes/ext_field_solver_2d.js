// ============================================================================
// 3D Scene: EXT-12 2D Quasi-Static Laplace EM Field Solver Cross-Section
// Visual grammar: Ansys Q2D Extractor / Polar Si9000e / VA3IUL Quasi-TEM Port
// - Crisp trapezoidal etched copper trace(s) + conformal translucent solder mask
// - Vivid plasma-colored |E(x,y)| cross-section port face (alpha-masked low-E
//   background so there is ZERO washed-out milky rectangle!)
// - 3D Glowing Quasi-TEM Electric Field (E) arching flux tubes from trace edges
//   into GND plane + Magnetic Field (H) closed loops encircling signal trace!
// ============================================================================
import * as THREE from 'three';

function plasmaRgba(norm) {
  const t = Math.max(0, Math.min(1, norm));
  let r, g, b;
  if (t < 0.28) {
    const u = t / 0.28;
    r = 12 + 20 * u;
    g = 24 + 80 * u;
    b = 62 + 135 * u;
  } else if (t < 0.58) {
    const u = (t - 0.28) / 0.30;
    r = 32 + 188 * u;
    g = 104 + 100 * u;
    b = 197 - 122 * u;
  } else if (t < 0.82) {
    const u = (t - 0.58) / 0.24;
    r = 220 + 35 * u;
    g = 204 - 96 * u;
    b = 75 - 48 * u;
  } else {
    const u = (t - 0.82) / 0.18;
    r = 255;
    g = 108 - 70 * u;
    b = 27 + 35 * u;
  }
  // Fade near-zero background air smoothly transparent so PCB geometry stays ultra sharp!
  const a = t < 0.08 ? Math.round((t / 0.08) * 38) : Math.round(68 + t * 182);
  return [Math.round(r), Math.round(g), Math.round(b), Math.min(250, a)];
}

function createFieldPortTexture(fieldMap, peakE) {
  if (typeof document === 'undefined' || !fieldMap?.length) return null;
  const rows = fieldMap.length;
  const cols = fieldMap[0]?.length || 0;
  if (rows < 4 || cols < 4) return null;

  const off = document.createElement('canvas');
  off.width = cols;
  off.height = rows;
  const octx = off.getContext('2d');
  if (!octx) return null;
  const img = octx.createImageData(cols, rows);
  const d = img.data;

  for (let j = 0; j < rows; j++) {
    const py = rows - 1 - j;
    for (let i = 0; i < cols; i++) {
      const cell = fieldMap[j][i];
      const idx = (py * cols + i) * 4;
      if (cell.t === 2) {
        d[idx] = 245; d[idx + 1] = 166; d[idx + 2] = 35; d[idx + 3] = 245;
      } else if (cell.t === 3) {
        d[idx] = 56; d[idx + 1] = 189; d[idx + 2] = 248; d[idx + 3] = 245;
      } else if (cell.t === 1) {
        d[idx] = 184; d[idx + 1] = 115; d[idx + 2] = 51; d[idx + 3] = 235;
      } else {
        const normE = Math.pow(Math.min(1, cell.e / (peakE * 0.82)), 0.56);
        const [r, g, b, a] = plasmaRgba(normE);
        d[idx] = r; d[idx + 1] = g; d[idx + 2] = b; d[idx + 3] = a;
      }
    }
  }
  octx.putImageData(img, 0, 0);

  // Upscale smoothly to 256×160 for crisp bilinear cross-section port face
  const hi = document.createElement('canvas');
  hi.width = 256;
  hi.height = 160;
  const hctx = hi.getContext('2d');
  hctx.imageSmoothingEnabled = true;
  hctx.imageSmoothingQuality = 'high';
  hctx.drawImage(off, 0, 0, 256, 160);

  const tex = new THREE.CanvasTexture(hi);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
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

  const scale = 0.22;
  const wBot = Math.min(3.2, Math.max(0.45, (result.widthMils || 10) * scale));
  const wTop = Math.min(wBot, Math.max(0.25, (result.wTopMils || result.widthMils || 10) * scale));
  const tCu = Math.min(0.62, Math.max(0.18, (result.copperThickMils || 1.4) * scale * 1.2));
  const h1 = Math.min(3.0, Math.max(0.75, (result.h1Mils || 6) * scale));
  const h2 = Math.min(3.0, Math.max(0.75, (result.h2Mils || 6) * scale));
  const gap = Math.min(2.4, Math.max(0.38, (result.spacingMils || 8) * scale));
  const traceLenZ = 7.4;
  const boardW = Math.max(8.8, (result.isDiff ? 2 * wBot + gap : wBot) + 6.0);

  // 1. Bottom Copper GND Reference Plane
  const gndMat = new THREE.MeshStandardMaterial({ color: 0xc87d3b, roughness: 0.3, metalness: 0.88 });
  const botGnd = new THREE.Mesh(new THREE.BoxGeometry(boardW, 0.16, traceLenZ), gndMat);
  botGnd.position.y = -0.08;
  root.add(botGnd);

  // 2. Primary Core Dielectric Substrate (H1, εr1)
  const diel1 = new THREE.Mesh(
    new THREE.BoxGeometry(boardW, h1, traceLenZ),
    new THREE.MeshStandardMaterial({
      color: 0x1e4d3a,
      roughness: 0.62,
      metalness: 0.06,
      transparent: true,
      opacity: 0.84,
    })
  );
  diel1.position.y = h1 * 0.5;
  root.add(diel1);

  // 3. Optional Second Dielectric + Top GND Plane (Inhomogeneous Stripline)
  if (result.isStripline) {
    const diel2 = new THREE.Mesh(
      new THREE.BoxGeometry(boardW, h2, traceLenZ),
      new THREE.MeshStandardMaterial({
        color: Math.abs(result.er1 - result.er2) > 0.1 ? 0x266074 : 0x205d47,
        roughness: 0.62,
        transparent: true,
        opacity: 0.44,
      })
    );
    diel2.position.y = h1 + h2 * 0.5;
    root.add(diel2);

    const topGnd = new THREE.Mesh(
      new THREE.BoxGeometry(boardW, 0.12, traceLenZ),
      new THREE.MeshStandardMaterial({
        color: 0xc87d3b,
        roughness: 0.32,
        metalness: 0.86,
        transparent: true,
        opacity: 0.58,
      })
    );
    topGnd.position.y = h1 + h2 + 0.06;
    root.add(topGnd);
  }

  // 4. Trapezoidal Signal Trace(s)
  const sigMatA = new THREE.MeshStandardMaterial({
    color: 0xf59e0b,
    emissive: 0x92400e,
    emissiveIntensity: 0.28,
    roughness: 0.2,
    metalness: 0.9,
  });
  const sigMatB = new THREE.MeshStandardMaterial({
    color: 0x38bdf8,
    emissive: 0x075985,
    emissiveIntensity: 0.3,
    roughness: 0.2,
    metalness: 0.9,
  });

  const traceCenters = [];
  if (result.isDiff) {
    const offset = (wBot + gap) * 0.5;
    const tA = buildTrapezoidMesh(wBot, wTop, tCu, traceLenZ, sigMatA);
    tA.position.set(-offset, h1, 0);
    const tB = buildTrapezoidMesh(wBot, wTop, tCu, traceLenZ, sigMatB);
    tB.position.set(offset, h1, 0);
    root.add(tA, tB);
    traceCenters.push([-offset, 1], [offset, -1]);
  } else {
    const tA = buildTrapezoidMesh(wBot, wTop, tCu, traceLenZ, sigMatA);
    tA.position.set(0, h1, 0);
    root.add(tA);
    traceCenters.push([0, 1]);
  }

  // Coplanar Ground Rails for CBCPW
  if (result.topology === 'Coplanar Waveguide (CBCPW)') {
    const cpwGap = Math.min(2.0, Math.max(0.4, (result.cpwGapMils || 8) * scale));
    const innerEdge = (result.isDiff ? (wBot + gap) * 0.5 + wBot * 0.5 : wBot * 0.5) + cpwGap;
    const railW = Math.max(0.8, boardW * 0.5 - innerEdge);
    const railL = new THREE.Mesh(new THREE.BoxGeometry(railW, tCu, traceLenZ), gndMat);
    railL.position.set(-(innerEdge + railW * 0.5), h1 + tCu * 0.5, 0);
    const railR = railL.clone();
    railR.position.x = innerEdge + railW * 0.5;
    root.add(railL, railR);
  }

  // 5. Conformal Translucent Emerald Solder Mask Overcoat (Cut back slightly from front port so trace shines!)
  if (result.hasMask && result.solderMaskMils > 0) {
    const maskH = Math.min(0.36, Math.max(0.11, result.solderMaskMils * scale * 1.35));
    const maskMat = new THREE.MeshStandardMaterial({
      color: 0x10b981,
      transparent: true,
      opacity: 0.34,
      roughness: 0.35,
    });
    const maskLen = traceLenZ * 0.86;
    const baseMask = new THREE.Mesh(new THREE.BoxGeometry(boardW, maskH, maskLen), maskMat);
    baseMask.position.set(0, h1 + maskH * 0.5, -traceLenZ * 0.06);
    root.add(baseMask);

    const capW = result.isDiff ? 2 * wBot + gap + maskH * 2.4 : wBot + maskH * 2.4;
    const capMask = new THREE.Mesh(new THREE.BoxGeometry(capW, tCu + maskH, maskLen), maskMat);
    capMask.position.set(0, h1 + (tCu + maskH) * 0.5, -traceLenZ * 0.06);
    root.add(capMask);
  }

  // 6. Crisp Alpha-Masked Plasma |E(x,y)| Cross-Section Port Face + CAD Port Frame
  const peakE = Math.max(1e-4, result.peakEFieldVPerMil || 0.2);
  const portTex = createFieldPortTexture(result.fieldMap, peakE);
  const portW = boardW * 0.96;
  const portH = result.isStripline ? h1 + h2 : h1 + tCu + 1.85;
  const portZ = traceLenZ * 0.5 + 0.04;

  let portMesh = null;
  if (portTex) {
    portMesh = new THREE.Mesh(
      new THREE.PlaneGeometry(portW, portH),
      new THREE.MeshBasicMaterial({
        map: portTex,
        transparent: true,
        opacity: 0.94,
        side: THREE.DoubleSide,
        depthWrite: false,
      })
    );
    portMesh.position.set(0, portH * 0.5, portZ);
    root.add(portMesh);
  }

  // Subtle CAD crosshair frame outlining the 2D EM simulation port window
  const framePts = [
    new THREE.Vector3(-portW * 0.5, 0, portZ + 0.01),
    new THREE.Vector3(portW * 0.5, 0, portZ + 0.01),
    new THREE.Vector3(portW * 0.5, portH, portZ + 0.01),
    new THREE.Vector3(-portW * 0.5, portH, portZ + 0.01),
    new THREE.Vector3(-portW * 0.5, 0, portZ + 0.01),
  ];
  const frameLine = new THREE.Line(
    new THREE.BufferGeometry().setFromPoints(framePts),
    new THREE.LineBasicMaterial({ color: 0x53d1cc, transparent: true, opacity: 0.45 })
  );
  root.add(frameLine);

  // 7. 3D Quasi-TEM Electric Field (E) Fringing Flux Tubes + Magnetic (H) Encirclement Loops!
  const eTubeMatPos = new THREE.MeshStandardMaterial({
    color: 0xff6b4a,
    emissive: 0xea580c,
    emissiveIntensity: 0.65,
    transparent: true,
    opacity: 0.85,
  });
  const eTubeMatNeg = new THREE.MeshStandardMaterial({
    color: 0x38bdf8,
    emissive: 0x0284c7,
    emissiveIntensity: 0.65,
    transparent: true,
    opacity: 0.85,
  });
  const hLoopMat = new THREE.MeshStandardMaterial({
    color: 0x4ade80,
    emissive: 0x16a34a,
    emissiveIntensity: 0.55,
    transparent: true,
    opacity: 0.65,
  });

  const zSlices = [-2.0, 0.2, 2.3];
  const hLoops = [];

  for (const zPos of zSlices) {
    for (const [cx, pol] of traceCenters) {
      const eMat = pol > 0 ? eTubeMatPos : eTubeMatNeg;
      // 5 E-field lines arching from trace bottom & side edges to GND plane
      const offsets = [-0.52, -0.26, 0, 0.26, 0.52];
      offsets.forEach((f) => {
        const xStart = cx + f * wBot;
        const yStart = h1 + (Math.abs(f) > 0.4 ? tCu * 0.5 : 0.02);
        const xSpread = cx + f * (wBot * 1.95);
        const pts = [
          new THREE.Vector3(xStart, yStart, zPos),
          new THREE.Vector3((xStart + xSpread) * 0.52, h1 * 0.52, zPos),
          new THREE.Vector3(xSpread, 0.03, zPos),
        ];
        const curve = new THREE.CatmullRomCurve3(pts);
        root.add(new THREE.Mesh(new THREE.TubeGeometry(curve, 14, 0.026, 6, false), eMat));
      });

      // Outer fringing E-field arcs leaping up through air/solder-mask before curving into GND!
      for (const side of [-1, 1]) {
        const arcPts = [
          new THREE.Vector3(cx + side * wTop * 0.48, h1 + tCu, zPos),
          new THREE.Vector3(cx + side * (wBot * 0.85), h1 + tCu + 0.55, zPos),
          new THREE.Vector3(cx + side * (wBot * 1.45), h1 * 0.65, zPos),
          new THREE.Vector3(cx + side * (wBot * 1.65), 0.03, zPos),
        ];
        root.add(
          new THREE.Mesh(
            new THREE.TubeGeometry(new THREE.CatmullRomCurve3(arcPts), 20, 0.024, 6, false),
            eMat
          )
        );
      }

      // Closed H-field magnetic loop encircling the copper trace
      const hRing = new THREE.Mesh(
        new THREE.TorusGeometry(Math.max(0.55, wBot * 0.58), 0.022, 8, 28),
        hLoopMat
      );
      hRing.scale.set(1.25, 0.55, 1.0);
      hRing.position.set(cx, h1 + tCu * 0.45, zPos);
      root.add(hRing);
      hLoops.push(hRing);
    }

    // Differential mode coupling E-field bridge directly across the gap between Trace A & Trace B!
    if (result.isDiff) {
      const xA = traceCenters[0][0] + wBot * 0.48;
      const xB = traceCenters[1][0] - wBot * 0.48;
      for (const dy of [0.2, 0.75]) {
        const bridgePts = [
          new THREE.Vector3(xA, h1 + tCu * dy, zPos),
          new THREE.Vector3(0, h1 + tCu * dy + (dy > 0.5 ? 0.35 : 0.04), zPos),
          new THREE.Vector3(xB, h1 + tCu * dy, zPos),
        ];
        root.add(
          new THREE.Mesh(
            new THREE.TubeGeometry(new THREE.CatmullRomCurve3(bridgePts), 14, 0.026, 6, false),
            eTubeMatPos
          )
        );
      }
    }
  }

  // Animated traveling EM wave pulse crest gliding along Z
  const wavePulse = new THREE.Mesh(
    new THREE.BoxGeometry(result.isDiff ? 2 * wBot + gap + 0.3 : wBot + 0.3, tCu + 0.16, 0.35),
    new THREE.MeshBasicMaterial({ color: 0xfef08a, transparent: true, opacity: 0.55 })
  );
  wavePulse.position.set(0, h1 + tCu * 0.5, 0);
  root.add(wavePulse);

  const animate = (t) => {
    const u = ((t * 0.42) % 1);
    wavePulse.position.z = -traceLenZ * 0.46 + u * traceLenZ * 0.92;
    hLoopMat.emissiveIntensity = 0.42 + 0.25 * Math.sin(t * 3.8);
    if (portMesh) {
      portMesh.material.opacity = 0.88 + 0.07 * Math.sin(t * 2.5);
    }
  };

  return { group: root, animate };
}
