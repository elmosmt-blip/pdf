// ============================================================================
// SMTInsider Cinema-CAD v3 — Photoreal Hardware Studio Raytracer (1080x1920)
// Topic: QFN Thermal Pad, Thermal Via Array & Solder Wicking (IPC-7525B / 4761)
// - Full 36 x 24 x 1.60 mm 4-Layer 5V/3A Synchronous Buck PCB on CNC rails
// - 4K Gerber UV + tangent normal bump + metallic mask + 12 real SMD components
// - Hero QFN-32 (TPS54) levitates & tilts 34 deg in Act 1 to reveal gleaming
//   gold exposed thermal paddle underneath!
// - Smooth plunge into 4-layer metallurgical cross-section (silicon die, Cu
//   paddle, silver solder joint, L1-L4 Cu planes, golden-olive FR-4 core)
// - Physically calibrated thermal conduction colormap:
//     0 vias: FR-4 trap -> die hits 132.5 C (R_through = 461 C/W)
//     3x3 Cu thermal vias (Ø0.30 mm): heat drains into L2-L4 -> 98.4 C (-34 C)
// - Macro SMT reflow wicking physics:
//     Open vias -> molten silver solder drains down barrels leaving dark voids
//     Epoxy-plugged & bottom-tented vias -> flat, mirror-smooth void-free joint!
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
// 4K Gerber & Laser-Etched SMD Textures (/tmp/therm_tex)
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
            float r = d[i]   / 255.0f; r *= r;
            float g = d[i+1] / 255.0f; g *= g;
            float b = d[i+2] / 255.0f; b *= b;
            return Vec3(r, g, b);
        };
        return mix3(mix3(get(x0,y0), get(x1,y0), tx), mix3(get(x0,y1), get(x1,y1), tx), ty);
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

static TexRGB  gPcbAlbedo, gQfnTop, gQfnBot, gInd2R2, gSmd100K;
static TexGray gPcbHeight, gPcbMetal;

static void loadAllTextures() {
    gPcbAlbedo.load("/tmp/therm_tex/pcb_top_albedo.rgb", 2048, 1365);
    gPcbHeight.load("/tmp/therm_tex/pcb_top_height.gray", 2048, 1365);
    gPcbMetal.load("/tmp/therm_tex/pcb_top_metal.gray", 2048, 1365);
    gQfnTop.load("/tmp/therm_tex/qfn_top.rgb", 512, 512);
    gQfnBot.load("/tmp/therm_tex/qfn_bot.rgb", 512, 512);
    gInd2R2.load("/tmp/therm_tex/ind_2r2.rgb", 256, 256);
    gSmd100K.load("/tmp/therm_tex/smd_100k.rgb", 256, 128);
}

// ============================================================================
// Exact 4-Layer 1.60 mm PCB & QFN-32 Metallurgical Cross-Section Constants
// ============================================================================
static constexpr float BOARD_HX = 18.0f;  // 36.0 mm PCB width
static constexpr float BOARD_HZ = 12.0f;  // 24.0 mm PCB depth
static constexpr float BOARD_HY =  0.80f; // EXACT 1.60 mm thick 4-layer FR-4 PCB!
static constexpr float MASK_T   =  0.042f;

static constexpr float LAYER_Y[4] = {
    +0.795f, // L1 Top Copper (Thermal Pad + Power Pours)
    +0.280f, // L2 Inner GND Spreading Plane
    -0.280f, // L3 Inner GND/PWR Spreading Plane
    -0.795f  // L4 Bottom Copper Spreading Plane
};
static constexpr float CU_HALF = 0.032f; // crisp 2 oz / 65 um heavy power copper planes!

// 3x3 Thermal Via Array under QFN-32 Exposed Pad (3.4 x 3.4 mm, 1.0 mm pitch!)
static constexpr float VIA_PITCH  = 1.00f;
static constexpr float R_TVIA_IN  = 0.150f; // Ø 0.30 mm finished hole!
static constexpr float R_TVIA_OUT = 0.210f; // plated copper barrel outer radius

// QFN-32 seated geometry (when lift == 0, centered at (0, 0)):
static constexpr float SOLDER_Y0  = BOARD_HY + 0.035f; // +0.835 mm (top of L1 thermal pad)
static constexpr float SOLDER_Y1  = BOARD_HY + 0.195f; // +0.995 mm (bottom of QFN copper paddle, 160 um joint)
static constexpr float QFN_Y0     = SOLDER_Y1;         // +0.995 mm
static constexpr float QFN_Y1     = QFN_Y0 + 0.90f;    // +1.895 mm (0.90 mm JEDEC QFN height!)
static constexpr float QFN_HXY    = 2.50f;             // 5.0 x 5.0 mm QFN-32 body
static constexpr float EPAD_HXY   = 1.72f;             // 3.44 x 3.44 mm exposed thermal paddle

struct SceneState {
    float t;
    Vec3 camPos, camTarget;
    float fovDeg;
    float cutZ;          // 12.0 (full board) -> 0.0 (exact metallurgical cross-section through center via row!)
    float railAlpha;
    // Act 1 QFN levitation & underside exposed-pad reveal
    float qfnLiftY;
    float qfnTiltRad;    // tilts back toward camera around X axis to show gold underside!
    // Act 2 -> 3 Thermal physics (0 vias -> 3x3 vias)
    float heatVis;       // 0..1 visibility of FLIR thermal conduction overlay
    float viaProgress;   // 0..1 vertical drilling & copper electroplating of the 3x3 thermal via array
    float coolProgress;  // 0..1 transition from 132.5 C trapped heat -> 98.4 C spread into L2-L4!
    float liveTjC;       // Exact live junction temperature (25 -> 132.5 -> 98.4 C)
    // Act 4 SMT Reflow Wicking -> Tenting/Epoxy Plug + Void-Free Reflow
    float wickProgress;  // 0..1 molten solder drains into open barrels, opening dark voids under paddle
    float plugProgress;  // 0..1 bottom emerald tenting + IPC-4761 epoxy fill + flat void-free reflow!
    float outroDim;
};

