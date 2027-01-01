"""
SMTInsider — Reel #22 v2: EMI Shield Can Slot Antenna, Waveguide Vents & Via Fence
==================================================================================
Cinema-Interactive v6.0 ("Real-Lab Cinema") — 100% Photorealistic Lab Plates +
Live 6 GHz CISPR 32 / FCC 15B Spectrum Analyzer (ZERO 2D Cartoons Anywhere!).

Exact physics locked 1:1 to `src/engine/calculators/ext_emi_slot_shield.js` (CASE-22):
  - Solid Lid (0.25 mm CuNi18Zn20): Barrier SE = 628 dB, E_field = 22.0 dBuV/m (+32 dB PASS)
  - Rev A  (30 mm slot, 30 mm split): SE = 0.0 dB (cutoff 5.0 GHz), Split +11.9 dB, E_dm = 99.9 dBuV/m (-45.9 dB FAIL!)
  - ECO #1 (10x 3 mm circular vents, 6 mm split): SE = 12.6 dB (cutoff 58.6 GHz), Split +4.0 dB, E_dm = 92.0 dBuV/m (-38.0 dB FAIL)
  - ECO #2 (1.5 mm waveguide honeycomb + 10 nF stitch cap): SE = 21.3 dB (cutoff 117.2 GHz), Split +0.5 dB, E_dm = 88.5 dBuV/m (-34.5 dB FAIL)
  - Rev B  (360 deg perimeter + 1.4 mm lam/20 via fence + CM choke): SE = 21.3 dB, E_dm = 42.7 dBuV/m (+11.3 dB PASS!)
"""

import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCENE_DIR = os.path.join(BASE_DIR, "scenes")

FONT_B = "/tmp/ttf/Inter-Bold.ttf"
FONT_R = "/tmp/ttf/Inter-Regular.ttf"
MONO_B = "/tmp/ttf/JetBrainsMono-Bold.ttf"
MONO_R = "/tmp/ttf/JetBrainsMono-Regular.ttf"

GOLD   = (221, 187, 131)
CYAN   = (83, 209, 204)
GREEN  = (72, 224, 148)
RED    = (255, 76, 94)
AMBER  = (255, 186, 66)
VIOLET = (176, 132, 255)
WHITE  = (244, 248, 255)
SLATE  = (146, 168, 194)
DARKBG = (9, 14, 22)

_FONTS = {}
_PLATES = {}
_CROPS = {}


def F(path, size):
    k = (path, size)
    if k not in _FONTS:
        _FONTS[k] = ImageFont.truetype(path, size)
    return _FONTS[k]


def clamp(x, lo, hi):
    return lo if x < lo else (hi if x > hi else x)


def lerp(a, b, u):
    return a + (b - a) * u


def smoothstep(e0, e1, x):
    if e1 <= e0:
        return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def load_plate(name: str) -> Image.Image:
    if name not in _PLATES:
        im = Image.open(os.path.join(SCENE_DIR, name)).convert("RGB")
        if im.size != (W, H):
            iw, ih = im.size
            s = max(W / iw, H / ih)
            nw, nh = int(round(iw * s)), int(round(ih * s))
            im = im.resize((nw, nh), Image.Resampling.LANCZOS)
            x0, y0 = (nw - W) // 2, (nh - H) // 2
            im = im.crop((x0, y0, x0 + W, y0 + H))
        _PLATES[name] = im
    return _PLATES[name]


def load_viewport_crop(name: str, vw: int, vh: int, cy_frac: float = 0.50, zoom: float = 1.0) -> Image.Image:
    key = (name, vw, vh, round(cy_frac, 3), round(zoom, 3))
    if key not in _CROPS:
        src = load_plate(name)
        sw, sh = src.size
        target_ar = vw / float(vh)
        crop_w = sw / zoom
        crop_h = crop_w / target_ar
        if crop_h > sh:
            crop_h = sh / zoom
            crop_w = crop_h * target_ar
        cx = sw * 0.5
        cy = clamp(sh * cy_frac, crop_h * 0.5, sh - crop_h * 0.5)
        box = (int(round(cx - crop_w * 0.5)), int(round(cy - crop_h * 0.5)),
               int(round(cx + crop_w * 0.5)), int(round(cy + crop_h * 0.5)))
        _CROPS[key] = src.crop(box).resize((vw, vh), Image.Resampling.LANCZOS)
    return _CROPS[key].copy()


