"""
SMTInsider — Reel #22 v2: EMI Shield Can Slot Antenna, Waveguide Vents & Via Fence
==================================================================================
Cinema-Interactive v6.0 ("Real-Lab Cinema") — 100% Photorealistic Lab Plates +
Live 6 GHz CISPR 32 / FCC 15B Spectrum Analyzer (ZERO 2D Cartoons Anywhere!).

Usage:
  PYTHONPATH=/tmp/c2v-tools python3 demos/reel_emi_shield/build_reel_emi_shield_v2.py --preview
  PYTHONPATH=/tmp/c2v-tools python3 demos/reel_emi_shield/build_reel_emi_shield_v2.py --render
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
import emi_v2_vfx_sim as vfx

W, H = 1080, 1920
FPS = 30
FFMPEG = "/tmp/c2v-bin/ffmpeg"
AUDIO_DIR = os.path.join(BASE_DIR, "audio_v2")
BUILD_DIR = os.path.join(BASE_DIR, "build_v2")
OUT_MP4 = os.path.join(BASE_DIR, "SMTInsider_EMI_Shield_Can_Slots_v2_9x16.mp4")

# =============================================================================
# LOCKED TIMELINE (Synced 1:1 to voice-00 audio_v2/ WAV durations)
# =============================================================================
TOTAL_DUR = 244.60
OUTRO_START = 238.70
N_FRAMES = int(round(TOTAL_DUR * FPS))
TRANS_DUR = 0.84

SHOTS = [
    dict(id=0, t0=0.00,   t1=29.20,  act_tag="ACT 1 · EMC FAIL",   title="ONE 30 mm SLOT KILLS SHIELD!"),
    dict(id=1, t0=29.20,  t1=70.80,  act_tag="ACT 2 · 6 GHz LAB",  title="SLOTS ARE HALF-WAVE ANTENNAS"),
    dict(id=2, t0=70.80,  t1=89.60,  act_tag="ACT 2 · H-PROBE",    title="ANECHOIC NEAR-FIELD HOTSPOT"),
    dict(id=3, t0=89.60,  t1=134.60, act_tag="ACT 3 · 3 TRAPS",    title="3 DEADLY SHIELD CAN TRAPS"),
    dict(id=4, t0=134.60, t1=194.20, act_tag="ACT 4 · 3 ECOs",     title="WAVEGUIDE VENTS + lam/20 VIAS"),
    dict(id=5, t0=194.20, t1=206.40, act_tag="ACT 4 · PROOF",      title="REAL SHIELD SPLIT-CALIPER"),
    dict(id=6, t0=206.40, t1=238.70, act_tag="ACT 5 · CHEATSHEET", title="7 EMI SHIELDING CAN RULES"),
]

VO_SCHEDULE = [
    (0.40,   "vo_01_hook.wav"),
    (29.80,  "vo_02_physics.wav"),
    (90.20,  "vo_03_traps.wav"),
    (135.20, "vo_04_fix.wav"),
    (207.00, "vo_05_rule.wav"),
]

CAPTIONS = [
    (0.40,   8.30,  "Solid 0.25 mm nickel-silver lid gives >600 dB SE..."),
    (8.40,   19.60, "Cut ONE 30 mm cooling slot -> 0 dB SE @ 5 GHz (+46 dB!)"),
    (19.80,  28.40, "How one vent turns a Faraday cage into a slot antenna:"),
    (29.80,  44.00, "Leakage depends on LONGEST linear dimension (not area)!"),
    (44.20,  57.50, "At 5 GHz, lam/2 = 30 mm -> eddy currents drive a dipole!"),
    (57.80,  70.50, "SE collapses to 0.0 dB · Emissions surge to 99.9 dBuV/m!"),
    (70.80,  89.00, "Gold H-probe: even a 0.1 mm x 30 mm seam radiates @ 5 GHz!"),
    (90.20,  105.6, "TRAP #1: 30 mm lid slot = lam/2 @ 5 GHz (0 dB SE)!"),
    (105.9,  121.4, "TRAP #2 (500x): FR-4 lam/20 = 1.4 mm — sparse vias leak!"),
    (121.7,  134.0, "TRAP #3: Floating clips over traces = monopole antenna!"),
    (135.2,  159.8, "ECO #1: 10x 3 mm vents -> SE 12.6 dB (92 dBuV/m FAIL!)"),
    (160.1,  184.8, "ECO #2: 1.5 mm honeycomb + 10 nF cap -> SE 21.3 dB!"),
    (185.1,  194.0, "REV B: 360 deg + 1.4 mm vias -> 42.7 dBuV/m (+11.3 dB!)"),
    (194.3,  205.8, "99.9 -> 42.7 dBuV/m · CISPR 32 Class B PASS (+11.3 dB)!"),
    (207.0,  223.5, "Slots <lam/20 · 1.5 mm vents · 360 deg · 1.4 mm via fence!"),
    (223.8,  237.9, "Audit your shield can in Toolkit 3D v10.0 — CASE-22!"),
]

SFX_EVENTS = [
    (8.40,   "vna_ping",  0.65),
    (29.20,  "whoosh",    0.55),
    (44.00,  "ui_click",  0.60),
    (70.80,  "whoosh",    0.55),
    (89.60,  "turret",    0.65),
    (105.2,  "turret",    0.60),
    (121.1,  "turret",    0.60),
    (134.6,  "whoosh",    0.60),
    (159.6,  "vna_ping",  0.65),
    (184.6,  "vna_ping",  0.70),
    (194.2,  "whoosh",    0.60),
    (206.4,  "whoosh",    0.55),
    (238.7,  "sonar",     0.85),
]


# =============================================================================
# HUD CHROME & LIVE EMC COMPLIANCE SCORECARD
# =============================================================================
def draw_top_header(im: Image.Image, act_tag: str, title: str, progress: float):
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 168), fill=(7, 11, 18))
    d.line((0, 168, W, 168), fill=(38, 56, 82), width=2)
    d.text((44, 24), "SMTINSIDER · REEL #22 (REAL-LAB)", font=vfx.F(vfx.MONO_B, 17), fill=vfx.GOLD)
    tb = d.textbbox((0, 0), act_tag, font=vfx.F(vfx.MONO_B, 16))
    tw = tb[2] - tb[0]
    vfx.draw_pill_vfx(d, W - 44 - tw - 24, 18, act_tag, bg=(18, 28, 44), fg=vfx.CYAN, outline=vfx.CYAN,
                      font=vfx.F(vfx.MONO_B, 15), pad_x=12, pad_y=5)
    f_sz = 38 if len(title) > 27 else 42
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


def draw_emc_scorecard(im: Image.Image, y0: int, st: dict, status_label: str, status_col):
    d = ImageDraw.Draw(im)
    x0, x1, y1 = 42, W - 42, y0 + 298
    d.rounded_rectangle((x0, y0, x1, y1), radius=18, fill=(9, 15, 25), outline=(48, 72, 102), width=2)
    d.text((x0 + 22, y0 + 18), "CISPR 32 / OTT SHIELD AUDIT (CASE-22 · ext_emi_slot_shield.js)",
           font=vfx.F(vfx.MONO_B, 15), fill=vfx.SLATE)
    sb = d.textbbox((0, 0), status_label, font=vfx.F(vfx.MONO_B, 15))
    sw = sb[2] - sb[0]
    vfx.draw_pill_vfx(d, x1 - 22 - sw - 22, y0 + 12, status_label,
                      bg=(8, 38, 24) if status_col == vfx.GREEN else (52, 10, 16),
                      fg=status_col, outline=status_col, font=vfx.F(vfx.MONO_B, 15), pad_x=11, pad_y=4)

    # Metric 1: Effective Shielding Effectiveness SE (Target >= 20 dB)
    se_col = vfx.GREEN if st["se_db"] >= 20.0 else (vfx.AMBER if st["se_db"] >= 10.0 else vfx.RED)
    my = y0 + 66
    d.text((x0 + 22, my), "EFFECTIVE SHIELDING SE @ 5 GHz (TARGET >= 20 dB)", font=vfx.F(vfx.MONO_B, 15), fill=vfx.WHITE)
    v1 = f"{st['se_db']:.1f} dB (fc {min(st['cutoff_ghz'], 999):.1f} GHz)" if st["se_db"] < 100 else "628 dB (SOLID BARRIER)"
    vb1 = d.textbbox((0, 0), v1, font=vfx.F(vfx.MONO_B, 16))
    d.text((x1 - 22 - (vb1[2] - vb1[0]), my - 2), v1, font=vfx.F(vfx.MONO_B, 16), fill=se_col)
    d.rounded_rectangle((x0 + 22, my + 26, x1 - 22, my + 40), radius=6, fill=(22, 32, 48))
    d.rounded_rectangle((x0 + 22, my + 26, x0 + 22 + int((x1 - x0 - 44) * vfx.clamp(st["se_disp"] / 40.0, 0.04, 1.0)), my + 40),
                        radius=6, fill=se_col)
    lx = x0 + 22 + int((x1 - x0 - 44) * (20.0 / 40.0))
    d.line((lx, my + 22, lx, my + 44), fill=vfx.GOLD, width=3)

    # Metric 2: Radiated Field @ 3 m vs CISPR 32 Class B (54 dBuV/m)
    e_col = vfx.GREEN if st["e_dbuv"] <= 48.0 else (vfx.AMBER if st["e_dbuv"] <= 60.0 else vfx.RED)
    my = y0 + 140
    d.text((x0 + 22, my), "CISPR 32 CLASS B FIELD (LIMIT 54.0 dBuV/m @ 3 m)", font=vfx.F(vfx.MONO_B, 15), fill=vfx.WHITE)
    v2 = f"{st['e_dbuv']:.1f} dBuV/m ({st['margin_db']:+.1f} dB)"
    vb2 = d.textbbox((0, 0), v2, font=vfx.F(vfx.MONO_B, 16))
    d.text((x1 - 22 - (vb2[2] - vb2[0]), my - 2), v2, font=vfx.F(vfx.MONO_B, 16), fill=e_col)
    d.rounded_rectangle((x0 + 22, my + 26, x1 - 22, my + 40), radius=6, fill=(22, 32, 48))
    d.rounded_rectangle((x0 + 22, my + 26, x0 + 22 + int((x1 - x0 - 44) * vfx.clamp(st["e_dbuv"] / 105.0, 0.06, 1.0)), my + 40),
                        radius=6, fill=e_col)
    lx2 = x0 + 22 + int((x1 - x0 - 44) * (54.0 / 105.0))
    d.line((lx2, my + 22, lx2, my + 44), fill=vfx.GOLD, width=3)

    # Metric 3: Aperture Dim · Split Surge · FR-4 Via Fence Pitch (<= 1.40 mm)
    v_col = vfx.GREEN if st["via_mm"] <= 1.5 else (vfx.AMBER if st["via_mm"] <= 9.0 else vfx.RED)
    my = y0 + 214
    d.text((x0 + 22, my), "APERTURE · SPLIT SURGE · FR-4 VIA PITCH (<=1.4 mm)", font=vfx.F(vfx.MONO_B, 15), fill=vfx.WHITE)
    v3 = f"{st['ap_mm']:.1f}mm | +{st['surge_db']:.1f}dB | Via {st['via_mm']:.1f}mm"
    vb3 = d.textbbox((0, 0), v3, font=vfx.F(vfx.MONO_B, 16))
    d.text((x1 - 22 - (vb3[2] - vb3[0]), my - 2), v3, font=vfx.F(vfx.MONO_B, 16), fill=v_col)
    d.rounded_rectangle((x0 + 22, my + 26, x1 - 22, my + 40), radius=6, fill=(22, 32, 48))
    d.rounded_rectangle((x0 + 22, my + 26, x0 + 22 + int((x1 - x0 - 44) * vfx.clamp((16.0 - st["via_mm"]) / 15.0, 0.08, 1.0)), my + 40),
                        radius=6, fill=v_col)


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
    slot_u = vfx.smoothstep(8.40, 9.20, tl)
    im = vfx.render_act1_shield_overlay(slot_u, t)
    d = ImageDraw.Draw(im)

    px0, py0, px1, py1 = 42, 186, W - 42, 332
    d.rounded_rectangle((px0, py0, px1, py1), radius=16, fill=(9, 14, 24), outline=(56, 82, 114), width=2)
    d.text((px0 + 22, py0 + 16), "INTERACTIVE SHIELD LID TEST (0.25 mm CuNi18Zn20 @ 5.0 GHz):", font=vfx.F(vfx.MONO_B, 15), fill=vfx.SLATE)
    bw = (px1 - px0 - 60) // 2
    b1 = (px0 + 22, py0 + 54, px0 + 22 + bw, py0 + 116)
    b2 = (px0 + 38 + bw, py0 + 54, px1 - 22, py0 + 116)
    d.rounded_rectangle(b1, radius=10, fill=(20, 198, 128) if slot_u < 0.5 else (16, 26, 40),
                        outline=vfx.GREEN if slot_u < 0.5 else (52, 72, 98), width=2)
    d.rounded_rectangle(b2, radius=10, fill=(228, 54, 76) if slot_u >= 0.5 else (16, 26, 40),
                        outline=vfx.RED if slot_u >= 0.5 else (52, 72, 98), width=2)
    t1, t2 = "SOLID LID (628 dB SE!)", "CUT 30 mm SLOT! (0 dB!)"
    d.text(((b1[0] + b1[2] - d.textbbox((0, 0), t1, font=vfx.F(vfx.MONO_B, 18))[2]) // 2, b1[1] + 20),
           t1, font=vfx.F(vfx.MONO_B, 18), fill=(6, 14, 20) if slot_u < 0.5 else vfx.SLATE)
    d.text(((b2[0] + b2[2] - d.textbbox((0, 0), t2, font=vfx.F(vfx.MONO_B, 18))[2]) // 2, b2[1] + 20),
           t2, font=vfx.F(vfx.MONO_B, 18), fill=vfx.WHITE if slot_u >= 0.5 else vfx.SLATE)

    if 7.2 <= tl <= 9.3:
        cu = vfx.smoothstep(7.2, 8.35, tl)
        vfx.draw_cursor(d, vfx.lerp(b1[0] + bw * 0.5, b2[0] + bw * 0.5, cu), b1[1] + 34, clicking=(8.3 <= tl <= 8.8))

    if slot_u < 0.5:
        st = vfx.blend_state("solid", "solid", 1.0)
        draw_emc_scorecard(im, 1404, st, "SOLID LID: 628 dB OK", vfx.GREEN)
    else:
        st = vfx.blend_state("reva", "reva", 1.0)
        draw_emc_scorecard(im, 1404, st, "RESONANT FAIL: 0 dB!", vfx.RED)
    return im


def render_shot_1(tl: float, t: float) -> Image.Image:
    im = Image.new("RGB", (W, H), vfx.DARKBG)
    d = ImageDraw.Draw(im)

    slot_u = vfx.smoothstep(13.5, 25.0, tl)
    l_mm = vfx.lerp(0.0, 30.0, slot_u)

    d.rounded_rectangle((42, 186, W - 42, 316), radius=16, fill=(10, 16, 26), outline=(52, 74, 106), width=2)
    d.text((64, 202), "REAL NICKEL-SILVER SHIELD + LIVE 6 GHz CISPR 32 SPECTRUM:", font=vfx.F(vfx.MONO_B, 15), fill=vfx.CYAN)
    col = vfx.RED if slot_u > 0.45 else vfx.GREEN
    kx, ky = draw_slider_row(d, 64, 240, W - 64, "LINEAR SLOT LENGTH L (mm @ 5.0 GHz)",
                             f"{l_mm:.1f} mm ({'lam/2 DIPOLE!' if slot_u > 0.5 else 'SOLID SHIELD'})",
                             l_mm / 30.0, col)
    if 12.5 <= tl <= 26.0:
        vfx.draw_cursor(d, kx, ky + 6, clicking=(13.5 <= tl <= 25.0))

    vw, vh = W - 84, 1054
    bench = vfx.render_act2a_slot_spectrum_bench(vw, vh, slot_u=slot_u, t=t)
    im.paste(bench, (42, 330))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((42, 330, W - 42, 330 + vh), radius=14, outline=col, width=3)

    st = vfx.blend_state("solid", "reva", slot_u)
    draw_emc_scorecard(im, 1404, st, "SLOT ANTENNA: 0 dB!" if slot_u > 0.5 else "SOLID SHIELD: PASS", col)
    return im


def render_shot_2(tl: float, t: float) -> Image.Image:
    im = Image.new("RGB", (W, H), vfx.DARKBG)
    d = ImageDraw.Draw(im)

    u = vfx.clamp(tl / 18.8, 0.0, 1.0)
    d.rounded_rectangle((42, 186, W - 42, 316), radius=16, fill=(10, 16, 26), outline=(140, 44, 58), width=2)
    d.text((64, 202), "REAL ANECHOIC CHAMBER · NEAR-FIELD H-PROBE VERIFICATION:", font=vfx.F(vfx.MONO_B, 15), fill=vfx.RED)
    d.text((64, 236), "Longest Linear Dimension L Dominates (NOT Hole Area!)", font=vfx.F(vfx.FONT_B, 25), fill=vfx.WHITE)
    d.text((64, 276), "Even a hairline 0.1 mm x 30 mm seam resonates at f_res = c/(2L) = 5.0 GHz!",
           font=vfx.F(vfx.MONO_B, 15), fill=vfx.GOLD)

    vw, vh = W - 84, 1054
    bench = vfx.render_act2b_hprobe_chamber_bench(vw, vh, u=u, t=t)
    im.paste(bench, (42, 330))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((42, 330, W - 42, 330 + vh), radius=14, outline=vfx.RED, width=3)

    st = vfx.blend_state("reva", "reva", 1.0)
    draw_emc_scorecard(im, 1404, st, "H-PROBE PEAK: +45.9 dB!", vfx.RED)
    return im


def render_shot_3(tl: float, t: float) -> Image.Image:
    im = Image.new("RGB", (W, H), vfx.DARKBG)
    d = ImageDraw.Draw(im)

    if tl < 15.6:
        trap_idx, loc_u = 0, vfx.clamp(tl / 15.6, 0.0, 1.0)
    elif tl < 31.5:
        trap_idx, loc_u = 1, vfx.clamp((tl - 15.6) / 15.9, 0.0, 1.0)
    else:
        trap_idx, loc_u = 2, vfx.clamp((tl - 31.5) / 13.5, 0.0, 1.0)

    d.rounded_rectangle((42, 186, W - 42, 304), radius=16, fill=(10, 16, 26), outline=(52, 74, 106), width=2)
    d.text((64, 200), "EMC LAB FORENSIC TURRET (MACRO -> 500x X-SEC -> CLIP MACRO):",
           font=vfx.F(vfx.MONO_B, 14), fill=vfx.SLATE)
    tabs = ["[1] 30 mm SLOT", "[2] 500x VIA LEAK", "[3] FLOATING CLIP"]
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
        ("TRAP #1 · HALF-WAVE 30 mm LID COOLING SLOT",
         "Unbroken 30 mm slot interrupts eddy currents and resonates at 5 GHz!",
         "APERTURE SE @ 5 GHz", "0.0 dB (COMPLETE SHIELD COLLAPSE!)",
         "FIELD SYMPTOM",       "99.9 dBuV/m (+45.9 dB OVER CISPR 32B)"),
        ("TRAP #2 · 500x SPARSE PERIMETER VIA FENCE LEAK",
         "Inside FR-4 (Er 4.2), lam/20 @ 5 GHz shrinks to just 1.40 mm!",
         "ACTUAL VIA GAP",      "10-15 mm (7x-10x TOO WIDE FOR 5 GHz)",
         "FIELD SYMPTOM",       "RF WAVES TUNNEL RIGHT UNDER SHIELD WALL"),
        ("TRAP #3 · FLOATING SPRING CLIPS OVER RF TRACES",
         "Stray capacitance excites ungrounded lid as a monopole antenna!",
         "COUPLING PATH",       "HIGH-Z CLIP SEAM OVER ROUTED TRACES",
         "FIELD SYMPTOM",       "+12 TO +20 dB WORSE THAN NO SHIELD!"),
    ]
    ct, sub, k1, v1, k2, v2 = cards[trap_idx]
    cy0, cy1 = 1304, 1742
    d.rounded_rectangle((42, cy0, W - 42, cy1), radius=18, fill=(10, 16, 26), outline=(140, 44, 58), width=2)
    d.text((68, cy0 + 22), ct, font=vfx.F(vfx.MONO_B, 19), fill=vfx.RED)
    d.text((68, cy0 + 58), sub, font=vfx.F(vfx.FONT_B, 23), fill=vfx.WHITE)
    for row_i, (kk, vv, vc) in enumerate([
        ("CISPR 32 / OTT SPEC", "SE >= 20 dB · Via Pitch <= 1.40 mm · <=54 dBuV/m", vfx.GREEN),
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

    if tl < 24.8:
        step_idx, u = 0, vfx.smoothstep(2.0, 10.5, tl)
        st = vfx.blend_state("reva", "eco1", u)
        st_lbl, st_col = "ECO #1: 92.0 dBuV/m FAIL", vfx.AMBER
        expl = "ECO #1: 10x 3 mm circular vents raise SE 0->12.6 dB, yet 92 dBuV/m FAIL!"
    elif tl < 49.8:
        step_idx, u = 1, vfx.smoothstep(25.5, 34.0, tl)
        st = vfx.blend_state("eco1", "eco2", u)
        st_lbl, st_col = "ECO #2: SE 21.3 dB (CM FAIL)", vfx.AMBER
        expl = "ECO #2: 1.5 mm waveguide grid + 10 nF stitch cap -> SE 21.3 dB (fc 117 GHz)!"
    else:
        step_idx, u = 2, vfx.smoothstep(50.5, 56.5, tl)
        st = vfx.blend_state("eco2", "revb", u)
        st_lbl, st_col = "REV B: +11.3 dB PASS!", vfx.GREEN
        expl = "REV B: 360 deg solder + 1.4 mm lam/20 via fence + CM choke -> 42.7 dBuV/m!"

    d.rounded_rectangle((42, 186, W - 42, 368), radius=16, fill=(10, 16, 26), outline=(52, 74, 106), width=2)
    d.text((64, 200), "3-STEP REAL-LAB EMC ECO WORKSTATION (SYNCED TO TOOLKIT CASE-22):",
           font=vfx.F(vfx.MONO_B, 14), fill=vfx.CYAN)
    eco_tabs = ["[1] 10x 3 mm Vents", "[2] 1.5 mm + Cap", "[3] 360 deg + Vias"]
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
    d.text((64, 336), f"LIVE EMC: SE {st['se_db']:.1f} dB | fc {st['cutoff_ghz']:.1f} GHz | E_field {st['e_dbuv']:.1f} dBuV/m ({st['margin_db']:+.1f} dB)",
           font=vfx.F(vfx.MONO_B, 14), fill=vfx.GOLD)

    vw, vh = W - 84, 1002
    stage_im = vfx.render_act4a_eco_stage(vw, vh, step_idx, u, t)
    im.paste(stage_im, (42, 384))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((42, 384, W - 42, 384 + vh), radius=14, outline=st_col, width=3)

    draw_emc_scorecard(im, 1404, st, st_lbl, st_col)
    return im


def render_shot_5(tl: float, t: float) -> Image.Image:
    bad_im  = vfx.load_plate("emi_s1_shield_can_macro.png")
    good_im = vfx.load_plate("emi_s4_waveguide_15mm.png")
    sp = 0.50 + 0.36 * math.cos(tl * 0.56)
    im = vfx.render_split_caliper_shield(bad_im, good_im, sp)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((42, 186, W - 42, 326), radius=16, fill=(9, 15, 25), outline=vfx.GREEN, width=2)
    d.text((66, 202), "PIXEL-LOCKED REAL RF SHIELD HARDWARE PROOF:", font=vfx.F(vfx.MONO_B, 15), fill=vfx.GREEN)
    d.text((66, 232), "1.5 mm Waveguide Grid + 360 deg Frame + lam/20 Via Fence!", font=vfx.F(vfx.FONT_B, 24), fill=vfx.WHITE)
    d.text((66, 276), "SE: 0.0 -> 21.3 dB  |  E_field: 99.9 -> 42.7 dBuV/m (+11.3 dB PASS!)",
           font=vfx.F(vfx.MONO_B, 15), fill=vfx.CYAN)

    st = vfx.blend_state("revb", "revb", 1.0)
    draw_emc_scorecard(im, 1404, st, "VERIFIED REV B: PASS!", vfx.GREEN)
    return im


def render_shot_6(tl: float, t: float) -> Image.Image:
    bg = vfx.load_plate("emi_s5_hero_rf_module.png")
    arr = np.asarray(bg, dtype=np.float32) * 0.36
    im = Image.fromarray(arr.astype(np.uint8))
    d = ImageDraw.Draw(im)

    d.rounded_rectangle((42, 186, W - 42, 1344), radius=20, fill=(9, 15, 25), outline=vfx.GOLD, width=2)
    vfx.draw_pill_vfx(d, 64, 210, "SAVE & BOOKMARK · 7 EMI SHIELDING CAN RULES",
                      bg=(34, 24, 10), fg=vfx.GOLD, outline=vfx.GOLD, font=vfx.F(vfx.MONO_B, 16))
    d.text((68, 294), "PARAMETER", font=vfx.F(vfx.MONO_B, 16), fill=vfx.SLATE)
    d.text((406, 294), "SAFE TARGET (PASS)", font=vfx.F(vfx.MONO_B, 16), fill=vfx.GREEN)
    d.text((730, 294), "DANGER ZONE", font=vfx.F(vfx.MONO_B, 16), fill=vfx.RED)
    d.line((64, 326, W - 64, 326), fill=(52, 72, 98), width=2)

    rows = [
        ("1. Max Aperture L",  "<= lam/20 (<=3 mm @ 5G)", ">= lam/2 (30 mm)"),
        ("2. Vent Geometry",   "1.5 mm Circular Grid",    "Long Rect Slots"),
        ("3. Waveguide Depth", "t/d >= 0.5 (+16-32 dB)",  "Thin Paper Foil"),
        ("4. Shield Frame",    "360 deg Soldered Rim",    "Sparse Snap Clips"),
        ("5. FR-4 Via Fence",  "<= 1.4 mm Pitch (5G)",    "10-15 mm Via Gaps"),
        ("6. Plane Splits",    "Solid GND / 10 nF Cap",   "Unbridged Splits"),
        ("7. Traces Under",    "Route Inner Stripline",   "Surface Under Clips"),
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
    vfx.draw_pill_vfx(d, 68, cta_y + 24, "INTERACTIVE LAB · AUDIT YOUR SHIELD CAN & CISPR 32 MARGIN",
                      bg=(8, 36, 40), fg=vfx.CYAN, outline=vfx.CYAN, font=vfx.F(vfx.MONO_B, 15))
    d.text((68, cta_y + 84), "PCB Engineering Toolkit 3D v10.0", font=vfx.F(vfx.FONT_B, 34), fill=vfx.WHITE)
    d.text((68, cta_y + 136), "CASE-22 · EMI Shield Can & Slot Antenna (ext_emi_slot_shield.js)",
           font=vfx.F(vfx.MONO_B, 17), fill=vfx.GOLD)
    d.text((68, cta_y + 180), "Step Rev A -> ECO #1 -> ECO #2 -> Rev B + live 3D aperture SE!",
           font=vfx.F(vfx.FONT_R, 22), fill=(210, 224, 240))
    vfx.draw_pill_vfx(d, 68, cta_y + 248, "SE: 21.3 dB PASS", bg=(8, 40, 24), fg=vfx.GREEN, outline=vfx.GREEN, font=vfx.F(vfx.MONO_B, 15))
    vfx.draw_pill_vfx(d, 314, cta_y + 248, "MARGIN: +11.3 dB", bg=(8, 40, 24), fg=vfx.GREEN, outline=vfx.GREEN, font=vfx.F(vfx.MONO_B, 15))
    vfx.draw_pill_vfx(d, 562, cta_y + 248, "?case=22", bg=(30, 24, 10), fg=vfx.GOLD, outline=vfx.GOLD, font=vfx.F(vfx.MONO_B, 15))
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
    t_tag = "CISPR 32 · EMI SHIELD LAB · CASE-22"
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
        rng = np.random.default_rng(822)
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

    # Measure pass-1 loudness so pass-2 loudnorm hits -14.0 LUFS / <= -2.0 dBFS True Peak on FIRST try!
    r1 = subprocess.run([FFMPEG, "-y", "-i", out_wav, "-af", "loudnorm=I=-14.0:TP=-2.2:LRA=7.0:print_format=json",
                         "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r'\{[^{}]*"input_i"[^{}]*\}', r1.stderr, re.S)
    j = json.loads(m.group(0))
    af = (f"loudnorm=I=-14.0:TP=-2.2:LRA=7.0:measured_I={j['input_i']}:measured_LRA={j['input_lra']}"
          f":measured_TP={j['input_tp']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    print(f"[AUDIO] Mixed {TOTAL_DUR:.2f}s stereo master -> {out_wav} (2-pass loudnorm ready)")
    return af


def _worker_frame(idx: int) -> bytes:
    return render_frame_at(idx / float(FPS)).tobytes()


def run_preview():
    times = [
        2.5, 14.0,
        34.0, 62.0,
        78.0, 96.0,
        112.0, 127.0,
        148.0, 174.0,
        190.0, 196.0,
        201.0, 224.0,
        233.0, 241.5,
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
