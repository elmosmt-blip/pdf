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

    const rimLight = new THREE.DirectionalLight('#5ec8ff', 0.85);
    rimLight.position.set(-7, 5, -6);
    this.scene.add(rimLight);

    const copperFill = new THREE.DirectionalLight('#ffaa66', 0.45);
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
        color: '#207543',
        roughness: 0.38,
        metalness: 0.05,
        clearcoat: 0.45,
        clearcoatRoughness: 0.25,
      }),
      fr4Core: new THREE.MeshStandardMaterial({
        map: this.coreTex,
        color: '#7c8c4c',
        roughness: 0.65,
        metalness: 0.02,
      }),
      prepreg: new THREE.MeshStandardMaterial({
        color: '#a8b068',
        roughness: 0.55,
        metalness: 0.02,
        transparent: true,
        opacity: 0.88,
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
        color: '#1e66e5',
        roughness: 0.3,
        metalness: 0.6,
      }),
      ptfOverlap: new THREE.MeshStandardMaterial({
        color: '#b87042',
        roughness: 0.4,
        metalness: 0.55,
      }),
      ptfResistor: new THREE.MeshStandardMaterial({
        color: '#b6bcc4',
        roughness: 0.65,
        metalness: 0.15,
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
              if (m.map && m.map !== this.fr4Tex && m.map !== this.coreTex) m.map.dispose();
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
      'embedded-resistors': () => this._buildEmbeddedResistors(inputs, result),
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
  // 14. Embedded Resistors — IPC-2316 Rectangular & Annular Ring Geometry
  // ==========================================================================
  _buildEmbeddedResistors(inputs, res) {
    // PCB FR-4 Carrier
    this._addMesh(new THREE.BoxGeometry(6.8, 0.42, 4.2), this.mats.fr4Mask, [0, -0.22, 0]);

    const currentDots = [];
    const dotMat = new THREE.MeshBasicMaterial({ color: '#fde047' });

    if (res.processType === 'Embedded Annular Resistor') {
      const rOut = Math.min(1.85, Math.max(0.7, (res.outerDiamMils || 100) * 0.017));
      const rIn = Math.max(0.25, Math.min(rOut - 0.35, (res.innerDiamMils || 40) * 0.017));
      const mkRing = (ri, ro, h, mat, y) => {
        const sh = new THREE.Shape();
        sh.absarc(0, 0, ro, 0, Math.PI * 2, false);
        const hp = new THREE.Path();
        hp.absarc(0, 0, ri, 0, Math.PI * 2, true);
        sh.holes.push(hp);
        const g = new THREE.ExtrudeGeometry(sh, { depth: h, bevelEnabled: false, curveSegments: 40 });
        g.rotateX(-Math.PI / 2);
        g.translate(0, y, 0);
        return this._addMesh(g, mat, [0, 0, 0]);
      };
      // Outer blue copper contact ring, overlap ring, grey annular resistor, inner overlap, inner contact
      mkRing(rOut + 0.12, rOut + 0.45, 0.12, this.mats.ptfBlue, 0);
      mkRing(rOut - 0.08, rOut + 0.14, 0.14, this.mats.ptfOverlap, 0);
      mkRing(rIn + 0.08, rOut - 0.08, 0.11, this.mats.ptfResistor, 0);
      mkRing(rIn - 0.08, rIn + 0.1, 0.14, this.mats.ptfOverlap, 0);
      mkRing(0.08, rIn - 0.06, 0.12, this.mats.ptfBlue, 0);

      for (let i = 0; i < 12; i++) {
        const ang = (i / 12) * Math.PI * 2;
        const d = this._addMesh(new THREE.SphereGeometry(0.055, 8, 8), dotMat, [0, 0.16, 0], [0, 0, 0], false);
        currentDots.push({ mesh: d, ang, rIn, rOut, annular: true, phase: (i % 3) / 3 });
      }
    } else {
      // Additive screened or Subtractive NiCr rectangular geometry (matching Screenshot 6!)
      const lVis = Math.min(4.2, Math.max(1.2, (res.lengthMils || 100) * 0.032));
      const wVis = Math.min(2.6, Math.max(0.6, (res.widthMils || 50) * 0.034));
      const overlap = 0.34;
      const contactW = 0.55;

      // Grey resistive body
      this._addMesh(new THREE.BoxGeometry(lVis, 0.11, wVis), this.mats.ptfResistor, [0, 0.055, 0]);
      // Copper-brown overlap strips at both ends
      this._addMesh(new THREE.BoxGeometry(overlap, 0.14, wVis + 0.02), this.mats.ptfOverlap, [-lVis / 2 + overlap / 2, 0.07, 0]);
      this._addMesh(new THREE.BoxGeometry(overlap, 0.14, wVis + 0.02), this.mats.ptfOverlap, [lVis / 2 - overlap / 2, 0.07, 0]);
      // Blue copper contact areas
      this._addMesh(new THREE.BoxGeometry(contactW, 0.13, wVis + 0.55), this.mats.ptfBlue, [-lVis / 2 - contactW / 2 + 0.02, 0.065, 0]);
      this._addMesh(new THREE.BoxGeometry(contactW, 0.13, wVis + 0.55), this.mats.ptfBlue, [lVis / 2 + contactW / 2 - 0.02, 0.065, 0]);

      for (let i = 0; i < 15; i++) {
        const lane = ((i % 3) - 1) * (wVis * 0.3);
        const d = this._addMesh(new THREE.SphereGeometry(0.055, 8, 8), dotMat, [0, 0.16, lane], [0, 0, 0], false);
        currentDots.push({ mesh: d, lVis, lane, annular: false, phase: Math.floor(i / 3) / 5 });
      }
    }

    this.animators.push((t) => {
      for (const c of currentDots) {
        const u = (t * 0.55 + c.phase) % 1.0;
        if (c.annular) {
          const r = c.rIn + u * (c.rOut - c.rIn);
          c.mesh.position.set(Math.cos(c.ang) * r, 0.16, Math.sin(c.ang) * r);
        } else {
          c.mesh.position.set(-c.lVis / 2 + u * c.lVis, 0.16, c.lane);
        }
      }
    });

    return { pos: [3.2, 4.4, 4.8], target: [0, 0.1, 0] };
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
  // 19. Conversion Calculator — Interactive 3D Vernier Caliper & Reference Cube
  // ==========================================================================
  _buildConversion(inputs, res) {
    const cat = res.category || 'length';
    // Caliper fixed main scale beam
    this._addMesh(new THREE.BoxGeometry(7.2, 0.38, 0.16), this.mats.steel, [0.4, 0.5, -0.35]);
    // Fixed left jaw
    this._addMesh(new THREE.BoxGeometry(0.32, 1.85, 0.2), this.mats.steel, [-3.04, -0.22, -0.35]);

    // Scale tick marks along caliper beam
    for (let i = 0; i <= 24; i++) {
      const x = -2.8 + (i / 24) * 6.4;
      this._addMesh(
        new THREE.BoxGeometry(0.02, i % 5 === 0 ? 0.18 : 0.1, 0.02),
        this.mats.icEpoxy,
        [x, 0.42, -0.26],
        [0, 0, 0],
        false
      );
    }

    // Dynamic jaw opening based on active conversion category
    let openDist = 2.0;
    if (cat === 'length') openDist = Math.min(4.8, Math.max(0.45, Math.log10(Math.max(res.length.mils, 1) + 1) * 1.45));
    else if (cat === 'copper') openDist = Math.min(4.5, Math.max(0.45, res.copper.oz * 0.9));
    else if (cat === 'awg') openDist = Math.min(4.5, Math.max(0.35, res.awg.diamMm * 0.85));
    else if (cat === 'temperature') openDist = Math.min(4.8, Math.max(0.5, ((res.temperature.C + 40) / 180) * 4.2));
    else if (cat === 'rfPower') openDist = Math.min(4.8, Math.max(0.5, ((res.rfPower.dBm + 40) / 80) * 4.2));
    else openDist = Math.min(4.8, Math.max(0.5, Math.log10(Math.max(res.area.sqMils, 1) + 1) * 1.1));

    const jawX = -2.88 + openDist;
    // Sliding Vernier Jaw + Digital Readout Housing
    const sliderGroup = new THREE.Group();
    sliderGroup.position.set(jawX, 0, -0.35);
    const jaw = new THREE.Mesh(new THREE.BoxGeometry(0.32, 1.85, 0.22), this.mats.steel);
    jaw.position.set(0.16, -0.22, 0);
    const housing = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.72, 0.28), this.mats.icEpoxy);
    housing.position.set(0.75, 0.52, 0.04);
    const lcd = new THREE.Mesh(
      new THREE.BoxGeometry(1.15, 0.36, 0.02),
      new THREE.MeshBasicMaterial({ color: '#34d399' })
    );
    lcd.position.set(0.75, 0.52, 0.19);
    sliderGroup.add(jaw, housing, lcd);
    this.activeGroup.add(sliderGroup);

    // Measured specimen gripped cleanly between jaws!
    const midX = -2.88 + openDist / 2;
    let specimen;
    if (cat === 'awg') {
      specimen = this._addMesh(
        new THREE.CylinderGeometry(openDist / 2, openDist / 2, 2.2, 32),
        this.mats.copper,
        [midX, -0.45, 0.2],
        [Math.PI / 2, 0, 0]
      );
    } else if (cat === 'temperature') {
      const hot = Math.min(1, Math.max(0, (res.temperature.C - 0) / 150));
      const tMat = new THREE.MeshStandardMaterial({
        color: new THREE.Color().setHSL(0.62 - hot * 0.62, 0.85, 0.52),
        emissive: new THREE.Color().setHSL(0.62 - hot * 0.62, 0.9, 0.35),
        emissiveIntensity: 0.45,
        roughness: 0.3,
      });
      specimen = this._addMesh(new THREE.BoxGeometry(openDist, 1.0, 1.0), tMat, [midX, -0.45, 0.1]);
    } else {
      specimen = this._addMesh(
        new THREE.BoxGeometry(openDist, Math.min(1.2, Math.max(0.45, openDist * 0.5)), 1.0),
        cat === 'copper' ? this.mats.copper : this.mats.gold,
        [midX, -0.45, 0.1]
      );
    }

    this.animators.push((t) => {
      specimen.position.y = -0.45 + Math.sin(t * 2.2) * 0.04;
    });

    return { pos: [2.2, 2.6, 7.6], target: [0, 0.05, 0] };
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
    this.envTex.dispose();
    this.controls.dispose();
    this.renderer.dispose();
    if (this.renderer.domElement && this.renderer.domElement.parentNode) {
      this.renderer.domElement.parentNode.removeChild(this.renderer.domElement);
    }
  }
}
