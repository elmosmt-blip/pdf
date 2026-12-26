// SMTinsider PCB Thermal Management — 3D Studio PBR + FLIR Cutaway Raymarcher
// Zero external deps; C++17 + OpenMP; analytic ray-AABB (zero shadow ring artifacts!).
// Modes:
//   ./render_3d preview <outdir>   -> 6 full-res 1280x720 inspection PPMs + UI viewport still
//   ./render_3d scene1             -> 255 raw RGB24 frames (8.50s @ 30fps) to stdout
//   ./render_3d scene4             -> 549 raw RGB24 frames (18.30s @ 30fps) to stdout

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>
#include <omp.h>

static constexpr int W = 1280;
static constexpr int H = 720;
static constexpr int FPS = 30;
static constexpr float PI = 3.14159265359f;

struct V3 {
  float x, y, z;
  V3() : x(0), y(0), z(0) {}
  V3(float a, float b, float c) : x(a), y(b), z(c) {}
  V3 operator+(const V3& o) const { return {x + o.x, y + o.y, z + o.z}; }
  V3 operator-(const V3& o) const { return {x - o.x, y - o.y, z - o.z}; }
  V3 operator*(float s) const { return {x * s, y * s, z * s}; }
  V3 operator*(const V3& o) const { return {x * o.x, y * o.y, z * o.z}; }
  V3 operator-() const { return {-x, -y, -z}; }
};

