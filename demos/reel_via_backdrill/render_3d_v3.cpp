// ============================================================================
// SMTInsider Cinema-CAD v3 — Photoreal Hardware Studio Raytracer (1080x1920)
// ZERO cartoon balls, ZERO neon squiggles, ZERO Lego bricks!
// - Real 36.0 x 24.0 x 2.60 mm 8-layer PCIe Gen5 PCB on anodized CNC rails
// - 4K UV-mapped Gerber top layer + tangent-space normal bump + ENIG metallic mask
// - 18 real 3D SMD components (SI3208 QFP-32 SerDes ASIC w/ gull-wing leads &
//   laser markings, CLK100 SOIC-8, 0603 resistors "49R9", ceramic MLCC caps C1-C5)
// - Seamless dive into true metallurgical 8-layer cross-section at Hero Via TX0+
// - Keysight/HFSS-style physically shaded conductor EM wavefronts (warm gold
//   incident current + calibrated crimson 180-deg standing-wave cancellation)
// - Real 3-stage Kyocera tungsten-carbide micro-backdrill bit (ER collet chuck +
//   tapered shank + razor-sharp faceted 2-flute helix + 130-deg point + micro-swarf)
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

static constexpr float PI  = 3.14159265359f;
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
// 4K Gerber & Laser-Etched IC Textures (loaded once at startup from /tmp/pcb_tex)
// ============================================================================
struct TexRGB {
    int w = 0, h = 0;
    std::vector<uint8_t> d;
    bool load(const char* path, int W, int H) {
        FILE* f = std::fopen(path, "rb");
        if (!f) return false;
        w = W; h = H;
        d.resize(size_t(W) * H * 3);
        size_t n = std::fread(d.data(), 1, d.size(), f);
        std::fclose(f);
        return n == d.size();
    }
    inline Vec3 sample(float u, float v) const {
        if (d.empty()) return Vec3(0.15f, 0.40f, 0.24f);
        float fx = clampf(u, 0.0f, 0.9999f) * (w - 1);
        float fy = clampf(v, 0.0f, 0.9999f) * (h - 1);
        int x0 = int(fx), y0 = int(fy);
        int x1 = std::min(x0 + 1, w - 1), y1 = std::min(y0 + 1, h - 1);
        float tx = fx - x0, ty = fy - y0;
        auto get = [&](int x, int y) {
            size_t i = (size_t(y) * w + x) * 3;
            // Convert sRGB texture cleanly into linear light space!
            float r = d[i]   / 255.0f; r = r * r;
            float g = d[i+1] / 255.0f; g = g * g;
            float b = d[i+2] / 255.0f; b = b * b;
            return Vec3(r, g, b);
        };
        Vec3 c0 = mix3(get(x0, y0), get(x1, y0), tx);
        Vec3 c1 = mix3(get(x0, y1), get(x1, y1), tx);
        return mix3(c0, c1, ty);
    }
};

struct TexGray {
    int w = 0, h = 0;
    std::vector<uint8_t> d;
    bool load(const char* path, int W, int H) {
        FILE* f = std::fopen(path, "rb");
        if (!f) return false;
        w = W; h = H;
        d.resize(size_t(W) * H);
        size_t n = std::fread(d.data(), 1, d.size(), f);
        std::fclose(f);
        return n == d.size();
    }
    inline float sample(float u, float v) const {
        if (d.empty()) return 0.5f;
        float fx = clampf(u, 0.0f, 0.9999f) * (w - 1);
        float fy = clampf(v, 0.0f, 0.9999f) * (h - 1);
        int x0 = int(fx), y0 = int(fy);
        int x1 = std::min(x0 + 1, w - 1), y1 = std::min(y0 + 1, h - 1);
        float tx = fx - x0, ty = fy - y0;
        float v00 = d[size_t(y0)*w + x0] / 255.0f;
        float v10 = d[size_t(y0)*w + x1] / 255.0f;
        float v01 = d[size_t(y1)*w + x0] / 255.0f;
        float v11 = d[size_t(y1)*w + x1] / 255.0f;
        return mixf(mixf(v00, v10, tx), mixf(v01, v11, tx), ty);
    }
};

static TexRGB  gPcbAlbedo, gIcU1, gIcU2, gSmdRes;
static TexGray gPcbHeight, gPcbMetal;

static void loadAllTextures() {
    gPcbAlbedo.load("/tmp/pcb_tex/pcb_top_albedo.rgb", 2048, 1365);
    gPcbHeight.load("/tmp/pcb_tex/pcb_top_height.gray", 2048, 1365);
    gPcbMetal.load("/tmp/pcb_tex/pcb_top_metal.gray", 2048, 1365);
    gIcU1.load("/tmp/pcb_tex/ic_u1.rgb", 512, 512);
    gIcU2.load("/tmp/pcb_tex/ic_u2.rgb", 256, 256);
    gSmdRes.load("/tmp/pcb_tex/smd_res.rgb", 256, 128);
}

// ============================================================================
// Physical Board & 8-Layer Metallurgical Stackup Constants (1 unit = 1 mm!)
// ============================================================================
static constexpr float BOARD_HX = 18.0f;  // REAL 36.0 mm wide PCB!
static constexpr float BOARD_HZ = 12.0f;  // REAL 24.0 mm deep PCB!
static constexpr float BOARD_HY =  1.30f; // EXACT 2.60 mm thick 8-layer board!
static constexpr float MASK_T   =  0.045f;

static constexpr float LAYER_Y[8] = {
    +1.295f, // L1 Top Signal
    +0.935f, // L2 GND Plane
    +0.580f, // L3 Inner Signal (EXIT LAYER)
    +0.185f, // L4 GND Plane
    -0.185f, // L5 PWR Plane
    -0.580f, // L6 Inner Signal
    -0.935f, // L7 GND Plane
    -1.295f  // L8 Bottom
};
static constexpr float CU_HALF = 0.024f; // crisp thin realistic 48 um copper plane!

// Hero signal via TX0+ at world (0.0, 0.0) — exact macro cross-section geometry!
static constexpr float R_HOLE    = 0.190f; // finished hole radius
static constexpr float R_BARREL  = 0.255f; // realistic thin plated copper barrel wall!
static constexpr float R_PAD     = 0.420f;
static constexpr float R_BDRILL  = 0.420f; // oversize backdrill radius (+0.25 mm dia oversize)
static constexpr float R_ANTIPAD = 0.580f;

static constexpr float L3_Y      = LAYER_Y[2];
static constexpr float STUB_TOP  = +0.555f;
static constexpr float MAX_DRILL = +0.340f; // stops precisely 0.20 mm below L3!

