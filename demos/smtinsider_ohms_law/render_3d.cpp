// SMTInsider — Ohm's Law & Interactive 3D Circuit Lab
// Native 1920x1080 Full HD C++17+OpenMP Studio PBR Raymarcher
// Renders 3 Authentic 3D Evaluation PCBs matching src/viewer3d/scenes/ohms_law_scene.js:
//   1) LED Bias PCB: +12.0V Red Post, 1206 SMD Resistor ("102") w/ thermal glow, PLCC-2 SMD LED (Red/Green/Blue/White), GND Post, DC Current Vectors
//   2) R Parallel PCB: Dual-bus +12V/GND rails, 4x Parallel SMD Resistors (100/220/470/1000 Ohm), Kirchhoff proportional-speed current flow
//   3) 50-Ohm RF PI Attenuator PCB (6 dB): Gold Brass SMA Connectors, Stitched GND Via Bus, 3x PI Resistors (150/37.4/150), 3D Sinusoidal RF Wave Tubes (100% -> 50%!)
//
// Compile: g++ -O3 -fopenmp -march=native -ffast-math -std=c++17 render_3d.cpp -o /tmp/ohm_vid/render_3d
// Usage:
//   render_3d preview /tmp/ohm_3d_prev
//   render_3d scene1 270 | ffmpeg ...
//   render_3d scene4 555 | ffmpeg ...

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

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
static inline float len(const V3& a) { return std::sqrt(dot(a, a)); }
static inline V3 norm(const V3& a) { float l = len(a); return l > 1e-6f ? a * (1.f / l) : V3(0, 1, 0); }
static inline float clampf(float x, float a, float b) { return x < a ? a : (x > b ? b : x); }
static inline float lerpf(float a, float b, float t) { return a + (b - a) * t; }
static inline V3 lerpv(const V3& a, const V3& b, float t) { return a + (b - a) * t; }
static inline float ss(float a, float b, float x) {
  float t = clampf((x - a) / (b - a), 0.f, 1.f);
  return t * t * (3.f - 2.f * t);
}

// ---------- Exact Lipschitz-Continuous SDF Primitives ----------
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
  return std::min(std::max(dx, dy), 0.f) + std::sqrt(std::max(dx, 0.f) * std::max(dx, 0.f) + std::max(dy, 0.f) * std::max(dy, 0.f));
}

static inline float sdCylX(const V3& p, float r, float hx) {
  float dyz = std::sqrt(p.y * p.y + p.z * p.z) - r;
  float dx = std::fabs(p.x) - hx;
  return std::min(std::max(dx, dyz), 0.f) + std::sqrt(std::max(dx, 0.f) * std::max(dx, 0.f) + std::max(dyz, 0.f) * std::max(dyz, 0.f));
}

static inline float sdCapsule(const V3& p, const V3& a, const V3& b, float r) {
  V3 pa = p - a, ba = b - a;
  float h = clampf(dot(pa, ba) / std::max(1e-6f, dot(ba, ba)), 0.f, 1.f);
  return len(pa - ba * h) - r;
}

static inline float sdTorusY(const V3& p, float R, float r) {
  float qx = std::sqrt(p.x * p.x + p.z * p.z) - R;
  return std::sqrt(qx * qx + p.y * p.y) - r;
}

static inline float sdConeX(const V3& p, float h, float r) {
  // Cone pointing +X with tip at p.x = +h, base at p.x = 0
  float qx = clampf(p.x, 0.f, h);
  float rad = r * (1.f - qx / h);
  float dyz = std::sqrt(p.y * p.y + p.z * p.z) - rad;
  float dx = std::max(-p.x, p.x - h);
  return std::max(dx, dyz) * 0.72f;
}

static inline float sdConeY(const V3& p, float h, float r) {
  float qy = clampf(p.y, 0.f, h);
  float rad = r * (1.f - qy / h);
  float dxz = std::sqrt(p.x * p.x + p.z * p.z) - rad;
  float dy = std::max(-p.y, p.y - h);
  return std::max(dy, dxz) * 0.72f;
}

// 2D distance to line segment (for ultra-crisp procedural laser-printed SMD silkscreen digits "102"!)
static inline float sdSeg2D(float px, float py, float ax, float ay, float bx, float by) {
  float pax = px - ax, pay = py - ay;
  float bax = bx - ax, bay = by - ay;
  float h = clampf((pax * bax + pay * bay) / std::max(1e-6f, bax * bax + bay * bay), 0.f, 1.f);
  float dx = pax - bax * h, dy = pay - bay * h;
  return std::sqrt(dx * dx + dy * dy);
}

