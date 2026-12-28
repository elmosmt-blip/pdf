// ============================================================================
// SMTInsider Cinema-CAD v2 — Physically-Based 3D Raytracer (Master Edition)
// Topic: Via Stubs & Controlled-Depth Backdrilling (1080x1920, 9:16 Vertical)
// - Rich dark-emerald studio backdrop + GGX metallic copper/ENIG/carbide PBR
// - Exact 8-layer 2.60 mm PCB stackup with L1-L8 copper planes & anti-pads,
//   QFN SerDes driver IC, silkscreen, corner mounting vias & GND return via
// - Clean perimeter-lit cutaway slice from full 3D PCB -> solid z<=0 cutaway
// - Distinct 3D luminous EM pulse packets + live 3D sinusoidal wave ribbons:
//     L1 incident cyan wave -> L3 exit + L3->L8 stub leak -> 180 deg crimson
//     open-end reflection & L3 cancellation -> pristine clean wave post-drill
// - High-contrast rotating 2-flute helical tungsten-carbide backdrill bit
//   entering strictly from the BOTTOM (+0.25 mm oversize) with copper chips
// ============================================================================
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <algorithm>
#include <vector>
#include <string>
#ifdef _OPENMP
#include <omp.h>
#endif

static constexpr float PI = 3.14159265359f;
static constexpr float INF = 1e20f;

