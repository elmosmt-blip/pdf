#!/usr/bin/env python3
"""
True 6K (5760x3240) UI Master Renderer for SMTInsider — Fiber Weave Effect & Glass-Style Skew (ext-fiber-weave).
Faithful high-DPI desktop layout matching src/components/tabs/GroupFTabs.jsx (ExtFiberWeaveTab)
with 100% verified numbers directly from src/engine/calculators/ext_fiber_weave.js (calcExtFiberWeave).

Produces:
  - /tmp/fwe_vid/ui_6k_master.png      (Default 1080 E-Glass · 1-Ply · 0° · PCIe Gen5 — 92.65 ps CRITICAL)
  - /tmp/fwe_vid/ui_6k_pass.png        (Upgraded NE-1078 · 2-Ply · 10° · 112G PAM4  — 0.43 ps PASS)
  - /tmp/fwe_vid/ui_6k_preview.jpg     (1920x1080 preview for visual QA)
  - /tmp/fwe_vid/ui_6k_pass_prev.jpg   (1920x1080 PASS preview for visual QA)
"""
import math
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

S = 3  # True 6K = 3x logical 1920x1080 -> 5760x3240
LW, LH = 1920, 1080
W, H = LW * S, LH * S

TMP = "/tmp/fwe_vid"
APP_VP_CRIT = f"{TMP}/app_vp_3d.ppm"
APP_VP_PASS = f"{TMP}/app_vp_3d_pass.ppm"

FONT_SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_SANS_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_MONO_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
FONT_MONO_R = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

_FC = {}
def fnt(path, sz):
    k = (path, int(round(sz * S)))
    if k not in _FC:
        _FC[k] = ImageFont.truetype(path, k[1])
    return _FC[k]

def sc(v): return int(round(v * S))
def sr(x0, y0, x1, y1): return (sc(x0), sc(y0), sc(x1), sc(y1))

# SMTInsider Dark Engineering Palette (consistent with #10 golden master)
BG      = (8, 13, 20)
HEADER  = (11, 17, 26)
PANEL   = (14, 21, 31)
CARD    = (17, 26, 39)
CARD_HI = (21, 33, 49)
BORDER  = (38, 55, 76)
BORDER_HI = (56, 86, 114)
CYAN    = (83, 209, 204)
AMBER   = (242, 184, 86)
GREEN   = (52, 211, 153)
RED     = (244, 82, 102)
SKY     = (96, 182, 250)
VIOLET  = (168, 128, 250)
TXT     = (236, 243, 250)
TXT_DIM = (150, 169, 192)
TXT_MUTE = (102, 122, 146)

# Shared exact logical coordinates (imported by compose_video.py!)
WEAVE_MAP_RECT  = (318, 200, 1094, 482)
ANGLE_PLOT_RECT = (318, 542, 694, 756)
RES_PLOT_RECT   = (718, 542, 1094, 756)
VP_RECT         = (1128, 114, 1898, 700)

# Exact verified calcExtFiberWeave data (W=4.5, S=5.5 -> P_pair=10.0 mil, L=6.0 in, er=4.1, resinDk=3.1)
ANGLE_SWEEP_1080 = [
    (0.0, 92.65), (0.1, 49.49), (0.2, 32.84), (0.3, 24.53), (0.5, 16.69),
    (0.75, 11.96), (1.0, 9.17), (1.5, 7.41), (2.0, 7.41), (3.0, 7.41),
    (5.0, 7.41), (7.5, 7.41), (10.0, 7.41), (12.0, 7.41), (15.0, 7.41),
]
ANGLE_SWEEP_3313 = [
    (0.0, 24.40), (0.2, 8.65), (0.5, 4.40), (1.0, 2.41), (1.5, 1.95),
    (3.0, 1.95), (5.0, 1.95), (10.0, 1.95), (15.0, 1.95),
]
ANGLE_SWEEP_NE = [
    (0.0, 5.35), (0.2, 1.90), (0.5, 0.96), (1.0, 0.53), (1.5, 0.43),
    (3.0, 0.43), (5.0, 0.43), (10.0, 0.43), (15.0, 0.43),
]

# 8-Glass IPC-4412C verified matrix (L=6.0 in, P_pair=10.0 mil)
GLASS_ROWS = [
    # code, type, pitch_mil, skew_0_1p, skew_10_1p, skew_10_2p, cost, g5_10_2p, p112_10_2p
    ("7628",    "Std E-Glass",   32.3, 125.23, 10.02, 6.81, "+0%",  "WARN", "FAIL"),
    ("106",     "Std Open",      17.9,  94.32,  7.55, 5.13, "+0%",  "WARN", "FAIL"),
    ("1080",    "Std Open",      21.3,  92.65,  7.41, 5.04, "+0%",  "WARN", "FAIL"),
    ("2116",    "Std Medium",    17.2,  77.83,  6.23, 4.24, "+0%",  "WARN", "FAIL"),
    ("3313",    "Spread Flat",   16.1,  24.40,  1.95, 1.33, "+12%", "PASS", "PASS"),
    ("1078",    "Spread Flat",   18.5,  19.36,  1.55, 1.05, "+18%", "PASS", "PASS"),
    ("1067",    "Spread Ultra",  14.3,  13.42,  1.07, 0.73, "+22%", "PASS", "PASS"),
    ("NE-1078", "Low-Dk Spread", 18.5,   7.87,  0.63, 0.43, "+38%", "PASS", "PASS"),
]


def rbox(d, x0, y0, x1, y1, r=8, fill=CARD, outline=BORDER, width=1.0):
    d.rounded_rectangle(sr(x0, y0, x1, y1), radius=sc(r), fill=fill, outline=outline,
                        width=max(1, sc(width)) if outline else 0)


def txt(d, x, y, s, font_path, sz, fill=TXT, anchor="la"):
    d.text((sc(x), sc(y)), s, font=fnt(font_path, sz), fill=fill, anchor=anchor)


