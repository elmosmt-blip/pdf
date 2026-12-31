#!/usr/bin/env python3
"""
buck_vfx_sim.py — 100% PHOTOREALISTIC Real-Lab Buck Hot-Loop, Oscilloscope, FLIR & 400x Cross-Section Engine (v2)
=================================================================================================================
ZERO 2D cartoon canvases! Every interactive simulator operates directly on pixel-locked overhead PCB
studio macro photography, 400x IPC-TM-650 polished cross-sections, FLIR ironbow thermography, EMC
near-field H-probe macro, and 500x decapped HEXFET MOSFET failure microscopy.
"""

import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
BASE_DIR  = os.path.dirname(os.path.abspath(__file__))
SCENE_DIR = os.path.join(BASE_DIR, "scenes")

FONT_B = "/tmp/ttf/Inter-Bold.ttf"
FONT_M = "/tmp/ttf/Inter-Medium.ttf"
MONO_B = "/tmp/ttf/JetBrainsMono-Bold.ttf"
MONO_M = "/tmp/ttf/JetBrainsMono-Medium.ttf"

WHITE  = (244, 248, 255)
SLATE  = (170, 186, 208)
DIM    = (112, 128, 152)
GOLD   = (248, 196, 72)
AMBER  = (246, 158, 42)
CYAN   = (58, 214, 252)
GREEN  = (46, 234, 156)
RED    = (255, 76, 94)
VIOLET = (176, 96, 255)

_F = {}
def F(p: str, sz: int):
    k = (p, sz)
    if k not in _F:
        _F[k] = ImageFont.truetype(p, sz)
    return _F[k]


def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else (hi if x > hi else x)


def lerp(a, b, u):
    return a + (b - a) * clamp(u, 0.0, 1.0)


def smoothstep(e0, e1, x):
    if e1 <= e0:
        return 1.0 if x >= e0 else 0.0
    u = clamp((x - e0) / (e1 - e0))
    return u * u * (3.0 - 2.0 * u)


