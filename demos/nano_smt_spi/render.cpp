// Nano Code2Video (C++17 + FFmpeg): SMT Stencil Printing & Koh Young True 3D SPI
// Spec: 1280x720 @ 30fps, 16.0s (480 frames), 44100 Hz stereo PCM WAV
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>
#ifdef _OPENMP
#include <omp.h>
#endif

constexpr int W = 1280, H = 720, FPS = 30, SR = 44100;
constexpr double DUR = 16.0;
constexpr int N_FRAMES = 480;     // exact round(DUR * FPS)
constexpr int N_SAMPLES = 705600; // exact round(DUR * SR)
constexpr float PI = 3.14159265359f;
constexpr float TAU = 6.28318530718f;

struct V3 {
  float x, y, z;
  V3(float a = 0, float b = 0, float c = 0) : x(a), y(b), z(c) {}
  V3 operator+(const V3& o) const { return {x + o.x, y + o.y, z + o.z}; }
  V3 operator-(const V3& o) const { return {x - o.x, y - o.y, z - o.z}; }
  V3 operator*(float s) const { return {x * s, y * s, z * s}; }
  V3 operator*(const V3& o) const { return {x * o.x, y * o.y, z * o.z}; }
  V3 operator/(float s) const { return {x / s, y / s, z / s}; }
};

