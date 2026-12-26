import * as THREE from 'three';

function fmtOhmShort(v) {
  if (!Number.isFinite(v)) return '—';
  if (v >= 1e6) return `${(v / 1e6).toFixed(2)} MΩ`;
  if (v >= 1e3) return `${(v / 1e3).toFixed(2)} kΩ`;
  return `${v.toFixed(v >= 100 ? 0 : 1)} Ω`;
}

// Authentic 3-/4-digit EIA SMD chip resistor silkscreen code (e.g. 1000Ω -> "102", 890Ω -> "891", 37.4Ω -> "37R4")
function formatSmdResCode(ohms) {
  if (!Number.isFinite(ohms) || ohms <= 0) return '000';
  if (ohms < 1) {
    return `R${Math.round(ohms * 100).toString().padStart(2, '0')}`;
  }
  if (ohms < 10) {
    const s = ohms.toFixed(1).replace('.', 'R');
    return s;
  }
  if (ohms < 100) {
    const r = Math.round(ohms * 10) / 10;
    if (Math.abs(r - Math.round(r)) < 0.05) return `${Math.round(r)}0`;
    return r.toFixed(1).replace('.', 'R');
  }
  const exp = Math.floor(Math.log10(ohms));
  const sig = Math.round(ohms / 10 ** (exp - 1));
  if (sig >= 100) return `${Math.round(sig / 10)}${exp}`;
  return `${sig}${Math.max(0, exp - 1)}`;
}

// Crisp glossy jet-black SMD resistor topcoat texture with bright white printed EIA code
function createSmdResTopTexture(code) {
  if (typeof document === 'undefined') return null;
  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 128;
  const g = canvas.getContext('2d');
  if (!g) return null;
  // Deep jet-black glass-epoxy overcoat (distinct from tan ceramic MLCC!)
  g.fillStyle = '#0c1017';
  g.fillRect(0, 0, 256, 128);
  // Subtle micro-bevel border
  g.strokeStyle = 'rgba(255,255,255,0.12)';
  g.lineWidth = 4;
  g.strokeRect(4, 4, 248, 120);
  // Crisp white laser/screen-printed SMD resistance code
  g.fillStyle = '#f8fafc';
  g.font = '700 72px "IBM Plex Mono", Consolas, monospace';
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  g.fillText(code, 128, 67);
  const tex = new THREE.CanvasTexture(canvas);
  tex.anisotropy = 4;
  tex.needsUpdate = true;
  return tex;
}

/**
 * Dedicated 3D Laboratory PCB Scene for Module 18: Ohm's Law & 9 Circuit Topologies
 * Renders authentic evaluation boards for EVERY subtab:
 *  1. LED Bias     — +V/GND lab posts, SMD 1206 thermal-glowing resistor, PLCC-2 SMD LED
 *                    with reflector cup, colored semiconductor die (matched to Vf), Au bond wire,
 *                    emission cone + real PointLight, and directional DC current arrows.
 *  2. R Series     — Dynamic N-resistor series ladder with per-resistor V_drop glow & series current.
 *  3. R Parallel   — True dual-bus (+V / GND) parallel branches with Kirchhoff branch-speed currents.
 *  4. PI / T Atten — 50Ω RF microstrip board with brass SMA connectors, stitched GND bus, 3-resistor
 *                    Pi/T topology, and live input vs 1/K attenuated output RF wave tubes!
 *  5. C Ser / Par  — Real MLCC ceramic capacitor arrays in series or dual-bus parallel with E-field glow.
 *  6. L Ser / Par  — Real helical copper solenoid arrays in series or dual-bus parallel with B-field glow.
 */
