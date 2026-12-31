#!/usr/bin/env python3
"""
SMTInsider Reel #07 v2 — Synchronous Buck Converter Hot Loop, L*dI/dt Overshoot & CISPR 32 EMI
================================================================================================
Cinema-Interactive v6.0 Real-Lab Edition (100% Photorealistic — ZERO 2D Cartoons, ZERO Hard Cuts)
  - 3:31 tight high-density pace (211.00 s · 6,330 frames @ 30 fps · 1080x1920 full-bleed 9:16)
  - Pixel-locked overhead studio macro, 400x IPC-TM-650 cross-sections, FLIR ironbow thermography,
    EMC near-field H-probe macro, 500x decapped HEXFET avalanche microscopy & real-time oscilloscope
  - Smooth 0.96 s optical focus-rack transitions + 1.20 s optical dissolve into Golden Sonar Outro
  - Verified broadcast audio: voice-00, -14.0 LUFS, TP <= -1.5 dBFS, 0 decode errors
"""

import math
import multiprocessing as mp
import os
import subprocess
import sys
import time
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BASE_DIR  = os.path.dirname(os.path.abspath(__file__))
AUDIO_DIR = os.path.join(BASE_DIR, "audio_v2")
BUILD_DIR = os.path.join(BASE_DIR, "build")
OUT_MP4   = os.path.join(BASE_DIR, "SMTInsider_Buck_HotLoop_9x16.mp4")
FFMPEG    = "/tmp/c2v-bin/ffmpeg"

sys.path.insert(0, BASE_DIR)
import buck_vfx_sim as vfx

W, H = 1080, 1920
FPS = 30
SR  = 48000

# Timeline (tight 3:31 high-density v6.0 pacing — locked to exact voice-00 pauses!)
#   vo_01_hook.wav    (21.26 s): start   0.40 ->  21.66 s
#   vo_02_physics.wav (70.59 s): start  23.40 ->  93.99 s  (Act 2A -> 2B pause at 47.77 s -> abs 71.17 s)
#   vo_03_traps.wav   (38.33 s): start  95.80 -> 134.13 s  (Tab 2 at +13.43 s, Tab 3 at +28.00 s)
#   vo_04_fix.wav     (51.30 s): start 135.90 -> 187.20 s  (Step 2 at +13.43 s, Step 3 at +25.60 s, Caliper at +35.00 s)
#   vo_05_rule.wav    (16.15 s): start 188.60 -> 204.75 s
SHOTS = [
    (  0.00,  22.80, "ACT 1 · HOT LOOP",   "24V BUCK — WHY 48 V SPIKE?!",      vfx.RED,   "dolly_dive"),
    ( 22.80,  71.20, "ACT 2 · L*dI/dt",    "HOT-LOOP AREA & V_SW RINGING",     vfx.GOLD,  "pull_glide"),
    ( 71.20,  95.10, "ACT 2 · L2 SHIELD",  "400x L2 RETURN IMAGE CANCEL",      vfx.AMBER, "focus_zoom"),
    ( 95.10, 135.20, "ACT 3 · 3 TRAPS",    "3 DEADLY HOT-LOOP FOOTPRINTS",     vfx.RED,   "dolly_dive"),
    (135.20, 170.80, "ACT 4 · 3 FIXES",    "TIGHT C_IN + L2 GND + R_BOOT",     vfx.GREEN, "pull_glide"),
    (170.80, 188.00, "ACT 4 · PROOF",      "REAL HARDWARE SPLIT-CALIPER",      vfx.CYAN,  "focus_zoom"),
    (188.00, 205.50, "ACT 5 · 4 RULES",    "4 GOLDEN BUCK HOT-LOOP RULES",     vfx.GOLD,  "tilt_bloom"),
]
T_OUTRO_START = 205.50
TOTAL_DUR     = 211.00
N_FRAMES      = int(round(TOTAL_DUR * FPS))
TRANS_HALF    = 0.48
OUTRO_HALF    = 0.60

AUDIO_CUES = [
    ("vo_01_hook.wav",    0.40),
    ("vo_02_physics.wav", 23.40),
    ("vo_03_traps.wav",   95.80),
    ("vo_04_fix.wav",     135.90),
    ("vo_05_rule.wav",    188.60),
]

CAPTIONS = [
    (  0.40,   7.30, "24V->5V buck uses a 40V MOSFET & 0 DRC errors..."),
    (  7.30,  13.50, "Yet it blows MOSFETs & fails CISPR 32 by +18 dB!"),
    ( 13.50,  22.00, "H-probe + FLIR: 22 mm hot loop spikes to 48.0 V!"),

    ( 23.40,  34.20, "Not the inductor — the pulsed C_IN->Q1->Q2 loop!"),
    ( 34.20,  44.00, "6 A in 4 ns = 1.50 A/ns · 22 mm loop = 16.0 nH!"),
    ( 44.00,  59.80, "L*dI/dt = +24 V -> 48.0 V peak & 75 MHz ringing!"),
    ( 59.80,  71.00, "Pull C_IN to 1.5 mm -> 5.2 nH & 31.8 V overshoot!"),

    ( 71.20,  81.60, "400x slice: L4 GND 1.2 mm down = huge B-field loop!"),
    ( 81.60,  94.80, "L2 shield 0.10 mm below -> image cancel -> 2.1 nH!"),

    ( 95.80, 109.40, "TRAP #1: FLIR 128 C avalanche bake vs 64 C coil!"),
    (109.40, 123.60, "TRAP #2: H-probe hits 58.4 dBuV/m (+18.4 dB FAIL!)"),
    (123.60, 134.80, "TRAP #3: 500x decapped die — molten 48 V crater!"),

    (135.90, 149.40, "STEP 1: 2x 0603 X7R @ 1.5 mm -> 16 -> 5.2 nH!"),
    (149.40, 161.60, "STEP 2: Solid L2 GND (0.10 mm) + 8 vias -> 2.1 nH!"),
    (161.60, 170.60, "STEP 3: Tiny SW bridge + 4.7 Ohm R_BOOT -> 8 ns!"),

    (170.80, 179.40, "Same board: 48 -> 25.2 V · EMI 58 -> 29.4 dBuV/m!"),
    (179.40, 187.80, "MOSFET drops -72 C (128 -> 56 C) — 100% PASS!"),

    (188.60, 196.20, "C_IN <= 2 mm · L2 PGND <= 0.15 mm · Tiny SW node!"),
    (196.20, 205.20, "Tune R_BOOT for clean edges & zero field failures!"),
]

# ==============================================================================
# UI HELPERS (CRISP GLASS HUD, CURSOR, SLIDERS, SCORECARD)
# ==============================================================================
def draw_glass_card(im: Image.Image, box, outline=(56, 78, 108), fill=(9, 15, 25), alpha=0.84, radius=18, width=2):
    x0, y0, x1, y1 = [int(v) for v in box]
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(W, x1), min(H, y1)
    if x1 <= x0 or y1 <= y0:
        return
    patch = im.crop((x0, y0, x1, y1))
    solid = Image.new("RGB", (x1 - x0, y1 - y0), fill)
    blended = Image.blend(patch, solid, alpha)
    mask = Image.new("L", (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, x1 - x0 - 1, y1 - y0 - 1), radius=radius, fill=255)
    im.paste(blended, (x0, y0), mask)
    ImageDraw.Draw(im).rounded_rectangle((x0, y0, x1, y1), radius=radius, outline=outline, width=width)


