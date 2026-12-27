// ============================================================================
// SMTInsider SerDes Channel & Touchstone (.s2p/.s4p) — Native 1920x1080 C++17+OpenMP
// Ultra-Fast Razor-Sharp PBR SDF 3D SerDes Link & CNC Backdrill Physics Lab (v2)
// Exact Lipschitz-safe AABB pruning -> ZERO clipped bars, rich ACES materials,
// exposed cross-section vias/stubs on ALL modes, adaptive 4x RGSS + unsharp!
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
static constexpr float PI = 3.14159265358979323846f;

struct Vec3 {
    float x, y, z;
    inline Vec3 operator+(const Vec3& b) const { return {x + b.x, y + b.y, z + b.z}; }
    inline Vec3 operator-(const Vec3& b) const { return {x - b.x, y - b.y, z - b.z}; }
    inline Vec3 operator*(float s) const { return {x * s, y * s, z * s}; }
    inline Vec3 operator*(const Vec3& b) const { return {x * b.x, y * b.y, z * b.z}; }
    inline Vec3 operator-() const { return {-x, -y, -z}; }
};

inline float dot(const Vec3& a, const Vec3& b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
inline Vec3 cross(const Vec3& a, const Vec3& b) {
    return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}
inline float vlen(const Vec3& a) { return std::sqrt(dot(a, a)); }
inline Vec3 norm(const Vec3& a) {
    float l = vlen(a);
    return l > 1e-7f ? a * (1.0f / l) : Vec3{0, 1, 0};
}
inline float clampf(float x, float a, float b) { return x < a ? a : (x > b ? b : x); }
inline float lerpf(float a, float b, float t) { return a + (b - a) * t; }
inline Vec3 lerpv(const Vec3& a, const Vec3& b, float t) { return a + (b - a) * t; }
inline float smoothstep(float a, float b, float x) {
    float t = clampf((x - a) / (b - a), 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

inline float sdBox(const Vec3& p, const Vec3& b) {
    Vec3 q = {std::fabs(p.x) - b.x, std::fabs(p.y) - b.y, std::fabs(p.z) - b.z};
    float ox = std::max(q.x, 0.0f), oy = std::max(q.y, 0.0f), oz = std::max(q.z, 0.0f);
    return std::sqrt(ox * ox + oy * oy + oz * oz) + std::min(std::max(q.x, std::max(q.y, q.z)), 0.0f);
}

inline float sdRoundBox(const Vec3& p, const Vec3& b, float r) {
    return sdBox(p, {b.x - r, b.y - r, b.z - r}) - r;
}

inline float sdCylY(const Vec3& p, float r, float hh) {
    float dx = std::sqrt(p.x * p.x + p.z * p.z) - r;
    float dy = std::fabs(p.y) - hh;
    float ox = std::max(dx, 0.0f), oy = std::max(dy, 0.0f);
    return std::min(std::max(dx, dy), 0.0f) + std::sqrt(ox * ox + oy * oy);
}

inline float sdTorusXZ(const Vec3& p, float R, float r) {
    float qx = std::sqrt(p.x * p.x + p.z * p.z) - R;
    return std::sqrt(qx * qx + p.y * p.y) - r;
}

inline bool intersectAABB(const Vec3& ro, const Vec3& invRd, const Vec3& bmin, const Vec3& bmax, float& tMin, float& tMax) {
    float tx1 = (bmin.x - ro.x) * invRd.x, tx2 = (bmax.x - ro.x) * invRd.x;
    tMin = std::min(tx1, tx2); tMax = std::max(tx1, tx2);
    float ty1 = (bmin.y - ro.y) * invRd.y, ty2 = (bmax.y - ro.y) * invRd.y;
    tMin = std::max(tMin, std::min(ty1, ty2)); tMax = std::min(tMax, std::max(ty1, ty2));
    float tz1 = (bmin.z - ro.z) * invRd.z, tz2 = (bmax.z - ro.z) * invRd.z;
    tMin = std::max(tMin, std::min(tz1, tz2)); tMax = std::min(tMax, std::max(tz1, tz2));
    return tMax >= std::max(tMin, 0.0f);
}

enum MatID {
    MAT_NONE = 0,
    MAT_FR4_TEAL = 1,
    MAT_TACHYON_BLUE = 2,
    MAT_FR4_OLIVE = 3,
    MAT_COPPER = 4,
    MAT_GOLD = 5,
    MAT_IC_EPOXY = 6,
    MAT_IC_LID = 7,
    MAT_CONNECTOR = 8,
    MAT_STUB_RED = 9,
    MAT_WAVE_EMERALD = 10,
    MAT_WAVE_AMBER = 11,
    MAT_WAVE_RED = 12,
    MAT_DRILL_STEEL = 13,
    MAT_DRILL_SPARK = 14,
    MAT_DIVIDER = 15,
};

struct Hit {
    float d;
    int mat;
};

inline void addObj(Hit& h, float d, int mat) {
    if (d < h.d) { h.d = d; h.mat = mat; }
}

struct SceneCfg {
    int mode;
    float t;
    float drillProg;
    float drillY;
    bool showDrill;
    float passBlend;
};

// ============================================================================
// Mode 0/1/2: Single End-to-End Cutaway SerDes Link (Lipschitz-Safe Bounds!)
// ============================================================================
static inline void evalSingleLink(const Vec3& p, const SceneCfg& cfg, Hit& h) {
    const float topY = 0.34f;
    const float botY = -0.34f;
    const float gndY = 0.08f;
    const float vx[2] = {-1.62f, 1.62f};
    const float vz[2] = {-0.26f, 0.34f};
    const float stubCutY = lerpf(botY - 0.02f, gndY - 0.10f, cfg.drillProg);

    // 1. Cutaway PCB Substrate (front cutaway plane cleanly at z = +0.34!)
    float dSub = sdBox(p - Vec3{0.0f, 0.0f, -0.58f}, {4.15f, 0.34f, 0.92f});
    float dWingL = sdBox(p - Vec3{-3.30f, 0.0f, 0.64f}, {0.85f, 0.34f, 0.32f});
    float dWingR = sdBox(p - Vec3{ 3.30f, 0.0f, 0.64f}, {0.85f, 0.34f, 0.32f});
    dSub = std::min(dSub, std::min(dWingL, dWingR));

    // Counter-bored backdrill cavities from bottom
    if (cfg.drillProg > 0.01f) {
        float cavH = (stubCutY - botY) * 0.5f;
        float cavYc = botY + cavH;
        for (int iv = 0; iv < 2; ++iv) {
            for (int iz = 0; iz < 2; ++iz) {
                float dCav = sdCylY(p - Vec3{vx[iv], cavYc, vz[iz]}, 0.165f, cavH + 0.02f);
                dSub = std::max(dSub, -dCav);
            }
        }
    }
    addObj(h, dSub, MAT_FR4_TEAL);

    // 2. Internal Reference Copper Ground Plane (exposed along cutaway at y = gndY)
    {
        float dGndBound = sdBox(p - Vec3{0.0f, gndY, -0.58f}, {4.18f, 0.045f, 0.94f});
        if (dGndBound < h.d) {
            float dGnd = sdBox(p - Vec3{0.0f, gndY, -0.58f}, {4.16f, 0.028f, 0.93f});
            for (int iv = 0; iv < 2; ++iv) {
                for (int iz = 0; iz < 2; ++iz) {
                    dGnd = std::max(dGnd, -sdCylY(p - Vec3{vx[iv], gndY, vz[iz]}, 0.21f, 0.06f));
                }
            }
            addObj(h, dGnd, MAT_COPPER);
        }
    }

    // 3. TX & RX SerDes BGA Packages (bounded safely!)
    {
        Vec3 mp = {std::fabs(p.x) - 3.30f, p.y - (topY + 0.18f), p.z + 0.12f};
        if (sdBox(mp, {0.72f, 0.24f, 0.95f}) < h.d) {
            for (int side = -1; side <= 1; side += 2) {
                float xc = side * 3.30f;
                addObj(h, sdRoundBox(p - Vec3{xc, topY + 0.16f, -0.10f}, {0.62f, 0.15f, 0.84f}, 0.03f), MAT_IC_EPOXY);
                addObj(h, sdRoundBox(p - Vec3{xc, topY + 0.325f, -0.10f}, {0.46f, 0.035f, 0.64f}, 0.015f), MAT_IC_LID);
                addObj(h, sdCylY(p - Vec3{xc - side * 0.34f, topY + 0.365f, 0.42f}, 0.055f, 0.012f), MAT_GOLD);
                for (int ib = -2; ib <= 2; ++ib) {
                    addObj(h, vlen(p - Vec3{xc + ib * 0.20f, topY + 0.025f, 0.64f}) - 0.042f, MAT_IC_LID);
                }
            }
        }
    }

    // 4. Mid-Channel High-Speed CEM Connector
    {
        if (sdBox(p - Vec3{0.0f, topY + 0.24f, 0.0f}, {0.36f, 0.28f, 0.86f}) < h.d) {
            float dConn = sdRoundBox(p - Vec3{0.0f, topY + 0.23f, -0.02f}, {0.26f, 0.23f, 0.78f}, 0.025f);
            dConn = std::max(dConn, -sdBox(p - Vec3{0.0f, topY + 0.38f, -0.02f}, {0.10f, 0.12f, 0.62f}));
            addObj(h, dConn, MAT_CONNECTOR);
            float dP1 = sdBox(p - Vec3{0.0f, topY + 0.31f, vz[0]}, {0.06f, 0.10f, 0.06f});
            float dP2 = sdBox(p - Vec3{0.0f, topY + 0.31f, vz[1]}, {0.06f, 0.10f, 0.06f});
            addObj(h, std::min(dP1, dP2), MAT_GOLD);
        }
    }

    // 5. Differential Pair Traces (D- copper z=-0.26, D+ gold z=+0.34)
    {
        if (sdBox(p - Vec3{0.0f, topY + 0.024f, 0.04f}, {2.82f, 0.05f, 0.42f}) < h.d) {
            addObj(h, sdBox(p - Vec3{0.0f, topY + 0.024f, vz[0]}, {2.75f, 0.024f, 0.062f}), MAT_COPPER);
            addObj(h, sdBox(p - Vec3{0.0f, topY + 0.024f, vz[1]}, {2.75f, 0.024f, 0.062f}), MAT_GOLD);
        }
    }

    // 6. Transition Via Barrels + Hanging Crimson 80 mil Stubs + Reflection Rings (Lipschitz-safe bound!)
    {
        float dViaZone = sdBox(p - Vec3{0.0f, 0.0f, 0.05f}, {2.45f, 0.45f, 1.05f});
        if (dViaZone < h.d) {
            float activeBot = gndY - 0.06f;
            float activeH = (topY - activeBot) * 0.5f;
            float activeYc = activeBot + activeH;
            float stubBot = std::max(botY - 0.01f, stubCutY);
            float stubLen = activeBot - stubBot;

            for (int iv = 0; iv < 2; ++iv) {
                for (int iz = 0; iz < 2; ++iz) {
                    Vec3 vp = p - Vec3{vx[iv], 0.0f, vz[iz]};
                    addObj(h, sdCylY(vp - Vec3{0.0f, topY + 0.026f, 0.0f}, 0.145f, 0.024f), MAT_GOLD);
                    addObj(h, sdCylY(vp - Vec3{0.0f, activeYc, 0.0f}, 0.092f, activeH), MAT_COPPER);

                    if (stubLen > 0.018f) {
                        float sh = stubLen * 0.5f;
                        int smat = (stubLen > 0.09f) ? MAT_STUB_RED : MAT_COPPER;
                        float rad = (stubLen > 0.09f) ? 0.104f : 0.092f;
                        addObj(h, sdCylY(vp - Vec3{0.0f, stubBot + sh, 0.0f}, rad, sh), smat);
                    }

                    if (cfg.passBlend < 0.85f && iz == 1) {
                        float pulseScale = 1.0f - cfg.passBlend;
                        for (int ir = 0; ir < 3; ++ir) {
                            float ph = std::fmod(cfg.t * 1.15f + ir * 0.333f, 1.0f);
                            float radR = lerpf(0.15f, 0.62f, ph);
                            float ry = lerpf(-0.18f, -0.30f, ph);
                            float thick = (0.025f - 0.010f * ph) * pulseScale;
                            if (thick > 0.005f) {
                                addObj(h, sdTorusXZ(vp - Vec3{0.0f, ry, 0.0f}, radR, thick),
                                       (ir == 1) ? MAT_WAVE_AMBER : MAT_WAVE_RED);
                            }
                        }
                    }
                }
            }
        }
    }

    // 7. Precision Tungsten-Carbide CNC Backdrill Spindles (Act 2) — Lipschitz-safe scaled flute!
    if (cfg.showDrill) {
        float dDrillZone = sdBox(p - Vec3{0.0f, cfg.drillY - 0.72f, vz[1]}, {1.95f, 0.90f, 0.28f});
        if (dDrillZone < h.d) {
            for (int iv = 0; iv < 2; ++iv) {
                Vec3 dp = p - Vec3{vx[iv], 0.0f, vz[1]};
                float tipY = cfg.drillY;
                float shankH = 0.72f;
                float dBit = sdCylY(dp - Vec3{0.0f, tipY - shankH - 0.08f, 0.0f}, 0.135f, shankH);
                // Smooth spiral flute (Lipschitz factor 0.72 -> crisp machined tungsten carbide!)
                float flute = 0.015f * std::sin(dp.y * 24.0f + cfg.t * 24.0f + std::atan2(dp.z, dp.x) * 2.0f);
                float dCon = sdCylY(dp - Vec3{0.0f, tipY - 0.04f, 0.0f},
                                    clampf(0.135f * (1.0f - (dp.y - (tipY - 0.08f)) * 9.5f), 0.015f, 0.135f), 0.045f);
                addObj(h, std::min((dBit + flute) * 0.72f, dCon * 0.85f), MAT_DRILL_STEEL);

                if (tipY > botY - 0.02f && cfg.drillProg > 0.02f && cfg.drillProg < 0.98f) {
                    addObj(h, sdTorusXZ(dp - Vec3{0.0f, tipY + 0.01f, 0.0f},
                                        0.155f + 0.02f * std::sin(cfg.t * 36.0f), 0.026f), MAT_DRILL_SPARK);
                }
            }
        }
    }

    // 8. 3D Traveling Differential Signal Envelope Bars (EXACT Lipschitz-safe zone bound -> ZERO clipping!)
    {
        float dWaveZone = sdBox(p - Vec3{0.0f, topY + 0.54f, 0.04f}, {2.65f, 0.54f, 0.42f});
        if (dWaveZone < h.d) {
            const int NB = 20;
            for (int i = 0; i < NB; ++i) {
                float u = (float)i / (float)(NB - 1);
                float bx = lerpf(-2.45f, 2.45f, u);
                if (std::fabs(bx) < 0.34f) continue;

                float failEnv = lerpf(0.95f, 0.18f, smoothstep(0.18f, 0.88f, u));
                float passEnv = lerpf(1.00f, 0.74f, u);
                float env = lerpf(failEnv, passEnv, cfg.passBlend);
                float wave = 0.56f + 0.44f * std::sin(u * PI * 4.5f - cfg.t * 5.2f);
                float bh = std::max(0.06f, 0.44f * env * wave);

                float dBar = sdRoundBox(p - Vec3{bx, topY + 0.06f + bh, 0.04f}, {0.072f, bh, 0.062f}, 0.015f);
                int bmat = (cfg.passBlend > 0.65f) ? MAT_WAVE_EMERALD : ((u > 0.42f) ? MAT_WAVE_RED : MAT_WAVE_AMBER);
                addObj(h, dBar, bmat);
            }

            if (cfg.passBlend < 0.80f) {
                float ur = std::fmod(cfg.t * 0.65f, 1.0f);
                float rx = lerpf(1.62f, -2.55f, ur);
                float ry = topY + 0.28f + 0.16f * std::sin(ur * PI * 3.0f);
                addObj(h, vlen(p - Vec3{rx, ry, 0.34f}) - (0.085f * (1.0f - cfg.passBlend * 0.7f)), MAT_WAVE_AMBER);
            }
        }
    }
}

// ============================================================================
// Mode 3 (Act 3): Side-by-Side 100G PAM4 Shoot-Out (BOTH boards cleanly cut away at z = +0.34!)
// ============================================================================
static inline void evalDual100G(const Vec3& p, const SceneCfg& cfg, Hit& h) {
    // Sleek central brushed divider rail
    addObj(h, sdRoundBox(p - Vec3{0.0f, 0.04f, -0.15f}, {0.055f, 0.44f, 1.62f}, 0.015f), MAT_DIVIDER);

    const float topY = 0.34f;
    const float gndY = 0.08f;

    for (int side = 0; side < 2; ++side) {
        bool isRight = (side == 1);
        float cx = isRight ? 2.42f : -2.42f;
        Vec3 q = p - Vec3{cx, 0.0f, 0.0f};
        // Exact Lipschitz-safe per-board bounding box!
        if (sdBox(q - Vec3{0.0f, 0.20f, -0.25f}, {2.22f, 1.15f, 1.55f}) >= h.d) continue;

        // 1. Cutaway PCB Substrate — front face EXACTLY at z = +0.34 so vias & stubs are 100% EXPOSED!
        float dSub = sdBox(q - Vec3{0.0f, 0.0f, -0.58f}, {2.02f, 0.34f, 0.92f});
        if (isRight) {
            for (int iv = -1; iv <= 1; iv += 2) {
                dSub = std::max(dSub, -sdCylY(q - Vec3{iv * 0.72f, -0.18f, 0.34f}, 0.165f, 0.19f));
            }
        }
        addObj(h, dSub, isRight ? MAT_TACHYON_BLUE : MAT_FR4_OLIVE);

        // 2. Internal copper ground plane (exposed cleanly at cutaway z = +0.34)
        float dGnd = sdBox(q - Vec3{0.0f, gndY, -0.58f}, {2.03f, 0.026f, 0.93f});
        for (int iv = -1; iv <= 1; iv += 2) {
            dGnd = std::max(dGnd, -sdCylY(q - Vec3{iv * 0.72f, gndY, 0.34f}, 0.20f, 0.06f));
        }
        addObj(h, dGnd, MAT_COPPER);

        // 3. TX & RX 100G PAM4 BGAs (positioned cleanly behind front cutaway edge z <= +0.32!)
        for (int s = -1; s <= 1; s += 2) {
            float bx = s * 1.56f;
            addObj(h, sdRoundBox(q - Vec3{bx, topY + 0.15f, -0.34f}, {0.38f, 0.14f, 0.62f}, 0.025f), MAT_IC_EPOXY);
            addObj(h, sdRoundBox(q - Vec3{bx, topY + 0.305f, -0.34f}, {0.28f, 0.032f, 0.46f}, 0.012f), MAT_IC_LID);
        }

        // 4. Differential Traces (D- copper z=-0.20, D+ gold z=+0.34)
        addObj(h, sdBox(q - Vec3{0.0f, topY + 0.022f, -0.20f}, {1.36f, 0.022f, 0.055f}), MAT_COPPER);
        addObj(h, sdBox(q - Vec3{0.0f, topY + 0.022f,  0.34f}, {1.36f, 0.022f, 0.055f}), MAT_GOLD);

        // 5. Exposed Cutaway Via Pairs & Stubs at z = +0.34
        for (int iv = -1; iv <= 1; iv += 2) {
            Vec3 vp = q - Vec3{iv * 0.72f, 0.0f, 0.34f};
            addObj(h, sdCylY(vp - Vec3{0.0f, topY + 0.024f, 0.0f}, 0.135f, 0.022f), MAT_GOLD);
            addObj(h, sdCylY(vp - Vec3{0.0f, 0.18f, 0.0f}, 0.088f, 0.16f), MAT_COPPER);
            if (!isRight) {
                // LEFT: Glowing crimson 55 mil hanging stub + standing-wave rings!
                addObj(h, sdCylY(vp - Vec3{0.0f, -0.14f, 0.0f}, 0.102f, 0.19f), MAT_STUB_RED);
                for (int ir = 0; ir < 2; ++ir) {
                    float ph = std::fmod(cfg.t * 1.35f + ir * 0.5f, 1.0f);
                    float rr = lerpf(0.15f, 0.52f, ph);
                    addObj(h, sdTorusXZ(vp - Vec3{0.0f, -0.22f, 0.0f}, rr, 0.023f - 0.008f * ph),
                           (ir == 0) ? MAT_WAVE_RED : MAT_WAVE_AMBER);
                }
            } else {
                // RIGHT: Backdrilled micro-stub <= 8 mil (clean counterbore cavity below!)
                addObj(h, sdCylY(vp - Vec3{0.0f, 0.005f, 0.0f}, 0.088f, 0.032f), MAT_COPPER);
            }
        }

        // 6. Animated 100G PAM4 Signal Envelope Bars (EXACT Lipschitz-safe bound -> ZERO clipping!)
        if (sdBox(q - Vec3{0.0f, topY + 0.52f, 0.07f}, {1.35f, 0.52f, 0.24f}) < h.d) {
            const int NB = 12;
            for (int i = 0; i < NB; ++i) {
                float u = (float)i / (float)(NB - 1);
                float bx = lerpf(-1.10f, 1.10f, u);
                float env = isRight
                    ? lerpf(1.00f, 0.78f, u)
                    : lerpf(0.95f, 0.10f, smoothstep(0.08f, 0.70f, u));
                float wave = 0.55f + 0.45f * std::sin(u * PI * 4.0f - cfg.t * 6.0f);
                float bh = std::max(0.045f, 0.46f * env * wave);
                int bmat = isRight ? MAT_WAVE_EMERALD : ((u > 0.35f) ? MAT_WAVE_RED : MAT_WAVE_AMBER);
                addObj(h, sdRoundBox(q - Vec3{bx, topY + 0.06f + bh, 0.07f}, {0.062f, bh, 0.058f}, 0.014f), bmat);
            }
        }
    }
}

static inline Hit mapScene(const Vec3& p, const SceneCfg& cfg) {
    Hit h = {1e5f, MAT_NONE};
    if (cfg.mode == 3) evalDual100G(p, cfg, h);
    else evalSingleLink(p, cfg, h);
    return h;
}

static inline Vec3 calcNormal(const Vec3& p, const SceneCfg& cfg) {
    const float e = 0.0020f;
    float d0 = mapScene({p.x + e, p.y - e, p.z - e}, cfg).d;
    float d1 = mapScene({p.x - e, p.y - e, p.z + e}, cfg).d;
    float d2 = mapScene({p.x - e, p.y + e, p.z - e}, cfg).d;
    float d3 = mapScene({p.x + e, p.y + e, p.z + e}, cfg).d;
    return norm({d0 - d1 - d2 + d3, -d0 - d1 + d2 + d3, -d0 + d1 - d2 + d3});
}

static inline float softShadow(const Vec3& ro, const Vec3& rd, const SceneCfg& cfg) {
    float res = 1.0f;
    float t = 0.04f;
    for (int i = 0; i < 12; ++i) {
        float d = mapScene(ro + rd * t, cfg).d;
        if (d < 0.003f) return 0.24f;
        res = std::min(res, 6.5f * d / t);
        t += clampf(d, 0.035f, 0.42f);
        if (t > 4.2f) break;
    }
    return clampf(res, 0.24f, 1.0f);
}

static inline Vec3 shadeBackground(const Vec3& ro, const Vec3& rd) {
    Vec3 sky = lerpv({0.009f, 0.019f, 0.036f}, {0.003f, 0.007f, 0.016f}, clampf(rd.y * 2.2f + 0.45f, 0.0f, 1.0f));
    if (rd.y < -0.01f) {
        float tf = (-0.82f - ro.y) / rd.y;
        if (tf > 0.0f && tf < 45.0f) {
            Vec3 fp = ro + rd * tf;
            float gx = std::fabs(fp.x - std::round(fp.x * 1.25f) / 1.25f);
            float gz = std::fabs(fp.z - std::round(fp.z * 1.25f) / 1.25f);
            float line = (gx < 0.014f || gz < 0.014f) ? 1.0f : 0.0f;
            float fade = std::exp(-tf * 0.075f);
            Vec3 fl = {0.007f, 0.014f, 0.026f};
            Vec3 grid = {0.042f, 0.145f, 0.225f};
            return lerpv(sky, lerpv(fl, grid, line * 0.58f), fade);
        }
    }
    return sky;
}

static inline void getMaterial(int mat, const Vec3& p, Vec3& albedo, float& rough, float& metal, Vec3& emissive) {
    emissive = {0, 0, 0};
    rough = 0.38f;
    metal = 0.05f;
    switch (mat) {
        case MAT_FR4_TEAL:
            albedo = {0.052f, 0.225f, 0.205f}; rough = 0.40f; metal = 0.05f; break;
        case MAT_TACHYON_BLUE:
            albedo = {0.045f, 0.175f, 0.335f}; rough = 0.34f; metal = 0.08f; break;
        case MAT_FR4_OLIVE:
            albedo = {0.105f, 0.210f, 0.105f}; rough = 0.44f; metal = 0.04f; break;
        case MAT_COPPER: {
            float grain = 0.035f * std::sin(p.x * 42.0f);
            albedo = {0.82f + grain, 0.45f + grain * 0.5f, 0.23f}; rough = 0.22f; metal = 0.90f; break;
        }
        case MAT_GOLD:
            albedo = {0.95f, 0.74f, 0.22f}; rough = 0.19f; metal = 0.92f; break;
        case MAT_IC_EPOXY:
            albedo = {0.055f, 0.072f, 0.105f}; rough = 0.46f; metal = 0.15f; break;
        case MAT_IC_LID: {
            float br = 0.025f * std::sin(p.z * 55.0f);
            albedo = {0.54f + br, 0.60f + br, 0.68f + br}; rough = 0.23f; metal = 0.88f; break;
        }
        case MAT_CONNECTOR:
            albedo = {0.13f, 0.18f, 0.25f}; rough = 0.38f; metal = 0.35f; break;
        case MAT_STUB_RED:
            // Deep ruby red (NO pastel pink washout under ACES!)
            albedo = {0.14f, 0.01f, 0.02f}; rough = 0.24f; metal = 0.20f;
            emissive = {1.15f, 0.03f, 0.07f}; break;
        case MAT_WAVE_EMERALD:
            // Vivid studio emerald-cyan!
            albedo = {0.02f, 0.14f, 0.13f}; rough = 0.20f; metal = 0.10f;
            emissive = {0.03f, 0.96f, 0.72f}; break;
        case MAT_WAVE_AMBER:
            // Deep rich gold-amber!
            albedo = {0.16f, 0.08f, 0.01f}; rough = 0.22f; metal = 0.10f;
            emissive = {1.18f, 0.52f, 0.02f}; break;
        case MAT_WAVE_RED:
            // Vivid crimson-ruby!
            albedo = {0.14f, 0.01f, 0.02f}; rough = 0.22f; metal = 0.10f;
            emissive = {1.12f, 0.04f, 0.08f}; break;
        case MAT_DRILL_STEEL:
            // Machined dark gunmetal tungsten-carbide CNC bit!
            albedo = {0.28f, 0.33f, 0.40f}; rough = 0.18f; metal = 0.95f; break;
        case MAT_DRILL_SPARK:
            albedo = {0.15f, 0.28f, 0.35f}; rough = 0.10f; metal = 0.0f;
            emissive = {1.20f, 1.85f, 2.25f}; break;
        case MAT_DIVIDER:
            albedo = {0.38f, 0.45f, 0.54f}; rough = 0.26f; metal = 0.85f; break;
        default:
            albedo = {0.15f, 0.18f, 0.22f}; break;
    }
}

static inline Vec3 acesTone(const Vec3& x) {
    auto f = [](float v) {
        float n = v * (2.51f * v + 0.03f);
        float d = v * (2.43f * v + 0.59f) + 0.14f;
        return std::pow(clampf(n / d, 0.0f, 1.0f), 1.0f / 2.2f);
    };
    return {f(x.x), f(x.y), f(x.z)};
}

struct TraceRes {
    Vec3 col;
    float depth;
    int mat;
};

static inline TraceRes traceRay(const Vec3& ro, const Vec3& rd, const SceneCfg& cfg) {
    Vec3 bmin = (cfg.mode == 3) ? Vec3{-4.85f, -0.75f, -1.75f} : Vec3{-4.45f, -1.85f, -1.75f};
    Vec3 bmax = (cfg.mode == 3) ? Vec3{ 4.85f,  1.55f,  1.45f} : Vec3{ 4.45f,  1.55f,  1.45f};
    Vec3 invRd = {1.0f / (std::fabs(rd.x) > 1e-6f ? rd.x : 1e-6f),
                  1.0f / (std::fabs(rd.y) > 1e-6f ? rd.y : 1e-6f),
                  1.0f / (std::fabs(rd.z) > 1e-6f ? rd.z : 1e-6f)};
    float t0, t1;
    if (!intersectAABB(ro, invRd, bmin, bmax, t0, t1)) {
        return {shadeBackground(ro, rd), 99.0f, MAT_NONE};
    }

    float t = std::max(0.05f, t0);
    int hitMat = MAT_NONE;
    for (int i = 0; i < 68; ++i) {
        Vec3 p = ro + rd * t;
        Hit h = mapScene(p, cfg);
        if (h.d < 0.0018f) {
            hitMat = h.mat;
            break;
        }
        t += h.d;
        if (t > t1 + 0.05f) break;
    }

    if (hitMat == MAT_NONE) {
        return {shadeBackground(ro, rd), 99.0f, MAT_NONE};
    }

    Vec3 p = ro + rd * t;
    Vec3 n = calcNormal(p, cfg);
    Vec3 v = -rd;

    Vec3 albedo, emissive;
    float rough, metal;
    getMaterial(hitMat, p, albedo, rough, metal, emissive);

    Vec3 lKey = norm({0.58f, 0.85f, 0.62f});
    Vec3 lRim = norm({-0.72f, 0.48f, -0.55f});
    float ndl = std::max(0.0f, dot(n, lKey));

    float sh = 1.0f;
    if (ndl > 0.02f && emissive.x + emissive.y + emissive.z < 0.1f) {
        sh = softShadow(p + n * 0.012f, lKey, cfg);
    }

    Vec3 hKey = norm(lKey + v);
    float specPow = lerpf(85.0f, 16.0f, rough);
    float spec = std::pow(std::max(0.0f, dot(n, hKey)), specPow) * lerpf(0.35f, 1.40f, metal);
    float rim = std::pow(1.0f - std::max(0.0f, dot(n, v)), 3.2f) * 0.40f;
    float ndRim = std::max(0.0f, dot(n, lRim));

    Vec3 amb = lerpv({0.06f, 0.09f, 0.14f}, {0.20f, 0.25f, 0.34f}, n.y * 0.5f + 0.5f);
    Vec3 specTint = lerpv({1.0f, 1.0f, 1.0f}, albedo, metal);

    Vec3 col = albedo * (amb + Vec3{1.18f, 1.15f, 1.10f} * (ndl * sh) + Vec3{0.26f, 0.45f, 0.65f} * (ndRim * 0.55f))
             + specTint * (spec * sh)
             + Vec3{0.16f, 0.52f, 0.70f} * rim
             + emissive;

    float fog = 1.0f - std::exp(-t * 0.014f);
    col = lerpv(col, {0.008f, 0.016f, 0.032f}, fog * 0.22f);
    return {col, t, hitMat};
}

static void renderFrameBuf(const SceneCfg& cfg, const Vec3& camPos, const Vec3& camTgt, float fovDeg,
                           std::vector<uint8_t>& outRGB) {
    Vec3 fwd = norm(camTgt - camPos);
    Vec3 right = norm(cross(fwd, {0, 1, 0}));
    Vec3 up = cross(right, fwd);
    float tanHalf = std::tan(fovDeg * 0.5f * PI / 180.0f);
    float aspect = (float)W / (float)H;

    std::vector<Vec3> linCol(W * H);
    std::vector<float> depthBuf(W * H);
    std::vector<int> matBuf(W * H);

    #pragma omp parallel for schedule(dynamic, 16)
    for (int y = 0; y < H; ++y) {
        float ny = (1.0f - 2.0f * ((y + 0.5f) / (float)H)) * tanHalf;
        for (int x = 0; x < W; ++x) {
            float nx = (2.0f * ((x + 0.5f) / (float)W) - 1.0f) * aspect * tanHalf;
            Vec3 rd = norm(fwd + right * nx + up * ny);
            TraceRes tr = traceRay(camPos, rd, cfg);
            int idx = y * W + x;
            linCol[idx] = tr.col;
            depthBuf[idx] = tr.depth;
            matBuf[idx] = tr.mat;
        }
    }

    static const float rgss[4][2] = {{-0.375f, -0.125f}, {0.125f, -0.375f}, {0.375f, 0.125f}, {-0.125f, 0.375f}};
    std::vector<Vec3> aaCol = linCol;

    #pragma omp parallel for schedule(dynamic, 16)
    for (int y = 1; y < H - 1; ++y) {
        for (int x = 1; x < W - 1; ++x) {
            int idx = y * W + x;
            int m0 = matBuf[idx];
            float d0 = depthBuf[idx];
            bool edge = (matBuf[idx - 1] != m0 || matBuf[idx + 1] != m0 ||
                         matBuf[idx - W] != m0 || matBuf[idx + W] != m0 ||
                         std::fabs(depthBuf[idx - 1] - d0) > 0.14f ||
                         std::fabs(depthBuf[idx + 1] - d0) > 0.14f ||
                         std::fabs(depthBuf[idx - W] - d0) > 0.14f ||
                         std::fabs(depthBuf[idx + W] - d0) > 0.14f);
            if (!edge) continue;
            Vec3 acc = {0, 0, 0};
            for (int s = 0; s < 4; ++s) {
                float sx = (float)x + 0.5f + rgss[s][0];
                float sy = (float)y + 0.5f + rgss[s][1];
                float nx = (2.0f * (sx / (float)W) - 1.0f) * aspect * tanHalf;
                float ny = (1.0f - 2.0f * (sy / (float)H)) * tanHalf;
                Vec3 rd = norm(fwd + right * nx + up * ny);
                acc = acc + traceRay(camPos, rd, cfg).col;
            }
            aaCol[idx] = acc * 0.25f;
        }
    }

    std::vector<Vec3> srgb(W * H);
    #pragma omp parallel for schedule(static)
    for (int i = 0; i < W * H; ++i) srgb[i] = acesTone(aaCol[i]);

    outRGB.resize(W * H * 3);
    #pragma omp parallel for schedule(static)
    for (int y = 0; y < H; ++y) {
        for (int x = 0; x < W; ++x) {
            int idx = y * W + x;
            Vec3 c = srgb[idx];
            if (x > 0 && x < W - 1 && y > 0 && y < H - 1) {
                Vec3 avg = (srgb[idx - 1] + srgb[idx + 1] + srgb[idx - W] + srgb[idx + W]) * 0.25f;
                c = c + (c - avg) * 0.24f;
            }
            outRGB[idx * 3 + 0] = (uint8_t)clampf(c.x * 255.0f + 0.5f, 0.0f, 255.0f);
            outRGB[idx * 3 + 1] = (uint8_t)clampf(c.y * 255.0f + 0.5f, 0.0f, 255.0f);
            outRGB[idx * 3 + 2] = (uint8_t)clampf(c.z * 255.0f + 0.5f, 0.0f, 255.0f);
        }
    }
}

static void savePPM(const std::string& path, const std::vector<uint8_t>& rgb) {
    FILE* f = std::fopen(path.c_str(), "wb");
    std::fprintf(f, "P6\n%d %d\n255\n", W, H);
    std::fwrite(rgb.data(), 1, rgb.size(), f);
    std::fclose(f);
}

static void setupShot(const std::string& mode, int frame, int total, SceneCfg& cfg, Vec3& camPos, Vec3& camTgt, float& fov) {
    float u = (total > 1) ? (float)frame / (float)(total - 1) : 0.0f;
    cfg = {0, frame / 30.0f, 0.0f, -1.6f, false, 0.0f};
    fov = 33.0f;

    if (mode == "scene1") {
        cfg.mode = 0;
        cfg.passBlend = 0.0f;
        float ang = lerpf(-0.24f, 0.22f, u);
        float rad = lerpf(8.8f, 8.2f, u);
        camPos = {std::sin(ang) * rad, lerpf(2.80f, 2.30f, u), std::cos(ang) * rad};
        camTgt = {0.0f, 0.05f, -0.05f};
    } else if (mode == "scene4") {
        if (frame < 360) {
            float lu = frame / 359.0f;
            cfg.mode = 1;
            cfg.passBlend = 0.0f;
            float ang = lerpf(-0.26f, 0.24f, lu);
            camPos = {std::sin(ang) * 6.95f, lerpf(1.65f, 1.32f, lu), std::cos(ang) * 6.95f};
            camTgt = {0.0f, 0.02f, 0.05f};
            fov = 31.0f;
        } else if (frame < 720) {
            float lu = (frame - 360) / 359.0f;
            cfg.mode = 2;
            cfg.showDrill = (lu < 0.56f);
            if (lu < 0.06f) {
                cfg.drillY = -1.05f;
                cfg.drillProg = 0.0f;
                cfg.passBlend = 0.0f;
            } else if (lu < 0.34f) {
                float du = (lu - 0.06f) / 0.28f;
                float easeD = du * du * (3.0f - 2.0f * du);
                cfg.drillY = lerpf(-0.55f, -0.02f, easeD);
                cfg.drillProg = clampf((cfg.drillY - (-0.34f)) / 0.32f, 0.0f, 1.0f);
                cfg.passBlend = clampf(cfg.drillProg * 0.45f, 0.0f, 0.45f);
            } else if (lu < 0.55f) {
                float ru = (lu - 0.34f) / 0.21f;
                cfg.drillY = lerpf(-0.02f, -1.35f, ru * ru);
                cfg.drillProg = 1.0f;
                cfg.passBlend = lerpf(0.45f, 1.0f, clampf(ru * 1.8f, 0.0f, 1.0f));
            } else {
                cfg.drillY = -1.50f;
                cfg.drillProg = 1.0f;
                cfg.passBlend = 1.0f;
            }
            float ang = lerpf(0.22f, -0.20f, lu);
            camPos = {std::sin(ang) * 7.05f, lerpf(1.42f, 2.02f, lu), std::cos(ang) * 7.05f};
            camTgt = {0.0f, 0.02f, 0.05f};
            fov = 31.5f;
        } else {
            float lu = (frame - 720) / 449.0f;
            cfg.mode = 3;
            float ang = lerpf(-0.16f, 0.16f, lu);
            camPos = {std::sin(ang) * 9.40f, lerpf(2.75f, 2.30f, lu), std::cos(ang) * 9.40f};
            camTgt = {0.0f, 0.06f, -0.05f};
            fov = 32.0f;
        }
    }
}

int main(int argc, char** argv) {
    if (argc < 3) {
        std::fprintf(stderr, "Usage: %s preview <dir> | scene1 <N> [start end] | scene4 <N> [start end]\n", argv[0]);
        return 1;
    }
    std::string mode = argv[1];
    std::vector<uint8_t> rgb;

    if (mode == "preview") {
        std::string dir = argv[2];
        struct Shot { const char* name; std::string m; int f; int n; };
        Shot shots[] = {
            {"app_vp_3d.ppm", "scene1", 95, 234},
            {"s1_hook.ppm",   "scene1", 110, 234},
            {"act1_stub.ppm", "scene4", 160, 1170},
            {"act2_drill.ppm","scene4", 445, 1170},
            {"act2_pass.ppm", "scene4", 630, 1170},
            {"act3_100g.ppm", "scene4", 940, 1170},
        };
        for (const auto& s : shots) {
            double t0 = omp_get_wtime();
            SceneCfg cfg; Vec3 cp, ct; float fov;
            setupShot(s.m, s.f, s.n, cfg, cp, ct, fov);
            renderFrameBuf(cfg, cp, ct, fov, rgb);
            savePPM(dir + "/" + s.name, rgb);
            std::fprintf(stderr, "[preview] %s rendered in %.2fs\n", s.name, omp_get_wtime() - t0);
        }
        return 0;
    }

    int total = std::atoi(argv[2]);
    int fStart = (argc >= 4) ? std::atoi(argv[3]) : 0;
    int fEnd = (argc >= 5) ? std::atoi(argv[4]) : total;

    for (int f = fStart; f < fEnd; ++f) {
        SceneCfg cfg; Vec3 cp, ct; float fov;
        setupShot(mode, f, total, cfg, cp, ct, fov);
        renderFrameBuf(cfg, cp, ct, fov, rgb);
        std::fwrite(rgb.data(), 1, rgb.size(), stdout);
        if ((f - fStart + 1) % 30 == 0 || f + 1 == fEnd) {
            std::fprintf(stderr, "[%s] frame %d/%d\n", mode.c_str(), f + 1, fEnd);
            std::fflush(stderr);
        }
    }
    return 0;
}
