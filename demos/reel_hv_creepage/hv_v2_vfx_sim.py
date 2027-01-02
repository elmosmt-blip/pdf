"""
Cinema-Interactive v6.0 Real-Lab VFX, IEC 60664-1 Voltage Sweep Scope & HUD Engine
Reel #08 v2 — 400 Vrms High-Voltage Creepage Breakdown & Milled Air Slots (CASE-08)
100% synced to src/engine/calculators/ext_iec_creepage.js
(400 Vrms Reinforced, 230 Vrms Mains OVC II, U_imp 4.0 kV, PD2:
 Rev A 4.0 mm Bare IIIa -> Clr 4.00/3.00 PASS, Crp 4.00/8.00 -50% FAIL
 ECO #1 +2x16 mm Air Slot -> Crp 12.20/8.00 PASS (Clr 4.00 fails 4.44 @ 5000 m!)
 ECO #2 6.5 mm + Group I CTI>=600 + Slot -> Clr 6.50 PASS @ 5000 m, Crp 12.97/4.00 PASS
 Rev B +IEC 60664-3 Conformal Coat PD1 -> Clr 6.50/3.00, Crp 12.97/3.00 +332% PASS).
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
C_VIOLET   = (186, 128, 255)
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
# LIVE IEC 60664-1 VOLTAGE SWEEP SCOPE (EXACT calcExtIecCreepage DATA)
# =============================================================================
def _iec_req_creepage_reinforced(v_rms, mode="iii_pd2"):
    """Exact Reinforced Creepage (mm) vs Working Voltage (50..800 Vrms) from IEC Table F.4."""
    if mode == "iii_pd2":
        # Group IIIa PD2 Reinforced = 2x Basic (clamped >= 3.0 mm clearance)
        raw = 2.0 * (v_rms / 100.0)
        return max(3.0, raw)
    elif mode == "i_pd2":
        # Group I (CTI >= 600) PD2 Reinforced = 2x Basic (4.0 mm @ 400 Vrms)
        raw = 1.0 * (v_rms / 100.0)
        return max(3.0, raw)
    else:
        # IEC 60664-3 Conformal Coat (PD1) Reinforced (2.0 mm @ 400 V, clamped >= 3.0 mm)
        raw = 0.50 * (v_rms / 100.0) + (0.002 * max(0.0, v_rms - 400.0))
        return max(3.0, raw)


def draw_iec_scope(draw, box, t_sec, actual_crp=4.0, mode="iii_pd2", sweep_prog=1.0, show_compare=False):
    """Live IEC 60664-1 Required Creepage vs Working Voltage Scope (50..800 Vrms)."""
    x0, y0, x1, y1 = box
    rrect(draw, box, r=18, fill=(7, 12, 22, 244), outline=(58, 96, 148, 205), width=2)

    f_h = fnt("mbold", 19)
    f_s = fnt("mreg", 17)
    draw.text((x0 + 20, y0 + 12), "IEC 60664-1 REINFORCED CREEPAGE vs V_rms", font=f_h, fill=C_CYAN)

    if show_compare:
        tag, tc = "4.00 -> 12.97 mm PASS", C_GREEN
    elif actual_crp >= 12.5 and mode == "pd1":
        tag, tc = "12.97 / 3.00 mm (+332%)", C_GREEN
    elif actual_crp >= 12.5:
        tag, tc = "12.97 / 4.00 mm (+224%)", C_GREEN
    elif actual_crp >= 12.0:
        tag, tc = "12.20 / 8.00 mm (SLOT)", C_AMBER
    else:
        tag, tc = "4.00 / 8.00 mm (-50%!)", C_RED
    bb = draw.textbbox((0, 0), tag, font=f_h)
    draw.text((x1 - 20 - (bb[2] - bb[0]), y0 + 12), tag, font=f_h, fill=tc)

    px0, py0, px1, py1 = x0 + 62, y0 + 46, x1 - 22, y1 - 34
    pw, ph = px1 - px0, py1 - py0

    # Y axis: 0..16 mm; X axis: 50..800 Vrms; marker at 400 Vrms
    def vx(v):
        return px0 + ((v - 50.0) / 750.0) * pw

    def my(mm):
        return py1 - (max(0.0, min(16.0, mm)) / 16.0) * ph

    draw.rectangle((px0, py0, px1, py1), fill=(10, 18, 30, 246))

    for mm in (0, 4, 8, 12, 16):
        gy = int(my(mm))
        draw.line((px0, gy, px1, gy), fill=(48, 70, 102, 150), width=1)
        draw.text((x0 + 8, gy - 9), f"{mm:2d}mm", font=f_s, fill=C_MUTED)

    for vv in (100, 250, 400, 600, 800):
        gx = int(vx(vv))
        col_g = C_GOLD if vv == 400 else (48, 70, 102, 130)
        draw.line((gx, py0, gx, py1), fill=col_g, width=2 if vv == 400 else 1)
        draw.text((gx - 18, py1 + 6), f"{vv}V", font=f_s, fill=C_GOLD if vv == 400 else C_MUTED)

    draw.rectangle((px0, py0, px1, py1), outline=(74, 110, 160, 190), width=1)

    max_v = 50.0 + 750.0 * max(0.08, min(1.0, sweep_prog))

    def plot_req(m_id, col, w=4):
        pts = []
        for i in range(41):
            v = 50.0 + (i / 40.0) * (max_v - 50.0)
            pts.append((vx(v), my(_iec_req_creepage_reinforced(v, m_id))))
        if len(pts) > 1:
            draw.line(pts, fill=col, width=w, joint="curve")

    # Always show 3.0 mm Air Clearance baseline in subtle cyan
    y_clr = int(my(3.0))
    draw.line((px0, y_clr, px1, y_clr), fill=(56, 218, 255, 160), width=2)

    if show_compare:
        plot_req("iii_pd2", (255, 76, 98, 230), w=3)
        plot_req("pd1",     (34, 236, 152, 240), w=4)
        # Actual horizontal lines: Rev A 4.0 mm (red) vs Rev B 12.97 mm (green)
        draw.line((px0, int(my(4.0)),   px1, int(my(4.0))),   fill=C_RED,   width=3)
        draw.line((px0, int(my(12.97)), px1, int(my(12.97))), fill=C_GREEN, width=4)
        pill(draw, px0 + 185, int(my(12.97)) + 26, "REV B SLOT: 12.97 mm PASS", fnt("mbold", 15),
             fg=C_GREEN, bg=(8, 38, 26, 246), border=C_GREEN, px=10, py=4, radius=8, width=1)
        pill(draw, px1 - 175, int(my(4.0)) - 22, "REV A BARE: 4.00 mm FAIL", fnt("mbold", 15),
             fg=C_RED, bg=(52, 12, 20, 246), border=C_RED, px=10, py=4, radius=8, width=1)
    else:
        col_req = C_RED if mode == "iii_pd2" else (C_AMBER if mode == "i_pd2" else C_GREEN)
        plot_req(mode, col_req, w=4)
        y_act = int(my(actual_crp))
        col_act = C_GREEN if actual_crp >= _iec_req_creepage_reinforced(400.0, mode) else C_RED
        draw.line((px0, y_act, px1, y_act), fill=col_act, width=4)
        # 400 Vrms operating point dot
        x400 = int(vx(400.0))
        yreq = int(my(_iec_req_creepage_reinforced(400.0, mode)))
        draw.ellipse((x400 - 7, yreq - 7, x400 + 7, yreq + 7), fill=C_GOLD, outline=C_WHITE, width=2)
        draw.ellipse((x400 - 7, y_act - 7, x400 + 7, y_act + 7), fill=col_act, outline=C_WHITE, width=2)
        lbl_a = f"ACTUAL CREEPAGE: {actual_crp:.2f} mm"
        pill(draw, px0 + 185, max(py0 + 24, min(py1 - 24, y_act - 24 if actual_crp < 10 else y_act + 24)),
             lbl_a, fnt("mbold", 15), fg=col_act, bg=(10, 18, 30, 246), border=col_act, px=10, py=4, radius=8, width=1)


# =============================================================================
# SHOT 1 — ACT 1 HOOK: OPTICAL MACRO <-> 4 kV HI-POT CORONA FLASHOVER
# =============================================================================
def render_s1_hook(plate_opt, plate_arc, t, dur, caption=""):
    switch_t = 19.2
    blend = ease_in_out((t - switch_t) / 0.85)
    # Subtle HV plasma flicker when arc is active
    flicker = 1.0 if blend < 0.5 else (0.86 + 0.14 * math.sin(t * 28.0) * math.cos(t * 17.0))
    eff_b = max(0.0, min(1.0, blend * flicker))

    kb_a = ken_burns(plate_opt, t / dur, 1.00, 1.04, 0, 0, 0, -10)
    if eff_b <= 0.001:
        frame = kb_a
    elif eff_b >= 0.999:
        frame = ken_burns(plate_arc, t / dur, 1.00, 1.04, 0, 0, 0, -10)
    else:
        kb_b = ken_burns(plate_arc, t / dur, 1.00, 1.04, 0, 0, 0, -10)
        frame = Image.blend(kb_a, kb_b, eff_b)

    frame = add_cinematic_scrim(frame, top_h=285, bot_h=550, top_a=0.78, bot_a=0.88)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    if blend > 0.15:
        a_tag = ease_out_cubic((t - 19.8) / 0.45)
        d.line((520, 885, 290, 620), fill=(*C_VIOLET, int(245 * a_tag)), width=4)
        d.ellipse((512, 877, 528, 893), fill=(*C_WHITE, int(255 * a_tag)))
        pill(d, 310, 580, "4.0 kV HI-POT FLASHOVER!", fnt("mbold", 20),
             fg=C_WHITE, bg=(66, 16, 86, int(246 * a_tag)), border=(*C_VIOLET, int(245 * a_tag)), px=16, py=8)

        d.line((465, 1085, 290, 1265), fill=(*C_RED, int(245 * a_tag)), width=4)
        pill(d, 325, 1305, "CARBONIZED TRACK: 4.0 < 8.0 mm!", fnt("mbold", 19),
             fg=C_WHITE, bg=(74, 12, 24, int(246 * a_tag)), border=(*C_RED, int(245 * a_tag)), px=14, py=7)

    draw_top_header(d, "UL / TUV SAFETY LAB · 400 Vrms REINFORCED",
                    "Passed Clearance — Yet Arcs at 4 kV!", "CASE-08 · HV", C_VIOLET if blend > 0.5 else C_CYAN)

    # Interactive mode toggle pill
    tx0, ty0, tx1, ty1 = 195, 206, 885, 266
    rrect(d, (tx0, ty0, tx1, ty1), r=30, fill=(10, 16, 28, 236), outline=(74, 108, 158, 195), width=2)
    thumb_x0 = int(lerp(tx0 + 6, (tx0 + tx1) // 2 + 4, blend))
    thumb_x1 = thumb_x0 + 332
    d.rounded_rectangle((thumb_x0, ty0 + 6, thumb_x1, ty1 - 6), radius=24,
                        fill=(18, 66, 98, 245) if blend < 0.5 else (92, 22, 118, 245),
                        outline=C_CYAN if blend < 0.5 else C_VIOLET, width=2)
    d.text((tx0 + 52, ty0 + 17), "OPTICAL MACRO", font=fnt("mbold", 22), fill=C_WHITE if blend < 0.5 else C_MUTED)
    d.text(((tx0 + tx1) // 2 + 24, ty0 + 17), "4 kV HI-POT ARC", font=fnt("mbold", 22), fill=C_WHITE if blend >= 0.5 else C_MUTED)

    cy0 = 1442
    rrect(d, (46, cy0, W - 46, cy0 + 286), r=22, fill=C_BG_CARD,
          outline=(*C_RED, 225) if blend > 0.5 else C_BORDER, width=3 if blend > 0.5 else 2)
    d.text((74, cy0 + 20), "REV A · 4.0 mm BARE · GROUP IIIa FR-4 · PD2", font=fnt("mbold", 20), fill=C_GOLD)
    st_lbl = "FAIL · CREEPAGE -50%" if blend > 0.5 else "CLEARANCE: 4.0/3.0 OK"
    pill(d, W - 198, cy0 + 34, st_lbl, fnt("mbold", 18),
         fg=C_RED if blend > 0.5 else C_GREEN,
         bg=(56, 12, 22, 240) if blend > 0.5 else (8, 42, 30, 240),
         border=C_RED if blend > 0.5 else C_GREEN, px=14, py=6, radius=10)

    tiles = [
        ("AIR CLEARANCE", "4.00 mm", "REQ 3.00 (PASS)", C_GREEN),
        ("CREEPAGE",      "4.00 mm", "REQ 8.00 (-50%!)", C_RED),
        ("MASK CREDIT",   "0.00 mm", "LPI = BARE FR-4", C_AMBER),
    ]
    tw = 304
    for i, (k, val, sub, col) in enumerate(tiles):
        bx = 72 + i * (tw + 14)
        by = cy0 + 76
        rrect(d, (bx, by, bx + tw, by + 178), r=16, fill=(12, 18, 32, 238), outline=(*col, 180), width=2)
        d.text((bx + 18, by + 16), k, font=fnt("mbold", 19), fill=C_MUTED)
        d.text((bx + 18, by + 56), val, font=fnt("mbold", 38), fill=col)
        d.text((bx + 18, by + 124), sub, font=fnt("mbold", 18), fill=C_WHITE)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 2 — ACT 2: 300x IPC-TM-650 CLEARANCE vs CREEPAGE CARBON TRACKING
# =============================================================================
def render_s2_xsec_physics(plate_xsec, t, dur, caption=""):
    frame = ken_burns(plate_xsec, t / dur, 1.00, 1.06, 0, 0, 0, -16)
    frame = add_cinematic_scrim(frame, top_h=260, bot_h=545, top_a=0.80, bot_a=0.90)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    pulse = 0.5 + 0.5 * math.sin(t * 7.5)
    # Upper Air Clearance dashed arc over the copper gap (x=370..710, y=640..810)
    d.arc((365, 650, 715, 895), start=200, end=340, fill=(*C_VIOLET, int(190 + 60 * pulse)), width=6)
    pill(d, 540, 595, "AIR CLEARANCE: 3.00 mm REQ (4.0 kV U_imp)", fnt("mbold", 19),
         fg=C_VIOLET, bg=(42, 16, 68, 244), border=C_VIOLET, px=16, py=8)

    # Lower Surface Creepage callout pointing straight at carbonized craters in FR-4
    d.line((540, 1110, 540, 1215), fill=C_RED, width=4)
    d.ellipse((532, 1102, 548, 1118), fill=C_GOLD)
    pill(d, 540, 1255, "SURFACE CREEPAGE: 8.00 mm REQ (CTI IIIa!)", fnt("mbold", 19),
         fg=C_WHITE, bg=(74, 12, 24, 246), border=C_RED, px=16, py=8)

    draw_top_header(d, "300x IPC-TM-650 METALLOGRAPHY · CTI TRACKING",
                    "Air Clearance vs Carbon Creepage", "4.0 kV / PD2", C_RED)

    sweep = ease_out_cubic(min(1.0, t / 8.5))
    draw_iec_scope(d, (46, 1392, W - 46, 1744), t, actual_crp=4.0, mode="iii_pd2", sweep_prog=sweep)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 3 — ACT 3: 3 DEADLY HIGH-VOLTAGE SAFETY TRAPS TURRET
# =============================================================================
def render_s3_traps(plates, t, dur, caption=""):
    """
    plates = (topdown_fail, topdown_slot, xsec_track)
    Synced to vo_03_traps.wav pauses:
      - Trap 1 (0.0  .. 26.4s): Standard LPI Solder Mask != Insulation (0 mm credit!)
      - Trap 2 (26.4 .. 48.2s): Narrow Milled Slot < IEC Dimension X (0.8 < 1.0 mm -> +0.00 mm!)
      - Trap 3 (48.2 .. dur):   5000 m High-Altitude Paschen Trap (k_alt=1.48x -> 4.44 mm Clearance!)
    """
    if t < 26.4:
        idx = 0
        lt = t / 26.4
        base = ken_burns(plates[0], lt, 1.00, 1.07, 0, 0, 0, -12)
        trap_title = "TRAP 1: SOLDER MASK IS NOT INSULATION"
        trap_sub   = "20 um LPI MASK HAS PINHOLES -> 0 mm IEC CREDIT!"
    elif t < 48.2:
        idx = 1
        lt = (t - 26.4) / 21.8
        base = ken_burns(plates[1], lt, 1.02, 1.10, 0, 0, 0, 0)
        trap_title = "TRAP 2: SLOT NARROWER THAN IEC 'X'"
        trap_sub   = "0.80 mm SLOT < X=1.00 mm (PD2) -> BRIDGED BY DUST!"
    else:
        idx = 2
        lt = (t - 48.2) / max(1.0, dur - 48.2)
        base = ken_burns(plates[2], lt, 1.02, 1.08, 0, 0, 16, -12)
        trap_title = "TRAP 3: 5000 m ALTITUDE AIR-SLOT MYTH"
        trap_sub   = "k_alt = 1.48x -> 4.44 mm REQ! SLOT ADDS 0 mm CLEARANCE!"

    frame = add_cinematic_scrim(base, top_h=285, bot_h=550, top_a=0.80, bot_a=0.92)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    pulse = 0.5 + 0.5 * math.sin(t * 9.0)
    if idx == 0:
        d.rounded_rectangle((330, 560, 745, 1340), radius=18,
                            fill=(255, 62, 82, int(22 + 18 * pulse)), outline=C_RED, width=5)
        pill(d, 540, 515, "LPI MASK = BARE FR-4 UNDER IEC!", fnt("mbold", 20),
             fg=C_WHITE, bg=(74, 12, 24, 246), border=C_GOLD, px=16, py=8)
    elif idx == 1:
        d.rounded_rectangle((435, 310, 645, 1410), radius=24,
                            fill=(255, 62, 82, int(24 + 22 * pulse)), outline=C_RED, width=5)
        pill(d, 540, 955, "W < X (0.8 < 1.0 mm) -> +0 mm GAIN!", fnt("mbold", 20),
             fg=C_GOLD, bg=(74, 12, 24, 248), border=C_RED, px=16, py=8)
    else:
        d.arc((365, 650, 715, 895), start=200, end=340, fill=C_RED, width=7)
        pill(d, 540, 595, "5000 m THIN AIR: 4.00 < 4.44 mm FLASH!", fnt("mbold", 20),
             fg=C_WHITE, bg=(74, 12, 24, 248), border=C_GOLD, px=16, py=8)

    draw_top_header(d, "UL / IEC SAFETY AUDIT · 3 FATAL HV TRAPS",
                    "Why High-Voltage Boards Fail Hi-Pot", f"TRAP {idx + 1} / 3", C_RED)

    for i, lbl in enumerate(["1. LPI MASK", "2. SLOT < X", "3. 5000m ALT"]):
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
        [("MASK CREDIT", "0.00 mm", C_RED), ("CONFORMAL", "IEC 60664-3", C_CYAN), ("PD2 -> PD1", "8.0 -> 3.0", C_GREEN)]
        if idx == 0 else
        ([("PD2 MIN X", "1.00 mm", C_GOLD), ("PD3 MIN X", "1.50 mm", C_AMBER), ("0.8 mm SLOT", "+0 mm FAIL", C_RED)]
         if idx == 1 else
         [("ALT FACTOR", "k_alt 1.48x", C_AMBER), ("5000m REQ", "4.44 mm", C_RED), ("4.0 mm GAP", "-0.44 FAIL", C_RED)])
    )
    for i, (k, v, col) in enumerate(metrics):
        bx = 74 + i * 314
        rrect(d, (bx, cy0 + 112, bx + 298, cy0 + 266), r=16, fill=(12, 18, 32, 240), outline=(*col, 185), width=2)
        d.text((bx + 18, cy0 + 128), k, font=fnt("mbold", 19), fill=C_MUTED)
        d.text((bx + 18, cy0 + 174), v, font=fnt("mbold", 33), fill=col)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 4 — ACT 4A: LIVE 4-STEP IEC 60664-1 ECO WORKSTATION (1:1 CASE-08 SYNC)
# =============================================================================
ECO_STAGES = [
    {
        "t0": 0.0, "label": "REV A", "status": "CRP FAIL", "col": C_RED,
        "desc": "4.0 mm BARE · GROUP IIIa FR-4 · STANDARD MASK",
        "clr": 4.00, "crp": 4.00, "req": 8.00,
        "warn": "FAIL: CREEPAGE 4.00 / 8.00 mm (-50% SHORT!)",
        "mode": "iii_pd2", "blend": 0.0,
    },
    {
        "t0": 26.8, "label": "ECO #1", "status": "SLOT OK", "col": C_AMBER,
        "desc": "+ 2.0x16 mm CNC AIR SLOT @ 4.0 mm · GROUP IIIa",
        "clr": 4.00, "crp": 12.20, "req": 8.00,
        "warn": "CREEPAGE +8.20 -> 12.20 mm! (CLR 4.00 FAILS 5000m!)",
        "mode": "iii_pd2", "blend": 0.55,
    },
    {
        "t0": 58.8, "label": "ECO #2", "status": "CTI 600+", "col": C_CYAN,
        "desc": "6.5 mm GAP + GROUP I (CTI>=600) + 2x16 SLOT",
        "clr": 6.50, "crp": 12.97, "req": 4.00,
        "warn": "CLR 6.50 PASSES 5000m (4.44)! REQ CUT 8->4 mm!",
        "mode": "i_pd2", "blend": 0.85,
    },
    {
        "t0": 80.5, "label": "REV B", "status": "CERT PASS", "col": C_GREEN,
        "desc": "6.5 mm + GROUP I + 2x16 SLOT + IEC 60664-3 COAT",
        "clr": 6.50, "crp": 12.97, "req": 3.00,
        "warn": "PD1 COAT: CLR 6.50/3.00 · CRP 12.97/3.00 (+332% PASS!)",
        "mode": "pd1", "blend": 1.0,
    },
]


def render_s4_eco_workstation(plate_fail, plate_slot, t, dur, caption=""):
    cur_idx = 0
    for i, st in enumerate(ECO_STAGES):
        if t >= st["t0"]:
            cur_idx = i
    st = ECO_STAGES[cur_idx]
    prev = ECO_STAGES[max(0, cur_idx - 1)]
    tr = ease_in_out((t - st["t0"]) / 1.3) if cur_idx > 0 else 1.0

    b_val = lerp(prev["blend"], st["blend"], tr)
    im_a = ken_burns(plate_fail, t / dur, 1.00, 1.03, 0, 0, 0, 0)
    if b_val <= 0.001:
        frame = im_a
    elif b_val >= 0.999:
        frame = ken_burns(plate_slot, t / dur, 1.00, 1.03, 0, 0, 0, 0)
    else:
        im_b = ken_burns(plate_slot, t / dur, 1.00, 1.03, 0, 0, 0, 0)
        frame = Image.blend(im_a, im_b, b_val)

    frame = add_cinematic_scrim(frame, top_h=300, bot_h=650, top_a=0.80, bot_a=0.92)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    if cur_idx == 1:
        pill(d, 540, 1185, "2.0x16 mm SLOT -> 12.20 mm DETOUR!", fnt("mbold", 21),
             fg=C_AMBER, bg=(46, 28, 10, 244), border=C_AMBER, px=16, py=8)
    elif cur_idx == 2:
        pill(d, 540, 1185, "6.5 mm + GROUP I CTI>=600 -> 5000m OK!", fnt("mbold", 21),
             fg=C_CYAN, bg=(8, 32, 52, 246), border=C_CYAN, px=16, py=8)
    elif cur_idx == 3:
        pill(d, 540, 1185, "CERTIFIED PASS: +332% CREEPAGE MARGIN!", fnt("mbold", 21),
             fg=C_GREEN, bg=(8, 42, 30, 246), border=C_GREEN, px=18, py=8)

    draw_top_header(d, "PCB ENGINEERING TOOLKIT 3D · LIVE ECO",
                    "IEC 60664-1 Isolation Recovery", f"{st['label']} · {st['status']}", st["col"])

    for i, s_item in enumerate(ECO_STAGES):
        bx = 46 + i * 250
        is_cur = (i == cur_idx)
        is_done = (i < cur_idx)
        bg = (*s_item["col"], 55) if is_cur else ((16, 42, 32, 224) if is_done else (12, 18, 32, 220))
        bdr = s_item["col"] if is_cur else (C_GREEN if is_done else (58, 78, 110, 160))
        rrect(d, (bx, 206, bx + 236, 260), r=14, fill=bg, outline=bdr, width=3 if is_cur else 2)
        d.text((bx + 20, 219), s_item["label"], font=fnt("mbold", 22), fill=C_WHITE if (is_cur or is_done) else C_MUTED)
        dot_c = s_item["col"] if is_cur else (C_GREEN if is_done else (90, 110, 140))
        d.ellipse((bx + 198, 223, bx + 218, 243), fill=dot_c)

    cur_clr = lerp(prev["clr"], st["clr"], tr)
    cur_crp = lerp(prev["crp"], st["crp"], tr)
    cur_req = lerp(prev["req"], st["req"], tr)

    cy0 = 1286
    rrect(d, (46, cy0, W - 46, cy0 + 462), r=24, fill=C_BG_CARD, outline=(*st["col"], 225), width=3)
    d.text((74, cy0 + 18), st["desc"], font=fnt("mbold", 20), fill=C_WHITE)

    kpis = [
        ("CLEARANCE", f"{cur_clr:.2f} mm",
         "5000m PASS!" if cur_idx >= 2 else "4.44 @ 5000m",
         C_GREEN if cur_idx >= 2 else C_AMBER),
        ("ACTUAL CRP", f"{cur_crp:.2f} mm",
         "+332% PASS!" if cur_idx == 3 else ("+224% PASS" if cur_idx == 2 else ("+8.20 SLOT" if cur_idx == 1 else "-50% FAIL!")),
         C_GREEN if cur_idx >= 2 else (C_AMBER if cur_idx == 1 else C_RED)),
        ("REQ CRP", f"{cur_req:.2f} mm",
         "PD1 COAT" if cur_idx == 3 else ("CTI>=600" if cur_idx == 2 else "GROUP IIIa"),
         C_GREEN if cur_idx == 3 else (C_CYAN if cur_idx == 2 else C_RED)),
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
          fill=(10, 44, 32, 244) if cur_idx == 3 else ((10, 34, 52, 244) if cur_idx == 2 else ((58, 36, 10, 242) if cur_idx == 1 else (62, 12, 22, 244))),
          outline=st["col"], width=2)
    d.text((92, wy0 + 12), st["warn"], font=fnt("mbold", 19), fill=st["col"])

    draw_iec_scope(d, (72, cy0 + 272, W - 72, cy0 + 444), t, actual_crp=cur_crp, mode=st["mode"], sweep_prog=1.0)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 5 — ACT 4B: 100x PIXEL-LOCKED TOP-DOWN SPLIT-CALIPER PROOF
# =============================================================================
def render_s5_split_caliper(plate_fail, plate_slot, t, dur, caption=""):
    if t < 2.2:
        sx = lerp(0.24, 0.78, ease_in_out(t / 2.2))
    elif t < 11.5:
        sx = 0.50 + 0.28 * math.cos((t - 2.2) * 0.80)
    else:
        sx = lerp(0.50 + 0.28 * math.cos(9.3 * 0.80), 0.50, ease_in_out((t - 11.5) / 2.8))
    split_x = int(W * sx)

    im_l = ken_burns(plate_fail, t / dur, 1.00, 1.03, 0, 0, 0, 0)
    im_r = ken_burns(plate_slot, t / dur, 1.00, 1.03, 0, 0, 0, 0)
    comp = im_r.copy()
    comp.paste(im_l.crop((0, 0, split_x, H)), (0, 0))
    frame = add_cinematic_scrim(comp, top_h=275, bot_h=545, top_a=0.78, bot_a=0.90)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    d.line((split_x, 210, split_x, 1380), fill=(*C_GOLD, 95), width=12)
    d.line((split_x, 210, split_x, 1380), fill=C_WHITE, width=4)
    hy = 960
    d.ellipse((split_x - 32, hy - 32, split_x + 32, hy + 32), fill=(12, 18, 32, 245), outline=C_GOLD, width=4)
    d.text((split_x - 19, hy - 14), "<->", font=fnt("mbold", 22), fill=C_GOLD)

    pill(d, 238, 246, "REV A: 4.0 mm BARE IIIa", fnt("mbold", 20),
         fg=C_RED, bg=(64, 12, 22, 244), border=C_RED, px=16, py=8)
    pill(d, W - 252, 246, "REV B: 6.5 mm + 2x16 SLOT", fnt("mbold", 20),
         fg=C_GREEN, bg=(8, 42, 30, 244), border=C_GREEN, px=16, py=8)

    draw_top_header(d, "100x HV SAFETY PROOF · SIDE BY SIDE",
                    "Carbon Tracking vs CNC Air Slot", "12.97 mm PASS", C_GREEN)

    draw_iec_scope(d, (46, 1392, W - 46, 1744), t, show_compare=True)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 6 — ACT 5: 7 HIGH-VOLTAGE ISOLATION RULES + CASE-08 CTA
# =============================================================================
RULES_LIST = [
    ("01", "Separate Air Clearance (U_imp/alt) from Surface Creepage (V_rms/CTI)"),
    ("02", "Reinforced Insulation = 2x Basic Creepage & +1 impulse voltage step"),
    ("03", "Standard LPI mask = 0 mm credit (only IEC 60664-3 coat earns PD1)"),
    ("04", "Mill air slots >= 1.5-2.0 mm (> IEC X) & overhang past pad ends"),
    ("05", "Milled slots add 0 mm Clearance (widen gap or add solid barrier)"),
    ("06", "Scale Air Clearance by Table A.2 above 2000 m (1.48x at 5000 m)"),
    ("07", "Verify IEC 60664-1 / 62368-1 live in Toolkit 3D v10 -> CASE-08"),
]

# Synced to vo_05_rule.wav natural breath pauses (5.5, 16.5, 23.0, 33.0, 44.5, 53.0, 62.5)
RULE_CUES = [5.5, 16.5, 23.0, 33.0, 44.5, 53.0, 62.5]


def render_s6_rules(plate_hero, t, dur, caption=""):
    frame = ken_burns(plate_hero, t / dur, 1.00, 1.06, 0, 0, 0, -15)
    frame = frame.point(lambda v: int(v * 0.40))
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    draw_top_header(d, "HV SAFETY CHECKLIST · IEC 60664-1 / 62368-1",
                    "7 High-Voltage Isolation Rules", "SAVE THIS", C_GOLD)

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
    d.text((80, by + 126), "CASE-08 · 400 Vrms HV Creepage & Slots", font=fnt("mbold", 25), fill=C_GOLD)
    pill(d, 265, by + 206, "CRP: 4.0 -> 12.97 mm", fnt("mbold", 22),
         fg=C_GREEN, bg=(8, 42, 30, 244), border=C_GREEN, px=18, py=9)
    pill(d, 745, by + 206, "5000 m ALT: PASS", fnt("mbold", 22),
         fg=C_CYAN, bg=(8, 32, 52, 244), border=C_CYAN, px=18, py=9)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)