# =============================================================================
# 1. EXACT PHYSICS STATES (Locked 1:1 to ext_emi_slot_shield.js CASE-22)
# =============================================================================
STATES = {
    "solid": dict(se_db=628.0, se_disp=60.0, cutoff_ghz=999.0, e_dbuv=24.0, e_cm=18.0, surge_db=0.0, ap_mm=0.0, via_mm=1.4),
    "reva":  dict(se_db=0.0,   se_disp=0.0,  cutoff_ghz=5.0,   e_dbuv=99.9, e_cm=69.9, surge_db=11.9, ap_mm=30.0, via_mm=15.0),
    "eco1":  dict(se_db=12.6,  se_disp=12.6, cutoff_ghz=58.6,  e_dbuv=92.0, e_cm=69.9, surge_db=4.0,  ap_mm=3.0,  via_mm=12.0),
    "eco2":  dict(se_db=21.3,  se_disp=21.3, cutoff_ghz=117.2, e_dbuv=88.5, e_cm=69.9, surge_db=0.5,  ap_mm=1.5,  via_mm=8.0),
    "revb":  dict(se_db=21.3,  se_disp=21.3, cutoff_ghz=117.2, e_dbuv=42.7, e_cm=22.0, surge_db=1.1,  ap_mm=1.5,  via_mm=1.4),
}


def blend_state(a_key: str, b_key: str, u: float) -> dict:
    a, b = STATES[a_key], STATES[b_key]
    u = clamp(u, 0.0, 1.0)
    out = {k: lerp(a[k], b[k], u) for k in a}
    out["margin_db"] = 54.0 - out["e_dbuv"]
    out["passed"] = (out["margin_db"] >= 6.0 and out["se_db"] >= 20.0)
    return out


# =============================================================================
# 2. SHARED OPTICAL / LAB HUD PRIMITIVES
# =============================================================================
def add_glow_layer(base_im: Image.Image, draw_fn, blur_r: float = 10.0, gain: float = 0.85, scale: int = 2) -> Image.Image:
    gw, gh = base_im.width // scale, base_im.height // scale
    g = Image.new("RGB", (gw, gh), (0, 0, 0))
    draw_fn(ImageDraw.Draw(g), 1.0 / scale)
    g = g.filter(ImageFilter.GaussianBlur(radius=blur_r / scale))
    g = g.resize(base_im.size, Image.Resampling.BILINEAR)
    arr = np.asarray(base_im, dtype=np.float32) + np.asarray(g, dtype=np.float32) * gain
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def draw_pill_vfx(draw: ImageDraw.ImageDraw, x: int, y: int, text: str,
                  bg=(14, 22, 36), fg=WHITE, outline=(62, 88, 120), font=None, pad_x=12, pad_y=6):
    ft = font or F(MONO_B, 16)
    bb = draw.textbbox((0, 0), text, font=ft)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    draw.rounded_rectangle((x, y, x + tw + pad_x * 2, y + th + pad_y * 2),
                           radius=8, fill=bg, outline=outline, width=2)
    draw.text((x + pad_x, y + pad_y - 1), text, font=ft, fill=fg)
    return x + tw + pad_x * 2


