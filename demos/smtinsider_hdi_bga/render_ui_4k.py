#!/usr/bin/env python3
"""
True 4K (3840x2160) SMTInsider UI Master — HDI Microvia & BGA Fanout (ext-hdi-bga).
100% engine-verified numbers from calcExtHdiBga(), BGA_PITCH_PRESETS, HDI_STRUCTURES.
Embeds our native 1920x1080 PBR 3D cutaway (/tmp/hdi_vid/app_vp_3d.ppm).
"""
import os
from PIL import Image, ImageDraw, ImageFont

W, H = 3840, 2160
WORKDIR = "/tmp/hdi_vid"

FONT_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_MONO_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

BG = (9, 13, 20)
PANEL = (13, 19, 30)
CARD = (16, 24, 37)
BORDER = (46, 66, 92)
CYAN = (0, 229, 255)
TEAL = (83, 209, 204)
AMBER = (255, 174, 34)
GOLD = (221, 187, 131)
ORANGE = (255, 108, 36)
CRIMSON = (239, 68, 68)
GREEN = (34, 228, 128)
WHITE = (244, 248, 252)
SLATE_LT = (196, 210, 226)
SLATE = (138, 156, 178)

_FC = {}


def F(path, sz):
    k = (path, sz)
    if k not in _FC:
        _FC[k] = ImageFont.truetype(path, sz)
    return _FC[k]


def blend(c, frac, base=CARD):
    return (
        int(base[0] * (1.0 - frac) + c[0] * frac),
        int(base[1] * (1.0 - frac) + c[1] * frac),
        int(base[2] * (1.0 - frac) + c[2] * frac),
    )


