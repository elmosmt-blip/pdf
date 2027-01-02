#!/usr/bin/env python3
"""
Standalone Real-Lab Cinema-Interactive v6.0 VFX & Telemetry Module
Reel #12 v2 — CASE-12: MLCC Class-II X5R/X7R DC Bias Capacitance Derating (-80%)
100% Verified against src/engine/calculators/powerThermalComp.js (calcXlXc @ f = 1.0 MHz).
Pure ASCII engineering labels (Inter + JetBrainsMono compatible).
"""
import math
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from _cinema_v6_core import render_outro_sonar

W, H = 1080, 1920

# Palette (Cinema-Interactive v6.0 Dark Lab)
BG_DARK   = (8, 12, 20)
PANEL_BG  = (11, 16, 28, 242)
PANEL_ALT = (16, 23, 39, 244)
BORDER_DIM = (52, 68, 98, 220)
WHITE     = (244, 248, 255)
SLATE     = (158, 174, 200)
DIM       = (106, 124, 152)
CRIMSON   = (255, 72, 88)
CORAL     = (255, 118, 86)
AMBER     = (255, 184, 52)
GOLD      = (255, 214, 92)
CYAN      = (56, 214, 255)
EMERALD   = (38, 226, 150)
VIOLET    = (168, 124, 255)

# Verified calcXlXc physics stages @ f_sw = 1.0 MHz, 5.0V rail, dI_L = 2.0 App
ECO_STAGES = [
    {
        "tag": "REV A · FAIL",
        "part": "0402 10uF 6.3V X5R @ 5.0V",
        "pkg": "0402 (0.5 mm3)",
        "t_diel": "1.0 um",
        "efield": "5.0 V/um",
        "c_nom": 10.0,
        "c_eff": 2.0,
        "loss": "-80%",
        "esl_nh": 0.8,
        "xc_mohm": 79.58,
        "xl_mohm": 5.03,
        "z_mohm": 74.55,
        "f0_mhz": 3.98,
        "z0_mohm": 20.00,
        "ripple_mv": 149.1,
        "color": CRIMSON,
        "status": "FAIL · 6.8x IMPEDANCE",
        "note": "5V across 1 um BaTiO3 locks 80% of dipoles rigid!",
    },
    {
        "tag": "ECO #1 · TRAP!",
        "part": "0402 10uF 16V X5R @ 5.0V",
        "pkg": "0402 (0.5 mm3)",
        "t_diel": "1.2 um",
        "efield": "4.2 V/um",
        "c_nom": 10.0,
        "c_eff": 2.8,
        "loss": "-72%",
        "esl_nh": 0.8,
        "xc_mohm": 56.84,
        "xl_mohm": 5.03,
        "z_mohm": 51.81,
        "f0_mhz": 3.36,
        "z0_mohm": 16.90,
        "ripple_mv": 103.6,
        "color": AMBER,
        "status": "STILL FAIL · CASE TOO SMALL",
        "note": "Higher V-rating in SAME 0402 case rescues only +0.8 uF!",
    },
    {
        "tag": "ECO #2 · BIG JUMP",
        "part": "0805 10uF 16V X7R @ 5.0V",
        "pkg": "0805 (3.1 mm3 · 6x VOL)",
        "t_diel": "2.8 um",
        "efield": "1.8 V/um",
        "c_nom": 10.0,
        "c_eff": 7.8,
        "loss": "-22%",
        "esl_nh": 0.7,
        "xc_mohm": 20.40,
        "xl_mohm": 4.40,
        "z_mohm": 16.01,
        "f0_mhz": 2.15,
        "z0_mohm": 9.47,
        "ripple_mv": 32.0,
        "color": CYAN,
        "status": "NEAR TARGET · -79% |Z|",
        "note": "6x larger 0805 case cuts E-field 3x -> 3.9x more real C!",
    },
    {
        "tag": "REV B · PASS",
        "part": "0805 22uF 16V X7R + 2x VIA",
        "pkg": "0805 SOFT-TERM · LOW ESL",
        "t_diel": "3.0 um",
        "efield": "1.67 V/um",
        "c_nom": 22.0,
        "c_eff": 16.5,
        "loss": "-25%",
        "esl_nh": 0.5,
        "xc_mohm": 9.65,
        "xl_mohm": 3.14,
        "z_mohm": 6.50,
        "f0_mhz": 1.75,
        "z0_mohm": 5.50,
        "ripple_mv": 13.0,
        "color": EMERALD,
        "status": "PASS · 11.5x IMPEDANCE DROP",
        "note": "16.5 uF effective @ 5V + 0.5 nH twin vias -> 13 mVpp!",
    },
]

# Font cache
_FONT_CACHE = {}
_SCRIM_CACHE = {}


def _font(kind: str, size: int):
    key = (kind, size)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    paths = {
        "bold": "/tmp/ttf/Inter-Bold.ttf",
        "reg": "/tmp/ttf/Inter-Regular.ttf",
        "mono": "/tmp/ttf/JetBrainsMono-Bold.ttf",
        "mono_reg": "/tmp/ttf/JetBrainsMono-Regular.ttf",
    }
    p = paths.get(kind, "/tmp/ttf/Inter-Bold.ttf")
    try:
        f = ImageFont.truetype(p, size)
    except Exception:
        f = ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f


def clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else (hi if v > hi else v)


def ease_out(t):
    t = clamp(t)
    return 1.0 - (1.0 - t) ** 3


def ease_in_out(t):
    t = clamp(t)
    return t * t * (3.0 - 2.0 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_rgb(c1, c2, t):
    t = clamp(t)
    return (
        int(round(c1[0] + (c2[0] - c1[0]) * t)),
        int(round(c1[1] + (c2[1] - c1[1]) * t)),
        int(round(c1[2] + (c2[2] - c1[2]) * t)),
    )


def _get_scrim(top_h=300, bot_h=540, top_a=215, bot_a=232):
    key = (top_h, bot_h, top_a, bot_a)
    if key in _SCRIM_CACHE:
        return _SCRIM_CACHE[key]
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    arr[..., 0] = 6
    arr[..., 1] = 10
    arr[..., 2] = 18
    if top_h > 0:
        y = np.linspace(1.0, 0.0, top_h, dtype=np.float32) ** 1.45
        arr[:top_h, :, 3] = (y[:, None] * top_a).astype(np.uint8)
    if bot_h > 0:
        y = np.linspace(0.0, 1.0, bot_h, dtype=np.float32) ** 1.35
        arr[H - bot_h :, :, 3] = np.maximum(
            arr[H - bot_h :, :, 3], (y[:, None] * bot_a).astype(np.uint8)
        )
    im = Image.fromarray(arr, mode="RGBA")
    _SCRIM_CACHE[key] = im
    return im


def apply_scrim(base_rgb: Image.Image, top_h=300, bot_h=540, top_a=215, bot_a=232):
    frame = base_rgb.copy()
    sc = _get_scrim(top_h, bot_h, top_a, bot_a)
    frame.paste(sc, (0, 0), sc)
    return frame


def blend_plates(p1: Image.Image, p2: Image.Image, alpha: float) -> Image.Image:
    alpha = clamp(alpha)
    if alpha <= 0.001:
        return p1.copy()
    if alpha >= 0.999:
        return p2.copy()
    return Image.blend(p1, p2, alpha)


def ken_burns(img: Image.Image, z0: float, z1: float, frac: float, dx=0.0, dy=0.0) -> Image.Image:
    z = lerp(z0, z1, clamp(frac))
    if abs(z - 1.0) < 0.001 and abs(dx) < 0.5 and abs(dy) < 0.5:
        return img.copy()
    cw = max(16, int(round(W / z)))
    ch = max(16, int(round(H / z)))
    cx = W * 0.5 + dx * frac
    cy = H * 0.5 + dy * frac
    x0 = int(round(clamp(cx - cw * 0.5, 0, W - cw)))
    y0 = int(round(clamp(cy - ch * 0.5, 0, H - ch)))
    return img.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.BILINEAR)


