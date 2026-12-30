#!/usr/bin/env python3
"""
SMTInsider Reel #18 v2 — Flex & Rigid-Flex Dynamic Bending & Copper Fatigue Cracking
====================================================================================
100% Photorealistic Studio Macro & Real Polarized Metallography — ZERO Cartoon Diagrams!
Cinema-Interactive v5.6 PRO VFX Broadcast Master (1080x1920 @ 30fps, 183.00s / 5,490 frames):
  - Full-bleed real 100mm studio macro plates + real IPC-6013 2000x etched copper metallographs
  - Pixel-aligned real-hardware optical laser morph (2L thick Kapton -> 1L 0.5 oz Neutral Axis
    on the EXACT same brushed stainless-steel mandrel & midnight-blue FR-4 clamp!)
  - Genuine 0.84s dual-scene optical focus-rack transitions (ZERO hard cuts across all acts!)
  - Quarter-res multi-scale additive optical bloom, impact micro-shake, RGB chromatic aberration,
    cleanroom ambient bokeh, diagonal glass-sheen sweep, and ultra-sleek hairline glass HUD.
  - Verified against src/engine/calculators/ext_flex_rigidflex.js (IPC-2223E/F & IPC-6013E).
"""

import argparse
import json
import math
import multiprocessing as mp
import os
import re
import subprocess
import time
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE_DIR = Path("/home/user/pdf/demos/reel_flex_rigidflex")
SCENE_DIR = BASE_DIR / "scenes"
AUDIO_DIR = BASE_DIR / "audio"
BUILD_DIR = BASE_DIR / "build"
OUT_MP4 = BASE_DIR / "SMTInsider_Flex_RigidFlex_Fatigue_9x16.mp4"
FFMPEG_BIN = "/tmp/c2v-bin/ffmpeg"

W, H = 1080, 1920
FPS = 30
TOTAL_DUR = 183.00
TOTAL_FRAMES = int(round(TOTAL_DUR * FPS))  # 5,490 frames

# Exact 5-Act Timeline synced to voice-00 stems (25.95, 46.15, 37.15, 50.80, 16.25s)
T_A1_END = 26.80
T_A2_END = 73.80
T_A3_END = 111.80
T_A4_END = 163.60
ACT_CUTS = [T_A1_END, T_A2_END, T_A3_END, T_A4_END]
TRANS_HALF = 0.42  # Mandatory 0.84s dual-scene optical focus-rack transitions!

VO_STEMS = [
    ("vo_01_hook.wav",    0.30),
    ("vo_02_physics.wav", 27.10),
    ("vo_03_trap.wav",    74.10),
    ("vo_04_fix.wav",    112.10),
    ("vo_05_rule.wav",   163.90),
]

# Static Broadcast Fonts (ASCII-safe verified glyphs)
FONT_B = "/tmp/ttf/Inter-Bold.ttf"
FONT_M = "/tmp/ttf/Inter-Medium.ttf"
MONO_B = "/tmp/ttf/JetBrainsMono-Bold.ttf"
MONO_M = "/tmp/ttf/JetBrainsMono-Medium.ttf"

# Ultra-Sleek Keysight / Apple Hardware Lab Glass Palette
BG_DARK  = (6, 9, 14)
GLASS_BG = (10, 14, 22, 196)
GLASS_BD = (78, 102, 138, 150)
WHITE    = (244, 248, 255)
SLATE    = (170, 186, 208)
DIM      = (112, 128, 152)
GOLD     = (248, 196, 72)
AMBER    = (246, 158, 42)
CYAN     = (58, 214, 252)
GREEN    = (46, 234, 156)
RED      = (255, 76, 94)
BLUE     = (72, 162, 255)

_FONTS = {}


def F(path: str, size: int) -> ImageFont.FreeTypeFont:
    k = (path, size)
    if k not in _FONTS:
        _FONTS[k] = ImageFont.truetype(path, size)
    return _FONTS[k]


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else (hi if x > hi else x)


def lerp(a: float, b: float, u: float) -> float:
    return a + (b - a) * clamp(u, 0.0, 1.0)


def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 <= e0:
        return 1.0 if x >= e0 else 0.0
    u = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def smootherstep(u: float) -> float:
    u = clamp(u, 0.0, 1.0)
    return u * u * u * (u * (u * 6.0 - 15.0) + 10.0)


def fit_cover(im: Image.Image, tw: int, th: int, zoom: float = 1.0, dx: float = 0.0, dy: float = 0.0) -> Image.Image:
    sw, sh = im.size
    sc = max(tw / sw, th / sh) * zoom
    nw, nh = max(tw, int(round(sw * sc))), max(th, int(round(sh * sc)))
    rs = im.resize((nw, nh), Image.Resampling.LANCZOS)
    cx = int(round((nw - tw) * 0.5 + dx))
    cy = int(round((nh - th) * 0.5 + dy))
    cx = max(0, min(nw - tw, cx))
    cy = max(0, min(nh - th, cy))
    return rs.crop((cx, cy, cx + tw, cy + th))


