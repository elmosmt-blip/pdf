// ============================================================================
// SMTInsider — IEC 60664-1 / 62368-1 High-Voltage Creepage, Clearance & Air Slots
// Native 1920x1080 C++17 + OpenMP PBR SDF Raymarcher (4x Adaptive AA)
//
// Renders 3 physical High-Voltage PCB isolation states:
//   - Board 0: Bare 5.0 mm PCB Gap (FAIL: 5.0 mm < 8.0 mm Reinforced Creepage,
//              pulsing crimson surface-tracking sparks & corona bridge!)
//   - Board 1: CNC-Milled Through-Board Air Slot (1.5 x 14.0 mm, true CSG hole
//              carved right through FR-4 & solder mask so studio floor shines
//              through! Cyan Clearance air-arc straight across + golden Creepage
//              ribbon detouring around BOTH ends -> 10.23 mm PASS!)
//   - Board 2: Raised 3.0 mm GPO-3 Insulating Barrier Rib (warm translucent
//              ivory-amber vertical isolation wall forcing BOTH cyan Clearance
//              and golden Creepage UP & OVER the wall -> High-Altitude PASS!)
//
// CLI:
//   render_3d preview <out_dir>
//   render_3d scene1 <total_frames> [start_f end_f]
//   render_3d scene4 <total_frames> [start_f end_f]
// ============================================================================
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
#include <omp.h>

static constexpr int W = 1920;
static constexpr int H = 1080;
static constexpr float PI = 3.14159265359f;

struct Vec3 {
    float x, y, z;
    Vec3() : x(0), y(0), z(0) {}
    Vec3(float a, float b, float c) : x(a), y(b), z(c) {}
    Vec3 operator+(const Vec3& o) const { return {x + o.x, y + o.y, z + o.z}; }
    Vec3 operator-(const Vec3& o) const { return {x - o.x, y - o.y, z - o.z}; }
    Vec3 operator-() const { return {-x, -y, -z}; }
    Vec3 operator*(float s) const { return {x * s, y * s, z * s}; }
    Vec3 operator*(const Vec3& o) const { return {x * o.x, y * o.y, z * o.z}; }
    Vec3 operator/(float s) const { return {x / s, y / s, z / s}; }
};

