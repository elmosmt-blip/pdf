// ============================================================================
// 3D CAD/EM Scene: EXT-8 HDI Microvia Reliability & Fine-Pitch BGA Fanout
// - Cutaway BGA IC package with solder ball grid seated on NSMD copper pads
// - Multi-tier HDI build-up (1..4 tiers) with live Staggered vs Stacked microvias
// - Laser-drilled frustum microvia cones + VIPPO copper/epoxy fill + buried core via
// - Escape traces fanning out on build-up signal layers
// - Pulsing IPC-WP-023 reflow Z-axis thermo-mechanical stress ring on weak interface!
// ============================================================================
import * as THREE from 'three';

export function buildExtHdiBgaScene(ctx, inputs, res) {
  const tiers = Math.max(1, Math.min(4, res.stackedTiers || 2));
  const isStacked = res.viaArrangement === 'Stacked';
  const isCuFill = res.fillType === 'Copper-Filled (Cu)';

  const pitchVis = Math.max(0.75, Math.min(1.45, (res.bgaPitchMm || 0.5) * 1.9));
  const ballR = Math.max(0.18, Math.min(pitchVis * 0.34, (res.bgaPadDiamMm || 0.26) * 0.95));
  const padR = ballR * 1.04;
  const uViaTopR = Math.max(0.08, Math.min(padR * 0.65, (res.microviaDiamMm || 0.10) * 1.1));
  const uViaBotR = uViaTopR * 0.72; // laser ablated frustum taper
  const layerH = Math.max(0.24, Math.min(0.46, (res.buildupDielMm || 0.075) * 4.0));
  const coreH = 0.72;

  const gridCount = 4; // clean 4x4 BGA corner cutaway
  const boardW = gridCount * pitchVis + 1.6;
  const boardD = ctx.cutaway ? (gridCount * pitchVis) * 0.65 + 1.1 : boardW;
  const totalBuildH = tiers * layerH;
  const topY = coreH * 0.5 + totalBuildH;

  // 1. Central Rigid Core Slab
  const coreMat = new THREE.MeshPhysicalMaterial({
    color: '#1b3b2c',
    roughness: 0.52,
    metalness: 0.04,
    transparent: true,
    opacity: ctx.cutaway ? 0.68 : 0.92,
  });
  const coreMesh = ctx.addMesh(
    new THREE.BoxGeometry(boardW, coreH, boardD),
    coreMat,
    [0, 0, ctx.cutaway ? -0.35 : 0]
  );
  coreMesh.userData.probe = {
    label: `HDI Core (${res.hdiArchitecture})`,
    value: `Lamination Cycles: ${res.laminationCycles} · Rel Cost: ${res.relativeCostIndex.toFixed(2)}×`,
  };

  // 2. Build-up Dielectric Tiers (Top & Bottom symmetric build-up visual)
  for (let t = 0; t < tiers; t++) {
    const yMid = coreH * 0.5 + (t + 0.5) * layerH;
    const buildupMat = new THREE.MeshPhysicalMaterial({
      color: t % 2 === 0 ? '#1e4d3a' : '#183f31',
      roughness: 0.38,
      transparent: true,
      opacity: ctx.cutaway ? 0.38 : 0.62,
      depthWrite: false,
    });
    const slab = ctx.addMesh(
      new THREE.BoxGeometry(boardW, layerH - 0.015, boardD),
      buildupMat,
      [0, yMid, ctx.cutaway ? -0.35 : 0],
      [0, 0, 0],
      false
    );
    slab.userData.probe = {
      label: `HDI Build-Up Tier ${tiers - t} (Laser Dielectric)`,
      value: `h = ${res.buildupDielMm.toFixed(3)} mm · AR = ${res.aspectRatio.toFixed(2)}:1 (IPC-2226A ≤ 1.0)`,
    };
  }

  // 3. BGA Package Body (Elevated cutaway slab on top of solder balls)
  const pkgY = topY + ballR * 1.85 + 0.24;
  const pkgMat = new THREE.MeshPhysicalMaterial({
    color: '#1e293b',
    roughness: 0.45,
    metalness: 0.15,
    transparent: true,
    opacity: ctx.cutaway ? 0.72 : 0.94,
  });
  const pkg = ctx.addMesh(
    new THREE.BoxGeometry(gridCount * pitchVis + 0.5, 0.34, boardD * 0.85),
    pkgMat,
    [0, pkgY, ctx.cutaway ? -0.35 : 0]
  );
  pkg.userData.probe = {
    label: `Fine-Pitch BGA (${res.bgaMatrixSize}×${res.bgaMatrixSize} · ${res.bgaPitchMm.toFixed(2)} mm pitch)`,
    value: `${res.totalBalls} balls (${res.signalBalls} I/O) · Escape: ${res.minSignalLayers} signal layers`,
  };

  // 4. Solder Balls, VIPPO / Dogbone Pads, and Staggered vs Stacked Laser Microvias!
  const solderMat = new THREE.MeshPhysicalMaterial({
    color: '#cbd5e1',
    roughness: 0.2,
    metalness: 0.88,
  });
  const fillMat = isCuFill
    ? ctx.mats.copper
    : new THREE.MeshPhysicalMaterial({ color: '#475569', roughness: 0.55, metalness: 0.15 });

  const stressRings = [];
  const startX = -((gridCount - 1) * pitchVis) * 0.5;
  const zRows = ctx.cutaway ? [-pitchVis * 0.75, pitchVis * 0.25] : [-pitchVis * 1.5, -pitchVis * 0.5, pitchVis * 0.5, pitchVis * 1.5];

  for (let ix = 0; ix < gridCount; ix++) {
    const bx = startX + ix * pitchVis;
    for (let rz = 0; rz < zRows.length; rz++) {
      const bz = zRows[rz];
      const isFrontRow = rz === zRows.length - 1;

      // BGA Solder Ball
      const ball = ctx.addMesh(
        new THREE.SphereGeometry(ballR, 18, 14),
        solderMat,
        [bx, topY + ballR * 0.92, bz]
      );
      ball.userData.probe = {
        label: `BGA Solder Ball (Pitch ${res.bgaPitchMm.toFixed(2)} mm)`,
        value: `Pad Ø${res.bgaPadDiamMm.toFixed(2)} mm · Strategy: ${res.fanoutStrategy}`,
      };

      // Top Copper Capture Pad
      ctx.addMesh(
        new THREE.CylinderGeometry(padR, padR, 0.04, 20),
        ctx.mats.gold,
        [bx, topY + 0.02, bz]
      );

      // Build multi-tier microvias beneath the front inspection row (and selected interior columns)
      if (isFrontRow || ix % 2 === 0) {
        let curX = bx;
        for (let t = 0; t < tiers; t++) {
          const tierTopY = topY - t * layerH;
          const tierBotY = tierTopY - layerH;
          const tierMidY = (tierTopY + tierBotY) * 0.5;
          // Staggered shifts each tier laterally + connects with copper trace!
          const nextX = isStacked ? curX : curX + (t % 2 === 0 ? 1 : -1) * pitchVis * 0.34;

          if (!isStacked && t > 0) {
            // Lateral stagger bridge trace between tier landing pad and next capture pad
            const segLen = Math.abs(nextX - curX);
            ctx.addMesh(
              new THREE.BoxGeometry(segLen, 0.035, uViaTopR * 1.4),
              ctx.mats.copper,
              [(curX + nextX) * 0.5, tierTopY, bz]
            );
            curX = nextX;
          }

          // Laser Microvia Cone (frustum)
          const mv = ctx.addMesh(
            new THREE.CylinderGeometry(uViaTopR, uViaBotR, layerH, 16),
            fillMat,
            [curX, tierMidY, bz]
          );
          mv.userData.probe = {
            label: `${res.viaArrangement} Laser Microvia (Tier ${t + 1}/${tiers})`,
            value: `Ø${(res.microviaDiamMm * 1000).toFixed(0)} µm · AR ${res.aspectRatio.toFixed(2)}:1 · ${res.fillType}`,
          };

          // Target Landing Pad at bottom of microvia tier
          const landPad = ctx.addMesh(
            new THREE.CylinderGeometry(uViaTopR * 1.45, uViaTopR * 1.45, 0.04, 18),
            ctx.mats.copper,
            [curX, tierBotY, bz]
          );

          // Escape Trace fanning outward toward +X/-X perimeter
          if (isFrontRow && (ix === 0 || ix === gridCount - 1)) {
            const dir = ix === 0 ? -1 : 1;
            const trLen = 0.85;
            ctx.addMesh(
              new THREE.BoxGeometry(trLen, 0.032, 0.075),
              ctx.mats.copper,
              [curX + dir * trLen * 0.5, tierBotY + 0.01, bz]
            );
          }

          // IPC-WP-023 Weak-Interface Thermo-Mechanical Reflow Stress Ring at target pad interface!
          if (ctx.showFields && isFrontRow) {
            const ringColor =
              res.status === 'critical' ? '#f43f5e' : res.status === 'warn' ? '#f59e0b' : '#53d1cc';
            const ring = ctx.addMesh(
              new THREE.TorusGeometry(uViaBotR * 1.45, 0.028, 10, 22),
              new THREE.MeshBasicMaterial({
                color: ringColor,
                transparent: true,
                opacity: res.status === 'critical' ? 0.92 : 0.55,
              }),
              [curX, tierBotY + 0.02, bz],
              [Math.PI / 2, 0, 0],
              false,
              false
            );
            ring.userData.probe = {
              label: `IPC-WP-023 Target Pad Interface (Risk ${res.riskScore.toFixed(0)}/100)`,
              value: `Z-Strain ${res.zStrainPct.toFixed(2)}% × ${res.reflowCycles} reflows · ${res.wp023Tier}`,
            };
            stressRings.push({ mesh: ring, baseScale: 1.0, phase: ix * 0.7 + t * 0.9 });
          }

          // Buried Core Mechanically Drilled Via beneath the bottom microvia tier
          if (t === tiers - 1) {
            const coreVia = ctx.addMesh(
              new THREE.CylinderGeometry(uViaTopR * 1.25, uViaTopR * 1.25, coreH + 0.04, 16),
              ctx.mats.copper,
              [curX, 0, bz]
            );
            coreVia.userData.probe = {
              label: 'Buried Core PTH Via',
              value: `Connects ${res.hdiArchitecture} top & bottom build-up stacks`,
            };
          }
          void landPad;
        }
      }
    }
  }

  // Animate thermal reflow Z-strain pulse on microvia-to-target interfaces
  if (stressRings.length > 0) {
    const pulseAmp = res.status === 'critical' ? 0.28 : res.status === 'warn' ? 0.16 : 0.08;
    ctx.addAnimator((t) => {
      for (const sr of stressRings) {
        const s = sr.baseScale + Math.sin(t * 3.4 + sr.phase) * pulseAmp;
        sr.mesh.scale.set(s, s, 1);
      }
    });
  }
}
