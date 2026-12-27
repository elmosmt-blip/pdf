#!/usr/bin/env python3
"""
Native 1920x1080 @ 30fps ZERO-BLUR Compositor for SMTInsider — 2D EM Field Solver (ext-field-solver-2d).
Duration: 152.00 s (4,560 frames).
Strict zero-blur architecture:
  - UI crops strictly DOWNSCALE from TRUE 6K (5760x3240) -> 1920x1080 via LANCZOS.
  - All HUD overlays, animated sweep cursors, 6-card PDE matrix & typography rendered natively at 1920x1080.
  - 3D clips (s1_3d.mp4, s4_3d.mp4) decoded natively at 1920x1080 RGB24 via ffmpeg pipe (zero upscaling).
  - Single-pass encode H.264 High CRF 16 -preset slow + 192k AAC stereo muxed with /tmp/fs2d_vid/master_audio.wav.
"""
import argparse
import math
import os
import subprocess
import sys
import time
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
FPS = 30
TOTAL_SEC = 152.00
TOTAL_FRAMES = int(round(TOTAL_SEC * FPS))  # 4560
S6K = 3

FFMPEG = "/tmp/c2v-bin/ffmpeg"
TMP = "/tmp/fs2d_vid"
OUT_MP4 = "demos/smtinsider_field_solver_2d/smtinsider_field_solver_2d_explainer.mp4"

FONT_SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_SANS_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_MONO_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
FONT_MONO_R = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

_FC = {}
def fnt(path, sz):
    k = (path, int(round(sz)))
    if k not in _FC:
        _FC[k] = ImageFont.truetype(path, k[1])
    return _FC[k]

# Palette
BG_DARK = (8, 13, 20)
PANEL   = (14, 21, 31)
CARD    = (17, 26, 39)
BORDER  = (42, 60, 82)
CYAN    = (83, 209, 204)
AMBER   = (242, 184, 86)
GREEN   = (52, 211, 153)
RED     = (244, 82, 102)
VIOLET  = (168, 128, 250)
TXT     = (236, 243, 250)
TXT_DIM = (156, 174, 196)

# Shared exact logical coordinates from render_ui_6k.py
FIELD_CANVAS_RECT = (318, 200, 1094, 482)
MASK_PLOT_RECT    = (318, 542, 694, 756)
DK2_PLOT_RECT     = (718, 542, 1094, 756)
VP_RECT           = (1128, 114, 1898, 700)

# Exact verified High (120x68, 8,160 cells) engine sweeps (including exact nominal 0.80 mil point!)
MASK_SWEEP = [
    (0.0, 104.47, 55.65, 12.21), (0.3, 99.83, 54.59,  9.90),
    (0.6,  99.01, 53.61, 10.17), (0.8, 95.90, 53.27,  7.47),
    (0.9,  95.82, 52.82,  7.49), (1.2, 94.50, 52.47,  6.35),
    (1.5,  93.77, 52.11,  5.87), (1.8, 92.48, 51.87,  4.43),
    (2.1,  92.00, 51.58,  3.99), (2.4, 90.93, 51.37,  2.96),
    (2.7,  90.25, 51.05,  1.90), (3.0, 89.60, 50.83,  1.33),
]
DK2_SWEEP = [
    (2.8, 104.97,  1.74, 3.390), (3.0, 103.21,  1.48, 3.507),
    (3.2, 101.54,  1.22, 3.623), (3.4,  99.96,  0.96, 3.738),
    (3.6,  98.45,  0.72, 3.854), (3.8,  97.01,  0.47, 3.970),
    (4.0,  95.63,  0.24, 4.085), (4.2,  94.31,  0.00, 4.200),
    (4.4,  93.04, -0.23, 4.315), (4.6,  91.83, -0.46, 4.430),
    (4.8,  90.66, -0.68, 4.545),
]

# Exact timeline boundaries (matched verbatim to mix_audio.py!)
S1_HOOK_END = 7.20
S1_HERO_END = 10.20
S1_END      = 13.00
S2_END      = 52.00
S3_END      = 94.50
S4_END      = 138.50
S5_END_CARD = 147.20


def clamp(v, lo=0.0, hi=1.0): return max(lo, min(hi, v))
def lerp(a, b, t): return a + (b - a) * t
def smoothstep(e0, e1, x):
    t = clamp((x - e0) / max(1e-6, e1 - e0))
    return t * t * (3.0 - 2.0 * t)
def ease(t):
    t = clamp(t)
    return t * t * (3.0 - 2.0 * t)
def fade_env(t, t0, t1, fin=0.35, fout=0.35):
    if t < t0 or t > t1: return 0.0
    return min(clamp((t - t0) / max(1e-4, fin)), clamp((t1 - t) / max(1e-4, fout)))


def interp_sweep(table, x):
    if x <= table[0][0]:
        return table[0][1:]
    if x >= table[-1][0]:
        return table[-1][1:]
    for i in range(len(table) - 1):
        x0, x1 = table[i][0], table[i + 1][0]
        if x0 <= x <= x1:
            u = (x - x0) / max(1e-9, x1 - x0)
            return tuple(lerp(table[i][k], table[i + 1][k], u) for k in range(1, len(table[0])))
    return table[-1][1:]


