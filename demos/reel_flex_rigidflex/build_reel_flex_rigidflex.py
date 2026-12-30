#!/usr/bin/env python3
"""
SMTInsider Reel #18 — Flex & Rigid-Flex Dynamic Bending & Copper Fatigue Cracking
=================================================================================
Cinema-Interactive v5.6 PRO VFX Broadcast Master (1080x1920 @ 30fps, 183.00s / 5,490 frames)
Verified against src/engine/calculators/ext_flex_rigidflex.js (IPC-2223E/F & IPC-6013E):
  - Act 1 (  0.00 -  26.80s): Motorized Hinge Cycler + 4-Wire Kelvin R(N) Open-Circuit Snap @ 4,180
  - Act 2 ( 26.80 -  73.80s): Live 3D Curved Kapton Flex Cross-Section + eps(y) Profile + ED Crack
  - Act 3 ( 73.80 - 111.80s): 3 Rookie Traps Audit (2 oz Cu / Stacked I-Beam / Via Inside Bend)
  - Act 4 (111.80 - 163.60s): 3-Step IPC-2223 Studio + Live Coffin-Manson S-N + 2000x SEM Caliper
  - Act 5 (163.60 - 183.00s): Hero Rigid-Flex + IPC-2223 Golden Rule Card + Branded Sonar Outro
"""

import argparse
import math
import multiprocessing as mp
import os
import subprocess
import sys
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

sys.path.insert(0, str(BASE_DIR))
from pbr_flex_sim import PBRFlexBeamChamber, SIM_H, SIM_W, clamp, smoothstep

W, H = 1080, 1920
FPS = 30
TOTAL_DUR = 183.00
TOTAL_FRAMES = int(round(TOTAL_DUR * FPS))  # 5,490 frames

# Exact 5-Act Timeline locked to voice-00 stem durations (25.95, 46.15, 37.15, 50.80, 16.25s)
T_A1_END = 26.80
T_A2_END = 73.80
T_A3_END = 111.80
T_A4_END = 163.60

VO_STEMS = [
    ("vo_01_hook.wav",    0.30),
    ("vo_02_physics.wav", 27.10),
    ("vo_03_trap.wav",    74.10),
    ("vo_04_fix.wav",    112.10),
    ("vo_05_rule.wav",   163.90),
]

# Broadcast Typography (Static TTFs — strict ASCII-safe glyph set)
FONT_B = "/tmp/ttf/Inter-Bold.ttf"
FONT_M = "/tmp/ttf/Inter-Medium.ttf"
MONO_B = "/tmp/ttf/JetBrainsMono-Bold.ttf"
MONO_M = "/tmp/ttf/JetBrainsMono-Medium.ttf"

# Palette — SMTInsider Cinema-Interactive v5.6 PRO
BG_DARK   = (7, 10, 16)
CARD_BG   = (13, 18, 28, 224)
CARD_BD   = (42, 60, 88, 230)
WHITE     = (244, 248, 255)
SLATE     = (158, 174, 198)
DIM       = (104, 120, 144)
GOLD      = (248, 196, 72)
AMBER     = (246, 158, 42)
CYAN      = (54, 212, 252)
GREEN     = (44, 232, 154)
RED       = (255, 76, 94)
BLUE      = (64, 156, 255)

_FONTS = {}


def F(path: str, size: int) -> ImageFont.FreeTypeFont:
    k = (path, size)
    if k not in _FONTS:
        _FONTS[k] = ImageFont.truetype(path, size)
    return _FONTS[k]


def lerp(a: float, b: float, u: float) -> float:
    return a + (b - a) * clamp(u, 0.0, 1.0)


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


def draw_panel(base: Image.Image, box, fill=CARD_BG, outline=CARD_BD, radius: int = 20, width: int = 2):
    ov = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)
    return Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")


def draw_pill(draw: ImageDraw.ImageDraw, x: int, y: int, text: str, bg, fg=BG_DARK, font=None, pad_x=18, pad_y=8):
    font = font or F(MONO_B, 22)
    bb = draw.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    draw.rounded_rectangle((x, y, x + tw + 2 * pad_x, y + th + 2 * pad_y), radius=12, fill=bg)
    draw.text((x + pad_x, y + pad_y - bb[1]), text, font=font, fill=fg)
    return x + tw + 2 * pad_x


