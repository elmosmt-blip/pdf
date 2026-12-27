#!/usr/bin/env python3
"""
TRUE 6K (5760x3240) UI Master Generator for SMTInsider — 2D EM Field Solver (ext-field-solver-2d).
Logical canvas: 1920x1080 scaled cleanly by S=3 -> 5760x3240 so EVERY zoom crop strictly downscales.
Reads REAL solved 48x28 Laplace PDE fieldMap (E & V) directly from /tmp/fs2d_vid/fields.json
and embeds the native PBR 3D Quasi-TEM viewport from /tmp/fs2d_vid/app_vp_3d.ppm.
Every single number matches calcExtFieldSolver2d (High 120x68, 8,160 cells) verbatim!
"""
import json
import math
import os
import numpy as np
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
        _FC[k] = ImageFont.truetype(path, int(round(sz * S)))
    return _FC[k]

def sc(v): return int(round(v * S))
def sr(x0, y0, x1, y1): return (sc(x0), sc(y0), sc(x1), sc(y1))

# SMTInsider Midnight Telemetry Palette
BG       = (8, 13, 20)
PANEL    = (14, 21, 31)
PANEL2   = (11, 17, 25)
CARD     = (17, 26, 39)
BORDER   = (40, 56, 76)
BORDER_B = (62, 88, 118)
TXT      = (234, 241, 249)
TXT_DIM  = (146, 164, 186)
TXT_MUT  = (98, 116, 138)
CYAN     = (83, 209, 204)
CYAN_BG  = (16, 48, 56)
AMBER    = (242, 184, 86)
AMBER_BG = (52, 38, 16)
GREEN    = (52, 211, 153)
GREEN_BG = (14, 52, 38)
RED      = (244, 82, 102)
RED_BG   = (58, 18, 28)
VIOLET   = (168, 128, 250)
VIO_BG   = (38, 26, 66)

# Exact High (120x68, 8,160 cells) verified solver sweeps
# [mask_mil, zDiff_ohm, z0_se_ohm, modal_skew_ps_in]
MASK_SWEEP = [
    (0.0, 104.47, 55.65, 12.21), (0.3, 99.83, 54.59,  9.90),
    (0.6,  99.01, 53.61, 10.17), (0.9, 95.82, 52.82,  7.49),
    (1.2,  94.50, 52.47,  6.35), (1.5, 93.77, 52.11,  5.87),
    (1.8,  92.48, 51.87,  4.43), (2.1, 92.00, 51.58,  3.99),
    (2.4,  90.93, 51.37,  2.96), (2.7, 90.25, 51.05,  1.90),
    (3.0,  89.60, 50.83,  1.33),
]

# [dk2, zDiff_ohm, modal_skew_ps_in, erEff]
DK2_SWEEP = [
    (2.8, 104.97,  1.74, 3.390), (3.0, 103.21,  1.48, 3.507),
    (3.2, 101.54,  1.22, 3.623), (3.4,  99.96,  0.96, 3.738),
    (3.6,  98.45,  0.72, 3.854), (3.8,  97.01,  0.47, 3.970),
    (4.0,  95.63,  0.24, 4.085), (4.2,  94.31,  0.00, 4.200),
    (4.4,  93.04, -0.23, 4.315), (4.6,  91.83, -0.46, 4.430),
    (4.8,  90.66, -0.68, 4.545),
]

# Shared exact logical coordinates (imported verbatim by compose_video.py!)
FIELD_CANVAS_RECT = (318, 200, 1094, 482)
MASK_PLOT_RECT    = (318, 542, 694, 756)
DK2_PLOT_RECT     = (718, 542, 1094, 756)
VP_RECT           = (1128, 114, 1898, 700)


def rbox(d, x0, y0, x1, y1, r=7, fill=PANEL, outline=BORDER, width=1):
    d.rounded_rectangle(sr(x0, y0, x1, y1), radius=sc(r), fill=fill,
                        outline=outline, width=max(1, sc(width)))


def txt(d, x, y, s, font_path=FONT_SANS_R, sz=11, fill=TXT, anchor="la"):
    d.text((sc(x), sc(y)), s, font=fnt(font_path, sz), fill=fill, anchor=anchor)


def plasma_rgb_arr(t):
    """Perceptually uniform Plasma colormap matching FieldSolver2dTab.jsx & render_3d.cpp."""
    t = np.clip(t, 0.0, 1.0)
    stops = np.array([0.00, 0.18, 0.42, 0.68, 0.88, 1.00], dtype=np.float32)
    cols = np.array([
        [ 10,  16,  32],
        [ 44,  18,  98],
        [146,  34, 144],
        [226,  92,  82],
        [252, 188,  52],
        [255, 250, 178],
    ], dtype=np.float32)
    out = np.zeros((*t.shape, 3), dtype=np.float32)
    for c in range(3):
        out[..., c] = np.interp(t, stops, cols[:, c])
    return np.clip(out, 0, 255).astype(np.uint8)


