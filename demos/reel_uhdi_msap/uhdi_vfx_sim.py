#!/usr/bin/env python3
"""
uhdi_vfx_sim.py — Real-Time Interactive PBR & Electromagnetic VFX Engine for SMTInsider Reel #21 v2
=====================================================================================================
Provides 100% physically plausible, crystal-clear, interactive micro-physics simulations & live VFX:
  1. Act 1: Live 16 GHz differential signal wave pulses racing out of the 0.40 mm AI BGA + crimson
     impedance-mismatch reflections + live open/collapsed PAM4/NRZ eye diagram!
  2. Act 2: Live PBR Subtractive Acid-Etching Chamber (FeCl3 spray nozzles, real-time copper
     dissolution downward & laterally under blue dry-film photoresist, dynamic 72 deg trapezoid
     geometry coupled to both Etch Time & Trace Width 50->25 um sliders + live moving calipers!)
     and 500x AOI live current-arc open-circuit flash + 2.4x circular optical magnifying loupe!
  3. Act 3: Live physics VFX directly over real 2000x/5000x/1500x micrographs:
     - Trap #1: Live pulsing E-field flux lines + CAD ideal rectangle ghost vs -39% eaten copper!
     - Trap #2: Live 16 GHz skin-effect current wave (0.54 um) zig-zagging along 1.10 um SEM teeth
       with orange-red I^2R Joule heating sparks & visible amplitude decay!
     - Trap #3: Live pulsed 355 nm UV-laser beam firing into the microvia & refracting/scattering
       off protruding 2116 coarse glass fibers with thermal ablation sparks!
  4. Act 4: Dedicated interactive live simulator for EACH of the 3 mSAP engineering steps:
     - Step 1: 4-stage live mSAP process (2 um Seed -> 88 deg Vertical Resist Mold -> Cu2+ Ion
       Electroplating UPWARD -> Flash Etch -> Emerald Laser Reveal of pixel-locked 2000x slice)!
     - Step 2: Live dual-track 16 GHz Skin-Effect Signal Race (Jagged Subtractive vs Smooth mSAP)!
     - Step 3: Live interactive 0.40 mm BGA Escape Routing Simulator (1 track FAIL -> 3 mSAP -> 5 SAP)!
     - Sub-act 4B: 2000x Pixel-Locked Split-Caliper + live 2.0x circular optical magnifying loupe
       & 72 deg vs 88 deg angle protractors!
  5. Act 5: Live glowing high-speed emerald/gold signal pulses gliding along Hero mSAP AI PCB traces!
"""

import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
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
VIOLET = (182, 108, 255)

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