def _pill(draw: ImageDraw.ImageDraw, x: int, y: int, text: str, fg, bg_rgb=(16, 24, 40),
          border_rgb=None, font_size=22, pad_x=18, pad_y=8):
    f = _font("mono", font_size)
    bbox = draw.textbbox((0, 0), text, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    bw, bh = tw + pad_x * 2, th + pad_y * 2
    bcol = border_rgb if border_rgb is not None else fg
    draw.rounded_rectangle(
        [x, y, x + bw, y + bh],
        radius=bh // 2,
        fill=(bg_rgb[0], bg_rgb[1], bg_rgb[2], 244),
        outline=(bcol[0], bcol[1], bcol[2], 235),
        width=2,
    )
    draw.text((x + pad_x, y + pad_y - bbox[1]), text, font=f, fill=fg + (255,))
    return bw, bh


def _card(draw: ImageDraw.ImageDraw, box, border_col=BORDER_DIM, bg=PANEL_BG, radius=20, width=2):
    bc = border_col if len(border_col) == 4 else (border_col[0], border_col[1], border_col[2], 225)
    draw.rounded_rectangle(box, radius=radius, fill=bg, outline=bc, width=width)


def _draw_header(draw, badge_txt, badge_col, title_line1, title_line2=None, sub=None):
    _pill(draw, 44, 52, badge_txt, badge_col, bg_rgb=(14, 20, 34), font_size=21)
    y = 112
    f_t = _font("bold", 46)
    draw.text((44, y), title_line1, font=f_t, fill=WHITE + (255,))
    y += 54
    if title_line2:
        draw.text((44, y), title_line2, font=f_t, fill=badge_col + (255,))
        y += 54
    if sub:
        draw.text((44, y + 2), sub, font=_font("mono", 22), fill=SLATE + (255,))


def _draw_kpi_row(draw, y0, items, card_h=112):
    """items: list of (label, value, sub, accent_rgb)"""
    n = len(items)
    gap = 14
    x_start = 44
    total_w = W - 88
    cw = (total_w - gap * (n - 1)) // n
    for i, (lbl, val, sub, col) in enumerate(items):
        x0 = x_start + i * (cw + gap)
        x1 = x0 + cw
        _card(draw, [x0, y0, x1, y0 + card_h], border_col=col, bg=(14, 20, 34, 244), radius=14, width=2)
        draw.rectangle([x0 + 14, y0 + 2, x1 - 14, y0 + 6], fill=col + (255,))
        draw.text((x0 + 16, y0 + 16), lbl, font=_font("mono", 18), fill=SLATE + (255,))
        draw.text((x0 + 16, y0 + 42), val, font=_font("mono", 30), fill=col + (255,))
        draw.text((x0 + 16, y0 + 82), sub, font=_font("reg", 18), fill=WHITE + (255,))


def _progress_bar(draw, frac, accent=CYAN):
    y = H - 14
    draw.rectangle([0, y, W, H], fill=(12, 18, 30, 240))
    pw = int(round(W * clamp(frac)))
    if pw > 0:
        draw.rectangle([0, y, pw, H], fill=accent + (255,))


# ==============================================================================
# ACT 1 (0.0 .. 59.5s): THE 10 uF LIE — REAL-LAB 5V BUCK RIPPLE SCOPE + E-FIELD
# ==============================================================================
def render_act1_hook(t, t0, t1, s1_macro, s1_thermal, global_frac):
    lt = t - t0
    dur = max(0.01, t1 - t0)
    frac = clamp(lt / dur)

    # Smooth macro -> glowing E-field thermal crossfade starting at lt=22s
    th_alpha = ease_in_out((lt - 21.0) / 8.0)
    base = blend_plates(s1_macro, s1_thermal, th_alpha)
    frame = ken_burns(base, 1.00, 1.055, frac, dx=6.0, dy=-10.0)
    frame = apply_scrim(frame, top_h=305, bot_h=585, top_a=225, bot_a=238)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    _draw_header(
        d,
        "SMTINSIDER · CASE 12 · REAL-LAB BENCH",
        CRIMSON if th_alpha > 0.35 else AMBER,
        "10 uF ON PAPER.",
        "2.0 uF ON THE 5V RAIL.",
        "0402 10uF 6.3V X5R · f_sw = 1.0 MHz · -80% DC BIAS LOSS",
    )

    # Target probe reticle tracking tiny 0402 MLCC under spring-ground probe tip
    cx = int(504 + 6.0 * frac)
    cy = int(1130 - 10.0 * frac)
    pulse = 0.5 + 0.5 * math.sin(lt * 6.0)
    r_outer = int(58 + 10 * pulse)
    rc = CRIMSON if th_alpha > 0.25 else AMBER
    d.ellipse([cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer], outline=rc + (220,), width=3)
    d.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], outline=GOLD + (235,), width=2)
    # Crosshair ticks
    for ang in (0, 90, 180, 270):
        rad = math.radians(ang)
        x_a, y_a = cx + int(math.cos(rad) * 40), cy + int(math.sin(rad) * 40)
        x_b, y_b = cx + int(math.cos(rad) * (r_outer + 12)), cy + int(math.sin(rad) * (r_outer + 12))
        d.line([(x_a, y_a), (x_b, y_b)], fill=rc + (240,), width=3)

    # Callout pill connected to 0402 MLCC
    call_x, call_y = 56, 862
    d.line([(call_x + 310, call_y + 58), (cx - 44, cy - 36)], fill=rc + (230,), width=3)
    d.ellipse([cx - 50, cy - 42, cx - 38, cy - 30], fill=GOLD + (255,))
    _card(d, [call_x, call_y, call_x + 415, call_y + 112], border_col=rc, bg=(12, 18, 30, 242), radius=14)
    d.text((call_x + 18, call_y + 14), "DUT: 0402 10uF 6.3V X5R", font=_font("mono", 22), fill=GOLD + (255,))
    if th_alpha < 0.35:
        d.text((call_x + 18, call_y + 46), "PROBE: 1x COAX SPRING GND", font=_font("reg", 20), fill=WHITE + (255,))
        d.text((call_x + 18, call_y + 74), "DC BIAS = 5.0V (79% V_RATED)", font=_font("mono", 19), fill=AMBER + (255,))
    else:
        d.text((call_x + 18, call_y + 46), "E-FIELD = 5.0 V/um (SATURATED)", font=_font("mono", 20), fill=CRIMSON + (255,))
        d.text((call_x + 18, call_y + 74), "REAL C_EFF = 2.0 uF (-80%!)", font=_font("mono", 20), fill=WHITE + (255,))

    # Bottom Live 5V Buck Ripple Oscilloscope Card (y = 1345..1875)
    sx0, sy0, sx1, sy1 = 44, 1348, W - 44, 1732
    _card(d, [sx0, sy0, sx1, sy1], border_col=CRIMSON, bg=(9, 14, 24, 246), radius=18)
    d.text((sx0 + 22, sy0 + 16), "LIVE SCOPE · 5.0V BUCK OUTPUT RIPPLE (AC-COUPLED · 1 MHz)", font=_font("mono", 20), fill=CYAN + (255,))
    _pill(d, sx1 - 246, sy0 + 10, "6.8x OVER SPEC", CRIMSON, bg_rgb=(36, 12, 20), font_size=18, pad_x=12, pad_y=5)

    # Scope plot grid
    gx0, gy0, gx1, gy1 = sx0 + 26, sy0 + 60, sx1 - 26, sy1 - 58
    d.rectangle([gx0, gy0, gx1, gy1], fill=(6, 10, 18, 255), outline=(40, 56, 82, 220), width=1)
    for k in range(1, 8):
        xx = int(lerp(gx0, gx1, k / 8.0))
        d.line([(xx, gy0), (xx, gy1)], fill=(24, 34, 52, 255), width=1)
    for k in range(1, 4):
        yy = int(lerp(gy0, gy1, k / 4.0))
        d.line([(gx0, yy), (gx1, yy)], fill=(24, 34, 52, 255), width=1)
    mid_y = (gy0 + gy1) * 0.5
    d.line([(gx0, int(mid_y)), (gx1, int(mid_y))], fill=(56, 76, 108, 255), width=1)

    # Animated scope traces (4 cycles across plot, scrolling smoothly)
    phase_scroll = lt * 2.4
    n_pts = 220
    spice_pts = []
    real_pts = []
    # Reveal real trace dramatic surge at lt = 5..10s
    surge = ease_out((lt - 4.0) / 3.5)
    for i in range(n_pts):
        u = i / (n_pts - 1)
        x = gx0 + u * (gx1 - gx0)
        cyc = (u * 4.0 + phase_scroll) % 1.0
        # Triangular/sawtooth capacitor charge-discharge + ESL switching spike
        tri = (2.0 * cyc - 1.0) if cyc < 0.5 else (3.0 - 2.0 * cyc - 2.0)
        # Convert to clean symmetric triangle in [-1, 1]
        tri = (4.0 * cyc - 1.0) if cyc < 0.5 else (3.0 - 4.0 * cyc)
        # SPICE Lie: 22 mVpp -> +/- 14 px
        y_sp = mid_y - tri * 14.0
        spice_pts.append((x, y_sp))
        # Real Bench: 149 mVpp + high-freq ringing at switching edges!
        ring = math.exp(-cyc * 14.0) * math.sin(cyc * 58.0) * 28.0
        ring2 = math.exp(-((cyc - 0.5) % 1.0) * 16.0) * math.sin(((cyc - 0.5) % 1.0) * 62.0) * 22.0
        amp = lerp(16.0, 92.0, surge)
        y_rl = clamp(mid_y - tri * amp - (ring - ring2) * surge, gy0 + 8, gy1 - 8)
        real_pts.append((x, y_rl))

    # Draw SPICE dashed emerald curve
    for i in range(0, len(spice_pts) - 2, 4):
        d.line([spice_pts[i], spice_pts[i + 2]], fill=EMERALD + (210,), width=3)
    # Draw Real Bench crimson curve with bright core
    d.line(real_pts, fill=(190, 32, 48, 220), width=7)
    d.line(real_pts, fill=CRIMSON + (255,), width=3)

    # Legend inside bottom of scope card
    ly = sy1 - 44
    d.line([(gx0 + 6, ly + 12), (gx0 + 44, ly + 12)], fill=EMERALD + (255,), width=4)
    d.text((gx0 + 54, ly), "SPICE (10 uF @ 0V): 22 mVpp", font=_font("mono", 19), fill=EMERALD + (255,))
    d.line([(gx0 + 445, ly + 12), (gx0 + 483, ly + 12)], fill=CRIMSON + (255,), width=4)
    d.text((gx0 + 492, ly), "BENCH (2.0 uF @ 5V): 149 mVpp!", font=_font("mono", 19), fill=CRIMSON + (255,))

    # KPI Row below scope (y = 1748..1860)
    _draw_kpi_row(
        d,
        1748,
        [
            ("REAL C_EFF @ 5V", "2.0 uF", "NOMINAL: 10 uF (-80%)", CRIMSON),
            ("Xc @ 1.0 MHz", "79.58 mOhm", "SPICE LIE: 15.92 (5.0x)", AMBER),
            ("NET |Z| @ 1MHz", "74.55 mOhm", "SPICE LIE: 10.89 (6.8x)", CORAL),
        ],
        card_h=112,
    )

    _progress_bar(d, global_frac, accent=CRIMSON)
    frame.paste(ov, (0, 0), ov)
    return frame