def draw_weave_dk_map(base_img, d, rect, pass_mode=False):
    """Render high-DPI 2D spatial Dk(x,z) permittivity map + woven glass yarns + D+/D- traces."""
    x0, y0, x1, y1 = rect
    cw, ch = sc(x1 - x0), sc(y1 - y0)

    # Physical ROI: 90 mil wide x 38 mil tall
    nx, ny = 360, 152
    xs = np.linspace(-45.0, 45.0, nx, dtype=np.float32)
    zs = np.linspace(-19.0, 19.0, ny, dtype=np.float32)
    X, Z = np.meshgrid(xs, zs)

    if not pass_mode:
        pitch = 21.28  # 1080 yarn pitch (mil)
        wx = np.abs(np.cos(np.pi * X / pitch)) ** 3.6
        wz = np.abs(np.cos(np.pi * Z / pitch)) ** 3.6
        g = np.clip(0.50 * np.maximum(wx, wz) + 0.55 * wx * wz, 0.0, 1.0)
        # Emerald resin -> cobalt glass knuckle
        c0 = np.array([10.0, 62.0, 48.0], dtype=np.float32)
        c1 = np.array([34.0, 96.0, 198.0], dtype=np.float32)
        c2 = np.array([118.0, 184.0, 255.0], dtype=np.float32)
    else:
        pitch = 18.52  # NE-1078 2-ply phase-staggered spread glass
        wx1 = np.abs(np.cos(np.pi * X / pitch)) ** 1.35
        wz1 = np.abs(np.cos(np.pi * Z / pitch)) ** 1.35
        g1 = np.clip(0.55 * np.maximum(wx1, wz1) + 0.45 * wx1 * wz1, 0.0, 1.0)
        wx2 = np.abs(np.cos(np.pi * (X - pitch * 0.5) / pitch)) ** 1.35
        wz2 = np.abs(np.cos(np.pi * (Z - pitch * 0.5) / pitch)) ** 1.35
        g2 = np.clip(0.55 * np.maximum(wx2, wz2) + 0.45 * wx2 * wz2, 0.0, 1.0)
        g = 0.5 * (g1 + g2)
        # Ultra-uniform low-Dk sky-teal field (tiny ΔDk ~ 0.08!)
        c0 = np.array([16.0, 82.0, 98.0], dtype=np.float32)
        c1 = np.array([34.0, 128.0, 152.0], dtype=np.float32)
        c2 = np.array([72.0, 174.0, 202.0], dtype=np.float32)

    t1 = np.clip(g / 0.62, 0.0, 1.0)[..., None]
    t2 = np.clip((g - 0.62) / 0.38, 0.0, 1.0)[..., None]
    rgb = c0 * (1.0 - t1) + c1 * t1
    rgb = rgb * (1.0 - t2) + c2 * t2
    # Subtle micro-filament rib sheen
    rib = (0.94 + 0.06 * np.sin(Z * 2.4))[..., None]
    rgb = np.clip(rgb * rib, 0, 255).astype(np.uint8)

    im = Image.fromarray(rgb, mode="RGB").resize((cw, ch), Image.Resampling.BICUBIC)
    base_img.paste(im, (sc(x0), sc(y0)))

    # Coordinate mappers: mil -> logical px
    def mx(xm): return x0 + (xm + 45.0) / 90.0 * (x1 - x0)
    def my(zm): return y0 + (zm + 19.0) / 38.0 * (y1 - y0)

    # Crisp yarn boundary outlines
    yarn_w = 4.2 if not pass_mode else 7.6
    line_col = (182, 208, 240) if not pass_mode else (112, 214, 232)
    for k in range(-2, 3):
        xc = k * pitch
        if -44 <= xc <= 44:
            for sgn in (-1, 1):
                gx = sc(mx(xc + sgn * yarn_w))
                if sc(x0) + 4 < gx < sc(x1) - 4:
                    d.line([(gx, sc(y0) + 2), (gx, sc(y1) - 2)], fill=line_col, width=max(1, sc(0.65)))
    for k in range(-1, 2):
        zc = k * pitch
        if -18 <= zc <= 18:
            for sgn in (-1, 1):
                gy = sc(my(zc + sgn * yarn_w))
                if sc(y0) + 4 < gy < sc(y1) - 4:
                    d.line([(sc(x0) + 2, gy), (sc(x1) - 2, gy)], fill=line_col, width=max(1, sc(0.65)))

    # Draw Differential Pair Traces (D+ Cyan & D- Amber)
    ang = 0.0 if not pass_mode else math.radians(10.0)
    ca, sa = math.cos(ang), math.sin(ang)
    # D+ on glass spine (z=0.0), D- at z=+10.0 mil (resin window for 1080!)
    for z_off, col_fill, col_edge, lbl in [
        (-5.0 if pass_mode else 0.0,   (24, 188, 212), (175, 246, 255), "D+"),
        ( 5.0 if pass_mode else 10.0,  (238, 152, 36), (255, 228, 160), "D−"),
    ]:
        # Trace ribbon endpoints along rotated axis
        hw = 2.25  # half of 4.5 mil
        s_min, s_max = -43.5, 43.5
        pts = []
        for s_v, n_v in [(s_min, z_off - hw), (s_max, z_off - hw),
                         (s_max, z_off + hw), (s_min, z_off + hw)]:
            rx = s_v * ca - n_v * sa
            rz = s_v * sa + n_v * ca
            pts.append((sc(mx(rx)), sc(my(rz))))
        d.polygon(pts, fill=col_fill, outline=col_edge)
        d.line(pts + [pts[0]], fill=col_edge, width=max(1, sc(1.3)))
        # Trace badge pill cleanly clear of top/bottom banners even at 10° rotation!
        s_badge = -24.0 if pass_mode else -37.5
        bx = mx(s_badge * ca - z_off * sa)
        by = my(s_badge * sa + z_off * ca)
        rbox(d, bx - 16, by - 9, bx + 16, by + 9, r=3, fill=(8, 14, 22), outline=col_edge, width=0.9)
        txt(d, bx, by, lbl, FONT_MONO_B, 8.5, col_edge, "mm")

    # Physical pitch dimension callouts (clean dark telemetry pills — ZERO overlap!)
    if not pass_mode:
        # P_pair = 10.0 mil vertical caliper at x = +28 mil
        cx = sc(mx(28.0))
        cy0, cy1 = sc(my(0.0)), sc(my(10.0))
        d.line([(cx, cy0), (cx, cy1)], fill=RED, width=sc(2.0))
        d.line([(cx - sc(6), cy0), (cx + sc(6), cy0)], fill=RED, width=sc(2.0))
        d.line([(cx - sc(6), cy1), (cx + sc(6), cy1)], fill=RED, width=sc(2.0))
        rbox(d, mx(29.8), my(1.2), mx(44.2), my(9.0), r=4, fill=(28, 10, 16), outline=RED, width=0.9)
        txt(d, mx(37.0), my(3.7), "P_pair = 10.0 mil", FONT_MONO_B, 8.0, (255, 195, 205), "mm")
        txt(d, mx(37.0), my(6.7), "= 0.47 × P_yarn!", FONT_MONO_B, 7.6, RED, "mm")

        # Glass spine vs Resin window badges
        rbox(d, mx(-39.5), my(-17.8), mx(39.5), my(-11.4), r=4, fill=(9, 15, 25), outline=(66, 118, 148), width=0.8)
        txt(d, mx(0.0), my(-14.6), "HALF-PITCH RESONANCE HIT  ·  D+ on E-Glass (Dk 4.47) vs D− in Resin (Dk 3.73)  ·  ΔDk = 0.737",
            FONT_SANS_B, 8.2, (226, 240, 252), "mm")

        rbox(d, mx(-43.6), my(12.2), mx(-14.5), my(17.8), r=4, fill=(8, 22, 18), outline=(52, 211, 153), width=0.8)
        txt(d, mx(-29.05), my(15.0), "Resin Window · Dk = 3.73 (Fast)", FONT_MONO_B, 7.6, (130, 242, 198), "mm")

        rbox(d, mx(6.0), my(12.2), mx(43.6), my(17.8), r=4, fill=(10, 18, 34), outline=(112, 174, 255), width=0.8)
        txt(d, mx(24.8), my(15.0), "1080 Yarn Knuckle · Dk = 4.47 (Slow) · 15.44 ps/in", FONT_MONO_B, 7.6, (176, 216, 255), "mm")
    else:
        rbox(d, mx(-40.5), my(-17.8), mx(40.5), my(-11.4), r=4, fill=(8, 26, 22), outline=GREEN, width=0.9)
        txt(d, mx(0.0), my(-14.6), "VERIFIED PASS  ·  2-Ply Phase-Staggered Low-Dk NE-1078 @ θ = 10°  ·  Δt = 0.43 ps (2.3% 112G UI)",
            FONT_SANS_B, 8.2, (148, 246, 206), "mm")

        rbox(d, mx(-43.6), my(12.2), mx(-6.0), my(17.8), r=4, fill=(8, 20, 28), outline=CYAN, width=0.8)
        txt(d, mx(-24.8), my(15.0), "Uniform Spread Low-Dk Field · ΔDk < 0.08", FONT_MONO_B, 7.6, CYAN, "mm")

        rbox(d, mx(10.0), my(12.2), mx(43.6), my(17.8), r=4, fill=(8, 24, 20), outline=GREEN, width=0.8)
        txt(d, mx(26.8), my(15.0), "DSE Risk: 0.0% · PCIe Gen5/Gen6 & 112G OK", FONT_MONO_B, 7.6, GREEN, "mm")

    # Crisp frame border
    d.rectangle(sr(x0, y0, x1, y1), outline=BORDER_HI, width=max(1, sc(1.1)))


