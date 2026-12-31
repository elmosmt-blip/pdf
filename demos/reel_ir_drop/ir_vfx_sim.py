#!/usr/bin/env python3
"""
ir_vfx_sim.py — 100% PHOTOREALISTIC Real-Lab Metallography, FLIR & Studio Macro VFX Engine (v2)
===============================================================================================
ZERO cartoon 2D shapes anywhere! Every single interactive simulator operates directly on real
high-resolution optical metallographs, IPC-TM-650 polished vertical cross-sections, FLIR ironbow
thermograms, and pixel-locked studio PCB macro plates, driven 1:1 by src/engine/calculators/ext_ir_planar_mag.js!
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


def draw_center(draw, cx, y, txt, font, fill=WHITE):
    bb = draw.textbbox((0, 0), txt, font=font)
    draw.text((cx - (bb[2] - bb[0]) // 2, y), txt, font=font, fill=fill)


def draw_pill_vfx(draw, x, y, txt, bg, fg=(8, 12, 18), font=None, px=12, py=5):
    font = font or F(MONO_B, 18)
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
                       radius: int = 142, mag: float = 2.2, ring_col=CYAN, label: str = "2.2x ZOOM") -> Image.Image:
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


# ==============================================================================
# EXACT PHYSICS ENGINE (1:1 PORT OF src/engine/calculators/ext_ir_planar_mag.js)
# ==============================================================================
def eval_pdn_physics(antipad_mm: float = 0.68, parallel_planes: float = 1.0,
                     via_count: int = 8, perf_frac: float = 0.50,
                     cu_oz: float = 2.0, i_load: float = 40.0, v_rail: float = 1.0,
                     pitch_mm: float = 0.80, plane_len_mm: float = 30.0, plane_w_mm: float = 20.0):
    rho_cu = 1.7241e-8 * (1.0 + 0.00393 * (55.0 - 20.0))
    cu_thick_m = cu_oz * 34.798e-6
    r_sheet = rho_cu / cu_thick_m
    r_sheet_mohm = r_sheet * 1000.0

    web_mm = max(0.0, pitch_mm - antipad_mm)
    web_merged = web_mm <= 0.04
    phi = min(0.96, (math.pi * (antipad_mm * 0.5) ** 2) / (pitch_mm ** 2))
    web_ratio = max(0.04, web_mm / pitch_mm)
    k_eff = 0.04 if web_merged else max(0.05, ((1.0 - phi) / (1.0 + phi)) * (web_ratio ** 0.35))
    penalty = 1.0 / k_eff

    squares = plane_len_mm / plane_w_mm
    r_solid = (r_sheet * squares) / max(1.0, parallel_planes)
    r_plane = r_solid * perf_frac * penalty + r_solid * (1.0 - perf_frac)

    r_in = 0.25e-3 * 0.5
    r_out = r_in + 25e-6
    via_area = math.pi * (r_out ** 2 - r_in ** 2)
    r_single_via = (rho_cu * 1.2e-3) / via_area
    crowd = min(2.2, 1.0 + 0.35 * math.sqrt(max(0.0, (r_plane * via_count) / r_single_via)))
    r_via_arr = (r_single_via / max(1, via_count)) * (1.0 + (crowd - 1.0) * 0.25)

    r_tot_mohm = (r_plane + r_via_arr) * 1000.0
    ir_drop_mv = i_load * r_tot_mohm
    plane_drop_mv = i_load * r_plane * 1000.0
    via_drop_mv = i_load * r_via_arr * 1000.0
    joule_w = (i_load ** 2) * (r_tot_mohm / 1000.0)
    avg_via_a = i_load / max(1, via_count)
    peak_via_a = avg_via_a * crowd
    eff_w = max(0.2, plane_w_mm * web_ratio)
    web_j = i_load / (eff_w * (cu_thick_m * 1000.0) * max(1.0, parallel_planes))
    v_die = max(0.0, v_rail - ir_drop_mv / 1000.0)

    return dict(
        r_sheet_mohm=r_sheet_mohm, web_mm=web_mm, web_merged=web_merged,
        penalty=penalty, r_tot_mohm=r_tot_mohm, ir_drop_mv=ir_drop_mv,
        ir_drop_pct=(ir_drop_mv / (v_rail * 1000.0)) * 100.0,
        plane_drop_mv=plane_drop_mv, via_drop_mv=via_drop_mv,
        joule_w=joule_w, avg_via_a=avg_via_a, peak_via_a=peak_via_a,
        crowd=crowd, web_j=web_j, v_die=v_die,
    )


def ironbow_rgb(u: np.ndarray) -> np.ndarray:
    u = np.clip(u, 0.0, 1.0)
    r = np.clip(np.interp(u, [0.0, 0.25, 0.55, 0.80, 1.0], [10, 95, 225, 255, 255]), 0, 255)
    g = np.clip(np.interp(u, [0.0, 0.25, 0.55, 0.80, 1.0], [12, 16,  52, 185, 252]), 0, 255)
    b = np.clip(np.interp(u, [0.0, 0.25, 0.55, 0.80, 1.0], [58, 138, 92,  24, 220]), 0, 255)
    return np.stack([r, g, b], axis=-1).astype(np.float32)


# ==============================================================================
# CACHED REAL PHOTOREALISTIC METALLOGRAPHY & MACRO PLATES (ZERO CARTOONS!)
# ==============================================================================
_CACHE = {}


def _load_full_9x16(name: str) -> Image.Image:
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


def _get_s2a_real_plates(pw: int, ph: int):
    """
    Loads our pixel-locked 500x optical metallography pair:
      - ir_s2a_clean_035.png  (solid gleaming 2 oz brushed copper + 20 small 0.35 mm holes)
      - ir_s2a_merged_077.png (exact same 20 gold vias with full exposed real woven FR-4!)
    Precomputes exact distance field d_min to all 20 real gold via centers for continuous live etching!
    """
    k = ("s2a", pw, ph)
    if k in _CACHE:
        return _CACHE[k]
    c_im = _load_full_9x16("ir_s2a_clean_035.png").crop((40, 550, 1040, 550 + ph)).resize((pw, ph), Image.Resampling.LANCZOS)
    m_im = _load_full_9x16("ir_s2a_merged_077.png").crop((40, 550, 1040, 550 + ph)).resize((pw, ph), Image.Resampling.LANCZOS)
    clean_arr = np.asarray(c_im, dtype=np.float32)
    merged_arr = np.asarray(m_im, dtype=np.float32)

    # Measured exact 5x4 real gold via centers mapped into the cropped viewport!
    sx, sy = pw / 1000.0, ph / 812.0
    cols = [(x - 40.0) * sx for x in (135.3, 337.8, 539.0, 743.1, 943.1)]
    rows = [(y - 550.0) * sy for y in (649.4, 857.4, 1063.2, 1270.0)]

    yy, xx = np.mgrid[0:ph, 0:pw].astype(np.float32)
    d_min = np.full((ph, pw), 1e9, dtype=np.float32)
    pinch_map = np.zeros((ph, pw), dtype=np.float32)
    for ry in rows:
        for cx in cols:
            d = np.sqrt((xx - cx) ** 2 + (yy - ry) ** 2)
            d_min = np.minimum(d_min, d)
        for c in range(4):
            mx = 0.5 * (cols[c] + cols[c + 1])
            pinch_map = np.maximum(pinch_map, np.exp(-(((xx - mx) / 36.0) ** 2 + ((yy - ry) / 56.0) ** 2)))
    for cx in cols:
        for r in range(3):
            my = 0.5 * (rows[r] + rows[r + 1])
            pinch_map = np.maximum(pinch_map, np.exp(-(((xx - cx) / 52.0) ** 2 + ((yy - my) / 32.0) ** 2)))

    _CACHE[k] = (clean_arr, merged_arr, d_min, pinch_map, cols, rows, xx, yy)
    return _CACHE[k]


def _get_s2b_real_xsections(pw: int, ph: int):
    """
    Builds 3 100% REAL IPC-TM-650 polished metallurgical PCB cross-sections with ZERO distortion:
      - Mode 0 (8 vias):  ir_s2b_vias_sparse_8.png  (4 wide real vias, charred FR-4 + cracked left knee!)
      - Mode 1 (16 vias): aspect-preserving 1.5x wide-field slice (6 round SAC305 balls + 6 clean vias!)
      - Mode 2 (32 vias): aspect-preserving 2.0x wide-field slice (8 round SAC305 balls + 8 dense stitched vias!)
    """
    k = ("s2b", pw, ph)
    if k in _CACHE:
        return _CACHE[k]

    sp_im = _load_full_9x16("ir_s2b_vias_sparse_8.png").crop((40, 610, 1040, 1422)).resize((pw, ph), Image.Resampling.LANCZOS)
    dn_base = _load_full_9x16("ir_s2b_vias_dense_32.png").crop((40, 610, 1040, 1422)).resize((pw, ph), Image.Resampling.LANCZOS)
    # Use the real polished dark potting-epoxy strips from top & bottom of dn_base to pad wider views seamlessly!
    top_pad = dn_base.crop((0, 0, pw, 92))
    bot_pad = dn_base.crop((0, ph - 92, pw, ph))

    def _aspect_preserved_n_vias(n_cols: int):
        # 4 real vias occupy width pw; to fit n_cols with 1:1 round SAC305 balls, scale down uniformly by 4/n_cols!
        scale = 4.0 / n_cols
        sh = int(round(ph * scale))
        # Tile clean 4-via photograph horizontally (period = pw) then crop exact pw width!
        tile_w = int(round(pw * scale))
        tile = dn_base.resize((tile_w, sh), Image.Resampling.LANCZOS)
        strip = Image.new("RGB", (pw, sh), (16, 17, 19))
        x_cur = 0
        while x_cur < pw:
            strip.paste(tile, (x_cur, 0))
            x_cur += tile_w
        out_im = Image.new("RGB", (pw, ph), (16, 17, 19))
        y_off = (ph - sh) // 2
        if y_off > 0:
            out_im.paste(top_pad.resize((pw, y_off), Image.Resampling.BILINEAR), (0, 0))
            out_im.paste(bot_pad.resize((pw, ph - (y_off + sh)), Image.Resampling.BILINEAR), (0, y_off + sh))
        out_im.paste(strip, (0, y_off))
        xs = [(i + 0.5) * (pw / n_cols) for i in range(n_cols)]
        y_top_cu = int(round(y_off + 112 * scale))
        y_bot_cu = int(round(y_off + 578 * scale))
        return np.asarray(out_im, dtype=np.float32), xs, y_top_cu, y_bot_cu

    arr_8 = np.asarray(sp_im, dtype=np.float32)
    xs_8  = [117.5, 372.5, 628.0, 882.5]
    arr_16, xs_16, yt16, yb16 = _aspect_preserved_n_vias(6)
    arr_32, xs_32, yt32, yb32 = _aspect_preserved_n_vias(8)

    _CACHE[k] = ((arr_8, xs_8, 112, 578), (arr_16, xs_16, yt16, yb16), (arr_32, xs_32, yt32, yb32))
    return _CACHE[k]


def _get_s4_oval_and_kelvin(pw: int, ph: int):
    k = ("s4", pw, ph)
    if k in _CACHE:
        return _CACHE[k]
    ov_im = _load_full_9x16("ir_s4a_oval_lanes_micro.png").crop((40, 560, 1040, 560 + ph)).resize((pw, ph), Image.Resampling.LANCZOS)
    kv_im = _load_full_9x16("ir_s4a_kelvin_macro.png").crop((40, 420, 1040, 420 + ph)).resize((pw, ph), Image.Resampling.LANCZOS)
    _CACHE[k] = (ov_im, kv_im)
    return _CACHE[k]


def _get_swisscheese_cutaway():
    k = "swiss_cutaway"
    if k not in _CACHE:
        p = os.path.join(SCENE_DIR, "ir_s3_swisscheese_plane_micro.png")
        _CACHE[k] = Image.open(p).convert("RGB").resize((636, 636), Image.Resampling.LANCZOS)
    return _CACHE[k]


# ==============================================================================
# 1. ACT 1 VFX: REAL STUDIO FPGA MACRO vs [X-RAY + FLIR SWISS-CHEESE!]
# ==============================================================================
def apply_act1_xray_vfx(im_base: Image.Image, t: float, xray_mode: bool, reveal_u: float = 0.0) -> Image.Image:
    out = im_base.copy()
    if not xray_mode or reveal_u <= 0.01:
        glow = Image.new("RGB", (W, H), (0, 0, 0))
        dg = ImageDraw.Draw(glow)
        dg.rounded_rectangle((222, 650, 858, 1286), radius=14, outline=CYAN, width=3)
        sy = int(lerp(540, 1286, (t * 0.24) % 1.0))
        dg.line((222, sy, 858, sy), fill=GREEN, width=3)
        for ax in (362, 540, 718):
            draw_arrow(dg, ax, 476, ax, 630, CYAN, width=3, head=10)
        out = add_glow_layer(out, glow, blur_r=8.0, gain=0.95)
        d = ImageDraw.Draw(out)
        draw_pill_vfx(d, 232, 666, "PAPER CALC: SOLID 2 oz PLANE · 19.2 mV (0.981 V)", bg=GREEN, fg=(8, 12, 18), font=F(MONO_B, 16), px=12, py=5)
        return out

    arr = np.asarray(out, dtype=np.float32)
    bx0, by0, bx1, by1 = 224, 652, 860, 1288
    tile = np.asarray(_get_swisscheese_cutaway(), dtype=np.float32)
    alpha_x = 0.78 * reveal_u
    arr[by0:by1, bx0:bx1] = arr[by0:by1, bx0:bx1] * (1.0 - alpha_x) + tile * alpha_x

    yy, xx = np.mgrid[480:920, 180:900].astype(np.float32)
    dx = (xx - 540.0) / 215.0
    dy = (yy - (632.0 + 48.0 * (1.0 - np.clip(dx * dx, 0, 1)))) / 58.0
    pulse = 0.90 + 0.10 * math.sin(t * 7.5)
    heat = np.exp(-(dx ** 2 * 1.15 + dy ** 2 * 1.35)) * pulse * reveal_u
    th_rgb = ironbow_rgb(heat)
    m_h = np.clip(heat * 1.10, 0.0, 0.84)[..., None]
    arr[480:920, 180:900] = arr[480:920, 180:900] * (1.0 - m_h) + th_rgb * m_h

    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    dg = ImageDraw.Draw(glow)
    dg.rounded_rectangle((bx0, by0, bx1, by1), radius=14, outline=RED, width=4)

    for ix, sx in enumerate((362, 540, 718)):
        pts = [(sx, 480)]
        for k in range(1, 9):
            py = 480 + k * 42
            wiggle = 18.0 * math.sin(k * 1.55 + ix * 1.2)
            pts.append((int(sx + wiggle), py))
        dg.line(pts, fill=AMBER, width=3)
        bu = (t * 1.35 + ix * 0.33) % 1.0
        bi = int(bu * (len(pts) - 1))
        px, py = pts[bi]
        dg.ellipse((px - 7, py - 7, px + 7, py + 7), fill=WHITE)

    out = add_glow_layer(out, glow, blur_r=8.5, gain=1.15)
    if reveal_u > 0.45:
        out = draw_optical_loupe(out, 588, 592, dst_cx=232, dst_cy=1092, radius=138, mag=2.2,
                                 ring_col=RED, label="2.2x 142 C THROAT!")

    d = ImageDraw.Draw(out)
    draw_pill_vfx(d, 305, 738, "X-RAY: 0.68 mm ANTI-PADS -> 7.04x PENALTY!", bg=RED, fg=WHITE, font=F(MONO_B, 17), px=12, py=5)
    draw_pill_vfx(d, 434, 1220, "V_DIE: 0.925 V (BROWNOUT!)", bg=AMBER, fg=(8, 12, 18), font=F(MONO_B, 17), px=12, py=5)
    return out


# ==============================================================================
# 2. ACT 2A SIMULATOR: 100% REAL 500x METALLOGRAPHY LIVE ANTI-PAD ETCHING SIM!
# ==============================================================================
def render_swisscheese_plane_sim(antipad_mm: float, parallel_planes: float, t: float,
                                 box=(40, 456, W - 40, 1268)) -> Image.Image:
    """
    ZERO CARTOONS! Uses our pixel-locked REAL 500x optical metallographs (ir_s2a_clean_035.png &
    ir_s2a_merged_077.png) so sliding BGA Anti-Pad Diameter 0.35 -> 0.77 mm continuously reveals
    real woven FR-4 fiberglass through real 2 oz brushed copper with authentic dark-purple Joule
    oxidation tarnish, translucent scientific FLIR glow, and delicate optical streamlines!
    """
    x0, y0, x1, y1 = box
    pw, ph = x1 - x0, y1 - y0
    clean_arr, merged_arr, d_min, pinch_map, cols, rows, xx, yy = _get_s2a_real_plates(pw, ph)

    phys = eval_pdn_physics(antipad_mm=antipad_mm, parallel_planes=parallel_planes, via_count=8, perf_frac=0.50)

    # Exact optical hole radius matching real 204 px pitch (= 0.80 mm)
    r_ap_px = (antipad_mm / 0.80) * 102.0
    # Smooth anti-aliased etched copper edge revealing REAL woven FR-4 from merged_arr!
    hole_mask = np.clip((r_ap_px - d_min) / 3.0 + 0.5, 0.0, 1.0)
    # Realistic dark 3D beveled etch shadow right at the 2 oz copper rim
    rim_shadow = np.exp(-((d_min - r_ap_px) / 3.2) ** 2) * 0.42
    # When antipad approaches 0.77 mm (merged), smoothly reveal the real charred broken copper islands too!
    u_merge = smoothstep(0.71, 0.77, antipad_mm)
    eff_mask = np.maximum(hole_mask, u_merge * np.clip((145.0 - d_min) / 25.0, 0.0, 1.0))[..., None]

    canvas = clean_arr * (1.0 - eff_mask) + merged_arr * eff_mask
    canvas *= (1.0 - rim_shadow[..., None])

    # Authentic purple-brown copper oxidation tarnish + subtle translucent FLIR thermal glow on pinched ligaments!
    copper_only = (1.0 - eff_mask[..., 0])
    tarnish_u = clamp((antipad_mm - 0.52) / 0.22)
    if tarnish_u > 0.02:
        t_mask = np.clip(pinch_map * copper_only * tarnish_u, 0.0, 1.0)
        # Authentic heat-tarnished dark violet-brown copper color (matching real 500x lab micrograph!)
        tarnish_rgb = np.array([72.0, 44.0, 56.0], dtype=np.float32)
        canvas = canvas * (1.0 - 0.58 * t_mask[..., None]) + tarnish_rgb * (0.58 * t_mask[..., None])

        # Translucent scientific FLIR Ironbow thermal glow pulsing right in the narrowest bottlenecks
        heat_gain = clamp((phys["web_j"] - 70.0) / 340.0)
        if heat_gain > 0.04:
            pulse = 0.90 + 0.10 * math.sin(t * 8.5)
            h_map = np.clip(pinch_map * copper_only * heat_gain * 1.15 * pulse, 0.0, 1.0)
            flir = ironbow_rgb(h_map)
            a_h = (h_map * 0.62)[..., None]
            canvas = canvas * (1.0 - a_h) + flir * a_h

    panel = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))
    glow = Image.new("RGB", (pw, ph), (0, 0, 0))
    dg = ImageDraw.Draw(glow)

    # Subtle optical current streamlines smoothly curving around the REAL etched anti-pad circles!
    st_col = RED if phys["web_merged"] else (AMBER if phys["ir_drop_mv"] > 30.0 else GREEN)
    heat_gain = clamp((phys["web_j"] - 65.0) / 340.0)
    stream_xs = [0.5 * (cols[c] + cols[c + 1]) for c in range(4)]
    for s_i, sx_base in enumerate(stream_xs):
        pts = []
        for k in range(34):
            py = 56.0 + k * ((ph - 112.0) / 33.0)
            pts.append((sx_base, py))
        dg.line(pts, fill=st_col, width=2)
        for p_k in range(2):
            bu = (t * (0.75 + 0.75 * heat_gain) + s_i * 0.23 + p_k * 0.5) % 1.0
            bi = int(bu * (len(pts) - 1))
            bx, by = pts[bi]
            dg.ellipse((bx - 5, by - 5, bx + 5, by + 5), fill=WHITE)

    # Calibrated microscope web caliper right across ONE real copper ligament!
    mx0 = cols[1] + r_ap_px
    mx1 = cols[2] - r_ap_px
    my_c = rows[1]
    if mx1 > mx0 + 6:
        draw_arrow(dg, mx0, my_c, mx1, my_c, WHITE, width=3, head=7, both=True)

    out = add_glow_layer(panel, glow, blur_r=7.0, gain=0.90)
    d = ImageDraw.Draw(out)

    draw_pill_vfx(d, 22, 16, f"500x REAL 2 oz Cu · 40 A ({int(round(parallel_planes))}x PLANE · 0.80 mm BGA)",
                  bg=(10, 18, 30), fg=CYAN, font=F(MONO_B, 16), px=12, py=5)
    web_txt = f"WEB = {phys['web_mm']:.2f} mm" if not phys["web_merged"] else "MERGED! (0.03 mm)"
    bbw = d.textbbox((0, 0), web_txt, font=F(MONO_B, 16))
    draw_pill_vfx(d, pw - 22 - (bbw[2] - bbw[0]) - 24, 16, web_txt, bg=st_col,
                  fg=WHITE if st_col == RED else (8, 12, 18), font=F(MONO_B, 16), px=12, py=5)

    if phys["web_merged"]:
        bot = f"MERGED ANTI-PADS! PENALTY 25.0x -> DROP {phys['ir_drop_mv']:.0f} mV (V_DIE {phys['v_die']:.3f} V CRASH!)"
    elif phys["ir_drop_mv"] > 30.0:
        bot = f"SWISS-CHEESE PENALTY: {phys['penalty']:.2f}x -> DROP {phys['ir_drop_mv']:.1f} mV (J = {phys['web_j']:.0f} A/mm2 FAIL!)"
    else:
        bot = f"SOLID 500x COPPER WEB: {phys['web_mm']:.2f} mm -> DROP {phys['ir_drop_mv']:.1f} mV (V_DIE {phys['v_die']:.3f} V PASS!)"
    draw_pill_vfx(d, 22, ph - 48, bot, bg=st_col, fg=WHITE if st_col == RED else (8, 12, 18), font=F(MONO_B, 16), px=12, py=5)
    return out


# ==============================================================================
# 3. ACT 2B SIMULATOR: 100% REAL 400x POLISHED CROSS-SECTION VIA CROWDING SIM!
# ==============================================================================
def render_via_crowding_sim(via_mode_idx: int, t: float, box=(40, 456, W - 40, 1268)) -> Image.Image:
    """
    ZERO CARTOONS! Uses our real IPC-TM-650 polished metallurgical PCB cross-sections
    (ir_s2b_vias_sparse_8.png & ir_s2b_vias_dense_32.png) with 1:1 round crystalline SAC305 BGA
    solder balls, woven FR-4 glass bundles, charred left via knee, and live translucent current HUD!
    """
    x0, y0, x1, y1 = box
    pw, ph = x1 - x0, y1 - y0
    modes = _get_s2b_real_xsections(pw, ph)
    base_arr, xs, y_top_cu, y_bot_cu = modes[via_mode_idx]
    canvas = base_arr.copy()

    via_cnt = [8, 16, 32][via_mode_idx]
    phys = eval_pdn_physics(antipad_mm=0.48 if via_mode_idx == 2 else 0.68,
                            parallel_planes=2.0 if via_mode_idx == 2 else 1.0,
                            via_count=via_cnt)

    n_vis = len(xs)
    raw_w = [math.exp(-i * (0.48 if via_mode_idx == 0 else (0.34 if via_mode_idx == 1 else 0.22))) for i in range(n_vis)]
    max_w = max(raw_w)
    via_amps = [phys["peak_via_a"] * (w / max_w) for w in raw_w]

    # Subtle translucent FLIR heat halo inside real FR-4 laminate around overloaded leftmost entry via!
    yy, xx = np.mgrid[0:ph, 0:pw].astype(np.float32)
    y_mid_lam = 0.5 * (y_top_cu + y_bot_cu)
    h_lam = max(80.0, 0.35 * (y_bot_cu - y_top_cu))
    for vx, amp in zip(xs, via_amps):
        ov = clamp((amp - 3.5) / 7.5)
        if ov > 0.04:
            pulse = 0.90 + 0.10 * math.sin(t * 9.0)
            hm = np.clip(np.exp(-(((xx - vx) / 52.0) ** 2 + ((yy - y_mid_lam) / h_lam) ** 2)) * ov * 1.05 * pulse, 0.0, 1.0)
            fl = ironbow_rgb(hm)
            ah = (hm * 0.56)[..., None]
            m_lam = (yy >= y_top_cu) & (yy <= y_bot_cu)
            canvas[m_lam] = canvas[m_lam] * (1.0 - ah[m_lam]) + fl[m_lam] * ah[m_lam]

    panel = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))
    glow = Image.new("RGB", (pw, ph), (0, 0, 0))
    dp = ImageDraw.Draw(panel)
    dg = ImageDraw.Draw(glow)

    # Clean non-overlapping top HUD row (y=16) + VRM entry arrow right above the copper plane!
    draw_pill_vfx(dp, 22, 16, "40 A FROM VRM ->", bg=(16, 24, 38), fg=GOLD, font=F(MONO_B, 16), px=11, py=5)
    y_arr = max(62, y_top_cu - 26)
    draw_arrow(dg, 26, y_arr, 118, y_arr, GOLD, width=4, head=11)

    # Delicate laser-sharp current tracer particles running directly down the REAL 25 um copper walls!
    wall_off = 22 if n_vis == 4 else (14 if n_vis == 6 else 10)
    y_lbl = max(66, y_top_cu - 38)
    for i, (vx, amp) in enumerate(zip(xs, via_amps)):
        col_v = RED if amp >= 7.5 else (AMBER if amp >= 4.0 else GREEN)
        spd = 0.65 + 0.12 * amp
        for wdx in (-wall_off, wall_off):
            dg.line((vx + wdx, y_top_cu, vx + wdx, y_bot_cu), fill=col_v, width=3 if amp >= 7.5 else 2)
            for k in range(3):
                by = lerp(y_top_cu, y_bot_cu, (t * spd + i * 0.19 + k / 3.0) % 1.0)
                dg.ellipse((vx + wdx - 4, by - 4, vx + wdx + 4, by + 4), fill=WHITE)

        if i == 0 or i == n_vis - 1 or (n_vis <= 6 and i % 2 == 0) or (n_vis == 8 and i in (2, 5)):
            lx_p = int(max(132 if i == 0 else 20, vx - 34)) if y_lbl < 85 else int(vx - 34)
            draw_pill_vfx(dp, lx_p, y_lbl, f"{amp:.1f}A", bg=(10, 16, 28), fg=col_v, font=F(MONO_B, 16), px=8, py=2)

        if i == 0 and via_mode_idx == 0:
            rc = int(38 + 8 * math.sin(t * 9.0))
            dg.ellipse((vx - rc, 224 - rc, vx + rc, 224 + rc), outline=RED, width=4)

    out = add_glow_layer(panel, glow, blur_r=7.5, gain=0.95)
    d = ImageDraw.Draw(out)

    st_col = RED if via_mode_idx == 0 else (AMBER if via_mode_idx == 1 else GREEN)
    mag_lbl = "400x" if via_mode_idx == 0 else ("260x" if via_mode_idx == 1 else "200x")
    draw_pill_vfx(d, pw - 505, 16, f"{mag_lbl} REAL IPC-TM-650 SLICE · CROWDING {phys['crowd']:.2f}x",
                  bg=(10, 18, 30), fg=CYAN, font=F(MONO_B, 15), px=11, py=5)
    draw_pill_vfx(d, pw - 445, ph - 96, "1.2 mm FR-4 · 25 um BARRELS · SAC305 BGA BALLS",
                  bg=(12, 18, 30), fg=SLATE, font=F(MONO_B, 14), px=11, py=4)
    msg = [
        f"8 VIAS: NEAREST BARREL HOGS {phys['peak_via_a']:.1f} A -> CHARRED FR-4 & KNEE CRACK!",
        f"16 VIAS: PEAK {phys['peak_via_a']:.1f} A/VIA (STILL WARM · VIA DROP {phys['via_drop_mv']:.1f} mV)",
        f"32 STITCHED VIAS: PEAK {phys['peak_via_a']:.2f} A/VIA (AVG 1.25 A · COOL +7 C PASS!)",
    ][via_mode_idx]
    draw_pill_vfx(d, 22, ph - 48, msg, bg=st_col, fg=WHITE if st_col == RED else (8, 12, 18), font=F(MONO_B, 16), px=12, py=5)
    return out


# ==============================================================================
# 4. ACT 3 REAL LAB FAILURE-ANALYSIS MICROGRAPH VFX (3 TRAPS!)
# ==============================================================================
def apply_act3_trap1_flir_vfx(im: Image.Image, t: float) -> Image.Image:
    out = im.copy()
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    dg = ImageDraw.Draw(glow)
    r_p = int(38 + 12 * math.sin(t * 7.5))
    dg.ellipse((540 - r_p, 720 - r_p, 540 + r_p, 720 + r_p), outline=WHITE, width=4)
    dg.line((490, 720, 590, 720), fill=WHITE, width=2)
    dg.line((540, 670, 540, 770), fill=WHITE, width=2)
    for ax in (418, 540, 662):
        draw_arrow(dg, ax, 560, ax, 668, CYAN, width=4, head=11)
    out = add_glow_layer(out, glow, blur_r=9.0, gain=1.15)
    d = ImageDraw.Draw(out)

    for py in range(420, 1240, 3):
        u = 1.0 - (py - 420) / 820.0
        col = tuple(int(v) for v in ironbow_rgb(np.array([u]))[0])
        d.rectangle((968, py, 998, py + 3), fill=col)
    d.rectangle((968, 420, 998, 1240), outline=WHITE, width=2)
    draw_pill_vfx(d, 876, 376, "142 C", bg=RED, fg=WHITE, font=F(MONO_B, 17), px=10, py=4)
    draw_pill_vfx(d, 886, 1252, "38 C", bg=(26, 46, 120), fg=WHITE, font=F(MONO_B, 17), px=10, py=4)
    draw_pill_vfx(d, 64, 640, "PEAK 142 C ENTRY CRESCENT!", bg=RED, fg=WHITE, font=F(MONO_B, 17), px=12, py=5)
    draw_pill_vfx(d, 270, 1180, "OUTER VIA ROW ACTS AS A CURRENT DAM!", bg=AMBER, fg=(8, 12, 18), font=F(MONO_B, 17), px=12, py=5)
    return out


def apply_act3_trap2_plane_vfx(im: Image.Image, t: float) -> Image.Image:
    out = im.copy()
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    dg = ImageDraw.Draw(glow)
    detour_pts = [(160, 420), (310, 560), (540, 595), (760, 640), (880, 820), (740, 1020), (540, 1120), (340, 1260)]
    dg.line(detour_pts, fill=AMBER, width=5)
    for k in range(5):
        u = (t * 0.65 + k / 5.0) % 1.0
        idx = min(len(detour_pts) - 2, int(u * (len(detour_pts) - 1)))
        f = u * (len(detour_pts) - 1) - idx
        bx = lerp(detour_pts[idx][0], detour_pts[idx + 1][0], f)
        by = lerp(detour_pts[idx][1], detour_pts[idx + 1][1], f)
        dg.ellipse((bx - 8, by - 8, bx + 8, by + 8), fill=WHITE)
    r_p = int(34 + 8 * math.sin(t * 8.0))
    for lx, ly in [(540, 845), (325, 1045), (755, 650)]:
        dg.ellipse((lx - r_p, ly - r_p, lx + r_p, ly + r_p), outline=RED, width=4)
    out = add_glow_layer(out, glow, blur_r=8.5, gain=1.18)
    out = draw_optical_loupe(out, 540, 845, dst_cx=240, dst_cy=620, radius=142, mag=2.2, ring_col=RED, label="2.2x OXIDIZED WEB!")
    d = ImageDraw.Draw(out)
    draw_pill_vfx(d, 410, 520, "0.12 mm PINCHED COPPER NECK -> 7.04x R!", bg=RED, fg=WHITE, font=F(MONO_B, 17), px=12, py=5)
    draw_pill_vfx(d, 380, 1280, "9.08 W JOULE HEAT AT MERGED ANTI-PADS!", bg=AMBER, fg=(8, 12, 18), font=F(MONO_B, 17), px=12, py=5)
    return out


def apply_act3_trap3_via_vfx(im: Image.Image, t: float) -> Image.Image:
    out = im.copy()
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    dg = ImageDraw.Draw(glow)
    for wx in (384, 654):
        dg.line((wx, 350, wx, 1340), fill=AMBER, width=4)
        for k in range(5):
            py = lerp(360, 1330, (t * 0.95 + k / 5.0) % 1.0)
            dg.ellipse((wx - 7, py - 7, wx + 7, py + 7), fill=WHITE)
    r_c = int(52 + 12 * math.sin(t * 9.0))
    dg.ellipse((375 - r_c, 535 - r_c, 375 + r_c, 535 + r_c), outline=RED, width=5)
    out = add_glow_layer(out, glow, blur_r=8.5, gain=1.18)
    out = draw_optical_loupe(out, 365, 525, dst_cx=810, dst_cy=1075, radius=146, mag=2.0, ring_col=RED, label="2.0x KNEE CRACK!")
    d = ImageDraw.Draw(out)
    draw_pill_vfx(d, 58, 415, "11.0 A PEAK -> CHARRED FR-4 & KNEE FRACTURE!", bg=RED, fg=WHITE, font=F(MONO_B, 17), px=12, py=5)
    draw_pill_vfx(d, 58, 1265, "25 um BARREL FATIGUE -> INTERMITTENT RESETS!", bg=AMBER, fg=(8, 12, 18), font=F(MONO_B, 17), px=12, py=5)
    return out


# ==============================================================================
# 5. ACT 4A 3-STEP 100% PHOTOREALISTIC HARDWARE FIX WORKSTATION!
# ==============================================================================
def render_fix1_antipad_sim(u: float, t: float, box=(40, 468, W - 40, 1268)) -> Image.Image:
    """FIX STEP 1: Live 500x real metallography shrink of BGA anti-pads 0.68 -> 0.48 mm!"""
    ap = lerp(0.68, 0.48, clamp(u))
    return render_swisscheese_plane_sim(ap, 1.0, t, box=box)


def render_fix2_oval_planes_sim(u: float, t: float, box=(40, 468, W - 40, 1268)) -> Image.Image:
    """
    FIX STEP 2 (ZERO CARTOONS!): Smooth optical transition from round 0.68 mm Swiss-Cheese metallography
    into our REAL 350x engineered staggered-oval anti-pad copper metallograph (ir_s4a_oval_lanes_micro.png)
    with crisp emerald current streamlines flowing down the 3 ultra-wide real solid copper highways!
    """
    x0, y0, x1, y1 = box
    pw, ph = x1 - x0, y1 - y0
    u = clamp(u)
    ov_im, _ = _get_s4_oval_and_kelvin(pw, ph)

    if u < 0.45:
        # Smooth optical morph from pinched 0.56 mm round metallograph -> engineered oval metallograph
        pre_im = render_swisscheese_plane_sim(lerp(0.62, 0.48, u / 0.45), 1.0, t, box=box)
        base = Image.blend(pre_im, ov_im, smoothstep(0.10, 0.45, u))
    else:
        base = ov_im.copy()

    glow = Image.new("RGB", (pw, ph), (0, 0, 0))
    dg = ImageDraw.Draw(glow)

    # Measured exact X-centers of the 3 wide real solid copper highways on ir_s4a_oval_lanes_micro.png!
    col_h = GREEN if u > 0.45 else AMBER
    col_soft = (24, 165, 108) if u > 0.45 else (196, 120, 30)
    for i, lx in enumerate((80, 495, 910)):
        w_half = 42 if lx == 495 else 24
        for off in (-w_half, 0, w_half):
            dg.line((lx + off, 72, lx + off, ph - 72), fill=col_soft, width=2)
            for k in range(3):
                by = lerp(74, ph - 74, (t * 0.90 + i * 0.25 + k / 3.0) % 1.0)
                dg.ellipse((lx + off - 4, by - 4, lx + off + 4, by + 4), fill=WHITE)

    # Caliper arrow across the massive 300 px central real copper highway!
    if u > 0.45:
        draw_arrow(dg, 360, 400, 630, 400, WHITE, width=3, head=9, both=True)

    out = add_glow_layer(base, glow, blur_r=7.0, gain=0.80)
    d = ImageDraw.Draw(out)
    draw_pill_vfx(d, 22, 18, "350x REAL METALLOGRAPH · STAGGERED OVAL ANTI-PADS + 2x 2 oz",
                  bg=(10, 18, 30), fg=CYAN, font=F(MONO_B, 16), px=12, py=5)
    if u > 0.45:
        draw_pill_vfx(d, 378, 354, "WIDE SOLID Cu HIGHWAY!", bg=GREEN, fg=(8, 12, 18), font=F(MONO_B, 16), px=10, py=4)
    drop_mv = lerp(35.8, 20.9, u)
    j_cur = lerp(71.8, 35.9, u)
    draw_pill_vfx(d, 22, ph - 48, f"UNINTERRUPTED Cu LANES -> DROP {drop_mv:.1f} mV · J = {j_cur:.1f} A/mm2 (PASS!)",
                  bg=col_h, fg=(8, 12, 18), font=F(MONO_B, 16), px=12, py=5)
    return out


def render_fix3_kelvin_vias_sim(u: float, t: float, box=(40, 468, W - 40, 1268)) -> Image.Image:
    """
    FIX STEP 3 (ZERO POWERPOINT BOXES!): Operates directly on our ultra-photorealistic studio macro
    photograph (ir_s4a_kelvin_macro.png) showing the real QFP VRM controller, 2 oz buried power bus,
    32 golden stitched power vias, and real gleaming gold Kelvin V_SENSE+ / V_SENSE- differential pair!
    """
    x0, y0, x1, y1 = box
    pw, ph = x1 - x0, y1 - y0
    u = clamp(u)
    _, kv_im = _get_s4_oval_and_kelvin(pw, ph)
    base = kv_im.copy()

    glow = Image.new("RGB", (pw, ph), (0, 0, 0))
    dg = ImageDraw.Draw(glow)

    # Exact pixel-measured path of the REAL gold Kelvin differential pair on ir_s4a_kelvin_macro.png!
    kelvin_pts = [(578, 615), (540, 573), (510, 560), (480, 550), (420, 526), (330, 414), (295, 398)]
    if u > 0.12:
        dg.line(kelvin_pts, fill=GREEN, width=4)
        # Glowing Kelvin zero-current feedback pulse gliding right -> left along the REAL gold traces to VRM!
        for k in range(3):
            su = (t * 0.75 + k / 3.0) % 1.0
            seg_f = su * (len(kelvin_pts) - 1)
            si = min(len(kelvin_pts) - 2, int(seg_f))
            f = seg_f - si
            px = lerp(kelvin_pts[si][0], kelvin_pts[si + 1][0], f)
            py = lerp(kelvin_pts[si][1], kelvin_pts[si + 1][1], f)
            dg.ellipse((px - 6, py - 6, px + 6, py + 6), fill=WHITE)

    # Subtle glowing emerald pulse along the real wide buried 2 oz copper bus above the Kelvin pair!
    bus_pts = [(390, 290), (505, 345), (585, 390)]
    for k in range(2):
        bu = (t * 0.85 + k * 0.5) % 1.0
        seg_f = bu * (len(bus_pts) - 1)
        si = min(len(bus_pts) - 2, int(seg_f))
        f = seg_f - si
        bx = lerp(bus_pts[si][0], bus_pts[si + 1][0], f)
        by = lerp(bus_pts[si][1], bus_pts[si + 1][1], f)
        dg.ellipse((bx - 6, by - 6, bx + 6, by + 6), fill=CYAN)

    out = add_glow_layer(base, glow, blur_r=7.5, gain=0.95)
    d = ImageDraw.Draw(out)

    # Crisp non-overlapping studio engineering callout pills anchored directly to real hardware features!
    draw_pill_vfx(d, 22, 18, "REAL HARDWARE MACRO · 32 STITCHED VIAS + KELVIN REMOTE SENSE",
                  bg=(10, 18, 30), fg=CYAN, font=F(MONO_B, 16), px=12, py=5)
    draw_pill_vfx(d, 26, 206, "MULTI-PHASE VRM", bg=(12, 22, 36), fg=GOLD, font=F(MONO_B, 16), px=10, py=4)
    draw_pill_vfx(d, 636, 178, "32 STITCHED VIAS (2.68 A)", bg=GREEN, fg=(8, 12, 18), font=F(MONO_B, 16), px=10, py=4)
    draw_pill_vfx(d, 76, 568, "<- GOLD KELVIN V_SENSE PAIR", bg=(10, 28, 24), fg=GREEN, font=F(MONO_B, 16), px=10, py=4)

    # Frosted dark verification strip cleanly docked at bottom of viewport (y=632..736)
    strip = Image.new("RGB", (pw - 44, 96), (9, 15, 25))
    out.paste(Image.blend(out.crop((22, 636, pw - 22, 732)), strip, 0.84), (22, 636))
    d2 = ImageDraw.Draw(out)
    d2.rounded_rectangle((22, 636, pw - 22, 732), radius=12, outline=GREEN, width=2)
    metrics = [
        ("PEAK VIA I", f"{lerp(11.0, 2.68, u):.2f} A", GREEN if u > 0.5 else RED),
        ("TOTAL DROP", f"{lerp(20.9, 16.4, u):.1f} mV", GREEN),
        ("JOULE LOSS", f"{lerp(9.08, 0.66, u):.2f} W", GREEN if u > 0.5 else AMBER),
        ("KELVIN V_DIE", f"{lerp(0.979, 1.000, u):.3f} V", GREEN),
    ]
    for i, (ml, mv, mc) in enumerate(metrics):
        mx = 48 + i * 232
        d2.text((mx, 648), ml, font=F(MONO_B, 15), fill=SLATE)
        d2.text((mx, 676), mv, font=F(MONO_B, 27), fill=mc)

    draw_pill_vfx(d2, 22, ph - 48, "78% IR DROP REDUCTION: 75 -> 16.4 mV · PEAK VIA 11 -> 2.68 A (100% PASS!)",
                  bg=GREEN, fg=(8, 12, 18), font=F(MONO_B, 16), px=12, py=5)
    return out


# ==============================================================================
# 6. ACT 5 HERO PDN VFX: CLEAN GOLDEN BUS-BAR CURRENT PULSES!
# ==============================================================================
def apply_act5_hero_pdn_vfx(im: Image.Image, t: float) -> Image.Image:
    out = im.copy()
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    dg = ImageDraw.Draw(glow)
    paths = [
        [(62, 1280), (435, 1082)],
        [(525, 1790), (938, 1195)],
        [(240, 1520), (650, 1140)],
    ]
    for i, (p0, p1) in enumerate(paths):
        u = (t * 0.42 + i * 0.33) % 1.0
        px = lerp(p0[0], p1[0], u)
        py = lerp(p0[1], p1[1], u)
        dg.line((p0[0], p0[1], p1[0], p1[1]), fill=(80, 62, 22), width=3)
        dg.ellipse((px - 10, py - 10, px + 10, py + 10), fill=GOLD)
    return add_glow_layer(out, glow, blur_r=10.0, gain=1.15)
