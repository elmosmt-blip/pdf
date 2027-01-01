"""
SMTInsider — Reel #21 v2: 25/25 um Ultra-HDI Subtractive Acid Undercut vs mSAP
==============================================================================
Cinema-Interactive v6.0 ("Real-Lab Cinema") — 100% Photorealistic Lab Plates
(500x Top Optical, 1000x IPC-TM-650 Polished Cross-Sections, 5000x FE-SEM) +
Live 20 GHz VNA Insertion Loss S21(f) Analyzer (ZERO 2D Cartoons Anywhere!).

Exact physics locked 1:1 to `src/engine/calculators/ext_uhdi_msap.js` (CASE-21):
  - Clean Gerber / Ref: 25.0 um top/base, 90 deg, Z0 ideal, 0.0 Ohm etch shift
  - Rev A  (Sub 35 um 1 oz, 2116 glass): 72 deg wall, w_top 2.3 um, dZ +9.6 Ohm, K_r 1.89, 10.63 dB, 1 trk/ch (4L) FAIL
  - ECO #1 (mSAP 20 um, 2116 glass):     88 deg wall, w_top 20.6 um, dZ +3.8 Ohm, K_r 1.23,  9.56 dB, 3 trk/ch (3L) WARN (glass)
  - ECO #2 (mSAP 15 um, smooth seed):    88 deg wall, w_top 21.0 um, dZ +1.9 Ohm, K_r 1.23,  8.58 dB, 3 trk/ch (3L) (-3.96 dB vs Sub!)
  - Rev B  (mSAP 15 um + ABF GX92):      88 deg wall, w_top 21.0 um, dZ +1.9 Ohm, K_r 1.23,  8.10 dB, 3 trk/ch (3L) 0 WARNS PASS!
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
# 1. EXACT PHYSICS STATES (Locked 1:1 to ext_uhdi_msap.js CASE-21)
# =============================================================================
STATES = {
    "ideal": dict(wall_deg=88.0, w_top=25.0, dz_ohm=0.0,  k_rough=1.23, loss_db=8.10,  trk=3.0, layers=3.0, cu_um=15.0),
    "reva":  dict(wall_deg=72.0, w_top=2.3,  dz_ohm=9.6,  k_rough=1.89, loss_db=10.63, trk=1.0, layers=4.0, cu_um=35.0),
    "eco1":  dict(wall_deg=88.0, w_top=20.6, dz_ohm=3.8,  k_rough=1.23, loss_db=9.56,  trk=3.0, layers=3.0, cu_um=20.0),
    "eco2":  dict(wall_deg=88.0, w_top=21.0, dz_ohm=1.9,  k_rough=1.23, loss_db=8.58,  trk=3.0, layers=3.0, cu_um=15.0),
    "revb":  dict(wall_deg=88.0, w_top=21.0, dz_ohm=1.9,  k_rough=1.23, loss_db=8.10,  trk=3.0, layers=3.0, cu_um=15.0),
}


def blend_state(a_key: str, b_key: str, u: float) -> dict:
    a, b = STATES[a_key], STATES[b_key]
    u = clamp(u, 0.0, 1.0)
    return {k: lerp(a[k], b[k], u) for k in a}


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
# 3. LIVE LAB INSTRUMENT: 20 GHz VNA S21(f) INSERTION LOSS & ETCH DRIFT SCOPE
# =============================================================================
def render_vna_loss_instrument(vw: int, vh: int, loss_16g_db: float, dz_ohm: float, k_rough: float, t: float) -> Image.Image:
    im = Image.new("RGB", (vw, vh), (6, 10, 17))
    d = ImageDraw.Draw(im)
    compact = vw < 460
    gx0, gy0, gx1, gy1 = (50 if compact else 72), 40, vw - 20, vh - 38
    d.rounded_rectangle((gx0, gy0, gx1, gy1), radius=8, fill=(4, 8, 14), outline=(44, 66, 94), width=2)

    # Y axis: 0 .. -16 dB (4 in @ 0..20 GHz); red danger zone below -9.5 dB
    def _y_of(db_mag):
        return int(lerp(gy0 + 8, gy1 - 6, clamp(db_mag / 16.0, 0.0, 1.0)))

    y_lim = _y_of(9.0)
    d.rectangle((gx0 + 2, y_lim, gx1 - 2, gy1 - 2), fill=(32, 10, 15))
    d.line((gx0 + 2, y_lim, gx1 - 2, y_lim), fill=RED, width=2)
    if not compact:
        d.text((gx0 + 10, y_lim + 6), "16 GHz CHANNEL LOSS BUDGET (-9.0 dB MAX / 4 in)", font=F(MONO_B, 12), fill=RED)

    for db_t in [0, 4, 8, 12, 16]:
        py = _y_of(db_t)
        d.line((gx0 + 2, py, gx1 - 2, py), fill=(18, 30, 44), width=1)
        d.text((8, py - 7), f"-{db_t}", font=F(MONO_B, 12), fill=SLATE)
    for fg in [4, 8, 12, 16, 20]:
        px = int(lerp(gx0, gx1, fg / 20.0))
        d.line((px, gy0 + 2, px, gy1 - 2), fill=(18, 30, 44), width=1)
        if not compact or fg in (8, 16):
            d.text((px - 14, gy1 + 4), f"{fg}G", font=F(MONO_B, 12), fill=GOLD if fg == 16 else SLATE)

    hdr = "VNA S21 (16 GHz)" if compact else "20 GHz VNA LAB · 4 in 25 um TRACE S21(f) INSERTION LOSS (dB)"
    d.text((14 if compact else gx0, 12), hdr, font=F(MONO_B, 13 if compact else 14), fill=CYAN)

    # Reference clean mSAP curve (dashed cyan ghost) + live active curve
    ref_pts, act_pts = [], []
    n_pts = 110
    for i in range(n_pts):
        f = lerp(0.5, 20.0, i / float(n_pts - 1))
        px = int(lerp(gx0 + 4, gx1 - 4, f / 20.0))
        ref_db = 8.10 * (0.76 * math.sqrt(f / 16.0) + 0.24 * (f / 16.0))
        # Active loss includes slight impedance-mismatch ripple proportional to dz_ohm!
        ripple = 0.055 * dz_ohm * math.sin(f * 1.65 + t * 2.5)
        act_db = loss_16g_db * (0.78 * math.sqrt(f / 16.0) + 0.22 * (f / 16.0)) + max(0.0, ripple)
        ref_pts.append((px, _y_of(ref_db)))
        act_pts.append((px, _y_of(act_db)))

    passed = (loss_16g_db <= 8.4 and dz_ohm <= 2.2)
    col = GREEN if passed else (AMBER if loss_16g_db <= 9.8 else RED)

    def _vna_glow(gd, s):
        gd.line([(int(px * s), int(py * s)) for px, py in act_pts], fill=col, width=max(2, int(6 * s)))

    im = add_glow_layer(im, _vna_glow, blur_r=8.0, gain=0.78)
    d = ImageDraw.Draw(im)
    if not compact:
        for i in range(0, len(ref_pts) - 2, 4):
            d.line((ref_pts[i], ref_pts[i + 2]), fill=(44, 118, 128), width=2)
    d.line(act_pts, fill=col, width=3)

    # Marker at 16 GHz
    pk_i = int(round(((16.0 - 0.5) / 19.5) * (n_pts - 1)))
    mx, my = act_pts[pk_i]
    d.ellipse((mx - 6, my - 6, mx + 6, my + 6), fill=GOLD, outline=WHITE, width=2)
    lbl = (f"16G: -{loss_16g_db:.2f}dB" if compact
           else f"16 GHz S21: -{loss_16g_db:.2f} dB | dZ0 +{dz_ohm:.1f} Ohm | Kr {k_rough:.2f}x")
    draw_pill_vfx(d, 14 if compact else gx0 + 10, (gy1 - 36) if compact else (gy0 + 8), lbl,
                  bg=(8, 38, 24) if passed else (52, 10, 16),
                  fg=col, outline=col, font=F(MONO_B, 12 if compact else 13), pad_x=8 if compact else 10, pad_y=3)
    return im


# =============================================================================
# 4. ACT 1: 500x REAL BGA ESCAPE — CLEAN 25/25 um GERBER VS ACID OPEN CIRCUIT!
# =============================================================================
def render_act1_etch_overlay(etch_u: float, t: float) -> Image.Image:
    p_clean = load_plate("uhdi_s2_overetch_clean_msap.png")
    p_bad   = load_plate("uhdi_s2_overetch_top_macro.png")
    im = Image.blend(p_clean, p_bad, etch_u)

    if etch_u <= 0.05:
        d = ImageDraw.Draw(im)
        draw_pill_vfx(d, 54, 356, "CAD GERBER: 25/25 um (1 mil) · 0.40 mm AI BGA · 0 DRC ERRORS",
                      bg=(8, 36, 24), fg=GREEN, outline=GREEN, font=F(MONO_B, 14))
        return im

    pulse = 0.65 + 0.35 * math.sin(t * 7.0)
    def _open_glow(gd, s):
        # Highlight the exact acid-eaten open crater on trace #3!
        gd.ellipse((int(512 * s), int(836 * s), int(748 * s), int(1124 * s)),
                   outline=RED, width=max(3, int(9 * s * pulse)))
        gd.rounded_rectangle((int(250 * s), int(780 * s), int(790 * s), int(1150 * s)),
                             radius=int(18 * s), outline=AMBER, width=max(2, int(5 * s)))

    im = add_glow_layer(im, _open_glow, blur_r=11.0, gain=0.80 * etch_u)
    d = ImageDraw.Draw(im)

    # Embedded VNA S21 inset top-right
    vna_in = render_vna_loss_instrument(344, 212, lerp(8.10, 10.63, etch_u), lerp(0.0, 9.6, etch_u), lerp(1.23, 1.89, etch_u), t)
    ex0, ey0 = W - 386, 368
    d.rounded_rectangle((ex0 - 4, ey0 - 4, ex0 + 348, ey0 + 216), radius=12, fill=(6, 10, 18), outline=RED, width=3)
    im.paste(vna_in, (ex0, ey0))
    d = ImageDraw.Draw(im)

    draw_pill_vfx(d, 54, 1308, "1 oz SUBTRACTIVE ACID UNDERCUT -> OPEN CIRCUIT +9.6 Ohm Z0 DRIFT!",
                  bg=(52, 10, 16), fg=RED, outline=RED, font=F(MONO_B, 14), pad_x=10, pad_y=4)
    if etch_u > 0.35:
        draw_optical_loupe(im, src_xy=(628, 976), dst_xy=(228, 512), radius=108, zoom=2.2,
                           rim_col=RED, label="2.2x ACID OPEN")
    draw_microscope_scalebar(ImageDraw.Draw(im), W - 54, 1344, 120, "50 um", "500x AOI")
    return im


# =============================================================================
# 5. ACT 2A: 1000x IPC-TM-650 TRAPEZOID UNDERCUT MORPH + LIVE 20 GHz VNA
# =============================================================================
def render_act2a_trapezoid_vna_bench(vw: int, vh: int, etch_u: float, t: float) -> Image.Image:
    top_h = int(vh * 0.54)
    bot_h = vh - top_h - 10
    canvas = Image.new("RGB", (vw, vh), (8, 12, 20))

    p_rect = load_viewport_crop("uhdi_s4_msap_rect_cross_sec.png",  vw, top_h, cy_frac=0.53, zoom=1.06)
    p_trap = load_viewport_crop("uhdi_s2_trapezoid_cross_sec.png",  vw, top_h, cy_frac=0.53, zoom=1.06)
    top_im = Image.blend(p_rect, p_trap, etch_u)

    dt = ImageDraw.Draw(top_im)
    if etch_u < 0.45:
        draw_pill_vfx(dt, 18, 16, "1000x IPC-TM-650 X-SEC · IDEAL 88 deg VERTICAL WALLS",
                      bg=(8, 38, 24), fg=GREEN, outline=GREEN, font=F(MONO_B, 14))
        draw_pill_vfx(dt, 18, top_h - 52, "TOP WIDTH 25.0 um · ZERO ACID UNDERCUT",
                      bg=(8, 38, 24), fg=GREEN, outline=GREEN, font=F(MONO_B, 13))
    else:
        draw_pill_vfx(dt, 18, 16, "1 oz SUBTRACTIVE ETCH -> 72 deg TRAPEZOID UNDERCUT!",
                      bg=(52, 10, 16), fg=RED, outline=RED, font=F(MONO_B, 14))
        draw_pill_vfx(dt, 18, top_h - 52, "TOP WIDTH SHRINKS 25 -> 2.3 um! Z0 SHIFTS +9.6 Ohm!",
                      bg=(52, 10, 16), fg=AMBER, outline=AMBER, font=F(MONO_B, 13))
        if etch_u > 0.60:
            draw_optical_loupe(top_im, src_xy=(int(vw * 0.50), int(top_h * 0.48)),
                               dst_xy=(int(vw * 0.82), int(top_h * 0.29)), radius=86, zoom=2.1,
                               rim_col=RED, label="2.1x 72 deg WALL")
    draw_microscope_scalebar(ImageDraw.Draw(top_im), vw - 18, top_h - 18, 120, "25 um", "1000x XSEC")

    st = blend_state("ideal", "reva", etch_u)
    bot_im = render_vna_loss_instrument(vw, bot_h, st["loss_db"], st["dz_ohm"], st["k_rough"], t)

    canvas.paste(top_im, (0, 0))
    canvas.paste(bot_im, (0, top_h + 10))
    dc = ImageDraw.Draw(canvas)
    dc.rectangle((0, top_h, vw, top_h + 10), fill=(12, 20, 32))
    dc.line((0, top_h + 5, vw, top_h + 5), fill=CYAN, width=2)
    return canvas


# =============================================================================
# 6. ACT 2B: 5000x FE-SEM ROUGH ANCHOR TEETH + 16 GHz SKIN-DEPTH LOSS
# =============================================================================
def render_act2b_sem_roughness_bench(vw: int, vh: int, u: float, t: float) -> Image.Image:
    top_h = int(vh * 0.55)
    bot_h = vh - top_h - 10
    canvas = Image.new("RGB", (vw, vh), (8, 12, 20))

    top_im = load_viewport_crop("uhdi_s3_trap2_rough_tooth_sem.png", vw, top_h, cy_frac=0.52, zoom=lerp(1.02, 1.08, u))
    def _skin_line(gd, s):
        # Glow right along the jagged copper-dielectric skin-depth interface!
        y_if = int(top_h * 0.56 * s)
        gd.line((int(20 * s), y_if, int((vw - 20) * s), y_if), fill=RED, width=max(3, int(9 * s)))
    top_im = add_glow_layer(top_im, _skin_line, blur_r=10.0, gain=0.72)

    dt = ImageDraw.Draw(top_im)
    draw_pill_vfx(dt, 18, 16, "5000x FE-SEM · STD FOIL DENDRITIC TEETH VS 0.54 um SKIN!",
                  bg=(52, 10, 16), fg=RED, outline=RED, font=F(MONO_B, 14))
    draw_pill_vfx(dt, 18, top_h - 52, "SKIN DEPTH 0.54 um @ 16 GHz -> Kr = 1.89x LOSS PENALTY!",
                  bg=(52, 10, 16), fg=AMBER, outline=AMBER, font=F(MONO_B, 13))
    if u > 0.25:
        draw_optical_loupe(top_im, src_xy=(int(vw * 0.42), int(top_h * 0.56)),
                           dst_xy=(int(vw * 0.80), int(top_h * 0.30)), radius=86, zoom=2.2,
                           rim_col=RED, label="2.2x 5 um TEETH")
    draw_microscope_scalebar(ImageDraw.Draw(top_im), vw - 18, top_h - 18, 120, "5 um", "5000x SEM")

    bot_im = render_vna_loss_instrument(vw, bot_h, 10.63, 9.6, 1.89, t)
    canvas.paste(top_im, (0, 0))
    canvas.paste(bot_im, (0, top_h + 10))
    dc = ImageDraw.Draw(canvas)
    dc.rectangle((0, top_h, vw, top_h + 10), fill=(12, 20, 32))
    dc.line((0, top_h + 5, vw, top_h + 5), fill=RED, width=2)
    return canvas


# =============================================================================
# 7. ACT 3: 3-SPECIMEN REAL FAB FORENSIC TURRET (500x -> 5000x SEM -> 1000x)
# =============================================================================
def render_act3_forensic_specimen(vw: int, vh: int, trap_idx: int, u: float, t: float) -> Image.Image:
    zoom = lerp(1.02, 1.07, u)
    if trap_idx == 0:
        im = load_viewport_crop("uhdi_s2_overetch_top_macro.png", vw, vh, cy_frac=0.50, zoom=zoom)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((int(vw * 0.46), int(vh * 0.38), int(vw * 0.72), int(vh * 0.64)),
                            radius=12, outline=RED, width=3)
        draw_pill_vfx(d, 20, vh - 56, "25/25 um < 50 um SUBTRACTIVE FLOOR -> ACID OPEN CIRCUIT!",
                      bg=(52, 10, 16), fg=RED, outline=RED, font=F(MONO_B, 14))
        if u > 0.25:
            draw_optical_loupe(im, src_xy=(int(vw * 0.58), int(vh * 0.50)),
                               dst_xy=(int(vw * 0.80), int(vh * 0.22)), radius=100, zoom=2.2,
                               rim_col=RED, label="2.2x OPEN TRACE")
        draw_microscope_scalebar(ImageDraw.Draw(im), vw - 20, vh - 18, 120, "50 um", "500x AOI")
        return im

    if trap_idx == 1:
        im = load_viewport_crop("uhdi_s3_trap2_rough_tooth_sem.png", vw, vh, cy_frac=0.52, zoom=zoom)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((int(vw * 0.14), int(vh * 0.46), int(vw * 0.86), int(vh * 0.66)),
                            radius=12, outline=AMBER, width=3)
        draw_pill_vfx(d, 20, vh - 56, "5000x FE-SEM: DENDRITIC TEETH -> Kr 1.89x @ 16 GHz!",
                      bg=(52, 10, 16), fg=AMBER, outline=AMBER, font=F(MONO_B, 14))
        if u > 0.25:
            draw_optical_loupe(im, src_xy=(int(vw * 0.34), int(vh * 0.56)),
                               dst_xy=(int(vw * 0.80), int(vh * 0.22)), radius=100, zoom=2.2,
                               rim_col=AMBER, label="2.2x NODULES")
        draw_microscope_scalebar(ImageDraw.Draw(im), vw - 20, vh - 18, 120, "5 um", "5000x SEM")
        return im

    im = load_viewport_crop("uhdi_s3_trap3_uv_via_glass_sem.png", vw, vh, cy_frac=0.50, zoom=zoom)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((int(vw * 0.26), int(vh * 0.26), int(vw * 0.74), int(vh * 0.74)),
                        radius=12, outline=RED, width=3)
    draw_pill_vfx(d, 20, vh - 56, "COARSE 2116 GLASS DEFLECTS 355 nm UV LASER -> CRACKS!",
                  bg=(52, 10, 16), fg=RED, outline=RED, font=F(MONO_B, 14))
    if u > 0.25:
        draw_optical_loupe(im, src_xy=(int(vw * 0.58), int(vh * 0.56)),
                           dst_xy=(int(vw * 0.80), int(vh * 0.22)), radius=100, zoom=2.2,
                           rim_col=RED, label="2.2x VIA CRACK")
    draw_microscope_scalebar(ImageDraw.Draw(im), vw - 20, vh - 18, 120, "25 um", "1000x XSEC")
    return im


# =============================================================================
# 8. ACT 4A: 3-STEP VERIFIED REAL-LAB UHDI ECO WORKSTATION (Synced CASE-21)
# =============================================================================
def render_act4a_eco_stage(vw: int, vh: int, step_idx: int, u: float, t: float) -> Image.Image:
    if step_idx == 0:
        # ECO #1: 1000x pixel-locked trapezoid -> 88 deg vertical mSAP cross-section!
        p0 = load_viewport_crop("uhdi_s2_trapezoid_cross_sec.png", vw, vh, cy_frac=0.52, zoom=1.04)
        p1 = load_viewport_crop("uhdi_s4_msap_rect_cross_sec.png", vw, vh, cy_frac=0.52, zoom=1.04)
        im = Image.blend(p0, p1, u)
        d = ImageDraw.Draw(im)
        draw_pill_vfx(d, 18, 18, "ECO #1 · 20 um mSAP SEED PLATING -> 88 deg VERTICAL WALLS!",
                      bg=(48, 24, 8), fg=AMBER, outline=AMBER, font=F(MONO_B, 14))
        draw_pill_vfx(d, 18, vh - 56, "dZ0 +9.6->+3.8 Ohm · 3 TRK/CH · 2116 GLASS STILL WARNS!",
                      bg=(48, 24, 8), fg=AMBER, outline=AMBER, font=F(MONO_B, 13))
        if u > 0.35:
            draw_optical_loupe(im, src_xy=(int(vw * 0.50), int(vh * 0.50)),
                               dst_xy=(int(vw * 0.80), int(vh * 0.22)), radius=98, zoom=2.2,
                               rim_col=AMBER, label="2.2x 88 deg WALL")
        draw_microscope_scalebar(ImageDraw.Draw(im), vw - 18, vh - 18, 120, "25 um", "1000x ECO 1")
        return im

    if step_idx == 1:
        # ECO #2: 5000x FE-SEM pixel-locked rough teeth -> smooth 15 um mSAP seed!
        p0 = load_viewport_crop("uhdi_s3_trap2_rough_tooth_sem.png",  vw, vh, cy_frac=0.52, zoom=1.04)
        p1 = load_viewport_crop("uhdi_s3_trap2_smooth_msap_sem.png",  vw, vh, cy_frac=0.52, zoom=1.04)
        im = Image.blend(p0, p1, u)
        d = ImageDraw.Draw(im)
        draw_pill_vfx(d, 18, 18, "ECO #2 · 15 um mSAP SMOOTH SEED -> Kr 1.89x -> 1.23x!",
                      bg=(24, 14, 48), fg=VIOLET, outline=VIOLET, font=F(MONO_B, 14))
        draw_pill_vfx(d, 18, vh - 56, "dZ0 +1.9 Ohm · SAVES -3.96 dB VS 15 um SUBTRACTIVE!",
                      bg=(14, 34, 44), fg=CYAN, outline=CYAN, font=F(MONO_B, 13))
        if u > 0.35:
            draw_optical_loupe(im, src_xy=(int(vw * 0.50), int(vh * 0.52)),
                               dst_xy=(int(vw * 0.80), int(vh * 0.22)), radius=98, zoom=2.2,
                               rim_col=CYAN, label="2.2x SMOOTH Cu")
        draw_microscope_scalebar(ImageDraw.Draw(im), vw - 18, vh - 18, 120, "5 um", "5000x ECO 2")
        return im

    # Rev B: 1000x pixel-locked glass-deflected UV microvia -> Glassless ABF GX92 clean 50 um UV microvia + VNA inset!
    p0 = load_viewport_crop("uhdi_s3_trap3_uv_via_glass_sem.png", vw, vh, cy_frac=0.50, zoom=1.04)
    p1 = load_viewport_crop("uhdi_s3_trap3_uv_via_abf_clean.png", vw, vh, cy_frac=0.50, zoom=1.04)
    im = Image.blend(p0, p1, u)
    st = blend_state("eco2", "revb", u)
    vna_in = render_vna_loss_instrument(380, 224, st["loss_db"], st["dz_ohm"], st["k_rough"], t)
    d = ImageDraw.Draw(im)
    ex0, ey0 = vw - 404, 70
    d.rounded_rectangle((ex0 - 4, ey0 - 4, ex0 + 384, ey0 + 228), radius=10, fill=(6, 10, 18), outline=GREEN, width=3)
    im.paste(vna_in, (ex0, ey0))
    d = ImageDraw.Draw(im)
    draw_pill_vfx(d, 18, 18, "REV B · GLASSLESS ABF GX92 + 50 um UV MICROVIA (AR 0.70)!",
                  bg=(8, 38, 24), fg=GREEN, outline=GREEN, font=F(MONO_B, 14))
    draw_pill_vfx(d, 18, vh - 56, "16 GHz LOSS 8.10 dB · 3 TRK/CH (3L) · 0 WARNINGS PASS!",
                  bg=(8, 38, 24), fg=GREEN, outline=GREEN, font=F(MONO_B, 13))
    draw_microscope_scalebar(d, vw - 18, vh - 18, 120, "25 um", "1000x REV B")
    return im


# =============================================================================
# 9. ACT 4B: PIXEL-LOCKED 1000x REAL X-SEC SPLIT-CALIPER (72 deg <-> 88 deg)
# =============================================================================
def render_split_caliper_uhdi(bad_im: Image.Image, good_im: Image.Image, split_frac: float) -> Image.Image:
    sx = int(clamp(split_frac, 0.08, 0.92) * W)
    out = good_im.copy()
    out.paste(bad_im.crop((0, 0, sx, H)), (0, 0))
    d = ImageDraw.Draw(out)
    d.line((sx, 330, sx, 1378), fill=CYAN, width=4)
    d.rounded_rectangle((sx - 58, 822, sx + 58, 868), radius=12, fill=(10, 18, 30), outline=CYAN, width=2)
    d.text((sx - 44, 836), "< SLIDE >", font=F(MONO_B, 15), fill=WHITE)
    if sx > 290:
        draw_pill_vfx(d, 54, 348, "REV A: 72 deg SUBTRACTIVE", bg=(52, 10, 16), fg=RED, outline=RED, font=F(MONO_B, 14))
    if sx < W - 360:
        rb_txt = "REV B: 88 deg mSAP PASS!"
        rb_w = d.textbbox((0, 0), rb_txt, font=F(MONO_B, 14))[2] + 24
        draw_pill_vfx(d, W - 54 - rb_w, 348, rb_txt, bg=(8, 38, 24), fg=GREEN, outline=GREEN, font=F(MONO_B, 14))
    if split_frac < 0.44:
        draw_optical_loupe(out, src_xy=(540, 960), dst_xy=(260, 560), radius=110, zoom=2.2,
                           rim_col=GREEN, label="2.2x 88 deg mSAP")
    return out
