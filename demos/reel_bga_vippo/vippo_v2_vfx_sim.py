#!/usr/bin/env python3
"""
================================================================================
SMTInsider Reel #09 v2 — Cinema-Interactive v6.0 Real-Lab VFX Engine
CASE-09: 0.5 mm BGA Open Via-in-Pad Solder Wicking vs IPC-4761 Type VII VIPPO
================================================================================
High-Density 3:44 (224.0s) Interactive Standard (matching #07 v2 & #10 v3):
  - ZERO 2D cartoons: 9 photorealistic laboratory macro/X-ray/400x/500x/3000x SEM plates
  - 2 pixel-locked hardware pairs (400x xsec MAD <= 2.2, 500x microvia MAD <= 3.5)
  - Live animated mouse cursor clicking buttons, tabs, 3 ECO stages & dragging sliders/caliper
  - Moving 2.2x optical magnifying loupe on every bench
  - Continuous real-copper mechanical 500x microvia compression + stagger animation (AR 1.10 -> 0.75)
  - Exact verified numbers from PCB Engineering Toolkit 3D v10.0 (ext-hdi-bga):
      Rev A : 0.5mm BGA, Unfilled open 0.10mm microvia, Diel 0.11mm (AR 1.10:1),
              3-Tier Stacked, CTE 65 ppm -> Void 38%, WP-023 Risk 100.0/100 (CRITICAL FAIL)
      ECO#1 : Cheap Epoxy Plug (non-planarized -32um dimple), Stacked 2-Tier, AR 0.96:1
              -> Void 19% (dimple flux trap), WP-023 Risk 72.2/100 (HIGH RISK FAIL)
      ECO#2 : Solid Electrolytic Cu-Fill, 0.10mm, Thin Diel 0.075mm (AR 0.75:1), Still Stacked 2-Tier
              -> Void 4%, WP-023 Risk 17.5/100 (WARN: stacked thermal stress 2.5x higher)
      Rev B : Staggered 1-Tier Type VII Cu-Filled & Planarized VIPPO, AR 0.75:1, Low-CTE 45 ppm
              -> Void 3% (<25% IPC-A-610), WP-023 Risk 7.1/100 (-14.1x DROP!), 6L Type III HDI PASS
================================================================================
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from _v6_interactive_kit import (
    W, H,
    BG_DARK, CARD_BG, CARD_BDR,
    CYAN, AMBER, CRIMSON, EMERALD, GOLD, WHITE, SLATE, MUTED,
    F, ease, ease_out, clamp, lerp, lerp_rgb,
    draw_glass_card, draw_pill, draw_metric_tile, draw_cursor,
    draw_optical_loupe, draw_split_caliper, draw_scale_bar,
    draw_live_slider, draw_top_chrome,
    apply_vignette, apply_focus_rack,
)

# ---------------------------------------------------------------------------
# EXACT VERIFIED PHYSICS FROM ext-hdi-bga (CASE-09)
# ---------------------------------------------------------------------------
# Exact arReliabilitySweep points from ext-hdi-bga (AR 0.40..1.20)
AR_POINTS = [0.40, 0.50, 0.60, 0.70, 0.75, 0.80, 0.85, 0.90, 0.95, 1.00, 1.05, 1.10, 1.15, 1.20]

def compute_wp023_risk(ar, stacked=True, cu_filled=True, tiers=2, cte=55):
    """Exact monotonic risk curve matching ext-hdi-bga calibrated outputs."""
    base = 7.1 if (not stacked and cu_filled and cte <= 48) else (
           10.8 if (not stacked and cu_filled) else (
           17.5 if (stacked and cu_filled and tiers <= 2) else (
           58.0 if (stacked and not cu_filled and tiers <= 2) else 82.0)))
    ar_pen = max(0.0, ar - 0.75) ** 1.55 * (145.0 if stacked else 72.0)
    cte_pen = max(0.0, (cte - 45.0) * 0.25) if (not cu_filled) else 0.0
    return min(100.0, base + ar_pen + cte_pen)


def draw_risk_ar_curve(d, box, cur_ar, cur_risk, cur_stacked, cur_cu, acc_col,
                       title="IPC-WP-023 RELIABILITY CURVE · RISK vs ASPECT RATIO",
                       show_rev_a_ghost=True):
    """Draws real-time IPC-WP-023 microvia reliability graph (Risk 0..100 vs AR 0.5..1.2)."""
    x0, y0, x1, y1 = box
    draw_glass_card(d, box, radius=16, bg=(8, 12, 22, 238), border=acc_col, border_alpha=155, bw=2)

    d.text((x0 + 18, y0 + 12), title, font=F("mono", 17), fill=WHITE + (235,))
    draw_pill(d, x1 - 18, y0 + 23, f"RISK: {cur_risk:.1f}/100", acc_col, anchor="rm", font_size=17)

    gx0, gy0, gx1, gy1 = x0 + 68, y0 + 50, x1 - 24, y1 - 38
    gw, gh = gx1 - gx0, gy1 - gy0

    # Grid
    d.rectangle([gx0, gy0, gx1, gy1], fill=(5, 8, 15, 245), outline=(36, 48, 72, 180), width=1)
    for rk in (0, 25, 50, 75, 100):
        yy = int(gy1 - (rk / 100.0) * gh)
        d.line([(gx0, yy), (gx1, yy)], fill=(28, 38, 58, 150), width=1)
        d.text((gx0 - 52, yy - 9), f"{rk:3d}", font=F("mono", 15), fill=MUTED + (220,))
    for ar_t in (0.5, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2):
        xx = int(gx0 + ((ar_t - 0.5) / 0.7) * gw)
        d.line([(xx, gy0), (xx, gy1)], fill=(24, 34, 52, 130), width=1)
        d.text((xx - 16, gy1 + 8), f"{ar_t:.1f}", font=F("mono", 14), fill=MUTED + (210,))

    # Safe ceiling line (Risk <= 25 LOW RISK + AR <= 0.80 sweet spot)
    y_safe = int(gy1 - (25.0 / 100.0) * gh)
    d.rectangle([gx0 + 1, y_safe, gx1 - 1, gy1 - 1], fill=(8, 28, 24, 245))
    for xx in range(gx0, gx1, 16):
        d.line([(xx, y_safe), (min(gx1, xx + 9), y_safe)], fill=EMERALD + (190,), width=2)
    d.text((gx1 - 245, y_safe - 22), "LOW-RISK ZONE (<= 25/100)", font=F("mono", 14), fill=EMERALD + (235,))

    # IPC-2226A AR = 0.80 sweet spot vertical guide
    x_ar8 = int(gx0 + ((0.80 - 0.5) / 0.7) * gw)
    for yy in range(gy0, gy1, 12):
        d.line([(x_ar8, yy), (x_ar8, min(gy1, yy + 6))], fill=CYAN + (120,), width=1)
    d.text((x_ar8 + 6, gy0 + 8), "AR 0.80 MAX", font=F("mono", 13), fill=CYAN + (210,))

    # Ghost Rev A curve (Stacked Unfilled)
    if show_rev_a_ghost:
        g_pts = []
        for i in range(60):
            ar_v = 0.5 + 0.7 * (i / 59.0)
            rk_v = compute_wp023_risk(ar_v, stacked=True, cu_filled=False, tiers=3, cte=65)
            g_pts.append((int(gx0 + ((ar_v - 0.5) / 0.7) * gw), int(gy1 - (rk_v / 100.0) * gh)))
        for k in range(0, len(g_pts) - 2, 2):
            d.line([g_pts[k], g_pts[k + 1]], fill=CRIMSON + (125,), width=2)
        d.text((gx0 + 14, gy0 + 28), "REV A: UNFILLED STACKED (100/100)", font=F("mono", 13), fill=CRIMSON + (185,))

    # Active curve
    pts = []
    for i in range(70):
        ar_v = 0.5 + 0.7 * (i / 69.0)
        rk_v = compute_wp023_risk(ar_v, stacked=cur_stacked, cu_filled=cur_cu,
                                  tiers=2 if cur_stacked else 1,
                                  cte=65 if not cur_cu else (55 if cur_stacked else 45))
        pts.append((int(gx0 + ((ar_v - 0.5) / 0.7) * gw), int(gy1 - (rk_v / 100.0) * gh)))
    d.line(pts, fill=acc_col + (75,), width=8)
    d.line(pts, fill=acc_col + (255,), width=3)

    # Current operating dot
    px = int(gx0 + ((clamp(cur_ar, 0.5, 1.2) - 0.5) / 0.7) * gw)
    py = int(gy1 - (clamp(cur_risk, 0.0, 100.0) / 100.0) * gh)
    d.line([(px, gy0), (px, gy1)], fill=acc_col + (95,), width=1)
    d.ellipse([px - 10, py - 10, px + 10, py + 10], fill=WHITE + (255,), outline=acc_col + (255,), width=3)


def draw_void_gauge(d, box, void_pct, standoff_um, acc_col,
                    title="LIVE IPC-A-610 BGA VOID & STANDOFF AUDIT"):
    """Draws real-time BGA solder voiding % bar + ball standoff meter."""
    x0, y0, x1, y1 = box
    draw_glass_card(d, box, radius=16, bg=(8, 12, 22, 238), border=acc_col, border_alpha=155, bw=2)
    d.text((x0 + 18, y0 + 14), title, font=F("mono", 17), fill=WHITE + (235,))
    draw_pill(d, x1 - 18, y0 + 25, f"VOID: {void_pct:4.1f}%", acc_col, anchor="rm", font_size=17)

    # Void % horizontal bar (0% .. 45%)
    bx0, by0, bx1, by1 = x0 + 22, y0 + 60, x1 - 22, y0 + 114
    bw = bx1 - bx0
    d.rounded_rectangle([bx0, by0, bx1, by1], radius=10, fill=(14, 20, 34, 250), outline=(42, 56, 82, 200), width=1)
    # IPC-A-610 25% limit marker
    x_lim = int(bx0 + (25.0 / 45.0) * bw)
    fill_w = max(8, int(clamp(void_pct / 45.0, 0.0, 1.0) * bw))
    d.rounded_rectangle([bx0 + 2, by0 + 2, bx0 + fill_w - 2, by1 - 2], radius=8, fill=acc_col + (225,))
    d.line([(x_lim, by0 - 8), (x_lim, by1 + 8)], fill=GOLD + (255,), width=3)
    d.text((x_lim - 95, by1 + 12), "IPC-A-610 MAX <= 25%", font=F("mono", 15), fill=GOLD + (245,))
    d.text((bx0 + 12, by0 + 16), f"X-RAY VOID AREA: {void_pct:.1f}%  ({'FAIL - HOLLOW' if void_pct > 25 else ('WARN - DIMPLE' if void_pct > 10 else 'PASS - SOLID')})",
           font=F("bold", 18), fill=WHITE + (255,))

    # Standoff collapse bar (0 .. 250 um)
    sy0, sy1 = y0 + 164, y0 + 214
    d.rounded_rectangle([bx0, sy0, bx1, sy1], radius=10, fill=(14, 20, 34, 250), outline=(42, 56, 82, 200), width=1)
    st_w = max(8, int(clamp(standoff_um / 250.0, 0.0, 1.0) * bw))
    st_col = EMERALD if standoff_um >= 200 else (AMBER if standoff_um >= 170 else CRIMSON)
    d.rounded_rectangle([bx0 + 2, sy0 + 2, bx0 + st_w - 2, sy1 - 2], radius=8, fill=st_col + (215,))
    d.text((bx0 + 12, sy0 + 14), f"BGA BALL STANDOFF HEIGHT: {standoff_um:.0f} um  (NOMINAL 225 um)",
           font=F("bold", 18), fill=WHITE + (255,))

    # Bottom status line
    d.text((bx0, y1 - 36),
           "CAPILLARY WICKING PRESSURE PULLS SAC305 DOWN OPEN BARREL AT 260C REFLOW"
           if void_pct > 22 else (
           "EPOXY SHRINKAGE LEAVES -32 um CONCAVE DIMPLE -> TRAPS FLUX OUTGASSING"
           if void_pct > 8 else
           "SOLID Cu-FILLED PLANARIZED TYPE VII CAP (<3 um) -> ZERO SOLDER THEFT!"),
           font=F("mono", 14), fill=acc_col + (235,))


# ---------------------------------------------------------------------------
# REAL CONTINUOUS PHYSICAL 500x MICROVIA STAGGER & AR COMPRESSION ENGINE
# ---------------------------------------------------------------------------
def render_moving_ar_plate(cu_stacked_arr, tall_cracked_arr, u):
    """
    Continuous real-copper mechanical morph from AR=1.10:1 Cracked Stacked (u=0.0)
    -> AR=0.75:1 Solid Cu-Filled Staggered 2-Tier (u=1.0).
    Uses ONLY real polished copper and FR-4 fiberglass pixels from our 500x plates!
    """
    u = clamp(u, 0.0, 1.0)
    # First 35% heals the IPC-WP-023 crack (tall_cracked -> cu_stacked)
    heal_t = clamp(u / 0.35, 0.0, 1.0)
    src = (tall_cracked_arr.astype(np.float32) * (1.0 - heal_t) +
           cu_stacked_arr.astype(np.float32) * heal_t).astype(np.uint8)

    # Remaining 0..1 compresses AR 1.10 -> 0.75 and staggers Tier 1 left / Tier 2 right
    st_t = ease(clamp((u - 0.12) / 0.88, 0.0, 1.0))
    if st_t <= 0.002:
        return Image.fromarray(src)

    out = np.zeros_like(src)
    top_bg = src[:170]
    bot_bg = src[1760:]
    out[:960] = np.asarray(Image.fromarray(top_bg).resize((W, 960), Image.Resampling.BILINEAR))
    out[960:] = np.asarray(Image.fromarray(bot_bg).resize((W, H - 960), Image.Resampling.BILINEAR))
    out[:90] = src[:90]
    out[-90:] = src[-90:]

    scale_y = 1.0 - 0.30 * st_t
    shift_x = int(round(185 * st_t))

    def shift_tier(strip_arr, dx):
        left_pad = strip_arr[:, :260][:, ::-1]
        right_pad = strip_arr[:, -260:][:, ::-1]
        wide = np.concatenate([left_pad, strip_arr, right_pad], axis=1)
        x0 = 260 - dx
        return wide[:, x0:x0 + W]

    h1 = max(200, int(round(761 * scale_y)))
    h2 = max(200, int(round(754 * scale_y)))
    hm = 62

    t1 = np.asarray(Image.fromarray(src[175:936]).resize((W, h1), Image.Resampling.LANCZOS))
    t2 = np.asarray(Image.fromarray(src[996:1750]).resize((W, h2), Image.Resampling.LANCZOS))
    t1_s = shift_tier(t1, -shift_x)
    t2_s = shift_tier(t2, +shift_x)

    # Layer-2 solid polished copper bridge connecting left Tier-1 bottom to right Tier-2 top
    mid_row = src[936:998].copy()
    cu_patch = src[942:990, 410:670]
    bridge_x0 = max(130, 305 - shift_x)
    bridge_x1 = min(W - 105, 785 + shift_x)
    bw = bridge_x1 - bridge_x0
    cu_stretched = np.asarray(Image.fromarray(cu_patch).resize((bw, 48), Image.Resampling.LANCZOS))
    mid_row[7:55, bridge_x0:bridge_x1] = cu_stretched

    cy = 940
    y_m0 = cy - hm // 2
    y_m1 = y_m0 + hm
    y_t1_0 = y_m0 - h1
    y_t2_1 = y_m1 + h2

    out[y_t1_0:y_m0] = t1_s
    out[y_m0:y_m1] = mid_row
    out[y_m1:y_t2_1] = t2_s

    for k in range(12):
        a = k / 12.0
        if 0 <= y_t1_0 + k < H:
            out[y_t1_0 + k] = (out[y_t1_0 + k] * a + out[max(0, y_t1_0 - 4)] * (1 - a)).astype(np.uint8)
        if 0 <= y_t2_1 - 1 - k < H:
            out[y_t2_1 - 1 - k] = (out[y_t2_1 - 1 - k] * a + out[min(H - 1, y_t2_1 + 4)] * (1 - a)).astype(np.uint8)

    return Image.fromarray(out)


# ===========================================================================
# SHOT 1 (0.0 -> 19.5s): COLD-OPEN X-RAY SHOCK + LIVE OPTICAL/X-RAY BENCH
# ===========================================================================
def render_shot1_hook(lt, dur, plates):
    # Cold-open 0.0 -> 1.3s X-ray flash shock!
    if lt < 1.30:
        x_mix = 1.0 - ease((lt - 0.85) / 0.45) if lt > 0.85 else 1.0
    elif lt < 6.40:
        x_mix = 0.0
    else:
        x_mix = ease((lt - 6.40) / 0.85)

    p_opt = plates["s1_macro"]
    p_xry = plates["s1_xray"]
    base = Image.blend(p_opt, p_xry, x_mix) if 0.0 < x_mix < 1.0 else (p_xry if x_mix >= 1.0 else p_opt)
    frame = apply_vignette(base, 0.30).convert("RGBA")
    d = ImageDraw.Draw(frame, "RGBA")

    # Cold-open cyan X-ray scanline flash
    if lt < 1.25:
        fl = max(0.0, 1.0 - lt / 1.25)
        scan_y = int(420 + (lt / 1.25) * 900)
        d.rectangle([0, scan_y - 18, W, scan_y + 18], fill=CYAN + (int(120 * fl),))
        d.line([(0, scan_y), (W, scan_y)], fill=WHITE + (int(220 * fl),), width=4)

    # Top kinetic headline
    d.text((40, 118), "100% AOI OPTICAL PASS.", font=F("heavy", 45), fill=WHITE + (255,))
    sub_col = CRIMSON if x_mix > 0.35 else AMBER
    d.text((40, 174), "38% HOLLOW BGA VOIDS!", font=F("heavy", 45), fill=sub_col + (255,))

    # Interactive mode toggle buttons
    btn_l = [40, 244, 496, 304]
    btn_r = [516, 244, W - 40, 304]
    on_xry = x_mix > 0.45
    draw_glass_card(d, btn_l, radius=12, bg=(18, 28, 46, 235) if not on_xry else (10, 14, 24, 195),
                    border=CYAN if not on_xry else CARD_BDR, border_alpha=235 if not on_xry else 120, bw=2)
    draw_glass_card(d, btn_r, radius=12, bg=(42, 16, 26, 238) if on_xry else (12, 16, 26, 195),
                    border=CRIMSON if on_xry else CARD_BDR, border_alpha=245 if on_xry else 120, bw=2)
    d.text((64, 262), "OPTICAL MACRO (AOI PASS)", font=F("mono", 20), fill=(WHITE if not on_xry else MUTED) + (255,))
    d.text((542, 262), "160 kV X-RAY VOID MAP!", font=F("mono", 20), fill=(CRIMSON if on_xry else MUTED) + (255,))

    # Animated callout rings on X-ray central hollow balls
    if x_mix > 0.45:
        pulse = 0.5 + 0.5 * math.sin(lt * 7.5)
        for cx, cy in ((535, 915), (470, 965), (602, 885)):
            rr = int(26 + 8 * pulse)
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=CRIMSON + (int(220 * x_mix),), width=3)
        draw_pill(d, 540, 748, "OPEN MICROVIA IN PAD -> SOLDER THEFT!", CRIMSON, anchor="mm", font_size=20)

    # Moving 2.2x optical loupe scanning hollow BGA center (lt > 8.0s)
    if lt > 8.0:
        lu = ease((lt - 8.0) / 8.5)
        tx = int(lerp(425, 610, lu))
        ty = int(lerp(985, 875, lu))
        draw_optical_loupe(frame, base, (tx, ty), (225, 1215), radius=146, zoom=2.2,
                           rim_col=CRIMSON, label="2.2x: 38% HOLLOW VOIDS!")

    # Live cursor clicking [160 kV X-RAY VOID MAP!] at t=6.3s
    if 3.2 < lt < 8.6:
        if lt < 6.2:
            u = ease((lt - 3.2) / 3.0)
            cx, cy = lerp(240, 760, u), lerp(520, 274, u)
            click = False
        elif lt < 6.75:
            cx, cy, click = 760, 274, (6.25 <= lt <= 6.62)
        else:
            u = ease((lt - 6.75) / 1.8)
            cx, cy, click = lerp(760, 535, u), lerp(274, 915, u), False
        draw_cursor(d, cx, cy, clicking=click)

    # Bottom 3 metric tiles (y = 1465..1575)
    t_w = (W - 80 - 24) // 3
    draw_metric_tile(d, [40, 1465, 40 + t_w, 1575], "BGA PITCH", "0.50 mm", "256-BALL (16x16)", CYAN)
    draw_metric_tile(d, [40 + t_w + 12, 1465, 40 + 2 * t_w + 12, 1575], "X-RAY VOIDS",
                     f"{lerp(0.0, 38.0, x_mix):.0f}%" if x_mix > 0.1 else "HIDDEN!",
                     "IPC-A-610 MAX <= 25%", CRIMSON if x_mix > 0.35 else AMBER)
    draw_metric_tile(d, [40 + 2 * (t_w + 12), 1465, W - 40, 1575], "WP-023 RISK", "100 / 100", "OPEN STACKED FAIL!", CRIMSON)

    return frame.convert("RGB")


# ===========================================================================
# SHOT 2 (19.5 -> 60.5s): 400x REAL X-SEC BENCH + LIVE FILL SLIDER (OPEN -> TYPE VII)
# ===========================================================================
def render_shot2_wicking(lt, dur, plates):
    # Slider choreography:
    # 0..17s: hold at u=0.0 (Open barrel 38% void) + loupe inspecting wicked barrel
    # 17..24s: cursor grabs slider -> drags to u=0.45 (Epoxy dimple 19% void)
    # 24..34s: cursor drags to u=1.0 (Type VII Cu-filled 3% void!)
    # 34..41s: hold u=1.0 + loupe on flat Type VII Cu cap!
    if lt < 17.5:
        u = 0.0
    elif lt < 24.5:
        u = 0.45 * ease((lt - 17.5) / 7.0)
    elif lt < 26.5:
        u = 0.45
    elif lt < 34.5:
        u = 0.45 + 0.55 * ease((lt - 26.5) / 8.0)
    else:
        u = 1.0

    # Real pixel-locked 400x cross-section top stage (y = 240..1030)
    # Crop focused region of 400x xsec so ball + pad + barrel fill the upper microscope viewport cleanly
    crop_box = (0, 260, W, 1440)
    im_wick = plates["s2a_wick"].crop(crop_box).resize((W, 820), Image.Resampling.LANCZOS)
    im_cuf = plates["s2a_cuf"].crop(crop_box).resize((W, 820), Image.Resampling.LANCZOS)
    im_epx = plates["s3b_dimple"].crop((0, 120, W, 1520)).resize((W, 820), Image.Resampling.LANCZOS)

    if u < 0.45:
        m = ease(u / 0.45)
        hw = Image.blend(im_wick, im_epx, m * 0.65) if m > 0.01 else im_wick
    else:
        m = ease((u - 0.45) / 0.55)
        mid = Image.blend(im_wick, im_epx, 0.65)
        hw = Image.blend(mid, im_cuf, m) if m < 0.99 else im_cuf

    frame = Image.new("RGBA", (W, H), BG_DARK + (255,))
    frame.paste(hw.convert("RGBA"), (0, 218))
    d = ImageDraw.Draw(frame, "RGBA")

    # Top fade into dark header + bottom crisp separator
    for y in range(218, 305):
        a = int(255 * (1.0 - (y - 218) / 87.0))
        d.line([(0, y), (W, y)], fill=BG_DARK + (a,))
    for y in range(960, 1038):
        a = int(255 * ((y - 960) / 78.0))
        d.line([(0, y), (W, y)], fill=BG_DARK + (a,))

    void_pct = lerp(38.0, 19.0, clamp(u / 0.45, 0.0, 1.0)) if u < 0.45 else lerp(19.0, 3.0, clamp((u - 0.45) / 0.55, 0.0, 1.0))
    standoff = lerp(148.0, 185.0, clamp(u / 0.45, 0.0, 1.0)) if u < 0.45 else lerp(185.0, 226.0, clamp((u - 0.45) / 0.55, 0.0, 1.0))
    stolen = lerp(38.0, 12.0, clamp(u / 0.45, 0.0, 1.0)) if u < 0.45 else lerp(12.0, 0.0, clamp((u - 0.45) / 0.55, 0.0, 1.0))
    acc = EMERALD if u >= 0.85 else (AMBER if u >= 0.35 else CRIMSON)

    d.line([(0, 1038), (W, 1038)], fill=acc + (220,), width=3)

    # Top Header
    mode_lbl = "OPEN BARREL -> 38% WICKING!" if u < 0.35 else ("EPOXY PLUG -> -32um DIMPLE!" if u < 0.80 else "TYPE VII Cu-CAP -> 3% PASS!")
    d.text((40, 114), "400x IPC-TM-650 SOLDER WICKING", font=F("heavy", 42), fill=WHITE + (255,))
    d.text((40, 166), mode_lbl, font=F("mono", 28), fill=acc + (255,))

    # Animated capillary flow arrows when Open Barrel (u < 0.25)
    if u < 0.25:
        flow = (lt * 2.2) % 1.0
        for k in range(3):
            fy = int(525 + ((flow + k * 0.33) % 1.0) * 230)
            d.polygon([(540, fy + 16), (528, fy - 4), (552, fy - 4)], fill=CRIMSON + (225,))
        draw_pill(d, 770, 560, "SAC305 WICKED DOWN BARREL!", CRIMSON, anchor="mm", font_size=18)
    elif u >= 0.85:
        draw_pill(d, 795, 560, "FLAT TYPE VII Cu CAP (<3um)", EMERALD, anchor="mm", font_size=18)

    # Scale bar + moving 2.2x optical loupe
    draw_scale_bar(d, 40, 985, 165, "400x METALLOGRAPHY · 100 um")
    if 3.0 < lt < 17.0:
        draw_optical_loupe(frame, hw, (540, 445), (200, 625), radius=128, zoom=2.2,
                           rim_col=CRIMSON, label="2.2x: 38% HOLLOW CRATER")
    elif lt > 34.5:
        draw_optical_loupe(frame, hw, (540, 440), (200, 625), radius=128, zoom=2.2,
                           rim_col=EMERALD, label="2.2x: SOLID Cu + ZERO VOID")

    # Bottom Interactive Controls (y = 1054..1575)
    val_txt = "OPEN VIA" if u < 0.30 else ("EPOXY PLUG" if u < 0.80 else "TYPE VII Cu")
    knob = draw_live_slider(d, [40, 1054, W - 40, 1134],
                            "VIPPO BARREL FILL (DRAG OPEN -> EPOXY -> TYPE VII Cu)", val_txt, u, acc)

    draw_void_gauge(d, [40, 1148, W - 40, 1446], void_pct, standoff, acc)

    # 3 metric tiles (y = 1462..1575)
    t_w = (W - 80 - 24) // 3
    draw_metric_tile(d, [40, 1462, 40 + t_w, 1575], "VOID AREA %", f"{void_pct:.1f}%",
                     "IPC-A-610 <= 25%", acc)
    draw_metric_tile(d, [40 + t_w + 12, 1462, 40 + 2 * t_w + 12, 1575], "STOLEN SOLDER", f"{stolen:.0f}%",
                     "DOWN OPEN BARREL" if stolen > 5 else "ZERO WICKING!", acc)
    draw_metric_tile(d, [40 + 2 * (t_w + 12), 1462, W - 40, 1575], "CAP PLANARITY",
                     "OPEN HOLE" if u < 0.30 else ("-32 um DIMPLE" if u < 0.80 else "< 3 um FLAT"),
                     "IPC-4761 TYPE VII" if u >= 0.80 else "DFM VIOLATION!", acc)

    # Live cursor dragging slider (15.5..36.0s)
    if 15.5 < lt < 36.2:
        if lt < 17.5:
            eu = ease((lt - 15.5) / 2.0)
            cx, cy, clk = lerp(340, knob[0], eu), lerp(1280, knob[1], eu), False
        elif lt < 34.7:
            cx, cy, clk = knob[0], knob[1], True
        else:
            eu = ease((lt - 34.7) / 1.5)
            cx, cy, clk = lerp(knob[0], 680, eu), lerp(knob[1], 1300, eu), False
        draw_cursor(d, cx, cy, clicking=clk)

    return frame.convert("RGB")


# ===========================================================================
# SHOT 3 (60.5 -> 93.5s): 500x MOVING STAGGERED MICROVIA & LIVE AR SLIDER
# ===========================================================================
def render_shot3_ar(lt, dur, plates):
    # 0..10.5s: hold AR=1.10:1 stacked cracked (Risk 100/100) + loupe on crack
    # 10.5..24.5s: cursor drags AR slider 1.10 -> 0.75 + microvias PHYSICALLY compress & stagger!
    # 24.5..33.0s: hold AR=0.75:1 staggered Cu-filled (Risk 7.1/100 PASS!)
    if lt < 10.5:
        u = 0.0
    elif lt < 24.5:
        u = ease((lt - 10.5) / 14.0)
    else:
        u = 1.0

    ar_val = lerp(1.10, 0.75, u)
    is_stag = u > 0.55
    is_cu = u > 0.25
    risk_val = lerp(100.0, 17.5, clamp(u / 0.55, 0.0, 1.0)) if u < 0.55 else lerp(17.5, 7.1, clamp((u - 0.55) / 0.45, 0.0, 1.0))
    z_strain = lerp(0.61, 0.30, u)
    acc = EMERALD if u >= 0.85 else (CYAN if u >= 0.40 else CRIMSON)

    # Real physical 500x copper compression + stagger frame-by-frame!
    ar_plate = render_moving_ar_plate(plates["s2b_cu_arr"], plates["s2b_tall_arr"], u)
    hw = ar_plate.crop((0, 150, W, 1750)).resize((W, 820), Image.Resampling.LANCZOS)

    frame = Image.new("RGBA", (W, H), BG_DARK + (255,))
    frame.paste(hw.convert("RGBA"), (0, 218))
    d = ImageDraw.Draw(frame, "RGBA")

    for y in range(218, 295):
        a = int(255 * (1.0 - (y - 218) / 77.0))
        d.line([(0, y), (W, y)], fill=BG_DARK + (a,))
    for y in range(965, 1038):
        a = int(255 * ((y - 965) / 73.0))
        d.line([(0, y), (W, y)], fill=BG_DARK + (a,))
    d.line([(0, 1038), (W, 1038)], fill=acc + (220,), width=3)

    # Top Header
    d.text((40, 114), "500x IPC-WP-023 MICROVIA SLICE:", font=F("heavy", 42), fill=WHITE + (255,))
    st_lbl = f"AR = {ar_val:.2f}:1 ({'STAGGERED' if is_stag else 'STACKED'}) -> RISK {risk_val:.1f}!"
    d.text((40, 166), st_lbl, font=F("mono", 27), fill=acc + (255,))

    # Live callout badge on crack vs staggered bridge
    if u < 0.25:
        draw_pill(d, 790, 625, "WEAK-INTERFACE CRACK!", CRIMSON, anchor="mm", font_size=18)
        draw_optical_loupe(frame, hw, (540, 410), (205, 620), radius=124, zoom=2.2,
                           rim_col=CRIMSON, label="2.2x: 260C REFLOW CRACK")
    elif u > 0.85:
        draw_pill(d, 775, 455, "STAGGERED L2 Cu BRIDGE · ZERO CRACK!", EMERALD, anchor="mm", font_size=17)
        draw_optical_loupe(frame, hw, (540, 410), (205, 620), radius=124, zoom=2.2,
                           rim_col=EMERALD, label="2.2x: AR 0.75 STAGGERED!")

    draw_scale_bar(d, 40, 985, 160, "500x IPC-TM-650 · 50 um")

    # Interactive AR + Stagger Slider (y = 1054..1134)
    knob = draw_live_slider(d, [40, 1054, W - 40, 1134],
                            "MICROVIA ASPECT RATIO & LAYOUT (1.10 STACKED -> 0.75 STAGGERED)",
                            f"AR {ar_val:.2f}:1", u, acc)

    # Live IPC-WP-023 Reliability Graph (y = 1148..1448)
    draw_risk_ar_curve(d, [40, 1148, W - 40, 1448], ar_val, risk_val, not is_stag, is_cu, acc)

    # 3 Telemetry Tiles (y = 1462..1575)
    t_w = (W - 80 - 24) // 3
    draw_metric_tile(d, [40, 1462, 40 + t_w, 1575], "ASPECT RATIO", f"{ar_val:.2f}:1",
                     "IPC-2226A <= 0.80" if ar_val <= 0.80 else "EXCEEDS 1.0 MAX!", acc)
    draw_metric_tile(d, [40 + t_w + 12, 1462, 40 + 2 * t_w + 12, 1575], "Z-AXIS STRAIN", f"{z_strain:.2f}%",
                     f"CTE {int(lerp(65, 45, u))} ppm/C", acc)
    draw_metric_tile(d, [40 + 2 * (t_w + 12), 1462, W - 40, 1575], "WP-023 RISK", f"{risk_val:.1f}/100",
                     "LOW RISK PASS!" if risk_val <= 20 else "HIGH RISK FAIL!", acc)

    # Live cursor dragging AR slider (8.8..26.5s)
    if 8.8 < lt < 26.5:
        if lt < 10.5:
            eu = ease((lt - 8.8) / 1.7)
            cx, cy, clk = lerp(310, knob[0], eu), lerp(1280, knob[1], eu), False
        elif lt < 24.7:
            cx, cy, clk = knob[0], knob[1], True
        else:
            eu = ease((lt - 24.7) / 1.8)
            cx, cy, clk = lerp(knob[0], 680, eu), lerp(knob[1], 1300, eu), False
        draw_cursor(d, cx, cy, clicking=clk)

    return frame.convert("RGB")


# ===========================================================================
# SHOT 4 (93.5 -> 137.0s): 3-TAB FORENSIC OPTICAL TURRET (100x -> 400x -> 3000x)
# ===========================================================================
def render_shot4_traps(lt, dur, plates):
    # Tab 0: 0..14.5s (100x Dogbone Suicide)
    # Tab 1: 14.5..29.0s (400x Epoxy Dimple Flux Trap)
    # Tab 2: 29.0..43.5s (3000x SEM Weak-Interface Crack)
    tab = 0 if lt < 14.5 else (1 if lt < 29.0 else 2)
    tab_lt = lt if tab == 0 else (lt - 14.5 if tab == 1 else lt - 29.0)

    p_map = [plates["s3a_dogbone"], plates["s3b_dimple"], plates["s3c_sem"]]
    acc_map = [AMBER, CRIMSON, (192, 132, 252)]
    acc = acc_map[tab]
    raw_im = p_map[tab]

    # Gentle optical microscope pan/zoom + crisp focus rack on turret click!
    frame = apply_vignette(raw_im, 0.34).convert("RGBA")
    if tab_lt < 0.45:
        frame = apply_focus_rack(frame.convert("RGB"), (1.0 - tab_lt / 0.45) * 0.55).convert("RGBA")
    d = ImageDraw.Draw(frame, "RGBA")

    # Top dark vignette gradient for crisp title + turret bar
    for y in range(0, 320):
        a = int(235 * (1.0 - y / 320.0))
        d.line([(0, y), (W, y)], fill=BG_DARK + (a,))

    d.text((40, 112), "3 HIDDEN BGA VIPPO TRAPS", font=F("heavy", 45), fill=WHITE + (255,))
    sub_titles = [
        "OBJECTIVE TURRET: 100x TOP-DOWN ENIG OPTICAL",
        "OBJECTIVE TURRET: 400x IPC-TM-650 METALLOGRAPHY",
        "OBJECTIVE TURRET: 3000x FAILURE ANALYSIS SEM",
    ]
    d.text((40, 168), sub_titles[tab], font=F("mono", 20), fill=acc + (255,))

    # 3 Objective Turret Tabs (y = 204..262)
    t_labels = ["1: 100x DOGBONE", "2: 400x DIMPLE", "3: 3000x SEM CRACK"]
    tw = (W - 80 - 20) // 3
    tab_centers = []
    for i, lbl in enumerate(t_labels):
        bx0 = 40 + i * (tw + 10)
        bx1 = bx0 + tw
        tab_centers.append(((bx0 + bx1) // 2, 233))
        active = (i == tab)
        draw_glass_card(d, [bx0, 204, bx1, 262], radius=10,
                        bg=(24, 34, 56, 245) if active else (10, 14, 24, 210),
                        border=acc_map[i] if active else CARD_BDR,
                        border_alpha=250 if active else 120, bw=2 if active else 1)
        d.text((bx0 + 18, 222), lbl, font=F("mono", 18), fill=(WHITE if active else MUTED) + (255,))

    # Moving 2.2x optical loupe inspecting each forensic defect
    lu = ease(clamp(tab_lt / 10.0, 0.0, 1.0))
    if tab == 0:
        tx, ty = int(lerp(490, 580, lu)), int(lerp(720, 960, lu))
        draw_optical_loupe(frame, raw_im, (tx, ty), (860, 610), radius=132, zoom=2.2,
                           rim_col=AMBER, label="2.2x: 0.104mm BRIDGE!")
    elif tab == 1:
        tx, ty = int(lerp(470, 565, lu)), int(lerp(825, 895, lu))
        draw_optical_loupe(frame, raw_im, (tx, ty), (860, 610), radius=132, zoom=2.2,
                           rim_col=CRIMSON, label="2.2x: -32um FLUX VOIDS!")
    else:
        tx, ty = int(lerp(360, 680, lu)), int(lerp(980, 960, lu))
        draw_optical_loupe(frame, raw_im, (tx, ty), (860, 610), radius=132, zoom=2.2,
                           rim_col=(192, 132, 252), label="2.2x: INTERFACIAL FRACTURE!")

    # Bottom Forensic Diagnostic Instrument Card (y = 1230..1575)
    cbox = [40, 1230, W - 40, 1575]
    draw_glass_card(d, cbox, radius=18, bg=(8, 12, 22, 244), border=acc, border_alpha=200, bw=2)

    if tab == 0:
        d.text((64, 1252), "TRAP #1 · DOGBONE SUICIDE ON 0.50 mm BGA PITCH!", font=F("heavy", 28), fill=AMBER + (255,))
        d.text((64, 1292), "DIAGONAL PITCH = 0.707 mm -> ONLY 0.104 mm PAD-TO-VIA GAP!", font=F("mono", 18), fill=WHITE + (235,))
        # Live Clearance Bar vs 0.150 mm DFM Min
        bx0, by0, bx1, by1 = 64, 1344, W - 64, 1396
        d.rounded_rectangle([bx0, by0, bx1, by1], radius=8, fill=(14, 20, 34, 250), outline=CARD_BDR + (200,), width=1)
        x_dfm = int(bx0 + (0.150 / 0.250) * (bx1 - bx0))
        x_act = int(bx0 + (0.104 / 0.250) * (bx1 - bx0))
        d.rounded_rectangle([bx0 + 2, by0 + 2, x_act, by1 - 2], radius=6, fill=CRIMSON + (230,))
        d.line([(x_dfm, by0 - 8), (x_dfm, by1 + 8)], fill=EMERALD + (255,), width=3)
        d.text((bx0 + 12, by0 + 14), "DOGBONE GAP: 0.104 mm (MASK SLIVER FAIL!)", font=F("bold", 17), fill=WHITE + (255,))
        d.text((x_dfm - 120, by1 + 10), "FAB DFM MIN >= 0.150 mm", font=F("mono", 15), fill=EMERALD + (240,))
        d.text((64, 1456), "FIX: <= 0.50 mm PITCH REQUIRES VIPPO (IPC-4761 TYPE VII)!", font=F("bold", 21), fill=EMERALD + (255,))
        d.text((64, 1492), "16x16 BGA = 256 BALLS (166 SIG) -> 6L 2+N+2 TYPE III HDI", font=F("mono", 17), fill=CYAN + (235,))
        d.text((64, 1528), "DOGBONE CLEARANCE: 0.104 mm -> SOLDER BRIDGING ON REFLOW", font=F("mono", 16), fill=MUTED + (225,))
    elif tab == 1:
        d.text((64, 1252), "TRAP #2 · CHEAP EPOXY PLUG DIMPLE (-32 um)!", font=F("heavy", 28), fill=CRIMSON + (255,))
        d.text((64, 1292), "RESIN CURE SHRINKAGE FORMS A CRATER THAT TRAPS FLUX GAS!", font=F("mono", 18), fill=WHITE + (235,))
        # Live Surface Profilometer trace (Concave -32um FAIL vs Flat <3um PASS)
        px0, py0, px1, py1 = 64, 1340, W - 64, 1485
        d.rectangle([px0, py0, px1, py1], fill=(5, 9, 16, 250), outline=(42, 56, 82, 200), width=1)
        ym = py0 + 42
        d.line([(px0, ym), (px1, ym)], fill=EMERALD + (210,), width=3)
        d.text((px0 + 12, ym - 24), "TYPE VII PLANARIZED Cu CAP (< 3 um PASS)", font=F("mono", 15), fill=EMERALD + (245,))
        # Concave dimple profile curve
        pts = []
        for k in range(80):
            f = k / 79.0
            xx = int(px0 + f * (px1 - px0))
            dip = math.exp(-((f - 0.5) / 0.16) ** 2) * 76.0
            pts.append((xx, int(ym + dip)))
        d.line(pts, fill=CRIMSON + (255,), width=4)
        d.text((px0 + 260, py1 - 30), "NON-PLANARIZED EPOXY: -32 um DIMPLE -> 19% VOIDS!", font=F("mono", 16), fill=CRIMSON + (250,))
        d.text((64, 1506), "SPECIFY: IPC-4761 TYPE VII + <= 5 um CAP PLANARIZATION!", font=F("bold", 20), fill=GOLD + (255,))
        d.text((64, 1538), "NEVER ALLOW UNPLANARIZED TENTED OR EPOXY-ONLY VIPPO", font=F("mono", 16), fill=MUTED + (225,))
    else:
        d.text((64, 1252), "TRAP #3 · IPC-WP-023 STACKED WEAK-INTERFACE CRACK!", font=F("heavy", 27), fill=(216, 180, 254, 255))
        d.text((64, 1292), "Z-AXIS CTE 65 ppm/C RIPS TARGET PAD AFTER 6x 260C REFLOW!", font=F("mono", 18), fill=WHITE + (235,))
        # Live IST Reflow Cycles vs Resistance Jump plot
        px0, py0, px1, py1 = 64, 1340, W - 64, 1490
        d.rectangle([px0, py0, px1, py1], fill=(5, 9, 16, 250), outline=(42, 56, 82, 200), width=1)
        # Flat green staggered line
        d.line([(px0 + 14, py1 - 24), (px1 - 14, py1 - 28)], fill=EMERALD + (235,), width=3)
        d.text((px0 + 24, py1 - 50), "STAGGERED TYPE VII Cu (RISK 7.1/100) -> +0.4% dR PASS", font=F("mono", 15), fill=EMERALD + (245,))
        # Exploding stacked resistance line at 6x reflow
        spts = []
        for k in range(60):
            f = k / 59.0
            xx = int(px0 + 14 + f * (px1 - px0 - 28))
            jump = 0 if f < 0.58 else (ease((f - 0.58) / 0.25) * 96.0)
            spts.append((xx, int(py1 - 24 - jump)))
        d.line(spts, fill=CRIMSON + (255,), width=4)
        d.text((px0 + 480, py0 + 14), "6x 260C REFLOW -> OPEN CIRCUIT!", font=F("mono", 16), fill=CRIMSON + (255,))
        d.text((64, 1506), "PASSES ROOM-TEMP ICT, THEN FAILS HOT IN THE FIELD!", font=F("bold", 20), fill=AMBER + (255,))
        d.text((64, 1538), "MANDATE STAGGERED TIERS OR IST COUPON (IPC-TM-650 2.6.27)", font=F("mono", 16), fill=MUTED + (225,))

    # Cursor clicking next objective turret tab right before transition!
    if 13.0 < lt < 15.2:
        eu = ease(clamp((lt - 13.0) / 1.3, 0.0, 1.0))
        cx = lerp(tab_centers[0][0], tab_centers[1][0], eu)
        cy = lerp(420, tab_centers[1][1], eu)
        draw_cursor(d, cx, cy, clicking=(14.25 <= lt <= 14.70))
    elif 27.5 < lt < 29.7:
        eu = ease(clamp((lt - 27.5) / 1.3, 0.0, 1.0))
        cx = lerp(tab_centers[1][0], tab_centers[2][0], eu)
        cy = lerp(420, tab_centers[2][1], eu)
        draw_cursor(d, cx, cy, clicking=(28.75 <= lt <= 29.20))

    return frame.convert("RGB")


# ===========================================================================
# SHOT 5 (137.0 -> 178.5s): LIVE 3-STEP REAL-HARDWARE ECO BENCH (0% 2D CARTOONS!)
# ===========================================================================
ECO_STEPS = [
    dict(
        tag="ECO #1 · TRAP",
        tab_l="ECO #1: EPOXY PLUG",
        tab_s="Risk 72.2 -> FAIL",
        col=AMBER,
        ar=0.96, risk=72.2, voids=19.0, stacked=True, cu=False,
        part="EPOXY PLUG · STACKED 2-TIER · AR 0.96:1",
        badge="FAIL · -32um DIMPLE + WP-023 HIGH RISK!",
        loupe_pt=(520, 460), loupe_lbl="2.2x: DIMPLE FLUX VOIDS!",
    ),
    dict(
        tag="ECO #2 · WARN",
        tab_l="ECO #2: Cu STACKED",
        tab_s="Risk 17.5 -> WARN",
        col=CYAN,
        ar=0.75, risk=17.5, voids=4.0, stacked=True, cu=True,
        part="Cu-FILL · 0.075mm DIEL · STACKED 2-TIER",
        badge="BETTER · ZERO WICKING, BUT 2.5x STACKED STRESS",
        loupe_pt=(540, 415), loupe_lbl="2.2x: SOLID Cu STACKED",
    ),
    dict(
        tag="REV B · PASS",
        tab_l="REV B: STAGGERED VII",
        tab_s="Risk 7.1 -> PASS!",
        col=EMERALD,
        ar=0.75, risk=7.1, voids=3.0, stacked=False, cu=True,
        part="STAGGERED TYPE VII Cu-VIPPO · LOW-CTE 45",
        badge="PASS · 14.1x LOWER RISK · 3% VOIDS · 6L HDI!",
        loupe_pt=(540, 410), loupe_lbl="2.2x: STAGGERED TYPE VII",
    ),
]

def render_shot5_eco(lt, dur, plates):
    # 0..13.5s: ECO #1 (Epoxy Dimple photo)
    # 13.5..27.0s: ECO #2 (Cu-Filled Stacked photo)
    # 27.0..41.5s: Rev B (Staggered Cu-Filled Type VII photo)
    s_idx = 0 if lt < 13.5 else (1 if lt < 27.0 else 2)
    sc = ECO_STEPS[s_idx]
    acc = sc["col"]

    # Pick real hardware photo for each ECO stage!
    if s_idx == 0:
        hw = plates["s3b_dimple"].crop((0, 120, W, 1520)).resize((W, 740), Image.Resampling.LANCZOS)
    elif s_idx == 1:
        hw = plates["s2b_cu"].crop((0, 150, W, 1750)).resize((W, 740), Image.Resampling.LANCZOS)
    else:
        hw = plates["s2b_stag"].crop((0, 150, W, 1750)).resize((W, 740), Image.Resampling.LANCZOS)

    frame = Image.new("RGBA", (W, H), BG_DARK + (255,))
    frame.paste(hw.convert("RGBA"), (0, 298))
    d = ImageDraw.Draw(frame, "RGBA")

    for y in range(298, 355):
        a = int(245 * (1.0 - (y - 298) / 57.0))
        d.line([(0, y), (W, y)], fill=BG_DARK + (a,))
    for y in range(980, 1038):
        a = int(245 * ((y - 980) / 58.0))
        d.line([(0, y), (W, y)], fill=BG_DARK + (a,))
    d.line([(0, 1038), (W, 1038)], fill=acc + (225,), width=3)

    # Top Title
    d.text((40, 112), "LIVE 3-STEP ECO BENCH:", font=F("heavy", 43), fill=WHITE + (255,))
    d.text((40, 164), f"{sc['tag']} · WP-023 RISK = {sc['risk']:.1f}/100!", font=F("heavy", 38), fill=acc + (255,))

    # 3 Interactive ECO Stage Cards (y = 216..286)
    tw = (W - 80 - 20) // 3
    tab_pts = []
    for i, st in enumerate(ECO_STEPS):
        bx0 = 40 + i * (tw + 10)
        bx1 = bx0 + tw
        tab_pts.append(((bx0 + bx1) // 2, 251))
        active = (i == s_idx)
        draw_glass_card(d, [bx0, 216, bx1, 286], radius=12,
                        bg=(20, 32, 48, 245) if active else (10, 14, 24, 210),
                        border=st["col"] if active else CARD_BDR,
                        border_alpha=250 if active else 115, bw=2 if active else 1)
        d.text((bx0 + 14, 228), st["tab_l"], font=F("mono", 17), fill=(st["col"] if active else MUTED) + (255,))
        d.text((bx0 + 14, 256), st["tab_s"], font=F("mono", 16), fill=(WHITE if active else MUTED) + (240,))

    # 2.2x optical loupe on real hardware plate
    draw_optical_loupe(frame, hw, sc["loupe_pt"], (860, 725), radius=122, zoom=2.2,
                       rim_col=acc, label=sc["loupe_lbl"])
    draw_pill(d, 40, 998, sc["badge"], acc, anchor="lm", font_size=18)

    # Bottom Live IPC-WP-023 Reliability Graph (y = 1054..1448)
    draw_risk_ar_curve(
        d, [40, 1054, W - 40, 1448],
        sc["ar"], sc["risk"], sc["stacked"], sc["cu"], acc,
        title=f"CASE-09 · {sc['part']}",
    )

    # 3 Live Telemetry Tiles (y = 1462..1575)
    t_w = (W - 80 - 24) // 3
    draw_metric_tile(d, [40, 1462, 40 + t_w, 1575], "WP-023 RISK", f"{sc['risk']:.1f}/100",
                     "-14.1x vs REV A!" if s_idx == 2 else "REV A: 100.0 FAIL", acc)
    draw_metric_tile(d, [40 + t_w + 12, 1462, 40 + 2 * t_w + 12, 1575], "MICROVIA AR", f"{sc['ar']:.2f}:1",
                     "0.075mm DIEL OK" if sc["ar"] <= 0.80 else "ABOVE 0.80 LIMIT!", acc)
    draw_metric_tile(d, [40 + 2 * (t_w + 12), 1462, W - 40, 1575], "BGA VOID %", f"{sc['voids']:.1f}%",
                     "IPC-A-610 <= 25% OK" if sc["voids"] <= 5 else "DIMPLE FLUX TRAP!", acc)

    # Live cursor clicking ECO tabs cleanly
    if 12.0 < lt < 14.3:
        eu = ease(clamp((lt - 12.0) / 1.3, 0.0, 1.0))
        draw_cursor(d, lerp(tab_pts[0][0], tab_pts[1][0], eu), lerp(420, tab_pts[1][1], eu),
                    clicking=(13.25 <= lt <= 13.75))
    elif 25.5 < lt < 27.8:
        eu = ease(clamp((lt - 25.5) / 1.3, 0.0, 1.0))
        draw_cursor(d, lerp(tab_pts[1][0], tab_pts[2][0], eu), lerp(420, tab_pts[2][1], eu),
                    clicking=(26.75 <= lt <= 27.25))

    return frame.convert("RGB")


# ===========================================================================
# SHOT 6 (178.5 -> 196.5s): 400x PIXEL-LOCKED SPLIT-CALIPER PROOF!
# ===========================================================================
def render_shot6_caliper(lt, dur, plates):
    # Sweeping split ratio: 0.72 -> 0.22 -> 0.50 (cursor grabs gold < SLIDE > handle!)
    if lt < 2.2:
        ratio = 0.72
    elif lt < 10.5:
        ratio = lerp(0.72, 0.22, ease((lt - 2.2) / 8.3))
    elif lt < 14.8:
        ratio = lerp(0.22, 0.50, ease((lt - 10.5) / 4.3))
    else:
        ratio = 0.50

    frame = draw_split_caliper(
        plates["s2a_wick"], plates["s2a_cuf"], ratio,
        left_label="LEFT: OPEN VIA-IN-PAD (38% VOID)",
        right_label="RIGHT: TYPE VII Cu-VIPPO (3% VOID)",
        left_col=CRIMSON, right_col=EMERALD,
        handle_y=920,
    ).convert("RGBA")
    d = ImageDraw.Draw(frame, "RGBA")

    # Top dark fade + crisp title
    for y in range(0, 260):
        a = int(235 * (1.0 - y / 260.0))
        d.line([(0, y), (W, y)], fill=BG_DARK + (a,))
    d.text((40, 114), "400x SPLIT-CALIPER PROOF:", font=F("heavy", 44), fill=WHITE + (255,))
    d.text((40, 168), "38% HOLLOW -> 3% SOLID (-12.7x!)", font=F("heavy", 40), fill=EMERALD + (255,))

    # Bottom side-by-side Spec Comparison Cards (y = 1365..1575)
    draw_glass_card(d, [40, 1365, 526, 1575], radius=16, bg=(26, 12, 18, 240), border=CRIMSON, border_alpha=215, bw=2)
    d.text((62, 1384), "REV A · OPEN VIA-IN-PAD", font=F("bold", 22), fill=CRIMSON + (255,))
    d.text((62, 1422), "Unfilled 0.10mm · AR 1.10:1", font=F("mono", 18), fill=WHITE + (235,))
    d.text((62, 1456), "Voids: 38% (FAIL >25%)", font=F("mono", 19), fill=CRIMSON + (255,))
    d.text((62, 1492), "Standoff: 148 um (Collapsed)", font=F("mono", 18), fill=AMBER + (245,))
    d.text((62, 1528), "WP-023 Risk: 100.0 / 100", font=F("bold", 19), fill=CRIMSON + (255,))

    draw_glass_card(d, [554, 1365, W - 40, 1575], radius=16, bg=(10, 26, 22, 240), border=EMERALD, border_alpha=225, bw=2)
    d.text((576, 1384), "REV B · TYPE VII Cu-VIPPO", font=F("bold", 22), fill=EMERALD + (255,))
    d.text((576, 1422), "Staggered Cu · AR 0.75:1", font=F("mono", 18), fill=WHITE + (235,))
    d.text((576, 1456), "Voids: 3% (-12.7x PASS!)", font=F("mono", 19), fill=EMERALD + (255,))
    d.text((576, 1492), "Standoff: 226 um (Full Ball)", font=F("mono", 18), fill=CYAN + (245,))
    d.text((576, 1528), "WP-023 Risk: 7.1 / 100 (-14x)", font=F("bold", 19), fill=EMERALD + (255,))

    # Live cursor dragging < SLIDE > handle!
    hx = int(ratio * W)
    if 1.0 < lt < 15.8:
        if lt < 2.2:
            eu = ease((lt - 1.0) / 1.2)
            draw_cursor(d, lerp(820, hx, eu), lerp(1120, 920, eu), clicking=False)
        elif lt < 14.9:
            draw_cursor(d, hx, 920, clicking=True)
        else:
            eu = ease((lt - 14.9) / 0.9)
            draw_cursor(d, lerp(hx, 760, eu), lerp(920, 1180, eu), clicking=False)

    return frame.convert("RGB")


# ===========================================================================
# SHOT 7 (196.5 -> 218.5s): BGA VIPPO DFM SURVIVAL CHEATSHEET
# ===========================================================================
CHEAT_ROWS = [
    ("BGA PITCH <= 0.5mm", "IPC-4761 Type VII VIPPO", "Dogbone (<0.15mm fail)"),
    ("MICROVIA FILL TYPE", "Solid Cu-Fill + Cap", "Open / Epoxy-only"),
    ("CAP PLANARITY", "<= 5 um Flat ENIG Cap", "> 25 um Dimple Void"),
    ("ASPECT RATIO (AR)", "<= 0.80:1 (0.075mm Diel)", ">= 1.0:1 Plating Void"),
    ("MULTI-TIER LAYOUT", "Staggered + Low-CTE", "2-3 Tier Stacked Crack"),
]

def render_shot7_cheatsheet(lt, dur, plates):
    bg = apply_vignette(plates["s1_macro"], 0.52).convert("RGBA")
    # Darken slightly for crystal-clear bookmark table legibility
    tint = Image.new("RGBA", (W, H), (6, 10, 18, 125))
    frame = Image.alpha_composite(bg, tint)
    d = ImageDraw.Draw(frame, "RGBA")

    d.text((40, 114), "BGA VIPPO DFM CHEATSHEET", font=F("heavy", 45), fill=WHITE + (255,))
    d.text((40, 170), "SCREENSHOT & SAVE BEFORE GERBER RELEASE!", font=F("bold", 26), fill=GOLD + (255,))

    # Compact crisp 5-row table (y = 755..1400)
    tx0, ty0, tx1, ty1 = 40, 755, W - 40, 1400
    draw_glass_card(d, [tx0, ty0, tx1, ty1], radius=20, bg=(8, 13, 24, 242), border=GOLD, border_alpha=215, bw=2)

    d.rounded_rectangle([tx0 + 14, ty0 + 14, tx1 - 14, ty0 + 70], radius=10, fill=(20, 30, 50, 255))
    d.text((tx0 + 26, ty0 + 30), "PARAMETER", font=F("mono", 18), fill=CYAN + (255,))
    d.text((tx0 + 320, ty0 + 30), "SAFE TARGET", font=F("mono", 18), fill=EMERALD + (255,))
    d.text((tx0 + 662, ty0 + 30), "DANGER ZONE", font=F("mono", 18), fill=CRIMSON + (255,))

    ry = ty0 + 86
    for idx, (param, safe, danger) in enumerate(CHEAT_ROWS):
        vis = ease_out((lt - idx * 1.3) / 0.65)
        if vis <= 0.01:
            continue
        sx = int((1.0 - vis) * 44)
        bg_r = (14, 22, 36, 246) if idx % 2 == 0 else (11, 17, 29, 246)
        d.rounded_rectangle([tx0 + 14 + sx, ry, tx1 - 14 + sx, ry + 92], radius=10,
                            fill=bg_r, outline=(42, 58, 86, 180), width=1)
        d.text((tx0 + 26 + sx, ry + 33), param, font=F("bold", 19), fill=WHITE + (255,))
        d.text((tx0 + 320 + sx, ry + 34), safe, font=F("mono", 17), fill=EMERALD + (255,))
        d.text((tx0 + 662 + sx, ry + 34), danger, font=F("mono", 16), fill=CRIMSON + (255,))
        ry += 106

    # CTA Banner (y = 1426..1566)
    draw_glass_card(d, [40, 1426, W - 40, 1566], radius=16, bg=(10, 26, 24, 244), border=EMERALD, border_alpha=230, bw=2)
    d.text((66, 1446), "INTERACTIVE 3D CASE LAB · PCB ENGINEERING TOOLKIT 3D v10", font=F("mono", 17), fill=CYAN + (245,))
    d.text((66, 1480), "OPEN CASE-09 (EXT-HDI-BGA): AUDIT YOUR BGA VIPPO!", font=F("heavy", 24), fill=WHITE + (255,))
    d.text((66, 1520), "REV A 38% VOID / RISK 100 -> REV B 3% VOID / RISK 7.1 (-14.1x)", font=F("mono", 17), fill=GOLD + (250,))

    return frame.convert("RGB")