# ==============================================================================
# ACT 2 (59.5 .. 131.5s): 500x METALLOGRAPHY + FERROELECTRIC BaTiO3 DIPOLE LAB
# ==============================================================================
def render_act2_physics(t, t0, t1, s2_xsec, global_frac):
    lt = t - t0
    dur = max(0.01, t1 - t0)
    frac = clamp(lt / dur)

    frame = ken_burns(s2_xsec, 1.00, 1.045, frac, dx=0.0, dy=0.0)
    frame = apply_scrim(frame, top_h=285, bot_h=640, top_a=210, bot_a=236)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    _draw_header(
        d,
        "ACT 02 · 500x METALLOGRAPHY · BaTiO3 PHYSICS",
        AMBER,
        "5 VOLTS / 1 MICRON",
        "= 5.0 MV/m ELECTRIC FIELD",
        "CLASS-II FERROELECTRIC DIPOLES LOCK RIGID UNDER DC BIAS",
    )

    # Dynamic DC Bias sweep animation: 0V -> 5.0V over lt=16..42s, holds at 5.0V
    v_frac = ease_in_out((lt - 14.0) / 24.0)
    v_dc = 5.0 * v_frac
    # Realistic 0402 10uF 6.3V X5R C(V) derating curve: 10.0 uF @ 0V -> 2.0 uF @ 5.0V
    c_now = 10.0 / (1.0 + 0.16 * (v_dc ** 2))  # @5V -> 10/(1+4)=2.00 uF exact!
    pct_now = 100.0 * (c_now / 10.0)
    ef_now = v_dc  # V/um for 1.0 um dielectric
    eps_r = int(round(3200 * (c_now / 10.0)))
    state_col = lerp_rgb(EMERALD, CRIMSON, clamp(v_frac * 1.15))

    # TOP-MID INTERACTIVE FERROELECTRIC BaTiO3 DIPOLE CHAMBER (y = 296..686)
    cx0, cy0, cx1, cy1 = 44, 296, W - 44, 686
    _card(d, [cx0, cy0, cx1, cy1], border_col=state_col, bg=(10, 15, 26, 244), radius=18)
    d.text((cx0 + 22, cy0 + 16), "FERROELECTRIC BaTiO3 GRAIN LATTICE (LIVE E-FIELD SIM)", font=_font("mono", 20), fill=CYAN + (255,))
    _pill(
        d,
        cx1 - 246,
        cy0 + 10,
        f"V_DC = {v_dc:.1f} V",
        state_col,
        bg_rgb=(20, 26, 40),
        font_size=20,
        pad_x=14,
        pad_y=5,
    )

    # Top & bottom metallic Nickel Electrode plates inside simulation chamber
    px0, py0, px1, py1 = cx0 + 24, cy0 + 62, cx1 - 24, cy1 - 70
    d.rectangle([px0, py0, px1, py0 + 18], fill=(168, 178, 194, 255), outline=WHITE + (200,), width=1)
    d.rectangle([px0, py1 - 18, px1, py1], fill=(168, 178, 194, 255), outline=WHITE + (200,), width=1)
    d.text((px0 + 12, py0 + 1), f"+ {v_dc:.1f}V NICKEL ELECTRODE PLATE (+)", font=_font("mono", 14), fill=(12, 16, 24, 255))
    d.text((px0 + 12, py1 - 17), "0.0V GND NICKEL ELECTRODE PLATE (-)", font=_font("mono", 14), fill=(12, 16, 24, 255))

    # Dielectric interior chamber
    d.rectangle([px0, py0 + 18, px1, py1 - 18], fill=(24, 22, 20, 255))
    # Subtle E-field vertical stress lines scaling with v_frac
    if v_frac > 0.05:
        n_lines = 11
        for k in range(n_lines):
            lx = int(lerp(px0 + 42, px1 - 42, k / (n_lines - 1)))
            alpha_l = int(45 + 135 * v_frac)
            d.line([(lx, py0 + 22), (lx, py1 - 22)], fill=(state_col[0], state_col[1], state_col[2], alpha_l), width=2)
            # Downward arrow tip
            ay = int(lerp(py0 + 40, py1 - 40, (lt * 0.7 + k * 0.13) % 1.0))
            d.polygon([(lx, ay + 9), (lx - 5, ay - 3), (lx + 5, ay - 3)], fill=state_col + (alpha_l,))

    # 3 rows x 8 cols of Ti4+ ferroelectric electric dipoles!
    # At 0V: dipoles swing freely in varied angles driven by AC ripple!
    # At 5V: 80% of dipoles snap & lock rigidly vertical (saturated -> cannot swing with AC!)
    rows, cols = 3, 8
    for r in range(rows):
        for c in range(cols):
            idx = r * cols + c
            gx = int(lerp(px0 + 58, px1 - 58, c / (cols - 1)))
            gy = int(lerp(py0 + 58, py1 - 58, r / (rows - 1)))
            # Deterministic base orientation + AC thermal swing
            seed_ang = ((idx * 137.5) % 360.0) * math.pi / 180.0
            ac_swing = 0.65 * math.sin(lt * 5.2 + idx * 0.7) * (1.0 - 0.85 * v_frac)
            # Target locked angle = +pi/2 (pointing straight down along DC E-field!)
            # 80% of dipoles saturate hard; 20% retain tiny wobble
            lock_strength = clamp(v_frac * (1.15 if (idx % 5 != 0) else 0.55))
            ang = lerp(seed_ang + ac_swing, math.pi * 0.5 + 0.08 * math.sin(lt * 4.0 + idx), lock_strength)
            locked = lock_strength > 0.72
            dcol = CRIMSON if locked else EMERALD
            # Grain circle
            d.ellipse([gx - 22, gy - 22, gx + 22, gy + 22], fill=(32, 30, 34, 240), outline=dcol + (180,), width=2)
            # Dipole arrow inside crystal grain
            dx = int(math.cos(ang) * 14)
            dy = int(math.sin(ang) * 14)
            d.line([(gx - dx, gy - dy), (gx + dx, gy + dy)], fill=dcol + (255,), width=4)
            d.ellipse([gx + dx - 4, gy + dy - 4, gx + dx + 4, gy + dy + 4], fill=WHITE + (255,))

    # Live physics equation bar at bottom of chamber
    d.text(
        (cx0 + 24, cy1 - 54),
        f"E = {v_dc:.1f}V / 1.0um = {ef_now:.1f} MV/m   |   eps_r ~ {eps_r}   |   C_EFF = {c_now:.1f} uF ({pct_now:.0f}%)",
        font=_font("mono", 20),
        fill=GOLD if v_frac > 0.5 else EMERALD,
    )
    status_line = "DIPOLES FREE TO SWING (LINEAR)" if v_frac < 0.25 else (
        "SATURATING CRYSTAL DOMAINS..." if v_frac < 0.78 else "80% DIPOLES LOCKED RIGID -> C COLLAPSES 5x!"
    )
    d.text((cx0 + 24, cy1 - 28), status_line, font=_font("bold", 19), fill=state_col + (255,))

    # DIRECT MICROSCOPY CALLOUT ON THE REAL 500x CROSS-SECTION (y = 750..1150)
    # Dimension bracket right beside the razor-thin stacked nickel layers!
    bx = 936
    d.line([(bx, 815), (bx, 1085)], fill=GOLD + (245,), width=3)
    d.line([(bx - 16, 815), (bx + 10, 815)], fill=GOLD + (245,), width=3)
    d.line([(bx - 16, 1085), (bx + 10, 1085)], fill=GOLD + (245,), width=3)
    _pill(d, 56, 706, "500x REAL 0402 X5R CROSS-SECTION · t_diel ~ 1.0 um", GOLD, bg_rgb=(16, 20, 30), font_size=19)
    _pill(d, 594, 1178, "HUNDREDS OF Ni PLATES · 1 um GAP", AMBER, bg_rgb=(16, 20, 30), font_size=18)

    # BOTTOM LIVE DC-BIAS DERATING CURVE C(V_DC) + REACTANCE SHIFT (y = 1236..1870)
    px0, py0, px1, py1 = 44, 1236, W - 44, 1732
    _card(d, [px0, py0, px1, py1], border_col=CYAN, bg=(10, 15, 26, 246), radius=18)
    d.text((px0 + 22, py0 + 16), "CLASS-II X5R DC BIAS DERATING CURVE · 0402 10uF 6.3V", font=_font("mono", 20), fill=WHITE + (255,))

    # Graph box
    gx0, gy0, gx1, gy1 = px0 + 82, py0 + 62, px1 - 36, py1 - 66
    d.rectangle([gx0, gy0, gx1, gy1], fill=(7, 11, 20, 255), outline=(48, 66, 98, 220), width=1)
    # Grid & axis labels (Y: 0..10 uF, X: 0..6.3 V)
    for u_val in (0, 2, 4, 6, 8, 10):
        yy = int(lerp(gy1, gy0, u_val / 10.0))
        d.line([(gx0, yy), (gx1, yy)], fill=(26, 38, 58, 255), width=1)
        d.text((px0 + 16, yy - 10), f"{u_val:2d}uF", font=_font("mono", 17), fill=SLATE + (255,))
    for v_val in (0, 1, 2, 3, 4, 5, 6):
        xx = int(lerp(gx0, gx1, v_val / 6.3))
        d.line([(xx, gy0), (xx, gy1)], fill=(26, 38, 58, 255), width=1)
        d.text((xx - 12, gy1 + 8), f"{v_val}V", font=_font("mono", 17), fill=SLATE + (255,))

    # Ideal Class-I C0G flat reference line (100% linear)
    for x_d in range(gx0, gx1 - 12, 18):
        d.line([(x_d, gy0 + 4), (x_d + 10, gy0 + 4)], fill=EMERALD + (190,), width=3)
    d.text((gx0 + 14, gy0 + 10), "IDEAL / C0G CLASS-I (0% BIAS LOSS)", font=_font("mono", 16), fill=EMERALD + (235,))

    # 0805 X7R comparison curve (gentle drop: 10uF -> 7.8uF @ 5V)
    pts_0805 = []
    for i in range(80):
        vv = 6.3 * i / 79.0
        cc = 10.0 / (1.0 + 0.01128 * (vv ** 2))  # @5V -> 7.80 uF
        pts_0805.append((lerp(gx0, gx1, vv / 6.3), lerp(gy1, gy0, cc / 10.0)))
    d.line(pts_0805, fill=CYAN + (170,), width=3)
    d.text((gx1 - 328, int(lerp(gy1, gy0, 7.8 / 10.0)) - 38), "0805 16V X7R: 7.8 uF (-22%)", font=_font("mono", 16), fill=CYAN + (235,))

    # 0402 6.3V X5R cliff curve (10uF -> 2.0uF @ 5V!)
    pts_0402 = []
    for i in range(90):
        vv = 6.3 * i / 89.0
        cc = 10.0 / (1.0 + 0.16 * (vv ** 2))
        pts_0402.append((lerp(gx0, gx1, vv / 6.3), lerp(gy1, gy0, cc / 10.0)))
    d.line(pts_0402, fill=CRIMSON + (255,), width=5)

    # Animated live marker dot on the 0402 cliff curve!
    mx = int(lerp(gx0, gx1, v_dc / 6.3))
    my = int(lerp(gy1, gy0, c_now / 10.0))
    d.line([(mx, gy0), (mx, gy1)], fill=GOLD + (165,), width=2)
    d.ellipse([mx - 13, my - 13, mx + 13, my + 13], fill=state_col + (255,), outline=WHITE + (255,), width=3)
    lbl_x = clamp(mx - 145, gx0 + 8, gx1 - 295)
    lbl_y = clamp(my - 54, gy0 + 36, gy1 - 50)
    _pill(d, int(lbl_x), int(lbl_y), f"{v_dc:.1f}V -> {c_now:.1f}uF ({pct_now:.0f}%)", state_col, bg_rgb=(16, 20, 34), font_size=18, pad_x=10, pad_y=4)

    d.text((px0 + 24, py1 - 36), "DC BIAS VOLTAGE ACROSS MLCC TERMINALS (VOLTS)", font=_font("mono", 17), fill=SLATE + (255,))

    # KPI Row showing exact calcXlXc shift!
    xc_now = 1e3 / (2.0 * math.pi * 1e6 * (c_now * 1e-6))
    xl_now = 5.03
    z_now = abs(xc_now - xl_now)
    f0_now = 1.0 / (2.0 * math.pi * math.sqrt((c_now * 1e-6) * 0.8e-9)) / 1e6
    _draw_kpi_row(
        d,
        1748,
        [
            ("NET |Z| @ 1MHz", f"{z_now:.2f} mOhm", "WAS 10.89 mOhm (6.8x!)", state_col),
            ("SELF-RESONANCE", f"{f0_now:.2f} MHz", "SHIFTED FROM 1.78 MHz", AMBER),
            ("Z0_LC PEAK", "20.00 mOhm", "PHASE MARGIN LOSS!", CORAL),
        ],
        card_h=112,
    )

    _progress_bar(d, global_frac, accent=AMBER)
    frame.paste(ov, (0, 0), ov)
    return frame


