#!/usr/bin/env python3
"""
Generate 4K high-resolution Gerber PCB UV textures + IC laser-marking textures
for the SMTInsider Cinema-CAD v3 Photoreal Studio Raytracer.
Outputs raw binary buffers in /tmp/pcb_tex/ (and preview PNG for visual QA).
"""

import math
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT_DIR = "/tmp/pcb_tex"
os.makedirs(OUT_DIR, exist_ok=True)

# Board physical footprint: 36.0 mm (X: -18..+18) x 24.0 mm (Z: -12..+12)
# Hero signal via is located at world (0.0, 0.0) -> exact texture center (W/2, H/2)!
TW, TH = 2048, 1365
BX_MIN, BX_MAX = -18.0, 18.0
BZ_MIN, BZ_MAX = -12.0, 12.0

def w2px(x, z):
    u = (x - BX_MIN) / (BX_MAX - BX_MIN)
    v = (z - BZ_MIN) / (BZ_MAX - BZ_MIN)
    return u * TW, v * TH

def mm2px(d):
    return d * (TW / (BX_MAX - BX_MIN))

FONT_INTER_B  = "/tmp/ttf/Inter-Bold.ttf"
FONT_INTER_SB = "/tmp/ttf/Inter-SemiBold.ttf"
FONT_MONO_B   = "/tmp/ttf/JetBrainsMono-Bold.ttf"
FONT_MONO_M   = "/tmp/ttf/JetBrainsMono-Medium.ttf"

def draw_trace_poly(draw_a, draw_h, pts_mm, width_mm, color_mask_trace=(49, 142, 90)):
    pts = [w2px(x, z) for x, z in pts_mm]
    wpx = max(2, int(round(mm2px(width_mm))))
    draw_a.line(pts, fill=color_mask_trace, width=wpx, joint="curve")
    draw_h.line(pts, fill=195, width=wpx, joint="curve")
    r = wpx // 2
    for px, py in pts:
        draw_a.ellipse((px - r, py - r, px + r, py + r), fill=color_mask_trace)
        draw_h.ellipse((px - r, py - r, px + r, py + r), fill=195)

def draw_pad_rect(draw_a, draw_h, draw_m, cx, cz, wx, wz, gold=(224, 182, 74)):
    x0, y0 = w2px(cx - wx / 2, cz - wz / 2)
    x1, y1 = w2px(cx + wx / 2, cz + wz / 2)
    # Slight solder-mask clearance ring around pad (darker FR-4 border)
    pad_m = max(2, int(round(mm2px(0.08))))
    draw_a.rounded_rectangle((x0 - pad_m, y0 - pad_m, x1 + pad_m, y1 + pad_m), radius=4, fill=(24, 78, 48))
    draw_a.rounded_rectangle((x0, y0, x1, y1), radius=3, fill=gold)
    draw_h.rounded_rectangle((x0, y0, x1, y1), radius=3, fill=235)
    draw_m.rounded_rectangle((x0, y0, x1, y1), radius=3, fill=255)

def draw_via(draw_a, draw_h, draw_m, cx, cz, r_pad_mm, r_hole_mm, gold=(228, 186, 76)):
    px, py = w2px(cx, cz)
    rp = mm2px(r_pad_mm)
    rh = mm2px(r_hole_mm)
    rc = rp + mm2px(0.09)
    draw_a.ellipse((px - rc, py - rc, px + rc, py + rc), fill=(22, 76, 46))
    draw_a.ellipse((px - rp, py - rp, px + rp, py + rp), fill=gold)
    draw_h.ellipse((px - rp, py - rp, px + rp, py + rp), fill=240)
    draw_m.ellipse((px - rp, py - rp, px + rp, py + rp), fill=255)
    # Dark drilled center
    draw_a.ellipse((px - rh, py - rh, px + rh, py + rh), fill=(18, 22, 20))
    draw_h.ellipse((px - rh, py - rh, px + rh, py + rh), fill=20)
    draw_m.ellipse((px - rh, py - rh, px + rh, py + rh), fill=0)

