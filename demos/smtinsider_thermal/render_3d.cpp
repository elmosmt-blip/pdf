// SMTinsider PCB Thermal Management — Native 1920x1080 Full HD 3D Studio PBR + FLIR Cutaway Raymarcher
// Razor-sharp CAD geometry: ZERO foggy smoke, crisp geometric 3D airflow streamlines & vertical heat-flux
// vectors, adaptive edge supersampling (2x2 AA on silhouette/material edges), analytic ray-AABB, clean iq shadows.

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

static constexpr int W = 1920;
static constexpr int H = 1080;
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

// SDF primitives
static inline float sdBox(const V3& p, const V3& b) {
  V3 q = {std::fabs(p.x) - b.x, std::fabs(p.y) - b.y, std::fabs(p.z) - b.z};
  V3 qp = {std::max(q.x, 0.f), std::max(q.y, 0.f), std::max(q.z, 0.f)};
  return len(qp) + std::min(std::max(q.x, std::max(q.y, q.z)), 0.f);
}
static inline float sdRoundBox(const V3& p, const V3& b, float r) {
  return sdBox(p, {b.x - r, b.y - r, b.z - r}) - r;
}
static inline float sdTubeY(const V3& p, float rOuter, float rInner, float hy) {
  float rad = std::sqrt(p.x * p.x + p.z * p.z);
  float dr = std::max(rad - rOuter, rInner - rad);
  float dy = std::fabs(p.y) - hy;
  return std::min(std::max(dr, dy), 0.f) +
         std::sqrt(std::max(dr, 0.f) * std::max(dr, 0.f) + std::max(dy, 0.f) * std::max(dy, 0.f));
}
static inline float sdCapsule(const V3& p, const V3& a, const V3& b, float r) {
  V3 pa = p - a, ba = b - a;
  float h = clampf(dot(pa, ba) / std::max(1e-6f, dot(ba, ba)), 0.f, 1.f);
  return len(pa - ba * h) - r;
}
static inline float sdConeY(const V3& p, float h, float rBase) {
  // Upward-pointing sharp arrowhead cone with base at y=0, tip at y=h
  float qx = std::sqrt(p.x * p.x + p.z * p.z);
  float u = clampf(p.y / h, 0.f, 1.f);
  float r = rBase * (1.f - u);
  float dSide = (qx - r) * 0.85f;
  float dCap = std::max(-p.y, p.y - h);
  return std::max(dSide, dCap);
}
static inline float sdConeX(const V3& p, float h, float rBase) {
  // Rightward-pointing (+X) sharp airflow arrowhead cone with base at x=0, tip at x=h
  float q = std::sqrt(p.y * p.y + p.z * p.z);
  float u = clampf(p.x / h, 0.f, 1.f);
  float r = rBase * (1.f - u);
  float dSide = (q - r) * 0.85f;
  float dCap = std::max(-p.x, p.x - h);
  return std::max(dSide, dCap);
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

static V3 flirIronbow(float u) {
  u = clampf(u, 0.f, 1.f);
  static const V3 stops[7] = {
      {0.03f, 0.08f, 0.34f},
      {0.02f, 0.34f, 0.72f},
      {0.00f, 0.66f, 0.68f},
      {0.10f, 0.76f, 0.32f},
      {0.96f, 0.64f, 0.02f},
      {0.96f, 0.25f, 0.02f},
      {0.88f, 0.05f, 0.06f},
  };
  float x = u * 6.f;
  int i = std::min(5, (int)x);
  return lerpv(stops[i], stops[i + 1], x - i);
}

static constexpr float PCB_HX = 1.72f;
static constexpr float PCB_HY = 0.18f;
static constexpr float PCB_HZ = 1.32f;
static constexpr float PCB_TOP = PCB_HY;
static constexpr float PAD_TOP = PCB_TOP + 0.018f;
static constexpr float QFN_H = 0.185f;
static constexpr float QFN_HW = 0.44f;
static constexpr float VIA_PITCH = 0.135f;

struct SceneParams {
  int mode;
  float t;
  float cutZ;
  float flirMix;
  float overheatGlow;
  float heatsinkY;
  float heatsinkVis;
  float heatArrows;   // crisp geometric 3D vertical convection vectors (ZERO foggy smoke!)
  float airflowTubes; // crisp geometric 3D cyan forced-air streamline tubes + arrowheads!
  float viaPulse;
  V3 camPos, camTarget;
  float fovDeg;
};

struct Hit {
  float d;
  int mat;
  // 1=FR4 core, 2=Solder mask/FLIR, 3=1oz Cu planes, 4=ENIG gold pads/traces,
  // 5=QFN epoxy body, 6=Silicon die, 7=TIM/solder bond, 8=16 plated Cu vias,
  // 9=Extruded Al heatsink, 10=SMD caps, 12=Crisp 3D Heat-Flux Vector Arrow, 13=Crisp 3D Cyan Airflow Streamline
};

static inline void takeMin(Hit& h, float d, int m) {
  if (d < h.d) { h.d = d; h.mat = m; }
}

static float evalTempNorm(const V3& p, const SceneParams& s) {
  float rXZ = std::sqrt(p.x * p.x + p.z * p.z);
  if (s.mode == 1) {
    float dieSpot = std::exp(-(rXZ * rXZ) * 4.2f) * ss(-0.12f, 0.32f, p.y);
    float halo = std::exp(-(rXZ * rXZ) * 1.35f) * 0.58f;
    return clampf(0.06f + dieSpot * 0.92f + halo * 0.38f, 0.f, 1.f);
  }
  float viaCore = std::exp(-(rXZ * rXZ) * 2.8f);
  float spreader = std::exp(-(rXZ * rXZ) * 0.58f);
  float yFactor = clampf((p.y + PCB_HY) / (QFN_H + 2.f * PCB_HY), 0.f, 1.f);
  float tBase = 0.02f + spreader * 0.56f + viaCore * (0.24f + 0.16f * yFactor);
  if (p.y < -0.06f) tBase += viaCore * 0.10f;
  return clampf(tBase, 0.01f, 0.94f);
}

static Hit mapScene(const V3& p, const SceneParams& s, bool includeVectors = true) {
  Hit h = {1e5f, 0};
  const float cutPlane = p.z - s.cutZ;

  // 1. 4-Layer FR-4 PCB Core + Solder Mask + 4 Internal Copper Planes
  {
    float dBoard = sdRoundBox(p, {PCB_HX, PCB_HY, PCB_HZ}, 0.012f);
    float dBoardCut = std::max(dBoard, cutPlane);
    int bMat = 1;
    bool onCutFace = (cutPlane > dBoard - 0.008f) && (s.cutZ < PCB_HZ - 0.01f);
    if (onCutFace) {
      if (std::fabs(p.y - (PCB_HY - 0.010f)) < 0.012f ||
          std::fabs(p.y - 0.048f) < 0.011f ||
          std::fabs(p.y + 0.052f) < 0.011f ||
          std::fabs(p.y + (PCB_HY - 0.010f)) < 0.012f) {
        bMat = 3;
      } else {
        bMat = 1;
      }
    } else if (std::fabs(p.y) > PCB_HY - 0.014f) {
      bMat = 2;
    } else {
      if (std::fabs(p.y - 0.048f) < 0.009f || std::fabs(p.y + 0.052f) < 0.009f) bMat = 3;
      else bMat = 1;
    }

    if (std::fabs(p.x) < 0.34f && std::fabs(p.z) < 0.34f && std::fabs(p.y) < PCB_HY + 0.03f) {
      float gx = p.x - VIA_PITCH * clampf(std::round((p.x + 0.5f * VIA_PITCH) / VIA_PITCH) - 0.5f, -1.5f, 1.5f);
      float gz = p.z - VIA_PITCH * clampf(std::round((p.z + 0.5f * VIA_PITCH) / VIA_PITCH) - 0.5f, -1.5f, 1.5f);
      float dHole = std::sqrt(gx * gx + gz * gz) - 0.044f;
      dBoardCut = std::max(dBoardCut, -dHole);
    }
    takeMin(h, dBoardCut, bMat);
  }

  // 2. 4x4 = 16 Plated Copper Thermal Vias (flush half-section revealing hollow barrels!)
  if (std::fabs(p.x) < 0.42f && std::fabs(p.z) < 0.42f && std::fabs(p.y) < PCB_HY + 0.08f) {
    float cx = VIA_PITCH * clampf(std::round((p.x + 0.5f * VIA_PITCH) / VIA_PITCH) - 0.5f, -1.5f, 1.5f);
    float cz = VIA_PITCH * clampf(std::round((p.z + 0.5f * VIA_PITCH) / VIA_PITCH) - 0.5f, -1.5f, 1.5f);
    V3 vp = {p.x - cx, p.y, p.z - cz};
    float dBarrel = sdTubeY(vp, 0.045f, 0.024f, PCB_HY + 0.010f);
    float dRingT = sdTubeY(vp - V3(0, PCB_HY + 0.008f, 0), 0.056f, 0.024f, 0.008f);
    float dRingB = sdTubeY(vp - V3(0, -PCB_HY - 0.008f, 0), 0.056f, 0.024f, 0.008f);
    float dVia = std::min(dBarrel, std::min(dRingT, dRingB));
    dVia = std::max(dVia, cutPlane - 0.003f);
    takeMin(h, dVia, 8);
  }

  // 3. Exposed Copper Pad + Solder/TIM Bond Layer
  {
    float dExpPad = std::max(sdBox(p - V3(0, PCB_TOP + 0.009f, 0), {0.30f, 0.009f, 0.30f}), cutPlane);
    takeMin(h, dExpPad, 3);
    float dTim = std::max(sdBox(p - V3(0, PCB_TOP + 0.024f, 0), {0.28f, 0.008f, 0.28f}), cutPlane);
    takeMin(h, dTim, 7);
  }

  // 4. ENIG Gold QFN-32 Perimeter Pads + Fanout Traces + 0402 SMD Caps
  if (p.y > PCB_TOP - 0.02f && p.y < PCB_TOP + 0.14f) {
    {
      float sx = std::fabs(p.x) - 0.51f;
      float kz = clampf(std::round((p.z + 0.045f) / 0.09f) - 0.5f, -3.5f, 3.5f);
      float lz = p.z - kz * 0.09f;
      takeMin(h, std::max(sdBox({sx, p.y - (PCB_TOP + 0.008f), lz}, {0.095f, 0.008f, 0.024f}), cutPlane), 4);
      takeMin(h, std::max(sdBox({std::fabs(p.x) - 0.85f, p.y - (PCB_TOP + 0.005f), lz}, {0.26f, 0.005f, 0.011f}), cutPlane), 4);
    }
    {
      float sz = std::fabs(p.z) - 0.51f;
      float kx = clampf(std::round((p.x + 0.045f) / 0.09f) - 0.5f, -3.5f, 3.5f);
      float lx = p.x - kx * 0.09f;
      takeMin(h, std::max(sdBox({lx, p.y - (PCB_TOP + 0.008f), sz}, {0.024f, 0.008f, 0.095f}), cutPlane), 4);
    }
    const float capPos[4][2] = {{-1.05f, -0.68f}, {1.05f, -0.68f}, {-1.05f, 0.68f}, {1.05f, 0.68f}};
    for (int i = 0; i < 4; i++) {
      V3 cp = p - V3(capPos[i][0], PCB_TOP + 0.045f, capPos[i][1]);
      float dCap = std::max(sdRoundBox(cp, {0.11f, 0.042f, 0.055f}, 0.008f), cutPlane);
      takeMin(h, dCap, (std::fabs(cp.x) > 0.072f) ? 10 : 3);
    }
  }

  // 5. QFN-32 Package + Glowing Internal Silicon Die
  {
    V3 qp = p - V3(0, PAD_TOP + QFN_H * 0.5f + 0.012f, 0);
    float dPkg = sdRoundBox(qp, {QFN_HW, QFN_H * 0.5f, QFN_HW}, 0.018f);
    V3 dp = p - V3(0, PAD_TOP + 0.078f, 0);
    float dDie = sdRoundBox(dp, {0.23f, 0.036f, 0.23f}, 0.006f);
    if (s.cutZ < QFN_HW) {
      float dPkgCut = std::max(dPkg, cutPlane);
      float dDieCut = std::max(dDie, cutPlane - 0.006f);
      if (dDieCut < dPkgCut + 0.004f) takeMin(h, dDieCut, 6);
      else takeMin(h, dPkgCut, 5);
    } else {
      takeMin(h, dPkg, 5);
    }
  }

  // 6. Extruded Brushed Aluminum 5-Fin Heatsink
  if (s.heatsinkVis > 0.05f && s.heatsinkY < 2.2f) {
    float hsBaseY = PAD_TOP + QFN_H + 0.025f + s.heatsinkY;
    V3 hp = p - V3(0, hsBaseY, 0);
    float dBase = sdRoundBox(hp - V3(0, 0.035f, 0), {0.52f, 0.035f, 0.52f}, 0.008f);
    float fx = clampf(std::round(hp.x / 0.20f) * 0.20f, -0.40f, 0.40f);
    float dFins = sdRoundBox({hp.x - fx, hp.y - 0.22f, hp.z}, {0.032f, 0.19f, 0.50f}, 0.006f);
    float dHs = std::min(dBase, dFins);
    if (s.cutZ < 0.55f) dHs = std::max(dHs, cutPlane);
    takeMin(h, dHs, 9);
  }

  // 7. RAZOR-SHARP CONTINUOUS 3D CAD VERTICAL CONVECTION ARROWS (fades out cleanly as forced crossflow engages)
  float haAmt = includeVectors ? (s.heatArrows * (1.f - 0.85f * s.airflowTubes)) : 0.f;
  if (haAmt > 0.06f) {
    const float ax[3] = {-0.26f, 0.0f, 0.26f};
    const float az[3] = {-0.20f, -0.10f, -0.20f};
    for (int i = 0; i < 3; i++) {
      float phase = std::fmod(s.t * 0.55f + i * 0.33f, 1.0f);
      float yBot = PCB_TOP + 0.28f + phase * 0.34f;
      float lenA = 0.24f * haAmt * ss(0.f, 0.15f, phase) * (1.f - ss(0.78f, 1.f, phase));
      if (lenA < 0.025f) continue;
      V3 pa = {p.x - ax[i], p.y - yBot, p.z - az[i]};
      float dShaft = sdCapsule(pa, {0, 0, 0}, {0, lenA, 0}, 0.015f);
      float dTip = sdConeY(pa - V3(0, lenA - 0.012f, 0), 0.080f, 0.038f);
      takeMin(h, std::min(dShaft, dTip), 12);
    }
  }

  // 8. RAZOR-SHARP CONTINUOUS 3D CAD CYAN FORCED-AIR STREAMLINE TUBES + ARROWHEADS (100% Lipschitz-safe!)
  if (includeVectors && s.airflowTubes > 0.05f) {
    static const float zLanes[3] = {-0.62f, -0.16f, 0.34f};
    for (int k = 0; k < 3; k++) {
      if (zLanes[k] > s.cutZ + 0.25f) continue;
      float dz = p.z - zLanes[k];
      float xCl = clampf(p.x, -1.62f, 1.62f);
      float dxEnd = p.x - xCl;
      float bump = 0.18f * std::exp(-(xCl * xCl) * 2.0f) * std::exp(-(zLanes[k] * zLanes[k]) * 1.3f);
      float yCurve = PCB_TOP + 0.33f + 0.09f * (k % 2) + bump;
      float dy = p.y - yCurve;
      // Exact continuous distance to curved streamline tube (0.78 Lipschitz factor for slope)
      float dTube = (std::sqrt(dxEnd * dxEnd + dy * dy + dz * dz) - 0.015f * s.airflowTubes) * 0.78f;
      takeMin(h, dTube, 13);
      for (int m = 0; m < 2; m++) {
        float ax = -1.48f + std::fmod(s.t * 1.35f + m * 1.55f + k * 0.52f, 2.96f);
        float bA = 0.18f * std::exp(-(ax * ax) * 2.0f) * std::exp(-(zLanes[k] * zLanes[k]) * 1.3f);
        float yA = PCB_TOP + 0.33f + 0.09f * (k % 2) + bA;
        float dHead = sdConeX({p.x - ax, p.y - yA, dz}, 0.110f * s.airflowTubes, 0.040f * s.airflowTubes);
        takeMin(h, dHead, 13);
      }
    }
  }

  return h;
}

static V3 calcNormal(const V3& p, const SceneParams& s, bool includeVectors = false) {
  const float e = 0.0012f;
  V3 g = V3(1, -1, -1) * mapScene({p.x + e, p.y - e, p.z - e}, s, includeVectors).d +
         V3(-1, -1, 1) * mapScene({p.x - e, p.y - e, p.z + e}, s, includeVectors).d +
         V3(-1, 1, -1) * mapScene({p.x - e, p.y + e, p.z - e}, s, includeVectors).d +
         V3(1, 1, 1) * mapScene({p.x + e, p.y + e, p.z + e}, s, includeVectors).d;
  return norm(g);
}

static float calcShadow(const V3& ro, const V3& rd, float mint, float maxt, float k, const SceneParams& s) {
  float res = 1.f, t = mint, ph = 1e10f;
  for (int i = 0; i < 16; i++) {
    V3 p = ro + rd * t;
    if (p.y > 2.2f || std::fabs(p.x) > 2.2f || std::fabs(p.z) > 1.8f) break;
    float h = mapScene(p, s, false).d;
    if (h < 0.0015f) return 0.f;
    float y = h * h / (2.f * ph);
    float d = std::sqrt(std::max(0.f, h * h - y * y));
    res = std::min(res, k * d / std::max(0.001f, t - y));
    ph = h;
    t += clampf(h, 0.03f, 0.30f);
    if (t > maxt) break;
  }
  return clampf(res, 0.f, 1.f);
}

static float calcAO(const V3& p, const V3& n, const SceneParams& s) {
  float occ = 0.f, sca = 1.f;
  for (int i = 1; i <= 3; i++) {
    float h = 0.025f + 0.060f * i;
    float d = mapScene(p + n * h, s, false).d;
    occ += (h - d) * sca;
    sca *= 0.62f;
  }
  return clampf(1.f - 2.1f * occ, 0.25f, 1.f);
}

static inline V3 acesFilm(const V3& x) {
  auto f = [](float v) {
    v = std::max(0.f, v);
    return clampf((v * (2.51f * v + 0.03f)) / (v * (2.43f * v + 0.59f) + 0.14f), 0.f, 1.f);
  };
  return {f(x.x), f(x.y), f(x.z)};
}

static V3 shadeBackdrop(const V3& ro, const V3& rd) {
  float gy = clampf(rd.y * 1.3f + 0.38f, 0.f, 1.f);
  V3 sky = lerpv({0.042f, 0.068f, 0.112f}, {0.020f, 0.035f, 0.064f}, gy);
  if (rd.y < -0.005f) {
    float tf = (-0.38f - ro.y) / rd.y;
    if (tf > 0.f && tf < 35.f) {
      V3 fp = ro + rd * tf;
      float r = std::sqrt(fp.x * fp.x + fp.z * fp.z);
      float fade = std::exp(-r * 0.18f);
      float gx = std::fabs(fp.x - std::round(fp.x * 2.f) * 0.5f);
      float gz = std::fabs(fp.z - std::round(fp.z * 2.f) * 0.5f);
      float line = (1.f - ss(0.003f, 0.011f, std::min(gx, gz))) * 0.26f * fade;
      float shBox = sdBox({fp.x, 0.f, fp.z}, {PCB_HX * 0.96f, 0.1f, PCB_HZ * 0.96f});
      float dropSh = 1.f - 0.58f * (1.f - ss(-0.08f, 0.45f, shBox));
      V3 floorCol = V3(0.036f, 0.058f, 0.096f) * dropSh + V3(0.08f, 0.28f, 0.40f) * line;
      sky = lerpv(sky, floorCol, fade);
    }
  }
  return sky;
}

static V3 tracePixel(const V3& ro, const V3& rd, const SceneParams& s, int& outMat) {
  static const V3 keyDir = norm({0.58f, 0.78f, 0.44f});
  static const V3 fillDir = norm({-0.75f, 0.45f, 0.42f});
  static const V3 rimDir = norm({-0.25f, 0.52f, -0.82f});
  static const V3 bmin = {-1.82f, -0.25f, -1.42f};
  V3 bmax = {1.82f, (s.heatsinkVis > 0.01f ? 2.15f : 1.35f), 1.42f};

  outMat = 0;
  V3 col = shadeBackdrop(ro, rd);
  float t0, t1;
  if (!intersectAABB(ro, rd, bmin, bmax, t0, t1)) return col;

  float t = t0;
  int matHit = 0;
  V3 pHit;
  for (int i = 0; i < 72; i++) {
    V3 p = ro + rd * t;
    Hit h = mapScene(p, s, true);
    if (h.d < 0.0012f) {
      matHit = h.mat;
      pHit = p;
      break;
    }
    t += h.d * 0.94f;
    if (t > t1) break;
  }
  if (matHit == 0) return col;
  outMat = matHit;

  // Razor-sharp glowing 3D CAD vectors (heat-flux arrows & cyan forced-air streamlines)
  if (matHit == 12 || matHit == 13) {
    V3 n = calcNormal(pHit, s, true);
    float ndl = 0.45f + 0.55f * std::max(0.f, dot(n, keyDir));
    if (matHit == 12) {
      // Crisp glowing amber-orange convection vector arrow!
      float yGrad = clampf((pHit.y - PCB_TOP - 0.25f) / 0.75f, 0.f, 1.f);
      V3 c = lerpv({1.0f, 0.34f, 0.04f}, {1.0f, 0.76f, 0.14f}, 1.f - yGrad);
      return c * (0.65f + 0.65f * ndl);
    } else {
      // Crisp glowing electric-cyan 2 m/s forced-air streamline tube!
      float pulse = 0.65f + 0.35f * std::sin(pHit.x * 5.0f - s.t * 8.5f);
      V3 c = lerpv({0.00f, 0.76f, 0.98f}, {0.55f, 0.98f, 1.0f}, pulse * 0.6f);
      return c * (0.65f + 0.65f * ndl);
    }
  }

  V3 n = calcNormal(pHit, s);
  float ao = calcAO(pHit, n, s);
  float sh = calcShadow(pHit + n * 0.005f, keyDir, 0.015f, 3.4f, 11.f, s);
  float tNorm = evalTempNorm(pHit, s);
  V3 flirCol = flirIronbow(tNorm);

  V3 alb(0.5f, 0.5f, 0.5f), emiss(0, 0, 0);
  float metal = 0.05f, rough = 0.45f;

  if (matHit == 1) {
    float weave = 0.5f + 0.5f * std::sin(pHit.x * 55.f) * std::sin(pHit.y * 95.f + pHit.z * 55.f);
    alb = lerpv({0.34f, 0.38f, 0.22f}, {0.44f, 0.48f, 0.28f}, weave);
    if (s.flirMix > 0.01f) alb = lerpv(alb, flirCol * 0.72f, s.flirMix * 0.36f);
    rough = 0.62f;
  } else if (matHit == 2) {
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
        float line = (1.f - ss(0.0f, 0.045f, iso)) * 0.16f * s.flirMix;
        emiss = flirCol * (0.18f * s.flirMix) + V3(1, 1, 1) * line;
      }
    }
    rough = 0.34f;
  } else if (matHit == 3) {
    alb = {0.92f, 0.46f, 0.20f};
    if (s.flirMix > 0.1f) {
      alb = lerpv(alb, flirCol, s.flirMix * 0.20f);
      emiss = V3(0.95f, 0.38f, 0.10f) * (0.16f * s.flirMix * tNorm);
    }
    metal = 0.84f; rough = 0.22f;
  } else if (matHit == 4) {
    alb = {0.98f, 0.78f, 0.28f};
    metal = 0.76f; rough = 0.20f;
  } else if (matHit == 5) {
    alb = {0.065f, 0.075f, 0.095f};
    if (pHit.y > PAD_TOP + QFN_H - 0.01f) {
      float dDot = std::sqrt((pHit.x + 0.30f) * (pHit.x + 0.30f) + (pHit.z + 0.30f) * (pHit.z + 0.30f));
      if (dDot < 0.048f) alb = {0.88f, 0.92f, 0.96f};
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
    rough = 0.40f;
  } else if (matHit == 6) {
    alb = {0.98f, 0.24f, 0.05f};
    float pulse = 0.86f + 0.14f * std::sin(s.t * 5.0f);
    emiss = V3(0.95f, 0.28f, 0.04f) * pulse;
    rough = 0.20f;
  } else if (matHit == 7) {
    alb = {0.62f, 0.46f, 0.82f};
    emiss = V3(0.28f, 0.16f, 0.46f) * (0.45f * s.flirMix);
    metal = 0.45f; rough = 0.32f;
  } else if (matHit == 8) {
    V3 cuCol = {0.92f, 0.44f, 0.18f};
    float wave = 0.5f + 0.5f * std::sin(pHit.y * 24.f + s.t * 6.5f);
    float yGrad = clampf((pHit.y + PCB_HY) / (2.f * PCB_HY), 0.f, 1.f);
    V3 viaHeat = lerpv({0.95f, 0.36f, 0.08f}, {1.0f, 0.68f, 0.12f}, yGrad);
    alb = lerpv(cuCol, viaHeat, 0.32f);
    emiss = viaHeat * ((0.18f + 0.34f * wave) * s.viaPulse);
    metal = 0.82f; rough = 0.20f;
  } else if (matHit == 9) {
    float brush = 0.5f + 0.5f * std::sin(pHit.z * 90.f);
    alb = lerpv({0.78f, 0.83f, 0.89f}, {0.88f, 0.92f, 0.97f}, brush);
    metal = 0.78f; rough = 0.22f;
  } else if (matHit == 10) {
    alb = {0.86f, 0.89f, 0.93f};
    metal = 0.82f; rough = 0.18f;
  }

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

  V3 lit = diffCol * (V3(1.16f, 1.11f, 1.03f) * (ndl * sh * 1.15f) +
                      V3(0.32f, 0.48f, 0.66f) * (std::max(0.f, dot(n, fillDir)) * 0.58f) +
                      V3(0.24f, 0.36f, 0.50f) * (0.5f + 0.5f * n.y) * 0.72f);
  lit = lit + specCol * (spec * sh * 1.28f);
  float rim = std::pow(1.f - ndv, 3.f) * std::max(0.f, dot(n, rimDir) * 0.6f + 0.4f);
  lit = lit + lerpv({0.20f, 0.68f, 0.88f}, alb, metal * 0.5f) * (rim * 0.55f);
  if (metal > 0.35f) {
    V3 refD = rd - n * (2.f * dot(rd, n));
    float refSky = clampf(refD.y * 0.7f + 0.55f, 0.f, 1.f);
    V3 envC = lerpv({0.22f, 0.30f, 0.40f}, {0.74f, 0.84f, 0.96f}, refSky);
    lit = lit + envC * specCol * ((0.35f + 0.65f * fres) * metal * 0.75f);
  }
  return lit * ao + emiss;
}

