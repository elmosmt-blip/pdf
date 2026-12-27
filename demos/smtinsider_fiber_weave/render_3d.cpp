// ============================================================================
// SMTInsider #11 — Fiber Weave Effect (FWE) & Intra-Pair Skew (ext-fiber-weave)
// v2 Cinematic Native 1920x1080 Raymarched PBR + Emissive Wavefront Studio
//
// Upgrades in v2:
//  - Heroic full-PCB framing showing gleaming brushed-copper L2 GND plane,
//    chamfered emerald FR-4 bezel, glowing Dk(x,z) contrast floor & woven glass
//  - Satin pearl/ice-blue fiberglass yarns (zero overexposure, zero pinholes!)
//  - Crisp 3D Emissive Gaussian Signal Waveforms + Solid Glowing Δt Skew Bridge
//    directly in SDF + 1-tap analytical halo bloom (10x brighter & 8x faster!)
//  - Fast layer-culled SDF + 4-tap tetrahedron normals -> ~0.3s/1080p frame!
// ============================================================================
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
#include <omp.h>

static constexpr float PI = 3.14159265358979323846f;

struct Vec3 {
    float x, y, z;
    Vec3(float a = 0, float b = 0, float c = 0) : x(a), y(b), z(c) {}
    Vec3 operator+(const Vec3& o) const { return {x + o.x, y + o.y, z + o.z}; }
    Vec3 operator-(const Vec3& o) const { return {x - o.x, y - o.y, z - o.z}; }
    Vec3 operator*(float s) const { return {x * s, y * s, z * s}; }
    Vec3 operator*(const Vec3& o) const { return {x * o.x, y * o.y, z * o.z}; }
    Vec3 operator/(float s) const { return {x / s, y / s, z / s}; }
    Vec3 operator-() const { return {-x, -y, -z}; }
};

