#!/usr/bin/env python3
"""
Native 1920x1080 @ 30fps ZERO-BLUR Compositor for Explainer #11:
SMTInsider — Fiber Weave Effect & Glass-Style Skew (ext-fiber-weave).
Duration: 146.00 s (4,380 frames).

Strict zero-blur architecture (matching flagship #10 golden standard):
  - All UI crops strictly DOWNSCALE from TRUE 6K (5760x3240) -> 1920x1080 via LANCZOS.
  - Both CRITICAL (1080 1-Ply 0°) and PASS (NE-1078 2-Ply 10°) 6K masters are native 5760x3240.
  - All HUD overlays, live 0°->10° rotation console, animated sweep cursors, and opaque 8-Glass
    IPC-4412C Shoot-Out Matrix are rendered natively at 1920x1080.
  - 3D PBR clips (scene1_3d.mp4, scene4_3d.mp4) decoded natively at 1920x1080 RGB24 via ffmpeg pipe.
  - Single-pass encode H.264 High CRF 16 -preset slow + 192k AAC stereo muxed with master_audio.wav.
"""
import argparse
import math
import os
import subprocess
import sys
import time
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
FPS = 30
TOTAL_SEC = 146.00
TOTAL_FRAMES = int(round(TOTAL_SEC * FPS))  # 4,380
S6K = 3

FFMPEG = "/tmp/c2v-bin/ffmpeg"
TMP = "/tmp/fwe_vid"
OUT_MP4 = "demos/smtinsider_fiber_weave/smtinsider_fiber_weave_explainer.mp4"

FONT_SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_SANS_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_MONO_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
FONT_MONO_R = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

_FC = {}
def fnt(path, sz):
    k = (path, int(round(sz)))
    if k not in _FC:
        _FC[k] = ImageFont.truetype(path, k[1])
    return _FC[k]

# Palette
BG_DARK = (8, 13, 20)
PANEL   = (13, 20, 30)
CARD    = (17, 26, 39)
BORDER  = (42, 60, 82)
CYAN    = (83, 209, 204)
AMBER   = (242, 184, 86)
GREEN   = (52, 211, 153)
RED     = (244, 82, 102)
SKY     = (96, 182, 250)
VIOLET  = (168, 128, 250)
TXT     = (236, 243, 250)
TXT_DIM = (154, 173, 196)

# Shared exact logical coordinates from render_ui_6k.py
WEAVE_MAP_RECT  = (318, 200, 1094, 482)
ANGLE_PLOT_RECT = (318, 542, 694, 756)
RES_PLOT_RECT   = (718, 542, 1094, 756)
VP_RECT         = (1128, 114, 1898, 700)

# Exact calcExtFiberWeave verified sweeps (1080, L=6.0 in, P_pair=10.0 mil, PCIe Gen5 UI=31.25 ps)
ANGLE_SWEEP_1080 = [
    (0.0, 92.65, 296.5, 94.5),
    (0.1, 49.49, 158.4, 90.0),
    (0.2, 32.84, 105.1, 84.8),
    (0.3, 24.53,  78.5, 79.4),
    (0.5, 16.69,  53.4, 67.8),
    (0.75,11.96,  38.3, 50.2),
    (1.0,  9.17,  29.3, 24.8),
    (1.5,  7.41,  23.7,  0.0),
    (2.0,  7.41,  23.7,  0.0),
    (5.0,  7.41,  23.7,  0.0),
    (10.0, 7.41,  23.7,  0.0),
    (15.0, 7.41,  23.7,  0.0),
]

GLASS_MATRIX = [
    # code, class, pitch, s0_1p, s10_1p, s10_2p, cost, g5, p112, note
    ("7628",    "Std Coarse E-Glass", 32.3, 125.23, 10.02, 6.81, "+0%",  "WARN", "FAIL", "Thick heavy core"),
    ("106",     "Std Open Window",    17.9,  94.32,  7.55, 5.13, "+0%",  "WARN", "FAIL", "Huge resin gaps"),
    ("1080",    "Std Open Window",    21.3,  92.65,  7.41, 5.04, "+0%",  "WARN", "FAIL", "Default baseline"),
    ("2116",    "Std Medium Weave",   17.2,  77.83,  6.23, 4.24, "+0%",  "WARN", "FAIL", "Common FR-4 ply"),
    ("3313",    "Spread Flat Glass",  16.1,  24.40,  1.95, 1.33, "+12%", "PASS", "PASS", "Best value Gen5"),
    ("1078",    "Spread Flat Glass",  18.5,  19.36,  1.55, 1.05, "+18%", "PASS", "PASS", "PCIe Gen5/6 go-to"),
    ("1067",    "Ultra-Flat Spread",  14.3,  13.42,  1.07, 0.73, "+22%", "PASS", "PASS", "Fine 14 mil pitch"),
    ("NE-1078", "Low-Dk Spread",      18.5,   7.87,  0.63, 0.43, "+38%", "PASS", "PASS", "112G PAM4 Gold"),
]

# Exact timeline boundaries (matched verbatim to mix_audio.py!)
S1_HOOK_END = 8.00
S1_HERO_END = 11.40
S1_END      = 14.50
S2_END      = 49.50
S3_END      = 84.50
S4_END      = 120.50
S5_END_CARD = 140.00


def clamp(v, lo=0.0, hi=1.0): return max(lo, min(hi, v))
def lerp(a, b, t): return a + (b - a) * t
def smoothstep(e0, e1, x):
    t = clamp((x - e0) / max(1e-6, e1 - e0))
    return t * t * (3.0 - 2.0 * t)
def ease(t):
    t = clamp(t)
    return t * t * (3.0 - 2.0 * t)
def fade_env(t, t0, t1, fin=0.35, fout=0.35):
    if t < t0 or t > t1: return 0.0
    return min(clamp((t - t0) / max(1e-4, fin)), clamp((t1 - t) / max(1e-4, fout)))


def interp_sweep(table, x):
    if x <= table[0][0]: return table[0][1:]
    if x >= table[-1][0]: return table[-1][1:]
    for i in range(len(table) - 1):
        x0, x1 = table[i][0], table[i + 1][0]
        if x0 <= x <= x1:
            u = (x - x0) / max(1e-9, x1 - x0)
            return tuple(lerp(table[i][k], table[i + 1][k], u) for k in range(1, len(table[0])))
    return table[-1][1:]


def crop_6k(master_6k, cx, cy, zoom):
    """Strictly DOWNSCALE from 5760x3240 -> 1920x1080 via LANCZOS (max zoom 2.6x < 3.0x = ZERO BLUR!)."""
    zoom = max(1.0, min(2.65, zoom))
    lw = W / zoom
    lh = H / zoom
    cx = clamp(cx, lw * 0.5, W - lw * 0.5)
    cy = clamp(cy, lh * 0.5, H - lh * 0.5)
    x0 = int(round((cx - lw * 0.5) * S6K))
    y0 = int(round((cy - lh * 0.5) * S6K))
    x1 = int(round((cx + lw * 0.5) * S6K))
    y1 = int(round((cy + lh * 0.5) * S6K))
    x0 = max(0, min(W * S6K - 2, x0))
    y0 = max(0, min(H * S6K - 2, y0))
    x1 = max(x0 + 2, min(W * S6K, x1))
    y1 = max(y0 + 2, min(H * S6K, y1))
    sub = master_6k.crop((x0, y0, x1, y1))
    return sub.resize((W, H), Image.Resampling.LANCZOS), (cx - lw * 0.5, cy - lh * 0.5, zoom)


def ui_to_screen(ux, uy, cam):
    ox, oy, z = cam
    return (ux - ox) * z, (uy - oy) * z


def blend_img(base, top, alpha):
    if alpha <= 0.001: return base
    if alpha >= 0.999: return top
    return Image.blend(base, top, float(alpha))


