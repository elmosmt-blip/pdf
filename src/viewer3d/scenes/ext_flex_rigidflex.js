// ============================================================================
// 3D CAD Scene: EXT-14 IPC-2223E/F & IPC-6013E Flex & Rigid-Flex Bend Studio
// Flagship CAD Studio integration via SceneManager extCtx:
//   - Realistic horizontal-base U-Fold / L-Bend / J-Bend Flex & Rigid-Flex
//   - True multi-layer Kapton PI core, coverlay, optional acrylic bondlines,
//     staggered RA/ED copper traces & 45° cross-hatched flex ground plane
//   - Unbonded Bookbinder air-gap dual-leaf geometry for ≥3L flex
//   - Type 1–3: Chamfered stiffeners + ENIG Gold ZIF fingers w/ teardrops
//   - Type 4 Rigid-Flex: Multi-layer FR-4 rigid boards, epoxy strain-relief
//     beads, half-sectionable PTH vias, SMD IC & decoupling capacitors
//   - True solid Cutaway along z = 0 revealing every copper/PI/PTH layer
//   - Fields ON: Smooth outer-fiber strain heatmap, neutral bend axis,
//     bend mandrel R vector, via-to-bend keepout & non-occluding CAD callouts
// ============================================================================
import * as THREE from 'three';