def draw_glass(base: Image.Image, box, fill=GLASS_BG, outline=GLASS_BD, radius: int = 16, width: int = 1, sheen_u: float = -1.0) -> Image.Image:
    """True frosted-glass hardware panel: blurred real backdrop underneath + 1px precision hairline rim."""
    x0, y0, x1, y1 = [int(v) for v in box]
    x0c, y0c = max(0, x0), max(0, y0)
    x1c, y1c = min(base.width, x1), min(base.height, y1)
    out = base.copy()
    if x1c > x0c + 4 and y1c > y0c + 4:
        crop = base.crop((x0c, y0c, x1c, y1c)).filter(ImageFilter.GaussianBlur(radius=10))
        mask = Image.new("L", (x1c - x0c, y1c - y0c), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, x1c - x0c - 1, y1c - y0c - 1), radius=radius, fill=255)
        out.paste(crop, (x0c, y0c), mask)
    ov = Image.new("RGBA", out.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle((x0, y0, x1, y1), radius=radius, fill=fill, outline=outline, width=width)
    # Subtle top specular glass edge highlight (1px Apple/Keysight precision polish!)
    d.line((x0 + radius, y0 + 1, x1 - radius, y0 + 1), fill=(255, 255, 255, 58), width=1)
    # Optional diagonal glass-sheen sweep (used in Act 5 Rule Card!)
    if 0.0 <= sheen_u <= 1.0:
        sx = int(lerp(x0 - 220, x1 + 220, sheen_u))
        poly = [(sx, y0), (sx + 110, y0), (sx - 90, y1), (sx - 200, y1)]
        sh_ov = Image.new("RGBA", out.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh_ov).polygon(poly, fill=(255, 240, 200, 30))
        # Clip sheen cleanly inside rounded box
        m_full = Image.new("L", out.size, 0)
        ImageDraw.Draw(m_full).rounded_rectangle((x0, y0, x1, y1), radius=radius, fill=255)
        ov.paste(Image.alpha_composite(ov, sh_ov), (0, 0), m_full)
    return Image.alpha_composite(out.convert("RGBA"), ov).convert("RGB")


def draw_pill(draw: ImageDraw.ImageDraw, x: int, y: int, text: str, bg, fg=(8, 12, 18), font=None, pad_x=14, pad_y=6):
    font = font or F(MONO_B, 20)
    bb = draw.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    draw.rounded_rectangle((x, y, x + tw + 2 * pad_x, y + th + 2 * pad_y), radius=10, fill=bg)
    draw.text((x + pad_x, y + pad_y - bb[1]), text, font=font, fill=fg)
    return x + tw + 2 * pad_x


def draw_center_text(draw: ImageDraw.ImageDraw, cx: int, y: int, text: str, font, fill=WHITE):
    bb = draw.textbbox((0, 0), text, font=font)
    tw = bb[2] - bb[0]
    draw.text((cx - tw // 2, y), text, font=font, fill=fill)


def draw_cursor(draw: ImageDraw.ImageDraw, x: float, y: float, click_pulse: float = 0.0):
    ix, iy = int(round(x)), int(round(y))
    if click_pulse > 0.02:
        r = int(12 + 34 * (1.0 - click_pulse))
        draw.ellipse((ix - r, iy - r, ix + r, iy + r), outline=CYAN, width=3)
    pts = [(ix, iy), (ix, iy + 34), (ix + 9, iy + 25), (ix + 16, iy + 39),
           (ix + 23, iy + 35), (ix + 16, iy + 22), (ix + 27, iy + 22)]
    draw.polygon(pts, fill=WHITE, outline=(10, 14, 22))


def draw_optical_reticle(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, col=RED, pulse: float = 1.0):
    """Precision Keysight/microscope target reticle — never cartoon circles."""
    rr = int(r * (0.95 + 0.08 * pulse))
    draw.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=col, width=2)
    t_len = 14
    draw.line((cx - rr - t_len, cy, cx - rr + 6, cy), fill=col, width=2)
    draw.line((cx + rr - 6, cy, cx + rr + t_len, cy), fill=col, width=2)
    draw.line((cx, cy - rr - t_len, cx, cy - rr + 6), fill=col, width=2)
    draw.line((cx, cy + rr - 6, cx, cy + rr + t_len), fill=col, width=2)


def add_photoelastic_dic_overlay(im: Image.Image, strain_u: float, t: float, mode: str = "2l_bend") -> Image.Image:
    """
    Translucent GOM-ARAMIS Digital Image Correlation (DIC) photo-elastic strain glow
    mapped directly onto the REAL 3D studio macro photograph rf_s2_macro_2l_bend.png!
    Preserves 100% of real brushed copper specular highlights & Kapton grain underneath.
    """
    if strain_u <= 0.01:
        return im
    arr = np.asarray(im, dtype=np.float32)
    yy = _G["yy"]
    xx = _G["xx"]

    # Real curved flex crest in rf_s2_macro_2l_bend.png sits cleanly along circular arch
    # centered near (x=760, y=1060), outer copper radius ~445px, neutral axis ~408px, inner copper ~372px!
    dx = xx - 745.0
    dy = yy - 1035.0
    r = np.sqrt(dx * dx + dy * dy + 1e-6)
    ang = np.arctan2(dy, dx)  # -pi/2 is straight UP; arch spans roughly [-2.45 .. -0.30] rad
    in_arch = np.clip((ang + 2.55) / 0.35, 0.0, 1.0) * np.clip((-0.25 - ang) / 0.30, 0.0, 1.0)

    # Subtle translucent thermal/DIC optical tinting (strictly soft additive/screen, never opaque paint!)
    outer_band = np.exp(-((r - 438.0) / 30.0) ** 2) * in_arch
    inner_band = np.exp(-((r - 362.0) / 26.0) ** 2) * in_arch
    na_line    = np.exp(-((r - 400.0) / 4.2) ** 2) * in_arch * ((np.sin(ang * 38.0) > 0.0).astype(np.float32))

    pulse = 0.88 + 0.12 * math.sin(t * 3.8)
    s = strain_u * pulse

    if mode == "2l_bend":
        # Outer crimson tensile DIC glow + inner sapphire compressive DIC glow + crisp emerald laser Neutral Axis!
        arr[:, :, 0] += (130.0 * outer_band + 18.0 * inner_band + 28.0 * na_line) * s
        arr[:, :, 1] += (16.0 * outer_band + 85.0 * inner_band + 215.0 * na_line) * s
        arr[:, :, 2] += (32.0 * outer_band + 150.0 * inner_band + 145.0 * na_line) * s
    elif mode == "1l_clean":
        # Clean emerald laser confirming single 0.5 oz copper sits dead-on zero-strain Neutral Axis!
        na_clean = np.exp(-((r - 408.0) / 5.0) ** 2) * in_arch
        arr[:, :, 0] += 26.0 * na_clean * s
        arr[:, :, 1] += 185.0 * na_clean * s
        arr[:, :, 2] += 130.0 * na_clean * s

    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


# ==============================================================================
# VERIFIED IPC-2223E/F & COFFIN-MANSON PHYSICS ENGINE
# ==============================================================================
def compute_flex_metrics(bend_r_mm: float, single_layer_u: float, cu_2oz_u: float, ra_u: float, via_u: float, ibeam_u: float):
    t_2l = 245.0 + 70.0 * cu_2oz_u
    t_um = lerp(t_2l, 118.0, single_layer_u)
    rt_ratio = (bend_r_mm * 1000.0) / t_um

    eps_2l = ((99.0 + 45.0 * cu_2oz_u) / (bend_r_mm * 1000.0)) * 100.0
    eps_1l = (8.7 / (bend_r_mm * 1000.0)) * 100.0
    eps_pct = lerp(eps_2l, eps_1l, single_layer_u)
    if ibeam_u > 0.01:
        eps_pct *= (1.0 + 0.22 * ibeam_u)

    lim_pct = lerp(0.15, 0.30, ra_u)
    df = lerp(0.10, 0.35, ra_u)

    eps_frac = max(0.0008, eps_pct / 100.0)
    cycles = 4180.0 * ((df / 0.10) ** 2.15) * ((0.033 / eps_frac) ** 3.44)
    if ibeam_u > 0.01:
        cycles *= lerp(1.0, 0.45, ibeam_u)
    if via_u > 0.01:
        cycles = lerp(cycles, 380.0, via_u)
    cycles = max(220.0, min(2_500_000.0, cycles))
    return t_um, rt_ratio, eps_pct, lim_pct, df, cycles


def fmt_cycles(c: float) -> str:
    if c >= 1_000_000:
        return "> 1,000,000"
    if c >= 100_000:
        return f"{int(round(c / 1000)) * 1000:,}"
    if c >= 10_000:
        return f"{int(round(c / 100)) * 100:,}"
    return f"{int(round(c / 10)) * 10:,}"


# ==============================================================================
# PRO VFX: DUAL-SCENE OPTICAL FOCUS-RACK + MULTI-SCALE BLOOM + BOKEH + CA
# ==============================================================================
def blend_optical_pair(im_a: Image.Image, im_b: Image.Image, u: float) -> Image.Image:
    """True v5.6 0.84s dual-scene optical focus-rack transition (ZERO hard cuts)."""
    u_s = smootherstep(u)
    bell = math.sin(math.pi * clamp(u, 0.0, 1.0))
    sig = 6.2 * (bell ** 1.35)
    # Subtle counter-gliding macro lens push/pull during focus rack
    a_work = im_a
    b_work = im_b
    if sig > 0.35:
        a_work = fit_cover(im_a, W, H, zoom=1.0 + 0.035 * u_s)
        b_work = fit_cover(im_b, W, H, zoom=1.035 - 0.035 * u_s)
        a_work = a_work.filter(ImageFilter.GaussianBlur(radius=sig))
        b_work = b_work.filter(ImageFilter.GaussianBlur(radius=sig))
    a_arr = np.asarray(a_work, dtype=np.float32)
    b_arr = np.asarray(b_work, dtype=np.float32)
    mix = a_arr * (1.0 - u_s) + b_arr * u_s
    # Subtle warm optical lens luminance bridge at mid-dissolve
    if bell > 0.01:
        mix += (14.0 * bell) * np.array([1.0, 0.88, 0.68], dtype=np.float32)[None, None, :]
    return Image.fromarray(np.clip(mix, 0, 255).astype(np.uint8))


def apply_cinema_pro_vfx(im: Image.Image, t: float, shake_amp: float = 0.0, ca_px: float = 0.0, bloom_str: float = 0.24) -> Image.Image:
    """
    Quarter-res multi-scale additive optical bloom + subtle cleanroom ambient bokeh
    + cinema impact micro-shake & RGB chromatic aberration on failure beats.
    """
    arr = np.asarray(im, dtype=np.float32)

    # 1) Impact micro-shake (snap @ 13.6s, fracture @ 58.8s, trap clicks)
    if shake_amp > 0.2:
        sx = int(round(shake_amp * math.sin(t * 73.0)))
        sy = int(round(shake_amp * math.cos(t * 59.0)))
        arr = np.roll(arr, shift=(sy, sx), axis=(0, 1))

    # 2) Optical RGB chromatic aberration split on failure climax beats
    if ca_px >= 1.0:
        sh = int(round(ca_px))
        arr[:, :, 0] = np.roll(arr[:, :, 0], sh, axis=1)
        arr[:, :, 2] = np.roll(arr[:, :, 2], -sh, axis=1)

    # 3) Quarter-res multi-scale additive optical bloom (real lens glow on bright amber/copper/HUD highlights!)
    if bloom_str > 0.01:
        lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
        hi = np.clip((lum - 165.0) / 90.0, 0.0, 1.0)[:, :, None] * arr
        q = Image.fromarray(np.clip(hi, 0, 255).astype(np.uint8)).resize((W // 4, H // 4), Image.Resampling.BILINEAR)
        b_soft = np.asarray(q.filter(ImageFilter.GaussianBlur(radius=7.0)).resize((W, H), Image.Resampling.BILINEAR), dtype=np.float32)
        b_hot  = np.asarray(q.filter(ImageFilter.GaussianBlur(radius=2.2)).resize((W, H), Image.Resampling.BILINEAR), dtype=np.float32)
        arr += bloom_str * (0.65 * b_soft + 0.45 * b_hot)

    # 4) Subtle cleanroom ambient floating optical bokeh dust (gentle realism in dark shadows)
    arr += _G["bokeh_base"] * (0.55 + 0.45 * math.sin(t * 0.9))

    # 5) Top & bottom cinema vignette scrim (prepares crisp contrast for global chrome!)
    arr *= _G["scrim_mul"]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def composite_global_chrome(im: Image.Image, t: float, act_tag: str, title: str, subtitle: str,
                            cap1: str, cap2: str, accent) -> Image.Image:
    """
    Chrome Separation Architecture (v5.6): composited ONCE after dual-scene optical dissolves
    so brand mark, progress bar, title & captions stay 100% rock-steady with ZERO ghosting!
    """
    # Outro suppresses standard header/caption chrome
    if t >= T_A4_END + 16.20:
        return im

    d = ImageDraw.Draw(im)
    # Sleek 4px top cinema progress bar with 5 act tick marks
    d.rectangle((0, 0, W, 5), fill=(24, 32, 46))
    px = int(W * clamp(t / TOTAL_DUR))
    d.rectangle((0, 0, px, 5), fill=accent)
    for ct in ACT_CUTS:
        tx = int(W * (ct / TOTAL_DUR))
        d.rectangle((tx - 1, 0, tx + 1, 8), fill=(180, 198, 224))
    d.ellipse((px - 5, 0, px + 5, 9), fill=WHITE)

    # Minimal crisp brand header + kinetic title
    d.text((52, 34), "SMTINSIDER", font=F(FONT_B, 25), fill=GOLD)
    d.text((216, 38), "· IPC-2223E HARDWARE LAB", font=F(MONO_M, 19), fill=SLATE)
    draw_pill(d, 52, 76, act_tag, bg=accent, fg=(8, 12, 18), font=F(MONO_B, 19), pad_x=14, pad_y=5)
    d.text((52, 126), title, font=F(FONT_B, 50), fill=WHITE)
    d.text((52, 190), subtitle, font=F(FONT_M, 25), fill=SLATE)

    # Sleek bottom frosted-glass caption strip (y=1702..1854)
    im = draw_glass(im, (40, 1702, W - 40, 1854), fill=(8, 12, 20, 206), outline=(72, 96, 130, 155), radius=16, width=1)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((40, 1702, 48, 1854), radius=3, fill=accent)

    def fit_font(txt: str, path: str, sz0: int, max_w: int = 932):
        sz = sz0
        while sz > 19:
            f = F(path, sz)
            bb = d.textbbox((0, 0), txt, font=f)
            if (bb[2] - bb[0]) <= max_w:
                return f
            sz -= 2
        return F(path, 19)

    if cap2:
        draw_center_text(d, W // 2, 1722, cap1, fit_font(cap1, FONT_B, 31), WHITE)
        draw_center_text(d, W // 2, 1774, cap2, fit_font(cap2, FONT_M, 25), SLATE)
    else:
        draw_center_text(d, W // 2, 1756, cap1, fit_font(cap1, FONT_B, 32), WHITE)
    return im


# ==============================================================================
# ACT 1 WORLD: REAL STUDIO RIGID-FLEX HINGE CYCLER + KELVIN OSCILLOSCOPE
# ==============================================================================
def render_world_act1(t: float) -> Image.Image:
    u_act = clamp(t / T_A1_END)
    if t < 8.0:
        cyc = int(2400 * smoothstep(0.6, 8.0, t))
    elif t < 13.6:
        cyc = int(2400 + 1780 * ((t - 8.0) / 5.6))
    else:
        cyc = 4180
    snapped = (t >= 13.6)

    # Subtle live mechanical hinge motion + studio zoom
    vib = (1.5 * math.sin(t * 24.0)) if not snapped else 0.0
    im = fit_cover(_G["s1"], W, H, zoom=1.03 + 0.07 * u_act, dx=vib, dy=-30.0 + 20.0 * u_act)

    # Precision microscope lock-on reticle over the curving golden Kapton flex apex
    d_bg = ImageDraw.Draw(im)
    if t > 7.5:
        draw_optical_reticle(d_bg, 680, 745, 78, col=RED if snapped else AMBER, pulse=math.sin(t * 6.0))

    # Sleek Translucent Frosted-Glass 4-Wire Kelvin Scope (y=1145..1585)
    im = draw_glass(im, (40, 1145, W - 40, 1585), fill=GLASS_BG, outline=(255, 76, 94, 180) if snapped else GLASS_BD, radius=18, width=1)
    d = ImageDraw.Draw(im)

    d.text((68, 1166), "4-WIRE KELVIN CONTINUITY MONITOR", font=F(MONO_B, 20), fill=RED if snapped else CYAN)
    st_txt = "OPEN CIRCUIT!" if snapped else ("CRACK ONSET" if t >= 8.0 else "CYCLING LIVE")
    st_col = RED if snapped else (AMBER if t >= 8.0 else GREEN)
    draw_pill(d, 784, 1160, st_txt, bg=st_col, fg=(8, 12, 18), font=F(MONO_B, 18), pad_x=13, pad_y=5)

    if snapped:
        r_txt, r_col = "R = OPEN (>10 MOhm)", RED
    elif t >= 8.0:
        u_cr = (t - 8.0) / 5.6
        r_val = 120 + int(760 * (u_cr ** 2.4) * (0.65 + 0.35 * abs(math.sin(t * 17.0))))
        r_txt, r_col = f"R = {r_val} mOhm", AMBER
    else:
        r_txt, r_col = f"R = {120 + int(2 * math.sin(t * 14.0))} mOhm", GREEN

    d.text((68, 1204), f"CYCLES: {cyc:,} / 100,000", font=F(MONO_B, 32), fill=WHITE)
    d.text((635, 1208), r_txt, font=F(MONO_B, 26), fill=r_col)

    gx0, gy0, gx1, gy1 = 68, 1258, W - 68, 1466
    d.rounded_rectangle((gx0, gy0, gx1, gy1), radius=10, fill=(6, 10, 16), outline=(38, 52, 74), width=1)
    for k in range(1, 4):
        yy = int(lerp(gy0, gy1, k / 4.0))
        d.line((gx0 + 4, yy, gx1 - 4, yy), fill=(20, 30, 44), width=1)
    for k in range(1, 5):
        xx = int(lerp(gx0, gx1, k / 5.0))
        d.line((xx, gy0 + 4, xx, gy1 - 4), fill=(20, 30, 44), width=1)

    y_thr = gy1 - 68
    for xx in range(gx0 + 8, gx1 - 8, 22):
        d.line((xx, y_thr, min(gx1 - 8, xx + 12), y_thr), fill=AMBER, width=2)
    d.text((gx0 + 12, y_thr - 24), "IPC-6013 FAIL (+20% dR)", font=F(MONO_M, 16), fill=AMBER)

    cur_frac = clamp(cyc / 5000.0, 0.01, 1.0)
    pts = []
    for i in range(160):
        f = (i / 159.0) * cur_frac
        nv = f * 5000.0
        px = int(lerp(gx0 + 12, gx1 - 12, f))
        if nv < 2400:
            yn = gy1 - 30 + 2.5 * math.sin(nv * 0.05)
        elif nv < 4120:
            us = (nv - 2400.0) / 1720.0
            yn = gy1 - 30 - (us ** 2.6) * 80.0 * (0.55 + 0.45 * abs(math.sin(nv * 0.035)))
        else:
            yn = lerp(gy1 - 102, gy0 + 16, clamp((nv - 4120.0) / 70.0))
        pts.append((px, int(clamp(yn, gy0 + 12, gy1 - 12))))
    if len(pts) >= 2:
        d.line(pts, fill=RED if snapped else (AMBER if t >= 8.0 else GREEN), width=4)
        lx, ly = pts[-1]
        d.ellipse((lx - 7, ly - 7, lx + 7, ly + 7), fill=WHITE, outline=RED if snapped else GREEN, width=3)
    if snapped:
        d.text((gx0 + 445, gy0 + 18), "SNAP @ 4,180 CYCLES", font=F(MONO_B, 20), fill=RED)

    # Sleek 4-Metric Hairline Strip (y=1484..1566)
    metrics = [("BEND R/t", "12.2x", RED), ("OUTER STRAIN", "3.30%", RED), ("IPC LIMIT", "0.15%", GREEN), ("STACKUP", "2L 1oz ED", AMBER)]
    cw = (W - 136 - 36) // 4
    for i, (lbl, val, col) in enumerate(metrics):
        bx = 68 + i * (cw + 12)
        d.rounded_rectangle((bx, 1484, bx + cw, 1566), radius=10, fill=(12, 17, 26), outline=(42, 58, 82), width=1)
        draw_center_text(d, bx + cw // 2, 1494, lbl, F(MONO_M, 16), SLATE)
        draw_center_text(d, bx + cw // 2, 1522, val, F(MONO_B, 23), col)
    return im


# ==============================================================================
# ACT 2 WORLD: REAL 3D STUDIO MACRO 2L FLEX + DIC STRAIN + 2000x ED METALLOGRAPH
# ==============================================================================
def _render_act2_macro(tl: float, t: float) -> Image.Image:
    u_r = smoothstep(2.0, 11.5, tl)
    bend_r = lerp(5.2, 3.0, u_r)
    strain_u = smoothstep(8.0, 15.0, tl)
    t_um, rt, eps_pct, lim_pct, df, cycles = compute_flex_metrics(bend_r, 0.0, 0.0, 0.0, 0.0, 0.0)

    # Full-bleed REAL 3D studio macro photograph of 2-layer Kapton flex on stainless mandrel!
    zoom = 1.02 + 0.08 * u_r + 0.02 * smoothstep(14.0, 29.0, tl)
    im = fit_cover(_G["s2_2l"], W, H, zoom=zoom, dx=-12.0 * u_r, dy=15.0 * u_r)

    # Authentic GOM-ARAMIS Digital Image Correlation (DIC) translucent strain glow on real curved copper!
    im = add_photoelastic_dic_overlay(im, strain_u, t, mode="2l_bend")

    # Top Ultra-Sleek Frosted-Glass Live Mandrel Slider Bar (y=264..446)
    im = draw_glass(im, (40, 264, W - 40, 446), fill=GLASS_BG, outline=GLASS_BD, radius=16, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 282), "LIVE MANDREL BEND RADIUS · DIC OPTICAL STRAIN", font=F(MONO_B, 19), fill=CYAN)
    d.text((765, 278), f"R = {bend_r:.2f} mm", font=F(MONO_B, 27), fill=RED if bend_r < 3.6 else GOLD)

    sx0, sx1, sy = 72, W - 72, 336
    d.rounded_rectangle((sx0, sy - 5, sx1, sy + 5), radius=5, fill=(28, 38, 56))
    uk = clamp((bend_r - 2.0) / 4.0)
    kx = int(lerp(sx0, sx1, uk))
    d.rounded_rectangle((sx0, sy - 5, kx, sy + 5), radius=5, fill=RED if bend_r < 3.6 else CYAN)
    d.ellipse((kx - 14, sy - 14, kx + 14, sy + 14), fill=WHITE, outline=CYAN, width=3)
    d.text((sx0, 358), "2.0 mm (TIGHT)", font=F(MONO_M, 17), fill=RED)
    d.text((494, 358), "4.0 mm", font=F(MONO_M, 17), fill=SLATE)
    d.text((sx1 - 144, 358), "6.0 mm (SAFE)", font=F(MONO_M, 17), fill=GREEN)

    d.text((72, 396), "eps = y / R_bend", font=F(MONO_B, 22), fill=GOLD)
    ratio_x = eps_pct / lim_pct
    d.text((510, 396), f"OUTER CU: {eps_pct:.2f}% ({ratio_x:.0f}x LIMIT!)", font=F(MONO_B, 22), fill=RED if ratio_x > 3 else AMBER)

    # Precision Optical Leader Callouts directly pointing at the REAL cut cross-section edge!
    if strain_u > 0.15:
        d.line((738, 608, 790, 520), fill=RED, width=2)
        d.ellipse((733, 603, 743, 613), fill=RED)
        draw_pill(d, 746, 488, f"+TENSION {eps_pct:.1f}%", bg=RED, fg=WHITE, font=F(MONO_B, 18), pad_x=12, pad_y=5)

        d.line((658, 650, 290, 560), fill=GREEN, width=2)
        d.ellipse((653, 645, 663, 655), fill=GREEN)
        draw_pill(d, 56, 534, "NEUTRAL AXIS (0.0%)", bg=GREEN, fg=(8, 12, 18), font=F(MONO_B, 18), pad_x=12, pad_y=5)

        d.line((682, 705, 810, 735), fill=BLUE, width=2)
        d.ellipse((677, 700, 687, 710), fill=BLUE)
        draw_pill(d, 760, 728, "-COMPRESSION", bg=BLUE, fg=WHITE, font=F(MONO_B, 18), pad_x=12, pad_y=5)

    # Bottom Compact Translucent Through-Thickness eps(y) Glass Card (y=1315..1670)
    im = draw_glass(im, (40, 1315, W - 40, 1670), fill=GLASS_BG, outline=GLASS_BD, radius=18, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 1334), "THROUGH-THICKNESS STRAIN eps(y)", font=F(MONO_B, 19), fill=CYAN)
    d.text((598, 1334), "2L 1 oz ED TELEMETRY", font=F(MONO_B, 19), fill=AMBER)

    px0, py0, px1, py1 = 68, 1368, 562, 1644
    d.rounded_rectangle((px0, py0, px1, py1), radius=10, fill=(6, 10, 16), outline=(38, 54, 76), width=1)
    mx, my = (px0 + px1) // 2, (py0 + py1) // 2
    d.rectangle((mx - 16, py0 + 6, mx + 16, py1 - 6), fill=(16, 54, 40))
    d.line((mx, py0 + 6, mx, py1 - 6), fill=GREEN, width=2)
    d.line((px0 + 8, my, px1 - 8, my), fill=(42, 58, 80), width=1)

    dx_m = int(clamp(eps_pct / 4.0, 0.25, 1.0) * 195)
    d.polygon([(mx, my), (mx + dx_m, py0 + 30), (mx, py0 + 30)], fill=(120, 26, 40))
    d.polygon([(mx, my), (mx - dx_m, py1 - 30), (mx, py1 - 30)], fill=(22, 58, 122))
    d.line((mx - dx_m, py1 - 30, mx + dx_m, py0 + 30), fill=WHITE, width=3)
    d.ellipse((mx + int(dx_m * 0.72) - 8, py0 + 60 - 8, mx + int(dx_m * 0.72) + 8, py0 + 60 + 8), fill=RED, outline=WHITE, width=2)
    d.ellipse((mx - int(dx_m * 0.72) - 8, py1 - 60 - 8, mx - int(dx_m * 0.72) + 8, py1 - 60 + 8), fill=BLUE, outline=WHITE, width=2)
    d.text((px0 + 12, py0 + 10), "L1 (+TENSION)", font=F(MONO_B, 15), fill=RED)
    d.text((px0 + 12, py1 - 26), "L2 (-COMP)", font=F(MONO_B, 15), fill=BLUE)
    d.text((mx + 22, py1 - 26), "SAFE +-0.15%", font=F(MONO_B, 15), fill=GREEN)

    # Right Live Telemetry Rows
    rows = [
        ("COPPER FOIL", "ED 1 oz (35 um)", RED),
        ("STACKUP t", f"245 um (R/t={rt:.1f}x)", AMBER),
        ("OUTER STRAIN", f"{eps_pct:.2f}%", RED),
        ("IPC DYNAMIC", "<= 0.15%", GREEN),
        ("EST. LIFE", f"{fmt_cycles(cycles)} cyc", RED if cycles < 15000 else AMBER),
    ]
    for i, (k, v, c) in enumerate(rows):
        ry = 1378 + i * 52
        d.text((598, ry), k, font=F(MONO_M, 17), fill=SLATE)
        d.text((782, ry), v, font=F(MONO_B, 19), fill=c)
        if i < len(rows) - 1:
            d.line((598, ry + 34, W - 68, ry + 34), fill=(26, 36, 52), width=1)

    if tl < 14.0:
        cur_x = kx if tl > 1.8 else lerp(880, kx, smoothstep(0.4, 1.8, tl))
        draw_cursor(d, cur_x, sy + 6, click_pulse=math.exp(-((tl - 2.0) / 0.32) ** 2))
    return im


def _render_act2_ed_sem(tl: float, t: float) -> Image.Image:
    """Real 2000x Polarized ED Copper Metallograph — vertical columnar grain fracture analysis!"""
    u_sem = clamp((tl - 29.0) / 18.0)
    im = fit_cover(_G["ed"], W, H, zoom=1.04 + 0.12 * u_sem)
    d = ImageDraw.Draw(im)

    # Optical microscope scanning reticle tracking the real jagged vertical intergranular fracture!
    crack_y = int(lerp(720, 1220, smoothstep(30.5, 42.5, tl)))
    draw_optical_reticle(d, 540, crack_y, 72, col=RED, pulse=math.sin(t * 7.0))
    d.line((540, 680, 540, crack_y - 74), fill=RED, width=2)
    draw_pill(d, 635, crack_y - 24, "INTERGRANULAR TEAR", bg=RED, fg=WHITE, font=F(MONO_B, 18), pad_x=12, pad_y=5)

    # Microscope Scale Bar (10 um @ 2000x) + Spec Glass Card
    im = draw_glass(im, (40, 1410, W - 40, 1665), fill=GLASS_BG, outline=(255, 76, 94, 175), radius=18, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 1432), "2000x POLARIZED METALLOGRAPHY · 1 oz ELECTRODEPOSITED (ED) COPPER", font=F(MONO_B, 19), fill=RED)
    d.text((68, 1474), "Vertical columnar crystal grains grow perpendicular to the flex bend plane", font=F(FONT_M, 23), fill=WHITE)
    d.text((68, 1516), "Cyclic tensile stress rips straight down vertical grain boundaries (Df = 0.10)", font=F(FONT_M, 22), fill=SLATE)
    # Calibrated microscope scale bar
    d.line((68, 1585, 228, 1585), fill=WHITE, width=4)
    d.line((68, 1577, 68, 1593), fill=WHITE, width=3)
    d.line((228, 1577, 228, 1593), fill=WHITE, width=3)
    d.text((246, 1572), "10 um · IPC-TM-650 CROSS-SECTION", font=F(MONO_M, 18), fill=CYAN)
    draw_pill(d, 748, 1564, "FAIL @ 4,180 CYC", bg=RED, fg=WHITE, font=F(MONO_B, 20), pad_x=14, pad_y=6)
    return im


def render_world_act2(t: float) -> Image.Image:
    tl = t - T_A1_END  # 0 .. 47.0s
    t_sub = 29.5
    if tl < t_sub - TRANS_HALF:
        return _render_act2_macro(tl, t)
    elif tl > t_sub + TRANS_HALF:
        return _render_act2_ed_sem(tl, t)
    else:
        u = (tl - (t_sub - TRANS_HALF)) / (2.0 * TRANS_HALF)
        return blend_optical_pair(_render_act2_macro(tl, t), _render_act2_ed_sem(tl, t), u)


# ==============================================================================
# ACT 3 WORLD: 3 REAL FAILURE-ANALYSIS PLATES (OPTICAL FOCUS-RACK BETWEEN TRAPS!)
# ==============================================================================
def _render_trap_plate(idx: int, tl: float, t: float) -> Image.Image:
    if idx == 0:
        # REAL METALLOGRAPH of heavy 2 oz outer copper torn open + adhesive delamination + inner buckling!
        u = clamp(tl / 13.7)
        im = fit_cover(_G["s3_2oz"], W, H, zoom=1.03 + 0.08 * u)
        d = ImageDraw.Draw(im)
        draw_optical_reticle(d, 520, 740, 82, col=RED, pulse=math.sin(t * 6.5))
        draw_pill(d, 622, 650, "2 oz = 4.80% STRAIN!", bg=RED, fg=WHITE, font=F(MONO_B, 19), pad_x=12, pad_y=5)
        draw_pill(d, 56, 1110, "INNER BUCKLING", bg=AMBER, fg=(8, 12, 18), font=F(MONO_B, 18), pad_x=12, pad_y=5)
    elif idx == 1:
        # REAL 100mm STUDIO MACRO of stacked heavy copper snapping cleanly across Kapton crest!
        u = clamp((tl - 13.7) / 11.0)
        im = fit_cover(_G["s3_ibeam"], W, H, zoom=1.03 + 0.08 * u)
        d = ImageDraw.Draw(im)
        draw_optical_reticle(d, 490, 930, 84, col=AMBER, pulse=math.sin(t * 6.5))
        draw_pill(d, 600, 840, "I-BEAM 2.1x STIFF!", bg=AMBER, fg=(8, 12, 18), font=F(MONO_B, 19), pad_x=12, pad_y=5)
        draw_pill(d, 56, 750, "POLYMER CRAZING", bg=RED, fg=WHITE, font=F(MONO_B, 18), pad_x=12, pad_y=5)
    else:
        # REAL IPC-6013 METALLOGRAPH of rigid vertical copper via barrel knee fracture inside curved bend!
        u = clamp((tl - 24.7) / 13.3)
        im = fit_cover(_G["s3_via"], W, H, zoom=1.03 + 0.08 * u)
        d = ImageDraw.Draw(im)
        draw_optical_reticle(d, 415, 685, 76, col=RED, pulse=math.sin(t * 7.5))
        draw_pill(d, 520, 580, "VIA KNEE SNAP (Kt=3.2x)", bg=RED, fg=WHITE, font=F(MONO_B, 19), pad_x=12, pad_y=5)
        draw_pill(d, 520, 636, "IPC KEEPOUT >= 1.27 mm", bg=GOLD, fg=(8, 12, 18), font=F(MONO_B, 18), pad_x=12, pad_y=5)

    # Top Compact Frosted-Glass Live Fault KPI Strip (y=264..404)
    im = draw_glass(im, (40, 264, W - 40, 404), fill=GLASS_BG, outline=(255, 76, 94, 175), radius=16, width=1)
    d = ImageDraw.Draw(im)
    kpis_by_trap = [
        [("STACKUP t", "315 um (2 oz)", AMBER), ("OUTER STRAIN", "4.80%", RED), ("FATIGUE LIFE", "1,150 cyc", RED)],
        [("STIFFNESS", "2.1x I-BEAM", AMBER), ("PEAK STRAIN", "4.03%", RED), ("FATIGUE LIFE", "950 cyc", RED)],
        [("STRESS Kt", "3.2x KNIFE", RED), ("IPC VIOLATION", "< 1.27 mm", AMBER), ("FATIGUE LIFE", "< 400 cyc", RED)],
    ][idx]
    kw = (W - 136 - 24) // 3
    for i, (lbl, val, col) in enumerate(kpis_by_trap):
        bx = 68 + i * (kw + 12)
        d.rounded_rectangle((bx, 286, bx + kw, 382), radius=10, fill=(14, 12, 18), outline=(120, 40, 52), width=1)
        draw_center_text(d, bx + kw // 2, 298, lbl, F(MONO_M, 16), SLATE)
        draw_center_text(d, bx + kw // 2, 330, val, F(MONO_B, 25), col)

    # Bottom Sleek 3-Tab Interactive Lab Selector Console (y=1345..1670)
    im = draw_glass(im, (40, 1345, W - 40, 1670), fill=GLASS_BG, outline=GLASS_BD, radius=18, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 1362), "FAILURE-ANALYSIS LAB AUDIT — SELECT FAULT SPECIMEN", font=F(MONO_B, 18), fill=SLATE)
    cards = [
        ("01", "2 oz (70 um) COPPER", "Doubles outer strain to 4.8% -> 3x shorter life", "1,150 CYC"),
        ("02", "STACKED I-BEAM TRACES", "Aligned top/bottom traces stiffen bend 2.1x", "2.1x STIFF"),
        ("03", "PLATED VIA IN BEND ZONE", "Rigid copper barrel < 1.27 mm IPC keepout", "< 400 CYC"),
    ]
    btn_centers = []
    for i, (num, tit, dsc, bdg) in enumerate(cards):
        by0 = 1396 + i * 86
        by1 = by0 + 74
        on = (i == idx)
        d.rounded_rectangle((68, by0, W - 68, by1), radius=12,
                            fill=(46, 16, 24) if on else (14, 19, 28),
                            outline=RED if on else (38, 52, 72), width=2 if on else 1)
        d.rounded_rectangle((80, by0 + 12, 130, by1 - 12), radius=8, fill=RED if on else (28, 38, 56))
        draw_center_text(d, 105, by0 + 23, num, F(MONO_B, 21), WHITE if on else SLATE)
        d.text((148, by0 + 10), tit, font=F(FONT_B, 23), fill=WHITE if on else SLATE)
        d.text((148, by0 + 40), dsc, font=F(FONT_M, 18), fill=AMBER if on else DIM)
        draw_pill(d, W - 242, by0 + 19, bdg, bg=RED if on else (28, 38, 56), fg=WHITE if on else SLATE, font=F(MONO_B, 17), pad_x=12, pad_y=5)
        btn_centers.append((720, (by0 + by1) // 2))

    # Animated lab pointer clicking each specimen cleanly
    if tl < 13.7:
        cx, cy = btn_centers[0]
        cp = math.exp(-((tl - 1.5) / 0.30) ** 2)
    elif tl < 24.7:
        u_m = smoothstep(13.0, 14.5, tl)
        cx = lerp(btn_centers[0][0], btn_centers[1][0], u_m)
        cy = lerp(btn_centers[0][1], btn_centers[1][1], u_m)
        cp = math.exp(-((tl - 15.2) / 0.30) ** 2)
    else:
        u_m = smoothstep(24.0, 25.5, tl)
        cx = lerp(btn_centers[1][0], btn_centers[2][0], u_m)
        cy = lerp(btn_centers[1][1], btn_centers[2][1], u_m)
        cp = math.exp(-((tl - 26.2) / 0.30) ** 2)
    draw_cursor(d, cx, cy + 6, click_pulse=cp)
    return im


def render_world_act3(t: float) -> Image.Image:
    tl = t - T_A2_END  # 0 .. 38.0s
    c1, c2 = 13.7, 24.7
    th = 0.36
    if tl < c1 - th:
        return _render_trap_plate(0, tl, t)
    elif tl <= c1 + th:
        return blend_optical_pair(_render_trap_plate(0, tl, t), _render_trap_plate(1, tl, t), (tl - (c1 - th)) / (2 * th))
    elif tl < c2 - th:
        return _render_trap_plate(1, tl, t)
    elif tl <= c2 + th:
        return blend_optical_pair(_render_trap_plate(1, tl, t), _render_trap_plate(2, tl, t), (tl - (c2 - th)) / (2 * th))
    else:
        return _render_trap_plate(2, tl, t)


# ==============================================================================
# ACT 4 WORLD: PIXEL-ALIGNED REAL MACRO MORPH (2L -> 1L RA NA) + S-N + 2000x CALIPER
# ==============================================================================
def _render_act4_studio(tl: float, t: float) -> Image.Image:
    ra_u     = smoothstep(2.2, 4.0, tl)
    single_u = smoothstep(13.2, 15.6, tl)
    relax_u  = smoothstep(25.8, 28.6, tl)
    bend_r   = lerp(3.0, 5.0, relax_u)

    t_um, rt, eps_pct, lim_pct, df, cycles = compute_flex_metrics(bend_r, single_u, 0.0, ra_u, 0.0, 0.0)
    passed = (eps_pct <= lim_pct and cycles >= 100_000)

    # PIXEL-LOCKED REAL HARDWARE TRANSFORMATION ON THE EXACT SAME STAINLESS MANDREL!!
    # As Step 2 activates (single_u: 0 -> 1), a glowing emerald optical laser sweeps smoothly across
    # the EXACT SAME studio macro photo, replacing the thick 2L flex (rf_s2_macro_2l_bend.png) with
    # the sleek ultra-thin 1L 0.5 oz Neutral-Axis flex (rf_s4_macro_1l_ra_clean.png)!
    zoom = lerp(1.06, 1.01, relax_u)
    im_2l = fit_cover(_G["s2_2l"], W, H, zoom=zoom)
    im_1l = fit_cover(_G["s4_1l"], W, H, zoom=zoom)

    if single_u <= 0.001:
        im = add_photoelastic_dic_overlay(im_2l, 0.65 * (1.0 - 0.35 * ra_u), t, mode="2l_bend")
    elif single_u >= 0.999:
        im = add_photoelastic_dic_overlay(im_1l, 0.72, t, mode="1l_clean")
    else:
        # Glowing emerald horizontal optical laser wipe transforming 2L -> 1L in real time!
        sweep_x = int(lerp(80, W - 80, single_u))
        a2 = np.asarray(add_photoelastic_dic_overlay(im_2l, 0.55, t, mode="2l_bend"), dtype=np.float32)
        a1 = np.asarray(add_photoelastic_dic_overlay(im_1l, 0.72, t, mode="1l_clean"), dtype=np.float32)
        m = np.clip((sweep_x - _G["xx"]) / 28.0 + 0.5, 0.0, 1.0)[:, :, None]
        mix = a2 * (1.0 - m) + a1 * m
        laser = np.exp(-((_G["xx"] - sweep_x) / 7.5) ** 2)[:, :, None]
        mix += laser * np.array([48.0, 245.0, 175.0], dtype=np.float32)[None, None, :] * 1.1
        im = Image.fromarray(np.clip(mix, 0, 255).astype(np.uint8))

    # Real 2000x Circular Optical Microscope Grain Lens Inset (bottom-right of hero macro zone, x=806..1030, y=975..1199)
    lens_arr = _G["lens_ed"] * (1.0 - ra_u) + _G["lens_ra"] * ra_u
    lens_im = Image.fromarray(np.clip(lens_arr, 0, 255).astype(np.uint8))
    im.paste(lens_im, (806, 985), _G["lens_mask"])
    d = ImageDraw.Draw(im)
    lc = GREEN if ra_u > 0.5 else RED
    d.ellipse((804, 983, 1032, 1211), outline=lc, width=3)
    draw_center_text(d, 918, 956, "2000x RA GRAINS" if ra_u > 0.5 else "2000x ED GRAINS", F(MONO_B, 17), lc)
    draw_center_text(d, 918, 1218, "HORIZONTAL · Df=0.35" if ra_u > 0.5 else "VERTICAL · Df=0.10", F(MONO_M, 15), SLATE)

    # Top Interactive 3-Step Frosted-Glass Optimizer Bar (y=264..456)
    im = draw_glass(im, (40, 264, W - 40, 456), fill=GLASS_BG, outline=(46, 234, 156, 185) if passed else GLASS_BD, radius=16, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 280), "IPC-2223 DYNAMIC FLEX OPTIMIZER", font=F(MONO_B, 19), fill=CYAN)
    st_p = "PASS >1M CYC!" if passed else ("15x BOOST (RA)" if ra_u > 0.5 else "BASELINE FAIL")
    draw_pill(d, 774, 274, st_p, bg=GREEN if passed else (GOLD if ra_u > 0.5 else RED), fg=(8, 12, 18), font=F(MONO_B, 18), pad_x=13, pad_y=5)

    steps = [
        ("STEP 1", "ED -> RA FOIL", "Df: 0.10->0.35", ra_u > 0.5),
        ("STEP 2", "1L 0.5oz NA", "eps: 3.3->0.29%", single_u > 0.5),
        ("STEP 3", "R=5mm + KEEP", "Via >=1.27 mm", relax_u > 0.5),
    ]
    sw = (W - 136 - 24) // 3
    step_centers = []
    for i, (st, nm, sub, on) in enumerate(steps):
        bx = 68 + i * (sw + 12)
        d.rounded_rectangle((bx, 322, bx + sw, 438), radius=12,
                            fill=(14, 38, 30) if on else (14, 19, 28),
                            outline=GREEN if on else (42, 58, 80), width=2 if on else 1)
        draw_center_text(d, bx + sw // 2, 334, st, F(MONO_B, 16), GREEN if on else SLATE)
        draw_center_text(d, bx + sw // 2, 362, nm, F(FONT_B, 23), WHITE if on else SLATE)
        draw_center_text(d, bx + sw // 2, 398, sub, F(MONO_M, 17), CYAN if on else DIM)
        step_centers.append((bx + sw // 2, 384))

    # Macro Callout Badge (physically honest during mid-sweep transition!)
    if single_u >= 0.95:
        draw_pill(d, 56, 520, f"1L 0.5oz ON NEUTRAL AXIS · {eps_pct:.2f}% <= 0.30%", bg=GREEN, fg=(8, 12, 18), font=F(MONO_B, 19), pad_x=14, pad_y=6)
    elif single_u > 0.05:
        draw_pill(d, 56, 520, f"MORPHING TO 1L NEUTRAL AXIS · {eps_pct:.2f}%", bg=CYAN, fg=(8, 12, 18), font=F(MONO_B, 19), pad_x=14, pad_y=6)
    elif ra_u > 0.5:
        draw_pill(d, 56, 520, "RA LAMINAR FOIL ACTIVE · 15x LIFE!", bg=GOLD, fg=(8, 12, 18), font=F(MONO_B, 19), pad_x=14, pad_y=6)

    # Bottom Live Log-Log Coffin-Manson S-N Fatigue Curve Glass Card (y=1295..1670)
    im = draw_glass(im, (40, 1295, W - 40, 1670), fill=GLASS_BG, outline=GLASS_BD, radius=18, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 1314), "COFFIN-MANSON S-N FATIGUE CURVE (IPC-2223)", font=F(MONO_B, 19), fill=CYAN)

    px0, py0, px1, py1 = 68, 1348, 676, 1646
    d.rounded_rectangle((px0, py0, px1, py1), radius=10, fill=(6, 10, 16), outline=(38, 54, 76), width=1)

    def sn_xy(n_cyc: float, e_pct: float):
        lx = clamp((math.log10(max(100.0, n_cyc)) - 2.5) / 4.0, 0.0, 1.0)
        ly = clamp((math.log10(max(0.08, e_pct)) - (-1.0)) / 1.85, 0.0, 1.0)
        return int(lerp(px0 + 46, px1 - 22, lx)), int(lerp(py1 - 32, py0 + 22, ly))

    for dec, lbl in [(3, "1k"), (4, "10k"), (5, "100k"), (6, "1M")]:
        gx, _ = sn_xy(10 ** dec, 1.0)
        d.line((gx, py0 + 16, gx, py1 - 30), fill=(20, 30, 46), width=1)
        draw_center_text(d, gx, py1 - 24, lbl, F(MONO_M, 15), SLATE)
    for ev, lbl in [(0.15, "0.15%"), (0.30, "0.3%"), (1.0, "1.0%"), (3.0, "3.0%")]:
        _, gy = sn_xy(1000.0, ev)
        d.line((px0 + 44, gy, px1 - 14, gy), fill=(20, 30, 46), width=1)
        d.text((px0 + 5, gy - 8), lbl, font=F(MONO_M, 13), fill=SLATE)

    sx_100k, sy_030 = sn_xy(100_000, 0.30)
    d.rectangle((sx_100k, sy_030, px1 - 14, py1 - 32), fill=(14, 44, 34))
    d.text((sx_100k + 10, py1 - 62), "SAFE >100k", font=F(MONO_B, 15), fill=GREEN)

    ed_pts, ra_pts = [], []
    for k in range(50):
        nc = 10 ** lerp(2.7, 6.4, k / 49.0)
        e_ed = 3.3 * ((4180.0 / nc) ** (1.0 / 3.44))
        e_ra = 3.3 * ((4180.0 / nc) ** (1.0 / 3.44)) * ((0.35 / 0.10) ** (2.15 / 3.44))
        if 0.10 <= e_ed <= 6.5:
            ed_pts.append(sn_xy(nc, e_ed))
        if 0.10 <= e_ra <= 6.5:
            ra_pts.append(sn_xy(nc, e_ra))
    if len(ed_pts) >= 2:
        d.line(ed_pts, fill=RED, width=3)
    if len(ra_pts) >= 2:
        d.line(ra_pts, fill=GREEN, width=4)
    d.text((px0 + 58, py0 + 124), "ED FOIL", font=F(MONO_B, 15), fill=RED)
    d.text((px0 + 362, py0 + 22), "RA FOIL (15x LIFE)", font=F(MONO_B, 15), fill=GREEN)

    ox, oy = sn_xy(cycles, eps_pct)
    dc = GREEN if passed else (GOLD if ra_u > 0.5 else RED)
    d.ellipse((ox - 13, oy - 13, ox + 13, oy + 13), outline=dc, width=3)
    d.ellipse((ox - 7, oy - 7, ox + 7, oy + 7), fill=WHITE, outline=dc, width=2)

    # Right Live Telemetry Stack
    stats = [
        ("COPPER", "RA 0.5oz" if single_u > 0.5 else ("RA 1oz" if ra_u > 0.5 else "ED 1oz"), GREEN if ra_u > 0.5 else RED),
        ("STACKUP", f"1L ({int(t_um)} um)" if single_u > 0.5 else f"2L ({int(t_um)} um)", CYAN if single_u > 0.5 else AMBER),
        ("STRAIN", f"{eps_pct:.2f}%", GREEN if eps_pct <= lim_pct else RED),
        ("IPC LIMIT", f"<= {lim_pct:.2f}%", GREEN),
        ("LIFE", fmt_cycles(cycles), GREEN if passed else (GOLD if ra_u > 0.5 else RED)),
    ]
    for i, (k, v, c) in enumerate(stats):
        ry = 1358 + i * 56
        d.text((704, ry), k, font=F(MONO_M, 16), fill=SLATE)
        d.text((834, ry), v, font=F(MONO_B, 19), fill=c)
        if i < len(stats) - 1:
            d.line((704, ry + 36, W - 68, ry + 36), fill=(26, 36, 52), width=1)

    # Animated lab cursor clicking Step 1 -> Step 2 -> Step 3 cleanly below subtext
    if tl < 11.5:
        cx, cy = step_centers[0]
        draw_cursor(d, cx + 82, cy + 36, click_pulse=math.exp(-((tl - 2.2) / 0.32) ** 2))
    elif tl < 23.5:
        um = smoothstep(11.8, 13.0, tl)
        draw_cursor(d, lerp(step_centers[0][0], step_centers[1][0], um) + 82,
                    lerp(step_centers[0][1], step_centers[1][1], um) + 36,
                    click_pulse=math.exp(-((tl - 13.2) / 0.32) ** 2))
    elif tl < 34.0:
        um = smoothstep(24.4, 25.6, tl)
        draw_cursor(d, lerp(step_centers[1][0], step_centers[2][0], um) + 82,
                    lerp(step_centers[1][1], step_centers[2][1], um) + 36,
                    click_pulse=math.exp(-((tl - 25.8) / 0.32) ** 2))
    return im


def _render_act4_caliper(tl: float, t: float) -> Image.Image:
    t_sw = tl - 39.0
    split_x = int(clamp(0.50 + 0.33 * math.sin(t_sw * 0.90 - 0.50), 0.15, 0.85) * W)
    ed_bg = fit_cover(_G["ed"], W, H, zoom=1.04)
    ra_bg = fit_cover(_G["ra"], W, H, zoom=1.04)
    im = ed_bg.copy()
    im.paste(ra_bg.crop((split_x, 0, W, H)), (split_x, 0))

    d = ImageDraw.Draw(im)
    d.line((split_x, 270, split_x, 1660), fill=CYAN, width=4)
    d.rounded_rectangle((split_x - 22, 932, split_x + 22, 1016), radius=12, fill=CYAN, outline=WHITE, width=2)
    draw_center_text(d, split_x, 959, "<|>", F(MONO_B, 20), (8, 12, 18))

    im = draw_glass(im, (40, 274, 496, 418), fill=(26, 10, 14, 200), outline=(255, 76, 94, 195), radius=14, width=1)
    im = draw_glass(im, (584, 274, W - 40, 418), fill=(10, 26, 20, 200), outline=(46, 234, 156, 195), radius=14, width=1)
    d = ImageDraw.Draw(im)
    d.text((64, 290), "1 oz ED COPPER (FAIL)", font=F(MONO_B, 21), fill=RED)
    d.text((64, 326), "Vertical columnar grains", font=F(FONT_M, 20), fill=WHITE)
    d.text((64, 360), "Df=0.10 · Snaps @ 4,180", font=F(MONO_B, 19), fill=AMBER)

    d.text((608, 290), "0.5 oz RA COPPER (PASS)", font=F(MONO_B, 21), fill=GREEN)
    d.text((608, 326), "Horizontal laminar grains", font=F(FONT_M, 20), fill=WHITE)
    d.text((608, 360), "Df=0.35 · >1,000,000 cyc!", font=F(MONO_B, 19), fill=CYAN)

    im = draw_glass(im, (40, 1485, W - 40, 1664), fill=GLASS_BG, outline=(46, 234, 156, 185), radius=16, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 1506), "IPC-4562 WROUGHT RA vs ELECTRODEPOSITED METALLURGY", font=F(MONO_B, 20), fill=CYAN)
    d.text((68, 1546), "Horizontal slip planes deflect fatigue cracks instead of tearing vertically", font=F(FONT_M, 23), fill=WHITE)
    d.text((68, 1592), "VERIFIED GAIN: 240x CYCLE ENDURANCE (4,180 -> >1,000,000)", font=F(MONO_B, 23), fill=GREEN)
    return im


def render_world_act4(t: float) -> Image.Image:
    tl = t - T_A3_END  # 0 .. 51.8s
    t_sub = 38.6
    if tl < t_sub - TRANS_HALF:
        return _render_act4_studio(tl, t)
    elif tl > t_sub + TRANS_HALF:
        return _render_act4_caliper(tl, t)
    else:
        u = (tl - (t_sub - TRANS_HALF)) / (2.0 * TRANS_HALF)
        return blend_optical_pair(_render_act4_studio(tl, t), _render_act4_caliper(tl, t), u)


# ==============================================================================
# ACT 5 WORLD: HERO RIGID-FLEX + GLASS-SHEEN RULE CARD + GOLDEN SONAR OUTRO
# ==============================================================================
def render_world_act5(t: float) -> Image.Image:
    tl = t - T_A4_END  # 0 .. 19.40s
    if tl >= 16.20:
        uo = clamp((tl - 16.20) / 3.20)
        fade = 1.0 - smoothstep(0.76, 1.0, uo)
        arr = np.zeros((H, W, 3), dtype=np.float32)
        arr[:, :, 0], arr[:, :, 1], arr[:, :, 2] = BG_DARK
        r = np.sqrt((_G["xx"] - W * 0.5) ** 2 + (_G["yy"] - H * 0.46) ** 2)
        ring1 = np.exp(-((r - (80.0 + 480.0 * uo)) / 9.0) ** 2) * (1.0 - uo)
        ring2 = np.exp(-((r - (30.0 + 310.0 * uo)) / 6.5) ** 2) * (1.0 - uo * 0.8)
        # Anamorphic horizontal golden flare
        flare = np.exp(-((_G["yy"] - H * 0.46) / 6.0) ** 2) * np.exp(-((_G["xx"] - W * 0.5) / 390.0) ** 2) * (1.0 - 0.5 * uo)
        glow = np.exp(-(r / 270.0) ** 2) * 0.45
        arr[:, :, 0] += (248.0 * (ring1 + 0.7 * ring2 + 0.85 * flare) + 84.0 * glow)
        arr[:, :, 1] += (196.0 * (ring1 + 0.7 * ring2 + 0.70 * flare) + 64.0 * glow)
        arr[:, :, 2] += (72.0 * (ring1 + 0.7 * ring2 + 0.35 * flare) + 32.0 * glow)
        arr *= fade
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(im)
        cw = tuple(int(v * fade) for v in WHITE)
        cg = tuple(int(v * fade) for v in GOLD)
        cs = tuple(int(v * fade) for v in SLATE)
        draw_center_text(d, W // 2, 810, "SMTINSIDER", F(FONT_B, 86), cg)
        draw_center_text(d, W // 2, 926, "HARDWARE ENGINEERING PHYSICS", F(MONO_B, 28), cw)
        draw_center_text(d, W // 2, 984, "IPC-2223E · IPC-6013E · PCB DESIGN LAB", F(MONO_M, 22), cs)
        return im

    uh = clamp(tl / 16.20)
    im = fit_cover(_G["s5"], W, H, zoom=1.02 + 0.06 * uh, dy=15.0 * uh)

    # Diagonal glass-sheen sweep across frosted IPC-2223 Rule Card!
    sheen_u = ((tl * 0.28) % 1.4) - 0.2
    im = draw_glass(im, (40, 290, W - 40, 866), fill=(10, 14, 22, 206), outline=(248, 196, 72, 210), radius=20, width=1, sheen_u=sheen_u)
    d = ImageDraw.Draw(im)
    d.text((70, 314), "IPC-2223E / IPC-6013E DYNAMIC FLEX CHECKLIST", font=F(MONO_B, 21), fill=GOLD)
    d.line((70, 352, W - 70, 352), fill=(58, 76, 104), width=1)

    rules = [
        ("01", "ROLLED-ANNEALED (RA) FOIL", "Horizontal laminar grains (Df=0.35) — never ED in dynamic bends", 0.4),
        ("02", "1-LAYER 0.5 oz (18 um) ADHESIVELESS", "Center copper dead-on the zero-strain Neutral Axis", 3.6),
        ("03", "BEND RATIO R/t >= 100x (STRAIN <=0.3%)", "1L: >=100x · 2L: >=150x · Rigid-Flex transition: >=2.54 mm", 7.2),
        ("04", "STAGGER 2L + TEARDROPS + VIA KEEPOUT", "No I-beam stacking; keep plated vias >=1.27 mm from bend", 10.6),
    ]
    for i, (num, head, desc, ton) in enumerate(rules):
        ry = 374 + i * 116
        lit = smoothstep(ton, ton + 0.6, tl)
        d.rounded_rectangle((68, ry, W - 68, ry + 98), radius=12,
                            fill=(14, 34, 28) if lit > 0.5 else (12, 17, 26),
                            outline=GREEN if lit > 0.5 else (40, 54, 76), width=2 if lit > 0.5 else 1)
        d.rounded_rectangle((82, ry + 18, 138, ry + 80), radius=9, fill=GOLD if lit > 0.5 else (32, 44, 64))
        draw_center_text(d, 110, ry + 34, num, F(MONO_B, 23), (8, 12, 18) if lit > 0.5 else SLATE)
        d.text((158, ry + 15), head, font=F(FONT_B, 24), fill=WHITE if lit > 0.5 else SLATE)
        d.text((158, ry + 53), desc, font=F(FONT_M, 19), fill=CYAN if lit > 0.5 else DIM)
    return im


# ==============================================================================
# MASTER FRAME DISPATCHER (DUAL-SCENE OPTICAL TRANSITIONS + PRO VFX + CHROME)
# ==============================================================================
def get_chrome_meta(t: float):
    if t < T_A1_END:
        snapped = (t >= 13.6)
        if t < 8.5:
            c1, c2 = "2-Layer 1 oz Kapton flex @ R = 3.0 mm", "Passes 12x static spec — fails dynamic hinge test!"
        elif t < 16.5:
            c1, c2 = "Cycle 4,180: outer copper trace snaps open", "4-wire Kelvin resistance rockets from 120 mOhm to OPEN"
        else:
            c1, c2 = "Why did a thick 1 oz flex break so fast?", "Inside the bend, outer copper is stretching 20x too far"
        return "ACT 01 · HINGE LIFE TEST", "DEAD AT 4,180 CYCLES", "Why a passing 2-Layer Kapton flex snaps open in weeks", c1, c2, (RED if snapped else GOLD)
    elif t < T_A2_END:
        tl = t - T_A1_END
        if tl < 15.0:
            c1, c2 = "Outer copper stretches in tension; inner copper compresses", "Only the exact geometric center (Neutral Axis) sees 0% strain"
        elif tl < 29.5:
            c1, c2 = "At R = 3.0 mm, outer 1 oz copper absorbs 3.3% strain", "Over 20x above the 0.15% IPC-2223 dynamic ED limit!"
        else:
            c1, c2 = "ED copper grows in vertical columnar crystal grains", "Cyclic tension rips down grain boundaries like perforated paper"
        return "ACT 02 · BEAM MECHANICS", "NEUTRAL AXIS PHYSICS", "Real macro cross-section & 2000x ED metallography", c1, c2, (RED if tl > 29.5 else CYAN)
    elif t < T_A3_END:
        tl = t - T_A2_END
        if tl < 13.7:
            c1, c2 = "Trap #1: 'Make the copper thicker for strength!'", "2 oz Cu raises outer strain to 4.8% — cuts life to 1,150 cycles!"
        elif tl < 24.7:
            c1, c2 = "Trap #2: Stacking top & bottom traces directly aligned", "Creates a rigid copper I-beam that accelerates fatigue cracking"
        else:
            c1, c2 = "Trap #3: Placing a plated via inside the bend zone", "Rigid barrel acts like a knife-edge — snaps under 400 cycles!"
        return "ACT 03 · 3 ROOKIE TRAPS", "WHAT MAKES IT WORSE", "Real failure-analysis microsections of 3 fatal flex mistakes", c1, c2, RED
    elif t < T_A4_END:
        tl = t - T_A3_END
        if tl < 13.0:
            c1, c2 = "Step 1: Switch ED -> Rolled-Annealed (RA) copper foil", "Horizontal laminar grains raise ductility 3.5x -> 15x cycle life!"
        elif tl < 25.5:
            c1, c2 = "Step 2: 1-Layer adhesiveless 0.5 oz (18 um) on Neutral Axis", "Strain drops 3.3% -> 0.29% -> over 1,000,000 dynamic cycles!"
        elif tl < 38.6:
            c1, c2 = "Step 3: Relax R, stagger 2L traces, teardrops & via >= 1.27 mm", "IPC-2223E dynamic flex compliance locked in green!"
        else:
            c1, c2 = "Look at the etched 2000x cross-section side by side:", "Vertical ED grains tear open — horizontal RA grains bend 1M+ times"
        tag = "ACT 04 · 2000x METALLOGRAPHY" if tl >= 38.6 else "ACT 04 · IPC-2223 FIX STUDIO"
        tit = "ED vs RA CRYSTAL GRAINS" if tl >= 38.6 else "ENGINEER FOR 1M+ CYCLES"
        sub = "Why Rolled-Annealed foil survives > 1,000,000 dynamic bends" if tl >= 38.6 else "Live hardware transform: 2L thick ED -> 1L 0.5 oz RA Neutral Axis"
        return tag, tit, sub, c1, c2, (GREEN if tl >= 13.2 else CYAN)
    else:
        return ("ACT 05 · IPC-2223 CHECKLIST", "THE DYNAMIC FLEX RULE",
                "Four non-negotiable numbers for 1,000,000-cycle reliability",
                "RA foil · 0.5 oz on the Neutral Axis · R/t >= 100x · Vias out",
                "Save this checklist before your next hinge goes to prototype!", GOLD)


def _render_act_world(idx: int, t: float) -> Image.Image:
    if idx == 0:
        return render_world_act1(t)
    elif idx == 1:
        return render_world_act2(t)
    elif idx == 2:
        return render_world_act3(t)
    elif idx == 3:
        return render_world_act4(t)
    return render_world_act5(t)


def render_frame_at_time(t: float) -> Image.Image:
    # Determine current act & check if inside any mandatory 0.84s dual-scene optical focus-rack!
    world = None
    for i, ct in enumerate(ACT_CUTS):
        if ct - TRANS_HALF <= t <= ct + TRANS_HALF:
            u = (t - (ct - TRANS_HALF)) / (2.0 * TRANS_HALF)
            world = blend_optical_pair(_render_act_world(i, t), _render_act_world(i + 1, t), u)
            break
    if world is None:
        idx = 0 if t < T_A1_END else (1 if t < T_A2_END else (2 if t < T_A3_END else (3 if t < T_A4_END else 4)))
        world = _render_act_world(idx, t)

    # Impact micro-shake + subtle optical chromatic aberration on failure climaxes
    shake = 0.0
    ca = 0.0
    if 13.55 <= t <= 14.20:
        ev = math.exp(-((t - 13.66) / 0.16) ** 2)
        shake, ca = 5.5 * ev, 2.8 * ev
    elif 57.0 <= t <= 57.6:
        ev = math.exp(-((t - 57.2) / 0.16) ** 2)
        shake, ca = 3.5 * ev, 2.0 * ev

    # Cinema PRO VFX pass (multi-scale bloom + bokeh + scrim + impact CA)
    out = apply_cinema_pro_vfx(world, t, shake_amp=shake, ca_px=ca, bloom_str=0.22)

    # Global Chrome Separation pass (100% steady across all optical dissolves!)
    act_tag, title, subtitle, cap1, cap2, accent = get_chrome_meta(t)
    return composite_global_chrome(out, t, act_tag, title, subtitle, cap1, cap2, accent)


# ==============================================================================
# BROADCAST AUDIO MIXER (voice-00 + CINEMA SCORE + OPTICAL WHOOSHES + EBU R128)
# ==============================================================================
def build_audio_master(out_wav: Path):
    sr = 48000
    n_tot = int(round(TOTAL_DUR * sr))
    mix_L = np.zeros(n_tot, dtype=np.float64)
    mix_R = np.zeros(n_tot, dtype=np.float64)
    vo_env = np.zeros(n_tot, dtype=np.float64)

    for fname, t0 in VO_STEMS:
        p = AUDIO_DIR / fname
        with wave.open(str(p), "rb") as w:
            fs, nf = w.getframerate(), w.getnframes()
            raw = np.frombuffer(w.readframes(nf), dtype=np.int16).astype(np.float64) / 32768.0
        if fs != sr:
            n_new = int(round(len(raw) * sr / fs))
            raw = np.interp(np.linspace(0, len(raw) - 1, n_new), np.arange(len(raw)), raw)
        rms = math.sqrt(float(np.mean(raw * raw)) + 1e-12)
        raw = raw * (0.19 / rms)
        i0 = int(round(t0 * sr))
        i1 = min(n_tot, i0 + len(raw))
        seg = raw[: i1 - i0]
        mix_L[i0:i1] += seg
        mix_R[i0:i1] += seg
        vo_env[i0:i1] = np.maximum(vo_env[i0:i1], np.abs(seg))

    win = int(0.18 * sr)
    duck = np.clip(np.convolve(vo_env, np.ones(win) / win, mode="same") * 8.0, 0.0, 1.0)

    t_arr = np.arange(n_tot, dtype=np.float64) / sr
    f_3rd = np.where(t_arr < T_A3_END, 174.61, 185.00)
    pad = (0.55 * np.sin(2 * np.pi * 73.42 * t_arr) +
           0.30 * np.sin(2 * np.pi * 110.0 * t_arr + 0.4) +
           0.18 * np.sin(2 * np.pi * f_3rd * t_arr) * (0.55 + 0.45 * np.sin(2 * np.pi * 0.25 * t_arr)))
    beat = np.exp(-((t_arr % 0.5) / 0.035)) * np.sin(2 * np.pi * 440.0 * t_arr) * 0.075
    fade_io = np.clip(t_arr / 1.5, 0.0, 1.0) * np.clip((TOTAL_DUR - t_arr) / 2.2, 0.0, 1.0)
    mg = (0.048 - 0.026 * duck) * fade_io
    mix_L += (pad * 0.95 + beat) * mg
    mix_R += (pad * 1.05 - beat * 0.85) * mg

    rng = np.random.default_rng(1802)

    def add_sfx(t_s: float, kind: str):
        i0 = int(round(t_s * sr))
        if kind == "whoosh":
            dur = int(0.84 * sr)
            ts = np.arange(dur) / sr
            env = np.maximum(0.0, np.sin(np.pi * ts / 0.84)) ** 1.6
            ns = rng.normal(0, 1.0, dur)
            # Soft lowpass smoothing for smooth optical lens whoosh
            k = np.ones(48) / 48.0
            sig = np.convolve(ns, k, mode="same") * env * 0.26
        elif kind == "click":
            dur = int(0.055 * sr)
            ts = np.arange(dur) / sr
            sig = np.exp(-ts / 0.009) * (0.7 * np.sin(2 * np.pi * 1650 * ts) + 0.4 * np.sin(2 * np.pi * 3200 * ts)) * 0.20
        elif kind == "snap":
            dur = int(0.32 * sr)
            ts = np.arange(dur) / sr
            sig = (np.exp(-ts / 0.015) * rng.normal(0, 1.0, dur) * 0.52 +
                   np.exp(-ts / 0.11) * np.sin(2 * np.pi * 68 * ts) * 0.80) * 0.30
        elif kind == "laser":
            dur = int(1.80 * sr)
            ts = np.arange(dur) / sr
            env = np.maximum(0.0, np.sin(np.pi * ts / 1.80))
            sig = env * (0.5 * np.sin(2 * np.pi * (420 + 260 * ts) * ts) + 0.3 * np.sin(2 * np.pi * 1174 * ts)) * 0.14
        elif kind == "sonar":
            dur = int(1.70 * sr)
            ts = np.arange(dur) / sr
            sig = np.exp(-ts / 0.58) * (0.65 * np.sin(2 * np.pi * 587.33 * ts) + 0.35 * np.sin(2 * np.pi * 1174.66 * ts)) * 0.18
        else:
            return
        i1 = min(n_tot, i0 + len(sig))
        if i1 > i0:
            mix_L[i0:i1] += sig[: i1 - i0]
            mix_R[i0:i1] += sig[: i1 - i0]

    # Smooth optical whooshes locked to EVERY dual-scene focus-rack transition!
    for ct in ACT_CUTS:
        add_sfx(ct - TRANS_HALF, "whoosh")
    add_sfx(T_A1_END + 29.5 - TRANS_HALF, "whoosh")
    add_sfx(T_A3_END + 38.6 - TRANS_HALF, "whoosh")

    # Domain-authentic physical micro-SFX
    add_sfx(13.60, "snap")
    add_sfx(T_A1_END + 2.00, "click")
    add_sfx(T_A1_END + 30.40, "snap")
    add_sfx(T_A2_END + 1.50, "click")
    add_sfx(T_A2_END + 15.20, "click")
    add_sfx(T_A2_END + 26.20, "click")
    add_sfx(T_A3_END + 2.20, "click")
    add_sfx(T_A3_END + 13.20, "laser")
    add_sfx(T_A3_END + 25.80, "click")
    add_sfx(T_A4_END + 16.25, "sonar")

    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    raw_wav = BUILD_DIR / "audio_raw_v2.wav"
    peak = max(float(np.max(np.abs(mix_L))), float(np.max(np.abs(mix_R))), 1e-6)
    sc = min(1.0, 0.88 / peak)
    inter = np.empty((n_tot, 2), dtype=np.int16)
    inter[:, 0] = np.clip(mix_L * sc * 32767.0, -32767, 32767).astype(np.int16)
    inter[:, 1] = np.clip(mix_R * sc * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(str(raw_wav), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(inter.tobytes())

    p1 = subprocess.run(
        [FFMPEG_BIN, "-hide_banner", "-y", "-i", str(raw_wav),
         "-af", "loudnorm=I=-14.0:TP=-2.0:LRA=7.0:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    j = json.loads(re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.S).group(0))
    af = (f"loudnorm=I=-14.0:TP=-2.0:LRA=7.0:linear=true"
          f":measured_I={j['input_i']}:measured_LRA={j['input_lra']}"
          f":measured_TP={j['input_tp']}:measured_thresh={j['input_thresh']}"
          f":offset={j['target_offset']},alimiter=limit=0.79:attack=0.5:release=50:level=disabled")
    subprocess.run(
        [FFMPEG_BIN, "-hide_banner", "-y", "-i", str(raw_wav), "-af", af, "-ar", "48000", "-c:a", "pcm_s16le", str(out_wav)],
        capture_output=True, check=True,
    )


# ==============================================================================
# MULTIPROCESSING ENGINE & PREVIEW QA
# ==============================================================================
_G = {}


def _init_worker():
    _G["s1"]       = Image.open(SCENE_DIR / "rf_s1_rigidflex_hinge.png").convert("RGB")
    _G["s2_2l"]    = Image.open(SCENE_DIR / "rf_s2_macro_2l_bend.png").convert("RGB")
    _G["s3_2oz"]   = Image.open(SCENE_DIR / "rf_s3_trap1_2oz_thick.png").convert("RGB")
    _G["s3_ibeam"] = Image.open(SCENE_DIR / "rf_s3_trap2_ibeam_macro.png").convert("RGB")
    _G["s3_via"]   = Image.open(SCENE_DIR / "rf_s3_trap3_via_crack.png").convert("RGB")
    _G["s4_1l"]    = Image.open(SCENE_DIR / "rf_s4_macro_1l_ra_clean.png").convert("RGB")
    _G["ed"]       = Image.open(SCENE_DIR / "rf_s4_sem_ed_cracked.png").convert("RGB")
    _G["ra"]       = Image.open(SCENE_DIR / "rf_s4_sem_ra_intact.png").convert("RGB")
    _G["s5"]       = Image.open(SCENE_DIR / "rf_s5_hero_rigidflex.png").convert("RGB")

    # Precompute circular 2000x optical microscope lens patches + masks
    ed_r = _G["ed"].resize((W, H), Image.Resampling.LANCZOS)
    ra_r = _G["ra"].resize((W, H), Image.Resampling.LANCZOS)
    _G["lens_ed"] = np.asarray(ed_r.crop((280, 740, 800, 1260)).resize((224, 224), Image.Resampling.LANCZOS), dtype=np.float32)
    _G["lens_ra"] = np.asarray(ra_r.crop((280, 740, 800, 1260)).resize((224, 224), Image.Resampling.LANCZOS), dtype=np.float32)
    lm = Image.new("L", (224, 224), 0)
    ImageDraw.Draw(lm).ellipse((0, 0, 223, 223), fill=255)
    _G["lens_mask"] = lm

    # Precompute pixel grids, top/bottom cinema vignette scrim & subtle cleanroom bokeh field
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    _G["yy"], _G["xx"] = yy, xx
    top_s = np.clip((330.0 - yy) / 330.0, 0.0, 1.0) * 0.72
    bot_s = np.clip((yy - 1660.0) / 260.0, 0.0, 1.0) * 0.68
    _G["scrim_mul"] = (1.0 - np.maximum(top_s, bot_s))[:, :, None]

    # Subtle ambient cleanroom optical bokeh particles in shadow zones
    rng = np.random.default_rng(1818)
    bk = np.zeros((H, W, 3), dtype=np.float32)
    for _ in range(18):
        bx = rng.uniform(60, W - 60)
        by = rng.uniform(220, H - 220)
        br = rng.uniform(14.0, 34.0)
        col = np.array([250.0, 185.0, 85.0] if rng.random() > 0.45 else [70.0, 200.0, 255.0], dtype=np.float32)
        g = np.exp(-(((xx - bx) ** 2 + (yy - by) ** 2) / (2.0 * br * br))) * rng.uniform(0.035, 0.065)
        bk += g[:, :, None] * col[None, None, :]
    _G["bokeh_base"] = bk


def _render_chunk(args):
    f0, f1 = args
    buf = bytearray()
    for fi in range(f0, f1):
        buf.extend(render_frame_at_time(fi / FPS).tobytes())
    return f0, bytes(buf)


def run_preview():
    _init_worker()
    out_dir = Path("/tmp/rf_v2_preview")
    out_dir.mkdir(parents=True, exist_ok=True)
    # 16 keyframes INCLUDING mid-transition optical focus-rack & live 2L->1L laser wipe!
    times = [
        4.0, 13.7, 26.8,          # Act 1 live -> SNAP w/ CA -> Mid Act1->Act2 Optical Focus-Rack!
        39.0, 56.3, 64.0,         # Act 2A real 2L macro + DIC -> Mid 2A->2B Focus-Rack -> Act 2B 2000x ED SEM!
        78.0, 92.5, 104.5,        # Act 3: Real 2oz metallograph -> Real I-Beam macro -> Real Via knee crack!
        116.5, 126.2, 130.5,      # Act 4A: Step 1 (RA) -> LIVE 2L->1L LASER MORPH! -> Sleek 1L Neutral Axis!
        142.0, 155.5,             # Act 4A Step 3 -> Act 4B 2000x ED vs RA Split-Caliper!
        173.5, 181.2,             # Act 5 Hero Rigid-Flex + Glass-Sheen Rule Card -> Golden Anamorphic Outro!
    ]
    t0 = time.time()
    frames = [render_frame_at_time(ts) for ts in times]
    dt = time.time() - t0
    tw, th = 360, 640
    for si in range(2):
        sheet = Image.new("RGB", (tw * 4, th * 2), (6, 8, 12))
        for j in range(8):
            idx = si * 8 + j
            thumb = frames[idx].resize((tw, th), Image.Resampling.LANCZOS)
            d = ImageDraw.Draw(thumb)
            d.rectangle((0, 0, 125, 30), fill=(0, 0, 0))
            d.text((8, 5), f"t={times[idx]:5.1f}s", font=F(MONO_B, 17), fill=GOLD)
            sheet.paste(thumb, ((j % 4) * tw, (j // 4) * th))
        sheet.save(out_dir / f"sheet_v2_part{si + 1}.jpg", quality=92)
    print(f"v2 Preview: 16 frames in {dt:.2f}s ({16.0/dt:.2f} fps single-core) -> /tmp/rf_v2_preview/sheet_v2_part1.jpg & part2.jpg")


def run_full_render():
    t0 = time.time()
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    master_wav = BUILD_DIR / "audio_master_v2_r128.wav"
    print("[1/3] Mixing broadcast audio v2 (voice-00 + score + optical whooshes + SFX + EBU R128)...")
    build_audio_master(master_wav)

    print(f"[2/3] Rendering {TOTAL_FRAMES} frames v2 (1080x1920 @ {FPS}fps, CRF 16) -> {OUT_MP4.name}...")
    cmd = [
        FFMPEG_BIN, "-hide_banner", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-i", "-",
        "-i", str(master_wav),
        "-c:v", "libx264", "-preset", "medium", "-crf", "16",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-c:a", "aac", "-aac_coder", "twoloop", "-aac_pns", "0", "-aac_is", "0", "-aac_tns", "0",
        "-b:a", "192k", "-ar", "48000",
        "-shortest",
        str(OUT_MP4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    workers = min(4, max(2, os.cpu_count() or 4))
    chunk_sz = 15
    chunks = [(i, min(TOTAL_FRAMES, i + chunk_sz)) for i in range(0, TOTAL_FRAMES, chunk_sz)]
    done = 0
    with mp.Pool(processes=workers, initializer=_init_worker) as pool:
        for f0, raw in pool.imap(_render_chunk, chunks):
            proc.stdin.write(raw)
            done += min(chunk_sz, TOTAL_FRAMES - f0)
            if done % 450 == 0 or done == TOTAL_FRAMES:
                el = time.time() - t0
                print(f"   {done:4d}/{TOTAL_FRAMES} ({100.0*done/TOTAL_FRAMES:5.1f}%) · {done/el:4.2f} fps · {el:5.1f}s")
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed with exit code {rc}")
    el = time.time() - t0
    print(f"[3/3] DONE v2! {OUT_MP4} ({OUT_MP4.stat().st_size / (1024*1024):.2f} MB) in {el:.1f}s ({TOTAL_FRAMES/el:.2f} fps)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    args = ap.parse_args()
    if args.preview:
        run_preview()
    else:
        run_full_render()