def render_2d_field_canvas(base_img, d, fdata):
    """Render the real solved 48x28 Laplace |E(x,y)| plasma map + Marching-Squares V(x,y) contours + vector geometry."""
    x0, y0, x1, y1 = FIELD_CANVAS_RECT
    cw = sc(x1 - x0)
    ch = sc(y1 - y0)

    fmap = fdata["fieldMap"]
    ny = len(fmap)
    nx = len(fmap[0])
    e_grid = np.zeros((ny, nx), dtype=np.float32)
    v_grid = np.zeros((ny, nx), dtype=np.float32)
    er_grid = np.zeros((ny, nx), dtype=np.float32)
    for j in range(ny):
        row = fmap[j]
        for i in range(nx):
            e_grid[j, i] = float(row[i]["e"])
            v_grid[j, i] = float(row[i]["v"])
            er_grid[j, i] = float(row[i]["er"])

    # Normalize |E| with gentle power curve to reveal both core and air fringe fields cleanly
    p99 = float(np.percentile(e_grid, 99.2)) + 1e-6
    en = np.power(np.clip(e_grid / p99, 0.0, 1.0), 0.56)

    # Flip vertically so y=0 (GND plane) is at the bottom of the canvas!
    en_flip = en[::-1, :]
    er_flip = er_grid[::-1, :]
    rgb_small = plasma_rgb_arr(en_flip)

    # Blend subtle FR-4 emerald tint where er >= 4.0 and |E| is weak so dielectric stack boundary reads unmistakably
    fr4_mask = (er_flip > 3.9).astype(np.float32)[..., None]
    low_e = np.clip(1.0 - en_flip * 2.4, 0.0, 1.0)[..., None]
    fr4_col = np.array([12.0, 48.0, 38.0], dtype=np.float32)
    rgb_small = np.clip(rgb_small * (1.0 - 0.55 * fr4_mask * low_e) + fr4_col * (0.55 * fr4_mask * low_e), 0, 255).astype(np.uint8)

    # Smooth bilinear upsample to 6K canvas size
    heat_im = Image.fromarray(rgb_small, mode="RGB").resize((cw, ch), Image.Resampling.BICUBIC)
    base_img.paste(heat_im, (sc(x0), sc(y0)))

    # Coordinate mapper: physical mils -> logical px inside FIELD_CANVAS_RECT
    roi_hx = float(fdata["roiHalfX"])  # 16.0 mil
    roi_my = float(fdata["roiMaxY"])   # 16.8 mil
    def mx(x_mil):
        return x0 + (x_mil + roi_hx) / (2.0 * roi_hx) * (x1 - x0)
    def my(y_mil):
        return y1 - (y_mil / roi_my) * (y1 - y0)

    # Subtle physical mil grid overlay
    for xm in range(-12, 13, 4):
        gx = sc(mx(xm))
        d.line([(gx, sc(y0)), (gx, sc(y1))], fill=(42, 62, 86), width=sc(0.6))
    for ym in [5.0, 10.0, 15.0]:
        gy = sc(my(ym))
        d.line([(sc(x0), gy), (sc(x1), gy)], fill=(42, 62, 86), width=sc(0.6))

    # Genuine Marching-Squares equipotential voltage contour lines from solved V(x,y)
    levels = [-0.42, -0.30, -0.18, -0.08, 0.0, 0.08, 0.18, 0.30, 0.42]
    for lv in levels:
        is_zero = abs(lv) < 1e-4
        col = (120, 235, 228) if is_zero else ((255, 210, 135) if lv > 0 else (130, 214, 255))
        lw = max(1, sc(1.3 if is_zero else 0.9))
        for j in range(ny - 1):
            for i in range(nx - 1):
                v00 = v_grid[j, i]
                v10 = v_grid[j, i + 1]
                v11 = v_grid[j + 1, i + 1]
                v01 = v_grid[j + 1, i]
                pts = []
                # Edges: bottom (00-10), right (10-11), top (01-11), left (00-01)
                edges = [
                    (v00, v10, i, j, i + 1, j),
                    (v10, v11, i + 1, j, i + 1, j + 1),
                    (v01, v11, i, j + 1, i + 1, j + 1),
                    (v00, v01, i, j, i, j + 1),
                ]
                for va, vb, xa, ya, xb, yb in edges:
                    if (va - lv) * (vb - lv) < 0.0:
                        t = (lv - va) / (vb - va + 1e-12)
                        gx = xa + t * (xb - xa)
                        gy = ya + t * (yb - ya)
                        px = x0 + (gx + 0.5) / nx * (x1 - x0)
                        py = y1 - (gy + 0.5) / ny * (y1 - y0)
                        pts.append((sc(px), sc(py)))
                if len(pts) == 2:
                    d.line([pts[0], pts[1]], fill=col, width=lw)

    # Crisp vector PCB geometry: FR-4 boundary, conformal solder mask outline, GND plane, and trapezoidal Cu traces!
    h1 = float(fdata["h1Mils"])          # 5.0
    t_cu = float(fdata["copperThickMils"]) # 1.4
    w_bot = float(fdata["widthMils"])    # 7.0
    w_top = float(fdata["wTopMils"])     # 6.405
    sp = float(fdata["spacingMils"])     # 6.0
    t_sm = float(fdata["solderMaskMils"]) # 0.8

    # FR-4 Core top interface dashed line
    y_fr4 = sc(my(h1))
    for gx in range(sc(x0) + 6, sc(x1) - 6, sc(10)):
        d.line([(gx, y_fr4), (min(gx + sc(5), sc(x1) - 4), y_fr4)], fill=(70, 210, 155), width=max(1, sc(1.1)))

    # Conformal Solder Mask emerald boundary profile (0.8 mil conformal over both traces + gap!)
    xc = 0.5 * (w_bot + sp)  # 6.5 mil
    sm_poly = [
        (-roi_hx, h1 + t_sm),
        (-xc - w_bot * 0.5 - t_sm, h1 + t_sm),
        (-xc - w_top * 0.5 - t_sm * 0.7, h1 + t_cu + t_sm),
        (-xc + w_top * 0.5 + t_sm * 0.7, h1 + t_cu + t_sm),
        (-xc + w_bot * 0.5 + t_sm, h1 + t_sm),
        ( xc - w_bot * 0.5 - t_sm, h1 + t_sm),
        ( xc - w_top * 0.5 - t_sm * 0.7, h1 + t_cu + t_sm),
        ( xc + w_top * 0.5 + t_sm * 0.7, h1 + t_cu + t_sm),
        ( xc + w_bot * 0.5 + t_sm, h1 + t_sm),
        ( roi_hx, h1 + t_sm),
    ]
    d.line([(sc(mx(px)), sc(my(py))) for px, py in sm_poly], fill=(52, 232, 162), width=sc(1.8))

    # Bottom Copper Reference GND Plane
    d.rectangle(sr(x0, y1 - 8, x1, y1), fill=(192, 114, 48), outline=(238, 168, 92), width=max(1, sc(0.8)))

    # Two Trapezoidal Copper Signal Traces (+0.5V Amber Left, -0.5V Cyan Right)
    for sgn, fill_c, edge_c, lbl in [
        (-1.0, (238, 154, 42), (255, 224, 155), "+0.5V"),
        ( 1.0, ( 42, 186, 238), (175, 240, 255), "−0.5V"),
    ]:
        cx = sgn * xc
        poly = [
            (sc(mx(cx - w_bot * 0.5)), sc(my(h1))),
            (sc(mx(cx + w_bot * 0.5)), sc(my(h1))),
            (sc(mx(cx + w_top * 0.5)), sc(my(h1 + t_cu))),
            (sc(mx(cx - w_top * 0.5)), sc(my(h1 + t_cu))),
        ]
        d.polygon(poly, fill=fill_c, outline=edge_c)
        d.line(poly + [poly[0]], fill=edge_c, width=sc(1.4))
        txt(d, mx(cx), my(h1 + t_cu * 0.5), lbl, FONT_MONO_B, 9, (10, 14, 22), "mm")

    # Physical annotations inside canvas (clean dark telemetry pills — zero contour overlap!)
    rbox(d, mx(-15.5), my(3.25), mx(-4.8), my(1.25), r=3, fill=(8, 16, 22), outline=(44, 118, 92), width=0.7)
    txt(d, mx(-10.15), my(2.25), "FR-4 Core H1=5.0 mil · Dk1=4.2", FONT_MONO_B, 7.2, (140, 235, 195), "mm")

    rbox(d, mx(-9.6), my(16.25), mx(9.6), my(14.55), r=4, fill=(9, 15, 25), outline=(56, 98, 112), width=0.7)
    txt(d, mx(0.0), my(15.4), "Odd Mode V(x,y) Contours  ·  0V Virtual GND Symmetry Plane", FONT_SANS_B, 7.8, (195, 242, 238), "mm")

    rbox(d, mx(6.4), my(10.6), mx(15.4), my(8.7), r=3, fill=(8, 20, 18), outline=(52, 211, 153), width=0.7)
    txt(d, mx(10.9), my(9.65), "Conformal Mask 0.8 mil", FONT_MONO_B, 7.2, (82, 245, 178), "mm")

    txt(d, mx(-15.1), my(15.6), "Air (Dk 1.0)", FONT_MONO_R, 7.8, TXT_DIM, "la")
    txt(d, mx(0.0), y1 - 4.2, "BOTTOM COPPER GND REFERENCE PLANE  (V = 0.0 V)", FONT_MONO_B, 7.5, (18, 12, 6), "mm")

    # Crisp Plasma Colorbar strip on top-right inside canvas
    cbx0, cby0, cbx1, cby1 = x1 - 156, y0 + 10, x1 - 12, y0 + 22
    cb_arr = plasma_rgb_arr(np.linspace(0, 1, sc(cbx1 - cbx0), dtype=np.float32)[None, :])
    cb_im = Image.fromarray(np.repeat(cb_arr, sc(cby1 - cby0), axis=0), mode="RGB")
    base_img.paste(cb_im, (sc(cbx0), sc(cby0)))
    d.rectangle(sr(cbx0, cby0, cbx1, cby1), outline=BORDER_B, width=max(1, sc(0.8)))
    txt(d, cbx0, cby1 + 4, "0.0", FONT_MONO_R, 7.5, TXT_DIM, "la")
    txt(d, (cbx0 + cbx1) / 2, cby1 + 4, "|E(x,y)| V/mil", FONT_MONO_B, 7.5, TXT, "ma")
    txt(d, cbx1, cby1 + 4, "0.38", FONT_MONO_R, 7.5, AMBER, "ra")

    # Outer border
    d.rectangle(sr(x0, y0, x1, y1), outline=BORDER_B, width=max(1, sc(1.1)))


