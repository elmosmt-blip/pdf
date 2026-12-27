// ============================================================================
// SMTInsider — HDI Microvia Reliability & Fine-Pitch BGA Fanout (ext-hdi-bga)
// Native 1920x1080 C++17 + OpenMP PBR Signed-Distance-Field 3D Renderer
//
// 100% Exact Watertight SDFs (safe lower-bound distance pruning ONLY — ZERO clipping!):
//   - Cutaway Fine-Pitch BGA Package Body (0.50 mm pitch) on mirror-polished SAC305 Solder Balls
//   - ENIG Gold NSMD Capture Pads + Multi-Tier Emerald HDI Build-Up Dielectrics + Rigid Core
//   - Conical Laser-Ablated Frustum Microvias (tapered top->bottom) + Target Landing Pads
//   - Buried Core Mechanically Drilled PTH Vias + Inner Escape Routing Traces
//   - Luminous IPC-WP-023 Thermo-Mechanical Z-CTE Reflow Strain Rings (Crimson -> Emerald!)
//   - Act 3 Side-by-Side Microsection: AR 1.15:1 Plating Void (CRITICAL) vs AR 0.75:1 Solid Cu (PASS)
// ============================================================================
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
#include <omp.h>

static constexpr int W = 1920;
static constexpr int H = 1080;
static constexpr float PI = 3.14159265359f;

