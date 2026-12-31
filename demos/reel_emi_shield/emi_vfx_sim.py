#!/usr/bin/env python3
"""
emi_vfx_sim.py — Real-Time Interactive Electromagnetic & PBR VFX Engine for SMTInsider Reel #22
================================================================================================
Verified directly against src/engine/calculators/ext_emi_slot_shield.js (Ott 2009 Ch. 6,
Schelkunoff Plane-Wave SE, CISPR 32 / FCC Part 15 Class B 3 m limits, lambda/20 via fence):
  1. Act 1: Live 2.4 / 5.0 GHz slot-antenna radiation waves erupting from emi_s1_shield_can_macro.png
     (with seamless solid-lid metal patch before the interactive [CUT 30 mm SLOT!] toggle click!).
  2. Act 2A: Live PBR Brushed Nickel-Silver Slot-Antenna & Surface Eddy-Current Simulator driven in
     real time by BOTH [SLOT LENGTH L: 3 -> 30 mm] and [FREQ: 1 -> 5 GHz] sliders!
  3. Act 2B: Real EMC Anechoic Chamber Near-Field H-Probe glowing magnetic field heatmap + 2.4x loupe!
  4. Act 3: Dedicated live EM wave VFX directly over all 3 real lab plates:
     - Trap #1: Detouring eddy-current streamlines + dipole E-field arcs across the 30 mm slot!
     - Trap #2: 5.0 GHz RF waves pouring right underneath the shield wall through the 500x FR-4 slice!
     - Trap #3: Capacitive coupling arcs jumping from golden traces onto the floating clip-mounted lid!
  5. Act 4: Dedicated interactive live simulator for EACH of the 3 EMC engineering steps:
     - Step 1: Live Aperture Morph (1x 30 mm Slot -> 10x 3.0 mm Circular Vents, fc: 5 -> 58.6 GHz)!
     - Step 2: Live Dual-Lane Waveguide-Below-Cutoff Honeycomb Sim (0.25 mm vs 1.5 mm deep, +16 dB)!
     - Step 3: Live Top-Down 2D Electromagnetic Cavity & Ground-Via Fence Sim (15 -> 5 -> 1.5 mm)!
     - Sub-act 4B: Pixel-locked Macro Split-Caliper + live 2.0x circular optical magnifying loupe!
  6. Act 5: Glowing 360 deg emerald perimeter containment + SMA RF signal pulses on Hero RF Module!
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


def add_glow_layer(base_im: Image.Image, glow_rgb: Image.Image, blur_r: float = 9.0, gain: float = 1.25) -> Image.Image:
    gw, gh = glow_rgb.size
    small = glow_rgb.resize((gw // 2, gh // 2), Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(radius=blur_r * 0.5))
    halo = small.resize((gw, gh), Image.Resampling.BILINEAR)
    arr = np.asarray(base_im, dtype=np.float32)
    core = np.asarray(glow_rgb, dtype=np.float32)
    h_arr = np.asarray(halo, dtype=np.float32)
    return Image.fromarray(np.clip(arr + core * 0.92 + h_arr * gain, 0, 255).astype(np.uint8))


def draw_optical_loupe(im: Image.Image, src_cx: int, src_cy: int, dst_cx: int, dst_cy: int,
                       radius: int = 136, mag: float = 2.2, ring_col=CYAN, label: str = "2.2x ZOOM") -> Image.Image:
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
        d.ellipse((src_cx - 28, src_cy - 28, src_cx + 28, src_cy + 28), outline=ring_col, width=2)
        d.line((src_cx + ux * 28, src_cy + uy * 28, dst_cx - ux * radius, dst_cy - uy * radius), fill=ring_col, width=2)
    d.ellipse((dst_cx - radius - 4, dst_cy - radius - 4, dst_cx + radius + 4, dst_cy + radius + 4), outline=(14, 20, 30), width=6)
    d.ellipse((dst_cx - radius, dst_cy - radius, dst_cx + radius, dst_cy + radius), outline=ring_col, width=4)
    d.arc((dst_cx - radius + 10, dst_cy - radius + 10, dst_cx + radius - 10, dst_cy + radius - 10), start=205, end=275, fill=WHITE, width=3)
    d.line((dst_cx - 18, dst_cy, dst_cx + 18, dst_cy), fill=ring_col, width=2)
    d.line((dst_cx, dst_cy - 18, dst_cx, dst_cy + 18), fill=ring_col, width=2)
    if label:
        bb = d.textbbox((0, 0), label, font=F(MONO_B, 16))
        draw_pill_vfx(d, dst_cx - (bb[2] - bb[0]) // 2 - 10, dst_cy + radius - 16, label, bg=ring_col, fg=(8, 12, 18), font=F(MONO_B, 16), px=10, py=3)
    return out


# ==============================================================================
# CACHED PBR BRUSHED NICKEL-SILVER & PCB TEXTURES
# ==============================================================================
_TEX = {}


def _get_metal_textures(pw: int, ph: int):
    k = (pw, ph)
    if k in _TEX:
        return _TEX[k]
    rng = np.random.default_rng(2201)
    yy, xx = np.mgrid[0:ph, 0:pw].astype(np.float32)

    # Anisotropic horizontal brushed nickel-silver (CuNi18Zn20) metallic texture!
    row_streaks = rng.normal(0.0, 0.055, (ph, 1)).astype(np.float32)
    fine_grain  = rng.normal(0.0, 0.025, (ph, pw)).astype(np.float32)
    sheen = 0.88 + 0.16 * np.cos((xx / pw - 0.42) * math.pi) * np.cos((yy / ph - 0.50) * math.pi * 0.7)
    val = np.clip(sheen + row_streaks + fine_grain, 0.48, 1.18)
    metal = np.stack([
        np.clip(174.0 * val, 0, 255),
        np.clip(176.0 * val, 0, 255),
        np.clip(172.0 * val, 0, 255),
    ], axis=-1).astype(np.float32)
    _TEX[k] = (xx, yy, metal)
    return _TEX[k]


def eval_aperture_se_db(f_ghz: float, L_mm: float, wall_mm: float = 0.25, count: int = 1, is_circular: bool = False):
    """Exact Ott (2009) Ch. 6 Waveguide-Below-Cutoff formula matching ext_emi_slot_shield.js."""
    c0 = 299.792458  # mm * GHz
    lam_mm = c0 / max(0.01, f_ghz)
    L = max(0.3, L_mm)
    fc_ghz = c0 / (1.706 * L) if is_circular else c0 / (2.0 * L)
    k_depth = 31.98 if is_circular else 27.29
    n_pen = 10.0 * math.log10(max(1, count))
    if L >= lam_mm * 0.5:
        return 0.0, fc_ghz, 0.0
    base_se = 20.0 * math.log10(lam_mm / (2.0 * L))
    depth_db = k_depth * (wall_mm / L) * math.sqrt(max(0.0, 1.0 - (f_ghz / fc_ghz) ** 2)) if f_ghz < fc_ghz else 0.0
    return max(0.0, base_se - n_pen + depth_db), fc_ghz, depth_db


# ==============================================================================
# 1. ACT 1 VFX: SOLID CAN (>450 dB) vs CUTTING ONE 30 mm SLOT (RADIATION BLAST!)
# ==============================================================================
def apply_act1_slot_radiation_vfx(im: Image.Image, t: float, slot_open: bool) -> Image.Image:
    """
    On emi_s1_shield_can_macro.png:
      - Before click (slot_open=False): seamlessly seals the slot with brushed nickel-silver lid copy
        from right above the slot so the viewer literally sees a SOLID 0.25 mm metal shield trapping RF!
      - After click (slot_open=True): the 30 mm slot slices open glowing crimson-amber, firing dipole
        voltage arcs across the slot & huge expanding 2.4/5.0 GHz EM radiation waves across the entire PCB!
    """
    out = im.copy()
    # The slot in emi_s1_shield_can_macro.png sits horizontally across center near x=200..880, y=910..1015
    slot_cx, slot_cy = 540, 960
    if not slot_open:
        # Seamless metal patch from clean brushed lid strip just above the slot (y=750..885) -> 100% solid lid!
        patch = out.crop((185, 750, 895, 888))
        mask = Image.new("L", patch.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle((8, 8, patch.width - 9, patch.height - 9), radius=14, fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(radius=6))
        out.paste(patch, (185, 892), mask)

        # Subtle calm trapped emerald/cyan RF pulses contained strictly INSIDE the solid metal perimeter!
        glow = Image.new("RGB", (W, H), (0, 0, 0))
        dg = ImageDraw.Draw(glow)
        for k in range(3):
            u = (t * 0.55 + k * 0.33) % 1.0
            rx, ry = int(lerp(40, 360, u)), int(lerp(28, 255, u))
            fade = (1.0 - u) * 0.65
            dg.rounded_rectangle((slot_cx - rx, slot_cy - ry, slot_cx + rx, slot_cy + ry),
                                 radius=24, outline=(int(40 * fade), int(235 * fade), int(185 * fade)), width=4)
        out = add_glow_layer(out, glow, blur_r=8.0, gain=1.0)
        d = ImageDraw.Draw(out)
        draw_pill_vfx(d, 355, 938, "SOLID 0.25 mm LID · SE > 450 dB", bg=GREEN, fg=(8, 12, 18), font=F(MONO_B, 18), px=13, py=6)
        return out

    # SLOT OPEN (FAIL MODE): Blazing crimson slot antenna + concentric radiating EM wavefronts!
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    dg = ImageDraw.Draw(glow)

    # Glowing red-amber electric dipole field bursting across the 30 mm slot!
    dg.rounded_rectangle((215, 916, 865, 1004), radius=12, outline=RED, width=6)
    for sx in range(255, 835, 48):
        # Sinusoidal half-wave voltage amplitude peak at slot center, zero at ends!
        amp = math.sin(math.pi * (sx - 215) / 650.0)
        pulse = 0.6 + 0.4 * math.sin(t * 16.0)
        if amp > 0.15:
            y_off = int(38 * amp * pulse)
            draw_arrow(dg, sx, slot_cy - y_off, sx, slot_cy + y_off, AMBER if amp > 0.6 else RED, width=3, head=8, both=True)

    # Huge concentric 2.4 / 5.0 GHz crimson electromagnetic radiation waves blasting outward from the slot!
    for w in range(5):
        u = (t * 0.72 + w * 0.20) % 1.0
        rx = int(lerp(180, 660, u))
        ry = int(lerp(55, 580, u))
        fade = (1.0 - u) ** 1.1
        col = (int(255 * fade), int(lerp(145, 55, u) * fade), int(72 * fade))
        dg.ellipse((slot_cx - rx, slot_cy - ry, slot_cx + rx, slot_cy + ry), outline=col, width=max(2, int(8 * fade)))

    out = add_glow_layer(out, glow, blur_r=11.0, gain=1.35)
    d = ImageDraw.Draw(out)
    draw_arrow(d, 224, 882, 856, 882, RED, width=3, head=11, both=True)
    draw_pill_vfx(d, 380, 834, "L = 30 mm SLOT ANTENNA!", bg=RED, fg=WHITE, font=F(MONO_B, 19), px=13, py=5)
    return out


# ==============================================================================
# 2. ACT 2A VFX: LIVE PBR SLOT-ANTENNA & SURFACE EDDY-CURRENT SIMULATOR!!
# ==============================================================================
def render_pbr_slot_antenna_sim(slot_L_mm: float, freq_ghz: float, t: float,
                                box=(40, 456, W - 40, 1268)) -> Image.Image:
    """
    CRYSTAL-CLEAR REAL-TIME PHYSICS OF WHY A SLOT RADIATES:
      - Photorealistic brushed nickel-silver metal shield wall.
      - Bright cyan RF surface eddy currents flowing vertically across the inside of the metal can.
      - As slot_L_mm grows (3 -> 30 mm), the dark slot physically stretches horizontally!
      - The eddy-current streamlines PHYSICALLY DETOUR around both ends of the slot (potential flow!),
        charging the center gap with glowing +/- E-field dipole voltage and shooting pulsing crimson
        electromagnetic radiation waves proportional to real Ott aperture leakage (10^(-SE/20))!
    """
    x0, y0, x1, y1 = box
    pw, ph = x1 - x0, y1 - y0
    xx, yy, metal = _get_metal_textures(pw, ph)

    se_db, fc_ghz, _ = eval_aperture_se_db(freq_ghz, slot_L_mm, 0.25, 1, False)
    leak = clamp(10.0 ** (-se_db / 22.0), 0.04, 1.0)
    bad = (se_db < 15.0)
    res_hit = (se_db <= 1.0)

    # Cut clean physical dark slot opening horizontally across center of PBR brushed nickel-silver lid!
    cx, cy = pw * 0.5, ph * 0.50
    slot_half_w = lerp(34.0, 368.0, clamp((slot_L_mm - 3.0) / 27.0))
    slot_half_h = 26.0

    canvas = metal.copy()
    # Dark interior PCB circuitry visible deep inside the cut slot
    in_slot = (np.abs(xx - cx) <= slot_half_w) & (np.abs(yy - cy) <= slot_half_h)
    canvas[in_slot] = np.array([10.0, 16.0, 26.0], dtype=np.float32)

    # Subtle glowing RF radiation heat aura radiating outward from slot center into free space!
    r_ell = np.sqrt(((xx - cx) / max(45.0, slot_half_w * 0.85)) ** 2 + ((yy - cy) / max(45.0, slot_half_w * 0.55)) ** 2)
    wave_k = 3.6 + 1.8 * freq_ghz
    rings = np.maximum(0.0, np.sin(r_ell * wave_k - t * 11.0)) ** 2
    env = np.exp(-r_ell * 0.75) * leak * 0.75
    canvas[:, :, 0] += 255.0 * rings * env
    canvas[:, :, 1] += (76.0 if bad else 210.0) * rings * env
    canvas[:, :, 2] += (88.0 if bad else 245.0) * rings * env

    panel = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))
    glow = Image.new("RGB", (pw, ph), (0, 0, 0))
    dp = ImageDraw.Draw(panel)
    dg = ImageDraw.Draw(glow)

    # Metallic chamfer rim around the physical slot opening
    sx0, sy0, sx1, sy1 = int(cx - slot_half_w), int(cy - slot_half_h), int(cx + slot_half_w), int(cy + slot_half_h)
    dp.rounded_rectangle((sx0, sy0, sx1, sy1), radius=10, fill=(9, 15, 24), outline=RED if bad else CYAN, width=3)

    # 1. LIVE DETOURING SURFACE EDDY-CURRENT STREAMLINES (vertical currents forced AROUND both ends of the slot!)
    n_lines = 13
    for i in range(n_lines):
        x_nom = lerp(70.0, pw - 70.0, i / (n_lines - 1))
        dx0 = x_nom - cx
        pts = []
        for k in range(52):
            u = k / 51.0
            py = lerp(42.0, ph - 42.0, u)
            dy = py - cy
            # Exact smooth potential-flow deflection around horizontal slit of half-width slot_half_w!
            if abs(dx0) < slot_half_w + 16.0:
                sgn = 1.0 if dx0 >= 0 else -1.0
                # Extra lateral detour pushes current outside the slot tips near y = cy!
                push = ((slot_half_w + 26.0) - abs(dx0)) * math.exp(-(dy / 96.0) ** 2)
                px = x_nom + sgn * push
            else:
                sgn = 1.0 if dx0 >= 0 else -1.0
                push = 18.0 * math.exp(-((abs(dx0) - slot_half_w) / 90.0)) * math.exp(-(dy / 110.0) ** 2)
                px = x_nom + sgn * push
            pts.append((px, py))

        detoured = abs(dx0) < slot_half_w + 12.0
        line_col = (246, 158, 42) if (detoured and bad) else (52, 196, 238)
        dp.line(pts, fill=line_col, width=2)
        dg.line(pts, fill=line_col, width=2)

        # Animated glowing current charge packets flowing down every streamline!
        for p in range(2):
            pu = (t * 0.65 + i * 0.09 + p * 0.5) % 1.0
            idx = int(pu * (len(pts) - 2))
            qx, qy = pts[idx]
            dg.ellipse((qx - 5, qy - 5, qx + 5, qy + 5), fill=WHITE if not detoured else AMBER)

    # 2. OSCILLATING HALF-WAVE DIPOLE VOLTAGE (+ / -) & E-FIELD ARROWS ACROSS THE SLOT GAP!
    n_e = max(3, int(slot_half_w / 34.0))
    osc = math.sin(t * 14.0)
    for k in range(-n_e, n_e + 1):
        ex = cx + k * (slot_half_w * 0.85 / max(1, n_e))
        env_e = math.cos((ex - cx) / max(1.0, slot_half_w) * (math.pi * 0.5))
        if env_e > 0.25:
            col_e = RED if bad else GOLD
            e_len = int(20 * env_e * (0.65 + 0.35 * abs(osc)))
            draw_arrow(dg, ex, cy - e_len, ex, cy + e_len, col_e, width=3, head=7, both=True)

    # 3. EXPANDING ELLIPTICAL RADIATION WAVEFRONTS IN FREE SPACE!
    for w in range(4):
        wu = (t * (0.55 + 0.14 * freq_ghz) + w * 0.25) % 1.0
        rx = int(lerp(slot_half_w * 0.6, pw * 0.52, wu))
        ry = int(lerp(35, ph * 0.48, wu))
        fa = (1.0 - wu) * leak
        if fa > 0.06:
            rc = (int(255 * fa), int(76 * fa) if bad else int(215 * fa), int(94 * fa) if bad else int(252 * fa))
            dg.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), outline=rc, width=max(2, int(7 * fa)))

    out = add_glow_layer(panel, glow, blur_r=9.0, gain=1.25)
    d = ImageDraw.Draw(out)

    # Live Dynamic Caliper Dimension Arrows riding right above & below the growing slot!
    draw_arrow(d, sx0, sy0 - 30, sx1, sy0 - 30, RED if bad else GOLD, width=3, head=11, both=True)
    d.line((sx0, sy0 - 40, sx0, sy0), fill=RED if bad else GOLD, width=1)
    d.line((sx1, sy0 - 40, sx1, sy0), fill=RED if bad else GOLD, width=1)
    pill_txt = f"SLOT L = {slot_L_mm:4.1f} mm · f_res = {fc_ghz:4.1f} GHz"
    bb = d.textbbox((0, 0), pill_txt, font=F(MONO_B, 18))
    draw_pill_vfx(d, int(cx - (bb[2] - bb[0]) // 2 - 12), sy0 - 76, pill_txt,
                  bg=RED if res_hit else (AMBER if bad else GOLD), fg=WHITE if res_hit else (8, 12, 18), font=F(MONO_B, 18), px=12, py=5)

    se_txt = "RESONANCE COLLAPSE: SE = 0.0 dB!" if res_hit else f"SHIELDING SE = {se_db:4.1f} dB @ {freq_ghz:.1f} GHz"
    bb2 = d.textbbox((0, 0), se_txt, font=F(MONO_B, 19))
    draw_pill_vfx(d, int(cx - (bb2[2] - bb2[0]) // 2 - 12), sy1 + 26, se_txt,
                  bg=RED if bad else GREEN, fg=WHITE if bad else (8, 12, 18), font=F(MONO_B, 19), px=13, py=5)

    draw_pill_vfx(d, 20, 18, "RF SURFACE EDDY CURRENTS (DETOURING AROUND SLOT!)", bg=(10, 20, 34), fg=CYAN, font=F(MONO_B, 16), px=11, py=5)
    return out


# ==============================================================================
# 3. ACT 2B VFX: NEAR-FIELD H-PROBE THERMAL/EM HEATMAP + 2.4x OPTICAL LOUPE
# ==============================================================================
def apply_act2_hprobe_heatmap_vfx(im: Image.Image, t: float) -> Image.Image:
    # In emi_s2_emc_chamber_probe.png, the golden H-probe loop hovers directly over the diagonal slot near (512, 995)!
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    dg = ImageDraw.Draw(glow)

    px, py = 512, 1005
    # Glowing crimson-amber near-field RF hotspot pouring along the diagonal slot underneath the probe!
    pulse = 0.78 + 0.22 * math.sin(t * 10.0)
    dg.line((310, 1185, 735, 955), fill=(255, 72, 62), width=int(24 * pulse))
    dg.line((360, 1158, 685, 982), fill=(255, 196, 68), width=int(10 * pulse))

    # Expanding magnetic H-field flux loops threading directly through the golden H-probe loop!
    for k in range(4):
        u = (t * 0.85 + k * 0.25) % 1.0
        r = int(lerp(22, 155, u))
        fa = 1.0 - u
        dg.ellipse((px - r, py - int(r * 0.72), px + r, py + int(r * 0.72)),
                   outline=(int(255 * fa), int(lerp(220, 64, u) * fa), int(78 * fa)), width=max(2, int(6 * fa)))

    out = add_glow_layer(im, glow, blur_r=12.0, gain=1.35)
    out = draw_optical_loupe(out, 512, 985, dst_cx=245, dst_cy=655, radius=152, mag=2.4, ring_col=RED, label="2.4x H-PROBE PEAK!")
    d = ImageDraw.Draw(out)
    draw_pill_vfx(d, 560, 1165, "HOTSPOT: +18 dB OVER LIMIT!", bg=RED, fg=WHITE, font=F(MONO_B, 18), px=12, py=5)
    draw_arrow(d, 640, 1162, 545, 1045, RED, width=3, head=10)
    return out


# ==============================================================================
# 4. ACT 3 LIVE EM WAVE VFX OVER ALL 3 REAL LAB PLATES!
# ==============================================================================
def apply_act3_trap1_slot_vfx(im: Image.Image, t: float) -> Image.Image:
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    dg = ImageDraw.Draw(glow)
    cx, cy = 540, 960
    # Smooth curved potential-flow cyan eddy-current streamlines detouring around the 30 mm slot tips!
    for i, sx in enumerate([295, 390, 480, 540, 600, 690, 785]):
        dx0 = sx - cx
        sgn = 1.0 if dx0 >= 0 else -1.0
        pts = []
        for k in range(44):
            py = lerp(695.0, 1225.0, k / 43.0)
            dy = py - cy
            push = ((355.0 - abs(dx0)) if abs(dx0) < 345.0 else 18.0) * math.exp(-(dy / 108.0) ** 2)
            pts.append((sx + sgn * push, py))
        dg.line(pts, fill=CYAN, width=3)
        pu = (t * 0.72 + i * 0.14) % 1.0
        qx, qy = pts[int(pu * (len(pts) - 2))]
        dg.ellipse((qx - 6, qy - 6, qx + 6, qy + 6), fill=WHITE)

    # Pulsing red dipole E-field + radiation rings!
    for k in range(4):
        u = (t * 0.75 + k * 0.25) % 1.0
        rx, ry = int(lerp(180, 520, u)), int(lerp(50, 360, u))
        fa = 1.0 - u
        dg.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), outline=(int(255 * fa), int(72 * fa), int(86 * fa)), width=max(2, int(6 * fa)))
    dg.rounded_rectangle((215, 916, 865, 1004), radius=10, outline=RED, width=5)

    out = add_glow_layer(im, glow, blur_r=10.0, gain=1.3)
    d = ImageDraw.Draw(out)
    draw_arrow(d, 224, 875, 856, 875, RED, width=3, head=11, both=True)
    draw_pill_vfx(d, 355, 825, "LONGEST L = 30 mm -> 5.0 GHz RESONANCE!", bg=RED, fg=WHITE, font=F(MONO_B, 17), px=12, py=5)
    draw_pill_vfx(d, 64, 1210, "EDDY CURRENTS DETOUR -> SE DROPS TO 0.0 dB!", bg=(34, 10, 16), fg=AMBER, font=F(MONO_B, 17), px=12, py=5)
    return out


def apply_act3_trap2_via_leak_vfx(im: Image.Image, t: float) -> Image.Image:
    """
    On emi_s3_via_fence_cross_sec.png (500x real cross-section of metal shield wall + 2 sparse far-apart vias):
    Animates glowing 5.0 GHz electromagnetic wavefronts POURING STRAIGHT UNDERNEATH the metal shield wall
    through the translucent FR-4 dielectric corridor between the two sparse vias!
    """
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    dg = ImageDraw.Draw(glow)

    # Dielectric corridor between the two vias sits across x=140..940, y=820..1240 (two FR-4 layers!)
    for layer_y in (905, 1110):
        # Continuous traveling 5.0 GHz sine wavefront pouring left-to-right right underneath the shield wall!
        xs = np.linspace(135, 945, 110)
        pts = [(float(xs[i]), float(layer_y + 32.0 * math.sin(xs[i] * 0.042 - t * 13.0))) for i in range(len(xs))]
        dg.line(pts, fill=RED, width=5)
        for p in range(4):
            u = (t * 0.52 + p * 0.25 + (0.12 if layer_y > 1000 else 0.0)) % 1.0
            px = lerp(145, 935, u)
            py = layer_y + 32.0 * math.sin(px * 0.042 - t * 13.0)
            dg.ellipse((px - 10, py - 10, px + 10, py + 10), fill=WHITE, outline=AMBER, width=3)
            draw_arrow(dg, px - 42, layer_y, px + 12, layer_y, AMBER, width=4, head=10)

    out = add_glow_layer(im, glow, blur_r=10.0, gain=1.35)
    d = ImageDraw.Draw(out)
    draw_arrow(d, 140, 1295, 940, 1295, RED, width=4, head=12, both=True)
    draw_pill_vfx(d, 232, 1244, "VIA GAP = 15 mm (10x TOO WIDE vs lam/20 = 1.5 mm!)", bg=RED, fg=WHITE, font=F(MONO_B, 17), px=12, py=5)
    draw_pill_vfx(d, 64, 710, "5.0 GHz WAVES LEAK RIGHT UNDER SHIELD WALL!", bg=(36, 12, 16), fg=AMBER, font=F(MONO_B, 18), px=12, py=5)
    return out


def apply_act3_trap3_clip_vfx(im: Image.Image, t: float) -> Image.Image:
    """
    On emi_s3_ungrounded_clip_macro.png (golden differential traces passing directly underneath the floating
    clip-mounted shield wall edge!): animates high-speed clock pulses -> capacitive E-field coupling arcs
    jumping UP onto the floating metal shield -> energizing the entire metal can into a radiating monopole!
    """
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    dg = ImageDraw.Draw(glow)

    # Golden traces pass diagonally from bottom-right (1000, 1380) up under the floating wall edge near (465, 1020)!
    for off in (-32, 34):
        for k in range(3):
            u = (t * 0.72 + k * 0.33) % 1.0
            px = lerp(980, 450, u) + off
            py = lerp(1360, 1030, u) + off * 0.45
            dg.line((px + 55, py + 34, px, py), fill=GOLD, width=6)
            dg.ellipse((px - 7, py - 7, px + 7, py + 7), fill=WHITE)

    # Capacitive coupling lightning arcs jumping UP across the air gap from traces onto the floating shield edge!
    for j, (tx, ty) in enumerate([(470, 1035), (555, 1085), (645, 1135)]):
        sp = 0.5 + 0.5 * math.sin(t * 18.0 + j * 1.9)
        if sp > 0.3:
            pts = [(tx, ty), (tx - 16, ty - 42), (tx + 12, ty - 84), (tx - 10, ty - 126)]
            dg.line(pts, fill=CYAN if j == 1 else RED, width=4)
            dg.ellipse((tx - 18, ty - 134, tx + 6, ty - 110), outline=RED, width=3)

    # Floating outer metal shield lid glowing crimson & radiating monopole waves upward!
    for w in range(4):
        u = (t * 0.68 + w * 0.25) % 1.0
        r = int(lerp(90, 480, u))
        fa = 1.0 - u
        dg.arc((390 - r, 720 - r, 390 + r, 720 + r), start=200, end=355,
               fill=(int(255 * fa), int(76 * fa), int(94 * fa)), width=max(2, int(7 * fa)))

    out = add_glow_layer(im, glow, blur_r=10.0, gain=1.35)
    d = ImageDraw.Draw(out)
    draw_pill_vfx(d, 56, 705, "FLOATING SHIELD = MONOPOLE ANTENNA!", bg=RED, fg=WHITE, font=F(MONO_B, 18), px=12, py=5)
    draw_pill_vfx(d, 500, 920, "STRAY CAPACITANCE COUPLING!", bg=AMBER, fg=(8, 12, 18), font=F(MONO_B, 17), px=11, py=5)
    draw_arrow(d, 580, 958, 535, 1020, AMBER, width=3, head=10)
    draw_pill_vfx(d, 64, 1220, "CLIP AIR GAP OVER HIGH-SPEED TRACES!", bg=(36, 12, 16), fg=RED, font=F(MONO_B, 18), px=12, py=5)
    return out


# ==============================================================================
# 5. ACT 4 STEP 1: LIVE APERTURE MORPH (1x 30 mm SLOT -> 10x 3.0 mm CIRCULAR VENTS)
# ==============================================================================
def render_aperture_split_sim(split_u: float, t: float, box=(40, 470, W - 40, 1268)) -> Image.Image:
    """
    Watches ONE radiating 30 mm crimson slot physically split into 10 small 3.0 mm circular vents!
      - Before split (split_u=0): long 30 mm slot, huge eddy-current detour, SE = 6.6 dB @ 2.4 GHz (RED!)
      - After split  (split_u=1): 10x 3.0 mm circular holes (fc = 58.6 GHz!), eddy currents glide cleanly
        straight between the holes, SE jumps immediately to 19.0 dB @ 2.4 GHz (EMERALD GREEN!)
    """
    x0, y0, x1, y1 = box
    pw, ph = x1 - x0, y1 - y0
    xx, yy, metal = _get_metal_textures(pw, ph)
    cx, cy = pw * 0.5, ph * 0.50

    u = smoothstep(0.0, 1.0, split_u)
    L_eff = lerp(30.0, 3.0, u)
    cnt   = 1 if u < 0.5 else 10
    se_db, fc_ghz, _ = eval_aperture_se_db(2.4, L_eff, 0.25, cnt, u >= 0.5)
    leak = clamp(10.0 ** (-se_db / 22.0), 0.06, 1.0)

    canvas = metal.copy()
    # Build morphing aperture mask: smoothly divides long slot into 2 rows x 5 staggered 3.0 mm circular vents!
    hole_centers = []
    for row, ry in enumerate([cy - 54, cy + 54]):
        for col in range(5):
            hx = lerp(cx - 260, cx + 260, col / 4.0) + (28 if row == 1 else -28)
            hole_centers.append((hx, ry))

    if u < 0.5:
        uu = u * 2.0
        shw = lerp(355.0, 36.0, uu)
        in_ap = (np.abs(xx - cx) <= shw) & (np.abs(yy - cy) <= 26.0)
        canvas[in_ap] = np.array([10.0, 16.0, 26.0], dtype=np.float32)
    else:
        uu = (u - 0.5) * 2.0
        r_h = lerp(6.0, 32.0, uu)
        in_ap = np.zeros((ph, pw), dtype=bool)
        for hx, ry in hole_centers:
            in_ap |= (((xx - hx) ** 2 + (yy - ry) ** 2) <= r_h * r_h)
        canvas[in_ap] = np.array([10.0, 16.0, 26.0], dtype=np.float32)

    panel = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))
    glow = Image.new("RGB", (pw, ph), (0, 0, 0))
    dp = ImageDraw.Draw(panel)
    dg = ImageDraw.Draw(glow)

    # Vertical RF eddy currents: wildly detoured for 30 mm slot -> SNAP STRAIGHT through the metal bridges between 10 holes!
    detour_amp = 1.0 - u
    for i in range(13):
        x_nom = lerp(70.0, pw - 70.0, i / 12.0)
        dx0 = x_nom - cx
        pts = []
        for k in range(48):
            py = lerp(48.0, ph - 48.0, k / 47.0)
            dy = py - cy
            push = 0.0
            if abs(dx0) < 360.0:
                sgn = 1.0 if dx0 >= 0 else -1.0
                push = ((370.0 - abs(dx0)) * detour_amp) * math.exp(-(dy / 96.0) ** 2)
            pts.append((x_nom + (1.0 if dx0 >= 0 else -1.0) * push, py))
        lcol = GREEN if u > 0.6 else (AMBER if abs(dx0) < 350 else CYAN)
        dp.line(pts, fill=lcol, width=2)
        dg.line(pts, fill=lcol, width=2)
        pu = (t * 0.72 + i * 0.09) % 1.0
        qx, qy = pts[int(pu * (len(pts) - 2))]
        dg.ellipse((qx - 5, qy - 5, qx + 5, qy + 5), fill=WHITE)

    # Draw bright rims around holes or slot + collapsing radiation rings!
    if u < 0.5:
        shw = lerp(355.0, 36.0, u * 2.0)
        dp.rounded_rectangle((cx - shw, cy - 26, cx + shw, cy + 26), radius=10, outline=RED, width=3)
        for w in range(3):
            wu = (t * 0.75 + w * 0.33) % 1.0
            fa = (1.0 - wu) * leak
            dg.ellipse((cx - lerp(120, 440, wu), cy - lerp(40, 300, wu), cx + lerp(120, 440, wu), cy + lerp(40, 300, wu)),
                       outline=(int(255 * fa), int(76 * fa), int(94 * fa)), width=4)
    else:
        r_h = lerp(6.0, 32.0, (u - 0.5) * 2.0)
        for hx, ry in hole_centers:
            dp.ellipse((hx - r_h, ry - r_h, hx + r_h, ry + r_h), outline=GREEN, width=3)
            dg.ellipse((hx - r_h, ry - r_h, hx + r_h, ry + r_h), outline=CYAN, width=2)

    out = add_glow_layer(panel, glow, blur_r=9.0, gain=1.2)
    d = ImageDraw.Draw(out)
    top_txt = "10x 3.0 mm CIRCULAR VENTS -> fc = 58.6 GHz (+12.4 dB JUMP!)" if u >= 0.7 else "SPLITTING 30 mm SLOT INTO 10x 3.0 mm CIRCULAR VENTS..."
    draw_pill_vfx(d, 24, 18, top_txt, bg=GREEN if u >= 0.7 else GOLD, fg=(8, 12, 18), font=F(MONO_B, 18), px=12, py=5)
    bot_txt = f"SAME AIRFLOW · SE @ 2.4 GHz: {se_db:4.1f} dB (fc = {fc_ghz:.1f} GHz)"
    draw_pill_vfx(d, 24, ph - 56, bot_txt, bg=(10, 34, 28) if u >= 0.7 else (36, 12, 18), fg=GREEN if u >= 0.7 else RED, font=F(MONO_B, 18), px=12, py=5)
    return out


# ==============================================================================
# 6. ACT 4 STEP 2: LIVE DUAL-LANE WAVEGUIDE-BELOW-CUTOFF HONEYCOMB SIMULATOR!
# ==============================================================================
def render_waveguide_honeycomb_sim(t: float, box=(40, 470, W - 40, 1268)) -> Image.Image:
    """
    INSTANT VISUAL CLARITY OF OTT'S WAVEGUIDE-BELOW-CUTOFF DEPTH BONUS (+32 * t/d dB!):
      TOP LANE    (0.25 mm THIN WALL · 3.0 mm VENT): 2.4 GHz RF wave leaks through thin opening (SE = 19.0 dB)
      BOTTOM LANE (1.50 mm DEEP HONEYCOMB · 3.0 mm): Cool blue airflow passes freely at 100%, while 2.4 GHz
                  RF wave decays EXPONENTIALLY inside the deep metal tunnel (+16.0 dB -> 32.3 dB TOTAL SE!)!
    """
    x0, y0, x1, y1 = box
    pw, ph = x1 - x0, y1 - y0
    xx, yy, metal = _get_metal_textures(pw, ph)
    mid_y = ph // 2

    canvas = np.zeros((ph, pw, 3), dtype=np.float32)
    canvas[:, :, 0], canvas[:, :, 1], canvas[:, :, 2] = 8.0, 13.0, 21.0

    # Top lane: THIN 0.25 mm metallic shield wall (x=470..505 -> 35 px thin wall) with 3.0 mm vent opening at y=165..265!
    m_top_wall = (xx >= 472) & (xx <= 506) & (yy >= 68) & (yy <= mid_y - 26) & ~((yy >= 175) & (yy <= 265))
    canvas[m_top_wall] = metal[m_top_wall]

    # Bottom lane: DEEP 1.50 mm metallic honeycomb tunnel (x=370..610 -> 240 px deep!) with same 3.0 mm tunnel at y=mid+175..265!
    m_bot_wall = (xx >= 370) & (xx <= 610) & (yy >= mid_y + 68) & (yy <= ph - 26) & ~((yy >= mid_y + 175) & (yy <= mid_y + 265))
    canvas[m_bot_wall] = metal[m_bot_wall] * 1.05

    panel = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))
    glow = Image.new("RGB", (pw, ph), (0, 0, 0))
    dp = ImageDraw.Draw(panel)
    dg = ImageDraw.Draw(glow)

    dp.line((0, mid_y, pw, mid_y), fill=(52, 72, 98), width=3)

    # --- TOP LANE: 2.4 GHz RF WAVE LEAKING THROUGH THIN 0.25 mm WALL ---
    cy_t = 220
    xs = np.linspace(30, pw - 30, 160)
    pts_t = []
    for xv in xs:
        amp = 52.0 if xv < 472 else (52.0 * math.exp(-(xv - 472) / 55.0) if xv <= 506 else 24.0)
        pts_t.append((float(xv), float(cy_t + amp * math.sin(xv * 0.055 - t * 12.0))))
    for i in range(len(pts_t) - 1):
        col = AMBER if pts_t[i][0] > 506 else RED
        dg.line((pts_t[i], pts_t[i + 1]), fill=col, width=4)

    # Cool blue airflow arrows streaming through top opening
    for k in range(3):
        ax = lerp(320, 690, (t * 0.45 + k * 0.33) % 1.0)
        draw_arrow(dg, ax - 36, cy_t - 22, ax, cy_t - 22, CYAN, width=2, head=7)

    # --- BOTTOM LANE: 2.4 GHz RF WAVE CHOKED EXPONENTIALLY INSIDE 1.5 mm DEEP HONEYCOMB! ---
    cy_b = mid_y + 220
    pts_b = []
    for xv in xs:
        if xv < 370:
            amp = 52.0
        elif xv <= 610:
            # Exact waveguide-below-cutoff exponential evanescent decay (+16.0 dB across 1.5 mm tunnel!)
            amp = 52.0 * math.exp(-((xv - 370.0) / 54.0))
        else:
            amp = 1.2
        pts_b.append((float(xv), float(cy_b + amp * math.sin(xv * 0.055 - t * 12.0))))
    for i in range(len(pts_b) - 1):
        xv = pts_b[i][0]
        col = RED if xv < 370 else (AMBER if xv < 475 else GREEN)
        dg.line((pts_b[i], pts_b[i + 1]), fill=col, width=5 if xv < 460 else 3)

    # Cool blue airflow glides cleanly through the 1.5 mm deep honeycomb tunnel at 100% flow!
    for k in range(4):
        ax = lerp(240, 820, (t * 0.48 + k * 0.25) % 1.0)
        draw_arrow(dg, ax - 42, cy_b - 24, ax, cy_b - 24, CYAN, width=3, head=8)
        draw_arrow(dg, ax - 42, cy_b + 24, ax, cy_b + 24, CYAN, width=3, head=8)

    out = add_glow_layer(panel, glow, blur_r=9.0, gain=1.3)
    d = ImageDraw.Draw(out)

    draw_pill_vfx(d, 24, 16, "THIN 0.25 mm WALL · 3.0 mm HOLE (SE = 19.0 dB)", bg=AMBER, fg=(8, 12, 18), font=F(MONO_B, 18), px=12, py=5)
    draw_pill_vfx(d, 24, 344, "2.4 GHz RF WAVE (RED)", bg=(42, 14, 18), fg=RED, font=F(MONO_B, 16), px=10, py=5)
    draw_pill_vfx(d, pw - 306, 344, "RESIDUAL RF LEAKS OUT!", bg=(42, 16, 18), fg=AMBER, font=F(MONO_B, 17), px=11, py=5)

    draw_pill_vfx(d, 24, mid_y + 16, "DEEP 1.5 mm HONEYCOMB WAVEGUIDE (+16 dB -> 32.3 dB SE!)", bg=GREEN, fg=(8, 12, 18), font=F(MONO_B, 18), px=12, py=5)
    draw_arrow(d, 370, mid_y + 106, 610, mid_y + 106, GOLD, width=3, head=10, both=True)
    draw_pill_vfx(d, 396, mid_y + 66, "t = 1.5 mm (t/d = 0.5)", bg=(14, 24, 38), fg=GOLD, font=F(MONO_B, 16), px=10, py=4)
    draw_pill_vfx(d, 24, ph - 58, "COOLING AIRFLOW (CYAN) = 100%", bg=(10, 28, 40), fg=CYAN, font=F(MONO_B, 16), px=10, py=5)
    draw_pill_vfx(d, pw - 446, ph - 58, "RF CHOKED (-32.3 dB) · 100% AIRFLOW!", bg=(10, 38, 28), fg=GREEN, font=F(MONO_B, 17), px=11, py=5)
    return out


# ==============================================================================
# 7. ACT 4 STEP 3: LIVE TOP-DOWN 2D ELECTROMAGNETIC CAVITY & VIA-FENCE SIMULATOR!
# ==============================================================================
def render_cavity_via_fence_sim(mode_idx: int, t: float, box=(40, 470, W - 40, 1268)) -> Image.Image:
    """
    Top-down 2D RF Electromagnetic Cavity Simulator on a midnight-blue RF PCB:
      mode 0 (15.0 mm SPARSE VIAS — FAIL!): Red 5.0 GHz RF waves POUR OUT through wide gaps around perimeter!
      mode 1 (5.0 mm MEDIUM VIAS — WARN):   Partial containment, residual amber waves still escape!
      mode 2 (1.5 mm <= lam/20 STAGGERED VIAS + 360 deg FRAME — PASS!): 100% waves trapped inside (-32 dB)!
    """
    x0, y0, x1, y1 = box
    pw, ph = x1 - x0, y1 - y0
    xx, yy, _ = _get_metal_textures(pw, ph)
    cx, cy = pw * 0.5, ph * 0.52

    # Deep midnight-blue PCB backdrop
    canvas = np.zeros((ph, pw, 3), dtype=np.float32)
    canvas[:, :, 0], canvas[:, :, 1], canvas[:, :, 2] = 9.0, 24.0, 46.0

    # Shield cavity rectangle: half-width=240, half-height=175
    cw_h, ch_h = 240.0, 175.0
    in_can = (np.abs(xx - cx) <= cw_h) & (np.abs(yy - cy) <= ch_h)
    r = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)

    # Traveling 5.0 GHz concentric wave field inside cavity + leakage outside depending on via-fence pitch!
    wave = np.maximum(0.0, np.sin(r * 0.14 - t * 13.0)) ** 2
    in_atten = np.exp(-r / 290.0)

    # Leakage factor outside the shield frame: mode 0=0.88 (pouring out!), mode 1=0.34 (amber), mode 2=0.015 (sealed!)
    leak_f = [0.88, 0.34, 0.015][mode_idx]
    out_dist = np.maximum(0.0, np.maximum(np.abs(xx - cx) - cw_h, np.abs(yy - cy) - ch_h))
    # Angular leakage lobes align with sparse gaps between vias in modes 0 & 1!
    ang = np.arctan2(yy - cy, xx - cx)
    lobe = (0.55 + 0.45 * np.cos(ang * (6 if mode_idx == 0 else 16)) ** 2) if mode_idx < 2 else 0.1
    out_wave = wave * np.exp(-out_dist / 170.0) * leak_f * lobe

    # Colorize interior trapped RF field (cyan/gold) & exterior leaked EMI field (blazing crimson/amber!)
    in_m = in_can.astype(np.float32)
    out_m = (1.0 - in_m)

    # Interior cavity waves
    canvas[:, :, 0] += in_m * wave * in_atten * (220.0 if mode_idx == 0 else 48.0)
    canvas[:, :, 1] += in_m * wave * in_atten * (110.0 if mode_idx == 0 else 225.0)
    canvas[:, :, 2] += in_m * wave * in_atten * (80.0 if mode_idx == 0 else 210.0)

    # Exterior escaped EMI waves!
    canvas[:, :, 0] += out_m * out_wave * 255.0
    canvas[:, :, 1] += out_m * out_wave * (65.0 if mode_idx == 0 else 165.0)
    canvas[:, :, 2] += out_m * out_wave * 75.0

    panel = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))
    glow = Image.new("RGB", (pw, ph), (0, 0, 0))
    dp = ImageDraw.Draw(panel)
    dg = ImageDraw.Draw(glow)

    # Central noisy 5.0 GHz RF SoC package inside cavity
    dp.rounded_rectangle((cx - 48, cy - 48, cx + 48, cy + 48), radius=10, fill=(22, 26, 34), outline=GOLD, width=2)
    draw_center(dp, int(cx), int(cy - 18), "RF SoC", F(MONO_B, 17), GOLD)
    draw_center(dp, int(cx), int(cy + 4), "5.0 GHz", F(MONO_M, 14), CYAN)

    # Metallic Shield Frame perimeter (gapped tabs in mode 0 -> continuous 360 deg emerald-soldered frame in mode 2!)
    fx0, fy0, fx1, fy1 = int(cx - cw_h), int(cy - ch_h), int(cx + cw_h), int(cy + ch_h)
    frame_col = RED if mode_idx == 0 else (AMBER if mode_idx == 1 else GREEN)
    if mode_idx == 0:
        # Sparse gapped tabs!
        for x_t in range(fx0, fx1, 140):
            dp.line((x_t, fy0, min(fx1, x_t + 36), fy0), fill=SLATE, width=8)
            dp.line((x_t, fy1, min(fx1, x_t + 36), fy1), fill=SLATE, width=8)
        for y_t in range(fy0, fy1, 140):
            dp.line((fx0, y_t, fx0, min(fy1, y_t + 36)), fill=SLATE, width=8)
            dp.line((fx1, y_t, fx1, min(fy1, y_t + 36)), fill=SLATE, width=8)
    else:
        dp.rectangle((fx0, fy0, fx1, fy1), outline=(185, 195, 208), width=8)
        dg.rectangle((fx0, fy0, fx1, fy1), outline=frame_col, width=4)

    # Golden ENIG Ground-Stitching Via Fence ringing the shield perimeter!
    step_px = [148, 56, 22][mode_idx]
    rings = [16] if mode_idx < 2 else [16, 36]
    for r_idx, off in enumerate(rings):
        stagger = (step_px // 2) if r_idx == 1 else 0
        for vx in range(fx0 - off + stagger, fx1 + off + 1, step_px):
            for vy in (fy0 - off, fy1 + off):
                dp.ellipse((vx - 6, vy - 6, vx + 6, vy + 6), fill=GOLD, outline=(95, 68, 22), width=2)
                dp.ellipse((vx - 2, vy - 2, vx + 2, vy + 2), fill=(10, 16, 26))
        for vy in range(fy0 - off + stagger, fy1 + off + 1, step_px):
            for vx in (fx0 - off, fx1 + off):
                dp.ellipse((vx - 6, vy - 6, vx + 6, vy + 6), fill=GOLD, outline=(95, 68, 22), width=2)
                dp.ellipse((vx - 2, vy - 2, vx + 2, vy + 2), fill=(10, 16, 26))

    # Leakage arrows blasting out in Mode 0 vs Green Containment Lock in Mode 2!
    if mode_idx == 0:
        for (ax0, ay0, ax1, ay1) in [(cx, fy0 - 10, cx, fy0 - 115), (cx, fy1 + 10, cx, fy1 + 115),
                                     (fx0 - 10, cy, fx0 - 125, cy), (fx1 + 10, cy, fx1 + 125, cy)]:
            draw_arrow(dg, ax0, ay0, ax1, ay1, RED, width=5, head=13)

    out = add_glow_layer(panel, glow, blur_r=9.0, gain=1.25)
    d = ImageDraw.Draw(out)

    titles = [
        ("VIA PITCH = 15.0 mm (FAIL: 5 GHz WAVES POUR OUT!)", RED, WHITE),
        ("VIA PITCH = 5.0 mm (WARN: RESIDUAL LEAKAGE)", AMBER, (8, 12, 18)),
        ("VIA PITCH = 1.5 mm (<= lam/20) + 360 deg FRAME -> SEALED!", GREEN, (8, 12, 18)),
    ][mode_idx]
    draw_pill_vfx(d, 24, 18, titles[0], bg=titles[1], fg=titles[2], font=F(MONO_B, 18), px=12, py=5)
    foot = [
        "RADIATED EMI: +18 dB OVER CISPR 32 CLASS B!",
        "RADIATED EMI: +4 dB OVER LIMIT (NEEDS <= 1.5 mm)",
        "RADIATED EMI: -14 dB BELOW LIMIT · CISPR 32 PASS!",
    ][mode_idx]
    draw_pill_vfx(d, 24, ph - 56, foot, bg=(42, 12, 18) if mode_idx == 0 else ((36, 26, 10) if mode_idx == 1 else (10, 38, 28)),
                  fg=frame_col, font=F(MONO_B, 18), px=12, py=5)
    return out


# ==============================================================================
# 8. ACT 5 VFX: GLOWING 360 deg SHIELD CONTAINMENT + SMA RF PULSES ON HERO PCB
# ==============================================================================
def apply_act5_hero_shield_vfx(im: Image.Image, t: float) -> Image.Image:
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    dg = ImageDraw.Draw(glow)
    # Clean glowing emerald/gold RF signal pulses gliding along the shielded SMA microstrips on emi_s5_hero_rf_module.png!
    tracks = [
        ((310, 1020), (200, 560)),
        ((460, 1010), (390, 490)),
        ((615, 1030), (630, 520)),
        ((730, 1080), (960, 810)),
    ]
    for i, ((x0, y0), (x1, y1)) in enumerate(tracks):
        u = (t * 0.48 + i * 0.22) % 1.0
        px, py = lerp(x0, x1, u), lerp(y0, y1, u)
        tx, ty = lerp(x0, x1, max(0.0, u - 0.16)), lerp(y0, y1, max(0.0, u - 0.16))
        col = GREEN if i % 2 == 0 else GOLD
        dg.line((tx, ty, px, py), fill=col, width=5)
        dg.ellipse((px - 6, py - 6, px + 6, py + 6), fill=WHITE)
    return add_glow_layer(im, glow, blur_r=9.0, gain=1.15)