def add_glow_layer(base_im: Image.Image, glow_rgb: Image.Image, blur_r: float = 9.0, gain: float = 1.15) -> Image.Image:
    """Fast 1/2-res additive optical glow composite (authentic lens halo + sharp bright core!)."""
    gw, gh = glow_rgb.size
    small = glow_rgb.resize((gw // 2, gh // 2), Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(radius=blur_r * 0.5))
    halo = small.resize((gw, gh), Image.Resampling.BILINEAR)
    arr = np.asarray(base_im, dtype=np.float32)
    core = np.asarray(glow_rgb, dtype=np.float32)
    h_arr = np.asarray(halo, dtype=np.float32)
    out = np.clip(arr + core * 0.92 + h_arr * gain, 0, 255).astype(np.uint8)
    return Image.fromarray(out)


def draw_optical_loupe(im: Image.Image, src_cx: int, src_cy: int, dst_cx: int, dst_cy: int,
                       radius: int = 132, mag: float = 2.3, ring_col=CYAN, label: str = "2.3x ZOOM") -> Image.Image:
    """Authentic circular optical microscope magnifying loupe with glass specular highlight & crosshairs."""
    crop_r = max(24, int(round(radius / mag)))
    x0 = max(0, min(W - 2 * crop_r, src_cx - crop_r))
    y0 = max(0, min(H - 2 * crop_r, src_cy - crop_r))
    patch = im.crop((x0, y0, x0 + 2 * crop_r, y0 + 2 * crop_r)).resize((2 * radius, 2 * radius), Image.Resampling.BICUBIC)

    out = im.copy()
    mask = Image.new("L", (2 * radius, 2 * radius), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, 2 * radius - 1, 2 * radius - 1), fill=255)
    out.paste(patch, (dst_cx - radius, dst_cy - radius), mask)

    d = ImageDraw.Draw(out)
    # Leader line from source inspection zone to loupe if offset
    dist = math.hypot(dst_cx - src_cx, dst_cy - src_cy)
    if dist > radius * 0.5:
        ux, uy = (dst_cx - src_cx) / dist, (dst_cy - src_cy) / dist
        d.ellipse((src_cx - 28, src_cy - 28, src_cx + 28, src_cy + 28), outline=ring_col, width=2)
        d.line((src_cx + ux * 28, src_cy + uy * 28, dst_cx - ux * radius, dst_cy - uy * radius), fill=ring_col, width=2)

    # Metallic optical bezel + specular glass arc + crosshairs
    d.ellipse((dst_cx - radius - 4, dst_cy - radius - 4, dst_cx + radius + 4, dst_cy + radius + 4), outline=(14, 20, 30), width=6)
    d.ellipse((dst_cx - radius, dst_cy - radius, dst_cx + radius, dst_cy + radius), outline=ring_col, width=4)
    d.arc((dst_cx - radius + 10, dst_cy - radius + 10, dst_cx + radius - 10, dst_cy + radius - 10), start=205, end=275, fill=WHITE, width=3)
    d.line((dst_cx - 18, dst_cy, dst_cx + 18, dst_cy), fill=ring_col, width=2)
    d.line((dst_cx, dst_cy - 18, dst_cx, dst_cy + 18), fill=ring_col, width=2)
    if label:
        draw_pill_vfx(d, dst_cx - 64, dst_cy + radius - 16, label, bg=ring_col, fg=(8, 12, 18), font=F(MONO_B, 16), px=10, py=3)
    return out


# ==============================================================================
# CACHED PROCEDURAL PBR COPPER GRAIN & METALLOGRAPHIC TEXTURE BUFFERS
# ==============================================================================
_TEX = {}


def _get_pbr_textures(pw: int, ph: int):
    k = (pw, ph)
    if k in _TEX:
        return _TEX[k]
    rng = np.random.default_rng(7721)
    yy, xx = np.mgrid[0:ph, 0:pw].astype(np.float32)

    # Realistic etched polycrystalline copper grain (subtle warm metallic specular + micro-grain!)
    g1 = np.sin(xx * 0.08 + yy * 0.05) * np.cos(xx * 0.04 - yy * 0.09)
    g2 = np.sin(xx * 0.21 - yy * 0.14 + 1.3) * 0.5 + np.cos(xx * 0.35 + yy * 0.27) * 0.5
    noise = rng.normal(0.0, 0.08, (ph, pw)).astype(np.float32)
    grain = np.clip(0.84 + 0.14 * g1 + 0.09 * g2 + noise, 0.55, 1.18)
    # Warm brushed-copper metallic color map (RGB)
    cu_tex = np.stack([
        np.clip(226.0 * grain, 0, 255),
        np.clip(148.0 * grain, 0, 255),
        np.clip(92.0 * grain, 0, 255),
    ], axis=-1).astype(np.float32)

    # Authentic epoxy-glass dielectric (FR-4 / 1037 woven fiberglass bundles!)
    weave = 0.5 + 0.5 * np.sin(yy * 0.26 + 3.0 * np.sin(xx * 0.022))
    fibers = 0.5 + 0.5 * np.cos(xx * 0.32) * np.sin(yy * 0.32)
    diel_tex = np.stack([
        np.clip(38.0 + 34.0 * weave + 14.0 * fibers, 0, 255),
        np.clip(54.0 + 40.0 * weave + 16.0 * fibers, 0, 255),
        np.clip(36.0 + 24.0 * weave + 10.0 * fibers, 0, 255),
    ], axis=-1).astype(np.float32)

    _TEX[k] = (xx, yy, cu_tex, diel_tex)
    return _TEX[k]


# ==============================================================================
# 1. ACT 1 VFX: LIVE 16 GHz SIGNAL PULSES + REFLECTION RIPPLES ON REAL BGA BOARD
# ==============================================================================
def apply_act1_bga_signal_vfx(im: Image.Image, t: float, fail_mode: bool) -> Image.Image:
    """
    Animates glowing high-speed 16 GHz differential signal packets racing outward from the 0.40 mm AI BGA!
    In IDEAL CAD mode: crisp emerald/cyan pulses cruise at 100% amplitude.
    In REAL SUBTRACTIVE FAB mode: pulses hit the acid-undercut neck -> flash crimson reflections
    bouncing BACKWARD + forward signal collapses by -4.1 dB!
    """
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    dg = ImageDraw.Draw(glow)

    # 8 realistic radial diagonal escape tracks emanating from the center BGA array (x=540, y=735)
    bga_cx, bga_cy = 540.0, 740.0
    angles = [-2.55, -2.15, -1.05, -0.55, 0.45, 0.95, 2.10, 2.60]
    neck_r = 165.0
    max_r = 490.0

    for idx, ang in enumerate(angles):
        ca, sa = math.cos(ang), math.sin(ang)
        x0, y0 = bga_cx + ca * 48.0, bga_cy + sa * 48.0
        x_neck, y_neck = bga_cx + ca * neck_r, bga_cy + sa * neck_r
        x1, y1 = bga_cx + ca * max_r, bga_cy + sa * max_r

        # Faint luminous trace guide
        tr_col = (24, 96, 130) if not fail_mode else (108, 36, 44)
        dg.line((x0, y0, x1, y1), fill=tr_col, width=3)

        # Forward high-speed wave packets racing along the escape traces
        for p in range(3):
            u = (t * 0.62 + idx * 0.17 + p * 0.333) % 1.0
            r_cur = lerp(52.0, max_r, u)
            px, py = bga_cx + ca * r_cur, bga_cy + sa * r_cur
            if not fail_mode:
                # Full-strength emerald-cyan differential packet!
                col = CYAN if (idx % 2 == 0) else GREEN
                tail_r = max(48.0, r_cur - 56.0)
                dg.line((bga_cx + ca * tail_r, bga_cy + sa * tail_r, px, py), fill=col, width=6)
                dg.ellipse((px - 7, py - 7, px + 7, py + 7), fill=WHITE)
            else:
                if r_cur < neck_r:
                    tail_r = max(48.0, r_cur - 44.0)
                    dg.line((bga_cx + ca * tail_r, bga_cy + sa * tail_r, px, py), fill=GOLD, width=5)
                    dg.ellipse((px - 6, py - 6, px + 6, py + 6), fill=WHITE)
                else:
                    # Severely attenuated faint red packet past the acid undercut!
                    atten = math.exp(-(r_cur - neck_r) / 110.0)
                    rc = (int(255 * atten), int(65 * atten), int(75 * atten))
                    tail_r = max(neck_r, r_cur - 26.0)
                    dg.line((bga_cx + ca * tail_r, bga_cy + sa * tail_r, px, py), fill=rc, width=3)

        # In FAIL mode, draw crimson Z0-mismatch reflection waves bouncing BACKWARD into the BGA!
        if fail_mode:
            ru = (t * 0.85 + idx * 0.23) % 1.0
            r_ref = lerp(neck_r, 48.0, ru)
            rx, ry = bga_cx + ca * r_ref, bga_cy + sa * r_ref
            dg.line((rx, ry, bga_cx + ca * min(neck_r, r_ref + 34.0), bga_cy + sa * min(neck_r, r_ref + 34.0)), fill=RED, width=5)
            dg.ellipse((rx - 5, ry - 5, rx + 5, ry + 5), fill=AMBER)

            # Pulsing red failure spark ring at the undercut neck
            sp = 0.65 + 0.35 * math.sin(t * 14.0 + idx * 1.4)
            dg.ellipse((x_neck - 10 * sp, y_neck - 10 * sp, x_neck + 10 * sp, y_neck + 10 * sp), outline=RED, width=3)

    if fail_mode:
        # Expanding impedance-reflection shockwave around BGA escape perimeter
        sh_u = (t * 0.72) % 1.0
        sh_r = int(lerp(neck_r - 20, neck_r + 120, sh_u))
        fade = 1.0 - sh_u
        dg.ellipse((bga_cx - sh_r, bga_cy - sh_r, bga_cx + sh_r, bga_cy + sh_r),
                   outline=(int(255 * fade), int(64 * fade), int(76 * fade)), width=4)

    return add_glow_layer(im, glow, blur_r=11.0, gain=1.25)


# ==============================================================================
# 2. ACT 2A VFX: LIVE PBR SUBTRACTIVE ACID-ETCHING CHAMBER (100% CRYSTAL CLEAR!)
# ==============================================================================
def render_pbr_etch_chamber(etch_u: float, w_nom_um: float, t: float,
                            box=(40, 456, W - 40, 1268)) -> Image.Image:
    """
    Renders a photorealistic PBR cross-section of Subtractive Acid Etching IN REAL TIME!
      - Top FeCl3 acid spray nozzles firing glowing emerald-amber acid streams & droplets!
      - Blue dry-film photoresist caps masking 3 copper traces.
      - LIVE PHYSICAL COPPER DISSOLUTION: as etch_u goes 0 -> 1, acid eats DOWN between traces
        AND eats SIDEWAYS UNDER THE BLUE PHOTORESIST -> physically forming 72 deg trapezoids!
      - As w_nom_um drags 50 -> 25 um, the copper traces VISIBLY NARROW in real time until
        the top crown collapses -39% (15.3 um knife-edge)!
      - Live moving dimension calipers (W_bot, W_top, 72 deg angle arc, acid undercut arrows)!
    """
    x0, y0, x1, y1 = box
    pw, ph = x1 - x0, y1 - y0
    xx, yy, cu_tex, diel_tex = _get_pbr_textures(pw, ph)

    # Dark cleanroom chemical chamber backdrop
    canvas = np.zeros((ph, pw, 3), dtype=np.float32)
    canvas[:, :, 0] = 8.0 + 10.0 * (yy / ph)
    canvas[:, :, 1] = 14.0 + 14.0 * (yy / ph)
    canvas[:, :, 2] = 22.0 + 18.0 * (yy / ph)

    # Vertical layout inside chamber (ph = 812 px):
    y_nozzle = 42.0
    y_res_top = 248.0
    y_cu_top  = 324.0
    y_cu_bot  = 518.0   # 194 px = 15 um copper foil (crystal clear zoomed metallography scale!)
    y_diel_bot = 682.0  # FR-4 spread-glass dielectric
    y_gnd_bot  = 748.0  # Bottom return copper plane

    # 1. Bottom solid copper return plane + woven glass FR-4 dielectric
    m_diel = (yy >= y_cu_bot) & (yy < y_diel_bot)
    canvas[m_diel] = diel_tex[m_diel]
    m_gnd = (yy >= y_diel_bot) & (yy < y_gnd_bot)
    canvas[m_gnd] = cu_tex[m_gnd] * 0.88

    # 2. Copper trace geometry driven directly by w_nom_um (50->25 um) & etch_u (0->1)!
    # Scale: 50 um -> 226 px wide, 25 um -> 136 px wide (dramatic, crystal-clear visual shrinking!)
    u_w = clamp((50.0 - w_nom_um) / 25.0)
    w_bot_px = lerp(226.0, 140.0, u_w)
    # Lateral acid undercut at top crown grows proportionally with etch_u (and fixed 15um/tan(72 deg) = 4.87 um per side!)
    # Fraction of width eaten per side = (4.87 / w_nom_um) -> 9.7% at 50 um, 19.5% at 25 um (39% total crown loss!)
    inset_frac = clamp((4.874 / max(14.0, w_nom_um)) * etch_u, 0.0, 0.36)
    inset_px = w_bot_px * inset_frac
    w_top_px = max(24.0, w_bot_px - 2.0 * inset_px)

    centers = [pw * 0.21, pw * 0.50, pw * 0.79]
    cu_h = y_cu_bot - y_cu_top
    y_etch_floor = lerp(y_cu_top, y_cu_bot, clamp(etch_u * 1.05))

    # Build continuous etched copper mask (including subtle curved meniscus undercut beneath resist!)
    cu_mask = np.zeros((ph, pw), dtype=np.float32)
    in_cu_y = (yy >= y_cu_top) & (yy <= y_cu_bot)
    ny = np.clip((yy - y_cu_top) / max(1.0, cu_h), 0.0, 1.0)  # 0 at top, 1 at bottom

    # Un-etched sheet below y_etch_floor (during early etch_u < 0.95)
    if etch_u < 0.98:
        cu_mask[(yy >= y_etch_floor) & (yy <= y_cu_bot)] = 1.0

    # Three protected traces with progressive isotropic lateral undercut!
    for cx in centers:
        # Curved undercut profile: widest at bottom (w_bot_px/2), pinched inward near top (w_top_px/2)
        half_w = (w_top_px * 0.5) + (inset_px) * (ny ** 1.25)
        dist = np.abs(xx - cx)
        edge = np.clip((half_w - dist) / 2.5 + 0.5, 0.0, 1.0)
        cu_mask = np.maximum(cu_mask, edge * in_cu_y.astype(np.float32))

    # Add realistic specular rim shading along sloped copper sidewalls + jagged bottom bonding teeth!
    teeth = 5.5 * np.sin(xx * 0.52) * np.cos(xx * 0.19) * ((yy >= y_cu_bot - 9.0) & (yy <= y_cu_bot + 6.0))
    cu_shaded = cu_tex.copy()
    # Top-to-bottom PBR lighting gradient on copper
    cu_shaded *= (1.12 - 0.24 * ny)[:, :, None]
    # Apply copper onto canvas
    canvas = canvas * (1.0 - cu_mask[:, :, None]) + cu_shaded * cu_mask[:, :, None]

    # Add subtle jagged subtractive copper roughness teeth along base interface
    tooth_m = (yy >= y_cu_bot - 2.0) & (yy <= y_cu_bot + np.maximum(0.0, teeth)) & (cu_mask > 0.3)
    canvas[tooth_m] = cu_tex[tooth_m] * 0.85

    # 3. Translucent Sapphire-Blue Dry-Film Photoresist Caps sitting at ORIGINAL nominal width (w_bot_px)!
    # Because the resist stays at w_bot_px while copper shrinks underneath to w_top_px, the viewer IMMEDIATELY
    # sees the dramatic acid OVERHANG / UNDERCUT!!
    res_mask = np.zeros((ph, pw), dtype=np.float32)
    in_res_y = (yy >= y_res_top) & (yy <= y_cu_top + 2.0)
    for cx in centers:
        half_r = w_bot_px * 0.5
        edge = np.clip((half_r - np.abs(xx - cx)) / 2.0 + 0.5, 0.0, 1.0)
        res_mask = np.maximum(res_mask, edge * in_res_y.astype(np.float32))
    res_col = np.zeros((ph, pw, 3), dtype=np.float32)
    res_hi = np.clip(1.0 - (yy - y_res_top) / 76.0, 0.0, 1.0)
    res_col[:, :, 0] = 28.0 + 38.0 * res_hi
    res_col[:, :, 1] = 112.0 + 78.0 * res_hi
    res_col[:, :, 2] = 215.0 + 38.0 * res_hi
    canvas = canvas * (1.0 - 0.88 * res_mask[:, :, None]) + res_col * (0.88 * res_mask[:, :, None])

    # 4. Glowing FeCl3 Liquid Acid Bath pooling inside etched channels + lateral undercut glow!
    acid_active = smoothstep(0.02, 0.14, etch_u)
    if acid_active > 0.01:
        acid_pool = ((yy >= y_cu_top - 4.0) & (yy <= y_etch_floor + 4.0) & (cu_mask < 0.5)).astype(np.float32)
        wave = 0.72 + 0.28 * np.sin(xx * 0.055 + t * 8.0) * np.cos(yy * 0.08 - t * 6.0)
        acid_a = acid_pool * acid_active * 0.42 * wave
        canvas[:, :, 0] += 76.0 * acid_a
        canvas[:, :, 1] += 238.0 * acid_a
        canvas[:, :, 2] += 130.0 * acid_a

    # Convert to PIL and layer crisp glowing VFX: Spray Nozzles, Acid Jets, Reaction Bubbles, Calipers!
    panel = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))
    glow = Image.new("RGB", (pw, ph), (0, 0, 0))
    dg = ImageDraw.Draw(glow)
    dp = ImageDraw.Draw(panel)

    # Metallic Spray Bar & 4 FeCl3 Nozzles at top
    dp.rectangle((0, 0, pw, int(y_nozzle)), fill=(22, 30, 44))
    dp.line((0, int(y_nozzle), pw, int(y_nozzle)), fill=(78, 98, 128), width=2)
    nozzle_xs = [int(pw * f) for f in (0.14, 0.36, 0.64, 0.86)]
    for nx in nozzle_xs:
        dp.polygon([(nx - 20, int(y_nozzle)), (nx + 20, int(y_nozzle)), (nx + 10, int(y_nozzle) + 22), (nx - 10, int(y_nozzle) + 22)],
                   fill=(95, 114, 140), outline=WHITE)
        # Glowing acid fan spray cones & animated droplets raining down!
        if acid_active > 0.05:
            for ray in range(-3, 4):
                rx1 = nx + ray * 34
                ry1 = int(y_res_top + 60)
                dg.line((nx, int(y_nozzle) + 22, rx1, ry1), fill=(48, 225, 126), width=2)
                for k in range(3):
                    du = (t * 2.1 + k * 0.33 + abs(ray) * 0.11) % 1.0
                    dx = lerp(nx, rx1, du)
                    dy = lerp(y_nozzle + 24, y_etch_floor - 8, du)
                    dg.ellipse((dx - 4, dy - 6, dx + 4, dy + 6), fill=(120, 255, 168))

    # Animated glowing fizz bubbles & RED LATERAL UNDERCUT ARROWS right under the center resist overhangs!!
    cx_mid = centers[1]
    if etch_u > 0.25:
        for side in (-1, 1):
            # Reaction bubbles rising from the undercut pocket
            for b in range(5):
                bu = (t * 1.4 + b * 0.2 + (0.5 if side > 0 else 0.0)) % 1.0
                bx = cx_mid + side * (w_top_px * 0.5 + 8.0 + 18.0 * math.sin(b * 2.1))
                by = lerp(y_cu_bot - 22.0, y_cu_top + 10.0, bu)
                br = 4 + (b % 3)
                dg.ellipse((bx - br, by - br, bx + br, by + br), outline=(140, 255, 185), width=2)
            # Crimson lateral-undercut arrows showing acid eating SIDEWAYS beneath the resist cap!
            ax0 = cx_mid + side * (w_bot_px * 0.5 + 48.0)
            ax1 = cx_mid + side * (w_top_px * 0.5 + 10.0)
            ay = y_cu_top + 48.0
            draw_arrow(dg, ax0, ay, ax1, ay, RED, width=4, head=11)
            draw_arrow(dp, ax0, ay, ax1, ay, RED, width=3, head=10)

    # Ideal CAD vertical ghost outline (dashed white) on center trace -> makes missing eaten copper 100% OBVIOUS!
    for side in (-1, 1):
        gx = int(cx_mid + side * w_bot_px * 0.5)
        for yy_d in range(int(y_cu_top), int(y_cu_bot), 14):
            dp.line((gx, yy_d, gx, min(int(y_cu_bot), yy_d + 7)), fill=(220, 235, 255), width=2)

    # Red hatched missing-copper triangles on left/right of center trace when undercut is severe!
    if etch_u > 0.35:
        for side in (-1, 1):
            tri = [
                (cx_mid + side * w_bot_px * 0.5, y_cu_top),
                (cx_mid + side * w_top_px * 0.5, y_cu_top),
                (cx_mid + side * w_bot_px * 0.5, y_cu_bot),
            ]
            dg.polygon(tri, outline=RED)

    # Live Dynamic Caliper Annotations on the Center Trace!
    w_top_um = max(2.0, w_nom_um - 2.0 * 4.874 * etch_u)
    loss_pct = clamp((1.0 - w_top_um / max(1.0, w_nom_um)) * 100.0, 0.0, 95.0)
    ang_deg = lerp(90.0, 72.0, etch_u)
    bad = (loss_pct >= 24.0)

    # Top Crown Caliper (W_top)
    draw_arrow(dp, cx_mid - w_top_px * 0.5, y_res_top - 26, cx_mid + w_top_px * 0.5, y_res_top - 26,
               RED if bad else GOLD, width=3, head=10, both=True)
    dp.line((cx_mid - w_top_px * 0.5, y_res_top - 36, cx_mid - w_top_px * 0.5, y_cu_top), fill=RED if bad else GOLD, width=1)
    dp.line((cx_mid + w_top_px * 0.5, y_res_top - 36, cx_mid + w_top_px * 0.5, y_cu_top), fill=RED if bad else GOLD, width=1)
    draw_pill_vfx(dp, int(cx_mid - 142), int(y_res_top - 72),
                  f"W_TOP = {w_top_um:.1f} um (-{loss_pct:.0f}%)",
                  bg=RED if bad else GOLD, fg=WHITE if bad else (8, 12, 18), font=F(MONO_B, 18), px=12, py=5)

    # Bottom Width Caliper (W_bot)
    draw_arrow(dp, cx_mid - w_bot_px * 0.5, y_cu_bot + 26, cx_mid + w_bot_px * 0.5, y_cu_bot + 26,
               CYAN, width=3, head=10, both=True)
    draw_pill_vfx(dp, int(cx_mid - 108), int(y_cu_bot + 44),
                  f"W_BOT = {w_nom_um:.1f} um (CAD)",
                  bg=(14, 24, 38), fg=CYAN, font=F(MONO_B, 17), px=11, py=4)

    # Sidewall Angle Badge right next to the sloped wall
    draw_pill_vfx(dp, int(cx_mid + w_bot_px * 0.5 + 18), int(y_cu_bot - 58),
                  f"{ang_deg:.0f} deg WALL",
                  bg=RED if bad else AMBER, fg=WHITE if bad else (8, 12, 18), font=F(MONO_B, 17), px=10, py=4)

    # Layer labels on far left so ANY viewer understands every layer in 1 second!
    dp.text((16, int(y_nozzle + 32)), "FeCl3 ACID SPRAY", font=F(MONO_B, 16), fill=GREEN)
    dp.text((16, int(y_res_top + 22)), "PHOTORESIST", font=F(MONO_B, 15), fill=CYAN)
    dp.text((16, int(y_cu_top + 86)), "15 um COPPER", font=F(MONO_B, 15), fill=GOLD)
    dp.text((16, int(y_cu_bot + 108)), "FR-4 DIELECTRIC", font=F(MONO_B, 15), fill=SLATE)
    dp.text((16, int(y_diel_bot + 22)), "GND PLANE", font=F(MONO_B, 15), fill=AMBER)

    return add_glow_layer(panel, glow, blur_r=9.0, gain=1.25)


