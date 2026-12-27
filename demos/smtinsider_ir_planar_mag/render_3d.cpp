// ============================================================================
// SMTInsider Flagship 3D PBR SDF Renderer — IR Drop & Planar Magnetics (EXT-11)
// Native 1920x1080 @ 30fps, Adaptive 4x RGSS, ACES Filmic, OpenMP Multi-Core.
//
// Scenes:
//   app    : Single-frame 1920x1080 PPM for the 6K UI embedded 3D viewport
//   scene1 : 216f (7.20s) Dramatic Swiss-Cheese BGA Power Plane IR Drop Hook
//   scene4 : 1320f (44.00s) 3-Act Full-Screen Power & Magnetics 3D Lab:
//              Act 1 (0..439)    : Severe 0.72mm Swiss-Cheese -> 2oz Upgraded PASS
//              Act 2 (440..879)  : Cutaway Planar E-Core PPPP-SSSS -> PSPS-PSPS
//              Act 3 (880..1319) : Side-by-Side 1.5 MHz GaN Core Shoot-Out
//   prev   : Fast 7-frame visual verification suite at native 1920x1080
// ============================================================================
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
#include <omp.h>

static constexpr float PI = 3.14159265359f;

struct Vec3 {
    float x, y, z;
    inline Vec3() : x(0), y(0), z(0) {}
    inline Vec3(float a, float b, float c) : x(a), y(b), z(c) {}
    inline Vec3 operator+(const Vec3& o) const { return {x + o.x, y + o.y, z + o.z}; }
    inline Vec3 operator-(const Vec3& o) const { return {x - o.x, y - o.y, z - o.z}; }
    inline Vec3 operator*(float s) const { return {x * s, y * s, z * s}; }
    inline Vec3 operator*(const Vec3& o) const { return {x * o.x, y * o.y, z * o.z}; }
    inline Vec3 operator-() const { return {-x, -y, -z}; }
};

