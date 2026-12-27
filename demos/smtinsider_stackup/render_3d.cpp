// ============================================================================
// SMTInsider — PCB Stackup & Impedance Planner
// Native 1920x1080 Full HD C++17+OpenMP PBR Studio Raymarcher
//
// 3 Authentic Solid CAD Multi-Layer PCB Evaluation Boards:
//   boardType = 0: 4-Layer 62-mil Balanced Diff Microstrip Cutaway + Exploded View
//                  (L1 Trapezoidal Etched D+/D- 100 Ohm, LPI Mask, PP1-2, L2 GND,
//                   Core 2-3 woven fiberglass, L3 PWR, PP3-4, L4 Bot + live E-field arcs
//                   & anti-phase traveling differential signal waves)
//   boardType = 1: Thermal Reflow Warpage Simulator (245C Asymmetric BOW -> Symmetric FLAT)
//   boardType = 2: 6-Layer High-Speed Buried Diff Stripline Cutaway (11 solid layers,
//                  W=3.62 mil, Er_eff=3.92, shielded upper+lower E-field coupling to L2/L5 GND)
//
// Strict Lipschitz Continuity: analytic AABB outside mapScene(), ZERO hard skips inside!
// Build: g++ -O3 -fopenmp -march=native -ffast-math -std=c++17 render_3d.cpp -o /tmp/stk_vid/render_3d
// Usage:
//   render_3d preview <dir>                    -> 5 native 1920x1080 QA stills + app_vp_3d.ppm
//   render_3d scene1 <n> [start] [end]         -> raw RGB24 stdout (270f = 9.0s hook)
//   render_3d scene4 <n> [start] [end]         -> raw RGB24 stdout (630f = 21.0s 3D Lab)
// ============================================================================
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>
#include <omp.h>

static constexpr int W = 1920;
static constexpr int H = 1080;
static constexpr float PI = 3.14159265359f;

struct V3 {
  float x, y, z;
  V3() : x(0), y(0), z(0) {}
  V3(float a, float b, float c) : x(a), y(b), z(c) {}
  V3 operator+(const V3& o) const { return {x + o.x, y + o.y, z + o.z}; }
  V3 operator-(const V3& o) const { return {x - o.x, y - o.y, z - o.z}; }
  V3 operator*(float s) const { return {x * s, y * s, z * s}; }
  V3 operator*(const V3& o) const { return {x * o.x, y * o.y, z * o.z}; }
};

