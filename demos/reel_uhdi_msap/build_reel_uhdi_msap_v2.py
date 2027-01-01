"""
SMTInsider — Reel #21 v2: 25/25 um Ultra-HDI Subtractive Acid Undercut vs mSAP
==============================================================================
Cinema-Interactive v6.0 ("Real-Lab Cinema") — 100% Photorealistic Lab Plates +
Live 20 GHz VNA Insertion Loss S21(f) Analyzer (ZERO 2D Cartoons Anywhere!).

Usage:
  PYTHONPATH=/tmp/c2v-tools python3 demos/reel_uhdi_msap/build_reel_uhdi_msap_v2.py --preview
  PYTHONPATH=/tmp/c2v-tools python3 demos/reel_uhdi_msap/build_reel_uhdi_msap_v2.py --render
"""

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
from PIL import Image, ImageDraw

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)
import uhdi_v2_vfx_sim as vfx

W, H = 1080, 1920
FPS = 30
FFMPEG = "/tmp/c2v-bin/ffmpeg"
AUDIO_DIR = os.path.join(BASE_DIR, "audio_v2")
BUILD_DIR = os.path.join(BASE_DIR, "build_v2")
OUT_MP4 = os.path.join(BASE_DIR, "SMTInsider_UHDI_mSAP_vs_Subtractive_v2_9x16.mp4")

# =============================================================================
# LOCKED TIMELINE (Synced 1:1 to voice-00 audio_v2/ WAV durations)
# =============================================================================
TOTAL_DUR = 255.60
OUTRO_START = 249.70
N_FRAMES = int(round(TOTAL_DUR * FPS))
TRANS_DUR = 0.84

SHOTS = [
    dict(id=0, t0=0.00,   t1=29.90,  act_tag="ACT 1 · ETCH FAIL",  title="25 um ACID UNDERCUT OPEN!"),
    dict(id=1, t0=29.90,  t1=69.20,  act_tag="ACT 2 · 1000x LAB",  title="TRAPEZOID ETCH VS 88 deg WALL"),
    dict(id=2, t0=69.20,  t1=90.60,  act_tag="ACT 2 · 5000x SEM",  title="SKIN DEPTH VS FOIL TEETH"),
    dict(id=3, t0=90.60,  t1=136.40, act_tag="ACT 3 · 3 TRAPS",    title="3 DEADLY ULTRA-HDI TRAPS"),
    dict(id=4, t0=136.40, t1=200.60, act_tag="ACT 4 · 3 ECOs",     title="mSAP + SMOOTH Cu + ABF GX92"),
    dict(id=5, t0=200.60, t1=212.70, act_tag="ACT 4 · PROOF",      title="1000x REAL X-SEC CALIPER"),
    dict(id=6, t0=212.70, t1=249.70, act_tag="ACT 5 · CHEATSHEET", title="7 ULTRA-HDI mSAP RULES"),
]

VO_SCHEDULE = [
    (0.40,   "vo_01_hook.wav"),
    (30.50,  "vo_02_physics.wav"),
    (91.20,  "vo_03_traps.wav"),
    (137.00, "vo_04_fix.wav"),
    (213.30, "vo_05_rule.wav"),
]

CAPTIONS = [
    (0.40,   7.30,  "25/25 um traces pass every CAD DRC on 0.40 mm AI BGA..."),
    (7.40,   19.60, "1 oz subtractive acid eats sideways -> OPENS +9.6 Ohm!"),
    (19.80,  29.00, "Why etching fails below 50 um & how mSAP fixes it:"),
    (30.50,  44.50, "Isotropic acid etches sideways as fast as downward!"),
    (44.80,  57.80, "72 deg trapezoid shrinks top width from 25 -> 2.3 um!"),
    (58.00,  68.80, "+9.6 Ohm Z0 drift · 16 GHz loss hits 10.63 dB / 4 in!"),
    (69.20,  90.00, "5000x SEM: 0.54 um skin depth hits teeth -> Kr = 1.89x!"),
    (91.20,  110.2, "TRAP #1 (500x): 25 um < 50 um subtractive floor -> OPENS!"),
    (110.5,  121.0, "TRAP #2 (5000x SEM): Dendritic teeth double 16 GHz loss!"),
    (121.3,  135.8, "TRAP #3 (1000x): Coarse 2116 glass deflects 355 nm UV via!"),
    (137.0,  172.0, "ECO #1: 20 um mSAP -> 88 deg walls & 3 tracks/ch (glass WARN)!"),
    (172.3,  188.4, "ECO #2: 15 um mSAP smooth seed -> Kr 1.23x (-3.96 dB)!"),
    (188.7,  200.2, "REV B: Glassless ABF GX92 + 50 um UV via -> 8.10 dB PASS!"),
    (200.8,  212.2, "72 deg Subtractive -> 88 deg mSAP · 3 trk/ch · 0 WARNS!"),
    (213.3,  234.5, "mSAP <50 um · 15-20 um Cu · ABF GX92 · >=25 um ring!"),
    (234.8,  249.0, "Simulate your mSAP BGA escape in Toolkit 3D v10 — CASE-21!"),
]

SFX_EVENTS = [
    (7.40,   "vna_ping",  0.65),
    (29.90,  "whoosh",    0.55),
    (44.50,  "ui_click",  0.60),
    (69.20,  "whoosh",    0.55),
    (90.60,  "turret",    0.65),
    (109.9,  "turret",    0.60),
    (120.6,  "turret",    0.60),
    (136.4,  "whoosh",    0.60),
    (172.2,  "vna_ping",  0.65),
    (188.6,  "vna_ping",  0.70),
    (200.6,  "whoosh",    0.60),
    (212.7,  "whoosh",    0.55),
    (249.7,  "sonar",     0.85),
]


