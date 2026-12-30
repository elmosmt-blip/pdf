#!/usr/bin/env python3
"""
SMTInsider Reel #20 — SMT Stencil Area Ratio (IPC-7525B), Solder Paste Release & 3D SPI
========================================================================================
100% Photorealistic Cleanroom Macro, 500x/800x SEM, Industrial 2D X-Ray & Pixel-Locked 200x SPI
ZERO Cartoon! Cinema-Interactive v5.6 PRO VFX Broadcast Master (1080x1920 @ 30fps, 248.00s):
  - Verified directly against src/engine/calculators/ext_stencil_spi.js (IPC-7525B, J-STD-005, IPC-7095D).
  - Genuine 0.84s dual-scene optical focus-rack transitions (ZERO hard cuts across all acts/sub-acts).
  - Interactive 3D SPI defect histogram, live 80->150 um foil thickness scrubber on calibrated TE(AR) curve,
    3-specimen SEM/X-Ray failure console, pixel-locked laser-wipe 6x8 uBGA upgrade, 200x optical split-caliper,
    and frosted-glass IPC-7525B Rule Card + Golden Anamorphic Sonar Outro.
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

BASE_DIR = Path("/home/user/pdf/demos/reel_stencil_spi")
SCENE_DIR = BASE_DIR / "scenes"
AUDIO_DIR = BASE_DIR / "audio"
BUILD_DIR = BASE_DIR / "build"
OUT_MP4 = BASE_DIR / "SMTInsider_SMT_Stencil_Area_Ratio_3D_SPI_9x16.mp4"
FFMPEG_BIN = "/tmp/c2v-bin/ffmpeg"

W, H = 1080, 1920
FPS = 30
TOTAL_DUR = 248.00
TOTAL_FRAMES = int(round(TOTAL_DUR * FPS))  # 7,440 frames

# Exact 5-Act Timeline locked to voice-00 stems (29.70, 56.58, 52.31, 75.69, 25.59s)
T_A1_END = 30.60
T_A2_END = 88.20
T_A3_END = 141.60
T_A4_END = 218.40
ACT_CUTS = [T_A1_END, T_A2_END, T_A3_END, T_A4_END]
TRANS_HALF = 0.42  # Mandatory 0.84s dual-scene optical focus-rack transitions!

VO_STEMS = [
    ("vo_01_hook.wav",    0.30),
    ("vo_02_physics.wav", 30.90),
    ("vo_03_trap.wav",    88.50),
    ("vo_04_fix.wav",    141.90),
    ("vo_05_rule.wav",   218.70),
]

FONT_B = "/tmp/ttf/Inter-Bold.ttf"
FONT_M = "/tmp/ttf/Inter-Medium.ttf"
MONO_B = "/tmp/ttf/JetBrainsMono-Bold.ttf"
MONO_M = "/tmp/ttf/JetBrainsMono-Medium.ttf"

BG_DARK  = (6, 9, 14)
GLASS_BG = (10, 14, 22, 198)
GLASS_BD = (78, 102, 138, 155)
WHITE    = (244, 248, 255)
SLATE    = (170, 186, 208)
DIM      = (112, 128, 152)
GOLD     = (248, 196, 72)
AMBER    = (246, 158, 42)
CYAN     = (58, 214, 252)
GREEN    = (46, 234, 156)
RED      = (255, 76, 94)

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


def fit_cover_fast(im_pre: Image.Image, zoom: float = 1.0, dx: float = 0.0, dy: float = 0.0) -> Image.Image:
    sw, sh = im_pre.size
    eff_z = max(1.0, zoom)
    cw = max(200, min(sw, int(round(W * (sw / (W * eff_z))))))
    ch = max(200, min(sh, int(round(H * (sh / (H * eff_z))))))
    x0 = max(0, min(sw - cw, int(round((sw - cw) * 0.5 + dx))))
    y0 = max(0, min(sh - ch, int(round((sh - ch) * 0.5 + dy))))
    return im_pre.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.Resampling.BILINEAR)


def draw_glass(base: Image.Image, box, fill=GLASS_BG, outline=GLASS_BD, radius: int = 16, width: int = 1, sheen_u: float = -1.0) -> Image.Image:
    x0, y0, x1, y1 = [int(v) for v in box]
    x0c, y0c, x1c, y1c = max(0, x0), max(0, y0), min(base.width, x1), min(base.height, y1)
    bw, bh = x1c - x0c, y1c - y0c
    if bw <= 4 or bh <= 4:
        return base
    out = base.copy()
    sub = base.crop((x0c, y0c, x1c, y1c)).filter(ImageFilter.GaussianBlur(radius=8)).convert("RGBA")
    ov = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=radius, fill=fill, outline=outline, width=width)
    d.line((radius, 1, bw - radius, 1), fill=(255, 255, 255, 58), width=1)
    if 0.0 <= sheen_u <= 1.0:
        sx = int(lerp(-220, bw + 220, sheen_u))
        poly = [(sx, 0), (sx + 105, 0), (sx - 85, bh), (sx - 190, bh)]
        sh = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        ImageDraw.Draw(sh).polygon(poly, fill=(255, 240, 200, 32))
        ov = Image.alpha_composite(ov, sh)
    comp = Image.alpha_composite(sub, ov).convert("RGB")
    mask = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, bw - 1, bh - 1), radius=radius, fill=255)
    out.paste(comp, (x0c, y0c), mask)
    return out


def draw_pill(draw: ImageDraw.ImageDraw, x: int, y: int, text: str, bg, fg=(8, 12, 18), font=None, pad_x=14, pad_y=6):
    font = font or F(MONO_B, 19)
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
    rr = int(r * (0.95 + 0.07 * pulse))
    draw.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=col, width=2)
    t_len = 14
    draw.line((cx - rr - t_len, cy, cx - rr + 6, cy), fill=col, width=2)
    draw.line((cx + rr - 6, cy, cx + rr + t_len, cy), fill=col, width=2)
    draw.line((cx, cy - rr - t_len, cx, cy - rr + 6), fill=col, width=2)
    draw.line((cx, cy + rr - 6, cx, cy + rr + t_len), fill=col, width=2)


# ==============================================================================
# VERIFIED IPC-7525B / J-STD-005 STENCIL PHYSICS ENGINE (ext_stencil_spi.js)
# ==============================================================================
def calc_stencil_physics(d_um: float, t_um: float, te_shift: float = 0.0, powder_bonus: float = 0.0):
    """Exact calibrated solver from src/engine/calculators/ext_stencil_spi.js."""
    ar = d_um / max(1.0, 4.0 * t_um)  # Circle Area Ratio = D / (4 * T)
    ar_eff = max(0.05, ar + te_shift + powder_bonus)
    te = clamp(98.0 / (1.0 + math.exp(-12.5 * (ar_eff - 0.545))), 8.0, 99.0)
    cov = clamp(3.2 + 24.0 * math.exp(-6.5 * max(0.0, ar_eff - 0.40)), 3.2, 35.0)
    vol_theo_nl = (math.pi * (d_um * 0.5e-3) ** 2) * (t_um * 1e-3) * 1000.0
    vol_pred_nl = vol_theo_nl * (te / 100.0)
    h_um = t_um * (te / 100.0)
    return ar, te, cov, vol_pred_nl, h_um


def add_wall_adhesion_glow(im: Image.Image, ar: float, t: float) -> Image.Image:
    """Subtle scientific optical wall-friction highlight strictly along circular SEM aperture walls when AR < 0.66."""
    risk = smoothstep(0.68, 0.42, ar)
    if risk <= 0.02:
        return im
    arr = np.asarray(im, dtype=np.float32)
    yy, xx = _G["yy"], _G["xx"]
    # Circular aperture rim centered around (540, 820), radius ~400 px on spi_s2_aperture_wall_sem.png
    r = np.sqrt(((xx - 540.0) / 430.0) ** 2 + ((yy - 800.0) / 460.0) ** 2)
    rim = np.exp(-((r - 0.96) / 0.14) ** 2) * np.clip((1250.0 - yy) / 220.0, 0.0, 1.0)
    pulse = 0.72 + 0.28 * math.sin(t * 6.0)
    a = rim * 0.42 * risk * pulse
    arr[:, :, 0] += 255.0 * a
    arr[:, :, 1] += 62.0 * a
    arr[:, :, 2] += 76.0 * a
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def add_spi_laser_scanline(im: Image.Image, scan_y: float, col=CYAN) -> Image.Image:
    """Authentic 3D SPI structured-light Moire inspection laser band sweeping across real 200x uBGA pads."""
    arr = np.asarray(im, dtype=np.float32)
    yy = _G["yy"]
    band = np.exp(-((yy - scan_y) / 10.0) ** 2)[:, :, None]
    halo = np.exp(-((yy - scan_y) / 42.0) ** 2)[:, :, None]
    c = np.array(col, dtype=np.float32)[None, None, :]
    arr += c * (0.85 * band + 0.20 * halo)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


# ==============================================================================
# PRO VFX: DUAL-SCENE OPTICAL FOCUS-RACK + MULTI-SCALE BLOOM + BOKEH + CHROME
# ==============================================================================
def blend_optical_pair(im_a: Image.Image, im_b: Image.Image, u: float) -> Image.Image:
    u_s = smootherstep(u)
    bell = math.sin(math.pi * clamp(u, 0.0, 1.0))
    sig = 6.0 * (bell ** 1.35)
    aw, bw = im_a, im_b
    if sig > 0.35:
        aw = im_a.filter(ImageFilter.GaussianBlur(radius=sig))
        bw = im_b.filter(ImageFilter.GaussianBlur(radius=sig))
    a_arr = np.asarray(aw, dtype=np.float32)
    b_arr = np.asarray(bw, dtype=np.float32)
    mix = a_arr * (1.0 - u_s) + b_arr * u_s
    if bell > 0.01:
        mix += (13.0 * bell) * np.array([0.82, 0.94, 1.0], dtype=np.float32)[None, None, :]
    return Image.fromarray(np.clip(mix, 0, 255).astype(np.uint8))


def apply_cinema_pro_vfx(im: Image.Image, t: float, shake_amp: float = 0.0, ca_px: float = 0.0, bloom_str: float = 0.20) -> Image.Image:
    arr = np.asarray(im, dtype=np.float32)
    if shake_amp > 0.2:
        sx = int(round(shake_amp * math.sin(t * 71.0)))
        sy = int(round(shake_amp * math.cos(t * 57.0)))
        arr = np.roll(arr, shift=(sy, sx), axis=(0, 1))
    if ca_px >= 1.0:
        sh = int(round(ca_px))
        arr[:, :, 0] = np.roll(arr[:, :, 0], sh, axis=1)
        arr[:, :, 2] = np.roll(arr[:, :, 2], -sh, axis=1)
    if bloom_str > 0.01:
        lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
        hi = np.clip((lum - 172.0) / 84.0, 0.0, 1.0)[:, :, None] * arr
        q = Image.fromarray(np.clip(hi, 0, 255).astype(np.uint8)).resize((W // 4, H // 4), Image.Resampling.BILINEAR)
        b_soft = np.asarray(q.filter(ImageFilter.GaussianBlur(radius=6.5)).resize((W, H), Image.Resampling.BILINEAR), dtype=np.float32)
        b_hot  = np.asarray(q.filter(ImageFilter.GaussianBlur(radius=2.0)).resize((W, H), Image.Resampling.BILINEAR), dtype=np.float32)
        arr += bloom_str * (0.65 * b_soft + 0.45 * b_hot)
    arr += _G["bokeh_base"] * (0.55 + 0.45 * math.sin(t * 0.85))
    arr *= _G["scrim_mul"]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def composite_global_chrome(im: Image.Image, t: float, act_tag: str, title: str, subtitle: str,
                            cap1: str, cap2: str, accent) -> Image.Image:
    if t >= T_A4_END + 25.60:
        return im
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 5), fill=(24, 32, 46))
    px = int(W * clamp(t / TOTAL_DUR))
    d.rectangle((0, 0, px, 5), fill=accent)
    for ct in ACT_CUTS:
        tx = int(W * (ct / TOTAL_DUR))
        d.rectangle((tx - 1, 0, tx + 1, 8), fill=(180, 198, 224))
    d.ellipse((px - 5, 0, px + 5, 9), fill=WHITE)

    d.text((52, 34), "SMTINSIDER", font=F(FONT_B, 25), fill=GOLD)
    d.text((216, 38), "· IPC-7525B / 3D SPI LAB", font=F(MONO_M, 19), fill=SLATE)
    draw_pill(d, 52, 76, act_tag, bg=accent, fg=(8, 12, 18), font=F(MONO_B, 19), pad_x=14, pad_y=5)
    d.text((52, 126), title, font=F(FONT_B, 50), fill=WHITE)
    d.text((52, 190), subtitle, font=F(FONT_M, 25), fill=SLATE)

    im = draw_glass(im, (40, 1702, W - 40, 1854), fill=(8, 12, 20, 208), outline=(72, 96, 130, 155), radius=16, width=1)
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
# ACT 1 WORLD: STENCIL PRINTER MACRO + LIVE 3D SPI DEFECT SOURCE & SCATTER HUD
# ==============================================================================
def render_world_act1(t: float) -> Image.Image:
    u_a = clamp(t / T_A1_END)
    im = fit_cover_fast(_G["s1"], zoom=1.02 + 0.09 * u_a, dx=-16.0 * u_a, dy=20.0 * u_a)

    alarm = (t >= 15.0)
    d_bg = ImageDraw.Draw(im)
    if t > 10.5:
        draw_optical_reticle(d_bg, 355, 1085, 86, col=RED if alarm else CYAN, pulse=math.sin(t * 6.5))

    # Frosted-Glass Live SMT Yield Breakdown + 3D SPI Volume Scatter Monitor (y=1155..1620)
    im = draw_glass(im, (40, 1155, W - 40, 1620), fill=GLASS_BG, outline=(255, 76, 94, 185) if alarm else GLASS_BD, radius=18, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 1176), "LIVE SMT LINE ROOT-CAUSE & 3D SPI VOLUME MONITOR", font=F(MONO_B, 19), fill=RED if alarm else CYAN)
    draw_pill(d, 774, 1170, "AR = 0.40 FAIL!" if alarm else "SPI SCANNING", bg=RED if alarm else GOLD, fg=(8, 12, 18), font=F(MONO_B, 18), pad_x=13, pad_y=5)

    # Left: SMT Defect Source Bars (62% Stencil Printing!)
    bars = [
        ("STENCIL PRINT", 62, RED),
        ("REFLOW OVEN",   19, AMBER),
        ("PICK & PLACE",  14, CYAN),
        ("OTHER / PCB",    5, SLATE),
    ]
    d.text((68, 1218), "SMT DEFECT ORIGIN", font=F(MONO_B, 16), fill=SLATE)
    for i, (lbl, pct_v, col) in enumerate(bars):
        by = 1248 + i * 56
        anim = smoothstep(0.8 + i * 0.6, 2.2 + i * 0.6, t)
        d.text((68, by), lbl, font=F(MONO_M, 15), fill=WHITE if i == 0 else SLATE)
        d.text((374, by), f"{int(round(pct_v * anim))}%", font=F(MONO_B, 17), fill=col)
        d.rounded_rectangle((68, by + 24, 424, by + 40), radius=6, fill=(18, 26, 38))
        bw = max(8, int((424 - 68) * (pct_v / 70.0) * anim))
        d.rounded_rectangle((68, by + 24, 68 + bw, by + 40), radius=6, fill=col)

    # Right: Live 3D SPI Paste Volume Scatter Plot across 48 uBGA pads!
    gx0, gy0, gx1, gy1 = 456, 1218, W - 68, 1468
    d.rounded_rectangle((gx0, gy0, gx1, gy1), radius=10, fill=(6, 10, 16), outline=(38, 54, 76), width=1)
    d.text((gx0 + 14, gy0 + 8), "3D SPI VOLUME % (48 uBGA PADS)", font=F(MONO_M, 15), fill=CYAN)

    # Green IPC 70% - 130% SPI PASS band
    y_130 = int(lerp(gy1 - 18, gy0 + 36, 130.0 / 150.0))
    y_70  = int(lerp(gy1 - 18, gy0 + 36, 70.0 / 150.0))
    d.rectangle((gx0 + 8, y_130, gx1 - 8, y_70), fill=(12, 36, 26))
    d.line((gx0 + 8, y_70, gx1 - 8, y_70), fill=GREEN, width=2)
    d.text((gx1 - 155, y_70 - 20), "SPI MIN 70%", font=F(MONO_B, 13), fill=GREEN)

    # Plot live 3D SPI pad samples: first coarse pads pass (~95%), then 0.4mm uBGA pads crash to 14-36%!
    n_vis = int(clamp(t / 24.0, 0.04, 1.0) * 48)
    for k in range(n_vis):
        px = int(lerp(gx0 + 16, gx1 - 16, k / 47.0))
        if k < 16:
            vol_pct = 96.0 + 7.5 * math.sin(k * 1.9)
            col = GREEN
        else:
            vol_pct = clamp(18.0 + 16.0 * math.sin(k * 2.7 + 0.5) + 9.0 * math.cos(k * 1.3), 8.0, 52.0)
            col = RED
        py = int(lerp(gy1 - 18, gy0 + 36, vol_pct / 150.0))
        d.line((px, gy1 - 18, px, py), fill=(col[0] // 3, col[1] // 3, col[2] // 3), width=3)
        d.ellipse((px - 4, py - 4, px + 4, py + 4), fill=col)

    if alarm:
        d.text((gx0 + 235, y_70 + 14), "0.4mm uBGA STARVED: 14% TE!", font=F(MONO_B, 15), fill=RED)

    # Bottom 4-Metric Strip (y=1495..1595)
    metrics = [("PITCH", "0.4 mm uBGA", CYAN), ("PAD / FOIL", "240 / 150 um", GOLD), ("AREA RATIO", "0.40 (<0.66)", RED), ("TRANSFER", "13.8% (FAIL)", RED)]
    cw = (W - 136 - 36) // 4
    for i, (lbl, val, col) in enumerate(metrics):
        bx = 68 + i * (cw + 12)
        d.rounded_rectangle((bx, 1495, bx + cw, 1592), radius=10, fill=(12, 17, 26), outline=(42, 58, 82), width=1)
        draw_center_text(d, bx + cw // 2, 1508, lbl, F(MONO_M, 15), SLATE)
        draw_center_text(d, bx + cw // 2, 1538, val, F(MONO_B, 20), col)
    return im


# ==============================================================================
# ACT 2 WORLD: LIVE FOIL THICKNESS SCRUBBER ON TE(AR) CURVE + 200x CLOGGED SPI
# ==============================================================================
def _render_act2_ar_curve(tl: float, t: float) -> Image.Image:
    # Live stencil thickness scrubber glides smoothly 80 um (PASS AR=0.75) -> 150 um (CLOGGED AR=0.40)!
    u_t = smoothstep(2.5, 31.0, tl)
    t_um = lerp(80.0, 150.0, u_t)
    ar, te, cov, vol_nl, h_um = calc_stencil_physics(240.0, t_um, te_shift=0.0, powder_bonus=0.0)
    ar_fail = (ar < 0.66)

    im = fit_cover_fast(_G["s2_sem"], zoom=1.02 + 0.08 * u_t)
    im = add_wall_adhesion_glow(im, ar, t)

    # Top Interactive Stencil Thickness Scrubber (y=264..446)
    im = draw_glass(im, (40, 264, W - 40, 446), fill=GLASS_BG, outline=(255, 76, 94, 185) if ar_fail else (46, 234, 156, 175), radius=16, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 282), "STENCIL FOIL THICKNESS SCRUBBER (D = 240 um)", font=F(MONO_B, 19), fill=RED if ar_fail else CYAN)
    d.text((756, 278), f"T = {t_um:5.1f} um", font=F(MONO_B, 27), fill=RED if ar_fail else GREEN)

    sx0, sx1, sy = 72, W - 72, 338
    d.rounded_rectangle((sx0, sy - 5, sx1, sy + 5), radius=5, fill=(28, 38, 56))
    # Exact IPC-7525B AR = 0.66 cliff at T = 240 / (4 * 0.66) = 90.9 um!
    x_lim = int(lerp(sx0, sx1, (90.9 - 80.0) / 70.0))
    d.line((x_lim, sy - 14, x_lim, sy + 14), fill=GOLD, width=3)
    kx = int(lerp(sx0, sx1, (t_um - 80.0) / 70.0))
    d.rounded_rectangle((sx0, sy - 5, kx, sy + 5), radius=5, fill=RED if ar_fail else GREEN)
    d.ellipse((kx - 14, sy - 14, kx + 14, sy + 14), fill=WHITE, outline=RED if ar_fail else GREEN, width=3)
    d.text((sx0, 358), "80 um (AR 0.75)", font=F(MONO_M, 15), fill=GREEN)
    d.text((x_lim + 10, 358), "IPC LIMIT: 91 um (AR 0.66)", font=F(MONO_B, 15), fill=GOLD)
    d.text((sx1 - 148, 358), "150 um (AR 0.40)", font=F(MONO_M, 15), fill=RED)

    d.text((72, 398), f"AR = D / (4*T) = {ar:.2f}", font=F(MONO_B, 22), fill=RED if ar_fail else GREEN)
    d.text((488, 398), f"WALL CLOGGED: {100.0 - te:4.1f}% PASTE!", font=F(MONO_B, 21), fill=RED if ar_fail else SLATE)

    if ar_fail:
        draw_pill(d, 56, 488, f"WALL AREA > PAD AREA · {100.0 - te:.0f}% STUCK!", bg=RED, fg=WHITE, font=F(MONO_B, 18), pad_x=13, pad_y=6)

    # Bottom Calibrated IPC-7525B Transfer Efficiency TE(AR) & CoV Curve (y=1295..1670)
    im = draw_glass(im, (40, 1295, W - 40, 1670), fill=GLASS_BG, outline=GLASS_BD, radius=18, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 1314), "IPC-7525B TRANSFER EFFICIENCY (TE%) & CoV vs AREA RATIO", font=F(MONO_B, 19), fill=CYAN)

    px0, py0, px1, py1 = 68, 1348, 670, 1646
    d.rounded_rectangle((px0, py0, px1, py1), radius=10, fill=(6, 10, 16), outline=(38, 54, 76), width=1)

    def ar_xy(arv: float, pctv: float):
        ux = clamp((arv - 0.35) / 0.65)
        uy = clamp(pctv / 105.0)
        return int(lerp(px0 + 48, px1 - 18, ux)), int(lerp(py1 - 30, py0 + 20, uy))

    # Shaded IPC-7525B unsafe zone (AR < 0.66)
    x_66, _ = ar_xy(0.66, 0)
    d.rectangle((px0 + 48, py0 + 18, x_66, py1 - 30), fill=(36, 12, 18))
    d.line((x_66, py0 + 18, x_66, py1 - 30), fill=GOLD, width=2)
    d.text((x_66 + 6, py0 + 22), "IPC MIN 0.66", font=F(MONO_B, 14), fill=GOLD)

    for arv in [0.40, 0.55, 0.66, 0.80, 0.95]:
        gx, _ = ar_xy(arv, 0)
        d.line((gx, py0 + 18, gx, py1 - 28), fill=(24, 34, 48), width=1)
        draw_center_text(d, gx, py1 - 24, f"{arv:.2f}", F(MONO_B if arv == 0.66 else MONO_M, 14), GOLD if arv == 0.66 else SLATE)
    for yv in [25, 50, 75, 100]:
        _, gy = ar_xy(0.35, yv)
        d.line((px0 + 46, gy, px1 - 14, gy), fill=(20, 30, 46), width=1)
        d.text((px0 + 6, gy - 8), f"{yv}%", font=F(MONO_M, 13), fill=SLATE)

    # Full TE(AR) curve & CoV curve
    te_pts, cov_pts = [], []
    for k in range(60):
        a_v = lerp(0.35, 0.98, k / 59.0)
        _, te_v, cov_v, _, _ = calc_stencil_physics(240.0, 240.0 / (4.0 * a_v))
        te_pts.append(ar_xy(a_v, te_v))
        cov_pts.append(ar_xy(a_v, cov_v))
    d.line(te_pts, fill=CYAN, width=4)
    d.line(cov_pts, fill=AMBER, width=3)

    # Live operating dot!
    ox, oy = ar_xy(ar, te)
    d.ellipse((ox - 9, oy - 9, ox + 9, oy + 9), fill=WHITE, outline=RED if ar_fail else GREEN, width=3)
    d.text((px0 + 60, py0 + 22), "TE % (RELEASE)", font=F(MONO_B, 14), fill=CYAN)
    d.text((px0 + 340, py1 - 66), "CoV % (SCATTER)", font=F(MONO_B, 14), fill=AMBER)

    # Right Live Telemetry Stack (wide breathing room!)
    rows = [
        ("FOIL", f"{t_um:.0f} um ({t_um/25.4:.1f} mil)", RED if ar_fail else GREEN),
        ("AREA RATIO", f"{ar:.2f} (min 0.66)", RED if ar_fail else GREEN),
        ("TRANSFER", f"{te:.1f} %", RED if te < 70 else GREEN),
        ("SCATTER", f"CoV {cov:.1f} %", RED if cov > 12 else CYAN),
        ("DEPOSIT h", f"{h_um:.0f} um ({vol_nl:.1f} nL)", RED if ar_fail else WHITE),
    ]
    for i, (k, v, c) in enumerate(rows):
        ry = 1358 + i * 56
        d.text((692, ry), k, font=F(MONO_M, 15), fill=SLATE)
        d.text((810, ry), v, font=F(MONO_B, 17), fill=c)
        if i < len(rows) - 1:
            d.line((692, ry + 36, W - 64, ry + 36), fill=(26, 36, 52), width=1)

    if tl < 33.0:
        draw_cursor(d, kx, sy + 6, click_pulse=math.exp(-((tl - 2.5) / 0.30) ** 2))
    return im


def _render_act2_clogged_spi(tl: float, t: float) -> Image.Image:
    u = clamp((tl - 37.9) / 19.7)
    im = fit_cover_fast(_G["s2_clog"], zoom=1.02 + 0.08 * u)
    # Live 3D SPI inspection red laser line scanning down the 6x8 starved uBGA pads!
    scan_y = lerp(340.0, 1340.0, (tl * 0.14) % 1.0)
    im = add_spi_laser_scanline(im, scan_y, col=RED)
    d = ImageDraw.Draw(im)
    draw_optical_reticle(d, 588, 660, 74, col=RED, pulse=math.sin(t * 7.5))
    draw_pill(d, 680, 628, "EMPTY GOLD PAD!", bg=RED, fg=WHITE, font=F(MONO_B, 18), pad_x=12, pad_y=5)

    im = draw_glass(im, (40, 1410, W - 40, 1665), fill=GLASS_BG, outline=(255, 76, 94, 185), radius=18, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 1432), "200x 3D SPI OPTICAL INSPECTION · 0.4 mm uBGA ARRAY (AR = 0.40)", font=F(MONO_B, 19), fill=RED)
    d.text((68, 1474), "86% of paste remained stuck inside the 150 um laser steel aperture walls", font=F(FONT_M, 23), fill=WHITE)
    d.text((68, 1516), "Result: bare gold pads, ragged crescents & CoV = 27.2% print chaos", font=F(FONT_M, 22), fill=SLATE)
    d.line((68, 1585, 228, 1585), fill=WHITE, width=4)
    d.line((68, 1577, 68, 1593), fill=WHITE, width=3)
    d.line((228, 1577, 228, 1593), fill=WHITE, width=3)
    d.text((246, 1572), "240 um · COAXIAL SPI MACRO", font=F(MONO_M, 18), fill=CYAN)
    draw_pill(d, 744, 1564, "3D SPI REJECT: 14% TE", bg=RED, fg=WHITE, font=F(MONO_B, 19), pad_x=13, pad_y=6)
    return im


def render_world_act2(t: float) -> Image.Image:
    tl = t - T_A1_END  # 0 .. 57.6s
    t_sub = 37.9
    if tl < t_sub - TRANS_HALF:
        return _render_act2_ar_curve(tl, t)
    elif tl > t_sub + TRANS_HALF:
        return _render_act2_clogged_spi(tl, t)
    else:
        return blend_optical_pair(_render_act2_ar_curve(tl, t), _render_act2_clogged_spi(tl, t), (tl - (t_sub - TRANS_HALF)) / (2 * TRANS_HALF))


# ==============================================================================
# ACT 3 WORLD: 3 REAL FAILURE-ANALYSIS PLATES (SEM CLOG / 5-BALL JAM / QFN X-RAY)
# ==============================================================================
def _render_act3_mode(idx: int, tl: float, t: float) -> Image.Image:
    if idx == 0:
        im = fit_cover_fast(_G["s2_sem"], zoom=1.03 + 0.08 * clamp(tl / 17.8))
        d = ImageDraw.Draw(im)
        draw_optical_reticle(d, 540, 860, 122, col=RED, pulse=math.sin(t * 7.0))
        draw_pill(d, 690, 770, "TORN PASTE PLUG!", bg=RED, fg=WHITE, font=F(MONO_B, 18), pad_x=12, pad_y=5)
    elif idx == 1:
        im = fit_cover_fast(_G["s3_5ball"], zoom=1.03 + 0.08 * clamp((tl - 17.8) / 17.5))
        d = ImageDraw.Draw(im)
        draw_optical_reticle(d, 540, 880, 134, col=AMBER, pulse=math.sin(t * 7.0))
        draw_pill(d, 696, 800, "ONLY 4.4 BALLS (<5)!", bg=AMBER, fg=(8, 12, 18), font=F(MONO_B, 18), pad_x=12, pad_y=5)
    else:
        im = fit_cover_fast(_G["s3_xray"], zoom=1.03 + 0.08 * clamp((tl - 35.3) / 18.1))
        d = ImageDraw.Draw(im)
        draw_optical_reticle(d, 540, 960, 152, col=RED, pulse=math.sin(t * 7.0))
        draw_pill(d, 704, 830, "48% X-RAY VOIDS!", bg=RED, fg=WHITE, font=F(MONO_B, 18), pad_x=12, pad_y=5)
        draw_pill(d, 56, 750, "FLOATED QFN LEADS!", bg=GOLD, fg=(8, 12, 18), font=F(MONO_B, 17), pad_x=12, pad_y=5)

    # Top Compact Frosted-Glass Fault KPI Strip (y=264..404)
    im = draw_glass(im, (40, 264, W - 40, 404), fill=GLASS_BG, outline=(255, 76, 94, 175), radius=16, width=1)
    d = ImageDraw.Draw(im)
    kpis = [
        [("AREA RATIO", "0.40 (< 0.66)", RED), ("TRANSFER", "13.8% (FAIL)", AMBER), ("DEFECT", "COLD OPENS", RED)],
        [("APERTURE W", "200 um (0201)", AMBER), ("TYPE 3 MAX", "45 um SPHERE", RED), ("BALL COUNT", "4.4 (< 5 MIN)", RED)],
        [("SOLID PAD", "100% COVERAGE", RED), ("X-RAY VOIDS", "48% (> 25%)", RED), ("QFN LEADS", "FLOATED OPEN", AMBER)],
    ][idx]
    kw = (W - 136 - 24) // 3
    for i, (lbl, val, col) in enumerate(kpis):
        bx = 68 + i * (kw + 12)
        d.rounded_rectangle((bx, 286, bx + kw, 382), radius=10, fill=(14, 12, 18), outline=(120, 40, 52), width=1)
        draw_center_text(d, bx + kw // 2, 298, lbl, F(MONO_M, 16), SLATE)
        draw_center_text(d, bx + kw // 2, 330, val, F(MONO_B, 21), col)

    # Bottom Interactive 3-Trap Selector Console (y=1345..1670)
    im = draw_glass(im, (40, 1345, W - 40, 1670), fill=GLASS_BG, outline=GLASS_BD, radius=18, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 1362), "SMT FAILURE-ANALYSIS LAB — SELECT DEFECT SPECIMEN", font=F(MONO_B, 18), fill=SLATE)
    cards = [
        ("01", "THICK-FOIL APERTURE CLOGGING", "AR 0.40 on 150 um steel rips paste bricks in half", "500x SEM"),
        ("02", "J-STD-005 5-BALL RULE JAMMING", "Type 3 (45 um) fits 4.4 balls in 200 um slot", "800x SEM"),
        ("03", "100% SOLID QFN THERMAL PAD", "48% trapped flux voids float chip off outer pads", "2D X-RAY"),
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
        d.text((148, by0 + 10), tit, font=F(FONT_B, 22), fill=WHITE if on else SLATE)
        d.text((148, by0 + 40), dsc, font=F(FONT_M, 17), fill=AMBER if on else DIM)
        draw_pill(d, W - 216, by0 + 19, bdg, bg=RED if on else (28, 38, 56), fg=WHITE if on else SLATE, font=F(MONO_B, 16), pad_x=11, pad_y=5)
        btn_centers.append((740, (by0 + by1) // 2))

    if tl < 17.8:
        cx, cy = btn_centers[0]
        cp = math.exp(-((tl - 1.6) / 0.30) ** 2)
    elif tl < 35.3:
        um = smoothstep(17.0, 18.6, tl)
        cx, cy = lerp(btn_centers[0][0], btn_centers[1][0], um), lerp(btn_centers[0][1], btn_centers[1][1], um)
        cp = math.exp(-((tl - 19.4) / 0.30) ** 2)
    else:
        um = smoothstep(34.5, 36.1, tl)
        cx, cy = lerp(btn_centers[1][0], btn_centers[2][0], um), lerp(btn_centers[1][1], btn_centers[2][1], um)
        cp = math.exp(-((tl - 36.9) / 0.30) ** 2)
    draw_cursor(d, cx, cy + 6, click_pulse=cp)
    return im


def render_world_act3(t: float) -> Image.Image:
    tl = t - T_A2_END  # 0 .. 53.4s
    c1, c2, th = 17.8, 35.3, 0.36
    if tl < c1 - th:
        return _render_act3_mode(0, tl, t)
    elif tl <= c1 + th:
        return blend_optical_pair(_render_act3_mode(0, tl, t), _render_act3_mode(1, tl, t), (tl - (c1 - th)) / (2 * th))
    elif tl < c2 - th:
        return _render_act3_mode(1, tl, t)
    elif tl <= c2 + th:
        return blend_optical_pair(_render_act3_mode(1, tl, t), _render_act3_mode(2, tl, t), (tl - (c2 - th)) / (2 * th))
    else:
        return _render_act3_mode(2, tl, t)


# ==============================================================================
# ACT 4 WORLD: 3-STEP IPC-7525B LASER STUDIO + PIXEL-LOCKED 200x SPI CALIPER
# ==============================================================================
def _render_act4_studio(tl: float, t: float) -> Image.Image:
    # Synced to vo_04_fix.wav (75.69s):
    # Step 1 (150 -> 100 um + Nano-Coating):  click @ tl=2.6s  (AR 0.40->0.60, TE 14->86%)
    # Step 2 (Type 3 -> Type 5 + E-Ni):       click @ tl=24.5s -> LIVE PIXEL-LOCKED EMERALD LASER WIPE!
    # Step 3 (QFN 2x2 Window-Pane 64%):       click @ tl=43.0s (Voids 48% -> 8% PASS!)
    s1_u = smoothstep(2.6, 5.4, tl)
    s2_u = smoothstep(24.5, 27.3, tl)
    s3_u = smoothstep(43.0, 45.8, tl)

    t_um = lerp(150.0, 100.0, s1_u)
    te_shift = lerp(0.0, 0.09, s1_u) + lerp(0.0, 0.04, s2_u)  # Nano (0.09) -> E-Ni (0.13)
    p_bonus  = lerp(0.0, 0.02, s2_u)                           # Type 5 (+0.02)
    ar, te, cov, vol_nl, h_um = calc_stencil_physics(240.0, t_um, te_shift=te_shift, powder_bonus=p_bonus)
    balls = lerp(5.3, 9.6, s2_u)
    qfn_void = lerp(48.0, 8.0, s3_u)
    passed = (s2_u >= 0.95)

    # PIXEL-LOCKED LIVE EMERALD LASER WIPE: spi_s2_paste_clogged_macro -> spi_s4_paste_clean_macro!
    zoom = lerp(1.03, 1.01, s3_u)
    im_bad = fit_cover_fast(_G["s2_clog"], zoom=zoom)
    im_ok  = fit_cover_fast(_G["s4_clean"], zoom=zoom)

    if s2_u <= 0.001:
        im = im_bad
    elif s2_u >= 0.999:
        im = im_ok
    else:
        sweep_x = int(lerp(60, W - 60, s2_u))
        a2_arr = np.asarray(im_bad, dtype=np.float32)
        a1_arr = np.asarray(im_ok, dtype=np.float32)
        m = np.clip((sweep_x - _G["xx"]) / 26.0 + 0.5, 0.0, 1.0)[:, :, None]
        mix = a2_arr * (1.0 - m) + a1_arr * m
        laser = np.exp(-((_G["xx"] - sweep_x) / 7.5) ** 2)[:, :, None]
        mix += laser * np.array([48.0, 245.0, 175.0], dtype=np.float32)[None, None, :] * 1.15
        im = Image.fromarray(np.clip(mix, 0, 255).astype(np.uint8))

    # Top Interactive 3-Step Optimizer Glass Bar (y=264..456)
    im = draw_glass(im, (40, 264, W - 40, 456), fill=GLASS_BG, outline=(46, 234, 156, 185) if passed else GLASS_BD, radius=16, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 280), "IPC-7525B / J-STD-005 STENCIL OPTIMIZATION STUDIO", font=F(MONO_B, 19), fill=CYAN)
    st_p = "3D SPI PASS!" if passed else ("TE = 86% BOOST!" if s1_u > 0.5 else "AR 0.40 FAIL")
    draw_pill(d, 774, 274, st_p, bg=GREEN if passed else (GOLD if s1_u > 0.5 else RED), fg=(8, 12, 18), font=F(MONO_B, 18), pad_x=13, pad_y=5)

    steps = [
        ("STEP 1", "100 um + NANO", "AR 0.60 >= 0.55", s1_u > 0.5),
        ("STEP 2", "TYPE 5 + E-Ni", "9.6 BALLS · TE 91%", s2_u > 0.5),
        ("STEP 3", "QFN 2x2 GRID", "64% · 8% VOIDS", s3_u > 0.5),
    ]
    sw = (W - 136 - 24) // 3
    step_centers = []
    for i, (st, nm, sub, on) in enumerate(steps):
        bx = 68 + i * (sw + 12)
        d.rounded_rectangle((bx, 322, bx + sw, 438), radius=12,
                            fill=(14, 38, 30) if on else (14, 19, 28),
                            outline=GREEN if on else (42, 58, 80), width=2 if on else 1)
        draw_center_text(d, bx + sw // 2, 334, st, F(MONO_B, 16), GREEN if on else SLATE)
        draw_center_text(d, bx + sw // 2, 362, nm, F(FONT_B, 21), WHITE if on else SLATE)
        draw_center_text(d, bx + sw // 2, 398, sub, F(MONO_M, 16), CYAN if on else DIM)
        step_centers.append((bx + sw // 2, 384))

    # Honest status pill over 200x uBGA pad array
    if s3_u >= 0.95:
        draw_pill(d, 56, 512, "QFN 2x2 WINDOW-PANE (64%): VOIDS 48% -> 8% PASS!", bg=GREEN, fg=(8, 12, 18), font=F(MONO_B, 18), pad_x=13, pad_y=6)
    elif s2_u >= 0.95:
        draw_pill(d, 56, 512, "48 PRISTINE uBGA BRICKS · TE 91% · CoV 5.7% PASS!", bg=GREEN, fg=(8, 12, 18), font=F(MONO_B, 18), pad_x=13, pad_y=6)
    elif s2_u > 0.05:
        draw_pill(d, 56, 512, "UPGRADING TO TYPE 5 + NANO/E-Ni RELEASE...", bg=CYAN, fg=(8, 12, 18), font=F(MONO_B, 18), pad_x=13, pad_y=6)
    elif s1_u >= 0.95:
        draw_pill(d, 56, 512, "100 um NANO STENCIL: TE JUMPED 14% -> 86%!", bg=GOLD, fg=(8, 12, 18), font=F(MONO_B, 18), pad_x=13, pad_y=6)

    # Bottom Live TE(AR) Curve Shift + 3D SPI / QFN Telemetry (y=1295..1670)
    im = draw_glass(im, (40, 1295, W - 40, 1670), fill=GLASS_BG, outline=GLASS_BD, radius=18, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 1314), "LIVE TRANSFER EFFICIENCY CURVE: UNCOATED vs NANO / E-Ni", font=F(MONO_B, 19), fill=CYAN)

    px0, py0, px1, py1 = 68, 1348, 670, 1646
    d.rounded_rectangle((px0, py0, px1, py1), radius=10, fill=(6, 10, 16), outline=(38, 54, 76), width=1)

    def ar_xy(arv: float, pctv: float):
        return int(lerp(px0 + 46, px1 - 18, clamp((arv - 0.35) / 0.65))), int(lerp(py1 - 30, py0 + 20, clamp(pctv / 105.0)))

    # 3D SPI 70% horizontal floor line
    _, y_70 = ar_xy(0.35, 70.0)
    d.line((px0 + 46, y_70, px1 - 16, y_70), fill=(36, 110, 74), width=2)
    d.text((px1 - 154, y_70 - 18), "3D SPI MIN 70%", font=F(MONO_B, 13), fill=GREEN)

    for arv in [0.40, 0.55, 0.66, 0.80, 0.95]:
        gx, _ = ar_xy(arv, 0)
        d.line((gx, py0 + 18, gx, py1 - 28), fill=(20, 30, 46), width=1)
        draw_center_text(d, gx, py1 - 24, f"{arv:.2f}", F(MONO_M, 14), GOLD if arv == 0.60 else SLATE)
    for yv in [25, 50, 75, 100]:
        _, gy = ar_xy(0.35, yv)
        d.line((px0 + 44, gy, px1 - 14, gy), fill=(20, 30, 46), width=1)
        d.text((px0 + 5, gy - 8), f"{yv}%", font=F(MONO_M, 13), fill=SLATE)

    # Baseline uncoated laser SS curve (dim red) vs Active Nano/E-Ni shifted curve (emerald/gold)!
    base_pts = [ar_xy(lerp(0.35, 0.98, k / 49.0), calc_stencil_physics(240.0, 240.0 / (4.0 * lerp(0.35, 0.98, k / 49.0)), 0.0, 0.0)[1]) for k in range(50)]
    act_pts  = [ar_xy(lerp(0.35, 0.98, k / 49.0), calc_stencil_physics(240.0, 240.0 / (4.0 * lerp(0.35, 0.98, k / 49.0)), te_shift, p_bonus)[1]) for k in range(50)]
    d.line(base_pts, fill=(140, 44, 54), width=2)
    d.line(act_pts, fill=GREEN if passed else (GOLD if s1_u > 0.5 else RED), width=4)
    ox, oy = ar_xy(ar, te)
    d.ellipse((ox - 9, oy - 9, ox + 9, oy + 9), fill=WHITE, outline=GREEN if passed else GOLD, width=3)

    d.text((px0 + 340, py1 - 56), "UNCOATED LASER SS", font=F(MONO_M, 13), fill=RED)
    d.text((px0 + 60, py0 + 22), "NANO / E-Ni + TYPE 5", font=F(MONO_B, 14), fill=GREEN)

    # Right Live Spec & SPI Telemetry
    stats = [
        ("STENCIL", "100um E-Ni" if s2_u > 0.5 else ("100um Nano" if s1_u > 0.5 else "150um Laser"), GREEN if s1_u > 0.5 else RED),
        ("AREA RATIO", f"{ar:.2f} (min {0.50 if s2_u>0.5 else (0.55 if s1_u>0.5 else 0.66):.2f})", GREEN if s1_u > 0.5 else RED),
        ("SPI TE/CoV", f"{te:.0f}% / {cov:.1f}%", GREEN if te >= 70 else RED),
        ("5-BALL", f"{balls:.1f} balls (T5)" if s2_u > 0.5 else f"{balls:.1f} balls (T3)", GREEN if s2_u > 0.5 else AMBER),
        ("QFN VOIDS", f"{qfn_void:.0f}% (<25% OK)" if s3_u > 0.5 else f"{qfn_void:.0f}% (HIGH!)", GREEN if s3_u > 0.5 else RED),
    ]
    for i, (k, v, c) in enumerate(stats):
        ry = 1358 + i * 56
        d.text((692, ry), k, font=F(MONO_M, 15), fill=SLATE)
        d.text((810, ry), v, font=F(MONO_B, 17), fill=c)
        if i < len(stats) - 1:
            d.line((692, ry + 36, W - 64, ry + 36), fill=(26, 36, 52), width=1)

    if tl < 21.5:
        cx, cy = step_centers[0]
        draw_cursor(d, cx + 82, cy + 36, click_pulse=math.exp(-((tl - 2.6) / 0.32) ** 2))
    elif tl < 40.5:
        um_c = smoothstep(23.0, 24.3, tl)
        draw_cursor(d, lerp(step_centers[0][0], step_centers[1][0], um_c) + 82,
                    lerp(step_centers[0][1], step_centers[1][1], um_c) + 36,
                    click_pulse=math.exp(-((tl - 24.5) / 0.32) ** 2))
    elif tl < 56.0:
        um_c = smoothstep(41.5, 42.8, tl)
        draw_cursor(d, lerp(step_centers[1][0], step_centers[2][0], um_c) + 82,
                    lerp(step_centers[1][1], step_centers[2][1], um_c) + 36,
                    click_pulse=math.exp(-((tl - 43.0) / 0.32) ** 2))
    return im


def _render_act4_caliper(tl: float, t: float) -> Image.Image:
    t_sw = tl - 59.9
    split_x = int(clamp(0.50 + 0.34 * math.sin(t_sw * 0.78 - 0.55), 0.14, 0.86) * W)
    bad_bg = fit_cover_fast(_G["s2_clog"], zoom=1.02)
    ok_bg  = fit_cover_fast(_G["s4_clean"], zoom=1.02)
    im = bad_bg.copy()
    im.paste(ok_bg.crop((split_x, 0, W, H)), (split_x, 0))

    d = ImageDraw.Draw(im)
    d.line((split_x, 270, split_x, 1660), fill=CYAN, width=4)
    d.rounded_rectangle((split_x - 22, 932, split_x + 22, 1016), radius=12, fill=CYAN, outline=WHITE, width=2)
    draw_center_text(d, split_x, 959, "<|>", F(MONO_B, 20), (8, 12, 18))

    im = draw_glass(im, (40, 274, 496, 418), fill=(26, 10, 14, 202), outline=(255, 76, 94, 195), radius=14, width=1)
    im = draw_glass(im, (584, 274, W - 40, 418), fill=(10, 26, 20, 202), outline=(46, 234, 156, 195), radius=14, width=1)
    d = ImageDraw.Draw(im)
    d.text((64, 290), "150 um LASER SS (FAIL)", font=F(MONO_B, 21), fill=RED)
    d.text((64, 326), "AR = 0.40 · TE = 13.8%", font=F(FONT_M, 20), fill=WHITE)
    d.text((64, 360), "CoV 27.2% · Bare gold pads", font=F(MONO_B, 18), fill=AMBER)

    d.text((608, 290), "100 um NANO + T5 (PASS)", font=F(MONO_B, 21), fill=GREEN)
    d.text((608, 326), "AR = 0.60 · TE = 87-91%", font=F(FONT_M, 20), fill=WHITE)
    d.text((608, 360), "CoV 5.7% · 48/48 Bricks OK", font=F(MONO_B, 18), fill=CYAN)

    im = draw_glass(im, (40, 1485, W - 40, 1664), fill=GLASS_BG, outline=(46, 234, 156, 185), radius=16, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 1506), "200x PIXEL-LOCKED 3D SPI VERIFICATION (0.4 mm uBGA ARRAY)", font=F(MONO_B, 20), fill=CYAN)
    d.text((68, 1546), "100 um nano-coated / E-Ni stencil + Type 5 locks all 48 bricks full-height", font=F(FONT_M, 22), fill=WHITE)
    d.text((68, 1592), "VERIFIED: 3D SPI VOLUME 87 - 91% · ZERO STARVED OR BRIDGED PADS", font=F(MONO_B, 21), fill=GREEN)
    return im


def render_world_act4(t: float) -> Image.Image:
    tl = t - T_A3_END  # 0 .. 76.8s
    t_sub = 59.9
    if tl < t_sub - TRANS_HALF:
        return _render_act4_studio(tl, t)
    elif tl > t_sub + TRANS_HALF:
        return _render_act4_caliper(tl, t)
    else:
        return blend_optical_pair(_render_act4_studio(tl, t), _render_act4_caliper(tl, t), (tl - (t_sub - TRANS_HALF)) / (2 * TRANS_HALF))


# ==============================================================================
# ACT 5 WORLD: HERO 2x2 WINDOW-PANE QFN PRINT + CHECKLIST + GOLDEN SONAR OUTRO
# ==============================================================================
def render_world_act5(t: float) -> Image.Image:
    tl = t - T_A4_END  # 0 .. 29.60s
    if tl >= 25.60:
        uo = clamp((tl - 25.60) / 4.00)
        fade = 1.0 - smoothstep(0.76, 1.0, uo)
        arr = np.zeros((H, W, 3), dtype=np.float32)
        arr[:, :, 0], arr[:, :, 1], arr[:, :, 2] = BG_DARK
        r = np.sqrt((_G["xx"] - W * 0.5) ** 2 + (_G["yy"] - H * 0.46) ** 2)
        ring1 = np.exp(-((r - (80.0 + 490.0 * uo)) / 9.0) ** 2) * (1.0 - uo)
        ring2 = np.exp(-((r - (30.0 + 320.0 * uo)) / 6.5) ** 2) * (1.0 - uo * 0.8)
        flare = np.exp(-((_G["yy"] - H * 0.46) / 6.0) ** 2) * np.exp(-((_G["xx"] - W * 0.5) / 390.0) ** 2) * (1.0 - 0.5 * uo)
        glow  = np.exp(-(r / 270.0) ** 2) * 0.45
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
        draw_center_text(d, W // 2, 984, "IPC-7525B · J-STD-005 · 3D SPI LAB", F(MONO_M, 22), cs)
        return im

    uh = clamp(tl / 25.60)
    im = fit_cover_fast(_G["s5"], zoom=1.01 + 0.07 * uh, dy=16.0 * uh)

    sheen_u = ((tl * 0.25) % 1.45) - 0.2
    im = draw_glass(im, (40, 290, W - 40, 866), fill=(10, 14, 22, 206), outline=(248, 196, 72, 210), radius=20, width=1, sheen_u=sheen_u)
    d = ImageDraw.Draw(im)
    d.text((70, 314), "IPC-7525B / J-STD-005 SMT STENCIL CHECKLIST", font=F(MONO_B, 21), fill=GOLD)
    d.line((70, 352, W - 70, 352), fill=(58, 76, 104), width=1)

    rules = [
        ("01", "AREA RATIO >= 0.66 LASER / >= 0.55 NANO", "Prevents paste wall clogging on fine uBGA & 0201 pads", 0.5),
        ("02", "IPC J-STD-005: >= 5 BALLS ACROSS APERTURE", "Use Type 4 (<225 um) or Type 5 (<190 um) — zero jams", 6.2),
        ("03", "QFN WINDOW-PANE: 50 - 75% OPEN AREA", "0.30 mm webs vent flux gas -> < 25% X-ray voids (7095D)", 12.2),
        ("04", "3D SPI VOLUME WINDOW: 70% - 130% TARGET", "Locks print repeatability CoV < 8% before reflow!", 18.0),
    ]
    for i, (num, head, desc, ton) in enumerate(rules):
        ry = 374 + i * 116
        lit = smoothstep(ton, ton + 0.6, tl)
        d.rounded_rectangle((68, ry, W - 68, ry + 98), radius=12,
                            fill=(14, 34, 28) if lit > 0.5 else (12, 17, 26),
                            outline=GREEN if lit > 0.5 else (40, 54, 76), width=2 if lit > 0.5 else 1)
        d.rounded_rectangle((82, ry + 18, 138, ry + 80), radius=9, fill=GOLD if lit > 0.5 else (32, 44, 64))
        draw_center_text(d, 110, ry + 34, num, F(MONO_B, 23), (8, 12, 18) if lit > 0.5 else SLATE)
        d.text((158, ry + 15), head, font=F(FONT_B, 22), fill=WHITE if lit > 0.5 else SLATE)
        d.text((158, ry + 53), desc, font=F(FONT_M, 19), fill=CYAN if lit > 0.5 else DIM)
    return im


# ==============================================================================
# MASTER FRAME DISPATCHER (DUAL-SCENE OPTICAL TRANSITIONS + PRO VFX + CHROME)
# ==============================================================================
def get_chrome_meta(t: float):
    if t < T_A1_END:
        if t < 11.5:
            c1, c2 = "60%+ of SMT defects happen BEFORE a single part is placed", "Right at the stainless-steel solder paste stencil printer!"
        elif t < 21.5:
            c1, c2 = "Pick-and-place is dead-on, reflow is textbook — yet uBGA fails", "Random cold opens & bridging across 0.4 mm pitch pads"
        else:
            c1, c2 = "The hidden culprit most PCB designers never check:", "Stencil Area Ratio (IPC-7525B)!"
        return "ACT 01 · SMT DEFECT #1", "60% FAIL BEFORE REFLOW", "Why fine-pitch solder paste stays stuck in the stencil", c1, c2, (RED if t >= 15.0 else GOLD)
    elif t < T_A2_END:
        tl = t - T_A1_END
        if tl < 18.0:
            c1, c2 = "Solder paste fights a tug-of-war: Pad Area vs Aperture Walls", "Area Ratio = Pad Area / Wall Area = D / (4 * T) for circles"
        elif tl < 37.9:
            c1, c2 = "150 um foil on 240 um pad -> AR = 0.40 (way below 0.66 limit!)", "86% of paste stays clogged · Transfer Efficiency drops to 14%!"
        else:
            c1, c2 = "200x 3D SPI inspection reveals catastrophic starvation:", "Bare gold pads, ragged crescents & 27% volume scatter!"
        return "ACT 02 · AREA RATIO", "THE WALL TUG-OF-WAR", "Live foil thickness scrubber & 200x clogged SPI scan", c1, c2, (RED if tl > 12.0 else CYAN)
    elif t < T_A3_END:
        tl = t - T_A2_END
        if tl < 17.8:
            c1, c2 = "Trap #1: Thick-foil wall clogging (AR < 0.66 on laser SS)", "Rough steel walls rip solder bricks in half -> cold opens"
        elif tl < 35.3:
            c1, c2 = "Trap #2: Violating IPC J-STD-005 5-Ball Rule (Type 3 paste)", "45 um spheres fit only 4.4 balls in 200 um slot -> jammed arch!"
        else:
            c1, c2 = "Trap #3: 100% solid QFN thermal pad aperture", "48% X-ray voids float the QFN upward — lifting outer pins!"
        return "ACT 03 · 3 PRINT TRAPS", "HOW STENCILS KILL YIELD", "Real 500x/800x SEM & 2D X-Ray failure analysis", c1, c2, RED
    elif t < T_A4_END:
        tl = t - T_A3_END
        if tl < 24.4:
            c1, c2 = "Step 1: Drop foil 150 -> 100 um + fluxophobic Nano-Coating", "AR -> 0.60 (>= 0.55 limit) · Transfer jumps 14% -> 86%!"
        elif tl < 42.9:
            c1, c2 = "Step 2: Upgrade Type 3 -> Type 5 powder (15 - 25 um spheres)", "9.6 balls across pad · TE = 87% (91% on Electroformed Ni)!"
        elif tl < 59.9:
            c1, c2 = "Step 3: QFN 2x2 Window-Pane at 64% open area (0.30 mm webs)", "Flux vents cleanly -> X-ray voids drop 48% -> 8% (PASS!)"
        else:
            c1, c2 = "200x pixel-locked 3D SPI inspection side by side:", "Starved 150 um laser steel (left) vs 100 um Nano + T5 (right)"
        tag = "ACT 04 · 200x CALIPER" if tl >= 59.9 else "ACT 04 · IPC-7525B FIX"
        tit = "STARVED vs TEXTBOOK SPI" if tl >= 59.9 else "LOCK 3D SPI IN SPEC"
        sub = "Pixel-locked 200x 0.4 mm uBGA solder paste comparison" if tl >= 59.9 else "3-step stencil foil, nano-coating, powder & window-pane fix"
        return tag, tit, sub, c1, c2, (GREEN if tl >= 24.5 else CYAN)
    else:
        return ("ACT 05 · IPC-7525B RULE", "4 SMT STENCIL NUMBERS",
                "Lock these on every assembly drawing before production",
                "AR >= 0.66 / 0.55 Nano · >= 5 Balls · QFN 50-75% · SPI 70-130%",
                "Save this checklist before your next board hits the SMT line!", GOLD)


def _render_act_world(idx: int, t: float) -> Image.Image:
    if idx == 0: return render_world_act1(t)
    if idx == 1: return render_world_act2(t)
    if idx == 2: return render_world_act3(t)
    if idx == 3: return render_world_act4(t)
    return render_world_act5(t)


def render_frame_at_time(t: float) -> Image.Image:
    world = None
    for i, ct in enumerate(ACT_CUTS):
        if ct - TRANS_HALF <= t <= ct + TRANS_HALF:
            u = (t - (ct - TRANS_HALF)) / (2.0 * TRANS_HALF)
            world = blend_optical_pair(_render_act_world(i, t), _render_act_world(i + 1, t), u)
            break
    if world is None:
        idx = 0 if t < T_A1_END else (1 if t < T_A2_END else (2 if t < T_A3_END else (3 if t < T_A4_END else 4)))
        world = _render_act_world(idx, t)

    shake, ca = 0.0, 0.0
    if 14.95 <= t <= 15.55:
        ev = math.exp(-((t - 15.10) / 0.16) ** 2)
        shake, ca = 5.0 * ev, 2.4 * ev
    elif 68.8 <= t <= 69.4:
        ev = math.exp(-((t - 69.0) / 0.16) ** 2)
        shake, ca = 4.0 * ev, 2.0 * ev

    out = apply_cinema_pro_vfx(world, t, shake_amp=shake, ca_px=ca, bloom_str=0.20)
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
    # D-minor (Acts 1-3 industrial tension) -> D-major (Acts 4-5 precision lock)
    f_3rd = np.where(t_arr < T_A3_END, 174.61, 185.00)
    pad = (0.55 * np.sin(2 * np.pi * 73.42 * t_arr) +
           0.30 * np.sin(2 * np.pi * 110.00 * t_arr + 0.4) +
           0.18 * np.sin(2 * np.pi * f_3rd * t_arr) * (0.55 + 0.45 * np.sin(2 * np.pi * 0.23 * t_arr)))
    beat = np.exp(-((t_arr % 0.5) / 0.035)) * np.sin(2 * np.pi * 440.0 * t_arr) * 0.07
    fade_io = np.clip(t_arr / 1.5, 0.0, 1.0) * np.clip((TOTAL_DUR - t_arr) / 2.2, 0.0, 1.0)
    mg = (0.048 - 0.026 * duck) * fade_io
    mix_L += (pad * 0.95 + beat) * mg
    mix_R += (pad * 1.05 - beat * 0.85) * mg

    rng = np.random.default_rng(2020)

    def add_sfx(t_s: float, kind: str):
        i0 = int(round(t_s * sr))
        if kind == "whoosh":
            dur = int(0.84 * sr)
            ts = np.arange(dur) / sr
            env = np.maximum(0.0, np.sin(np.pi * ts / 0.84)) ** 1.6
            sig = np.convolve(rng.normal(0, 1.0, dur), np.ones(48) / 48.0, mode="same") * env * 0.26
        elif kind == "click":
            dur = int(0.055 * sr)
            ts = np.arange(dur) / sr
            sig = np.exp(-ts / 0.009) * (0.7 * np.sin(2 * np.pi * 1680 * ts) + 0.4 * np.sin(2 * np.pi * 3260 * ts)) * 0.20
        elif kind == "snap":
            dur = int(0.32 * sr)
            ts = np.arange(dur) / sr
            sig = (np.exp(-ts / 0.015) * rng.normal(0, 1.0, dur) * 0.50 +
                   np.exp(-ts / 0.11) * np.sin(2 * np.pi * 64 * ts) * 0.82) * 0.30
        elif kind == "laser":
            dur = int(2.30 * sr)
            ts = np.arange(dur) / sr
            env = np.maximum(0.0, np.sin(np.pi * ts / 2.30))
            sig = env * (0.5 * np.sin(2 * np.pi * (440 + 250 * ts) * ts) + 0.3 * np.sin(2 * np.pi * 1174.7 * ts)) * 0.14
        elif kind == "sonar":
            dur = int(1.90 * sr)
            ts = np.arange(dur) / sr
            sig = np.exp(-ts / 0.62) * (0.65 * np.sin(2 * np.pi * 587.33 * ts) + 0.35 * np.sin(2 * np.pi * 1174.66 * ts)) * 0.18
        else:
            return
        i1 = min(n_tot, i0 + len(sig))
        if i1 > i0:
            mix_L[i0:i1] += sig[: i1 - i0]
            mix_R[i0:i1] += sig[: i1 - i0]

    for ct in ACT_CUTS:
        add_sfx(ct - TRANS_HALF, "whoosh")
    add_sfx(T_A1_END + 37.9 - TRANS_HALF, "whoosh")
    add_sfx(T_A3_END + 59.9 - TRANS_HALF, "whoosh")

    add_sfx(15.05, "snap")
    add_sfx(T_A1_END + 2.50, "click")
    add_sfx(T_A1_END + 38.40, "snap")
    add_sfx(T_A2_END + 1.60, "click")
    add_sfx(T_A2_END + 19.40, "click")
    add_sfx(T_A2_END + 36.90, "click")
    add_sfx(T_A3_END + 2.60, "click")
    add_sfx(T_A3_END + 24.50, "laser")
    add_sfx(T_A3_END + 43.00, "click")
    add_sfx(T_A4_END + 25.65, "sonar")

    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    raw_wav = BUILD_DIR / "audio_raw.wav"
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


def _load_presized(name: str) -> Image.Image:
    im = Image.open(SCENE_DIR / name).convert("RGB")
    tw, th = int(W * 1.20), int(H * 1.20)
    sw, sh = im.size
    sc = max(tw / sw, th / sh)
    nw, nh = int(round(sw * sc)), int(round(sh * sc))
    rs = im.resize((nw, nh), Image.Resampling.LANCZOS)
    x0, y0 = (nw - tw) // 2, (nh - th) // 2
    return rs.crop((x0, y0, x0 + tw, y0 + th))


def _init_worker():
    _G["s1"]       = _load_presized("spi_s1_printer_macro.png")
    _G["s2_sem"]   = _load_presized("spi_s2_aperture_wall_sem.png")
    _G["s2_clog"]  = _load_presized("spi_s2_paste_clogged_macro.png")
    _G["s3_5ball"] = _load_presized("spi_s3_trap2_5ball_jam_sem.png")
    _G["s3_xray"]  = _load_presized("spi_s3_trap3_qfn_void_xray.png")
    _G["s4_clean"] = _load_presized("spi_s4_paste_clean_macro.png")
    _G["s5"]       = _load_presized("spi_s5_hero_qfn_windowpane.png")

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    _G["yy"], _G["xx"] = yy, xx
    top_s = np.clip((330.0 - yy) / 330.0, 0.0, 1.0) * 0.72
    bot_s = np.clip((yy - 1660.0) / 260.0, 0.0, 1.0) * 0.68
    _G["scrim_mul"] = (1.0 - np.maximum(top_s, bot_s))[:, :, None]

    rng = np.random.default_rng(2026)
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
    out_dir = Path("/tmp/spi_preview")
    out_dir.mkdir(parents=True, exist_ok=True)
    times = [
        6.0, 18.0, 30.6,          # Act 1 Scan -> Act 1 uBGA Fail -> Act1->2 Focus-Rack!
        42.0, 62.0, 76.0,         # Act 2A AR=0.68 PASS -> Act 2A AR=0.40 FAIL -> Act 2B 200x Clogged SPI!
        95.0, 114.0, 132.0,       # Act 3: 500x SEM Clog -> 800x SEM 5-Ball Jam -> 2D X-Ray QFN Voids!
        149.0, 167.5, 176.0,      # Act 4A: Step 1 Nano -> LIVE LASER WIPE! -> Step 2 48 Pristine Bricks!
        192.0, 209.5,             # Act 4A: Step 3 QFN Window-Pane -> Act 4B 200x Pixel-Locked Split-Caliper!
        236.0, 245.6,             # Act 5: Hero 2x2 QFN Print + Rule Card -> Golden Sonar Outro!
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
            d.rectangle((0, 0, 128, 30), fill=(0, 0, 0))
            d.text((8, 5), f"t={times[idx]:5.1f}s", font=F(MONO_B, 17), fill=GOLD)
            sheet.paste(thumb, ((j % 4) * tw, (j // 4) * th))
        sheet.save(out_dir / f"sheet_spi_part{si + 1}.jpg", quality=92)
    print(f"Preview complete: 16 frames in {dt:.2f}s ({16.0/dt:.2f} fps single-core) -> /tmp/spi_preview/sheet_spi_part1.jpg & part2.jpg")


def run_full_render():
    t0 = time.time()
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    master_wav = BUILD_DIR / "audio_master_r128.wav"
    print("[1/3] Mixing broadcast audio (voice-00 + score + optical whooshes + SFX + EBU R128)...")
    build_audio_master(master_wav)

    print(f"[2/3] Rendering {TOTAL_FRAMES} frames (1080x1920 @ {FPS}fps, CRF 19) -> {OUT_MP4.name}...")
    cmd = [
        FFMPEG_BIN, "-hide_banner", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-i", "-",
        "-i", str(master_wav),
        "-c:v", "libx264", "-preset", "medium", "-crf", "19",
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
            if done % 600 == 0 or done == TOTAL_FRAMES:
                el = time.time() - t0
                print(f"   {done:4d}/{TOTAL_FRAMES} ({100.0*done/TOTAL_FRAMES:5.1f}%) · {done/el:4.2f} fps · {el:5.1f}s")
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg exited with code {rc}")
    el = time.time() - t0
    print(f"[3/3] DONE! {OUT_MP4} ({OUT_MP4.stat().st_size / (1024*1024):.2f} MiB) in {el:.1f}s ({TOTAL_FRAMES/el:.2f} fps)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    args = ap.parse_args()
    if args.preview:
        run_preview()
    else:
        run_full_render()
