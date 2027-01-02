"""
Cinema-Interactive v6.0 Real-Lab VFX, SAC305 Reflow Liquidus Scope & HUD Engine
Reel #11 v2 — 0402 / 0201 Chip Tombstoning & IPC-7351B Land Pattern Balance (CASE-11)
100% synced to src/engine/calculators/ext_ipc7351_land_pattern.js
(0402 1005M chip: Rev A Level M 0.65x0.76 mm = 0.494 mm^2 -> ECO #1 Level N 0.363 mm^2
 -> Rev B Level N + tight 0.08/0.05 tol = 0.49x0.58 mm = 0.284 mm^2, -42.5% pad area).
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920

C_BG_CARD  = (10, 16, 30, 236)
C_BG_PILL  = (12, 20, 36, 240)
C_BORDER   = (58, 92, 140, 195)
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
                           fill=(10, 20, 38, 236), outline=(*badge_color, 215), width=2)
    draw.text((63, 78), kicker, font=f_k, fill=badge_color)

    f_b = fnt("mbold", 21)
    bb2 = draw.textbbox((0, 0), badge_text, font=f_b)
    bw = bb2[2] - bb2[0]
    draw.rounded_rectangle((W - 46 - bw - 32, 68, W - 46, 114), radius=12,
                           fill=(14, 22, 38, 236), outline=(*C_GOLD, 205), width=2)
    draw.text((W - 46 - bw - 16, 78), badge_text, font=f_b, fill=C_GOLD)

    draw.text((48, 128), title, font=fnt("bold", 42), fill=C_WHITE)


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
                           fill=(6, 10, 20, 232), outline=(72, 114, 174, 185), width=2)
    for i, ln in enumerate(lines):
        bb = draw.textbbox((0, 0), ln, font=f_c)
        tw = bb[2] - bb[0]
        draw.text(((W - tw) // 2, y0 + 13 + i * lh - bb[1] // 2), ln, font=f_c, fill=C_WHITE)


# =============================================================================
# LIVE SAC305 REFLOW LIQUIDUS PROFILE SCOPE (PAD 1 vs PAD 2 THERMAL LAG)
# =============================================================================
def _reflow_curve(t_s, lag_c=0.0, soak=False):
    """Realistic SAC305 convection reflow profile (100 C -> 245 C peak, liquidus 217 C)."""
    if soak:
        # 60s soak 155..185 C before clean ramp across 217 C
        if t_s < 60:
            base = 110.0 + (t_s / 60.0) * 50.0
        elif t_s < 120:
            base = 160.0 + ((t_s - 60.0) / 60.0) * 28.0
        elif t_s < 165:
            base = 188.0 + ((t_s - 120.0) / 45.0) * 57.0
        else:
            base = 245.0 - ((t_s - 165.0) / 35.0) * 65.0
    else:
        # Fast ramp without soak -> big delta-T across 217 C
        if t_s < 145:
            base = 110.0 + (t_s / 145.0) * 135.0
        else:
            base = 245.0 - ((t_s - 145.0) / 55.0) * 85.0
    return base - lag_c


def draw_reflow_scope(draw, box, t_sec, stage="fail", sweep_prog=1.0, show_compare=False):
    """Live SAC305 Reflow Liquidus Scope (Pad 1 Isolated vs Pad 2 Plane-Connected @ 217 C)."""
    x0, y0, x1, y1 = box
    rrect(draw, box, r=18, fill=(7, 12, 22, 244), outline=(58, 96, 148, 205), width=2)

    f_h = fnt("mbold", 19)
    f_s = fnt("mreg", 17)
    draw.text((x0 + 20, y0 + 13), "SAC305 REFLOW LIQUIDUS PROFILE (217 C)", font=f_h, fill=C_CYAN)

    if show_compare:
        tag, tc = "dT: 18 C -> <1.0 C PASS", C_GREEN
    elif stage == "pass":
        tag, tc = "dT < 1.0 C · <50 PPM", C_GREEN
    elif stage == "eco1":
        tag, tc = "dT = 2.5 C (4-SPOKE)", C_AMBER
    else:
        tag, tc = "dT = 18 C · 1.8s LAG!", C_RED
    bb = draw.textbbox((0, 0), tag, font=f_h)
    draw.text((x1 - 20 - (bb[2] - bb[0]), y0 + 13), tag, font=f_h, fill=tc)

    px0, py0, px1, py1 = x0 + 64, y0 + 48, x1 - 22, y1 - 36
    pw, ph = px1 - px0, py1 - py0

    # Y axis: 100 C bottom to 260 C top; liquidus = 217 C
    def ty(temp_c):
        return py1 - ((max(100.0, min(260.0, temp_c)) - 100.0) / 160.0) * ph

    y_217 = int(ty(217.0))
    draw.rectangle((px0, py0, px1, y_217), fill=(40, 18, 22, 246))   # Molten zone >217 C
    draw.rectangle((px0, y_217, px1, py1), fill=(11, 22, 34, 246))  # Solid paste zone <217 C
    draw.line((px0, y_217, px1, y_217), fill=C_GOLD, width=2)

    for temp_c in (100, 160, 217, 250):
        gy = int(ty(temp_c))
        draw.line((px0, gy, px1, gy), fill=(52, 74, 108, 170), width=1)
        draw.text((x0 + 8, gy - 9), f"{temp_c}C", font=f_s, fill=C_GOLD if temp_c == 217 else C_MUTED)

    for ts, lbl in [(0, "0s"), (60, "60s"), (120, "120s"), (160, "160s"), (200, "200s")]:
        gx = int(px0 + (ts / 200.0) * pw)
        draw.line((gx, py0, gx, py1), fill=(52, 74, 108, 130), width=1)
        draw.text((gx - 14, py1 + 7), lbl, font=f_s, fill=C_MUTED)

    draw.rectangle((px0, py0, px1, py1), outline=(74, 110, 160, 190), width=1)

    max_t = 200.0 * max(0.08, min(1.0, sweep_prog))

    def plot(lag_c, soak, col, w=4):
        pts = []
        for i in range(65):
            ts = (i / 64.0) * max_t
            tc_v = _reflow_curve(ts, lag_c=lag_c, soak=soak)
            pts.append((px0 + (ts / 200.0) * pw, ty(tc_v)))
        if len(pts) > 1:
            draw.line(pts, fill=col, width=w, joint="curve")

    if show_compare:
        plot(0.0, False, (255, 76, 98, 220), w=3)
        plot(18.0, False, (56, 218, 255, 220), w=3)
        plot(0.0, True, (34, 236, 152, 250), w=5)
        pill(draw, px0 + 185, py0 + 34, "REV A: 18 C LAG (FAIL)", fnt("mbold", 15),
             fg=C_RED, bg=(46, 12, 20, 244), border=C_RED, px=10, py=4, radius=8, width=1)
        pill(draw, px1 - 195, py1 - 32, "REV B: <1 C SOAK (PASS)", fnt("mbold", 15),
             fg=C_GREEN, bg=(8, 36, 26, 244), border=C_GREEN, px=10, py=4, radius=8, width=1)
    elif stage == "fail":
        plot(0.0, False, (255, 76, 98, 250), w=5)
        plot(18.0, False, (56, 218, 255, 250), w=4)
        if max_t >= 120:
            pill(draw, px0 + 210, py0 + 30, "PAD 1: 226 C (MELTS 1ST!)", fnt("mbold", 15),
                 fg=C_RED, bg=(46, 12, 20, 244), border=C_RED, px=10, py=4, radius=8, width=1)
            pill(draw, px1 - 210, py1 - 30, "PAD 2 FLOOD: 208 C (SOLID!)", fnt("mbold", 15),
                 fg=C_CYAN, bg=(8, 30, 48, 244), border=C_CYAN, px=10, py=4, radius=8, width=1)
    elif stage == "eco1":
        plot(0.0, False, (248, 164, 42, 250), w=4)
        plot(2.5, False, (56, 218, 255, 240), w=4)
        pill(draw, px0 + 235, py0 + 30, "4-SPOKE RELIEF: dT = 2.5 C", fnt("mbold", 15),
             fg=C_AMBER, bg=(44, 28, 10, 244), border=C_AMBER, px=10, py=4, radius=8, width=1)
    else:
        plot(0.0, True, (34, 236, 152, 250), w=5)
        plot(0.8, True, (140, 255, 200, 220), w=3)
        pill(draw, px0 + 255, py0 + 30, "60s SOAK + LEVEL N: BOTH MELT TOGETHER!", fnt("mbold", 15),
             fg=C_GREEN, bg=(8, 38, 26, 244), border=C_GREEN, px=10, py=4, radius=8, width=1)


# =============================================================================
# SHOT 1 — ACT 1 HOOK: AOI TOMBSTONE MACRO <-> 217C LIQUIDUS FLIR SCAN
# =============================================================================
def render_s1_hook(plate_opt, plate_flir, t, dur, caption=""):
    switch_t = 23.8
    blend = ease_in_out((t - switch_t) / 1.1)
    kb_a = ken_burns(plate_opt, t / dur, 1.00, 1.04, 0, 0, 0, -10)
    if blend <= 0.001:
        frame = kb_a
    elif blend >= 0.999:
        frame = ken_burns(plate_flir, t / dur, 1.00, 1.04, 0, 0, 0, -10)
    else:
        kb_b = ken_burns(plate_flir, t / dur, 1.00, 1.04, 0, 0, 0, -10)
        frame = Image.blend(kb_a, kb_b, blend)

    frame = add_cinematic_scrim(frame, top_h=285, bot_h=550, top_a=0.78, bot_a=0.88)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    if blend > 0.15:
        a_tag = ease_out_cubic((t - 24.5) / 0.5)
        # Callout hot pad 1 (left molten 226 C) vs cold pad 2 (right flood 208 C)
        d.line((380, 1080, 225, 1185), fill=(*C_RED, int(245 * a_tag)), width=4)
        d.ellipse((372, 1072, 388, 1088), fill=(*C_GOLD, int(255 * a_tag)))
        pill(d, 255, 1225, "PAD 1: 226 C (MELTS 1ST!)", fnt("mbold", 19),
             fg=C_WHITE, bg=(74, 14, 24, int(244 * a_tag)), border=(*C_RED, int(245 * a_tag)), px=14, py=7)

        d.line((650, 1120, 810, 1220), fill=(*C_CYAN, int(245 * a_tag)), width=4)
        d.ellipse((642, 1112, 658, 1128), fill=(*C_CYAN, int(255 * a_tag)))
        pill(d, 795, 1265, "PAD 2 FLOOD: 208 C (-18 C!)", fnt("mbold", 19),
             fg=C_CYAN, bg=(8, 30, 48, int(244 * a_tag)), border=(*C_CYAN, int(245 * a_tag)), px=14, py=7)

        pill(d, 540, 560, "0.6 mg CHIP SNAPS 90 DEG UPRIGHT!", fnt("mbold", 21),
             fg=C_GOLD, bg=(74, 12, 24, int(246 * a_tag)), border=(*C_GOLD, int(245 * a_tag)), px=18, py=8)

    draw_top_header(d, "REAL-LAB SMT AOI · 0402 REFLOW DEFECT",
                    "0 DRC Errors — Yet 3.8% Tombstone!", "CASE-11 · SMT", C_RED if blend > 0.5 else C_CYAN)

    # Interactive mode toggle pill
    tx0, ty0, tx1, ty1 = 205, 206, 875, 266
    rrect(d, (tx0, ty0, tx1, ty1), r=30, fill=(10, 16, 28, 236), outline=(74, 108, 158, 195), width=2)
    thumb_x0 = int(lerp(tx0 + 6, (tx0 + tx1) // 2 + 4, blend))
    thumb_x1 = thumb_x0 + 322
    d.rounded_rectangle((thumb_x0, ty0 + 6, thumb_x1, ty1 - 6), radius=24,
                        fill=(18, 66, 98, 245) if blend < 0.5 else (112, 20, 38, 245),
                        outline=C_CYAN if blend < 0.5 else C_RED, width=2)
    d.text((tx0 + 70, ty0 + 17), "OPTICAL AOI", font=fnt("mbold", 23), fill=C_WHITE if blend < 0.5 else C_MUTED)
    d.text(((tx0 + tx1) // 2 + 32, ty0 + 17), "217C FLIR SCAN", font=fnt("mbold", 23), fill=C_WHITE if blend >= 0.5 else C_MUTED)

    cy0 = 1442
    rrect(d, (46, cy0, W - 46, cy0 + 286), r=22, fill=C_BG_CARD,
          outline=(*C_RED, 225) if blend > 0.5 else C_BORDER, width=3 if blend > 0.5 else 2)
    d.text((74, cy0 + 20), "REV A · 0402 LEVEL M · SOLID GND FLOOD", font=fnt("mbold", 21), fill=C_GOLD)
    st_lbl = "FAIL · 3.8% TOMBSTONE" if blend > 0.5 else "GERBER DRC: 0 ERR"
    pill(d, W - 195, cy0 + 34, st_lbl, fnt("mbold", 19),
         fg=C_RED if blend > 0.5 else C_GREEN,
         bg=(56, 12, 22, 240) if blend > 0.5 else (8, 42, 30, 240),
         border=C_RED if blend > 0.5 else C_GREEN, px=14, py=6, radius=10)

    tiles = [
        ("PAD DELTA-T", "18.0 C", "1.8s MELT LAG", C_RED),
        ("IPC Z_max", "1.76 mm", "LEVEL M (MOST)", C_AMBER),
        ("PAD AREA", "0.494 mm2", "+74% EXCESS!", C_RED),
    ]
    tw = 304
    for i, (k, val, sub, col) in enumerate(tiles):
        bx = 72 + i * (tw + 14)
        by = cy0 + 76
        rrect(d, (bx, by, bx + tw, by + 178), r=16, fill=(12, 18, 32, 238), outline=(*col, 180), width=2)
        d.text((bx + 18, by + 16), k, font=fnt("mbold", 19), fill=C_MUTED)
        d.text((bx + 18, by + 56), val, font=fnt("mbold", 38), fill=col)
        d.text((bx + 18, by + 124), sub, font=fnt("mbold", 19), fill=C_WHITE)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 2 — ACT 2: 300x IPC-TM-650 CROSS-SECTION WETTING TORQUE & HEAT-SINK LAG
# =============================================================================
def render_s2_xsec_physics(plate_xsec, t, dur, caption=""):
    frame = ken_burns(plate_xsec, t / dur, 1.00, 1.06, 0, 0, 0, -18)
    frame = add_cinematic_scrim(frame, top_h=260, bot_h=545, top_a=0.80, bot_a=0.90)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Pulsing wetting torque arc at left molten meniscus (x=220, y=1080) & heat drain arrows down right copper trunk (x=790)
    pulse = 0.5 + 0.5 * math.sin(t * 7.5)
    d.arc((110, 910, 390, 1210), start=150, end=275, fill=(*C_RED, int(190 + 60 * pulse)), width=6)
    pill(d, 285, 520, "WETTING TORQUE > 4.5x GRAVITY!", fnt("mbold", 20),
         fg=C_WHITE, bg=(74, 12, 24, 244), border=C_RED, px=16, py=8)

    # Animated heat-drain arrows flowing straight down the right solid copper trunk into the internal GND plane
    for k in range(3):
        yy = int(1290 + ((t * 95 + k * 75) % 210))
        d.line((785, yy - 24, 785, yy), fill=C_CYAN, width=5)
        d.polygon([(773, yy - 6), (797, yy - 6), (785, yy + 10)], fill=C_CYAN)

    pill(d, 775, 1145, "UN-MELTED PASTE (208 C)", fnt("mbold", 19),
         fg=C_CYAN, bg=(8, 30, 48, 244), border=C_CYAN, px=14, py=7)

    draw_top_header(d, "300x IPC-TM-650 METALLOGRAPHY · MID-REFLOW",
                    "Surface Tension vs Solid Plane Sink", "42 DEG LIFT", C_RED)

    sweep = ease_out_cubic(min(1.0, t / 8.5))
    draw_reflow_scope(d, (46, 1392, W - 46, 1744), t, stage="fail", sweep_prog=sweep)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 3 — ACT 3: 3 DEADLY SMT TOMBSTONING TRAPS TURRET
# =============================================================================
def render_s3_traps(plates, t, dur, caption=""):
    """
    plates = (topdown_bad, xsec_lift)
    Synced to vo_03_traps.wav pauses:
      - Trap 1 (0.0  .. 20.4s): Direct Solid GND Flood (0 thermal relief spokes -> dT = 18 C)
      - Trap 2 (20.4 .. 55.0s): Oversized Level M + Loose 0.15/0.10 Tol (Z_max 1.76 mm, +74% solder; 0201 2x area!)
      - Trap 3 (55.0 .. dur):   Asymmetric 20 vs 5 mil Trace + Fast >2.5 C/s Ramp (No Soak!)
    """
    if t < 20.4:
        idx = 0
        lt = t / 20.4
        base = ken_burns(plates[0], lt, 1.00, 1.06, 0, 22, 0, 0)
        trap_title = "TRAP 1: DIRECT SOLID GND FLOOD"
        trap_sub   = "ZERO THERMAL RELIEF SPOKES -> 18 C HEAT-SINK LAG!"
    elif t < 55.0:
        idx = 1
        lt = (t - 20.4) / 34.6
        base = ken_burns(plates[0], lt, 1.06, 1.14, 0, -18, 0, -10)
        trap_title = "TRAP 2: LEVEL M + LOOSE TOLERANCES"
        trap_sub   = "0402 Z_max 1.76 mm (+74% PASTE) · 0201 DAM 0.10 mm!"
    else:
        idx = 2
        lt = (t - 55.0) / max(1.0, dur - 55.0)
        base = ken_burns(plates[1], lt, 1.02, 1.09, 0, 0, 18, -12)
        trap_title = "TRAP 3: ASYMMETRIC TRACE + NO SOAK"
        trap_sub   = "20 MIL vs 5 MIL TRACE + >2.5 C/s RAMP INTO 217 C!"

    frame = add_cinematic_scrim(base, top_h=285, bot_h=550, top_a=0.80, bot_a=0.92)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    pulse = 0.5 + 0.5 * math.sin(t * 9.0)
    if idx == 0:
        d.rounded_rectangle((515, 740, 880, 1185), radius=18,
                            fill=(56, 218, 255, int(24 + 22 * pulse)), outline=C_CYAN, width=5)
        pill(d, 695, 700, "SOLID COPPER FLOOD (0 SPOKES!)", fnt("mbold", 20),
             fg=C_CYAN, bg=(8, 30, 48, 246), border=C_CYAN, px=16, py=8)
    elif idx == 1:
        d.rounded_rectangle((175, 760, 865, 1165), radius=18,
                            fill=(255, 62, 82, int(22 + 20 * pulse)), outline=C_RED, width=5)
        pill(d, 520, 715, "LEVEL M Z_max = 1.76 mm (0.494 mm2!)", fnt("mbold", 21),
             fg=C_WHITE, bg=(74, 12, 24, 246), border=C_GOLD, px=18, py=8)
    else:
        pill(d, 540, 560, "NO 150-190 C SOAK -> UNEVEN LIQUIDUS!", fnt("mbold", 21),
             fg=C_GOLD, bg=(74, 12, 24, 246), border=C_RED, px=18, py=8)

    draw_top_header(d, "SMT LINE FAILURE AUTOPSY · 3 TOMBSTONE TRAPS",
                    "Why 0402 & 0201 Chips Stand Upright", f"TRAP {idx + 1} / 3", C_RED)

    for i, lbl in enumerate(["1. GND FLOOD", "2. LEVEL M", "3. NO SOAK"]):
        bx = 48 + i * 334
        act = (i == idx)
        rrect(d, (bx, 206, bx + 318, 254), r=12,
              fill=(72, 16, 28, 242) if act else (14, 22, 36, 214),
              outline=C_RED if act else (58, 78, 110, 160), width=3 if act else 1)
        d.text((bx + 44, 218), lbl, font=fnt("mbold", 21), fill=C_WHITE if act else C_MUTED)

    cy0 = 1442
    rrect(d, (46, cy0, W - 46, cy0 + 296), r=22, fill=C_BG_CARD, outline=(*C_RED, 225), width=3)
    d.text((74, cy0 + 20), trap_title, font=fnt("bold", 33), fill=C_WHITE)
    d.text((74, cy0 + 66), trap_sub, font=fnt("mbold", 20), fill=C_GOLD)
    metrics = (
        [("PAD DELTA-T", "18.0 C", C_RED), ("MELT LAG", "1.8 sec", C_AMBER), ("DEFECT RATE", "3.8% FAIL", C_RED)]
        if idx == 0 else
        ([("0402 PAD AREA", "0.494 mm2", C_RED), ("0201 PAD AREA", "0.325 mm2", C_RED), ("0201 MASK DAM", "0.10 mm!", C_AMBER)]
         if idx == 1 else
         [("TRACE RATIO", "20 vs 5 mil", C_RED), ("RAMP RATE", ">2.5 C/s", C_AMBER), ("SOAK TIME", "0 sec FAIL", C_RED)])
    )
    for i, (k, v, col) in enumerate(metrics):
        bx = 74 + i * 314
        rrect(d, (bx, cy0 + 112, bx + 298, cy0 + 266), r=16, fill=(12, 18, 32, 240), outline=(*col, 185), width=2)
        d.text((bx + 18, cy0 + 128), k, font=fnt("mbold", 19), fill=C_MUTED)
        d.text((bx + 18, cy0 + 174), v, font=fnt("mbold", 35), fill=col)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 4 — ACT 4A: LIVE 3-STEP IPC-7351B ECO WORKSTATION (1:1 CASE-11 SYNC)
# =============================================================================
ECO_STAGES = [
    {
        "t0": 0.0, "label": "REV A", "status": "3.8% FAIL", "col": C_RED,
        "desc": "0402 LEVEL M · FAB 0.15 / PLACE 0.10 · SOLID FLOOD",
        "zmax": 1.76, "area": 0.494, "dt": 18.0,
        "warn": "FAIL: 0.65x0.76 mm (+74% PASTE) + 18 C MELT LAG!",
        "stage": "fail", "blend": 0.0,
    },
    {
        "t0": 32.2, "label": "ECO #1", "status": "IMPROVED", "col": C_AMBER,
        "desc": "0402 LEVEL N · FAB 0.15 / PLACE 0.10 · 4-SPOKE RELIEF",
        "zmax": 1.56, "area": 0.363, "dt": 2.5,
        "warn": "PAD AREA -27% (0.363 mm2) · dT 18 -> 2.5 C (TIGHTEN TOL!)",
        "stage": "eco1", "blend": 0.50,
    },
    {
        "t0": 52.2, "label": "REV B", "status": "<50 PPM PASS", "col": C_GREEN,
        "desc": "0402 LEVEL N · FAB 0.08 / PLACE 0.05 · 5 MIL SPOKES + SOAK",
        "zmax": 1.48, "area": 0.284, "dt": 0.8,
        "warn": "PAD 0.49x0.58 (-42.5%!) · G_min 0.50 · CY 1.8x1.1 -> PASS!",
        "stage": "pass", "blend": 1.0,
    },
]


def render_s4_eco_workstation(plate_bad, plate_good, t, dur, caption=""):
    cur_idx = 0
    for i, st in enumerate(ECO_STAGES):
        if t >= st["t0"]:
            cur_idx = i
    st = ECO_STAGES[cur_idx]
    prev = ECO_STAGES[max(0, cur_idx - 1)]
    tr = ease_in_out((t - st["t0"]) / 1.3) if cur_idx > 0 else 1.0

    b_val = lerp(prev["blend"], st["blend"], tr)
    im_a = ken_burns(plate_bad, t / dur, 1.00, 1.03, 0, 0, 0, 0)
    if b_val <= 0.001:
        frame = im_a
    elif b_val >= 0.999:
        frame = ken_burns(plate_good, t / dur, 1.00, 1.03, 0, 0, 0, 0)
    else:
        im_b = ken_burns(plate_good, t / dur, 1.00, 1.03, 0, 0, 0, 0)
        frame = Image.blend(im_a, im_b, b_val)

    frame = add_cinematic_scrim(frame, top_h=300, bot_h=650, top_a=0.80, bot_a=0.92)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    if cur_idx == 1:
        pill(d, 540, 1185, "4-SPOKE THERMAL RELIEF + LEVEL N", fnt("mbold", 21),
             fg=C_AMBER, bg=(46, 28, 10, 242), border=C_AMBER, px=16, py=8)
    elif cur_idx == 2:
        pill(d, 540, 1185, "BALANCED 0.49x0.58 mm + 4-SPOKE MOAT!", fnt("mbold", 21),
             fg=C_GREEN, bg=(8, 42, 30, 246), border=C_GREEN, px=18, py=8)

    draw_top_header(d, "PCB ENGINEERING TOOLKIT 3D · LIVE ECO",
                    "IPC-7351B Tombstone Recovery", f"{st['label']} · {st['status']}", st["col"])

    for i, s_item in enumerate(ECO_STAGES):
        bx = 46 + i * 335
        is_cur = (i == cur_idx)
        is_done = (i < cur_idx)
        bg = (*s_item["col"], 55) if is_cur else ((16, 42, 32, 224) if is_done else (12, 18, 32, 220))
        bdr = s_item["col"] if is_cur else (C_GREEN if is_done else (58, 78, 110, 160))
        rrect(d, (bx, 206, bx + 318, 260), r=14, fill=bg, outline=bdr, width=3 if is_cur else 2)
        d.text((bx + 28, 219), s_item["label"], font=fnt("mbold", 23), fill=C_WHITE if (is_cur or is_done) else C_MUTED)
        dot_c = s_item["col"] if is_cur else (C_GREEN if is_done else (90, 110, 140))
        d.ellipse((bx + 276, 223, bx + 296, 243), fill=dot_c)

    cur_z = lerp(prev["zmax"], st["zmax"], tr)
    cur_a = lerp(prev["area"], st["area"], tr)
    cur_d = lerp(prev["dt"],   st["dt"],   tr)

    cy0 = 1286
    rrect(d, (46, cy0, W - 46, cy0 + 462), r=24, fill=C_BG_CARD, outline=(*st["col"], 225), width=3)
    d.text((74, cy0 + 18), st["desc"], font=fnt("mbold", 20), fill=C_WHITE)

    kpis = [
        ("IPC Z_max", f"{cur_z:.2f} mm",
         "-16% TIGHTER" if cur_idx == 2 else ("LEVEL N" if cur_idx == 1 else "LEVEL M"),
         C_GREEN if cur_idx == 2 else (C_AMBER if cur_idx == 1 else C_RED)),
        ("PAD AREA", f"{cur_a:.3f} mm2",
         "-42.5% LESS!" if cur_idx == 2 else ("-27% AREA" if cur_idx == 1 else "+74% EXCESS"),
         C_GREEN if cur_idx == 2 else (C_AMBER if cur_idx == 1 else C_RED)),
        ("PAD DELTA-T", f"{cur_d:.1f} C",
         "<50 PPM OK!" if cur_idx == 2 else ("4-SPOKE" if cur_idx == 1 else "1.8s LAG!"),
         C_GREEN if cur_idx == 2 else (C_AMBER if cur_idx == 1 else C_RED)),
    ]
    for i, (k, val, sub, col) in enumerate(kpis):
        bx = 72 + i * 315
        by = cy0 + 58
        rrect(d, (bx, by, bx + 300, by + 144), r=16, fill=(10, 16, 28, 244), outline=(*col, 195), width=2)
        d.text((bx + 16, by + 12), k, font=fnt("mbold", 19), fill=C_MUTED)
        d.text((bx + 16, by + 44), val, font=fnt("mbold", 34), fill=col)
        d.text((bx + 16, by + 104), sub, font=fnt("mbold", 18), fill=C_WHITE)

    wy0 = cy0 + 214
    rrect(d, (72, wy0, W - 72, wy0 + 48), r=12,
          fill=(10, 44, 32, 244) if cur_idx == 2 else ((58, 36, 10, 242) if cur_idx == 1 else (62, 12, 22, 244)),
          outline=st["col"], width=2)
    d.text((92, wy0 + 12), st["warn"], font=fnt("mbold", 20), fill=st["col"])

    draw_reflow_scope(d, (72, cy0 + 272, W - 72, cy0 + 444), t, stage=st["stage"], sweep_prog=1.0)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 5 — ACT 4B: 200x PIXEL-LOCKED TOP-DOWN AOI SPLIT-CALIPER PROOF
# =============================================================================
def render_s5_split_caliper(plate_bad, plate_good, t, dur, caption=""):
    if t < 2.2:
        sx = lerp(0.24, 0.78, ease_in_out(t / 2.2))
    elif t < 9.5:
        sx = 0.52 + 0.28 * math.cos((t - 2.2) * 0.90)
    else:
        sx = lerp(0.52 + 0.28 * math.cos(7.3 * 0.90), 0.52, ease_in_out((t - 9.5) / 2.5))
    split_x = int(W * sx)

    im_l = ken_burns(plate_bad,  t / dur, 1.00, 1.03, 0, 0, 0, 0)
    im_r = ken_burns(plate_good, t / dur, 1.00, 1.03, 0, 0, 0, 0)
    comp = im_r.copy()
    comp.paste(im_l.crop((0, 0, split_x, H)), (0, 0))
    frame = add_cinematic_scrim(comp, top_h=275, bot_h=545, top_a=0.78, bot_a=0.90)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    d.line((split_x, 210, split_x, 1380), fill=(*C_GOLD, 95), width=12)
    d.line((split_x, 210, split_x, 1380), fill=C_WHITE, width=4)
    hy = 965
    d.ellipse((split_x - 32, hy - 32, split_x + 32, hy + 32), fill=(12, 18, 32, 245), outline=C_GOLD, width=4)
    d.text((split_x - 19, hy - 14), "<->", font=fnt("mbold", 22), fill=C_GOLD)

    pill(d, 232, 246, "REV A: LEVEL M + FLOOD", fnt("mbold", 20),
         fg=C_RED, bg=(64, 12, 22, 244), border=C_RED, px=16, py=8)
    pill(d, W - 252, 246, "REV B: LEVEL N + 4-SPOKE", fnt("mbold", 20),
         fg=C_GREEN, bg=(8, 42, 30, 244), border=C_GREEN, px=16, py=8)

    draw_top_header(d, "200x AOI HARDWARE PROOF · SIDE BY SIDE",
                    "Tombstone vs Balanced IPC-7351B", "-42.5% PAD AREA", C_GREEN)

    draw_reflow_scope(d, (46, 1392, W - 46, 1744), t, show_compare=True)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 6 — ACT 5: 7 SMT TOMBSTONING PREVENTION RULES + CASE-11 CTA
# =============================================================================
RULES_LIST = [
    ("01", "Use IPC-7351B Level N or Level L for 0402/0201 (never Level M)"),
    ("02", "Isolate plane pads with symmetrical 5 mil 4-spoke thermal reliefs"),
    ("03", "Tighten RSS fab 0.08 / place 0.05 mm to cut pad area by 42.5%"),
    ("04", "Route traces symmetrically along pad centerline (no corner entry)"),
    ("05", "Never place an un-tented thermal via directly inside a chip pad"),
    ("06", "Hold 60-90 s soak (150-190 C) so both pads cross 217 C together"),
    ("07", "Verify Z_max, G_min, X_max & CY live in Toolkit 3D v10 -> CASE-11"),
]

# Synced to vo_05_rule.wav natural breath pauses (7.6, 17.0, 23.9, 33.7, 41.3, 45.7, 55.8 + 0.6s lead)
RULE_CUES = [8.0, 17.4, 24.4, 34.2, 41.8, 46.2, 56.2]


def render_s6_rules(plate_hero, t, dur, caption=""):
    frame = ken_burns(plate_hero, t / dur, 1.00, 1.06, 0, 0, 0, -15)
    frame = frame.point(lambda v: int(v * 0.40))
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    draw_top_header(d, "SMT DFM CHECKLIST · IPC-7351B / SAC305",
                    "7 Tombstoning Prevention Rules", "SAVE THIS", C_GOLD)

    y = 224
    row_h = 172
    for i, (num, txt) in enumerate(RULES_LIST):
        cue = RULE_CUES[i]
        active = t >= cue
        is_latest = active and (i == len(RULES_LIST) - 1 or t < RULE_CUES[i + 1])
        prog = ease_out_cubic((t - cue) / 0.45) if active else 0.0

        fill = (10, 38, 30, 234) if is_latest else ((10, 18, 32, 230) if active else (10, 14, 24, 155))
        bdr  = C_GREEN if is_latest else ((52, 168, 128, 195) if active else (46, 62, 88, 125))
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
    rrect(d, (46, by, W - 46, by + 266), r=24, fill=(10, 22, 42, 244), outline=C_CYAN, width=3)
    d.text((80, by + 24), "RUN THIS EXACT CASE LIVE IN 3D:", font=fnt("mbold", 23), fill=C_CYAN)
    d.text((80, by + 64), "PCB Engineering Toolkit 3D v10.0", font=fnt("bold", 42), fill=C_WHITE)
    d.text((80, by + 126), "CASE-11 · 0402 Tombstoning & IPC-7351B", font=fnt("mbold", 25), fill=C_GOLD)
    pill(d, 265, by + 206, "PAD: -42.5% AREA", fnt("mbold", 22),
         fg=C_GREEN, bg=(8, 42, 30, 244), border=C_GREEN, px=18, py=9)
    pill(d, 745, by + 206, "dT: 18 C -> <1.0 C", fnt("mbold", 22),
         fg=C_CYAN, bg=(8, 32, 52, 244), border=C_CYAN, px=18, py=9)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)