# ==============================================================================
# 3. ACT 2B VFX: 500x AOI LASER + LIVE OPEN-CIRCUIT ARC + 2.4x MAGNIFYING LOUPE
# ==============================================================================
def apply_act2_mousebite_vfx(im: Image.Image, t: float) -> Image.Image:
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    dg = ImageDraw.Draw(glow)

    # Horizontal AOI red optical scanline
    scan_y = lerp(320.0, 1340.0, (t * 0.16) % 1.0)
    dg.line((0, int(scan_y), W, int(scan_y)), fill=RED, width=5)

    # Electrical current rushing DOWN the broken center copper trace (x~635) and ARCING/STOPPING at the gap (y~950)!
    gap_x, gap_y = 635, 950
    for k in range(5):
        u = (t * 1.45 + k * 0.20) % 1.0
        py = lerp(320.0, gap_y - 45.0, u)
        dg.line((gap_x, int(py - 32), gap_x, int(py)), fill=CYAN, width=7)
        dg.ellipse((gap_x - 6, int(py) - 6, gap_x + 6, int(py) + 6), fill=WHITE)

    # Erratic open-circuit electrical spark burst right inside the severed mouse-bite gap!
    if math.sin(t * 24.0) > -0.2:
        pts = [(gap_x - 10, gap_y - 48), (gap_x + 16, gap_y - 18), (gap_x - 14, gap_y + 12), (gap_x + 6, gap_y + 42)]
        dg.line(pts, fill=AMBER, width=4)
        dg.ellipse((gap_x - 18, gap_y - 18, gap_x + 18, gap_y + 18), outline=RED, width=4)

    out = add_glow_layer(im, glow, blur_r=10.0, gain=1.35)
    # Authentic circular 2.4x optical magnifying loupe positioned cleanly to the left of the severed gap!
    out = draw_optical_loupe(out, gap_x, gap_y, dst_cx=255, dst_cy=690, radius=156, mag=2.4, ring_col=RED, label="2.4x OPEN GAP!")
    d = ImageDraw.Draw(out)
    draw_pill_vfx(d, 740, 916, "SEVERED TRACE!", bg=RED, fg=WHITE, font=F(MONO_B, 19), px=12, py=6)
    draw_pill_vfx(d, 740, 962, "R = OPEN CIRCUIT", bg=(24, 10, 14), fg=AMBER, font=F(MONO_B, 17), px=11, py=5)
    return out