function createStandaloneCtx() {
  const root = new THREE.Group();
  root.name = 'ext-flex-rigidflex';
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

// 45° Cross-Hatched Flex Copper Shield Texture (IPC-2223 bend-zone compliance)
function createCrossHatchFlexTexture() {
  if (typeof document === 'undefined') return null;
  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 256;
  const c = canvas.getContext('2d');
  if (!c) return null;

  // Translucent Kapton polyimide substrate base
  c.fillStyle = '#9c4c0e';
  c.fillRect(0, 0, 256, 256);

  // 45° hatched copper mesh (~40% copper fill)
  c.strokeStyle = '#e08943';
  c.lineWidth = 7;
  for (let d = -256; d <= 512; d += 26) {
    c.beginPath();
    c.moveTo(d, 0);
    c.lineTo(d + 256, 256);
    c.stroke();

    c.beginPath();
    c.moveTo(d, 256);
    c.lineTo(d + 256, 0);
    c.stroke();
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(3, 2);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

// Smooth Outer-Fiber Strain Gradient Canvas Texture (emerald -> amber -> crimson)
function createStrainHeatmapTexture(strainRatio) {
  if (typeof document === 'undefined') return null;
  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 64;
  const c = canvas.getContext('2d');
  if (!c) return null;

  const peak = Math.max(0.12, Math.min(1.2, strainRatio));
  for (let x = 0; x < 256; x++) {
    // Bending strain rises smoothly from tangential transition into apex of bend arc
    const u = x / 255;
    const envelope = Math.sin(u * Math.PI);
    const s = Math.min(1, peak * (0.35 + 0.65 * Math.pow(envelope, 0.7)));
    let r, g, b;
    if (s < 0.45) {
      const k = s / 0.45;
      r = Math.round(32 + 185 * k);
      g = Math.round(205 - 15 * k);
      b = Math.round(165 - 125 * k);
    } else if (s < 0.8) {
      const k = (s - 0.45) / 0.35;
      r = Math.round(217 + 34 * k);
      g = Math.round(190 - 95 * k);
      b = Math.round(40 - 15 * k);
    } else {
      const k = (s - 0.8) / 0.2;
      r = Math.round(251 - 7 * k);
      g = Math.round(95 - 52 * k);
      b = Math.round(25 + 25 * k);
    }
    c.fillStyle = `rgb(${r},${g},${b})`;
    c.fillRect(x, 0, 1, 64);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

// Builds a curved concentric arc shell centered at (0, cy) sweeping from aStart to aStart + aSpan
// extending cleanly over z ∈ [z0, z1] (solid in both Full & Cutaway modes!)
function buildArcSegmentGeo(rIn, rOut, aStart, aSpan, z0, z1, segs = 40) {
  const shape = new THREE.Shape();
  const r0 = Math.max(0.18, rIn);
  const r1 = Math.max(r0 + 0.008, rOut);

  shape.moveTo(Math.cos(aStart) * r0, Math.sin(aStart) * r0);
  shape.lineTo(Math.cos(aStart) * r1, Math.sin(aStart) * r1);
  for (let i = 1; i <= segs; i++) {
    const a = aStart + (i / segs) * aSpan;
    shape.lineTo(Math.cos(a) * r1, Math.sin(a) * r1);
  }
  for (let i = segs; i >= 0; i--) {
    const a = aStart + (i / segs) * aSpan;
    shape.lineTo(Math.cos(a) * r0, Math.sin(a) * r0);
  }
  shape.closePath();

  const depth = Math.max(0.02, z1 - z0);
  const geo = new THREE.ExtrudeGeometry(shape, {
    depth,
    bevelEnabled: false,
    curveSegments: segs,
  });
  geo.translate(0, 0, z0);
  return geo;
}

export function buildExtFlexRigidFlexScene(ctxOrRes, maybeInputs, maybeRes, maybeGlobalOpts) {
  const isExtCtx = Boolean(ctxOrRes && typeof ctxOrRes.addMesh === 'function');
  const ctx = isExtCtx ? ctxOrRes : createStandaloneCtx();
  const res = isExtCtx ? maybeRes : ctxOrRes;
  const globalOpts = isExtCtx ? maybeGlobalOpts : null;
  const isMetric = globalOpts?.units !== 'Imperial';

  const fmtMm = (mm) =>
    isMetric ? `${Number(mm).toFixed(2)} mm` : `${(Number(mm) / 0.0254).toFixed(1)} mil`;

  const isRigidFlex = res?.flexType === 'Type 4';
  const isDynamic = res?.applicationMode === 'Dynamic';
  const isAcrylic = res?.adhesiveMode === 'Acrylic';
  const angleDeg = Math.max(20, Math.min(180, Number(res?.bendAngleDeg) || 180));
  const angleRad = (angleDeg * Math.PI) / 180;
  const cuLayers = Math.max(1, Math.min(6, Number(res?.copperLayerCount) || 2));
  const unbonded = Boolean(res?.unbondedAirGap) && cuLayers >= 3;

  // Normalize bend radius cleanly into viewport (0.85 .. 1.95 units)
  const rawR = Math.max(0.3, Number(res?.bendRadiusMm) || 3.0);
  const R = Math.max(0.85, Math.min(1.95, 0.72 + Math.log10(rawR + 1.0) * 0.92));
  const flexT = Math.max(0.11, Math.min(0.28, (Number(res?.totalFlexThicknessMm) || 0.16) * 0.85));

  const fullW = 3.2;
  const zBack = -fullW / 2;
  const zFront = ctx.cutaway ? 0 : fullW / 2;
  const activeW = zFront - zBack;
  const activeCZ = (zFront + zBack) / 2;

  const zClip = (cz, w) => {
    const a = Math.max(zBack, cz - w / 2);
    const b = Math.min(zFront, cz + w / 2);
    if (b <= a + 0.005) return null;
    return { z0: a, z1: b, d: b - a, cz: (a + b) / 2 };
  };

  const armLen = 3.1;
  const bendCenterX = 1.05;
  const bendCenterY = R + flexT;

  // Materials — Rich Kapton Polyimide, Coverlay, Acrylic, Cross-Hatch Copper, FR-4
  const kaptonCoreMat = new THREE.MeshPhysicalMaterial({
    color: '#c96a14',
    roughness: 0.34,
    metalness: 0.08,
    clearcoat: 0.25,
    clearcoatRoughness: 0.4,
    transparent: true,
    opacity: 0.92,
  });
  const coverlayMat = new THREE.MeshPhysicalMaterial({
    color: '#a84e0d',
    roughness: 0.42,
    metalness: 0.06,
    clearcoat: 0.18,
    transparent: true,
    opacity: 0.88,
  });
  const acrylicMat = new THREE.MeshStandardMaterial({
    color: '#f5b942',
    roughness: 0.48,
    metalness: 0.02,
    transparent: true,
    opacity: 0.65,
  });
  const hatchTex = createCrossHatchFlexTexture();
  const hatchMat = new THREE.MeshStandardMaterial({
    map: hatchTex,
    color: '#e59a54',
    roughness: 0.32,
    metalness: 0.72,
  });
  const stiffenerMat = new THREE.MeshStandardMaterial({
    color: '#3b2b1a',
    roughness: 0.56,
    metalness: 0.12,
  });
  const epoxyBeadMat = new THREE.MeshPhysicalMaterial({
    color: '#1e2631',
    roughness: 0.36,
    metalness: 0.1,
    clearcoat: 0.45,
  });

  // Assembly root shifted so it frames center-stage
  const asm = new THREE.Group();
  asm.position.set(0, -bendCenterY * 0.42, 0);
  ctx.root.add(asm);

  const addTo = (parent, geo, mat, pos = [0, 0, 0], rot = [0, 0, 0], probe = null) => {
    const m = new THREE.Mesh(geo, mat);
    m.position.set(pos[0], pos[1], pos[2]);
    m.rotation.set(rot[0], rot[1], rot[2]);
    m.castShadow = true;
    m.receiveShadow = true;
    if (probe) m.userData.probe = probe;
    parent.add(m);
    return m;
  };

  // Helper to render one complete flex ribbon leaf (lower arm + curved arc + upper arm)
  // rIn = inner radius of this leaf around (bendCenterX, bendCenterY), tLeaf = total thickness
  const flexProbe = {
    label: `${res?.flexType || 'Type 2'} ${res?.applicationMode || 'Static'} Flex (${cuLayers}L ${res?.copperFoilType || 'RA'} Cu)`,
    value: `t=${Number(res?.totalFlexThicknessUm || 160).toFixed(0)} µm · R=${fmtMm(rawR)} (${Number(res?.bendRatioActual || 18).toFixed(1)}×t) · ε=${Number(res?.cuStrainPct || 0).toFixed(2)}%`,
  };

  // Upper arm pivots around bend center for gentle Dynamic flexing animation!
  const bendPivot = new THREE.Group();
  bendPivot.position.set(bendCenterX, bendCenterY, 0);
  asm.add(bendPivot);

  const exitArmGroup = new THREE.Group();
  exitArmGroup.rotation.z = angleRad;
  bendPivot.add(exitArmGroup);

  const subLeaves = unbonded ? 2 : 1;
  const leafGap = 0.16;

  for (let s = 0; s < subLeaves; s++) {
    const tLeaf = subLeaves === 2 ? flexT * 0.56 : flexT;
    const rLeafIn = R + s * (tLeaf + leafGap);
    const rLeafOut = rLeafIn + tLeaf;
    const covT = tLeaf * 0.18;
    const adhT = isAcrylic ? tLeaf * 0.08 : 0;
    const coreRIn = rLeafIn + covT + adhT;
    const coreROut = rLeafOut - covT - adhT;

    // 1. Curved Bend Arc Layers (aStart = -π/2 -> sweeps CCW by angleRad)
    const aStart = -Math.PI / 2;
    // Inner coverlay
    addTo(
      bendPivot,
      buildArcSegmentGeo(rLeafIn, rLeafIn + covT, aStart, angleRad, zBack, zFront, 42),
      coverlayMat,
      [0, 0, 0],
      [0, 0, 0],
      flexProbe
    );
    // Outer coverlay
    addTo(
      bendPivot,
      buildArcSegmentGeo(rLeafOut - covT, rLeafOut, aStart, angleRad, zBack, zFront, 42),
      coverlayMat,
      [0, 0, 0],
      [0, 0, 0],
      flexProbe
    );
    // Optional Acrylic Adhesive bondlines
    if (isAcrylic) {
      addTo(
        bendPivot,
        buildArcSegmentGeo(rLeafIn + covT, coreRIn, aStart, angleRad, zBack, zFront, 38),
        acrylicMat
      );
      addTo(
        bendPivot,
        buildArcSegmentGeo(coreROut, rLeafOut - covT, aStart, angleRad, zBack, zFront, 38),
        acrylicMat
      );
    }
    // Kapton Polyimide Core
    addTo(
      bendPivot,
      buildArcSegmentGeo(coreRIn, coreROut, aStart, angleRad, zBack, zFront, 42),
      kaptonCoreMat,
      [0, 0, 0],
      [0, 0, 0],
      flexProbe
    );

    // 2. Entry Horizontal Arm (extends along -X from bendCenterX, sitting at y = -rLeafOut..-rLeafIn relative to bendPivot)
    const yMidEntry = -(rLeafIn + rLeafOut) / 2;
    addTo(
      bendPivot,
      new THREE.BoxGeometry(armLen, coreROut - coreRIn, activeW),
      kaptonCoreMat,
      [-armLen / 2, yMidEntry, activeCZ],
      [0, 0, 0],
      flexProbe
    );
    // Top & bottom coverlays on entry arm (pulled back slightly near ZIF contact end on Type 1-3!)
    const covPullback = isRigidFlex ? 0 : 0.65;
    const covLen = armLen - covPullback;
    addTo(
      bendPivot,
      new THREE.BoxGeometry(covLen, covT, activeW),
      coverlayMat,
      [-covLen / 2, -(rLeafIn + covT / 2), activeCZ]
    );
    addTo(
      bendPivot,
      new THREE.BoxGeometry(covLen, covT, activeW),
      coverlayMat,
      [-covLen / 2, -(rLeafOut - covT / 2), activeCZ]
    );

    // 3. Exit Tangential Arm (attached to exitArmGroup, extending along +X from x = 0 at y = -rLeafOut..-rLeafIn)
    addTo(
      exitArmGroup,
      new THREE.BoxGeometry(armLen, coreROut - coreRIn, activeW),
      kaptonCoreMat,
      [armLen / 2, yMidEntry, activeCZ],
      [0, 0, 0],
      flexProbe
    );
    addTo(
      exitArmGroup,
      new THREE.BoxGeometry(covLen, covT, activeW),
      coverlayMat,
      [covLen / 2, -(rLeafIn + covT / 2), activeCZ]
    );
    addTo(
      exitArmGroup,
      new THREE.BoxGeometry(covLen, covT, activeW),
      coverlayMat,
      [covLen / 2, -(rLeafOut - covT / 2), activeCZ]
    );

    // 4. Staggered Rolled-Annealed Copper Trace Layers + 45° Cross-Hatch Ground Layer
    const leafCuCount = subLeaves === 2 ? Math.max(1, Math.ceil(cuLayers / 2)) : Math.min(4, cuLayers);
    const cuTraceH = Math.max(0.018, Math.min(0.032, tLeaf * 0.14));
    for (let lIdx = 0; lIdx < leafCuCount; lIdx++) {
      const frac = leafCuCount === 1 ? 0.5 : lIdx / (leafCuCount - 1);
      const rCu = coreRIn + 0.012 + frac * Math.max(0.02, coreROut - coreRIn - 0.024);
      const isGroundHatch = leafCuCount >= 2 && lIdx === leafCuCount - 1;

      if (isGroundHatch) {
        // 45° Cross-Hatched Flex Reference Shield
        const hatchZ = zClip(0, fullW * 0.9);
        if (hatchZ) {
          addTo(
            bendPivot,
            buildArcSegmentGeo(rCu - cuTraceH / 2, rCu + cuTraceH / 2, aStart, angleRad, hatchZ.z0, hatchZ.z1, 36),
            hatchMat,
            [0, 0, 0],
            [0, 0, 0],
            {
              label: '45° Cross-Hatched Flex Ground Plane',
              value: '30–50% Cu fill per IPC-2223 to maintain bend flexibility & 50Ω return path',
            }
          );
          addTo(
            bendPivot,
            new THREE.BoxGeometry(armLen - 0.35, cuTraceH, hatchZ.d),
            hatchMat,
            [-(armLen - 0.35) / 2, -rCu, hatchZ.cz]
          );
          addTo(
            exitArmGroup,
            new THREE.BoxGeometry(armLen - 0.35, cuTraceH, hatchZ.d),
            hatchMat,
            [(armLen - 0.35) / 2, -rCu, hatchZ.cz]
          );
        }
      } else {
        // Parallel signal traces — staggered between adjacent layers (prevents I-beam fatigue!)
        const staggerZ = lIdx % 2 === 1 ? 0.24 : 0;
        const nTraces = 5;
        for (let tr = 0; tr < nTraces; tr++) {
          const zCenter = (tr - (nTraces - 1) / 2) * 0.54 + staggerZ;
          const sl = zClip(zCenter, 0.16);
          if (!sl) continue;
          const trProbe = {
            label: `L${lIdx + 1} ${res?.copperFoilType || 'RA'} Copper Signal Trace`,
            value: `${res?.copperWeightOz || 0.5} oz · Perpendicular to bend axis · Staggered`,
          };
          addTo(
            bendPivot,
            buildArcSegmentGeo(rCu - cuTraceH / 2, rCu + cuTraceH / 2, aStart, angleRad, sl.z0, sl.z1, 36),
            ctx.mats.copper,
            [0, 0, 0],
            [0, 0, 0],
            trProbe
          );
          addTo(
            bendPivot,
            new THREE.BoxGeometry(armLen - 0.12, cuTraceH, sl.d),
            ctx.mats.copper,
            [-(armLen - 0.12) / 2, -rCu, sl.cz],
            [0, 0, 0],
            trProbe
          );
          addTo(
            exitArmGroup,
            new THREE.BoxGeometry(armLen - 0.12, cuTraceH, sl.d),
            ctx.mats.copper,
            [(armLen - 0.12) / 2, -rCu, sl.cz],
            [0, 0, 0],
            trProbe
          );
        }
      }
    }
  }

  // ===========================================================================
  // END SECTIONS: Type 4 Rigid-Flex FR-4 Boards OR Type 1–3 Stiffener + ZIF Gold
  // ===========================================================================
  const totalOuterR = R + (subLeaves === 2 ? flexT * 1.12 + leafGap : flexT);
  const midFlexY = -(R + totalOuterR) / 2;

  const buildEndTermination = (parent, dirX) => {
    const rigidStart = Math.max(0.85, Math.min(1.55, 0.72 + (Number(res?.viaToBendMm) || 2.5) * 0.18));
    const rigidLen = armLen - rigidStart + 0.45;
    const xCenter = dirX * (rigidStart + rigidLen / 2);

    if (isRigidFlex) {
      // Multi-layer Green LPI FR-4 Rigid Board Sandwich around embedded flex core
      const rigidH = Math.max(0.46, Math.min(0.82, (Number(res?.rigidBoardThicknessMm) || 1.6) * 0.36));
      const rigidW = fullW * 1.08;
      const slRig = zClip(0, rigidW);
      if (slRig) {
        const rigMesh = addTo(
          parent,
          new THREE.BoxGeometry(rigidLen, rigidH, slRig.d),
          [
            ctx.mats.fr4Core,
            ctx.mats.fr4Core,
            ctx.mats.fr4Mask,
            ctx.mats.fr4Mask,
            ctx.mats.fr4Core,
            ctx.mats.fr4Core,
          ],
          [xCenter, midFlexY, slRig.cz],
          [0, 0, 0],
          {
            label: `Rigid-Flex FR-4 Zone (${res?.ipcClass || 'Class 2'})`,
            value: `Rigid ${Number(res?.rigidBoardThicknessMm || 1.6).toFixed(2)} mm · PTH ≥ ${res?.minPthAvgUm || 20} µm · Wrap ≥ ${res?.minWrapUm || 5} µm`,
          }
        );

        // Visible internal copper planes in rigid section along cutaway edge
        for (const dy of [-rigidH * 0.32, rigidH * 0.32]) {
          addTo(
            parent,
            new THREE.BoxGeometry(rigidLen + 0.008, 0.024, slRig.d + 0.008),
            ctx.mats.copperDark,
            [xCenter, midFlexY + dy, slRig.cz]
          );
        }

        // Strain-Relief Epoxy Fillet Beads along Top & Bottom Rigid-to-Flex seam!
        const seamX = dirX * rigidStart;
        for (const sy of [-1, 1]) {
          const bead = addTo(
            parent,
            new THREE.CylinderGeometry(0.085, 0.085, slRig.d * 0.99, 16),
            epoxyBeadMat,
            [seamX - dirX * 0.04, midFlexY + sy * (totalOuterR - R + 0.14) * 0.5, slRig.cz],
            [Math.PI / 2, 0, 0],
            {
              label: 'IPC-2223 Epoxy Strain-Relief Bead',
              value: 'Prevents sharp shear stress concentration at rigid-to-flex laminate exit',
            }
          );
          bead.scale.set(1.2, 1.0, 0.65);
        }

        // Plated Through-Hole (PTH) Vias in Rigid Section (solid half-sectioned in Cutaway!)
        const viaX = dirX * (rigidStart + 0.55);
        for (const vz of [-1.05, 0, 1.05]) {
          if (ctx.cutaway && vz > 0.05) continue;
          const isSliced = ctx.cutaway && Math.abs(vz) < 0.05;
          const thStart = isSliced ? Math.PI / 2 : 0;
          const thLen = isSliced ? Math.PI : Math.PI * 2;
          const pthProbe = {
            label: `Rigid-Zone PTH Via (IPC-6013E ${res?.ipcClass || 'Class 2'})`,
            value: `Wall ${res?.pthWallPlatingUm || 22} µm (Min ${res?.minPthAvgUm || 20} µm) · Wrap ${res?.cuWrapUm || 12} µm · Keepout ${fmtMm(res?.viaToBendMm)}`,
          };
          // Top & bottom ENIG annular rings
          for (const sy of [-1, 1]) {
            addTo(
              parent,
              new THREE.CylinderGeometry(0.18, 0.18, 0.025, 20, 1, false, thStart, thLen),
              ctx.mats.gold,
              [viaX, midFlexY + sy * (rigidH / 2 + 0.012), vz],
              [0, 0, 0],
              pthProbe
            );
          }
          // Plated copper barrel
          addTo(
            parent,
            new THREE.CylinderGeometry(0.11, 0.11, rigidH + 0.03, 18, 1, false, thStart, thLen),
            ctx.mats.copper,
            [viaX, midFlexY, vz],
            [0, 0, 0],
            pthProbe
          );
          // Dark inner bore
          addTo(
            parent,
            new THREE.CylinderGeometry(0.068, 0.068, rigidH + 0.045, 16, 1, false, thStart, thLen),
            new THREE.MeshStandardMaterial({ color: '#0d1117', roughness: 0.9 }),
            [viaX, midFlexY, vz]
          );
        }

        // Miniature SMD QFN IC + Decoupling Caps on outer face of Rigid Section
        const icZ = zClip(-0.55, 0.72);
        if (icZ) {
          addTo(
            parent,
            new THREE.BoxGeometry(0.76, 0.18, icZ.d),
            ctx.mats.icEpoxy,
            [dirX * (rigidStart + rigidLen * 0.62), midFlexY - rigidH / 2 - 0.09, icZ.cz]
          );
        }
        return rigMesh;
      }
    } else {
      // Type 1–3: Chamfered Polyimide/FR-4 Stiffener + 7 ENIG Gold ZIF Connector Fingers
      const stiffLen = 1.05;
      const stiffH = 0.18;
      const stiffX = dirX * (armLen - stiffLen / 2);
      const slStiff = zClip(0, fullW * 1.02);
      if (slStiff) {
        addTo(
          parent,
          new THREE.BoxGeometry(stiffLen, stiffH, slStiff.d),
          stiffenerMat,
          [stiffX, -totalOuterR - stiffH / 2, slStiff.cz],
          [0, 0, 0],
          {
            label: 'Polyimide / FR-4 ZIF Connector Stiffener',
            value: `Supports ZIF insertion thickness (0.30 mm nominal) outside bend keepout`,
          }
        );
      }

      // 7 ENIG Gold ZIF contact fingers on exposed coverlay window
      const fingerLen = 0.62;
      const fingerX = dirX * (armLen - fingerLen / 2 - 0.06);
      for (let f = -3; f <= 3; f++) {
        const slF = zClip(f * 0.39, 0.21);
        if (!slF) continue;
        addTo(
          parent,
          new THREE.BoxGeometry(fingerLen, 0.028, slF.d),
          ctx.mats.gold,
          [fingerX, -R + 0.014, slF.cz],
          [0, 0, 0],
          {
            label: 'ENIG Gold ZIF Contact Finger',
            value: 'Coverlay window exposed for Zero-Insertion-Force FFC/FPC connector',
          }
        );
      }
    }
    return null;
  };

  buildEndTermination(bendPivot, -1);
  buildEndTermination(exitArmGroup, 1);

  // ===========================================================================
  // FIELDS MODE: Outer-Fiber Strain Heatmap, Neutral Axis, Mandrel & Dimensions
  // ===========================================================================
  if (ctx.showFields) {
    // 1. Translucent Outer-Fiber Strain Heatmap Ribbon along outer arc
    const strainRatio =
      (Number(res?.cuStrainPct) || 1.0) / Math.max(0.05, Number(res?.maxCuStrainLimitPct) || 10.0);
    const strainTex = createStrainHeatmapTexture(strainRatio);
    const strainMat = new THREE.MeshBasicMaterial({
      map: strainTex,
      color: '#ffffff',
      transparent: true,
      opacity: 0.52,
      depthWrite: false,
      side: THREE.DoubleSide,
    });
    const strainMesh = new THREE.Mesh(
      buildArcSegmentGeo(totalOuterR + 0.015, totalOuterR + 0.05, -Math.PI / 2, angleRad, zBack, zFront, 40),
      strainMat
    );
    strainMesh.userData.probe = {
      label: `Outer-Fiber Bending Strain Field (ε = ${Number(res?.cuStrainPct || 0).toFixed(2)}%)`,
      value: `Limit ≤ ${Number(res?.maxCuStrainLimitPct || 10).toFixed(2)}% (${res?.applicationMode || 'Static'} ${res?.copperFoilType || 'RA'}) · Est. ${Number(res?.estFlexCycles || 0).toLocaleString()} cyc`,
    };
    bendPivot.add(strainMesh);

    // 2. Translucent Cyan Bend Mandrel Reference Cylinder + Center Axis
    const mandrelZ = zClip(0, fullW * 1.12);
    if (mandrelZ) {
      const mandrel = new THREE.Mesh(
        new THREE.CylinderGeometry(R - 0.03, R - 0.03, mandrelZ.d, 36),
        new THREE.MeshPhysicalMaterial({
          color: '#53d1cc',
          transparent: true,
          opacity: 0.11,
          roughness: 0.15,
          depthWrite: false,
        })
      );
      mandrel.rotation.x = Math.PI / 2;
      mandrel.position.z = mandrelZ.cz;
      bendPivot.add(mandrel);
    }

    // 3. Dashed Neutral Bend Axis Arc (r = R + t/2) along front face
    const rNeutral = (R + totalOuterR) / 2;
    const naPts = [];
    const naSegs = 32;
    for (let i = 0; i <= naSegs; i++) {
      const a = -Math.PI / 2 + (i / naSegs) * angleRad;
      naPts.push(new THREE.Vector3(Math.cos(a) * rNeutral, Math.sin(a) * rNeutral, zFront + 0.04));
    }
    const naLine = new THREE.Line(
      new THREE.BufferGeometry().setFromPoints(naPts),
      new THREE.LineDashedMaterial({ color: '#6edcd8', dashSize: 0.14, gapSize: 0.08 })
    );
    naLine.computeLineDistances();
    bendPivot.add(naLine);

    // 4. Radial Vector R from mandrel center to inner arc + Non-Occluding CAD Dimensions
    const midA = -Math.PI / 2 + angleRad * 0.45;
    const rColor = res?.bendRadiusOk === false ? '#f44336' : '#53d1cc';
    const worldCenter = [bendCenterX, bendCenterY - bendCenterY * 0.42, zFront + 0.08];
    const worldArcPt = [
      bendCenterX + Math.cos(midA) * R,
      bendCenterY + Math.sin(midA) * R - bendCenterY * 0.42,
      zFront + 0.08,
    ];
    ctx.addCadDimension(
      worldCenter,
      worldArcPt,
      `R = ${fmtMm(rawR)} (${Number(res?.bendRatioActual || 0).toFixed(1)}×t)`,
      [0.32, 0.22, 0.18],
      rColor
    );

    // Total Flex Thickness & Strain badge along lower arm front edge
    ctx.addCadDimension(
      [bendCenterX - 1.5, -totalOuterR + bendCenterY * 0.58, zFront + 0.35],
      [bendCenterX - 1.5, -R + bendCenterY * 0.58, zFront + 0.35],
      `t = ${Number(res?.totalFlexThicknessUm || 160).toFixed(0)} µm · ε = ${Number(res?.cuStrainPct || 0).toFixed(2)}%`,
      [-0.55, -0.32, 0.25],
      '#ddbb83'
    );
  }

  // Smooth, non-accelerating breathing oscillation in Dynamic mode (uses elapsed properly!)
  const animate = (elapsed) => {
    if (isDynamic) {
      exitArmGroup.rotation.z = angleRad + Math.sin((elapsed || 0) * 2.2) * 0.085;
    }
  };
  ctx.addAnimator(animate);

  if (isExtCtx) {
    return { pos: [4.6, 3.6, 6.4], target: [-0.25, 0.35, -0.15] };
  }
  return { group: ctx.root, animate };
}
