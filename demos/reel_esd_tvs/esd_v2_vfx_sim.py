#!/usr/bin/env python3
"""
Standalone Real-Lab Cinema-Interactive v6.0 VFX & Telemetry Module
Reel #10 v2 — CASE-10: IEC 61000-4-2 ESD TVS 10 mm T-Stub Inductance Overshoot
100% Verified against src/engine/calculators/impedance.js (conductor-impedance)
+ IEC 61000-4-2 Level 4 (+8 kV Contact Discharge: 30 A / 0.8 ns = 37.5 A/ns).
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

# Palette
PANEL_BG   = (10, 15, 26, 244)
BORDER_DIM = (50, 68, 98, 220)
WHITE      = (244, 248, 255)
SLATE      = (158, 174, 200)
DIM        = (106, 124, 152)
CRIMSON    = (255, 72, 88)
CORAL      = (255, 118, 86)
AMBER      = (255, 184, 52)
GOLD       = (255, 214, 92)
CYAN       = (56, 214, 255)
ELECTRIC   = (132, 168, 255)
EMERALD    = (38, 226, 150)
VIOLET     = (176, 124, 255)

# Verified conductor-impedance + IEC 61000-4-2 Level 4 (30 A / 0.8 ns = 37.5 A/ns, V_TVS = 12.0 V)
ECO_STAGES = [
    {
        "tag": "REV A · FAIL",
        "part": "W=6m · H=18m · 10mm T-STUB + 1 VIA",
        "w_mil": 6.0,
        "h_mil": 18.0,
        "z0_ohm": 102.58,
        "z_err": "+105.2%",
        "l_per_mm": 0.582,
        "l_per_in": 14.79,
        "stub_mm": 10.0,
        "l_stub": 5.82,
        "l_via": 1.20,
        "l_pkg": 0.45,
        "l_tot": 7.47,
        "v_ldidt": 280.3,
        "v_peak": 292.3,
        "color": CRIMSON,
        "status": "DEAD PHY · 11.7x OVER 25V MAX",
        "note": "10 mm stub (5.82 nH) + 1 via (1.2 nH) -> +280.3 V L*dI/dt blast!",
    },
    {
        "tag": "ECO #1 · TRAP",
        "part": "W=9m · H=18m · 10mm T-STUB + 1 VIA",
        "w_mil": 9.0,
        "h_mil": 18.0,
        "z0_ohm": 89.94,
        "z_err": "+79.9%",
        "l_per_mm": 0.518,
        "l_per_in": 13.16,
        "stub_mm": 10.0,
        "l_stub": 5.18,
        "l_via": 1.20,
        "l_pkg": 0.45,
        "l_tot": 6.83,
        "v_ldidt": 256.2,
        "v_peak": 268.2,
        "color": AMBER,
        "status": "STILL FAIL · WIDENING ALONE FAILS",
        "note": "Wider 9m trace on tall 18m dielectric STILL fires 268 V into PHY!",
    },
    {
        "tag": "ECO #2 · 4x DROP",
        "part": "W=9m · H=5m · 3mm STUB + 2 VIAS",
        "w_mil": 9.0,
        "h_mil": 5.0,
        "z0_ohm": 48.50,
        "z_err": "-3.0% OK",
        "l_per_mm": 0.290,
        "l_per_in": 7.37,
        "stub_mm": 3.0,
        "l_stub": 0.87,
        "l_via": 0.25,
        "l_pkg": 0.45,
        "l_tot": 1.57,
        "v_ldidt": 58.9,
        "v_peak": 70.9,
        "color": CYAN,
        "status": "WARN · 3mm STUB STILL > 25V!",
        "note": "H=5m cuts L/mm 50% & hits 48.5 Ohm, yet 3mm stub STILL hits 71 V!",
    },
    {
        "tag": "REV B · PASS",
        "part": "W=9m · H=5m · 0mm FLOW-THRU DFN + 4 VIAS",
        "w_mil": 9.0,
        "h_mil": 5.0,
        "z0_ohm": 48.50,
        "z_err": "-3.0% OK",
        "l_per_mm": 0.290,
        "l_per_in": 7.37,
        "stub_mm": 0.0,
        "l_stub": 0.00,
        "l_via": 0.12,
        "l_pkg": 0.15,
        "l_tot": 0.27,
        "v_ldidt": 10.1,
        "v_peak": 22.1,
        "color": EMERALD,
        "status": "PASS · 13.2x LOWER PEAK (< 25V!)",
        "note": "Zero-stub DFN + H=5m + twin vias -> 0.27 nH (27.7x drop) & 22.1 V!",
    },
]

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
    try:
        f = ImageFont.truetype(paths.get(kind, "/tmp/ttf/Inter-Bold.ttf"), size)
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


def _get_scrim(top_h=300, bot_h=560, top_a=218, bot_a=236):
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


def apply_scrim(base_rgb: Image.Image, top_h=300, bot_h=560, top_a=218, bot_a=236):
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


def _pill(draw, x, y, text, fg, bg_rgb=(14, 20, 34), border_rgb=None, font_size=21, pad_x=16, pad_y=7):
    f = _font("mono", font_size)
    bbox = draw.textbbox((0, 0), text, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    bw, bh = tw + pad_x * 2, th + pad_y * 2
    bcol = border_rgb if border_rgb is not None else fg
    draw.rounded_rectangle(
        [x, y, x + bw, y + bh],
        radius=bh // 2,
        fill=(bg_rgb[0], bg_rgb[1], bg_rgb[2], 246),
        outline=(bcol[0], bcol[1], bcol[2], 235),
        width=2,
    )
    draw.text((x + pad_x, y + pad_y - bbox[1]), text, font=f, fill=fg + (255,))
    return bw, bh


def _card(draw, box, border_col=BORDER_DIM, bg=PANEL_BG, radius=18, width=2):
    bc = border_col if len(border_col) == 4 else (border_col[0], border_col[1], border_col[2], 228)
    draw.rounded_rectangle(box, radius=radius, fill=bg, outline=bc, width=width)


def _draw_header(draw, badge_txt, badge_col, title_line1, title_line2=None, sub=None):
    _pill(draw, 44, 52, badge_txt, badge_col, bg_rgb=(14, 20, 34), font_size=20)
    y = 110
    f_t = _font("bold", 45)
    draw.text((44, y), title_line1, font=f_t, fill=WHITE + (255,))
    y += 53
    if title_line2:
        draw.text((44, y), title_line2, font=f_t, fill=badge_col + (255,))
        y += 53
    if sub:
        draw.text((44, y + 2), sub, font=_font("mono", 21), fill=SLATE + (255,))


def _draw_kpi_row(draw, y0, items, card_h=112):
    n = len(items)
    gap = 14
    x_start = 44
    cw = (W - 88 - gap * (n - 1)) // n
    for i, (lbl, val, sub, col) in enumerate(items):
        x0 = x_start + i * (cw + gap)
        x1 = x0 + cw
        _card(draw, [x0, y0, x1, y0 + card_h], border_col=col, bg=(13, 19, 32, 246), radius=14, width=2)
        draw.rectangle([x0 + 14, y0 + 2, x1 - 14, y0 + 6], fill=col + (255,))
        draw.text((x0 + 16, y0 + 15), lbl, font=_font("mono", 18), fill=SLATE + (255,))
        draw.text((x0 + 16, y0 + 41), val, font=_font("mono", 29), fill=col + (255,))
        draw.text((x0 + 16, y0 + 81), sub, font=_font("reg", 18), fill=WHITE + (255,))


def _progress_bar(draw, frac, accent=CYAN):
    y = H - 14
    draw.rectangle([0, y, W, H], fill=(10, 16, 28, 244))
    pw = int(round(W * clamp(frac)))
    if pw > 0:
        draw.rectangle([0, y, pw, H], fill=accent + (255,))


def _esd_waveform_v(t_ns, v_ldidt, v_clamp=12.0):
    """Authentic IEC 61000-4-2 +8kV clamping voltage waveform at PHY pin (ns)."""
    if t_ns < 0.0:
        return 0.0
    # Fast inductive overshoot peak peaking at ~0.8 ns, decaying in ~3.5 ns
    overshoot = v_ldidt * (t_ns / 0.8) * math.exp(1.0 - t_ns / 0.8) if t_ns < 8.0 else 0.0
    # Secondary IEC 61000-4-2 30ns hump clamped smoothly at v_clamp
    clamp_tail = v_clamp * (1.0 - math.exp(-t_ns / 0.5)) * math.exp(-max(0.0, t_ns - 2.0) / 48.0)
    ring = 0.08 * v_ldidt * math.exp(-t_ns / 4.2) * math.sin(t_ns * 4.2) if t_ns > 0.7 else 0.0
    return max(0.0, overshoot + clamp_tail + ring)


# ==============================================================================
# ACT 1 (0.0 .. 62.0s): 8 kV CONTACT STRIKE + 292.3 V L*dI/dt OVERSHOOT SCOPE
# ==============================================================================
def render_act1_hook(t, t0, t1, s1_macro, s1_arc, global_frac):
    lt = t - t0
    dur = max(0.01, t1 - t0)
    frac = clamp(lt / dur)

    # Strike hits at lt=10s with electric flicker, stays hot across traces & T-stub!
    arc_base = ease_in_out((lt - 9.5) / 2.5)
    flicker = 0.86 + 0.14 * math.sin(lt * 23.0) * math.cos(lt * 9.0) if arc_base > 0.2 else 1.0
    arc_a = clamp(arc_base * flicker)
    base = blend_plates(s1_macro, s1_arc, arc_a)
    frame = ken_burns(base, 1.00, 1.05, frac, dx=6.0, dy=-6.0)
    frame = apply_scrim(frame, top_h=300, bot_h=595, top_a=224, bot_a=240)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    _draw_header(
        d,
        "SMTINSIDER · CASE 10 · IEC 61000-4-2 EMC LAB",
        CRIMSON if arc_base > 0.3 else CYAN,
        "5V TVS ON SCHEMATIC.",
        "292 VOLTS AT THE PHY!",
        "8 kV CONTACT ESD (30 A / 0.8 ns = 37.5 A/ns) · 10 mm T-STUB",
    )

    # Callout pinned directly to the 10 mm T-stub + SOT-23 TVS near (595, 1215)
    sx, sy = 602, 1205
    pulse = 0.5 + 0.5 * math.sin(lt * 7.0)
    ccol = CRIMSON if arc_base > 0.3 else AMBER
    d.ellipse([sx - 56, sy - 56, sx + 56, sy + 56], outline=ccol + (int(180 + 70 * pulse),), width=3)
    d.line([(295, 1185), (sx - 56, sy)], fill=ccol + (235,), width=3)
    _card(d, [44, 1118, 398, 1236], border_col=ccol, bg=(12, 18, 30, 246), radius=14)
    d.text((62, 1132), "10 mm T-STUB TO SOT-23", font=_font("mono", 20), fill=GOLD + (255,))
    d.text((62, 1164), "L_TOT = 7.47 nH (SERIES!)", font=_font("mono", 19), fill=ccol + (255,))
    d.text((62, 1196), "L*dI/dt = +280.3 V SPIKE", font=_font("mono", 19), fill=WHITE + (255,))

    # Secondary arc tip badge at upper right
    if arc_base > 0.25:
        _pill(d, 480, 620, "8 kV STRIKE: 30 A in 0.8 ns!", ELECTRIC, bg_rgb=(16, 20, 42), font_size=19)

    # Bottom Live 40 GHz ESD Transient Scope (y = 1338..1732)
    px0, py0, px1, py1 = 44, 1338, W - 44, 1732
    _card(d, [px0, py0, px1, py1], border_col=CRIMSON, bg=(9, 14, 24, 248), radius=18)
    d.text((px0 + 22, py0 + 16), "40 GHz SCOPE · PHY PIN VOLTAGE DURING 8 kV CONTACT STRIKE", font=_font("mono", 19), fill=CYAN + (255,))
    _pill(d, px1 - 248, py0 + 10, "11.7x OVER MAX", CRIMSON, bg_rgb=(36, 12, 20), font_size=18, pad_x=12, pad_y=5)

    gx0, gy0, gx1, gy1 = px0 + 78, py0 + 60, px1 - 28, py1 - 60
    d.rectangle([gx0, gy0, gx1, gy1], fill=(6, 10, 18, 255), outline=(42, 58, 88, 225), width=1)
    # Y: 0..320 V, X: 0..16 ns
    for vv in (0, 100, 200, 300):
        yy = int(lerp(gy1, gy0, vv / 320.0))
        d.line([(gx0, yy), (gx1, yy)], fill=(24, 34, 52, 255), width=1)
        d.text((px0 + 14, yy - 9), f"{vv:3d}V", font=_font("mono", 16), fill=SLATE + (255,))
    for tns in (0, 2, 4, 8, 12, 16):
        xx = int(lerp(gx0, gx1, tns / 16.0))
        d.line([(xx, gy0), (xx, gy1)], fill=(24, 34, 52, 255), width=1)
        d.text((xx - 14, gy1 + 6), f"{tns}ns", font=_font("mono", 15), fill=SLATE + (255,))

    # 25V Silicon Gate-Oxide Breakdown Line (Gold Dashed)
    y_max = int(lerp(gy1, gy0, 25.0 / 320.0))
    for xd in range(gx0, gx1 - 10, 16):
        d.line([(xd, y_max), (xd + 9, y_max)], fill=GOLD + (210,), width=2)
    d.text((gx1 - 318, y_max - 24), "PHY SILICON MAX = 25 V", font=_font("mono", 16), fill=GOLD + (245,))

    # Animate progressive capture sweep across 0..16 ns
    sweep_u = clamp((lt - 10.0) / 3.0) if lt >= 10.0 else 0.08
    # Ideal datasheet clamp trace (12 V emerald dashed)
    ideal_pts = []
    real_pts = []
    n_pts = 180
    for i in range(n_pts):
        u = i / (n_pts - 1)
        if u > sweep_u:
            break
        tns = u * 16.0
        xx = lerp(gx0, gx1, u)
        vi = _esd_waveform_v(tns, 4.0, 12.0)
        vr = _esd_waveform_v(tns, 280.3, 12.0)
        ideal_pts.append((xx, lerp(gy1, gy0, clamp(vi / 320.0))))
        real_pts.append((xx, lerp(gy1, gy0, clamp(vr / 320.0))))

    if len(ideal_pts) > 2:
        d.line(ideal_pts, fill=EMERALD + (215,), width=3)
    if len(real_pts) > 2:
        d.line(real_pts, fill=(195, 30, 48, 215), width=8)
        d.line(real_pts, fill=CRIMSON + (255,), width=3)

    if sweep_u > 0.12:
        # Peak callout marker at t = 0.8 ns -> 292.3 V!
        px_pk = int(lerp(gx0, gx1, 0.8 / 16.0))
        py_pk = int(lerp(gy1, gy0, 292.3 / 320.0))
        d.ellipse([px_pk - 10, py_pk - 10, px_pk + 10, py_pk + 10], fill=CRIMSON + (255,), outline=WHITE + (255,), width=2)
        _pill(d, px_pk + 18, py_pk - 12, "PEAK: 292.3 V @ 0.8 ns!", CRIMSON, bg_rgb=(28, 10, 16), font_size=18, pad_x=10, pad_y=4)

    ly = py1 - 36
    d.line([(gx0 + 4, ly + 10), (gx0 + 40, ly + 10)], fill=EMERALD + (255,), width=4)
    d.text((gx0 + 50, ly - 1), "TVS DATASHEET: 12 V CLAMP", font=_font("mono", 18), fill=EMERALD + (255,))
    d.line([(gx0 + 400, ly + 10), (gx0 + 436, ly + 10)], fill=CRIMSON + (255,), width=4)
    d.text((gx0 + 446, ly - 1), "REAL PHY PIN: 292.3 V!", font=_font("mono", 18), fill=CRIMSON + (255,))

    _draw_kpi_row(
        d,
        1748,
        [
            ("TOTAL L_CLAMP", "7.47 nH", "STUB 5.82 + VIA 1.2 + PKG", AMBER),
            ("L * dI/dt SPIKE", "+280.3 V", "7.47 nH x 37.5 A/ns!", CRIMSON),
            ("PHY PIN PEAK", "292.3 V", "ABS MAX: 25 V (DEAD!)", CORAL),
        ],
        card_h=112,
    )

    _progress_bar(d, global_frac, accent=CRIMSON)
    frame.paste(ov, (0, 0), ov)
    return frame


# ==============================================================================
# ACT 2 (62.0 .. 143.0s): 100x ENIG T-STUB PHYSICS + LIVE L*dI/dt SWEEP
# ==============================================================================
def render_act2_physics(t, t0, t1, s2_tstub, global_frac):
    lt = t - t0
    dur = max(0.01, t1 - t0)
    frac = clamp(lt / dur)

    frame = ken_burns(s2_tstub, 1.00, 1.035, frac, dx=0.0, dy=0.0)
    frame = apply_scrim(frame, top_h=285, bot_h=655, top_a=210, bot_a=238)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    _draw_header(
        d,
        "ACT 02 · 100x OPTICAL MACRO · L*dI/dt PHYSICS",
        AMBER,
        "V = L * (dI / dt)",
        "37.5 AMPS PER NANOSECOND!",
        "6m TRACE @ H=18m -> 0.582 nH/mm (14.79 nH/in) IN SERIES!",
    )

    # Animated current surge pulse flowing along horizontal trace -> choking down 10mm vertical T-stub!
    # Trace center y ~ 714, vertical stub x ~ 540 from y = 714 down to y = 1380!
    for k in range(5):
        u_h = (lt * 0.85 + k * 0.2) % 1.0
        px = int(lerp(40, 1040, u_h))
        col_p = ELECTRIC if px < 540 else CRIMSON
        d.ellipse([px - 10, 714 - 10, px + 10, 714 + 10], fill=col_p + (240,), outline=WHITE + (255,), width=2)
    # Inductive magnetic flux rings choking the vertical T-stub (x=540, y=790..1190)
    for k in range(4):
        ry = 820 + k * 105
        pr = int(28 + 18 * ((lt * 1.4 + k * 0.25) % 1.0))
        al = int(230 * (1.0 - ((lt * 1.4 + k * 0.25) % 1.0)))
        d.ellipse([540 - pr, ry - pr // 2, 540 + pr, ry + pr // 2], outline=CRIMSON + (al,), width=3)

    # Direct copper microscopy dimension callouts!
    d.line([(610, 745), (610, 1225)], fill=GOLD + (245,), width=3)
    d.line([(594, 745), (626, 745)], fill=GOLD + (245,), width=3)
    d.line([(594, 1225), (626, 1225)], fill=GOLD + (245,), width=3)
    _pill(d, 636, 932, "10 mm T-STUB = 5.82 nH!", CRIMSON, bg_rgb=(28, 12, 18), font_size=20)
    _pill(d, 48, 592, "USB-C IN (30 A / 0.8 ns)", ELECTRIC, bg_rgb=(14, 20, 42), font_size=19)
    _pill(d, 686, 592, "TO PHY -> 292.3 V!", CRIMSON, bg_rgb=(30, 12, 18), font_size=19)
    _pill(d, 48, 1086, "SOT-23 PKG: +0.45 nH", AMBER, bg_rgb=(22, 18, 10), font_size=18)
    _pill(d, 650, 1148, "1 GND VIA: +1.20 nH", CORAL, bg_rgb=(26, 14, 14), font_size=18)

    # BOTTOM LIVE STUB LENGTH vs OVERSHOOT RAMP CHART (y = 1236..1732)
    px0, py0, px1, py1 = 44, 1236, W - 44, 1732
    _card(d, [px0, py0, px1, py1], border_col=AMBER, bg=(10, 15, 26, 248), radius=18)
    d.text((px0 + 22, py0 + 16), "LIVE L*dI/dt VOLTAGE RAMP vs T-STUB LENGTH (0..10 mm)", font=_font("mono", 20), fill=WHITE + (255,))

    gx0, gy0, gx1, gy1 = px0 + 82, py0 + 62, px1 - 36, py1 - 66
    d.rectangle([gx0, gy0, gx1, gy1], fill=(7, 11, 20, 255), outline=(48, 66, 98, 225), width=1)
    for vv in (0, 50, 100, 150, 200, 250, 300):
        yy = int(lerp(gy1, gy0, vv / 320.0))
        d.line([(gx0, yy), (gx1, yy)], fill=(24, 34, 54, 255), width=1)
        d.text((px0 + 14, yy - 9), f"{vv:3d}V", font=_font("mono", 16), fill=SLATE + (255,))
    for mm in (0, 2, 4, 6, 8, 10):
        xx = int(lerp(gx0, gx1, mm / 10.0))
        d.line([(xx, gy0), (xx, gy1)], fill=(24, 34, 54, 255), width=1)
        d.text((xx - 16, gy1 + 8), f"{mm}mm", font=_font("mono", 16), fill=SLATE + (255,))

    # Safe 25V Silicon Limit green zone
    y_safe = int(lerp(gy1, gy0, 25.0 / 320.0))
    d.rectangle([gx0 + 1, y_safe, gx1 - 1, gy1 - 1], fill=(12, 36, 26, 255))
    d.line([(gx0, y_safe), (gx1, y_safe)], fill=EMERALD + (235,), width=2)
    d.text((gx1 - 352, y_safe - 24), "SAFE ZONE: V_PEAK <= 25 V", font=_font("mono", 16), fill=EMERALD + (245,))

    # Two slope lines: H=5 mil (0.290 nH/mm cyan) vs H=18 mil (0.582 nH/mm crimson!)
    p_h5 = [(lerp(gx0, gx1, 0), lerp(gy1, gy0, 22.1 / 320.0)),
            (lerp(gx0, gx1, 1.0), lerp(gy1, gy0, (12.0 + (0.290 * 10 + 0.27) * 37.5) / 320.0))]
    d.line(p_h5, fill=CYAN + (200,), width=3)
    d.text((gx1 - 335, int(lerp(gy1, gy0, 145.0 / 320.0)) - 20), "H=5m (0.290 nH/mm)", font=_font("mono", 16), fill=CYAN + (240,))

    p_h18 = [(lerp(gx0, gx1, 0), lerp(gy1, gy0, (12.0 + 1.65 * 37.5) / 320.0)),
             (lerp(gx0, gx1, 1.0), lerp(gy1, gy0, 292.3 / 320.0))]
    d.line(p_h18, fill=CRIMSON + (255,), width=5)

    # Animated live marker sliding smoothly from 0mm -> 10mm across Act 2!
    s_u = ease_in_out((lt - 10.0) / 34.0)
    stub_now = 10.0 * s_u
    l_now = 0.582 * stub_now + 1.65
    v_now = 12.0 + l_now * 37.5
    mcol = lerp_rgb(AMBER, CRIMSON, s_u)
    mx = int(lerp(gx0, gx1, s_u))
    my = int(lerp(gy1, gy0, clamp(v_now / 320.0)))
    d.line([(mx, gy0), (mx, gy1)], fill=GOLD + (170,), width=2)
    d.ellipse([mx - 13, my - 13, mx + 13, my + 13], fill=mcol + (255,), outline=WHITE + (255,), width=3)
    lx_p = int(clamp(mx - 190, gx0 + 10, gx1 - 340))
    ly_p = int(clamp(my - 54, gy0 + 8, gy1 - 52))
    _pill(d, lx_p, ly_p, f"{stub_now:.1f}mm -> {l_now:.2f}nH -> {v_now:.0f}V!", mcol, bg_rgb=(16, 20, 34), font_size=18, pad_x=10, pad_y=4)

    d.text((px0 + 24, py1 - 36), "T-STUB BRANCH LENGTH TO TVS DIODE (mm) · dI/dt = 37.5 A/ns", font=_font("mono", 17), fill=SLATE + (255,))

    _draw_kpi_row(
        d,
        1748,
        [
            ("TRACE L / mm", "0.582 nH/mm", "14.79 nH/in (W=6, H=18)", AMBER),
            ("TOTAL L_SERIES", f"{l_now:.2f} nH", "STUB + VIA + SOT-23", CORAL),
            ("PHY PEAK VOLTS", f"{v_now:.1f} V", "12V CLAMP + L*dI/dt", mcol),
        ],
        card_h=112,
    )

    _progress_bar(d, global_frac, accent=AMBER)
    frame.paste(ov, (0, 0), ov)
    return frame


# ==============================================================================
# ACT 3 (143.0 .. 220.0s): 5000x SEM GATE-OXIDE CRATER + 3 ESD LAYOUT TRAPS
# ==============================================================================
def render_act3_traps(t, t0, t1, s3_sem, global_frac):
    lt = t - t0
    dur = max(0.01, t1 - t0)
    frac = clamp(lt / dur)

    frame = ken_burns(s3_sem, 1.00, 1.06, frac, dx=0.0, dy=-6.0)
    frame = apply_scrim(frame, top_h=285, bot_h=660, top_a=214, bot_a=240)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Sync 3 traps to vo_03_traps.wav (74.39s):
    # 0..26s -> TRAP 1 (TVS Behind IC vs At Connector)
    # 26..51s -> TRAP 2 (Single Skinny Shared GND Via = +45 V!)
    # 51..77s -> TRAP 3 (High-C 15 pF TVS Kills 5 Gbps Eye!)
    if lt < 26.0:
        trap_idx = 0
        sub_f = ease_out(lt / 3.0)
    elif lt < 51.0:
        trap_idx = 1
        sub_f = ease_out((lt - 26.0) / 3.0)
    else:
        trap_idx = 2
        sub_f = ease_out((lt - 51.0) / 3.0)

    _draw_header(
        d,
        "ACT 03 · 5000x SEM DECAPPED SILICON AUTOPSY",
        CRIMSON,
        "3 ESD LAYOUT TRAPS",
        "THAT BLOW UP YOUR PHY",
        "PLACEMENT ORDER · LONELY GND VIA · 15 pF EYE COLLAPSE",
    )

    tabs = [("TRAP 1: TVS ORDER", AMBER), ("TRAP 2: 1 GND VIA", CORAL), ("TRAP 3: 15pF CAP", VIOLET)]
    tx = 44
    for i, (tlbl, tcol) in enumerate(tabs):
        active = (i == trap_idx)
        bw = 320
        bg = (tcol[0] // 5 + 14, tcol[1] // 5 + 14, tcol[2] // 5 + 16, 248) if active else (12, 18, 30, 236)
        bc = tcol if active else (46, 62, 88)
        _card(d, [tx, 286, tx + bw, 336], border_col=bc, bg=bg, radius=12, width=3 if active else 1)
        d.text((tx + 18, 301), tlbl, font=_font("mono", 18), fill=(WHITE if active else DIM) + (255,))
        tx += bw + 16

    # Forensic target ring directly on the 5000x molten crater (center ~515, 960)
    pulse = 0.5 + 0.5 * math.sin(lt * 6.5)
    d.ellipse([400, 845, 630, 1075], outline=CRIMSON + (int(150 + 95 * pulse),), width=3)
    _pill(d, 56, 690, "5000x SEM: MOLTEN Si/Al GATE-OXIDE CRATER (292 V STRIKE)", CRIMSON, bg_rgb=(28, 10, 16), font_size=18)

    # Bottom Forensic Card (y = 1264..1864)
    bx0, by0, bx1, by1 = 44, 1264, W - 44, 1864
    acol = tabs[trap_idx][1]
    _card(d, [bx0, by0, bx1, by1], border_col=acol, bg=(10, 15, 26, 248), radius=20, width=3)

    if trap_idx == 0:
        d.text((bx0 + 26, by0 + 22), "TRAP 1 · PUTTING THE TVS NEAR THE IC (WRONG ORDER!)", font=_font("bold", 27), fill=AMBER + (255,))
        d.text((bx0 + 26, by0 + 58), "30 A SURGE CROSSES THE BOARD -> RADIATES INTO CLOCK & RESET!", font=_font("mono", 18), fill=SLATE + (255,))

        # Visual signal flow comparison: BAD vs GOOD order
        _card(d, [bx0 + 24, by0 + 106, bx1 - 24, by0 + 266], border_col=CRIMSON, bg=(26, 12, 18, 246), radius=14)
        d.text((bx0 + 42, by0 + 120), "BAD LAYOUT ORDER (BOARD-WIDE EMI + CRASH):", font=_font("mono", 19), fill=CRIMSON + (255,))
        d.text((bx0 + 42, by0 + 158), "[USB-C] ===== 50 mm RADIATING TRACE =====> [PHY] -- [TVS]", font=_font("mono", 20), fill=WHITE + (255,))
        d.text((bx0 + 42, by0 + 206), "37.5 A/ns H-field couples straight into nearby MCU reset & clocks!", font=_font("reg", 21), fill=CORAL + (255,))

        _card(d, [bx0 + 24, by0 + 290, bx1 - 24, by0 + 462], border_col=EMERALD, bg=(10, 26, 20, 246), radius=14)
        d.text((bx0 + 42, by0 + 306), "GOLD-STANDARD EMC ORDER (CONTAINED AT PORT EDGE!):", font=_font("mono", 19), fill=EMERALD + (255,))
        d.text((bx0 + 42, by0 + 344), "[USB-C] -> [FLOW-THRU TVS] -> [22-33R] -> [PHY IC]", font=_font("mono", 21), fill=WHITE + (255,))
        d.text((bx0 + 42, by0 + 394), "Shunts 30 A to chassis/GND within 2 mm of port! Series R damps tail!", font=_font("reg", 21), fill=EMERALD + (255,))

        d.text((bx0 + 28, by1 - 84), "RULE: CONNECTOR FIRST -> TVS SECOND -> SERIES R -> PHY LAST!", font=_font("bold", 23), fill=GOLD + (255,))

    elif trap_idx == 1:
        d.text((bx0 + 26, by0 + 22), "TRAP 2 · THE SINGLE SKINNY SHARED GROUND VIA", font=_font("bold", 27), fill=CORAL + (255,))
        d.text((bx0 + 26, by0 + 58), "EVEN WITH 0 mm SIGNAL STUB, 1 LONG VIA ADDS +45 TO +56 V!", font=_font("mono", 18), fill=SLATE + (255,))

        bars = [
            ("1 VIA TO BOTTOM (62 mil)", 1.20, 1.30, "1.20 nH -> +45.0 V SPIKE! FAIL", CRIMSON),
            ("1 VIA TO L2 GND (18 mil)", 0.55, 1.30, "0.55 nH -> +20.6 V SPIKE! WARN", AMBER),
            ("2x VIAS TO L2 GND (5 mil)", 0.18, 1.30, "0.18 nH -> +6.8 V! GOOD", CYAN),
            ("4x STITCHED VIAS (5 mil)", 0.12, 1.30, "0.12 nH -> +4.5 V! PASS!", EMERALD),
        ]
        yy = by0 + 108
        for lbl, val, vmax, rtxt, col in bars:
            d.text((bx0 + 28, yy), lbl, font=_font("mono", 20), fill=WHITE + (255,))
            d.text((bx1 - 392, yy), rtxt, font=_font("mono", 19), fill=col + (255,))
            bar_x0, bar_x1 = bx0 + 28, bx1 - 28
            d.rounded_rectangle([bar_x0, yy + 30, bar_x1, yy + 64], radius=9, fill=(20, 28, 44, 255))
            fw = max(14, int((bar_x1 - bar_x0) * (val / vmax) * sub_f))
            d.rounded_rectangle([bar_x0, yy + 30, bar_x0 + fw, yy + 64], radius=9, fill=col + (245,))
            yy += 94

        _card(d, [bx0 + 24, by1 - 98, bx1 - 24, by1 - 20], border_col=EMERALD, bg=(10, 24, 20, 246), radius=14)
        d.text((bx0 + 42, by1 - 82), "GROUND RETURN IS HALF THE LOOP!", font=_font("bold", 21), fill=EMERALD + (255,))
        d.text((bx0 + 42, by1 - 50), "Punch 2-4 vias directly at TVS GND pad straight to H=5m L2 GND.", font=_font("mono", 19), fill=WHITE + (255,))

    else:
        d.text((bx0 + 26, by0 + 22), "TRAP 3 · HIGH TVS CAPACITANCE KILLS 5 Gbps USB EYE", font=_font("bold", 27), fill=VIOLET + (255,))
        d.text((bx0 + 26, by0 + 58), "15 pF POWER TVS ON 50 Ohm LINE -> f_3dB = 212 MHz BRICK WALL!", font=_font("mono", 18), fill=SLATE + (255,))

        rows_c = [
            ("15 pF POWER TVS", "f_3dB = 212 MHz -> USB 3.0 / GbE eye slammed SHUT!", CRIMSON),
            ("3.0 pF STD TVS", "f_3dB = 1.06 GHz -> -14 Ohm TDR dip on 100R diff pair!", AMBER),
            ("0.3 pF DFN ARRAY", "f_3dB = 10.6 GHz -> crisp open 5-10 Gbps eye + 8 kV PASS!", EMERALD),
            ("PAD COMPENSATION", "Void L2 GND right under TVS pad to cancel residual C_pad", CYAN),
            ("IMPEDANCE MATCH", "Keep W=9m, H=5m -> 48.50 Ohm (-3.0%) straight through DFN", GOLD),
        ]
        yy = by0 + 108
        for tag, desc, col in rows_c:
            _card(d, [bx0 + 24, yy, bx1 - 24, yy + 80], border_col=col, bg=(14, 21, 36, 246), radius=12)
            _pill(d, bx0 + 38, yy + 18, tag, col, bg_rgb=(20, 26, 42), font_size=17, pad_x=12, pad_y=6)
            d.text((bx0 + 278, yy + 26), desc, font=_font("reg", 20), fill=WHITE + (255,))
            yy += 92

    _progress_bar(d, global_frac, accent=acol)
    frame.paste(ov, (0, 0), ov)
    return frame


# ==============================================================================
# ACT 4A (220.0 .. 322.0s): LIVE TOOLKIT 3D CASE-10 (conductor-impedance) 4-ECO
# ==============================================================================
def render_act4a_toolkit(t, t0, t1, s5_bg, global_frac):
    lt = t - t0
    # Sync 4 stages to vo_04_fix.wav (starts @ 221.0s):
    # Stage 0 (Rev A):  t=220..248s (lt=0..28s)
    # Stage 1 (ECO #1): t=248..270s (lt=28..50s)
    # Stage 2 (ECO #2): t=270..297s (lt=50..77s)
    # Stage 3 (Rev B):  t=297..322s (lt=77..102s)
    cuts = [0.0, 28.0, 50.0, 77.0, 102.0]
    stage_idx = 0
    for i in range(4):
        if lt >= cuts[i]:
            stage_idx = i
    prev_idx = max(0, stage_idx - 1)
    trans = ease_in_out((lt - cuts[stage_idx]) / 1.4) if stage_idx > 0 else 1.0

    sp = ECO_STAGES[prev_idx]
    sc = ECO_STAGES[stage_idx]
    z0_now = lerp(sp["z0_ohm"], sc["z0_ohm"], trans)
    lmm_now = lerp(sp["l_per_mm"], sc["l_per_mm"], trans)
    ltot_now = lerp(sp["l_tot"], sc["l_tot"], trans)
    vld_now = lerp(sp["v_ldidt"], sc["v_ldidt"], trans)
    vpk_now = lerp(sp["v_peak"], sc["v_peak"], trans)
    h_now = lerp(sp["h_mil"], sc["h_mil"], trans)
    stub_now = lerp(sp["stub_mm"], sc["stub_mm"], trans)
    accent = lerp_rgb(sp["color"], sc["color"], trans)

    bg_arr = (np.asarray(s5_bg, dtype=np.float32) * 0.22 + np.array([6, 10, 18], dtype=np.float32) * 0.78)
    frame = Image.fromarray(np.clip(bg_arr, 0, 255).astype(np.uint8))

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    _draw_header(
        d,
        "ACT 04 · PCB ENGINEERING TOOLKIT 3D · CASE 10",
        accent,
        "4-STAGE ESD ECO FIX:",
        f"PEAK = {vpk_now:.1f} V (L = {ltot_now:.2f} nH)",
        f"{sc['part']}  ·  {sc['status']}",
    )

    # 4-STAGE ECO STEPPER BAR (y = 282..356)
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
        d.text((sx + 12, 318), f"L={st['l_tot']:.2f}nH  {st['v_peak']:.0f}V", font=_font("mono", 16), fill=(WHITE if active else SLATE) + (255,))
        sx += sw + 16

    # LIVE MORPHING 40 GHz IEC 61000-4-2 CLAMPING SCOPE (y = 374..1016)
    px0, py0, px1, py1 = 44, 374, W - 44, 1016
    _card(d, [px0, py0, px1, py1], border_col=accent, bg=(9, 14, 25, 248), radius=20, width=3)
    d.text((px0 + 24, py0 + 18), "LIVE 8 kV ESD CLAMPING WAVEFORM AT PHY PIN (0..12 ns)", font=_font("mono", 19), fill=WHITE + (255,))
    _pill(d, px1 - 246, py0 + 12, f"Z0 = {z0_now:.1f} Ohm", accent, bg_rgb=(16, 22, 36), font_size=19, pad_x=12, pad_y=5)

    gx0, gy0, gx1, gy1 = px0 + 86, py0 + 68, px1 - 34, py1 - 74
    d.rectangle([gx0, gy0, gx1, gy1], fill=(6, 10, 18, 255), outline=(46, 64, 96, 230), width=1)
    for vv in (0, 50, 100, 150, 200, 250, 300):
        yy = int(lerp(gy1, gy0, vv / 320.0))
        d.line([(gx0, yy), (gx1, yy)], fill=(24, 34, 54, 255), width=1)
        d.text((px0 + 16, yy - 9), f"{vv:3d}V", font=_font("mono", 16), fill=SLATE + (255,))
    for tns in (0, 2, 4, 6, 8, 10, 12):
        xx = int(lerp(gx0, gx1, tns / 12.0))
        d.line([(xx, gy0), (xx, gy1)], fill=(24, 34, 54, 255), width=1)
        d.text((xx - 14, gy1 + 8), f"{tns}ns", font=_font("mono", 16), fill=SLATE + (255,))

    # 25V Silicon Limit Safe Green Band
    y_lim = int(lerp(gy1, gy0, 25.0 / 320.0))
    d.rectangle([gx0 + 1, y_lim, gx1 - 1, gy1 - 1], fill=(12, 38, 28, 255))
    for xd in range(gx0, gx1 - 12, 18):
        d.line([(xd, y_lim), (xd + 10, y_lim)], fill=EMERALD + (225,), width=2)
    d.text((gx1 - 348, y_lim - 24), "SILICON SAFE LIMIT <= 25 V", font=_font("mono", 16), fill=EMERALD + (245,))

    # Ghost Rev A reference curve when stage > 0
    if stage_idx > 0:
        g_pts = [(lerp(gx0, gx1, i / 159.0), lerp(gy1, gy0, clamp(_esd_waveform_v(12.0 * i / 159.0, 280.3, 12.0) / 320.0))) for i in range(160)]
        for i in range(0, len(g_pts) - 2, 3):
            d.line([g_pts[i], g_pts[i + 2]], fill=(185, 50, 62, 155), width=3)
        d.text((int(lerp(gx0, gx1, 1.5 / 12.0)), int(lerp(gy1, gy0, 275.0 / 320.0))), "REV A: 292.3 V", font=_font("mono", 16), fill=(215, 76, 88, 210))

    # Active live morphing V_PHY(t) trace!
    l_pts = [(lerp(gx0, gx1, i / 199.0), lerp(gy1, gy0, clamp(_esd_waveform_v(12.0 * i / 199.0, vld_now, 12.0) / 320.0))) for i in range(200)]
    d.line(l_pts, fill=(accent[0] // 2, accent[1] // 2, accent[2] // 2, 210), width=9)
    d.line(l_pts, fill=accent + (255,), width=4)

    # Peak callout dot at t = 0.8 ns
    pk_x = int(lerp(gx0, gx1, 0.8 / 12.0))
    pk_y = int(lerp(gy1, gy0, clamp(vpk_now / 320.0)))
    d.ellipse([pk_x - 12, pk_y - 12, pk_x + 12, pk_y + 12], fill=accent + (255,), outline=WHITE + (255,), width=3)
    _pill(d, pk_x + 22, int(clamp(pk_y - 20, gy0 + 10, gy1 - 54)), f"PEAK: {vpk_now:.1f} V ({292.3 / max(1.0, vpk_now):.1f}x DROP)", accent, bg_rgb=(12, 18, 30), font_size=18, pad_x=12, pad_y=5)

    d.text((px0 + 24, py1 - 36), "IEC 61000-4-2 LEVEL 4 (+8 kV, 30 A, t_r = 0.8 ns) · TIME AFTER STRIKE", font=_font("mono", 16), fill=SLATE + (255,))

    # LIVE STACKUP H & T-STUB GEOMETRY VISUALIZER CARD (y = 1036..1468)
    rx0, ry0, rx1, ry1 = 44, 1036, W - 44, 1468
    _card(d, [rx0, ry0, rx1, ry1], border_col=accent, bg=(10, 15, 26, 246), radius=18)
    d.text((rx0 + 24, ry0 + 18), "LIVE GEOMETRY: MICROSTRIP RETURN HEIGHT (H) & TVS STUB", font=_font("mono", 19), fill=CYAN + (255,))

    # Left visual: Cross-section showing H shrinking from 18 mil -> 5 mil!
    lx0, ly0, lx1, ly1 = rx0 + 24, ry0 + 58, rx0 + 492, ry1 - 76
    _card(d, [lx0, ly0, lx1, ly1], border_col=BORDER_DIM, bg=(12, 18, 30, 248), radius=14)
    d.text((lx0 + 16, ly0 + 12), f"L1-TO-L2 HEIGHT: H = {h_now:.1f} mil", font=_font("mono", 19), fill=GOLD + (255,))
    d.text((lx0 + 16, ly0 + 40), f"L/mm = {lmm_now:.3f} nH/mm ({lmm_now * 25.4:.2f} nH/in)", font=_font("mono", 18), fill=accent + (255,))
    # Draw trace & L2 GND plane moving closer as h_now drops 18 -> 5!
    y_gnd = ly1 - 46
    h_px = int(lerp(36, 138, (h_now - 5.0) / 13.0))
    y_tr = y_gnd - h_px
    # FR-4 dielectric fill
    d.rectangle([lx0 + 24, y_tr + 12, lx1 - 24, y_gnd], fill=(32, 46, 36, 255), outline=(64, 92, 68, 220), width=1)
    # L2 Solid GND copper plane
    d.rectangle([lx0 + 24, y_gnd, lx1 - 24, y_gnd + 16], fill=(214, 146, 94, 255))
    d.text((lx0 + 34, y_gnd + 20), "L2 SOLID GND RETURN PLANE", font=_font("mono", 15), fill=SLATE + (255,))
    # Signal copper trace
    tr_w_px = int(lerp(56, 84, (sc["w_mil"] - 6.0) / 3.0))
    tr_cx = (lx0 + lx1) // 2
    d.rectangle([tr_cx - tr_w_px // 2, y_tr, tr_cx + tr_w_px // 2, y_tr + 12], fill=(236, 178, 108, 255))
    # Height arrows
    d.line([(tr_cx + tr_w_px // 2 + 24, y_tr + 12), (tr_cx + tr_w_px // 2 + 24, y_gnd)], fill=GOLD + (255,), width=2)
    d.text((tr_cx + tr_w_px // 2 + 34, (y_tr + y_gnd) // 2 - 8), f"H={h_now:.0f}m", font=_font("mono", 17), fill=GOLD + (255,))

    # Right visual: Top-down Stub Length collapsing 10 mm -> 3 mm -> 0 mm Flow-Through!
    vx0, vy0, vx1, vy1 = rx0 + 516, ry0 + 58, rx1 - 24, ry1 - 76
    _card(d, [vx0, vy0, vx1, vy1], border_col=BORDER_DIM, bg=(12, 18, 30, 248), radius=14)
    d.text((vx0 + 16, vy0 + 12), f"TVS T-STUB LENGTH: {stub_now:.1f} mm", font=_font("mono", 19), fill=GOLD + (255,))
    d.text((vx0 + 16, vy0 + 40), f"L_STUB = {sc['l_stub']:.2f} nH  |  L_VIA = {sc['l_via']:.2f} nH", font=_font("mono", 17), fill=accent + (255,))
    # Draw horizontal trace & vertical stub shrinking dynamically!
    ty_m = vy0 + 108
    tcx = (vx0 + vx1) // 2
    d.rectangle([vx0 + 24, ty_m - 6, vx1 - 24, ty_m + 6], fill=(224, 182, 92, 255))
    stub_px = int((stub_now / 10.0) * 110.0)
    if stub_px > 3:
        d.rectangle([tcx - 5, ty_m + 6, tcx + 5, ty_m + 6 + stub_px], fill=accent + (255,))
        # TVS block at bottom of stub
        d.rounded_rectangle([tcx - 30, ty_m + 6 + stub_px, tcx + 30, ty_m + 38 + stub_px], radius=5, fill=(32, 36, 46, 255), outline=accent + (255,), width=2)
        d.text((tcx - 18, ty_m + 14 + stub_px), "TVS", font=_font("mono", 16), fill=WHITE + (255,))
    else:
        # Flow-through DFN right ON the trace + 4 gleaming gold vias!
        d.rounded_rectangle([tcx - 36, ty_m - 18, tcx + 36, ty_m + 18], radius=5, fill=(24, 30, 40, 255), outline=EMERALD + (255,), width=3)
        d.text((tcx - 20, ty_m - 9), "DFN", font=_font("mono", 17), fill=EMERALD + (255,))
        for dxv in (-22, 22):
            for dyv in (-36, 36):
                d.ellipse([tcx + dxv - 10, ty_m + dyv - 10, tcx + dxv + 10, ty_m + dyv + 10], fill=(224, 184, 88, 255), outline=EMERALD + (255,), width=2)
                d.ellipse([tcx + dxv - 4, ty_m + dyv - 4, tcx + dxv + 4, ty_m + dyv + 4], fill=(10, 14, 22, 255))
        d.text((vx0 + 28, vy1 - 36), "ZERO STUB + 4 STITCHED GND VIAS!", font=_font("mono", 16), fill=EMERALD + (255,))

    d.text((rx0 + 24, ry1 - 54), sc["note"], font=_font("bold", 21), fill=WHITE + (255,))

    # 2 ROWS OF VERIFIED KPI TILES (y = 1488..1738)
    _draw_kpi_row(
        d,
        1488,
        [
            ("IMPEDANCE Z0", f"{z0_now:.2f} Ohm", f"TARGET 50R ({sc['z_err']})", accent),
            ("TRACE L / mm", f"{lmm_now:.3f} nH", f"{lmm_now * 25.4:.2f} nH/in", CYAN),
            ("TOTAL L_CLAMP", f"{ltot_now:.2f} nH", f"{7.47 / max(0.1, ltot_now):.1f}x LOWER L", GOLD),
        ],
        card_h=114,
    )
    _draw_kpi_row(
        d,
        1618,
        [
            ("L*dI/dt SPIKE", f"+{vld_now:.1f} V", "AT 37.5 A/ns (8 kV)", accent),
            ("PHY PIN PEAK", f"{vpk_now:.1f} V", "ABS MAX <= 25 V", EMERALD if vpk_now <= 25 else accent),
            ("OVERSHOOT CUT", f"{292.3 / max(1.0, vpk_now):.1f}x", "BETTER THAN REV A", EMERALD if stage_idx == 3 else GOLD),
        ],
        card_h=114,
    )

    _card(d, [44, 1756, W - 44, 1854], border_col=EMERALD if stage_idx == 3 else CYAN, bg=(12, 20, 32, 246), radius=14)
    d.text((68, 1774), "VERIFIED LIVE ENGINE: conductor-impedance (IPC-2141A) · TOOLKIT 3D", font=_font("mono", 18), fill=CYAN + (255,))
    d.text((68, 1808), f"STAGE {stage_idx + 1}/4: {sc['part']} -> {vpk_now:.1f} V ({sc['tag']})", font=_font("bold", 19), fill=accent + (255,))

    _progress_bar(d, global_frac, accent=accent)
    frame.paste(ov, (0, 0), ov)
    return frame


# ==============================================================================
# ACT 4B (322.0 .. 345.0s): PIXEL-LOCKED 100x SPLIT-CALIPER (T-STUB vs FLOW-THRU)
# ==============================================================================
def render_act4b_caliper(t, t0, t1, s2_tstub, s4_flow, global_frac):
    lt = t - t0
    dur = max(0.01, t1 - t0)
    frac = clamp(lt / dur)

    # Sweep caliper cleanly: 0.50 -> 0.22 -> 0.78 -> 0.50
    if frac < 0.28:
        split_u = lerp(0.50, 0.22, ease_in_out(frac / 0.28))
    elif frac < 0.68:
        split_u = lerp(0.22, 0.78, ease_in_out((frac - 0.28) / 0.40))
    elif frac < 0.90:
        split_u = lerp(0.78, 0.50, ease_in_out((frac - 0.68) / 0.22))
    else:
        split_u = 0.50
    split_x = int(round(W * split_u))

    frame = s4_flow.copy()
    if split_x > 0:
        frame.paste(s2_tstub.crop((0, 0, split_x, H)), (0, 0))
    frame = apply_scrim(frame, top_h=285, bot_h=575, top_a=210, bot_a=238)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    _draw_header(
        d,
        "ACT 04B · 100x SPLIT-CALIPER LAYOUT COMPARISON",
        GOLD,
        "10 mm T-STUB vs ZERO-STUB",
        "27.7x LOWER CLAMP INDUCTANCE",
        "PIXEL-LOCKED ENIG MACRO · PEAK DROPS 292.3 V -> 22.1 V!",
    )

    d.line([(split_x, 380), (split_x, 1340)], fill=GOLD + (255,), width=5)
    d.ellipse([split_x - 24, 714 - 24, split_x + 24, 714 + 24], fill=(14, 20, 34, 250), outline=GOLD + (255,), width=4)
    d.text((split_x - 15, 701), "<>", font=_font("mono", 22), fill=GOLD + (255,))

    _pill(d, 44, 412, "LEFT: REV A · 10 mm T-STUB", CRIMSON, bg_rgb=(28, 12, 18), font_size=19)
    _pill(d, W - 472, 412, "RIGHT: REV B · 0 mm FLOW-THRU", EMERALD, bg_rgb=(10, 26, 20), font_size=19)

    mid_x = W // 2
    _card(d, [44, 1368, mid_x - 12, 1732], border_col=CRIMSON, bg=(22, 12, 18, 248), radius=18, width=3)
    d.text((66, 1388), "REV A · 10 mm T-STUB + 1 VIA", font=_font("bold", 24), fill=CRIMSON + (255,))
    yy = 1434
    for ln in [
        "Geometry: W=6m, H=18m, 10mm Stub",
        "Impedance: 102.58 Ohm (+105% FAIL)",
        "L/mm: 0.582 nH/mm -> L_tot 7.47 nH",
        "L*dI/dt @ 37.5 A/ns: +280.3 V!",
        "PHY Pin Peak: 292.3 V (DEAD IC!)",
    ]:
        d.text((66, yy), ln, font=_font("mono", 18), fill=WHITE + (255,))
        yy += 52

    _card(d, [mid_x + 12, 1368, W - 44, 1732], border_col=EMERALD, bg=(10, 24, 20, 248), radius=18, width=3)
    d.text((mid_x + 34, 1388), "REV B · 0 mm FLOW-THRU DFN", font=_font("bold", 24), fill=EMERALD + (255,))
    yy = 1434
    for ln in [
        "Geometry: W=9m, H=5m, 0mm Inline",
        "Impedance: 48.50 Ohm (-3.0% PASS)",
        "L/mm: 0.290 nH/mm -> L_tot 0.27 nH",
        "L*dI/dt @ 37.5 A/ns: +10.1 V!",
        "PHY Pin Peak: 22.1 V (< 25V PASS!)",
    ]:
        d.text((mid_x + 34, yy), ln, font=_font("mono", 18), fill=WHITE + (255,))
        yy += 52

    _draw_kpi_row(
        d,
        1748,
        [
            ("INDUCTANCE CUT", "27.7x", "7.47 nH -> 0.27 nH", EMERALD),
            ("PEAK VOLTAGE", "13.2x", "292.3 V -> 22.1 V", CYAN),
            ("50 OHM MATCH", "48.50 R", "WAS 102.58 R (+105%)", GOLD),
        ],
        card_h=112,
    )

    _progress_bar(d, global_frac, accent=GOLD)
    frame.paste(ov, (0, 0), ov)
    return frame


# ==============================================================================
# ACT 5 (345.0 .. 424.5s): 7 ESD SURVIVAL RULES + GOLDEN SONAR OUTRO
# ==============================================================================
RULES_7 = [
    ("01", "ELIMINATE EVERY T-STUB", "Route flow-through straight across DFN TVS pads (0.0 nH)", CRIMSON),
    ("02", "PLACE TVS AT CONNECTOR EDGE", "Order strictly: Connector -> TVS -> Series R -> PHY IC", AMBER),
    ("03", "CRUSH L2 GND HEIGHT TO 5 mil", "Cuts trace inductance 50%: 0.582 -> 0.290 nH/mm", GOLD),
    ("04", "PUNCH 2-4 ADJACENT GND VIAS", "Drops via inductance 10x (1.20 -> 0.12 nH) at TVS pad", CORAL),
    ("05", "ADD 22-33 Ohm SERIES DAMPING", "Between TVS & PHY to absorb residual surge tail", CYAN),
    ("06", "PICK <= 0.5 pF FOR HIGH-SPEED", "Keep 5-10 Gbps USB/HDMI/GbE eye diagrams wide open", VIOLET),
    ("07", "VERIFY IN TOOLKIT 3D CASE 10", "Confirm L/mm & 50 Ohm match before EMC lab test", EMERALD),
]


def render_act5_rules(t, t0, t1, s5_hero, global_frac):
    lt = t - t0
    dur = max(0.01, t1 - t0)
    outro_dur = 5.5
    if lt >= dur - outro_dur:
        return render_outro_sonar(
            lt - (dur - outro_dur),
            dur=outro_dur,
            lab_subtitle="CASE 10 · ESD TVS STUB · 292.3 V -> 22.1 V (-13.2x)",
        )

    frac = clamp(lt / max(0.01, dur - outro_dur))
    frame = ken_burns(s5_hero, 1.00, 1.06, frac, dx=-6.0, dy=-8.0)
    frame = apply_scrim(frame, top_h=300, bot_h=1260, top_a=215, bot_a=234)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    _draw_header(
        d,
        "ACT 05 · EMC PRE-COMPLIANCE CHECKLIST",
        EMERALD,
        "7 ESD LAYOUT RULES",
        "TO PASS 8 kV FIRST TRY",
        "ZERO T-STUBS · TWIN GND VIAS · 22.1 V CLEAN CLAMP",
    )

    start_y = 668
    row_h = 134
    for idx, (num, title, desc, col) in enumerate(RULES_7):
        r_start = 2.0 + idx * 9.0
        vis = ease_out((lt - r_start) / 1.0)
        if vis <= 0.01:
            continue
        is_curr = (r_start <= lt < r_start + 9.0)
        sx = int((1.0 - vis) * 48)
        y0 = start_y + idx * (row_h + 12)
        bg = (col[0] // 6 + 14, col[1] // 6 + 16, col[2] // 6 + 20, 246) if is_curr else (10, 15, 26, 242)
        _card(d, [44 + sx, y0, W - 44 + sx, y0 + row_h], border_col=col if is_curr else BORDER_DIM, bg=bg, radius=16, width=3 if is_curr else 1)
        d.rounded_rectangle([62 + sx, y0 + 22, 134 + sx, y0 + 110], radius=12, fill=col + (255,))
        d.text((74 + sx, y0 + 44), num, font=_font("mono", 34), fill=(10, 14, 22, 255))
        d.text((156 + sx, y0 + 22), title, font=_font("bold", 26), fill=(col if is_curr else WHITE) + (255,))
        d.text((156 + sx, y0 + 62), desc, font=_font("reg", 21), fill=SLATE + (255,))
        if lt > r_start + 1.2:
            d.text((W - 104 + sx, y0 + 46), "OK", font=_font("mono", 22), fill=EMERALD + (255,))

    _card(d, [44, 1716, W - 44, 1856], border_col=EMERALD, bg=(10, 26, 22, 248), radius=18, width=3)
    d.text((72, 1736), "LIVE INTERACTIVE CASE LAB · PCB ENGINEERING TOOLKIT 3D", font=_font("mono", 20), fill=EMERALD + (255,))
    d.text((72, 1772), "OPEN CASE 10 (CONDUCTOR Z0): CHECK YOUR ESD STUB!", font=_font("bold", 26), fill=WHITE + (255,))
    d.text((72, 1812), "REV A 292.3 V -> REV B 22.1 V (-13.2x) · 48.50 Ohm PASS", font=_font("mono", 19), fill=GOLD + (255,))

    _progress_bar(d, global_frac, accent=EMERALD)
    frame.paste(ov, (0, 0), ov)
    return frame
