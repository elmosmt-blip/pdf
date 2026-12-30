#!/usr/bin/env python3
"""
SMTInsider Reel #19 — PCB Z-Axis CTE, Glass Transition (Tg) & Via Barrel Cracking in 260C Reflow
================================================================================================
100% Photorealistic Studio Macro & Real 1000x Polarized IPC-TM-650 Metallography — ZERO Cartoon!
Cinema-Interactive v5.6 PRO VFX Broadcast Master (1080x1920 @ 30fps, 245.00s / 7,350 frames):
  - Verified against src/engine/calculators/ext_laminate_cavity_qa.js (IPC-4101/21 vs /126 vs /11,
    IPC-6012F Class 3, IPC-TM-650 2.6.26A IST & 2.6.27B 6x Reflow).
  - Genuine 0.84s dual-scene optical focus-rack transitions (ZERO hard cuts across all acts/sub-acts).
  - Interactive ghost-fault dual-channel Thermal + 4-Wire IST oscilloscope, live 25C->260C TMA
    dilatometer knee scrubber, 3-specimen failure-analysis microscope console, live laser-wipe
    barrel upgrade (cracked Tg 130C -> pristine Class 3 25 um High-Tg 180C), 1000x optical split-caliper,
    and frosted-glass IPC-4101 checklist + Golden Anamorphic Sonar Outro.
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

BASE_DIR = Path("/home/user/pdf/demos/reel_z_cte_tg")
SCENE_DIR = BASE_DIR / "scenes"
AUDIO_DIR = BASE_DIR / "audio"
BUILD_DIR = BASE_DIR / "build"
OUT_MP4 = BASE_DIR / "SMTInsider_PCB_Z_CTE_Tg_Via_Cracking_9x16.mp4"
FFMPEG_BIN = "/tmp/c2v-bin/ffmpeg"

W, H = 1080, 1920
FPS = 30
TOTAL_DUR = 245.00
TOTAL_FRAMES = int(round(TOTAL_DUR * FPS))  # 7,350 frames

# Exact 5-Act Timeline locked to voice-00 stems (31.20, 55.45, 51.12, 75.15, 23.61s)
T_A1_END = 32.00
T_A2_END = 88.40
T_A3_END = 140.40
T_A4_END = 216.60
ACT_CUTS = [T_A1_END, T_A2_END, T_A3_END, T_A4_END]
TRANS_HALF = 0.42  # Mandatory 0.84s dual-scene optical focus-rack transitions!

VO_STEMS = [
    ("vo_01_hook.wav",    0.30),
    ("vo_02_physics.wav", 32.30),
    ("vo_03_trap.wav",    88.70),
    ("vo_04_fix.wav",    140.70),
    ("vo_05_rule.wav",   216.90),
]

# Static Broadcast Fonts (verified ASCII-safe glyph set)
FONT_B = "/tmp/ttf/Inter-Bold.ttf"
FONT_M = "/tmp/ttf/Inter-Medium.ttf"
MONO_B = "/tmp/ttf/JetBrainsMono-Bold.ttf"
MONO_M = "/tmp/ttf/JetBrainsMono-Medium.ttf"

# Keysight / Apple Cleanroom Frosted-Glass Palette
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


def fit_cover_fast(im_pre: Image.Image, zoom: float = 1.0, dx: float = 0.0, dy: float = 0.0) -> Image.Image:
    """Fast high-quality crop/zoom from pre-sized 1296x2304 plate (1.20x headroom)."""
    sw, sh = im_pre.size
    # View window inside pre-sized image inversely proportional to zoom!
    eff_z = max(1.0, zoom)
    cw = int(round(W * (sw / (W * eff_z))))
    ch = int(round(H * (sh / (H * eff_z))))
    cw = max(200, min(sw, cw))
    ch = max(200, min(sh, ch))
    x0 = int(round((sw - cw) * 0.5 + dx))
    y0 = int(round((sh - ch) * 0.5 + dy))
    x0 = max(0, min(sw - cw, x0))
    y0 = max(0, min(sh - ch, y0))
    return im_pre.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.Resampling.BILINEAR)


def draw_glass(base: Image.Image, box, fill=GLASS_BG, outline=GLASS_BD, radius: int = 16, width: int = 1, sheen_u: float = -1.0) -> Image.Image:
    """True frosted-glass panel: blurred real backdrop strictly inside panel bbox + 1px hairline rim."""
    x0, y0, x1, y1 = [int(v) for v in box]
    x0c, y0c = max(0, x0), max(0, y0)
    x1c, y1c = min(base.width, x1), min(base.height, y1)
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
# VERIFIED IPC-4101 Z-AXIS THERMAL EXPANSION ENGINE (ext_laminate_cavity_qa.js)
# ==============================================================================
BOARD_T_MM = 2.40  # 12-Layer enterprise server PCB (2.4 mm = 94.5 mil)
CU_CTE_PPM = 17.0


def calc_z_expansion(temp_c: float, tg_c: float, a1_ppm: float, a2_ppm: float):
    """Exact formula from src/engine/calculators/ext_laminate_cavity_qa.js."""
    dt1 = max(0.0, min(temp_c, tg_c) - 25.0)
    dt2 = max(0.0, temp_c - tg_c)
    pct = (dt1 * a1_ppm + dt2 * a2_ppm) * 1e-4
    um = (BOARD_T_MM * 1000.0 * pct) / 100.0
    cu_pct = max(0.0, temp_c - 25.0) * CU_CTE_PPM * 1e-4
    cu_um = (BOARD_T_MM * 1000.0 * cu_pct) / 100.0
    return pct, um, cu_pct, cu_um


def add_z_expansion_dic_shimmer(im: Image.Image, temp_c: float, tg_c: float, t: float) -> Image.Image:
    """
    Subtle translucent scientific DIC optical vertical-strain shimmer over the real FR-4 fiberglass
    plies in zcte_s2_via_microsection_intact.png as temperature climbs past Tg = 130C!
    """
    over_u = clamp((temp_c - 95.0) / 165.0)
    if over_u <= 0.02:
        return im
    arr = np.asarray(im, dtype=np.float32)
    yy, xx = _G["yy"], _G["xx"]
    # FR-4 dielectric occupies y=430..1490 outside the center via hole (|x-540| > 135)
    in_fr4 = np.clip((yy - 430.0) / 40.0, 0.0, 1.0) * np.clip((1490.0 - yy) / 40.0, 0.0, 1.0)
    off_hole = np.clip((np.abs(xx - 540.0) - 125.0) / 35.0, 0.0, 1.0)
    # Waist stress band right at mid-board y=960 where vertical tensile load peaks on the copper barrel!
    waist = np.exp(-((yy - 960.0) / 115.0) ** 2) * np.exp(-((np.abs(xx - 540.0) - 140.0) / 55.0) ** 2)
    # Upward/downward thermal expansion optical interference waves
    wave = 0.5 + 0.5 * np.sin((np.abs(yy - 960.0) * 0.045) - t * 5.2)
    rubbery = smoothstep(tg_c - 5.0, tg_c + 35.0, temp_c)

    # Warm amber->crimson DIC optical glow strictly additive & translucent (real fibers remain 100% crisp!)
    a_bg = in_fr4 * off_hole * (0.14 * over_u + 0.20 * rubbery * wave)
    a_w  = waist * (0.45 * rubbery * (0.75 + 0.25 * math.sin(t * 7.0)))
    arr[:, :, 0] += 185.0 * a_bg + 255.0 * a_w
    arr[:, :, 1] += (105.0 * (1.0 - 0.65 * rubbery)) * a_bg + 42.0 * a_w
    arr[:, :, 2] += 18.0 * a_bg + 58.0 * a_w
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
        mix += (13.0 * bell) * np.array([1.0, 0.88, 0.68], dtype=np.float32)[None, None, :]
    return Image.fromarray(np.clip(mix, 0, 255).astype(np.uint8))


def apply_cinema_pro_vfx(im: Image.Image, t: float, shake_amp: float = 0.0, ca_px: float = 0.0, bloom_str: float = 0.21) -> Image.Image:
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
        hi = np.clip((lum - 168.0) / 88.0, 0.0, 1.0)[:, :, None] * arr
        q = Image.fromarray(np.clip(hi, 0, 255).astype(np.uint8)).resize((W // 4, H // 4), Image.Resampling.BILINEAR)
        b_soft = np.asarray(q.filter(ImageFilter.GaussianBlur(radius=6.5)).resize((W, H), Image.Resampling.BILINEAR), dtype=np.float32)
        b_hot  = np.asarray(q.filter(ImageFilter.GaussianBlur(radius=2.0)).resize((W, H), Image.Resampling.BILINEAR), dtype=np.float32)
        arr += bloom_str * (0.65 * b_soft + 0.45 * b_hot)
    arr += _G["bokeh_base"] * (0.55 + 0.45 * math.sin(t * 0.85))
    arr *= _G["scrim_mul"]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def composite_global_chrome(im: Image.Image, t: float, act_tag: str, title: str, subtitle: str,
                            cap1: str, cap2: str, accent) -> Image.Image:
    if t >= T_A4_END + 24.40:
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
    d.text((216, 38), "· IPC-4101 / IPC-6012F LAB", font=F(MONO_M, 19), fill=SLATE)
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
# ACT 1 WORLD: 260C REFLOW OVEN + GHOST INTERMITTENT THERMAL/CONTINUITY SCOPE
# ==============================================================================
def render_world_act1(t: float) -> Image.Image:
    u_a = clamp(t / T_A1_END)
    # Realistic slow conveyor macro glide over glossy 12-layer server PCB inside 260C oven
    im = fit_cover_fast(_G["s1"], zoom=1.02 + 0.08 * u_a, dx=-18.0 * u_a, dy=20.0 * u_a)

    # Temperature profile simulating Ghost Intermittent Fault:
    # 0..8s: 25C (PASS) -> 8..16s: ramps to 215C -> OPENS at 14.5s! -> 18..25s: cools back to 35C -> HEALS!
    if t < 7.5:
        temp_c = 25.0 + 3.0 * smoothstep(0.0, 7.5, t)
    elif t < 16.5:
        temp_c = lerp(28.0, 220.0, smoothstep(7.5, 16.5, t))
    elif t < 18.5:
        temp_c = 220.0
    elif t < 25.5:
        temp_c = lerp(220.0, 32.0, smoothstep(18.5, 25.5, t))
    else:
        temp_c = 32.0

    is_open = (temp_c >= 148.0)
    healed = (t >= 23.5)

    d_bg = ImageDraw.Draw(im)
    if t > 11.5:
        draw_optical_reticle(d_bg, 540, 880, 84, col=RED if is_open else (AMBER if healed else CYAN), pulse=math.sin(t * 6.5))

    # Sleek Frosted-Glass Dual-Channel Thermal T(t) + 4-Wire IST Continuity Scope (y=1145..1605)
    im = draw_glass(im, (40, 1145, W - 40, 1605), fill=GLASS_BG, outline=(255, 76, 94, 185) if is_open else GLASS_BD, radius=18, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 1166), "LIVE THERMAL + 4-WIRE VIA CONTINUITY MONITOR", font=F(MONO_B, 19), fill=RED if is_open else CYAN)

    if is_open:
        st_txt, st_col = "OPEN @ HOT!", RED
        r_txt, r_col = "R = OPEN (>10 MOhm)", RED
    elif healed:
        st_txt, st_col = "GHOST HEALED!", AMBER
        r_txt, r_col = "R = 1.04 Ohm (FALSE OK)", AMBER
    else:
        st_txt, st_col = "ROOM TEMP OK", GREEN
        r_txt, r_col = "R = 1.00 Ohm", GREEN
    draw_pill(d, 772, 1160, st_txt, bg=st_col, fg=(8, 12, 18), font=F(MONO_B, 18), pad_x=13, pad_y=5)

    d.text((68, 1204), f"TEMP: {temp_c:5.1f} deg C", font=F(MONO_B, 31), fill=RED if temp_c > 130 else WHITE)
    d.text((540, 1208), r_txt, font=F(MONO_B, 24), fill=r_col)

    gx0, gy0, gx1, gy1 = 68, 1258, W - 68, 1482
    d.rounded_rectangle((gx0, gy0, gx1, gy1), radius=10, fill=(6, 10, 16), outline=(38, 52, 74), width=1)
    for k in range(1, 4):
        yy = int(lerp(gy0, gy1, k / 4.0))
        d.line((gx0 + 4, yy, gx1 - 4, yy), fill=(20, 30, 44), width=1)

    # Tg = 130C dashed warning line
    y_tg = int(lerp(gy1 - 18, gy0 + 22, (130.0 - 20.0) / 220.0))
    for xx in range(gx0 + 8, gx1 - 8, 22):
        d.line((xx, y_tg, min(gx1 - 8, xx + 12), y_tg), fill=GOLD, width=2)
    d.text((gx0 + 12, y_tg - 23), "FR-4 Tg = 130 C (RUBBERY KNEE)", font=F(MONO_M, 15), fill=GOLD)

    # Plot both Temperature curve (amber) & Resistance continuity curve (green->red->amber!)
    cur_f = clamp(t / 28.0, 0.02, 1.0)
    t_pts, r_pts = [], []
    for i in range(160):
        f = (i / 159.0) * cur_f
        ts = f * 28.0
        px = int(lerp(gx0 + 12, gx1 - 12, f))
        if ts < 7.5:
            tc = 25.0 + 3.0 * smoothstep(0.0, 7.5, ts)
        elif ts < 16.5:
            tc = lerp(28.0, 220.0, smoothstep(7.5, 16.5, ts))
        elif ts < 18.5:
            tc = 220.0
        elif ts < 25.5:
            tc = lerp(220.0, 32.0, smoothstep(18.5, 25.5, ts))
        else:
            tc = 32.0
        ty = int(lerp(gy1 - 18, gy0 + 22, clamp((tc - 20.0) / 220.0)))
        t_pts.append((px, ty))

        # Resistance jumps straight to OPEN above 148C, then slams back down to 1.04 Ohm below 148C!
        if tc >= 148.0:
            ry = gy0 + 16
        elif tc >= 132.0:
            ry = int(lerp(gy1 - 24, gy0 + 22, (tc - 132.0) / 16.0))
        else:
            ry = gy1 - 24 + int(2 * math.sin(ts * 6.0))
        r_pts.append((px, ry))

    if len(t_pts) >= 2:
        d.line(t_pts, fill=AMBER, width=3)
        d.line(r_pts, fill=RED if is_open else (AMBER if healed else GREEN), width=4)
        rx, ry = r_pts[-1]
        d.ellipse((rx - 7, ry - 7, rx + 7, ry + 7), fill=WHITE, outline=RED if is_open else GREEN, width=3)
    if t > 15.0:
        d.text((gx0 + 345, gy0 + 28), "OPEN @ HOT · CLOSES @ COLD!", font=F(MONO_B, 17), fill=RED)

    # Bottom 4-Metric Strip (y=1500..1584)
    metrics = [("BOARD t", "2.4 mm (12L)", CYAN), ("LAMINATE", "FR-4 Tg130", RED), ("Z-STRETCH", "111 um!", RED), ("CU BARREL", "9.6 um", GREEN)]
    cw = (W - 136 - 36) // 4
    for i, (lbl, val, col) in enumerate(metrics):
        bx = 68 + i * (cw + 12)
        d.rounded_rectangle((bx, 1500, bx + cw, 1584), radius=10, fill=(12, 17, 26), outline=(42, 58, 82), width=1)
        draw_center_text(d, bx + cw // 2, 1510, lbl, F(MONO_M, 15), SLATE)
        draw_center_text(d, bx + cw // 2, 1538, val, F(MONO_B, 21), col)
    return im


# ==============================================================================
# ACT 2 WORLD: LIVE TMA DILATOMETER KNEE (25C->260C) + 1000x BARREL SNAP
# ==============================================================================
def _render_act2_tma(tl: float, t: float) -> Image.Image:
    # Live temperature scrubber ramps smoothly 25C -> 130C (at tl=16.5s) -> 260C (at tl=32.0s)!
    u_t = smoothstep(2.0, 32.0, tl)
    temp_c = lerp(25.0, 260.0, u_t)
    pct, um, cu_pct, cu_um = calc_z_expansion(temp_c, 130.0, 70.0, 300.0)
    above_tg = (temp_c >= 130.0)

    # Full-bleed REAL 1000x PTH metallograph + translucent optical DIC vertical-stretch shimmer!
    im = fit_cover_fast(_G["s2_ok"], zoom=1.02 + 0.07 * u_t)
    im = add_z_expansion_dic_shimmer(im, temp_c, 130.0, t)

    # Top Frosted-Glass Live Reflow Temperature Scrubber (y=264..444)
    im = draw_glass(im, (40, 264, W - 40, 444), fill=GLASS_BG, outline=(255, 76, 94, 185) if above_tg else GLASS_BD, radius=16, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 282), "REFLOW OVEN TEMPERATURE SCRUBBER (25 -> 260 C)", font=F(MONO_B, 19), fill=RED if above_tg else CYAN)
    d.text((774, 278), f"T = {temp_c:5.1f} C", font=F(MONO_B, 27), fill=RED if above_tg else GOLD)

    sx0, sx1, sy = 72, W - 72, 336
    d.rounded_rectangle((sx0, sy - 5, sx1, sy + 5), radius=5, fill=(28, 38, 56))
    # Mark exact Tg = 130C knee tick on slider!
    x_tg = int(lerp(sx0, sx1, (130.0 - 25.0) / 235.0))
    d.line((x_tg, sy - 14, x_tg, sy + 14), fill=GOLD, width=3)
    kx = int(lerp(sx0, sx1, (temp_c - 25.0) / 235.0))
    d.rounded_rectangle((sx0, sy - 5, kx, sy + 5), radius=5, fill=RED if above_tg else AMBER)
    d.ellipse((kx - 14, sy - 14, kx + 14, sy + 14), fill=WHITE, outline=RED if above_tg else CYAN, width=3)
    d.text((sx0, 356), "25 C", font=F(MONO_M, 16), fill=CYAN)
    draw_center_text(d, x_tg, 356, "Tg = 130 C (4.3x JUMP!)", F(MONO_B, 16), GOLD)
    d.text((sx1 - 62, 356), "260 C", font=F(MONO_M, 16), fill=RED)

    d.text((72, 396), f"FR-4 Z-CTE: {'300 ppm/C (RUBBERY!)' if above_tg else '70 ppm/C (GLASSY)'}", font=F(MONO_B, 21), fill=RED if above_tg else AMBER)
    d.text((620, 396), f"MISMATCH: +{um - cu_um:.1f} um", font=F(MONO_B, 21), fill=RED if (um - cu_um) > 25 else GOLD)

    # Subtle optical callouts on the real 1000x PTH cross-section
    if above_tg:
        draw_optical_reticle(d, 540, 960, 118, col=RED, pulse=math.sin(t * 7.0))
        draw_pill(d, 720, 880, f"FR-4: +{um:.0f} um UP!", bg=RED, fg=WHITE, font=F(MONO_B, 18), pad_x=12, pad_y=5)
        draw_pill(d, 64, 880, f"CU BARREL: +{cu_um:.1f} um", bg=CYAN, fg=(8, 12, 18), font=F(MONO_B, 18), pad_x=12, pad_y=5)

    # Bottom Live TMA Dilatometer Curve Delta-Z(T) Glass Card (y=1295..1670)
    im = draw_glass(im, (40, 1295, W - 40, 1670), fill=GLASS_BG, outline=GLASS_BD, radius=18, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 1314), "TMA DILATOMETER: Z-AXIS EXPANSION vs TEMP (2.4 mm PCB)", font=F(MONO_B, 19), fill=CYAN)

    px0, py0, px1, py1 = 68, 1348, 676, 1646
    d.rounded_rectangle((px0, py0, px1, py1), radius=10, fill=(6, 10, 16), outline=(38, 54, 76), width=1)

    def tma_xy(tc: float, z_um: float):
        ux = clamp((tc - 25.0) / 245.0)
        uy = clamp(z_um / 125.0)
        return int(lerp(px0 + 50, px1 - 20, ux)), int(lerp(py1 - 30, py0 + 20, uy))

    for tv in [50, 130, 200, 260]:
        gx, _ = tma_xy(tv, 0)
        d.line((gx, py0 + 16, gx, py1 - 28), fill=(52, 44, 24) if tv == 130 else (20, 30, 46), width=2 if tv == 130 else 1)
        draw_center_text(d, gx, py1 - 24, f"{tv}C", F(MONO_B if tv == 130 else MONO_M, 15), GOLD if tv == 130 else SLATE)
    for zv in [25, 50, 75, 100]:
        _, gy = tma_xy(25, zv)
        d.line((px0 + 48, gy, px1 - 14, gy), fill=(20, 30, 46), width=1)
        d.text((px0 + 6, gy - 8), f"{zv}um", font=F(MONO_M, 13), fill=SLATE)

    # Full Copper Reference Curve (17 ppm/C) & Live FR-4 Curve up to temp_c!
    cu_pts, fr_pts = [], []
    for k in range(60):
        tc = lerp(25.0, temp_c, k / 59.0)
        _, z_fr, _, z_cu = calc_z_expansion(tc, 130.0, 70.0, 300.0)
        cu_pts.append(tma_xy(tc, z_cu))
        fr_pts.append(tma_xy(tc, z_fr))
    # Faint preview of full 260C curve
    full_fr = [tma_xy(lerp(25, 260, k / 49.0), calc_z_expansion(lerp(25, 260, k / 49.0), 130, 70, 300)[1]) for k in range(50)]
    d.line(full_fr, fill=(72, 26, 34), width=2)
    if len(cu_pts) >= 2:
        d.line(cu_pts, fill=CYAN, width=3)
        d.line(fr_pts, fill=RED if above_tg else AMBER, width=4)
        fx, fy = fr_pts[-1]
        d.ellipse((fx - 8, fy - 8, fx + 8, fy + 8), fill=WHITE, outline=RED if above_tg else AMBER, width=3)

    d.text((px0 + 68, py0 + 26), "FR-4 (a2=300 ppm/C)", font=F(MONO_B, 15), fill=RED)
    d.text((px0 + 365, py1 - 66), "COPPER (17 ppm/C)", font=F(MONO_B, 15), fill=CYAN)

    # Right Live Telemetry Stack
    rows = [
        ("LAMINATE", "IPC-4101/21", RED),
        ("Tg KNEE", "130 deg C", GOLD),
        ("FR-4 dZ", f"{um:.1f} um ({pct:.2f}%)", RED if above_tg else AMBER),
        ("COPPER dZ", f"{cu_um:.1f} um ({cu_pct:.2f}%)", CYAN),
        ("RATIO", f"{(um / max(0.5, cu_um)):.1f}x COPPER!", RED if above_tg else GOLD),
    ]
    for i, (k, v, c) in enumerate(rows):
        ry = 1358 + i * 56
        d.text((696, ry), k, font=F(MONO_M, 15), fill=SLATE)
        d.text((810, ry), v, font=F(MONO_B, 17), fill=c)
        if i < len(rows) - 1:
            d.line((696, ry + 36, W - 64, ry + 36), fill=(26, 36, 52), width=1)

    if tl < 33.5:
        draw_cursor(d, kx, sy + 6, click_pulse=math.exp(-((tl - 2.0) / 0.30) ** 2))
    return im


def _render_act2_cracked(tl: float, t: float) -> Image.Image:
    """Real 1000x Polarized Metallograph of Snapped Circumferential Via Barrel Crack!"""
    u = clamp((tl - 40.5) / 16.0)
    im = fit_cover_fast(_G["s2_crack"], zoom=1.03 + 0.10 * u)
    d = ImageDraw.Draw(im)
    draw_optical_reticle(d, 540, 960, 128, col=RED, pulse=math.sin(t * 7.5))
    draw_pill(d, 692, 875, "BARREL SNAP @ WAIST", bg=RED, fg=WHITE, font=F(MONO_B, 18), pad_x=12, pad_y=5)

    im = draw_glass(im, (40, 1410, W - 40, 1665), fill=GLASS_BG, outline=(255, 76, 94, 185), radius=18, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 1432), "1000x IPC-TM-650 MICROSECTION · CIRCUMFERENTIAL BARREL FRACTURE", font=F(MONO_B, 19), fill=RED)
    d.text((68, 1474), "111 um vertical Z-axis stretch snaps thin 18 um copper barrel cleanly in half", font=F(FONT_M, 23), fill=WHITE)
    d.text((68, 1516), "Fracture propagates outward straight into olive-amber woven E-glass resin", font=F(FONT_M, 22), fill=SLATE)
    d.line((68, 1585, 228, 1585), fill=WHITE, width=4)
    d.line((68, 1577, 68, 1593), fill=WHITE, width=3)
    d.line((228, 1577, 228, 1593), fill=WHITE, width=3)
    d.text((246, 1572), "20 um · IPC-TM-650 CROSS-SECTION", font=F(MONO_M, 18), fill=CYAN)
    draw_pill(d, 742, 1564, "OPEN @ 260 C REFLOW", bg=RED, fg=WHITE, font=F(MONO_B, 19), pad_x=13, pad_y=6)
    return im


def render_world_act2(t: float) -> Image.Image:
    tl = t - T_A1_END  # 0 .. 56.4s
    t_sub = 40.5
    if tl < t_sub - TRANS_HALF:
        return _render_act2_tma(tl, t)
    elif tl > t_sub + TRANS_HALF:
        return _render_act2_cracked(tl, t)
    else:
        return blend_optical_pair(_render_act2_tma(tl, t), _render_act2_cracked(tl, t), (tl - (t_sub - TRANS_HALF)) / (2 * TRANS_HALF))


# ==============================================================================
# ACT 3 WORLD: 3 REAL FAILURE-ANALYSIS METALLOGRAPHS (FOCUS-RACK SWITCHING!)
# ==============================================================================
def _render_act3_mode(idx: int, tl: float, t: float) -> Image.Image:
    if idx == 0:
        im = fit_cover_fast(_G["s2_crack"], zoom=1.03 + 0.08 * clamp(tl / 19.6))
        d = ImageDraw.Draw(im)
        draw_optical_reticle(d, 540, 960, 118, col=RED, pulse=math.sin(t * 7.0))
        draw_pill(d, 680, 860, "OPEN HOT / CLOSED COLD", bg=RED, fg=WHITE, font=F(MONO_B, 18), pad_x=12, pad_y=5)
    elif idx == 1:
        im = fit_cover_fast(_G["s3_icd"], zoom=1.03 + 0.08 * clamp((tl - 19.6) / 14.5))
        d = ImageDraw.Draw(im)
        draw_optical_reticle(d, 495, 960, 96, col=AMBER, pulse=math.sin(t * 7.0))
        draw_pill(d, 616, 860, "ICD FOIL SEPARATION", bg=AMBER, fg=(8, 12, 18), font=F(MONO_B, 18), pad_x=12, pad_y=5)
    else:
        im = fit_cover_fast(_G["s3_delam"], zoom=1.03 + 0.08 * clamp((tl - 34.1) / 17.9))
        d = ImageDraw.Draw(im)
        draw_optical_reticle(d, 470, 960, 108, col=RED, pulse=math.sin(t * 7.0))
        draw_pill(d, 600, 825, "GAS-POCKET DELAM!", bg=RED, fg=WHITE, font=F(MONO_B, 18), pad_x=12, pad_y=5)
        draw_pill(d, 56, 720, "WHITE MEASLING", bg=GOLD, fg=(8, 12, 18), font=F(MONO_B, 17), pad_x=12, pad_y=5)

    # Top Compact Frosted-Glass Fault KPI Strip (y=264..404)
    im = draw_glass(im, (40, 264, W - 40, 404), fill=GLASS_BG, outline=(255, 76, 94, 175), radius=16, width=1)
    d = ImageDraw.Draw(im)
    kpis = [
        [("Z-MISMATCH", "101.6 um", RED), ("PLATING WALL", "18 um (THIN)", AMBER), ("SYMPTOM", "GHOST OPEN", RED)],
        [("INTERFACE", "ICD SEPARATION", RED), ("ALPHA-2 CTE", "300 ppm/C", AMBER), ("PLANE BOND", "TORN OPEN", RED)],
        [("T-288 LIMIT", "2 MIN (FAIL)", RED), ("RESIN Td", "300 deg C", AMBER), ("6x REFLOW", "DELAMINATED", RED)],
    ][idx]
    kw = (W - 136 - 24) // 3
    for i, (lbl, val, col) in enumerate(kpis):
        bx = 68 + i * (kw + 12)
        d.rounded_rectangle((bx, 286, bx + kw, 382), radius=10, fill=(14, 12, 18), outline=(120, 40, 52), width=1)
        draw_center_text(d, bx + kw // 2, 298, lbl, F(MONO_M, 16), SLATE)
        draw_center_text(d, bx + kw // 2, 330, val, F(MONO_B, 22), col)

    # Bottom Interactive 3-Specimen Microscope Selector Console (y=1345..1670)
    im = draw_glass(im, (40, 1345, W - 40, 1670), fill=GLASS_BG, outline=GLASS_BD, radius=18, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 1362), "IPC FAILURE-ANALYSIS MICROSCOPE — SELECT SPECIMEN", font=F(MONO_B, 18), fill=SLATE)
    cards = [
        ("01", "CIRCUMFERENTIAL BARREL CRACK", "101 um Z-stretch snaps 18 um wall · opens hot", "GHOST OPEN"),
        ("02", "INNER-LAYER PAD SEPARATION (ICD)", "Rubbery epoxy rips power planes off hole wall", "FOIL LIFT"),
        ("03", "LAMINATE DELAMINATION & MEASLING", "T-288 = 2 min · Td 300 C outgasses glass plies", "BLISTER"),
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
        draw_pill(d, W - 238, by0 + 19, bdg, bg=RED if on else (28, 38, 56), fg=WHITE if on else SLATE, font=F(MONO_B, 16), pad_x=11, pad_y=5)
        btn_centers.append((725, (by0 + by1) // 2))

    if tl < 19.6:
        cx, cy = btn_centers[0]
        cp = math.exp(-((tl - 1.6) / 0.30) ** 2)
    elif tl < 34.1:
        um = smoothstep(18.8, 20.4, tl)
        cx, cy = lerp(btn_centers[0][0], btn_centers[1][0], um), lerp(btn_centers[0][1], btn_centers[1][1], um)
        cp = math.exp(-((tl - 21.1) / 0.30) ** 2)
    else:
        um = smoothstep(33.3, 34.9, tl)
        cx, cy = lerp(btn_centers[1][0], btn_centers[2][0], um), lerp(btn_centers[1][1], btn_centers[2][1], um)
        cp = math.exp(-((tl - 35.6) / 0.30) ** 2)
    draw_cursor(d, cx, cy + 6, click_pulse=cp)
    return im


def render_world_act3(t: float) -> Image.Image:
    tl = t - T_A2_END  # 0 .. 52.0s
    c1, c2, th = 19.6, 34.1, 0.36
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
# ACT 4 WORLD: 3-STEP IPC-4101/CLASS 3 LASER STUDIO + LIVE TMA + 1000x CALIPER
# ==============================================================================
def _render_act4_studio(tl: float, t: float) -> Image.Image:
    # Synced to vo_04_fix.wav (75.15s):
    # Step 1 (Tg 130 -> High-Tg 180C IPC-4101/126): click @ tl=2.6s
    # Step 2 (IPC-6012F Class 3 >=25 um Plating):   click @ tl=23.1s -> LIVE LASER WIPE!
    # Step 3 (Ceramic Low-CTE RO4350B 32 ppm/C):    click @ tl=43.1s
    s1_u = smoothstep(2.6, 5.2, tl)
    s2_u = smoothstep(23.1, 25.8, tl)
    s3_u = smoothstep(43.1, 45.8, tl)

    # Smooth interpolated laminate physics across all 3 upgrades!
    tg_c = lerp(lerp(130.0, 180.0, s1_u), 280.0, s3_u)
    a1   = lerp(lerp(70.0, 45.0, s1_u), 32.0, s3_u)
    a2   = lerp(lerp(300.0, 230.0, s1_u), 32.0, s3_u)
    pct, um, cu_pct, cu_um = calc_z_expansion(260.0, tg_c, a1, a2)
    t288 = int(round(lerp(lerp(2.0, 15.0, s1_u), 60.0, s3_u)))
    ist_dr = lerp(lerp(18.5, 4.2, s1_u), 1.8, s2_u) * lerp(1.0, 0.45, s3_u)
    passed = (s2_u >= 0.95)

    # LIVE LASER OPTICAL WIPE TRANSFORMING SNAPPED LOW-Tg BARREL -> THICK CLASS 3 25 um BARREL!!
    zoom = lerp(1.04, 1.01, s3_u)
    im_bad = fit_cover_fast(_G["s2_crack"], zoom=zoom)
    im_ok  = fit_cover_fast(_G["s4_c3"], zoom=zoom)

    if s2_u <= 0.001:
        im = im_bad
    elif s2_u >= 0.999:
        im = im_ok
    else:
        sweep_x = int(lerp(80, W - 80, s2_u))
        a2_arr = np.asarray(im_bad, dtype=np.float32)
        a1_arr = np.asarray(im_ok, dtype=np.float32)
        m = np.clip((sweep_x - _G["xx"]) / 28.0 + 0.5, 0.0, 1.0)[:, :, None]
        mix = a2_arr * (1.0 - m) + a1_arr * m
        laser = np.exp(-((_G["xx"] - sweep_x) / 7.5) ** 2)[:, :, None]
        mix += laser * np.array([48.0, 245.0, 175.0], dtype=np.float32)[None, None, :] * 1.15
        im = Image.fromarray(np.clip(mix, 0, 255).astype(np.uint8))

    # Top Interactive 3-Step Optimizer Glass Bar (y=264..456)
    im = draw_glass(im, (40, 264, W - 40, 456), fill=GLASS_BG, outline=(46, 234, 156, 185) if passed else GLASS_BD, radius=16, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 280), "IPC-4101 / IPC-6012F THERMAL RELIABILITY STUDIO", font=F(MONO_B, 19), fill=CYAN)
    st_p = "CLASS 3 PASS!" if passed else ("-45% Z-EXPANSION" if s1_u > 0.5 else "Tg 130C FAIL")
    draw_pill(d, 766, 274, st_p, bg=GREEN if passed else (GOLD if s1_u > 0.5 else RED), fg=(8, 12, 18), font=F(MONO_B, 18), pad_x=13, pad_y=5)

    steps = [
        ("STEP 1", "HIGH-Tg 180C", "IPC-4101/126", s1_u > 0.5),
        ("STEP 2", "CLASS 3 25um", "AR <= 10:1", s2_u > 0.5),
        ("STEP 3", "LOW-CTE RF", "RO4350B 32ppm", s3_u > 0.5),
    ]
    sw = (W - 136 - 24) // 3
    step_centers = []
    for i, (st, nm, sub, on) in enumerate(steps):
        bx = 68 + i * (sw + 12)
        d.rounded_rectangle((bx, 322, bx + sw, 438), radius=12,
                            fill=(14, 38, 30) if on else (14, 19, 28),
                            outline=GREEN if on else (42, 58, 80), width=2 if on else 1)
        draw_center_text(d, bx + sw // 2, 334, st, F(MONO_B, 16), GREEN if on else SLATE)
        draw_center_text(d, bx + sw // 2, 362, nm, F(FONT_B, 22), WHITE if on else SLATE)
        draw_center_text(d, bx + sw // 2, 398, sub, F(MONO_M, 17), CYAN if on else DIM)
        step_centers.append((bx + sw // 2, 384))

    # Honest status pill over micrograph
    if s3_u >= 0.95:
        draw_pill(d, 56, 512, "RO4350B: 32 ppm/C · 18 um MATCHING COPPER!", bg=GREEN, fg=(8, 12, 18), font=F(MONO_B, 18), pad_x=13, pad_y=6)
    elif s2_u >= 0.95:
        draw_pill(d, 56, 512, "CLASS 3 25 um BARREL · IST 500 CYC: dR +1.8% PASS!", bg=GREEN, fg=(8, 12, 18), font=F(MONO_B, 18), pad_x=13, pad_y=6)
    elif s2_u > 0.05:
        draw_pill(d, 56, 512, "UPGRADING TO CLASS 3 25 um BARREL...", bg=CYAN, fg=(8, 12, 18), font=F(MONO_B, 18), pad_x=13, pad_y=6)
    elif s1_u >= 0.95:
        draw_pill(d, 56, 512, "HIGH-Tg 180C: dZ CUT 4.6% -> 2.5% (-45% STRESS!)", bg=GOLD, fg=(8, 12, 18), font=F(MONO_B, 18), pad_x=13, pad_y=6)

    # Bottom Live TMA Comparison Curve + IPC-TM-650 IST Telemetry (y=1295..1670)
    im = draw_glass(im, (40, 1295, W - 40, 1670), fill=GLASS_BG, outline=GLASS_BD, radius=18, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 1314), "LIVE TMA DILATOMETER COMPARISON (25 -> 260 C)", font=F(MONO_B, 19), fill=CYAN)

    px0, py0, px1, py1 = 68, 1348, 676, 1646
    d.rounded_rectangle((px0, py0, px1, py1), radius=10, fill=(6, 10, 16), outline=(38, 54, 76), width=1)

    def tma_xy(tc: float, z_um: float):
        return int(lerp(px0 + 48, px1 - 18, clamp((tc - 25.0) / 245.0))), int(lerp(py1 - 30, py0 + 20, clamp(z_um / 125.0)))

    for tv in [50, 130, 180, 260]:
        gx, _ = tma_xy(tv, 0)
        d.line((gx, py0 + 16, gx, py1 - 28), fill=(20, 30, 46), width=1)
        draw_center_text(d, gx, py1 - 24, f"{tv}C", F(MONO_M, 14), GOLD if tv == 180 else SLATE)
    for zv in [25, 50, 75, 100]:
        _, gy = tma_xy(25, zv)
        d.line((px0 + 46, gy, px1 - 14, gy), fill=(20, 30, 46), width=1)
        d.text((px0 + 5, gy - 8), f"{zv}um", font=F(MONO_M, 13), fill=SLATE)

    # Baseline Tg130 curve (dim red), Copper reference (cyan), Active upgraded curve (emerald/gold)!
    base_pts = [tma_xy(lerp(25, 260, k / 49.0), calc_z_expansion(lerp(25, 260, k / 49.0), 130, 70, 300)[1]) for k in range(50)]
    cu_pts   = [tma_xy(lerp(25, 260, k / 49.0), calc_z_expansion(lerp(25, 260, k / 49.0), 130, 70, 300)[3]) for k in range(50)]
    cur_pts  = [tma_xy(lerp(25, 260, k / 49.0), calc_z_expansion(lerp(25, 260, k / 49.0), tg_c, a1, a2)[1]) for k in range(50)]
    d.line(base_pts, fill=(130, 38, 48), width=2)
    d.line(cu_pts, fill=CYAN, width=2)
    d.line(cur_pts, fill=GREEN if passed else (GOLD if s1_u > 0.5 else RED), width=4)
    ox, oy = cur_pts[-1]
    d.ellipse((ox - 9, oy - 9, ox + 9, oy + 9), fill=WHITE, outline=GREEN if passed else GOLD, width=3)

    d.text((px0 + 230, py0 + 24), "Tg130 BASELINE (111 um)", font=F(MONO_M, 14), fill=RED)
    d.text((px0 + 360, py1 - 64), "COPPER (9.6 um)", font=F(MONO_B, 14), fill=CYAN)

    # Right Live Spec & IST Telemetry
    lam_nm = "RO4350B" if s3_u > 0.5 else ("Isola 370HR" if s1_u > 0.5 else "Std FR-4")
    stats = [
        ("MATERIAL", lam_nm, GREEN if s1_u > 0.5 else RED),
        ("Tg / T288", f"{int(round(tg_c))}C / {t288}m", GREEN if s1_u > 0.5 else RED),
        ("dZ @ 260C", f"{um:.0f} um ({pct:.2f}%)", GREEN if pct < 2.8 else RED),
        ("PLATING", "25um (Cls 3)" if s2_u > 0.5 else "18um (Cls 2)", GREEN if s2_u > 0.5 else AMBER),
        ("IST 500c", f"dR +{ist_dr:.1f}%", GREEN if ist_dr <= 10.0 else RED),
    ]
    for i, (k, v, c) in enumerate(stats):
        ry = 1358 + i * 56
        d.text((696, ry), k, font=F(MONO_M, 15), fill=SLATE)
        d.text((810, ry), v, font=F(MONO_B, 17), fill=c)
        if i < len(stats) - 1:
            d.line((696, ry + 36, W - 64, ry + 36), fill=(26, 36, 52), width=1)

    # Hardware cursor clicking Step 1 -> Step 2 -> Step 3 cleanly below subtext
    if tl < 20.5:
        cx, cy = step_centers[0]
        draw_cursor(d, cx + 82, cy + 36, click_pulse=math.exp(-((tl - 2.6) / 0.32) ** 2))
    elif tl < 40.5:
        um_c = smoothstep(21.6, 22.9, tl)
        draw_cursor(d, lerp(step_centers[0][0], step_centers[1][0], um_c) + 82,
                    lerp(step_centers[0][1], step_centers[1][1], um_c) + 36,
                    click_pulse=math.exp(-((tl - 23.1) / 0.32) ** 2))
    elif tl < 55.0:
        um_c = smoothstep(41.6, 42.9, tl)
        draw_cursor(d, lerp(step_centers[1][0], step_centers[2][0], um_c) + 82,
                    lerp(step_centers[1][1], step_centers[2][1], um_c) + 36,
                    click_pulse=math.exp(-((tl - 43.1) / 0.32) ** 2))
    return im


def _render_act4_caliper(tl: float, t: float) -> Image.Image:
    t_sw = tl - 59.5
    split_x = int(clamp(0.50 + 0.34 * math.sin(t_sw * 0.78 - 0.55), 0.14, 0.86) * W)
    bad_bg = fit_cover_fast(_G["s2_crack"], zoom=1.03)
    ok_bg  = fit_cover_fast(_G["s4_c3"], zoom=1.03)
    im = bad_bg.copy()
    im.paste(ok_bg.crop((split_x, 0, W, H)), (split_x, 0))

    d = ImageDraw.Draw(im)
    d.line((split_x, 270, split_x, 1660), fill=CYAN, width=4)
    d.rounded_rectangle((split_x - 22, 932, split_x + 22, 1016), radius=12, fill=CYAN, outline=WHITE, width=2)
    draw_center_text(d, split_x, 959, "<|>", F(MONO_B, 20), (8, 12, 18))

    im = draw_glass(im, (40, 274, 496, 418), fill=(26, 10, 14, 202), outline=(255, 76, 94, 195), radius=14, width=1)
    im = draw_glass(im, (584, 274, W - 40, 418), fill=(10, 26, 20, 202), outline=(46, 234, 156, 195), radius=14, width=1)
    d = ImageDraw.Draw(im)
    d.text((64, 290), "Tg 130C · 18 um (FAIL)", font=F(MONO_B, 21), fill=RED)
    d.text((64, 326), "Z-stretch: 111 um (4.6%)", font=F(FONT_M, 20), fill=WHITE)
    d.text((64, 360), "Barrel snapped @ Pass #3", font=F(MONO_B, 19), fill=AMBER)

    d.text((608, 290), "Tg 180C · CLASS 3 (PASS)", font=F(MONO_B, 21), fill=GREEN)
    d.text((608, 326), "25 um copper · dZ -45%", font=F(FONT_M, 20), fill=WHITE)
    d.text((608, 360), "IST 500 cyc: dR +1.8%!", font=F(MONO_B, 19), fill=CYAN)

    im = draw_glass(im, (40, 1485, W - 40, 1664), fill=GLASS_BG, outline=(46, 234, 156, 185), radius=16, width=1)
    d = ImageDraw.Draw(im)
    d.text((68, 1506), "IPC-TM-650 2.6.26A IST & 2.6.27B 6x REFLOW VERIFICATION", font=F(MONO_B, 20), fill=CYAN)
    d.text((68, 1546), "High-Tg phenolic resin + 25 um Class 3 barrel eliminates ghost opens", font=F(FONT_M, 23), fill=WHITE)
    d.text((68, 1592), "VERIFIED: ZERO BARREL CRACKS AFTER 6x 260 C REFLOW + 500 IST", font=F(MONO_B, 22), fill=GREEN)
    return im


def render_world_act4(t: float) -> Image.Image:
    tl = t - T_A3_END  # 0 .. 76.2s
    t_sub = 59.1
    if tl < t_sub - TRANS_HALF:
        return _render_act4_studio(tl, t)
    elif tl > t_sub + TRANS_HALF:
        return _render_act4_caliper(tl, t)
    else:
        return blend_optical_pair(_render_act4_studio(tl, t), _render_act4_caliper(tl, t), (tl - (t_sub - TRANS_HALF)) / (2 * TRANS_HALF))


# ==============================================================================
# ACT 5 WORLD: HERO 12L SERVER PCB + GLASS-SHEEN CHECKLIST + GOLDEN SONAR OUTRO
# ==============================================================================
def render_world_act5(t: float) -> Image.Image:
    tl = t - T_A4_END  # 0 .. 28.40s
    if tl >= 24.40:
        uo = clamp((tl - 24.40) / 4.00)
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
        draw_center_text(d, W // 2, 984, "IPC-4101 · IPC-6012F · IPC-TM-650 LAB", F(MONO_M, 22), cs)
        return im

    uh = clamp(tl / 24.40)
    im = fit_cover_fast(_G["s5"], zoom=1.01 + 0.07 * uh, dy=16.0 * uh)

    sheen_u = ((tl * 0.25) % 1.45) - 0.2
    im = draw_glass(im, (40, 290, W - 40, 866), fill=(10, 14, 22, 206), outline=(248, 196, 72, 210), radius=20, width=1, sheen_u=sheen_u)
    d = ImageDraw.Draw(im)
    d.text((70, 314), "IPC-4101 / IPC-6012F LEAD-FREE REFLOW CHECKLIST", font=F(MONO_B, 21), fill=GOLD)
    d.line((70, 352, W - 70, 352), fill=(58, 76, 104), width=1)

    rules = [
        ("01", "HIGH-Tg >= 170 - 180 deg C (IPC-4101/126)", "Ban Tg 130C FR-4 on thick lead-free multilayer boards", 0.5),
        ("02", "DECOMPOSITION Td >= 340 deg C", "Prevents resin outgassing & delamination at 260 C peak", 5.5),
        ("03", "T-288 >= 15 MIN & T-260 >= 60 MIN", "Survives 6x convection reflow & BGA rework (2.6.27B)", 10.5),
        ("04", "IPC CLASS 3 >= 25 um PLATING & AR <= 10:1", "Keeps IST 500-cycle drift <= 10% (zero barrel opens!)", 15.2),
    ]
    for i, (num, head, desc, ton) in enumerate(rules):
        ry = 374 + i * 116
        lit = smoothstep(ton, ton + 0.6, tl)
        d.rounded_rectangle((68, ry, W - 68, ry + 98), radius=12,
                            fill=(14, 34, 28) if lit > 0.5 else (12, 17, 26),
                            outline=GREEN if lit > 0.5 else (40, 54, 76), width=2 if lit > 0.5 else 1)
        d.rounded_rectangle((82, ry + 18, 138, ry + 80), radius=9, fill=GOLD if lit > 0.5 else (32, 44, 64))
        draw_center_text(d, 110, ry + 34, num, F(MONO_B, 23), (8, 12, 18) if lit > 0.5 else SLATE)
        d.text((158, ry + 15), head, font=F(FONT_B, 23), fill=WHITE if lit > 0.5 else SLATE)
        d.text((158, ry + 53), desc, font=F(FONT_M, 19), fill=CYAN if lit > 0.5 else DIM)
    return im


# ==============================================================================
# MASTER FRAME DISPATCHER (DUAL-SCENE OPTICAL TRANSITIONS + PRO VFX + CHROME)
# ==============================================================================
def get_chrome_meta(t: float):
    if t < T_A1_END:
        if t < 11.5:
            c1, c2 = "Passes every room-temp test — boots cleanly on the bench", "Then dies the moment the 12-layer board heats up!"
        elif t < 22.0:
            c1, c2 = "Hot: via snaps OPEN (>10 MOhm) · Cold: magically heals!", "The nastiest ghost failure in multilayer PCB engineering"
        else:
            c1, c2 = "The invisible killer is NOT solder paste —", "It is Z-axis thermal expansion above laminate Tg!"
        return "ACT 01 · GHOST FAILURE", "WORKS COLD. DIES HOT.", "Why thick FR-4 vias crack open inside 260 C reflow", c1, c2, (RED if 13.5 <= t <= 22.0 else GOLD)
    elif t < T_A2_END:
        tl = t - T_A1_END
        if tl < 16.5:
            c1, c2 = "Copper expands smoothly at 17 ppm/C (< 10 um total)", "Below Tg = 130 C, standard FR-4 stays rigid at 70 ppm/C"
        elif tl < 40.5:
            c1, c2 = "Above Tg = 130 C, epoxy softens — Z-CTE explodes to 300 ppm/C!", "17x faster than copper -> 111 um hydraulic jack on every via!"
        else:
            c1, c2 = "101 um vertical thermal mismatch snaps the copper barrel", "Clean horizontal fracture straight around the via's waist"
        return "ACT 02 · TMA PHYSICS", "THE Tg RUBBERY KNEE", "Live 25 -> 260 C dilatometer & 1000x barrel fracture", c1, c2, (RED if tl > 16.5 else CYAN)
    elif t < T_A3_END:
        tl = t - T_A2_END
        if tl < 19.6:
            c1, c2 = "Failure #1: Circumferential barrel crack (mid-board)", "Opens when hot, squeezed back shut when cold on your bench!"
        elif tl < 34.1:
            c1, c2 = "Failure #2: Inner-layer pad separation (ICD)", "Expanding epoxy rips internal power planes off the hole wall"
        else:
            c1, c2 = "Failure #3: Laminate delamination & blistering", "T-288 = 2 min & Td 300 C blow gas pockets between glass plies"
        return "ACT 03 · 3 FATAL MODES", "HOW LOW-Tg KILLS PCBs", "Real 1000x IPC failure-analysis microsections", c1, c2, RED
    elif t < T_A4_END:
        tl = t - T_A3_END
        if tl < 23.0:
            c1, c2 = "Step 1: Upgrade Tg 130 C -> High-Tg 180 C (IPC-4101/126)", "Slashes Z-expansion -45% (4.6% -> 2.5%) & T-288 -> 15 min!"
        elif tl < 43.0:
            c1, c2 = "Step 2: Specify IPC-6012F Class 3 >= 25 um barrel plating", "Keep AR <= 10:1 -> IST 500-cycle drift stays under +2%!"
        elif tl < 59.1:
            c1, c2 = "Step 3: Extreme thick/RF boards -> Low-CTE RO4350B (32 ppm/C)", "Matches copper Z-expansion — zero stress across 260 C reflow"
        else:
            c1, c2 = "1000x microsections side by side:", "Snapped low-Tg barrel (left) vs unbroken Class 3 High-Tg (right)"
        tag = "ACT 04 · 1000x CALIPER" if tl >= 59.1 else "ACT 04 · IPC-4101 FIX"
        tit = "LOW-Tg vs CLASS 3 HIGH-Tg" if tl >= 59.1 else "BULLETPROOF YOUR VIAS"
        sub = "Side-by-side 1000x polarized IPC-TM-650 microsections" if tl >= 59.1 else "3-step High-Tg laminate & Class 3 barrel reliability upgrade"
        return tag, tit, sub, c1, c2, (GREEN if tl >= 23.1 else CYAN)
    else:
        return ("ACT 05 · IPC-4101 RULE", "4 REFLOW SURVIVAL NUMBERS",
                "Specify these on every lead-free multilayer fab drawing",
                "Tg >= 170-180 C · Td >= 340 C · T-288 >= 15 min · Class 3 25 um",
                "Save this checklist before your next multilayer board goes to fab!", GOLD)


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

    # Subtle optical micro-shake + CA strictly at failure climax beats (Act 1 open @ 14.5s, Act 2 snap @ 73.2s)
    shake, ca = 0.0, 0.0
    if 14.40 <= t <= 15.05:
        ev = math.exp(-((t - 14.55) / 0.16) ** 2)
        shake, ca = 5.0 * ev, 2.5 * ev
    elif 73.0 <= t <= 73.6:
        ev = math.exp(-((t - 73.2) / 0.16) ** 2)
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
    # C-minor (Acts 1-3 tension) -> C-major (Acts 4-5 resolve)
    f_3rd = np.where(t_arr < T_A3_END, 155.56, 164.81)
    pad = (0.55 * np.sin(2 * np.pi * 65.41 * t_arr) +
           0.30 * np.sin(2 * np.pi * 98.00 * t_arr + 0.4) +
           0.18 * np.sin(2 * np.pi * f_3rd * t_arr) * (0.55 + 0.45 * np.sin(2 * np.pi * 0.22 * t_arr)))
    beat = np.exp(-((t_arr % 0.5) / 0.035)) * np.sin(2 * np.pi * 392.0 * t_arr) * 0.07
    fade_io = np.clip(t_arr / 1.5, 0.0, 1.0) * np.clip((TOTAL_DUR - t_arr) / 2.2, 0.0, 1.0)
    mg = (0.048 - 0.026 * duck) * fade_io
    mix_L += (pad * 0.95 + beat) * mg
    mix_R += (pad * 1.05 - beat * 0.85) * mg

    rng = np.random.default_rng(1919)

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
            sig = np.exp(-ts / 0.009) * (0.7 * np.sin(2 * np.pi * 1650 * ts) + 0.4 * np.sin(2 * np.pi * 3200 * ts)) * 0.20
        elif kind == "snap":
            dur = int(0.34 * sr)
            ts = np.arange(dur) / sr
            sig = (np.exp(-ts / 0.014) * rng.normal(0, 1.0, dur) * 0.52 +
                   np.exp(-ts / 0.11) * np.sin(2 * np.pi * 62 * ts) * 0.82) * 0.30
        elif kind == "laser":
            dur = int(2.20 * sr)
            ts = np.arange(dur) / sr
            env = np.maximum(0.0, np.sin(np.pi * ts / 2.20))
            sig = env * (0.5 * np.sin(2 * np.pi * (420 + 240 * ts) * ts) + 0.3 * np.sin(2 * np.pi * 1046.5 * ts)) * 0.14
        elif kind == "sonar":
            dur = int(1.90 * sr)
            ts = np.arange(dur) / sr
            sig = np.exp(-ts / 0.62) * (0.65 * np.sin(2 * np.pi * 523.25 * ts) + 0.35 * np.sin(2 * np.pi * 1046.5 * ts)) * 0.18
        else:
            return
        i1 = min(n_tot, i0 + len(sig))
        if i1 > i0:
            mix_L[i0:i1] += sig[: i1 - i0]
            mix_R[i0:i1] += sig[: i1 - i0]

    for ct in ACT_CUTS:
        add_sfx(ct - TRANS_HALF, "whoosh")
    add_sfx(T_A1_END + 40.5 - TRANS_HALF, "whoosh")
    add_sfx(T_A3_END + 59.1 - TRANS_HALF, "whoosh")

    add_sfx(14.50, "snap")
    add_sfx(T_A1_END + 2.00, "click")
    add_sfx(T_A1_END + 41.20, "snap")
    add_sfx(T_A2_END + 1.60, "click")
    add_sfx(T_A2_END + 21.10, "click")
    add_sfx(T_A2_END + 35.60, "click")
    add_sfx(T_A3_END + 2.60, "click")
    add_sfx(T_A3_END + 23.10, "laser")
    add_sfx(T_A3_END + 43.10, "click")
    add_sfx(T_A4_END + 24.45, "sonar")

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
    tw, th = int(W * 1.20), int(H * 1.20)  # 1296x2304 crisp 1.20x zoom headroom!
    sw, sh = im.size
    sc = max(tw / sw, th / sh)
    nw, nh = int(round(sw * sc)), int(round(sh * sc))
    rs = im.resize((nw, nh), Image.Resampling.LANCZOS)
    x0, y0 = (nw - tw) // 2, (nh - th) // 2
    return rs.crop((x0, y0, x0 + tw, y0 + th))


def _init_worker():
    _G["s1"]       = _load_presized("zcte_s1_reflow_oven_pcb.png")
    _G["s2_ok"]    = _load_presized("zcte_s2_via_microsection_intact.png")
    _G["s2_crack"] = _load_presized("zcte_s2_via_barrel_cracked.png")
    _G["s3_icd"]   = _load_presized("zcte_s3_trap2_icd_pad_lift.png")
    _G["s3_delam"] = _load_presized("zcte_s3_trap3_delamination.png")
    _G["s4_c3"]    = _load_presized("zcte_s4_via_class3_intact.png")
    _G["s5"]       = _load_presized("zcte_s5_hero_multilayer.png")

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    _G["yy"], _G["xx"] = yy, xx
    top_s = np.clip((330.0 - yy) / 330.0, 0.0, 1.0) * 0.72
    bot_s = np.clip((yy - 1660.0) / 260.0, 0.0, 1.0) * 0.68
    _G["scrim_mul"] = (1.0 - np.maximum(top_s, bot_s))[:, :, None]

    rng = np.random.default_rng(1920)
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
    out_dir = Path("/tmp/zcte_preview")
    out_dir.mkdir(parents=True, exist_ok=True)
    times = [
        4.0, 15.0, 26.5,          # Act 1: Cold PASS -> Hot OPEN -> Cooled Ghost Self-Heal!
        32.0, 56.0, 80.0,         # Act1->2 Focus-Rack -> Act 2A TMA @ >Tg -> Act 2B Snapped 1000x Barrel!
        95.0, 114.0, 131.0,       # Act 3: Barrel Crack -> ICD Foil Separation -> Laminate Delamination!
        149.0, 164.8, 174.0,      # Act 4A: Step 1 (High-Tg 180C) -> LIVE LASER WIPE! -> Class 3 25 um Barrel!
        191.0, 207.5,             # Act 4A Step 3 (RO4350B) -> Act 4B 1000x Optical Split-Caliper!
        233.0, 242.5,             # Act 5: Hero 12L PCB + Glass-Sheen Rule Card -> Golden Sonar Outro!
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
        sheet.save(out_dir / f"sheet_zcte_part{si + 1}.jpg", quality=92)
    print(f"Preview complete: 16 frames in {dt:.2f}s ({16.0/dt:.2f} fps single-core) -> /tmp/zcte_preview/sheet_zcte_part1.jpg & part2.jpg")


def run_full_render():
    t0 = time.time()
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    master_wav = BUILD_DIR / "audio_master_r128.wav"
    print("[1/3] Mixing broadcast audio (voice-00 + score + optical whooshes + SFX + EBU R128)...")
    build_audio_master(master_wav)

    print(f"[2/3] Rendering {TOTAL_FRAMES} frames (1080x1920 @ {FPS}fps, CRF 18) -> {OUT_MP4.name}...")
    cmd = [
        FFMPEG_BIN, "-hide_banner", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-i", "-",
        "-i", str(master_wav),
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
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