static SceneState evalTimeline(float t) {
    SceneState s{};
    s.t = t;
    s.fovDeg = 34.0f;

    // 1. Act 1: QFN-32 levitates & tilts -56 deg toward camera to showcase gleaming gold underside thermal paddle!
    float liftUp   = smootherstep(4.20f, 6.20f, t);
    float liftDown = smootherstep(10.00f, 11.80f, t);
    float liftEnv  = liftUp * (1.0f - liftDown);
    s.qfnLiftY     = liftEnv * 3.80f;
    s.qfnTiltRad   = -liftEnv * (56.0f * PI / 180.0f);

    // 2. Clean cutaway sweep right as voice enters Act 2 (10.6..12.8s)
    float cutProg = smootherstep(10.60f, 12.80f, t);
    s.cutZ        = mixf(BOARD_HZ, 0.0f, cutProg);
    s.railAlpha   = 1.0f - smoothstep(10.20f, 11.80f, t);

    // 3. Thermal buildup (13.0..25.5s: 25 C -> 132.5 C) -> Via Array (28.0..31.5s) -> Cooling (31.5..41.5s: 132.5 -> 98.4 C)!
    float heatIn  = smoothstep(12.60f, 14.50f, t);
    float heatOut = 1.0f - smoothstep(43.20f, 45.00f, t);
    float heatBack = smoothstep(61.50f, 63.00f, t); // gentle subtle warm glow returns in Act 5 pullback
    s.heatVis     = clampf(heatIn * heatOut + heatBack * 0.65f, 0.0f, 1.0f);

    float heatRamp = smootherstep(13.20f, 25.00f, t);
    s.viaProgress  = smootherstep(28.00f, 31.40f, t);
    s.coolProgress = smootherstep(31.80f, 41.20f, t);

    float tjHot  = mixf(25.0f, 132.5f, heatRamp);
    s.liveTjC    = mixf(tjHot, 98.4f, s.coolProgress);

    // 4. Act 4: SMT Reflow Wicking Trap (46.2..53.5s) -> Epoxy Plug & Tenting Fix (53.8..60.8s)!
    float wickIn  = smootherstep(46.00f, 51.20f, t);
    float plugIn  = smootherstep(53.80f, 58.60f, t);
    s.wickProgress = wickIn * (1.0f - smootherstep(54.20f, 58.20f, t));
    s.plugProgress = plugIn;

    s.outroDim = smootherstep(70.20f, 71.30f, t);

    // 5. Luxury Studio Camera Choreography (73.50s master timeline — full 5.0 mm QFN + perimeter pins always framed!)
    Vec3 p0(-23.0f, 48.0f, 54.0f), t0( 0.0f, -0.3f,  0.0f); // Act 1a: Full 36x24mm Buck PCB on CNC rails
    Vec3 p1(  3.4f,  6.2f, 20.5f), t1( 0.0f,  2.2f,  0.0f); // Act 1b: Hero angle gazing right at tilted gold QFN underside + PCB pad!
    Vec3 p2(  0.65f, 1.45f, 11.6f), t2( 0.0f,  0.36f, 0.0f); // Act 2-3: Full QFN + 4-layer PCB metallurgical cross-section!
    Vec3 p3(  0.25f, 0.90f, 10.8f), t3( 0.0f,  0.40f, 0.0f); // Act 3: Clean macro on 3x3 copper via heat pipes + perimeter pins
    Vec3 p4(  0.20f, 0.58f,  9.6f), t4( 0.0f,  0.30f, 0.0f); // Act 4: Macro on QFN solder joint, voiding & epoxy-plugged vias!
    Vec3 p5( -3.60f, 3.80f, 13.4f), t5( 0.0f,  0.20f, -0.3f); // Act 5: Regal isometric studio pullback

    if (t < 4.4f) {
        float u = smootherstep(0.0f, 4.4f, t);
        s.camPos = mix3(p0, Vec3(-8.0f, 24.0f, 30.0f), u);
        s.camTarget = mix3(t0, Vec3(0.0f, 0.8f, 0.0f), u);
    } else if (t < 9.8f) {
        float u = smootherstep(4.4f, 7.2f, t);
        s.camPos = mix3(Vec3(-8.0f, 24.0f, 30.0f), p1, u) + Vec3(std::sin((t - 4.4f) * 0.4f) * 0.5f, 0, 0);
        s.camTarget = mix3(Vec3(0.0f, 0.8f, 0.0f), t1, u);
    } else if (t < 13.4f) {
        float u = smootherstep(9.8f, 13.4f, t);
        Vec3 p1e = p1 + Vec3(std::sin(5.4f * 0.4f) * 0.5f, 0, 0);
        s.camPos = mix3(p1e, p2, u);
        s.camTarget = mix3(t1, t2, u);
    } else if (t < 28.0f) {
        float u = smootherstep(13.4f, 28.0f, t);
        s.camPos = p2 + Vec3(std::sin((t - 13.4f) * 0.28f) * 0.25f, -0.18f * u, -0.35f * u);
        s.camTarget = t2;
    } else if (t < 43.0f) {
        float u = smootherstep(28.0f, 32.5f, t);
        Vec3 p2e = p2 + Vec3(std::sin(14.6f * 0.28f) * 0.25f, -0.18f, -0.35f);
        s.camPos = mix3(p2e, p3, u) + Vec3(std::sin((t - 28.0f) * 0.25f) * 0.18f, 0, 0);
        s.camTarget = mix3(t2, t3, u);
    } else if (t < 61.8f) {
        float u = smootherstep(43.0f, 46.8f, t);
        Vec3 p3e = p3 + Vec3(std::sin(15.0f * 0.25f) * 0.18f, 0, 0);
        s.camPos = mix3(p3e, p4, u) + Vec3(std::sin((t - 43.0f) * 0.24f) * 0.12f, 0, 0);
        s.camTarget = mix3(t3, t4, u);
    } else {
        float u = smootherstep(61.8f, 73.5f, t);
        Vec3 p4e = p4 + Vec3(std::sin(18.8f * 0.24f) * 0.12f, 0, 0);
        s.camPos = mix3(p4e, p5, u);
        s.camTarget = mix3(t4, t5, u);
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
    MAT_COPPER_PLANE,
    MAT_THERMAL_VIA_CU,
    MAT_GOLD_ENIG,
    MAT_SOLDER_JOINT,
    MAT_SOLDER_WICKED,
    MAT_EPOXY_PLUG,
    MAT_MASK_TENT,
    MAT_QFN_EPOXY,
    MAT_QFN_DIE,
    MAT_QFN_PADDLE,
    MAT_QFN_LEAD,
    MAT_QFN_BOT_TEX,
    MAT_IND_2R2,
    MAT_SMD_RES_100K,
    MAT_SMD_CAP_BODY,
    MAT_METAL_TIN,
    MAT_RAIL_ANODIZED,
    MAT_RAIL_STEEL,
    MAT_STUDIO_FLOOR
};

struct Hit {
    float t;
    Vec3 p, n;
    MatId mat;
    float u = 0, v = 0;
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
// Rigid-Body Levitating & Tilting QFN-32 Package in Act 1 (reveals Gold Underside!)
// ============================================================================
static inline void intersectLevitatingQfn(const Vec3& ro, const Vec3& rd, const SceneState& st, Hit& best) {
    if (st.qfnLiftY < 0.02f) return;
    // Transform ray into QFN local space (pivot at (0, QFN_Y0 + qfnLiftY, 0), rotate around X by +qfnTiltRad)
    Vec3 pivot(0.0f, QFN_Y0 + st.qfnLiftY, 0.0f);
    float c = std::cos(-st.qfnTiltRad), s = std::sin(-st.qfnTiltRad);
    auto rotX = [&](const Vec3& v, float cs, float sn) {
        return Vec3(v.x, v.y * cs - v.z * sn, v.y * sn + v.z * cs);
    };
    Vec3 lro = rotX(ro - pivot, c, s);
    Vec3 lrd = rotX(rd, c, s);
    Vec3 invD(1.0f / (std::fabs(lrd.x) < 1e-8f ? 1e-8f : lrd.x),
              1.0f / (std::fabs(lrd.y) < 1e-8f ? 1e-8f : lrd.y),
              1.0f / (std::fabs(lrd.z) < 1e-8f ? 1e-8f : lrd.z));
    Hit lh = best;
    if (hitBox(lro, lrd, invD, Vec3(-QFN_HXY, 0.0f, -QFN_HXY), Vec3(QFN_HXY, 0.90f, QFN_HXY), MAT_QFN_EPOXY, lh)) {
        // Check if underside face (-Y in local space) was hit -> gleaming gold thermal paddle texture!
        if (lh.n.y < -0.8f) lh.mat = MAT_QFN_BOT_TEX;
        // Transform hit point & normal back to world space!
        float cf = std::cos(st.qfnTiltRad), sf = std::sin(st.qfnTiltRad);
        lh.p = ro + rd * lh.t;
        lh.n = normalize(rotX(lh.n, cf, sf));
        best = lh;
    }
}

// ============================================================================
// Surrounding Real Buck Converter SMD Hardware + CNC Rails
// ============================================================================
static void intersectHardware(const Vec3& ro, const Vec3& rd, const Vec3& invD,
                              const SceneState& st, Hit& best) {
    float topY = BOARD_HY + MASK_T;

    // 1. Anodized CNC Fixture Conveyor Rails (Act 1)
    if (st.railAlpha > 0.05f) {
        hitBox(ro, rd, invD, Vec3(-48.0f, -1.7f, -BOARD_HZ - 1.75f), Vec3(48.0f, 0.90f, -BOARD_HZ - 0.02f), MAT_RAIL_ANODIZED, best);
        hitBox(ro, rd, invD, Vec3(-48.0f, -1.7f,  BOARD_HZ + 0.02f), Vec3(48.0f, 0.90f,  BOARD_HZ + 1.75f), MAT_RAIL_ANODIZED, best);
        for (int i = -10; i <= 10; ++i) {
            float rx = float(i) * 4.0f;
            hitBox(ro, rd, invD, Vec3(rx - 0.55f, 0.89f, -BOARD_HZ - 1.25f), Vec3(rx + 0.55f, 0.99f, -BOARD_HZ - 0.55f), MAT_RAIL_STEEL, best);
            hitBox(ro, rd, invD, Vec3(rx - 0.55f, 0.89f,  BOARD_HZ + 0.55f), Vec3(rx + 0.55f, 0.99f,  BOARD_HZ + 1.25f), MAT_RAIL_STEEL, best);
        }
        hitBox(ro, rd, invD, Vec3(-8.5f, -1.7f, BOARD_HZ + 1.75f), Vec3(-4.0f, -0.95f, BOARD_HZ + 4.4f), MAT_RAIL_ANODIZED, best);
        hitBox(ro, rd, invD, Vec3( 5.5f, -1.7f, BOARD_HZ + 1.75f), Vec3(10.0f, -0.95f, BOARD_HZ + 4.4f), MAT_RAIL_ANODIZED, best);
    }

    // 2. Shielded Power Inductor L1 ("2R2", centered at (9.4, 0.0), 6.2 x 6.2 x 2.8 mm!)
    {
        float cx = 9.4f, cz = 0.0f;
        hitBox(ro, rd, invD, Vec3(cx - 3.1f, topY + 0.06f, cz - 3.1f), Vec3(cx + 3.1f, topY + 2.75f, cz + 3.1f), MAT_IND_2R2, best, true, st.cutZ);
        hitBox(ro, rd, invD, Vec3(cx - 3.35f, topY, cz - 1.9f), Vec3(cx - 3.05f, topY + 1.25f, cz + 1.9f), MAT_METAL_TIN, best, true, st.cutZ);
        hitBox(ro, rd, invD, Vec3(cx + 3.05f, topY, cz - 1.9f), Vec3(cx + 3.35f, topY + 1.25f, cz + 1.9f), MAT_METAL_TIN, best, true, st.cutZ);
    }

    // 3. 6x Bulk Ceramic MLCC Capacitors C1..C6 (1206 heavy power caps!)
    static const float caps[6][2] = {
        {-8.8f, -2.1f}, {-8.8f, 2.1f}, {-12.4f, -2.1f}, {-12.4f, 2.1f}, {14.4f, -2.1f}, {14.4f, 2.1f}
    };
    for (int i = 0; i < 6; ++i) {
        float cx = caps[i][0], cz = caps[i][1];
        hitBox(ro, rd, invD, Vec3(cx - 0.72f, topY + 0.02f, cz - 0.90f), Vec3(cx + 0.72f, topY + 1.15f, cz + 0.90f), MAT_SMD_CAP_BODY, best, true, st.cutZ);
        hitBox(ro, rd, invD, Vec3(cx - 0.74f, topY,         cz - 1.48f), Vec3(cx + 0.74f, topY + 1.17f, cz - 0.89f), MAT_METAL_TIN,    best, true, st.cutZ);
        hitBox(ro, rd, invD, Vec3(cx - 0.74f, topY,         cz + 0.89f), Vec3(cx + 0.74f, topY + 1.17f, cz + 1.48f), MAT_METAL_TIN,    best, true, st.cutZ);
    }

    // 4. 4x 0603 Feedback Resistors R1..R4 ("100K")
    static const float ress[4][2] = {
        {-4.8f, -7.8f}, {-1.6f, -7.8f}, {2.2f, -7.8f}, {5.4f, -7.8f}
    };
    for (int i = 0; i < 4; ++i) {
        float rx = ress[i][0], rz = ress[i][1];
        hitBox(ro, rd, invD, Vec3(rx - 0.58f, topY + 0.02f, rz - 0.42f), Vec3(rx + 0.58f, topY + 0.54f, rz + 0.42f), MAT_SMD_RES_100K, best, true, st.cutZ);
        hitBox(ro, rd, invD, Vec3(rx - 0.92f, topY,         rz - 0.44f), Vec3(rx - 0.57f, topY + 0.56f, rz + 0.44f), MAT_METAL_TIN,    best, true, st.cutZ);
        hitBox(ro, rd, invD, Vec3(rx + 0.57f, topY,         rz - 0.44f), Vec3(rx + 0.92f, topY + 0.56f, rz + 0.44f), MAT_METAL_TIN,    best, true, st.cutZ);
    }

    // 5. Levitating QFN-32 during Act 1 reveal
    intersectLevitatingQfn(ro, rd, st, best);
}

// ============================================================================
// Seated QFN-32 Internal Metallurgical Cross-Section + 4-Layer PCB + 3x3 Vias
// + Dynamic Solder Wicking / Voiding + Bottom Tenting / Epoxy Plug!
// ============================================================================
static inline float distToNearestThermalVia(const Vec3& p, float& outVx, float& outVz) {
    float bestR = 1e9f;
    outVx = 0; outVz = 0;
    for (int ix = -1; ix <= 1; ++ix) {
        for (int iz = -1; iz <= 1; ++iz) {
            float vx = float(ix) * VIA_PITCH;
            float vz = float(iz) * VIA_PITCH;
            float r = std::sqrt((p.x - vx)*(p.x - vx) + (p.z - vz)*(p.z - vz));
            if (r < bestR) { bestR = r; outVx = vx; outVz = vz; }
        }
    }
    return bestR;
}

static inline MatId classifyBoardAndSeatedQfn(const Vec3& p, const SceneState& st) {
    if (p.z > st.cutZ || p.z < -BOARD_HZ || p.x < -BOARD_HX || p.x > BOARD_HX) return MAT_NONE;

    // ------------------------------------------------------------------
    // A. SEATED QFN-32 + SOLDER JOINT (y > BOARD_HY + MASK_T, only when qfnLiftY < 0.02!)
    // ------------------------------------------------------------------
    if (st.qfnLiftY < 0.02f && p.y > BOARD_HY + 0.032f && p.y <= QFN_Y1) {
        if (std::fabs(p.x) <= QFN_HXY && std::fabs(p.z) <= QFN_HXY) {
            // 1. QFN-32 Package Interior & Mold Compound (y in [QFN_Y0, QFN_Y1])
            if (p.y >= QFN_Y0) {
                // Exposed Copper Die-Attach Thermal Paddle at bottom of QFN
                if (p.y <= QFN_Y0 + 0.16f && std::fabs(p.x) <= EPAD_HXY && std::fabs(p.z) <= EPAD_HXY) {
                    return MAT_QFN_PADDLE;
                }
                // Silicon Power MOSFET Die bonded right onto the copper paddle!
                if (p.y > QFN_Y0 + 0.16f && p.y <= QFN_Y0 + 0.42f && std::fabs(p.x) <= 1.15f && std::fabs(p.z) <= 1.15f) {
                    return MAT_QFN_DIE;
                }
                // Perimeter silver metallic QFN leadframe terminals (left/right edges)
                if (p.y <= QFN_Y0 + 0.20f && (std::fabs(p.x) >= QFN_HXY - 0.38f || std::fabs(p.z) >= QFN_HXY - 0.38f)) {
                    return MAT_QFN_LEAD;
                }
                return MAT_QFN_EPOXY;
            }
            // 2. Molten / Reflowed Silver-Tin Solder Joint under QFN (y in [SOLDER_Y0, SOLDER_Y1])
            if (p.y >= SOLDER_Y0 && p.y < QFN_Y0) {
                // Perimeter pin solder fillets
                if (std::fabs(p.x) >= QFN_HXY - 0.44f && std::fabs(p.x) <= QFN_HXY + 0.12f) {
                    return MAT_SOLDER_JOINT;
                }
                // Central Thermal Pad Solder Joint (with real physical void cavities during solder wicking!)
                if (std::fabs(p.x) <= EPAD_HXY && std::fabs(p.z) <= EPAD_HXY) {
                    if (st.wickProgress > 0.05f) {
                        // Two dramatic hollow void cavities open directly beneath the QFN die
                        // as molten solder drains away into the open untented via barrels!
                        float vx, vz;
                        float rVia = distToNearestThermalVia(p, vx, vz);
                        // Funnel void opening right over each open via mouth + large central void pocket!
                        if (rVia < R_TVIA_IN * (1.25f * st.wickProgress)) return MAT_NONE;
                        float v1 = std::sqrt((p.x + 0.48f)*(p.x + 0.48f) * 2.2f + (p.y - 0.915f)*(p.y - 0.915f) * 58.0f);
                        float v2 = std::sqrt((p.x - 0.52f)*(p.x - 0.52f) * 2.0f + (p.y - 0.915f)*(p.y - 0.915f) * 58.0f);
                        if (v1 < 0.52f * st.wickProgress || v2 < 0.58f * st.wickProgress) return MAT_NONE;
                    }
                    return MAT_SOLDER_JOINT;
                }
            }
        }
        return MAT_NONE;
    }

    // ------------------------------------------------------------------
    // B. 4-LAYER 1.60 mm PCB SOLID VOLUME + 3x3 THERMAL VIA ARRAY
    // ------------------------------------------------------------------
    if (p.y > BOARD_HY + MASK_T || p.y < -BOARD_HY - MASK_T - 0.055f) return MAT_NONE;

    // Rounded outer PCB corners (radius 1.2 mm)
    float cx = std::max(0.0f, std::fabs(p.x) - (BOARD_HX - 1.2f));
    float cz = std::max(0.0f, std::fabs(p.z) - (BOARD_HZ - 1.2f));
    if (cx * cx + cz * cz > 1.2f * 1.2f) return MAT_NONE;

    // 4 Corner mounting holes
    float mx = std::fabs(p.x) - 15.8f, mz = std::fabs(p.z) - 9.8f;
    if (mx * mx + mz * mz < 0.78f * 0.78f) return MAT_NONE;

    // Bottom emerald solder-mask tenting cap when vias are plugged/tented!
    float vx, vz;
    float rVia = distToNearestThermalVia(p, vx, vz);
    bool inThermalViaZone = (st.viaProgress > 0.01f && rVia <= R_TVIA_OUT + 0.14f);

    if (p.y < -BOARD_HY - MASK_T) {
        // Raised smooth emerald solder-mask tent dome sealing the bottom of each thermal via!
        if (st.plugProgress > 0.05f && rVia < R_TVIA_OUT + 0.12f) {
            float dome = 0.052f * st.plugProgress * std::max(0.0f, 1.0f - (rVia / (R_TVIA_OUT + 0.12f))*(rVia / (R_TVIA_OUT + 0.12f)));
            if (p.y >= -BOARD_HY - MASK_T - dome) return MAT_MASK_TENT;
        }
        return MAT_NONE;
    }

    // Dynamic 3x3 Thermal Via Array (drilling & electroplating downward from L1 -> L4!)
    if (inThermalViaZone) {
        float drillBotY = mixf(BOARD_HY + 0.06f, -BOARD_HY - MASK_T - 0.02f, st.viaProgress);
        if (p.y >= drillBotY) {
            if (rVia < R_TVIA_IN) {
                // CASE 1: IPC-4761 Type VII Epoxy-Filled & Copper-Capped Plug (Act 4 Fix!)
                if (st.plugProgress > 0.05f) {
                    float plugTopY = mixf(-BOARD_HY, BOARD_HY - 0.045f, st.plugProgress);
                    if (p.y <= plugTopY && p.y >= -BOARD_HY) return MAT_EPOXY_PLUG;
                    if (p.y > BOARD_HY - 0.045f && p.y <= BOARD_HY + 0.036f && st.plugProgress > 0.65f) return MAT_GOLD_ENIG;
                }
                // CASE 2: Molten Silver Solder Wicking Down Open Untented Barrels (Act 4 Trap!)
                if (st.wickProgress > 0.05f) {
                    // Meniscus drains smoothly down the open barrel forming glistening hanging solder plug!
                    float wickBotY = mixf(BOARD_HY + 0.02f, -0.58f, st.wickProgress);
                    float wickTopY = mixf(BOARD_HY + 0.03f,  0.42f, st.wickProgress);
                    // Concave solder meniscus inside bore (higher near Cu walls, dipped in center!)
                    float menis = (rVia / R_TVIA_IN) * (rVia / R_TVIA_IN) * 0.14f;
                    if (p.y >= wickBotY - menis && p.y <= wickTopY + menis) return MAT_SOLDER_WICKED;
                }
                return MAT_NONE; // Open hollow via bore!
            }
            if (rVia <= R_TVIA_OUT && p.y >= -BOARD_HY - 0.025f && p.y <= BOARD_HY + 0.034f) {
                return MAT_THERMAL_VIA_CU;
            }
        }
    }

    // Top 4K Gerber Textured Layer (with golden exposed thermal pad at center!)
    if (p.y >= BOARD_HY - 0.015f) {
        if (std::fabs(p.x) <= EPAD_HXY && std::fabs(p.z) <= EPAD_HXY && p.y <= BOARD_HY + 0.036f) {
            return MAT_GOLD_ENIG;
        }
        return MAT_PCB_TOP_TEX;
    }

    // Bottom L4 Copper Spreading Plane & Satin Solder Mask
    if (p.y <= -BOARD_HY + 0.015f) {
        if (p.y >= -BOARD_HY - 0.015f) return MAT_COPPER_PLANE;
        return MAT_PCB_BOT_MASK;
    }

    // Internal Heavy 2 oz Copper Ground Spreading Planes L2 (+0.28 mm) & L3 (-0.28 mm)
    if (std::fabs(p.y - LAYER_Y[1]) <= CU_HALF || std::fabs(p.y - LAYER_Y[2]) <= CU_HALF) {
        return MAT_COPPER_PLANE;
    }

    // Solid FR-4 Glass-Epoxy Core & Prepreg Laminate
    return (std::fabs(p.y) < 0.28f) ? MAT_FR4_CORE : MAT_FR4_PREPREG;
}

static bool intersectMainSolid(const Vec3& ro, const Vec3& rd, const Vec3& invD,
                               const SceneState& st, Hit& best) {
    float maxY = (st.qfnLiftY < 0.02f) ? (QFN_Y1 + 0.01f) : (BOARD_HY + MASK_T + 0.01f);
    Vec3 bmin(-BOARD_HX - 0.01f, -BOARD_HY - MASK_T - 0.06f, -BOARD_HZ - 0.01f);
    Vec3 bmax( BOARD_HX + 0.01f,  maxY,                      st.cutZ + 0.01f);
    float t0, t1;
    if (!intersectAABB(ro, invD, bmin, bmax, t0, t1)) return false;
    t0 = std::max(t0, 0.001f);
    t1 = std::min(t1, best.t);
    if (t0 >= t1) return false;

    float t = t0, prevT = t0;
    MatId m = classifyBoardAndSeatedQfn(ro + rd * t, st);
    if (m == MAT_NONE) {
        while (t < t1) {
            Vec3 p = ro + rd * t;
            bool nearCenter = (std::fabs(p.x) < 2.9f && std::fabs(p.z) < 2.9f);
            float step = (nearCenter || std::fabs(p.z - st.cutZ) < 0.14f) ? 0.011f : 0.085f;
            if (!nearCenter && p.y > BOARD_HY + MASK_T + 0.03f) step = 0.12f;
            prevT = t;
            t += step;
            if (t > t1) t = t1;
            m = classifyBoardAndSeatedQfn(ro + rd * t, st);
            if (m != MAT_NONE) break;
            if (t >= t1) return false;
        }
        float lo = prevT, hi = t;
        for (int k = 0; k < 8; ++k) {
            float mid = 0.5f * (lo + hi);
            MatId mm = classifyBoardAndSeatedQfn(ro + rd * mid, st);
            if (mm != MAT_NONE) { hi = mid; m = mm; }
            else lo = mid;
        }
        t = hi;
    }
    if (t >= best.t) return false;
    Vec3 p = ro + rd * t;

    Vec3 n(0, 1, 0);
    const float eps = 0.006f;
    float vx, vz;
    float rVia = distToNearestThermalVia(p, vx, vz);

    if      (std::fabs(p.z - st.cutZ) < eps)                      n = Vec3(0, 0,  1);
    else if (std::fabs(p.z + BOARD_HZ) < eps)                     n = Vec3(0, 0, -1);
    else if (std::fabs(p.x - BOARD_HX) < eps)                     n = Vec3( 1, 0, 0);
    else if (std::fabs(p.x + BOARD_HX) < eps)                     n = Vec3(-1, 0, 0);
    else if (std::fabs(p.y - QFN_Y1) < eps && std::fabs(p.x) <= QFN_HXY) n = Vec3(0, 1, 0);
    else if (std::fabs(p.y - (BOARD_HY + MASK_T)) < eps && p.y <= BOARD_HY + MASK_T + 0.01f) n = Vec3(0, 1, 0);
    else if (std::fabs(p.y + (BOARD_HY + MASK_T)) < eps)          n = Vec3(0, -1, 0);
    else if (st.viaProgress > 0.05f && std::fabs(rVia - R_TVIA_IN) < 0.016f && p.y < BOARD_HY) {
        n = normalize(Vec3(vx - p.x, 0.0f, vz - p.z));
    } else {
        auto occ = [&](float dx, float dy, float dz) -> float {
            return classifyBoardAndSeatedQfn(p + Vec3(dx, dy, dz), st) != MAT_NONE ? 1.0f : 0.0f;
        };
        const float h = 0.008f;
        Vec3 g(occ(-h,0,0) - occ(h,0,0), occ(0,-h,0) - occ(0,h,0), occ(0,0,-h) - occ(0,0,h));
        if (length(g) > 1e-4f) n = normalize(g);
        else n = (dot(rd, Vec3(0,1,0)) < 0 ? Vec3(0,1,0) : Vec3(0,-1,0));
    }
    if (dot(n, rd) > 0.0f) n = -n;

    float u = (p.x + QFN_HXY) / (2.0f * QFN_HXY);
    float v = (p.z + QFN_HXY) / (2.0f * QFN_HXY);
    best = {t, p, n, m, u, v};
    return true;
}

static bool traceScene(const Vec3& ro, const Vec3& rd, const SceneState& st, Hit& hit) {
    hit.t = INF;
    hit.mat = MAT_NONE;
    Vec3 invD(1.0f / (std::fabs(rd.x) < 1e-8f ? 1e-8f : rd.x),
              1.0f / (std::fabs(rd.y) < 1e-8f ? 1e-8f : rd.y),
              1.0f / (std::fabs(rd.z) < 1e-8f ? 1e-8f : rd.z));

    intersectMainSolid(ro, rd, invD, st, hit);
    intersectHardware(ro, rd, invD, st, hit);

    // Subtle dark matte studio floor plane during Act 1
    if (st.railAlpha > 0.05f && rd.y < -0.01f) {
        float tFl = (-1.72f - ro.y) / rd.y;
        if (tFl > 0.01f && tFl < hit.t && tFl < 180.0f) {
            hit = {tFl, ro + rd * tFl, Vec3(0, 1, 0), MAT_STUDIO_FLOOR, 0, 0};
        }
    }
    return hit.mat != MAT_NONE;
}

static float computeShadow(const Vec3& p, const Vec3& ldir, const SceneState& st) {
    Vec3 ro = p + ldir * 0.025f;
    Vec3 invD(1.0f / (std::fabs(ldir.x) < 1e-8f ? 1e-8f : ldir.x),
              1.0f / (std::fabs(ldir.y) < 1e-8f ? 1e-8f : ldir.y),
              1.0f / (std::fabs(ldir.z) < 1e-8f ? 1e-8f : ldir.z));
    Hit sh; sh.t = 18.0f; sh.mat = MAT_NONE;
    intersectHardware(ro, ldir, invD, st, sh);
    if (sh.mat != MAT_NONE) return 0.42f;
    if (p.y < -1.65f) {
        float t0, t1;
        if (intersectAABB(ro, invD, Vec3(-BOARD_HX, -BOARD_HY, -BOARD_HZ), Vec3(BOARD_HX, BOARD_HY, st.cutZ), t0, t1)) {
            return 0.30f;
        }
    }
    return 1.0f;
}

// ============================================================================
// Calibrated Physical Thermal-Conduction Emissive Tint (FLIR / Icepak Studio!)
// ZERO cartoon flames — subtle realistic internal thermal glow inside Cu/Si/FR4!
// ============================================================================
static inline Vec3 evalThermalTint(const Vec3& p, MatId mat, const SceneState& st) {
    if (st.heatVis < 0.01f) return Vec3(0, 0, 0);
    float heatLevel = clampf((st.liveTjC - 35.0f) / 100.0f, 0.0f, 1.0f);
    if (heatLevel < 0.02f) return Vec3(0, 0, 0);

    // Compute normalized local temperature field T(x, y) in [0, 1]
    float rLat = std::fabs(p.x);
    float T_trap = 0.0f;   // 0-via case: heat trapped fiercely in QFN die & top FR-4 skin!
    float T_spread = 0.0f; // 3x3-via case: heat drains cleanly down Cu vias & spreads across L2-L4!

    // 1. 0-via trapped temperature distribution (peak 1.0 at die, sharp steep drop across FR-4!)
    {
        float dy = std::max(0.0f, 1.15f - p.y);
        T_trap = std::exp(-dy * 1.95f) * std::exp(-(rLat * rLat) / 4.2f);
        if (mat == MAT_QFN_DIE || mat == MAT_QFN_PADDLE) T_trap = std::max(T_trap, 0.96f);
    }
    // 2. 3x3-via cooled & spread temperature distribution (cooler peak 0.56 at die, warm even glow in vias & L2-L4 planes!)
    {
        float vx, vz;
        float rVia = distToNearestThermalVia(p, vx, vz);
        float inPlane = (mat == MAT_COPPER_PLANE) ? 1.0f : 0.0f;
        float inVia   = (mat == MAT_THERMAL_VIA_CU) ? 1.0f : 0.0f;
        float base = 0.54f * std::exp(-(rLat * rLat) / 14.0f) * std::exp(-std::max(0.0f, 1.15f - p.y) * 0.42f);
        if (inVia > 0.5f) {
            float flowPulse = 0.86f + 0.14f * std::sin(p.y * 5.0f + st.t * 5.5f);
            base = std::max(base, 0.62f * flowPulse);
        }
        if (inPlane > 0.5f) {
            float spreadPulse = 0.88f + 0.12f * std::sin(rLat * 2.4f - st.t * 4.5f);
            base = std::max(base, 0.56f * std::exp(-rLat * 0.20f) * spreadPulse);
        }
        if (mat == MAT_QFN_DIE || mat == MAT_QFN_PADDLE) base = 0.58f;
        T_spread = base;
    }

    float T = mixf(T_trap, T_spread, st.coolProgress) * heatLevel;
    // Calibrated FLIR studio thermal gradient:
    //   0.00 -> cool transparent
    //   0.46 -> calm safe ~98 C warm gold-amber (Act 3 cooled state)
    //   0.78 -> hot burnt orange (~118 C)
    //   1.00 -> critical 132.5 C deep crimson-red (Act 2 0-via heat trap!)
    Vec3 colCool(0.00f, 0.00f, 0.00f);
    Vec3 colWarm(0.88f, 0.54f, 0.10f); // calm safe 98 C warm amber
    Vec3 colOrng(0.98f, 0.28f, 0.06f); // warning 118 C orange
    Vec3 colHot (1.00f, 0.06f, 0.05f); // critical 132.5 C overheat crimson!
    Vec3 thermalCol;
    if (T < 0.48f) {
        thermalCol = mix3(colCool, colWarm, T / 0.48f);
    } else if (T < 0.76f) {
        thermalCol = mix3(colWarm, colOrng, (T - 0.48f) / 0.28f);
    } else {
        thermalCol = mix3(colOrng, colHot, clampf((T - 0.76f) / 0.24f, 0.0f, 1.0f));
    }
    float strength = (mat == MAT_QFN_EPOXY) ? 0.16f : ((mat == MAT_FR4_CORE || mat == MAT_FR4_PREPREG) ? 0.36f : 0.78f);
    return thermalCol * (st.heatVis * strength);
}

static inline Vec3 studioBackdrop(float u, float v) {
    float dx = (u - 0.5f) * 1.1f;
    float dy = (v - 0.48f) * 1.25f;
    float g = std::exp(-(dx * dx + dy * dy) * 2.0f);
    return mix3(Vec3(0.011f, 0.018f, 0.016f), Vec3(0.056f, 0.088f, 0.072f), g);
}

static inline Vec3 studioEnvReflect(const Vec3& R) {
    Vec3 base = mix3(Vec3(0.05f, 0.07f, 0.06f), Vec3(0.20f, 0.24f, 0.22f), clampf(0.5f + 0.5f * R.y, 0.0f, 1.0f));
    float sb1 = std::pow(std::max(0.0f, dot(R, normalize(Vec3(0.45f, 0.80f, 0.40f)))), 14.0f);
    float sb2 = std::pow(std::max(0.0f, dot(R, normalize(Vec3(-0.75f, 0.50f, 0.45f)))), 10.0f);
    float rim = std::pow(std::max(0.0f, dot(R, normalize(Vec3(0.14f, -0.22f, 0.96f)))), 10.0f);
    return base + Vec3(1.55f, 1.48f, 1.36f) * sb1 + Vec3(0.70f, 0.82f, 0.88f) * sb2 + Vec3(1.25f, 1.18f, 1.02f) * rim;
}

static inline Vec3 shadeHit(const Hit& h, const Vec3& rd, const SceneState& st) {
    Vec3 albedo(0.5f, 0.5f, 0.5f);
    float rough = 0.45f;
    float metal = 0.0f;
    Vec3 N = h.n;
    const Vec3& p = h.p;

    switch (h.mat) {
        case MAT_PCB_TOP_TEX: {
            float u = (p.x + BOARD_HX) / (2.0f * BOARD_HX);
            float v = (p.z + BOARD_HZ) / (2.0f * BOARD_HZ);
            albedo = gPcbAlbedo.sample(u, v);
            float mMask = gPcbMetal.sample(u, v);
            metal = mMask * 0.95f;
            rough = mixf(0.28f, 0.15f, mMask);
            if (N.y > 0.85f) {
                const float du = 1.0f / 2048.0f, dv = 1.0f / 1365.0f;
                float hx = gPcbHeight.sample(u + du, v) - gPcbHeight.sample(u - du, v);
                float hz = gPcbHeight.sample(u, v + dv) - gPcbHeight.sample(u, v - dv);
                N = normalize(Vec3(-hx * 1.45f, 1.0f, -hz * 1.45f));
            }
            break;
        }
        case MAT_PCB_BOT_MASK:
            albedo = Vec3(0.026f, 0.195f, 0.088f);
            rough = 0.24f;
            break;
        case MAT_MASK_TENT:
            // Raised emerald LPI solder-mask tent dome sealing bottom via opening
            albedo = Vec3(0.036f, 0.285f, 0.125f);
            rough = 0.18f;
            break;
        case MAT_FR4_CORE: {
            float w = 0.5f + 0.5f * std::sin(p.x * 28.0f) * std::sin(p.y * 42.0f + std::sin(p.z * 20.0f));
            albedo = Vec3(0.32f, 0.28f, 0.11f) * (0.90f + 0.14f * w);
            rough = 0.62f;
            break;
        }
        case MAT_FR4_PREPREG: {
            float w = 0.5f + 0.5f * std::sin(p.x * 34.0f + 1.0f) * std::sin(p.y * 48.0f);
            albedo = Vec3(0.42f, 0.37f, 0.16f) * (0.92f + 0.12f * w);
            rough = 0.58f;
            break;
        }
        case MAT_COPPER_PLANE:
        case MAT_THERMAL_VIA_CU:
        case MAT_QFN_PADDLE:
            albedo = Vec3(0.88f, 0.47f, 0.22f);
            rough = 0.18f; metal = 0.96f;
            break;
        case MAT_GOLD_ENIG:
            albedo = Vec3(0.96f, 0.77f, 0.28f);
            rough = 0.14f; metal = 0.98f;
            break;
        case MAT_SOLDER_JOINT:
        case MAT_SOLDER_WICKED:
            // Mirror-bright molten/reflowed SAC305 tin-silver solder alloy!
            albedo = Vec3(0.86f, 0.88f, 0.91f);
            rough = (h.mat == MAT_SOLDER_WICKED) ? 0.10f : 0.14f;
            metal = 0.98f;
            break;
        case MAT_EPOXY_PLUG:
            // IPC-4761 Type VII deep slate-graphite thermally stable epoxy resin plug
            albedo = Vec3(0.055f, 0.070f, 0.085f);
            rough = 0.52f;
            break;
        case MAT_QFN_EPOXY:
            albedo = (N.y > 0.85f) ? gQfnTop.sample(h.u, h.v) : Vec3(0.022f, 0.025f, 0.028f);
            rough = 0.38f;
            break;
        case MAT_QFN_BOT_TEX: {
            albedo = gQfnBot.sample(h.u, h.v);
            float lum = 0.3f * albedo.x + 0.59f * albedo.y + 0.11f * albedo.z;
            if (lum > 0.15f) {
                albedo = Vec3(std::min(1.0f, albedo.x * 1.45f), std::min(1.0f, albedo.y * 1.38f), std::min(1.0f, albedo.z * 1.25f));
                metal = 0.94f;
                rough = 0.18f;
            } else {
                metal = 0.0f;
                rough = 0.38f;
            }
            break;
        }
        case MAT_QFN_DIE:
            // Gleaming dark blue-silver monocrystalline silicon power MOSFET die!
            albedo = Vec3(0.28f, 0.33f, 0.42f);
            rough = 0.12f; metal = 0.88f;
            break;
        case MAT_QFN_LEAD:
        case MAT_METAL_TIN:
            albedo = Vec3(0.85f, 0.87f, 0.90f);
            rough = 0.15f; metal = 0.97f;
            break;
        case MAT_IND_2R2:
            albedo = (N.y > 0.85f) ? gInd2R2.sample(h.u, h.v) : Vec3(0.042f, 0.046f, 0.050f);
            rough = 0.48f;
            break;
        case MAT_SMD_RES_100K:
            albedo = (N.y > 0.85f) ? gSmd100K.sample(h.u, h.v) : Vec3(0.55f, 0.50f, 0.44f);
            rough = 0.36f;
            break;
        case MAT_SMD_CAP_BODY:
            albedo = Vec3(0.48f, 0.33f, 0.18f);
            rough = 0.30f;
            break;
        case MAT_RAIL_ANODIZED:
            albedo = Vec3(0.055f, 0.068f, 0.076f);
            rough = 0.34f; metal = 0.72f;
            break;
        case MAT_RAIL_STEEL:
            albedo = Vec3(0.72f, 0.75f, 0.78f);
            rough = 0.20f; metal = 0.94f;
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

    Vec3 V = -rd;
    Vec3 L1 = normalize(Vec3(0.42f, 0.78f, 0.54f));
    Vec3 L2 = normalize(Vec3(-0.76f, 0.42f, 0.48f));
    Vec3 L3 = normalize(Vec3(0.10f, -0.60f, 0.78f));

    float sh = computeShadow(p, L1, st);
    float ao = 1.0f;
    if (st.viaProgress > 0.05f && p.z < -0.02f && p.y < BOARD_HY + 0.05f && p.y > -BOARD_HY - 0.05f) {
        float vx, vz;
        if (distToNearestThermalVia(p, vx, vz) < R_TVIA_OUT + 0.04f) {
            ao = mixf(0.54f, 1.0f, clampf((p.z + R_TVIA_IN) / R_TVIA_IN, 0.0f, 1.0f));
        }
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
    col = col + evalLight(L3, Vec3(1.18f, 1.14f, 1.06f), 1.0f);

    Vec3 R = normalize(N * (2.0f * dot(N, V)) - V);
    Vec3 env = studioEnvReflect(R);
    Vec3 F0 = mix3(Vec3(0.04f, 0.04f, 0.04f), albedo, metal);
    float fresV = std::pow(1.0f - std::max(0.0f, dot(N, V)), 5.0f);
    Vec3 Fv = F0 + (Vec3(1, 1, 1) - F0) * fresV * (1.0f - rough);
    col = col + (albedo * (1.0f - metal) * 0.15f + Fv * env * (1.0f - rough * 0.62f) * 0.52f) * ao;

    return col + evalThermalTint(p, h.mat, st);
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
            if (traceScene(cam.pos, rd, st, hit)) {
                hdr[y * W + x] = shadeHit(hit, rd, st);
                matBuf[y * W + x] = int(hit.mat);
            } else {
                hdr[y * W + x] = studioBackdrop(u, v);
                matBuf[y * W + x] = 0;
            }
        }
    }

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
        {"DIE",    Vec3( 0.00f, QFN_Y0 + 0.30f, 0.0f)},
        {"SOLDER", Vec3(-0.50f, 0.91f,          0.0f)},
        {"VIA_C",  Vec3( 0.00f, 0.00f,          0.0f)},
        {"VIA_R",  Vec3( 1.00f, 0.05f,          0.0f)},
        {"L2",     Vec3( 2.00f, LAYER_Y[1],     0.0f)},
        {"L4",     Vec3(-1.80f, LAYER_Y[3],     0.0f)},
        {"TENT",   Vec3( 0.00f, -BOARD_HY - 0.06f, 0.0f)},
        {"EPAD_U", Vec3( 0.00f, QFN_Y0 + st.qfnLiftY, 0.0f)},
    };
    std::printf("{\"t\":%.3f,\"liveTjC\":%.2f,\"viaProgress\":%.4f,\"coolProgress\":%.4f,\"wickProgress\":%.4f,\"plugProgress\":%.4f,\"pts\":{",
                t, st.liveTjC, st.viaProgress, st.coolProgress, st.wickProgress, st.plugProgress);
    for (int i = 0; i < 8; ++i) {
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
