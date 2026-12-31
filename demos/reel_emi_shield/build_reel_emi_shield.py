#!/usr/bin/env python3
"""
SMTInsider Reel #22 — EMI Shielding Cans, Aperture Slot Antennas & Via Fence Stitching
======================================================================================
Cinema-Interactive v5.7 ULTRA-SMOOTH Vertical 9:16 Master (1080x1920 @ 30 fps, 278.00 s)
Standards & Physics: CISPR 32 / FCC Part 15 Class B (3 m) · Ott (2009) Ch. 6 · Schelkunoff
Verified directly against: src/engine/calculators/ext_emi_slot_shield.js

Architecture (ZERO hard cuts, ZERO overlapping text, 100% live physics-driven interactivity):
  - Act 1  (  0.00 -  30.00 s): Hook — Real EMI Shield Can macro + [SOLID CAN] vs [CUT 30 mm SLOT!] toggle
                                + live radiation blast & CISPR 32 Spectrum Analyzer spiking +18 dB FAIL!
  - Act 2A ( 30.00 -  67.00 s): Physics — Live PBR Brushed Nickel-Silver Slot-Antenna & Surface Eddy-Current
                                Simulator driven by TWO live sliders: [SLOT LENGTH L] & [FREQ f]!
  - Act 2B ( 67.00 -  92.20 s): Real EMC Chamber Near-Field H-Probe scan + glowing H-field heatmap + 2.4x loupe!
  - Act 3  ( 92.20 - 157.50 s): 3-Tab Real Lab Trap Inspector: [1] 30 mm Slot | [2] 15 mm Via Leak (500x slice)
                                | [3] Floating Clip Monopole — every real macro plate alive with live EM VFX!
  - Act 4A (157.50 - 219.50 s): Interactive 3-Step EMC Fix Simulator: [1] 10x 3 mm Holes | [2] 1.5 mm Honeycomb
                                Waveguide-Below-Cutoff (+16 dB) | [3] Live 2D Cavity & lam/20 Via Fence Sim!
  - Act 4B (219.50 - 244.00 s): Pixel-Locked Macro Split-Caliper (30 mm Slot vs 10x Vents + 360 deg + lam/20 Vias)
                                + live 2.0x circular optical magnifying loupe + CISPR 32 PASS Spectrum!
  - Act 5  (244.00 - 278.00 s): Hero RF Module with live SMA pulses + 4-Line Golden EMC Rules + SMTInsider CTA.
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

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import emi_vfx_sim as vfx

# ------------------------------------------------------------------------------
# CONFIGURATION & TIMELINE (TOTAL_DUR = 281.50 s / 8,445 frames @ 30 fps)
# ------------------------------------------------------------------------------
W, H = 1080, 1920
FPS = 30
T_OUTRO_START = 276.00
TOTAL_DUR = 281.50
TOTAL_FRAMES = int(round(TOTAL_DUR * FPS))
FFMPEG = "/tmp/c2v-bin/ffmpeg"

BASE_DIR  = os.path.dirname(os.path.abspath(__file__))
SCENE_DIR = os.path.join(BASE_DIR, "scenes")
AUDIO_DIR = os.path.join(BASE_DIR, "audio")
BUILD_DIR = os.path.join(BASE_DIR, "build")
OUT_MP4   = os.path.join(BASE_DIR, "SMTInsider_EMI_Shield_Can_Slots_9x16.mp4")

FONT_B = "/tmp/ttf/Inter-Bold.ttf"
FONT_M = "/tmp/ttf/Inter-Medium.ttf"
MONO_B = "/tmp/ttf/JetBrainsMono-Bold.ttf"
MONO_M = "/tmp/ttf/JetBrainsMono-Medium.ttf"

# Palette
BG     = (7, 11, 18)
WHITE  = (244, 248, 255)
SLATE  = (170, 186, 208)
DIM    = (112, 128, 152)
GOLD   = (248, 196, 72)
AMBER  = (246, 158, 42)
CYAN   = (58, 214, 252)
GREEN  = (46, 234, 156)
RED    = (255, 76, 94)
VIOLET = (182, 108, 255)

# Act Boundaries (all transitions use 1.00 s smooth optical focus-rack + chrome dip-fade!)
T_A1_END = 30.00
T_A2A_END = 67.00
T_A2_END = 92.20
T_A3_END = 157.50
T_A4A_END = 219.50
T_A4_END = 244.00
TRANS_DUR = 1.00

# Voiceover cues (exact measured durations: 28.21, 60.15, 63.38, 84.14, 31.31 s)
VO_CUES = [
    ("vo_01_hook.wav",    0.40),
    ("vo_02_physics.wav", 30.80),
    ("vo_03_trap.wav",    93.00),
    ("vo_04_fix.wav",    158.30),
    ("vo_05_rule.wav",   244.80),
]

# ------------------------------------------------------------------------------
# FONT CACHE & MATH HELPERS
# ------------------------------------------------------------------------------
_FONTS = {}
def F(path: str, size: int):
    k = (path, size)
    if k not in _FONTS:
        _FONTS[k] = ImageFont.truetype(path, size)
    return _FONTS[k]


def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else (hi if x > hi else x)


def lerp(a, b, u):
    return a + (b - a) * clamp(u, 0.0, 1.0)


def smoothstep(e0, e1, x):
    if e1 <= e0:
        return 1.0 if x >= e0 else 0.0
    u = clamp((x - e0) / (e1 - e0))
    return u * u * (3.0 - 2.0 * u)


def ease_out_cubic(u):
    u = clamp(u)
    return 1.0 - (1.0 - u) ** 3


# ------------------------------------------------------------------------------
# SCENE PLATE LOADER (Full-bleed 1080x1920 cover crop + subtle breathing zoom)
# ------------------------------------------------------------------------------
_PLATES = {}
def load_plate(name: str) -> Image.Image:
    if name in _PLATES:
        return _PLATES[name]
    im = Image.open(os.path.join(SCENE_DIR, name)).convert("RGB")
    iw, ih = im.size
    scale = max(W / iw, H / ih)
    nw, nh = int(round(iw * scale)), int(round(ih * scale))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    x0, y0 = (nw - W) // 2, (nh - H) // 2
    im = im.crop((x0, y0, x0 + W, y0 + H))
    _PLATES[name] = im
    return im


def plate_with_zoom(name: str, z: float = 1.0, dx: float = 0.0, dy: float = 0.0) -> Image.Image:
    base = load_plate(name)
    if abs(z - 1.0) < 1e-4 and abs(dx) < 0.5 and abs(dy) < 0.5:
        return base.copy()
    cw, ch = W / z, H / z
    cx = clamp(W * 0.5 + dx, cw * 0.5, W - cw * 0.5)
    cy = clamp(H * 0.5 + dy, ch * 0.5, H - ch * 0.5)
    return base.crop((int(cx - cw * 0.5), int(cy - ch * 0.5), int(cx + cw * 0.5), int(cy + ch * 0.5))).resize((W, H), Image.Resampling.BICUBIC)


def optical_focus_rack(im_a: Image.Image, im_b: Image.Image, u: float) -> Image.Image:
    """Silky optical focus-rack transition between two visual stages (ZERO hard cuts!)."""
    u = smoothstep(0.0, 1.0, u)
    blur_amt = math.sin(math.pi * u) * 7.5
    if blur_amt > 0.6:
        wa, ha = W // 2, H // 2
        ba = im_a.resize((wa, ha), Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(radius=blur_amt * 0.5)).resize((W, H), Image.Resampling.BILINEAR)
        bb = im_b.resize((wa, ha), Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(radius=blur_amt * 0.5)).resize((W, H), Image.Resampling.BILINEAR)
        return Image.blend(ba, bb, u)
    return Image.blend(im_a, im_b, u)


# ------------------------------------------------------------------------------
# FAST FROSTED GLASS, BLOOM & CHROME UI HELPERS (2x/4x downsampled — ultra fast!)
# ------------------------------------------------------------------------------
def draw_glass(im: Image.Image, box, radius=20, tint=(9, 15, 25), alpha=0.80,
               border=(96, 128, 168), border_w=2) -> Image.Image:
    x0, y0, x1, y1 = [int(v) for v in box]
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(W, x1), min(H, y1)
    if x1 <= x0 + 4 or y1 <= y0 + 4:
        return im
    rw, rh = x1 - x0, y1 - y0
    crop = im.crop((x0, y0, x1, y1))
    blurred = crop.resize((max(2, rw // 2), max(2, rh // 2)), Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(radius=4.5)).resize((rw, rh), Image.Resampling.BILINEAR)
    t_arr = np.asarray(blurred, dtype=np.float32) * (1.0 - alpha) + np.array(tint, dtype=np.float32) * alpha
    glass_patch = Image.fromarray(np.clip(t_arr, 0, 255).astype(np.uint8))
    mask = Image.new("L", (rw, rh), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, rw - 1, rh - 1), radius=radius, fill=255)
    out = im.copy()
    out.paste(glass_patch, (x0, y0), mask)
    if border_w > 0:
        ImageDraw.Draw(out).rounded_rectangle((x0, y0, x1 - 1, y1 - 1), radius=radius, outline=border, width=border_w)
    return out


def draw_pill(draw, x, y, txt, bg, fg=(8, 12, 18), font=None, px=13, py=5, r=10):
    font = font or F(MONO_B, 18)
    bb = draw.textbbox((0, 0), txt, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    draw.rounded_rectangle((x, y, x + tw + 2 * px, y + th + 2 * py), radius=r, fill=bg)
    draw.text((x + px, y + py - bb[1]), txt, font=font, fill=fg)
    return x + tw + 2 * px


def draw_center(draw, cx, y, txt, font, fill=WHITE):
    bb = draw.textbbox((0, 0), txt, font=font)
    draw.text((cx - (bb[2] - bb[0]) // 2, y), txt, font=font, fill=fill)


def draw_cursor(draw, cx, cy, pressing=0.0, ripple=0.0):
    """Crisp interactive white cursor pointer with cyan press ring."""
    if ripple > 0.01:
        r = int(14 + 44 * ripple)
        c = (int(58 * (1 - ripple)), int(214 * (1 - ripple)), int(252 * (1 - ripple)))
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=c, width=3)
    sc = 1.0 - 0.14 * pressing
    pts = [
        (cx, cy),
        (cx, cy + 36 * sc),
        (cx + 9 * sc, cy + 27 * sc),
        (cx + 16 * sc, cy + 41 * sc),
        (cx + 22 * sc, cy + 38 * sc),
        (cx + 15 * sc, cy + 24 * sc),
        (cx + 27 * sc, cy + 24 * sc),
    ]
    draw.polygon([(p[0] + 2, p[1] + 3) for p in pts], fill=(0, 0, 0))
    draw.polygon(pts, fill=WHITE, outline=(12, 18, 28))


def draw_slider_widget(draw, x0, y0, x1, y1, label, val_str, u, col=CYAN, active=False):
    draw.rounded_rectangle((x0, y0, x1, y1), radius=14, fill=(11, 18, 30), outline=col if active else (62, 86, 118), width=2)
    draw.text((x0 + 18, y0 + 10), label, font=F(MONO_B, 17), fill=SLATE)
    bb = draw.textbbox((0, 0), val_str, font=F(MONO_B, 19))
    draw.text((x1 - 18 - (bb[2] - bb[0]), y0 + 9), val_str, font=F(MONO_B, 19), fill=col)
    tx0, tx1, ty = x0 + 20, x1 - 20, y1 - 20
    draw.rounded_rectangle((tx0, ty - 5, tx1, ty + 5), radius=5, fill=(32, 46, 66))
    kx = int(lerp(tx0, tx1, clamp(u)))
    draw.rounded_rectangle((tx0, ty - 5, kx, ty + 5), radius=5, fill=col)
    r = 12 if active else 10
    draw.ellipse((kx - r, ty - r, kx + r, ty + r), fill=WHITE, outline=col, width=3)
    return kx, ty


# ------------------------------------------------------------------------------
# LIVE CISPR 32 / FCC PART 15 CLASS B SPECTRUM ANALYZER WIDGET (30 MHz -> 6 GHz)
# ------------------------------------------------------------------------------
def draw_cispr_spectrum(im: Image.Image, box, peak_24_dbuv: float, peak_50_dbuv: float,
                        t: float, status_lbl: str, status_col) -> Image.Image:
    """
    Real-time scrolling EMC Spectrum Analyzer (30 MHz - 6 GHz) with exact CISPR 32 /
    FCC Part 15 Class B 3 m limit line (54 dBuV/m > 1 GHz) and live animated noise floor
    + harmonic emission spikes at 2.4 GHz & 5.0 GHz!
    """
    im = draw_glass(im, box, radius=18, tint=(8, 14, 24), alpha=0.86, border=status_col, border_w=2)
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = box
    draw_pill(d, x0 + 16, y0 + 12, "CISPR 32 / FCC 15B SPECTRUM (3 m)", bg=(18, 30, 48), fg=CYAN, font=F(MONO_B, 16), px=10, py=4)
    bb = d.textbbox((0, 0), status_lbl, font=F(MONO_B, 16))
    draw_pill(d, x1 - 18 - (bb[2] - bb[0]) - 20, y0 + 12, status_lbl, bg=status_col, fg=(8, 12, 18) if status_col != RED else WHITE, font=F(MONO_B, 16), px=10, py=4)

    gx0, gy0, gx1, gy1 = x0 + 56, y0 + 50, x1 - 20, y1 - 30
    gw, gh = gx1 - gx0, gy1 - gy0

    # Grid lines (20 -> 80 dBuV/m)
    for db in (20, 40, 54, 70):
        gy = int(gy1 - ((db - 18.0) / 64.0) * gh)
        col = (180, 42, 54) if db == 54 else (28, 42, 62)
        d.line((gx0, gy, gx1, gy), fill=col, width=2 if db == 54 else 1)
        d.text((x0 + 12, gy - 8), f"{db}", font=F(MONO_M, 13), fill=RED if db == 54 else DIM)

    # Red dashed CISPR 32 Class B limit label at 54 dBuV/m
    y_lim = int(gy1 - ((54.0 - 18.0) / 64.0) * gh)
    d.text((gx0 + 6, y_lim - 18), "CLASS B LIMIT: 54 dBuV/m", font=F(MONO_B, 13), fill=RED)

    # Build animated RF spectrum trace (120 frequency bins from 0.1 to 6.0 GHz!)
    n_bins = 120
    pts = []
    for i in range(n_bins):
        u = i / (n_bins - 1)
        f_ghz = 0.1 + 5.9 * u
        # Realistic live EMC analyzer noise floor (~25-29 dBuV/m) with smooth jitter
        noise = 26.0 + 2.2 * math.sin(i * 1.7 + t * 14.0) + 1.5 * math.cos(i * 3.1 - t * 9.0)
        # 2.4 GHz carrier + 5.0 GHz 2nd harmonic / Wi-Fi 5 peak!
        p24 = max(0.0, peak_24_dbuv - noise) * math.exp(-((f_ghz - 2.4) / 0.14) ** 2)
        p50 = max(0.0, peak_50_dbuv - noise) * math.exp(-((f_ghz - 5.0) / 0.14) ** 2)
        p12 = max(0.0, (peak_24_dbuv - 16.0) - noise) * math.exp(-((f_ghz - 1.2) / 0.16) ** 2)
        val = clamp(noise + p24 + p50 + p12, 18.0, 81.0)
        px = gx0 + u * gw
        py = gy1 - ((val - 18.0) / 64.0) * gh
        pts.append((px, py, val))

    # Fill under red violations + draw crisp trace!
    for i in range(n_bins - 1):
        px0, py0, v0 = pts[i]
        px1, py1, v1 = pts[i + 1]
        col = RED if max(v0, v1) > 54.0 else (AMBER if max(v0, v1) > 47.0 else GREEN)
        d.line((px0, py0, px1, py1), fill=col, width=3)

    # Mark 2.4 GHz and 5.0 GHz peak callout markers!
    for f_m, val_m, lbl in [(2.4, peak_24_dbuv, "2.4G"), (5.0, peak_50_dbuv, "5.0G")]:
        um = (f_m - 0.1) / 5.9
        mx = int(gx0 + um * gw)
        my = int(gy1 - ((clamp(val_m, 18.0, 81.0) - 18.0) / 64.0) * gh)
        mc = RED if val_m > 54.0 else GREEN
        d.ellipse((mx - 5, my - 5, mx + 5, my + 5), fill=mc, outline=WHITE, width=2)
        d.text((mx - 22, max(gy0, my - 21)), f"{val_m:.0f}", font=F(MONO_B, 14), fill=mc)

    # Frequency axis ticks
    for f_tk, lbl in [(0.5, "0.5G"), (1.5, "1.5G"), (2.4, "2.4 GHz"), (3.8, "3.8G"), (5.0, "5.0 GHz"), (6.0, "6G")]:
        ux = (f_tk - 0.1) / 5.9
        d.text((int(gx0 + ux * gw) - 18, gy1 + 5), lbl, font=F(MONO_M, 13), fill=SLATE if "GHz" in lbl else DIM)
    return im


# ------------------------------------------------------------------------------
# UNIFIED HEADER, PROGRESS BAR & CAPTION CHROME (with dip-fade across boundaries!)
# ------------------------------------------------------------------------------
def get_header_meta(t: float):
    if t < T_A1_END:
        return ("ACT 1 · EMC FAIL", "ONE 30 mm SLOT KILLS YOUR SHIELD", RED)
    elif t < T_A2A_END:
        return ("ACT 2 · PHYSICS", "SLOTS ARE HALF-WAVE ANTENNAS", GOLD)
    elif t < T_A2_END:
        return ("ACT 2 · CHAMBER", "NEAR-FIELD H-PROBE HOTSPOT", RED)
    elif t < T_A3_END:
        return ("ACT 3 · 3 TRAPS", "WHY SHIELD CANS FAIL EMC LAB", AMBER)
    elif t < T_A4A_END:
        return ("ACT 4 · 3 FIXES", "WAVEGUIDE VENTS + lam/20 VIAS", CYAN)
    elif t < T_A4_END:
        return ("ACT 4 · PROOF", "REAL HARDWARE SPLIT-CALIPER", GREEN)
    else:
        return ("ACT 5 · RULES", "4 GOLDEN EMI SHIELDING RULES", GOLD)


CAPTIONS = [
    # Act 1 (0 - 30 s)
    (  0.4,  4.5, "You put a solid metal EMI can over your RF module,"),
    (  4.5, 10.6, "and STILL failed FCC and CISPR 32 by 18 dB?!"),
    ( 10.6, 16.5, "One solid 0.25 mm can gives over 450 dB of shielding."),
    ( 16.5, 22.8, "Cut ONE 30 mm thermal slot -> shielding drops to 6.6 dB!"),
    ( 22.8, 29.5, "Here is the exact physics, the 3 EMC traps, and the fix."),

    # Act 2 (30 - 92 s)
    ( 30.8, 38.0, "Solid metal blocks RF by inducing canceling eddy currents."),
    ( 38.0, 46.5, "Any slot forces eddy currents to detour around its ends!"),
    ( 46.5, 55.5, "The slot builds + / - voltage and radiates like a dipole."),
    ( 55.5, 66.5, "At L = 30 mm and 5.0 GHz (lam/2): SE COLLAPSES TO 0.0 dB!"),
    ( 67.5, 76.5, "Near-field H-probe pinpoints the exact slot peak: +18 dB!"),
    ( 76.5, 84.5, "Remember Ott's Law: LONGEST linear slot length dominates."),
    ( 84.5, 91.5, "Even a paper-thin hairline gap radiates like a full window."),

    # Act 3 (92 - 157 s)
    ( 93.0, 103.5, "TRAP #1: Long vent slots cut perpendicular to current flow."),
    (103.5, 113.0, "At 2.4 GHz -> 6.6 dB left. At 5.0 GHz -> ZERO shielding!"),
    (114.0, 125.0, "TRAP #2: Sparse 15 mm ground vias let RF leak UNDER walls."),
    (125.0, 135.0, "In FR-4 (er=4.2), lam/20 at 5.0 GHz is ONLY 1.46 mm!"),
    (136.0, 146.5, "TRAP #3: Floating clip-mounted lids over high-speed traces."),
    (146.5, 156.8, "Stray capacitance turns the whole metal lid into a monopole!"),

    # Act 4 (157 - 244 s)
    (158.3, 168.5, "FIX #1: Replace one 30 mm slot with 10x 3.0 mm circular vents!"),
    (168.5, 178.0, "Cutoff jumps 10x to 58.6 GHz -> SE leaps to 19.0 dB!"),
    (179.0, 189.5, "FIX #2: Make holes 1.5 mm deep (honeycomb waveguide)!"),
    (189.5, 199.0, "Waveguide-below-cutoff adds +16 dB -> 32.3 dB TOTAL SE!"),
    (200.0, 209.5, "FIX #3: Continuous 360 deg frame + lam/20 staggered via ring!"),
    (209.5, 219.0, "1.5 mm via pitch locks 5.0 GHz waves inside (-32 dB drop!)."),
    (220.0, 231.5, "Watch the Split-Caliper transform the exact same RF board!"),
    (231.5, 243.5, "10x circular vents + 360 deg solder + lam/20 vias -> PASS!"),

    # Act 5 (244 - 277 s)
    (244.8, 253.0, "RULE 1: Never cut a slot longer than lambda over 20."),
    (253.0, 261.0, "RULE 2: Split vents into small deep honeycomb circular holes."),
    (261.0, 268.5, "RULE 3: Solder 360 deg continuous + stitch vias every lam/20."),
    (268.5, 276.5, "RULE 4: Never route high-speed traces under floating walls!"),
]


def get_caption(t: float):
    for t0, t1, txt in CAPTIONS:
        if t0 <= t < t1:
            a = smoothstep(t0, t0 + 0.25, t) * (1.0 - smoothstep(t1 - 0.25, t1, t))
            return txt, a
    return "", 0.0


def text_dip_alpha(t: float) -> float:
    """Fades header text out/in smoothly across Act boundaries so text NEVER double-exposes!"""
    a = 1.0
    for tb in (T_A1_END, T_A2A_END, T_A2_END, T_A3_END, T_A4A_END, T_A4_END):
        dist = abs(t - tb)
        if dist < 0.45:
            a = min(a, smoothstep(0.08, 0.45, dist))
    return a


def apply_chrome(im: Image.Image, t: float) -> Image.Image:
    # Smoothly dissolve global chrome away right before the full-screen Golden Anamorphic Sonar Outro!
    if t >= T_OUTRO_START + 0.80:
        return im
    chrome_alpha = 1.0 - smoothstep(T_OUTRO_START - 0.20, T_OUTRO_START + 0.80, t)
    orig = im if chrome_alpha < 0.999 else None

    # Top frosted header banner (y=36..190)
    im = draw_glass(im, (36, 36, W - 36, 188), radius=22, tint=(8, 13, 22), alpha=0.82, border=(72, 102, 142), border_w=2)
    d = ImageDraw.Draw(im)
    ta = text_dip_alpha(t)
    badge, title, bcol = get_header_meta(t)
    # Brand tag top-left
    draw_pill(d, 56, 54, "SMTINSIDER · REEL #22", bg=(18, 30, 48), fg=CYAN, font=F(MONO_B, 17), px=12, py=5)
    # Act badge top-right
    bb = d.textbbox((0, 0), badge, font=F(MONO_B, 17))
    badge_x = W - 56 - (bb[2] - bb[0]) - 24
    fg_b = WHITE if bcol == RED else (8, 12, 18)
    bc_f = tuple(int(lerp(24, c, ta)) for c in bcol)
    draw_pill(d, badge_x, 54, badge, bg=bc_f, fg=fg_b, font=F(MONO_B, 17), px=12, py=5)
    # Main act title
    t_col = tuple(int(lerp(18, c, ta)) for c in WHITE)
    d.text((56, 104), title, font=F(FONT_B, 36), fill=t_col)
    # Smooth progress bar along bottom edge of header
    d.rounded_rectangle((56, 162, W - 56, 170), radius=4, fill=(24, 38, 56))
    pw_bar = int((W - 112) * clamp(t / T_OUTRO_START))
    if pw_bar > 6:
        d.rounded_rectangle((56, 162, 56 + pw_bar, 170), radius=4, fill=CYAN)

    # Bottom Broadcast Caption Bar (y=1730..1860 — crisp single-card safe zone!)
    cap_txt, ca = get_caption(t)
    im = draw_glass(im, (36, 1732, W - 36, 1864), radius=20, tint=(8, 13, 22), alpha=0.86, border=(68, 96, 134), border_w=2)
    if cap_txt and ca > 0.05:
        dc = ImageDraw.Draw(im)
        ccol = tuple(int(lerp(18, c, ca)) for c in WHITE)
        # Wrap cleanly onto 1 or 2 centered lines
        font_c = F(FONT_B, 28)
        words = cap_txt.split()
        lines, cur = [], ""
        for w in words:
            test = (cur + " " + w).strip()
            bb = dc.textbbox((0, 0), test, font=font_c)
            if bb[2] - bb[0] <= W - 136:
                cur = test
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        y_base = 1778 if len(lines) == 1 else 1756
        for i, ln in enumerate(lines[:2]):
            draw_center(dc, W // 2, y_base + i * 40, ln, font_c, fill=ccol)
    if orig is not None:
        return Image.blend(orig, im, chrome_alpha)
    return im


# ------------------------------------------------------------------------------
# INDIVIDUAL ACT CONTENT RENDERERS (ALL 100% LIVE & INTERACTIVE!)
# ------------------------------------------------------------------------------
def render_act1_content(t: float) -> Image.Image:
    """ACT 1 (0 - 30 s): Solid 0.25 mm Shield Can vs [CUT 30 mm SLOT!] Interactive Toggle + Live Spectrum."""
    tl = clamp(t, 0.0, T_A1_END)
    z = 1.0 + 0.035 * smoothstep(0.0, T_A1_END, tl)
    im = plate_with_zoom("emi_s1_shield_can_macro.png", z=z)

    # Interactive click at t = 15.2 s (EXACT sync to "cut ONE 30 mm thermal slot!" in vo_01_hook.wav!)
    slot_open = (tl >= 15.2)
    im = vfx.apply_act1_slot_radiation_vfx(im, tl, slot_open=slot_open)

    # Interactive Toggle Bar (y=214..326)
    im = draw_glass(im, (40, 214, W - 40, 326), radius=18, tint=(9, 15, 25), alpha=0.84, border=RED if slot_open else GREEN, border_w=2)
    d = ImageDraw.Draw(im)
    d.text((62, 226), "INTERACTIVE SHIELD LID TEST (0.25 mm CuNi18Zn20):", font=F(MONO_B, 17), fill=SLATE)
    # Two big clickable toggle buttons
    b1 = (60, 258, 524, 312)
    b2 = (556, 258, W - 60, 312)
    d.rounded_rectangle(b1, radius=12, fill=GREEN if not slot_open else (18, 28, 42), outline=GREEN if not slot_open else (54, 72, 98), width=2)
    draw_center(d, (b1[0] + b1[2]) // 2, 273, "SOLID LID (SE > 450 dB)", F(MONO_B, 19), (8, 12, 18) if not slot_open else SLATE)
    d.rounded_rectangle(b2, radius=12, fill=RED if slot_open else (18, 28, 42), outline=RED if slot_open else (54, 72, 98), width=2)
    draw_center(d, (b2[0] + b2[2]) // 2, 273, "CUT 30 mm SLOT! (6.6 dB)", F(MONO_B, 19), WHITE if slot_open else SLATE)

    # Live CISPR 32 Spectrum Analyzer Strip (y=1395..1696)
    trans = smoothstep(15.2, 16.4, tl)
    p24 = lerp(31.0, 69.0, trans)
    p50 = lerp(29.0, 72.0, trans)
    im = draw_cispr_spectrum(im, (40, 1396, W - 40, 1698), p24, p50, tl,
                             "FAIL: +18 dB OVER!" if slot_open else "PASS: -23 dB MARGIN", RED if slot_open else GREEN)

    # Animated Cursor gliding from left button -> clicking [CUT 30 mm SLOT!] at t=15.2 s!
    if 12.2 <= tl <= 18.8:
        cu = smoothstep(12.2, 14.8, tl)
        cx = int(lerp(310, 780, cu))
        cy = int(lerp(360, 286, cu))
        press = 1.0 - abs(tl - 15.2) / 0.25 if abs(tl - 15.2) < 0.25 else 0.0
        rip = clamp((tl - 15.2) / 0.85) if 15.2 <= tl <= 16.05 else 0.0
        draw_cursor(ImageDraw.Draw(im), cx, cy, pressing=press, ripple=rip)
    return im


def render_act2a_content(t: float) -> Image.Image:
    """ACT 2A (30 - 67 s): LIVE PBR SLOT-ANTENNA & EDDY-CURRENT SIM driven by 2 LIVE SLIDERS!"""
    tl = clamp(t - T_A1_END, 0.0, T_A2A_END - T_A1_END)  # 0..37 s
    im = Image.new("RGB", (W, H), BG)

    # Slider 1 sweeps SLOT LENGTH L: 3.0 mm -> 30.0 mm across tl = 5..18 s!
    u_L = smoothstep(5.0, 18.0, tl)
    slot_L = lerp(3.0, 30.0, u_L)
    # Slider 2 sweeps FREQ: 1.0 GHz -> 5.0 GHz across tl = 20..33 s (hits exact 5.0 GHz half-wave resonance -> 0.0 dB!!)!
    u_F = smoothstep(20.0, 33.0, tl)
    freq_g = lerp(1.0, 5.0, u_F)

    se_db, fc_ghz, _ = vfx.eval_aperture_se_db(freq_g, slot_L, 0.25, 1, False)

    # TOP INTERACTIVE DUAL-SLIDER DASHBOARD (y=210..438)
    im = draw_glass(im, (40, 210, W - 40, 438), radius=20, tint=(9, 15, 25), alpha=0.88, border=GOLD, border_w=2)
    d = ImageDraw.Draw(im)
    d.text((62, 224), "LIVE SLOT-ANTENNA PHYSICS ENGINE (Ott 2009 · ext_emi_slot_shield.js)", font=F(MONO_B, 17), fill=GOLD)
    act_L = (4.5 <= tl <= 18.8)
    act_F = (19.5 <= tl <= 34.0)
    k1x, k1y = draw_slider_widget(d, 60, 258, W - 60, 336, "1. APERTURE LENGTH L (mm)", f"L = {slot_L:4.1f} mm  (fc = {fc_ghz:4.1f} GHz)", u_L, col=RED if slot_L > 18 else CYAN, active=act_L)
    k2x, k2y = draw_slider_widget(d, 60, 348, W - 60, 424, "2. NOISE FREQUENCY f (GHz)", f"f = {freq_g:4.2f} GHz  ->  SE = {se_db:4.1f} dB", u_F, col=RED if se_db < 10 else GOLD, active=act_F)

    # LIVE PBR BRUSHED METAL SLOT-ANTENNA & EDDY-CURRENT VIEWPORT (y=456..1268!)
    sim_panel = vfx.render_pbr_slot_antenna_sim(slot_L, freq_g, tl, box=(40, 456, W - 40, 1268))
    im.paste(sim_panel, (40, 456))
    ImageDraw.Draw(im).rounded_rectangle((40, 456, W - 40, 1268), radius=18, outline=RED if se_db < 12 else CYAN, width=3)

    # LIVE READOUT STRIP + SPECTRUM ANALYZER (y=1288..1700)
    im = draw_glass(im, (40, 1288, W - 40, 1384), radius=16, tint=(10, 16, 28), alpha=0.86, border=(72, 102, 142), border_w=2)
    d2 = ImageDraw.Draw(im)
    for idx, (lbl, val, col) in enumerate([
        ("SLOT LENGTH", f"{slot_L:4.1f} mm", RED if slot_L > 18 else CYAN),
        ("RESONANCE fc", f"{fc_ghz:4.1f} GHz", GOLD),
        ("SHIELDING SE", f"{se_db:4.1f} dB", RED if se_db < 15 else GREEN),
    ]):
        bx = 62 + idx * 324
        d2.text((bx, 1300), lbl, font=F(MONO_B, 16), fill=SLATE)
        d2.text((bx, 1326), val, font=F(MONO_B, 34), fill=col)

    # Live Spectrum Analyzer tracking SE directly!
    p24 = clamp(74.0 - se_db * 1.15, 29.0, 74.0)
    p50 = clamp(76.0 - se_db * 1.10, 29.0, 76.0)
    im = draw_cispr_spectrum(im, (40, 1398, W - 40, 1698), p24, p50, tl,
                             "0.0 dB RESONANCE!" if se_db <= 1.0 else ("FAIL > 54 dBuV/m" if p50 > 54 else "SAFE SHIELDING"),
                             RED if p50 > 54 else GREEN)

    # Live animated cursor visibly dragging Slider 1, then gliding down to drag Slider 2!
    if 3.8 <= tl <= 35.0:
        dc = ImageDraw.Draw(im)
        if tl < 18.8:
            cu = smoothstep(3.8, 5.0, tl)
            draw_cursor(dc, int(lerp(180, k1x, cu)), int(lerp(420, k1y, cu)), pressing=1.0 if tl >= 5.0 else 0.0)
        elif tl < 20.0:
            cu = smoothstep(18.8, 20.0, tl)
            draw_cursor(dc, int(lerp(k1x, k2x, cu)), int(lerp(k1y, k2y, cu)), pressing=0.0)
        else:
            draw_cursor(dc, k2x, k2y, pressing=1.0 if tl <= 33.0 else 0.0)
    return im


def render_act2b_content(t: float) -> Image.Image:
    """ACT 2B (67 - 92.2 s): Real EMC Chamber Near-Field H-Probe Scan + Glowing Heatmap + 2.4x Loupe!"""
    tl = clamp(t - T_A2A_END, 0.0, T_A2_END - T_A2A_END)
    z = 1.0 + 0.04 * smoothstep(0.0, 25.0, tl)
    im = plate_with_zoom("emi_s2_emc_chamber_probe.png", z=z)
    im = vfx.apply_act2_hprobe_heatmap_vfx(im, tl)

    # Top physics takeaway banner (y=214..326)
    im = draw_glass(im, (40, 214, W - 40, 328), radius=18, tint=(9, 15, 25), alpha=0.84, border=RED, border_w=2)
    d = ImageDraw.Draw(im)
    d.text((62, 228), "OTT'S APERTURE LAW (NEAR-FIELD H-PROBE VERIFICATION):", font=F(MONO_B, 17), fill=GOLD)
    d.text((62, 258), "LONGEST linear dimension L dominates leakage — NOT total hole area!", font=F(FONT_B, 22), fill=WHITE)
    d.text((62, 294), "Even a hairline 0.1 mm x 30 mm seam radiates at f_res = c / (2L) = 5.0 GHz!", font=F(MONO_M, 16), fill=RED)

    # Live Spectrum Analyzer at bottom (y=1396..1698)
    im = draw_cispr_spectrum(im, (40, 1396, W - 40, 1698), 69.0, 72.5, tl, "H-PROBE PEAK: +18 dB!", RED)
    return im


def render_act3_content(t: float) -> Image.Image:
    """ACT 3 (92.2 - 157.5 s): Interactive 3-Tab Real Lab Trap Inspector with 1.0 s optical focus-rack!"""
    tl = clamp(t - T_A2_END, 0.0, T_A3_END - T_A2_END)  # 0..65.3 s
    t_s1 = 21.5   # Trap 1 -> Trap 2 (synced to VO!)
    t_s2 = 43.5   # Trap 2 -> Trap 3

    def _plate_trap(idx: int, loc_t: float) -> Image.Image:
        z = 1.0 + 0.03 * smoothstep(0.0, 21.0, loc_t)
        if idx == 0:
            return vfx.apply_act3_trap1_slot_vfx(plate_with_zoom("emi_s1_shield_can_macro.png", z=z), loc_t)
        elif idx == 1:
            return vfx.apply_act3_trap2_via_leak_vfx(plate_with_zoom("emi_s3_via_fence_cross_sec.png", z=z), loc_t)
        else:
            return vfx.apply_act3_trap3_clip_vfx(plate_with_zoom("emi_s3_ungrounded_clip_macro.png", z=z), loc_t)

    # Smooth 1.0 s optical focus-rack between real lab plates (ZERO hard cuts!)
    if tl < t_s1 - 0.5:
        im, active_tab = _plate_trap(0, tl), 0
    elif tl < t_s1 + 0.5:
        u = (tl - (t_s1 - 0.5)) / 1.0
        im = optical_focus_rack(_plate_trap(0, tl), _plate_trap(1, max(0.0, tl - t_s1)), u)
        active_tab = 0 if u < 0.5 else 1
    elif tl < t_s2 - 0.5:
        im, active_tab = _plate_trap(1, tl - t_s1), 1
    elif tl < t_s2 + 0.5:
        u = (tl - (t_s2 - 0.5)) / 1.0
        im = optical_focus_rack(_plate_trap(1, tl - t_s1), _plate_trap(2, max(0.0, tl - t_s2)), u)
        active_tab = 1 if u < 0.5 else 2
    else:
        im, active_tab = _plate_trap(2, tl - t_s2), 2

    # Interactive 3-Tab Trap Selector Bar (y=214..326)
    im = draw_glass(im, (40, 214, W - 40, 326), radius=18, tint=(9, 15, 25), alpha=0.86, border=AMBER, border_w=2)
    d = ImageDraw.Draw(im)
    d.text((62, 226), "EMC FAILURE LAB INSPECTOR (CLICK TRAP TO INSPECT LIVE EM FIELD):", font=F(MONO_B, 17), fill=GOLD)
    tabs = ["[1] 30 mm SLOT", "[2] 15 mm VIA LEAK", "[3] FLOATING CLIP"]
    tab_cx = []
    for idx, txt in enumerate(tabs):
        bx0 = 60 + idx * 324
        bx1 = bx0 + 312
        sel = (idx == active_tab)
        d.rounded_rectangle((bx0, 258, bx1, 312), radius=12, fill=RED if sel else (18, 28, 42), outline=RED if sel else (54, 72, 98), width=2)
        draw_center(d, (bx0 + bx1) // 2, 274, txt, F(MONO_B, 18), WHITE if sel else SLATE)
        tab_cx.append((bx0 + bx1) // 2)

    # Bottom Diagnostic Telemetry Card (y=1398..1698)
    cards = [
        ("TRAP #1 · HALF-WAVE SLOT ANTENNA",
         "30 mm thermal vent slot cuts perpendicular to eddy currents.",
         [("2.4 GHz SE", "6.6 dB (FAIL)", RED), ("5.0 GHz SE", "0.0 dB (COLLAPSE)", RED), ("ROOT CAUSE", "L = lam/2 @ 5 GHz", AMBER)]),
        ("TRAP #2 · SUBSTRATE VIA-FENCE LEAKAGE",
         "Sparse 15 mm perimeter vias act as wide open waveguides in FR-4!",
         [("FR-4 er=4.2", "lam = 29.3 mm", CYAN), ("MAX PITCH", "lam/20 = 1.46 mm", GOLD), ("ACTUAL GAP", "15.0 mm (10x TOO WIDE)", RED)]),
        ("TRAP #3 · FLOATING CLIP-MOUNTED SHIELD",
         "Clip gaps over high-speed traces turn the lid into a monopole radiator!",
         [("COUPLING", "STRAY CAPACITANCE", AMBER), ("ANTENNA", "FLOATING METAL LID", RED), ("EMI JUMP", "+12 to +20 dB WORSE!", RED)]),
    ][active_tab]

    im = draw_glass(im, (40, 1398, W - 40, 1698), radius=20, tint=(10, 14, 24), alpha=0.88, border=RED, border_w=2)
    d2 = ImageDraw.Draw(im)
    draw_pill(d2, 64, 1420, cards[0], bg=RED, fg=WHITE, font=F(MONO_B, 18), px=13, py=5)
    d2.text((64, 1468), cards[1], font=F(FONT_B, 27), fill=WHITE)
    for k, (ml, mv, mc) in enumerate(cards[2]):
        my = 1522 + k * 52
        d2.rounded_rectangle((64, my, W - 64, my + 42), radius=10, fill=(16, 24, 38), outline=(44, 62, 86), width=1)
        d2.text((84, my + 10), ml, font=F(MONO_B, 18), fill=SLATE)
        bb = d2.textbbox((0, 0), mv, font=F(MONO_B, 19))
        d2.text((W - 84 - (bb[2] - bb[0]), my + 9), mv, font=F(MONO_B, 19), fill=mc)

    # Cursor visibly clicking Tab 2 at tl=21.2s and Tab 3 at tl=43.2s!
    dc = ImageDraw.Draw(im)
    for target_t, t_idx in [(t_s1 - 0.3, 1), (t_s2 - 0.3, 2)]:
        if target_t - 1.8 <= tl <= target_t + 1.4:
            cu = smoothstep(target_t - 1.8, target_t, tl)
            cx = int(lerp(tab_cx[t_idx - 1], tab_cx[t_idx], cu))
            cy = int(lerp(355, 286, cu))
            pr = 1.0 - abs(tl - target_t) / 0.22 if abs(tl - target_t) < 0.22 else 0.0
            rip = clamp((tl - target_t) / 0.75) if target_t <= tl <= target_t + 0.75 else 0.0
            draw_cursor(dc, cx, cy, pressing=pr, ripple=rip)
    return im


def render_act4a_content(t: float) -> Image.Image:
    """ACT 4A (157.5 - 219.5 s): Interactive 3-Step EMC Fix Simulator + Live Collapsing Spectrum!"""
    tl = clamp(t - T_A3_END, 0.0, T_A4A_END - T_A3_END)  # 0..62.0 s
    t_s1 = 20.5  # Step 1 -> Step 2 (Honeycomb)
    t_s2 = 41.5  # Step 2 -> Step 3 (Via Fence Cavity)
    im = Image.new("RGB", (W, H), BG)

    def _sim_step(idx: int, loc_t: float) -> Image.Image:
        if idx == 0:
            su = smoothstep(3.5, 11.5, loc_t)
            return vfx.render_aperture_split_sim(su, loc_t, box=(40, 468, W - 40, 1268))
        elif idx == 1:
            return vfx.render_waveguide_honeycomb_sim(loc_t, box=(40, 468, W - 40, 1268))
        else:
            # Step 3 interactively cycles via pitch: 15 mm (0..5s) -> 5 mm (5..10s) -> 1.5 mm lam/20 (10..20.5s)!
            m = 0 if loc_t < 5.0 else (1 if loc_t < 10.2 else 2)
            return vfx.render_cavity_via_fence_sim(m, loc_t, box=(40, 468, W - 40, 1268))

    if tl < t_s1 - 0.45:
        panel, step_idx = _sim_step(0, tl), 0
    elif tl < t_s1 + 0.45:
        u = smoothstep(t_s1 - 0.45, t_s1 + 0.45, tl)
        panel = Image.blend(_sim_step(0, tl), _sim_step(1, max(0.0, tl - t_s1)), u)
        step_idx = 0 if u < 0.5 else 1
    elif tl < t_s2 - 0.45:
        panel, step_idx = _sim_step(1, tl - t_s1), 1
    elif tl < t_s2 + 0.45:
        u = smoothstep(t_s2 - 0.45, t_s2 + 0.45, tl)
        panel = Image.blend(_sim_step(1, tl - t_s1), _sim_step(2, max(0.0, tl - t_s2)), u)
        step_idx = 1 if u < 0.5 else 2
    else:
        panel, step_idx = _sim_step(2, tl - t_s2), 2

    # Interactive 3-Step Fix Control Header (y=210..448)
    im = draw_glass(im, (40, 210, W - 40, 448), radius=20, tint=(9, 15, 25), alpha=0.88, border=GREEN if step_idx >= 1 else CYAN, border_w=2)
    d = ImageDraw.Draw(im)
    d.text((62, 224), "3-STEP EMC SHIELDING UPGRADE SIMULATOR (LIVE PHYSICS):", font=F(MONO_B, 17), fill=CYAN)
    steps = ["[1] 10x 3mm HOLES", "[2] 1.5mm HONEYCOMB", "[3] lam/20 VIA FENCE"]
    st_cx = []
    for idx, txt in enumerate(steps):
        bx0 = 60 + idx * 324
        bx1 = bx0 + 312
        sel = (idx == step_idx)
        d.rounded_rectangle((bx0, 256, bx1, 310), radius=12, fill=GREEN if sel else (18, 28, 42), outline=GREEN if sel else (54, 72, 98), width=2)
        draw_center(d, (bx0 + bx1) // 2, 272, txt, F(MONO_B, 18), (8, 12, 18) if sel else SLATE)
        st_cx.append((bx0 + bx1) // 2)

    # Sub-control / Live Physics Progress Row inside header (y=328..432)
    if step_idx == 0:
        su = smoothstep(3.5, 11.5, tl)
        kx, ky = draw_slider_widget(d, 60, 330, W - 60, 428, "MORPH: 1x 30 mm SLOT -> 10x 3.0 mm VENTS",
                                    f"SE @ 2.4 GHz: {lerp(6.6, 19.0, su):4.1f} dB (+12.4 dB!)", su, col=GREEN if su > 0.6 else GOLD, active=(3.2 <= tl <= 12.2))
    elif step_idx == 1:
        draw_pill(d, 64, 338, "WAVEGUIDE-BELOW-CUTOFF FORMULA:  +32 x (t / d) dB", bg=(16, 36, 30), fg=GREEN, font=F(MONO_B, 19), px=14, py=7)
        d.text((64, 390), "Wall t: 0.25 -> 1.50 mm  |  Depth Bonus: +2.7 -> +16.0 dB  |  TOTAL SE = 32.3 dB!", font=F(MONO_B, 15), fill=GOLD)
        kx, ky = 540, 283
    else:
        loc3 = max(0.0, tl - t_s2)
        m_i = 0 if loc3 < 5.0 else (1 if loc3 < 10.2 else 2)
        p_btns = [("15.0 mm (FAIL)", RED), ("5.0 mm (WARN)", AMBER), ("1.5 mm <= lam/20", GREEN)]
        d.text((64, 330), "SELECT GROUND-STITCHING VIA FENCE PITCH (FR-4 er=4.2 @ 5.0 GHz):", font=F(MONO_B, 16), fill=SLATE)
        for bi, (bt, bc) in enumerate(p_btns):
            px0 = 60 + bi * 324
            sel = (bi == m_i)
            d.rounded_rectangle((px0, 360, px0 + 312, 426), radius=12, fill=bc if sel else (18, 28, 42), outline=bc if sel else (54, 72, 98), width=2)
            draw_center(d, px0 + 156, 382, bt, F(MONO_B, 18), WHITE if (sel and bc == RED) else ((8, 12, 18) if sel else SLATE))
        kx, ky = 60 + m_i * 324 + 156, 392

    # Paste live simulator viewport (y=468..1268)
    im.paste(panel, (40, 468))
    ImageDraw.Draw(im).rounded_rectangle((40, 468, W - 40, 1268), radius=18, outline=GREEN if step_idx >= 1 else CYAN, width=3)

    # Live Spectrum Analyzer visibly dropping -32 dB across Steps 1 -> 2 -> 3!!
    if step_idx == 0:
        su = smoothstep(3.5, 11.5, tl)
        p24, p50 = lerp(69.0, 56.5, su), lerp(72.5, 59.0, su)
        slbl, scol = ("STEP 1: +12.4 dB DROP", AMBER) if su > 0.6 else ("BASELINE: 30 mm SLOT", RED)
    elif step_idx == 1:
        u2 = smoothstep(t_s1, t_s1 + 5.0, tl)
        p24, p50 = lerp(56.5, 43.2, u2), lerp(59.0, 47.0, u2)
        slbl, scol = "STEP 2: 32.3 dB SE! (PASS)", GREEN
    else:
        loc3 = max(0.0, tl - t_s2)
        u3 = smoothstep(5.0, 11.5, loc3)
        p24, p50 = lerp(58.0, 38.0, u3), lerp(70.0, 40.0, u3)
        slbl, scol = ("SEALED: -14 dB MARGIN!", GREEN) if u3 > 0.75 else ("STITCHING VIA FENCE...", AMBER)

    im = draw_cispr_spectrum(im, (40, 1290, W - 40, 1698), p24, p50, tl, slbl, scol)

    # Cursor visibly animating slider in Step 1 + clicking Steps 2 & 3 + via pitch buttons!
    dc = ImageDraw.Draw(im)
    if 2.8 <= tl <= 12.6:
        draw_cursor(dc, kx, ky, pressing=1.0 if tl >= 3.5 else 0.0)
    elif abs(tl - (t_s1 - 0.25)) < 1.3:
        cu = smoothstep(t_s1 - 1.55, t_s1 - 0.25, tl)
        draw_cursor(dc, int(lerp(st_cx[0], st_cx[1], cu)), int(lerp(340, 283, cu)),
                    pressing=1.0 if abs(tl - (t_s1 - 0.25)) < 0.2 else 0.0,
                    ripple=clamp((tl - (t_s1 - 0.25)) / 0.7) if tl >= t_s1 - 0.25 else 0.0)
    elif abs(tl - (t_s2 - 0.25)) < 1.3:
        cu = smoothstep(t_s2 - 1.55, t_s2 - 0.25, tl)
        draw_cursor(dc, int(lerp(st_cx[1], st_cx[2], cu)), int(lerp(340, 283, cu)),
                    pressing=1.0 if abs(tl - (t_s2 - 0.25)) < 0.2 else 0.0,
                    ripple=clamp((tl - (t_s2 - 0.25)) / 0.7) if tl >= t_s2 - 0.25 else 0.0)
    elif step_idx == 2 and (4.2 <= (tl - t_s2) <= 11.4):
        loc3 = tl - t_s2
        if loc3 < 9.5:
            cu = smoothstep(4.2, 5.0, loc3)
            draw_cursor(dc, int(lerp(216, 540, cu)), 392, pressing=1.0 if abs(loc3 - 5.0) < 0.22 else 0.0)
        else:
            cu = smoothstep(9.5, 10.2, loc3)
            draw_cursor(dc, int(lerp(540, 864, cu)), 392, pressing=1.0 if abs(loc3 - 10.2) < 0.22 else 0.0,
                        ripple=clamp((loc3 - 10.2) / 0.7) if loc3 >= 10.2 else 0.0)
    return im


def render_act4b_content(t: float) -> Image.Image:
    """
    ACT 4B (219.5 - 244.0 s): PIXEL-LOCKED HARDWARE SPLIT-CALIPER + LIVE 2.0x OPTICAL LOUPE!!
    Sweeps seamlessly across emi_s1_shield_can_macro.png (30 mm radiating slot + sparse tabs)
    <-> emi_s4_fixed_shield_can.png (10x circular vents + 360 deg solder + dense golden lam/20 via ring)!
    """
    tl = clamp(t - T_A4A_END, 0.0, T_A4_END - T_A4A_END)  # 0..24.5 s
    bad_im  = load_plate("emi_s1_shield_can_macro.png").copy()
    good_im = load_plate("emi_s4_fixed_shield_can.png").copy()

    # Smooth sweeping split-caliper: starts at right (84%), sweeps left revealing FIXED board (14%), rests at 18%!
    u_sweep = smoothstep(2.0, 11.5, tl) - 0.14 * smoothstep(13.0, 16.5, tl) + 0.10 * smoothstep(17.5, 21.0, tl)
    split_x = int(lerp(W - 140, 140, clamp(u_sweep)))

    # Composite pixel-locked BEFORE (left of split_x) vs AFTER FIXED (right of split_x)!
    out = bad_im.copy()
    out.paste(good_im.crop((split_x, 0, W, H)), (split_x, 0))

    # Crisp glowing cyan optical split-caliper rail + draggable handle!
    d = ImageDraw.Draw(out)
    d.line((split_x, 210, split_x, 1380), fill=CYAN, width=5)
    handle_y = 955
    d.rounded_rectangle((split_x - 54, handle_y - 24, split_x + 54, handle_y + 24), radius=14, fill=CYAN, outline=WHITE, width=3)
    draw_center(d, split_x, handle_y - 11, "< SLIDE >", F(MONO_B, 17), (8, 12, 18))

    # Side labels
    if split_x > 260:
        draw_pill(d, 56, 350, "BEFORE: 30 mm SLOT · FAIL!", bg=RED, fg=WHITE, font=F(MONO_B, 18), px=12, py=5)
    if split_x < W - 300:
        draw_pill(d, W - 492, 350, "AFTER: 10x VENTS + 360 deg + VIAS!", bg=GREEN, fg=(8, 12, 18), font=F(MONO_B, 18), px=12, py=5)

    # Top comparison header (y=214..326)
    out = draw_glass(out, (40, 214, W - 40, 326), radius=18, tint=(9, 15, 25), alpha=0.84, border=GREEN, border_w=2)
    d2 = ImageDraw.Draw(out)
    d2.text((62, 226), "PIXEL-LOCKED HARDWARE REDESIGN COMPARISON (EXACT SAME RF BOARD!):", font=F(MONO_B, 17), fill=CYAN)
    d2.text((62, 256), "30 mm Slot + Sparse Tabs -> 10x Vents + 360 deg Solder + lam/20 Via Ring", font=F(FONT_B, 22), fill=WHITE)
    d2.text((62, 292), "Result: +25.7 dB Aperture Gain + Sealed Perimeter -> -32 dB Radiated Drop!", font=F(MONO_B, 16), fill=GREEN)

    # Live 2.0x circular optical magnifying loupe locked onto the dense golden ENIG via fence + 360 deg solder fillet!
    if tl > 11.0:
        out = vfx.draw_optical_loupe(out, 660, 622, dst_cx=248, dst_cy=592, radius=146, mag=2.0,
                                     ring_col=GREEN, label="2.0x lam/20 VIAS + 360 deg")

    # Live CISPR 32 Spectrum Analyzer dynamically transitioning from FAIL -> PASS as the caliper sweeps!
    p24 = lerp(69.0, 37.5, clamp(u_sweep))
    p50 = lerp(72.5, 39.5, clamp(u_sweep))
    out = draw_cispr_spectrum(out, (40, 1396, W - 40, 1698), p24, p50, tl,
                              "CISPR 32 CLASS B: PASS (-14 dB)!" if u_sweep > 0.65 else "SLIDING CALIPER...",
                              GREEN if u_sweep > 0.65 else AMBER)

    # Animated cursor visibly gripping the cyan caliper handle during sweep!
    if 1.4 <= tl <= 17.5:
        draw_cursor(ImageDraw.Draw(out), split_x + 12, handle_y + 10, pressing=1.0 if 2.0 <= tl <= 16.5 else 0.0)
    return out


_OUTRO_GRID = None


def _render_act5_checklist(tl: float) -> Image.Image:
    """ACT 5 Checklist (244 - 276 s): Hero RF Module + Live SMA Pulses + 4 Golden EMC Rules."""
    z = 1.01 + 0.06 * smoothstep(0.0, 32.0, tl)
    im = plate_with_zoom("emi_s5_hero_rf_module.png", z=z)
    im = vfx.apply_act5_hero_shield_vfx(im, tl)

    # Floating 4-Line Golden EMC Design Checklist (y=222..816) with staggered emerald highlights synced to VO!
    im = draw_glass(im, (42, 222, W - 42, 816), radius=22, tint=(8, 13, 22), alpha=0.86, border=GOLD, border_w=2)
    d = ImageDraw.Draw(im)
    draw_pill(d, 68, 246, "4 GOLDEN EMI SHIELDING RULES · CISPR 32 / FCC 15B", bg=GOLD, fg=(8, 12, 18), font=F(MONO_B, 18), px=14, py=6)

    rules = [
        (0.5,  "1. NO SLOT > lam / 20",       "Keep every linear slot/seam <= 3.0 mm @ 2.4 GHz (<= 1.5 mm @ 5 GHz)."),
        (8.0,  "2. SMALL DEEP CIRCULAR VENTS", "Split vents into 2-3 mm circular holes; add honeycomb depth (+32 t/d dB)."),
        (15.8, "3. 360 deg SOLDER + lam/20 VIAS", "Continuous solder frame + staggered ground via ring (<= 1.5 mm @ 5 GHz)."),
        (23.5, "4. ZERO TRACES UNDER WALLS",   "Never route high-speed traces under clip gaps (use inner GND layers)."),
    ]
    for i, (t_on, head, sub) in enumerate(rules):
        ry = 304 + i * 122
        lit = smoothstep(t_on, t_on + 0.6, tl)
        b_col = tuple(int(lerp(42, c, lit)) for c in GREEN) if lit > 0.1 else (42, 60, 84)
        d.rounded_rectangle((68, ry, W - 68, ry + 104), radius=14, fill=(14, 22, 36), outline=b_col, width=2)
        d.ellipse((86, ry + 26, 120, ry + 60), fill=GREEN if lit > 0.5 else (28, 42, 62))
        draw_center(d, 103, ry + 32, str(i + 1), F(MONO_B, 20), (8, 12, 18) if lit > 0.5 else SLATE)
        d.text((138, ry + 16), head, font=F(MONO_B, 22), fill=GOLD if lit > 0.5 else SLATE)
        d.text((138, ry + 54), sub, font=F(FONT_M, 18), fill=WHITE if lit > 0.5 else DIM)

    # Concise bottom verified-pass pill (leaving maximum clear studio view of the Hero RF Module!)
    im = draw_glass(im, (68, 1598, W - 68, 1698), radius=18, tint=(8, 16, 24), alpha=0.84, border=GREEN, border_w=2)
    d2 = ImageDraw.Draw(im)
    draw_center(d2, W // 2, 1614, "CISPR 32 / FCC PART 15 CLASS B · PASS (-14 dB MARGIN)", F(MONO_B, 20), GREEN)
    draw_center(d2, W // 2, 1650, "Run live calculations in Module ext_emi_slot_shield.js (Ott 2009)", F(MONO_M, 17), SLATE)
    return im


def _render_signature_sonar_outro(t: float) -> Image.Image:
    """
    SIGNATURE SMTINSIDER GOLDEN ANAMORPHIC SONAR OUTRO (276.00 - 281.50 s)!
    Identical brand identity across Reels #1-#22:
      - Dual expanding golden sonar waves + horizontal anamorphic lens flare + warm center glow
      - Large centered SMTINSIDER (86 px gold), HARDWARE ENGINEERING PHYSICS (28 px white),
        and CISPR 32 · FCC PART 15B · EMI SHIELD LAB (22 px slate), with silky fade-to-black tail.
    """
    global _OUTRO_GRID
    if _OUTRO_GRID is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt((xx - W * 0.5) ** 2 + (yy - H * 0.46) ** 2)
        flare_base = np.exp(-((yy - H * 0.46) / 6.0) ** 2) * np.exp(-((xx - W * 0.5) / 390.0) ** 2)
        glow_base = np.exp(-(r / 270.0) ** 2) * 0.45
        _OUTRO_GRID = (r, flare_base, glow_base)
    r, flare_base, glow_base = _OUTRO_GRID

    uo = clamp((t - T_OUTRO_START) / (TOTAL_DUR - T_OUTRO_START))
    fade_in  = smoothstep(0.0, 0.16, uo)
    fade_out = 1.0 - smoothstep(0.76, 1.0, uo)
    fade = fade_in * fade_out

    ring1 = np.exp(-((r - (70.0 + 520.0 * uo)) / 9.0) ** 2) * (1.0 - uo)
    ring2 = np.exp(-((r - (25.0 + 345.0 * uo)) / 6.5) ** 2) * (1.0 - uo * 0.80)
    flare = flare_base * (1.0 - 0.5 * uo)

    arr = np.empty((H, W, 3), dtype=np.float32)
    arr[:, :, 0] = BG[0] + 248.0 * (ring1 + 0.70 * ring2 + 0.85 * flare) + 84.0 * glow_base
    arr[:, :, 1] = BG[1] + 196.0 * (ring1 + 0.70 * ring2 + 0.70 * flare) + 64.0 * glow_base
    arr[:, :, 2] = BG[2] +  72.0 * (ring1 + 0.70 * ring2 + 0.35 * flare) + 32.0 * glow_base
    arr *= fade_out

    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    cw = tuple(int(v * fade) for v in WHITE)
    cg = tuple(int(v * fade) for v in GOLD)
    cs = tuple(int(v * fade) for v in SLATE)
    draw_center(d, W // 2, 810, "SMTINSIDER", F(FONT_B, 86), cg)
    draw_center(d, W // 2, 926, "HARDWARE ENGINEERING PHYSICS", F(MONO_B, 28), cw)
    draw_center(d, W // 2, 984, "CISPR 32 · FCC PART 15B · EMI SHIELD LAB", F(MONO_M, 22), cs)
    return im


def render_act5_content(t: float) -> Image.Image:
    """ACT 5 (244 - 281.5 s): Hero RF Module Checklist -> Silky 1.20 s Optical Dissolve into Golden Sonar Outro!"""
    tl = clamp(t - T_A4_END, 0.0, TOTAL_DUR - T_A4_END)
    if t <= T_OUTRO_START:
        return _render_act5_checklist(tl)
    elif t >= T_OUTRO_START + 1.20:
        return _render_signature_sonar_outro(t)
    else:
        u = (t - T_OUTRO_START) / 1.20
        return optical_focus_rack(_render_act5_checklist(tl), _render_signature_sonar_outro(t), u)


# ------------------------------------------------------------------------------
# MASTER FRAME COMPOSER (Silky 1.0 s optical focus-rack across ALL Act boundaries!)
# ------------------------------------------------------------------------------
def render_frame(frame_idx: int) -> Image.Image:
    t = frame_idx / FPS
    half = TRANS_DUR * 0.5

    def _stage(ti: float) -> Image.Image:
        if ti < T_A1_END:
            return render_act1_content(ti)
        elif ti < T_A2A_END:
            return render_act2a_content(ti)
        elif ti < T_A2_END:
            return render_act2b_content(ti)
        elif ti < T_A3_END:
            return render_act3_content(ti)
        elif ti < T_A4A_END:
            return render_act4a_content(ti)
        elif ti < T_A4_END:
            return render_act4b_content(ti)
        else:
            return render_act5_content(ti)

    # Check if we are inside a 1.0 s cross-act optical focus-rack transition window!
    im = None
    for tb in (T_A1_END, T_A2A_END, T_A2_END, T_A3_END, T_A4A_END, T_A4_END):
        if abs(t - tb) < half:
            u = (t - (tb - half)) / TRANS_DUR
            im_a = _stage(tb - 0.01)
            im_b = _stage(tb + 0.01)
            im = optical_focus_rack(im_a, im_b, u)
            break
    if im is None:
        im = _stage(t)

    # Apply subtle fade-in at 0.0..0.5 s & steady chrome header/caption!
    im = apply_chrome(im, t)
    if t < 0.45:
        fade_in = smoothstep(0.0, 0.45, t)
        im = Image.fromarray((np.asarray(im, dtype=np.float32) * fade_in).astype(np.uint8))
    return im


# ------------------------------------------------------------------------------
# PROCEDURAL BROADCAST AUDIO MIXER (VO + Subtle Dark RF Ambient Bed + Click SFX)
# ------------------------------------------------------------------------------
def build_audio_mix(out_wav: str):
    sr = 48000
    n_tot = int(round(TOTAL_DUR * sr))
    mix = np.zeros((n_tot, 2), dtype=np.float32)
    vo_env = np.zeros(n_tot, dtype=np.float32)

    # 1. Load & place all 5 verified voice-00 narration WAV stems
    for fname, t0 in VO_CUES:
        p = os.path.join(AUDIO_DIR, fname)
        with wave.open(p, "rb") as wf:
            in_sr = wf.getframerate()
            ch = wf.getnchannels()
            sw = wf.getsampwidth()
            raw = wf.readframes(wf.getnframes())
        arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        if ch > 1:
            arr = arr.reshape(-1, ch).mean(axis=1)
        if in_sr != sr:
            new_n = int(round(len(arr) * sr / in_sr))
            arr = np.interp(np.linspace(0, len(arr) - 1, new_n), np.arange(len(arr)), arr).astype(np.float32)
        # Peak normalize stem softly to -1.5 dBFS before mastering
        pk = float(np.max(np.abs(arr))) + 1e-6
        arr = arr * (0.78 / pk)
        i0 = int(round(t0 * sr))
        i1 = min(n_tot, i0 + len(arr))
        ln = i1 - i0
        if ln > 0:
            mix[i0:i1, 0] += arr[:ln]
            mix[i0:i1, 1] += arr[:ln]
            vo_env[i0:i1] = np.maximum(vo_env[i0:i1], np.abs(arr[:ln]))

    # 2. Subtle dark RF-lab harmonic ambient pad (sidechain-ducked cleanly under VO!)
    t_ax = np.arange(n_tot, dtype=np.float32) / sr
    pad = (0.45 * np.sin(2 * math.pi * 65.41 * t_ax)
           + 0.30 * np.sin(2 * math.pi * 98.00 * t_ax + 0.6)
           + 0.18 * np.sin(2 * math.pi * 130.81 * t_ax + 1.2)
           + 0.08 * np.sin(2 * math.pi * 196.00 * t_ax + 0.3 * np.sin(0.35 * t_ax)))
    # Smooth sidechain ducking envelope
    step = 480
    env_ds = np.max(vo_env[: (n_tot // step) * step].reshape(-1, step), axis=1)
    ker = np.ones(25, dtype=np.float32) / 25.0
    env_sm = np.convolve(env_ds, ker, mode="same")
    env_full = np.interp(np.arange(n_tot), np.arange(len(env_sm)) * step, env_sm)
    duck = np.clip(1.0 - 1.65 * env_full, 0.28, 1.0)
    # Gentle fade-in & fade-out on bed
    bed_fade = np.minimum(np.clip(t_ax / 1.5, 0.0, 1.0), np.clip((TOTAL_DUR - t_ax) / 2.0, 0.0, 1.0))
    bed = (pad * 0.062 * duck * bed_fade).astype(np.float32)
    mix[:, 0] += bed * 0.96
    mix[:, 1] += bed * 1.04

    # 3. Cinema SFX: optical whooshes on all transitions + UI clicks + snap impact + signature Golden Sonar chord!
    rng = np.random.default_rng(2299)

    def add_sfx(t_s: float, kind: str):
        i0 = int(round(t_s * sr))
        if kind == "whoosh":
            dur = int(0.96 * sr)
            ts = np.arange(dur, dtype=np.float32) / sr
            env = np.maximum(0.0, np.sin(np.pi * ts / 0.96)) ** 1.6
            sig = np.convolve(rng.normal(0.0, 1.0, dur), np.ones(52) / 52.0, mode="same").astype(np.float32) * env * 0.20
        elif kind == "click":
            dur = int(0.055 * sr)
            ts = np.arange(dur, dtype=np.float32) / sr
            sig = (np.exp(-ts / 0.009) * (0.7 * np.sin(2 * math.pi * 1720 * ts) + 0.4 * np.sin(2 * math.pi * 3340 * ts)) * 0.16).astype(np.float32)
        elif kind == "snap":
            dur = int(0.36 * sr)
            ts = np.arange(dur, dtype=np.float32) / sr
            sig = ((np.exp(-ts / 0.015) * rng.normal(0.0, 1.0, dur) * 0.42
                    + np.exp(-ts / 0.12) * np.sin(2 * math.pi * 62 * ts) * 0.78) * 0.24).astype(np.float32)
        elif kind == "sonar":
            dur = int(2.60 * sr)
            ts = np.arange(dur, dtype=np.float32) / sr
            sig = (np.exp(-ts / 0.85) * (0.55 * np.sin(2 * math.pi * 659.25 * ts)
                                         + 0.30 * np.sin(2 * math.pi * 987.77 * ts)
                                         + 0.25 * np.sin(2 * math.pi * 1318.51 * ts)) * 0.20).astype(np.float32)
        else:
            return
        i1 = min(n_tot, i0 + len(sig))
        if i1 > i0:
            mix[i0:i1, 0] += sig[:i1 - i0]
            mix[i0:i1, 1] += sig[:i1 - i0]

    for wt in [T_A1_END - 0.5, T_A2A_END - 0.5, T_A2_END - 0.5, T_A3_END - 0.5, T_A4A_END - 0.5, T_A4_END - 0.5, T_OUTRO_START - 0.2]:
        add_sfx(wt, "whoosh")
    add_sfx(15.2, "snap")
    for ct in [113.4, 135.4, 177.8, 198.8, 204.0, 209.2]:
        add_sfx(ct, "click")
    add_sfx(T_OUTRO_START + 0.35, "sonar")

    # Soft peak safety before 2-pass ffmpeg loudnorm (-14.0 LUFS, -2.0 dBTP)
    pk = float(np.max(np.abs(mix))) + 1e-6
    if pk > 0.90:
        mix *= (0.90 / pk)
    pcm = np.clip(mix * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    print(f"[AUDIO] Mixed {TOTAL_DUR:.2f}s stereo master -> {out_wav}")


# ------------------------------------------------------------------------------
# PREVIEW CONTACT SHEETS & PARALLEL FULL BROADCAST MP4 RENDERER
# ------------------------------------------------------------------------------
def _render_frame_bytes(fi: int) -> bytes:
    return render_frame(fi).tobytes()


def render_previews():
    os.makedirs(BUILD_DIR, exist_ok=True)
    # Include Act 5 checklist (268.0s), Outro dissolve (276.6s), and Peak Golden Sonar Outro (278.4s)!
    times = [4.0, 18.0, 30.0, 56.0, 65.5, 76.0, 102.0, 124.0, 146.0, 188.0, 232.0, 268.0, 276.6, 278.4]
    thumbs = []
    for ts in times:
        f_im = render_frame(int(round(ts * FPS)))
        thumbs.append((ts, f_im.resize((360, 640), Image.Resampling.LANCZOS)))

    s1 = Image.new("RGB", (360 * 4, 640 * 2), (6, 9, 15))
    for i, (ts, th) in enumerate(thumbs[:8]):
        s1.paste(th, ((i % 4) * 360, (i // 4) * 640))
    p1 = os.path.join(BASE_DIR, "preview_sheet_1.jpg")
    s1.save(p1, quality=90)

    s2 = Image.new("RGB", (360 * 3, 640 * 2), (6, 9, 15))
    for i, (ts, th) in enumerate(thumbs[8:]):
        s2.paste(th, ((i % 3) * 360, (i // 3) * 640))
    p2 = os.path.join(BASE_DIR, "preview_sheet_2.jpg")
    s2.save(p2, quality=90)
    print(f"[PREVIEW] Saved {p1} and {p2}")


def render_full_mp4():
    os.makedirs(BUILD_DIR, exist_ok=True)
    raw_wav  = os.path.join(BUILD_DIR, "mix_raw.wav")
    norm_wav = os.path.join(BUILD_DIR, "mix_norm.wav")
    build_audio_mix(raw_wav)

    # 2-pass EBU R128 broadcast loudness normalization (-14.0 LUFS, -2.0 dBTP + alimiter)
    p1 = subprocess.run([
        FFMPEG, "-hide_banner", "-y", "-i", raw_wav,
        "-af", "loudnorm=I=-14.0:TP=-2.0:LRA=7.0:print_format=json", "-f", "null", "-"
    ], capture_output=True, text=True, check=True)
    j = json.loads(re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.S).group(0))
    af = (f"loudnorm=I=-14.0:TP=-2.0:LRA=7.0:linear=true"
          f":measured_I={j['input_i']}:measured_LRA={j['input_lra']}"
          f":measured_TP={j['input_tp']}:measured_thresh={j['input_thresh']}"
          f":offset={j['target_offset']},alimiter=limit=0.79:attack=0.5:release=50:level=disabled")
    subprocess.run([
        FFMPEG, "-y", "-hide_banner", "-loglevel", "warning",
        "-i", raw_wav, "-af", af, "-ar", "48000", "-ac", "2", norm_wav
    ], check=True)

    # Stream ordered RGB24 frames via 2-worker Pool straight into ffmpeg H.264 High + safe twoloop AAC!
    cmd = [
        FFMPEG, "-y", "-hide_banner", "-loglevel", "warning",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0",
        "-i", norm_wav,
        "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-pix_fmt", "yuv420p",
        "-profile:v", "high", "-level:v", "4.2", "-r", str(FPS),
        "-c:a", "aac", "-aac_coder", "twoloop", "-aac_pns", "0", "-aac_is", "0", "-aac_tns", "0",
        "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest",
        OUT_MP4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    n_workers = max(2, min(4, os.cpu_count() or 2))
    print(f"[RENDER] Starting {TOTAL_FRAMES} frames ({TOTAL_DUR:.2f}s) with {n_workers} worker(s)...", flush=True)
    with mp.Pool(processes=n_workers) as pool:
        for fi, raw in enumerate(pool.imap(_render_frame_bytes, range(TOTAL_FRAMES), chunksize=12)):
            proc.stdin.write(raw)
            if fi % 600 == 0 or fi == TOTAL_FRAMES - 1:
                el = time.time() - t0
                fps_r = (fi + 1) / max(0.01, el)
                eta = (TOTAL_FRAMES - fi - 1) / max(0.01, fps_r)
                print(f"[RENDER] {fi + 1:4d}/{TOTAL_FRAMES} ({100*(fi+1)/TOTAL_FRAMES:5.1f}%) · {fps_r:5.1f} fps · ETA {eta:5.0f}s", flush=True)
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed with exit code {rc}")
    sz_mb = os.path.getsize(OUT_MP4) / (1024 * 1024)
    print(f"[DONE] Rendered {OUT_MP4} ({sz_mb:.2f} MiB) in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true", help="Render 14-frame visual QA contact sheets")
    args = ap.parse_args()
    if args.preview:
        render_previews()
    else:
        render_full_mp4()