static void renderFrame(const SceneParams& s, std::vector<uint8_t>& fb) {
  V3 fwd = norm(s.camTarget - s.camPos);
  V3 right = norm(cross(fwd, {0, 1, 0}));
  V3 up = cross(right, fwd);
  float focal = 0.5f * H / std::tan(s.fovDeg * 0.5f * PI / 180.f);

  std::vector<V3> colBuf((size_t)W * H);
  std::vector<int> matBuf((size_t)W * H, 0);

  // Pass 1: Fast native 1920x1080 center sample
  #pragma omp parallel for schedule(dynamic, 12)
  for (int py = 0; py < H; py++) {
    for (int px = 0; px < W; px++) {
      float u = (px + 0.5f) - 0.5f * W;
      float v = 0.5f * H - (py + 0.5f);
      V3 rd = norm(fwd * focal + right * u + up * v);
      int m = 0;
      size_t idx = (size_t)py * W + px;
      colBuf[idx] = tracePixel(s.camPos, rd, s, m);
      matBuf[idx] = m;
    }
  }

  // Pass 2: Adaptive 4-tap rotated-grid supersampling ONLY on silhouette/material edges (razor-sharp CAD lines!)
  #pragma omp parallel for schedule(dynamic, 12)
  for (int py = 0; py < H; py++) {
    for (int px = 0; px < W; px++) {
      size_t idx = (size_t)py * W + px;
      int m = matBuf[idx];
      bool isEdge = false;
      if (px > 0 && px + 1 < W && py > 0 && py + 1 < H) {
        if (matBuf[idx - 1] != m || matBuf[idx + 1] != m || matBuf[idx - W] != m || matBuf[idx + W] != m) {
          isEdge = true;
        }
      }
      V3 col = colBuf[idx];
      if (isEdge) {
        static const float off[3][2] = {{-0.28f, -0.32f}, {0.32f, -0.24f}, {-0.20f, 0.34f}};
        for (int k = 0; k < 3; k++) {
          float u = (px + 0.5f + off[k][0]) - 0.5f * W;
          float v = 0.5f * H - (py + 0.5f + off[k][1]);
          V3 rd = norm(fwd * focal + right * u + up * v);
          int dm = 0;
          col = col + tracePixel(s.camPos, rd, s, dm);
        }
        col = col * 0.25f;
      }

      float vx = (px / (float)W - 0.5f) * 1.25f;
      float vy = (py / (float)H - 0.5f) * 1.25f;
      col = col * (1.f - 0.14f * (vx * vx + vy * vy));
      col = acesFilm(col * 1.08f);

      auto to8 = [](float c) -> uint8_t {
        float g = std::pow(clampf(c, 0.f, 1.f), 1.f / 2.2f);
        return (uint8_t)clampf(std::round(g * 255.f), 0.f, 255.f);
      };
      size_t o = idx * 3;
      fb[o + 0] = to8(col.x);
      fb[o + 1] = to8(col.y);
      fb[o + 2] = to8(col.z);
    }
  }
}

