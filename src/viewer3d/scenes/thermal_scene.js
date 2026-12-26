// ============================================================================
// Dedicated 3D CAD Scene — PCB Thermal Management Studio (Ansys/Flotherm Style)
// Crisp solid cross-sectional cutaway at z = 0 (Cutaway ON) or full 360° board
// (Cutaway OFF), featuring:
//   - Vivid FLIR Ironbow auto-ranged thermal maps on BOTH the top PCB surface
//     AND the vertical z = 0 cross-section wall (showing real thermal diffusion
//     down through copper vias into L2/L3/L4 planes vs trapped heat at 0 vias!)
//   - Zero floating geometry: every half-sectioned copper via column connects
//     solidly from L1 Exposed Pad through L2/L3 planes straight to L4 GND
//   - Bold Silicon Die (FLIR Tj), Copper DAP, Cyan TIM, Gold Bond Wires, QFN Leads
//   - Compact, tight-framed cooling physics (Natural Plumes, Forced Air Wake,
//     Extruded Aluminum Heatsink) so the assembly fills ~78% of the viewport
// ============================================================================
import * as THREE from 'three';

function flirRgb(tNorm) {
  const t = Math.max(0, Math.min(1, tNorm));
  // Scientific FLIR Ironbow palette: deep navy -> steel blue -> teal -> amber -> orange -> crimson -> white-hot yellow
  const stops = [
    [0.0, [15, 29, 54]],
    [0.18, [22, 78, 122]],
    [0.36, [34, 152, 138]],
    [0.54, [214, 178, 36]],
    [0.72, [245, 118, 22]],
    [0.88, [232, 48, 42]],
    [1.0, [255, 244, 158]],
  ];
  for (let i = 0; i < stops.length - 1; i++) {
    const [t0, c0] = stops[i];
    const [t1, c1] = stops[i + 1];
    if (t <= t1) {
      const u = (t - t0) / Math.max(1e-6, t1 - t0);
      return [
        Math.round(c0[0] + (c1[0] - c0[0]) * u),
        Math.round(c0[1] + (c1[1] - c0[1]) * u),
        Math.round(c0[2] + (c1[2] - c0[2]) * u),
      ];
    }
  }
  return [255, 244, 158];
}

function flirHex(tNorm) {
  const [r, g, b] = flirRgb(tNorm);
  return `#${r.toString(16).padStart(2, '0')}${g.toString(16).padStart(2, '0')}${b.toString(16).padStart(2, '0')}`;
}

/**
 * Top or Bottom horizontal FLIR surface heatmap with crisp isothermal contour rings.
 * When `halfCut` is true, maps z in [-halfSide .. 0] so the hotspot sits squarely on the z = 0 cut edge!
 */