static inline float dot(const Vec3& a, const Vec3& b) { return a.x*b.x + a.y*b.y + a.z*b.z; }
static inline Vec3 cross(const Vec3& a, const Vec3& b) {
    return {a.y*b.z - a.z*b.y, a.z*b.x - a.x*b.z, a.x*b.y - a.y*b.x};
}
static inline float length(const Vec3& v) { return std::sqrt(dot(v, v)); }
static inline Vec3 normalize(const Vec3& v) { float l = length(v); return l > 1e-6f ? v / l : Vec3(0, 1, 0); }
static inline float clampf(float x, float a, float b) { return x < a ? a : (x > b ? b : x); }
static inline float lerpf(float a, float b, float t) { return a + (b - a) * t; }
static inline Vec3 lerpv(const Vec3& a, const Vec3& b, float t) { return a + (b - a) * t; }
static inline float smoothstep(float e0, float e1, float x) {
    float t = clampf((x - e0) / (e1 - e0), 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

static inline float sdBox(const Vec3& p, const Vec3& b) {
    Vec3 q = {std::fabs(p.x) - b.x, std::fabs(p.y) - b.y, std::fabs(p.z) - b.z};
    Vec3 m = {std::max(q.x, 0.0f), std::max(q.y, 0.0f), std::max(q.z, 0.0f)};
    return length(m) + std::min(std::max(q.x, std::max(q.y, q.z)), 0.0f);
}

static inline float sdRoundBox(const Vec3& p, const Vec3& b, float r) {
    return sdBox(p, {b.x - r, b.y - r, b.z - r}) - r;
}

static inline float sdCylinderY(const Vec3& p, float r, float h) {
    float d = std::sqrt(p.x * p.x + p.z * p.z) - r;
    float dy = std::fabs(p.y) - h;
    float ox = std::max(d, 0.0f), oy = std::max(dy, 0.0f);
    return std::sqrt(ox * ox + oy * oy) + std::min(std::max(d, dy), 0.0f);
}

static inline float sdCapsule(const Vec3& p, const Vec3& a, const Vec3& b, float r) {
    Vec3 pa = p - a, ba = b - a;
    float h = clampf(dot(pa, ba) / std::max(1e-6f, dot(ba, ba)), 0.0f, 1.0f);
    return length(pa - ba * h) - r;
}

// Materials
enum MatID : int {
    MAT_NONE = 0,
    MAT_FLOOR = 1,
    MAT_FR4 = 2,
    MAT_MASK = 3,
    MAT_COPPER = 4,
    MAT_ENIG = 5,
    MAT_SLOT_RIM = 6,
    MAT_RIB = 7,
    MAT_CLR_ARC = 8,    // Emissive electric-cyan Clearance air path
    MAT_CRP_PASS = 9,   // Emissive amber-gold Creepage path (PASS)
    MAT_CRP_FAIL = 10,  // Emissive crimson-orange tracking / spark (FAIL)
    MAT_VIA_RING = 11,
};

struct Hit {
    float d;
    int mat;
};

struct SceneParams {
    int boardMode;     // 0 = Bare PCB FAIL, 1 = Milled Air Slot PASS, 2 = Raised GPO-3 Rib PASS
    float slotOpen;    // 0..1 animated CNC slot opening
    float ribRise;     // 0..1 animated GPO-3 barrier wall rising
    float timeSec;
    Vec3 camPos;
    Vec3 camTarget;
    float fovDeg;
};

// Shared PCB physical dimensions (world units ~ 1 unit = 4.2 mm)
static constexpr float BX = 2.45f;   // half-length X (total ~20.6 mm)
static constexpr float BY = 0.21f;   // half-thickness Y (~1.6 mm PCB)
static constexpr float BZ = 1.95f;   // half-width Z (~16.4 mm)
static constexpr float MASK_H = 0.022f;
static constexpr float TOP_Y = BY + MASK_H;
static constexpr float GAP_HALF = 0.60f;   // 5.0 mm air gap between inner copper edges
static constexpr float PAD_W = 0.62f;      // busbar half-width X -> center at +/- 1.22
static constexpr float PAD_CX = GAP_HALF + PAD_W;
static constexpr float PAD_L = 0.86f;      // busbar half-length Z (~7.2 mm)
static constexpr float PAD_H = 0.052f;     // copper+ENIG busbar height
static constexpr float SLOT_W = 0.19f;     // half-width of 1.5 mm slot
static constexpr float SLOT_L = 1.58f;     // half-length of 14.0 mm slot (extends well past pads!)
static constexpr float RIB_H = 0.82f;      // 3.0 mm tall GPO-3 barrier rib

// Distance to polyline segment list for smooth 3D Clearance / Creepage ribbons
static inline float sdPolyline(const Vec3& p, const Vec3* pts, int n, float r) {
    float d = 1e9f;
    for (int i = 0; i < n - 1; ++i) {
        d = std::min(d, sdCapsule(p, pts[i], pts[i + 1], r));
    }
    return d;
}

static Hit mapScene(const Vec3& p, const SceneParams& sp) {
    Hit res = {1e9f, MAT_NONE};
    auto upd = [&](float d, int m) {
        if (d < res.d) { res.d = d; res.mat = m; }
    };

    // Studio grid floor beneath PCB
    upd(p.y + 0.62f, MAT_FLOOR);

    // Quick AABB bounding check around PCB assembly
    Vec3 qbb = {std::fabs(p.x) - 2.95f, std::fabs(p.y - 0.45f) - 1.55f, std::fabs(p.z) - 2.35f};
    float dbb = std::max(qbb.x, std::max(qbb.y, qbb.z));
    if (dbb > 0.35f) {
        upd(dbb, MAT_NONE);
        return res;
    }

    // 1. Solid FR-4 Substrate & Glossy Emerald Solder Mask (with real CSG Air Slot cutout!)
    float d_fr4 = sdRoundBox(p, {BX, BY, BZ}, 0.03f);
    float d_mask = sdRoundBox({p.x, p.y - (BY + MASK_H * 0.5f), p.z}, {BX - 0.01f, MASK_H * 0.5f, BZ - 0.01f}, 0.008f);

    if (sp.boardMode == 1 && sp.slotOpen > 0.02f) {
        float sw = SLOT_W * sp.slotOpen;
        float sl = SLOT_L * sp.slotOpen;
        // True through-board rounded rectangular milled slot!
        float d_slot = sdRoundBox({p.x, p.y, p.z}, {sw, BY + 0.12f, sl}, std::min(sw * 0.85f, 0.12f));
        // Subtract milled slot from FR-4 and Solder Mask
        float d_fr4_cut = std::max(d_fr4, -d_slot);
        float d_mask_cut = std::max(d_mask, -d_slot);
        upd(d_fr4_cut, MAT_FR4);
        upd(d_mask_cut, MAT_MASK);

        // Bright fiberglass routed inner rim around the cut wall
        float d_rim = std::max(std::fabs(d_slot) - 0.014f, std::fabs(p.y) - (BY + MASK_H));
        upd(d_rim, MAT_SLOT_RIM);
    } else {
        upd(d_fr4, MAT_FR4);
        upd(d_mask, MAT_MASK);
    }

    // 2. Left (+HV Primary) & Right (SELV / GND) Solid Copper + ENIG Busbar Pads
    if (std::fabs(p.x) > 0.42f && p.y > -BY - 0.1f && p.y < TOP_Y + 0.25f) {
        for (int side = -1; side <= 1; side += 2) {
            float sx = side * PAD_CX;
            float d_cu = sdRoundBox({p.x - sx, p.y - (TOP_Y + PAD_H * 0.42f), p.z}, {PAD_W, PAD_H * 0.42f, PAD_L}, 0.018f);
            float d_au = sdRoundBox({p.x - sx, p.y - (TOP_Y + PAD_H * 0.88f), p.z}, {PAD_W - 0.02f, PAD_H * 0.16f, PAD_L - 0.02f}, 0.008f);
            float d_hole1 = sdCylinderY({p.x - (sx + side * 0.22f), p.y, p.z - 0.48f}, 0.115f, BY + 0.16f);
            float d_hole2 = sdCylinderY({p.x - (sx + side * 0.22f), p.y, p.z + 0.48f}, 0.115f, BY + 0.16f);
            float d_holes = std::min(d_hole1, d_hole2);

            upd(std::max(d_cu, -d_holes), MAT_COPPER);
            upd(std::max(d_au, -d_holes), MAT_ENIG);

            for (float hz : {-0.48f, 0.48f}) {
                float dr = sdCylinderY({p.x - (sx + side * 0.22f), p.y - (TOP_Y + PAD_H + 0.012f), p.z - hz}, 0.175f, 0.016f);
                float dh = sdCylinderY({p.x - (sx + side * 0.22f), p.y - (TOP_Y + PAD_H + 0.012f), p.z - hz}, 0.105f, 0.04f);
                upd(std::max(dr, -dh), MAT_VIA_RING);
            }
        }
    }

    // 3. Optional Raised GPO-3 High-CTI Insulating Barrier Rib (Board 2)
    if (sp.boardMode == 2 && sp.ribRise > 0.01f) {
        float rh = RIB_H * sp.ribRise;
        float d_rib = sdRoundBox({p.x, p.y - (TOP_Y + rh * 0.5f), p.z}, {0.115f, rh * 0.5f, SLOT_L + 0.08f}, 0.025f);
        upd(d_rib, MAT_RIB);
    }

    // 4. Live 3D Electric Clearance Air Path & Surface Creepage Path! (Fast local AABB guard!)
    if (std::fabs(p.x) < 0.85f && p.y > TOP_Y - 0.12f && p.y < TOP_Y + 1.25f) {
        float yPadTop = TOP_Y + PAD_H + 0.015f;
        float ySurf = TOP_Y + 0.032f;

        if (sp.boardMode == 0) {
            Vec3 clrPts[9];
            for (int i = 0; i < 9; ++i) {
                float u = i / 8.0f;
                float x = lerpf(-GAP_HALF, GAP_HALF, u);
                float arch = 0.24f * std::sin(u * PI);
                clrPts[i] = {x, yPadTop + 0.04f + arch, -0.34f};
            }
            upd(sdPolyline(p, clrPts, 9, 0.026f), MAT_CLR_ARC);

            Vec3 fail1[11], fail2[11];
            for (int i = 0; i < 11; ++i) {
                float u = i / 10.0f;
                float x = lerpf(-GAP_HALF, GAP_HALF, u);
                float j1 = 0.085f * std::sin(u * 18.0f + sp.timeSec * 8.5f) * std::sin(u * PI);
                float j2 = 0.075f * std::cos(u * 22.0f - sp.timeSec * 10.0f) * std::sin(u * PI);
                fail1[i] = {x, ySurf + 0.012f, 0.12f + j1};
                fail2[i] = {x, ySurf + 0.012f, 0.44f + j2};
            }
            upd(sdPolyline(p, fail1, 11, 0.030f), MAT_CRP_FAIL);
            upd(sdPolyline(p, fail2, 11, 0.022f), MAT_CRP_FAIL);

        } else if (sp.boardMode == 1) {
            Vec3 clrPts[11];
            for (int i = 0; i < 11; ++i) {
                float u = i / 10.0f;
                float x = lerpf(-GAP_HALF, GAP_HALF, u);
                float flutter = 0.014f * std::sin(u * 16.0f - sp.timeSec * 9.0f) * std::sin(u * PI);
                float arch = 0.30f * std::sin(u * PI) + flutter;
                clrPts[i] = {x, yPadTop + 0.03f + arch, 0.0f};
            }
            upd(sdPolyline(p, clrPts, 11, 0.030f), MAT_CLR_ARC);

            // Smooth rounded 11-point CAD spline detouring gracefully around both ends of the milled air slot!
            float detZ = lerpf(0.28f, SLOT_L + 0.18f, sp.slotOpen);
            float radX = SLOT_W + 0.15f;
            Vec3 crpF[11] = {
                {-GAP_HALF, ySurf, 0.48f},
                {-GAP_HALF + 0.06f, ySurf, lerpf(0.48f, detZ - 0.36f, sp.slotOpen)},
                {-radX - 0.08f, ySurf, detZ - 0.14f * sp.slotOpen},
                {-radX * 0.88f, ySurf, detZ - 0.03f * sp.slotOpen},
                {-radX * 0.45f, ySurf, detZ + 0.05f * sp.slotOpen},
                {0.0f, ySurf, detZ + 0.07f * sp.slotOpen},
                {radX * 0.45f, ySurf, detZ + 0.05f * sp.slotOpen},
                {radX * 0.88f, ySurf, detZ - 0.03f * sp.slotOpen},
                {radX + 0.08f, ySurf, detZ - 0.14f * sp.slotOpen},
                {GAP_HALF - 0.06f, ySurf, lerpf(0.48f, detZ - 0.36f, sp.slotOpen)},
                {GAP_HALF, ySurf, 0.48f},
            };
            int crpMat = (sp.slotOpen > 0.35f) ? MAT_CRP_PASS : MAT_CRP_FAIL;
            if (p.z > -0.1f) upd(sdPolyline(p, crpF, 11, 0.030f), crpMat);
            if (sp.slotOpen > 0.50f && p.z < 0.1f) {
                Vec3 crpB[11];
                for (int i = 0; i < 11; ++i) crpB[i] = {crpF[i].x, crpF[i].y, -crpF[i].z};
                upd(sdPolyline(p, crpB, 11, 0.022f), MAT_CRP_PASS);
            }

        } else {
            float rh = RIB_H * sp.ribRise;
            float topWallY = TOP_Y + rh + 0.07f;
            Vec3 clrOver[5] = {
                {-GAP_HALF, yPadTop + 0.02f, -0.24f},
                {-0.17f, topWallY + 0.05f, -0.24f},
                {0.0f, topWallY + 0.07f, -0.24f},
                {0.17f, topWallY + 0.05f, -0.24f},
                {GAP_HALF, yPadTop + 0.02f, -0.24f},
            };
            upd(sdPolyline(p, clrOver, 5, 0.030f), MAT_CLR_ARC);

            Vec3 crpOver[7] = {
                {-GAP_HALF, ySurf, 0.28f},
                {-0.155f, ySurf, 0.28f},
                {-0.155f, topWallY, 0.28f},
                {0.0f, topWallY + 0.01f, 0.28f},
                {0.155f, topWallY, 0.28f},
                {0.155f, ySurf, 0.28f},
                {GAP_HALF, ySurf, 0.28f},
            };
            upd(sdPolyline(p, crpOver, 7, 0.032f), MAT_CRP_PASS);
        }
    }

    return res;
}

static Vec3 calcNormal(const Vec3& p, const SceneParams& sp) {
    const float e = 0.0014f;
    float d0 = mapScene({p.x + e, p.y - e, p.z - e}, sp).d;
    float d1 = mapScene({p.x - e, p.y - e, p.z + e}, sp).d;
    float d2 = mapScene({p.x - e, p.y + e, p.z - e}, sp).d;
    float d3 = mapScene({p.x + e, p.y + e, p.z + e}, sp).d;
    return normalize({d0 - d1 - d2 + d3, -d0 - d1 + d2 + d3, -d0 + d1 - d2 + d3});
}

static float softShadow(const Vec3& ro, const Vec3& rd, float mint, float maxt, float k, const SceneParams& sp) {
    float res = 1.0f;
    float t = mint;
    for (int i = 0; i < 24 && t < maxt; ++i) {
        Hit h = mapScene(ro + rd * t, sp);
        if (h.mat == MAT_CLR_ARC || h.mat == MAT_CRP_PASS || h.mat == MAT_CRP_FAIL) {
            t += 0.05f;
            continue;
        }
        if (h.d < 0.001f) return 0.16f;
        res = std::min(res, k * h.d / t);
        t += clampf(h.d, 0.02f, 0.28f);
    }
    return clampf(res, 0.16f, 1.0f);
}

static float calcAO(const Vec3& p, const Vec3& n, const SceneParams& sp) {
    float occ = 0.0f, sc = 1.0f;
    for (int i = 1; i <= 4; ++i) {
        float h = 0.025f + 0.062f * i;
        float d = mapScene(p + n * h, sp).d;
        occ += (h - d) * sc;
        sc *= 0.65f;
    }
    return clampf(1.0f - 2.3f * occ, 0.18f, 1.0f);
}

static Vec3 envColor(const Vec3& rd) {
    float y = clampf(rd.y * 0.5f + 0.5f, 0.0f, 1.0f);
    Vec3 bg = lerpv({0.014f, 0.024f, 0.042f}, {0.026f, 0.048f, 0.078f}, y);
    float s1 = std::pow(std::max(0.0f, dot(rd, normalize({-0.55f, 0.72f, 0.42f}))), 18.0f);
    float s2 = std::pow(std::max(0.0f, dot(rd, normalize({0.70f, 0.50f, -0.50f}))), 14.0f);
    return bg + Vec3(0.95f, 0.96f, 1.0f) * s1 * 1.15f + Vec3(0.28f, 0.72f, 0.96f) * s2 * 0.55f;
}

static Vec3 shadePixel(const Vec3& ro, const Vec3& rd, const SceneParams& sp) {
    float t = 0.0f;
    int hitMat = MAT_NONE;
    for (int i = 0; i < 115 && t < 18.0f; ++i) {
        Hit h = mapScene(ro + rd * t, sp);
        if (h.d < 0.0012f) { hitMat = h.mat; break; }
        t += std::max(h.d * 0.88f, 0.003f);
    }

    if (hitMat == MAT_NONE) return envColor(rd);

    Vec3 p = ro + rd * t;
    Vec3 n = calcNormal(p, sp);
    Vec3 v = -rd;

    if (hitMat == MAT_FLOOR) {
        float gx = std::fabs(std::fmod(std::fabs(p.x) + 0.25f, 0.50f) - 0.25f);
        float gz = std::fabs(std::fmod(std::fabs(p.z) + 0.25f, 0.50f) - 0.25f);
        float line = 1.0f - smoothstep(0.007f, 0.018f, std::min(gx, gz));
        float rad = std::exp(-0.075f * (p.x * p.x + p.z * p.z));
        Vec3 col = Vec3(0.022f, 0.038f, 0.062f) + Vec3(0.055f, 0.145f, 0.215f) * line * rad;
        float sh = softShadow(p + n * 0.012f, normalize({-0.55f, 0.82f, 0.45f}), 0.04f, 6.0f, 8.0f, sp);
        // Subtle glow projected onto the studio floor RIGHT UNDER the open Milled Air Slot!
        if (sp.boardMode == 1 && sp.slotOpen > 0.2f) {
            float under = std::exp(-3.5f * p.x * p.x) * smoothstep(SLOT_L + 0.3f, 0.0f, std::fabs(p.z));
            col = col + Vec3(0.04f, 0.22f, 0.30f) * under * sp.slotOpen;
        }
        return lerpv(envColor(rd), col * (0.45f + 0.55f * sh), std::exp(-0.038f * t * t));
    }

    // Emissive HV Clearance Arc & Creepage Ribbons (with animated traveling wave pulses!)
    if (hitMat == MAT_CLR_ARC) {
        float pulse = 0.78f + 0.28f * std::sin(p.x * 11.0f - sp.timeSec * 12.0f);
        float rim = 0.55f + 0.45f * std::pow(clampf(dot(n, v), 0.0f, 1.0f), 0.7f);
        return Vec3(0.18f, 0.92f, 1.15f) * pulse * rim * 1.45f;
    }
    if (hitMat == MAT_CRP_PASS) {
        float pulse = 0.80f + 0.26f * std::sin((p.x + p.z) * 8.0f - sp.timeSec * 9.0f);
        float rim = 0.55f + 0.45f * std::pow(clampf(dot(n, v), 0.0f, 1.0f), 0.7f);
        return Vec3(1.15f, 0.82f, 0.18f) * pulse * rim * 1.32f;
    }
    if (hitMat == MAT_CRP_FAIL) {
        float pulse = 0.75f + 0.42f * std::sin(p.x * 15.0f - sp.timeSec * 16.0f);
        return Vec3(1.35f, 0.24f, 0.10f) * pulse * 1.38f;
    }

    // PBR Surface Material Properties
    Vec3 albedo(0.5f, 0.5f, 0.5f);
    float rough = 0.45f, metal = 0.05f;

    if (hitMat == MAT_FR4) {
        float wv = 0.5f + 0.5f * std::sin(p.x * 42.0f) * std::sin(p.z * 42.0f);
        albedo = lerpv({0.25f, 0.36f, 0.18f}, {0.36f, 0.48f, 0.24f}, wv);
        rough = 0.65f; metal = 0.02f;
    } else if (hitMat == MAT_MASK) {
        albedo = {0.038f, 0.245f, 0.145f};
        rough = 0.26f; metal = 0.06f;
    } else if (hitMat == MAT_SLOT_RIM) {
        albedo = {0.58f, 0.68f, 0.38f};
        rough = 0.58f; metal = 0.03f;
    } else if (hitMat == MAT_COPPER) {
        albedo = Vec3(0.90f, 0.44f, 0.19f);
        rough = 0.20f; metal = 0.93f;
    } else if (hitMat == MAT_ENIG || hitMat == MAT_VIA_RING) {
        albedo = Vec3(0.96f, 0.75f, 0.30f);
        rough = 0.17f; metal = 0.95f;
    } else if (hitMat == MAT_RIB) {
        // Warm ivory-amber GPO-3 / high-CTI insulating barrier wall
        albedo = {0.90f, 0.80f, 0.56f};
        rough = 0.28f; metal = 0.04f;
    }

    // Studio 3-point lighting + physically tinted conductor reflection
    Vec3 lKey = normalize({-0.55f, 0.84f, 0.46f});
    Vec3 lRim = normalize({0.75f, 0.48f, -0.58f});
    Vec3 hKey = normalize(lKey + v);
    Vec3 hRim = normalize(lRim + v);

    float ndl1 = std::max(0.0f, dot(n, lKey));
    float ndl2 = std::max(0.0f, dot(n, lRim));
    float ndv = std::max(0.001f, dot(n, v));

    float sh = softShadow(p + n * 0.008f, lKey, 0.02f, 6.0f, 10.0f, sp);
    float ao = calcAO(p, n, sp);

    float specPow = lerpf(85.0f, 14.0f, rough);
    float spec1 = std::pow(std::max(0.0f, dot(n, hKey)), specPow) * (1.25f - rough);
    float spec2 = std::pow(std::max(0.0f, dot(n, hRim)), specPow * 0.6f) * (0.75f - rough * 0.5f);

    Vec3 f0 = lerpv({0.04f, 0.04f, 0.04f}, albedo, metal);
    float fres = std::pow(1.0f - ndv, 4.0f);
    Vec3 F = lerpv(f0, {1.0f, 1.0f, 1.0f}, fres);

    Vec3 reflDir = n * (2.0f * dot(n, v)) - v;
    Vec3 envRefl = envColor(reflDir) * lerpv({1.0f, 1.0f, 1.0f}, albedo, metal * 0.82f);

    Vec3 diff = albedo * (1.0f - metal * 0.82f);
    Vec3 col = diff * (Vec3(0.14f, 0.17f, 0.22f) * ao +
                       Vec3(1.12f, 1.08f, 1.02f) * ndl1 * sh +
                       Vec3(0.32f, 0.52f, 0.72f) * ndl2 * 0.45f)
             + F * (Vec3(1.15f, 1.12f, 1.06f) * spec1 * sh +
                    Vec3(0.45f, 0.78f, 1.00f) * spec2 * 0.55f +
                    envRefl * (0.35f + 0.55f * (1.0f - rough)));

    // Subtle colored light spill from HV arcs onto nearby solder mask & copper!
    if (std::fabs(p.x) < 1.1f && p.y > 0.0f) {
        float prox = std::exp(-2.8f * p.x * p.x);
        if (sp.boardMode == 0) col = col + Vec3(0.32f, 0.05f, 0.02f) * prox * 0.45f;
        else col = col + Vec3(0.03f, 0.18f, 0.24f) * prox * 0.35f;
    }

    return col;
}

static inline uint8_t toByte(float v) {
    v = std::max(0.0f, v);
    v = (v * (2.51f * v + 0.03f)) / (v * (2.43f * v + 0.59f) + 0.14f);  // ACES filmic
    v = std::pow(clampf(v, 0.0f, 1.0f), 1.0f / 2.2f);
    return (uint8_t)clampf(v * 255.0f + 0.5f, 0.0f, 255.0f);
}

static void renderFrame(const SceneParams& sp, std::vector<uint8_t>& rgb) {
    Vec3 fwd = normalize(sp.camTarget - sp.camPos);
    Vec3 right = normalize(cross(fwd, {0, 1, 0}));
    Vec3 up = cross(right, fwd);
    float tanHalf = std::tan(sp.fovDeg * 0.5f * PI / 180.0f);
    float asp = (float)W / (float)H;

    std::vector<Vec3> buf(W * H);

    #pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < H; ++y) {
        float ndcy = 1.0f - 2.0f * (y + 0.5f) / H;
        for (int x = 0; x < W; ++x) {
            float ndcx = 2.0f * (x + 0.5f) / W - 1.0f;
            Vec3 rd = normalize(fwd + right * (ndcx * asp * tanHalf) + up * (ndcy * tanHalf));
            buf[y * W + x] = shadePixel(sp.camPos, rd, sp);
        }
    }

    // 4x Adaptive Edge AA where luminance contrast > threshold
    static const float ox[4] = {-0.25f, 0.25f, -0.25f, 0.25f};
    static const float oy[4] = {-0.25f, -0.25f, 0.25f, 0.25f};

    #pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < H; ++y) {
        for (int x = 0; x < W; ++x) {
            Vec3 c = buf[y * W + x];
            if (x > 0 && x < W - 1 && y > 0 && y < H - 1) {
                float e = length(c - buf[y * W + (x - 1)]) + length(c - buf[y * W + (x + 1)]) +
                          length(c - buf[(y - 1) * W + x]) + length(c - buf[(y + 1) * W + x]);
                if (e > 0.22f) {
                    Vec3 acc(0, 0, 0);
                    for (int k = 0; k < 4; ++k) {
                        float ndcx = 2.0f * (x + 0.5f + ox[k]) / W - 1.0f;
                        float ndcy = 1.0f - 2.0f * (y + 0.5f + oy[k]) / H;
                        Vec3 rd = normalize(fwd + right * (ndcx * asp * tanHalf) + up * (ndcy * tanHalf));
                        acc = acc + shadePixel(sp.camPos, rd, sp);
                    }
                    c = acc * 0.25f;
                }
            }
            size_t idx = ((size_t)y * W + x) * 3;
            rgb[idx + 0] = toByte(c.x);
            rgb[idx + 1] = toByte(c.y);
            rgb[idx + 2] = toByte(c.z);
        }
    }
}

