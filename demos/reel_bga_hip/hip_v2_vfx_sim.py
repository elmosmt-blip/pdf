"""
Cinema-Interactive v6.0 Real-Lab VFX, IPC-WP-023 Reliability Scope & HUD Engine
Reel #15 v3 — 0.5 mm BGA Head-in-Pillow (HiP) & Stacked Microvia Thermal Stress (CASE-15)
100% synced to src/engine/calculators/ext_hdi_bga.js
(0.5 mm 20x20 BGA, 0.10 mm uVia / 0.075 mm buildup = AR 0.75:1, IPC-WP-023 / IPC-2226A / IPC-4761 VII).
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920

# Cinema-Interactive v6.0 Dark-Glass Broadcast Palette
C_BG_CARD  = (10, 16, 30, 232)
C_BG_PILL  = (12, 20, 36, 238)
C_BORDER   = (58, 92, 140, 190)
C_WHITE    = (244, 248, 255)
C_MUTED    = (168, 186, 214)
C_CYAN     = (56, 218, 255)
C_GOLD     = (250, 204, 68)
C_AMBER    = (248, 164, 42)
C_RED      = (255, 76, 98)
C_GREEN    = (34, 236, 152)

_FONT_CACHE = {}
_SCRIM_CACHE = {}


def fnt(name, size):
    key = (name, size)
    if key not in _FONT_CACHE:
        paths = {
            "bold":  "/tmp/ttf/Inter-Bold.ttf",
            "semi":  "/tmp/ttf/Inter-SemiBold.ttf",
            "reg":   "/tmp/ttf/Inter-Regular.ttf",
            "mbold": "/tmp/ttf/JetBrainsMono-Bold.ttf",
            "mreg":  "/tmp/ttf/JetBrainsMono-Regular.ttf",
        }
        try:
            _FONT_CACHE[key] = ImageFont.truetype(paths[name], size)
        except Exception:
            _FONT_CACHE[key] = ImageFont.load_default()
    return _FONT_CACHE[key]


def ease_out_cubic(x):
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def ease_in_out(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def lerp(a, b, t):
    return a + (b - a) * max(0.0, min(1.0, t))


def load_plate(path):
    im = Image.open(path).convert("RGB")
    if im.size != (W, H):
        im = im.resize((W, H), Image.LANCZOS)
    return im


def ken_burns(img, t_norm, z0=1.0, z1=1.04, dx0=0.0, dx1=0.0, dy0=0.0, dy1=0.0):
    z = lerp(z0, z1, ease_in_out(t_norm))
    dx = lerp(dx0, dx1, ease_in_out(t_norm))
    dy = lerp(dy0, dy1, ease_in_out(t_norm))
    cw = W / z
    ch = H / z
    cx = W * 0.5 + dx
    cy = H * 0.5 + dy
    x0 = max(0.0, min(W - cw, cx - cw * 0.5))
    y0 = max(0.0, min(H - ch, cy - ch * 0.5))
    return img.transform((W, H), Image.Transform.EXTENT, (x0, y0, x0 + cw, y0 + ch), Image.BILINEAR)


def add_cinematic_scrim(base_rgb, top_h=270, bot_h=530, top_a=0.76, bot_a=0.88):
    key = (top_h, bot_h, round(top_a, 3), round(bot_a, 3))
    scrim = _SCRIM_CACHE.get(key)
    if scrim is None:
        alpha = np.zeros((H, W), dtype=np.uint8)
        if top_h > 0:
            g = (np.linspace(top_a, 0.0, top_h, dtype=np.float32) * 255.0).astype(np.uint8)
            alpha[:top_h, :] = g[:, None]
        if bot_h > 0:
            g = (np.linspace(0.0, bot_a, bot_h, dtype=np.float32) * 255.0).astype(np.uint8)
            alpha[H - bot_h:, :] = g[:, None]
        scrim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        scrim.putalpha(Image.fromarray(alpha, "L"))
        _SCRIM_CACHE[key] = scrim
    out = base_rgb.copy()
    out.paste(scrim, (0, 0), scrim)
    return out


def composite_ov(frame_rgb, ov_rgba):
    frame_rgb.paste(ov_rgba, (0, 0), ov_rgba)
    return frame_rgb


def rrect(draw, box, r=18, fill=C_BG_CARD, outline=C_BORDER, width=2):
    draw.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def pill(draw, cx, cy, text, font, fg=C_WHITE, bg=C_BG_PILL, border=C_CYAN, px=20, py=9, radius=14, width=2):
    bb = draw.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    x0 = int(cx - tw / 2 - px)
    y0 = int(cy - th / 2 - py)
    x1 = int(cx + tw / 2 + px)
    y1 = int(cy + th / 2 + py)
    draw.rounded_rectangle((x0, y0, x1, y1), radius=radius, fill=bg, outline=border, width=width)
    draw.text((x0 + px - bb[0], y0 + py - bb[1]), text, font=font, fill=fg)
    return (x0, y0, x1, y1)


def draw_top_header(draw, kicker, title, badge_text, badge_color=C_CYAN):
    f_k = fnt("mbold", 22)
    bb = draw.textbbox((0, 0), kicker, font=f_k)
    kw = bb[2] - bb[0]
    draw.rounded_rectangle((46, 68, 46 + kw + 34, 114), radius=12,
                           fill=(10, 20, 38, 234), outline=(*badge_color, 210), width=2)
    draw.text((63, 78), kicker, font=f_k, fill=badge_color)

    f_b = fnt("mbold", 21)
    bb2 = draw.textbbox((0, 0), badge_text, font=f_b)
    bw = bb2[2] - bb2[0]
    draw.rounded_rectangle((W - 46 - bw - 32, 68, W - 46, 114), radius=12,
                           fill=(14, 22, 38, 234), outline=(*C_GOLD, 200), width=2)
    draw.text((W - 46 - bw - 16, 78), badge_text, font=f_b, fill=C_GOLD)

    draw.text((48, 128), title, font=fnt("bold", 43), fill=C_WHITE)


def draw_caption_bar(draw, text, y=1818):
    if not text:
        return
    f_c = fnt("semi", 30)
    words = text.split()
    lines, cur = [], ""
    for w in words:
        cand = (cur + " " + w).strip()
        if len(cand) <= 44:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    lines = lines[:2]

    lh = 38
    max_w = max(draw.textbbox((0, 0), ln, font=f_c)[2] for ln in lines)
    box_w = min(W - 64, max_w + 52)
    box_h = len(lines) * lh + 26
    x0 = (W - box_w) // 2
    y0 = y - box_h // 2
    draw.rounded_rectangle((x0, y0, x0 + box_w, y0 + box_h), radius=16,
                           fill=(6, 10, 20, 230), outline=(72, 114, 174, 180), width=2)
    for i, ln in enumerate(lines):
        bb = draw.textbbox((0, 0), ln, font=f_c)
        tw = bb[2] - bb[0]
        draw.text(((W - tw) // 2, y0 + 13 + i * lh - bb[1] // 2), ln, font=f_c, fill=C_WHITE)


def wp023_risk_curve(ar, cte_z, tiers, arrangement, fill_type, reflows):
    """Exact mirror of src/engine/calculators/ext_hdi_bga.js IPC-WP-023 riskScore(ar)."""
    cte_cu = 17.0
    cte_below = cte_z * 0.45
    z_strain = (((cte_below - cte_cu) * 145.0 + (cte_z - cte_cu) * 90.0) * 1e-6) * 100.0
    if arrangement == "Staggered":
        stack_m = 1.0 + (tiers - 1) * 0.14
    else:
        stack_m = {1: 1.0, 2: 1.62, 3: 2.75}.get(tiers, 3.90)
    if fill_type == "Copper-Filled (Cu)":
        fill_m = 1.0
    elif fill_type == "Epoxy-Filled (VIPPO)":
        fill_m = 1.65 if (arrangement == "Stacked" and tiers >= 2) else 1.15
    else:
        fill_m = 2.20 if (arrangement == "Stacked" and tiers >= 2) else 1.25
    ar_pen = 1.0 if ar <= 0.75 else (1.0 + ((ar - 0.75) ** 1.8) * 3.8)
    cyc_pen = 1.0 + math.log2(max(1, reflows)) * 0.18
    return min(100.0, max(4.0, z_strain * 18.5 * stack_m * fill_m * ar_pen * cyc_pen))


def draw_wp023_scope(draw, box, t_sec, stage="fail", sweep_prog=1.0, show_compare=False):
    """Live IPC-WP-023 Reliability Risk vs Microvia Aspect Ratio (AR 0.40 - 1.20) chart."""
    x0, y0, x1, y1 = box
    rrect(draw, box, r=18, fill=(7, 12, 22, 238), outline=(58, 96, 148, 200), width=2)

    f_h = fnt("mbold", 20)
    f_s = fnt("mreg", 17)
    draw.text((x0 + 20, y0 + 13), "IPC-WP-023 RISK SCORE vs ASPECT RATIO (0.4 - 1.2)", font=f_h, fill=C_CYAN)

    if show_compare:
        tag, tc = "100 -> 6.0 (16.7x)", C_GREEN
    elif stage == "pass":
        tag, tc = "QUALIFIED (6.0/100)", C_GREEN
    elif stage == "eco2":
        tag, tc = "STAGGERED (23.6/100)", C_GREEN
    elif stage == "eco1":
        tag, tc = "WARN (55.4/100)", C_AMBER
    else:
        tag, tc = "CRITICAL (100/100)", C_RED
    bb = draw.textbbox((0, 0), tag, font=f_h)
    draw.text((x1 - 20 - (bb[2] - bb[0]), y0 + 13), tag, font=f_h, fill=tc)

    px0, py0, px1, py1 = x0 + 62, y0 + 48, x1 - 22, y1 - 36
    pw, ph = px1 - px0, py1 - py0

    # Safe / Warn / Fail horizontal bands (opaque dark-glass tints so Pillow Draw doesn't punch alpha=24 holes!)
    y_65 = int(py0 + (1.0 - 0.65) * ph)
    y_38 = int(py0 + (1.0 - 0.38) * ph)
    draw.rectangle((px0, py0, px1, y_65), fill=(36, 15, 24, 244))
    draw.rectangle((px0, y_65, px1, y_38), fill=(34, 26, 15, 244))
    draw.rectangle((px0, y_38, px1, py1), fill=(11, 32, 26, 244))

    for val in (0, 38, 65, 100):
        gy = int(py0 + (1.0 - val / 100.0) * ph)
        draw.line((px0, gy, px1, gy), fill=(46, 66, 98, 150), width=1)
        draw.text((x0 + 12, gy - 9), f"{val:3d}", font=f_s, fill=C_MUTED)

    for ar_v, lbl, col in [(0.40, "0.40", C_MUTED), (0.75, "0.75:1", C_CYAN), (1.00, "1.0 MAX", C_RED), (1.20, "1.20", C_MUTED)]:
        gx = int(px0 + ((ar_v - 0.40) / 0.80) * pw)
        draw.line((gx, py0, gx, py1), fill=(*col, 130), width=2 if ar_v in (0.75, 1.0) else 1)
        draw.text((gx - 22, py1 + 7), lbl, font=f_s, fill=col)

    draw.rectangle((px0, py0, px1, py1), outline=(74, 110, 160, 180), width=1)

    max_ar = 0.40 + 0.80 * max(0.05, min(1.0, sweep_prog))

    def plot(cte_z, tiers, arr, fill, ref, col, w=4):
        pts = []
        for i in range(65):
            ar_v = 0.40 + (i / 64.0) * (max_ar - 0.40)
            rk = wp023_risk_curve(ar_v, cte_z, tiers, arr, fill, ref)
            px = px0 + ((ar_v - 0.40) / 0.80) * pw
            py = py0 + (1.0 - rk / 100.0) * ph
            pts.append((px, py))
        if len(pts) > 1:
            draw.line(pts, fill=col, width=w, joint="curve")
        # Operating point dot at AR = 0.75
        if max_ar >= 0.75:
            rk0 = wp023_risk_curve(0.75, cte_z, tiers, arr, fill, ref)
            dx = int(px0 + ((0.75 - 0.40) / 0.80) * pw)
            dy = int(py0 + (1.0 - rk0 / 100.0) * ph)
            draw.ellipse((dx - 6, dy - 6, dx + 6, dy + 6), fill=col[:3], outline=C_WHITE, width=2)
            return (dx, dy, rk0)
        return None

    if show_compare:
        p_f = plot(75, 3, "Stacked",   "Conformal Plated",   6, (255, 76, 98, 225), w=4)
        p_p = plot(40, 2, "Staggered", "Copper-Filled (Cu)", 3, (34, 236, 152, 248), w=5)
        if p_f:
            draw.text((p_f[0] + 12, p_f[1] + 6), "REV A: 100.0 FAIL", font=fnt("mbold", 18), fill=C_RED)
        if p_p:
            draw.text((p_p[0] + 12, p_p[1] - 24), "REV B: 6.0 PASS", font=fnt("mbold", 18), fill=C_GREEN)
    elif stage == "fail":
        p_f = plot(75, 3, "Stacked", "Conformal Plated", 6, (255, 76, 98, 248), w=5)
        plot(40, 2, "Staggered", "Copper-Filled (Cu)", 3, (34, 236, 152, 110), w=2)
        if p_f:
            draw.text((p_f[0] + 14, p_f[1] + 8), "3-TIER STACKED = 100!", font=fnt("mbold", 18), fill=C_GOLD)
    elif stage == "eco1":
        plot(75, 3, "Stacked", "Conformal Plated", 6, (255, 76, 98, 95), w=2)
        plot(75, 2, "Stacked", "Epoxy-Filled (VIPPO)", 6, (248, 164, 42, 248), w=5)
    elif stage == "eco2":
        plot(75, 3, "Stacked", "Conformal Plated", 6, (255, 76, 98, 90), w=2)
        plot(75, 2, "Staggered", "Copper-Filled (Cu)", 6, (56, 218, 255, 248), w=5)
    else:
        plot(75, 3, "Stacked", "Conformal Plated", 6, (255, 76, 98, 95), w=2)
        plot(40, 2, "Staggered", "Copper-Filled (Cu)", 3, (34, 236, 152, 250), w=5)


# =============================================================================
# SHOT 1 — ACT 1 HOOK: OPTICAL BGA CORNER <-> 260C REFLOW WARPAGE HEATMAP
# =============================================================================
def render_s1_hook(plate_opt, plate_warp, t, dur, caption=""):
    switch_t = 10.9
    blend = ease_in_out((t - switch_t) / 1.1)
    kb_a = ken_burns(plate_opt, t / dur, 1.00, 1.05, 0, 0, 0, -10)
    if blend <= 0.001:
        frame = kb_a
    elif blend >= 0.999:
        frame = ken_burns(plate_warp, t / dur, 1.00, 1.05, 0, 0, 0, -10)
    else:
        kb_b = ken_burns(plate_warp, t / dur, 1.00, 1.05, 0, 0, 0, -10)
        frame = Image.blend(kb_a, kb_b, blend)

    frame = add_cinematic_scrim(frame, top_h=285, bot_h=550, top_a=0.78, bot_a=0.88)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Expanding 260C corner warpage stress rings radiating from BGA corner (540, 1017)
    if blend > 0.1:
        cx, cy = 540, 1017
        for k in range(4):
            ph = ((t * 0.68) + k * 0.25) % 1.0
            rx = int(46 + ph * 340)
            ry = int(rx * 0.68)
            al = int(195 * (1.0 - ph) * blend)
            col = C_GOLD if ph < 0.35 else C_RED
            d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), outline=(*col, al), width=4 if ph < 0.4 else 3)

        if t >= 12.6:
            a_tag = ease_out_cubic((t - 12.6) / 0.5)
            d.line((560, 995, 745, 770), fill=(*C_GOLD, int(235 * a_tag)), width=3)
            d.ellipse((553, 988, 567, 1002), fill=(*C_GOLD, int(255 * a_tag)))
            pill(d, 800, 742, "CORNER LIFTS @ 260C!", fnt("mbold", 20),
                 fg=C_WHITE, bg=(72, 12, 24, int(240 * a_tag)), border=(*C_RED, int(245 * a_tag)), px=16, py=8)

    draw_top_header(d, "REAL-LAB FA · 0.5 mm BGA & HDI VIPPO",
                    "Passes ICT — Dies in the Field!", "CASE-15 · EXT", C_RED if blend > 0.5 else C_CYAN)

    # Mode switcher pill
    tx0, ty0, tx1, ty1 = 215, 206, 865, 266
    rrect(d, (tx0, ty0, tx1, ty1), r=30, fill=(10, 16, 28, 234), outline=(74, 108, 158, 195), width=2)
    thumb_x0 = int(lerp(tx0 + 6, (tx0 + tx1) // 2 + 4, blend))
    thumb_x1 = thumb_x0 + 312
    d.rounded_rectangle((thumb_x0, ty0 + 6, thumb_x1, ty1 - 6), radius=24,
                        fill=(18, 66, 98, 245) if blend < 0.5 else (112, 20, 38, 245),
                        outline=C_CYAN if blend < 0.5 else C_RED, width=2)
    d.text((tx0 + 64, ty0 + 17), "OPTICAL BGA", font=fnt("mbold", 23), fill=C_WHITE if blend < 0.5 else C_MUTED)
    d.text(((tx0 + tx1) // 2 + 30, ty0 + 17), "260C WARPAGE", font=fnt("mbold", 23), fill=C_WHITE if blend >= 0.5 else C_MUTED)

    # Bottom Baseline Card
    cy0 = 1442
    rrect(d, (46, cy0, W - 46, cy0 + 286), r=22, fill=C_BG_CARD,
          outline=(*C_RED, 220) if blend > 0.5 else C_BORDER, width=3 if blend > 0.5 else 2)
    d.text((74, cy0 + 20), "REV A · 0.5 mm BGA · 3-TIER · CTE 75",
           font=fnt("mbold", 21), fill=C_GOLD)
    st_lbl = "CRITICAL · HiP + WP-023" if blend > 0.5 else "ICT: PASS (25C)"
    pill(d, W - 216, cy0 + 34, st_lbl, fnt("mbold", 19),
         fg=C_RED if blend > 0.5 else C_GREEN,
         bg=(56, 12, 22, 238) if blend > 0.5 else (8, 42, 30, 238),
         border=C_RED if blend > 0.5 else C_GREEN, px=14, py=6, radius=10)

    tiles = [
        ("WP-023 RISK", "100 / 100", "3-TIER STACKED", C_RED),
        ("Z-AXIS STRAIN", "0.76%", "CTE 75 @ 260C", C_RED),
        ("REFLOW CYCLES", "6x LEAD-FREE", "CORNER WARP", C_AMBER),
    ]
    tw = 304
    for i, (k, val, sub, col) in enumerate(tiles):
        bx = 72 + i * (tw + 14)
        by = cy0 + 76
        rrect(d, (bx, by, bx + tw, by + 178), r=16, fill=(12, 18, 32, 235), outline=(*col, 175), width=2)
        d.text((bx + 18, by + 16), k, font=fnt("mbold", 19), fill=C_MUTED)
        d.text((bx + 18, by + 56), val, font=fnt("mbold", 38), fill=col)
        d.text((bx + 18, by + 124), sub, font=fnt("mbold", 19), fill=C_WHITE)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 2 — ACT 2A: 500x DUAL FAILURE METALLOGRAPHY (HiP + 3-TIER STACKED)
# =============================================================================
def render_s2_xsec_physics(plate_xsec, t, dur, caption=""):
    """
    Phase 1 (t < 31s): Focus upper half (dy=-15 -> 0) on Oxidized Head-in-Pillow Crack Seam (y ~ 928)
    Phase 2 (t >= 31s): Smoothly pan downward (z=1.18, dy=+145) to showcase ALL 3 Stacked Microvia Tiers
                        + bottom IPC-WP-023 target-pad separation crack cleanly ABOVE the bottom HUD!
    """
    pan = ease_in_out((t - 30.0) / 3.0)
    z = lerp(1.01, 1.18, pan)
    dy = lerp(-10.0, 210.0, pan)
    frame = ken_burns(plate_xsec, 0.5, z, z, 0, 0, dy, dy)
    frame = add_cinematic_scrim(frame, top_h=245, bot_h=540, top_a=0.78, bot_a=0.90)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    pulse = 0.5 + 0.5 * math.sin(t * 8.5)

    # Phase 1: Oxidized Head-in-Pillow Crescent Seam Callout (y ~ 928 when pan=0)
    if pan < 0.85:
        a1 = (1.0 - pan) * ease_out_cubic(t / 1.2)
        # Animated corner upward warpage lift arrows flanking the upper BGA sphere
        lift_y = int(14 * math.sin(t * 4.5))
        for ax in (210, 870):
            d.line((ax, 760, ax, 520 + lift_y), fill=(*C_AMBER, int(230 * a1)), width=6)
            d.polygon([(ax, 496 + lift_y), (ax - 16, 530 + lift_y), (ax + 16, 530 + lift_y)],
                      fill=(*C_AMBER, int(235 * a1)))
        # Highlight oxidized HiP crack seam
        d.rounded_rectangle((310, 868, 770, 976), radius=14,
                            fill=(255, 60, 82, int((38 + 30 * pulse) * a1)),
                            outline=(*C_RED, int(245 * a1)), width=4)
        pill(d, 540, 1022, "KILLER #1: OXIDIZED HiP CRACK SEAM", fnt("mbold", 21),
             fg=C_WHITE, bg=(74, 12, 24, int(244 * a1)), border=(*C_RED, int(245 * a1)), px=16, py=8)
        pill(d, 210, 456, "260C WARP LIFT", fnt("mbold", 18),
             fg=C_GOLD, bg=(26, 18, 12, int(230 * a1)), border=(*C_AMBER, int(225 * a1)), px=12, py=6)

    # Phase 2: 3-Tier Stacked Conformal Microvia Column + IPC-WP-023 Target-Pad Crack!
    if pan > 0.15:
        a2 = pan
        d.rounded_rectangle((355, 815, 725, 1345), radius=16,
                            fill=(255, 62, 84, int((30 + 26 * pulse) * a2)),
                            outline=(*C_RED, int(240 * a2)), width=4)
        # Opposing Z-axis tensile expansion arrows (+0.76% CTE mismatch!)
        for ax in (250, 830):
            d.line((ax, 960, ax, 835), fill=(*C_GOLD, int(235 * a2)), width=5)
            d.polygon([(ax, 815), (ax - 14, 845), (ax + 14, 845)], fill=(*C_GOLD, int(240 * a2)))
            d.line((ax, 1170, ax, 1295), fill=(*C_GOLD, int(235 * a2)), width=5)
            d.polygon([(ax, 1315), (ax - 14, 1285), (ax + 14, 1285)], fill=(*C_GOLD, int(240 * a2)))
        pill(d, 540, 768, "KILLER #2: 3-TIER STACKED MICROVIAS", fnt("mbold", 21),
             fg=C_WHITE, bg=(74, 12, 24, int(244 * a2)), border=(*C_RED, int(245 * a2)), px=16, py=8)
        pill(d, 540, 1300, "0.76% Z-STRAIN -> WEAK-INTERFACE CRACK!", fnt("mbold", 20),
             fg=C_GOLD, bg=(18, 16, 28, int(242 * a2)), border=(*C_GOLD, int(240 * a2)), px=16, py=7)

    draw_top_header(d, "500x IPC-TM-650 METALLOGRAPHY · CORNER JOINT",
                    "Head-in-Pillow + 3-Tier Stacked Crack", "REV A · FAIL", C_RED)

    # Bottom live IPC-WP-023 Scope
    sweep = 0.45 + 0.55 * ease_out_cubic((t - 30.0) / 5.0) if t >= 30.0 else 0.45 * ease_out_cubic(t / 4.0)
    draw_wp023_scope(d, (46, 1392, W - 46, 1744), t, stage="fail", sweep_prog=sweep)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 3 — ACT 2B: 55-DEGREE OBLIQUE 3D AXI X-RAY TOMOGRAPHY
# =============================================================================
def render_s3_xray(plate_xray, t, dur, caption=""):
    frame = ken_burns(plate_xray, t / dur, 1.00, 1.06, 0, -10, 0, 18)
    frame = add_cinematic_scrim(frame, top_h=275, bot_h=480, top_a=0.80, bot_a=0.90)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Inspection reticles over foreground corner double-peanut HiP balls vs interior fused balls
    pulse = int(4 * math.sin(t * 7.0))
    hip_pts = [(375, 1425), (242, 1280), (566, 1320), (425, 1185)]
    for i, (cx, cy) in enumerate(hip_pts):
        a = ease_out_cubic((t - 0.6 - i * 0.4) / 0.5)
        if a > 0:
            r = 76 + pulse
            d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(*C_RED, int(240 * a)), width=4)
    pill(d, 385, 1082, "DOUBLE-PEANUT HiP DETECTED!", fnt("mbold", 21),
         fg=C_WHITE, bg=(74, 12, 24, 242), border=C_RED, px=16, py=8)

    # Clean interior coalesced ball callout
    d.ellipse((636 - 68, 868 - 68, 636 + 68, 868 + 68), outline=C_GREEN, width=4)
    pill(d, 745, 762, "INTERIOR: FUSED OK", fnt("mbold", 20),
         fg=C_GREEN, bg=(8, 40, 28, 238), border=C_GREEN, px=14, py=7)

    draw_top_header(d, "INDUSTRIAL 55 deg OBLIQUE 3D AXI X-RAY",
                    "Why 2D X-Ray Misses Head-in-Pillow", "IPC-7095", C_CYAN)

    # Bottom 2D vs 3D Diagnostic Comparison Card
    cy0 = 1488
    rrect(d, (46, cy0, W - 46, cy0 + 252), r=22, fill=C_BG_CARD, outline=(*C_CYAN, 200), width=2)
    d.text((74, cy0 + 18), "FACTORY TEST BLIND SPOT vs OBLIQUE 3D AXI", font=fnt("mbold", 21), fill=C_GOLD)
    cols = [
        ("25C ICT / TEST", "FALSE PASS", "OXIDE TOUCHES", C_AMBER),
        ("2D NADIR X-RAY", "BLIND", "LOOKS ROUND", C_RED),
        ("55 deg 3D AXI", "CAUGHT!", "DOUBLE-PEANUT", C_GREEN),
    ]
    for i, (k, v, sub, col) in enumerate(cols):
        bx = 72 + i * 315
        rrect(d, (bx, cy0 + 62, bx + 300, cy0 + 230), r=16, fill=(10, 18, 32, 238), outline=(*col, 185), width=2)
        d.text((bx + 16, cy0 + 76), k, font=fnt("mbold", 19), fill=C_MUTED)
        d.text((bx + 16, cy0 + 116), v, font=fnt("mbold", 34), fill=col)
        d.text((bx + 16, cy0 + 176), sub, font=fnt("mbold", 18), fill=C_WHITE)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 4 — ACT 3: 3 DEADLY BGA & MICROVIA TRAPS TURRET
# =============================================================================
def render_s4_traps(plates, t, dur, caption=""):
    """
    plates = (dye_pry, xsec_fail)
    Synced to vo_03_traps.wav pauses:
      - Trap 1 (0.0  .. 17.6s): Red Dye-and-Pry (ICT + 2D X-Ray alone miss 90-100% cracked corner balls)
      - Trap 2 (17.6 .. 33.8s): Cu-Filling 3-Tier Stacked without unstacking (Risk 57.0 -> STILL CRITICAL!)
      - Trap 3 (33.8 .. dur):   Microvia Aspect Ratio > 1.0:1 (0.12 mm / 0.10 mm = 1.20:1 -> PLATING VOID!)
    """
    if t < 17.6:
        idx = 0
        lt = t / 17.6
        base = ken_burns(plates[0], lt, 1.00, 1.07, -15, -30, -20, -35)
        trap_title = "TRAP 1: TRUSTING 25C ICT & 2D X-RAY"
        trap_sub   = "IPC-TM-650 2.4.53 DYE-AND-PRY: 100% RED CORNER STAIN!"
        metrics    = [("CORNER STAIN", "90 - 100%", C_RED), ("25C ICT RESULT", "FALSE PASS", C_AMBER), ("FIELD RESULT", "LATENT OPEN", C_RED)]
    elif t < 33.8:
        idx = 1
        lt = (t - 17.6) / 16.2
        # Pan right onto the 3-tier stacked microvia column!
        base = ken_burns(plates[1], lt, 1.18, 1.25, 0, 0, 165, 200)
        trap_title = "TRAP 2: CU-FILLING 3-TIER STACKED"
        trap_sub   = "SOLID CU FILL STILL FAILS IPC-WP-023 AT >=3 TIERS!"
        metrics    = [("STACKED TIERS", "3 VERTICAL", C_RED), ("WP-023 RISK", "57.0 / 100", C_RED), ("VERDICT", "CRITICAL FAIL", C_RED)]
    else:
        idx = 2
        lt = (t - 33.8) / max(1.0, dur - 33.8)
        base = ken_burns(plates[1], lt, 1.28, 1.38, 0, 0, 120, 155)
        trap_title = "TRAP 3: ASPECT RATIO > 1.0:1 (1.20:1)"
        trap_sub   = "0.12 mm BUILD-UP / 0.10 mm DRILL STARVES BOTTOM CU!"
        metrics    = [("ASPECT RATIO", "1.20 : 1", C_RED), ("IPC-2226A MAX", "1.00 : 1", C_GOLD), ("DEFECT", "TARGET VOID!", C_RED)]

    frame = add_cinematic_scrim(base, top_h=285, bot_h=540, top_a=0.80, bot_a=0.90)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    pulse = 0.5 + 0.5 * math.sin(t * 9.0)
    if idx == 0:
        d.rounded_rectangle((115, 290, 620, 880), radius=24,
                            fill=(255, 42, 68, int(24 + 22 * pulse)), outline=C_RED, width=5)
        pill(d, 370, 922, "CRIMSON DYE = PRE-EXISTING HiP CRACK", fnt("mbold", 20),
             fg=C_WHITE, bg=(74, 12, 24, 244), border=C_GOLD, px=16, py=8)
    elif idx == 1:
        d.rounded_rectangle((348, 635, 732, 1345), radius=18,
                            fill=(255, 62, 82, int(28 + 26 * pulse)), outline=C_RED, width=5)
        pill(d, 540, 985, "3-TIER STACK = IPC-WP-023 FAIL!", fnt("mbold", 22),
             fg=C_GOLD, bg=(72, 12, 24, 244), border=C_RED, px=18, py=9)
    else:
        # Aspect ratio H / D caliper lines snapped precisely onto Tier 1 laser microvia opening & depth!
        d.line((388, 895, 692, 895), fill=C_CYAN, width=5)
        d.line((388, 880, 388, 910), fill=C_CYAN, width=4)
        d.line((692, 880, 692, 910), fill=C_CYAN, width=4)
        d.line((735, 895, 735, 1188), fill=C_RED, width=5)
        d.line((718, 895, 752, 895), fill=C_RED, width=4)
        d.line((718, 1188, 752, 1188), fill=C_RED, width=4)
        pill(d, 540, 845, "D = 0.10 mm LASER DRILL", fnt("mbold", 20), fg=C_CYAN, bg=(8, 28, 48, 244), border=C_CYAN, px=14, py=6)
        pill(d, 875, 1042, "H = 0.12 mm", fnt("mbold", 20), fg=C_RED, bg=(70, 12, 24, 244), border=C_RED, px=14, py=7)
        pill(d, 540, 1255, "H / D = 1.20:1 -> PLATING STARVED!", fnt("mbold", 21), fg=C_GOLD, bg=(72, 12, 24, 246), border=C_RED, px=16, py=8)

    draw_top_header(d, "FAILURE ANALYSIS AUTOPSY · 3 HDI TRAPS",
                    "What Breaks Fine-Pitch 0.5 mm BGA", f"TRAP {idx + 1} / 3", C_RED)

    for i, lbl in enumerate(["1. DYE & PRY", "2. 3-TIER STACK", "3. AR > 1.0:1"]):
        bx = 48 + i * 334
        act = (i == idx)
        rrect(d, (bx, 206, bx + 318, 254), r=12,
              fill=(72, 16, 28, 242) if act else (14, 22, 36, 212),
              outline=C_RED if act else (58, 78, 110, 160), width=3 if act else 1)
        d.text((bx + 26, 218), lbl, font=fnt("mbold", 21), fill=C_WHITE if act else C_MUTED)

    cy0 = 1446
    rrect(d, (46, cy0, W - 46, cy0 + 292), r=22, fill=C_BG_CARD, outline=(*C_RED, 225), width=3)
    d.text((74, cy0 + 20), trap_title, font=fnt("bold", 33), fill=C_WHITE)
    d.text((74, cy0 + 66), trap_sub, font=fnt("mbold", 20), fill=C_GOLD)

    for i, (k, v, col) in enumerate(metrics):
        bx = 74 + i * 314
        rrect(d, (bx, cy0 + 112, bx + 298, cy0 + 264), r=16, fill=(12, 18, 32, 238), outline=(*col, 185), width=2)
        d.text((bx + 18, cy0 + 128), k, font=fnt("mbold", 19), fill=C_MUTED)
        d.text((bx + 18, cy0 + 174), v, font=fnt("mbold", 35), fill=col)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 5 — ACT 4A: LIVE 3-STEP ECO WORKSTATION (1:1 CASE-15 SYNC)
# =============================================================================
ECO_STAGES = [
    {
        "t0": 0.0, "label": "REV A", "status": "CRITICAL", "col": C_RED,
        "desc": "3-TIER STACKED · CONFORMAL · CTE 75 · 6x REFLOW",
        "risk": 100.0, "strain": 0.76, "ar": 0.75,
        "warn": "FAIL: 3-TIER STACKED IPC-WP-023 + HIGH CTE WARP",
        "stage": "fail", "blend": 0.0,
    },
    {
        "t0": 8.6, "label": "ECO #1", "status": "WARN", "col": C_AMBER,
        "desc": "2-TIER STACKED · EPOXY VIPPO · CTE 75 · 6x REFLOW",
        "risk": 55.4, "strain": 0.76, "ar": 0.75,
        "warn": "WARN: RISK 55.4/100 · STACKED NEEDS CU FILL + IST",
        "stage": "eco1", "blend": 0.25,
    },
    {
        "t0": 23.6, "label": "ECO #2", "status": "PASS (uVIA)", "col": C_CYAN,
        "desc": "2-TIER STAGGERED · CU-FILLED · CTE 75 · 6x REFLOW",
        "risk": 23.6, "strain": 0.76, "ar": 0.75,
        "warn": "4.2x RISK DROP! STAGGERED OK — CTE 75 STILL WARPS",
        "stage": "eco2", "blend": 0.65,
    },
    {
        "t0": 47.6, "label": "REV B", "status": "PASS · OK", "col": C_GREEN,
        "desc": "2-TIER STAGGERED · CU-FILL · CTE 40 · 3x + N2",
        "risk": 6.0, "strain": 0.22, "ar": 0.75,
        "warn": "16.7x RISK DROP! VIPPO TYPE VII · QUALIFIED PASS",
        "stage": "pass", "blend": 1.0,
    },
]


def render_s5_eco_workstation(plate_fail, plate_pass, t, dur, caption=""):
    """Pixel-locked 500x morph from Rev A (HiP + 3-Tier Stacked) -> Rev B (Coalesced + 2-Tier Staggered Cu)."""
    cur_idx = 0
    for i, st in enumerate(ECO_STAGES):
        if t >= st["t0"]:
            cur_idx = i
    st = ECO_STAGES[cur_idx]
    prev = ECO_STAGES[max(0, cur_idx - 1)]
    tr = ease_in_out((t - st["t0"]) / 1.1) if cur_idx > 0 else 1.0

    b_val = lerp(prev["blend"], st["blend"], tr)
    im_a = ken_burns(plate_fail, t / dur, 1.00, 1.03, 0, 0, 18, 28)
    if b_val <= 0.001:
        frame = im_a
    elif b_val >= 0.999:
        frame = ken_burns(plate_pass, t / dur, 1.00, 1.03, 0, 0, 18, 28)
    else:
        im_b = ken_burns(plate_pass, t / dur, 1.00, 1.03, 0, 0, 18, 28)
        frame = Image.blend(im_a, im_b, b_val)

    frame = add_cinematic_scrim(frame, top_h=300, bot_h=650, top_a=0.80, bot_a=0.92)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Active visual annotations over the 500x metallography cross-section
    if cur_idx == 2:
        pill(d, 540, 1185, "STAGGERED CU-FILLED VIPPO (AR 0.75:1)", fnt("mbold", 20),
             fg=C_CYAN, bg=(8, 30, 48, 240), border=C_CYAN, px=16, py=8)
    elif cur_idx == 3:
        pill(d, 540, 745, "100% COALESCED SAC305 (0 CRACKS)", fnt("mbold", 21),
             fg=C_GREEN, bg=(8, 42, 30, 244), border=C_GREEN, px=16, py=8)
        pill(d, 540, 1210, "2-TIER STAGGERED SOLID CU FILL", fnt("mbold", 21),
             fg=C_GREEN, bg=(8, 42, 30, 244), border=C_GREEN, px=16, py=8)

    draw_top_header(d, "PCB ENGINEERING TOOLKIT 3D · LIVE ECO",
                    "3-Step BGA HiP + HDI Microvia Fix", f"{st['label']} · {st['status']}", st["col"])

    for i, s_item in enumerate(ECO_STAGES):
        bx = 46 + i * 251
        is_cur = (i == cur_idx)
        is_done = (i < cur_idx)
        bg = (*s_item["col"], 55) if is_cur else ((16, 42, 32, 222) if is_done else (12, 18, 32, 218))
        bdr = s_item["col"] if is_cur else (C_GREEN if is_done else (58, 78, 110, 160))
        rrect(d, (bx, 206, bx + 236, 260), r=14, fill=bg, outline=bdr, width=3 if is_cur else 2)
        d.text((bx + 22, 219), s_item["label"], font=fnt("mbold", 23), fill=C_WHITE if (is_cur or is_done) else C_MUTED)
        dot_c = s_item["col"] if is_cur else (C_GREEN if is_done else (90, 110, 140))
        d.ellipse((bx + 196, 223, bx + 216, 243), fill=dot_c)

    cur_rk = lerp(prev["risk"],   st["risk"],   tr)
    cur_zs = lerp(prev["strain"], st["strain"], tr)

    cy0 = 1286
    rrect(d, (46, cy0, W - 46, cy0 + 462), r=24, fill=C_BG_CARD, outline=(*st["col"], 225), width=3)
    d.text((74, cy0 + 18), st["desc"], font=fnt("mbold", 21), fill=C_WHITE)

    kpis = [
        ("WP-023 RISK", f"{cur_rk:.1f} / 100",
         "16.7x DROP!" if cur_idx == 3 else ("4.2x DROP" if cur_idx == 2 else ("WARN" if cur_idx == 1 else "CRITICAL")),
         C_GREEN if cur_idx >= 2 else (C_AMBER if cur_idx == 1 else C_RED)),
        ("Z-AXIS STRAIN", f"{cur_zs:.2f}%",
         "3.5x LOWER!" if cur_idx == 3 else "CTE 75 HIGH",
         C_GREEN if cur_idx == 3 else C_RED),
        ("uVIA ASPECT", "0.75 : 1",
         "<= 0.80 OK", C_GREEN),
    ]
    for i, (k, val, sub, col) in enumerate(kpis):
        bx = 72 + i * 315
        by = cy0 + 58
        rrect(d, (bx, by, bx + 300, by + 144), r=16, fill=(10, 16, 28, 242), outline=(*col, 190), width=2)
        d.text((bx + 16, by + 12), k, font=fnt("mbold", 19), fill=C_MUTED)
        d.text((bx + 16, by + 44), val, font=fnt("mbold", 36), fill=col)
        d.text((bx + 16, by + 104), sub, font=fnt("mbold", 18), fill=C_WHITE)

    wy0 = cy0 + 214
    rrect(d, (72, wy0, W - 72, wy0 + 48), r=12,
          fill=(10, 44, 32, 242) if cur_idx >= 2 else ((58, 36, 10, 240) if cur_idx == 1 else (62, 12, 22, 242)),
          outline=st["col"], width=2)
    d.text((92, wy0 + 12), st["warn"], font=fnt("mbold", 20), fill=st["col"])

    draw_wp023_scope(d, (72, cy0 + 272, W - 72, cy0 + 444), t, stage=st["stage"], sweep_prog=1.0)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 6 — ACT 4B: 500x PIXEL-LOCKED SPLIT-CALIPER METALLOGRAPHY PROOF
# =============================================================================
def render_s6_split_caliper(plate_fail, plate_pass, t, dur, caption=""):
    if t < 2.2:
        sx = lerp(0.24, 0.76, ease_in_out(t / 2.2))
    elif t < 10.5:
        sx = 0.50 + 0.28 * math.cos((t - 2.2) * 0.85)
    else:
        sx = lerp(0.50 + 0.28 * math.cos(8.3 * 0.85), 0.50, ease_in_out((t - 10.5) / 2.5))
    split_x = int(W * sx)

    im_l = ken_burns(plate_fail, t / dur, 1.00, 1.03, 0, 0, 0, 0)
    im_r = ken_burns(plate_pass, t / dur, 1.00, 1.03, 0, 0, 0, 0)
    comp = im_r.copy()
    comp.paste(im_l.crop((0, 0, split_x, H)), (0, 0))
    frame = add_cinematic_scrim(comp, top_h=275, bot_h=545, top_a=0.78, bot_a=0.90)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    d.line((split_x, 210, split_x, 1380), fill=(*C_GOLD, 95), width=12)
    d.line((split_x, 210, split_x, 1380), fill=C_WHITE, width=4)
    hy = 835
    d.ellipse((split_x - 32, hy - 32, split_x + 32, hy + 32), fill=(12, 18, 32, 245), outline=C_GOLD, width=4)
    d.text((split_x - 19, hy - 14), "<->", font=fnt("mbold", 22), fill=C_GOLD)

    pill(d, 232, 246, "REV A: HiP + 3-TIER · FAIL", fnt("mbold", 20),
         fg=C_RED, bg=(64, 12, 22, 242), border=C_RED, px=16, py=8)
    pill(d, W - 250, 246, "REV B: STAGGERED CU · PASS", fnt("mbold", 20),
         fg=C_GREEN, bg=(8, 42, 30, 242), border=C_GREEN, px=16, py=8)

    draw_top_header(d, "500x METALLOGRAPHIC PROOF · SIDE BY SIDE",
                    "HiP + Stacked vs Coalesced + Staggered", "16.7x RISK DROP", C_GREEN)

    draw_wp023_scope(d, (46, 1392, W - 46, 1744), t, show_compare=True)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 7 — ACT 5: 7 BGA HiP & HDI MICROVIA DESIGN RULES + CASE-15 CTA
# =============================================================================
RULES_LIST = [
    ("01", "Never stack 3+ microvia tiers directly beneath critical BGA pads"),
    ("02", "Use 2-tier staggered Cu-filled VIPPO (IPC-4761 Type VII)"),
    ("03", "Hold microvia aspect ratio <= 0.80:1 (IPC-2226A 1.0:1 ceiling)"),
    ("04", "Specify low Z-CTE filled laminate <= 45 ppm/C (Tg >= 170C)"),
    ("05", "Limit lead-free assembly to <= 3 reflows + N2 reflow inerting"),
    ("06", "Mandate 55 deg oblique 3D AXI X-ray & IST coupons on FAI"),
    ("07", "Verify WP-023 risk & Z-strain live in Toolkit 3D v10 -> CASE-15"),
]

# Synced to vo_05_rule.wav natural breath pauses (4.8, 9.9, 14.9, 19.4, 25.2, 30.3, 36.5 s + 0.6s lead)
RULE_CUES = [5.0, 10.2, 15.2, 19.8, 25.5, 30.7, 36.8]


def render_s7_rules(plate_hero, t, dur, caption=""):
    frame = ken_burns(plate_hero, t / dur, 1.00, 1.06, 0, 0, 0, -15)
    frame = frame.point(lambda v: int(v * 0.42))
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    draw_top_header(d, "DESIGN SIGN-OFF CHECKLIST · IPC-7095 / WP-023",
                    "7 Fine-Pitch BGA & HDI Rules", "SAVE THIS", C_GOLD)

    y = 224
    row_h = 172
    for i, (num, txt) in enumerate(RULES_LIST):
        cue = RULE_CUES[i]
        active = t >= cue
        is_latest = active and (i == len(RULES_LIST) - 1 or t < RULE_CUES[i + 1])
        prog = ease_out_cubic((t - cue) / 0.45) if active else 0.0

        fill = (10, 38, 30, 232) if is_latest else ((10, 18, 32, 228) if active else (10, 14, 24, 150))
        bdr  = C_GREEN if is_latest else ((52, 168, 128, 195) if active else (46, 62, 88, 120))
        rrect(d, (46, y, W - 46, y + row_h - 14), r=18, fill=fill, outline=bdr, width=3 if is_latest else 2)

        bx0, by0 = 68, y + 26
        rrect(d, (bx0, by0, bx0 + 82, by0 + 82), r=16,
              fill=(18, 178, 114, int(60 + 170 * prog)) if active else (24, 34, 52, 200),
              outline=C_GREEN if active else (80, 98, 130), width=2)
        d.text((bx0 + 17, by0 + 19), "OK" if active else num, font=fnt("mbold", 34),
               fill=C_WHITE if active else C_MUTED)

        f_r = fnt("semi", 31)
        words = txt.split()
        l1, l2 = "", ""
        for w in words:
            if len((l1 + " " + w).strip()) <= 36 and not l2:
                l1 = (l1 + " " + w).strip()
            else:
                l2 = (l2 + " " + w).strip()
        tx = 174
        col_t = C_WHITE if active else (140, 156, 182)
        if l2:
            d.text((tx, y + 26), l1, font=f_r, fill=col_t)
            d.text((tx, y + 72), l2, font=f_r, fill=col_t)
        else:
            d.text((tx, y + 48), l1, font=f_r, fill=col_t)
        y += row_h

    by = 1456
    rrect(d, (46, by, W - 46, by + 266), r=24, fill=(10, 22, 42, 242), outline=C_CYAN, width=3)
    d.text((80, by + 24), "RUN THIS EXACT CASE LIVE IN 3D:", font=fnt("mbold", 23), fill=C_CYAN)
    d.text((80, by + 64), "PCB Engineering Toolkit 3D v10.0", font=fnt("bold", 42), fill=C_WHITE)
    d.text((80, by + 126), "CASE-15 · BGA Head-in-Pillow & HDI Microvia", font=fnt("mbold", 25), fill=C_GOLD)
    pill(d, 265, by + 206, "RISK: 100 -> 6.0 (16.7x)", fnt("mbold", 22),
         fg=C_GREEN, bg=(8, 42, 30, 242), border=C_GREEN, px=18, py=9)
    pill(d, 745, by + 206, "Z-STRAIN: 0.76 -> 0.22%", fnt("mbold", 22),
         fg=C_CYAN, bg=(8, 32, 52, 242), border=C_CYAN, px=18, py=9)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)