def draw_microscope_scalebar(draw: ImageDraw.ImageDraw, x1: int, y1: int, bar_px: int, label: str, mag: str):
    ft = F(MONO_B, 14)
    txt = f"{mag} | {label}"
    bb = draw.textbbox((0, 0), txt, font=ft)
    tw = bb[2] - bb[0]
    box_w = max(bar_px + 28, tw + 26)
    bx0 = x1 - box_w
    draw.rounded_rectangle((bx0, y1 - 46, x1, y1 + 10), radius=8,
                           fill=(8, 13, 22), outline=(72, 98, 132), width=2)
    bar_x0 = bx0 + (box_w - bar_px) // 2
    bar_x1 = bar_x0 + bar_px
    draw.line((bar_x0, y1 - 10, bar_x1, y1 - 10), fill=WHITE, width=4)
    draw.line((bar_x0, y1 - 17, bar_x0, y1 - 3), fill=WHITE, width=3)
    draw.line((bar_x1, y1 - 17, bar_x1, y1 - 3), fill=WHITE, width=3)
    draw.text((bx0 + (box_w - tw) // 2, y1 - 39), txt, font=ft, fill=GOLD)


def draw_optical_loupe(im: Image.Image, src_xy, dst_xy, radius=102, zoom=2.2,
                       rim_col=RED, label="2.2x ZOOM"):
    sx, sy = int(src_xy[0]), int(src_xy[1])
    dx, dy = int(dst_xy[0]), int(dst_xy[1])
    half = max(14, int(radius / zoom))
    x0 = clamp(sx - half, 0, im.width - 2 * half)
    y0 = clamp(sy - half, 0, im.height - 2 * half)
    crop = im.crop((x0, y0, x0 + 2 * half, y0 + 2 * half)).resize((radius * 2, radius * 2), Image.Resampling.LANCZOS)

    d = ImageDraw.Draw(im)
    ang = math.atan2(dy - sy, dx - sx)
    p0 = (sx + int(math.cos(ang) * 20), sy + int(math.sin(ang) * 20))
    p1 = (dx - int(math.cos(ang) * (radius + 4)), dy - int(math.sin(ang) * (radius + 4)))
    d.line((p0, p1), fill=(8, 12, 20), width=6)
    d.line((p0, p1), fill=rim_col, width=3)
    d.ellipse((sx - 18, sy - 18, sx + 18, sy + 18), outline=rim_col, width=3)

    mask = Image.new("L", (radius * 2, radius * 2), 0)
    ImageDraw.Draw(mask).ellipse((2, 2, radius * 2 - 2, radius * 2 - 2), fill=255)
    d.ellipse((dx - radius - 8, dy - radius - 8, dx + radius + 8, dy + radius + 8), fill=(6, 10, 18))
    im.paste(crop, (dx - radius, dy - radius), mask)
    d = ImageDraw.Draw(im)
    d.ellipse((dx - radius, dy - radius, dx + radius, dy + radius), outline=rim_col, width=4)
    d.ellipse((dx - radius + 5, dy - radius + 5, dx + radius - 5, dy + radius - 5), outline=(220, 236, 255), width=1)
    if label:
        ft = F(MONO_B, 14)
        bb = d.textbbox((0, 0), label, font=ft)
        tw = bb[2] - bb[0]
        draw_pill_vfx(d, dx - tw // 2 - 10, dy + radius + 8, label,
                      bg=(10, 16, 26), fg=rim_col, outline=rim_col, font=ft, pad_x=10, pad_y=4)


def draw_cursor(draw: ImageDraw.ImageDraw, x: float, y: float, clicking: bool = False):
    xi, yi = int(x), int(y)
    if clicking:
        draw.ellipse((xi - 24, yi - 24, xi + 24, yi + 24), outline=CYAN, width=3)
    pts = [(xi, yi), (xi, yi + 32), (xi + 9, yi + 25), (xi + 16, yi + 37),
           (xi + 22, yi + 34), (xi + 15, yi + 22), (xi + 26, yi + 22)]
    draw.polygon(pts, fill=WHITE, outline=(10, 15, 24))


# =============================================================================
# 3. LIVE LAB INSTRUMENT: 6 GHz CISPR 32 / FCC 15B SPECTRUM ANALYZER
# =============================================================================
def render_cispr_spectrum_instrument(vw: int, vh: int, e_peak_dbuv: float, se_db: float, t: float) -> Image.Image:
    im = Image.new("RGB", (vw, vh), (6, 10, 17))
    d = ImageDraw.Draw(im)
    compact = vw < 460
    gx0, gy0, gx1, gy1 = (52 if compact else 72), 40, vw - 20, vh - 38
    d.rounded_rectangle((gx0, gy0, gx1, gy1), radius=8, fill=(4, 8, 14), outline=(44, 66, 94), width=2)

    # Y axis: 15 .. 110 dBuV/m; Red limit line @ 54 dBuV/m (CISPR 32 Class B 3m > 1 GHz)
    def _y_of(db):
        return int(lerp(gy1 - 4, gy0 + 4, clamp((db - 15.0) / 95.0, 0.0, 1.0)))

    y_lim = _y_of(54.0)
    d.rectangle((gx0 + 2, gy0 + 2, gx1 - 2, y_lim), fill=(32, 10, 15))
    d.line((gx0 + 2, y_lim, gx1 - 2, y_lim), fill=RED, width=2)
    if not compact:
        d.text((gx0 + 10, y_lim - 18), "CISPR 32 / FCC 15B LIMIT: 54 dBuV/m (3 m)", font=F(MONO_B, 12), fill=RED)

    for db_t in [20, 54, 80, 105]:
        py = _y_of(db_t)
        d.line((gx0 + 2, py, gx1 - 2, py), fill=(18, 30, 44), width=1)
        d.text((8, py - 7), f"{db_t}", font=F(MONO_B, 12), fill=RED if db_t == 54 else SLATE)
    for fg in [1, 2, 3, 4, 5, 6]:
        px = int(lerp(gx0, gx1, fg / 6.0))
        d.line((px, gy0 + 2, px, gy1 - 2), fill=(18, 30, 44), width=1)
        if not compact or fg in (2, 5):
            d.text((px - 14, gy1 + 4), f"{fg}G", font=F(MONO_B, 12), fill=GOLD if fg == 5 else SLATE)

    hdr = "CISPR 32 (5 GHz)" if compact else "EMC LAB SPECTRUM ANALYZER · 0.5-6.0 GHz RADIATED FIELD (dBuV/m)"
    d.text((14 if compact else gx0, 12), hdr, font=F(MONO_B, 13 if compact else 14), fill=CYAN)

    # Synthesize realistic spectrum with 2.4 GHz sub-harmonic + dominant 5.0 GHz slot resonance!
    pts = []
    n_pts = 150
    for i in range(n_pts):
        f = lerp(0.5, 6.0, i / float(n_pts - 1))
        noise = 20.5 + 2.2 * math.sin(i * 1.7 + t * 5.0) + 1.4 * math.cos(i * 3.1 - t * 3.0)
        pk_24 = max(0.0, e_peak_dbuv - 16.0 - 20.0) * math.exp(-((f - 2.40) / 0.14) ** 2)
        pk_36 = max(0.0, e_peak_dbuv - 24.0 - 20.0) * math.exp(-((f - 3.60) / 0.13) ** 2)
        pk_50 = max(0.0, e_peak_dbuv - 20.0) * math.exp(-((f - 5.00) / 0.15) ** 2)
        val = clamp(noise + pk_24 + pk_36 + pk_50, 16.0, 108.0)
        px = int(lerp(gx0 + 4, gx1 - 4, (f - 0.5) / 5.5))
        pts.append((px, _y_of(val)))

    passed = (e_peak_dbuv <= 48.0)
    col = GREEN if passed else (AMBER if e_peak_dbuv <= 65.0 else RED)

    def _spec_glow(gd, s):
        gd.line([(int(px * s), int(py * s)) for px, py in pts], fill=col, width=max(2, int(6 * s)))

    im = add_glow_layer(im, _spec_glow, blur_r=8.0, gain=0.80)
    d = ImageDraw.Draw(im)
    d.line(pts, fill=col, width=3)

    # Peak marker right at 5.0 GHz
    pk_i = int(round(((5.0 - 0.5) / 5.5) * (n_pts - 1)))
    mx, my = pts[pk_i]
    d.ellipse((mx - 6, my - 6, mx + 6, my + 6), fill=GOLD, outline=WHITE, width=2)
    margin = 54.0 - e_peak_dbuv
    lbl = (f"5G: {e_peak_dbuv:.1f} ({margin:+.1f}dB)" if compact
           else f"5.0 GHz PEAK: {e_peak_dbuv:.1f} dBuV/m | MARGIN {margin:+.1f} dB | SE {se_db:.1f} dB")
    pill_y = (gy1 - 36) if compact else (gy0 + 8)
    draw_pill_vfx(d, 14 if compact else gx0 + 10, pill_y, lbl,
                  bg=(8, 38, 24) if passed else (52, 10, 16),
                  fg=col, outline=col, font=F(MONO_B, 12 if compact else 13), pad_x=8 if compact else 10, pad_y=3)
    return im


# =============================================================================
# 4. ACT 1: REAL SHIELD CAN — SOLID LID (628 dB) VS CUT 30 mm SLOT (0 dB!)
# =============================================================================
def render_act1_shield_overlay(slot_u: float, t: float) -> Image.Image:
    p_solid = load_plate("emi_s1_solid_lid_macro.png")
    p_slot  = load_plate("emi_s1_shield_can_macro.png")
    im = Image.blend(p_solid, p_slot, slot_u)

    if slot_u <= 0.05:
        d = ImageDraw.Draw(im)
        draw_pill_vfx(d, 56, 364, "SOLID 0.25 mm NICKEL-SILVER LID -> BARRIER SE = 628 dB PASS!",
                      bg=(8, 36, 24), fg=GREEN, outline=GREEN, font=F(MONO_B, 15))
        return im

    pulse = 0.65 + 0.35 * math.sin(t * 7.5)
    # Expanding resonant EM waves bursting straight out of the real 30 mm slot!
    def _em_blast(gd, s):
        cx, cy = int(540 * s), int(960 * s)
        # Slot rim hot plasma glow
        gd.rounded_rectangle((int(228 * s), int(918 * s), int(852 * s), int(1002 * s)),
                             radius=int(12 * s), outline=RED, width=max(3, int(10 * s * pulse)))
        for k in range(3):
            ph = (t * 1.1 + k * 0.33) % 1.0
            rx = int((320 + ph * 220) * s)
            ry = int((52 + ph * 220) * s)
            fade = (1.0 - ph) ** 1.3
            col = (int(255 * fade), int(82 * fade), int(96 * fade))
            gd.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), outline=col, width=max(2, int(6 * s)))

    im = add_glow_layer(im, _em_blast, blur_r=12.0, gain=0.85 * slot_u)
    d = ImageDraw.Draw(im)

    # Embedded CISPR 32 Spectrum inset top-right
    sp_in = render_cispr_spectrum_instrument(344, 212, lerp(24.0, 99.9, slot_u), lerp(60.0, 0.0, slot_u), t)
    ex0, ey0 = W - 386, 376
    d.rounded_rectangle((ex0 - 4, ey0 - 4, ex0 + 348, ey0 + 216), radius=12, fill=(6, 10, 18), outline=RED, width=3)
    im.paste(sp_in, (ex0, ey0))
    d = ImageDraw.Draw(im)

    draw_pill_vfx(d, 56, 1308, "30 mm COOLING SLOT = lam/2 @ 5.0 GHz -> SE COLLAPSES TO 0.0 dB!",
                  bg=(52, 10, 16), fg=RED, outline=RED, font=F(MONO_B, 14), pad_x=10, pad_y=4)

    if slot_u > 0.35:
        draw_optical_loupe(im, src_xy=(540, 960), dst_xy=(226, 512), radius=108, zoom=2.2,
                           rim_col=RED, label="2.2x 30 mm SLOT")
    return im