static void savePPM(const std::string& path, const std::vector<uint8_t>& rgb) {
    FILE* f = std::fopen(path.c_str(), "wb");
    if (!f) { std::perror("fopen"); std::exit(1); }
    std::fprintf(f, "P6\n%d %d\n255\n", W, H);
    std::fwrite(rgb.data(), 1, rgb.size(), f);
    std::fclose(f);
}

// Scene 1: 8.5s (255 frames) Dramatic Studio Macro Orbit of Milled Air Slot + HV Clearance/Creepage
static SceneParams evalScene1(int f, int total) {
    float u = (float)f / (float)std::max(1, total - 1);
    float t = u * 8.5f;
    SceneParams sp{};
    sp.boardMode = 1;
    sp.slotOpen = 1.0f;
    sp.ribRise = 0.0f;
    sp.timeSec = t;
    float ang = lerpf(-0.52f, 0.44f, smoothstep(0.0f, 1.0f, u));
    float rad = lerpf(5.85f, 5.45f, u);
    float elev = lerpf(2.85f, 3.15f, std::sin(u * PI));
    sp.camPos = {rad * std::sin(ang), elev, rad * std::cos(ang)};
    sp.camTarget = {0.0f, 0.14f, 0.08f};
    sp.fovDeg = 38.0f;
    return sp;
}