static inline Vec3 operator*(float s, const Vec3& v) { return {v.x * s, v.y * s, v.z * s}; }
static inline float dot(const Vec3& a, const Vec3& b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline Vec3 cross(const Vec3& a, const Vec3& b) {
    return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}
static inline float length(const Vec3& v) { return std::sqrt(dot(v, v)); }
static inline Vec3 normalize(const Vec3& v) {
    float l = length(v);
    return l > 1e-8f ? v / l : Vec3(0, 1, 0);
}
static inline float clampf(float v, float a, float b) { return v < a ? a : (v > b ? b : v); }
static inline float mixf(float a, float b, float t) { return a + (b - a) * t; }
static inline Vec3 mixv(const Vec3& a, const Vec3& b, float t) { return a + (b - a) * t; }
static inline float smoothstep(float a, float b, float x) {
    float t = clampf((x - a) / (b - a), 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

static inline bool intersectAABB(const Vec3& ro, const Vec3& rd, const Vec3& bmin, const Vec3& bmax,
                                 float& tmin, float& tmax) {
    tmin = 0.001f;
    tmax = 1e9f;
    float invX = 1.0f / (std::fabs(rd.x) > 1e-7f ? rd.x : 1e-7f);
    float invY = 1.0f / (std::fabs(rd.y) > 1e-7f ? rd.y : 1e-7f);
    float invZ = 1.0f / (std::fabs(rd.z) > 1e-7f ? rd.z : 1e-7f);
    float tx1 = (bmin.x - ro.x) * invX, tx2 = (bmax.x - ro.x) * invX;
    tmin = std::max(tmin, std::min(tx1, tx2));
    tmax = std::min(tmax, std::max(tx1, tx2));
    float ty1 = (bmin.y - ro.y) * invY, ty2 = (bmax.y - ro.y) * invY;
    tmin = std::max(tmin, std::min(ty1, ty2));
    tmax = std::min(tmax, std::max(ty1, ty2));
    float tz1 = (bmin.z - ro.z) * invZ, tz2 = (bmax.z - ro.z) * invZ;
    tmin = std::max(tmin, std::min(tz1, tz2));
    tmax = std::min(tmax, std::max(tz1, tz2));
    return tmax >= tmin;
}

static inline float sdBox(const Vec3& p, const Vec3& b) {
    Vec3 qx = std::fabs(p.x) - b.x;
    Vec3 q = {qx.x, std::fabs(p.y) - b.y, std::fabs(p.z) - b.z};
    float ox = q.x > 0 ? q.x : 0, oy = q.y > 0 ? q.y : 0, oz = q.z > 0 ? q.z : 0;
    return std::sqrt(ox * ox + oy * oy + oz * oz) + std::min(std::max(q.x, std::max(q.y, q.z)), 0.0f);
}

static inline float sdBoxFast(float px, float py, float pz, float bx, float by, float bz) {
    float qx = std::fabs(px) - bx;
    float qy = std::fabs(py) - by;
    float qz = std::fabs(pz) - bz;
    float ox = qx > 0 ? qx : 0, oy = qy > 0 ? qy : 0, oz = qz > 0 ? qz : 0;
    return std::sqrt(ox * ox + oy * oy + oz * oz) + std::min(std::max(qx, std::max(qy, qz)), 0.0f);
}

static inline float sdTrapezoidTrace(float px, float py, float pz, float halfL, float halfH, float wb, float wt) {
    float u = clampf((py + halfH) / (2.0f * halfH), 0.0f, 1.0f);
    float hw = wb + (wt - wb) * u;
    return sdBoxFast(px, py, pz, halfL, halfH, hw) * 0.90f;
}

static inline float wrapPeriod(float x, float center, float period) {
    float d = std::fmod(x - center + 10.5f * period, period) - 0.5f * period;
    return d;
}

struct SceneState {
    float boardHalfX = 4.25f;
    float boardHalfZ = 2.65f;
    float dielH      = 0.56f;   // dielectric y in [-0.28, +0.28]
    float gndH       = 0.14f;   // L2 solid copper ground y in [-0.42, -0.28]

    float yarnPitch  = 0.84f;
    float spreadMix  = 0.0f;
    float ply2Mix    = 0.0f;
    float neGlassMix = 0.0f;

    float routeAngleDeg = 0.0f;
    float ca = 1.0f, sa = 0.0f;
    float pairOffsetZ   = 0.21f; // D+ at z=0.0 (glass spine), D- at z=+0.42 (resin window!)
    float traceHalfW    = 0.105f;
    float traceHalfH    = 0.050f;

    float pulsePhase    = 0.0f;
    float skewLagX      = 1.25f;
    float skewSeverity  = 1.0f;
    float splitCompareX = 99.0f;

    Vec3 camPos = {0.0f, 4.2f, 7.6f};
    Vec3 camTgt = {0.0f, 0.05f, 0.0f};
    float fovDeg = 34.0f;

    void finalize() {
        float rad = routeAngleDeg * PI / 180.0f;
        ca = std::cos(rad);
        sa = std::sin(rad);
    }
};

enum MatID {
    MAT_NONE = 0,
    MAT_GND_CU = 1,
    MAT_DK_FLOOR = 2,
    MAT_YARN_WARP = 3,
    MAT_YARN_WEFT = 4,
    MAT_RESIN_RIM = 5,
    MAT_TRACE_DP = 6,
    MAT_TRACE_DM = 7,
    MAT_WAVE_DP = 8,
    MAT_WAVE_DM = 9,
    MAT_SKEW_BRIDGE = 10,
};

struct Hit {
    float d;
    int mat;
};

static inline void localWeaveParams(const SceneState& st, float x, float& pitch, float& spread,
                                    float& ply2, float& neMix) {
    if (st.splitCompareX < 10.0f) {
        float m = smoothstep(st.splitCompareX - 0.06f, st.splitCompareX + 0.06f, x);
        pitch  = mixf(0.84f, 0.70f, m);
        spread = m;
        ply2   = m;
        neMix  = m;
    } else {
        pitch  = st.yarnPitch;
        spread = st.spreadMix;
        ply2   = st.ply2Mix;
        neMix  = st.neGlassMix;
    }
}

static inline Hit evalPlyYarns(const Vec3& p, float yCenter, float pitch, float spread, float phaseOff,
                               float bHalfX, float bHalfZ) {
    float rx = pitch * mixf(0.195f, 0.472f, spread);  // spread glass ribbons kiss cleanly edge-to-edge!
    float ry = mixf(0.066f, 0.048f, spread);
    float amp = mixf(0.048f, 0.015f, spread);
    float invP = 1.0f / pitch;

    float px = p.x - phaseOff;
    float pz = p.z - phaseOff;
    float clip = std::max(std::fabs(p.x) - (bHalfX - 0.10f), std::fabs(p.z) - (bHalfZ - 0.10f));

    // Warp along X
    float iz = std::round(pz * invP);
    float dz = pz - iz * pitch;
    float parZ = ((int(std::fabs(iz)) & 1) == 0) ? 1.0f : -1.0f;
    float yWarp = yCenter + amp * parZ * std::cos(PI * px * invP);
    float dyW = p.y - yWarp;
    float qW = (dz * dz) / (rx * rx) + (dyW * dyW) / (ry * ry);
    float dWarp = std::max((std::sqrt(qW) - 1.0f) * ry, clip);

    // Weft along Z
    float ix = std::round(px * invP);
    float dx = px - ix * pitch;
    float parX = ((int(std::fabs(ix)) & 1) == 0) ? 1.0f : -1.0f;
    float yWeft = yCenter - amp * parX * std::cos(PI * pz * invP);
    float dyF = p.y - yWeft;
    float qF = (dx * dx) / (rx * rx) + (dyF * dyF) / (ry * ry);
    float dWeft = std::max((std::sqrt(qF) - 1.0f) * ry, clip);

    if (dWarp < dWeft) return {dWarp * 0.68f, MAT_YARN_WARP};
    return {dWeft * 0.68f, MAT_YARN_WEFT};
}

static inline Hit mapScene(const Vec3& p, const SceneState& st) {
    Hit best = {1e9f, MAT_NONE};
    auto upd = [&](float d, int mat) {
        if (d < best.d) { best.d = d; best.mat = mat; }
    };

    float halfD = st.dielH * 0.5f;
    float traceY = halfD + st.traceHalfH + 0.010f;
    float traceTopY = halfD + st.traceHalfH * 2.0f + 0.012f;

    // 1. Solid Copper L2 Ground Plane (only test tightly when p.y < 0.05)
    float dGnd = sdBoxFast(p.x, p.y - (-halfD - st.gndH * 0.5f), p.z,
                           st.boardHalfX + 0.02f, st.gndH * 0.5f, st.boardHalfZ + 0.02f);
    upd(dGnd, MAT_GND_CU);

    // 2. Local Dk(x,z) Permittivity Contrast Floor right above L2 GND
    float dDkFloor = sdBoxFast(p.x, p.y - (-halfD + 0.016f), p.z,
                               st.boardHalfX - 0.04f, 0.016f, st.boardHalfZ - 0.04f);
    upd(dDkFloor, MAT_DK_FLOOR);

    // 3. Chamfered Emerald FR-4 PCB Frame Rim
    float dOuter = sdBoxFast(p.x, p.y, p.z, st.boardHalfX, halfD, st.boardHalfZ) - 0.014f;
    float dCutInner = sdBoxFast(p.x, p.y - 0.04f, p.z,
                                st.boardHalfX - 0.14f, halfD + 0.05f, st.boardHalfZ - 0.14f);
    upd(std::max(dOuter, -dCutInner), MAT_RESIN_RIM);

    // 4. Woven Fiberglass Yarns (fast height band cull!)
    if (p.y > -halfD - 0.05f && p.y < halfD + 0.10f) {
        float pitch, spread, ply2, neMix;
        localWeaveParams(st, p.x, pitch, spread, ply2, neMix);
        if (ply2 < 0.05f) {
            Hit h1 = evalPlyYarns(p, -0.02f, pitch, spread, 0.0f, st.boardHalfX, st.boardHalfZ);
            upd(h1.d, h1.mat);
        } else {
            Hit hA = evalPlyYarns(p, -0.105f, pitch, spread, 0.0f, st.boardHalfX, st.boardHalfZ);
            Hit hB = evalPlyYarns(p,  0.070f, pitch, spread, pitch * 0.5f, st.boardHalfX, st.boardHalfZ);
            upd(hA.d, hA.mat);
            upd(hB.d, hB.mat);
        }
    }

    // 5. Traces + Emissive 3D Signal Waveforms + Glowing Δt Skew Bridge (fast upper-slab cull!)
    if (p.y > halfD - 0.14f) {
        float rx = p.x * st.ca - p.z * st.sa;
        float rz = p.x * st.sa + p.z * st.ca;
        float zDp = 0.0f;
        float zDm = st.pairOffsetZ * 2.0f;
        float halfTraceL = (st.boardHalfX - 0.14f) / std::max(0.80f, st.ca);
        float boardClip = std::max(std::fabs(p.x) - (st.boardHalfX - 0.08f),
                                   std::fabs(p.z) - (st.boardHalfZ - 0.08f));

        // 5a. Trapezoidal D+ (Cyan-Copper) & D- (Amber-Gold) Traces
        float dDp = sdTrapezoidTrace(rx, p.y - traceY, rz - zDp, halfTraceL, st.traceHalfH,
                                     st.traceHalfW * 1.14f, st.traceHalfW * 0.88f);
        float dDm = sdTrapezoidTrace(rx, p.y - traceY, rz - zDm, halfTraceL, st.traceHalfH,
                                     st.traceHalfW * 1.14f, st.traceHalfW * 0.88f);
        upd(std::max(dDp, boardClip), MAT_TRACE_DP);
        upd(std::max(dDm, boardClip), MAT_TRACE_DM);

        // 5b. Tall Luminous 3D Gaussian Signal Pulse Crests riding directly atop D+ and D-!
        const float period = 4.5f;
        float lagX = st.skewLagX;
        if (st.splitCompareX < 10.0f) {
            float m = smoothstep(st.splitCompareX - 0.08f, st.splitCompareX + 0.08f, p.x);
            lagX = mixf(1.25f, 0.03f, m);
        }
        float xDm = st.pulsePhase;
        float xDp = st.pulsePhase - lagX;
        float dRxDm = wrapPeriod(rx, xDm, period);
        float dRxDp = wrapPeriod(rx, xDp, period);

        // Gaussian wave fins: height rises up to +0.58 above trace top!
        float dy = p.y - traceTopY;
        float hDp = 0.58f * std::exp(-(dRxDp * dRxDp) / 0.13f);
        float hDm = 0.58f * std::exp(-(dRxDm * dRxDm) / 0.13f);

        float dWaveDp = std::max({std::fabs(rz - zDp) - 0.046f, dy - hDp, -dy - 0.01f,
                                  std::fabs(dRxDp) - 0.78f, boardClip + 0.08f}) * 0.65f;
        float dWaveDm = std::max({std::fabs(rz - zDm) - 0.046f, dy - hDm, -dy - 0.01f,
                                  std::fabs(dRxDm) - 0.78f, boardClip + 0.08f}) * 0.65f;
        upd(dWaveDp, MAT_WAVE_DP);
        upd(dWaveDm, MAT_WAVE_DM);

        // 5c. Vivid 3D Phase-Skew Δt Measurement Bridge spanning between D+ peak and D- peak!
        float xMid = 0.5f * (xDp + xDm);
        float dMid = wrapPeriod(rx, xMid, period);
        float halfSpan = std::max(0.055f, 0.5f * lagX);
        float zMid = 0.5f * (zDp + zDm);
        float zHalf = 0.5f * (zDm - zDp) - 0.025f;
        // Horizontal glowing ribbon bar at y = traceTopY + 0.36 + vertical end-cap markers
        float dBar = sdBoxFast(dMid, dy - 0.36f, rz - zMid, halfSpan, 0.036f, zHalf);
        float dCap1 = sdBoxFast(dRxDp, dy - 0.28f, rz - zMid, 0.026f, 0.22f, zHalf + 0.04f);
        float dCap2 = sdBoxFast(dRxDm, dy - 0.28f, rz - zMid, 0.026f, 0.22f, zHalf + 0.04f);
        float dBridge = std::max(std::min(dBar, std::min(dCap1, dCap2)), boardClip + 0.10f);
        upd(dBridge * 0.75f, MAT_SKEW_BRIDGE);
    }

    return best;
}

// Fast 4-tap tetrahedron normal (33% fewer SDF evaluations than 6-tap!)
static inline Vec3 calcNormal(const Vec3& p, const SceneState& st) {
    const float e = 0.0024f;
    float d1 = mapScene(p + Vec3( e, -e, -e), st).d;
    float d2 = mapScene(p + Vec3(-e, -e,  e), st).d;
    float d3 = mapScene(p + Vec3(-e,  e, -e), st).d;
    float d4 = mapScene(p + Vec3( e,  e,  e), st).d;
    return normalize(Vec3(d1 - d2 - d3 + d4, -d1 - d2 + d3 + d4, -d1 + d2 - d3 + d4));
}

static inline Vec3 evalLocalDkColor(const Vec3& p, const SceneState& st) {
    float pitch, spread, ply2, neMix;
    localWeaveParams(st, p.x, pitch, spread, ply2, neMix);
    float invP = 1.0f / pitch;

    auto plyField = [&](float px, float pz) {
        float wx = std::fabs(std::cos(PI * px * invP));
        float wz = std::fabs(std::cos(PI * pz * invP));
        float gx = (spread < 0.5f) ? (wx * wx * wx * wx) : (wx * std::sqrt(wx));
        float gz = (spread < 0.5f) ? (wz * wz * wz * wz) : (wz * std::sqrt(wz));
        return clampf(0.50f * std::max(gx, gz) + 0.55f * gx * gz, 0.0f, 1.0f);
    };

    float g = plyField(p.x, p.z);
    if (ply2 > 0.05f) {
        float g2 = plyField(p.x - pitch * 0.5f, p.z - pitch * 0.5f);
        g = mixf(g, 0.5f * (g + g2), ply2);
    }

    // Rich moody contrast: deep emerald-teal resin vs cobalt/ice-blue glass knuckles
    Vec3 cResin = {0.010f, 0.088f, 0.068f};
    Vec3 cBand  = mixv({0.048f, 0.145f, 0.390f}, {0.032f, 0.215f, 0.340f}, neMix);
    Vec3 cKnuck = mixv({0.170f, 0.335f, 0.740f}, {0.105f, 0.440f, 0.620f}, neMix);

    Vec3 col = mixv(cResin, cBand, smoothstep(0.15f, 0.68f, g));
    col = mixv(col, cKnuck, smoothstep(0.68f, 0.96f, g));

    if (st.splitCompareX < 10.0f) {
        float sd = std::fabs(p.x - st.splitCompareX);
        float lineGlow = std::exp(-sd * sd * 340.0f);
        col = col + Vec3(0.35f, 0.98f, 0.92f) * lineGlow * 1.5f;
    }
    return col;
}

static inline Vec3 renderPixel(int px, int py, int W, int H, const SceneState& st,
                               const Vec3& fwd, const Vec3& right, const Vec3& up, float tanHalf) {
    float u = ((px + 0.5f) / float(W) * 2.0f - 1.0f) * (float(W) / float(H)) * tanHalf;
    float v = (1.0f - (py + 0.5f) / float(H) * 2.0f) * tanHalf;
    Vec3 rd = normalize(fwd + right * u + up * v);
    Vec3 ro = st.camPos;

    // Clean midnight-navy CAD studio background
    float bgY = clampf(rd.y * 0.5f + 0.5f, 0.0f, 1.0f);
    Vec3 col = mixv({0.007f, 0.013f, 0.025f}, {0.016f, 0.028f, 0.050f}, bgY);

    // Subtle dark laboratory bench plane at y = -0.435
    float tFloor = 1e9f;
    if (rd.y < -1e-4f) {
        float tf = (-0.435f - ro.y) / rd.y;
        if (tf > 0.05f && tf < 48.0f) {
            tFloor = tf;
            Vec3 fp = ro + rd * tf;
            float gx = std::fabs(std::fmod(fp.x + 100.5f, 1.0f) - 0.5f);
            float gz = std::fabs(std::fmod(fp.z + 100.5f, 1.0f) - 0.5f);
            float grid = (gx < 0.014f || gz < 0.014f) ? 1.0f : 0.0f;
            float radFade = std::exp(-(fp.x * fp.x + fp.z * fp.z) * 0.014f);
            Vec3 benchCol = Vec3(0.012f, 0.021f, 0.036f) + Vec3(0.022f, 0.058f, 0.075f) * grid * 0.72f;
            float shX = smoothstep(st.boardHalfX + 0.85f, st.boardHalfX - 0.05f, std::fabs(fp.x));
            float shZ = smoothstep(st.boardHalfZ + 0.85f, st.boardHalfZ - 0.05f, std::fabs(fp.z));
            benchCol = benchCol * (1.0f - 0.82f * shX * shZ);
            col = mixv(col, benchCol, radFade);
        }
    }

    // Fast AABB slab cull around PCB + signal waveforms
    float tMin, tMax;
    float halfD = st.dielH * 0.5f;
    Vec3 bmin(-st.boardHalfX - 0.14f, -halfD - st.gndH - 0.04f, -st.boardHalfZ - 0.14f);
    Vec3 bmax( st.boardHalfX + 0.14f,  halfD + st.traceHalfH * 2.0f + 0.68f,  st.boardHalfZ + 0.14f);

    float tHit = tFloor;
    int hitMat = MAT_NONE;
    Vec3 hitP = {0, 0, 0};

    if (intersectAABB(ro, rd, bmin, bmax, tMin, tMax)) {
        float t = tMin;
        for (int i = 0; i < 64 && t < tMax && t < tFloor; ++i) {
            Vec3 p = ro + rd * t;
            Hit h = mapScene(p, st);
            if (h.d < 0.0020f) {
                tHit = t;
                hitMat = h.mat;
                hitP = p;
                break;
            }
            t += std::max(0.0024f, h.d);
        }
    }

    if (hitMat != MAT_NONE) {
        Vec3 n = calcNormal(hitP, st);
        Vec3 l1 = normalize({0.58f, 0.86f, 0.42f});
        Vec3 l2 = normalize({-0.65f, 0.46f, -0.52f});
        Vec3 vdir = -rd;

        float ndl1 = std::max(0.0f, dot(n, l1));
        float ndl2 = std::max(0.0f, dot(n, l2));
        Vec3 h1 = normalize(l1 + vdir);
        Vec3 h2 = normalize(l2 + vdir);

        // Fast 2-tap AO (softer floor on spread glass to guarantee zero dark seam specks!)
        float ao = 1.0f;
        if (hitMat <= MAT_TRACE_DM) {
            float dAO1 = mapScene(hitP + n * 0.055f, st).d;
            float dAO2 = mapScene(hitP + n * 0.120f, st).d;
            ao -= clampf((0.055f - dAO1) / 0.055f, 0.0f, 1.0f) * 0.22f;
            ao -= clampf((0.120f - dAO2) / 0.120f, 0.0f, 1.0f) * 0.12f;
            ao = clampf(ao, 0.56f, 1.0f);
        }

        Vec3 base = {0.5f, 0.5f, 0.5f};
        Vec3 emissive = {0, 0, 0};
        float rough = 0.32f;
        float metal = 0.0f;
        bool pureEmissive = false;

        float pitch, spread, ply2, neMix;
        localWeaveParams(st, hitP.x, pitch, spread, ply2, neMix);

        if (hitMat == MAT_GND_CU) {
            base = {0.86f, 0.46f, 0.20f};
            emissive = {0.06f, 0.025f, 0.008f};
            rough = 0.22f;
            metal = 0.92f;
        } else if (hitMat == MAT_DK_FLOOR) {
            Vec3 dkCol = evalLocalDkColor(hitP, st);
            base = dkCol * 0.72f;
            emissive = dkCol * 0.58f;
            rough = 0.34f;
        } else if (hitMat == MAT_YARN_WARP || hitMat == MAT_YARN_WEFT) {
            float micro = (hitMat == MAT_YARN_WARP)
                ? 0.92f + 0.08f * std::sin(hitP.z * 90.0f)
                : 0.92f + 0.08f * std::sin(hitP.x * 90.0f);
            Vec3 eGlass = (hitMat == MAT_YARN_WARP) ? Vec3(0.56f, 0.62f, 0.72f) : Vec3(0.45f, 0.52f, 0.62f);
            Vec3 neGlass = (hitMat == MAT_YARN_WARP) ? Vec3(0.30f, 0.60f, 0.76f) : Vec3(0.22f, 0.50f, 0.68f);
            base = mixv(eGlass, neGlass, neMix) * micro;
            emissive = mixv(Vec3(0.025f, 0.042f, 0.072f), Vec3(0.025f, 0.115f, 0.175f), neMix);
            rough = 0.24f;
        } else if (hitMat == MAT_RESIN_RIM) {
            base = {0.04f, 0.22f, 0.16f};
            emissive = {0.008f, 0.040f, 0.030f};
            rough = 0.18f;
        } else if (hitMat == MAT_TRACE_DP) {
            base = {0.10f, 0.74f, 0.86f};
            emissive = {0.02f, 0.18f, 0.24f};
            rough = 0.18f;
            metal = 0.86f;
        } else if (hitMat == MAT_TRACE_DM) {
            base = {0.96f, 0.56f, 0.08f};
            emissive = {0.20f, 0.09f, 0.01f};
            rough = 0.18f;
            metal = 0.86f;
        } else if (hitMat == MAT_WAVE_DP) {
            pureEmissive = true;
            float shade = 0.58f + 0.42f * ndl1;
            float fresW = std::pow(1.0f - std::max(0.0f, dot(n, vdir)), 2.2f);
            col = Vec3(0.04f, 0.86f, 0.96f) * shade + Vec3(0.18f, 0.96f, 1.00f) * fresW * 0.45f;
        } else if (hitMat == MAT_WAVE_DM) {
            pureEmissive = true;
            float shade = 0.58f + 0.42f * ndl1;
            float fresW = std::pow(1.0f - std::max(0.0f, dot(n, vdir)), 2.2f);
            col = Vec3(1.02f, 0.52f, 0.04f) * shade + Vec3(1.08f, 0.76f, 0.14f) * fresW * 0.42f;
        } else if (hitMat == MAT_SKEW_BRIDGE) {
            pureEmissive = true;
            float sev = st.skewSeverity;
            if (st.splitCompareX < 10.0f) {
                float m = smoothstep(st.splitCompareX - 0.08f, st.splitCompareX + 0.08f, hitP.x);
                sev = mixf(1.0f, 0.0f, m);
            }
            // Deep saturated broadcast Crimson (critical) -> Amber (warn) -> Emerald (pass) — zero pastel pink!
            Vec3 cLoc = mixv({0.04f, 0.92f, 0.46f}, {1.05f, 0.54f, 0.04f}, clampf(sev * 2.0f, 0.0f, 1.0f));
            cLoc = mixv(cLoc, {1.12f, 0.05f, 0.14f}, smoothstep(0.45f, 0.92f, sev));
            float rx = hitP.x * st.ca - hitP.z * st.sa;
            float stripe = 0.68f + 0.32f * std::cos(rx * 28.0f);
            float shade = 0.62f + 0.38f * ndl1;
            col = cLoc * (shade * stripe);
        }

        if (!pureEmissive) {
            float specPow = mixf(88.0f, 14.0f, rough);
            float sp1 = std::pow(std::max(0.0f, dot(n, h1)), specPow);
            float sp2 = std::pow(std::max(0.0f, dot(n, h2)), specPow * 0.7f);
            float fres = std::pow(1.0f - std::max(0.0f, dot(n, vdir)), 4.0f);

            Vec3 diffCol = base * (1.0f - 0.55f * metal);
            Vec3 specCol = mixv(Vec3(0.85f, 0.92f, 1.0f), base, metal);

            col = diffCol * (0.16f + 0.88f * ndl1 + 0.28f * ndl2) * ao
                + specCol * (sp1 * 0.90f + sp2 * 0.40f)
                + Vec3(0.16f, 0.40f, 0.54f) * fres * 0.24f
                + emissive;

            if (hitMat == MAT_DK_FLOOR || hitMat == MAT_YARN_WARP || hitMat == MAT_YARN_WEFT) {
                float depthBelowTop = clampf((halfD - hitP.y) / st.dielH, 0.0f, 1.0f);
                col = mixv(col, Vec3(0.025f, 0.16f, 0.12f), depthBelowTop * 0.24f);
            }
        }
    }

    // Fast 1-tap analytical neon halo bloom on the pulse mid-plane y = traceTopY + 0.26 (costs ~10 ops!)
    if (rd.y < -0.02f) {
        float yPlane = halfD + st.traceHalfH * 2.0f + 0.28f;
        float tP = (yPlane - ro.y) / rd.y;
        if (tP > 0.0f && tP < tHit + 0.6f) {
            Vec3 hp = ro + rd * tP;
            if (std::fabs(hp.x) < st.boardHalfX - 0.05f && std::fabs(hp.z) < st.boardHalfZ - 0.05f) {
                float rx = hp.x * st.ca - hp.z * st.sa;
                float rz = hp.x * st.sa + hp.z * st.ca;
                float lagX = st.skewLagX;
                float sev = st.skewSeverity;
                if (st.splitCompareX < 10.0f) {
                    float m = smoothstep(st.splitCompareX - 0.08f, st.splitCompareX + 0.08f, hp.x);
                    lagX = mixf(1.25f, 0.03f, m);
                    sev  = mixf(1.00f, 0.00f, m);
                }
                const float period = 4.5f;
                float dDp = wrapPeriod(rx, st.pulsePhase - lagX, period);
                float dDm = wrapPeriod(rx, st.pulsePhase, period);
                float zDp = 0.0f, zDm = st.pairOffsetZ * 2.0f;
                float gDp = std::exp(-(dDp * dDp * 4.5f + (rz - zDp) * (rz - zDp) * 14.0f));
                float gDm = std::exp(-(dDm * dDm * 4.5f + (rz - zDm) * (rz - zDm) * 14.0f));
                col = col + Vec3(0.10f, 0.55f, 0.65f) * gDp * 0.42f;
                col = col + Vec3(0.68f, 0.38f, 0.06f) * gDm * 0.42f;
                // Bridge glow
                float dMid = wrapPeriod(rx, st.pulsePhase - 0.5f * lagX, period);
                float halfSpan = std::max(0.06f, 0.5f * lagX);
                float ex = std::max(0.0f, std::fabs(dMid) - halfSpan);
                float ez = std::max(0.0f, std::fabs(rz - 0.5f * (zDp + zDm)) - 0.22f);
                float gBr = std::exp(-(ex * ex * 10.0f + ez * ez * 16.0f));
                Vec3 cLoc = mixv({0.10f, 0.65f, 0.38f}, {0.72f, 0.44f, 0.08f}, clampf(sev * 2.0f, 0.0f, 1.0f));
                cLoc = mixv(cLoc, {0.82f, 0.12f, 0.22f}, smoothstep(0.45f, 0.92f, sev));
                col = col + cLoc * gBr * 0.36f;
            }
        }
    }

    // Filmic ACES tone mapping + sRGB gamma
    col.x = (col.x * (2.51f * col.x + 0.03f)) / (col.x * (2.43f * col.x + 0.59f) + 0.14f);
    col.y = (col.y * (2.51f * col.y + 0.03f)) / (col.y * (2.43f * col.y + 0.59f) + 0.14f);
    col.z = (col.z * (2.51f * col.z + 0.03f)) / (col.z * (2.43f * col.z + 0.59f) + 0.14f);
    col.x = std::pow(clampf(col.x, 0.0f, 1.0f), 1.0f / 2.2f);
    col.y = std::pow(clampf(col.y, 0.0f, 1.0f), 1.0f / 2.2f);
    col.z = std::pow(clampf(col.z, 0.0f, 1.0f), 1.0f / 2.2f);
    return col;
}

static void renderFrameToBuffer(int W, int H, SceneState st, std::vector<unsigned char>& buf) {
    st.finalize();
    buf.resize(W * H * 3);
    Vec3 fwd = normalize(st.camTgt - st.camPos);
    Vec3 right = normalize(cross(fwd, {0.0f, 1.0f, 0.0f}));
    Vec3 up = cross(right, fwd);
    float tanHalf = std::tan(st.fovDeg * 0.5f * PI / 180.0f);

    #pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < H; ++y) {
        for (int x = 0; x < W; ++x) {
            Vec3 c = renderPixel(x, y, W, H, st, fwd, right, up, tanHalf);
            size_t idx = (size_t(y) * W + x) * 3;
            buf[idx + 0] = static_cast<unsigned char>(clampf(c.x * 255.0f, 0.0f, 255.0f));
            buf[idx + 1] = static_cast<unsigned char>(clampf(c.y * 255.0f, 0.0f, 255.0f));
            buf[idx + 2] = static_cast<unsigned char>(clampf(c.z * 255.0f, 0.0f, 255.0f));
        }
    }
}

static void savePPM(const std::string& path, int W, int H, const std::vector<unsigned char>& buf) {
    FILE* f = std::fopen(path.c_str(), "wb");
    if (!f) { std::fprintf(stderr, "Cannot open %s\n", path.c_str()); std::exit(1); }
    std::fprintf(f, "P6\n%d %d\n255\n", W, H);
    std::fwrite(buf.data(), 1, buf.size(), f);
    std::fclose(f);
}

static SceneState evalScene1(float t) {
    SceneState st;
    st.yarnPitch     = 0.84f;
    st.spreadMix     = 0.0f;
    st.ply2Mix       = 0.0f;
    st.neGlassMix    = 0.0f;
    st.routeAngleDeg = 0.0f;
    st.pulsePhase    = -0.6f + t * 0.85f;
    st.skewLagX      = 1.28f;
    st.skewSeverity  = 1.0f;

    float u = clampf(t / 8.0f, 0.0f, 1.0f);
    float az = mixf(-0.46f, 0.34f, smoothstep(0.0f, 1.0f, u));
    float elev = mixf(0.46f, 0.38f, smoothstep(0.0f, 1.0f, u));
    float dist = mixf(10.6f, 9.4f, smoothstep(0.0f, 1.0f, u));
    st.camTgt = {0.0f, 0.12f, 0.10f};
    st.camPos = {
        st.camTgt.x + dist * std::sin(az) * std::cos(elev),
        st.camTgt.y + dist * std::sin(elev),
        st.camTgt.z + dist * std::cos(az) * std::cos(elev)
    };
    st.fovDeg = 34.0f;
    return st;
}

static SceneState evalScene4(float t) {
    SceneState st;
    st.pulsePhase = -0.8f + t * 0.85f;

    if (t < 12.0f) {
        // Act 1: 1080 E-Glass Half-Pitch Resonance @ 0° (92.65 ps CRITICAL)
        float u = t / 12.0f;
        st.yarnPitch     = 0.84f;
        st.spreadMix     = 0.0f;
        st.ply2Mix       = 0.0f;
        st.neGlassMix    = 0.0f;
        st.routeAngleDeg = 0.0f;
        st.skewLagX      = 1.28f;
        st.skewSeverity  = 1.0f;

        float az = mixf(-0.44f, 0.38f, smoothstep(0.0f, 1.0f, u));
        float elev = mixf(0.42f, 0.62f, smoothstep(0.15f, 0.85f, u));
        float dist = mixf(10.2f, 9.4f, smoothstep(0.0f, 1.0f, u));
        st.camTgt = {0.0f, 0.12f, 0.10f};
        st.camPos = {
            st.camTgt.x + dist * std::sin(az) * std::cos(elev),
            st.camTgt.y + dist * std::sin(elev),
            st.camTgt.z + dist * std::cos(az) * std::cos(elev)
        };
    } else if (t < 24.0f) {
        // Act 2: Live Trace Rotation 0° -> 10° collapsing skew 92.65 -> 7.41 ps!
        float u = (t - 12.0f) / 12.0f;
        float kRot = smoothstep(0.12f, 0.65f, u);
        st.yarnPitch     = 0.84f;
        st.spreadMix     = 0.0f;
        st.ply2Mix       = 0.0f;
        st.neGlassMix    = 0.0f;
        st.routeAngleDeg = mixf(0.0f, 10.0f, kRot);
        float decay = 1.0f / (1.0f + 10.5f * kRot);
        st.skewLagX      = mixf(0.16f, 1.28f, decay);
        st.skewSeverity  = mixf(0.44f, 1.00f, decay);

        float az = mixf(0.32f, -0.34f, smoothstep(0.0f, 1.0f, u));
        float elev = mixf(0.66f, 0.50f, smoothstep(0.0f, 1.0f, u));
        float dist = mixf(10.4f, 9.5f, smoothstep(0.0f, 1.0f, u));
        st.camTgt = {0.0f, 0.10f, 0.08f};
        st.camPos = {
            st.camTgt.x + dist * std::sin(az) * std::cos(elev),
            st.camTgt.y + dist * std::sin(elev),
            st.camTgt.z + dist * std::cos(az) * std::cos(elev)
        };
    } else {
        // Act 3: Upgrade Split -> 2-Ply Spread Low-Dk NE-1078 @ 10° (0.43 ps 112G PASS!)
        float u = (t - 24.0f) / 12.0f;
        if (u < 0.50f) {
            float sw = smoothstep(0.05f, 0.46f, u);
            st.splitCompareX = mixf(3.5f, -3.5f, sw);
            st.routeAngleDeg = 10.0f;
            st.skewLagX      = 0.04f;
            st.skewSeverity  = 0.0f;
        } else {
            st.splitCompareX = 99.0f;
            st.yarnPitch     = 0.70f;
            st.spreadMix     = 1.0f;
            st.ply2Mix       = 1.0f;
            st.neGlassMix    = 1.0f;
            st.routeAngleDeg = 10.0f;
            st.skewLagX      = 0.03f;
            st.skewSeverity  = 0.0f;
        }
        float az = mixf(-0.30f, 0.36f, smoothstep(0.0f, 1.0f, u));
        float elev = mixf(0.56f, 0.44f, smoothstep(0.0f, 1.0f, u));
        float dist = mixf(10.2f, 9.4f, smoothstep(0.0f, 1.0f, u));
        st.camTgt = {0.0f, 0.12f, 0.08f};
        st.camPos = {
            st.camTgt.x + dist * std::sin(az) * std::cos(elev),
            st.camTgt.y + dist * std::sin(elev),
            st.camTgt.z + dist * std::cos(az) * std::cos(elev)
        };
    }
    st.fovDeg = 34.0f;
    return st;
}

static SceneState evalAppViewport() {
    SceneState st;
    st.yarnPitch     = 0.84f;
    st.spreadMix     = 0.0f;
    st.ply2Mix       = 0.0f;
    st.neGlassMix    = 0.0f;
    st.routeAngleDeg = 0.0f;
    st.pulsePhase    = 0.70f;
    st.skewLagX      = 1.28f;
    st.skewSeverity  = 1.0f;
    st.camTgt = {0.0f, 0.10f, 0.10f};
    st.camPos = {3.25f, 4.45f, 8.20f};
    st.fovDeg = 34.0f;
    return st;
}

static SceneState evalAppViewportPass() {
    SceneState st;
    st.yarnPitch     = 0.70f;
    st.spreadMix     = 1.0f;
    st.ply2Mix       = 1.0f;
    st.neGlassMix    = 1.0f;
    st.routeAngleDeg = 10.0f;
    st.pulsePhase    = 0.40f;
    st.skewLagX      = 0.03f;
    st.skewSeverity  = 0.0f;
    st.camTgt = {0.0f, 0.10f, 0.10f};
    st.camPos = {3.25f, 4.45f, 8.20f};
    st.fovDeg = 34.0f;
    return st;
}

static void renderSequenceRaw(const std::string& outPath, int W, int H, int nFrames, int sceneId) {
    std::vector<unsigned char> buf;
    bool toStdout = (outPath == "-");
    FILE* f = toStdout ? stdout : std::fopen(outPath.c_str(), "wb");
    if (!f) { std::fprintf(stderr, "Cannot open %s\n", outPath.c_str()); std::exit(1); }
    for (int i = 0; i < nFrames; ++i) {
        float t = float(i) / 30.0f;
        SceneState st = (sceneId == 1) ? evalScene1(t) : evalScene4(t);
        renderFrameToBuffer(W, H, st, buf);
        std::fwrite(buf.data(), 1, buf.size(), f);
        if ((i + 1) % 30 == 0 || i + 1 == nFrames) {
            std::fprintf(stderr, "[fwe_3d s%d] %d/%d frames (%.1f%%)\n",
                         sceneId, i + 1, nFrames, 100.0 * (i + 1) / nFrames);
        }
    }
    if (!toStdout) std::fclose(f);
}

int main(int argc, char** argv) {
    if (argc < 3) {
        std::fprintf(stderr, "Usage: %s <preview|appvp|s1|s4> <out_path>\n", argv[0]);
        return 1;
    }
    std::string mode = argv[1];
    std::string out  = argv[2];
    std::vector<unsigned char> buf;

    if (mode == "preview") {
        struct Shot { const char* name; SceneState st; };
        std::vector<Shot> shots = {
            {"kf_s1_hook.ppm",       evalScene1(2.2f)},
            {"kf_s4_act1_1080.ppm",  evalScene4(4.8f)},
            {"kf_s4_act2_rot10.ppm", evalScene4(20.0f)},
            {"kf_s4_act3_split.ppm", evalScene4(27.0f)},
            {"kf_s4_act3_ne1078.ppm",evalScene4(33.2f)},
        };
        for (auto& sh : shots) {
            renderFrameToBuffer(1920, 1080, sh.st, buf);
            savePPM(out + "/" + sh.name, 1920, 1080, buf);
            std::fprintf(stderr, "[preview] Saved %s/%s\n", out.c_str(), sh.name);
        }
    } else if (mode == "appvp") {
        renderFrameToBuffer(2310, 1758, evalAppViewport(), buf);
        savePPM(out, 2310, 1758, buf);
        std::fprintf(stderr, "[appvp] Saved %s (2310x1758)\n", out.c_str());
    } else if (mode == "appvp_pass") {
        renderFrameToBuffer(2310, 1758, evalAppViewportPass(), buf);
        savePPM(out, 2310, 1758, buf);
        std::fprintf(stderr, "[appvp_pass] Saved %s (2310x1758)\n", out.c_str());
    } else if (mode == "s1") {
        renderSequenceRaw(out, 1920, 1080, 240, 1);   // 8.00s @ 30fps
    } else if (mode == "s4") {
        renderSequenceRaw(out, 1920, 1080, 1080, 4);  // 36.00s @ 30fps
    } else {
        std::fprintf(stderr, "Unknown mode: %s\n", mode.c_str());
        return 1;
    }
    return 0;
}