export function buildOhmsLawScene(ctx, inputs, res) {
  const addTag = (pos, text, color = '#eceae4', scale = 1.28) => {
    if (typeof ctx.addCadTag === 'function') ctx.addCadTag(pos, text, color, scale);
  };

  const sub = res.activeSubtab || 'LED Bias';
  const isAtten = sub === 'PI Atten' || sub === 'T Atten';
  const isParallel = sub.includes('Parallel');

  // Shared materials (Studio Dark RF PCB aesthetic)
  const maskMat = new THREE.MeshStandardMaterial({ color: '#113a27', roughness: 0.56, metalness: 0.08 });
  const coreMat = new THREE.MeshStandardMaterial({ color: '#1e2c26', roughness: 0.65, metalness: 0.04 });
  const traceCuMat = new THREE.MeshStandardMaterial({ color: '#d98845', roughness: 0.25, metalness: 0.88 });
  const silverMat = new THREE.MeshStandardMaterial({ color: '#cfd8e3', roughness: 0.2, metalness: 0.92 });
  const brassMat = new THREE.MeshStandardMaterial({ color: '#d4af37', roughness: 0.24, metalness: 0.92 });
  const resBodyMat = new THREE.MeshStandardMaterial({ color: '#1b2029', roughness: 0.45, metalness: 0.14 });
  const aluminaMat = new THREE.MeshStandardMaterial({ color: '#e5e7eb', roughness: 0.38, metalness: 0.06 });
  const mlccMat = new THREE.MeshStandardMaterial({ color: '#c89b6a', roughness: 0.4, metalness: 0.05 });
  const ferriteMat = new THREE.MeshStandardMaterial({ color: '#2b3442', roughness: 0.4, metalness: 0.25 });
  const coilCuMat = new THREE.MeshStandardMaterial({ color: '#ea8d42', roughness: 0.22, metalness: 0.94 });

  // PCB Evaluation Board Substrate
  const pcbW = 8.4;
  const pcbD = isParallel || isAtten ? 4.4 : 3.6;
  const pcbH = 0.36;
  const trY = 0.018;

  ctx.addMesh(new THREE.BoxGeometry(pcbW, pcbH * 0.55, pcbD), maskMat, [0, -pcbH * 0.275, 0]);
  ctx.addMesh(new THREE.BoxGeometry(pcbW, pcbH * 0.45, pcbD), coreMat, [0, -pcbH * 0.775, 0]);

  // Helper: Draw orthogonal copper trace segment
  const addTrace = (x1, z1, x2, z2, w = 0.22, mat = traceCuMat, probe = null) => {
    const dx = x2 - x1;
    const dz = z2 - z1;
    const len = Math.hypot(dx, dz);
    if (len < 1e-4) return null;
    const m = ctx.addMesh(
      new THREE.BoxGeometry(len + w * 0.5, 0.032, w),
      mat,
      [(x1 + x2) / 2, trY, (z1 + z2) / 2],
      [0, -Math.atan2(dz, dx), 0]
    );
    if (probe) m.userData.probe = probe;
    return m;
  };

  // Helper: Laboratory Banana / Screw Binding Post (+V Red or GND Blue/Gold)
  const addBindingPost = (x, z, isPos, labelText, probe) => {
    const ringColor = isPos ? '#ef4444' : '#3b82f6';
    const postPad = ctx.addMesh(new THREE.CylinderGeometry(0.36, 0.38, 0.05, 22), ctx.mats.gold, [x, trY + 0.01, z]);
    const collar = ctx.addMesh(
      new THREE.CylinderGeometry(0.28, 0.3, 0.26, 20),
      new THREE.MeshStandardMaterial({ color: ringColor, roughness: 0.35, metalness: 0.2 }),
      [x, trY + 0.16, z]
    );
    const stud = ctx.addMesh(new THREE.CylinderGeometry(0.14, 0.14, 0.48, 16), brassMat, [x, trY + 0.36, z]);
    const cap = ctx.addMesh(new THREE.CylinderGeometry(0.21, 0.21, 0.12, 18), brassMat, [x, trY + 0.58, z]);
    [postPad, collar, stud, cap].forEach((m) => {
      if (probe) m.userData.probe = probe;
    });
    if (labelText) addTag([x, trY + 0.96, z], labelText, isPos ? '#fca5a5' : '#93c5fd', 1.15);
  };

  // Helper: Brass Edge-Launch SMA Coaxial RF Connector (for PI & T Attenuators!)
  const addSmaConnector = (sideSign, labelText, probe) => {
    const xBase = sideSign * (pcbW / 2 - 0.12);
    const body = ctx.addMesh(new THREE.BoxGeometry(0.42, 0.44, 0.56), brassMat, [xBase, trY + 0.22, 0]);
    const barrel = ctx.addMesh(
      new THREE.CylinderGeometry(0.2, 0.2, 0.65, 20),
      brassMat,
      [xBase + sideSign * 0.48, trY + 0.22, 0],
      [0, 0, Math.PI / 2]
    );
    const ptfe = ctx.addMesh(
      new THREE.CylinderGeometry(0.13, 0.13, 0.67, 16),
      aluminaMat,
      [xBase + sideSign * 0.48, trY + 0.22, 0],
      [0, 0, Math.PI / 2]
    );
    const pin = ctx.addMesh(
      new THREE.CylinderGeometry(0.045, 0.045, 0.85, 12),
      ctx.mats.gold,
      [xBase + sideSign * 0.2, trY + 0.22, 0],
      [0, 0, Math.PI / 2]
    );
    [body, barrel, ptfe, pin].forEach((m) => {
      if (probe) m.userData.probe = probe;
    });
    addTag([xBase + sideSign * 0.35, trY + 0.85, 0], labelText, sideSign < 0 ? '#6edcd8' : '#fde047', 1.18);
  };

  // Helper: Authentic Low-Profile Jet-Black SMD Chip Resistor (Yageo/Vishay 1206/0805)
  // Flat ceramic profile + glossy jet-black RuO2 overcoat + crisp white printed EIA code ("102", "891", "37R4")!
  // Zero brown/tan tint so it is 100% unmistakable vs a tall tan MLCC capacitor!
  const addSmdResistor = (x, z, rotY = 0, len = 1.08, heatNorm = 0, probe = null, ohmsVal = 1000) => {
    const g = new THREE.Group();
    g.position.set(x, trY + 0.016, z);
    g.rotation.y = rotY;
    const w = len * 0.52;
    const h = 0.165; // Authentic flat chip-resistor profile (much flatter than a chunky MLCC!)

    // ENIG PCB solder pads beneath resistor
    const padL = new THREE.Mesh(new THREE.BoxGeometry(len * 0.28, 0.032, w * 1.18), ctx.mats.gold);
    padL.position.set(-len * 0.44, 0, 0);
    const padR = new THREE.Mesh(new THREE.BoxGeometry(len * 0.28, 0.032, w * 1.18), ctx.mats.gold);
    padR.position.set(+len * 0.44, 0, 0);

    // Thin white Al2O3 alumina ceramic wafer core (visible as crisp white side trim!)
    const base = new THREE.Mesh(new THREE.BoxGeometry(len * 0.84, h * 0.72, w), aluminaMat);
    base.position.y = h * 0.42;

    // Glossy jet-black resistive protective overcoat on top face with white printed EIA code!
    const code = formatSmdResCode(ohmsVal);
    const labelTex = createSmdResTopTexture(code);
    const sideBlackMat = new THREE.MeshStandardMaterial({ color: '#0c1017', roughness: 0.34, metalness: 0.12 });
    const topPrintMat = labelTex
      ? new THREE.MeshStandardMaterial({ color: '#ffffff', map: labelTex, roughness: 0.32, metalness: 0.08 })
      : sideBlackMat;
    const topCoat = new THREE.Mesh(
      new THREE.BoxGeometry(len * 0.72, h * 0.34, w * 0.96),
      labelTex
        ? [sideBlackMat, sideBlackMat, topPrintMat, sideBlackMat, sideBlackMat, sideBlackMat]
        : sideBlackMat
    );
    topCoat.position.y = h * 0.92;

    // Slim nickel-tin wrap-around end terminations + concave solder fillets on pads
    const capL = new THREE.Mesh(new THREE.BoxGeometry(len * 0.14, h * 1.06, w * 1.03), silverMat);
    capL.position.set(-len * 0.44, h * 0.54, 0);
    const capR = new THREE.Mesh(new THREE.BoxGeometry(len * 0.14, h * 1.06, w * 1.03), silverMat);
    capR.position.set(+len * 0.44, h * 0.54, 0);

    const filletL = new THREE.Mesh(new THREE.BoxGeometry(len * 0.09, h * 0.42, w * 0.98), silverMat);
    filletL.position.set(-len * 0.53, h * 0.22, 0);
    const filletR = new THREE.Mesh(new THREE.BoxGeometry(len * 0.09, h * 0.42, w * 0.98), silverMat);
    filletR.position.set(+len * 0.53, h * 0.22, 0);

    g.add(padL, padR, base, topCoat, capL, capR, filletL, filletR);

    // Optional thermal overload halo ONLY when dissipating high power (> 175 mW) in Fields mode
    // (never tints the jet-black resistor body brown!)
    let heatHaloMat = null;
    if (ctx.showFields && heatNorm > 0.7) {
      heatHaloMat = new THREE.MeshBasicMaterial({
        color: '#f97316',
        transparent: true,
        opacity: Math.min(0.45, (heatNorm - 0.6) * 0.5),
        depthWrite: false,
      });
      const halo = new THREE.Mesh(new THREE.TorusGeometry(len * 0.42, 0.025, 8, 28), heatHaloMat);
      halo.rotation.x = Math.PI / 2;
      halo.position.y = h + 0.08;
      g.add(halo);
    }

    if (probe) {
      g.traverse((o) => {
        if (o.isMesh) o.userData.probe = probe;
      });
    }
    ctx.root.add(g);
    return { group: g, filmMat: heatHaloMat };
  };

  // Helper: Authentic SMD MLCC Capacitor (with cutaway plates & E-field glow!)
  const addSmdCap = (x, z, rotY = 0, len = 1.02, probe = null) => {
    const g = new THREE.Group();
    g.position.set(x, trY + 0.02, z);
    g.rotation.y = rotY;
    const w = len * 0.56;
    const h = 0.38;

    const body = new THREE.Mesh(new THREE.BoxGeometry(len * 0.62, h, w), mlccMat);
    body.position.y = h / 2;
    const capL = new THREE.Mesh(new THREE.BoxGeometry(len * 0.22, h * 1.04, w * 1.04), silverMat);
    capL.position.set(-len * 0.39, h / 2, 0);
    const capR = new THREE.Mesh(new THREE.BoxGeometry(len * 0.22, h * 1.04, w * 1.04), silverMat);
    capR.position.set(+len * 0.39, h / 2, 0);
    g.add(body, capL, capR);

    let eGlow = null;
    if (ctx.showFields) {
      eGlow = new THREE.MeshBasicMaterial({ color: '#38e8e0', transparent: true, opacity: 0.45, depthWrite: false });
      const glowBand = new THREE.Mesh(new THREE.BoxGeometry(len * 0.54, 0.04, w * 0.86), eGlow);
      glowBand.position.y = h + 0.025;
      g.add(glowBand);
    }
    if (probe) {
      g.traverse((o) => {
        if (o.isMesh) o.userData.probe = probe;
      });
    }
    ctx.root.add(g);
    return { group: g, eGlow };
  };

  // Helper: Authentic SMD Wirewound Copper Solenoid Inductor (with B-field halo!)
  const addSmdInductor = (x, z, rotY = 0, len = 1.08, probe = null) => {
    const g = new THREE.Group();
    g.position.set(x, trY + 0.02, z);
    g.rotation.y = rotY;
    const h = 0.46;
    const rCore = 0.16;

    const flL = new THREE.Mesh(new THREE.BoxGeometry(0.18, h, 0.46), silverMat);
    flL.position.set(-len * 0.42, h / 2, 0);
    const flR = new THREE.Mesh(new THREE.BoxGeometry(0.18, h, 0.46), silverMat);
    flR.position.set(+len * 0.42, h / 2, 0);
    const core = new THREE.Mesh(new THREE.CylinderGeometry(rCore, rCore, len * 0.7, 18), ferriteMat);
    core.rotation.z = Math.PI / 2;
    core.position.y = h / 2;
    g.add(flL, flR, core);

    // 6-turn helical copper wire
    const hPts = [];
    const turns = 6;
    const wLen = len * 0.64;
    for (let i = 0; i <= turns * 12; i++) {
      const u = i / (turns * 12);
      const ang = u * turns * Math.PI * 2;
      hPts.push(new THREE.Vector3(-wLen / 2 + u * wLen, h / 2 + Math.sin(ang) * (rCore + 0.045), Math.cos(ang) * (rCore + 0.045)));
    }
    const coil = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(hPts), 64, 0.028, 6, false), coilCuMat);
    g.add(coil);

    let bGlow = null;
    if (ctx.showFields) {
      bGlow = new THREE.MeshBasicMaterial({ color: '#f6c343', transparent: true, opacity: 0.45, depthWrite: false });
      const ring = new THREE.Mesh(new THREE.TorusGeometry(0.32, 0.018, 8, 28), bGlow);
      ring.position.y = h / 2;
      g.add(ring);
    }
    if (probe) {
      g.traverse((o) => {
        if (o.isMesh) o.userData.probe = probe;
      });
    }
    ctx.root.add(g);
    return { group: g, bGlow };
  };

  // Shared animation arrays
  const currentArrows = [];
  const upVec = new THREE.Vector3(0, 1, 0);
  const arrowGeo = new THREE.ConeGeometry(0.068, 0.17, 10);

  const addFlowArrow = (curve, count, color, speed, opacity = 0.92) => {
    const mat = new THREE.MeshBasicMaterial({ color, transparent: true, opacity });
    for (let i = 0; i < count; i++) {
      const m = ctx.addMesh(arrowGeo, mat, [0, trY + 0.07, 0], [0, 0, 0], false);
      currentArrows.push({ mesh: m, curve, offset: i / count, speed, mat });
    }
  };

  // Special per-mode animatable handles
  let ledLight = null;
  let ledDieMat = null;
  let ledConeMat = null;
  let resHeatMat = null;
  let attenWaveInMat = null;
  let attenWaveOutMat = null;
  const fieldMats = [];

  // ==========================================================================
  // SUBTAB 1: LED BIAS — +V Post -> Thermal SMD Resistor -> PLCC-2 SMD LED -> GND
  // ==========================================================================
  if (sub === 'LED Bias') {
    const led = res.led;
    const isLit = led.supplyV > led.vf && led.currentMa > 0.05;
    const heatNorm = Math.min(1.2, led.resistorPowerW / 0.25);

    const posProbe = { label: `DC Supply (+V = ${led.supplyV.toFixed(1)} V)`, value: `Total Power = ${((led.resistorPowerW + led.ledPowerW) * 1000).toFixed(1)} mW` };
    const gndProbe = { label: 'Ground Return (GND · 0.0 V)', value: `Return Current I = ${led.currentMa.toFixed(2)} mA` };
    const resProbe = {
      label: `Current-Limiting Resistor R (${fmtOhmShort(led.resistorOhms)})`,
      value: `ΔV_R = ${led.vDropRes.toFixed(2)} V · P_R = ${(led.resistorPowerW * 1000).toFixed(1)} mW · Min Pkg: ${led.recommendedPkg.label}`,
    };
    const ledProbe = {
      label: `PLCC-2 SMD LED (${led.color.name})`,
      value: `Vf = ${led.vf.toFixed(2)} V · I_f = ${led.currentMa.toFixed(2)} mA · P_LED = ${(led.ledPowerW * 1000).toFixed(1)} mW`,
    };

    // +V and GND Binding Posts
    addBindingPost(-3.45, 0, true, `+${led.supplyV.toFixed(1)}V`, posProbe);
    addBindingPost(+3.45, 0, false, 'GND (0V)', gndProbe);

    // Copper PCB Tracks (+V -> R -> Anode Node -> LED -> Cathode -> GND)
    addTrace(-3.45, 0, -2.05, 0, 0.26, traceCuMat, posProbe);
    addTrace(-0.85, 0, +0.9, 0, 0.26, traceCuMat, {
      label: `LED Anode Node (+${led.vf.toFixed(2)} V)`,
      value: `After R drops ${led.vDropRes.toFixed(2)} V from +${led.supplyV.toFixed(1)} V supply`,
    });
    addTrace(+2.0, 0, +3.45, 0, 0.26, traceCuMat, gndProbe);

    // SMD 1206 Resistor R_bias (jet-black chip resistor with live printed EIA code!)
    const rBuilt = addSmdResistor(-1.45, 0, 0, 1.32, heatNorm, resProbe, led.resistorOhms);
    resHeatMat = rBuilt.filmMat;
    addTag(
      [-1.45, 0.88, -0.35],
      `R = ${fmtOhmShort(led.resistorOhms)} · ${(led.resistorPowerW * 1000).toFixed(0)} mW`,
      led.resistorPowerW > 0.25 ? '#f87171' : '#f6c343',
      1.26
    );

    // Authentic PLCC-2 / 5050 SMD LED Assembly on Right (+1.45, 0)
    const lx = 1.45;
    const ledGroup = new THREE.Group();
    ledGroup.position.set(lx, trY + 0.02, 0);

    // ENIG Anode (+) and Cathode (-) solder pads
    const padA = new THREE.Mesh(new THREE.BoxGeometry(0.4, 0.04, 0.92), ctx.mats.gold);
    padA.position.set(-0.62, 0, 0);
    const padK = new THREE.Mesh(new THREE.BoxGeometry(0.4, 0.04, 0.92), ctx.mats.gold);
    padK.position.set(+0.62, 0, 0);

    // White PLCC Reflector Body + Dark Cathode Chamfer Mark on Right (+X)
    const whitePkgMat = new THREE.MeshStandardMaterial({ color: '#e8edf2', roughness: 0.35, metalness: 0.08 });
    const pkgBase = new THREE.Mesh(new THREE.BoxGeometry(1.18, 0.36, 0.98), whitePkgMat);
    pkgBase.position.y = 0.18;
    const cathodeBar = new THREE.Mesh(
      new THREE.BoxGeometry(0.14, 0.37, 0.99),
      new THREE.MeshStandardMaterial({ color: '#2b3442', roughness: 0.5 })
    );
    cathodeBar.position.set(0.52, 0.18, 0);

    // Inner Reflector Cavity Cup (dark metallic recess holding LED semiconductor die!)
    const cupFloor = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.26, 0.06, 24), ctx.mats.gold);
    cupFloor.position.y = 0.36;

    // Semiconductor LED Die (glows intensely with color matching Vf!)
    ledDieMat = new THREE.MeshStandardMaterial({
      color: isLit ? led.color.hex : '#334155',
      emissive: isLit ? led.color.hex : '#000000',
      emissiveIntensity: isLit ? 0.9 + led.brightness * 2.2 : 0,
      roughness: 0.15,
    });
    const die = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.1, 0.22), ledDieMat);
    die.position.set(-0.04, 0.42, 0);

    // Authentic Gold Bond Wire arch from Die to Cathode lead frame!
    const bwCurve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(-0.04, 0.46, 0),
      new THREE.Vector3(+0.12, 0.64, 0.04),
      new THREE.Vector3(+0.28, 0.40, 0),
    ]);
    const bondWire = new THREE.Mesh(new THREE.TubeGeometry(bwCurve, 16, 0.015, 6, false), ctx.mats.gold);

    // Transparent Silicone Dome Lens (more open in Cutaway so Die & Au Bond Wire shine cleanly!)
    const domeMat = new THREE.MeshPhysicalMaterial({
      color: isLit ? led.color.glow : '#cbd5e1',
      emissive: isLit ? led.color.hex : '#000000',
      emissiveIntensity: isLit ? 0.25 + led.brightness * 0.65 : 0,
      roughness: 0.08,
      metalness: 0.02,
      transparent: true,
      opacity: ctx.cutaway ? 0.34 : 0.62,
      depthWrite: false,
    });
    const dome = new THREE.Mesh(new THREE.SphereGeometry(0.42, 24, 18, 0, Math.PI * 2, 0, Math.PI * 0.56), domeMat);
    dome.position.y = 0.35;

    ledGroup.add(padA, padK, pkgBase, cathodeBar, cupFloor, die, bondWire, dome);
    ledGroup.traverse((o) => {
      if (o.isMesh) o.userData.probe = ledProbe;
    });
    ctx.root.add(ledGroup);

    // Dynamic PointLight + Optical Emission Cone when LED is ON & Fields ON!
    if (isLit) {
      ledLight = new THREE.PointLight(led.color.glow, 1.4 + led.brightness * 4.2, 6.8);
      ledLight.position.set(lx, 1.25, 0);
      ctx.root.add(ledLight);

      if (ctx.showFields) {
        ledConeMat = new THREE.MeshBasicMaterial({
          color: led.color.glow,
          transparent: true,
          opacity: 0.14 + Math.min(0.28, led.brightness * 0.2),
          depthWrite: false,
          side: THREE.DoubleSide,
        });
        const cone = ctx.addMesh(
          new THREE.CylinderGeometry(0.85, 0.22, 1.35, 24, 1, true),
          ledConeMat,
          [lx, trY + 1.15, 0],
          [0, 0, 0],
          false
        );
        cone.userData.probe = {
          label: `Optical Emission (${led.color.name})`,
          value: `I_f = ${led.currentMa.toFixed(1)} mA · Efficiency ${led.efficiencyPct.toFixed(0)}% (Vf / +V)`,
        };
      }
    }

    addTag(
      [lx, 1.05, -0.45],
      isLit ? `LED ${led.color.name} · Vf ${led.vf.toFixed(1)}V · ${led.currentMa.toFixed(1)} mA` : 'LED OFF (+V ≤ Vf)',
      isLit ? led.color.glow : '#f87171',
      1.26
    );

    // Directional DC Current Flow Arrows along the PCB trace
    if (ctx.showFields && isLit) {
      const flowCurve = new THREE.CatmullRomCurve3([
        new THREE.Vector3(-3.15, trY + 0.08, 0),
        new THREE.Vector3(-2.1, trY + 0.08, 0),
        new THREE.Vector3(0, trY + 0.08, 0),
        new THREE.Vector3(+0.85, trY + 0.08, 0),
        new THREE.Vector3(+2.15, trY + 0.08, 0),
        new THREE.Vector3(+3.15, trY + 0.08, 0),
      ]);
      addFlowArrow(flowCurve, 7, '#fde047', 0.18 + Math.min(0.55, led.currentMa * 0.015));
    }

  // ==========================================================================
  // SUBTAB 2 & 6 & 8: SERIES NETWORKS (R Series, C Series, L Series)
  // ==========================================================================
  } else if (!isAtten && !isParallel) {
    const isR = sub === 'R Series';
    const isC = sub === 'C Series';
    const items = isR ? res.rSeries.drops : isC ? res.cap.values : res.ind.values;
    const shown = items.slice(0, 6);
    const n = shown.length;

    addBindingPost(-3.65, 0, true, isR ? `+${res.rSeries.supplyV}V` : 'PORT A', {
      label: isR ? `Series Supply (+${res.rSeries.supplyV} V)` : 'Series Network Port A',
      value: isR ? `I_series = ${(res.rSeries.currentA * 1000).toFixed(2)} mA · R_eq = ${fmtOhmShort(res.rSeries.totalOhms)}` : `${sub} Input`,
    });
    addBindingPost(+3.65, 0, false, isR ? 'GND (0V)' : 'PORT B', {
      label: isR ? 'Ground Return (0 V)' : 'Series Network Port B',
      value: isR ? `Total P = ${(res.rSeries.totalPowerW * 1000).toFixed(1)} mW` : `${sub} Output`,
    });

    // Continuous series backbone trace
    addTrace(-3.65, 0, +3.65, 0, 0.22);

    const span = 5.4;
    const compLen = Math.min(1.06, (span / Math.max(n, 2)) * 0.68);
    shown.forEach((item, idx) => {
      const x = n === 1 ? 0 : -span / 2 + (idx / (n - 1)) * span;
      if (isR) {
        const heat = Math.min(1.2, item.powerW / 0.2);
        const p = {
          label: `${item.name} = ${fmtOhmShort(item.r)}`,
          value: `ΔV = ${item.vDrop.toFixed(2)} V (${item.vSharePct.toFixed(0)}%) · P = ${(item.powerW * 1000).toFixed(1)} mW`,
        };
        addSmdResistor(x, 0, 0, compLen, heat, p, item.r);
        // Proportional Voltage-Drop bar indicator hovering cleanly behind each series resistor!
        if (ctx.showFields) {
          const barH = 0.16 + (item.vSharePct / 100) * 1.1;
          const bMat = new THREE.MeshBasicMaterial({ color: '#53d1cc', transparent: true, opacity: 0.72 });
          const bar = ctx.addMesh(new THREE.BoxGeometry(0.18, barH, 0.14), bMat, [x, trY + barH / 2 + 0.04, -0.78], [0, 0, 0], false);
          bar.userData.probe = p;
        }
        addTag([x, 0.78, 0.45], `${item.name}: ${item.vDrop.toFixed(1)}V`, '#6edcd8', 0.96);
      } else if (isC) {
        const p = {
          label: `C${idx + 1} = ${item} ${res.cap.unit}`,
          value: `Series Equivalent C_ser = ${res.cap.seriesTotal.toFixed(3)} ${res.cap.unit}`,
        };
        const built = addSmdCap(x, 0, 0, compLen, p);
        if (built.eGlow) fieldMats.push(built.eGlow);
        addTag([x, 0.78, 0.42], `C${idx + 1}: ${item}${res.cap.unit}`, '#6edcd8', 0.96);
      } else {
        const p = {
          label: `L${idx + 1} = ${item} ${res.ind.unit}`,
          value: `Series Equivalent L_ser = ${res.ind.seriesTotal.toFixed(3)} ${res.ind.unit}`,
        };
        const built = addSmdInductor(x, 0, 0, compLen, p);
        if (built.bGlow) fieldMats.push(built.bGlow);
        addTag([x, 0.85, 0.42], `L${idx + 1}: ${item}${res.ind.unit}`, '#f6c343', 0.96);
      }
    });

    if (ctx.showFields) {
      const serCurve = new THREE.CatmullRomCurve3([
        new THREE.Vector3(-3.3, trY + 0.08, 0),
        new THREE.Vector3(0, trY + 0.08, 0),
        new THREE.Vector3(+3.3, trY + 0.08, 0),
      ]);
      addFlowArrow(serCurve, 7, isC ? '#53d1cc' : '#fde047', 0.28);
    }

  // ==========================================================================
  // SUBTAB 3 & 7 & 9: PARALLEL BUS NETWORKS (R Parallel, C Parallel, L Parallel)
  // True Top (+V Bus) & Bottom (GND Bus) Rails with Perpendicular Branches!
  // ==========================================================================
  } else if (!isAtten && isParallel) {
    const isR = sub === 'R Parallel';
    const isC = sub === 'C Parallel';
    const items = isR ? res.rParallel.branches : isC ? res.cap.values : res.ind.values;
    const shown = items.slice(0, 6);
    const n = shown.length;
    const zTop = -1.25;
    const zBot = +1.25;

    addBindingPost(-3.65, zTop, true, isR ? `+${res.rParallel.supplyV}V BUS` : 'BUS A', {
      label: isR ? `Parallel +V Bus (+${res.rParallel.supplyV} V)` : 'Parallel Bus A',
      value: isR ? `Total I = ${(res.rParallel.currentA * 1000).toFixed(1)} mA · R_par = ${fmtOhmShort(res.rParallel.totalOhms)}` : `${sub} Rail A`,
    });
    addBindingPost(+3.65, zBot, false, isR ? 'GND BUS' : 'BUS B', {
      label: isR ? 'Parallel GND Bus (0 V)' : 'Parallel Bus B',
      value: isR ? `Total Power = ${(res.rParallel.totalPowerW * 1000).toFixed(0)} mW` : `${sub} Rail B`,
    });

    // Wide Horizontal Bus Bars (+V top, GND bottom)
    addTrace(-3.65, zTop, +3.35, zTop, 0.34);
    addTrace(-3.35, zBot, +3.65, zBot, 0.34);

    const span = 5.2;
    const maxIBranch = isR ? Math.max(...shown.map((b) => b.iBranchA), 1e-6) : 1;

    shown.forEach((item, idx) => {
      const x = n === 1 ? 0 : -span / 2 + (idx / (n - 1)) * span;
      // Vertical copper branch trace connecting Top Bus to Bottom Bus
      addTrace(x, zTop, x, zBot, 0.2);

      if (isR) {
        const heat = Math.min(1.2, item.powerW / 0.25);
        const p = {
          label: `${item.name} = ${fmtOhmShort(item.r)} (Parallel Branch)`,
          value: `I = ${(item.iBranchA * 1000).toFixed(1)} mA (${item.iSharePct.toFixed(0)}%) · P = ${(item.powerW * 1000).toFixed(0)} mW`,
        };
        addSmdResistor(x, 0, Math.PI / 2, 1.15, heat, p, item.r);
        addTag([x, 0.72, zTop - 0.35], `${item.name}: ${(item.iBranchA * 1000).toFixed(0)}mA`, '#fde047', 0.9);
        if (ctx.showFields) {
          const bCurve = new THREE.CatmullRomCurve3([
            new THREE.Vector3(x, trY + 0.09, zTop + 0.1),
            new THREE.Vector3(x, trY + 0.09, 0),
            new THREE.Vector3(x, trY + 0.09, zBot - 0.1),
          ]);
          const speedRatio = 0.18 + 0.65 * (item.iBranchA / maxIBranch);
          addFlowArrow(bCurve, 2, '#fde047', speedRatio, 0.4 + 0.6 * (item.iBranchA / maxIBranch));
        }
      } else if (isC) {
        const p = {
          label: `C${idx + 1} = ${item} ${res.cap.unit}`,
          value: `Parallel Equivalent C_par = ${res.cap.parallelTotal.toFixed(2)} ${res.cap.unit}`,
        };
        const built = addSmdCap(x, 0, Math.PI / 2, 1.12, p);
        if (built.eGlow) fieldMats.push(built.eGlow);
        addTag([x, 0.76, zTop - 0.32], `C${idx + 1}: ${item}`, '#6edcd8', 0.92);
      } else {
        const p = {
          label: `L${idx + 1} = ${item} ${res.ind.unit}`,
          value: `Parallel Equivalent L_par = ${res.ind.parallelTotal.toFixed(2)} ${res.ind.unit}`,
        };
        const built = addSmdInductor(x, 0, Math.PI / 2, 1.14, p);
        if (built.bGlow) fieldMats.push(built.bGlow);
        addTag([x, 0.84, zTop - 0.32], `L${idx + 1}: ${item}`, '#f6c343', 0.92);
      }
    });

  // ==========================================================================
  // SUBTAB 4 & 5: RF 50Ω PI ATTENUATOR & T ATTENUATOR (SMA Ports + RF Waves!)
  // ==========================================================================
  } else {
    const isPi = sub === 'PI Atten';
    const att = res.atten;
    const zGnd = 1.45;

    // Brass SMA Coaxial Input & Output Connectors
    addSmaConnector(-1, `RF IN (${att.z0}Ω)`, {
      label: `RF Input Port 1 (Z0 = ${att.z0} Ω)`,
      value: `V_in = 1.00× (0 dB ref) · Matched Zin = ${att.z0} Ω`,
    });
    addSmaConnector(+1, `RF OUT (−${att.attenDb} dB)`, {
      label: `RF Output Port 2 (−${att.attenDb} dB)`,
      value: `V_out = ${att.voltageRatio.toFixed(4)}× (${(att.powerRatio * 100).toFixed(1)}% Power)`,
    });

    // 50Ω Microstrip RF Signal Path + Wide Stitched Front GND Bus
    addTrace(-4.0, 0, +4.0, 0, 0.28);
    addTrace(-3.9, zGnd, +3.9, zGnd, 0.52, ctx.mats.gold, {
      label: 'RF Ground Return Bus & Stitching Vias',
      value: 'Low-inductance shunt return path for balanced RF attenuation',
    });
    const viaPadGeo = new THREE.CylinderGeometry(0.11, 0.11, 0.04, 14);
    const viaHoleGeo = new THREE.CylinderGeometry(0.05, 0.05, 0.045, 10);
    const darkMat = new THREE.MeshBasicMaterial({ color: '#05080c' });
    for (let vx = -3.2; vx <= 3.21; vx += 0.92) {
      ctx.addMesh(viaPadGeo, ctx.mats.gold, [vx, trY + 0.01, zGnd], [0, 0, 0], false);
      ctx.addMesh(viaHoleGeo, darkMat, [vx, trY + 0.014, zGnd], [0, 0, 0], false);
    }

    if (isPi) {
      // PI topology: R1 shunt (left) — R2 series (center) — R1 shunt (right)
      addTrace(-1.7, 0, -1.7, zGnd, 0.22);
      addTrace(+1.7, 0, +1.7, zGnd, 0.22);
      const pR1 = { label: `R1 Shunt (×2) = ${fmtOhmShort(att.piR1Shunt)}`, value: `1% E96: ${fmtOhmShort(att.piR1E96)} · Shunt to GND` };
      const pR2 = { label: `R2 Series (Bridge) = ${fmtOhmShort(att.piR2Series)}`, value: `1% E96: ${fmtOhmShort(att.piR2E96)} · Series RF bridge` };
      addSmdResistor(-1.7, 0.72, Math.PI / 2, 1.04, 0.25, pR1, att.piR1Shunt);
      addSmdResistor(0, 0, 0, 1.18, 0.35, pR2, att.piR2Series);
      addSmdResistor(+1.7, 0.72, Math.PI / 2, 1.04, 0.25, pR1, att.piR1Shunt);
      addTag([-1.7, 0.78, 0.72], `R1: ${fmtOhmShort(att.piR1Shunt)}`, '#6edcd8', 1.05);
      addTag([0, 0.85, -0.35], `R2: ${fmtOhmShort(att.piR2Series)}`, '#f6c343', 1.12);
      addTag([+1.7, 0.78, 0.72], `R1: ${fmtOhmShort(att.piR1Shunt)}`, '#6edcd8', 1.05);
    } else {
      // T topology: R1 series (left) — R2 shunt (center) — R1 series (right)
      addTrace(0, 0, 0, zGnd, 0.22);
      const pR1 = { label: `R1 Series (×2) = ${fmtOhmShort(att.tR1Series)}`, value: `1% E96: ${fmtOhmShort(att.tR1E96)} · Series RF leg` };
      const pR2 = { label: `R2 Shunt (Center) = ${fmtOhmShort(att.tR2Shunt)}`, value: `1% E96: ${fmtOhmShort(att.tR2E96)} · Shunt to GND` };
      addSmdResistor(-1.65, 0, 0, 1.12, 0.3, pR1, att.tR1Series);
      addSmdResistor(0, 0.72, Math.PI / 2, 1.04, 0.25, pR2, att.tR2Shunt);
      addSmdResistor(+1.65, 0, 0, 1.12, 0.3, pR1, att.tR1Series);
      addTag([-1.65, 0.82, -0.35], `R1: ${fmtOhmShort(att.tR1Series)}`, '#f6c343', 1.08);
      addTag([0, 0.78, 0.78], `R2: ${fmtOhmShort(att.tR2Shunt)}`, '#6edcd8', 1.08);
      addTag([+1.65, 0.82, -0.35], `R1: ${fmtOhmShort(att.tR1Series)}`, '#f6c343', 1.08);
    }

    // Live Visual RF Wave Comparison (Full Input Amplitude vs 1/K Attenuated Output Amplitude!)
    if (ctx.showFields) {
      const mkWave = (x0, x1, amp, color, probe) => {
        const pts = [];
        for (let i = 0; i <= 36; i++) {
          const u = i / 36;
          pts.push(new THREE.Vector3(x0 + u * (x1 - x0), 0.75 + Math.sin(u * Math.PI * 4) * amp, -1.05));
        }
        const m = new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.88 });
        const tube = ctx.addMesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 44, 0.032, 8, false), m, [0, 0, 0], [0, 0, 0], false);
        tube.userData.probe = probe;
        return m;
      };
      const outAmp = Math.max(0.04, 0.44 * att.voltageRatio);
      attenWaveInMat = mkWave(-3.6, -0.45, 0.44, '#53d1cc', {
        label: 'RF Input Wave (0 dB)',
        value: 'V_in = 1.00× (100% Reference Amplitude)',
      });
      attenWaveOutMat = mkWave(+0.45, +3.6, outAmp, '#f6c343', {
        label: `Attenuated RF Output (−${att.attenDb} dB)`,
        value: `V_out = ${att.voltageRatio.toFixed(3)}× (${(att.powerRatio * 100).toFixed(1)}% Power)`,
      });
    }
  }

  // ==========================================================================
  // CONTINUOUS PHYSICS ANIMATION
  // ==========================================================================
  ctx.addAnimator((t) => {
    for (const ca of currentArrows) {
      const u = ((ca.offset + t * ca.speed) % 1 + 1) % 1;
      const pos = ca.curve.getPointAt(u);
      const tan = ca.curve.getTangentAt(u).normalize();
      ca.mesh.position.copy(pos);
      ca.mesh.quaternion.setFromUnitVectors(upVec, tan);
    }

    if (ledLight && ledDieMat) {
      const b = res.led?.brightness ?? 0.5;
      const pulse = 0.94 + 0.06 * Math.sin(t * 6.5);
      ledLight.intensity = (1.4 + b * 4.2) * pulse;
      ledDieMat.emissiveIntensity = (0.9 + b * 2.2) * pulse;
      if (ledConeMat) ledConeMat.opacity = (0.14 + Math.min(0.28, b * 0.2)) * pulse;
    }

    if (resHeatMat && ctx.showFields && res.activeSubtab === 'LED Bias') {
      const heat = Math.min(1.2, (res.led?.resistorPowerW ?? 0) / 0.25);
      if (heat > 0.7) {
        resHeatMat.opacity = Math.min(0.5, (heat - 0.6) * 0.5) * (0.75 + 0.25 * Math.sin(t * 4.2));
      }
    }

    if (attenWaveInMat && attenWaveOutMat) {
      attenWaveInMat.opacity = 0.72 + 0.22 * Math.sin(t * 5);
      attenWaveOutMat.opacity = 0.72 + 0.22 * Math.sin(t * 5 - 1.2);
    }

    if (fieldMats.length > 0) {
      const op = 0.28 + 0.42 * (0.5 + 0.5 * Math.sin(t * 4.0));
      for (const fm of fieldMats) fm.opacity = op;
    }
  });

  return { pos: [0.25, 3.95, 6.85], target: [0, 0.22, 0.05] };
}
