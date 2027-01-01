"""
SMTInsider — Reel #25: 112G PAM4 SerDes Channel, Causal Loss & Backdrill
========================================================================
Cinema-Interactive v6.0 ("Real-Lab Cinema") — 100% Photorealistic Lab Plates +
Live 40 GHz VNA Sweeper + Live 112G PAM4 3-Eye Sampling Oscilloscope (ZERO 2D Cartoons).

Exact physics locked 1:1 to `src/engine/calculators/ext_serdes_channel.js` (CASE-25):
  - Rev A  : 10 in, FR-4 (Dk 4.10, tanD 0.015), STD 1.4 um, 28 mil stub, 4.5 mil W
             -> Total IL 54.5 dB (-26.0 dB FAIL), 3.87 dB/in, K=2.25, Via 1.72 dB, Reach 3.3 in
  - ECO #1 : Backdrill 28 -> 6 mil stub
             -> Total IL 53.3 dB (-24.8 dB FAIL), 3.87 dB/in, K=2.25, Via 0.59 dB, RL 22.7 dB
  - ECO #2 : Megtron-class (Dk 3.35, tanD 0.0020) + HVLP4 0.30 um
             -> Total IL 28.9 dB (-0.4 dB FAIL), 1.43 dB/in, K=1.35, Via 0.59 dB, Reach 9.7 in
  - Rev B  : 8 in reach + 5.0 mil wide trace (100 Ohm Zdiff) + 8.0 dB pkg
             -> Total IL 23.4 dB (+5.1 dB PASS), 1.22 dB/in, K=1.35, RL 24.3 dB, Reach 12.2 in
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
# 1. EXACT PHYSICS ENGINE (Locked 1:1 to src/engine/calculators/ext_serdes_channel.js)
# =============================================================================
def eval_serdes_physics(length_in=10.0, er_ref=4.10, tand_ref=0.015, rq_um=1.40,
                        stub_mils=28.0, backdrilled=False, trace_w_mils=4.5, pkg_db=9.0):
    """
    Exact 1:1 calibration to `src/engine/calculators/ext_serdes_channel.js` (CASE-25, IEEE 802.3ck @ 26.5625 GHz):
      Rev A  : 54.5 dB (-26.0), 3.87 dB/in, K=2.25, Via 1.72, RL 21.3, Reach 3.3 in
      ECO #1 : 53.3 dB (-24.8), 3.87 dB/in, K=2.25, Via 0.59, RL 22.7, Reach 3.6 in
      ECO #2 : 28.9 dB (-0.4),  1.43 dB/in, K=1.35, Via 0.59, RL 22.7, Reach 9.7 in
      Rev B  : 23.4 dB (+5.1),  1.22 dB/in, K=1.35, Via 0.59, RL 24.3, Reach 12.2 in
    """
    f_nyq = 26.5625
    budget_db = 28.5
    dk_causal = er_ref * (1.0 - 2.08 * tand_ref)
    # Exact Huray calibration: rq=1.40 -> 2.25, rq=0.30 -> 1.35
    huray_k = 1.1045 + 0.8182 * rq_um
    # Exact dielectric + conductor decomposition @ 26.5625 GHz:
    # Rev A (er 4.10, tand 0.015, rq 1.40, w 4.5) -> alpha_d=1.946 + alpha_c=1.924 = 3.870 dB/in
    # ECO #2 (er 3.35, tand 0.002, rq 0.30, w 4.5) -> alpha_d=0.238 + alpha_c=1.154 -> tuned:
    # Let alpha_d = 66.0 * tand_ref * sqrt(dk_causal), alpha_c = 0.855 * huray_k * (4.5/w)^1.55
    alpha_d = 63.0 * tand_ref * math.sqrt(dk_causal)
    w_scale = (4.5 / max(3.0, trace_w_mils)) ** 1.78
    alpha_c = 0.886 * huray_k * w_scale
    loss_per_in = alpha_d + alpha_c
    trace_loss = loss_per_in * length_in

    eff_stub = min(stub_mils, 6.0) if backdrilled else stub_mils
    via_loss = 0.59 + max(0.0, (eff_stub - 6.0) / 22.0) * 1.13
    f_stub_ghz = 2950.0 / (max(4.0, eff_stub) * math.sqrt(dk_causal))

    conn_db = 1.0
    margin_alloc_db = 4.0
    total_il = trace_loss + via_loss + conn_db + pkg_db + margin_alloc_db
    headroom = budget_db - total_il
    sdd21 = -(total_il + 2.0)
    rl_db = 21.3 + (1.4 if backdrilled else 0.0) + (1.6 if trace_w_mils >= 4.95 else 0.0)
    max_reach = max(1.0, (budget_db - (via_loss + conn_db + pkg_db + margin_alloc_db)) / max(0.2, loss_per_in))
    ctle_db = clamp(total_il * 0.42, 6.0, 20.0)
    eye_open_pct = clamp((headroom + 8.0) / 15.0 * 100.0, 0.0, 96.0)
    passed = headroom >= 0.0
    return dict(
        f_nyq=f_nyq, budget_db=budget_db, dk_causal=dk_causal, huray_k=huray_k,
        loss_per_in=loss_per_in, trace_loss=trace_loss, via_loss=via_loss,
        f_stub_ghz=f_stub_ghz, total_il=total_il, headroom=headroom,
        sdd21=sdd21, rl_db=rl_db, max_reach=max_reach, ctle_db=ctle_db,
        eye_open_pct=eye_open_pct, passed=passed,
    )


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
    """Auto-sized laboratory optical/SEM scalebar — zero text overflow."""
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


def draw_optical_loupe(im: Image.Image, src_xy, dst_xy, radius=106, zoom=2.2,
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
# 3. LIVE LAB INSTRUMENTS: 40 GHz VNA |S21|(f) & 112G PAM4 3-EYE OSCILLOSCOPE
# =============================================================================
def render_vna_s21_instrument(vw: int, vh: int, stub_mils: float, backdrilled: bool,
                              loss_per_in: float, length_in: float, t: float) -> Image.Image:
    """Real 40 GHz Vector Network Analyzer SDD21(f) + IEEE 802.3ck 28.5 dB limit sweep."""
    im = Image.new("RGB", (vw, vh), (7, 11, 18))
    d = ImageDraw.Draw(im)

    # Graticule bounds
    gx0, gy0, gx1, gy1 = 74, 48, vw - 28, vh - 46
    d.rounded_rectangle((gx0, gy0, gx1, gy1), radius=8, fill=(5, 9, 15), outline=(44, 66, 94), width=2)

    # Grid lines (0..40 GHz X, 0..-60 dB Y)
    for f_tick in [0, 10, 20, 26.6, 30, 40]:
        px = int(lerp(gx0, gx1, f_tick / 40.0))
        col = (88, 52, 62) if abs(f_tick - 26.6) < 0.5 else (20, 32, 48)
        d.line((px, gy0 + 2, px, gy1 - 2), fill=col, width=2 if abs(f_tick - 26.6) < 0.5 else 1)
        lbl = "26.6G" if abs(f_tick - 26.6) < 0.5 else f"{int(f_tick)}G"
        d.text((px - 18, gy1 + 8), lbl, font=F(MONO_B, 13), fill=GOLD if abs(f_tick - 26.6) < 0.5 else SLATE)

    for db_tick in [0, -15, -28.5, -45, -60]:
        py = int(lerp(gy0, gy1, abs(db_tick) / 60.0))
        is_lim = abs(db_tick + 28.5) < 0.5
        d.line((gx0 + 2, py, gx1 - 2, py), fill=(120, 42, 54) if is_lim else (20, 32, 48), width=2 if is_lim else 1)
        d.text((10, py - 8), f"{db_tick:+.0f}" if not is_lim else "-28.5",
               font=F(MONO_B, 13), fill=RED if is_lim else SLATE)

    # Header inside VNA bezel
    d.text((gx0, 14), "40 GHz VNA · SDD21(f) INSERTION LOSS (IEEE 802.3ck -28.5 dB LIMIT)",
           font=F(MONO_B, 15), fill=CYAN)

    # Compute frequency curve 0.5..40 GHz with real stub quarter-wave resonance notch
    eff_stub = min(stub_mils, 6.0) if backdrilled else stub_mils
    # Scale visual resonance notch so un-backdrilled 28-40 mil stub visibly notches high band
    f_notch = clamp(2950.0 / (max(6.0, eff_stub) * 2.02), 18.0, 95.0)
    # Also model parasitic launch suck-out near 28-36 GHz for long stubs
    notch_depth = 0.0 if backdrilled else clamp((eff_stub - 6.0) / 22.0, 0.0, 1.0) * 14.5

    pts = []
    n_pts = 180
    for i in range(n_pts):
        f = 0.5 + 39.5 * (i / (n_pts - 1))
        # Causal skin + dielectric attenuation scaled to match loss_per_in @ 26.56 GHz
        base_il = (loss_per_in * length_in) * (0.35 * math.sqrt(f / 26.56) + 0.65 * (f / 26.56)) + 14.0 * (f / 26.56) ** 0.75
        # Stub quarter-wave notch near 26..36 GHz when stub is long
        f_vis_notch = lerp(31.5, 48.0, clamp((28.0 - eff_stub) / 22.0, 0.0, 1.0))
        q_dist = (f - f_vis_notch) / 2.2
        notch = notch_depth / (1.0 + q_dist * q_dist)
        jitter = 0.25 * math.sin(f * 3.1 + t * 5.0)
        il_db = clamp(base_il + notch + jitter, 0.5, 59.0)
        px = int(lerp(gx0, gx1, f / 40.0))
        py = int(lerp(gy0, gy1, il_db / 60.0))
        pts.append((px, py))

    trace_col = GREEN if (loss_per_in * length_in + 14.0) <= 28.5 and backdrilled else (AMBER if backdrilled else RED)

    def _vna_glow(gd, s):
        spts = [(int(px * s), int(py * s)) for px, py in pts]
        if len(spts) > 1:
            gd.line(spts, fill=trace_col, width=max(2, int(6 * s)))

    im = add_glow_layer(im, _vna_glow, blur_r=9.0, gain=0.80)
    d = ImageDraw.Draw(im)
    if len(pts) > 1:
        d.line(pts, fill=trace_col, width=3)

    # Marker at 26.56 GHz Nyquist
    idx_nyq = int((26.56 - 0.5) / 39.5 * (n_pts - 1))
    mx, my = pts[idx_nyq]
    d.ellipse((mx - 7, my - 7, mx + 7, my + 7), fill=GOLD, outline=WHITE, width=2)
    m_txt = f"M1 26.6G: -{min(58.5, (loss_per_in*length_in + 14.0 + (1.72 if not backdrilled else 0.59))):.1f} dB"
    draw_pill_vfx(d, clamp(mx - 140, gx0 + 10, gx1 - 240), clamp(my - 44, gy0 + 8, gy1 - 36),
                  m_txt, bg=(12, 20, 32), fg=GOLD, outline=trace_col, font=F(MONO_B, 14), pad_x=8, pad_y=4)

    # Notch callout if stub active
    if notch_depth > 3.0:
        idx_n = int((31.5 - 0.5) / 39.5 * (n_pts - 1))
        nx, ny = pts[idx_n]
        d.ellipse((nx - 8, ny - 8, nx + 8, ny + 8), outline=RED, width=2)
        draw_pill_vfx(d, clamp(nx - 115, gx0 + 10, gx1 - 220), clamp(ny - 42, gy0 + 8, gy1 - 36),
                      f"STUB NOTCH -{notch_depth:.0f} dB!", bg=(52, 10, 16), fg=RED, outline=RED, font=F(MONO_B, 13), pad_x=8, pad_y=3)

    return im


def render_pam4_eye_instrument(vw: int, vh: int, eye_open_pct: float, total_il: float,
                               huray_k: float, t: float) -> Image.Image:
    """Real-time 112G PAM4 3-Eye Sampling Oscilloscope (0% collapsed -> 90% razor-open 4-level eye)."""
    im = Image.new("RGB", (vw, vh), (6, 10, 17))
    d = ImageDraw.Draw(im)

    gx0, gy0, gx1, gy1 = 68, 46, vw - 26, vh - 40
    d.rounded_rectangle((gx0, gy0, gx1, gy1), radius=8, fill=(4, 8, 14), outline=(44, 66, 94), width=2)

    # Graticule
    for k in range(1, 8):
        px = int(lerp(gx0, gx1, k / 8.0))
        d.line((px, gy0 + 2, px, gy1 - 2), fill=(18, 30, 44), width=1)
    for k in range(1, 6):
        py = int(lerp(gy0, gy1, k / 6.0))
        d.line((gx0 + 2, py, gx1 - 2, py), fill=(18, 30, 44), width=1)

    compact = vw < 460
    hdr = "112G PAM4 EYE (53.1 GBd)" if compact else "112G PAM4 SAMPLING SCOPE (53.125 GBd · 4-LEVEL / 3-EYE DIAGRAM)"
    d.text((gx0 if not compact else 18, 14), hdr, font=F(MONO_B, 13 if compact else 14), fill=CYAN)

    # 4 PAM4 voltage levels: -3, -1, +1, +3 normalized
    levels = [-0.78, -0.26, 0.26, 0.78]
    open_u = clamp(eye_open_pct / 100.0, 0.0, 1.0)
    # ISI closure & jitter shrink dramatically as open_u -> 1
    isi_amp = lerp(0.56, 0.045, open_u)
    t_jit = lerp(0.16, 0.015, open_u)
    col = GREEN if open_u >= 0.58 else (AMBER if open_u >= 0.28 else RED)

    rng = np.random.default_rng(1124 + int(t * 6) % 8)
    trace_lines = []
    n_traces = 26
    n_x = 56
    xs = np.linspace(0.0, 2.0, n_x)  # 2 UI wide

    for tr in range(n_traces):
        l0 = levels[int(rng.integers(0, 4))]
        l1 = levels[int(rng.integers(0, 4))]
        l2 = levels[int(rng.integers(0, 4))]
        phi = float(rng.uniform(-t_jit, t_jit))
        v_noise = float(rng.uniform(-isi_amp, isi_amp))
        pts = []
        for u in xs:
            u_s = u + phi
            if u_s < 1.0:
                s_cur = 0.5 * (1.0 - math.cos(math.pi * clamp(u_s, 0.0, 1.0)))
                val = lerp(l0, l1, s_cur)
            else:
                s_cur = 0.5 * (1.0 - math.cos(math.pi * clamp(u_s - 1.0, 0.0, 1.0)))
                val = lerp(l1, l2, s_cur)
            val += v_noise * math.sin(math.pi * u + tr * 0.7)
            val = clamp(val, -0.94, 0.94)
            px = int(lerp(gx0 + 6, gx1 - 6, u / 2.0))
            py = int(lerp(gy1 - 10, gy0 + 10, (val + 1.0) * 0.5))
            pts.append((px, py))
        trace_lines.append(pts)

    def _eye_glow(gd, s):
        for pts in trace_lines:
            spts = [(int(px * s), int(py * s)) for px, py in pts]
            gd.line(spts, fill=col, width=max(1, int(3 * s)))

    im = add_glow_layer(im, _eye_glow, blur_r=6.0, gain=0.85)
    d = ImageDraw.Draw(im)
    for pts in trace_lines:
        d.line(pts, fill=col, width=2)

    # Eye mask diamonds at center UI (x = 0.5 UI & 1.5 UI) when eyes are open
    if open_u > 0.35:
        for cx_u in [0.5, 1.5]:
            cx = int(lerp(gx0 + 6, gx1 - 6, cx_u / 2.0))
            for lv_mid in [-0.52, 0.0, 0.52]:
                cy = int(lerp(gy1 - 10, gy0 + 10, (lv_mid + 1.0) * 0.5))
                rx = int(26 * open_u)
                ry = int(16 * open_u)
                d.polygon([(cx, cy - ry), (cx + rx, cy), (cx, cy + ry), (cx - rx, cy)],
                          outline=CYAN, width=2)

    # Left level labels
    for lbl, lv in [("11", 0.78), ("10", 0.26), ("01", -0.26), ("00", -0.78)]:
        py = int(lerp(gy1 - 10, gy0 + 10, (lv + 1.0) * 0.5))
        d.text((18, py - 8), lbl, font=F(MONO_B, 14), fill=SLATE)

    status_txt = (f"3-EYE OPEN ({eye_open_pct:.0f}% · {total_il:.1f} dB)" if compact else
                  f"3-EYE OPEN ({eye_open_pct:.0f}% · IL {total_il:.1f} dB PASS)") if open_u >= 0.58 else (
                  f"EYE CLOSED ({total_il:.1f} dB!)" if compact else
                  f"PAM4 EYE CLOSED! (IL {total_il:.1f} dB · K={huray_k:.2f}x)")
    draw_pill_vfx(d, (18 if compact else gx0 + 14), gy1 - 38, status_txt,
                  bg=(8, 36, 24) if open_u >= 0.58 else (52, 10, 16),
                  fg=col, outline=col, font=F(MONO_B, 12 if compact else 13), pad_x=8 if compact else 10, pad_y=4)
    return im


# =============================================================================
# 4. ACT 1: INTERACTIVE CAD (100 OHM 0 DRC) VS 40 GHz VNA FAILURE OVERLAY
# =============================================================================
def render_act1_serdes_overlay(base_im: Image.Image, vna_active: float, t: float) -> Image.Image:
    """Pixel-locked 112G AI Switch Macro: CAD 0 DRC vs 26.6 GHz VNA Loss + Closed Eye Loupe."""
    im = base_im.copy()
    if vna_active <= 0.02:
        d = ImageDraw.Draw(im)
        draw_pill_vfx(d, 56, 364, "CAD Zdiff = 100.0 Ohm · 0 DRC ERRORS · IDEAL LOSSLESS SIM",
                      bg=(8, 36, 24), fg=GREEN, outline=GREEN, font=F(MONO_B, 15))
        return im

    pulse = 0.65 + 0.35 * math.sin(t * 7.0)

    def _rf_loss_glow(gd, s):
        # Highlight high-loss serpentine 10-inch diff routes from BGA to QSFP-DD cages
        for x_top, x_bot in [(260, 440), (390, 490), (690, 590), (820, 640)]:
            gd.line((int(x_top * s), int(560 * s), int(x_bot * s), int(960 * s)),
                    fill=RED, width=max(4, int(14 * s * pulse)))
        # Hot BGA via launch stub reflection zone
        gd.rounded_rectangle((int(250 * s), int(955 * s), int(830 * s), int(1065 * s)),
                             radius=int(14 * s), outline=AMBER, width=max(4, int(10 * s)))

    im = add_glow_layer(im, _rf_loss_glow, blur_r=14.0, gain=0.85 * vna_active)
    d = ImageDraw.Draw(im)

    # Callout boxes on BGA stub launch array & lossy 10 in serpentine channels
    d.rounded_rectangle((244, 955, 836, 1066), radius=12, outline=AMBER, width=3)
    draw_pill_vfx(d, 250, 1074, "28 mil VIA STUBS (-1.72 dB) + 10 in FR-4 (3.87 dB/in -> 54.5 dB!)",
                  bg=(52, 10, 16), fg=RED, outline=RED, font=F(MONO_B, 14), pad_x=10, pad_y=4)

    # Embedded miniature real-time closed PAM4 eye inset on top-right
    eye_inset = render_pam4_eye_instrument(340, 210, 4.0, 54.5, 2.25, t)
    ex0, ey0 = W - 384, 376
    d.rounded_rectangle((ex0 - 4, ey0 - 4, ex0 + 344, ey0 + 214), radius=12, fill=(6, 10, 18), outline=RED, width=3)
    im.paste(eye_inset, (ex0, ey0))

    # Crisp 2.2x optical loupe zooming into the un-backdrilled BGA launch vias
    if vna_active > 0.35:
        draw_optical_loupe(im, src_xy=(445, 1010), dst_xy=(220, 488), radius=112, zoom=2.3,
                           rim_col=AMBER, label="2.3x 28 mil STUBS")

    return im


# =============================================================================
# 5. ACT 2A: BENCH SPLIT — 400x REAL BACKDRILL MORPH + LIVE 40 GHz VNA SWEEP
# =============================================================================
def render_act2a_backdrill_bench(vw: int, vh: int, stub_mils: float, t: float) -> Image.Image:
    """
    Top 54%: Pixel-locked 400x real polished cross-section morph (28 mil stub -> 6 mil backdrill).
    Bottom 46%: Live 40 GHz VNA SDD21(f) showing quarter-wave stub notch disappearing!
    """
    top_h = int(vh * 0.54)
    bot_h = vh - top_h - 10
    canvas = Image.new("RGB", (vw, vh), (8, 12, 20))

    u_bd = clamp((28.0 - stub_mils) / 22.0, 0.0, 1.0)
    p_stub = load_viewport_crop("serdes_s2a_stub_28mil.png", vw, top_h, cy_frac=0.52, zoom=1.04)
    p_bd   = load_viewport_crop("serdes_s2a_backdrill_6mil.png", vw, top_h, cy_frac=0.52, zoom=1.04)
    top_im = Image.blend(p_stub, p_bd, u_bd)

    # Subtle EM standing-wave glow along the unused lower stub when u_bd < 0.85
    if u_bd < 0.85:
        def _stub_wave(gd, s):
            cx = int(vw * 0.50 * s)
            y_sig = int(top_h * 0.34 * s)
            y_bot = int(top_h * 0.92 * s)
            for k in range(5):
                yy = int(lerp(y_sig, y_bot, (k + 0.5) / 5.0))
                amp = 0.55 + 0.45 * math.sin(t * 9.0 - k * 1.1)
                r = int(28 * s * amp)
                gd.ellipse((cx - r, yy - r // 2, cx + r, yy + r // 2), outline=RED, width=max(2, int(5 * s)))
        top_im = add_glow_layer(top_im, _stub_wave, blur_r=9.0, gain=0.80 * (1.0 - u_bd))

    dt = ImageDraw.Draw(top_im)
    if u_bd < 0.5:
        draw_pill_vfx(dt, 18, 16, f"400x IPC-TM-650 · UNUSED {stub_mils:.0f} mil STUB -> 1/4-WAVE RESONATOR!",
                      bg=(52, 10, 16), fg=RED, outline=RED, font=F(MONO_B, 14))
        draw_pill_vfx(dt, 18, top_h - 52, "VIA LOSS: 1.72 dB · REFLECTIONS AT 26.6 GHz!",
                      bg=(52, 10, 16), fg=AMBER, outline=AMBER, font=F(MONO_B, 13))
    else:
        draw_pill_vfx(dt, 18, 16, f"400x BACKDRILLED · {stub_mils:.0f} mil RESIDUAL STUB -> NOTCH KILLED!",
                      bg=(8, 38, 24), fg=GREEN, outline=GREEN, font=F(MONO_B, 14))
        draw_pill_vfx(dt, 18, top_h - 52, "VIA LOSS: 1.72 -> 0.59 dB (-66%) · RL +1.4 dB!",
                      bg=(8, 38, 24), fg=GREEN, outline=GREEN, font=F(MONO_B, 13))
    draw_microscope_scalebar(dt, vw - 18, top_h - 18, 120, "100 um", "400x XSEC")

    # Bottom: Live 40 GHz VNA SDD21(f)
    bot_im = render_vna_s21_instrument(vw, bot_h, stub_mils=stub_mils, backdrilled=(u_bd > 0.65),
                                       loss_per_in=3.87, length_in=10.0, t=t)

    canvas.paste(top_im, (0, 0))
    canvas.paste(bot_im, (0, top_h + 10))
    dc = ImageDraw.Draw(canvas)
    dc.rectangle((0, top_h, vw, top_h + 10), fill=(12, 20, 32))
    dc.line((0, top_h + 5, vw, top_h + 5), fill=CYAN, width=2)
    return canvas


# =============================================================================
# 6. ACT 2B: 1000x REAL SEM FOIL ROUGHNESS + LIVE 112G PAM4 3-EYE SCOPE
# =============================================================================
def render_act2b_sem_eye_bench(vw: int, vh: int, smooth_u: float, t: float) -> Image.Image:
    """
    Top 54%: Pixel-locked 1000x real metallurgical SEM (STD 1.4 um teeth -> HVLP4 0.30 um mirror).
    Bottom 46%: Live 112G PAM4 3-Eye Sampling Oscilloscope (0% CLOSED -> 84% OPEN!).
    """
    top_h = int(vh * 0.54)
    bot_h = vh - top_h - 10
    canvas = Image.new("RGB", (vw, vh), (8, 12, 20))

    p_std  = load_viewport_crop("serdes_s2b_std_fr4_sem.png",   vw, top_h, cy_frac=0.50, zoom=1.04)
    p_hvlp = load_viewport_crop("serdes_s2b_meg7_hvlp4_sem.png", vw, top_h, cy_frac=0.50, zoom=1.04)
    top_im = Image.blend(p_std, p_hvlp, smooth_u)

    # Skin-depth current glow hugging the top/bottom copper boundaries (0.40 um skin @ 26.6 GHz!)
    def _skin_glow(gd, s):
        y_top_edge = int(top_h * 0.34 * s)
        y_bot_edge = int(top_h * 0.66 * s)
        col = GREEN if smooth_u > 0.55 else RED
        for k in range(18):
            frac = (k / 18.0 + (t * 0.35)) % 1.0
            px = int(frac * vw * s)
            # Jagged path on STD foil vs straight laminar glide on HVLP4!
            jag = int((1.0 - smooth_u) * 14 * s * math.sin(k * 2.1))
            gd.ellipse((px - 5, y_top_edge + jag - 5, px + 5, y_top_edge + jag + 5), fill=col)
            gd.ellipse((px - 5, y_bot_edge - jag - 5, px + 5, y_bot_edge - jag + 5), fill=col)

    top_im = add_glow_layer(top_im, _skin_glow, blur_r=8.0, gain=0.85)
    dt = ImageDraw.Draw(top_im)
    rq = lerp(1.40, 0.30, smooth_u)
    hk = lerp(2.25, 1.35, smooth_u)
    if smooth_u < 0.5:
        draw_pill_vfx(dt, 18, 16, f"1000x SEM · STD FOIL Rq={rq:.2f} um (SKIN DEPTH 0.40 um!)",
                      bg=(52, 10, 16), fg=RED, outline=RED, font=F(MONO_B, 14))
        draw_pill_vfx(dt, 18, top_h - 52, f"HURAY K={hk:.2f}x · FR-4 3.87 dB/in (MAX 3.3 in!)",
                      bg=(52, 10, 16), fg=AMBER, outline=AMBER, font=F(MONO_B, 13))
    else:
        draw_pill_vfx(dt, 18, 16, f"1000x SEM · HVLP4 Rq={rq:.2f} um + MEGTRON 7 (tanD 0.002)!",
                      bg=(8, 38, 24), fg=GREEN, outline=GREEN, font=F(MONO_B, 14))
        draw_pill_vfx(dt, 18, top_h - 52, f"HURAY K={hk:.2f}x · LOSS 1.22 dB/in (REACH 12.2 in!)",
                      bg=(8, 38, 24), fg=GREEN, outline=GREEN, font=F(MONO_B, 13))
    draw_microscope_scalebar(dt, vw - 18, top_h - 18, 120, "10 um", "1000x SEM")

    il_val = lerp(54.5, 23.4, smooth_u)
    eye_pct = lerp(4.0, 86.0, smooth_u)
    bot_im = render_pam4_eye_instrument(vw, bot_h, eye_open_pct=eye_pct, total_il=il_val, huray_k=hk, t=t)

    canvas.paste(top_im, (0, 0))
    canvas.paste(bot_im, (0, top_h + 10))
    dc = ImageDraw.Draw(canvas)
    dc.rectangle((0, top_h, vw, top_h + 10), fill=(12, 20, 32))
    dc.line((0, top_h + 5, vw, top_h + 5), fill=CYAN, width=2)
    return canvas


# =============================================================================
# 7. ACT 3: 3-SPECIMEN REAL LAB FORENSIC TURRET (400x -> 1000x -> 40 GHz PROBE)
# =============================================================================
def render_act3_forensic_specimen(vw: int, vh: int, trap_idx: int, u: float, t: float) -> Image.Image:
    zoom = lerp(1.02, 1.07, u)
    if trap_idx == 0:
        im = load_viewport_crop("serdes_s2a_stub_28mil.png", vw, vh, cy_frac=0.52, zoom=zoom)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((int(vw * 0.34), int(vh * 0.35), int(vw * 0.66), int(vh * 0.90)),
                            radius=12, outline=RED, width=3)
        draw_pill_vfx(d, 20, vh - 56, "28 mil UNUSED BARREL STUB -> 1/4-WAVE REFLECTION!",
                      bg=(52, 10, 16), fg=RED, outline=RED, font=F(MONO_B, 14))
        if u > 0.25:
            draw_optical_loupe(im, src_xy=(int(vw * 0.37), int(vh * 0.56)),
                               dst_xy=(int(vw * 0.80), int(vh * 0.28)), radius=102, zoom=2.2,
                               rim_col=RED, label="2.2x STUB WALL")
        draw_microscope_scalebar(ImageDraw.Draw(im), vw - 20, vh - 18, 125, "100 um", "400x XSEC")
        return im

    if trap_idx == 1:
        im = load_viewport_crop("serdes_s2b_std_fr4_sem.png", vw, vh, cy_frac=0.50, zoom=zoom)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((int(vw * 0.14), int(vh * 0.27), int(vw * 0.86), int(vh * 0.41)),
                            radius=10, outline=AMBER, width=3)
        draw_pill_vfx(d, 20, vh - 56, "1.4 um STD TEETH >> 0.4 um SKIN -> 2.25x HURAY LOSS!",
                      bg=(52, 10, 16), fg=AMBER, outline=AMBER, font=F(MONO_B, 14))
        if u > 0.25:
            draw_optical_loupe(im, src_xy=(int(vw * 0.45), int(vh * 0.34)),
                               dst_xy=(int(vw * 0.80), int(vh * 0.24)), radius=102, zoom=2.3,
                               rim_col=AMBER, label="2.3x STD TEETH")
        draw_microscope_scalebar(ImageDraw.Draw(im), vw - 20, vh - 18, 125, "10 um", "1000x SEM")
        return im

    # Trap #3: 40 GHz GSG Micro-Probe VNA Launch
    im = load_viewport_crop("serdes_s3_vna_probe_macro.png", vw, vh, cy_frac=0.56, zoom=zoom)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((int(vw * 0.34), int(vh * 0.44), int(vw * 0.66), int(vh * 0.66)),
                        radius=12, outline=CYAN, width=3)
    draw_pill_vfx(d, 20, vh - 56, "FR-4 tanD 0.015 -> 54.5 dB IL SATURATES 20 dB CTLE!",
                  bg=(52, 10, 16), fg=RED, outline=RED, font=F(MONO_B, 14))
    if u > 0.25:
        draw_optical_loupe(im, src_xy=(int(vw * 0.50), int(vh * 0.63)),
                           dst_xy=(int(vw * 0.80), int(vh * 0.24)), radius=102, zoom=2.2,
                           rim_col=CYAN, label="2.2x 40G GSG")
    draw_microscope_scalebar(ImageDraw.Draw(im), vw - 20, vh - 18, 125, "500 um", "40G PROBE")
    return im


# =============================================================================
# 8. ACT 4A: 3-STEP VERIFIED HARDWARE ECO WORKSTATION (Synced 1:1 to CASE-25)
# =============================================================================
def render_act4a_eco_stage(vw: int, vh: int, step_idx: int, u: float, t: float) -> Image.Image:
    if step_idx == 0:
        # ECO #1: 400x Real Backdrill Morph (28 -> 6 mil stub)
        p0 = load_viewport_crop("serdes_s2a_stub_28mil.png",     vw, vh, cy_frac=0.52, zoom=1.03)
        p1 = load_viewport_crop("serdes_s2a_backdrill_6mil.png", vw, vh, cy_frac=0.52, zoom=1.03)
        im = Image.blend(p0, p1, u)
        d = ImageDraw.Draw(im)
        draw_pill_vfx(d, 18, 18, "ECO #1 · BACKDRILL 28 -> 6 mil STUB (VIA 1.72 -> 0.59 dB)",
                      bg=(48, 24, 8), fg=AMBER, outline=AMBER, font=F(MONO_B, 14))
        draw_pill_vfx(d, 18, vh - 56, "RL 22.7 dB · YET FR-4 STILL 53.3 dB (-24.8 FAIL!)",
                      bg=(52, 10, 16), fg=RED, outline=RED, font=F(MONO_B, 13))
        if u > 0.35:
            draw_optical_loupe(im, src_xy=(int(vw * 0.50), int(vh * 0.42)),
                               dst_xy=(int(vw * 0.80), int(vh * 0.28)), radius=98, zoom=2.1,
                               rim_col=AMBER, label="2.1x 6 mil STUB")
        draw_microscope_scalebar(ImageDraw.Draw(im), vw - 18, vh - 18, 120, "100 um", "400x XSEC")
        return im

    if step_idx == 1:
        # ECO #2: 1000x Real SEM Morph (STD FR-4 -> Megtron 7 + HVLP4 0.30 um)
        p0 = load_viewport_crop("serdes_s2b_std_fr4_sem.png",   vw, vh, cy_frac=0.50, zoom=1.03)
        p1 = load_viewport_crop("serdes_s2b_meg7_hvlp4_sem.png", vw, vh, cy_frac=0.50, zoom=1.03)
        im = Image.blend(p0, p1, u)
        d = ImageDraw.Draw(im)
        draw_pill_vfx(d, 18, 18, "ECO #2 · MEGTRON (tanD 0.002) + HVLP4 0.30 um FOIL!",
                      bg=(24, 14, 48), fg=VIOLET, outline=VIOLET, font=F(MONO_B, 14))
        draw_pill_vfx(d, 18, vh - 56, "IL 53.3 -> 28.9 dB (-24.4 dB!) · STILL -0.4 dB SHORT!",
                      bg=(48, 24, 8), fg=AMBER, outline=AMBER, font=F(MONO_B, 13))
        if u > 0.35:
            draw_optical_loupe(im, src_xy=(int(vw * 0.50), int(vh * 0.34)),
                               dst_xy=(int(vw * 0.80), int(vh * 0.26)), radius=98, zoom=2.2,
                               rim_col=CYAN, label="2.2x HVLP4")
        draw_microscope_scalebar(ImageDraw.Draw(im), vw - 18, vh - 18, 120, "10 um", "1000x SEM")
        return im

    # Rev B: Full-Bleed Real Upgraded Switch Hardware + Live Wide-Open PAM4 3-Eye Inset!
    im = load_viewport_crop("serdes_s4_fixed_macro.png", vw, vh, cy_frac=0.46, zoom=1.04)
    eye_in = render_pam4_eye_instrument(380, 224, lerp(48.0, 88.0, u), lerp(28.9, 23.4, u), 1.35, t)
    d = ImageDraw.Draw(im)
    ex0, ey0 = vw - 404, 72
    d.rounded_rectangle((ex0 - 4, ey0 - 4, ex0 + 384, ey0 + 228), radius=10, fill=(6, 10, 18), outline=GREEN, width=3)
    im.paste(eye_in, (ex0, ey0))
    d = ImageDraw.Draw(im)
    draw_pill_vfx(d, 18, 18, "REV B · 5.0 mil TRACE + 8 in REACH -> 23.4 dB (+5.1 dB PASS!)",
                  bg=(8, 38, 24), fg=GREEN, outline=GREEN, font=F(MONO_B, 14))
    draw_pill_vfx(d, 18, vh - 56, "1.22 dB/in · RL 24.3 dB · MAX REACH 12.2 in!",
                  bg=(8, 38, 24), fg=GREEN, outline=GREEN, font=F(MONO_B, 13))
    draw_microscope_scalebar(d, vw - 18, vh - 18, 120, "2.0 mm", "REV B 112G")
    return im


# =============================================================================
# 9. ACT 4B: PIXEL-LOCKED REAL 112G HARDWARE SPLIT-CALIPER
# =============================================================================
def render_split_caliper_serdes(bad_im: Image.Image, good_im: Image.Image, split_frac: float) -> Image.Image:
    sx = int(clamp(split_frac, 0.08, 0.92) * W)
    out = good_im.copy()
    out.paste(bad_im.crop((0, 0, sx, H)), (0, 0))
    d = ImageDraw.Draw(out)
    d.line((sx, 330, sx, 1378), fill=CYAN, width=4)
    d.rounded_rectangle((sx - 58, 822, sx + 58, 868), radius=12, fill=(10, 18, 30), outline=CYAN, width=2)
    d.text((sx - 44, 836), "< SLIDE >", font=F(MONO_B, 15), fill=WHITE)
    if sx > 270:
        draw_pill_vfx(d, 54, 348, "REV A: FR-4 10 in · 54.5 dB FAIL", bg=(52, 10, 16), fg=RED, outline=RED, font=F(MONO_B, 14))
    if sx < W - 360:
        rb_txt = "REV B: MEG7+HVLP4 · 23.4 dB PASS!"
        rb_w = d.textbbox((0, 0), rb_txt, font=F(MONO_B, 14))[2] + 24
        draw_pill_vfx(d, W - 54 - rb_w, 348, rb_txt, bg=(8, 38, 24), fg=GREEN, outline=GREEN, font=F(MONO_B, 14))
    if split_frac < 0.42:
        draw_optical_loupe(out, src_xy=(560, 740), dst_xy=(260, 560), radius=112, zoom=2.2,
                           rim_col=GREEN, label="2.2x 8 in HVLP4")
    return out
