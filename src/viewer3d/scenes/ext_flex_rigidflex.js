// ============================================================================
// 3D Scene: EXT-14 IPC-2223E/F & IPC-6013E Flex & Rigid-Flex 3D Bend Studio
// Renders parametric curved Kapton polyimide flex ribbon with bend radius R,
// bend angle θ, copper foil traces (RA/ED), strain-colored outer arc,
// optional Rigid-Flex FR-4 end-sections with PTH vias & strain-relief fillet.
// ============================================================================
import * as THREE from 'three';

function buildCurvedStripGeometry(radius, thickness, width, angleRad, segs = 36) {
  const shape = new THREE.Shape();
  const rIn = Math.max(0.25, radius);
  const rOut = rIn + Math.max(0.03, thickness);

  shape.moveTo(rIn, 0);
  shape.lineTo(rOut, 0);
  for (let i = 1; i <= segs; i++) {
    const a = (i / segs) * angleRad;
    shape.lineTo(Math.cos(a) * rOut, Math.sin(a) * rOut);
  }
  for (let i = segs; i >= 0; i--) {
    const a = (i / segs) * angleRad;
    shape.lineTo(Math.cos(a) * rIn, Math.sin(a) * rIn);
  }
  shape.closePath();

  const geo = new THREE.ExtrudeGeometry(shape, {
    depth: width,
    bevelEnabled: false,
    curveSegments: segs,
  });
  geo.translate(0, 0, -width / 2);
  return geo;
}