// Crisp procedural EIA SMD digit stroke mask (u in [-1,1], v in [-1,1])
static float evalDigit(int d, float u, float v) {
  float m = 1e5f;
  if (d == 1) {
    m = std::min(m, sdSeg2D(u, v, 0.05f, -0.78f, 0.05f, 0.78f));
    m = std::min(m, sdSeg2D(u, v, -0.35f, -0.45f, 0.05f, -0.78f));
    m = std::min(m, sdSeg2D(u, v, -0.38f, 0.78f, 0.45f, 0.78f));
  } else if (d == 0) {
    m = std::min(m, sdSeg2D(u, v, -0.48f, -0.75f, 0.48f, -0.75f));
    m = std::min(m, sdSeg2D(u, v, 0.48f, -0.75f, 0.48f, 0.75f));
    m = std::min(m, sdSeg2D(u, v, 0.48f, 0.75f, -0.48f, 0.75f));
    m = std::min(m, sdSeg2D(u, v, -0.48f, 0.75f, -0.48f, -0.75f));
  } else if (d == 2) {
    m = std::min(m, sdSeg2D(u, v, -0.48f, -0.75f, 0.48f, -0.75f));
    m = std::min(m, sdSeg2D(u, v, 0.48f, -0.75f, 0.48f, 0.00f));
    m = std::min(m, sdSeg2D(u, v, 0.48f, 0.00f, -0.48f, 0.00f));
    m = std::min(m, sdSeg2D(u, v, -0.48f, 0.00f, -0.48f, 0.75f));
    m = std::min(m, sdSeg2D(u, v, -0.48f, 0.75f, 0.50f, 0.75f));
  } else if (d == 3) {
    m = std::min(m, sdSeg2D(u, v, -0.45f, -0.75f, 0.48f, -0.75f));
    m = std::min(m, sdSeg2D(u, v, 0.48f, -0.75f, 0.48f, 0.75f));
    m = std::min(m, sdSeg2D(u, v, -0.35f, 0.00f, 0.48f, 0.00f));
    m = std::min(m, sdSeg2D(u, v, -0.45f, 0.75f, 0.48f, 0.75f));
  } else if (d == 4) {
    m = std::min(m, sdSeg2D(u, v, -0.45f, -0.75f, -0.45f, 0.05f));
    m = std::min(m, sdSeg2D(u, v, -0.45f, 0.05f, 0.50f, 0.05f));
    m = std::min(m, sdSeg2D(u, v, 0.35f, -0.75f, 0.35f, 0.75f));
  } else if (d == 5) {
    m = std::min(m, sdSeg2D(u, v, 0.48f, -0.75f, -0.48f, -0.75f));
    m = std::min(m, sdSeg2D(u, v, -0.48f, -0.75f, -0.48f, 0.00f));
    m = std::min(m, sdSeg2D(u, v, -0.48f, 0.00f, 0.48f, 0.00f));
    m = std::min(m, sdSeg2D(u, v, 0.48f, 0.00f, 0.48f, 0.75f));
    m = std::min(m, sdSeg2D(u, v, 0.48f, 0.75f, -0.48f, 0.75f));
  } else if (d == 7) {
    m = std::min(m, sdSeg2D(u, v, -0.48f, -0.75f, 0.48f, -0.75f));
    m = std::min(m, sdSeg2D(u, v, 0.48f, -0.75f, -0.10f, 0.75f));
  } else if (d == 10) { // 'R' decimal marker (e.g. 37R4 = 37.4 Ohm!)
    m = std::min(m, sdSeg2D(u, v, -0.45f, -0.75f, -0.45f, 0.75f));
    m = std::min(m, sdSeg2D(u, v, -0.45f, -0.75f, 0.35f, -0.75f));
    m = std::min(m, sdSeg2D(u, v, 0.35f, -0.75f, 0.45f, -0.35f));
    m = std::min(m, sdSeg2D(u, v, 0.45f, -0.35f, 0.30f, 0.00f));
    m = std::min(m, sdSeg2D(u, v, 0.30f, 0.00f, -0.45f, 0.00f));
    m = std::min(m, sdSeg2D(u, v, 0.05f, 0.00f, 0.48f, 0.75f));
  }
  return m;
}

static float eval3Digits(int d0, int d1, int d2, float lx, float lz, float hw, float hd) {
  float u = lx / hw; // [-1, 1]
  float v = lz / hd; // [-1, 1]
  float d = 1e5f;
  d = std::min(d, evalDigit(d0, (u + 0.56f) * 3.6f, v * 1.45f));
  d = std::min(d, evalDigit(d1, (u + 0.00f) * 3.6f, v * 1.45f));
  d = std::min(d, evalDigit(d2, (u - 0.56f) * 3.6f, v * 1.45f));
  return d;
}

static float eval4Digits(int d0, int d1, int d2, int d3, float lx, float lz, float hw, float hd) {
  float u = lx / hw;
  float v = lz / hd;
  float d = 1e5f;
  d = std::min(d, evalDigit(d0, (u + 0.66f) * 4.5f, v * 1.55f));
  d = std::min(d, evalDigit(d1, (u + 0.22f) * 4.5f, v * 1.55f));
  d = std::min(d, evalDigit(d2, (u - 0.22f) * 4.5f, v * 1.55f));
  d = std::min(d, evalDigit(d3, (u - 0.66f) * 4.5f, v * 1.55f));
  return d;
}

// ---------- Scene Configuration ----------
struct SceneParams {
  int boardType = 0; // 0 = LED Bias, 1 = R Parallel (4 branches), 2 = 50-Ohm RF PI Attenuator
  float t = 0.f;
  V3 camPos = {0.f, 1.9f, 2.9f};
  V3 camTarget = {0.f, 0.08f, 0.f};
  float fovDeg = 34.f;
  V3 ledColor = {1.0f, 0.14f, 0.12f}; // Red 2.0V default (cycles Red -> Green -> Blue -> White in S4)
  float heatGlow = 0.85f;
  float heatArrows = 1.0f;
};

struct Hit {
  float d;
  int mat;
  int subId;
  // Materials:
  // 1=FR4 core, 2=Green solder mask, 3=Copper trace, 4=Silver NiSn pad/term, 5=Gold brass post/SMA,
  // 6=Red post ring, 7=Blue post ring, 8=Jet-black SMD resistor body, 9=White alumina PLCC-2 LED body,
  // 10=LED glowing semiconductor die, 11=Silver LED reflector cup,
  // 12=Glowing CAD amber current vector/chevron, 13=Glowing LED emission rings, 14=Glowing RF wave tube (cyan/emerald)
};

static inline void takeMin(Hit& h, float d, int m, int sid = 0) {
  if (d < h.d) { h.d = d; h.mat = m; h.subId = sid; }
}

static constexpr float PCB_HX = 1.75f;
static constexpr float PCB_HY = 0.095f;
static constexpr float PCB_TOP = PCB_HY;