def build_pcb_top():
    # Rich satin emerald PCB solder mask base (matching gerber.files's luxury matte-satin green!)
    albedo = Image.new("RGB", (TW, TH), (34, 108, 67))
    height = Image.new("L", (TW, TH), 120)
    metal  = Image.new("L", (TW, TH), 0)

    da = ImageDraw.Draw(albedo)
    dh = ImageDraw.Draw(height)
    dm = ImageDraw.Draw(metal)

    # Subtle GND copper pour region across outer board (slightly brighter green relief)
    p0 = w2px(-16.8, -10.8)
    p1 = w2px( 16.8,  10.8)
    da.rounded_rectangle((p0[0], p0[1], p1[0], p1[1]), radius=42, fill=(38, 118, 73))
    dh.rounded_rectangle((p0[0], p0[1], p1[0], p1[1]), radius=42, fill=136)

    # Keepout channel around high-speed differential bus for crisp contrast!
    k0 = w2px(-13.5, -5.8)
    k1 = w2px( 13.8,  5.6)
    da.rounded_rectangle((k0[0], k0[1], k1[0], k1[1]), radius=28, fill=(31, 98, 61))
    dh.rounded_rectangle((k0[0], k0[1], k1[0], k1[1]), radius=28, fill=116)

    # ------------------------------------------------------------------
    # Routed 45-degree High-Speed Copper Traces under Satin Solder Mask
    # ------------------------------------------------------------------
    # Hero Differential Pair TX0+ (enters Hero Via at (0, 0)!) & TX0- (companion via at (0, -2.0))
    draw_trace_poly(da, dh, [(-7.0, 0.0), (0.0, 0.0)], 0.34)
    draw_trace_poly(da, dh, [(-7.0, -1.2), (-2.6, -1.2), (-1.8, -2.0), (0.0, -2.0)], 0.34)

    # Second Differential Pair TX1+/- with realistic serpentine length-matching meander!
    draw_trace_poly(da, dh, [
        (-7.0, 2.0), (-3.8, 2.0), (-3.4, 2.5), (-2.8, 2.5), (-2.4, 2.0),
        (-1.8, 2.0), (-1.4, 2.5), (-0.8, 2.5), (-0.4, 2.0), (4.8, 2.0), (6.0, 3.2), (10.5, 3.2)
    ], 0.30)
    draw_trace_poly(da, dh, [
        (-7.0, 3.1), (-3.8, 3.1), (-3.4, 3.6), (-2.8, 3.6), (-2.4, 3.1),
        (-1.8, 3.1), (-1.4, 3.6), (-0.8, 3.6), (-0.4, 3.1), (4.5, 3.1), (5.7, 4.3), (10.5, 4.3)
    ], 0.30)

    # Clock Synthesizer U2 (centered at (5.5, -5.8)) routing to U1 & right test header
    draw_trace_poly(da, dh, [(-7.0, -3.4), (-3.0, -3.4), (-1.0, -5.4), (3.4, -5.4)], 0.28)
    draw_trace_poly(da, dh, [(-7.0, -4.3), (-3.4, -4.3), (-1.4, -6.3), (3.4, -6.3)], 0.28)

    # Right-side stripline breakout / test pads & termination resistors
    for i, rz in enumerate([-3.0, -1.0, 1.0, 3.0]):
        draw_trace_poly(da, dh, [(8.0, rz), (11.2, rz), (12.2, rz + (0.4 if i < 2 else -0.4)), (14.2, rz + (0.4 if i < 2 else -0.4))], 0.26)

    # Power & decoupling routes from U1 bottom & left
    for lx in [-13.0, -11.5, -10.0, -8.5]:
        draw_trace_poly(da, dh, [(lx, 4.2), (lx, 7.6)], 0.30)
    for lz in [-3.2, -1.6, 0.0, 1.6, 3.2]:
        draw_trace_poly(da, dh, [(-14.2, lz), (-15.4, lz)], 0.28)

    # ------------------------------------------------------------------
    # Gold ENIG Pads for QFP U1 (-10.6, 0.0), QFN U2 (5.8, -5.8), Caps & Resistors
    # ------------------------------------------------------------------
    # U1 QFP-32 pads (body 6.4 x 6.4 mm centered at (-10.6, 0.0))
    u1x, u1z = -10.6, 0.0
    for i in range(8):
        off = -2.45 + i * 0.70
        draw_pad_rect(da, dh, dm, u1x + 3.65, u1z + off, 0.95, 0.38)  # right pins
        draw_pad_rect(da, dh, dm, u1x - 3.65, u1z + off, 0.95, 0.38)  # left pins
        draw_pad_rect(da, dh, dm, u1x + off, u1z - 3.65, 0.38, 0.95)  # top pins
        draw_pad_rect(da, dh, dm, u1x + off, u1z + 3.65, 0.38, 0.95)  # bot pins

    # U2 SOIC-8 Clock IC (body 3.4 x 3.0 mm centered at (5.8, -5.8))
    u2x, u2z = 5.8, -5.8
    for i in range(4):
        off = -1.05 + i * 0.70
        draw_pad_rect(da, dh, dm, u2x - 2.15, u2z + off, 0.85, 0.38)
        draw_pad_rect(da, dh, dm, u2x + 2.15, u2z + off, 0.85, 0.38)

    # SMD 0603 Capacitors C1..C5 with clean realistic courtyard spacing
    caps = [(-13.2, 6.9), (-10.2, 6.9), (-7.2, 6.9), (2.0, -8.4), (10.6, -5.8)]
    for cx, cz in caps:
        draw_pad_rect(da, dh, dm, cx - 0.72, cz, 0.62, 0.92)
        draw_pad_rect(da, dh, dm, cx + 0.72, cz, 0.62, 0.92)

    # SMD 0603 Resistors R1..R4 on right side
    resistors = [(9.0, -3.0), (9.0, -1.0), (9.0, 1.0), (9.0, 3.0)]
    for rx, rz in resistors:
        draw_pad_rect(da, dh, dm, rx - 0.72, rz, 0.62, 0.90)
        draw_pad_rect(da, dh, dm, rx + 0.72, rz, 0.62, 0.90)

    # Test header gold ENIG pads along far right edge
    for tz in [-4.5, -2.6, -0.7, 1.2, 3.1, 5.0]:
        draw_via(da, dh, dm, 14.4, tz, 0.62, 0.30)

    # ------------------------------------------------------------------
    # HERO SIGNAL VIA at (0, 0) + Companion Pair Via + GND Stitching Fence!
    # ------------------------------------------------------------------
    draw_via(da, dh, dm, 0.0, 0.0, 0.68, 0.30)      # Hero Via TX+
    draw_via(da, dh, dm, 0.0, -2.0, 0.62, 0.28)     # Companion Via TX-
    # Adjacent GND return stitching vias (realistic high-speed SI layout, 0 silkscreen collision!)
    gnd_vias = [
        (-1.6, -1.0), (1.6, -1.0), (-1.6, 1.1), (1.6, 1.1),
        (-3.6, -5.0), (0.8, -5.0), (1.8, 5.4), (-3.5, 5.4),
        (5.4, 1.0), (5.4, -2.0), (12.2, -8.2), (12.4, 8.2),
        (-15.6, -3.4), (-15.6, 5.6), (-6.0, -8.8), (-1.5, 8.8),
    ]
    for vx, vz in gnd_vias:
        draw_via(da, dh, dm, vx, vz, 0.42, 0.18)

    # 4 Corner Mounting Holes (large ENIG gold rings with dark drills, like gerber.files!)
    for mx in (-15.8, 15.8):
        for mz in (-9.8, 9.8):
            draw_via(da, dh, dm, mx, mz, 1.38, 0.78)

    # ------------------------------------------------------------------
    # Crisp White Silkscreen Legends (gerber.files precision!)
    # ------------------------------------------------------------------
    f_lg = ImageFont.truetype(FONT_INTER_B, 56)
    f_md = ImageFont.truetype(FONT_MONO_B, 32)
    f_sm = ImageFont.truetype(FONT_MONO_B, 25)
    silk = (238, 243, 239)

    def put_silk(x, z, text, font=f_sm):
        px, py = w2px(x, z)
        da.text((px, py), text, font=font, fill=silk)
        dh.text((px, py), text, font=font, fill=165)

    # Pin-1 dot near U1
    p1x, p1y = w2px(-14.6, -4.3)
    da.ellipse((p1x - 10, p1y - 10, p1x + 10, p1y + 10), fill=silk)
    put_silk(-15.2, -5.8, "U1", f_md)
    put_silk(4.8, -9.2, "U2", f_md)
    put_silk(-13.7, 8.2, "C1", f_sm)
    put_silk(-10.7, 8.2, "C2", f_sm)
    put_silk(-7.7,  8.2, "C3", f_sm)
    put_silk(1.4,  -10.2, "C4", f_sm)
    put_silk(10.0, -7.7, "C5", f_sm)
    put_silk(10.5, -3.5, "R1", f_sm)
    put_silk(10.5, -1.5, "R2", f_sm)
    put_silk(10.5,  0.5, "R3", f_sm)
    put_silk(10.5,  2.5, "R4", f_sm)
    put_silk(-2.0, -3.6, "TX0-", f_sm)
    put_silk( 1.2, -0.5, "TX0+", f_sm)

    # Crisp board title silkscreen bottom-right (EXACT gerber.files polish!)
    put_silk(2.2, 7.1, "SMTINSIDER", f_lg)
    put_silk(2.3, 8.7, "8L PCIe5 COUPON   REV 2.4", f_sm)

    # Subtle silkscreen corner fiducial marks
    for fx, fz in [(-15.8, -6.8), (15.8, 6.8)]:
        px, py = w2px(fx, fz)
        da.ellipse((px - 11, py - 11, px + 11, py + 11), fill=(228, 186, 76))
        dm.ellipse((px - 11, py - 11, px + 11, py + 11), fill=255)
        da.ellipse((px - 22, py - 22, px + 22, py + 22), outline=silk, width=3)

    # Smooth height map slightly (radius 1.4px) so normal gradients create realistic glossy solder-mask bevels!
    height_s = height.filter(ImageFilter.GaussianBlur(radius=1.4))

    # Save raw binary buffers for zero-overhead C++ loading!
    with open(os.path.join(OUT_DIR, "pcb_top_albedo.rgb"), "wb") as f:
        f.write(albedo.tobytes())
    with open(os.path.join(OUT_DIR, "pcb_top_height.gray"), "wb") as f:
        f.write(height_s.tobytes())
    with open(os.path.join(OUT_DIR, "pcb_top_metal.gray"), "wb") as f:
        f.write(metal.tobytes())
    albedo.resize((1024, 682), Image.LANCZOS).save(os.path.join(OUT_DIR, "preview_pcb_top.jpg"), quality=92)
    print("Saved 4K PCB Gerber maps ->", OUT_DIR)