struct Vec3 {
    float x, y, z;
    inline Vec3(float a = 0, float b = 0, float c = 0) : x(a), y(b), z(c) {}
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
inline float length(const Vec3& v) { return std::sqrt(dot(v, v)); }
inline Vec3 normalize(const Vec3& v) {
    float l = length(v);
    return l > 1e-8f ? v * (1.0f / l) : Vec3(0, 1, 0);
}
inline float clampf(float v, float a, float b) { return std::max(a, std::min(b, v)); }
inline float mixf(float a, float b, float t) { return a + (b - a) * t; }
inline Vec3 mix3(const Vec3& a, const Vec3& b, float t) { return a * (1.0f - t) + b * t; }
inline float smoothstep(float e0, float e1, float x) {
    float t = clampf((x - e0) / (e1 - e0), 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}
inline float smootherstep(float e0, float e1, float x) {
    float t = clampf((x - e0) / (e1 - e0), 0.0f, 1.0f);
    return t * t * t * (t * (t * 6.0f - 15.0f) + 10.0f);
}

// ============================================================================
// Timeline & Scene State (52.50s @ 30fps = 1575 frames)
// ============================================================================
struct SceneState {
    float t;
    Vec3 camPos, camTarget;
    float fovDeg;
    float cutZ;
    float sliceGlow;
    float signalFlow;
    float stubHighlight;
    float reflectAmp;
    float cleanBoost;
    float drillTipY;
    float drillAngle;
    float drilledUpToY;
    float chipActivity;
    float drillVisible;
    float outroDim;
};

// Board physical geometry (1 unit = 1 mm)
static constexpr float BOARD_HX = 2.75f;
static constexpr float BOARD_HZ = 1.90f;
static constexpr float BOARD_HY = 1.30f; // exact 2.60 mm 8-layer board!
static constexpr float MASK_T   = 0.055f;

static constexpr float LAYER_Y[8] = {
    +1.29f, // L1 Top Signal
    +0.93f, // L2 GND Plane
    +0.58f, // L3 Inner Signal (EXIT LAYER)
    +0.18f, // L4 GND Plane
    -0.18f, // L5 PWR Plane
    -0.58f, // L6 Inner Signal
    -0.93f, // L7 GND Plane
    -1.29f  // L8 Bottom
};
static constexpr float CU_HALF = 0.027f;

// Hero signal via at (0, 0)
static constexpr float R_HOLE    = 0.160f;
static constexpr float R_BARREL  = 0.245f;
static constexpr float R_PAD     = 0.370f;
static constexpr float R_BDRILL  = 0.400f; // oversize backdrill bit (Ø0.50 mm vs Ø0.25 mm via)
static constexpr float R_ANTIPAD = 0.520f; // inner reference-plane anti-pad clearance

// Adjacent GND return stitching via at (-1.15, -0.78)
static constexpr float GND_VX     = -1.15f;
static constexpr float GND_VZ     = -0.78f;
static constexpr float R_GND_HOLE = 0.115f;
static constexpr float R_GND_BAR  = 0.180f;
static constexpr float R_GND_PAD  = 0.270f;

static constexpr float L3_Y      = LAYER_Y[2];
static constexpr float STUB_TOP  = +0.55f;
static constexpr float MAX_DRILL = +0.34f; // leaves crisp 0.20 mm residual stub!

static SceneState evalTimeline(float t) {
    SceneState s{};
    s.t = t;
    s.fovDeg = 38.0f;

    // 1. Seamless cutaway morph: full board 0..7.6s -> smooth slice 7.6..9.4s -> z = 0.0
    float cutProg = smootherstep(7.60f, 9.40f, t);
    s.cutZ = mixf(BOARD_HZ, 0.0f, cutProg);
    s.sliceGlow = (cutProg > 0.005f && cutProg < 0.995f) ? std::sin(cutProg * PI) : 0.0f;

    // 2. Signal & stub physics (100% locked to vo_01..vo_05 speech bursts!)
    s.signalFlow    = smoothstep(0.4f, 1.8f, t);
    // Stub lights up right on "yet 2.2 mm of unused copper hang below" (t = 15.2s)
    s.stubHighlight = smoothstep(14.8f, 16.2f, t) * (1.0f - smoothstep(45.5f, 48.0f, t));
    // Reflection + L3 wave distortion right on "Energy leaks down, bounces off the bottom" (t = 24.9s)
    s.reflectAmp    = smoothstep(24.4f, 26.4f, t) * (1.0f - smoothstep(44.2f, 47.6f, t));
    // Clean emerald-cyan wave surge right on "Instantly, the resonance jumps past 180 GHz" (t = 48.6s)
    s.cleanBoost    = smoothstep(47.8f, 49.6f, t);

    // 3. Bottom-up Backdrill kinematics (strictly from BOTTOM! Locked to vo_04 @ 37.2s)
    float drillY = -4.6f;
    float maxY   = -1.55f;
    float chips  = 0.0f;
    if (t >= 39.6f && t < 41.3f) {
        // "From the bottom side" (40.3s) — bit rises into frame from below
        float u = smootherstep(39.6f, 41.3f, t);
        drillY = mixf(-4.6f, -1.42f, u);
    } else if (t >= 41.3f && t < 47.2f) {
        // "an oversize carbide bit removes the unused copper barrel, stopping 0.2 mm below Layer 3"
        float u = smootherstep(41.3f, 47.2f, t);
        drillY = mixf(-1.42f, MAX_DRILL, u);
        maxY   = drillY;
        chips  = std::sin(clampf((drillY + 1.38f) / (MAX_DRILL + 1.38f), 0.0f, 1.0f) * PI);
    } else if (t >= 47.2f && t < 47.7f) {
        drillY = MAX_DRILL;
        maxY   = MAX_DRILL;
        chips  = 0.20f * (1.0f - (t - 47.2f) / 0.5f);
    } else if (t >= 47.7f && t < 49.9f) {
        // Bit smoothly retracts downward to reveal pristine 0.20 mm residual stub
        float u = smootherstep(47.7f, 49.9f, t);
        drillY = mixf(MAX_DRILL, -4.8f, u);
        maxY   = MAX_DRILL;
    } else if (t >= 49.9f) {
        drillY = -4.8f;
        maxY   = MAX_DRILL;
    }
    s.drillTipY    = drillY;
    s.drilledUpToY = maxY;
    s.drillAngle   = t * 26.0f;
    s.chipActivity = chips;
    s.drillVisible = (t >= 39.6f && t <= 49.9f) ? 1.0f : 0.0f;
    s.outroDim     = smootherstep(58.4f, 59.5f, t);

    // 4. Portrait 9:16 Cinema Camera Choreography (61.50s master timeline)
    Vec3 p0(-5.8f, 6.6f, 11.5f), t0(-0.10f,  0.10f, -0.10f); // Act 1: Full hero 3/4 board view (all 4 corners framed!)
    Vec3 p1( 1.9f, 4.4f, 10.2f), t1( 0.00f,  0.10f, -0.15f); // Act 1 end: glides to front-right
    Vec3 p2( 1.05f, 1.35f, 10.6f), t2( 0.05f, -0.02f, -0.15f); // Act 2: Clean architectural 8L cutaway
    Vec3 p3( 0.32f, 0.55f, 9.65f), t3( 0.08f,  0.18f, -0.10f); // Act 3: Macro cross-section (top sky open for |S21| card)
    Vec3 p4( 0.55f, -0.70f, 10.45f), t4( 0.02f, -0.22f, -0.10f); // Act 4: Low hero angle showcasing bottom-up drill
    Vec3 p5( 0.35f, 0.65f, 9.85f), t5( 0.06f,  0.15f, -0.10f); // Act 4 end: Clean signal payoff
    Vec3 p6(-3.1f, 3.3f, 11.6f),  t6( 0.00f, -0.05f, -0.25f); // Act 5: Regal isometric pullback

    if (t < 7.5f) {
        float u = smootherstep(0.0f, 7.5f, t);
        s.camPos = mix3(p0, p1, u);
        s.camTarget = mix3(t0, t1, u);
    } else if (t < 11.2f) {
        float u = smootherstep(7.5f, 11.2f, t);
        s.camPos = mix3(p1, p2, u);
        s.camTarget = mix3(t1, t2, u);
    } else if (t < 21.2f) {
        float u = smootherstep(11.2f, 21.2f, t);
        Vec3 drift(std::sin(t * 0.38f) * 0.22f, -0.22f * u, -0.38f * u);
        s.camPos = p2 + drift;
        s.camTarget = mix3(t2, Vec3(0.05f, 0.06f, -0.10f), u);
    } else if (t < 25.4f) {
        float u = smootherstep(21.2f, 25.4f, t);
        Vec3 p2e = p2 + Vec3(std::sin(21.2f * 0.38f) * 0.22f, -0.22f, -0.38f);
        s.camPos = mix3(p2e, p3, u);
        s.camTarget = mix3(Vec3(0.05f, 0.06f, -0.10f), t3, u);
    } else if (t < 37.2f) {
        float u = smootherstep(25.4f, 37.2f, t);
        s.camPos = p3 + Vec3(std::sin((t - 25.4f) * 0.32f) * 0.25f, -0.06f * u, 0.12f * u);
        s.camTarget = t3;
    } else if (t < 40.6f) {
        float u = smootherstep(37.2f, 40.6f, t);
        Vec3 p3e = p3 + Vec3(std::sin(11.8f * 0.32f) * 0.25f, -0.06f, 0.12f);
        s.camPos = mix3(p3e, p4, u);
        s.camTarget = mix3(t3, t4, u);
    } else if (t < 48.2f) {
        float u = smootherstep(40.6f, 48.2f, t);
        s.camPos = p4 + Vec3(-0.24f * u, 0.42f * u, -0.18f * u);
        s.camTarget = t4 + Vec3(0.0f, 0.26f * u, 0.0f);
    } else if (t < 51.6f) {
        float u = smootherstep(48.2f, 51.6f, t);
        s.camPos = mix3(p4 + Vec3(-0.24f, 0.42f, -0.18f), p5, u);
        s.camTarget = mix3(t4 + Vec3(0.0f, 0.26f, 0.0f), t5, u);
    } else {
        float u = smootherstep(51.6f, 61.5f, t);
        s.camPos = mix3(p5, p6, u);
        s.camTarget = mix3(t5, t6, u);
    }
    return s;
}

// ============================================================================
// Camera Basis & Exact 2D Projection
// ============================================================================
struct Camera {
    Vec3 pos, fwd, right, up;
    float tanHalfY, aspect;
    int W, H;

    Camera(const Vec3& p, const Vec3& target, float fovDeg, int w, int h)
        : pos(p), W(w), H(h) {
        fwd = normalize(target - p);
        right = normalize(cross(fwd, Vec3(0, 1, 0)));
        up = cross(right, fwd);
        tanHalfY = std::tan(fovDeg * 0.5f * PI / 180.0f);
        aspect = float(w) / float(h);
    }
    inline Vec3 rayDir(float px, float py) const {
        float ndcX = (2.0f * px / float(W) - 1.0f) * aspect * tanHalfY;
        float ndcY = (1.0f - 2.0f * py / float(H)) * tanHalfY;
        return normalize(fwd + right * ndcX + up * ndcY);
    }
    inline bool project(const Vec3& wpt, float& outX, float& outY) const {
        Vec3 d = wpt - pos;
        float z = dot(d, fwd);
        if (z <= 0.05f) return false;
        float x = dot(d, right) / (z * aspect * tanHalfY);
        float y = dot(d, up)    / (z * tanHalfY);
        outX = (x * 0.5f + 0.5f) * float(W);
        outY = (0.5f - y * 0.5f) * float(H);
        return true;
    }
};

enum MatId : int {
    MAT_NONE = 0,
    MAT_FR4,
    MAT_FR4_DRILLED,
    MAT_SOLDER_MASK,
    MAT_COPPER_PLANE,
    MAT_COPPER_BARREL,
    MAT_COPPER_STUB,
    MAT_GOLD_ENIG,
    MAT_TRACE_L1,
    MAT_TRACE_L3,
    MAT_IC_EPOXY,
    MAT_IC_LEAD,
    MAT_DRILL_CARBIDE,
    MAT_CHIP_COPPER,
    MAT_GND_BARREL,
    MAT_SMD_CAP_BODY,
    MAT_SMD_CAP_TERM
};

struct Hit {
    float t;
    Vec3 p, n;
    MatId mat;
};

inline bool intersectAABB(const Vec3& ro, const Vec3& invD,
                          const Vec3& bmin, const Vec3& bmax,
                          float& t0, float& t1) {
    float tx1 = (bmin.x - ro.x) * invD.x, tx2 = (bmax.x - ro.x) * invD.x;
    t0 = std::min(tx1, tx2); t1 = std::max(tx1, tx2);
    float ty1 = (bmin.y - ro.y) * invD.y, ty2 = (bmax.y - ro.y) * invD.y;
    t0 = std::max(t0, std::min(ty1, ty2)); t1 = std::min(t1, std::max(ty1, ty2));
    float tz1 = (bmin.z - ro.z) * invD.z, tz2 = (bmax.z - ro.z) * invD.z;
    t0 = std::max(t0, std::min(tz1, tz2)); t1 = std::min(t1, std::max(tz1, tz2));
    return t1 >= std::max(t0, 0.0005f);
}

// Watertight solid material classification at any 3D point inside PCB volume
static inline MatId classifyPcbPoint(const Vec3& p, const SceneState& st) {
    if (p.z > st.cutZ || p.z < -BOARD_HZ || p.x < -BOARD_HX || p.x > BOARD_HX) return MAT_NONE;

    // Rounded PCB corners (chamfered radius 0.16 mm on outer corners)
    float cx = std::max(0.0f, std::fabs(p.x) - (BOARD_HX - 0.16f));
    float cz = std::max(0.0f, std::fabs(p.z) - (BOARD_HZ - 0.16f));
    if (cx * cx + cz * cz > 0.16f * 0.16f) return MAT_NONE;

    float r  = std::sqrt(p.x * p.x + p.z * p.z);
    float gx = p.x - GND_VX, gz = p.z - GND_VZ;
    float gr = std::sqrt(gx * gx + gz * gz);

    // Top surface SMT components (SerDes QFN driver IC on left + 0402 coupling cap + RX pad!)
    if (p.y > BOARD_HY + MASK_T - 0.005f && p.y <= BOARD_HY + MASK_T + 0.36f) {
        // SerDes QFN IC package on left
        if (p.x >= -2.48f && p.x <= -1.48f && std::fabs(p.z) <= 0.64f) {
            return MAT_IC_EPOXY;
        }
        // QFN silver leads on right, top & bottom sides
        if (p.y <= BOARD_HY + MASK_T + 0.11f) {
            if (p.x > -1.48f && p.x <= -1.34f && std::fabs(p.z) <= 0.52f) {
                float lz = std::fmod(p.z + 10.0f, 0.20f);
                if (lz > 0.05f && lz < 0.14f) return MAT_IC_LEAD;
            }
            if (p.x >= -2.36f && p.x <= -1.60f && std::fabs(p.z) > 0.64f && std::fabs(p.z) <= 0.77f) {
                float lx = std::fmod(p.x + 10.0f, 0.20f);
                if (lx > 0.05f && lx < 0.14f) return MAT_IC_LEAD;
            }
        }
        // Miniature 0402 MLCC decoupling cap near top-right back (hardware realism!)
        if (p.x >= 1.35f && p.x <= 1.85f && p.z >= -1.25f && p.z <= -0.95f && p.y <= BOARD_HY + MASK_T + 0.20f) {
            if (p.x < 1.46f || p.x > 1.74f) return MAT_SMD_CAP_TERM;
            return MAT_SMD_CAP_BODY;
        }
    }

    if (p.y > BOARD_HY + MASK_T || p.y < -BOARD_HY - MASK_T) return MAT_NONE;

    // Corner mounting holes (ENIG ringed at ±2.35, ±1.48)
    float mx = std::fabs(p.x) - 2.35f, mz = std::fabs(p.z) - 1.48f;
    float mr = std::sqrt(mx * mx + mz * mz);
    if (mr < 0.14f) return MAT_NONE;

    // Dynamic backdrill counterbore void (strictly below drilledUpToY!)
    float coneDrop = (r / R_BDRILL) * 0.12f;
    if (p.y < st.drilledUpToY - coneDrop && r < R_BDRILL) return MAT_NONE;

    // Through-hole bores
    if (r < R_HOLE) return MAT_NONE;
    if (gr < R_GND_HOLE) return MAT_NONE;

    // Hero Signal Via Plated Copper Barrel
    if (r <= R_BARREL && p.y >= -BOARD_HY - 0.025f && p.y <= BOARD_HY + 0.030f) {
        return (p.y < STUB_TOP) ? MAT_COPPER_STUB : MAT_COPPER_BARREL;
    }
    // Adjacent GND Return Via Barrel
    if (gr <= R_GND_BAR && p.y >= -BOARD_HY - 0.025f && p.y <= BOARD_HY + 0.030f) {
        return MAT_GND_BARREL;
    }

    // Surface Top L1 ENIG pads, trace & emerald LPI solder mask
    if (p.y >= BOARD_HY - 0.02f && p.y <= BOARD_HY + MASK_T) {
        if (r <= R_PAD && p.y <= BOARD_HY + 0.038f) return MAT_GOLD_ENIG;
        if (gr <= R_GND_PAD && p.y <= BOARD_HY + 0.038f) return MAT_GOLD_ENIG;
        if (mr <= 0.25f && p.y <= BOARD_HY + 0.038f) return MAT_GOLD_ENIG;
        if (p.x >= -1.42f && p.x <= 0.0f && std::fabs(p.z) <= 0.092f && p.y <= BOARD_HY + 0.036f) {
            return MAT_TRACE_L1;
        }
        if (r <= R_PAD + 0.068f || gr <= R_GND_PAD + 0.055f || mr <= 0.30f) {
            return (p.y <= BOARD_HY) ? MAT_FR4 : MAT_NONE;
        }
        if (p.y > BOARD_HY) return MAT_SOLDER_MASK;
    }

    // Bottom L8 ENIG pads & solder mask
    if (p.y <= -BOARD_HY + 0.02f && p.y >= -BOARD_HY - MASK_T) {
        if (r <= R_PAD && p.y >= -BOARD_HY - 0.038f) return MAT_GOLD_ENIG;
        if (gr <= R_GND_PAD && p.y >= -BOARD_HY - 0.038f) return MAT_GOLD_ENIG;
        if (mr <= 0.25f && p.y >= -BOARD_HY - 0.038f) return MAT_GOLD_ENIG;
        if (r <= R_PAD + 0.068f || gr <= R_GND_PAD + 0.055f || mr <= 0.30f) {
            return (p.y >= -BOARD_HY) ? MAT_FR4 : MAT_NONE;
        }
        if (p.y < -BOARD_HY) return MAT_SOLDER_MASK;
    }

    // L3 Signal Exit Trace (going RIGHT from signal via!) + L3 capture pad
    if (std::fabs(p.y - LAYER_Y[2]) <= CU_HALF + 0.008f) {
        if (r <= R_PAD) return MAT_COPPER_BARREL;
        if (p.x >= 0.0f && p.x <= BOARD_HX - 0.04f && std::fabs(p.z) <= 0.096f) return MAT_TRACE_L3;
    }

    // Internal Copper Reference Planes L2, L4, L5, L6, L7 with crisp Anti-Pad Clearance
    for (int i : {1, 3, 4, 5, 6}) {
        if (std::fabs(p.y - LAYER_Y[i]) <= CU_HALF) {
            if (r > R_ANTIPAD && mr > 0.32f) {
                bool isGnd = (i == 1 || i == 3 || i == 6);
                if (isGnd || gr > R_GND_PAD + 0.12f) {
                    return MAT_COPPER_PLANE;
                }
            }
        }
    }

    // Solid FR-4 Dielectric Laminate
    if (p.y <= BOARD_HY && p.y >= -BOARD_HY) {
        if (p.y < st.drilledUpToY && r < R_BDRILL + 0.030f) return MAT_FR4_DRILLED;
        return MAT_FR4;
    }
    return MAT_NONE;
}

// High-Contrast Rotating 2-Flute Helical Tungsten-Carbide Backdrill Bit
static inline bool intersectDrillBit(const Vec3& ro, const Vec3& rd, const SceneState& st, Hit& best) {
    if (st.drillVisible < 0.5f) return false;
    float tipY = st.drillTipY;
    float shankBot = tipY - 4.2f;
    float coneH = 0.23f;
    float cylTop = tipY - coneH;

    Vec3 invD(1.0f / (std::fabs(rd.x) < 1e-8f ? 1e-8f : rd.x),
              1.0f / (std::fabs(rd.y) < 1e-8f ? 1e-8f : rd.y),
              1.0f / (std::fabs(rd.z) < 1e-8f ? 1e-8f : rd.z));
    float t0, t1;
    if (!intersectAABB(ro, invD, Vec3(-R_BDRILL - 0.02f, shankBot, -R_BDRILL - 0.02f),
                                 Vec3( R_BDRILL + 0.02f, tipY + 0.02f,  R_BDRILL + 0.02f), t0, t1)) {
        return false;
    }
    t0 = std::max(t0, 0.001f);
    if (t0 >= best.t) return false;

    auto drillSDF = [&](const Vec3& q) -> float {
        float r = std::sqrt(q.x * q.x + q.z * q.z);
        float dCyl;
        if (q.y > cylTop) {
            float hFrac = clampf((tipY - q.y) / coneH, 0.0f, 1.0f);
            dCyl = std::max(q.y - tipY, (r - R_BDRILL * hFrac) * 0.85f);
        } else {
            dCyl = std::max(r - R_BDRILL, shankBot - q.y);
        }
        float fluteFade = smoothstep(tipY - 2.75f, tipY - 2.25f, q.y) * smoothstep(tipY, tipY - 0.05f, q.y);
        if (fluteFade > 0.001f && r > 0.04f) {
            float ang = std::atan2(q.z, q.x) - q.y * 5.6f - st.drillAngle;
            float flute = 0.5f + 0.5f * std::cos(2.0f * ang);
            dCyl += std::pow(flute, 1.6f) * 0.155f * fluteFade;
        }
        return dCyl;
    };

    float t = t0;
    for (int i = 0; i < 68 && t < std::min(t1, best.t); ++i) {
        Vec3 q = ro + rd * t;
        float d = drillSDF(q);
        if (d < 0.0016f) {
            const float e = 0.0022f;
            Vec3 n = normalize(Vec3(
                drillSDF(q + Vec3(e, 0, 0)) - drillSDF(q - Vec3(e, 0, 0)),
                drillSDF(q + Vec3(0, e, 0)) - drillSDF(q - Vec3(0, e, 0)),
                drillSDF(q + Vec3(0, 0, e)) - drillSDF(q - Vec3(0, 0, e))
            ));
            best = {t, q, n, MAT_DRILL_CARBIDE};
            return true;
        }
        t += std::max(0.0055f, d * 0.62f);
    }
    return false;
}

static inline bool intersectCopperChips(const Vec3& ro, const Vec3& rd, const SceneState& st, Hit& best) {
    if (st.chipActivity < 0.02f) return false;
    bool hitAny = false;
    for (int i = 0; i < 24; ++i) {
        float seed = float(i) * 1.6180339f;
        float cycle = std::fmod(st.t * (1.9f + 0.55f * std::fmod(seed, 1.0f)) + seed * 3.1f, 1.0f);
        float ang = seed * 12.7f + st.t * 10.5f;
        float rad = R_BDRILL * (0.72f + 1.05f * cycle);
        float cy  = -BOARD_HY - 0.04f - cycle * 1.45f - 0.55f * cycle * cycle;
        Vec3 c(std::cos(ang) * rad, cy, std::sin(ang) * rad * 0.65f - 0.05f);
        if (c.z > 0.30f) c.z = -std::fabs(c.z);
        float cr = (0.026f + 0.018f * std::fmod(seed * 7.3f, 1.0f)) * (1.0f - 0.35f * cycle) * std::min(1.0f, st.chipActivity * 1.6f);
        Vec3 oc = ro - c;
        float b = dot(oc, rd);
        float disc = b * b - (dot(oc, oc) - cr * cr);
        if (disc > 0.0f) {
            float t = -b - std::sqrt(disc);
            if (t > 0.001f && t < best.t) {
                Vec3 p = ro + rd * t;
                best = {t, p, normalize(p - c), MAT_CHIP_COPPER};
                hitAny = true;
            }
        }
    }
    return hitAny;
}

static bool intersectPcb(const Vec3& ro, const Vec3& rd, const SceneState& st, Hit& best) {
    Vec3 invD(1.0f / (std::fabs(rd.x) < 1e-8f ? 1e-8f : rd.x),
              1.0f / (std::fabs(rd.y) < 1e-8f ? 1e-8f : rd.y),
              1.0f / (std::fabs(rd.z) < 1e-8f ? 1e-8f : rd.z));
    Vec3 bmin(-BOARD_HX - 0.005f, -BOARD_HY - MASK_T - 0.005f, -BOARD_HZ - 0.005f);
    Vec3 bmax( BOARD_HX + 0.005f,  BOARD_HY + MASK_T + 0.38f,  st.cutZ + 0.005f);

    float t0, t1;
    if (!intersectAABB(ro, invD, bmin, bmax, t0, t1)) return false;
    t0 = std::max(t0, 0.001f);
    t1 = std::min(t1, best.t);
    if (t0 >= t1) return false;

    float t = t0, prevT = t0;
    MatId m = classifyPcbPoint(ro + rd * t, st);
    if (m == MAT_NONE) {
        while (t < t1) {
            Vec3 p = ro + rd * t;
            float rVia = std::sqrt(p.x * p.x + p.z * p.z);
            float step = (rVia < 0.72f || std::fabs(p.z - st.cutZ) < 0.14f) ? 0.011f : 0.024f;
            if (p.y > BOARD_HY + MASK_T + 0.02f && p.x > -1.32f && p.x < 1.32f) step = 0.055f;
            prevT = t;
            t += step;
            if (t > t1) t = t1;
            m = classifyPcbPoint(ro + rd * t, st);
            if (m != MAT_NONE) break;
            if (t >= t1) return false;
        }
        float lo = prevT, hi = t;
        for (int k = 0; k < 7; ++k) {
            float mid = 0.5f * (lo + hi);
            MatId mm = classifyPcbPoint(ro + rd * mid, st);
            if (mm != MAT_NONE) { hi = mid; m = mm; }
            else lo = mid;
        }
        t = hi;
    }
    if (t >= best.t) return false;
    Vec3 p = ro + rd * t;

    Vec3 n(0, 1, 0);
    float eps = 0.006f;
    float r  = std::sqrt(p.x * p.x + p.z * p.z);
    float gx = p.x - GND_VX, gz = p.z - GND_VZ;
    float gr = std::sqrt(gx * gx + gz * gz);

    if (std::fabs(p.z - st.cutZ) < eps)                                                     n = Vec3(0, 0, 1);
    else if (std::fabs(p.z + BOARD_HZ) < eps)                                               n = Vec3(0, 0, -1);
    else if (std::fabs(p.x - BOARD_HX) < eps)                                               n = Vec3(1, 0, 0);
    else if (std::fabs(p.x + BOARD_HX) < eps)                                               n = Vec3(-1, 0, 0);
    else if (std::fabs(p.y - (BOARD_HY + MASK_T)) < eps && p.y < BOARD_HY + MASK_T + 0.02f) n = Vec3(0, 1, 0);
    else if (std::fabs(p.y + (BOARD_HY + MASK_T)) < eps)                                    n = Vec3(0, -1, 0);
    else if (std::fabs(r - R_HOLE) < 0.015f && p.y > st.drilledUpToY - 0.02f)               n = normalize(Vec3(-p.x, 0.0f, -p.z));
    else if (std::fabs(r - R_BDRILL) < 0.017f && p.y < st.drilledUpToY)                     n = normalize(Vec3(-p.x, 0.0f, -p.z));
    else if (std::fabs(gr - R_GND_HOLE) < 0.014f)                                           n = normalize(Vec3(-gx, 0.0f, -gz));
    else {
        auto occ = [&](float dx, float dy, float dz) -> float {
            return classifyPcbPoint(p + Vec3(dx, dy, dz), st) != MAT_NONE ? 1.0f : 0.0f;
        };
        const float h = 0.008f;
        Vec3 g(occ(-h,0,0) - occ(h,0,0), occ(0,-h,0) - occ(0,h,0), occ(0,0,-h) - occ(0,0,h));
        if (length(g) > 1e-4f) n = normalize(g);
        else n = (dot(rd, Vec3(0,1,0)) < 0 ? Vec3(0,1,0) : Vec3(0,-1,0));
    }
    if (dot(n, rd) > 0.0f) n = -n;

    best = {t, p, n, m};
    return true;
}

static bool traceScene(const Vec3& ro, const Vec3& rd, const SceneState& st, Hit& hit) {
    hit.t = INF;
    hit.mat = MAT_NONE;
    intersectPcb(ro, rd, st, hit);
    intersectDrillBit(ro, rd, st, hit);
    intersectCopperChips(ro, rd, st, hit);
    return hit.mat != MAT_NONE;
}

// Smooth, artifact-free soft shadow march (zero stair-stepping inside counterbore!)
static float computeShadow(const Vec3& p, const Vec3& ldir, const SceneState& st) {
    Vec3 ro = p + ldir * 0.020f;
    Hit sh;
    sh.t = 4.5f;
    sh.mat = MAT_NONE;
    intersectDrillBit(ro, ldir, st, sh);
    if (sh.mat != MAT_NONE) return 0.36f;

    float occ = 0.0f;
    float dist = 0.022f;
    for (int i = 0; i < 24; ++i) {
        if (classifyPcbPoint(ro + ldir * dist, st) != MAT_NONE) {
            occ += 0.14f;
            if (occ >= 0.56f) return 0.44f;
        }
        dist += 0.024f + 0.005f * float(i);
    }
    return 1.0f - occ;
}

// ============================================================================
// Studio Backdrop + GGX Shading + Crisp 3D Luminous Wave Overlay
// ============================================================================
static inline Vec3 studioBackdrop(float u, float v) {
    // Rich dark emerald-charcoal studio spotlight (gerber.files luxury tone)
    float dx = (u - 0.5f) * 1.15f;
    float dy = (v - 0.50f) * 1.25f;
    float glow = std::exp(-(dx * dx + dy * dy) * 2.15f);
    Vec3 centerCol(0.068f, 0.112f, 0.095f);
    Vec3 edgeCol  (0.015f, 0.024f, 0.026f);
    return mix3(edgeCol, centerCol, glow);
}

static inline Vec3 shadeHit(const Hit& h, const Vec3& rd, const SceneState& st) {
    Vec3 albedo(0.5f, 0.5f, 0.5f);
    float rough = 0.45f;
    float metal = 0.0f;
    Vec3 emissive(0, 0, 0);
    const Vec3& p = h.p;
    float r = std::sqrt(p.x * p.x + p.z * p.z);

    switch (h.mat) {
        case MAT_FR4: {
            float weave = 0.5f + 0.5f * std::sin(p.x * 28.0f) * std::sin(p.y * 40.0f + std::sin(p.z * 22.0f));
            float coreBand = (std::fabs(p.y) < 0.18f || (std::fabs(p.y) > 0.58f && std::fabs(p.y) < 0.93f)) ? 0.88f : 1.06f;
            albedo = Vec3(0.24f, 0.31f, 0.18f) * coreBand * (0.90f + 0.16f * weave);
            rough = 0.70f;
            break;
        }
        case MAT_FR4_DRILLED: {
            // Subtle horizontal CNC tool rings inside matte drilled glass-epoxy bore
            float rings = 0.92f + 0.08f * std::sin(p.y * 92.0f);
            albedo = Vec3(0.16f, 0.21f, 0.13f) * rings;
            rough = 0.82f;
            break;
        }
        case MAT_SOLDER_MASK: {
            // Deep luxury emerald-green PCB solder mask (gerber.files rich tone)
            albedo = Vec3(0.038f, 0.245f, 0.115f);
            if (p.y > BOARD_HY + 0.02f && h.n.y > 0.8f) {
                // Crisp silkscreen markings around QFN & board perimeter
                if ((std::fabs(p.x + 2.55f) < 0.022f || std::fabs(p.x + 1.38f) < 0.022f) && std::fabs(p.z) < 0.74f)
                    albedo = Vec3(0.84f, 0.88f, 0.85f);
                if (std::fabs(std::fabs(p.z) - 0.74f) < 0.022f && p.x > -2.55f && p.x < -1.38f)
                    albedo = Vec3(0.84f, 0.88f, 0.85f);
                float dx = p.x + 2.34f, dz = p.z + 0.50f;
                if (dx*dx + dz*dz < 0.0055f) albedo = Vec3(0.92f, 0.94f, 0.92f);
                // Under-mask routed differential pairs for real PCB richness
                if ((std::fabs(p.z + 1.18f) < 0.038f || std::fabs(p.z + 1.06f) < 0.038f) && p.x > -2.1f && p.x < 2.2f)
                    albedo = Vec3(0.075f, 0.34f, 0.165f);
                if ((std::fabs(p.z - 1.18f) < 0.038f || std::fabs(p.z - 1.06f) < 0.038f) && p.x > -2.1f && p.x < 2.2f)
                    albedo = Vec3(0.075f, 0.34f, 0.165f);
            }
            rough = 0.25f;
            break;
        }
        case MAT_COPPER_PLANE:
            albedo = Vec3(0.82f, 0.46f, 0.22f);
            rough = 0.24f; metal = 0.94f;
            break;
        case MAT_COPPER_BARREL: {
            // Rich metallic plated copper barrel (L1 -> L3) with crisp cyan travelling band!
            albedo = Vec3(0.88f, 0.50f, 0.25f);
            rough = 0.20f; metal = 0.96f;
            if (st.signalFlow > 0.01f) {
                float phase = (BOARD_HY - p.y) * 6.0f - st.t * 11.5f;
                float band  = std::pow(0.5f + 0.5f * std::sin(phase), 6.0f);
                emissive = Vec3(0.05f, 0.85f, 1.00f) * (0.06f + 0.78f * band) * st.signalFlow;
            }
            break;
        }
        case MAT_COPPER_STUB: {
            // Deep rich copper barrel below L3 — glows hot crimson ONLY where reflection/stub cue activates!
            albedo = Vec3(0.82f, 0.44f, 0.22f);
            rough = 0.22f; metal = 0.95f;
            if (st.stubHighlight > 0.01f) {
                float breath = 0.72f + 0.28f * std::sin(st.t * 4.5f);
                emissive = emissive + Vec3(0.95f, 0.12f, 0.16f) * (0.34f * breath * st.stubHighlight);
            }
            if (st.reflectAmp > 0.01f) {
                float d = clampf((STUB_TOP - p.y) / (STUB_TOP + BOARD_HY), 0.0f, 1.0f);
                float dn = std::pow(0.5f + 0.5f * std::sin(d * 9.5f - st.t * 12.5f), 7.0f);
                float up = std::pow(0.5f + 0.5f * std::sin((1.0f - d) * 9.5f - st.t * 12.5f + PI), 6.0f);
                emissive = emissive
                    + Vec3(0.05f, 0.82f, 1.00f) * (dn * 0.65f * st.reflectAmp)
                    + Vec3(1.00f, 0.14f, 0.18f) * (up * 1.15f * st.reflectAmp);
            }
            break;
        }
        case MAT_GOLD_ENIG:
            albedo = Vec3(0.96f, 0.78f, 0.32f);
            rough = 0.16f; metal = 0.97f;
            break;
        case MAT_TRACE_L1: {
            albedo = Vec3(0.88f, 0.52f, 0.26f);
            rough = 0.20f; metal = 0.95f;
            if (st.signalFlow > 0.01f) {
                float band = std::pow(0.5f + 0.5f * std::sin((p.x + 1.45f) * 6.0f - st.t * 11.5f), 6.0f);
                emissive = Vec3(0.08f, 0.90f, 1.00f) * (0.10f + 0.95f * band) * st.signalFlow;
            }
            break;
        }
        case MAT_TRACE_L3: {
            albedo = Vec3(0.88f, 0.52f, 0.26f);
            rough = 0.20f; metal = 0.95f;
            if (st.signalFlow > 0.01f) {
                float cleanW = std::pow(0.5f + 0.5f * std::sin((p.x + 2.0f) * 6.0f - st.t * 11.5f), 6.0f);
                if (st.reflectAmp > 0.02f) {
                    float ring = std::pow(0.5f + 0.5f * std::sin(p.x * 21.0f + st.t * 24.0f), 3.0f);
                    Vec3 bad = mix3(Vec3(0.08f, 0.90f, 1.00f), Vec3(1.00f, 0.18f, 0.20f), st.reflectAmp * 0.85f);
                    emissive = bad * (0.08f + (0.28f + 0.65f * ring) * st.reflectAmp) * st.signalFlow;
                } else {
                    Vec3 good = mix3(Vec3(0.08f, 0.90f, 1.00f), Vec3(0.14f, 1.00f, 0.70f), st.cleanBoost * 0.55f);
                    emissive = good * (0.14f + 1.10f * cleanW) * st.signalFlow;
                }
            }
            break;
        }
        case MAT_IC_EPOXY: {
            albedo = Vec3(0.085f, 0.098f, 0.112f);
            rough = 0.34f;
            // Subtle crisp laser-etched package marking on QFN top
            if (h.n.y > 0.85f) {
                if (std::fabs(p.x + 1.98f) < 0.26f && std::fabs(p.z + 0.08f) < 0.042f) albedo = Vec3(0.46f, 0.50f, 0.53f);
                if (std::fabs(p.x + 1.98f) < 0.18f && std::fabs(p.z - 0.10f) < 0.030f) albedo = Vec3(0.32f, 0.36f, 0.39f);
                float dx = p.x + 2.30f, dz = p.z + 0.44f;
                if (dx*dx + dz*dz < 0.0040f) albedo = Vec3(0.65f, 0.68f, 0.70f);
            }
            break;
        }
        case MAT_IC_LEAD:
            albedo = Vec3(0.86f, 0.89f, 0.92f);
            rough = 0.15f; metal = 0.96f;
            break;
        case MAT_DRILL_CARBIDE: {
            // High-contrast dark-flute / bright-land CNC tungsten-carbide drill with TiN-gold cutting tip!
            float ang = std::atan2(p.z, p.x) - p.y * 5.6f - st.drillAngle;
            float fluteDepth = 0.5f + 0.5f * std::cos(2.0f * ang);
            float fluteFade = smoothstep(st.drillTipY - 2.75f, st.drillTipY - 2.25f, p.y);
            float grooveDark = 1.0f - 0.52f * fluteDepth * fluteDepth * fluteFade;
            float tipTint = smoothstep(st.drillTipY - 0.65f, st.drillTipY, p.y);
            albedo = mix3(Vec3(0.62f, 0.67f, 0.74f), Vec3(0.92f, 0.78f, 0.42f), tipTint * 0.65f) * grooveDark;
            rough = mixf(0.14f, 0.32f, fluteDepth * fluteFade);
            metal = 0.97f;
            break;
        }
        case MAT_CHIP_COPPER:
            albedo = Vec3(0.98f, 0.66f, 0.30f);
            rough = 0.16f; metal = 0.97f;
            emissive = Vec3(0.40f, 0.18f, 0.05f);
            break;
        case MAT_GND_BARREL: {
            albedo = Vec3(0.78f, 0.48f, 0.24f);
            rough = 0.24f; metal = 0.94f;
            if (st.signalFlow > 0.01f && p.y > LAYER_Y[3] - 0.05f && p.y < LAYER_Y[1] + 0.05f) {
                float rp = std::pow(0.5f + 0.5f * std::sin(p.y * 7.0f + st.t * 11.5f), 6.0f);
                emissive = Vec3(1.00f, 0.76f, 0.22f) * (0.08f + 0.50f * rp) * st.signalFlow;
            }
            break;
        }
        case MAT_SMD_CAP_BODY:
            albedo = Vec3(0.62f, 0.46f, 0.30f);
            rough = 0.35f;
            break;
        case MAT_SMD_CAP_TERM:
            albedo = Vec3(0.84f, 0.86f, 0.89f);
            rough = 0.18f; metal = 0.95f;
            break;
        default: break;
    }

    // Crisp perimeter-only laser line during cutaway slice (NEVER washes out the cross-section!)
    if (st.sliceGlow > 0.01f && std::fabs(p.z - st.cutZ) < 0.024f) {
        bool rim = (std::fabs(p.y) > BOARD_HY - 0.04f) || (std::fabs(p.x) > BOARD_HX - 0.05f);
        if (rim) emissive = emissive + Vec3(0.12f, 0.92f, 1.0f) * (st.sliceGlow * 1.15f);
    }

    Vec3 N = h.n;
    Vec3 V = -rd;
    Vec3 L1 = normalize(Vec3(0.45f, 0.76f, 0.58f));
    Vec3 L2 = normalize(Vec3(-0.74f, 0.38f, 0.45f));
    Vec3 L3 = normalize(Vec3(0.10f, -0.68f, 0.65f));

    float sh = computeShadow(p, L1, st);

    float ao = 1.0f;
    if (r < R_BDRILL + 0.035f && p.z < -0.02f) {
        ao = mixf(0.56f, 1.0f, clampf((p.z + R_BDRILL) / R_BDRILL, 0.0f, 1.0f));
    }

    auto evalLight = [&](const Vec3& L, const Vec3& lCol, float shad) -> Vec3 {
        float ndl = std::max(0.0f, dot(N, L));
        if (ndl <= 0.0f) return Vec3(0, 0, 0);
        Vec3 H = normalize(L + V);
        float ndh = std::max(0.0f, dot(N, H));
        float ndv = std::max(0.001f, dot(N, V));
        float a = rough * rough, a2 = a * a;
        float denom = ndh * ndh * (a2 - 1.0f) + 1.0f;
        float D = a2 / (PI * denom * denom + 1e-6f);
        Vec3 F0 = mix3(Vec3(0.04f, 0.04f, 0.04f), albedo, metal);
        float fres = std::pow(1.0f - std::max(0.0f, dot(H, V)), 5.0f);
        Vec3 F = F0 + (Vec3(1, 1, 1) - F0) * fres;
        Vec3 spec = F * (D / (4.0f * ndv * ndl + 0.14f)) * 0.72f;
        Vec3 diff = albedo * ((1.0f - metal) / PI);
        return (diff + spec) * lCol * (ndl * shad);
    };

    Vec3 col(0, 0, 0);
    col = col + evalLight(L1, Vec3(2.45f, 2.36f, 2.20f), sh);
    col = col + evalLight(L2, Vec3(0.66f, 0.86f, 0.96f), 1.0f);
    col = col + evalLight(L3, Vec3(0.58f, 0.64f, 0.60f), 1.0f);

    Vec3 R = normalize(N * (2.0f * dot(N, V)) - V);
    Vec3 env = mix3(Vec3(0.07f, 0.11f, 0.09f), Vec3(0.28f, 0.36f, 0.34f), 0.5f + 0.5f * R.y);
    Vec3 F0 = mix3(Vec3(0.04f, 0.04f, 0.04f), albedo, metal);
    col = col + (albedo * (1.0f - metal) * 0.16f + F0 * env * (1.0f - rough * 0.55f)) * ao;

    return col + emissive;
}

// ============================================================================
// Crisp 3D Luminous Energy Packets + Live 3D Sinusoidal Waveform Ribbon
// (Rendered in front of cutaway plane z = +0.06 so wave physics is INSTANT!)
// ============================================================================
static inline Vec3 evalWaveVisuals(const Vec3& ro, const Vec3& rd, float maxT, const SceneState& st) {
    if (st.signalFlow < 0.02f) return Vec3(0, 0, 0);
    Vec3 glow(0, 0, 0);

    // Helper: closest point from ray to a 3D glowing bead
    auto addBead = [&](const Vec3& c, float rad, const Vec3& col, float power) {
        Vec3 oc = c - ro;
        float proj = dot(oc, rd);
        if (proj <= 0.05f || proj > maxT + 0.25f) return;
        Vec3 diff = (ro + rd * proj) - c;
        float d2 = dot(diff, diff);
        if (d2 < rad * rad * 6.0f) {
            float core = std::exp(-d2 / (rad * rad * 0.45f));
            float halo = std::exp(-d2 / (rad * rad * 2.20f)) * 0.35f;
            glow = glow + col * ((core + halo) * power);
        }
    };

    float zFront = std::min(st.cutZ, 0.0f) + 0.075f;
    bool sliced = (st.cutZ < 0.45f);

    // 1. Incoming L1 cyan signal pulse beads (moving QFN -> hero via)
    for (int i = 0; i < 4; ++i) {
        float u = std::fmod(st.t * 0.65f + float(i) * 0.25f, 1.0f);
        float px = mixf(-1.42f, -0.04f, u);
        addBead(Vec3(px, BOARD_HY + 0.085f, sliced ? zFront * 0.5f : 0.0f), 0.052f, Vec3(0.15f, 0.92f, 1.00f), st.signalFlow * 1.15f);
    }

    if (sliced) {
        // 2. Active via barrel beads descending L1 -> L3
        for (int i = 0; i < 2; ++i) {
            float u = std::fmod(st.t * 0.95f + float(i) * 0.5f, 1.0f);
            float py = mixf(BOARD_HY, L3_Y, u);
            addBead(Vec3(0.0f, py, zFront), 0.050f, Vec3(0.15f, 0.92f, 1.00f), st.signalFlow * 1.1f);
        }

        // 3. ACT 3: Live 3D sinusoidal wave & bouncing crimson reflections inside the stub!
        if (st.reflectAmp > 0.02f && st.drilledUpToY < STUB_TOP - 0.20f) {
            float yBot = std::max(-BOARD_HY + 0.06f, st.drilledUpToY + 0.08f);
            // Downward cyan energy bead + upward 180-deg inverted crimson reflection bead!
            for (int i = 0; i < 3; ++i) {
                float u = std::fmod(st.t * 0.85f + float(i) * 0.333f, 1.0f);
                // Downward leak
                float pyD = mixf(STUB_TOP - 0.04f, yBot, u);
                float oxD = 0.06f * std::sin(u * 10.0f - st.t * 14.0f);
                addBead(Vec3(-0.04f + oxD, pyD, zFront + 0.02f), 0.046f, Vec3(0.12f, 0.88f, 1.00f), st.reflectAmp * 0.90f);
                // Upward 180-deg out-of-phase crimson reflection!
                float pyU = mixf(yBot, STUB_TOP - 0.02f, u);
                float oxU = 0.075f * std::sin((1.0f - u) * 10.0f - st.t * 14.0f + PI);
                addBead(Vec3(+0.04f + oxU, pyU, zFront + 0.03f), 0.054f, Vec3(1.00f, 0.16f, 0.22f), st.reflectAmp * 1.35f);
            }
            // Bright open-end reflection flash at bottom of stub!
            float flash = 0.55f + 0.45f * std::sin(st.t * 14.0f);
            addBead(Vec3(0.0f, yBot, zFront + 0.02f), 0.095f, Vec3(1.00f, 0.24f, 0.18f), st.reflectAmp * flash * 1.1f);
        }

        // 4. Outgoing L3 3D Oscilloscope Wave Ribbon (shredded crimson ringing BEFORE backdrill ->
        //    silky-smooth emerald-cyan high-amplitude sine AFTER backdrill!)
        if (std::fabs(rd.z) > 0.08f) {
            float tPlane = (zFront + 0.02f - ro.z) / rd.z;
            if (tPlane > 0.05f && tPlane < maxT + 0.18f) {
                Vec3 q = ro + rd * tPlane;
                if (q.x >= 0.18f && q.x <= BOARD_HX - 0.06f && std::fabs(q.y - L3_Y) < 0.44f) {
                    float xLocal = q.x - 0.18f;
                    float env = smoothstep(0.0f, 0.22f, xLocal) * smoothstep(BOARD_HX - 0.24f, BOARD_HX - 0.48f, xLocal);
                    float cleanWave = 0.145f * std::sin(xLocal * 6.8f - st.t * 13.5f);
                    float noisyWave = 0.048f * std::sin(xLocal * 6.8f - st.t * 13.5f)
                                    + 0.135f * std::sin(xLocal * 17.5f + st.t * 21.0f) * std::cos(xLocal * 5.2f - st.t * 9.0f);
                    float waveY = L3_Y + mixf(cleanWave, noisyWave, st.reflectAmp) * env;
                    float dy = std::fabs(q.y - waveY);
                    if (dy < 0.09f) {
                        float line = std::exp(-(dy * dy) / (0.017f * 0.017f));
                        float halo = std::exp(-(dy * dy) / (0.055f * 0.055f)) * 0.35f;
                        Vec3 cClean = mix3(Vec3(0.12f, 0.92f, 1.00f), Vec3(0.14f, 1.00f, 0.56f), st.cleanBoost * 0.92f);
                        Vec3 cWave  = mix3(cClean, Vec3(1.00f, 0.22f, 0.24f), st.reflectAmp * 0.90f);
                        glow = glow + cWave * ((line + halo) * env * st.signalFlow * (1.15f + 0.35f * st.cleanBoost));
                    }
                }
            }
        }
    }
    return glow;
}

static inline uint8_t toSRGB(float x) {
    float a = 2.51f, b = 0.03f, c = 2.43f, d = 0.59f, e = 0.14f;
    float y = clampf((x * (a * x + b)) / (x * (c * x + d) + e), 0.0f, 1.0f);
    y = std::pow(y, 1.0f / 2.2f);
    return static_cast<uint8_t>(clampf(y * 255.0f + 0.5f, 0.0f, 255.0f));
}

static void renderFrame(int W, int H, float t, std::vector<uint8_t>& rgb) {
    SceneState st = evalTimeline(t);
    Camera cam(st.camPos, st.camTarget, st.fovDeg, W, H);

    std::vector<Vec3> hdr(W * H);
    std::vector<int> matBuf(W * H, 0);

    #pragma omp parallel for schedule(dynamic, 16)
    for (int y = 0; y < H; ++y) {
        float v = (y + 0.5f) / float(H);
        for (int x = 0; x < W; ++x) {
            float u = (x + 0.5f) / float(W);
            Vec3 rd = cam.rayDir(x + 0.5f, y + 0.5f);
            Hit hit;
            Vec3 col;
            if (traceScene(cam.pos, rd, st, hit)) {
                col = shadeHit(hit, rd, st) + evalWaveVisuals(cam.pos, rd, hit.t, st);
                matBuf[y * W + x] = int(hit.mat);
            } else {
                col = studioBackdrop(u, v) + evalWaveVisuals(cam.pos, rd, 18.0f, st);
                matBuf[y * W + x] = 0;
            }
            hdr[y * W + x] = col;
        }
    }

    #pragma omp parallel for schedule(dynamic, 16)
    for (int y = 0; y < H; ++y) {
        for (int x = 0; x < W; ++x) {
            int idx = y * W + x;
            int m0 = matBuf[idx];
            bool edge = (x > 0 && matBuf[idx - 1] != m0) ||
                        (x + 1 < W && matBuf[idx + 1] != m0) ||
                        (y > 0 && matBuf[idx - W] != m0) ||
                        (y + 1 < H && matBuf[idx + W] != m0);
            Vec3 col = hdr[idx];
            if (edge) {
                static const float ox[3] = {0.25f, 0.75f, 0.25f};
                static const float oy[3] = {0.25f, 0.25f, 0.75f};
                Vec3 acc = col;
                for (int s = 0; s < 3; ++s) {
                    float px = x + ox[s], py = y + oy[s];
                    Vec3 rd = cam.rayDir(px, py);
                    Hit hit;
                    Vec3 c;
                    if (traceScene(cam.pos, rd, st, hit)) {
                        c = shadeHit(hit, rd, st) + evalWaveVisuals(cam.pos, rd, hit.t, st);
                    } else {
                        c = studioBackdrop(px / float(W), py / float(H)) + evalWaveVisuals(cam.pos, rd, 18.0f, st);
                    }
                    acc = acc + c;
                }
                col = acc * 0.25f;
            }
            if (st.outroDim > 0.001f) col = col * (1.0f - 0.80f * st.outroDim);
            rgb[idx * 3 + 0] = toSRGB(col.x);
            rgb[idx * 3 + 1] = toSRGB(col.y);
            rgb[idx * 3 + 2] = toSRGB(col.z);
        }
    }
}

static void printAnchors(int W, int H, float t) {
    SceneState st = evalTimeline(t);
    Camera cam(st.camPos, st.camTarget, st.fovDeg, W, H);
    struct Anchor { const char* name; Vec3 pt; };
    Anchor list[] = {
        {"L1",     Vec3(-1.05f, BOARD_HY + 0.08f, 0.0f)},
        {"L3",     Vec3( 1.55f, L3_Y, 0.0f)},
        {"STUB",   Vec3( 0.27f, -0.38f, 0.0f)},
        {"STUB_T", Vec3( 0.27f, STUB_TOP, 0.0f)},
        {"STUB_B", Vec3( 0.27f, -BOARD_HY, 0.0f)},
        {"RESID",  Vec3( 0.27f, MAX_DRILL + 0.11f, 0.0f)},
        {"DRILL",  Vec3( 0.00f, std::min(-1.55f, st.drillTipY - 0.70f), 0.0f)},
        {"GND",    Vec3(GND_VX, LAYER_Y[1], GND_VZ)},
        {"VIA_T",  Vec3( 0.00f, BOARD_HY + 0.10f, 0.0f)},
        {"BOARD_L",Vec3(-BOARD_HX, 0.0f, 0.0f)},
        {"BOARD_R",Vec3( BOARD_HX, 0.0f, 0.0f)},
    };
    std::printf("{\"t\":%.3f,\"drilledUpToY\":%.4f,\"drillTipY\":%.4f,\"reflectAmp\":%.4f,\"cleanBoost\":%.4f,\"pts\":{",
                t, st.drilledUpToY, st.drillTipY, st.reflectAmp, st.cleanBoost);
    for (int i = 0; i < 11; ++i) {
        float x = -1, y = -1;
        cam.project(list[i].pt, x, y);
        std::printf("%s\"%s\":[%.1f,%.1f]", i ? "," : "", list[i].name, x, y);
    }
    std::printf("}}\n");
}

int main(int argc, char** argv) {
    int W = 1080, H = 1920;
    if (argc >= 4 && std::strcmp(argv[1], "--keyframe") == 0) {
        float t = std::atof(argv[2]);
        const char* outPath = argv[3];
        if (argc >= 6) { W = std::atoi(argv[4]); H = std::atoi(argv[5]); }
        std::vector<uint8_t> rgb(W * H * 3);
        renderFrame(W, H, t, rgb);
        FILE* f = std::fopen(outPath, "wb");
        std::fprintf(f, "P6\n%d %d\n255\n", W, H);
        std::fwrite(rgb.data(), 1, rgb.size(), f);
        std::fclose(f);
        printAnchors(W, H, t);
        return 0;
    }
    if (argc >= 4 && std::strcmp(argv[1], "--anchors") == 0) {
        int fps = std::atoi(argv[2]);
        int nFrames = std::atoi(argv[3]);
        if (argc >= 6) { W = std::atoi(argv[4]); H = std::atoi(argv[5]); }
        for (int f = 0; f < nFrames; ++f) printAnchors(W, H, float(f) / float(fps));
        return 0;
    }
    if (argc >= 4 && std::strcmp(argv[1], "--stream") == 0) {
        int fps = std::atoi(argv[2]);
        int startF = std::atoi(argv[3]);
        int endF = (argc >= 5) ? std::atoi(argv[4]) : startF + 1;
        if (argc >= 7) { W = std::atoi(argv[5]); H = std::atoi(argv[6]); }
        std::vector<uint8_t> rgb(W * H * 3);
        for (int f = startF; f < endF; ++f) {
            renderFrame(W, H, float(f) / float(fps), rgb);
            std::fwrite(rgb.data(), 1, rgb.size(), stdout);
        }
        return 0;
    }
    return 1;
}
