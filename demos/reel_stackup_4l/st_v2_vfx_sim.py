"""
Cinema-Interactive v6.0 Real-Lab VFX, W(H) / Z_diff(H) Stackup Synthesis Scope & HUD Engine
Reel #01 v2 — 4-Layer Stackup SIG-GND-GND-SIG Prepreg Coupling & Impedance (CASE-01)
100% synced to src/engine/calculators/ext_stackup_planner.js
(62 mil / 1.575 mm 4-Layer FR-4 Er=3.87, 1 oz outer Cu:
 Rev A: 16.0 mil Equidistant SIG-GND-PWR-SIG -> Solve 100R Diff W=20.17 mil (S=10) / 18.00 mil (S=7),
        50R SE W=32.82 mil, Fixed 7.64/7.0 -> Z_diff=135.2 Ohm (+35%, RL=16.5 dB FAIL), 3H=48 mil
 ECO #1: 8.0 mil Symmetric (40.4 mil Core) -> Solve 100R W=11.01 mil (-45%), Fixed -> 116.6 Ohm (RL 22.3 dB)
 Rev B: 4.8 mil Symmetric SIG-GND-GND-SIG (48.2 mil Core) -> Solve 100R W=7.64 mil (-62%!), 50R SE 9.47 mil,
        Z_diff=100.00 Ohm (RL >45 dB), 3-sigma ±7.2% (PASS ±10%), 11x less crosstalk, Warp LOW 0% skew).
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
# LIVE STACKUP SYNTHESIS SCOPE: 100 OHM TRACE WIDTH W(H) vs PREPREG HEIGHT H
# =============================================================================
def _solve_w100(h_mil):
    """Exact fitted curve matching calcExtStackupPlanner 100 Ohm Diff Microstrip (Er=3.87, 1 oz):
       H=4.8 -> 7.64 mil, H=8.0 -> 11.01 mil, H=16.0 -> 20.17 mil."""
    return 2.57 + 1.036 * h_mil + 0.0040 * h_mil * h_mil


def draw_stackup_scope(draw, box, t_sec, h_cur=16.0, sweep_prog=1.0, show_compare=False):
    """Live Stackup Synthesis Scope: Required 100 Ohm Diff Trace Width W(H) vs Prepreg H (3..18 mil)."""
    x0, y0, x1, y1 = box
    rrect(draw, box, r=18, fill=(7, 12, 22, 244), outline=(58, 96, 148, 205), width=2)

    f_h = fnt("mbold", 19)
    f_s = fnt("mreg", 17)
    draw.text((x0 + 20, y0 + 12), "100 OHM DIFF SYNTHESIS: TRACE WIDTH W vs PREPREG H", font=f_h, fill=C_CYAN)

    if show_compare:
        tag, tc = "W: 20.2 -> 7.6 mil (-62%)", C_GREEN
    elif h_cur <= 5.5:
        tag, tc = "H=4.8 -> W=7.64 mil PASS", C_GREEN
    elif h_cur <= 9.5:
        tag, tc = "H=8.0 -> W=11.0 mil WARN", C_AMBER
    else:
        tag, tc = "H=16 -> W=20.2 mil FAIL!", C_RED
    bb = draw.textbbox((0, 0), tag, font=f_h)
    draw.text((x1 - 20 - (bb[2] - bb[0]), y0 + 12), tag, font=f_h, fill=tc)

    px0, py0, px1, py1 = x0 + 68, y0 + 46, x1 - 22, y1 - 34
    pw, ph = px1 - px0, py1 - py0

    # X axis: H = 3..18 mil; Y axis: W = 0..24 mil; Safe BGA fanout limit <= 9.0 mil
    def hx(h):
        return px0 + ((max(3.0, min(18.0, h)) - 3.0) / 15.0) * pw

    def wy(w):
        return py1 - (max(0.0, min(24.0, w)) / 24.0) * ph

    y_safe = int(wy(9.0))
    draw.rectangle((px0, py0, px1, y_safe), fill=(36, 16, 22, 246))  # Unroutable >9 mil
    draw.rectangle((px0, y_safe, px1, py1), fill=(10, 28, 26, 246))  # Clean fanout <=9 mil
    draw.line((px0, y_safe, px1, y_safe), fill=C_GREEN, width=2)

    for wm in (0, 6, 12, 18, 24):
        gy = int(wy(wm))
        draw.line((px0, gy, px1, gy), fill=(48, 70, 102, 150), width=1)
        draw.text((x0 + 6, gy - 9), f"{wm:2d}mil", font=f_s, fill=C_MUTED)

    for hm in (4, 8, 12, 16):
        gx = int(hx(hm))
        draw.line((gx, py0, gx, py1), fill=(48, 70, 102, 130), width=1)
        draw.text((gx - 18, py1 + 6), f"{hm}m", font=f_s, fill=C_MUTED)

    draw.rectangle((px0, py0, px1, py1), outline=(74, 110, 160, 190), width=1)

    max_h = 3.0 + 15.0 * max(0.08, min(1.0, sweep_prog))
    pts = []
    for i in range(41):
        hh = 3.0 + (i / 40.0) * (max_h - 3.0)
        pts.append((hx(hh), wy(_solve_w100(hh))))
    if len(pts) > 1:
        draw.line(pts, fill=C_GOLD, width=4, joint="curve")

    if show_compare:
        x_bad, y_bad = int(hx(16.0)), int(wy(20.17))
        x_ok,  y_ok  = int(hx(4.8)),  int(wy(7.64))
        draw.ellipse((x_bad - 8, y_bad - 8, x_bad + 8, y_bad + 8), fill=C_RED, outline=C_WHITE, width=2)
        draw.ellipse((x_ok - 8,  y_ok - 8,  x_ok + 8,  y_ok + 8),  fill=C_GREEN, outline=C_WHITE, width=2)
        pill(draw, px1 - 195, y_bad + 16, "REV A (16m): 20.17 mil FAIL", fnt("mbold", 15),
             fg=C_RED, bg=(52, 12, 20, 246), border=C_RED, px=10, py=4, radius=8, width=1)
        pill(draw, px0 + 205, y_ok - 22, "REV B (4.8m): 7.64 mil PASS", fnt("mbold", 15),
             fg=C_GREEN, bg=(8, 38, 26, 246), border=C_GREEN, px=10, py=4, radius=8, width=1)
    else:
        w_cur = _solve_w100(h_cur)
        col = C_GREEN if h_cur <= 5.5 else (C_AMBER if h_cur <= 9.5 else C_RED)
        xc, yc = int(hx(h_cur)), int(wy(w_cur))
        draw.line((xc, py0, xc, py1), fill=(*col, 150), width=2)
        draw.ellipse((xc - 8, yc - 8, xc + 8, yc + 8), fill=col, outline=C_WHITE, width=2)
        pill(draw, px0 + 195, py0 + 26, f"ACTIVE: H={h_cur:.1f}m -> W={w_cur:.1f} mil", fnt("mbold", 15),
             fg=col, bg=(10, 18, 30, 246), border=col, px=10, py=4, radius=8, width=1)


# =============================================================================
# SHOT 1 — ACT 1 HOOK: OPTICAL MACRO <-> RF NEAR-FIELD EMI & TDR SCAN
# =============================================================================
def render_s1_hook(plate_opt, plate_emi, t, dur, caption=""):
    switch_t = 16.6
    blend = ease_in_out((t - switch_t) / 1.0)
    kb_a = ken_burns(plate_opt, t / dur, 1.00, 1.04, 0, 0, 0, -10)
    if blend <= 0.001:
        frame = kb_a
    elif blend >= 0.999:
        frame = ken_burns(plate_emi, t / dur, 1.00, 1.04, 0, 0, 0, -10)
    else:
        kb_b = ken_burns(plate_emi, t / dur, 1.00, 1.04, 0, 0, 0, -10)
        frame = Image.blend(kb_a, kb_b, blend)

    frame = add_cinematic_scrim(frame, top_h=285, bot_h=550, top_a=0.78, bot_a=0.88)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    if blend > 0.15:
        a_tag = ease_out_cubic((t - 17.2) / 0.5)
        d.line((415, 1185, 290, 995), fill=(*C_RED, int(245 * a_tag)), width=4)
        d.ellipse((407, 1177, 423, 1193), fill=(*C_GOLD, int(255 * a_tag)))
        pill(d, 310, 955, "TDR: 135.2 OHM (+35% MISMATCH!)", fnt("mbold", 19),
             fg=C_WHITE, bg=(74, 12, 24, int(246 * a_tag)), border=(*C_RED, int(245 * a_tag)), px=14, py=7)

        d.line((650, 1275, 765, 1100), fill=(*C_AMBER, int(245 * a_tag)), width=4)
        pill(d, 765, 1060, "WIDE 16 mil EMI FRINGE!", fnt("mbold", 19),
             fg=C_GOLD, bg=(56, 26, 10, int(246 * a_tag)), border=(*C_AMBER, int(245 * a_tag)), px=14, py=7)

    draw_top_header(d, "RF & TDR BENCH · 4-LAYER 1.6 mm PCB",
                    "Green DRC — Yet 135 Ohm & EMI Fail!", "CASE-01 · 4L", C_RED if blend > 0.5 else C_CYAN)

    # Interactive mode toggle pill
    tx0, ty0, tx1, ty1 = 195, 206, 885, 266
    rrect(d, (tx0, ty0, tx1, ty1), r=30, fill=(10, 16, 28, 236), outline=(74, 108, 158, 195), width=2)
    thumb_x0 = int(lerp(tx0 + 6, (tx0 + tx1) // 2 + 4, blend))
    thumb_x1 = thumb_x0 + 332
    d.rounded_rectangle((thumb_x0, ty0 + 6, thumb_x1, ty1 - 6), radius=24,
                        fill=(18, 66, 98, 245) if blend < 0.5 else (112, 20, 38, 245),
                        outline=C_CYAN if blend < 0.5 else C_RED, width=2)
    d.text((tx0 + 52, ty0 + 17), "OPTICAL BENCH", font=fnt("mbold", 22), fill=C_WHITE if blend < 0.5 else C_MUTED)
    d.text(((tx0 + tx1) // 2 + 24, ty0 + 17), "EMI + TDR SCAN", font=fnt("mbold", 22), fill=C_WHITE if blend >= 0.5 else C_MUTED)

    cy0 = 1442
    rrect(d, (46, cy0, W - 46, cy0 + 286), r=22, fill=C_BG_CARD,
          outline=(*C_RED, 225) if blend > 0.5 else C_BORDER, width=3 if blend > 0.5 else 2)
    d.text((74, cy0 + 20), "REV A · GENERIC 16 mil PREPREG · SIG-GND-PWR-SIG", font=fnt("mbold", 19), fill=C_GOLD)
    st_lbl = "FAIL · +35% TDR / EMI" if blend > 0.5 else "CAD DRC: 0 ERRORS"
    pill(d, W - 196, cy0 + 34, st_lbl, fnt("mbold", 18),
         fg=C_RED if blend > 0.5 else C_GREEN,
         bg=(56, 12, 22, 240) if blend > 0.5 else (8, 42, 30, 240),
         border=C_RED if blend > 0.5 else C_GREEN, px=14, py=6, radius=10)

    tiles = [
        ("FIXED Z_diff", "135.2 Ohm", "RL 16.5 dB FAIL", C_RED),
        ("REQ 100R W",   "20.17 mil", "> 0.5mm BGA!", C_AMBER),
        ("3H CROSSTALK", "48.0 mil",  "11x HIGHER!", C_RED),
    ]
    tw = 304
    for i, (k, val, sub, col) in enumerate(tiles):
        bx = 72 + i * (tw + 14)
        by = cy0 + 76
        rrect(d, (bx, by, bx + tw, by + 178), r=16, fill=(12, 18, 32, 238), outline=(*col, 180), width=2)
        d.text((bx + 18, by + 16), k, font=fnt("mbold", 19), fill=C_MUTED)
        d.text((bx + 18, by + 56), val, font=fnt("mbold", 37), fill=col)
        d.text((bx + 18, by + 124), sub, font=fnt("mbold", 18), fill=C_WHITE)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 2 — ACT 2: 200x IPC-TM-650 4-LAYER CROSS-SECTION & FRINGE FIELD PHYSICS
# =============================================================================
def render_s2_xsec_physics(plate_thick, t, dur, caption=""):
    frame = ken_burns(plate_thick, t / dur, 1.00, 1.05, 0, 0, 0, -14)
    frame = add_cinematic_scrim(frame, top_h=260, bot_h=545, top_a=0.80, bot_a=0.90)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    pulse = 0.5 + 0.5 * math.sin(t * 7.5)
    # Dimension caliper on right spanning L1->L2 thick 16 mil prepreg (y=650..850)
    d.line((940, 650, 940, 850), fill=C_RED, width=5)
    d.line((920, 650, 960, 650), fill=C_RED, width=4)
    d.line((920, 850, 960, 850), fill=C_RED, width=4)
    pill(d, 745, 750, "H = 16.0 mil (TOO FAR!)", fnt("mbold", 20),
         fg=C_WHITE, bg=(74, 12, 24, 246), border=C_RED, px=14, py=7)

    # Pulsing wide lateral fringe-field arcs radiating out from L1 wide traces
    for r_off in (0, 38):
        d.arc((210 - r_off, 520 - r_off, 870 + r_off, 870 + r_off), start=190, end=350,
              fill=(*C_AMBER, int(140 + 90 * pulse)), width=4)
    pill(d, 540, 445, "WIDE FRINGE E-FIELDS -> 11x CROSSTALK (3H=48 mil)!", fnt("mbold", 19),
         fg=C_GOLD, bg=(62, 26, 10, 246), border=C_AMBER, px=16, py=8)

    # L3 Split Plane warning pin right at the etched gap (x=540, y=1170)
    d.ellipse((460, 1132, 620, 1206), outline=C_RED, width=4)
    pill(d, 540, 1255, "L3 PWR SPLIT BREAKS L4 RETURN PATH!", fnt("mbold", 19),
         fg=C_RED, bg=(66, 12, 22, 246), border=C_RED, px=14, py=7)

    draw_top_header(d, "200x IPC-TM-650 METALLOGRAPHY · 62 mil 4L",
                    "Why Dielectric Height H Governs SI", "H = 16.0 mil", C_RED)

    sweep = ease_out_cubic(min(1.0, t / 8.5))
    draw_stackup_scope(d, (46, 1392, W - 46, 1744), t, h_cur=16.0, sweep_prog=sweep)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 3 — ACT 3: 3 CLASSIC 4-LAYER STACKUP TRAPS TURRET
# =============================================================================
def render_s3_traps(plates, t, dur, caption=""):
    """
    plates = (xsec_thick, warped_pcb)
    Synced to vo_03_traps.wav pauses:
      - Trap 1 (0.0  .. 23.5s): Generic 16-20 mil Fab Default (20.17 mil W or 135 Ohm!)
      - Trap 2 (23.5 .. 46.8s): Outdated SIG-GND-PWR-SIG Split L3 Plane (~0 PDN C!)
      - Trap 3 (46.8 .. dur):   Asymmetric 4.8 vs 16 mil Bow & Twist (Warp HIGH!)
    """
    if t < 23.5:
        idx = 0
        lt = t / 23.5
        base = ken_burns(plates[0], lt, 1.04, 1.12, 0, 0, -40, -70)
        trap_title = "TRAP 1: GENERIC 16-20 mil FAB DEFAULT"
        trap_sub   = "NO PREPREG SPEC -> 20.17 mil W OR 135 OHM JUMP!"
    elif t < 46.8:
        idx = 1
        lt = (t - 23.5) / 23.3
        base = ken_burns(plates[0], lt, 1.08, 1.16, 0, 0, 70, 95)
        trap_title = "TRAP 2: SPLIT L3 PWR (SIG-GND-PWR-SIG)"
        trap_sub   = "CHOPPED L3 BREAKS L4 RETURN · 48m CORE = ~0 PDN C!"
    else:
        idx = 2
        lt = (t - 46.8) / max(1.0, dur - 46.8)
        base = ken_burns(plates[1], lt, 1.00, 1.07, 0, -14, 0, 0)
        trap_title = "TRAP 3: ASYMMETRIC STACKUP REFLOW WARP"
        trap_sub   = "4.8 vs 16.0 mil (11.2 mil DELTA) -> WARP RISK HIGH!"

    frame = add_cinematic_scrim(base, top_h=285, bot_h=550, top_a=0.80, bot_a=0.92)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    pulse = 0.5 + 0.5 * math.sin(t * 9.0)
    if idx == 0:
        d.rounded_rectangle((70, 560, 1010, 920), radius=18,
                            fill=(255, 62, 82, int(20 + 18 * pulse)), outline=C_RED, width=5)
        pill(d, 540, 515, "16 mil PREPREG -> 32.8 mil FOR 50 OHM SE!", fnt("mbold", 20),
             fg=C_WHITE, bg=(74, 12, 24, 246), border=C_GOLD, px=16, py=8)
    elif idx == 1:
        d.rounded_rectangle((350, 960, 730, 1220), radius=18,
                            fill=(255, 62, 82, int(24 + 22 * pulse)), outline=C_RED, width=5)
        pill(d, 540, 915, "SPLIT L3 PWR -> HUGE L4 EMI RETURN LOOP!", fnt("mbold", 20),
             fg=C_GOLD, bg=(74, 12, 24, 248), border=C_RED, px=16, py=8)
    else:
        pill(d, 540, 740, "IPC-TM-650 2.4.22 BOW > 1.5% -> CRACKED BGA!", fnt("mbold", 20),
             fg=C_WHITE, bg=(74, 12, 24, 248), border=C_GOLD, px=16, py=8)

    draw_top_header(d, "4-LAYER PCB FAILURE AUTOPSY · 3 TRAPS",
                    "Why Standard 4L Boards Fail SI & Reflow", f"TRAP {idx + 1} / 3", C_RED)

    for i, lbl in enumerate(["1. 16 mil PP", "2. L3 SPLIT", "3. ASYM WARP"]):
        bx = 48 + i * 334
        act = (i == idx)
        rrect(d, (bx, 206, bx + 318, 254), r=12,
              fill=(72, 16, 28, 242) if act else (14, 22, 36, 214),
              outline=C_RED if act else (58, 78, 110, 160), width=3 if act else 1)
        d.text((bx + 44, 218), lbl, font=fnt("mbold", 21), fill=C_WHITE if act else C_MUTED)

    cy0 = 1442
    rrect(d, (46, cy0, W - 46, cy0 + 296), r=22, fill=C_BG_CARD, outline=(*C_RED, 225), width=3)
    d.text((74, cy0 + 20), trap_title, font=fnt("bold", 32), fill=C_WHITE)
    d.text((74, cy0 + 66), trap_sub, font=fnt("mbold", 19), fill=C_GOLD)
    metrics = (
        [("100R DIFF W", "20.17 mil", C_RED), ("50R SE W", "32.82 mil", C_AMBER), ("FIXED Z", "135.2 Ohm", C_RED)]
        if idx == 0 else
        ([("L3 PLANE", "SPLIT PWR", C_RED), ("48m PDN C", "0.16 nF/in2", C_AMBER), ("BETTER 4L", "S-G-G-S!", C_GREEN)]
         if idx == 1 else
         [("DIEL DELTA", "11.2 mil", C_RED), ("WARP RISK", "HIGH FAIL", C_RED), ("IPC LIMIT", "<= 0.75%", C_GOLD)])
    )
    for i, (k, v, col) in enumerate(metrics):
        bx = 74 + i * 314
        rrect(d, (bx, cy0 + 112, bx + 298, cy0 + 266), r=16, fill=(12, 18, 32, 240), outline=(*col, 185), width=2)
        d.text((bx + 18, cy0 + 128), k, font=fnt("mbold", 19), fill=C_MUTED)
        d.text((bx + 18, cy0 + 174), v, font=fnt("mbold", 33), fill=col)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 4 — ACT 4A: LIVE 3-STEP STACKUP SYNTHESIS ECO (1:1 CASE-01 SYNC)
# =============================================================================
ECO_STAGES = [
    {
        "t0": 0.0, "label": "REV A", "status": "135 OHM FAIL", "col": C_RED,
        "desc": "16.0 mil EQUIDISTANT · SIG-GND-PWR-SIG · S=10 mil",
        "h": 16.0, "w": 20.17, "zfix": 135.2,
        "warn": "FAIL: W=20.17 mil (> BGA!) OR FIXED Z=135.2 OHM!",
        "blend": 0.0,
    },
    {
        "t0": 32.5, "label": "ECO #1", "status": "11.0 mil WARN", "col": C_AMBER,
        "desc": "8.0 mil SYMMETRIC PREPREG · 40.4 mil CORE · S=7 mil",
        "h": 8.0, "w": 11.01, "zfix": 116.6,
        "warn": "W -45% -> 11.01 mil · RL 22.3 dB (STILL WIDE!)",
        "blend": 0.50,
    },
    {
        "t0": 50.5, "label": "REV B", "status": "100 OHM PASS", "col": C_GREEN,
        "desc": "4.8 mil SYMMETRIC · 48.2 mil CORE · SIG-GND-GND-SIG",
        "h": 4.8, "w": 7.64, "zfix": 100.0,
        "warn": "W=7.64 mil (-62%!) · 3s ±7.2% · 11x LESS XTALK · WARP LOW!",
        "blend": 1.0,
    },
]


def render_s4_eco_workstation(plate_thick, plate_thin, t, dur, caption=""):
    cur_idx = 0
    for i, st in enumerate(ECO_STAGES):
        if t >= st["t0"]:
            cur_idx = i
    st = ECO_STAGES[cur_idx]
    prev = ECO_STAGES[max(0, cur_idx - 1)]
    tr = ease_in_out((t - st["t0"]) / 1.3) if cur_idx > 0 else 1.0

    b_val = lerp(prev["blend"], st["blend"], tr)
    im_a = ken_burns(plate_thick, t / dur, 1.00, 1.03, 0, 0, 0, 0)
    if b_val <= 0.001:
        frame = im_a
    elif b_val >= 0.999:
        frame = ken_burns(plate_thin, t / dur, 1.00, 1.03, 0, 0, 0, 0)
    else:
        im_b = ken_burns(plate_thin, t / dur, 1.00, 1.03, 0, 0, 0, 0)
        frame = Image.blend(im_a, im_b, b_val)

    frame = add_cinematic_scrim(frame, top_h=300, bot_h=650, top_a=0.80, bot_a=0.92)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    if cur_idx == 1:
        pill(d, 540, 445, "SYMMETRIC 8.0 mil PREPREG: W -45%!", fnt("mbold", 21),
             fg=C_AMBER, bg=(46, 28, 10, 244), border=C_AMBER, px=16, py=8)
    elif cur_idx == 2:
        pill(d, 540, 445, "4.8 mil SYMMETRIC SIG-GND-GND-SIG · 0% WARP!", fnt("mbold", 21),
             fg=C_GREEN, bg=(8, 42, 30, 246), border=C_GREEN, px=18, py=8)

    draw_top_header(d, "PCB ENGINEERING TOOLKIT 3D · LIVE ECO",
                    "4-Layer Stackup Synthesis", f"{st['label']} · {st['status']}", st["col"])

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

    cur_h = lerp(prev["h"],    st["h"],    tr)
    cur_w = lerp(prev["w"],    st["w"],    tr)
    cur_z = lerp(prev["zfix"], st["zfix"], tr)

    cy0 = 1286
    rrect(d, (46, cy0, W - 46, cy0 + 462), r=24, fill=C_BG_CARD, outline=(*st["col"], 225), width=3)
    d.text((74, cy0 + 18), st["desc"], font=fnt("mbold", 20), fill=C_WHITE)

    kpis = [
        ("PREPREG H", f"{cur_h:.1f} mil",
         "WARP LOW (0%)" if cur_idx == 2 else ("SYMMETRIC" if cur_idx == 1 else "EQUIDISTANT"),
         C_GREEN if cur_idx == 2 else (C_AMBER if cur_idx == 1 else C_RED)),
        ("100R WIDTH", f"{cur_w:.2f} mil",
         "-62% FANOUT!" if cur_idx == 2 else ("-45% WIDTH" if cur_idx == 1 else "> 0.5mm BGA!"),
         C_GREEN if cur_idx == 2 else (C_AMBER if cur_idx == 1 else C_RED)),
        ("FIXED Z_diff", f"{cur_z:.1f} Ohm",
         "RL > 45 dB OK" if cur_idx == 2 else ("RL 22.3 dB" if cur_idx == 1 else "+35% FAIL!"),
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
    d.text((92, wy0 + 12), st["warn"], font=fnt("mbold", 18), fill=st["col"])

    draw_stackup_scope(d, (72, cy0 + 272, W - 72, cy0 + 444), t, h_cur=cur_h, sweep_prog=1.0)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 5 — ACT 4B: 200x PIXEL-LOCKED 4-LAYER CROSS-SECTION SPLIT-CALIPER PROOF
# =============================================================================
def render_s5_split_caliper(plate_thick, plate_thin, t, dur, caption=""):
    if t < 2.2:
        sx = lerp(0.24, 0.78, ease_in_out(t / 2.2))
    elif t < 11.2:
        sx = 0.50 + 0.28 * math.cos((t - 2.2) * 0.85)
    else:
        sx = lerp(0.50 + 0.28 * math.cos(9.0 * 0.85), 0.50, ease_in_out((t - 11.2) / 2.6))
    split_x = int(W * sx)

    im_l = ken_burns(plate_thick, t / dur, 1.00, 1.03, 0, 0, 0, 0)
    im_r = ken_burns(plate_thin,  t / dur, 1.00, 1.03, 0, 0, 0, 0)
    comp = im_r.copy()
    comp.paste(im_l.crop((0, 0, split_x, H)), (0, 0))
    frame = add_cinematic_scrim(comp, top_h=275, bot_h=545, top_a=0.78, bot_a=0.90)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    d.line((split_x, 210, split_x, 1380), fill=(*C_GOLD, 95), width=12)
    d.line((split_x, 210, split_x, 1380), fill=C_WHITE, width=4)
    hy = 980
    d.ellipse((split_x - 32, hy - 32, split_x + 32, hy + 32), fill=(12, 18, 32, 245), outline=C_GOLD, width=4)
    d.text((split_x - 19, hy - 14), "<->", font=fnt("mbold", 22), fill=C_GOLD)

    pill(d, 238, 246, "REV A: 16 mil S-G-P-S", fnt("mbold", 20),
         fg=C_RED, bg=(64, 12, 22, 244), border=C_RED, px=16, py=8)
    pill(d, W - 248, 246, "REV B: 4.8 mil S-G-G-S", fnt("mbold", 20),
         fg=C_GREEN, bg=(8, 42, 30, 244), border=C_GREEN, px=16, py=8)

    draw_top_header(d, "200x IPC-TM-650 PROOF · SIDE BY SIDE",
                    "Equidistant vs Tight SIG-GND-GND-SIG", "-62% TRACE WIDTH", C_GREEN)

    draw_stackup_scope(d, (46, 1392, W - 46, 1744), t, show_compare=True)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 6 — ACT 5: 7 4-LAYER STACKUP DESIGN RULES + CASE-01 CTA
# =============================================================================
RULES_LIST = [
    ("01", "Never order generic 4L — specify 3.5-5.0 mil thin outer prepreg"),
    ("02", "Default to SIG-GND-GND-SIG so both L1 & L4 have solid GND returns"),
    ("03", "Stitch L2 & L3 GND planes with vias right beside signal layer swaps"),
    ("04", "Mirror copper & dielectric symmetry across core (bow <= 0.75%)"),
    ("05", "Verify 3-sigma impedance spread across W, H & Dk (not nominal only)"),
    ("06", "Route local power pours on L1/L4 near decoupling caps (no split L3)"),
    ("07", "Synthesize exact W, plies & warp live in Toolkit 3D v10 -> CASE-01"),
]

# Synced to vo_05_rule.wav natural breath pauses (5.0, 13.0, 22.4, 29.8, 39.6, 47.6, 55.6)
RULE_CUES = [5.0, 13.0, 22.4, 29.8, 39.6, 47.6, 55.6]


def render_s6_rules(plate_hero, t, dur, caption=""):
    frame = ken_burns(plate_hero, t / dur, 1.00, 1.06, 0, 0, 0, -15)
    frame = frame.point(lambda v: int(v * 0.40))
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    draw_top_header(d, "SI/PI STACKUP CHECKLIST · IPC-2141A",
                    "7 4-Layer PCB Stackup Rules", "SAVE THIS", C_GOLD)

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
    d.text((80, by + 126), "CASE-01 · 4L SIG-GND-GND-SIG Stackup", font=fnt("mbold", 25), fill=C_GOLD)
    pill(d, 265, by + 206, "WIDTH: 20.2 -> 7.6 mil", fnt("mbold", 22),
         fg=C_GREEN, bg=(8, 42, 30, 244), border=C_GREEN, px=18, py=9)
    pill(d, 745, by + 206, "CROSSTALK: -11x", fnt("mbold", 22),
         fg=C_CYAN, bg=(8, 32, 52, 244), border=C_CYAN, px=18, py=9)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)
