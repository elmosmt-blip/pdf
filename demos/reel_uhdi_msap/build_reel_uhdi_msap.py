#!/usr/bin/env python3
"""
SMTInsider Reel #21 v2 — Ultra-HDI mSAP vs Subtractive Etching (Cinema-Interactive v5.7 ULTRA-SMOOTH PRO VFX)
==============================================================================================================
COMPLETELY REBUILT WITH REAL-TIME INTERACTIVE PBR PHYSICS, LIVE ELECTROMAGNETIC VFX & ZERO HARD CUTS:
  - Verified physics: src/engine/calculators/ext_uhdi_msap.js (IPC-2226A / IPC-6012F Class 3)
  - Act 1: Live 16 GHz BGA differential pulses + interactive [CAD IDEAL -> REAL SUBTRACTIVE FAB] toggle +
           crimson Z0 reflection shockwave + live Eye-Diagram collapse & TDR/S21 audit!
  - Act 2: LIVE PBR ACID-ETCHING CHAMBER (FeCl3 spray nozzles physically dissolving copper downward &
           laterally under blue photoresist!) wired live to BOTH [ETCH TIME] & [TRACE WIDTH 50->25 um]
           sliders -> smooth 0.96s optical focus-rack into 500x AOI open-circuit arc + 2.4x optical loupe!
  - Act 3: 3 real micrographs ALIVE with dedicated physics VFX (1: pulsing E-field + -39% missing copper
           CAD ghost; 2: live 16 GHz skin-effect current zig-zagging along 1.10 um SEM teeth with red I^2R
           sparks; 3: live pulsed 355 nm UV-laser refracting off coarse 2116 glass fibers with sparks!).
  - Act 4: 3 dedicated interactive mSAP simulators with smooth 0.80s focus-rack switching:
           Step 1: Live 4-Stage mSAP Electroplating Sim (2um Seed -> 88 deg Mold -> Cu2+ Ion Growth ->
                   Flash Etch -> Emerald Laser Reveal of pixel-locked 2000x metallograph)!
           Step 2: Live Dual-Track 16 GHz Skin-Effect Signal Race (Subtractive teeth vs Smooth mSAP) +
                   live 1-40 GHz Insertion Loss Sweep (3.18 -> 2.15 dB/in, +4.14 dB saved)!
           Step 3: Live Interactive 0.40 mm BGA Escape Routing Simulator (1-track DRC short -> 3 mSAP -> 5 SAP)!
           Sub-act 4B: Full-bleed pixel-locked 2000x Split-Caliper + live 2.0x circular optical loupe!
  - Act 5: Glowing Hero mSAP AI PCB + animated 4-rule IPC-2226A glass checklist -> silky 1.20s cross-dissolve
           into Golden Anamorphic Sonar Outro!
"""

import argparse
import json
import math
import multiprocessing as mp
import os
import re
import subprocess
import sys
import time
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE_DIR = Path("/home/user/pdf/demos/reel_uhdi_msap")
sys.path.insert(0, str(BASE_DIR))
import uhdi_vfx_sim as vfx

SCENE_DIR = BASE_DIR / "scenes"
AUDIO_DIR = BASE_DIR / "audio"
BUILD_DIR = BASE_DIR / "build"
OUT_MP4   = BASE_DIR / "SMTInsider_UHDI_mSAP_vs_Subtractive_9x16.mp4"
FFMPEG_BIN = "/tmp/c2v-bin/ffmpeg"

W, H = 1080, 1920
FPS = 30
TOTAL_DUR = 265.00
TOTAL_FRAMES = int(round(TOTAL_DUR * FPS))  # 7,950 frames

# Exact 5-Act Timeline synced to voice-00 stems (31.94, 55.79, 62.36, 81.25, 25.04s)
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
GLASS_BG = (10, 14, 22, 202)
GLASS_BD = (78, 102, 138, 160)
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
    sub = base.crop((x0c, y0c, x1c, y1c)).resize((max(4, bw // 2), max(4, bh // 2)), Image.Resampling.BILINEAR)
    sub = sub.filter(ImageFilter.GaussianBlur(radius=4)).resize((bw, bh), Image.Resampling.BILINEAR).convert("RGBA")
    ov = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=radius, fill=fill, outline=outline, width=width)
    d.line((radius, 1, bw - radius, 1), fill=(255, 255, 255, 62), width=1)
    if 0.0 <= sheen_u <= 1.0:
        sx = int(lerp(-220, bw + 220, sheen_u))
        poly = [(sx, 0), (sx + 105, 0), (sx - 85, bh), (sx - 190, bh)]
        sh = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        ImageDraw.Draw(sh).polygon(poly, fill=(255, 240, 200, 34))
        ov = Image.alpha_composite(ov, sh)
    comp = Image.alpha_composite(sub, ov).convert("RGB")
    mask = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, bw - 1, bh - 1), radius=radius, fill=255)
    out.paste(comp, (x0c, y0c), mask)
    return out


def paste_rounded_panel(base: Image.Image, panel: Image.Image, box, outline=GLASS_BD, radius: int = 18, width: int = 2) -> Image.Image:
    x0, y0, x1, y1 = [int(v) for v in box]
    bw, bh = x1 - x0, y1 - y0
    out = base.copy()
    mask = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, bw - 1, bh - 1), radius=radius, fill=255)
    out.paste(panel, (x0, y0), mask)
    ImageDraw.Draw(out).rounded_rectangle((x0, y0, x1 - 1, y1 - 1), radius=radius, outline=outline, width=width)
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
        r = int(12 + 38 * (1.0 - click_pulse))
        draw.ellipse((ix - r, iy - r, ix + r, iy + r), outline=CYAN, width=4)
    pts = [(ix, iy), (ix, iy + 36), (ix + 10, iy + 27), (ix + 17, iy + 41),
           (ix + 25, iy + 37), (ix + 18, iy + 23), (ix + 29, iy + 23)]
    draw.polygon(pts, fill=WHITE, outline=(10, 14, 22))


# ==============================================================================
# VERIFIED UHDI / mSAP PHYSICS ENGINE (src/engine/calculators/ext_uhdi_msap.js)
# ==============================================================================
def calc_etch_metrics(w_nom_um: float, cu_um: float = 15.0, sidewall_deg: float = 72.0):
    inset_um = 0.0 if sidewall_deg >= 89.8 else cu_um / math.tan(math.radians(sidewall_deg))
    w_top_um = max(2.0, w_nom_um - 2.0 * inset_um)
    crown_loss_pct = clamp((1.0 - w_top_um / max(1.0, w_nom_um)) * 100.0, 0.0, 95.0)
    z_shift_pct = 3.0 + 0.22 * crown_loss_pct
    return w_top_um, crown_loss_pct, z_shift_pct


def calc_hf_loss_db_in(freq_ghz: float, rq_um: float, w_um: float = 25.0, cu_um: float = 15.0, df: float = 0.0045, dk: float = 3.65):
    rho = 1.724e-8 * (1.0 + 0.00393 * 22.0)
    f_hz = max(1e8, freq_ghz * 1e9)
    mu0 = 4.0 * math.pi * 1e-7
    delta_um = math.sqrt(rho / (math.pi * f_hz * mu0)) * 1e6
    k_rough = 1.0 + (2.0 / math.pi) * math.atan(1.4 * (rq_um / max(1e-4, delta_um)) ** 2)
    alpha_cond = 0.305 * math.sqrt(freq_ghz) * k_rough * (25.0 / max(10.0, w_um)) ** 0.35
    alpha_diel = 0.0258 * freq_ghz * math.sqrt(dk) * (df / 0.0045)
    return alpha_cond + alpha_diel, k_rough, delta_um