export function buildExtFlexRigidFlexScene(result) {
  const root = new THREE.Group();
  root.name = 'ext-flex-rigidflex';

  const isRigidFlex = result?.flexType === 'Type 4';
  const isDynamic = result?.applicationMode === 'Dynamic';
  const angleDeg = Math.max(20, Math.min(180, Number(result?.bendAngleDeg) || 180));
  const angleRad = (angleDeg * Math.PI) / 180;
  const cuLayers = Math.max(1, Math.min(6, Number(result?.copperLayerCount) || 2));
  const unbonded = Boolean(result?.unbondedAirGap);

  // Normalize bend radius cleanly into 3D viewport (0.8 .. 2.4 units)
  const rawR = Math.max(0.3, Number(result?.bendRadiusMm) || 3.0);
  const R = Math.max(0.75, Math.min(2.35, 0.65 + Math.log10(rawR + 1.0) * 1.15));
  const flexThick3d = Math.max(0.10, Math.min(0.36, (Number(result?.totalFlexThicknessMm) || 0.16) * 0.75));
  const stripW = 3.2;
  const armLen = 2.4;

  // Strain-mapped tint for outer bend stress indicator
  const strainColor =
    result?.status === 'critical'
      ? 0xf44336
      : result?.status === 'warn'
      ? 0xf6c343
      : 0x34d399;

  const kaptonMat = new THREE.MeshStandardMaterial({
    color: 0xd97706, // Amber Kapton Polyimide
    roughness: 0.34,
    metalness: 0.12,
    transparent: true,
    opacity: 0.88,
  });
  const copperMat = new THREE.MeshStandardMaterial({
    color: 0xe89b5a,
    roughness: 0.28,
    metalness: 0.86,
  });
  const fr4Mat = new THREE.MeshStandardMaterial({
    color: 0x165336,
    roughness: 0.55,
    metalness: 0.08,
  });
  const epoxyBeadMat = new THREE.MeshStandardMaterial({
    color: 0x334155,
    roughness: 0.4,
    metalness: 0.15,
  });
  const goldMat = new THREE.MeshStandardMaterial({
    color: 0xeab308,
    roughness: 0.25,
    metalness: 0.9,
  });

  // Pivot group so dynamic flex gently oscillates around bend axis
  const flexGroup = new THREE.Group();
  flexGroup.position.set(0, 0.6, 0);
  root.add(flexGroup);

  // 1. Curved Kapton Bend Arc (or dual unbonded bookbinder air-gap sub-ribbons!)
  const subRibbons = unbonded && cuLayers >= 3 ? 2 : 1;
  for (let s = 0; s < subRibbons; s++) {
    const rSub = R + s * (flexThick3d * 0.72 + 0.16);
    const tSub = subRibbons === 2 ? flexThick3d * 0.55 : flexThick3d;
    const arcMesh = new THREE.Mesh(
      buildCurvedStripGeometry(rSub, tSub, stripW, angleRad, 40),
      kaptonMat
    );
    flexGroup.add(arcMesh);

    // Copper trace ribs running perpendicular to bend axis (5 parallel traces)
    for (let tr = -2; tr <= 2; tr++) {
      const zPos = tr * 0.52;
      const traceArc = new THREE.Mesh(
        buildCurvedStripGeometry(rSub + tSub * 0.45, 0.028, 0.16, angleRad, 32),
        copperMat
      );
      traceArc.position.z = zPos;
      flexGroup.add(traceArc);
    }
  }

  // 2. Strain Accent Glow Arc along outer bend radius
  const strainArc = new THREE.Mesh(
    buildCurvedStripGeometry(R + flexThick3d + 0.02, 0.032, stripW * 1.01, angleRad, 40),
    new THREE.MeshStandardMaterial({
      color: strainColor,
      emissive: strainColor,
      emissiveIntensity: 0.45,
      roughness: 0.3,
    })
  );
  flexGroup.add(strainArc);

  // 3. Entry Tangential Arm (at angle = 0 -> extends along -Y from x = R)
  const entryArm = new THREE.Mesh(
    new THREE.BoxGeometry(flexThick3d, armLen, stripW),
    kaptonMat
  );
  entryArm.position.set(R + flexThick3d / 2, -armLen / 2, 0);
  flexGroup.add(entryArm);

  // Exit Tangential Arm (at angle = angleRad)
  const exitPivot = new THREE.Group();
  exitPivot.rotation.z = angleRad;
  flexGroup.add(exitPivot);

  const exitArm = new THREE.Mesh(
    new THREE.BoxGeometry(flexThick3d, armLen, stripW),
    kaptonMat
  );
  exitArm.position.set(R + flexThick3d / 2, armLen / 2, 0);
  exitPivot.add(exitArm);

  // 4. Rigid Sections (for Type 4 Rigid-Flex) OR Polyimide Stiffeners (for Type 1-3)
  const rigidThk = isRigidFlex ? 0.52 : 0.24;
  const rigidLen = isRigidFlex ? 1.85 : 1.15;
  const rigidStart = isRigidFlex ? 0.55 : 1.15;

  const addEndBlock = (parent, yCenter, dirY) => {
    const block = new THREE.Mesh(
      new THREE.BoxGeometry(rigidThk, rigidLen, stripW * 1.06),
      isRigidFlex ? fr4Mat : epoxyBeadMat
    );
    block.position.set(R + flexThick3d / 2, yCenter, 0);
    parent.add(block);

    // Strain relief epoxy bead at rigid-to-flex transition
    if (isRigidFlex) {
      const bead = new THREE.Mesh(
        new THREE.CylinderGeometry(0.11, 0.11, stripW * 1.04, 14),
        epoxyBeadMat
      );
      bead.rotation.x = Math.PI / 2;
      bead.position.set(
        R + flexThick3d / 2,
        yCenter - dirY * (rigidLen / 2),
        0
      );
      parent.add(bead);

      // Plated Through-Hole vias in rigid zone (outside bend keepout!)
      for (const zV of [-1.0, 0, 1.0]) {
        const via = new THREE.Mesh(
          new THREE.CylinderGeometry(0.11, 0.11, rigidThk + 0.04, 16),
          goldMat
        );
        via.rotation.z = Math.PI / 2;
        via.position.set(R + flexThick3d / 2, yCenter + dirY * 0.28, zV);
        parent.add(via);
      }
    }
  };

  addEndBlock(flexGroup, -(rigidStart + rigidLen / 2), -1);
  addEndBlock(exitPivot, rigidStart + rigidLen / 2, 1);

  // 5. Bend Radius Mandrel Cylinder Guide (translucent cyan reference core)
  const mandrel = new THREE.Mesh(
    new THREE.CylinderGeometry(R - 0.04, R - 0.04, stripW * 1.12, 32),
    new THREE.MeshStandardMaterial({
      color: 0x53d1cc,
      transparent: true,
      opacity: 0.16,
      roughness: 0.2,
    })
  );
  mandrel.rotation.x = Math.PI / 2;
  flexGroup.add(mandrel);

  // Subtle breathing animation in Dynamic mode
  let tAnim = 0;
  const animate = (dt) => {
    tAnim += dt || 0.016;
    if (isDynamic) {
      exitPivot.rotation.z = angleRad + Math.sin(tAnim * 2.4) * 0.09;
    }
  };

  return { group: root, animate };
}