static inline float dot(V3 a, V3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline V3 cross(V3 a, V3 b) {
  return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}
static inline float len(V3 a) { return std::sqrt(dot(a, a)); }
static inline V3 norm(V3 a) { float l = len(a); return l > 1e-7f ? a / l : V3(0, 1, 0); }
static inline float clampf(float v, float a, float b) { return v < a ? a : (v > b ? b : v); }
static inline float lerpf(float a, float b, float t) { return a + (b - a) * t; }
static inline V3 lerpv(V3 a, V3 b, float t) { return a + (b - a) * t; }
static inline float ss(float a, float b, float x) {
  float t = clampf((x - a) / (b - a), 0.f, 1.f);
  return t * t * (3.f - 2.f * t);
}

// ============================================================================
// Declarative SHOTS table (4 Cinematic Acts)
// ============================================================================
struct Shot {
  float t0, t1;
  V3 p0, p1, k0, k1;
  float fov;
  const char* actTag;
  const char* title;
  const char* sub;
};

static const Shot SHOTS[4] = {
  {0.0f, 4.0f, {5.4f, 4.0f, 5.9f}, {3.9f, 2.85f, 4.6f}, {0.0f, 0.20f, 0.0f}, {0.0f, 0.22f, 0.0f}, 36.f,
   "ACT 01 / 04", "IPC-7525B STENCIL ASSEMBLY", "FR-4 COUPON  |  ENIG PADS  |  0.12MM 304 STAINLESS FOIL"},
  {4.0f, 8.0f, {4.5f, 2.35f, 3.65f}, {3.6f, 2.0f, 4.25f}, {0.0f, 0.36f, -0.35f}, {0.0f, 0.34f, 0.35f}, 35.f,
   "ACT 02 / 04", "60 DEG SQUEEGEE PRINT STROKE", "THIXOTROPIC SAC305 ROLLING FILL  |  APERTURE AR 0.72"},
  {8.0f, 12.0f, {3.6f, 2.15f, 4.45f}, {1.45f, 0.96f, 2.82f}, {0.0f, 0.36f, 0.08f}, {0.0f, 0.19f, 0.62f}, 34.f,
   "ACT 03 / 04", "SNAP-OFF & 5-BALL RULE", "CLEAN 90% TRANSFER  |  5.6 TYPE-4 SPHERES ACROSS W"},
  {12.0f, 16.0f, {4.35f, 3.25f, 5.55f}, {3.55f, 3.45f, 4.95f}, {0.18f, 0.50f, 0.0f}, {0.24f, 0.46f, 0.0f}, 37.f,
   "ACT 04 / 04", "KOH YOUNG TRUE 3D SPI SCAN", "DUAL MOIRE FRINGE PROJECTION  |  h = 108 um  |  PASS"},
};

struct State {
  float t, foilY, foilVis, bladeZ, bladeVis, fillZ, ballsVis, spiHeadY, spiVis, scanZ, spiReveal, passVis;
};

static constexpr float PAD_X[3] = {-1.55f, 0.0f, 1.55f};
static constexpr float PAD_HW = 0.44f, PAD_HL = 0.92f;
static constexpr float PAD_TOP = 0.068f;
static constexpr float FOIL_T = 0.22f;    // realistic sleek 0.12mm macro foil proportion!
static constexpr float DEPOSIT_H = 0.20f; // 90% transfer efficiency (108 um)

static State evalState(float t) {
  State s{};
  s.t = t;
  // Stencil seated during Acts 1-2, lifts cleanly in Act 3a (8.05..9.6s), exits smoothly above frame (9.7..10.5s)
  float lift1 = ss(8.05f, 9.55f, t);
  float lift2 = ss(9.65f, 10.65f, t);
  s.foilY = PAD_TOP + lift1 * 0.95f + lift2 * 2.85f;
  s.foilVis = 1.f - ss(10.35f, 10.75f, t);

  // Squeegee sweeps smoothly across full stencil in Act 2
  float sw = ss(4.20f, 7.60f, t);
  s.bladeZ = lerpf(-1.82f, 1.82f, sw);
  s.bladeVis = ss(3.85f, 4.18f, t) * (1.f - ss(7.65f, 8.00f, t));
  // Paste fills cleanly BEHIND the 60-deg blade tip (never ahead of it!)
  s.fillZ = t < 4.20f ? -3.0f : (t > 7.60f ? 3.0f : s.bladeZ - 0.02f);

  // SAC305 5-Ball micro-spheres reveal ONLY once stencil begins lifting in Act 3 (zero mid-stroke pop-in!)
  s.ballsVis = ss(8.10f, 8.65f, t);

  // Koh Young KY8030 Optical Gantry Head descends in Act 4 and sweeps 100% of PCB (-1.95..+2.05) by t=14.8s
  float spIn = ss(11.85f, 12.55f, t);
  s.spiVis = spIn;
  s.spiHeadY = lerpf(3.40f, 1.54f, spIn);
  float sc = ss(12.40f, 14.85f, t);
  s.scanZ = lerpf(-1.95f, 2.05f, sc);
  s.spiReveal = spIn;
  s.passVis = ss(14.70f, 15.15f, t);
  return s;
}

static V3 kyColor(float h) {
  h = clampf(h, 0.f, 1.f);
  if (h < 0.22f) { float u = h / 0.22f; return V3(12 + 12 * u, 36 + 132 * u, 178 + 70 * u) / 255.f; }
  if (h < 0.48f) { float u = (h - 0.22f) / 0.26f; return V3(24 + 28 * u, 168 + 64 * u, 248 - 170 * u) / 255.f; }
  if (h < 0.76f) { float u = (h - 0.48f) / 0.28f; return V3(52 + 196 * u, 232 - 22 * u, 78 - 64 * u) / 255.f; }
  float u = (h - 0.76f) / 0.24f;
  return V3(248 + 7 * u, 210 - 164 * u, 14 + 20 * u) / 255.f;
}

// ============================================================================
// Pure Exact Continuous SDF Primitives (ZERO bounding-box discontinuities!)
// ============================================================================
static inline float sdBox(V3 p, V3 b) {
  V3 q = {std::fabs(p.x) - b.x, std::fabs(p.y) - b.y, std::fabs(p.z) - b.z};
  V3 mx = {std::max(q.x, 0.f), std::max(q.y, 0.f), std::max(q.z, 0.f)};
  return len(mx) + std::min(std::max(q.x, std::max(q.y, q.z)), 0.f);
}

static inline float sdCylY(V3 p, float r, float h) {
  float dx = std::hypot(p.x, p.z) - r, dy = std::fabs(p.y) - h;
  return std::min(std::max(dx, dy), 0.f) + std::hypot(std::max(dx, 0.f), std::max(dy, 0.f));
}

static inline float sdCylX(V3 p, float r, float h) {
  float dy = std::hypot(p.y, p.z) - r, dx = std::fabs(p.x) - h;
  return std::min(std::max(dx, dy), 0.f) + std::hypot(std::max(dx, 0.f), std::max(dy, 0.f));
}

static inline float sdTorusY(V3 p, float R, float r) {
  return std::hypot(std::hypot(p.x, p.z) - R, p.y) - r;
}

static inline float sdPasteBrick(V3 p, float hw, float hl, float h) {
  float yFrac = clampf((p.y + h) / (2.f * h), 0.f, 1.f);
  float inset = yFrac * 0.048f; // authentic ~70 deg release wall taper
  return sdBox(p, {hw - inset, h, hl - inset}) - 0.012f;
}

// Analytic Ray-AABB intersection (strictly outside mapScene — ZERO phantom shadows!)
static inline bool intersectAABB(V3 ro, V3 rd, V3 bmin, V3 bmax, float& tNear, float& tFar) {
  float t0 = 0.001f, t1 = 28.f;
  auto slab = [&](float o, float d, float mn, float mx) {
    if (std::fabs(d) < 1e-7f) return o >= mn && o <= mx;
    float inv = 1.f / d;
    float a = (mn - o) * inv, b = (mx - o) * inv;
    if (a > b) std::swap(a, b);
    t0 = std::max(t0, a);
    t1 = std::min(t1, b);
    return t0 <= t1;
  };
  if (!slab(ro.x, rd.x, bmin.x, bmax.x)) return false;
  if (!slab(ro.y, rd.y, bmin.y, bmax.y)) return false;
  if (!slab(ro.z, rd.z, bmin.z, bmax.z)) return false;
  tNear = t0; tFar = t1;
  return true;
}

struct Hit { float d; int mat; };
static inline void takeMin(Hit& best, float d, int m) {
  if (d < best.d) { best.d = d; best.mat = m; }
}

// Material IDs:
// 0=floor, 1=fr4, 2=mask, 3=copper, 4=gold, 5=paste, 6=solderBall,
// 7=stencilSteel, 8=squeegeeSteel, 9=anodizedDark, 10=pasteRoll, 11=spiLed, 12=silkWhite, 13=titaniumTrim
static Hit mapScene(V3 p, const State& s) {
  Hit h = {p.y + 0.56f, 0}; // Studio dark CAD floor

  // 1. FR-4 PCB Core + Bottom Ground Plane + Emerald LPI Solder Mask with 3 recessed NSMD windows
  takeMin(h, sdBox(p - V3(0, -0.23f, 0), {2.55f, 0.23f, 1.98f}) - 0.008f, 1);
  takeMin(h, sdBox(p - V3(0, -0.49f, 0), {2.56f, 0.025f, 1.99f}), 3);

  float dMask = sdBox(p - V3(0, 0.022f, 0), {2.54f, 0.022f, 1.97f});
  for (int i = 0; i < 3; i++) {
    float hole = sdBox(p - V3(PAD_X[i], 0.025f, 0), {PAD_HW + 0.085f, 0.06f, PAD_HL + 0.085f});
    dMask = std::max(dMask, -hole);
  }
  takeMin(h, dMask, 2);
  takeMin(h, sdCylY(p - V3(-2.12f, 0.048f, 1.58f), 0.085f, 0.006f), 12);

  for (int i = 0; i < 3; i++) {
    float px = PAD_X[i];
    takeMin(h, sdBox(p - V3(px, 0.028f, 0), {PAD_HW + 0.016f, 0.028f, PAD_HL + 0.016f}), 3);
    takeMin(h, sdBox(p - V3(px, 0.060f, 0), {PAD_HW, 0.008f, PAD_HL}), 4);
    takeMin(h, sdBox(p - V3(px, 0.018f, -1.42f), {0.065f, 0.016f, 0.50f}), 3);
  }

  // 2. Printed 70-deg Solder Paste Deposits (filled behind squeegee blade)
  if (s.fillZ > -PAD_HL) {
    float zFront = std::min(PAD_HL - 0.02f, s.fillZ);
    float zBack = -(PAD_HL - 0.02f);
    if (zFront > zBack + 0.03f) {
      float zMid = 0.5f * (zFront + zBack);
      float zHalf = 0.5f * (zFront - zBack);
      float curH = DEPOSIT_H * 0.5f;
      for (int i = 0; i < 3; i++) {
        V3 q = p - V3(PAD_X[i], PAD_TOP + curH, zMid);
        float dBr = sdPasteBrick(q, PAD_HW - 0.024f, zHalf, curH);
        if (s.spiReveal > 0.01f && p.y > PAD_TOP + DEPOSIT_H - 0.04f) {
          float nx = clampf((p.x - PAD_X[i]) / (PAD_HW - 0.03f), -1.f, 1.f);
          float nz = clampf(p.z / (PAD_HL - 0.03f), -1.f, 1.f);
          float edge = std::max(std::fabs(nx), std::fabs(nz));
          dBr -= std::exp(-std::pow((edge - 0.80f) / 0.11f, 2.f)) * 0.010f;
        }
        takeMin(h, dBr, 5);
      }
    }
  }

  // 3. Authentic Hexagonal Close-Packed J-STD-005 Type-4 SAC305 Micro-Spheres (5-Ball Rule — Act 3+)
  if (s.ballsVis > 0.05f) {
    float dSphBox = sdBox(p - V3(0.f, PAD_TOP + DEPOSIT_H * 0.5f, PAD_HL - 0.02f), {0.48f, 0.17f, 0.16f});
    if (dSphBox < h.d) {
      const float r = 0.066f * s.ballsVis;
      // Bottom row: 5 tightly touching spheres spanning full aperture width W!
      for (int cx = 0; cx < 5; cx++) {
        float xB = -0.304f + cx * 0.152f;
        takeMin(h, len(p - V3(xB, PAD_TOP + r * 0.96f, PAD_HL - 0.015f)) - r, 6);
      }
      // Upper staggered HCP row: 4 spheres nested cleanly in the valleys at 70-deg wall taper!
      for (int cx = 0; cx < 4; cx++) {
        float xB = -0.228f + cx * 0.152f;
        takeMin(h, len(p - V3(xB, PAD_TOP + r * 2.38f, PAD_HL - 0.044f)) - r * 0.94f, 6);
      }
    }
  }

  // 4. Sleek Brushed 304 Stainless-Steel Stencil Foil (IPC-7525B Fig. 1 front-open U-cut)
  if (s.foilVis > 0.05f) {
    float cy = s.foilY + FOIL_T * 0.5f;
    float dFoil = sdBox(p - V3(0, cy, 0), {2.42f, FOIL_T * 0.5f, 1.76f}) - 0.008f;
    float hL = sdBox(p - V3(PAD_X[0], cy, 0), {PAD_HW - 0.01f, FOIL_T, PAD_HL - 0.01f});
    float hR = sdBox(p - V3(PAD_X[2], cy, 0), {PAD_HW - 0.01f, FOIL_T, PAD_HL - 0.01f});
    float hC = sdBox(p - V3(0.0f, cy, 0.44f), {PAD_HW - 0.01f, FOIL_T, PAD_HL + 0.45f});
    dFoil = std::max(dFoil, -std::min(hC, std::min(hL, hR)));
    takeMin(h, dFoil, 7);

    // 5. 60-degree Stainless-Steel Squeegee Blade + Anodized Holder + Rolling Paste Fillet
    if (s.bladeVis > 0.05f) {
      float topFoil = s.foilY + FOIL_T;
      V3 bp = p - V3(0, topFoil + 0.34f, s.bladeZ - 0.14f);
      constexpr float ca = 0.8660254f, sa = 0.5f;
      V3 br = {bp.x, bp.y * ca - bp.z * sa, bp.y * sa + bp.z * ca};
      takeMin(h, sdBox(br, {2.12f, 0.38f, 0.024f}) - 0.004f, 8);
      takeMin(h, sdBox(p - V3(0, topFoil + 0.68f, s.bladeZ - 0.32f), {2.18f, 0.095f, 0.105f}) - 0.008f, 9);
      takeMin(h, sdCylX(p - V3(0, topFoil + 0.105f, s.bladeZ + 0.085f), 0.105f, 2.04f), 10);
    }
  }

  // 6. Authentic Industrial Koh Young KY8030-3 Optical Gantry Head (Visible from above & side!)
  if (s.spiVis > 0.05f) {
    V3 hp = p - V3(0, s.spiHeadY, 0.05f);
    float dHeadBox = sdBox(hp, {1.15f, 0.45f, 0.72f});
    if (dHeadBox < h.d) {
      // Main dark-anodized machined metrology chassis + brushed titanium top trim rails
      takeMin(h, sdBox(hp, {0.84f, 0.14f, 0.44f}) - 0.018f, 9);
      takeMin(h, sdBox(hp - V3(0, 0.16f, 0), {0.42f, 0.05f, 0.32f}) - 0.010f, 13);
      // Visible glowing cyan status LED strip wrapping around chassis mid-bezel!
      takeMin(h, sdBox(hp - V3(0, 0.02f, 0), {0.865f, 0.022f, 0.465f}) - 0.004f, 11);
      // Glowing cyan IR-RGB circular dome ring beneath housing
      takeMin(h, sdTorusY(hp - V3(0, -0.175f, 0), 0.36f, 0.032f), 11);
      // Twin angled metallic Moire projector barrels aimed INWARD toward the center SMT pad!
      for (float sgn : {-1.f, 1.f}) {
        V3 lp = hp - V3(sgn * 0.88f, -0.06f, 0.f);
        float c = 0.906f, sn = sgn * 0.422f;
        V3 lr = {lp.x * c - lp.y * sn, lp.x * sn + lp.y * c, lp.z};
        takeMin(h, sdCylY(lr, 0.13f, 0.145f) - 0.008f, 13);
        takeMin(h, sdCylY(lr - V3(0, -0.14f, 0), 0.10f, 0.025f), 11);
      }
    }
  }
  return h;
}

static V3 calcNormal(V3 p, const State& s) {
  constexpr float e = 0.0012f;
  return norm({
    mapScene(p + V3(e, 0, 0), s).d - mapScene(p - V3(e, 0, 0), s).d,
    mapScene(p + V3(0, e, 0), s).d - mapScene(p - V3(0, e, 0), s).d,
    mapScene(p + V3(0, 0, e), s).d - mapScene(p - V3(0, 0, e), s).d,
  });
}

// Clean improved iq soft shadows (ZERO step-quantization rings!)
static float calcShadow(V3 ro, V3 rd, const State& s) {
  float res = 1.0f, ph = 1e20f, t = 0.025f;
  for (int i = 0; i < 28; i++) {
    float h = mapScene(ro + rd * t, s).d;
    if (h < 0.001f) return 0.18f;
    float y = (h * h) / (2.f * ph);
    float d = std::sqrt(std::max(0.f, h * h - y * y));
    res = std::min(res, 12.f * d / std::max(0.001f, t - y));
    ph = h;
    t += clampf(h, 0.015f, 0.65f);
    if (t > 7.5f) break;
  }
  return clampf(res, 0.18f, 1.0f);
}

static float calcAO(V3 p, V3 n, const State& s) {
  float occ = 0.f, sc = 1.f;
  for (int i = 1; i <= 4; i++) {
    float h = 0.032f * i;
    occ += (h - mapScene(p + n * h, s).d) * sc;
    sc *= 0.58f;
  }
  return clampf(1.f - 2.4f * occ, 0.28f, 1.f);
}

static V3 envColor(V3 d) {
  float up = clampf(d.y * 0.5f + 0.5f, 0.f, 1.f);
  V3 col = lerpv({0.016f, 0.025f, 0.042f}, {0.085f, 0.135f, 0.21f}, up * up);
  float box1 = std::pow(clampf(dot(d, norm({0.55f, 0.78f, 0.45f})), 0.f, 1.f), 28.f);
  float box2 = std::pow(clampf(dot(d, norm({-0.65f, 0.55f, -0.45f})), 0.f, 1.f), 18.f);
  return col + V3(1.0f, 0.96f, 0.88f) * (box1 * 1.45f) + V3(0.42f, 0.76f, 1.0f) * (box2 * 0.68f);
}

static V3 evalSpiSurface(V3 p) {
  float px = (p.x < -0.78f) ? PAD_X[0] : (p.x > 0.78f ? PAD_X[2] : PAD_X[1]);
  float nx = clampf((p.x - px) / (PAD_HW - 0.02f), -1.f, 1.f);
  float nz = clampf(p.z / (PAD_HL - 0.02f), -1.f, 1.f);
  float edge = std::max(std::fabs(nx), std::fabs(nz));
  float hNorm = clampf((p.y - PAD_TOP) / (DEPOSIT_H * 1.48f), 0.04f, 0.88f);
  if (p.y > PAD_TOP + DEPOSIT_H - 0.032f) {
    float rim = std::exp(-std::pow((edge - 0.80f) / 0.10f, 2.f)) * 0.23f;
    hNorm = clampf(0.52f + rim + 0.03f * std::cos(nx * 2.5f) * std::cos(nz * 2.5f), 0.05f, 0.92f);
  }
  V3 c = kyColor(hNorm);
  float gx = std::fabs(std::fmod(std::fabs(p.x - px) * 14.f + 0.5f, 1.f) - 0.5f);
  float gz = std::fabs(std::fmod(std::fabs(p.z) * 14.f + 0.5f, 1.f) - 0.5f);
  if (gx < 0.065f || gz < 0.065f) c = c * 0.48f;
  return c;
}

static V3 shadeRay(V3 ro, V3 rd, const State& s) {
  float t = 25.f;
  int mat = -1;

  // 1. Exact analytic floor plane intersection y = -0.56 (instant!)
  if (rd.y < -1e-5f) {
    float tf = (-0.56f - ro.y) / rd.y;
    if (tf > 0.01f && tf < t) { t = tf; mat = 0; }
  }

  // 2. Analytic AABB test around hero assembly -> march ONLY inside the box!
  float t0, t1;
  float maxY = std::max(s.foilVis > 0.05f ? s.foilY + 1.25f : 0.65f,
                        s.spiVis > 0.05f ? s.spiHeadY + 0.45f : 0.65f);
  if (intersectAABB(ro, rd, {-2.68f, -0.55f, -2.10f}, {2.68f, maxY, 2.10f}, t0, t1)) {
    float tm = t0;
    float tLimit = std::min(t, t1 + 0.02f);
    for (int i = 0; i < 92; i++) {
      Hit h = mapScene(ro + rd * tm, s);
      if (h.d < 0.0008f) { t = tm; mat = h.mat; break; }
      tm += h.d;
      if (tm > tLimit) break;
    }
  }

  V3 col = envColor(rd);
  if (mat >= 0) {
    V3 p = ro + rd * t;
    V3 n = (mat == 0) ? V3(0, 1, 0) : calcNormal(p, s);
    V3 v = rd * -1.f;

    V3 alb(0.5f, 0.5f, 0.5f), emi(0, 0, 0);
    float metal = 0.05f, rough = 0.45f, spiMode = 0.f;

    if (mat == 0) {
      float g1 = std::min(std::fabs(std::fmod(std::fabs(p.x) + 0.5f, 1.f) - 0.5f),
                          std::fabs(std::fmod(std::fabs(p.z) + 0.5f, 1.f) - 0.5f));
      float line = (1.f - ss(0.0f, 0.015f, g1)) * std::exp(-0.045f * (p.x * p.x + p.z * p.z));
      alb = V3(0.020f, 0.031f, 0.049f) + V3(0.07f, 0.15f, 0.25f) * line;
      metal = 0.14f; rough = 0.40f;
    } else if (mat == 1) {
      float wv = 0.5f + 0.5f * std::sin(p.x * 32.f) * std::sin(p.z * 32.f);
      alb = lerpv({0.27f, 0.32f, 0.15f}, {0.37f, 0.43f, 0.22f}, wv);
      rough = 0.72f;
    } else if (mat == 2) {
      float wv = 0.5f + 0.5f * std::sin(p.x * 40.f) * std::sin(p.z * 40.f);
      alb = lerpv({0.036f, 0.21f, 0.11f}, {0.064f, 0.29f, 0.155f}, wv);
      if (s.spiReveal > 0.01f && p.z < s.scanZ) {
        float m = s.spiReveal * ss(s.scanZ, s.scanZ - 0.18f, p.z) * 0.80f;
        alb = lerpv(alb, {0.03f, 0.10f, 0.44f}, m);
      }
      metal = 0.06f; rough = 0.34f;
    } else if (mat == 3) {
      alb = {0.85f, 0.45f, 0.19f}; metal = 0.88f; rough = 0.22f;
    } else if (mat == 4) {
      alb = {0.97f, 0.77f, 0.21f}; metal = 0.95f; rough = 0.15f;
    } else if (mat == 5) {
      float grain = 0.5f + 0.5f * std::sin(p.x * 65.f + p.z * 53.f) * std::cos(p.z * 61.f - p.y * 75.f);
      V3 rawPaste = lerpv({0.31f, 0.35f, 0.40f}, {0.45f, 0.49f, 0.55f}, grain);
      float scanned = (s.spiReveal > 0.01f) ? s.spiReveal * ss(s.scanZ + 0.04f, s.scanZ - 0.12f, p.z) : 0.f;
      if (scanned > 0.01f) {
        V3 spiCol = evalSpiSurface(p);
        alb = lerpv(rawPaste, spiCol, scanned);
        spiMode = scanned;
        metal = lerpf(0.72f, 0.06f, scanned);
        rough = lerpf(0.32f, 0.58f, scanned);
      } else {
        alb = rawPaste; metal = 0.72f; rough = 0.32f;
      }
    } else if (mat == 6) {
      V3 rawBall = {0.85f, 0.89f, 0.95f};
      float scanned = (s.spiReveal > 0.01f) ? s.spiReveal * ss(s.scanZ + 0.04f, s.scanZ - 0.12f, p.z) : 0.f;
      if (scanned > 0.01f) {
        alb = lerpv(rawBall, evalSpiSurface(p), scanned * 0.85f);
        spiMode = scanned * 0.72f;
        metal = lerpf(0.95f, 0.25f, scanned);
        rough = lerpf(0.13f, 0.36f, scanned);
      } else {
        alb = rawBall; metal = 0.95f; rough = 0.13f;
      }
    } else if (mat == 7) { // Silky-smooth brushed 304 stainless steel (ZERO aliasing!)
      float brush = 0.5f + 0.5f * std::sin(p.z * 14.f);
      alb = lerpv({0.73f, 0.78f, 0.84f}, {0.82f, 0.86f, 0.91f}, brush * 0.30f + 0.35f);
      if (std::fabs(n.y) < 0.5f && std::fabs(p.x) < 2.2f && std::fabs(p.z) < 1.5f) {
        alb = lerpv(alb, {0.36f, 0.82f, 0.88f}, 0.28f); // crisp laser-cut sidewall sheen
      }
      metal = 0.91f; rough = 0.19f;
    } else if (mat == 8) {
      alb = {0.86f, 0.90f, 0.94f}; metal = 0.94f; rough = 0.14f;
    } else if (mat == 9) {
      alb = {0.11f, 0.14f, 0.19f}; metal = 0.72f; rough = 0.26f;
    } else if (mat == 10) {
      float swirl = 0.5f + 0.5f * std::sin(p.x * 22.f + p.y * 40.f + s.t * 8.f);
      alb = lerpv({0.25f, 0.29f, 0.35f}, {0.40f, 0.44f, 0.50f}, swirl);
      metal = 0.76f; rough = 0.28f;
    } else if (mat == 11) {
      alb = {0.22f, 0.88f, 1.0f}; emi = {0.45f, 1.65f, 2.20f}; metal = 0.1f; rough = 0.2f;
    } else if (mat == 12) {
      alb = {0.93f, 0.95f, 0.97f}; metal = 0.0f; rough = 0.5f;
    } else if (mat == 13) { // Machined brushed titanium optical trim & lens barrels
      alb = {0.58f, 0.64f, 0.72f}; metal = 0.88f; rough = 0.22f;
    }

    V3 l1 = norm({0.55f, 0.86f, 0.52f});
    V3 l2 = norm({-0.70f, 0.48f, -0.52f});
    float sh = calcShadow(p + n * 0.005f, l1, s);
    float ao = (mat == 0) ? 1.f : calcAO(p, n, s);

    float ndl1 = std::max(dot(n, l1), 0.f);
    float ndl2 = std::max(dot(n, l2), 0.f);
    V3 h1 = norm(l1 + v);
    float specPow = lerpf(96.f, 10.f, rough);
    float spec1 = std::pow(std::max(dot(n, h1), 0.f), specPow) * lerpf(1.35f, 0.18f, rough);

    V3 rDir = rd - n * (2.f * dot(rd, n));
    V3 envR = envColor(rDir);
    float fres = 0.04f + 0.96f * std::pow(1.f - std::max(dot(n, v), 0.f), 4.f);

    V3 diff = alb * (1.f - metal * 0.82f);
    V3 specTint = lerpv({1.f, 1.f, 1.f}, alb, metal);
    V3 lit = diff * (V3(1.04f, 1.00f, 0.93f) * (ndl1 * sh * 1.40f) +
                     V3(0.45f, 0.65f, 0.88f) * (ndl2 * 0.48f) +
                     V3(0.18f, 0.24f, 0.32f) * ao)
           + specTint * (V3(1.0f, 0.97f, 0.90f) * (spec1 * sh) + envR * ((metal * 0.72f + fres * 0.42f) * ao))
           + emi;

    if (spiMode > 0.01f) {
      V3 spiCrisp = alb * (0.44f + 0.56f * ndl1 * sh) * ao + V3(0.06f, 0.08f, 0.10f) * spec1;
      col = lerpv(lit, spiCrisp, spiMode);
    } else {
      col = lit;
    }

    // Active cyan laser scan line across PCB & paste while scanning (z in [-1.95..1.95])
    if (s.spiReveal > 0.05f && std::fabs(s.scanZ) < 1.98f && std::fabs(p.x) < 2.48f && p.y > -0.02f && p.y < 0.48f) {
      float dz = std::fabs(p.z - s.scanZ);
      float beam = std::exp(-dz * dz * 950.f) * s.spiReveal;
      float fringe = 0.65f + 0.35f * std::sin(p.x * 42.f + s.t * 14.f);
      col = col + V3(0.20f, 0.92f, 1.18f) * (beam * fringe * 1.55f);
    }

    float fog = 1.f - std::exp(-0.0028f * t * t);
    col = lerpv(col, {0.020f, 0.032f, 0.052f}, clampf(fog, 0.f, 1.f));
  }

  // Dual-Direction Sinusoidal Moire Structured-Light Curtains projecting from Twin Flank Lenses!
  if (s.spiReveal > 0.05f && std::fabs(s.scanZ) < 1.98f && std::fabs(rd.z) > 1e-4f) {
    float tz = (s.scanZ - ro.z) / rd.z;
    if (tz > 0.1f && (mat < 0 || tz < t)) {
      V3 q = ro + rd * tz;
      if (q.y > 0.06f && q.y < s.spiHeadY - 0.14f && std::fabs(q.x) < 2.38f) {
        float yNorm = clampf((q.y - 0.06f) / (s.spiHeadY - 0.22f), 0.f, 1.f);
        float widthAtY = lerpf(2.36f, 0.86f, yNorm);
        float xFade = 1.f - ss(widthAtY * 0.72f, widthAtY, std::fabs(q.x));
        float yFade = std::sin(yNorm * PI);
        float m1 = 0.5f + 0.5f * std::sin((q.x + q.y * 0.25f) * 32.f + s.t * 12.f);
        float m2 = 0.5f + 0.5f * std::sin((q.x - q.y * 0.25f) * 32.f - s.t * 12.f);
        float alpha = xFade * (0.35f + 0.65f * yFade) * (0.14f + 0.26f * (m1 * 0.6f + m2 * 0.4f)) * s.spiReveal;
        col = col + V3(0.20f, 0.84f, 1.10f) * alpha;
      }
    }
  }
  return col;
}

// ============================================================================
// Crisp Anti-Aliased Vector Font, 3D->2D CAD Dimensions & Broadcast HUD
// ============================================================================
struct Seg { float x0, y0, x1, y1; };
static const std::vector<Seg>& glyphSegs(char c) {
  static const std::vector<Seg> empty;
  if (c >= 'a' && c <= 'z') c = char(c - 32);
  switch (c) {
    case 'A': { static const std::vector<Seg> g={{0,1,.5f,0},{.5f,0,1,1},{.2f,.65f,.8f,.65f}}; return g; }
    case 'B': { static const std::vector<Seg> g={{0,0,0,1},{0,0,.75f,0},{.75f,0,.95f,.18f},{.95f,.18f,.95f,.34f},{.95f,.34f,.75f,.48f},{0,.48f,.75f,.48f},{.75f,.48f,1,.64f},{1,.64f,1,.84f},{1,.84f,.78f,1},{0,1,.78f,1}}; return g; }
    case 'C': { static const std::vector<Seg> g={{1,.18f,.75f,0},{.75f,0,.25f,0},{.25f,0,0,.22f},{0,.22f,0,.78f},{0,.78f,.25f,1},{.25f,1,.75f,1},{.75f,1,1,.82f}}; return g; }
    case 'D': { static const std::vector<Seg> g={{0,0,0,1},{0,0,.68f,0},{.68f,0,1,.25f},{1,.25f,1,.75f},{1,.75f,.68f,1},{0,1,.68f,1}}; return g; }
    case 'E': { static const std::vector<Seg> g={{0,0,0,1},{0,0,.95f,0},{0,.48f,.78f,.48f},{0,1,.95f,1}}; return g; }
    case 'F': { static const std::vector<Seg> g={{0,0,0,1},{0,0,.95f,0},{0,.48f,.75f,.48f}}; return g; }
    case 'G': { static const std::vector<Seg> g={{1,.18f,.75f,0},{.75f,0,.25f,0},{.25f,0,0,.22f},{0,.22f,0,.78f},{0,.78f,.25f,1},{.25f,1,.80f,1},{.80f,1,1,.80f},{1,.80f,1,.52f},{.55f,.52f,1,.52f}}; return g; }
    case 'H': { static const std::vector<Seg> g={{0,0,0,1},{1,0,1,1},{0,.48f,1,.48f}}; return g; }
    case 'I': { static const std::vector<Seg> g={{.5f,0,.5f,1},{.18f,0,.82f,0},{.18f,1,.82f,1}}; return g; }
    case 'J': { static const std::vector<Seg> g={{.85f,0,.85f,.76f},{.85f,.76f,.6f,1},{.6f,1,.25f,1},{.25f,1,0,.78f}}; return g; }
    case 'K': { static const std::vector<Seg> g={{0,0,0,1},{.95f,0,0,.55f},{.28f,.40f,1,1}}; return g; }
    case 'L': { static const std::vector<Seg> g={{0,0,0,1},{0,1,.92f,1}}; return g; }
    case 'M': { static const std::vector<Seg> g={{0,1,0,0},{0,0,.5f,.58f},{.5f,.58f,1,0},{1,0,1,1}}; return g; }
    case 'N': { static const std::vector<Seg> g={{0,1,0,0},{0,0,1,1},{1,1,1,0}}; return g; }
    case 'O': { static const std::vector<Seg> g={{.25f,0,.75f,0},{.75f,0,1,.22f},{1,.22f,1,.78f},{1,.78f,.75f,1},{.75f,1,.25f,1},{.25f,1,0,.78f},{0,.78f,0,.22f},{0,.22f,.25f,0}}; return g; }
    case 'P': { static const std::vector<Seg> g={{0,0,0,1},{0,0,.76f,0},{.76f,0,1,.18f},{1,.18f,1,.38f},{1,.38f,.76f,.54f},{0,.54f,.76f,.54f}}; return g; }
    case 'Q': { static const std::vector<Seg> g={{.25f,0,.75f,0},{.75f,0,1,.22f},{1,.22f,1,.78f},{1,.78f,.75f,1},{.75f,1,.25f,1},{.25f,1,0,.78f},{0,.78f,0,.22f},{0,.22f,.25f,0},{.62f,.72f,1.05f,1.05f}}; return g; }
    case 'R': { static const std::vector<Seg> g={{0,0,0,1},{0,0,.76f,0},{.76f,0,1,.18f},{1,.18f,1,.36f},{1,.36f,.76f,.52f},{0,.52f,.76f,.52f},{.55f,.52f,1,1}}; return g; }
    case 'S': { static const std::vector<Seg> g={{.95f,.16f,.75f,0},{.75f,0,.25f,0},{.25f,0,.02f,.18f},{.02f,.18f,.02f,.36f},{.02f,.36f,.25f,.48f},{.25f,.48f,.75f,.52f},{.75f,.52f,.98f,.66f},{.98f,.66f,.98f,.84f},{.98f,.84f,.75f,1},{.75f,1,.22f,1},{.22f,1,0,.84f}}; return g; }
    case 'T': { static const std::vector<Seg> g={{0,0,1,0},{.5f,0,.5f,1}}; return g; }
    case 'U': { static const std::vector<Seg> g={{0,0,0,.78f},{0,.78f,.25f,1},{.25f,1,.75f,1},{.75f,1,1,.78f},{1,.78f,1,0}}; return g; }
    case 'V': { static const std::vector<Seg> g={{0,0,.5f,1},{.5f,1,1,0}}; return g; }
    case 'W': { static const std::vector<Seg> g={{0,0,.22f,1},{.22f,1,.5f,.45f},{.5f,.45f,.78f,1},{.78f,1,1,0}}; return g; }
    case 'X': { static const std::vector<Seg> g={{0,0,1,1},{1,0,0,1}}; return g; }
    case 'Y': { static const std::vector<Seg> g={{0,0,.5f,.50f},{1,0,.5f,.50f},{.5f,.50f,.5f,1}}; return g; }
    case 'Z': { static const std::vector<Seg> g={{0,0,1,0},{1,0,0,1},{0,1,1,1}}; return g; }
    case '0': { static const std::vector<Seg> g={{.25f,0,.75f,0},{.75f,0,1,.22f},{1,.22f,1,.78f},{1,.78f,.75f,1},{.75f,1,.25f,1},{.25f,1,0,.78f},{0,.78f,0,.22f},{0,.22f,.25f,0},{.18f,.82f,.82f,.18f}}; return g; }
    case '1': { static const std::vector<Seg> g={{.25f,.22f,.55f,0},{.55f,0,.55f,1},{.22f,1,.88f,1}}; return g; }
    case '2': { static const std::vector<Seg> g={{0,.22f,.24f,0},{.24f,0,.76f,0},{.76f,0,1,.22f},{1,.22f,1,.38f},{1,.38f,0,1},{0,1,1,1}}; return g; }
    case '3': { static const std::vector<Seg> g={{.05f,.16f,.25f,0},{.25f,0,.76f,0},{.76f,0,1,.20f},{1,.20f,1,.36f},{1,.36f,.72f,.48f},{.40f,.48f,.72f,.48f},{.72f,.48f,1,.64f},{1,.64f,1,.82f},{1,.82f,.76f,1},{.76f,1,.22f,1},{.22f,1,0,.84f}}; return g; }
    case '4': { static const std::vector<Seg> g={{.72f,1,.72f,0},{.72f,0,0,.66f},{0,.66f,1,.66f}}; return g; }
    case '5': { static const std::vector<Seg> g={{.95f,0,.08f,0},{.08f,0,.05f,.45f},{.05f,.45f,.76f,.45f},{.76f,.45f,1,.62f},{1,.62f,1,.82f},{1,.82f,.76f,1},{.76f,1,.22f,1},{.22f,1,0,.84f}}; return g; }
    case '6': { static const std::vector<Seg> g={{.88f,.12f,.68f,0},{.68f,0,.28f,0},{.28f,0,0,.25f},{0,.25f,0,.78f},{0,.78f,.25f,1},{.25f,1,.76f,1},{.76f,1,1,.78f},{1,.78f,1,.60f},{1,.60f,.76f,.46f},{.76f,.46f,0,.46f}}; return g; }
    case '7': { static const std::vector<Seg> g={{0,0,1,0},{1,0,.32f,1}}; return g; }
    case '8': { static const std::vector<Seg> g={{.25f,0,.75f,0},{.75f,0,.95f,.18f},{.95f,.18f,.95f,.34f},{.95f,.34f,.75f,.48f},{.25f,.48f,.75f,.48f},{.25f,.48f,.05f,.34f},{.05f,.34f,.05f,.18f},{.05f,.18f,.25f,0},{.75f,.48f,1,.64f},{1,.64f,1,.82f},{1,.82f,.75f,1},{.75f,1,.25f,1},{.25f,1,0,.82f},{0,.82f,0,.64f},{0,.64f,.25f,.48f}}; return g; }
    case '9': { static const std::vector<Seg> g={{1,.52f,.24f,.52f},{.24f,.52f,0,.36f},{0,.36f,0,.18f},{0,.18f,.24f,0},{.24f,0,.76f,0},{.76f,0,1,.20f},{1,.20f,1,.76f},{1,.76f,.72f,1},{.72f,1,.18f,1}}; return g; }
    case '-': { static const std::vector<Seg> g={{.12f,.5f,.88f,.5f}}; return g; }
    case '.': { static const std::vector<Seg> g={{.45f,.92f,.55f,.92f},{.50f,.87f,.50f,.97f}}; return g; }
    case '/': { static const std::vector<Seg> g={{.15f,1,.85f,0}}; return g; }
    case '|': { static const std::vector<Seg> g={{.50f,.05f,.50f,.95f}}; return g; }
    case '=': { static const std::vector<Seg> g={{.12f,.36f,.88f,.36f},{.12f,.66f,.88f,.66f}}; return g; }
    case '%': { static const std::vector<Seg> g={{.12f,1,.88f,0},{.10f,.18f,.32f,.18f},{.68f,.82f,.90f,.82f}}; return g; }
    case '&': { static const std::vector<Seg> g={{.95f,.98f,.12f,.26f},{.12f,.26f,.26f,0},{.26f,0,.64f,0},{.64f,0,.76f,.18f},{.76f,.18f,.05f,.72f},{.05f,.72f,.24f,1},{.24f,1,.68f,1},{.68f,1,1,.62f}}; return g; }
    default: return empty;
  }
}

static inline void blendPx(uint8_t* img, int x, int y, V3 c, float a) {
  if (x < 0 || x >= W || y < 0 || y >= H || a <= 0.f) return;
  a = clampf(a, 0.f, 1.f);
  uint8_t* p = img + (y * W + x) * 3;
  p[0] = uint8_t(clampf(lerpf(p[0], c.x * 255.f, a), 0.f, 255.f));
  p[1] = uint8_t(clampf(lerpf(p[1], c.y * 255.f, a), 0.f, 255.f));
  p[2] = uint8_t(clampf(lerpf(p[2], c.z * 255.f, a), 0.f, 255.f));
}

static void fillRect(uint8_t* img, int x0, int y0, int w, int h, V3 c, float a) {
  int x1 = std::min(W, x0 + w), y1 = std::min(H, y0 + h);
  x0 = std::max(0, x0); y0 = std::max(0, y0);
  for (int y = y0; y < y1; y++)
    for (int x = x0; x < x1; x++) blendPx(img, x, y, c, a);
}

static void drawLineAA(uint8_t* img, float x0, float y0, float x1, float y1, float thick, V3 c, float a) {
  int bx0 = std::max(0, int(std::floor(std::min(x0, x1) - thick - 2)));
  int bx1 = std::min(W - 1, int(std::ceil(std::max(x0, x1) + thick + 2)));
  int by0 = std::max(0, int(std::floor(std::min(y0, y1) - thick - 2)));
  int by1 = std::min(H - 1, int(std::ceil(std::max(y0, y1) + thick + 2)));
  float dx = x1 - x0, dy = y1 - y0, l2 = dx * dx + dy * dy;
  for (int y = by0; y <= by1; y++) {
    for (int x = bx0; x <= bx1; x++) {
      float t = l2 > 1e-5f ? clampf(((x - x0) * dx + (y - y0) * dy) / l2, 0.f, 1.f) : 0.f;
      float cov = clampf(thick + 0.65f - std::hypot(x - (x0 + t * dx), y - (y0 + t * dy)), 0.f, 1.f);
      if (cov > 0.f) blendPx(img, x, y, c, a * cov);
    }
  }
}

static float measureText(float h, const char* s) {
  float adv = h * 0.78f, w = 0.f;
  for (int i = 0; s[i]; i++) w += (s[i] == ' ' ? adv * 0.62f : adv);
  return w;
}

static void drawText(uint8_t* img, float x, float y, float h, const char* s, V3 c, float a, float thick = 0.f) {
  float gw = h * 0.58f, adv = h * 0.78f;
  float th = thick > 0.f ? thick : std::max(1.1f, h * 0.088f);
  for (int i = 0; s[i]; i++) {
    if (s[i] != ' ')
      for (const auto& sg : glyphSegs(s[i]))
        drawLineAA(img, x + sg.x0 * gw, y + sg.y0 * h, x + sg.x1 * gw, y + sg.y1 * h, th, c, a);
    x += (s[i] == ' ' ? adv * 0.62f : adv);
  }
}

struct Cam {
  V3 pos, fwd, right, up;
  float tanFov, aspect;
  bool project(V3 p, float& sx, float& sy) const {
    V3 d = p - pos;
    float z = dot(d, fwd);
    if (z <= 0.1f) return false;
    float x = dot(d, right) / (z * tanFov * aspect);
    float y = dot(d, up) / (z * tanFov);
    sx = (x * 0.5f + 0.5f) * W;
    sy = (0.5f - y * 0.5f) * H;
    return true;
  }
};

// Draw exact 3D-anchored CAD dimension line with tick bars and clean pill label!
static void drawCadDim3D(uint8_t* img, const Cam& cam, V3 p0, V3 p1, const char* label,
                         V3 color, float alpha, float ox = 0.f, float oy = -18.f) {
  if (alpha <= 0.02f) return;
  float x0, y0, x1, y1;
  if (!cam.project(p0, x0, y0) || !cam.project(p1, x1, y1)) return;
  drawLineAA(img, x0, y0, x1, y1, 1.4f, color, 0.92f * alpha);
  float dx = x1 - x0, dy = y1 - y0, dl = std::hypot(dx, dy);
  if (dl > 1e-3f) {
    float nx = -dy / dl * 7.f, ny = dx / dl * 7.f;
    drawLineAA(img, x0 - nx, y0 - ny, x0 + nx, y0 + ny, 1.4f, color, 0.95f * alpha);
    drawLineAA(img, x1 - nx, y1 - ny, x1 + nx, y1 + ny, 1.4f, color, 0.95f * alpha);
  }
  float mx = 0.5f * (x0 + x1) + ox, my = 0.5f * (y0 + y1) + oy;
  float tw = measureText(14, label);
  fillRect(img, int(mx - tw * 0.5f - 8), int(my - 11), int(tw + 16), 24, {0.025f, 0.048f, 0.082f}, 0.86f * alpha);
  drawText(img, mx - tw * 0.5f, my - 6.f, 14, label, color, 0.98f * alpha, 1.35f);
}

static void drawHud(uint8_t* img, const State& s, const Shot& sh, const Cam& cam) {
  float actFade = ss(sh.t0, sh.t0 + 0.35f, s.t) * (1.f - ss(sh.t1 - 0.30f, sh.t1, s.t));
  float globalIn = ss(0.0f, 0.45f, s.t) * (1.f - ss(15.50f, 16.0f, s.t));

  // Act 1: 3D-Anchored IPC-7525B Figure 1 Dimensions (W, L, T) cleanly clear of HUD bars!
  if (s.t < 4.0f) {
    float df = ss(0.55f, 1.0f, s.t) * (1.f - ss(3.55f, 3.95f, s.t));
    drawCadDim3D(img, cam, {-PAD_HW, PAD_TOP + 0.04f, 1.82f}, {PAD_HW, PAD_TOP + 0.04f, 1.82f},
                 "W = 0.25 MM", {0.33f, 0.86f, 0.84f}, df, 0.f, 22.f);
    drawCadDim3D(img, cam, {2.58f, PAD_TOP + FOIL_T + 0.02f, -PAD_HL}, {2.58f, PAD_TOP + FOIL_T + 0.02f, PAD_HL},
                 "L = 0.60 MM", {0.58f, 0.78f, 0.98f}, df, 56.f, 0.f);
    drawCadDim3D(img, cam, {-2.54f, PAD_TOP, 1.76f}, {-2.54f, PAD_TOP + FOIL_T, 1.76f},
                 "T = 0.12 MM", {0.90f, 0.75f, 0.48f}, df, -66.f, -2.f);
  }

  // Act 3: 3D-Anchored 5-Ball Rule Dimension Bracket across the 5 Type-4 Micro-Spheres!
  if (s.t >= 10.2f && s.t < 12.0f) {
    float bf = ss(10.35f, 10.80f, s.t) * (1.f - ss(11.65f, 11.98f, s.t));
    drawCadDim3D(img, cam, {-PAD_HW + 0.03f, PAD_TOP + DEPOSIT_H + 0.06f, PAD_HL + 0.02f},
                 {PAD_HW - 0.03f, PAD_TOP + DEPOSIT_H + 0.06f, PAD_HL + 0.02f},
                 "5.6 BALLS ACROSS W - PASS", {0.43f, 0.96f, 0.75f}, bf, 0.f, -24.f);
  }

  // Auto-sized Top-Left Act Banner
  int boxW = int(std::max(measureText(32, sh.title), measureText(14.5f, sh.sub))) + 56;
  fillRect(img, 36, 26, boxW, 106, {0.022f, 0.044f, 0.076f}, 0.82f * actFade);
  fillRect(img, 36, 26, 5, 106, {0.33f, 0.82f, 0.80f}, 0.96f * actFade);
  drawText(img, 58, 36, 15, sh.actTag, {0.87f, 0.73f, 0.51f}, 0.95f * actFade, 1.4f);
  drawText(img, 58, 59, 32, sh.title, {0.94f, 0.97f, 1.0f}, 0.98f * actFade, 2.35f);
  drawText(img, 58, 102, 14.5f, sh.sub, {0.56f, 0.79f, 0.88f}, 0.92f * actFade, 1.3f);

  // Bottom Engineering Telemetry Strip + Progress Bar
  fillRect(img, 36, H - 70, W - 72, 46, {0.022f, 0.044f, 0.076f}, 0.82f * globalIn);
  fillRect(img, 36, H - 70, W - 72, 2, {0.20f, 0.34f, 0.45f}, 0.75f * globalIn);
  int progW = int((W - 72) * clampf(s.t / float(DUR), 0.f, 1.f));
  fillRect(img, 36, H - 70, progW, 3, {0.33f, 0.82f, 0.80f}, 0.95f * globalIn);
  drawText(img, 56, H - 53, 15.5f,
           "W=0.25MM  |  L=0.60MM  |  T=0.12MM  |  AR 0.72  |  TE 90%  |  TYPE 4  |  5.6 BALLS",
           {0.85f, 0.91f, 0.97f}, 0.94f * globalIn, 1.4f);

  // Act 4 Koh Young True 3D SPI Rainbow Z-Height Scale Bar + PASS Badge
  if (s.spiReveal > 0.02f) {
    float a = s.spiReveal * globalIn;
    int px = W - 196, py = 144, pw = 160, ph = 398;
    fillRect(img, px, py, pw, ph, {0.022f, 0.044f, 0.076f}, 0.86f * a);
    fillRect(img, px, py, pw, 2, {0.33f, 0.82f, 0.80f}, 0.92f * a);
    drawText(img, float(px + 16), float(py + 14), 16, "SPI Z UM", {0.87f, 0.73f, 0.51f}, a, 1.45f);
    int bx = px + 18, by = py + 46, bw = 34, bh = 316;
    for (int y = 0; y < bh; y++)
      fillRect(img, bx, by + y, bw, 1, kyColor(1.f - float(y) / float(bh - 1)), a);
    const char* ticks[5] = {"180", "135", "90", "45", "0"};
    for (int i = 0; i < 5; i++)
      drawText(img, float(bx + 44), float(by + int((i / 4.f) * bh) - 6), 14, ticks[i], {0.78f, 0.84f, 0.90f}, a, 1.25f);
    int ym = by + int((1.f - 108.f / 180.f) * bh);
    fillRect(img, bx - 4, ym - 2, bw + 8, 5, {0.33f, 0.92f, 0.82f}, a);
    fillRect(img, bx + 42, ym - 14, 96, 28, {0.04f, 0.14f, 0.16f}, 0.96f * a);
    drawText(img, float(bx + 50), float(ym - 7), 15, "108 UM", {0.43f, 0.96f, 0.75f}, a, 1.5f);

    if (s.passVis > 0.02f) {
      float pa = s.passVis * globalIn;
      fillRect(img, px, py + ph + 10, pw, 36, {0.04f, 0.22f, 0.15f}, 0.92f * pa);
      fillRect(img, px, py + ph + 10, pw, 2, {0.35f, 0.96f, 0.68f}, pa);
      drawText(img, float(px + 20), float(py + ph + 20), 16, "SPI PASS", {0.43f, 0.98f, 0.74f}, pa, 1.6f);
    }
  }
}

// ============================================================================
// Synced Procedural Stereo Audio (44.1 kHz, 16-bit PCM WAV)
// ============================================================================
static void writeAudioWav(const char* path) {
  std::vector<float> L(N_SAMPLES, 0.f), R(N_SAMPLES, 0.f);
  auto put = [&](int i, float l, float r) {
    if (i >= 0 && i < N_SAMPLES) { L[i] += l; R[i] += r; }
  };
  const float chords[4][3] = {
    {130.81f, 196.00f, 293.66f}, {155.56f, 233.08f, 311.13f},
    {174.61f, 261.63f, 392.00f}, {196.00f, 293.66f, 440.00f},
  };
  uint32_t rng = 1337u;
  auto randf = [&]() {
    rng = rng * 1664525u + 1013904223u;
    return (float(rng >> 8) / float(1u << 24)) * 2.f - 1.f;
  };
  float lpL = 0.f, lpR = 0.f;

  for (int i = 0; i < N_SAMPLES; i++) {
    float t = float(i) / float(SR);
    int act = std::min(3, int(t / 4.f));
    float env = ss(0.0f, 0.6f, t) * (1.f - ss(15.2f, 16.0f, t));

    float padL = 0.f, padR = 0.f;
    for (int k = 0; k < 3; k++) {
      float f = chords[act][k];
      padL += std::sin(TAU * f * t) * 0.085f + std::sin(TAU * (f * 2.002f) * t) * 0.025f;
      padR += std::sin(TAU * (f * 1.0015f) * t + 0.4f) * 0.085f + std::sin(TAU * (f * 1.998f) * t) * 0.025f;
    }
    float sub = std::sin(TAU * 65.4f * t) * std::exp(-std::fmod(t, 0.5f) * 14.f) * 0.09f;
    put(i, (padL + sub) * env, (padR + sub) * env);

    if (t >= 4.1f && t <= 7.8f) {
      float sw = ss(4.2f, 4.7f, t) * (1.f - ss(7.1f, 7.7f, t));
      float cutoff = 0.08f + 0.14f * ss(4.2f, 7.6f, t);
      lpL += cutoff * (randf() - lpL);
      lpR += (cutoff * 0.92f) * (randf() - lpR);
      float pan = ss(4.2f, 7.6f, t);
      put(i, lpL * sw * 0.34f * (1.1f - 0.4f * pan), lpR * sw * 0.34f * (0.7f + 0.4f * pan));
    }
    if (t >= 8.05f && t <= 10.3f) {
      float dt = t - 8.05f;
      float sig = std::sin(TAU * lerpf(320.f, 587.3f, ss(0.f, 1.4f, dt)) * dt) * std::exp(-dt * 2.3f) * 0.14f;
      put(i, sig, sig * 0.95f);
    }
    if (t >= 12.4f && t <= 15.6f) {
      float scEnv = ss(12.45f, 12.75f, t) * (1.f - ss(14.75f, 15.05f, t));
      float fScan = 740.f + 160.f * std::sin(TAU * 1.4f * t);
      float shim = (std::sin(TAU * fScan * t) * 0.055f + std::sin(TAU * fScan * 1.5f * t) * 0.03f) * scEnv;
      put(i, shim * 1.05f, shim * 0.95f);
      for (int c = 0; c < 2; c++) {
        float t0 = 14.75f + c * 0.22f;
        if (t >= t0) {
          float dt = t - t0;
          float tone = std::sin(TAU * (c == 0 ? 880.f : 1318.5f) * dt) * std::exp(-dt * 7.5f) * 0.17f;
          put(i, tone, tone);
        }
      }
    }
  }

  std::ofstream f(path, std::ios::binary);
  uint32_t dataBytes = uint32_t(N_SAMPLES * 4), riffSize = 36 + dataBytes, sr = SR, byteRate = SR * 4, fmtSize = 16;
  uint16_t fmt = 1, ch = 2, align = 4, bits = 16;
  f.write("RIFF", 4); f.write((char*)&riffSize, 4); f.write("WAVEfmt ", 8);
  f.write((char*)&fmtSize, 4); f.write((char*)&fmt, 2); f.write((char*)&ch, 2);
  f.write((char*)&sr, 4); f.write((char*)&byteRate, 4); f.write((char*)&align, 2);
  f.write((char*)&bits, 2); f.write("data", 4); f.write((char*)&dataBytes, 4);
  std::vector<int16_t> pcm(N_SAMPLES * 2);
  for (int i = 0; i < N_SAMPLES; i++) {
    pcm[i * 2]     = int16_t(clampf(std::tanh(L[i]), -0.98f, 0.98f) * 32767.f);
    pcm[i * 2 + 1] = int16_t(clampf(std::tanh(R[i]), -0.98f, 0.98f) * 32767.f);
  }
  f.write((char*)pcm.data(), dataBytes);
}

static void renderFrame(float t, std::vector<uint8_t>& fb) {
  int si = std::min(3, std::max(0, int(t / 4.f)));
  const Shot& sh = SHOTS[si];
  float u = ss(sh.t0, sh.t1, t);
  V3 camPos = lerpv(sh.p0, sh.p1, u), camTgt = lerpv(sh.k0, sh.k1, u);
  State s = evalState(t);

  Cam cam;
  cam.pos = camPos;
  cam.fwd = norm(camTgt - camPos);
  cam.right = norm(cross(cam.fwd, {0, 1, 0}));
  cam.up = cross(cam.right, cam.fwd);
  cam.tanFov = std::tan(sh.fov * 0.5f * PI / 180.f);
  cam.aspect = float(W) / float(H);

  #pragma omp parallel for schedule(dynamic, 4)
  for (int y = 0; y < H; y++) {
    float ny = 1.f - 2.f * (y + 0.5f) / float(H);
    for (int x = 0; x < W; x++) {
      float nx = (2.f * (x + 0.5f) / float(W) - 1.f) * cam.aspect;
      V3 c = shadeRay(cam.pos, norm(cam.fwd + cam.right * (nx * cam.tanFov) + cam.up * (ny * cam.tanFov)), s);

      float vx = (x / float(W) - 0.5f) * 1.35f, vy = (y / float(H) - 0.5f) * 1.35f;
      c = c * (1.f - 0.24f * (vx * vx + vy * vy));
      auto aces = [](float v) {
        v = std::max(0.f, v * 1.12f);
        v = (v * (2.51f * v + 0.03f)) / (v * (2.43f * v + 0.59f) + 0.14f);
        return std::pow(clampf(v, 0.f, 1.f), 1.f / 2.2f);
      };
      int idx = (y * W + x) * 3;
      fb[idx]     = uint8_t(aces(c.x) * 255.f);
      fb[idx + 1] = uint8_t(aces(c.y) * 255.f);
      fb[idx + 2] = uint8_t(aces(c.z) * 255.f);
    }
  }
  drawHud(fb.data(), s, sh, cam);
}

int main() {
  writeAudioWav("build/audio.wav");
  std::vector<uint8_t> fb(W * H * 3);

  for (int f = 0; f < N_FRAMES; f++) {
    renderFrame(float(f) / float(FPS), fb);
    std::fwrite(fb.data(), 1, fb.size(), stdout);
    if ((f + 1) % 60 == 0 || f + 1 == N_FRAMES) {
      std::fprintf(stderr, "[nano-code2video] rendered %d/%d frames (%.1f%%)\n",
                   f + 1, N_FRAMES, 100.f * (f + 1) / N_FRAMES);
    }
  }
  return 0;
}
