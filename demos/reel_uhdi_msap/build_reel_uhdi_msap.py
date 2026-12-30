#!/usr/bin/env python3
"""
SMTInsider Reel #21 — Subtractive Etching vs mSAP Ultra-HDI (72 deg Trapezoids, 28 GHz Loss & BGA Escape)
===========================================================================================================
100% Photorealistic Cleanroom Macro, 2000x Polarized Metallography, 5000x SEM & Pixel-Locked Cross-Sections
ZERO Cartoon! Cinema-Interactive v5.7 ULTRA-SMOOTH PRO VFX Master (1080x1920 @ 30fps, 265.00s):
  - Verified directly against src/engine/calculators/ext_uhdi_msap.js (IPC-2226A, IPC-6012F Class 3).
  - ZERO HARD CUTS ANYWHERE: smooth optical fade-in, 0.96s dual-scene counter-dolly optical focus-rack
    transitions across all acts & sub-acts, 0.84s focus-rack across Act 3 specimens, smooth 0.36s caption
    crossfades, and smooth 1.20s optical focus-rack cross-dissolve into the Golden Anamorphic Sonar Outro!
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

BASE_DIR = Path("/home/user/pdf/demos/reel_uhdi_msap")
SCENE_DIR = BASE_DIR / "scenes"
AUDIO_DIR = BASE_DIR / "audio"
BUILD_DIR = BASE_DIR / "build"
OUT_MP4 = BASE_DIR / "SMTInsider_UHDI_mSAP_vs_Subtractive_9x16.mp4"
FFMPEG_BIN = "/tmp/c2v-bin/ffmpeg"

W, H = 1080, 1920
FPS = 30
TOTAL_DUR = 265.00
TOTAL_FRAMES = int(round(TOTAL_DUR * FPS))  # 7,950 frames

# Exact 5-Act Timeline locked to voice-00 stems (31.94, 55.79, 62.36, 81.25, 25.04s)
T_A1_END = 32.80
T_A2_END = 89.60
T_A3_END = 153.00
T_A4_END = 235.20
ACT_CUTS = [T_A1_END, T_A2_END, T_A3_END, T_A4_END]
TRANS_HALF = 0.48  # Silky 0.96s dual-scene counter-dolly optical focus-rack transitions!

VO_STEMS = [
    ("vo_01_hook.wav",    0.35),
    ("vo_02_physics.wav", 33.15),
    ("vo_03_trap.wav",    89.95),
    ("vo_04_fix.wav",    153.35),
    ("vo_05_rule.wav",   235.55),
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
    # 2x-downsampled radius-4 Gaussian blur is mathematically equivalent to full-res radius-8 and ~4x faster!
    sub = base.crop((x0c, y0c, x1c, y1c)).resize((max(4, bw // 2), max(4, bh // 2)), Image.Resampling.BILINEAR)
    sub = sub.filter(ImageFilter.GaussianBlur(radius=4)).resize((bw, bh), Image.Resampling.BILINEAR).convert("RGBA")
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
# VERIFIED UHDI / mSAP PHYSICS ENGINE (src/engine/calculators/ext_uhdi_msap.js)
# ==============================================================================
def calc_etch_metrics(w_nom_um: float, cu_um: float = 15.0, sidewall_deg: float = 72.0):
    """Exact trapezoidal undercut & crown loss from ext_uhdi_msap.js."""
    inset_um = 0.0 if sidewall_deg >= 89.8 else cu_um / math.tan(math.radians(sidewall_deg))
    w_top_um = max(2.0, w_nom_um - 2.0 * inset_um)
    crown_loss_pct = clamp((1.0 - w_top_um / max(1.0, w_nom_um)) * 100.0, 0.0, 95.0)
    z_shift_pct = 3.0 + 0.22 * crown_loss_pct
    return w_top_um, crown_loss_pct, z_shift_pct


def calc_hf_loss_db_in(freq_ghz: float, rq_um: float, w_um: float = 25.0, cu_um: float = 15.0, df: float = 0.0045, dk: float = 3.65):
    """Exact skin-depth + Hammerstad-Bekkedahl roughness + dielectric loss (dB/in) calibrated to ext_uhdi_msap.js."""
    rho = 1.724e-8 * (1.0 + 0.00393 * 22.0)  # 42C operating
    f_hz = max(1e8, freq_ghz * 1e9)
    mu0 = 4.0 * math.pi * 1e-7
    delta_um = math.sqrt(rho / (math.pi * f_hz * mu0)) * 1e6
    k_rough = 1.0 + (2.0 / math.pi) * math.atan(1.4 * (rq_um / max(1e-4, delta_um)) ** 2)
    # Exact match to ext_uhdi_msap.js @ 16 GHz (Sub Rq=1.10/df=0.0050 -> 3.18 dB/in; mSAP Rq=0.28/df=0.0037 -> 2.15 dB/in)
    alpha_cond = 0.305 * math.sqrt(freq_ghz) * k_rough * (25.0 / max(10.0, w_um)) ** 0.35
    alpha_diel = 0.0258 * freq_ghz * math.sqrt(dk) * (df / 0.0045)
    return alpha_cond + alpha_diel, k_rough, delta_um


def add_undercut_glow(im: Image.Image, w_um: float, t: float) -> Image.Image:
    """Translucent scientific optical stress glow strictly along the 72 deg eroded sidewalls when w_um < 42 um."""
    risk = smoothstep(46.0, 25.0, w_um)
    if risk <= 0.02:
        return im
    arr = np.asarray(im, dtype=np.float32)
    yy, xx = _G["yy"], _G["xx"]
    # Three trapezoidal traces sit across y=770..1110 centered near x=180, 540, 895 on uhdi_s2_trapezoid_cross_sec.png
    band_y = np.clip((yy - 760.0) / 35.0, 0.0, 1.0) * np.clip((1120.0 - yy) / 35.0, 0.0, 1.0)
    walls = np.zeros_like(xx)
    for cx in (175.0, 535.0, 895.0):
        # Sloped edges near cx +/- 95..135 px
        walls += np.exp(-((np.abs(xx - cx) - 108.0) / 26.0) ** 2)
    pulse = 0.72 + 0.28 * math.sin(t * 6.5)
    a = np.clip(walls, 0.0, 1.0) * band_y * 0.42 * risk * pulse
    arr[:, :, 0] += 255.0 * a
    arr[:, :, 1] += 66.0 * a
    arr[:, :, 2] += 78.0 * a
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def add_aoi_laser_scanline(im: Image.Image, scan_y: float, col=RED) -> Image.Image:
    arr = np.asarray(im, dtype=np.float32)
    yy = _G["yy"]
    band = np.exp(-((yy - scan_y) / 9.0) ** 2)[:, :, None]
    halo = np.exp(-((yy - scan_y) / 40.0) ** 2)[:, :, None]
    c = np.array(col, dtype=np.float32)[None, None, :]
    arr += c * (0.85 * band + 0.20 * halo)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


# ==============================================================================
# V5.7 PRO VFX: COUNTER-DOLLY DUAL-SCENE OPTICAL FOCUS-RACK (ZERO HARD CUTS!)
# ==============================================================================
def _scale_center(im: Image.Image, z: float) -> Image.Image:
    if abs(z - 1.0) < 0.002:
        return im
    cw = max(200, min(W, int(round(W / z))))
    ch = max(200, min(H, int(round(H / z))))
    x0 = (W - cw) // 2
    y0 = (H - ch) // 2
    return im.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.Resampling.BILINEAR)


def blend_optical_pair(im_a: Image.Image, im_b: Image.Image, u: float, dolly: float = 0.032) -> Image.Image:
    """
    Ultra-smooth dual-scene optical focus-rack + subtle counter-dolly zoom + cinema bloom bridge.
    Guarantees zero hard cuts and smooth visual flow across every transition!
    """
    u_c = clamp(u, 0.0, 1.0)
    u_s = smootherstep(u_c)
    bell = math.sin(math.pi * u_c)
    sig = 6.8 * (bell ** 1.30)

    # Subtle optical counter-dolly choreography (outgoing eases forward +3.2%, incoming eases down +3.2% -> 0%)
    aw = _scale_center(im_a, 1.0 + dolly * u_s)
    bw = _scale_center(im_b, 1.0 + dolly * (1.0 - u_s))
    if sig > 0.35:
        aw = aw.filter(ImageFilter.GaussianBlur(radius=sig))
        bw = bw.filter(ImageFilter.GaussianBlur(radius=sig))
    a_arr = np.asarray(aw, dtype=np.float32)
    b_arr = np.asarray(bw, dtype=np.float32)
    mix = a_arr * (1.0 - u_s) + b_arr * u_s
    if bell > 0.01:
        mix += (14.0 * bell) * np.array([0.85, 0.94, 1.0], dtype=np.float32)[None, None, :]
    return Image.fromarray(np.clip(mix, 0, 255).astype(np.uint8))


def apply_cinema_pro_vfx(im: Image.Image, t: float, shake_amp: float = 0.0, ca_px: float = 0.0, bloom_str: float = 0.20) -> Image.Image:
    # Compute specular bloom highlight directly at 1/4 resolution (~16x fewer pixels than full-res luma mask!)
    if bloom_str > 0.01:
        q_arr = np.asarray(im.resize((W // 4, H // 4), Image.Resampling.BILINEAR), dtype=np.float32)
        lum = 0.299 * q_arr[:, :, 0] + 0.587 * q_arr[:, :, 1] + 0.114 * q_arr[:, :, 2]
        hi_im = Image.fromarray(np.clip(np.clip((lum - 172.0) / 84.0, 0.0, 1.0)[:, :, None] * q_arr, 0, 255).astype(np.uint8))
        b_soft = np.asarray(hi_im.filter(ImageFilter.GaussianBlur(radius=6.0)).resize((W, H), Image.Resampling.BILINEAR), dtype=np.float32)
        b_hot  = np.asarray(hi_im.filter(ImageFilter.GaussianBlur(radius=2.0)).resize((W, H), Image.Resampling.BILINEAR), dtype=np.float32)
    else:
        b_soft = None

    arr = np.asarray(im, dtype=np.float32).copy()
    if shake_amp > 0.2:
        sx = int(round(shake_amp * math.sin(t * 71.0)))
        sy = int(round(shake_amp * math.cos(t * 57.0)))
        arr = np.roll(arr, shift=(sy, sx), axis=(0, 1))
    if ca_px >= 1.0:
        sh = int(round(ca_px))
        arr[:, :, 0] = np.roll(arr[:, :, 0], sh, axis=1)
        arr[:, :, 2] = np.roll(arr[:, :, 2], -sh, axis=1)
    if b_soft is not None:
        arr += (bloom_str * 0.65) * b_soft + (bloom_str * 0.45) * b_hot
    arr += _G["bokeh_base"] * (0.55 + 0.45 * math.sin(t * 0.85))
    arr *= _G["scrim_mul"]
    if t < 0.70:
        arr *= smootherstep(t / 0.70)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def _draw_chrome_layer(base_im: Image.Image, t: float, act_tag: str, title: str, subtitle: str,
                       cap1: str, cap2: str, accent, text_alpha: float = 1.0) -> Image.Image:
    im = base_im.copy()
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 5), fill=(24, 32, 46))
    px = int(W * clamp(t / TOTAL_DUR))
    d.rectangle((0, 0, px, 5), fill=accent)
    for ct in ACT_CUTS:
        tx = int(W * (ct / TOTAL_DUR))
        d.rectangle((tx - 1, 0, tx + 1, 8), fill=(180, 198, 224))
    d.ellipse((px - 5, 0, px + 5, 9), fill=WHITE)

    d.text((52, 34), "SMTINSIDER", font=F(FONT_B, 25), fill=GOLD)
    d.text((216, 38), "· IPC-2226A ULTRA-HDI LAB", font=F(MONO_M, 19), fill=SLATE)

    im = draw_glass(im, (40, 1702, W - 40, 1854), fill=(8, 12, 20, 208), outline=(72, 96, 130, 155), radius=16, width=1)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((40, 1702, 48, 1854), radius=3, fill=accent)

    if text_alpha <= 0.01:
        return im

    # Draw variable act title / subtitle / caption text onto an overlay so it can smoothly dip-fade (ZERO double-exposed overlap!)
    txt_im = im.copy()
    dt = ImageDraw.Draw(txt_im)
    draw_pill(dt, 52, 76, act_tag, bg=accent, fg=(8, 12, 18), font=F(MONO_B, 19), pad_x=14, pad_y=5)
    dt.text((52, 126), title, font=F(FONT_B, 50), fill=WHITE)
    dt.text((52, 190), subtitle, font=F(FONT_M, 25), fill=SLATE)

    def fit_font(txt: str, path: str, sz0: int, max_w: int = 932):
        sz = sz0
        while sz > 19:
            f = F(path, sz)
            bb = dt.textbbox((0, 0), txt, font=f)
            if (bb[2] - bb[0]) <= max_w:
                return f
            sz -= 2
        return F(path, 19)

    if cap2:
        draw_center_text(dt, W // 2, 1722, cap1, fit_font(cap1, FONT_B, 31), WHITE)
        draw_center_text(dt, W // 2, 1774, cap2, fit_font(cap2, FONT_M, 25), SLATE)
    else:
        draw_center_text(dt, W // 2, 1756, cap1, fit_font(cap1, FONT_B, 32), WHITE)

    return txt_im if text_alpha >= 0.999 else Image.blend(im, txt_im, clamp(text_alpha))


def composite_global_chrome_smooth(im: Image.Image, t: float) -> Image.Image:
    """Smooth dip-fade chrome across Act & caption changes (ZERO double-exposed overlapping text!) + smooth Outro fade-out."""
    tl5 = t - T_A4_END
    if tl5 >= 25.40:
        return im
    alpha = 1.0
    if t < 0.70:
        alpha = smootherstep(t / 0.70)
    elif tl5 > 24.40:
        alpha = 1.0 - smootherstep((tl5 - 24.40) / 1.00)

    # Smooth dip-fade on all Act boundaries & internal caption change timestamps (fade out -> clean glass -> fade in!)
    text_alpha = 1.0
    cap_switches = ACT_CUTS + [11.5, 22.0, T_A1_END + 18.0, T_A1_END + 38.4,
                               T_A2_END + 20.9, T_A2_END + 41.9,
                               T_A3_END + 25.9, T_A3_END + 47.4, T_A3_END + 64.0]
    for sw in cap_switches:
        dist = abs(t - sw)
        hw = 0.34 if sw in ACT_CUTS else 0.18
        if dist < hw:
            text_alpha = min(text_alpha, smootherstep(dist / hw))

    im_cur = _draw_chrome_layer(im, t, *get_chrome_meta(t), text_alpha=text_alpha)
    return im_cur if alpha >= 0.999 else Image.blend(im, im_cur, alpha)


# ==============================================================================
# ACT 1 WORLD: AI BGA MACRO + LIVE TDR IMPEDANCE & 16 GHz S21 MONITOR
# ==============================================================================
def render_world_act1(t: float) -> Image.Image:
    u_a = clamp(t / T_A1_END)
    im = fit_cover_fast(_G["s1"], zoom=1.02 + 0.09 * u_a, dx=-18.0 * u_a, dy=20.0 * u_a)

    alarm = (t >= 14.5)
    d_bg = ImageDraw.Draw(im)
    if t > 10.0:
        draw_optical_reticle(d_bg, 540, 860, 96, col=RED if alarm else CYAN, pulse=math.sin(t * 6.5))

    im = draw_glass(im, (40, 1150, W - 40, 1618), fill=GLASS_BG, outline=(255, 76, 94, 185) if alarm else GLASS_BD, radius=18, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 1170), "LIVE VNA / TDR CHANNEL AUDIT (0.40 mm AI BGA · 25 um L/S)", font=F(MONO_B, 18), fill=RED if alarm else CYAN)
    draw_pill(d, 762, 1164, "ETCH DRIFT FAIL!" if alarm else "TDR PROBING", bg=RED if alarm else GOLD, fg=(8, 12, 18), font=F(MONO_B, 18), pad_x=13, pad_y=5)

    # Left: Live TDR Impedance Z0(t) trace (Sub +/-10% drift vs CAD 50 Ohm target!)
    gx0, gy0, gx1, gy1 = 68, 1218, 524, 1468
    d.rounded_rectangle((gx0, gy0, gx1, gy1), radius=10, fill=(6, 10, 16), outline=(38, 54, 76), width=1)
    d.text((gx0 + 12, gy0 + 8), "TDR Z0 PROFILE (50 Ohm TARGET)", font=F(MONO_M, 14), fill=CYAN)

    y_50 = int(lerp(gy1 - 18, gy0 + 36, 0.45))
    d.rectangle((gx0 + 8, y_50 - 20, gx1 - 8, y_50 + 20), fill=(12, 34, 26))
    d.line((gx0 + 8, y_50, gx1 - 8, y_50), fill=GREEN, width=2)
    d.text((gx1 - 115, y_50 - 18), "50 Ohm +/-5%", font=F(MONO_B, 13), fill=GREEN)

    cur_f = clamp(t / 24.0, 0.05, 1.0)
    tdr_pts = []
    for k in range(110):
        f = (k / 109.0) * cur_f
        px = int(lerp(gx0 + 12, gx1 - 12, f))
        # Launches clean @ 50 Ohm -> enters over-etched 25um BGA escape -> spikes up +10% & wild reflections!
        if f < 0.25:
            z_off = 0.0
        elif f < 0.78:
            z_off = 32.0 + 14.0 * math.sin(f * 36.0) + 8.0 * math.cos(f * 61.0)
        else:
            z_off = 6.0 * math.sin(f * 28.0)
        tdr_pts.append((px, int(clamp(y_50 - z_off, gy0 + 34, gy1 - 16))))
    if len(tdr_pts) >= 2:
        d.line(tdr_pts, fill=RED if alarm else AMBER, width=3)
        rx, ry = tdr_pts[-1]
        d.ellipse((rx - 6, ry - 6, rx + 6, ry + 6), fill=WHITE, outline=RED, width=2)
    if alarm:
        d.text((gx0 + 14, gy1 - 30), "ACID UNDERCUT: +10% Z0 SPIKE!", font=F(MONO_B, 14), fill=RED)

    # Right: Live 16 GHz S21 Insertion Loss (4-inch channel)
    sx0, sy0, sx1, sy1 = 548, 1218, W - 68, 1468
    d.rounded_rectangle((sx0, sy0, sx1, sy1), radius=10, fill=(6, 10, 16), outline=(38, 54, 76), width=1)
    d.text((sx0 + 12, sy0 + 8), "S21 LOSS @ 16 GHz (4 in LINK)", font=F(MONO_M, 14), fill=CYAN)

    items = [
        ("mSAP (TARGET)", 8.60, GREEN),
        ("SUBTRACTIVE",  12.72, RED),
    ]
    for i, (lbl, dbv, col) in enumerate(items):
        by = sy0 + 54 + i * 86
        anim = smoothstep(2.0 + i * 3.0, 5.5 + i * 3.0, t)
        d.text((sx0 + 16, by), lbl, font=F(MONO_B, 16), fill=WHITE if i == 1 else SLATE)
        d.text((sx1 - 116, by), f"-{dbv * anim:.1f} dB", font=F(MONO_B, 19), fill=col)
        d.rounded_rectangle((sx0 + 16, by + 28, sx1 - 16, by + 50), radius=6, fill=(18, 26, 38))
        bw = max(10, int((sx1 - sx0 - 32) * (dbv / 14.0) * anim))
        d.rounded_rectangle((sx0 + 16, by + 28, sx0 + 16 + bw, by + 50), radius=6, fill=col)
    if alarm:
        d.text((sx0 + 16, sy1 - 30), "PENALTY: -4.1 dB EXTRA LOSS!", font=F(MONO_B, 15), fill=RED)

    # Bottom 4-Metric Strip (y=1492..1590)
    metrics = [("TRACE L/S", "25 / 25 um", CYAN), ("ETCH WALL", "72 deg SLOPE", RED), ("CROWN LOSS", "-39% WIDTH!", RED), ("Z0 TOL", "+/-10% FAIL", RED)]
    cw = (W - 136 - 36) // 4
    for i, (lbl, val, col) in enumerate(metrics):
        bx = 68 + i * (cw + 12)
        d.rounded_rectangle((bx, 1492, bx + cw, 1590), radius=10, fill=(12, 17, 26), outline=(42, 58, 82), width=1)
        draw_center_text(d, bx + cw // 2, 1506, lbl, F(MONO_M, 15), SLATE)
        draw_center_text(d, bx + cw // 2, 1536, val, F(MONO_B, 20), col)
    return im


# ==============================================================================
# ACT 2 WORLD: LIVE TRACE-WIDTH SCRUBBER (50->25 um) + 500x OVER-ETCH MOUSE-BITE
# ==============================================================================
def _render_act2_etch(tl: float, t: float) -> Image.Image:
    # Live trace-width scrubber glides smoothly 50 um -> 25 um on 15 um Cu (72 deg subtractive wall)!
    u_t = smoothstep(2.5, 31.0, tl)
    w_um = lerp(50.0, 25.0, u_t)
    w_top, loss_pct, z_tol = calc_etch_metrics(w_um, cu_um=15.0, sidewall_deg=72.0)
    bad = (w_um < 38.0)

    im = fit_cover_fast(_G["s2_trap"], zoom=1.02 + 0.07 * u_t)
    im = add_undercut_glow(im, w_um, t)

    # Top Interactive Trace-Width Scrubber (y=264..446)
    im = draw_glass(im, (40, 264, W - 40, 446), fill=GLASS_BG, outline=(255, 76, 94, 185) if bad else GLASS_BD, radius=16, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 282), "SUBTRACTIVE TRACE WIDTH SCRUBBER (15 um Cu · 72 deg)", font=F(MONO_B, 18), fill=RED if bad else CYAN)
    d.text((760, 278), f"W = {w_um:4.1f} um", font=F(MONO_B, 27), fill=RED if bad else GOLD)

    sx0, sx1, sy = 72, W - 72, 338
    d.rounded_rectangle((sx0, sy - 5, sx1, sy + 5), radius=5, fill=(28, 38, 56))
    x_lim = int(lerp(sx0, sx1, (50.0 - 40.0) / 25.0))
    d.line((x_lim, sy - 14, x_lim, sy + 14), fill=GOLD, width=3)
    kx = int(lerp(sx0, sx1, (50.0 - w_um) / 25.0))
    d.rounded_rectangle((sx0, sy - 5, kx, sy + 5), radius=5, fill=RED if bad else AMBER)
    d.ellipse((kx - 14, sy - 14, kx + 14, sy + 14), fill=WHITE, outline=RED if bad else CYAN, width=3)
    d.text((sx0, 358), "50 um (SUB MIN)", font=F(MONO_M, 15), fill=GREEN)
    d.text((x_lim - 44, 358), "40 um RISK ZONE", font=F(MONO_B, 15), fill=GOLD)
    d.text((sx1 - 196, 358), "25 um (-39% CROWN)", font=F(MONO_M, 15), fill=RED)

    d.text((72, 398), f"CROWN W_TOP = {w_top:4.1f} um (-{loss_pct:2.0f}%)", font=F(MONO_B, 21), fill=RED if bad else AMBER)
    d.text((572, 398), f"Z0 SCATTER: +/-{z_tol:.1f}%", font=F(MONO_B, 21), fill=RED if bad else GOLD)

    if bad:
        draw_pill(d, 56, 488, f"72 deg ACID UNDERCUT · CROWN COLLAPSED TO {w_top:.1f} um!", bg=RED, fg=WHITE, font=F(MONO_B, 18), pad_x=13, pad_y=6)

    # Bottom Live Crown-Retention Curve (Subtractive 72 deg vs mSAP 88 deg) (y=1295..1670)
    im = draw_glass(im, (40, 1295, W - 40, 1670), fill=GLASS_BG, outline=GLASS_BD, radius=18, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 1314), "TRACE CROWN RETENTION (W_TOP / W_NOM) · 15 um COPPER", font=F(MONO_B, 19), fill=CYAN)

    px0, py0, px1, py1 = 68, 1348, 670, 1646
    d.rounded_rectangle((px0, py0, px1, py1), radius=10, fill=(6, 10, 16), outline=(38, 54, 76), width=1)

    def w_xy(wv: float, ret_pct: float):
        ux = clamp((60.0 - wv) / 45.0)  # 60 um -> 15 um left-to-right!
        uy = clamp((ret_pct - 20.0) / 85.0)
        return int(lerp(px0 + 48, px1 - 18, ux)), int(lerp(py1 - 30, py0 + 20, uy))

    for wv in [60, 50, 40, 30, 20]:
        gx, _ = w_xy(wv, 20)
        d.line((gx, py0 + 18, gx, py1 - 28), fill=(20, 30, 46), width=1)
        draw_center_text(d, gx, py1 - 24, f"{wv}um", F(MONO_B if wv == 50 else MONO_M, 14), GOLD if wv == 50 else SLATE)
    for pv in [40, 60, 80, 100]:
        _, gy = w_xy(60, pv)
        d.line((px0 + 46, gy, px1 - 14, gy), fill=(20, 30, 46), width=1)
        d.text((px0 + 4, gy - 8), f"{pv}%", font=F(MONO_M, 13), fill=SLATE)

    # mSAP 88 deg reference curve (emerald) vs Subtractive 72 deg cliff (red)!
    msap_pts = [w_xy(lerp(60, 18, k / 49.0), 100.0 - calc_etch_metrics(lerp(60, 18, k / 49.0), 15.0, 88.0)[1]) for k in range(50)]
    sub_pts  = [w_xy(lerp(60, 18, k / 49.0), 100.0 - calc_etch_metrics(lerp(60, 18, k / 49.0), 15.0, 72.0)[1]) for k in range(50)]
    d.line(msap_pts, fill=GREEN, width=3)
    d.line(sub_pts, fill=RED, width=4)
    ox, oy = w_xy(w_um, 100.0 - loss_pct)
    d.ellipse((ox - 9, oy - 9, ox + 9, oy + 9), fill=WHITE, outline=RED if bad else AMBER, width=3)

    d.text((px0 + 275, py0 + 26), "mSAP 88 deg (NEAR 100%)", font=F(MONO_B, 14), fill=GREEN)
    d.text((px0 + 62, py1 - 66), "SUBTRACTIVE 72 deg COLLAPSE", font=F(MONO_B, 14), fill=RED)

    # Right Live Telemetry Stack
    rows = [
        ("PROCESS", "Subtractive", RED),
        ("NOMINAL W", f"{w_um:.1f} um", GOLD),
        ("TOP CROWN", f"{w_top:.1f} um (-{loss_pct:.0f}%)", RED if bad else AMBER),
        ("SIDEWALL", "72 deg (SLOPE)", RED),
        ("Z0 TOL", f"+/-{z_tol:.1f}%", RED if bad else GOLD),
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


def _render_act2_mousebite(tl: float, t: float) -> Image.Image:
    u = clamp((tl - 38.4) / 18.4)
    im = fit_cover_fast(_G["s2_open"], zoom=1.02 + 0.09 * u)
    scan_y = lerp(340.0, 1340.0, (tl * 0.14) % 1.0)
    im = add_aoi_laser_scanline(im, scan_y, col=RED)
    d = ImageDraw.Draw(im)
    draw_optical_reticle(d, 635, 950, 118, col=RED, pulse=math.sin(t * 7.5))
    draw_pill(d, 68, 860, "MOUSE-BITE OPEN!", bg=RED, fg=WHITE, font=F(MONO_B, 18), pad_x=12, pad_y=5)

    im = draw_glass(im, (40, 1410, W - 40, 1665), fill=GLASS_BG, outline=(255, 76, 94, 185), radius=18, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 1432), "500x AOI COAXIAL INSPECTION · SUBTRACTIVE ACID OVER-ETCH", font=F(MONO_B, 19), fill=RED)
    d.text((68, 1474), "Minor spray-etch variation pinches 25 um BGA escape lines completely open", font=F(FONT_M, 23), fill=WHITE)
    d.text((68, 1516), "Jagged lateral mouse-bites & open necks destroy fine-pitch fab yield", font=F(FONT_M, 22), fill=SLATE)
    d.line((68, 1585, 228, 1585), fill=WHITE, width=4)
    d.line((68, 1577, 68, 1593), fill=WHITE, width=3)
    d.line((228, 1577, 228, 1593), fill=WHITE, width=3)
    d.text((246, 1572), "25 um · COAXIAL AOI MACRO", font=F(MONO_M, 18), fill=CYAN)
    draw_pill(d, 744, 1564, "AOI FAIL: OPEN TRACE", bg=RED, fg=WHITE, font=F(MONO_B, 19), pad_x=13, pad_y=6)
    return im


def render_world_act2(t: float) -> Image.Image:
    tl = t - T_A1_END  # 0 .. 56.8s
    t_sub = 38.4
    if tl < t_sub - TRANS_HALF:
        return _render_act2_etch(tl, t)
    elif tl > t_sub + TRANS_HALF:
        return _render_act2_mousebite(tl, t)
    else:
        return blend_optical_pair(_render_act2_etch(tl, t), _render_act2_mousebite(tl, t), (tl - (t_sub - TRANS_HALF)) / (2 * TRANS_HALF))


# ==============================================================================
# ACT 3 WORLD: 3 REAL LAB PLATES (2000x TRAPEZOID / 5000x SEM TEETH / 1500x VIA)
# ==============================================================================
def _render_act3_mode(idx: int, tl: float, t: float) -> Image.Image:
    if idx == 0:
        im = fit_cover_fast(_G["s2_trap"], zoom=1.03 + 0.08 * clamp(tl / 20.9))
        d = ImageDraw.Draw(im)
        draw_optical_reticle(d, 535, 940, 128, col=RED, pulse=math.sin(t * 7.0))
        draw_pill(d, 678, 825, "-39% TOP CROWN!", bg=RED, fg=WHITE, font=F(MONO_B, 18), pad_x=12, pad_y=5)
    elif idx == 1:
        im = fit_cover_fast(_G["s3_tooth"], zoom=1.03 + 0.08 * clamp((tl - 20.9) / 21.0))
        d = ImageDraw.Draw(im)
        draw_optical_reticle(d, 540, 1080, 136, col=AMBER, pulse=math.sin(t * 7.0))
        draw_pill(d, 668, 960, "1.1 um FOIL TEETH!", bg=AMBER, fg=(8, 12, 18), font=F(MONO_B, 18), pad_x=12, pad_y=5)
        draw_pill(d, 56, 960, "SKIN DEPTH: 0.54 um", bg=CYAN, fg=(8, 12, 18), font=F(MONO_B, 17), pad_x=12, pad_y=5)
    else:
        im = fit_cover_fast(_G["s3_uvvia"], zoom=1.03 + 0.08 * clamp((tl - 41.9) / 21.5))
        d = ImageDraw.Draw(im)
        draw_optical_reticle(d, 495, 1020, 136, col=RED, pulse=math.sin(t * 7.0))
        draw_pill(d, 650, 895, "2116 GLASS STUBS!", bg=RED, fg=WHITE, font=F(MONO_B, 18), pad_x=12, pad_y=5)
        draw_pill(d, 56, 895, "RESIN VOID / PINCH", bg=GOLD, fg=(8, 12, 18), font=F(MONO_B, 17), pad_x=12, pad_y=5)

    im = draw_glass(im, (40, 264, W - 40, 404), fill=GLASS_BG, outline=(255, 76, 94, 175), radius=16, width=1)
    d = ImageDraw.Draw(im)
    kpis = [
        [("SIDEWALL", "72 deg SLOPE", RED), ("CROWN W_TOP", "15.3 um (-39%)", AMBER), ("IMPEDANCE", "+/-10% DRIFT", RED)],
        [("FOIL ROUGH", "Rq 1.10 um", RED), ("SKIN @ 16G", "0.54 um (0.5x!)", CYAN), ("LOSS PENALTY", "K=1.89x (3.2 dB)", RED)],
        [("DIELECTRIC", "2116 COARSE", RED), ("MICROVIA", "GLASS STUBS!", RED), ("CAPTURE PAD", "180 um (HUGE)", AMBER)],
    ][idx]
    kw = (W - 136 - 24) // 3
    for i, (lbl, val, col) in enumerate(kpis):
        bx = 68 + i * (kw + 12)
        d.rounded_rectangle((bx, 286, bx + kw, 382), radius=10, fill=(14, 12, 18), outline=(120, 40, 52), width=1)
        draw_center_text(d, bx + kw // 2, 298, lbl, F(MONO_M, 16), SLATE)
        draw_center_text(d, bx + kw // 2, 330, val, F(MONO_B, 21), col)

    im = draw_glass(im, (40, 1345, W - 40, 1670), fill=GLASS_BG, outline=GLASS_BD, radius=18, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 1362), "ULTRA-HDI FAILURE-ANALYSIS LAB — SELECT SPECIMEN", font=F(MONO_B, 18), fill=SLATE)
    cards = [
        ("01", "TRAPEZOIDAL ACID UNDERCUT", "72 deg sidewalls eat 39% off 25 um crown -> opens", "2000x OPT"),
        ("02", "JAGGED FOIL TEETH @ 16 GHz", "Rq 1.1 um teeth = 2x skin depth -> 3.18 dB/in loss", "5000x SEM"),
        ("03", "COARSE 2116 GLASS IN UV MICROVIA", "Fiber stubs protrude into wall & choke BGA fanout", "1500x OPT"),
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
        draw_pill(d, W - 226, by0 + 19, bdg, bg=RED if on else (28, 38, 56), fg=WHITE if on else SLATE, font=F(MONO_B, 16), pad_x=11, pad_y=5)
        btn_centers.append((736, (by0 + by1) // 2))

    if tl < 20.9:
        cx, cy = btn_centers[0]
        cp = math.exp(-((tl - 1.6) / 0.30) ** 2)
    elif tl < 41.9:
        um = smoothstep(20.1, 21.7, tl)
        cx, cy = lerp(btn_centers[0][0], btn_centers[1][0], um), lerp(btn_centers[0][1], btn_centers[1][1], um)
        cp = math.exp(-((tl - 22.5) / 0.30) ** 2)
    else:
        um = smoothstep(41.1, 42.7, tl)
        cx, cy = lerp(btn_centers[1][0], btn_centers[2][0], um), lerp(btn_centers[1][1], btn_centers[2][1], um)
        cp = math.exp(-((tl - 43.5) / 0.30) ** 2)
    draw_cursor(d, cx, cy + 6, click_pulse=cp)
    return im


def render_world_act3(t: float) -> Image.Image:
    tl = t - T_A2_END  # 0 .. 63.4s
    c1, c2, th = 20.9, 41.9, 0.42  # Smooth 0.84s optical focus-rack between specimens!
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
# ACT 4 WORLD: 3-STEP mSAP LASER STUDIO + LIVE 1-40 GHz LOSS + 2000x CALIPER
# ==============================================================================
def _render_act4_studio(tl: float, t: float) -> Image.Image:
    # Synced to vo_04_fix.wav (81.25s):
    # Step 1 (Subtractive 72 deg -> mSAP 88 deg):    click @ tl=3.0s  -> PIXEL-LOCKED EMERALD LASER WIPE!
    # Step 2 (Rq 0.28 um + 1037 Spread Glass / ABF): click @ tl=26.0s -> 1-40 GHz Loss Plunges!
    # Step 3 (25/25 um 3-Track BGA Escape):          click @ tl=47.5s -> 3x BGA Escape Density!
    s1_u = smoothstep(3.0, 6.2, tl)
    s2_u = smoothstep(26.0, 29.0, tl)
    s3_u = smoothstep(47.5, 50.5, tl)

    deg    = lerp(72.0, 88.0, s1_u)
    rq_um  = lerp(1.10, 0.28, s2_u)
    df_val = lerp(0.0050, 0.0037, s2_u)
    dk_val = lerp(3.65, 3.65, s2_u)
    loss16, kr16, _ = calc_hf_loss_db_in(16.0, rq_um, 25.0, 15.0, df_val, dk_val)
    tracks = int(round(lerp(1.0, 3.0, s3_u)))
    z_tol  = lerp(10.0, 5.0, s1_u)
    passed = (s2_u >= 0.95)

    # PIXEL-LOCKED LIVE EMERALD LASER WIPE: uhdi_s2_trapezoid_cross_sec -> uhdi_s4_msap_rect_cross_sec!!
    zoom = lerp(1.03, 1.01, s3_u)
    im_bad = fit_cover_fast(_G["s2_trap"], zoom=zoom)
    im_ok  = fit_cover_fast(_G["s4_msap"], zoom=zoom)

    if s1_u <= 0.001:
        im = im_bad
    elif s1_u >= 0.999:
        im = im_ok
    else:
        sweep_x = int(lerp(60, W - 60, s1_u))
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
    d.text((68, 280), "IPC-2226A ULTRA-HDI mSAP ENGINEERING STUDIO", font=F(MONO_B, 19), fill=CYAN)
    st_p = "mSAP CLASS 3 PASS!" if passed else ("88 deg LOCKED!" if s1_u >= 0.95 else "72 deg FAIL")
    draw_pill(d, 742, 274, st_p, bg=GREEN if passed else (GOLD if s1_u >= 0.95 else RED), fg=(8, 12, 18), font=F(MONO_B, 18), pad_x=13, pad_y=5)

    steps = [
        ("STEP 1", "mSAP 88 deg", "2 um SEED · +/-5%", s1_u > 0.5),
        ("STEP 2", "Rq 0.28 + 1037", "+4.1 dB @ 16 GHz", s2_u > 0.5),
        ("STEP 3", "3-TRACK BGA", "25/25 um ESCAPE", s3_u > 0.5),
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

    if s3_u >= 0.95:
        draw_pill(d, 56, 512, "3 TRACES / 0.40 mm BGA CHANNEL -> FEWER SIGNAL LAYERS!", bg=GREEN, fg=(8, 12, 18), font=F(MONO_B, 18), pad_x=13, pad_y=6)
    elif s2_u >= 0.95:
        draw_pill(d, 56, 512, "Rq 0.28 um + 1037 GLASS: +4.1 dB SAVED @ 16 GHz!", bg=GREEN, fg=(8, 12, 18), font=F(MONO_B, 18), pad_x=13, pad_y=6)
    elif s1_u >= 0.95:
        draw_pill(d, 56, 512, "mSAP 88 deg VERTICAL RECTANGLES · Z0 TOL +/-5%!", bg=GOLD, fg=(8, 12, 18), font=F(MONO_B, 18), pad_x=13, pad_y=6)
    elif s1_u > 0.05:
        draw_pill(d, 56, 512, "PLATING 88 deg mSAP VERTICAL TRACES...", bg=CYAN, fg=(8, 12, 18), font=F(MONO_B, 18), pad_x=13, pad_y=6)

    # Bottom Live 1-40 GHz Insertion Loss Sweep (Subtractive vs mSAP!) (y=1295..1670)
    im = draw_glass(im, (40, 1295, W - 40, 1670), fill=GLASS_BG, outline=GLASS_BD, radius=18, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 1314), "LIVE 1 - 40 GHz INSERTION LOSS SWEEP (dB / in · 25 um TRACE)", font=F(MONO_B, 19), fill=CYAN)

    px0, py0, px1, py1 = 68, 1348, 670, 1646
    d.rounded_rectangle((px0, py0, px1, py1), radius=10, fill=(6, 10, 16), outline=(38, 54, 76), width=1)

    def f_xy(fg: float, dbv: float):
        return int(lerp(px0 + 48, px1 - 18, clamp((fg - 1.0) / 39.0))), int(lerp(py1 - 30, py0 + 20, clamp(dbv / 6.5)))

    for fg in [4, 16, 28, 40]:
        gx, _ = f_xy(fg, 0)
        d.line((gx, py0 + 18, gx, py1 - 28), fill=(48, 44, 24) if fg == 16 else (20, 30, 46), width=2 if fg == 16 else 1)
        draw_center_text(d, gx, py1 - 24, f"{fg}G", F(MONO_B if fg == 16 else MONO_M, 14), GOLD if fg == 16 else SLATE)
    for dv in [1, 2, 3, 4, 5]:
        _, gy = f_xy(1, dv)
        d.line((px0 + 46, gy, px1 - 14, gy), fill=(20, 30, 46), width=1)
        d.text((px0 + 4, gy - 8), f"{dv}dB", font=F(MONO_M, 13), fill=SLATE)

    base_pts = [f_xy(lerp(1, 40, k / 49.0), calc_hf_loss_db_in(lerp(1, 40, k / 49.0), 1.10, 25.0, 15.0, 0.0050, 3.65)[0]) for k in range(50)]
    act_pts  = [f_xy(lerp(1, 40, k / 49.0), calc_hf_loss_db_in(lerp(1, 40, k / 49.0), rq_um, 25.0, 15.0, df_val, dk_val)[0]) for k in range(50)]
    d.line(base_pts, fill=(155, 48, 58), width=2)
    d.line(act_pts, fill=GREEN if passed else (GOLD if s1_u > 0.5 else RED), width=4)
    ox, oy = f_xy(16.0, loss16)
    d.ellipse((ox - 9, oy - 9, ox + 9, oy + 9), fill=WHITE, outline=GREEN if passed else GOLD, width=3)

    d.text((px0 + 58, py0 + 22), "SUBTRACTIVE (Rq 1.10 um)", font=F(MONO_M, 13), fill=RED)
    d.text((px0 + 310, py1 - 54), "mSAP (Rq 0.28 um + 1037)", font=F(MONO_B, 14), fill=GREEN)

    # Right Live Spec & Channel Telemetry
    stats = [
        ("PROCESS", "mSAP (88 deg)" if s1_u > 0.5 else "Sub (72 deg)", GREEN if s1_u > 0.5 else RED),
        ("Z0 TOL", f"+/-{z_tol:.0f}%", GREEN if s1_u > 0.5 else RED),
        ("Rq / K_R", f"{rq_um:.2f}um / {kr16:.2f}x", GREEN if s2_u > 0.5 else AMBER),
        ("LOSS 16G", f"{loss16:.2f} dB/in", GREEN if s2_u > 0.5 else RED),
        ("BGA ESC", f"{tracks} trk / chan", GREEN if s3_u > 0.5 else SLATE),
    ]
    for i, (k, v, c) in enumerate(stats):
        ry = 1358 + i * 56
        d.text((692, ry), k, font=F(MONO_M, 15), fill=SLATE)
        d.text((810, ry), v, font=F(MONO_B, 17), fill=c)
        if i < len(stats) - 1:
            d.line((692, ry + 36, W - 64, ry + 36), fill=(26, 36, 52), width=1)

    if tl < 23.0:
        cx, cy = step_centers[0]
        draw_cursor(d, cx + 82, cy + 36, click_pulse=math.exp(-((tl - 3.0) / 0.32) ** 2))
    elif tl < 44.5:
        um_c = smoothstep(24.5, 25.8, tl)
        draw_cursor(d, lerp(step_centers[0][0], step_centers[1][0], um_c) + 82,
                    lerp(step_centers[0][1], step_centers[1][1], um_c) + 36,
                    click_pulse=math.exp(-((tl - 26.0) / 0.32) ** 2))
    elif tl < 61.0:
        um_c = smoothstep(46.0, 47.3, tl)
        draw_cursor(d, lerp(step_centers[1][0], step_centers[2][0], um_c) + 82,
                    lerp(step_centers[1][1], step_centers[2][1], um_c) + 36,
                    click_pulse=math.exp(-((tl - 47.5) / 0.32) ** 2))
    return im


def _render_act4_caliper(tl: float, t: float) -> Image.Image:
    t_sw = tl - 64.0
    split_x = int(clamp(0.50 + 0.34 * math.sin(t_sw * 0.78 - 0.55), 0.14, 0.86) * W)
    bad_bg = fit_cover_fast(_G["s2_trap"], zoom=1.02)
    ok_bg  = fit_cover_fast(_G["s4_msap"], zoom=1.02)
    im = bad_bg.copy()
    im.paste(ok_bg.crop((split_x, 0, W, H)), (split_x, 0))

    d = ImageDraw.Draw(im)
    d.line((split_x, 270, split_x, 1660), fill=CYAN, width=4)
    d.rounded_rectangle((split_x - 22, 932, split_x + 22, 1016), radius=12, fill=CYAN, outline=WHITE, width=2)
    draw_center_text(d, split_x, 959, "<|>", F(MONO_B, 20), (8, 12, 18))

    im = draw_glass(im, (40, 274, 496, 418), fill=(26, 10, 14, 202), outline=(255, 76, 94, 195), radius=14, width=1)
    im = draw_glass(im, (584, 274, W - 40, 418), fill=(10, 26, 20, 202), outline=(46, 234, 156, 195), radius=14, width=1)
    d = ImageDraw.Draw(im)
    d.text((64, 290), "SUBTRACTIVE 72 deg (FAIL)", font=F(MONO_B, 20), fill=RED)
    d.text((64, 326), "Crown -39% · Rq 1.10 um", font=F(FONT_M, 20), fill=WHITE)
    d.text((64, 360), "3.18 dB/in · +/-10% Z0", font=F(MONO_B, 18), fill=AMBER)

    d.text((608, 290), "mSAP 88 deg (PASS)", font=F(MONO_B, 20), fill=GREEN)
    d.text((608, 326), "Vertical walls · Rq 0.28 um", font=F(FONT_M, 20), fill=WHITE)
    d.text((608, 360), "2.15 dB/in · +/-5% Z0!", font=F(MONO_B, 18), fill=CYAN)

    im = draw_glass(im, (40, 1485, W - 40, 1664), fill=GLASS_BG, outline=(46, 234, 156, 185), radius=16, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 1506), "2000x PIXEL-LOCKED CROSS-SECTION COMPARISON (25/25 um L/S)", font=F(MONO_B, 19), fill=CYAN)
    d.text((68, 1546), "mSAP plating locks straight 88 deg rectangles & mirror-smooth base copper", font=F(FONT_M, 22), fill=WHITE)
    d.text((68, 1592), "VERIFIED: +4.1 dB MARGIN @ 16 GHz · 3x BGA ESCAPE DENSITY", font=F(MONO_B, 21), fill=GREEN)
    return im


def render_world_act4(t: float) -> Image.Image:
    tl = t - T_A3_END  # 0 .. 82.2s
    t_sub = 64.0
    if tl < t_sub - TRANS_HALF:
        return _render_act4_studio(tl, t)
    elif tl > t_sub + TRANS_HALF:
        return _render_act4_caliper(tl, t)
    else:
        return blend_optical_pair(_render_act4_studio(tl, t), _render_act4_caliper(tl, t), (tl - (t_sub - TRANS_HALF)) / (2 * TRANS_HALF))


# ==============================================================================
# ACT 5 WORLD: HERO mSAP PCB + SMOOTH 1.20s CROSS-DISSOLVE INTO GOLDEN SONAR!
# ==============================================================================
def _render_act5_checklist(tl: float) -> Image.Image:
    uh = clamp(tl / 26.20)
    im = fit_cover_fast(_G["s5"], zoom=1.01 + 0.07 * uh, dy=16.0 * uh)

    sheen_u = ((tl * 0.25) % 1.45) - 0.2
    im = draw_glass(im, (40, 290, W - 40, 866), fill=(10, 14, 22, 206), outline=(248, 196, 72, 210), radius=20, width=1, sheen_u=sheen_u)
    d = ImageDraw.Draw(im)
    d.text((70, 314), "IPC-2226A / mSAP ULTRA-HDI DESIGN RULES", font=F(MONO_B, 21), fill=GOLD)
    d.line((70, 352, W - 70, 352), fill=(58, 76, 104), width=1)

    rules = [
        ("01", "SWITCH TO mSAP BELOW 50/50 um L/S", "Eliminates 72 deg trapezoidal undercut & mouse-bites", 0.5),
        ("02", "88 deg VERTICAL WALLS -> +/-5% Z0 TOL", "2 um seed + pattern plating locks fine-line impedance", 6.2),
        ("03", "Rq <= 0.28 um + SPREAD GLASS OR ABF FILM", "Saves +4 dB @ 16 GHz & eliminates microvia glass stubs", 12.2),
        ("04", "UV MICROVIA ASPECT RATIO <= 0.80 : 1", "40 - 50 um drill + 25 um annular ring (IPC Class 3!)", 18.0),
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


def _render_act5_outro(tl: float) -> Image.Image:
    uo = clamp((tl - 25.00) / 4.80)
    fade_in  = smootherstep(clamp((tl - 25.00) / 0.85))
    fade_out = 1.0 - smoothstep(0.75, 1.0, uo)
    fade = fade_in * fade_out
    arr = np.zeros((H, W, 3), dtype=np.float32)
    arr[:, :, 0], arr[:, :, 1], arr[:, :, 2] = BG_DARK
    r = np.sqrt((_G["xx"] - W * 0.5) ** 2 + (_G["yy"] - H * 0.46) ** 2)
    ring1 = np.exp(-((r - (70.0 + 500.0 * uo)) / 9.0) ** 2) * (1.0 - uo)
    ring2 = np.exp(-((r - (25.0 + 330.0 * uo)) / 6.5) ** 2) * (1.0 - uo * 0.8)
    flare = np.exp(-((_G["yy"] - H * 0.46) / 6.0) ** 2) * np.exp(-((_G["xx"] - W * 0.5) / 390.0) ** 2) * (1.0 - 0.5 * uo)
    glow  = np.exp(-(r / 270.0) ** 2) * 0.45
    arr[:, :, 0] += (248.0 * (ring1 + 0.7 * ring2 + 0.85 * flare) + 84.0 * glow)
    arr[:, :, 1] += (196.0 * (ring1 + 0.7 * ring2 + 0.70 * flare) + 64.0 * glow)
    arr[:, :, 2] += (72.0 * (ring1 + 0.7 * ring2 + 0.35 * flare) + 32.0 * glow)
    arr *= fade_out
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    cw = tuple(int(v * fade) for v in WHITE)
    cg = tuple(int(v * fade) for v in GOLD)
    cs = tuple(int(v * fade) for v in SLATE)
    draw_center_text(d, W // 2, 810, "SMTINSIDER", F(FONT_B, 86), cg)
    draw_center_text(d, W // 2, 926, "HARDWARE ENGINEERING PHYSICS", F(MONO_B, 28), cw)
    draw_center_text(d, W // 2, 984, "IPC-2226A · mSAP · ULTRA-HDI LAB", F(MONO_M, 22), cs)
    return im


def render_world_act5(t: float) -> Image.Image:
    tl = t - T_A4_END  # 0 .. 29.80s
    # Smooth 1.20s dual-scene optical focus-rack dissolve from Hero PCB -> Golden Anamorphic Sonar Outro!
    if tl <= 24.80:
        return _render_act5_checklist(tl)
    elif tl >= 26.00:
        return _render_act5_outro(tl)
    else:
        u = (tl - 24.80) / 1.20
        return blend_optical_pair(_render_act5_checklist(tl), _render_act5_outro(tl), u, dolly=0.04)


# ==============================================================================
# MASTER FRAME DISPATCHER (ZERO HARD CUTS ANYWHERE!)
# ==============================================================================
def get_chrome_meta(t: float):
    if t < T_A1_END:
        if t < 11.5:
            c1, c2 = "Routed 25 um diff-pairs for a 0.40 mm AI processor BGA", "Verified in CAD — then subtractive etching wrecked the board!"
        elif t < 22.0:
            c1, c2 = "Traces pinched open by acid · -4.1 dB extra 16 GHz loss", "And impedance drifts wild by +/-10% across the panel!"
        else:
            c1, c2 = "Why does standard etching hit a brick wall below 50 um?", "Because you cannot spray acid sideways and expect a rectangle!"
        return "ACT 01 · ULTRA-HDI WALL", "ACID KILLS FINE TRACES", "Why subtractive etching fails below 50 um L/S", c1, c2, (RED if t >= 14.5 else GOLD)
    elif t < T_A2_END:
        tl = t - T_A1_END
        if tl < 18.0:
            c1, c2 = "Liquid acid eats vertically AND laterally under resist", "Creating sloped 72 deg trapezoidal walls on 15 um copper"
        elif tl < 38.4:
            c1, c2 = "At 25 um nominal width, acid shaves -39% off the top crown!", "Turning your CAD rectangle into a 15.3 um knife-edge trapezoid"
        else:
            c1, c2 = "Under 500x AOI, minor etch variation bites traces open:", "Jagged lateral mouse-bites & severed BGA escape necks!"
        return "ACT 02 · ETCH PHYSICS", "THE 72 deg TRAPEZOID", "Live trace-width scrubber & 500x AOI over-etch scan", c1, c2, (RED if tl > 14.0 else CYAN)
    elif t < T_A3_END:
        tl = t - T_A2_END
        if tl < 20.9:
            c1, c2 = "Trap #1: Trapezoidal acid undercut (72 deg sidewalls)", "Eats 39% off a 25 um trace crown -> +/-10% Z0 drift & opens"
        elif tl < 41.9:
            c1, c2 = "Trap #2: Rough 1.1 um copper teeth vs 0.54 um skin depth", "16 GHz current slams into foil teeth -> 1.89x loss (3.18 dB/in)"
        else:
            c1, c2 = "Trap #3: Coarse 2116 glass stubs in UV-laser microvias", "Deflects UV beams, weakens plating & chokes BGA fanout!"
        return "ACT 03 · 3 ETCH TRAPS", "HOW ETCHING BREAKS HDI", "Real 2000x/5000x SEM & microvia failure analysis", c1, c2, RED
    elif t < T_A4_END:
        tl = t - T_A3_END
        if tl < 25.9:
            c1, c2 = "Step 1: Switch to mSAP (2 um seed + vertical dry-film plating)", "Sidewalls lock at 88 deg -> cuts Z0 scatter +/-10% -> +/-5%!"
        elif tl < 47.4:
            c1, c2 = "Step 2: Ultra-smooth Rq 0.28 um + 1037 spread glass / ABF", "Saves +4.1 dB @ 16 GHz & produces stub-free 40-50 um microvias"
        elif tl < 64.0:
            c1, c2 = "Step 3: Route 25/25 um mSAP three-abreast in 0.40 mm BGA", "3x escape density cuts signal layers & shrinks board thickness!"
        else:
            c1, c2 = "2000x pixel-locked cross-sections side by side:", "Eroded 72 deg trapezoids (left) vs 88 deg mSAP rectangles (right)"
        tag = "ACT 04 · 2000x CALIPER" if tl >= 64.0 else "ACT 04 · mSAP UPGRADE"
        tit = "72 deg vs 88 deg mSAP" if tl >= 64.0 else "THE mSAP BREAKTHROUGH"
        sub = "Pixel-locked 2000x polarized metallography comparison" if tl >= 64.0 else "3-step vertical plating, smooth seed & 3-track BGA escape"
        return tag, tit, sub, c1, c2, (GREEN if tl >= 6.0 else CYAN)
    else:
        return ("ACT 05 · IPC-2226A RULE", "4 ULTRA-HDI RULES",
                "Specify these before routing your next fine-pitch BGA",
                "mSAP < 50 um · 88 deg (+/-5% Z0) · Rq 0.28 + ABF/1037 · uVia AR <= 0.8",
                "Save this checklist for your next high-speed HDI stackup!", GOLD)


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
    if 14.45 <= t <= 15.05:
        ev = math.exp(-((t - 14.60) / 0.16) ** 2)
        shake, ca = 4.5 * ev, 2.2 * ev
    elif 71.7 <= t <= 72.3:
        ev = math.exp(-((t - 71.9) / 0.16) ** 2)
        shake, ca = 3.8 * ev, 1.8 * ev

    out = apply_cinema_pro_vfx(world, t, shake_amp=shake, ca_px=ca, bloom_str=0.20)
    return composite_global_chrome_smooth(out, t)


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
    # Smooth frequency crossfade from E-minor (Acts 1-3) -> E-major (Acts 4-5) over 2.0s!
    u_maj = np.clip((t_arr - (T_A3_END - 1.0)) / 2.0, 0.0, 1.0)
    f_3rd = 196.00 * (1.0 - u_maj) + 207.65 * u_maj
    pad = (0.55 * np.sin(2 * np.pi * 82.41 * t_arr) +
           0.30 * np.sin(2 * np.pi * 123.47 * t_arr + 0.4) +
           0.18 * np.sin(2 * np.pi * f_3rd * t_arr) * (0.55 + 0.45 * np.sin(2 * np.pi * 0.21 * t_arr)))
    beat = np.exp(-((t_arr % 0.5) / 0.035)) * np.sin(2 * np.pi * 329.63 * t_arr) * 0.07
    fade_io = np.clip(t_arr / 1.5, 0.0, 1.0) * np.clip((TOTAL_DUR - t_arr) / 2.4, 0.0, 1.0)
    mg = (0.048 - 0.026 * duck) * fade_io
    mix_L += (pad * 0.95 + beat) * mg
    mix_R += (pad * 1.05 - beat * 0.85) * mg

    rng = np.random.default_rng(2121)

    def add_sfx(t_s: float, kind: str):
        i0 = int(round(t_s * sr))
        if kind == "whoosh":
            dur = int(0.96 * sr)
            ts = np.arange(dur) / sr
            env = np.maximum(0.0, np.sin(np.pi * ts / 0.96)) ** 1.6
            sig = np.convolve(rng.normal(0, 1.0, dur), np.ones(52) / 52.0, mode="same") * env * 0.25
        elif kind == "click":
            dur = int(0.055 * sr)
            ts = np.arange(dur) / sr
            sig = np.exp(-ts / 0.009) * (0.7 * np.sin(2 * np.pi * 1720 * ts) + 0.4 * np.sin(2 * np.pi * 3340 * ts)) * 0.20
        elif kind == "snap":
            dur = int(0.32 * sr)
            ts = np.arange(dur) / sr
            sig = (np.exp(-ts / 0.015) * rng.normal(0, 1.0, dur) * 0.48 +
                   np.exp(-ts / 0.11) * np.sin(2 * np.pi * 66 * ts) * 0.80) * 0.28
        elif kind == "laser":
            dur = int(2.60 * sr)
            ts = np.arange(dur) / sr
            env = np.maximum(0.0, np.sin(np.pi * ts / 2.60))
            sig = env * (0.5 * np.sin(2 * np.pi * (460 + 260 * ts) * ts) + 0.3 * np.sin(2 * np.pi * 1318.5 * ts)) * 0.14
        elif kind == "sonar":
            dur = int(2.10 * sr)
            ts = np.arange(dur) / sr
            sig = np.exp(-ts / 0.68) * (0.65 * np.sin(2 * np.pi * 659.25 * ts) + 0.35 * np.sin(2 * np.pi * 1318.51 * ts)) * 0.18
        else:
            return
        i1 = min(n_tot, i0 + len(sig))
        if i1 > i0:
            mix_L[i0:i1] += sig[: i1 - i0]
            mix_R[i0:i1] += sig[: i1 - i0]

    for ct in ACT_CUTS:
        add_sfx(ct - TRANS_HALF, "whoosh")
    add_sfx(T_A1_END + 38.4 - TRANS_HALF, "whoosh")
    add_sfx(T_A3_END + 64.0 - TRANS_HALF, "whoosh")
    add_sfx(T_A4_END + 24.80, "whoosh")

    add_sfx(14.55, "snap")
    add_sfx(T_A1_END + 2.50, "click")
    add_sfx(T_A1_END + 39.00, "snap")
    add_sfx(T_A2_END + 1.60, "click")
    add_sfx(T_A2_END + 22.50, "click")
    add_sfx(T_A2_END + 43.50, "click")
    add_sfx(T_A3_END + 3.00, "laser")
    add_sfx(T_A3_END + 26.00, "click")
    add_sfx(T_A3_END + 47.50, "click")
    add_sfx(T_A4_END + 25.30, "sonar")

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
    _G["s1"]       = _load_presized("uhdi_s1_ai_bga_macro.png")
    _G["s2_trap"]  = _load_presized("uhdi_s2_trapezoid_cross_sec.png")
    _G["s2_open"]  = _load_presized("uhdi_s2_overetch_top_macro.png")
    _G["s3_tooth"] = _load_presized("uhdi_s3_trap2_rough_tooth_sem.png")
    _G["s3_uvvia"] = _load_presized("uhdi_s3_trap3_uv_via_glass_sem.png")
    _G["s4_msap"]  = _load_presized("uhdi_s4_msap_rect_cross_sec.png")
    _G["s5"]       = _load_presized("uhdi_s5_hero_uhdi_substrate.png")

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    _G["yy"], _G["xx"] = yy, xx
    top_s = np.clip((330.0 - yy) / 330.0, 0.0, 1.0) * 0.72
    bot_s = np.clip((yy - 1660.0) / 260.0, 0.0, 1.0) * 0.68
    _G["scrim_mul"] = (1.0 - np.maximum(top_s, bot_s))[:, :, None]

    rng = np.random.default_rng(2122)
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
    out_dir = Path("/tmp/uhdi_preview")
    out_dir.mkdir(parents=True, exist_ok=True)
    times = [
        6.0, 18.0, 32.8,          # Act 1 TDR Probe -> Act 1 Acid Spike -> Act1->2 Focus-Rack!
        62.0, 78.0, 96.0,         # Act 2A 25um Undercut -> Act 2B 500x Mouse-Bite -> Act 3 Trap #1!
        118.0, 140.0, 157.6,      # Act 3 Trap #2 SEM Teeth -> Trap #3 UV Via Glass -> Act 4A LIVE LASER WIPE!
        166.0, 188.0, 209.0,      # Act 4A 88 deg Rect -> Step 2 Loss Drop -> Step 3 3-Track Escape!
        226.0, 254.0,             # Act 4B 2000x Split-Caliper -> Act 5 Hero mSAP Rule Card!
        260.6, 262.6,             # Act 5->Outro SMOOTH CROSS-DISSOLVE! -> Golden Sonar Outro!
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
        sheet.save(out_dir / f"sheet_uhdi_part{si + 1}.jpg", quality=92)
    print(f"Preview complete: 16 frames in {dt:.2f}s ({16.0/dt:.2f} fps single-core) -> /tmp/uhdi_preview/sheet_uhdi_part1.jpg & part2.jpg")


def run_full_render():
    t0 = time.time()
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    master_wav = BUILD_DIR / "audio_master_r128.wav"
    if master_wav.exists() and master_wav.stat().st_size > 10_000_000:
        print(f"[1/3] Reusing existing EBU R128 broadcast audio master ({master_wav.stat().st_size/(1024*1024):.1f} MiB)...")
    else:
        print("[1/3] Mixing broadcast audio (voice-00 + score + optical whooshes + SFX + EBU R128)...")
        build_audio_master(master_wav)

    print(f"[2/3] Rendering {TOTAL_FRAMES} frames (1080x1920 @ {FPS}fps, CRF 20) -> {OUT_MP4.name}...")
    cmd = [
        FFMPEG_BIN, "-hide_banner", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-i", "-",
        "-i", str(master_wav),
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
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