# =============================================================================
# 5. ACT 2A: REAL-LAB BENCH SPLIT — REAL SHIELD SLOT + LIVE 6 GHz CISPR 32
# =============================================================================
def render_act2a_slot_spectrum_bench(vw: int, vh: int, slot_u: float, t: float) -> Image.Image:
    top_h = int(vh * 0.54)
    bot_h = vh - top_h - 10
    canvas = Image.new("RGB", (vw, vh), (8, 12, 20))

    p0 = load_viewport_crop("emi_s1_solid_lid_macro.png",  vw, top_h, cy_frac=0.50, zoom=1.18)
    p1 = load_viewport_crop("emi_s1_shield_can_macro.png", vw, top_h, cy_frac=0.50, zoom=1.18)
    top_im = Image.blend(p0, p1, slot_u)

    # Subtle glowing RF surface eddy-current streamlines detouring around the real metal slot!
    if slot_u > 0.15:
        def _eddy_glow(gd, s):
            cx, cy = int(vw * 0.5 * s), int(top_h * 0.50 * s)
            sx0, sx1 = int(vw * 0.16 * s), int(vw * 0.84 * s)
            gd.rounded_rectangle((sx0, cy - int(26 * s), sx1, cy + int(26 * s)),
                                 radius=int(8 * s), outline=RED, width=max(2, int(6 * s)))
            # Expanding radiating dipole lobes above & below the slot
            for k in range(3):
                ph = (t * 0.95 + k * 0.33) % 1.0
                rx = int((vw * 0.36 + ph * vw * 0.12) * s)
                ry = int((28 + ph * 125) * s)
                fade = (1.0 - ph) ** 1.3
                gd.ellipse((cx - rx, cy - ry, cx + rx, cy + ry),
                           outline=(int(255 * fade), int(96 * fade), int(90 * fade)), width=max(2, int(4 * s)))
        top_im = add_glow_layer(top_im, _eddy_glow, blur_r=9.0, gain=0.80 * slot_u)

    dt = ImageDraw.Draw(top_im)
    if slot_u < 0.45:
        draw_pill_vfx(dt, 18, 16, "REAL 0.25 mm NICKEL-SILVER LID · UNBROKEN EDDY RETURN",
                      bg=(8, 38, 24), fg=GREEN, outline=GREEN, font=F(MONO_B, 14))
        draw_pill_vfx(dt, 18, top_h - 52, "BARRIER SE = 628 dB · NOISE FLOOR 24 dBuV/m (PASS)",
                      bg=(8, 38, 24), fg=GREEN, outline=GREEN, font=F(MONO_B, 13))
    else:
        draw_pill_vfx(dt, 18, 16, "30 mm SLOT CUTS EDDY CURRENTS -> HALF-WAVE DIPOLE @ 5 GHz!",
                      bg=(52, 10, 16), fg=RED, outline=RED, font=F(MONO_B, 14))
        draw_pill_vfx(dt, 18, top_h - 52, "L = 30 mm = lam/2 -> APERTURE SE = 0.0 dB · +45.9 dB FAIL!",
                      bg=(52, 10, 16), fg=AMBER, outline=AMBER, font=F(MONO_B, 13))
    draw_microscope_scalebar(dt, vw - 18, top_h - 18, 120, "10 mm", "MACRO LAB")

    e_val = lerp(24.0, 99.9, slot_u)
    se_val = lerp(60.0, 0.0, slot_u)
    bot_im = render_cispr_spectrum_instrument(vw, bot_h, e_val, se_val, t)

    canvas.paste(top_im, (0, 0))
    canvas.paste(bot_im, (0, top_h + 10))
    dc = ImageDraw.Draw(canvas)
    dc.rectangle((0, top_h, vw, top_h + 10), fill=(12, 20, 32))
    dc.line((0, top_h + 5, vw, top_h + 5), fill=CYAN, width=2)
    return canvas