# =============================================================================
# HUD CHROME & LIVE UHDI mSAP SCORECARD
# =============================================================================
def draw_top_header(im: Image.Image, act_tag: str, title: str, progress: float):
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 168), fill=(7, 11, 18))
    d.line((0, 168, W, 168), fill=(38, 56, 82), width=2)
    d.text((44, 24), "SMTINSIDER · REEL #21 (REAL-LAB)", font=vfx.F(vfx.MONO_B, 17), fill=vfx.GOLD)
    tb = d.textbbox((0, 0), act_tag, font=vfx.F(vfx.MONO_B, 16))
    tw = tb[2] - tb[0]
    vfx.draw_pill_vfx(d, W - 44 - tw - 24, 18, act_tag, bg=(18, 28, 44), fg=vfx.CYAN, outline=vfx.CYAN,
                      font=vfx.F(vfx.MONO_B, 15), pad_x=12, pad_y=5)
    f_sz = 38 if len(title) > 26 else 42
    d.text((44, 64), title, font=vfx.F(vfx.FONT_B, f_sz), fill=vfx.WHITE)
    bx0, bx1, by = 44, W - 44, 134
    d.rounded_rectangle((bx0, by, bx1, by + 10), radius=5, fill=(22, 32, 48))
    pw = int((bx1 - bx0) * vfx.clamp(progress, 0.0, 1.0))
    if pw > 8:
        d.rounded_rectangle((bx0, by, bx0 + pw, by + 10), radius=5, fill=vfx.CYAN)