static inline float clampf(float x, float a, float b) { return x < a ? a : (x > b ? b : x); }
static inline float lerpf(float a, float b, float t) { return a + (b - a) * t; }
static inline V3 lerpv(const V3& a, const V3& b, float t) { return a + (b - a) * t; }
static inline float dot(const V3& a, const V3& b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline V3 cross(const V3& a, const V3& b) {
  return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}
static inline float len(const V3& v) { return std::sqrt(dot(v, v)); }
static inline V3 norm(const V3& v) { float l = len(v); return l > 1e-8f ? v * (1.f / l) : V3(0, 1, 0); }
static inline float ss(float a, float b, float x) {
  float t = clampf((x - a) / (b - a), 0.f, 1.f);
  return t * t * (3.f - 2.f * t);
}
static inline float smoother(float a, float b, float x) {
  float t = clampf((x - a) / (b - a), 0.f, 1.f);
  return t * t * t * (t * (t * 6.f - 15.f) + 10.f);
}

// Smooth 2D/3D value noise for subtle convection plumes
static inline float hash12(float x, float y) {
  float h = std::sin(x * 127.1f + y * 311.7f) * 43758.5453f;
  return h - std::floor(h);
}
static float vnoise2(float x, float y) {
  float ix = std::floor(x), iy = std::floor(y);
  float fx = x - ix, fy = y - iy;
  float ux = fx * fx * (3.f - 2.f * fx);
  float uy = fy * fy * (3.f - 2.f * fy);
  float a = hash12(ix, iy), b = hash12(ix + 1.f, iy);
  float c = hash12(ix, iy + 1.f), d = hash12(ix + 1.f, iy + 1.f);
  return lerpf(lerpf(a, b, ux), lerpf(c, d, ux), uy);
}

// SDF primitives
static inline float sdBox(const V3& p, const V3& b) {
  V3 q = {std::fabs(p.x) - b.x, std::fabs(p.y) - b.y, std::fabs(p.z) - b.z};
  V3 qp = {std::max(q.x, 0.f), std::max(q.y, 0.f), std::max(q.z, 0.f)};
  return len(qp) + std::min(std::max(q.x, std::max(q.y, q.z)), 0.f);
}
static inline float sdRoundBox(const V3& p, const V3& b, float r) {
  return sdBox(p, {b.x - r, b.y - r, b.z - r}) - r;
}
static inline float sdCylY(const V3& p, float r, float hy) {
  float dx = std::sqrt(p.x * p.x + p.z * p.z) - r;
  float dy = std::fabs(p.y) - hy;
  return std::min(std::max(dx, dy), 0.f) +
         std::sqrt(std::max(dx, 0.f) * std::max(dx, 0.f) + std::max(dy, 0.f) * std::max(dy, 0.f));
}
static inline float sdTubeY(const V3& p, float rOuter, float rInner, float hy) {
  float rad = std::sqrt(p.x * p.x + p.z * p.z);
  float dr = std::max(rad - rOuter, rInner - rad);
  float dy = std::fabs(p.y) - hy;
  return std::min(std::max(dr, dy), 0.f) +
         std::sqrt(std::max(dr, 0.f) * std::max(dr, 0.f) + std::max(dy, 0.f) * std::max(dy, 0.f));
}

// Analytic Ray-AABB intersection (strictly outside mapScene!)
static inline bool intersectAABB(const V3& ro, const V3& rd, const V3& bmin, const V3& bmax,
                                 float& t0, float& t1) {
  float tmin = 0.001f, tmax = 40.f;
  for (int i = 0; i < 3; i++) {
    float o = (i == 0 ? ro.x : (i == 1 ? ro.y : ro.z));
    float d = (i == 0 ? rd.x : (i == 1 ? rd.y : rd.z));
    float mn = (i == 0 ? bmin.x : (i == 1 ? bmin.y : bmin.z));
    float mx = (i == 0 ? bmax.x : (i == 1 ? bmax.y : bmax.z));
    if (std::fabs(d) < 1e-7f) {
      if (o < mn || o > mx) return false;
    } else {
      float inv = 1.f / d;
      float a = (mn - o) * inv, b = (mx - o) * inv;
      if (a > b) std::swap(a, b);
      tmin = std::max(tmin, a);
      tmax = std::min(tmax, b);
      if (tmin > tmax) return false;
    }
  }
  t0 = tmin;
  t1 = tmax;
  return true;
}

// Rich, saturated FLIR Thermal Colormap (22C .. 125C mapped to u in [0..1] — never washes out to white!)
static V3 flirIronbow(float u) {
  u = clampf(u, 0.f, 1.f);
  static const V3 stops[7] = {
      {0.03f, 0.08f, 0.34f}, // 0.00: 22C cool ambient corner
      {0.02f, 0.34f, 0.72f}, // 0.17: 38C cool blue edge
      {0.00f, 0.66f, 0.68f}, // 0.33: 54C cyan-teal board
      {0.10f, 0.76f, 0.32f}, // 0.50: 64C emerald-green spreader
      {0.96f, 0.64f, 0.02f}, // 0.67: 78C amber copper pad
      {0.96f, 0.25f, 0.02f}, // 0.84: 91C blazing orange-red die
      {0.88f, 0.05f, 0.06f}, // 1.00: >115C deep crimson overheat
  };
  float x = u * 6.f;
  int i = std::min(5, (int)x);
  return lerpv(stops[i], stops[i + 1], x - i);
}

// Geometry constants — 4-layer FR-4 PCB + QFN-32 + 4x4 Thermal Via Array + Al Heatsink
static constexpr float PCB_HX = 1.72f;
static constexpr float PCB_HY = 0.18f; // Total thickness 0.36 (y in [-0.18, +0.18])
static constexpr float PCB_HZ = 1.32f;
static constexpr float PCB_TOP = PCB_HY;
static constexpr float PAD_TOP = PCB_TOP + 0.018f;
static constexpr float QFN_H = 0.185f;
static constexpr float QFN_HW = 0.44f;
static constexpr float VIA_PITCH = 0.135f; // 4x4 grid spanning [-0.2025, +0.2025]

struct SceneParams {
  int mode;            // 1 = Scene 1 overheating hook, 4 = Scene 4 3D Thermal Studio Cutaway, 5 = UI viewport still
  float t;             // local scene time (s)
  float cutZ;          // cutaway plane Z (> 1.45 = disabled; 0.03 = sliced right through center row of vias & die!)
  float flirMix;       // 0 = physical PCB materials, 1 = full FLIR heatmap
  float overheatGlow;  // >0 for Scene 1 red/orange TJ>115C warning hotspot
  float heatsinkY;     // vertical lift offset of aluminum fin heatsink (0 = seated on QFN, >2.5 = exited)
  float heatsinkVis;   // 1 = present, 0 = hidden
  float plumeAmp;      // rising thermal plume intensity
  float airflowAmp;    // forced-air 2 m/s streamline intensity
  float viaPulse;      // animated downward copper heat-flow pulse inside vias
  V3 camPos, camTarget;
  float fovDeg;
};

struct Hit {
  float d;
  int mat;
  // Materials:
  // 1 = FR-4 fiberglass core (outer edge & cutaway interior)
  // 2 = Top/bottom solder mask (physical emerald or FLIR mapped)
  // 3 = Copper layer / internal ground planes / exposed pad (1oz Cu)
  // 4 = ENIG gold QFN perimeter pads & traces
  // 5 = QFN-32 black epoxy package body
  // 6 = Silicon die inside QFN cutaway (blazing hotspot!)
  // 7 = Solder / TIM bond interface layer
  // 8 = 16 Plated copper thermal via barrels
  // 9 = Extruded brushed aluminum heatsink (Al fins)
  // 10 = SMD ceramic capacitor / silver lead
  // 11 = Studio floor plane
};

static inline void takeMin(Hit& h, float d, int m) {
  if (d < h.d) { h.d = d; h.mat = m; }
}

// Smooth physical 3D temperature field T_norm in [0..1] (0=22C, 0.45=60.4C, 0.70=80.3C, 0.86=90.8C, 1.0=120C)
static float evalTempNorm(const V3& p, const SceneParams& s) {
  float rXZ = std::sqrt(p.x * p.x + p.z * p.z);
  if (s.mode == 1) {
    // Scene 1: Overheating QFN-32 (TJ > 115C!) — vivid crimson/orange core, steep dropoff on bare FR-4
    float dieSpot = std::exp(-(rXZ * rXZ) * 4.2f) * ss(-0.12f, 0.32f, p.y);
    float halo = std::exp(-(rXZ * rXZ) * 1.35f) * 0.58f;
    return clampf(0.06f + dieSpot * 0.92f + halo * 0.38f, 0.f, 1.f);
  }
  // Scene 4 / UI Still: Full rich FLIR range across PCB (90.8C crimson-orange center -> 60.4C amber/green -> 22C deep blue edge!)
  float viaCore = std::exp(-(rXZ * rXZ) * 2.8f);
  float spreader = std::exp(-(rXZ * rXZ) * 0.58f);
  float yFactor = clampf((p.y + PCB_HY) / (QFN_H + 2.f * PCB_HY), 0.f, 1.f);
  float tBase = 0.02f + spreader * 0.56f + viaCore * (0.24f + 0.16f * yFactor);
  if (p.y < -0.06f) tBase += viaCore * 0.10f;
  return clampf(tBase, 0.01f, 0.94f);
}

static Hit mapScene(const V3& p, const SceneParams& s) {
  Hit h = {1e5f, 0};
  const float cutPlane = p.z - s.cutZ; // >0 is clipped away in cutaway!

  // 1. 4-Layer FR-4 PCB Core + Solder Mask + Internal Copper Planes
  {
    float dBoard = sdRoundBox(p, {PCB_HX, PCB_HY, PCB_HZ}, 0.012f);
    float dBoardCut = std::max(dBoard, cutPlane);
    int bMat = 1;
    // Detect top/bottom solder mask skin vs FR-4 cutaway face vs 4 internal copper layers!
    bool onCutFace = (cutPlane > dBoard - 0.008f) && (s.cutZ < PCB_HZ - 0.01f);
    if (onCutFace) {
      // Razor-crisp 4-layer stackup visible on cutaway wall!
      if (std::fabs(p.y - (PCB_HY - 0.010f)) < 0.012f ||
          std::fabs(p.y - 0.048f) < 0.011f ||
          std::fabs(p.y + 0.052f) < 0.011f ||
          std::fabs(p.y + (PCB_HY - 0.010f)) < 0.012f) {
        bMat = 3; // Bright 1oz copper planes!
      } else {
        bMat = 1; // Olive-tan FR-4 fiberglass core
      }
    } else if (std::fabs(p.y) > PCB_HY - 0.014f) {
      bMat = 2; // Top & bottom solder mask (or FLIR map)
    } else {
      // Outer perimeter edges show 4 copper layers subtly too
      if (std::fabs(p.y - 0.048f) < 0.009f || std::fabs(p.y + 0.052f) < 0.009f) bMat = 3;
      else bMat = 1;
    }

    // Carve clean cylindrical holes for the 16 thermal vias (matching exact 4x4 grid!)
    if (std::fabs(p.x) < 0.34f && std::fabs(p.z) < 0.34f && std::fabs(p.y) < PCB_HY + 0.03f) {
      float gx = p.x - VIA_PITCH * clampf(std::round((p.x + 0.5f * VIA_PITCH) / VIA_PITCH) - 0.5f, -1.5f, 1.5f);
      float gz = p.z - VIA_PITCH * clampf(std::round((p.z + 0.5f * VIA_PITCH) / VIA_PITCH) - 0.5f, -1.5f, 1.5f);
      float dHole = std::sqrt(gx * gx + gz * gz) - 0.044f;
      dBoardCut = std::max(dBoardCut, -dHole);
    }
    takeMin(h, dBoardCut, bMat);
  }

  // 2. 4x4 = 16 Plated Copper Thermal Vias — sliced FLUSH through centerline so hollow plated U-channels shine inside FR-4!
  if (std::fabs(p.x) < 0.42f && std::fabs(p.z) < 0.42f && std::fabs(p.y) < PCB_HY + 0.08f) {
    float cx = VIA_PITCH * clampf(std::round((p.x + 0.5f * VIA_PITCH) / VIA_PITCH) - 0.5f, -1.5f, 1.5f);
    float cz = VIA_PITCH * clampf(std::round((p.z + 0.5f * VIA_PITCH) / VIA_PITCH) - 0.5f, -1.5f, 1.5f);
    V3 vp = {p.x - cx, p.y, p.z - cz};
    float dBarrel = sdTubeY(vp, 0.045f, 0.024f, PCB_HY + 0.010f);
    float dRingT = sdTubeY(vp - V3(0, PCB_HY + 0.008f, 0), 0.056f, 0.024f, 0.008f);
    float dRingB = sdTubeY(vp - V3(0, -PCB_HY - 0.008f, 0), 0.056f, 0.024f, 0.008f);
    float dVia = std::min(dBarrel, std::min(dRingT, dRingB));
    dVia = std::max(dVia, cutPlane - 0.003f); // Crisp flush cutaway section revealing dark hollow drill & plated copper walls!
    takeMin(h, dVia, 8);
  }

  // 3. Exposed Copper Thermal Pad (under QFN) + TIM/Solder Bond Layer
  {
    float dExpPad = std::max(sdBox(p - V3(0, PCB_TOP + 0.009f, 0), {0.30f, 0.009f, 0.30f}), cutPlane);
    takeMin(h, dExpPad, 3);
    float dTim = std::max(sdBox(p - V3(0, PCB_TOP + 0.024f, 0), {0.28f, 0.008f, 0.28f}), cutPlane);
    takeMin(h, dTim, 7);
  }

  // 4. ENIG Gold QFN-32 Perimeter Pads (8 per side = 32 pads!) + Fanout Traces + 0402 Decoupling Caps
  if (p.y > PCB_TOP - 0.02f && p.y < PCB_TOP + 0.14f) {
    // 8 pads on left/right edges (x = +-0.50, z in [-0.315..+0.315])
    {
      float sx = std::fabs(p.x) - 0.51f;
      float kz = clampf(std::round((p.z + 0.045f) / 0.09f) - 0.5f, -3.5f, 3.5f);
      float lz = p.z - kz * 0.09f;
      float dPadX = std::max(sdBox({sx, p.y - (PCB_TOP + 0.008f), lz}, {0.095f, 0.008f, 0.024f}), cutPlane);
      takeMin(h, dPadX, 4);
      // Fanout trace extending outward
      float dTrX = std::max(sdBox({std::fabs(p.x) - 0.85f, p.y - (PCB_TOP + 0.005f), lz}, {0.26f, 0.005f, 0.011f}), cutPlane);
      takeMin(h, dTrX, 4);
    }
    // 8 pads on front/back edges (z = +-0.50, x in [-0.315..+0.315])
    {
      float sz = std::fabs(p.z) - 0.51f;
      float kx = clampf(std::round((p.x + 0.045f) / 0.09f) - 0.5f, -3.5f, 3.5f);
      float lx = p.x - kx * 0.09f;
      float dPadZ = std::max(sdBox({lx, p.y - (PCB_TOP + 0.008f), sz}, {0.024f, 0.008f, 0.095f}), cutPlane);
      takeMin(h, dPadZ, 4);
    }
    // 4 miniature 0402 SMD decoupling capacitors around QFN corners
    const float capPos[4][2] = {{-1.05f, -0.68f}, {1.05f, -0.68f}, {-1.05f, 0.68f}, {1.05f, 0.68f}};
    for (int i = 0; i < 4; i++) {
      V3 cp = p - V3(capPos[i][0], PCB_TOP + 0.045f, capPos[i][1]);
      float dCap = std::max(sdRoundBox(cp, {0.11f, 0.042f, 0.055f}, 0.008f), cutPlane);
      int cMat = (std::fabs(cp.x) > 0.072f) ? 10 : 3;
      takeMin(h, dCap, cMat);
    }
  }

  // 5. QFN-32 Package Body + Internal Glowing Silicon Die (exposed cleanly on cutaway!)
  {
    V3 qp = p - V3(0, PAD_TOP + QFN_H * 0.5f + 0.012f, 0);
    float dPkg = sdRoundBox(qp, {QFN_HW, QFN_H * 0.5f, QFN_HW}, 0.018f);
    // Internal silicon die right inside QFN center!
    V3 dp = p - V3(0, PAD_TOP + 0.078f, 0);
    float dDie = sdRoundBox(dp, {0.23f, 0.036f, 0.23f}, 0.006f);
    if (s.cutZ < QFN_HW) {
      // Hollow out die cavity slightly on cutaway wall so blazing silicon die pops out cleanly!
      float dPkgCut = std::max(dPkg, cutPlane);
      float dDieCut = std::max(dDie, cutPlane - 0.006f);
      if (dDieCut < dPkgCut + 0.004f) {
        takeMin(h, dDieCut, 6);
      } else {
        takeMin(h, dPkgCut, 5);
      }
    } else {
      takeMin(h, dPkg, 5);
    }
  }

  // 6. Extruded Brushed Aluminum Heatsink (5 fins) — Scene 4 intro & UI viewport still
  if (s.heatsinkVis > 0.05f && s.heatsinkY < 2.2f) {
    float hsBaseY = PAD_TOP + QFN_H + 0.025f + s.heatsinkY;
    V3 hp = p - V3(0, hsBaseY, 0);
    float dBase = sdRoundBox(hp - V3(0, 0.035f, 0), {0.52f, 0.035f, 0.52f}, 0.008f);
    // 5 parallel extruded fins along Z!
    float fx = clampf(std::round(hp.x / 0.20f) * 0.20f, -0.40f, 0.40f);
    float dFins = sdRoundBox({hp.x - fx, hp.y - 0.22f, hp.z}, {0.032f, 0.19f, 0.50f}, 0.006f);
    float dHs = std::min(dBase, dFins);
    if (s.cutZ < 0.55f) dHs = std::max(dHs, cutPlane);
    takeMin(h, dHs, 9);
  }

  return h;
}

static V3 calcNormal(const V3& p, const SceneParams& s) {
  const float e = 0.0014f;
  V3 n = {
      mapScene({p.x + e, p.y - e, p.z - e}, s).d - mapScene({p.x - e, p.y + e, p.z + e}, s).d,
      mapScene({p.x - e, p.y + e, p.z - e}, s).d - mapScene({p.x + e, p.y - e, p.z + e}, s).d,
      mapScene({p.x - e, p.y - e, p.z + e}, s).d - mapScene({p.x + e, p.y + e, p.z - e}, s).d,
  };
  float d0 = mapScene({p.x + e, p.y + e, p.z + e}, s).d;
  float d1 = mapScene({p.x - e, p.y - e, p.z - e}, s).d;
  // Standard tetrahedron gradient
  V3 g = V3(1, -1, -1) * mapScene({p.x + e, p.y - e, p.z - e}, s).d +
         V3(-1, -1, 1) * mapScene({p.x - e, p.y - e, p.z + e}, s).d +
         V3(-1, 1, -1) * mapScene({p.x - e, p.y + e, p.z - e}, s).d +
         V3(1, 1, 1) * d0;
  (void)n; (void)d1;
  return norm(g);
}

// Clean iq soft shadow strictly over real scene SDF (NO AABB inside mapScene!)
static float calcShadow(const V3& ro, const V3& rd, float mint, float maxt, float k, const SceneParams& s) {
  float res = 1.f;
  float t = mint;
  float ph = 1e10f;
  for (int i = 0; i < 24; i++) {
    V3 p = ro + rd * t;
    if (p.y > 2.6f || std::fabs(p.x) > 2.6f || std::fabs(p.z) > 2.2f) break;
    float h = mapScene(p, s).d;
    if (h < 0.0012f) return 0.f;
    float y = h * h / (2.f * ph);
    float d = std::sqrt(std::max(0.f, h * h - y * y));
    res = std::min(res, k * d / std::max(0.001f, t - y));
    ph = h;
    t += clampf(h, 0.025f, 0.28f);
    if (t > maxt) break;
  }
  return clampf(res, 0.f, 1.f);
}

static float calcAO(const V3& p, const V3& n, const SceneParams& s) {
  float occ = 0.f, sca = 1.f;
  for (int i = 1; i <= 3; i++) {
    float h = 0.028f + 0.065f * i;
    float d = mapScene(p + n * h, s).d;
    occ += (h - d) * sca;
    sca *= 0.62f;
  }
  return clampf(1.f - 2.2f * occ, 0.22f, 1.f);
}

// Volumetric rising convective thermal plumes + horizontal cyan forced-air streamlines (2 m/s)
static V3 evalVolumetrics(const V3& ro, const V3& rd, float tMax, const SceneParams& s) {
  V3 acc(0, 0, 0);
  if (s.plumeAmp <= 0.01f && s.airflowAmp <= 0.01f) return acc;

  float t0, t1;
  if (!intersectAABB(ro, rd, {-1.95f, PCB_TOP - 0.05f, -1.45f}, {1.95f, 1.85f, 1.45f}, t0, t1))
    return acc;
  t1 = std::min(t1, tMax);
  if (t1 <= t0 + 0.01f) return acc;

  const int N = 22;
  float dt = (t1 - t0) / N;
  for (int i = 0; i < N; i++) {
    float tm = t0 + (i + 0.5f) * dt;
    V3 p = ro + rd * tm;

    // 1. Rising thermal convection plume above hot QFN die
    if (s.plumeAmp > 0.01f && p.y > PCB_TOP + 0.14f && p.y < 1.55f) {
      float hRel = (p.y - (PCB_TOP + 0.14f)) / 1.38f;
      float rXZ = std::sqrt(p.x * p.x + p.z * p.z);
      float radius = 0.28f + hRel * 0.36f;
      if (rXZ < radius * 1.6f) {
        float radial = std::exp(-(rXZ * rXZ) / (radius * radius));
        float turb = vnoise2(p.x * 4.2f + std::sin(p.y * 4.f - s.t * 2.5f) * 0.45f,
                             p.y * 3.5f - s.t * 3.4f);
        float turb2 = vnoise2(p.z * 4.4f + 3.1f, p.y * 4.2f - s.t * 4.2f);
        float dens = radial * (1.f - hRel) * ss(0.f, 0.18f, hRel) * (0.28f + 0.90f * turb * turb2);
        V3 plumeCol = lerpv({0.98f, 0.28f, 0.03f}, {1.0f, 0.64f, 0.06f}, (1.f - hRel) * 0.7f);
        if (s.mode == 1) plumeCol = lerpv({0.95f, 0.08f, 0.03f}, {1.0f, 0.38f, 0.03f}, 1.f - hRel);
        acc = acc + plumeCol * (dens * s.plumeAmp * dt * 0.68f);
      }
    }

    // 2. Crisp horizontal cyan forced-air streamlines (2 m/s, left -> right across QFN & PCB)
    if (s.airflowAmp > 0.01f && p.y > PCB_TOP + 0.12f && p.y < 1.05f && std::fabs(p.x) < 1.85f) {
      static const float zLanes[4] = {-0.70f, -0.22f, 0.22f, 0.70f};
      for (int k = 0; k < 4; k++) {
        float dz = p.z - zLanes[k];
        if (std::fabs(dz) > 0.10f) continue;
        float bump = 0.22f * std::exp(-(p.x * p.x) * 2.2f) * std::exp(-(zLanes[k] * zLanes[k]) * 1.8f);
        float yRibbon = PCB_TOP + 0.28f + 0.14f * (k % 2) + bump + 0.025f * std::sin(p.x * 3.5f - s.t * 4.5f + k);
        float dy = p.y - yRibbon;
        float d2 = dy * dy * 1.8f + dz * dz;
        if (d2 < 0.010f) {
          float core = std::exp(-d2 / 0.0011f);
          float streak = std::pow(0.5f + 0.5f * std::sin(p.x * 5.2f - s.t * 9.0f + k * 1.7f), 3.f);
          float edgeFade = ss(1.85f, 1.25f, std::fabs(p.x));
          V3 airCol = lerpv({0.00f, 0.78f, 0.98f}, {0.42f, 0.96f, 1.0f}, streak);
          acc = acc + airCol * (core * (0.26f + 0.95f * streak) * edgeFade * s.airflowAmp * dt * 1.35f);
        }
      }
    }
  }
  return acc;
}

static inline V3 acesFilm(const V3& x) {
  auto f = [](float v) {
    v = std::max(0.f, v);
    return clampf((v * (2.51f * v + 0.03f)) / (v * (2.43f * v + 0.59f) + 0.14f), 0.f, 1.f);
  };
  return {f(x.x), f(x.y), f(x.z)};
}

static V3 shadeBackdrop(const V3& ro, const V3& rd, const SceneParams& s) {
  float gy = clampf(rd.y * 1.3f + 0.38f, 0.f, 1.f);
  V3 sky = lerpv({0.045f, 0.072f, 0.118f}, {0.022f, 0.038f, 0.068f}, gy);
  // Subtle floor plane at y = -0.38 with CAD radial grid & real soft PCB drop shadow!
  if (rd.y < -0.005f) {
    float tf = (-0.38f - ro.y) / rd.y;
    if (tf > 0.f && tf < 35.f) {
      V3 fp = ro + rd * tf;
      float r = std::sqrt(fp.x * fp.x + fp.z * fp.z);
      float fade = std::exp(-r * 0.18f);
      // Clean subtle CAD grid
      float gx = std::fabs(fp.x - std::round(fp.x * 2.f) * 0.5f);
      float gz = std::fabs(fp.z - std::round(fp.z * 2.f) * 0.5f);
      float line = (1.f - ss(0.004f, 0.014f, std::min(gx, gz))) * 0.22f * fade;
      // Soft ambient drop shadow right beneath PCB footprint
      float shBox = sdBox({fp.x, 0.f, fp.z}, {PCB_HX * 0.96f, 0.1f, PCB_HZ * 0.96f});
      float dropSh = 1.f - 0.58f * (1.f - ss(-0.08f, 0.48f, shBox));
      V3 floorCol = V3(0.038f, 0.060f, 0.098f) * dropSh + V3(0.08f, 0.26f, 0.36f) * line;
      sky = lerpv(sky, floorCol, fade);
    }
  }
  return sky;
}

static void renderFrame(const SceneParams& s, std::vector<uint8_t>& fb) {
  V3 fwd = norm(s.camTarget - s.camPos);
  V3 right = norm(cross(fwd, {0, 1, 0}));
  V3 up = cross(right, fwd);
  float focal = 0.5f * H / std::tan(s.fovDeg * 0.5f * PI / 180.f);

  const V3 keyDir = norm({0.58f, 0.78f, 0.44f});
  const V3 fillDir = norm({-0.75f, 0.45f, 0.42f});
  const V3 rimDir = norm({-0.25f, 0.52f, -0.82f});

  const V3 bmin = {-1.82f, -0.25f, -1.42f};
  const V3 bmax = {1.82f, 2.35f, 1.42f};

  #pragma omp parallel for schedule(dynamic, 8)
  for (int py = 0; py < H; py++) {
    for (int px = 0; px < W; px++) {
      float u = (px + 0.5f) - 0.5f * W;
      float v = 0.5f * H - (py + 0.5f);
      V3 rd = norm(fwd * focal + right * u + up * v);

      V3 col = shadeBackdrop(s.camPos, rd, s);
      float tHit = 35.f;
      int matHit = 0;
      V3 pHit;

      float t0, t1;
      if (intersectAABB(s.camPos, rd, bmin, bmax, t0, t1)) {
        float t = t0;
        for (int i = 0; i < 84; i++) {
          V3 p = s.camPos + rd * t;
          Hit h = mapScene(p, s);
          if (h.d < 0.0012f) {
            tHit = t;
            matHit = h.mat;
            pHit = p;
            break;
          }
          t += h.d * 0.92f;
          if (t > t1) break;
        }
      }

      if (matHit > 0) {
        V3 n = calcNormal(pHit, s);
        float ao = calcAO(pHit, n, s);
        float sh = calcShadow(pHit + n * 0.005f, keyDir, 0.015f, 3.6f, 10.f, s);
        float tNorm = evalTempNorm(pHit, s);
        V3 flirCol = flirIronbow(tNorm);

        V3 alb(0.5f, 0.5f, 0.5f);
        V3 emiss(0, 0, 0);
        float metal = 0.05f, rough = 0.45f;

        if (matHit == 1) {
          // FR-4 woven epoxy-glass laminate core
          float weave = 0.5f + 0.5f * std::sin(pHit.x * 55.f) * std::sin(pHit.y * 95.f + pHit.z * 55.f);
          alb = lerpv({0.34f, 0.38f, 0.22f}, {0.44f, 0.48f, 0.28f}, weave);
          if (s.flirMix > 0.01f) {
            alb = lerpv(alb, flirCol * 0.72f, s.flirMix * 0.36f);
          }
          rough = 0.62f;
        } else if (matHit == 2) {
          // Solder mask top/bottom (matte dark emerald physical -> rich FLIR heatmap)
          float weave = 0.5f + 0.5f * std::sin(pHit.x * 48.f) * std::sin(pHit.z * 48.f);
          V3 maskPhys = lerpv({0.03f, 0.20f, 0.145f}, {0.048f, 0.25f, 0.18f}, weave);
          if (s.mode == 1) {
            float hot = ss(0.28f, 0.88f, tNorm) * s.overheatGlow;
            alb = lerpv(maskPhys, flirCol, hot * 0.80f);
            emiss = flirCol * (hot * 0.32f);
          } else {
            alb = lerpv(maskPhys, flirCol, s.flirMix * 0.95f);
            if (s.flirMix > 0.3f) {
              float iso = std::fabs(std::sin(tNorm * 28.f));
              float line = (1.f - ss(0.0f, 0.055f, iso)) * 0.14f * s.flirMix;
              emiss = flirCol * (0.18f * s.flirMix) + V3(1, 1, 1) * line;
            }
          }
          rough = 0.36f;
        } else if (matHit == 3) {
          // 1oz Copper planes & exposed thermal pad (rich metallic reddish copper!)
          alb = {0.92f, 0.46f, 0.20f};
          if (s.flirMix > 0.1f) {
            alb = lerpv(alb, flirCol, s.flirMix * 0.22f);
            emiss = V3(0.95f, 0.38f, 0.10f) * (0.18f * s.flirMix * tNorm);
          }
          metal = 0.84f; rough = 0.24f;
        } else if (matHit == 4) {
          // ENIG gold pads & fanout traces (bright lustrous gold!)
          alb = {0.98f, 0.78f, 0.28f};
          metal = 0.76f; rough = 0.22f;
        } else if (matHit == 5) {
          // QFN-32 black matte epoxy package (keep corners charcoal so IC silhouette reads crisply!)
          alb = {0.065f, 0.075f, 0.095f};
          if (pHit.y > PAD_TOP + QFN_H - 0.01f) {
            float dDot = std::sqrt((pHit.x + 0.30f) * (pHit.x + 0.30f) + (pHit.z + 0.30f) * (pHit.z + 0.30f));
            if (dDot < 0.048f) alb = {0.86f, 0.90f, 0.94f};
          }
          if (s.mode == 1) {
            float rQ = std::sqrt(pHit.x * pHit.x + pHit.z * pHit.z);
            float dieCore = std::exp(-(rQ * rQ) * 10.5f);
            float pulse = 0.84f + 0.16f * std::sin(s.t * 4.8f);
            float hot = dieCore * s.overheatGlow * pulse;
            V3 glow = lerpv({0.90f, 0.10f, 0.03f}, {1.0f, 0.56f, 0.05f}, ss(0.35f, 0.92f, dieCore));
            alb = lerpv(alb, glow, hot * 0.85f);
            emiss = glow * (hot * 0.82f);
          } else if (s.flirMix > 0.1f) {
            alb = lerpv(alb, flirCol, s.flirMix * 0.78f);
            emiss = flirCol * (0.24f * s.flirMix * tNorm);
          }
          rough = 0.42f;
        } else if (matHit == 6) {
          // Internal silicon die inside QFN cutaway — blazing orange-red 90.8C source!
          alb = {0.98f, 0.24f, 0.05f};
          float pulse = 0.86f + 0.14f * std::sin(s.t * 5.0f);
          emiss = V3(0.95f, 0.28f, 0.04f) * pulse;
          rough = 0.22f;
        } else if (matHit == 7) {
          // Solder / TIM bond interface
          alb = {0.62f, 0.46f, 0.82f};
          emiss = V3(0.28f, 0.16f, 0.46f) * (0.45f * s.flirMix);
          metal = 0.45f; rough = 0.34f;
        } else if (matHit == 8) {
          // 16 Plated Copper Thermal Via Barrels — rich gleaming copper conduits + subtle orange thermal flow!
          V3 cuCol = {0.92f, 0.44f, 0.18f};
          float wave = 0.5f + 0.5f * std::sin(pHit.y * 24.f + s.t * 6.5f);
          float yGrad = clampf((pHit.y + PCB_HY) / (2.f * PCB_HY), 0.f, 1.f);
          V3 viaHeat = lerpv({0.95f, 0.36f, 0.08f}, {1.0f, 0.68f, 0.12f}, yGrad);
          alb = lerpv(cuCol, viaHeat, 0.32f);
          emiss = viaHeat * ((0.18f + 0.34f * wave) * s.viaPulse);
          metal = 0.82f; rough = 0.22f;
        } else if (matHit == 9) {
          // Extruded brushed aluminum heatsink (Al Fins)
          float brush = 0.5f + 0.5f * std::sin(pHit.z * 90.f);
          alb = lerpv({0.78f, 0.83f, 0.89f}, {0.88f, 0.92f, 0.97f}, brush);
          metal = 0.78f; rough = 0.24f;
        } else if (matHit == 10) {
          alb = {0.86f, 0.89f, 0.93f};
          metal = 0.82f; rough = 0.18f;
        }

        // Studio 3-point PBR lighting + rich studio softbox environment reflection
        V3 vDir = -rd;
        V3 hKey = norm(keyDir + vDir);
        float ndl = std::max(0.f, dot(n, keyDir));
        float ndv = std::max(0.001f, dot(n, vDir));
        float ndh = std::max(0.f, dot(n, hKey));
        float fres = 0.04f + 0.96f * std::pow(1.f - ndv, 5.f);
        float specPow = lerpf(96.f, 10.f, rough * rough);
        float spec = std::pow(ndh, specPow) * (specPow + 8.f) / 28.f;

        V3 diffCol = alb * (1.f - metal * 0.62f);
        V3 specCol = lerpv({0.06f, 0.06f, 0.06f}, alb, metal);

        V3 lit = diffCol * (V3(1.15f, 1.10f, 1.02f) * (ndl * sh * 1.15f) +
                            V3(0.32f, 0.48f, 0.66f) * (std::max(0.f, dot(n, fillDir)) * 0.58f) +
                            V3(0.24f, 0.36f, 0.50f) * (0.5f + 0.5f * n.y) * 0.72f);
        lit = lit + specCol * (spec * sh * 1.25f);
        float rim = std::pow(1.f - ndv, 3.f) * std::max(0.f, dot(n, rimDir) * 0.6f + 0.4f);
        lit = lit + lerpv({0.20f, 0.68f, 0.88f}, alb, metal * 0.5f) * (rim * 0.55f);
        if (metal > 0.35f) {
          V3 refD = rd - n * (2.f * dot(rd, n));
          float refSky = clampf(refD.y * 0.7f + 0.55f, 0.f, 1.f);
          V3 envC = lerpv({0.22f, 0.30f, 0.40f}, {0.72f, 0.82f, 0.94f}, refSky);
          lit = lit + envC * specCol * ((0.35f + 0.65f * fres) * metal * 0.75f);
        }

        col = lit * ao + emiss;
      }

      // Add crisp volumetric thermal plumes & 2 m/s forced-air streamlines!
      col = col + evalVolumetrics(s.camPos, rd, tHit, s);

      // Gentle vignette + ACES Filmic tonemapping + sRGB gamma
      float vx = (px / (float)W - 0.5f) * 1.35f;
      float vy = (py / (float)H - 0.5f) * 1.35f;
      col = col * (1.f - 0.18f * (vx * vx + vy * vy));
      col = acesFilm(col * 1.08f);

      auto to8 = [](float c) -> uint8_t {
        float g = std::pow(clampf(c, 0.f, 1.f), 1.f / 2.2f);
        return (uint8_t)clampf(std::round(g * 255.f), 0.f, 255.f);
      };
      size_t idx = ((size_t)py * W + px) * 3;
      fb[idx + 0] = to8(col.x);
      fb[idx + 1] = to8(col.y);
      fb[idx + 2] = to8(col.z);
    }
  }
}

static SceneParams paramsScene1(float t) {
  // 0.0 .. 8.5s: Dramatic macro orbit zooming in on QFN-32 glowing red/orange under 3W load!
  SceneParams s{};
  s.mode = 1;
  s.t = t;
  s.cutZ = 3.0f; // Intact PCB
  s.flirMix = 0.0f;
  s.overheatGlow = smoother(0.3f, 2.2f, t);
  s.heatsinkY = 3.0f;
  s.heatsinkVis = 0.f;
  s.plumeAmp = smoother(0.8f, 3.0f, t) * 1.15f;
  s.airflowAmp = 0.f;
  s.viaPulse = 0.f;

  float p = smoother(0.f, 8.5f, t);
  float az = lerpf(-0.62f, 0.38f, p);
  float dist = lerpf(4.35f, 2.35f, smoother(0.f, 5.5f, t));
  float el = lerpf(0.62f, 0.44f, p);
  s.camPos = {std::sin(az) * std::cos(el) * dist,
              std::sin(el) * dist + 0.12f,
              std::cos(az) * std::cos(el) * dist};
  s.camTarget = {0.f, 0.16f, 0.f};
  s.fovDeg = 35.f;
  return s;
}

static SceneParams paramsScene4(float t) {
  // 0.0 .. 18.3s: 3D PCB Thermal Studio & Via Array Cutaway!
  // 0..3.6s: Orbiting full QFN-32 + Al-Fin Heatsink + FLIR gradient rising in
  // 3.6..7.2s: Heatsink lifts cleanly out + Cutaway Plane slices cleanly into FR-4 core exposing 16 copper thermal vias!
  // 7.2..13.5s: Macro orbit along the cutaway cross-section inspecting copper conduits & FLIR plumes!
  // 13.5..18.3s: Sweeping 2 m/s forced-air cyan streamlines + dramatic hero orbit!
  SceneParams s{};
  s.mode = 4;
  s.t = t;
  s.flirMix = smoother(0.3f, 2.2f, t);
  s.overheatGlow = 0.f;

  float hsLift = smoother(3.2f, 6.0f, t);
  s.heatsinkY = hsLift * 2.5f;
  s.heatsinkVis = (hsLift < 0.96f) ? 1.f : 0.f;

  float cutProg = smoother(3.8f, 7.6f, t);
  s.cutZ = lerpf(1.48f, 0.0675f, cutProg); // Slices cleanly right through centerline of row 3 of 4x4 via grid!

  s.plumeAmp = smoother(2.0f, 5.0f, t) * 1.15f;
  s.airflowAmp = smoother(9.5f, 12.2f, t) * 1.15f;
  s.viaPulse = smoother(4.8f, 7.2f, t);

  // Smooth multi-phase orbit camera focusing right onto the cutaway via array!
  float az, el, dist;
  if (t < 6.0f) {
    float k = smoother(0.f, 6.0f, t);
    az = lerpf(-0.58f, 0.08f, k);
    el = lerpf(0.60f, 0.42f, k);
    dist = lerpf(4.45f, 3.35f, k);
  } else if (t < 13.0f) {
    float k = smoother(6.0f, 13.0f, t);
    az = lerpf(0.08f, -0.34f, k);
    el = lerpf(0.42f, 0.28f, k);
    dist = lerpf(3.35f, 2.38f, k); // Intimate cutaway macro on the 16 thermal vias!
  } else {
    float k = smoother(13.0f, 18.3f, t);
    az = lerpf(-0.34f, 0.42f, k);
    el = lerpf(0.28f, 0.48f, k);
    dist = lerpf(2.38f, 3.55f, k);
  }
  s.camPos = {std::sin(az) * std::cos(el) * dist,
              std::sin(el) * dist + 0.04f,
              std::cos(az) * std::cos(el) * dist};
  s.camTarget = {0.f, lerpf(0.14f, 0.02f, cutProg), 0.f};
  s.fovDeg = 35.f;
  return s;
}

static SceneParams paramsUiThumb() {
  // Crisp hero 3D cutaway still embedded inside the right-hand SMTinsider UI 3D Viewport!
  SceneParams s = paramsScene4(11.5f);
  s.cutZ = 0.0675f;
  s.flirMix = 1.0f;
  s.heatsinkVis = 0.f;
  s.plumeAmp = 1.10f;
  s.airflowAmp = 0.95f;
  s.viaPulse = 0.95f;
  s.camPos = {-1.10f, 1.32f, 2.88f};
  s.camTarget = {0.f, 0.04f, 0.f};
  s.fovDeg = 36.f;
  return s;
}

static void savePPM(const std::string& path, const std::vector<uint8_t>& fb) {
  std::ofstream of(path, std::ios::binary);
  of << "P6\n" << W << " " << H << "\n255\n";
  of.write((const char*)fb.data(), fb.size());
}

int main(int argc, char** argv) {
  if (argc < 2) {
    std::fprintf(stderr, "Usage: %s [preview <dir> | scene1 | scene4 | thumb <ppm>]\n", argv[0]);
    return 1;
  }
  std::string cmd = argv[1];
  std::vector<uint8_t> fb((size_t)W * H * 3);

  if (cmd == "preview") {
    std::string dir = (argc >= 3) ? argv[2] : "/tmp/thermal_3d_prev";
    savePPM(dir + "/p1_s1_hot.ppm", (renderFrame(paramsScene1(3.2f), fb), fb));
    savePPM(dir + "/p2_s1_close.ppm", (renderFrame(paramsScene1(7.2f), fb), fb));
    savePPM(dir + "/p3_s4_heatsink.ppm", (renderFrame(paramsScene4(2.2f), fb), fb));
    savePPM(dir + "/p4_s4_cutaway.ppm", (renderFrame(paramsScene4(10.5f), fb), fb));
    savePPM(dir + "/p5_s4_airflow.ppm", (renderFrame(paramsScene4(15.2f), fb), fb));
    savePPM(dir + "/ui_thumb.ppm", (renderFrame(paramsUiThumb(), fb), fb));
    std::fprintf(stderr, "[render_3d] preview rendered 6 frames to %s\n", dir.c_str());
    return 0;
  }

  if (cmd == "thumb") {
    std::string out = (argc >= 3) ? argv[2] : "/tmp/thermal_vid/ui_thumb.ppm";
    renderFrame(paramsUiThumb(), fb);
    savePPM(out, fb);
    return 0;
  }

  int totalFrames = (cmd == "scene1") ? 255 : (cmd == "scene4" ? 549 : 0);
  if (totalFrames == 0) {
    std::fprintf(stderr, "Unknown mode: %s\n", cmd.c_str());
    return 1;
  }
  std::ios::sync_with_stdio(false);
  for (int f = 0; f < totalFrames; f++) {
    float t = (float)f / (float)FPS;
    SceneParams sp = (cmd == "scene1") ? paramsScene1(t) : paramsScene4(t);
    renderFrame(sp, fb);
    std::fwrite(fb.data(), 1, fb.size(), stdout);
    if ((f + 1) % 60 == 0 || f + 1 == totalFrames) {
      std::fprintf(stderr, "[render_3d:%s] %d/%d frames (%.1f%%)\n",
                   cmd.c_str(), f + 1, totalFrames, 100.f * (f + 1) / totalFrames);
    }
  }
  return 0;
}