struct V3 {
    float x, y, z;
    inline V3 operator+(const V3& o) const { return {x + o.x, y + o.y, z + o.z}; }
    inline V3 operator-(const V3& o) const { return {x - o.x, y - o.y, z - o.z}; }
    inline V3 operator*(float s) const { return {x * s, y * s, z * s}; }
    inline V3 operator*(const V3& o) const { return {x * o.x, y * o.y, z * o.z}; }
};
static inline V3 operator*(float s, const V3& v) { return {v.x * s, v.y * s, v.z * s}; }
static inline float dot(const V3& a, const V3& b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline V3 cross(const V3& a, const V3& b) {
    return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}
static inline float length(const V3& v) { return std::sqrt(dot(v, v)); }
static inline V3 norm(const V3& v) { float l = length(v); return l > 1e-8f ? v * (1.0f / l) : V3{0, 1, 0}; }
static inline float clampf(float x, float a, float b) { return x < a ? a : (x > b ? b : x); }
static inline float lerpf(float a, float b, float t) { return a + (b - a) * t; }
static inline V3 lerp3(const V3& a, const V3& b, float t) { return a + (b - a) * t; }
static inline float smoothstep(float a, float b, float x) {
    float t = clampf((x - a) / (b - a), 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

// Exact SDF Primitives (Lipschitz <= 1 everywhere!)
static inline float sdBox(const V3& p, const V3& b) {
    V3 q = {std::fabs(p.x) - b.x, std::fabs(p.y) - b.y, std::fabs(p.z) - b.z};
    V3 mx = {std::max(q.x, 0.0f), std::max(q.y, 0.0f), std::max(q.z, 0.0f)};
    return length(mx) + std::min(std::max(q.x, std::max(q.y, q.z)), 0.0f);
}

static inline float sdRoundBox(const V3& p, const V3& b, float r) {
    return sdBox(p, {b.x - r, b.y - r, b.z - r}) - r;
}

static inline float sdSphere(const V3& p, float r) {
    return length(p) - r;
}

static inline float sdCylinderY(const V3& p, float r, float hh) {
    float dx = std::sqrt(p.x * p.x + p.z * p.z) - r;
    float dy = std::fabs(p.y) - hh;
    float mx = std::max(dx, 0.0f), my = std::max(dy, 0.0f);
    return std::min(std::max(dx, dy), 0.0f) + std::sqrt(mx * mx + my * my);
}

// Exact capped conical frustum along Y (r1 at -hh bottom, r2 at +hh top)
static inline float sdCappedConeY(const V3& p, float hh, float r1, float r2) {
    float qx = std::sqrt(p.x * p.x + p.z * p.z);
    float qy = p.y;
    float k1x = r2, k1y = hh;
    float k2x = r2 - r1, k2y = 2.0f * hh;
    float cax = qx - std::min(qx, (qy < 0.0f) ? r1 : r2);
    float cay = std::fabs(qy) - hh;
    float t = clampf(((k1x - qx) * k2x + (k1y - qy) * k2y) / (k2x * k2x + k2y * k2y), 0.0f, 1.0f);
    float cbx = qx - k1x + k2x * t;
    float cby = qy - k1y + k2y * t;
    float s = (cbx < 0.0f && cay < 0.0f) ? -1.0f : 1.0f;
    return s * std::sqrt(std::min(cax * cax + cay * cay, cbx * cbx + cby * cby));
}

static inline float sdTorusXZ(const V3& p, float majorR, float minorR) {
    float qx = std::sqrt(p.x * p.x + p.z * p.z) - majorR;
    return std::sqrt(qx * qx + p.y * p.y) - minorR;
}

struct Hit {
    float d;
    int mat;
};

struct SceneParams {
    int mode;          // 0 = Hero 2-tier 2+N+2, 1 = Act 1/2 3-tier Stacked->Staggered, 2 = Act 3 AR 1.15 vs 0.75
    float stagFrac;    // 0.0 = Stacked, 1.0 = Fully Staggered with lateral copper bridges
    float stressPulse; // 0..1 sine wave
    float riskLevel;   // 1.0 = Crimson CRITICAL, 0.0 = Emerald PASS
    float tAnim;
};

static inline void consider(Hit& h, float d, int m) {
    if (d < h.d) { h.d = d; h.mat = m; }
}

// Safe lower-bound distance pruner: GUARANTEED never to overestimate distance!
static inline void evalViaColumn(
    const V3& p, float bx, float bz, int tiers, float topY, float layerH,
    float coreH, float stagOffset, float uTopR, float uBotR,
    int ringMat, float ringPulseScale, bool addLeftEscape, bool addRightEscape,
    Hit& h
) {
    float xHalf = std::fabs(stagOffset) + (addLeftEscape || addRightEscape ? 1.25f : 0.48f);
    float yCenter = 0.5f * (topY - coreH * 0.5f);
    float yHalf = 0.5f * (topY + coreH * 0.5f) + 0.16f;
    float dBound = sdBox({p.x - bx, p.y - yCenter, p.z - bz}, {xHalf, yHalf, 0.48f});
    if (dBound >= h.d) return; // 100% mathematically safe SDF lower-bound skip!

    float curX = bx;
    for (int t = 0; t < tiers; ++t) {
        float tTop = topY - t * layerH;
        float tBot = tTop - layerH;
        float tMid = 0.5f * (tTop + tBot);
        float nextX = curX + ((t % 2 == 0) ? 1.0f : -1.0f) * stagOffset;

        if (t > 0 && std::fabs(stagOffset) > 0.015f) {
            float cx = 0.5f * (curX + nextX);
            float halfL = 0.5f * std::fabs(nextX - curX) + uTopR * 0.55f;
            float dBr = sdRoundBox({p.x - cx, p.y - (tTop + 0.008f), p.z - bz}, {halfL, 0.030f, uTopR * 0.72f}, 0.008f);
            consider(h, dBr, 7);
            curX = nextX;
            float dCap = sdCylinderY({p.x - curX, p.y - (tTop + 0.006f), p.z - bz}, uTopR * 1.46f, 0.028f);
            consider(h, dCap, 7);
        }

        // Conical Laser-Ablated Frustum Microvia (solid Cu-filled)
        float dCone = sdCappedConeY({p.x - curX, p.y - tMid, p.z - bz}, layerH * 0.5f + 0.006f, uBotR, uTopR);
        consider(h, dCone, 7);

        // Target Landing Pad at bottom of tier
        float dLand = sdCylinderY({p.x - curX, p.y - tBot, p.z - bz}, uTopR * 1.46f, 0.028f);
        consider(h, dLand, 7);

        // Escape Trace fanning outward on bottom tier
        if (addLeftEscape && t == tiers - 1) {
            float dTr = sdRoundBox({p.x - (curX - 0.58f), p.y - (tBot + 0.008f), p.z - bz}, {0.58f, 0.026f, 0.068f}, 0.008f);
            consider(h, dTr, 7);
        }
        if (addRightEscape && t == tiers - 1) {
            float dTr = sdRoundBox({p.x - (curX + 0.58f), p.y - (tBot + 0.008f), p.z - bz}, {0.58f, 0.026f, 0.068f}, 0.008f);
            consider(h, dTr, 7);
        }

        // IPC-WP-023 Thermo-Mechanical Weak-Interface Stress Ring around target pad interface!
        float dRing = sdTorusXZ({p.x - curX, p.y - (tBot + 0.042f), p.z - bz},
                                uBotR * 1.72f * ringPulseScale, 0.030f);
        consider(h, dRing, ringMat);

        // Buried Core Mechanically Drilled PTH Via beneath final build-up tier
        if (t == tiers - 1) {
            float dCoreVia = sdCylinderY({p.x - curX, p.y, p.z - bz}, uTopR * 1.24f, coreH * 0.5f + 0.035f);
            consider(h, dCoreVia, 7);
            float dBotPad = sdCylinderY({p.x - curX, p.y + coreH * 0.5f + 0.015f, p.z - bz}, uTopR * 1.52f, 0.030f);
            consider(h, dBotPad, 7);
        }
    }
}

static Hit mapScene(const V3& p, const SceneParams& sp) {
    Hit h = {p.y + 1.55f, 0}; // Studio floor at y = -1.55

    // ========================================================================
    // MODE 2: ACT 3 — SIDE-BY-SIDE MACRO MICROSECTION
    //   LEFT:  AR = 1.15:1 (115um diel / 100um laser drill) -> PLATING VOID CRITICAL!
    //   RIGHT: AR = 0.75:1 (75um diel  / 100um laser drill) -> SOLID CU FILL PASS!
    // ========================================================================
    if (sp.mode == 2) {
        float dMaster = sdBox({p.x, p.y - 0.25f, p.z + 0.50f}, {3.35f, 1.90f, 1.60f});
        if (dMaster >= h.d) return h;

        // Base Rigid Core Slab (flat microsection front face at z = +0.02)
        float dCore = sdRoundBox({p.x, p.y + 0.72f, p.z + 0.76f}, {2.95f, 0.36f, 0.78f}, 0.02f);
        consider(h, dCore, 1);

        // LEFT DIELECTRIC BLOCK: THICK 115 um -> AR 1.15:1!
        float lx = -1.25f, lDielH = 1.18f, lTopY = -0.36f + lDielH;
        float dLDiel = sdRoundBox({p.x - lx, p.y - (-0.36f + 0.5f * lDielH), p.z + 0.76f}, {1.38f, 0.5f * lDielH, 0.78f}, 0.02f);
        float dLHole = sdCappedConeY({p.x - lx, p.y - (-0.36f + 0.5f * lDielH), p.z}, 0.5f * lDielH + 0.04f, 0.25f, 0.37f);
        consider(h, std::max(dLDiel, -dLHole), 2);

        // RIGHT DIELECTRIC BLOCK: OPTIMAL 75 um -> AR 0.75:1!
        float rx = +1.25f, rDielH = 0.78f, rTopY = -0.36f + rDielH;
        float dRDiel = sdRoundBox({p.x - rx, p.y - (-0.36f + 0.5f * rDielH), p.z + 0.76f}, {1.38f, 0.5f * rDielH, 0.78f}, 0.02f);
        float dRHole = sdCappedConeY({p.x - rx, p.y - (-0.36f + 0.5f * rDielH), p.z}, 0.5f * rDielH + 0.04f, 0.30f, 0.42f);
        consider(h, std::max(dRDiel, -dRHole), 3);

        // LEFT MICROVIA (AR 1.15:1) — Conical copper shell WITH RECESSED DARK PLATING VOID!
        float dLCone = sdCappedConeY({p.x - lx, p.y - (-0.36f + 0.5f * lDielH), p.z}, 0.5f * lDielH + 0.015f, 0.25f, 0.37f);
        dLCone = std::max(dLCone, p.z - 0.04f);
        float dVoid = sdSphere({(p.x - lx) * 1.12f, (p.y - (-0.06f)) * 0.78f, p.z - 0.02f}, 0.22f);
        consider(h, std::max(dLCone, -dVoid), 7);
        float dVoidBack = std::max(sdSphere({(p.x - lx) * 1.12f, (p.y - (-0.06f)) * 0.78f, p.z + 0.03f}, 0.21f), -(p.z + 0.09f));
        consider(h, std::max(dVoidBack, p.z - 0.00f), 11);

        // Left Top ENIG Pad, Bottom Target Pad, Solder Ball & Crimson Warning Ring!
        consider(h, std::max(sdCylinderY({p.x - lx, p.y - (lTopY + 0.03f), p.z}, 0.58f, 0.04f), p.z - 0.16f), 6);
        consider(h, std::max(sdCylinderY({p.x - lx, p.y - (-0.36f), p.z}, 0.52f, 0.045f), p.z - 0.10f), 7);
        consider(h, sdSphere({p.x - lx, p.y - (lTopY + 0.44f), p.z + 0.04f}, 0.42f), 5);
        float pulseL = 1.0f + 0.12f * sp.stressPulse;
        consider(h, sdTorusXZ({p.x - lx, p.y - (-0.23f), p.z - 0.06f}, 0.46f * pulseL, 0.046f), 8);

        // RIGHT MICROVIA (AR 0.75:1) — 100% SOLID VOID-FREE ELECTROLYTIC COPPER FILL!
        float dRCone = sdCappedConeY({p.x - rx, p.y - (-0.36f + 0.5f * rDielH), p.z}, 0.5f * rDielH + 0.015f, 0.30f, 0.42f);
        consider(h, std::max(dRCone, p.z - 0.04f), 7);

        // Right Top ENIG Pad (wide 60um annular ring!), Bottom Target Pad, Solder Ball & Emerald Qualified Ring!
        consider(h, std::max(sdCylinderY({p.x - rx, p.y - (rTopY + 0.03f), p.z}, 0.64f, 0.04f), p.z - 0.16f), 6);
        consider(h, std::max(sdCylinderY({p.x - rx, p.y - (-0.36f), p.z}, 0.58f, 0.045f), p.z - 0.10f), 7);
        consider(h, sdSphere({p.x - rx, p.y - (rTopY + 0.44f), p.z + 0.04f}, 0.42f), 5);
        float pulseR = 1.0f + 0.05f * sp.stressPulse;
        consider(h, sdTorusXZ({p.x - rx, p.y - (-0.23f), p.z - 0.06f}, 0.52f * pulseR, 0.042f), 9);

        // Center divider hairline
        consider(h, sdBox({p.x, p.y + 0.72f, p.z + 0.76f}, {0.025f, 0.37f, 0.79f}), 4);
        return h;
    }

    // ========================================================================
    // MODE 0 (Hero 2-Tier 2+N+2) & MODE 1 (3-Tier Stacked <-> Staggered Lab)
    // ========================================================================
    const int tiers = (sp.mode == 0) ? 2 : 3;
    const float pitch = 1.12f;
    const float ballR = 0.29f;
    const float padR = 0.33f;
    const float uTopR = 0.135f;
    const float uBotR = 0.096f;
    const float layerH = (sp.mode == 0) ? 0.39f : 0.33f;
    const float coreH = 0.64f;
    const float topY = coreH * 0.5f + tiers * layerH;

    // 100% mathematically safe SDF lower-bound master guard!
    float dMaster = sdBox({p.x, p.y - (topY * 0.5f + 0.35f), p.z + 0.55f}, {3.45f, topY * 0.5f + 1.35f, 1.75f});
    if (dMaster >= h.d) return h;

    // 1. Central Rigid FR-4 Core Slab (cutaway flat front face right behind the front microvia row!)
    const float boardW = 2.86f;
    const float frontCutZ = 0.26f;
    const float rearZ = -1.68f;
    const float midZ = 0.5f * (frontCutZ + rearZ);
    const float halfD = 0.5f * (frontCutZ - rearZ);

    consider(h, sdRoundBox({p.x, p.y, p.z - midZ}, {boardW, coreH * 0.5f, halfD}, 0.022f), 1);

    // 2. Multi-Tier Emerald HDI Build-Up Dielectric Slabs (crisp alternating emerald/jade layers!)
    for (int t = 0; t < tiers; ++t) {
        float yMid = coreH * 0.5f + (t + 0.5f) * layerH;
        consider(h, sdRoundBox({p.x, p.y - yMid, p.z - midZ}, {boardW, layerH * 0.5f - 0.008f, halfD}, 0.014f),
                 (t % 2 == 0) ? 2 : 3);
    }

    // 3. Elevated Cutaway BGA IC Mold Package seated cleanly on top of the Solder Balls!
    const float pkgBotY = topY + ballR * 1.84f;
    const float pkgH = 0.38f;
    const float pkgFrontZ = 0.42f;
    const float pkgRearZ = -1.52f;
    const float pkgMidZ = 0.5f * (pkgFrontZ + pkgRearZ);
    const float pkgHalfD = 0.5f * (pkgFrontZ - pkgRearZ);
    consider(h, sdRoundBox({p.x, p.y - (pkgBotY + pkgH * 0.5f), p.z - pkgMidZ}, {2.32f, pkgH * 0.5f, pkgHalfD}, 0.045f), 4);
    // Subtle top metallic IC heatspreader bevel plate
    consider(h, sdRoundBox({p.x, p.y - (pkgBotY + pkgH + 0.018f), p.z - pkgMidZ}, {2.02f, 0.022f, pkgHalfD - 0.16f}, 0.010f), 13);
    // Pin-1 white laser alignment dot
    consider(h, sdCylinderY({p.x + 1.82f, p.y - (pkgBotY + pkgH + 0.042f), p.z - 0.10f}, 0.10f, 0.010f), 12);

    // 4. Solder Ball Grid (4 cols x 2 rows) + ENIG Gold Capture Pads + Front Cutaway Laser Microvia Stacks!
    const float startX = -1.5f * pitch;
    const float zRows[2] = {-0.78f, 0.38f};
    const float stagOff = sp.stagFrac * 0.36f;

    int ringMat = (sp.riskLevel > 0.65f) ? 8 : ((sp.riskLevel > 0.25f) ? 10 : 9);
    float ringScale = 1.0f + (sp.riskLevel > 0.5f ? 0.16f : 0.05f) * sp.stressPulse;

    // Safe lower-bound for the entire ball & pad layer
    float dBallLayer = sdBox({p.x, p.y - (topY + ballR), p.z + 0.20f}, {2.55f, ballR + 0.14f, 1.08f});
    if (dBallLayer < h.d) {
        for (int ix = 0; ix < 4; ++ix) {
            float bx = startX + ix * pitch;
            for (int rz = 0; rz < 2; ++rz) {
                float bz = zRows[rz];
                consider(h, sdSphere({p.x - bx, p.y - (topY + ballR * 0.94f), p.z - bz}, ballR), 5);
                consider(h, sdCylinderY({p.x - bx, p.y - (topY + 0.020f), p.z - bz}, padR, 0.026f), 6);
            }
        }
    }

    // Front inspection cutaway row: multi-tier laser microvia stacks + core PTH vias + escape traces!
    for (int ix = 0; ix < 4; ++ix) {
        float bx = startX + ix * pitch;
        evalViaColumn(
            p, bx, zRows[1], tiers, topY, layerH, coreH, stagOff, uTopR, uBotR,
            ringMat, ringScale, (ix == 0), (ix == 3), h
        );
    }

    return h;
}

static V3 calcNormal(const V3& p, const SceneParams& sp) {
    const float e = 0.0014f;
    float d1 = mapScene({p.x + e, p.y - e, p.z - e}, sp).d;
    float d2 = mapScene({p.x - e, p.y - e, p.z + e}, sp).d;
    float d3 = mapScene({p.x - e, p.y + e, p.z - e}, sp).d;
    float d4 = mapScene({p.x + e, p.y + e, p.z + e}, sp).d;
    return norm({d1 - d2 - d3 + d4, -d1 - d2 + d3 + d4, -d1 + d2 - d3 + d4});
}

static float softShadow(const V3& ro, const V3& rd, float mint, float maxt, const SceneParams& sp) {
    float res = 1.0f;
    float t = mint;
    for (int i = 0; i < 24; ++i) {
        float h = mapScene(ro + rd * t, sp).d;
        if (h < 0.001f) return 0.14f;
        res = std::min(res, 11.0f * h / t);
        t += clampf(h, 0.025f, 0.32f);
        if (t > maxt) break;
    }
    return clampf(res, 0.14f, 1.0f);
}

static float calcAO(const V3& p, const V3& n, const SceneParams& sp) {
    float occ = 0.0f, sca = 1.0f;
    for (int i = 1; i <= 4; ++i) {
        float h = 0.042f * i;
        float d = mapScene(p + n * h, sp).d;
        occ += (h - d) * sca;
        sca *= 0.68f;
    }
    return clampf(1.0f - 2.4f * occ, 0.22f, 1.0f);
}

static V3 envColor(const V3& rd) {
    float u = clampf(rd.y * 0.5f + 0.5f, 0.0f, 1.0f);
    V3 bot = {0.015f, 0.028f, 0.056f};
    V3 mid = {0.026f, 0.048f, 0.095f};
    V3 top = {0.052f, 0.095f, 0.175f};
    V3 c = u < 0.5f ? lerp3(bot, mid, u * 2.0f) : lerp3(mid, top, (u - 0.5f) * 2.0f);
    float softbox = std::pow(clampf(dot(rd, norm({0.35f, 0.85f, 0.42f})), 0.0f, 1.0f), 20.0f);
    float rimbox  = std::pow(clampf(dot(rd, norm({-0.68f, 0.42f, -0.58f})), 0.0f, 1.0f), 16.0f);
    c = c + V3{0.58f, 0.68f, 0.86f} * softbox * 0.78f + V3{0.14f, 0.58f, 0.76f} * rimbox * 0.36f;
    return c;
}

static V3 shade(const V3& ro, const V3& rd, float t, int mat, const SceneParams& sp) {
    V3 p = ro + rd * t;
    V3 n = calcNormal(p, sp);
    V3 v = rd * -1.0f;

    // Floor studio CAD grid
    if (mat == 0) {
        float gx = std::fabs(std::fmod(std::fabs(p.x) + 0.40f, 0.80f) - 0.40f);
        float gz = std::fabs(std::fmod(std::fabs(p.z) + 0.40f, 0.80f) - 0.40f);
        float line = smoothstep(0.020f, 0.004f, std::min(gx, gz));
        float distFade = std::exp(-0.025f * (p.x * p.x + p.z * p.z));
        float sh = softShadow(p + n * 0.01f, norm({0.55f, 0.88f, 0.48f}), 0.05f, 7.0f, sp);
        V3 base = {0.016f, 0.029f, 0.056f};
        V3 gridCol = {0.08f, 0.36f, 0.52f};
        return lerp3(base, gridCol, line * 0.72f * distFade) * (0.38f + 0.62f * sh);
    }

    // Vibrant saturated emissive rings (Crimson Critical / Emerald Qualified / Amber)
    if (mat == 8 || mat == 9 || mat == 10) {
        float fres = std::pow(1.0f - clampf(dot(n, v), 0.0f, 1.0f), 1.6f);
        float ndl = 0.45f + 0.55f * clampf(dot(n, norm({0.45f, 0.85f, 0.55f})), 0.0f, 1.0f);
        float glow = (1.10f + 0.45f * sp.stressPulse + 0.50f * fres) * ndl;
        if (mat == 8)  return V3{1.55f, 0.05f, 0.14f} * glow; // Deep luminous ruby-crimson!
        if (mat == 9)  return V3{0.03f, 1.25f, 0.72f} * glow; // Vibrant emerald-cyan PASS!
        return V3{1.45f, 0.65f, 0.04f} * glow;                // Rich glowing amber!
    }

    V3 albedo = {0.5f, 0.5f, 0.5f};
    float metal = 0.05f;
    float rough = 0.45f;

    switch (mat) {
        case 1: // Central Rigid FR-4 Core
            albedo = {0.045f, 0.195f, 0.140f};
            metal = 0.04f; rough = 0.48f;
            break;
        case 2: // Build-Up Dielectric Odd Tier
            albedo = {0.068f, 0.345f, 0.245f};
            metal = 0.04f; rough = 0.34f;
            break;
        case 3: // Build-Up Dielectric Even Tier
            albedo = {0.105f, 0.445f, 0.320f};
            metal = 0.04f; rough = 0.34f;
            break;
        case 4: // BGA IC Mold Package (sleek charcoal epoxy)
            albedo = {0.075f, 0.105f, 0.165f};
            metal = 0.18f; rough = 0.40f;
            break;
        case 5: // SAC305 Solder Ball (mirror silver-tin!)
            albedo = {0.82f, 0.87f, 0.94f};
            metal = 0.94f; rough = 0.15f;
            break;
        case 6: // ENIG Gold Capture Pad
            albedo = {0.96f, 0.76f, 0.26f};
            metal = 0.90f; rough = 0.22f;
            break;
        case 7: // Solid Electrolytic Copper (rich warm copper!)
            albedo = {0.96f, 0.44f, 0.20f};
            metal = 0.92f; rough = 0.20f;
            break;
        case 11: // Recessed Plating Void Cavity inside AR 1.15:1 Microvia
            albedo = {0.015f, 0.018f, 0.030f};
            metal = 0.02f; rough = 0.92f;
            break;
        case 12: // Pin-1 White Laser Dot
            albedo = {0.90f, 0.95f, 0.99f};
            metal = 0.05f; rough = 0.30f;
            break;
        case 13: // BGA Top Nickel-Plated Heatspreader Plate
            albedo = {0.22f, 0.28f, 0.36f};
            metal = 0.65f; rough = 0.32f;
            break;
    }

    V3 l1 = norm({0.55f, 0.88f, 0.52f});
    V3 l2 = norm({-0.68f, 0.50f, 0.55f});
    V3 l3 = norm({0.10f, 0.30f, -0.95f});

    float ndl1 = clampf(dot(n, l1), 0.0f, 1.0f);
    float ndl2 = clampf(dot(n, l2), 0.0f, 1.0f);
    float ndl3 = clampf(dot(n, l3), 0.0f, 1.0f);

    float sh = softShadow(p + n * 0.008f, l1, 0.028f, 6.5f, sp);
    float ao = calcAO(p, n, sp);

    V3 h1 = norm(l1 + v);
    V3 h2 = norm(l2 + v);
    float specPow = lerpf(96.0f, 12.0f, rough);
    float spec1 = std::pow(clampf(dot(n, h1), 0.0f, 1.0f), specPow) * (0.35f + 0.65f * metal);
    float spec2 = std::pow(clampf(dot(n, h2), 0.0f, 1.0f), specPow * 0.7f) * 0.48f;

    V3 reflDir = n * (2.0f * dot(n, v)) - v;
    V3 envR = envColor(reflDir);
    float fres = std::pow(1.0f - clampf(dot(n, v), 0.0f, 1.0f), 4.0f);

    V3 diffCol = albedo * (1.0f - 0.60f * metal);
    V3 specCol = lerp3({0.95f, 0.97f, 1.0f}, albedo, metal);

    V3 col = diffCol * (V3{0.20f, 0.25f, 0.34f} * ao +
                        V3{1.18f, 1.14f, 1.06f} * ndl1 * sh +
                        V3{0.38f, 0.56f, 0.72f} * ndl2 * 0.68f +
                        V3{0.22f, 0.42f, 0.56f} * ndl3 * 0.45f);
    col = col + specCol * (spec1 * sh * 1.25f + spec2 * 0.58f);
    col = col + envR * specCol * (0.12f + 0.62f * metal + 0.38f * fres) * ao;

    // Local crimson/emerald glow spill onto adjacent copper & dielectric
    if (sp.mode != 2 && std::fabs(p.z - 0.38f) < 0.48f && p.y < 1.25f && p.y > -0.45f) {
        V3 glowCol = (sp.riskLevel > 0.5f) ? V3{1.05f, 0.08f, 0.14f} : V3{0.04f, 0.85f, 0.58f};
        col = col + glowCol * (0.045f + 0.055f * sp.stressPulse) * std::exp(-3.2f * std::fabs(p.z - 0.38f));
    }

    return col;
}

static void renderFrame(std::vector<unsigned char>& rgb, const V3& camPos, const V3& lookAt, float fovDeg, const SceneParams& sp) {
    V3 fw = norm(lookAt - camPos);
    V3 rt = norm(cross(fw, {0.0f, 1.0f, 0.0f}));
    V3 up = cross(rt, fw);
    float tanHalf = std::tan(fovDeg * 0.5f * PI / 180.0f);
    float aspect = float(W) / float(H);

    #pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < H; ++y) {
        float ny = (1.0f - 2.0f * (y + 0.5f) / float(H)) * tanHalf;
        for (int x = 0; x < W; ++x) {
            float nx = (2.0f * (x + 0.5f) / float(W) - 1.0f) * aspect * tanHalf;
            V3 rd = norm(fw + rt * nx + up * ny);

            float t = 0.0f;
            int hitMat = -1;
            for (int i = 0; i < 110; ++i) {
                Hit h = mapScene(camPos + rd * t, sp);
                if (h.d < 0.0010f) { hitMat = h.mat; break; }
                t += h.d * 0.86f;
                if (t > 24.0f) break;
            }

            V3 col = (hitMat >= 0) ? shade(camPos, rd, t, hitMat, sp) : envColor(rd);

            // Clean ACES-inspired filmic curve preserving deep saturated highlights
            col.x = (col.x * (2.51f * col.x + 0.03f)) / (col.x * (2.43f * col.x + 0.59f) + 0.14f);
            col.y = (col.y * (2.51f * col.y + 0.03f)) / (col.y * (2.43f * col.y + 0.59f) + 0.14f);
            col.z = (col.z * (2.51f * col.z + 0.03f)) / (col.z * (2.43f * col.z + 0.59f) + 0.14f);
            col.x = std::pow(clampf(col.x, 0.0f, 1.0f), 1.0f / 2.2f);
            col.y = std::pow(clampf(col.y, 0.0f, 1.0f), 1.0f / 2.2f);
            col.z = std::pow(clampf(col.z, 0.0f, 1.0f), 1.0f / 2.2f);

            float vx = (x / float(W) - 0.5f) * 2.0f;
            float vy = (y / float(H) - 0.5f) * 2.0f;
            float vig = 1.0f - 0.16f * (vx * vx + vy * vy);
            col = col * vig;

            size_t idx = (size_t(y) * W + x) * 3;
            rgb[idx + 0] = (unsigned char)clampf(col.x * 255.0f, 0.0f, 255.0f);
            rgb[idx + 1] = (unsigned char)clampf(col.y * 255.0f, 0.0f, 255.0f);
            rgb[idx + 2] = (unsigned char)clampf(col.z * 255.0f, 0.0f, 255.0f);
        }
    }
}

static void savePPM(const std::string& path, const std::vector<unsigned char>& rgb) {
    FILE* f = std::fopen(path.c_str(), "wb");
    if (!f) { std::perror("fopen"); std::exit(1); }
    std::fprintf(f, "P6\n%d %d\n255\n", W, H);
    std::fwrite(rgb.data(), 1, rgb.size(), f);
    std::fclose(f);
}

static void getScene1Frame(float u, V3& cam, V3& look, float& fov, SceneParams& sp) {
    sp.mode = 0;
    sp.stagFrac = 0.0f;
    sp.stressPulse = 0.5f + 0.5f * std::sin(u * 4.2f);
    sp.riskLevel = 0.0f;
    sp.tAnim = u;
    float ang = lerpf(-0.34f, 0.28f, smoothstep(0.0f, 8.5f, u));
    float rad = lerpf(6.65f, 6.15f, smoothstep(0.0f, 8.5f, u));
    cam = {std::sin(ang) * rad, lerpf(2.45f, 1.95f, smoothstep(0.0f, 8.5f, u)), std::cos(ang) * rad + 0.15f};
    look = {0.0f, 0.68f, -0.10f};
    fov = 35.0f;
}

static void getScene4Frame(float u, V3& cam, V3& look, float& fov, SceneParams& sp) {
    sp.tAnim = u;
    if (u < 9.0f) {
        sp.mode = 1;
        sp.stagFrac = 0.0f;
        sp.riskLevel = 1.0f;
        sp.stressPulse = 0.5f + 0.5f * std::sin(u * 6.5f);
        float ang = lerpf(-0.28f, 0.22f, smoothstep(0.0f, 9.0f, u));
        float rad = lerpf(6.95f, 6.30f, smoothstep(0.0f, 9.0f, u));
        cam = {std::sin(ang) * rad, lerpf(2.25f, 1.75f, smoothstep(0.0f, 9.0f, u)), std::cos(ang) * rad + 0.15f};
        look = {0.0f, 0.78f, -0.05f};
        fov = 35.0f;
    } else if (u < 19.0f) {
        float lu = u - 9.0f;
        sp.mode = 1;
        float k = smoothstep(0.65f, 2.85f, lu);
        sp.stagFrac = k;
        sp.riskLevel = 1.0f - k;
        sp.stressPulse = 0.5f + 0.5f * std::sin(u * (k < 0.8f ? 6.0f : 3.5f));
        float ang = lerpf(0.24f, -0.26f, smoothstep(0.0f, 10.0f, lu));
        float rad = lerpf(6.65f, 6.40f, smoothstep(0.0f, 10.0f, lu));
        cam = {std::sin(ang) * rad, lerpf(1.85f, 2.18f, smoothstep(0.0f, 10.0f, lu)), std::cos(ang) * rad + 0.15f};
        look = {0.0f, 0.78f, -0.05f};
        fov = 35.0f;
    } else {
        float lu = u - 19.0f;
        sp.mode = 2;
        sp.stagFrac = 0.0f;
        sp.riskLevel = 1.0f;
        sp.stressPulse = 0.5f + 0.5f * std::sin(u * 5.8f);
        float ang = lerpf(-0.14f, 0.14f, smoothstep(0.0f, 9.0f, lu));
        float rad = lerpf(5.70f, 5.15f, smoothstep(0.0f, 9.0f, lu));
        cam = {std::sin(ang) * rad, lerpf(1.08f, 0.86f, smoothstep(0.0f, 9.0f, lu)), std::cos(ang) * rad};
        look = {0.0f, 0.22f, -0.25f};
        fov = 35.0f;
    }
}

int main(int argc, char** argv) {
    if (argc < 3) {
        std::fprintf(stderr, "Usage: %s preview <dir> | scene1 <frames> [s e] | scene4 <frames> [s e]\n", argv[0]);
        return 1;
    }
    std::string cmd = argv[1];
    std::vector<unsigned char> rgb(size_t(W) * H * 3);

    if (cmd == "preview") {
        std::string dir = argv[2];
        V3 cam, look; float fov; SceneParams sp;

        getScene1Frame(3.2f, cam, look, fov, sp);
        renderFrame(rgb, cam, look, fov, sp);
        savePPM(dir + "/app_vp_3d.ppm", rgb);
        std::fprintf(stderr, "[preview] app_vp_3d.ppm\n");

        getScene4Frame(4.5f, cam, look, fov, sp);
        renderFrame(rgb, cam, look, fov, sp);
        savePPM(dir + "/p1_stacked_crit.ppm", rgb);
        std::fprintf(stderr, "[preview] p1_stacked_crit.ppm\n");

        getScene4Frame(15.0f, cam, look, fov, sp);
        renderFrame(rgb, cam, look, fov, sp);
        savePPM(dir + "/p2_staggered_pass.ppm", rgb);
        std::fprintf(stderr, "[preview] p2_staggered_pass.ppm\n");

        getScene4Frame(23.5f, cam, look, fov, sp);
        renderFrame(rgb, cam, look, fov, sp);
        savePPM(dir + "/p3_ar_void_vs_ok.ppm", rgb);
        std::fprintf(stderr, "[preview] p3_ar_void_vs_ok.ppm\n");
        return 0;
    }

    int total = std::atoi(argv[2]);
    int s = (argc >= 5) ? std::atoi(argv[3]) : 0;
    int e = (argc >= 5) ? std::atoi(argv[4]) : total;
    for (int f = s; f < e; ++f) {
        float u = f / 30.0f;
        V3 cam, look; float fov; SceneParams sp;
        if (cmd == "scene1") getScene1Frame(u, cam, look, fov, sp);
        else getScene4Frame(u, cam, look, fov, sp);
        renderFrame(rgb, cam, look, fov, sp);
        std::fwrite(rgb.data(), 1, rgb.size(), stdout);
        if ((f - s + 1) % 30 == 0 || f + 1 == e) {
            std::fprintf(stderr, "[render_3d:%s] %d/%d (global %d/%d)\n", cmd.c_str(), f - s + 1, e - s, f + 1, total);
        }
    }
    return 0;
}