static inline float dot(const V3& a, const V3& b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline V3 cross(const V3& a, const V3& b) {
  return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}
static inline float len(const V3& v) { return std::sqrt(dot(v, v)); }
static inline V3 norm(const V3& v) {
  float l = len(v);
  return l > 1e-7f ? v * (1.f / l) : V3(0, 1, 0);
}
static inline float clampf(float x, float a, float b) { return std::max(a, std::min(b, x)); }
static inline float lerpf(float a, float b, float t) { return a + (b - a) * t; }
static inline V3 lerpv(const V3& a, const V3& b, float t) { return a + (b - a) * t; }
static inline float ss(float a, float b, float x) {
  float t = clampf((x - a) / (b - a), 0.f, 1.f);
  return t * t * (3.f - 2.f * t);
}

// ----------------------------------------------------------------------------
// EXACT CONTINUOUS SDF PRIMITIVES
// ----------------------------------------------------------------------------
static inline float sdBox(const V3& p, const V3& b) {
  V3 q(std::fabs(p.x) - b.x, std::fabs(p.y) - b.y, std::fabs(p.z) - b.z);
  V3 m(std::max(q.x, 0.f), std::max(q.y, 0.f), std::max(q.z, 0.f));
  return len(m) + std::min(std::max(q.x, std::max(q.y, q.z)), 0.f);
}

static inline float sdRBox(const V3& p, const V3& b, float r) {
  return sdBox(p, {b.x - r, b.y - r, b.z - r}) - r;
}

// Exact trapezoidal prism extruded along X (length 2*hx), cross-section in (z, y):
// bottom half-width wb at y = -hy, top half-width wt at y = +hy
static inline float sdTrapX(const V3& p, float hx, float hy, float wb, float wt) {
  float z = std::fabs(p.z);
  float y = p.y;
  // Exact 2D trapezoid SDF in (z, y)
  float k1x = wt, k1y = hy;
  float k2x = wt - wb, k2y = 2.f * hy;
  float ca_x = z - std::min(z, (y < 0.f ? wb : wt));
  float ca_y = std::fabs(y) - hy;
  float t = clampf(((k1x - z) * k2x + (k1y - y) * k2y) / (k2x * k2x + k2y * k2y), 0.f, 1.f);
  float cb_x = z - k1x + k2x * t;
  float cb_y = y - k1y + k2y * t;
  float s = (cb_x < 0.f && ca_y < 0.f) ? -1.f : 1.f;
  float d2 = s * std::sqrt(std::min(ca_x * ca_x + ca_y * ca_y, cb_x * cb_x + cb_y * cb_y));
  float dx = std::fabs(p.x) - hx;
  float mx = std::max(dx, 0.f), m2 = std::max(d2, 0.f);
  return std::sqrt(mx * mx + m2 * m2) + std::min(std::max(dx, d2), 0.f);
}

// Continuous semicircular arch tube in the (z, y) plane centered at (x0, yBase, zCenter)
static inline float sdArchYZ(const V3& p, float x0, float yBase, float zCenter, float rad, float tubeR, bool upper) {
  float dy = p.y - yBase;
  float dz = p.z - zCenter;
  float clampedDy = upper ? std::max(dy, 0.f) : std::min(dy, 0.f);
  float ang = std::atan2(clampedDy, dz);
  float cz = zCenter + rad * std::cos(ang);
  float cy = yBase + rad * std::sin(ang);
  float dx = p.x - x0;
  float eY = p.y - cy;
  float eZ = p.z - cz;
  return std::sqrt(dx * dx + eY * eY + eZ * eZ) - tubeR;
}

// ----------------------------------------------------------------------------
// SCENE PARAMETERS
// ----------------------------------------------------------------------------
struct SceneParams {
  int boardType;       // 0 = 4L Balanced + Exploded, 1 = Reflow Warpage, 2 = 6L Stripline Cutaway
  float t;
  float explodeAmt;    // [0..1] vertical layer explosion
  float bowAmt;        // [0..0.42] quadratic reflow warpage curvature (boardType == 1)
  float asymBlend;     // 1 = asymmetric high-warp colors, 0 = balanced low-warp emerald
  V3 camPos;
  V3 camTgt;
  float fov;
};

struct Hit {
  float d;
  int mat;    // 1=LPI mask, 2=Core FR4, 3=Prepreg, 4=Copper Plane, 5=Copper Signal Trace,
              // 6=Cyan Wave/E-Field+, 7=Amber Wave/E-Field-, 8=Asym Stress Prepreg, 9=Symmetry Emerald
  int subId;
};

static inline void minHit(Hit& best, float d, int mat, int subId = 0) {
  if (d < best.d) { best.d = d; best.mat = mat; best.subId = subId; }
}

// ----------------------------------------------------------------------------
// BOARD 0: 4-LAYER 62-MIL BALANCED DIFF MICROSTRIP CUTAWAY + EXPLODED VIEW
// ----------------------------------------------------------------------------
static Hit mapBoard4L(const V3& p, const SceneParams& s) {
  Hit h{1e5f, 0, 0};
  const float bL = 2.05f; // half-length X
  const float bW = 1.28f; // half-width Z
  const float ex = s.explodeAmt;

  // 7 authentic layers from bottom (L4) to top (L1) with gentle architectural step cutaway in Z!
  // Heights are power-compressed (exact ext_stackup_planner.js visual ratios) so every layer reads razor-clear!
  struct Lyr { float yBase; float hh; float zTrim; int mat; int id; };
  // Total monolithic stack height ~ 0.96 (-0.48 .. +0.48)
  const Lyr lyrs[6] = {
    {-0.43f - ex * 0.42f, 0.045f, 0.00f, 4, 4}, // L4 Bot Signal (1oz Cu)
    {-0.32f - ex * 0.28f, 0.068f, 0.04f, 3, 3}, // Prepreg 3-4 (4.8 mil, Er 3.87)
    {-0.21f - ex * 0.14f, 0.036f, 0.08f, 4, 2}, // L3 PWR Plane (0.5oz Cu)
    { 0.00f + ex * 0.00f, 0.175f, 0.12f, 2, 1}, // Core 2-3 (48.2 mil FR-4 woven core)
    { 0.21f + ex * 0.14f, 0.036f, 0.16f, 4, 5}, // L2 GND Plane (0.5oz Cu reference plane!)
    { 0.32f + ex * 0.28f, 0.068f, 0.20f, 3, 6}, // Prepreg 1-2 (4.8 mil, Er 3.87)
  };

  for (int i = 0; i < 6; i++) {
    float hz = bW - lyrs[i].zTrim;
    float cz = -lyrs[i].zTrim; // Front edge (+Z) steps backward cleanly as layers rise!
    float d = sdRBox(p - V3(0.f, lyrs[i].yBase, cz), {bL, lyrs[i].hh, hz}, 0.008f);
    minHit(h, d, lyrs[i].mat, lyrs[i].id);
  }

  // Top LPI Green Soldermask flanking the differential microstrip channel (top Y moves with explosion!)
  float yMask = 0.412f + ex * 0.40f;
  float zTrimTop = 0.24f;
  float czTop = -zTrimTop;
  float hzTop = bW - zTrimTop;
  // Two soldermask wings leaving clean channel around z = czTop (-0.24 +- 0.44)
  float dMaskBack = sdRBox(p - V3(0.f, yMask, czTop - 0.66f), {bL, 0.024f, 0.38f}, 0.006f);
  float dMaskFront = sdRBox(p - V3(0.f, yMask, czTop + 0.66f), {bL, 0.024f, 0.38f}, 0.006f);
  minHit(h, dMaskBack, 1, 10);
  minHit(h, dMaskFront, 1, 11);

  // L1 Top Signal: Coupled Trapezoidal Etched Differential Pair (D+ and D-)!
  // Authentic trapezoidal etch (W_bot = 0.145, W_top = 0.120, gap S = 0.14, h = 0.042)
  float ySig = 0.432f + ex * 0.46f;
  float zP = czTop - 0.19f; // D+ trace
  float zN = czTop + 0.19f; // D- trace
  float dTrP = sdTrapX(p - V3(0.f, ySig, zP), bL - 0.02f, 0.042f, 0.125f, 0.102f);
  float dTrN = sdTrapX(p - V3(0.f, ySig, zN), bL - 0.02f, 0.042f, 0.125f, 0.102f);
  minHit(h, dTrP, 5, 1); // D+
  minHit(h, dTrN, 5, 2); // D-

  // LIVE ANTI-PHASE DIFFERENTIAL TRAVELING SIGNAL WAVES above D+ (Cyan) and D- (Amber-Gold)!
  float xC = clampf(p.x, -bL + 0.12f, bL - 0.12f);
  float ph = xC * 4.4f - s.t * 6.8f;
  float amp = 0.095f * (1.f - 0.35f * ex);
  float yWaveBase = ySig + 0.18f;
  float yWp = yWaveBase + amp * std::sin(ph);
  float yWn = yWaveBase - amp * std::sin(ph); // EXACT 180-deg anti-phase differential pair!
  float dWp = std::sqrt((p.x - xC) * (p.x - xC) + (p.y - yWp) * (p.y - yWp) + (p.z - zP) * (p.z - zP)) - 0.022f;
  float dWn = std::sqrt((p.x - xC) * (p.x - xC) + (p.y - yWn) * (p.y - yWn) + (p.z - zN) * (p.z - zN)) - 0.022f;
  minHit(h, dWp * 0.75f, 6, 20);
  minHit(h, dWn * 0.75f, 7, 21);

  // CRISP 3D ODD-MODE E-FIELD COUPLING ARCHES spanning directly from D+ to D-!
  for (int i = 0; i < 5; i++) {
    float ax = -1.36f + i * 0.68f;
    float dArc = sdArchYZ(p, ax, ySig + 0.025f, czTop, 0.19f, 0.011f, true);
    minHit(h, dArc, (i % 2 == 0) ? 6 : 7, 30 + i);
  }
  return h;
}

// ----------------------------------------------------------------------------
// BOARD 1: THERMAL REFLOW WARPAGE SIMULATOR (ASYMMETRIC BOW -> BALANCED FLAT)
// ----------------------------------------------------------------------------
static Hit mapBoardWarp(const V3& pIn, const SceneParams& s) {
  Hit h{1e5f, 0, 0};
  const float bL = 2.02f;
  const float bW = 1.24f;
  float bow = s.bowAmt; // 0.0 = flat balanced, 0.42 = bowed potato-chip warp in 245C reflow!

  // Smooth Lipschitz-continuous quadratic board bow deformation (ZERO artifacts!)
  V3 p = pIn;
  p.y -= bow * (0.145f * p.x * p.x + 0.115f * p.z * p.z) - bow * 0.16f;

  // When asymmetric (asymBlend -> 1): L1 is heavy 2oz Cu + thick 10 mil top Prepreg 1-2 (red-orange stress!)
  // When balanced   (asymBlend -> 0): Symmetric 1oz Cu top/bot + matched 4.8 mil prepregs (cool emerald!)
  float ab = s.asymBlend;
  float hPPTop = lerpf(0.068f, 0.145f, ab);
  float hCuTop = lerpf(0.044f, 0.088f, ab);
  float hCore  = lerpf(0.165f, 0.115f, ab);

  // Stack vertically centered cleanly
  float yL4  = -0.34f;
  float yPPB = -0.23f;
  float yL3  = -0.13f;
  float yCor =  0.04f - 0.02f * ab;
  float yL2  =  yCor + hCore + 0.036f;
  float yPPT =  yL2 + 0.036f + hPPTop;
  float yL1  =  yPPT + hPPTop + hCuTop;

  minHit(h, sdRBox(p - V3(0.f, yL4,  0.f), {bL, 0.044f, bW}, 0.008f), 4, 1);
  minHit(h, sdRBox(p - V3(0.f, yPPB, 0.f), {bL, 0.068f, bW}, 0.008f), 3, 2);
  minHit(h, sdRBox(p - V3(0.f, yL3,  0.f), {bL, 0.036f, bW}, 0.008f), 4, 3);
  minHit(h, sdRBox(p - V3(0.f, yCor, 0.f), {bL, hCore,  bW}, 0.008f), 2, 4);
  minHit(h, sdRBox(p - V3(0.f, yL2,  0.f), {bL, 0.036f, bW}, 0.008f), 4, 5);
  // Top Prepreg glows crimson-amber stress when asymmetric, normal olive-gold when symmetric!
  minHit(h, sdRBox(p - V3(0.f, yPPT, 0.f), {bL, hPPTop, bW}, 0.008f), (ab > 0.25f) ? 8 : 3, 6);
  // Top Copper plane/traces
  minHit(h, sdRBox(p - V3(0.f, yL1, -0.45f), {bL, hCuTop, 0.72f}, 0.008f), (ab > 0.25f) ? 8 : 5, 7);
  minHit(h, sdTrapX(p - V3(0.f, yL1,  0.42f), bL - 0.04f, hCuTop, 0.13f, 0.11f), 5, 8);
  minHit(h, sdTrapX(p - V3(0.f, yL1,  0.74f), bL - 0.04f, hCuTop, 0.13f, 0.11f), 5, 9);

  // Crisp glowing laser reference flat plane right along Y = -0.46 to make the bow visually UNMISTAKABLE!
  float dRefL = sdBox(pIn - V3(0.f, -0.47f,  bW + 0.08f), {bL + 0.10f, 0.010f, 0.014f});
  float dRefR = sdBox(pIn - V3(0.f, -0.47f, -bW - 0.08f), {bL + 0.10f, 0.010f, 0.014f});
  minHit(h, dRefL, (ab > 0.25f) ? 7 : 9, 40);
  minHit(h, dRefR, (ab > 0.25f) ? 7 : 9, 41);

  // Conservative Lipschitz scaling factor when curved
  float lip = 1.f / (1.f + bow * 1.15f);
  h.d *= lip;
  return h;
}

// ----------------------------------------------------------------------------
// BOARD 2: 6-LAYER HIGH-SPEED BURIED DIFF STRIPLINE CUTAWAY (100 OHM · W=3.62 mil)
// ----------------------------------------------------------------------------
static Hit mapBoard6L(const V3& p, const SceneParams& s) {
  Hit h{1e5f, 0, 0};
  const float bL = 2.08f;
  const float bW = 1.30f;

  // 11-slab 6-Layer PCB! Upper layers (L1, PP12, L2 GND, Core23) step back sharply along Z
  // so the front cutaway shelf cleanly exposes the BURIED L3 Differential Stripline Pair!
  struct S6 { float y; float hh; float zBack; float zFront; int mat; int id; };
  const S6 slabs[9] = {
    {-0.48f, 0.032f, -bW,  bW,       4, 6}, // L6 Bot Signal (1oz)
    {-0.40f, 0.048f, -bW,  bW,       3, 5}, // PP 5-6
    {-0.32f, 0.030f, -bW,  bW,       4, 5}, // L5 GND Plane (LOWER SHIELD!)
    {-0.22f, 0.072f, -bW,  bW,       2, 4}, // Core 4-5
    {-0.11f, 0.034f, -bW,  bW - 0.10f, 4, 4}, // L4 Inner Signal / PWR
    {-0.01f, 0.068f, -bW,  bW - 0.12f, 3, 3}, // PP 3-4 (Supports buried L3 Stripline!)
    // --- L3 BURIED STRIPLINE SHELF AT y = +0.095 ---
    { 0.19f, 0.070f, -bW, -0.05f,    2, 2}, // Core 2-3 (Cut back to reveal L3 pair!)
    { 0.30f, 0.032f, -bW, -0.14f,    4, 2}, // L2 GND Plane (UPPER SHIELD!)
    { 0.38f, 0.048f, -bW, -0.22f,    3, 1}, // PP 1-2
  };
  for (int i = 0; i < 9; i++) {
    float cz = 0.5f * (slabs[i].zBack + slabs[i].zFront);
    float hz = 0.5f * (slabs[i].zFront - slabs[i].zBack);
    minHit(h, sdRBox(p - V3(0.f, slabs[i].y, cz), {bL, slabs[i].hh, hz}, 0.007f), slabs[i].mat, slabs[i].id);
  }
  // Top L1 Green Soldermask + Copper Signal on the back stepped roof
  float zTopFront = -0.30f;
  float czTop = 0.5f * (-bW + zTopFront);
  float hzTop = 0.5f * (zTopFront + bW);
  minHit(h, sdRBox(p - V3(0.f, 0.455f, czTop), {bL, 0.026f, hzTop}, 0.006f), 1, 10);
  minHit(h, sdTrapX(p - V3(0.f, 0.482f, -0.82f), bL - 0.04f, 0.022f, 0.10f, 0.085f), 5, 11);

  // BURIED L3 DIFFERENTIAL STRIPLINE PAIR (W = 3.62 mil, S = 7.00 mil) cleanly exposed on the front cutaway shelf!
  float yL3 = 0.092f;
  float zCenter = 0.56f;
  float zP = zCenter - 0.16f;
  float zN = zCenter + 0.16f;
  minHit(h, sdTrapX(p - V3(0.f, yL3, zP), bL - 0.03f, 0.034f, 0.086f, 0.072f), 5, 21);
  minHit(h, sdTrapX(p - V3(0.f, yL3, zN), bL - 0.03f, 0.034f, 0.086f, 0.072f), 5, 22);

  // LIVE ANTI-PHASE BURIED STRIPLINE TRAVELING WAVES (Cyan D+ / Amber D-)!
  float xC = clampf(p.x, -bL + 0.10f, bL - 0.10f);
  float ph = xC * 4.8f - s.t * 7.2f;
  float yWp = yL3 + 0.145f + 0.082f * std::sin(ph);
  float yWn = yL3 + 0.145f - 0.082f * std::sin(ph);
  float dWp = std::sqrt((p.x - xC) * (p.x - xC) + (p.y - yWp) * (p.y - yWp) + (p.z - zP) * (p.z - zP)) - 0.020f;
  float dWn = std::sqrt((p.x - xC) * (p.x - xC) + (p.y - yWn) * (p.y - yWn) + (p.z - zN) * (p.z - zN)) - 0.020f;
  minHit(h, dWp * 0.75f, 6, 30);
  minHit(h, dWn * 0.75f, 7, 31);

  // SHIELDED STRIPLINE E-FIELD COUPLING ARCHES (both upper odd-mode arches & lower return-plane couplings!)
  for (int i = 0; i < 5; i++) {
    float ax = -1.36f + i * 0.68f;
    minHit(h, sdArchYZ(p, ax, yL3 + 0.018f, zCenter, 0.16f, 0.010f, true), (i % 2 == 0) ? 6 : 7, 40 + i);
  }
  return h;
}

static Hit mapScene(const V3& p, const SceneParams& s) {
  if (s.boardType == 0) return mapBoard4L(p, s);
  if (s.boardType == 1) return mapBoardWarp(p, s);
  return mapBoard6L(p, s);
}

static V3 calcNormal(const V3& p, const SceneParams& s) {
  const float e = 0.0012f;
  float d1 = mapScene(p + V3( e, -e, -e), s).d;
  float d2 = mapScene(p + V3(-e, -e,  e), s).d;
  float d3 = mapScene(p + V3(-e,  e, -e), s).d;
  float d4 = mapScene(p + V3( e,  e,  e), s).d;
  return norm(V3(d1 - d2 - d3 + d4, -d1 - d2 + d3 + d4, -d1 + d2 - d3 + d4));
}

static bool rayAABB(const V3& ro, const V3& rd, const V3& bmin, const V3& bmax, float& tN, float& tF) {
  tN = 0.001f; tF = 18.f;
  const float o[3] = {ro.x, ro.y, ro.z};
  const float d[3] = {rd.x, rd.y, rd.z};
  const float mn[3] = {bmin.x, bmin.y, bmin.z};
  const float mx[3] = {bmax.x, bmax.y, bmax.z};
  for (int i = 0; i < 3; i++) {
    if (std::fabs(d[i]) < 1e-7f) {
      if (o[i] < mn[i] || o[i] > mx[i]) return false;
    } else {
      float inv = 1.f / d[i];
      float t0 = (mn[i] - o[i]) * inv;
      float t1 = (mx[i] - o[i]) * inv;
      if (t0 > t1) std::swap(t0, t1);
      tN = std::max(tN, t0);
      tF = std::min(tF, t1);
      if (tN > tF) return false;
    }
  }
  return true;
}

static float softShadow(const V3& ro, const V3& rd, const SceneParams& s) {
  float res = 1.f;
  float t = 0.025f;
  for (int i = 0; i < 24 && t < 3.6f; i++) {
    Hit h = mapScene(ro + rd * t, s);
    if (h.d < 0.0008f) return 0.20f;
    res = std::min(res, 10.f * h.d / t);
    t += clampf(h.d, 0.025f, 0.28f);
  }
  return clampf(res, 0.20f, 1.f);
}

static float calcAO(const V3& p, const V3& n, const SceneParams& s) {
  float occ = 0.f, w = 1.f;
  for (int i = 1; i <= 4; i++) {
    float hr = 0.045f * i;
    float d = mapScene(p + n * hr, s).d;
    occ += (hr - d) * w;
    w *= 0.52f;
  }
  return clampf(1.f - 2.3f * occ, 0.24f, 1.f);
}

static V3 renderBG(const V3& ro, const V3& rd) {
  float gy = clampf(rd.y * 0.5f + 0.5f, 0.f, 1.f);
  V3 col = lerpv({0.068f, 0.102f, 0.155f}, {0.108f, 0.155f, 0.228f}, ss(0.f, 0.85f, gy));
  float yFloor = -1.04f;
  if (rd.y < -0.004f) {
    float tf = (yFloor - ro.y) / rd.y;
    if (tf > 0.f && tf < 28.f) {
      V3 fp = ro + rd * tf;
      float gx = std::fabs(std::fmod(std::fabs(fp.x) + 0.25f, 0.50f) - 0.25f);
      float gz = std::fabs(std::fmod(std::fabs(fp.z) + 0.25f, 0.50f) - 0.25f);
      float gLine = 1.f - ss(0.006f, 0.015f, std::min(gx, gz));
      float fade = std::exp(-0.075f * tf);
      col = col + V3(0.11f, 0.24f, 0.35f) * (gLine * 0.48f * fade);
      // Soft dark studio contact shadow under PCB footprint
      float bd = std::max(std::fabs(fp.x) - 2.15f, std::fabs(fp.z) - 1.36f);
      float sh = 1.f - 0.55f * (1.f - ss(-0.10f, 0.65f, bd));
      col = col * sh;
    }
  }
  return col;
}

static V3 shadeRay(const V3& ro, const V3& rd, const SceneParams& s, int& outMat) {
  outMat = 0;
  V3 bmin(-2.35f, -1.02f, -1.52f);
  V3 bmax( 2.35f,  1.26f,  1.52f);
  float tN, tF;
  if (!rayAABB(ro, rd, bmin, bmax, tN, tF)) {
    return renderBG(ro, rd);
  }

  float t = tN;
  Hit hit{1e5f, 0, 0};
  bool found = false;
  for (int i = 0; i < 120 && t <= tF; i++) {
    hit = mapScene(ro + rd * t, s);
    if (hit.d < 0.00075f) { found = true; break; }
    t += std::max(hit.d * 0.90f, 0.0012f);
  }
  if (!found) return renderBG(ro, rd);

  outMat = hit.mat;
  V3 p = ro + rd * t;
  V3 n = calcNormal(p, s);
  V3 v = rd * -1.f;

  V3 alb(0.5f, 0.5f, 0.5f);
  V3 emiss(0.f, 0.f, 0.f);
  float rough = 0.4f, metal = 0.05f;

  if (hit.mat == 1) {
    // Rich translucent LPI green solder mask with subtle fiberglass sheen
    float wv = 0.5f + 0.5f * std::sin(p.x * 52.f) * std::sin(p.z * 52.f);
    alb = V3(0.055f, 0.34f, 0.20f) * (0.94f + 0.08f * wv);
    rough = 0.28f; metal = 0.04f;
  } else if (hit.mat == 2) {
    // Thick FR-4 Core with authentic woven glass-cloth cross-hatch texture!
    float weave = 0.5f + 0.5f * std::sin(p.x * 46.f + p.y * 18.f) * std::sin(p.z * 46.f);
    float layers = 0.5f + 0.5f * std::sin(p.y * 90.f);
    alb = V3(0.24f, 0.34f, 0.16f) * (0.86f + 0.16f * weave + 0.08f * layers);
    rough = 0.62f; metal = 0.03f;
  } else if (hit.mat == 3) {
    // Prepreg 3313/7628 olive-gold glass-resin laminate
    float weave = 0.5f + 0.5f * std::sin(p.x * 58.f) * std::sin(p.z * 58.f);
    alb = V3(0.46f, 0.54f, 0.24f) * (0.88f + 0.16f * weave);
    rough = 0.50f; metal = 0.05f;
  } else if (hit.mat == 4) {
    // Inner Solid Copper GND/PWR Plane (rich burnished electroplated copper!)
    alb = {0.82f, 0.36f, 0.11f};
    rough = 0.26f; metal = 0.86f;
  } else if (hit.mat == 5) {
    // Etched Signal Copper Trace (gleaming bright warm PCB copper!)
    alb = {1.00f, 0.52f, 0.14f};
    rough = 0.18f; metal = 0.90f;
    // Crisp bevel edge highlight showing trapezoidal etch angle!
    if (std::fabs(n.z) > 0.25f) alb = alb * 1.16f;
  } else if (hit.mat == 6) {
    // Electric Cyan Differential D+ Signal / Odd-Mode E-Field
    alb = {0.10f, 0.94f, 1.00f};
    emiss = {0.12f, 0.88f, 1.00f};
    rough = 0.18f; metal = 0.05f;
  } else if (hit.mat == 7) {
    // Bright Amber-Gold Differential D- Signal / Thermal Stress Ref Line
    alb = {1.00f, 0.66f, 0.10f};
    emiss = {0.95f, 0.56f, 0.08f};
    rough = 0.18f; metal = 0.05f;
  } else if (hit.mat == 8) {
    // Asymmetric Thermal Stress Highlight (Warm Crimson-Amber glow in 245C Reflow!)
    float pulse = 0.65f + 0.35f * std::sin(s.t * 5.2f + p.x * 2.0f);
    alb = {0.78f, 0.24f, 0.12f};
    emiss = V3(0.52f, 0.14f, 0.04f) * (s.asymBlend * pulse);
    rough = 0.42f; metal = 0.18f;
  } else if (hit.mat == 9) {
    // Balanced Flat Emerald Reference Laser Line
    alb = {0.14f, 0.92f, 0.54f};
    emiss = {0.12f, 0.82f, 0.46f};
    rough = 0.20f; metal = 0.05f;
  }

  // 3-Point Crisp Studio CAD Lighting (ZERO volumetric fog!)
  V3 l1 = norm({0.58f, 0.84f, 0.66f});
  V3 l2 = norm({-0.78f, 0.52f, -0.45f});
  V3 l3 = norm({0.10f, 0.42f, -0.90f});

  float sh = softShadow(p + n * 0.004f, l1, s);
  float ao = calcAO(p, n, s);

  auto shadeLight = [&](const V3& l, const V3& lcol, float shadowFac) -> V3 {
    float ndl = std::max(dot(n, l), 0.f);
    V3 h = norm(l + v);
    float ndh = std::max(dot(n, h), 0.f);
    float ndv = std::max(dot(n, v), 0.001f);
    V3 F0 = lerpv({0.04f, 0.04f, 0.04f}, alb, metal);
    float f = std::pow(1.f - std::max(dot(h, v), 0.f), 5.f);
    V3 F = F0 + (V3(1.f, 1.f, 1.f) - F0) * f;
    float specPow = lerpf(160.f, 12.f, rough * rough);
    float spec = std::pow(ndh, specPow) * (specPow + 8.f) / (8.f * PI) * 0.28f;
    V3 kd = (V3(1.f, 1.f, 1.f) - F) * (1.f - metal);
    return (kd * alb * (1.f / PI) + F * spec) * lcol * (ndl * shadowFac);
  };

  V3 col = V3(0.f, 0.f, 0.f);
  col = col + shadeLight(l1, {3.05f, 2.98f, 2.86f}, sh);
  col = col + shadeLight(l2, {0.95f, 1.32f, 1.85f}, 1.f);
  col = col + shadeLight(l3, {0.82f, 1.05f, 1.30f}, 1.f);

  // Physically tinted conductor reflection so copper gleams warm gold-copper instead of silver!
  V3 rDir = n * (2.f * dot(n, v)) - v;
  V3 env = lerpv({0.09f, 0.13f, 0.20f}, {0.36f, 0.48f, 0.62f}, ss(-0.2f, 0.8f, rDir.y));
  V3 envTint = lerpv({1.f, 1.f, 1.f}, alb * 1.35f, metal);
  float fres = std::pow(1.f - std::max(dot(n, v), 0.f), 4.f);
  col = col + alb * V3(0.28f, 0.32f, 0.38f) * ao + (env * envTint) * (metal * 0.55f + fres * 0.22f) * ao;
  col = col + emiss;

  // ACES Filmic Tone Mapping + sRGB Gamma
  auto aces = [](float x) {
    return clampf((x * (2.51f * x + 0.03f)) / (x * (2.43f * x + 0.59f) + 0.14f), 0.f, 1.f);
  };
  return {std::pow(aces(col.x), 1.f / 2.2f), std::pow(aces(col.y), 1.f / 2.2f), std::pow(aces(col.z), 1.f / 2.2f)};
}

// ----------------------------------------------------------------------------
// ADAPTIVE 4x SUPERSAMPLED NATIVE 1920x1080 FRAME RENDERER
// ----------------------------------------------------------------------------
static void renderFrame(const SceneParams& s, std::vector<uint8_t>& fb) {
  V3 fwd = norm(s.camTgt - s.camPos);
  V3 right = norm(cross(fwd, {0.f, 1.f, 0.f}));
  V3 up = cross(right, fwd);
  float aspect = float(W) / float(H);
  float tanFov = std::tan(s.fov * 0.5f * PI / 180.f);

  std::vector<V3> colBuf(W * H);
  std::vector<int> matBuf(W * H);

  #pragma omp parallel for schedule(dynamic, 12)
  for (int y = 0; y < H; y++) {
    float py = (1.f - 2.f * (y + 0.5f) / float(H)) * tanFov;
    for (int x = 0; x < W; x++) {
      float px = (2.f * (x + 0.5f) / float(W) - 1.f) * aspect * tanFov;
      V3 rd = norm(fwd + right * px + up * py);
      int m = 0;
      colBuf[y * W + x] = shadeRay(s.camPos, rd, s, m);
      matBuf[y * W + x] = m;
    }
  }

  // Adaptive 4x rotated-grid AA on material boundaries and high-contrast edges
  static const float ox[4] = {-0.30f, 0.20f, -0.20f, 0.30f};
  static const float oy[4] = {-0.20f, -0.30f, 0.30f, 0.20f};
  #pragma omp parallel for schedule(dynamic, 12)
  for (int y = 0; y < H; y++) {
    for (int x = 0; x < W; x++) {
      int idx = y * W + x;
      V3 c = colBuf[idx];
      bool edge = false;
      if (x > 0 && x + 1 < W && y > 0 && y + 1 < H) {
        int m0 = matBuf[idx];
        if (matBuf[idx - 1] != m0 || matBuf[idx + 1] != m0 ||
            matBuf[idx - W] != m0 || matBuf[idx + W] != m0) {
          edge = true;
        } else {
          V3 dc = (colBuf[idx - 1] - c) * (colBuf[idx - 1] - c) +
                  (colBuf[idx + 1] - c) * (colBuf[idx + 1] - c) +
                  (colBuf[idx - W] - c) * (colBuf[idx - W] - c) +
                  (colBuf[idx + W] - c) * (colBuf[idx + W] - c);
          if (dc.x + dc.y + dc.z > 0.018f) edge = true;
        }
      }
      if (edge) {
        V3 acc(0.f, 0.f, 0.f);
        for (int k = 0; k < 4; k++) {
          float px = (2.f * (x + 0.5f + ox[k]) / float(W) - 1.f) * aspect * tanFov;
          float py = (1.f - 2.f * (y + 0.5f + oy[k]) / float(H)) * tanFov;
          V3 rd = norm(fwd + right * px + up * py);
          int dm = 0;
          acc = acc + shadeRay(s.camPos, rd, s, dm);
        }
        c = acc * 0.25f;
      }
      fb[idx * 3 + 0] = (uint8_t)clampf(c.x * 255.f + 0.5f, 0.f, 255.f);
      fb[idx * 3 + 1] = (uint8_t)clampf(c.y * 255.f + 0.5f, 0.f, 255.f);
      fb[idx * 3 + 2] = (uint8_t)clampf(c.z * 255.f + 0.5f, 0.f, 255.f);
    }
  }
}

// ----------------------------------------------------------------------------
// SCENE CHOREOGRAPHY
// ----------------------------------------------------------------------------
static SceneParams evalScene1(float t) {
  // 0.0 .. 9.0s: Dramatic macro sweep over the 4-Layer 62-mil Balanced Stackup Cutaway!
  SceneParams s{};
  s.boardType = 0;
  s.t = t;
  // Subtle opening layer-breathe reveal (0.0 -> 0.42 -> 0.0) so viewer immediately grasps multi-layer architecture!
  float eIn = ss(1.4f, 3.6f, t);
  float eOut = 1.f - ss(5.4f, 7.6f, t);
  s.explodeAmt = 0.46f * eIn * eOut;
  s.bowAmt = 0.f;
  s.asymBlend = 0.f;
  float ang = lerpf(-0.46f, 0.34f, ss(0.f, 9.f, t));
  float rad = lerpf(5.05f, 4.75f, ss(0.f, 9.f, t));
  float camY = lerpf(2.05f, 1.82f, ss(0.f, 9.f, t));
  s.camPos = {std::sin(ang) * rad, camY, std::cos(ang) * rad};
  s.camTgt = {0.f, 0.04f, -0.04f};
  s.fov = 37.f;
  return s;
}

static SceneParams evalScene4(float t) {
  // 0.0 .. 21.0s (630 frames): Full-Screen 3D Stackup, Warpage & High-Speed Stripline Lab!
  //   0.0 ..  6.5s: Board 0 — 4L Balanced Diff Microstrip Cutaway + FULL Exploded View (explode 0 -> 0.72 -> 0)
  //   6.5 .. 13.5s: Board 1 — Thermal Reflow Warpage Simulator (245C Asymmetric BOW -> Symmetric FLAT!)
  //  13.5 .. 21.0s: Board 2 — 6-Layer High-Speed Buried Diff Stripline Cutaway (100 Ohm · W=3.62 mil)
  SceneParams s{};
  s.t = t;
  s.fov = 37.f;
  if (t < 6.5f) {
    float u = t / 6.5f;
    s.boardType = 0;
    s.explodeAmt = 0.72f * ss(0.10f, 0.42f, u) * (1.f - ss(0.68f, 0.94f, u));
    float ang = lerpf(-0.40f, 0.38f, u);
    float rad = lerpf(4.95f, 5.55f, s.explodeAmt);
    s.camPos = {std::sin(ang) * rad, lerpf(1.85f, 2.25f, s.explodeAmt), std::cos(ang) * rad};
    s.camTgt = {0.f, 0.04f, -0.05f};
  } else if (t < 13.5f) {
    float u = (t - 6.5f) / 7.0f;
    s.boardType = 1;
    // 0.0..0.46: Asymmetric high-warp 245C bow!  0.46..0.64: Smooth snap to razor-flat balanced stackup!
    float kFix = ss(0.46f, 0.64f, u);
    s.asymBlend = 1.f - kFix;
    s.bowAmt = (1.f - kFix) * (0.38f + 0.04f * std::sin(t * 2.6f));
    float ang = lerpf(-0.32f, 0.32f, u);
    s.camPos = {std::sin(ang) * 5.25f, 1.55f, std::cos(ang) * 5.25f};
    s.camTgt = {0.f, 0.02f, 0.f};
  } else {
    float u = (t - 13.5f) / 7.5f;
    s.boardType = 2;
    float ang = lerpf(-0.36f, 0.36f, u);
    s.camPos = {std::sin(ang) * 4.85f, 1.82f, std::cos(ang) * 4.85f};
    s.camTgt = {0.f, 0.05f, 0.14f};
  }
  return s;
}

static void savePPM(const std::string& path, const std::vector<uint8_t>& fb) {
  FILE* f = std::fopen(path.c_str(), "wb");
  std::fprintf(f, "P6\n%d %d\n255\n", W, H);
  std::fwrite(fb.data(), 1, fb.size(), f);
  std::fclose(f);
}

int main(int argc, char** argv) {
  if (argc < 2) return 1;
  std::string mode = argv[1];
  std::vector<uint8_t> fb(W * H * 3);

  if (mode == "preview") {
    std::string dir = (argc >= 3) ? argv[2] : "/tmp/stk_3d_prev";
    // 1. Hero 4L monolithic cutaway (doubles as embedded 3D Viewport inside our 4K UI!)
    SceneParams p0 = evalScene1(0.6f);
    p0.explodeAmt = 0.0f;
    p0.camPos = {-2.15f, 1.85f, 4.15f};
    renderFrame(p0, fb);
    savePPM(dir + "/app_vp_3d.ppm", fb);

    // 2. 4L Exploded View
    renderFrame(evalScene4(3.2f), fb);
    savePPM(dir + "/p1_4l_exploded.ppm", fb);

    // 3. Thermal Reflow Warpage — Asymmetric HIGH WARP
    renderFrame(evalScene4(8.2f), fb);
    savePPM(dir + "/p2_warp_high.ppm", fb);

    // 4. Thermal Reflow Warpage — Balanced FLAT LOW WARP
    renderFrame(evalScene4(12.0f), fb);
    savePPM(dir + "/p3_warp_flat.ppm", fb);

    // 5. 6-Layer High-Speed Buried Diff Stripline Cutaway
    renderFrame(evalScene4(17.2f), fb);
    savePPM(dir + "/p4_6l_stripline.ppm", fb);
    return 0;
  }

  int total = (argc >= 3) ? std::atoi(argv[2]) : (mode == "scene1" ? 270 : 630);
  int iStart = (argc >= 4) ? std::atoi(argv[3]) : 0;
  int iEnd = (argc >= 5) ? std::atoi(argv[4]) : total;
  for (int i = iStart; i < iEnd; i++) {
    float t = i / 30.f;
    SceneParams sp = (mode == "scene1") ? evalScene1(t) : evalScene4(t);
    renderFrame(sp, fb);
    std::fwrite(fb.data(), 1, fb.size(), stdout);
    if (((i - iStart) + 1) % 60 == 0 || i + 1 == iEnd) {
      std::fprintf(stderr, "[stk_render_3d:%s] %d/%d frames (%.1f%%)\n",
                   mode.c_str(), i + 1, total, 100.f * (i + 1) / total);
    }
  }
  return 0;
}