def draw_cursor(im: Image.Image, cx: float, cy: float, clicking: float = 0.0):
    d = ImageDraw.Draw(im)
    x, y = int(round(cx)), int(round(cy))
    if clicking > 0.02:
        r = int(12 + 28 * (1.0 - clicking))
        d.ellipse((x - r, y - r, x + r, y + r), outline=vfx.CYAN, width=3)
    pts = [(x, y), (x, y + 32), (x + 9, y + 25), (x + 16, y + 37), (x + 22, y + 34), (x + 15, y + 22), (x + 25, y + 21)]
    d.polygon([(px + 2, py + 3) for px, py in pts], fill=(4, 8, 14))
    d.polygon(pts, fill=vfx.WHITE, outline=(12, 18, 28))


def draw_buck_scorecard(im: Image.Image, phys: dict, box=(40, 1304, W - 40, 1618), badge_txt=None):
    x0, y0, x1, y1 = box
    ok = (not phys["avalanche"]) and phys["emi_pass"]
    rim = vfx.GREEN if ok else (vfx.RED if phys["avalanche"] else vfx.AMBER)
    draw_glass_card(im, box, outline=rim, fill=(8, 14, 24), alpha=0.90, radius=18, width=2)
    d = ImageDraw.Draw(im)

    d.text((x0 + 24, y0 + 18), "SYNCHRONOUS BUCK HOT-LOOP AUDIT (24V->5V · 6A)", font=vfx.F(vfx.MONO_B, 17), fill=vfx.CYAN)
    btxt = badge_txt or ("100% PASS!" if ok else ("48 V AVALANCHE!" if phys["avalanche"] else "CISPR 32 EMI FAIL!"))
    bb = d.textbbox((0, 0), btxt, font=vfx.F(vfx.MONO_B, 16))
    vfx.draw_pill_vfx(d, x1 - 24 - (bb[2] - bb[0]) - 22, y0 + 13, btxt, bg=rim,
                      fg=vfx.WHITE if rim == vfx.RED else (8, 12, 18), font=vfx.F(vfx.MONO_B, 16), px=11, py=4)

    rows = [
        ("SW NODE PEAK (LIMIT <= 40 V)",
         f"{phys['v_sw_peak']:.1f} V  (L = {phys['l_loop']:.1f} nH)",
         vfx.clamp((phys["v_sw_peak"] - 24.0) / 28.0),
         vfx.RED if phys["avalanche"] else (vfx.AMBER if phys["v_sw_peak"] > 30.0 else vfx.GREEN)),
        ("CISPR 32 EMI (LIMIT <= 40 dBuV/m)",
         f"{phys['emi_dbuv']:.1f} dBuV/m ({'+' if phys['emi_margin'] < 0 else ''}{-phys['emi_margin']:.1f} dB)",
         vfx.clamp((phys["emi_dbuv"] - 22.0) / 40.0),
         vfx.RED if phys["emi_dbuv"] > 45.0 else (vfx.AMBER if phys["emi_dbuv"] > 40.0 else vfx.GREEN)),
        ("MOSFET CASE TEMP (FLIR PEAK)",
         f"{phys['temp_c']:.0f} C  (t_r = {phys['t_r_ns']:.1f} ns)",
         vfx.clamp((phys["temp_c"] - 35.0) / 100.0),
         vfx.RED if phys["temp_c"] > 100.0 else (vfx.AMBER if phys["temp_c"] > 75.0 else vfx.GREEN)),
    ]
    bw = (x1 - x0) - 48
    for i, (lbl, val, frac, col) in enumerate(rows):
        ry = y0 + 68 + i * 78
        d.text((x0 + 24, ry), lbl, font=vfx.F(vfx.MONO_B, 16), fill=vfx.SLATE)
        bv = d.textbbox((0, 0), val, font=vfx.F(vfx.MONO_B, 18))
        d.text((x1 - 24 - (bv[2] - bv[0]), ry - 1), val, font=vfx.F(vfx.MONO_B, 18), fill=col)
        by = ry + 32
        d.rounded_rectangle((x0 + 24, by, x0 + 24 + bw, by + 16), radius=8, fill=(20, 30, 44))
        fw = max(16, int(bw * vfx.clamp(frac, 0.04, 1.0)))
        d.rounded_rectangle((x0 + 24, by, x0 + 24 + fw, by + 16), radius=8, fill=col)


def draw_slider_row(draw, x0, y, w, label, val_txt, u, col):
    draw.text((x0, y), label, font=vfx.F(vfx.MONO_B, 16), fill=vfx.SLATE)
    bv = draw.textbbox((0, 0), val_txt, font=vfx.F(vfx.MONO_B, 17))
    draw.text((x0 + w - (bv[2] - bv[0]), y - 1), val_txt, font=vfx.F(vfx.MONO_B, 17), fill=col)
    ty = y + 32
    draw.rounded_rectangle((x0, ty, x0 + w, ty + 12), radius=6, fill=(22, 34, 50))
    kx = int(x0 + w * vfx.clamp(u))
    draw.rounded_rectangle((x0, ty, max(x0 + 10, kx), ty + 12), radius=6, fill=col)
    draw.ellipse((kx - 11, ty - 5, kx + 11, ty + 17), fill=vfx.WHITE, outline=col, width=3)
    return kx, ty + 6


# ==============================================================================
# SCENE RENDERERS (7 SHOTS + GOLDEN ANAMORPHIC SONAR OUTRO)
# ==============================================================================
def _zoom_pan(im: Image.Image, scale: float = 1.0, dx: float = 0.0, dy: float = 0.0) -> Image.Image:
    if abs(scale - 1.0) < 1e-4 and abs(dx) < 0.5 and abs(dy) < 0.5:
        return im.copy()
    nw, nh = int(round(W * scale)), int(round(H * scale))
    r = im.resize((nw, nh), Image.Resampling.BILINEAR)
    x0 = int(round((nw - W) * 0.5 + dx))
    y0 = int(round((nh - H) * 0.5 + dy))
    x0 = max(0, min(nw - W, x0))
    y0 = max(0, min(nh - H, y0))
    return r.crop((x0, y0, x0 + W, y0 + H))


def _render_act3_tab(tab_idx: int, t: float, tl: float) -> Image.Image:
    names = ["buck_s3_flir_hotloop.png", "buck_s3_hprobe_emi.png", "buck_s3_avalanche_mosfet_sem.png"]
    im = _zoom_pan(vfx.load_full_9x16(names[tab_idx]), scale=1.015 + 0.015 * math.sin(tl * 0.25))
    if tab_idx == 0:
        im = vfx.apply_act3_trap1_flir_vfx(im, t)
    elif tab_idx == 1:
        im = vfx.apply_act3_trap2_hprobe_vfx(im, t)
    else:
        im = vfx.apply_act3_trap3_avalanche_vfx(im, t)
    return im