# ==============================================================================
# ACT 3 (131.5 .. 207.5s): 3 MLCC TRAPS + 300x IPC 45-DEG FLEX CRACK AUTOPSY
# ==============================================================================
def render_act3_traps(t, t0, t1, s3_crack, global_frac):
    lt = t - t0
    dur = max(0.01, t1 - t0)
    frac = clamp(lt / dur)

    frame = ken_burns(s3_crack, 1.00, 1.06, frac, dx=-8.0, dy=6.0)
    frame = apply_scrim(frame, top_h=285, bot_h=650, top_a=210, bot_a=238)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Sub-phase selector synced to vo_03_traps.wav (73s):
    # 0..24.5s -> TRAP 1 (Voltage Rating Myth)
    # 24.5..48.5s -> TRAP 2 (Triple Stacking Collapse: 10uF -> 1.4uF)
    # 48.5..76.0s -> TRAP 3 (45-deg Flex Crack + Piezoelectric Singing)
    if lt < 24.5:
        trap_idx = 0
        sub_f = ease_out(lt / 3.5)
    elif lt < 48.5:
        trap_idx = 1
        sub_f = ease_out((lt - 24.5) / 3.5)
    else:
        trap_idx = 2
        sub_f = ease_out((lt - 48.5) / 3.5)

    _draw_header(
        d,
        "ACT 03 · 300x IPC FAILURE ANALYSIS",
        CRIMSON,
        "3 MLCC TRAPS THAT",
        "DESTROY POWER RAILS",
        "VOLTAGE MYTH · TRIPLE DERATING · 45-DEG SHEAR CRACK",
    )

    # Progress tabs for the 3 Traps (y = 286..334)
    tabs = [("TRAP 1: V-RATING MYTH", AMBER), ("TRAP 2: TRIPLE STACK", CORAL), ("TRAP 3: 45-DEG CRACK", CRIMSON)]
    tx = 44
    for i, (tlbl, tcol) in enumerate(tabs):
        active = (i == trap_idx)
        bw = 320
        bg = (tcol[0] // 5 + 12, tcol[1] // 5 + 12, tcol[2] // 5 + 14, 246) if active else (12, 18, 30, 235)
        bc = tcol if active else (46, 60, 88)
        _card(d, [tx, 286, tx + bw, 336], border_col=bc, bg=bg, radius=12, width=3 if active else 1)
        d.text((tx + 16, 301), tlbl, font=_font("mono", 18), fill=(WHITE if active else DIM) + (255,))
        tx += bw + 16

    # On Trap 3, highlight the REAL 45-deg crack directly on s3_flex_crack.png!
    if trap_idx == 2:
        pulse = 0.5 + 0.5 * math.sin(lt * 7.0)
        # Crack runs diagonally from solder heel (~690, 1410) up-left to (~140, 620)
        d.line([(665, 1380), (265, 760)], fill=(255, 64, 78, int(110 + 90 * pulse)), width=14)
        d.line([(665, 1380), (265, 760)], fill=GOLD + (235,), width=3)
        _pill(d, 56, 645, "45-DEG SHEAR CRACK SLICING Ni PLATES -> DEAD SHORT!", CRIMSON, bg_rgb=(28, 10, 16), font_size=19)
        _pill(d, 496, 1185, "INITIATES AT SOLDER FILLET HEEL", GOLD, bg_rgb=(24, 18, 10), font_size=18)

    # MAIN BOTTOM FORENSIC INSPECTOR CARD (y = 1265..1866)
    bx0, by0, bx1, by1 = 44, 1268, W - 44, 1864
    active_col = tabs[trap_idx][1]
    _card(d, [bx0, by0, bx1, by1], border_col=active_col, bg=(10, 15, 26, 248), radius=20, width=3)

    if trap_idx == 0:
        d.text((bx0 + 26, by0 + 22), "TRAP 1 · THE VOLTAGE RATING MYTH (SAME 0402 CASE!)", font=_font("bold", 28), fill=AMBER + (255,))
        d.text((bx0 + 26, by0 + 60), "E = V_DC / t_diel -> PACKAGE VOLUME DRIVES LOSS, NOT V-RATING!", font=_font("mono", 19), fill=SLATE + (255,))

        bars = [
            ("0402 10uF 6.3V X5R @ 5V", 2.0, 10.0, "2.0 uF (-80%) · FAIL", CRIMSON),
            ("0402 10uF 16V  X5R @ 5V", 2.8, 10.0, "2.8 uF (-72%) · STILL FAIL!", AMBER),
            ("0805 10uF 16V  X7R @ 5V", 7.8, 10.0, "7.8 uF (-22%) · 6x VOL WINS!", EMERALD),
        ]
        yy = by0 + 114
        for lbl, val, vmax, rtxt, col in bars:
            d.text((bx0 + 28, yy), lbl, font=_font("mono", 21), fill=WHITE + (255,))
            d.text((bx1 - 392, yy), rtxt, font=_font("mono", 19), fill=col + (255,))
            bar_x0, bar_x1 = bx0 + 28, bx1 - 28
            d.rounded_rectangle([bar_x0, yy + 32, bar_x1, yy + 74], radius=10, fill=(20, 28, 44, 255))
            fw = int((bar_x1 - bar_x0) * (val / vmax) * sub_f)
            if fw > 12:
                d.rounded_rectangle([bar_x0, yy + 32, bar_x0 + fw, yy + 74], radius=10, fill=col + (245,))
            yy += 116

        _card(d, [bx0 + 24, by1 - 118, bx1 - 24, by1 - 22], border_col=GOLD, bg=(22, 18, 10, 244), radius=14)
        d.text((bx0 + 44, by1 - 102), "MYTH BUSTED:", font=_font("bold", 22), fill=GOLD + (255,))
        d.text((bx0 + 44, by1 - 68), "Bumping 6.3V -> 16V inside 0402 STILL leaves |Z| = 51.81 mOhm!", font=_font("mono", 20), fill=WHITE + (255,))

    elif trap_idx == 1:
        d.text((bx0 + 26, by0 + 22), "TRAP 2 · TRIPLE-STACKING CAPACITANCE COLLAPSE", font=_font("bold", 28), fill=CORAL + (255,))
        d.text((bx0 + 26, by0 + 60), "DC BIAS + 85 degC X5R HEAT + TOLERANCE + CRYSTAL AGING", font=_font("mono", 19), fill=SLATE + (255,))

        steps = [
            ("CATALOG NOMINAL", 10.0, "10.0 uF (100%)", SLATE),
            ("+ 5.0V DC BIAS (-80%)", 2.00, "2.00 uF (20%)", CRIMSON),
            ("+ 85 degC X5R HEAT (-15%)", 1.70, "1.70 uF (17%)", CORAL),
            ("+ FACTORY TOL (-10%)", 1.53, "1.53 uF (15%)", AMBER),
            ("+ 1000hr AGING (-8%)", 1.40, "1.40 uF (14% LEFT!)", CRIMSON),
        ]
        yy = by0 + 110
        for idx_s, (lbl, val, rtxt, col) in enumerate(steps):
            vis = ease_out((lt - 24.5 - idx_s * 3.0) / 2.2)
            d.text((bx0 + 28, yy), lbl, font=_font("mono", 20), fill=WHITE + (255,))
            d.text((bx1 - 285, yy), rtxt, font=_font("mono", 20), fill=col + (255,))
            bar_x0, bar_x1 = bx0 + 28, bx1 - 28
            d.rounded_rectangle([bar_x0, yy + 28, bar_x1, yy + 58], radius=8, fill=(20, 28, 44, 255))
            fw = max(10, int((bar_x1 - bar_x0) * (val / 10.0) * vis))
            if vis > 0.02:
                d.rounded_rectangle([bar_x0, yy + 28, bar_x0 + fw, yy + 58], radius=8, fill=col + (245,))
            yy += 74

        _card(d, [bx0 + 24, by1 - 102, bx1 - 24, by1 - 20], border_col=CRIMSON, bg=(30, 12, 18, 244), radius=14)
        d.text((bx0 + 42, by1 - 86), "REALITY CHECK: 86% OF YOUR BOM CAPACITANCE IS GONE!", font=_font("bold", 22), fill=CRIMSON + (255,))
        d.text((bx0 + 42, by1 - 52), "Fix: Switch X5R -> X7R (+125 degC) + derate by >= 50% margin.", font=_font("mono", 19), fill=WHITE + (255,))

    else:
        d.text((bx0 + 26, by0 + 22), "TRAP 3 · 45-DEG FLEX CRACK & PIEZOELECTRIC SINGING", font=_font("bold", 28), fill=CRIMSON + (255,))
        d.text((bx0 + 26, by0 + 60), "BRITTLE BaTiO3 CERAMIC + LARGE 0805/1206 NEAR V-SCORE EDGE", font=_font("mono", 19), fill=SLATE + (255,))

        rows_f = [
            ("FAILURE MODE", "Board flex snaps 45-deg crack from fillet across Ni plates", CRIMSON),
            ("FIELD RESULT", "Internal short across 5V rail -> thermal runaway / board fire!", CORAL),
            ("PIEZO EFFECT", "AC ripple makes Class-II BaTiO3 vibrate -> audible PCB whine", AMBER),
            ("IPC-7351 FIX", "Orient caps PARALLEL to V-score + SOFT-TERM electrodes", EMERALD),
            ("AUDIO / PLL", "Class-I C0G / NP0: 0% DC bias loss + ZERO piezo whine!", CYAN),
        ]
        yy = by0 + 110
        for tag, desc, col in rows_f:
            _card(d, [bx0 + 24, yy, bx1 - 24, yy + 80], border_col=col, bg=(15, 22, 36, 244), radius=12)
            _pill(d, bx0 + 38, yy + 18, tag, col, bg_rgb=(20, 26, 42), font_size=17, pad_x=12, pad_y=6)
            d.text((bx0 + 236, yy + 26), desc, font=_font("reg", 20), fill=WHITE + (255,))
            yy += 92

    _progress_bar(d, global_frac, accent=active_col)
    frame.paste(ov, (0, 0), ov)
    return frame


# ==============================================================================
# ACT 4A (207.5 .. 287.5s): LIVE INTERACTIVE PCB ENGINEERING TOOLKIT 3D (XL-XC)
# ==============================================================================
def _z_at_freq(f_hz, c_uf, esl_nh, esr_mohm=3.0):
    xc = 1.0 / (2.0 * math.pi * f_hz * (c_uf * 1e-6))
    xl = 2.0 * math.pi * f_hz * (esl_nh * 1e-9)
    esr = esr_mohm * 1e-3
    return math.sqrt(esr * esr + (xl - xc) ** 2) * 1e3  # in mOhm


def render_act4a_toolkit(t, t0, t1, s5_bg, global_frac):
    lt = t - t0
    # Sync exact ECO timestamps to vo_04_fix.wav (starts at 208.5s):
    # Step 0 (Rev A):   t = 207.5..227.5s (lt = 0..20.0s)
    # Step 1 (ECO #1):  t = 227.5..244.0s (lt = 20.0..36.5s)
    # Step 2 (ECO #2):  t = 244.0..265.0s (lt = 36.5..57.5s)
    # Step 3 (Rev B):   t = 265.0..287.5s (lt = 57.5..80.0s)
    cuts = [0.0, 20.0, 36.5, 57.5, 80.0]
    stage_idx = 0
    for i in range(4):
        if lt >= cuts[i]:
            stage_idx = i
    prev_idx = max(0, stage_idx - 1)
    trans = ease_in_out((lt - cuts[stage_idx]) / 1.4) if stage_idx > 0 else 1.0

    st_prev = ECO_STAGES[prev_idx]
    st_curr = ECO_STAGES[stage_idx]
    c_eff = lerp(st_prev["c_eff"], st_curr["c_eff"], trans)
    esl = lerp(st_prev["esl_nh"], st_curr["esl_nh"], trans)
    xc_m = lerp(st_prev["xc_mohm"], st_curr["xc_mohm"], trans)
    xl_m = lerp(st_prev["xl_mohm"], st_curr["xl_mohm"], trans)
    z_m = lerp(st_prev["z_mohm"], st_curr["z_mohm"], trans)
    f0_m = lerp(st_prev["f0_mhz"], st_curr["f0_mhz"], trans)
    rip_m = lerp(st_prev["ripple_mv"], st_curr["ripple_mv"], trans)
    accent = lerp_rgb(st_prev["color"], st_curr["color"], trans)

    # Darkened real-lab board studio backdrop
    bg_arr = (np.asarray(s5_bg, dtype=np.float32) * 0.24 + np.array([6, 10, 18], dtype=np.float32) * 0.76)
    frame = Image.fromarray(np.clip(bg_arr, 0, 255).astype(np.uint8))

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    _draw_header(
        d,
        "ACT 04 · PCB ENGINEERING TOOLKIT 3D · CASE 12 (XL-XC)",
        accent,
        "4-STAGE ECO FIX:",
        f"|Z| = {z_m:.2f} mOhm @ 1 MHz",
        f"{st_curr['part']}  ·  {st_curr['status']}",
    )

    # 4-STAGE ECO STEPPER BAR (y = 282..354)
    sx = 44
    sw = 236
    for i, st in enumerate(ECO_STAGES):
        active = (i == stage_idx)
        done = (i < stage_idx)
        col = st["color"]
        bg = (col[0] // 5 + 14, col[1] // 5 + 14, col[2] // 5 + 18, 248) if active else (12, 18, 30, 238)
        bc = col if (active or done) else (46, 62, 88)
        _card(d, [sx, 282, sx + sw, 356], border_col=bc, bg=bg, radius=12, width=3 if active else 1)
        d.text((sx + 12, 292), st["tag"], font=_font("mono", 17), fill=(col if (active or done) else DIM) + (255,))
        d.text((sx + 12, 318), f"C={st['c_eff']:.1f}uF  |Z|={st['z_mohm']:.1f}", font=_font("mono", 16), fill=(WHITE if active else SLATE) + (255,))
        sx += sw + 16

    # LIVE LOG-LOG IMPEDANCE V-CURVE |Z(f)| (100 kHz .. 50 MHz) (y = 374..1038)
    px0, py0, px1, py1 = 44, 374, W - 44, 1038
    _card(d, [px0, py0, px1, py1], border_col=accent, bg=(9, 14, 25, 248), radius=20, width=3)
    d.text((px0 + 24, py0 + 18), "LIVE PDN |Z(f)| = sqrt(ESR^2 + (Xl - Xc)^2)", font=_font("mono", 20), fill=WHITE + (255,))
    _pill(d, px1 - 245, py0 + 12, f"f0 = {f0_m:.2f} MHz", accent, bg_rgb=(16, 22, 36), font_size=19, pad_x=12, pad_y=5)

    gx0, gy0, gx1, gy1 = px0 + 96, py0 + 68, px1 - 34, py1 - 74
    d.rectangle([gx0, gy0, gx1, gy1], fill=(6, 10, 18, 255), outline=(46, 64, 96, 230), width=1)

    # Log axes: f in [1e5 .. 5e7] Hz, |Z| in [2 .. 1000] mOhm
    log_fmin, log_fmax = math.log10(1e5), math.log10(5e7)
    log_zmin, log_zmax = math.log10(2.0), math.log10(1000.0)

    def fx(f_hz):
        return gx0 + (math.log10(f_hz) - log_fmin) / (log_fmax - log_fmin) * (gx1 - gx0)

    def zy(z_mohm):
        u = (math.log10(clamp(z_mohm, 2.0, 1000.0)) - log_zmin) / (log_zmax - log_zmin)
        return gy1 - u * (gy1 - gy0)

    # Y grid lines (mOhm)
    for zv, zlbl in [(3, "3m"), (10, "10m"), (30, "30m"), (100, "100m"), (300, "300m"), (1000, "1 Ohm")]:
        yy = int(zy(zv))
        d.line([(gx0, yy), (gx1, yy)], fill=(24, 34, 54, 255), width=1)
        d.text((px0 + 18, yy - 10), zlbl, font=_font("mono", 17), fill=SLATE + (255,))
    # X grid lines (freq)
    for fv, flbl in [(1e5, "100k"), (3e5, "300k"), (1e6, "1 MHz"), (3e6, "3 MHz"), (1e7, "10M"), (3e7, "30M")]:
        xx = int(fx(fv))
        col_g = GOLD if fv == 1e6 else (24, 34, 54)
        w_g = 2 if fv == 1e6 else 1
        d.line([(xx, gy0), (xx, gy1)], fill=col_g + (220 if fv == 1e6 else 255,), width=w_g)
        d.text((xx - 24, gy1 + 10), flbl, font=_font("mono", 17), fill=(GOLD if fv == 1e6 else SLATE) + (255,))

    # Spec target line at 15 mOhm (green dashed)
    y_tgt = int(zy(15.0))
    for xd in range(gx0, gx1 - 12, 18):
        d.line([(xd, y_tgt), (xd + 10, y_tgt)], fill=EMERALD + (190,), width=2)
    d.text((gx1 - 295, y_tgt - 24), "PDN TARGET <= 15 mOhm", font=_font("mono", 16), fill=EMERALD + (230,))

    # Ghost reference curve of Rev A (Crimson dashed) when past Stage 0
    if stage_idx > 0:
        rev_a_pts = []
        for i in range(120):
            ff = 10 ** lerp(log_fmin, log_fmax, i / 119.0)
            rev_a_pts.append((fx(ff), zy(_z_at_freq(ff, 2.0, 0.8))))
        for i in range(0, len(rev_a_pts) - 2, 3):
            d.line([rev_a_pts[i], rev_a_pts[i + 2]], fill=(180, 50, 62, 155), width=3)
        d.text((int(fx(1.3e5)), int(zy(_z_at_freq(1.3e5, 2.0, 0.8))) - 26), "REV A (2.0uF)", font=_font("mono", 16), fill=(215, 76, 88, 200))

    # Active live morphing |Z(f)| curve!
    live_pts = []
    for i in range(160):
        ff = 10 ** lerp(log_fmin, log_fmax, i / 159.0)
        live_pts.append((fx(ff), zy(_z_at_freq(ff, c_eff, esl))))
    d.line(live_pts, fill=(accent[0] // 2, accent[1] // 2, accent[2] // 2, 210), width=9)
    d.line(live_pts, fill=accent + (255,), width=4)

    # Highlight operating point at f_sw = 1.0 MHz
    x_1m = int(fx(1e6))
    y_1m = int(zy(z_m))
    d.ellipse([x_1m - 14, y_1m - 14, x_1m + 14, y_1m + 14], fill=accent + (255,), outline=WHITE + (255,), width=3)
    _pill(d, x_1m + 22, int(clamp(y_1m - 22, gy0 + 10, gy1 - 54)), f"1 MHz: {z_m:.2f} mOhm", accent, bg_rgb=(12, 18, 30), font_size=19, pad_x=12, pad_y=5)

    # Mark self-resonance notch f0 cleanly below/right of curve
    x_f0 = int(fx(f0_m * 1e6))
    y_f0 = int(zy(3.0))
    d.line([(x_f0, y_f0 + 4), (x_f0, y_f0 - 24)], fill=GOLD + (235,), width=2)
    d.text((x_f0 + 10, y_f0 - 22), f"f0={f0_m:.2f}M", font=_font("mono", 16), fill=GOLD + (255,))

    d.text((px0 + 24, py1 - 36), "SWITCHING / HARMONIC FREQUENCY (LOG SCALE) · GOLD LINE = 1.0 MHz BUCK", font=_font("mono", 16), fill=SLATE + (255,))

    # LIVE 5V OUTPUT RIPPLE MINI-OSCILLOSCOPE + PACKAGE DIELECTRIC CARD (y = 1058..1468)
    rx0, ry0, rx1, ry1 = 44, 1058, W - 44, 1468
    _card(d, [rx0, ry0, rx1, ry1], border_col=accent, bg=(10, 15, 26, 246), radius=18)
    d.text((rx0 + 24, ry0 + 18), f"LIVE 5V RAIL RIPPLE & DIELECTRIC STRESS · {st_curr['pkg']}", font=_font("mono", 19), fill=CYAN + (255,))

    # Left half: Live animated output ripple trace (dV = 2.0 A * |Z|)
    ox0, oy0, ox1, oy1 = rx0 + 24, ry0 + 58, rx0 + 520, ry1 - 76
    d.rectangle([ox0, oy0, ox1, oy1], fill=(6, 10, 18, 255), outline=(42, 58, 86, 220), width=1)
    omid = (oy0 + oy1) * 0.5
    d.line([(ox0, int(omid)), (ox1, int(omid))], fill=(46, 62, 88, 255), width=1)
    # Spec +/- 25mV band (50mVpp)
    band_px = int((25.0 / 160.0) * (oy1 - oy0) * 0.92)
    d.rectangle([ox0 + 1, int(omid - band_px), ox1 - 1, int(omid + band_px)], fill=(12, 36, 28, 255))
    r_pts = []
    for i in range(140):
        u = i / 139.0
        xx = ox0 + u * (ox1 - ox0)
        cyc = (u * 3.0 + lt * 2.2) % 1.0
        tri = (4.0 * cyc - 1.0) if cyc < 0.5 else (3.0 - 4.0 * cyc)
        amp_px = (rip_m / 160.0) * (oy1 - oy0) * 0.46
        ring = math.exp(-cyc * 14.0) * math.sin(cyc * 54.0) * (amp_px * 0.28)
        r_pts.append((xx, clamp(omid - tri * amp_px - ring, oy0 + 6, oy1 - 6)))
    d.line(r_pts, fill=accent + (255,), width=4)
    d.text((ox0 + 12, oy0 + 10), f"V_RIPPLE = {rip_m:.1f} mVpp", font=_font("mono", 22), fill=accent + (255,))
    d.text((ox0 + 12, oy1 - 28), "GREEN BAND = +/-25mV SPEC", font=_font("mono", 15), fill=EMERALD + (235,))

    # Right half: Live Dielectric Layer Thickness & E-Field Stress meter
    mx0, my0, mx1, my1 = rx0 + 544, ry0 + 58, rx1 - 24, ry1 - 76
    _card(d, [mx0, my0, mx1, my1], border_col=BORDER_DIM, bg=(14, 20, 34, 245), radius=14)
    d.text((mx0 + 18, my0 + 14), "PHYSICAL CERAMIC LAYER", font=_font("mono", 17), fill=SLATE + (255,))
    d.text((mx0 + 18, my0 + 40), f"t_diel = {st_curr['t_diel']}", font=_font("mono", 26), fill=GOLD + (255,))
    d.text((mx0 + 18, my0 + 76), f"E-FIELD = {st_curr['efield']}", font=_font("mono", 22), fill=accent + (255,))
    # Visual stack bars showing thin vs thick ceramic dielectric!
    n_plates = 8 if stage_idx < 2 else 3
    for k in range(n_plates):
        py_p = int(lerp(my0 + 126, my1 - 24, k / max(1, n_plates - 1)))
        d.rectangle([mx0 + 22, py_p - 3, mx1 - 22, py_p + 3], fill=(176, 188, 206, 255))
        if k < n_plates - 1:
            py_next = int(lerp(my0 + 126, my1 - 24, (k + 1) / max(1, n_plates - 1)))
            d.rectangle([mx0 + 26, py_p + 3, mx1 - 26, py_next - 3], fill=(138, 112, 86, 255))
    d.text((mx0 + 18, my1 - 22), "TIGHT 1um -> WIDE 3um CERAMIC", font=_font("mono", 14), fill=SLATE + (255,))

    # Bottom engineer takeaway strip inside card
    d.text((rx0 + 24, ry1 - 54), st_curr["note"], font=_font("bold", 22), fill=WHITE + (255,))

    # 2 ROWS OF EXACT calcXlXc TELEMETRY KPI TILES (y = 1488..1738)
    _draw_kpi_row(
        d,
        1488,
        [
            ("EFFECTIVE C @ 5V", f"{c_eff:.1f} uF", f"NOM {st_curr['c_nom']:.0f}uF ({st_curr['loss']})", accent),
            ("Xc @ 1.0 MHz", f"{xc_m:.2f} mOhm", "1 / (2*pi*f*C_eff)", CYAN),
            ("Xl @ 1.0 MHz", f"{xl_m:.2f} mOhm", f"ESL = {esl:.1f} nH", GOLD),
        ],
        card_h=114,
    )
    _draw_kpi_row(
        d,
        1618,
        [
            ("NET |Z| @ 1MHz", f"{z_m:.2f} mOhm", "REV A WAS 74.55 mOhm", accent),
            ("RIPPLE @ 2App", f"{rip_m:.1f} mVpp", "REV A WAS 149.1 mVpp", EMERALD if rip_m < 35 else accent),
            ("IMPEDANCE GAIN", f"{74.55 / max(1.0, z_m):.1f}x", "BETTER THAN REV A", EMERALD if stage_idx == 3 else GOLD),
        ],
        card_h=114,
    )

    # Bottom Toolkit status footer (y = 1756..1856)
    _card(d, [44, 1756, W - 44, 1854], border_col=EMERALD if stage_idx == 3 else CYAN, bg=(12, 20, 32, 246), radius=14)
    d.text((68, 1774), "VERIFIED LIVE ENGINE: calcXlXc(f=1 MHz, C_eff, ESL) · PCB ENGINEERING TOOLKIT 3D", font=_font("mono", 18), fill=CYAN + (255,))
    d.text((68, 1808), f"STAGE {stage_idx + 1}/4: {st_curr['part']} -> |Z| = {z_m:.2f} mOhm ({st_curr['status']})", font=_font("bold", 21), fill=accent + (255,))

    _progress_bar(d, global_frac, accent=accent)
    frame.paste(ov, (0, 0), ov)
    return frame


# ==============================================================================
# ACT 4B (287.5 .. 309.5s): PIXEL-LOCKED 500x SPLIT-CALIPER REVEAL (s2 <-> s4)
# ==============================================================================
def render_act4b_caliper(t, t0, t1, s2_thin, s4_thick, global_frac):
    lt = t - t0
    dur = max(0.01, t1 - t0)
    frac = clamp(lt / dur)

    # Sweep caliper smoothly across the MLCC cross-section: 0.50 -> 0.22 -> 0.78 -> 0.50
    if frac < 0.28:
        split_u = lerp(0.50, 0.22, ease_in_out(frac / 0.28))
    elif frac < 0.68:
        split_u = lerp(0.22, 0.78, ease_in_out((frac - 0.28) / 0.40))
    elif frac < 0.90:
        split_u = lerp(0.78, 0.50, ease_in_out((frac - 0.68) / 0.22))
    else:
        split_u = 0.50
    split_x = int(round(W * split_u))

    # Pixel-exact composite (border MAD = 0.00!)
    frame = s4_thick.copy()
    if split_x > 0:
        frame.paste(s2_thin.crop((0, 0, split_x, H)), (0, 0))
    frame = apply_scrim(frame, top_h=285, bot_h=565, top_a=210, bot_a=236)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    _draw_header(
        d,
        "ACT 04B · 500x SPLIT-CALIPER MICROSCOPY COMPARISON",
        GOLD,
        "THIN 0402 vs THICK 0805",
        "3x CERAMIC LAYER THICKNESS",
        "PIXEL-LOCKED METALLOGRAPHY · E-FIELD DROPS 5.0 -> 1.67 V/um",
    )

    # Golden caliper line & sliding handle across the cross-section
    d.line([(split_x, 668), (split_x, 1315)], fill=GOLD + (255,), width=5)
    d.ellipse([split_x - 24, 945 - 24, split_x + 24, 945 + 24], fill=(14, 20, 34, 250), outline=GOLD + (255,), width=4)
    d.text((split_x - 15, 932), "<>", font=_font("mono", 22), fill=GOLD + (255,))

    # Side labels flanking caliper
    _pill(d, 44, 686, "LEFT: REV A · 0402 X5R (1.0 um)", CRIMSON, bg_rgb=(26, 12, 18), font_size=19)
    _pill(d, W - 472, 686, "RIGHT: REV B · 0805 X7R (3.0 um)", EMERALD, bg_rgb=(10, 26, 20), font_size=19)

    # Bottom side-by-side comparison scorecard (y = 1368..1860)
    mid_x = W // 2
    _card(d, [44, 1372, mid_x - 12, 1732], border_col=CRIMSON, bg=(20, 12, 18, 246), radius=18, width=3)
    d.text((66, 1392), "REV A · 0402 10uF 6.3V X5R", font=_font("bold", 24), fill=CRIMSON + (255,))
    rev_a_lines = [
        "Dielectric: ~1.0 um razor-thin",
        "E-Field @ 5V: 5.0 MV/m (CHOKED)",
        "Real C_eff: 2.0 uF (-80% LOSS)",
        "Net |Z| @ 1MHz: 74.55 mOhm",
        "5V Buck Ripple: 149.1 mVpp FAIL",
    ]
    yy = 1438
    for ln in rev_a_lines:
        d.text((66, yy), ln, font=_font("mono", 19), fill=WHITE + (255,))
        yy += 52

    _card(d, [mid_x + 12, 1372, W - 44, 1732], border_col=EMERALD, bg=(10, 24, 20, 246), radius=18, width=3)
    d.text((mid_x + 34, 1392), "REV B · 0805 22uF 16V X7R", font=_font("bold", 24), fill=EMERALD + (255,))
    rev_b_lines = [
        "Dielectric: ~3.0 um (3x THICKER)",
        "E-Field @ 5V: 1.67 MV/m (LINEAR)",
        "Real C_eff: 16.5 uF (8.25x MORE!)",
        "Net |Z| @ 1MHz: 6.50 mOhm (-11.5x)",
        "5V Buck Ripple: 13.0 mVpp PASS!",
    ]
    yy = 1438
    for ln in rev_b_lines:
        d.text((mid_x + 34, yy), ln, font=_font("mono", 19), fill=WHITE + (255,))
        yy += 52

    _draw_kpi_row(
        d,
        1748,
        [
            ("CAPACITANCE GAIN", "8.25x", "2.0 uF -> 16.5 uF @ 5V", EMERALD),
            ("IMPEDANCE DROP", "11.5x", "74.55 -> 6.50 mOhm", CYAN),
            ("RIPPLE CUT", "-91%", "149.1 -> 13.0 mVpp", GOLD),
        ],
        card_h=112,
    )

    _progress_bar(d, global_frac, accent=GOLD)
    frame.paste(ov, (0, 0), ov)
    return frame


# ==============================================================================
# ACT 5 (309.5 .. 384.0s): 7 MLCC SURVIVAL RULES + SIGNATURE SONAR OUTRO
# ==============================================================================
RULES_7 = [
    ("01", "DESIGN FROM DC BIAS CURVES", "Never use nominal catalog uF — read C(V_DC) at rail V", CRIMSON),
    ("02", "UPSIZE PACKAGE VOLUME FIRST", "0402 -> 0805 rescues 3-4x more C than raising V-rating", AMBER),
    ("03", "PREFER X7R OVER X5R ON RAILS", "Eliminate severe -15% capacitance drop at 85 degC", GOLD),
    ("04", "DERATE BY >= 50% MARGIN", "Stack DC bias + temp + tolerance + aging together", CORAL),
    ("05", "USE C0G / NP0 FOR PLL & AUDIO", "Class-I ceramic = 0% DC bias loss + 0 piezo whine", CYAN),
    ("06", "SOFT-TERM + PARALLEL TO V-SCORE", "Stop 45-deg flex cracks near board edges & connectors", VIOLET),
    ("07", "VERIFY IN TOOLKIT 3D CASE 12", "Check Xc, ESL crossover & f0 before releasing BOM", EMERALD),
]


def render_act5_rules(t, t0, t1, s5_hero, global_frac):
    lt = t - t0
    dur = max(0.01, t1 - t0)
    # Final 5.5s -> Signature SMTInsider Sonar Outro!
    outro_dur = 5.5
    if lt >= dur - outro_dur:
        t_outro = lt - (dur - outro_dur)
        return render_outro_sonar(
            t_outro,
            dur=outro_dur,
            lab_subtitle="CASE 12 · MLCC DC BIAS · 74.55 -> 6.50 mOhm (-11.5x)",
        )

    frac = clamp(lt / max(0.01, dur - outro_dur))
    frame = ken_burns(s5_hero, 1.00, 1.06, frac, dx=-6.0, dy=-8.0)
    frame = apply_scrim(frame, top_h=300, bot_h=1260, top_a=215, bot_a=232)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    _draw_header(
        d,
        "ACT 05 · ENGINEER'S BOM CHECKLIST",
        EMERALD,
        "7 MLCC SURVIVAL RULES",
        "BEFORE YOU RELEASE BOM",
        "ZERO SURPRISE RIPPLE · ZERO FLEX SHORTS · REV B CLEAN",
    )

    # Reveal rules progressively synced to vo_05_rule.wav (70s -> ~9.0s per rule starting at lt=2.5s)
    start_y = 668
    row_h = 134
    for idx, (num, title, desc, col) in enumerate(RULES_7):
        r_start = 2.0 + idx * 8.6
        vis = ease_out((lt - r_start) / 1.0)
        if vis <= 0.01:
            continue
        is_current = (r_start <= lt < r_start + 8.6)
        slide_x = int((1.0 - vis) * 48)
        y0 = start_y + idx * (row_h + 12)
        bg = (col[0] // 6 + 14, col[1] // 6 + 16, col[2] // 6 + 20, 246) if is_current else (10, 15, 26, 242)
        _card(d, [44 + slide_x, y0, W - 44 + slide_x, y0 + row_h], border_col=col if is_current else BORDER_DIM, bg=bg, radius=16, width=3 if is_current else 1)
        # Number badge
        d.rounded_rectangle([62 + slide_x, y0 + 22, 134 + slide_x, y0 + 110], radius=12, fill=col + (255,))
        d.text((74 + slide_x, y0 + 44), num, font=_font("mono", 34), fill=(10, 14, 22, 255))
        # Rule text
        d.text((156 + slide_x, y0 + 22), title, font=_font("bold", 26), fill=(col if is_current else WHITE) + (255,))
        d.text((156 + slide_x, y0 + 62), desc, font=_font("reg", 22), fill=SLATE + (255,))
        # Active green checkmark once passed
        if lt > r_start + 1.2:
            d.text((W - 104 + slide_x, y0 + 46), "OK", font=_font("mono", 22), fill=EMERALD + (255,))

    # Bottom Call-to-Action Banner (y = 1710..1856)
    _card(d, [44, 1716, W - 44, 1856], border_col=EMERALD, bg=(10, 26, 22, 248), radius=18, width=3)
    d.text((72, 1736), "LIVE INTERACTIVE CASE LAB · PCB ENGINEERING TOOLKIT 3D", font=_font("mono", 20), fill=EMERALD + (255,))
    d.text((72, 1772), "OPEN CASE 12 (XL-XC): TEST YOUR EXACT RAIL & MLCC STACK!", font=_font("bold", 26), fill=WHITE + (255,))
    d.text((72, 1812), "REV A 74.55 mOhm -> REV B 6.50 mOhm (-11.5x) · 13 mVpp PASS", font=_font("mono", 19), fill=GOLD + (255,))

    _progress_bar(d, global_frac, accent=EMERALD)
    frame.paste(ov, (0, 0), ov)
    return frame
