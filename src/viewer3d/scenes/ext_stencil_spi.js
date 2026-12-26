// ============================================================================
// 3D Macro CAD Scene: EXT-6 SMT Stencil Aperture, Paste Release & True 3D SPI
// Authoritative Industrial Visual Grammar:
//   - IPC-7525B/C Figure 1: Precision brushed 304 stainless-steel stencil foil
//     with true solid cutaway section (L, W, T) & 5° laser-tapered aperture walls
//   - AllPCB / ASMPT Phase III: Authentic snap-off separation showing clean
//     pad transfer (AR >= AR_min) vs sticky paste clinging in walls (AR < AR_min)
//   - SurfaceMountProcess: Authentic 60° stainless squeegee blade + rolling paste
//   - J-STD-005 / PCBAndAssembly: 70°-sloped solder paste cross-section with
//     visible SAC305 metallic micro-spheres proving the 5-Ball / 8-Ball Rule
//   - Koh Young KY8030-3 / aSPIre3 True 3D SPI: High-contrast 0..180 µm rainbow
//     3D height topography + XY point-cloud mesh, dual-direction sinusoidal
//     Moiré projection lenses + IR-RGB optical ring, and 3D µm Z-height colorbar.
// ============================================================================
import * as THREE from 'three';

function makeRoundedRectPath(cx, cy, w, l, r) {
  const path = new THREE.Path();
  const hw = w * 0.5;
  const hl = l * 0.5;
  const rad = Math.min(r, hw * 0.92, hl * 0.92);
  path.moveTo(cx - hw + rad, cy - hl);
  path.lineTo(cx + hw - rad, cy - hl);
  if (rad > 1e-4) path.quadraticCurveTo(cx + hw, cy - hl, cx + hw, cy - hl + rad);
  path.lineTo(cx + hw, cy + hl - rad);
  if (rad > 1e-4) path.quadraticCurveTo(cx + hw, cy + hl, cx + hw - rad, cy + hl);
  path.lineTo(cx - hw + rad, cy + hl);
  if (rad > 1e-4) path.quadraticCurveTo(cx - hw, cy + hl, cx - hw, cy + hl - rad);
  path.lineTo(cx - hw, cy - hl + rad);
  if (rad > 1e-4) path.quadraticCurveTo(cx - hw, cy - hl, cx - hw + rad, cy - hl);
  path.closePath();
  return path;
}

function makeHomePlatePath(cx, cy, w, l, trimFrac) {
  const path = new THREE.Path();
  const hw = w * 0.5;
  const hl = l * 0.5;
  const c = Math.min(hw * 0.85, hl * 0.85, trimFrac * Math.min(w, l));
  path.moveTo(cx - hw, cy - hl);
  path.lineTo(cx + hw - c, cy - hl);
  path.lineTo(cx + hw, cy - hl + c);
  path.lineTo(cx + hw, cy + hl - c);
  path.lineTo(cx + hw - c, cy + hl);
  path.lineTo(cx - hw, cy + hl);
  path.closePath();
  return path;
}

function makeShapeFromPath(path) {
  const sh = new THREE.Shape();
  const pts = path.getPoints(28);
  if (pts.length > 0) {
    sh.moveTo(pts[0].x, pts[0].y);
    for (let i = 1; i < pts.length; i++) sh.lineTo(pts[i].x, pts[i].y);
    sh.closePath();
  }
  return sh;
}

// Koh Young True 3D SPI Rainbow Colormap (0 µm deep blue -> cyan -> green -> yellow -> red 180 µm)
function kyColor(normH) {
  const h = Math.max(0, Math.min(1, normH));
  if (h < 0.22) {
    const u = h / 0.22;
    return [Math.round(14 + 10 * u), Math.round(42 + 125 * u), Math.round(170 + 75 * u)];
  }
  if (h < 0.48) {
    const u = (h - 0.22) / 0.26;
    return [Math.round(24 + 34 * u), Math.round(167 + 68 * u), Math.round(245 - 155 * u)];
  }
  if (h < 0.76) {
    const u = (h - 0.48) / 0.28;
    return [Math.round(58 + 190 * u), Math.round(235 - 18 * u), Math.round(90 - 70 * u)];
  }
  const u = (h - 0.76) / 0.24;
  return [Math.round(248 + 7 * u), Math.round(217 - 165 * u), Math.round(20 + 18 * u)];
}