# ==============================================================================
# 4. ACT 3 LIVE PHYSICS VFX OVER REAL 2000x / 5000x / 1500x MICROGRAPHS!
# ==============================================================================
def apply_act3_trap1_efield_vfx(im: Image.Image, t: float) -> Image.Image:
    """Live E-field flux lines + dashed ideal CAD rectangle ghost + -39% eaten copper highlight on 2000x slice!"""
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    dg = ImageDraw.Draw(glow)
    d_im = ImageDraw.Draw(im)

    # Three traces on uhdi_s2_trapezoid_cross_sec.png sit near cx=(175, 535, 895), y=775..1115, gnd y=1320
    for cx in (175, 535, 895):
        # Pulsing cyan-to-red E-field flux arcs from sloped sidewalls down to the return plane!
        for k in range(-3, 4):
            phase = (t * 1.6 + abs(k) * 0.22) % 1.0
            sx = cx + k * 28
            ex = cx + k * 46
            # Draw glowing field flux arc + moving field packet
            dg.line((sx, 1110, ex, 1312), fill=(36, 142, 200), width=2)
            px = lerp(sx, ex, phase)
            py = lerp(1110, 1312, phase)
            dg.ellipse((px - 5, py - 5, px + 5, py + 5), fill=CYAN if abs(k) <= 1 else RED)

        # Ideal CAD vertical rectangle ghost vs eroded 72 deg trapezoid!
        for side in (-1, 1):
            x_cad = cx + side * 116
            x_top = cx + side * 72
            for yy_d in range(775, 1112, 16):
                d_im.line((x_cad, yy_d, x_cad, min(1112, yy_d + 8)), fill=WHITE, width=2)
            # Glowing crimson missing-copper triangle
            tri = [(x_cad, 775), (x_top, 775), (x_cad, 1110)]
            dg.polygon(tri, outline=RED)

    out = add_glow_layer(im, glow, blur_r=9.0, gain=1.2)
    d = ImageDraw.Draw(out)
    draw_arrow(d, 535 - 72, 742, 535 + 72, 742, RED, width=3, head=10, both=True)
    draw_pill_vfx(d, 388, 690, "ONLY 15.3 um CROWN (-39%!)", bg=RED, fg=WHITE, font=F(MONO_B, 18), px=12, py=5)
    draw_pill_vfx(d, 675, 895, "EATEN BY ACID", bg=(32, 10, 14), fg=RED, font=F(MONO_B, 17), px=10, py=4)
    draw_arrow(d, 672, 910, 628, 865, RED, width=3, head=9)
    draw_pill_vfx(d, 68, 1218, "DISTORTED E-FIELD -> +/-10% Z0 DRIFT!", bg=(14, 24, 38), fg=CYAN, font=F(MONO_B, 18), px=12, py=5)
    return out