// Scene 4: 28.5s (855 frames) Full-Screen 3D High-Voltage Isolation Lab!
//   0.0 ..  9.0s: Act 1 — Bare 5.0 mm PCB Gap (FAIL: crimson tracking & corona across FR-4!)
//   9.0 .. 19.0s: Act 2 — Live CNC-Milled 1.5x14 mm Air Slot carving open -> 10.23 mm Detour PASS!
//  19.0 .. 28.5s: Act 3 — Raised 3.0 mm GPO-3 Insulating Barrier Rib rising -> Both Paths Over Wall!
static SceneParams evalScene4(int f, int total) {
    float t = ((float)f / (float)std::max(1, total)) * 28.5f;
    SceneParams sp{};
    sp.timeSec = t;
    sp.fovDeg = 38.0f;

    if (t < 9.0f) {
        float u = t / 9.0f;
        sp.boardMode = 0;
        sp.slotOpen = 0.0f;
        sp.ribRise = 0.0f;
        float ang = lerpf(-0.46f, 0.42f, u);
        float rad = lerpf(5.80f, 5.35f, std::sin(u * PI));
        sp.camPos = {rad * std::sin(ang), 2.95f, rad * std::cos(ang)};
        sp.camTarget = {0.0f, 0.12f, 0.06f};
    } else if (t < 19.0f) {
        float u = (t - 9.0f) / 10.0f;
        sp.boardMode = 1;
        // CNC Air Slot carves cleanly open from 0.8s .. 2.6s into Act 2!
        sp.slotOpen = smoothstep(0.08f, 0.28f, u);
        sp.ribRise = 0.0f;
        float ang = lerpf(-0.32f, 0.48f, u);
        float rad = lerpf(5.75f, 5.55f, u);
        float elev = lerpf(3.25f, 2.80f, u);
        sp.camPos = {rad * std::sin(ang), elev, rad * std::cos(ang)};
        sp.camTarget = {0.0f, 0.10f, 0.18f};
    } else {
        float u = (t - 19.0f) / 9.5f;
        sp.boardMode = 2;
        sp.slotOpen = 0.0f;
        // GPO-3 Insulating Barrier Rib rises smoothly from 0.6s .. 2.2s into Act 3!
        sp.ribRise = smoothstep(0.06f, 0.24f, u);
        float ang = lerpf(-0.44f, 0.38f, u);
        float rad = 6.10f;
        float elev = lerpf(2.75f, 3.10f, std::sin(u * PI));
        sp.camPos = {rad * std::sin(ang), elev, rad * std::cos(ang)};
        sp.camTarget = {0.0f, 0.38f, 0.05f};
    }
    return sp;
}

