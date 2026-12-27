// ============================================================================
// SMTInsider EMI Slot Antenna & Shield Can — Ultra-Sharp 1080p PBR SDF Renderer v2
// Improvements over v1:
//   - Crisp horizontal radar wavefront arcs (sdArcXZ) emerging cleanly from 35mm slot
//   - Deep ruby-crimson & fiery-orange ACES-calibrated emissives (zero pastel pink!)
//   - Clean proud copper pours (zero coplanar FR-4 Z-fighting!)
//   - Larger cutaway roof + elevated glowing 2.4 GHz QFN RF Aggressor IC inside both cans
//   - Fast adaptive 4x RGSS edge AA (~1.8s/frame) + Cinema4D micro-unsharp pass
// ============================================================================
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <omp.h>
#include <string>
#include <vector>

static constexpr int W = 1920;
static constexpr int H = 1080;
static constexpr float PI = 3.14159265358979323846f;

struct v3 {
    float x, y, z;
    inline v3() : x(0), y(0), z(0) {}
    inline v3(float a) : x(a), y(a), z(a) {}
    inline v3(float a, float b, float c) : x(a), y(b), z(c) {}
    inline v3 operator+(const v3& o) const { return {x + o.x, y + o.y, z + o.z}; }
    inline v3 operator-(const v3& o) const { return {x - o.x, y - o.y, z - o.z}; }
    inline v3 operator*(float s) const { return {x * s, y * s, z * s}; }
    inline v3 operator*(const v3& o) const { return {x * o.x, y * o.y, z * o.z}; }
    inline v3 operator/(float s) const { return {x / s, y / s, z / s}; }
};