def darken(img, factor):
    if factor >= 0.999: return img
    arr = np.asarray(img, dtype=np.float32) * float(factor)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")


def rbox(d, x0, y0, x1, y1, r=10, fill=PANEL, outline=BORDER, width=2):
    d.rounded_rectangle((int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))),
                        radius=int(round(r)), fill=fill, outline=outline, width=int(round(width)) if outline else 0)


def txt(d, x, y, s, font_path, sz, fill=TXT, anchor="la"):
    d.text((int(round(x)), int(round(y))), s, font=fnt(font_path, sz), fill=fill, anchor=anchor)


def draw_hud_pill(d, x0, y0, x1, y1, title, line1, accent=CYAN, line2=None, fill=(10, 16, 25)):
    rbox(d, x0, y0, x1, y1, r=11, fill=fill, outline=accent, width=2)
    d.rectangle((int(x0 + 2), int(y0 + 12), int(x0 + 7), int(y1 - 12)), fill=accent)
    txt(d, x0 + 22, y0 + 20, title, FONT_MONO_B, 14, accent, "lm")
    txt(d, x0 + 22, y0 + 48, line1, FONT_SANS_B, 22, TXT, "lm")
    if line2:
        txt(d, x0 + 22, y0 + 76, line2, FONT_MONO_R, 15, TXT_DIM, "lm")


def draw_progress_bar(d, t, scene_label):
    """Subtle broadcast bottom chapter indicator (unobtrusive, 4px accent line)."""
    pct = clamp(t / TOTAL_SEC)
    d.rectangle((0, H - 5, W, H), fill=(18, 28, 42))
    d.rectangle((0, H - 5, int(W * pct), H), fill=CYAN)


