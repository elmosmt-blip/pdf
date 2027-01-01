"""
SMTInsider — Reel #25: 112G PAM4 SerDes Channel, Causal Loss & Backdrill
========================================================================
Cinema-Interactive v6.0 ("Real-Lab Cinema") — 100% Photorealistic Lab Plates +
Live 40 GHz VNA SDD21(f) + Live 112G PAM4 3-Eye Scope (ZERO 2D Cartoons).

Usage:
  PYTHONPATH=/tmp/c2v-tools python3 demos/reel_serdes_112g_pam4/build_reel_serdes_112g_pam4.py --preview
  PYTHONPATH=/tmp/c2v-tools python3 demos/reel_serdes_112g_pam4/build_reel_serdes_112g_pam4.py --render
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

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)
import serdes_vfx_sim as vfx

W, H = 1080, 1920
FPS = 30
FFMPEG = "/tmp/c2v-bin/ffmpeg"
AUDIO_DIR = os.path.join(BASE_DIR, "audio_v2")
BUILD_DIR = os.path.join(BASE_DIR, "build_v2")
OUT_MP4 = os.path.join(BASE_DIR, "SMTInsider_SerDes_112G_PAM4_Channel_v2_9x16.mp4")

# =============================================================================
# LOCKED TIMELINE (Synced 1:1 to voice-00 audio_v2/ WAV durations)
# =============================================================================
TOTAL_DUR = 227.50
OUTRO_START = 221.80
N_FRAMES = int(round(TOTAL_DUR * FPS))
TRANS_DUR = 0.84

SHOTS = [
    dict(id=0, t0=0.00,   t1=26.80,  act_tag="ACT 1 · 112G PAM4",  title="100 OHM IN CAD — EYE SHUT?!"),
    dict(id=1, t0=26.80,  t1=58.80,  act_tag="ACT 2 · 400x VNA",   title="VIA STUBS & 1/4-WAVE NOTCH"),
    dict(id=2, t0=58.80,  t1=90.00,  act_tag="ACT 2 · 1000x SEM",  title="SKIN DEPTH & HURAY LOSS"),
    dict(id=3, t0=90.00,  t1=130.90, act_tag="ACT 3 · 3 TRAPS",    title="3 DEADLY 112G PAM4 TRAPS"),
    dict(id=4, t0=130.90, t1=183.50, act_tag="ACT 4 · 3 ECOs",     title="BACKDRILL + MEG7 + HVLP4"),
    dict(id=5, t0=183.50, t1=197.20, act_tag="ACT 4 · PROOF",      title="REAL HARDWARE SPLIT-CALIPER"),
    dict(id=6, t0=197.20, t1=221.80, act_tag="ACT 5 · CHEATSHEET", title="112G PAM4 CHANNEL RULES"),
]

VO_SCHEDULE = [
    (0.40,   "vo_01_hook.wav"),
    (27.40,  "vo_02_physics.wav"),
    (90.60,  "vo_03_traps.wav"),
    (131.50, "vo_04_fix.wav"),
    (197.80, "vo_05_rule.wav"),
]

CAPTIONS = [
    (0.40,   7.80,  "100 Ohm Zdiff in CAD — 0 DRC errors on 112G PAM4..."),
    (7.90,   17.50, "Yet on 40 GHz VNA, the 4-level eye slams shut!"),
    (17.60,  25.80, "54.5 dB IL @ 26.6 GHz — 26 dB past IEEE 802.3ck!"),
    (27.40,  46.20, "400x X-sec: 28 mil stub = 1/4-wave notch (-1.72 dB)!"),
    (46.50,  58.50, "Backdrill to 6 mil -> via loss drops 66% (0.59 dB)!"),
    (59.00,  75.50, "1000x SEM: 0.4 um skin climbs 1.4 um teeth (K=2.25x)!"),
    (75.80,  89.20, "FR-4 causal loss = 3.87 dB/in -> max reach 3.3 in!"),
    (90.60,  104.0, "TRAP #1 (400x): 28 mil stub creates notch & RL loss!"),
    (104.2,  115.2, "TRAP #2 (1000x): STD foil teeth double conductor IL!"),
    (115.5,  129.8, "TRAP #3 (40G GSG): FR-4 saturates 20 dB CTLE!"),
    (131.5,  150.2, "ECO #1: Backdrill 28->6 mil (FR-4 still 53.3 dB FAIL!)"),
    (150.5,  174.2, "ECO #2: Megtron + HVLP4 -> 28.9 dB (-0.4 dB short!)"),
    (174.5,  183.4, "REV B: 5 mil trace + 8 in -> 23.4 dB (+5.1 dB PASS!)"),
    (183.6,  196.4, "54.5->23.4 dB · RL 24.3 dB · Wide-open 3-eye PAM4!"),
    (197.8,  209.5, "Stub <=8 mil · tanD <=0.002 · HVLP4 · Touchstone!"),
    (209.8,  221.0, "Run your 112G budget in Toolkit 3D v10.0 — CASE-25!"),
]

SFX_EVENTS = [
    (7.90,   "vna_ping",  0.65),
    (26.80,  "whoosh",    0.55),
    (46.80,  "ui_click",  0.60),
    (58.80,  "whoosh",    0.55),
    (75.60,  "ui_click",  0.55),
    (90.00,  "turret",    0.65),
    (104.0,  "turret",    0.60),
    (115.2,  "turret",    0.60),
    (130.9,  "whoosh",    0.60),
    (150.2,  "vna_ping",  0.65),
    (174.2,  "vna_ping",  0.70),
    (183.5,  "whoosh",    0.60),
    (197.2,  "whoosh",    0.55),
    (221.8,  "sonar",     0.85),
]


# =============================================================================
# HUD CHROME & IEEE 802.3ck LIVE SCORECARD
# =============================================================================
def draw_top_header(im: Image.Image, act_tag: str, title: str, progress: float):
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 168), fill=(7, 11, 18))
    d.line((0, 168, W, 168), fill=(38, 56, 82), width=2)
    d.text((44, 24), "SMTINSIDER · REEL #25 (REAL-LAB)", font=vfx.F(vfx.MONO_B, 17), fill=vfx.GOLD)
    tb = d.textbbox((0, 0), act_tag, font=vfx.F(vfx.MONO_B, 16))
    tw = tb[2] - tb[0]
    vfx.draw_pill_vfx(d, W - 44 - tw - 24, 18, act_tag, bg=(18, 28, 44), fg=vfx.CYAN, outline=vfx.CYAN,
                      font=vfx.F(vfx.MONO_B, 15), pad_x=12, pad_y=5)
    d.text((44, 62), title, font=vfx.F(vfx.FONT_B, 42), fill=vfx.WHITE)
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
    ft = vfx.F(vfx.FONT_B, 29)
    bb = d.textbbox((0, 0), txt, font=ft)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    px0, py0, px1, py1 = 42, H - 144, W - 42, H - 48
    d.rounded_rectangle((px0, py0, px1, py1), radius=16, fill=(7, 11, 18), outline=(58, 86, 122), width=2)
    d.text(((W - tw) // 2, py0 + (py1 - py0 - th) // 2 - 2), txt, font=ft, fill=vfx.WHITE)


def draw_serdes_scorecard(im: Image.Image, y0: int, ph: dict, status_label: str, status_col):
    """Live IEEE 802.3ck 106.25G PAM4 Channel Audit Scorecard (synced 1:1 to ext_serdes_channel.js)."""
    d = ImageDraw.Draw(im)
    x0, x1, y1 = 42, W - 42, y0 + 298
    d.rounded_rectangle((x0, y0, x1, y1), radius=18, fill=(9, 15, 25), outline=(48, 72, 102), width=2)
    d.text((x0 + 22, y0 + 18), "IEEE 802.3ck 112G PAM4 AUDIT (CASE-25 · ext_serdes_channel.js)",
           font=vfx.F(vfx.MONO_B, 16), fill=vfx.SLATE)
    sb = d.textbbox((0, 0), status_label, font=vfx.F(vfx.MONO_B, 15))
    sw = sb[2] - sb[0]
    vfx.draw_pill_vfx(d, x1 - 22 - sw - 22, y0 + 12, status_label,
                      bg=(8, 38, 24) if status_col == vfx.GREEN else (52, 10, 16),
                      fg=status_col, outline=status_col, font=vfx.F(vfx.MONO_B, 15), pad_x=11, pad_y=4)

    # Metric 1: Total Insertion Loss @ 26.56 GHz (Limit <= 28.5 dB)
    il_col = vfx.GREEN if ph["passed"] else (vfx.AMBER if ph["total_il"] < 34.0 else vfx.RED)
    my = y0 + 66
    d.text((x0 + 22, my), "TOTAL INSERTION LOSS @ 26.6 GHz (LIMIT <= 28.5 dB)", font=vfx.F(vfx.MONO_B, 15), fill=vfx.WHITE)
    v_str = f"{ph['total_il']:.1f} dB ({ph['headroom']:+.1f} dB)"
    vb = d.textbbox((0, 0), v_str, font=vfx.F(vfx.MONO_B, 17))
    d.text((x1 - 22 - (vb[2] - vb[0]), my - 2), v_str, font=vfx.F(vfx.MONO_B, 17), fill=il_col)
    d.rounded_rectangle((x0 + 22, my + 26, x1 - 22, my + 40), radius=6, fill=(22, 32, 48))
    d.rounded_rectangle((x0 + 22, my + 26, x0 + 22 + int((x1 - x0 - 44) * vfx.clamp(ph["total_il"] / 60.0, 0.04, 1.0)), my + 40),
                        radius=6, fill=il_col)
    # 28.5 dB limit tick
    lx = x0 + 22 + int((x1 - x0 - 44) * (28.5 / 60.0))
    d.line((lx, my + 22, lx, my + 44), fill=vfx.GOLD, width=3)

    # Metric 2: Trace Attenuation / in & Huray Factor
    tr_col = vfx.GREEN if ph["loss_per_in"] <= 1.35 else (vfx.AMBER if ph["loss_per_in"] <= 1.65 else vfx.RED)
    my = y0 + 140
    d.text((x0 + 22, my), "TRACE LOSS / IN & HURAY ROUGHNESS FACTOR", font=vfx.F(vfx.MONO_B, 15), fill=vfx.WHITE)
    v2 = f"{ph['loss_per_in']:.2f} dB/in · K={ph['huray_k']:.2f}x"
    vb2 = d.textbbox((0, 0), v2, font=vfx.F(vfx.MONO_B, 17))
    d.text((x1 - 22 - (vb2[2] - vb2[0]), my - 2), v2, font=vfx.F(vfx.MONO_B, 17), fill=tr_col)
    d.rounded_rectangle((x0 + 22, my + 26, x1 - 22, my + 40), radius=6, fill=(22, 32, 48))
    d.rounded_rectangle((x0 + 22, my + 26, x0 + 22 + int((x1 - x0 - 44) * vfx.clamp(ph["loss_per_in"] / 4.2, 0.04, 1.0)), my + 40),
                        radius=6, fill=tr_col)

    # Metric 3: Via Loss / Return Loss / Max Usable Reach
    rc_col = vfx.GREEN if ph["max_reach"] >= 10.0 else (vfx.AMBER if ph["max_reach"] >= 7.5 else vfx.RED)
    my = y0 + 214
    d.text((x0 + 22, my), "VIA LOSS · RETURN LOSS · MAX REACH", font=vfx.F(vfx.MONO_B, 15), fill=vfx.WHITE)
    v3 = f"Via {ph['via_loss']:.2f} dB | RL {ph['rl_db']:.1f} dB | {ph['max_reach']:.1f} in"
    vb3 = d.textbbox((0, 0), v3, font=vfx.F(vfx.MONO_B, 16))
    d.text((x1 - 22 - (vb3[2] - vb3[0]), my - 2), v3, font=vfx.F(vfx.MONO_B, 16), fill=rc_col)
    d.rounded_rectangle((x0 + 22, my + 26, x1 - 22, my + 40), radius=6, fill=(22, 32, 48))
    d.rounded_rectangle((x0 + 22, my + 26, x0 + 22 + int((x1 - x0 - 44) * vfx.clamp(ph["max_reach"] / 13.0, 0.05, 1.0)), my + 40),
                        radius=6, fill=rc_col)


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
    base = vfx.load_plate("serdes_s1_bad_macro.png")
    vna_u = vfx.smoothstep(7.90, 8.70, tl)
    im = vfx.render_act1_serdes_overlay(base, vna_u, t)
    d = ImageDraw.Draw(im)

    px0, py0, px1, py1 = 42, 186, W - 42, 332
    d.rounded_rectangle((px0, py0, px1, py1), radius=16, fill=(9, 14, 24), outline=(56, 82, 114), width=2)
    d.text((px0 + 22, py0 + 16), "INTERACTIVE CAD VS 40 GHz VNA LAB MEASUREMENT:", font=vfx.F(vfx.MONO_B, 15), fill=vfx.SLATE)

    bw = (px1 - px0 - 60) // 2
    b1 = (px0 + 22, py0 + 54, px0 + 22 + bw, py0 + 116)
    b2 = (px0 + 38 + bw, py0 + 54, px1 - 22, py0 + 116)
    d.rounded_rectangle(b1, radius=10,
                        fill=(20, 198, 128) if vna_u < 0.5 else (16, 26, 40),
                        outline=vfx.GREEN if vna_u < 0.5 else (52, 72, 98), width=2)
    d.rounded_rectangle(b2, radius=10,
                        fill=(228, 54, 76) if vna_u >= 0.5 else (16, 26, 40),
                        outline=vfx.RED if vna_u >= 0.5 else (52, 72, 98), width=2)
    t1, t2 = "CAD 100 OHM (0 DRC!)", "RUN 40 GHz VNA + EYE!"
    d.text(((b1[0] + b1[2] - d.textbbox((0, 0), t1, font=vfx.F(vfx.MONO_B, 18))[2]) // 2, b1[1] + 20),
           t1, font=vfx.F(vfx.MONO_B, 18), fill=(6, 14, 20) if vna_u < 0.5 else vfx.SLATE)
    d.text(((b2[0] + b2[2] - d.textbbox((0, 0), t2, font=vfx.F(vfx.MONO_B, 18))[2]) // 2, b2[1] + 20),
           t2, font=vfx.F(vfx.MONO_B, 18), fill=vfx.WHITE if vna_u >= 0.5 else vfx.SLATE)

    if 6.8 <= tl <= 8.8:
        cu = vfx.smoothstep(6.8, 7.85, tl)
        cx = vfx.lerp(b1[0] + bw * 0.5, b2[0] + bw * 0.5, cu)
        cy = vfx.lerp(b1[1] + 34, b2[1] + 34, cu)
        vfx.draw_cursor(d, cx, cy, clicking=(7.80 <= tl <= 8.20))

    if vna_u < 0.5:
        ph = vfx.eval_serdes_physics(length_in=8.0, er_ref=3.35, tand_ref=0.002, rq_um=0.30,
                                     stub_mils=6.0, backdrilled=True, trace_w_mils=5.0, pkg_db=8.0)
        draw_serdes_scorecard(im, 1404, ph, "CAD Zdiff: 100 OHM", vfx.GREEN)
    else:
        ph = vfx.eval_serdes_physics(length_in=10.0, er_ref=4.10, tand_ref=0.015, rq_um=1.40,
                                     stub_mils=28.0, backdrilled=False, trace_w_mils=4.5, pkg_db=9.0)
        draw_serdes_scorecard(im, 1404, ph, "EYE CLOSED: -26 dB!", vfx.RED)
    return im


def render_shot_1(tl: float, t: float) -> Image.Image:
    """Act 2A: Real-Lab Bench Split — 400x Via Backdrill + Live 40 GHz VNA SDD21(f)."""
    im = Image.new("RGB", (W, H), vfx.DARKBG)
    d = ImageDraw.Draw(im)

    u_bd = vfx.smoothstep(20.0, 27.0, tl)
    stub_mils = vfx.lerp(28.0, 6.0, u_bd)

    d.rounded_rectangle((42, 186, W - 42, 316), radius=16, fill=(10, 16, 26), outline=(52, 74, 106), width=2)
    d.text((64, 202), "400x OPTICAL BACKDRILL + 40 GHz VNA BENCH SPLIT:", font=vfx.F(vfx.MONO_B, 15), fill=vfx.CYAN)
    col = vfx.GREEN if u_bd > 0.6 else vfx.RED
    kx, ky = draw_slider_row(d, 64, 240, W - 64, "UNUSED PTH VIA STUB LENGTH (mil)",
                             f"{stub_mils:.1f} mil ({'BACKDRILLED' if u_bd > 0.6 else 'UN-BACKDRILLED'})",
                             (stub_mils - 4.0) / 26.0, col)
    if 19.2 <= tl <= 27.8:
        vfx.draw_cursor(d, kx, ky + 6, clicking=(20.0 <= tl <= 27.0))

    vw, vh = W - 84, 1054
    bench = vfx.render_act2a_backdrill_bench(vw, vh, stub_mils=stub_mils, t=t)
    im.paste(bench, (42, 330))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((42, 330, W - 42, 330 + vh), radius=14, outline=col, width=3)

    ph = vfx.eval_serdes_physics(length_in=10.0, er_ref=4.10, tand_ref=0.015, rq_um=1.40,
                                 stub_mils=stub_mils, backdrilled=(u_bd > 0.65), trace_w_mils=4.5, pkg_db=9.0)
    lbl = "VIA FIXED · FR-4 FAIL" if u_bd > 0.65 else "STUB NOTCH: 1.72 dB!"
    draw_serdes_scorecard(im, 1404, ph, lbl, vfx.AMBER if u_bd > 0.65 else vfx.RED)
    return im


def render_shot_2(tl: float, t: float) -> Image.Image:
    """Act 2B: Real-Lab Bench Split — 1000x SEM Copper Roughness + Live 112G PAM4 3-Eye Scope."""
    im = Image.new("RGB", (W, H), vfx.DARKBG)
    d = ImageDraw.Draw(im)

    u_sm = vfx.smoothstep(16.8, 22.8, tl)
    rq = vfx.lerp(1.40, 0.30, u_sm)
    tand = vfx.lerp(0.015, 0.002, u_sm)
    er = vfx.lerp(4.10, 3.35, u_sm)
    length_in = vfx.lerp(10.0, 8.0, u_sm)
    tw = vfx.lerp(4.5, 5.0, u_sm)

    d.rounded_rectangle((42, 186, W - 42, 316), radius=16, fill=(10, 16, 26), outline=(52, 74, 106), width=2)
    d.text((64, 202), "1000x METALLURGICAL SEM · SKIN DEPTH 0.40 um @ 26.6 GHz:", font=vfx.F(vfx.MONO_B, 15), fill=vfx.VIOLET)
    bw = (W - 148) // 2
    b1 = (64, 236, 64 + bw, 296)
    b2 = (84 + bw, 236, W - 64, 296)
    d.rounded_rectangle(b1, radius=10, fill=(228, 54, 76) if u_sm < 0.5 else (16, 26, 40),
                        outline=vfx.RED if u_sm < 0.5 else (52, 72, 98), width=2)
    d.rounded_rectangle(b2, radius=10, fill=(20, 198, 128) if u_sm >= 0.5 else (16, 26, 40),
                        outline=vfx.GREEN if u_sm >= 0.5 else (52, 72, 98), width=2)
    s1, s2 = "FR-4 + STD 1.4 um (3.87)", "MEG7 + HVLP4 0.3 um (1.22)"
    d.text(((b1[0] + b1[2] - d.textbbox((0, 0), s1, font=vfx.F(vfx.MONO_B, 16))[2]) // 2, b1[1] + 20),
           s1, font=vfx.F(vfx.MONO_B, 16), fill=vfx.WHITE if u_sm < 0.5 else vfx.SLATE)
    d.text(((b2[0] + b2[2] - d.textbbox((0, 0), s2, font=vfx.F(vfx.MONO_B, 16))[2]) // 2, b2[1] + 20),
           s2, font=vfx.F(vfx.MONO_B, 16), fill=(6, 14, 20) if u_sm >= 0.5 else vfx.SLATE)

    if 15.8 <= tl <= 18.0:
        cu = vfx.smoothstep(15.8, 16.8, tl)
        vfx.draw_cursor(d, vfx.lerp(b1[0] + bw * 0.5, b2[0] + bw * 0.5, cu), b1[1] + 30, clicking=(16.7 <= tl <= 17.2))

    vw, vh = W - 84, 1054
    bench = vfx.render_act2b_sem_eye_bench(vw, vh, smooth_u=u_sm, t=t)
    im.paste(bench, (42, 330))
    d = ImageDraw.Draw(im)
    col = vfx.GREEN if u_sm >= 0.5 else vfx.RED
    d.rounded_rectangle((42, 330, W - 42, 330 + vh), radius=14, outline=col, width=3)

    ph = vfx.eval_serdes_physics(length_in=length_in, er_ref=er, tand_ref=tand, rq_um=rq,
                                 stub_mils=6.0, backdrilled=True, trace_w_mils=tw, pkg_db=vfx.lerp(9.0, 8.0, u_sm))
    draw_serdes_scorecard(im, 1404, ph, "HVLP4 + MEG7: PASS!" if u_sm >= 0.5 else "HURAY K=2.25x FAIL!", col)
    return im


def render_shot_3(tl: float, t: float) -> Image.Image:
    """Act 3: 3-Specimen Real SI Lab Forensic Turret (400x -> 1000x -> 40G Probe)."""
    im = Image.new("RGB", (W, H), vfx.DARKBG)
    d = ImageDraw.Draw(im)

    if tl < 14.0:
        trap_idx, loc_u = 0, vfx.clamp(tl / 14.0, 0.0, 1.0)
    elif tl < 25.2:
        trap_idx, loc_u = 1, vfx.clamp((tl - 14.0) / 11.2, 0.0, 1.0)
    else:
        trap_idx, loc_u = 2, vfx.clamp((tl - 25.2) / 15.7, 0.0, 1.0)

    d.rounded_rectangle((42, 186, W - 42, 304), radius=16, fill=(10, 16, 26), outline=(52, 74, 106), width=2)
    d.text((64, 200), "SI LAB FORENSIC TURRET (400x XSEC -> 1000x SEM -> 40 GHz VNA):",
           font=vfx.F(vfx.MONO_B, 14), fill=vfx.SLATE)
    tabs = ["[1] 400x VIA STUB", "[2] 1000x STD FOIL", "[3] 40G GSG VNA"]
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
        ("TRAP #1 · 400x UN-BACKDRILLED 28 mil VIA STUB",
         "Unused barrel below L3 resonates like a 1/4-wave stub!",
         "VIA LAUNCH LOSS", "1.72 dB (3x HIGHER THAN 6 mil BACKDRILL)",
         "FIELD SYMPTOM",   "STEEP SDD21 NOTCH & RETURN-LOSS COLLAPSE"),
        ("TRAP #2 · 1000x JAGGED ELECTRO-DEPOSITED COPPER",
         "0.40 um skin current climbs every 1.4 um pyramidal tooth!",
         "HURAY SNOWBALL K", "2.25x CONDUCTOR RESISTANCE MULTIPLIER",
         "FIELD SYMPTOM",   "3.87 dB/in ATTENUATION (2x SIMULATED LOSS)"),
        ("TRAP #3 · 40 GHz GSG MICRO-PROBE DIELECTRIC LOSS",
         "Standard FR-4 tanD 0.015 destroys high-frequency SNR!",
         "CAUSAL CHANNEL IL", "54.5 dB @ 26.6 GHz (-26.0 dB OVER 802.3ck)",
         "FIELD SYMPTOM",   "20 dB CTLE SATURATED · ZERO LINK TRAINING"),
    ]
    ct, sub, k1, v1, k2, v2 = cards[trap_idx]
    cy0, cy1 = 1304, 1742
    d.rounded_rectangle((42, cy0, W - 42, cy1), radius=18, fill=(10, 16, 26), outline=(140, 44, 58), width=2)
    d.text((68, cy0 + 22), ct, font=vfx.F(vfx.MONO_B, 19), fill=vfx.RED)
    d.text((68, cy0 + 58), sub, font=vfx.F(vfx.FONT_B, 24), fill=vfx.WHITE)
    for row_i, (kk, vv, vc) in enumerate([
        ("IEEE 802.3ck LIMIT", "<= 28.5 dB @ 26.56 GHz · RL >= 12 dB", vfx.GREEN),
        (k1, v1, vfx.RED),
        (k2, v2, vfx.AMBER),
    ]):
        ry = cy0 + 114 + row_i * 98
        d.rounded_rectangle((68, ry, W - 68, ry + 78), radius=10, fill=(15, 24, 38), outline=(44, 62, 88), width=1)
        d.text((88, ry + 26), kk, font=vfx.F(vfx.MONO_B, 16), fill=vfx.SLATE)
        vb = d.textbbox((0, 0), vv, font=vfx.F(vfx.MONO_B, 16))
        d.text((W - 88 - (vb[2] - vb[0]), ry + 26), vv, font=vfx.F(vfx.MONO_B, 16), fill=vc)
    return im


def render_shot_4(tl: float, t: float) -> Image.Image:
    """Act 4A: 3-Step Verified Hardware ECO Workstation synced 1:1 to CASE-25."""
    im = Image.new("RGB", (W, H), vfx.DARKBG)
    d = ImageDraw.Draw(im)

    if tl < 19.2:
        step_idx, u = 0, vfx.smoothstep(2.0, 9.5, tl)
        ph = vfx.eval_serdes_physics(10.0, 4.10, 0.015, 1.40, vfx.lerp(28.0, 6.0, u), u > 0.5, 4.5, 9.0)
        st_lbl, st_col = "ECO #1: VIA OK · FR-4 FAIL", vfx.AMBER
        expl = "ECO #1: Backdrill 28->6 mil cuts via loss 66%, yet FR-4 still fails at 53.3 dB!"
    elif tl < 43.2:
        step_idx, u = 1, vfx.smoothstep(20.5, 29.0, tl)
        ph = vfx.eval_serdes_physics(10.0, vfx.lerp(4.10, 3.35, u), vfx.lerp(0.015, 0.002, u),
                                     vfx.lerp(1.40, 0.30, u), 6.0, True, 4.5, 9.0)
        st_lbl, st_col = "ECO #2: 28.9 dB (-0.4 FAIL!)", vfx.AMBER
        expl = "ECO #2: Megtron + HVLP4 slashes -24.4 dB -> 28.9 dB (0.4 dB over @ 10 in!)"
    else:
        step_idx, u = 2, vfx.smoothstep(43.8, 49.0, tl)
        ph = vfx.eval_serdes_physics(vfx.lerp(10.0, 8.0, u), 3.35, 0.002, 0.30, 6.0, True,
                                     vfx.lerp(4.5, 5.0, u), vfx.lerp(9.0, 8.0, u))
        st_lbl, st_col = "REV B: +5.1 dB PASS!", vfx.GREEN
        expl = "REV B: Widen to 5 mil + trim 10->8 in -> 23.4 dB (+5.1 dB IEEE 802.3ck PASS!)"

    d.rounded_rectangle((42, 186, W - 42, 368), radius=16, fill=(10, 16, 26), outline=(52, 74, 106), width=2)
    d.text((64, 200), "3-STEP VERIFIED ECO WORKSTATION (SYNCED TO TOOLKIT CASE-25):",
           font=vfx.F(vfx.MONO_B, 14), fill=vfx.CYAN)
    eco_tabs = ["[1] BACKDRILL 6 mil", "[2] MEG7 + HVLP4", "[3] 5 mil + 8 in"]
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
    d.text((64, 336), f"LIVE SOLVER: IL {ph['total_il']:.1f} dB ({ph['headroom']:+.1f}) | {ph['loss_per_in']:.2f} dB/in | REACH {ph['max_reach']:.1f} in",
           font=vfx.F(vfx.MONO_B, 14), fill=vfx.GOLD)

    vw, vh = W - 84, 1002
    stage_im = vfx.render_act4a_eco_stage(vw, vh, step_idx, u, t)
    im.paste(stage_im, (42, 384))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((42, 384, W - 42, 384 + vh), radius=14, outline=st_col, width=3)

    draw_serdes_scorecard(im, 1404, ph, st_lbl, st_col)
    return im


def render_shot_5(tl: float, t: float) -> Image.Image:
    """Act 4B: Pixel-Locked Real Hardware Split-Caliper."""
    bad_im  = vfx.load_plate("serdes_s1_bad_macro.png")
    good_im = vfx.load_plate("serdes_s4_fixed_macro.png")
    # Smooth dramatic wipe: 0.84 -> 0.16 (revealing full Rev B gold traces + loupe) -> 0.52
    sp = 0.50 + 0.36 * math.cos(tl * 0.52)
    im = vfx.render_split_caliper_serdes(bad_im, good_im, sp)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((42, 186, W - 42, 326), radius=16, fill=(9, 15, 25), outline=vfx.GREEN, width=2)
    d.text((66, 202), "PIXEL-LOCKED REAL 112G HARDWARE REDESIGN PROOF:", font=vfx.F(vfx.MONO_B, 15), fill=vfx.GREEN)
    d.text((66, 232), "Backdrilled Vias + Megtron 7 + HVLP4 + 8 in Route!", font=vfx.F(vfx.FONT_B, 25), fill=vfx.WHITE)
    d.text((66, 276), "Total IL: 54.5 -> 23.4 dB (-31.1 dB!)  |  Max Reach: 3.3 -> 12.2 in!",
           font=vfx.F(vfx.MONO_B, 16), fill=vfx.CYAN)

    ph = vfx.eval_serdes_physics(8.0, 3.35, 0.002, 0.30, 6.0, True, 5.0, 8.0)
    draw_serdes_scorecard(im, 1404, ph, "VERIFIED REV B: PASS!", vfx.GREEN)
    return im


def render_shot_6(tl: float, t: float) -> Image.Image:
    """Act 5: Bookmark 112G PAM4 Cheatsheet + CASE-25 Toolkit v10.0 CTA."""
    bg = vfx.load_plate("serdes_s5_hero_112g_pcb.png")
    arr = np.asarray(bg, dtype=np.float32) * 0.34
    im = Image.fromarray(arr.astype(np.uint8))
    d = ImageDraw.Draw(im)

    d.rounded_rectangle((42, 186, W - 42, 1344), radius=20, fill=(9, 15, 25), outline=vfx.GOLD, width=2)
    vfx.draw_pill_vfx(d, 64, 210, "SAVE & BOOKMARK · IEEE 802.3ck 112G PAM4 CHEATSHEET",
                      bg=(34, 24, 10), fg=vfx.GOLD, outline=vfx.GOLD, font=vfx.F(vfx.MONO_B, 16))
    d.text((68, 294), "PARAMETER", font=vfx.F(vfx.MONO_B, 16), fill=vfx.SLATE)
    d.text((406, 294), "SAFE TARGET (PASS)", font=vfx.F(vfx.MONO_B, 16), fill=vfx.GREEN)
    d.text((730, 294), "DANGER ZONE", font=vfx.F(vfx.MONO_B, 16), fill=vfx.RED)
    d.line((64, 326, W - 64, 326), fill=(52, 72, 98), width=2)

    rows = [
        ("1. Via Stub Length",  "<=6-8 mil Backdrill", ">=20 mil (1/4W notch)"),
        ("2. Laminate tanD",    "<=0.002 (Meg7/8)",    "0.015 FR-4 (3.87/in)"),
        ("3. Copper Foil Rq",   "HVLP4 <=0.30 um",     "STD >=1.4 um (2.25x)"),
        ("4. Trace Width",      ">=5.0 mil (100 Ohm)", "<=4.0 mil high loss"),
        ("5. Channel Reach",    "<=8-10 in (<=28.5dB)",">10 in FR-4 fails"),
        ("6. Return Loss RL",   ">=14-24 dB @ 26.6G",  "<10 dB reflections"),
        ("7. Sign-Off Model",   "Causal .s4p Touchst.", "Lossless DC Zdiff"),
    ]
    for i, (prm, safe, bad) in enumerate(rows):
        vis = vfx.smoothstep(i * 0.45, i * 0.45 + 0.55, tl)
        if vis <= 0.02:
            continue
        ry = 344 + i * 116
        d.rounded_rectangle((64, ry, W - 64, ry + 96), radius=12, fill=(13, 21, 34), outline=(42, 60, 86), width=1)
        d.text((84, ry + 32), prm, font=vfx.F(vfx.FONT_B, 22), fill=vfx.WHITE)
        d.text((406, ry + 34), safe, font=vfx.F(vfx.MONO_B, 17), fill=vfx.GREEN)
        d.text((730, ry + 34), bad, font=vfx.F(vfx.MONO_B, 17), fill=vfx.RED)

    # Toolkit v10.0 Product Loop CTA Card
    cta_y = 1384
    d.rounded_rectangle((42, cta_y, W - 42, 1732), radius=20, fill=(11, 20, 34), outline=vfx.CYAN, width=3)
    vfx.draw_pill_vfx(d, 68, cta_y + 24, "INTERACTIVE LAB · RUN YOUR OWN 112G CHANNEL",
                      bg=(8, 36, 40), fg=vfx.CYAN, outline=vfx.CYAN, font=vfx.F(vfx.MONO_B, 15))
    d.text((68, cta_y + 84), "PCB Engineering Toolkit 3D v10.0", font=vfx.F(vfx.FONT_B, 34), fill=vfx.WHITE)
    d.text((68, cta_y + 136), "CASE-25 · SerDes & Touchstone (ext_serdes_channel.js)",
           font=vfx.F(vfx.MONO_B, 19), fill=vfx.GOLD)
    d.text((68, cta_y + 180), "Step Rev A -> ECO #1 -> ECO #2 -> Rev B + export .s4p!",
           font=vfx.F(vfx.FONT_R, 23), fill=(210, 224, 240))
    vfx.draw_pill_vfx(d, 68, cta_y + 248, "TOTAL IL: 23.4 dB PASS", bg=(8, 40, 24), fg=vfx.GREEN, outline=vfx.GREEN, font=vfx.F(vfx.MONO_B, 15))
    vfx.draw_pill_vfx(d, 376, cta_y + 248, "MARGIN: +5.1 dB", bg=(8, 40, 24), fg=vfx.GREEN, outline=vfx.GREEN, font=vfx.F(vfx.MONO_B, 15))
    vfx.draw_pill_vfx(d, 610, cta_y + 248, "?case=25", bg=(30, 24, 10), fg=vfx.GOLD, outline=vfx.GOLD, font=vfx.F(vfx.MONO_B, 15))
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
    t_tag = "IEEE 802.3ck · 112G PAM4 · CASE-25 LAB"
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
# 48 kHz STEREO AUDIO MIXER (NaN-free + Broadcast -14 LUFS)
# =============================================================================
def _load_wav_48k(path: str, sr_out: int = 48000) -> np.ndarray:
    with wave.open(path, "rb") as wf:
        sr = wf.getframerate()
        n = wf.getnframes()
        ch = wf.getnchannels()
        raw = np.frombuffer(wf.readframes(n), dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        raw = raw.reshape(-1, ch).mean(axis=1)
    if sr != sr_out:
        new_n = int(round(len(raw) * sr_out / sr))
        xp = np.linspace(0.0, 1.0, len(raw))
        x = np.linspace(0.0, 1.0, new_n)
        raw = np.interp(x, xp, raw).astype(np.float32)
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
        rng = np.random.default_rng(711)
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


def build_audio_master(out_wav: str):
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
    if peak > 0.90:
        stereo *= (0.90 / peak)
    pcm = np.clip(stereo * 32767.0, -32767, 32767).astype(np.int16)
    os.makedirs(os.path.dirname(out_wav), exist_ok=True)
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    print(f"[AUDIO] Mixed {TOTAL_DUR:.2f}s stereo master -> {out_wav}")


def _worker_frame(idx: int) -> bytes:
    return render_frame_at(idx / float(FPS)).tobytes()


def run_preview():
    times = [
        2.5, 12.0,
        33.0, 52.0,
        65.0, 84.0,
        96.0, 110.0,
        122.0, 140.0,
        162.0, 179.0,
        186.5, 192.0,
        212.0, 224.2,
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
    build_audio_master(raw_wav)

    cmd = [
        FFMPEG, "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", raw_wav,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "16",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-af", "loudnorm=I=-14.0:TP=-1.8:LRA=7.0",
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