// Authentic Koh Young 3D SPI Topographic Height Texture WITH crisp XY measurement mesh lines
function createKohYoungSpiTexture(arPass, teFrac, isCircular = false) {
  if (typeof document === 'undefined') return null;
  const W = 256;
  const H = 256;
  const canvas = document.createElement('canvas');
  canvas.width = W;
  canvas.height = H;
  const ctx = canvas.getContext('2d');
  if (!ctx) return null;

  const img = ctx.createImageData(W, H);
  const d = img.data;
  for (let y = 0; y < H; y++) {
    const ny = (y / (H - 1)) * 2 - 1;
    for (let x = 0; x < W; x++) {
      const nx = (x / (W - 1)) * 2 - 1;
      const edge = isCircular ? Math.hypot(nx, ny) : Math.max(Math.abs(nx), Math.abs(ny));

      let h;
      if (edge > 0.89) {
        // 70° sloped deposit wall tapering rapidly down to royal-blue PCB datum
        h = Math.max(0.05, ((1 - Math.min(1, edge)) / 0.11) * (arPass ? 0.68 : 0.42));
      } else if (arPass && teFrac >= 0.84) {
        // Crisp nominal brick plateau (emerald-lime-yellow + subtle edge meniscus)
        const rim = Math.exp(-Math.pow((edge - 0.81) / 0.08, 2)) * 0.14;
        h = 0.63 + rim + 0.04 * Math.cos(nx * 2.2) * Math.cos(ny * 2.2);
      } else if (arPass) {
        // Borderline release: distinct amber-red dog-ear perimeter peaks
        const dogEar = Math.exp(-Math.pow((edge - 0.77) / 0.11, 2)) * 0.34;
        h = 0.56 + dogEar;
      } else {
        // Failed AR: deep blue-cyan scooped center crater with torn rim
        const scoop = (1 - Math.min(1, edge * edge)) * 0.48;
        const rim = Math.exp(-Math.pow((edge - 0.79) / 0.09, 2)) * 0.25;
        h = Math.max(0.07, 0.48 - scoop + rim);
      }

      let [r, g, b] = kyColor(h);
      // Overlay fine Koh Young 3D topographic point-cloud gridlines every 16 px
      if (x % 16 === 0 || y % 16 === 0) {
        r = Math.round(r * 0.66);
        g = Math.round(g * 0.66);
        b = Math.round(b * 0.66);
      }
      const idx = (y * W + x) * 4;
      d[idx] = r;
      d[idx + 1] = g;
      d[idx + 2] = b;
      d[idx + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

// Structured-light sinusoidal Moiré fringe pattern for Koh Young dual-projection curtains
function createMoireFringeTexture(accent) {
  if (typeof document === 'undefined') return null;
  const canvas = document.createElement('canvas');
  canvas.width = 128;
  canvas.height = 128;
  const ctx = canvas.getContext('2d');
  if (!ctx) return null;
  ctx.clearRect(0, 0, 128, 128);
  for (let x = 0; x < 128; x++) {
    const wave = 0.5 + 0.5 * Math.sin((x / 128) * Math.PI * 18);
    for (let y = 0; y < 128; y++) {
      // Soft vertical fade near optical head & pad surface
      const vFade = Math.sin((y / 127) * Math.PI);
      const alpha = ((0.03 + 0.24 * wave) * (0.35 + 0.65 * vFade)).toFixed(3);
      ctx.fillStyle =
        accent === 'amber'
          ? `rgba(245, 158, 11, ${alpha})`
          : `rgba(56, 189, 248, ${alpha})`;
      ctx.fillRect(x, y, 1, 1);
    }
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

// Camera-facing Koh Young 0..180 µm Z-Height Colorbar Sprite Texture
function createHeightScaleTexture(hUm, tUm) {
  if (typeof document === 'undefined') return null;
  const canvas = document.createElement('canvas');
  canvas.width = 192;
  canvas.height = 384;
  const ctx = canvas.getContext('2d');
  if (!ctx) return null;

  ctx.fillStyle = 'rgba(9, 14, 22, 0.90)';
  ctx.beginPath();
  ctx.roundRect(2, 2, 188, 380, 12);
  ctx.fill();
  ctx.strokeStyle = 'rgba(148, 163, 184, 0.45)';
  ctx.lineWidth = 2.5;
  ctx.stroke();

  const maxUm = Math.max(160, Math.ceil((tUm * 1.35) / 20) * 20);
  // Rainbow gradient column
  for (let y = 44; y <= 350; y++) {
    const norm = 1 - (y - 44) / 306;
    const [r, g, b] = kyColor(norm);
    ctx.fillStyle = `rgb(${r},${g},${b})`;
    ctx.fillRect(18, y, 36, 1);
  }
  ctx.strokeStyle = 'rgba(255,255,255,0.40)';
  ctx.lineWidth = 1.5;
  ctx.strokeRect(18, 44, 36, 306);

  ctx.fillStyle = '#ddbb83';
  ctx.font = '700 20px "IBM Plex Mono", "JetBrains Mono", monospace';
  ctx.fillText('SPI Z (µm)', 18, 30);

  ctx.font = '600 18px "IBM Plex Mono", "JetBrains Mono", monospace';
  ctx.fillStyle = '#cbd5e1';
  for (const tk of [1.0, 0.75, 0.5, 0.25, 0.0]) {
    const y = Math.round(350 - tk * 306);
    ctx.fillText(`${Math.round(tk * maxUm)}`, 66, y + 6);
  }

  // Foil thickness reference dash line (T)
  const tNorm = Math.max(0, Math.min(1, tUm / maxUm));
  const yFoil = Math.round(350 - tNorm * 306);
  ctx.strokeStyle = '#ddbb83';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(14, yFoil);
  ctx.lineTo(58, yFoil);
  ctx.stroke();

  // Measured deposit height readout badge (h)
  const hNorm = Math.max(0, Math.min(1, hUm / maxUm));
  const yMeas = Math.round(350 - hNorm * 306);
  ctx.fillStyle = '#53d1cc';
  ctx.fillRect(14, yMeas - 3, 44, 6);
  ctx.fillStyle = '#07111a';
  ctx.fillRect(62, yMeas - 16, 118, 30);
  ctx.strokeStyle = '#53d1cc';
  ctx.lineWidth = 2;
  ctx.strokeRect(62, yMeas - 16, 118, 30);
  ctx.fillStyle = '#6ee7b7';
  ctx.font = '700 19px "IBM Plex Mono", "JetBrains Mono", monospace';
  ctx.fillText(`h=${Math.round(hUm)}µm`, 69, yMeas + 6);

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function buildExtStencilSpiScene(ctx, inputs, res, globalOpts) {
  const isMetric = globalOpts?.units === 'Metric';
  const fmtLen = (mm) =>
    isMetric ? `${Number(mm).toFixed(2)} mm` : `${(mm / 0.0254).toFixed(1)} mil`;

  const wRaw = Math.max(0.08, res.apertureWidthMm || 0.25);
  const lRaw = Math.max(0.08, res.apertureLengthMm || 0.6);
  const tRaw = Math.max(0.04, res.stencilThicknessMm || 0.12);
  const maxSpan = Math.max(wRaw, lRaw);
  const isCirc = res.apertureShape === 'Circle';

  // Compact hero proportions — guaranteed 100% inside viewport with generous margins
  const padW = Math.max(0.92, Math.min(2.0, (wRaw / maxSpan) * 1.85 + 0.34));
  const padL = Math.max(1.12, Math.min(2.35, (lRaw / maxSpan) * 2.0 + 0.34));
  const foilT = Math.max(0.30, Math.min(0.72, (tRaw / wRaw) * padW * 0.82));

  const boardW = 5.1;
  const boardD = 4.1;
  const boardH = 0.46;
  const topY = boardH * 0.5;
  const maskH = 0.05;
  const cuH = 0.075;
  const padTopY = topY + cuH + 0.016;

  // ==========================================================================
  // 1. REALISTIC MULTI-PAD FR-4 PCB MACRO COUPON
  // ==========================================================================
  const pcb = ctx.addMesh(
    new THREE.BoxGeometry(boardW, boardH, boardD),
    ctx.mats.fr4Core,
    [0, 0, 0]
  );
  pcb.userData.probe = {
    label: 'FR-4 PCB Macro Coupon',
    value: `Aperture W=${fmtLen(wRaw)} × L=${fmtLen(lRaw)} · Foil T=${fmtLen(tRaw)}`,
  };
  // Bottom solid copper ground reference plane for realistic PCB stackup edge
  ctx.addMesh(
    new THREE.BoxGeometry(boardW + 0.02, 0.05, boardD + 0.02),
    ctx.mats.copperDark,
    [0, -boardH * 0.5 - 0.025, 0],
    [0, 0, 0],
    false
  );

  // Realistic pad array: 3 fine-pitch QFN/SMD pads (or single hero pad for QFN Thermal Window-Pane)
  const padXPositions =
    res.apertureShape === 'QFN Window-Pane' || padW > 1.62 ? [0] : [-1.62, 0, 1.62];

  // Dark-Emerald LPI Solder Mask with recessed NSMD pad windows
  const maskShape = new THREE.Shape();
  maskShape.moveTo(-boardW / 2, -boardD / 2);
  maskShape.lineTo(boardW / 2, -boardD / 2);
  maskShape.lineTo(boardW / 2, boardD / 2);
  maskShape.lineTo(-boardW / 2, boardD / 2);
  maskShape.closePath();
  for (const px of padXPositions) {
    if (isCirc) {
      const h = new THREE.Path();
      h.absarc(px, 0, padW * 0.56 + 0.09, 0, Math.PI * 2, false);
      maskShape.holes.push(h);
    } else {
      maskShape.holes.push(makeRoundedRectPath(px, 0, padW + 0.2, padL + 0.2, 0.07));
    }
  }
  const maskGeo = new THREE.ExtrudeGeometry(maskShape, { depth: maskH, bevelEnabled: false });
  maskGeo.rotateX(-Math.PI * 0.5);
  ctx.addMesh(maskGeo, ctx.mats.fr4Mask, [0, topY, 0], [0, 0, 0], false);

  // Silkscreen Pin-1 Polarity Dot & Pad Reference Fiducial on front-left of PCB
  ctx.addMesh(
    new THREE.CylinderGeometry(0.085, 0.085, 0.014, 18),
    new THREE.MeshBasicMaterial({ color: 0xe2e8f0 }),
    [-boardW * 0.42, topY + maskH + 0.008, boardD * 0.39],
    [0, 0, 0],
    false,
    false
  );

  // Copper + ENIG Gold SMT Pads & Rear Fanout Routing Traces
  for (const px of padXPositions) {
    const gCu = isCirc
      ? new THREE.CylinderGeometry(padW * 0.52, padW * 0.52, cuH, 32)
      : new THREE.BoxGeometry(padW * 1.03, cuH, padL * 1.03);
    const gAu = isCirc
      ? new THREE.CylinderGeometry(padW * 0.50, padW * 0.50, 0.018, 32)
      : new THREE.BoxGeometry(padW * 1.0, 0.018, padL * 1.0);
    const mCu = ctx.addMesh(gCu, ctx.mats.copper, [px, topY + cuH * 0.5, 0]);
    const mAu = ctx.addMesh(gAu, ctx.mats.gold, [px, topY + cuH + 0.009, 0], [0, 0, 0], false);
    const pr = {
      label: px === 0 ? 'Hero ENIG Copper SMT Pad (A_open)' : 'Adjacent Pitch SMT Pad',
      value: `${fmtLen(wRaw)} × ${fmtLen(lRaw)} (A_open = ${(wRaw * lRaw).toFixed(3)} mm²)`,
    };
    mCu.userData.probe = pr;
    mAu.userData.probe = pr;

    // Fine copper fanout trace exiting rear of each pad
    ctx.addMesh(
      new THREE.BoxGeometry(0.13, 0.028, (boardD - padL) * 0.42),
      ctx.mats.copper,
      [px, topY + 0.022, -padL * 0.5 - (boardD - padL) * 0.22],
      [0, 0, 0],
      false
    );
  }

  // ==========================================================================
  // 2. PRINTED 70°-SLOPED PASTE DEPOSIT(S) + KOH YOUNG 3D SPI TOPOGRAPHY
  // ==========================================================================
  const teFrac = Math.max(0.24, Math.min(1.02, (res.transferEfficiencyPct || 89) / 100));
  const depositH = foilT * teFrac;
  const spiTex = ctx.showFields ? createKohYoungSpiTexture(res.arPass, teFrac, isCirc) : null;

  const buildApertureSpecs = (cx) => {
    const specs = [];
    if (isCirc) {
      const p = new THREE.Path();
      p.absarc(cx, 0, padW * 0.47, 0, Math.PI * 2, false);
      specs.push({ path: p, cx, cz: 0, w: padW * 0.94, l: padW * 0.94, circ: true });
    } else if (res.apertureShape === 'Rounded Rectangle') {
      specs.push({
        path: makeRoundedRectPath(cx, 0, padW * 0.95, padL * 0.95, 0.16),
        cx,
        cz: 0,
        w: padW * 0.95,
        l: padL * 0.95,
        circ: false,
      });
    } else if (res.apertureShape === 'Home-Plate') {
      specs.push({
        path: makeHomePlatePath(
          cx,
          0,
          padW * 0.95,
          padL * 0.95,
          (res.homePlateTrimPct || 20) / 100
        ),
        cx,
        cz: 0,
        w: padW * 0.95,
        l: padL * 0.95,
        circ: false,
      });
    } else if (res.apertureShape === 'QFN Window-Pane' && res.qfnWindow) {
      const gx = Math.min(4, Math.max(2, res.qfnWindow.gridX || 3));
      const gy = Math.min(4, Math.max(2, res.qfnWindow.gridY || 3));
      const web = 0.11;
      const pw = (padW * 0.92 - (gx - 1) * web) / gx;
      const pl = (padL * 0.92 - (gy - 1) * web) / gy;
      const sx = gx * pw + (gx - 1) * web;
      const sz = gy * pl + (gy - 1) * web;
      for (let ix = 0; ix < gx; ix++) {
        for (let iy = 0; iy < gy; iy++) {
          const sxp = cx - sx * 0.5 + pw * 0.5 + ix * (pw + web);
          const szp = -sz * 0.5 + pl * 0.5 + iy * (pl + web);
          specs.push({
            path: makeRoundedRectPath(sxp, szp, pw, pl, 0.032),
            cx: sxp,
            cz: szp,
            w: pw,
            l: pl,
            circ: false,
          });
        }
      }
    } else {
      specs.push({
        path: makeRoundedRectPath(cx, 0, padW * 0.95, padL * 0.95, 0.03),
        cx,
        cz: 0,
        w: padW * 0.95,
        l: padL * 0.95,
        circ: false,
      });
    }
    return specs;
  };

  const pasteSideMat = new THREE.MeshStandardMaterial({
    color: ctx.showFields ? (res.arPass ? '#18a865' : '#2563eb') : '#8d99a6',
    roughness: 0.34,
    metalness: ctx.showFields ? 0.20 : 0.72,
  });

  const spiCapMat = ctx.showFields
    ? new THREE.MeshStandardMaterial({
        map: spiTex,
        color: spiTex ? 0xffffff : 0x34d399,
        roughness: 0.26,
        metalness: 0.10,
      })
    : null;

  const allStencilHoles = [];
  for (const px of padXPositions) {
    const specs = buildApertureSpecs(px);
    for (const sp of specs) {
      allStencilHoles.push(sp.path);
      const sh = makeShapeFromPath(sp.path);
      const bevelT = Math.min(0.038, depositH * 0.17);
      const pGeo = new THREE.ExtrudeGeometry(sh, {
        depth: depositH,
        bevelEnabled: true,
        bevelThickness: bevelT,
        bevelSize: 0.034, // authentic ~70° sloped paste brick walls
        bevelSegments: 2,
        curveSegments: 22,
      });
      pGeo.rotateX(-Math.PI * 0.5);
      const pMesh = ctx.addMesh(pGeo, pasteSideMat, [0, padTopY, 0]);
      pMesh.userData.probe = {
        label: `3D SPI Solder Paste Deposit (${res.selectedPowder})`,
        value: `TE ${res.transferEfficiencyPct.toFixed(1)}% · Vol ${res.predictedVolumeNl.toFixed(2)} nL · h=${res.predictedDepositHeightUm.toFixed(0)} µm`,
      };

      // Koh Young 3D SPI Displaced Rainbow Height-Map Top Surface on EVERY aperture shape!
      if (ctx.showFields && spiCapMat) {
        const segs = res.apertureShape === 'QFN Window-Pane' ? 10 : 22;
        const topGeo = sp.circ
          ? new THREE.CircleGeometry(sp.w * 0.49, 28)
          : new THREE.PlaneGeometry(sp.w * 0.96, sp.l * 0.96, segs, segs);
        topGeo.rotateX(-Math.PI * 0.5);

        if (!sp.circ) {
          const pos = topGeo.attributes.position;
          for (let i = 0; i < pos.count; i++) {
            const nx = pos.getX(i) / (sp.w * 0.48);
            const nz = pos.getZ(i) / (sp.l * 0.48);
            const edge = Math.max(Math.abs(nx), Math.abs(nz));
            let dh = 0;
            if (edge > 0.89) {
              dh = -((edge - 0.89) / 0.11) * depositH * 0.24;
            } else if (!res.arPass) {
              dh = -0.17 * (1 - edge * edge) + (edge > 0.72 ? 0.065 : 0);
            } else if (teFrac < 0.84) {
              dh = edge > 0.74 ? 0.06 : 0;
            } else {
              dh = 0.014 * Math.cos(nx * 1.6) * Math.cos(nz * 1.6);
            }
            pos.setY(i, dh);
          }
          topGeo.computeVertexNormals();
        }

        const cap = ctx.addMesh(
          topGeo,
          spiCapMat,
          [sp.cx, padTopY + depositH + bevelT + 0.004, sp.cz],
          [0, 0, 0],
          false
        );
        cap.userData.probe = {
          label: 'Koh Young True 3D SPI Topographic Height Map',
          value: res.arPass
            ? `PASS · Height ${res.predictedDepositHeightUm.toFixed(0)} µm (${res.transferEfficiencyPct.toFixed(1)}% TE)`
            : `FAIL · Scooped / Starved Deposit (AR ${res.areaRatio.toFixed(3)} < ${res.arMinRequired})`,
        };
      }
    }
  }

  // ==========================================================================
  // 3. VISIBLE J-STD-005 SAC305 SOLDER POWDER SPHERES ON HERO DEPOSIT FRONT!
  // Directly illustrates the 5-Ball Rule (rect) / 8-Ball Rule (circular)
  // ==========================================================================
  const ballsAcross = Math.max(2, Math.min(9, Math.round(res.ballsAcrossWidth || 5)));
  const fiveBallPass = Boolean(res.fiveBallPass);
  const ballR = Math.min(depositH * 0.25, (padW * 0.88) / (ballsAcross * 2));
  const ballRowsY = Math.max(2, Math.min(3, Math.floor((depositH * 0.92) / (ballR * 1.82))));

  const sphereGeo = new THREE.SphereGeometry(ballR, 14, 10);
  const sphereMat = new THREE.MeshStandardMaterial({
    color: fiveBallPass ? 0xe5ecf4 : 0xfb7185,
    emissive: fiveBallPass ? 0x1e293b : 0xb91c1c,
    emissiveIntensity: fiveBallPass ? 0.16 : 0.55,
    roughness: 0.16,
    metalness: 0.94,
  });

  const frontZ = (isCirc ? padW * 0.47 : padL * 0.475) + ballR * 0.38;
  const instBalls = new THREE.InstancedMesh(sphereGeo, sphereMat, ballsAcross * ballRowsY);
  const dummy = new THREE.Object3D();
  let bi = 0;
  for (let ry = 0; ry < ballRowsY; ry++) {
    const yB = padTopY + ballR + ry * ballR * 1.68;
    const inset = ry * ballR * 0.26;
    for (let cx = 0; cx < ballsAcross; cx++) {
      const span = Math.max(0.1, padW * 0.86 - ballR * 2 - inset * 2);
      const xB = -span * 0.5 + (ballsAcross === 1 ? 0 : (cx / (ballsAcross - 1)) * span);
      dummy.position.set(xB, yB, frontZ - ry * ballR * 0.20);
      dummy.updateMatrix();
      instBalls.setMatrixAt(bi++, dummy.matrix);
    }
  }
  instBalls.instanceMatrix.needsUpdate = true;
  instBalls.userData.probe = {
    label: `J-STD-005 ${res.selectedPowder} SAC305 Solder Powder (${isCirc ? '8-Ball' : '5-Ball'} Rule)`,
    value: `Max Ø ${res.powderMaxMicron} µm · ${res.ballsAcrossWidth.toFixed(1)} balls across W (${fiveBallPass ? 'PASS' : 'CLOG RISK'})`,
  };
  ctx.root.add(instBalls);

  // ==========================================================================
  // 4. PRECISION BRUSHED 304 STAINLESS-STEEL STENCIL FOIL (IPC-7525B Fig. 1!)
  // Uses true solid brushed stainless metal (ctx.mats.brushedSteel.map)!
  // In Cutaway mode (default), shows an authentic IPC-7525B front-open U-cut
  // through the hero aperture so you clearly inspect the walls & paste release.
  // ==========================================================================
  const foilW = boardW * 0.94;
  const foilD = boardD * 0.84;
  const foilShape = new THREE.Shape();
  if (ctx.cutaway && res.apertureShape !== 'QFN Window-Pane' && !isCirc) {
    // Authentic IPC-7525B Figure 1 front-open cross-section right across the hero aperture!
    const hw = padW * 0.475;
    const hl = padL * 0.475;
    foilShape.moveTo(-foilW / 2, -foilD / 2);
    foilShape.lineTo(foilW / 2, -foilD / 2);
    foilShape.lineTo(foilW / 2, foilD / 2);
    foilShape.lineTo(hw, foilD / 2);
    foilShape.lineTo(hw, -hl);
    foilShape.lineTo(-hw, -hl);
    foilShape.lineTo(-hw, foilD / 2);
    foilShape.lineTo(-foilW / 2, foilD / 2);
    foilShape.closePath();
    // Still punch flanking aperture holes cleanly
    for (const px of padXPositions) {
      if (px === 0) continue;
      for (const sp of buildApertureSpecs(px)) foilShape.holes.push(sp.path);
    }
  } else {
    foilShape.moveTo(-foilW / 2, -foilD / 2);
    foilShape.lineTo(foilW / 2, -foilD / 2);
    foilShape.lineTo(foilW / 2, foilD / 2);
    foilShape.lineTo(-foilW / 2, foilD / 2);
    foilShape.closePath();
    for (const h of allStencilHoles) foilShape.holes.push(h);
  }

  const foilTint =
    res.stencilTech === 'Electroformed Nickel'
      ? '#e2d8be'
      : res.stencilTech === 'Laser + Nano-Coated'
      ? '#9ed0ea'
      : '#cfd8e2';

  const foilMat = new THREE.MeshPhysicalMaterial({
    map: ctx.mats.brushedSteel?.map || null,
    color: foilTint,
    roughness: res.stencilTech === 'Electroformed Nickel' ? 0.16 : 0.25,
    metalness: 0.90,
    clearcoat: res.stencilTech === 'Laser + Nano-Coated' ? 0.85 : 0.18,
    clearcoatRoughness: 0.18,
  });

  const foilGroup = new THREE.Group();
  const foilGeo = new THREE.ExtrudeGeometry(foilShape, {
    depth: foilT,
    bevelEnabled: true,
    bevelThickness: 0.012,
    bevelSize: 0.010, // crisp micro-chamfered laser-cut edge!
    bevelSegments: 1,
    curveSegments: 24,
  });
  foilGeo.rotateX(-Math.PI * 0.5);
  const foilMesh = new THREE.Mesh(foilGeo, foilMat);
  foilMesh.castShadow = true;
  foilMesh.receiveShadow = true;
  foilMesh.userData.probe = {
    label: `${res.stencilTech} Stencil Foil (IPC-7525B)`,
    value: `T = ${fmtLen(tRaw)} · AR = ${res.areaRatio.toFixed(3)} (min ${res.arMinRequired})`,
  };
  foilGroup.add(foilMesh);

  // Subtle metallic highlight outline along laser-cut edges
  foilGroup.add(
    new THREE.LineSegments(
      new THREE.EdgesGeometry(foilGeo, 28),
      new THREE.LineBasicMaterial({
        color: res.arPass ? 0x53d1cc : 0xf43f5e,
        transparent: true,
        opacity: 0.62,
      })
    )
  );

  // AllPCB Phase III defect physics: if AR < AR_min, sticky solder paste clings inside aperture walls!
  if (!res.arPass) {
    const clingMat = new THREE.MeshStandardMaterial({
      color: 0xf43f5e,
      emissive: 0x9f1239,
      emissiveIntensity: 0.42,
      roughness: 0.48,
      metalness: 0.45,
    });
    for (const sgn of [-1, 1]) {
      const clump = new THREE.Mesh(new THREE.BoxGeometry(0.10, foilT * 0.72, padL * 0.78), clingMat);
      clump.position.set(sgn * (padW * 0.43), foilT * 0.5, 0);
      clump.userData.probe = {
        label: 'Wall-Cling Paste Residue (AR < AR_min Failure)',
        value: `Wall friction exceeds pad tack — TE dropped to ${res.transferEfficiencyPct.toFixed(0)}%`,
      };
      foilGroup.add(clump);
    }
  }

  // Step-Down Precision Etched Keepout Perimeter K1 (when mixed fine/coarse pitch requires step-down)
  if (res.stepAnalysis?.stepNeeded) {
    const k1Frame = new THREE.LineSegments(
      new THREE.EdgesGeometry(new THREE.BoxGeometry(padW + 0.95, 0.025, padL + 0.75)),
      new THREE.LineBasicMaterial({ color: 0xddbb83 })
    );
    k1Frame.position.set(0, foilT + 0.02, 0);
    foilGroup.add(k1Frame);
  }

  // Authentic 60° Brushed Stainless-Steel Squeegee Blade + Anodized Bar + Paste Roll Meniscus
  const sqHolder = new THREE.Mesh(
    new THREE.BoxGeometry(foilW * 0.78, 0.16, 0.18),
    ctx.mats.darkPolymer
  );
  sqHolder.position.set(0, foilT + 0.56, -foilD * 0.39);
  const sqBlade = new THREE.Mesh(
    new THREE.BoxGeometry(foilW * 0.76, 0.62, 0.042),
    ctx.mats.brushedSteel
  );
  sqBlade.rotation.x = -Math.PI / 6; // exact 60° SMT squeegee attack angle
  sqBlade.position.set(0, foilT + 0.29, -foilD * 0.31);
  sqBlade.userData.probe = {
    label: '60° Stainless-Steel Squeegee Blade',
    value: '60° print angle generates optimal hydrostatic rolling pressure into apertures',
  };
  const pasteRoll = new THREE.Mesh(
    new THREE.CylinderGeometry(0.105, 0.105, foilW * 0.72, 18),
    new THREE.MeshStandardMaterial({ color: 0x64748b, roughness: 0.40, metalness: 0.68 })
  );
  pasteRoll.rotation.z = Math.PI * 0.5;
  pasteRoll.position.set(0, foilT + 0.105, -foilD * 0.20);
  pasteRoll.userData.probe = {
    label: `Rolling ${res.selectedPowder} Solder Paste Fillet`,
    value: 'Thixotropic shear-thinning paste bead driven ahead of 60° blade',
  };
  foilGroup.add(sqHolder, sqBlade, pasteRoll);

  // Clean Phase III Snap-Off Separation Window (unobstructed view of both foil & printed deposits!)
  const restLiftY = padTopY + depositH + 0.92;
  foilGroup.position.y = restLiftY;
  ctx.root.add(foilGroup);

  ctx.addAnimator((t) => {
    const liftWave = 0.5 + 0.5 * Math.sin(t * 0.95);
    foilGroup.position.y = padTopY + depositH + 0.76 + liftWave * 0.38;
  });

  // ==========================================================================
  // 5. KOH YOUNG KY8030-3 TRUE 3D SPI DUAL-MOIRÉ OPTICAL HEAD & Z-COLORBAR!
  // ==========================================================================
  if (ctx.showFields) {
    const spiAccent = res.arPass && res.spiWindowPass ? 'cyan' : 'amber';
    const ledHex = spiAccent === 'cyan' ? 0x38bdf8 : 0xf59e0b;

    // Compact dark-anodized Koh Young optical sensor bar with dual angled Moiré projectors
    const headY = restLiftY + foilT + 1.05;
    const headBody = ctx.addMesh(
      new THREE.CylinderGeometry(0.68, 0.78, 0.20, 28),
      ctx.mats.darkPolymer,
      [0, headY, 0.12],
      [0, 0, 0],
      false
    );
    headBody.userData.probe = {
      label: 'Koh Young KY8030 True 3D SPI Optical Head',
      value: 'Dual-direction sinusoidal Moiré projection + IR-RGB ring (0.37 µm Z-res)',
    };
    // Illuminated IR-RGB optical ring underneath sensor head
    ctx.addMesh(
      new THREE.TorusGeometry(0.56, 0.032, 10, 32),
      new THREE.MeshBasicMaterial({ color: ledHex }),
      [0, headY - 0.105, 0.12],
      [Math.PI * 0.5, 0, 0],
      false,
      false
    );
    // Two angled side Moiré projector lenses (eliminates shadow & specular reflection!)
    for (const sgn of [-1, 1]) {
      ctx.addMesh(
        new THREE.CylinderGeometry(0.11, 0.14, 0.18, 16),
        ctx.mats.steel,
        [sgn * 0.52, headY - 0.08, 0.12],
        [0, 0, sgn * 0.42],
        false
      );
    }

    // Dual-Direction Sinusoidal Moiré Fringe Curtains scanning across hero deposit!
    const moireTex = createMoireFringeTexture(spiAccent);
    const beamMat = new THREE.MeshBasicMaterial({
      map: moireTex,
      color: 0xffffff,
      transparent: true,
      opacity: 0.72,
      side: THREE.DoubleSide,
      depthWrite: false,
    });
    const scanBeamL = ctx.addMesh(
      new THREE.PlaneGeometry(padW * 1.25, 0.92),
      beamMat,
      [-0.18, padTopY + depositH + 0.44, 0],
      [0, 0, 0.16],
      false,
      false
    );
    const scanBeamR = ctx.addMesh(
      new THREE.PlaneGeometry(padW * 1.25, 0.92),
      beamMat,
      [0.18, padTopY + depositH + 0.44, 0],
      [0, 0, -0.16],
      false,
      false
    );
    const scanLine = ctx.addMesh(
      new THREE.BoxGeometry(padW * 1.28, 0.022, 0.022),
      new THREE.MeshBasicMaterial({ color: ledHex }),
      [0, padTopY + depositH + 0.06, 0],
      [0, 0, 0],
      false,
      false
    );
    ctx.addAnimator((t) => {
      const zScan = Math.sin(t * 1.4) * (padL * 0.42);
      scanBeamL.position.z = zScan;
      scanBeamR.position.z = zScan;
      scanLine.position.z = zScan;
    });

    // Camera-facing Koh Young Rainbow Z-Height Scale Sprite (crisp from EVERY orbit angle!)
    const scaleTex = createHeightScaleTexture(res.predictedDepositHeightUm || 108, tRaw * 1000);
    if (scaleTex) {
      const scaleSprite = new THREE.Sprite(
        new THREE.SpriteMaterial({
          map: scaleTex,
          transparent: true,
          depthTest: true,
          depthWrite: false,
        })
      );
      scaleSprite.scale.set(0.95, 1.9, 1);
      scaleSprite.position.set(boardW * 0.5 + 0.62, topY + 1.05, 0.05);
      scaleSprite.userData.probe = {
        label: 'Koh Young 3D SPI Z-Height Colorbar (µm)',
        value: `Measured h = ${res.predictedDepositHeightUm.toFixed(0)} µm vs Foil T = ${(tRaw * 1000).toFixed(0)} µm`,
      };
      ctx.root.add(scaleSprite);
    }
  }

  // ==========================================================================
  // 6. CRISP TEXTBOOK IPC-7525B FIGURE 1 DIMENSIONS (W, L, T — ZERO CLIPPING!)
  // ==========================================================================
  ctx.addCadDimension(
    [-padW * 0.5, topY + 0.06, boardD * 0.5 + 0.24],
    [padW * 0.5, topY + 0.06, boardD * 0.5 + 0.24],
    `W = ${fmtLen(wRaw)}`,
    [0, 0.16, 0.14],
    '#53d1cc'
  );
  ctx.addCadDimension(
    [-boardW * 0.5 - 0.24, topY + 0.06, -padL * 0.5],
    [-boardW * 0.5 - 0.24, topY + 0.06, padL * 0.5],
    `L = ${fmtLen(lRaw)}`,
    [-0.42, 0.16, 0],
    '#93c5fd'
  );
  ctx.addCadDimension(
    [-boardW * 0.5 - 0.24, restLiftY, -foilD * 0.34],
    [-boardW * 0.5 - 0.24, restLiftY + foilT, -foilD * 0.34],
    `T = ${fmtLen(tRaw)}`,
    [-0.42, 0, 0],
    '#ddbb83'
  );

  // Compact centered status badge right above hero deposit (stays well inside portrait & landscape bounds)
  ctx.addCadTag(
    [0, restLiftY + foilT + 0.42, foilD * 0.34],
    `AR ${res.areaRatio.toFixed(2)} · TE ${res.transferEfficiencyPct.toFixed(0)}% · ${res.ballsAcrossWidth.toFixed(1)} BALLS`,
    res.arPass && res.fiveBallPass ? '#6ee7b7' : '#fb7185',
    1.55,
    true
  );

  return { pos: [4.9, 4.4, 5.9], target: [0.15, 0.95, 0] };
}
