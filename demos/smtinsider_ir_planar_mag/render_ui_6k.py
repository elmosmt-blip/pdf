#!/usr/bin/env python3
"""
TRUE 6K (5760x3240) UI Master Generator for SMTInsider — IR Drop & Planar Mag (ext-ir-planar-mag).
Logical canvas: 1920x1080 scaled cleanly by S=3 -> 5760x3240 so EVERY zoom crop strictly downscales.
Every numerical value matches calcExtIrPlanarMag() verbatim (55 deg C Cu, Er=4.2).
"""
import math
import os
from PIL import Image, ImageDraw, ImageFont

S = 3
W, H = 1920 * S, 1080 * S

FONT_SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_SANS_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_MONO_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
FONT_MONO_R = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

_FC = {}
def fnt(path, sz):
    k = (path, sz)
    if k not in _FC:
        _FC[k] = ImageFont.truetype(path, sz * S)
    return _FC[k]

def sc(v): return int(round(v * S))
def sr(x0, y0, x1, y1): return (sc(x0), sc(y0), sc(x1), sc(y1))

# Colors (SMTInsider midnight telemetry theme)
BG       = (8, 13, 20)
PANEL    = (14, 21, 31)
PANEL2   = (11, 17, 25)
CARD     = (17, 26, 39)
BORDER   = (40, 56, 76)
BORDER_B = (58, 82, 108)
TXT      = (232, 240, 248)
TXT_DIM  = (142, 160, 182)
TXT_MUT  = (96, 114, 136)
CYAN     = (83, 209, 204)
CYAN_BG  = (16, 48, 56)
AMBER    = (242, 184, 86)
AMBER_BG = (52, 38, 16)
GREEN    = (52, 211, 153)
GREEN_BG = (14, 52, 38)
RED      = (244, 82, 102)
RED_BG   = (58, 18, 28)

# Exact 19-point engine sweeps: Anti-Pad Diameter (mm) -> DC IR Drop (mV) @ 1.0V 40A
IR_SWEEP_1OZ = [
    (0.160, 24.61), (0.193, 25.10), (0.226, 25.69), (0.259, 26.39), (0.292, 27.22),
    (0.324, 28.20), (0.357, 29.37), (0.390, 30.77), (0.423, 32.45), (0.456, 34.49),
    (0.489, 37.00), (0.522, 40.13), (0.555, 44.10), (0.588, 49.27), (0.620, 56.18),
    (0.653, 65.83), (0.686, 80.06), (0.719, 102.95), (0.752, 145.93),
]
IR_SWEEP_2OZ = [
    (0.160, 11.79), (0.193, 12.03), (0.226, 12.33), (0.259, 12.68), (0.292, 13.09),
    (0.324, 13.58), (0.357, 14.17), (0.390, 14.87), (0.423, 15.71), (0.456, 16.73),
    (0.489, 17.98), (0.522, 19.55), (0.555, 21.53), (0.588, 24.12), (0.620, 27.57),
    (0.653, 32.40), (0.686, 39.51), (0.719, 50.96), (0.752, 72.45),
]

# Exact 20-point engine Dowell (1966) sweep (50 kHz -> 2000 kHz, 2 oz, 4L/winding)
DOWELL_SWEEP = [
    (50,   1.00, 1.00, 1.00), (61,   1.01, 1.00, 1.00), (74,   1.01, 1.00, 1.00),
    (90,   1.01, 1.00, 1.00), (109,  1.02, 1.00, 1.00), (132,  1.03, 1.01, 1.00),
    (160,  1.04, 1.01, 1.00), (195,  1.06, 1.02, 1.00), (236,  1.09, 1.02, 1.00),
    (287,  1.14, 1.03, 1.01), (348,  1.20, 1.05, 1.01), (423,  1.30, 1.07, 1.02),
    (514,  1.44, 1.10, 1.02), (624,  1.64, 1.15, 1.03), (758,  1.94, 1.23, 1.05),
    (920,  2.37, 1.33, 1.07), (1117, 2.99, 1.48, 1.10), (1356, 3.87, 1.69, 1.15),
    (1647, 5.10, 1.99, 1.21), (2000, 6.79, 2.39, 1.30),
]

# Shared exact logical coordinates (used verbatim by compose_video.py!)
IR_PLOT_RECT = (318, 504, 654, 656)       # Left sweep plot: 0.16..0.752 mm, 0..160 mV
DOWELL_PLOT_RECT = (318, 766, 1064, 988)  # Bottom wide plot: 50..2000 kHz (log), 0.8..7.4x
VP_RECT = (1118, 134, 1900, 728)          # Embedded 3D viewport


def rbox(d, x0, y0, x1, y1, r=7, fill=PANEL, outline=BORDER, width=1):
    d.rounded_rectangle(sr(x0, y0, x1, y1), radius=sc(r), fill=fill,
                        outline=outline, width=max(1, sc(width)))


def txt(d, x, y, s, font_path=FONT_SANS_R, sz=11, fill=TXT, anchor="la"):
    d.text((sc(x), sc(y)), s, font=fnt(font_path, sz), fill=fill, anchor=anchor)