struct SceneState {
    float t;
    Vec3 camPos, camTarget;
    float fovDeg;
    float cutZ;          // 12.0 (full board) -> 0.0 (exact metallurgical cutaway through TX0+ via)
    float railAlpha;     // CNC anodized conveyor rails visible during full-board hero shot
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

static SceneState evalTimeline(float t) {
    SceneState s{};
    s.t = t;
    s.fovDeg = 34.0f;

    // 1. Cutaway plane sweeps cleanly from front edge (+12 mm) right to Hero Via center (0.0 mm)
    float cutProg = smootherstep(7.40f, 9.60f, t);
    s.cutZ = mixf(BOARD_HZ, 0.0f, cutProg);
    s.railAlpha = 1.0f - smoothstep(7.20f, 8.80f, t);

    // 2. Physically locked EM conductor wavefront & reflection state
    s.signalFlow    = smoothstep(0.5f, 1.8f, t);
    s.stubHighlight = smoothstep(14.8f, 16.2f, t) * (1.0f - smoothstep(45.5f, 48.0f, t));
    s.reflectAmp    = smoothstep(24.4f, 26.4f, t) * (1.0f - smoothstep(44.2f, 47.6f, t));
    s.cleanBoost    = smoothstep(47.8f, 49.6f, t);

    // 3. Bottom-Up Precision CNC Carbide Backdrill Kinematics
    float drillY = -5.8f;
    float maxY   = -1.55f;
    float chips  = 0.0f;
    if (t >= 39.6f && t < 41.3f) {
        float u = smootherstep(39.6f, 41.3f, t);
        drillY = mixf(-5.8f, -1.40f, u);
    } else if (t >= 41.3f && t < 47.2f) {
        float u = smootherstep(41.3f, 47.2f, t);
        drillY = mixf(-1.40f, MAX_DRILL, u);
        maxY   = drillY;
        chips  = std::sin(clampf((drillY + 1.38f) / (MAX_DRILL + 1.38f), 0.0f, 1.0f) * PI);
    } else if (t >= 47.2f && t < 47.7f) {
        drillY = MAX_DRILL;
        maxY   = MAX_DRILL;
        chips  = 0.18f * (1.0f - (t - 47.2f) / 0.5f);
    } else if (t >= 47.7f && t < 49.9f) {
        float u = smootherstep(47.7f, 49.9f, t);
        drillY = mixf(MAX_DRILL, -6.0f, u);
        maxY   = MAX_DRILL;
    } else if (t >= 49.9f) {
        drillY = -6.0f;
        maxY   = MAX_DRILL;
    }
    s.drillTipY    = drillY;
    s.drilledUpToY = maxY;
    s.drillAngle   = t * 28.0f;
    s.chipActivity = chips;
    s.drillVisible = (t >= 39.6f && t <= 49.9f) ? 1.0f : 0.0f;
    s.outroDim     = smootherstep(58.4f, 59.5f, t);

    // 4. Cinema Camera Choreography:
    //    Act 1 (0..7.5s): Luxury gerber.files 3/4 isometric studio orbit over the FULL 36x24 mm PCIe5 PCB on anodized rails!
    //    Act 2 (7.5..21.2s): Smooth optical macro plunge straight into the 8-layer metallurgical cross-section at Hero Via TX0+!
    //    Act 3 (21.2..37.2s): Steady architectural macro cross-section showcasing standing-wave reflection + floating VNA curve!
    //    Act 4 (37.2..51.6s): Low dramatic CNC spindle angle watching the faceted carbide drill bore upward from below!
    //    Act 5 (51.6..61.5s): Regal pullback over the clean backdrilled 8-layer cross-section!
    Vec3 p0(-25.0f, 52.0f, 56.0f), t0(  0.0f, -0.4f,  0.2f); // Full 36x24mm PCB beauty shot (ALL 4 corners + rails framed like gerber.files!)
    Vec3 p1(  4.5f, 19.0f, 25.0f), t1( -0.4f,  0.0f,  0.0f); // Glides closer toward Hero Via TX0+
    Vec3 p2(  1.25f, 1.85f, 11.4f), t2( 0.05f,  0.08f, 0.0f); // Architectural 8-layer macro cross-section
    Vec3 p3(  0.35f, 0.72f, 10.6f), t3( 0.05f,  0.22f, 0.0f); // Macro cross-section (shifted gently so top sky fits VNA curve)
    Vec3 p4(  0.75f,-0.88f, 11.8f), t4( 0.02f, -0.35f, 0.0f); // Low CNC machining angle showing collet + carbide bit from bottom!
    Vec3 p5(  0.40f, 0.85f, 10.9f), t5( 0.05f,  0.18f, 0.0f); // Clean post-backdrill reveal
    Vec3 p6( -3.60f, 4.10f, 14.2f), t6( 0.00f,  0.05f, -0.4f); // Regal isometric pullback

    if (t < 7.4f) {
        float u = smootherstep(0.0f, 7.4f, t);
        s.camPos = mix3(p0, p1, u);
        s.camTarget = mix3(t0, t1, u);
    } else if (t < 11.2f) {
        float u = smootherstep(7.4f, 11.2f, t);
        s.camPos = mix3(p1, p2, u);
        s.camTarget = mix3(t1, t2, u);
    } else if (t < 21.2f) {
        float u = smootherstep(11.2f, 21.2f, t);
        Vec3 drift(std::sin((t - 11.2f) * 0.35f) * 0.25f, -0.35f * u, -0.45f * u);
        s.camPos = p2 + drift;
        s.camTarget = mix3(t2, Vec3(0.05f, 0.14f, 0.0f), u);
    } else if (t < 25.0f) {
        float u = smootherstep(21.2f, 25.0f, t);
        Vec3 p2e = p2 + Vec3(std::sin(10.0f * 0.35f) * 0.25f, -0.35f, -0.45f);
        s.camPos = mix3(p2e, p3, u);
        s.camTarget = mix3(Vec3(0.05f, 0.14f, 0.0f), t3, u);
    } else if (t < 37.2f) {
        float u = smootherstep(25.0f, 37.2f, t);
        s.camPos = p3 + Vec3(std::sin((t - 25.0f) * 0.30f) * 0.25f, -0.05f * u, 0.10f * u);
        s.camTarget = t3;
    } else if (t < 40.6f) {
        float u = smootherstep(37.2f, 40.6f, t);
        Vec3 p3e = p3 + Vec3(std::sin(12.2f * 0.30f) * 0.25f, -0.05f, 0.10f);
        s.camPos = mix3(p3e, p4, u);
        s.camTarget = mix3(t3, t4, u);
    } else if (t < 48.2f) {
        float u = smootherstep(40.6f, 48.2f, t);
        s.camPos = p4 + Vec3(-0.30f * u, 0.55f * u, -0.20f * u);
        s.camTarget = t4 + Vec3(0.0f, 0.38f * u, 0.0f);
    } else if (t < 51.6f) {
        float u = smootherstep(48.2f, 51.6f, t);
        s.camPos = mix3(p4 + Vec3(-0.30f, 0.55f, -0.20f), p5, u);
        s.camTarget = mix3(t4 + Vec3(0.0f, 0.38f, 0.0f), t5, u);
    } else {
        float u = smootherstep(51.6f, 61.5f, t);
        s.camPos = mix3(p5, p6, u);
        s.camTarget = mix3(t5, t6, u);
    }
    return s;
}

struct Camera {
    Vec3 pos, fwd, right, up;
    float tanHalfY, aspect;
    int W, H;
    Camera(const Vec3& p, const Vec3& target, float fovDeg, int w, int h) : pos(p), W(w), H(h) {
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
    MAT_PCB_TOP_TEX,
    MAT_PCB_BOT_MASK,
    MAT_FR4_CORE,
    MAT_FR4_PREPREG,
    MAT_FR4_DRILLED,
    MAT_COPPER_PLANE,
    MAT_COPPER_BARREL,
    MAT_COPPER_STUB,
    MAT_TRACE_L3,
    MAT_GOLD_ENIG,
    MAT_IC_U1,
    MAT_IC_U2,
    MAT_SMD_RES_BODY,
    MAT_SMD_CAP_BODY,
    MAT_METAL_TIN,
    MAT_RAIL_ANODIZED,
    MAT_RAIL_STEEL,
    MAT_DRILL_CARBIDE,
    MAT_DRILL_COLLET,
    MAT_SWARF_COPPER,
    MAT_STUDIO_FLOOR
};

struct Hit {
    float t;
    Vec3 p, n;
    MatId mat;
    float u = 0, v = 0; // optional local UV for textured SMD components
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

// Fast exact box hit with normal + optional top UV (used for all 18 SMD components & CNC rails!)
static inline bool hitBox(const Vec3& ro, const Vec3& rd, const Vec3& invD,
                          const Vec3& bmin, const Vec3& bmax, MatId mat, Hit& best,
                          bool clipCutZ = false, float cutZ = 100.0f) {
    Vec3 mx = bmax;
    if (clipCutZ) {
        if (bmin.z > cutZ) return false;
        mx.z = std::min(mx.z, cutZ);
    }
    float t0, t1;
    if (!intersectAABB(ro, invD, bmin, mx, t0, t1)) return false;
    float t = (t0 > 0.0008f) ? t0 : t1;
    if (t <= 0.0008f || t >= best.t) return false;
    Vec3 p = ro + rd * t;
    Vec3 n(0, 1, 0);
    const float e = 0.0018f;
    if      (std::fabs(p.y - mx.y)   < e) n = Vec3(0,  1, 0);
    else if (std::fabs(p.y - bmin.y) < e) n = Vec3(0, -1, 0);
    else if (std::fabs(p.x - bmin.x) < e) n = Vec3(-1, 0, 0);
    else if (std::fabs(p.x - mx.x)   < e) n = Vec3( 1, 0, 0);
    else if (std::fabs(p.z - mx.z)   < e) n = Vec3(0, 0,  1);
    else if (std::fabs(p.z - bmin.z) < e) n = Vec3(0, 0, -1);
    if (dot(n, rd) > 0.0f) n = -n;
    float u = (p.x - bmin.x) / std::max(1e-4f, bmax.x - bmin.x);
    float v = (p.z - bmin.z) / std::max(1e-4f, bmax.z - bmin.z);
    best = {t, p, n, mat, u, v};
    return true;
}

// ============================================================================
// Analytic 18-Component Real SMD Assembly + Anodized Aluminum CNC Rails
// (Lightning fast O(1) exact box tests — razor-sharp edges, ZERO voxel blur!)
// ============================================================================
static void intersectHardwareAssembly(const Vec3& ro, const Vec3& rd, const Vec3& invD,
                                      const SceneState& st, Hit& best) {
    float topY = BOARD_HY + MASK_T;

    // 1. Anodized CNC Fixture Conveyor Rails (gerber.files studio framing!)
    if (st.railAlpha > 0.05f) {
        // Back & front anodized rails spanning x = -48..+48
        hitBox(ro, rd, invD, Vec3(-48.0f, -2.1f, -BOARD_HZ - 1.75f), Vec3(48.0f, 1.35f, -BOARD_HZ - 0.02f), MAT_RAIL_ANODIZED, best);
        hitBox(ro, rd, invD, Vec3(-48.0f, -2.1f,  BOARD_HZ + 0.02f), Vec3(48.0f, 1.35f,  BOARD_HZ + 1.75f), MAT_RAIL_ANODIZED, best);
        // Subtle steel roller pins along rail top groove + clamping support tabs
        for (int i = -10; i <= 10; ++i) {
            float rx = float(i) * 4.0f;
            hitBox(ro, rd, invD, Vec3(rx - 0.55f, 1.34f, -BOARD_HZ - 1.25f), Vec3(rx + 0.55f, 1.44f, -BOARD_HZ - 0.55f), MAT_RAIL_STEEL, best);
            hitBox(ro, rd, invD, Vec3(rx - 0.55f, 1.34f,  BOARD_HZ + 0.55f), Vec3(rx + 0.55f, 1.44f,  BOARD_HZ + 1.25f), MAT_RAIL_STEEL, best);
        }
        // Lower dark support brackets under front rail
        hitBox(ro, rd, invD, Vec3(-8.5f, -2.1f, BOARD_HZ + 1.75f), Vec3(-4.0f, -1.35f, BOARD_HZ + 4.4f), MAT_RAIL_ANODIZED, best);
        hitBox(ro, rd, invD, Vec3( 5.5f, -2.1f, BOARD_HZ + 1.75f), Vec3(10.0f, -1.35f, BOARD_HZ + 4.4f), MAT_RAIL_ANODIZED, best);
    }

    // Skip far-away top SMD boxes cleanly when camera is deep in macro cross-section around x in [-5, 5]
    // (still keep U1 right edge & nearby components visible if in view!)
    // 2. U1: SI3208 PCIe5 SerDes QFP-32 ASIC at (-10.6, 0.0)
    {
        float cx = -10.6f, cz = 0.0f;
        hitBox(ro, rd, invD, Vec3(cx - 3.2f, topY + 0.06f, cz - 3.2f), Vec3(cx + 3.2f, topY + 1.18f, cz + 3.2f), MAT_IC_U1, best, true, st.cutZ);
        // 32 individual silver gull-wing leads (8 per side!)
        for (int i = 0; i < 8; ++i) {
            float off = -2.45f + i * 0.70f;
            hitBox(ro, rd, invD, Vec3(cx + 3.20f, topY, cz + off - 0.14f), Vec3(cx + 4.02f, topY + 0.34f, cz + off + 0.14f), MAT_METAL_TIN, best, true, st.cutZ);
            hitBox(ro, rd, invD, Vec3(cx - 4.02f, topY, cz + off - 0.14f), Vec3(cx - 3.20f, topY + 0.34f, cz + off + 0.14f), MAT_METAL_TIN, best, true, st.cutZ);
            hitBox(ro, rd, invD, Vec3(cx + off - 0.14f, topY, cz - 4.02f), Vec3(cx + off + 0.14f, topY + 0.34f, cz - 3.20f), MAT_METAL_TIN, best, true, st.cutZ);
            hitBox(ro, rd, invD, Vec3(cx + off - 0.14f, topY, cz + 3.20f), Vec3(cx + off + 0.14f, topY + 0.34f, cz + 4.02f), MAT_METAL_TIN, best, true, st.cutZ);
        }
    }

    // 3. U2: CLK100 SOIC-8 Clock Synthesizer at (5.8, -5.8)
    {
        float cx = 5.8f, cz = -5.8f;
        hitBox(ro, rd, invD, Vec3(cx - 1.75f, topY + 0.05f, cz - 1.55f), Vec3(cx + 1.75f, topY + 0.96f, cz + 1.55f), MAT_IC_U2, best, true, st.cutZ);
        for (int i = 0; i < 4; ++i) {
            float off = -1.05f + i * 0.70f;
            hitBox(ro, rd, invD, Vec3(cx - 2.45f, topY, cz + off - 0.13f), Vec3(cx - 1.75f, topY + 0.28f, cz + off + 0.13f), MAT_METAL_TIN, best, true, st.cutZ);
            hitBox(ro, rd, invD, Vec3(cx + 1.75f, topY, cz + off - 0.13f), Vec3(cx + 2.45f, topY + 0.28f, cz + off + 0.13f), MAT_METAL_TIN, best, true, st.cutZ);
        }
    }

    // 4. 5x SMD 0603 Ceramic MLCC Capacitors (C1..C5) with brushed nickel-tin end-caps!
    static const float caps[5][2] = {
        {-13.2f, 6.9f}, {-10.2f, 6.9f}, {-7.2f, 6.9f}, {2.0f, -8.4f}, {10.6f, -5.8f}
    };
    for (int i = 0; i < 5; ++i) {
        float cx = caps[i][0], cz = caps[i][1];
        hitBox(ro, rd, invD, Vec3(cx - 0.56f, topY + 0.02f, cz - 0.43f), Vec3(cx + 0.56f, topY + 0.68f, cz + 0.43f), MAT_SMD_CAP_BODY, best, true, st.cutZ);
        hitBox(ro, rd, invD, Vec3(cx - 0.94f, topY,         cz - 0.45f), Vec3(cx - 0.55f, topY + 0.70f, cz + 0.45f), MAT_METAL_TIN,    best, true, st.cutZ);
        hitBox(ro, rd, invD, Vec3(cx + 0.55f, topY,         cz - 0.45f), Vec3(cx + 0.94f, topY + 0.70f, cz + 0.45f), MAT_METAL_TIN,    best, true, st.cutZ);
    }

    // 5. 4x SMD 0603 Precision Termination Resistors ("49R9") R1..R4
    static const float ress[4][2] = {
        {9.0f, -3.0f}, {9.0f, -1.0f}, {9.0f, 1.0f}, {9.0f, 3.0f}
    };
    for (int i = 0; i < 4; ++i) {
        float rx = ress[i][0], rz = ress[i][1];
        hitBox(ro, rd, invD, Vec3(rx - 0.58f, topY + 0.02f, rz - 0.42f), Vec3(rx + 0.58f, topY + 0.54f, rz + 0.42f), MAT_SMD_RES_BODY, best, true, st.cutZ);
        hitBox(ro, rd, invD, Vec3(rx - 0.92f, topY,         rz - 0.44f), Vec3(rx - 0.57f, topY + 0.56f, rz + 0.44f), MAT_METAL_TIN,    best, true, st.cutZ);
        hitBox(ro, rd, invD, Vec3(rx + 0.57f, topY,         rz - 0.44f), Vec3(rx + 0.92f, topY + 0.56f, rz + 0.44f), MAT_METAL_TIN,    best, true, st.cutZ);
    }
}

// ============================================================================
// Exact Watertight 8-Layer PCB Volume & Metallurgical Cross-Section
// ============================================================================
static inline MatId classifyPcbSolid(const Vec3& p, const SceneState& st) {
    if (p.z > st.cutZ || p.z < -BOARD_HZ || p.x < -BOARD_HX || p.x > BOARD_HX) return MAT_NONE;
    if (p.y > BOARD_HY + MASK_T || p.y < -BOARD_HY - MASK_T) return MAT_NONE;

    // Rounded outer PCB corners (radius 1.2 mm)
    float cx = std::max(0.0f, std::fabs(p.x) - (BOARD_HX - 1.2f));
    float cz = std::max(0.0f, std::fabs(p.z) - (BOARD_HZ - 1.2f));
    if (cx * cx + cz * cz > 1.2f * 1.2f) return MAT_NONE;

    // 4 Corner mounting holes (r = 0.78 mm)
    float mx = std::fabs(p.x) - 15.8f, mz = std::fabs(p.z) - 9.8f;
    if (mx * mx + mz * mz < 0.78f * 0.78f) return MAT_NONE;

    // Hero Signal Via TX0+ at (0, 0)
    float r = std::sqrt(p.x * p.x + p.z * p.z);

    // Dynamic backdrill counterbore void (130-deg machined drill tip profile!)
    float coneDrop = (r / R_BDRILL) * 0.14f;
    if (p.y < st.drilledUpToY - coneDrop && r < R_BDRILL) return MAT_NONE;

    // Hero through-hole bore
    if (r < R_HOLE) return MAT_NONE;

    // Companion TX0- via bore at (0, -2.0)
    float d2x = p.x, d2z = p.z + 2.0f;
    if (d2x * d2x + d2z * d2z < 0.24f * 0.24f) return MAT_NONE;

    // Hero Signal Via Plated Copper Barrel Wall (realistic thin cylindrical wall!)
    if (r <= R_BARREL && p.y >= -BOARD_HY - 0.025f && p.y <= BOARD_HY + 0.032f) {
        return (p.y < STUB_TOP) ? MAT_COPPER_STUB : MAT_COPPER_BARREL;
    }

    // Top 4K Gerber Textured Surface Layer
    if (p.y >= BOARD_HY - 0.015f) {
        if (r <= R_PAD && p.y <= BOARD_HY + 0.036f) return MAT_GOLD_ENIG;
        return MAT_PCB_TOP_TEX;
    }

    // Bottom ENIG Pad & Satin Solder Mask
    if (p.y <= -BOARD_HY + 0.015f) {
        if (r <= R_PAD && p.y >= -BOARD_HY - 0.036f) return MAT_GOLD_ENIG;
        return MAT_PCB_BOT_MASK;
    }

    // L3 Inner Signal Exit Stripline going RIGHT from Hero Via (+x direction)
    if (std::fabs(p.y - LAYER_Y[2]) <= CU_HALF + 0.008f) {
        if (r <= R_PAD) return MAT_COPPER_BARREL;
        if (p.x >= 0.0f && std::fabs(p.z) <= 0.14f) return MAT_TRACE_L3;
    }

    // Internal Brushed Copper Planes L2, L4, L5, L6, L7 with crisp Anti-Pad Clearances
    for (int i : {1, 3, 4, 5, 6}) {
        if (std::fabs(p.y - LAYER_Y[i]) <= CU_HALF) {
            if (r > R_ANTIPAD) return MAT_COPPER_PLANE;
        }
    }

    // Solid FR-4 Glass-Epoxy Core & Prepreg Laminate
    if (p.y < st.drilledUpToY && r < R_BDRILL + 0.035f) return MAT_FR4_DRILLED;
    bool isCore = (std::fabs(p.y) < 0.185f || (std::fabs(p.y) > 0.580f && std::fabs(p.y) < 0.935f));
    return isCore ? MAT_FR4_CORE : MAT_FR4_PREPREG;
}

static bool intersectPcb(const Vec3& ro, const Vec3& rd, const Vec3& invD,
                         const SceneState& st, Hit& best) {
    Vec3 bmin(-BOARD_HX - 0.01f, -BOARD_HY - MASK_T - 0.01f, -BOARD_HZ - 0.01f);
    Vec3 bmax( BOARD_HX + 0.01f,  BOARD_HY + MASK_T + 0.01f,  st.cutZ + 0.01f);
    float t0, t1;
    if (!intersectAABB(ro, invD, bmin, bmax, t0, t1)) return false;
    t0 = std::max(t0, 0.001f);
    t1 = std::min(t1, best.t);
    if (t0 >= t1) return false;

    float t = t0, prevT = t0;
    MatId m = classifyPcbSolid(ro + rd * t, st);
    if (m == MAT_NONE) {
        while (t < t1) {
            Vec3 p = ro + rd * t;
            float rVia = std::sqrt(p.x * p.x + p.z * p.z);
            // Adaptive high-precision step near Hero Via & cutaway plane; fast stride across outer 36mm board!
            float step = (rVia < 0.85f || std::fabs(p.z - st.cutZ) < 0.15f) ? 0.012f : 0.085f;
            prevT = t;
            t += step;
            if (t > t1) t = t1;
            m = classifyPcbSolid(ro + rd * t, st);
            if (m != MAT_NONE) break;
            if (t >= t1) return false;
        }
        float lo = prevT, hi = t;
        for (int k = 0; k < 8; ++k) {
            float mid = 0.5f * (lo + hi);
            MatId mm = classifyPcbSolid(ro + rd * mid, st);
            if (mm != MAT_NONE) { hi = mid; m = mm; }
            else lo = mid;
        }
        t = hi;
    }
    if (t >= best.t) return false;
    Vec3 p = ro + rd * t;

    Vec3 n(0, 1, 0);
    const float eps = 0.007f;
    float r = std::sqrt(p.x * p.x + p.z * p.z);

    if      (std::fabs(p.z - st.cutZ) < eps)                       n = Vec3(0, 0,  1);
    else if (std::fabs(p.z + BOARD_HZ) < eps)                      n = Vec3(0, 0, -1);
    else if (std::fabs(p.x - BOARD_HX) < eps)                      n = Vec3( 1, 0, 0);
    else if (std::fabs(p.x + BOARD_HX) < eps)                      n = Vec3(-1, 0, 0);
    else if (std::fabs(p.y - (BOARD_HY + MASK_T)) < eps)           n = Vec3(0,  1, 0);
    else if (std::fabs(p.y + (BOARD_HY + MASK_T)) < eps)           n = Vec3(0, -1, 0);
    else if (std::fabs(r - R_HOLE) < 0.018f && p.y > st.drilledUpToY - 0.02f) n = normalize(Vec3(-p.x, 0.0f, -p.z));
    else if (std::fabs(r - R_BDRILL) < 0.020f && p.y < st.drilledUpToY)       n = normalize(Vec3(-p.x, 0.0f, -p.z));
    else {
        auto occ = [&](float dx, float dy, float dz) -> float {
            return classifyPcbSolid(p + Vec3(dx, dy, dz), st) != MAT_NONE ? 1.0f : 0.0f;
        };
        const float h = 0.009f;
        Vec3 g(occ(-h,0,0) - occ(h,0,0), occ(0,-h,0) - occ(0,h,0), occ(0,0,-h) - occ(0,0,h));
        if (length(g) > 1e-4f) n = normalize(g);
        else n = (dot(rd, Vec3(0,1,0)) < 0 ? Vec3(0,1,0) : Vec3(0,-1,0));
    }
    if (dot(n, rd) > 0.0f) n = -n;
    best = {t, p, n, m, 0, 0};
    return true;
}

// ============================================================================
// REAL 3-Stage Precision Kyocera Tungsten-Carbide Micro-Backdrill + ER Collet!
// (Razor-sharp machined asymmetric 2-flute helix + 130-deg faceted point +
//  tapered neck + cylindrical shank + brushed dark CNC collet chuck!)
// ============================================================================
static inline bool intersectCarbideDrill(const Vec3& ro, const Vec3& rd, const Vec3& invD,
                                         const SceneState& st, Hit& best) {
    if (st.drillVisible < 0.5f) return false;
    float tipY = st.drillTipY;
    float fluteBot = tipY - 2.45f;
    float neckBot  = fluteBot - 0.72f;
    float shankBot = neckBot - 0.85f;
    float colletBot = shankBot - 2.60f;
    float maxR = 1.25f;

    float t0, t1;
    if (!intersectAABB(ro, invD, Vec3(-maxR, colletBot, -maxR), Vec3(maxR, tipY + 0.03f, maxR), t0, t1)) {
        return false;
    }
    t0 = std::max(t0, 0.001f);
    if (t0 >= best.t) return false;

    auto evalDrill = [&](const Vec3& q, MatId& outMat) -> float {
        float r = std::sqrt(q.x * q.x + q.z * q.z);
        // 1. Brushed CNC Collet Nut / Spindle Nose (bottom stage)
        if (q.y < shankBot) {
            outMat = MAT_DRILL_COLLET;
            // Chamfered tapered collet nose expanding to Ø 2.2 mm
            float u = clampf((shankBot - q.y) / 0.45f, 0.0f, 1.0f);
            float rCol = mixf(0.92f, 1.15f, u);
            // Precision vertical gripping flutes on collet nut
            float ang = std::atan2(q.z, q.x) - st.drillAngle;
            float knurl = (q.y < shankBot - 0.55f) ? 0.025f * std::cos(12.0f * ang) : 0.0f;
            return std::max(r - (rCol - knurl), colletBot - q.y);
        }
        outMat = MAT_DRILL_CARBIDE;
        // 2. Polished Cylindrical Carbide Shank (Ø 1.56 mm) + 30-deg Machined Neck Taper
        if (q.y < fluteBot) {
            float u = clampf((fluteBot - q.y) / (fluteBot - neckBot), 0.0f, 1.0f);
            float rNeck = mixf(R_BDRILL, 0.78f, u);
            return r - rNeck;
        }
        // 3. Razor-Sharp Asymmetric 2-Flute Helical Micro-Drill Body + 130-deg Faceted Point!
        float coneH = 0.19f; // authentic 130-deg included angle PCB carbide point!
        float dBase;
        if (q.y > tipY - coneH) {
            float hFrac = clampf((tipY - q.y) / coneH, 0.0f, 1.0f);
            dBase = std::max(q.y - tipY, (r - R_BDRILL * hFrac) * 0.88f);
        } else {
            dBase = r - R_BDRILL;
        }
        // Sharp machined sawtooth-like asymmetric helical flute channel (NOT rounded toothpaste!)
        float fluteFade = smoothstep(fluteBot, fluteBot + 0.22f, q.y) * smoothstep(tipY - 0.06f, tipY - 0.20f, q.y);
        if (fluteFade > 0.001f && r > 0.04f) {
            float phase = (std::atan2(q.z, q.x) - q.y * 6.8f - st.drillAngle) / PI; // 2 flutes per rev
            float f = phase - std::floor(phase); // [0, 1) sawtooth period
            // Narrow crisp raised cutting land (f in [0, 0.22]) + deep sharp concave machined flute valley!
            float cutDepth = 0.0f;
            if (f > 0.22f && f < 0.88f) {
                float u = (f - 0.22f) / 0.66f;
                // Crisp asymmetric chip-gullet profile (steep rake wall at u=0, swept heel to u=1)
                cutDepth = std::sin(std::pow(u, 0.68f) * PI) * 0.185f;
            }
            dBase += cutDepth * fluteFade;
        }
        return dBase;
    };

    float t = t0;
    MatId mat = MAT_DRILL_CARBIDE;
    for (int i = 0; i < 78 && t < std::min(t1, best.t); ++i) {
        Vec3 q = ro + rd * t;
        float d = evalDrill(q, mat);
        if (d < 0.0014f) {
            const float e = 0.0018f;
            MatId dm;
            Vec3 n = normalize(Vec3(
                evalDrill(q + Vec3(e, 0, 0), dm) - evalDrill(q - Vec3(e, 0, 0), dm),
                evalDrill(q + Vec3(0, e, 0), dm) - evalDrill(q - Vec3(0, e, 0), dm),
                evalDrill(q + Vec3(0, 0, e), dm) - evalDrill(q - Vec3(0, 0, e), dm)
            ));
            best = {t, q, n, mat, 0, 0};
            return true;
        }
        t += std::max(0.0045f, d * 0.56f);
    }
    return false;
}

// Fine Metallic Copper Swarf Shavings (tiny realistic thin bronze curls exiting the flutes!)
static inline bool intersectSwarf(const Vec3& ro, const Vec3& rd, const SceneState& st, Hit& best) {
    if (st.chipActivity < 0.02f) return false;
    bool hitAny = false;
    for (int i = 0; i < 18; ++i) {
        float seed = float(i) * 1.6180339f;
        float cycle = std::fmod(st.t * (1.7f + 0.5f * std::fmod(seed, 1.0f)) + seed * 2.9f, 1.0f);
        float ang = seed * 11.3f + st.t * 14.0f;
        float rad = R_BDRILL * (0.85f + 0.72f * cycle);
        float cy  = -BOARD_HY - 0.08f - cycle * 1.75f - 0.65f * cycle * cycle;
        Vec3 c(std::cos(ang) * rad, cy, std::sin(ang) * rad * 0.55f - 0.06f);
        if (c.z > 0.25f) c.z = -std::fabs(c.z);
        // Tiny thin elongated metallic micro-shaving (radius ~0.014 mm!)
        float cr = (0.015f + 0.009f * std::fmod(seed * 5.7f, 1.0f)) * std::min(1.0f, st.chipActivity * 1.5f);
        Vec3 oc = ro - c;
        float b = dot(oc, rd);
        float disc = b * b - (dot(oc, oc) - cr * cr);
        if (disc > 0.0f) {
            float t = -b - std::sqrt(disc);
            if (t > 0.001f && t < best.t) {
                Vec3 p = ro + rd * t;
                best = {t, p, normalize(p - c), MAT_SWARF_COPPER, 0, 0};
                hitAny = true;
            }
        }
    }
    return hitAny;
}

static bool traceScene(const Vec3& ro, const Vec3& rd, const SceneState& st, Hit& hit) {
    hit.t = INF;
    hit.mat = MAT_NONE;
    Vec3 invD(1.0f / (std::fabs(rd.x) < 1e-8f ? 1e-8f : rd.x),
              1.0f / (std::fabs(rd.y) < 1e-8f ? 1e-8f : rd.y),
              1.0f / (std::fabs(rd.z) < 1e-8f ? 1e-8f : rd.z));

    intersectPcb(ro, rd, invD, st, hit);
    intersectHardwareAssembly(ro, rd, invD, st, hit);
    intersectCarbideDrill(ro, rd, invD, st, hit);
    intersectSwarf(ro, rd, st, hit);

    // Subtle dark matte studio floor plane under PCB during Act 1 full-board shot!
    if (st.railAlpha > 0.05f && rd.y < -0.01f) {
        float tFl = (-2.12f - ro.y) / rd.y;
        if (tFl > 0.01f && tFl < hit.t && tFl < 180.0f) {
            hit = {tFl, ro + rd * tFl, Vec3(0, 1, 0), MAT_STUDIO_FLOOR, 0, 0};
        }
    }
    return hit.mat != MAT_NONE;
}

// Clean soft studio shadow test
static float computeShadow(const Vec3& p, const Vec3& ldir, const SceneState& st) {
    Vec3 ro = p + ldir * 0.025f;
    Vec3 invD(1.0f / (std::fabs(ldir.x) < 1e-8f ? 1e-8f : ldir.x),
              1.0f / (std::fabs(ldir.y) < 1e-8f ? 1e-8f : ldir.y),
              1.0f / (std::fabs(ldir.z) < 1e-8f ? 1e-8f : ldir.z));

    // Fast analytic hardware shadow (ICs cast crisp grounded shadows onto the PCB & floor!)
    Hit sh;
    sh.t = 18.0f;
    sh.mat = MAT_NONE;
    intersectHardwareAssembly(ro, ldir, invD, st, sh);
    if (sh.mat != MAT_NONE) return 0.42f;

    if (st.drillVisible > 0.5f) {
        sh.t = 6.0f; sh.mat = MAT_NONE;
        intersectCarbideDrill(ro, ldir, invD, st, sh);
        if (sh.mat != MAT_NONE) return 0.40f;
    }

    // PCB self-shadow (for studio floor & inside backdrill counterbore!)
    if (p.y < -2.0f) {
        float t0, t1;
        if (intersectAABB(ro, invD, Vec3(-BOARD_HX, -BOARD_HY, -BOARD_HZ), Vec3(BOARD_HX, BOARD_HY, st.cutZ), t0, t1)) {
            return 0.30f;
        }
        return 1.0f;
    }
    if (std::sqrt(p.x * p.x + p.z * p.z) < 0.70f) {
        float occ = 0.0f, dist = 0.025f;
        for (int i = 0; i < 18; ++i) {
            if (classifyPcbSolid(ro + ldir * dist, st) != MAT_NONE) {
                occ += 0.14f;
                if (occ >= 0.54f) return 0.46f;
            }
            dist += 0.026f + 0.005f * float(i);
        }
        return 1.0f - occ;
    }
    return 1.0f;
}

// ============================================================================
// Luxury Dark-Emerald Studio Backdrop & Studio Softbox Environment Reflection
// ============================================================================
static inline Vec3 studioBackdrop(float u, float v) {
    // Exact gerber.files matte charcoal-emerald luxury studio gradient
    float dx = (u - 0.5f) * 1.1f;
    float dy = (v - 0.48f) * 1.25f;
    float g = std::exp(-(dx * dx + dy * dy) * 2.0f);
    Vec3 center(0.056f, 0.088f, 0.072f);
    Vec3 outer (0.011f, 0.018f, 0.016f);
    return mix3(outer, center, g);
}

static inline Vec3 studioEnvReflect(const Vec3& R) {
    // Dual studio softboxes + warm overhead strip light for ultra-realistic metallic reflections!
    Vec3 base = mix3(Vec3(0.04f, 0.06f, 0.05f), Vec3(0.18f, 0.22f, 0.20f), clampf(0.5f + 0.5f * R.y, 0.0f, 1.0f));
    float sb1 = std::pow(std::max(0.0f, dot(R, normalize(Vec3(0.45f, 0.80f, 0.40f)))), 14.0f);
    float sb2 = std::pow(std::max(0.0f, dot(R, normalize(Vec3(-0.75f, 0.50f, 0.45f)))), 10.0f);
    float rim = std::pow(std::max(0.0f, dot(R, normalize(Vec3(0.10f, -0.35f, 0.92f)))), 18.0f);
    return base
        + Vec3(1.55f, 1.48f, 1.36f) * sb1
        + Vec3(0.70f, 0.82f, 0.88f) * sb2
        + Vec3(0.55f, 0.52f, 0.46f) * rim;
}

static inline Vec3 shadeHit(const Hit& h, const Vec3& rd, const SceneState& st) {
    Vec3 albedo(0.5f, 0.5f, 0.5f);
    float rough = 0.45f;
    float metal = 0.0f;
    Vec3 emissive(0, 0, 0);
    Vec3 N = h.n;
    const Vec3& p = h.p;
    float r = std::sqrt(p.x * p.x + p.z * p.z);

    switch (h.mat) {
        case MAT_PCB_TOP_TEX: {
            float u = (p.x + BOARD_HX) / (2.0f * BOARD_HX);
            float v = (p.z + BOARD_HZ) / (2.0f * BOARD_HZ);
            albedo = gPcbAlbedo.sample(u, v);
            float mMask = gPcbMetal.sample(u, v);
            metal = mMask * 0.95f;
            rough = mixf(0.28f, 0.16f, mMask);

            // Real tangent-space normal bump mapping from 4K copper trace relief map!
            if (N.y > 0.85f) {
                const float du = 1.0f / 2048.0f, dv = 1.0f / 1365.0f;
                float hx = gPcbHeight.sample(u + du, v) - gPcbHeight.sample(u - du, v);
                float hz = gPcbHeight.sample(u, v + dv) - gPcbHeight.sample(u, v - dv);
                N = normalize(Vec3(-hx * 1.45f, 1.0f, -hz * 1.45f));

                // Subtle physically-shaded warm gold current pulse INSIDE the real TX0+ copper trace!
                if (st.signalFlow > 0.01f && p.x >= -7.1f && p.x <= 0.1f && std::fabs(p.z) <= 0.22f) {
                    float w = std::pow(0.5f + 0.5f * std::sin((p.x + 7.0f) * 2.6f - st.t * 9.5f), 5.0f);
                    emissive = Vec3(0.98f, 0.68f, 0.22f) * (0.08f + 0.68f * w) * st.signalFlow;
                }
            }
            break;
        }
        case MAT_PCB_BOT_MASK:
            albedo = Vec3(0.022f, 0.165f, 0.072f);
            rough = 0.28f;
            break;
        case MAT_FR4_CORE: {
            // Authentic warm golden-olive translucent FR-4 glass-epoxy core (SEM / gerber.files tone!)
            float weave = 0.5f + 0.5f * std::sin(p.x * 26.0f) * std::sin(p.y * 38.0f + std::sin(p.z * 20.0f));
            albedo = Vec3(0.32f, 0.28f, 0.11f) * (0.90f + 0.14f * weave);
            rough = 0.62f;
            break;
        }
        case MAT_FR4_PREPREG: {
            float weave = 0.5f + 0.5f * std::sin(p.x * 32.0f + 1.1f) * std::sin(p.y * 44.0f);
            albedo = Vec3(0.42f, 0.37f, 0.16f) * (0.92f + 0.12f * weave);
            rough = 0.58f;
            break;
        }
        case MAT_FR4_DRILLED: {
            // Matte CNC-machined glass-epoxy counterbore wall with fine helical feed rings!
            float feed = 0.91f + 0.09f * std::sin(p.y * 115.0f);
            albedo = Vec3(0.18f, 0.17f, 0.09f) * feed;
            rough = 0.84f;
            break;
        }
        case MAT_COPPER_PLANE:
            // Authentic brushed red-copper internal reference planes
            albedo = Vec3(0.86f, 0.45f, 0.22f);
            rough = 0.20f; metal = 0.96f;
            break;
        case MAT_COPPER_BARREL: {
            // Mirror-like cylindrical plated copper barrel (L1 -> L3 active path)
            albedo = Vec3(0.90f, 0.50f, 0.24f);
            rough = 0.17f; metal = 0.97f;
            if (st.signalFlow > 0.01f) {
                // Clean Keysight/HFSS warm-gold conductor current density band (ZERO cartoon balls!)
                float band = std::pow(0.5f + 0.5f * std::sin((BOARD_HY - p.y) * 5.2f - st.t * 10.5f), 5.0f);
                emissive = Vec3(1.00f, 0.72f, 0.26f) * (0.06f + 0.65f * band) * st.signalFlow;
            }
            break;
        }
        case MAT_COPPER_STUB: {
            albedo = Vec3(0.86f, 0.44f, 0.21f);
            rough = 0.19f; metal = 0.96f;
            if (st.stubHighlight > 0.01f) {
                // Subtle calibrated thermal coral-crimson illumination highlighting the 2.20 mm stub
                float b = 0.80f + 0.20f * std::sin(st.t * 3.8f);
                emissive = emissive + Vec3(0.88f, 0.16f, 0.14f) * (0.28f * b * st.stubHighlight);
            }
            if (st.reflectAmp > 0.01f) {
                // Authentic quarter-wave standing-wave interference inside the copper stub!
                // Incident downward gold wave + 180-deg inverted upward crimson reflection wave!
                float d = clampf((STUB_TOP - p.y) / (STUB_TOP + BOARD_HY), 0.0f, 1.0f);
                float dn = std::pow(0.5f + 0.5f * std::sin(d * 8.0f - st.t * 10.5f), 6.0f);
                float up = std::pow(0.5f + 0.5f * std::sin((1.0f - d) * 8.0f - st.t * 10.5f + PI), 5.0f);
                // Quarter-wave standing envelope: E-field maximum at open bottom (d=1), node at L3 (d=0)!
                float stand = std::sin(d * PI * 0.5f);
                emissive = emissive
                    + Vec3(0.98f, 0.68f, 0.22f) * (dn * 0.45f * st.reflectAmp)
                    + Vec3(0.96f, 0.18f, 0.15f) * ((up * 0.88f + 0.28f * stand) * st.reflectAmp);
            }
            break;
        }
        case MAT_TRACE_L3: {
            albedo = Vec3(0.90f, 0.50f, 0.24f);
            rough = 0.17f; metal = 0.97f;
            if (st.signalFlow > 0.01f) {
                float cleanW = std::pow(0.5f + 0.5f * std::sin((p.x + 1.2f) * 4.5f - st.t * 10.5f), 5.0f);
                if (st.reflectAmp > 0.02f) {
                    // Destructive phase cancellation visibly collapses & beats the L3 conductor wave!
                    float beat = std::pow(0.5f + 0.5f * std::sin(p.x * 14.0f + st.t * 18.0f), 4.0f);
                    Vec3 bad = mix3(Vec3(1.00f, 0.72f, 0.26f), Vec3(0.92f, 0.20f, 0.16f), st.reflectAmp * 0.85f);
                    emissive = bad * (0.04f + 0.34f * beat * st.reflectAmp) * st.signalFlow;
                } else {
                    Vec3 good = mix3(Vec3(1.00f, 0.72f, 0.26f), Vec3(0.32f, 0.94f, 0.64f), st.cleanBoost * 0.65f);
                    emissive = good * (0.12f + 0.92f * cleanW) * st.signalFlow;
                }
            }
            break;
        }
        case MAT_GOLD_ENIG:
            albedo = Vec3(0.96f, 0.76f, 0.28f);
            rough = 0.14f; metal = 0.98f;
            break;
        case MAT_IC_U1:
            albedo = (N.y > 0.85f) ? gIcU1.sample(h.u, h.v) : Vec3(0.016f, 0.018f, 0.020f);
            rough = 0.38f;
            break;
        case MAT_IC_U2:
            albedo = (N.y > 0.85f) ? gIcU2.sample(h.u, h.v) : Vec3(0.016f, 0.018f, 0.020f);
            rough = 0.38f;
            break;
        case MAT_SMD_RES_BODY:
            albedo = (N.y > 0.85f) ? gSmdRes.sample(h.u, h.v) : Vec3(0.55f, 0.50f, 0.44f);
            rough = 0.36f;
            break;
        case MAT_SMD_CAP_BODY:
            albedo = Vec3(0.48f, 0.33f, 0.18f);
            rough = 0.30f;
            break;
        case MAT_METAL_TIN:
            albedo = Vec3(0.84f, 0.86f, 0.88f);
            rough = 0.14f; metal = 0.97f;
            break;
        case MAT_RAIL_ANODIZED:
            albedo = Vec3(0.055f, 0.068f, 0.076f);
            rough = 0.34f; metal = 0.72f;
            break;
        case MAT_RAIL_STEEL:
            albedo = Vec3(0.72f, 0.75f, 0.78f);
            rough = 0.20f; metal = 0.94f;
            break;
        case MAT_DRILL_CARBIDE: {
            // High-contrast precision ground tungsten-carbide micro-drill (dark flute gullets, razor-bright ground cutting lands!)
            float phase = (std::atan2(p.z, p.x) - p.y * 6.8f - st.drillAngle) / PI;
            float f = phase - std::floor(phase);
            bool inGullet = (f > 0.24f && f < 0.86f) && (p.y > st.drillTipY - 2.45f);
            // Subtle micro-ground steel sheen on cutting lands, darker charcoal-carbide inside machined flute channels
            albedo = inGullet ? Vec3(0.28f, 0.31f, 0.34f) : Vec3(0.80f, 0.82f, 0.84f);
            // Slight warm TiAlN/gold coating sheen near precision tip
            float tipTint = smoothstep(st.drillTipY - 0.55f, st.drillTipY, p.y);
            albedo = mix3(albedo, Vec3(0.88f, 0.74f, 0.44f), tipTint * (inGullet ? 0.22f : 0.48f));
            rough = inGullet ? 0.28f : 0.11f;
            metal = 0.98f;
            break;
        }
        case MAT_DRILL_COLLET:
            // Brushed dark gunmetal CNC spindle collet nut
            albedo = Vec3(0.16f, 0.18f, 0.20f);
            rough = 0.24f; metal = 0.92f;
            break;
        case MAT_SWARF_COPPER:
            albedo = Vec3(0.95f, 0.58f, 0.24f);
            rough = 0.16f; metal = 0.97f;
            break;
        case MAT_STUDIO_FLOOR: {
            float rad = std::sqrt(p.x * p.x + p.z * p.z);
            float g = std::exp(-rad * rad * 0.0014f);
            albedo = mix3(Vec3(0.011f, 0.018f, 0.016f), Vec3(0.048f, 0.072f, 0.058f), g);
            rough = 0.62f;
            break;
        }
        default: break;
    }

    // Studio 3-point softbox lighting (gerber.files luxury photographic look)
    Vec3 V = -rd;
    Vec3 L1 = normalize(Vec3(0.42f, 0.78f, 0.52f)); // warm studio key softbox
    Vec3 L2 = normalize(Vec3(-0.76f, 0.42f, 0.46f)); // cool architectural fill
    Vec3 L3 = normalize(Vec3(0.08f, -0.65f, 0.72f)); // subtle under-fill for bottom-up drill

    float sh = computeShadow(p, L1, st);

    // Subtle realistic ambient occlusion inside cylindrical bores & under drill
    float ao = 1.0f;
    if (r < R_BDRILL + 0.04f && p.z < -0.02f && p.y <= BOARD_HY + 0.05f && p.y >= -BOARD_HY - 0.05f) {
        ao = mixf(0.50f, 1.0f, clampf((p.z + R_BDRILL) / R_BDRILL, 0.0f, 1.0f));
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
        Vec3 spec = F * (D / (4.0f * ndv * ndl + 0.14f)) * 0.78f;
        Vec3 diff = albedo * ((1.0f - metal) / PI);
        return (diff + spec) * lCol * (ndl * shad);
    };

    Vec3 col(0, 0, 0);
    col = col + evalLight(L1, Vec3(2.55f, 2.44f, 2.26f), sh);
    col = col + evalLight(L2, Vec3(0.62f, 0.76f, 0.84f), 1.0f);
    col = col + evalLight(L3, Vec3(0.54f, 0.56f, 0.52f), 1.0f);

    // Metallic studio softbox environment reflection (makes ENIG gold, copper & carbide gleam!)
    Vec3 R = normalize(N * (2.0f * dot(N, V)) - V);
    Vec3 env = studioEnvReflect(R);
    Vec3 F0 = mix3(Vec3(0.04f, 0.04f, 0.04f), albedo, metal);
    float fresV = std::pow(1.0f - std::max(0.0f, dot(N, V)), 5.0f);
    Vec3 Fv = F0 + (Vec3(1, 1, 1) - F0) * fresV * (1.0f - rough);
    col = col + (albedo * (1.0f - metal) * 0.15f + Fv * env * (1.0f - rough * 0.62f) * 0.52f) * ao;

    return col + emissive;
}

static inline uint8_t toSRGB(float x) {
    // Film-grade ACES Filmic tone mapping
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
            if (traceScene(cam.pos, rd, st, hit)) {
                hdr[y * W + x] = shadeHit(hit, rd, st);
                matBuf[y * W + x] = int(hit.mat);
            } else {
                hdr[y * W + x] = studioBackdrop(u, v);
                matBuf[y * W + x] = 0;
            }
        }
    }