def apply_act3_trap2_skin_vfx(im: Image.Image, t: float) -> Image.Image:
    """
    Live 16 GHz High-Frequency Skin-Effect Current Wave physically zig-zagging along the jagged
    1.10 um SEM copper teeth (uhdi_s3_trap2_rough_tooth_sem.png), erupting with orange-red I^2R
    Joule heat sparks and visibly losing amplitude left-to-right!
    """
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    dg = ImageDraw.Draw(glow)

    # Approximate jagged bottom tooth contour across the real 5000x SEM plate (y ~ 1030..1180)
    xs = np.linspace(48, W - 48, 220)
    tooth_y = (1075.0
               + 44.0 * np.sin(xs * 0.048)
               + 26.0 * np.sin(xs * 0.115 + 1.2)
               + 15.0 * np.cos(xs * 0.21))

    # Draw glowing thin skin-depth ribbon (0.54 um) clinging strictly to the jagged copper teeth!
    pts = [(float(xs[i]), float(tooth_y[i])) for i in range(len(xs))]
    for i in range(len(pts) - 1):
        u = i / (len(pts) - 1)
        # Signal attenuates from bright cyan -> hot amber -> dim crimson left-to-right!
        col = (int(lerp(60, 255, u)), int(lerp(225, 68, u)), int(lerp(255, 78, u)))
        dg.line((pts[i], pts[i + 1]), fill=col, width=max(2, int(lerp(7, 3, u))))

    # Animated 16 GHz RF current packets racing along the jagged tooth contour + shooting Joule heat sparks!
    for k in range(7):
        u = (t * 0.42 + k * (1.0 / 7.0)) % 1.0
        idx = int(u * (len(pts) - 2))
        px, py = pts[idx]
        amp = lerp(1.0, 0.36, u)
        r = max(4, int(11 * amp))
        col = CYAN if u < 0.35 else (AMBER if u < 0.70 else RED)
        dg.ellipse((px - r, py - r, px + r, py + r), fill=WHITE, outline=col, width=3)
        # Shoot orange-red resistive I^2R heat sparks downward whenever a packet hits a jagged tooth peak!
        if tooth_y[idx] > 1105.0:
            for s in range(4):
                sa = math.radians(40 + s * 32 + 12 * math.sin(t * 20 + k))
                sl = 22.0 + 26.0 * ((t * 3.0 + s * 0.3) % 1.0)
                dg.line((px, py, px + math.cos(sa) * sl, py + math.sin(sa) * sl), fill=AMBER if s % 2 == 0 else RED, width=3)

    out = add_glow_layer(im, glow, blur_r=10.0, gain=1.35)
    d = ImageDraw.Draw(out)
    # Floating crystal-clear scale comparison: 0.54 um Skin Depth vs 1.10 um Tooth Height!
    draw_pill_vfx(d, 56, 868, "16 GHz CURRENT FORCED INTO TEETH -> 1.89x LOSS!", bg=RED, fg=WHITE, font=F(MONO_B, 18), px=12, py=5)
    draw_arrow(d, 165, 1020, 165, 1152, AMBER, width=4, head=10, both=True)
    draw_pill_vfx(d, 184, 1156, "TOOTH Rq = 1.10 um (2x SKIN DEPTH!)", bg=AMBER, fg=(8, 12, 18), font=F(MONO_B, 17), px=11, py=5)
    draw_pill_vfx(d, 690, 1218, "I^2R HEAT -> 3.18 dB/in!", bg=(36, 12, 14), fg=RED, font=F(MONO_B, 18), px=12, py=5)
    return out


def apply_act3_trap3_uvlaser_vfx(im: Image.Image, t: float) -> Image.Image:
    """
    Live 355 nm Pulsed UV-Laser Beam firing down into the real 1500x microvia (uhdi_s3_trap3_uv_via_glass_sem.png),
    striking the protruding coarse 2116 E-glass fiber bundles and scattering violet/cyan deflected rays & sparks!
    """
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    dg = ImageDraw.Draw(glow)

    pulse = 0.5 + 0.5 * math.sin(t * 14.0)
    via_cx = 472
    hit_l = (368, 935)
    hit_r = (588, 975)

    # Pulsing 355 nm UV-Laser beam coming vertically down into the microvia opening!
    bw = int(34 + 14 * pulse)
    dg.polygon([(via_cx - bw, 410), (via_cx + bw, 410), (via_cx + 16, 1110), (via_cx - 16, 1110)], fill=(120, 52, 235))
    dg.line((via_cx, 410, via_cx, 1105), fill=WHITE, width=int(6 + 5 * pulse))

    # Deflected / scattered UV-laser rays bouncing violently off protruding coarse 2116 glass fibers!
    for hx, hy, side in [(hit_l[0], hit_l[1], -1), (hit_r[0], hit_r[1], 1)]:
        dg.ellipse((hx - 18, hy - 18, hx + 18, hy + 18), fill=VIOLET, outline=WHITE, width=2)
        for r in range(5):
            ang = math.radians((155 + r * 18) if side < 0 else (-25 + r * 18))
            rl = 85 + 70 * ((t * 2.8 + r * 0.21) % 1.0)
            dg.line((hx, hy, hx + math.cos(ang) * rl, hy + math.sin(ang) * rl),
                    fill=CYAN if r % 2 == 0 else VIOLET, width=3)
        # Thermal resin-recession pocket sparks
        for s in range(4):
            sa = math.radians((200 + s * 22) if side < 0 else (-60 + s * 22))
            sl = 35 + 45 * ((t * 3.5 + s * 0.25) % 1.0)
            dg.ellipse((hx + math.cos(sa) * sl - 4, hy + math.sin(sa) * sl - 4,
                        hx + math.cos(sa) * sl + 4, hy + math.sin(sa) * sl + 4), fill=AMBER)

    out = add_glow_layer(im, glow, blur_r=11.0, gain=1.35)
    d = ImageDraw.Draw(out)
    draw_pill_vfx(d, via_cx - 122, 438, "355 nm UV LASER BEAM", bg=VIOLET, fg=WHITE, font=F(MONO_B, 18), px=12, py=5)
    draw_pill_vfx(d, 56, 868, "LASER DEFLECTED BY 2116 GLASS!", bg=RED, fg=WHITE, font=F(MONO_B, 17), px=11, py=5)
    draw_arrow(d, 310, 902, hit_l[0] - 12, hit_l[1] - 8, RED, width=3, head=10)
    draw_pill_vfx(d, 636, 932, "PROTRUDING GLASS STUBS", bg=AMBER, fg=(8, 12, 18), font=F(MONO_B, 17), px=11, py=5)
    draw_arrow(d, 632, 950, hit_r[0] + 14, hit_r[1], AMBER, width=3, head=10)
    draw_pill_vfx(d, 56, 1185, "RESIN RECESSION VOID -> PLATING CRACK!", bg=(36, 10, 16), fg=RED, font=F(MONO_B, 18), px=12, py=5)
    return out


