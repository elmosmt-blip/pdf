#!/usr/bin/env python3
"""
Native 1920x1080 @ 30fps ZERO-BLUR Compositor for SMTInsider — IR Drop & Planar Mag (ext-ir-planar-mag).
Duration: 149.00 s (4,470 frames).
Strict zero-blur rules:
  - UI crops strictly DOWNSCALE from TRUE 6K (5760x3240) -> 1920x1080 via LANCZOS.
  - All HUD overlays, live curve cursors, leader lines & typography drawn natively at 1920x1080.
  - 3D clips (scene1_3d.mp4, scene4_3d.mp4) decoded natively at 1920x1080; viewport expansion strictly downscales.
  - Encoded H.264 High CRF 16 -preset slow + 192k AAC stereo.
"""
import argparse
import math
import os
import subprocess
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
FPS = 30
TOTAL_SEC = 149.00
TOTAL_FRAMES = int(round(TOTAL_SEC * FPS))  # 4470
S6K = 3

FFMPEG = "/tmp/c2v-bin/ffmpeg"
TMP = "/tmp/irpm_vid"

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
CYAN    = (83, 209, 204)
AMBER   = (242, 184, 86)
GREEN   = (52, 211, 153)
RED     = (244, 82, 102)
TXT     = (236, 243, 250)
TXT_DIM = (156, 174, 196)

# Exact logical coordinates shared with render_ui_6k.py
IR_PLOT_RECT     = (318, 504, 654, 656)
DOWELL_PLOT_RECT = (318, 766, 1064, 988)
VP_RECT          = (1118, 134, 1900, 728)

# Exact engine sweeps (verbatim from calcExtIrPlanarMag)
IR_SWEEP_1OZ = [
    (0.160, 24.61), (0.193, 25.10), (0.226, 25.69), (0.259, 26.39), (0.292, 27.22),
    (0.324, 28.20), (0.357, 29.37), (0.390, 30.77), (0.423, 32.45), (0.456, 34.49),
    (0.489, 37.00), (0.522, 40.13), (0.555, 44.10), (0.588, 49.27), (0.620, 56.18),
    (0.653, 65.83), (0.686, 80.06), (0.719, 102.95), (0.752, 145.93),
]
IR_SWEEP_2OZ = [
    (0.160, 11.79), (0.193, 12.03), (0.226, 12.33), (0.259, 12.68), (0.292, 13.09),
    (0.324, 13.58), (0.357, 14.17), (0.390, 14.87), (0.423, 15.71), (0.456, 16.73),
    (0.489, 17.98), (0.522, 19.55), (0.555, 21.53), (0.588, 24.12), (0.620, 27.57),
    (0.653, 32.40), (0.686, 39.51), (0.719, 50.96), (0.752, 72.45),
]
DOWELL_SWEEP = [
    (50,   1.00, 1.00, 1.00), (61,   1.01, 1.00, 1.00), (74,   1.01, 1.00, 1.00),
    (90,   1.01, 1.00, 1.00), (109,  1.02, 1.00, 1.00), (132,  1.03, 1.01, 1.00),
    (160,  1.04, 1.01, 1.00), (195,  1.06, 1.02, 1.00), (236,  1.09, 1.02, 1.00),
    (287,  1.14, 1.03, 1.01), (348,  1.20, 1.05, 1.01), (423,  1.30, 1.07, 1.02),
    (514,  1.44, 1.10, 1.02), (624,  1.64, 1.15, 1.03), (758,  1.94, 1.23, 1.05),
    (920,  2.37, 1.33, 1.07), (1117, 2.99, 1.48, 1.10), (1356, 3.87, 1.69, 1.15),
    (1647, 5.10, 1.99, 1.21), (2000, 6.79, 2.39, 1.30),
]

# Scene boundaries (seconds) — matched to mix_audio.py!
S1_HOOK_END = 7.20
S1_END      = 13.00
S2_END      = 49.80
S3_END      = 90.60
S4_END      = 134.60
S5_END_CARD = 144.20


def clamp(v, lo=0.0, hi=1.0): return max(lo, min(hi, v))
def lerp(a, b, t): return a + (b - a) * t
def ease(t):
    t = clamp(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)
def fade_env(t, t0, t1, fin=0.35, fout=0.35):
    if t < t0 or t > t1: return 0.0
    a = clamp((t - t0) / max(1e-4, fin))
    b = clamp((t1 - t) / max(1e-4, fout))
    return min(a, b)


def calc_dowell_exact(f_khz):
    """Exact Dowell (1966) closed-form F_R matching calcExtIrPlanarMag (2 oz Cu @ 55°C, 4L/4L)."""
    rho_cu = 1.7241e-8 * (1.0 + 0.00393 * (55.0 - 20.0))
    mu0 = 4.0 * math.pi * 1e-7
    h_cu = 2.0 * 1.37 * 0.0254e-3
    delta_m = math.sqrt(rho_cu / (math.pi * max(1.0, f_khz * 1e3) * mu0))
    d = h_cu / delta_m
    if d < 1e-3:
        return (1.0, 1.0, 1.0)
    skin = (math.sinh(2.0 * d) + math.sin(2.0 * d)) / max(1e-12, math.cosh(2.0 * d) - math.cos(2.0 * d))
    prox = (math.sinh(d) - math.sin(d)) / max(1e-12, math.cosh(d) + math.cos(d))
    def fr(m):
        return d * (skin + (2.0 * (m * m - 1.0) / 3.0) * prox)
    return (fr(4), fr(2), fr(1))


def interp_curve(pts, x):
    if x <= pts[0][0]: return pts[0][1:]
    if x >= pts[-1][0]: return pts[-1][1:]
    for i in range(len(pts) - 1):
        x0, x1 = pts[i][0], pts[i + 1][0]
        if x0 <= x <= x1:
            u = (x - x0) / max(1e-9, (x1 - x0))
            return tuple(lerp(pts[i][k], pts[i + 1][k], u) for k in range(1, len(pts[0])))
    return pts[-1][1:]