def draw_angle_plot(d, rect, pass_mode=False):
    x0, y0, x1, y1 = rect
    rbox(d, x0, y0, x1, y1, r=7, fill=(11, 17, 26), outline=BORDER, width=1.0)
    px0, py0, px1, py1 = x0 + 44, y0 + 28, x1 - 16, y1 - 30

    def gx(ang): return px0 + (ang / 15.0) * (px1 - px0)
    def gy(ps):  return py1 - (min(100.0, ps) / 100.0) * (py1 - py0)

    # Grid
    for v in (0, 25, 50, 75, 100):
        yy = gy(v)
        d.line([(sc(px0), sc(yy)), (sc(px1), sc(yy))], fill=(26, 38, 54), width=max(1, sc(0.7)))
        txt(d, px0 - 6, yy, f"{v}", FONT_MONO_R, 7.8, TXT_MUTE, "rm")
    for a in (0, 3, 6, 9, 12, 15):
        xx = gx(a)
        d.line([(sc(xx), sc(py0)), (sc(xx), sc(py1))], fill=(26, 38, 54), width=max(1, sc(0.7)))
        txt(d, xx, py1 + 10, f"{a}°", FONT_MONO_R, 7.8, TXT_MUTE, "mt")

    # Threshold dashed lines: 8.0 ps Max (amber) and 4.0 ps Target (green) — non-overlapping positions!
    for thresh, col in [(8.0, AMBER), (4.0, GREEN)]:
        yy = gy(thresh)
        for seg in range(sc(px0), sc(px1), sc(8)):
            d.line([(seg, sc(yy)), (min(seg + sc(4), sc(px1)), sc(yy))], fill=col, width=max(1, sc(0.9)))
    txt(d, px1 - 4, gy(8.0) - 9, "8 ps Max", FONT_MONO_B, 6.9, AMBER, "rm")
    txt(d, gx(5.2), gy(4.0) - 10, "4 ps Target", FONT_MONO_B, 6.9, GREEN, "mm")

    # Plot curves: 1080 (Red/Cyan), 3313 Spread (Amber), NE-1078 2-Ply (Green)
    for series, col, lw in [
        (ANGLE_SWEEP_1080, RED if not pass_mode else (180, 96, 112), 2.2),
        (ANGLE_SWEEP_3313, SKY, 1.6),
        (ANGLE_SWEEP_NE,   GREEN, 2.0 if pass_mode else 1.5),
    ]:
        pts = [(sc(gx(a)), sc(gy(ps))) for a, ps in series]
        d.line(pts, fill=col, width=max(1, sc(lw)))

    # Operating marker dot
    if not pass_mode:
        ox, oy = gx(0.0), gy(92.65)
        d.ellipse(sr(ox - 4.5, oy - 4.5, ox + 4.5, oy + 4.5), fill=RED, outline=(255, 230, 235), width=sc(1.2))
        rbox(d, ox + 10, oy - 9, ox + 116, oy + 11, r=3, fill=(32, 12, 18), outline=RED, width=0.8)
        txt(d, ox + 63, oy + 1, "0°: 92.65 ps (HIT)", FONT_MONO_B, 7.6, (255, 200, 208), "mm")
        # 10° floor annotation
        fx, fy = gx(10.0), gy(7.41)
        d.ellipse(sr(fx - 3.5, fy - 3.5, fx + 3.5, fy + 3.5), fill=AMBER, outline=TXT, width=sc(0.9))
        txt(d, fx, fy - 14, "10°: 7.41 ps", FONT_MONO_B, 7.4, AMBER, "mm")
    else:
        ox, oy = gx(10.0), gy(0.43)
        d.ellipse(sr(ox - 4.5, oy - 4.5, ox + 4.5, oy + 4.5), fill=GREEN, outline=TXT, width=sc(1.2))
        rbox(d, ox - 118, oy - 24, ox - 8, oy - 4, r=3, fill=(8, 28, 20), outline=GREEN, width=0.9)
        txt(d, ox - 63, oy - 14, "NE-1078 10°: 0.43 ps", FONT_MONO_B, 7.6, GREEN, "mm")

    # Legend top-right inside plot
    txt(d, px0 + 4, y0 + 14, "Skew (ps) vs Route Angle θ", FONT_SANS_B, 9.2, TXT, "lm")
    txt(d, px1 - 4, y0 + 14, "1080  ·  3313  ·  NE-1078", FONT_MONO_B, 7.2, TXT_DIM, "rm")
    txt(d, (px0 + px1) * 0.5, y1 - 8, "Trace Rotation Angle θ (deg)  [L = 6.0 in]", FONT_SANS_R, 7.6, TXT_DIM, "mm")