int main(int argc, char** argv) {
    if (argc < 3) {
        std::fprintf(stderr, "Usage: render_3d <preview|scene1|scene4> <dir|total_frames> [start end]\n");
        return 1;
    }
    std::string mode = argv[1];
    std::vector<uint8_t> rgb((size_t)W * H * 3);

    if (mode == "preview") {
        std::string dir = argv[2];
        // 1. Embedded App Viewport Hero Still (ISO Milled Air Slot PASS)
        SceneParams p0{};
        p0.boardMode = 1; p0.slotOpen = 1.0f; p0.ribRise = 0.0f; p0.timeSec = 2.0f;
        p0.camPos = {-2.55f, 3.35f, 4.95f}; p0.camTarget = {0.0f, 0.12f, 0.12f}; p0.fovDeg = 38.0f;
        renderFrame(p0, rgb); savePPM(dir + "/app_vp_3d.ppm", rgb);

        // 2. Act 1: Bare PCB 5.0 mm FAIL (crimson tracking across gap)
        renderFrame(evalScene4(120, 855), rgb); savePPM(dir + "/p1_bare_fail.ppm", rgb);

        // 3. Act 2: CNC-Milled Air Slot PASS (10.23 mm detour!)
        renderFrame(evalScene4(450, 855), rgb); savePPM(dir + "/p2_slot_pass.ppm", rgb);

        // 4. Act 3: Raised 3.0 mm GPO-3 Barrier Rib PASS (both paths up & over!)
        renderFrame(evalScene4(720, 855), rgb); savePPM(dir + "/p3_rib_pass.ppm", rgb);
        return 0;
    }

    int total = std::atoi(argv[2]);
    int fStart = (argc >= 5) ? std::atoi(argv[3]) : 0;
    int fEnd = (argc >= 5) ? std::atoi(argv[4]) : total;

    for (int f = fStart; f < fEnd; ++f) {
        SceneParams sp = (mode == "scene1") ? evalScene1(f, total) : evalScene4(f, total);
        renderFrame(sp, rgb);
        std::fwrite(rgb.data(), 1, rgb.size(), stdout);
        if ((f + 1) % 60 == 0 || f + 1 == fEnd) {
            std::fprintf(stderr, "[crp_render_3d:%s] %d/%d frames (%.1f%%)\n",
                         mode.c_str(), f + 1, total, 100.0 * (f + 1) / total);
            std::fflush(stderr);
        }
    }
    return 0;
}