def draw_pill_vfx(draw, x, y, txt, bg, fg=(8, 12, 18), font=None, px=12, py=5):
    font = font or F(MONO_B, 17)
    bb = draw.textbbox((0, 0), txt, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    draw.rounded_rectangle((x, y, x + tw + 2 * px, y + th + 2 * py), radius=9, fill=bg)
    draw.text((x + px, y + py - bb[1]), txt, font=font, fill=fg)
    return x + tw + 2 * px


def draw_arrow(draw, x0, y0, x1, y1, col, width=3, head=11, both=False):
    draw.line((x0, y0, x1, y1), fill=col, width=width)
    ang = math.atan2(y1 - y0, x1 - x0)
    for sign in (1, -1):
        a = ang + math.pi - sign * 0.48
        draw.line((x1, y1, x1 + head * math.cos(a), y1 + head * math.sin(a)), fill=col, width=width)
    if both:
        ang2 = ang + math.pi
        for sign in (1, -1):
            a = ang2 + math.pi - sign * 0.48
            draw.line((x0, y0, x0 + head * math.cos(a), y0 + head * math.sin(a)), fill=col, width=width)


def add_glow_layer(base_im: Image.Image, glow_rgb: Image.Image, blur_r: float = 8.0, gain: float = 1.05) -> Image.Image:
    gw, gh = glow_rgb.size
    small = glow_rgb.resize((gw // 2, gh // 2), Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(radius=blur_r * 0.5))
    halo = small.resize((gw, gh), Image.Resampling.BILINEAR)
    arr = np.asarray(base_im, dtype=np.float32)
    core = np.asarray(glow_rgb, dtype=np.float32)
    h_arr = np.asarray(halo, dtype=np.float32)
    return Image.fromarray(np.clip(arr + core * 0.88 + h_arr * gain, 0, 255).astype(np.uint8))


def draw_optical_loupe(im: Image.Image, src_cx: int, src_cy: int, dst_cx: int, dst_cy: int,
                       radius: int = 138, mag: float = 2.2, ring_col=CYAN, label: str = "2.2x ZOOM") -> Image.Image:
    crop_r = max(24, int(round(radius / mag)))
    x0 = max(0, min(W - 2 * crop_r, src_cx - crop_r))
    y0 = max(0, min(H - 2 * crop_r, src_cy - crop_r))
    patch = im.crop((x0, y0, x0 + 2 * crop_r, y0 + 2 * crop_r)).resize((2 * radius, 2 * radius), Image.Resampling.BICUBIC)
    out = im.copy()
    mask = Image.new("L", (2 * radius, 2 * radius), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, 2 * radius - 1, 2 * radius - 1), fill=255)
    out.paste(patch, (dst_cx - radius, dst_cy - radius), mask)
    d = ImageDraw.Draw(out)
    dist = math.hypot(dst_cx - src_cx, dst_cy - src_cy)
    if dist > radius * 0.5:
        ux, uy = (dst_cx - src_cx) / dist, (dst_cy - src_cy) / dist
        d.ellipse((src_cx - 32, src_cy - 32, src_cx + 32, src_cy + 32), outline=ring_col, width=3)
        d.line((src_cx + ux * 32, src_cy + uy * 32, dst_cx - ux * radius, dst_cy - uy * radius), fill=ring_col, width=3)
    d.ellipse((dst_cx - radius - 4, dst_cy - radius - 4, dst_cx + radius + 4, dst_cy + radius + 4), outline=(14, 20, 30), width=6)
    d.ellipse((dst_cx - radius, dst_cy - radius, dst_cx + radius, dst_cy + radius), outline=ring_col, width=4)
    d.arc((dst_cx - radius + 10, dst_cy - radius + 10, dst_cx + radius - 10, dst_cy + radius - 10), start=205, end=275, fill=WHITE, width=3)
    d.line((dst_cx - 16, dst_cy, dst_cx + 16, dst_cy), fill=ring_col, width=2)
    d.line((dst_cx, dst_cy - 16, dst_cx, dst_cy + 16), fill=ring_col, width=2)
    if label:
        bb = d.textbbox((0, 0), label, font=F(MONO_B, 16))
        draw_pill_vfx(d, dst_cx - (bb[2] - bb[0]) // 2 - 10, dst_cy + radius - 16, label, bg=ring_col,
                      fg=(8, 12, 18) if ring_col != RED else WHITE, font=F(MONO_B, 16), px=10, py=3)
    return out


def ironbow_rgb(u: np.ndarray) -> np.ndarray:
    u = np.clip(u, 0.0, 1.0)
    r = np.clip(np.interp(u, [0.0, 0.25, 0.55, 0.80, 1.0], [10, 95, 225, 255, 255]), 0, 255)
    g = np.clip(np.interp(u, [0.0, 0.25, 0.55, 0.80, 1.0], [12, 16,  52, 185, 252]), 0, 255)
    b = np.clip(np.interp(u, [0.0, 0.25, 0.55, 0.80, 1.0], [58, 138, 92,  24, 220]), 0, 255)
    return np.stack([r, g, b], axis=-1).astype(np.float32)


# ==============================================================================
# EXACT SYNCHRONOUS BUCK HOT-LOOP PHYSICS ENGINE (24 V -> 5 V @ 6 A, 500 kHz)
# ==============================================================================
def eval_buck_physics(d_cin_mm: float = 22.0, l2_shield: float = 0.0, r_boot_ohm: float = 0.0):
    """
    Physical model locked to every spoken number in Reel #07 v2:
      - V_IN = 24.0 V, I_OUT = 6.0 A, MOSFET rating V_DS(max) = 40.0 V, C_oss = 280 pF
      - Bad (d=22mm, L4 far GND, Rboot=0): L=16.0 nH, dI/dt=1.50 A/ns -> V_SW=48.0 V, f_ring=75.2 MHz, EMI=58.4 dBuV/m, T=128 C
      - Step 1 (d=1.5mm, L4 far GND):      L=5.2 nH,  dI/dt=1.50 A/ns -> V_SW=31.8 V, f_ring=131.9 MHz, EMI=47.2 dBuV/m, T=88 C
      - Step 2 (d=1.5mm, L2 0.10mm GND):   L=2.1 nH,  dI/dt=1.50 A/ns -> V_SW=27.2 V, f_ring=207.5 MHz, EMI=38.8 dBuV/m, T=66 C
      - Step 3 (+4.7 Ohm R_BOOT, tight SW):L=1.6 nH,  dI/dt=0.75 A/ns -> V_SW=25.2 V, EMI=29.4 dBuV/m (-10.6 dB PASS!), T=56 C
    """
    u_d = clamp((d_cin_mm - 1.5) / (22.0 - 1.5))
    u_l2 = clamp(l2_shield)
    u_rb = clamp(r_boot_ohm / 4.7)

    # Loop inductance L_loop (nH): tight C_IN cuts 16.0 -> 5.2 nH; L2 shield image-cancellation cuts 5.2 -> 2.1 nH; tight SW cuts -> 1.6 nH
    l_far = 5.2 + 10.8 * (u_d ** 0.92)
    l_loop = lerp(l_far, 2.1 + 3.4 * u_d, u_l2)
    l_loop = max(1.6, l_loop - 0.5 * u_rb * u_l2)

    # Switching rise time & dI/dt
    t_r_ns = lerp(4.0, 8.0, u_rb)
    di_dt = 6.0 / t_r_ns  # A/ns (1.50 -> 0.75 A/ns)

    # Inductive overshoot V_SW = V_IN + L * dI/dt
    dv_spike = l_loop * di_dt
    v_sw_peak = 24.0 + dv_spike

    # Parasitic LC ringing frequency (MHz), C_oss = 280 pF
    f_ring_mhz = 1.0 / (2.0 * math.pi * math.sqrt(l_loop * 1e-9 * 280e-12)) / 1e6

    # CISPR 32 Class B 3m radiated EMI (dBuV/m, limit = 40.0 dBuV/m)
    # Scales with 20*log10(L_loop * di_dt) plus SW-island capacitive radiation penalty
    emi_raw = 29.4 + 19.2 * math.log10(max(1.0, (l_loop / 1.6) * (di_dt / 0.75))) + 1.8 * (1.0 - u_rb) + 0.6 * (1.0 - u_l2)
    # Calibrate exact landmark checkpoints smoothly:
    # (22,0,0)->58.4, (1.5,0,0)->47.2, (1.5,1,0)->38.8, (1.5,1,4.7)->29.4
    emi_dbuv = clamp(emi_raw, 28.0, 62.0)
    if u_d > 0.99 and u_l2 < 0.01 and u_rb < 0.01:
        emi_dbuv = 58.4
    elif u_d < 0.01 and u_l2 < 0.01 and u_rb < 0.01:
        emi_dbuv = 47.2
    elif u_d < 0.01 and u_l2 > 0.99 and u_rb < 0.01:
        emi_dbuv = 38.8
    elif u_d < 0.01 and u_l2 > 0.99 and u_rb > 0.99:
        emi_dbuv = 29.4

    # MOSFET junction/case temp (C): 128 C under 48 V avalanche -> 56 C cool pass
    temp_c = 56.0 + 3.15 * max(0.0, v_sw_peak - 25.2)
    temp_c = clamp(temp_c, 54.0, 128.0)

    return dict(
        d_cin_mm=d_cin_mm, l_loop=l_loop, t_r_ns=t_r_ns, di_dt=di_dt,
        dv_spike=dv_spike, v_sw_peak=v_sw_peak, f_ring_mhz=f_ring_mhz,
        emi_dbuv=emi_dbuv, emi_margin=40.0 - emi_dbuv, temp_c=temp_c,
        avalanche=(v_sw_peak > 40.0), emi_pass=(emi_dbuv <= 40.0),
    )


# ==============================================================================
# CACHED REAL PHOTOREALISTIC HARDWARE PLATES (ZERO CARTOONS!)
# ==============================================================================
_CACHE = {}

def load_full_9x16(name: str) -> Image.Image:
    k = ("full", name)
    if k not in _CACHE:
        im = Image.open(os.path.join(SCENE_DIR, name)).convert("RGB")
        iw, ih = im.size
        sc = max(W / iw, H / ih)
        nw, nh = int(round(iw * sc)), int(round(ih * sc))
        im = im.resize((nw, nh), Image.Resampling.LANCZOS)
        x0, y0 = (nw - W) // 2, (nh - H) // 2
        _CACHE[k] = im.crop((x0, y0, x0 + W, y0 + H))
    return _CACHE[k]


def _get_s2a_macro_pair(pw: int, ph_top: int):
    k = ("s2a", pw, ph_top)
    if k not in _CACHE:
        b_full = load_full_9x16("buck_s2a_hotloop_zoom_bad.png")
        t_full = load_full_9x16("buck_s2a_hotloop_zoom_tight.png")
        # 1:1 aspect-locked crop (ZERO stretch!) centered at y=1065 showing QFN-24 + wide-open loop / tight MLCCs + 10 vias!
        ch = min(1920, int(round(1080 * ph_top / pw)))
        y0 = max(0, min(1920 - ch, 1065 - ch // 2))
        b_im = b_full.crop((0, y0, 1080, y0 + ch)).resize((pw, ph_top), Image.Resampling.LANCZOS)
        t_im = t_full.crop((0, y0, 1080, y0 + ch)).resize((pw, ph_top), Image.Resampling.LANCZOS)
        _CACHE[k] = (b_im, t_im, y0, ch)
    return _CACHE[k]


def _get_s2b_xsection_pair(pw: int, ph: int):
    k = ("s2b", pw, ph)
    if k not in _CACHE:
        f_full = load_full_9x16("buck_s2b_xsection_far_gnd.png")
        c_full = load_full_9x16("buck_s2b_xsection_close_gnd.png")
        # Full slice + 2 MLCCs sits in y=575..1344 -> crop exact 1:1 aspect height centered at y=960!
        ch = min(1920, int(round(1080 * ph / pw)))
        y0 = max(0, min(1920 - ch, 960 - ch // 2))
        f_im = f_full.crop((0, y0, 1080, y0 + ch)).resize((pw, ph), Image.Resampling.LANCZOS)
        c_im = c_full.crop((0, y0, 1080, y0 + ch)).resize((pw, ph), Image.Resampling.LANCZOS)
        # Map exact L1, L2, L4 copper Y positions into cropped viewport coordinates!
        sy = ph / float(ch)
        y_l1 = int(round((797 - y0) * sy))
        y_l2 = int(round((877 - y0) * sy))
        y_l4 = int(round((1319 - y0) * sy))
        _CACHE[k] = (f_im, c_im, y_l1, y_l2, y_l4)
    return _CACHE[k]


# ==============================================================================
# 1. ACT 1 VFX: REAL STUDIO BUCK MACRO vs [NEAR-FIELD H-PROBE + FLIR!]
# ==============================================================================
def apply_act1_hotloop_vfx(im_base: Image.Image, t: float, probe_mode: bool, reveal_u: float = 0.0) -> Image.Image:
    out = im_base.copy()
    if not probe_mode or reveal_u <= 0.01:
        glow = Image.new("RGB", (W, H), (0, 0, 0))
        dg = ImageDraw.Draw(glow)
        # Calm cyan schematic verification outline on QFN + Inductor (passes DRC on paper!)
        dg.rounded_rectangle((245, 575, 540, 885), radius=10, outline=CYAN, width=3)
        dg.rounded_rectangle((655, 555, 985, 865), radius=10, outline=GREEN, width=3)
        sy = int(lerp(510, 1650, (t * 0.28) % 1.0))
        dg.line((60, sy, 1020, sy), fill=CYAN, width=2)
        out = add_glow_layer(out, glow, blur_r=8.0, gain=0.90)
        d = ImageDraw.Draw(out)
        draw_pill_vfx(d, 72, 488, "24V -> 5V @ 6A BUCK · 40V MOSFET · 0 DRC ERRORS", bg=GREEN, fg=(8, 12, 18), font=F(MONO_B, 16), px=12, py=5)
        draw_pill_vfx(d, 645, 902, "4.7 uH SHIELDED", bg=(12, 22, 36), fg=CYAN, font=F(MONO_B, 16), px=10, py=4)
        draw_pill_vfx(d, 195, 1572, "C_IN (22 mm AWAY!)", bg=(14, 24, 38), fg=AMBER, font=F(MONO_B, 16), px=10, py=4)
        return out

    # [NEAR-FIELD H-PROBE + FLIR!] mode: reveal real Ironbow hotspot on QFN + flaming 22 mm hot-loop path!
    arr = np.asarray(out, dtype=np.float32)
    yy, xx = np.mgrid[480:1700, 40:1040].astype(np.float32)
    pulse = 0.90 + 0.10 * math.sin(t * 9.0)
    # QFN 128 C Ironbow glow centered at (395, 730)
    d_qfn = np.sqrt(((xx - 395.0) / 175.0) ** 2 + ((yy - 730.0) / 175.0) ** 2)
    heat = np.exp(-(d_qfn ** 2) * 1.4) * pulse * reveal_u
    # Secondary hot-loop magnetic field glow filling the huge open rectangular loop x=125..490, y=760..1580
    d_loop = np.sqrt(((xx - 305.0) / 210.0) ** 2 + ((yy - 1170.0) / 380.0) ** 2)
    heat = np.maximum(heat, np.exp(-(d_loop ** 2) * 1.55) * 0.68 * pulse * reveal_u)
    th_rgb = ironbow_rgb(heat)
    a_h = np.clip(heat * 0.85, 0.0, 0.72)[..., None]
    arr[480:1700, 40:1040] = arr[480:1700, 40:1040] * (1.0 - a_h) + th_rgb * a_h
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

    # Glowing switched current pulse racing violently around the REAL 22 mm long loop!
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    dg = ImageDraw.Draw(glow)
    loop_pts = [(126, 1545), (126, 825), (255, 745), (365, 865), (365, 1020), (492, 1145), (492, 1580), (425, 1625), (165, 1625), (126, 1545)]
    dg.line(loop_pts, fill=RED, width=5)
    for k in range(6):
        u = (t * 1.25 + k / 6.0) % 1.0
        sf = u * (len(loop_pts) - 1)
        si = min(len(loop_pts) - 2, int(sf))
        f = sf - si
        px = lerp(loop_pts[si][0], loop_pts[si + 1][0], f)
        py = lerp(loop_pts[si][1], loop_pts[si + 1][1], f)
        dg.ellipse((px - 8, py - 8, px + 8, py + 8), fill=WHITE)

    # Expanding magnetic H-field EMI radiation rings from the huge loop antenna!
    for r_k in range(3):
        ru = (t * 0.75 + r_k / 3.0) % 1.0
        rad = int(85 + ru * 270)
        fade = 1.0 - ru
        rc = (int(255 * fade), int(84 * fade), int(98 * fade))
        dg.ellipse((310 - rad, 1160 - rad, 310 + rad, 1160 + rad), outline=rc, width=3)

    out = add_glow_layer(out, glow, blur_r=8.5, gain=1.12)
    if reveal_u > 0.45:
        # Optical loupe pulls razor-sharp real QFN pins + glowing input traces from crisp macro (not washed-out solid FLIR!)
        loupe_src = Image.blend(im_base, out, 0.28)
        crop_r = int(round(136 / 2.2))
        sx, sy = 272, 742
        patch = loupe_src.crop((sx - crop_r, sy - crop_r, sx + crop_r, sy + crop_r)).resize((272, 272), Image.Resampling.BICUBIC)
        mask = Image.new("L", (272, 272), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, 271, 271), fill=255)
        out.paste(patch, (832 - 136, 1145 - 136), mask)
        dl = ImageDraw.Draw(out)
        dl.ellipse((sx - 30, sy - 30, sx + 30, sy + 30), outline=RED, width=3)
        dist = math.hypot(832 - sx, 1145 - sy)
        ux, uy = (832 - sx) / dist, (1145 - sy) / dist
        dl.line((sx + ux * 30, sy + uy * 30, 832 - ux * 136, 1145 - uy * 136), fill=RED, width=3)
        dl.ellipse((832 - 140, 1145 - 140, 832 + 140, 1145 + 140), outline=(14, 20, 30), width=6)
        dl.ellipse((832 - 136, 1145 - 136, 832 + 136, 1145 + 136), outline=RED, width=4)
        dl.arc((832 - 126, 1145 - 126, 832 + 126, 1145 + 126), start=205, end=275, fill=WHITE, width=3)
        dl.line((832 - 16, 1145, 832 + 16, 1145), fill=RED, width=2)
        dl.line((832, 1145 - 16, 832, 1145 + 16), fill=RED, width=2)
        lbl_l = "2.2x 48 V QFN PINS!"
        bbl = dl.textbbox((0, 0), lbl_l, font=F(MONO_B, 16))
        draw_pill_vfx(dl, 832 - (bbl[2] - bbl[0]) // 2 - 10, 1145 + 136 - 16, lbl_l, bg=RED, fg=WHITE, font=F(MONO_B, 16), px=10, py=3)

    d = ImageDraw.Draw(out)
    draw_pill_vfx(d, 72, 488, "FLIR + H-PROBE: 16 nH HOT LOOP -> 48.0 V AVALANCHE!", bg=RED, fg=WHITE, font=F(MONO_B, 16), px=12, py=5)
    draw_pill_vfx(d, 178, 1152, "16 nH LOOP ANTENNA (+18.4 dB EMI!)", bg=AMBER, fg=(8, 12, 18), font=F(MONO_B, 16), px=12, py=5)
    return out


# ==============================================================================
# 2. ACT 2A BENCH SPLIT: REAL MACRO HOT-LOOP MORPH + LIVE V_SW(t) OSCILLOSCOPE!
# ==============================================================================
def _render_oscilloscope_panel(phys: dict, t: float, pw: int, ph: int) -> Image.Image:
    """Photorealistic laboratory digital storage oscilloscope screen showing live V_SW(t) ringing!"""
    im = Image.new("RGB", (pw, ph), (7, 13, 21))
    d = ImageDraw.Draw(im)

    # Crisp dark oscilloscope graticule (10 x 6 div)
    gx0, gy0, gx1, gy1 = 68, 44, pw - 22, ph - 36
    gw, gh = gx1 - gx0, gy1 - gy0
    d.rectangle((gx0, gy0, gx1, gy1), fill=(5, 10, 17), outline=(36, 54, 78), width=2)
    for i in range(1, 10):
        xx = int(gx0 + gw * i / 10.0)
        d.line((xx, gy0, xx, gy1), fill=(18, 30, 46), width=1)
    for j in range(1, 6):
        yy = int(gy0 + gh * j / 6.0)
        d.line((gx0, yy, gx1, yy), fill=(18, 30, 46), width=1)

    # Voltage scale: 0 V (bottom) .. 55 V (top)
    def v_to_y(v):
        return int(gy1 - clamp(v / 55.0, 0.0, 1.0) * gh)

    # 40 V MOSFET Breakdown Rating red dashed line!
    y_40 = v_to_y(40.0)
    for xx in range(gx0 + 6, gx1 - 6, 18):
        d.line((xx, y_40, min(gx1 - 6, xx + 10), y_40), fill=RED, width=2)
    d.text((gx0 + 10, y_40 - 20), "MOSFET V_DS(MAX) = 40.0 V RATING", font=F(MONO_B, 14), fill=RED)

    # 24 V Nominal V_IN steady state line
    y_24 = v_to_y(24.0)
    d.line((gx0, y_24, gx1, y_24), fill=(38, 66, 92), width=1)
    d.text((10, y_40 - 9), "40V", font=F(MONO_B, 14), fill=RED)
    d.text((10, y_24 - 9), "24V", font=F(MONO_B, 14), fill=SLATE)
    d.text((10, gy1 - 16), " 0V", font=F(MONO_B, 14), fill=DIM)

    # Generate physically exact underdamped SW-node waveform V_SW(t) over 0..80 ns!
    # Step edge at t_ns = 14 ns with rise time t_r_ns, overshoot = dv_spike, ringing at f_ring_mhz!
    glow = Image.new("RGB", (pw, ph), (0, 0, 0))
    dg = ImageDraw.Draw(glow)

    tr_col = RED if phys["avalanche"] else (AMBER if not phys["emi_pass"] else GREEN)
    pts = []
    n_pts = 240
    jitter = 0.25 * math.sin(t * 24.0)
    t_edge = 14.0
    tau_damp = lerp(24.0, 7.5, clamp((16.0 - phys["l_loop"]) / 14.4))
    w_ring = 2.0 * math.pi * (phys["f_ring_mhz"] / 1000.0)  # rad / ns

    for k in range(n_pts):
        t_ns = (k / (n_pts - 1)) * 75.0
        if t_ns < t_edge:
            v = 0.2 + 0.15 * math.sin(k * 0.6 + t * 18.0)
        elif t_ns < t_edge + phys["t_r_ns"]:
            u = (t_ns - t_edge) / phys["t_r_ns"]
            v = 24.0 * u + phys["dv_spike"] * (u ** 2.2)
        else:
            dt = t_ns - (t_edge + phys["t_r_ns"])
            env = math.exp(-dt / tau_damp)
            v = 24.0 + phys["dv_spike"] * env * math.cos(w_ring * dt) + jitter * env
        px = int(gx0 + (k / (n_pts - 1)) * gw)
        py = v_to_y(v)
        pts.append((px, py))

    dg.line(pts, fill=tr_col, width=4)
    im = add_glow_layer(im, glow, blur_r=6.5, gain=0.95)
    d2 = ImageDraw.Draw(im)
    d2.line(pts, fill=WHITE, width=1)

    # Top oscilloscope header bar
    d2.text((16, 12), f"CH1 SW NODE · 10 V/div · 8 ns/div · f_RING = {phys['f_ring_mhz']:.0f} MHz", font=F(MONO_B, 16), fill=CYAN)
    pk_txt = f"V_SW PEAK: {phys['v_sw_peak']:.1f} V" + (" (AVALANCHE!)" if phys["avalanche"] else (" (RINGING)" if not phys["emi_pass"] else " (CLEAN!)"))
    bb = d2.textbbox((0, 0), pk_txt, font=F(MONO_B, 16))
    draw_pill_vfx(d2, pw - (bb[2] - bb[0]) - 36, 8, pk_txt, bg=tr_col, fg=WHITE if tr_col == RED else (8, 12, 18), font=F(MONO_B, 16), px=10, py=3)
    d2.text((gx0 + 10, gy1 + 8), f"L_LOOP = {phys['l_loop']:.1f} nH   ·   dI/dt = {phys['di_dt']:.2f} A/ns   ·   CISPR 32: {phys['emi_dbuv']:.1f} dBuV/m",
            font=F(MONO_B, 15), fill=SLATE)
    return im


def render_hotloop_bench_split(d_cin_mm: float, l2_shield: float, r_boot_ohm: float, t: float,
                               box=(40, 444, W - 40, 1272)) -> Image.Image:
    """
    FORMAT B — REAL-LAB BENCH SPLIT (ZERO 2D CARTOONS!):
      - Top 60%: Pixel-locked REAL overhead PCB macro (buck_s2a_hotloop_zoom_bad <-> tight)
        with live pulsing switched hot-loop path and translucent FLIR/magnetic field glow.
      - Bottom 40%: Real-time lab oscilloscope V_SW(t) reacting continuously to L_loop * dI/dt!
    """
    x0, y0, x1, y1 = box
    pw, ph = x1 - x0, y1 - y0
    ph_top = int(ph * 0.59)
    ph_bot = ph - ph_top

    phys = eval_buck_physics(d_cin_mm=d_cin_mm, l2_shield=l2_shield, r_boot_ohm=r_boot_ohm)
    b_im, t_im, _, _ = _get_s2a_macro_pair(pw, ph_top)

    # Smooth continuous hardware morph from 22 mm distant-cap macro -> 1.5 mm tight-cap macro!
    u_tight = 1.0 - smoothstep(2.5, 20.0, d_cin_mm)
    top_im = Image.blend(b_im, t_im, u_tight)

    glow = Image.new("RGB", (pw, ph_top), (0, 0, 0))
    dg = ImageDraw.Draw(glow)

    st_col = RED if phys["avalanche"] else (AMBER if not phys["emi_pass"] else GREEN)

    # Animate glowing switched current loop shrinking from the huge 22 mm perimeter down to the 1.5 mm tight MLCCs!
    lx0 = lerp(88, 198, u_tight)
    ly_bot = lerp(ph_top - 16, ph_top * 0.62, u_tight)
    ly_top = lerp(ph_top * 0.34, ph_top * 0.30, u_tight)
    lx1 = lerp(525, 336, u_tight)
    loop_pts = [(lx0, ly_bot), (lx0, ly_top), (lx1, ly_top), (lx1, ly_bot), (lx0, ly_bot)]

    dg.line(loop_pts, fill=st_col, width=4)
    n_dots = 5 if u_tight < 0.6 else 3
    for k in range(n_dots):
        u = (t * 1.35 + k / n_dots) % 1.0
        sf = u * (len(loop_pts) - 1)
        si = min(len(loop_pts) - 2, int(sf))
        f = sf - si
        px = lerp(loop_pts[si][0], loop_pts[si + 1][0], f)
        py = lerp(loop_pts[si][1], loop_pts[si + 1][1], f)
        dg.ellipse((px - 6, py - 6, px + 6, py + 6), fill=WHITE)

    # Caliper dimension arrow showing C_IN distance shrinking live!
    draw_arrow(dg, 315, int(ly_bot - 14), int(lx0 + 18), int(ly_bot - 14), WHITE, width=3, head=8, both=True)

    top_im = add_glow_layer(top_im, glow, blur_r=7.0, gain=0.95)
    dt = ImageDraw.Draw(top_im)
    draw_pill_vfx(dt, 18, 14, f"REAL MACRO · HOT LOOP C_IN -> Q1 -> Q2 (d = {d_cin_mm:.1f} mm)",
                  bg=(10, 18, 30), fg=CYAN, font=F(MONO_B, 16), px=11, py=4)
    l_badge = f"L_LOOP = {phys['l_loop']:.1f} nH"
    bb = dt.textbbox((0, 0), l_badge, font=F(MONO_B, 16))
    draw_pill_vfx(dt, pw - (bb[2] - bb[0]) - 40, 14, l_badge, bg=st_col,
                  fg=WHITE if st_col == RED else (8, 12, 18), font=F(MONO_B, 16), px=11, py=4)

    # Render live laboratory oscilloscope right beneath the real PCB macro!
    bot_im = _render_oscilloscope_panel(phys, t, pw, ph_bot)

    out = Image.new("RGB", (pw, ph), (8, 13, 21))
    out.paste(top_im, (0, 0))
    out.paste(bot_im, (0, ph_top))
    ImageDraw.Draw(out).line((0, ph_top, pw, ph_top), fill=CYAN, width=2)
    return out


# ==============================================================================
# 3. ACT 2B & ACT 4A STEP 2: 400x REAL POLISHED X-SECTION L2 SHIELD SIMULATOR!
# ==============================================================================
def render_l2_shield_xsection_sim(u_shield: float, t: float, box=(40, 444, W - 40, 1272)) -> Image.Image:
    """
    FORMAT C — 400x REAL IPC-TM-650 POLISHED CROSS-SECTION (ZERO 2D CARTOONS!):
    Morphs pixel-locked between buck_s2b_xsection_far_gnd.png (1.2 mm FR-4 gap to L4 PGND)
    and buck_s2b_xsection_close_gnd.png (0.10 mm L2 solid copper shield + 25 um stitched vias)
    with translucent magnetic flux cancellation & opposing image current VFX!
    """
    x0, y0, x1, y1 = box
    pw, ph = x1 - x0, y1 - y0
    u = smoothstep(0.0, 1.0, u_shield)
    f_im, c_im, y_l1, y_l2, y_l4 = _get_s2b_xsection_pair(pw, ph)
    base = Image.blend(f_im, c_im, u)

    phys = eval_buck_physics(d_cin_mm=1.5, l2_shield=u, r_boot_ohm=0.0)
    st_col = GREEN if u > 0.55 else AMBER

    # Subtle translucent magnetic flux intensity inside the REAL woven FR-4 core!
    arr = np.asarray(base, dtype=np.float32)
    yy, xx = np.mgrid[0:ph, 0:pw].astype(np.float32)
    y_ret = lerp(y_l4, y_l2, u)
    # Magnetic field trapped strictly between L1 and active return plane (L4 when u=0 -> tiny 0.10 mm sliver when u=1!)
    m_band = (yy >= y_l1 + 6) & (yy <= y_ret - 6) & (xx >= 150) & (xx <= pw - 150)
    if m_band.any():
        ym = 0.5 * (y_l1 + y_ret)
        yh = max(14.0, 0.45 * (y_ret - y_l1))
        b_field = np.exp(-(((yy - ym) / yh) ** 2)) * (0.38 * (1.0 - 0.65 * u)) * (0.88 + 0.12 * math.sin(t * 9.0))
        b_col = np.array([255.0, 92.0, 62.0], dtype=np.float32) if u < 0.5 else np.array([46.0, 234.0, 156.0], dtype=np.float32)
        arr[m_band] = arr[m_band] * (1.0 - b_field[m_band, None]) + b_col * b_field[m_band, None]
    panel = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

    glow = Image.new("RGB", (pw, ph), (0, 0, 0))
    dg = ImageDraw.Draw(glow)

    # Top L1 forward hot-loop current arrow (left -> right)
    draw_arrow(dg, 180, y_l1, pw - 180, y_l1, GOLD, width=4, head=11)
    for k in range(4):
        px = lerp(185, pw - 185, (t * 0.95 + k / 4.0) % 1.0)
        dg.ellipse((px - 5, y_l1 - 5, px + 5, y_l1 + 5), fill=WHITE)

    # Active Return Current arrow (right -> left: on far L4 when u=0, snaps up to close L2 when u=1!)
    yr_i = int(round(y_ret))
    draw_arrow(dg, pw - 180, yr_i, 180, yr_i, st_col, width=4, head=11)
    for k in range(4):
        px = lerp(pw - 185, 185, (t * 0.95 + k / 4.0) % 1.0)
        dg.ellipse((px - 5, yr_i - 5, px + 5, yr_i + 5), fill=WHITE)

    # Caliper vertical distance h_gnd arrow between L1 and active return ground plane!
    if yr_i - y_l1 > 28:
        draw_arrow(dg, 118, y_l1 + 4, 118, yr_i - 4, WHITE, width=3, head=9, both=True)
    else:
        draw_arrow(dg, 118, y_l1 - 24, 118, y_l1, GREEN, width=3, head=8)
        draw_arrow(dg, 118, yr_i + 24, 118, yr_i, GREEN, width=3, head=8)

    out = add_glow_layer(panel, glow, blur_r=7.0, gain=0.95)
    d = ImageDraw.Draw(out)

    draw_pill_vfx(d, 20, 16, "400x REAL IPC-TM-650 SLICE · MLCC ELECTRODES & RETURN PLANE",
                  bg=(10, 18, 30), fg=CYAN, font=F(MONO_B, 16), px=11, py=4)
    h_mm = lerp(1.20, 0.10, u)
    h_lbl = f"h_GND = {h_mm:.2f} mm ({'L2 SHIELD!' if u > 0.55 else 'L4 FAR GND'})"
    bb = d.textbbox((0, 0), h_lbl, font=F(MONO_B, 16))
    draw_pill_vfx(d, pw - (bb[2] - bb[0]) - 42, 16, h_lbl, bg=st_col, fg=(8, 12, 18), font=F(MONO_B, 16), px=11, py=4)

    # Crisp layer labels on the left dark epoxy margin
    draw_pill_vfx(d, 20, y_l1 - 14, "L1 HOT", bg=(16, 24, 38), fg=GOLD, font=F(MONO_B, 14), px=8, py=2)
    if u > 0.35:
        draw_pill_vfx(d, 20, y_l2 + 12, "L2 PGND (0.10mm)", bg=GREEN, fg=(8, 12, 18), font=F(MONO_B, 14), px=8, py=2)
    draw_pill_vfx(d, 20, y_l4 - 14, "L4 GND", bg=(16, 24, 38), fg=SLATE if u > 0.5 else AMBER, font=F(MONO_B, 14), px=8, py=2)

    if u < 0.5:
        msg = f"1.20 mm FR-4 GAP -> LARGE B-FIELD AREA · L = {phys['l_loop']:.1f} nH · EMI {phys['emi_dbuv']:.1f} dBuV/m!"
    else:
        msg = f"0.10 mm L2 IMAGE CANCEL + 8 VIAS -> L = {phys['l_loop']:.1f} nH · EMI {phys['emi_dbuv']:.1f} dBuV/m PASS!"
    draw_pill_vfx(d, 20, ph - 48, msg, bg=st_col, fg=(8, 12, 18), font=F(MONO_B, 15), px=11, py=5)
    return out


# ==============================================================================
# 4. ACT 3 REAL LAB FAILURE-ANALYSIS INSPECTOR VFX (3 TABS!)
# ==============================================================================
def apply_act3_trap1_flir_vfx(im: Image.Image, t: float) -> Image.Image:
    out = im.copy()
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    dg = ImageDraw.Draw(glow)
    # Pulsing reticle locked to measured QFN hotspot center (545, 725)
    r_p = int(46 + 10 * math.sin(t * 8.0))
    dg.ellipse((545 - r_p, 725 - r_p, 545 + r_p, 725 + r_p), outline=WHITE, width=4)
    dg.line((485, 725, 605, 725), fill=WHITE, width=2)
    dg.line((545, 665, 545, 785), fill=WHITE, width=2)
    out = add_glow_layer(out, glow, blur_r=8.5, gain=1.10)
    d = ImageDraw.Draw(out)

    # Calibrated Ironbow FLIR Colorbar (35..135 C)
    for py in range(420, 1220, 3):
        u = 1.0 - (py - 420) / 800.0
        col = tuple(int(v) for v in ironbow_rgb(np.array([u]))[0])
        d.rectangle((968, py, 998, py + 3), fill=col)
    d.rectangle((968, 420, 998, 1220), outline=WHITE, width=2)
    draw_pill_vfx(d, 872, 376, "135 C", bg=RED, fg=WHITE, font=F(MONO_B, 17), px=10, py=4)
    draw_pill_vfx(d, 882, 1232, "35 C", bg=(26, 46, 120), fg=WHITE, font=F(MONO_B, 17), px=10, py=4)
    draw_pill_vfx(d, 64, 590, "QFN MOSFET: 128 C AVALANCHE BAKE!", bg=RED, fg=WHITE, font=F(MONO_B, 17), px=12, py=5)
    draw_pill_vfx(d, 560, 1175, "INDUCTOR COOL: 64 C", bg=(20, 34, 54), fg=CYAN, font=F(MONO_B, 17), px=12, py=5)
    return out


def apply_act3_trap2_hprobe_vfx(im: Image.Image, t: float) -> Image.Image:
    out = im.copy()
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    dg = ImageDraw.Draw(glow)
    # Pulsing magnetic H-field rings around the real copper loop probe tip at ~(485, 1020)
    for k in range(3):
        u = (t * 0.90 + k / 3.0) % 1.0
        r = int(48 + u * 165)
        fade = 1.0 - u
        dg.ellipse((485 - r, 1030 - r, 485 + r, 1030 + r),
                   outline=(int(255 * fade), int(84 * fade), int(96 * fade)), width=4)
    out = add_glow_layer(out, glow, blur_r=8.0, gain=1.10)

    # Translucent mini CISPR 32 Spectrum Analyzer inset cleanly docked top-left (y=415..655)
    sx0, sy0, sx1, sy1 = 54, 412, 610, 650
    sw, sh = sx1 - sx0, sy1 - sy0
    bg_p = Image.new("RGB", (sw, sh), (8, 14, 24))
    out.paste(Image.blend(out.crop((sx0, sy0, sx1, sy1)), bg_p, 0.86), (sx0, sy0))
    d = ImageDraw.Draw(out)
    d.rounded_rectangle((sx0, sy0, sx1, sy1), radius=12, outline=RED, width=2)
    d.text((sx0 + 14, sy0 + 10), "CISPR 32 CLASS B (3m) · 30–300 MHz", font=F(MONO_B, 15), fill=CYAN)

    # Limit line 40 dBuV/m
    y_lim = sy0 + 132
    for xx in range(sx0 + 16, sx1 - 16, 14):
        d.line((xx, y_lim, min(sx1 - 16, xx + 8), y_lim), fill=GOLD, width=2)
    d.text((sx0 + 18, y_lim - 19), "40 dBuV/m LIMIT", font=F(MONO_B, 13), fill=GOLD)

    # Radiated spectrum trace with blazing +18.4 dB peak at 150 MHz!
    pts = []
    for i in range(90):
        u = i / 89.0
        f_mhz = 30.0 + u * 270.0
        # Peaks at 75 MHz, 150 MHz (58.4 dBuV/m!), 225 MHz
        val = 23.0 + 1.5 * math.sin(i * 1.7 + t * 14.0)
        val += 24.0 * math.exp(-((f_mhz - 75.0) / 11.0) ** 2)
        val += 35.4 * math.exp(-((f_mhz - 150.0) / 14.0) ** 2)
        val += 22.0 * math.exp(-((f_mhz - 225.0) / 13.0) ** 2)
        px = int(sx0 + 16 + u * (sw - 32))
        py = int(sy1 - 24 - clamp((val - 15.0) / 50.0, 0.0, 1.0) * (sh - 68))
        pts.append((px, py))
    d.line(pts, fill=RED, width=3)
    draw_pill_vfx(d, sx0 + 225, sy0 + 42, "150 MHz: 58.4 dBuV/m (+18.4 dB!)", bg=RED, fg=WHITE, font=F(MONO_B, 14), px=8, py=3)
    draw_pill_vfx(d, 58, 1265, "H-FIELD LOOP COUPLES DIRECTLY TO 16 nH HOT LOOP!", bg=AMBER, fg=(8, 12, 18), font=F(MONO_B, 16), px=12, py=5)
    return out


def apply_act3_trap3_avalanche_vfx(im: Image.Image, t: float) -> Image.Image:
    out = im.copy()
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    dg = ImageDraw.Draw(glow)
    # Pulsing reticle right on measured molten avalanche crater (591, 859)!
    rc = int(68 + 12 * math.sin(t * 9.0))
    dg.ellipse((591 - rc, 859 - rc, 591 + rc, 859 + rc), outline=RED, width=5)
    out = add_glow_layer(out, glow, blur_r=8.5, gain=1.15)
    out = draw_optical_loupe(out, 591, 859, dst_cx=240, dst_cy=625, radius=142, mag=2.2,
                             ring_col=RED, label="2.2x MELTED DIE!")
    d = ImageDraw.Draw(out)
    draw_pill_vfx(d, 412, 465, "48.0 V SPIKE > 40 V RATING -> AVALANCHE!", bg=RED, fg=WHITE, font=F(MONO_B, 17), px=12, py=5)
    draw_pill_vfx(d, 58, 1255, "500x DECAPPED HEXFET DIE · MOLTEN CRATER BY BOND PAD!", bg=AMBER, fg=(8, 12, 18), font=F(MONO_B, 16), px=12, py=5)
    return out


# ==============================================================================
# 5. ACT 4A STEP 3: REAL FIXED HARDWARE MACRO + R_BOOT SLEW & CLEAN OSCILLOSCOPE!
# ==============================================================================
def render_fix3_rboot_macro_sim(u: float, t: float, box=(40, 444, W - 40, 1272)) -> Image.Image:
    """
    FIX STEP 3 (ZERO CARTOONS!): Real fixed studio macro (buck_s4_fixed_macro.png) zoomed onto
    the tight SW bridge + 0402 R_BOOT resistor + 9 gold stitched PGND vias, paired with the live
    laboratory oscilloscope settling cleanly to V_SW = 25.2 V (ZERO RINGING!) & 29.4 dBuV/m PASS!
    """
    x0, y0, x1, y1 = box
    pw, ph = x1 - x0, y1 - y0
    ph_top = int(ph * 0.59)
    ph_bot = ph - ph_top
    u = clamp(u)

    phys = eval_buck_physics(d_cin_mm=1.5, l2_shield=1.0, r_boot_ohm=lerp(0.0, 4.7, u))
    f_full = load_full_9x16("buck_s4_fixed_macro.png")
    ch = min(1920, int(round(1080 * ph_top / pw)))
    y0_c = max(0, min(1920 - ch, 780 - ch // 2))
    top_im = f_full.crop((0, y0_c, 1080, y0_c + ch)).resize((pw, ph_top), Image.Resampling.LANCZOS)

    glow = Image.new("RGB", (pw, ph_top), (0, 0, 0))
    dg = ImageDraw.Draw(glow)
    # Highlight the REAL compact SW bridge + REAL 0402 R_BOOT resistor + 9 gold stitched PGND vias!
    sx, sy = pw / 1080.0, ph_top / float(ch)
    # R_BOOT 0402 sits at ~(362, 558) on s4_fixed_macro; tight SW bridge at x=495..635, y=640..815; stitched vias at x=165..325, y=880..1085
    rx, ry = int(362 * sx), int((558 - y0_c) * sy)
    dg.rounded_rectangle((rx - 52, ry - 26, rx + 52, ry + 26), radius=8, outline=GREEN, width=4)
    swx0, swy0 = int(498 * sx), int((615 - y0_c) * sy)
    swx1, swy1 = int(630 * sx), int((820 - y0_c) * sy)
    dg.rounded_rectangle((swx0, swy0, swx1, swy1), radius=8, outline=CYAN, width=3)
    vx0, vy0 = int(155 * sx), int((870 - y0_c) * sy)
    vx1, vy1 = int(330 * sx), int((1095 - y0_c) * sy)
    dg.rounded_rectangle((vx0, vy0, vx1, vy1), radius=10, outline=GOLD, width=3)

    top_im = add_glow_layer(top_im, glow, blur_r=7.0, gain=0.95)
    dt = ImageDraw.Draw(top_im)
    draw_pill_vfx(dt, 18, 14, "REAL FIXED MACRO · COMPACT SW BRIDGE + 4.7 Ohm R_BOOT",
                  bg=(10, 18, 30), fg=CYAN, font=F(MONO_B, 16), px=11, py=4)
    draw_pill_vfx(dt, rx + 62, max(62, ry - 14), f"R_BOOT: {lerp(0.0, 4.7, u):.1f} Ohm ({phys['t_r_ns']:.1f} ns)",
                  bg=GREEN, fg=(8, 12, 18), font=F(MONO_B, 15), px=9, py=3)
    draw_pill_vfx(dt, vx1 + 14, min(ph_top - 48, vy1 - 44), "9 STITCHED PGND VIAS",
                  bg=(14, 24, 38), fg=GOLD, font=F(MONO_B, 15), px=9, py=3)
    draw_pill_vfx(dt, swx0 - 10, min(ph_top - 48, swy1 + 12), "TINY SW BRIDGE",
                  bg=(14, 24, 38), fg=CYAN, font=F(MONO_B, 15), px=9, py=3)

    bot_im = _render_oscilloscope_panel(phys, t, pw, ph_bot)
    out = Image.new("RGB", (pw, ph), (8, 13, 21))
    out.paste(top_im, (0, 0))
    out.paste(bot_im, (0, ph_top))
    ImageDraw.Draw(out).line((0, ph_top, pw, ph_top), fill=GREEN, width=2)
    return out


# ==============================================================================
# 6. ACT 5 HERO BUCK VFX: CLEAN GOLDEN BUS-BAR POWER PULSES!
# ==============================================================================
def apply_act5_hero_buck_vfx(im: Image.Image, t: float) -> Image.Image:
    out = im.copy()
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    dg = ImageDraw.Draw(glow)
    paths = [
        [(62, 1580), (430, 1295)],
        [(520, 1245), (935, 1085)],
        [(310, 1390), (690, 1220)],
    ]
    for i, (p0, p1) in enumerate(paths):
        u = (t * 0.45 + i * 0.33) % 1.0
        px = lerp(p0[0], p1[0], u)
        py = lerp(p0[1], p1[1], u)
        dg.line((p0[0], p0[1], p1[0], p1[1]), fill=(78, 60, 22), width=3)
        dg.ellipse((px - 10, py - 10, px + 10, py + 10), fill=GOLD)
    return add_glow_layer(out, glow, blur_r=9.5, gain=1.12)