// Helper: Lab Binding Post (+V Red or GND Blue)
static void addBindingPost(Hit& h, const V3& p, float px, float pz, bool isPos) {
  V3 q = p - V3(px, PCB_TOP, pz);
  takeMin(h, sdCylY(q - V3(0, 0.015f, 0), 0.16f, 0.016f), 5);                // Gold PCB pad
  takeMin(h, sdCylY(q - V3(0, 0.09f, 0), 0.135f, 0.075f), isPos ? 6 : 7);    // Red/Blue insulating collar
  takeMin(h, sdCylY(q - V3(0, 0.21f, 0), 0.092f, 0.085f), 5);                // Knurled brass turret
  takeMin(h, sdCylY(q - V3(0, 0.305f, 0), 0.115f, 0.032f), 5);               // Brass top screw cap
}

// Helper: SMD 1206 Chip Resistor (horizontal along X, centered at rx, rz)
static void addSmdResistorX(Hit& h, const V3& p, float rx, float rz, float hw, float hh, float hd, int sid) {
  V3 q = p - V3(rx, PCB_TOP + 0.016f + hh, rz);
  // Solder pads
  takeMin(h, sdBox(p - V3(rx - hw * 0.92f, PCB_TOP + 0.009f, rz), {hw * 0.32f, 0.009f, hd * 1.12f}), 4, sid);
  takeMin(h, sdBox(p - V3(rx + hw * 0.92f, PCB_TOP + 0.009f, rz), {hw * 0.32f, 0.009f, hd * 1.12f}), 4, sid);
  // Silver end terminations
  takeMin(h, sdRoundBox(q - V3(-hw * 0.80f, 0, 0), {hw * 0.22f, hh * 1.02f, hd * 1.02f}, 0.010f), 4, sid);
  takeMin(h, sdRoundBox(q - V3(+hw * 0.80f, 0, 0), {hw * 0.22f, hh * 1.02f, hd * 1.02f}, 0.010f), 4, sid);
  // Glossy black glass-epoxy resistor body
  takeMin(h, sdRoundBox(q, {hw * 0.64f, hh, hd}, 0.010f), 8, sid);
}

// Helper: SMD 1206 Chip Resistor (vertical along Z, for RF PI shunt resistors!)
static void addSmdResistorZ(Hit& h, const V3& p, float rx, float rz, float hw, float hh, float hd, int sid) {
  V3 q = p - V3(rx, PCB_TOP + 0.016f + hh, rz);
  takeMin(h, sdRoundBox(q - V3(0, 0, -hd * 0.80f), {hw * 1.02f, hh * 1.02f, hd * 0.22f}, 0.009f), 4, sid);
  takeMin(h, sdRoundBox(q - V3(0, 0, +hd * 0.80f), {hw * 1.02f, hh * 1.02f, hd * 0.22f}, 0.009f), 4, sid);
  takeMin(h, sdRoundBox(q, {hw, hh, hd * 0.64f}, 0.009f), 8, sid);
}