static SceneParams paramsScene1(float t) {
  SceneParams s{};
  s.mode = 1;
  s.t = t;
  s.cutZ = 3.0f;
  s.flirMix = 0.0f;
  s.overheatGlow = smoother(0.3f, 2.0f, t);
  s.heatsinkY = 3.0f;
  s.heatsinkVis = 0.f;
  s.heatArrows = smoother(1.0f, 2.5f, t);
  s.airflowTubes = 0.f;
  s.viaPulse = 0.f;

  float p = smoother(0.f, 8.5f, t);
  float az = lerpf(-0.60f, 0.36f, p);
  float dist = lerpf(4.30f, 2.38f, smoother(0.f, 5.2f, t));
  float el = lerpf(0.60f, 0.44f, p);
  s.camPos = {std::sin(az) * std::cos(el) * dist,
              std::sin(el) * dist + 0.12f,
              std::cos(az) * std::cos(el) * dist};
  s.camTarget = {0.f, 0.16f, 0.f};
  s.fovDeg = 35.f;
  return s;
}

static SceneParams paramsScene4(float t) {
  SceneParams s{};
  s.mode = 4;
  s.t = t;
  s.flirMix = smoother(0.2f, 1.8f, t);
  s.overheatGlow = 0.f;

  float hsLift = smoother(3.2f, 5.6f, t);
  s.heatsinkY = hsLift * 2.5f;
  s.heatsinkVis = (hsLift < 0.96f) ? 1.f : 0.f;

  float cutProg = smoother(3.8f, 7.2f, t);
  s.cutZ = lerpf(1.48f, 0.0675f, cutProg);

  s.heatArrows = smoother(5.5f, 7.5f, t);
  s.airflowTubes = smoother(9.8f, 11.6f, t);
  s.viaPulse = smoother(4.8f, 7.0f, t);

  float az, el, dist;
  if (t < 6.0f) {
    float k = smoother(0.f, 6.0f, t);
    az = lerpf(-0.56f, 0.08f, k);
    el = lerpf(0.58f, 0.42f, k);
    dist = lerpf(4.40f, 3.30f, k);
  } else if (t < 13.0f) {
    float k = smoother(6.0f, 13.0f, t);
    az = lerpf(0.08f, -0.32f, k);
    el = lerpf(0.42f, 0.28f, k);
    dist = lerpf(3.30f, 2.38f, k);
  } else {
    float k = smoother(13.0f, 18.3f, t);
    az = lerpf(-0.32f, 0.40f, k);
    el = lerpf(0.28f, 0.46f, k);
    dist = lerpf(2.38f, 3.50f, k);
  }
  s.camPos = {std::sin(az) * std::cos(el) * dist,
              std::sin(el) * dist + 0.04f,
              std::cos(az) * std::cos(el) * dist};
  s.camTarget = {0.f, lerpf(0.14f, 0.02f, cutProg), 0.f};
  s.fovDeg = 35.f;
  return s;
}

