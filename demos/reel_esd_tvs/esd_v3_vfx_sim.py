#!/usr/bin/env python3
"""
SMTInsider Cinema-Interactive v6.0 ("Real-Lab Cinema") — Reel #10 v3 VFX Engine
CASE-10: IEC 61000-4-2 ESD TVS Diode 10 mm T-Stub Inductance Overshoot
================================================================================
100% Photorealistic Real-Lab Interactive Edition (ZERO 2D Cartoons · 3:38 Pace):
  - Cold-Open 8 kV Arc Flash on Frame #0
  - Live interactive cursor clicking toggles, dragging sliders, switching microscope turret
  - Live 2.2x optical microscope loupe inspecting real hardware plates
  - Real Bench Split (100x ENIG live morph + 40 GHz oscilloscope V_PHY(t))
  - Live 400x IPC-TM-650 moving copper L2 GND cross-section (H: 18 -> 5 mil) + H-field loops
  - 3-Tab Forensic Inspector with optical turret (50x H-Probe -> 200x Via Slice -> 5000x SEM)
  - 3-Step Real-Hardware ECO Workbench (different real lab plate per ECO click!)
  - Pixel-Locked 100x Hardware Split-Caliper (< SLIDE >) dragged by live cursor + 2.2x loupe
  - Compact Bookmark Cheatsheet (PARAMETER | SAFE TARGET | DANGER ZONE) + Sonar Outro
  - Verified 1:1 against src/engine/calculators/transmissionLine.js (conductor-impedance)
"""
import math
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from _cinema_v6_core import render_outro_sonar

W, H = 1080, 1920

# Palette (pure RGB tuples)
WHITE    = (246, 250, 255)
SLATE    = (164, 180, 206)
DIM      = (104, 122, 150)
CRIMSON  = (255, 68, 86)
CORAL    = (255, 118, 84)
AMBER    = (255, 184, 48)
GOLD     = (255, 214, 92)
CYAN     = (56, 214, 255)
ELECTRIC = (138, 174, 255)
EMERALD  = (38, 226, 150)
VIOLET   = (176, 124, 255)
DARK_BG  = (8, 13, 24)

# Verified 4-stage conductor-impedance + IEC 61000-4-2 (+8 kV: 30 A / 0.8 ns = 37.5 A/ns)
ECO_STAGES = [
    {
        "tag": "REV A · FAIL",
        "btn": "REV A: 10mm STUB",
        "part": "W=6m · H=18m · 10mm T-STUB + 1 VIA",
        "w_mil": 6.0, "h_mil": 18.0, "z0": 102.58, "z_err": "+105.2%",
        "l_mm": 0.582, "stub_mm": 10.0, "l_tot": 7.47, "v_ld": 280.3, "v_pk": 292.3,
        "col": CRIMSON, "plate": "s2_tstub",
        "verdict": "DEAD PHY · 11.7x OVER 25V MAX",
    },
    {
        "tag": "ECO #1 · TRAP",
        "btn": "ECO #1: W=9m",
        "part": "W=9m · H=18m · 10mm T-STUB + 1 VIA",
        "w_mil": 9.0, "h_mil": 18.0, "z0": 89.94, "z_err": "+79.9%",
        "l_mm": 0.518, "stub_mm": 10.0, "l_tot": 6.83, "v_ld": 256.2, "v_pk": 268.2,
        "col": AMBER, "plate": "s2_tstub",
        "verdict": "STILL FAIL · WIDENING ALONE FAILS",
    },
    {
        "tag": "ECO #2 · WARN",
        "btn": "ECO #2: H=5m GND",
        "part": "W=9m · H=5m · 3mm STUB + 2 VIAS",
        "w_mil": 9.0, "h_mil": 5.0, "z0": 48.50, "z_err": "-3.0% OK",
        "l_mm": 0.290, "stub_mm": 3.0, "l_tot": 1.57, "v_ld": 58.9, "v_pk": 70.9,
        "col": CYAN, "plate": "s2b_h5",
        "verdict": "WARN · 3mm STUB STILL 2.8x > 25V!",
    },
    {
        "tag": "REV B · PASS",
        "btn": "REV B: 0mm DFN",
        "part": "W=9m · H=5m · 0mm FLOW-THRU DFN + 4 VIAS",
        "w_mil": 9.0, "h_mil": 5.0, "z0": 48.50, "z_err": "-3.0% OK",
        "l_mm": 0.290, "stub_mm": 0.0, "l_tot": 0.27, "v_ld": 10.1, "v_pk": 22.1,
        "col": EMERALD, "plate": "s4_flow",
        "verdict": "PASS · 13.2x LOWER PEAK (< 25V!)",
    },
]

_FONT_CACHE = {}
_SCRIM_CACHE = {}
_LOUPE_MASK_CACHE = {}


def F(kind: str, size: int):
    key = (kind, size)
    if key not in _FONT_CACHE:
        p = {
            "bold": "/tmp/ttf/Inter-Bold.ttf",
            "reg": "/tmp/ttf/Inter-Regular.ttf",
            "mono": "/tmp/ttf/JetBrainsMono-Bold.ttf",
            "mono_reg": "/tmp/ttf/JetBrainsMono-Regular.ttf",
        }.get(kind, "/tmp/ttf/Inter-Bold.ttf")
        _FONT_CACHE[key] = ImageFont.truetype(p, size)
    return _FONT_CACHE[key]


def clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else (hi if v > hi else v)


def lerp(a, b, t):
    return a + (b - a) * t


def ease_out(t):
    t = clamp(t)
    return 1.0 - (1.0 - t) ** 3


def ease_io(t):
    t = clamp(t)
    return t * t * (3.0 - 2.0 * t)


def lerp_rgb(c1, c2, t):
    t = clamp(t)
    return (
        int(round(c1[0] + (c2[0] - c1[0]) * t)),
        int(round(c1[1] + (c2[1] - c1[1]) * t)),
        int(round(c1[2] + (c2[2] - c1[2]) * t)),
    )


def _get_scrim(top_h=270, bot_h=520, top_a=216, bot_a=236):
    key = (top_h, bot_h, top_a, bot_a)
    if key in _SCRIM_CACHE:
        return _SCRIM_CACHE[key]
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = 6, 10, 18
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


def apply_scrim(base_rgb: Image.Image, top_h=270, bot_h=520, top_a=216, bot_a=236):
    frame = base_rgb.copy()
    sc = _get_scrim(top_h, bot_h, top_a, bot_a)
    frame.paste(sc, (0, 0), sc)
    return frame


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


# ==============================================================================
# INTERACTIVE LAB UI PRIMITIVES: CURSOR, 2.2x OPTICAL LOUPE, SLIDER, BUTTONS
# ==============================================================================
def draw_card(d, box, border=CYAN, fill=(10, 16, 28, 240), radius=16, width=2):
    bc = border if len(border) == 4 else (border[0], border[1], border[2], 228)
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=bc, width=width)


def draw_pill(d, x, y, text, fg, bg=(14, 20, 34), border=None, size=19, px=14, py=6):
    f = F("mono", size)
    bb = d.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    bw, bh = tw + px * 2, th + py * 2
    b = border if border is not None else fg
    d.rounded_rectangle(
        [x, y, x + bw, y + bh], radius=bh // 2,
        fill=(bg[0], bg[1], bg[2], 246),
        outline=(b[0], b[1], b[2], 235), width=2,
    )
    d.text((x + px, y + py - bb[1]), text, font=f, fill=fg + (255,))
    return bw, bh