class VideoReader:
    def __init__(self, path):
        self.path = path
        self.proc = subprocess.Popen(
            [FFMPEG, "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=W * H * 3 * 2,
        )
        self.last = None

    def next_frame(self):
        n = W * H * 3
        buf = self.proc.stdout.read(n)
        if len(buf) < n:
            if self.last is not None:
                return self.last.copy()
            return Image.new("RGB", (W, H), BG_DARK)
        im = Image.frombytes("RGB", (W, H), buf)
        self.last = im
        return im

    def close(self):
        try:
            self.proc.stdout.close()
            self.proc.wait(timeout=2)
        except Exception:
            self.proc.kill()


def grab_video_frame(path, sec, fallback_jpg=None):
    """Single-frame seek helper for --preview mode."""
    if os.path.exists(path) and os.path.getsize(path) > 50_000:
        cmd = [FFMPEG, "-v", "error", "-ss", f"{max(0.0, sec):.3f}", "-i", path,
               "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        if len(res.stdout) == W * H * 3:
            return Image.frombytes("RGB", (W, H), res.stdout)
    if fallback_jpg and os.path.exists(fallback_jpg):
        return Image.open(fallback_jpg).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    return Image.new("RGB", (W, H), BG_DARK)


# ============================================================================
# SCENE COMPOSITORS
# ============================================================================

def render_scene1(t, ui_crit, f3d):
    """S1 (0.00-14.50s): 3D Hook (0-8.0s) + Cyan Laser Wipe -> Hero Title Card (8.0-11.4s) + Tab Entry (11.4-14.5s)."""
    if t < S1_HOOK_END + 0.55:
        base3d = f3d.copy()
        d3 = ImageDraw.Draw(base3d)
        env = fade_env(t, 0.35, 7.85, 0.55, 0.45)
        if env > 0.01:
            ov = base3d.copy()
            do = ImageDraw.Draw(ov)
            draw_hud_pill(do, 44, 38, 690, 140,
                          "SMTINSIDER · EXTENDED SIGNAL INTEGRITY",
                          "Fiber Weave Effect & Intra-Pair Skew",
                          accent=CYAN,
                          line2="IPC-4412C Periodic Dk(x,z)  ·  32–112 Gbps Channels")
            draw_hud_pill(do, 1320, 38, 1876, 140,
                          "1080 E-GLASS · 1-PLY · θ = 0.0°",
                          "Δt = 92.65 ps  (296.5% Gen5 UI)",
                          accent=RED,
                          line2="Half-Pitch Resonance HIT  ·  DSE Risk 94.5%")
            # Bottom pulse legend bar
            rbox(do, 44, 984, 1135, 1042, r=9, fill=(10, 16, 25), outline=BORDER, width=2)
            for bx, bc, bl in [
                (68,  (42, 218, 232), "D+ Cyan: Glass Spine (Dk 4.47 · Slow)"),
                (435, (245, 168, 42), "D− Amber: Resin Window (Dk 3.73 · Fast)"),
                (835, RED,            "Crimson Bridge: Δt Skew"),
            ]:
                do.rectangle((bx, 1005, bx + 18, 1021), fill=bc)
                txt(do, bx + 28, 1013, bl, FONT_SANS_B, 14, TXT, "lm")
            base3d = blend_img(base3d, ov, env)

    # Build Hero Title Card / Tab Entry frame when t >= S1_HOOK_END - 0.05
    if t >= S1_HOOK_END - 0.05:
        if t < S1_HERO_END:
            bg_ui, _ = crop_6k(ui_crit, 960, 540, lerp(1.08, 1.02, smoothstep(S1_HOOK_END, S1_HERO_END, t)))
            card = darken(bg_ui, 0.24)
            dc = ImageDraw.Draw(card)
            # Crisp centered Hero Title Card
            rbox(dc, 220, 215, 1700, 865, r=18, fill=(10, 16, 26), outline=CYAN, width=3)
            dc.rectangle((223, 218, 1697, 226), fill=CYAN)

            rbox(dc, 690, 268, 1230, 314, r=8, fill=(15, 38, 46), outline=CYAN, width=2)
            txt(dc, 960, 291, "SMTINSIDER · GROUP F · IPC-4412C MODULE #11", FONT_MONO_B, 16, CYAN, "mm")

            txt(dc, 960, 395, "Fiber Weave Effect &", FONT_SANS_B, 64, TXT, "mm")
            txt(dc, 960, 472, "Glass-Style Intra-Pair Skew", FONT_SANS_B, 64, CYAN, "mm")

            # Equation bar
            rbox(dc, 330, 540, 1590, 610, r=10, fill=(14, 23, 35), outline=BORDER, width=2)
            txt(dc, 960, 575,
                "Δt  =  L · (√Dk_high − √Dk_low) / c₀  ·  Sinc(π·L·sinθ / P)  ·  |sin(π·P_pair / P_yarn)|",
                FONT_MONO_B, 19, AMBER, "mm")

            # 3 Proof Chips
            chips = [
                (330,  710, "92.65 ps → 0.43 ps", "215× Intra-Pair Skew Reduction", GREEN),
                (755,  710, "8 IPC-4412C Fabrics", "7628 · 1080 · 3313 · 1078 · NE-1078", SKY),
                (1180, 710, "PCIe Gen5/6 & 112G", "Real-Time UI & DSE Failure Budget", VIOLET),
            ]
            for cx0, cy0, cval, csub, ccol in chips:
                rbox(dc, cx0, cy0 - 52, cx0 + 410, cy0 + 52, r=10, fill=(15, 24, 37), outline=ccol, width=2)
                txt(dc, cx0 + 205, cy0 - 14, cval, FONT_MONO_B, 22, ccol, "mm")
                txt(dc, cx0 + 205, cy0 + 22, csub, FONT_SANS_R, 15, TXT_DIM, "mm")

            # Fade smoothly from Title Card into Tab Entry in last 0.45s of hero
            ui_frame = card
        else:
            # 11.40 - 14.50s: Crisp Tab Entry zoom on active "Fiber Weave & Skew" tab -> pull to overview
            u = smoothstep(S1_HERO_END, S1_END, t)
            cx = lerp(520, 960, ease(u))
            cy = lerp(240, 540, ease(u))
            zm = lerp(2.15, 1.00, ease(u))
            ui_frame, cam = crop_6k(ui_crit, cx, cy, zm)
            du = ImageDraw.Draw(ui_frame)
            tab_env = fade_env(t, S1_HERO_END, S1_END - 0.5, 0.30, 0.55)
            if tab_env > 0.01:
                tx0, ty0 = ui_to_screen(342, 57, cam)
                tx1, ty1 = ui_to_screen(528, 96, cam)
                ov = ui_frame.copy()
                do = ImageDraw.Draw(ov)
                rbox(do, tx0 - 6, ty0 - 6, tx1 + 6, ty1 + 6, r=10, fill=None, outline=CYAN, width=4)
                draw_hud_pill(do, 44, 924, 720, 1026,
                              "ACTIVE WORKSPACE · EXT-FIBER-WEAVE",
                              "IPC-4412C Periodic Dk(x,z) + 3D Pulse Lab",
                              accent=CYAN,
                              line2="Live Glass Fabric · Trace Rotation · Protocol DSE Risk")
                ui_frame = blend_img(ui_frame, ov, tab_env)

        # Signature Cyan Vertical Laser Wipe across 8.00 -> 8.55s
        if t < S1_HOOK_END + 0.55:
            wu = smoothstep(S1_HOOK_END, S1_HOOK_END + 0.55, t)
            cut_x = int(round(wu * W))
            comp = base3d.copy()
            if cut_x > 0:
                comp.paste(ui_frame.crop((0, 0, cut_x, H)), (0, 0))
            dc = ImageDraw.Draw(comp)
            if 4 < cut_x < W - 4:
                for gx, ga in [(-14, (14, 52, 62)), (-6, (36, 130, 145)), (0, (175, 255, 250)),
                               (6, (36, 130, 145)), (14, (14, 52, 62))]:
                    dc.line([(cut_x + gx, 0), (cut_x + gx, H)], fill=ga, width=5 if gx == 0 else 4)
            img = comp
        else:
            img = ui_frame
    else:
        img = base3d

    # Opening fade-in from black (0.0 -> 0.45s)
    if t < 0.45:
        img = darken(img, smoothstep(0.0, 0.45, t))
    draw_progress_bar(ImageDraw.Draw(img), t, "S1")
    return img


def render_scene2(t, ui_crit):
    """S2 (14.50-49.50s): Left Rail Parameters -> 2D Dk(x,z) Resonance Hit -> Live 0°->10° Rotation Console."""
    lt = t - S1_END  # 0.0 -> 35.0s

    if lt < 9.5:
        # Part 2A (0..9.5s): Focus Left Rail (1080 E-Glass, 1-Ply, W=4.5, S=5.5 -> P_pair=10.0 mil, L=6.0 in)
        u = smoothstep(0.0, 2.2, lt)
        cx = lerp(960, 440, u)
        cy = lerp(540, 455, u)
        zm = lerp(1.00, 1.85, u)
        img, cam = crop_6k(ui_crit, cx, cy, zm)
        env = fade_env(lt, 1.4, 9.2, 0.45, 0.45)
        if env > 0.01:
            ov = img.copy()
            do = ImageDraw.Draw(ov)
            # Highlight 1080 pill & derived Pair Pitch box
            bx0, by0 = ui_to_screen(28, 212, cam)
            bx1, by1 = ui_to_screen(158, 246, cam)
            rbox(do, bx0 - 4, by0 - 4, bx1 + 4, by1 + 4, r=8, fill=None, outline=RED, width=4)
            px0, py0 = ui_to_screen(28, 680, cam)
            px1, py1 = ui_to_screen(290, 736, cam)
            rbox(do, px0 - 4, py0 - 4, px1 + 4, py1 + 4, r=9, fill=None, outline=AMBER, width=4)
            draw_hud_pill(do, 1140, 44, 1876, 152,
                          "GEOMETRY RESONANCE TRAP · 1080 E-GLASS",
                          "P_pair = 10.0 mil  ≈  0.47 × P_yarn (21.28 mil)",
                          accent=AMBER,
                          line2="W = 4.5 mil  ·  S = 5.5 mil  ·  L = 6.0 in  ·  PCIe Gen5")
            img = blend_img(img, ov, env)

    elif lt < 22.0:
        # Part 2B (9.5..22.0s): Smooth zoom to KPI Ribbon + 2D Spatial Dk(x,z) Weave Map + animated pulse separation!
        u = smoothstep(9.5, 11.4, lt)
        cx = lerp(440, 706, u)
        cy = lerp(455, 316, u)
        zm = lerp(1.85, 2.02, u)
        img, cam = crop_6k(ui_crit, cx, cy, zm)

        # Animated traveling D+ (slow, glass) & D- (fast, resin) wave markers right on top of the 2D Weave Map!
        env_m = fade_env(lt, 10.8, 21.7, 0.45, 0.45)
        if env_m > 0.01:
            ov = img.copy()
            do = ImageDraw.Draw(ov)
            # Highlight KPI 92.65 ps card
            kx0, ky0 = ui_to_screen(316, 112, cam)
            kx1, ky1 = ui_to_screen(506, 190, cam)
            rbox(do, kx0 - 4, ky0 - 4, kx1 + 4, ky1 + 4, r=10, fill=None, outline=RED, width=4)

            # Live animated D+ vs D- markers racing across WEAVE_MAP_RECT!
            wx0, wy0, wx1, wy1 = WEAVE_MAP_RECT
            phase = ((lt - 10.5) * 0.24) % 1.0
            ux_dm = lerp(wx0 + 115, wx1 - 150, phase)
            ux_dp = ux_dm - 125.0  # lagging behind on slow E-glass!
            uy_dp = wy0 + (wy1 - wy0) * 0.50
            uy_dm = wy0 + (wy1 - wy0) * (0.50 + 10.0 / 38.0)

            s_dm_x, s_dm_y = ui_to_screen(ux_dm, uy_dm, cam)
            s_dp_x, s_dp_y = ui_to_screen(max(wx0 + 60, ux_dp), uy_dp, cam)
            # Glowing crimson Δt caliper connecting lagging D+ to racing D-
            if ux_dp > wx0 + 62:
                do.line([(s_dp_x, s_dp_y), (s_dm_x, s_dp_y)], fill=RED, width=6)
                do.line([(s_dm_x, s_dp_y), (s_dm_x, s_dm_y)], fill=RED, width=4)
                rbox(do, (s_dp_x + s_dm_x) * 0.5 - 82, s_dp_y - 46,
                     (s_dp_x + s_dm_x) * 0.5 + 82, s_dp_y - 12, r=6, fill=(44, 12, 20), outline=RED, width=2)
                txt(do, (s_dp_x + s_dm_x) * 0.5, s_dp_y - 29, "Δt = 92.65 ps", FONT_MONO_B, 17, (255, 208, 214), "mm")

            # Glowing wave crest circles
            do.ellipse((s_dp_x - 14, s_dp_y - 14, s_dp_x + 14, s_dp_y + 14), fill=(36, 226, 240), outline=TXT, width=3)
            do.ellipse((s_dm_x - 14, s_dm_y - 14, s_dm_x + 14, s_dm_y + 14), fill=(250, 172, 42), outline=TXT, width=3)

            draw_hud_pill(do, 44, 922, 910, 1028,
                          "HALF-PITCH RESONANCE  ·  ΔDk = 0.737  (15.44 ps/in)",
                          "92.65 ps Worst-Case  =  296.5% PCIe Gen5 UI",
                          accent=RED,
                          line2="D+ Slow Glass (Dk 4.47) vs D− Fast Resin (Dk 3.73)  ·  94.5% DSE Risk")
            img = blend_img(img, ov, env_m)

    else:
        # Part 2C (22.0..35.0s): Live Interactive 0° -> 10° Trace Rotation Telemetry Console!
        u = smoothstep(22.0, 23.6, lt)
        cx = lerp(706, 960, u)
        cy = lerp(316, 540, u)
        zm = lerp(2.02, 1.12, u)
        img, _ = crop_6k(ui_crit, cx, cy, zm)
        img = darken(img, lerp(1.0, 0.34, smoothstep(22.2, 23.2, lt)))

        env_r = fade_env(lt, 22.4, 34.7, 0.40, 0.35)
        if env_r > 0.01:
            ov = img.copy()
            do = ImageDraw.Draw(ov)

            # Live smooth sweep 0.0° -> 10.0° from lt=23.6 to lt=31.0 (nonlinear easing so 0->2° drop is dramatic!)
            su = smoothstep(23.6, 30.8, lt)
            ang = 10.0 * (su ** 1.45)
            skew_ps, ui_pct, dse_pct = interp_sweep(ANGLE_SWEEP_1080, ang)
            st_col = RED if skew_ps > 8.0 else (AMBER if skew_ps > 4.0 else GREEN)
            st_txt = "CRITICAL  (> 8.0 ps Max)" if skew_ps > 8.0 else ("WARN  (> 4.0 ps Target)" if skew_ps > 4.0 else "PASS")

            # Centered Sleek Opaque Rotation Console (1440x680)
            x0, y0, x1, y1 = 240, 185, 1680, 895
            rbox(do, x0, y0, x1, y1, r=16, fill=(10, 16, 26), outline=CYAN, width=3)
            do.rectangle((x0 + 3, y0 + 3, x1 - 3, y0 + 10), fill=CYAN)

            txt(do, x0 + 38, y0 + 48, "LIVE INTERACTIVE TRACE ROTATION  ·  1080 E-GLASS · 1-PLY · L = 6.0 in",
                FONT_MONO_B, 17, CYAN, "lm")
            rbox(do, x1 - 360, y0 + 26, x1 - 32, y0 + 70, r=8,
                 fill=(44, 14, 22) if skew_ps > 8.0 else (40, 28, 10), outline=st_col, width=2)
            txt(do, x1 - 196, y0 + 48, st_txt, FONT_MONO_B, 16, st_col, "mm")

            # Left Half: Animated Top-Down Woven Fabric + Rotating D+/D- Traces!
            mx0, my0, mx1, my1 = x0 + 38, y0 + 96, x0 + 730, y0 + 505
            rbox(do, mx0, my0, mx1, my1, r=10, fill=(10, 44, 38), outline=BORDER, width=2)
            # Woven grid bands
            for gx in range(mx0 + 36, mx1 - 20, 68):
                do.rectangle((gx - 14, my0 + 6, gx + 14, my1 - 6), fill=(36, 76, 134))
            for gy in range(my0 + 36, my1 - 20, 68):
                do.rectangle((mx0 + 6, gy - 14, mx1 - 6, gy + 14), fill=(52, 102, 172))
            # Rotated D+ (cyan) & D- (amber) pair across center of weave
            mcx, mcy = (mx0 + mx1) * 0.5, (my0 + my1) * 0.5
            rad = math.radians(ang)
            ca, sa = math.cos(rad), math.sin(rad)
            for z_px, col_f, col_e, lbl in [(-18, (28, 200, 218), (175, 248, 255), "D+"),
                                            ( 18, (242, 158, 36), (255, 232, 170), "D−")]:
                pts = []
                for s_p, n_p in [(-310, z_px - 9), (310, z_px - 9), (310, z_px + 9), (-310, z_px + 9)]:
                    px = clamp(mcx + s_p * ca - n_p * sa, mx0 + 8, mx1 - 8)
                    py = clamp(mcy + s_p * sa + n_p * ca, my0 + 8, my1 - 8)
                    pts.append((px, py))
                do.polygon(pts, fill=col_f, outline=col_e)
                do.line(pts + [pts[0]], fill=col_e, width=2)
            # Angle arc badge (generous horizontal padding!)
            rbox(do, mx0 + 18, my0 + 16, mx0 + 276, my0 + 58, r=7, fill=(9, 15, 24), outline=CYAN, width=2)
            txt(do, mx0 + 147, my0 + 37, f"Route Angle θ = {ang:4.1f}°", FONT_MONO_B, 18, CYAN, "mm")
            rbox(do, mx0 + 18, my1 - 54, mx1 - 18, my1 - 14, r=7, fill=(9, 15, 24), outline=BORDER, width=1)
            txt(do, (mx0 + mx1) * 0.5, my1 - 34,
                "Diagonal routing forces D+ & D− to cross identical glass/resin ratios"
                if ang > 1.2 else "θ = 0° locks D+ permanently on E-glass & D− over resin!",
                FONT_SANS_B, 14, TXT if ang > 1.2 else (255, 190, 198), "mm")

            # Right Half: Big Live Telemetry Readouts + Angle Slider + Zig-Zag Geometry Advisor
            rx0, rx1 = x0 + 762, x1 - 36
            rbox(do, rx0, my0, rx1, my0 + 150, r=12, fill=(14, 22, 34), outline=st_col, width=3)
            txt(do, rx0 + 26, my0 + 30, "WORST-CASE INTRA-PAIR SKEW (6.0 in)", FONT_MONO_B, 14, TXT_DIM, "lm")
            txt(do, rx0 + 26, my0 + 92, f"{skew_ps:5.2f} ps", FONT_MONO_B, 56, st_col, "lm")
            txt(do, rx1 - 24, my0 + 74, f"{ui_pct:5.1f}% UI", FONT_MONO_B, 26, TXT, "rm")
            txt(do, rx1 - 24, my0 + 114, f"DSE Risk: {dse_pct:4.1f}%", FONT_MONO_B, 18, st_col, "rm")

            # 3 Compact Metric Cards
            mcards = [
                ("REDUCTION",   f"{92.65 / max(0.4, skew_ps):4.1f}×", "vs 0° Baseline", CYAN),
                ("±10° ZIG-ZAG","3.1 mm",                            "Min Leg Length", SKY),
                ("GEN5 TARGET", "≤ 4.0 ps",                          "Max ≤ 8.0 ps",   AMBER),
            ]
            cw = (rx1 - rx0 - 24) / 3.0
            for ci, (ct, cv, cs, cc) in enumerate(mcards):
                cx0 = rx0 + ci * (cw + 12)
                rbox(do, cx0, my0 + 170, cx0 + cw, my0 + 286, r=10, fill=CARD, outline=BORDER, width=2)
                txt(do, cx0 + 16, my0 + 194, ct, FONT_MONO_B, 13, TXT_DIM, "lm")
                txt(do, cx0 + 16, my0 + 232, cv, FONT_MONO_B, 26, cc, "lm")
                txt(do, cx0 + 16, my0 + 264, cs, FONT_SANS_R, 13, TXT_DIM, "lm")

            # Animated θ Slider Bar
            rbox(do, rx0, my0 + 306, rx1, my1, r=10, fill=CARD, outline=BORDER, width=2)
            txt(do, rx0 + 22, my0 + 334, "TRACE ROTATION ANGLE  θ", FONT_MONO_B, 14, TXT_DIM, "lm")
            txt(do, rx1 - 22, my0 + 334, f"{ang:4.1f}°  /  10.0°", FONT_MONO_B, 18, CYAN, "rm")
            sx0, sx1, sy = rx0 + 22, rx1 - 22, my0 + 372
            rbox(do, sx0, sy - 7, sx1, sy + 7, r=7, fill=(24, 36, 52), outline=None)
            fw = max(14, (sx1 - sx0) * (ang / 10.0))
            rbox(do, sx0, sy - 7, sx0 + fw, sy + 7, r=7, fill=CYAN, outline=None)
            do.ellipse((sx0 + fw - 13, sy - 13, sx0 + fw + 13, sy + 13), fill=TXT, outline=CYAN, width=4)

            # Bottom Key Takeaway Strip
            rbox(do, x0 + 38, my1 + 24, x1 - 36, y1 - 28, r=10, fill=(32, 22, 10), outline=AMBER, width=2)
            txt(do, (x0 + x1) * 0.5, (my1 + 24 + y1 - 28) * 0.5,
                "10° rotation slashes 1080 skew 12.5× (92.65 → 7.41 ps), yet STILL exceeds PCIe Gen5's 4.0 ps target!",
                FONT_SANS_B, 21, AMBER, "mm")

            img = blend_img(img, ov, env_r)

    draw_progress_bar(ImageDraw.Draw(img), t, "S2")
    return img


def render_scene3(t, ui_crit):
    """S3 (49.50-84.50s): Dual Analytical Sweep Cursors (0-15.5s) -> Opaque 8-Glass IPC-4412C Shoot-Out Matrix (15.5-35.0s)."""
    lt = t - S2_END  # 0.0 -> 35.0s

    if lt < 15.8:
        # Part 3A: Zoom sharply into Dual Sensitivity & Resonance Sweeps!
        u = smoothstep(0.0, 1.8, lt)
        cx = lerp(960, 706, u)
        cy = lerp(540, 646, u)
        zm = lerp(1.05, 2.22, u)
        img, cam = crop_6k(ui_crit, cx, cy, zm)
        ov = img.copy()
        do = ImageDraw.Draw(ov)

        if lt < 8.4:
            # Sweep Left Chart: Skew vs Route Angle θ (0° -> 12°)
            su = smoothstep(1.2, 7.2, lt)
            ang = 12.0 * (su ** 1.35)
            sk, _, _ = interp_sweep(ANGLE_SWEEP_1080, ang)
            ax0, ay0, ax1, ay1 = ANGLE_PLOT_RECT
            px0, py0, px1, py1 = ax0 + 44, ay0 + 28, ax1 - 16, ay1 - 30
            ux = px0 + (ang / 15.0) * (px1 - px0)
            uy = py1 - (min(100.0, sk) / 100.0) * (py1 - py0)
            sx, sy = ui_to_screen(ux, uy, cam)
            _, sy_bot = ui_to_screen(ux, py1, cam)
            _, sy_top = ui_to_screen(ux, py0, cam)
            do.line([(sx, sy_top), (sx, sy_bot)], fill=CYAN, width=3)
            c_dot = RED if sk > 8.0 else AMBER
            do.ellipse((sx - 11, sy - 11, sx + 11, sy + 11), fill=c_dot, outline=TXT, width=3)
            bx = sx + 18 if ang < 7.5 else sx - 230
            rbox(do, bx, sy - 34, bx + 212, sy + 30, r=8, fill=(10, 18, 28), outline=c_dot, width=2)
            txt(do, bx + 106, sy - 12, f"θ = {ang:4.1f}°  (1080)", FONT_MONO_B, 16, TXT, "mm")
            txt(do, bx + 106, sy + 12, f"Skew = {sk:5.2f} ps", FONT_MONO_B, 17, c_dot, "mm")

            draw_hud_pill(do, 44, 922, 920, 1028,
                          "SWEEP 1/2 · SKEW vs TRACE ROTATION ANGLE θ",
                          "Plummets Past 1.5°, Then Hits 7.41 ps Floor",
                          accent=AMBER,
                          line2="1080 E-Glass Residual Contrast Demands Fabric Upgrade for ≤ 4 ps")
        else:
            # Sweep Right Chart: Half-Pitch Resonance |sin(π · P_pair / P_yarn)|
            su = smoothstep(8.6, 14.5, lt)
            rv = lerp(0.08, 1.00, su)
            # Pause briefly near 0.470 HIT!
            if 0.35 < su < 0.65:
                rv = lerp(0.42, 0.50, (su - 0.35) / 0.30)
            cv = abs(math.sin(math.pi * rv))
            rx0, ry0, rx1, ry1 = RES_PLOT_RECT
            px0, py0, px1, py1 = rx0 + 44, ry0 + 28, rx1 - 16, ry1 - 30
            ux = px0 + (rv / 1.5) * (px1 - px0)
            uy = py1 - cv * (py1 - py0)
            sx, sy = ui_to_screen(ux, uy, cam)
            _, sy_bot = ui_to_screen(ux, py1, cam)
            _, sy_top = ui_to_screen(ux, py0, cam)
            do.line([(sx, sy_top), (sx, sy_bot)], fill=CYAN, width=3)
            c_dot = RED if cv > 0.85 else (GREEN if cv < 0.25 else AMBER)
            do.ellipse((sx - 11, sy - 11, sx + 11, sy + 11), fill=c_dot, outline=TXT, width=3)
            bx = (sx + 20) if rv < 0.78 else (sx - 242)
            by = (sy + 54) if sy < 520 else (sy - 54)
            by = max(130, min(770, by))
            rbox(do, bx, by - 34, bx + 224, by + 32, r=8, fill=(10, 18, 28), outline=c_dot, width=2)
            txt(do, bx + 112, by - 12, f"P_pair / P_yarn = {rv:.2f}", FONT_MONO_B, 15, TXT, "mm")
            txt(do, bx + 112, by + 13, f"|sin(π·r)| = {cv:.3f}", FONT_MONO_B, 17, c_dot, "mm")

            draw_hud_pill(do, 44, 922, 960, 1028,
                          "SWEEP 2/2 · HALF-PITCH RESONANCE COUPLING",
                          "Peaks at r = 0.50 (1080 Hits 0.470 = 0.996×)",
                          accent=RED,
                          line2="Nulls Occur at Integer Multiples r = 1.0  (Both Traces Track Identical Phase)")

        img = blend_img(img, ov, fade_env(lt, 0.8, 15.6, 0.35, 0.35))

    else:
        # Part 3B (15.8..35.0s): Full-Screen Opaque Matte 8-Glass IPC-4412C Shoot-Out Matrix!
        bg_ui, _ = crop_6k(ui_crit, 960, 540, 1.0)
        img = darken(bg_ui, 0.16)
        env = fade_env(lt, 15.8, 34.8, 0.45, 0.40)
        ov = img.copy()
        do = ImageDraw.Draw(ov)

        mx0, my0, mx1, my1 = 92, 62, 1828, 1018
        rbox(do, mx0, my0, mx1, my1, r=18, fill=(10, 16, 26), outline=CYAN, width=3)
        do.rectangle((mx0 + 3, my0 + 3, mx1 - 3, my0 + 10), fill=CYAN)

        txt(do, mx0 + 38, my0 + 48, "IPC-4412C 8-GLASS FABRIC SHOOT-OUT  ·  EXACT ENGINE BENCHMARK",
            FONT_MONO_B, 19, CYAN, "lm")
        txt(do, mx1 - 38, my0 + 48, "L = 6.0 in  ·  P_pair = 10.0 mil  ·  PCIe Gen5 vs 112G PAM4",
            FONT_MONO_R, 16, TXT_DIM, "rm")

        # Column Headers
        hy = my0 + 98
        do.rectangle((mx0 + 28, hy - 20, mx1 - 28, hy + 20), fill=(18, 29, 44))
        hdrs = [
            (mx0 + 50,  "STYLE", "lm"),
            (mx0 + 190, "FABRIC ARCHITECTURE", "lm"),
            (mx0 + 492, "YARN PITCH", "rm"),
            (mx0 + 615, "0° 1-PLY", "rm"),
            (mx0 + 742, "10° 1-PLY", "rm"),
            (mx0 + 872, "10° 2-PLY", "rm"),
            (mx0 + 912, "SKEW MAGNITUDE (LOG BAR: 0° vs 10° 2-PLY)", "lm"),
            (mx0 + 1425,"COST", "rm"),
            (mx0 + 1530,"PCIE G5", "mm"),
            (mx0 + 1648,"112G PAM4", "mm"),
        ]
        for hx, hl, ha in hdrs:
            txt(do, hx, hy, hl, FONT_MONO_B, 14, TXT_DIM, ha)

        # Staggered row reveal + spotlight highlight sweeping from 7628 -> 3313/1078 -> NE-1078!
        spot_ne = smoothstep(26.5, 28.0, lt)
        ry = hy + 34
        for idx, row in enumerate(GLASS_MATRIX):
            code, wcls, pit, s0, s10, s10_2, cost, g5, p112, note = row
            rev = smoothstep(16.2 + idx * 0.55, 16.9 + idx * 0.55, lt)
            if rev <= 0.01:
                ry += 92
                continue
            is_ne = (code == "NE-1078")
            is_spread = idx >= 4
            row_bg = (12, 42, 32) if (is_ne and spot_ne > 0.3) else ((14, 22, 34) if idx % 2 == 0 else (18, 28, 42))
            row_bd = GREEN if (is_ne and spot_ne > 0.3) else ((48, 84, 108) if is_spread else (30, 44, 62))
            rbox(do, mx0 + 28, ry, mx1 - 28, ry + 80, r=10, fill=row_bg, outline=row_bd,
                 width=3 if (is_ne and spot_ne > 0.3) else 1)

            txt(do, mx0 + 50, ry + 28, code, FONT_MONO_B, 22, GREEN if is_ne else (CYAN if is_spread else TXT), "lm")
            txt(do, mx0 + 50, ry + 56, note, FONT_SANS_R, 13, TXT_DIM, "lm")
            txt(do, mx0 + 190, ry + 40, wcls, FONT_SANS_B, 17, TXT if is_spread else TXT_DIM, "lm")
            txt(do, mx0 + 492, ry + 40, f"{pit:.1f} mil", FONT_MONO_R, 16, TXT_DIM, "rm")
            txt(do, mx0 + 615, ry + 40, f"{s0:6.2f} ps", FONT_MONO_B, 18, RED if s0 > 25 else AMBER, "rm")
            txt(do, mx0 + 742, ry + 40, f"{s10:5.2f} ps", FONT_MONO_B, 18, GREEN if s10 <= 4.0 else AMBER, "rm")
            txt(do, mx0 + 872, ry + 40, f"{s10_2:5.2f} ps", FONT_MONO_B, 20, GREEN if s10_2 <= 2.0 else AMBER, "rm")

            # Dual log-scaled horizontal bars (top: 0° 1-ply, bottom: 10° 2-ply)
            bx0, bmax = mx0 + 912, 418.0
            def log_w(val):
                # Map 0.3 ps .. 140 ps cleanly into 14 .. 418 px
                return max(14.0, bmax * clamp((math.log10(max(0.3, val)) - math.log10(0.3)) / (math.log10(140.0) - math.log10(0.3))))
            w0 = log_w(s0) * rev
            w2 = log_w(s10_2) * rev
            rbox(do, bx0, ry + 16, bx0 + w0, ry + 36, r=4, fill=(196, 56, 76) if s0 > 25 else (208, 148, 52), outline=None)
            rbox(do, bx0, ry + 44, bx0 + w2, ry + 64, r=4, fill=GREEN if s10_2 <= 2.0 else AMBER, outline=None)
            txt(do, bx0 + w2 + 10, ry + 54, f"{s10_2:.2f} ps", FONT_MONO_B, 14, GREEN if s10_2 <= 2.0 else AMBER, "lm")

            txt(do, mx0 + 1425, ry + 40, cost, FONT_MONO_B, 16, TXT_DIM, "rm")
            for bxp, bst in [(mx0 + 1530, g5), (mx0 + 1648, p112)]:
                bc = GREEN if bst == "PASS" else (AMBER if bst == "WARN" else RED)
                bbg = (10, 38, 26) if bst == "PASS" else ((42, 30, 10) if bst == "WARN" else (46, 14, 22))
                rbox(do, bxp - 46, ry + 22, bxp + 46, ry + 58, r=7, fill=bbg, outline=bc, width=2)
                txt(do, bxp, ry + 40, bst, FONT_MONO_B, 15, bc, "mm")
            ry += 92

        # Bottom Emerald Summary Strip when NE-1078 spotlights
        if spot_ne > 0.05:
            rbox(do, mx0 + 28, my1 - 68, mx1 - 28, my1 - 18, r=10, fill=(10, 38, 26), outline=GREEN, width=2)
            txt(do, (mx0 + mx1) * 0.5, my1 - 43,
                "112G PAM4 WINNER:  2-Ply Low-Dk Spread NE-1078 @ 10°  →  0.43 ps  (2.3% UI · 0.0% DSE · 215× Lower Than 1080 @ 0°)",
                FONT_SANS_B, 20, GREEN, "mm")

        img = blend_img(img, ov, env)

    draw_progress_bar(ImageDraw.Draw(img), t, "S3")
    return img


def render_scene4(t, f3d):
    """S4 (84.50-120.50s, 36.0s): Full-Screen Native 1080p 3D PBR Fiber Weave Lab (3 Acts!)."""
    lt = t - S3_END  # 0.0 -> 36.0s
    img = f3d.copy()
    ov = img.copy()
    do = ImageDraw.Draw(ov)

    if lt < 12.0:
        # Act 1: 1080 E-Glass 1-Ply @ 0° (92.65 ps CRITICAL)
        env = fade_env(lt, 0.25, 11.75, 0.45, 0.40)
        draw_hud_pill(do, 44, 38, 720, 142,
                      "3D FIBER WEAVE LAB  ·  ACT 1 OF 3",
                      "1080 E-Glass  ·  1-Ply  ·  Route θ = 0.0°",
                      accent=RED,
                      line2="Open Resin Windows Lock D+ on Glass & D− Over Resin")
        draw_hud_pill(do, 1295, 38, 1876, 142,
                      "LIVE PHASE-SKEW TELEMETRY (L = 6.0 in)",
                      "Δt = 92.65 ps   ·   296.5% Gen5 UI",
                      accent=RED,
                      line2="DSE Failure Risk: 94.5%   ·   STATUS: CRITICAL")
        rbox(do, 44, 984, 1140, 1042, r=9, fill=(10, 16, 25), outline=BORDER, width=2)
        for bx, bc, bl in [
            (68,  (42, 218, 232), "D+ Cyan Wave (Slow Glass · Dk 4.47)"),
            (435, (245, 168, 42), "D− Amber Wave (Fast Resin · Dk 3.73)"),
            (808, RED,            "Crimson Bridge = 92.65 ps Lag"),
        ]:
            do.rectangle((bx, 1005, bx + 18, 1021), fill=bc)
            txt(do, bx + 28, 1013, bl, FONT_SANS_B, 14, TXT, "lm")

    elif lt < 24.0:
        # Act 2: Live 3D Trace Rotation 0° -> 10° (synced verbatim to render_3d.cpp kRot!)
        u = (lt - 12.0) / 12.0
        k_rot = smoothstep(0.12, 0.65, u)
        ang = 10.0 * k_rot
        sk, ui_p, dse_p = interp_sweep(ANGLE_SWEEP_1080, ang)
        ac = RED if sk > 8.0 else AMBER
        env = fade_env(lt, 12.25, 23.75, 0.40, 0.40)

        draw_hud_pill(do, 44, 38, 720, 142,
                      "3D FIBER WEAVE LAB  ·  ACT 2 OF 3",
                      f"Live Trace Rotation  ·  θ = {ang:4.1f}°",
                      accent=AMBER,
                      line2="Diagonal Routing Averages Warp & Weft Every 3.1 mm")
        draw_hud_pill(do, 1295, 38, 1876, 142,
                      "COLLAPSING INTRA-PAIR SKEW (1080 1-PLY)",
                      f"Δt = {sk:5.2f} ps   ·   {ui_p:5.1f}% Gen5 UI",
                      accent=ac,
                      line2=f"DSE Risk: {dse_p:4.1f}%  ·  {'CRITICAL' if sk > 8.0 else 'WARN (> 4 ps Tgt)'}")
        rbox(do, 44, 984, 1040, 1042, r=9, fill=(10, 16, 25), outline=AMBER, width=2)
        txt(do, 70, 1013,
            "10° rotation slashes skew 12.5× (92.65 → 7.41 ps), collapsing the crimson bridge into a small amber sliver",
            FONT_SANS_B, 15, TXT, "lm")

    else:
        # Act 3: Sweeping Split-Compare Morph -> 2-Ply Spread Low-Dk NE-1078 @ 10° (0.43 ps PASS!)
        u = (lt - 24.0) / 12.0
        env = fade_env(lt, 24.25, 35.80, 0.40, 0.45)
        is_split = (u < 0.50)

        draw_hud_pill(do, 44, 38, 760, 142,
                      "3D FIBER WEAVE LAB  ·  ACT 3 OF 3",
                      "Split Morph: 1080 → 2-Ply Spread NE-1078" if is_split else "2-Ply Staggered Low-Dk NE-1078 @ 10°",
                      accent=GREEN,
                      line2="Flattened Spread Glass Ribbons Eliminate Open Resin Windows")
        draw_hud_pill(do, 1280, 38, 1876, 142,
                      "112G PAM4 VERIFIED TELEMETRY (L = 6.0 in)",
                      "Δt = 0.43 ps   ·   2.3% 112G UI",
                      accent=GREEN,
                      line2="DSE Failure Risk: 0.0%   ·   STATUS: VERIFIED PASS")

        if is_split:
            rbox(do, 44, 984, 620, 1042, r=9, fill=(34, 12, 18), outline=RED, width=2)
            txt(do, 332, 1013, "LEFT: 1-Ply Std 1080 (ΔDk 0.737 · Large Gaps)", FONT_MONO_B, 15, (255, 198, 206), "mm")
            rbox(do, 1240, 984, 1876, 1042, r=9, fill=(10, 34, 24), outline=GREEN, width=2)
            txt(do, 1558, 1013, "RIGHT: 2-Ply Spread NE-1078 (ΔDk 0.07 · 0.43 ps)", FONT_MONO_B, 15, GREEN, "mm")
        else:
            rbox(do, 44, 984, 1140, 1042, r=9, fill=(10, 32, 24), outline=GREEN, width=2)
            txt(do, 70, 1013,
                "D+ Cyan & D− Amber Wavefronts Lock Dead-Even  ·  215× Skew Reduction  ·  PCIe Gen5/Gen6 & 112G PAM4 PASS",
                FONT_SANS_B, 15, (165, 248, 214), "lm")

    img = blend_img(img, ov, env)
    draw_progress_bar(ImageDraw.Draw(img), t, "S4")
    return img


def render_scene5(t, ui_pass):
    """S5 (120.50-146.00s): Verified 6K PASS Dashboard + Mitigation Playbook + Full Pullback + Broadcast End Card."""
    lt = t - S4_END  # 0.0 -> 25.5s

    if t < S5_END_CARD + 0.65:
        if lt < 5.5:
            # 5A: Crisp zoom on Emerald PASS KPIs + 2D Uniform NE-1078 Weave Map
            u = smoothstep(0.0, 1.4, lt)
            cx = lerp(960, 710, u)
            cy = lerp(540, 305, u)
            zm = lerp(1.02, 1.98, u)
            ui_img, cam = crop_6k(ui_pass, cx, cy, zm)
            env = fade_env(lt, 0.5, 5.3, 0.40, 0.40)
            if env > 0.01:
                ov = ui_img.copy()
                do = ImageDraw.Draw(ov)
                kx0, ky0 = ui_to_screen(316, 112, cam)
                kx1, ky1 = ui_to_screen(1096, 190, cam)
                rbox(do, kx0 - 5, ky0 - 5, kx1 + 5, ky1 + 5, r=12, fill=None, outline=GREEN, width=4)
                draw_hud_pill(do, 44, 922, 920, 1028,
                              "VERIFIED 112G PAM4 PASS  ·  2-PLY NE-1078 @ 10°",
                              "0.43 ps Worst-Case  ·  2.3% UI  ·  0.0% DSE Risk",
                              accent=GREEN,
                              line2="215× Lower Skew Than Single-Ply 1080 @ 0° (92.65 ps → 0.43 ps)")
                ui_img = blend_img(ui_img, ov, env)

        elif lt < 11.8:
            # 5B: Smooth pan to Bottom-Right Propagation Breakdown & 4-Step IPC-4412C Mitigation Playbook!
            u = smoothstep(5.5, 7.2, lt)
            cx = lerp(710, 1515, u)
            cy = lerp(305, 886, u)
            zm = lerp(1.98, 2.08, u)
            ui_img, cam = crop_6k(ui_pass, cx, cy, zm)
            env = fade_env(lt, 6.4, 11.6, 0.40, 0.40)
            if env > 0.01:
                ov = ui_img.copy()
                do = ImageDraw.Draw(ov)
                px0, py0 = ui_to_screen(1518, 714, cam)
                px1, py1 = ui_to_screen(1900, 1058, cam)
                rbox(do, px0 - 5, py0 - 5, px1 + 5, py1 + 5, r=12, fill=None, outline=GREEN, width=4)
                draw_hud_pill(do, 44, 40, 880, 146,
                              "4-STEP FIBER WEAVE MITIGATION PLAYBOOK",
                              "Rotate ≥ 10°  ·  Spread Glass  ·  Stagger Plies  ·  Low-Dk",
                              accent=CYAN,
                              line2="±10° Zig-Zag Leg = 3.1 mm  ·  Scd21 Mode Conversion < −38 dB")
                ui_img = blend_img(ui_img, ov, env)

        else:
            # 5C: Cinematic pullback to full 1920x1080 verified workspace
            u = smoothstep(11.8, 14.5, lt)
            cx = lerp(1515, 960, u)
            cy = lerp(886, 540, u)
            zm = lerp(2.08, 1.00, u)
            ui_img, _ = crop_6k(ui_pass, cx, cy, zm)
            env = fade_env(lt, 13.8, 19.3, 0.45, 0.45)
            if env > 0.01:
                ov = ui_img.copy()
                do = ImageDraw.Draw(ov)
                rbox(do, 460, 964, 1460, 1034, r=12, fill=(10, 30, 22), outline=GREEN, width=2)
                txt(do, 960, 999,
                    "PCIe Gen5 PASS  ·  PCIe Gen6 PASS  ·  112G PAM4 PASS  ·  Simulated First in SMTInsider",
                    FONT_SANS_B, 20, GREEN, "mm")
                ui_img = blend_img(ui_img, ov, env)

    # Broadcast End Card (140.00 - 146.00s)
    if t >= S5_END_CARD:
        ec_bg, _ = crop_6k(ui_pass, 960, 540, 1.0)
        ec = darken(ec_bg, 0.14)
        de = ImageDraw.Draw(ec)

        rbox(de, 210, 185, 1710, 895, r=20, fill=(10, 16, 26), outline=CYAN, width=3)
        de.rectangle((213, 188, 1707, 197), fill=CYAN)

        rbox(de, 680, 240, 1240, 288, r=9, fill=(12, 38, 34), outline=GREEN, width=2)
        txt(de, 960, 264, "SMTINSIDER  ·  PCB ENGINEERING TOOLKIT 3D", FONT_MONO_B, 17, GREEN, "mm")

        txt(de, 960, 368, "Fiber Weave Effect & Glass-Style Skew", FONT_SANS_B, 56, TXT, "mm")
        txt(de, 960, 434, "Simulate IPC-4412C Skew Before Tape-Out", FONT_SANS_R, 28, CYAN, "mm")

        # 3 Summary Stat Pillars
        pillars = [
            (295,  "92.65 → 0.43 ps", "215× Skew Reduction",        GREEN),
            (750,  "8 IPC-4412C",     "7628 to NE-1078 Verified",   SKY),
            (1205, "31 Modules",      "Unified 3D PCB Suite",       AMBER),
        ]
        for px0, pv, ps, pc in pillars:
            rbox(de, px0, 505, px0 + 420, 645, r=12, fill=(14, 23, 36), outline=pc, width=2)
            txt(de, px0 + 210, 558, pv, FONT_MONO_B, 32, pc, "mm")
            txt(de, px0 + 210, 608, ps, FONT_SANS_R, 18, TXT_DIM, "mm")

        # Bottom Checklist Strip (ASCII numbered tags — 100% crisp in DejaVuSansMono!)
        rbox(de, 295, 695, 1625, 775, r=10, fill=(13, 21, 33), outline=BORDER, width=2)
        txt(de, 960, 735,
            "01 Rotate ≥ 10°–12° (3.1 mm Zig-Zag)   ·   02 Spread Glass 3313/1078   ·   03 2-Ply Stagger   ·   04 Low-Dk NE-1078",
            FONT_MONO_B, 16, TXT, "mm")

        txt(de, 960, 838, "SMTInsider.com  ·  Group F · Extended Signal Integrity  ·  Module #11",
            FONT_MONO_R, 17, TXT_DIM, "mm")

        # Smooth crossfade in from ui_img (140.0 -> 140.65s) + graceful fade to black (145.1 -> 146.0s)
        if t < S5_END_CARD + 0.65:
            ec = blend_img(ui_img, ec, smoothstep(S5_END_CARD, S5_END_CARD + 0.65, t))
        if t > TOTAL_SEC - 0.90:
            ec = darken(ec, 1.0 - smoothstep(TOTAL_SEC - 0.90, TOTAL_SEC, t))
        return ec

    draw_progress_bar(ImageDraw.Draw(ui_img), t, "S5")
    return ui_img


# ============================================================================
# ENTRYPOINTS (--preview keyframes & full 4,380-frame 1080p render)
# ============================================================================

def run_preview():
    print("[preview] Loading 6K masters...", flush=True)
    ui_crit = Image.open(f"{TMP}/ui_6k_master.png").convert("RGB")
    ui_pass = Image.open(f"{TMP}/ui_6k_pass.png").convert("RGB")

    out_dir = f"{TMP}/prev_comp"
    os.makedirs(out_dir, exist_ok=True)

    shots = [
        ("01_s1_hook_3d.jpg",     2.40),
        ("02_s1_wipe.jpg",        8.26),
        ("03_s1_title.jpg",       9.60),
        ("04_s1_tab.jpg",        12.40),
        ("05_s2_rail.jpg",       19.00),
        ("06_s2_dk_map.jpg",     30.00),
        ("07_s2_rot10.jpg",      45.20),
        ("08_s3_angle_sw.jpg",   54.50),
        ("09_s3_res_sw.jpg",     61.80),
        ("10_s3_matrix.jpg",     80.00),
        ("11_s4_act1.jpg",       89.50),
        ("12_s4_act2.jpg",      104.00),
        ("13_s4_act3_split.jpg",111.50),
        ("14_s5_pass_kpi.jpg",  123.50),
        ("15_s5_playbook.jpg",  129.00),
        ("16_s5_endcard.jpg",   142.50),
    ]
    for fname, t in shots:
        if t < S1_END:
            f3d = grab_video_frame(f"{TMP}/scene1_3d.mp4", min(7.9, t), f"{TMP}/prev3d/kf_s1_hook.jpg")
            im = render_scene1(t, ui_crit, f3d)
        elif t < S2_END:
            im = render_scene2(t, ui_crit)
        elif t < S3_END:
            im = render_scene3(t, ui_crit)
        elif t < S4_END:
            lt = t - S3_END
            fb = f"{TMP}/prev3d/kf_s4_act1_1080.jpg" if lt < 12 else (
                 f"{TMP}/prev3d/kf_s4_act2_rot10.jpg" if lt < 24 else f"{TMP}/prev3d/kf_s4_act3_split.jpg")
            f3d = grab_video_frame(f"{TMP}/scene4_3d.mp4", lt, fb)
            im = render_scene4(t, f3d)
        else:
            im = render_scene5(t, ui_pass)
        p = os.path.join(out_dir, fname)
        im.save(p, quality=90)
        print(f"  saved {p} (t={t:6.2f}s)", flush=True)


def run_full_render():
    t0_wall = time.time()
    print(f"[compose] Loading 6K UI masters ({W*S6K}x{H*S6K})...", flush=True)
    ui_crit = Image.open(f"{TMP}/ui_6k_master.png").convert("RGB")
    ui_pass = Image.open(f"{TMP}/ui_6k_pass.png").convert("RGB")

    r_s1 = VideoReader(f"{TMP}/scene1_3d.mp4")
    r_s4 = VideoReader(f"{TMP}/scene4_3d.mp4")
    last_s1_3d = None

    os.makedirs(os.path.dirname(OUT_MP4), exist_ok=True)
    ff_cmd = [
        FFMPEG, "-y", "-v", "warning",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", f"{TMP}/master_audio.wav",
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-profile:v", "high", "-crf", "16", "-preset", "slow",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
        "-movflags", "+faststart", "-shortest",
        OUT_MP4,
    ]
    enc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE)

    try:
        for fi in range(TOTAL_FRAMES):
            t = fi / float(FPS)
            if t < S1_END:
                if fi < 240:
                    last_s1_3d = r_s1.next_frame()
                im = render_scene1(t, ui_crit, last_s1_3d)
            elif t < S2_END:
                im = render_scene2(t, ui_crit)
            elif t < S3_END:
                im = render_scene3(t, ui_crit)
            elif t < S4_END:
                f3d = r_s4.next_frame()
                im = render_scene4(t, f3d)
            else:
                im = render_scene5(t, ui_pass)

            enc.stdin.write(im.tobytes())
            if (fi + 1) % 300 == 0 or fi + 1 == TOTAL_FRAMES:
                el = time.time() - t0_wall
                fps_eff = (fi + 1) / max(0.1, el)
                eta = (TOTAL_FRAMES - fi - 1) / max(0.1, fps_eff)
                print(f"[compose] {fi+1:4d}/{TOTAL_FRAMES} ({100.0*(fi+1)/TOTAL_FRAMES:5.1f}%) | "
                      f"{fps_eff:5.1f} fps | elapsed {el:5.1f}s | ETA {eta:5.1f}s", flush=True)
    finally:
        r_s1.close()
        r_s4.close()
        enc.stdin.close()
        rc = enc.wait()
        if rc != 0:
            raise RuntimeError(f"FFmpeg encode failed with code {rc}")

    sz_mb = os.path.getsize(OUT_MP4) / 1e6
    print(f"[compose] DONE -> {OUT_MP4} ({sz_mb:.2f} MB) in {time.time() - t0_wall:.1f}s", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true", help="Render 16 QA keyframes across all 5 scenes")
    args = ap.parse_args()
    if args.preview:
        run_preview()
    else:
        run_full_render()