def rr(d, box, r=14, fill=PANEL, outline=BORDER, width=2):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def main():
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # =========================================================================
    # TOP MENUBAR & 2-ROW DOMAIN NAVIGATION (y = 0..176)
    # =========================================================================
    d.rectangle((0, 0, W, 50), fill=(7, 11, 18))
    d.line((0, 50, W, 50), fill=(32, 46, 66), width=2)
    mx = 24
    for item in ["File", "Program Function", "Tools", "Help"]:
        d.text((mx, 14), item, font=F(FONT_SANS, 21), fill=SLATE_LT)
        mx += int(d.textlength(item, font=F(FONT_SANS, 21))) + 46

    rx = W - 24
    for label, col, hi in [("Exit", SLATE, False), ("Share", SLATE_LT, False), ("DFM Report", TEAL, True),
                           ("A/B Compare", SLATE_LT, False), ("Pin A", SLATE_LT, False), ("Jump to Module ⌘K", SLATE_LT, False)]:
        tw = int(d.textlength(label, font=F(FONT_SANS, 19))) + 28
        rx -= tw
        rr(d, (rx, 9, rx + tw, 41), r=8, fill=blend(TEAL, 0.16, (10, 16, 26)) if hi else (14, 21, 32),
           outline=TEAL if hi else (38, 54, 76), width=2)
        d.text((rx + 14, 14), label, font=F(FONT_SANS, 19), fill=col)
        rx -= 12

    # Row 1: Domain Categories (Vias, HDI & BGA 4 ACTIVE!)
    cats = [
        ("SI & High-Speed", "10", False),
        ("Vias, HDI & BGA", "4", True),
        ("Power & Thermal", "5", False),
        ("Safety, HV & EMI", "3", False),
        ("DFM & SMT", "3", False),
        ("RF & Circuits", "6", False),
    ]
    cx = 22
    vias_tab_rect = None
    for name, cnt, active in cats:
        txt = f"{name}  {cnt}"
        tw = int(d.textlength(txt, font=F(FONT_SANS_B if active else FONT_SANS, 23))) + 44
        rect = (cx, 58, cx + tw, 108)
        if active:
            vias_tab_rect = rect
        rr(d, rect, r=12,
           fill=blend(TEAL, 0.22, (12, 20, 32)) if active else (13, 19, 30),
           outline=CYAN if active else (36, 52, 74), width=3 if active else 2)
        d.text((cx + 22, 69), txt, font=F(FONT_SANS_B if active else FONT_SANS, 23),
               fill=WHITE if active else SLATE_LT)
        cx += tw + 14

    # Row 2: Modules inside Vias, HDI & BGA (4 tabs — HDI Microvia & BGA ACTIVE!)
    mods = [
        ("Via Properties (IPC-2152)", False),
        ("Padstack Calculator (IPC-2221)", False),
        ("Via Stitching & RF Fence", False),
        ("HDI Microvia & BGA (IPC-2226A / WP-023)", True),
    ]
    mw_unit = (W - 44 - 54) // 4
    mx = 22
    hdi_tab_rect = None
    for i, (mname, active) in enumerate(mods):
        x1 = (W - 22) if i == len(mods) - 1 else (mx + mw_unit)
        rect = (mx, 118, x1, 166)
        if active:
            hdi_tab_rect = rect
        rr(d, rect, r=11,
           fill=blend(AMBER, 0.18, (14, 20, 30)) if active else (12, 18, 28),
           outline=GOLD if active else (34, 49, 70), width=3 if active else 2)
        tw = int(d.textlength(mname, font=F(FONT_SANS_B if active else FONT_SANS, 21)))
        d.text((mx + (x1 - mx - tw) // 2, 129), mname,
               font=F(FONT_SANS_B if active else FONT_SANS, 21),
               fill=GOLD if active else SLATE_LT)
        mx = x1 + 18

    print(f"[render_ui_4k] vias_tab_rect={vias_tab_rect}, hdi_tab_rect={hdi_tab_rect}")

    # =========================================================================
    # LEFT SIDEBAR (x = 22..464, y = 188..2092)
    # =========================================================================
    rr(d, (22, 188, 464, 902), r=16, fill=PANEL, outline=BORDER, width=2)
    d.text((40, 206), "GLOBAL OPTIONS", font=F(FONT_SANS_B, 22), fill=WHITE)
    d.text((314, 209), "HDI Metric", font=F(FONT_MONO_B, 17), fill=TEAL)

    rr(d, (40, 250, 244, 296), r=9, fill=CARD, outline=(42, 60, 84), width=2)
    d.text((104, 262), "Imperial", font=F(FONT_SANS, 19), fill=SLATE)
    rr(d, (254, 250, 446, 296), r=9, fill=blend(TEAL, 0.25, CARD), outline=TEAL, width=2)
    d.text((318, 262), "Metric", font=F(FONT_SANS_B, 19), fill=WHITE)

    side_fields = [
        ("HDI DESIGN STANDARD", "IPC-2226A / IPC-6012E"),
        ("LAMINATE Tg / CTE-Z", "170 °C  |  55 ppm/°C"),
        ("REFLOW PROFILE (SAC305)", "260 °C Peak  |  3× Cycles"),
        ("VIPPO STANDARD", "IPC-4761 Type VII (Cu)"),
        ("WP-023 INTERFACE AUDIT", "Electrolytic Cu Fill"),
    ]
    sy = 320
    for lbl, val in side_fields:
        d.text((40, sy), lbl, font=F(FONT_MONO, 15), fill=SLATE)
        rr(d, (40, sy + 24, 446, sy + 72), r=9, fill=(10, 16, 26), outline=(42, 60, 84), width=2)
        d.text((54, sy + 37), val, font=F(FONT_MONO_B, 18), fill=WHITE)
        sy += 94

    rr(d, (40, 822, 236, 882), r=11, fill=GOLD, outline=WHITE, width=2)
    d.text((92, 839), "▶ Solve!", font=F(FONT_SANS_B, 22), fill=(12, 16, 24))
    rr(d, (250, 822, 446, 882), r=11, fill=CARD, outline=BORDER, width=2)
    d.text((316, 839), "Print", font=F(FONT_SANS_B, 22), fill=WHITE)

    # Live Telemetry Box
    rr(d, (22, 920, 464, 1344), r=16, fill=PANEL, outline=BORDER, width=2)
    d.text((40, 938), "LIVE TELEMETRY", font=F(FONT_SANS_B, 21), fill=WHITE)
    d.text((262, 941), "● PRE-CHECK OK", font=F(FONT_MONO_B, 16), fill=GREEN)

    tele = [
        ("ASPECT RATIO", "0.75:1", GREEN),
        ("WP-023 RISK", "17.5 / 100", GREEN),
        ("ESCAPE LAYERS", "3 Sig (6L)", CYAN),
        ("ANNULAR RING", "60 µm", TEAL),
        ("HDI STACKUP", "2+N+2", GOLD),
        ("FAB COST", "1.78× (3L)", AMBER),
    ]
    for i, (k, v, c) in enumerate(tele):
        col_i = i % 2
        row_i = i // 2
        tx0 = 40 + col_i * 208
        ty0 = 986 + row_i * 112
        rr(d, (tx0, ty0, tx0 + 196, ty0 + 98), r=11, fill=(10, 16, 26), outline=(42, 62, 88), width=2)
        d.text((tx0 + 12, ty0 + 12), k, font=F(FONT_MONO, 14), fill=SLATE)
        d.text((tx0 + 12, ty0 + 46), v, font=F(FONT_MONO_B, 24), fill=c)

    # Bottom-Left HDI Audit Spec Table
    rr(d, (22, 1362, 464, 2092), r=16, fill=PANEL, outline=BORDER, width=2)
    d.text((40, 1380), "HDI & BGA AUDIT SPEC", font=F(FONT_SANS_B, 21), fill=WHITE)
    specs = [
        ("BGA Ball Pitch", "0.50 mm (VIPPO)", CYAN),
        ("NSMD Pad Ø", "0.26 mm (10.2 mil)", WHITE),
        ("Matrix Size", "16×16 (256 balls)", WHITE),
        ("Signal I/O Balls", "166 (35% PWR/GND)", TEAL),
        ("Dogbone Check", "FAIL (0.114 mm)", ORANGE),
        ("Fanout Mode", "VIPPO Type VII", GOLD),
        ("Trace / Space", "65 / 65 µm", WHITE),
        ("Laser Microvia Ø", "100 µm / 220 µm", WHITE),
        ("Build-Up Diel h", "75 µm (2.95 mil)", WHITE),
        ("Z-CTE Strain", "0.45% / reflow", TEAL),
        ("2T Staggered", "12.3/100 PASS ✓", GREEN),
        ("3T Stacked Cu", "CRITICAL WP-023!", CRIMSON),
        ("3T Staggered Cu", "13.8/100 PASS ✓", GREEN),
        ("AR 1.15:1 Void", "CRITICAL > 1.0!", CRIMSON),
    ]
    ry = 1424
    for lbl, val, c in specs:
        d.text((40, ry), lbl, font=F(FONT_MONO, 15), fill=SLATE)
        vw = int(d.textlength(val, font=F(FONT_MONO_B, 15)))
        d.text((446 - vw, ry), val, font=F(FONT_MONO_B, 15), fill=c)
        d.line((40, ry + 32, 446, ry + 32), fill=(26, 38, 54), width=1)
        ry += 46

    # =========================================================================
    # CENTER WORKSPACE (x = 486..2192, y = 188..2092)
    # =========================================================================
    # --- PRESET BAR (y = 188..300) ---
    rr(d, (486, 188, 2192, 300), r=16, fill=PANEL, outline=BORDER, width=2)
    d.text((510, 202), "BGA PITCH PRESETS — ONE-CLICK HDI FANOUT & MICROVIA SCALING (IPC-2226A)",
           font=F(FONT_MONO_B, 17), fill=GOLD)
    presets = [
        ("1.00 mm (Std)", False),
        ("0.80 mm (FPGA)", False),
        ("0.65 mm (1+N+1)", False),
        ("✓ 0.50 mm (VIPPO 2+N+2)", True),
        ("0.40 mm (3+N+3)", False),
        ("0.35 mm (ELIC)", False),
    ]
    px = 510
    for plbl, act in presets:
        pw = int(d.textlength(plbl, font=F(FONT_MONO_B if act else FONT_MONO, 18))) + 30
        rr(d, (px, 238, px + pw, 286), r=10,
           fill=blend(TEAL, 0.24, CARD) if act else (12, 18, 28),
           outline=CYAN if act else (44, 62, 86), width=3 if act else 2)
        d.text((px + 15, 251), plbl, font=F(FONT_MONO_B if act else FONT_MONO, 18),
               fill=WHITE if act else SLATE_LT)
        px += pw + 14

    # --- PANEL 1: BGA MATRIX & MICROVIA STACK PARAMETERS (y = 316..824) ---
    rr(d, (486, 316, 2192, 824), r=16, fill=PANEL, outline=BORDER, width=2)
    d.text((510, 334), "BGA Matrix, Escape Fanout & Microvia Stack Parameters (IPC-2226A / IPC-6012E)",
           font=F(FONT_SANS_B, 24), fill=WHITE)
    rr(d, (1866, 330, 2170, 372), r=9, fill=blend(GREEN, 0.20, CARD), outline=GREEN, width=2)
    d.text((1892, 341), "● PRE-CHECK OK", font=F(FONT_MONO_B, 18), fill=GREEN)

    param_boxes = [
        ("BGA Ball Pitch", "0.50 mm (VIPPO)", CYAN),
        ("BGA Pad Ø (NSMD)", "0.26 mm", WHITE),
        ("Matrix (N × N)", "16×16 (256 balls)", WHITE),
        ("Signal / PWR Share", "166 I/O (35% P/G)", TEAL),
        ("Min Trace / Space", "65 / 65 µm", WHITE),
        ("Laser Microvia Ø", "100 µm (0.10 mm)", AMBER),
        ("Capture Land Pad Ø", "220 µm (0.22 mm)", WHITE),
        ("Build-Up Dielectric h", "75 µm (2.95 mil)", CYAN),
    ]
    for i, (lbl, val, col) in enumerate(param_boxes):
        ci, ri = i % 4, i // 4
        bx0 = 510 + ci * 418
        by0 = 392 + ri * 90
        d.text((bx0, by0), lbl, font=F(FONT_SANS, 16), fill=SLATE)
        rr(d, (bx0, by0 + 24, bx0 + 402, by0 + 74), r=9, fill=(10, 16, 26), outline=(44, 62, 86), width=2)
        d.text((bx0 + 14, by0 + 37), val, font=F(FONT_MONO_B, 19), fill=col)

    # 4 Prominent KPI Cards (y = 580..718)
    kpis = [
        ("MICROVIA ASPECT RATIO", "0.75 : 1", "75µm / 100µm · <= 0.80 Sweet Spot", GREEN),
        ("WP-023 REFLOW RISK", "17.5 / 100", "LOW RISK · Qualified (2T Cu-Fill)", GREEN),
        ("ESCAPE SIGNAL LAYERS", "3 Sig (6L)", "VIPPO Type VII · 2+N+2 · 1.78×", CYAN),
        ("CAPTURE ANNULAR RING", "60 µm", "PASS >= 50µm (IPC-6012E Class 2/3)", TEAL),
    ]
    for i, (lbl, val, sub, col) in enumerate(kpis):
        kx0 = 510 + i * 418
        rr(d, (kx0, 580, kx0 + 402, 718), r=12, fill=blend(col, 0.14, CARD), outline=col, width=3)
        d.text((kx0 + 16, 594), lbl, font=F(FONT_MONO_B, 15), fill=SLATE_LT)
        d.text((kx0 + 16, 624), val, font=F(FONT_MONO_B, 34), fill=col)
        d.text((kx0 + 16, 682), sub, font=F(FONT_MONO, 14), fill=SLATE_LT)

    # Dogbone vs VIPPO Auto-Selection Banner (y = 732..808)
    rr(d, (510, 732, 2170, 808), r=11, fill=blend(AMBER, 0.14, (14, 18, 26)), outline=AMBER, width=2)
    rr(d, (526, 748, 676, 792), r=7, fill=blend(AMBER, 0.25, (14, 18, 26)), outline=AMBER, width=2)
    d.text((544, 759), "VIPPO RULE", font=F(FONT_MONO_B, 17), fill=AMBER)
    d.text((696, 744), "At 0.50 mm BGA pitch (< 0.65 mm), Dogbone clearance (0.114 mm) fails — VIPPO Type VII required!",
           font=F(FONT_SANS_B, 19), fill=WHITE)
    d.text((696, 774), "Solid electrolytic Copper-Fill (IPC-4761 Type VII) planarizes capture pads & avoids solder-wicking voids.",
           font=F(FONT_SANS, 16), fill=GOLD)

    # --- PANEL 2: IPC-WP-023 STACKING, FILL & WEAK-INTERFACE COMPARISON (y = 842..1252) ---
    rr(d, (486, 842, 2192, 1252), r=16, fill=PANEL, outline=BORDER, width=2)
    d.text((510, 860), "IPC-WP-023 Thermo-Mechanical Reflow Fatigue & Stacking Audit (3× 260°C)",
           font=F(FONT_SANS_B, 23), fill=WHITE)
    rr(d, (1792, 856, 2170, 896), r=9, fill=blend(GREEN, 0.18, CARD), outline=GREEN, width=2)
    d.text((1816, 867), "✓ 2-TIER STACKED CU · LOW RISK", font=F(FONT_MONO_B, 16), fill=GREEN)

    # Left Sub-Box: Stack & Channel Details (510..1276)
    rr(d, (510, 910, 1276, 1234), r=12, fill=(10, 16, 26), outline=(42, 62, 86), width=2)
    geom_rows = [
        ("Active Arrangement", "2-Tier Stacked (2+N+2)", CYAN),
        ("Via Fill Technology", "Copper-Filled (Cu)", GREEN),
        ("Z-CTE Reflow Strain", "0.45% / cycle (Tg 170°C)", TEAL),
        ("Routing Channel Gaps", "L1: 0.240 | In: 0.280 mm", WHITE),
        ("Tracks per Channel", "L1: 1 track | Inner: 1 track", WHITE),
        ("Sequential Lamination", "3 Lam Cycles | 1.78× Cost", GOLD),
    ]
    gy = 928
    for lbl, val, c in geom_rows:
        d.text((530, gy), lbl, font=F(FONT_MONO, 17), fill=SLATE_LT)
        vw = int(d.textlength(val, font=F(FONT_MONO_B, 18)))
        d.text((1254 - vw, gy), val, font=F(FONT_MONO_B, 18), fill=c)
        d.line((530, gy + 36, 1254, gy + 36), fill=(24, 36, 52), width=1)
        gy += 50

    # Right Sub-Box: 5 Strategy Comparison Bars (1294..2170)
    rr(d, (1294, 910, 2170, 1234), r=12, fill=(10, 16, 26), outline=(42, 62, 86), width=2)
    d.text((1314, 922), "WP-023 REFLOW FATIGUE RISK SCORE (0–100 · LOWER = SAFER)",
           font=F(FONT_MONO_B, 15), fill=CYAN)

    bars = [
        ("2T Staggered Cu (0.75)", 12.3, "12.3  LOW RISK PASS", GREEN),
        ("2T Stacked Cu   (0.75)", 17.5, "17.5  QUALIFIED PASS", TEAL),
        ("2T Stacked Epoxy VIPPO", 28.9, "28.9  WARN (Cu Req!)", AMBER),
        ("3T Staggered Cu (0.75)", 13.8, "13.8  LOW RISK PASS", CYAN),
        ("3T Stacked Cu (WP-023)", 29.7, "29.7  CRITICAL ALERT!", CRIMSON),
    ]
    bx0, bx1 = 1586, 1916  # 330px -> scale 0..50 risk cleanly!
    # Vertical 38 WARN threshold line
    x_warn = int(bx0 + (bx1 - bx0) * (38.0 / 50.0))
    d.line((x_warn, 954, x_warn, 1200), fill=AMBER, width=2)
    d.text((x_warn - 38, 1206), "38 WARN", font=F(FONT_MONO_B, 13), fill=AMBER)

    by = 960
    for name, val, tag, col in bars:
        d.text((1314, by + 4), name, font=F(FONT_MONO, 15), fill=SLATE_LT)
        rr(d, (bx0, by, bx1, by + 30), r=6, fill=(18, 28, 42), outline=None)
        fw = int((bx1 - bx0) * min(1.0, val / 50.0))
        rr(d, (bx0, by, bx0 + max(12, fw), by + 30), r=6, fill=col, outline=None)
        d.text((bx1 + 14, by + 4), tag, font=F(FONT_MONO_B, 15), fill=col)
        by += 48

    # --- PANEL 3: HDI ARCHITECTURE & COST LADDER (y = 1268..1546) ---
    rr(d, (486, 1268, 2192, 1546), r=16, fill=PANEL, outline=BORDER, width=2)
    d.text((510, 1286), "HDI Sequential Architecture & Fabrication Cost Ladder (IPC-2226A)",
           font=F(FONT_SANS_B, 23), fill=WHITE)
    cost_note = "Sequential Lamination Drives Cost"
    cnw = int(d.textlength(cost_note, font=F(FONT_MONO, 16)))
    d.text((2170 - cnw, 1290), cost_note, font=F(FONT_MONO, 16), fill=TEAL)

    archs = [
        ("0+N+0 (Std TH)", "1.00× Cost", "1 Lam Cycle", ">= 0.80 mm Dogbone", False),
        ("1+N+1 (HDI I/II)", "1.35× Cost", "2 Lam Cycles", "0.65 mm Class", False),
        ("2+N+2 (HDI III) ★", "1.78× Cost", "3 Lam Cycles", "0.50 mm VIPPO Active", True),
        ("3+N+3 (Deep Seq)", "2.30× Cost", "4 Lam Cycles", "0.40 mm Ultra-Fine", False),
        ("ELIC (Any-Layer)", "3.15× Cost", "5 Lam Cycles", "0.35 mm CSP / Mobile", False),
    ]
    cw = 320
    for i, (t1, t2, t3, t4, act) in enumerate(archs):
        ax0 = 510 + i * (cw + 15)
        rr(d, (ax0, 1338, ax0 + cw, 1524), r=12,
           fill=blend(CYAN, 0.16, CARD) if act else (11, 17, 27),
           outline=CYAN if act else (40, 58, 82), width=3 if act else 2)
        d.text((ax0 + 16, 1354), t1, font=F(FONT_MONO_B, 18), fill=CYAN if act else WHITE)
        d.text((ax0 + 16, 1396), t2, font=F(FONT_MONO_B, 24), fill=AMBER if act else GOLD)
        d.text((ax0 + 16, 1442), t3, font=F(FONT_MONO, 16), fill=SLATE_LT)
        d.text((ax0 + 16, 1478), t4, font=F(FONT_MONO_B if act else FONT_MONO, 15), fill=GREEN if act else SLATE)

    # --- PANEL 4: LIVE ASPECT RATIO RELIABILITY SWEEP CHART (y = 1562..2092) ---
    rr(d, (486, 1562, 2192, 2092), r=16, fill=PANEL, outline=BORDER, width=2)
    d.text((510, 1580), "IPC-WP-023 Reflow Fatigue Risk vs. Microvia Aspect Ratio (0.40 – 1.20 : 1)",
           font=F(FONT_SANS_B, 23), fill=WHITE)
    rr(d, (1764, 1576, 2170, 1618), r=9, fill=blend(AMBER, 0.16, CARD), outline=AMBER, width=2)
    d.text((1784, 1587), "Active AR 0.75:1 · 3× 260°C", font=F(FONT_MONO_B, 17), fill=AMBER)

    # Exact calibrated plot box (shared with compose_video.py!)
    px0, px1 = 604, 2044
    py_bot, py_top = 2028, 1672
    rr(d, (510, 1640, 2170, 2076), r=12, fill=(9, 14, 23), outline=(36, 52, 74), width=2)

    def map_x(ar):
        return int(round(px0 + (ar - 0.40) * (px1 - px0) / 0.80))

    def map_y(risk):
        return int(round(py_bot - (risk / 60.0) * (py_bot - py_top)))

    # Horizontal gridlines (0, 15, 30, 45, 60)
    for rk in [0, 15, 30, 45, 60]:
        gy = map_y(rk)
        d.line((px0, gy, px1, gy), fill=(26, 38, 56), width=2)
        d.text((532, gy - 10), f"{rk:2d}", font=F(FONT_MONO, 16), fill=SLATE)

    # Vertical AR ticks (0.40 .. 1.20)
    for ar_tick in [0.40, 0.50, 0.60, 0.75, 0.90, 1.00, 1.10, 1.20]:
        gx = map_x(ar_tick)
        d.line((gx, py_top, gx, py_bot), fill=(22, 33, 48), width=1)
        lbl = f"{ar_tick:.2f}:1"
        lw = int(d.textlength(lbl, font=F(FONT_MONO_B if ar_tick in (0.75, 1.00) else FONT_MONO, 15)))
        col = GREEN if ar_tick == 0.75 else (CRIMSON if ar_tick == 1.00 else SLATE)
        d.text((gx - lw // 2, py_bot + 8), lbl,
               font=F(FONT_MONO_B if ar_tick in (0.75, 1.00) else FONT_MONO, 15), fill=col)

    # Vertical dashed lines at AR = 0.75 (Fab Sweet Spot) and AR = 1.00 (IPC-2226A Max Ceiling!)
    x_75 = map_x(0.75)
    x_100 = map_x(1.00)
    for yy in range(py_top + 10, py_bot, 18):
        d.line((x_75, yy, x_75, min(py_bot, yy + 10)), fill=GREEN, width=3)
        d.line((x_100, yy, x_100, min(py_bot, yy + 10)), fill=CRIMSON, width=3)
    d.text((x_75 + 10, py_top + 16), "0.75 Sweet Spot", font=F(FONT_MONO_B, 15), fill=GREEN)
    d.text((x_100 + 10, py_top + 16), "1.00 IPC Ceiling (Voids > 1.0!)", font=F(FONT_MONO_B, 15), fill=CRIMSON)

    # Exact verified calcExtHdiBga() sweep points!
    ar_vals = [0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90, 0.95, 1.00, 1.05, 1.10, 1.15, 1.20]
    s3_vals = [29.7, 29.7, 29.7, 29.7, 29.7, 29.7, 29.7, 29.7, 30.2, 31.5, 33.4, 35.9, 39.0, 42.6, 46.8, 51.4, 56.5]
    s2_vals = [17.5, 17.5, 17.5, 17.5, 17.5, 17.5, 17.5, 17.5, 17.8, 18.6, 19.7, 21.2, 23.0, 25.1, 27.6, 30.3, 33.3]
    st_vals = [12.3, 12.3, 12.3, 12.3, 12.3, 12.3, 12.3, 12.3, 12.5, 13.1, 13.9, 14.9, 16.2, 17.7, 19.4, 21.3, 23.4]

    pts_s3 = [(map_x(a), map_y(v)) for a, v in zip(ar_vals, s3_vals)]
    pts_s2 = [(map_x(a), map_y(v)) for a, v in zip(ar_vals, s2_vals)]
    pts_st = [(map_x(a), map_y(v)) for a, v in zip(ar_vals, st_vals)]

    d.line(pts_s3, fill=CRIMSON, width=5)
    d.line(pts_s2, fill=AMBER, width=5)
    d.line(pts_st, fill=CYAN, width=5)

    for pts, col in [(pts_s3, CRIMSON), (pts_s2, AMBER), (pts_st, CYAN)]:
        for i, (px, py) in enumerate(pts):
            if i % 2 == 0 or ar_vals[i] in (0.75, 1.00, 1.15):
                r_dot = 9 if ar_vals[i] in (0.75, 1.00, 1.15) else 6
                d.ellipse((px - r_dot, py - r_dot, px + r_dot, py + r_dot), fill=col, outline=WHITE, width=2)

    # Crisp Legend inside top-left of chart
    lx = 626
    for lbl, col in [("3-Tier Stacked (WP-023 Crit)", CRIMSON), ("2-Tier Stacked Cu", AMBER), ("Staggered Cu (Safest)", CYAN)]:
        d.line((lx, 1660, lx + 30, 1660), fill=col, width=5)
        d.text((lx + 38, 1649), lbl, font=F(FONT_MONO_B, 15), fill=col)
        lx += int(d.textlength(lbl, font=F(FONT_MONO_B, 15))) + 68

    # =========================================================================
    # RIGHT COLUMN: 3D HDI VIEWPORT + VERIFICATION AUDIT (x = 2214..3828)
    # =========================================================================
    rr(d, (2214, 188, 3828, 1696), r=16, fill=PANEL, outline=BORDER, width=2)
    d.text((2238, 206), "3D Fine-Pitch BGA Cutaway, Laser Microvias & Reflow Strain",
           font=F(FONT_SANS_B, 23), fill=WHITE)
    rr(d, (3344, 202, 3804, 242), r=9, fill=blend(GREEN, 0.16, CARD), outline=TEAL, width=2)
    d.text((3366, 213), "AR 0.75:1 · Risk 17.5 · PASS", font=F(FONT_MONO_B, 17), fill=TEAL)

    # Paste our native 1920x1080 PBR 3D cutaway cleanly inside (2238, 258, 3804, 1608)
    vp_w, vp_h = 3804 - 2238, 1608 - 258
    vp_raw = Image.open(os.path.join(WORKDIR, "app_vp_3d.ppm")).convert("RGB")
    # Center-crop gently to match viewport aspect (1566 x 1350 -> 1.16:1) without squishing balls!
    src_w, src_h = vp_raw.size  # 1920 x 1080
    target_ar = vp_w / float(vp_h)
    crop_w = int(round(src_h * target_ar))
    cx0 = (src_w - crop_w) // 2
    vp_fit = vp_raw.crop((cx0, 0, cx0 + crop_w, src_h)).resize((vp_w, vp_h), Image.Resampling.LANCZOS)
    img.paste(vp_fit, (2238, 258))
    d.rectangle((2238, 258, 3804, 1608), outline=(44, 68, 94), width=3)

    # Camera view badges overlaid top-left of 3D viewport
    bx = 2258
    for vbtn, act in [("ISO", True), ("CUTAWAY", True), ("TOP", False), ("SIDE", False)]:
        bw = int(d.textlength(vbtn, font=F(FONT_MONO_B, 16))) + 24
        rr(d, (bx, 276, bx + bw, 314), r=8,
           fill=blend(CYAN, 0.22, (10, 16, 26)) if act else (12, 18, 28),
           outline=CYAN if act else (50, 68, 92), width=2)
        d.text((bx + 12, 286), vbtn, font=F(FONT_MONO_B, 16), fill=CYAN if act else SLATE_LT)
        bx += bw + 10

    # Bottom 3D Viewport Toolbar
    toggles = [
        ("✓ VIPPO Cu-Fill", CYAN, True),
        ("● 2-Tier 2+N+2", GREEN, True),
        ("◎ WP-023 Rings", TEAL, True),
        ("○ 3T Staggered", SLATE_LT, False),
    ]
    tx = 2238
    for tlbl, tcol, act in toggles:
        tw = int(d.textlength(tlbl, font=F(FONT_MONO_B, 17))) + 30
        rr(d, (tx, 1628, tx + tw, 1676), r=9,
           fill=blend(tcol, 0.18, CARD) if act else (11, 17, 27),
           outline=tcol if act else (44, 62, 86), width=2)
        d.text((tx + 15, 1641), tlbl, font=F(FONT_MONO_B, 17), fill=tcol if act else SLATE)
        tx += tw + 14
    d.text((3560, 1642), "LMB Orbit · Scroll Zoom", font=F(FONT_MONO, 16), fill=SLATE)

    # --- VERIFICATION & COMPLIANCE PANEL (y = 1712..2092) ---
    rr(d, (2214, 1712, 3828, 2092), r=16, fill=PANEL, outline=BORDER, width=2)
    d.text((2238, 1732), "HDI RELIABILITY SIGNAL", font=F(FONT_MONO, 15), fill=SLATE)
    d.text((2238, 1756), "PRE-CHECK OK", font=F(FONT_SANS_B, 28), fill=GREEN)
    d.text((2238, 1794), "IPC-2226A & IPC-WP-023 Verified", font=F(FONT_MONO, 15), fill=SLATE_LT)

    d.text((2760, 1732), "MICROVIA AR / RING", font=F(FONT_MONO, 15), fill=SLATE)
    d.text((2760, 1756), "0.75:1 · 60 µm", font=F(FONT_MONO_B, 28), fill=CYAN)
    d.text((2760, 1794), "Solid Cu Fill · Class 2/3 OK", font=F(FONT_MONO, 15), fill=SLATE_LT)

    d.text((3310, 1732), "ESCAPE / WP-023 RISK", font=F(FONT_MONO, 15), fill=SLATE)
    d.text((3310, 1756), "3 Sig · 17.5/100", font=F(FONT_MONO_B, 28), fill=GREEN)
    d.text((3310, 1794), "6L Total (2+N+2) · Low Risk", font=F(FONT_MONO, 15), fill=SLATE_LT)

    d.line((2238, 1828, 3804, 1828), fill=(34, 50, 72), width=2)
    d.text((2238, 1842), "DESIGN VERIFICATION & IPC-2226A / WP-023 COMPLIANCE CHECKS",
           font=F(FONT_MONO_B, 17), fill=WHITE)
    d.text((3526, 1844), "0.50 mm BGA · 16×16", font=F(FONT_MONO, 16), fill=SLATE_LT)

    checks = [
        ("PASS", GREEN, "Aspect Ratio 0.75:1 <= 0.80 Fab Sweet Spot & Annular Ring 60 µm >= 50 µm",
         "100 µm laser drill in 75 µm build-up dielectric achieves void-free electrolytic copper plating."),
        ("PASS", GREEN, "VIPPO (IPC-4761 Type VII) Escapes 166 Signal Balls in 3 Signal Layers (6L Total)",
         "2+N+2 HDI architecture routes 1 track/channel at 65/65 µm with 3 sequential laminations (1.78×)."),
        ("INFO", AMBER, "IPC-WP-023 Advisory: Avoid 3-Tier Stacked Microvias — Use Staggered (13.8 vs 29.7)",
         "If expanding to 3+N+3, step laser vias laterally or mandate IST coupon testing (IPC-TM-650 2.6.27)."),
    ]
    cy = 1878
    for badge, bcol, tit, det in checks:
        rr(d, (2238, cy, 3804, cy + 62), r=10, fill=(10, 16, 26), outline=(36, 52, 74), width=2)
        rr(d, (2252, cy + 14, 2340, cy + 48), r=6, fill=blend(bcol, 0.22, CARD), outline=bcol, width=2)
        d.text((2270, cy + 21), badge, font=F(FONT_MONO_B, 16), fill=bcol)
        d.text((2360, cy + 10), tit, font=F(FONT_SANS_B, 18), fill=WHITE)
        d.text((2360, cy + 36), det, font=F(FONT_SANS, 15), fill=SLATE_LT)
        cy += 68

    # =========================================================================
    # BOTTOM STATUS BAR (y = 2110..2160)
    # =========================================================================
    d.rectangle((0, 2110, W, H), fill=(7, 11, 18))
    d.line((0, 2110, W, 2110), fill=(32, 46, 66), width=2)
    d.text((24, 2124),
           "HDI Microvia & BGA  |  Std: IPC-2226A / IPC-6012E / IPC-WP-023  |  0.50 mm BGA 16×16  |  VIPPO 2+N+2  |  PRE-CHECK OK",
           font=F(FONT_MONO, 18), fill=SLATE_LT)
    ft_r = "SMTInsider  ·  31 Modules  ·  Runs locally in browser"
    rw = int(d.textlength(ft_r, font=F(FONT_MONO_B, 18)))
    d.text((W - 24 - rw, 2124), ft_r, font=F(FONT_MONO_B, 18), fill=TEAL)

    out_png = os.path.join(WORKDIR, "app_4k.png")
    out_prev = os.path.join(WORKDIR, "app_4k_prev.jpg")
    img.save(out_png)
    img.resize((1920, 1080), Image.Resampling.LANCZOS).save(out_prev, quality=94)
    print(f"[render_ui_4k] Saved {out_png} ({W}x{H})")


if __name__ == "__main__":
    main()