# =============================================================================
# 6. ACT 2B: REAL ANECHOIC CHAMBER NEAR-FIELD H-PROBE + LIVE CISPR 32
# =============================================================================
def render_act2b_hprobe_chamber_bench(vw: int, vh: int, u: float, t: float) -> Image.Image:
    top_h = int(vh * 0.56)
    bot_h = vh - top_h - 10
    canvas = Image.new("RGB", (vw, vh), (8, 12, 20))

    top_im = load_viewport_crop("emi_s2_emc_chamber_probe.png", vw, top_h, cy_frac=0.52, zoom=lerp(1.02, 1.07, u))

    def _slot_hot(gd, s):
        # Highlight magnetic hotspot directly beneath the gold H-probe loop over the slot
        gd.line((int(vw * 0.28 * s), int(top_h * 0.68 * s), int(vw * 0.72 * s), int(top_h * 0.45 * s)),
                fill=RED, width=max(3, int(10 * s)))
        gd.ellipse((int(vw * 0.42 * s), int(top_h * 0.46 * s), int(vw * 0.56 * s), int(top_h * 0.61 * s)),
                   outline=GOLD, width=max(2, int(6 * s)))

    top_im = add_glow_layer(top_im, _slot_hot, blur_r=10.0, gain=0.75)
    dt = ImageDraw.Draw(top_im)
    draw_pill_vfx(dt, 18, 16, "ANECHOIC EMC LAB · GOLD NEAR-FIELD H-PROBE OVER 30 mm SLOT",
                  bg=(52, 10, 16), fg=RED, outline=RED, font=F(MONO_B, 14))
    draw_pill_vfx(dt, 18, top_h - 52, "EVEN A 0.1 mm HAIRLINE SEAM 30 mm LONG RADIATES @ 5.0 GHz!",
                  bg=(52, 10, 16), fg=AMBER, outline=AMBER, font=F(MONO_B, 13))
    if u > 0.25:
        draw_optical_loupe(top_im, src_xy=(int(vw * 0.49), int(top_h * 0.54)),
                           dst_xy=(int(vw * 0.19), int(top_h * 0.34)), radius=86, zoom=2.2,
                           rim_col=GOLD, label="2.2x H-LOOP")

    bot_im = render_cispr_spectrum_instrument(vw, bot_h, 99.9, 0.0, t)
    canvas.paste(top_im, (0, 0))
    canvas.paste(bot_im, (0, top_h + 10))
    dc = ImageDraw.Draw(canvas)
    dc.rectangle((0, top_h, vw, top_h + 10), fill=(12, 20, 32))
    dc.line((0, top_h + 5, vw, top_h + 5), fill=RED, width=2)
    return canvas