def build_ic_textures():
    # U1 SerDes ASIC laser-etched matte black package texture (512x512)
    im1 = Image.new("RGB", (512, 512), (24, 27, 28))
    d1 = ImageDraw.Draw(im1)
    # Subtle beveled border inset
    d1.rectangle((14, 14, 498, 498), outline=(36, 40, 42), width=4)
    # Pin-1 dimple top-left
    d1.ellipse((52, 52, 92, 92), fill=(15, 17, 18), outline=(58, 63, 66), width=3)
    f_big = ImageFont.truetype(FONT_INTER_B, 78)
    f_mid = ImageFont.truetype(FONT_MONO_M, 38)
    f_sm  = ImageFont.truetype(FONT_MONO_M, 32)
    col_hi = (205, 212, 208)
    col_lo = (145, 152, 149)
    for txt, y, fnt, col in [
        ("SI3208", 148, f_big, col_hi),
        ("PCIe5 PHY", 252, f_mid, col_lo),
        ("32G SERDES", 312, f_sm, col_lo),
        ("2642 A", 374, f_sm, (118, 125, 122)),
    ]:
        tw = d1.textlength(txt, font=fnt)
        d1.text(((512 - tw) / 2, y), txt, font=fnt, fill=col)
    with open(os.path.join(OUT_DIR, "ic_u1.rgb"), "wb") as f:
        f.write(im1.tobytes())

    # U2 Clock Synth IC (256x256)
    im2 = Image.new("RGB", (256, 256), (25, 28, 30))
    d2 = ImageDraw.Draw(im2)
    d2.ellipse((26, 26, 48, 48), fill=(16, 18, 19), outline=(56, 62, 64), width=2)
    f2a = ImageFont.truetype(FONT_INTER_B, 46)
    f2b = ImageFont.truetype(FONT_MONO_M, 28)
    for txt, y, fnt, col in [("CLK", 72, f2a, col_hi), ("100M", 136, f2b, col_lo)]:
        tw = d2.textlength(txt, font=fnt)
        d2.text(((256 - tw) / 2, y), txt, font=fnt, fill=col)
    with open(os.path.join(OUT_DIR, "ic_u2.rgb"), "wb") as f:
        f.write(im2.tobytes())

    # SMD 0603 Resistor laser markings (256x128) - "49R9"
    imr = Image.new("RGB", (256, 128), (22, 24, 26))
    dr = ImageDraw.Draw(imr)
    fr = ImageFont.truetype(FONT_MONO_B, 68)
    tw = dr.textlength("49R9", font=fr)
    dr.text(((256 - tw) / 2, 26), "49R9", font=fr, fill=(235, 238, 236))
    with open(os.path.join(OUT_DIR, "smd_res.rgb"), "wb") as f:
        f.write(imr.tobytes())
    print("Saved IC & SMD laser textures ->", OUT_DIR)

if __name__ == "__main__":
    build_pcb_top()
    build_ic_textures()