class VideoFrameReader:
    """Sequential or random-access 1920x1080 RGB reader via ffmpeg."""
    def __init__(self, mp4_path, n_frames):
        self.path = mp4_path
        self.n_frames = n_frames
        self.proc = None
        self.cur_idx = -1
        self.last_img = None

    def start_stream(self):
        self.proc = subprocess.Popen(
            [FFMPEG, "-loglevel", "error", "-i", self.path,
             "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
            stdout=subprocess.PIPE
        )
        self.cur_idx = -1

    def get_frame(self, idx, streaming=False):
        idx = max(0, min(self.n_frames - 1, idx))
        if streaming:
            if self.proc is None:
                self.start_stream()
            while self.cur_idx < idx:
                raw = self.proc.stdout.read(W * H * 3)
                if len(raw) < W * H * 3:
                    break
                self.last_img = Image.frombytes("RGB", (W, H), raw)
                self.cur_idx += 1
            return self.last_img.copy() if self.last_img else Image.new("RGB", (W, H), BG_DARK)
        # Random-access single frame for preview mode
        ts = idx / float(FPS)
        out = subprocess.check_output(
            [FFMPEG, "-loglevel", "error", "-ss", f"{ts:.4f}", "-i", self.path,
             "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        )
        return Image.frombytes("RGB", (W, H), out)

    def close(self):
        if self.proc is not None:
            try:
                self.proc.stdout.close()
                self.proc.wait(timeout=5)
            except Exception:
                pass
            self.proc = None


def crop_6k_ui(ui_6k, cx, cy, crop_w):
    """Strictly downscales a logical (cx, cy, crop_w) window from 5760x3240 -> 1920x1080."""
    crop_h = crop_w * (H / W)
    x0 = clamp(cx - crop_w * 0.5, 0.0, 1920.0 - crop_w)
    y0 = clamp(cy - crop_h * 0.5, 0.0, 1080.0 - crop_h)
    box = (int(round(x0 * S6K)), int(round(y0 * S6K)),
           int(round((x0 + crop_w) * S6K)), int(round((y0 + crop_h) * S6K)))
    im = ui_6k.crop(box).resize((W, H), Image.Resampling.LANCZOS)
    return im, (x0, y0, crop_w, crop_h)


def ui_to_screen(ux, uy, cam):
    x0, y0, cw, ch = cam
    return ((ux - x0) / cw * W, (uy - y0) / ch * H)


def draw_panel_rgba(base_rgb, draw_fn):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    draw_fn(od)
    return Image.alpha_composite(base_rgb.convert("RGBA"), ov).convert("RGB")


def draw_glow_box(od, x0, y0, x1, y1, col, alpha=1.0, radius=10):
    if alpha <= 0.01: return
    r, g, b = col
    for w, a in [(9, int(55 * alpha)), (5, int(115 * alpha)), (2, int(245 * alpha))]:
        od.rounded_rectangle((x0, y0, x1, y1), radius=radius, outline=(r, g, b, a), width=w)


def draw_caption_pill(od, title, sub, col, alpha=1.0, y_pos=968, x_center=960, max_w=1180):
    if alpha <= 0.01: return
    f1 = fnt(FONT_SANS_B, 27)
    f2 = fnt(FONT_MONO_R, 18)
    tw1 = od.textlength(title, font=f1)
    tw2 = od.textlength(sub, font=f2)
    pw = min(max_w, max(tw1, tw2) + 74)
    ph = 86
    x0 = x_center - pw * 0.5
    y0 = y_pos
    r, g, b = col
    od.rounded_rectangle((x0, y0, x0 + pw, y0 + ph), radius=12,
                         fill=(9, 15, 24, int(236 * alpha)),
                         outline=(r, g, b, int(240 * alpha)), width=2)
    od.rounded_rectangle((x0 + 14, y0 + 15, x0 + 21, y0 + ph - 15), radius=3,
                         fill=(r, g, b, int(250 * alpha)))
    od.text((x0 + 36, y0 + 26), title, font=f1, fill=(242, 247, 252, int(255 * alpha)), anchor="lm")
    od.text((x0 + 36, y0 + 60), sub,   font=f2, fill=(r, g, b, int(238 * alpha)), anchor="lm")


def draw_callout_leader(od, box, target, title, sub, col, alpha=1.0):
    if alpha <= 0.01: return
    x0, y0, x1, y1 = box
    tx, ty = target
    r, g, b = col
    ax = clamp(tx, x0 + 32, x1 - 32)
    ay = y1 if ty > y1 else y0
    od.line((ax, ay, tx, ty), fill=(r, g, b, int(235 * alpha)), width=3)
    od.ellipse((tx - 9, ty - 9, tx + 9, ty + 9), fill=(r, g, b, int(255 * alpha)),
               outline=(255, 255, 255, int(240 * alpha)), width=2)
    od.rounded_rectangle(box, radius=10, fill=(10, 16, 26, int(236 * alpha)),
                         outline=(r, g, b, int(245 * alpha)), width=2)
    od.text((x0 + 18, y0 + 26), title, font=fnt(FONT_MONO_B, 21), fill=(r, g, b, int(255 * alpha)), anchor="lm")
    od.text((x0 + 18, y0 + 58), sub,   font=fnt(FONT_MONO_R, 16), fill=(230, 238, 248, int(245 * alpha)), anchor="lm")


def draw_hud_card(od, x0, y0, w, h, hdr, big, lines, col, alpha=1.0, bg_tint=(8, 14, 24)):
    if alpha <= 0.01: return
    r, g, b = col
    od.rounded_rectangle((x0, y0, x0 + w, y0 + h), radius=12,
                         fill=(bg_tint[0], bg_tint[1], bg_tint[2], int(248 * alpha)),
                         outline=(r, g, b, int(245 * alpha)), width=2)
    od.text((x0 + 20, y0 + 24), hdr, font=fnt(FONT_MONO_B, 16), fill=(r, g, b, int(240 * alpha)), anchor="lm")
    od.text((x0 + 20, y0 + 58), big, font=fnt(FONT_SANS_B, 26), fill=(244, 248, 254, int(255 * alpha)), anchor="lm")
    ly = y0 + 96
    for ltxt, lcol in lines:
        lr, lg, lb = lcol
        od.text((x0 + 20, ly), ltxt, font=fnt(FONT_MONO_B, 17), fill=(lr, lg, lb, int(245 * alpha)), anchor="lm")
        ly += 30


# =============================================================================
# Scene Renderers
# =============================================================================
def render_frame_at(f_idx, ui_6k, s1_vid, s4_vid, streaming=False):
    t = f_idx / float(FPS)

    # -------------------------------------------------------------------------
    # SCENE 1 (0.00 .. 13.00s): 3D Swiss-Cheese Hook + Hero Title + Tab Nav
    # -------------------------------------------------------------------------
    if t < S1_HOOK_END:
        im = s1_vid.get_frame(f_idx, streaming=streaming)
        def ov(od):
            a1 = fade_env(t, 1.0, 6.65, 0.35, 0.35)
            a2 = fade_env(t, 2.2, 6.65, 0.35, 0.35)
            ab = fade_env(t, 0.3, 6.95, 0.35, 0.30)
            draw_callout_leader(
                od, (58, 56, 616, 140), (576, 606),
                "0.52 mm ANTI-PADS · 2.88× R_sq",
                "DC IR DROP 39.9 mV (FAIL!) · WEB 0.28 mm", RED, a1
            )
            draw_callout_leader(
                od, (1244, 56, 1862, 140), (1532, 578),
                "2.2× VIA CROWDING · 5.50 A VIAS",
                "SoC LOAD EDGE DROPS PAST 30 mV (3%) MASK", AMBER, a2
            )
            draw_caption_pill(
                od, "SMTInsider · IR Drop & Planar Magnetics",
                "Swiss-Cheese BGA PDN  ·  Dowell (1966) Interleaving  ·  1.5 MHz GaN E-Core",
                CYAN, ab, y_pos=964, x_center=512, max_w=920
            )
        return draw_panel_rgba(im, ov)

    if t < S1_END:
        # 7.20..10.20 Hero Title Card | 10.20..13.00 Navigation Highlight
        im, cam = crop_6k_ui(ui_6k, 960.0, 540.0, 1920.0)
        if t < 10.20:
            a = fade_env(t, 7.20, 10.20, 0.32, 0.35)
            def ov(od):
                od.rectangle((0, 0, W, H), fill=(6, 10, 18, int(135 * a)))
                bx0, by0, bx1, by1 = 190, 326, 1730, 720
                od.rounded_rectangle((bx0, by0, bx1, by1), radius=18,
                                     fill=(10, 16, 26, int(244 * a)),
                                     outline=(83, 209, 204, int(245 * a)), width=3)
                od.rounded_rectangle((bx0 + 42, by0 + 46, bx0 + 54, by1 - 46), radius=5,
                                     fill=(242, 184, 86, int(250 * a)))
                od.text((bx0 + 88, by0 + 78), "SMTINSIDER POWER & MAGNETICS SUITE",
                        font=fnt(FONT_MONO_B, 24), fill=(83, 209, 204, int(245 * a)), anchor="lm")
                od.text((bx0 + 88, by0 + 166), "IR DROP & PLANAR MAG",
                        font=fnt(FONT_SANS_B, 72), fill=(246, 250, 255, int(255 * a)), anchor="lm")
                od.text((bx0 + 88, by0 + 244), "Swiss-Cheese BGA PDN  ·  Dowell (1966) Interleaving  ·  1.5 MHz GaN",
                        font=fnt(FONT_SANS_R, 30), fill=(242, 184, 86, int(250 * a)), anchor="lm")
                od.text((bx0 + 88, by0 + 314), "Anti-Pad Perforation Sweep  ·  Via Crowding  ·  Cutaway Ferrite E-Core 3D Lab",
                        font=fnt(FONT_MONO_R, 23), fill=(186, 206, 226, int(240 * a)), anchor="lm")
            return draw_panel_rgba(im, ov)
        else:
            a = fade_env(t, 10.20, 13.00, 0.25, 0.28)
            def ov(od):
                # Highlight Power & Thermal + IR Drop & Planar Mag tabs
                draw_glow_box(od, 304, 28, 454, 55, CYAN, a, radius=7)
                draw_glow_box(od, 1166, 58, 1910, 85, AMBER, a, radius=7)
                draw_caption_pill(
                    od, "Power & Thermal  →  IR Drop & Planar Mag",
                    "Perforated BGA Power Planes  ·  Dowell (1966) AC Resistance  ·  3D Lab",
                    CYAN, a, y_pos=948, x_center=960, max_w=1080
                )
            return draw_panel_rgba(im, ov)

    # -------------------------------------------------------------------------
    # SCENE 2 (13.00 .. 49.80s): Swiss-Cheese PDN Walkthrough (6K Downscale!)
    # -------------------------------------------------------------------------
    if t < S2_END:
        if t < 22.00:
            u = ease((t - 13.00) / 1.15)
            cx = lerp(960.0, 678.0, u)
            cy = lerp(540.0, 345.0, u)
            cw = lerp(1920.0, 1040.0, u)
            im, cam = crop_6k_ui(ui_6k, cx, cy, cw)
            a = fade_env(t, 13.8, 21.8, 0.35, 0.35)
            def ov(od):
                p0 = ui_to_screen(264, 96, cam)
                p1 = ui_to_screen(1092, 266, cam)
                draw_glow_box(od, p0[0], p0[1], p1[0], p1[1], CYAN, a, radius=10)
                draw_caption_pill(
                    od, "1.0 V · 40 A SoC Rail (30 mV Budget) — 35 × 20 mm Plane",
                    "Solid 2×1 oz Plane = 23.1 mV  ·  45% BGA Field on 0.80 mm Pitch",
                    CYAN, a, y_pos=964, x_center=960, max_w=1140
                )
            return draw_panel_rgba(im, ov)

        elif t < 36.00:
            u = ease((t - 22.00) / 1.0)
            cy = lerp(345.0, 412.0, u)
            im, cam = crop_6k_ui(ui_6k, 678.0, cy, 1040.0)
            a = fade_env(t, 22.4, 35.7, 0.35, 0.35)
            def ov(od):
                p0 = ui_to_screen(274, 266, cam)
                p1 = ui_to_screen(1084, 358, cam)
                draw_glow_box(od, p0[0], p0[1], p1[0], p1[1], GREEN, a, radius=10)
                draw_caption_pill(
                    od, "0.52 mm Voids: 39.9 mV FAIL (2.88× R, 5.5 A) -> Fixed 2oz: 16.2 mV!",
                    "Upgraded 2×2 oz + Ø 0.44 mm Voids + 44 Vias -> 2.15× Penalty · 2.00 A Vias",
                    GREEN, a, y_pos=964, x_center=960, max_w=1220
                )
            return draw_panel_rgba(im, ov)

        else:
            u = ease((t - 36.00) / 1.0)
            cy = lerp(412.0, 492.0, u)
            im, cam = crop_6k_ui(ui_6k, 678.0, cy, 1040.0)
            a_rule = fade_env(t, 36.3, 42.5, 0.35, 0.35)
            a_bars = fade_env(t, 42.0, 49.5, 0.35, 0.35)
            def ov(od):
                if a_rule > 0.01:
                    p0 = ui_to_screen(274, 356, cam)
                    p1 = ui_to_screen(1084, 420, cam)
                    draw_glow_box(od, p0[0], p0[1], p1[0], p1[1], AMBER, a_rule, radius=10)
                    draw_caption_pill(
                        od, "Swiss-Cheese Rule: Ø 0.72 mm Voids -> 103.8 mV CRITICAL FAIL!",
                        "Ligament Web Shrinks to 0.08 mm (10.1× Penalty · 287 A/mm² Hotspot!)",
                        RED, a_rule, y_pos=964, x_center=960, max_w=1180
                    )
                if a_bars > 0.01:
                    p0 = ui_to_screen(680, 466, cam)
                    p1 = ui_to_screen(1080, 690, cam)
                    draw_glow_box(od, p0[0], p0[1], p1[0], p1[1], GREEN, a_bars, radius=10)
                    draw_caption_pill(
                        od, "2×2 oz + 44 Vias Cuts Drop 60%: 39.9 -> 16.2 mV PASS (2.0 A Vias)",
                        "Heavy 3×2 oz Option Drops All the Way to 11.3 mV (1.13%) · +18.7 mV Margin",
                        GREEN, a_bars, y_pos=964, x_center=960, max_w=1220
                    )
            return draw_panel_rgba(im, ov)

    # -------------------------------------------------------------------------
    # SCENE 3 (49.80 .. 90.60s): Dual Live Curves + 6-Card Matrix
    # -------------------------------------------------------------------------
    if t < S3_END:
        # Part A (49.80..64.00s): LIVE Anti-Pad Void Diameter Sweep (0.16 -> 0.752 mm)
        if t < 64.00:
            u_cam = ease((t - 49.80) / 0.90)
            cy = lerp(492.0, 568.0, u_cam)
            cw = lerp(1040.0, 960.0, u_cam)
            cx = lerp(678.0, 560.0, u_cam)
            im, cam = crop_6k_ui(ui_6k, cx, cy, cw)

            # Piecewise sweep: 0.16 -> 0.38 (breach) -> hold -> 0.52 (default) -> 0.752 (explode!)
            ts = t - 50.60
            if ts < 0.0:     ap = 0.160
            elif ts < 3.4:   ap = lerp(0.160, 0.380, ease(ts / 3.4))
            elif ts < 4.9:   ap = 0.380
            elif ts < 7.6:   ap = lerp(0.380, 0.522, ease((ts - 4.9) / 2.7))
            elif ts < 9.3:   ap = 0.522
            elif ts < 12.2:  ap = lerp(0.522, 0.752, ease((ts - 9.3) / 2.9))
            else:            ap = 0.752

            mv1 = interp_curve(IR_SWEEP_1OZ, ap)[0]
            mv2 = interp_curve(IR_SWEEP_2OZ, ap)[0]

            px0, py0, px1, py1 = IR_PLOT_RECT
            ux = (ap - 0.160) / (0.752 - 0.160)
            lx = px0 + ux * (px1 - px0)
            ly1 = py0 + (1.0 - mv1 / 160.0) * (py1 - py0)
            ly2 = py0 + (1.0 - mv2 / 160.0) * (py1 - py0)
            sx, sy_top = ui_to_screen(lx, py0, cam)
            _,  sy_bot = ui_to_screen(lx, py1, cam)
            _,  sy1    = ui_to_screen(lx, ly1, cam)
            _,  sy2    = ui_to_screen(lx, ly2, cam)
            a = fade_env(t, 50.1, 63.8, 0.30, 0.30)

            def ov(od):
                p0 = ui_to_screen(276, 466, cam)
                p1 = ui_to_screen(672, 690, cam)
                draw_glow_box(od, p0[0], p0[1], p1[0], p1[1], AMBER, a, radius=10)
                # Top title pill
                draw_caption_pill(
                    od, "Live Anti-Pad Sweep (0.16 → 0.75 mm): 1 oz Breaches 30 mV @ 0.38 mm!",
                    "2×1 oz Explodes to 145.9 mV  ·  2×2 oz + 44 Vias Stays Safe Past 0.60 mm",
                    AMBER, a, y_pos=24, x_center=960, max_w=1220
                )
                # Live vertical cursor & tracking dots
                od.line((sx, sy_top, sx, sy_bot), fill=(83, 209, 204, int(235 * a)), width=3)
                for sy_d, col_d in [(sy1, RED), (sy2, GREEN)]:
                    od.ellipse((sx - 10, sy_d - 10, sx + 10, sy_d + 10),
                               fill=(col_d[0], col_d[1], col_d[2], int(255 * a)),
                               outline=(255, 255, 255, int(245 * a)), width=3)
                # Dynamic telemetry box neatly placed over right half (zero curve / header overlap!)
                bx = 1236
                by = 342
                is_fail = mv1 > 30.0
                bcol = RED if mv1 > 55.0 else (AMBER if is_fail else GREEN)
                web_mm = max(0.05, 0.80 - ap)
                draw_hud_card(
                    od, bx, by, 594, 224,
                    f"LIVE ANTI-PAD Ø = {ap:.2f} mm  (Web {web_mm:.2f} mm)",
                    f"1oz: {mv1:.1f} mV  |  2oz: {mv2:.1f} mV",
                    [
                        (f"2×1 oz (16v): {mv1:5.1f} mV  {'FAIL (>30mV!)' if mv1>30 else 'PASS'}", RED if mv1>30 else GREEN),
                        (f"2×2 oz (44v): {mv2:5.1f} mV  {'FAIL (>30mV!)' if mv2>30 else 'PASS ✓'}", RED if mv2>30 else GREEN),
                        (f"2 oz Margin Gain:  -{mv1 - mv2:.1f} mV  ({mv1/max(0.1,mv2):.2f}× Lower!)", CYAN),
                    ],
                    bcol, a
                )
            return draw_panel_rgba(im, ov)

        # Part B (64.00..83.60s): LIVE Exact Dowell (1966) Sweep (50 kHz -> 2.0 MHz)
        elif t < 83.60:
            u_cam = ease((t - 64.00) / 1.0)
            cx = lerp(560.0, 678.0, u_cam)
            cy = lerp(568.0, 848.0, u_cam)
            cw = lerp(960.0, 960.0, u_cam)
            im, cam = crop_6k_ui(ui_6k, cx, cy, cw)

            # Log-frequency sweep pausing dramatically at 1.5 MHz GaN!
            ts = t - 65.00
            L50, L500, L1500, L2000 = math.log10(50), math.log10(500), math.log10(1500), math.log10(2000)
            if ts < 0.0:    lf = L50
            elif ts < 4.5:  lf = lerp(L50, L500, ease(ts / 4.5))
            elif ts < 6.0:  lf = L500
            elif ts < 10.5: lf = lerp(L500, L1500, ease((ts - 6.0) / 4.5))
            elif ts < 14.8: lf = L1500   # Dramatic hold right on 1.5 MHz GaN!
            elif ts < 17.4: lf = lerp(L1500, L2000, ease((ts - 14.8) / 2.6))
            else:           lf = L2000
            f_khz = 10.0 ** lf
            fr_sep, fr_half, fr_full = calc_dowell_exact(f_khz)
            # Exact loss @ 8A RMS, R_dc = 43.10 mOhm -> I^2 * R_dc = 2.7584 W
            w_sep  = 2.7584 * fr_sep
            w_full = 2.7584 * fr_full

            dx0, dy0, dx1, dy1 = DOWELL_PLOT_RECT
            ux = (lf - L50) / (L2000 - L50)
            lx = dx0 + ux * (dx1 - dx0)
            def fr_to_sy(fv):
                ly = dy0 + (1.0 - (fv - 0.8) / (7.4 - 0.8)) * (dy1 - dy0)
                return ui_to_screen(lx, ly, cam)[1]
            sx, sy_top = ui_to_screen(lx, dy0, cam)
            _,  sy_bot = ui_to_screen(lx, dy1, cam)
            sy_s = fr_to_sy(fr_sep)
            sy_h = fr_to_sy(fr_half)
            sy_f = fr_to_sy(fr_full)
            a = fade_env(t, 64.4, 83.4, 0.30, 0.30)

            def ov(od):
                p0 = ui_to_screen(264, 708, cam)
                p1 = ui_to_screen(1092, 1026, cam)
                draw_glow_box(od, p0[0], p0[1], p1[0], p1[1], AMBER, a, radius=10)
                draw_caption_pill(
                    od, "Exact Dowell (1966) Sweep (50 kHz → 2 MHz): Interleaving Slashes F_R!",
                    "1.5 MHz GaN: Sep 4.46× (12.3 W) -> Full PSPS 1.18× (3.24 W) · L_lk 224 -> 20.4 nH!",
                    AMBER, a, y_pos=24, x_center=960, max_w=1340
                )
                od.line((sx, sy_top, sx, sy_bot), fill=(83, 209, 204, int(235 * a)), width=3)
                for sy_d, col_d in [(sy_s, RED), (sy_h, AMBER), (sy_f, GREEN)]:
                    od.ellipse((sx - 10, sy_d - 10, sx + 10, sy_d + 10),
                               fill=(col_d[0], col_d[1], col_d[2], int(255 * a)),
                               outline=(255, 255, 255, int(245 * a)), width=3)
                # Flip readout box cleanly left of cursor once past 550 kHz (clears 1.5 MHz GaN label!)
                rw, rh = 706, 178
                rx = (sx - rw - 56) if f_khz > 550 else (sx + 30)
                rx = clamp(rx, 250, W - rw - 80)
                ry = 516
                f_str = f"{f_khz/1000:.2f} MHz" if f_khz >= 995 else f"{f_khz:.0f} kHz"
                bcol = RED if fr_sep >= 4.0 else (AMBER if fr_sep >= 2.0 else CYAN)
                draw_hud_card(
                    od, rx, ry, rw, rh,
                    f"SWITCHING FREQ = {f_str}  (2 oz Cu · 4L P / 4L S · 8 A RMS)",
                    f"Sep {fr_sep:.2f}× ({w_sep:.2f}W)  |  Full {fr_full:.2f}× ({w_full:.2f}W)",
                    [
                        (f"Half PPSS-PPSS (m=2): F_R = {fr_half:.2f}×  ·  L_lk = 61.2 nH", AMBER),
                        ("Full PSPS-PSPS (m=1): 11× Lower L_lk (224 -> 20.4 nH) · PASS ✓", GREEN),
                    ],
                    bcol, a
                )
            return draw_panel_rgba(im, ov)

        # Part C (83.60..90.60s): 6-Card Verified PDN & Planar Matrix
        else:
            u = ease((t - 83.60) / 1.1)
            cx = lerp(678.0, 900.0, u)
            cy = lerp(848.0, 620.0, u)
            cw = lerp(960.0, 1520.0, u)
            im, cam = crop_6k_ui(ui_6k, cx, cy, cw)
            a = fade_env(t, 84.0, 90.4, 0.35, 0.35)

            def ov(od):
                bx0, by0, bx1, by1 = 80, 668, 1840, 1020
                od.rounded_rectangle((bx0, by0, bx1, by1), radius=16,
                                     fill=(9, 15, 24, int(244 * a)),
                                     outline=(83, 209, 204, int(235 * a)), width=3)
                od.text((bx0 + 30, by0 + 30),
                        "TWO VERIFIED POWER ENGINES  ·  PERFORATED PDN & DOWELL (1966) MAGNETICS",
                        font=fnt(FONT_MONO_B, 20), fill=(83, 209, 204, int(245 * a)), anchor="lm")
                cards = [
                    ("Default 2×1oz (0.52mm)",  "39.9 mV FAIL · 2.88× · 5.5A", RED),
                    ("Severe 0.72mm Anti-Pads", "103.8 mV CRIT · 10.1× R_sq!", RED),
                    ("Upgraded 2×2oz + 44 Vias","16.2 mV PASS · 2.00 A Vias ✓", GREEN),
                    ("1.5 MHz Sep PPPP-SSSS",   "F_R 4.46× · 12.29 W · 224 nH", RED),
                    ("1.5 MHz Full PSPS-PSPS",  "F_R 1.18× · 3.24 W · 20.4 nH ✓", GREEN),
                    ("Interleaving Tradeoff",   "L_lk 11× ↓ · Watch C_ps 767 pF", AMBER),
                ]
                cw_c, ch_c = 550, 114
                for idx, (ct, cs, col) in enumerate(cards):
                    cc = idx % 3
                    cr = idx // 3
                    x0 = bx0 + 30 + cc * 576
                    y0 = by0 + 62 + cr * 134
                    r, g, b = col
                    od.rounded_rectangle((x0, y0, x0 + cw_c, y0 + ch_c), radius=10,
                                         fill=(14, 22, 34, int(245 * a)),
                                         outline=(r, g, b, int(235 * a)), width=2)
                    od.text((x0 + 22, y0 + 36), ct, font=fnt(FONT_SANS_B, 24),
                            fill=(r, g, b, int(255 * a)), anchor="lm")
                    od.text((x0 + 22, y0 + 78), cs, font=fnt(FONT_MONO_B, 20),
                            fill=(236, 243, 250, int(248 * a)), anchor="lm")
            return draw_panel_rgba(im, ov)

    # -------------------------------------------------------------------------
    # SCENE 4 (90.60 .. 134.60s, 1320 f): 3-Act Full-Screen 3D Power & E-Core Lab
    # -------------------------------------------------------------------------
    if t < S4_END:
        s4_f = int(round((t - S3_END) * FPS))
        s4_f = max(0, min(1319, s4_f))
        im3d = s4_vid.get_frame(s4_f, streaming=streaming)

        # Smooth zero-blur viewport-to-fullscreen expansion (first 0.65s strictly downscales 1080p!)
        if t < S3_END + 0.65:
            u = ease((t - S3_END) / 0.65)
            base_ui, _ = crop_6k_ui(ui_6k, 960.0, 540.0, 1920.0)
            vx0, vy0, vx1, vy1 = VP_RECT
            x0 = int(round(lerp(vx0, 0, u)))
            y0 = int(round(lerp(vy0, 0, u)))
            x1 = int(round(lerp(vx1, W, u)))
            y1 = int(round(lerp(vy1, H, u)))
            nw, nh = max(2, x1 - x0), max(2, y1 - y0)
            scaled = im3d.resize((nw, nh), Image.Resampling.LANCZOS)
            base_ui.paste(scaled, (x0, y0))
            def ov_tr(od):
                od.rectangle((x0, y0, x1, y1), outline=(83, 209, 204, 240), width=3)
            return draw_panel_rgba(base_ui, ov_tr)

        # ACT 1 (s4_f = 0..439): Swiss-Cheese 0.72mm FAIL -> Upgraded 2x2oz PASS
        if s4_f < 440:
            t_act = s4_f / float(FPS)
            a_top = fade_env(t_act, 0.75, 14.35, 0.35, 0.35)
            def ov(od):
                # Top-left lab badge
                od.rounded_rectangle((46, 32, 1080, 122), radius=12,
                                     fill=(10, 16, 26, int(234 * a_top)),
                                     outline=(83, 209, 204, int(235 * a_top)), width=2)
                od.rounded_rectangle((62, 46, 70, 108), radius=3, fill=(83, 209, 204, int(245 * a_top)))
                od.text((86, 62), "3D Swiss-Cheese PDN & Planar Magnetics Lab",
                        font=fnt(FONT_SANS_B, 28), fill=(244, 248, 255, int(255 * a_top)), anchor="lm")
                od.text((86, 98), "Act 1: Swiss-Cheese PDN Fix   ·   Act 2: E-Core Interleaving   ·   Act 3: 1.5 MHz GaN",
                        font=fnt(FONT_MONO_R, 17), fill=(83, 209, 204, int(235 * a_top)), anchor="lm")

                # Dynamic Top-Right Telemetry Card synced to exact 3D upgrade morph (f=195..295)!
                if s4_f < 200:
                    draw_hud_card(
                        od, 1252, 32, 622, 210,
                        "SEVERE 0.72 mm ANTI-PADS · 2×1 oz",
                        "CRITICAL FAIL · 103.8 mV!",
                        [
                            ("Ligament Web:  0.08 mm  (10.1× R_sq!)", RED),
                            ("Peak Entry Via: 5.50 A  (2.2× Crowd)", AMBER),
                            ("Web Hotspot J:  287 A/mm² · 4.15 W!", RED),
                        ],
                        RED, a_top, bg_tint=(28, 10, 14)
                    )
                    draw_caption_pill(
                        od, "Act 1 · 0.72 mm Voids Leave 0.08 mm Webs -> 103.8 mV FAIL!",
                        "10.1× Swiss-Cheese Resistance Penalty & 5.50 A Crowded Red Entry Vias",
                        RED, a_top, y_pos=964, x_center=620, max_w=1140
                    )
                elif s4_f < 290:
                    draw_hud_card(
                        od, 1252, 32, 622, 210,
                        "LIVE PDN UPGRADE · 2×2 oz + 44 VIAS",
                        "TIGHTENING VOIDS & CU...",
                        [
                            ("Anti-Pad Ø:  0.72 -> 0.44 mm (4.5× Web)", AMBER),
                            ("Copper Stack: 2×1 oz -> 2×2 oz Planes", CYAN),
                            ("Via Array:   16 -> 44 Balanced Vias", GREEN),
                        ],
                        AMBER, a_top, bg_tint=(28, 22, 10)
                    )
                    draw_caption_pill(
                        od, "Act 1 · Upgrading to 2×2 oz Copper, Ø 0.44 mm Voids & 44 Vias!",
                        "Widening Ligaments 0.08 -> 0.36 mm & Balancing Entry Via Current Sharing",
                        AMBER, a_top, y_pos=964, x_center=620, max_w=1160
                    )
                else:
                    draw_hud_card(
                        od, 1252, 32, 622, 210,
                        "UPGRADED PDN · 2×2 oz + 44 VIAS",
                        "QUALIFIED PASS · 16.2 mV!",
                        [
                            ("DC IR Drop:   16.2 mV  (1.62% ≤ 3.0%)", GREEN),
                            ("Peak Via I:   2.00 A   (Balanced ✓)", CYAN),
                            ("✓ Web J = 31.9 A/mm² · Only 0.65 W!", GREEN),
                        ],
                        GREEN, a_top, bg_tint=(10, 26, 20)
                    )
                    draw_caption_pill(
                        od, "Act 1 · Upgraded PDN Cools to 16.2 mV PASS (+13.8 mV Headroom!)",
                        "60% Lower Drop vs Default 39.9 mV · Entry Vias Drop 5.50 -> 2.00 A!",
                        GREEN, a_top, y_pos=964, x_center=620, max_w=1160
                    )
            return draw_panel_rgba(im3d, ov)

        # ACT 2 (s4_f = 440..879): Cutaway Planar Ferrite E-Core PPPP-SSSS -> PSPS-PSPS
        elif s4_f < 880:
            lf = s4_f - 440
            t_act = lf / float(FPS)
            a_top = fade_env(t_act, 0.25, 14.35, 0.35, 0.35)
            def ov(od):
                od.rounded_rectangle((46, 32, 1080, 122), radius=12,
                                     fill=(10, 16, 26, int(234 * a_top)),
                                     outline=(83, 209, 204, int(235 * a_top)), width=2)
                od.rounded_rectangle((62, 46, 70, 108), radius=3, fill=(242, 184, 86, int(245 * a_top)))
                od.text((86, 62), "Cutaway Planar Ferrite E-Core · Dowell (1966) Lab",
                        font=fnt(FONT_SANS_B, 28), fill=(244, 248, 255, int(255 * a_top)), anchor="lm")
                od.text((86, 98), "Amber: 4L Primary (P)   ·   Cyan: 4L Secondary (S)   ·   Window Rings: Leakage H-Flux",
                        font=fnt(FONT_MONO_R, 17), fill=(242, 184, 86, int(235 * a_top)), anchor="lm")

                if lf < 175:
                    draw_hud_card(
                        od, 1252, 32, 622, 210,
                        "SEPARATED STACK · P-P-P-P / S-S-S-S",
                        "PEAK MMF = 4 · 224 nH!",
                        [
                            ("Dowell F_R @ 1.5M:  4.46× (192 mΩ AC)", RED),
                            ("Winding Cu Loss:    12.29 W (CRIT!)", RED),
                            ("Massive Window H-Field Leakage Flux!", AMBER),
                        ],
                        RED, a_top, bg_tint=(28, 10, 14)
                    )
                    draw_caption_pill(
                        od, "Act 2 · Separated P-P-P-P / S-S-S-S Builds 4 Units of Peak MMF!",
                        "Intense Window Leakage Flux Drives 224 nH L_lk & 4.46× Proximity Loss",
                        RED, a_top, y_pos=964, x_center=620, max_w=1160
                    )
                elif lf < 265:
                    draw_hud_card(
                        od, 1252, 32, 622, 210,
                        "INTERLEAVING WINDINGS · P-S-P-S",
                        "CANCELLING INTERNAL MMF...",
                        [
                            ("Layer Factor m:    4 -> 1 (Full P-S)", AMBER),
                            ("Leakage L_lk:      224 -> 20.4 nH (11×↓)", CYAN),
                            ("Dowell F_R @ 1.5M: 4.46× -> 1.18×!", GREEN),
                        ],
                        AMBER, a_top, bg_tint=(28, 22, 10)
                    )
                    draw_caption_pill(
                        od, "Act 2 · Alternating P-S-P-S Layers Cancel Window MMF Down to 1!",
                        "Crimson Leakage H-Field Collapses 11-Fold Inside Both Core Windows",
                        AMBER, a_top, y_pos=964, x_center=620, max_w=1160
                    )
                else:
                    draw_hud_card(
                        od, 1252, 32, 622, 210,
                        "FULLY INTERLEAVED · P-S-P-S-P-S-P-S",
                        "PASS · F_R 1.18× · 20.4 nH!",
                        [
                            ("Copper Loss @ 1.5M: 3.24 W (3.8× Cut!)", GREEN),
                            ("Coupling k:         0.99995 (221 µH Lm)", CYAN),
                            ("✓ 11× Lower Leakage vs Separated!", GREEN),
                        ],
                        GREEN, a_top, bg_tint=(10, 26, 20)
                    )
                    draw_caption_pill(
                        od, "Act 2 · Full P-S-P-S Cuts Loss 12.3 -> 3.24 W & L_lk 224 -> 20.4 nH!",
                        "Dowell F_R Plunges from 4.46× to 1.18× at 1.5 MHz GaN (8 A RMS)",
                        GREEN, a_top, y_pos=964, x_center=620, max_w=1180
                    )
            return draw_panel_rgba(im3d, ov)

        # ACT 3 (s4_f = 880..1319): Side-by-Side 1.5 MHz GaN Planar E-Core Shoot-Out
        else:
            lf = s4_f - 880
            t_act = lf / float(FPS)
            a_top = fade_env(t_act, 0.25, 14.35, 0.35, 0.35)
            def ov(od):
                draw_hud_card(
                    od, 48, 34, 720, 174,
                    "LEFT: SEPARATED P-P-P-P / S-S-S-S (m = 4)",
                    "F_R = 4.46× · 12.29 W LOSS!",
                    [
                        ("✗ Leakage L_lk = 224.0 nH  ·  Peak MMF = 4", RED),
                        ("  Inter-Winding C_ps = 109.6 pF (1 P-S Interface)", TXT_DIM),
                    ],
                    RED, a_top, bg_tint=(28, 10, 14)
                )
                draw_hud_card(
                    od, 1152, 34, 720, 174,
                    "RIGHT: INTERLEAVED P-S-P-S-P-S-P-S (m = 1)",
                    "F_R = 1.18× · 3.24 W PASS!",
                    [
                        ("✓ Leakage L_lk = 20.4 nH (11×↓) · 3.8× Less Heat!", GREEN),
                        ("! Tradeoff: C_ps Rises 7× to 767 pF (Watch CM EMI)", AMBER),
                    ],
                    GREEN, a_top, bg_tint=(10, 26, 20)
                )
                draw_caption_pill(
                    od, "Act 3 · 1.5 MHz GaN Planar Shoot-Out: 12.3 W vs 3.24 W & C_ps Tradeoff",
                    "Need Balanced CM EMI? Half-Interleaved PPSS-PPSS Gives 1.83× F_R & 329 pF!",
                    CYAN, a_top, y_pos=964, x_center=710, max_w=1320
                )
            return draw_panel_rgba(im3d, ov)

    # -------------------------------------------------------------------------
    # SCENE 5 (134.60 .. 149.00s): Compliance Pre-Check OK + Branded End Card
    # -------------------------------------------------------------------------
    if t < S5_END_CARD:
        u = ease((t - S4_END) / 1.0)
        cx = lerp(1460.0, 1480.0, u)
        cy = lerp(810.0, 822.0, u)
        cw = lerp(1120.0, 1010.0, u)
        im, cam = crop_6k_ui(ui_6k, cx, cy, cw)
        a = fade_env(t, S4_END + 0.35, S5_END_CARD - 0.15, 0.35, 0.35)

        def ov(od):
            p0 = ui_to_screen(1104, 760, cam)
            p1 = ui_to_screen(1908, 1026, cam)
            draw_glow_box(od, p0[0], p0[1], p1[0], p1[1], GREEN, a, radius=12)
            # Twin top floating verification pills cleanly above compliance card
            draw_caption_pill(
                od, "✓ PRE-CHECK OK · PDN 16.2 mV · Vias 2.0 A",
                "Swiss-Cheese BGA Perforation Verified Before Layout Freeze",
                GREEN, a, y_pos=42, x_center=474, max_w=850
            )
            draw_caption_pill(
                od, "✓ Dowell 1.18× · L_lk 20.4 nH Verified",
                "Interleaved Planar Core & C_ps EMI Tradeoff Audited",
                CYAN, a, y_pos=42, x_center=1444, max_w=780
            )
        return draw_panel_rgba(im, ov)

    # End Card (144.20 .. 149.00s)
    im, _ = crop_6k_ui(ui_6k, 960.0, 540.0, 1920.0)
    a = fade_env(t, S5_END_CARD, TOTAL_SEC, 0.45, 0.60)
    def ov_end(od):
        od.rectangle((0, 0, W, H), fill=(6, 10, 18, int(222 * a)))
        # Subtle engineering grid
        for gx in range(0, W, 80):
            od.line((gx, 0, gx, H), fill=(26, 46, 68, int(42 * a)), width=1)
        for gy in range(0, H, 80):
            od.line((0, gy, W, gy), fill=(26, 46, 68, int(42 * a)), width=1)

        bx0, by0, bx1, by1 = 206, 160, 1714, 920
        od.rounded_rectangle((bx0, by0, bx1, by1), radius=20,
                             fill=(10, 17, 28, int(244 * a)),
                             outline=(83, 209, 204, int(245 * a)), width=3)

        # SMTInsider diamond-eye icon
        ix, iy = 960, 284
        od.rounded_rectangle((ix - 70, iy - 70, ix + 70, iy + 70), radius=22,
                             fill=(16, 30, 44, int(255 * a)),
                             outline=(83, 209, 204, int(245 * a)), width=3)
        od.polygon([(ix, iy - 34), (ix + 48, iy), (ix, iy + 34), (ix - 48, iy)],
                   fill=(18, 58, 52, int(255 * a)), outline=(52, 211, 153, int(255 * a)), width=3)
        od.ellipse((ix - 13, iy - 13, ix + 13, iy + 13), fill=(242, 184, 86, int(255 * a)))

        od.text((960, 424), "SMTInsider — IR Drop & Planar Mag",
                font=fnt(FONT_SANS_B, 56), fill=(246, 250, 255, int(255 * a)), anchor="mm")
        od.text((960, 496), "SWISS-CHEESE PDN   ·   DOWELL (1966)   ·   1.5 MHZ GAN E-CORE",
                font=fnt(FONT_MONO_B, 25), fill=(83, 209, 204, int(245 * a)), anchor="mm")

        # CTA Button
        od.rounded_rectangle((616, 578, 1304, 676), radius=16,
                             fill=(83, 209, 204, int(255 * a)),
                             outline=(255, 255, 255, int(230 * a)), width=2)
        od.text((960, 627), "Launch IR Drop & Planar Mag",
                font=fnt(FONT_SANS_B, 34), fill=(9, 15, 24, int(255 * a)), anchor="mm")

        od.text((960, 760), "www.smtinsider.com/tools",
                font=fnt(FONT_MONO_B, 34), fill=(242, 184, 86, int(255 * a)), anchor="mm")
        od.text((960, 844), "✓ 31 Engineering Modules     ·     ✓ Perforated PDN & Dowell 1966     ·     ✓ Runs Locally in Browser",
                font=fnt(FONT_MONO_R, 21), fill=(52, 211, 153, int(245 * a)), anchor="mm")

    return draw_panel_rgba(im, ov_end)


def run_preview(out_dir, ui_6k, s1_vid, s4_vid):
    os.makedirs(out_dir, exist_ok=True)
    keyframes = [
        ("kf01_s1_hook.jpg",        3.50),
        ("kf02_s1_title.jpg",       8.70),
        ("kf03_s1_tabs.jpg",       11.60),
        ("kf04_s2_inputs.jpg",     18.00),
        ("kf05_s2_kpis.jpg",       28.50),
        ("kf06_s2_rule.jpg",       39.00),
        ("kf07_s2_bars.jpg",       45.50),
        ("kf08_s3_ir_038.jpg",     54.80),
        ("kf09_s3_ir_072.jpg",     62.00),
        ("kf10_s3_dowell_15m.jpg", 77.50),
        ("kf11_s3_matrix.jpg",     87.50),
        ("kf12_trans_expand.jpg",  90.92),
        ("kf13_s4_act1_fail.jpg",  94.50),
        ("kf14_s4_act1_pass.jpg", 102.50),
        ("kf15_s4_act2_sep.jpg",  108.50),
        ("kf16_s4_act2_int.jpg",  116.50),
        ("kf17_s4_act3_dual.jpg", 127.00),
        ("kf18_s5_precheck.jpg",  139.00),
        ("kf19_s5_endcard.jpg",   146.50),
    ]
    for name, ts in keyframes:
        fi = int(round(ts * FPS))
        im = render_frame_at(fi, ui_6k, s1_vid, s4_vid, streaming=False)
        p = os.path.join(out_dir, name)
        im.save(p, quality=93)
        print(f"  [preview 1080p] {p} (t={ts:.2f}s)")


def run_render(out_mp4, ui_6k, s1_vid, s4_vid):
    os.makedirs(os.path.dirname(os.path.abspath(out_mp4)), exist_ok=True)
    audio_wav = os.path.join(TMP, "master_audio.wav")
    cmd = [
        FFMPEG, "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", audio_wav,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-crf", "16", "-preset", "slow",
        "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
        "-shortest", "-movflags", "+faststart",
        out_mp4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for fi in range(TOTAL_FRAMES):
            im = render_frame_at(fi, ui_6k, s1_vid, s4_vid, streaming=True)
            proc.stdin.write(im.tobytes())
            if (fi + 1) % 300 == 0 or fi == TOTAL_FRAMES - 1:
                sys.stderr.write(f"[irpm_compose_1080p] {fi+1}/{TOTAL_FRAMES} ({100.0*(fi+1)/TOTAL_FRAMES:.1f}%)\n")
                sys.stderr.flush()
    finally:
        proc.stdin.close()
        rc = proc.wait()
        s1_vid.close()
        s4_vid.close()
        if rc != 0:
            raise RuntimeError(f"ffmpeg failed with exit code {rc}")
    print(f"[irpm_compose_1080p] Done -> {out_mp4}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", metavar="DIR", help="Render 19 native 1080p keyframes")
    ap.add_argument("--render", metavar="MP4", help="Render full 149.00s broadcast MP4")
    args = ap.parse_args()

    ui_6k = Image.open(os.path.join(TMP, "app_6k.png")).convert("RGB")
    s1_vid = VideoFrameReader(os.path.join(TMP, "scene1_3d.mp4"), 216)
    s4_vid = VideoFrameReader(os.path.join(TMP, "scene4_3d.mp4"), 1320)

    if args.preview:
        run_preview(args.preview, ui_6k, s1_vid, s4_vid)
    elif args.render:
        run_render(args.render, ui_6k, s1_vid, s4_vid)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