# =============================================================================
# 7. ACT 3: 3-SPECIMEN REAL EMC LAB FORENSIC TURRET
# =============================================================================
def render_act3_forensic_specimen(vw: int, vh: int, trap_idx: int, u: float, t: float) -> Image.Image:
    zoom = lerp(1.02, 1.07, u)
    if trap_idx == 0:
        im = load_viewport_crop("emi_s1_shield_can_macro.png", vw, vh, cy_frac=0.50, zoom=zoom)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((int(vw * 0.19), int(vh * 0.44), int(vw * 0.81), int(vh * 0.56)),
                            radius=10, outline=RED, width=3)
        draw_pill_vfx(d, 20, vh - 56, "L = 30 mm = lam/2 @ 5 GHz -> APERTURE SE COLLAPSES TO 0 dB!",
                      bg=(52, 10, 16), fg=RED, outline=RED, font=F(MONO_B, 14))
        if u > 0.25:
            draw_optical_loupe(im, src_xy=(int(vw * 0.50), int(vh * 0.50)),
                               dst_xy=(int(vw * 0.80), int(vh * 0.22)), radius=100, zoom=2.2,
                               rim_col=RED, label="2.2x SLOT GAP")
        draw_microscope_scalebar(ImageDraw.Draw(im), vw - 20, vh - 18, 120, "10 mm", "MACRO LAB")
        return im

    if trap_idx == 1:
        im = load_viewport_crop("emi_s3_via_fence_cross_sec.png", vw, vh, cy_frac=0.50, zoom=zoom)
        d = ImageDraw.Draw(im)
        # Highlight the wide unshielded FR-4 dielectric window underneath the shield wall!
        d.rounded_rectangle((int(vw * 0.18), int(vh * 0.38), int(vw * 0.82), int(vh * 0.80)),
                            radius=12, outline=AMBER, width=3)
        draw_pill_vfx(d, 20, vh - 56, "FR-4 lam/20 = 1.40 mm! 15 mm VIA GAP LEAKS STRAIGHT UNDER!",
                      bg=(52, 10, 16), fg=AMBER, outline=AMBER, font=F(MONO_B, 14))
        if u > 0.25:
            draw_optical_loupe(im, src_xy=(int(vw * 0.50), int(vh * 0.42)),
                               dst_xy=(int(vw * 0.80), int(vh * 0.22)), radius=100, zoom=2.2,
                               rim_col=AMBER, label="2.2x WALL FOOT")
        draw_microscope_scalebar(ImageDraw.Draw(im), vw - 20, vh - 18, 120, "200 um", "500x XSEC")
        return im

    im = load_viewport_crop("emi_s3_ungrounded_clip_macro.png", vw, vh, cy_frac=0.52, zoom=zoom)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((int(vw * 0.10), int(vh * 0.45), int(vw * 0.65), int(vh * 0.78)),
                        radius=12, outline=RED, width=3)
    draw_pill_vfx(d, 20, vh - 56, "FLOATING CLIP OVER RF TRACES -> MONOPOLE RADIATOR (+20 dB)!",
                  bg=(52, 10, 16), fg=RED, outline=RED, font=F(MONO_B, 14))
    if u > 0.25:
        draw_optical_loupe(im, src_xy=(int(vw * 0.32), int(vh * 0.60)),
                           dst_xy=(int(vw * 0.80), int(vh * 0.22)), radius=100, zoom=2.2,
                           rim_col=RED, label="2.2x CLIP GAP")
    draw_microscope_scalebar(ImageDraw.Draw(im), vw - 20, vh - 18, 120, "2 mm", "MACRO LAB")
    return im