# ==============================================================================
# V5.7 PRO VFX: COUNTER-DOLLY DUAL-SCENE OPTICAL FOCUS-RACK (ZERO HARD CUTS!)
# ==============================================================================
def _scale_center(im: Image.Image, z: float) -> Image.Image:
    if abs(z - 1.0) < 0.002:
        return im
    cw = max(200, min(W, int(round(W / z))))
    ch = max(200, min(H, int(round(H / z))))
    x0, y0 = (W - cw) // 2, (H - ch) // 2
    return im.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.Resampling.BILINEAR)


def blend_optical_pair(im_a: Image.Image, im_b: Image.Image, u: float, dolly: float = 0.032) -> Image.Image:
    u_c = clamp(u, 0.0, 1.0)
    u_s = smootherstep(u_c)
    bell = math.sin(math.pi * u_c)
    sig = 6.8 * (bell ** 1.30)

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


def apply_cinema_pro_vfx(im: Image.Image, t: float, shake_amp: float = 0.0, ca_px: float = 0.0, bloom_str: float = 0.22) -> Image.Image:
    if bloom_str > 0.01:
        q_arr = np.asarray(im.resize((W // 4, H // 4), Image.Resampling.BILINEAR), dtype=np.float32)
        lum = 0.299 * q_arr[:, :, 0] + 0.587 * q_arr[:, :, 1] + 0.114 * q_arr[:, :, 2]
        hi_im = Image.fromarray(np.clip(np.clip((lum - 168.0) / 88.0, 0.0, 1.0)[:, :, None] * q_arr, 0, 255).astype(np.uint8))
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

    im = draw_glass(im, (40, 1702, W - 40, 1854), fill=(8, 12, 20, 210), outline=(72, 96, 130, 160), radius=16, width=1)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((40, 1702, 48, 1854), radius=3, fill=accent)

    if text_alpha <= 0.01:
        return im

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
    tl5 = t - T_A4_END
    if tl5 >= 25.40:
        return im
    alpha = 1.0
    if t < 0.70:
        alpha = smootherstep(t / 0.70)
    elif tl5 > 24.40:
        alpha = 1.0 - smootherstep((tl5 - 24.40) / 1.00)

    text_alpha = 1.0
    cap_switches = ACT_CUTS + [11.5, 22.0, T_A1_END + 25.0, T_A1_END + 41.9,
                               T_A2_END + 20.5, T_A2_END + 43.5,
                               T_A3_END + 26.0, T_A3_END + 44.5, T_A3_END + 60.0]
    for sw in cap_switches:
        dist = abs(t - sw)
        hw = 0.34 if sw in ACT_CUTS else 0.18
        if dist < hw:
            text_alpha = min(text_alpha, smootherstep(dist / hw))

    im_cur = _draw_chrome_layer(im, t, *get_chrome_meta(t), text_alpha=text_alpha)
    return im_cur if alpha >= 0.999 else Image.blend(im, im_cur, alpha)


# ==============================================================================
# ACT 1 WORLD: LIVE 16 GHz SIGNAL PULSES + INTERACTIVE CAD vs REAL FAB TOGGLE!
# ==============================================================================
def render_world_act1(t: float) -> Image.Image:
    u_a = clamp(t / T_A1_END)
    fail_mode = (t >= 11.8)
    im = fit_cover_fast(_G["s1"], zoom=1.02 + 0.08 * u_a, dx=-14.0 * u_a, dy=16.0 * u_a)
    im = vfx.apply_act1_bga_signal_vfx(im, t, fail_mode=fail_mode)

    # Top Interactive Mode Toggle Bar (Cursor visibly clicks CAD IDEAL -> REAL SUBTRACTIVE FAB @ t=11.8s!)
    im = draw_glass(im, (40, 260, W - 40, 356), fill=GLASS_BG, outline=(255, 76, 94, 195) if fail_mode else (46, 234, 156, 185), radius=16, width=1)
    d = ImageDraw.Draw(im)
    # Left button: CAD IDEAL (25 um) | Right button: REAL SUBTRACTIVE FAB
    d.rounded_rectangle((62, 276, 520, 340), radius=11,
                        fill=(14, 42, 32) if not fail_mode else (14, 19, 28),
                        outline=GREEN if not fail_mode else (44, 58, 78), width=2 if not fail_mode else 1)
    draw_center_text(d, 291, 295, "CAD SIMULATION (IDEAL 25 um)", F(MONO_B, 19), GREEN if not fail_mode else SLATE)

    d.rounded_rectangle((560, 276, W - 62, 340), radius=11,
                        fill=(52, 16, 22) if fail_mode else (14, 19, 28),
                        outline=RED if fail_mode else (44, 58, 78), width=2 if fail_mode else 1)
    draw_center_text(d, 789, 295, "REAL SUBTRACTIVE FAB (FAIL!)", F(MONO_B, 19), RED if fail_mode else SLATE)

    # Bottom Live Eye-Diagram + TDR & S21 Telemetry Console (y=1185..1655)
    im = draw_glass(im, (40, 1185, W - 40, 1655), fill=GLASS_BG, outline=(255, 76, 94, 190) if fail_mode else GLASS_BD, radius=18, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 1205), "LIVE 16 GHz SIGNAL INTEGRITY & EYE-DIAGRAM MONITOR", font=F(MONO_B, 18), fill=RED if fail_mode else CYAN)
    draw_pill(d, 756, 1199, "EYE CLOSED: FAIL!" if fail_mode else "IDEAL EYE: OPEN", bg=RED if fail_mode else GREEN, fg=(8, 12, 18), font=F(MONO_B, 18), pad_x=13, pad_y=5)

    # Left: Live Animated 16 GHz Eye Diagram (Open Green Eye -> Crushed Red Closed Eye @ t=11.8s!)
    ex0, ey0, ex1, ey1 = 68, 1252, 520, 1510
    d.rounded_rectangle((ex0, ey0, ex1, ey1), radius=12, fill=(5, 9, 15), outline=(42, 58, 82), width=1)
    d.text((ex0 + 12, ey0 + 8), "16 GHz RECEIVER EYE (4 in LINK)", font=F(MONO_M, 14), fill=CYAN)

    u_close = smoothstep(11.6, 13.4, t)
    eye_h = lerp(82.0, 16.0, u_close)
    jitter = lerp(5.0, 32.0, u_close)
    ymid = (ey0 + ey1) // 2 + 12
    for tr in range(10):
        ph = tr * 0.62 + t * 2.4
        pts_u, pts_d = [], []
        for k in range(56):
            u = k / 55.0
            px = int(lerp(ex0 + 16, ex1 - 16, u))
            jit = jitter * 0.35 * math.sin(ph + k * 0.4)
            env = math.sin(math.pi * u)
            env = max(0.0, env) ** 0.7
            # Upper & lower NRZ/PAM transitions forming unmistakable eye diamond!
            yu = ymid - eye_h * env + jit
            yd = ymid + eye_h * env - jit
            pts_u.append((px, int(clamp(yu, ey0 + 32, ey1 - 16))))
            pts_d.append((px, int(clamp(yd, ey0 + 32, ey1 - 16))))
        col = (int(lerp(46, 255, u_close)), int(lerp(234, 72, u_close)), int(lerp(156, 86, u_close)))
        d.line(pts_u, fill=col, width=2)
        d.line(pts_d, fill=col, width=2)
    # Eye mask diamond in center
    dm_col = RED if fail_mode else GOLD
    d.polygon([(294 - 52, ymid), (294, ymid - 32), (294 + 52, ymid), (294, ymid + 32)], outline=dm_col, width=2)
    draw_center_text(d, 294, ey1 - 30, "MASK HIT! (-4.1 dB LOSS)" if fail_mode else "OPEN EYE (+110 mV MARGIN)", F(MONO_B, 14), dm_col)

    # Right: Live TDR Z0 Impedance Profile + S21 Bar
    tx0, ty0, tx1, ty1 = 544, 1252, W - 68, 1510
    d.rounded_rectangle((tx0, ty0, tx1, ty1), radius=12, fill=(5, 9, 15), outline=(42, 58, 82), width=1)
    d.text((tx0 + 12, ty0 + 8), "TDR Z0 PROFILE & S21 LOSS", font=F(MONO_M, 14), fill=CYAN)

    y50 = ty0 + 108
    d.rectangle((tx0 + 10, y50 - 16, tx1 - 10, y50 + 16), fill=(12, 34, 26))
    d.line((tx0 + 10, y50, tx1 - 10, y50), fill=GREEN, width=2)
    pts_z = []
    for k in range(64):
        u = k / 63.0
        px = int(lerp(tx0 + 14, tx1 - 14, u))
        if not fail_mode:
            dz = 3.0 * math.sin(u * 20.0 + t * 5.0)
        else:
            dz = (36.0 * smoothstep(0.22, 0.35, u) * (1.0 - smoothstep(0.75, 0.88, u))
                  + 11.0 * math.sin(u * 38.0 - t * 9.0) * u_close)
        pts_z.append((px, int(clamp(y50 - dz, ty0 + 34, ty0 + 166))))
    d.line(pts_z, fill=RED if fail_mode else GREEN, width=3)
    d.text((tx0 + 14, ty0 + 178), f"S21 @ 16G: {'-12.7 dB (FAIL!)' if fail_mode else '-8.6 dB (PASS)'}", font=F(MONO_B, 17), fill=RED if fail_mode else GREEN)
    d.rounded_rectangle((tx0 + 14, ty0 + 208, tx1 - 14, ty0 + 232), radius=7, fill=(18, 26, 38))
    bar_f = lerp(0.58, 0.94, u_close)
    d.rounded_rectangle((tx0 + 14, ty0 + 208, int(tx0 + 14 + (tx1 - tx0 - 28) * bar_f), ty0 + 232), radius=7, fill=RED if fail_mode else GREEN)

    # Bottom 4-Metric Strip
    metrics = [
        ("TRACE L/S", "25 / 25 um", CYAN),
        ("SIDEWALL", "72 deg SLOPE" if fail_mode else "90 deg CAD", RED if fail_mode else GREEN),
        ("CROWN LOSS", "-39% EATEN!" if fail_mode else "0% IDEAL", RED if fail_mode else GREEN),
        ("Z0 DRIFT", "+/-10% FAIL" if fail_mode else "+/-5% OK", RED if fail_mode else GREEN),
    ]
    cw = (W - 136 - 36) // 4
    for i, (lbl, val, col) in enumerate(metrics):
        bx = 68 + i * (cw + 12)
        d.rounded_rectangle((bx, 1534, bx + cw, 1630), radius=10, fill=(12, 17, 26), outline=(42, 58, 82), width=1)
        draw_center_text(d, bx + cw // 2, 1548, lbl, F(MONO_M, 15), SLATE)
        draw_center_text(d, bx + cw // 2, 1578, val, F(MONO_B, 20), col)

    # Animated hardware cursor gliding over & clicking [ REAL SUBTRACTIVE FAB ] right at t=11.8s!
    if 9.5 <= t <= 14.5:
        um = smoothstep(9.8, 11.4, t)
        draw_cursor(d, lerp(291, 789, um), 312, click_pulse=math.exp(-((t - 11.8) / 0.28) ** 2))
    return im


# ==============================================================================
# ACT 2 WORLD: LIVE PBR ACID-ETCHING CHAMBER -> 500x AOI LOUPE & OPEN ARC!
# ==============================================================================
def _render_act2_chamber(tl: float, t: float) -> Image.Image:
    # Phase 1 (tl=0..25s): Acid Etch Time runs 0% -> 100% on 50 um -> copper physically dissolves downward & sideways!
    # Phase 2 (tl=25..41.9s): Cursor drags Trace Width slider 50 um -> 25 um -> traces visibly narrow & crown collapses -39%!
    etch_u = smoothstep(2.0, 22.0, tl)
    w_um   = lerp(50.0, 25.0, smoothstep(25.0, 39.5, tl))
    w_top, loss_pct, z_tol = calc_etch_metrics(w_um, cu_um=15.0, sidewall_deg=lerp(90.0, 72.0, etch_u))
    bad = (loss_pct >= 24.0)

    # Subtle dark lab backdrop + FULL-WIDTH LIVE PBR ACID-ETCHING CHAMBER (y=456..1268)!
    im = Image.new("RGB", (W, H), BG_DARK)
    chamber = vfx.render_pbr_etch_chamber(etch_u, w_um, t, box=(40, 456, W - 40, 1268))
    im = paste_rounded_panel(im, chamber, (40, 456, W - 40, 1268), outline=(255, 76, 94, 185) if bad else (58, 214, 252, 165), radius=18, width=2)

    # Top Interactive Dual-Slider Workstation Panel (y=260..438)
    im = draw_glass(im, (40, 260, W - 40, 438), fill=GLASS_BG, outline=(255, 76, 94, 190) if bad else GLASS_BD, radius=16, width=1)
    d = ImageDraw.Draw(im)

    # Slider 1 (left): ETCH TIME 0% -> 100%
    s1x0, s1x1, s1y = 68, 495, 326
    d.text((s1x0, 276), "1. ACID ETCH TIME", font=F(MONO_B, 17), fill=GREEN if tl < 25.0 else SLATE)
    d.text((s1x1 - 78, 276), f"{int(etch_u * 100):3d}%", font=F(MONO_B, 22), fill=GREEN)
    d.rounded_rectangle((s1x0, s1y - 5, s1x1, s1y + 5), radius=5, fill=(28, 38, 56))
    k1x = int(lerp(s1x0, s1x1, etch_u))
    d.rounded_rectangle((s1x0, s1y - 5, k1x, s1y + 5), radius=5, fill=GREEN)
    d.ellipse((k1x - 13, s1y - 13, k1x + 13, s1y + 13), fill=WHITE, outline=GREEN, width=3)
    d.text((s1x0, 348), "0% SOLID FOIL", font=F(MONO_M, 14), fill=SLATE)
    d.text((s1x1 - 122, 348), "100% 72 deg WALL", font=F(MONO_M, 14), fill=AMBER)

    # Slider 2 (right): TRACE WIDTH 50 um -> 25 um
    s2x0, s2x1, s2y = 555, W - 68, 326
    d.text((s2x0, 276), "2. TRACE WIDTH (L/S)", font=F(MONO_B, 17), fill=RED if bad else CYAN)
    d.text((s2x1 - 110, 276), f"{w_um:4.1f} um", font=F(MONO_B, 22), fill=RED if bad else GOLD)
    d.rounded_rectangle((s2x0, s2y - 5, s2x1, s2y + 5), radius=5, fill=(28, 38, 56))
    k2x = int(lerp(s2x0, s2x1, (50.0 - w_um) / 25.0))
    d.rounded_rectangle((s2x0, s2y - 5, k2x, s2y + 5), radius=5, fill=RED if bad else GOLD)
    d.ellipse((k2x - 13, s2y - 13, k2x + 13, s2y + 13), fill=WHITE, outline=RED if bad else CYAN, width=3)
    d.text((s2x0, 348), "50 um (SUB MIN)", font=F(MONO_M, 14), fill=GREEN)
    d.text((s2x1 - 136, 348), "25 um (ULTRA-HDI)", font=F(MONO_M, 14), fill=RED)

    d.text((68, 392), f"CROWN W_TOP = {w_top:4.1f} um (-{loss_pct:2.0f}%)", font=F(MONO_B, 21), fill=RED if bad else AMBER)
    d.text((555, 392), f"Z0 SCATTER: +/-{z_tol:.1f}%", font=F(MONO_B, 21), fill=RED if bad else GOLD)

    # Bottom Live Crown-Retention Graph + Real Telemetry (y=1295..1670)
    im = draw_glass(im, (40, 1295, W - 40, 1670), fill=GLASS_BG, outline=GLASS_BD, radius=18, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 1314), "TRACE CROWN RETENTION (W_TOP / W_NOM) · 15 um COPPER", font=F(MONO_B, 19), fill=CYAN)

    px0, py0, px1, py1 = 68, 1348, 670, 1646
    d.rounded_rectangle((px0, py0, px1, py1), radius=10, fill=(6, 10, 16), outline=(38, 54, 76), width=1)

    def w_xy(wv: float, ret_pct: float):
        return int(lerp(px0 + 48, px1 - 18, clamp((60.0 - wv) / 45.0))), int(lerp(py1 - 30, py0 + 20, clamp((ret_pct - 20.0) / 85.0)))

    for wv in [60, 50, 40, 30, 20]:
        gx, _ = w_xy(wv, 20)
        d.line((gx, py0 + 18, gx, py1 - 28), fill=(20, 30, 46), width=1)
        draw_center_text(d, gx, py1 - 24, f"{wv}um", F(MONO_B if wv == 50 else MONO_M, 14), GOLD if wv == 50 else SLATE)
    for pv in [40, 60, 80, 100]:
        _, gy = w_xy(60, pv)
        d.line((px0 + 46, gy, px1 - 14, gy), fill=(20, 30, 46), width=1)
        d.text((px0 + 4, gy - 8), f"{pv}%", font=F(MONO_M, 13), fill=SLATE)

    msap_pts = [w_xy(lerp(60, 18, k / 49.0), 100.0 - calc_etch_metrics(lerp(60, 18, k / 49.0), 15.0, 88.0)[1]) for k in range(50)]
    sub_pts  = [w_xy(lerp(60, 18, k / 49.0), 100.0 - calc_etch_metrics(lerp(60, 18, k / 49.0), 15.0, 72.0)[1]) for k in range(50)]
    d.line(msap_pts, fill=GREEN, width=3)
    d.line(sub_pts, fill=RED, width=4)
    ox, oy = w_xy(w_um, 100.0 - loss_pct)
    d.ellipse((ox - 9, oy - 9, ox + 9, oy + 9), fill=WHITE, outline=RED if bad else AMBER, width=3)
    d.text((px0 + 275, py0 + 26), "mSAP 88 deg (NEAR 100%)", font=F(MONO_B, 14), fill=GREEN)
    d.text((px0 + 62, py1 - 66), "SUBTRACTIVE 72 deg COLLAPSE", font=F(MONO_B, 14), fill=RED)

    rows = [
        ("PROCESS", "Subtractive", RED),
        ("ETCH TIME", f"{int(etch_u * 100)}%", GREEN),
        ("NOMINAL W", f"{w_um:.1f} um", GOLD),
        ("TOP CROWN", f"{w_top:.1f} um (-{loss_pct:.0f}%)", RED if bad else AMBER),
        ("Z0 TOL", f"+/-{z_tol:.1f}%", RED if bad else GOLD),
    ]
    for i, (k, v, c) in enumerate(rows):
        ry = 1358 + i * 56
        d.text((692, ry), k, font=F(MONO_M, 15), fill=SLATE)
        d.text((810, ry), v, font=F(MONO_B, 17), fill=c)
        if i < len(rows) - 1:
            d.line((692, ry + 36, W - 64, ry + 36), fill=(26, 36, 52), width=1)

    # Cursor visibly drags Slider 1 (0->100% etch), then glides right and drags Slider 2 (50->25 um)!
    if tl < 23.0:
        draw_cursor(d, k1x, s1y + 8, click_pulse=math.exp(-((tl - 2.0) / 0.28) ** 2))
    elif tl < 25.0:
        um = smoothstep(23.0, 24.8, tl)
        draw_cursor(d, lerp(k1x, s2x0, um), s2y + 8)
    else:
        draw_cursor(d, k2x, s2y + 8, click_pulse=math.exp(-((tl - 25.0) / 0.28) ** 2))
    return im


def _render_act2_mousebite(tl: float, t: float) -> Image.Image:
    u = clamp((tl - 41.9) / 14.9)
    im = fit_cover_fast(_G["s2_open"], zoom=1.02 + 0.08 * u)
    im = vfx.apply_act2_mousebite_vfx(im, t)

    im = draw_glass(im, (40, 1410, W - 40, 1665), fill=GLASS_BG, outline=(255, 76, 94, 195), radius=18, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 1432), "500x AOI COAXIAL INSPECTION · SUBTRACTIVE ACID OVER-ETCH", font=F(MONO_B, 19), fill=RED)
    d.text((68, 1474), "Minor spray-etch variation pinches 25 um BGA escape lines open", font=F(FONT_M, 23), fill=WHITE)
    d.text((68, 1516), "Jagged mouse-bites & severed open necks kill fine-pitch yield", font=F(FONT_M, 22), fill=SLATE)
    d.line((68, 1585, 228, 1585), fill=WHITE, width=4)
    d.line((68, 1577, 68, 1593), fill=WHITE, width=3)
    d.line((228, 1577, 228, 1593), fill=WHITE, width=3)
    d.text((246, 1572), "25 um · LIVE 2.4x OPTICAL LOUPE", font=F(MONO_M, 18), fill=CYAN)
    draw_pill(d, 744, 1564, "AOI FAIL: OPEN TRACE", bg=RED, fg=WHITE, font=F(MONO_B, 19), pad_x=13, pad_y=6)
    return im


def render_world_act2(t: float) -> Image.Image:
    tl = t - T_A1_END  # 0 .. 56.8s
    t_sub = 41.9
    if tl < t_sub - TRANS_HALF:
        return _render_act2_chamber(tl, t)
    elif tl > t_sub + TRANS_HALF:
        return _render_act2_mousebite(tl, t)
    else:
        return blend_optical_pair(_render_act2_chamber(tl, t), _render_act2_mousebite(tl, t), (tl - (t_sub - TRANS_HALF)) / (2 * TRANS_HALF))


# ==============================================================================
# ACT 3 WORLD: 3 REAL MICROGRAPHS ALIVE WITH DEDICATED ELECTROMAGNETIC / LASER VFX!
# ==============================================================================
def _render_act3_mode(idx: int, tl: float, t: float) -> Image.Image:
    if idx == 0:
        im = fit_cover_fast(_G["s2_trap"], zoom=1.02 + 0.06 * clamp(tl / 20.5))
        im = vfx.apply_act3_trap1_efield_vfx(im, t)
    elif idx == 1:
        im = fit_cover_fast(_G["s3_tooth"], zoom=1.02 + 0.06 * clamp((tl - 20.5) / 23.0))
        im = vfx.apply_act3_trap2_skin_vfx(im, t)
    else:
        im = fit_cover_fast(_G["s3_uvvia"], zoom=1.02 + 0.06 * clamp((tl - 43.5) / 20.0))
        im = vfx.apply_act3_trap3_uvlaser_vfx(im, t)

    im = draw_glass(im, (40, 260, W - 40, 398), fill=GLASS_BG, outline=(255, 76, 94, 185), radius=16, width=1)
    d = ImageDraw.Draw(im)
    kpis = [
        [("SIDEWALL", "72 deg SLOPE", RED), ("CROWN EATEN", "-39% (15.3 um)", AMBER), ("E-FIELD Z0", "+/-10% DRIFT", RED)],
        [("FOIL TEETH", "Rq 1.10 um", RED), ("SKIN @ 16G", "0.54 um (0.5x!)", CYAN), ("LOSS PENALTY", "1.89x (3.18 dB)", RED)],
        [("GLASS WEAVE", "2116 COARSE", RED), ("UV LASER", "DEFLECTED!", RED), ("CAPTURE PAD", "180 um (HUGE)", AMBER)],
    ][idx]
    kw = (W - 136 - 24) // 3
    for i, (lbl, val, col) in enumerate(kpis):
        bx = 68 + i * (kw + 12)
        d.rounded_rectangle((bx, 280, bx + kw, 376), radius=10, fill=(14, 12, 18), outline=(120, 40, 52), width=1)
        draw_center_text(d, bx + kw // 2, 292, lbl, F(MONO_M, 16), SLATE)
        draw_center_text(d, bx + kw // 2, 324, val, F(MONO_B, 21), col)

    im = draw_glass(im, (40, 1345, W - 40, 1670), fill=GLASS_BG, outline=GLASS_BD, radius=18, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 1362), "ULTRA-HDI FAILURE-ANALYSIS LAB — LIVE PHYSICS OVERLAY", font=F(MONO_B, 18), fill=SLATE)
    cards = [
        ("01", "TRAPEZOIDAL ACID UNDERCUT", "72 deg walls eat -39% crown -> E-field & Z0 drift", "2000x OPT"),
        ("02", "JAGGED FOIL TEETH @ 16 GHz", "0.54 um skin wave zig-zags -> red I^2R heat loss", "5000x SEM"),
        ("03", "355 nm UV LASER IN 2116 GLASS", "Coarse glass deflects laser -> stubs & voids", "1500x OPT"),
    ]
    btn_centers = []
    for i, (num, tit, dsc, bdg) in enumerate(cards):
        by0 = 1396 + i * 86
        by1 = by0 + 74
        on = (i == idx)
        d.rounded_rectangle((68, by0, W - 68, by1), radius=12,
                            fill=(48, 16, 24) if on else (14, 19, 28),
                            outline=RED if on else (38, 52, 72), width=2 if on else 1)
        d.rounded_rectangle((80, by0 + 12, 130, by1 - 12), radius=8, fill=RED if on else (28, 38, 56))
        draw_center_text(d, 105, by0 + 23, num, F(MONO_B, 21), WHITE if on else SLATE)
        d.text((148, by0 + 10), tit, font=F(FONT_B, 22), fill=WHITE if on else SLATE)
        d.text((148, by0 + 40), dsc, font=F(FONT_M, 17), fill=AMBER if on else DIM)
        draw_pill(d, W - 226, by0 + 19, bdg, bg=RED if on else (28, 38, 56), fg=WHITE if on else SLATE, font=F(MONO_B, 16), pad_x=11, pad_y=5)
        btn_centers.append((736, (by0 + by1) // 2))

    if tl < 20.5:
        cx, cy = btn_centers[0]
        cp = math.exp(-((tl - 1.6) / 0.30) ** 2)
    elif tl < 43.5:
        um = smoothstep(19.7, 21.3, tl)
        cx, cy = lerp(btn_centers[0][0], btn_centers[1][0], um), lerp(btn_centers[0][1], btn_centers[1][1], um)
        cp = math.exp(-((tl - 22.0) / 0.30) ** 2)
    else:
        um = smoothstep(42.7, 44.3, tl)
        cx, cy = lerp(btn_centers[1][0], btn_centers[2][0], um), lerp(btn_centers[1][1], btn_centers[2][1], um)
        cp = math.exp(-((tl - 45.0) / 0.30) ** 2)
    draw_cursor(d, cx, cy + 6, click_pulse=cp)
    return im


def render_world_act3(t: float) -> Image.Image:
    tl = t - T_A2_END  # 0 .. 63.4s
    c1, c2, th = 20.5, 43.5, 0.42  # Smooth 0.84s optical focus-rack between live physics specimens!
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
# ACT 4 WORLD: 3 LIVE INTERACTIVE mSAP SIMULATORS + 2000x LOUPE SPLIT-CALIPER!
# ==============================================================================
def _draw_act4_studio_shell(im: Image.Image, active_step: int, tl: float, loss16: float, kr16: float,
                            rq_um: float, df_val: float, tracks: int, z_tol: float,
                            s1_on: bool, s2_on: bool, s3_on: bool) -> Image.Image:
    passed = s2_on
    # Top 3-Step Interactive Tab Bar (y=260..448)
    im = draw_glass(im, (40, 260, W - 40, 448), fill=GLASS_BG, outline=(46, 234, 156, 185) if passed else GLASS_BD, radius=16, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 276), "IPC-2226A ULTRA-HDI mSAP INTERACTIVE SIMULATOR", font=F(MONO_B, 19), fill=CYAN)
    st_p = "mSAP CLASS 3 PASS!" if passed else "88 deg PLATING LIVE"
    draw_pill(d, 742, 270, st_p, bg=GREEN if passed else GOLD, fg=(8, 12, 18), font=F(MONO_B, 18), pad_x=13, pad_y=5)

    steps = [
        ("STEP 1", "4-STAGE mSAP", "88 deg PLATING", s1_on, active_step == 0),
        ("STEP 2", "16 GHz RACE", "Rq 0.28 + 1037", s2_on, active_step == 1),
        ("STEP 3", "BGA ESCAPE", "1 -> 3 -> 5 TRK", s3_on, active_step == 2),
    ]
    sw = (W - 136 - 24) // 3
    centers = []
    for i, (st, nm, sub, on, cur) in enumerate(steps):
        bx = 68 + i * (sw + 12)
        d.rounded_rectangle((bx, 316, bx + sw, 432), radius=12,
                            fill=(14, 44, 34) if cur else ((12, 30, 26) if on else (14, 19, 28)),
                            outline=GREEN if cur else (CYAN if on else (42, 58, 80)), width=3 if cur else 1)
        draw_center_text(d, bx + sw // 2, 328, st, F(MONO_B, 16), GREEN if (on or cur) else SLATE)
        draw_center_text(d, bx + sw // 2, 356, nm, F(FONT_B, 21), WHITE if (on or cur) else SLATE)
        draw_center_text(d, bx + sw // 2, 392, sub, F(MONO_M, 16), CYAN if (on or cur) else DIM)
        centers.append((bx + sw // 2, 378))

    # Bottom Live 1-40 GHz Insertion Loss Sweep + Channel Telemetry (y=1295..1670)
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
    act_pts  = [f_xy(lerp(1, 40, k / 49.0), calc_hf_loss_db_in(lerp(1, 40, k / 49.0), rq_um, 25.0, 15.0, df_val, 3.65)[0]) for k in range(50)]
    d.line(base_pts, fill=(155, 48, 58), width=2)
    d.line(act_pts, fill=GREEN if passed else GOLD, width=4)
    ox, oy = f_xy(16.0, loss16)
    d.ellipse((ox - 9, oy - 9, ox + 9, oy + 9), fill=WHITE, outline=GREEN if passed else GOLD, width=3)
    d.text((px0 + 58, py0 + 22), "SUBTRACTIVE (Rq 1.10 um)", font=F(MONO_M, 13), fill=RED)
    d.text((px0 + 310, py1 - 54), "mSAP (Rq 0.28 um + 1037)", font=F(MONO_B, 14), fill=GREEN)

    stats = [
        ("PROCESS", "mSAP (88 deg)", GREEN),
        ("Z0 TOL", f"+/-{z_tol:.0f}%", GREEN),
        ("Rq / K_R", f"{rq_um:.2f}um / {kr16:.2f}x", GREEN if s2_on else AMBER),
        ("LOSS 16G", f"{loss16:.2f} dB/in", GREEN if s2_on else RED),
        ("BGA ESC", f"{tracks} trk / chan", GREEN if tracks >= 3 else RED),
    ]
    for i, (k, v, c) in enumerate(stats):
        ry = 1358 + i * 56
        d.text((692, ry), k, font=F(MONO_M, 15), fill=SLATE)
        d.text((810, ry), v, font=F(MONO_B, 17), fill=c)
        if i < len(stats) - 1:
            d.line((692, ry + 36, W - 64, ry + 36), fill=(26, 36, 52), width=1)

    # Animated cursor clicking each of the 3 step tabs!
    if active_step == 0 and tl < 5.0:
        draw_cursor(d, centers[0][0] + 68, centers[0][1] + 24, click_pulse=math.exp(-((tl - 1.2) / 0.28) ** 2))
    elif active_step == 1 and 25.0 <= tl <= 30.0:
        um = smoothstep(25.2, 26.2, tl)
        draw_cursor(d, lerp(centers[0][0], centers[1][0], um) + 68, centers[1][1] + 24, click_pulse=math.exp(-((tl - 26.5) / 0.28) ** 2))
    elif active_step == 2 and 43.5 <= tl <= 48.5:
        um = smoothstep(43.7, 44.7, tl)
        draw_cursor(d, lerp(centers[1][0], centers[2][0], um) + 68, centers[2][1] + 24, click_pulse=math.exp(-((tl - 45.0) / 0.28) ** 2))
    return im


def _render_act4_step1(tl: float, t: float) -> Image.Image:
    # tl = 0 .. 26.0s:
    #   0.0 - 20.5s: LIVE 4-STAGE mSAP ELECTROPLATING SIMULATOR (Seed -> 88 deg Mold -> Cu2+ Ion Growth -> Flash Etch)!
    #  20.5 - 26.0s: EMERALD OPTICAL LASER REVEAL OF PIXEL-LOCKED 2000x REAL CROSS-SECTION (72 deg -> 88 deg)!
    im = Image.new("RGB", (W, H), BG_DARK)
    if tl < 20.8:
        sim = vfx.render_pbr_msap_process(tl, t, box=(40, 470, W - 40, 1268))
        im = paste_rounded_panel(im, sim, (40, 470, W - 40, 1268), outline=(46, 234, 156, 175), radius=18, width=2)
    else:
        u_w = smoothstep(21.0, 24.4, tl)
        im_bad = fit_cover_fast(_G["s2_trap"], zoom=1.02)
        im_ok  = fit_cover_fast(_G["s4_msap"], zoom=1.02)
        sweep_x = int(lerp(60, W - 60, u_w))
        a2, a1 = np.asarray(im_bad, dtype=np.float32), np.asarray(im_ok, dtype=np.float32)
        m = np.clip((sweep_x - _G["xx"]) / 26.0 + 0.5, 0.0, 1.0)[:, :, None]
        mix = a2 * (1.0 - m) + a1 * m
        if 0.02 < u_w < 0.98:
            laser = np.exp(-((_G["xx"] - sweep_x) / 8.0) ** 2)[:, :, None]
            mix += laser * np.array([48.0, 245.0, 175.0], dtype=np.float32)[None, None, :] * 1.25
        im = Image.fromarray(np.clip(mix, 0, 255).astype(np.uint8))
        draw_pill(ImageDraw.Draw(im), 56, 488, "REAL 2000x PROOF: 88 deg VERTICAL mSAP WALLS!", bg=GREEN, fg=(8, 12, 18), font=F(MONO_B, 18), pad_x=13, pad_y=6)

    loss16, kr16, _ = calc_hf_loss_db_in(16.0, 1.10, 25.0, 15.0, 0.0050, 3.65)
    return _draw_act4_studio_shell(im, 0, tl, loss16, kr16, 1.10, 0.0050, 1, 5.0, True, False, False)


def _render_act4_step2(tl: float, t: float) -> Image.Image:
    # tl = 26.0 .. 44.5s: LIVE DUAL-TRACK 16 GHz SIGNAL RACE (Subtractive teeth vs Smooth mSAP + 1037/ABF)!
    u2 = smoothstep(26.5, 29.8, tl)
    rq_um = lerp(1.10, 0.28, u2)
    df_v  = lerp(0.0050, 0.0037, u2)
    loss16, kr16, _ = calc_hf_loss_db_in(16.0, rq_um, 25.0, 15.0, df_v, 3.65)

    im = Image.new("RGB", (W, H), BG_DARK)
    race = vfx.render_hf_signal_race(t, box=(40, 470, W - 40, 1268))
    im = paste_rounded_panel(im, race, (40, 470, W - 40, 1268), outline=(46, 234, 156, 190), radius=18, width=2)
    return _draw_act4_studio_shell(im, 1, tl, loss16, kr16, rq_um, df_v, 1, 5.0, True, True, False)


def _render_act4_step3(tl: float, t: float) -> Image.Image:
    # tl = 44.5 .. 60.0s: LIVE INTERACTIVE 0.40 mm BGA ESCAPE ROUTING SIMULATOR!
    #   44.5 - 49.0s: Mode 0 -> SUBTRACTIVE 50/50 um (1 track passes, 2nd sparks DRC SHORT!)
    #   49.0 - 55.5s: Mode 1 -> mSAP 25/25 um (3 emerald traces glide smoothly through the 190 um gap!)
    #   55.5 - 60.0s: Mode 2 -> SAP / ABF 15/15 um (5 ultra-fine gold traces fan out cleanly!)
    dt3 = tl - 44.5
    if dt3 < 4.5:
        mode, ru, trk = 0, clamp(dt3 / 2.2), 1
    elif dt3 < 11.0:
        mode, ru, trk = 1, clamp((dt3 - 4.5) / 2.4), 3
    else:
        mode, ru, trk = 2, clamp((dt3 - 11.0) / 2.2), 5

    loss16, kr16, _ = calc_hf_loss_db_in(16.0, 0.28, 25.0, 15.0, 0.0037, 3.65)
    im = Image.new("RGB", (W, H), BG_DARK)
    bga = vfx.render_bga_escape_sim(mode, ru, t, box=(40, 470, W - 40, 1268))
    im = paste_rounded_panel(im, bga, (40, 470, W - 40, 1268), outline=(46, 234, 156, 195) if mode >= 1 else (255, 76, 94, 195), radius=18, width=2)
    return _draw_act4_studio_shell(im, 2, tl, loss16, kr16, 0.28, 0.0037, trk, 5.0, True, True, True)


def _render_act4_caliper(tl: float, t: float) -> Image.Image:
    t_sw = tl - 60.0
    split_x = int(clamp(0.50 + 0.34 * math.sin(t_sw * 0.72 - 0.50), 0.16, 0.84) * W)
    bad_bg = fit_cover_fast(_G["s2_trap"], zoom=1.02)
    ok_bg  = fit_cover_fast(_G["s4_msap"], zoom=1.02)
    im = bad_bg.copy()
    im.paste(ok_bg.crop((split_x, 0, W, H)), (split_x, 0))

    # Glowing vertical cyan optical laser caliper + live 2.0x circular magnifying loupe riding along the trace wall!
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    ImageDraw.Draw(glow).line((split_x, 265, split_x, 1665), fill=CYAN, width=6)
    im = vfx.add_glow_layer(im, glow, blur_r=9.0, gain=1.2)

    # Live 2.0x optical magnifying loupe smoothly inspecting the sidewall at y=940!
    loupe_dst_x = split_x - 210 if split_x > 540 else split_x + 210
    loupe_dst_x = int(clamp(loupe_dst_x, 190, W - 190))
    im = vfx.draw_optical_loupe(im, split_x, 940, dst_cx=loupe_dst_x, dst_cy=620,
                                radius=136, mag=2.0, ring_col=CYAN, label="2.0x WALL ZOOM")

    d = ImageDraw.Draw(im)
    d.line((split_x, 265, split_x, 1665), fill=WHITE, width=2)
    d.rounded_rectangle((split_x - 22, 912, split_x + 22, 996), radius=12, fill=CYAN, outline=WHITE, width=2)
    draw_center_text(d, split_x, 939, "<|>", F(MONO_B, 20), (8, 12, 18))

    im = draw_glass(im, (40, 270, 496, 412), fill=(26, 10, 14, 206), outline=(255, 76, 94, 195), radius=14, width=1)
    im = draw_glass(im, (584, 270, W - 40, 412), fill=(10, 26, 20, 206), outline=(46, 234, 156, 195), radius=14, width=1)
    d = ImageDraw.Draw(im)
    d.text((64, 286), "SUBTRACTIVE 72 deg (FAIL)", font=F(MONO_B, 20), fill=RED)
    d.text((64, 322), "Crown -39% · Rq 1.10 um", font=F(FONT_M, 20), fill=WHITE)
    d.text((64, 356), "3.18 dB/in · +/-10% Z0", font=F(MONO_B, 18), fill=AMBER)

    d.text((608, 286), "mSAP 88 deg (PASS)", font=F(MONO_B, 20), fill=GREEN)
    d.text((608, 322), "Vertical walls · Rq 0.28 um", font=F(FONT_M, 20), fill=WHITE)
    d.text((608, 356), "2.15 dB/in · +/-5% Z0!", font=F(MONO_B, 18), fill=CYAN)

    im = draw_glass(im, (40, 1485, W - 40, 1664), fill=GLASS_BG, outline=(46, 234, 156, 185), radius=16, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 1506), "2000x PIXEL-LOCKED CROSS-SECTION COMPARISON (25/25 um L/S)", font=F(MONO_B, 19), fill=CYAN)
    d.text((68, 1546), "mSAP plating locks straight 88 deg rectangles & mirror-smooth base copper", font=F(FONT_M, 22), fill=WHITE)
    d.text((68, 1592), "VERIFIED: +4.1 dB MARGIN @ 16 GHz · 3x BGA ESCAPE DENSITY", font=F(MONO_B, 21), fill=GREEN)
    return im


def render_world_act4(t: float) -> Image.Image:
    tl = t - T_A3_END  # 0 .. 82.2s
    # Smooth optical focus-rack between ALL 4 Act-4 modules (Step 1 -> Step 2 -> Step 3 -> Caliper)!
    c1, c2, c3, th = 26.0, 44.5, 60.0, 0.42
    if tl < c1 - th:
        return _render_act4_step1(tl, t)
    elif tl <= c1 + th:
        return blend_optical_pair(_render_act4_step1(tl, t), _render_act4_step2(tl, t), (tl - (c1 - th)) / (2 * th))
    elif tl < c2 - th:
        return _render_act4_step2(tl, t)
    elif tl <= c2 + th:
        return blend_optical_pair(_render_act4_step2(tl, t), _render_act4_step3(tl, t), (tl - (c2 - th)) / (2 * th))
    elif tl < c3 - th:
        return _render_act4_step3(tl, t)
    elif tl <= c3 + th:
        return blend_optical_pair(_render_act4_step3(tl, t), _render_act4_caliper(tl, t), (tl - (c3 - th)) / (2 * th))
    else:
        return _render_act4_caliper(tl, t)


# ==============================================================================
# ACT 5 WORLD: GLOWING HERO mSAP PCB + CHECKLIST -> SILKY 1.20s SONAR DISSOLVE!
# ==============================================================================
def _render_act5_checklist(tl: float, t: float) -> Image.Image:
    uh = clamp(tl / 26.00)
    im = fit_cover_fast(_G["s5"], zoom=1.01 + 0.07 * uh, dy=16.0 * uh)
    im = vfx.apply_act5_hero_pulses(im, t)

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
                            fill=(14, 38, 30) if lit > 0.5 else (12, 17, 26),
                            outline=GREEN if lit > 0.5 else (40, 54, 76), width=2 if lit > 0.5 else 1)
        d.rounded_rectangle((82, ry + 18, 138, ry + 80), radius=9, fill=GOLD if lit > 0.5 else (32, 44, 64))
        draw_center_text(d, 110, ry + 34, num, F(MONO_B, 23), (8, 12, 18) if lit > 0.5 else SLATE)
        d.text((158, ry + 15), head, font=F(FONT_B, 22), fill=WHITE if lit > 0.5 else SLATE)
        d.text((158, ry + 53), desc, font=F(FONT_M, 19), fill=CYAN if lit > 0.5 else DIM)
    return im


def _render_act5_outro(tl: float) -> Image.Image:
    uo = clamp((tl - 24.80) / 5.00)
    fade_in  = smootherstep(clamp((tl - 24.80) / 0.85))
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
    tl = t - T_A4_END
    if tl <= 24.80:
        return _render_act5_checklist(tl, t)
    elif tl >= 26.00:
        return _render_act5_outro(tl)
    else:
        return blend_optical_pair(_render_act5_checklist(tl, t), _render_act5_outro(tl), (tl - 24.80) / 1.20, dolly=0.04)


# ==============================================================================
# MASTER FRAME DISPATCHER (ZERO HARD CUTS ANYWHERE!)
# ==============================================================================
def get_chrome_meta(t: float):
    if t < T_A1_END:
        if t < 11.5:
            c1, c2 = "In CAD, 25 um diff-pairs from a 0.40 mm AI BGA look clean:", "Full-height 16 GHz eye, smooth pulses & steady 50 Ohm Z0!"
        elif t < 22.0:
            c1, c2 = "Switch to REAL subtractive fab: acid undercut kills the link!", "Reflections bounce back, Z0 drifts +/-10% & eye collapses -4.1 dB!"
        else:
            c1, c2 = "Why does chemical etching hit a brick wall below 50 um?", "Watch the acid chamber live — you can't spray acid sideways!"
        return "ACT 01 · ULTRA-HDI WALL", "ACID KILLS FINE TRACES", "Live 16 GHz BGA signal waves · CAD vs Real Fab", c1, c2, (RED if t >= 11.8 else GREEN)
    elif t < T_A2_END:
        tl = t - T_A1_END
        if tl < 25.0:
            c1, c2 = "Watch FeCl3 acid spray eat DOWN & SIDEWAYS under photoresist", "Forming sloped 72 deg trapezoids instead of straight rectangles!"
        elif tl < 41.9:
            c1, c2 = "Drag width 50 -> 25 um: acid shaves -39% off the top crown!", "Leaving only a fragile 15.3 um knife-edge trapezoid on 15 um Cu"
        else:
            c1, c2 = "Zoom 2.4x under 500x AOI: minor etch drift severs traces open!", "Electrical current arcs & stops dead at the mouse-bite gap!"
        return "ACT 02 · LIVE ETCH LAB", "THE 72 deg TRAPEZOID", "Interactive acid-etch chamber & 2.4x AOI open-circuit scan", c1, c2, (RED if tl > 27.0 else CYAN)
    elif t < T_A3_END:
        tl = t - T_A2_END
        if tl < 20.5:
            c1, c2 = "Trap #1: 72 deg undercut eats -39% off the copper trace crown", "Distorted E-field lines push impedance off-target by +/-10%!"
        elif tl < 43.5:
            c1, c2 = "Trap #2: 16 GHz current (0.54 um) slams into 1.10 um foil teeth", "Zig-zag path erupts in I^2R heat -> 1.89x loss (3.18 dB/in)!"
        else:
            c1, c2 = "Trap #3: 355 nm UV laser scatters off coarse 2116 glass fibers", "Leaving jagged protruding stubs, voids & weak microvia plating!"
        return "ACT 03 · 3 ETCH TRAPS", "HOW ETCHING BREAKS HDI", "Live E-field, 16 GHz skin wave & 355 nm UV-laser physics", c1, c2, RED
    elif t < T_A4_END:
        tl = t - T_A3_END
        if tl < 26.0:
            c1, c2 = "Step 1: 4-Stage mSAP grows copper UPWARD inside an 88 deg mold", "2 um seed + electroplating + flash etch -> +/-5% Z0 tolerance!"
        elif tl < 44.5:
            c1, c2 = "Step 2: 16 GHz race — smooth mSAP seed (Rq 0.28) vs jagged foil", "Bullet wave glides flat -> drops loss 3.18 -> 2.15 dB/in (+4.1 dB!)"
        elif tl < 60.0:
            c1, c2 = "Step 3: 0.40 mm BGA escape — 1 fat track fails vs 3 mSAP tracks!", "Tripling escape density (5 with 15 um SAP) slashes layer count!"
        else:
            c1, c2 = "2000x pixel-locked cross-sections with live 2.0x wall zoom:", "Eroded 72 deg trapezoids (left) vs 88 deg mSAP rectangles (right)"
        tag = "ACT 04 · 2000x CALIPER" if tl >= 60.0 else "ACT 04 · mSAP SIMULATOR"
        tit = "72 deg vs 88 deg mSAP" if tl >= 60.0 else "HOW mSAP SOLVES IT"
        sub = "Pixel-locked 2000x metallography + live 2.0x optical loupe" if tl >= 60.0 else "Live 4-stage plating, 16 GHz wave race & BGA escape router"
        return tag, tit, sub, c1, c2, GREEN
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
    if 11.70 <= t <= 12.40:
        ev = math.exp(-((t - 11.90) / 0.16) ** 2)
        shake, ca = 5.2 * ev, 2.5 * ev
    elif (T_A1_END + 42.1) <= t <= (T_A1_END + 42.8):
        ev = math.exp(-((t - (T_A1_END + 42.3)) / 0.16) ** 2)
        shake, ca = 4.2 * ev, 2.0 * ev

    out = apply_cinema_pro_vfx(world, t, shake_amp=shake, ca_px=ca, bloom_str=0.22)
    return composite_global_chrome_smooth(out, t)


# ==============================================================================
# BROADCAST AUDIO MIXER (voice-00 + DYNAMIC CINEMA SCORE + INTERACTIVE SFX)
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
    u_maj = np.clip((t_arr - (T_A3_END - 1.0)) / 2.0, 0.0, 1.0)
    f_3rd = 196.00 * (1.0 - u_maj) + 207.65 * u_maj
    pad = (0.55 * np.sin(2 * np.pi * 82.41 * t_arr) +
           0.30 * np.sin(2 * np.pi * 123.47 * t_arr + 0.4) +
           0.18 * np.sin(2 * np.pi * f_3rd * t_arr) * (0.55 + 0.45 * np.sin(2 * np.pi * 0.21 * t_arr)))
    beat = np.exp(-((t_arr % 0.5) / 0.035)) * np.sin(2 * np.pi * 329.63 * t_arr) * 0.075
    fade_io = np.clip(t_arr / 1.5, 0.0, 1.0) * np.clip((TOTAL_DUR - t_arr) / 2.4, 0.0, 1.0)
    mg = (0.048 - 0.026 * duck) * fade_io
    mix_L += (pad * 0.95 + beat) * mg
    mix_R += (pad * 1.05 - beat * 0.85) * mg

    rng = np.random.default_rng(2129)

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
            sig = np.exp(-ts / 0.009) * (0.7 * np.sin(2 * np.pi * 1720 * ts) + 0.4 * np.sin(2 * np.pi * 3340 * ts)) * 0.22
        elif kind == "snap":
            dur = int(0.36 * sr)
            ts = np.arange(dur) / sr
            sig = (np.exp(-ts / 0.015) * rng.normal(0, 1.0, dur) * 0.48 +
                   np.exp(-ts / 0.12) * np.sin(2 * np.pi * 62 * ts) * 0.85) * 0.30
        elif kind == "laser":
            dur = int(3.00 * sr)
            ts = np.arange(dur) / sr
            env = np.maximum(0.0, np.sin(np.pi * ts / 3.00))
            sig = env * (0.5 * np.sin(2 * np.pi * (460 + 260 * ts) * ts) + 0.3 * np.sin(2 * np.pi * 1318.5 * ts)) * 0.15
        elif kind == "chime":
            dur = int(0.75 * sr)
            ts = np.arange(dur) / sr
            sig = np.exp(-ts / 0.24) * (0.5 * np.sin(2 * np.pi * 880 * ts) + 0.5 * np.sin(2 * np.pi * 1318.5 * ts)) * 0.17
        elif kind == "sonar":
            dur = int(2.20 * sr)
            ts = np.arange(dur) / sr
            sig = np.exp(-ts / 0.70) * (0.65 * np.sin(2 * np.pi * 659.25 * ts) + 0.35 * np.sin(2 * np.pi * 1318.51 * ts)) * 0.18
        else:
            return
        i1 = min(n_tot, i0 + len(sig))
        if i1 > i0:
            mix_L[i0:i1] += sig[: i1 - i0]
            mix_R[i0:i1] += sig[: i1 - i0]

    for ct in ACT_CUTS:
        add_sfx(ct - TRANS_HALF, "whoosh")
    for sub_t in [T_A1_END + 41.9, T_A2_END + 20.5, T_A2_END + 43.5,
                  T_A3_END + 26.0, T_A3_END + 44.5, T_A3_END + 60.0]:
        add_sfx(sub_t - 0.42, "whoosh")
    add_sfx(T_A4_END + 24.80, "whoosh")

    add_sfx(11.80, "snap")
    add_sfx(T_A1_END + 2.00, "click")
    add_sfx(T_A1_END + 25.00, "click")
    add_sfx(T_A1_END + 42.30, "snap")
    add_sfx(T_A2_END + 1.60, "click")
    add_sfx(T_A2_END + 22.00, "click")
    add_sfx(T_A2_END + 45.00, "click")
    add_sfx(T_A3_END + 1.20, "click")
    add_sfx(T_A3_END + 21.00, "laser")
    add_sfx(T_A3_END + 26.50, "click")
    add_sfx(T_A3_END + 45.00, "click")
    add_sfx(T_A3_END + 49.00, "chime")
    add_sfx(T_A3_END + 55.50, "chime")
    add_sfx(T_A4_END + 25.20, "sonar")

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

    rng = np.random.default_rng(2129)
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
    out_dir = Path("/tmp/uhdi_v2_preview")
    out_dir.mkdir(parents=True, exist_ok=True)
    times = [
        6.0, 16.0, 44.0, 68.0,      # Act 1 CAD -> Act 1 FAIL -> Act 2A Acid Spraying -> Act 2A 25um -39% Collapse!
        80.0, 98.0, 120.0, 142.0,   # Act 2B 2.4x Loupe & Arc -> Act 3 Trap 1 E-Field -> Trap 2 Skin Wave -> Trap 3 UV Laser!
        166.5, 175.6, 186.0, 200.5, # Act 4 Step 1 Cu2+ Plating -> Step 1 Laser Reveal -> Step 2 16G Race -> Step 3 1-trk DRC FAIL!
        205.5, 224.0, 254.0, 260.6, # Act 4 Step 3 3-trk mSAP PASS! -> Sub-4B 2.0x Loupe Caliper -> Act 5 Pulses -> Smooth Outro Dissolve!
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
        sheet.save(out_dir / f"sheet_v2_part{si + 1}.jpg", quality=92)
    print(f"v2 Preview complete: 16 frames in {dt:.2f}s ({16.0/dt:.2f} fps single-core) -> /tmp/uhdi_v2_preview/sheet_v2_part1.jpg & part2.jpg")


def run_full_render():
    t0 = time.time()
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    master_wav = BUILD_DIR / "audio_master_v2_r128.wav"
    print("[1/3] Mixing v2 broadcast audio (voice-00 + score + interactive VFX SFX + EBU R128)...")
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