def draw_mask_sweep_plot(d):
    x0, y0, x1, y1 = MASK_PLOT_RECT
    rbox(d, x0, y0, x1, y1, r=5, fill=PANEL2, outline=BORDER, width=1)
    # Plot axes: x = 0.0..3.0 mil, y = 45..112 Ohm
    px0, py0, px1, py1 = x0 + 42, y0 + 16, x1 - 14, y1 - 26

    def mx(m): return px0 + (m / 3.0) * (px1 - px0)
    def my(z): return py1 - ((z - 45.0) / 67.0) * (py1 - py0)

    # Horizontal grid + target 100 / 50 Ohm reference bands
    for zv in [50, 65, 80, 95, 100, 110]:
        gy = sc(my(zv))
        is_tgt = zv in (50, 100)
        d.line([(sc(px0), gy), (sc(px1), gy)],
               fill=(48, 86, 90) if is_tgt else (26, 38, 52),
               width=max(1, sc(1.1 if is_tgt else 0.7)))
        txt(d, px0 - 5, my(zv), f"{zv}", FONT_MONO_R, 7.5, CYAN if is_tgt else TXT_MUT, "rm")
    for mv in [0.0, 0.8, 1.5, 2.2, 3.0]:
        gx = sc(mx(mv))
        d.line([(gx, sc(py0)), (gx, sc(py1))], fill=(26, 38, 52), width=max(1, sc(0.7)))
        txt(d, mx(mv), py1 + 6, f"{mv:.1f}", FONT_MONO_R, 7.5, CYAN if abs(mv - 0.8) < 0.05 else TXT_MUT, "mt")

    # Active 0.8 mil vertical dashed line
    gx08 = sc(mx(0.8))
    for gy in range(sc(py0), sc(py1), sc(7)):
        d.line([(gx08, gy), (gx08, min(gy + sc(4), sc(py1)))], fill=(64, 198, 148), width=max(1, sc(1.0)))

    # Plot Z_diff (Cyan) & Z0_SE (Amber) exact High 120x68 curves
    pts_d = [(sc(mx(m)), sc(my(zd))) for m, zd, _, _ in MASK_SWEEP]
    pts_s = [(sc(mx(m)), sc(my(zs))) for m, _, zs, _ in MASK_SWEEP]
    d.line(pts_d, fill=CYAN, width=sc(2.3))
    d.line(pts_s, fill=AMBER, width=sc(2.0))
    for px, py in pts_d[::2]:
        d.ellipse((px - sc(2.6), py - sc(2.6), px + sc(2.6), py + sc(2.6)), fill=CYAN, outline=BG)
    for px, py in pts_s[::2]:
        d.ellipse((px - sc(2.3), py - sc(2.3), px + sc(2.3), py + sc(2.3)), fill=AMBER, outline=BG)

    # Highlight operating point (0.8 mil -> 95.90 Ohm) with clean non-overlapping pill
    opx, opy = sc(mx(0.8)), sc(my(95.90))
    d.ellipse((opx - sc(4.5), opy - sc(4.5), opx + sc(4.5), opy + sc(4.5)), fill=GREEN, outline=(255, 255, 255), width=max(1, sc(1.1)))
    rbox(d, mx(0.95), my(85.0) - 9, mx(2.90), my(85.0) + 9, r=3, fill=(10, 22, 26), outline=GREEN, width=0.7)
    txt(d, mx(1.92), my(85.0), "0.8 mil: 95.90 Ω (−8.57 Ω)", FONT_MONO_B, 7.6, GREEN, "mm")
    rbox(d, mx(1.20), my(63.0) - 8, mx(2.88), my(63.0) + 8, r=3, fill=(24, 20, 12), outline=AMBER, width=0.6)
    txt(d, mx(2.04), my(63.0), "SE Z0: 55.65→50.83 Ω", FONT_MONO_B, 7.3, AMBER, "mm")
    txt(d, (px0 + px1) / 2, y1 - 6, "Conformal Solder Mask Thickness (mil, Dk = 3.5)", FONT_SANS_R, 7.5, TXT_DIM, "mb")