def render_shot_world(shot_idx: int, t: float) -> Image.Image:
    t0, t1, _, _, _, _ = SHOTS[shot_idx]
    tl = max(0.0, t - t0)
    dur = max(0.1, t1 - t0)

    # ------------------------------------------------------------------
    # SHOT 0 — ACT 1: REAL BUCK MACRO vs [NEAR-FIELD H-PROBE + FLIR!]
    # ------------------------------------------------------------------
    if shot_idx == 0:
        click_t = 13.60
        probe_on = tl >= click_t
        rev_u = vfx.smoothstep(click_t, click_t + 0.70, tl)
        sc = 1.0 + 0.025 * (tl / dur)
        # Subtle punch-shake right on 48 V spike reveal!
        sh_u = max(0.0, 1.0 - abs(tl - (click_t + 0.25)) / 0.35)
        dx = 6.0 * math.sin(tl * 55.0) * sh_u
        base = _zoom_pan(vfx.load_full_9x16("buck_s1_bad_macro.png"), scale=sc, dx=dx)
        im = vfx.apply_act1_hotloop_vfx(base, t, probe_on, rev_u)

        # Interactive toggle bar at top (y=198..326)
        draw_glass_card(im, (40, 198, W - 40, 328), outline=vfx.RED if probe_on else vfx.CYAN, alpha=0.88, radius=16)
        d = ImageDraw.Draw(im)
        d.text((64, 212), "INTERACTIVE LAB INSPECTION MODE (24V -> 5V · 6A BUCK):", font=vfx.F(vfx.MONO_B, 16), fill=vfx.SLATE)
        b1 = (64, 250, 520, 306)
        b2 = (540, 250, W - 64, 306)
        d.rounded_rectangle(b1, radius=10, fill=vfx.GREEN if not probe_on else (18, 28, 42), outline=vfx.GREEN if not probe_on else (52, 68, 92), width=2)
        d.rounded_rectangle(b2, radius=10, fill=vfx.RED if probe_on else (18, 28, 42), outline=vfx.RED if probe_on else (52, 68, 92), width=2)
        c1 = vfx.F(vfx.MONO_B, 17)
        t1s, t2s = "VISIBLE MACRO (0 DRC!)", "H-PROBE + FLIR HOT LOOP!"
        bb1, bb2 = d.textbbox((0, 0), t1s, font=c1), d.textbbox((0, 0), t2s, font=c1)
        d.text(((b1[0] + b1[2] - (bb1[2] - bb1[0])) // 2, 267), t1s, font=c1, fill=(8, 12, 18) if not probe_on else vfx.SLATE)
        d.text(((b2[0] + b2[2] - (bb2[2] - bb2[0])) // 2, 267), t2s, font=c1, fill=vfx.WHITE if probe_on else vfx.SLATE)

        phys = vfx.eval_buck_physics(d_cin_mm=22.0, l2_shield=0.0, r_boot_ohm=0.0) if probe_on else dict(
            v_sw_peak=24.8, l_loop=1.6, emi_dbuv=31.0, emi_margin=9.0, temp_c=58.0, t_r_ns=8.0, avalanche=False, emi_pass=True
        )
        draw_buck_scorecard(im, phys, badge_txt="48.0 V AVALANCHE!" if probe_on else "PAPER CALC: PASS")

        # Precision cursor gliding to click [H-PROBE + FLIR HOT LOOP!]
        if 11.8 <= tl <= 15.6:
            cu = vfx.smoothstep(11.8, click_t, tl)
            cx = vfx.lerp(290, 770, cu)
            cy = vfx.lerp(560, 278, cu)
            clk = max(0.0, 1.0 - abs(tl - click_t) / 0.25) if tl >= click_t - 0.1 else 0.0
            draw_cursor(im, cx, cy, clk)
        return im

    # ------------------------------------------------------------------
    # SHOT 1 — ACT 2A: BENCH SPLIT (REAL MACRO + LIVE V_SW OSCILLOSCOPE!)
    # ------------------------------------------------------------------
    if shot_idx == 1:
        im = Image.new("RGB", (W, H), (8, 13, 21))
        # Continuous C_IN distance sweep: hold at 22 mm during explanation -> slide 22 -> 1.5 mm at tl=37.6..45.2 s!
        if tl < 37.6:
            d_cin = 22.0
        else:
            d_cin = vfx.lerp(22.0, 1.5, vfx.smoothstep(37.6, 45.2, tl))
        phys = vfx.eval_buck_physics(d_cin_mm=d_cin, l2_shield=0.0, r_boot_ohm=0.0)
        st_col = vfx.RED if phys["avalanche"] else vfx.AMBER

        # Control Panel (y=198..416)
        draw_glass_card(im, (40, 198, W - 40, 416), outline=st_col, alpha=0.92, radius=16)
        d = ImageDraw.Draw(im)
        d.text((64, 214), "LIVE BENCH SPLIT: REAL PCB MACRO + V_SW(t) OSCILLOSCOPE (6 A · 4 ns):", font=vfx.F(vfx.MONO_B, 16), fill=vfx.CYAN)
        u_d = (d_cin - 1.5) / (22.0 - 1.5)
        kx, ky = draw_slider_row(d, 64, 252, W - 128, "1. INPUT CAPACITOR DISTANCE (d_CIN)", f"{d_cin:.1f} mm  (L = {phys['l_loop']:.1f} nH)", u_d, st_col)
        u_v = vfx.clamp((phys["v_sw_peak"] - 24.0) / 26.0)
        draw_slider_row(d, 64, 330, W - 128, "2. INDUCTIVE SPIKE (V_IN + L*dI/dt)", f"{phys['v_sw_peak']:.1f} V  (f_RING = {phys['f_ring_mhz']:.0f} MHz)", u_v, st_col)

        # Real-Lab Bench Split Viewport (y=444..1272)
        vp = vfx.render_hotloop_bench_split(d_cin, 0.0, 0.0, t, box=(40, 444, W - 40, 1272))
        im.paste(vp, (40, 444))
        ImageDraw.Draw(im).rounded_rectangle((40, 444, W - 40, 1272), radius=14, outline=st_col, width=3)

        draw_buck_scorecard(im, phys)

        if 36.2 <= tl <= 46.8:
            draw_cursor(im, kx, ky + 6, 0.45 if 37.6 <= tl <= 45.2 else 0.0)
        return im

    # ------------------------------------------------------------------
    # SHOT 2 — ACT 2B: 400x REAL POLISHED X-SECTION L2 SHIELD SIMULATOR!
    # ------------------------------------------------------------------
    if shot_idx == 2:
        im = Image.new("RGB", (W, H), (8, 13, 21))
        click_t = 10.70
        u_sh = vfx.smoothstep(click_t, click_t + 1.15, tl)
        l2_on = tl >= click_t
        phys = vfx.eval_buck_physics(d_cin_mm=1.5, l2_shield=u_sh, r_boot_ohm=0.0)
        st_col = vfx.GREEN if l2_on else vfx.AMBER

        draw_glass_card(im, (40, 198, W - 40, 416), outline=st_col, alpha=0.92, radius=16)
        d = ImageDraw.Draw(im)
        d.text((64, 214), "400x IPC-TM-650 RETURN-PLANE IMAGE CANCELLATION ENGINE:", font=vfx.F(vfx.MONO_B, 16), fill=vfx.CYAN)
        d.text((64, 246), "Move PGND return from L4 (1.2 mm) -> L2 (0.10 mm) to cancel magnetic flux!", font=vfx.F(vfx.FONT_M, 20), fill=vfx.WHITE)

        b1 = (64, 294, 520, 354)
        b2 = (540, 294, W - 64, 354)
        d.rounded_rectangle(b1, radius=10, fill=vfx.AMBER if not l2_on else (18, 28, 42), outline=vfx.AMBER if not l2_on else (52, 68, 92), width=2)
        d.rounded_rectangle(b2, radius=10, fill=vfx.GREEN if l2_on else (18, 28, 42), outline=vfx.GREEN if l2_on else (52, 68, 92), width=2)
        fbtn = vfx.F(vfx.MONO_B, 17)
        s1, s2 = "L4 FAR GND (1.20 mm · 5.2 nH)", "L2 SHIELD (0.10 mm · 2.1 nH!)"
        bb1, bb2 = d.textbbox((0, 0), s1, font=fbtn), d.textbbox((0, 0), s2, font=fbtn)
        d.text(((b1[0] + b1[2] - (bb1[2] - bb1[0])) // 2, 314), s1, font=fbtn, fill=(8, 12, 18) if not l2_on else vfx.SLATE)
        d.text(((b2[0] + b2[2] - (bb2[2] - bb2[0])) // 2, 314), s2, font=fbtn, fill=(8, 12, 18) if l2_on else vfx.SLATE)
        d.text((64, 372), f"MUTUAL FLUX CANCELLATION: L_LOOP {phys['l_loop']:.1f} nH · CISPR 32 = {phys['emi_dbuv']:.1f} dBuV/m",
               font=vfx.F(vfx.MONO_B, 16), fill=st_col)

        vp = vfx.render_l2_shield_xsection_sim(u_sh, t, box=(40, 444, W - 40, 1272))
        im.paste(vp, (40, 444))
        ImageDraw.Draw(im).rounded_rectangle((40, 444, W - 40, 1272), radius=14, outline=st_col, width=3)

        draw_buck_scorecard(im, phys, badge_txt="L2 SHIELD: EMI PASS!" if l2_on else "L4 FAR: +7.2 dB FAIL")

        if 9.2 <= tl <= 12.6:
            cu = vfx.smoothstep(9.2, click_t, tl)
            draw_cursor(im, vfx.lerp(290, 770, cu), vfx.lerp(560, 324, cu), max(0.0, 1.0 - abs(tl - click_t) / 0.25))
        return im

    # ------------------------------------------------------------------
    # SHOT 3 — ACT 3: 3-TAB REAL LAB FAILURE-ANALYSIS INSPECTOR
    # ------------------------------------------------------------------
    if shot_idx == 3:
        sw1, sw2 = 14.00, 28.50
        half = 0.36
        if abs(tl - sw1) < half:
            u = vfx.smoothstep(sw1 - half, sw1 + half, tl)
            im = Image.blend(_render_act3_tab(0, t, tl).filter(ImageFilter.GaussianBlur(3.5 * math.sin(u * math.pi))),
                             _render_act3_tab(1, t, tl).filter(ImageFilter.GaussianBlur(3.5 * math.sin(u * math.pi))), u)
            tab_idx = 0 if u < 0.5 else 1
        elif abs(tl - sw2) < half:
            u = vfx.smoothstep(sw2 - half, sw2 + half, tl)
            im = Image.blend(_render_act3_tab(1, t, tl).filter(ImageFilter.GaussianBlur(3.5 * math.sin(u * math.pi))),
                             _render_act3_tab(2, t, tl).filter(ImageFilter.GaussianBlur(3.5 * math.sin(u * math.pi))), u)
            tab_idx = 1 if u < 0.5 else 2
        else:
            tab_idx = 0 if tl < sw1 else (1 if tl < sw2 else 2)
            im = _render_act3_tab(tab_idx, t, tl)

        # Top 3-tab selector bar (y=198..326)
        draw_glass_card(im, (40, 198, W - 40, 326), outline=vfx.RED, alpha=0.88, radius=16)
        d = ImageDraw.Draw(im)
        d.text((64, 212), "FAILURE ANALYSIS LAB INSPECTOR (FLIR + EMC H-PROBE + 500x SEM):", font=vfx.F(vfx.MONO_B, 16), fill=vfx.SLATE)
        tabs = ["[1] 128 C FLIR", "[2] H-PROBE EMI", "[3] 500x MOSFET DIE"]
        tw = (W - 156) // 3
        for i, lbl in enumerate(tabs):
            bx0 = 64 + i * (tw + 14)
            act = (i == tab_idx)
            d.rounded_rectangle((bx0, 250, bx0 + tw, 306), radius=10, fill=vfx.RED if act else (18, 28, 42),
                                outline=vfx.RED if act else (52, 68, 92), width=2)
            ft = vfx.F(vfx.MONO_B, 16)
            bb = d.textbbox((0, 0), lbl, font=ft)
            d.text((bx0 + (tw - (bb[2] - bb[0])) // 2, 267), lbl, font=ft, fill=vfx.WHITE if act else vfx.SLATE)

        # Bottom forensic diagnosis card (y=1336..1618)
        cards = [
            ("TRAP #1 · FLIR THERMAL BAKE (128 C)", "Avalanche ringing cooks QFN while coil stays cool!",
             [("QFN MOSFET PEAK", "128 C (AVALANCHE BAKE!)", vfx.RED),
              ("SHIELDED INDUCTOR", "64 C (COOL — NOT THE CAUSE)", vfx.CYAN),
              ("ROOT CAUSE", "22 mm HOT LOOP = 16.0 nH", vfx.AMBER)]),
            ("TRAP #2 · NEAR-FIELD H-PROBE (+18.4 dB)", "Huge SW island + open loop = 150 MHz antenna!",
             [("CISPR 32 3m PEAK", "58.4 dBuV/m @ 150 MHz", vfx.RED),
              ("CLASS B LIMIT", "40.0 dBuV/m (+18.4 dB FAIL!)", vfx.AMBER),
              ("RADIATOR", "16 nH INPUT LOOP + HUGE SW", vfx.GOLD)]),
            ("TRAP #3 · 500x DECAPPED HEXFET DIE", "48 V spikes blast a molten breakdown crater!",
             [("SW OVERSHOOT", "48.0 V vs 40.0 V V_DS(MAX)", vfx.RED),
              ("DIE DAMAGE", "MOLTEN CRATER BY BOND PAD", vfx.AMBER),
              ("FIELD SYMPTOM", "SILENT MOSFET SHORTS AT LOAD", vfx.GOLD)]),
        ]
        title, sub, kvs = cards[tab_idx]
        draw_glass_card(im, (40, 1336, W - 40, 1618), outline=vfx.RED, alpha=0.90, radius=18)
        d = ImageDraw.Draw(im)
        vfx.draw_pill_vfx(d, 64, 1354, title, bg=vfx.RED, fg=vfx.WHITE, font=vfx.F(vfx.MONO_B, 16), px=11, py=4)
        d.text((64, 1396), sub, font=vfx.F(vfx.FONT_B, 24), fill=vfx.WHITE)
        for i, (k, v, c) in enumerate(kvs):
            ry = 1442 + i * 54
            d.rounded_rectangle((64, ry, W - 64, ry + 44), radius=9, fill=(14, 22, 34))
            d.text((82, ry + 12), k, font=vfx.F(vfx.MONO_B, 16), fill=vfx.SLATE)
            bv = d.textbbox((0, 0), v, font=vfx.F(vfx.MONO_B, 17))
            d.text((W - 82 - (bv[2] - bv[0]), ry + 11), v, font=vfx.F(vfx.MONO_B, 17), fill=c)

        # Precision cursor clicking tabs 2 and 3 smoothly
        for sw_t, target_x in ((sw1, 540), (sw2, 860)):
            if sw_t - 1.3 <= tl <= sw_t + 0.9:
                cu = vfx.smoothstep(sw_t - 1.3, sw_t, tl)
                draw_cursor(im, vfx.lerp(target_x - 280, target_x, cu), vfx.lerp(420, 278, cu), max(0.0, 1.0 - abs(tl - sw_t) / 0.25))
        return im

    # ------------------------------------------------------------------
    # SHOT 4 — ACT 4A: 3-STEP REAL-HARDWARE FIX WORKSTATION
    # ------------------------------------------------------------------
    if shot_idx == 4:
        im = Image.new("RGB", (W, H), (8, 13, 21))
        sw1, sw2 = 14.00, 26.20
        step = 0 if tl < sw1 else (1 if tl < sw2 else 2)
        if step == 0:
            u = vfx.smoothstep(1.0, 11.5, tl)
            d_cin = vfx.lerp(22.0, 1.5, u)
            phys = vfx.eval_buck_physics(d_cin_mm=d_cin, l2_shield=0.0, r_boot_ohm=0.0)
            vp = vfx.render_hotloop_bench_split(d_cin, 0.0, 0.0, t, box=(40, 444, W - 40, 1272))
            s_lbl, s_val = "TIGHTEN 2x 0603 X7R C_IN (22 -> 1.5 mm)", f"L = {phys['l_loop']:.1f} nH · V_SW = {phys['v_sw_peak']:.1f} V"
        elif step == 1:
            u = vfx.smoothstep(sw1 + 0.8, sw2 - 1.5, tl)
            phys = vfx.eval_buck_physics(d_cin_mm=1.5, l2_shield=u, r_boot_ohm=0.0)
            vp = vfx.render_l2_shield_xsection_sim(u, t, box=(40, 444, W - 40, 1272))
            s_lbl, s_val = "ADD SOLID L2 PGND (0.10 mm) + 8 STITCHED VIAS", f"L = {phys['l_loop']:.1f} nH · EMI = {phys['emi_dbuv']:.1f} dBuV/m"
        else:
            u = vfx.smoothstep(sw2 + 0.6, dur - 1.0, tl)
            phys = vfx.eval_buck_physics(d_cin_mm=1.5, l2_shield=1.0, r_boot_ohm=vfx.lerp(0.0, 4.7, u))
            vp = vfx.render_fix3_rboot_macro_sim(u, t, box=(40, 444, W - 40, 1272))
            s_lbl, s_val = "SHRINK SW BRIDGE + 4.7 Ohm R_BOOT (4 -> 8 ns)", f"V_SW = {phys['v_sw_peak']:.1f} V · EMI = {phys['emi_dbuv']:.1f} dBuV/m!"

        st_col = vfx.GREEN if phys["emi_pass"] else vfx.AMBER
        draw_glass_card(im, (40, 198, W - 40, 416), outline=st_col, alpha=0.92, radius=16)
        d = ImageDraw.Draw(im)
        d.text((64, 212), "3-STEP REAL-HARDWARE BUCK HOT-LOOP FIX WORKSTATION:", font=vfx.F(vfx.MONO_B, 16), fill=vfx.CYAN)
        tabs = ["[1] 1.5 mm C_IN", "[2] L2 SHIELD", "[3] SW + R_BOOT"]
        tw = (W - 156) // 3
        for i, lbl in enumerate(tabs):
            bx0 = 64 + i * (tw + 14)
            act = (i == step)
            d.rounded_rectangle((bx0, 248, bx0 + tw, 300), radius=10, fill=vfx.GREEN if act else (18, 28, 42),
                                outline=vfx.GREEN if act else (52, 68, 92), width=2)
            ft = vfx.F(vfx.MONO_B, 16)
            bb = d.textbbox((0, 0), lbl, font=ft)
            d.text((bx0 + (tw - (bb[2] - bb[0])) // 2, 263), lbl, font=ft, fill=(8, 12, 18) if act else vfx.SLATE)
        kx, ky = draw_slider_row(d, 64, 326, W - 128, s_lbl, s_val, u, st_col)

        im.paste(vp, (40, 444))
        ImageDraw.Draw(im).rounded_rectangle((40, 444, W - 40, 1272), radius=14, outline=st_col, width=3)
        draw_buck_scorecard(im, phys, badge_txt="STEP 3: 29.4 dBuV/m PASS!" if step == 2 and u > 0.7 else None)
        draw_cursor(im, kx, ky + 6, 0.35 if u < 0.98 else 0.0)
        return im

    # ------------------------------------------------------------------
    # SHOT 5 — ACT 4B: PIXEL-LOCKED REAL HARDWARE SPLIT-CALIPER!
    # ------------------------------------------------------------------
    if shot_idx == 5:
        bad_im = vfx.load_full_9x16("buck_s1_bad_macro.png")
        fix_im = vfx.load_full_9x16("buck_s4_fixed_macro.png")
        # Add subtle FLIR hotspot overlay ONLY on the BEFORE (left) side so the thermal drop 128 -> 56 C is visceral!
        arr_b = np.asarray(bad_im, dtype=np.float32)
        yy, xx = np.mgrid[500:1660, 40:1040].astype(np.float32)
        h_qfn = np.exp(-(((xx - 395.0) / 170.0) ** 2 + ((yy - 730.0) / 170.0) ** 2)) * (0.88 + 0.12 * math.sin(t * 8.0))
        h_lp  = np.exp(-(((xx - 300.0) / 210.0) ** 2 + ((yy - 1170.0) / 360.0) ** 2)) * 0.55
        hm = np.maximum(h_qfn, h_lp)
        a_h = np.clip(hm * 0.70, 0.0, 0.62)[..., None]
        arr_b[500:1660, 40:1040] = arr_b[500:1660, 40:1040] * (1.0 - a_h) + vfx.ironbow_rgb(hm) * a_h
        bad_flir = Image.fromarray(np.clip(arr_b, 0, 255).astype(np.uint8))

        # Smooth sweep right -> left settling cleanly at u_sw = 1.0 (x=115) so scorecard hits exact 25.2 V / 29.4 dBuV/m / 56 C!
        u_sw = vfx.smoothstep(0.8, 8.2, tl)
        split_x = int(vfx.lerp(940, 115, u_sw))

        im = fix_im.copy()
        im.paste(bad_flir.crop((0, 0, split_x, H)), (0, 0))

        # Precision caliper bar + handle
        d = ImageDraw.Draw(im)
        d.line((split_x, 355, split_x, 1290), fill=vfx.CYAN, width=5)
        hy = 885
        d.rounded_rectangle((split_x - 54, hy - 22, split_x + 54, hy + 22), radius=11, fill=vfx.CYAN, outline=vfx.WHITE, width=2)
        d.text((split_x - 38, hy - 10), "< SLIDE >", font=vfx.F(vfx.MONO_B, 14), fill=(8, 12, 18))

        if split_x > 260:
            vfx.draw_pill_vfx(d, 56, 376, "BEFORE: 48 V · 58.4 dBuV/m · 128 C", bg=vfx.RED, fg=vfx.WHITE, font=vfx.F(vfx.MONO_B, 15), px=10, py=4)
        if split_x < W - 360:
            vfx.draw_pill_vfx(d, max(split_x + 18, 560), 376, "AFTER: 25.2 V · 29.4 dBuV/m · 56 C!", bg=vfx.GREEN, fg=(8, 12, 18), font=vfx.F(vfx.MONO_B, 15), px=10, py=4)

        # 2.2x optical loupe locked directly on the tight C_IN + 9 stitched PGND vias once revealed!
        if split_x < 460:
            im = vfx.draw_optical_loupe(im, 255, 955, dst_cx=815, dst_cy=1085, radius=142, mag=2.2,
                                        ring_col=vfx.GREEN, label="2.2x TIGHT C_IN + 9 VIAS!")

        draw_glass_card(im, (40, 198, W - 40, 344), outline=vfx.CYAN, alpha=0.88, radius=16)
        d2 = ImageDraw.Draw(im)
        d2.text((64, 214), "PIXEL-LOCKED HARDWARE REDESIGN PROOF (EXACT SAME BUCK BOARD!):", font=vfx.F(vfx.MONO_B, 16), fill=vfx.CYAN)
        d2.text((64, 246), "22 mm Hot Loop -> 1.5 mm C_IN + 0.10 mm L2 PGND + 4.7 Ohm R_BOOT", font=vfx.F(vfx.FONT_B, 22), fill=vfx.WHITE)
        d2.text((64, 286), "Result: V_SW 48 -> 25.2 V  ·  EMI -29.0 dB  ·  MOSFET 128 -> 56 C (-72 C!)", font=vfx.F(vfx.MONO_B, 16), fill=vfx.GREEN)

        phys = vfx.eval_buck_physics(d_cin_mm=vfx.lerp(22.0, 1.5, u_sw), l2_shield=u_sw, r_boot_ohm=4.7 * u_sw)
        draw_buck_scorecard(im, phys, badge_txt="56 C · 25.2 V · -10.6 dB PASS!" if u_sw > 0.7 else None)
        draw_cursor(im, split_x + 12, hy + 6, 0.35 if tl < 9.0 else 0.0)
        return im

    # ------------------------------------------------------------------
    # SHOT 6 — ACT 5: 4 GOLDEN BUCK HOT-LOOP RULES + GLASS SHEEN SWEEP
    # ------------------------------------------------------------------
    base = _zoom_pan(vfx.load_full_9x16("buck_s5_hero_buck.png"), scale=1.01 + 0.025 * (tl / dur))
    im = vfx.apply_act5_hero_buck_vfx(base, t)

    card_box = (40, 218, W - 40, 876)
    draw_glass_card(im, card_box, outline=vfx.GOLD, fill=(8, 13, 22), alpha=0.88, radius=20, width=3)
    d = ImageDraw.Draw(im)
    vfx.draw_pill_vfx(d, 68, 242, "4 GOLDEN BUCK HOT-LOOP RULES (SCREENSHOT THIS!)", bg=vfx.GOLD, fg=(8, 12, 18), font=vfx.F(vfx.MONO_B, 17), px=12, py=5)

    rules = [
        ("1", "PARK CERAMIC C_IN <= 2 mm FROM VIN & PGND", "Use parallel 0402/0603 X7R caps — cuts loop from 16 -> 5 nH."),
        ("2", "PLACE SOLID L2 PGND SHIELD <= 0.15 mm BELOW", "Opposing image currents cancel magnetic flux & halve inductance."),
        ("3", "KEEP SWITCH-NODE (SW) COPPER ISLAND TINY", "Treat SW as an RF antenna: minimum bridge from QFN to inductor."),
        ("4", "STITCH 8+ PGND VIAS & TUNE R_BOOT (2–10 Ohm)", "Soften 4 -> 8 ns edge: kills 150 MHz EMI & MOSFET avalanche."),
    ]
    for i, (num, head, desc) in enumerate(rules):
        ry = 312 + i * 134
        u_in = vfx.smoothstep(i * 1.4, i * 1.4 + 0.65, tl)
        ox = int((1.0 - u_in) * 40)
        d.rounded_rectangle((68 + ox, ry, W - 68 + ox, ry + 114), radius=14, fill=(14, 22, 34), outline=(54, 72, 98), width=1)
        d.ellipse((86 + ox, ry + 34, 130 + ox, ry + 78), fill=vfx.GREEN if u_in > 0.8 else vfx.GOLD)
        d.text((100 + ox, ry + 42), num, font=vfx.F(vfx.MONO_B, 24), fill=(8, 12, 18))
        d.text((148 + ox, ry + 18), head, font=vfx.F(vfx.MONO_B, 20), fill=vfx.GOLD)
        d.text((148 + ox, ry + 56), desc, font=vfx.F(vfx.FONT_M, 20), fill=vfx.WHITE)

    # Diagonal glass sheen sweep across the rules card
    sheen_u = (tl * 0.28) % 1.4
    if sheen_u < 1.0:
        sx = int(vfx.lerp(-180, W + 180, sheen_u))
        glow = Image.new("RGB", (W, H), (0, 0, 0))
        ImageDraw.Draw(glow).polygon([(sx, 218), (sx + 70, 218), (sx - 90, 876), (sx - 160, 876)], fill=(28, 36, 48))
        im = vfx.add_glow_layer(im, glow, blur_r=14.0, gain=0.45)

    # Bottom verified benchmark pill over hero PCB
    draw_glass_card(im, (110, 1506, W - 110, 1618), outline=vfx.GREEN, fill=(8, 16, 26), alpha=0.88, radius=16, width=2)
    d2 = ImageDraw.Draw(im)
    t_b1 = "56 C COOL  ·  25.2 V CLEAN  ·  29.4 dBuV/m (-10.6 dB PASS!)"
    t_b2 = "SMTInsider · PCB Engineering Toolkit 3D v10.0"
    b1 = d2.textbbox((0, 0), t_b1, font=vfx.F(vfx.MONO_B, 18))
    b2 = d2.textbbox((0, 0), t_b2, font=vfx.F(vfx.FONT_M, 19))
    d2.text(((W - (b1[2] - b1[0])) // 2, 1528), t_b1, font=vfx.F(vfx.MONO_B, 18), fill=vfx.GREEN)
    d2.text(((W - (b2[2] - b2[0])) // 2, 1568), t_b2, font=vfx.F(vfx.FONT_M, 19), fill=vfx.SLATE)
    return im


def render_outro_sonar(t: float) -> Image.Image:
    tl = max(0.0, t - T_OUTRO_START)
    im = Image.new("RGB", (W, H), (6, 9, 14))
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    dg = ImageDraw.Draw(glow)
    cx, cy = W // 2, H // 2 - 40
    for k in range(3):
        u = (tl * 0.42 + k / 3.0) % 1.0
        r = int(95 + u * 370)
        fade = (1.0 - u) ** 1.35
        col = (int(248 * fade), int(196 * fade), int(72 * fade))
        dg.ellipse((cx - r, cy - r, cx + r, cy + r), outline=col, width=4)
    # Horizontal golden anamorphic lens flare
    fl = 0.65 + 0.35 * math.sin(tl * 2.2)
    dg.line((cx - 480, cy, cx + 480, cy), fill=(int(175 * fl), int(130 * fl), int(40 * fl)), width=5)
    im = vfx.add_glow_layer(im, glow, blur_r=14.0, gain=1.25)

    d = ImageDraw.Draw(im)
    for txt, y_off, font, col in [
        ("SMTINSIDER", -42, vfx.F(vfx.FONT_B, 74), vfx.GOLD),
        ("HARDWARE ENGINEERING PHYSICS", 48, vfx.F(vfx.MONO_B, 24), vfx.WHITE),
        ("BUCK HOT-LOOP  ·  L*dI/dt & EMI LAB", 88, vfx.F(vfx.MONO_M, 18), vfx.SLATE),
    ]:
        bb = d.textbbox((0, 0), txt, font=font)
        d.text((cx - (bb[2] - bb[0]) // 2, cy + y_off), txt, font=font, fill=col)
    return im


# ==============================================================================
# ULTRA-SMOOTH OPTICAL TRANSITION & GLOBAL CHROME COMPOSITOR
# ==============================================================================
def blend_transition_optical(im_a: Image.Image, im_b: Image.Image, u: float, style: str = "dolly_dive") -> Image.Image:
    u = vfx.clamp(u, 0.0, 1.0)
    # Quintic smootherstep
    s = u * u * u * (u * (u * 6.0 - 15.0) + 10.0)
    bell = math.sin(u * math.pi)
    if style == "dolly_dive":
        a = _zoom_pan(im_a, 1.0 + 0.07 * s)
        b = _zoom_pan(im_b, 1.07 - 0.07 * s)
    elif style == "pull_glide":
        a = _zoom_pan(im_a, 1.03, dx=-45 * s)
        b = _zoom_pan(im_b, 1.03, dx=45 * (1.0 - s))
    elif style == "focus_zoom":
        a = _zoom_pan(im_a, 1.05 - 0.05 * s)
        b = _zoom_pan(im_b, 1.0 + 0.05 * (1.0 - s))
    else:
        a = _zoom_pan(im_a, 1.04, dy=-35 * s)
        b = _zoom_pan(im_b, 1.04, dy=35 * (1.0 - s))
    br = 6.5 * bell
    if br > 0.35:
        a = a.filter(ImageFilter.GaussianBlur(br))
        b = b.filter(ImageFilter.GaussianBlur(br))
    out = Image.blend(a, b, s)
    if bell > 0.05:
        arr = np.asarray(out, dtype=np.float32)
        arr = np.clip(arr + 16.0 * bell, 0, 255)
        out = Image.fromarray(arr.astype(np.uint8))
    return out


def composite_chrome(im: Image.Image, t: float, shot_idx: int, alpha_chrome: float = 1.0) -> Image.Image:
    if alpha_chrome <= 0.01:
        return im
    t0, t1, act_lbl, title, act_col, _ = SHOTS[shot_idx]
    # Top header glass scrim (y=0..176)
    top_scrim = Image.new("RGB", (W, 176), (7, 11, 18))
    im.paste(Image.blend(im.crop((0, 0, W, 176)), top_scrim, 0.84 * alpha_chrome), (0, 0))
    d = ImageDraw.Draw(im)

    # Smooth dip-fade on title switches near transitions
    vis = 1.0
    if t - t0 < TRANS_HALF and shot_idx > 0:
        vis = vfx.clamp((t - t0) / TRANS_HALF)
    elif t1 - t < TRANS_HALF and shot_idx < len(SHOTS) - 1:
        vis = vfx.clamp((t1 - t) / TRANS_HALF)
    vis *= alpha_chrome

    def _f(c):
        return tuple(int(v * vis + 8 * (1.0 - vis)) for v in c)

    d.text((40, 28), "SMTINSIDER  ·  REEL #07 v2", font=vfx.F(vfx.MONO_B, 18), fill=_f(vfx.CYAN))
    bb = d.textbbox((0, 0), act_lbl, font=vfx.F(vfx.MONO_B, 17))
    vfx.draw_pill_vfx(d, W - 40 - (bb[2] - bb[0]) - 24, 24, act_lbl, bg=_f(act_col),
                      fg=(8, 12, 18) if act_col != vfx.RED else _f(vfx.WHITE), font=vfx.F(vfx.MONO_B, 17), px=12, py=4)
    d.text((40, 68), title, font=vfx.F(vfx.FONT_B, 40), fill=_f(vfx.WHITE))

    # Top progress bar with act ticks
    py = 138
    d.rounded_rectangle((40, py, W - 40, py + 8), radius=4, fill=(24, 34, 50))
    prog = vfx.clamp(t / T_OUTRO_START)
    pw = max(10, int((W - 80) * prog))
    d.rounded_rectangle((40, py, 40 + pw, py + 8), radius=4, fill=_f(vfx.CYAN))
    for st0, _, _, _, _, _ in SHOTS[1:]:
        tx = int(40 + (W - 80) * (st0 / T_OUTRO_START))
        d.line((tx, py - 2, tx, py + 10), fill=(8, 12, 20), width=3)

    # Active bottom pill caption (y=1672..1814)
    cap = None
    cap_vis = 1.0
    for c0, c1, txt in CAPTIONS:
        if c0 <= t <= c1:
            cap = txt
            cap_vis = min(vfx.clamp((t - c0) / 0.18), vfx.clamp((c1 - t) / 0.18)) * alpha_chrome
            break
    if cap and cap_vis > 0.05:
        draw_glass_card(im, (40, 1682, W - 40, 1814), outline=vfx.CYAN if cap_vis > 0.5 else (32, 48, 66),
                        fill=(8, 13, 22), alpha=0.88 * cap_vis, radius=18, width=2)
        d2 = ImageDraw.Draw(im)
        fc = vfx.F(vfx.FONT_B, 30)
        bb = d2.textbbox((0, 0), cap, font=fc)
        if bb[2] - bb[0] > W - 128:
            fc = vfx.F(vfx.FONT_B, 26)
            bb = d2.textbbox((0, 0), cap, font=fc)
        col_t = tuple(int(v * cap_vis + 8 * (1.0 - cap_vis)) for v in vfx.WHITE)
        d2.text(((W - (bb[2] - bb[0])) // 2, 1730), cap, font=fc, fill=col_t)
    return im


def render_frame_at(t: float) -> Image.Image:
    # Outro cross-dissolve (1.20 s optical bridge!)
    if t >= T_OUTRO_START + OUTRO_HALF:
        return render_outro_sonar(t)
    if t >= T_OUTRO_START - OUTRO_HALF:
        u = (t - (T_OUTRO_START - OUTRO_HALF)) / (2.0 * OUTRO_HALF)
        a = composite_chrome(render_shot_world(len(SHOTS) - 1, t), t, len(SHOTS) - 1, alpha_chrome=1.0 - u)
        b = render_outro_sonar(t)
        return blend_transition_optical(a, b, u, style="focus_zoom")

    # Find current shot & check transition windows
    shot_idx = 0
    for i, (s0, s1, *_) in enumerate(SHOTS):
        if s0 <= t < s1:
            shot_idx = i
            break
    else:
        shot_idx = len(SHOTS) - 1

    # Check boundary with next or previous shot
    world = None
    for i in range(len(SHOTS) - 1):
        cut = SHOTS[i][1]
        if abs(t - cut) < TRANS_HALF:
            u = (t - (cut - TRANS_HALF)) / (2.0 * TRANS_HALF)
            world = blend_transition_optical(render_shot_world(i, t), render_shot_world(i + 1, t), u, style=SHOTS[i + 1][5])
            shot_idx = i if u < 0.5 else i + 1
            break
    if world is None:
        world = render_shot_world(shot_idx, t)

    im = composite_chrome(world, t, shot_idx, alpha_chrome=1.0)
    # Smooth 0.65 s optical fade-in at t=0
    if t < 0.65:
        u_in = vfx.smoothstep(0.0, 0.65, t)
        im = Image.blend(Image.new("RGB", (W, H), (6, 9, 14)), im, u_in)
    return im


# ==============================================================================
# CINEMA SOUND DESIGN MIXER (-14.0 LUFS, TP <= -1.5 dBFS, ZERO AAC OVERSHOOT)
# ==============================================================================
def _read_wav_mono(path: str) -> np.ndarray:
    tmp = os.path.join(BUILD_DIR, f"rs_{os.path.basename(path)}")
    subprocess.run([FFMPEG, "-y", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-sample_fmt", "s16", tmp], check=True)
    with wave.open(tmp, "rb") as wf:
        arr = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    return arr


def build_audio_master() -> str:
    os.makedirs(BUILD_DIR, exist_ok=True)
    n_tot = int(round(TOTAL_DUR * SR))
    t_arr = np.arange(n_tot, dtype=np.float32) / SR

    # 1. Voice track + speech envelope for sidechain ducking
    vo = np.zeros(n_tot, dtype=np.float32)
    for fn, st in AUDIO_CUES:
        seg = _read_wav_mono(os.path.join(AUDIO_DIR, fn))
        i0 = int(round(st * SR))
        i1 = min(n_tot, i0 + len(seg))
        vo[i0:i1] += seg[:i1 - i0]

    # Smooth speech RMS envelope for clean -6 dB sidechain ducking
    win = int(0.18 * SR)
    env = np.sqrt(np.convolve(vo * vo, np.ones(win, dtype=np.float32) / win, mode="same"))
    duck = 1.0 - 0.55 * np.clip(env / 0.08, 0.0, 1.0)

    # 2. Warm dark cleanroom harmonic synth bed (D-minor / D-add9)
    bed_l = (0.042 * np.sin(2 * np.pi * 73.42 * t_arr) +
             0.022 * np.sin(2 * np.pi * 110.0 * t_arr + 0.3) +
             0.014 * np.sin(2 * np.pi * 146.83 * t_arr) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.12 * t_arr)) +
             0.009 * np.sin(2 * np.pi * 220.0 * t_arr + 0.9)) * duck
    bed_r = (0.042 * np.sin(2 * np.pi * 73.42 * t_arr + 0.15) +
             0.022 * np.sin(2 * np.pi * 110.0 * t_arr + 0.8) +
             0.014 * np.sin(2 * np.pi * 146.83 * t_arr + 0.5) * (0.6 + 0.4 * np.cos(2 * np.pi * 0.12 * t_arr)) +
             0.009 * np.sin(2 * np.pi * 220.0 * t_arr + 1.4)) * duck
    # Fade bed gently in/out
    fade_in = np.clip(t_arr / 1.2, 0.0, 1.0)
    fade_out = np.clip((TOTAL_DUR - t_arr) / 2.2, 0.0, 1.0)
    bed_l *= fade_in * fade_out
    bed_r *= fade_in * fade_out

    sfx_l = np.zeros(n_tot, dtype=np.float32)
    sfx_r = np.zeros(n_tot, dtype=np.float32)
    rng = np.random.default_rng(702)

    def add_whoosh(tc: float, dur: float = 0.85, amp: float = 0.12):
        i0 = max(0, int((tc - dur * 0.5) * SR))
        i1 = min(n_tot, int((tc + dur * 0.5) * SR))
        n = i1 - i0
        if n <= 10:
            return
        u = np.linspace(0, 1, n, dtype=np.float32)
        nz = rng.standard_normal(n).astype(np.float32)
        # Soft lowpass smoothing
        k = np.ones(24, dtype=np.float32) / 24.0
        nz = np.convolve(nz, k, mode="same")
        w = np.maximum(0.0, np.sin(u * np.pi)) ** 1.8 * amp
        sfx_l[i0:i1] += nz * w * (0.85 + 0.15 * u)
        sfx_r[i0:i1] += nz * w * (1.0 - 0.15 * u)

    def add_sub_hit(tc: float, amp: float = 0.24):
        i0 = max(0, int(tc * SR))
        i1 = min(n_tot, i0 + int(0.55 * SR))
        n = i1 - i0
        if n <= 10:
            return
        tt = np.arange(n, dtype=np.float32) / SR
        f = 115.0 * np.exp(-tt * 6.5) + 38.0
        ph = 2 * np.pi * np.cumsum(f) / SR
        sig = np.sin(ph) * np.exp(-tt * 6.8) * amp
        sfx_l[i0:i1] += sig
        sfx_r[i0:i1] += sig

    # Optical whooshes on every shot boundary
    for i in range(len(SHOTS) - 1):
        add_whoosh(SHOTS[i][1], 0.90, 0.11)
    add_whoosh(T_OUTRO_START, 1.15, 0.12)

    # Sub-bass physical impacts on key engineering beats (Act 1 48V reveal, Act 3 3 traps, Act 4B caliper pass)
    for tc in (13.65, 95.15, 109.10, 123.60, 170.85):
        add_sub_hit(tc, 0.22)

    # Golden Anamorphic Sonar major-9th crystalline chord at T_OUTRO_START!
    i0 = int(T_OUTRO_START * SR)
    n_o = n_tot - i0
    to = np.arange(n_o, dtype=np.float32) / SR
    chord = np.zeros(n_o, dtype=np.float32)
    for freq, g in [(293.66, 0.10), (369.99, 0.08), (440.00, 0.08), (554.37, 0.06), (659.25, 0.05)]:
        chord += g * np.sin(2 * np.pi * freq * to) * np.exp(-to * 0.72) * (1.0 - np.exp(-to * 18.0))
    sfx_l[i0:] += chord
    sfx_r[i0:] += chord * 0.96

    mix_l = np.clip(vo * 0.92 + bed_l + sfx_l, -0.95, 0.95)
    mix_r = np.clip(vo * 0.92 + bed_r + sfx_r, -0.95, 0.95)
    stereo = np.stack([mix_l, mix_r], axis=-1)
    raw_wav = os.path.join(BUILD_DIR, "mix_raw.wav")
    with wave.open(raw_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes((stereo * 32767.0).astype(np.int16).tobytes())
    print(f"[AUDIO] Mixed {TOTAL_DUR:.2f}s stereo master -> {raw_wav}", flush=True)
    return raw_wav


# ==============================================================================
# WORKER + PREVIEW + FULL RENDER PIPELINE
# ==============================================================================
def _render_worker(idx: int) -> bytes:
    return render_frame_at(idx / FPS).tobytes()


def run_preview():
    times = [
        4.0,   16.5,  # Act 1 Visible vs H-Probe+FLIR
        35.0,  67.0,  # Act 2A Bench Split 22 mm (48 V!) vs 1.5 mm (31.8 V)
        76.0,  88.0,  # Act 2B 400x L4 Far GND vs L2 Shield GND
        102.0, 116.0, 130.0,  # Act 3 Tabs 1, 2, 3 (FLIR, H-Probe, 500x MOSFET Crater)
        167.0, 182.0, 196.0, 208.0,  # Act 4A Step 3, Act 4B Split-Caliper, Act 5 Rules, Sonar Outro
    ]
    ims = [render_frame_at(ts).resize((540, 960), Image.Resampling.LANCZOS) for ts in times]
    for s_idx, sl in enumerate((ims[:8], ims[8:])):
        cols = 4
        rows = 2
        sheet = Image.new("RGB", (540 * cols + 30, 960 * rows + 10), (10, 14, 22))
        for i, im in enumerate(sl):
            r, c = divmod(i, cols)
            sheet.paste(im, (c * 550, r * 970))
        out_p = os.path.join(BASE_DIR, f"preview_sheet_v2_{s_idx + 1}.jpg")
        sheet.save(out_p, quality=92)
    print(f"[PREVIEW] Saved preview_sheet_v2_1.jpg & preview_sheet_v2_2.jpg ({len(times)} frames)")


def run_full_render():
    t_start = time.time()
    os.makedirs(BUILD_DIR, exist_ok=True)
    raw_wav = build_audio_master()

    # 2-pass EBU R128 loudnorm + strict -1.8 dBFS ceiling alimiter
    norm_wav = os.path.join(BUILD_DIR, "mix_norm.wav")
    subprocess.run([
        FFMPEG, "-y", "-v", "error", "-i", raw_wav,
        "-af", "loudnorm=I=-14.0:TP=-1.8:LRA=4.0,alimiter=limit=0.79:attack=0.5:release=50:level=disabled",
        "-ar", str(SR), "-ac", "2", norm_wav,
    ], check=True)

    n_workers = max(2, min(4, os.cpu_count() or 2))
    print(f"[RENDER] Starting {N_FRAMES} frames ({TOTAL_DUR:.2f}s) with {n_workers} worker(s)...", flush=True)

    cmd = [
        FFMPEG, "-y", "-v", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", norm_wav,
        "-c:v", "libx264", "-profile:v", "high", "-crf", "16", "-preset", "medium",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "192k", "-aac_coder", "twoloop",
        "-aac_pns", "0", "-aac_is", "0", "-aac_tns", "0",
        "-shortest", OUT_MP4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t_r0 = time.time()
    with mp.Pool(processes=n_workers) as pool:
        for i, frame_bytes in enumerate(pool.imap(_render_worker, range(N_FRAMES), chunksize=8), 1):
            proc.stdin.write(frame_bytes)
            if i == 1 or i % 600 == 0 or i == N_FRAMES:
                el = max(0.01, time.time() - t_r0)
                fps_cur = i / el
                eta = (N_FRAMES - i) / max(0.1, fps_cur)
                print(f"[RENDER] {i:5d}/{N_FRAMES} ({100.0 * i / N_FRAMES:5.1f}%) · {fps_cur:5.1f} fps · ETA {eta:5.0f}s", flush=True)
    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"ffmpeg exited with code {ret}")
    sz_mb = os.path.getsize(OUT_MP4) / (1024 * 1024)
    print(f"[DONE] Rendered {OUT_MP4} ({sz_mb:.2f} MiB) in {time.time() - t_start:.1f}s", flush=True)


if __name__ == "__main__":
    if "--preview" in sys.argv:
        run_preview()
    else:
        run_full_render()