function createTopFlirTexture({ peakNorm, edgeNorm, spreadFactor, forcedAir = false, halfCut = false }) {
  if (typeof document === 'undefined') return null;
  const w = 256;
  const h = halfCut ? 160 : 256;
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const c = canvas.getContext('2d');
  if (!c) return null;

  const img = c.createImageData(w, h);
  const data = img.data;
  const cx = forcedAir ? w * 0.44 : w * 0.5;
  const cy = halfCut ? h - 1 : h * 0.5;
  const rxScale = w * 0.5;
  const ryScale = halfCut ? h : h * 0.5;

  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      let dx = (x - cx) / rxScale;
      const dy = (y - cy) / ryScale;
      if (forcedAir && dx > 0) dx *= 0.68; // Elongated downwind warm wake
      const dist = Math.sqrt(dx * dx + dy * dy);
      const decay = Math.exp(-Math.pow(dist, 1.55) * (2.6 / spreadFactor));
      const localT = edgeNorm + (peakNorm - edgeNorm) * decay;
      const [r, g, b] = flirRgb(localT);
      const idx = (y * w + x) * 4;
      data[idx] = r;
      data[idx + 1] = g;
      data[idx + 2] = b;
      data[idx + 3] = 255;
    }
  }
  c.putImageData(img, 0, 0);

  // Subtle crisp isothermal contour rings
  c.strokeStyle = 'rgba(255, 255, 255, 0.2)';
  c.lineWidth = 1.4;
  for (const frac of [0.26, 0.5, 0.74]) {
    c.beginPath();
    c.ellipse(
      cx + (forcedAir ? rxScale * frac * 0.16 : 0),
      cy,
      rxScale * frac * (forcedAir ? 1.16 : 1),
      ryScale * frac,
      0,
      0,
      Math.PI * 2
    );
    c.stroke();
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.anisotropy = 4;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

/**
 * Vertical 2D FLIR Thermal Cross-Section Texture mapped directly onto the z = 0 PCB cut wall!
 * Visually reveals the difference between:
 *  - Many thermal vias: bright vertical heat column flowing straight from EPAD into L2/L3/L4!
 *  - 0 thermal vias: heat sharply trapped near top pad with cool dielectric barrier below!
 */
function createCrossSectionFlirTexture({ tcNorm, tbNorm, edgeNorm, hasVias, viaFrac, padWidthFrac }) {
  if (typeof document === 'undefined') return null;
  const w = 256;
  const h = 96;
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const c = canvas.getContext('2d');
  if (!c) return null;

  const img = c.createImageData(w, h);
  const data = img.data;
  const halfPadPx = Math.max(18, (padWidthFrac * w) / 2);

  for (let y = 0; y < h; y++) {
    const v = y / (h - 1); // 0 = top (L1), 1 = bottom (L4)
    for (let x = 0; x < w; x++) {
      const dxPx = Math.abs(x - w / 2);
      const inPad = dxPx <= halfPadPx;
      const distOut = Math.max(0, (dxPx - halfPadPx) / (w / 2 - halfPadPx));

      // Vertical conduction profile: vias conduct heat strongly downward; bare FR-4 drops off sharply
      const zAtten = hasVias
        ? 1.0 - v * (0.28 - 0.14 * viaFrac)
        : Math.exp(-v * 2.5);

      const centerT = tbNorm * 0.45 + (tcNorm - tbNorm * 0.45) * zAtten;
      const lateralDecay = inPad
        ? 1.0
        : Math.exp(-Math.pow(distOut, 1.35) * (2.2 - 0.5 * v));

      // L2/L3/L4 copper planes carry heat laterally farther than bare FR-4
      const planeBoost =
        Math.abs(v - 0.34) < 0.045 || Math.abs(v - 0.66) < 0.045 || v > 0.91
          ? 0.08 * lateralDecay
          : 0;

      const localT = Math.min(
        1,
        edgeNorm + (centerT - edgeNorm) * lateralDecay + planeBoost
      );
      const [r, g, b] = flirRgb(localT);
      // Slight woven-fiberglass darkening so the bright copper via barrels pop right off the wall
      const weave = ((x >> 2) + (y >> 2)) % 2 === 0 ? 0.92 : 0.84;
      const idx = (y * w + x) * 4;
      data[idx] = Math.round(r * weave);
      data[idx + 1] = Math.round(g * weave);
      data[idx + 2] = Math.round(b * weave);
      data[idx + 3] = 255;
    }
  }
  c.putImageData(img, 0, 0);

  // Subtle dashed isotherm contours inside the cross-section
  c.strokeStyle = 'rgba(255, 255, 255, 0.22)';
  c.lineWidth = 1;
  c.setLineDash([4, 3]);
  for (const rFrac of [0.22, 0.42, 0.64]) {
    c.beginPath();
    c.ellipse(w / 2, 0, (w / 2) * rFrac, h * (hasVias ? 1.15 : 0.7) * rFrac, 0, 0, Math.PI);
    c.stroke();
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.anisotropy = 4;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createPackageMarkingTexture({ powerW, tjC, maxTjC, coolingMode, pkgLabel = 'QFN-32', isMetalLid = false }) {
  if (typeof document === 'undefined') return null;
  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 256;
  const c = canvas.getContext('2d');
  if (!c) return null;

  c.fillStyle = isMetalLid ? '#9aa8b8' : '#1d2430';
  c.fillRect(0, 0, 256, 256);

  c.strokeStyle = isMetalLid ? 'rgba(15, 23, 42, 0.35)' : 'rgba(148, 163, 184, 0.28)';
  c.lineWidth = 6;
  c.strokeRect(10, 10, 236, 236);

  c.fillStyle = isMetalLid ? '#1e293b' : '#cbd5e1';
  c.beginPath();
  c.arc(36, 36, 10, 0, Math.PI * 2);
  c.fill();

  c.textAlign = 'center';
  c.textBaseline = 'middle';
  c.fillStyle = isMetalLid ? '#0f172a' : '#e2e8f0';
  c.font = 'bold 28px ui-monospace, SFMono-Regular, monospace';
  c.fillText(pkgLabel, 128, 84);

  c.fillStyle = isMetalLid
    ? tjC > maxTjC ? '#991b1b' : '#0f172a'
    : tjC > maxTjC ? '#f87171' : tjC > maxTjC * 0.85 ? '#fbbf24' : '#6edcd8';
  c.font = 'bold 34px ui-monospace, SFMono-Regular, monospace';
  c.fillText(`Tj ${tjC.toFixed(1)}°C`, 128, 136);

  c.fillStyle = isMetalLid ? '#334155' : '#94a3b8';
  c.font = 'bold 20px ui-monospace, SFMono-Regular, monospace';
  const modeTag = coolingMode === 'Natural Convection' ? 'NATURAL' : coolingMode === 'Forced Air' ? 'FORCED AIR' : 'HEATSINK';
  c.fillText(`${powerW.toFixed(1)}W · ${modeTag}`, 128, 190);

  const tex = new THREE.CanvasTexture(canvas);
  tex.anisotropy = 4;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function buildThermalScene(ctx, inputs, res, globalOpts) {
  const Ta = res.ambientTempC ?? globalOpts?.ambientTempC ?? 22;
  const Tg = res.substrateTgC ?? globalOpts?.tg ?? 130;
  const subName = globalOpts?.substrateId || 'FR-4 STD';

  // Auto-ranged FLIR camera span (just like real thermal imagers: Ta -> active peak Tj)
  // Guarantees dramatic, unmistakable hotspot contrast at every power level!
  const flirSpan = Math.max(25, (res.junctionTempC || 90) - Ta);
  const autoNorm = (tempC) => Math.max(0, Math.min(1, (tempC - Ta) / flirSpan));

  const tjNorm = Math.max(0.86, autoNorm(res.junctionTempC));
  const tcNorm = Math.max(0.68, autoNorm(res.copperTempC));
  const tbNorm = Math.max(0.32, autoNorm(res.boardTempC));
  const edgeNorm = Math.max(0.06, Math.min(0.24, tbNorm * 0.32));

  const isForced = res.coolingMode === 'Forced Air';
  const isHeatsink = res.coolingMode === 'Heatsink';
  const vCount = Math.min(64, Math.max(0, Math.round(res.viaCount || 0)));
  const pkgType = inputs?.packageType || res?.packageType || 'qfn32';
  const pkgMeta = {
    qfn32: { label: 'QFN-32', fullName: 'QFN-32 Exposed-Pad IC' },
    d2pak: { label: 'D2PAK', fullName: 'D2PAK (TO-263) Power MOSFET' },
    bga: { label: 'BGA SoC', fullName: 'Flip-Chip BGA SoC (Nickel IHS)' },
    sot223: { label: 'SOT-223', fullName: 'SOT-223 Power LDO Regulator' },
  }[pkgType] || { label: 'QFN-32', fullName: 'QFN-32 Exposed-Pad IC' };

  const setProbe = (mesh, label, value) => {
    if (!mesh) return;
    mesh.userData.probeLabel = label;
    mesh.userData.probeValue = value;
  };

  // Bold, well-proportioned CAD dimensions so every layer is unmistakably legible
  const side = Math.min(5.2, Math.max(4.0, 3.6 + Math.sqrt(res.boardAreaSqIn || 9) * 0.38));
  const halfSide = side / 2;
  const cutDepth = ctx.cutaway ? side * 0.56 : side;
  const zBackCenter = ctx.cutaway ? -cutDepth / 2 : 0;

  const pcbH = 0.68; // Bold stackup cross-section height
  const cuH = 0.055;
  const icSide = Math.min(1.9, Math.max(1.25, 0.92 + Math.sqrt(res.sourceAreaMm2 || 36) * 0.095));
  const icH = 0.44;
  const timH = 0.055;
  const padSide = icSide * 1.18;

  // Materials
  const coreDarkMat = new THREE.MeshStandardMaterial({
    ...(ctx.coreTex ? { map: ctx.coreTex } : {}),
    color: '#22362a',
    roughness: 0.72,
    metalness: 0.05,
  });
  const copperMat = new THREE.MeshStandardMaterial({
    color: '#e68a40',
    roughness: 0.25,
    metalness: 0.88,
  });
  const innerCuMat = new THREE.MeshStandardMaterial({
    color: '#cf7432',
    roughness: 0.32,
    metalness: 0.84,
  });
  const icEpoxyMat = new THREE.MeshStandardMaterial({
    color: '#202734',
    roughness: 0.5,
    metalness: 0.14,
  });
  const solderTimMat = new THREE.MeshStandardMaterial({
    color: '#53d1cc',
    emissive: '#1e6e6b',
    emissiveIntensity: 0.28,
    roughness: 0.34,
    metalness: 0.38,
  });
  const pinMat = new THREE.MeshStandardMaterial({
    color: '#dbe4ef',
    roughness: 0.22,
    metalness: 0.9,
  });
  const dieHex = flirHex(tjNorm);
  const dieMat = new THREE.MeshStandardMaterial({
    color: dieHex,
    emissive: dieHex,
    emissiveIntensity: 0.75 + tjNorm * 0.45,
    roughness: 0.22,
    metalness: 0.25,
  });
  const alumMat = new THREE.MeshStandardMaterial({
    color: '#b4c2d1',
    roughness: 0.28,
    metalness: 0.86,
  });

  // FLIR Textures
  const spreadFactor = Math.min(1.5, Math.max(0.75, 0.85 + (res.cuThickMils || 2.1) * 0.15));
  const topHeatTex = createTopFlirTexture({
    peakNorm: tcNorm,
    edgeNorm,
    spreadFactor,
    forcedAir: isForced,
    halfCut: ctx.cutaway,
  });
  const botHeatTex = createTopFlirTexture({
    peakNorm: vCount > 0 ? Math.min(0.9, tbNorm * 1.35) : tbNorm * 0.75,
    edgeNorm: edgeNorm * 0.85,
    spreadFactor: spreadFactor * 1.1,
    forcedAir: isForced,
    halfCut: ctx.cutaway,
  });
  const wallFlirTex = createCrossSectionFlirTexture({
    tcNorm,
    tbNorm,
    edgeNorm,
    hasVias: vCount > 0,
    viaFrac: Math.min(1, vCount / 25),
    padWidthFrac: padSide / side,
  });

  const topHeatMat = new THREE.MeshStandardMaterial({
    ...(topHeatTex ? { map: topHeatTex } : { color: flirHex(tcNorm) }),
    roughness: 0.38,
    metalness: 0.12,
  });
  const wallFlirMat = new THREE.MeshStandardMaterial({
    ...(wallFlirTex ? { map: wallFlirTex } : { color: flirHex(tbNorm) }),
    roughness: 0.45,
    metalness: 0.08,
  });
  const botHeatMat = new THREE.MeshStandardMaterial({
    ...(botHeatTex ? { map: botHeatTex } : { color: '#c47134' }),
    roughness: 0.36,
    metalness: 0.35,
  });

  // --------------------------------------------------------------------------
  // 1. Solid Multilayer PCB Stackup (Clean z = 0 Cross-Section or Full 360°)
  // --------------------------------------------------------------------------
  const coreMesh = ctx.addMesh(
    new THREE.BoxGeometry(side, pcbH, cutDepth),
    coreDarkMat,
    [0, -pcbH / 2, zBackCenter]
  );
  setProbe(
    coreMesh,
    `PCB Core (${subName})`,
    `k = ${(res.kSub ?? 0.3).toFixed(2)} W/m·K · Tg = ${Tg}°C · R_sub = ${res.rSubCW.toFixed(1)} °C/W`
  );

  // Vivid FLIR Top Surface Map
  const topMapGeo = new THREE.PlaneGeometry(side, cutDepth);
  topMapGeo.rotateX(-Math.PI / 2);
  const topMap = ctx.addMesh(topMapGeo, topHeatMat, [0, 0.008, zBackCenter], [0, 0, 0], false);
  setProbe(
    topMap,
    'Top Surface FLIR Thermal Map',
    `Pad Tc = ${res.copperTempC.toFixed(1)}°C → Board Tb = ${res.boardTempC.toFixed(1)}°C (Ta = ${Ta.toFixed(0)}°C)`
  );

  // Solid L4 Bottom Copper Ground Heat Spreader Plate
  const botCuY = -pcbH - cuH / 2;
  const botGnd = ctx.addMesh(
    new THREE.BoxGeometry(side + 0.02, cuH, cutDepth + 0.02),
    copperMat,
    [0, botCuY, zBackCenter]
  );
  setProbe(
    botGnd,
    'L4 Bottom Copper Heat Spreader',
    `Tb = ${res.boardTempC.toFixed(1)}°C · Rejects ${(res.qBotFrac * 100).toFixed(0)}% (${res.qBotW.toFixed(2)} W)`
  );

  // Bottom FLIR heat-spreader footprint visible when orbiting under the board
  const botMapGeo = new THREE.PlaneGeometry(side - 0.04, cutDepth - 0.04);
  botMapGeo.rotateX(Math.PI / 2);
  ctx.addMesh(botMapGeo, botHeatMat, [0, -pcbH - cuH - 0.004, zBackCenter], [0, 0, 0], false);

  if (ctx.cutaway) {
    // 2D FLIR Thermal Diffusion Contour directly on the z = 0 front cross-section wall!
    const wallGeo = new THREE.PlaneGeometry(side, pcbH);
    const wallMesh = ctx.addMesh(wallGeo, wallFlirMat, [0, -pcbH / 2, 0.006], [0, 0, 0], false);
    setProbe(
      wallMesh,
      'FLIR Cross-Section Thermal Gradient',
      vCount > 0
        ? `Heat conducts down ${vCount}× copper vias into L2/L3/L4 planes (−${(res.viaSavingsC || 0).toFixed(1)}°C)`
        : `0 thermal vias — FR-4 core traps heat near top pad (R_sub = ${res.rSubCW.toFixed(1)} °C/W)`
    );

    // Crisp Metallic L1 Top Rim, L2 GND Plane & L3 PWR Plane bands right on the cut face!
    const l2Y = -pcbH * 0.34;
    const l3Y = -pcbH * 0.66;
    const l2Band = ctx.addMesh(new THREE.BoxGeometry(side + 0.03, 0.034, 0.03), innerCuMat, [0, l2Y, 0.008]);
    const l3Band = ctx.addMesh(new THREE.BoxGeometry(side + 0.03, 0.034, 0.03), innerCuMat, [0, l3Y, 0.008]);
    setProbe(l2Band, 'L2 Internal GND Copper Plane', `Lateral spreading R_sp = ${res.rSpreadingCW.toFixed(2)} °C/W`);
    setProbe(l3Band, 'L3 Internal PWR Copper Plane', `Copper thickness ${(res.cuThickMils || 2.1).toFixed(2)} mils`);

    // Subtle crisp cyan CAD section outline framing the z = 0 cut wall
    ctx.addLineSegments(
      [
        new THREE.Vector3(-halfSide, 0.01, 0.012),
        new THREE.Vector3(halfSide, 0.01, 0.012),
        new THREE.Vector3(-halfSide, -pcbH, 0.012),
        new THREE.Vector3(halfSide, -pcbH, 0.012),
        new THREE.Vector3(-halfSide, 0.01, 0.012),
        new THREE.Vector3(-halfSide, -pcbH, 0.012),
        new THREE.Vector3(halfSide, 0.01, 0.012),
        new THREE.Vector3(halfSide, -pcbH, 0.012),
      ],
      '#53d1cc',
      0.55
    );
  }

  // --------------------------------------------------------------------------
  // 2. Top Copper Exposed Thermal Pad (EPAD / Drain Pad) & Plated Thermal Vias
  //    Matched per SMD Package Footprint (IPC-7351: never shorts signal leads!)
  // --------------------------------------------------------------------------
  let padW = padSide;
  let padD = padSide;
  let padCX = 0;
  if (pkgType === 'd2pak') {
    padW = Math.min(side * 0.72, icSide * 1.56);
    padD = icSide * 1.12;
    padCX = -icSide * 0.16;
  } else if (pkgType === 'sot223') {
    padW = Math.min(side * 0.42, icSide * 0.96);
    padD = Math.min(1.55, Math.max(1.15, icSide * 1.02));
    padCX = -icSide * 0.34;
  } else if (pkgType === 'bga') {
    padW = Math.min(2.2, Math.max(1.72, icSide * 1.14));
    padD = padW;
    padCX = 0;
  }
  const padDepth = ctx.cutaway ? padD / 2 : padD;
  const padZ = ctx.cutaway ? -padD / 4 : 0;

  // BGA packages sit on an individual circular copper SMD ball-pad grid (built inside the BGA section),
  // NEVER a single solid copper QFN EPAD slab!
  if (pkgType !== 'bga') {
    const padMesh = ctx.addMesh(
      new THREE.BoxGeometry(padW, cuH, padDepth),
      copperMat,
      [padCX, cuH / 2, padZ]
    );
    setProbe(
      padMesh,
      pkgType === 'd2pak'
        ? 'L1 D2PAK Copper Drain Thermal Pad'
        : pkgType === 'sot223'
        ? 'L1 SOT-223 Copper Thermal Tab Pad'
        : 'L1 Top Copper Thermal Pad (EPAD)',
      `Tc = ${res.copperTempC.toFixed(1)}°C · ${vCount}× thermal vias underneath`
    );
  }

  // Sectioned Thermal Via Columns directly inlaid on the z = 0 cross-section face!
  // Every single via connects SOLIDLY from L1 Thermal Pad -> L2 -> L3 -> L4 Bottom GND!
  const sectionViaXs = [];
  if (vCount > 0) {
    const boreMat = new THREE.MeshStandardMaterial({ color: '#0b1018', roughness: 0.92 });
    const viaH = pcbH + cuH * 1.45;
    const viaY = -pcbH / 2;

    if (ctx.cutaway) {
      // Exact metallographic cross-section of plated through-hole thermal vias right on the z = 0 cut wall:
      // Bright left & right copper plating walls flanking the dark central drill bore, solidly bridging L1/L2/L3/L4!
      const rowN = Math.min(6, Math.max(1, Math.round(Math.sqrt(vCount))));
      const bgaSideRef = Math.min(2.26, Math.max(1.78, icSide * 1.18));
      const bgaPitchRef = (bgaSideRef * 0.86) / 8;
      // For BGA (VIPPO / Via-in-Pad), align thermal via columns dead-center under the central thermal solder balls!
      const viaPositions =
        pkgType === 'bga'
          ? (rowN >= 5 ? [-2, -1, 0, 1, 2] : rowN >= 3 ? [-1, 0, 1] : [0]).map((k) => k * bgaPitchRef)
          : Array.from({ length: rowN }, (_, i) =>
              rowN === 1 ? padCX : padCX - (padW * 0.72) / 2 + (i / (rowN - 1)) * (padW * 0.72)
            );
      const viaR = Math.min(0.068, Math.max(0.042, 0.23 / Math.max(viaPositions.length, 2)));
      const wallThick = viaR * 0.44;
      const boreW = viaR * 1.02;
      const effViaH = pkgType === 'bga' ? pcbH + 0.024 : viaH;
      const effViaY = pkgType === 'bga' ? -pcbH / 2 - 0.008 : viaY;
      const plateBackGeo = new THREE.BoxGeometry(viaR * 2.0, effViaH, 0.016);
      const cuWallGeo = new THREE.BoxGeometry(wallThick, effViaH, 0.036);
      const boreGeo = new THREE.BoxGeometry(boreW, effViaH + 0.01, 0.034);
      const ringGeo = new THREE.BoxGeometry(viaR * 3.0, 0.034, 0.044);

      for (const vx of viaPositions) {
        sectionViaXs.push(vx);
        const backPlate = ctx.addMesh(plateBackGeo, copperMat, [vx, effViaY, 0.012]);
        setProbe(
          backPlate,
          pkgType === 'bga'
            ? `VIPPO BGA Thermal Via-in-Pad (${vCount}× Array)`
            : `Plated Thermal Via Column (${vCount}× Total Array)`,
          `R_via_array = ${res.rViaArrayCW.toFixed(2)} °C/W · Saves −${(res.viaSavingsC || 0).toFixed(1)}°C vs 0 vias`
        );
        const leftWall = ctx.addMesh(cuWallGeo, copperMat, [vx - (boreW + wallThick) / 2, effViaY, 0.024]);
        const rightWall = ctx.addMesh(cuWallGeo, copperMat, [vx + (boreW + wallThick) / 2, effViaY, 0.024]);
        setProbe(
          leftWall,
          `Plated Thermal Via Copper Wall (${vCount}× Array)`,
          `R_via_array = ${res.rViaArrayCW.toFixed(2)} °C/W · Conducts heat straight from L1 Thermal Pad to L4 GND`
        );
        setProbe(
          rightWall,
          `Plated Thermal Via Copper Wall (${vCount}× Array)`,
          `R_via_array = ${res.rViaArrayCW.toFixed(2)} °C/W · Saves −${(res.viaSavingsC || 0).toFixed(1)}°C vs 0 vias`
        );
        ctx.addMesh(boreGeo, boreMat, [vx, effViaY, 0.024]);
        // Annular thermal capture pads bridging L1, L2, L3, and L4 planes cleanly
        ctx.addMesh(ringGeo, copperMat, [vx, pkgType === 'bga' ? 0.008 : cuH * 0.45, 0.022]);
        ctx.addMesh(ringGeo, innerCuMat, [vx, -pcbH * 0.34, 0.022]);
        ctx.addMesh(ringGeo, innerCuMat, [vx, -pcbH * 0.66, 0.022]);
        ctx.addMesh(ringGeo, copperMat, [vx, -pcbH - cuH * 0.45, 0.022]);
      }

      // Also show subtle copper thermal via lands visible on the exposed EPAD margin behind the IC (non-BGA)
      if (pkgType !== 'bga') {
        const backRings = Math.min(8, Math.max(2, rowN));
        const smallRing = new THREE.CylinderGeometry(0.032, 0.032, 0.016, 10);
        for (let i = 0; i < backRings; i++) {
          const rx = padCX - padW * 0.36 + (i / Math.max(1, backRings - 1)) * (padW * 0.72);
          ctx.addMesh(smallRing, copperMat, [rx, cuH + 0.008, -padD * 0.46]);
        }
      }
    } else {
      // Full-board mode: subtle copper via lands visible on bottom L4 directly underneath the thermal pad
      const gridN = Math.min(6, Math.ceil(Math.sqrt(vCount)));
      const spanW = padW * 0.72;
      const spanD = padD * 0.72;
      const landGeo = new THREE.CylinderGeometry(0.042, 0.042, 0.02, 12);
      const holeGeo = new THREE.CylinderGeometry(0.022, 0.022, 0.026, 10);
      let idx = 0;
      for (let r = 0; r < gridN && idx < vCount; r++) {
        for (let c = 0; c < gridN && idx < vCount; c++) {
          const vx = gridN === 1 ? padCX : padCX - spanW / 2 + (c / (gridN - 1)) * spanW;
          const vz = gridN === 1 ? 0 : -spanD / 2 + (r / (gridN - 1)) * spanD;
          const bLand = ctx.addMesh(landGeo, copperMat, [vx, -pcbH - cuH - 0.006, vz]);
          setProbe(
            bLand,
            `Bottom Thermal Via Grid (${vCount}× Vias)`,
            `R_via_array = ${res.rViaArrayCW.toFixed(2)} °C/W · Toggle Cutaway ON to inspect full via columns`
          );
          ctx.addMesh(holeGeo, boreMat, [vx, -pcbH - cuH - 0.008, vz]);
          idx++;
        }
      }
    }
  }

  // --------------------------------------------------------------------------
  // 3. True 3D SMD Power Package Geometry (QFN-32 / D2PAK / BGA SoC / SOT-223)
  // --------------------------------------------------------------------------
  const timY = cuH + timH / 2;
  const icBaseY = cuH + timH;
  const bgaSubMat = new THREE.MeshStandardMaterial({ color: '#1b5e40', roughness: 0.55, metalness: 0.1 });
  const ihsNickelMat = new THREE.MeshStandardMaterial({ color: '#c4cfdc', roughness: 0.22, metalness: 0.9 });
  const tinTabMat = new THREE.MeshStandardMaterial({ color: '#d8e1eb', roughness: 0.2, metalness: 0.92 });
  const solderBallMat = new THREE.MeshStandardMaterial({ color: '#dbe4ef', roughness: 0.18, metalness: 0.94 });

  // Helper: realistic bent metallic SMD gull-wing lead + isolated copper PCB landing pad
  const addGullWingLead = ({ xStart, yStart, dirX, zPos, widthZ, thick, reach, padLen, label }) => {
    const kneeX = xStart + dirX * (reach * 0.42);
    const footX = xStart + dirX * (reach * 0.78);
    const footY = cuH + thick / 2;
    const endX = xStart + dirX * (reach + padLen * 0.45);
    // Horizontal shoulder exiting epoxy body
    const shLen = Math.abs(kneeX - xStart) + thick;
    ctx.addMesh(new THREE.BoxGeometry(shLen, thick, widthZ), pinMat, [(xStart + kneeX) / 2, yStart, zPos]);
    // Slanted bent knee segment
    const dx = footX - kneeX;
    const dy = footY - yStart;
    const slantLen = Math.hypot(dx, dy) + thick * 0.5;
    const angZ = Math.atan2(dy, dx);
    const leg = ctx.addMesh(
      new THREE.BoxGeometry(slantLen, thick, widthZ),
      pinMat,
      [(kneeX + footX) / 2, (yStart + footY) / 2, zPos],
      [0, 0, angZ]
    );
    setProbe(leg, label, `${pkgMeta.fullName} · Bent metallic gull-wing SMD lead`);
    // Flat foot soldered onto copper PCB pad
    const fLen = Math.abs(endX - footX);
    ctx.addMesh(new THREE.BoxGeometry(fLen, thick, widthZ), pinMat, [(footX + endX) / 2, footY, zPos]);
    // Copper PCB landing pad underneath foot
    ctx.addMesh(
      new THREE.BoxGeometry(padLen, cuH * 0.9, widthZ * 1.45),
      copperMat,
      [(footX + endX) / 2 + dirX * 0.04, cuH * 0.45, zPos]
    );
  };

  let topStructureY = icBaseY + icH;
  let hsFootW = icSide * 1.28;
  let hsCenterX = 0;

  if (pkgType === 'd2pak') {
    // === D2PAK / TO-263 High-Power MOSFET ===
    // Iconic silhouette: Huge flat exposed tinned-copper Drain Tab (-X) + Tall chamfered epoxy body + 2 heavy curved gull-wing legs (+X)!
    const bodyW = icSide * 0.96;
    const bodyD = icSide * 1.02;
    const bodyH = 0.54;
    const tabThick = 0.105;
    const tabExtendLeft = icSide * 0.52;
    const bodyCX = 0.12;
    const depthCut = ctx.cutaway ? bodyD / 2 : bodyD;
    const zPos = ctx.cutaway ? -bodyD / 4 : 0;

    // Cyan solder/TIM interface under the entire metal Drain Tab
    const tabTotalW = bodyW + tabExtendLeft;
    const tabCX = bodyCX - tabExtendLeft / 2;
    const timMesh = ctx.addMesh(
      new THREE.BoxGeometry(tabTotalW * 0.98, timH, depthCut * 0.96),
      solderTimMat,
      [tabCX, timY, zPos]
    );
    setProbe(timMesh, 'D2PAK Drain Solder / TIM Layer', `R_tim = ${(res.rTimCW ?? 0.5).toFixed(2)} °C/W · ΔT_tim = +${(res.dtTimSolderC || 0).toFixed(1)}°C`);

    // Massive thick tinned-copper Rear Drain Tab protruding prominently to the LEFT (-X)
    const drainTab = ctx.addMesh(
      new THREE.BoxGeometry(tabTotalW, tabThick, depthCut * 0.96),
      tinTabMat,
      [tabCX, icBaseY + tabThick / 2, zPos]
    );
    setProbe(
      drainTab,
      'D2PAK Exposed Copper Drain Tab (TO-263)',
      `Low-Rjc (${(res.rJcCW ?? 1.5).toFixed(1)} °C/W) direct metallic heatsink slug soldered over ${vCount}× thermal vias`
    );

    // Subtle machined rear chamfer lip on protruding metal drain tab
    ctx.addMesh(
      new THREE.BoxGeometry(tabExtendLeft * 0.55, 0.035, depthCut * 0.72),
      alumMat,
      [bodyCX - bodyW / 2 - tabExtendLeft * 0.5, icBaseY + tabThick + 0.015, zPos]
    );

    // Tall bold beveled matte-black molded power MOSFET body
    const bodyBaseY = icBaseY + tabThick;
    const bodyLower = ctx.addMesh(
      new THREE.BoxGeometry(bodyW, bodyH * 0.68, depthCut),
      icEpoxyMat,
      [bodyCX, bodyBaseY + bodyH * 0.34, zPos]
    );
    const bodyCap = ctx.addMesh(
      new THREE.BoxGeometry(bodyW * 0.88, bodyH * 0.32, depthCut * 0.9),
      icEpoxyMat,
      [bodyCX, bodyBaseY + bodyH * 0.84, ctx.cutaway ? -bodyD * 0.225 : 0]
    );
    setProbe(
      bodyLower,
      `D2PAK (TO-263) Power MOSFET — Tj = ${res.junctionTempC.toFixed(1)}°C`,
      `${res.powerW.toFixed(2)} W · R_jc = ${(res.rJcCW ?? 1.5).toFixed(1)} °C/W · Area = ${res.sourceAreaMm2} mm²`
    );
    setProbe(bodyCap, 'D2PAK Chamfered Molded Cap', `Max Tj Spec = ${res.maxTjC}°C`);

    if (ctx.cutaway) {
      // Large glowing vertical-power MOSFET silicon die sitting right on the heavy Drain Tab!
      const dieW = bodyW * 0.62;
      const dieH = 0.14;
      const dieD = bodyD * 0.32;
      const dieMesh = ctx.addMesh(
        new THREE.BoxGeometry(dieW, dieH, dieD),
        dieMat,
        [bodyCX - 0.04, bodyBaseY + dieH / 2 + 0.01, -dieD / 2 + 0.032]
      );
      setProbe(
        dieMesh,
        `D2PAK Vertical Power MOSFET Die — Tj = ${res.junctionTempC.toFixed(1)}°C`,
        `Soldered directly to heavy Drain Tab · ΔT_jc = +${(res.dtDieToCaseC || 0).toFixed(1)}°C`
      );

      // Heavy copper source clip / thick aluminum bond ribbons arching from die to right-side gull-wing leads!
      for (const dyOff of [0.0, 0.05]) {
        ctx.addCurvedFieldLine(
          [
            new THREE.Vector3(bodyCX + dieW * 0.22, bodyBaseY + dieH + 0.01, 0.02),
            new THREE.Vector3(bodyCX + bodyW * 0.38, bodyBaseY + dieH + 0.14 + dyOff, 0.02),
            new THREE.Vector3(bodyCX + bodyW * 0.52, bodyBaseY + 0.14, 0.02),
          ],
          '#e2e8f0',
          0.95,
          0.02
        );
      }
    } else {
      const markTex = createPackageMarkingTexture({
        powerW: res.powerW,
        tjC: res.junctionTempC,
        maxTjC: res.maxTjC,
        coolingMode: res.coolingMode,
        pkgLabel: 'D2PAK FET',
      });
      if (markTex && !isHeatsink) {
        const capGeo = new THREE.PlaneGeometry(bodyW * 0.84, bodyD * 0.84);
        capGeo.rotateX(-Math.PI / 2);
        const capMesh = ctx.addMesh(
          capGeo,
          new THREE.MeshStandardMaterial({ map: markTex, roughness: 0.42, metalness: 0.14 }),
          [bodyCX, bodyBaseY + bodyH + 0.005, 0],
          [0, 0, 0],
          false
        );
        setProbe(capMesh, `D2PAK FET Top — Tj = ${res.junctionTempC.toFixed(1)}°C`, 'Toggle Cutaway ON to inspect Drain Slug & MOSFET Die');
      }
    }

    // Heavy curved silver gull-wing power leads exiting RIGHT (+X) side of D2PAK body!
    // Cutaway shows the back power lead + stub center drain lead; full mode shows Gate (-Z), clipped center Drain (0), Source (+Z)
    const leadZs = ctx.cutaway ? [-bodyD * 0.32] : [-bodyD * 0.32, bodyD * 0.32];
    leadZs.forEach((lz, i) => {
      addGullWingLead({
        xStart: bodyCX + bodyW * 0.46,
        yStart: bodyBaseY + 0.15,
        dirX: 1,
        zPos: lz,
        widthZ: 0.13,
        thick: 0.055,
        reach: 0.44,
        padLen: 0.34,
        label: i === 0 ? 'D2PAK Gate Power Lead' : 'D2PAK Source Power Lead',
      });
    });
    // Characteristic cropped center drain lead stub on D2PAK front/right edge
    ctx.addMesh(
      new THREE.BoxGeometry(0.16, 0.06, 0.14),
      pinMat,
      [bodyCX + bodyW * 0.5 + 0.05, bodyBaseY + 0.15, ctx.cutaway ? -0.07 : 0]
    );

    topStructureY = bodyBaseY + bodyH;
    hsFootW = bodyW * 1.15;
    hsCenterX = bodyCX;
  } else if (pkgType === 'bga') {
    // === Authentic Flip-Chip BGA SoC ===
    // 1. Individual circular PCB copper SMD ball pads (NO solid QFN copper slab!)
    // 2. Dense 9×9 (odd!) reflowed SAC305 silver solder ball array — row r=4 sits EXACTLY at z = 0!
    // 3. Multi-layer emerald-green organic ABF/BT-resin BGA interposer with inner Cu RDL + Pin-1 gold marker + perimeter MLCC caps
    // 4. Flip-chip C4 micro-bumps + dark capillary underfill + glowing Silicon Die + cyan TIM1
    // 5. Stepped brushed-nickel-plated copper IHS lid with solid perimeter flange & recessed back wall (NEVER hollow!)
    const bgaSide = Math.min(2.26, Math.max(1.78, icSide * 1.18));
    const gridN = 9; // ODD so center row r = 4 lands dead-center on the z = 0 cross-section plane!
    const ballSpan = bgaSide * 0.86;
    const pitch = ballSpan / (gridN - 1);
    const ballR = Math.min(0.082, pitch * 0.36);
    const ballH = ballR * 1.64; // Oblate reflowed barrel solder joint height
    const pcbPadH = 0.024;
    const ballCenterY = pcbPadH + ballH * 0.5;
    const subH = 0.14;
    const subBaseY = pcbPadH + ballH + 0.012;
    const subTopY = subBaseY + subH;
    const depthCut = ctx.cutaway ? bgaSide / 2 : bgaSide;
    const zPos = ctx.cutaway ? -bgaSide / 4 : 0;

    // Dedicated BGA materials
    const bgaEmeraldMat = new THREE.MeshStandardMaterial({ color: '#147a4b', roughness: 0.46, metalness: 0.12 });
    const bgaBallMat = new THREE.MeshStandardMaterial({ color: '#e6eef8', roughness: 0.15, metalness: 0.94 });
    const bgaUnderfillMat = new THREE.MeshStandardMaterial({ color: '#1b2230', roughness: 0.72, metalness: 0.08 });
    const bgaSealMat = new THREE.MeshStandardMaterial({ color: '#11161f', roughness: 0.82, metalness: 0.05 });
    const mlccCeramicMat = new THREE.MeshStandardMaterial({ color: '#b98f5c', roughness: 0.42, metalness: 0.15 });
    const goldMat = new THREE.MeshStandardMaterial({ color: '#f4c84c', roughness: 0.22, metalness: 0.92 });
    const ihsLidMat = new THREE.MeshStandardMaterial({ color: '#cbd5e1', roughness: 0.22, metalness: 0.91 });
    const ihsInnerMat = new THREE.MeshStandardMaterial({ color: '#8f9fb2', roughness: 0.34, metalness: 0.86 });

    // Shared geometries for the 9×9 BGA Ball Grid Array + PCB/Substrate circular copper ball pads
    const ballGeo = new THREE.SphereGeometry(ballR, 14, 12);
    ballGeo.scale(1.0, 0.82, 1.0); // Authentic reflowed oblate BGA joint shape!
    const padDiskGeo = new THREE.CylinderGeometry(ballR * 0.84, ballR * 0.92, pcbPadH, 12);

    const midRow = (gridN - 1) / 2; // 4 -> bz === 0!
    for (let r = 0; r < gridN; r++) {
      const bz = -ballSpan / 2 + r * pitch;
      if (ctx.cutaway && r > midRow) continue; // Slice cleanly at z = 0 (keep r = 0..4 inclusive!)
      for (let c = 0; c < gridN; c++) {
        const bx = -ballSpan / 2 + c * pitch;
        const isCutFrontRow = ctx.cutaway && r === midRow;
        const isOuterTwoRings = r <= 1 || r >= gridN - 2 || c <= 1 || c >= gridN - 2;
        if (!isCutFrontRow && !isOuterTwoRings) continue;

        // Bottom PCB circular copper SMD ball pad
        ctx.addMesh(padDiskGeo, copperMat, [bx, pcbPadH / 2, bz]);
        // Top BGA interposer circular copper ball pad
        ctx.addMesh(padDiskGeo, copperMat, [bx, subBaseY - pcbPadH * 0.35, bz]);
        // Gleaming reflowed SAC305 solder ball connecting PCB pad <-> BGA interposer pad!
        const ball = ctx.addMesh(ballGeo, bgaBallMat, [bx, ballCenterY, bz]);
        if (isCutFrontRow || (r === 0 && c === 0) || (r === gridN - 1 && c === midRow)) {
          setProbe(
            ball,
            `BGA SAC305 Solder Ball (${gridN}×${gridN} Array)`,
            `Reflowed Pb-free SnAgCu joint · Center thermal balls tie directly into ${vCount}× PCB vias`
          );
        }
      }
    }

    // Multi-Layer Emerald-Green Organic ABF / BT-Resin BGA Interposer Substrate
    const bgaSub = ctx.addMesh(
      new THREE.BoxGeometry(bgaSide, subH, depthCut),
      bgaEmeraldMat,
      [0, subBaseY + subH / 2, zPos]
    );
    setProbe(
      bgaSub,
      'BGA Multi-Layer Organic Interposer (ABF / BT-Resin)',
      `High-density build-up substrate fanning flip-chip C4 bumps out to ${gridN}×${gridN} BGA solder balls`
    );

    // Subtle crisp bright green perimeter solder-mask rim + Gold Pin-1 Corner Fiducial Triangle
    const pin1X = -bgaSide / 2 + 0.14;
    const pin1Z = -bgaSide / 2 + 0.14;
    ctx.addMesh(new THREE.BoxGeometry(0.14, 0.014, 0.14), goldMat, [pin1X, subTopY + 0.007, pin1Z], [0, Math.PI / 4, 0]);

    // Iconic Miniature SMD MLCC Decoupling Capacitors mounted along the green BGA interposer perimeter shelf!
    const addBgaMlcc = (cx, cz, rotateY = false) => {
      const len = 0.13;
      const wid = 0.068;
      const hgt = 0.056;
      const cy = subTopY + hgt / 2;
      const rot = rotateY ? [0, Math.PI / 2, 0] : [0, 0, 0];
      const cap = ctx.addMesh(new THREE.BoxGeometry(len * 0.62, hgt, wid), mlccCeramicMat, [cx, cy, cz], rot);
      const capEndOff = len * 0.36;
      if (rotateY) {
        ctx.addMesh(new THREE.BoxGeometry(wid * 1.04, hgt * 1.04, len * 0.28), bgaBallMat, [cx, cy, cz - capEndOff]);
        ctx.addMesh(new THREE.BoxGeometry(wid * 1.04, hgt * 1.04, len * 0.28), bgaBallMat, [cx, cy, cz + capEndOff]);
      } else {
        ctx.addMesh(new THREE.BoxGeometry(len * 0.28, hgt * 1.04, wid * 1.04), bgaBallMat, [cx - capEndOff, cy, cz]);
        ctx.addMesh(new THREE.BoxGeometry(len * 0.28, hgt * 1.04, wid * 1.04), bgaBallMat, [cx + capEndOff, cy, cz]);
      }
      setProbe(cap, 'Package-Side MLCC Decoupling Capacitor', 'Low-ESL 0402 ceramic bypass cap mounted on BGA interposer shelf');
    };

    const shelfCoord = bgaSide * 0.435;
    // Left & right shelf decoupling capacitors (behind z = 0 in cutaway, full symmetry in full mode)
    const sideCapZs = ctx.cutaway ? [-bgaSide * 0.34, -bgaSide * 0.16] : [-bgaSide * 0.3, -bgaSide * 0.1, bgaSide * 0.1, bgaSide * 0.3];
    for (const cz of sideCapZs) {
      addBgaMlcc(-shelfCoord, cz, true);
      addBgaMlcc(shelfCoord, cz, true);
    }
    // Back shelf (and front shelf in full mode) decoupling capacitors
    for (const cx of [-bgaSide * 0.22, 0, bgaSide * 0.22]) {
      addBgaMlcc(cx, -shelfCoord, false);
      if (!ctx.cutaway) addBgaMlcc(cx, shelfCoord, false);
    }

    // Stepped Brushed-Nickel-Plated Copper IHS Dimensions (leaves generous green BGA shelf visible!)
    const flangeW = bgaSide * 0.76;
    const crownW = bgaSide * 0.64;
    const sealH = 0.022;

    if (ctx.cutaway) {
      // Inner Copper Redistribution Layers (RDL) & Micro-Vias visible on the z = 0 green BGA interposer cut face!
      ctx.addMesh(new THREE.BoxGeometry(bgaSide - 0.04, 0.018, 0.014), copperMat, [0, subBaseY + subH * 0.28, 0.008]);
      ctx.addMesh(new THREE.BoxGeometry(bgaSide - 0.04, 0.018, 0.014), copperMat, [0, subBaseY + subH * 0.72, 0.008]);
      for (let c = 2; c <= gridN - 3; c++) {
        const vx = -ballSpan / 2 + c * pitch;
        ctx.addMesh(new THREE.BoxGeometry(0.024, subH * 0.85, 0.016), copperMat, [vx, subBaseY + subH / 2, 0.009]);
      }

      // Flip-Chip C4 Micro-Bump Array + Dark Epoxy Capillary Underfill beneath Silicon Die!
      const dieW = bgaSide * 0.46;
      const dieD = bgaSide * 0.25;
      const ufH = 0.046;
      const dieH = 0.115;
      const ufMesh = ctx.addMesh(
        new THREE.BoxGeometry(dieW * 1.08, ufH, dieD * 1.04),
        bgaUnderfillMat,
        [0, subTopY + ufH / 2, -dieD * 0.52 + 0.008]
      );
      setProbe(ufMesh, 'Flip-Chip C4 Micro-Bumps & Capillary Underfill', 'Mechanically protects fine-pitch C4 solder bumps against CTE thermal fatigue');

      // Row of gleaming C4 micro-bumps right on the z = 0 cross-section face!
      const c4Count = 9;
      const c4Geo = new THREE.SphereGeometry(0.02, 8, 8);
      for (let i = 0; i < c4Count; i++) {
        const cx = -dieW * 0.44 + (i / (c4Count - 1)) * (dieW * 0.88);
        ctx.addMesh(c4Geo, goldMat, [cx, subTopY + ufH * 0.5, 0.016]);
      }

      // Glowing Flip-Chip Silicon SoC Die (FLIR Tj Hotspot!)
      const dieBaseY = subTopY + ufH;
      const dieMesh = ctx.addMesh(
        new THREE.BoxGeometry(dieW, dieH, dieD),
        dieMat,
        [0, dieBaseY + dieH / 2, -dieD / 2 + 0.022]
      );
      setProbe(
        dieMesh,
        `Flip-Chip SoC Silicon Die — Tj = ${res.junctionTempC.toFixed(1)}°C`,
        `Power = ${res.powerW.toFixed(2)} W · R_jc = ${(res.rJcCW ?? 1.2).toFixed(1)} °C/W · Spec Max ${res.maxTjC}°C`
      );

      // Cyan TIM1 Thermal Interface Layer bonding Silicon Die top to Nickel IHS Roof!
      const tim1H = 0.036;
      const tim1BaseY = dieBaseY + dieH;
      const tim1 = ctx.addMesh(
        new THREE.BoxGeometry(dieW * 0.96, tim1H, dieD * 0.94),
        solderTimMat,
        [0, tim1BaseY + tim1H / 2, -dieD / 2 + 0.02]
      );
      setProbe(tim1, 'Internal TIM1 (Indium / Thermal Grease)', `R_tim = ${(res.rTimCW ?? 0.4).toFixed(2)} °C/W · Conducts die heat into IHS lid`);

      // Stepped Solid Brushed-Nickel-Plated Copper IHS Lid (Left/Right walls + SOLID BACK WALL + Stepped Crown!)
      const cavityTopY = tim1BaseY + tim1H;
      const wallThick = 0.11;
      const flangeD = flangeW / 2;
      const flangeH = cavityTopY - subTopY - sealH;
      // Black silicone perimeter lid-sealant bead on left, right, and back
      ctx.addMesh(new THREE.BoxGeometry(wallThick, sealH, flangeD), bgaSealMat, [-flangeW / 2 + wallThick / 2, subTopY + sealH / 2, -flangeD / 2]);
      ctx.addMesh(new THREE.BoxGeometry(wallThick, sealH, flangeD), bgaSealMat, [flangeW / 2 - wallThick / 2, subTopY + sealH / 2, -flangeD / 2]);
      ctx.addMesh(new THREE.BoxGeometry(flangeW, sealH, wallThick), bgaSealMat, [0, subTopY + sealH / 2, -flangeD + wallThick / 2]);

      // Left, Right & SOLID BACK IHS Nickel Walls (eliminates any hollow see-through gap!)
      ctx.addMesh(new THREE.BoxGeometry(wallThick, flangeH, flangeD), ihsLidMat, [-flangeW / 2 + wallThick / 2, subTopY + sealH + flangeH / 2, -flangeD / 2]);
      ctx.addMesh(new THREE.BoxGeometry(wallThick, flangeH, flangeD), ihsLidMat, [flangeW / 2 - wallThick / 2, subTopY + sealH + flangeH / 2, -flangeD / 2]);
      ctx.addMesh(new THREE.BoxGeometry(flangeW - wallThick * 2, flangeH, wallThick), ihsInnerMat, [0, subTopY + sealH + flangeH / 2, -flangeD + wallThick / 2]);

      // Lower wide IHS flange shelf roof + raised central stepped IHS crown!
      const roofLowerH = 0.055;
      const roofCrownH = 0.055;
      const lidBaseRoof = ctx.addMesh(
        new THREE.BoxGeometry(flangeW, roofLowerH, flangeD),
        ihsLidMat,
        [0, cavityTopY + roofLowerH / 2, -flangeD / 2]
      );
      const lidCrown = ctx.addMesh(
        new THREE.BoxGeometry(crownW, roofCrownH, crownW / 2),
        ihsLidMat,
        [0, cavityTopY + roofLowerH + roofCrownH / 2, -crownW / 4]
      );
      setProbe(
        lidBaseRoof,
        'Nickel-Plated Copper IHS Lid (Stepped Flange)',
        `Hermetically sealed to ABF substrate · Spreads ${res.powerW.toFixed(1)} W across ${res.sourceAreaMm2} mm²`
      );
      setProbe(
        lidCrown,
        'Nickel-Plated Copper IHS Raised Crown',
        `Top case temperature interface for air or heatsink cooling (${res.coolingMode})`
      );
      topStructureY = cavityTopY + roofLowerH + roofCrownH;
    } else {
      // Full Intact Flip-Chip BGA SoC: Black Lid Seal + Stepped Brushed-Nickel IHS Lid + Laser Engraving!
      const flangeH = 0.16;
      const crownH = 0.095;
      // Thin black perimeter lid adhesive bead around IHS base
      ctx.addMesh(
        new THREE.BoxGeometry(flangeW + 0.03, sealH, flangeW + 0.03),
        bgaSealMat,
        [0, subTopY + sealH / 2, 0]
      );
      // Lower stepped IHS flange
      const lidFlange = ctx.addMesh(
        new THREE.BoxGeometry(flangeW, flangeH, flangeW),
        ihsLidMat,
        [0, subTopY + sealH + flangeH / 2, 0]
      );
      // Upper raised IHS crown
      const lidCrown = ctx.addMesh(
        new THREE.BoxGeometry(crownW, crownH, crownW),
        ihsLidMat,
        [0, subTopY + sealH + flangeH + crownH / 2, 0]
      );
      setProbe(
        lidFlange,
        `Flip-Chip BGA SoC Nickel IHS — Tj = ${res.junctionTempC.toFixed(1)}°C`,
        `${gridN}×${gridN} SAC305 BGA · ${res.powerW.toFixed(2)} W · R_ja = ${res.rJaTotalCW.toFixed(2)} °C/W`
      );
      setProbe(
        lidCrown,
        `BGA SoC Stepped IHS Top — Tj = ${res.junctionTempC.toFixed(1)}°C`,
        'Toggle Cutaway ON to inspect 9×9 BGA Balls, ABF Interposer, C4 Bumps & Flip-Chip Die'
      );

      const markTex = createPackageMarkingTexture({
        powerW: res.powerW,
        tjC: res.junctionTempC,
        maxTjC: res.maxTjC,
        coolingMode: res.coolingMode,
        pkgLabel: 'BGA SoC',
        isMetalLid: true,
      });
      if (markTex && !isHeatsink) {
        const capGeo = new THREE.PlaneGeometry(crownW * 0.9, crownW * 0.9);
        capGeo.rotateX(-Math.PI / 2);
        ctx.addMesh(
          capGeo,
          new THREE.MeshStandardMaterial({ map: markTex, roughness: 0.32, metalness: 0.45 }),
          [0, subTopY + sealH + flangeH + crownH + 0.004, 0],
          [0, 0, 0],
          false
        );
      }
      topStructureY = subTopY + sealH + flangeH + crownH;
    }
    hsFootW = crownW * 1.32;
  } else if (pkgType === 'sot223') {
    // === SOT-223 Medium-Power LDO Regulator ===
    // Iconic compact slim silhouette: 1 Wide Bent Thermal Tab (-X) + Compact Slim Body + 3 Delicate Gull-Wing Pins (+X)!
    const bodyW = Math.min(1.05, Math.max(0.76, icSide * 0.66));
    const bodyD = Math.min(1.45, Math.max(1.08, icSide * 0.95));
    const bodyH = 0.27;
    const bodyY = cuH + 0.055; // Slight SMD standoff above PCB
    const depthCut = ctx.cutaway ? bodyD / 2 : bodyD;
    const zPos = ctx.cutaway ? -bodyD / 4 : 0;

    // Compact slim rectangular molded epoxy body
    const sotBody = ctx.addMesh(
      new THREE.BoxGeometry(bodyW, bodyH, depthCut),
      icEpoxyMat,
      [0, bodyY + bodyH / 2, zPos]
    );
    setProbe(
      sotBody,
      `SOT-223 LDO Regulator — Tj = ${res.junctionTempC.toFixed(1)}°C`,
      `${res.powerW.toFixed(2)} W · High R_jc = ${(res.rJcCW ?? 12).toFixed(1)} °C/W · Compact ${res.sourceAreaMm2} mm² footprint`
    );

    // 1 Wide Curved Metallic Thermal Tab exiting LEFT (-X) onto the copper thermal pad over the vias!
    addGullWingLead({
      xStart: -bodyW * 0.46,
      yStart: bodyY + bodyH * 0.36,
      dirX: -1,
      zPos: ctx.cutaway ? -bodyD * 0.2 : 0,
      widthZ: ctx.cutaway ? bodyD * 0.36 : bodyD * 0.56,
      thick: 0.044,
      reach: 0.34,
      padLen: 0.36,
      label: 'SOT-223 Wide Thermal Tab (Pin 4)',
    });

    // 3 Slim Bent Gull-Wing Signal Pins exiting RIGHT (+X) onto 3 isolated SMD pads!
    const pinZs = ctx.cutaway ? [-bodyD * 0.34, -0.05] : [-bodyD * 0.34, 0, bodyD * 0.34];
    pinZs.forEach((pz, i) => {
      addGullWingLead({
        xStart: bodyW * 0.46,
        yStart: bodyY + bodyH * 0.36,
        dirX: 1,
        zPos: pz,
        widthZ: 0.095,
        thick: 0.036,
        reach: 0.32,
        padLen: 0.24,
        label: `SOT-223 Gull-Wing Lead #${i + 1}`,
      });
    });

    if (ctx.cutaway) {
      // Internal continuous copper leadframe flag tied directly to the wide left thermal tab
      ctx.addMesh(
        new THREE.BoxGeometry(bodyW * 0.72, 0.036, bodyD * 0.32),
        copperMat,
        [-0.08, bodyY + bodyH * 0.36, -bodyD * 0.16 + 0.015]
      );
      // Compact glowing LDO silicon die on the leadframe flag
      const dieW = bodyW * 0.44;
      const dieH = 0.088;
      const dieD = bodyD * 0.24;
      const dieMesh = ctx.addMesh(
        new THREE.BoxGeometry(dieW, dieH, dieD),
        dieMat,
        [-0.06, bodyY + bodyH * 0.36 + 0.02 + dieH / 2, -dieD / 2 + 0.026]
      );
      setProbe(
        dieMesh,
        `SOT-223 LDO Silicon Die — Tj = ${res.junctionTempC.toFixed(1)}°C`,
        `Heat flows laterally out the wide copper thermal tab into PCB vias · ΔT_jc = +${(res.dtDieToCaseC || 0).toFixed(1)}°C`
      );
      // Fine gold bond wire to right signal leadframe
      ctx.addCurvedFieldLine(
        [
          new THREE.Vector3(-0.06 + dieW * 0.4, bodyY + bodyH * 0.36 + 0.02 + dieH, 0.018),
          new THREE.Vector3(bodyW * 0.24, bodyY + bodyH * 0.36 + dieH + 0.075, 0.018),
          new THREE.Vector3(bodyW * 0.44, bodyY + bodyH * 0.36, 0.018),
        ],
        '#f5c556',
        0.95,
        0.01
      );
    } else {
      const markTex = createPackageMarkingTexture({
        powerW: res.powerW,
        tjC: res.junctionTempC,
        maxTjC: res.maxTjC,
        coolingMode: res.coolingMode,
        pkgLabel: 'SOT-223',
      });
      if (markTex && !isHeatsink) {
        const capGeo = new THREE.PlaneGeometry(bodyW * 0.92, bodyD * 0.92);
        capGeo.rotateX(-Math.PI / 2);
        ctx.addMesh(
          capGeo,
          new THREE.MeshStandardMaterial({ map: markTex, roughness: 0.42, metalness: 0.14 }),
          [0, bodyY + bodyH + 0.004, 0],
          [0, 0, 0],
          false
        );
      }
    }
    topStructureY = bodyY + bodyH;
    hsFootW = bodyD * 1.1;
  } else {
    // === QFN-32 Exposed-Pad Quad Flat No-Lead (Default) ===
    const icCenterY = icBaseY + icH / 2;
    if (ctx.cutaway) {
      const timMesh = ctx.addMesh(
        new THREE.BoxGeometry(icSide * 0.92, timH, icSide * 0.46),
        solderTimMat,
        [0, timY, -icSide * 0.23]
      );
      setProbe(
        timMesh,
        'QFN Solder / TIM Thermal Interface',
        `R_tim = ${(res.rTimCW ?? 0.6).toFixed(2)} °C/W · ΔT_tim = +${(res.dtTimSolderC || 0).toFixed(1)}°C`
      );

      const icBody = ctx.addMesh(
        new THREE.BoxGeometry(icSide, icH, icSide / 2),
        icEpoxyMat,
        [0, icCenterY, -icSide / 4]
      );
      setProbe(
        icBody,
        'Molded QFN-32 Power IC Package',
        `Power = ${res.powerW.toFixed(2)} W · R_jc = ${(res.rJcCW ?? 3.5).toFixed(1)} °C/W · Area = ${res.sourceAreaMm2} mm²`
      );

      const dap = ctx.addMesh(
        new THREE.BoxGeometry(icSide * 0.72, 0.055, icSide * 0.36),
        copperMat,
        [0, icBaseY + 0.03, -icSide * 0.17 + 0.014]
      );
      setProbe(dap, 'QFN Copper Die-Attach Pad (DAP)', 'Conducts heat directly from silicon die into TIM & EPAD');

      const dieW = icSide * 0.56;
      const dieH = 0.135;
      const dieD = icSide * 0.30;
      const dieMesh = ctx.addMesh(
        new THREE.BoxGeometry(dieW, dieH, dieD),
        dieMat,
        [0, icBaseY + 0.06 + dieH / 2, -dieD / 2 + 0.028]
      );
      setProbe(
        dieMesh,
        `QFN-32 Silicon Die — Tj = ${res.junctionTempC.toFixed(1)}°C`,
        `Spec Max ${res.maxTjC}°C · Margin ${(res.maxTjC - res.junctionTempC).toFixed(1)}°C · ΔT_jc = +${(res.dtDieToCaseC || 0).toFixed(1)}°C`
      );

      for (const sign of [-1, 1]) {
        const bwPts = [
          new THREE.Vector3(sign * (dieW * 0.42), icBaseY + 0.06 + dieH, 0.018),
          new THREE.Vector3(sign * (dieW * 0.68), icBaseY + 0.06 + dieH + 0.11, 0.018),
          new THREE.Vector3(sign * (icSide * 0.46), icBaseY + 0.055, 0.018),
        ];
        ctx.addCurvedFieldLine(bwPts, '#f5c556', 0.95, 0.012);
      }

      for (const sign of [-1, 1]) {
        ctx.addMesh(new THREE.BoxGeometry(0.14, 0.055, 0.12), pinMat, [sign * (icSide * 0.5 + 0.04), cuH + 0.028, -0.06]);
        ctx.addMesh(new THREE.BoxGeometry(0.14, 0.055, 0.12), pinMat, [sign * (icSide * 0.5 + 0.04), cuH + 0.028, -icSide * 0.28]);
      }
      const backPins = 5;
      for (let i = 0; i < backPins; i++) {
        const px = -icSide * 0.36 + (i / (backPins - 1)) * (icSide * 0.72);
        ctx.addMesh(new THREE.BoxGeometry(0.10, 0.05, 0.12), pinMat, [px, cuH + 0.025, -icSide / 2 - 0.04]);
      }
    } else {
      const timMesh = ctx.addMesh(
        new THREE.BoxGeometry(icSide * 0.94, timH, icSide * 0.94),
        solderTimMat,
        [0, timY, 0]
      );
      setProbe(timMesh, 'QFN Solder / TIM Interface', `R_tim = ${(res.rTimCW ?? 0.6).toFixed(2)} °C/W`);

      const icBody = ctx.addMesh(
        new THREE.BoxGeometry(icSide, icH, icSide),
        icEpoxyMat,
        [0, icCenterY, 0]
      );
      setProbe(
        icBody,
        `QFN-32 Power IC — Tj = ${res.junctionTempC.toFixed(1)}°C`,
        `${res.powerW.toFixed(2)} W · R_ja = ${res.rJaTotalCW.toFixed(2)} °C/W · P_max = ${(res.maxSafePowerW || 0).toFixed(2)} W`
      );

      const markTex = createPackageMarkingTexture({
        powerW: res.powerW,
        tjC: res.junctionTempC,
        maxTjC: res.maxTjC,
        coolingMode: res.coolingMode,
        pkgLabel: 'QFN-32',
      });
      if (markTex && !isHeatsink) {
        const capGeo = new THREE.PlaneGeometry(icSide * 0.96, icSide * 0.96);
        capGeo.rotateX(-Math.PI / 2);
        const capMat = new THREE.MeshStandardMaterial({ map: markTex, roughness: 0.42, metalness: 0.14 });
        const capMesh = ctx.addMesh(capGeo, capMat, [0, icBaseY + icH + 0.005, 0], [0, 0, 0], false);
        setProbe(capMesh, `QFN-32 Package Top — Tj = ${res.junctionTempC.toFixed(1)}°C`, 'Toggle Cutaway ON to inspect Silicon Die & Via Cross-Section');
      }

      const pinCount = 5;
      for (let i = 0; i < pinCount; i++) {
        const p = -icSide * 0.36 + (i / (pinCount - 1)) * (icSide * 0.72);
        ctx.addMesh(new THREE.BoxGeometry(0.10, 0.05, 0.11), pinMat, [p, cuH + 0.025, -icSide / 2 - 0.03]);
        ctx.addMesh(new THREE.BoxGeometry(0.10, 0.05, 0.11), pinMat, [p, cuH + 0.025, icSide / 2 + 0.03]);
        ctx.addMesh(new THREE.BoxGeometry(0.11, 0.05, 0.10), pinMat, [-icSide / 2 - 0.03, cuH + 0.025, p]);
        ctx.addMesh(new THREE.BoxGeometry(0.11, 0.05, 0.10), pinMat, [icSide / 2 + 0.03, cuH + 0.025, p]);
      }
    }
    topStructureY = icBaseY + icH;
  }

  // --------------------------------------------------------------------------
  // 4. Optional Finned Aluminum Heatsink (Heatsink Cooling Mode)
  // --------------------------------------------------------------------------
  if (isHeatsink) {
    const hsW = hsFootW;
    const hsDepth = ctx.cutaway ? hsW / 2 : hsW;
    const hsZ = ctx.cutaway ? -hsW / 4 : 0;
    const topTimH = 0.05;
    const baseH = 0.15;
    const finH = 0.62;

    const topTim = ctx.addMesh(
      new THREE.BoxGeometry(hsW * 0.82, topTimH, ctx.cutaway ? hsW * 0.41 : hsW * 0.82),
      solderTimMat,
      [hsCenterX, topStructureY + topTimH / 2, ctx.cutaway ? -hsW * 0.205 : 0]
    );
    setProbe(topTim, 'Top Silicone TIM Gap Pad', `Thermal interface between ${pkgMeta.label} top and aluminum heatsink base`);

    const hsBase = ctx.addMesh(
      new THREE.BoxGeometry(hsW, baseH, hsDepth),
      alumMat,
      [hsCenterX, topStructureY + topTimH + baseH / 2, hsZ]
    );
    setProbe(
      hsBase,
      'Extruded Aluminum 6063 Heatsink',
      `h_total = ${res.hTotal.toFixed(1)} W/m²K @ ${res.airflowMs.toFixed(1)} m/s · Halves top R_amb`
    );

    const finCount = 7;
    const finSpan = hsW * 0.88;
    for (let i = 0; i < finCount; i++) {
      const fx = hsCenterX - finSpan / 2 + (i / (finCount - 1)) * finSpan;
      const fin = ctx.addMesh(
        new THREE.BoxGeometry(0.075, finH, hsDepth - 0.02),
        alumMat,
        [fx, topStructureY + topTimH + baseH + finH / 2, hsZ]
      );
      setProbe(fin, `Heatsink Fin #${i + 1}`, `Q_top = ${(res.qTopFrac * 100).toFixed(0)}% (${res.qTopW.toFixed(2)} W)`);
    }
    topStructureY += topTimH + baseH + finH;
  }

  // --------------------------------------------------------------------------
  // 5. Compact, Tightly-Framed Animated Multi-Physics Heat Flow (Show Fields)
  //    (Max height capped at topStructureY + 0.85 so camera stays tightly zoomed!)
  // --------------------------------------------------------------------------
  const animArrows = [];
  const coneGeo = new THREE.ConeGeometry(0.044, 0.13, 8);
  const upAxis = new THREE.Vector3(0, 1, 0);

  const addFlowStream = (pts, ribbonColor, arrowColor, arrowCount, speed, radius = 0.014) => {
    const curve = new THREE.CatmullRomCurve3(pts, false, 'catmullrom', 0.25);
    const tubeGeo = new THREE.TubeGeometry(curve, 24, radius, 6, false);
    const tubeMat = new THREE.MeshBasicMaterial({ color: ribbonColor, transparent: true, opacity: 0.48 });
    ctx.addMesh(tubeGeo, tubeMat, [0, 0, 0], [0, 0, 0], false, false);

    const aMat = new THREE.MeshBasicMaterial({ color: arrowColor });
    for (let i = 0; i < arrowCount; i++) {
      const phase = i / arrowCount;
      const p0 = curve.getPointAt(phase);
      const t0 = curve.getTangentAt(phase).normalize();
      const mesh = ctx.addMesh(coneGeo, aMat, [p0.x, p0.y, p0.z], [0, 0, 0], false, false);
      mesh.quaternion.setFromUnitVectors(upAxis, t0);
      animArrows.push({ curve, mesh, phase, speed });
    }
  };

  if (ctx.showFields) {
    // A. Downward Heat Conduction Flux right down the Copper Thermal Vias & out L4 GND!
    if (vCount > 0 && ctx.cutaway && sectionViaXs.length > 0) {
      const condSpeed = 0.42 + (res.qBotFrac || 0.4) * 0.45;
      const picked =
        sectionViaXs.length <= 4
          ? sectionViaXs
          : [sectionViaXs[0], sectionViaXs[1], sectionViaXs[sectionViaXs.length - 2], sectionViaXs[sectionViaXs.length - 1]];
      picked.forEach((vx, idx) => {
        const dir = vx === 0 ? (idx % 2 === 0 ? 1 : -1) : Math.sign(vx);
        addFlowStream(
          [
            new THREE.Vector3(vx, cuH + 0.02, 0.09),
            new THREE.Vector3(vx, -pcbH * 0.55, 0.09),
            new THREE.Vector3(vx + dir * 0.14, -pcbH - 0.04, 0.09),
            new THREE.Vector3(vx + dir * 0.85, -pcbH - 0.04, 0.09),
          ],
          '#f97316',
          '#fef08a',
          2,
          condSpeed,
          0.015
        );
      });
    }

    // B. Top-Side Cooling Physics (Compact vertical envelope for crisp viewport framing!)
    if (isForced) {
      // Horizontal Forced Air Streamlines (Cool Cyan -> Hot Orange downwind wake)
      const airSpeed = 0.5 + Math.min(1.0, (res.airflowMs || 2) * 0.16);
      const zRows = ctx.cutaway ? [-1.15, -0.58, -0.14] : [-1.0, 0.0, 1.0];
      for (const rz of zRows) {
        const overIc = Math.abs(rz) < icSide * 0.65;
        const crestY = overIc ? topStructureY + 0.24 : 0.34;
        addFlowStream(
          [
            new THREE.Vector3(-halfSide - 0.25, 0.28, rz),
            new THREE.Vector3(-icSide * 0.72, 0.34, rz),
            new THREE.Vector3(0, crestY, rz),
          ],
          '#38bdf8',
          '#bae6fd',
          2,
          airSpeed,
          0.016
        );
        addFlowStream(
          [
            new THREE.Vector3(0, crestY, rz),
            new THREE.Vector3(icSide * 0.78, crestY + 0.10, rz),
            new THREE.Vector3(halfSide + 0.25, crestY + 0.18, rz),
          ],
          overIc ? '#fb923c' : '#f5c556',
          '#fef08a',
          2,
          airSpeed,
          0.016
        );
      }
    } else if (isHeatsink) {
      // Compact Convective Streams rising out of Extruded Heatsink Fin Channels
      const hsSpeed = 0.42 + Math.min(0.8, (res.airflowMs || 2) * 0.14);
      const xSlots = [-0.58, -0.20, 0.20, 0.58];
      xSlots.forEach((xs) => {
        addFlowStream(
          [
            new THREE.Vector3(xs, topStructureY - 0.46, ctx.cutaway ? -icSide * 0.55 : -icSide * 0.35),
            new THREE.Vector3(xs, topStructureY - 0.16, ctx.cutaway ? -icSide * 0.22 : 0),
            new THREE.Vector3(xs * 1.15, topStructureY + 0.22, ctx.cutaway ? -0.05 : 0.1),
            new THREE.Vector3(xs * 1.30, topStructureY + 0.58, ctx.cutaway ? 0.08 : 0.22),
          ],
          '#53d1cc',
          '#fde047',
          2,
          hsSpeed,
          0.014
        );
      });
    } else {
      // Natural Convection: Compact Rising Buoyancy Plumes (max +0.78 above IC!)
      const natSpeed = 0.32 + tjNorm * 0.25;
      const plumes = ctx.cutaway
        ? [
            [-0.45, -0.35],
            [0.0, -0.28],
            [0.45, -0.35],
            [-0.95, -0.65],
            [0.95, -0.65],
          ]
        : [
            [-0.42, -0.38],
            [0.42, -0.38],
            [-0.42, 0.38],
            [0.42, 0.38],
            [0.0, 0.0],
          ];
      plumes.forEach(([ox, oz], idx) => {
        const nearIc = Math.abs(ox) < 0.65;
        const y0 = nearIc ? topStructureY + 0.06 : 0.12;
        const rise = nearIc ? 0.72 : 0.62;
        addFlowStream(
          [
            new THREE.Vector3(ox, y0, oz),
            new THREE.Vector3(ox * 1.08 + (idx % 2 ? 0.07 : -0.07), y0 + rise * 0.38, oz * 1.05),
            new THREE.Vector3(ox * 1.18 - (idx % 2 ? 0.05 : -0.05), y0 + rise * 0.72, oz * 1.12),
            new THREE.Vector3(ox * 1.28, y0 + rise, oz * 1.18),
          ],
          flirHex(Math.max(0.62, tjNorm)),
          '#fef08a',
          2,
          natSpeed,
          0.015
        );
      });
    }
  }

  // --------------------------------------------------------------------------
  // 6. Clean, Large, Non-Overlapping CAD Temperature Callouts (4 Key Nodes)
  // --------------------------------------------------------------------------
  ctx.addCadTag(
    [hsCenterX, topStructureY + 0.36, ctx.cutaway ? -icSide * 0.2 : 0],
    `${pkgMeta.label} · Tj = ${res.junctionTempC.toFixed(1)}°C`,
    res.junctionTempC > res.maxTjC ? '#f87171' : '#fde047',
    1.4,
    true
  );
  ctx.addCadTag(
    [-icSide * 0.98, 0.38, ctx.cutaway ? 0.08 : 0.3],
    `Pad Tc = ${res.copperTempC.toFixed(1)}°C`,
    '#fb923c',
    1.2
  );
  ctx.addCadTag(
    [halfSide * 0.66, 0.24, ctx.cutaway ? -cutDepth * 0.45 : halfSide * 0.55],
    `PCB Tb = ${res.boardTempC.toFixed(1)}°C`,
    '#6edcd8',
    1.2
  );
  ctx.addCadTag(
    [0, -pcbH - 0.34, ctx.cutaway ? 0.16 : halfSide * 0.52],
    vCount > 0
      ? `${vCount}× Copper Vias (−${(res.viaSavingsC || 0).toFixed(1)}°C)`
      : '0 Thermal Vias · Heat Trapped',
    vCount > 0 ? '#f5b076' : '#f87171',
    1.45
  );

  if (isForced) {
    ctx.addCadTag(
      [-halfSide * 0.85, topStructureY + 0.25, ctx.cutaway ? -0.45 : 0],
      `AIR ${res.airflowMs.toFixed(1)} m/s →`,
      '#38bdf8',
      1.3
    );
  }

  // Deterministic frame-rate-independent animator (first arg = elapsed seconds t)
  if (animArrows.length > 0) {
    ctx.addAnimator((t) => {
      for (const a of animArrows) {
        const u = ((t * a.speed + a.phase) % 1 + 1) % 1;
        a.mesh.position.copy(a.curve.getPointAt(u));
        const tangent = a.curve.getTangentAt(u).normalize();
        a.mesh.quaternion.setFromUnitVectors(upAxis, tangent);
      }
    });
  }

  // Tight, dramatic front-right isometric framing aimed right at the cutaway cross-section!
  return {
    pos: ctx.cutaway ? [2.95, 2.35, 3.85] : [3.85, 3.1, 4.15],
    target: [0, ctx.cutaway ? -0.06 : 0.1, ctx.cutaway ? -0.35 : 0],
  };
}