inline float dot(const Vec3& a, const Vec3& b) { return a.x*b.x + a.y*b.y + a.z*b.z; }
inline Vec3 cross(const Vec3& a, const Vec3& b) {
    return {a.y*b.z - a.z*b.y, a.z*b.x - a.x*b.z, a.x*b.y - a.y*b.x};
}
inline float length(const Vec3& a) { return std::sqrt(dot(a, a)); }
inline Vec3 normalize(const Vec3& a) {
    float l = length(a);
    return (l > 1e-8f) ? a * (1.0f / l) : Vec3(0, 1, 0);
}
inline float clampf(float v, float lo, float hi) { return std::max(lo, std::min(hi, v)); }
inline float lerpf(float a, float b, float t) { return a + (b - a) * t; }
inline Vec3 lerp3(const Vec3& a, const Vec3& b, float t) {
    return {lerpf(a.x, b.x, t), lerpf(a.y, b.y, t), lerpf(a.z, b.z, t)};
}
inline float smoothstep(float e0, float e1, float x) {
    float t = clampf((x - e0) / (e1 - e0), 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

// ============================================================================
// Analytical SDF Primitives (Strictly Lipschitz-Exact!)
// ============================================================================
inline float sdBox(const Vec3& p, const Vec3& b) {
    Vec3 q(std::fabs(p.x) - b.x, std::fabs(p.y) - b.y, std::fabs(p.z) - b.z);
    Vec3 m(std::max(q.x, 0.0f), std::max(q.y, 0.0f), std::max(q.z, 0.0f));
    return length(m) + std::min(std::max(q.x, std::max(q.y, q.z)), 0.0f);
}

inline float sdRoundBox(const Vec3& p, const Vec3& b, float r) {
    return sdBox(p, {b.x - r, b.y - r, b.z - r}) - r;
}

inline float sdCylinderY(const Vec3& p, float r, float h) {
    float dx = std::sqrt(p.x*p.x + p.z*p.z) - r;
    float dy = std::fabs(p.y) - h;
    float out = std::sqrt(std::max(dx, 0.0f)*std::max(dx, 0.0f) + std::max(dy, 0.0f)*std::max(dy, 0.0f));
    return std::min(std::max(dx, dy), 0.0f) + out;
}

inline float sdTorusY(const Vec3& p, float R, float r) {
    float qx = std::sqrt(p.x*p.x + p.z*p.z) - R;
    return std::sqrt(qx*qx + p.y*p.y) - r;
}

inline float sdTorusZ(const Vec3& p, float R, float r) {
    float qx = std::sqrt(p.x*p.x + p.y*p.y) - R;
    return std::sqrt(qx*qx + p.z*p.z) - r;
}

inline float sdCapsuleX(const Vec3& p, float halfL, float r) {
    float qx = p.x - clampf(p.x, -halfL, halfL);
    return std::sqrt(qx*qx + p.y*p.y + p.z*p.z) - r;
}

inline float sdSphere(const Vec3& p, float r) {
    return length(p) - r;
}

// Material IDs
enum MatId {
    MAT_FLOOR       = 0,
    MAT_FR4         = 1,
    MAT_CU_HEAT     = 2,   // Perforated copper plane with live PowerDC V(x,y) + web hotspot
    MAT_VRM_BAR     = 3,   // Green VRM source busbar
    MAT_LOAD_BAR    = 4,   // Crimson/Amber SoC load busbar
    MAT_VIA_HOT     = 5,   // Crowded entry power via (blazing crimson -> cool emerald)
    MAT_VIA_MID     = 6,   // Mid-column power via (amber -> cyan)
    MAT_VIA_COOL    = 7,   // Far power via (cyan -> emerald)
    MAT_VIA_SIG     = 8,   // Non-power signal via (dark gunmetal)
    MAT_BGA_BALL    = 9,   // Metallic silver BGA solder ball
    MAT_STREAM      = 10,  // Golden DC current streamline pulse
    MAT_FERRITE     = 11,  // Dark MnZn planar ferrite E-core
    MAT_WIND_PRIM   = 12,  // Primary spiral copper winding (warm amber-gold)
    MAT_WIND_SEC    = 13,  // Secondary spiral copper winding (electric cyan)
    MAT_FLUX_HOT    = 14,  // High-MMF leakage H-field loop (crimson)
    MAT_FLUX_COOL   = 15,  // Low-MMF interleaved leakage H-field loop (emerald)
    MAT_DIVIDER     = 16,  // Vertical shoot-out divider
    MAT_PCB_CARRIER = 17,  // Dark green planar PCB carrier slab
};

struct Hit {
    float d;
    int mat;
    float aux; // extra shader data (e.g. local x or severity)
};

inline void mergeHit(Hit& h, float d, int mat, float aux = 0.0f) {
    if (d < h.d) { h.d = d; h.mat = mat; h.aux = aux; }
}

struct SceneParams {
    int mode;          // 0 = Swiss-Cheese PDN, 1 = Cutaway Planar E-Core, 2 = Dual E-Core Shoot-Out
    float time;        // animation phase (seconds)
    float severity;    // Mode 0: 0.0 (upgraded 2oz PASS) .. 1.0 (severe 0.72mm FAIL); Mode 1: 1.0 (PPPP-SSSS) .. 0.0 (PSPS-PSPS)
    float holeRad;     // Mode 0: anti-pad hole radius in world units
    float cuThick;     // Mode 0: half-thickness of each copper plane
    float interleave;  // Mode 1: 0.0 = Separated (PPPP-SSSS), 1.0 = Fully Interleaved (PSPS-PSPS)
};

// ============================================================================
// Mode 0: 3D Perforated "Swiss-Cheese" BGA Power Plane (O(1) Periodic Holes!)
// ============================================================================
inline void mapSwissCheese(const Vec3& p, const SceneParams& sp, Hit& h) {
    constexpr float PITCH = 1.24f;
    constexpr float HW = 3.55f;   // plane half-width/depth (7.10 x 7.10)
    constexpr float Y0 = 0.42f;   // lower copper plane center Y
    constexpr float Y1 = 1.18f;   // upper copper plane center Y

    // Broad bounding box around the entire BGA PDN assembly
    float envD = sdBox(p - Vec3(0.0f, 1.05f, 0.0f), Vec3(HW + 0.85f, 1.35f, HW + 0.65f));
    if (envD > h.d + 0.15f) return;

    // Exact nearest BGA grid cell center in [-2, +2] x [-2, +2]
    int gx = (int)clampf(std::round(p.x / PITCH), -2.0f, 2.0f);
    int gz = (int)clampf(std::round(p.z / PITCH), -2.0f, 2.0f);
    float cx = gx * PITCH;
    float cz = gz * PITCH;
    Vec3 qCell(p.x - cx, p.y, p.z - cz);
    float rHole = std::sqrt(qCell.x * qCell.x + qCell.z * qCell.z) - sp.holeRad;

    // 1. Two Stacked Perforated Copper Power Planes (exact CSG box minus circular anti-pads!)
    float dBox0 = sdRoundBox(p - Vec3(0.0f, Y0, 0.0f), Vec3(HW, sp.cuThick, HW), 0.025f);
    float dBox1 = sdRoundBox(p - Vec3(0.0f, Y1, 0.0f), Vec3(HW, sp.cuThick, HW), 0.025f);
    float dPlanes = std::min(dBox0, dBox1);
    float dPerfCu = std::max(dPlanes, -rHole);
    mergeHit(h, dPerfCu, MAT_CU_HEAT, clampf((p.x + HW) / (2.0f * HW), 0.0f, 1.0f));

    // 2. Recessed Dark Emerald FR-4 Dielectric Core (slightly smaller in XZ so copper edges shine!)
    float dFr4 = sdRoundBox(p - Vec3(0.0f, 0.80f, 0.0f), Vec3(HW - 0.16f, 0.24f, HW - 0.16f), 0.03f);
    float dFr4Cut = std::max(dFr4, -(std::sqrt(qCell.x*qCell.x + qCell.z*qCell.z) - (sp.holeRad * 0.72f)));
    mergeHit(h, dFr4Cut, MAT_FR4);

    // 3. VRM Source Busbar (Left, Green) & SoC Load Busbar (Right, Crimson/Amber)
    float dVrm = sdRoundBox(p - Vec3(-HW - 0.26f, 0.82f, 0.0f), Vec3(0.24f, 0.56f, HW), 0.04f);
    mergeHit(h, dVrm, MAT_VRM_BAR);
    float dLoad = sdRoundBox(p - Vec3(HW + 0.26f, 0.82f, 0.0f), Vec3(0.24f, 0.56f, HW), 0.04f);
    mergeHit(h, dLoad, MAT_LOAD_BAR, sp.severity);

    // 4. Plated Power/Signal Vias inside every BGA hole (colored by crowding!)
    int cellIdx = (gx + 2) * 5 + (gz + 2);
    // In upgraded PASS mode (severity < 0.35), MORE vias become active balanced power vias (44-via feel)!
    bool isPowerVia = (sp.severity < 0.35f) ? ((cellIdx % 3) != 2) : ((cellIdx % 2) == 0);
    int vMat = MAT_VIA_SIG;
    if (isPowerVia) {
        if (gx == -2) vMat = MAT_VIA_HOT;
        else if (gx <= -1) vMat = MAT_VIA_MID;
        else vMat = MAT_VIA_COOL;
    }
    float viaR = isPowerVia ? 0.135f : 0.105f;
    float dVia = sdCylinderY(qCell - Vec3(0.0f, 0.84f, 0.0f), viaR, 0.68f);
    mergeHit(h, dVia, vMat, sp.severity);
    // Copper annular pad ring atop upper plane around each power via
    if (isPowerVia) {
        float dPad = sdCylinderY(qCell - Vec3(0.0f, 1.50f, 0.0f), 0.21f, 0.03f);
        mergeHit(h, dPad, vMat, sp.severity);
    }

    // 5. Gleaming Metallic BGA Solder Balls perched above each via pad
    float dBall = sdSphere(qCell - Vec3(0.0f, 1.72f, 0.0f), 0.22f);
    mergeHit(h, dBall, MAT_BGA_BALL);

    // 6. Animated Golden DC Current Streamline Pulses squeezing through the 4 copper ligaments!
    float streamEnv = sdBox(p - Vec3(0.0f, Y1 + sp.cuThick + 0.12f, 0.0f), Vec3(HW + 0.1f, 0.20f, 2.4f));
    if (streamEnv < h.d) {
        static constexpr float WEB_Z[4] = {-1.86f, -0.62f, 0.62f, 1.86f};
        float speed = lerpf(0.55f, 1.05f, sp.severity);
        for (int r = 0; r < 4; ++r) {
            for (int k = 0; k < 3; ++k) {
                float u = std::fmod(sp.time * speed * 0.42f + k / 3.0f + r * 0.09f, 1.0f);
                if (u < 0.0f) u += 1.0f;
                float px = -HW + 0.40f + u * (2.0f * HW - 0.80f);
                float dCap = sdCapsuleX(p - Vec3(px, Y1 + sp.cuThick + 0.095f, WEB_Z[r]), 0.19f, 0.068f);
                mergeHit(h, dCap, MAT_STREAM, sp.severity);
            }
        }
    }
}

// ============================================================================
// Reusable Cutaway Planar Ferrite E-Core + 8-Layer P/S Windings + Leakage Flux
// ============================================================================
inline void mapSinglePlanarCore(const Vec3& pLocal, float scale, float interleave, float time, Hit& h) {
    Vec3 p = pLocal * (1.0f / scale);
    float envD = sdBox(p - Vec3(0.0f, 1.85f, 0.0f), Vec3(4.2f, 2.2f, 3.2f)) * scale;
    if (envD > h.d + 0.15f) return;

    // 1. Cutaway Ferrite E-Core (Bottom plate, Cylindrical Center Post, Left/Right Outer Legs, Rear Half Top Yoke)
    float dBot = sdRoundBox(p - Vec3(0.0f, 0.32f, 0.0f), Vec3(3.65f, 0.30f, 2.25f), 0.06f);
    float dPost = sdCylinderY(p - Vec3(0.0f, 1.82f, 0.0f), 0.86f, 1.38f);
    float dLegL = sdRoundBox(p - Vec3(-3.20f, 1.82f, 0.0f), Vec3(0.45f, 1.38f, 2.25f), 0.06f);
    float dLegR = sdRoundBox(p - Vec3( 3.20f, 1.82f, 0.0f), Vec3(0.45f, 1.38f, 2.25f), 0.06f);
    // Cutaway Rear Top Yoke (z from -2.25 to -0.30 -> front half wide open so windings & flux shine!)
    float dTopRear = sdRoundBox(p - Vec3(0.0f, 3.36f, -1.28f), Vec3(3.65f, 0.28f, 0.98f), 0.06f);
    float dCore = std::min(std::min(dBot, dPost), std::min(std::min(dLegL, dLegR), dTopRear));
    mergeHit(h, dCore * scale, MAT_FERRITE);

    // 2. Thin Planar PCB Carrier Rim protruding slightly front/back
    float dPcb = sdRoundBox(p - Vec3(0.0f, 1.82f, 0.0f), Vec3(2.68f, 0.07f, 2.75f), 0.02f);
    float dPcbHole = sdCylinderY(p - Vec3(0.0f, 1.82f, 0.0f), 0.96f, 0.30f);
    mergeHit(h, std::max(dPcb, -dPcbHole) * scale, MAT_PCB_CARRIER);

    // 3. 8-Layer Stacked Spiral Copper Windings (3 concentric turns per layer around center post!)
    float wEnv = sdBox(p - Vec3(0.0f, 1.82f, 0.0f), Vec3(2.58f, 1.28f, 2.58f)) * scale;
    if (wEnv < h.d) {
        constexpr float Y_START = 0.84f;
        constexpr float Y_PITCH = 0.28f;
        // Separated order:  P, P, P, P, S, S, S, S  (indices 0..3 = P, 4..7 = S)
        // Interleaved order: P, S, P, S, P, S, P, S  (even = P, odd = S)
        // Smooth physical layer swap during transition!
        static constexpr int SEP_Y[8] = {0, 1, 2, 3, 4, 5, 6, 7};
        // Where each layer (0..3=P, 4..7=S) lands in PSPSPSPS:
        static constexpr int INT_Y[8] = {0, 2, 4, 6, 1, 3, 5, 7};
        static constexpr float RADS[3] = {1.22f, 1.66f, 2.10f};

        float sw = smoothstep(0.0f, 1.0f, interleave);
        for (int i = 0; i < 8; ++i) {
            bool isPrim = (i < 4);
            float yIdx = lerpf((float)SEP_Y[i], (float)INT_Y[i], sw);
            float wy = Y_START + yIdx * Y_PITCH;
            // Subtle radial breath during swap so crossing layers never z-fight!
            float swapBump = std::sin(sw * PI) * (isPrim ? 0.06f : -0.06f);
            float dy = std::fabs(p.y - wy);
            if (dy > 0.28f) continue; // safe because wy+0.28 > torus r=0.078 (only skips distant layers if h.d is smaller, wait — guard with dy - 0.10 > h.d/scale!)
            int wMat = isPrim ? MAT_WIND_PRIM : MAT_WIND_SEC;
            for (int t = 0; t < 3; ++t) {
                float dRing = sdTorusY(p - Vec3(0.0f, wy, 0.0f), RADS[t] + swapBump, 0.072f);
                mergeHit(h, dRing * scale, wMat, isPrim ? 0.0f : 1.0f);
            }
        }
    }

    // 4. 3D MMF Leakage H-Field Flux Loops inside Left & Right Core Windows!
    // Separated (interleave=0): Peak MMF = 4 -> thick blazing crimson dual flux loops!
    // Interleaved (interleave=1): Peak MMF = 1 -> slim calm emerald single flux ring (11x lower L_lk)!
    float sev = 1.0f - smoothstep(0.0f, 1.0f, interleave);
    float pulse = 1.0f + 0.06f * std::sin(time * 4.5f);
    float tubeR = lerpf(0.042f, 0.125f, sev) * pulse;
    float loopR = lerpf(0.46f, 0.92f, sev);
    int fMat = (sev > 0.45f) ? MAT_FLUX_HOT : MAT_FLUX_COOL;

    for (int side = -1; side <= 1; side += 2) {
        float fx = side * 1.82f;
        // Front-facing leakage loop wrapping through the winding window
        float dLoop1 = sdTorusZ(p - Vec3(fx, 1.82f, 0.85f), loopR, tubeR);
        mergeHit(h, dLoop1 * scale, fMat, sev);
        if (sev > 0.25f) {
            float r2 = lerpf(0.01f, 0.088f, clampf((sev - 0.25f) / 0.75f, 0.0f, 1.0f)) * pulse;
            float dLoop2 = sdTorusZ(p - Vec3(fx, 1.82f, 1.42f), loopR * 0.68f, r2);
            mergeHit(h, dLoop2 * scale, fMat, sev);
        }
    }
}

// Safe Lipschitz-exact version of winding loop (replace dy continue with exact bound!)
inline void mapSinglePlanarCoreExact(const Vec3& pLocal, float scale, float interleave, float time, Hit& h) {
    Vec3 p = pLocal * (1.0f / scale);
    float envD = sdBox(p - Vec3(0.0f, 1.85f, 0.0f), Vec3(4.5f, 2.2f, 3.2f)) * scale;
    if (envD > h.d + 0.15f) return;

    // 1. Cutaway MnZn Ferrite E-Core (Wider window so 8-layer windings + window leakage flux shine cleanly!)
    float dBot = sdRoundBox(p - Vec3(0.0f, 0.30f, 0.0f), Vec3(3.92f, 0.28f, 2.25f), 0.06f);
    float dPost = sdCylinderY(p - Vec3(0.0f, 1.82f, 0.0f), 0.82f, 1.40f);
    float dLegL = sdRoundBox(p - Vec3(-3.48f, 1.82f, 0.0f), Vec3(0.44f, 1.40f, 2.25f), 0.06f);
    float dLegR = sdRoundBox(p - Vec3( 3.48f, 1.82f, 0.0f), Vec3(0.44f, 1.40f, 2.25f), 0.06f);
    float dTopRear = sdRoundBox(p - Vec3(0.0f, 3.38f, -1.32f), Vec3(3.92f, 0.28f, 0.94f), 0.06f);
    float dCore = std::min(std::min(dBot, dPost), std::min(std::min(dLegL, dLegR), dTopRear));
    mergeHit(h, dCore * scale, MAT_FERRITE);

    // 2. Thin Planar PCB Base Substrate resting cleanly under the bottom winding (never slices coils!)
    float dPcb = sdRoundBox(p - Vec3(0.0f, 0.66f, 0.0f), Vec3(2.92f, 0.055f, 2.55f), 0.02f);
    float dPcbHole = sdCylinderY(p - Vec3(0.0f, 0.66f, 0.0f), 0.90f, 0.25f);
    mergeHit(h, std::max(dPcb, -dPcbHole) * scale, MAT_PCB_CARRIER);

    // 3. 8-Layer Stacked Spiral Copper Windings (NO hard continue prune -> 100% Lipschitz exact!)
    float wEnv = sdBox(p - Vec3(0.0f, 1.92f, 0.0f), Vec3(2.35f, 1.25f, 2.35f)) * scale;
    if (wEnv < h.d) {
        constexpr float Y_START = 0.92f;
        constexpr float Y_PITCH = 0.28f;
        static constexpr int SEP_Y[8] = {0, 1, 2, 3, 4, 5, 6, 7};
        static constexpr int INT_Y[8] = {0, 2, 4, 6, 1, 3, 5, 7};
        static constexpr float RADS[3] = {1.14f, 1.54f, 1.94f};
        float sw = smoothstep(0.0f, 1.0f, interleave);
        float rpXZ = std::sqrt(p.x * p.x + p.z * p.z);
        for (int i = 0; i < 8; ++i) {
            bool isPrim = (i < 4);
            float yIdx = lerpf((float)SEP_Y[i], (float)INT_Y[i], sw);
            float wy = Y_START + yIdx * Y_PITCH;
            float dy = p.y - wy;
            float swapBump = std::sin(sw * PI) * (isPrim ? 0.055f : -0.055f);
            int wMat = isPrim ? MAT_WIND_PRIM : MAT_WIND_SEC;
            for (int t = 0; t < 3; ++t) {
                float qx = rpXZ - (RADS[t] + swapBump);
                float dRing = std::sqrt(qx * qx + dy * dy) - 0.072f;
                mergeHit(h, dRing * scale, wMat, isPrim ? 0.0f : 1.0f);
            }
        }
    }

    // 4. 3D MMF Leakage H-Field Flux Loops framed cleanly inside Open Left & Right Core Windows!
    float sev = 1.0f - smoothstep(0.0f, 1.0f, interleave);
    float pulse = 1.0f + 0.06f * std::sin(time * 4.2f);
    float tubeR = lerpf(0.048f, 0.125f, sev) * pulse;
    float loopR = lerpf(0.36f, 0.80f, sev);
    int fMat = (sev > 0.45f) ? MAT_FLUX_HOT : MAT_FLUX_COOL;

    for (int side = -1; side <= 1; side += 2) {
        float fx = side * 2.48f;
        // Primary glowing leakage loop standing cleanly in open core window
        float dLoop1 = sdTorusZ(p - Vec3(fx, 1.92f, 0.30f), loopR, tubeR);
        mergeHit(h, dLoop1 * scale, fMat, sev);
        if (sev > 0.25f) {
            float r2 = lerpf(0.01f, 0.088f, clampf((sev - 0.25f) / 0.75f, 0.0f, 1.0f)) * pulse;
            float dLoop2 = sdTorusZ(p - Vec3(fx, 1.92f, 1.05f), loopR * 0.66f, r2);
            mergeHit(h, dLoop2 * scale, fMat, sev);
        }
    }
}

// ============================================================================
// Master Scene Map
// ============================================================================
inline Hit mapScene(const Vec3& p, const SceneParams& sp) {
    Hit h{p.y, MAT_FLOOR, 0.0f}; // Infinite lab floor at y = 0

    if (sp.mode == 0) {
        mapSwissCheese(p, sp, h);
    } else if (sp.mode == 1) {
        mapSinglePlanarCoreExact(p, 1.0f, sp.interleave, sp.time, h);
    } else {
        // Mode 2: Side-by-Side 1.5 MHz GaN Planar E-Core Shoot-Out
        float dDiv = sdRoundBox(p - Vec3(0.0f, 1.58f, 0.0f), Vec3(0.055f, 1.52f, 2.35f), 0.02f);
        mergeHit(h, dDiv, MAT_DIVIDER);
        mapSinglePlanarCoreExact(p - Vec3(-3.82f, 0.0f, 0.0f), 0.80f, 0.0f, sp.time, h);
        mapSinglePlanarCoreExact(p - Vec3( 3.82f, 0.0f, 0.0f), 0.80f, 1.0f, sp.time, h);
    }
    return h;
}

inline Vec3 calcNormal(const Vec3& p, const SceneParams& sp) {
    constexpr float e = 0.0022f;
    Vec3 k1( 1, -1, -1), k2(-1, -1,  1), k3(-1,  1, -1), k4( 1,  1,  1);
    return normalize(
        k1 * mapScene(p + k1 * e, sp).d +
        k2 * mapScene(p + k2 * e, sp).d +
        k3 * mapScene(p + k3 * e, sp).d +
        k4 * mapScene(p + k4 * e, sp).d
    );
}

inline float calcShadow(const Vec3& ro, const Vec3& rd, float mint, float maxt, const SceneParams& sp) {
    float res = 1.0f;
    float t = mint;
    for (int i = 0; i < 36 && t < maxt; ++i) {
        float h = mapScene(ro + rd * t, sp).d;
        if (h < 0.002f) return 0.14f;
        res = std::min(res, 10.0f * h / t);
        t += clampf(h, 0.03f, 0.50f);
    }
    return clampf(res, 0.14f, 1.0f);
}

inline float calcAO(const Vec3& p, const Vec3& n, const SceneParams& sp) {
    float occ = 0.0f, sca = 1.0f;
    for (int i = 1; i <= 4; ++i) {
        float hr = 0.06f + 0.14f * i;
        float dd = mapScene(p + n * hr, sp).d;
        occ += (hr - dd) * sca;
        sca *= 0.62f;
    }
    return clampf(1.0f - 1.35f * occ, 0.25f, 1.0f);
}

// ============================================================================
// Physically-Inspired PBR Shading (Tuned Dark Albedo + ACES Filmic -> Zero Washout)
// ============================================================================
inline Vec3 powerDcHeatmap(float u, float severity, float zPos) {
    // Rich linear-space PowerDC Voltage Drop Gradient (deep saturated under ACES -> ZERO pastel!)
    Vec3 cFail;
    if (u < 0.28f)      cFail = lerp3(Vec3(0.012f, 0.30f, 0.11f), Vec3(0.010f, 0.28f, 0.42f), u / 0.28f);
    else if (u < 0.56f) cFail = lerp3(Vec3(0.010f, 0.28f, 0.42f), Vec3(0.68f, 0.32f, 0.008f), (u - 0.28f) / 0.28f);
    else                cFail = lerp3(Vec3(0.68f, 0.32f, 0.008f), Vec3(0.72f, 0.016f, 0.022f), (u - 0.56f) / 0.44f);

    Vec3 cPass = lerp3(Vec3(0.012f, 0.34f, 0.18f), Vec3(0.015f, 0.38f, 0.46f), u);
    Vec3 base = lerp3(cPass, cFail, severity);

    // Subtle ligament-web J_max hotspot glow along the 4 horizontal web corridors between BGA rows!
    float webDist = std::fabs(std::fmod(std::fabs(zPos) + 0.62f, 1.24f) - 0.62f);
    float webMask = (1.0f - smoothstep(0.08f, 0.22f, webDist)) * smoothstep(0.12f, 0.90f, u);
    Vec3 hotTint(0.82f, 0.045f, 0.015f);
    return lerp3(base, hotTint, webMask * severity * 0.55f);
}

inline Vec3 shade(const Vec3& ro, const Vec3& rd, float t, const Hit& hit, const SceneParams& sp) {
    Vec3 p = ro + rd * t;
    Vec3 n = calcNormal(p, sp);
    Vec3 v = -rd;

    Vec3 albedo(0.5f, 0.5f, 0.5f);
    Vec3 emissive(0.0f, 0.0f, 0.0f);
    float metallic = 0.0f;
    float rough = 0.5f;

    switch (hit.mat) {
        case MAT_FLOOR: {
            float gx = std::fabs(std::fmod(std::fabs(p.x) + 0.62f, 1.24f) - 0.62f);
            float gz = std::fabs(std::fmod(std::fabs(p.z) + 0.62f, 1.24f) - 0.62f);
            float grid = (gx < 0.022f || gz < 0.022f) ? 1.0f : 0.0f;
            float distFade = std::exp(-0.011f * (p.x*p.x + p.z*p.z));
            albedo = lerp3(Vec3(0.003f, 0.006f, 0.013f), Vec3(0.018f, 0.070f, 0.115f), grid * distFade);
            rough = 0.75f;
            break;
        }
        case MAT_FR4:
            albedo = Vec3(0.016f, 0.11f, 0.065f);
            rough = 0.65f;
            break;
        case MAT_CU_HEAT: {
            albedo = powerDcHeatmap(hit.aux, sp.severity, p.z);
            metallic = 0.62f;
            rough = 0.26f;
            float hot = smoothstep(0.55f, 1.0f, hit.aux) * sp.severity;
            emissive = albedo * (0.12f + 0.26f * hot);
            break;
        }
        case MAT_VRM_BAR:
            albedo = Vec3(0.018f, 0.42f, 0.15f);
            emissive = Vec3(0.008f, 0.22f, 0.07f);
            metallic = 0.58f; rough = 0.28f;
            break;
        case MAT_LOAD_BAR: {
            Vec3 cFail(0.70f, 0.016f, 0.024f), cPass(0.018f, 0.42f, 0.48f);
            albedo = lerp3(cPass, cFail, hit.aux);
            emissive = albedo * 0.42f;
            metallic = 0.58f; rough = 0.28f;
            break;
        }
        case MAT_VIA_HOT: {
            // Fierce saturated crimson in FAIL -> cool balanced emerald in PASS!
            Vec3 cFail(0.76f, 0.015f, 0.022f), cPass(0.02f, 0.46f, 0.30f);
            albedo = lerp3(cPass, cFail, hit.aux);
            emissive = lerp3(Vec3(0.008f, 0.16f, 0.10f), Vec3(0.88f, 0.012f, 0.018f), hit.aux);
            metallic = 0.72f; rough = 0.22f;
            break;
        }
        case MAT_VIA_MID: {
            Vec3 cFail(0.76f, 0.34f, 0.01f), cPass(0.02f, 0.42f, 0.48f);
            albedo = lerp3(cPass, cFail, hit.aux);
            emissive = albedo * 0.24f;
            metallic = 0.75f; rough = 0.24f;
            break;
        }
        case MAT_VIA_COOL:
            albedo = Vec3(0.025f, 0.42f, 0.56f);
            emissive = Vec3(0.008f, 0.12f, 0.18f);
            metallic = 0.78f; rough = 0.24f;
            break;
        case MAT_VIA_SIG:
            albedo = Vec3(0.11f, 0.15f, 0.21f);
            metallic = 0.72f; rough = 0.34f;
            break;
        case MAT_BGA_BALL:
            albedo = Vec3(0.62f, 0.68f, 0.76f);
            metallic = 0.92f; rough = 0.16f;
            break;
        case MAT_STREAM: {
            Vec3 cFail(0.95f, 0.66f, 0.02f), cPass(0.06f, 0.85f, 0.72f);
            albedo = lerp3(cPass, cFail, hit.aux);
            emissive = albedo * 0.95f;
            rough = 0.18f;
            break;
        }
        case MAT_FERRITE:
            // Sleek dark obsidian-graphite MnZn ferrite core!
            albedo = Vec3(0.040f, 0.052f, 0.072f);
            metallic = 0.44f; rough = 0.34f;
            break;
        case MAT_PCB_CARRIER:
            albedo = Vec3(0.014f, 0.14f, 0.075f);
            rough = 0.58f;
            break;
        case MAT_WIND_PRIM:
            albedo = Vec3(0.76f, 0.34f, 0.015f);
            emissive = Vec3(0.28f, 0.10f, 0.005f);
            metallic = 0.86f; rough = 0.20f;
            break;
        case MAT_WIND_SEC:
            albedo = Vec3(0.020f, 0.44f, 0.68f);
            emissive = Vec3(0.008f, 0.18f, 0.30f);
            metallic = 0.86f; rough = 0.20f;
            break;
        case MAT_FLUX_HOT:
            albedo = Vec3(0.74f, 0.015f, 0.022f);
            emissive = Vec3(0.96f, 0.018f, 0.028f);
            rough = 0.22f;
            break;
        case MAT_FLUX_COOL:
            albedo = Vec3(0.020f, 0.62f, 0.26f);
            emissive = Vec3(0.025f, 0.72f, 0.30f);
            rough = 0.22f;
            break;
        case MAT_DIVIDER:
            albedo = Vec3(0.18f, 0.25f, 0.34f);
            emissive = Vec3(0.02f, 0.05f, 0.08f);
            metallic = 0.48f; rough = 0.32f;
            break;
    }

    // Studio 3-Point Engineering Lighting
    Vec3 lKey = normalize(Vec3(0.55f, 0.88f, 0.62f));
    Vec3 lFill = normalize(Vec3(-0.72f, 0.45f, 0.42f));
    Vec3 lRim = normalize(Vec3(0.05f, 0.60f, -0.82f));

    float sh = calcShadow(p + n * 0.012f, lKey, 0.03f, 14.0f, sp);
    float ao = calcAO(p, n, sp);

    auto calcLight = [&](const Vec3& lDir, const Vec3& lCol, float shadow) {
        float ndl = std::max(dot(n, lDir), 0.0f);
        Vec3 hVec = normalize(lDir + v);
        float ndh = std::max(dot(n, hVec), 0.0f);
        float specPow = lerpf(104.0f, 16.0f, rough);
        float spec = std::pow(ndh, specPow) * lerpf(0.24f, 1.25f, metallic) * (1.0f - rough * 0.55f);
        Vec3 diff = albedo * (1.0f - 0.55f * metallic) * ndl;
        Vec3 spCol = lerp3(Vec3(1, 1, 1), albedo, metallic) * spec;
        return (diff + spCol) * lCol * shadow;
    };

    Vec3 col = Vec3(0.0f, 0.0f, 0.0f);
    col = col + calcLight(lKey, Vec3(1.16f, 1.13f, 1.08f), sh);
    col = col + calcLight(lFill, Vec3(0.22f, 0.36f, 0.52f), 1.0f);
    col = col + calcLight(lRim, Vec3(0.28f, 0.42f, 0.56f), 1.0f);

    // Subtle hemisphere ambient + Fresnel rim
    float hemi = 0.5f + 0.5f * n.y;
    Vec3 amb = lerp3(Vec3(0.012f, 0.018f, 0.032f), Vec3(0.055f, 0.085f, 0.13f), hemi) * albedo * ao;
    float fres = std::pow(1.0f - std::max(dot(n, v), 0.0f), 4.0f);
    col = col + amb + emissive + Vec3(0.07f, 0.14f, 0.22f) * (fres * (0.22f + 0.5f * metallic));

    // Distance atmospheric blend into deep SMTInsider #080f1c midnight navy
    float fog = 1.0f - std::exp(-0.00075f * t * t);
    Vec3 bgCol(0.0032f, 0.0062f, 0.0135f);
    return lerp3(col, bgCol, clampf(fog, 0.0f, 1.0f));
}

inline Vec3 traceRay(const Vec3& ro, const Vec3& rd, const SceneParams& sp) {
    float t = 0.0f;
    constexpr float MAX_T = 42.0f;
    Hit h{1e5f, MAT_FLOOR, 0.0f};
    bool hitOk = false;
    for (int i = 0; i < 110; ++i) {
        h = mapScene(ro + rd * t, sp);
        if (h.d < 0.0018f) { hitOk = true; break; }
        t += h.d * 0.92f;
        if (t > MAX_T) break;
    }
    if (!hitOk) {
        float gy = clampf(rd.y * 0.5f + 0.5f, 0.0f, 1.0f);
        return lerp3(Vec3(0.0028f, 0.0055f, 0.0120f), Vec3(0.0070f, 0.0140f, 0.0280f), gy);
    }
    return shade(ro, rd, t, h, sp);
}

inline Vec3 acesTone(const Vec3& x) {
    auto f = [](float v) {
        v = std::max(0.0f, v);
        float num = v * (2.51f * v + 0.03f);
        float den = v * (2.43f * v + 0.59f) + 0.14f;
        float r = clampf(num / den, 0.0f, 1.0f);
        return std::pow(r, 1.0f / 2.2f);
    };
    return {f(x.x), f(x.y), f(x.z)};
}

// ============================================================================
// Adaptive 4x RGSS Frame Renderer (Zero Blur, Crisp Silhouette AA!)
// ============================================================================
void renderFrame(int W, int H, const Vec3& camPos, const Vec3& camTarget, float fovDeg,
                 const SceneParams& sp, std::vector<unsigned char>& rgb) {
    Vec3 fwd = normalize(camTarget - camPos);
    Vec3 right = normalize(cross(fwd, Vec3(0, 1, 0)));
    Vec3 up = cross(right, fwd);
    float tanFov = std::tan(fovDeg * 0.5f * PI / 180.0f);
    float aspect = (float)W / (float)H;

    std::vector<Vec3> pass1(W * H);
    #pragma omp parallel for schedule(dynamic, 16)
    for (int y = 0; y < H; ++y) {
        float py = (1.0f - 2.0f * (y + 0.5f) / H) * tanFov;
        for (int x = 0; x < W; ++x) {
            float px = (2.0f * (x + 0.5f) / W - 1.0f) * aspect * tanFov;
            Vec3 rd = normalize(fwd + right * px + up * py);
            pass1[y * W + x] = acesTone(traceRay(camPos, rd, sp));
        }
    }

    // Adaptive 4x Rotated-Grid Super-Sampling on edges!
    static constexpr float RGSS[4][2] = {{-0.375f, -0.125f}, {0.125f, -0.375f}, {0.375f, 0.125f}, {-0.125f, 0.375f}};
    #pragma omp parallel for schedule(dynamic, 16)
    for (int y = 0; y < H; ++y) {
        for (int x = 0; x < W; ++x) {
            Vec3 c = pass1[y * W + x];
            float diff = 0.0f;
            if (x > 0)     diff = std::max(diff, length(c - pass1[y * W + (x - 1)]));
            if (x + 1 < W) diff = std::max(diff, length(c - pass1[y * W + (x + 1)]));
            if (y > 0)     diff = std::max(diff, length(c - pass1[(y - 1) * W + x]));
            if (y + 1 < H) diff = std::max(diff, length(c - pass1[(y + 1) * W + x]));

            if (diff > 0.055f) {
                Vec3 acc(0, 0, 0);
                for (int s = 0; s < 4; ++s) {
                    float px = (2.0f * (x + 0.5f + RGSS[s][0]) / W - 1.0f) * aspect * tanFov;
                    float py = (1.0f - 2.0f * (y + 0.5f + RGSS[s][1]) / H) * tanFov;
                    Vec3 rd = normalize(fwd + right * px + up * py);
                    acc = acc + acesTone(traceRay(camPos, rd, sp));
                }
                c = acc * 0.25f;
            }
            int idx = (y * W + x) * 3;
            rgb[idx + 0] = (unsigned char)clampf(c.x * 255.0f + 0.5f, 0.0f, 255.0f);
            rgb[idx + 1] = (unsigned char)clampf(c.y * 255.0f + 0.5f, 0.0f, 255.0f);
            rgb[idx + 2] = (unsigned char)clampf(c.z * 255.0f + 0.5f, 0.0f, 255.0f);
        }
    }
}

void writePPM(const std::string& path, int W, int H, const std::vector<unsigned char>& rgb) {
    FILE* f = std::fopen(path.c_str(), "wb");
    if (!f) { std::fprintf(stderr, "Cannot open %s\n", path.c_str()); std::exit(1); }
    std::fprintf(f, "P6\n%d %d\n255\n", W, H);
    std::fwrite(rgb.data(), 1, rgb.size(), f);
    std::fclose(f);
}

// ============================================================================
// Camera & Scene Choreography
// ============================================================================
void getScene1State(int f, int totalF, Vec3& camPos, Vec3& camTarget, float& fov, SceneParams& sp) {
    float u = (float)f / std::max(1, totalF - 1);
    float ang = lerpf(-0.48f, 0.34f, smoothstep(0.0f, 1.0f, u));
    float dist = lerpf(11.4f, 10.6f, u);
    float camY = lerpf(5.8f, 5.1f, u);
    camPos = Vec3(std::sin(ang) * dist, camY, std::cos(ang) * dist);
    camTarget = Vec3(0.0f, 0.85f, 0.0f);
    fov = 38.0f;
    sp.mode = 0;
    sp.time = f / 30.0f;
    sp.severity = 0.82f;   // Default 0.52mm FAIL (39.9 mV, 2.88x Swiss-Cheese, 5.5A crowded entry vias)
    sp.holeRad = 0.38f;    // 0.52mm / 0.80mm visual proportion
    sp.cuThick = 0.068f;   // 1 oz copper
    sp.interleave = 0.0f;
}

void getScene4State(int f, Vec3& camPos, Vec3& camTarget, float& fov, SceneParams& sp) {
    sp.time = f / 30.0f;
    if (f < 440) {
        // ACT 1 (0..439, 14.67s): Severe 0.72mm Swiss-Cheese FAIL -> Upgraded 2x 2oz 0.44mm 44-Via PASS!
        float u = (float)f / 439.0f;
        float upg = smoothstep(195.0f, 295.0f, (float)f); // Live smooth upgrade between f=195..295
        float ang = lerpf(-0.36f, 0.32f, u);
        camPos = Vec3(std::sin(ang) * 11.2f, lerpf(5.7f, 5.3f, u), std::cos(ang) * 11.2f);
        camTarget = Vec3(0.0f, 0.85f, 0.0f);
        fov = 38.0f;
        sp.mode = 0;
        sp.severity = lerpf(1.0f, 0.0f, upg);
        sp.holeRad = lerpf(0.495f, 0.305f, upg);  // 0.72mm thin-ligament (0.08mm web) -> 0.44mm generous web!
        sp.cuThick = lerpf(0.062f, 0.118f, upg);  // 1 oz -> 2 oz thick copper planes!
        sp.interleave = 0.0f;
    } else if (f < 880) {
        // ACT 2 (440..879, 14.67s): Cutaway Planar Ferrite E-Core: PPPP-SSSS -> PSPS-PSPS!
        int lf = f - 440;
        float u = (float)lf / 439.0f;
        float ilv = smoothstep(170.0f, 265.0f, (float)lf); // Live interleaving morph!
        float ang = lerpf(-0.34f, 0.36f, u);
        camPos = Vec3(std::sin(ang) * 10.6f, lerpf(4.6f, 4.1f, u), std::cos(ang) * 10.6f);
        camTarget = Vec3(0.0f, 1.72f, 0.0f);
        fov = 38.0f;
        sp.mode = 1;
        sp.severity = 1.0f - ilv;
        sp.interleave = ilv;
        sp.holeRad = 0.38f;
        sp.cuThick = 0.08f;
    } else {
        // ACT 3 (880..1319, 14.67s): Side-by-Side 1.5 MHz GaN Planar E-Core Shoot-Out!
        int lf = f - 880;
        float u = (float)lf / 439.0f;
        float ang = lerpf(-0.18f, 0.18f, u);
        camPos = Vec3(std::sin(ang) * 14.8f, 4.75f, std::cos(ang) * 14.8f);
        camTarget = Vec3(0.0f, 1.50f, 0.0f);
        fov = 40.0f;
        sp.mode = 2;
        sp.severity = 0.5f;
        sp.interleave = 0.0f;
        sp.holeRad = 0.38f;
        sp.cuThick = 0.08f;
    }
}

int main(int argc, char** argv) {
    if (argc < 2) {
        std::fprintf(stderr, "Usage: render_3d <app|prev|scene1|scene4> [args...]\n");
        return 1;
    }
    std::string cmd = argv[1];
    const int W = 1920, H = 1080;
    std::vector<unsigned char> rgb(W * H * 3);

    if (cmd == "app") {
        std::string outPath = (argc >= 3) ? argv[2] : "/tmp/irpm_vid/app_vp_3d.ppm";
        Vec3 camPos(-3.8f, 5.5f, 10.2f), camTarget(0.0f, 0.85f, 0.0f);
        SceneParams sp{0, 1.8f, 0.82f, 0.38f, 0.068f, 0.0f};
        renderFrame(W, H, camPos, camTarget, 38.0f, sp, rgb);
        writePPM(outPath, W, H, rgb);
        std::fprintf(stderr, "[render_3d] app -> %s\n", outPath.c_str());
        return 0;
    }

    if (cmd == "prev") {
        std::string outDir = (argc >= 3) ? argv[2] : "/tmp/irpm_prev";
        struct Job { const char* name; int kind; int f; };
        Job jobs[] = {
            {"s1_hook",   1, 105},
            {"act1_fail", 4, 80},
            {"act1_pass", 4, 360},
            {"act2_sep",  4, 520},
            {"act2_int",  4, 790},
            {"act3_dual", 4, 1100},
        };
        for (const auto& j : jobs) {
            double t0 = omp_get_wtime();
            Vec3 cp, ct; float fov; SceneParams sp{};
            if (j.kind == 1) getScene1State(j.f, 216, cp, ct, fov, sp);
            else             getScene4State(j.f, cp, ct, fov, sp);
            renderFrame(W, H, cp, ct, fov, sp, rgb);
            std::string p = outDir + "/" + j.name + ".ppm";
            writePPM(p, W, H, rgb);
            std::fprintf(stderr, "[prev] %s (f=%d) in %.2fs\n", p.c_str(), j.f, omp_get_wtime() - t0);
        }
        return 0;
    }

    if (cmd == "scene1" || cmd == "scene4") {
        int totalF = (cmd == "scene1") ? 216 : 1320;
        int fStart = (argc >= 3) ? std::atoi(argv[2]) : 0;
        int fEnd   = (argc >= 4) ? std::atoi(argv[3]) : totalF;
        double t0 = omp_get_wtime();
        for (int f = fStart; f < fEnd; ++f) {
            Vec3 cp, ct; float fov; SceneParams sp{};
            if (cmd == "scene1") getScene1State(f, totalF, cp, ct, fov, sp);
            else                 getScene4State(f, cp, ct, fov, sp);
            renderFrame(W, H, cp, ct, fov, sp, rgb);
            std::fwrite(rgb.data(), 1, rgb.size(), stdout);
            if ((f - fStart + 1) % 30 == 0 || f == fEnd - 1) {
                double el = omp_get_wtime() - t0;
                int done = f - fStart + 1;
                std::fprintf(stderr, "[%s] %d/%d (%.2fs/f)\n", cmd.c_str(), done, fEnd - fStart, el / done);
            }
        }
        return 0;
    }

    std::fprintf(stderr, "Unknown cmd: %s\n", cmd.c_str());
    return 1;
}
