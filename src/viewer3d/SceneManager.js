// ============================================================================
// SMTInsider PCB Engineering Workbench — Professional WebGL/Three.js 3D Engine
// Supports all 19 dedicated interactive PCB/SI/PI/EMI/Thermal 3D scenes
// ============================================================================
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';

function createFr4Texture() {
  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 256;
  const ctx = canvas.getContext('2d');
  ctx.fillStyle = '#1b5e36';
  ctx.fillRect(0, 0, 256, 256);
  // Subtle fiberglass weave grid
  ctx.strokeStyle = 'rgba(72, 175, 108, 0.16)';
  ctx.lineWidth = 2;
  for (let i = 0; i < 256; i += 8) {
    ctx.beginPath();
    ctx.moveTo(i, 0);
    ctx.lineTo(i, 256);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(0, i);
    ctx.lineTo(256, i);
    ctx.stroke();
  }
  ctx.strokeStyle = 'rgba(12, 42, 22, 0.22)';
  ctx.lineWidth = 1;
  for (let i = 4; i < 256; i += 8) {
    ctx.beginPath();
    ctx.moveTo(i, 0);
    ctx.lineTo(i, 256);
    ctx.stroke();
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(3, 3);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createCoreTexture() {
  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 256;
  const ctx = canvas.getContext('2d');
  ctx.fillStyle = '#73824a';
  ctx.fillRect(0, 0, 256, 256);
  ctx.strokeStyle = 'rgba(220, 232, 170, 0.18)';
  ctx.lineWidth = 2;
  for (let i = 0; i < 256; i += 6) {
    ctx.beginPath();
    ctx.moveTo(i, 0);
    ctx.lineTo(i, 256);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(0, i);
    ctx.lineTo(256, i);
    ctx.stroke();
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(4, 4);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createResistorFilmTexture(variant = 'ptf') {
  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 256;
  const ctx = canvas.getContext('2d');
  const isNicr = variant === 'nicr';
  ctx.fillStyle = isNicr ? '#6d7684' : '#2d3139';
  ctx.fillRect(0, 0, 256, 256);

  // Deterministic micro-grain (carbon polymer speckle for PTF vs fine brushed metal for NiP/NiCr)
  let seed = isNicr ? 4219 : 7331;
  const rand = () => {
    seed = (seed * 16807) % 2147483647;
    return (seed - 1) / 2147483646;
  };
  if (isNicr) {
    for (let y = 0; y < 256; y++) {
      const v = Math.round(104 + (rand() - 0.5) * 18);
      ctx.fillStyle = `rgb(${v},${v + 5},${v + 12})`;
      ctx.fillRect(0, y, 256, 1);
    }
  } else {
    for (let i = 0; i < 2400; i++) {
      const x = Math.floor(rand() * 256);
      const y = Math.floor(rand() * 256);
      const v = Math.round(34 + rand() * 34);
      ctx.fillStyle = `rgba(${v},${v + 2},${v + 6},0.55)`;
      ctx.fillRect(x, y, 2, 2);
    }
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(2, 2);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createGraniteTexture() {
  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 256;
  const ctx = canvas.getContext('2d');
  ctx.fillStyle = '#1b1d21';
  ctx.fillRect(0, 0, 256, 256);

  let seed = 9187;
  const rand = () => {
    seed = (seed * 16807) % 2147483647;
    return (seed - 1) / 2147483646;
  };
  for (let i = 0; i < 3600; i++) {
    const x = Math.floor(rand() * 256);
    const y = Math.floor(rand() * 256);
    const sz = rand() > 0.85 ? 2 : 1;
    const v = rand() > 0.9 ? Math.round(75 + rand() * 55) : Math.round(22 + rand() * 34);
    ctx.fillStyle = `rgba(${v},${v + 2},${v + 5},0.55)`;
    ctx.fillRect(x, y, sz, sz);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(4, 2);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createBrushedSteelTexture() {
  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 256;
  const ctx = canvas.getContext('2d');
  ctx.fillStyle = '#c8d0d8';
  ctx.fillRect(0, 0, 256, 256);

  let seed = 5101;
  const rand = () => {
    seed = (seed * 16807) % 2147483647;
    return (seed - 1) / 2147483646;
  };
  for (let y = 0; y < 256; y++) {
    const v = Math.round(188 + (rand() - 0.5) * 26);
    ctx.fillStyle = `rgb(${v},${v + 4},${v + 8})`;
    ctx.fillRect(0, y, 256, 1);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(3, 1);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createCaliperScaleTexture(showEncoder = false) {
  const canvas = document.createElement('canvas');
  canvas.width = 1536;
  canvas.height = 192;
  const ctx = canvas.getContext('2d');

  // Satin brushed stainless background
  const grad = ctx.createLinearGradient(0, 0, 0, 192);
  grad.addColorStop(0, '#cfd6de');
  grad.addColorStop(0.5, '#dde3ea');
  grad.addColorStop(1, '#bcc4ce');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 1536, 192);

  // Subtle horizontal brushed lines
  ctx.strokeStyle = 'rgba(255,255,255,0.14)';
  ctx.lineWidth = 1;
  for (let y = 4; y < 192; y += 5) {
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(1536, y);
    ctx.stroke();
  }

  // Central capacitive scale strip (reveals copper stator comb when cutaway=true)
  ctx.fillStyle = showEncoder ? '#26302a' : '#252a31';
  ctx.fillRect(60, 74, 1440, 44);
  if (showEncoder) {
    ctx.fillStyle = '#d97b38';
    for (let x = 72; x < 1490; x += 12) {
      ctx.fillRect(x, 79, 5, 34);
    }
  } else {
    ctx.fillStyle = '#94a3b8';
    ctx.font = '600 18px "JetBrains Mono", Consolas, monospace';
    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    ctx.fillText('ABSOLUTE  AOS  ·  HARDENED STAINLESS', 96, 97);
    ctx.textAlign = 'right';
    ctx.fillText('0.01 mm / 0.0005 in', 1465, 97);
  }

  // Bottom Metric Scale (0 .. 150 mm)
  const xStart = 110;
  const xEnd = 1460;
  const pxPerMm = (xEnd - xStart) / 150;
  ctx.strokeStyle = '#181c21';
  ctx.fillStyle = '#181c21';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'bottom';
  ctx.font = '700 18px "JetBrains Mono", Consolas, monospace';
  for (let mm = 0; mm <= 150; mm++) {
    const x = xStart + mm * pxPerMm;
    const isTen = mm % 10 === 0;
    const isFive = mm % 5 === 0;
    const len = isTen ? 36 : isFive ? 25 : 15;
    ctx.lineWidth = isTen ? 2.6 : 1.5;
    ctx.beginPath();
    ctx.moveTo(x, 192);
    ctx.lineTo(x, 192 - len);
    ctx.stroke();
    if (isTen && mm <= 140) {
      ctx.fillText(String(mm), x, 152);
    }
  }
  ctx.font = '700 16px "JetBrains Mono", Consolas, monospace';
  ctx.fillText('mm', 1492, 165);

  // Top Imperial Scale (0 .. 6 in, 0.05 in ticks)
  const pxPerIn = pxPerMm * 25.4;
  ctx.textBaseline = 'top';
  ctx.font = '700 18px "JetBrains Mono", Consolas, monospace';
  for (let step = 0; step <= 116; step++) {
    const inches = step * 0.05;
    const x = xStart + inches * pxPerIn;
    if (x > xEnd + 8) break;
    const isWhole = step % 20 === 0;
    const isHalf = step % 10 === 0;
    const isTenth = step % 2 === 0;
    const len = isWhole ? 34 : isHalf ? 26 : isTenth ? 20 : 12;
    ctx.lineWidth = isWhole ? 2.6 : 1.5;
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, len);
    ctx.stroke();
    if (isWhole) {
      ctx.fillText(String(step / 20), x, 37);
    }
  }
  ctx.font = '700 16px "JetBrains Mono", Consolas, monospace';
  ctx.fillText('in', 1492, 24);

  const tex = new THREE.CanvasTexture(canvas);
  tex.anisotropy = 8;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createCaliperLcdTexture(primaryText, primaryUnit, secondaryText, modeTag = 'ABS') {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 192;
  const ctx = canvas.getContext('2d');

  // Authentic reflective grey-sage Digimatic LCD panel with soft bezel shadow
  const bg = ctx.createLinearGradient(0, 0, 0, 192);
  bg.addColorStop(0, '#a8bbb0');
  bg.addColorStop(0.18, '#bccdc2');
  bg.addColorStop(1, '#a9bcb1');
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, 512, 192);

  // Subtle recessed inner shadow border
  ctx.strokeStyle = 'rgba(20, 32, 26, 0.35)';
  ctx.lineWidth = 8;
  ctx.strokeRect(4, 4, 504, 184);

  // Top-left ABS / INC badge
  ctx.fillStyle = '#18241e';
  ctx.fillRect(18, 18, 58, 24);
  ctx.fillStyle = '#bccdc2';
  ctx.font = '700 15px "JetBrains Mono", Consolas, monospace';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(modeTag, 47, 30);

  // Faint ghost segments for authentic LCD depth
  ctx.fillStyle = 'rgba(20, 34, 28, 0.08)';
  ctx.font = '700 76px "JetBrains Mono", Consolas, monospace';
  ctx.textAlign = 'right';
  ctx.textBaseline = 'middle';
  ctx.fillText('888.88', 418, 86);

  // Crisp main digital readout
  ctx.fillStyle = '#101915';
  ctx.font = '700 72px "JetBrains Mono", Consolas, monospace';
  ctx.fillText(primaryText, 418, 86, 330);

  // Unit on right
  ctx.font = '700 28px "JetBrains Mono", Consolas, monospace';
  ctx.textAlign = 'left';
  ctx.fillText(primaryUnit, 426, 98, 74);

  // Divider hairline + secondary conversion readout
  ctx.strokeStyle = 'rgba(16, 25, 21, 0.25)';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(18, 136);
  ctx.lineTo(494, 136);
  ctx.stroke();

  ctx.fillStyle = '#1a2822';
  ctx.font = '600 22px "JetBrains Mono", Consolas, monospace';
  ctx.textAlign = 'center';
  ctx.fillText(secondaryText, 256, 164, 476);

  const tex = new THREE.CanvasTexture(canvas);
  tex.anisotropy = 4;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createGaugeBlockTexture(header, mainLine, subLine, variant = 'carbide') {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 256;
  const ctx = canvas.getContext('2d');

  const isCopper = variant === 'copper';
  const grad = ctx.createLinearGradient(0, 0, 512, 256);
  if (isCopper) {
    grad.addColorStop(0, '#c66d34');
    grad.addColorStop(0.5, '#dd884c');
    grad.addColorStop(1, '#a95826');
  } else {
    grad.addColorStop(0, '#464d57');
    grad.addColorStop(0.45, '#646e7c');
    grad.addColorStop(1, '#3b414a');
  }
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 512, 256);

  // Subtle machined border frame
  ctx.strokeStyle = isCopper ? 'rgba(40,18,6,0.38)' : 'rgba(220,230,242,0.28)';
  ctx.lineWidth = 6;
  ctx.strokeRect(14, 14, 484, 228);

  // Laser-etched metrology text
  ctx.fillStyle = isCopper ? 'rgba(36, 16, 6, 0.86)' : 'rgba(232, 238, 246, 0.9)';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.font = '600 22px "JetBrains Mono", Consolas, monospace';
  ctx.fillText(header, 256, 56, 450);

  ctx.font = '700 56px "JetBrains Mono", Consolas, monospace';
  ctx.fillText(mainLine, 256, 132, 450);

  ctx.font = '600 26px "JetBrains Mono", Consolas, monospace';
  ctx.fillStyle = isCopper ? 'rgba(48, 22, 8, 0.78)' : 'rgba(186, 200, 216, 0.86)';
  ctx.fillText(subLine, 256, 198, 450);

  const tex = new THREE.CanvasTexture(canvas);
  tex.anisotropy = 4;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createInstrumentScreenTexture({
  title,
  primary,
  secondary,
  barFrac = 0.5,
  barColor = '#34d399',
  ticks = [],
  accent = '#38bdf8',
}) {
  const canvas = document.createElement('canvas');
  canvas.width = 640;
  canvas.height = 360;
  const ctx = canvas.getContext('2d');

  // Deep instrument OLED panel
  ctx.fillStyle = '#0d1218';
  ctx.fillRect(0, 0, 640, 360);
  ctx.strokeStyle = '#253140';
  ctx.lineWidth = 6;
  ctx.strokeRect(3, 3, 634, 354);

  // Header strip
  ctx.fillStyle = '#151e29';
  ctx.fillRect(10, 10, 620, 44);
  ctx.fillStyle = accent;
  ctx.font = '700 20px "JetBrains Mono", Consolas, monospace';
  ctx.textAlign = 'left';
  ctx.textBaseline = 'middle';
  ctx.fillText(title, 26, 33);

  // Primary measurement
  ctx.fillStyle = '#f1f5f9';
  ctx.font = '700 84px "JetBrains Mono", Consolas, monospace';
  ctx.textAlign = 'center';
  ctx.fillText(primary, 320, 138, 590);

  // Secondary equivalents
  ctx.fillStyle = '#94a3b8';
  ctx.font = '600 25px "JetBrains Mono", Consolas, monospace';
  ctx.fillText(secondary, 320, 212, 600);

  // Scale Bar-Graph
  const bx = 36;
  const by = 262;
  const bw = 568;
  const bh = 28;
  ctx.fillStyle = '#182230';
  ctx.fillRect(bx, by, bw, bh);
  ctx.strokeStyle = '#334155';
  ctx.lineWidth = 2;
  ctx.strokeRect(bx, by, bw, bh);

  const clamped = Math.max(0.02, Math.min(1, barFrac));
  ctx.fillStyle = barColor;
  ctx.fillRect(bx + 2, by + 2, (bw - 4) * clamped, bh - 4);

  // Reference ticks below bar
  ctx.fillStyle = '#94a3b8';
  ctx.font = '600 17px "JetBrains Mono", Consolas, monospace';
  ctx.textAlign = 'center';
  for (const tk of ticks) {
    const tx = bx + tk.frac * bw;
    ctx.strokeStyle = '#64748b';
    ctx.beginPath();
    ctx.moveTo(tx, by + bh);
    ctx.lineTo(tx, by + bh + 9);
    ctx.stroke();
    ctx.fillText(tk.label, tx, by + bh + 26);
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.anisotropy = 4;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createCadDimensionLabel(text, color = '#cfd7e3') {
  const canvas = document.createElement('canvas');
  canvas.width = 360;
  canvas.height = 68;
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.font = '600 26px "JetBrains Mono", Consolas, monospace';
  const tw = Math.min(330, Math.ceil(ctx.measureText(text).width) + 24);
  const x0 = Math.floor((canvas.width - tw) / 2);
  ctx.fillStyle = 'rgba(20, 22, 26, 0.84)';
  ctx.strokeStyle = 'rgba(148, 163, 184, 0.42)';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.roundRect(x0, 10, tw, 48, 5);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = color;
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(text, canvas.width / 2, 35, tw - 12);

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  const mat = new THREE.SpriteMaterial({
    map: tex,
    transparent: true,
    depthTest: false,
    depthWrite: false,
  });
  const sp = new THREE.Sprite(mat);
  sp.scale.set(1.25, 0.235, 1);
  sp.renderOrder = 15;
  return sp;
}

function createEmbeddedResistorFieldMaterial({
  isAnnular = false,
  isSubtractive = false,
  heatLevel = 0.45,
  rInNorm = 0.35,
  rOutNorm = 1.0,
} = {}) {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    side: THREE.DoubleSide,
    uniforms: {
      uTime: { value: 0 },
      uIsAnnular: { value: isAnnular ? 1.0 : 0.0 },
      uIsSubtractive: { value: isSubtractive ? 1.0 : 0.0 },
      uHeat: { value: heatLevel },
      uRIn: { value: rInNorm },
      uROut: { value: rOutNorm },
    },
    vertexShader: `
      varying vec2 vUv;
      varying vec3 vLocal;
      void main() {
        vUv = uv;
        vLocal = position;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: `
      uniform float uTime;
      uniform float uIsAnnular;
      uniform float uIsSubtractive;
      uniform float uHeat;
      uniform float uRIn;
      uniform float uROut;
      varying vec2 vUv;
      varying vec3 vLocal;

      void main() {
        float flow = 0.0;
        float thermal = 0.0;

        if (uIsAnnular > 0.5) {
          float r = length(vLocal.xz);
          float rFrac = clamp((r - uRIn) / max(uROut - uRIn, 0.05), 0.0, 1.0);
          // True coaxial current density J(r) ~ 1/r: higher density near inner via
          float jCrowding = 1.0 - smoothstep(0.0, 0.85, rFrac);
          float wave = 0.5 + 0.5 * sin(rFrac * 22.0 - uTime * 3.0);
          flow = pow(wave, 5.0) * (0.35 + 0.65 * jCrowding);
          thermal = (0.35 + 0.65 * jCrowding) * uHeat;
        } else {
          // Uniform longitudinal current flow + parabolic Joule heating peaking at center
          float xNorm = vUv.x;
          float centerHeat = 1.0 - pow((xNorm - 0.5) * 2.0, 2.0);
          float edgeMask = smoothstep(0.0, 0.08, vUv.y) * smoothstep(1.0, 0.92, vUv.y);
          float streamLanes = 0.65 + 0.35 * cos((vUv.y - 0.5) * 6.28318 * 4.0);
          float pulse = pow(0.5 + 0.5 * sin(xNorm * 24.0 - uTime * 3.2), 5.0);
          flow = pulse * streamLanes * edgeMask;
          thermal = centerHeat * uHeat * (0.55 + 0.45 * edgeMask);
        }

        vec3 coolCol = uIsSubtractive > 0.5 ? vec3(0.32, 0.68, 0.82) : vec3(0.26, 0.72, 0.64);
        vec3 warmCol = vec3(0.92, 0.52, 0.18);
        vec3 hotCol = vec3(0.96, 0.30, 0.18);

        vec3 baseHeat = mix(coolCol, warmCol, clamp(thermal * 1.15, 0.0, 1.0));
        if (thermal > 0.75) {
          baseHeat = mix(baseHeat, hotCol, (thermal - 0.75) / 0.25);
        }

        vec3 flowTint = mix(baseHeat, vec3(0.98, 0.88, 0.62), flow * 0.65);
        float alpha = clamp(0.18 + thermal * 0.34 + flow * 0.42, 0.0, 0.78);
        gl_FragColor = vec4(flowTint, alpha);
      }
    `,
  });
}

function createHeatmapTexture(intensity = 0.65) {
  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 256;
  const ctx = canvas.getContext('2d');
  const grad = ctx.createRadialGradient(128, 128, 8, 128, 128, 130);
  if (intensity > 0.85) {
    grad.addColorStop(0.0, '#ffffff');
    grad.addColorStop(0.18, '#ffea00');
    grad.addColorStop(0.42, '#ff3b00');
    grad.addColorStop(0.7, '#991155');
    grad.addColorStop(1.0, '#102848');
  } else if (intensity > 0.5) {
    grad.addColorStop(0.0, '#fff066');
    grad.addColorStop(0.25, '#ff7700');
    grad.addColorStop(0.55, '#cc2244');
    grad.addColorStop(0.8, '#1e5078');
    grad.addColorStop(1.0, '#12362a');
  } else {
    grad.addColorStop(0.0, '#ffaa22');
    grad.addColorStop(0.3, '#44cc66');
    grad.addColorStop(0.65, '#1976a5');
    grad.addColorStop(1.0, '#12362a');
  }
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 256, 256);
  // Overlay subtle PCB grid lines
  ctx.strokeStyle = 'rgba(255,255,255,0.08)';
  ctx.lineWidth = 1;
  for (let i = 0; i < 256; i += 16) {
    ctx.beginPath();
    ctx.moveTo(i, 0);
    ctx.lineTo(i, 256);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(0, i);
    ctx.lineTo(256, i);
    ctx.stroke();
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createFusingShaderMaterial(stressRatio = 0.6) {
  return new THREE.ShaderMaterial({
    uniforms: {
      uTime: { value: 0 },
      uStress: { value: stressRatio },
    },
    vertexShader: `
      varying vec3 vLocalPos;
      varying vec3 vNormal;
      void main() {
        vLocalPos = position;
        vNormal = normalize(normalMatrix * normal);
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: `
      uniform float uTime;
      uniform float uStress;
      varying vec3 vLocalPos;
      varying vec3 vNormal;
      void main() {
        float distCenter = abs(vLocalPos.x) / 3.4;
        float heatProfile = exp(-distCenter * distCenter * 4.5);
        float pulse = 0.92 + 0.08 * sin(uTime * 6.0);
        float temp = clamp(uStress * heatProfile * 1.25 * pulse, 0.0, 1.4);

        vec3 copper = vec3(0.84, 0.48, 0.22);
        vec3 redHot = vec3(0.95, 0.14, 0.04);
        vec3 orangeHot = vec3(1.0, 0.58, 0.08);
        vec3 whiteHot = vec3(1.0, 0.97, 0.88);

        vec3 col = copper;
        if (temp < 0.45) {
          col = mix(copper, redHot, smoothstep(0.15, 0.45, temp));
        } else if (temp < 0.85) {
          col = mix(redHot, orangeHot, smoothstep(0.45, 0.85, temp));
        } else {
          col = mix(orangeHot, whiteHot, smoothstep(0.85, 1.15, temp));
        }

        // Diffuse studio shading blended with self-emission when hot
        vec3 lightDir = normalize(vec3(0.5, 0.9, 0.6));
        float ndl = 0.42 + 0.58 * max(dot(vNormal, lightDir), 0.0);
        vec3 shaded = col * mix(ndl, 1.25, smoothstep(0.35, 1.0, temp));

        // If fused (uStress >= 1.0), char the edges near center gap
        if (uStress >= 1.0 && abs(vLocalPos.x) < 0.55) {
          float charAmt = smoothstep(0.55, 0.22, abs(vLocalPos.x));
          shaded = mix(shaded, vec3(0.08, 0.05, 0.04), charAmt * 0.65);
        }
        gl_FragColor = vec4(shaded, 1.0);
      }
    `,
  });
}

function createTrapezoidExtrude(wBottom, wTop, height, length) {
  const shape = new THREE.Shape();
  shape.moveTo(-wBottom / 2, 0);
  shape.lineTo(wBottom / 2, 0);
  shape.lineTo(wTop / 2, height);
  shape.lineTo(-wTop / 2, height);
  shape.closePath();
  const geo = new THREE.ExtrudeGeometry(shape, {
    depth: length,
    bevelEnabled: false,
  });
  geo.translate(0, 0, -length / 2);
  geo.rotateY(Math.PI / 2); // Extrude along X axis
  return geo;
}

export class SceneManager {
  constructor(container) {
    this.container = container;
    this.sceneKey = null;
    this.wireframe = false;
    this.cutaway = true;
    this.paused = false;
    this.autoRotate = false;
    this.showFields = true;
    this.disposed = false;
    this.clock = new THREE.Clock();
    this.elapsed = 0;
    this.pulseTime = 0;
    this.animators = [];

    const w = Math.max(container.clientWidth || 640, 200);
    const h = Math.max(container.clientHeight || 360, 200);

    // Renderer
    this.renderer = new THREE.WebGLRenderer({
      antialias: true,
      alpha: false,
      powerPreference: 'high-performance',
    });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.setSize(w, h);
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.15;
    container.appendChild(this.renderer.domElement);

    // Scene & Studio Environment (Classic Graphite CAD Viewport)
    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color('#1b1d21');
    this.scene.fog = new THREE.Fog('#1b1d21', 18, 42);

    const pmrem = new THREE.PMREMGenerator(this.renderer);
    this.envTex = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
    this.scene.environment = this.envTex;
    pmrem.dispose();

    // Camera & OrbitControls
    this.camera = new THREE.PerspectiveCamera(40, w / h, 0.1, 100);
    this.camera.position.set(5.5, 4.2, 6.2);
    this.defaultCamPos = new THREE.Vector3(5.5, 4.2, 6.2);
    this.defaultTarget = new THREE.Vector3(0, 0.2, 0);

    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.07;
    this.controls.minDistance = 2.0;
    this.controls.maxDistance = 22.0;
    this.controls.target.copy(this.defaultTarget);

    // Studio 3-point lighting
    const hemi = new THREE.HemisphereLight('#d9ecff', '#272a2e', 0.75);
    this.scene.add(hemi);

    const keyLight = new THREE.DirectionalLight('#fff8ed', 1.75);
    keyLight.position.set(6, 10, 7);
    keyLight.castShadow = true;
    keyLight.shadow.mapSize.set(1024, 1024);
    keyLight.shadow.camera.near = 1;
    keyLight.shadow.camera.far = 28;
    keyLight.shadow.camera.left = -7;
    keyLight.shadow.camera.right = 7;
    keyLight.shadow.camera.top = 7;
    keyLight.shadow.camera.bottom = -7;
    keyLight.shadow.bias = -0.0005;
    this.scene.add(keyLight);

    const rimLight = new THREE.DirectionalLight('#b8cde0', 0.58);
    rimLight.position.set(-7, 5, -6);
    this.scene.add(rimLight);

    const copperFill = new THREE.DirectionalLight('#f2c098', 0.38);
    copperFill.position.set(3, -3, -5);
    this.scene.add(copperFill);

    // Lab reference floor grid (Classic Graphite Studio)
    const grid = new THREE.GridHelper(18, 24, '#3a3d45', '#292c32');
    grid.position.y = -1.65;
    this.scene.add(grid);

    const floorGeo = new THREE.PlaneGeometry(24, 24);
    const floorMat = new THREE.ShadowMaterial({ opacity: 0.35 });
    const floor = new THREE.Mesh(floorGeo, floorMat);
    floor.rotation.x = -Math.PI / 2;
    floor.position.y = -1.64;
    floor.receiveShadow = true;
    this.scene.add(floor);

    // Shared PBR textures & reusable materials
    this.fr4Tex = createFr4Texture();
    this.coreTex = createCoreTexture();
    this.ptfTex = createResistorFilmTexture('ptf');
    this.nicrTex = createResistorFilmTexture('nicr');
    this.graniteTex = createGraniteTexture();
    this.brushedSteelTex = createBrushedSteelTexture();
    this.mats = this._createSharedMaterials();

    // Dynamic active scene root group
    this.activeGroup = new THREE.Group();
    this.scene.add(this.activeGroup);

    // ResizeObserver for crisp resizing
    this.resizeObserver = new ResizeObserver(() => this.resize());
    this.resizeObserver.observe(container);

    // Start render loop
    this._raf = requestAnimationFrame(() => this._tick());
  }

  _createSharedMaterials() {
    return {
      fr4Mask: new THREE.MeshPhysicalMaterial({
        map: this.fr4Tex,
        color: '#1b5c37',
        roughness: 0.58,
        metalness: 0.03,
        clearcoat: 0.12,
        clearcoatRoughness: 0.52,
      }),
      fr4Core: new THREE.MeshStandardMaterial({
        map: this.coreTex,
        color: '#7c8c4c',
        roughness: 0.72,
        metalness: 0.02,
      }),
      prepreg: new THREE.MeshStandardMaterial({
        color: '#9aa464',
        roughness: 0.62,
        metalness: 0.02,
        transparent: true,
        opacity: 0.62,
      }),
      copper: new THREE.MeshStandardMaterial({
        color: '#d97b38',
        roughness: 0.24,
        metalness: 0.88,
      }),
      copperDark: new THREE.MeshStandardMaterial({
        color: '#a85a24',
        roughness: 0.32,
        metalness: 0.84,
      }),
      gold: new THREE.MeshStandardMaterial({
        color: '#e5b842',
        roughness: 0.2,
        metalness: 0.94,
      }),
      solder: new THREE.MeshStandardMaterial({
        color: '#cfd6de',
        roughness: 0.22,
        metalness: 0.9,
      }),
      steel: new THREE.MeshStandardMaterial({
        color: '#9aa4b0',
        roughness: 0.28,
        metalness: 0.88,
      }),
      brushedSteel: new THREE.MeshStandardMaterial({
        map: this.brushedSteelTex,
        color: '#d4dce4',
        roughness: 0.24,
        metalness: 0.88,
      }),
      granite: new THREE.MeshPhysicalMaterial({
        map: this.graniteTex,
        color: '#25282e',
        roughness: 0.22,
        metalness: 0.06,
        clearcoat: 0.45,
        clearcoatRoughness: 0.2,
      }),
      darkPolymer: new THREE.MeshStandardMaterial({
        color: '#20242a',
        roughness: 0.52,
        metalness: 0.12,
      }),
      brass: new THREE.MeshStandardMaterial({
        color: '#d6ae55',
        roughness: 0.26,
        metalness: 0.9,
      }),
      ceramic: new THREE.MeshStandardMaterial({
        color: '#a47549',
        roughness: 0.42,
        metalness: 0.06,
      }),
      icEpoxy: new THREE.MeshStandardMaterial({
        color: '#24262b',
        roughness: 0.55,
        metalness: 0.08,
      }),
      ptfBlue: new THREE.MeshStandardMaterial({
        color: '#d97b38',
        roughness: 0.28,
        metalness: 0.86,
      }),
      ptfOverlap: new THREE.MeshStandardMaterial({
        color: '#6e4f3c',
        roughness: 0.62,
        metalness: 0.26,
      }),
      ptfResistor: new THREE.MeshStandardMaterial({
        map: this.ptfTex,
        color: '#343942',
        roughness: 0.82,
        metalness: 0.08,
      }),
      nicrResistor: new THREE.MeshStandardMaterial({
        map: this.nicrTex,
        color: '#7a8391',
        roughness: 0.36,
        metalness: 0.72,
      }),
      aluminum: new THREE.MeshStandardMaterial({
        color: '#c8d2dc',
        roughness: 0.2,
        metalness: 0.92,
      }),
      alBlueStripe: new THREE.MeshStandardMaterial({
        color: '#1c5db8',
        roughness: 0.35,
        metalness: 0.4,
      }),
      quartz: new THREE.MeshPhysicalMaterial({
        color: '#d8f3ff',
        roughness: 0.1,
        metalness: 0.05,
        transmission: 0.65,
        transparent: true,
        opacity: 0.72,
      }),
      conformalCoat: new THREE.MeshPhysicalMaterial({
        color: '#66d9ff',
        roughness: 0.15,
        metalness: 0.0,
        transparent: true,
        opacity: 0.24,
      }),
      warnGlow: new THREE.MeshStandardMaterial({
        color: '#f59e0b',
        emissive: '#f59e0b',
        emissiveIntensity: 0.75,
        transparent: true,
        opacity: 0.38,
      }),
      critGlow: new THREE.MeshStandardMaterial({
        color: '#ef4444',
        emissive: '#ef4444',
        emissiveIntensity: 1.0,
        transparent: true,
        opacity: 0.42,
      }),
      okGlow: new THREE.MeshStandardMaterial({
        color: '#34d399',
        emissive: '#10b981',
        emissiveIntensity: 0.75,
        transparent: true,
        opacity: 0.5,
      }),
    };
  }

  resize() {
    if (this.disposed || !this.container) return;
    const w = Math.max(this.container.clientWidth, 100);
    const h = Math.max(this.container.clientHeight, 100);
    const prevAspect = this.camera.aspect;
    const nextAspect = w / h;
    this.camera.aspect = nextAspect;
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(w, h);
    if (Math.abs(nextAspect - prevAspect) > 0.08 && this.activeGroup.children.length > 0) {
      this.resetCamera();
    }
  }

  setWireframe(flag) {
    this.wireframe = Boolean(flag);
    this.activeGroup.traverse((obj) => {
      if (obj.isMesh && obj.material && 'wireframe' in obj.material) {
        obj.material.wireframe = this.wireframe;
      }
    });
  }

  setCutaway(flag) {
    this.cutaway = Boolean(flag);
    if (this._lastUpdateArgs) {
      this.updateScene(...this._lastUpdateArgs, false);
    }
  }

  setPaused(flag) {
    this.paused = Boolean(flag);
  }

  setAutoRotate(flag) {
    this.autoRotate = Boolean(flag);
    this.controls.autoRotate = this.autoRotate;
    this.controls.autoRotateSpeed = 1.4;
  }

  setShowFields(flag) {
    this.showFields = Boolean(flag);
    if (this._lastUpdateArgs) {
      this.updateScene(...this._lastUpdateArgs, false);
    }
  }

  _computeFitDistance(center) {
    const aspect = this.camera.aspect || 1.33;
    const vFovRad = THREE.MathUtils.degToRad(this.camera.fov);
    const hFovRad = 2 * Math.atan(Math.tan(vFovRad / 2) * Math.max(aspect, 0.45));

    // Measure actual active 3D scene bounds so no mesh is ever clipped horizontally or vertically
    const box = new THREE.Box3().setFromObject(this.activeGroup);
    if (box.isEmpty()) {
      return this.defaultCamPos.distanceTo(this.defaultTarget);
    }
    const sphere = box.getBoundingSphere(new THREE.Sphere());
    if (center) center.copy(sphere.center);
    const r = Math.max(sphere.radius, 1.2);
    const distV = r / Math.sin(vFovRad / 2);
    const distH = r / Math.sin(hFovRad / 2);
    return Math.max(distV, distH) * 1.06;
  }

  resetCamera() {
    const center = this.defaultTarget.clone();
    const fitDist = this._computeFitDistance(center);
    const dir = this.defaultCamPos.clone().sub(this.defaultTarget);
    if (dir.lengthSq() < 1e-4) dir.set(1, 0.75, 1.1);
    dir.normalize();
    this.camera.position.copy(center).addScaledVector(dir, fitDist);
    this.controls.target.copy(center);
    this.controls.update();
  }

  setCameraPreset(view = 'iso') {
    if (view === 'iso') {
      this.resetCamera();
      return;
    }
    const center = this.defaultTarget.clone();
    const fitDist = this._computeFitDistance(center);
    if (view === 'top') {
      this.camera.position.set(center.x, center.y + fitDist, center.z + 0.01);
    } else if (view === 'front') {
      this.camera.position.set(center.x, center.y + fitDist * 0.14, center.z + fitDist);
    } else if (view === 'side') {
      this.camera.position.set(center.x + fitDist, center.y + fitDist * 0.16, center.z);
    }
    this.controls.target.copy(center);
    this.controls.update();
  }

  triggerSolvePulse() {
    this.pulseTime = 0.65;
  }

  _clearActiveGroup() {
    this.animators = [];
    const sharedSet = new Set(Object.values(this.mats));
    while (this.activeGroup.children.length > 0) {
      const child = this.activeGroup.children[0];
      this.activeGroup.remove(child);
      child.traverse((obj) => {
        if (obj.geometry) obj.geometry.dispose();
        if (obj.material) {
          const arr = Array.isArray(obj.material) ? obj.material : [obj.material];
          for (const m of arr) {
            if (!sharedSet.has(m)) {
              if (
                m.map &&
                m.map !== this.fr4Tex &&
                m.map !== this.coreTex &&
                m.map !== this.ptfTex &&
                m.map !== this.nicrTex &&
                m.map !== this.graniteTex &&
                m.map !== this.brushedSteelTex
              ) {
                m.map.dispose();
              }
              m.dispose();
            }
          }
        }
      });
    }
  }

  _addMesh(geo, mat, pos = [0, 0, 0], rot = [0, 0, 0], cast = true, receive = true) {
    const m = new THREE.Mesh(geo, mat);
    m.position.set(pos[0], pos[1], pos[2]);
    m.rotation.set(rot[0], rot[1], rot[2]);
    m.castShadow = cast;
    m.receiveShadow = receive;
    if ('wireframe' in mat) mat.wireframe = this.wireframe;
    this.activeGroup.add(m);
    return m;
  }

  _addCurvedFieldLine(points, colorHex = '#38bdf8', opacity = 0.85, radius = 0.022) {
    if (!this.showFields) return null;
    const curve = new THREE.CatmullRomCurve3(points);
    const geo = new THREE.TubeGeometry(curve, 24, radius, 6, false);
    const mat = new THREE.MeshBasicMaterial({
      color: colorHex,
      transparent: true,
      opacity,
    });
    const mesh = new THREE.Mesh(geo, mat);
    this.activeGroup.add(mesh);
    return { mesh, curve };
  }

  _statusColor(status) {
    if (status === 'critical') return '#ef4444';
    if (status === 'warn') return '#f59e0b';
    return '#34d399';
  }

  updateScene(sceneKey, inputs, result, globalOpts, resetCamIfNew = true) {
    this._lastUpdateArgs = [sceneKey, inputs, result, globalOpts];
    const isNewScene = this.sceneKey !== sceneKey;
    this.sceneKey = sceneKey;
    this._clearActiveGroup();

    const builders = {
      bandwidth: () => this._buildBandwidth(inputs, result),
      'conductor-impedance': () => this._buildConductorImpedance(inputs, result),
      'conductor-properties': () => this._buildConductorProperties(inputs, result),
      'differential-pairs': () => this._buildDifferentialPairs(inputs, result),
      'er-effective': () => this._buildErEffective(inputs, result),
      wavelength: () => this._buildWavelength(inputs, result),
      'via-properties': () => this._buildViaProperties(inputs, result),
      padstack: () => this._buildPadstack(inputs, result),
      mechanical: () => this._buildMechanical(inputs, result),
      'min-spacing': () => this._buildMinSpacing(inputs, result),
      pdn: () => this._buildPdn(inputs, result),
      'fusing-current': () => this._buildFusingCurrent(inputs, result),
      thermal: () => this._buildThermal(inputs, result),
      'embedded-resistors': () => this._buildEmbeddedResistors(inputs, result, globalOpts),
      'planar-inductors': () => this._buildPlanarInductors(inputs, result),
      'ppm-xtal': () => this._buildPpmXtal(inputs, result),
      'xl-xc': () => this._buildXlXc(inputs, result),
      'ohms-law': () => this._buildOhmsLaw(inputs, result),
      conversion: () => this._buildConversion(inputs, result),
    };

    const fn = builders[sceneKey] || builders['via-properties'];
    const camPreset = fn() || { pos: [5.5, 4.2, 6.2], target: [0, 0.2, 0] };

    this.defaultCamPos.set(...camPreset.pos);
    this.defaultTarget.set(...camPreset.target);
    if (isNewScene && resetCamIfNew) {
      this.resetCamera();
    }
    this.setWireframe(this.wireframe);
  }

  // ==========================================================================
  // 1. Bandwidth & Max Conductor Length — Trace + 10-90% Wavefront + L_max Gate
  // ==========================================================================
  _buildBandwidth(inputs, res) {
    // PCB board + GND plane
    this._addMesh(new THREE.BoxGeometry(8.2, 0.45, 2.8), this.mats.fr4Mask, [0, -0.25, 0]);
    this._addMesh(new THREE.BoxGeometry(8.22, 0.08, 2.82), this.mats.copperDark, [0, -0.5, 0]);

    // Signal trace (microstrip on top, or semi-transparent top dielectric for stripline)
    this._addMesh(new THREE.BoxGeometry(7.6, 0.1, 0.36), this.mats.copper, [0, 0.03, 0]);
    if (res.circuit === 'Stripline') {
      const topSub = new THREE.MeshPhysicalMaterial({
        color: '#2d8a52',
        transparent: true,
        opacity: 0.32,
        roughness: 0.3,
      });
      this._addMesh(new THREE.BoxGeometry(8.2, 0.32, 2.8), topSub, [0, 0.18, 0], [0, 0, 0], false);
    }

    // Source & Load SMD pads
    this._addMesh(new THREE.BoxGeometry(0.45, 0.14, 0.6), this.mats.gold, [-3.8, 0.05, 0]);
    this._addMesh(new THREE.BoxGeometry(0.45, 0.14, 0.6), this.mats.gold, [3.8, 0.05, 0]);

    // Max Conductor Length marker gate (scaled from maxLengthIpcInches)
    const normLen = Math.min(0.88, Math.max(0.18, res.maxLengthIpcInches / 6.0));
    const gateX = -3.6 + normLen * 7.2;
    const gateMat = new THREE.MeshBasicMaterial({
      color: this._statusColor(res.status),
      transparent: true,
      opacity: 0.32,
      side: THREE.DoubleSide,
    });
    this._addMesh(new THREE.PlaneGeometry(2.2, 1.8), gateMat, [gateX, 0.9, 0], [0, Math.PI / 2, 0], false);
    this._addMesh(new THREE.CylinderGeometry(0.03, 0.03, 1.9, 10), this.mats.gold, [gateX, 0.9, -1.1]);
    this._addMesh(new THREE.CylinderGeometry(0.03, 0.03, 1.9, 10), this.mats.gold, [gateX, 0.9, 1.1]);

    // 10%-90% Sigmoid Wavefront Ribbon animated along X
    const segs = 90;
    const waveGeo = new THREE.BufferGeometry();
    const positions = new Float32Array((segs + 1) * 3);
    waveGeo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
    const waveLineMat = new THREE.LineBasicMaterial({ color: '#38bdf8' });
    const waveLine = new THREE.Line(waveGeo, waveLineMat);
    this.activeGroup.add(waveLine);

    // 10% and 90% threshold spheres riding the rising edge
    const mkMat = new THREE.MeshStandardMaterial({
      color: '#facc15',
      emissive: '#eab308',
      emissiveIntensity: 0.9,
    });
    const dot10 = this._addMesh(new THREE.SphereGeometry(0.09, 14, 14), mkMat, [0, 0.3, 0]);
    const dot90 = this._addMesh(new THREE.SphereGeometry(0.09, 14, 14), mkMat, [0, 1.2, 0]);

    // Glow wave pulse traveling along copper trace
    const pulseMat = new THREE.MeshBasicMaterial({
      color: '#38bdf8',
      transparent: true,
      opacity: 0.65,
    });
    const pulseBlock = this._addMesh(new THREE.BoxGeometry(0.7, 0.14, 0.44), pulseMat, [-3.6, 0.05, 0], [0, 0, 0], false);

    const slope = Math.min(4.5, Math.max(0.7, 2.2 / Math.max(res.risetimeNs, 0.15)));
    this.animators.push((t) => {
      const cycle = ((t * 0.55) % 1.0);
      const edgeX = -3.8 + cycle * 7.6;
      const posAttr = waveGeo.attributes.position;
      for (let i = 0; i <= segs; i++) {
        const x = -3.8 + (i / segs) * 7.6;
        // Sigmoid step wave traveling +X with subtle overshoot
        const s = 1.0 / (1.0 + Math.exp((x - edgeX) * slope * 2.2));
        const overshoot = 0.08 * Math.exp(-((x - (edgeX - 0.55)) ** 2) * 3.0);
        const y = 0.25 + (s + overshoot * s) * 1.15;
        posAttr.setXYZ(i, x, y, 0);
      }
      posAttr.needsUpdate = true;
      const dx = 1.0 / (slope * 1.05);
      dot10.position.set(Math.max(-3.8, Math.min(3.8, edgeX + dx)), 0.37, 0);
      dot90.position.set(Math.max(-3.8, Math.min(3.8, edgeX - dx)), 1.28, 0);
      pulseBlock.position.x = edgeX;
    });

    return { pos: [0.2, 3.8, 7.6], target: [0, 0.35, 0] };
  }

  // ==========================================================================
  // 2. Conductor Impedance — Cross-Section + GND Polygons + E/H Field Lines
  // ==========================================================================
  _buildConductorImpedance(inputs, res) {
    const topo = res.topology;
    const wVis = Math.min(2.6, Math.max(0.45, (inputs.widthMils || 17) * 0.065));
    const hVis = Math.min(1.8, Math.max(0.35, (inputs.heightMils || 10) * 0.08));
    const h2Vis = Math.min(1.6, Math.max(0.35, (inputs.height2Mils || 10) * 0.08));
    const gVis = Math.min(1.5, Math.max(0.25, (inputs.gapMils || 8) * 0.07));
    const tVis = Math.min(0.26, Math.max(0.08, (res.copperThicknessMils || 2.1) * 0.055));
    const len = 5.4;

    // Bottom GND plane + lower dielectric
    this._addMesh(new THREE.BoxGeometry(6.2, 0.14, len), this.mats.copperDark, [0, -hVis / 2 - 0.08, 0]);
    this._addMesh(new THREE.BoxGeometry(6.2, hVis, len), this.mats.fr4Core, [0, 0, 0]);

    // Signal copper trace
    const traceY = hVis / 2 + tVis / 2;
    this._addMesh(new THREE.BoxGeometry(wVis, tVis, len), this.mats.copper, [0, traceY, 0]);

    // Mismatch status glow shell around trace
    const haloMat = res.status === 'critical' ? this.mats.critGlow : res.status === 'warn' ? this.mats.warnGlow : this.mats.okGlow;
    const halo = this._addMesh(
      new THREE.BoxGeometry(wVis + 0.16, tVis + 0.12, len + 0.02),
      haloMat,
      [0, traceY, 0],
      [0, 0, 0],
      false
    );

    if (topo === 'Stripline' || topo === 'Asymmetric Stripline' || topo === 'Embedded Microstrip') {
      const topSubMat = new THREE.MeshPhysicalMaterial({
        map: this.coreTex,
        color: '#8da155',
        transparent: true,
        opacity: this.cutaway ? 0.42 : 0.85,
        roughness: 0.5,
      });
      this._addMesh(new THREE.BoxGeometry(6.2, h2Vis, len), topSubMat, [0, hVis / 2 + h2Vis / 2, 0], [0, 0, 0], false);
      if (topo !== 'Embedded Microstrip') {
        this._addMesh(new THREE.BoxGeometry(6.2, 0.14, len), this.mats.copperDark, [0, hVis / 2 + h2Vis + 0.07, 0]);
      }
    }

    if (topo === 'Coplanar Waveguide') {
      const sideW = Math.max(0.8, (6.2 - wVis - 2 * gVis) / 2);
      const offsetX = wVis / 2 + gVis + sideW / 2;
      this._addMesh(new THREE.BoxGeometry(sideW, tVis, len), this.mats.copperDark, [-offsetX, traceY, 0]);
      this._addMesh(new THREE.BoxGeometry(sideW, tVis, len), this.mats.copperDark, [offsetX, traceY, 0]);
    }

    // Animated E-field arcs from trace to GND planes/coplanar pads
    const fieldDots = [];
    if (this.showFields) {
      const zSlices = [-1.8, 0, 1.8];
      for (const z of zSlices) {
        for (const side of [-1, 1]) {
          // Downward substrate E-field
          const ptsDown = [
            new THREE.Vector3(side * wVis * 0.35, traceY - tVis / 2, z),
            new THREE.Vector3(side * (wVis * 0.75 + 0.25), 0, z),
            new THREE.Vector3(side * (wVis * 1.15 + 0.45), -hVis / 2, z),
          ];
          const f1 = this._addCurvedFieldLine(ptsDown, '#38bdf8', 0.75, 0.02);
          if (f1) {
            const dot = this._addMesh(
              new THREE.SphereGeometry(0.05, 8, 8),
              new THREE.MeshBasicMaterial({ color: '#7dd3fc' }),
              [0, 0, 0],
              [0, 0, 0],
              false
            );
            fieldDots.push({ dot, curve: f1.curve, offset: Math.abs(z) * 0.2 });
          }
          // Coplanar lateral E-field or upper stripline E-field
          if (topo === 'Coplanar Waveguide') {
            const ptsLat = [
              new THREE.Vector3(side * (wVis / 2), traceY, z),
              new THREE.Vector3(side * (wVis / 2 + gVis * 0.5), traceY + 0.28, z),
              new THREE.Vector3(side * (wVis / 2 + gVis), traceY, z),
            ];
            this._addCurvedFieldLine(ptsLat, '#facc15', 0.85, 0.022);
          } else if (topo === 'Stripline' || topo === 'Asymmetric Stripline') {
            const ptsUp = [
              new THREE.Vector3(side * wVis * 0.35, traceY + tVis / 2, z),
              new THREE.Vector3(side * (wVis * 0.8 + 0.25), hVis / 2 + h2Vis * 0.5, z),
              new THREE.Vector3(side * (wVis * 1.15 + 0.4), hVis / 2 + h2Vis, z),
            ];
            this._addCurvedFieldLine(ptsUp, '#38bdf8', 0.7, 0.02);
          }
        }
      }
    }

    this.animators.push((t) => {
      halo.material.opacity = 0.22 + 0.16 * Math.sin(t * 3.5);
      for (const item of fieldDots) {
        const u = (t * 0.7 + item.offset) % 1.0;
        item.dot.position.copy(item.curve.getPoint(u));
      }
    });

    return { pos: [4.2, 3.0, 5.8], target: [0, 0.2, 0] };
  }

  // ==========================================================================
  // 3. Conductor Properties — Copper Trace with Skin-Depth Current Gradient
  // ==========================================================================
  _buildConductorProperties(inputs, res) {
    const wBot = Math.min(2.8, Math.max(0.7, (inputs.widthMils || 10) * 0.11));
    const tVis = Math.min(0.9, Math.max(0.35, (res.copperThicknessMils || 2.1) * 0.22));
    const etch = Math.max(1, inputs.etchFactor || 2);
    const wTop = Math.max(wBot * 0.5, wBot - tVis / etch);
    const len = 6.2;

    // FR-4 base
    this._addMesh(new THREE.BoxGeometry(len + 0.8, 0.45, 3.4), this.mats.fr4Mask, [0, -0.25, 0]);

    // Outer skin shell (glows bright where skin current concentrates!)
    const skinFrac = Math.min(0.95, Math.max(0.08, (res.skinDepthMils || 0.26) / Math.max(res.copperThicknessMils || 2.1, 0.2)));
    const outerGeo = createTrapezoidExtrude(wBot, wTop, tVis, len);
    const outerMat = new THREE.MeshStandardMaterial({
      color: '#f59e0b',
      emissive: res.status === 'critical' ? '#ef4444' : '#f97316',
      emissiveIntensity: 0.35 + (1 - skinFrac) * 0.55,
      roughness: 0.25,
      metalness: 0.82,
      transparent: this.cutaway,
      opacity: this.cutaway ? 0.72 : 1.0,
    });
    this._addMesh(outerGeo, outerMat, [0, 0, 0]);

    // Inner dead-zone core (grows larger as skin depth shrinks at higher frequencies!)
    const coreScale = Math.max(0.12, 1.0 - skinFrac * 0.85);
    const innerGeo = createTrapezoidExtrude(wBot * coreScale, wTop * coreScale, tVis * coreScale, len + 0.04);
    const innerMat = new THREE.MeshStandardMaterial({
      color: '#3b2416',
      roughness: 0.6,
      metalness: 0.45,
    });
    this._addMesh(innerGeo, innerMat, [0, tVis * (1 - coreScale) * 0.5, 0]);

    // Front cross-section skin-layer highlight frame (at +X end)
    const particles = [];
    const pMat = new THREE.MeshBasicMaterial({ color: '#fef08a' });
    for (let i = 0; i < 24; i++) {
      const ang = (i / 24) * Math.PI * 2;
      const zOff = Math.cos(ang) * (wBot * 0.46);
      const yOff = tVis * 0.5 + Math.sin(ang) * (tVis * 0.44);
      const p = this._addMesh(new THREE.SphereGeometry(0.055, 8, 8), pMat, [0, yOff, zOff], [0, 0, 0], false);
      particles.push({ mesh: p, phase: i / 24 });
    }

    this.animators.push((t) => {
      const speed = 0.4 + Math.min(1.5, (inputs.currentAmps || 1) * 0.25);
      for (const p of particles) {
        const u = (t * speed + p.phase) % 1.0;
        p.mesh.position.x = -len / 2 + u * len;
      }
      outerMat.emissiveIntensity = 0.35 + (1 - skinFrac) * 0.5 + 0.1 * Math.sin(t * 4);
    });

    return { pos: [5.4, 2.7, 4.4], target: [0, 0.25, 0] };
  }

  // ==========================================================================
  // 4. Differential Pairs / XTALK — Coupled Pair + Anti-Phase Waves + XTALK Arcs
  // ==========================================================================
  _buildDifferentialPairs(inputs, res) {
    const wVis = Math.min(0.9, Math.max(0.26, (inputs.widthMils || 7) * 0.065));
    const sVis = Math.min(1.5, Math.max(0.22, (inputs.spacingMils || 7) * 0.075));
    const hVis = Math.min(1.1, Math.max(0.32, (inputs.heightMils || 5) * 0.09));
    const len = 6.8;

    this._addMesh(new THREE.BoxGeometry(len + 0.6, hVis, 4.2), this.mats.fr4Mask, [0, -hVis / 2, 0]);
    this._addMesh(new THREE.BoxGeometry(len + 0.62, 0.1, 4.22), this.mats.copperDark, [0, -hVis - 0.05, 0]);

    const zOff = (wVis + sVis) / 2;
    this._addMesh(new THREE.BoxGeometry(len, 0.12, wVis), this.mats.copper, [0, 0.06, -zOff]);
    this._addMesh(new THREE.BoxGeometry(len, 0.12, wVis), this.mats.copper, [0, 0.06, zOff]);

    // Animated differential (+V / -V) wave ribbons above D+ and D-
    const segs = 64;
    const mkWave = (zPos, colorHex) => {
      const geo = new THREE.BufferGeometry();
      geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array((segs + 1) * 3), 3));
      const line = new THREE.Line(geo, new THREE.LineBasicMaterial({ color: colorHex }));
      this.activeGroup.add(line);
      return { geo, zPos };
    };
    const wPos = mkWave(-zOff, '#38bdf8');
    const wNeg = mkWave(zOff, '#fb7185');

    // Crosstalk field arcs leaping across gap S
    const xtalkArcs = [];
    const arcColor = res.nextPct > 8 ? '#ef4444' : res.nextPct > 4 ? '#f59e0b' : '#a78bfa';
    if (this.showFields) {
      for (let i = -2; i <= 2; i++) {
        const x = i * 1.25;
        const pts = [
          new THREE.Vector3(x, 0.12, -zOff + wVis / 2),
          new THREE.Vector3(x, 0.12 + Math.min(0.9, 0.25 + res.couplingK * 1.2), 0),
          new THREE.Vector3(x, 0.12, zOff - wVis / 2),
        ];
        const a = this._addCurvedFieldLine(pts, arcColor, 0.8, 0.025);
        if (a) xtalkArcs.push(a.mesh);
      }
    }

    this.animators.push((t) => {
      for (let i = 0; i <= segs; i++) {
        const x = -len / 2 + (i / segs) * len;
        const ph = x * 1.8 - t * 4.5;
        const amp = 0.36;
        wPos.geo.attributes.position.setXYZ(i, x, 0.65 + Math.sin(ph) * amp, wPos.zPos);
        wNeg.geo.attributes.position.setXYZ(i, x, 0.65 - Math.sin(ph) * amp, wNeg.zPos);
      }
      wPos.geo.attributes.position.needsUpdate = true;
      wNeg.geo.attributes.position.needsUpdate = true;
      xtalkArcs.forEach((m, idx) => {
        m.material.opacity = 0.35 + 0.55 * Math.abs(Math.sin(t * 4.5 - idx * 0.6));
      });
    });

    return { pos: [4.8, 3.6, 5.4], target: [0, 0.35, 0] };
  }

  // ==========================================================================
  // 5. Er Effective — Dielectric Slice with Air vs FR-4 E-Field Partition
  // ==========================================================================
  _buildErEffective(inputs, res) {
    const wVis = Math.min(2.6, Math.max(0.5, (inputs.widthMils || 17) * 0.08));
    const hVis = Math.min(1.6, Math.max(0.45, (inputs.heightMils || 10) * 0.095));
    const tVis = Math.min(0.28, Math.max(0.09, (res.totalCopperMils || 2.1) * 0.07));
    const len = 4.6;

    // Ground plane + FR-4 dielectric slice
    this._addMesh(new THREE.BoxGeometry(5.8, 0.16, len), this.mats.copperDark, [0, -hVis / 2 - 0.08, 0]);
    const dielMat = new THREE.MeshPhysicalMaterial({
      map: this.fr4Tex,
      color: '#259652',
      roughness: 0.35,
      transparent: true,
      opacity: this.cutaway ? 0.68 : 0.96,
    });
    this._addMesh(new THREE.BoxGeometry(5.8, hVis, len), dielMat, [0, 0, 0]);

    // Microstrip copper trace
    const traceY = hVis / 2 + tVis / 2;
    this._addMesh(new THREE.BoxGeometry(wVis, tVis, len), this.mats.copper, [0, traceY, 0]);

    // Air E-field loops (cyan) vs Dielectric E-field lines (emerald/yellow)
    const dots = [];
    if (this.showFields) {
      for (const z of [-1.4, 0, 1.4]) {
        // Dense vertical dielectric field lines directly under trace
        for (let i = -2; i <= 2; i++) {
          const x = (i / 2.4) * (wVis * 0.45);
          const pts = [
            new THREE.Vector3(x, hVis / 2, z),
            new THREE.Vector3(x * 1.15, 0, z),
            new THREE.Vector3(x * 1.3, -hVis / 2, z),
          ];
          const f = this._addCurvedFieldLine(pts, '#4ade80', 0.85, 0.018);
          if (f && z === 0) {
            const d = this._addMesh(new THREE.SphereGeometry(0.045, 8, 8), new THREE.MeshBasicMaterial({ color: '#bbf7d0' }), [0, 0, 0], [0, 0, 0], false);
            dots.push({ dot: d, curve: f.curve, phase: (i + 2) * 0.15 });
          }
        }
        // Fringing air-to-substrate field arches (visually depicting Er_eff < Er!)
        for (const side of [-1, 1]) {
          const ptsAir = [
            new THREE.Vector3(side * wVis * 0.48, traceY + tVis * 0.4, z),
            new THREE.Vector3(side * (wVis * 0.9 + 0.55), traceY + 0.95, z),
            new THREE.Vector3(side * (wVis * 1.2 + 1.0), hVis / 2, z),
            new THREE.Vector3(side * (wVis * 1.2 + 0.8), -hVis / 2, z),
          ];
          const fa = this._addCurvedFieldLine(ptsAir, '#38bdf8', 0.8, 0.022);
          if (fa && z === 0) {
            const d = this._addMesh(new THREE.SphereGeometry(0.05, 8, 8), new THREE.MeshBasicMaterial({ color: '#e0f2fe' }), [0, 0, 0], [0, 0, 0], false);
            dots.push({ dot: d, curve: fa.curve, phase: side > 0 ? 0.2 : 0.7 });
          }
        }
      }
    }

    this.animators.push((t) => {
      for (const item of dots) {
        const u = (t * 0.65 + item.phase) % 1.0;
        item.dot.position.copy(item.curve.getPoint(u));
      }
    });

    return { pos: [3.2, 2.8, 6.0], target: [0, 0.25, 0] };
  }

  // ==========================================================================
  // 6. Wavelength Calculator — 3D Sine Wave (Standing/Traveling) + Length Scale
  // ==========================================================================
  _buildWavelength(inputs, res) {
    const span = 7.4;
    // Calibrated ruler bar + PCB microstrip below wave
    this._addMesh(new THREE.BoxGeometry(span + 0.6, 0.26, 2.0), this.mats.fr4Mask, [0, -0.55, 0]);
    this._addMesh(new THREE.BoxGeometry(span, 0.06, 0.28), this.mats.copper, [0, -0.4, 0]);

    // Tick marks along ruler
    for (let i = 0; i <= 16; i++) {
      const x = -span / 2 + (i / 16) * span;
      const major = i % 4 === 0;
      this._addMesh(
        new THREE.BoxGeometry(0.03, 0.05, major ? 0.55 : 0.28),
        major ? this.mats.gold : this.mats.solder,
        [x, -0.39, 0.65],
        [0, 0, 0],
        false
      );
    }

    // Two dynamic 3D wave ribbons: free-space lambda_0 (ghost) & substrate lambda_eff (bright)
    const segs = 120;
    const effGeo = new THREE.BufferGeometry();
    effGeo.setAttribute('position', new THREE.BufferAttribute(new Float32Array((segs + 1) * 3), 3));
    const effLine = new THREE.Line(effGeo, new THREE.LineBasicMaterial({ color: '#34d399' }));
    this.activeGroup.add(effLine);

    const airGeo = new THREE.BufferGeometry();
    airGeo.setAttribute('position', new THREE.BufferAttribute(new Float32Array((segs + 1) * 3), 3));
    const airLine = new THREE.Line(airGeo, new THREE.LineBasicMaterial({ color: '#60a5fa', transparent: true, opacity: 0.45 }));
    this.activeGroup.add(airLine);

    // 3D sphere nodes along substrate wave
    const nodeSpheres = [];
    const nodeMat = new THREE.MeshStandardMaterial({ color: '#34d399', emissive: '#10b981', emissiveIntensity: 0.8 });
    for (let i = 0; i < 19; i++) {
      nodeSpheres.push(this._addMesh(new THREE.SphereGeometry(0.065, 10, 10), nodeMat, [0, 0.5, 0], [0, 0, 0], false));
    }

    const wavesInSpan = Math.min(4.0, Math.max(0.5, res.electricalLengthWaves || 1.2));
    const vf = res.velocityFactor || 0.47;
    const isStanding = inputs.waveMode === 'Standing';

    this.animators.push((t) => {
      const omega = t * 3.8;
      for (let i = 0; i <= segs; i++) {
        const u = i / segs;
        const x = -span / 2 + u * span;
        const kEff = u * wavesInSpan * Math.PI * 2;
        const kAir = kEff * vf;
        const yEff = isStanding
          ? 0.55 + Math.sin(kEff) * Math.cos(omega) * 0.9
          : 0.55 + Math.sin(kEff - omega) * 0.9;
        const yAir = isStanding
          ? 0.55 + Math.sin(kAir) * Math.cos(omega) * 0.55
          : 0.55 + Math.sin(kAir - omega) * 0.55;
        effGeo.attributes.position.setXYZ(i, x, yEff, 0);
        airGeo.attributes.position.setXYZ(i, x, yAir, -0.45);
      }
      effGeo.attributes.position.needsUpdate = true;
      airGeo.attributes.position.needsUpdate = true;

      nodeSpheres.forEach((s, idx) => {
        const u = idx / (nodeSpheres.length - 1);
        const x = -span / 2 + u * span;
        const kEff = u * wavesInSpan * Math.PI * 2;
        const yEff = isStanding
          ? 0.55 + Math.sin(kEff) * Math.cos(omega) * 0.9
          : 0.55 + Math.sin(kEff - omega) * 0.9;
        s.position.set(x, yEff, 0);
      });
    });

    return { pos: [0.6, 3.2, 7.6], target: [0, 0.3, 0] };
  }

  // ==========================================================================
  // 7. Via Properties — Cutaway Via Barrel + Antipad + Current Flow + Stub Mode
  // ==========================================================================
  _buildViaProperties(inputs, res) {
    const rHole = Math.min(0.65, Math.max(0.22, (res.holeDiamMils || 10) * 0.035));
    const tPlate = Math.min(0.18, Math.max(0.05, (res.platingThicknessMils || 1) * 0.065));
    const rPad = Math.max(rHole + tPlate + 0.12, Math.min(1.3, (res.padDiamMils || 20) * 0.038));
    const rAntipad = Math.max(rPad + 0.2, Math.min(2.1, (res.antipadDiamMils || 40) * 0.038));
    const hVis = Math.min(3.4, Math.max(1.2, (res.viaHeightMils || 62) * 0.042));
    const arcLen = this.cutaway ? Math.PI * 1.5 : Math.PI * 2;

    // Cutaway plated copper barrel (extruded annulus arc)
    const barrelShape = new THREE.Shape();
    barrelShape.absarc(0, 0, rHole + tPlate, 0, arcLen, false);
    if (this.cutaway) {
      barrelShape.lineTo(Math.cos(arcLen) * rHole, Math.sin(arcLen) * rHole);
      barrelShape.absarc(0, 0, rHole, arcLen, 0, true);
      barrelShape.closePath();
    } else {
      const holePath = new THREE.Path();
      holePath.absarc(0, 0, rHole, 0, Math.PI * 2, true);
      barrelShape.holes.push(holePath);
    }
    const barrelGeo = new THREE.ExtrudeGeometry(barrelShape, { depth: hVis, bevelEnabled: false, curveSegments: 36 });
    barrelGeo.rotateX(-Math.PI / 2);
    barrelGeo.translate(0, -hVis / 2, 0);
    this._addMesh(barrelGeo, this.mats.copper, [0, 0, 0]);

    // Top, Bottom, and Internal annular pads (D1)
    const makeRing = (rIn, rOut, thick, mat, yPos) => {
      const sh = new THREE.Shape();
      sh.absarc(0, 0, rOut, 0, arcLen, false);
      if (this.cutaway) {
        sh.lineTo(Math.cos(arcLen) * rIn, Math.sin(arcLen) * rIn);
        sh.absarc(0, 0, rIn, arcLen, 0, true);
        sh.closePath();
      } else {
        const hp = new THREE.Path();
        hp.absarc(0, 0, rIn, 0, Math.PI * 2, true);
        sh.holes.push(hp);
      }
      const g = new THREE.ExtrudeGeometry(sh, { depth: thick, bevelEnabled: false, curveSegments: 36 });
      g.rotateX(-Math.PI / 2);
      g.translate(0, yPos, 0);
      return this._addMesh(g, mat, [0, 0, 0]);
    };

    makeRing(rHole, rPad, 0.1, this.mats.gold, hVis / 2 - 0.04);
    makeRing(rHole, rPad, 0.1, this.mats.gold, -hVis / 2 - 0.06);
    makeRing(rHole, rPad, 0.08, this.mats.copper, 0);

    // Internal Copper Reference Plane with Antipad Opening (D2)
    makeRing(rAntipad, 2.85, 0.09, this.mats.copperDark, -0.04);

    // Cutaway FR-4 dielectric layers surrounding via
    const subMat = new THREE.MeshPhysicalMaterial({
      map: this.fr4Tex,
      color: '#227a46',
      roughness: 0.4,
      transparent: true,
      opacity: this.cutaway ? 0.45 : 0.72,
    });
    makeRing(rHole + tPlate + 0.02, 2.8, hVis * 0.42, subMat, 0.07);
    makeRing(rHole + tPlate + 0.02, 2.8, hVis * 0.42, subMat, -hVis / 2 + 0.06);

    // Antipad warning/info ring
    const ringMat = new THREE.MeshBasicMaterial({
      color: this._statusColor(res.status),
      transparent: true,
      opacity: 0.75,
    });
    this._addMesh(new THREE.TorusGeometry(rAntipad, 0.025, 10, 48), ringMat, [0, 0.05, 0], [Math.PI / 2, 0, 0], false);

    // Stub highlight if Via Stub Length mode active
    let stubHalo = null;
    if (res.propertyMode === 'Via Stub Length' && res.stubLengthMils > 1) {
      const stubH = hVis * Math.min(0.85, res.stubLengthMils / Math.max(res.viaHeightMils, 1));
      stubHalo = this._addMesh(
        new THREE.CylinderGeometry(rHole + tPlate + 0.14, rHole + tPlate + 0.14, stubH, 24, 1, true),
        res.stubResonanceGHz < 12 ? this.mats.critGlow : this.mats.warnGlow,
        [0, -hVis / 2 + stubH / 2, 0],
        [0, 0, 0],
        false
      );
    }

    // Animated current flow particles traveling down via barrel wall
    const flowDots = [];
    const pMat = new THREE.MeshBasicMaterial({ color: '#38bdf8' });
    for (let i = 0; i < 18; i++) {
      const ang = (i / 18) * arcLen;
      const dot = this._addMesh(new THREE.SphereGeometry(0.055, 8, 8), pMat, [0, 0, 0], [0, 0, 0], false);
      flowDots.push({ dot, ang, phase: (i % 6) / 6 });
    }

    this.animators.push((t) => {
      const speed = 0.45 + Math.min(1.2, (res.viaCurrentAmps || 1.9) * 0.2);
      for (const f of flowDots) {
        const u = (t * speed + f.phase) % 1.0;
        const r = rHole + tPlate * 0.5;
        f.dot.position.set(Math.cos(f.ang) * r, hVis / 2 - u * hVis, -Math.sin(f.ang) * r);
      }
      if (stubHalo) {
        stubHalo.material.opacity = 0.25 + 0.25 * Math.abs(Math.sin(t * 5.0));
      }
    });

    return { pos: [4.6, 3.3, 4.8], target: [0, 0.0, 0] };
  }

  // ==========================================================================
  // 8. Padstack Calculator — 3D Pad, Solder Mask Opening & Thermal Relief Spokes
  // ==========================================================================
  _buildPadstack(inputs, res) {
    const scale = 0.032;
    const rDrill = Math.max(0.25, Math.min(1.1, (res.drillSizeMils || 36) * scale * 0.5));
    const rPad = Math.max(rDrill + 0.22, Math.min(1.8, (res.padDiamMils || 60) * scale * 0.5));
    const rMask = Math.max(rPad + 0.05, Math.min(2.0, (res.solderMaskOpeningMils || 66) * scale * 0.5));
    const rThermOd = Math.max(rPad + 0.25, Math.min(2.4, (res.thermalOdMils || 84) * scale * 0.5));
    const boardH = Math.min(2.2, Math.max(0.8, (res.boardThicknessMils || 62) * 0.025));

    const makeAnnulus = (rIn, rOut, depth, mat, y) => {
      const sh = new THREE.Shape();
      sh.absarc(0, 0, rOut, 0, Math.PI * 2, false);
      const hp = new THREE.Path();
      hp.absarc(0, 0, rIn, 0, Math.PI * 2, true);
      sh.holes.push(hp);
      const g = new THREE.ExtrudeGeometry(sh, { depth, bevelEnabled: false, curveSegments: 40 });
      g.rotateX(-Math.PI / 2);
      g.translate(0, y, 0);
      return this._addMesh(g, mat, [0, 0, 0]);
    };

    // FR-4 board body with drilled hole
    const fr4Sub = new THREE.MeshPhysicalMaterial({
      map: this.fr4Tex,
      color: '#207240',
      roughness: 0.4,
      transparent: true,
      opacity: this.cutaway ? 0.52 : 0.92,
    });
    makeAnnulus(rDrill, 3.1, boardH, fr4Sub, -boardH / 2);

    // PTH Copper Barrel + Top/Bottom Pads
    if (res.holeType !== 'NPTH') {
      makeAnnulus(rDrill * 0.86, rDrill, boardH + 0.06, this.mats.copper, -boardH / 2 - 0.03);
    }
    makeAnnulus(rDrill * 0.86, rPad, 0.08, this.mats.gold, boardH / 2);
    makeAnnulus(rDrill * 0.86, rPad, 0.08, this.mats.gold, -boardH / 2 - 0.08);

    // Solder Mask layer with opening ring
    const maskMat = new THREE.MeshPhysicalMaterial({
      color: '#16803c',
      roughness: 0.25,
      clearcoat: 0.6,
      transparent: true,
      opacity: 0.72,
    });
    makeAnnulus(rMask, 3.12, 0.05, maskMat, boardH / 2 + 0.06);

    // Internal Copper Plane + Thermal Relief Spokes!
    makeAnnulus(rThermOd, 3.08, 0.07, this.mats.copperDark, -0.03);
    makeAnnulus(rDrill * 0.88, rPad, 0.07, this.mats.copper, -0.03);
    const spokes = res.thermalSpokes || 0;
    const spokeW = Math.min(0.45, Math.max(0.1, (res.spokeWidthMils || 10) * scale));
    const spokeLen = rThermOd - rPad + 0.14;
    for (let i = 0; i < spokes; i++) {
      const ang = (i / spokes) * Math.PI * 2 + Math.PI / 4;
      const midR = (rPad + rThermOd) / 2;
      this._addMesh(
        new THREE.BoxGeometry(spokeLen, 0.08, spokeW),
        this.mats.copper,
        [Math.cos(ang) * midR, 0.005, Math.sin(ang) * midR],
        [0, -ang, 0]
      );
    }

    // Floating status halo around annular ring
    const ring = this._addMesh(
      new THREE.TorusGeometry(rPad + 0.04, 0.025, 8, 40),
      new THREE.MeshBasicMaterial({ color: this._statusColor(res.status), transparent: true, opacity: 0.75 }),
      [0, boardH / 2 + 0.14, 0],
      [Math.PI / 2, 0, 0],
      false
    );

    this.animators.push((t) => {
      ring.material.opacity = 0.45 + 0.4 * Math.sin(t * 3.2);
    });

    return { pos: [4.2, 4.4, 4.6], target: [0, 0.1, 0] };
  }

  // ==========================================================================
  // 9. Mechanical Information — Exploded Multilayer PCB Stackup View
  // ==========================================================================
  _buildMechanical(inputs, res) {
    const layers = res.stackupLayers || [];
    const aspect = Math.min(1.8, Math.max(0.55, (res.boardLenIn || 4) / Math.max(res.boardWidIn || 3, 0.5)));
    const bx = 4.6;
    const bz = bx / aspect;
    const explode = Number(inputs.explodeFactor ?? 0.65);

    const layerMeshes = [];
    const n = layers.length;
    layers.forEach((layer, idx) => {
      const thickVis = Math.min(0.28, Math.max(0.04, layer.thicknessMils * 0.007));
      let mat = this.mats.fr4Core;
      if (layer.type === 'mask') mat = this.mats.fr4Mask;
      else if (layer.type === 'copper') mat = this.mats.copper;
      else if (layer.type === 'plane') mat = this.mats.copperDark;
      else if (layer.type === 'prepreg') mat = this.mats.prepreg;

      const mesh = this._addMesh(new THREE.BoxGeometry(bx, thickVis, bz), mat, [0, 0, 0]);
      layerMeshes.push({ mesh, idx, thickVis });
    });

    // Vertical through-hole drill aspect-ratio indicator rod
    const drillR = Math.min(0.25, Math.max(0.06, (res.minDrillMils || 8) * 0.012));
    const rod = this._addMesh(
      new THREE.CylinderGeometry(drillR, drillR, 4.2, 16),
      res.status === 'critical' ? this.mats.critGlow : this.mats.gold,
      [bx * 0.36, 0, bz * 0.32]
    );

    this.animators.push((t) => {
      const breath = explode * (0.36 + 0.06 * Math.sin(t * 1.8));
      const totalSpan = (n - 1) * breath;
      for (const item of layerMeshes) {
        const y = totalSpan / 2 - item.idx * breath;
        item.mesh.position.y = y;
      }
      rod.scale.y = Math.max(0.35, (totalSpan + 0.7) / 4.2);
    });

    return { pos: [5.4, 3.8, 5.8], target: [0, 0.1, 0] };
  }

  // ==========================================================================
  // 10. Min Conductor Spacing — HV Busbars + Clearance Gauge + Breakdown Arcs
  // ==========================================================================
  _buildMinSpacing(inputs, res) {
    const gapVis = Math.min(2.8, Math.max(0.32, (res.actualSpacingMils || 20) * 0.045));
    const reqGapVis = Math.min(2.8, Math.max(0.32, (res.minMils || 16) * 0.045));
    const barW = 1.25;
    const len = 5.4;

    // FR-4 board
    this._addMesh(new THREE.BoxGeometry(6.8, 0.45, len + 0.6), this.mats.fr4Mask, [0, -0.25, 0]);

    // Two HV Copper Busbars (+HV and GND)
    const xOff = gapVis / 2 + barW / 2;
    this._addMesh(new THREE.BoxGeometry(barW, 0.28, len), this.mats.copper, [-xOff, 0.14, 0]);
    this._addMesh(new THREE.BoxGeometry(barW, 0.28, len), this.mats.copperDark, [xOff, 0.14, 0]);

    // Optional Solder Mask or Conformal Coat translucent layer
    if (res.category === 'A5' || res.category === 'A7') {
      this._addMesh(new THREE.BoxGeometry(6.7, 0.42, len + 0.4), this.mats.conformalCoat, [0, 0.2, 0], [0, 0, 0], false);
    }

    // 3D Caliper Clearance Indicator Bar across gap
    const gaugeMat = new THREE.MeshBasicMaterial({ color: this._statusColor(res.status) });
    this._addMesh(new THREE.BoxGeometry(gapVis, 0.05, 0.08), gaugeMat, [0, 0.55, 1.8], [0, 0, 0], false);
    this._addMesh(new THREE.BoxGeometry(0.05, 0.45, 0.08), gaugeMat, [-gapVis / 2, 0.45, 1.8], [0, 0, 0], false);
    this._addMesh(new THREE.BoxGeometry(0.05, 0.45, 0.08), gaugeMat, [gapVis / 2, 0.45, 1.8], [0, 0, 0], false);

    // Required minimum clearance threshold bar (gold)
    this._addMesh(
      new THREE.BoxGeometry(reqGapVis, 0.04, 0.08),
      this.mats.gold,
      [0, 0.85, 1.8],
      [0, 0, 0],
      false
    );

    // Dynamic Electric Arc / Corona Sparks when spacing is tight or violated
    const arcLines = [];
    const arcCount = res.status === 'critical' ? 5 : res.status === 'warn' ? 2 : 1;
    const arcColor = res.status === 'critical' ? '#ff3b30' : res.status === 'warn' ? '#fbbf24' : '#38bdf8';
    for (let a = 0; a < arcCount; a++) {
      const geo = new THREE.BufferGeometry();
      geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(12 * 3), 3));
      const line = new THREE.Line(geo, new THREE.LineBasicMaterial({ color: arcColor, transparent: true, opacity: 0.9 }));
      this.activeGroup.add(line);
      arcLines.push({ geo, z: -1.6 + a * (3.2 / Math.max(arcCount, 1)) });
    }

    this.animators.push((t) => {
      const jitter = res.status === 'critical' ? 0.24 : res.status === 'warn' ? 0.1 : 0.03;
      for (const arc of arcLines) {
        for (let i = 0; i < 12; i++) {
          const u = i / 11;
          const x = -gapVis / 2 + u * gapVis;
          const env = Math.sin(u * Math.PI);
          const y = 0.22 + env * (0.2 + Math.sin(t * 28 + i * 2.3 + arc.z) * jitter);
          const z = arc.z + env * Math.cos(t * 22 + i * 3.1) * jitter;
          arc.geo.attributes.position.setXYZ(i, x, y, z);
        }
        arc.geo.attributes.position.needsUpdate = true;
      }
    });

    return { pos: [3.6, 3.6, 5.8], target: [0, 0.25, 0] };
  }

  // ==========================================================================
  // 11. PDN Calculator — PWR/GND Parallel Planes + MLCC Matrix + Impedance Ripple
  // ==========================================================================
  _buildPdn(inputs, res) {
    const side = Math.min(5.8, Math.max(3.2, Math.sqrt(res.planeAreaSqIn || 5) * 1.9));
    const sep = Math.min(0.65, Math.max(0.12, (res.planeDistanceMils || 2) * 0.065));

    // Bottom GND plane + thin high-C dielectric core + Top PWR plane
    this._addMesh(new THREE.BoxGeometry(side, 0.12, side), this.mats.copperDark, [0, -sep / 2 - 0.06, 0]);
    const dielMat = new THREE.MeshPhysicalMaterial({
      color: '#2e9e68',
      roughness: 0.3,
      transparent: true,
      opacity: 0.55,
    });
    this._addMesh(new THREE.BoxGeometry(side - 0.04, sep, side - 0.04), dielMat, [0, 0, 0]);
    this._addMesh(new THREE.BoxGeometry(side, 0.12, side), this.mats.copper, [0, sep / 2 + 0.06, 0]);

    const topY = sep / 2 + 0.12;

    // Matrix of SMD MLCC Decoupling Capacitors
    const mlccN = Math.min(24, Math.max(4, res.mlccCapCount || 12));
    const cols = Math.ceil(Math.sqrt(mlccN));
    const rows = Math.ceil(mlccN / cols);
    const stepX = (side * 0.62) / Math.max(cols - 1, 1);
    const stepZ = (side * 0.58) / Math.max(rows - 1, 1);
    let placed = 0;
    for (let r = 0; r < rows && placed < mlccN; r++) {
      for (let c = 0; c < cols && placed < mlccN; c++) {
        const x = -side * 0.31 + c * stepX;
        const z = -side * 0.24 + r * stepZ;
        this._addMesh(new THREE.BoxGeometry(0.32, 0.18, 0.18), this.mats.ceramic, [x, topY + 0.09, z]);
        this._addMesh(new THREE.BoxGeometry(0.08, 0.19, 0.19), this.mats.solder, [x - 0.15, topY + 0.09, z]);
        this._addMesh(new THREE.BoxGeometry(0.08, 0.19, 0.19), this.mats.solder, [x + 0.15, topY + 0.09, z]);
        placed++;
      }
    }

    // Bulk Aluminum Electrolytic Capacitors along rear edge
    const bulkN = Math.min(6, Math.max(1, res.bulkCapCount || 4));
    for (let i = 0; i < bulkN; i++) {
      const x = -side * 0.35 + (i / Math.max(bulkN - 1, 1)) * side * 0.7;
      const z = -side * 0.4 + 0.1;
      this._addMesh(new THREE.CylinderGeometry(0.24, 0.24, 0.65, 20), this.mats.aluminum, [x, topY + 0.33, z]);
      this._addMesh(new THREE.BoxGeometry(0.52, 0.08, 0.52), this.mats.icEpoxy, [x, topY + 0.04, z]);
    }

    // Animated Voltage-Ripple / Cavity Mode Standing Wave Mesh floating above PWR plane
    const rippleGeo = new THREE.PlaneGeometry(side * 0.92, side * 0.92, 22, 22);
    rippleGeo.rotateX(-Math.PI / 2);
    const rippleMat = new THREE.MeshBasicMaterial({
      color: this._statusColor(res.status),
      wireframe: true,
      transparent: true,
      opacity: 0.42,
    });
    const rippleMesh = this._addMesh(rippleGeo, rippleMat, [0, topY + 0.95, 0], [0, 0, 0], false);

    const amp = res.status === 'critical' ? 0.35 : res.status === 'warn' ? 0.2 : 0.1;
    this.animators.push((t) => {
      const pos = rippleGeo.attributes.position;
      for (let i = 0; i < pos.count; i++) {
        const x = pos.getX(i);
        const z = pos.getZ(i);
        const y = Math.sin(x * 1.4 + t * 3.0) * Math.cos(z * 1.4 - t * 2.2) * amp;
        pos.setY(i, y);
      }
      pos.needsUpdate = true;
      rippleMesh.material.opacity = 0.28 + 0.2 * Math.abs(Math.sin(t * 2.5));
    });

    return { pos: [5.4, 4.4, 5.6], target: [0, 0.3, 0] };
  }

  // ==========================================================================
  // 12. Fusing Current — Trapezoid Trace + Custom GLSL Heat Shader + Melt Gap
  // ==========================================================================
  _buildFusingCurrent(inputs, res) {
    const wBot = Math.min(2.0, Math.max(0.55, (res.widthMils || 10) * 0.095));
    const tVis = Math.min(0.45, Math.max(0.14, (res.totalCopperMils || 2.1) * 0.11));
    const etch = Math.max(1, res.etchFactor || 2);
    const wTop = Math.max(wBot * 0.35, wBot - (2 * tVis) / etch);
    const stress = res.stressRatio ?? 0.6;
    const isFused = stress >= 1.0;

    // FR-4 board (with scorched center patch when fused)
    this._addMesh(new THREE.BoxGeometry(7.6, 0.45, 3.2), this.mats.fr4Mask, [0, -0.24, 0]);
    if (isFused) {
      this._addMesh(
        new THREE.CylinderGeometry(0.95, 1.05, 0.03, 24),
        new THREE.MeshStandardMaterial({ color: '#141110', roughness: 0.95 }),
        [0, 0.0, 0]
      );
    }

    const shaderMat = createFusingShaderMaterial(stress);

    if (isFused) {
      // Split trace with molten rupture gap in the middle
      const leftGeo = createTrapezoidExtrude(wBot, wTop, tVis, 3.0);
      leftGeo.translate(-1.85, 0, 0);
      this._addMesh(leftGeo, shaderMat, [0, 0, 0]);

      const rightGeo = createTrapezoidExtrude(wBot, wTop, tVis, 3.0);
      rightGeo.translate(1.85, 0, 0);
      this._addMesh(rightGeo, shaderMat, [0, 0, 0]);
    } else {
      const fullGeo = createTrapezoidExtrude(wBot, wTop, tVis, 6.7);
      this._addMesh(fullGeo, shaderMat, [0, 0, 0]);
    }

    // End terminal pads
    this._addMesh(new THREE.BoxGeometry(0.55, 0.18, 1.1), this.mats.gold, [-3.4, 0.08, 0]);
    this._addMesh(new THREE.BoxGeometry(0.55, 0.18, 1.1), this.mats.gold, [3.4, 0.08, 0]);

    // Rising embers / sparks when hot (stress > 0.7)
    const sparks = [];
    if (stress > 0.65) {
      const spMat = new THREE.MeshBasicMaterial({ color: isFused ? '#fff3b0' : '#fb923c' });
      for (let i = 0; i < 20; i++) {
        const sp = this._addMesh(new THREE.SphereGeometry(0.055, 8, 8), spMat, [0, 0.2, 0], [0, 0, 0], false);
        sparks.push({
          mesh: sp,
          seed: i * 1.37,
          vx: ((i % 7) - 3) * 0.22,
          vz: (((i * 3) % 7) - 3) * 0.2,
        });
      }
    }

    this.animators.push((t) => {
      shaderMat.uniforms.uTime.value = t;
      for (const s of sparks) {
        const u = (t * (isFused ? 1.35 : 0.7) + s.seed) % 1.0;
        s.mesh.position.set(s.vx * u * 1.8, 0.15 + u * 2.2, s.vz * u * 1.5);
        const sc = Math.max(0.01, 1.0 - u);
        s.mesh.scale.setScalar(sc);
      }
    });

    return { pos: [4.2, 3.2, 5.4], target: [0, 0.35, 0] };
  }

  // ==========================================================================
  // 13. Thermal Management — Heatmap PCB + QFN + Via Array + Convection Plumes
  // ==========================================================================
  _buildThermal(inputs, res) {
    const heatNorm = Math.min(1.0, Math.max(0.15, (res.junctionTempC - 22) / 110));
    const heatTex = createHeatmapTexture(heatNorm);
    const boardTopMat = new THREE.MeshStandardMaterial({
      map: heatTex,
      roughness: 0.42,
      metalness: 0.12,
    });

    const side = Math.min(6.0, Math.max(3.6, Math.sqrt(res.boardAreaSqIn || 9) * 1.65));
    // PCB board with heatmap surface
    this._addMesh(new THREE.BoxGeometry(side, 0.36, side), this.mats.fr4Core, [0, -0.2, 0]);
    this._addMesh(new THREE.PlaneGeometry(side, side), boardTopMat, [0, -0.01, 0], [-Math.PI / 2, 0, 0]);

    // Thermal Via Array underneath IC
    const vCount = Math.min(25, Math.max(0, res.viaCount || 0));
    if (vCount > 0) {
      const gridN = Math.ceil(Math.sqrt(vCount));
      const step = 0.9 / Math.max(gridN - 1, 1);
      let idx = 0;
      for (let r = 0; r < gridN && idx < vCount; r++) {
        for (let c = 0; c < gridN && idx < vCount; c++) {
          const x = gridN === 1 ? 0 : -0.45 + c * step;
          const z = gridN === 1 ? 0 : -0.45 + r * step;
          this._addMesh(new THREE.CylinderGeometry(0.045, 0.045, 0.44, 10), this.mats.copper, [x, -0.2, z]);
          idx++;
        }
      }
    }

    // QFN / Power IC Package
    const icSide = Math.min(1.8, Math.max(0.7, Math.sqrt(res.sourceAreaMm2 || 36) * 0.18));
    this._addMesh(new THREE.BoxGeometry(icSide, 0.28, icSide), this.mats.icEpoxy, [0, 0.14, 0]);
    // Glowing hot die indicator on IC top
    this._addMesh(
      new THREE.BoxGeometry(icSide * 0.5, 0.02, icSide * 0.5),
      new THREE.MeshBasicMaterial({ color: this._statusColor(res.status) }),
      [0, 0.29, 0],
      [0, 0, 0],
      false
    );

    // Optional Finned Aluminum Heatsink when Cooling Mode = Heatsink
    if (res.coolingMode === 'Heatsink') {
      this._addMesh(new THREE.BoxGeometry(icSide * 1.4, 0.14, icSide * 1.4), this.mats.aluminum, [0, 0.35, 0]);
      for (let f = -3; f <= 3; f++) {
        this._addMesh(
          new THREE.BoxGeometry(icSide * 1.38, 0.72, 0.07),
          this.mats.aluminum,
          [0, 0.75, f * (icSide * 0.19)]
        );
      }
    }

    // Animated rising thermal convection plumes (angled in Forced Air mode)
    const plumes = [];
    const forced = res.coolingMode === 'Forced Air';
    for (let i = 0; i < 28; i++) {
      const col = heatNorm > 0.75 ? '#ff5533' : heatNorm > 0.45 ? '#fb923c' : '#38bdf8';
      const p = this._addMesh(
        new THREE.SphereGeometry(0.065, 8, 8),
        new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: 0.75 }),
        [0, 0.4, 0],
        [0, 0, 0],
        false
      );
      plumes.push({
        mesh: p,
        phase: i / 28,
        ox: ((i * 7) % 11 - 5) * 0.16,
        oz: ((i * 13) % 11 - 5) * 0.16,
      });
    }

    this.animators.push((t) => {
      const spd = forced ? 0.8 + Math.min(1.2, (res.airflowMs || 2) * 0.25) : 0.45;
      for (const pl of plumes) {
        const u = (t * spd + pl.phase) % 1.0;
        const x = forced ? -2.2 + u * 4.8 + pl.ox * 0.5 : pl.ox + Math.sin(t * 2 + pl.phase * 10) * 0.18 * u;
        const y = (res.coolingMode === 'Heatsink' ? 1.1 : 0.35) + u * (forced ? 1.1 : 2.3);
        const z = pl.oz + Math.cos(t * 1.8 + pl.phase * 8) * 0.14 * u;
        pl.mesh.position.set(x, y, z);
        pl.mesh.material.opacity = Math.sin(u * Math.PI) * 0.8;
      }
    });

    return { pos: [5.0, 4.4, 5.2], target: [0, 0.45, 0] };
  }

  // ==========================================================================
  // 14. Embedded Resistors — Realistic 4-Layer IPC-2316 Buried CAD Assembly
  //     Differentiates Additive PTF (paste over Cu) vs Subtractive NiP/NiCr
  //     (Cu etched window over continuous resistive foil) vs Coaxial Annular
  // ==========================================================================
  _buildEmbeddedResistors(inputs, res, globalOpts) {
    const isMetric = globalOpts?.units === 'Metric';
    const fmtLen = (mils) =>
      isMetric ? `${(mils * 0.0254).toFixed(2)} mm` : `${Number(mils).toFixed(1)} mils`;

    const isAnnular = res.processType === 'Embedded Annular Resistor';
    const isSubtractive = res.processType === 'Subtractive copper nickel';

    // Board proportions adapt cleanly to resistor dimensions
    const lVis = isAnnular ? 3.2 : Math.min(3.9, Math.max(1.15, (res.lengthMils || 100) * 0.028));
    const wVis = isAnnular ? 3.2 : Math.min(2.35, Math.max(0.58, (res.widthMils || 50) * 0.03));
    const padLen = 0.66;
    const overlap = Math.min(0.32, lVis * 0.24);
    const viaOffsetX = isAnnular ? 0 : lVis / 2 + padLen + 0.52;

    const boardL = isAnnular ? 7.0 : Math.max(6.8, viaOffsetX * 2 + 1.85);
    const boardW = isAnnular ? 5.6 : Math.max(4.6, wVis + 2.4);

    const coreH = 0.46;
    const gndH = 0.065;
    const botMaskH = 0.035;
    const prepregH = 0.36;
    const topMaskH = 0.032;

    // ------------------------------------------------------------------------
    // 1. Lower Multilayer PCB Base (Bottom Mask -> L4 GND Plane -> FR-4 Core)
    // ------------------------------------------------------------------------
    this._addMesh(
      new THREE.BoxGeometry(boardL, botMaskH, boardW),
      this.mats.fr4Mask,
      [0, -coreH - gndH - botMaskH / 2, 0]
    );
    this._addMesh(
      new THREE.BoxGeometry(boardL + 0.01, gndH, boardW + 0.01),
      this.mats.copperDark,
      [0, -coreH - gndH / 2, 0]
    );
    this._addMesh(
      new THREE.BoxGeometry(boardL, coreH, boardW),
      this.mats.fr4Core,
      [0, -coreH / 2, 0]
    );

    // Subtle helper to add crisp CAD lines & hairline dimensions
    const addLineSegs = (pts, colorHex = '#9aa5b4', opacity = 0.72) => {
      const geo = new THREE.BufferGeometry().setFromPoints(pts);
      const mat = new THREE.LineBasicMaterial({ color: colorHex, transparent: true, opacity });
      const ls = new THREE.LineSegments(geo, mat);
      this.activeGroup.add(ls);
      return ls;
    };

    const addCadDim = (p1Arr, p2Arr, label, labelOffset = [0, 0.16, 0]) => {
      const p1 = new THREE.Vector3(...p1Arr);
      const p2 = new THREE.Vector3(...p2Arr);
      const dir = p2.clone().sub(p1);
      if (dir.lengthSq() < 1e-5) return;
      dir.normalize();
      const perp = new THREE.Vector3().crossVectors(dir, new THREE.Vector3(0, 1, 0)).normalize().multiplyScalar(0.11);
      const tick = dir.clone().multiplyScalar(0.06).add(perp.clone().multiplyScalar(0.6));
      addLineSegs(
        [
          p1, p2,
          p1.clone().sub(perp), p1.clone().add(perp),
          p2.clone().sub(perp), p2.clone().add(perp),
          p1.clone().sub(tick), p1.clone().add(tick),
          p2.clone().sub(tick), p2.clone().add(tick),
        ],
        '#94a3b8',
        0.78
      );
      const sp = createCadDimensionLabel(label);
      const mid = p1.clone().add(p2).multiplyScalar(0.5);
      sp.position.set(mid.x + labelOffset[0], mid.y + labelOffset[1], mid.z + labelOffset[2]);
      this.activeGroup.add(sp);
    };

    const addBlindMicrovia = (vx, vz, baseY, topY, traceDirX) => {
      // Laser-drilled tapered microvia barrel connecting Top Layer 1 ENIG pad to Buried Layer 2 Cu
      const h = topY - baseY;
      this._addMesh(
        new THREE.CylinderGeometry(0.135, 0.088, h, 20),
        this.mats.copper,
        [vx, baseY + h / 2, vz]
      );
      // Inner drilled cavity accent on top ENIG land
      this._addMesh(
        new THREE.CylinderGeometry(0.26, 0.26, 0.042, 24),
        this.mats.gold,
        [vx, topY + 0.021, vz]
      );
      this._addMesh(
        new THREE.CylinderGeometry(0.095, 0.095, 0.048, 16),
        this.mats.icEpoxy,
        [vx, topY + 0.022, vz]
      );
      // Short Layer 1 50-ohm exit trace to board edge
      const exitLen = Math.max(0.45, boardL / 2 - Math.abs(vx) - 0.14);
      if (exitLen > 0.15 && traceDirX !== 0) {
        this._addMesh(
          new THREE.BoxGeometry(exitLen, 0.036, 0.2),
          this.mats.copper,
          [vx + traceDirX * (exitLen / 2 + 0.12), topY + 0.018, vz]
        );
      }
      // Capture pad on Buried Layer 2
      this._addMesh(
        new THREE.CylinderGeometry(0.22, 0.22, 0.068, 22),
        this.mats.copper,
        [vx, baseY + 0.034, vz]
      );
    };

    // ------------------------------------------------------------------------
    // 2. Embedded Layer 2 Geometry — Distinct Physical Construction per Process
    // ------------------------------------------------------------------------
    const heatNorm = Math.min(1.0, Math.max(0.22, (res.maxPowerW || 0.075) * 4.0 + (res.status === 'warn' ? 0.35 : 0)));
    let fieldShader = null;
    const topL1Y = prepregH + topMaskH;

    if (isAnnular) {
      const rOut = Math.min(1.62, Math.max(0.75, (res.outerDiamMils || 100) * 0.0145));
      const rIn = Math.max(0.26, Math.min(rOut - 0.32, (res.innerDiamMils || 40) * 0.0145));
      const mkRingGeo = (ri, ro, h, segs = 48) => {
        const sh = new THREE.Shape();
        sh.absarc(0, 0, ro, 0, Math.PI * 2, false);
        const hp = new THREE.Path();
        hp.absarc(0, 0, ri, 0, Math.PI * 2, true);
        sh.holes.push(hp);
        const g = new THREE.ExtrudeGeometry(sh, { depth: h, bevelEnabled: false, curveSegments: segs });
        g.rotateX(-Math.PI / 2);
        return g;
      };

      // Center Cu capture disc + Inner Overlap + Resistive Annular Ring + Outer Overlap + Outer Cu Ring
      const cuH = 0.062;
      const filmH = 0.048;
      this._addMesh(new THREE.CylinderGeometry(rIn + 0.06, rIn + 0.06, cuH, 32), this.mats.copper, [0, cuH / 2, 0]);
      this._addMesh(mkRingGeo(rOut - 0.06, rOut + 0.36, cuH), this.mats.copper, [0, 0, 0]);

      // Resistive film body between rIn and rOut
      this._addMesh(mkRingGeo(rIn, rOut, filmH), this.mats.ptfResistor, [0, 0.002, 0]);
      // Stepped PTF termination overlap rings rising over inner & outer Cu pads
      this._addMesh(mkRingGeo(Math.max(0.14, rIn - 0.08), rIn + 0.07, 0.038), this.mats.ptfOverlap, [0, cuH, 0]);
      this._addMesh(mkRingGeo(rOut - 0.07, rOut + 0.09, 0.038), this.mats.ptfOverlap, [0, cuH, 0]);

      // Outer Cu runner trace extending right to external blind microvia on the laminated ledge
      const annularSideW = 1.15;
      const outerViaX = boardL / 2 - annularSideW * 0.55;
      const runnerLen = Math.max(0.3, outerViaX - (rOut + 0.22));
      this._addMesh(
        new THREE.BoxGeometry(runnerLen, cuH, 0.24),
        this.mats.copper,
        [rOut + 0.22 + runnerLen / 2, cuH / 2, 0]
      );

      // Center Plated Through-Via passing DOWN through the FR-4 core (zero floating geometry!)
      const viaBarrelH = this.cutaway ? coreH + gndH + cuH + 0.04 : coreH + gndH + topL1Y + 0.04;
      const viaCenterY = this.cutaway ? (-coreH - gndH + cuH) / 2 : (-coreH - gndH + topL1Y) / 2;
      this._addMesh(
        new THREE.CylinderGeometry(0.145, 0.145, viaBarrelH, 24),
        this.mats.copper,
        [0, viaCenterY, 0]
      );
      // Drill bore dark center + ENIG annular ring at exposed top of center via
      const topViaY = this.cutaway ? cuH : topL1Y;
      this._addMesh(
        new THREE.CylinderGeometry(0.24, 0.24, 0.036, 24),
        this.mats.gold,
        [0, topViaY + 0.018, 0]
      );
      this._addMesh(
        new THREE.CylinderGeometry(0.095, 0.095, viaBarrelH + 0.045, 18),
        this.mats.icEpoxy,
        [0, viaCenterY, 0]
      );

      // Subtle concentric equipotential guide rings on the resistive annulus
      const guidePts = [];
      for (const frac of [0.33, 0.66]) {
        const rg = rIn + (rOut - rIn) * frac;
        const segs = 36;
        for (let k = 0; k < segs; k++) {
          const a0 = (k / segs) * Math.PI * 2;
          const a1 = ((k + 1) / segs) * Math.PI * 2;
          guidePts.push(
            new THREE.Vector3(Math.cos(a0) * rg, filmH + 0.008, Math.sin(a0) * rg),
            new THREE.Vector3(Math.cos(a1) * rg, filmH + 0.008, Math.sin(a1) * rg)
          );
        }
      }
      addLineSegs(guidePts, '#cbd5e1', 0.34);

      // Radial Current Density Field J(r) ~ 1/r Shader Overlay
      if (this.showFields) {
        fieldShader = createEmbeddedResistorFieldMaterial({
          isAnnular: true,
          isSubtractive: false,
          heatLevel: heatNorm,
          rInNorm: rIn,
          rOutNorm: rOut,
        });
        const ringField = new THREE.RingGeometry(rIn + 0.01, rOut - 0.01, 48, 1);
        ringField.rotateX(-Math.PI / 2);
        this._addMesh(ringField, fieldShader, [0, filmH + 0.01, 0], [0, 0, 0], false, false);
      }

      // Outer blind microvia seated solidly on right laminated ledge
      addBlindMicrovia(outerViaX, 0, 0, topL1Y, 1);

      // Hairline CAD diameter callouts
      addCadDim([-rOut, 0.08, rOut + 0.42], [rOut, 0.08, rOut + 0.42], `D_out = ${fmtLen(res.outerDiamMils)}`, [0, 0.16, 0.08]);
      addCadDim([-rIn, 0.18, -rOut - 0.24], [rIn, 0.18, -rOut - 0.24], `D_in = ${fmtLen(res.innerDiamMils)}`, [0, 0.16, -0.06]);
    } else if (isSubtractive) {
      // ======================================================================
      // SUBTRACTIVE COPPER-NICKEL (OhmegaPly NiP / Ticer NiCr):
      // Continuous thin NiP resistive foil ON BOTTOM; thick Cu foil ON TOP
      // with chemically etched window exposing exact length L!
      // ======================================================================
      const filmH = 0.03;
      const cuH = 0.072;
      const padW = wVis + 0.28;
      const totalFoilL = lVis + padLen * 2;

      // 1. Continuous buried NiP/NiCr resistive foil directly on FR-4 Core (extends UNDER copper!)
      this._addMesh(
        new THREE.BoxGeometry(totalFoilL, filmH, wVis),
        this.mats.nicrResistor,
        [0, filmH / 2, 0]
      );

      // 2. Chemically etched Copper electrodes ON TOP of NiP foil with realistic trapezoidal etch bevels
      const mkEtchedElectrode = (sign) => {
        const bevel = 0.065;
        const innerX = sign * (lVis / 2);
        const outerX = sign * (lVis / 2 + padLen);
        const shape = new THREE.Shape();
        if (sign < 0) {
          shape.moveTo(outerX, 0);
          shape.lineTo(innerX, 0);
          shape.lineTo(innerX - bevel, cuH);
          shape.lineTo(outerX, cuH);
        } else {
          shape.moveTo(innerX, 0);
          shape.lineTo(outerX, 0);
          shape.lineTo(outerX, cuH);
          shape.lineTo(innerX + bevel, cuH);
        }
        shape.closePath();
        const geo = new THREE.ExtrudeGeometry(shape, { depth: padW, bevelEnabled: false });
        geo.translate(0, filmH, -padW / 2);
        geo.computeVertexNormals();
        this._addMesh(geo, this.mats.copper, [0, 0, 0]);

        // Inner buried copper trace connecting electrode to blind microvia
        const traceLen = Math.max(0.2, viaOffsetX - (lVis / 2 + padLen));
        this._addMesh(
          new THREE.BoxGeometry(traceLen + 0.1, cuH, 0.24),
          this.mats.copper,
          [sign * (lVis / 2 + padLen + traceLen / 2), filmH + cuH / 2, 0]
        );
      };
      mkEtchedElectrode(-1);
      mkEtchedElectrode(1);

      // Subtle square-count dividers (N_sq = L / W) etched on the exposed NiP window
      const sqCount = Math.max(0.25, res.squares || 1);
      const sqPts = [];
      if (sqCount >= 1.25 && sqCount <= 14) {
        const stepX = lVis / sqCount;
        for (let k = 1; k < sqCount - 0.05; k++) {
          const x = -lVis / 2 + k * stepX;
          sqPts.push(
            new THREE.Vector3(x, filmH + 0.006, -wVis / 2),
            new THREE.Vector3(x, filmH + 0.006, wVis / 2)
          );
        }
      }
      if (sqPts.length > 0) addLineSegs(sqPts, '#e2e8f0', 0.42);

      // Current Density / Thermal Field Shader on exposed NiP window
      if (this.showFields) {
        fieldShader = createEmbeddedResistorFieldMaterial({
          isAnnular: false,
          isSubtractive: true,
          heatLevel: heatNorm,
        });
        const fGeo = new THREE.PlaneGeometry(lVis - 0.02, wVis - 0.02, 24, 8);
        fGeo.rotateX(-Math.PI / 2);
        this._addMesh(fGeo, fieldShader, [0, filmH + 0.008, 0], [0, 0, 0], false, false);
      }

      addBlindMicrovia(-viaOffsetX, 0, 0, topL1Y, -1);
      addBlindMicrovia(viaOffsetX, 0, 0, topL1Y, 1);

      addCadDim([-lVis / 2, 0.08, wVis / 2 + 0.42], [lVis / 2, 0.08, wVis / 2 + 0.42], `L = ${fmtLen(res.lengthMils)} (${res.squares.toFixed(2)} sq)`, [0, 0.16, 0.1]);
      addCadDim([lVis / 2 + padLen * 0.55, 0.16, -wVis / 2], [lVis / 2 + padLen * 0.55, 0.16, wVis / 2], `W = ${fmtLen(res.widthMils)}`, [0.35, 0.22, 0]);
    } else {
      // ======================================================================
      // ADDITIVE SCREENED PROCESS (PTF — Polymer Thick Film Carbon Paste):
      // Copper contact pads ON BOTTOM; screen-printed carbon paste rises UP
      // and OVER both copper terminations with true stepped overlap meniscus!
      // ======================================================================
      const cuH = 0.064;
      const pasteH = 0.052;
      const padW = wVis + 0.32;
      const ramp = 0.085;

      // 1. Left & Right Copper Contact Pads + inner buried routing traces to microvias
      for (const sign of [-1, 1]) {
        const padCenterX = sign * (lVis / 2 + padLen / 2);
        this._addMesh(
          new THREE.BoxGeometry(padLen, cuH, padW),
          this.mats.copper,
          [padCenterX, cuH / 2, 0]
        );
        const traceLen = Math.max(0.2, viaOffsetX - (lVis / 2 + padLen));
        this._addMesh(
          new THREE.BoxGeometry(traceLen + 0.1, cuH, 0.24),
          this.mats.copper,
          [sign * (lVis / 2 + padLen + traceLen / 2), cuH / 2, 0]
        );
      }

      // 2. True Stepped Profile of Screen-Printed PTF Paste (climbs over Cu pads at both overlap ends!)
      const halfL = lVis / 2;
      const ptfShape = new THREE.Shape();
      ptfShape.moveTo(-halfL - overlap, cuH);
      ptfShape.lineTo(-halfL, cuH);
      ptfShape.lineTo(-halfL, 0.002);
      ptfShape.lineTo(halfL, 0.002);
      ptfShape.lineTo(halfL, cuH);
      ptfShape.lineTo(halfL + overlap, cuH);
      ptfShape.lineTo(halfL + overlap - 0.025, cuH + pasteH);
      ptfShape.lineTo(halfL - 0.01, cuH + pasteH);
      ptfShape.lineTo(halfL - ramp, pasteH);
      ptfShape.lineTo(-halfL + ramp, pasteH);
      ptfShape.lineTo(-halfL + 0.01, cuH + pasteH);
      ptfShape.lineTo(-halfL - overlap + 0.025, cuH + pasteH);
      ptfShape.closePath();

      const ptfGeo = new THREE.ExtrudeGeometry(ptfShape, { depth: wVis, bevelEnabled: false });
      ptfGeo.translate(0, 0, -wVis / 2);
      ptfGeo.computeVertexNormals();
      this._addMesh(ptfGeo, this.mats.ptfResistor, [0, 0, 0]);

      // Subtle distinct termination overlap cap tint on the elevated overlap strips
      for (const sign of [-1, 1]) {
        this._addMesh(
          new THREE.BoxGeometry(overlap - 0.03, 0.008, wVis + 0.006),
          this.mats.ptfOverlap,
          [sign * (halfL + overlap / 2), cuH + pasteH + 0.003, 0]
        );
      }

      // Engineering Square-Count Grid (Number of Squares = L / W) on active body L
      const sqCount = Math.max(0.25, res.squares || 1);
      const sqPts = [];
      if (sqCount >= 1.25 && sqCount <= 14) {
        const stepX = lVis / sqCount;
        for (let k = 1; k < sqCount - 0.05; k++) {
          const x = -halfL + k * stepX;
          sqPts.push(
            new THREE.Vector3(x, pasteH + 0.007, -wVis / 2),
            new THREE.Vector3(x, pasteH + 0.007, wVis / 2)
          );
        }
      }
      if (sqPts.length > 0) addLineSegs(sqPts, '#cbd5e1', 0.45);

      // Physical Current Density & Joule Heating Shader directly on the active PTF surface
      if (this.showFields) {
        fieldShader = createEmbeddedResistorFieldMaterial({
          isAnnular: false,
          isSubtractive: false,
          heatLevel: heatNorm,
        });
        const fGeo = new THREE.PlaneGeometry(Math.max(0.2, lVis - ramp * 2), wVis - 0.03, 24, 8);
        fGeo.rotateX(-Math.PI / 2);
        this._addMesh(fGeo, fieldShader, [0, pasteH + 0.009, 0], [0, 0, 0], false, false);
      }

      addBlindMicrovia(-viaOffsetX, 0, 0, topL1Y, -1);
      addBlindMicrovia(viaOffsetX, 0, 0, topL1Y, 1);

      addCadDim([-halfL, 0.08, wVis / 2 + 0.42], [halfL, 0.08, wVis / 2 + 0.42], `L = ${fmtLen(res.lengthMils)} (${res.squares.toFixed(2)} sq)`, [0, 0.16, 0.1]);
      addCadDim([halfL + padLen * 0.55, 0.17, -wVis / 2], [halfL + padLen * 0.55, 0.17, wVis / 2], `W = ${fmtLen(res.widthMils)}`, [0.35, 0.22, 0]);
    }

    // ------------------------------------------------------------------------
    // 3. Upper Buried Prepreg + Top Soldermask (Cutaway Inspection Window vs Full Lamination)
    // ------------------------------------------------------------------------
    const prepregGlass = new THREE.MeshPhysicalMaterial({
      color: '#9aa464',
      roughness: 0.52,
      metalness: 0.02,
      transparent: true,
      opacity: this.cutaway ? 0.56 : 0.42,
      depthWrite: false,
    });
    const topMaskLayerMat = this.cutaway
      ? this.mats.fr4Mask
      : new THREE.MeshPhysicalMaterial({
          map: this.fr4Tex,
          color: '#1b5c37',
          roughness: 0.58,
          transparent: true,
          opacity: 0.58,
          depthWrite: false,
        });

    if (this.cutaway) {
      // U-shaped cutaway upper laminate: exposes buried resistor cleanly from front & top
      // while preserving full 4-layer thickness along back (-Z) and microvia ledges (left/right)!
      const backDepth = Math.max(0.68, (boardW - wVis) * 0.34);
      const sideWidth = isAnnular ? 1.15 : Math.max(1.05, boardL / 2 - (lVis / 2 + padLen + 0.08));
      const frontSpanZ = boardW - backDepth;

      // Back laminated rim (-Z edge)
      this._addMesh(
        new THREE.BoxGeometry(boardL, prepregH, backDepth),
        prepregGlass,
        [0, prepregH / 2, -boardW / 2 + backDepth / 2],
        [0, 0, 0],
        false
      );
      this._addMesh(
        new THREE.BoxGeometry(boardL, topMaskH, backDepth),
        topMaskLayerMat,
        [0, prepregH + topMaskH / 2, -boardW / 2 + backDepth / 2]
      );

      // Left & Right laminated via-ledges (support Layer 1 ENIG pads & blind microvias)
      for (const sign of [-1, 1]) {
        const ledgeX = sign * (boardL / 2 - sideWidth / 2);
        const ledgeZ = backDepth / 2;
        this._addMesh(
          new THREE.BoxGeometry(sideWidth, prepregH, frontSpanZ),
          prepregGlass,
          [ledgeX, prepregH / 2, ledgeZ],
          [0, 0, 0],
          false
        );
        this._addMesh(
          new THREE.BoxGeometry(sideWidth, topMaskH, frontSpanZ),
          topMaskLayerMat,
          [ledgeX, prepregH + topMaskH / 2, ledgeZ]
        );
      }

      // Crisp hairline outline tracing the machined cutaway opening on top soldermask
      const winHalfX = boardL / 2 - sideWidth;
      const winBackZ = -boardW / 2 + backDepth;
      const winFrontZ = boardW / 2;
      const yRim = prepregH + topMaskH + 0.006;
      addLineSegs(
        [
          new THREE.Vector3(-winHalfX, yRim, winFrontZ),
          new THREE.Vector3(-winHalfX, yRim, winBackZ),
          new THREE.Vector3(-winHalfX, yRim, winBackZ),
          new THREE.Vector3(winHalfX, yRim, winBackZ),
          new THREE.Vector3(winHalfX, yRim, winBackZ),
          new THREE.Vector3(winHalfX, yRim, winFrontZ),
        ],
        '#d1d5db',
        0.5
      );
    } else {
      // Full laminated 4-layer board with translucent buried preview + silkscreen reference outline
      this._addMesh(
        new THREE.BoxGeometry(boardL, prepregH, boardW),
        prepregGlass,
        [0, prepregH / 2, 0],
        [0, 0, 0],
        false
      );
      this._addMesh(
        new THREE.BoxGeometry(boardL, topMaskH, boardW),
        topMaskLayerMat,
        [0, prepregH + topMaskH / 2, 0],
        [0, 0, 0],
        false
      );
      const ySilk = prepregH + topMaskH + 0.008;
      const sx = (isAnnular ? 1.7 : lVis / 2 + overlap) + 0.16;
      const sz = (isAnnular ? 1.7 : wVis / 2) + 0.16;
      addLineSegs(
        [
          new THREE.Vector3(-sx, ySilk, -sz), new THREE.Vector3(sx, ySilk, -sz),
          new THREE.Vector3(sx, ySilk, -sz), new THREE.Vector3(sx, ySilk, sz),
          new THREE.Vector3(sx, ySilk, sz), new THREE.Vector3(-sx, ySilk, sz),
          new THREE.Vector3(-sx, ySilk, sz), new THREE.Vector3(-sx, ySilk, -sz),
        ],
        '#e5e7eb',
        0.72
      );
    }

    if (fieldShader) {
      this.animators.push((t) => {
        fieldShader.uniforms.uTime.value = t;
      });
    }

    return { pos: [3.6, 4.1, 5.4], target: [0, 0.05, 0] };
  }

  // ==========================================================================
  // 15. Planar Inductors — Procedural 3D Spiral / Meander Copper Coil + B-Field
  // ==========================================================================
  _buildPlanarInductors(inputs, res) {
    const N = Math.min(12, Math.max(1, Math.round(res.turns || 5)));
    const geomType = res.geometry || 'Square Spiral';
    const rMax = 2.4;
    const rMin = Math.max(0.35, rMax * ((res.innerDiamMils || 160) / Math.max(res.outerDiamMils || 400, 1)));
    const traceW = Math.min(0.24, Math.max(0.055, ((rMax - rMin) / Math.max(N, 1)) * 0.48));

    // FR-4 Board
    this._addMesh(new THREE.BoxGeometry(6.2, 0.38, 6.2), this.mats.fr4Mask, [0, -0.2, 0]);

    const pts = [];
    if (geomType === 'Meander Line') {
      const pitch = 4.6 / Math.max(N * 2, 2);
      for (let i = 0; i < N; i++) {
        const x0 = -2.3 + i * 2 * pitch;
        const x1 = x0 + pitch;
        pts.push(new THREE.Vector3(x0, 0.06, -2.0));
        pts.push(new THREE.Vector3(x0, 0.06, 2.0));
        pts.push(new THREE.Vector3(x1, 0.06, 2.0));
        pts.push(new THREE.Vector3(x1, 0.06, -2.0));
      }
    } else {
      const sides =
        geomType === 'Square Spiral' ? 4 : geomType === 'Hexagonal Spiral' ? 6 : geomType === 'Octagonal Spiral' ? 8 : 32;
      const totalSteps = N * sides;
      for (let i = 0; i <= totalSteps; i++) {
        const u = i / totalSteps;
        const r = rMax - u * (rMax - rMin);
        const ang = (i / sides) * Math.PI * 2 + (sides === 4 ? Math.PI / 4 : 0);
        pts.push(new THREE.Vector3(Math.cos(ang) * r, 0.06, Math.sin(ang) * r));
      }
    }

    // Build solid extruded copper segments along pts
    for (let i = 0; i < pts.length - 1; i++) {
      const a = pts[i];
      const b = pts[i + 1];
      const segLen = a.distanceTo(b);
      if (segLen < 1e-4) continue;
      const mid = new THREE.Vector3().addVectors(a, b).multiplyScalar(0.5);
      const ang = Math.atan2(b.z - a.z, b.x - a.x);
      this._addMesh(new THREE.BoxGeometry(segLen + traceW * 0.65, 0.1, traceW), this.mats.copper, [mid.x, mid.y, mid.z], [0, -ang, 0]);
    }

    // Center return via + underpass bridge for spirals
    if (geomType !== 'Meander Line' && pts.length > 0) {
      const endPt = pts[pts.length - 1];
      this._addMesh(new THREE.CylinderGeometry(0.11, 0.11, 0.44, 14), this.mats.gold, [endPt.x, -0.18, endPt.z]);
      this._addMesh(new THREE.BoxGeometry(2.8, 0.06, traceW * 1.1), this.mats.copperDark, [1.4, -0.42, endPt.z]);
    }

    // Animated Magnetic B-Field Flux Loops
    const fluxLoops = [];
    if (this.showFields) {
      const col = this._statusColor(res.status);
      for (let i = 0; i < 6; i++) {
        const ang = (i / 6) * Math.PI * 2;
        const loopPts = [
          new THREE.Vector3(0, -0.7, 0),
          new THREE.Vector3(0, 0.2, 0),
          new THREE.Vector3(Math.cos(ang) * 0.9, 1.35, Math.sin(ang) * 0.9),
          new THREE.Vector3(Math.cos(ang) * 2.3, 0.2, Math.sin(ang) * 2.3),
          new THREE.Vector3(Math.cos(ang) * 1.2, -0.85, Math.sin(ang) * 1.2),
        ];
        const fl = this._addCurvedFieldLine(loopPts, col, 0.65, 0.024);
        if (fl) fluxLoops.push(fl.mesh);
      }
    }

    this.animators.push((t) => {
      fluxLoops.forEach((m, idx) => {
        m.material.opacity = 0.3 + 0.45 * Math.abs(Math.sin(t * 3.0 + idx * 0.5));
      });
    });

    return { pos: [4.6, 5.2, 5.2], target: [0, 0.2, 0] };
  }

  // ==========================================================================
  // 16. PPM-XTAL Calculator — SMD Quartz Crystal Cutaway + Frequency Drift Scale
  // ==========================================================================
  _buildPpmXtal(inputs, res) {
    // PCB + SMD crystal solder pads
    this._addMesh(new THREE.BoxGeometry(6.4, 0.38, 4.4), this.mats.fr4Mask, [0, -0.2, 0]);
    for (const sx of [-1.45, 1.45]) {
      for (const sz of [-0.95, 0.95]) {
        this._addMesh(new THREE.BoxGeometry(0.75, 0.06, 0.65), this.mats.gold, [sx, 0.03, sz]);
      }
    }

    // Ceramic base + cutaway metallic lid
    this._addMesh(new THREE.BoxGeometry(3.4, 0.35, 2.3), this.mats.icEpoxy, [0, 0.2, 0]);
    const lidMat = new THREE.MeshStandardMaterial({
      color: '#cfd6de',
      roughness: 0.18,
      metalness: 0.92,
      transparent: true,
      opacity: this.cutaway ? 0.28 : 0.95,
    });
    this._addMesh(new THREE.BoxGeometry(3.25, 0.72, 2.15), lidMat, [0, 0.72, 0], [0, 0, 0], false);

    // Internal vibrating Piezo Quartz Blank + Gold Electrodes
    const quartzGroup = new THREE.Group();
    quartzGroup.position.set(0, 0.62, 0);
    const qBlank = new THREE.Mesh(new THREE.CylinderGeometry(0.82, 0.82, 0.12, 32), this.mats.quartz);
    qBlank.rotation.x = Math.PI / 2;
    const qElec = new THREE.Mesh(new THREE.CylinderGeometry(0.48, 0.48, 0.14, 24), this.mats.gold);
    qElec.rotation.x = Math.PI / 2;
    quartzGroup.add(qBlank, qElec);
    this.activeGroup.add(quartzGroup);

    // 3D Frequency Drift Arc Gauge hovering behind crystal
    const gaugeRadius = 1.9;
    this._addMesh(
      new THREE.TorusGeometry(gaugeRadius, 0.045, 10, 48, Math.PI),
      this.mats.steel,
      [0, 0.9, -1.65]
    );
    // Tolerance zone arc (colored by status)
    const tolAngle = Math.min(Math.PI * 0.85, Math.max(0.18, ((res.totalPpm || 40) / 120) * Math.PI * 0.8));
    this._addMesh(
      new THREE.TorusGeometry(gaugeRadius, 0.07, 10, 32, tolAngle),
      new THREE.MeshBasicMaterial({ color: this._statusColor(res.status) }),
      [0, 0.9, -1.64],
      [0, 0, Math.PI / 2 - tolAngle / 2],
      false
    );
    // Pivoting drift pointer needle
    const needlePivot = new THREE.Group();
    needlePivot.position.set(0, 0.9, -1.6);
    const needle = new THREE.Mesh(
      new THREE.ConeGeometry(0.06, gaugeRadius * 0.88, 10),
      new THREE.MeshStandardMaterial({ color: '#facc15', emissive: '#ca8a04', emissiveIntensity: 0.7 })
    );
    needle.position.y = gaugeRadius * 0.44;
    needlePivot.add(needle);
    this.activeGroup.add(needlePivot);

    this.animators.push((t) => {
      // High-speed piezo crystal shear vibration
      const vib = 1.0 + 0.035 * Math.sin(t * 28.0);
      quartzGroup.scale.set(vib, 1 / vib, 1);
      // Drift needle sweeps across ±tolerance window
      needlePivot.rotation.z = Math.sin(t * 1.9) * (tolAngle * 0.48);
    });

    return { pos: [3.8, 3.6, 5.6], target: [0, 0.75, -0.3] };
  }

  // ==========================================================================
  // 17. XL-XC Reactance — 3D Electrolytic Cap + MLCC + Wirewound Chip Inductor
  // ==========================================================================
  _buildXlXc(inputs, res) {
    // PCB + Copper pads
    this._addMesh(new THREE.BoxGeometry(7.0, 0.36, 4.0), this.mats.fr4Mask, [0, -0.2, 0]);
    this._addMesh(new THREE.BoxGeometry(2.2, 0.06, 0.9), this.mats.gold, [-1.7, 0.02, 0]);
    this._addMesh(new THREE.BoxGeometry(2.2, 0.06, 0.9), this.mats.gold, [1.7, 0.02, 0]);
    this._addMesh(new THREE.BoxGeometry(1.4, 0.05, 0.24), this.mats.copper, [0, 0.02, 0]);

    // Left: SMD Aluminum Electrolytic Capacitor (matching Screenshot 11!)
    const capX = -1.7;
    this._addMesh(new THREE.BoxGeometry(1.85, 0.24, 1.85), this.mats.icEpoxy, [capX, 0.14, 0]);
    this._addMesh(new THREE.CylinderGeometry(0.84, 0.84, 1.55, 32), this.mats.aluminum, [capX, 1.0, 0]);
    // Blue cathode stripe crescent on top
    this._addMesh(
      new THREE.CylinderGeometry(0.845, 0.845, 0.05, 24, 1, false, -0.9, 1.8),
      this.mats.alBlueStripe,
      [capX, 1.78, 0]
    );

    // Right: SMD Wirewound Chip Inductor (ceramic core + helical copper turns!)
    const indX = 1.7;
    this._addMesh(new THREE.BoxGeometry(1.85, 0.85, 0.95), new THREE.MeshPhysicalMaterial({ color: '#58b4e8', roughness: 0.22, clearcoat: 0.5 }), [indX, 0.65, 0]);
    this._addMesh(new THREE.BoxGeometry(0.32, 0.88, 1.02), this.mats.solder, [indX - 0.82, 0.52, 0]);
    this._addMesh(new THREE.BoxGeometry(0.32, 0.88, 1.02), this.mats.solder, [indX + 0.82, 0.52, 0]);
    // Real 3D helical copper windings around inductor core
    const helixPts = [];
    const turns = 7;
    for (let i = 0; i <= 110; i++) {
      const u = i / 110;
      const ang = u * turns * Math.PI * 2;
      const x = indX - 0.58 + u * 1.16;
      const y = 0.65 + Math.sin(ang) * 0.48;
      const z = Math.cos(ang) * 0.52;
      helixPts.push(new THREE.Vector3(x, y, z));
    }
    const coilGeo = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(helixPts), 120, 0.045, 8, false);
    this._addMesh(coilGeo, this.mats.copper, [0, 0, 0]);

    // Animated reactive energy halos (Cyan electric field on C, Amber magnetic field on L)
    const capHalo = this._addMesh(
      new THREE.TorusGeometry(1.05, 0.04, 10, 36),
      new THREE.MeshBasicMaterial({ color: '#38bdf8', transparent: true, opacity: 0.6 }),
      [capX, 1.0, 0],
      [Math.PI / 2, 0, 0],
      false
    );
    const indHalo = this._addMesh(
      new THREE.TorusGeometry(0.82, 0.04, 10, 36),
      new THREE.MeshBasicMaterial({ color: '#f59e0b', transparent: true, opacity: 0.6 }),
      [indX, 0.65, 0],
      [0, Math.PI / 2, 0],
      false
    );

    const isRes = res.dominantMode === 'Resonant';
    this.animators.push((t) => {
      const w = isRes ? t * 6.5 : t * 2.8;
      const cPulse = 0.35 + 0.55 * Math.abs(Math.sin(w));
      const lPulse = 0.35 + 0.55 * Math.abs(Math.cos(w));
      capHalo.material.opacity = cPulse;
      capHalo.scale.setScalar(0.95 + 0.14 * cPulse);
      indHalo.material.opacity = lPulse;
      indHalo.scale.setScalar(0.95 + 0.14 * lPulse);
    });

    return { pos: [3.6, 3.4, 5.8], target: [0, 0.65, 0] };
  }

  // ==========================================================================
  // 18. Ohm's Law — Dynamic PCB Circuit Strip + Glowing LED / Resistor Network
  // ==========================================================================
  _buildOhmsLaw(inputs, res) {
    const sub = res.activeSubtab || 'LED Bias';
    // Narrow green PCB strip (matching Screenshot 5!)
    this._addMesh(new THREE.BoxGeometry(7.6, 0.34, 2.2), this.mats.fr4Mask, [0, -0.18, 0]);
    // Copper trace bus
    this._addMesh(new THREE.BoxGeometry(6.6, 0.05, 0.24), this.mats.copper, [0, 0.02, 0]);
    // +V and GND end terminals
    this._addMesh(new THREE.CylinderGeometry(0.24, 0.24, 0.12, 20), this.mats.gold, [-3.3, 0.05, 0]);
    this._addMesh(new THREE.CylinderGeometry(0.24, 0.24, 0.12, 20), this.mats.gold, [3.3, 0.05, 0]);

    let ledLight = null;
    let ledMat = null;

    if (sub === 'LED Bias') {
      // SMD 0805 Resistor ("102")
      this._addMesh(new THREE.BoxGeometry(1.1, 0.26, 0.56), this.mats.icEpoxy, [-1.3, 0.15, 0]);
      this._addMesh(new THREE.BoxGeometry(0.22, 0.28, 0.58), this.mats.solder, [-1.8, 0.15, 0]);
      this._addMesh(new THREE.BoxGeometry(0.22, 0.28, 0.58), this.mats.solder, [-0.8, 0.15, 0]);

      // Glowing 3D SMD LED with real dynamic PointLight!
      const bright = res.led?.brightness ?? 0.5;
      const ledColor = bright > 0.05 ? '#22c55e' : '#14532d';
      ledMat = new THREE.MeshPhysicalMaterial({
        color: ledColor,
        emissive: '#22c55e',
        emissiveIntensity: bright * 2.4,
        roughness: 0.15,
        transmission: 0.35,
        transparent: true,
        opacity: 0.92,
      });
      this._addMesh(new THREE.BoxGeometry(0.95, 0.24, 0.65), this.mats.solder, [1.2, 0.13, 0]);
      this._addMesh(new THREE.SphereGeometry(0.36, 24, 18, 0, Math.PI * 2, 0, Math.PI * 0.6), ledMat, [1.2, 0.22, 0]);
      ledLight = new THREE.PointLight('#4ade80', bright * 5.0, 6.0);
      ledLight.position.set(1.2, 0.9, 0);
      this.activeGroup.add(ledLight);
    } else if (sub === 'PI Atten' || sub === 'T Atten') {
      // 3-resistor RF attenuator pad
      const addSmd = (x, z, rotY = 0) => {
        this._addMesh(new THREE.BoxGeometry(0.95, 0.24, 0.48), this.mats.icEpoxy, [x, 0.14, z], [0, rotY, 0]);
        const dx = Math.cos(rotY) * 0.42;
        const dz = -Math.sin(rotY) * 0.42;
        this._addMesh(new THREE.BoxGeometry(0.18, 0.26, 0.5), this.mats.solder, [x - dx, 0.14, z - dz], [0, rotY, 0]);
        this._addMesh(new THREE.BoxGeometry(0.18, 0.26, 0.5), this.mats.solder, [x + dx, 0.14, z + dz], [0, rotY, 0]);
      };
      if (sub === 'PI Atten') {
        addSmd(-1.6, 0.45, Math.PI / 2); // R1 shunt
        addSmd(0, 0, 0); // R2 series
        addSmd(1.6, 0.45, Math.PI / 2); // R1 shunt
      } else {
        addSmd(-1.5, 0, 0); // R1 series
        addSmd(0, 0.48, Math.PI / 2); // R2 shunt
        addSmd(1.5, 0, 0); // R1 series
      }
    } else {
      // Series or Parallel bank of 4 SMD R / C / L components
      const isParallel = sub.includes('Parallel');
      const compMat = sub.startsWith('C ')
        ? this.mats.ceramic
        : sub.startsWith('L ')
        ? this.mats.copper
        : this.mats.icEpoxy;
      const count = 4;
      for (let i = 0; i < count; i++) {
        const x = isParallel ? -1.8 + i * 1.2 : -2.1 + i * 1.4;
        const rot = isParallel ? Math.PI / 2 : 0;
        this._addMesh(new THREE.BoxGeometry(0.82, 0.24, 0.44), compMat, [x, 0.14, 0], [0, rot, 0]);
      }
    }

    // Animated current flow spheres along the PCB strip
    const dots = [];
    const dMat = new THREE.MeshBasicMaterial({ color: '#fde047' });
    for (let i = 0; i < 10; i++) {
      dots.push({
        mesh: this._addMesh(new THREE.SphereGeometry(0.055, 8, 8), dMat, [0, 0.35, 0], [0, 0, 0], false),
        phase: i / 10,
      });
    }

    this.animators.push((t) => {
      const spd = 0.3 + Math.min(1.5, (res.amps || 1) * 0.2);
      for (const d of dots) {
        const u = (t * spd + d.phase) % 1.0;
        d.mesh.position.x = -3.1 + u * 6.2;
      }
      if (ledLight && ledMat) {
        const b = res.led?.brightness ?? 0.5;
        const flicker = 0.94 + 0.06 * Math.sin(t * 7);
        ledLight.intensity = b * 5.0 * flicker;
        ledMat.emissiveIntensity = b * 2.4 * flicker;
      }
    });

    return { pos: [3.2, 3.2, 5.6], target: [0, 0.25, 0] };
  }

  // ==========================================================================
  // 19. Conversion Calculator — Precision Metrology Bench (Grade 00 Granite Plate)
  //     • Length / Copper / AWG / Area: Mitutoyo-style Digimatic Digital Caliper
  //       with dual mm/in engraved beam, knife-edge OD & ID jaws, thumb roller,
  //       locking screw, depth rod, live LCD readout, capacitive encoder cutaway,
  //       and category-specific calibrated specimens seated on the surface plate.
  //     • Temperature: Precision Dry-Well Calibrator + Pt100 RTD Probe & OLED.
  //     • RF Power: Benchtop 50 Ω RF Power Meter + SMA Coaxial Sensor & RF Wave.
  // ==========================================================================
  _buildConversion(inputs, res) {
    const cat = res.category || 'length';

    // ------------------------------------------------------------------------
    // Shared Base: DIN 876 Grade 00 Black Granite Metrology Surface Plate
    // ------------------------------------------------------------------------
    const plateW = 9.8;
    const plateH = 0.28;
    const plateD = 4.2;
    const plateTopY = -1.24;
    const plateCenterY = plateTopY - plateH / 2;

    this._addMesh(new THREE.BoxGeometry(plateW, plateH, plateD), this.mats.granite, [0, plateCenterY, 0]);
    // Chamfered dark trim lip along granite base
    this._addMesh(new THREE.BoxGeometry(plateW + 0.06, 0.04, plateD + 0.06), this.mats.darkPolymer, [0, plateTopY - plateH + 0.02, 0]);
    // 4 rubber anti-vibration leveling feet resting solidly on floor (-1.64)
    for (const fx of [-4.2, 4.2]) {
      for (const fz of [-1.6, 1.6]) {
        this._addMesh(new THREE.CylinderGeometry(0.24, 0.28, 0.14, 18), this.mats.darkPolymer, [fx, -1.57, fz]);
        this._addMesh(new THREE.CylinderGeometry(0.11, 0.11, 0.06, 12), this.mats.brass, [fx, -1.49, fz]);
      }
    }
    // Engraved brass Grade 00 calibration nameplate on front-right corner
    this._addMesh(new THREE.BoxGeometry(0.95, 0.016, 0.34), this.mats.brass, [4.02, plateTopY + 0.008, 1.72]);

    const addLineSegs = (pts, colorHex = '#34d399', opacity = 0.78) => {
      const geo = new THREE.BufferGeometry().setFromPoints(pts);
      const mat = new THREE.LineBasicMaterial({ color: colorHex, transparent: true, opacity });
      const ls = new THREE.LineSegments(geo, mat);
      this.activeGroup.add(ls);
      return ls;
    };

    // ========================================================================
    // MODE B: TEMPERATURE — Dry-Well Calibrator + Pt100 RTD Probe & OLED
    // ========================================================================
    if (cat === 'temperature') {
      const tempC = res.temperature.C;
      const tNorm = Math.max(0, Math.min(1, (tempC + 40) / 300));
      const thermalColor = new THREE.Color().setHSL(0.62 - tNorm * 0.62, 0.85, 0.52);

      // Left: Cylindrical Finned Dry-Well Calibrator Block
      const wellX = -2.25;
      const blockH = 2.05;
      const outerR = 1.12;
      this._addMesh(new THREE.CylinderGeometry(outerR + 0.08, outerR + 0.14, 0.22, 32), this.mats.darkPolymer, [wellX, plateTopY + 0.11, 0]);

      const shellMat = this.cutaway
        ? new THREE.MeshPhysicalMaterial({
            color: '#4b5563',
            roughness: 0.35,
            metalness: 0.72,
            transparent: true,
            opacity: 0.26,
            depthWrite: false,
          })
        : this.mats.darkPolymer;
      this._addMesh(new THREE.CylinderGeometry(outerR, outerR, blockH, 32), shellMat, [wellX, plateTopY + 0.22 + blockH / 2, 0], [0, 0, 0], !this.cutaway);

      // 6 precision machined aluminum cooling fins around cylinder
      for (let i = 0; i < 6; i++) {
        const fy = plateTopY + 0.44 + i * 0.29;
        this._addMesh(new THREE.CylinderGeometry(outerR + 0.12, outerR + 0.12, 0.06, 36), this.mats.aluminum, [wellX, fy, 0]);
      }

      // Top stainless calibration collar + inner brass thermal equalization sleeve
      const topWellY = plateTopY + 0.22 + blockH;
      this._addMesh(new THREE.CylinderGeometry(0.62, 0.68, 0.14, 28), this.mats.brushedSteel, [wellX, topWellY + 0.07, 0]);
      this._addMesh(new THREE.CylinderGeometry(0.24, 0.24, 0.16, 24), this.mats.brass, [wellX, topWellY + 0.08, 0]);

      // Internal glowing ceramic heater core + Pt100 sensing element (visible cleanly in Cutaway!)
      const coreMat = new THREE.MeshStandardMaterial({
        color: thermalColor,
        emissive: thermalColor,
        emissiveIntensity: 0.35 + tNorm * 0.95,
        roughness: 0.32,
      });
      this._addMesh(new THREE.CylinderGeometry(0.46, 0.46, blockH - 0.35, 24), coreMat, [wellX, plateTopY + 0.22 + blockH / 2, 0], [0, 0, 0], false);
      // Helical heater coil wrapped around thermal core
      const coilPts = [];
      for (let k = 0; k <= 48; k++) {
        const u = k / 48;
        const a = u * Math.PI * 10;
        coilPts.push(new THREE.Vector3(wellX + Math.cos(a) * 0.56, plateTopY + 0.48 + u * (blockH - 0.52), Math.sin(a) * 0.56));
      }
      const coilGeo = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(coilPts), 72, 0.035, 8, false);
      this._addMesh(coilGeo, this.mats.copper, [0, 0, 0], [0, 0, 0], false);

      // Stainless Steel Pt100 RTD Sensor Probe inserted into calibration well
      this._addMesh(new THREE.CylinderGeometry(0.065, 0.065, 2.35, 18), this.mats.brushedSteel, [wellX, plateTopY + 1.68, 0]);
      // Knurled probe handle + strain relief boot
      this._addMesh(new THREE.CylinderGeometry(0.145, 0.145, 0.62, 20), this.mats.darkPolymer, [wellX, topWellY + 0.72, 0]);
      this._addMesh(new THREE.CylinderGeometry(0.16, 0.16, 0.1, 20), this.mats.brass, [wellX, topWellY + 0.44, 0]);
      // Armored RTD lead curving cleanly into the benchtop digital controller
      const cableCurve = new THREE.CatmullRomCurve3([
        new THREE.Vector3(wellX, topWellY + 1.03, 0),
        new THREE.Vector3(wellX + 0.55, topWellY + 1.38, -0.15),
        new THREE.Vector3(-0.4, topWellY + 0.65, -0.2),
        new THREE.Vector3(0.32, plateTopY + 0.92, 0.1),
      ]);
      this._addMesh(new THREE.TubeGeometry(cableCurve, 32, 0.045, 10, false), this.mats.darkPolymer, [0, 0, 0]);

      // Right: Benchtop Digital Temperature Controller with angled OLED face
      const ctrlX = 1.65;
      const ctrlW = 3.55;
      const ctrlH = 1.95;
      const ctrlD = 2.05;
      this._addMesh(new THREE.BoxGeometry(ctrlW, ctrlH, ctrlD), this.mats.darkPolymer, [ctrlX, plateTopY + ctrlH / 2, -0.05]);
      // Brushed aluminum front bezel + protective side bumpers
      this._addMesh(new THREE.BoxGeometry(ctrlW - 0.18, ctrlH - 0.18, 0.08), this.mats.brushedSteel, [ctrlX, plateTopY + ctrlH / 2, ctrlD / 2 - 0.03]);
      this._addMesh(new THREE.BoxGeometry(0.18, ctrlH + 0.06, ctrlD + 0.06), this.mats.icEpoxy, [ctrlX - ctrlW / 2, plateTopY + ctrlH / 2, -0.05]);
      this._addMesh(new THREE.BoxGeometry(0.18, ctrlH + 0.06, ctrlD + 0.06), this.mats.icEpoxy, [ctrlX + ctrlW / 2, plateTopY + ctrlH / 2, -0.05]);

      // Live OLED Controller Display
      const hexBar = `#${thermalColor.getHexString()}`;
      const oledTex = createInstrumentScreenTexture({
        title: 'DRY-WELL CALIBRATOR · PT100 RTD',
        primary: `${res.temperature.C.toFixed(2)} °C`,
        secondary: `${res.temperature.F.toFixed(2)} °F   |   ${res.temperature.K.toFixed(2)} K`,
        barFrac: tNorm,
        barColor: hexBar,
        accent: '#38bdf8',
        ticks: [
          { frac: 0.0, label: '-40°' },
          { frac: 0.133, label: '0°C' },
          { frac: 0.217, label: '25°' },
          { frac: 0.567, label: 'Tg 130°' },
          { frac: 0.857, label: 'SAC 217°' },
          { frac: 1.0, label: '260°' },
        ],
      });
      const oledMat = new THREE.MeshBasicMaterial({ map: oledTex });
      this._addMesh(new THREE.PlaneGeometry(3.05, 1.56), oledMat, [ctrlX, plateTopY + ctrlH / 2 + 0.02, ctrlD / 2 + 0.018], [0, 0, 0], false);

      // Animated thermal convection rings when Fields ON
      const convRings = [];
      if (this.showFields) {
        for (let i = 0; i < 4; i++) {
          const rMat = new THREE.MeshBasicMaterial({
            color: thermalColor,
            transparent: true,
            opacity: 0.45,
          });
          const ring = this._addMesh(
            new THREE.TorusGeometry(outerR + 0.26, 0.024, 10, 42),
            rMat,
            [wellX, plateTopY + 0.6 + i * 0.45, 0],
            [Math.PI / 2, 0, 0],
            false
          );
          convRings.push({ mesh: ring, phase: i / 4 });
        }
      }
      if (convRings.length > 0) {
        this.animators.push((t) => {
          const dir = tempC >= 20 ? 1 : -1;
          for (const r of convRings) {
            const u = (t * 0.35 + r.phase) % 1.0;
            const yFrac = dir > 0 ? u : 1 - u;
            r.mesh.position.y = plateTopY + 0.38 + yFrac * 2.15;
            r.mesh.scale.setScalar(0.95 + yFrac * 0.26);
            r.mesh.material.opacity = Math.sin(u * Math.PI) * 0.58;
          }
        });
      }

      return { pos: [1.6, 2.2, 7.6], target: [-0.2, -0.05, 0] };
    }

    // ========================================================================
    // MODE C: RF POWER — Benchtop 50 Ω RF Power Meter + SMA Coaxial Sensor
    // ========================================================================
    if (cat === 'rfPower') {
      const dbm = res.rfPower.dBm;
      const barFrac = Math.max(0.02, Math.min(1, (dbm + 40) / 80));
      const barHex = dbm > 20 ? '#ef4444' : dbm > 0 ? '#f59e0b' : '#34d399';

      // Left-Center: Benchtop RF Power Meter Chassis
      const mX = -1.25;
      const mW = 4.6;
      const mH = 2.08;
      const mD = 2.2;
      this._addMesh(new THREE.BoxGeometry(mW, mH, mD), this.mats.darkPolymer, [mX, plateTopY + mH / 2, -0.35]);
      // Side protective rubber bumpers + brushed metal front frame
      this._addMesh(new THREE.BoxGeometry(0.22, mH + 0.08, mD + 0.08), this.mats.icEpoxy, [mX - mW / 2, plateTopY + mH / 2, -0.35]);
      this._addMesh(new THREE.BoxGeometry(0.22, mH + 0.08, mD + 0.08), this.mats.icEpoxy, [mX + mW / 2, plateTopY + mH / 2, -0.35]);
      this._addMesh(new THREE.BoxGeometry(mW - 0.24, mH - 0.18, 0.08), this.mats.brushedSteel, [mX, plateTopY + mH / 2, -0.35 + mD / 2 - 0.02]);

      // Live RF Power Meter Display (dBm, mW/W, Vrms, Vpp, Z0)
      const fmtPwr = res.rfPower.W >= 1 ? `${res.rfPower.W.toFixed(3)} W` : `${res.rfPower.mW.toFixed(3)} mW`;
      const rfTex = createInstrumentScreenTexture({
        title: `RF POWER METER  ·  Z0 = ${res.rfPower.z0.toFixed(0)} Ω`,
        primary: `${dbm.toFixed(2)} dBm`,
        secondary: `${fmtPwr}  |  ${res.rfPower.Vrms.toFixed(4)} Vrms  |  ${res.rfPower.Vpp.toFixed(4)} Vpp`,
        barFrac,
        barColor: barHex,
        accent: '#34d399',
        ticks: [
          { frac: 0.0, label: '-40' },
          { frac: 0.25, label: '-20' },
          { frac: 0.5, label: '0 dBm' },
          { frac: 0.75, label: '+20' },
          { frac: 1.0, label: '+40' },
        ],
      });
      this._addMesh(
        new THREE.PlaneGeometry(3.25, 1.68),
        new THREE.MeshBasicMaterial({ map: rfTex }),
        [mX - 0.42, plateTopY + mH / 2, -0.35 + mD / 2 + 0.026],
        [0, 0, 0],
        false
      );

      // Right side of front panel: rotary encoder knob + N-type gold coaxial RF input port
      const portX = mX + 1.62;
      const portZ = -0.35 + mD / 2 + 0.02;
      this._addMesh(new THREE.CylinderGeometry(0.24, 0.26, 0.22, 24), this.mats.darkPolymer, [portX, plateTopY + 1.48, portZ + 0.1], [Math.PI / 2, 0, 0]);
      this._addMesh(new THREE.CylinderGeometry(0.18, 0.18, 0.24, 24), this.mats.brushedSteel, [portX, plateTopY + 1.48, portZ + 0.11], [Math.PI / 2, 0, 0]);
      // Coaxial RF IN Connector
      this._addMesh(new THREE.CylinderGeometry(0.19, 0.19, 0.26, 20), this.mats.brass, [portX, plateTopY + 0.66, portZ + 0.13], [Math.PI / 2, 0, 0]);
      this._addMesh(new THREE.CylinderGeometry(0.055, 0.055, 0.3, 14), this.mats.gold, [portX, plateTopY + 0.66, portZ + 0.14], [Math.PI / 2, 0, 0]);

      // Right-Front: 50 Ω Coaxial SMA Power Sensor Head on Granite Cradle
      const sX = 2.68;
      const sY = plateTopY + 0.46;
      const sZ = 0.55;
      // Precision aluminum cradle stand
      this._addMesh(new THREE.BoxGeometry(1.45, 0.26, 0.92), this.mats.darkPolymer, [sX, plateTopY + 0.13, sZ]);
      // Cylindrical Coaxial Sensor Barrel (semi-transparent outer shield in Cutaway!)
      const shieldMat = this.cutaway
        ? new THREE.MeshPhysicalMaterial({
            color: '#9aa4b0',
            roughness: 0.22,
            metalness: 0.85,
            transparent: true,
            opacity: 0.28,
            depthWrite: false,
          })
        : this.mats.brushedSteel;
      this._addMesh(new THREE.CylinderGeometry(0.34, 0.34, 2.25, 28), shieldMat, [sX, sY, sZ], [0, 0, Math.PI / 2], !this.cutaway);
      // PTFE White Dielectric + Gold Center Conductor + 50-ohm Thin-Film Termination Load inside!
      const ptfeMat = new THREE.MeshStandardMaterial({
        color: '#e5e7eb',
        roughness: 0.55,
        transparent: true,
        opacity: this.cutaway ? 0.55 : 0.9,
      });
      this._addMesh(new THREE.CylinderGeometry(0.24, 0.24, 1.9, 24), ptfeMat, [sX - 0.08, sY, sZ], [0, 0, Math.PI / 2], false);
      this._addMesh(new THREE.CylinderGeometry(0.068, 0.068, 2.15, 18), this.mats.gold, [sX - 0.05, sY, sZ], [0, 0, Math.PI / 2]);
      // 50-ohm resistive termination puck at right end
      this._addMesh(new THREE.CylinderGeometry(0.22, 0.22, 0.24, 20), this.mats.ptfResistor, [sX + 0.92, sY, sZ], [0, 0, Math.PI / 2]);
      // Hexagonal Brass SMA input nut on left end of sensor
      this._addMesh(new THREE.CylinderGeometry(0.24, 0.24, 0.28, 6), this.mats.brass, [sX - 1.24, sY, sZ], [0, 0, Math.PI / 2]);

      // Semi-rigid Copper Coaxial Cable joining Meter RF IN -> Sensor SMA input
      const coaxCurve = new THREE.CatmullRomCurve3([
        new THREE.Vector3(portX, plateTopY + 0.66, portZ + 0.24),
        new THREE.Vector3(portX + 0.45, plateTopY + 0.64, portZ + 0.55),
        new THREE.Vector3(sX - 1.65, sY, sZ),
        new THREE.Vector3(sX - 1.32, sY, sZ),
      ]);
      this._addMesh(new THREE.TubeGeometry(coaxCurve, 36, 0.062, 12, false), this.mats.copper, [0, 0, 0]);

      // Live 3D RF Voltage Sine Wave V(t) scaled by dBm/Vpp when Fields ON
      if (this.showFields) {
        const ampVis = 0.12 + barFrac * 0.48;
        const segs = 72;
        const waveGeo = new THREE.BufferGeometry();
        const wavePos = new Float32Array((segs + 1) * 3);
        waveGeo.setAttribute('position', new THREE.BufferAttribute(wavePos, 3));
        const waveLine = new THREE.Line(waveGeo, new THREE.LineBasicMaterial({ color: barHex }));
        this.activeGroup.add(waveLine);

        // ±Vrms dashed guide lines above the sensor barrel
        const rmsY = ampVis / Math.SQRT2;
        const wY0 = sY + 0.92;
        addLineSegs(
          [
            new THREE.Vector3(sX - 1.15, wY0 + rmsY, sZ),
            new THREE.Vector3(sX + 1.15, wY0 + rmsY, sZ),
            new THREE.Vector3(sX - 1.15, wY0 - rmsY, sZ),
            new THREE.Vector3(sX + 1.15, wY0 - rmsY, sZ),
          ],
          '#94a3b8',
          0.45
        );

        this.animators.push((t) => {
          const attr = waveGeo.attributes.position;
          for (let i = 0; i <= segs; i++) {
            const u = i / segs;
            const x = sX - 1.12 + u * 2.24;
            const y = wY0 + Math.sin(u * Math.PI * 6 - t * 6.0) * ampVis;
            attr.setXYZ(i, x, y, sZ);
          }
          attr.needsUpdate = true;
        });
      }

      return { pos: [1.5, 2.3, 7.8], target: [0.3, -0.05, 0] };
    }

    // ========================================================================
    // MODE A: PRECISION MITUTOYO-STYLE DIGIMATIC CALIPER (Length / Copper / AWG / Area)
    // ========================================================================
    // Compute realistic jaw opening & live LCD strings per category
    let openDist = 1.95;
    let lcdPrimary = '2.540';
    let lcdUnit = 'mm';
    let lcdSecondary = '100.0 mils · 2540 µm';
    let dimCaption = '';

    if (cat === 'length') {
      openDist = Math.min(3.55, Math.max(0.65, Math.log10(Math.max(res.length.mils, 1) + 1) * 1.18));
      lcdPrimary = res.length.mm >= 100 ? res.length.mm.toFixed(1) : res.length.mm.toFixed(3);
      lcdUnit = 'mm';
      lcdSecondary = `${res.length.mils.toFixed(1)} mils  |  ${res.length.um.toFixed(0)} µm`;
      dimCaption = `${res.length.mm.toFixed(3)} mm (${res.length.mils.toFixed(1)} mils)`;
    } else if (cat === 'copper') {
      openDist = Math.min(3.35, Math.max(0.62, 0.72 + Math.log10(Math.max(res.copper.oz, 0.1) * 10 + 1) * 1.32));
      lcdPrimary = res.copper.um.toFixed(2);
      lcdUnit = 'µm';
      lcdSecondary = `${res.copper.oz.toFixed(2)} oz/ft²  |  ${res.copper.mils.toFixed(2)} mils`;
      dimCaption = `${res.copper.oz.toFixed(2)} oz = ${res.copper.um.toFixed(1)} µm`;
    } else if (cat === 'awg') {
      openDist = Math.min(1.42, Math.max(0.42, 0.32 + Math.log10(Math.max(res.awg.diamMm, 0.05) * 10 + 1) * 0.62));
      lcdPrimary = res.awg.diamMm.toFixed(3);
      lcdUnit = 'mm';
      lcdSecondary = `AWG ${res.awg.awgNum}  |  ${res.awg.diamMils.toFixed(1)} mils  |  ${res.awg.maxChassisAmps.toFixed(1)} A`;
      dimCaption = `AWG ${res.awg.awgNum} Ø ${res.awg.diamMm.toFixed(3)} mm`;
    } else {
      openDist = Math.min(2.65, Math.max(0.75, Math.log10(Math.max(res.area.sqMils, 1) + 1) * 0.72));
      lcdPrimary = res.area.mm2 >= 100 ? res.area.mm2.toFixed(1) : res.area.mm2.toFixed(3);
      lcdUnit = 'mm²';
      lcdSecondary = `${res.area.sqMils.toFixed(0)} sq.mil  |  ${res.area.cmil.toFixed(0)} cmil`;
      dimCaption = `${res.area.sqMils.toFixed(0)} sq.mils = ${res.area.cmil.toFixed(0)} cmil`;
    }

    const x0 = -2.85; // Fixed jaw inner measuring datum plane (exact 0.000)
    const x1 = x0 + openDist; // Sliding jaw inner measuring plane
    const beamY0 = 0.24;
    const beamH = 0.56;
    const beamY1 = beamY0 + beamH;
    const beamD = 0.14;
    const beamXStart = -3.48;
    const beamLen = 7.95;

    // 1. Main Hardened Stainless Scale Beam + Dual Engraved mm/in Scale Faceplate
    this._addMesh(
      new THREE.BoxGeometry(beamLen, beamH, beamD),
      this.mats.brushedSteel,
      [beamXStart + beamLen / 2, beamY0 + beamH / 2, 0]
    );
    const scaleTex = createCaliperScaleTexture(this.cutaway);
    this._addMesh(
      new THREE.PlaneGeometry(beamLen - 0.04, beamH - 0.02),
      new THREE.MeshStandardMaterial({ map: scaleTex, roughness: 0.28, metalness: 0.55 }),
      [beamXStart + beamLen / 2, beamY0 + beamH / 2, beamD / 2 + 0.003],
      [0, 0, 0],
      false
    );

    // Helper: Build authentic tapered knife-edge OD + ID Jaw pair (strict CCW winding for clean bevels)
    const buildJawPair = (datumX, sign) => {
      // sign = -1 for Fixed Left Jaw (body extends left of datumX); +1 for Sliding Right Jaw (body extends right)
      const odPts = [
        [0, beamY0],
        [sign * 0.64, beamY0],
        [sign * 0.58, -0.34],
        [sign * 0.16, -1.2],
        [0, -1.2],
        [0, beamY0 - 0.12],
        [sign * 0.045, beamY0 - 0.06],
      ];
      if (sign < 0) odPts.reverse();
      const od = new THREE.Shape();
      od.moveTo(odPts[0][0], odPts[0][1]);
      for (let i = 1; i < odPts.length; i++) od.lineTo(odPts[i][0], odPts[i][1]);
      od.closePath();

      const odGeo = new THREE.ExtrudeGeometry(od, {
        depth: beamD,
        bevelEnabled: true,
        bevelSize: 0.011,
        bevelThickness: 0.011,
        bevelSegments: 2,
      });
      odGeo.translate(datumX, 0, -beamD / 2);
      odGeo.computeVertexNormals();
      this._addMesh(odGeo, this.mats.brushedSteel, [0, 0, 0]);

      // Upper Internal (ID) Measuring Knife Jaw
      const idPts = [
        [0, beamY1],
        [sign * 0.44, beamY1],
        [sign * 0.34, beamY1 + 0.24],
        [sign * 0.07, beamY1 + 0.68],
        [0, beamY1 + 0.68],
      ];
      if (sign < 0) idPts.reverse();
      const id = new THREE.Shape();
      id.moveTo(idPts[0][0], idPts[0][1]);
      for (let i = 1; i < idPts.length; i++) id.lineTo(idPts[i][0], idPts[i][1]);
      id.closePath();

      const idGeo = new THREE.ExtrudeGeometry(id, {
        depth: beamD * 0.72,
        bevelEnabled: true,
        bevelSize: 0.008,
        bevelThickness: 0.008,
        bevelSegments: 2,
      });
      idGeo.translate(datumX, 0, -(beamD * 0.72) / 2);
      idGeo.computeVertexNormals();
      this._addMesh(idGeo, this.mats.brushedSteel, [0, 0, 0]);
    };

    buildJawPair(x0, -1);
    buildJawPair(x1, +1);

    // 2. Extendable Steel Depth Rod protruding from right tail of main beam
    const depthExt = 0.28 + openDist * 0.44;
    this._addMesh(
      new THREE.BoxGeometry(depthExt, 0.075, 0.045),
      this.mats.brushedSteel,
      [beamXStart + beamLen + depthExt / 2 - 0.02, beamY0 + beamH / 2, -beamD / 2 - 0.01]
    );

    // 3. Digimatic Electronic Slider Housing (Mitutoyo 500-series sculpted profile)
    const housingW = 2.08;
    const housingH = 0.94;
    const housingD = 0.28;
    const hShape = new THREE.Shape();
    hShape.moveTo(0.02, 0.06);
    hShape.lineTo(housingW - 0.14, 0.06);
    hShape.lineTo(housingW, 0.22);
    hShape.lineTo(housingW, housingH - 0.16);
    hShape.lineTo(housingW - 0.16, housingH);
    hShape.lineTo(0.14, housingH);
    hShape.lineTo(0.02, housingH - 0.14);
    hShape.closePath();

    const housingMat = this.cutaway
      ? new THREE.MeshPhysicalMaterial({
          color: '#20242a',
          roughness: 0.35,
          transparent: true,
          opacity: 0.24,
          depthWrite: false,
        })
      : this.mats.darkPolymer;
    const hGeo = new THREE.ExtrudeGeometry(hShape, {
      depth: housingD,
      bevelEnabled: true,
      bevelSize: 0.022,
      bevelThickness: 0.022,
      bevelSegments: 2,
    });
    hGeo.translate(x1 - 0.02, beamY0 - 0.2, -housingD / 2 + 0.04);
    this._addMesh(hGeo, housingMat, [0, 0, 0], [0, 0, 0], !this.cutaway);

    // Internal Digimatic Readout PCB + Capacitive Sensor + SR44 Silver Coin Battery (visible in Cutaway!)
    if (this.cutaway) {
      this._addMesh(new THREE.BoxGeometry(1.78, 0.64, 0.045), this.mats.fr4Mask, [x1 + 1.0, beamY0 + 0.28, 0.08], [0, 0, 0], false);
      this._addMesh(new THREE.BoxGeometry(0.42, 0.34, 0.06), this.mats.icEpoxy, [x1 + 0.68, beamY0 + 0.28, 0.1], [0, 0, 0], false);
      this._addMesh(new THREE.CylinderGeometry(0.19, 0.19, 0.065, 22), this.mats.aluminum, [x1 + 1.54, beamY0 + 0.28, 0.1], [Math.PI / 2, 0, 0], false);
      for (let k = 0; k < 10; k++) {
        this._addMesh(new THREE.BoxGeometry(0.05, 0.22, 0.015), this.mats.gold, [x1 + 0.26 + k * 0.11, beamY0 + 0.28, 0.055], [0, 0, 0], false);
      }
    }

    // Recessed LCD Bezel Accent + Live Reflective Digimatic LCD Screen
    const lcdCenterX = x1 + 1.01;
    const lcdCenterY = beamY0 + 0.35;
    const lcdZ = housingD / 2 + 0.065;
    this._addMesh(
      new THREE.BoxGeometry(1.66, 0.6, 0.016),
      new THREE.MeshStandardMaterial({ color: '#1b5e4a', roughness: 0.4, metalness: 0.2 }),
      [lcdCenterX, lcdCenterY, lcdZ - 0.004],
      [0, 0, 0],
      false
    );
    const lcdTex = createCaliperLcdTexture(lcdPrimary, lcdUnit, lcdSecondary, 'ABS');
    this._addMesh(
      new THREE.PlaneGeometry(1.56, 0.52),
      new THREE.MeshBasicMaterial({
        map: lcdTex,
        transparent: this.cutaway,
        opacity: this.cutaway ? 0.74 : 1.0,
      }),
      [lcdCenterX, lcdCenterY, lcdZ + 0.008],
      [0, 0, 0],
      false
    );

    // 3 Tactile Digimatic Control Buttons along bottom bezel (in/mm, ZERO/ABS, ORIGIN)
    const btnColors = ['#3b82f6', '#eab308', '#64748b'];
    for (let b = 0; b < 3; b++) {
      this._addMesh(
        new THREE.BoxGeometry(0.32, 0.1, 0.045),
        new THREE.MeshStandardMaterial({ color: btnColors[b], roughness: 0.45 }),
        [x1 + 0.46 + b * 0.46, beamY0 - 0.05, lcdZ + 0.006],
        [0, 0, 0],
        false
      );
    }

    // Knurled Thumb Roller at bottom-right of slider carriage
    const rollerX = x1 + 1.66;
    const rollerY = beamY0 - 0.19;
    this._addMesh(new THREE.CylinderGeometry(0.16, 0.16, 0.14, 24), this.mats.brushedSteel, [rollerX, rollerY, 0.04], [Math.PI / 2, 0, 0]);
    this._addMesh(new THREE.CylinderGeometry(0.055, 0.055, 0.19, 14), this.mats.brass, [rollerX, rollerY, 0.04], [Math.PI / 2, 0, 0]);

    // Knurled Top Locking Thumbscrew
    const lockX = x1 + 0.62;
    this._addMesh(new THREE.CylinderGeometry(0.048, 0.048, 0.24, 14), this.mats.brushedSteel, [lockX, beamY1 + 0.24, 0.03]);
    this._addMesh(new THREE.CylinderGeometry(0.125, 0.125, 0.14, 18), this.mats.brushedSteel, [lockX, beamY1 + 0.37, 0.03]);

    // ------------------------------------------------------------------------
    // 4. Calibrated Specimen — Seated Solidly on Granite Surface Plate & Gripped
    //    Flush Between Measuring Faces x0 and x1 (Zero Floating / Zero Bobbing!)
    // ------------------------------------------------------------------------
    const midX = (x0 + x1) / 2;

    if (cat === 'awg') {
      // Stripped Copper Wire Specimen resting on Dual Metrology V-Blocks
      const wireR = openDist / 2;
      const jacketR = wireR * 1.24 + 0.04;
      const wireCenterY = Math.max(plateTopY + jacketR + 0.14, -0.58);
      const strippedLen = 0.72;
      // Bare copper conductor exactly gripped inside caliper jaws
      this._addMesh(
        new THREE.CylinderGeometry(wireR, wireR, strippedLen, 36),
        this.mats.copper,
        [midX, wireCenterY, 0],
        [Math.PI / 2, 0, 0]
      );
      // Colored PVC/PTFE Jacket on front & back ends (translucent when Cutaway ON)
      const jacketMat = new THREE.MeshPhysicalMaterial({
        color: '#b91c1c',
        roughness: 0.42,
        metalness: 0.04,
        transparent: this.cutaway,
        opacity: this.cutaway ? 0.38 : 1.0,
      });
      this._addMesh(new THREE.CylinderGeometry(jacketR, jacketR, 0.85, 32), jacketMat, [midX, wireCenterY, strippedLen / 2 + 0.425], [Math.PI / 2, 0, 0]);
      this._addMesh(new THREE.CylinderGeometry(jacketR, jacketR, 0.85, 32), jacketMat, [midX, wireCenterY, -strippedLen / 2 - 0.425], [Math.PI / 2, 0, 0]);
      // Inner copper core continuing inside jacket so Cutaway reveals wire inside insulation
      this._addMesh(new THREE.CylinderGeometry(wireR * 0.96, wireR * 0.96, 2.38, 28), this.mats.copper, [midX, wireCenterY, 0], [Math.PI / 2, 0, 0]);

      // Two precision steel V-Block supports resting on the granite surface plate
      const supportH = Math.max(0.12, wireCenterY - jacketR - plateTopY);
      for (const vz of [-0.82, 0.82]) {
        this._addMesh(new THREE.BoxGeometry(Math.max(0.55, jacketR * 2.4), supportH, 0.42), this.mats.steel, [midX, plateTopY + supportH / 2, vz]);
      }
    } else if (cat === 'copper') {
      // IPC-4562 Copper Foil Calibration Coupon gripped cleanly between jaws
      const blockH = 0.96;
      const blockD = 0.62;
      this._addMesh(
        new THREE.BoxGeometry(openDist, blockH, blockD),
        this.mats.copper,
        [midX, plateTopY + blockH / 2, 0]
      );
      // Engraved front calibration face
      const cuTex = createGaugeBlockTexture(
        'IPC-4562  COPPER FOIL',
        `${res.copper.oz.toFixed(2)} oz`,
        `${res.copper.um.toFixed(1)} µm · ${res.copper.mils.toFixed(2)} mil`,
        'copper'
      );
      this._addMesh(
        new THREE.PlaneGeometry(Math.max(0.35, openDist - 0.04), blockH - 0.06),
        new THREE.MeshStandardMaterial({ map: cuTex, roughness: 0.3, metalness: 0.72 }),
        [midX, plateTopY + blockH / 2, blockD / 2 + 0.004],
        [0, 0, 0],
        false
      );
      // Reference Copper Weight Step-Ladder on right of granite plate (0.5 / 1 / 2 / 3 oz)
      const refWeights = [0.5, 1, 2, 3];
      refWeights.forEach((oz, idx) => {
        const rx = 2.0 + idx * 0.62;
        const rh = 0.14 + idx * 0.16;
        const isNearest = Math.abs(res.copper.oz - oz) < 0.35;
        this._addMesh(new THREE.BoxGeometry(0.46, 0.12, 0.8), this.mats.fr4Core, [rx, plateTopY + 0.06, -0.85]);
        this._addMesh(
          new THREE.BoxGeometry(0.46, rh, 0.8),
          isNearest ? this.mats.gold : this.mats.copper,
          [rx, plateTopY + 0.12 + rh / 2, -0.85]
        );
      });
    } else if (cat === 'area') {
      // Square Mil vs Circular Mil Geometric Comparator (1 cmil = π/4 sq.mils)
      const side = Math.min(openDist, 1.38);
      const depth = 0.36;
      const centerY = plateTopY + side / 2;
      // Outer square block (width = openDist, height = side) gripped flush between jaws
      this._addMesh(new THREE.BoxGeometry(openDist, side, depth), this.mats.copper, [midX, centerY, 0]);
      // Inscribed Circular Mil Gold Disc on front face (visually proves Circle = π/4 × Square!)
      const discR = Math.min(openDist, side) * 0.48;
      this._addMesh(
        new THREE.CylinderGeometry(discR, discR, 0.05, 42),
        this.mats.gold,
        [midX, centerY, depth / 2 + 0.025],
        [Math.PI / 2, 0, 0]
      );
      // Center hairlines highlighting diameter = side
      addLineSegs(
        [
          new THREE.Vector3(midX - discR, centerY, depth / 2 + 0.055),
          new THREE.Vector3(midX + discR, centerY, depth / 2 + 0.055),
          new THREE.Vector3(midX, centerY - discR, depth / 2 + 0.055),
          new THREE.Vector3(midX, centerY + discR, depth / 2 + 0.055),
        ],
        '#181c21',
        0.7
      );
    } else {
      // Length: ISO 3650 Grade 0 Tungsten-Carbide Johansson Gauge Block
      const blockH = 0.94;
      const blockD = 0.62;
      const blockMat = new THREE.MeshStandardMaterial({
        color: '#525a66',
        roughness: 0.18,
        metalness: 0.92,
      });
      this._addMesh(new THREE.BoxGeometry(openDist, blockH, blockD), blockMat, [midX, plateTopY + blockH / 2, 0]);

      // Laser-etched precision face plate showing live nominal length
      const gTex = createGaugeBlockTexture(
        'ISO 3650 · GRADE 0',
        `${res.length.mm >= 100 ? res.length.mm.toFixed(1) : res.length.mm.toFixed(3)} mm`,
        `${res.length.mils.toFixed(1)} mils  ·  ${res.length.inch.toFixed(4)} in`,
        'carbide'
      );
      this._addMesh(
        new THREE.PlaneGeometry(Math.max(0.45, openDist - 0.04), blockH - 0.06),
        new THREE.MeshStandardMaterial({ map: gTex, roughness: 0.22, metalness: 0.65 }),
        [midX, plateTopY + blockH / 2, blockD / 2 + 0.004],
        [0, 0, 0],
        false
      );

      // Two secondary reference gauge blocks resting neatly on right rear of granite plate
      this._addMesh(new THREE.BoxGeometry(0.55, 0.36, 0.45), blockMat, [2.75, plateTopY + 0.18, -1.05]);
      this._addMesh(new THREE.BoxGeometry(0.95, 0.56, 0.45), blockMat, [3.65, plateTopY + 0.28, -1.05]);
    }

    // 5. Precision Optical Datum Measurement Lines when Fields ON
    if (this.showFields) {
      const yDim = plateTopY + 0.03;
      const zDim = 0.88;
      // Glowing emerald datum strips on inner measuring faces of both jaws
      const datumMat = new THREE.MeshBasicMaterial({ color: '#34d399', transparent: true, opacity: 0.72 });
      this._addMesh(new THREE.BoxGeometry(0.016, 1.38, beamD + 0.02), datumMat, [x0 + 0.004, -0.5, 0], [0, 0, 0], false);
      this._addMesh(new THREE.BoxGeometry(0.016, 1.38, beamD + 0.02), datumMat, [x1 - 0.004, -0.5, 0], [0, 0, 0], false);
      // Laser caliper dimension line along front of surface plate
      addLineSegs(
        [
          new THREE.Vector3(x0, yDim, 0.35), new THREE.Vector3(x0, yDim, zDim + 0.12),
          new THREE.Vector3(x1, yDim, 0.35), new THREE.Vector3(x1, yDim, zDim + 0.12),
          new THREE.Vector3(x0, yDim, zDim), new THREE.Vector3(x1, yDim, zDim),
        ],
        '#34d399',
        0.82
      );
      const dimLbl = createCadDimensionLabel(dimCaption, '#a7f3d0');
      dimLbl.position.set(midX, yDim + 0.24, zDim + 0.18);
      this.activeGroup.add(dimLbl);
    }

    return { pos: [1.6, 2.05, 7.6], target: [0.25, -0.18, 0] };
  }

  // ==========================================================================
  // Animation Loop & Cleanup
  // ==========================================================================
  _tick() {
    if (this.disposed) return;
    this._raf = requestAnimationFrame(() => this._tick());
    const dt = Math.min(this.clock.getDelta(), 0.05);
    if (!this.paused) {
      this.elapsed += dt;
      for (const fn of this.animators) {
        fn(this.elapsed, dt);
      }
    }
    if (this.pulseTime > 0) {
      this.pulseTime = Math.max(0, this.pulseTime - dt);
      const s = 1.0 + Math.sin((this.pulseTime / 0.65) * Math.PI) * 0.035;
      this.activeGroup.scale.setScalar(s);
    } else if (this.activeGroup.scale.x !== 1) {
      this.activeGroup.scale.setScalar(1);
    }

    this.controls.update();
    this.renderer.render(this.scene, this.camera);
  }

  dispose() {
    this.disposed = true;
    cancelAnimationFrame(this._raf);
    this.resizeObserver.disconnect();
    this._clearActiveGroup();
    for (const m of Object.values(this.mats)) m.dispose();
    this.fr4Tex.dispose();
    this.coreTex.dispose();
    this.ptfTex.dispose();
    this.nicrTex.dispose();
    this.graniteTex.dispose();
    this.brushedSteelTex.dispose();
    this.envTex.dispose();
    this.controls.dispose();
    this.renderer.dispose();
    if (this.renderer.domElement && this.renderer.domElement.parentNode) {
      this.renderer.domElement.parentNode.removeChild(this.renderer.domElement);
    }
  }
}