# ==============================================================================
# 5. ACT 4 STEP 1: LIVE 4-STAGE mSAP ELECTROPLATING SIMULATOR (CRYSTAL CLEAR!)
# ==============================================================================
def render_pbr_msap_process(stage_t: float, t: float, box=(40, 470, W - 40, 1268)) -> Image.Image:
    """
    Shows the viewer IN 4 CRYSTAL-CLEAR LIVE ANIMATED STAGES why mSAP creates 88 deg rectangles:
      0.0 - 4.5s : STAGE 1 — 2 um ULTRA-THIN ELECTROLESS SEED LAYER on smooth dielectric (Rq 0.28 um)
      4.5 - 9.5s : STAGE 2 — VERTICAL 88 deg DRY-FILM PHOTORESIST MOLD (straight walled trenches!)
      9.5 - 16.5s: STAGE 3 — ELECTROPLATING COPPER UPWARD INSIDE THE MOLD (glowing Cu2+ ions!)
     16.5 - 21.0s: STAGE 4 — STRIP RESIST + 2-SECOND FLASH ETCH -> PERFECT 88 deg RECTANGLES!
    """
    x0, y0, x1, y1 = box
    pw, ph = x1 - x0, y1 - y0
    xx, yy, cu_tex, diel_tex = _get_pbr_textures(pw, ph)

    canvas = np.zeros((ph, pw, 3), dtype=np.float32)
    canvas[:, :, 0] = 7.0 + 9.0 * (yy / ph)
    canvas[:, :, 1] = 14.0 + 14.0 * (yy / ph)
    canvas[:, :, 2] = 22.0 + 18.0 * (yy / ph)

    y_anode   = 62.0
    y_res_top = 264.0
    y_cu_top  = 312.0
    y_cu_bot  = 518.0
    y_seed_top = y_cu_bot - 22.0  # 2 um ultra-thin electroless seed layer
    y_diel_bot = 680.0
    y_gnd_bot  = 742.0

    # Smooth 1037 / ABF dielectric + bottom ground plane
    m_diel = (yy >= y_cu_bot) & (yy < y_diel_bot)
    canvas[m_diel] = diel_tex[m_diel] * 0.92
    m_gnd = (yy >= y_diel_bot) & (yy < y_gnd_bot)
    canvas[m_gnd] = cu_tex[m_gnd] * 0.88

    # Stage progress curves
    u_seed  = smoothstep(0.0, 2.2, stage_t)
    u_res   = smoothstep(4.5, 6.8, stage_t) * (1.0 - smoothstep(16.2, 17.8, stage_t))
    u_plate = smoothstep(9.5, 15.8, stage_t)
    u_flash = smoothstep(17.5, 19.6, stage_t)

    centers = [pw * 0.21, pw * 0.50, pw * 0.79]
    w_tr = 152.0  # Clean 25 um vertical rectangular trace width!

    # 1. Ultra-thin 2 um copper seed layer (dissolves ONLY between traces during Stage 4 flash-etch!)
    if u_seed > 0.01:
        in_trace_x = np.zeros((ph, pw), dtype=bool)
        for cx in centers:
            in_trace_x |= (np.abs(xx - cx) <= w_tr * 0.5 + 2.0)
        seed_h = lerp(0.0, 22.0, u_seed)
        seed_gap_h = seed_h * (1.0 - u_flash)
        m_seed_tr = in_trace_x & (yy >= y_cu_bot - seed_h) & (yy <= y_cu_bot)
        m_seed_gp = (~in_trace_x) & (yy >= y_cu_bot - seed_gap_h) & (yy <= y_cu_bot)
        canvas[m_seed_tr] = cu_tex[m_seed_tr] * 1.05
        canvas[m_seed_gp] = cu_tex[m_seed_gp] * 1.05

    # 2. Electroplated 88 deg vertical rectangular copper growing UPWARD from the seed layer inside the mold!
    if u_plate > 0.01:
        cur_cu_top = lerp(y_seed_top, y_cu_top, u_plate)
        in_cu_y = (yy >= cur_cu_top) & (yy <= y_cu_bot)
        ny = np.clip((yy - cur_cu_top) / max(1.0, y_cu_bot - cur_cu_top), 0.0, 1.0)
        cu_m = np.zeros((ph, pw), dtype=np.float32)
        for cx in centers:
            # Razor-straight 88 deg vertical wall (only ~3 px taper across full 206 px height!)
            hw = w_tr * 0.5 - 3.5 * (1.0 - ny)
            cu_m = np.maximum(cu_m, np.clip((hw - np.abs(xx - cx)) / 2.0 + 0.5, 0.0, 1.0) * in_cu_y.astype(np.float32))
        cu_sh = cu_tex * (1.14 - 0.18 * ny)[:, :, None]
        canvas = canvas * (1.0 - cu_m[:, :, None]) + cu_sh * cu_m[:, :, None]

    # 3. Tall Vertical 88 deg Dry-Film Photoresist Mold Walls BETWEEN traces (leaves open vertical channels!)
    if u_res > 0.01:
        in_tr = np.zeros((ph, pw), dtype=bool)
        for cx in centers:
            in_tr |= (np.abs(xx - cx) <= w_tr * 0.5)
        res_cur_top = lerp(y_cu_bot, y_res_top, u_res)
        m_res = (~in_tr) & (yy >= res_cur_top) & (yy <= y_seed_top)
        res_hi = np.clip(1.0 - (yy - y_res_top) / 240.0, 0.0, 1.0)
        r_col = np.stack([26.0 + 36.0 * res_hi, 108.0 + 82.0 * res_hi, 215.0 + 38.0 * res_hi], axis=-1)
        canvas[m_res] = canvas[m_res] * 0.18 + r_col[m_res] * 0.82

    panel = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))
    glow = Image.new("RGB", (pw, ph), (0, 0, 0))
    dg = ImageDraw.Draw(glow)
    dp = ImageDraw.Draw(panel)

    # Top Electroplating Copper Anode Bar (active in Stage 3) + Cu2+ Ion Streams raining into the 3 trenches!
    dp.rectangle((0, 0, pw, int(y_anode)), fill=(28, 22, 18) if 9.0 <= stage_t <= 16.5 else (16, 22, 32))
    dp.line((0, int(y_anode), pw, int(y_anode)), fill=GOLD if 9.0 <= stage_t <= 16.5 else (56, 74, 98), width=3)

    if 9.2 <= stage_t <= 16.2:
        cur_top = lerp(y_seed_top, y_cu_top, u_plate)
        for cx in centers:
            for k in range(5):
                ix = cx + (k - 2) * 24
                iu = (t * 1.95 + k * 0.23 + cx * 0.002) % 1.0
                iy = lerp(y_anode + 12, cur_top - 4, iu)
                dg.line((ix, iy - 16, ix, iy), fill=GOLD, width=3)
                dg.ellipse((ix - 5, iy - 5, ix + 5, iy + 5), fill=CYAN)
            # Glowing bright emerald plating meniscus at rising copper surface!
            dg.line((cx - w_tr * 0.48, cur_top, cx + w_tr * 0.48, cur_top), fill=GREEN, width=5)

    # Flash-etch cyan laser shimmer removing ONLY the 2 um seed between traces in Stage 4!
    if 17.3 <= stage_t <= 20.0:
        for gx in [pw * 0.06, pw * 0.355, pw * 0.645, pw * 0.94]:
            dg.ellipse((gx - 52, y_cu_bot - 28, gx + 52, y_cu_bot + 10), fill=(36, 210, 240))

    # Stage Banner + Live Calipers once plated!
    if stage_t < 4.5:
        st_txt, st_col = "STAGE 1/4: 2 um SMOOTH SEED LAYER (Rq 0.28 um)", CYAN
    elif stage_t < 9.5:
        st_txt, st_col = "STAGE 2/4: VERTICAL 88 deg PHOTORESIST MOLD", CYAN
    elif stage_t < 16.5:
        st_txt, st_col = "STAGE 3/4: ELECTROPLATING COPPER UPWARD (Cu2+)", GOLD
    else:
        st_txt, st_col = "STAGE 4/4: FLASH-ETCH 2 um SEED -> 88 deg RECTANGLES!", GREEN

    draw_pill_vfx(dp, 24, 14, st_txt, bg=st_col, fg=(8, 12, 18), font=F(MONO_B, 19), px=14, py=5)

    # Layer labels on far left so every viewer understands all 4 stages instantly!
    dp.text((16, int(y_anode + 18)), "Cu2+ ANODE", font=F(MONO_B, 15), fill=GOLD if 9.0 <= stage_t <= 16.5 else SLATE)
    if u_res > 0.25:
        dp.text((16, int(y_res_top + 28)), "88 deg MOLD", font=F(MONO_B, 15), fill=CYAN)
    dp.text((16, int(y_cu_bot - 22)), "2 um SEED", font=F(MONO_B, 14), fill=WHITE)
    dp.text((16, int(y_cu_bot + 72)), "1037 / ABF", font=F(MONO_B, 15), fill=SLATE)
    dp.text((16, int(y_diel_bot + 20)), "GND PLANE", font=F(MONO_B, 15), fill=AMBER)

    if stage_t >= 16.5:
        cx_mid = centers[1]
        draw_arrow(dp, cx_mid - w_tr * 0.5, y_cu_top - 28, cx_mid + w_tr * 0.5, y_cu_top - 28, GREEN, width=3, head=10, both=True)
        draw_pill_vfx(dp, int(cx_mid - 168), int(y_cu_top - 72), "88 deg VERTICAL · W_TOP = 21.0 um!", bg=GREEN, fg=(8, 12, 18), font=F(MONO_B, 18), px=12, py=5)
        draw_pill_vfx(dp, int(cx_mid - 128), int(y_cu_bot + 28), "MIRROR-FLAT Rq = 0.28 um!", bg=(12, 34, 28), fg=GREEN, font=F(MONO_B, 18), px=12, py=5)

    return add_glow_layer(panel, glow, blur_r=9.0, gain=1.25)