def draw_dk2_sweep_plot(d):
    x0, y0, x1, y1 = DK2_PLOT_RECT
    rbox(d, x0, y0, x1, y1, r=5, fill=PANEL2, outline=BORDER, width=1)
    # Plot axes: x = 2.8..4.8, Left Y = Z_diff (88..108 Ohm), Right Y = Modal Skew (-1.0..+2.0 ps/in)
    px0, py0, px1, py1 = x0 + 40, y0 + 16, x1 - 36, y1 - 26

    def mx(dk): return px0 + ((dk - 2.8) / 2.0) * (px1 - px0)
    def myz(z): return py1 - ((z - 88.0) / 20.0) * (py1 - py0)
    def mys(sk): return py1 - ((sk + 1.0) / 3.0) * (py1 - py0)

    for zv in [90, 95, 100, 105]:
        gy = sc(myz(zv))
        d.line([(sc(px0), gy), (sc(px1), gy)], fill=(26, 38, 52), width=max(1, sc(0.7)))
        txt(d, px0 - 5, myz(zv), f"{zv}", FONT_MONO_R, 7.5, CYAN, "rm")
    for skv in [-0.5, 0.0, 0.5, 1.0, 1.5]:
        gy = sc(mys(skv))
        if abs(skv) < 1e-4:
            d.line([(sc(px0), gy), (sc(px1), gy)], fill=(44, 96, 76), width=max(1, sc(1.1)))
        txt(d, px1 + 4, mys(skv), f"{skv:+.1f}", FONT_MONO_R, 7.2, GREEN if abs(skv) < 1e-4 else AMBER, "lm")
    for dk in [2.8, 3.2, 3.6, 4.2, 4.8]:
        gx = sc(mx(dk))
        d.line([(gx, sc(py0)), (gx, sc(py1))], fill=(26, 38, 52), width=max(1, sc(0.7)))
        txt(d, mx(dk), py1 + 6, f"{dk:.1f}", FONT_MONO_R, 7.5, GREEN if abs(dk - 4.2) < 0.05 else TXT_MUT, "mt")

    # Exact Homogeneous Zero-Skew vertical crosshair at Dk2 = Dk1 = 4.2
    gx42 = sc(mx(4.2))
    for gy in range(sc(py0), sc(py1), sc(7)):
        d.line([(gx42, gy), (gx42, min(gy + sc(4), sc(py1)))], fill=GREEN, width=max(1, sc(1.1)))

    pts_z = [(sc(mx(dk)), sc(myz(zd))) for dk, zd, _, _ in DK2_SWEEP]
    pts_k = [(sc(mx(dk)), sc(mys(sk))) for dk, _, sk, _ in DK2_SWEEP]
    d.line(pts_z, fill=CYAN, width=sc(2.3))
    d.line(pts_k, fill=AMBER, width=sc(2.1))
    for px, py in pts_z[::2]:
        d.ellipse((px - sc(2.4), py - sc(2.4), px + sc(2.4), py + sc(2.4)), fill=CYAN, outline=BG)
    for px, py in pts_k[::2]:
        d.ellipse((px - sc(2.4), py - sc(2.4), px + sc(2.4), py + sc(2.4)), fill=AMBER, outline=BG)

    # Zero-skew sweet spot callout cleanly placed in open upper-right quadrant (zero curve overlap!)
    zx, zy = sc(mx(4.2)), sc(mys(0.0))
    d.ellipse((zx - sc(4.5), zy - sc(4.5), zx + sc(4.5), zy + sc(4.5)), fill=GREEN, outline=(255, 255, 255), width=max(1, sc(1.1)))
    rbox(d, mx(3.68), myz(105.6) - 8, mx(4.78), myz(105.6) + 8, r=3, fill=(10, 26, 22), outline=GREEN, width=0.7)
    txt(d, mx(4.23), myz(105.6), "Dk2=4.2: 0.00 ps/in", FONT_MONO_B, 7.3, GREEN, "mm")
    rbox(d, mx(2.86), myz(93.4) - 8, mx(3.74), myz(93.4) + 8, r=3, fill=(12, 24, 34), outline=CYAN, width=0.6)
    txt(d, mx(3.30), myz(93.4), "Z_diff (Ω) · Left", FONT_MONO_B, 7.0, CYAN, "mm")
    rbox(d, mx(2.86), myz(90.4) - 7, mx(3.88), myz(90.4) + 7, r=3, fill=(24, 20, 12), outline=AMBER, width=0.6)
    txt(d, mx(3.37), myz(90.4), "Skew (ps/in) · Right", FONT_MONO_B, 6.8, AMBER, "mm")
    txt(d, (px0 + px1) / 2, y1 - 6, "Upper Prepreg Dk2 (Core Dk1 = 4.20 fixed)", FONT_SANS_R, 7.5, TXT_DIM, "mb")