def draw_cursor(d, cx: float, cy: float, click_pulse: float = 0.0, accent=CYAN):
    """Crisp interactive lab cursor with radial click ripple."""
    x, y = int(round(cx)), int(round(cy))
    if click_pulse > 0.02:
        r = int(12 + 34 * (1.0 - click_pulse))
        al = int(245 * click_pulse)
        d.ellipse([x - r, y - r, x + r, y + r], outline=accent + (al,), width=4)
        r2 = max(4, r // 2)
        d.ellipse([x - r2, y - r2, x + r2, y + r2], outline=WHITE + (al,), width=2)
    pts = [
        (x, y), (x, y + 36), (x + 10, y + 28),
        (x + 18, y + 42), (x + 25, y + 38), (x + 17, y + 24), (x + 28, y + 23),
    ]
    d.polygon([(px + 3, py + 4) for px, py in pts], fill=(0, 0, 0, 175))
    d.polygon(pts, fill=WHITE + (255,), outline=(10, 16, 28, 255))


def draw_optical_loupe(
    frame_rgb: Image.Image,
    src_rgb: Image.Image,
    target_xy,
    loupe_xy,
    radius: int = 128,
    zoom: float = 2.2,
    rim_col=CYAN,
    label: str = "2.2x MACRO",
):
    """Authentic circular 2.2x optical microscope loupe inspecting real hardware."""
    tx, ty = int(round(target_xy[0])), int(round(target_xy[1]))
    lx, ly = int(round(loupe_xy[0])), int(round(loupe_xy[1]))
    half = max(12, int(round(radius / zoom)))
    sx0 = int(clamp(tx - half, 0, W - 2 * half))
    sy0 = int(clamp(ty - half, 0, H - 2 * half))
    patch = src_rgb.crop((sx0, sy0, sx0 + 2 * half, sy0 + 2 * half)).resize((radius * 2, radius * 2), Image.BILINEAR)

    if radius not in _LOUPE_MASK_CACHE:
        m = Image.new("L", (radius * 2, radius * 2), 0)
        ImageDraw.Draw(m).ellipse([0, 0, radius * 2 - 1, radius * 2 - 1], fill=255)
        _LOUPE_MASK_CACHE[radius] = m
    mask = _LOUPE_MASK_CACHE[radius]

    # Paste magnified optical lens directly onto RGB frame
    frame_rgb.paste(patch, (lx - radius, ly - radius), mask)

    # Return leader line & lens reticle drawn on RGBA overlay
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    # Target ring on hardware
    d.ellipse([tx - 24, ty - 24, tx + 24, ty + 24], outline=rim_col + (245,), width=3)
    d.ellipse([tx - 5, ty - 5, tx + 5, ty + 5], fill=rim_col + (255,))
    # Tangent leader line
    ang = math.atan2(ly - ty, lx - tx)
    d.line(
        [(tx + 24 * math.cos(ang), ty + 24 * math.sin(ang)),
         (lx - radius * math.cos(ang), ly - radius * math.sin(ang))],
        fill=rim_col + (235,), width=3,
    )
    # Outer metallic rim + reticle crosshair
    d.ellipse([lx - radius - 4, ly - radius - 4, lx + radius + 4, ly + radius + 4], outline=(10, 16, 28, 240), width=6)
    d.ellipse([lx - radius, ly - radius, lx + radius, ly + radius], outline=rim_col + (255,), width=4)
    d.line([(lx - 26, ly), (lx - 8, ly)], fill=rim_col + (200,), width=2)
    d.line([(lx + 8, ly), (lx + 26, ly)], fill=rim_col + (200,), width=2)
    d.line([(lx, ly - 26), (lx, ly - 8)], fill=rim_col + (200,), width=2)
    d.line([(lx, ly + 8), (lx, ly + 26)], fill=rim_col + (200,), width=2)
    # Crisp badge below loupe
    draw_pill(d, lx - radius + 12, ly + radius - 16, label, rim_col, bg=(10, 16, 28), size=17, px=12, py=4)
    frame_rgb.paste(ov, (0, 0), ov)


def draw_slider(d, x0, y0, x1, val_u, label, val_str, col=CYAN, dragging=False):
    """Interactive lab parameter slider with glowing track & grab handle."""
    val_u = clamp(val_u)
    draw_card(d, [x0, y0, x1, y0 + 78], border=col if dragging else (56, 76, 108), fill=(10, 16, 28, 246), radius=14, width=3 if dragging else 2)
    d.text((x0 + 18, y0 + 10), label, font=F("mono", 18), fill=SLATE + (255,))
    f_v = F("mono", 22)
    bb = d.textbbox((0, 0), val_str, font=f_v)
    d.text((x1 - 18 - (bb[2] - bb[0]), y0 + 7), val_str, font=f_v, fill=col + (255,))
    tx0, tx1, ty = x0 + 22, x1 - 22, y0 + 52
    d.rounded_rectangle([tx0, ty - 6, tx1, ty + 6], radius=6, fill=(24, 34, 54, 255))
    hx = int(round(lerp(tx0, tx1, val_u)))
    if hx > tx0 + 4:
        d.rounded_rectangle([tx0, ty - 6, hx, ty + 6], radius=6, fill=col + (255,))
    hr = 16 if dragging else 13
    d.ellipse([hx - hr, ty - hr, hx + hr, ty + hr], fill=WHITE + (255,), outline=col + (255,), width=4)
    return hx, ty


def draw_scalebar(d, x, y, um_label="100 um", px_len=140):
    d.rounded_rectangle([x - 10, y - 34, x + px_len + 14, y + 14], radius=8, fill=(8, 12, 22, 215), outline=(64, 84, 116, 200), width=1)
    d.line([(x, y), (x + px_len, y)], fill=WHITE + (255,), width=4)
    d.line([(x, y - 8), (x, y + 6)], fill=WHITE + (255,), width=3)
    d.line([(x + px_len, y - 8), (x + px_len, y + 6)], fill=WHITE + (255,), width=3)
    d.text((x + 12, y - 28), um_label, font=F("mono", 17), fill=GOLD + (255,))


def _esd_v(t_ns, v_ldidt, v_clamp=12.0):
    if t_ns < 0.0:
        return 0.0
    ov = v_ldidt * (t_ns / 0.8) * math.exp(1.0 - t_ns / 0.8) if t_ns < 8.5 else 0.0
    tail = v_clamp * (1.0 - math.exp(-t_ns / 0.45)) * math.exp(-max(0.0, t_ns - 2.0) / 48.0)
    ring = 0.08 * v_ldidt * math.exp(-t_ns / 4.0) * math.sin(t_ns * 4.4) if t_ns > 0.7 else 0.0
    return max(0.0, ov + tail + ring)


def draw_esd_scope(d, box, v_ldidt, accent, title="40 GHz SCOPE · PHY PIN V(t) DURING 8 kV STRIKE", show_ghost=True, sweep_u=1.0, phase=0.0):
    px0, py0, px1, py1 = box
    v_pk = 12.0 + v_ldidt
    draw_card(d, box, border=accent, fill=(8, 13, 24, 246), radius=18, width=3)
    d.text((px0 + 20, py0 + 14), title, font=F("mono", 18), fill=CYAN + (255,))
    draw_pill(d, px1 - 246, py0 + 8, f"PEAK: {v_pk:.1f} V", accent, bg=(20, 14, 24), size=18, px=12, py=4)

    gx0, gy0, gx1, gy1 = px0 + 74, py0 + 54, px1 - 26, py1 - 44
    d.rectangle([gx0, gy0, gx1, gy1], fill=(5, 9, 17, 255), outline=(42, 58, 88, 225), width=1)
    for vv in (0, 100, 200, 300):
        yy = int(lerp(gy1, gy0, vv / 320.0))
        d.line([(gx0, yy), (gx1, yy)], fill=(22, 32, 50, 255), width=1)
        d.text((px0 + 12, yy - 9), f"{vv:3d}V", font=F("mono", 15), fill=SLATE + (255,))
    for tns in (0, 2, 4, 6, 8, 10, 12):
        xx = int(lerp(gx0, gx1, tns / 12.0))
        d.line([(xx, gy0), (xx, gy1)], fill=(22, 32, 50, 255), width=1)
        d.text((xx - 14, gy1 + 6), f"{tns}ns", font=F("mono", 14), fill=SLATE + (255,))

    # Safe 25V green band
    y_safe = int(lerp(gy1, gy0, 25.0 / 320.0))
    d.rectangle([gx0 + 1, y_safe, gx1 - 1, gy1 - 1], fill=(10, 36, 26, 255))
    for xd in range(gx0, gx1 - 10, 16):
        d.line([(xd, y_safe), (xd + 9, y_safe)], fill=EMERALD + (230,), width=2)
    d.text((gx1 - 292, y_safe - 22), "PHY SILICON MAX <= 25 V", font=F("mono", 15), fill=EMERALD + (245,))

    if show_ghost and v_ldidt < 250.0:
        g_pts = [(lerp(gx0, gx1, i / 139.0), lerp(gy1, gy0, clamp(_esd_v(12.0 * i / 139.0, 280.3) / 320.0))) for i in range(140)]
        for i in range(0, len(g_pts) - 2, 3):
            d.line([g_pts[i], g_pts[i + 2]], fill=(195, 50, 62, 145), width=2)
        d.text((int(lerp(gx0, gx1, 1.4 / 12.0)), int(lerp(gy1, gy0, 278.0 / 320.0))), "REV A: 292.3 V", font=F("mono", 15), fill=(215, 76, 88, 200))

    # Active animated waveform with subtle live jitter
    pts = []
    n_p = 170
    for i in range(n_p):
        u = i / (n_p - 1)
        if u > sweep_u:
            break
        tns = u * 12.0
        jit = 1.0 + 0.015 * math.sin(phase * 18.0 + i * 0.25)
        vv = _esd_v(tns, v_ldidt) * jit
        pts.append((lerp(gx0, gx1, u), lerp(gy1, gy0, clamp(vv / 320.0))))
    if len(pts) > 2:
        d.line(pts, fill=(accent[0] // 2, accent[1] // 2, accent[2] // 2, 205), width=8)
        d.line(pts, fill=accent + (255,), width=3)

    if sweep_u > 0.08:
        pk_x = int(lerp(gx0, gx1, 0.8 / 12.0))
        pk_y = int(lerp(gy1, gy0, clamp(v_pk / 320.0)))
        d.ellipse([pk_x - 9, pk_y - 9, pk_x + 9, pk_y + 9], fill=accent + (255,), outline=WHITE + (255,), width=2)
        # Live sweeping vertical trigger cursor
        tr_x = int(lerp(gx0, gx1, (phase * 0.32) % 1.0))
        d.line([(tr_x, gy0), (tr_x, gy1)], fill=CYAN + (65,), width=2)


def draw_kpi_strip(d, y0, items, h=96):
    n = len(items)
    gap = 12
    cw = (W - 80 - gap * (n - 1)) // n
    for i, (lbl, val, sub, col) in enumerate(items):
        x0 = 40 + i * (cw + gap)
        x1 = x0 + cw
        draw_card(d, [x0, y0, x1, y0 + h], border=col, fill=(11, 17, 30, 246), radius=14, width=2)
        d.rectangle([x0 + 12, y0 + 2, x1 - 12, y0 + 6], fill=col + (255,))
        d.text((x0 + 14, y0 + 12), lbl, font=F("mono", 16), fill=SLATE + (255,))
        d.text((x0 + 14, y0 + 34), val, font=F("mono", 27), fill=col + (255,))
        d.text((x0 + 14, y0 + 68), sub, font=F("reg", 16), fill=WHITE + (255,))


# ==============================================================================
# LIVE MOVING COPPER IPC-TM-650 CROSS-SECTION SYNTH (H = 18.0 -> 5.0 mil)
# ==============================================================================
def render_moving_xsec_plate(h18_arr: np.ndarray, h_mil: float) -> tuple[Image.Image, int]:
    """
    Physically elevates the real polished solid copper L2 GND plane inside the
    400x IPC-TM-650 metallograph continuously from H=18 mil (y=1202) to H=5 mil (y=894)!
    Returns (PIL RGB Image, y_l2_top_px).
    """
    u = clamp((18.0 - h_mil) / 13.0)  # 0 at 18 mil, 1 at 5 mil
    y_tr_bot = 786
    y_l2_orig_top, y_l2_orig_bot = 1202, 1305
    y_l2_new = int(round(lerp(y_l2_orig_top, 894, u)))
    if y_l2_new >= y_l2_orig_top - 1:
        return Image.fromarray(h18_arr.astype(np.uint8)), y_l2_orig_top

    out = h18_arr.copy()
    # Compress real woven fiberglass prepreg cleanly into [y_tr_bot..y_l2_new]
    prep = Image.fromarray(h18_arr[y_tr_bot:y_l2_orig_top].astype(np.uint8)).resize((W, y_l2_new - y_tr_bot), Image.BILINEAR)
    out[y_tr_bot:y_l2_new] = np.asarray(prep, dtype=np.float32)
    # Place exact real solid L2 copper plane
    ph = y_l2_orig_bot - y_l2_orig_top + 8
    out[y_l2_new : y_l2_new + ph] = h18_arr[y_l2_orig_top - 4 : y_l2_orig_top - 4 + ph]
    # Stretch lower core/glass smoothly down into fixed bottom border
    y_af = y_l2_new + ph
    sub = Image.fromarray(h18_arr[y_l2_orig_bot + 4 : 1820].astype(np.uint8)).resize((W, 1790 - y_af), Image.BILINEAR)
    out[y_af:1790] = np.asarray(sub, dtype=np.float32)
    fe = np.linspace(1.0, 0.0, 45, dtype=np.float32)[:, None, None]
    out[1745:1790] = out[1745:1790] * fe + h18_arr[1745:1790] * (1.0 - fe)
    out[1790:] = h18_arr[1790:]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)), y_l2_new


# ==============================================================================
# SHOT 1 (0.0 .. 21.5s): COLD-OPEN 8 kV FLASH -> CURSOR TOGGLE -> 2.2x LOUPE!
# ==============================================================================
def render_shot1_hook(lt, dur, p):
    # 0.0..2.6s: Cold-Open 8 kV plasma flash RIGHT ON FRAME 0!
    # 2.6..7.2s: Calm [VISIBLE MACRO (0 DRC!)] while cursor moves to [8 kV STRIKE] button!
    # 7.2..7.7s: Cursor CLICKS [8 kV STRIKE + H-FIELD]!
    # 7.7..21.5s: Live flickering 8 kV arc + 2.2x optical loupe gliding: Tip -> T-Stub -> PHY Pin!
    if lt < 2.6:
        arc_a = 0.90 + 0.10 * math.sin(lt * 34.0)
        mode_arc = True
    elif lt < 7.3:
        arc_a = max(0.0, 1.0 - (lt - 2.6) / 0.45)
        mode_arc = False
    else:
        arc_a = clamp(ease_out((lt - 7.3) / 0.5) * (0.88 + 0.12 * math.sin(lt * 26.0)))
        mode_arc = True

    base = Image.blend(p["s1_macro"], p["s1_arc"], arc_a)
    frame = ken_burns(base, 1.00, 1.045, clamp(lt / dur), dx=6.0, dy=-4.0)
    raw_for_loupe = frame.copy()
    frame = apply_scrim(frame, top_h=275, bot_h=470, top_a=215, bot_a=232)

    # Interactive 2.2x optical loupe during 9.0..20.5s sweeping across 3 real physical failure sites!
    if 8.8 <= lt <= 20.8:
        if lt < 13.0:
            u = ease_io((lt - 8.8) / 3.8)
            tgt = (lerp(420, 602, u), lerp(760, 1205, u))
            lbl = "2.2x: 8 kV ARC -> T-STUB"
            rc = ELECTRIC if u < 0.45 else CRIMSON
        elif lt < 16.8:
            u = ease_io((lt - 13.0) / 3.5)
            tgt = (lerp(602, 860, u), lerp(1205, 1020, u))
            lbl = "2.2x: 7.47 nH -> 292.3 V!"
            rc = CRIMSON
        else:
            tgt = (860, 1020)
            lbl = "2.2x: PHY GATE BLAST!"
            rc = CRIMSON
        draw_optical_loupe(frame, raw_for_loupe, tgt, (218, 1215), radius=136, zoom=2.2, rim_col=rc, label=lbl)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Header
    col_h = CRIMSON if mode_arc else CYAN
    d.text((40, 118), "5V TVS ON SCHEMATIC.", font=F("bold", 46), fill=WHITE + (255,))
    d.text((40, 170), "292 VOLTS AT THE PHY!" if mode_arc else "0 DRC ERRORS... UNTIL 8 kV!", font=F("bold", 46), fill=col_h + (255,))

    # Interactive Mode Toggle Buttons (y = 248..304)
    b1 = [40, 244, 498, 302]
    b2 = [516, 244, W - 40, 302]
    draw_card(d, b1, border=CYAN if not mode_arc else (52, 70, 96), fill=(16, 38, 56, 246) if not mode_arc else (10, 15, 26, 232), radius=14, width=3 if not mode_arc else 1)
    d.text((64, 261), "VISIBLE MACRO (0 DRC!)", font=F("mono", 20), fill=(WHITE if not mode_arc else DIM) + (255,))
    draw_card(d, b2, border=CRIMSON if mode_arc else (52, 70, 96), fill=(48, 14, 24, 248) if mode_arc else (10, 15, 26, 232), radius=14, width=3 if mode_arc else 1)
    d.text((544, 261), "8 kV STRIKE + H-FIELD!", font=F("mono", 20), fill=(CRIMSON if mode_arc else SLATE) + (255,))

    # Cold-Open Flash Banner on 0..2.6s!
    if lt < 2.6:
        draw_pill(d, 40, 336, "COLD OPEN · IEC 61000-4-2 +8 kV CONTACT STRIKE!", CRIMSON, bg=(42, 10, 18), size=20)

    # Bottom Live 40 GHz Alert Scorecard (y = 1438..1738) — above global captions!
    draw_kpi_strip(
        d, 1456,
        [
            ("ESD SLEW dI/dt", "37.5 A/ns", "30 A in 0.8 ns!", ELECTRIC if mode_arc else CYAN),
            ("10mm T-STUB L", "7.47 nH", "STUB + VIA + SOT-23", AMBER),
            ("REAL PHY PEAK", "292.3 V" if mode_arc else "12 V*", "MAX 25 V (11.7x!)" if mode_arc else "*DATASHEET LIE", CRIMSON if mode_arc else EMERALD),
        ],
        h=106,
    )

    # Live Cursor gliding to [8 kV STRIKE] button and clicking at lt=7.3s!
    if 3.2 <= lt <= 10.5:
        u_m = ease_io((lt - 3.2) / 3.8)
        cx = lerp(240, 748, u_m)
        cy = lerp(1280, 274, u_m)
        click = max(0.0, 1.0 - abs(lt - 7.3) / 0.45) if 7.2 <= lt <= 7.85 else 0.0
        draw_cursor(d, cx, cy, click_pulse=click, accent=CRIMSON)

    frame.paste(ov, (0, 0), ov)
    return frame


# ==============================================================================
# SHOT 2 (21.5 .. 64.5s): REAL BENCH SPLIT — LIVE STUB SLIDER + 40 GHz SCOPE!
# ==============================================================================
def render_shot2_bench_split(lt, dur, p):
    # Cursor grabs STUB LENGTH slider & drags 10.0 mm -> 3.0 mm -> 0.0 mm!
    #   0..18s:  holds at 10.0 mm (explaining 37.5 A/ns & 7.47 nH -> 292.3 V)
    #   18..29s: drags 10.0 mm -> 3.0 mm
    #   29..39s: drags 3.0 mm -> 0.0 mm (plate morphs 100% into zero-stub Flow-Thru DFN!)
    #   39..43s: holds at 0.0 mm (22.1 V PASS!)
    if lt < 18.0:
        stub_mm = 10.0
        dragging = False
    elif lt < 29.0:
        stub_mm = lerp(10.0, 3.0, ease_io((lt - 18.0) / 11.0))
        dragging = True
    elif lt < 39.0:
        stub_mm = lerp(3.0, 0.0, ease_io((lt - 29.0) / 10.0))
        dragging = True
    else:
        stub_mm = 0.0
        dragging = False

    # Exact physics from stub_mm!
    flow_u = clamp(1.0 - stub_mm / 10.0)
    # Smoothly morph real ENIG 100x plate as stub shrinks!
    l_stub = 0.582 * stub_mm
    l_via = lerp(1.20, 0.12, flow_u ** 1.6)
    l_pkg = lerp(0.45, 0.15, flow_u ** 1.6)
    l_tot = l_stub + l_via + l_pkg
    v_ld = l_tot * 37.5
    v_pk = 12.0 + v_ld
    col = CRIMSON if v_pk > 100 else (AMBER if v_pk > 25 else EMERALD)

    # Top half (y = 0..1035): Real 100x ENIG plate centered tightly on trace & T-stub!
    morph = Image.blend(p["s2_tstub"], p["s4_flow"], ease_io((flow_u - 0.15) / 0.85))
    # Crop vertically so the horizontal gold trace (y=714) sits at y=580 inside top half!
    crop_top = morph.crop((0, 140, W, 1180))  # 1040 px tall
    frame = Image.new("RGB", (W, H), DARK_BG)
    frame.paste(crop_top, (0, 0))
    frame = apply_scrim(frame, top_h=240, bot_h=0, top_a=210, bot_a=0)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    d.text((40, 116), "V = L * (dI / dt) · 37.5 A/ns", font=F("bold", 42), fill=WHITE + (255,))
    d.text((40, 166), f"STUB = {stub_mm:.1f} mm  ->  L = {l_tot:.2f} nH  ->  {v_pk:.1f} V!", font=F("mono", 25), fill=col + (255,))

    # Live current particles racing along horizontal trace (y_frame = 714 - 140 = 574)
    y_tr = 574
    for k in range(6):
        u_p = (lt * 0.95 + k * 0.167) % 1.0
        px = int(lerp(30, W - 30, u_p))
        pc = ELECTRIC if px < 540 else col
        d.ellipse([px - 9, y_tr - 9, px + 9, y_tr + 9], fill=pc + (245,), outline=WHITE + (255,), width=2)

    # Pulsing inductive magnetic flux rings choking the vertical T-stub while stub_mm > 0.5!
    if stub_mm > 0.5:
        for k in range(3):
            ry = 655 + k * 105
            phase_r = (lt * 1.6 + k * 0.33) % 1.0
            pr = int((26 + 24 * phase_r) * (0.4 + 0.6 * (stub_mm / 10.0)))
            al = int(235 * (1.0 - phase_r) * clamp(stub_mm / 3.0))
            d.ellipse([540 - pr, ry - pr // 2, 540 + pr, ry + pr // 2], outline=CRIMSON + (al,), width=3)
        draw_pill(d, 616, 700, f"T-STUB: {stub_mm:.1f} mm = {l_stub:.2f} nH!", CRIMSON, bg=(30, 10, 18), size=19)
    else:
        draw_pill(d, 598, 700, "ZERO-STUB FLOW-THRU: 0.27 nH!", EMERALD, bg=(10, 30, 22), size=19)

    draw_scalebar(d, 44, 985, um_label="100x ENIG · 2 mm", px_len=148)

    # Divider line between real microscope & live bench instruments
    d.line([(0, 1038), (W, 1038)], fill=col + (255,), width=4)

    # Interactive STUB LENGTH Slider (y = 1052..1130)
    hx, hy = draw_slider(
        d, 40, 1052, W - 40, stub_mm / 10.0,
        "INTERACTIVE STUB LENGTH (DRAG 10.0 -> 0.0 mm)",
        f"{stub_mm:.1f} mm", col=col, dragging=dragging,
    )

    # Live 40 GHz Oscilloscope (y = 1144..1480)
    draw_esd_scope(
        d, [40, 1144, W - 40, 1480], v_ld, col,
        title="REAL-TIME 40 GHz SCOPE · V_PHY(t) AT IC PIN",
        show_ghost=True, sweep_u=1.0, phase=lt,
    )

    # 3 Live KPI Counters (y = 1496..1592) — leaves clean space for global captions below 1615!
    draw_kpi_strip(
        d, 1496,
        [
            ("TOTAL L_CLAMP", f"{l_tot:.2f} nH", f"STUB {l_stub:.2f} + VIA {l_via:.2f}", col),
            ("L * dI/dt SPIKE", f"+{v_ld:.1f} V", "@ 37.5 A/ns (8 kV)", col),
            ("PHY PIN PEAK", f"{v_pk:.1f} V", "PASS <= 25 V" if v_pk <= 25 else f"{v_pk/25.0:.1f}x OVER MAX!", EMERALD if v_pk <= 25 else col),
        ],
        h=96,
    )

    # Live cursor gliding to slider handle at lt=15..18s, grabbing & dragging it all the way to 0 mm!
    if 14.5 <= lt <= 41.5:
        if lt < 18.0:
            u = ease_io((lt - 14.5) / 3.5)
            cx, cy = lerp(820, hx, u), lerp(1360, hy, u)
            ck = 0.0
        elif lt < 39.2:
            cx, cy = hx, hy
            ck = max(0.0, 1.0 - (lt - 18.0) / 0.4) if lt < 18.5 else 0.0
        else:
            u = ease_io((lt - 39.2) / 2.0)
            cx, cy = lerp(hx, 340, u), lerp(hy, 1340, u)
            ck = 0.0
        draw_cursor(d, cx, cy, click_pulse=ck, accent=col)

    frame.paste(ov, (0, 0), ov)
    return frame


# ==============================================================================
# SHOT 3 (64.5 .. 94.0s): 400x IPC-TM-650 LIVE MOVING L2 GND CROSS-SECTION!
# ==============================================================================
def render_shot3_xsec(lt, dur, p):
    # 0..10s:  holds at H = 18.0 mil (thick prepreg, wide H-field loops, 0.582 nH/mm, 102.58 Ohm)
    # 10..23s: cursor physically drags H from 18.0 -> 5.0 mil -> real L2 copper plane glides UP!
    # 23..29.5s: holds at H = 5.0 mil (0.290 nH/mm -50%, 48.50 Ohm PASS!)
    if lt < 10.0:
        h_mil = 18.0
        dragging = False
    elif lt < 23.0:
        h_mil = lerp(18.0, 5.0, ease_io((lt - 10.0) / 13.0))
        dragging = True
    else:
        h_mil = 5.0
        dragging = False

    u = clamp((18.0 - h_mil) / 13.0)
    l_mm = lerp(0.582, 0.290, u)
    z0 = lerp(102.58, 48.50, u)
    col = lerp_rgb(CRIMSON, EMERALD, u)

    frame, y_l2 = render_moving_xsec_plate(p["s2b_h18_arr"], h_mil)
    frame = apply_scrim(frame, top_h=275, bot_h=595, top_a=216, bot_a=238)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    d.text((40, 118), "400x IPC-TM-650 SLICE:", font=F("bold", 44), fill=WHITE + (255,))
    d.text((40, 170), f"L2 GND H = {h_mil:.1f} mil  ->  {l_mm:.3f} nH/mm!", font=F("bold", 40), fill=col + (255,))

    # Physical magnetic H-field loops between trace (y=755) & moving L2 GND (y_l2) — visibly compressing!
    y_tr_mid = 768
    gap_px = max(60, y_l2 - y_tr_mid)
    cy_f = (y_tr_mid + y_l2) // 2
    for k in range(3):
        rx = int((160 + k * 95) * lerp(1.15, 0.68, u))
        ry = int((gap_px * 0.44) * (0.52 + k * 0.22))
        pulse = 0.65 + 0.35 * math.sin(lt * 6.0 - k * 1.1)
        al = int(225 * pulse)
        d.ellipse([540 - rx, cy_f - ry, 540 + rx, cy_f + ry], outline=col + (al,), width=3)

    # Dynamic vertical caliper arrow tracking exact distance from trace bottom to moving L2 plane!
    d.line([(830, 782), (830, y_l2)], fill=GOLD + (255,), width=4)
    d.line([(812, 782), (848, 782)], fill=GOLD + (255,), width=3)
    d.line([(812, y_l2), (848, y_l2)], fill=GOLD + (255,), width=3)
    draw_pill(d, 856, (782 + y_l2) // 2 - 20, f"H={h_mil:.1f}m", GOLD, bg=(22, 18, 10), size=20)
    draw_pill(d, 44, y_l2 + 18, "L2 SOLID GND IMAGE RETURN PLANE", EMERALD if u > 0.6 else AMBER, bg=(12, 20, 30), size=18)
    draw_scalebar(d, 44, 620, um_label="400x · 100 um", px_len=140)

    # Interactive H Slider (y = 1384..1462)
    hx, hy = draw_slider(
        d, 40, 1384, W - 40, (h_mil - 5.0) / 13.0,
        "L1-TO-L2 DIELECTRIC HEIGHT H (DRAG 18 -> 5 mil)",
        f"{h_mil:.1f} mil", col=col, dragging=dragging,
    )

    draw_kpi_strip(
        d, 1482,
        [
            ("TRACE L / mm", f"{l_mm:.3f} nH", f"{l_mm * 25.4:.2f} nH/in (-50%!)" if u > 0.7 else f"{l_mm * 25.4:.2f} nH/in", col),
            ("IMPEDANCE Z0", f"{z0:.2f} R", "TARGET 50R (-3% OK)" if u > 0.7 else "+105% MISMATCH!", EMERALD if u > 0.7 else col),
            ("IMAGE CANCEL", f"{int(lerp(18, 76, u))}%", "H-FIELD CONFINED!" if u > 0.7 else "WIDE EMI LOOP!", CYAN),
        ],
        h=102,
    )

    if 7.5 <= lt <= 25.5:
        if lt < 10.0:
            uu = ease_io((lt - 7.5) / 2.5)
            cx, cy = lerp(700, hx, uu), lerp(1100, hy, uu)
            ck = 0.0
        elif lt < 23.2:
            cx, cy = hx, hy
            ck = max(0.0, 1.0 - (lt - 10.0) / 0.4) if lt < 10.5 else 0.0
        else:
            uu = ease_io((lt - 23.2) / 2.0)
            cx, cy = lerp(hx, 320, uu), lerp(hy, 1180, uu)
            ck = 0.0
        draw_cursor(d, cx, cy, click_pulse=ck, accent=col)

    frame.paste(ov, (0, 0), ov)
    return frame


# ==============================================================================
# SHOT 4 (94.0 .. 135.5s): 3-TAB FORENSIC INSPECTOR + TURRET + 2.2x LOUPE!
# ==============================================================================
def render_shot4_traps(lt, dur, p):
    # Synced to vo_03_traps.wav (39.67s @ 94.7s):
    #   0.0..14.5s -> Tab 0: 50x EMC H-PROBE (TVS behind IC!)
    #  14.5..28.5s -> Tab 1: 200x VIA SLICE (Single 62m GND Via = 1.2 nH -> +45 V!)
    #  28.5..41.5s -> Tab 2: 5000x PHY SEM (Molten Crater + 15 pF vs 0.3 pF Eye!)
    if lt < 14.5:
        tab = 0
        t_in = lt
        plate = p["s3a_hprobe"]
        turret = "50x EMC H-PROBE"
        col = AMBER
        tgt = (lerp(485, 620, ease_io(t_in / 11.0)), lerp(920, 1080, ease_io(t_in / 11.0)))
        l_pos = (858, 725)
        l_lbl = "2.2x: 30A EMI RADIATION"
    elif lt < 28.5:
        tab = 1
        t_in = lt - 14.5
        plate = p["s3b_via"]
        turret = "200x IPC-TM-650 VIA"
        col = CORAL
        tgt = (540, lerp(610, 1180, ease_io(t_in / 11.0)))
        l_pos = (852, 745)
        l_lbl = "2.2x: 62m BARREL = 1.2 nH"
    else:
        tab = 2
        t_in = lt - 28.5
        plate = p["s3_sem"]
        turret = "5000x DECAPPED SEM"
        col = VIOLET
        tgt = (518, 955)
        l_pos = (852, 745)
        l_lbl = "2.2x: MOLTEN Si/Al OXIDE"

    frame = ken_burns(plate, 1.00, 1.055, clamp(t_in / 13.0), dx=4.0, dy=-4.0)
    raw_src = frame.copy()
    frame = apply_scrim(frame, top_h=290, bot_h=605, top_a=216, bot_a=240)

    # Live 2.2x Optical Microscope Loupe on EVERY tab!
    draw_optical_loupe(frame, raw_src, tgt, l_pos, radius=134, zoom=2.2, rim_col=col, label=l_lbl)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    d.text((40, 116), "3 FORENSIC ESD TRAPS", font=F("bold", 45), fill=WHITE + (255,))
    draw_pill(d, 40, 174, f"OBJECTIVE TURRET: {turret}", col, bg=(22, 16, 30), size=19)

    # 3 Interactive Forensic Tabs (y = 232..288)
    tab_defs = [("1: 50x H-PROBE", AMBER), ("2: 200x GND VIA", CORAL), ("3: 5000x SEM", VIOLET)]
    tw = 322
    tab_centers = []
    for i, (tl, tc) in enumerate(tab_defs):
        x0 = 40 + i * (tw + 17)
        act = (i == tab)
        bg = (tc[0] // 5 + 16, tc[1] // 5 + 16, tc[2] // 5 + 20, 248) if act else (11, 17, 28, 232)
        draw_card(d, [x0, 232, x0 + tw, 288], border=tc if act else (52, 68, 96), fill=bg, radius=12, width=3 if act else 1)
        d.text((x0 + 20, 249), tl, font=F("mono", 19), fill=(WHITE if act else DIM) + (255,))
        tab_centers.append((x0 + tw // 2, 260))

    # Bottom Forensic Evidence Card (y = 1296..1598) — above global captions!
    bx0, by0, bx1, by1 = 40, 1296, W - 40, 1598
    draw_card(d, [bx0, by0, bx1, by1], border=col, fill=(9, 14, 25, 246), radius=18, width=3)

    if tab == 0:
        d.text((bx0 + 22, by0 + 18), "TRAP #1 · TVS BEHIND IC (30 A CROSSES BOARD!)", font=F("bold", 26), fill=AMBER + (255,))
        d.text((bx0 + 22, by0 + 54), "FIELD SYMPTOM: Random MCU resets & crystal glitch on 4 kV strike", font=F("mono", 17), fill=CORAL + (255,))
        d.text((bx0 + 22, by0 + 96), "BAD:  [USB-C] ===== 50 mm RADIATOR =====> [PHY] -- [TVS]", font=F("mono", 20), fill=CRIMSON + (255,))
        d.text((bx0 + 22, by0 + 138), "FIX:  [USB-C] -> [TVS FIRST] -> [22-33R] -> [PHY IC]", font=F("mono", 20), fill=EMERALD + (255,))
        # Mini live EMI bar
        d.text((bx0 + 22, by0 + 190), "NEAR-FIELD COUPLING INTO ADJACENT 24 MHz CLOCK:", font=F("mono", 17), fill=SLATE + (255,))
        d.rounded_rectangle([bx0 + 22, by0 + 222, bx1 - 22, by0 + 266], radius=8, fill=(22, 30, 48, 255))
        bw = int((bx1 - bx0 - 44) * (0.78 + 0.14 * math.sin(lt * 11.0)))
        d.rounded_rectangle([bx0 + 22, by0 + 222, bx0 + 22 + bw, by0 + 266], radius=8, fill=CRIMSON + (245,))
        d.text((bx0 + 38, by0 + 233), "+22.4 dB H-FIELD SPIKE (FAIL!)", font=F("mono", 19), fill=WHITE + (255,))

    elif tab == 1:
        d.text((bx0 + 22, by0 + 18), "TRAP #2 · ONE LONELY 62 mil GND VIA (+45 V!)", font=F("bold", 26), fill=CORAL + (255,))
        d.text((bx0 + 22, by0 + 54), "FIELD SYMPTOM: 0 mm signal stub STILL blows PHY @ 8 kV!", font=F("mono", 17), fill=AMBER + (255,))
        rows = [
            ("1 VIA TO BOTTOM (62 mil)", 1.20, "1.20 nH -> +45.0 V FAIL!", CRIMSON),
            ("2x VIAS TO L2 (5 mil)",    0.18, "0.18 nH -> +6.8 V GOOD",  CYAN),
            ("4x STITCHED VIAS (5 mil)", 0.12, "0.12 nH -> +4.5 V PASS!", EMERALD),
        ]
        yy = by0 + 96
        for lbl, val, rt, rc in rows:
            d.text((bx0 + 22, yy), lbl, font=F("mono", 18), fill=WHITE + (255,))
            d.text((bx1 - 338, yy), rt, font=F("mono", 18), fill=rc + (255,))
            d.rounded_rectangle([bx0 + 22, yy + 26, bx1 - 22, yy + 52], radius=7, fill=(22, 30, 46, 255))
            fw = max(16, int((bx1 - bx0 - 44) * (val / 1.25) * ease_out(t_in / 1.6)))
            d.rounded_rectangle([bx0 + 22, yy + 26, bx0 + 22 + fw, yy + 52], radius=7, fill=rc + (245,))
            yy += 66

    else:
        d.text((bx0 + 22, by0 + 18), "TRAP #3 · 15 pF TVS KILLS 5 Gbps USB EYE!", font=F("bold", 26), fill=VIOLET + (255,))
        d.text((bx0 + 22, by0 + 54), "FIELD SYMPTOM: Board passes ESD, fails USB 3.0 eye compliance!", font=F("mono", 17), fill=CORAL + (255,))
        # Side-by-side live 5 Gbps Eye Inset: 15 pF SHUT vs 0.3 pF OPEN!
        for k_e, (ex0, ex1, e_col, title_e, open_f) in enumerate([
            (bx0 + 22, bx0 + 482, CRIMSON, "15 pF TVS (f_3dB=212 MHz) · SHUT!", 0.12),
            (bx0 + 506, bx1 - 22, EMERALD, "0.3 pF DFN (10.6 GHz) · WIDE OPEN!", 0.84),
        ]):
            ey0, ey1 = by0 + 94, by1 - 22
            d.rounded_rectangle([ex0, ey0, ex1, ey1], radius=12, fill=(6, 10, 18, 255), outline=e_col + (225,), width=2)
            d.text((ex0 + 12, ey0 + 10), title_e, font=F("mono", 15), fill=e_col + (255,))
            mid_y = (ey0 + 36 + ey1 - 12) // 2
            amp = int(((ey1 - ey0 - 52) * 0.44) * open_f)
            # Draw crisp superimposed eye traces
            for sgn in (-1, 1):
                for j in range(3):
                    pts = []
                    for i in range(48):
                        u = i / 47.0
                        x = lerp(ex0 + 16, ex1 - 16, u)
                        env = math.sin(math.pi * u) ** 1.3
                        jit = (j - 1) * (10 if open_f < 0.3 else 3)
                        y = mid_y + sgn * amp * env + jit * math.sin(lt * 7.0 + u * 6.0)
                        pts.append((x, y))
                    d.line(pts, fill=e_col + (185 if j == 1 else 90,), width=3 if j == 1 else 1)

    # Live Cursor clicking Tab 2 @ lt=14.5s & Tab 3 @ lt=28.5s!
    if 12.6 <= lt <= 16.0:
        u = ease_io((lt - 12.6) / 1.8)
        cx = lerp(tab_centers[0][0], tab_centers[1][0], u)
        cy = lerp(340, tab_centers[1][1], u)
        ck = max(0.0, 1.0 - abs(lt - 14.5) / 0.42)
        draw_cursor(d, cx, cy, click_pulse=ck, accent=CORAL)
    elif 26.6 <= lt <= 30.0:
        u = ease_io((lt - 26.6) / 1.8)
        cx = lerp(tab_centers[1][0], tab_centers[2][0], u)
        cy = lerp(340, tab_centers[2][1], u)
        ck = max(0.0, 1.0 - abs(lt - 28.5) / 0.42)
        draw_cursor(d, cx, cy, click_pulse=ck, accent=VIOLET)

    frame.paste(ov, (0, 0), ov)
    return frame


# ==============================================================================
# SHOT 5 (135.5 .. 176.5s): 3-STEP REAL-HARDWARE ECO WORKBENCH (0% 2D CARTOONS!)
# ==============================================================================
def render_shot5_eco(lt, dur, p):
    # Synced to vo_04_fix.wav (starts @ 136.2s):
    #   0.0..13.5s -> Stage 1 (ECO #1: W=9m on H=18m TRAP! 268.2 V STILL FAIL — live 100x T-stub plate!)
    #  13.5..27.5s -> Stage 2 (ECO #2: H=5m L2 GND + 3mm stub! 70.9 V WARN — live 400x H=5m plate!)
    #  27.5..41.0s -> Stage 3 (REV B: 0mm Flow-Thru DFN + 4 GND vias! 22.1 V PASS — live 100x DFN plate!)
    cuts = [0.0, 13.5, 27.5, 41.0]
    if lt < 13.5:
        s_idx, prev = 1, 0
        tr = ease_io(lt / 1.5)
    elif lt < 27.5:
        s_idx, prev = 2, 1
        tr = ease_io((lt - 13.5) / 1.4)
    else:
        s_idx, prev = 3, 2
        tr = ease_io((lt - 27.5) / 1.4)

    sp, sc = ECO_STAGES[prev], ECO_STAGES[s_idx]
    z0_n = lerp(sp["z0"], sc["z0"], tr)
    lt_n = lerp(sp["l_tot"], sc["l_tot"], tr)
    vl_n = lerp(sp["v_ld"], sc["v_ld"], tr)
    vp_n = lerp(sp["v_pk"], sc["v_pk"], tr)
    acc = lerp_rgb(sp["col"], sc["col"], tr)

    # Top half (y = 0..1040): REAL HARDWARE PLATE corresponding to the clicked ECO step!
    plate = p[sc["plate"]]
    # Center crop nicely around hardware focal region!
    y_off = 140 if sc["plate"] in ("s2_tstub", "s4_flow") else 260
    top_hw = plate.crop((0, y_off, W, y_off + 1040))
    frame = Image.new("RGB", (W, H), DARK_BG)
    frame.paste(top_hw, (0, 0))
    raw_hw = frame.copy()
    frame = apply_scrim(frame, top_h=270, bot_h=0, top_a=215, bot_a=0)

    # Live 2.2x optical loupe highlighting the exact physical feature modified in this ECO!
    if s_idx == 1:
        draw_optical_loupe(frame, raw_hw, (540, 680), (860, 740), radius=122, zoom=2.2, rim_col=AMBER, label="2.2x: STILL 10mm STUB!")
    elif s_idx == 2:
        draw_optical_loupe(frame, raw_hw, (540, 635), (860, 740), radius=122, zoom=2.2, rim_col=CYAN, label="2.2x: H=5m L2 SHIELD!")
    else:
        draw_optical_loupe(frame, raw_hw, (612, 650), (860, 740), radius=122, zoom=2.2, rim_col=EMERALD, label="2.2x: DFN + GOLD VIAS")

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    d.text((40, 114), "LIVE 3-STEP ECO BENCH:", font=F("bold", 42), fill=WHITE + (255,))
    d.text((40, 164), f"{sc['tag']}  ·  PEAK = {vp_n:.1f} V!", font=F("bold", 40), fill=acc + (255,))

    # 3 Interactive ECO Buttons (y = 228..294) clicked live by cursor!
    btn_centers = []
    bw = 322
    for idx_b, st_i in enumerate([1, 2, 3]):
        st = ECO_STAGES[st_i]
        x0 = 40 + idx_b * (bw + 17)
        act = (st_i == s_idx)
        done = (st_i < s_idx)
        c = st["col"]
        bg = (c[0] // 5 + 16, c[1] // 5 + 16, c[2] // 5 + 20, 248) if act else (11, 17, 28, 234)
        draw_card(d, [x0, 228, x0 + bw, 296], border=c if (act or done) else (52, 68, 96), fill=bg, radius=12, width=3 if act else 1)
        d.text((x0 + 16, 238), st["btn"], font=F("mono", 18), fill=(c if (act or done) else DIM) + (255,))
        d.text((x0 + 16, 265), f"L={st['l_tot']:.2f}nH -> {st['v_pk']:.0f}V", font=F("mono", 17), fill=(WHITE if act else SLATE) + (255,))
        btn_centers.append((x0 + bw // 2, 262))

    # Verdict Pill over bottom-left of real plate
    draw_pill(d, 40, 968, sc["verdict"], acc, bg=(12, 18, 30), size=19)
    d.line([(0, 1038), (W, 1038)], fill=acc + (255,), width=4)

    # Bottom Live Morphing 40 GHz Scope (y = 1054..1474)
    draw_esd_scope(
        d, [40, 1054, W - 40, 1474], vl_n, acc,
        title=f"CASE-10 SCOPE · {sc['part']}",
        show_ghost=True, sweep_u=1.0, phase=lt,
    )

    # 3 Big Verified KPI Tiles (y = 1490..1590)
    draw_kpi_strip(
        d, 1490,
        [
            ("IMPEDANCE Z0", f"{z0_n:.2f} R", f"50R TARGET ({sc['z_err']})", acc),
            ("TOTAL L_CLAMP", f"{lt_n:.2f} nH", f"{7.47 / max(0.1, lt_n):.1f}x LOWER L", GOLD),
            ("PHY PEAK V", f"{vp_n:.1f} V", f"{292.3 / max(1.0, vp_n):.1f}x DROP vs REV A", EMERALD if vp_n <= 25 else acc),
        ],
        h=98,
    )

    # Live Cursor clicking ECO #1 (@ 0.8s), ECO #2 (@ 13.5s), REV B (@ 27.5s)!
    if lt < 2.6:
        u = ease_io(lt / 0.8)
        draw_cursor(d, lerp(200, btn_centers[0][0], u), lerp(520, btn_centers[0][1], u), click_pulse=max(0.0, 1.0 - abs(lt - 0.85) / 0.4), accent=AMBER)
    elif 11.7 <= lt <= 15.2:
        u = ease_io((lt - 11.7) / 1.7)
        draw_cursor(d, lerp(btn_centers[0][0], btn_centers[1][0], u), lerp(320, btn_centers[1][1], u), click_pulse=max(0.0, 1.0 - abs(lt - 13.5) / 0.42), accent=CYAN)
    elif 25.7 <= lt <= 29.4:
        u = ease_io((lt - 25.7) / 1.7)
        draw_cursor(d, lerp(btn_centers[1][0], btn_centers[2][0], u), lerp(320, btn_centers[2][1], u), click_pulse=max(0.0, 1.0 - abs(lt - 27.5) / 0.42), accent=EMERALD)

    frame.paste(ov, (0, 0), ov)
    return frame


# ==============================================================================
# SHOT 6 (176.5 .. 193.5s): PIXEL-LOCKED 100x SPLIT-CALIPER + LIVE CURSOR + LOUPE
# ==============================================================================
def render_shot6_caliper(lt, dur, p):
    frac = clamp(lt / max(0.01, dur))
    # Cursor grabs golden < SLIDE > knob & sweeps 0.50 -> 0.22 -> 0.78 -> 0.44!
    if frac < 0.28:
        su = lerp(0.50, 0.22, ease_io(frac / 0.28))
    elif frac < 0.66:
        su = lerp(0.22, 0.78, ease_io((frac - 0.28) / 0.38))
    elif frac < 0.88:
        su = lerp(0.78, 0.44, ease_io((frac - 0.66) / 0.22))
    else:
        su = 0.44
    sx = int(round(W * su))

    frame = p["s4_flow"].copy()
    if sx > 0:
        frame.paste(p["s2_tstub"].crop((0, 0, sx, H)), (0, 0))
    raw_cmp = frame.copy()
    frame = apply_scrim(frame, top_h=275, bot_h=555, top_a=210, bot_a=236)

    # In final 35% of shot, pop 2.2x optical loupe onto the 4 gleaming gold vias + DFN!
    if frac > 0.68:
        draw_optical_loupe(frame, p["s4_flow"], (540, 714), (848, 1085), radius=132, zoom=2.2, rim_col=EMERALD, label="2.2x: 0mm DFN + 4 VIAS")

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    d.text((40, 118), "100x SPLIT-CALIPER PROOF:", font=F("bold", 43), fill=WHITE + (255,))
    d.text((40, 170), "292.3 V  ->  22.1 V (-13.2x!)", font=F("bold", 44), fill=EMERALD + (255,))

    # Golden caliper divider + < SLIDE > handle
    d.line([(sx, 315), (sx, 1280)], fill=GOLD + (255,), width=5)
    draw_pill(d, sx - 64, 692, "< SLIDE >", GOLD, bg=(14, 20, 34), size=19, px=12, py=6)

    draw_pill(d, 40, 336, "LEFT: 10 mm T-STUB (292.3 V)", CRIMSON, bg=(30, 10, 18), size=18)
    draw_pill(d, W - 442, 336, "RIGHT: 0 mm FLOW-THRU (22.1 V)", EMERALD, bg=(10, 28, 20), size=18)

    # Side-by-side compact scorecard (y = 1300..1590)
    mid = W // 2
    draw_card(d, [40, 1300, mid - 10, 1590], border=CRIMSON, fill=(24, 11, 18, 246), radius=16, width=3)
    d.text((62, 1318), "REV A · 10 mm T-STUB", font=F("bold", 24), fill=CRIMSON + (255,))
    for i, ln in enumerate(["W=6m, H=18m -> Z0 102.6 R", "L_tot = 7.47 nH (+280.3 V)", "PHY Peak = 292.3 V (DEAD!)"]):
        d.text((62, 1364 + i * 56), ln, font=F("mono", 19), fill=WHITE + (255,))

    draw_card(d, [mid + 10, 1300, W - 40, 1590], border=EMERALD, fill=(10, 26, 20, 246), radius=16, width=3)
    d.text((mid + 32, 1318), "REV B · 0 mm FLOW-THRU", font=F("bold", 24), fill=EMERALD + (255,))
    for i, ln in enumerate(["W=9m, H=5m -> Z0 48.5 R OK", "L_tot = 0.27 nH (-27.7x!)", "PHY Peak = 22.1 V (PASS!)"]):
        d.text((mid + 32, 1364 + i * 56), ln, font=F("mono", 19), fill=WHITE + (255,))

    # Live cursor physically dragging < SLIDE > handle!
    if frac < 0.90:
        draw_cursor(d, sx + 12, 712, click_pulse=max(0.0, 1.0 - lt / 0.5) if lt < 0.6 else 0.0, accent=GOLD)

    frame.paste(ov, (0, 0), ov)
    return frame


# ==============================================================================
# SHOT 7 (193.5 .. 212.0s): BOOKMARK CHEATSHEET TABLE + CASE-10 CTA
# ==============================================================================
CHEAT_ROWS = [
    ("TVS T-STUB LENGTH", "0.0 mm (Flow-Thru)", "> 2 mm (> 50 V spike)"),
    ("PLACEMENT ORDER",   "Port -> TVS -> R -> IC", "TVS behind PHY IC"),
    ("L2 GND HEIGHT H",   "<= 5 mil (0.29 nH/mm)", ">= 18 mil (0.58 nH/mm)"),
    ("TVS GND VIAS",      "2-4x Adjacent (0.12 nH)", "1 Long Via (1.20 nH)"),
    ("HIGH-SPEED C_TVS",  "<= 0.5 pF (DFN Array)",  ">= 3-15 pF (Eye Shut)"),
]


def render_shot7_cheatsheet(lt, dur, p):
    frac = clamp(lt / max(0.01, dur))
    frame = ken_burns(p["s5_hero"], 1.00, 1.06, frac, dx=-6.0, dy=-8.0)
    frame = apply_scrim(frame, top_h=300, bot_h=1090, top_a=216, bot_a=236)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    d.text((40, 118), "EMC SURVIVAL CHEATSHEET", font=F("bold", 45), fill=WHITE + (255,))
    d.text((40, 172), "SCREENSHOT & SAVE BEFORE EMC LAB!", font=F("bold", 34), fill=GOLD + (255,))

    # Compact high-contrast Bookmark Table (y = 780..1410)
    tx0, ty0, tx1, ty1 = 40, 770, W - 40, 1410
    draw_card(d, [tx0, ty0, tx1, ty1], border=GOLD, fill=(9, 14, 24, 248), radius=20, width=3)
    # Column header band
    d.rounded_rectangle([tx0 + 14, ty0 + 14, tx1 - 14, ty0 + 70], radius=10, fill=(20, 30, 50, 255))
    d.text((tx0 + 26, ty0 + 30), "PARAMETER", font=F("mono", 18), fill=CYAN + (255,))
    d.text((tx0 + 322, ty0 + 30), "SAFE TARGET", font=F("mono", 18), fill=EMERALD + (255,))
    d.text((tx0 + 654, ty0 + 30), "DANGER ZONE", font=F("mono", 18), fill=CRIMSON + (255,))

    ry = ty0 + 86
    for idx, (param, safe, danger) in enumerate(CHEAT_ROWS):
        vis = ease_out((lt - idx * 1.4) / 0.7)
        if vis <= 0.01:
            continue
        sx = int((1.0 - vis) * 44)
        bg = (14, 22, 36, 244) if idx % 2 == 0 else (11, 17, 29, 244)
        d.rounded_rectangle([tx0 + 14 + sx, ry, tx1 - 14 + sx, ry + 92], radius=10, fill=bg, outline=(42, 58, 86, 180), width=1)
        d.text((tx0 + 26 + sx, ry + 33), param, font=F("bold", 20), fill=WHITE + (255,))
        d.text((tx0 + 322 + sx, ry + 34), safe, font=F("mono", 18), fill=EMERALD + (255,))
        d.text((tx0 + 654 + sx, ry + 34), danger, font=F("mono", 17), fill=CRIMSON + (255,))
        ry += 106

    # Toolkit 3D CASE-10 CTA Card (y = 1432..1588)
    draw_card(d, [40, 1432, W - 40, 1588], border=EMERALD, fill=(10, 28, 22, 248), radius=18, width=3)
    d.text((68, 1450), "INTERACTIVE 3D CASE LAB · PCB ENGINEERING TOOLKIT 3D v10", font=F("mono", 19), fill=EMERALD + (255,))
    d.text((68, 1486), "OPEN CASE-10 (CONDUCTOR Z0): TEST YOUR ESD STUB!", font=F("bold", 26), fill=WHITE + (255,))
    d.text((68, 1532), "REV A 292.3 V -> REV B 22.1 V (-13.2x) · 48.50 Ohm PASS", font=F("mono", 19), fill=GOLD + (255,))

    frame.paste(ov, (0, 0), ov)
    return frame


# ==============================================================================
# SMOOTH OPTICAL FOCUS-RACK TRANSITIONS (ZERO HARD CUTS!)
# ==============================================================================
def optical_transition(im_a: Image.Image, im_b: Image.Image, u: float, kind: str = "dolly_dive") -> Image.Image:
    u = ease_io(clamp(u))
    if u <= 0.001:
        return im_a
    if u >= 0.999:
        return im_b
    peak = math.sin(math.pi * u)
    if kind == "dolly_dive":
        a_z = ken_burns(im_a, 1.0, 1.08, u)
        b_z = ken_burns(im_b, 1.08, 1.0, u)
    elif kind == "pull_glide":
        a_z = ken_burns(im_a, 1.0, 1.04, u, dx=-24.0)
        b_z = ken_burns(im_b, 1.04, 1.0, u, dx=24.0)
    elif kind == "focus_zoom":
        a_z = ken_burns(im_a, 1.0, 1.06, u, dy=-16.0)
        b_z = ken_burns(im_b, 1.06, 1.0, u, dy=16.0)
    else:
        a_z = im_a
        b_z = im_b
    blended = Image.blend(a_z, b_z, u)
    if peak > 0.12:
        blended = blended.filter(ImageFilter.GaussianBlur(radius=round(peak * 3.8, 2)))
    return blended


def render_outro(lt_outro, dur=5.5):
    return render_outro_sonar(
        lt_outro, dur=dur,
        lab_subtitle="CASE 10 · ESD TVS STUB · 292.3 V -> 22.1 V (-13.2x)",
    )