static Hit mapScene(const V3& p, const SceneParams& s, bool includeVectors = true) {
  Hit h = {1e5f, 0, 0};
  const float pcbHZ = (s.boardType == 0) ? 0.88f : 1.08f;

  // 1. FR-4 Evaluation PCB (Green Solder Mask Top/Bottom + Dark FR-4 Core Edge)
  {
    float dBoard = sdRoundBox(p, {PCB_HX, PCB_HY, pcbHZ}, 0.014f);
    int bMat = (p.y > PCB_HY - 0.022f || p.y < -PCB_HY + 0.022f) ? 2 : 1;
    takeMin(h, dBoard, bMat);
  }

  // ==================== BOARD 0: LED BIAS EVALUATION PCB ====================
  if (s.boardType == 0) {
    // Copper main trace connecting +12.0V -> 102 Resistor -> PLCC-2 LED -> GND
    takeMin(h, sdBox(p - V3(0.f, PCB_TOP + 0.008f, 0.f), {1.36f, 0.008f, 0.068f}), 3);

    // +12.0V Red Post & GND Blue Post
    addBindingPost(h, p, -1.36f, 0.f, true);
    addBindingPost(h, p, +1.36f, 0.f, false);

    // SMD 1206 Chip Resistor "102" (centered at x = -0.46)
    addSmdResistorX(h, p, -0.46f, 0.f, 0.34f, 0.075f, 0.175f, 102);

    // White Alumina PLCC-2 SMD LED (centered at x = +0.52)
    {
      V3 lp = p - V3(0.52f, PCB_TOP + 0.015f, 0.f);
      // Silver gull-wing anode/cathode leads
      takeMin(h, sdBox(lp - V3(-0.28f, 0.022f, 0.f), {0.065f, 0.022f, 0.145f}), 4);
      takeMin(h, sdBox(lp - V3(+0.28f, 0.022f, 0.f), {0.065f, 0.022f, 0.145f}), 4);
      // White ceramic PLCC-2 housing with recessed central cavity
      float dBody = sdRoundBox(lp - V3(0.f, 0.095f, 0.f), {0.245f, 0.095f, 0.215f}, 0.014f);
      float dCavity = sdCylY(lp - V3(0.f, 0.175f, 0.f), 0.138f, 0.055f);
      takeMin(h, std::max(dBody, -dCavity), 9);
      // Dark cathode stripe on right edge of housing
      takeMin(h, sdBox(lp - V3(0.205f, 0.192f, 0.f), {0.022f, 0.004f, 0.195f}), 8);
      // Metallic silver reflector cup lining
      float dCup = std::max(sdCylY(lp - V3(0.f, 0.142f, 0.f), 0.138f, 0.032f), -sdCylY(lp - V3(0.f, 0.158f, 0.f), 0.118f, 0.035f));
      takeMin(h, dCup, 11);
      // Glowing Semiconductor LED Die + Dome Lens!
      takeMin(h, sdCylY(lp - V3(0.f, 0.148f, 0.f), 0.108f, 0.028f), 10);
    }

    if (includeVectors) {
      // Crisp 3D glowing amber DC Current Chevrons gliding +12V -> Resistor -> LED -> GND!
      for (int i = 0; i < 6; i++) {
        float phase = std::fmod(s.t * 0.42f + i / 6.0f, 1.0f);
        float cx = lerpf(-1.14f, 1.16f, phase);
        // Elevate smoothly over the resistor & LED bodies so chevrons never clip!
        float hopR = 0.20f * std::exp(-((cx + 0.46f) * (cx + 0.46f)) * 9.0f);
        float hopL = 0.23f * std::exp(-((cx - 0.52f) * (cx - 0.52f)) * 10.0f);
        float cy = PCB_TOP + 0.055f + hopR + hopL;
        float dArr = sdConeX(p - V3(cx, cy, 0.f), 0.095f, 0.036f);
        takeMin(h, dArr, 12);
      }

      // Crisp 3D rising golden thermal dissipation arrows above the 102 SMD Resistor (83% Heat!)
      if (s.heatArrows > 0.05f) {
        static const float offX[2] = {-0.54f, -0.38f};
        for (int i = 0; i < 2; i++) {
          float ph = std::fmod(s.t * 0.55f + i * 0.5f, 1.0f);
          float yb = PCB_TOP + 0.24f + ph * 0.30f;
          float la = 0.18f * s.heatArrows * ss(0.f, 0.16f, ph) * (1.f - ss(0.76f, 1.f, ph));
          if (la < 0.02f) continue;
          V3 pa = p - V3(offX[i], yb, (i == 0 ? -0.05f : 0.05f));
          takeMin(h, std::min(sdCapsule(pa, {0, 0, 0}, {0, la, 0}, 0.011f), sdConeY(pa - V3(0, la - 0.01f, 0), 0.062f, 0.028f)), 12);
        }
      }

      // Crisp 3D glowing LED optical emission rings (razor-sharp CAD photonic waves — ZERO foggy haze!)
      for (int k = 0; k < 3; k++) {
        float ph = std::fmod(s.t * 0.48f + k / 3.0f, 1.0f);
        float ry = PCB_TOP + 0.23f + ph * 0.48f;
        float rad = 0.11f + ph * 0.30f;
        float thick = 0.012f * (1.f - 0.55f * ph) * ss(0.f, 0.12f, ph);
        if (thick > 0.003f) {
          takeMin(h, sdTorusY(p - V3(0.52f, ry, 0.f), rad, thick), 13);
        }
      }
    }
  }
  // ==================== BOARD 1: R PARALLEL (4-BRANCH DUAL-BUS PCB) ====================
  else if (s.boardType == 1) {
    // Dual vertical copper buses (+12V left bus at x=-1.10, GND right bus at x=+1.10)
    takeMin(h, sdBox(p - V3(-1.10f, PCB_TOP + 0.008f, 0.f), {0.065f, 0.008f, 0.72f}), 3);
    takeMin(h, sdBox(p - V3(+1.10f, PCB_TOP + 0.008f, 0.f), {0.065f, 0.008f, 0.72f}), 3);
    takeMin(h, sdBox(p - V3(-1.26f, PCB_TOP + 0.008f, 0.f), {0.18f, 0.008f, 0.065f}), 3);
    takeMin(h, sdBox(p - V3(+1.26f, PCB_TOP + 0.008f, 0.f), {0.18f, 0.008f, 0.065f}), 3);

    addBindingPost(h, p, -1.42f, 0.f, true);
    addBindingPost(h, p, +1.42f, 0.f, false);

    // 4 Parallel Horizontal Branches (z = -0.60, -0.20, +0.20, +0.60) -> 100 / 220 / 470 / 1000 Ohm!
    static const float zPos[4] = {-0.60f, -0.20f, 0.20f, 0.60f};
    static const int codes[4] = {101, 221, 471, 102};
    static const float speeds[4] = {1.15f, 0.62f, 0.35f, 0.20f}; // Kirchhoff I = V/R branch speed!
    for (int i = 0; i < 4; i++) {
      takeMin(h, sdBox(p - V3(0.f, PCB_TOP + 0.008f, zPos[i]), {1.10f, 0.008f, 0.044f}), 3);
      addSmdResistorX(h, p, 0.f, zPos[i], 0.30f, 0.068f, 0.132f, codes[i]);
      if (includeVectors) {
        for (int m = 0; m < 2; m++) {
          float ph = std::fmod(s.t * speeds[i] + m * 0.5f + i * 0.17f, 1.0f);
          float cx = lerpf(-0.98f, 0.96f, ph);
          float hop = 0.18f * std::exp(-(cx * cx) * 10.0f);
          float cy = PCB_TOP + 0.046f + hop;
          takeMin(h, sdConeX(p - V3(cx, cy, zPos[i]), 0.088f, 0.032f), 12, i);
        }
      }
    }
  }
  // ==================== BOARD 2: 50-OHM RF PI ATTENUATOR (6 dB) ====================
  else {
    // 50-Ohm central microstrip transmission line
    takeMin(h, sdBox(p - V3(0.f, PCB_TOP + 0.009f, 0.f), {1.62f, 0.009f, 0.072f}), 3);
    // Wide stitched RF Ground Plane strips along front & rear edges (z = +/- 0.72)
    takeMin(h, sdBox(p - V3(0.f, PCB_TOP + 0.008f, -0.74f), {1.58f, 0.008f, 0.22f}), 3);
    takeMin(h, sdBox(p - V3(0.f, PCB_TOP + 0.008f, +0.74f), {1.58f, 0.008f, 0.22f}), 3);
    // Stitched Gold Ground Vias (exact O(1) bounded repetition along X!)
    {
      float kx = clampf(std::round(p.x / 0.34f) * 0.34f, -1.36f, 1.36f);
      float az = std::fabs(p.z) - 0.76f;
      takeMin(h, sdCylY({p.x - kx, p.y - (PCB_TOP + 0.014f), az}, 0.045f, 0.008f), 5);
    }

    // Machined Gold-Brass Edge-Launch SMA Connectors (Left RF IN & Right RF OUT!)
    for (int side = -1; side <= 1; side += 2) {
      float sx = side * 1.66f;
      V3 q = p - V3(sx, PCB_TOP + 0.07f, 0.f);
      takeMin(h, sdRoundBox(q, {0.14f, 0.135f, 0.165f}, 0.012f), 5);                             // Square flange block
      takeMin(h, sdCylX(q - V3(side * 0.25f, 0.f, 0.f), 0.105f, 0.15f), 5);                      // Threaded barrel
      takeMin(h, sdCylX(q - V3(side * 0.38f, 0.f, 0.f), 0.032f, 0.06f), 5);                      // Inner center pin
      takeMin(h, sdBox(p - V3(side * 1.48f, PCB_TOP + 0.025f, 0.f), {0.12f, 0.015f, 0.032f}), 5); // Center launch tab
    }

    // 3-Resistor 6 dB PI Network: Series R2 (37.4 Ohm at center) + Two Shunt R1 (150 Ohm to GND bus)
    addSmdResistorX(h, p, 0.f, 0.f, 0.28f, 0.068f, 0.135f, 374);
    addSmdResistorZ(h, p, -0.58f, -0.34f, 0.125f, 0.068f, 0.26f, 151);
    addSmdResistorZ(h, p, +0.58f, -0.34f, 0.125f, 0.068f, 0.26f, 151);
    // Copper stub pads down to rear GND bus
    takeMin(h, sdBox(p - V3(-0.58f, PCB_TOP + 0.008f, -0.34f), {0.06f, 0.008f, 0.34f}), 3);
    takeMin(h, sdBox(p - V3(+0.58f, PCB_TOP + 0.008f, -0.34f), {0.06f, 0.008f, 0.34f}), 3);

    // RAZOR-SHARP 3D GLOWING SINUSOIDAL RF WAVE TUBES (Input 100% Amp -> Output 50% Amp = -6 dB!)
    if (includeVectors) {
      float xCl = clampf(p.x, -1.52f, 1.52f);
      float dxEnd = p.x - xCl;
      // Smooth amplitude step across PI network from 0.20 (100% Vin) -> 0.10 (50.1% Vout = -6 dB!)
      float amp = lerpf(0.21f, 0.105f, ss(-0.55f, 0.55f, xCl));
      float yWave = PCB_TOP + 0.44f + amp * std::sin(xCl * 9.5f - s.t * 8.5f);
      float dy = p.y - yWave;
      float dz = p.z - 0.02f;
      // Exact continuous distance to glowing 3D RF wave tube (0.48 Lipschitz factor for steep sine slope)
      float dWave = (std::sqrt(dxEnd * dxEnd + dy * dy + dz * dz) - 0.022f) * 0.46f;
      takeMin(h, dWave, 14, (xCl > 0.0f) ? 1 : 0);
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
    if (p.y > 1.8f || std::fabs(p.x) > 2.4f || std::fabs(p.z) > 1.8f) break;
    float h = mapScene(p, s, false).d;
    if (h < 0.0015f) return 0.f;
    float y = h * h / (2.f * ph);
    float d = std::sqrt(std::max(0.f, h * h - y * y));
    res = std::min(res, k * d / std::max(0.001f, t - y));
    ph = h;
    t += clampf(h, 0.03f, 0.28f);
    if (t > maxt) break;
  }
  return clampf(res, 0.f, 1.f);
}

static float calcAO(const V3& p, const V3& n, const SceneParams& s) {
  float occ = 0.f, sca = 1.f;
  for (int i = 1; i <= 3; i++) {
    float h = 0.025f + 0.058f * i;
    float d = mapScene(p + n * h, s, false).d;
    occ += (h - d) * sca;
    sca *= 0.62f;
  }
  return clampf(1.f - 2.0f * occ, 0.26f, 1.f);
}

static inline bool intersectAABB(const V3& ro, const V3& rd, const V3& bmin, const V3& bmax, float& t0, float& t1) {
  float tmin = 0.01f, tmax = 40.f;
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
  t0 = tmin; t1 = tmax;
  return true;
}

static inline V3 acesFilm(const V3& x) {
  auto f = [](float v) {
    v = std::max(0.f, v);
    return clampf((v * (2.51f * v + 0.03f)) / (v * (2.43f * v + 0.59f) + 0.14f), 0.f, 1.f);
  };
  return {f(x.x), f(x.y), f(x.z)};
}

static V3 shadeBackdrop(const V3& ro, const V3& rd) {
  float gy = clampf(rd.y * 1.3f + 0.42f, 0.f, 1.f);
  V3 sky = lerpv({0.032f, 0.048f, 0.075f}, {0.015f, 0.024f, 0.042f}, gy);
  if (rd.y < -0.005f) {
    float tf = (-0.28f - ro.y) / rd.y;
    if (tf > 0.f && tf < 32.f) {
      V3 fp = ro + rd * tf;
      float r = std::sqrt(fp.x * fp.x + fp.z * fp.z);
      float fade = std::exp(-r * 0.17f);
      float gx = std::fabs(fp.x - std::round(fp.x * 2.f) * 0.5f);
      float gz = std::fabs(fp.z - std::round(fp.z * 2.f) * 0.5f);
      float line = (1.f - ss(0.003f, 0.010f, std::min(gx, gz))) * 0.22f * fade;
      float shBox = sdBox({fp.x, 0.f, fp.z}, {PCB_HX * 0.98f, 0.1f, 0.96f});
      float dropSh = 1.f - 0.56f * (1.f - ss(-0.08f, 0.45f, shBox));
      V3 floorCol = V3(0.026f, 0.040f, 0.064f) * dropSh + V3(0.07f, 0.24f, 0.34f) * line;
      sky = lerpv(sky, floorCol, fade);
    }
  }
  return sky;
}

static V3 tracePixel(const V3& ro, const V3& rd, const SceneParams& s, int& outMat) {
  static const V3 keyDir = norm({0.55f, 0.80f, 0.46f});
  static const V3 fillDir = norm({-0.72f, 0.48f, 0.42f});
  static const V3 rimDir = norm({-0.22f, 0.55f, -0.82f});
  static const V3 bmin = {-2.25f, -0.22f, -1.25f};
  V3 bmax = {+2.25f, (s.boardType == 1 ? 0.58f : 1.02f), +1.25f};

  outMat = 0;
  V3 col = shadeBackdrop(ro, rd);
  float t0, t1;
  if (!intersectAABB(ro, rd, bmin, bmax, t0, t1)) return col;

  float t = t0;
  int matHit = 0, subId = 0;
  V3 pHit;
  for (int i = 0; i < 72; i++) {
    V3 p = ro + rd * t;
    Hit h = mapScene(p, s, true);
    if (h.d < 0.0012f) {
      matHit = h.mat;
      subId = h.subId;
      pHit = p;
      break;
    }
    t += h.d * 0.94f;
    if (t > t1) break;
  }
  if (matHit == 0) return col;
  outMat = matHit;

  // Razor-sharp glowing CAD vectors (current chevrons, LED rings, RF wave tubes)
  if (matHit >= 12) {
    V3 n = calcNormal(pHit, s, true);
    float ndl = 0.45f + 0.55f * std::max(0.f, dot(n, keyDir));
    if (matHit == 12) return V3(1.15f, 0.68f, 0.08f) * ndl + V3(0.50f, 0.25f, 0.02f);
    if (matHit == 13) return s.ledColor * (0.95f * ndl + 0.55f);
    // RF Wave tube: bright cyan (Input 100%) -> crisp emerald-teal (Output -6 dB)
    V3 wCol = (subId == 0) ? V3(0.05f, 0.95f, 1.15f) : V3(0.10f, 1.05f, 0.55f);
    return wCol * ndl + wCol * 0.45f;
  }

  V3 n = calcNormal(pHit, s, false);
  float ao = calcAO(pHit, n, s);
  float sh = calcShadow(pHit + n * 0.005f, keyDir, 0.02f, 4.0f, 12.f, s);

  V3 alb = {0.5f, 0.5f, 0.5f};
  V3 emiss = {0.f, 0.f, 0.f};
  float rough = 0.45f, metal = 0.05f;

  if (matHit == 1) {
    // Dark FR-4 fiberglass core edge
    alb = {0.11f, 0.17f, 0.14f}; rough = 0.66f;
  } else if (matHit == 2) {
    // Authentic SMTInsider deep green PCB solder mask (#113a27) + subtle fiberglass weave
    float weave = 0.5f + 0.5f * std::sin(pHit.x * 58.f) * std::sin(pHit.z * 58.f);
    alb = V3(0.055f, 0.245f, 0.145f) * (0.94f + 0.10f * weave);
    rough = 0.46f;
    // Live LED point-light spill right onto the green PCB around the LED!
    if (s.boardType == 0) {
      float dx = pHit.x - 0.52f, dz = pHit.z;
      float d2 = dx * dx + dz * dz;
      emiss = emiss + s.ledColor * (0.48f * std::exp(-d2 * 5.2f));
      // Subtle warm thermal halo around the 102 resistor!
      float rx = pHit.x + 0.46f;
      emiss = emiss + V3(0.95f, 0.35f, 0.05f) * (0.18f * s.heatGlow * std::exp(-(rx * rx + dz * dz) * 9.0f));
    }
  } else if (matHit == 3) {
    // Copper trace (#d98845)
    alb = {0.86f, 0.52f, 0.22f}; rough = 0.22f; metal = 0.88f;
  } else if (matHit == 4) {
    // Bright NiSn silver SMD terminations & solder pads
    alb = {0.80f, 0.84f, 0.90f}; rough = 0.18f; metal = 0.92f;
  } else if (matHit == 5) {
    // Machined gold-brass binding posts & SMA RF connectors
    alb = {0.88f, 0.72f, 0.24f}; rough = 0.20f; metal = 0.94f;
  } else if (matHit == 6) {
    // +12.0V Red post collar
    alb = {0.85f, 0.12f, 0.12f}; rough = 0.34f;
  } else if (matHit == 7) {
    // GND Blue post collar
    alb = {0.12f, 0.42f, 0.88f}; rough = 0.34f;
  } else if (matHit == 8) {
    // Jet-black glossy SMD resistor overcoat + CRISP WHITE LASER-PRINTED EIA SILKSCREEN CODE!
    alb = {0.06f, 0.075f, 0.105f}; rough = 0.32f; metal = 0.12f;
    // Procedural crisp laser-printed EIA code on top face (n.y > 0.85)
    if (n.y > 0.85f) {
      float dTxt = 1e5f;
      if (s.boardType == 0 && subId == 102) {
        dTxt = eval3Digits(1, 0, 2, pHit.x + 0.46f, pHit.z, 0.20f, 0.13f);
      } else if (s.boardType == 1) {
        static const float zp[4] = {-0.60f, -0.20f, 0.20f, 0.60f};
        for (int i = 0; i < 4; i++) {
          if (std::fabs(pHit.z - zp[i]) < 0.14f) {
            float lx = pHit.x, lz = pHit.z - zp[i];
            if (i == 0) dTxt = eval3Digits(1, 0, 1, lx, lz, 0.17f, 0.095f);
            else if (i == 1) dTxt = eval3Digits(2, 2, 1, lx, lz, 0.17f, 0.095f);
            else if (i == 2) dTxt = eval3Digits(4, 7, 1, lx, lz, 0.17f, 0.095f);
            else dTxt = eval3Digits(1, 0, 2, lx, lz, 0.17f, 0.095f);
          }
        }
      } else if (s.boardType == 2 && subId == 374) {
        // Authentic 4-digit EIA code "37R4" = 37.4 Ohm!
        dTxt = eval4Digits(3, 7, 10, 4, pHit.x, pHit.z, 0.17f, 0.095f);
      } else if (s.boardType == 2 && subId == 151) {
        // Vertical shunt resistors "151" = 150 Ohm!
        float sx = (pHit.x < 0.f) ? -0.58f : 0.58f;
        dTxt = eval3Digits(1, 5, 1, -(pHit.z + 0.34f), pHit.x - sx, 0.15f, 0.088f);
      }
      if (dTxt < 10.f) {
        float mask = 1.f - ss(0.09f, 0.15f, dTxt);
        alb = lerpv(alb, {0.96f, 0.98f, 1.0f}, mask);
        emiss = emiss + V3(0.35f, 0.38f, 0.42f) * mask;
      }
    }
    // Realistic thermal amber-orange heat glow on loaded SMD resistors!
    float pulse = 0.78f + 0.22f * std::sin(s.t * 4.5f);
    if (s.boardType == 0 && subId == 102) {
      float rx = (pHit.x + 0.46f) / 0.20f;
      float glow = std::exp(-rx * rx * 2.2f) * s.heatGlow * pulse;
      emiss = emiss + V3(1.05f, 0.36f, 0.04f) * (0.48f * glow);
    } else if (s.boardType == 1 && subId == 101) {
      // 100 Ohm parallel branch dissipates highest power (1.44W vs 0.14W on 1000 Ohm)!
      float glow = std::exp(-(pHit.x * pHit.x) * 28.f) * pulse;
      emiss = emiss + V3(1.25f, 0.34f, 0.04f) * (0.65f * glow);
    }
  } else if (matHit == 9) {
    // White alumina ceramic PLCC-2 LED housing
    alb = {0.90f, 0.92f, 0.95f}; rough = 0.34f;
    // Soft internal LED bleed along top inner rim
    float dx = pHit.x - 0.52f, dz = pHit.z;
    float r2 = dx * dx + dz * dz;
    emiss = s.ledColor * (0.32f * std::exp(-r2 * 18.f));
  } else if (matHit == 10) {
    // Bright glowing LED Semiconductor Die!
    alb = s.ledColor;
    emiss = s.ledColor * 1.85f + V3(0.38f, 0.38f, 0.38f);
    rough = 0.12f;
  } else if (matHit == 11) {
    // Silver internal LED reflector cup reflecting die color!
    alb = {0.85f, 0.88f, 0.92f}; rough = 0.14f; metal = 0.94f;
    emiss = s.ledColor * 0.72f;
  }

  // Studio 3-point PBR shading
  V3 vDir = rd * (-1.f);
  V3 hVec = norm(keyDir + vDir);
  float ndl = std::max(0.f, dot(n, keyDir));
  float ndv = std::max(0.f, dot(n, vDir));
  float ndh = std::max(0.f, dot(n, hVec));
  float fres = std::pow(1.f - ndv, 4.f);
  float specPow = lerpf(85.f, 10.f, rough);
  float spec = std::pow(ndh, specPow) * (specPow + 8.f) / 28.f;

  V3 diffCol = alb * (1.f - metal * 0.62f);
  V3 specCol = lerpv({0.06f, 0.06f, 0.06f}, alb, metal);

  V3 lit = diffCol * (V3(1.16f, 1.12f, 1.05f) * (ndl * sh * 1.15f) +
                      V3(0.32f, 0.46f, 0.64f) * (std::max(0.f, dot(n, fillDir)) * 0.56f) +
                      V3(0.24f, 0.34f, 0.48f) * (0.5f + 0.5f * n.y) * 0.70f);
  lit = lit + specCol * (spec * sh * 1.25f);
  float rim = std::pow(1.f - ndv, 3.f) * std::max(0.f, dot(n, rimDir) * 0.6f + 0.4f);
  lit = lit + lerpv({0.18f, 0.64f, 0.85f}, alb, metal * 0.5f) * (rim * 0.52f);
  if (metal > 0.35f) {
    V3 refD = rd - n * (2.f * dot(rd, n));
    float refSky = clampf(refD.y * 0.7f + 0.55f, 0.f, 1.f);
    V3 envC = lerpv({0.20f, 0.28f, 0.38f}, {0.74f, 0.84f, 0.96f}, refSky);
    lit = lit + envC * specCol * ((0.35f + 0.65f * fres) * metal * 0.72f);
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

  // Adaptive 4-tap rotated-grid supersampling ONLY on silhouette/material edges (razor-sharp 1080p CAD!)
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

      float vx = (px / (float)W - 0.5f) * 1.15f;
      float vy = (py / (float)H - 0.5f) * 1.15f;
      float vig = clampf(1.f - (vx * vx + vy * vy) * 0.24f, 0.72f, 1.f);
      col = acesFilm(col * 1.10f * vig);
      col.x = std::pow(clampf(col.x, 0.f, 1.f), 1.f / 2.2f);
      col.y = std::pow(clampf(col.y, 0.f, 1.f), 1.f / 2.2f);
      col.z = std::pow(clampf(col.z, 0.f, 1.f), 1.f / 2.2f);

      size_t o = idx * 3;
      fb[o + 0] = (uint8_t)clampf(col.x * 255.f + 0.5f, 0.f, 255.f);
      fb[o + 1] = (uint8_t)clampf(col.y * 255.f + 0.5f, 0.f, 255.f);
      fb[o + 2] = (uint8_t)clampf(col.z * 255.f + 0.5f, 0.f, 255.f);
    }
  }
}