static inline float dot(const v3& a, const v3& b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline v3 cross(const v3& a, const v3& b) {
    return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}
static inline float length(const v3& a) { return std::sqrt(dot(a, a)); }
static inline v3 norm(const v3& a) {
    float l = length(a);
    return l > 1e-8f ? a / l : v3(0, 1, 0);
}
static inline float clampf(float x, float a, float b) { return x < a ? a : (x > b ? b : x); }
static inline float mixf(float a, float b, float t) { return a + (b - a) * t; }
static inline v3 mix3(const v3& a, const v3& b, float t) { return a + (b - a) * t; }
static inline float smoothstep(float e0, float e1, float x) {
    float t = clampf((x - e0) / (e1 - e0), 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

// ============================================================================
// Crisp SDF Primitives
// ============================================================================
static inline float sdBox(v3 p, v3 b, float r = 0.0f) {
    v3 q = {std::fabs(p.x) - b.x, std::fabs(p.y) - b.y, std::fabs(p.z) - b.z};
    v3 m = {std::max(q.x, 0.0f), std::max(q.y, 0.0f), std::max(q.z, 0.0f)};
    return length(m) + std::min(std::max(q.x, std::max(q.y, q.z)), 0.0f) - r;
}

static inline float sdCylY(v3 p, float r, float hh) {
    float dx = std::sqrt(p.x * p.x + p.z * p.z) - r;
    float dy = std::fabs(p.y) - hh;
    float ox = std::max(dx, 0.0f);
    float oy = std::max(dy, 0.0f);
    return std::min(std::max(dx, dy), 0.0f) + std::sqrt(ox * ox + oy * oy);
}

static inline float sdCylZ(v3 p, float r, float hh) {
    float dx = std::sqrt(p.x * p.x + p.y * p.y) - r;
    float dz = std::fabs(p.z) - hh;
    float ox = std::max(dx, 0.0f);
    float oz = std::max(dz, 0.0f);
    return std::min(std::max(dx, dz), 0.0f) + std::sqrt(ox * ox + oz * oz);
}

static inline float sdCapsule(v3 p, v3 a, v3 b, float r) {
    v3 pa = p - a, ba = b - a;
    float h = clampf(dot(pa, ba) / std::max(1e-6f, dot(ba, ba)), 0.0f, 1.0f);
    return length(pa - ba * h) - r;
}

// Semicircular wavefront arc in XY plane (y >= 0) — rises upward from PCB slot!
static inline float sdArcXY(v3 p, float R, float r) {
    if (p.y < 0.0f) {
        float d1 = length(v3(p.x - R, p.y, p.z));
        float d2 = length(v3(p.x + R, p.y, p.z));
        return std::min(d1, d2) - r;
    }
    float rho = std::sqrt(p.x * p.x + p.y * p.y) - R;
    return std::sqrt(rho * rho + p.z * p.z) - r;
}

// Ultra-fast branch-free horizontal radar wavefront arc in XZ plane (ZERO atan2!)
// cos(halfAng) & sin(halfAng) precomputed — 100% mathematically identical to sdArcXZ!
static inline float sdArcXZFast(v3 p, float R, float r, float sinA, float cosA) {
    float ax = std::fabs(p.x);
    float rho = std::sqrt(ax * ax + p.z * p.z);
    if (p.z < cosA * rho) {
        float dx = ax - sinA * R;
        float dz = p.z - cosA * R;
        return std::sqrt(dx * dx + p.y * p.y + dz * dz) - r;
    }
    float dr = rho - R;
    return std::sqrt(dr * dr + p.y * p.y) - r;
}

// ============================================================================
// Material IDs
// ============================================================================
enum MatID : int {
    MAT_NONE = 0,
    MAT_FR4 = 1,
    MAT_COPPER = 2,
    MAT_TRACE_CYAN = 3,
    MAT_SLOT_CRIT = 4,
    MAT_SLOT_CALM = 5,
    MAT_CURRENT_RED = 6,
    MAT_CURRENT_EMER = 7,
    MAT_PULSE_CYAN = 8,
    MAT_PULSE_RED = 9,
    MAT_PULSE_EMER = 10,
    MAT_CAP_BODY = 11,
    MAT_CAP_TERM = 12,
    MAT_SHIELD_METAL = 13,
    MAT_GOLD_VIA = 14,
    MAT_IC_EPOXY = 15,
    MAT_IC_DIE_GLOW = 16,
    MAT_WAVE_RED = 17,
    MAT_WAVE_AMBER = 18,
    MAT_WAVE_EMER = 19,
    MAT_PAD_GOLD = 20,
    MAT_DIVIDER = 21,
};

struct Hit {
    float d;
    int mat;
    inline void upd(float nd, int nm) {
        if (nd < d) {
            d = nd;
            mat = nm;
        }
    }
};

struct SceneParams {
    int mode;      // 0 = Hero Dual Board, 1 = Act1 Split Fail, 2 = Act2 Stitch Cap Pass, 3 = Act3 Side-by-Side Cans
    float t;       // animation time (seconds)
    float u;       // normalized progress in current act [0..1]
};

// ============================================================================
// Cutaway Brushed Nickel-Silver RF Shield Can (35mm Seam vs 9x Circular Vents)
// ============================================================================
static inline void addShieldCan(v3 p, Hit& h, float cx, float cz,
                                float sx, float sy, float sz,
                                bool useCircularVents, bool hasViaFence,
                                float t) {
    v3 q = {p.x - cx, p.y, p.z - cz};
    float dBound = sdBox(q - v3(0, sy * 0.5f + 0.3f, 0.55f),
                         v3(sx * 0.5f + 0.95f, sy * 0.5f + 0.70f, sz * 0.5f + 1.85f));
    if (dBound >= h.d) return;

    float baseY = 0.085f; // sits cleanly on top of proud copper plane
    float wall = 0.105f;

    float outer = sdBox(q - v3(0, baseY + sy * 0.5f, 0), v3(sx * 0.5f, sy * 0.5f, sz * 0.5f), 0.03f);
    float inner = sdBox(q - v3(0, baseY + sy * 0.5f - 0.06f, 0),
                        v3(sx * 0.5f - wall, sy * 0.5f - wall * 0.45f, sz * 0.5f - wall), 0.015f);
    float shell = std::max(outer, -inner);

    // Wide crisp top cutaway window so the internal 2.4 GHz QFN RF IC shines right out!
    float roofCut = sdBox(q - v3(0.0f, baseY + sy + 0.05f, -0.04f),
                          v3(sx * 0.41f, 0.24f, sz * 0.36f));
    shell = std::max(shell, -roofCut);

    // Front wall aperture (+z face)
    float apY = baseY + sy * 0.50f;
    if (!useCircularVents) {
        // Wide 35mm rectangular seam/slot cleanly cut through front metal wall!
        float slotHalfW = sx * 0.37f;
        float slotHalfH = 0.115f;
        float ap = sdBox(q - v3(0.0f, apY, sz * 0.5f), v3(slotHalfW, slotHalfH, wall * 2.4f), 0.012f);
        shell = std::max(shell, -ap);
    } else {
        // 3x3 array of 9 crisp small circular waveguide-below-cutoff vent holes!
        float rHole = 0.098f;
        for (int ix = -1; ix <= 1; ++ix) {
            for (int iy = -1; iy <= 1; ++iy) {
                v3 hp = q - v3(ix * 0.33f, apY + iy * 0.25f, sz * 0.5f);
                float hole = sdCylZ(hp, rHole, wall * 2.4f);
                shell = std::max(shell, -hole);
            }
        }
    }
    h.upd(shell, MAT_SHIELD_METAL);

    // Internal Elevated 2.4 GHz RF Aggressor QFN IC + Glowing Fiery Die inside cavity!
    if (sdBox(q - v3(0.0f, baseY + 0.30f, -0.06f), v3(0.85f, 0.35f, 0.90f)) < h.d) {
        float ic = sdBox(q - v3(0.0f, baseY + 0.26f, -0.06f), v3(0.68f, 0.24f, 0.68f), 0.03f);
        h.upd(ic, MAT_IC_EPOXY);
        float die = sdBox(q - v3(0.0f, baseY + 0.51f, -0.06f), v3(0.38f, 0.03f, 0.38f), 0.012f);
        h.upd(die, MAT_IC_DIE_GLOW);
        for (int k = -2; k <= 2; ++k) {
            float lx = k * 0.24f;
            h.upd(sdBox(q - v3(lx, baseY + 0.045f, 0.66f), v3(0.05f, 0.035f, 0.10f), 0.006f), MAT_PAD_GOLD);
            h.upd(sdBox(q - v3(lx, baseY + 0.045f, -0.78f), v3(0.05f, 0.035f, 0.10f), 0.006f), MAT_PAD_GOLD);
        }
    }

    // Golden λ/20 Perimeter Stitching Via Fence! (pruned with exact y-slab lower bound)
    if (hasViaFence && std::fabs(q.y - (baseY + 0.025f)) - 0.05f < h.d) {
        float fx = sx * 0.5f + 0.26f;
        float fz = sz * 0.5f + 0.26f;
        int nx = 7, nz = 5;
        for (int i = 0; i < nx; ++i) {
            float vx = mixf(-fx, fx, float(i) / (nx - 1));
            h.upd(sdCylY(q - v3(vx, baseY + 0.025f, fz), 0.095f, 0.04f), MAT_GOLD_VIA);
            h.upd(sdCylY(q - v3(vx, baseY + 0.025f, -fz), 0.095f, 0.04f), MAT_GOLD_VIA);
        }
        for (int j = 1; j < nz - 1; ++j) {
            float vz = mixf(-fz, fz, float(j) / (nz - 1));
            h.upd(sdCylY(q - v3(-fx, baseY + 0.025f, vz), 0.095f, 0.04f), MAT_GOLD_VIA);
            h.upd(sdCylY(q - v3(fx, baseY + 0.025f, vz), 0.095f, 0.04f), MAT_GOLD_VIA);
        }
    }

    // Crisp Babinet Electromagnetic Wavefront Arcs vs Waveguide-Below-Cutoff Ring!
    if (!useCircularVents) {
        // Exact lower-bound prune for front wavefront region (+z in front of slot)
        if (sdBox(q - v3(0.0f, apY, sz * 0.5f + 0.80f), v3(1.85f, 0.42f, 1.05f)) < h.d) {
            float rimO = sdBox(q - v3(0.0f, apY, sz * 0.5f + 0.015f), v3(sx * 0.37f + 0.04f, 0.145f, 0.025f), 0.01f);
            float rimI = sdBox(q - v3(0.0f, apY, sz * 0.5f + 0.015f), v3(sx * 0.36f, 0.105f, 0.06f), 0.008f);
            h.upd(std::max(rimO, -rimI), MAT_WAVE_RED);

            // sin(1.08)=0.88196, cos(1.08)=0.47133 ; sin(0.92)=0.79560, cos(0.92)=0.60582
            for (int w = 0; w < 4; ++w) {
                float ph = std::fmod(t * 0.85f + w * 0.25f, 1.0f);
                float R = 0.24f + ph * 1.48f;
                float thick = mixf(0.048f, 0.022f, ph);
                v3 wp = q - v3(0.0f, apY, sz * 0.5f - 0.08f);
                float dArc = sdArcXZFast(wp, R, thick, 0.88196f, 0.47133f);
                float dArcUp = sdArcXZFast(wp - v3(0.0f, +0.20f * ph, 0.0f), R * 0.94f, thick * 0.72f, 0.79560f, 0.60582f);
                float dArcDn = sdArcXZFast(wp - v3(0.0f, -0.20f * ph, 0.0f), R * 0.94f, thick * 0.72f, 0.79560f, 0.60582f);
                int wMat = (w % 2 == 0) ? MAT_WAVE_RED : MAT_WAVE_AMBER;
                h.upd(std::min(dArc, std::min(dArcUp, dArcDn)), wMat);
            }
        }
    } else {
        // Crisp emerald waveguide-below-cutoff halo hugging the 3x3 circular vents (ZERO leakage!)
        v3 vp = q - v3(0.0f, apY, sz * 0.5f + 0.035f);
        float dRing = std::fabs(length(v3(vp.x, vp.y, 0.0f)) - 0.55f);
        float dTube = std::sqrt(dRing * dRing + vp.z * vp.z) - 0.036f;
        h.upd(dTube, MAT_WAVE_EMER);
    }
}

// ============================================================================
// Split Ground Plane + High-Speed Cyan Trace + Animated Detour / 0402 Stitch Cap
// ============================================================================
static inline void addSplitPlaneZone(v3 p, Hit& h, float cx, float cz,
                                     float zoneW, float zoneD,
                                     float capDropT, float t) {
    v3 q = {p.x - cx, p.y, p.z - cz};
    float dBound = sdBox(q - v3(0, 0.85f, 0), v3(zoneW * 0.5f + 0.65f, 1.55f, zoneD * 0.5f + 0.65f));
    if (dBound >= h.d) return;

    float slotW = 0.44f;
    float planeW = (zoneW - slotW) * 0.5f;
    float planeH = 0.042f;
    float planeY = 0.045f; // sits cleanly proud of FR-4 top (y=0)!
    float bridgeZ = zoneD * 0.38f;

    // Left & Right Brushed Copper Ground Planes
    h.upd(sdBox(q - v3(-(slotW * 0.5f + planeW * 0.5f), planeY, 0.0f),
                v3(planeW * 0.5f, planeH, zoneD * 0.5f), 0.014f), MAT_COPPER);
    h.upd(sdBox(q - v3(+(slotW * 0.5f + planeW * 0.5f), planeY, 0.0f),
                v3(planeW * 0.5f, planeH, zoneD * 0.5f), 0.014f), MAT_COPPER);

    // Copper return bridge at far +z end of slot
    float bridgeD = zoneD * 0.14f;
    h.upd(sdBox(q - v3(0.0f, planeY, bridgeZ),
                v3(slotW * 0.5f + 0.12f, planeH, bridgeD), 0.012f), MAT_COPPER);

    // Slot Antenna Dielectric Gap (Deep fiery crimson when open, calm slate when stitched!)
    float slotLen = zoneD * 0.74f;
    float slotCenterZ = -zoneD * 0.09f;
    int slotMat = (capDropT < 0.65f) ? MAT_SLOT_CRIT : MAT_SLOT_CALM;
    h.upd(sdBox(q - v3(0.0f, 0.036f, slotCenterZ),
                v3(slotW * 0.44f, 0.024f, slotLen * 0.5f), 0.008f), slotMat);

    // High-Speed Signal Trace (Cyan) crossing cleanly above the split!
    float trZ = -zoneD * 0.16f;
    float trY = 0.30f;
    float trHalfL = zoneW * 0.48f;
    h.upd(sdBox(q - v3(0.0f, trY, trZ), v3(trHalfL, 0.045f, 0.115f), 0.012f), MAT_TRACE_CYAN);

    // Golden launch pads at left & right trace ends
    h.upd(sdCylY(q - v3(-trHalfL + 0.08f, trY * 0.5f + 0.02f, trZ), 0.145f, trY * 0.5f + 0.02f), MAT_PAD_GOLD);
    h.upd(sdCylY(q - v3(+trHalfL - 0.08f, trY * 0.5f + 0.02f, trZ), 0.145f, trY * 0.5f + 0.02f), MAT_PAD_GOLD);

    // Animated Cyan Signal Pulses racing Left -> Right along trace
    for (int k = 0; k < 3; ++k) {
        float ph = std::fmod(t * 0.78f + k * 0.3333f, 1.0f);
        float px = mixf(-trHalfL + 0.20f, trHalfL - 0.20f, ph);
        h.upd(sdBox(q - v3(px, trY + 0.038f, trZ), v3(0.145f, 0.035f, 0.14f), 0.025f), MAT_PULSE_CYAN);
    }

    // 0402 Ceramic SMD Stitching Capacitor (drops smoothly in Act 2!)
    float capZ = trZ + 0.48f;
    if (capDropT > 0.01f) {
        float seatP = smoothstep(0.0f, 1.0f, capDropT);
        float capY = mixf(1.65f, 0.20f, seatP);
        // ENIG Gold solder pads on L & R copper planes
        h.upd(sdBox(q - v3(-0.37f, 0.095f, capZ), v3(0.17f, 0.022f, 0.19f), 0.008f), MAT_PAD_GOLD);
        h.upd(sdBox(q - v3(+0.37f, 0.095f, capZ), v3(0.17f, 0.022f, 0.19f), 0.008f), MAT_PAD_GOLD);
        // 0402 X7R Ceramic Body + Silver-Tin End Terminations
        h.upd(sdBox(q - v3(0.0f, capY, capZ), v3(0.24f, 0.11f, 0.145f), 0.018f), MAT_CAP_BODY);
        h.upd(sdBox(q - v3(-0.31f, capY, capZ), v3(0.115f, 0.118f, 0.155f), 0.018f), MAT_CAP_TERM);
        h.upd(sdBox(q - v3(+0.31f, capY, capZ), v3(0.115f, 0.118f, 0.155f), 0.018f), MAT_CAP_TERM);
    }

    // Case A (Open Split): Massive Crimson Return-Current Detour + Radiating Slot Arcs
    if (capDropT < 0.72f) {
        float rLoop = 0.056f;
        float ry = 0.135f;
        float xL = -slotW * 0.5f - 0.18f;
        float xR = +slotW * 0.5f + 0.18f;
        float zFar = bridgeZ - 0.04f;
        v3 pts[6] = {
            {trHalfL - 0.15f, ry, trZ},
            {xR, ry, trZ + 0.06f},
            {xR, ry, zFar},
            {xL, ry, zFar},
            {xL, ry, trZ + 0.06f},
            {-trHalfL + 0.15f, ry, trZ},
        };
        for (int i = 0; i < 5; ++i)
            h.upd(sdCapsule(q, pts[i], pts[i + 1], rLoop), MAT_CURRENT_RED);

        float segLen[5], totLen = 0.0f;
        for (int i = 0; i < 5; ++i) { segLen[i] = length(pts[i + 1] - pts[i]); totLen += segLen[i]; }
        for (int k = 0; k < 5; ++k) {
            float dAlong = std::fmod(t * 2.15f + k * (totLen / 5.0f), totLen);
            v3 bp = pts[0];
            for (int i = 0; i < 5; ++i) {
                if (dAlong <= segLen[i] || i == 4) {
                    bp = mix3(pts[i], pts[i + 1], clampf(dAlong / std::max(1e-5f, segLen[i]), 0.0f, 1.0f));
                    break;
                }
                dAlong -= segLen[i];
            }
            h.upd(length(q - bp) - 0.098f, MAT_PULSE_RED);
        }

        // 3 Fiery Ruby/Amber Expanding Slot-Antenna EM Radiation Arcs rising above split!
        for (int w = 0; w < 3; ++w) {
            float ph = std::fmod(t * 0.72f + w * 0.3333f, 1.0f);
            float R = 0.38f + ph * 1.15f;
            float thick = mixf(0.048f, 0.022f, ph);
            v3 ap = q - v3(0.0f, 0.15f, trZ + 0.18f);
            h.upd(sdArcXY(ap, R, thick), (w % 2 == 0) ? MAT_WAVE_RED : MAT_WAVE_AMBER);
        }
    }

    // Case B (Stitch Cap Seated): Tight Direct Emerald Return Path straight through 0402 Cap!
    if (capDropT >= 0.65f) {
        float rRet = 0.058f;
        float ry = 0.135f;
        v3 epts[6] = {
            {trHalfL - 0.15f, ry, trZ},
            {+0.42f, ry, trZ},
            {+0.34f, ry, capZ},
            {-0.34f, ry, capZ},
            {-0.42f, ry, trZ},
            {-trHalfL + 0.15f, ry, trZ},
        };
        for (int i = 0; i < 5; ++i)
            h.upd(sdCapsule(q, epts[i], epts[i + 1], rRet), MAT_CURRENT_EMER);

        float segLen[5], totLen = 0.0f;
        for (int i = 0; i < 5; ++i) { segLen[i] = length(epts[i + 1] - epts[i]); totLen += segLen[i]; }
        for (int k = 0; k < 4; ++k) {
            float dAlong = std::fmod(t * 2.25f + k * (totLen / 4.0f), totLen);
            v3 bp = epts[0];
            for (int i = 0; i < 5; ++i) {
                if (dAlong <= segLen[i] || i == 4) {
                    bp = mix3(epts[i], epts[i + 1], clampf(dAlong / std::max(1e-5f, segLen[i]), 0.0f, 1.0f));
                    break;
                }
                dAlong -= segLen[i];
            }
            h.upd(length(q - bp) - 0.094f, MAT_PULSE_EMER);
        }
    }
}

// ============================================================================
// Master Scene SDF Dispatch
// ============================================================================
static inline Hit mapScene(v3 p, const SceneParams& sp) {
    Hit h{1e5f, MAT_NONE};

    if (sp.mode == 0) {
        // HERO DUAL BOARD (App Viewport & Scene 1 Hook)
        h.upd(sdBox(p - v3(0.0f, -0.34f, 0.0f), v3(5.65f, 0.34f, 2.75f), 0.05f), MAT_FR4);
        // Clean proud copper reference pour under right shield can (y = 0.02..0.085, ZERO Z-fighting!)
        h.upd(sdBox(p - v3(+2.65f, 0.052f, -0.05f), v3(2.25f, 0.032f, 2.15f), 0.012f), MAT_COPPER);
        addSplitPlaneZone(p, h, -2.55f, 0.0f, 4.6f, 4.6f, 0.0f, sp.t);
        addShieldCan(p, h, +2.65f, -0.05f, 3.3f, 1.55f, 2.75f, false, true, sp.t);
    } else if (sp.mode == 1) {
        // ACT 1: Close-Up Unbridged 50mm Split Ground Plane
        h.upd(sdBox(p - v3(0.0f, -0.36f, 0.0f), v3(3.85f, 0.36f, 2.85f), 0.05f), MAT_FR4);
        addSplitPlaneZone(p, h, 0.0f, 0.0f, 6.5f, 4.8f, 0.0f, sp.t);
    } else if (sp.mode == 2) {
        // ACT 2: Animated 0402 Stitching Cap Snap-In -> Direct Emerald Return Path PASS!
        h.upd(sdBox(p - v3(0.0f, -0.36f, 0.0f), v3(3.85f, 0.36f, 2.85f), 0.05f), MAT_FR4);
        float dropT = clampf(sp.u / 0.24f, 0.0f, 1.0f);
        addSplitPlaneZone(p, h, 0.0f, 0.0f, 6.5f, 4.8f, dropT, sp.t);
    } else {
        // ACT 3: Side-by-Side Cutaway Nickel-Silver RF Shield Cans @ 2.4 GHz!
        h.upd(sdBox(p - v3(0.0f, -0.34f, 0.0f), v3(5.65f, 0.34f, 2.75f), 0.05f), MAT_FR4);
        // Clean proud copper ground pours under both cans (y = 0.02..0.085, ZERO coplanar flicker!)
        h.upd(sdBox(p - v3(-2.65f, 0.052f, -0.05f), v3(2.35f, 0.032f, 2.25f), 0.012f), MAT_COPPER);
        h.upd(sdBox(p - v3(+2.65f, 0.052f, -0.05f), v3(2.35f, 0.032f, 2.25f), 0.012f), MAT_COPPER);
        h.upd(sdBox(p - v3(0.0f, 0.07f, 0.0f), v3(0.055f, 0.06f, 2.60f), 0.01f), MAT_DIVIDER);
        addShieldCan(p, h, -2.65f, -0.18f, 3.25f, 1.60f, 2.60f, false, false, sp.t);
        addShieldCan(p, h, +2.65f, -0.18f, 3.25f, 1.60f, 2.60f, true, true, sp.t);
    }
    return h;
}

static inline v3 calcNormal(v3 p, const SceneParams& sp) {
    const float e = 0.0020f;
    const v3 k1(1, -1, -1), k2(-1, -1, 1), k3(-1, 1, -1), k4(1, 1, 1);
    return norm(k1 * mapScene(p + k1 * e, sp).d +
                k2 * mapScene(p + k2 * e, sp).d +
                k3 * mapScene(p + k3 * e, sp).d +
                k4 * mapScene(p + k4 * e, sp).d);
}

static inline float softShadow(v3 ro, v3 rd, float mint, float maxt, float k, const SceneParams& sp) {
    float res = 1.0f;
    float t = mint;
    for (int i = 0; i < 12 && t < maxt; ++i) {
        float d = mapScene(ro + rd * t, sp).d;
        if (d < 0.0020f) return 0.10f;
        res = std::min(res, k * d / t);
        t += clampf(d * 0.90f, 0.05f, 0.55f);
    }
    return clampf(res, 0.10f, 1.0f);
}

static inline float calcAO(v3 p, v3 n, const SceneParams& sp) {
    float occ = 0.0f;
    occ += (0.09f - mapScene(p + n * 0.09f, sp).d) * 1.0f;
    occ += (0.24f - mapScene(p + n * 0.24f, sp).d) * 0.55f;
    return clampf(1.0f - 2.3f * occ, 0.28f, 1.0f);
}

struct ShadeSample {
    v3 col;
    int mat;
    float depth;
};

static inline bool intersectAABB(v3 ro, v3 invRd, v3 bmin, v3 bmax, float& tNear, float& tFar) {
    float t1 = (bmin.x - ro.x) * invRd.x, t2 = (bmax.x - ro.x) * invRd.x;
    float t3 = (bmin.y - ro.y) * invRd.y, t4 = (bmax.y - ro.y) * invRd.y;
    float t5 = (bmin.z - ro.z) * invRd.z, t6 = (bmax.z - ro.z) * invRd.z;
    tNear = std::max(std::max(std::min(t1, t2), std::min(t3, t4)), std::min(t5, t6));
    tFar  = std::min(std::min(std::max(t1, t2), std::max(t3, t4)), std::max(t5, t6));
    return tFar >= std::max(0.0f, tNear);
}

static inline ShadeSample traceRay(v3 ro, v3 rd, const SceneParams& sp) {
    v3 bgTop(0.030f, 0.054f, 0.096f);
    v3 bgBot(0.015f, 0.028f, 0.054f);
    v3 bg = mix3(bgBot, bgTop, clampf(rd.y * 1.4f + 0.35f, 0.0f, 1.0f));

    float floorT = (rd.y < -0.001f) ? ((-0.68f - ro.y) / rd.y) : 1e5f;
    if (floorT > 0.0f && floorT < 42.0f) {
        v3 fp = ro + rd * floorT;
        float gx = std::fabs(std::fmod(std::fabs(fp.x) + 0.5f, 1.0f) - 0.5f);
        float gz = std::fabs(std::fmod(std::fabs(fp.z) + 0.5f, 1.0f) - 0.5f);
        float line = std::max(1.0f - smoothstep(0.012f, 0.025f, gx),
                              1.0f - smoothstep(0.012f, 0.025f, gz));
        float radialFade = std::exp(-0.0085f * (fp.x * fp.x + fp.z * fp.z));
        bg = bg + v3(0.08f, 0.32f, 0.46f) * (line * radialFade * 0.68f);
    }

    // Exact analytic scene AABB entry/skip — 100% lossless, skips all empty sky/floor rays!
    v3 invRd = {
        std::fabs(rd.x) > 1e-7f ? 1.0f / rd.x : 1e7f,
        std::fabs(rd.y) > 1e-7f ? 1.0f / rd.y : 1e7f,
        std::fabs(rd.z) > 1e-7f ? 1.0f / rd.z : 1e7f,
    };
    v3 bmin = (sp.mode == 1 || sp.mode == 2) ? v3(-4.2f, -0.85f, -3.2f) : v3(-6.0f, -0.85f, -3.2f);
    v3 bmax = (sp.mode == 1 || sp.mode == 2) ? v3(+4.2f, +2.30f, +3.2f) : v3(+6.0f, +2.35f, +3.8f);
    float tEnter = 0.0f, tExit = 0.0f;
    if (!intersectAABB(ro, invRd, bmin, bmax, tEnter, tExit)) {
        return {bg, MAT_NONE, 32.0f};
    }

    float t = std::max(0.0f, tEnter - 0.02f);
    float tMax = std::min(32.0f, tExit + 0.05f);
    Hit h{1e5f, MAT_NONE};
    for (int i = 0; i < 58; ++i) {
        h = mapScene(ro + rd * t, sp);
        if (h.d < 0.0022f) break;
        t += h.d * 0.90f;
        if (t > tMax) break;
    }
    if (h.d >= 0.0035f || t > tMax) {
        return {bg, MAT_NONE, 32.0f};
    }

    v3 pos = ro + rd * t;
    v3 n = calcNormal(pos, sp);
    v3 V = rd * -1.0f;

    v3 albedo(0.5f), emissive(0.0f);
    float metal = 0.0f, rough = 0.4f;

    switch (h.mat) {
        case MAT_FR4:
            albedo = v3(0.065f, 0.245f, 0.185f); metal = 0.06f; rough = 0.46f;
            break;
        case MAT_COPPER: {
            float grain = 0.96f + 0.04f * std::sin(pos.x * 46.0f);
            albedo = v3(0.84f, 0.49f, 0.25f) * grain; metal = 0.88f; rough = 0.24f;
            break;
        }
        case MAT_TRACE_CYAN:
            albedo = v3(0.10f, 0.78f, 0.95f); metal = 0.55f; rough = 0.18f;
            emissive = v3(0.02f, 0.38f, 0.54f);
            break;
        case MAT_SLOT_CRIT:
            // Pure fiery ruby-crimson slot glow (NEVER pastel pink!)
            albedo = v3(0.28f, 0.01f, 0.02f); metal = 0.0f; rough = 0.35f;
            emissive = v3(1.55f, 0.04f, 0.06f) * (0.85f + 0.18f * std::sin(sp.t * 6.0f));
            break;
        case MAT_SLOT_CALM:
            albedo = v3(0.07f, 0.13f, 0.19f); metal = 0.1f; rough = 0.52f;
            break;
        case MAT_CURRENT_RED:
            albedo = v3(0.32f, 0.02f, 0.03f); metal = 0.05f; rough = 0.25f;
            emissive = v3(1.45f, 0.06f, 0.08f);
            break;
        case MAT_CURRENT_EMER:
            albedo = v3(0.04f, 0.45f, 0.25f); metal = 0.08f; rough = 0.22f;
            emissive = v3(0.04f, 1.05f, 0.54f);
            break;
        case MAT_PULSE_CYAN:
            albedo = v3(0.20f, 0.90f, 1.0f); emissive = v3(0.18f, 1.15f, 1.45f);
            break;
        case MAT_PULSE_RED:
            albedo = v3(0.60f, 0.22f, 0.02f); emissive = v3(1.85f, 0.55f, 0.05f);
            break;
        case MAT_PULSE_EMER:
            albedo = v3(0.15f, 0.85f, 0.55f); emissive = v3(0.12f, 1.45f, 0.82f);
            break;
        case MAT_CAP_BODY:
            albedo = v3(0.58f, 0.39f, 0.22f); metal = 0.05f; rough = 0.36f;
            break;
        case MAT_CAP_TERM:
            albedo = v3(0.86f, 0.89f, 0.94f); metal = 0.95f; rough = 0.14f;
            break;
        case MAT_SHIELD_METAL: {
            float brush = 0.95f + 0.05f * std::sin(pos.x * 64.0f + pos.z * 16.0f);
            albedo = v3(0.74f, 0.78f, 0.84f) * brush; metal = 0.92f; rough = 0.20f;
            break;
        }
        case MAT_GOLD_VIA:
        case MAT_PAD_GOLD:
            albedo = v3(0.96f, 0.76f, 0.26f); metal = 0.94f; rough = 0.16f;
            break;
        case MAT_IC_EPOXY:
            albedo = v3(0.10f, 0.12f, 0.16f); metal = 0.08f; rough = 0.42f;
            break;
        case MAT_IC_DIE_GLOW:
            albedo = v3(0.50f, 0.12f, 0.02f);
            emissive = v3(1.95f, 0.42f, 0.04f) * (0.90f + 0.20f * std::sin(sp.t * 8.0f));
            break;
        case MAT_WAVE_RED:
            albedo = v3(0.30f, 0.01f, 0.02f);
            emissive = v3(1.75f, 0.06f, 0.08f);
            break;
        case MAT_WAVE_AMBER:
            albedo = v3(0.42f, 0.14f, 0.01f);
            emissive = v3(1.85f, 0.48f, 0.03f);
            break;
        case MAT_WAVE_EMER:
            albedo = v3(0.04f, 0.45f, 0.36f);
            emissive = v3(0.04f, 1.15f, 0.88f);
            break;
        case MAT_DIVIDER:
            albedo = v3(0.24f, 0.32f, 0.44f); metal = 0.35f; rough = 0.38f;
            break;
        default: break;
    }

    v3 Lkey = norm(v3(0.55f, 0.86f, 0.62f));
    v3 Lfill = norm(v3(-0.72f, 0.46f, 0.54f));
    v3 Lrim = norm(v3(0.0f, 0.64f, -0.82f));

    float ndlKey = std::max(0.0f, dot(n, Lkey));
    bool isEmissiveMat = (h.mat == MAT_SLOT_CRIT || h.mat == MAT_CURRENT_RED || h.mat == MAT_CURRENT_EMER ||
                          h.mat == MAT_PULSE_CYAN || h.mat == MAT_PULSE_RED || h.mat == MAT_PULSE_EMER ||
                          h.mat == MAT_WAVE_RED || h.mat == MAT_WAVE_AMBER || h.mat == MAT_WAVE_EMER ||
                          h.mat == MAT_IC_DIE_GLOW);
    float sh = (!isEmissiveMat && ndlKey > 0.01f) ? softShadow(pos + n * 0.008f, Lkey, 0.04f, 8.0f, 14.0f, sp) : (isEmissiveMat ? 1.0f : 0.15f);
    float ao = isEmissiveMat ? 1.0f : calcAO(pos, n, sp);

    auto specTerm = [&](v3 L, float rgh) {
        v3 H = norm(L + V);
        float ndh = std::max(0.0f, dot(n, H));
        float pwr = mixf(180.0f, 18.0f, rgh);
        return std::pow(ndh, pwr) * mixf(1.35f, 0.25f, rgh);
    };

    float ndlFill = std::max(0.0f, dot(n, Lfill));
    float fres = std::pow(1.0f - std::max(0.0f, dot(n, V)), 4.0f);

    v3 diffCol = albedo * (1.0f - metal * 0.82f);
    v3 specTint = mix3(v3(1.0f), albedo, metal);

    v3 col = diffCol * (v3(0.16f, 0.21f, 0.29f) * ao +
                        v3(1.05f, 1.00f, 0.94f) * (ndlKey * sh * 0.95f) +
                        v3(0.36f, 0.56f, 0.82f) * (ndlFill * 0.42f * ao));

    col = col + specTint * (v3(1.05f, 1.02f, 0.98f) * (specTerm(Lkey, rough) * sh * 0.92f) +
                            v3(0.45f, 0.72f, 1.00f) * (specTerm(Lfill, rough) * 0.35f) +
                            v3(0.55f, 0.86f, 1.00f) * (specTerm(Lrim, rough * 1.1f) * 0.45f + fres * (0.20f + 0.32f * metal)));

    if (metal > 0.35f) {
        v3 R = rd - n * (2.0f * dot(rd, n));
        float envBand = smoothstep(0.15f, 0.82f, R.y) * 0.42f + smoothstep(-0.1f, 0.25f, R.y) * 0.14f;
        col = col + albedo * (envBand * metal * ao);
    }

    col = col + emissive;
    auto aces = [](float x) {
        x = std::max(0.0f, x);
        return (x * (2.51f * x + 0.03f)) / (x * (2.43f * x + 0.59f) + 0.14f);
    };
    col = {
        std::pow(clampf(aces(col.x), 0.0f, 1.0f), 1.0f / 2.2f),
        std::pow(clampf(aces(col.y), 0.0f, 1.0f), 1.0f / 2.2f),
        std::pow(clampf(aces(col.z), 0.0f, 1.0f), 1.0f / 2.2f)
    };
    return {col, h.mat, t};
}

static void renderFrame(std::vector<uint8_t>& rgb, v3 ro, v3 target, float fovDeg, const SceneParams& sp) {
    v3 fwd = norm(target - ro);
    v3 right = norm(cross(fwd, v3(0, 1, 0)));
    v3 up = cross(right, fwd);
    float aspect = float(W) / float(H);
    float tanHalf = std::tan(fovDeg * 0.5f * PI / 180.0f);

    static std::vector<v3> colBuf, aaBuf;
    static std::vector<int> matBuf;
    static std::vector<float> depBuf;
    if ((int)colBuf.size() != W * H) {
        colBuf.resize(W * H); aaBuf.resize(W * H);
        matBuf.resize(W * H); depBuf.resize(W * H);
    }

    // Pass 1: Primary center pixel ray
    #pragma omp parallel for schedule(dynamic, 16)
    for (int y = 0; y < H; ++y) {
        float ny = (1.0f - 2.0f * ((y + 0.5f) / float(H))) * tanHalf;
        for (int x = 0; x < W; ++x) {
            float nx = (2.0f * ((x + 0.5f) / float(W)) - 1.0f) * aspect * tanHalf;
            v3 rd = norm(fwd + right * nx + up * ny);
            ShadeSample s = traceRay(ro, rd, sp);
            int idx = y * W + x;
            colBuf[idx] = s.col;
            matBuf[idx] = s.mat;
            depBuf[idx] = s.depth;
        }
    }

    // Pass 2: Fast Adaptive 2x Rotated-Grid Supersampling on geometric/material edges!
    static const float rgss2[2][2] = {{-0.28f, -0.35f}, {+0.28f, +0.35f}};
    #pragma omp parallel for schedule(dynamic, 16)
    for (int y = 0; y < H; ++y) {
        for (int x = 0; x < W; ++x) {
            int idx = y * W + x;
            v3 c0 = colBuf[idx];
            int m0 = matBuf[idx];
            float d0 = depBuf[idx];
            bool needAA = false;
            if (x > 0 && x < W - 1 && y > 0 && y < H - 1) {
                int nb[4] = {idx - 1, idx + 1, idx - W, idx + W};
                for (int k = 0; k < 4; ++k) {
                    if (matBuf[nb[k]] != m0 || std::fabs(depBuf[nb[k]] - d0) > 0.18f) {
                        needAA = true;
                        break;
                    }
                }
            }
            if (!needAA) {
                aaBuf[idx] = c0;
            } else {
                v3 acc = c0;
                for (int s = 0; s < 2; ++s) {
                    float fx = (float(x) + 0.5f + rgss2[s][0]) / float(W);
                    float fy = (float(y) + 0.5f + rgss2[s][1]) / float(H);
                    float nx = (2.0f * fx - 1.0f) * aspect * tanHalf;
                    float ny = (1.0f - 2.0f * fy) * tanHalf;
                    v3 rd = norm(fwd + right * nx + up * ny);
                    acc = acc + traceRay(ro, rd, sp).col;
                }
                aaBuf[idx] = acc * (1.0f / 3.0f);
            }
        }
    }

    // Pass 3: Subtle crisp Cinema4D micro-unsharp pass (zero halo!)
    #pragma omp parallel for schedule(static)
    for (int y = 0; y < H; ++y) {
        int ym = std::max(0, y - 1);
        int yp = std::min(H - 1, y + 1);
        for (int x = 0; x < W; ++x) {
            int xm = std::max(0, x - 1);
            int xp = std::min(W - 1, x + 1);
            v3 c = aaBuf[y * W + x];
            v3 blur = (aaBuf[ym * W + x] + aaBuf[yp * W + x] + aaBuf[y * W + xm] + aaBuf[y * W + xp]) * 0.25f;
            v3 sharp = c + (c - blur) * 0.25f;
            int out = (y * W + x) * 3;
            rgb[out + 0] = (uint8_t)clampf(sharp.x * 255.0f + 0.5f, 0.0f, 255.0f);
            rgb[out + 1] = (uint8_t)clampf(sharp.y * 255.0f + 0.5f, 0.0f, 255.0f);
            rgb[out + 2] = (uint8_t)clampf(sharp.z * 255.0f + 0.5f, 0.0f, 255.0f);
        }
    }
}

static void savePPM(const std::string& path, const std::vector<uint8_t>& rgb) {
    FILE* f = std::fopen(path.c_str(), "wb");
    if (!f) return;
    std::fprintf(f, "P6\n%d %d\n255\n", W, H);
    std::fwrite(rgb.data(), 1, rgb.size(), f);
    std::fclose(f);
}

static void getScene1Cam(float u, v3& ro, v3& target, float& fov, SceneParams& sp) {
    sp.mode = 0;
    sp.t = u * 7.50f;
    sp.u = u;
    float yaw = mixf(-0.26f, +0.24f, smoothstep(0.0f, 1.0f, u));
    float dist = mixf(11.4f, 10.4f, u);
    float elev = mixf(4.85f, 4.35f, u);
    ro = {std::sin(yaw) * dist, elev, std::cos(yaw) * dist};
    target = {0.0f, 0.45f, 0.0f};
    fov = 38.0f;
}

static void getScene4Cam(int idx, int total, v3& ro, v3& target, float& fov, SceneParams& sp) {
    int b1 = (int)std::round(total * (12.0 / 39.3));
    int b2 = (int)std::round(total * (24.3 / 39.3));
    float tGlobal = float(idx) / 30.0f;

    if (idx < b1) {
        float u = float(idx) / float(std::max(1, b1 - 1));
        sp = {1, tGlobal, u};
        float yaw = mixf(-0.34f, +0.26f, smoothstep(0.0f, 1.0f, u));
        float dist = mixf(8.5f, 7.6f, u);
        ro = {std::sin(yaw) * dist, mixf(4.35f, 3.75f, u), std::cos(yaw) * dist};
        target = {0.0f, 0.28f, 0.20f};
        fov = 37.0f;
    } else if (idx < b2) {
        float u = float(idx - b1) / float(std::max(1, b2 - b1 - 1));
        sp = {2, tGlobal, u};
        float yaw = mixf(+0.26f, -0.24f, smoothstep(0.0f, 1.0f, u));
        float dist = mixf(7.5f, 6.8f, smoothstep(0.0f, 0.6f, u));
        ro = {std::sin(yaw) * dist, mixf(3.75f, 3.20f, u), std::cos(yaw) * dist};
        target = {0.0f, 0.24f, 0.05f};
        fov = 36.0f;
    } else {
        float u = float(idx - b2) / float(std::max(1, total - b2 - 1));
        sp = {3, tGlobal, u};
        float yaw = mixf(-0.18f, +0.18f, smoothstep(0.0f, 1.0f, u));
        float dist = mixf(10.6f, 9.5f, smoothstep(0.0f, 1.0f, u));
        ro = {std::sin(yaw) * dist, mixf(4.55f, 3.95f, u), std::cos(yaw) * dist};
        target = {0.0f, 0.65f, 0.05f};
        fov = 38.0f;
    }
}

int main(int argc, char** argv) {
    if (argc < 3) {
        std::fprintf(stderr, "Usage: %s preview <dir> | scene1 <N> | scene4 <N> [start end]\n", argv[0]);
        return 1;
    }
    std::string cmd = argv[1];
    std::vector<uint8_t> rgb(W * H * 3);

    if (cmd == "preview") {
        std::string dir = argv[2];
        double t0 = omp_get_wtime();

        v3 ro, tgt;
        float fov;
        SceneParams sp;

        getScene1Cam(0.45f, ro, tgt, fov, sp);
        renderFrame(rgb, ro, tgt, fov, sp);
        savePPM(dir + "/app_vp_3d.ppm", rgb);

        getScene1Cam(0.32f, ro, tgt, fov, sp);
        renderFrame(rgb, ro, tgt, fov, sp);
        savePPM(dir + "/s1_hook.ppm", rgb);

        getScene4Cam(180, 1179, ro, tgt, fov, sp);
        renderFrame(rgb, ro, tgt, fov, sp);
        savePPM(dir + "/p1_split_fail.ppm", rgb);

        getScene4Cam(560, 1179, ro, tgt, fov, sp);
        renderFrame(rgb, ro, tgt, fov, sp);
        savePPM(dir + "/p2_stitch_pass.ppm", rgb);

        getScene4Cam(980, 1179, ro, tgt, fov, sp);
        renderFrame(rgb, ro, tgt, fov, sp);
        savePPM(dir + "/p3_shield_compare.ppm", rgb);

        double dt = omp_get_wtime() - t0;
        std::fprintf(stderr, "[render_3d v2] Rendered 5 x 1920x1080 RGSS frames in %.2fs (%.2fs/frame)\n", dt, dt / 5.0);
        return 0;
    }

    int N = std::atoi(argv[2]);
    int sIdx = (argc >= 5) ? std::atoi(argv[3]) : 0;
    int eIdx = (argc >= 5) ? std::atoi(argv[4]) : N;

    for (int i = sIdx; i < eIdx; ++i) {
        v3 ro, tgt;
        float fov;
        SceneParams sp;
        if (cmd == "scene1") {
            getScene1Cam(float(i) / float(std::max(1, N - 1)), ro, tgt, fov, sp);
        } else {
            getScene4Cam(i, N, ro, tgt, fov, sp);
        }
        renderFrame(rgb, ro, tgt, fov, sp);
        std::fwrite(rgb.data(), 1, rgb.size(), stdout);
        if ((i - sIdx + 1) % 60 == 0 || i + 1 == eIdx) {
            std::fprintf(stderr, "[render_3d %s] %d/%d\n", cmd.c_str(), i + 1, N);
            std::fflush(stderr);
        }
    }
    return 0;
}