static SceneParams paramsUiThumb() {
  SceneParams s = paramsScene4(13.5f);
  s.cutZ = 0.0675f;
  s.flirMix = 1.0f;
  s.heatsinkVis = 0.f;
  s.heatArrows = 1.0f;
  s.airflowTubes = 1.0f;
  s.viaPulse = 0.95f;
  s.camPos = {-1.08f, 1.30f, 2.86f};
  s.camTarget = {0.f, 0.05f, 0.f};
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
    std::string dir = (argc >= 3) ? argv[2] : "/tmp/thermal_3d_hd";
    savePPM(dir + "/hd1_s1.ppm", (renderFrame(paramsScene1(3.4f), fb), fb));
    savePPM(dir + "/hd2_s4_cut.ppm", (renderFrame(paramsScene4(10.8f), fb), fb));
    savePPM(dir + "/hd3_s4_air.ppm", (renderFrame(paramsScene4(15.2f), fb), fb));
    return 0;
  }

  if (cmd == "thumb") {
    std::string out = (argc >= 3) ? argv[2] : "/tmp/thermal_vid/ui_thumb.ppm";
    renderFrame(paramsUiThumb(), fb);
    savePPM(out, fb);
    return 0;
  }

  int totalFrames = (cmd == "scene1") ? 255 : (cmd == "scene4" ? 549 : 0);
  if (totalFrames == 0) return 1;
  std::ios::sync_with_stdio(false);
  for (int f = 0; f < totalFrames; f++) {
    float t = (float)f / (float)FPS;
    renderFrame((cmd == "scene1") ? paramsScene1(t) : paramsScene4(t), fb);
    std::fwrite(fb.data(), 1, fb.size(), stdout);
    if ((f + 1) % 60 == 0 || f + 1 == totalFrames) {
      std::fprintf(stderr, "[render_3d_1080p:%s] %d/%d frames (%.1f%%)\n",
                   cmd.c_str(), f + 1, totalFrames, 100.f * (f + 1) / totalFrames);
    }
  }
  return 0;
}