# ==============================================================================
# 6. ACT 4 STEP 2: LIVE DUAL-TRACK 16 GHz SIGNAL RACE (SUBTRACTIVE vs mSAP!)
# ==============================================================================
def render_hf_signal_race(t: float, box=(40, 470, W - 40, 1268)) -> Image.Image:
    """
    INSTANT VISUAL COMPREHENSION OF SKIN-EFFECT LOSS @ 16 GHz (with real PBR metallic copper & fiberglass grain!):
      TOP HALF    (SUBTRACTIVE · Rq 1.10 um): Jagged copper teeth -> 16 GHz signal zig-zags,
                  shoots red I^2R heat sparks, and shrinks to a tiny 23% pulse (-12.7 dB / 4 in)!
      BOTTOM HALF (mSAP · Rq 0.28 um + 1037): Mirror-flat copper floor -> 16 GHz bullet pulse
                  glides smoothly at 78% amplitude (-8.6 dB / 4 in -> +4.14 dB SAVED!)!
    """
    x0, y0, x1, y1 = box
    pw, ph = x1 - x0, y1 - y0
    xx, yy, cu_tex, diel_tex = _get_pbr_textures(pw, ph)
    mid_y = ph // 2

    canvas = np.zeros((ph, pw, 3), dtype=np.float32)
    canvas[:, :, 0], canvas[:, :, 1], canvas[:, :, 2] = 8.0, 12.0, 19.0

    # Top lane PBR jagged subtractive copper + FR-4 dielectric
    y_sub_x = 168.0 + 34.0 * np.sin(xx * 0.095) + 18.0 * np.sin(xx * 0.23)
    m_sub_cu = (xx >= 24) & (xx <= pw - 24) & (yy >= 62) & (yy <= y_sub_x)
    m_sub_dl = (xx >= 24) & (xx <= pw - 24) & (yy > y_sub_x) & (yy <= 332)
    canvas[m_sub_cu] = cu_tex[m_sub_cu] * 0.94
    canvas[m_sub_dl] = diel_tex[m_sub_dl] * 0.85

    # Bottom lane PBR mirror-flat mSAP copper + smooth 1037/ABF dielectric
    y_msap_x = (mid_y + 168.0) + 4.5 * np.sin(xx * 0.12)
    m_m_cu = (xx >= 24) & (xx <= pw - 24) & (yy >= mid_y + 62) & (yy <= y_msap_x)
    m_m_dl = (xx >= 24) & (xx <= pw - 24) & (yy > y_msap_x) & (yy <= mid_y + 332)
    canvas[m_m_cu] = cu_tex[m_m_cu] * 1.06
    canvas[m_m_dl] = diel_tex[m_m_dl] * np.array([0.75, 0.98, 0.92], dtype=np.float32)

    panel = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))
    glow = Image.new("RGB", (pw, ph), (0, 0, 0))
    dp = ImageDraw.Draw(panel)
    dg = ImageDraw.Draw(glow)

    dp.line((0, mid_y, pw, mid_y), fill=(52, 72, 98), width=3)
    xs = np.linspace(24, pw - 24, 180)
    sub_y = 168.0 + 34.0 * np.sin(xs * 0.095) + 18.0 * np.sin(xs * 0.23)
    msap_y = (mid_y + 168.0) + 4.5 * np.sin(xs * 0.12)

    # Animated attenuated RF wave hugging jagged teeth!
    for i in range(len(xs) - 1):
        u = i / (len(xs) - 1)
        atten = math.exp(-1.55 * u)
        phase = xs[i] * 0.065 - t * 14.0
        wy = sub_y[i] + 22.0 * atten * math.sin(phase)
        wy2 = sub_y[i + 1] + 22.0 * math.exp(-1.55 * ((i + 1) / (len(xs) - 1))) * math.sin(xs[i + 1] * 0.065 - t * 14.0)
        col = (255, int(lerp(150, 56, u)), int(lerp(64, 72, u)))
        dg.line((float(xs[i]), float(wy), float(xs[i + 1]), float(wy2)), fill=col, width=max(2, int(6 * atten)))

    pu = (t * 0.36) % 1.0
    p_idx = int(pu * (len(xs) - 2))
    px, py = float(xs[p_idx]), float(sub_y[p_idx])
    p_att = math.exp(-1.55 * pu)
    pr = max(5, int(16 * p_att))
    dg.ellipse((px - pr, py - pr, px + pr, py + pr), fill=WHITE, outline=RED, width=3)
    for s in range(5):
        ang = math.radians(30 + s * 30)
        sl = 22 + 30 * ((t * 4.0 + s * 0.23) % 1.0)
        dg.line((px, py, px + math.cos(ang) * sl, py + math.sin(ang) * sl), fill=AMBER if s % 2 else RED, width=3)

    # Right-aligned pill helper (guarantees 22 px right margin!)
    def draw_right_pill(y, txt, bg, fg):
        f = F(MONO_B, 18)
        tw = dp.textbbox((0, 0), txt, font=f)[2]
        draw_pill_vfx(dp, pw - tw - 48, y, txt, bg=bg, fg=fg, font=f, px=12, py=5)

    draw_pill_vfx(dp, 24, 16, "SUBTRACTIVE · Rq 1.10 um TEETH (LOSS: 3.18 dB/in!)", bg=RED, fg=WHITE, font=F(MONO_B, 18), px=12, py=5)
    draw_right_pill(344, f"OUTPUT: {int(23 + 3 * math.sin(t * 4))}% (-12.7 dB)", (42, 12, 18), RED)

    # Bottom lane smooth emerald RF bullet wave!
    for i in range(len(xs) - 1):
        u = i / (len(xs) - 1)
        atten = math.exp(-0.35 * u)
        wy = msap_y[i] + 28.0 * atten * math.sin(xs[i] * 0.065 - t * 14.0)
        wy2 = msap_y[i + 1] + 28.0 * math.exp(-0.35 * ((i + 1) / (len(xs) - 1))) * math.sin(xs[i + 1] * 0.065 - t * 14.0)
        dg.line((float(xs[i]), float(wy), float(xs[i + 1]), float(wy2)), fill=GREEN if i % 2 == 0 else CYAN, width=5)

    mx, my = float(xs[p_idx]), float(msap_y[p_idx])
    dg.ellipse((mx - 15, my - 15, mx + 15, my + 15), fill=WHITE, outline=GREEN, width=4)
    dg.line((max(24.0, mx - 76.0), my, mx, my), fill=GREEN, width=6)

    draw_pill_vfx(dp, 24, mid_y + 16, "mSAP · Rq 0.28 um SMOOTH SEED + 1037 (2.15 dB/in!)", bg=GREEN, fg=(8, 12, 18), font=F(MONO_B, 18), px=12, py=5)
    draw_right_pill(ph - 58, "OUTPUT: 78% (+4.14 dB SAVED!)", (10, 38, 28), GREEN)

    return add_glow_layer(panel, glow, blur_r=9.0, gain=1.3)