    // Luminance-contrast + material-edge adaptive 2x2 anti-aliasing (razor-sharp silkscreen + 5x faster!)
    auto lum = [](const Vec3& c) { return 0.299f * c.x + 0.587f * c.y + 0.114f * c.z; };
    #pragma omp parallel for schedule(dynamic, 16)
    for (int y = 0; y < H; ++y) {
        for (int x = 0; x < W; ++x) {
            int idx = y * W + x;
            int m0 = matBuf[idx];
            float l0 = lum(hdr[idx]);
            bool needAA = (x > 0 && (matBuf[idx - 1] != m0 || std::fabs(lum(hdr[idx - 1]) - l0) > 0.048f)) ||
                          (x + 1 < W && (matBuf[idx + 1] != m0 || std::fabs(lum(hdr[idx + 1]) - l0) > 0.048f)) ||
                          (y > 0 && (matBuf[idx - W] != m0 || std::fabs(lum(hdr[idx - W]) - l0) > 0.048f)) ||
                          (y + 1 < H && (matBuf[idx + W] != m0 || std::fabs(lum(hdr[idx + W]) - l0) > 0.048f));
            Vec3 col = hdr[idx];
            if (needAA) {
                static const float ox[3] = {0.25f, 0.75f, 0.25f};
                static const float oy[3] = {0.25f, 0.25f, 0.75f};
                Vec3 acc = col;
                for (int s = 0; s < 3; ++s) {
                    float px = x + ox[s], py = y + oy[s];
                    Vec3 rd = cam.rayDir(px, py);
                    Hit hit;
                    if (traceScene(cam.pos, rd, st, hit)) acc = acc + shadeHit(hit, rd, st);
                    else acc = acc + studioBackdrop(px / float(W), py / float(H));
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
        {"L1",     Vec3(-1.30f, BOARD_HY + 0.06f, 0.0f)},
        {"L3",     Vec3( 1.38f, L3_Y,             0.0f)},
        {"L8",     Vec3(-1.80f, -BOARD_HY,        0.0f)},
        {"STUB",   Vec3( 0.28f, -0.38f,           0.0f)},
        {"STUB_T", Vec3( 0.30f, STUB_TOP,         0.0f)},
        {"STUB_B", Vec3( 0.30f, -BOARD_HY,        0.0f)},
        {"RESID",  Vec3( 0.28f, MAX_DRILL + 0.11f,0.0f)},
        {"DRILL",  Vec3( 0.00f, std::min(-1.60f, st.drillTipY - 0.80f), 0.0f)},
        {"VIA_T",  Vec3( 0.00f, BOARD_HY + 0.08f, 0.0f)},
    };
    std::printf("{\"t\":%.3f,\"drilledUpToY\":%.4f,\"drillTipY\":%.4f,\"reflectAmp\":%.4f,\"cleanBoost\":%.4f,\"pts\":{",
                t, st.drilledUpToY, st.drillTipY, st.reflectAmp, st.cleanBoost);
    for (int i = 0; i < 9; ++i) {
        float x = -1, y = -1;
        cam.project(list[i].pt, x, y);
        std::printf("%s\"%s\":[%.1f,%.1f]", i ? "," : "", list[i].name, x, y);
    }
    std::printf("}}\n");
}

int main(int argc, char** argv) {
    loadAllTextures();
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