def main():
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # =========================================================================
    # TOP MENU & GROUP TAB BAR (y = 0 .. 88)
    # =========================================================================
    d.rectangle(sr(0, 0, 1920, 24), fill=(10, 15, 22))
    d.line(sr(0, 24, 1920, 24), fill=BORDER, width=sc(1))
    for lx, label in [(14, "File"), (58, "Program Function"), (188, "Tools"), (242, "Help")]:
        txt(d, lx, 12, label, FONT_SANS_R, 10, TXT_DIM, "lm")
    txt(d, 1595, 12, "Jump to Module ⌘K", FONT_MONO_R, 9.5, TXT_MUT, "rm")
    txt(d, 1648, 12, "Pin A", FONT_SANS_R, 9.5, TXT_DIM, "rm")
    txt(d, 1732, 12, "A/B Compare", FONT_SANS_R, 9.5, TXT_DIM, "rm")
    rbox(d, 1744, 4, 1814, 20, r=4, fill=CYAN_BG, outline=CYAN, width=1)
    txt(d, 1779, 12, "PDN Report", FONT_MONO_B, 8.5, CYAN, "mm")
    txt(d, 1854, 12, "Share", FONT_SANS_R, 9.5, TXT_DIM, "rm")
    txt(d, 1904, 12, "Exit", FONT_SANS_R, 9.5, TXT_DIM, "rm")

    # Group Tabs (Row 1: y = 30..53) -> Power & Thermal ACTIVE!
    groups = [
        ("SI & High-Speed", "10", 12, 156, False),
        ("Vias, HDI & BGA", "4",  164, 298, False),
        ("Power & Thermal", "5",  306, 452, True),
        ("Safety, HV & EMI", "3", 460, 608, False),
        ("DFM & SMT",       "3",  616, 738, False),
        ("RF & Circuits",   "6",  746, 884, False),
    ]
    for name, cnt, x0, x1, act in groups:
        rbox(d, x0, 30, x1, 53, r=5, fill=CYAN_BG if act else PANEL2,
             outline=CYAN if act else BORDER, width=1.4 if act else 1)
        txt(d, x0 + 10, 41.5, name, FONT_SANS_B if act else FONT_SANS_R, 10,
            TXT if act else TXT_DIM, "lm")
        rbox(d, x1 - 24, 34, x1 - 6, 49, r=3, fill=(24, 68, 76) if act else (20, 30, 44),
             outline=None, width=0)
        txt(d, x1 - 15, 41.5, cnt, FONT_MONO_B, 8.5, CYAN if act else TXT_MUT, "mm")

    # Sub-Tabs (Row 2: y = 60..83) -> IR Drop & Planar Mag ACTIVE!
    subtabs = [
        ("Conductor Properties", 12, 292, False),
        ("PDN Impedance & Decoupling", 300, 616, False),
        ("Fusing Current (Onderdonk)", 624, 916, False),
        ("Thermal Dissipation", 924, 1160, False),
        ("IR Drop & Planar Mag (Swiss-Cheese & Dowell 1966)", 1168, 1908, True),
    ]
    for name, x0, x1, act in subtabs:
        rbox(d, x0, 60, x1, 83, r=5, fill=AMBER_BG if act else PANEL2,
             outline=AMBER if act else BORDER, width=1.4 if act else 1)
        txt(d, (x0 + x1) * 0.5, 71.5, name, FONT_SANS_B if act else FONT_SANS_R, 10,
            AMBER if act else TXT_DIM, "mm")

    # =========================================================================
    # LEFT SIDEBAR (x = 12 .. 252, y = 96 .. 1026)
    # =========================================================================
    rbox(d, 12, 96, 252, 1026, r=8, fill=PANEL, outline=BORDER)
    txt(d, 24, 110, "GLOBAL OPTIONS", FONT_SANS_B, 9.5, TXT_DIM)
    txt(d, 240, 110, "SI Metric", FONT_MONO_R, 8.5, CYAN, "ra")

    rbox(d, 24, 128, 130, 150, r=4, fill=PANEL2, outline=BORDER)
    txt(d, 77, 139, "Imperial (mil)", FONT_MONO_R, 8.5, TXT_DIM, "mm")
    rbox(d, 134, 128, 240, 150, r=4, fill=CYAN_BG, outline=CYAN, width=1.2)
    txt(d, 187, 139, "Metric (mm)", FONT_MONO_B, 8.5, CYAN, "mm")

    side_fields = [
        ("ANALYSIS ENGINE", "Swiss-Cheese + Dowell"),
        ("COPPER TEMPERATURE", "55°C (25°C + 30°C Rise)"),
        ("SUBSTRATE Er (C_ps)", "FR-4 High-Tg · Er 4.20"),
        ("PDN RAIL & MASK", "1.00 V · 40 A · ≤ 3.0%"),
        ("PLANAR SWITCHING", "1.5 MHz GaN · 8.0 A RMS"),
    ]
    sy = 162
    for lbl, val in side_fields:
        txt(d, 24, sy, lbl, FONT_MONO_B, 7.5, TXT_MUT)
        rbox(d, 24, sy + 12, 240, sy + 35, r=4, fill=PANEL2, outline=BORDER)
        txt(d, 32, sy + 23.5, val, FONT_MONO_B, 8.5, TXT, "lm")
        sy += 44

    rbox(d, 24, 386, 130, 412, r=5, fill=AMBER, outline=AMBER)
    txt(d, 77, 399, "▶ Solve!", FONT_SANS_B, 10, (12, 16, 22), "mm")
    rbox(d, 136, 386, 240, 412, r=5, fill=CYAN_BG, outline=CYAN, width=1.1)
    txt(d, 188, 399, "Export CSV", FONT_MONO_B, 9, CYAN, "mm")

    d.line(sr(24, 424, 240, 424), fill=BORDER, width=sc(1))
    txt(d, 24, 434, "LIVE TELEMETRY", FONT_SANS_B, 9, TXT_DIM)
    txt(d, 240, 434, "● PRE-CHECK OK", FONT_MONO_B, 7.5, GREEN, "ra")

    tele = [
        ("TOTAL IR DROP", "16.2 mV", GREEN,  24, 452),
        ("SWISS-CHEESE",  "2.15×",   CYAN,  135, 452),
        ("PEAK VIA I",    "2.00 A",  GREEN,  24, 498),
        ("PDN R_DC",      "0.41 mΩ", TXT,   135, 498),
        ("DOWELL F_R",    "1.18×",   GREEN,  24, 544),
        ("LEAKAGE L_lk",  "20.4 nH", AMBER, 135, 544),
    ]
    for lbl, val, col, tx, ty in tele:
        rbox(d, tx, ty, tx + 105, ty + 40, r=5, fill=PANEL2, outline=BORDER)
        txt(d, tx + 8, ty + 11, lbl, FONT_MONO_R, 7, TXT_MUT, "lm")
        txt(d, tx + 8, ty + 28, val, FONT_MONO_B, 10.5, col, "lm")

    d.line(sr(24, 596, 240, 596), fill=BORDER, width=sc(1))
    txt(d, 24, 606, "VERIFIED ENGINE SPEC", FONT_SANS_B, 9, TXT_DIM)

    specs = [
        ("Solid Plane (2×1oz)", "23.1 mV", TXT_DIM),
        ("Default 0.52mm Void", "39.9 mV FAIL", RED),
        ("Default Via Crowd",   "5.50 A (2.2×)", RED),
        ("Severe 0.72mm Void",  "103.8 mV CRIT", RED),
        ("Severe Penalty",      "10.07× R_sq", RED),
        ("Upgraded 2×2oz+44v",  "16.2 mV PASS", GREEN),
        ("Upgraded Web J_max",  "31.9 A/mm²", CYAN),
        ("Upgraded Joule Heat", "0.65 W", GREEN),
        ("Heavy 3×2oz + 40v",   "11.3 mV PASS", GREEN),
        ("Planar δ @ 1.5MHz",   "57.5 µm (Δ 1.21)", CYAN),
        ("Sep PPPP-SSSS (m=4)", "4.46× · 12.3 W", RED),
        ("Half PPSS-PPSS (m=2)","1.83× · 5.05 W", AMBER),
        ("Full PSPS-PSPS (m=1)","1.18× · 3.24 W", GREEN),
        ("Leakage / C_ps",      "20.4 nH / 767 pF", AMBER),
    ]
    ry = 628
    for k, v, col in specs:
        txt(d, 24, ry, k, FONT_SANS_R, 8.2, TXT_DIM, "lm")
        txt(d, 240, ry, v, FONT_MONO_B, 8.2, col, "rm")
        ry += 28.0

    # =========================================================================
    # CENTER WORKSPACE (x = 264 .. 1092, y = 96 .. 1026)
    # =========================================================================
    # Mode Switcher & Preset Bar (y = 96 .. 134)
    rbox(d, 264, 96, 1092, 134, r=7, fill=PANEL, outline=BORDER)
    rbox(d, 274, 102, 536, 128, r=5, fill=CYAN_BG, outline=CYAN, width=1.3)
    txt(d, 405, 115, "Swiss-Cheese PDN DC IR Drop ✓", FONT_MONO_B, 9.5, CYAN, "mm")
    rbox(d, 544, 102, 818, 128, r=5, fill=AMBER_BG, outline=AMBER, width=1.1)
    txt(d, 681, 115, "Planar Transformer (Dowell 1966)", FONT_MONO_B, 9.5, AMBER, "mm")
    rbox(d, 830, 102, 916, 128, r=5, fill=PANEL2, outline=BORDER)
    txt(d, 873, 115, "1oz FAIL", FONT_MONO_R, 8.5, RED, "mm")
    rbox(d, 922, 102, 1004, 128, r=5, fill=GREEN_BG, outline=GREEN, width=1.1)
    txt(d, 963, 115, "2oz PASS", FONT_MONO_B, 8.5, GREEN, "mm")
    rbox(d, 1010, 102, 1084, 128, r=5, fill=PANEL2, outline=BORDER)
    txt(d, 1047, 115, "1.5M GaN", FONT_MONO_R, 8.5, AMBER, "mm")

    # -------------------------------------------------------------------------
    # TOP CARD: Inputs + 4 KPI Cards + Swiss-Cheese Rule Banner (y = 142 .. 424)
    # -------------------------------------------------------------------------
    rbox(d, 264, 142, 1092, 424, r=8, fill=PANEL, outline=BORDER)
    txt(d, 280, 158, "Swiss-Cheese BGA PDN & Dowell (1966) Planar Winding Inputs", FONT_SANS_B, 11.5, TXT, "lm")
    rbox(d, 956, 149, 1078, 169, r=4, fill=GREEN_BG, outline=GREEN, width=1.1)
    txt(d, 1017, 159, "● PRE-CHECK OK", FONT_MONO_B, 8.5, GREEN, "mm")

    in_boxes = [
        ("SoC Power Rail & Budget",   "1.00 V · 40 A · ≤ 30 mV (3%)",  CYAN),
        ("Plane Span & BGA Field",    "35 × 20 mm · 45% Perforated",   TXT),
        ("Copper Planes & Weight",    "2× 2.0 oz Cu (0.28 mΩ/□ @55°C)",GREEN),
        ("BGA Pitch & Anti-Pad Void", "0.80 mm Pitch · Ø 0.44 mm",     GREEN),
        ("Power Via Array & Plating", "44 Vias · Ø 0.25 mm · 25 µm",   CYAN),
        ("Planar Frequency & Copper", "1.5 MHz GaN · 2 oz (69.6 µm)",  AMBER),
        ("Winding Interleaving",      "Full P-S-P-S (m=1 · 4L/4L · 8A)",GREEN),
        ("Ferrite E-Core Geometry",   "Ae 64 mm² · µ 1800 · Lm 221 µH",TXT),
    ]
    bw, bh = 193, 35
    for idx, (lbl, val, col) in enumerate(in_boxes):
        col_i = idx % 4
        row_i = idx // 4
        bx = 280 + col_i * 201
        by = 178 + row_i * 44
        txt(d, bx, by, lbl, FONT_SANS_R, 8.0, TXT_DIM, "la")
        rbox(d, bx, by + 13, bx + bw, by + 13 + 24, r=4, fill=PANEL2,
             outline=col if col in (CYAN, GREEN, AMBER) else BORDER, width=1.0)
        txt(d, bx + 8, by + 25, val, FONT_MONO_B, 8.0, col, "lm")

    # 4 Big KPI Cards (y = 272 .. 354)
    kpis = [
        ("TOTAL DC IR DROP (40A)",  "16.2 mV",  "1.62% ≤ 3% · Default 39.9mV", GREEN, GREEN_BG),
        ("SWISS-CHEESE / VIA PEAK", "2.15× · 2A","Web 0.36mm · vs 5.5A Crowd",  CYAN,  CYAN_BG),
        ("DOWELL F_R (1.5 MHz)",    "1.18×",    "Loss 3.24 W · Sep 4.46×/12.3W",GREEN, GREEN_BG),
        ("LEAKAGE L_lk / COUPLING", "20.4 nH",  "11× Cut · k 0.99995 · 767 pF", AMBER, AMBER_BG),
    ]
    kw = 193
    for i, (lbl, big, sub, col, bgc) in enumerate(kpis):
        kx = 280 + i * 201
        rbox(d, kx, 272, kx + kw, 352, r=6, fill=bgc, outline=col, width=1.2)
        txt(d, kx + 11, 286, lbl, FONT_MONO_R, 7.6, TXT_DIM, "lm")
        txt(d, kx + 11, 314, big, FONT_MONO_B, 17.5, col, "lm")
        txt(d, kx + 11, 339, sub, FONT_MONO_R, 7.6, TXT_DIM, "lm")

    # Rule Banner (y = 362 .. 414)
    rbox(d, 280, 362, 1078, 414, r=6, fill=(36, 26, 14), outline=AMBER, width=1.2)
    rbox(d, 290, 372, 386, 404, r=4, fill=(58, 40, 14), outline=AMBER, width=1)
    txt(d, 338, 388, "SWISS-CHEESE", FONT_MONO_B, 8.2, AMBER, "mm")
    txt(d, 400, 378, "Default 2×1oz + 0.52mm Anti-Pads: 39.9 mV FAIL (2.88× R_sq · 5.5A Entry Vias!)", FONT_SANS_B, 9.6, TXT, "lm")
    txt(d, 400, 398, "Severe 0.72mm Voids (0.08mm Web) explode IR Drop to 103.8 mV (10.1× Penalty). Upgrade to 2oz + 44 Vias -> 16.2 mV PASS!", FONT_SANS_R, 8.6, AMBER, "lm")

    # -------------------------------------------------------------------------
    # MIDDLE CARD (y = 432 .. 700): Left = LIVE ANTI-PAD SWEEP | Right = SHOOT-OUT BARS
    # -------------------------------------------------------------------------
    rbox(d, 264, 432, 1092, 700, r=8, fill=PANEL, outline=BORDER)
    txt(d, 280, 449, "BGA Anti-Pad Perforation Sweep (0.16 – 0.75 mm) & PDN / Planar Shoot-Out", FONT_SANS_B, 11.2, TXT, "lm")
    rbox(d, 872, 439, 1078, 459, r=4, fill=RED_BG, outline=RED, width=1.0)
    txt(d, 975, 449, "BUDGET: 30 mV PDN / 4.0× F_R", FONT_MONO_B, 8.0, RED, "mm")

    # LEFT SUB-PANEL: Anti-Pad Void Diameter vs DC IR Drop (mV)
    rbox(d, 278, 468, 670, 688, r=6, fill=PANEL2, outline=BORDER)
    # Legend row inside left panel
    d.line(sr(292, 484, 314, 484), fill=RED, width=sc(2.6))
    txt(d, 320, 484, "2×1oz (16v Default)", FONT_MONO_B, 7.6, RED, "lm")
    d.line(sr(468, 484, 490, 484), fill=GREEN, width=sc(2.6))
    txt(d, 496, 484, "2×2oz (44v Fixed)", FONT_MONO_B, 7.6, GREEN, "lm")

    px0, py0, px1, py1 = IR_PLOT_RECT
    def ir_xy(ap_mm, mv):
        ux = (ap_mm - 0.160) / (0.752 - 0.160)
        uy = 1.0 - (mv / 160.0)
        return (px0 + ux * (px1 - px0), py0 + uy * (py1 - py0))

    # Grid lines & labels
    for mv_g in [0, 30, 80, 120, 160]:
        _, gy = ir_xy(0.160, mv_g)
        is_mask = (mv_g == 30)
        if is_mask:
            for seg_x in range(px0, px1, 10):
                d.line(sr(seg_x, gy, min(px1, seg_x + 5), gy), fill=AMBER, width=sc(1.4))
            txt(d, px0 + 6, gy - 11, "30 mV (3%) Mask", FONT_MONO_B, 7.2, AMBER, "lm")
        else:
            d.line(sr(px0, gy, px1, gy), fill=(26, 38, 54), width=sc(1))
        txt(d, px0 - 6, gy, f"{mv_g}", FONT_MONO_R, 7.5, AMBER if is_mask else TXT_MUT, "rm")
    txt(d, px0 - 6, py0 - 11, "mV", FONT_MONO_R, 7.2, TXT_MUT, "rm")

    for ap_g, lbl in [(0.16, "0.16"), (0.38, "0.38"), (0.52, "0.52"), (0.72, "0.72mm")]:
        gx, _ = ir_xy(ap_g, 0)
        d.line(sr(gx, py0, gx, py1), fill=(26, 38, 54), width=sc(1))
        txt(d, gx, py1 + 12, lbl, FONT_MONO_R, 7.4, RED if ap_g == 0.72 else TXT_DIM, "mm")

    # Vertical dashed marker at 0.38mm breach & 0.52mm default
    gx38, _ = ir_xy(0.38, 0)
    for sy_d in range(py0, py1, 10):
        d.line(sr(gx38, sy_d, gx38, min(py1, sy_d + 5)), fill=(160, 130, 70), width=sc(1))
    gx52, _ = ir_xy(0.52, 0)
    for sy_d in range(py0, py1, 10):
        d.line(sr(gx52, sy_d, gx52, min(py1, sy_d + 5)), fill=(160, 58, 74), width=sc(1))
    txt(d, gx52 + 4, py0 + 10, "0.52mm", FONT_MONO_B, 7.2, RED, "lm")

    # Plot both IR curves cleanly
    pts_1oz = [tuple(sc(v) for v in ir_xy(a, m)) for a, m in IR_SWEEP_1OZ]
    pts_2oz = [tuple(sc(v) for v in ir_xy(a, m)) for a, m in IR_SWEEP_2OZ]
    d.line(pts_1oz, fill=RED, width=sc(2.6), joint="curve")
    d.line(pts_2oz, fill=GREEN, width=sc(2.6), joint="curve")
    for idx in (0, 7, 11, 17, 18):
        for pts, col in [(pts_1oz, RED), (pts_2oz, GREEN)]:
            cx, cy = pts[idx]
            rr = sc(3.4)
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=col, outline=BG, width=sc(1))

    # RIGHT SUB-PANEL: 6-Row PDN & Planar Loss Shoot-Out Bars
    rbox(d, 682, 468, 1078, 688, r=6, fill=PANEL2, outline=BORDER)
    txt(d, 696, 484, "PDN DC IR DROP (mV) & PLANAR LOSS (W) SHOOT-OUT", FONT_MONO_B, 7.8, CYAN, "lm")

    bars = [
        ("3×2oz + 0.44mm (40v)",  11.3, 120.0, 30.0,  "11.3 mV", "PASS", GREEN),
        ("2×2oz + 0.44mm (44v)",  16.2, 120.0, 30.0,  "16.2 mV", "PASS", GREEN),
        ("2×1oz + 0.52mm (Def)",  39.9, 120.0, 30.0,  "39.9 mV", "FAIL!", RED),
        ("2×1oz + 0.72mm (0.08w)",103.8,120.0, 30.0, "103.8 mV", "CRIT!", RED),
        ("1.5MHz Full PSPS-PSPS",  3.24, 15.0,  6.0,  "3.24 W",  "1.18×", CYAN),
        ("1.5MHz Sep  PPPP-SSSS", 12.29, 15.0,  6.0, "12.29 W",  "4.46×", RED),
    ]
    bx0, bx1 = 838, 964
    for i, (lbl, val, vmax, lim, vtxt, stxt, col) in enumerate(bars):
        by = 508 + i * 29
        txt(d, 696, by + 7, lbl, FONT_SANS_R, 8.2, TXT, "lm")
        rbox(d, bx0, by, bx1, by + 15, r=3, fill=(22, 33, 48), outline=None, width=0)
        fw = max(6, int((min(val, vmax) / vmax) * (bx1 - bx0)))
        rbox(d, bx0, by, bx0 + fw, by + 15, r=3, fill=col, outline=None, width=0)
        lx = bx0 + int((lim / vmax) * (bx1 - bx0))
        d.line(sr(lx, by - 2, lx, by + 17), fill=AMBER, width=sc(1.5))
        txt(d, bx1 + 8, by + 7.5, vtxt, FONT_MONO_B, 8.0, col, "lm")
        txt(d, 1068, by + 7.5, stxt, FONT_MONO_B, 8.0, col, "rm")
    txt(d, 868, 678, "30 mV PDN / 4× F_R Limit", FONT_MONO_R, 7.2, AMBER, "mm")

    # -------------------------------------------------------------------------
    # BOTTOM FULL-WIDTH CARD (y = 708 .. 1026): Exact Dowell (1966) Sweep!
    # -------------------------------------------------------------------------
    rbox(d, 264, 708, 1092, 1026, r=8, fill=PANEL, outline=BORDER)
    txt(d, 280, 725, "Exact Dowell (1966) Planar Winding Sweep: F_R (R_ac / R_dc) · 50 kHz – 2.0 MHz", FONT_SANS_B, 11.2, TXT, "lm")
    rbox(d, 904, 715, 1078, 735, r=4, fill=AMBER_BG, outline=AMBER, width=1.0)
    txt(d, 991, 725, "2 oz Cu · 4L/4L · 8A RMS", FONT_MONO_B, 8.0, AMBER, "mm")

    rbox(d, 278, 742, 1078, 1014, r=6, fill=PANEL2, outline=BORDER)

    # Legend Row (y = 754)
    leg = [
        (296, RED,   "Separated (PPPP-SSSS · m=4 · 224 nH)"),
        (586, AMBER, "Half (PPSS-PPSS · m=2 · 61 nH)"),
        (828, GREEN, "Full (PSPS-PSPS · m=1 · 20.4 nH)"),
    ]
    for lx, col, ltxt in leg:
        d.line(sr(lx, 754, lx + 22, 754), fill=col, width=sc(2.8))
        txt(d, lx + 28, 754, ltxt, FONT_MONO_B, 8.0, col, "lm")

    dx0, dy0, dx1, dy1 = DOWELL_PLOT_RECT
    LOG_MIN = math.log10(50.0)
    LOG_MAX = math.log10(2000.0)

    def dw_xy(f_khz, fr_val):
        ux = (math.log10(f_khz) - LOG_MIN) / (LOG_MAX - LOG_MIN)
        uy = 1.0 - ((fr_val - 0.8) / (7.4 - 0.8))
        return (dx0 + ux * (dx1 - dx0), dy0 + uy * (dy1 - dy0))

    # Horizontal grid + 4.0x Critical Proximity Line
    for fv in [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0]:
        _, gy = dw_xy(50.0, fv)
        if fv == 4.0:
            for seg_x in range(dx0, dx1, 14):
                d.line(sr(seg_x, gy, min(dx1, seg_x + 7), gy), fill=RED, width=sc(1.4))
            txt(d, dx0 + 8, gy - 9, "4.0× Critical AC Proximity Limit", FONT_MONO_B, 7.8, RED, "lm")
        else:
            d.line(sr(dx0, gy, dx1, gy), fill=(26, 38, 54), width=sc(1))
        txt(d, dx0 - 8, gy, f"{fv:.0f}×", FONT_MONO_R, 8.0, RED if fv == 4.0 else TXT_MUT, "rm")

    # Vertical log frequency grid
    for fk, lbl in [(50, "50 kHz"), (100, "100k"), (250, "250k"), (500, "500 kHz"), (1000, "1.0 MHz"), (1500, "1.5 MHz GaN"), (2000, "2.0 MHz")]:
        gx, _ = dw_xy(fk, 1.0)
        is_15 = (fk == 1500)
        if is_15:
            for sy_d in range(dy0, dy1, 12):
                d.line(sr(gx, sy_d, gx, min(dy1, sy_d + 6)), fill=AMBER, width=sc(1.5))
            txt(d, gx - 6, dy0 + 12, "1.5 MHz GaN!", FONT_MONO_B, 8.0, AMBER, "rm")
        else:
            d.line(sr(gx, dy0, gx, dy1), fill=(26, 38, 54), width=sc(1))
        txt(d, gx, dy1 + 14, lbl, FONT_MONO_B if is_15 else FONT_MONO_R, 8.0,
            AMBER if is_15 else TXT_DIM, "mm")

    # Draw 3 exact Dowell curves
    p_sep  = [tuple(sc(v) for v in dw_xy(f, s)) for f, s, h, fl in DOWELL_SWEEP]
    p_half = [tuple(sc(v) for v in dw_xy(f, h)) for f, s, h, fl in DOWELL_SWEEP]
    p_full = [tuple(sc(v) for v in dw_xy(f, fl)) for f, s, h, fl in DOWELL_SWEEP]
    d.line(p_sep,  fill=RED,   width=sc(2.8), joint="curve")
    d.line(p_half, fill=AMBER, width=sc(2.5), joint="curve")
    d.line(p_full, fill=GREEN, width=sc(2.8), joint="curve")

    for idx in (0, 6, 12, 15, 17, 19):
        for pts, col in [(p_sep, RED), (p_half, AMBER), (p_full, GREEN)]:
            cx, cy = pts[idx]
            rr = sc(3.8)
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=col, outline=BG, width=sc(1))

    # =========================================================================
    # RIGHT COLUMN: 3D VIEWPORT (y = 96 .. 752) + COMPLIANCE PANEL (y = 760 .. 1026)
    # =========================================================================
    rbox(d, 1104, 96, 1908, 752, r=8, fill=PANEL, outline=BORDER)
    txt(d, 1120, 114, "3D Swiss-Cheese BGA Power Plane & Planar E-Core Lab", FONT_SANS_B, 11.2, TXT, "lm")
    rbox(d, 1698, 104, 1894, 124, r=4, fill=GREEN_BG, outline=GREEN, width=1)
    txt(d, 1796, 114, "IR 16.2 mV · F_R 1.18×", FONT_MONO_B, 8.2, GREEN, "mm")

    # Embed native 1920x1080 3D PPM scaled cleanly into 6K viewport slot!
    vx0, vy0, vx1, vy1 = VP_RECT
    vw, vh = sc(vx1 - vx0), sc(vy1 - vy0)
    vp_src = "/tmp/irpm_vid/app_vp_3d.ppm"
    if os.path.exists(vp_src):
        vp_im = Image.open(vp_src).convert("RGB")
        # Crop slightly to match exact viewport aspect ratio without distortion
        src_ar = vp_im.width / vp_im.height
        dst_ar = vw / vh
        if src_ar > dst_ar:
            nw = int(round(vp_im.height * dst_ar))
            ox = (vp_im.width - nw) // 2
            vp_im = vp_im.crop((ox, 0, ox + nw, vp_im.height))
        else:
            nh = int(round(vp_im.width / dst_ar))
            oy = (vp_im.height - nh) // 2
            vp_im = vp_im.crop((0, oy, vp_im.width, oy + nh))
        vp_im = vp_im.resize((vw, vh), Image.Resampling.LANCZOS)
        img.paste(vp_im, (sc(vx0), sc(vy0)))
    rbox(d, vx0, vy0, vx1, vy1, r=6, fill=None, outline=BORDER_B, width=1.2)

    # Viewport top pills
    vp_pills = [("ISO", False), ("SWISS-CHEESE", True), ("E-CORE", False), ("1.5M DUAL", False)]
    px_p = 1130
    for pl, act in vp_pills:
        pw = len(pl) * 7 + 20
        rbox(d, px_p, 146, px_p + pw, 168, r=4, fill=CYAN_BG if act else (12, 19, 30),
             outline=CYAN if act else BORDER_B, width=1)
        txt(d, px_p + pw * 0.5, 157, pl, FONT_MONO_B if act else FONT_MONO_R, 8,
            CYAN if act else TXT_DIM, "mm")
        px_p += pw + 8

    # Viewport bottom toggle strip
    bot_pills = [("✓ PowerDC Map", True), ("● Via Crowding", True), ("● Web Streamlines", True), ("○ Planar E-Core", False)]
    bx_p = 1118
    for pl, act in bot_pills:
        pw = len(pl) * 6.5 + 22
        rbox(d, bx_p, 732, bx_p + pw, 748, r=4, fill=CYAN_BG if act else PANEL2,
             outline=CYAN if act else BORDER, width=0.9)
        txt(d, bx_p + pw * 0.5, 740, pl, FONT_MONO_R, 7.6, CYAN if act else TXT_MUT, "mm")
        bx_p += pw + 8
    txt(d, 1894, 740, "LMB Orbit · Scroll Zoom", FONT_MONO_R, 7.6, TXT_MUT, "rm")

    # -------------------------------------------------------------------------
    # COMPLIANCE & DESIGN VERIFICATION PANEL (y = 760 .. 1026)
    # -------------------------------------------------------------------------
    rbox(d, 1104, 760, 1908, 1026, r=8, fill=PANEL, outline=BORDER)
    txt(d, 1122, 777, "PDN & PLANAR MAGNETICS COMPLIANCE SIGNAL", FONT_MONO_R, 8.0, TXT_MUT, "lm")
    txt(d, 1122, 800, "PRE-CHECK OK", FONT_SANS_B, 14.5, GREEN, "lm")
    txt(d, 1122, 819, "Perforated PDN & Dowell 1966 Verified", FONT_SANS_R, 8.4, TXT_DIM, "lm")

    txt(d, 1426, 777, "DC IR DROP / VIA PEAK", FONT_MONO_R, 8.0, TXT_MUT, "lm")
    txt(d, 1426, 800, "16.2 mV · 2.00 A", FONT_MONO_B, 12.5, CYAN, "lm")
    txt(d, 1426, 819, "2×2oz · 0.44mm Void · 44 Vias", FONT_MONO_R, 8.0, TXT_DIM, "lm")

    txt(d, 1692, 777, "DOWELL F_R / LEAKAGE", FONT_MONO_R, 8.0, TXT_MUT, "lm")
    txt(d, 1692, 800, "1.18× · 20.4 nH", FONT_MONO_B, 12.5, GREEN, "lm")
    txt(d, 1692, 819, "PSPS-PSPS · 3.24 W @ 1.5 MHz", FONT_MONO_R, 8.0, TXT_DIM, "lm")

    d.line(sr(1122, 834, 1892, 834), fill=BORDER, width=sc(1))
    txt(d, 1122, 847, "DESIGN VERIFICATION & DOWELL AUDIT CHECKS", FONT_SANS_B, 9.0, TXT, "lm")
    txt(d, 1892, 847, "55°C Cu · 1.0V / 1.5 MHz", FONT_MONO_R, 8.0, TXT_MUT, "rm")

    checks = [
        ("PASS", GREEN, GREEN_BG,
         "Swiss-Cheese PDN Drop 16.2 mV ≤ 30.0 mV (+13.8 mV Headroom)",
         "2×2oz + Ø0.44mm anti-pads (web 0.36mm, 2.15×) + 44 vias cut default 39.9mV FAIL & 5.5A crowding to 2.0A."),
        ("PASS", GREEN, GREEN_BG,
         "Dowell Interleaving (PSPS-PSPS): F_R 1.18× & 11× Lower Leakage L_lk",
         "Cuts 1.5 MHz GaN AC winding loss from 12.29 W (4.46× PPPP-SSSS) to 3.24 W; L_lk drops 224.0 -> 20.4 nH."),
        ("INFO", AMBER, AMBER_BG,
         "Inter-Winding Capacitance C_ps Tradeoff: 110 -> 767 pF (7 P-S Interfaces)",
         "Full interleaving raises common-mode C_ps 7×; consider Half-Interleaved PPSS-PPSS (329 pF, 1.83×) for CM EMI."),
    ]
    cy_c = 862
    for tag, col, bgc, title, detail in checks:
        rbox(d, 1122, cy_c, 1892, cy_c + 48, r=5, fill=PANEL2, outline=BORDER)
        rbox(d, 1132, cy_c + 11, 1184, cy_c + 36, r=4, fill=bgc, outline=col, width=1)
        txt(d, 1158, cy_c + 23.5, tag, FONT_MONO_B, 8.5, col, "mm")
        txt(d, 1198, cy_c + 16, title, FONT_SANS_B, 9.2, TXT, "lm")
        txt(d, 1198, cy_c + 34, detail, FONT_SANS_R, 8.0, TXT_DIM, "lm")
        cy_c += 54

    # =========================================================================
    # BOTTOM STATUS BAR (y = 1040 .. 1080)
    # =========================================================================
    d.rectangle(sr(0, 1042, 1920, 1080), fill=(10, 15, 22))
    d.line(sr(0, 1042, 1920, 1042), fill=BORDER, width=sc(1))
    txt(d, 16, 1061, "IR Drop & Planar Mag  |  Perforated PDN / Dowell (1966)  |  1.0V 40A & 1.5MHz GaN  |  IR 16.2 mV  |  PRE-CHECK OK",
        FONT_MONO_R, 8.5, TXT_DIM, "lm")
    txt(d, 1904, 1061, "SMTInsider  ·  31 Modules  ·  PowerDC & Planar Magnetics",
        FONT_MONO_B, 8.5, CYAN, "rm")

    os.makedirs("/tmp/irpm_vid", exist_ok=True)
    out_6k = "/tmp/irpm_vid/app_6k.png"
    img.save(out_6k, compress_level=3)
    prev = img.resize((1920, 1080), Image.Resampling.LANCZOS)
    prev.save("/tmp/irpm_vid/app_6k_prev.jpg", quality=92)
    print(f"[render_ui_6k] Done -> {out_6k} ({W}x{H}) + preview /tmp/irpm_vid/app_6k_prev.jpg")


if __name__ == "__main__":
    main()