static SceneParams evalScene1(float t) {
  SceneParams s;
  s.boardType = 0;
  s.t = t;
  s.ledColor = {1.0f, 0.14f, 0.12f}; // Red 2.0V matching screenshot
  s.heatGlow = 0.85f + 0.20f * ss(1.0f, 4.5f, t);
  s.heatArrows = ss(0.8f, 1.8f, t);
  float u = clampf(t / 9.0f, 0.f, 1.f);
  float ang = lerpf(-0.42f, 0.36f, u);
  float dist = lerpf(3.35f, 2.75f, ss(0.f, 1.f, u));
  float elev = lerpf(1.92f, 1.48f, u);
  s.camPos = {std::sin(ang) * dist, elev, std::cos(ang) * dist};
  s.camTarget = {lerpf(-0.08f, 0.04f, u), 0.14f, 0.0f};
  s.fovDeg = 32.f;
  return s;
}

static SceneParams evalScene4(float t) {
  SceneParams s;
  s.t = t;
  s.fovDeg = 33.f;
  if (t < 7.5f) {
    // Part A: Live LED Bias Multi-Color Semiconductor Die Switch (Red -> Green -> Blue -> White)
    s.boardType = 0;
    s.heatGlow = 0.80f;
    s.heatArrows = 0.75f;
    V3 cRed   = {1.05f, 0.12f, 0.10f};
    V3 cGreen = {0.10f, 1.00f, 0.32f};
    V3 cBlue  = {0.12f, 0.48f, 1.15f};
    V3 cWhite = {0.88f, 0.96f, 1.12f};
    if (t < 1.8f) s.ledColor = cRed;
    else if (t < 3.7f) s.ledColor = lerpv(cRed, cGreen, ss(1.8f, 2.05f, t));
    else if (t < 5.6f) s.ledColor = lerpv(cGreen, cBlue, ss(3.7f, 3.95f, t));
    else s.ledColor = lerpv(cBlue, cWhite, ss(5.6f, 5.85f, t));
    float ang = lerpf(-0.30f, 0.32f, t / 7.5f);
    s.camPos = {std::sin(ang) * 3.10f, 1.62f, std::cos(ang) * 3.10f};
    s.camTarget = {0.02f, 0.16f, 0.0f};
  } else if (t < 13.0f) {
    // Part B: R Parallel Dual-Bus 4-Branch SMD Evaluation Board (R_par = 56.6 Ohm)
    s.boardType = 1;
    float u = (t - 7.5f) / 5.5f;
    float ang = lerpf(-0.36f, 0.28f, u);
    s.camPos = {std::sin(ang) * 3.55f, lerpf(2.20f, 1.85f, u), std::cos(ang) * 3.55f};
    s.camTarget = {0.0f, 0.08f, 0.0f};
  } else {
    // Part C: 50-Ohm RF PI Attenuator (6 dB) w/ Brass SMA Connectors & 3D Sinusoidal RF Wave Tubes!
    s.boardType = 2;
    float u = clampf((t - 13.0f) / 5.5f, 0.f, 1.f);
    float ang = lerpf(-0.28f, 0.30f, u);
    s.camPos = {std::sin(ang) * 3.65f, lerpf(1.68f, 1.50f, u), std::cos(ang) * 3.65f};
    s.camTarget = {0.0f, 0.22f, -0.05f};
  }
  return s;
}