# =============================================================================
# 8. ACT 4A: 3-STEP VERIFIED REAL-LAB EMC ECO WORKSTATION (Synced 1:1 CASE-22)
# =============================================================================
def render_act4a_eco_stage(vw: int, vh: int, step_idx: int, u: float, t: float) -> Image.Image:
    if step_idx == 0:
        # ECO #1: Pixel-locked real hardware morph 30 mm slot -> 10x 3 mm circular array!
        p0 = load_viewport_crop("emi_s1_shield_can_macro.png", vw, vh, cy_frac=0.50, zoom=1.06)
        p1 = load_viewport_crop("emi_s4_fixed_shield_can.png", vw, vh, cy_frac=0.50, zoom=1.06)
        im = Image.blend(p0, p1, u)
        d = ImageDraw.Draw(im)
        draw_pill_vfx(d, 18, 18, "ECO #1 · 10x 3 mm CIRCULAR VENTS + 6 mm SPLIT (SE -> 12.6 dB)",
                      bg=(48, 24, 8), fg=AMBER, outline=AMBER, font=F(MONO_B, 14))
        draw_pill_vfx(d, 18, vh - 56, "CUTOFF 5->58.6 GHz · YET 92.0 dBuV/m STILL -38 dB FAIL!",
                      bg=(52, 10, 16), fg=RED, outline=RED, font=F(MONO_B, 13))
        if u > 0.35:
            draw_optical_loupe(im, src_xy=(int(vw * 0.50), int(vh * 0.50)),
                               dst_xy=(int(vw * 0.80), int(vh * 0.22)), radius=98, zoom=2.1,
                               rim_col=AMBER, label="2.1x 3 mm VENTS")
        draw_microscope_scalebar(ImageDraw.Draw(im), vw - 18, vh - 18, 120, "10 mm", "MACRO ECO 1")
        return im

    if step_idx == 1:
        # ECO #2: Pixel-locked real hardware morph 3 mm -> 1.5 mm waveguide honeycomb!
        p0 = load_viewport_crop("emi_s4_fixed_shield_can.png", vw, vh, cy_frac=0.50, zoom=1.06)
        p1 = load_viewport_crop("emi_s4_waveguide_15mm.png",   vw, vh, cy_frac=0.50, zoom=1.06)
        im = Image.blend(p0, p1, u)
        d = ImageDraw.Draw(im)
        draw_pill_vfx(d, 18, 18, "ECO #2 · 1.5 mm WAVEGUIDE HONEYCOMB + 10 nF STITCH CAP!",
                      bg=(24, 14, 48), fg=VIOLET, outline=VIOLET, font=F(MONO_B, 14))
        draw_pill_vfx(d, 18, vh - 56, "CUTOFF 117.2 GHz · SE 21.3 dB · SURGE 0.5 dB (CM STILL LEAKS)",
                      bg=(48, 24, 8), fg=AMBER, outline=AMBER, font=F(MONO_B, 13))
        if u > 0.35:
            draw_optical_loupe(im, src_xy=(int(vw * 0.50), int(vh * 0.50)),
                               dst_xy=(int(vw * 0.80), int(vh * 0.22)), radius=98, zoom=2.3,
                               rim_col=CYAN, label="2.3x 1.5 mm GRID")
        draw_microscope_scalebar(ImageDraw.Draw(im), vw - 18, vh - 18, 120, "5 mm", "MACRO ECO 2")
        return im

    # Rev B: 500x Pixel-Locked Dense 1.4 mm lam/20 Via Fence Cross-Section + Live PASS CISPR 32 Inset!
    p0 = load_viewport_crop("emi_s3_via_fence_cross_sec.png",  vw, vh, cy_frac=0.50, zoom=1.04)
    p1 = load_viewport_crop("emi_s3_via_fence_dense_xsec.png", vw, vh, cy_frac=0.50, zoom=1.04)
    im = Image.blend(p0, p1, u)
    st = blend_state("eco2", "revb", u)
    sp_in = render_cispr_spectrum_instrument(380, 224, st["e_dbuv"], st["se_db"], t)
    d = ImageDraw.Draw(im)
    ex0, ey0 = vw - 404, 70
    d.rounded_rectangle((ex0 - 4, ey0 - 4, ex0 + 384, ey0 + 228), radius=10, fill=(6, 10, 18), outline=GREEN, width=3)
    im.paste(sp_in, (ex0, ey0))
    d = ImageDraw.Draw(im)
    draw_pill_vfx(d, 18, 18, "REV B · 360 deg SOLDER + 1.4 mm lam/20 VIAS + CM CHOKE!",
                  bg=(8, 38, 24), fg=GREEN, outline=GREEN, font=F(MONO_B, 14))
    draw_pill_vfx(d, 18, vh - 56, "E_field 42.7 dBuV/m · +11.3 dB MARGIN · CISPR 32 PASS!",
                  bg=(8, 38, 24), fg=GREEN, outline=GREEN, font=F(MONO_B, 13))
    draw_microscope_scalebar(d, vw - 18, vh - 18, 120, "200 um", "500x REV B")
    return im


