// ============================================================================
// 3D CAD/EM Scene: EXT-9 SerDes Channel Budget, Djordjevic-Sarkar & Touchstone
// - Complete End-to-End TX IC -> BGA Via -> Differential Channel -> Connector -> RX IC
// - Visualizes via stub length (with/without backdrill!), connector discontinuity,
//   and live animated traveling PAM4/NRZ signal envelope decaying per SDD21 (dB)
//   plus reflected SDD11 standing-wave ripples!
// ============================================================================
import * as THREE from 'three';

export function buildExtSerdesChannelScene(ctx, inputs, res) {
  const boardL = 8.4;
  const boardW = 3.8;
  const boardH = 0.56;
  const topY = boardH / 2;

  // 1. High-Speed Low-Loss PCB Substrate & GND Plane
  const subMat = new THREE.MeshPhysicalMaterial({
    color: res.tanDAtNyquist <= 0.005 ? '#163847' : '#184434',
    roughness: 0.44,
    metalness: 0.05,
    transparent: true,
    opacity: ctx.cutaway ? 0.58 : 0.9,
  });
  const board = ctx.addMesh(new THREE.BoxGeometry(boardL, boardH, boardW), subMat, [0, 0, 0]);
  board.userData.probe = {
    label: `Causal Djordjevic-Sarkar Laminate (${res.protocolLabel})`,
    value: `Dk(${res.nyquistGhz}GHz)=${res.erAtNyquist.toFixed(3)}, tanδ=${res.tanDAtNyquist.toFixed(4)}`,
  };

  // Internal Reference Ground Plane visible in cutaway
  ctx.addMesh(
    new THREE.BoxGeometry(boardL - 0.04, 0.035, boardW - 0.04),
    ctx.mats.copper,
    [0, topY - 0.14, 0]
  );

  // 2. TX IC (Left) & RX IC (Right) SerDes BGA Packages
  const icMat = new THREE.MeshPhysicalMaterial({
    color: '#111827',
    roughness: 0.36,
    metalness: 0.25,
  });
  const lidMat = new THREE.MeshPhysicalMaterial({
    color: '#64748b',
    roughness: 0.28,
    metalness: 0.85,
  });

  const xTx = -boardL * 0.40;
  const xRx = boardL * 0.40;
  for (const [xPos, role] of [
    [xTx, 'TX SerDes IC'],
    [xRx, 'RX SerDes IC (CTLE + DFE)'],
  ]) {
    const pkg = ctx.addMesh(new THREE.BoxGeometry(1.15, 0.28, 1.35), icMat, [xPos, topY + 0.16, 0]);
    ctx.addMesh(new THREE.BoxGeometry(0.88, 0.06, 1.05), lidMat, [xPos, topY + 0.32, 0]);
    pkg.userData.probe = {
      label: role,
      value: `${res.dataRateGbps} Gbps ${res.modulation} · Pkg Loss ${res.pkgLossDb.toFixed(1)} dB · CTLE ${res.reqCtleDb.toFixed(1)} dB`,
    };
  }

  // 3. Differential Pair Transmission Channel (D+ and D-)
  const pairOffsetZ = 0.22;
  const chanLen = xRx - xTx - 1.1;
  const traceW = 0.11;
  for (const zSign of [-1, 1]) {
    const tr = ctx.addMesh(
      new THREE.BoxGeometry(chanLen, 0.045, traceW),
      zSign < 0 ? ctx.mats.copper : ctx.mats.gold,
      [0, topY + 0.025, zSign * pairOffsetZ]
    );
    tr.userData.probe = {
      label: `Differential Channel (${res.zDiffActualOhm.toFixed(0)} Ω vs ${res.zDiffTargetOhm} Ω)`,
      value: `L=${res.traceLengthIn.toFixed(1)} in · Trace Loss=${res.traceLossDb.toFixed(2)} dB (${res.traceLossPerInDb.toFixed(2)} dB/in)`,
    };
  }

  // 4. Transition Via Pairs + Stub / Backdrill Visualization
  const nViaVis = Math.min(4, Math.max(0, res.viaPairs || 0));
  if (nViaVis > 0) {
    const stubH = res.backdrilled ? 0.09 : Math.min(boardH * 0.82, Math.max(0.18, (inputs.viaStubMils || 28) * 0.01));
    const viaBarrelH = boardH - (res.backdrilled ? 0.28 : 0.02);
    for (let i = 0; i < nViaVis; i++) {
      const u = (i + 1) / (nViaVis + 1);
      const vx = THREE.MathUtils.lerp(xTx + 0.95, xRx - 0.95, u);
      for (const zSign of [-1, 1]) {
        const vBarrel = ctx.addMesh(
          new THREE.CylinderGeometry(0.075, 0.075, viaBarrelH, 14),
          ctx.mats.copper,
          [vx, topY - viaBarrelH * 0.5, zSign * pairOffsetZ]
        );
        vBarrel.userData.probe = {
          label: `Transition Via Pair #${i + 1} (${res.backdrilled ? 'Backdrilled' : 'Un-backdrilled Stub'})`,
          value: `Via Loss ${res.viaLossDb.toFixed(2)} dB · Stub f_q=${res.fStubResGhz.toFixed(1)} GHz`,
        };
        if (!res.backdrilled) {
          // Highlight resonant copper stub hanging beneath signal exit layer
          const stub = ctx.addMesh(
            new THREE.CylinderGeometry(0.088, 0.088, stubH, 14),
            new THREE.MeshBasicMaterial({ color: '#f43f5e', transparent: true, opacity: 0.72 }),
            [vx, -boardH * 0.5 + stubH * 0.5, zSign * pairOffsetZ],
            [0, 0, 0],
            false
          );
          stub.userData.probe = vBarrel.userData.probe;
        }
      }
    }
  }

  // 5. Mid-Channel CEM / High-Speed Connector(s)
  const nConn = Math.min(2, Math.max(0, res.connectorCount || 0));
  if (nConn > 0) {
    const connMat = new THREE.MeshPhysicalMaterial({ color: '#334155', roughness: 0.4, metalness: 0.35 });
    for (let c = 0; c < nConn; c++) {
      const cx = nConn === 1 ? 0 : c === 0 ? -1.15 : 1.15;
      const housing = ctx.addMesh(new THREE.BoxGeometry(0.46, 0.42, 1.35), connMat, [cx, topY + 0.21, 0]);
      housing.userData.probe = {
        label: `High-Speed Connector #${c + 1}`,
        value: `Connector Loss: ${res.connLossDb.toFixed(2)} dB @ ${res.nyquistGhz} GHz`,
      };
    }
  }

  // 6. Animated Signal Attenuation Envelope (SDD21 Decay) & Reflection Wave (SDD11)
  if (ctx.showFields) {
    const passColor =
      res.status === 'critical' ? '#f43f5e' : res.status === 'warn' ? '#f59e0b' : '#53d1cc';
    const ilLinear = Math.pow(10, -Math.min(40, Math.max(1, res.totalInsertionLossDb || 15)) / 20);
    // Keep visual amplitude clearly legible at RX even at -30 dB
    const endAmpScale = Math.max(0.18, Math.min(0.95, Math.pow(ilLinear, 0.38)));

    const nBars = 22;
    const waveBars = [];
    for (let i = 0; i < nBars; i++) {
      const u = i / (nBars - 1);
      const bx = THREE.MathUtils.lerp(xTx + 0.65, xRx - 0.65, u);
      const envScale = THREE.MathUtils.lerp(1.0, endAmpScale, u);
      const bar = ctx.addMesh(
        new THREE.BoxGeometry(0.12, 0.52 * envScale, 0.08),
        new THREE.MeshBasicMaterial({
          color: passColor,
          transparent: true,
          opacity: THREE.MathUtils.lerp(0.88, 0.42, u),
        }),
        [bx, topY + 0.26 * envScale + 0.08, 0],
        [0, 0, 0],
        false,
        false
      );
      bar.userData.probe = {
        label: `SerDes Signal Envelope (SDD21 = ${res.sdd21NyquistDb.toFixed(1)} dB)`,
        value: `Total IL ${res.totalInsertionLossDb.toFixed(1)} / ${res.totalBudgetDb} dB · RL ${res.returnLossNyquistDb.toFixed(1)} dB`,
      };
      waveBars.push({ mesh: bar, u, envScale });
    }

    // Reflected wave spark moving backward from discontinuity toward TX proportional to SDD11
    const reflSpark = ctx.addMesh(
      new THREE.SphereGeometry(0.085, 14, 14),
      new THREE.MeshBasicMaterial({ color: '#f59e0b' }),
      [0, topY + 0.25, -pairOffsetZ],
      [0, 0, 0],
      false,
      false
    );

    ctx.addAnimator((t) => {
      for (const wb of waveBars) {
        const modWave = 0.55 + 0.45 * Math.sin(wb.u * Math.PI * 5 - t * 5.2);
        const hScale = Math.max(0.12, modWave);
        wb.mesh.scale.y = hScale;
        wb.mesh.position.y = topY + 0.08 + 0.26 * wb.envScale * hScale;
      }
      const ur = (t * 0.45) % 1;
      reflSpark.position.x = THREE.MathUtils.lerp(0, xTx + 0.65, ur);
      reflSpark.position.y = topY + 0.22 + Math.sin(ur * Math.PI) * 0.14;
    });
  }
}