def draw_resonance_plot(d, rect, pass_mode=False):
    x0, y0, x1, y1 = rect
    rbox(d, x0, y0, x1, y1, r=7, fill=(11, 17, 26), outline=BORDER, width=1.0)
    px0, py0, px1, py1 = x0 + 44, y0 + 28, x1 - 16, y1 - 30

    def gx(r): return px0 + (r / 1.5) * (px1 - px0)
    def gy(c): return py1 - c * (py1 - py0)

    # Highlight danger resonance zone around r = 0.50 (0.38..0.62)
    d.rectangle(sr(gx(0.38), py0, gx(0.62), py1), fill=(42, 16, 24))
    d.rectangle(sr(gx(1.38), py0, gx(1.50), py1), fill=(42, 16, 24))

    for v in (0.0, 0.25, 0.50, 0.75, 1.0):
        yy = gy(v)
        d.line([(sc(px0), sc(yy)), (sc(px1), sc(yy))], fill=(26, 38, 54), width=max(1, sc(0.7)))
        txt(d, px0 - 6, yy, f"{v:.2f}", FONT_MONO_R, 7.5, TXT_MUTE, "rm")
    for r in (0.0, 0.25, 0.50, 0.75, 1.0, 1.25, 1.50):
        xx = gx(r)
        d.line([(sc(xx), sc(py0)), (sc(xx), sc(py1))], fill=(26, 38, 54), width=max(1, sc(0.7)))
        txt(d, xx, py1 + 10, f"{r:.2f}", FONT_MONO_R, 7.5, TXT_MUTE, "mt")

    # Exact |sin(pi * r)| coupling curve
    pts = []
    for k in range(151):
        rv = 1.5 * k / 150.0
        cv = abs(math.sin(math.pi * rv))
        pts.append((sc(gx(rv)), sc(gy(cv))))
    d.line(pts, fill=CYAN, width=max(1, sc(2.2)))

    # Mark 1080 resonance HIT at r = 0.470 (coupling = 0.996)
    r_val = 0.470 if not pass_mode else 0.540
    c_val = abs(math.sin(math.pi * r_val))
    ox, oy = gx(r_val), gy(c_val)
    dot_c = RED if not pass_mode else GREEN
    d.line([(sc(ox), sc(py1)), (sc(ox), sc(oy))], fill=dot_c, width=max(1, sc(1.2)))
    d.ellipse(sr(ox - 4.5, oy - 4.5, ox + 4.5, oy + 4.5), fill=dot_c, outline=TXT, width=sc(1.2))

    if not pass_mode:
        rbox(d, ox + 10, oy + 4, ox + 132, oy + 32, r=4, fill=(34, 12, 18), outline=RED, width=0.9)
        txt(d, ox + 71, oy + 12, "1080: r = 0.470", FONT_MONO_B, 7.6, (255, 200, 208), "mm")
        txt(d, ox + 71, oy + 24, "Coupling = 0.996!", FONT_MONO_B, 7.4, RED, "mm")
    else:
        rbox(d, ox + 10, oy + 4, ox + 138, oy + 32, r=4, fill=(8, 28, 20), outline=GREEN, width=0.9)
        txt(d, ox + 74, oy + 12, "NE-1078 Spread", FONT_MONO_B, 7.6, GREEN, "mm")
        txt(d, ox + 74, oy + 24, "ΔDk Suppressed!", FONT_MONO_B, 7.4, (165, 244, 212), "mm")

    # Null point callout at r = 1.00 (clean non-overlapping dark pill!)
    nx, ny = gx(1.0), gy(0.0)
    d.ellipse(sr(nx - 3.5, ny - 3.5, nx + 3.5, ny + 3.5), fill=GREEN, outline=TXT, width=sc(0.8))
    rbox(d, nx - 34, ny - 26, nx + 34, ny - 10, r=3, fill=(8, 24, 18), outline=GREEN, width=0.7)
    txt(d, nx, ny - 18, "Null r=1.0", FONT_MONO_B, 7.0, GREEN, "mm")

    txt(d, px0 + 4, y0 + 14, "Half-Pitch Resonance |sin(π·P_pair/P_yarn)|", FONT_SANS_B, 8.9, TXT, "lm")
    txt(d, (px0 + px1) * 0.5, y1 - 8, "Pair-to-Yarn Pitch Ratio  P_pair / P_yarn", FONT_SANS_R, 7.6, TXT_DIM, "mm")


