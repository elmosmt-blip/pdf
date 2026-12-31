#!/usr/bin/env python3
"""
dfm_vfx_sim.py — Real-Time Interactive DFM, CNC Drill Wander, UV Photolithography & Reflow VFX Engine
=====================================================================================================
Verified directly against src/engine/calculators/ext_dfm_mask_ring.js
(IPC-6012F Class 2/3 · IPC-2222 Levels A/B/C · IPC-7351B · LDI vs Film · LPI Color UV Physics):
  1. Act 1: Ideal CAD Gerber (0 DRC) vs Real Fab + Reflow FAIL toggle on pixel-locked QFN macro plates
            + glowing short-circuit arcs over all 4 solder bridges + 2.2x optical magnifying loupe!
  2. Act 2A: Live PBR CNC Drill-Wander & IPC-6012F Annular Ring Breakout Simulator driven by 2 sliders
             (Drill Wander 0->4.5 mil, Pad Dia 16->22 mil + Teardrops) with exact breakout angle math!
  3. Act 2B: Live 365 nm UV Photolithography & LPI Mask Color Scattering Simulator
             (Green 4.0 vs Blue 5.0 vs Black Carbon 5.5 vs White TiO2 UV-scatter 7.0 mil!).
  4. Act 3: Dedicated live physics VFX over all 3 real failure-analysis micrographs/macros:
            - Trap #1: 500x breakout via with current crowding + micro-crack arc & >100 deg angle arc!
            - Trap #2: 300x peeling blue mask sliver with chemical developer undercut jets & peel vectors!
            - Trap #3: 200x gang-opened QFN solder bridge with molten surface-tension capillary pull + loupe!
  5. Act 4: Dedicated interactive live simulator for EACH of the 3 DFM engineering fixes:
            - Fix #1: Live 10/16 mil -> 10/22 mil Pad Growth + Golden Teardrop Reinforcement under 4.5 mil wander!
            - Fix #2: Live Film (+/-2.5) vs LDI Laser (+/-1.0) + 1.5 mil Expansion -> 5.0 mil Dam & Bridge Collapse!
            - Fix #3: Live IPC-6012F DFM Compliance Matrix (Mask Colors, Cu Weight Trace/Space, Drill Clearances)!
  6. Act 5: Golden signal pulses gliding cleanly through teardrop-reinforced Class 3 traces on Hero PCB!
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


def add_glow_layer(base_im: Image.Image, glow_rgb: Image.Image, blur_r: float = 9.0, gain: float = 1.25) -> Image.Image:
    gw, gh = glow_rgb.size
    small = glow_rgb.resize((gw // 2, gh // 2), Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(radius=blur_r * 0.5))
    halo = small.resize((gw, gh), Image.Resampling.BILINEAR)
    arr = np.asarray(base_im, dtype=np.float32)
    core = np.asarray(glow_rgb, dtype=np.float32)
    h_arr = np.asarray(halo, dtype=np.float32)
    return Image.fromarray(np.clip(arr + core * 0.92 + h_arr * gain, 0, 255).astype(np.uint8))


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
        draw_pill_vfx(d, dst_cx - (bb[2] - bb[0]) // 2 - 10, dst_cy + radius - 16, label, bg=ring_col, fg=(8, 12, 18) if ring_col != RED else WHITE, font=F(MONO_B, 16), px=10, py=3)
    return out


# ==============================================================================
# CACHED PBR TEXTURES (FR-4 WOVEN FIBERGLASS, BRUSHED ENIG GOLD, MIDNIGHT BLUE LPI)
# ==============================================================================
_TEX = {}


def _get_pcb_textures(pw: int, ph: int):
    k = (pw, ph)
    if k in _TEX:
        return _TEX[k]
    rng = np.random.default_rng(2301)
    yy, xx = np.mgrid[0:ph, 0:pw].astype(np.float32)

    # 1. Glossy midnight-blue solder mask substrate with subtle buried weave sheen
    weave = 0.5 + 0.5 * np.sin(xx * 0.22) * np.sin(yy * 0.22)
    blue_mask = np.stack([
        np.clip(11.0 + 7.0 * weave, 0, 255),
        np.clip(36.0 + 14.0 * weave, 0, 255),
        np.clip(68.0 + 20.0 * weave, 0, 255),
    ], axis=-1).astype(np.float32)

    # 2. Raw yellowish-green woven FR-4 fiberglass (visible inside broken drill holes / stripped mask!)
    fr4_w = 0.5 + 0.25 * np.sin(xx * 0.38) ** 2 + 0.25 * np.sin(yy * 0.38) ** 2
    fr4 = np.stack([
        np.clip(126.0 + 52.0 * fr4_w, 0, 255),
        np.clip(120.0 + 44.0 * fr4_w, 0, 255),
        np.clip(64.0 + 26.0 * fr4_w, 0, 255),
    ], axis=-1).astype(np.float32)

    # 3. Brushed golden ENIG copper finish
    grain = rng.normal(0.0, 0.04, (ph, pw)).astype(np.float32)
    sheen = 0.88 + 0.16 * np.cos((xx / pw - 0.38) * math.pi)
    val = np.clip(sheen + grain, 0.55, 1.15)
    gold = np.stack([
        np.clip(226.0 * val, 0, 255),
        np.clip(182.0 * val, 0, 255),
        np.clip(84.0 * val, 0, 255),
    ], axis=-1).astype(np.float32)

    _TEX[k] = (xx, yy, blue_mask, fr4, gold)
    return _TEX[k]


def eval_breakout_deg(pad_mil: float, drill_mil: float, wander_mil: float) -> float:
    """Exact geometric angular breakout (degrees of drill hole arc outside copper pad circle)."""
    r_p = pad_mil * 0.5
    r_d = drill_mil * 0.5
    d = abs(wander_mil)
    if d + r_d <= r_p:
        return 0.0
    if d >= r_p + r_d or r_d <= 0.01:
        return 180.0
    # Law of Cosines at drill center: r_p^2 = r_d^2 + d^2 + 2*r_d*d*cos(half_breakout_arc)
    cos_a = clamp((r_p * r_p - r_d * r_d - d * d) / (2.0 * r_d * d), -1.0, 1.0)
    return math.degrees(2.0 * math.acos(cos_a))


# ==============================================================================
# 1. ACT 1 VFX: CAD DRC (0 ERRORS) vs REAL FAB + REFLOW (BRIDGES + BREAKOUT!)
# ==============================================================================
def apply_act1_cad_vs_fab_vfx(im_clean: Image.Image, im_fail: Image.Image, t: float, fab_mode: bool) -> Image.Image:
    if not fab_mode:
        # Clean pixel-locked board with crisp cyan CAD coordinate grid & green DRC-clean overlays!
        out = im_clean.copy()
        glow = Image.new("RGB", (W, H), (0, 0, 0))
        dg = ImageDraw.Draw(glow)
        # Subtle CAD crosshairs & QFN DRC bounding frame
        for gx in range(90, W, 120):
            dg.line((gx, 340, gx, 1380), fill=(10, 46, 62), width=1)
        for gy in range(380, 1380, 120):
            dg.line((40, gy, W - 40, gy), fill=(10, 46, 62), width=1)
        dg.rounded_rectangle((176, 646, 804, 1272), radius=16, outline=GREEN, width=3)
        # Animated calm green DRC scan line sweeping smoothly top-to-bottom across the QFN!
        sy = int(lerp(560, 1370, (t * 0.28) % 1.0))
        dg.line((120, sy, 920, sy), fill=CYAN, width=3)
        out = add_glow_layer(out, glow, blur_r=7.0, gain=0.95)
        d = ImageDraw.Draw(out)
        draw_pill_vfx(d, 250, 560, "CAD GERBER VIEW · 0 DRC ERRORS · IDEAL 0.0 mil WANDER", bg=GREEN, fg=(8, 12, 18), font=F(MONO_B, 17), px=13, py=5)
        return out

    # REAL FAB + REFLOW FAIL MODE: Exact pixel-locked bridged board + glowing red short arcs + breakout callouts + 2.2x loupe!
    out = im_fail.copy()
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    dg = ImageDraw.Draw(glow)
    pulse = 0.72 + 0.28 * math.sin(t * 14.0)

    # Exact locations of the 4 shiny silver solder bridges on dfm_s1_qfn_bridge_macro.png!
    bridges = [
        (318, 1330, 86, 42),   # bottom-left bridge
        (596, 1330, 92, 42),   # bottom-right bridge
        (824,  846, 44, 78),   # mid-right bridge
        (826, 1188, 44, 66),   # lower-right bridge
    ]
    for bx, by, rx, ry in bridges:
        dg.rounded_rectangle((bx - rx, by - ry, bx + rx, by + ry), radius=14, outline=RED, width=int(5 * pulse))
        # Short-circuit lightning spark flashing across the bridged pins!
        dg.line((bx - rx // 2, by, bx - 8, by - 12, bx + 8, by + 12, bx + rx // 2, by), fill=AMBER, width=4)

    # Exact locations of broken-out off-center vias!
    for vx, vy in [(578, 1546), (1026, 745), (1032, 1138)]:
        r_v = int(30 + 10 * math.sin(t * 11.0))
        dg.ellipse((vx - r_v, vy - r_v, vx + r_v, vy + r_v), outline=AMBER, width=4)

    out = add_glow_layer(out, glow, blur_r=9.0, gain=1.35)
    # 2.2x circular optical magnifying loupe zoomed squarely onto the huge bottom-right SAC305 QFN solder bridge!
    out = draw_optical_loupe(out, 596, 1330, dst_cx=238, dst_cy=565, radius=144, mag=2.2, ring_col=RED, label="2.2x SOLDER BRIDGE!")
    d = ImageDraw.Draw(out)
    draw_pill_vfx(d, 430, 1232, "4x QFN SOLDER BRIDGES (0.0 mil DAM!)", bg=RED, fg=WHITE, font=F(MONO_B, 17), px=12, py=5)
    draw_pill_vfx(d, 56, 1312, "OFF-CENTER VIA BREAKOUT!", bg=AMBER, fg=(8, 12, 18), font=F(MONO_B, 16), px=10, py=4)
    return out


# ==============================================================================
# 2. ACT 2A VFX: LIVE CNC DRILL-WANDER & IPC-6012F ANNULAR RING SIMULATOR!!
# ==============================================================================
def render_cnc_drill_wander_sim(wander_mil: float, pad_mil: float, add_teardrop: bool, t: float,
                                box=(40, 456, W - 40, 1268)) -> Image.Image:
    """
    REAL-TIME CNC DRILLING & IPC-6012F ANNULAR RING BREAKOUT PHYSICS:
      - Drill diameter fixed at 10.0 mil (254 um).
      - Nominal AR = (Pad - 10.0) / 2.
      - Finished AR = AR - wander_mil.
      - Watch the real spinning tungsten-carbide drill drift LEFT toward the copper trace junction!
      - Watch breakout tear open into woven FR-4 fibers (>90 deg FAIL!), then watch growing Pad 16->22 mil
        + adding a curved golden teardrop seal the neck cleanly back to 0 deg breakout (CLASS 3 PASS)!
    """
    x0, y0, x1, y1 = box
    pw, ph = x1 - x0, y1 - y0
    xx, yy, blue_mask, fr4, gold = _get_pcb_textures(pw, ph)

    cx, cy = pw * 0.56, ph * 0.54
    px_per_mil = 17.5  # crisp high-mag 10 mil drill = 175 px diameter!
    r_pad = (pad_mil * 0.5) * px_per_mil
    r_drill = 5.0 * px_per_mil  # 10 mil drill -> 5 mil radius
    w_ang = math.radians(28.0)  # realistic 28 deg up-left CNC wander -> visibly tears pad rim + trace shoulder!
    dcx = cx - wander_mil * px_per_mil * math.cos(w_ang)
    dcy = cy - wander_mil * px_per_mil * math.sin(w_ang)

    nom_ar = (pad_mil - 10.0) * 0.5
    fin_ar = nom_ar - wander_mil
    brk_deg = eval_breakout_deg(pad_mil, 10.0, wander_mil)

    # Layer composition: glossy midnight-blue mask -> solder mask opening (1.5 mil) -> ENIG copper pad + trace + teardrop -> FR-4 hole!
    canvas = blue_mask.copy()
    r_from_pad = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    r_from_drill = np.sqrt((xx - dcx) ** 2 + (yy - dcy) ** 2)

    # Dark mask clearance trench around pad
    m_open = r_from_pad <= (r_pad + 26.0)
    canvas[m_open] = blue_mask[m_open] * 0.45

    # Copper geometry: realistic 4 mil horizontal trace from left (half = 35 px) + circular pad + optional teardrop!
    trace_half = 35.0
    m_trace = (xx <= cx) & (np.abs(yy - cy) <= trace_half)
    m_pad = (r_from_pad <= r_pad)
    if add_teardrop:
        # Smooth hyperbolic teardrop fillet flaring gracefully from trace into circular pad!
        td_dist = np.clip((cx - xx) / (r_pad * 1.50), 0.0, 1.0)
        td_half = trace_half + (r_pad * 0.96 - trace_half) * ((1.0 - td_dist) ** 1.60)
        m_td = (xx <= cx) & (xx >= cx - r_pad * 1.50) & (np.abs(yy - cy) <= td_half)
        m_cu = m_trace | m_pad | m_td
    else:
        m_cu = m_trace | m_pad

    canvas[m_cu] = gold[m_cu]

    # Plated copper barrel wall + dark hollow interior (and exposed rough FR-4 fibers wherever drill breaks out of copper!)
    m_hole_outer = r_from_drill <= r_drill
    m_hole_inner = r_from_drill <= (r_drill - 17.0)
    # Breakout zone: inside drill circle (and thin rim) but OUTSIDE the copper pad!
    m_breakout = (r_from_drill <= (r_drill + 6.0)) & (~m_cu)
    canvas[m_hole_outer] = np.array([196.0, 118.0, 74.0], dtype=np.float32)  # copper barrel cross-edge
    canvas[m_breakout] = fr4[m_breakout]  # RAW EXPOSED WOVEN FR-4 FIBERGLASS AT BREAKOUT!!
    canvas[m_hole_inner] = np.array([11.0, 14.0, 19.0], dtype=np.float32)

    # Spinning tungsten-carbide CNC drill flutes rendered right inside the hole!
    ang = np.arctan2(yy - dcy, xx - dcx) + t * 9.5
    flute = 0.55 + 0.45 * np.cos(2.0 * ang + r_from_drill * 0.07)
    m_bit = r_from_drill <= (r_drill - 22.0)
    bit_rgb = np.stack([135.0 * flute, 142.0 * flute, 152.0 * flute], axis=-1)
    canvas[m_bit] = bit_rgb[m_bit] * 0.55 + canvas[m_bit] * 0.45

    panel = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))
    glow = Image.new("RGB", (pw, ph), (0, 0, 0))
    dp = ImageDraw.Draw(panel)
    dg = ImageDraw.Draw(glow)

    # Crisp gold rim on pad & dashed CAD ideal center crosshair
    dp.ellipse((cx - r_pad, cy - r_pad, cx + r_pad, cy + r_pad), outline=(255, 224, 130), width=3)
    dp.line((cx - 22, cy, cx + 22, cy), fill=CYAN, width=2)
    dp.line((cx, cy - 22, cx, cy + 22), fill=CYAN, width=2)

    # Actual drill center crosshair + wander vector arrow!
    bad = (fin_ar < 0.0) or (brk_deg > 0.0)
    col_st = RED if brk_deg > 90.0 else (AMBER if brk_deg > 0.0 else GREEN)
    dp.ellipse((dcx - r_drill, dcy - r_drill, dcx + r_drill, dcy + r_drill), outline=col_st, width=4)
    if wander_mil > 0.2:
        draw_arrow(dg, cx, cy + 72, dcx, cy + 72, AMBER if not bad else RED, width=4, head=10)
        dp.line((cx, cy, cx, cy + 78), fill=CYAN, width=1)
        dp.line((dcx, dcy, dcx, cy + 78), fill=col_st, width=1)

    # If breakout occurred -> blazing red stress arc & fracture lightning right at the torn pad/trace junction!
    if brk_deg > 1.0:
        ha = brk_deg * 0.5
        a_mid = 180.0 + 28.0  # matches 28 deg up-left wander direction in PIL clockwise angles!
        dg.arc((dcx - r_drill - 10, dcy - r_drill - 10, dcx + r_drill + 10, dcy + r_drill + 10),
               start=a_mid - ha, end=a_mid + ha, fill=RED, width=8)
        jx = dcx - r_drill * math.cos(w_ang)
        jy = dcy - r_drill * math.sin(w_ang)
        if math.sin(t * 18.0) > -0.2:
            dg.line((jx - 26, jy - 18, jx - 6, jy, jx - 22, jy + 22), fill=AMBER, width=4)
    elif add_teardrop:
        # Glowing emerald reinforcement highlight along the smooth teardrop shoulders!
        dg.line((cx - r_pad * 1.4, cy - trace_half, cx - r_pad * 0.35, cy - r_pad * 0.92), fill=GREEN, width=5)
        dg.line((cx - r_pad * 1.4, cy + trace_half, cx - r_pad * 0.35, cy + r_pad * 0.92), fill=GREEN, width=5)

    out = add_glow_layer(panel, glow, blur_r=9.0, gain=1.25)
    d = ImageDraw.Draw(out)

    # Top & Bottom Live Engineering Callout Pills
    top_msg = f"10 mil CNC DRILL · WANDER = {wander_mil:.1f} mil ({wander_mil*25.4:.0f} um)"
    draw_pill_vfx(d, 22, 18, top_msg, bg=(12, 22, 36), fg=CYAN, font=F(MONO_B, 17), px=12, py=5)

    if add_teardrop:
        draw_pill_vfx(d, pw - 332, 18, "TEARDROP FILLET: ACTIVE!", bg=GREEN, fg=(8, 12, 18), font=F(MONO_B, 17), px=12, py=5)

    if brk_deg > 90.0:
        b_txt = f"CATASTROPHIC BREAKOUT: {brk_deg:.0f} deg (>90 deg CLASS 2 & 3 FAIL!)"
        b_bg, b_fg = RED, WHITE
    elif brk_deg > 0.5:
        b_txt = f"TANGENTIAL BREAKOUT: {brk_deg:.0f} deg (IPC CLASS 3 FAIL!)"
        b_bg, b_fg = AMBER, (8, 12, 18)
    else:
        b_txt = f"0 deg BREAKOUT · FINISHED AR = +{fin_ar:.1f} mil (IPC CLASS 3 PASS!)"
        b_bg, b_fg = GREEN, (8, 12, 18)
    draw_pill_vfx(d, 22, ph - 58, b_txt, bg=b_bg, fg=b_fg, font=F(MONO_B, 18), px=13, py=5)

    # Annotate trace neck & copper pad diameter caliper
    draw_arrow(d, cx + r_pad + 34, cy - r_pad, cx + r_pad + 34, cy + r_pad, GOLD, width=3, head=10, both=True)
    draw_pill_vfx(d, int(cx + r_pad + 46), int(cy - 18), f"PAD {pad_mil:.0f} mil", bg=(14, 22, 34), fg=GOLD, font=F(MONO_B, 16), px=9, py=4)
    return out


# ==============================================================================
# 3. ACT 2B VFX: LIVE 365 nm UV PHOTOLITHOGRAPHY & SOLDER MASK COLOR SIMULATOR!!
# ==============================================================================
def render_uv_mask_color_sim(color_idx: int, t: float, box=(40, 456, W - 40, 1268)) -> Image.Image:
    """
    CRYSTAL-CLEAR CROSS-SECTION OF WHY SOLDER MASK COLOR CHANGES MIN DAM WIDTH:
      - 0: GREEN LPI  (min 4.0 mil LDI): 365 nm UV passes straight down -> clean vertical cured wall!
      - 1: BLUE LPI   (min 5.0 mil LDI): Mild bottom attenuation -> tight 4.0 mil wall starts undercutting!
      - 2: BLACK LPI  (min 5.5 mil LDI): Carbon pigment blocks UV halfway -> hollow undercut base -> FLAKES!
      - 3: WHITE TiO2 (min 7.0 mil LDI): White TiO2 scatters UV sideways like fog -> 4.0 mil dam WASHED OUT!
    """
    x0, y0, x1, y1 = box
    pw, ph = x1 - x0, y1 - y0
    xx, yy, _, fr4, gold = _get_pcb_textures(pw, ph)

    # Specs matching SOLDER_MASK_COLORS in ext_dfm_mask_ring.js!
    specs = [
        ("GREEN LPI (STANDARD)", (22, 138, 72),  4.0, 1.00, 0.04, GREEN, "CLEAN VERTICAL UV CURE -> 4.0 mil DAM HOLDS!"),
        ("BLUE LPI",             (34, 88, 198),  5.0, 0.72, 0.14, AMBER, "PARTIAL UV ABSORPTION -> NEEDS >= 5.0 mil DAM!"),
        ("BLACK CARBON LPI",     (42, 48, 58),   5.5, 0.44, 0.20, RED,   "CARBON BLOCKS BOTTOM UV -> BASE UNDERCUTS & FLAKES!"),
        ("WHITE TiO2 LPI",       (228, 232, 238),7.0, 0.58, 0.88, RED,   "TiO2 SCATTERS UV SIDEWAYS -> 4.0 mil DAM WASHED OUT!"),
    ]
    name, rgb, min_dam, pen_depth, scatter, st_col, msg = specs[color_idx]

    canvas = np.zeros((ph, pw, 3), dtype=np.float32)
    canvas[:, :, 0], canvas[:, :, 1], canvas[:, :, 2] = 9.0, 14.0, 23.0

    # FR-4 woven fiberglass substrate at bottom (y = 560..ph)
    y_sub = 565
    canvas[y_sub:, :] = fr4[y_sub:, :] * 0.82

    # Two adjacent 0.5 mm QFN golden ENIG copper pads (x=80..370 and x=630..920, y=505..565) -> 4.0 mil gap between x=370..630!
    y_pad_top = 505
    m_p1 = (xx >= 70) & (xx <= 375) & (yy >= y_pad_top) & (yy <= y_sub)
    m_p2 = (xx >= 625) & (xx <= 930) & (yy >= y_pad_top) & (yy <= y_sub)
    canvas[m_p1 | m_p2] = gold[m_p1 | m_p2]

    # Photomask / LDI exposure aperture shutter at top (y=115..148): lets UV cure ONLY the center dam (x=395..605)!
    y_mask0, y_mask1 = 116, 146
    m_shutter = ((xx < 405) | (xx > 595)) & (yy >= y_mask0) & (yy <= y_mask1)
    canvas[m_shutter] = np.array([36.0, 44.0, 58.0], dtype=np.float32)

    # Cured LPI Solder Mask Dam geometry inside gap (x=405..595, y=455..565) — physically shaped by UV penetration & scatter!
    y_dam_top = 452
    h_u = np.clip((yy - y_dam_top) / float(y_sub - y_dam_top), 0.0, 1.0)
    if color_idx == 0:
        # Green LPI: clean straight vertical trapezoid dam anchored solidly to FR-4!
        half_w = 96.0 + 4.0 * h_u
    elif color_idx == 1:
        # Blue LPI: mild bottom undercut (pinched foot!)
        half_w = 95.0 - 28.0 * (h_u ** 2.2)
    elif color_idx == 2:
        # Black Carbon LPI: severe bottom undercut! Bottom half uncured -> washed out mushroom sliver!
        half_w = np.where(h_u < 0.56, 94.0 - 18.0 * h_u, np.maximum(14.0, 84.0 - 125.0 * (h_u - 0.56)))
    else:
        # White TiO2 LPI: scattered lateral UV fog ruins dam -> jagged collapsing washed-out stub!
        half_w = np.maximum(0.0, 74.0 * (1.0 - 0.85 * h_u) - 18.0 * np.sin(yy * 0.14))

    m_dam = (yy >= y_dam_top) & (yy <= y_sub) & (np.abs(xx - pw * 0.5) <= half_w)
    canvas[m_dam] = np.array(rgb, dtype=np.float32)

    # Subtle 365 nm UV volumetric exposure cone from top aperture down into the LPI dam!
    in_uv_y = (yy >= y_mask1) & (yy <= y_sub)
    uv_spread = 95.0 + scatter * 190.0 * np.clip((yy - y_dam_top) / 140.0, 0.0, 1.0)
    uv_x = np.exp(-((np.abs(xx - pw * 0.5) / np.maximum(1.0, uv_spread)) ** 3.5))
    uv_z = np.where(yy < y_dam_top, 0.65, np.exp(-np.clip((yy - y_dam_top) / (135.0 * pen_depth), 0.0, 6.0)))
    uv_beam = in_uv_y.astype(np.float32) * uv_x * uv_z * (0.78 + 0.22 * np.sin(yy * 0.08 - t * 14.0))
    canvas[:, :, 0] += 155.0 * uv_beam
    canvas[:, :, 1] +=  68.0 * uv_beam
    canvas[:, :, 2] += 255.0 * uv_beam

    panel = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))
    glow = Image.new("RGB", (pw, ph), (0, 0, 0))
    dp = ImageDraw.Draw(panel)
    dg = ImageDraw.Draw(glow)

    # Animated 365 nm violet UV photon rays raining straight down (and scattering sideways wildly on White TiO2!)
    for i in range(7):
        rx = lerp(420.0, 580.0, i / 6.0)
        pu = (t * 0.85 + i * 0.14) % 1.0
        ry = lerp(y_mask1 + 6, y_dam_top + 105 * pen_depth, pu)
        dg.line((rx, max(y_mask1, ry - 48), rx, ry), fill=VIOLET, width=3)
        dg.ellipse((rx - 4, ry - 4, rx + 4, ry + 4), fill=WHITE)
        if color_idx == 3 and ry > y_dam_top:
            # Wild sideways TiO2 photon scattering vectors!
            ang_s = (i - 3) * 0.45 + 0.25 * math.sin(t * 9.0 + i)
            dg.line((rx, ry, rx + 95 * math.sin(ang_s), ry + 55 * math.cos(ang_s)), fill=(220, 175, 255), width=3)

    # On Black Carbon / White TiO2 -> show red developer washout / undercut arrows!
    if color_idx >= 2:
        draw_arrow(dg, 385, 535, 468, 535, RED, width=4, head=10)
        draw_arrow(dg, 615, 535, 532, 535, RED, width=4, head=10)

    out = add_glow_layer(panel, glow, blur_r=9.0, gain=1.25)
    d = ImageDraw.Draw(out)

    # Labels
    draw_pill_vfx(d, 22, 18, f"365 nm UV LDI EXPOSURE · {name}", bg=(18, 16, 38), fg=VIOLET, font=F(MONO_B, 17), px=12, py=5)
    draw_pill_vfx(d, pw - 275, 18, f"MIN DAM: {min_dam:.1f} mil", bg=st_col, fg=(8, 12, 18) if st_col != RED else WHITE, font=F(MONO_B, 18), px=12, py=5)
    draw_center(d, 220, 522, "QFN PAD 1", F(MONO_B, 18), (18, 14, 6))
    draw_center(d, 778, 522, "QFN PAD 2", F(MONO_B, 18), (18, 14, 6))
    draw_center(d, pw // 2, 625, "WOVEN FR-4 LAMINATE", F(MONO_B, 18), (22, 20, 12))
    draw_arrow(d, 405, 412, 595, 412, GOLD, width=3, head=10, both=True)
    draw_pill_vfx(d, 408, 366, "TARGET DAM = 4.0 mil", bg=(14, 22, 34), fg=GOLD, font=F(MONO_B, 16), px=10, py=4)
    draw_pill_vfx(d, 22, ph - 58, msg, bg=st_col if color_idx == 0 else (40, 12, 18), fg=(8, 12, 18) if color_idx == 0 else st_col, font=F(MONO_B, 17), px=12, py=5)
    return out


# ==============================================================================
# 4. ACT 3 LIVE VFX OVER ALL 3 REAL FAILURE-ANALYSIS LAB PLATES!
# ==============================================================================
def apply_act3_trap1_breakout_vfx(im: Image.Image, t: float) -> Image.Image:
    # On dfm_s3_breakout_micro.png: broken-out hole centered around (550, 880), trace entering from bottom-left (100, 1340)->(305, 1140)!
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    dg = ImageDraw.Draw(glow)

    # Animated electrical current pulses flowing up the golden trace and slamming into the torn breakout neck!
    for k in range(3):
        u = (t * 0.65 + k * 0.33) % 1.0
        px = lerp(60, 295, u)
        py = lerp(1365, 1145, u)
        dg.line((px - 36, py + 34, px, py), fill=CYAN, width=6)
        dg.ellipse((px - 7, py - 7, px + 7, py + 7), fill=WHITE)

    # Blazing crimson >100 deg breakout arc + fracture spark right on the exposed FR-4 edge!
    dg.arc((275, 625, 815, 1165), start=125, end=235, fill=RED, width=9)
    if math.sin(t * 16.0) > -0.3:
        dg.line((265, 1105, 295, 1085, 285, 1135, 325, 1118), fill=AMBER, width=5)

    out = add_glow_layer(im, glow, blur_r=10.0, gain=1.35)
    d = ImageDraw.Draw(out)
    draw_pill_vfx(d, 56, 632, "> 110 deg TANGENTIAL BREAKOUT!", bg=RED, fg=WHITE, font=F(MONO_B, 18), px=12, py=5)
    draw_pill_vfx(d, 56, 1210, "TORN TRACE NECK -> THERMAL CRACK OPEN!", bg=(42, 12, 18), fg=AMBER, font=F(MONO_B, 18), px=12, py=5)
    draw_arrow(d, 315, 1206, 295, 1135, AMBER, width=3, head=10)
    return out


def apply_act3_trap2_sliver_vfx(im: Image.Image, t: float) -> Image.Image:
    # On dfm_s3_mask_sliver_macro.png: peeled blue sliver curls right over (540, 860) between pads, exposed FR-4 at (520, 990)!
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    dg = ImageDraw.Draw(glow)

    # Animated cyan chemical developer undercut wash stream spraying straight underneath the detached blue sliver!
    for i in range(4):
        u = (t * 0.72 + i * 0.25) % 1.0
        sx = lerp(310, 740, u)
        sy = lerp(910, 1070, u) + (i - 1.5) * 14
        draw_arrow(dg, sx - 55, sy - 20, sx, sy, CYAN, width=3, head=9)

    # Pulsing red peel-lift arc highlighting the curled sliver contaminating the adjacent golden pad!
    dg.ellipse((460, 700, 710, 945), outline=RED, width=5)
    draw_arrow(dg, 495, 920, 635, 755, AMBER, width=4, head=11)

    out = add_glow_layer(im, glow, blur_r=9.0, gain=1.30)
    d = ImageDraw.Draw(out)
    draw_pill_vfx(d, 58, 632, "SLIVER < 4.0 mil -> DEVELOPER UNDERCUTS BASE!", bg=RED, fg=WHITE, font=F(MONO_B, 18), px=12, py=5)
    draw_pill_vfx(d, 390, 1150, "PEELING MASK CONTAMINATES GOLD PAD!", bg=AMBER, fg=(8, 12, 18), font=F(MONO_B, 17), px=12, py=5)
    draw_arrow(d, 590, 1146, 585, 935, AMBER, width=3, head=10)
    return out


def apply_act3_trap3_bridge_vfx(im: Image.Image, t: float) -> Image.Image:
    # On dfm_s3_qfn_reflow_bridge.png: giant glossy silver solder bridge sits squarely at (475, 1120) across bare FR-4 strip!
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    dg = ImageDraw.Draw(glow)

    # Molten SAC305 capillary surface-tension pull arrows pulling the two pins together across the 0.0 mil mask gap!
    off = int(12 * math.sin(t * 9.0))
    draw_arrow(dg, 310 + off, 1125, 445, 1125, AMBER, width=5, head=12)
    draw_arrow(dg, 650 - off, 1145, 515, 1145, AMBER, width=5, head=12)
    dg.rounded_rectangle((285, 960, 695, 1295), radius=24, outline=RED, width=6)

    out = add_glow_layer(im, glow, blur_r=10.0, gain=1.30)
    out = draw_optical_loupe(out, 480, 1125, dst_cx=245, dst_cy=655, radius=146, mag=2.0, ring_col=RED, label="2.0x SAC305 SHORT!")
    d = ImageDraw.Draw(out)
    draw_pill_vfx(d, 445, 760, "0.0 mil MASK DAM -> 65% BRIDGE!", bg=RED, fg=WHITE, font=F(MONO_B, 18), px=12, py=5)
    draw_arrow(d, 600, 804, 520, 960, RED, width=3, head=10)
    return out


# ==============================================================================
# 5. ACT 4 FIX SIMULATORS (STEP 1 PAD+TEARDROP, STEP 2 LDI DAM, STEP 3 MATRIX)
# ==============================================================================
def render_fix1_teardrop_pad_sim(u_fix: float, t: float, box=(40, 468, W - 40, 1268)) -> Image.Image:
    """Step 1: Live morph upgrading 10/16 mil (FAIL -1.5 mil breakout) -> 10/22 mil + Teardrops (CLASS 3 PASS)!"""
    u = smoothstep(0.0, 1.0, u_fix)
    pad_m = lerp(16.0, 22.0, u)
    # Full worst-case 4.5 mil drill wander held constant while pad expands & teardrops lock in!
    return render_cnc_drill_wander_sim(4.5, pad_m, add_teardrop=(u >= 0.65), t=t, box=box)


def render_fix2_ldi_dam_sim(u_ldi: float, t: float, box=(40, 468, W - 40, 1268)) -> Image.Image:
    """
    Step 2: Live Film (+/-2.5 mil, 3.5 mil exp -> 0.0-1.0 mil dam, BRIDGED!)
         -> Scanning Violet LDI Laser (+/-1.0 mil, 1.5 mil exp -> crisp 5.0 mil GREEN mask dams -> CLEAN FILLETS!)
    """
    x0, y0, x1, y1 = box
    pw, ph = x1 - x0, y1 - y0
    xx, yy, _, fr4, gold = _get_pcb_textures(pw, ph)
    u = smoothstep(0.0, 1.0, u_ldi)

    # Background: green LPI solder mask over QFN row!
    canvas = np.zeros((ph, pw, 3), dtype=np.float32)
    canvas[:, :, 0], canvas[:, :, 1], canvas[:, :, 2] = 16.0, 86.0, 52.0

    # 4 vertical fine-pitch QFN copper pads across center (pad width 120 px, gap 96 px -> 8.0 mil copper gap)
    pad_xs = [190, 406, 622, 838]
    pad_hw = 62
    py0, py1 = 225, 585

    # Mask expansion shrinks smoothly from 3.5 mil (46 px -> gang-opened 0 mil dam!) down to 1.5 mil (18 px -> solid 5.0 mil dam!)
    exp_px = lerp(52.0, 18.0, u)
    for px in pad_xs:
        # Mask opening trench around each pad
        m_tr = (np.abs(xx - px) <= pad_hw + exp_px) & (yy >= py0 - exp_px) & (yy <= py1 + exp_px)
        canvas[m_tr] = fr4[m_tr] * 0.72
        # Golden ENIG pad
        m_p = (np.abs(xx - px) <= pad_hw) & (yy >= py0) & (yy <= py1)
        canvas[m_p] = gold[m_p]

    panel = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))
    glow = Image.new("RGB", (pw, ph), (0, 0, 0))
    dp = ImageDraw.Draw(panel)
    dg = ImageDraw.Draw(glow)

    # Shiny SAC305 solder fillets on every pad — BRIDGED across center gaps when u < 0.55, CLEAN SEPARATED when u >= 0.55!
    for idx, px in enumerate(pad_xs):
        dp.rounded_rectangle((px - 50, py0 + 28, px + 50, py1 - 28), radius=16, fill=(214, 222, 232), outline=(140, 152, 168), width=3)
        dp.rounded_rectangle((px - 28, py0 + 55, px + 10, py1 - 75), radius=10, fill=(246, 250, 255))

    if u < 0.58:
        # Blazing bridged silver solder pools shorting pairs (0-1) & (2-3) across the missing mask dam!
        b_alpha = 1.0 - smoothstep(0.35, 0.58, u)
        bh = int(128 * b_alpha)
        for bx0, bx1 in [(pad_xs[0] + 35, pad_xs[1] - 35), (pad_xs[2] + 35, pad_xs[3] - 35)]:
            dp.rounded_rectangle((bx0, 405 - bh, bx1, 405 + bh), radius=18, fill=(218, 226, 236), outline=RED, width=4)
            dg.line((bx0, 405, bx1, 405), fill=RED, width=6)
    else:
        # Crisp glowing emerald borders around all 3 restored 5.0 mil (127 um) green solder mask dams!
        for mx in [298, 514, 730]:
            dg.rounded_rectangle((mx - 28, py0 - 10, mx + 28, py1 + 10), radius=6, outline=GREEN, width=4)

    # Scanning violet-cyan LDI Direct Imaging Laser beam sweeping across during the upgrade!
    if 0.08 < u < 0.94:
        lx = int(lerp(80, pw - 80, u))
        dg.line((lx, 120, lx, ph - 120), fill=VIOLET, width=7)
        dg.line((lx, 120, lx, ph - 120), fill=CYAN, width=3)

    out = add_glow_layer(panel, glow, blur_r=9.0, gain=1.25)
    d = ImageDraw.Draw(out)

    dam_mil = lerp(0.0, 5.0, u)
    exp_mil = lerp(3.5, 1.5, u)
    risk = int(lerp(65, 10, u))
    top_t = "LDI LASER (+/-1.0 mil) · EXP = 1.5 mil -> 5.0 mil GREEN DAM!" if u > 0.65 else "PHOTO-TOOL FILM (+/-2.5 mil) · EXP = 3.5 mil -> 0.0 mil DAM!"
    draw_pill_vfx(d, 22, 18, top_t, bg=GREEN if u > 0.65 else RED, fg=(8, 12, 18) if u > 0.65 else WHITE, font=F(MONO_B, 17), px=12, py=5)

    # Caliper across center green dam!
    draw_arrow(d, 486, 176, 542, 176, GREEN if u > 0.65 else RED, width=3, head=9, both=True)
    draw_pill_vfx(d, 386, 128, f"DAM = {dam_mil:.1f} mil ({dam_mil*25.4:.0f} um)", bg=(12, 22, 34), fg=GREEN if u > 0.65 else RED, font=F(MONO_B, 17), px=11, py=4)

    bot_t = f"EXPANSION: {exp_mil:.1f} mil  |  SOLDER BRIDGING RISK: {risk}% ({'PASS!' if risk <= 15 else 'FAIL!'})"
    draw_pill_vfx(d, 22, ph - 58, bot_t, bg=(10, 38, 28) if risk <= 15 else (42, 12, 18), fg=GREEN if risk <= 15 else RED, font=F(MONO_B, 18), px=12, py=5)
    return out


def render_fix3_dfm_matrix_sim(step_u: float, t: float, box=(40, 468, W - 40, 1268)) -> Image.Image:
    """Step 3: Live IPC-6012F DFM Compliance Matrix (Mask Colors + Copper Weight Trace/Space + Drill Rules)!"""
    x0, y0, x1, y1 = box
    pw, ph = x1 - x0, y1 - y0
    im = Image.new("RGB", (pw, ph), (9, 15, 25))
    d = ImageDraw.Draw(im)

    u = smoothstep(0.0, 1.0, step_u)
    draw_pill_vfx(d, 24, 18, "1. LPI MASK COLOR MIN DAM WIDTH (LDI +/-1.0 mil)", bg=(18, 30, 48), fg=CYAN, font=F(MONO_B, 17), px=12, py=5)

    colors = [
        ("GREEN LPI (BEST)",  4.0, (34, 198, 112), "4.0 mil (102 um) · FINE-PITCH PASS"),
        ("RED LPI",           4.5, (235, 76, 82),  "4.5 mil (114 um)"),
        ("BLUE LPI",          5.0, (66, 138, 248), "5.0 mil (127 um)"),
        ("BLACK CARBON LPI",  5.5, (112, 124, 142),"5.5 mil (140 um) · UV ABSORBED"),
        ("WHITE TiO2 LPI",    7.0, (232, 236, 242),"7.0 mil (178 um) · UV SCATTER!"),
    ]
    for i, (lbl, mil, col, note) in enumerate(colors):
        ry = 68 + i * 54
        d.text((28, ry + 10), lbl, font=F(MONO_B, 16), fill=WHITE if i == 0 else SLATE)
        bx0 = 265
        bw = int((mil / 7.5) * 340 * smoothstep(0.0, 0.45, u + 0.08 * (4 - i)))
        d.rounded_rectangle((bx0, ry + 6, bx0 + 350, ry + 36), radius=8, fill=(18, 26, 40))
        if bw > 8:
            d.rounded_rectangle((bx0, ry + 6, bx0 + bw, ry + 36), radius=8, fill=col)
        d.text((bx0 + 364, ry + 10), note, font=F(MONO_B, 15), fill=GREEN if i == 0 else (RED if i >= 3 else SLATE))

    # Section 2: Trace / Space vs Finished Copper Weight (exact TRACE_SPACE_BY_CU_OZ!)
    y_s2 = 356
    d.line((24, y_s2 - 12, pw - 24, y_s2 - 12), fill=(38, 56, 80), width=2)
    draw_pill_vfx(d, 24, y_s2, "2. MIN TRACE / SPACE vs COPPER WEIGHT (ETCH FLOOR)", bg=(18, 30, 48), fg=GOLD, font=F(MONO_B, 17), px=12, py=5)
    cu_rows = [
        ("0.5 oz (18 um)",  "3.0 / 3.0 mil",  3.0, CYAN),
        ("1.0 oz (35 um)",  "4.0 / 4.0 mil",  4.0, GREEN),
        ("2.0 oz (70 um)",  "6.0 / 6.0 mil",  6.0, GOLD),
        ("3.0 oz (105 um)", "10.0 / 10.0 mil",10.0, AMBER),
    ]
    for i, (oz, spec, val, col) in enumerate(cu_rows):
        ry = y_s2 + 48 + i * 50
        d.text((28, ry + 8), oz, font=F(MONO_B, 16), fill=SLATE)
        bx0 = 265
        bw = int((val / 11.0) * 420 * smoothstep(0.25, 0.78, u))
        d.rounded_rectangle((bx0, ry + 6, bx0 + 430, ry + 34), radius=8, fill=(18, 26, 40))
        if bw > 8:
            d.rounded_rectangle((bx0, ry + 6, bx0 + bw, ry + 34), radius=8, fill=col)
        d.text((bx0 + 448, ry + 8), spec, font=F(MONO_B, 17), fill=col)

    # Section 3: IPC-6012F Class 3 Drill Clearances Lock-In
    y_s3 = 612
    d.line((24, y_s3 - 10, pw - 24, y_s3 - 10), fill=(38, 56, 80), width=2)
    draw_pill_vfx(d, 24, y_s3, "3. IPC-6012F CLASS 3 DRILL CLEARANCES (ZERO CAF / BREAKOUT)", bg=(14, 38, 28), fg=GREEN, font=F(MONO_B, 17), px=12, py=5)
    pass_on = u > 0.65
    for idx, (k_lbl, v_lbl) in enumerate([
        ("DRILL-TO-COPPER", ">= 10.0 mil (PASS)"),
        ("HOLE-TO-HOLE WALL", ">= 12.0 mil (PASS)"),
        ("DRILL-TO-EDGE", ">= 20.0 mil (PASS)"),
    ]):
        cx0 = 24 + idx * 322
        d.rounded_rectangle((cx0, y_s3 + 48, cx0 + 308, y_s3 + 148), radius=14,
                            fill=(12, 34, 28) if pass_on else (18, 26, 40),
                            outline=GREEN if pass_on else (56, 76, 102), width=2)
        d.text((cx0 + 16, y_s3 + 66), k_lbl, font=F(MONO_B, 16), fill=SLATE)
        d.text((cx0 + 16, y_s3 + 100), v_lbl, font=F(MONO_B, 18), fill=GREEN if pass_on else GOLD)
    return im


# ==============================================================================
# 6. ACT 5 VFX: GLOWING TEARDROP TRACE SIGNAL PULSES ON HERO CLASS 3 PCB
# ==============================================================================
def apply_act5_hero_dfm_vfx(im: Image.Image, t: float) -> Image.Image:
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    dg = ImageDraw.Draw(glow)
    # Clean signal packets gliding smoothly along the golden teardrop traces on dfm_s5_hero_class3_pcb.png!
    paths = [
        ((315, 1140), (395, 1340), (270, 1590)),
        ((380, 1130), (540, 1175), (710, 1040)),
        ((520, 1185), (430, 1460), (495, 1680)),
        ((605, 1180), (635, 1490), (680, 1710)),
    ]
    for i, pts in enumerate(paths):
        u = (t * 0.45 + i * 0.24) % 1.0
        if u < 0.5:
            su = u * 2.0
            px, py = lerp(pts[0][0], pts[1][0], su), lerp(pts[0][1], pts[1][1], su)
            tx, ty = lerp(pts[0][0], pts[1][0], max(0.0, su - 0.25)), lerp(pts[0][1], pts[1][1], max(0.0, su - 0.25))
        else:
            su = (u - 0.5) * 2.0
            px, py = lerp(pts[1][0], pts[2][0], su), lerp(pts[1][1], pts[2][1], su)
            tx, ty = lerp(pts[1][0], pts[2][0], max(0.0, su - 0.25)), lerp(pts[1][1], pts[2][1], max(0.0, su - 0.25))
        col = GREEN if i % 2 == 0 else GOLD
        dg.line((tx, ty, px, py), fill=col, width=5)
        dg.ellipse((px - 6, py - 6, px + 6, py + 6), fill=WHITE)
    return add_glow_layer(im, glow, blur_r=9.0, gain=1.15)