# =============================================================================
# 9. ACT 4B: PIXEL-LOCKED REAL HARDWARE SPLIT-CALIPER (emi_s1 <-> waveguide_15mm)
# =============================================================================
def render_split_caliper_shield(bad_im: Image.Image, good_im: Image.Image, split_frac: float) -> Image.Image:
    sx = int(clamp(split_frac, 0.08, 0.92) * W)
    out = good_im.copy()
    out.paste(bad_im.crop((0, 0, sx, H)), (0, 0))
    d = ImageDraw.Draw(out)
    d.line((sx, 330, sx, 1378), fill=CYAN, width=4)
    d.rounded_rectangle((sx - 58, 822, sx + 58, 868), radius=12, fill=(10, 18, 30), outline=CYAN, width=2)
    d.text((sx - 44, 836), "< SLIDE >", font=F(MONO_B, 15), fill=WHITE)
    if sx > 270:
        draw_pill_vfx(d, 54, 348, "REV A: 30 mm SLOT · 0 dB SE", bg=(52, 10, 16), fg=RED, outline=RED, font=F(MONO_B, 14))
    if sx < W - 360:
        rb_txt = "REV B: 1.5 mm + lam/20 VIAS!"
        rb_w = d.textbbox((0, 0), rb_txt, font=F(MONO_B, 14))[2] + 24
        draw_pill_vfx(d, W - 54 - rb_w, 348, rb_txt, bg=(8, 38, 24), fg=GREEN, outline=GREEN, font=F(MONO_B, 14))
    if split_frac < 0.44:
        draw_optical_loupe(out, src_xy=(760, 620), dst_xy=(260, 560), radius=110, zoom=2.2,
                           rim_col=GREEN, label="2.2x lam/20 FENCE")
    return out