class VideoReader:
    """Streaming 1920x1080 RGB24 reader using ffmpeg subprocess."""
    def __init__(self, path):
        self.path = path
        self.proc = subprocess.Popen(
            [FFMPEG, "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=W * H * 3 * 2
        )
        self.last = None

    def next_frame(self):
        n = W * H * 3
        buf = self.proc.stdout.read(n)
        if len(buf) < n:
            if self.last is not None:
                return self.last.copy()
            return Image.new("RGB", (W, H), BG_DARK)
        im = Image.frombytes("RGB", (W, H), buf)
        self.last = im
        return im.copy()

    def close(self):
        try:
            self.proc.stdout.close()
            self.proc.wait(timeout=5)
        except Exception:
            pass


def crop_6k(ui_6k, cx, cy, cw):
    """Strictly downscale a 16:9 crop centered at logical (cx, cy) with logical width cw from 6K -> 1080p."""
    cw = clamp(cw, 640.0, 1920.0)
    ch = cw * (1080.0 / 1920.0)
    x0 = clamp(cx - cw * 0.5, 0.0, 1920.0 - cw)
    y0 = clamp(cy - ch * 0.5, 0.0, 1080.0 - ch)
    box = (int(round(x0 * S6K)), int(round(y0 * S6K)),
           int(round((x0 + cw) * S6K)), int(round((y0 + ch) * S6K)))
    return ui_6k.crop(box).resize((W, H), Image.Resampling.LANCZOS), (x0, y0, cw, ch)


def map_pt(lx, ly, vp):
    x0, y0, cw, ch = vp
    return ((lx - x0) / cw * W, (ly - y0) / ch * H)


def draw_hud_pill(base, x0, y0, x1, y1, title, subtitle="", accent=CYAN, alpha=1.0):
    if alpha <= 0.01:
        return base
    a_bg = int(round(218 * alpha))
    a_bd = int(round(235 * alpha))
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rounded_rectangle((int(x0), int(y0), int(x1), int(y1)), radius=12,
                         fill=(9, 15, 25, a_bg), outline=(*accent, a_bd), width=2)
    od.rounded_rectangle((int(x0), int(y0), int(x0 + 6), int(y1)), radius=3,
                         fill=(*accent, int(round(255 * alpha))))
    if subtitle:
        od.text((int(x0 + 22), int(y0 + 16)), title, font=fnt(FONT_MONO_B, 21), fill=(*accent, int(round(255 * alpha))))
        od.text((int(x0 + 22), int(y0 + 46)), subtitle, font=fnt(FONT_SANS_R, 19), fill=(*TXT, int(round(240 * alpha))))
    else:
        od.text((int(x0 + 22), int((y0 + y1) / 2)), title, font=fnt(FONT_MONO_B, 21),
                fill=(*TXT, int(round(250 * alpha))), anchor="lm")
    return Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")


def draw_bottom_caption(base, tag, headline, metrics="", accent=CYAN, alpha=1.0):
    if alpha <= 0.01:
        return base
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    y0, y1 = 966, 1048
    od.rounded_rectangle((56, y0, 1864, y1), radius=12,
                         fill=(7, 12, 20, int(248 * alpha)),
                         outline=(*accent, int(225 * alpha)), width=2)
    tw = max(180, len(tag) * 12 + 34)
    tag_x = 70 + tw
    tag_bg = (int(8 + accent[0] * 0.16), int(14 + accent[1] * 0.16), int(22 + accent[2] * 0.16), int(250 * alpha))
    od.rounded_rectangle((70, y0 + 14, tag_x, y1 - 14), radius=7,
                         fill=tag_bg, outline=(*accent, int(235 * alpha)), width=1)
    od.text(((70 + tag_x) // 2, (y0 + y1) // 2), tag, font=fnt(FONT_MONO_B, 17),
            fill=(*accent, int(255 * alpha)), anchor="mm")
    od.text((tag_x + 22, (y0 + y1) // 2), headline, font=fnt(FONT_SANS_B, 21),
            fill=(*TXT, int(255 * alpha)), anchor="lm")
    if metrics:
        od.text((1840, (y0 + y1) // 2), metrics, font=fnt(FONT_MONO_B, 18),
                fill=(*AMBER, int(255 * alpha)), anchor="rm")
    return Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")


def draw_focus_rect(base, lx0, ly0, lx1, ly1, vp, col=CYAN, alpha=1.0, label=""):
    if alpha <= 0.01:
        return base
    p0 = map_pt(lx0, ly0, vp)
    p1 = map_pt(lx1, ly1, vp)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rounded_rectangle((int(p0[0]), int(p0[1]), int(p1[0]), int(p1[1])), radius=10,
                         fill=(*col, int(18 * alpha)), outline=(*col, int(235 * alpha)), width=3)
    if label:
        bw = len(label) * 11 + 30
        bx0 = clamp(p0[0], 20, W - bw - 20)
        by0 = max(14, int(p0[1]) - 38)
        od.rounded_rectangle((int(bx0), by0, int(bx0 + bw), by0 + 32), radius=6,
                             fill=(8, 15, 25, int(235 * alpha)), outline=(*col, int(240 * alpha)), width=2)
        od.text((int(bx0) + 14, by0 + 16), label, font=fnt(FONT_MONO_B, 17),
                fill=(*col, int(255 * alpha)), anchor="lm")
    return Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")


def render_hero_card(t_local, dur, bg_frame):
    """Scene 1 Flagship Hero Title Card (7.20 -> 10.20 s)."""
    u = clamp(t_local / max(1e-4, dur))
    a = min(smoothstep(0.0, 0.14, u), 1.0 - smoothstep(0.84, 1.0, u))

    arr = np.asarray(bg_frame, dtype=np.float32) * 0.24
    base = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    od.rounded_rectangle((110, 120, 1810, 960), radius=24,
                         fill=(9, 15, 25, int(218 * a)), outline=(*CYAN, int(185 * a)), width=2)
    od.rectangle((110, 120, 1810, 126), fill=(*CYAN, int(255 * a)))

    od.rounded_rectangle((740, 184, 1180, 236), radius=10,
                         fill=(16, 48, 56, int(230 * a)), outline=(*CYAN, int(240 * a)), width=2)
    od.text((960, 210), "SMTINSIDER  ·  SI & HIGH-SPEED", font=fnt(FONT_MONO_B, 21),
            fill=(*CYAN, int(255 * a)), anchor="mm")

    od.text((960, 355), "2D EM Field Solver", font=fnt(FONT_SANS_B, 86),
            fill=(*TXT, int(255 * a)), anchor="mm")
    od.text((960, 444), "Conservative Finite-Volume Laplace PDE  ·  Even/Odd Quasi-TEM Modal Extractor",
            font=fnt(FONT_SANS_R, 29), fill=(*TXT_DIM, int(245 * a)), anchor="mm")

    od.rounded_rectangle((380, 502, 1540, 574), radius=12,
                         fill=(13, 24, 36, int(240 * a)), outline=(*VIOLET, int(220 * a)), width=2)
    od.text((960, 538), "∇ · ( ε(x,y) ∇V ) = 0     |     Z₀ = 1 / ( c₀ √(C · C_air) )",
            font=fnt(FONT_MONO_B, 24), fill=(212, 232, 255, int(255 * a)), anchor="mm")

    badges = [
        ("COATED DIFF MICROSTRIP", "95.90 Ω", "−8.57 Ω Mask Shift", CYAN),
        ("FINITE-VOLUME GRID",     "8,160 Cells", "High 120×68 · 477 Iters", VIOLET),
        ("TRAPEZOIDAL ETCH",       "78° Sidewall", "W_base 7.0 → W_top 6.40 mil", AMBER),
        ("INHOM. STRIPLINE",       "0.84 ps/in", "14.5× Lower FEXT Skew", GREEN),
    ]
    bw, gap = 374, 24
    sx = 960 - (4 * bw + 3 * gap) // 2
    for i, (k, v, s, col) in enumerate(badges):
        bi = smoothstep(0.08 + i * 0.08, 0.28 + i * 0.08, u) * a
        bx0 = sx + i * (bw + gap)
        by0 = 636 + int((1.0 - bi) * 26)
        od.rounded_rectangle((bx0, by0, bx0 + bw, by0 + 194), radius=14,
                             fill=(14, 23, 35, int(235 * bi)), outline=(*col, int(220 * bi)), width=2)
        od.rectangle((bx0, by0, bx0 + bw, by0 + 5), fill=(*col, int(255 * bi)))
        od.text((bx0 + bw // 2, by0 + 36), k, font=fnt(FONT_MONO_B, 15), fill=(*TXT_DIM, int(240 * bi)), anchor="mm")
        od.text((bx0 + bw // 2, by0 + 98), v, font=fnt(FONT_MONO_B, 38), fill=(*col, int(255 * bi)), anchor="mm")
        od.text((bx0 + bw // 2, by0 + 154), s, font=fnt(FONT_SANS_R, 18), fill=(*TXT, int(235 * bi)), anchor="mm")

    od.text((960, 898), "No closed-form guessing — real solved 2D electrostatic fields for fab-ready impedance control",
            font=fnt(FONT_SANS_R, 22), fill=(*TXT_DIM, int(230 * a)), anchor="mm")

    return Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")


def render_6card_pde_matrix(t_local, dur):
    """Scene 3 Part 3 (81.00 -> 94.50 s): 6-Card Finite-Volume 2D PDE Architecture Matrix."""
    u = clamp(t_local / max(1e-4, dur))
    a_all = min(smoothstep(0.0, 0.06, u), 1.0 - smoothstep(0.92, 1.0, u))

    base = Image.new("RGB", (W, H), BG_DARK)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    for gx in range(0, W, 80):
        od.line([(gx, 0), (gx, H)], fill=(18, 28, 42, 120), width=1)
    for gy in range(0, H, 80):
        od.line([(0, gy), (W, gy)], fill=(18, 28, 42, 120), width=1)

    od.rounded_rectangle((68, 44, 342, 86), radius=8,
                         fill=(16, 48, 56, int(230 * a_all)), outline=(*CYAN, int(230 * a_all)), width=2)
    od.text((205, 65), "2D PDE ENGINE ARCHITECTURE", font=fnt(FONT_MONO_B, 16), fill=(*CYAN, int(255 * a_all)), anchor="mm")
    od.text((366, 65), "Six Physics Pillars Behind Every SMTInsider Field Solution",
            font=fnt(FONT_SANS_B, 34), fill=(*TXT, int(255 * a_all)), anchor="lm")

    cards = [
        ("01", "CONSERVATIVE FINITE-VOLUME PDE", "∇ · ( ε(x,y) ∇V ) = 0",
         "Harmonic face permittivity ε_{i+½} = 2ε_i ε_j / (ε_i + ε_j)\npreserves exact electric flux D_n across Air / Mask / FR-4 jumps.",
         "Zero charge-conservation drift", CYAN),
        ("02", "RED-BLACK SOR RELAXATION", "120 × 68 = 8,160 Cells",
         "Checkerboard over-relaxation (ω = 1.82) converges in 477\niterations to residual < 10⁻⁵ V across arbitrary stackups.",
         "Sub-millisecond browser solve", VIOLET),
        ("03", "DUAL-PASS CAPACITANCE SOLVE", "Z₀ = 1 / ( c₀ √(C · C_air) )",
         "Gauss contour integration in dielectric (C) and vacuum (C_air)\nextracts exact ε_eff = C / C_air and inductance L = 1 / (c₀² C_air).",
         "Exact RLGC per-unit-length", GREEN),
        ("04", "EVEN / ODD MODAL EXTRACTION", "Z_diff = 2·Z_odd | Z_comm = ½·Z_even",
         "Solves +0.5V/−0.5V Odd mode and +1V/+1V Even mode directly\nto quantify capacitive coupling k_C vs inductive coupling k_L.",
         "Coated MS: 95.90 Ω · k_C 11.5%", AMBER),
        ("05", "TRAPEZOIDAL ETCH & LPI MASK", "78° Cu Sidewall + 0.8 mil Mask",
         "Rasterizes exact etched trapezoid (7.0 → 6.40 mil top) and\nconformal Dk 3.5 solder mask that shifts Z_diff by −8.57 Ω.",
         "Eliminates −10.4 Ω formula bias", RED),
        ("06", "MODAL SKEW & FEXT SUPPRESSION", "FEXT ∝ ( k_C − k_L ) / 4",
         "Microstrip air fringe creates 12.21 ps/in skew; Inhomogeneous\nStripline equalizes k_C (8.8%) ≈ k_L (9.3%) → 0.84 ps/in (14.5×).",
         "0.00 ps/in at exact Dk2 = Dk1", GREEN),
    ]

    cw, ch = 568, 404
    gapx, gapy = 38, 34
    sx = (W - (3 * cw + 2 * gapx)) // 2
    sy = 128

    for idx, (num, title, eq, desc, foot, col) in enumerate(cards):
        col_i = idx % 3
        row_i = idx // 3
        t0 = 0.04 + idx * 0.09
        ci = smoothstep(t0, t0 + 0.14, u) * a_all
        if ci <= 0.01:
            continue
        x0 = sx + col_i * (cw + gapx)
        y0 = sy + row_i * (ch + gapy) + int((1.0 - ci) * 28)
        od.rounded_rectangle((x0, y0, x0 + cw, y0 + ch), radius=16,
                             fill=(14, 22, 34, int(242 * ci)), outline=(*col, int(215 * ci)), width=2)
        od.rectangle((x0, y0, x0 + cw, y0 + 6), fill=(*col, int(255 * ci)))
        od.rounded_rectangle((x0 + 22, y0 + 24, x0 + 78, y0 + 64), radius=8,
                             fill=(*col, int(38 * ci)), outline=(*col, int(230 * ci)), width=1)
        od.text((x0 + 50, y0 + 44), num, font=fnt(FONT_MONO_B, 21), fill=(*col, int(255 * ci)), anchor="mm")
        od.text((x0 + 96, y0 + 44), title, font=fnt(FONT_MONO_B, 17), fill=(*TXT, int(255 * ci)), anchor="lm")

        od.rounded_rectangle((x0 + 22, y0 + 88, x0 + cw - 22, y0 + 162), radius=10,
                             fill=(9, 15, 24, int(240 * ci)), outline=(*BORDER, int(220 * ci)), width=1)
        od.text((x0 + cw // 2, y0 + 125), eq, font=fnt(FONT_MONO_B, 20), fill=(*col, int(255 * ci)), anchor="mm")

        lines = desc.split("\n")
        for li, ln in enumerate(lines):
            od.text((x0 + 26, y0 + 198 + li * 34), ln, font=fnt(FONT_SANS_R, 15.5),
                    fill=(*TXT_DIM, int(245 * ci)), anchor="la")

        od.rounded_rectangle((x0 + 22, y0 + ch - 66, x0 + cw - 22, y0 + ch - 22), radius=8,
                             fill=(*col, int(30 * ci)), outline=(*col, int(190 * ci)), width=1)
        od.text((x0 + cw // 2, y0 + ch - 44), foot, font=fnt(FONT_MONO_B, 17),
                fill=(*col, int(255 * ci)), anchor="mm")

    return Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")


def render_precheck_ok(ui_full, t_local, dur):
    """Scene 5 Part 1 (138.50 -> 147.20 s): Full 6K UI + Crisp Animated PRE-CHECK OK Sign-Off Overlay."""
    u = clamp(t_local / max(1e-4, dur))
    a = min(smoothstep(0.0, 0.12, u), 1.0 - smoothstep(0.88, 1.0, u))

    arr = np.asarray(ui_full, dtype=np.float32) * (1.0 - 0.58 * a)
    base = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    cx0, cy0, cx1, cy1 = 300, 176, 1620, 904
    od.rounded_rectangle((cx0, cy0, cx1, cy1), radius=22,
                         fill=(9, 17, 26, int(244 * a)), outline=(*GREEN, int(240 * a)), width=3)
    od.rectangle((cx0, cy0, cx1, cy0 + 8), fill=(*GREEN, int(255 * a)))

    od.rounded_rectangle((770, cy0 + 38, 1150, cy0 + 96), radius=12,
                         fill=(14, 58, 42, int(245 * a)), outline=(*GREEN, int(255 * a)), width=2)
    od.text((960, cy0 + 67), "✓  PRE-CHECK OK · SOLVER VERIFIED", font=fnt(FONT_MONO_B, 18),
            fill=(*GREEN, int(255 * a)), anchor="mm")

    od.text((960, cy0 + 148), "2D EM Field Solver — Fab-Ready Sign-Off",
            font=fnt(FONT_SANS_B, 42), fill=(*TXT, int(255 * a)), anchor="mm")

    checks = [
        ("Coated Diff Microstrip",  "Z_diff = 95.90 Ω  (−8.57 Ω mask shift captured)",   "PASS", CYAN),
        ("Inhomogeneous Stripline", "Z_diff = 99.19 Ω  ·  Modal Skew 0.84 ps/in (14.5×)", "PASS", GREEN),
        ("Trapezoidal Cu Geometry", "78° Etch Sidewall  (7.00 → 6.40 mil top width)",    "PASS", AMBER),
        ("Conservative Laplace PDE","High 120×68 (8,160 cells)  ·  Residual < 10⁻⁵ V",    "PASS", VIOLET),
        ("All 4 Topologies Ready",  "Microstrip · Coated · Inhom. Stripline · CBCPW",     "PASS", GREEN),
    ]
    ry = cy0 + 216
    for i, (k, v, st, col) in enumerate(checks):
        ci = smoothstep(0.08 + i * 0.08, 0.24 + i * 0.08, u) * a
        od.rounded_rectangle((cx0 + 54, ry, cx1 - 54, ry + 78), radius=12,
                             fill=(15, 25, 37, int(240 * ci)), outline=(*BORDER, int(220 * ci)), width=1)
        od.text((cx0 + 84, ry + 39), k, font=fnt(FONT_SANS_B, 22), fill=(*TXT, int(255 * ci)), anchor="lm")
        od.text((cx0 + 440, ry + 39), v, font=fnt(FONT_MONO_R, 19), fill=(*col, int(255 * ci)), anchor="lm")
        od.rounded_rectangle((cx1 - 178, ry + 18, cx1 - 76, ry + 60), radius=8,
                             fill=(14, 56, 40, int(240 * ci)), outline=(*GREEN, int(240 * ci)), width=1)
        od.text((cx1 - 127, ry + 39), f"✓ {st}", font=fnt(FONT_MONO_B, 18), fill=(*GREEN, int(255 * ci)), anchor="mm")
        ry += 92

    return Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")


def render_end_card(t_local, dur):
    """Scene 5 Part 2 (147.20 -> 152.00 s): Flagship SMTInsider End Card + clean fade-to-black tail."""
    u = clamp(t_local / max(1e-4, dur))
    a_in = smoothstep(0.0, 0.16, u)
    a_out = 1.0 - smoothstep(0.80, 1.0, u)
    a = a_in * a_out

    base = Image.new("RGB", (W, H), BG_DARK)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    for gx in range(0, W, 96):
        od.line([(gx, 0), (gx, H)], fill=(18, 30, 44, int(110 * a)), width=1)
    for gy in range(0, H, 96):
        od.line([(0, gy), (W, gy)], fill=(18, 30, 44, int(110 * a)), width=1)

    od.rounded_rectangle((740, 250, 1180, 314), radius=14,
                         fill=(16, 48, 56, int(240 * a)), outline=(*CYAN, int(255 * a)), width=2)
    od.text((960, 282), "SMTINSIDER", font=fnt(FONT_MONO_B, 34), fill=(*CYAN, int(255 * a)), anchor="mm")

    od.text((960, 424), "2D EM Field Solver", font=fnt(FONT_SANS_B, 76), fill=(*TXT, int(255 * a)), anchor="mm")
    od.text((960, 506), "Real Finite-Volume Laplace Physics  ·  Zero Analytical Guesswork",
            font=fnt(FONT_SANS_R, 30), fill=(*TXT_DIM, int(245 * a)), anchor="mm")

    od.rounded_rectangle((460, 580, 1460, 660), radius=14,
                         fill=(14, 24, 36, int(235 * a)), outline=(*GREEN, int(220 * a)), width=2)
    od.text((960, 620), "Microstrip  ·  Conformal Mask  ·  Inhomogeneous Stripline  ·  CBCPW",
            font=fnt(FONT_MONO_B, 22), fill=(*GREEN, int(255 * a)), anchor="mm")

    od.text((960, 748), "PCB Engineering Toolkit 3D  ·  Browser-Native SI & High-Speed Suite",
            font=fnt(FONT_SANS_R, 23), fill=(*TXT_DIM, int(220 * a)), anchor="mm")

    return Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")


def draw_live_mask_sweep(base, vp, u_sweep):
    """Draw animated live cursor & telemetry card directly over MASK_PLOT_RECT."""
    x0, y0, x1, y1 = MASK_PLOT_RECT
    px0, py0, px1, py1 = x0 + 42, y0 + 16, x1 - 14, y1 - 26

    if u_sweep < 0.28:
        m = lerp(0.0, 0.80, ease(u_sweep / 0.28))
    elif u_sweep < 0.46:
        m = 0.80
    else:
        m = lerp(0.80, 3.00, ease((u_sweep - 0.46) / 0.54))

    zd, zs, sk = interp_sweep(MASK_SWEEP, m)
    dz = zd - 104.47

    lx = px0 + (m / 3.0) * (px1 - px0)
    ly_d = py1 - ((zd - 45.0) / 67.0) * (py1 - py0)
    ly_s = py1 - ((zs - 45.0) / 67.0) * (py1 - py0)

    p_top = map_pt(lx, py0, vp)
    p_bot = map_pt(lx, py1, vp)
    p_d   = map_pt(lx, ly_d, vp)
    p_s   = map_pt(lx, ly_s, vp)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    is_lock = abs(m - 0.80) < 0.03
    lcol = GREEN if is_lock else CYAN
    od.line([p_top, p_bot], fill=(*lcol, 215), width=3)

    for pt, col in [(p_d, CYAN), (p_s, AMBER)]:
        od.ellipse((pt[0] - 16, pt[1] - 16, pt[0] + 16, pt[1] + 16), fill=(*col, 65))
        od.ellipse((pt[0] - 9, pt[1] - 9, pt[0] + 9, pt[1] + 9), fill=(*col, 255), outline=(255, 255, 255, 255), width=2)

    cx0, cy0, cx1, cy1 = 1368, 56, 1876, 296
    od.rounded_rectangle((cx0, cy0, cx1, cy1), radius=14,
                         fill=(8, 14, 24, 248), outline=(*lcol, 245), width=2)
    od.rectangle((cx0, cy0, cx1, cy0 + 5), fill=(*lcol, 255))
    hdr = "LOCK: NOMINAL 0.80 mil MASK" if is_lock else "LIVE SOLDER MASK SWEEP (Dk 3.5)"
    od.text((cx0 + 22, cy0 + 28), hdr, font=fnt(FONT_MONO_B, 17), fill=(*lcol, 255), anchor="lm")
    rows = [
        ("Mask Thickness", f"{m:5.2f} mil", TXT),
        ("Diff Z_diff",    f"{zd:6.2f} Ω ({dz:+.2f} Ω)", CYAN),
        ("SE Z0 (10 mil)", f"{zs:6.2f} Ω", AMBER),
        ("Modal Skew",     f"{sk:5.2f} ps/in", GREEN if sk < 8.0 else RED),
    ]
    ry = cy0 + 74
    for k, v, col in rows:
        od.text((cx0 + 22, ry), k, font=fnt(FONT_SANS_R, 19), fill=(*TXT_DIM, 240), anchor="lm")
        od.text((cx1 - 22, ry), v, font=fnt(FONT_MONO_B, 21), fill=(*col, 255), anchor="rm")
        ry += 44

    return Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")


def draw_live_dk2_sweep(base, vp, u_sweep):
    """Draw animated live cursor & zero-skew lock over DK2_PLOT_RECT."""
    x0, y0, x1, y1 = DK2_PLOT_RECT
    px0, py0, px1, py1 = x0 + 40, y0 + 16, x1 - 36, y1 - 26

    if u_sweep < 0.56:
        dk = lerp(2.80, 4.20, ease(u_sweep / 0.56))
    elif u_sweep < 0.74:
        dk = 4.20
    else:
        dk = lerp(4.20, 4.80, ease((u_sweep - 0.74) / 0.26))

    zd, sk, ereff = interp_sweep(DK2_SWEEP, dk)
    is_zero = abs(dk - 4.20) < 0.03

    lx = px0 + ((dk - 2.8) / 2.0) * (px1 - px0)
    ly_z = py1 - ((zd - 88.0) / 20.0) * (py1 - py0)
    ly_s = py1 - ((sk + 1.0) / 3.0) * (py1 - py0)

    p_top = map_pt(lx, py0, vp)
    p_bot = map_pt(lx, py1, vp)
    p_z   = map_pt(lx, ly_z, vp)
    p_s   = map_pt(lx, ly_s, vp)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    lcol = GREEN if is_zero else AMBER
    od.line([p_top, p_bot], fill=(*lcol, 220), width=3)

    for pt, col in [(p_z, CYAN), (p_s, GREEN if is_zero else AMBER)]:
        od.ellipse((pt[0] - 16, pt[1] - 16, pt[0] + 16, pt[1] + 16), fill=(*col, 70))
        od.ellipse((pt[0] - 9, pt[1] - 9, pt[0] + 9, pt[1] + 9), fill=(*col, 255), outline=(255, 255, 255, 255), width=2)

    cx0, cy0, cx1, cy1 = 1368, 56, 1876, 296
    od.rounded_rectangle((cx0, cy0, cx1, cy1), radius=14,
                         fill=(8, 14, 24, 248), outline=(*lcol, 245), width=2)
    od.rectangle((cx0, cy0, cx1, cy0 + 5), fill=(*lcol, 255))
    hdr = "ZERO-SKEW HOMOGENEOUS MATCH!" if is_zero else "LIVE STRIPLINE PREPREG Dk2 SWEEP"
    od.text((cx0 + 22, cy0 + 28), hdr, font=fnt(FONT_MONO_B, 17), fill=(*lcol, 255), anchor="lm")
    rows = [
        ("Prepreg Dk2",     f"{dk:5.2f} (Core Dk1 = 4.20)", GREEN if is_zero else TXT),
        ("Diff Z_diff",     f"{zd:6.2f} Ω", CYAN),
        ("Modal Skew",      f"{sk:+5.2f} ps/in", GREEN if abs(sk) < 0.15 else AMBER),
        ("Effective ε_eff", f"{ereff:5.3f}", VIOLET),
    ]
    ry = cy0 + 74
    for k, v, col in rows:
        od.text((cx0 + 22, ry), k, font=fnt(FONT_SANS_R, 19), fill=(*TXT_DIM, 240), anchor="lm")
        od.text((cx1 - 22, ry), v, font=fnt(FONT_MONO_B, 21), fill=(*col, 255), anchor="rm")
        ry += 44

    return Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")


def compose_frame(f, ui_6k, ui_1080, s1_reader, s4_reader, last_s1):
    t = f / FPS

    # SCENE 1 (0.00 -> 13.00 s)
    if t < S1_HOOK_END:
        im = s1_reader.next_frame()
        last_s1[0] = im
        a = fade_env(t, 0.25, 6.95, 0.45, 0.40)
        im = draw_hud_pill(im, 56, 44, 620, 128,
                           "SMTINSIDER · 2D EM FIELD SOLVER",
                           "Real 2D Finite-Volume Laplace PDE  ·  High 120×68", CYAN, a)
        im = draw_bottom_caption(im, "QUASI-TEM LIVE",
                                 "Coated Diff Microstrip · Trapezoidal 78° Cu + 0.8 mil Conformal Mask",
                                 "Z_diff 95.90 Ω · −8.57 Ω Shift", CYAN, a)
        return im

    if t < S1_HERO_END:
        bg = last_s1[0] if last_s1[0] is not None else ui_1080
        return render_hero_card(t - S1_HOOK_END, S1_HERO_END - S1_HOOK_END, bg)

    if t < S1_END:
        u = ease((t - S1_HERO_END) / (S1_END - S1_HERO_END))
        cw = lerp(1920.0, 1840.0, u)
        im, vp = crop_6k(ui_6k, 960.0, 540.0, cw)
        a = fade_env(t, S1_HERO_END + 0.15, S1_END - 0.15, 0.35, 0.30)
        im = draw_bottom_caption(im, "WORKSPACE",
                                 "Dedicated 2D EM Field Solver — Inputs, Live Plasma Cross-Section, Sweeps & 3D Lab",
                                 "4 Topologies · 8,160 Cells", CYAN, a)
        return im

    # SCENE 2 (13.00 -> 52.00 s): True 6K UI Deep-Dive Walkthrough
    if t < S2_END:
        lt = t - S1_END
        if lt < 10.0:
            u = ease(lt / 10.0)
            cx = 310.0
            cy = lerp(320.0, 690.0, u)
            cw = lerp(960.0, 940.0, u)
            im, vp = crop_6k(ui_6k, cx, cy, cw)
            a = fade_env(lt, 0.2, 9.8, 0.4, 0.4)
            if lt < 5.0:
                im = draw_focus_rect(im, 20, 102, 290, 504, vp, CYAN, a, "78° TRAPEZOIDAL CU · 120×68 MESH")
            else:
                im = draw_focus_rect(im, 20, 512, 290, 1058, vp, GREEN, a, "FR-4 + 0.8 MIL MASK · 477 ITERS")
            im = draw_bottom_caption(im, "SOLVER INPUTS",
                                     "Exact Trapezoidal Etch (7.0→6.40 mil), Dielectric Stack & Conformal LPI Mask",
                                     "Residual < 1e-5 V", CYAN, a)
            return im

        if lt < 20.0:
            u = ease((lt - 10.0) / 10.0)
            cx = lerp(700.0, 710.0, u)
            cy = lerp(240.0, 290.0, u)
            cw = lerp(980.0, 920.0, u)
            im, vp = crop_6k(ui_6k, cx, cy, cw)
            a = fade_env(lt, 10.2, 19.8, 0.4, 0.4)
            im = draw_focus_rect(im, 306, 60, 1108, 156, vp, CYAN, a, "LIVE EVEN/ODD MODAL KPIs")
            im = draw_bottom_caption(im, "MODAL EXTRACTION",
                                     "Dual Air + Dielectric Laplace Solve Extracts Z_diff, ε_eff, k_C, k_L & Modal Skew",
                                     "95.90 Ω · k_C 11.5% / k_L 16.3%", AMBER, a)
            return im

        if lt < 31.0:
            u = ease((lt - 20.0) / 11.0)
            cx = 706.0
            cy = 342.0
            cw = lerp(960.0, 860.0, u)
            im, vp = crop_6k(ui_6k, cx, cy, cw)
            a = fade_env(lt, 20.2, 30.8, 0.4, 0.4)

            scan_u = 0.5 + 0.36 * math.sin((lt - 20.5) * 0.65)
            fx0, fy0, fx1, fy1 = FIELD_CANVAS_RECT
            sx_log = lerp(fx0 + 40, fx1 - 40, scan_u)
            pt0 = map_pt(sx_log, fy0, vp)
            pt1 = map_pt(sx_log, fy1, vp)
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            od = ImageDraw.Draw(ov)
            od.line([pt0, pt1], fill=(83, 209, 204, int(145 * a)), width=2)
            im = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")

            im = draw_focus_rect(im, fx0 - 4, fy0 - 4, fx1 + 4, fy1 + 4, vp, VIOLET, a,
                                 "REAL 48×28 SOLVED |E(x,y)| PLASMA + MARCHING-SQUARES V(x,y)")
            im = draw_bottom_caption(im, "2D FIELD MAP",
                                     "Peak |E| = 0.379 V/mil at Etched Copper Corners · 0V Virtual GND Symmetry Plane",
                                     "Odd Mode +0.5V / −0.5V", VIOLET, a)
            return im

        u = ease((lt - 31.0) / 8.0)
        cx = lerp(706.0, 712.0, u)
        cy = lerp(890.0, 910.0, u)
        cw = lerp(960.0, 920.0, u)
        im, vp = crop_6k(ui_6k, cx, cy, cw)
        a = fade_env(lt, 31.2, 38.8, 0.4, 0.4)
        im = draw_focus_rect(im, 710, 780, 1108, 1068, vp, GREEN, a, "14.5× LOWER FEXT IN STRIPLINE")
        im = draw_bottom_caption(im, "4-TOPOLOGY BENCHMARK",
                                 "Uncoated 12.21 ps/in → Coated 7.47 ps/in → Inhomogeneous Stripline 0.84 ps/in",
                                 "CBCPW Z0 = 52.79 Ω", GREEN, a)
        return im

    # SCENE 3 (52.00 -> 94.50 s): Live Parametric Sweeps + 6-Card PDE Matrix
    if t < S3_END:
        lt = t - S2_END
        if lt < 14.5:
            u_cam = ease(clamp(lt / 2.2))
            cx = lerp(520.0, 510.0, u_cam)
            cy = lerp(642.0, 648.0, u_cam)
            cw = lerp(920.0, 760.0, u_cam)
            im, vp = crop_6k(ui_6k, cx, cy, cw)
            u_sw = clamp((lt - 0.8) / 12.8)
            im = draw_live_mask_sweep(im, vp, u_sw)
            a = fade_env(lt, 0.2, 14.2, 0.4, 0.4)
            im = draw_bottom_caption(im, "LIVE SWEEP 1",
                                     "Conformal Solder Mask (0→3.0 mil, Dk 3.5) Shifts Z_diff by −14.87 Ω & Cuts Skew 9.2×",
                                     "0.8 mil Nominal: 95.90 Ω", CYAN, a)
            return im

        if lt < 29.0:
            st = lt - 14.5
            u_cam = ease(clamp(st / 2.2))
            cx = lerp(902.0, 906.0, u_cam)
            cy = lerp(642.0, 648.0, u_cam)
            cw = lerp(920.0, 760.0, u_cam)
            im, vp = crop_6k(ui_6k, cx, cy, cw)
            u_sw = clamp((st - 0.8) / 12.8)
            im = draw_live_dk2_sweep(im, vp, u_sw)
            a = fade_env(st, 0.2, 14.2, 0.4, 0.4)
            im = draw_bottom_caption(im, "LIVE SWEEP 2",
                                     "Inhomogeneous Stripline Dk2 Sweep (2.8→4.8) Hits Exact 0.00 ps/in Skew at Dk2 = Dk1",
                                     "Dk2 = 4.20 → 94.31 Ω · 0.00 ps/in", GREEN, a)
            return im

        return render_6card_pde_matrix(lt - 29.0, 13.5)

    # SCENE 4 (94.50 -> 138.50 s): Native PBR 3D Quasi-TEM Lab (1,320 frames)
    if t < S4_END:
        im = s4_reader.next_frame()
        s4_f = f - int(round(S3_END * FPS))
        lt = t - S3_END

        if s4_f < 440:
            u = clamp(s4_f / 439.0)
            m_frac = smoothstep(0.36, 0.68, u)
            mask_mil = 0.80 * m_frac
            z_live = lerp(104.47, 95.90, m_frac)
            er_live = lerp(2.565, 3.043, m_frac)
            sk_live = lerp(12.21, 7.47, m_frac)
            a = fade_env(lt, 0.25, 14.40, 0.40, 0.35)
            col = GREEN if m_frac > 0.5 else AMBER
            im = draw_hud_pill(im, 56, 44, 668, 130,
                               f"3D LAB · ACT 1 · SOLDER MASK MORPH ({mask_mil:.2f} mil)",
                               f"Z_diff {z_live:.2f} Ω  ·  ε_eff {er_live:.3f}  ·  Skew {sk_live:.2f} ps/in",
                               col, a)
            state_lbl = "CONFORMAL 0.80 MIL EMERALD MASK APPLIED (−8.57 Ω)" if m_frac > 0.65 else (
                        "APPLYING CONFORMAL LPI MASK (Dk 3.5)..." if m_frac > 0.10 else
                        "BARE UNCOATED MICROSTRIP — HIGH AIR FRINGE FIELD")
            im = draw_bottom_caption(im, "ACT 1 · MASK", state_lbl,
                                     f"k_C {lerp(7.8, 11.5, m_frac):.1f}% / k_L 16.3%", col, a)
            return im

        if s4_f < 880:
            a = fade_env(lt, 14.90, 29.05, 0.40, 0.35)
            im = draw_hud_pill(im, 56, 44, 710, 130,
                               "3D LAB · ACT 2 · INHOMOGENEOUS STRIPLINE",
                               "FR-4 Core (Dk1 4.2) + Prepreg (Dk2 3.5) + Cutaway Top GND",
                               CYAN, a)
            im = draw_bottom_caption(im, "ACT 2 · STRIPLINE",
                                     "Upward E-Flux Terminates on Top Copper GND — Equalizing k_C (8.8%) ≈ k_L (9.3%)",
                                     "Z_diff 99.19 Ω · Skew 0.84 ps/in", GREEN, a)
            return im

        a = fade_env(lt, 29.60, 43.70, 0.40, 0.35)
        im = draw_hud_pill(im, 56, 44, 650, 128,
                           "LEFT · UNCOATED MICROSTRIP",
                           "Z_diff 104.47 Ω  ·  Skew 12.21 ps/in  ·  Air Fringe",
                           RED, a)
        im = draw_hud_pill(im, 1270, 44, 1864, 128,
                           "RIGHT · INHOMOGENEOUS STRIPLINE",
                           "Z_diff 99.19 Ω  ·  Skew 0.84 ps/in  ·  14.5× Less FEXT",
                           GREEN, a)
        im = draw_bottom_caption(im, "ACT 3 · SHOOT-OUT",
                                 "Side-by-Side Solved 2D Laplace Port Maps: Bare Air Fringe vs Enclosed Zero-FEXT Stripline",
                                 "ΔFEXT = 14.5× Advantage", GREEN, a)
        return im

    # SCENE 5 (138.50 -> 152.00 s): Pre-Check OK + End Card
    if t < S5_END_CARD:
        return render_precheck_ok(ui_1080, t - S4_END, S5_END_CARD - S4_END)

    return render_end_card(t - S5_END_CARD, TOTAL_SEC - S5_END_CARD)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true", help="Render 10 key verification stills only")
    args = ap.parse_args()

    print("[compose] loading 6K UI master...", flush=True)
    ui_6k = Image.open(f"{TMP}/ui_6k.png").convert("RGB")
    ui_1080 = ui_6k.resize((W, H), Image.Resampling.LANCZOS)

    if args.preview:
        os.makedirs("/tmp/fs2d_prev/comp", exist_ok=True)
        s1_r = VideoReader(f"{TMP}/s1_3d.mp4")
        s4_r = VideoReader(f"{TMP}/s4_3d.mp4")
        s1_sample = s1_r.next_frame()
        s4_sample = s4_r.next_frame()
        s1_r.close(); s4_r.close()

        class DummyReader:
            def __init__(self, im): self.im = im
            def next_frame(self): return self.im.copy()

        dr1, dr4 = DummyReader(s1_sample), DummyReader(s4_sample)
        last_s1 = [s1_sample]
        marks = [
            ("01_s1_hook",     90),
            ("02_s1_hero",     260),
            ("03_s2_inputs",   510),
            ("04_s2_field",    1140),
            ("05_s3_mask",     1740),
            ("06_s3_dk2",      2280),
            ("07_s3_matrix",   2660),
            ("08_s4_act1",     3040),
            ("09_s5_precheck", 4290),
            ("10_s5_endcard",  4470),
        ]
        for name, f in marks:
            im = compose_frame(f, ui_6k, ui_1080, dr1, dr4, last_s1)
            im.save(f"/tmp/fs2d_prev/comp/{name}.jpg", quality=92)
            print(f"  saved {name}.jpg (f={f}, t={f/FPS:.2f}s)", flush=True)
        return

    s1_r = VideoReader(f"{TMP}/s1_3d.mp4")
    s4_r = VideoReader(f"{TMP}/s4_3d.mp4")
    last_s1 = [None]

    os.makedirs(os.path.dirname(OUT_MP4), exist_ok=True)
    enc = subprocess.Popen(
        [
            FFMPEG, "-y",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-i", f"{TMP}/master_audio.wav",
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "libx264", "-profile:v", "high", "-level", "4.1",
            "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
            "-movflags", "+faststart", "-shortest",
            OUT_MP4,
        ],
        stdin=subprocess.PIPE, stderr=open(f"{TMP}/final_encode.log", "w")
    )

    t0 = time.time()
    try:
        for f in range(TOTAL_FRAMES):
            im = compose_frame(f, ui_6k, ui_1080, s1_r, s4_r, last_s1)
            enc.stdin.write(im.tobytes())
            if (f + 1) % 300 == 0 or f + 1 == TOTAL_FRAMES:
                el = time.time() - t0
                fps_r = (f + 1) / max(1e-3, el)
                print(f"[compose] {f+1}/{TOTAL_FRAMES} ({100*(f+1)/TOTAL_FRAMES:.1f}%) · {fps_r:.1f} f/s · {el:.1f}s", flush=True)
    finally:
        enc.stdin.close()
        ret = enc.wait()
        s1_r.close()
        s4_r.close()
        if ret != 0:
            raise RuntimeError(f"ffmpeg encode failed with code {ret}")
    print(f"[compose] DONE -> {OUT_MP4} ({os.path.getsize(OUT_MP4)/1e6:.2f} MB)")


if __name__ == "__main__":
    main()