static void savePPM(const std::string& path, const std::vector<uint8_t>& fb) {
  FILE* f = std::fopen(path.c_str(), "wb");
  if (!f) { std::perror(path.c_str()); std::exit(1); }
  std::fprintf(f, "P6\n%d %d\n255\n", W, H);
  std::fwrite(fb.data(), 1, fb.size(), f);
  std::fclose(f);
}

int main(int argc, char** argv) {
  if (argc < 2) {
    std::fprintf(stderr, "Usage: %s [preview <dir> | scene1 <frames> | scene4 <frames>]\n", argv[0]);
    return 1;
  }
  std::string mode = argv[1];
  std::vector<uint8_t> fb((size_t)W * H * 3);

  if (mode == "preview") {
    std::string dir = (argc >= 3) ? argv[2] : "/tmp/ohm_3d_prev";
    renderFrame(evalScene1(3.8f), fb);
    savePPM(dir + "/p1_led_red.ppm", fb);
    renderFrame(evalScene4(4.6f), fb);
    savePPM(dir + "/p2_led_blue.ppm", fb);
    renderFrame(evalScene4(10.0f), fb);
    savePPM(dir + "/p3_r_parallel.ppm", fb);
    renderFrame(evalScene4(15.5f), fb);
    savePPM(dir + "/p4_rf_pi_atten.ppm", fb);
    return 0;
  }

  int total = (argc >= 3) ? std::atoi(argv[2]) : (mode == "scene1" ? 270 : 555);
  int iStart = (argc >= 4) ? std::atoi(argv[3]) : 0;
  int iEnd = (argc >= 5) ? std::atoi(argv[4]) : total;
  for (int i = iStart; i < iEnd; i++) {
    float t = i / 30.f;
    SceneParams sp = (mode == "scene1") ? evalScene1(t) : evalScene4(t);
    renderFrame(sp, fb);
    std::fwrite(fb.data(), 1, fb.size(), stdout);
    if (((i - iStart) + 1) % 60 == 0 || i + 1 == iEnd) {
      std::fprintf(stderr, "[ohm_render_3d:%s] %d/%d frames (%.1f%%)\n",
                   mode.c_str(), i + 1, total, 100.f * (i + 1) / total);
    }
  }
  return 0;
}