def draw_center_text(draw: ImageDraw.ImageDraw, cx: int, y: int, text: str, font, fill=WHITE):
    bb = draw.textbbox((0, 0), text, font=font)
    tw = bb[2] - bb[0]
    draw.text((cx - tw // 2, y), text, font=font, fill=fill)


def draw_cursor(draw: ImageDraw.ImageDraw, x: float, y: float, click_pulse: float = 0.0):
    ix, iy = int(round(x)), int(round(y))
    if click_pulse > 0.01:
        r = int(14 + 34 * (1.0 - click_pulse))
        col = (int(54 * click_pulse + 240 * (1 - click_pulse)), 228, 255)
        draw.ellipse((ix - r, iy - r, ix + r, iy + r), outline=col, width=4)
    # Crisp hardware pointer polygon
    pts = [(ix, iy), (ix, iy + 36), (ix + 10, iy + 27), (ix + 18, iy + 42),
           (ix + 25, iy + 38), (ix + 17, iy + 24), (ix + 29, iy + 24)]
    draw.polygon(pts, fill=WHITE, outline=(12, 18, 28))


def draw_header_bar(im: Image.Image, act_tag: str, title: str, subtitle: str, accent=GOLD, progress: float = 0.0) -> Image.Image:
    # Subtle top gradient scrim so typography pops at 100% broadcast contrast
    arr = np.asarray(im, dtype=np.float32)
    yy = np.arange(H, dtype=np.float32)[:, None, None]
    top_scrim = np.clip((380.0 - yy) / 380.0, 0.0, 1.0) * 0.80
    bot_scrim = np.clip((yy - 1660.0) / 260.0, 0.0, 1.0) * 0.78
    arr *= (1.0 - np.maximum(top_scrim, bot_scrim))
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)

    # Top progress bar
    d.rectangle((0, 0, W, 8), fill=(22, 30, 44))
    d.rectangle((0, 0, int(W * clamp(progress)), 8), fill=accent)

    # Brand badge + Act pill
    d.text((54, 44), "SMTINSIDER", font=F(FONT_B, 28), fill=GOLD)
    d.text((238, 49), "| IPC-2223E FLEX LAB", font=F(MONO_M, 21), fill=SLATE)
    draw_pill(d, 54, 92, act_tag, bg=accent, fg=(10, 14, 22), font=F(MONO_B, 21), pad_x=16, pad_y=7)

    # Bold kinetic title + concise subtitle
    d.text((54, 150), title, font=F(FONT_B, 52), fill=WHITE)
    d.text((54, 218), subtitle, font=F(FONT_M, 27), fill=SLATE)
    return im


def draw_bottom_caption(im: Image.Image, line1: str, line2: str = "", accent=GOLD) -> Image.Image:
    im = draw_panel(im, (42, 1690, W - 42, 1852), fill=(10, 15, 24, 232), outline=(44, 62, 92, 230), radius=18)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((42, 1690, 52, 1852), radius=4, fill=accent)

    def fit_font(txt: str, path: str, start_sz: int, max_w: int = 936):
        sz = start_sz
        while sz > 20:
            f = F(path, sz)
            bb = d.textbbox((0, 0), txt, font=f)
            if (bb[2] - bb[0]) <= max_w:
                return f
            sz -= 2
        return F(path, 20)

    if line2:
        draw_center_text(d, W // 2, 1712, line1, fit_font(line1, FONT_B, 33), WHITE)
        draw_center_text(d, W // 2, 1766, line2, fit_font(line2, FONT_M, 27), SLATE)
    else:
        draw_center_text(d, W // 2, 1748, line1, fit_font(line1, FONT_B, 34), WHITE)
    return im


# ==============================================================================
# VERIFIED IPC-2223E/F & COFFIN-MANSON PHYSICS ENGINE
# ==============================================================================
def compute_flex_metrics(bend_r_mm: float, single_layer_u: float, cu_2oz_u: float, ra_u: float, via_u: float, ibeam_u: float):
    """Continuous smooth physics locked to src/engine/calculators/ext_flex_rigidflex.js."""
    # Stackup thickness (um): 2L 1oz = 245 um; 2L 2oz = 315 um; 1L adhesiveless 0.5oz = 118 um
    t_2l = 245.0 + 70.0 * cu_2oz_u
    t_um = lerp(t_2l, 118.0, single_layer_u)
    rt_ratio = (bend_r_mm * 1000.0) / t_um

    # Outer copper fiber strain (%):
    # 2L 1oz @ R=3.0mm -> 3.30%; 2L 2oz @ R=3.0mm -> 4.80%; 1L 0.5oz neutral axis @ R=3.0mm -> 0.29%
    eps_2l = ((99.0 + 45.0 * cu_2oz_u) / (bend_r_mm * 1000.0)) * 100.0
    eps_1l = (8.7 / (bend_r_mm * 1000.0)) * 100.0
    eps_pct = lerp(eps_2l, eps_1l, single_layer_u)
    if ibeam_u > 0.01:
        eps_pct *= (1.0 + 0.22 * ibeam_u)

    # Dynamic strain limit: ED = 0.15%, RA = 0.30%
    lim_pct = lerp(0.15, 0.30, ra_u)
    # Effective ductility Df: ED = 0.10, RA = 0.35
    df = lerp(0.10, 0.35, ra_u)

    # Coffin-Manson endurance model calibrated to our exact locked milestones:
    # 2L 1oz ED @ 3mm -> 4,180; 2L 2oz ED @ 3mm -> 1,150; 2L 1oz RA @ 3mm -> 62,000;
    # 1L 0.5oz RA @ 3mm -> 1,250,000; Via inside bend -> 380!
    eps_frac = max(0.0008, eps_pct / 100.0)
    # Scale constant calibrated to exact IPC-2223 / Coffin-Manson milestones:
    # (Df=0.10, eps=3.30%) -> 4,180; (Df=0.10, eps=4.80% 2oz) -> 1,150;
    # (Df=0.35, eps=3.30% RA) -> 62,000; (Df=0.35, eps=0.29% 1L NA) -> >1,000,000!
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
# ACT 1: MOTORIZED HINGE CYCLER + 4-WIRE KELVIN R(N) OSCILLOSCOPE
# ==============================================================================
def render_act1(t: float, s1_img: Image.Image) -> Image.Image:
    # Subtle micro-zoom + cyclic hinge vibration pulse
    u_act = clamp(t / T_A1_END)
    zoom = 1.03 + 0.06 * u_act
    # Live motorized cycle counter ramps smoothly to 4,180 at t=13.6s then freezes at open-circuit snap!
    if t < 8.0:
        cyc = int(2400 * smoothstep(0.6, 8.0, t))
    elif t < 13.6:
        cyc = int(2400 + 1780 * ((t - 8.0) / 5.6))
    else:
        cyc = 4180

    snapped = (t >= 13.6)
    vib = (1.8 * math.sin(t * 28.0)) if not snapped else 0.0
    im = fit_cover(s1_img, W, H, zoom=zoom, dx=vib, dy=-25.0 + 18.0 * u_act)

    # Subtle crimson failure edge vignette after open-circuit snap
    if snapped:
        pulse = 0.55 + 0.45 * math.sin((t - 13.6) * 6.0)
        arr = np.asarray(im, dtype=np.float32)
        arr[:, :, 0] = np.clip(arr[:, :, 0] + 18.0 * pulse, 0, 255)
        im = Image.fromarray(arr.astype(np.uint8))

    im = draw_header_bar(
        im,
        act_tag="ACT 01 · HINGE LIFE TEST",
        title="DEAD AT 4,180 CYCLES",
        subtitle="Why a passing 2-Layer Kapton flex snaps open in weeks",
        accent=RED if snapped else GOLD,
        progress=t / TOTAL_DUR,
    )

    # LIVE 4-WIRE KELVIN RESISTANCE R(N) OSCILLOSCOPE CARD (y=1085..1560)
    im = draw_panel(im, (42, 1085, W - 42, 1560), fill=(10, 15, 24, 232), outline=(RED if snapped else CYAN) + (220,), radius=20)
    d = ImageDraw.Draw(im)

    # Scope Header + Live Cycle Counter
    d.text((70, 1106), "4-WIRE KELVIN CONTINUITY MONITOR", font=F(MONO_B, 22), fill=CYAN if not snapped else RED)
    status_txt = "OPEN CIRCUIT!" if snapped else ("CRACK ONSET" if t >= 8.0 else "FLEXING LIVE")
    status_col = RED if snapped else (AMBER if t >= 8.0 else GREEN)
    draw_pill(d, 760, 1100, status_txt, bg=status_col, fg=(10, 14, 22), font=F(MONO_B, 20), pad_x=14, pad_y=6)

    # Live Resistance Readout + Cycle Counter
    if snapped:
        r_txt = "R = OPEN (>10 MOhm)"
        r_col = RED
    elif t >= 8.0:
        u_cr = (t - 8.0) / 5.6
        r_val = 120 + int(760 * (u_cr ** 2.4) * (0.65 + 0.35 * abs(math.sin(t * 17.0))))
        r_txt = f"R = {r_val} mOhm"
        r_col = AMBER
    else:
        r_val = 120 + int(3 * math.sin(t * 14.0))
        r_txt = f"R = {r_val} mOhm"
        r_col = GREEN

    d.text((70, 1146), f"CYCLES: {cyc:,} / 100,000", font=F(MONO_B, 34), fill=WHITE)
    d.text((625, 1150), r_txt, font=F(MONO_B, 28), fill=r_col)

    # Scope Plot Grid (x=76..1004, y=1205..1435)
    gx0, gy0, gx1, gy1 = 76, 1205, 1004, 1435
    d.rounded_rectangle((gx0, gy0, gx1, gy1), radius=12, fill=(8, 12, 20), outline=(36, 52, 76), width=2)
    for k in range(1, 4):
        yy = int(lerp(gy0, gy1, k / 4.0))
        d.line((gx0 + 6, yy, gx1 - 6, yy), fill=(24, 34, 52), width=1)
    for k in range(1, 5):
        xx = int(lerp(gx0, gx1, k / 5.0))
        d.line((xx, gy0 + 6, xx, gy1 - 6), fill=(24, 34, 52), width=1)

    # IPC +20% Failure Threshold dashed line
    y_thr = gy1 - 74
    for xx in range(gx0 + 8, gx1 - 8, 22):
        d.line((xx, y_thr, min(gx1 - 8, xx + 12), y_thr), fill=AMBER, width=2)
    d.text((gx0 + 14, y_thr - 26), "IPC-6013 FAIL (+20% dR)", font=F(MONO_M, 17), fill=AMBER)

    # Live R(N) Trace up to current cycle!
    n_pts = 160
    max_n = 5000.0
    cur_frac = clamp(cyc / max_n, 0.01, 1.0)
    pts = []
    for i in range(n_pts):
        f = (i / (n_pts - 1)) * cur_frac
        n_val = f * max_n
        px = int(lerp(gx0 + 14, gx1 - 14, f))
        if n_val < 2400:
            y_n = gy1 - 34 + 3.0 * math.sin(n_val * 0.05)
        elif n_val < 4120:
            u_s = (n_val - 2400.0) / 1720.0
            spike = (u_s ** 2.6) * 85.0 * (0.55 + 0.45 * abs(math.sin(n_val * 0.035)))
            y_n = gy1 - 34 - spike
        else:
            u_o = clamp((n_val - 4120.0) / 70.0)
            y_n = lerp(gy1 - 110, gy0 + 18, u_o)
        pts.append((px, int(clamp(y_n, gy0 + 14, gy1 - 14))))
    if len(pts) >= 2:
        d.line(pts, fill=RED if snapped else (AMBER if t >= 8.0 else GREEN), width=5)
        lx, ly = pts[-1]
        d.ellipse((lx - 8, ly - 8, lx + 8, ly + 8), fill=WHITE, outline=RED if snapped else GREEN, width=3)
    if snapped:
        d.text((gx0 + 445, gy0 + 22), "SNAP @ 4,180 CYCLES", font=F(MONO_B, 21), fill=RED)

    # Bottom 4-Metric IPC-2223 Summary Strip inside Card (y=1456..1542)
    metrics = [
        ("BEND R/t", "12.2x", RED),
        ("CU STRAIN", "3.30%", RED),
        ("IPC LIMIT", "0.15%", GREEN),
        ("SPEC", "2L 1oz ED", AMBER),
    ]
    cw = (W - 140 - 36) // 4
    for i, (lbl, val, col) in enumerate(metrics):
        bx = 70 + i * (cw + 12)
        d.rounded_rectangle((bx, 1456, bx + cw, 1542), radius=10, fill=(16, 22, 34), outline=(38, 54, 78), width=1)
        draw_center_text(d, bx + cw // 2, 1466, lbl, F(MONO_M, 17), SLATE)
        draw_center_text(d, bx + cw // 2, 1496, val, F(MONO_B, 25), col)

    # Dynamic synced captions
    if t < 8.5:
        c1, c2 = "2-Layer 1 oz Kapton flex @ R = 3.0 mm", "Passes 12x static spec — fails dynamic hinge test!"
    elif t < 16.5:
        c1, c2 = "Cycle 4,180: outer copper trace snaps open", "4-wire Kelvin resistance rockets from 120 mOhm to OPEN"
    else:
        c1, c2 = "Why did a thick 1 oz flex break so fast?", "Inside the bend, outer copper is stretching 20x too far"
    im = draw_bottom_caption(im, c1, c2, accent=RED if snapped else GOLD)
    return im


# ==============================================================================
# ACT 2: LIVE 3D CURVED BEAM MECHANICS + NEUTRAL AXIS + ED VERTICAL GRAIN CRACK
# ==============================================================================
def render_act2(t: float, sim: PBRFlexBeamChamber) -> Image.Image:
    tl = t - T_A1_END  # 0 .. 47.0s
    im = Image.new("RGB", (W, H), BG_DARK)

    # Animate bend radius tightening 5.2 mm -> 3.0 mm (tl: 2..11s), cyclic hinge flexing, strain field & ED crack!
    u_r = smoothstep(2.0, 11.5, tl)
    bend_r = lerp(5.2, 3.0, u_r)
    # Gentle realistic dynamic hinge cycling throughout early Act 2, holding deep fold during strain/crack analysis
    flex_u = 0.88 + 0.12 * math.sin(tl * 2.2) * (1.0 - smoothstep(24.0, 30.0, tl))
    strain_u = smoothstep(9.0, 16.0, tl)
    crack_u = smoothstep(31.5, 42.5, tl)

    t_um, rt, eps_pct, lim_pct, df, cycles = compute_flex_metrics(bend_r, 0.0, 0.0, 0.0, 0.0, 0.0)

    # Render live 3D curved elastic flex cross-section (y=555..1235)
    chamber = sim.render(
        t=t,
        bend_radius_mm=bend_r,
        flex_u=flex_u,
        single_layer_u=0.0,
        cu_2oz_u=0.0,
        ra_copper_u=0.0,
        via_in_bend_u=0.0,
        ibeam_u=0.0,
        strain_map_u=strain_u,
        crack_u=crack_u,
        show_inset=True,
    )
    im.paste(chamber, (0, 555))

    im = draw_header_bar(
        im,
        act_tag="ACT 02 · BEAM MECHANICS",
        title="NEUTRAL AXIS PHYSICS",
        subtitle="Outer copper stretches in tension; only center sees 0% strain",
        accent=CYAN,
        progress=t / TOTAL_DUR,
    )

    # Top Interactive Parameter Strip (y=295..535): Live Bend Radius R Slider + Key Formula Bar
    im = draw_panel(im, (42, 295, W - 42, 535), fill=CARD_BG, outline=CARD_BD, radius=18)
    d = ImageDraw.Draw(im)
    d.text((72, 316), "LIVE MANDREL BEND RADIUS SLIDER", font=F(MONO_B, 21), fill=CYAN)
    d.text((740, 314), f"R = {bend_r:.2f} mm", font=F(MONO_B, 28), fill=RED if bend_r < 3.6 else GOLD)

    # Slider track (x=76..1004, y=366..384)
    sx0, sx1, sy = 76, 1004, 376
    d.rounded_rectangle((sx0, sy - 7, sx1, sy + 7), radius=7, fill=(26, 36, 54))
    u_knob = clamp((bend_r - 2.0) / 4.0)
    kx = int(lerp(sx0, sx1, u_knob))
    d.rounded_rectangle((sx0, sy - 7, kx, sy + 7), radius=7, fill=RED if bend_r < 3.6 else CYAN)
    d.ellipse((kx - 16, sy - 16, kx + 16, sy + 16), fill=WHITE, outline=CYAN, width=4)
    d.text((sx0, 400), "2.0 mm (TIGHT)", font=F(MONO_M, 18), fill=RED)
    d.text((488, 400), "4.0 mm", font=F(MONO_M, 18), fill=SLATE)
    d.text((sx1 - 154, 400), "6.0 mm (SAFE)", font=F(MONO_M, 18), fill=GREEN)

    # Formula + Live Strain Ratio Banner inside Top Strip (y=440..514)
    d.rounded_rectangle((72, 440, W - 72, 514), radius=12, fill=(10, 14, 22), outline=(42, 60, 88), width=1)
    d.text((92, 456), "STRAIN  eps = y / R_bend", font=F(MONO_B, 23), fill=GOLD)
    ratio_x = eps_pct / lim_pct
    d.text((515, 456), f"OUTER CU: {eps_pct:.2f}% ({ratio_x:.0f}x LIMIT!)", font=F(MONO_B, 23), fill=RED if ratio_x > 3 else AMBER)

    # Crisp Leader Callouts on the 3D Curved Flex Chamber (y=555..1235)
    # 1) Outer Tension Callout (top-right of arch)
    d.line((555, 650, 745, 610), fill=RED, width=3)
    d.ellipse((549, 644, 561, 656), fill=RED)
    draw_pill(d, 748, 588, f"+TENSION {eps_pct:.1f}%", bg=RED, fg=WHITE, font=F(MONO_B, 20), pad_x=14, pad_y=6)

    # 2) Neutral Axis Callout (mid-right)
    d.line((585, 720, 745, 705), fill=GREEN, width=3)
    d.ellipse((579, 714, 591, 726), fill=GREEN)
    draw_pill(d, 748, 682, "NEUTRAL AXIS 0%", bg=GREEN, fg=(8, 14, 20), font=F(MONO_B, 20), pad_x=14, pad_y=6)

    # 3) Inner Compression Callout (lower-right above inset)
    d.line((540, 790, 745, 796), fill=BLUE, width=3)
    d.ellipse((534, 784, 546, 796), fill=BLUE)
    draw_pill(d, 748, 774, "-COMPRESSION", bg=BLUE, fg=WHITE, font=F(MONO_B, 20), pad_x=14, pad_y=6)

    # Label for 2000x ED Grain Lens Inset (bottom-right of chamber: x=796..1052, y=1069..1201)
    d.text((796, 1036), "2000x ED COPPER GRAINS", font=F(MONO_B, 18), fill=RED)
    d.text((796, 1208), "VERTICAL COLUMNAR · Df=0.10", font=F(MONO_M, 16), fill=AMBER)

    # Bottom Interactive Dashboard (y=1248..1665): Linear Through-Thickness Beam Strain Profile eps(y) + Grain Fatigue Panel
    im = draw_panel(im, (42, 1248, W - 42, 1665), fill=CARD_BG, outline=CARD_BD, radius=20)
    d = ImageDraw.Draw(im)

    # Left Sub-panel: Through-Thickness Strain Distribution eps(y) = y / R (x=72..565, y=1275..1635)
    d.text((74, 1272), "THROUGH-THICKNESS STRAIN eps(y)", font=F(MONO_B, 20), fill=CYAN)
    px0, py0, px1, py1 = 76, 1310, 560, 1625
    d.rounded_rectangle((px0, py0, px1, py1), radius=12, fill=(8, 12, 20), outline=(34, 48, 70), width=2)
    mid_x = (px0 + px1) // 2
    mid_y = (py0 + py1) // 2
    # Vertical zero-strain line + safe IPC +-0.15% green corridor
    safe_w = 18
    d.rectangle((mid_x - safe_w, py0 + 8, mid_x + safe_w, py1 - 8), fill=(18, 62, 46))
    d.line((mid_x, py0 + 8, mid_x, py1 - 8), fill=GREEN, width=2)
    d.line((px0 + 10, mid_y, px1 - 10, mid_y), fill=(46, 62, 86), width=2)

    # Diagonal linear beam strain profile (top outer = +eps right, bottom inner = -eps left!)
    dx_max = int(clamp(eps_pct / 4.0, 0.25, 1.0) * 195)
    # Filled tension triangle (top-right) & compression triangle (bottom-left)
    d.polygon([(mid_x, mid_y), (mid_x + dx_max, py0 + 34), (mid_x, py0 + 34)], fill=(120, 28, 42))
    d.polygon([(mid_x, mid_y), (mid_x - dx_max, py1 - 34), (mid_x, py1 - 34)], fill=(24, 62, 128))
    d.line((mid_x - dx_max, py1 - 34, mid_x + dx_max, py0 + 34), fill=WHITE, width=4)

    # Copper L1 & L2 markers far outside the safe band!
    y_l1 = py0 + 68
    y_l2 = py1 - 68
    x_l1 = mid_x + int(dx_max * 0.72)
    x_l2 = mid_x - int(dx_max * 0.72)
    d.ellipse((x_l1 - 9, y_l1 - 9, x_l1 + 9, y_l1 + 9), fill=RED, outline=WHITE, width=2)
    d.ellipse((x_l2 - 9, y_l2 - 9, x_l2 + 9, y_l2 + 9), fill=BLUE, outline=WHITE, width=2)
    d.text((px0 + 14, py0 + 12), "OUTER L1 (+TENSION)", font=F(MONO_B, 16), fill=RED)
    d.text((px0 + 14, py1 - 30), "L2 (-COMP)", font=F(MONO_B, 16), fill=BLUE)
    d.text((mid_x + 26, py1 - 30), "SAFE +-0.15%", font=F(MONO_B, 16), fill=GREEN)

    # Right Sub-panel: Live Metallurgy & Fracture Monitor (x=592..1012, y=1275..1635)
    d.text((596, 1272), "ED GRAIN FRACTURE AUDIT", font=F(MONO_B, 20), fill=AMBER)
    d.rounded_rectangle((592, 1310, 1012, 1625), radius=12, fill=(10, 14, 24), outline=(44, 62, 88), width=2)

    rows = [
        ("FOIL TYPE", "ED (Electrodep.)", RED),
        ("GRAIN AXIS", "VERTICAL (90 deg)", RED),
        ("DUCTILITY Df", f"{df:.2f} (LOW)", AMBER),
        ("OUTER STRAIN", f"{eps_pct:.2f}%", RED),
        ("FATIGUE LIFE", f"{fmt_cycles(cycles)} cyc", RED if cycles < 15000 else AMBER),
    ]
    for i, (k, v, c) in enumerate(rows):
        ry = 1328 + i * 56
        d.text((612, ry), k, font=F(MONO_M, 18), fill=SLATE)
        d.text((785, ry), v, font=F(MONO_B, 20), fill=c)
        if i < len(rows) - 1:
            d.line((612, ry + 38, 992, ry + 38), fill=(26, 36, 54), width=1)

    # Animated hardware cursor dragging the Bend Radius R slider during tl=1..13s!
    if tl < 14.5:
        cur_x = kx if tl > 1.8 else lerp(880, kx, smoothstep(0.4, 1.8, tl))
        cur_y = sy + 6
        draw_cursor(d, cur_x, cur_y, click_pulse=math.exp(-((tl - 2.0) / 0.35) ** 2))

    # Synced captions
    if tl < 15.0:
        c1, c2 = "Outer copper stretches in tension; inner copper compresses", "Only the exact geometric center (Neutral Axis) sees 0% strain"
    elif tl < 30.0:
        c1, c2 = f"At R = {bend_r:.1f} mm, outer 1 oz copper absorbs {eps_pct:.1f}% strain", "Over 20x above the 0.15% IPC-2223 dynamic ED limit!"
    else:
        c1, c2 = "ED copper grows in vertical columnar crystal grains", "Cyclic tension rips down grain boundaries like perforated paper"
    im = draw_bottom_caption(im, c1, c2, accent=RED if crack_u > 0.3 else CYAN)
    return im


# ==============================================================================
# ACT 3: THE 3 ROOKIE FLEX TRAPS — INTERACTIVE STRESS AUDIT CONSOLE
# ==============================================================================
def render_act3(t: float, sim: PBRFlexBeamChamber) -> Image.Image:
    tl = t - T_A2_END  # 0 .. 38.0s
    im = Image.new("RGB", (W, H), BG_DARK)

    # Exact click timings synced to vo_03_trap.wav (37.15s)
    # Trap 1 (2 oz thicker Cu): 0 .. 13.7s (click @ 1.5s)
    # Trap 2 (Stacked I-beam): 13.7 .. 24.7s (click @ 15.2s)
    # Trap 3 (Via inside bend): 24.7 .. 38.0s (click @ 26.2s)
    active = 0 if tl < 13.7 else (1 if tl < 24.7 else 2)

    cu_2oz_u = smoothstep(1.5, 3.0, tl) * (1.0 - smoothstep(13.7, 14.8, tl))
    ibeam_u  = smoothstep(15.2, 16.5, tl) * (1.0 - smoothstep(24.7, 25.8, tl))
    via_u    = smoothstep(26.2, 27.6, tl)

    crack_u = 0.85 * cu_2oz_u + 0.72 * ibeam_u + 0.95 * via_u
    flex_u = 0.96 + 0.04 * math.sin(tl * 3.0)

    t_um, rt, eps_pct, lim_pct, df, cycles = compute_flex_metrics(3.0, 0.0, cu_2oz_u, 0.0, via_u, ibeam_u)

    chamber = sim.render(
        t=t,
        bend_radius_mm=3.0,
        flex_u=flex_u,
        single_layer_u=0.0,
        cu_2oz_u=cu_2oz_u,
        ra_copper_u=0.0,
        via_in_bend_u=via_u,
        ibeam_u=ibeam_u,
        strain_map_u=0.88,
        crack_u=crack_u,
        show_inset=True,
    )
    im.paste(chamber, (0, 555))

    im = draw_header_bar(
        im,
        act_tag="ACT 03 · 3 ROOKIE TRAPS",
        title="WHAT MAKES IT WORSE",
        subtitle="Three classic flex layout mistakes that destroy cycle life",
        accent=RED,
        progress=t / TOTAL_DUR,
    )

    # Top Live Stress Telemetry Comparison Banner (y=295..535)
    im = draw_panel(im, (42, 295, W - 42, 535), fill=CARD_BG, outline=(255, 76, 94, 210), radius=18)
    d = ImageDraw.Draw(im)
    trap_titles = [
        ("TRAP #1: THICKER 2 oz (70 um) COPPER", "DOUBLING COPPER DOUBLES STRAIN -> 3x SHORTER LIFE!"),
        ("TRAP #2: STACKED TOP/BOTTOM I-BEAM", "OVERLAPPING TRACES STIFFEN BEND LIKE STEEL I-BEAM!"),
        ("TRAP #3: PLATED VIA IN BEND ZONE", "RIGID BARREL CREATES Kt=3.2x KNIFE-EDGE FRACTURE!"),
    ]
    d.text((72, 316), trap_titles[active][0], font=F(FONT_B, 30), fill=RED)
    d.text((72, 360), trap_titles[active][1], font=F(MONO_M, 20), fill=AMBER)

    # 3 Live Red Warning KPI Cards inside Top Banner (y=404..514)
    kpis = [
        ("STACKUP t", f"{int(round(t_um))} um", AMBER),
        ("CU STRAIN", f"{eps_pct:.2f}%", RED),
        ("FATIGUE LIFE", f"{fmt_cycles(cycles)} cyc", RED),
    ]
    kw = (W - 144 - 24) // 3
    for i, (lbl, val, col) in enumerate(kpis):
        bx = 72 + i * (kw + 12)
        d.rounded_rectangle((bx, 406, bx + kw, 514), radius=12, fill=(18, 12, 18), outline=(140, 42, 56), width=2)
        draw_center_text(d, bx + kw // 2, 420, lbl, F(MONO_M, 18), SLATE)
        draw_center_text(d, bx + kw // 2, 456, val, F(MONO_B, 30), col)

    # Live Callout directly on the 3D Curved Chamber matching active trap!
    if active == 0:
        d.line((520, 650, 745, 622), fill=RED, width=3)
        draw_pill(d, 748, 600, "2 oz = 4.8% STRAIN!", bg=RED, fg=WHITE, font=F(MONO_B, 20), pad_x=14, pad_y=6)
    elif active == 1:
        d.line((500, 670, 745, 622), fill=AMBER, width=3)
        draw_pill(d, 748, 600, "I-BEAM 2.1x STIFF!", bg=AMBER, fg=(10, 14, 20), font=F(MONO_B, 20), pad_x=14, pad_y=6)
    else:
        d.line((495, 675, 745, 622), fill=RED, width=3)
        draw_pill(d, 748, 600, "VIA Kt=3.2x SNAP!", bg=RED, fg=WHITE, font=F(MONO_B, 20), pad_x=14, pad_y=6)
        draw_pill(d, 748, 676, "IPC KEEPOUT >=1.27mm", bg=GOLD, fg=(10, 14, 20), font=F(MONO_B, 18), pad_x=12, pad_y=5)

    d.text((796, 1036), "2000x ED COPPER GRAINS", font=F(MONO_B, 18), fill=RED)
    d.text((796, 1208), "INTERGRANULAR FAILURE", font=F(MONO_M, 16), fill=RED)

    # Bottom Interactive 3-Trap Selector Console (y=1248..1665)
    im = draw_panel(im, (42, 1248, W - 42, 1665), fill=CARD_BG, outline=CARD_BD, radius=20)
    d = ImageDraw.Draw(im)
    d.text((72, 1268), "INTERACTIVE FAILURE AUDIT — CLICK TO INJECT FAULT", font=F(MONO_B, 20), fill=SLATE)

    cards = [
        ("01", "2 oz (70 um) COPPER", "Strain 3.3% -> 4.8% · Life 1,150 cycles", "3x WORSE"),
        ("02", "STACKED I-BEAM TRACES", "Top & bottom aligned · Neutral axis locked", "2.1x STIFF"),
        ("03", "VIA INSIDE BEND ZONE", "Rigid copper barrel < 1.27 mm IPC keepout", "< 400 CYC"),
    ]
    btn_centers = []
    for i, (num, title_c, desc, badge) in enumerate(cards):
        by0 = 1308 + i * 114
        by1 = by0 + 98
        is_on = (i == active)
        fill_c = (44, 16, 24) if is_on else (16, 22, 34)
        bd_c = RED if is_on else (40, 56, 80)
        d.rounded_rectangle((72, by0, W - 72, by1), radius=14, fill=fill_c, outline=bd_c, width=3 if is_on else 1)
        d.rounded_rectangle((88, by0 + 18, 146, by1 - 18), radius=10, fill=RED if is_on else (30, 42, 62))
        draw_center_text(d, 117, by0 + 34, num, F(MONO_B, 24), WHITE if is_on else SLATE)
        d.text((168, by0 + 16), title_c, font=F(FONT_B, 26), fill=WHITE if is_on else SLATE)
        d.text((168, by0 + 54), desc, font=F(FONT_M, 20), fill=AMBER if is_on else DIM)
        draw_pill(d, W - 255, by0 + 28, badge, bg=RED if is_on else (32, 44, 66), fg=WHITE if is_on else SLATE, font=F(MONO_B, 19), pad_x=14, pad_y=6)
        btn_centers.append((540, (by0 + by1) // 2))

    # Hardware cursor clicking each trap button in exact lockstep with VO!
    click_times = [1.5, 15.2, 26.2]
    if tl < 13.7:
        cx, cy = btn_centers[0]
        cp = math.exp(-((tl - click_times[0]) / 0.32) ** 2)
    elif tl < 24.7:
        u_m = smoothstep(13.8, 15.0, tl)
        cx = lerp(btn_centers[0][0], btn_centers[1][0], u_m)
        cy = lerp(btn_centers[0][1], btn_centers[1][1], u_m)
        cp = math.exp(-((tl - click_times[1]) / 0.32) ** 2)
    else:
        u_m = smoothstep(24.8, 26.0, tl)
        cx = lerp(btn_centers[1][0], btn_centers[2][0], u_m)
        cy = lerp(btn_centers[1][1], btn_centers[2][1], u_m)
        cp = math.exp(-((tl - click_times[2]) / 0.32) ** 2)
    draw_cursor(d, cx + 190, cy + 4, click_pulse=cp)

    caps = [
        ("Trap #1: 'Make the copper thicker for strength!'", "2 oz Cu raises outer strain to 4.8% — cuts life to 1,150 cycles!"),
        ("Trap #2: Stacking top & bottom traces directly aligned", "Creates a rigid copper I-beam that accelerates fatigue cracking"),
        ("Trap #3: Placing a plated via inside the bend zone", "Rigid barrel acts like a knife-edge — snaps under 400 cycles!"),
    ]
    im = draw_bottom_caption(im, caps[active][0], caps[active][1], accent=RED)
    return im


# ==============================================================================
# ACT 4: 3-STEP IPC-2223 OPTIMIZER STUDIO + LIVE COFFIN-MANSON S-N + 2000x CALIPER
# ==============================================================================
def render_act4(t: float, sim: PBRFlexBeamChamber, ed_sem: Image.Image, ra_sem: Image.Image) -> Image.Image:
    tl = t - T_A3_END  # 0 .. 51.8s (vo_04_fix.wav = 50.80s)

    # Sub-act 4B (tl >= 38.6s): Real 2000x Metallography Optical Split-Caliper!
    if tl >= 38.6:
        u_cal = smoothstep(38.6, 40.0, tl)
        t_sw = tl - 39.2
        # Smooth optical caliper sweep across the exact aligned ED vs RA metallographs!
        split_frac = 0.50 + 0.34 * math.sin(t_sw * 0.92 - 0.55)
        split_x = int(clamp(split_frac, 0.14, 0.86) * W)

        ed_bg = fit_cover(ed_sem, W, H, zoom=1.04)
        ra_bg = fit_cover(ra_sem, W, H, zoom=1.04)
        im = ed_bg.copy()
        im.paste(ra_bg.crop((split_x, 0, W, H)), (split_x, 0))

        # Glowing cyan optical caliper line + handle
        d = ImageDraw.Draw(im)
        d.line((split_x, 300, split_x, 1650), fill=CYAN, width=6)
        d.rounded_rectangle((split_x - 24, 930, split_x + 24, 1020), radius=14, fill=CYAN, outline=WHITE, width=3)
        draw_center_text(d, split_x, 958, "<|>", F(MONO_B, 22), (8, 14, 22))

        im = draw_header_bar(
            im,
            act_tag="ACT 04 · 2000x METALLOGRAPHY",
            title="ED vs RA CRYSTAL GRAINS",
            subtitle="Why Rolled-Annealed foil survives > 1,000,000 dynamic bends",
            accent=GREEN,
            progress=t / TOTAL_DUR,
        )

        # Side-by-side optical tags pinned away from caliper edge
        im = draw_panel(im, (42, 302, 495, 456), fill=(28, 12, 16, 228), outline=(255, 76, 94, 230), radius=16)
        im = draw_panel(im, (585, 302, W - 42, 456), fill=(10, 28, 22, 228), outline=(44, 232, 154, 230), radius=16)
        d = ImageDraw.Draw(im)
        d.text((66, 320), "1 oz ED COPPER (FAIL)", font=F(MONO_B, 23), fill=RED)
        d.text((66, 358), "Vertical columnar grains", font=F(FONT_M, 21), fill=WHITE)
        d.text((66, 392), "Df=0.10 · Snaps @ 4,180", font=F(MONO_B, 20), fill=AMBER)

        d.text((608, 320), "0.5 oz RA COPPER (PASS)", font=F(MONO_B, 23), fill=GREEN)
        d.text((608, 358), "Horizontal laminar grains", font=F(FONT_M, 21), fill=WHITE)
        d.text((608, 392), "Df=0.35 · >1,000,000 cyc!", font=F(MONO_B, 20), fill=CYAN)

        # Bottom summary metric card (y=1470..1650)
        im = draw_panel(im, (42, 1470, W - 42, 1650), fill=(10, 15, 24, 232), outline=(44, 232, 154, 220), radius=18)
        d = ImageDraw.Draw(im)
        d.text((76, 1492), "METALLURGICAL VERDICT (IPC-4562 WROUGHT RA vs ED)", font=F(MONO_B, 21), fill=CYAN)
        d.text((76, 1536), "Horizontal slip planes deflect crack tips instead of splitting vertically", font=F(FONT_M, 24), fill=WHITE)
        d.text((76, 1584), "RESULT: 240x FATIGUE LIFE BOOST (4,180 -> >1,000,000 CYCLES)", font=F(MONO_B, 24), fill=GREEN)

        im = draw_bottom_caption(
            im,
            "Look at the etched 2000x cross-section side by side:",
            "Vertical ED grains tear open — horizontal RA grains bend 1M+ times",
            accent=GREEN,
        )
        return im

    # Sub-act 4A (tl: 0 .. 38.6s): Interactive 3-Step IPC-2223 Studio + Live Log-Log Coffin-Manson S-N Curve!
    im = Image.new("RGB", (W, H), BG_DARK)

    # Exact click timings synced to vo_04_fix.wav:
    # Step 1 (ED -> RA Copper): click @ tl=2.2s
    # Step 2 (1L 0.5 oz Neutral Axis): click @ tl=13.2s
    # Step 3 (Relax R=5.0mm + Stagger + Via Keepout): click @ tl=25.8s
    ra_u     = smoothstep(2.2, 4.0, tl)
    single_u = smoothstep(13.2, 15.2, tl)
    relax_u  = smoothstep(25.8, 28.4, tl)
    bend_r   = lerp(3.0, 5.0, relax_u)
    flex_u   = lerp(0.96, 0.78, relax_u) + 0.04 * math.sin(tl * 2.2)
    crack_u  = (1.0 - ra_u) * 0.85

    t_um, rt, eps_pct, lim_pct, df, cycles = compute_flex_metrics(bend_r, single_u, 0.0, ra_u, 0.0, 0.0)
    passed = (eps_pct <= lim_pct and cycles >= 100_000)

    chamber = sim.render(
        t=t,
        bend_radius_mm=bend_r,
        flex_u=flex_u,
        single_layer_u=single_u,
        cu_2oz_u=0.0,
        ra_copper_u=ra_u,
        via_in_bend_u=0.0,
        ibeam_u=0.0,
        strain_map_u=lerp(0.85, 0.45, single_u),
        crack_u=crack_u,
        show_inset=True,
    )
    im.paste(chamber, (0, 555))

    im = draw_header_bar(
        im,
        act_tag="ACT 04 · IPC-2223 FIX STUDIO",
        title="ENGINEER FOR 1M+ CYCLES",
        subtitle="Switch to RA copper, drop to 1L Neutral Axis, relax bend radius",
        accent=GREEN if passed else CYAN,
        progress=t / TOTAL_DUR,
    )

    # Top Interactive 3-Step Switch Bar (y=295..535)
    im = draw_panel(im, (42, 295, W - 42, 535), fill=CARD_BG, outline=(44, 232, 154, 210) if passed else CARD_BD, radius=18)
    d = ImageDraw.Draw(im)
    d.text((72, 314), "IPC-2223 DYNAMIC FLEX OPTIMIZER", font=F(MONO_B, 21), fill=CYAN)
    status_p = "PASS >1M CYC!" if passed else ("15x BOOST (RA)" if ra_u > 0.5 else "BASELINE FAIL")
    draw_pill(d, 760, 308, status_p, bg=GREEN if passed else (GOLD if ra_u > 0.5 else RED), fg=(8, 14, 20), font=F(MONO_B, 20), pad_x=14, pad_y=6)

    steps = [
        ("STEP 1", "ED -> RA FOIL", "Df: 0.10->0.35", ra_u > 0.5),
        ("STEP 2", "1L 0.5oz NA", "eps: 3.3->0.29%", single_u > 0.5),
        ("STEP 3", "R=5mm+KEEP", "Via >=1.27mm", relax_u > 0.5),
    ]
    sw = (W - 144 - 24) // 3
    step_centers = []
    for i, (st, nm, sub, on) in enumerate(steps):
        bx = 72 + i * (sw + 12)
        d.rounded_rectangle((bx, 364, bx + sw, 514), radius=14,
                            fill=(14, 38, 30) if on else (16, 22, 34),
                            outline=GREEN if on else (42, 58, 84), width=3 if on else 1)
        draw_center_text(d, bx + sw // 2, 378, st, F(MONO_B, 18), GREEN if on else SLATE)
        draw_center_text(d, bx + sw // 2, 412, nm, F(FONT_B, 25), WHITE if on else SLATE)
        draw_center_text(d, bx + sw // 2, 456, sub, F(MONO_M, 19), CYAN if on else DIM)
        step_centers.append((bx + sw // 2, 442))

    # Chamber Callouts
    if single_u > 0.5:
        d.line((555, 680, 745, 635), fill=GREEN, width=3)
        draw_pill(d, 748, 612, f"0.5oz ON NEUTRAL AXIS", bg=GREEN, fg=(8, 14, 20), font=F(MONO_B, 19), pad_x=12, pad_y=6)
        draw_pill(d, 748, 668, f"STRAIN = {eps_pct:.2f}% <= 0.30%", bg=CYAN, fg=(8, 14, 20), font=F(MONO_B, 19), pad_x=12, pad_y=6)
    elif ra_u > 0.5:
        d.line((555, 650, 745, 620), fill=GOLD, width=3)
        draw_pill(d, 748, 598, "RA LAMINAR: 15x LIFE!", bg=GOLD, fg=(10, 14, 20), font=F(MONO_B, 19), pad_x=12, pad_y=6)

    d.text((796, 1036), "2000x RA COPPER GRAINS" if ra_u > 0.5 else "2000x ED COPPER GRAINS", font=F(MONO_B, 18), fill=GREEN if ra_u > 0.5 else RED)
    d.text((796, 1208), "HORIZONTAL LAMINAR · Df=0.35" if ra_u > 0.5 else "VERTICAL COLUMNAR · Df=0.10", font=F(MONO_M, 16), fill=GREEN if ra_u > 0.5 else AMBER)

    # Bottom Live Log-Log Coffin-Manson S-N Fatigue Endurance Plot + Telemetry (y=1248..1665)
    im = draw_panel(im, (42, 1248, W - 42, 1665), fill=CARD_BG, outline=CARD_BD, radius=20)
    d = ImageDraw.Draw(im)
    d.text((74, 1270), "COFFIN-MANSON S-N FATIGUE CURVE (IPC-2223)", font=F(MONO_B, 21), fill=CYAN)

    # Log-Log Plot Box (x=76..675, y=1308..1628)
    px0, py0, px1, py1 = 76, 1308, 675, 1628
    d.rounded_rectangle((px0, py0, px1, py1), radius=12, fill=(8, 12, 20), outline=(36, 52, 76), width=2)
    # X-axis: log10(N) in [2.5 .. 6.5] (300 .. 3,000,000 cycles)
    # Y-axis: log10(eps_pct) in [-1.0 .. 0.85] (0.10% .. 7.0%)
    def sn_xy(n_cyc: float, e_pct: float):
        lx = clamp((math.log10(max(100.0, n_cyc)) - 2.5) / 4.0, 0.0, 1.0)
        ly = clamp((math.log10(max(0.08, e_pct)) - (-1.0)) / 1.85, 0.0, 1.0)
        return int(lerp(px0 + 48, px1 - 24, lx)), int(lerp(py1 - 36, py0 + 24, ly))

    # Grid decades (1k, 10k, 100k, 1M)
    for dec, lbl in [(3, "1k"), (4, "10k"), (5, "100k"), (6, "1M")]:
        gx, _ = sn_xy(10 ** dec, 1.0)
        d.line((gx, py0 + 18, gx, py1 - 34), fill=(24, 36, 54), width=1)
        draw_center_text(d, gx, py1 - 28, lbl, F(MONO_M, 16), SLATE)
    for ev, lbl in [(0.15, "0.15%"), (0.30, "0.3%"), (1.0, "1.0%"), (3.0, "3.0%")]:
        _, gy = sn_xy(1000.0, ev)
        d.line((px0 + 46, gy, px1 - 16, gy), fill=(24, 36, 54), width=1)
        d.text((px0 + 6, gy - 9), lbl, font=F(MONO_M, 14), fill=SLATE)

    # Shaded green dynamic safe region (>100k cycles & <=0.30% strain!)
    sx_100k, sy_030 = sn_xy(100_000, 0.30)
    d.rectangle((sx_100k, sy_030, px1 - 16, py1 - 36), fill=(16, 48, 36))
    d.text((sx_100k + 12, py1 - 68), "SAFE >100k", font=F(MONO_B, 16), fill=GREEN)

    # Draw BOTH analytical ED curve (red) and RA curve (emerald) on log-log axes!
    ed_pts, ra_pts = [], []
    for k in range(50):
        ln = lerp(2.7, 6.4, k / 49.0)
        nc = 10 ** ln
        # Exact inverse of compute_flex_metrics Coffin-Manson model!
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
    d.text((px0 + 62, py0 + 130), "ED FOIL", font=F(MONO_B, 16), fill=RED)
    d.text((px0 + 360, py0 + 26), "RA FOIL (15x LIFE)", font=F(MONO_B, 16), fill=GREEN)

    # Live Operating Point Glowing Dot on S-N Curve!
    ox, oy = sn_xy(cycles, eps_pct)
    dot_c = GREEN if passed else (GOLD if ra_u > 0.5 else RED)
    d.ellipse((ox - 14, oy - 14, ox + 14, oy + 14), outline=dot_c, width=3)
    d.ellipse((ox - 8, oy - 8, ox + 8, oy + 8), fill=WHITE, outline=dot_c, width=3)

    # Right Live Telemetry Stack (x=702..1012, y=1308..1628)
    d.rounded_rectangle((702, 1308, 1012, 1628), radius=12, fill=(10, 15, 24), outline=(44, 62, 88), width=2)
    stats = [
        ("COPPER", "RA 0.5oz" if single_u > 0.5 else ("RA 1oz" if ra_u > 0.5 else "ED 1oz"), GREEN if ra_u > 0.5 else RED),
        ("STACKUP", f"1L ({int(t_um)} um)" if single_u > 0.5 else f"2L ({int(t_um)} um)", CYAN if single_u > 0.5 else AMBER),
        ("STRAIN", f"{eps_pct:.2f}%", GREEN if eps_pct <= lim_pct else RED),
        ("IPC LIMIT", f"<= {lim_pct:.2f}%", GREEN),
        ("LIFE", fmt_cycles(cycles), GREEN if passed else (GOLD if ra_u > 0.5 else RED)),
    ]
    for i, (k, v, c) in enumerate(stats):
        ry = 1326 + i * 58
        d.text((718, ry), k, font=F(MONO_M, 17), fill=SLATE)
        d.text((838, ry), v, font=F(MONO_B, 20), fill=c)
        if i < len(stats) - 1:
            d.line((718, ry + 39, 996, ry + 39), fill=(26, 36, 54), width=1)

    # Hardware cursor clicking Step 1, Step 2, Step 3 cleanly below subtext in sync with VO!
    if tl < 11.5:
        cx, cy = step_centers[0]
        cp = math.exp(-((tl - 2.2) / 0.35) ** 2)
        draw_cursor(d, cx + 82, cy + 44, click_pulse=cp)
    elif tl < 23.5:
        u_m = smoothstep(11.8, 13.0, tl)
        cx = lerp(step_centers[0][0], step_centers[1][0], u_m)
        cy = lerp(step_centers[0][1], step_centers[1][1], u_m)
        cp = math.exp(-((tl - 13.2) / 0.35) ** 2)
        draw_cursor(d, cx + 82, cy + 44, click_pulse=cp)
    elif tl < 34.0:
        u_m = smoothstep(24.4, 25.6, tl)
        cx = lerp(step_centers[1][0], step_centers[2][0], u_m)
        cy = lerp(step_centers[1][1], step_centers[2][1], u_m)
        cp = math.exp(-((tl - 25.8) / 0.35) ** 2)
        draw_cursor(d, cx + 82, cy + 44, click_pulse=cp)

    if tl < 13.0:
        c1, c2 = "Step 1: Switch ED -> Rolled-Annealed (RA) copper foil", "Horizontal laminar grains raise ductility 3.5x -> 15x cycle life!"
    elif tl < 25.5:
        c1, c2 = "Step 2: 1-Layer adhesiveless 0.5 oz (18 um) on Neutral Axis", "Strain drops 3.3% -> 0.29% -> over 1,000,000 dynamic cycles!"
    else:
        c1, c2 = "Step 3: Relax R, stagger 2L traces, teardrops & via >= 1.27 mm", "IPC-2223E dynamic flex compliance locked in green!"
    im = draw_bottom_caption(im, c1, c2, accent=GREEN if passed else CYAN)
    return im


# ==============================================================================
# ACT 5: HERO RIGID-FLEX + IPC-2223 GOLDEN RULE CARD + BRANDED SONAR OUTRO
# ==============================================================================
def render_act5(t: float, s5_img: Image.Image) -> Image.Image:
    tl = t - T_A4_END  # 0 .. 19.40s
    # Last 3.20s (tl >= 16.20s): SMTInsider Branded Golden Sonar Pulse Outro!
    if tl >= 16.20:
        uo = clamp((tl - 16.20) / 3.20)
        fade = 1.0 - smoothstep(0.76, 1.0, uo)
        im = Image.new("RGB", (W, H), BG_DARK)
        arr = np.asarray(im, dtype=np.float32)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt((xx - W * 0.5) ** 2 + (yy - H * 0.46) ** 2)
        # Expanding golden sonar rings
        ring1 = np.exp(-((r - (80.0 + 460.0 * uo)) / 10.0) ** 2) * (1.0 - uo)
        ring2 = np.exp(-((r - (30.0 + 300.0 * uo)) / 7.0) ** 2) * (1.0 - uo * 0.8)
        glow = np.exp(-(r / 280.0) ** 2) * 0.42
        arr[:, :, 0] += (248.0 * (ring1 + 0.7 * ring2) + 80.0 * glow)
        arr[:, :, 1] += (196.0 * (ring1 + 0.7 * ring2) + 60.0 * glow)
        arr[:, :, 2] += (72.0 * (ring1 + 0.7 * ring2) + 32.0 * glow)
        arr *= fade
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(im)
        c_w = tuple(int(v * fade) for v in WHITE)
        c_g = tuple(int(v * fade) for v in GOLD)
        c_s = tuple(int(v * fade) for v in SLATE)
        draw_center_text(d, W // 2, 810, "SMTINSIDER", F(FONT_B, 86), c_g)
        draw_center_text(d, W // 2, 926, "HARDWARE ENGINEERING PHYSICS", F(MONO_B, 28), c_w)
        draw_center_text(d, W // 2, 984, "IPC-2223E · IPC-6013E · PCB DESIGN LAB", F(MONO_M, 22), c_s)
        return im

    # Hero Rigid-Flex Studio Plate with subtle luxury push-in zoom
    u_h = clamp(tl / 16.20)
    im = fit_cover(s5_img, W, H, zoom=1.02 + 0.06 * u_h, dy=15.0 * u_h)

    im = draw_header_bar(
        im,
        act_tag="ACT 05 · IPC-2223 CHECKLIST",
        title="THE DYNAMIC FLEX RULE",
        subtitle="Four non-negotiable numbers for 1,000,000-cycle reliability",
        accent=GOLD,
        progress=t / TOTAL_DUR,
    )

    # Floating Frosted-Glass IPC-2223 Golden Rule Card in upper dark studio space (y=325..915)
    im = draw_panel(im, (42, 325, W - 42, 915), fill=(10, 15, 24, 228), outline=(248, 196, 72, 225), radius=22, width=2)
    d = ImageDraw.Draw(im)
    d.text((74, 352), "IPC-2223E / IPC-6013E DYNAMIC FLEX CHECKLIST", font=F(MONO_B, 22), fill=GOLD)
    d.line((74, 392, W - 74, 392), fill=(52, 68, 96), width=2)

    rules = [
        ("01", "ROLLED-ANNEALED (RA) FOIL", "Horizontal laminar grains (Df=0.35) — never ED in dynamic bends", 0.4),
        ("02", "1-LAYER 0.5 oz (18 um) ADHESIVELESS", "Center copper dead-on the zero-strain Neutral Axis", 3.6),
        ("03", "BEND RATIO R/t >= 100x (STRAIN <=0.3%)", "1L: >=100x · 2L: >=150x · Rigid-Flex transition: >=2.54 mm", 7.2),
        ("04", "STAGGER 2L + TEARDROPS + VIA KEEPOUT", "No I-beam stacking; keep plated vias >=1.27 mm from bend", 10.6),
    ]
    for i, (num, head, desc, t_on) in enumerate(rules):
        ry = 418 + i * 118
        lit = smoothstep(t_on, t_on + 0.6, tl)
        bg_c = (18, 36, 30) if lit > 0.5 else (14, 20, 32)
        bd_c = GREEN if lit > 0.5 else (38, 52, 74)
        d.rounded_rectangle((72, ry, W - 72, ry + 100), radius=14, fill=bg_c, outline=bd_c, width=2)
        d.rounded_rectangle((88, ry + 18, 146, ry + 82), radius=10, fill=GOLD if lit > 0.5 else (34, 46, 68))
        draw_center_text(d, 117, ry + 34, num, F(MONO_B, 24), (10, 14, 20) if lit > 0.5 else SLATE)
        d.text((166, ry + 16), head, font=F(FONT_B, 25), fill=WHITE if lit > 0.5 else SLATE)
        d.text((166, ry + 54), desc, font=F(FONT_M, 20), fill=CYAN if lit > 0.5 else DIM)

    im = draw_bottom_caption(
        im,
        "RA foil · 0.5 oz on the Neutral Axis · R/t >= 100x · Vias out",
        "Save this checklist before your next hinge goes to prototype!",
        accent=GOLD,
    )
    return im


# ==============================================================================
# BROADCAST AUDIO MIXER: VOICE-00 + CINEMATIC UNDERSCORE + TACTILE SFX + EBU R128
# ==============================================================================
def build_audio_master(out_wav: Path):
    sr = 48000
    n_tot = int(round(TOTAL_DUR * sr))
    mix_L = np.zeros(n_tot, dtype=np.float64)
    mix_R = np.zeros(n_tot, dtype=np.float64)
    vo_env = np.zeros(n_tot, dtype=np.float64)

    # 1) Load & resample all 5 voice-00 stems cleanly to 48 kHz
    for fname, t0 in VO_STEMS:
        p = AUDIO_DIR / fname
        with wave.open(str(p), "rb") as w:
            fs, nf = w.getframerate(), w.getnframes()
            raw = np.frombuffer(w.readframes(nf), dtype=np.int16).astype(np.float64) / 32768.0
        if fs != sr:
            n_new = int(round(len(raw) * sr / fs))
            raw = np.interp(np.linspace(0, len(raw) - 1, n_new), np.arange(len(raw)), raw)
        # Subtle broadcast presence normalization per stem
        rms = math.sqrt(float(np.mean(raw * raw)) + 1e-12)
        raw = raw * (0.19 / rms)
        i0 = int(round(t0 * sr))
        i1 = min(n_tot, i0 + len(raw))
        seg = raw[: i1 - i0]
        mix_L[i0:i1] += seg
        mix_R[i0:i1] += seg
        vo_env[i0:i1] = np.maximum(vo_env[i0:i1], np.abs(seg))

    # Smooth ducking envelope (duck music cleanly -8 dB under speech!)
    win = int(0.18 * sr)
    ker = np.ones(win, dtype=np.float64) / win
    duck = np.clip(np.convolve(vo_env, ker, mode="same") * 8.0, 0.0, 1.0)

    # 2) Subtle Modern Cleanroom Hardware Ambient Score (D-minor -> D-major resolve in Act 4/5!)
    t_arr = np.arange(n_tot, dtype=np.float64) / sr
    # Warm sub-bass + delicate filtered arpeggio pulse (subtle, never competes with voice-00!)
    f_root = np.where(t_arr < T_A3_END, 73.42, 73.42)  # D2
    f_5th  = np.where(t_arr < T_A3_END, 110.00, 110.00)  # A2
    f_3rd  = np.where(t_arr < T_A3_END, 174.61, 185.00)  # F3 minor (Acts 1-3) -> F#3 bright major (Acts 4-5!)
    pad = (
        0.55 * np.sin(2.0 * np.pi * f_root * t_arr)
        + 0.30 * np.sin(2.0 * np.pi * f_5th * t_arr + 0.4)
        + 0.18 * np.sin(2.0 * np.pi * f_3rd * t_arr) * (0.55 + 0.45 * np.sin(2.0 * np.pi * 0.25 * t_arr))
    )
    # Soft rhythmic precision lab pulse (120 BPM subtle tick)
    beat = np.exp(-((t_arr % 0.5) / 0.035)) * np.sin(2.0 * np.pi * 440.0 * t_arr) * 0.08
    fade_io = np.clip(t_arr / 1.5, 0.0, 1.0) * np.clip((TOTAL_DUR - t_arr) / 2.2, 0.0, 1.0)
    mus_gain = (0.048 - 0.026 * duck) * fade_io
    mix_L += (pad * 0.95 + beat) * mus_gain
    mix_R += (pad * 1.05 - beat * 0.85) * mus_gain

    # 3) Tactile Mechanical SFX synced to every interactive click, snap & sonar!
    def add_sfx(t_s: float, kind: str):
        i0 = int(round(t_s * sr))
        if kind == "click":
            dur = int(0.055 * sr)
            ts = np.arange(dur) / sr
            sig = np.exp(-ts / 0.009) * (0.7 * np.sin(2 * np.pi * 1650 * ts) + 0.4 * np.sin(2 * np.pi * 3200 * ts)) * 0.20
        elif kind == "snap":
            dur = int(0.28 * sr)
            ts = np.arange(dur) / sr
            rng = np.random.default_rng(4180)
            sig = (np.exp(-ts / 0.014) * rng.normal(0, 1.0, dur) * 0.55 +
                   np.exp(-ts / 0.085) * np.sin(2 * np.pi * 190 * ts) * 0.65) * 0.28
        elif kind == "pass":
            dur = int(0.45 * sr)
            ts = np.arange(dur) / sr
            sig = np.exp(-ts / 0.16) * (0.5 * np.sin(2 * np.pi * 587.33 * ts) + 0.45 * np.sin(2 * np.pi * 880.0 * ts)) * 0.16
        elif kind == "sonar":
            dur = int(1.60 * sr)
            ts = np.arange(dur) / sr
            sig = np.exp(-ts / 0.55) * (0.65 * np.sin(2 * np.pi * 587.33 * ts) + 0.35 * np.sin(2 * np.pi * 1174.66 * ts)) * 0.18
        else:
            return
        i1 = min(n_tot, i0 + len(sig))
        mix_L[i0:i1] += sig[: i1 - i0]
        mix_R[i0:i1] += sig[: i1 - i0]

    add_sfx(13.60, "snap")                  # Act 1 Open-Circuit Snap @ 4,180!
    add_sfx(T_A1_END + 2.00, "click")       # Act 2 Slider grab
    add_sfx(T_A1_END + 32.00, "snap")       # Act 2 ED fatigue crack onset
    add_sfx(T_A2_END + 1.50, "click")       # Act 3 Trap 1 (2 oz)
    add_sfx(T_A2_END + 15.20, "click")      # Act 3 Trap 2 (I-beam)
    add_sfx(T_A2_END + 26.20, "click")      # Act 3 Trap 3 (Via in bend)
    add_sfx(T_A3_END + 2.20, "click")       # Act 4 Step 1 (ED->RA)
    add_sfx(T_A3_END + 13.20, "click")      # Act 4 Step 2 (1L 0.5oz NA)
    add_sfx(T_A3_END + 14.20, "pass")       # Act 4 >1M cycles chime
    add_sfx(T_A3_END + 25.80, "click")      # Act 4 Step 3 (Relax R + Keepout)
    add_sfx(T_A4_END + 16.25, "sonar")      # Act 5 SMTInsider Golden Sonar!

    # Write clean 16-bit PCM pre-master WAV -> normalize to broadcast EBU R128 (-14.0 LUFS / TP -2.0 dBFS)!
    raw_wav = BUILD_DIR / "audio_raw.wav"
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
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

    # 2-pass exact EBU R128 loudness normalization (-14.0 LUFS, TP -2.0 dBFS) via ffmpeg loudnorm
    p1 = subprocess.run(
        [FFMPEG_BIN, "-hide_banner", "-y", "-i", str(raw_wav),
         "-af", "loudnorm=I=-14.0:TP=-2.0:LRA=7.0:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    import json, re
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.S)
    j = json.loads(m.group(0))
    af = (f"loudnorm=I=-14.0:TP=-2.0:LRA=7.0:linear=true"
          f":measured_I={j['input_i']}:measured_LRA={j['input_lra']}"
          f":measured_TP={j['input_tp']}:measured_thresh={j['input_thresh']}"
          f":offset={j['target_offset']}")
    subprocess.run(
        [FFMPEG_BIN, "-hide_banner", "-y", "-i", str(raw_wav), "-af", af, "-ar", "48000", "-c:a", "pcm_s16le", str(out_wav)],
        capture_output=True, check=True,
    )


# ==============================================================================
# MULTIPROCESSING RENDER ENGINE & PREVIEW CONTACT SHEETS
# ==============================================================================
_G = {}


def _init_worker():
    s1 = Image.open(SCENE_DIR / "rf_s1_rigidflex_hinge.png").convert("RGB")
    ed = Image.open(SCENE_DIR / "rf_s4_sem_ed_cracked.png").convert("RGB")
    ra = Image.open(SCENE_DIR / "rf_s4_sem_ra_intact.png").convert("RGB")
    s5 = Image.open(SCENE_DIR / "rf_s5_hero_rigidflex.png").convert("RGB")
    _G["s1"] = s1
    _G["ed"] = ed
    _G["ra"] = ra
    _G["s5"] = s5
    _G["sim"] = PBRFlexBeamChamber(ed, ra)


def render_frame_at_time(t: float) -> Image.Image:
    if t < T_A1_END:
        return render_act1(t, _G["s1"])
    elif t < T_A2_END:
        return render_act2(t, _G["sim"])
    elif t < T_A3_END:
        return render_act3(t, _G["sim"])
    elif t < T_A4_END:
        return render_act4(t, _G["sim"], _G["ed"], _G["ra"])
    else:
        return render_act5(t, _G["s5"])


def _render_chunk(args):
    f0, f1 = args
    out_bytes = bytearray()
    for fi in range(f0, f1):
        im = render_frame_at_time(fi / FPS)
        out_bytes.extend(im.tobytes())
    return f0, bytes(out_bytes)


def run_preview():
    _init_worker()
    out_dir = Path("/tmp/rf_preview")
    out_dir.mkdir(parents=True, exist_ok=True)
    # 16 surgical keyframes spanning all 5 acts & every interactive click!
    times = [
        4.0, 11.5, 16.5,          # Act 1: Flexing -> Crack Onset -> Open-Circuit Snap @ 4,180
        31.0, 42.0, 62.5,         # Act 2: Slider sweep -> Full strain map -> ED Crack @ apex
        77.5, 92.5, 104.5,        # Act 3: Trap 1 (2 oz) -> Trap 2 (I-Beam) -> Trap 3 (Via knife-edge)
        116.5, 128.5, 142.5,      # Act 4A: Step 1 (RA) -> Step 2 (1L 0.5oz NA) -> Step 3 (Relax R=5mm)
        155.5, 160.5,             # Act 4B: 2000x ED vs RA Optical Split-Caliper left & right!
        174.5, 181.2,             # Act 5: Hero Rigid-Flex Rule Card -> Golden Sonar Outro!
    ]
    t0 = time.time()
    frames = [render_frame_at_time(ts) for ts in times]
    dt = time.time() - t0

    # Save 2 crisp 4x2 contact sheets (sheet_rf_part1.jpg, sheet_rf_part2.jpg)
    tw, th = 360, 640
    for si in range(2):
        sheet = Image.new("RGB", (tw * 4, th * 2), (8, 10, 14))
        for j in range(8):
            idx = si * 8 + j
            thumb = frames[idx].resize((tw, th), Image.Resampling.LANCZOS)
            d = ImageDraw.Draw(thumb)
            d.rectangle((0, 0, 125, 32), fill=(0, 0, 0))
            d.text((8, 6), f"t={times[idx]:5.1f}s", font=F(MONO_B, 18), fill=GOLD)
            sheet.paste(thumb, ((j % 4) * tw, (j // 4) * th))
        sheet.save(out_dir / f"sheet_rf_part{si + 1}.jpg", quality=92)
    print(f"Preview complete: 16 keyframes in {dt:.2f}s ({16.0/dt:.2f} fps single-core) -> /tmp/rf_preview/sheet_rf_part1.jpg & part2.jpg")


def run_full_render():
    t0 = time.time()
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    master_wav = BUILD_DIR / "audio_master_r128.wav"
    print("[1/3] Mixing broadcast audio (voice-00 + underscore + SFX + EBU R128 -14 LUFS)...")
    build_audio_master(master_wav)

    print(f"[2/3] Rendering {TOTAL_FRAMES} frames (1080x1920 @ {FPS}fps) via multiprocessing -> {OUT_MP4.name}...")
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
            if done % 450 == 0 or done == TOTAL_FRAMES:
                el = time.time() - t0
                print(f"   {done:4d}/{TOTAL_FRAMES} frames ({100.0*done/TOTAL_FRAMES:5.1f}%) · {done/el:4.2f} fps · {el:5.1f}s")
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg exited with code {rc}")
    el = time.time() - t0
    sz_mb = OUT_MP4.stat().st_size / (1024 * 1024)
    print(f"[3/3] DONE! {OUT_MP4} ({sz_mb:.2f} MB) in {el:.1f}s ({TOTAL_FRAMES/el:.2f} fps effective)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true", help="Render 16 preview keyframes into /tmp/rf_preview/")
    args = ap.parse_args()
    if args.preview:
        run_preview()
    else:
        run_full_render()
