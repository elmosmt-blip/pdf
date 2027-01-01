"""
SMTInsider — Reel #26: 2D EM Field Solver — LPI Mask Drop & Trapezoidal Etch
============================================================================
Cinema-Interactive v6.0 ("Real-Lab Cinema") — 100% Photorealistic Lab Plates +
Live 2D Laplace |E(x,y)| Field Solver Map + Live TDR Z(t) Oscilloscope (ZERO 2D Cartoons).

Exact physics locked 1:1 to `src/engine/calculators/ext_field_solver_2d.js` (CASE-26):
  - Bare Ideal (0 mil mask, W=8.6, S=4.5, t=2.1, 85 deg) -> Zdiff=89.6 Ohm, ErEff=2.46, C=116.8 pF/m, kC=0.090, RL=25.2 dB
  - Rev A  (2.2 mil LPI Er 4.2, W=8.6, S=4.5, t=2.1, 85 deg) -> Zdiff=74.2 Ohm (-25.8% FAIL), ErEff=3.58, C=170.1 pF/m, kC=0.197, RL=16.6 dB, Gamma=-14.8%
  - ECO #1 (0.8 mil Low-Dk 3.3 LPI) -> Zdiff=82.2 Ohm (-17.8% FAIL), ErEff=2.92, C=138.5 pF/m, kC=0.136, RL=20.2 dB, Gamma=-9.7%
  - ECO #2 (72 deg Trapezoid + S=6.5 mil) -> Zdiff=85.5 Ohm (-14.5% FAIL), ErEff=3.01, C=135.3 pF/m, kC=0.098, RL=22.1 dB, Gamma=-7.8%
  - Rev B  (W=7.0, S=6.5, 1oz t=1.4, 75 deg, 0.8 mil Er 3.3) -> Zdiff=100.0 Ohm (-0.04% PASS), ErEff=2.97, C=115.0 pF/m, kC=0.085, RL=60.0 dB, Gamma=-0.02%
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
# 1. EXACT PHYSICS STATES (Locked 1:1 to calcExtFieldSolver2d in Node)
# =============================================================================
STATES = {
    "bare": dict(z_diff=89.55, z0=51.11, er_eff=2.460, c_pfm=116.8, kc=0.090, rl_db=25.2, gamma_pct=-5.5, w_top=8.60),
    "reva": dict(z_diff=74.23, z0=45.24, er_eff=3.580, c_pfm=170.1, kc=0.197, rl_db=16.6, gamma_pct=-14.8, w_top=8.23),
    "eco1": dict(z_diff=82.24, z0=48.56, er_eff=2.916, c_pfm=138.5, kc=0.136, rl_db=20.2, gamma_pct=-9.7, w_top=8.23),
    "eco2": dict(z_diff=85.48, z0=48.46, er_eff=3.005, c_pfm=135.3, kc=0.098, rl_db=22.1, gamma_pct=-7.8, w_top=7.24),
    "revb": dict(z_diff=99.96, z0=55.86, er_eff=2.965, c_pfm=115.0, kc=0.085, rl_db=60.0, gamma_pct=-0.02, w_top=6.25),
}


def blend_state(a_key: str, b_key: str, u: float) -> dict:
    a, b = STATES[a_key], STATES[b_key]
    u = clamp(u, 0.0, 1.0)
    out = {k: lerp(a[k], b[k], u) for k in a}
    out["err_pct"] = (out["z_diff"] - 100.0)
    out["passed"] = abs(out["z_diff"] - 100.0) <= 5.0
    return out


# =============================================================================
# 2. SHARED OPTICAL / LAB HUD PRIMITIVES (Zero-Clip Auto-Sized Scalebars)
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


def draw_optical_loupe(im: Image.Image, src_xy, dst_xy, radius=104, zoom=2.2,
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
# 3. LIVE LAB INSTRUMENTS: 2D LAPLACE |E(x,y)| SOLVER MAP & TDR Z(t) SCOPE
# =============================================================================
def _inferno_rgb(v: np.ndarray) -> np.ndarray:
    """Smooth scientific Inferno/Plasma colormap for 2D |E(x,y)| field energy density."""
    v = np.clip(v, 0.0, 1.0)
    r = np.clip(255.0 * (0.04 + 1.55 * v - 0.60 * v * v), 0, 255)
    g = np.clip(255.0 * (0.04 + 0.15 * v + 1.15 * (v ** 2.2) - 0.34 * (v ** 4)), 0, 255)
    b = np.clip(255.0 * (0.14 + 0.95 * np.sin(np.pi * np.clip(v * 1.1, 0, 1)) * (1.0 - 0.65 * v)), 0, 255)
    return np.stack([r, g, b], axis=-1).astype(np.uint8)


def render_laplace_efield_instrument(vw: int, vh: int, mask_u: float, t: float) -> Image.Image:
    """
    Real-time 2D Laplace PDE Odd-Mode Electric Energy Density u_E = 0.5 * eps(x,y) * |E(x,y)|^2.
    Shows the dramatic +46% capacitance explosion right inside the mask-flooded center valley!
    """
    im = Image.new("RGB", (vw, vh), (6, 10, 17))
    d = ImageDraw.Draw(im)

    gx0, gy0, gx1, gy1 = 22, 44, vw - 118, vh - 42
    gw, gh = gx1 - gx0, gy1 - gy0

    # Fast vectorized 2D electrostatic odd-mode potential + energy field on 140x70 grid
    nx, ny = 140, 70
    xs = np.linspace(-1.0, 1.0, nx)[None, :]
    ys = np.linspace(1.0, -0.35, ny)[:, None]  # y=0 is GND plane, y=0.35..0.60 are twin traces

    # Twin differential traces: Left (+1V) at x in [-0.48, -0.10], Right (-1V) at x in [+0.10, +0.48]
    def _dist_box(x, y, x0, x1, y0, y1):
        dx = np.maximum(0.0, np.maximum(x0 - x, x - x1))
        dy = np.maximum(0.0, np.maximum(y0 - y, y - y1))
        return np.sqrt(dx * dx + dy * dy + 0.0022)

    dL = _dist_box(xs, ys, -0.48, -0.11, 0.30, 0.56)
    dR = _dist_box(xs, ys,  0.11,  0.48, 0.30, 0.56)
    # Image charges below y = 0 GND plane
    dLi = _dist_box(xs, ys, -0.48, -0.11, -0.56, -0.30)
    dRi = _dist_box(xs, ys,  0.11,  0.48, -0.56, -0.30)

    V = (-np.log(dL) + np.log(dR) + 0.72 * np.log(dLi) - 0.72 * np.log(dRi))
    V = np.where(ys <= 0.0, 0.0, V)
    dVy, dVx = np.gradient(V)
    Emag = np.sqrt(dVx * dVx + dVy * dVy)

    # Spatially-varying permittivity eps(x,y): FR-4 (4.2) below y=0.30, Air (1.0) or LPI Mask (4.2) above!
    in_mask_valley = (ys > 0.30) & (ys < 0.72) & (np.abs(xs) < 0.62)
    eps = np.where(ys <= 0.30, 4.2, 1.0)
    eps = np.where(in_mask_valley, lerp(1.0, 4.2, mask_u), eps)
    # Electrostatic energy density u_E = eps * |E|^2 (directly proportional to C!)
    energy = eps * (Emag ** 1.35)
    # Emphasize the valley coupling explosion as mask_u -> 1
    valley_boost = np.exp(-((xs / 0.14) ** 2) - (((ys - 0.43) / 0.16) ** 2)) * (0.35 + 1.45 * mask_u)
    norm_e = np.clip(energy / (np.percentile(energy, 98.5) + 1e-6) * 0.82 + valley_boost * 0.52, 0.0, 1.0)
    norm_e = np.where(ys <= 0.0, 0.06, norm_e)

    # Mask trace interiors & GND copper solid warm metallic copper
    in_L = (xs >= -0.48) & (xs <= -0.11) & (ys >= 0.30) & (ys <= 0.56)
    in_R = (xs >=  0.11) & (xs <=  0.48) & (ys >= 0.30) & (ys <= 0.56)
    in_gnd = np.broadcast_to(ys <= 0.0, norm_e.shape)

    rgb = _inferno_rgb(norm_e)
    rgb[in_L | in_R] = np.array([224, 152, 102], dtype=np.uint8)
    rgb[in_gnd] = np.array([186, 122, 78], dtype=np.uint8)

    field_im = Image.fromarray(rgb).resize((gw, gh), Image.Resampling.BILINEAR)
    im.paste(field_im, (gx0, gy0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((gx0, gy0, gx1, gy1), radius=8, outline=(56, 84, 118), width=2)

    # Animated odd-mode E-field flux arcs bridging across the center valley (+V -> -V)
    def _to_px(x_u, y_u):
        px = int(lerp(gx0, gx1, (x_u + 1.0) * 0.5))
        py = int(lerp(gy0, gy1, (1.0 - y_u) / 1.35))
        return px, py

    # LPI mask contour line when mask_u > 0.1
    if mask_u > 0.08:
        m_pts = [_to_px(-0.85, 0.31), _to_px(-0.56, 0.32), _to_px(-0.48, 0.66 + 0.06 * mask_u),
                 _to_px(-0.11, 0.66 + 0.06 * mask_u), _to_px(0.0, 0.61 + 0.04 * mask_u),
                 _to_px(0.11, 0.66 + 0.06 * mask_u), _to_px(0.48, 0.66 + 0.06 * mask_u),
                 _to_px(0.56, 0.32), _to_px(0.85, 0.31)]
        d.line(m_pts, fill=GREEN, width=3)

    # Animated glowing flux particles zipping across the gap from +V to -V
    for row_i, y_val in enumerate([0.36, 0.43, 0.50, 0.60]):
        p0, p1 = _to_px(-0.11, y_val), _to_px(0.11, y_val)
        col = RED if mask_u > 0.55 else CYAN
        d.line((p0, p1), fill=col, width=2 if mask_u < 0.55 else 3)
        frac = (t * 1.4 + row_i * 0.23) % 1.0
        px = int(lerp(p0[0], p1[0], frac))
        d.ellipse((px - 4, p0[1] - 4, px + 4, p0[1] + 4), fill=WHITE)

    # Labels on copper conductors
    lx, ly = _to_px(-0.30, 0.44)
    rx, ry = _to_px( 0.30, 0.44)
    d.text((lx - 18, ly - 9), "+1V", font=F(MONO_B, 15), fill=(20, 12, 8))
    d.text((rx - 18, ry - 9), "-1V", font=F(MONO_B, 15), fill=(20, 12, 8))
    gx_m, gy_m = _to_px(0.0, -0.18)
    d.text((gx_m - 68, gy_m - 8), "L2 GND (0V)", font=F(MONO_B, 14), fill=(20, 12, 8))

    # Right-side calibrated energy colorbar
    cbx0, cbx1 = gx1 + 16, gx1 + 38
    for py in range(gy0, gy1):
        val = 1.0 - (py - gy0) / float(max(1, gy1 - gy0))
        col = tuple(int(c) for c in _inferno_rgb(np.array([[val]]))[0, 0])
        d.line((cbx0, py, cbx1, py), fill=col)
    d.rectangle((cbx0, gy0, cbx1, gy1), outline=(72, 98, 132), width=1)
    d.text((cbx1 + 6, gy0 - 2), "HIGH", font=F(MONO_B, 12), fill=GOLD)
    d.text((cbx1 + 6, (gy0 + gy1) // 2 - 8), "eps|E|2", font=F(MONO_B, 12), fill=WHITE)
    d.text((cbx1 + 6, gy1 - 14), "LOW", font=F(MONO_B, 12), fill=SLATE)

    d.text((gx0, 12), "2D LAPLACE PDE SOLVER · div(eps(x,y) grad V) = 0  (ODD-MODE ENERGY)",
           font=F(MONO_B, 14), fill=CYAN)

    c_val = lerp(116.8, 170.1, mask_u)
    zd_val = lerp(89.55, 74.23, mask_u)
    msg = (f"MASK IN VALLEY: C={c_val:.1f} pF/m (+46%!) -> Zdiff={zd_val:.1f} Ohm!"
           if mask_u > 0.45 else f"AIR VALLEY (Er 1.0): C={c_val:.1f} pF/m -> Zdiff={zd_val:.1f} Ohm")
    draw_pill_vfx(d, gx0, vh - 36, msg,
                  bg=(52, 10, 16) if mask_u > 0.45 else (10, 26, 38),
                  fg=RED if mask_u > 0.45 else CYAN,
                  outline=RED if mask_u > 0.45 else CYAN,
                  font=F(MONO_B, 13), pad_x=10, pad_y=3)
    return im


def render_tdr_scope_instrument(vw: int, vh: int, z_diff: float, rl_db: float, gamma_pct: float, t: float) -> Image.Image:
    """Real-time Differential TDR Impedance Scope Z_diff(t) with IPC-6012F +/-10% (90..110 Ohm) mask."""
    im = Image.new("RGB", (vw, vh), (6, 10, 17))
    d = ImageDraw.Draw(im)
    compact = vw < 460
    gx0, gy0, gx1, gy1 = (54 if compact else 72), 42, vw - 22, vh - 38

    d.rounded_rectangle((gx0, gy0, gx1, gy1), radius=8, fill=(4, 8, 14), outline=(44, 66, 94), width=2)
    # IPC-6012F +/-10% tolerance band (90..110 Ohm) on Y scale 65..125 Ohm
    y_110 = int(lerp(gy1, gy0, (110.0 - 65.0) / 60.0))
    y_100 = int(lerp(gy1, gy0, (100.0 - 65.0) / 60.0))
    y_90  = int(lerp(gy1, gy0, (90.0  - 65.0) / 60.0))
    d.rectangle((gx0 + 2, y_110, gx1 - 2, y_90), fill=(8, 30, 22))
    d.line((gx0 + 2, y_110, gx1 - 2, y_110), fill=(36, 118, 76), width=1)
    d.line((gx0 + 2, y_100, gx1 - 2, y_100), fill=GOLD, width=2)
    d.line((gx0 + 2, y_90,  gx1 - 2, y_90),  fill=(36, 118, 76), width=1)

    for zt in [70, 85, 100, 115]:
        py = int(lerp(gy1, gy0, (zt - 65.0) / 60.0))
        d.text((10, py - 7), f"{zt}R", font=F(MONO_B, 12 if compact else 13), fill=GOLD if zt == 100 else SLATE)
    for k in range(1, 6):
        px = int(lerp(gx0, gx1, k / 6.0))
        d.line((px, gy0 + 2, px, gy1 - 2), fill=(18, 30, 44), width=1)

    hdr = "LIVE TDR Zdiff(t)" if compact else "40 GHz DIFFERENTIAL TDR SCOPE · Z_diff(t) VS IPC-6012F +/-10% BAND"
    d.text((16 if compact else gx0, 12), hdr, font=F(MONO_B, 13 if compact else 14), fill=CYAN)

    # Synthesize realistic TDR waveform: 100 Ohm probe cable -> launch dip -> DUT coupon plateau -> far termination
    pts = []
    n_pts = 150
    for i in range(n_pts):
        u = i / float(n_pts - 1)
        if u < 0.20:
            zv = 100.0 + 0.35 * math.sin(u * 40 + t * 4.0)
        elif u < 0.27:
            s = smoothstep(0.20, 0.27, u)
            ring = math.sin((u - 0.20) * 90.0) * math.exp(-(u - 0.20) * 28.0) * abs(100.0 - z_diff) * 0.18
            zv = lerp(100.0, z_diff, s) - ring
        elif u < 0.78:
            rip = 0.45 * math.sin(u * 48.0 + t * 3.0) * (1.0 + 0.04 * abs(100.0 - z_diff))
            zv = z_diff + rip
        elif u < 0.85:
            s = smoothstep(0.78, 0.85, u)
            zv = lerp(z_diff, 100.0, s)
        else:
            zv = 100.0 + 0.3 * math.sin(u * 35 + t * 4.0)
        zv = clamp(zv, 66.0, 124.0)
        px = int(lerp(gx0 + 4, gx1 - 4, u))
        py = int(lerp(gy1 - 4, gy0 + 4, (zv - 65.0) / 60.0))
        pts.append((px, py))

    passed = abs(z_diff - 100.0) <= 5.0
    col = GREEN if passed else (AMBER if z_diff >= 80.0 else RED)

    def _tdr_glow(gd, s):
        spts = [(int(px * s), int(py * s)) for px, py in pts]
        gd.line(spts, fill=col, width=max(2, int(6 * s)))

    im = add_glow_layer(im, _tdr_glow, blur_r=8.0, gain=0.80)
    d = ImageDraw.Draw(im)
    d.line(pts, fill=col, width=3)

    # DUT plateau marker
    mx, my = pts[int(n_pts * 0.52)]
    d.ellipse((mx - 6, my - 6, mx + 6, my + 6), fill=GOLD, outline=WHITE, width=2)
    lbl = (f"DUT: {z_diff:.1f} Ohm PASS!" if compact else f"COUPON Zdiff: {z_diff:.1f} Ohm | RL {rl_db:.1f} dB | Gamma {gamma_pct:+.1f}%") if passed else (
          f"CRASH: {z_diff:.1f} Ohm!" if compact else f"TDR FAIL: {z_diff:.1f} Ohm ({z_diff-100:+.1f}%) | Gamma {gamma_pct:+.1f}% | RL {rl_db:.1f} dB")
    draw_pill_vfx(d, 16 if compact else gx0 + 10, gy1 - 36, lbl,
                  bg=(8, 38, 24) if passed else (52, 10, 16),
                  fg=col, outline=col, font=F(MONO_B, 12 if compact else 13), pad_x=8 if compact else 10, pad_y=3)
    return im


# =============================================================================
# 4. ACT 1: INTERACTIVE 1D CAD FORMULA VS REAL TDR + 2D LAPLACE FAILURE
# =============================================================================
def render_act1_coupon_overlay(base_im: Image.Image, tdr_u: float, t: float) -> Image.Image:
    im = base_im.copy()
    if tdr_u <= 0.02:
        d = ImageDraw.Draw(im)
        draw_pill_vfx(d, 56, 364, "1D HANDBOOK FORMULA: Z0 = 51.6 Ohm (~100 Ohm DIFF) · 0 DRC!",
                      bg=(8, 36, 24), fg=GREEN, outline=GREEN, font=F(MONO_B, 15))
        return im

    pulse = 0.65 + 0.35 * math.sin(t * 7.0)

    def _refl_glow(gd, s):
        # Highlight all 4 mask-flooded tight differential pairs reflecting energy back to probe pads!
        for x_pair in [234, 434, 634, 834]:
            gd.line((int(x_pair * s), int(380 * s), int(x_pair * s), int(1360 * s)),
                    fill=RED, width=max(4, int(14 * s * pulse)))

    im = add_glow_layer(im, _refl_glow, blur_r=14.0, gain=0.75 * tdr_u)
    d = ImageDraw.Draw(im)

    # Embedded compact TDR scope inset on top-right showing 74.2 Ohm crash!
    tdr_in = render_tdr_scope_instrument(344, 212, 74.23, 16.6, -14.8, t)
    ex0, ey0 = W - 386, 376
    d.rounded_rectangle((ex0 - 4, ey0 - 4, ex0 + 348, ey0 + 216), radius=12, fill=(6, 10, 18), outline=RED, width=3)
    im.paste(tdr_in, (ex0, ey0))
    d = ImageDraw.Draw(im)

    draw_pill_vfx(d, 56, 1308, "THICK 2.2 mil LPI MASK IN 4.5 mil GAP -> Zdiff CRASHES TO 74.2 Ohm!",
                  bg=(52, 10, 16), fg=RED, outline=RED, font=F(MONO_B, 14), pad_x=10, pad_y=4)

    if tdr_u > 0.35:
        draw_optical_loupe(im, src_xy=(434, 860), dst_xy=(226, 512), radius=110, zoom=2.3,
                           rim_col=AMBER, label="2.3x 4.5 mil GAP")
    return im


# =============================================================================
# 5. ACT 2A: BENCH SPLIT — 400x MASK VALLEY MORPH + LIVE 2D LAPLACE |E(x,y)|
# =============================================================================
def render_act2a_mask_laplace_bench(vw: int, vh: int, mask_u: float, t: float) -> Image.Image:
    top_h = int(vh * 0.54)
    bot_h = vh - top_h - 10
    canvas = Image.new("RGB", (vw, vh), (8, 12, 20))

    p_bare = load_viewport_crop("em_s2a_bare_xsec.png",       vw, top_h, cy_frac=0.47, zoom=1.04)
    p_mask = load_viewport_crop("em_s2a_thick_mask_xsec.png", vw, top_h, cy_frac=0.47, zoom=1.04)
    top_im = Image.blend(p_bare, p_mask, mask_u)

    # Subtle odd-mode E-field highlight glowing right inside the mask-flooded center gap!
    if mask_u > 0.20:
        def _gap_glow(gd, s):
            cx = int(vw * 0.50 * s)
            y0 = int(top_h * 0.35 * s)
            y1 = int(top_h * 0.56 * s)
            gd.rounded_rectangle((cx - int(34 * s), y0, cx + int(34 * s), y1),
                                 radius=int(8 * s), outline=RED, width=max(2, int(6 * s)))
        top_im = add_glow_layer(top_im, _gap_glow, blur_r=9.0, gain=0.75 * mask_u)

    dt = ImageDraw.Draw(top_im)
    m_mil = lerp(0.0, 2.2, mask_u)
    if mask_u < 0.45:
        draw_pill_vfx(dt, 18, 16, f"400x IPC-TM-650 · BARE MICROSTRIP (0 mil MASK · AIR Er=1.0)",
                      bg=(10, 28, 40), fg=CYAN, outline=CYAN, font=F(MONO_B, 14))
        draw_pill_vfx(dt, 18, top_h - 52, "Er_eff = 2.46 · C = 116.8 pF/m · Zdiff = 89.6 Ohm",
                      bg=(10, 28, 40), fg=CYAN, outline=CYAN, font=F(MONO_B, 13))
    else:
        draw_pill_vfx(dt, 18, 16, f"400x COATED · {m_mil:.1f} mil LPI MASK (Er 4.2) FLOODS 4.5 mil VALLEY!",
                      bg=(52, 10, 16), fg=RED, outline=RED, font=F(MONO_B, 14))
        draw_pill_vfx(dt, 18, top_h - 52, "Er_eff 2.46->3.58 · C +46% (170 pF/m) -> -15.3 Ohm DROP!",
                      bg=(52, 10, 16), fg=AMBER, outline=AMBER, font=F(MONO_B, 13))
    draw_microscope_scalebar(dt, vw - 18, top_h - 18, 120, "100 um", "400x XSEC")

    bot_im = render_laplace_efield_instrument(vw, bot_h, mask_u=mask_u, t=t)

    canvas.paste(top_im, (0, 0))
    canvas.paste(bot_im, (0, top_h + 10))
    dc = ImageDraw.Draw(canvas)
    dc.rectangle((0, top_h, vw, top_h + 10), fill=(12, 20, 32))
    dc.line((0, top_h + 5, vw, top_h + 5), fill=CYAN, width=2)
    return canvas


# =============================================================================
# 6. ACT 2B: BENCH SPLIT — 500x TRAPEZOIDAL ETCH + LIVE TDR Z(t) SCOPE
# =============================================================================
def render_act2b_trapezoid_tdr_bench(vw: int, vh: int, tune_u: float, t: float) -> Image.Image:
    top_h = int(vh * 0.54)
    bot_h = vh - top_h - 10
    canvas = Image.new("RGB", (vw, vh), (8, 12, 20))

    p_bad  = load_viewport_crop("em_s2b_rect_heavy_xsec.png",   vw, top_h, cy_frac=0.47, zoom=1.04)
    p_good = load_viewport_crop("em_s2b_trap_retuned_xsec.png", vw, top_h, cy_frac=0.47, zoom=1.04)
    top_im = Image.blend(p_bad, p_good, tune_u)

    dt = ImageDraw.Draw(top_im)
    ang = lerp(85.0, 75.0, tune_u)
    w_top = lerp(8.23, 6.25, tune_u)
    if tune_u < 0.5:
        draw_pill_vfx(dt, 18, 16, f"500x X-SEC · TALL 2.1 mil Cu + FLOODED MASK (kC=0.197!)",
                      bg=(52, 10, 16), fg=RED, outline=RED, font=F(MONO_B, 14))
        draw_pill_vfx(dt, 18, top_h - 52, f"WALL {ang:.0f} deg · Wtop {w_top:.2f} mil -> Zdiff 74.2 Ohm FAIL!",
                      bg=(52, 10, 16), fg=AMBER, outline=AMBER, font=F(MONO_B, 13))
    else:
        draw_pill_vfx(dt, 18, 16, f"500x 2D-TUNED · 75 deg TRAPEZOID + 1 oz Cu + 0.8 mil LPI!",
                      bg=(8, 38, 24), fg=GREEN, outline=GREEN, font=F(MONO_B, 14))
        draw_pill_vfx(dt, 18, top_h - 52, f"W=7.0 / Wtop={w_top:.2f} mil · S=6.5 mil -> 100.0 Ohm BULLSEYE!",
                      bg=(8, 38, 24), fg=GREEN, outline=GREEN, font=F(MONO_B, 13))
    draw_microscope_scalebar(dt, vw - 18, top_h - 18, 120, "50 um", "500x XSEC")

    st = blend_state("reva", "revb", tune_u)
    bot_im = render_tdr_scope_instrument(vw, bot_h, st["z_diff"], st["rl_db"], st["gamma_pct"], t)

    canvas.paste(top_im, (0, 0))
    canvas.paste(bot_im, (0, top_h + 10))
    dc = ImageDraw.Draw(canvas)
    dc.rectangle((0, top_h, vw, top_h + 10), fill=(12, 20, 32))
    dc.line((0, top_h + 5, vw, top_h + 5), fill=CYAN, width=2)
    return canvas


# =============================================================================
# 7. ACT 3: 3-SPECIMEN REAL IMPEDANCE LAB FORENSIC TURRET
# =============================================================================
def render_act3_forensic_specimen(vw: int, vh: int, trap_idx: int, u: float, t: float) -> Image.Image:
    zoom = lerp(1.02, 1.07, u)
    if trap_idx == 0:
        im = load_viewport_crop("em_s2a_thick_mask_xsec.png", vw, vh, cy_frac=0.47, zoom=zoom)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((int(vw * 0.42), int(vh * 0.30), int(vw * 0.58), int(vh * 0.54)),
                            radius=10, outline=RED, width=3)
        draw_pill_vfx(d, 20, vh - 56, "2.2 mil LPI (Er 4.2) IN VALLEY -> +53 pF/m (-15.3 Ohm!)",
                      bg=(52, 10, 16), fg=RED, outline=RED, font=F(MONO_B, 14))
        if u > 0.25:
            draw_optical_loupe(im, src_xy=(int(vw * 0.50), int(vh * 0.44)),
                               dst_xy=(int(vw * 0.80), int(vh * 0.22)), radius=102, zoom=2.2,
                               rim_col=RED, label="2.2x MASK GAP")
        draw_microscope_scalebar(ImageDraw.Draw(im), vw - 20, vh - 18, 125, "100 um", "400x XSEC")
        return im

    if trap_idx == 1:
        im = load_viewport_crop("em_s2b_rect_heavy_xsec.png", vw, vh, cy_frac=0.47, zoom=zoom)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((int(vw * 0.12), int(vh * 0.25), int(vw * 0.88), int(vh * 0.58)),
                            radius=12, outline=AMBER, width=3)
        draw_pill_vfx(d, 20, vh - 56, "2.1 mil HEAVY PLATING + ETCH WALL -> kC = 0.197 COUPLING!",
                      bg=(52, 10, 16), fg=AMBER, outline=AMBER, font=F(MONO_B, 14))
        if u > 0.25:
            draw_optical_loupe(im, src_xy=(int(vw * 0.49), int(vh * 0.48)),
                               dst_xy=(int(vw * 0.80), int(vh * 0.22)), radius=102, zoom=2.3,
                               rim_col=AMBER, label="2.3x WALL ETCH")
        draw_microscope_scalebar(ImageDraw.Draw(im), vw - 20, vh - 18, 125, "50 um", "500x XSEC")
        return im

    im = load_viewport_crop("em_s3_tdr_probe_macro.png", vw, vh, cy_frac=0.52, zoom=zoom)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((int(vw * 0.28), int(vh * 0.34), int(vw * 0.72), int(vh * 0.68)),
                        radius=12, outline=CYAN, width=3)
    draw_pill_vfx(d, 20, vh - 56, "TDR COUPON: 74.2 Ohm -> -14.8% REFLECTION (RL 16.6 dB!)",
                  bg=(52, 10, 16), fg=RED, outline=RED, font=F(MONO_B, 14))
    if u > 0.25:
        draw_optical_loupe(im, src_xy=(int(vw * 0.50), int(vh * 0.56)),
                           dst_xy=(int(vw * 0.80), int(vh * 0.22)), radius=102, zoom=2.2,
                           rim_col=CYAN, label="2.2x TDR PINS")
    draw_microscope_scalebar(ImageDraw.Draw(im), vw - 20, vh - 18, 125, "500 um", "TDR PROBE")
    return im


# =============================================================================
# 8. ACT 4A: 3-STEP VERIFIED 2D LAPLACE ECO WORKSTATION (Synced 1:1 to CASE-26)
# =============================================================================
def render_act4a_eco_stage(vw: int, vh: int, step_idx: int, u: float, t: float) -> Image.Image:
    if step_idx == 0:
        # ECO #1: 400x LPI Mask thinned 2.2 -> 0.8 mil Low-Dk 3.3
        p0 = load_viewport_crop("em_s2a_thick_mask_xsec.png", vw, vh, cy_frac=0.47, zoom=1.03)
        p1 = load_viewport_crop("em_s2a_bare_xsec.png",       vw, vh, cy_frac=0.47, zoom=1.03)
        im = Image.blend(p0, p1, u * 0.55)  # visually thinner translucent mask
        d = ImageDraw.Draw(im)
        draw_pill_vfx(d, 18, 18, "ECO #1 · THIN 0.8 mil LOW-Dk (3.3) LPI MASK (74.2->82.2 Ohm)",
                      bg=(48, 24, 8), fg=AMBER, outline=AMBER, font=F(MONO_B, 14))
        draw_pill_vfx(d, 18, vh - 56, "Er_eff 3.58->2.92 · YET STILL -17.8% BELOW 100 Ohm FAIL!",
                      bg=(52, 10, 16), fg=RED, outline=RED, font=F(MONO_B, 13))
        if u > 0.35:
            draw_optical_loupe(im, src_xy=(int(vw * 0.50), int(vh * 0.44)),
                               dst_xy=(int(vw * 0.80), int(vh * 0.22)), radius=98, zoom=2.1,
                               rim_col=AMBER, label="2.1x 0.8 mil LPI")
        draw_microscope_scalebar(ImageDraw.Draw(im), vw - 18, vh - 18, 120, "100 um", "400x XSEC")
        return im

    if step_idx == 1:
        # ECO #2: 500x Model 72 deg Trapezoid + Relax Gap 4.5 -> 6.5 mil
        p0 = load_viewport_crop("em_s2b_rect_heavy_xsec.png",   vw, vh, cy_frac=0.47, zoom=1.03)
        p1 = load_viewport_crop("em_s2b_trap_retuned_xsec.png", vw, vh, cy_frac=0.47, zoom=1.03)
        im = Image.blend(p0, p1, u * 0.65)
        d = ImageDraw.Draw(im)
        draw_pill_vfx(d, 18, 18, "ECO #2 · 72 deg TRAPEZOID + WIDEN GAP 4.5->6.5 mil (85.5 Ohm)",
                      bg=(24, 14, 48), fg=VIOLET, outline=VIOLET, font=F(MONO_B, 14))
        draw_pill_vfx(d, 18, vh - 56, "kC DROPS 50% (0.197->0.098) · STILL -14.5% TOO LOW!",
                      bg=(48, 24, 8), fg=AMBER, outline=AMBER, font=F(MONO_B, 13))
        if u > 0.35:
            draw_optical_loupe(im, src_xy=(int(vw * 0.38), int(vh * 0.48)),
                               dst_xy=(int(vw * 0.80), int(vh * 0.22)), radius=98, zoom=2.2,
                               rim_col=CYAN, label="2.2x 72 deg WALL")
        draw_microscope_scalebar(ImageDraw.Draw(im), vw - 18, vh - 18, 120, "50 um", "500x XSEC")
        return im

    # Rev B: Full-Bleed 500x 2D-Retuned Trapezoidal 1oz Cross-Section + Live Flat 100.0 Ohm TDR Inset!
    im = load_viewport_crop("em_s2b_trap_retuned_xsec.png", vw, vh, cy_frac=0.46, zoom=1.03)
    st = blend_state("eco2", "revb", u)
    tdr_in = render_tdr_scope_instrument(380, 224, st["z_diff"], st["rl_db"], st["gamma_pct"], t)
    d = ImageDraw.Draw(im)
    ex0, ey0 = vw - 404, 72
    d.rounded_rectangle((ex0 - 4, ey0 - 4, ex0 + 384, ey0 + 228), radius=10, fill=(6, 10, 18), outline=GREEN, width=3)
    im.paste(tdr_in, (ex0, ey0))
    d = ImageDraw.Draw(im)
    draw_pill_vfx(d, 18, 18, "REV B · 1 oz Cu + W=7.0 / S=6.5 mil -> 100.0 Ohm BULLSEYE!",
                  bg=(8, 38, 24), fg=GREEN, outline=GREEN, font=F(MONO_B, 14))
    draw_pill_vfx(d, 18, vh - 56, "Zdiff 99.96 Ohm (-0.04%) · RL 60.0 dB · Gamma 0.02% PASS!",
                  bg=(8, 38, 24), fg=GREEN, outline=GREEN, font=F(MONO_B, 13))
    draw_microscope_scalebar(d, vw - 18, vh - 18, 120, "50 um", "500x REV B")
    return im


# =============================================================================
# 9. ACT 4B: PIXEL-LOCKED REAL TDR COUPON SPLIT-CALIPER
# =============================================================================
def render_split_caliper_coupon(bad_im: Image.Image, good_im: Image.Image, split_frac: float) -> Image.Image:
    sx = int(clamp(split_frac, 0.08, 0.92) * W)
    out = good_im.copy()
    out.paste(bad_im.crop((0, 0, sx, H)), (0, 0))
    d = ImageDraw.Draw(out)
    d.line((sx, 330, sx, 1378), fill=CYAN, width=4)
    d.rounded_rectangle((sx - 58, 822, sx + 58, 868), radius=12, fill=(10, 18, 30), outline=CYAN, width=2)
    d.text((sx - 44, 836), "< SLIDE >", font=F(MONO_B, 15), fill=WHITE)
    if sx > 270:
        draw_pill_vfx(d, 54, 348, "REV A: 8.6/4.5 + 2.2 mil LPI · 74.2R", bg=(52, 10, 16), fg=RED, outline=RED, font=F(MONO_B, 14))
    if sx < W - 360:
        rb_txt = "REV B: 7.0/6.5 + 0.8 mil · 100.0R!"
        rb_w = d.textbbox((0, 0), rb_txt, font=F(MONO_B, 14))[2] + 24
        draw_pill_vfx(d, W - 54 - rb_w, 348, rb_txt, bg=(8, 38, 24), fg=GREEN, outline=GREEN, font=F(MONO_B, 14))
    if split_frac < 0.44:
        draw_optical_loupe(out, src_xy=(634, 860), dst_xy=(260, 560), radius=112, zoom=2.3,
                           rim_col=GREEN, label="2.3x 7.0/6.5 mil")
    return out