def draw_caption_bar(im: Image.Image, t: float):
    txt = None
    for t0, t1, c in CAPTIONS:
        if t0 <= t <= t1:
            txt = c
            break
    if not txt:
        return
    d = ImageDraw.Draw(im)
    ft = vfx.F(vfx.FONT_B, 28)
    bb = d.textbbox((0, 0), txt, font=ft)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    px0, py0, px1, py1 = 42, H - 144, W - 42, H - 48
    d.rounded_rectangle((px0, py0, px1, py1), radius=16, fill=(7, 11, 18), outline=(58, 86, 122), width=2)
    d.text(((W - tw) // 2, py0 + (py1 - py0 - th) // 2 - 2), txt, font=ft, fill=vfx.WHITE)


def draw_uhdi_scorecard(im: Image.Image, y0: int, st: dict, status_label: str, status_col):
    d = ImageDraw.Draw(im)
    x0, x1, y1 = 42, W - 42, y0 + 298
    d.rounded_rectangle((x0, y0, x1, y1), radius=18, fill=(9, 15, 25), outline=(48, 72, 102), width=2)
    d.text((x0 + 22, y0 + 18), "IPC-6012F UHDI mSAP AUDIT (CASE-21 · ext_uhdi_msap.js)",
           font=vfx.F(vfx.MONO_B, 15), fill=vfx.SLATE)
    sb = d.textbbox((0, 0), status_label, font=vfx.F(vfx.MONO_B, 15))
    sw = sb[2] - sb[0]
    vfx.draw_pill_vfx(d, x1 - 22 - sw - 22, y0 + 12, status_label,
                      bg=(8, 38, 24) if status_col == vfx.GREEN else (52, 10, 16),
                      fg=status_col, outline=status_col, font=vfx.F(vfx.MONO_B, 15), pad_x=11, pad_y=4)

    # Metric 1: Sidewall Angle & Top Trace Width (Target >= 85 deg, >= 20 um)
    w_col = vfx.GREEN if st["w_top"] >= 19.0 else (vfx.AMBER if st["w_top"] >= 12.0 else vfx.RED)
    my = y0 + 66
    d.text((x0 + 22, my), "SIDEWALL ANGLE & TOP WIDTH (25 um TARGET)", font=vfx.F(vfx.MONO_B, 15), fill=vfx.WHITE)
    v1 = f"{st['wall_deg']:.0f} deg | Top {st['w_top']:.1f} um"
    vb1 = d.textbbox((0, 0), v1, font=vfx.F(vfx.MONO_B, 16))
    d.text((x1 - 22 - (vb1[2] - vb1[0]), my - 2), v1, font=vfx.F(vfx.MONO_B, 16), fill=w_col)
    d.rounded_rectangle((x0 + 22, my + 26, x1 - 22, my + 40), radius=6, fill=(22, 32, 48))
    d.rounded_rectangle((x0 + 22, my + 26, x0 + 22 + int((x1 - x0 - 44) * vfx.clamp(st["w_top"] / 25.0, 0.08, 1.0)), my + 40),
                        radius=6, fill=w_col)
    lx = x0 + 22 + int((x1 - x0 - 44) * (20.0 / 25.0))
    d.line((lx, my + 22, lx, my + 44), fill=vfx.GOLD, width=3)

    # Metric 2: Etch Z0 Drift & 16 GHz Loss (Target dZ <= 2.5 Ohm, <= 8.5 dB)
    z_col = vfx.GREEN if (st["dz_ohm"] <= 2.5 and st["loss_db"] <= 8.5) else (vfx.AMBER if st["dz_ohm"] <= 4.5 else vfx.RED)
    my = y0 + 140
    d.text((x0 + 22, my), "ETCH Z0 SHIFT & 16 GHz LOSS (4 in CHANNEL)", font=vfx.F(vfx.MONO_B, 15), fill=vfx.WHITE)
    v2 = f"dZ +{st['dz_ohm']:.1f} Ohm | -{st['loss_db']:.2f} dB"
    vb2 = d.textbbox((0, 0), v2, font=vfx.F(vfx.MONO_B, 16))
    d.text((x1 - 22 - (vb2[2] - vb2[0]), my - 2), v2, font=vfx.F(vfx.MONO_B, 16), fill=z_col)
    d.rounded_rectangle((x0 + 22, my + 26, x1 - 22, my + 40), radius=6, fill=(22, 32, 48))
    d.rounded_rectangle((x0 + 22, my + 26, x0 + 22 + int((x1 - x0 - 44) * vfx.clamp((11.0 - st["dz_ohm"]) / 11.0, 0.10, 1.0)), my + 40),
                        radius=6, fill=z_col)

    # Metric 3: 0.40 mm BGA Escape Capacity & Roughness Multiplier Kr
    b_col = vfx.GREEN if st["trk"] >= 2.6 else vfx.RED
    my = y0 + 214
    d.text((x0 + 22, my), "0.40 mm BGA ESCAPE · SIGNAL LAYERS · Kr", font=vfx.F(vfx.MONO_B, 15), fill=vfx.WHITE)
    v3 = f"{st['trk']:.0f} trk/ch ({st['layers']:.0f}L) | Kr {st['k_rough']:.2f}x"
    vb3 = d.textbbox((0, 0), v3, font=vfx.F(vfx.MONO_B, 16))
    d.text((x1 - 22 - (vb3[2] - vb3[0]), my - 2), v3, font=vfx.F(vfx.MONO_B, 16), fill=b_col)
    d.rounded_rectangle((x0 + 22, my + 26, x1 - 22, my + 40), radius=6, fill=(22, 32, 48))
    d.rounded_rectangle((x0 + 22, my + 26, x0 + 22 + int((x1 - x0 - 44) * vfx.clamp(st["trk"] / 3.0, 0.25, 1.0)), my + 40),
                        radius=6, fill=b_col)


def draw_slider_row(d, x0, y, x1, label, val_text, frac, col):
    d.text((x0, y), label, font=vfx.F(vfx.MONO_B, 16), fill=vfx.WHITE)
    vb = d.textbbox((0, 0), val_text, font=vfx.F(vfx.MONO_B, 17))
    d.text((x1 - (vb[2] - vb[0]), y - 1), val_text, font=vfx.F(vfx.MONO_B, 17), fill=col)
    ty = y + 28
    d.rounded_rectangle((x0, ty, x1, ty + 10), radius=5, fill=(24, 34, 52))
    kx = x0 + int((x1 - x0) * vfx.clamp(frac, 0.0, 1.0))
    d.rounded_rectangle((x0, ty, max(x0 + 8, kx), ty + 10), radius=5, fill=col)
    d.ellipse((kx - 11, ty - 6, kx + 11, ty + 16), fill=vfx.WHITE, outline=col, width=3)
    return kx, ty + 5


# =============================================================================
# SHOT RENDERERS (0..6 + GOLDEN ANAMORPHIC SONAR OUTRO)
# =============================================================================
def render_shot_0(tl: float, t: float) -> Image.Image:
    etch_u = vfx.smoothstep(7.40, 8.20, tl)
    im = vfx.render_act1_etch_overlay(etch_u, t)
    d = ImageDraw.Draw(im)

    px0, py0, px1, py1 = 42, 186, W - 42, 332
    d.rounded_rectangle((px0, py0, px1, py1), radius=16, fill=(9, 14, 24), outline=(56, 82, 114), width=2)
    d.text((px0 + 22, py0 + 16), "INTERACTIVE 500x FAB TEST (25/25 um · 0.40 mm AI BGA):", font=vfx.F(vfx.MONO_B, 15), fill=vfx.SLATE)
    bw = (px1 - px0 - 60) // 2
    b1 = (px0 + 22, py0 + 54, px0 + 22 + bw, py0 + 116)
    b2 = (px0 + 38 + bw, py0 + 54, px1 - 22, py0 + 116)
    d.rounded_rectangle(b1, radius=10, fill=(20, 198, 128) if etch_u < 0.5 else (16, 26, 40),
                        outline=vfx.GREEN if etch_u < 0.5 else (52, 72, 98), width=2)
    d.rounded_rectangle(b2, radius=10, fill=(228, 54, 76) if etch_u >= 0.5 else (16, 26, 40),
                        outline=vfx.RED if etch_u >= 0.5 else (52, 72, 98), width=2)
    t1, t2 = "CAD GERBER (0 DRC!)", "RUN 1 oz ACID ETCH!"
    d.text(((b1[0] + b1[2] - d.textbbox((0, 0), t1, font=vfx.F(vfx.MONO_B, 18))[2]) // 2, b1[1] + 20),
           t1, font=vfx.F(vfx.MONO_B, 18), fill=(6, 14, 20) if etch_u < 0.5 else vfx.SLATE)
    d.text(((b2[0] + b2[2] - d.textbbox((0, 0), t2, font=vfx.F(vfx.MONO_B, 18))[2]) // 2, b2[1] + 20),
           t2, font=vfx.F(vfx.MONO_B, 18), fill=vfx.WHITE if etch_u >= 0.5 else vfx.SLATE)

    if 6.2 <= tl <= 8.4:
        cu = vfx.smoothstep(6.2, 7.35, tl)
        vfx.draw_cursor(d, vfx.lerp(b1[0] + bw * 0.5, b2[0] + bw * 0.5, cu), b1[1] + 34, clicking=(7.3 <= tl <= 7.8))

    if etch_u < 0.5:
        st = vfx.blend_state("ideal", "ideal", 1.0)
        draw_uhdi_scorecard(im, 1404, st, "CAD GERBER: 0 DRC", vfx.GREEN)
    else:
        st = vfx.blend_state("reva", "reva", 1.0)
        draw_uhdi_scorecard(im, 1404, st, "ACID ETCH: CRITICAL!", vfx.RED)
    return im


def render_shot_1(tl: float, t: float) -> Image.Image:
    im = Image.new("RGB", (W, H), vfx.DARKBG)
    d = ImageDraw.Draw(im)

    etch_u = vfx.smoothstep(13.0, 24.5, tl)
    cu_um = vfx.lerp(15.0, 35.0, etch_u)

    d.rounded_rectangle((42, 186, W - 42, 316), radius=16, fill=(10, 16, 26), outline=(52, 74, 106), width=2)
    d.text((64, 202), "1000x IPC-TM-650 X-SEC + LIVE 20 GHz VNA S21(f) BENCH:", font=vfx.F(vfx.MONO_B, 15), fill=vfx.CYAN)
    col = vfx.RED if etch_u > 0.45 else vfx.GREEN
    kx, ky = draw_slider_row(d, 64, 240, W - 64, "ETCHED COPPER THICKNESS (um @ 25 um LINE)",
                             f"{cu_um:.0f} um ({'72 deg TRAPEZOID!' if etch_u > 0.5 else '88 deg VERTICAL'})",
                             etch_u, col)
    if 12.0 <= tl <= 25.5:
        vfx.draw_cursor(d, kx, ky + 6, clicking=(13.0 <= tl <= 24.5))

    vw, vh = W - 84, 1054
    bench = vfx.render_act2a_trapezoid_vna_bench(vw, vh, etch_u=etch_u, t=t)
    im.paste(bench, (42, 330))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((42, 330, W - 42, 330 + vh), radius=14, outline=col, width=3)

    st = vfx.blend_state("ideal", "reva", etch_u)
    draw_uhdi_scorecard(im, 1404, st, "UNDERCUT: 2.3 um TOP!" if etch_u > 0.5 else "VERTICAL mSAP WALL", col)
    return im


def render_shot_2(tl: float, t: float) -> Image.Image:
    im = Image.new("RGB", (W, H), vfx.DARKBG)
    d = ImageDraw.Draw(im)

    u = vfx.clamp(tl / 21.4, 0.0, 1.0)
    d.rounded_rectangle((42, 186, W - 42, 316), radius=16, fill=(10, 16, 26), outline=(140, 44, 58), width=2)
    d.text((64, 202), "5000x FE-SEM · 16 GHz SKIN DEPTH VS FOIL ANCHOR TEETH:", font=vfx.F(vfx.MONO_B, 15), fill=vfx.RED)
    d.text((64, 236), "0.54 um Skin Current Trapped Inside 5 um Rough Teeth!", font=vfx.F(vfx.FONT_B, 25), fill=vfx.WHITE)
    d.text((64, 276), "Roughness Factor Kr = 1.89x -> Nearly DOUBLES 16 GHz Conductor Loss!",
           font=vfx.F(vfx.MONO_B, 15), fill=vfx.GOLD)

    vw, vh = W - 84, 1054
    bench = vfx.render_act2b_sem_roughness_bench(vw, vh, u=u, t=t)
    im.paste(bench, (42, 330))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((42, 330, W - 42, 330 + vh), radius=14, outline=vfx.RED, width=3)

    st = vfx.blend_state("reva", "reva", 1.0)
    draw_uhdi_scorecard(im, 1404, st, "SKIN LOSS: Kr 1.89x!", vfx.RED)
    return im


def render_shot_3(tl: float, t: float) -> Image.Image:
    im = Image.new("RGB", (W, H), vfx.DARKBG)
    d = ImageDraw.Draw(im)

    if tl < 19.3:
        trap_idx, loc_u = 0, vfx.clamp(tl / 19.3, 0.0, 1.0)
    elif tl < 30.0:
        trap_idx, loc_u = 1, vfx.clamp((tl - 19.3) / 10.7, 0.0, 1.0)
    else:
        trap_idx, loc_u = 2, vfx.clamp((tl - 30.0) / 15.8, 0.0, 1.0)

    d.rounded_rectangle((42, 186, W - 42, 304), radius=16, fill=(10, 16, 26), outline=(52, 74, 106), width=2)
    d.text((64, 200), "ULTRA-HDI FORENSIC TURRET (500x AOI -> 5000x SEM -> 1000x X-SEC):",
           font=vfx.F(vfx.MONO_B, 14), fill=vfx.SLATE)
    tabs = ["[1] 500x OPEN", "[2] 5000x TEETH", "[3] 1000x UV VIA"]
    tw = (W - 148) // 3
    for i, lbl in enumerate(tabs):
        bx = 64 + i * (tw + 10)
        act = (i == trap_idx)
        d.rounded_rectangle((bx, 232, bx + tw, 288), radius=10,
                            fill=(228, 54, 76) if act else (16, 26, 40),
                            outline=vfx.RED if act else (52, 72, 98), width=2)
        bb = d.textbbox((0, 0), lbl, font=vfx.F(vfx.MONO_B, 15))
        d.text((bx + (tw - (bb[2] - bb[0])) // 2, 250), lbl,
               font=vfx.F(vfx.MONO_B, 15), fill=vfx.WHITE if act else vfx.SLATE)

    vw, vh = W - 84, 962
    spec = vfx.render_act3_forensic_specimen(vw, vh, trap_idx, loc_u, t)
    im.paste(spec, (42, 322))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((42, 322, W - 42, 322 + vh), radius=14, outline=vfx.RED, width=3)

    cards = [
        ("TRAP #1 · 500x SUBTRACTIVE OVER-ETCH OPEN CIRCUIT",
         "25/25 um violates the 50/50 um subtractive acid-etch factory floor!",
         "ACTUAL TOP WIDTH",    "2.3 um RAZOR NECK -> AOI OPEN SCRAP!",
         "FIELD SYMPTOM",       "HIGH SCRAP + +-10% Z0 DRIFT ON BGA ESCAPE"),
        ("TRAP #2 · 5000x FE-SEM DENDRITIC FOIL TEETH",
         "16 GHz skin depth (0.54 um) crawls across 5 um rough copper teeth!",
         "ROUGHNESS FACTOR",    "Kr = 1.89x (+89% CONDUCTOR LOSS!)",
         "FIELD SYMPTOM",       "10.63 dB LOSS OVER 4 in -> CLOSED PAM4 EYE"),
        ("TRAP #3 · 1000x UV-LASER MICROVIA GLASS DEFLECTION",
         "Coarse 2116 E-glass bounces the 355 nm UV beam off thick bundles!",
         "CAPTURE RING FAIL",   "30 um < 50 um SUBTRACTIVE CLASS 3 FLOOR",
         "FIELD SYMPTOM",       "CROOKED HOURGLASS VIA CRACKS IN REFLOW!"),
    ]
    ct, sub, k1, v1, k2, v2 = cards[trap_idx]
    cy0, cy1 = 1304, 1742
    d.rounded_rectangle((42, cy0, W - 42, cy1), radius=18, fill=(10, 16, 26), outline=(140, 44, 58), width=2)
    d.text((68, cy0 + 22), ct, font=vfx.F(vfx.MONO_B, 19), fill=vfx.RED)
    d.text((68, cy0 + 58), sub, font=vfx.F(vfx.FONT_B, 23), fill=vfx.WHITE)
    for row_i, (kk, vv, vc) in enumerate([
        ("IPC-6012F UHDI SPEC", "mSAP >=85 deg · ABF / 1037 · Ring >=25 um", vfx.GREEN),
        (k1, v1, vfx.RED),
        (k2, v2, vfx.AMBER),
    ]):
        ry = cy0 + 114 + row_i * 98
        d.rounded_rectangle((68, ry, W - 68, ry + 78), radius=10, fill=(15, 24, 38), outline=(44, 62, 88), width=1)
        d.text((88, ry + 26), kk, font=vfx.F(vfx.MONO_B, 16), fill=vfx.SLATE)
        vb = d.textbbox((0, 0), vv, font=vfx.F(vfx.MONO_B, 15))
        d.text((W - 88 - (vb[2] - vb[0]), ry + 26), vv, font=vfx.F(vfx.MONO_B, 15), fill=vc)
    return im


def render_shot_4(tl: float, t: float) -> Image.Image:
    im = Image.new("RGB", (W, H), vfx.DARKBG)
    d = ImageDraw.Draw(im)

    if tl < 35.8:
        step_idx, u = 0, vfx.smoothstep(2.0, 12.0, tl)
        st = vfx.blend_state("reva", "eco1", u)
        st_lbl, st_col = "ECO #1: 88 deg (GLASS WARN)", vfx.AMBER
        expl = "ECO #1: 20 um mSAP -> 88 deg walls & 3 trk/ch, yet 2116 glass WARNS!"
    elif tl < 52.2:
        step_idx, u = 1, vfx.smoothstep(36.5, 44.5, tl)
        st = vfx.blend_state("eco1", "eco2", u)
        st_lbl, st_col = "ECO #2: Kr 1.23x (-3.96 dB)", vfx.CYAN
        expl = "ECO #2: 15 um smooth mSAP seed -> dZ0 +1.9 Ohm & -3.96 dB saved!"
    else:
        step_idx, u = 2, vfx.smoothstep(52.8, 59.5, tl)
        st = vfx.blend_state("eco2", "revb", u)
        st_lbl, st_col = "REV B: 0 WARNS PASS!", vfx.GREEN
        expl = "REV B: Glassless ABF GX92 + 50 um UV via -> 8.10 dB · 3L PASS!"

    d.rounded_rectangle((42, 186, W - 42, 368), radius=16, fill=(10, 16, 26), outline=(52, 74, 106), width=2)
    d.text((64, 200), "3-STEP REAL-LAB UHDI ECO WORKSTATION (SYNCED TO TOOLKIT CASE-21):",
           font=vfx.F(vfx.MONO_B, 14), fill=vfx.CYAN)
    eco_tabs = ["[1] 20 um mSAP", "[2] 15 um Smooth", "[3] ABF GX92 Via"]
    tw = (W - 148) // 3
    for i, lbl in enumerate(eco_tabs):
        bx = 64 + i * (tw + 10)
        act = (i == step_idx)
        c_fill = (20, 198, 128) if (act and i == 2) else ((240, 152, 34) if act else (16, 26, 40))
        d.rounded_rectangle((bx, 230, bx + tw, 286), radius=10, fill=c_fill,
                            outline=st_col if act else (52, 72, 98), width=2)
        bb = d.textbbox((0, 0), lbl, font=vfx.F(vfx.MONO_B, 15))
        d.text((bx + (tw - (bb[2] - bb[0])) // 2, 248), lbl,
               font=vfx.F(vfx.MONO_B, 15), fill=(6, 14, 20) if act else vfx.SLATE)
    d.text((64, 304), expl, font=vfx.F(vfx.FONT_B, 19), fill=vfx.WHITE)
    d.text((64, 336), f"LIVE UHDI: {st['wall_deg']:.0f} deg | Top {st['w_top']:.1f} um | dZ +{st['dz_ohm']:.1f} Ohm | -{st['loss_db']:.2f} dB @ 16G",
           font=vfx.F(vfx.MONO_B, 14), fill=vfx.GOLD)

    vw, vh = W - 84, 1002
    stage_im = vfx.render_act4a_eco_stage(vw, vh, step_idx, u, t)
    im.paste(stage_im, (42, 384))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((42, 384, W - 42, 384 + vh), radius=14, outline=st_col, width=3)

    draw_uhdi_scorecard(im, 1404, st, st_lbl, st_col)
    return im


def render_shot_5(tl: float, t: float) -> Image.Image:
    bad_im  = vfx.load_plate("uhdi_s2_trapezoid_cross_sec.png")
    good_im = vfx.load_plate("uhdi_s4_msap_rect_cross_sec.png")
    sp = 0.50 + 0.36 * math.cos(tl * 0.56)
    im = vfx.render_split_caliper_uhdi(bad_im, good_im, sp)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((42, 186, W - 42, 326), radius=16, fill=(9, 15, 25), outline=vfx.GREEN, width=2)
    d.text((66, 202), "PIXEL-LOCKED 1000x IPC-TM-650 REAL HARDWARE PROOF:", font=vfx.F(vfx.MONO_B, 15), fill=vfx.GREEN)
    d.text((66, 232), "72 deg Acid Trapezoid -> 88 deg Vertical mSAP Walls!", font=vfx.F(vfx.FONT_B, 24), fill=vfx.WHITE)
    d.text((66, 276), "dZ0: +9.6 -> +1.9 Ohm  |  Escape: 1 -> 3 trk/ch  |  8.10 dB PASS!",
           font=vfx.F(vfx.MONO_B, 15), fill=vfx.CYAN)

    st = vfx.blend_state("revb", "revb", 1.0)
    draw_uhdi_scorecard(im, 1404, st, "VERIFIED REV B: PASS!", vfx.GREEN)
    return im


def render_shot_6(tl: float, t: float) -> Image.Image:
    bg = vfx.load_plate("uhdi_s5_hero_uhdi_substrate.png")
    arr = np.asarray(bg, dtype=np.float32) * 0.42
    im = Image.fromarray(arr.astype(np.uint8))
    d = ImageDraw.Draw(im)

    d.rounded_rectangle((42, 186, W - 42, 1344), radius=20, fill=(9, 15, 25), outline=vfx.GOLD, width=2)
    vfx.draw_pill_vfx(d, 64, 210, "SAVE & BOOKMARK · 7 ULTRA-HDI mSAP RULES",
                      bg=(34, 24, 10), fg=vfx.GOLD, outline=vfx.GOLD, font=vfx.F(vfx.MONO_B, 16))
    d.text((68, 294), "PARAMETER", font=vfx.F(vfx.MONO_B, 16), fill=vfx.SLATE)
    d.text((406, 294), "SAFE TARGET (PASS)", font=vfx.F(vfx.MONO_B, 16), fill=vfx.GREEN)
    d.text((730, 294), "DANGER ZONE", font=vfx.F(vfx.MONO_B, 16), fill=vfx.RED)
    d.line((64, 326, W - 64, 326), fill=(52, 72, 98), width=2)

    rows = [
        ("1. Fab Process",    "mSAP (<50/50 um)",       "Subtractive Etch"),
        ("2. Plated Copper",  "15-20 um (88 deg wall)", "35 um 1 oz (72 deg)"),
        ("3. Roughness Kr",   "Smooth Seed (Kr 1.23)",  "STD Matte (Kr 1.89)"),
        ("4. Dielectric",     "ABF GX92 / 1037 Spread", "Coarse 2116 Glass"),
        ("5. UV Microvia",    "50 um Drill (AR <=0.8)", "Glass Deflection"),
        ("6. Capture Ring",   ">= 25 um (mSAP Cl.3)",   "<25 um Breakout"),
        ("7. Fine-Line DC",   "<=0.10 A (IPC-2152)",    "0.25 A Overload"),
    ]
    for i, (prm, safe, bad) in enumerate(rows):
        vis = vfx.smoothstep(i * 0.45, i * 0.45 + 0.55, tl)
        if vis <= 0.02:
            continue
        ry = 344 + i * 116
        d.rounded_rectangle((64, ry, W - 64, ry + 96), radius=12, fill=(13, 21, 34), outline=(42, 60, 86), width=1)
        d.text((84, ry + 32), prm, font=vfx.F(vfx.FONT_B, 22), fill=vfx.WHITE)
        d.text((406, ry + 34), safe, font=vfx.F(vfx.MONO_B, 16), fill=vfx.GREEN)
        d.text((730, ry + 34), bad, font=vfx.F(vfx.MONO_B, 16), fill=vfx.RED)

    cta_y = 1384
    d.rounded_rectangle((42, cta_y, W - 42, 1732), radius=20, fill=(11, 20, 34), outline=vfx.CYAN, width=3)
    vfx.draw_pill_vfx(d, 68, cta_y + 24, "INTERACTIVE LAB · AUDIT YOUR mSAP STACKUP & BGA ESCAPE",
                      bg=(8, 36, 40), fg=vfx.CYAN, outline=vfx.CYAN, font=vfx.F(vfx.MONO_B, 15))
    d.text((68, cta_y + 84), "PCB Engineering Toolkit 3D v10.0", font=vfx.F(vfx.FONT_B, 34), fill=vfx.WHITE)
    d.text((68, cta_y + 136), "CASE-21 · Ultra-HDI mSAP Designer (ext_uhdi_msap.js)",
           font=vfx.F(vfx.MONO_B, 17), fill=vfx.GOLD)
    d.text((68, cta_y + 180), "Step Rev A -> ECO #1 -> ECO #2 -> Rev B + live 3D mSAP!",
           font=vfx.F(vfx.FONT_R, 22), fill=(210, 224, 240))
    vfx.draw_pill_vfx(d, 68, cta_y + 248, "88 deg WALLS", bg=(8, 40, 24), fg=vfx.GREEN, outline=vfx.GREEN, font=vfx.F(vfx.MONO_B, 15))
    vfx.draw_pill_vfx(d, 286, cta_y + 248, "3 TRK/CH PASS", bg=(8, 40, 24), fg=vfx.GREEN, outline=vfx.GREEN, font=vfx.F(vfx.MONO_B, 15))
    vfx.draw_pill_vfx(d, 514, cta_y + 248, "?case=21", bg=(30, 24, 10), fg=vfx.GOLD, outline=vfx.GOLD, font=vfx.F(vfx.MONO_B, 15))
    return im


def render_golden_sonar_outro(tl: float) -> Image.Image:
    im = Image.new("RGB", (W, H), (5, 8, 14))
    cx, cy = W // 2, H // 2

    def _rings(gd, s):
        scx, scy = int(cx * s), int(cy * s)
        for k in range(4):
            phase = (tl * 0.55 + k * 0.25) % 1.0
            r = int((110 + phase * 390) * s)
            fade = (1.0 - phase) ** 1.4
            col = (int(221 * fade), int(187 * fade), int(131 * fade))
            gd.ellipse((scx - r, scy - r, scx + r, scy + r), outline=col, width=max(2, int(6 * s)))
        fw = int(420 * s * vfx.smoothstep(0.0, 1.2, tl))
        gd.line((scx - fw, scy, scx + fw, scy), fill=vfx.GOLD, width=max(2, int(5 * s)))

    im = vfx.add_glow_layer(im, _rings, blur_r=18.0, gain=0.95)
    d = ImageDraw.Draw(im)
    d.ellipse((cx - 190, cy - 190, cx + 190, cy + 190), outline=vfx.GOLD, width=3)
    t_brand = "SMTINSIDER"
    bb = d.textbbox((0, 0), t_brand, font=vfx.F(vfx.FONT_B, 68))
    d.text((cx - (bb[2] - bb[0]) // 2, cy - 52), t_brand, font=vfx.F(vfx.FONT_B, 68), fill=vfx.WHITE)
    t_sub = "HARDWARE ENGINEERING PHYSICS"
    bs = d.textbbox((0, 0), t_sub, font=vfx.F(vfx.MONO_B, 20))
    d.text((cx - (bs[2] - bs[0]) // 2, cy + 32), t_sub, font=vfx.F(vfx.MONO_B, 20), fill=vfx.GOLD)
    t_tag = "IPC-6012F · UHDI mSAP LAB · CASE-21"
    bt = d.textbbox((0, 0), t_tag, font=vfx.F(vfx.MONO_B, 17))
    d.text((cx - (bt[2] - bt[0]) // 2, cy + 72), t_tag, font=vfx.F(vfx.MONO_B, 17), fill=vfx.CYAN)
    return im


SHOT_FNS = [render_shot_0, render_shot_1, render_shot_2, render_shot_3, render_shot_4, render_shot_5, render_shot_6]


def render_shot_frame(shot_idx: int, t: float) -> Image.Image:
    sh = SHOTS[shot_idx]
    tl = max(0.0, t - sh["t0"])
    im = SHOT_FNS[shot_idx](tl, t)
    draw_top_header(im, sh["act_tag"], sh["title"], t / OUTRO_START)
    draw_caption_bar(im, t)
    return im


def render_frame_at(t: float) -> Image.Image:
    if t >= OUTRO_START:
        tl = t - OUTRO_START
        outro = render_golden_sonar_outro(tl)
        if tl < 1.20:
            u = vfx.smoothstep(0.0, 1.20, tl)
            prev = render_shot_frame(6, OUTRO_START - 0.02)
            outro = Image.blend(prev, outro, u)
        if t > TOTAL_DUR - 0.60:
            fade = 1.0 - vfx.smoothstep(TOTAL_DUR - 0.60, TOTAL_DUR, t)
            outro = Image.fromarray((np.asarray(outro, dtype=np.float32) * fade).astype(np.uint8))
        return outro

    idx = 0
    for i, sh in enumerate(SHOTS):
        if sh["t0"] <= t < sh["t1"]:
            idx = i
            break
    else:
        idx = len(SHOTS) - 1

    im = render_shot_frame(idx, t)
    if idx < len(SHOTS) - 1:
        t_edge = SHOTS[idx]["t1"]
        if t >= t_edge - TRANS_DUR * 0.5:
            u = vfx.smoothstep(t_edge - TRANS_DUR * 0.5, t_edge + TRANS_DUR * 0.5, t)
            nxt = render_shot_frame(idx + 1, t_edge + 0.02)
            im = Image.blend(im, nxt, u)
    elif idx > 0:
        t_edge = SHOTS[idx]["t0"]
        if t < t_edge + TRANS_DUR * 0.5:
            u = vfx.smoothstep(t_edge - TRANS_DUR * 0.5, t_edge + TRANS_DUR * 0.5, t)
            prv = render_shot_frame(idx - 1, t_edge - 0.02)
            im = Image.blend(prv, im, u)

    if t < 0.45:
        fade = vfx.smoothstep(0.0, 0.45, t)
        im = Image.fromarray((np.asarray(im, dtype=np.float32) * fade).astype(np.uint8))
    return im


# =============================================================================
# 48 kHz STEREO AUDIO MIXER (2-Pass Broadcast -14.0 LUFS, TP <= -2.0 dBFS!)
# =============================================================================
def _load_wav_48k(path: str, sr_out: int = 48000) -> np.ndarray:
    with wave.open(path, "rb") as wf:
        sr, n, ch = wf.getframerate(), wf.getnframes(), wf.getnchannels()
        raw = np.frombuffer(wf.readframes(n), dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        raw = raw.reshape(-1, ch).mean(axis=1)
    if sr != sr_out:
        new_n = int(round(len(raw) * sr_out / sr))
        raw = np.interp(np.linspace(0.0, 1.0, new_n), np.linspace(0.0, 1.0, len(raw)), raw).astype(np.float32)
    return raw


def _synth_sfx(kind: str, sr: int = 48000) -> np.ndarray:
    if kind == "ui_click":
        n = int(sr * 0.09); tt = np.arange(n, dtype=np.float32) / sr
        return (np.sin(2 * np.pi * 1350 * tt) * np.exp(-tt * 65.0) * 0.45).astype(np.float32)
    if kind == "turret":
        n = int(sr * 0.22); tt = np.arange(n, dtype=np.float32) / sr
        s = np.sin(2 * np.pi * 520 * tt) * np.exp(-tt * 38.0) * 0.35
        s += np.sin(2 * np.pi * 1650 * np.maximum(0, tt - 0.06)) * np.exp(-np.maximum(0, tt - 0.06) * 55.0) * 0.30
        return s.astype(np.float32)
    if kind == "vna_ping":
        n = int(sr * 0.38); tt = np.arange(n, dtype=np.float32) / sr
        f = 720.0 + 1850.0 * (tt / 0.38)
        return (np.sin(2 * np.pi * f * tt) * np.exp(-tt * 9.0) * 0.32).astype(np.float32)
    if kind == "whoosh":
        n = int(sr * 0.42); tt = np.arange(n, dtype=np.float32) / sr
        rng = np.random.default_rng(821)
        env = np.sin(np.pi * tt / 0.42) ** 1.5
        s = (rng.normal(0, 1, n) * 0.14 + np.sin(2 * np.pi * (140 + 260 * tt) * tt) * 0.18) * env
        return s.astype(np.float32)
    if kind == "sonar":
        n = int(sr * 4.5); tt = np.arange(n, dtype=np.float32) / sr
        chord = sum(np.sin(2 * np.pi * f * tt) * a for f, a in
                    [(146.83, 0.22), (220.0, 0.18), (277.18, 0.15), (329.63, 0.14), (440.0, 0.12), (659.25, 0.08)])
        env = (1.0 - np.exp(-tt * 8.0)) * np.exp(-tt * 0.65)
        return (chord * env * 0.72).astype(np.float32)
    return np.zeros(1, dtype=np.float32)


def build_audio_master(out_wav: str) -> str:
    sr = 48000
    n_tot = int(round(TOTAL_DUR * sr))
    tt = np.arange(n_tot, dtype=np.float32) / sr

    pad = (0.28 * np.sin(2 * np.pi * 55.0 * tt)
           + 0.20 * np.sin(2 * np.pi * 110.0 * tt + 0.4)
           + 0.14 * np.sin(2 * np.pi * 164.81 * tt + 1.1)
           + 0.08 * np.sin(2 * np.pi * 246.94 * tt)) * (0.72 + 0.28 * np.sin(2 * np.pi * 0.11 * tt))
    pad *= 0.052

    vo_track = np.zeros(n_tot, dtype=np.float32)
    for t0, fn in VO_SCHEDULE:
        clip = _load_wav_48k(os.path.join(AUDIO_DIR, fn), sr)
        i0 = int(round(t0 * sr))
        i1 = min(n_tot, i0 + len(clip))
        if i1 > i0:
            vo_track[i0:i1] += clip[:i1 - i0]

    vo_env = np.convolve(np.abs(vo_track), np.ones(sr // 8, dtype=np.float32) / (sr // 8), mode="same")
    duck = np.clip(1.0 - vo_env * 4.5, 0.36, 1.0)
    mix_l = vo_track * 0.96 + pad * duck
    mix_r = vo_track * 0.96 + pad * duck * 0.98

    for t0, kind, gain in SFX_EVENTS:
        sfx = _synth_sfx(kind, sr) * gain
        i0 = int(round(t0 * sr))
        i1 = min(n_tot, i0 + len(sfx))
        if i1 > i0:
            mix_l[i0:i1] += sfx[:i1 - i0]
            mix_r[i0:i1] += sfx[:i1 - i0] * 0.94

    fade_n = int(sr * 0.8)
    mix_l[-fade_n:] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)
    mix_r[-fade_n:] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)

    stereo = np.stack([mix_l, mix_r], axis=1)
    peak = float(np.max(np.abs(stereo))) + 1e-6
    if peak > 0.88:
        stereo *= (0.88 / peak)
    pcm = np.clip(stereo * 32767.0, -32767, 32767).astype(np.int16)
    os.makedirs(os.path.dirname(out_wav), exist_ok=True)
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())

    r1 = subprocess.run([FFMPEG, "-y", "-i", out_wav, "-af", "loudnorm=I=-14.0:TP=-2.6:LRA=7.0:print_format=json",
                         "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r'\{[^{}]*"input_i"[^{}]*\}', r1.stderr, re.S)
    j = json.loads(m.group(0))
    af = (f"loudnorm=I=-14.0:TP=-2.6:LRA=7.0:measured_I={j['input_i']}:measured_LRA={j['input_lra']}"
          f":measured_TP={j['input_tp']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    print(f"[AUDIO] Mixed {TOTAL_DUR:.2f}s stereo master -> {out_wav} (2-pass loudnorm TP=-2.6 ready)")
    return af


def _worker_frame(idx: int) -> bytes:
    return render_frame_at(idx / float(FPS)).tobytes()


def run_preview():
    times = [
        2.5, 14.0,
        34.0, 62.0,
        78.0, 99.0,
        115.0, 129.0,
        152.0, 180.0,
        196.0, 202.0,
        207.5, 228.0,
        242.0, 252.5,
    ]
    tw, th = 540, 960
    for s_idx, group in enumerate([times[:8], times[8:]], start=1):
        sheet = Image.new("RGB", (tw * 4, th * 2), (4, 7, 12))
        for i, tt in enumerate(group):
            fr = render_frame_at(tt).resize((tw, th), Image.Resampling.LANCZOS)
            sheet.paste(fr, ((i % 4) * tw, (i // 4) * th))
        outp = os.path.join(BASE_DIR, f"preview_sheet_v2_{s_idx}.jpg")
        sheet.save(outp, quality=88)
    print(f"[PREVIEW] Saved preview_sheet_v2_1.jpg & preview_sheet_v2_2.jpg ({len(times)} frames)")


def run_render():
    os.makedirs(BUILD_DIR, exist_ok=True)
    raw_wav = os.path.join(BUILD_DIR, "mix_raw.wav")
    af_2pass = build_audio_master(raw_wav)

    cmd = [
        FFMPEG, "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", raw_wav,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "16",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-af", af_2pass,
        OUT_MP4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    workers = max(1, min(2, (os.cpu_count() or 2)))
    t_start = time.time()
    print(f"[RENDER] Starting {N_FRAMES} frames ({TOTAL_DUR:.2f}s) with {workers} worker(s)...", flush=True)
    with mp.Pool(processes=workers) as pool:
        for i, buf in enumerate(pool.imap(_worker_frame, range(N_FRAMES), chunksize=12)):
            proc.stdin.write(buf)
            if (i + 1) % 600 == 0 or i == 0 or i == N_FRAMES - 1:
                el = max(0.1, time.time() - t_start)
                fps = (i + 1) / el
                eta = (N_FRAMES - i - 1) / max(0.1, fps)
                print(f"[RENDER] {i+1:5d}/{N_FRAMES} ({100*(i+1)/N_FRAMES:5.1f}%) · {fps:5.1f} fps · ETA {eta:5.0f}s", flush=True)
    proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", errors="ignore")
    rc = proc.wait()
    if rc != 0:
        print(err[-2000:])
        raise RuntimeError(f"ffmpeg failed with rc={rc}")
    sz = os.path.getsize(OUT_MP4) / (1024 * 1024)
    print(f"[DONE] Rendered {OUT_MP4} ({sz:.2f} MiB) in {time.time() - t_start:.1f}s")


if __name__ == "__main__":
    if "--render" in sys.argv:
        run_render()
    else:
        run_preview()