def main():
    with open("/tmp/fs2d_vid/fields.json", "r") as f:
        fields = json.load(f)
    diff_coat = fields["diff_coat"]

    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # =========================================================================
    # 1. HEADER BAR (y = 0..50)
    # =========================================================================
    d.rectangle(sr(0, 0, 1920, 50), fill=(11, 18, 28))
    d.line([(0, sc(50)), (W, sc(50))], fill=BORDER, width=sc(1))

    rbox(d, 16, 10, 134, 40, r=6, fill=CYAN_BG, outline=CYAN, width=1.2)
    txt(d, 75, 25, "SMTINSIDER", FONT_MONO_B, 13, CYAN, "mm")

    rbox(d, 146, 12, 268, 38, r=5, fill=(24, 34, 52), outline=BORDER_B, width=1)
    txt(d, 207, 25, "SI & High-Speed", FONT_SANS_B, 10, TXT_DIM, "mm")

    txt(d, 284, 16, "2D EM Field Solver", FONT_SANS_B, 15, TXT, "lm")
    txt(d, 284, 35, "Conservative Red-Black SOR Finite-Volume Laplace PDE  ·  Even/Odd Quasi-TEM Modal Extractor", FONT_SANS_R, 9.5, TXT_DIM, "lm")

    # Right status chips
    rbox(d, 1356, 11, 1564, 39, r=6, fill=VIO_BG, outline=VIOLET, width=1)
    txt(d, 1460, 25, "HIGH 120×68 · 8,160 CELLS", FONT_MONO_B, 9.5, VIOLET, "mm")

    rbox(d, 1576, 11, 1904, 39, r=6, fill=GREEN_BG, outline=GREEN, width=1.2)
    txt(d, 1740, 25, "SOLVED · Z_diff 95.90 Ω · 477 ITERS", FONT_MONO_B, 10, GREEN, "mm")

    # =========================================================================
    # 2. LEFT PARAMETER SIDEBAR (x = 14..296, y = 62..1066)
    # =========================================================================
    rbox(d, 14, 62, 296, 1066, r=8, fill=PANEL, outline=BORDER, width=1)
    txt(d, 28, 78, "SOLVER CONFIGURATION", FONT_MONO_B, 10, CYAN, "la")
    d.line([(sc(26), sc(98)), (sc(284), sc(98))], fill=BORDER, width=sc(1))

    # Topology Pills (2x2)
    txt(d, 28, 108, "Cross-Section Topology", FONT_SANS_B, 9.5, TXT_DIM, "la")
    topos = [
        ("Coated Microstrip", True), ("Inhom. Stripline", False),
        ("Uncoated Microstrip", False), ("CBCPW Coplanar", False),
    ]
    for idx, (label, active) in enumerate(topos):
        bx = 28 + (idx % 2) * 130
        by = 128 + (idx // 2) * 32
        rbox(d, bx, by, bx + 122, by + 26, r=5,
             fill=CYAN_BG if active else PANEL2,
             outline=CYAN if active else BORDER, width=1.2 if active else 0.9)
        txt(d, bx + 61, by + 13, label, FONT_SANS_B if active else FONT_SANS_R, 8.2,
            CYAN if active else TXT_DIM, "mm")

    # Excitation Mode Pills
    txt(d, 28, 200, "Excitation & Modal Analysis", FONT_SANS_B, 9.5, TXT_DIM, "la")
    for idx, (label, active) in enumerate([("Single-Ended", False), ("Differential (E/O)", True)]):
        bx = 28 + idx * 130
        rbox(d, bx, 218, bx + 122, 244, r=5,
             fill=CYAN_BG if active else PANEL2,
             outline=CYAN if active else BORDER, width=1.2 if active else 0.9)
        txt(d, bx + 61, 231, label, FONT_SANS_B if active else FONT_SANS_R, 8.5,
            CYAN if active else TXT_DIM, "mm")

    # Grid Quality Pills
    txt(d, 28, 256, "Finite-Volume Grid Resolution", FONT_SANS_B, 9.5, TXT_DIM, "la")
    for idx, (label, active) in enumerate([("Fast 72×44", False), ("Std 96×56", False), ("High 120×68", True)]):
        bx = 28 + idx * 86
        rbox(d, bx, 274, bx + 80, 298, r=5,
             fill=VIO_BG if active else PANEL2,
             outline=VIOLET if active else BORDER, width=1.2 if active else 0.9)
        txt(d, bx + 40, 286, label, FONT_MONO_B if active else FONT_MONO_R, 7.6,
            VIOLET if active else TXT_DIM, "mm")

    # Input Parameter Rows
    sections = [
        ("TRACE GEOMETRY (TRAPEZOIDAL)", 312, [
            ("Trace Base Width (W)",   "7.00 mil",  "0.178 mm",  CYAN),
            ("Pair Edge Spacing (S)",  "6.00 mil",  "0.152 mm",  CYAN),
            ("Copper Weight (t)",      "1.40 mil",  "1.0 oz Cu", AMBER),
            ("Etch Sidewall Angle",    "78.0 °",    "W_top 6.40", AMBER),
        ]),
        ("INHOMOGENEOUS DIELECTRIC STACK", 514, [
            ("Core Height (H1)",       "5.00 mil",  "FR-4 Core", TXT),
            ("Core Permittivity (Dk1)","4.20",      "tan δ 0.020", CYAN),
            ("Prepreg Height (H2)",    "6.50 mil",  "Upper Layer", TXT_DIM),
            ("Prepreg Dk2 (Stripline)","3.50",      "Glass-Resin", TXT_DIM),
        ]),
        ("CONFORMAL SOLDER MASK", 716, [
            ("Mask Thickness (t_sm)",  "0.80 mil",  "Conformal", GREEN),
            ("Mask Permittivity",      "3.50",      "LPI Epoxy", GREEN),
            ("CBCPW Coplanar Gap",     "6.00 mil",  "N/A (MS)",  TXT_MUT),
        ]),
    ]

    for title, sy, rows in sections:
        txt(d, 28, sy, title, FONT_MONO_B, 8.5, TXT_MUT, "la")
        d.line([(sc(28), sc(sy + 14)), (sc(282), sc(sy + 14))], fill=(30, 44, 62), width=sc(0.8))
        ry = sy + 20
        for label, val, sub, col in rows:
            rbox(d, 28, ry, 282, ry + 36, r=5, fill=PANEL2, outline=(32, 46, 66), width=0.8)
            txt(d, 38, ry + 11, label, FONT_SANS_R, 8.8, TXT_DIM, "lm")
            txt(d, 38, ry + 26, sub, FONT_MONO_R, 7.6, TXT_MUT, "lm")
            txt(d, 272, ry + 18, val, FONT_MONO_B, 11, col, "rm")
            ry += 42

    # Solver Convergence Diagnostics Box at Sidebar Bottom
    rbox(d, 28, 886, 282, 1052, r=6, fill=(11, 22, 32), outline=(42, 92, 96), width=1.1)
    txt(d, 40, 902, "CONVERGENCE DIAGNOSTICS", FONT_MONO_B, 8.5, CYAN, "la")
    diag_rows = [
        ("Method",      "Red-Black SOR (ω=1.82)", TXT),
        ("Mesh Cells",  "120 × 68 = 8,160",       VIOLET),
        ("Iterations",  "477 (Dual Air + Dk)",    GREEN),
        ("Residual",    "< 1.0 × 10⁻⁵ V  (PASS)", GREEN),
        ("Peak |E|",    "0.379 V/mil  @ Cu Edge", AMBER),
        ("Δ vs Bare",   "−10.41 Ω vs Analytical", RED),
    ]
    dy = 924
    for k, v, col in diag_rows:
        txt(d, 40, dy, k, FONT_SANS_R, 8.2, TXT_DIM, "la")
        txt(d, 272, dy, v, FONT_MONO_B, 8.2, col, "ra")
        dy += 20

    # =========================================================================
    # 3. CENTER ANALYTICS COLUMN (x = 308..1106)
    # =========================================================================

    # Row 1: 4 Flagship KPI Cards (y = 62..154)
    kpis = [
        ("DIFFERENTIAL Z_diff", "95.90 Ω", "Odd 47.95 · Even 63.46 Ω", "−8.57 Ω vs Uncoated", CYAN, CYAN_BG),
        ("EFFECTIVE Dk (ε_eff)", "3.043",  "t_pd = 147.8 ps/in (5.82 ps/mm)", "Dual Air + Dk Solve", GREEN, GREEN_BG),
        ("MODAL COUPLING",       "11.5% / 16.3%", "k_C = 11.5% · k_L = 16.3%", "C 121.4 pF/m · L 279 nH/m", AMBER, AMBER_BG),
        ("EVEN−ODD MODAL SKEW",  "7.47 ps/in", "Uncoated: 12.21 ps/in", "Stripline: 0.84 ps/in (14.5×)", VIOLET, VIO_BG),
    ]
    kw = 191
    for i, (title, val, sub, pill, col, bgc) in enumerate(kpis):
        kx0 = 308 + i * (kw + 11)
        rbox(d, kx0, 62, kx0 + kw, 154, r=7, fill=CARD, outline=col if i == 0 else BORDER, width=1.4 if i == 0 else 1)
        d.rectangle(sr(kx0, 62, kx0 + kw, 65), fill=col)
        txt(d, kx0 + 12, 75, title, FONT_MONO_B, 8.2, TXT_DIM, "la")
        txt(d, kx0 + 12, 101, val, FONT_MONO_B, 17 if i != 2 else 14.5, col, "lm")
        txt(d, kx0 + 12, 122, sub, FONT_SANS_R, 8.0, TXT_DIM, "lm")
        rbox(d, kx0 + 10, 132, kx0 + kw - 10, 148, r=4, fill=bgc, outline=col, width=0.6)
        txt(d, kx0 + kw / 2, 140, pill, FONT_MONO_B, 7.4, col, "mm")

    # Row 2: Live Solved 2D Cross-Section Field Canvas Card (y = 164..494)
    rbox(d, 308, 164, 1106, 494, r=8, fill=PANEL, outline=BORDER, width=1)
    txt(d, 322, 178, "SOLVED 2D LAPLACE CROSS-SECTION  ·  PLASMA |E(x,y)| + EQUIPOTENTIAL V(x,y)", FONT_MONO_B, 9.5, CYAN, "lm")
    # Mode toggle pills matching FieldSolver2dTab.jsx
    for idx, (lbl, act) in enumerate([("|E| Field", True), ("Voltage V", False), ("Dielectric ε_r", False)]):
        px = 860 + idx * 78
        rbox(d, px, 170, px + 72, 190, r=4, fill=CYAN_BG if act else PANEL2, outline=CYAN if act else BORDER, width=0.9)
        txt(d, px + 36, 180, lbl, FONT_MONO_B if act else FONT_MONO_R, 7.8, CYAN if act else TXT_DIM, "mm")
    render_2d_field_canvas(img, d, diff_coat)

    # Row 3: Two Live Parametric Sweep Cards (y = 504..772)
    rbox(d, 308, 504, 702, 772, r=8, fill=PANEL, outline=BORDER, width=1)
    txt(d, 320, 520, "SOLDER MASK SWEEP  (0.0 → 3.0 mil)", FONT_MONO_B, 9.2, CYAN, "lm")
    txt(d, 690, 520, "ΔZ_diff = −14.87 Ω", FONT_MONO_B, 8.5, RED, "rm")
    draw_mask_sweep_plot(d)

    rbox(d, 712, 504, 1106, 772, r=8, fill=PANEL, outline=BORDER, width=1)
    txt(d, 724, 520, "STRIPLINE PREPREG Dk2 SWEEP  (2.8 → 4.8)", FONT_MONO_B, 9.2, AMBER, "lm")
    txt(d, 1094, 520, "0.00 ps/in @ Dk2=4.2", FONT_MONO_B, 8.5, GREEN, "rm")
    draw_dk2_sweep_plot(d)

    # Row 4: RLGC Per-Unit-Length Matrix + 4-Topology Shoot-Out (y = 782..1066)
    # Left Half: RLGC Modal Matrix
    rbox(d, 308, 782, 702, 1066, r=8, fill=PANEL, outline=BORDER, width=1)
    txt(d, 322, 799, "QUASI-TEM MODAL & RLGC EXTRACTION", FONT_MONO_B, 9.5, CYAN, "lm")
    txt(d, 690, 799, "Dual Air / Dielectric", FONT_MONO_R, 8.2, TXT_MUT, "rm")

    tbl_hdr = [(322, "Parameter", "la"), (512, "Coated MS", "ra"), (602, "Uncoated", "ra"), (690, "Stripline", "ra")]
    d.rectangle(sr(318, 814, 694, 834), fill=(20, 32, 46))
    for hx, hlbl, hanc in tbl_hdr:
        txt(d, hx, 824, hlbl, FONT_MONO_B, 8.2, TXT_DIM, hanc)

    rlgc_rows = [
        ("Z_diff (Ω)",       "95.90 Ω",   "104.47 Ω",  "99.19 Ω",  CYAN),
        ("Z_odd / Z_even",   "48.0 / 63.5","52.2 / 66.6","49.6 / 59.5", TXT),
        ("Z_common (Ω)",     "31.73 Ω",   "33.31 Ω",   "29.75 Ω",  TXT_DIM),
        ("Effective ε_eff",  "3.043",     "2.565",     "3.796",    GREEN),
        ("Delay t_pd",       "147.8 ps/in","135.7 ps/in","165.1 ps/in", TXT),
        ("Cap C_eff (pF/m)", "121.4",     "102.3",     "131.0",    AMBER),
        ("Ind L_eff (nH/m)", "279.0",     "279.0",     "322.3",    AMBER),
        ("k_C / k_L (%)",    "11.5 / 16.3","7.8 / 16.3","8.8 / 9.3", VIOLET),
        ("Modal Skew",       "7.47 ps/in","12.21 ps/in","0.84 ps/in", GREEN),
    ]
    ry = 844
    for idx, (pname, v1, v2, v3, col) in enumerate(rlgc_rows):
        if idx % 2 == 1:
            d.rectangle(sr(318, ry - 9, 694, ry + 13), fill=(11, 18, 27))
        txt(d, 322, ry + 2, pname, FONT_SANS_R, 8.5, TXT_DIM, "lm")
        txt(d, 512, ry + 2, v1, FONT_MONO_B, 8.5, col, "rm")
        txt(d, 602, ry + 2, v2, FONT_MONO_R, 8.4, RED if idx == 8 else TXT_DIM, "rm")
        txt(d, 690, ry + 2, v3, FONT_MONO_B, 8.5, GREEN if idx in (0, 8) else TXT, "rm")
        ry += 24

    # Right Half: 4-Topology Impedance & FEXT Skew Comparison Bars
    rbox(d, 712, 782, 1106, 1066, r=8, fill=PANEL, outline=BORDER, width=1)
    txt(d, 726, 799, "4-TOPOLOGY SOLVER BENCHMARK  (HIGH 120×68)", FONT_MONO_B, 9.2, AMBER, "lm")

    bars = [
        ("Uncoated Diff Microstrip",   "Z_diff 104.47 Ω", "Skew 12.21 ps/in", 12.21 / 13.0, RED),
        ("Coated Diff Microstrip",     "Z_diff  95.90 Ω", "Skew  7.47 ps/in",  7.47 / 13.0, CYAN),
        ("Inhom. Diff Stripline",      "Z_diff  99.19 Ω", "Skew  0.84 ps/in",  0.84 / 13.0, GREEN),
        ("Coated SE Microstrip (10m)", "Z0      53.27 Ω", "t_pd 149.2 ps/in",  0.55,        AMBER),
        ("Coplanar CBCPW (9.5m/6m)",   "Z0      52.79 Ω", "t_pd 146.0 ps/in",  0.53,        VIOLET),
    ]
    by = 824
    for title, zstr, kstr, frac, col in bars:
        txt(d, 726, by, title, FONT_SANS_B, 8.8, TXT, "la")
        txt(d, 1094, by, f"{zstr}  ·  {kstr}", FONT_MONO_B, 8.0, col, "ra")
        rbox(d, 726, by + 17, 1094, by + 31, r=4, fill=PANEL2, outline=(32, 46, 66), width=0.8)
        bw = max(14, int(round((1094 - 728) * frac)))
        rbox(d, 727, by + 18, 727 + bw, by + 30, r=3, fill=col, outline=col, width=0.5)
        by += 45

    rbox(d, 726, 1042, 1094, 1058, r=4, fill=GREEN_BG, outline=GREEN, width=0.7)
    txt(d, 910, 1050, "STRIPLINE FEXT ADVANTAGE: 14.5× LOWER MODAL SKEW (k_C ≈ k_L)", FONT_MONO_B, 7.6, GREEN, "mm")

    # =========================================================================
    # 4. RIGHT 3D QUASI-TEM VIEWPORT PANEL (x = 1118..1906, y = 62..1066)
    # =========================================================================
    rbox(d, 1118, 62, 1906, 1066, r=8, fill=PANEL, outline=BORDER, width=1)
    txt(d, 1132, 82, "3D QUASI-TEM ELECTROMAGNETIC FIELD VIEWPORT", FONT_MONO_B, 10, CYAN, "lm")
    rbox(d, 1692, 70, 1894, 94, r=5, fill=CYAN_BG, outline=CYAN, width=0.9)
    txt(d, 1793, 82, "REAL 2D LAPLACE PORT MAP", FONT_MONO_B, 8.0, CYAN, "mm")

    # Paste high-DPI PBR 3D viewport render!
    vx0, vy0, vx1, vy1 = VP_RECT
    vp_src = Image.open("/tmp/fs2d_vid/app_vp_3d.ppm").convert("RGB")
    vp_fit = vp_src.resize((sc(vx1 - vx0), sc(vy1 - vy0)), Image.Resampling.LANCZOS)
    img.paste(vp_fit, (sc(vx0), sc(vy0)))
    d.rectangle(sr(vx0, vy0, vx1, vy1), outline=BORDER_B, width=max(1, sc(1.2)))

    # Floating minimalist telemetry legend pills inside 3D viewport corners
    rbox(d, vx0 + 12, vy0 + 12, vx0 + 306, vy0 + 38, r=5, fill=(9, 16, 26), outline=CYAN, width=0.9)
    txt(d, vx0 + 22, vy0 + 25, "●", FONT_SANS_B, 9.0, AMBER, "lm")
    txt(d, vx0 + 34, vy0 + 25, "E-Flux (+/−)", FONT_MONO_B, 7.9, TXT, "lm")
    txt(d, vx0 + 122, vy0 + 25, "●", FONT_SANS_B, 9.0, CYAN, "lm")
    txt(d, vx0 + 134, vy0 + 25, "H-Loops", FONT_MONO_B, 7.9, TXT, "lm")
    txt(d, vx0 + 196, vy0 + 25, "●", FONT_SANS_B, 9.0, GREEN, "lm")
    txt(d, vx0 + 208, vy0 + 25, "Mask 0.8 mil", FONT_MONO_B, 7.9, TXT, "lm")

    rbox(d, vx1 - 216, vy1 - 36, vx1 - 12, vy1 - 10, r=5, fill=(9, 16, 26), outline=AMBER, width=0.9)
    txt(d, vx1 - 114, vy1 - 23, "Z_diff = 95.90 Ω · Odd Mode", FONT_MONO_B, 8.2, AMBER, "mm")

    # Bottom 3D Physics Formulation & Field Equations Panel (y = 714..1054)
    rbox(d, 1128, 714, 1896, 868, r=7, fill=PANEL2, outline=BORDER, width=1)
    txt(d, 1142, 732, "FINITE-VOLUME CONSERVATION PDE FORMULATION", FONT_MONO_B, 9.2, CYAN, "lm")

    eq_cards = [
        ("1. Conservative Laplace PDE", "∇ · ( ε(x,y) ∇V ) = 0", "Harmonic Face ε = 2ε_i ε_j / (ε_i + ε_j)", CYAN),
        ("2. Dual-Pass Extraction",     "Z₀ = 1 / ( c₀ √(C · C_air) )", "ε_eff = C / C_air  ·  L = 1 / (c₀² C_air)", GREEN),
        ("3. Modal Coupling & Skew",    "FEXT ∝ ( k_C − k_L ) / 4", "Δt_pd = t_pd,even − t_pd,odd  (ps/in)", AMBER),
    ]
    for i, (et, eq, es, col) in enumerate(eq_cards):
        ex0 = 1140 + i * 250
        rbox(d, ex0, 748, ex0 + 240, 854, r=6, fill=CARD, outline=BORDER_B, width=0.9)
        d.rectangle(sr(ex0, 748, ex0 + 240, 751), fill=col)
        txt(d, ex0 + 10, 764, et, FONT_SANS_B, 8.5, col, "la")
        txt(d, ex0 + 120, 800, eq, FONT_MONO_B, 10.2 if i != 1 else 9.4, TXT, "mm")
        txt(d, ex0 + 120, 834, es, FONT_MONO_R, 7.6, TXT_DIM, "mm")

    # Bottom Engineering Sign-Off Strip (y = 878..1054)
    rbox(d, 1128, 878, 1896, 1054, r=7, fill=(10, 20, 30), outline=(44, 96, 84), width=1.1)
    txt(d, 1142, 896, "HIGH-SPEED DESIGN TAKEAWAYS  ·  FAB-READY VERIFICATION", FONT_MONO_B, 9.2, GREEN, "lm")

    notes = [
        ("●", CYAN,  "Solder Mask Shift: 0.8 mil conformal LPI mask (Dk 3.5) drops microstrip Z_diff by −8.57 Ω (104.47 → 95.90 Ω)."),
        ("●", AMBER, "Trapezoidal Etch: 78° copper sidewall narrows top width from 7.00 to 6.40 mil — captured directly on 120×68 mesh."),
        ("●", GREEN, "Zero-FEXT Stripline: Embedding pair in Core (Dk 4.2) + Prepreg (Dk 3.5) equalizes k_C (8.8%) ≈ k_L (9.3%) → 0.84 ps/in."),
        ("●", VIOLET,"Homogeneous Sweet Spot: Matching Dk2 = Dk1 = 4.20 eliminates even-odd modal skew completely (0.00 ps/in)."),
    ]
    ny_pos = 924
    for dot, col, line in notes:
        txt(d, 1142, ny_pos, dot, FONT_SANS_B, 9.5, col, "lm")
        txt(d, 1158, ny_pos, line, FONT_SANS_R, 9.0, TXT, "lm")
        ny_pos += 31

    out_path = "/tmp/fs2d_vid/ui_6k.png"
    img.save(out_path, optimize=False)
    # Also save 1080p preview for quick visual verification
    prev_path = "/tmp/fs2d_prev/ui_1080p.jpg"
    img.resize((1920, 1080), Image.Resampling.LANCZOS).save(prev_path, quality=92)
    print(f"[render_ui_6k] saved {out_path} ({W}x{H}) & {prev_path}")


if __name__ == "__main__":
    main()