# ==============================================================================
# 7. ACT 4 STEP 3: LIVE INTERACTIVE 0.40 mm BGA ESCAPE ROUTING SIMULATOR!
# ==============================================================================
def render_bga_escape_sim(mode_idx: int, route_u: float, t: float, box=(40, 470, W - 40, 1268)) -> Image.Image:
    """
    Photorealistic top-down metallic 0.40 mm pitch BGA ENIG pad array (210 um pads, 190 um clear channel!):
      mode 0 (SUBTRACTIVE 50/50 um): 1 fat trace squeezes through -> 2nd trace COLLIDES WITH RED DRC SPARKS! (4 layers)
      mode 1 (mSAP 25/25 um):        3 crisp emerald traces glide smoothly through the exact same 190 um gap! (3 layers)
      mode 2 (SAP/ABF 15/15 um):     5 ultra-fine golden traces glide effortlessly through the gap! (2 layers)
    """
    x0, y0, x1, y1 = box
    pw, ph = x1 - x0, y1 - y0
    # Deep glossy midnight-blue PCB solder-mask backdrop!
    panel = Image.new("RGB", (pw, ph), (9, 24, 46))
    glow = Image.new("RGB", (pw, ph), (0, 0, 0))
    dp = ImageDraw.Draw(panel)
    dg = ImageDraw.Draw(glow)

    # Subtle PCB glass-weave grid sheen
    for gx in range(0, pw, 48):
        dp.line((gx, 0, gx, ph), fill=(13, 32, 58), width=1)
    for gy in range(0, ph, 48):
        dp.line((0, gy, pw, gy), fill=(13, 32, 58), width=1)

    # 3x2 high-magnification 0.40 mm BGA ENIG Pad Grid (pitch = 320 px -> 0.40 mm; pad diam = 168 px -> 0.21 mm; gap = 152 px -> 190 um!)
    pitch = 320
    pad_r = 84
    col_xs = [pw // 2 - pitch, pw // 2, pw // 2 + pitch]
    row_ys = [255, 575]

    # Draw golden ENIG metallic circular BGA pads with specular ring & solder-mask clearance halo!
    for cx in col_xs:
        for cy in row_ys:
            dp.ellipse((cx - pad_r - 12, cy - pad_r - 12, cx + pad_r + 12, cy + pad_r + 12), fill=(6, 16, 32), outline=(26, 60, 96), width=2)
            dp.ellipse((cx - pad_r, cy - pad_r, cx + pad_r, cy + pad_r), fill=(198, 152, 62), outline=GOLD, width=3)
            dp.ellipse((cx - pad_r + 14, cy - pad_r + 14, cx + pad_r - 14, cy + pad_r - 14), fill=(228, 184, 88))
            dp.arc((cx - pad_r + 18, cy - pad_r + 18, cx + pad_r - 18, cy + pad_r - 18), 205, 290, fill=WHITE, width=3)
            # Microvia center in pad (VIPPO)
            dp.ellipse((cx - 16, cy - 16, cx + 16, cy + 16), fill=(120, 84, 34), outline=GOLD, width=2)

    # Dimension caliper showing exact 190 um clear channel gap between 0.40 mm BGA pads!
    ch_l = col_xs[0] + pad_r + 12
    ch_r = col_xs[1] - pad_r - 12
    draw_arrow(dp, ch_l, 128, ch_r, 128, CYAN, width=3, head=10, both=True)
    dp.line((ch_l, 118, ch_l, row_ys[0]), fill=CYAN, width=1)
    dp.line((ch_r, 118, ch_r, row_ys[0]), fill=CYAN, width=1)
    draw_pill_vfx(dp, (ch_l + ch_r) // 2 - 110, 82, "190 um CLEAR CHANNEL", bg=(10, 26, 44), fg=CYAN, font=F(MONO_B, 17), px=10, py=4)

    # Route live glowing copper traces through BOTH BGA channels (left gap & right gap)!
    gap_centers = [(col_xs[0] + col_xs[1]) // 2, (col_xs[1] + col_xs[2]) // 2]
    y_start = ph - 28
    y_end = int(lerp(ph - 28, 152, smoothstep(0.0, 1.0, route_u)))

    if mode_idx == 0:
        # SUBTRACTIVE (50/50 um): 1 fat trace passes, 2nd trace COLLIDES into BGA pad with RED DRC SPARKS!
        for gc in gap_centers:
            # 1 passing fat amber trace (width = 36 px -> 50 um)
            dp.line((gc - 18, y_start, gc - 18, y_end), fill=(215, 134, 62), width=36)
            dg.line((gc - 18, y_start, gc - 18, y_end), fill=AMBER, width=6)
            # 2nd attempted trace collides with pad edge at y=575!
            col_y = max(y_end, row_ys[1] + 24)
            dp.line((gc + 42, y_start, gc + 42, col_y), fill=(175, 42, 54), width=36)
            dg.line((gc + 42, y_start, gc + 42, col_y), fill=RED, width=8)
            if y_end <= row_ys[1] + 40:
                sp = 0.7 + 0.3 * math.sin(t * 18.0)
                dg.ellipse((gc + 42 - 26 * sp, row_ys[1] - 26 * sp, gc + 42 + 26 * sp, row_ys[1] + 26 * sp), outline=RED, width=5)
                draw_pill_vfx(dp, gc - 12, row_ys[1] - 78, "DRC SHORT!", bg=RED, fg=WHITE, font=F(MONO_B, 16), px=9, py=4)
        head_txt, head_col = "SUBTRACTIVE 50/50 um: ONLY 1 TRACK / CHANNEL (4 LAYERS!)", RED
    elif mode_idx == 1:
        # mSAP (25/25 um): 3 crisp emerald traces race cleanly through the exact same 190 um channel!
        for gc in gap_centers:
            for off in (-38, 0, 38):
                tx = gc + off
                dp.line((tx, y_start, tx, y_end), fill=(48, 198, 140), width=18)
                dg.line((tx, y_start, tx, y_end), fill=GREEN, width=5)
                # Animated signal pulse dot climbing each trace!
                pu = (t * 0.9 + abs(off) * 0.01) % 1.0
                py = lerp(y_start, max(165, y_end), pu)
                dg.ellipse((tx - 6, py - 6, tx + 6, py + 6), fill=WHITE)
        head_txt, head_col = "mSAP 25/25 um: 3 TRACKS / CHANNEL PASS! (3 LAYERS · -25%)", GREEN
    else:
        # SAP / ABF (15/15 um): 5 ultra-fine gold traces race effortlessly through!
        for gc in gap_centers:
            for off in (-48, -24, 0, 24, 48):
                tx = gc + off
                dp.line((tx, y_start, tx, y_end), fill=(238, 188, 66), width=11)
                dg.line((tx, y_start, tx, y_end), fill=GOLD, width=4)
                pu = (t * 1.1 + (off + 50) * 0.008) % 1.0
                py = lerp(y_start, max(165, y_end), pu)
                dg.ellipse((tx - 5, py - 5, tx + 5, py + 5), fill=WHITE)
        head_txt, head_col = "SAP / ABF 15/15 um: 5 TRACKS / CHANNEL! (ULTRA-HDI)", GOLD

    draw_pill_vfx(dp, 24, 18, head_txt, bg=head_col, fg=(8, 12, 18) if mode_idx != 0 else WHITE, font=F(MONO_B, 18), px=13, py=5)
    draw_pill_vfx(dp, 24, ph - 54, "0.40 mm BGA PITCH · 210 um ENIG PADS", bg=(8, 18, 34), fg=SLATE, font=F(MONO_B, 16), px=10, py=4)
    return add_glow_layer(panel, glow, blur_r=9.0, gain=1.25)


# ==============================================================================
# 8. ACT 5 VFX: GLOWING HIGH-SPEED PULSES RACING ON HERO mSAP AI SUBSTRATE
# ==============================================================================
def apply_act5_hero_pulses(im: Image.Image, t: float) -> Image.Image:
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    dg = ImageDraw.Draw(glow)
    # 6 clean diagonal emerald/gold signal pulses gliding along the lower Hero mSAP PCB area (y=980..1640)
    tracks = [
        ((140, 1520), (540, 1180)),
        ((260, 1580), (620, 1220)),
        ((940, 1500), (580, 1160)),
        ((820, 1580), (500, 1240)),
        ((120, 1340), (460, 1080)),
        ((960, 1330), (620, 1070)),
    ]
    for i, ((x0, y0), (x1, y1)) in enumerate(tracks):
        u = (t * 0.45 + i * 0.17) % 1.0
        px, py = lerp(x0, x1, u), lerp(y0, y1, u)
        tx, ty = lerp(x0, x1, max(0.0, u - 0.14)), lerp(y0, y1, max(0.0, u - 0.14))
        col = GREEN if i % 2 == 0 else GOLD
        dg.line((tx, ty, px, py), fill=col, width=5)
        dg.ellipse((px - 6, py - 6, px + 6, py + 6), fill=WHITE)
    return add_glow_layer(im, glow, blur_r=10.0, gain=1.15)