def render_master(out_png, prev_jpg, vp_path, pass_mode=False):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # ── 1. HEADER BAR (y = 0..48) ───────────────────────────────────────────
    d.rectangle(sr(0, 0, LW, 48), fill=HEADER)
    d.line([(0, sc(48)), (W, sc(48))], fill=BORDER, width=sc(1))

    # SMTInsider Brand Mark
    rbox(d, 16, 10, 44, 38, r=6, fill=(18, 42, 46), outline=CYAN, width=1.4)
    txt(d, 30, 24, "SI", FONT_MONO_B, 11.5, CYAN, "mm")
    txt(d, 54, 17, "SMTInsider", FONT_SANS_B, 14.5, TXT, "lm")
    txt(d, 54, 34, "PCB Engineering Toolkit 3D  ·  31-Module Suite", FONT_SANS_R, 8.6, TXT_DIM, "lm")

    # Breadcrumb & Active Spec
    rbox(d, 345, 11, 795, 37, r=5, fill=(16, 25, 38), outline=BORDER, width=0.9)
    txt(d, 358, 24, "GROUP F · EXTENDED SI", FONT_MONO_B, 8.6, CYAN, "lm")
    txt(d, 505, 24, "›  Fiber Weave Effect & Glass-Style Skew (IPC-4412C)", FONT_SANS_B, 9.6, TXT, "lm")

    # Right Live Status Chip
    if not pass_mode:
        rbox(d, 1488, 10, 1900, 38, r=6, fill=(38, 13, 20), outline=RED, width=1.2)
        d.ellipse(sr(1501, 19, 1511, 29), fill=RED)
        txt(d, 1520, 24, "CRITICAL · 92.65 ps (296.5% Gen5 UI) · HALF-PITCH HIT", FONT_MONO_B, 9.0, (255, 195, 205), "lm")
    else:
        rbox(d, 1488, 10, 1900, 38, r=6, fill=(10, 34, 24), outline=GREEN, width=1.2)
        d.ellipse(sr(1501, 19, 1511, 29), fill=GREEN)
        txt(d, 1520, 24, "VERIFIED PASS · 0.43 ps (2.3% 112G PAM4 UI) · 0.0% DSE", FONT_MONO_B, 9.0, (148, 248, 208), "lm")

    # ── 2. MODULE TAB BAR (y = 54..102) ─────────────────────────────────────
    d.rectangle(sr(0, 49, LW, 104), fill=(10, 16, 24))
    d.line([(0, sc(104)), (W, sc(104))], fill=BORDER, width=sc(1))

    tabs = [
        ("2D Field Solver", False),
        ("SerDes Channel", False),
        ("Fiber Weave & Skew", True),
        ("PDN Impedance", False),
        ("EMI Shielding", False),
        ("Thermal Via Array", False),
        ("Planar Magnetics", False),
        ("HDI BGA Fanout", False),
    ]
    tx = 18
    for name, active in tabs:
        tw = 152 if name != "Fiber Weave & Skew" else 182
        if active:
            rbox(d, tx, 59, tx + tw, 94, r=6, fill=(16, 40, 46), outline=CYAN, width=1.3)
            d.rectangle(sr(tx + 12, 91, tx + tw - 12, 94), fill=CYAN)
            txt(d, tx + tw * 0.5, 76, name, FONT_SANS_B, 10.2, CYAN, "mm")
        else:
            rbox(d, tx, 61, tx + tw, 92, r=5, fill=(14, 21, 31), outline=(30, 44, 62), width=0.8)
            txt(d, tx + tw * 0.5, 76.5, name, FONT_SANS_R, 9.6, TXT_DIM, "mm")
        tx += tw + 10

    txt(d, 1898, 76.5, "Solver: IPC-4412C Periodic Dk(x,z) + Sinc(π·L·sinθ/P)  ·  30 fps WebGL", FONT_MONO_R, 8.6, TXT_MUTE, "rm")

    # ── 3. LEFT CONTROL RAIL (x = 18..300, y = 114..1056) ───────────────────
    rbox(d, 18, 114, 300, 1056, r=9, fill=PANEL, outline=BORDER, width=1.0)
    txt(d, 32, 134, "FIBER WEAVE PARAMETERS", FONT_MONO_B, 9.6, CYAN, "lm")
    d.line([(sc(32), sc(148)), (sc(286), sc(148))], fill=BORDER, width=sc(0.9))

    # Section A: Glass Style Selector (8 IPC-4412C pills in 4x2 grid)
    txt(d, 32, 164, "IPC-4412C Glass Fabric Style", FONT_SANS_B, 9.4, TXT, "lm")
    active_glass = "NE-1078" if pass_mode else "1080"
    g_codes = ["7628", "106", "1080", "2116", "3313", "1078", "1067", "NE-1078"]
    for idx, gc in enumerate(g_codes):
        col_i = idx % 2
        row_i = idx // 2
        bx0 = 32 + col_i * 130
        by0 = 180 + row_i * 34
        bx1, by1 = bx0 + 122, by0 + 28
        is_sel = (gc == active_glass)
        is_spread = gc in ("3313", "1078", "1067", "NE-1078")
        if is_sel:
            c_acc = GREEN if pass_mode else RED
            bg_c = (12, 38, 28) if pass_mode else (44, 16, 24)
            rbox(d, bx0, by0, bx1, by1, r=5, fill=bg_c, outline=c_acc, width=1.3)
            txt(d, (bx0 + bx1) * 0.5, (by0 + by1) * 0.5, gc, FONT_MONO_B, 9.4, TXT, "mm")
        else:
            rbox(d, bx0, by0, bx1, by1, r=5, fill=CARD, outline=(46, 72, 92) if is_spread else BORDER, width=0.8)
            txt(d, (bx0 + bx1) * 0.5, (by0 + by1) * 0.5, gc, FONT_MONO_R, 9.0,
                (148, 212, 224) if is_spread else TXT_DIM, "mm")

    # Ply Count Toggle
    txt(d, 32, 332, "Dielectric Ply Architecture", FONT_SANS_B, 9.4, TXT, "lm")
    for i, (plbl, sel) in enumerate([("1-Ply Single", not pass_mode), ("2-Ply Staggered", pass_mode)]):
        bx0 = 32 + i * 130
        bx1 = bx0 + 122
        rbox(d, bx0, 348, bx1, 378, r=5,
             fill=(14, 38, 34) if sel else CARD,
             outline=(GREEN if pass_mode else CYAN) if sel else BORDER,
             width=1.2 if sel else 0.8)
        txt(d, (bx0 + bx1) * 0.5, 363, plbl, FONT_SANS_B if sel else FONT_SANS_R, 8.8,
            TXT if sel else TXT_DIM, "mm")

    # Sliders (Geometry & Dielectric)
    sliders = [
        ("Nominal Core Er",    "4.10",    0.48, CYAN),
        ("Resin Matrix Dk",    "3.10",    0.34, CYAN),
        ("Trace Width W",      "4.5 mil", 0.36, SKY),
        ("Pair Spacing S",     "5.5 mil", 0.42, SKY),
        ("Coupled Length L",   "6.0 in",  0.60, AMBER),
        ("Route Angle θ",      "10.0°" if pass_mode else "0.0°", 0.67 if pass_mode else 0.02, GREEN if pass_mode else RED),
    ]
    sy = 402
    for sl_lbl, sl_val, frac, sl_col in sliders:
        txt(d, 32, sy, sl_lbl, FONT_SANS_R, 9.0, TXT_DIM, "lm")
        txt(d, 286, sy, sl_val, FONT_MONO_B, 9.4, sl_col, "rm")
        # Track
        rbox(d, 32, sy + 12, 286, sy + 18, r=3, fill=(22, 33, 48), outline=None)
        fw = max(8, 254 * frac)
        rbox(d, 32, sy + 12, 32 + fw, sy + 18, r=3, fill=sl_col, outline=None)
        kx = 32 + fw
        d.ellipse(sr(kx - 5.5, sy + 9.5, kx + 5.5, sy + 20.5), fill=TXT, outline=sl_col, width=sc(1.5))
        sy += 46

    # Derived Pair Pitch readout box
    rbox(d, 32, 684, 286, 732, r=6, fill=(13, 22, 34), outline=BORDER_HI, width=0.9)
    txt(d, 44, 699, "Pair Center Pitch (W + S)", FONT_SANS_R, 8.4, TXT_DIM, "lm")
    txt(d, 274, 699, "10.00 mil", FONT_MONO_B, 9.6, CYAN, "rm")
    txt(d, 44, 718, "Active Yarn Pitch (Warp)", FONT_SANS_R, 8.4, TXT_DIM, "lm")
    txt(d, 274, 718, "18.52 mil" if pass_mode else "21.28 mil", FONT_MONO_B, 9.6, TXT, "rm")

    # Protocol Budget Selector
    txt(d, 32, 756, "High-Speed Protocol Budget", FONT_SANS_B, 9.4, TXT, "lm")
    protos = [
        ("PCIe Gen5 · 32 GT/s NRZ",  "UI 31.25 ps · Max 8 ps", not pass_mode),
        ("112G PAM4 · 802.3ck",      "UI 18.82 ps · Max 4 ps", pass_mode),
        ("PCIe Gen6 · 64 GT/s PAM4", "UI 31.25 ps · Max 4 ps", False),
        ("USB4 Gen3 · 40 Gbps",      "UI 50.00 ps · Max 12 ps", False),
    ]
    py = 772
    for pname, psub, psel in protos:
        c_bd = (GREEN if pass_mode else CYAN) if psel else BORDER
        c_bg = (13, 34, 28) if (psel and pass_mode) else ((15, 34, 44) if psel else CARD)
        rbox(d, 32, py, 286, py + 48, r=6, fill=c_bg, outline=c_bd, width=1.2 if psel else 0.8)
        txt(d, 44, py + 16, pname, FONT_SANS_B if psel else FONT_SANS_R, 9.2, TXT if psel else TXT_DIM, "lm")
        txt(d, 44, py + 34, psub, FONT_MONO_R, 8.0, (GREEN if pass_mode else CYAN) if psel else TXT_MUTE, "lm")
        py += 56

    # Physics Formula Footer
    rbox(d, 32, 1000, 286, 1044, r=6, fill=(10, 16, 25), outline=BORDER, width=0.8)
    txt(d, 159, 1015, "Δt_rate = (√Dk_hi − √Dk_lo) / c₀", FONT_MONO_B, 8.0, CYAN, "mm")
    txt(d, 159, 1031, "Sinc(θ) · |sin(π·P_pair/P_yarn)| · f_ply", FONT_MONO_R, 7.6, TXT_DIM, "mm")

    # ── 4. CENTER PANEL — KPIs + 2D WEAVE MAP + DUAL CHARTS + 8-GLASS TABLE ─
    if not pass_mode:
        kpis = [
            ("WORST-CASE SKEW",  "92.65 ps", "RMS 42.62 ps · 15.44 ps/in", RED,    (38, 14, 22)),
            ("UI CONSUMED",      "296.5%",   "PCIe Gen5 UI = 31.25 ps",    RED,    (38, 14, 22)),
            ("DSE FAILURE RISK", "94.5%",    "Exceeds 8.0 ps Max Limit",   RED,    (38, 14, 22)),
            ("HALF-PITCH RATIO", "0.470",    "RESONANCE HIT (0.996×)",     AMBER,  (36, 24, 12)),
        ]
    else:
        kpis = [
            ("WORST-CASE SKEW",  "0.43 ps",  "RMS 0.20 ps · 0.07 ps/in",   GREEN,  (10, 34, 24)),
            ("UI CONSUMED",      "2.3%",     "112G PAM4 UI = 18.82 ps",    GREEN,  (10, 34, 24)),
            ("DSE FAILURE RISK", "0.0%",     "Well Below 2.0 ps Target",   GREEN,  (10, 34, 24)),
            ("GLASS ARCHITECTURE","2-Ply NE","Spread NE-1078 @ θ = 10°",   CYAN,   (12, 30, 38)),
        ]
    kx = 318
    kw = 186
    for title, val, sub, col, bg_k in kpis:
        rbox(d, kx, 114, kx + kw, 188, r=8, fill=bg_k, outline=col, width=1.1)
        txt(d, kx + 12, 129, title, FONT_MONO_B, 7.6, TXT_DIM, "lm")
        txt(d, kx + 12, 155, val,   FONT_MONO_B, 19.5, col, "lm")
        txt(d, kx + 12, 176, sub,   FONT_SANS_R, 7.7, TXT_DIM, "lm")
        kx += kw + 10

    # Section title & 2D Spatial Dk(x,z) Weave Map
    draw_weave_dk_map(img, d, WEAVE_MAP_RECT, pass_mode=pass_mode)

    # Dual Sweep Header & Plots
    txt(d, 318, 508, "SENSITIVITY & RESONANCE SWEEPS", FONT_MONO_B, 9.6, CYAN, "lm")
    txt(d, 1094, 508, "Exact IPC-4412C Engine Curves  ·  L = 6.0 in  ·  P_pair = 10.0 mil", FONT_MONO_R, 8.2, TXT_MUTE, "rm")
    d.line([(sc(318), sc(524)), (sc(1094), sc(524))], fill=BORDER, width=sc(0.9))

    draw_angle_plot(d, ANGLE_PLOT_RECT, pass_mode=pass_mode)
    draw_resonance_plot(d, RES_PLOT_RECT, pass_mode=pass_mode)

    # Bottom 8-Glass IPC-4412C Comparison Table (y = 772..1056)
    rbox(d, 318, 772, 1094, 1056, r=8, fill=PANEL, outline=BORDER, width=1.0)
    txt(d, 334, 790, "IPC-4412C GLASS FABRIC SHOOT-OUT  (L = 6.0 in, P_pair = 10.0 mil)", FONT_MONO_B, 9.2, CYAN, "lm")
    txt(d, 1078, 790, "1-Ply 0°  vs  1-Ply 10°  vs  2-Ply 10°", FONT_MONO_R, 8.2, TXT_DIM, "rm")

    # Table Header
    d.rectangle(sr(328, 804, 1084, 828), fill=(18, 28, 42))
    cols = [
        (340, "STYLE", "lm"), (424, "WEAVE CLASS", "lm"), (546, "PITCH", "rm"),
        (638, "0° 1-PLY", "rm"), (730, "10° 1-PLY", "rm"), (822, "10° 2-PLY", "rm"),
        (896, "COST", "rm"), (972, "PCIE G5", "mm"), (1046, "112G PAM4", "mm"),
    ]
    for cx_p, clbl, canc in cols:
        txt(d, cx_p, 816, clbl, FONT_MONO_B, 7.8, TXT_DIM, canc)

    ry = 830
    for idx, row in enumerate(GLASS_ROWS):
        code, wcls, pit, s0, s10, s10_2, cost, g5, p112 = row
        is_hi = (code == active_glass)
        bg_r = ((14, 40, 30) if pass_mode else (44, 16, 24)) if is_hi else ((13, 20, 30) if idx % 2 == 0 else (16, 24, 36))
        d.rectangle(sr(328, ry, 1084, ry + 26), fill=bg_r)
        if is_hi:
            d.rectangle(sr(328, ry, 333, ry + 26), fill=GREEN if pass_mode else RED)
        txt(d, 340, ry + 13, code, FONT_MONO_B, 8.6, TXT if is_hi else (CYAN if idx >= 4 else TXT_DIM), "lm")
        txt(d, 424, ry + 13, wcls, FONT_SANS_R, 8.3, TXT_DIM, "lm")
        txt(d, 546, ry + 13, f"{pit:.1f} mil", FONT_MONO_R, 8.2, TXT_DIM, "rm")
        txt(d, 638, ry + 13, f"{s0:.2f} ps", FONT_MONO_B if s0 > 50 else FONT_MONO_R, 8.3, RED if s0 > 20 else AMBER, "rm")
        txt(d, 730, ry + 13, f"{s10:.2f} ps", FONT_MONO_R, 8.3, GREEN if s10 <= 4.0 else AMBER, "rm")
        txt(d, 822, ry + 13, f"{s10_2:.2f} ps", FONT_MONO_B, 8.4, GREEN if s10_2 <= 2.0 else AMBER, "rm")
        txt(d, 896, ry + 13, cost, FONT_MONO_R, 8.1, TXT_DIM, "rm")
        for b_x, b_st in [(972, g5), (1046, p112)]:
            bc = GREEN if b_st == "PASS" else (AMBER if b_st == "WARN" else RED)
            bbg = (10, 34, 24) if b_st == "PASS" else ((36, 26, 10) if b_st == "WARN" else (42, 14, 20))
            rbox(d, b_x - 26, ry + 4, b_x + 26, ry + 22, r=3, fill=bbg, outline=bc, width=0.8)
            txt(d, b_x, ry + 13, b_st, FONT_MONO_B, 7.2, bc, "mm")
        ry += 27

    # ── 5. RIGHT 3D VIEWPORT (x = 1128..1898, y = 114..700) ─────────────────
    vx0, vy0, vx1, vy1 = VP_RECT
    rbox(d, vx0 - 2, vy0 - 2, vx1 + 2, vy1 + 2, r=10, fill=(10, 16, 25), outline=BORDER_HI, width=1.2)
    if os.path.exists(vp_path):
        vp_im = Image.open(vp_path).convert("RGB")
        tw, th = sc(vx1 - vx0), sc(vy1 - vy0)
        if vp_im.size != (tw, th):
            vp_im = vp_im.resize((tw, th), Image.Resampling.LANCZOS)
        img.paste(vp_im, (sc(vx0), sc(vy0)))
    d.rectangle(sr(vx0, vy0, vx1, vy1), outline=BORDER_HI, width=sc(1.1))

    # Native 6K Viewport Overlay Pills (crisp vector!)
    rbox(d, vx0 + 14, vy0 + 14, vx0 + 344, vy0 + 48, r=6, fill=(10, 16, 26), outline=CYAN, width=1.0)
    txt(d, vx0 + 26, vy0 + 31, "3D WEAVE & PULSE LAB  ·  " + ("NE-1078 2-Ply @ 10°" if pass_mode else "1080 1-Ply @ 0°"),
        FONT_MONO_B, 9.0, CYAN, "lm")

    pill_c = GREEN if pass_mode else RED
    rbox(d, vx1 - 196, vy0 + 14, vx1 - 14, vy0 + 48, r=6,
         fill=(10, 34, 24) if pass_mode else (42, 14, 22), outline=pill_c, width=1.1)
    txt(d, vx1 - 105, vy0 + 31, "Δt = 0.43 ps  PASS" if pass_mode else "Δt = 92.65 ps  CRIT",
        FONT_MONO_B, 9.4, pill_c, "mm")

    # Bottom Viewport Legend Bar
    rbox(d, vx0 + 14, vy1 - 44, vx1 - 14, vy1 - 12, r=6, fill=(9, 15, 24), outline=BORDER, width=0.9)
    leg_items = [
        (vx0 + 30,  (42, 218, 232), "D+ Trace (Glass Spine)"),
        (vx0 + 210, (245, 168, 42), "D− Trace (Resin Window)"),
        (vx0 + 398, GREEN if pass_mode else RED, "Δt Phase Skew Bridge"),
        (vx0 + 572, (112, 180, 255), "Dk(x,z) Permittivity Floor"),
    ]
    for lx, lcol, ltxt in leg_items:
        d.rectangle(sr(lx, vy1 - 33, lx + 12, vy1 - 23), fill=lcol)
        txt(d, lx + 18, vy1 - 28, ltxt, FONT_SANS_B, 8.1, TXT_DIM, "lm")

    # ── 6. BOTTOM RIGHT TELEMETRY & MITIGATION ADVISOR (y = 716..1056) ──────
    # Left Subcard: Dielectric Velocity & Phase Delay Breakdown
    rbox(d, 1128, 716, 1504, 1056, r=8, fill=PANEL, outline=BORDER, width=1.0)
    txt(d, 1144, 736, "PROPAGATION PHYSICS BREAKDOWN", FONT_MONO_B, 9.2, CYAN, "lm")
    d.line([(sc(1144), sc(752)), (sc(1488), sc(752))], fill=BORDER, width=sc(0.9))

    if not pass_mode:
        phys_rows = [
            ("Local Resin Dk (Low)",      "3.73",        GREEN),
            ("Local Knuckle Dk (High)",   "4.47",        SKY),
            ("Permittivity Swing ΔDk",    "0.737",       RED),
            ("Fast Velocity (Resin)",     "6.10 in/ns",  GREEN),
            ("Slow Velocity (Glass)",     "5.58 in/ns",  AMBER),
            ("Unit Skew Rate Δt/L",       "15.44 ps/in", RED),
            ("Worst-Case Skew (6 in)",    "92.65 ps",    RED),
            ("Statistical RMS Skew",      "42.62 ps",    AMBER),
            ("Common-Mode Conversion",    "Scd21 > −8 dB", RED),
        ]
    else:
        phys_rows = [
            ("Local Resin Dk (Low)",      "3.68",        GREEN),
            ("Local Knuckle Dk (High)",   "3.75",        CYAN),
            ("Permittivity Swing ΔDk",    "0.072",       GREEN),
            ("2-Ply Stagger Factor",      "0.68× (√2)",  CYAN),
            ("10° Sinc Averaging",        "0.08× Floor", GREEN),
            ("Unit Skew Rate Δt/L",       "0.072 ps/in", GREEN),
            ("Worst-Case Skew (6 in)",    "0.43 ps",     GREEN),
            ("Statistical RMS Skew",      "0.20 ps",     GREEN),
            ("Common-Mode Conversion",    "Scd21 < −38 dB", GREEN),
        ]
    py = 768
    for pl, pv, pc in phys_rows:
        txt(d, 1144, py, pl, FONT_SANS_R, 9.0, TXT_DIM, "lm")
        txt(d, 1488, py, pv, FONT_MONO_B, 9.4, pc, "rm")
        d.line([(sc(1144), sc(py + 14)), (sc(1488), sc(py + 14))], fill=(24, 35, 50), width=sc(0.7))
        py += 31

    # Right Subcard: Mitigation Playbook & Zig-Zag Geometry Advisor
    rbox(d, 1520, 716, 1898, 1056, r=8, fill=PANEL, outline=BORDER, width=1.0)
    txt(d, 1536, 736, "MITIGATION PLAYBOOK (IPC-4412C)", FONT_MONO_B, 9.2, AMBER if not pass_mode else GREEN, "lm")
    d.line([(sc(1536), sc(752)), (sc(1882), sc(752))], fill=BORDER, width=sc(0.9))

    steps = [
        ("01", "Route Rotation θ ≥ 10°–12°",
         "Cuts 1080 skew 12.5× (92.65 → 7.41 ps);",
         "±10° zig-zag leg = 3.1 mm across weave.", CYAN),
        ("02", "Switch to Spread Glass (3313 / 1078)",
         "Flattened ribbons slash ΔDk ~4×;",
         "1078 @ 10° hits 1.55 ps Gen5 PASS.", SKY),
        ("03", "2-Ply Phase-Staggered Prepreg",
         "Random ply offset adds 0.68× averaging;",
         "1078 2-ply @ 10° drops to 1.05 ps.", VIOLET),
        ("04", "Low-Dk NE-1078 for 112G PAM4",
         "Matches glass Dk to resin matrix →",
         "0.43 ps (2.3% UI, 0.0% DSE risk).", GREEN),
    ]
    sy = 766
    for num, stitle, sline1, sline2, scol in steps:
        rbox(d, 1536, sy, 1882, sy + 64, r=6, fill=CARD, outline=(scol if (pass_mode and num == "04") else BORDER),
             width=1.1 if (pass_mode and num == "04") else 0.8)
        rbox(d, 1546, sy + 10, 1574, sy + 36, r=4, fill=(14, 24, 36), outline=scol, width=0.9)
        txt(d, 1560, sy + 23, num, FONT_MONO_B, 9.0, scol, "mm")
        txt(d, 1584, sy + 18, stitle, FONT_SANS_B, 9.2, TXT, "lm")
        txt(d, 1584, sy + 37, sline1, FONT_SANS_R, 7.7, TXT_DIM, "lm")
        txt(d, 1584, sy + 51, sline2, FONT_SANS_R, 7.7, TXT_DIM, "lm")
        sy += 70

    # Save 6K Master + 1080p QA preview
    img.save(out_png, optimize=False)
    prev = img.resize((LW, LH), Image.Resampling.LANCZOS)
    prev.save(prev_jpg, quality=92)
    print(f"[ui_6k] Saved {out_png} ({W}x{H}) & {prev_jpg}", flush=True)


if __name__ == "__main__":
    os.makedirs(TMP, exist_ok=True)
    render_master(f"{TMP}/ui_6k_master.png", f"{TMP}/ui_6k_preview.jpg", APP_VP_CRIT, pass_mode=False)
    vp_pass = APP_VP_PASS if os.path.exists(APP_VP_PASS) else APP_VP_CRIT
    render_master(f"{TMP}/ui_6k_pass.png", f"{TMP}/ui_6k_pass_prev.jpg", vp_pass, pass_mode=True)
