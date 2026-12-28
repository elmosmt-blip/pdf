#!/usr/bin/env python3
"""
SMTInsider Cinema-Interactive v5 Studio Pipeline
(100% Unified Midnight-Blue PCB Continuity + True In-Frame Physical Motion Graphics)

Topic: QFN Thermal Pad, 3x3 Thermal Via Arrays & SMT Reflow Solder Wicking
Voice: User's signature calm deep baritone (voice-00, ~108-116 Hz)
Format: 1080x1920 @ 30fps, 84.50s (2535 frames), H.264 High CRF 16, -14 LUFS Stereo AAC

Every scene features genuine physical action inside the 3D frame:
  - Shot 0 (s01): Live CAD laser scan + animated targeting brackets locking onto QFN-32 (2.5 W)
  - Shot 1 (s02): True difference-keyed 3D QFN levitation & buoyancy over clean PCB plate +
                  dynamic contact shadow + bold volumetric glowing IC->PCB thermal flux arrows +
                  animated 3.4x3.4 mm pad footprint outline
  - Shot 2 (s03 cold -> hot, BLUE PCB): Live radial thermal heating (25 C -> 132.5 C) +
                  isometric FR-4 thermal barrier shield + volumetric HEAT arrows physically
                  bouncing back up into the silicon die!
  - Shot 3 (s04a -> s04): Live sequential drilling of all 9 (3x3) thermal vias 1..9 with drill
                  spark rings & tactile audio clicks + animated CAD dimension lines (1.0 mm / O0.30 mm)
  - Shot 4 (s03 hot <-> s05 cool, BLUE PCB): Interactive vertical split-scanner (0 VIAS <-> 3x3 VIAS)
                  + bold volumetric golden 3D HEAT flow ribbons pouring down Cu barrels and spreading
                  outward along L2-L4 copper planes while JESD51 drops 132.5 -> 98.4 C (-34 C)
  - Shot 5 (s06a -> s06): Live 245 C reflow profile + progressive top-down capillary solder wicking
                  wave pouring silver solder into open Cu bores while hollow air voids open under die
                  (live VOIDING: 0% -> 31% FAIL counter + animated capillary suction arrows)
  - Shot 6 (s06 <-> s07 aligned): Interactive emerald BEFORE/AFTER split slider sweeping pixel-perfectly
                  across the 3D cutaway (OPEN VIAS 31% VOIDS <-> TYPE VII EPOXY + TENT 0% VOIDS)
  - Shot 7 (s08a -> s08): Live diagonal metallic stencil squeegee pass printing the 3x3 (60%)
                  window-pane paste grid onto bare ENIG gold + animated emerald flux outgassing flows
  - Shot 8 (Act 5): Progressive step-by-step IPC-7525B / IPC-4761 rule reveal synced to voice-00
                  + luxury centered 'o SMTINSIDER' outro over softly levitating QFN silhouette
  - All CAD callouts animate with draw-on motion (target radar pulse -> leader trace -> plate slide)
"""
import argparse
import math
import os
import subprocess
import time
import wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
SRC_W, SRC_H = 1530, 2720
FPS = 30
DURATION = 84.50
N_FRAMES = int(round(DURATION * FPS))  # 2535 frames

REPO_ROOT  = "/home/user/pdf"
SCENES_DIR = os.path.join(REPO_ROOT, "demos/reel_thermal_pad/scenes")
AUDIO_DIR  = os.path.join(REPO_ROOT, "demos/reel_thermal_pad/audio")
FFMPEG_BIN = "/tmp/c2v-bin/ffmpeg"
OUT_MP4    = os.path.join(REPO_ROOT, "demos/reel_thermal_pad/SMTInsider_Thermal_Pad_9x16.mp4")

FONT_DIR     = "/tmp/ttf"
F_INTER_SEMI = os.path.join(FONT_DIR, "Inter-SemiBold.ttf")
F_INTER_BOLD = os.path.join(FONT_DIR, "Inter-Bold.ttf")
F_MONO_MED   = os.path.join(FONT_DIR, "JetBrainsMono-Medium.ttf")
F_MONO_BOLD  = os.path.join(FONT_DIR, "JetBrainsMono-Bold.ttf")

# Unified Luxury Studio Hardware Palette
C_WHITE   = (246, 249, 252)
C_SOFT    = (204, 216, 228)
C_MUTED   = (144, 162, 178)
C_GOLD    = (246, 200, 102)
C_COPPER  = (240, 160, 88)
C_CYAN    = (98, 208, 246)
C_EMERALD = (88, 224, 154)
C_CORAL   = (250, 98, 84)
C_AMBER   = (250, 172, 68)
C_CARD_BG = (8, 14, 22, 208)
C_CARD_BD = (220, 236, 252, 46)
C_PILL_BG = (5, 9, 15, 184)

# Exact auto-detected 3x3 thermal via centers (nx, ny, rx, ry) from |s04 - s04a|
VIA_9 = [
    (0.4992, 0.4275, 0.044, 0.019),  # 1 top
    (0.4046, 0.4643, 0.046, 0.020),  # 2 mid-up-L
    (0.5967, 0.4625, 0.044, 0.020),  # 3 mid-up-R
    (0.3092, 0.5015, 0.046, 0.021),  # 4 left
    (0.5020, 0.5000, 0.046, 0.021),  # 5 center
    (0.6954, 0.4985, 0.045, 0.021),  # 6 right
    (0.4052, 0.5386, 0.047, 0.022),  # 7 mid-dn-L
    (0.6008, 0.5369, 0.047, 0.022),  # 8 mid-dn-R
    (0.5050, 0.5767, 0.047, 0.023),  # 9 bottom
]
VIA_DRILL_TIMES = [33.15 + i * 0.30 for i in range(9)]  # 33.15s .. 35.55s

# Exact voice-00 narration placements (natural 1.00x baritone pacing)
VO_CLIPS = [
    ("vo_01_hook.wav",     0.00),
    ("vo_02_trap.wav",    12.80),
    ("vo_03_vias.wav",    32.90),
    ("vo_04_wicking.wav", 52.20),
    ("vo_05_rule.wav",    71.40),
]

CAPTIONS = [
    # Act 1
    ( 0.02,  3.15, "A 3A QFN buck converter looks tiny on paper.",              "3A QFN"),
    ( 3.65,  5.12, "At 2.5 watts,",                                             "2.5 watts"),
    ( 5.35,  9.18, "this gold thermal pad underneath keeps silicon alive.",     "gold thermal pad"),
    ( 9.60, 12.55, "Leave out thermal vias, and it quietly cooks itself.",      "cooks itself"),
    # Act 2
    (12.82, 13.72, "Here is the trap.",                                         "trap"),
    (14.20, 18.36, "Standard 1.60 mm FR-4 acts like a thermal blanket,",        "thermal blanket"),
    (18.74, 21.88, "conducting barely 0.30 W/m·K.",                             "0.30 W/m·K"),
    (22.46, 26.92, "With zero vias, resistance climbs past 461 °C/W,",          "461 °C/W"),
    (27.30, 32.30, "pushing silicon die temp to 132.5 °C — past limit.",        "132.5 °C"),
    # Act 3
    (32.92, 38.22, "Add a 3×3 array of Ø 0.30 mm copper vias at 1.0 mm pitch.", "3×3 array"),
    (38.86, 42.06, "Copper conducts over 1,000× better than FR-4.",             "1,000× better"),
    (42.60, 46.94, "Resistance drops 27×, down to just 16.8 °C/W,",             "16.8 °C/W"),
    (47.40, 51.85, "cooling the die by 34 °C — down to 98.4 °C.",               "98.4 °C"),
    # Act 4
    (52.22, 55.92, "On the SMT line, open vias create a hidden reflow trap.",   "reflow trap"),
    (56.36, 60.14, "Capillary action wicks molten solder down open barrels,",   "wicks molten solder"),
    (60.34, 62.48, "leaving hollow voids right under the die.",                 "hollow voids"),
    (62.94, 66.55, "The fix: bottom-tent or use epoxy-plugged capped vias,",    "epoxy-plugged"),
    (66.58, 70.72, "and break stencil paste into a 60% window-pane grid.",      "60% window-pane"),
    # Act 5
    (71.42, 72.30, "The rule of thumb:",                                        "rule of thumb"),
    (72.48, 77.20, "Ø 0.30 mm vias at 1.0 mm pitch — tented or plugged,",       "Ø 0.30 mm vias"),
    (77.24, 80.32, "with a 60% window-pane stencil paste grid.",                "60% window-pane"),
    (80.56, 83.45, "Follow SMT Insider for more hardware engineering.",         "SMT Insider"),
]


def clamp(x, lo, hi):
    return lo if x < lo else (hi if x > hi else x)


def smoothstep(e0, e1, x):
    t = clamp((x - e0) / (e1 - e0 + 1e-9), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def ease_out_cubic(u):
    u = clamp(u, 0.0, 1.0)
    return 1.0 - (1.0 - u) ** 3


def ease_in_out(u):
    u = clamp(u, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def load_fonts():
    return {
        "wm":      ImageFont.truetype(F_INTER_BOLD, 24),
        "wm_sub":  ImageFont.truetype(F_MONO_MED,   17),
        "cap":     ImageFont.truetype(F_INTER_BOLD, 37),
        "label":   ImageFont.truetype(F_INTER_BOLD, 23),
        "label_m": ImageFont.truetype(F_MONO_MED,   19),
        "cad_dim": ImageFont.truetype(F_MONO_BOLD,  21),
        "badge":   ImageFont.truetype(F_MONO_BOLD,  18),
        "card_k":  ImageFont.truetype(F_MONO_MED,   18),
        "card_v":  ImageFont.truetype(F_MONO_BOLD,  36),
        "card_s":  ImageFont.truetype(F_MONO_MED,   16),
        "rule_k":  ImageFont.truetype(F_MONO_MED,   20),
        "rule_h":  ImageFont.truetype(F_INTER_BOLD, 41),
        "rule_b":  ImageFont.truetype(F_INTER_SEMI, 27),
        "rule_m":  ImageFont.truetype(F_MONO_BOLD,  22),
        "outro_h": ImageFont.truetype(F_INTER_BOLD, 56),
        "outro_s": ImageFont.truetype(F_MONO_MED,   21),
    }


def build_qfn_sprite(fg_im, bg_im):
    """Build razor-clean RGBA sprite of the levitating QFN-32 chip using difference key + convex fill."""
    fg = np.asarray(fg_im, dtype=np.float32)
    bg = np.asarray(bg_im, dtype=np.float32)
    yy, xx = np.mgrid[0:SRC_H, 0:SRC_W]
    diff = np.linalg.norm(fg - bg, axis=2)
    # Sensitive threshold (9.5) preserves dark matte top-bevel corner cleanly
    raw = (diff > 9.5) & (yy > int(0.245 * SRC_H)) & (yy < int(0.606 * SRC_H)) & (xx > int(0.105 * SRC_W)) & (xx < int(0.895 * SRC_W))
    ds = 4
    m4 = raw[::ds, ::ds]
    h4, w4 = m4.shape
    vis = np.zeros_like(m4, dtype=bool)
    best = []
    for y in range(h4):
        for x in range(w4):
            if m4[y, x] and not vis[y, x]:
                st = [(y, x)]
                vis[y, x] = True
                pts = []
                while st:
                    cy, cx = st.pop()
                    pts.append((cx, cy))
                    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < h4 and 0 <= nx < w4 and m4[ny, nx] and not vis[ny, nx]:
                            vis[ny, nx] = True
                            st.append((ny, nx))
                if len(pts) > len(best):
                    best = pts
    clean4 = np.zeros((h4, w4), dtype=np.uint8)
    for cx, cy in best:
        clean4[cy, cx] = 255
    # Fill both rows and cols so convex matte top face has zero nicks
    for y in range(h4):
        xs = np.where(clean4[y] > 0)[0]
        if len(xs) >= 2:
            clean4[y, xs[0]:xs[-1] + 1] = 255
    for x in range(w4):
        ys = np.where(clean4[:, x] > 0)[0]
        if len(ys) >= 2:
            clean4[ys[0]:ys[-1] + 1, x] = 255
    alpha = Image.fromarray(clean4, "L").resize((SRC_W, SRC_H), Image.BILINEAR).filter(ImageFilter.GaussianBlur(1.8))
    # Tighten bounding box for ultra-fast alpha_composite!
    bbox = alpha.getbbox()
    sprite = fg_im.crop(bbox).convert("RGBA")
    sprite.putalpha(alpha.crop(bbox))
    return sprite, bbox  # (RGBA sprite, (x0, y0, x1, y1) in 1530x2720 space)


def load_scenes():
    """Load all 100% unified Midnight-Blue PCB phase assets at native 1530x2720."""
    names = [
        "s01_hero_pcb",
        "s02_qfn_hover",
        "s02a_pcb_bare",
        "s03_blue_qfn_cold",
        "s03_blue_qfn_hot",
        "s05_blue_qfn_vias_cool",
        "s04a_pad_0via",
        "s04_top_vias_array",
        "s06a_reflow_start",
        "s06_reflow_wicking_voids",
        "s07_vippo_aligned",
        "s08a_bare_pad",
        "s08_window_pane_paste",
    ]
    out = {}
    target = (SRC_W, SRC_H)
    for nm in names:
        path = os.path.join(SCENES_DIR, f"{nm}.png")
        im = Image.open(path).convert("RGB")
        if im.size != target:
            im = im.resize(target, Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.1, percent=55, threshold=2))
        out[nm] = im

    # Precompute QFN levitation sprite + clean plate
    qfn_sprite, qfn_bbox = build_qfn_sprite(out["s02_qfn_hover"], out["s02a_pcb_bare"])
    out["_qfn_sprite"] = qfn_sprite
    out["_qfn_bbox"]   = qfn_bbox

    # Precompute soft shadow ellipse for s02 PCB copper pad
    sh = Image.new("RGBA", (620, 260), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.ellipse((60, 45, 560, 215), fill=(4, 8, 14, 155))
    out["_qfn_shadow"] = sh.filter(ImageFilter.GaussianBlur(28))

    # Precompute normalized Y/X grids at 1080x1920 for blazing-fast GPU-like NumPy spatial masks
    out["_xx"] = np.linspace(0.0, 1.0, W, dtype=np.float32)[None, :]
    out["_yy"] = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    return out


def crop_camera(im, zoom, cx=0.5, cy=0.5):
    """Subpixel cinematic Ken Burns crop -> (1080x1920 RGB PIL Image, transform fn nx,ny -> px,py)."""
    iw, ih = im.size
    crop_w = iw / zoom
    crop_h = ih / zoom
    x0 = clamp(cx * iw - crop_w * 0.5, 0.0, iw - crop_w)
    y0 = clamp(cy * ih - crop_h * 0.5, 0.0, ih - crop_h)
    box = (x0, y0, x0 + crop_w, y0 + crop_h)
    frame = im.resize((W, H), Image.BICUBIC, box=box)

    def map_norm(nx, ny):
        px = (nx * iw - x0) * (W / crop_w)
        py = (ny * ih - y0) * (H / crop_h)
        return (px, py)

    return frame, map_norm


def make_vignette_mask():
    y = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
    x = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    r2 = (x * 0.88) ** 2 + (y * 0.94) ** 2
    vig = np.clip((r2 - 0.58) * 0.32, 0.0, 0.40)
    top = np.clip((-y - 0.68) / 0.32, 0.0, 1.0) ** 1.5 * 0.22
    bot = np.clip((y - 0.54) / 0.46, 0.0, 1.0) ** 1.5 * 0.36
    alpha = np.clip((vig + top + bot) * 255.0, 0, 175).astype(np.uint8)
    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    rgba[:, :, 0] = 4
    rgba[:, :, 1] = 8
    rgba[:, :, 2] = 14
    rgba[:, :, 3] = alpha
    return Image.fromarray(rgba, "RGBA")


def eval_tj(t):
    """Exact verified calcThermal() physics trajectory synced to voice-00."""
    heat_up = smoothstep(15.20, 29.00, t)
    cool_dn = smoothstep(41.20, 48.20, t)
    tj_trap = 25.0 + (132.5 - 25.0) * heat_up
    return tj_trap + (98.4 - tj_trap) * cool_dn


def eval_rth(t):
    if t < 40.8:
        return 461.4
    u = smoothstep(40.8, 45.2, t)
    # Logarithmic visual plunge 461.4 -> 16.8 C/W
    return math.exp(math.log(461.4) * (1.0 - u) + math.log(16.8) * u)


def add_radial_glow(base_rgb, cx, cy, radius, color_rgb, strength):
    if strength <= 0.004 or radius <= 4:
        return base_rgb
    x0 = max(0, int(cx - radius))
    x1 = min(W, int(cx + radius + 1))
    y0 = max(0, int(cy - radius))
    y1 = min(H, int(cy + radius + 1))
    if x1 <= x0 or y1 <= y0:
        return base_rgb
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    r2 = ((xx - cx) ** 2 + (yy - cy) ** 2) / (radius * radius)
    g = np.exp(-r2 * 3.2) * strength
    patch = base_rgb[y0:y1, x0:x1].astype(np.float32)
    for c in range(3):
        patch[:, :, c] = np.clip(patch[:, :, c] + g * color_rgb[c], 0.0, 255.0)
    base_rgb[y0:y1, x0:x1] = patch.astype(np.uint8)
    return base_rgb


# ---------------------------------------------------------------------------
# INTERACTIVE MOTION-GRAPHICS DRAWING PRIMITIVES
# ---------------------------------------------------------------------------
def draw_thick_glow_arrow(draw, p0, p1, color_core, color_glow, width=10, head_len=24, head_w=17, alpha=1.0):
    """Bold volumetric hardware-commercial 3D glow arrow (pcbdesigner_jnr style)."""
    if alpha <= 0.01:
        return
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 8.0:
        return
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    sx, sy = x1 - ux * head_len, y1 - uy * head_len

    # Wide soft glow shaft + crisp bright core
    a_g1 = int(58 * alpha)
    a_g2 = int(125 * alpha)
    a_co = int(235 * alpha)
    draw.line([(x0, y0), (sx, sy)], fill=(*color_glow, a_g1), width=int(width * 2.5))
    draw.line([(x0, y0), (sx, sy)], fill=(*color_glow, a_g2), width=int(width * 1.45))
    draw.line([(x0, y0), (sx, sy)], fill=(*color_core, a_co), width=max(2, int(width * 0.65)))

    # Glowing polygon arrowhead
    tip = (x1, y1)
    bl  = (sx + nx * head_w, sy + ny * head_w)
    br  = (sx - nx * head_w, sy - ny * head_w)
    bl_g = (sx - ux * 5 + nx * (head_w + 6), sy - uy * 5 + ny * (head_w + 6))
    br_g = (sx - ux * 5 - nx * (head_w + 6), sy - uy * 5 - ny * (head_w + 6))
    tip_g = (x1 + ux * 6, y1 + uy * 6)
    draw.polygon([tip_g, bl_g, br_g], fill=(*color_glow, a_g2))
    draw.polygon([tip, bl, br], fill=(*color_core, a_co))


def draw_curved_flow_ribbon(draw, pts_px, phase, color_core, color_glow, width=9, alpha=1.0):
    """Animated flowing 3D thermal arrow traveling smoothly along a polyline path."""
    if alpha <= 0.01 or len(pts_px) < 2:
        return
    # Compute cumulative arc length
    segs = [0.0]
    for i in range(len(pts_px) - 1):
        segs.append(segs[-1] + math.hypot(pts_px[i + 1][0] - pts_px[i][0], pts_px[i + 1][1] - pts_px[i][1]))
    total = segs[-1]
    if total < 12.0:
        return

    def sample(s):
        s = clamp(s, 0.0, total)
        for i in range(len(segs) - 1):
            if s <= segs[i + 1] or i == len(segs) - 2:
                u = (s - segs[i]) / max(segs[i + 1] - segs[i], 1e-6)
                x = pts_px[i][0] + (pts_px[i + 1][0] - pts_px[i][0]) * u
                y = pts_px[i][1] + (pts_px[i + 1][1] - pts_px[i][1]) * u
                return (x, y)
        return pts_px[-1]

    # Faint persistent energy conduit trace along full path
    draw.line(pts_px, fill=(*color_glow, int(46 * alpha)), width=int(width * 1.4), joint="curve")

    # Active luminous pulse segment + directional arrowhead sliding along path
    seg_len = min(total * 0.42, 130.0)
    head_s = phase * (total + seg_len * 0.4)
    tail_s = head_s - seg_len
    s0 = clamp(tail_s, 0.0, total)
    s1 = clamp(head_s, 0.0, total)
    if s1 - s0 < 10.0:
        return
    fade = math.sin(math.pi * clamp(phase, 0.0, 1.0)) ** 0.7 * alpha
    n_sub = 12
    sub_pts = [sample(s0 + (s1 - s0) * (k / n_sub)) for k in range(n_sub + 1)]
    draw.line(sub_pts, fill=(*color_glow, int(90 * fade)), width=int(width * 2.2), joint="curve")
    draw.line(sub_pts, fill=(*color_core, int(238 * fade)), width=max(3, int(width * 0.75)), joint="curve")

    # Arrowhead at leading point s1
    p_tip = sample(s1)
    p_bk  = sample(max(0.0, s1 - 16.0))
    dx, dy = p_tip[0] - p_bk[0], p_tip[1] - p_bk[1]
    L = math.hypot(dx, dy)
    if L > 2.0:
        ux, uy = dx / L, dy / L
        nx, ny = -uy, ux
        hw = width * 1.45
        tip = (p_tip[0] + ux * 6, p_tip[1] + uy * 6)
        bl  = (p_tip[0] - ux * 12 + nx * hw, p_tip[1] - uy * 12 + ny * hw)
        br  = (p_tip[0] - ux * 12 - nx * hw, p_tip[1] - uy * 12 - ny * hw)
        draw.polygon([tip, bl, br], fill=(*color_core, int(245 * fade)))


def draw_cad_callout_animated(draw, fonts, anchor_xy, label_xy, title, sub, color, t_now, t_in, t_out, align="left"):
    """True draw-on animated CAD callout: radar ring -> leader line trace -> text plate slide."""
    if t_now < t_in - 0.05 or t_now > t_out + 0.05:
        return
    a_out = 1.0 - smoothstep(t_out - 0.45, t_out, t_now)
    u_dot = smoothstep(t_in, t_in + 0.16, t_now)
    u_ln  = ease_out_cubic((t_now - (t_in + 0.08)) / 0.28)
    u_txt = ease_out_cubic((t_now - (t_in + 0.22)) / 0.24)
    if a_out <= 0.01 or u_dot <= 0.01:
        return

    ax, ay = anchor_xy
    lx, ly = label_xy

    tb = draw.textbbox((0, 0), title, font=fonts["label"])
    tw = tb[2] - tb[0]
    sb = draw.textbbox((0, 0), sub, font=fonts["label_m"]) if sub else (0, 0, 0, 0)
    sw = sb[2] - sb[0]
    tx = lx if align == "left" else lx - tw
    sx = lx if align == "left" else lx - sw
    box_left  = min(tx, sx) if sub else tx
    box_right = max(tx + tw, sx + sw) if sub else (tx + tw)

    pad_x, pad_y = 13, 7
    if ax >= (box_left + box_right) * 0.5:
        elbow_x = box_right + pad_x + 4
        knee_x  = elbow_x + min(36.0, max(14.0, (ax - elbow_x) * 0.36))
    else:
        elbow_x = box_left - pad_x - 4
        knee_x  = elbow_x - min(36.0, max(14.0, (elbow_x - ax) * 0.36))
    elbow_y = ly + 13

    # 1. Expanding target radar ring on arrival + steady crosshair dot
    pulse_u = clamp((t_now - t_in) / 0.55, 0.0, 1.0)
    if pulse_u < 1.0:
        rr = 7.0 + pulse_u * 28.0
        draw.ellipse((ax - rr, ay - rr, ax + rr, ay + rr),
                     outline=(*color, int(195 * (1.0 - pulse_u) * a_out)), width=2)
    r_outer = 11.0 * u_dot
    draw.ellipse((ax - r_outer, ay - r_outer, ax + r_outer, ay + r_outer),
                 outline=(*color, int(170 * u_dot * a_out)), width=2)
    draw.ellipse((ax - 5, ay - 5, ax + 5, ay + 5), fill=(*color, int(250 * u_dot * a_out)))

    # 2. Animated leader line tracing from target dot -> knee -> elbow
    if u_ln > 0.01:
        p0, p1, p2 = (ax, ay), (knee_x, elbow_y), (elbow_x, elbow_y)
        l1 = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        l2 = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        tot = max(l1 + l2, 1e-4)
        cur = u_ln * tot
        if cur <= l1:
            f = cur / max(l1, 1e-4)
            pts = [p0, (p0[0] + (p1[0] - p0[0]) * f, p0[1] + (p1[1] - p0[1]) * f)]
        else:
            f = (cur - l1) / max(l2, 1e-4)
            pts = [p0, p1, (p1[0] + (p2[0] - p1[0]) * f, p1[1] + (p2[1] - p1[1]) * f)]
        draw.line([(x, y + 1) for x, y in pts], fill=(0, 0, 0, int(135 * a_out)), width=4)
        draw.line(pts, fill=(*color, int(230 * a_out)), width=2)

    # 3. Text backplate + crisp typography sliding in gently
    if u_txt > 0.01:
        al = u_txt * a_out
        slide_y = (1.0 - u_txt) * 10.0
        bg_b = (box_left - pad_x, ly - pad_y + slide_y,
                box_right + pad_x, ly + (54 if sub else 28) + pad_y + slide_y)
        draw.rounded_rectangle(bg_b, radius=9,
                               fill=(5, 9, 16, int(156 * al)),
                               outline=(*color, int(52 * al)), width=1)
        # Left accent tick bar
        draw.rounded_rectangle((box_left - pad_x, ly - pad_y + 5 + slide_y,
                                box_left - pad_x + 3, ly + (50 if sub else 24) + slide_y),
                               radius=2, fill=(*color, int(235 * al)))
        for ox, oy in ((-1, 1), (1, 1)):
            draw.text((tx + ox, ly + oy + slide_y), title, font=fonts["label"], fill=(2, 5, 10, int(195 * al)))
            if sub:
                draw.text((sx + ox, ly + 28 + oy + slide_y), sub, font=fonts["label_m"], fill=(2, 5, 10, int(185 * al)))
        draw.text((tx, ly + slide_y), title, font=fonts["label"], fill=(*C_WHITE, int(252 * al)))
        if sub:
            draw.text((sx, ly + 28 + slide_y), sub, font=fonts["label_m"], fill=(*color, int(232 * al)))


def draw_split_scanner_handle(draw, fonts, split_px, left_label, left_col, right_label, right_col, y_mid, alpha):
    """Interactive studio BEFORE/AFTER vertical scanner line with glowing emerald pill handle."""
    if alpha <= 0.01:
        return
    sx = int(clamp(split_px, 40, W - 40))
    beam_col = left_col  # Left side = newly revealed upgrade (emerald)
    draw.line([(sx, 395), (sx, 1465)], fill=(*beam_col, int(44 * alpha)), width=16)
    draw.line([(sx, 395), (sx, 1465)], fill=(*beam_col, int(120 * alpha)), width=6)
    draw.line([(sx, 395), (sx, 1465)], fill=(*C_WHITE,  int(245 * alpha)), width=2)

    r = 25
    draw.ellipse((sx - r, y_mid - r, sx + r, y_mid + r),
                 fill=(8, 14, 22, int(235 * alpha)),
                 outline=(*beam_col, int(242 * alpha)), width=3)
    draw.polygon([(sx - 13, y_mid), (sx - 5, y_mid - 7), (sx - 5, y_mid + 7)], fill=(*C_WHITE, int(245 * alpha)))
    draw.polygon([(sx + 13, y_mid), (sx + 5, y_mid - 7), (sx + 5, y_mid + 7)], fill=(*C_WHITE, int(245 * alpha)))

    if sx > 280:
        lb = draw.textbbox((0, 0), left_label, font=fonts["badge"])
        lw = lb[2] - lb[0]
        lx0 = max(56, sx - lw - 58)
        draw.rounded_rectangle((lx0, y_mid - 20, lx0 + lw + 26, y_mid + 20), radius=10,
                               fill=(7, 15, 22, int(218 * alpha)),
                               outline=(*left_col, int(175 * alpha)), width=1)
        draw.text((lx0 + 13, y_mid - 11), left_label, font=fonts["badge"], fill=(*left_col, int(250 * alpha)))
    if sx < W - 280:
        rb = draw.textbbox((0, 0), right_label, font=fonts["badge"])
        rw = rb[2] - rb[0]
        rx0 = min(W - 56 - rw - 26, sx + 32)
        draw.rounded_rectangle((rx0, y_mid - 20, rx0 + rw + 26, y_mid + 20), radius=10,
                               fill=(16, 10, 14, int(218 * alpha)),
                               outline=(*right_col, int(175 * alpha)), width=1)
        draw.text((rx0 + 13, y_mid - 11), right_label, font=fonts["badge"], fill=(*right_col, int(250 * alpha)))


def draw_watermark(draw, fonts, alpha_f):
    if alpha_f <= 0.01:
        return
    a = int(240 * alpha_f)
    x0, y0 = 56, 62
    r = 12
    draw.ellipse((x0, y0 + 2, x0 + 2 * r, y0 + 2 + 2 * r), outline=(*C_GOLD, a), width=2)
    draw.ellipse((x0 + r - 3, y0 + 2 + r - 3, x0 + r + 3, y0 + 2 + r + 3), fill=(*C_GOLD, a))
    draw.text((x0 + 34, y0), "SMTINSIDER", font=fonts["wm"], fill=(*C_WHITE, a))
    draw.text((x0 + 34, y0 + 30), "THERMAL · QFN-32", font=fonts["wm_sub"], fill=(*C_MUTED, int(208 * alpha_f)))


def draw_thermal_curve_card(draw, fonts, t_sec, live_tj, alpha_f):
    if alpha_f <= 0.01:
        return
    x0, y0, cw, ch = 548, 124, 476, 264
    draw.rounded_rectangle((x0, y0, x0 + cw, y0 + ch), radius=16,
                           fill=(*C_CARD_BG[:3], int(C_CARD_BG[3] * alpha_f)),
                           outline=(*C_CARD_BD[:3], int(C_CARD_BD[3] * alpha_f)), width=1)
    if live_tj >= 125.0:
        stat_col = C_CORAL
        stat_str = "OVERHEAT > 125 °C"
    elif live_tj >= 104.0:
        stat_col = C_AMBER
        stat_str = "COOLING · 3×3 VIAS" if t_sec > 40.8 else "THERMAL RISE"
    else:
        stat_col = C_EMERALD
        stat_str = "SAFE · -34 °C DROP" if t_sec > 45.0 else "NOMINAL · 25 °C"

    a_hi = int(250 * alpha_f)
    a_lo = int(205 * alpha_f)
    draw.text((x0 + 22, y0 + 18), "JESD51 · JUNCTION T_j", font=fonts["card_k"], fill=(*C_MUTED, a_lo))
    draw.text((x0 + 22, y0 + 42), f"{live_tj:5.1f} °C", font=fonts["card_v"], fill=(*stat_col, a_hi))
    sb = draw.textbbox((0, 0), stat_str, font=fonts["card_s"])
    draw.text((x0 + cw - 22 - (sb[2] - sb[0]), y0 + 54), stat_str, font=fonts["card_s"], fill=(*stat_col, a_hi))

    px0, py0, pw, ph = x0 + 22, y0 + 98, cw - 44, 110
    draw.rounded_rectangle((px0, py0, px0 + pw, py0 + ph), radius=8,
                           fill=(4, 8, 13, int(160 * alpha_f)),
                           outline=(255, 255, 255, int(26 * alpha_f)), width=1)

    def map_pt(ts, tc):
        u = clamp((ts - 14.0) / (51.5 - 14.0), 0.0, 1.0)
        v = clamp((tc - 20.0) / (145.0 - 20.0), 0.0, 1.0)
        return px0 + 8 + u * (pw - 16), py0 + ph - 8 - v * (ph - 16)

    _, y_lim = map_pt(14.0, 125.0)
    for dx in range(px0 + 8, px0 + pw - 8, 12):
        draw.line([(dx, y_lim), (min(dx + 6, px0 + pw - 8), y_lim)], fill=(*C_GOLD, int(210 * alpha_f)), width=1)
    draw.text((px0 + pw - 96, y_lim - 18), "125 °C MAX", font=fonts["card_s"], fill=(*C_GOLD, int(230 * alpha_f)))
    _, y_100 = map_pt(14.0, 100.0)
    draw.line([(px0 + 8, y_100), (px0 + pw - 8, y_100)], fill=(255, 255, 255, int(22 * alpha_f)), width=1)

    t_end = clamp(t_sec, 14.0, 51.5)
    n_steps = 72
    pts = [map_pt(14.0 + (t_end - 14.0) * (i / n_steps), eval_tj(14.0 + (t_end - 14.0) * (i / n_steps)))
           for i in range(n_steps + 1)]
    for i in range(len(pts) - 1):
        ts_m = 14.0 + (t_end - 14.0) * ((i + 0.5) / n_steps)
        tc_m = eval_tj(ts_m)
        seg_col = C_CORAL if tc_m >= 125.0 else (C_EMERALD if ts_m > 43.0 else C_AMBER)
        draw.line([pts[i], pts[i + 1]], fill=(*seg_col, a_hi), width=3)
    ex, ey = pts[-1]
    draw.ellipse((ex - 9, ey - 9, ex + 9, ey + 9), fill=(*stat_col, int(90 * alpha_f)))
    draw.ellipse((ex - 5, ey - 5, ex + 5, ey + 5), fill=(*stat_col, a_hi))

    rth = eval_rth(t_sec)
    if t_sec < 33.1:
        foot = f"0 VIAS · R_th = {rth:5.1f} °C/W · 2.5 W"
        fcol = C_CORAL if live_tj >= 125.0 else C_SOFT
    elif t_sec < 36.2:
        n_v = sum(1 for td in VIA_DRILL_TIMES if t_sec >= td)
        foot = f"DRILLING VIAS: {n_v}/9 · Ø 0.30 mm"
        fcol = C_GOLD
    else:
        sfx = " (27×)" if rth < 25.0 else ""
        foot = f"3×3 VIAS · R_th = {rth:4.1f} °C/W{sfx}"
        fcol = C_EMERALD
    draw.text((x0 + 22, y0 + 224), foot, font=fonts["card_s"], fill=(*fcol, a_hi))


def draw_smt_reflow_card(draw, fonts, t_sec, alpha_f):
    """Live animated SMT Reflow Telemetry Card with real progress bar & running counters."""
    if alpha_f <= 0.01:
        return
    x0, y0, cw, ch = 548, 124, 476, 196
    draw.rounded_rectangle((x0, y0, x0 + cw, y0 + ch), radius=16,
                           fill=(*C_CARD_BG[:3], int(C_CARD_BG[3] * alpha_f)),
                           outline=(*C_CARD_BD[:3], int(C_CARD_BD[3] * alpha_f)), width=1)
    a_hi = int(250 * alpha_f)
    a_lo = int(205 * alpha_f)

    bar_x0, bar_y0, bar_w, bar_h = x0 + 22, y0 + 132, cw - 44, 14
    draw.rounded_rectangle((bar_x0, bar_y0, bar_x0 + bar_w, bar_y0 + bar_h), radius=7,
                           fill=(20, 30, 42, int(200 * alpha_f)))

    if t_sec < 62.60:
        # Live reflow peak 217 -> 245 C & live voiding climb 0% -> 31%
        wick_u = smoothstep(54.80, 60.40, t_sec)
        void_pct = int(round(31.0 * wick_u))
        oven_c = int(round(217.0 + 28.0 * smoothstep(52.40, 56.20, t_sec)))
        col = C_CORAL if void_pct >= 20 else C_AMBER
        draw.text((x0 + 22, y0 + 18), f"SMT REFLOW · PEAK {oven_c} °C", font=fonts["card_k"], fill=(*C_MUTED, a_lo))
        draw.text((x0 + 22, y0 + 46), f"VOIDING: {void_pct:2d}%", font=fonts["card_v"], fill=(*col, a_hi))
        tag = "FAIL > 25%" if void_pct > 25 else "WICKING..."
        tb = draw.textbbox((0, 0), tag, font=fonts["card_s"])
        draw.text((x0 + cw - 22 - (tb[2] - tb[0]), y0 + 58), tag, font=fonts["card_s"], fill=(*col, a_hi))
        fw = max(8, int(bar_w * clamp(void_pct / 40.0, 0.0, 1.0)))
        draw.rounded_rectangle((bar_x0, bar_y0, bar_x0 + fw, bar_y0 + bar_h), radius=7, fill=(*col, a_hi))
        # IPC 25% limit tick
        lx = bar_x0 + int(bar_w * (25.0 / 40.0))
        draw.line([(lx, bar_y0 - 4), (lx, bar_y0 + bar_h + 4)], fill=(*C_GOLD, a_hi), width=2)
        draw.text((x0 + 22, y0 + 158), "IPC-A-610 LIMIT: < 25% VOID AREA", font=fonts["card_s"], fill=(*C_SOFT, a_lo))
    elif t_sec < 67.60:
        # Live slider healing voiding 31% -> 0%
        fix_u = smoothstep(63.10, 65.80, t_sec)
        void_pct = int(round(31.0 * (1.0 - fix_u)))
        col = C_EMERALD if void_pct <= 5 else C_AMBER
        draw.text((x0 + 22, y0 + 18), "IPC-4761 TYPE VII · VIPPO", font=fonts["card_k"], fill=(*C_MUTED, a_lo))
        draw.text((x0 + 22, y0 + 46), f"VOIDING: {void_pct:2d}%", font=fonts["card_v"], fill=(*col, a_hi))
        tag = "PASS · SEALED" if void_pct <= 5 else "SEALING..."
        tb = draw.textbbox((0, 0), tag, font=fonts["card_s"])
        draw.text((x0 + cw - 22 - (tb[2] - tb[0]), y0 + 58), tag, font=fonts["card_s"], fill=(*col, a_hi))
        fw = max(10, int(bar_w * (1.0 - void_pct / 35.0)))
        draw.rounded_rectangle((bar_x0, bar_y0, bar_x0 + fw, bar_y0 + bar_h), radius=7, fill=(*col, a_hi))
        draw.text((x0 + 22, y0 + 158), "Epoxy plug + bottom tent · 0 voids", font=fonts["card_s"], fill=(*C_SOFT, a_lo))
    else:
        # Live squeegee printing 0% -> 60% paste coverage
        sq_u = smoothstep(67.85, 69.55, t_sec)
        cov = int(round(60.0 * sq_u))
        draw.text((x0 + 22, y0 + 18), "IPC-7525B · STENCIL PRINT", font=fonts["card_k"], fill=(*C_MUTED, a_lo))
        draw.text((x0 + 22, y0 + 46), f"PASTE: {cov:2d}%", font=fonts["card_v"], fill=(*C_GOLD, a_hi))
        tag = "60% NOMINAL" if cov >= 58 else "PRINTING..."
        tb = draw.textbbox((0, 0), tag, font=fonts["card_s"])
        draw.text((x0 + cw - 22 - (tb[2] - tb[0]), y0 + 58), tag, font=fonts["card_s"], fill=(*C_EMERALD, a_hi))
        fw = max(8, int(bar_w * clamp(cov / 100.0, 0.0, 1.0)))
        draw.rounded_rectangle((bar_x0, bar_y0, bar_x0 + fw, bar_y0 + bar_h), radius=7, fill=(*C_GOLD, a_hi))
        # Highlight 50-70% target band
        b50 = bar_x0 + int(bar_w * 0.50)
        b70 = bar_x0 + int(bar_w * 0.70)
        draw.rectangle((b50, bar_y0 - 3, b70, bar_y0 + bar_h + 3), outline=(*C_EMERALD, int(190 * alpha_f)), width=2)
        draw.text((x0 + 22, y0 + 158), "TARGET 50-70% · OUTGASSING CHANNELS", font=fonts["card_s"], fill=(*C_SOFT, a_lo))


def draw_design_rule_card_animated(draw, fonts, t_sec, alpha_f):
    """Progressive step-by-step IPC-7525B / IPC-4761 rule assembly synced to voice-00."""
    if alpha_f <= 0.01:
        return
    cw, ch = 936, 390
    x0 = (W - cw) // 2
    y0 = 176
    draw.rounded_rectangle((x0, y0, x0 + cw, y0 + ch), radius=22,
                           fill=(7, 13, 21, int(222 * alpha_f)),
                           outline=(*C_GOLD, int(82 * alpha_f)), width=2)

    u0 = smoothstep(71.50, 72.10, t_sec) * alpha_f
    u1 = smoothstep(72.50, 73.10, t_sec) * alpha_f
    u2 = smoothstep(75.00, 75.60, t_sec) * alpha_f
    u3 = smoothstep(77.20, 77.80, t_sec) * alpha_f
    u4 = smoothstep(78.30, 79.00, t_sec) * alpha_f

    draw.rounded_rectangle((x0 + 28, y0 + 34, x0 + 34, y0 + 132), radius=3, fill=(*C_GOLD, int(250 * u0)))
    draw.text((x0 + 54, y0 + 32), "DESIGN RULE · IPC-7525B / IPC-4761", font=fonts["rule_k"], fill=(*C_GOLD, int(250 * u0)))

    if u1 > 0.01:
        s = (1.0 - u1) * 14
        draw.text((x0 + 54, y0 + 68 + s), "Ø 0.30 mm vias · 1.0 mm pitch", font=fonts["rule_h"], fill=(*C_WHITE, int(252 * u1)))
    if u2 > 0.01:
        s = (1.0 - u2) * 12
        draw.text((x0 + 54, y0 + 150 + s), "Bottom-tented or Type VII epoxy-plugged", font=fonts["rule_b"], fill=(*C_SOFT, int(232 * u2)))
    if u3 > 0.01:
        s = (1.0 - u3) * 12
        draw.text((x0 + 54, y0 + 198 + s), "50-70% window-pane paste (60% nominal)", font=fonts["rule_b"], fill=(*C_SOFT, int(232 * u3)))

    if u4 > 0.01:
        draw.line([(x0 + 54, y0 + 264), (x0 + cw - 54, y0 + 264)], fill=(255, 255, 255, int(38 * u4)), width=1)
        draw.text((x0 + 54,  y0 + 286), "0 VIAS: 132.5 °C",  font=fonts["rule_m"], fill=(*C_CORAL,   int(252 * u4)))
        draw.text((x0 + 336, y0 + 286), "3×3 VIAS: 98.4 °C", font=fonts["rule_m"], fill=(*C_EMERALD, int(252 * u4)))
        # Highlight badge on SAVED: -34 °C
        draw.rounded_rectangle((x0 + 622, y0 + 276, x0 + 882, y0 + 322), radius=10,
                               fill=(*C_GOLD, int(36 * u4)), outline=(*C_GOLD, int(175 * u4)), width=1)
        draw.text((x0 + 644, y0 + 286), "SAVED: -34 °C", font=fonts["rule_m"], fill=(*C_GOLD, int(252 * u4)))
        draw.text((x0 + 54,  y0 + 338), "2.5 W QFN-32 · 3.4×3.4 mm EPAD · 1.60 mm 4L FR-4",
                  font=fonts["card_s"], fill=(*C_MUTED, int(210 * u4)))


def draw_outro(draw, fonts, alpha_f):
    if alpha_f <= 0.01:
        return
    a = int(252 * alpha_f)
    draw.rectangle((0, 0, W, H), fill=(5, 9, 15, int(196 * alpha_f)))
    cy = H // 2 - 20
    cx = W // 2
    r = 22
    draw.ellipse((cx - r, cy - 92 - r, cx + r, cy - 92 + r), outline=(*C_GOLD, a), width=3)
    draw.ellipse((cx - 5, cy - 92 - 5, cx + 5, cy - 92 + 5), fill=(*C_GOLD, a))
    tb = draw.textbbox((0, 0), "SMTINSIDER", font=fonts["outro_h"])
    draw.text(((W - (tb[2] - tb[0])) // 2, cy - 42), "SMTINSIDER", font=fonts["outro_h"], fill=(*C_WHITE, a))
    sub = "HARDWARE ENGINEERING · PCB & SMT"
    sb = draw.textbbox((0, 0), sub, font=fonts["outro_s"])
    draw.text(((W - (sb[2] - sb[0])) // 2, cy + 32), sub, font=fonts["outro_s"], fill=(*C_GOLD, int(228 * alpha_f)))


def draw_caption(draw, fonts, t_sec):
    active = None
    hi_sub = ""
    alpha = 0.0
    for t0, t1, txt, hl in CAPTIONS:
        if t0 - 0.07 <= t_sec <= t1 + 0.09:
            active = txt
            hi_sub = hl
            a_in  = smoothstep(t0 - 0.07, t0 + 0.07, t_sec)
            a_out = 1.0 - smoothstep(t1 - 0.05, t1 + 0.09, t_sec)
            alpha = min(a_in, a_out)
            break
    if not active or alpha <= 0.01:
        return

    max_w = 910
    words = active.split()
    lines = []
    cur = ""
    for w in words:
        cand = (cur + " " + w).strip()
        if draw.textbbox((0, 0), cand, font=fonts["cap"])[2] <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if len(lines) == 2 and len(lines[1].split()) == 1 and len(lines[0].split()) >= 4:
        w0 = lines[0].split()
        lines = [" ".join(w0[:-1]), w0[-1] + " " + lines[1]]

    line_h = 49
    widths = [draw.textbbox((0, 0), ln, font=fonts["cap"])[2] for ln in lines]
    pill_w = max(widths) + 64
    pill_h = len(lines) * line_h + 30
    px0 = (W - pill_w) // 2
    py0 = 1588 - pill_h // 2

    draw.rounded_rectangle((px0, py0, px0 + pill_w, py0 + pill_h), radius=22,
                           fill=(*C_PILL_BG[:3], int(C_PILL_BG[3] * alpha)))

    a_txt = int(252 * alpha)
    a_shd = int(180 * alpha)
    for i, ln in enumerate(lines):
        lx = (W - widths[i]) // 2
        ly = py0 + 15 + i * line_h
        pos = ln.find(hi_sub) if hi_sub else -1
        if pos >= 0:
            pre, mid, suf = ln[:pos], ln[pos:pos + len(hi_sub)], ln[pos + len(hi_sub):]
            x_cur = lx
            for seg, col in ((pre, C_WHITE), (mid, C_GOLD), (suf, C_WHITE)):
                if not seg:
                    continue
                draw.text((x_cur, ly + 2), seg, font=fonts["cap"], fill=(0, 0, 0, a_shd))
                draw.text((x_cur, ly), seg, font=fonts["cap"], fill=(*col, a_txt))
                x_cur += draw.textbbox((0, 0), seg, font=fonts["cap"])[2]
        else:
            draw.text((lx, ly + 2), ln, font=fonts["cap"], fill=(0, 0, 0, a_shd))
            draw.text((lx, ly), ln, font=fonts["cap"], fill=(*C_WHITE, a_txt))


# ---------------------------------------------------------------------------
# INTERACTIVE 3D PHASE COMPOSITORS (TRUE IN-FRAME PHYSICAL ACTION!)
# ---------------------------------------------------------------------------
def build_s02_levitating_plate(tt, scenes, dim_factor=1.0):
    """True multi-layer 3D levitation: QFN descends & bobs gently above the bare PCB with live shadow!"""
    base = scenes["s02a_pcb_bare"].copy().convert("RGBA")
    sprite = scenes["_qfn_sprite"]
    bx0, by0, bx1, by1 = scenes["_qfn_bbox"]

    if tt < 70.0:
        # Shot 1: dramatic descent from high hover (-110px) -> hover (+22px) with silky buoyancy
        desc = ease_out_cubic((tt - 4.00) / 2.40)
        bob  = math.sin((tt - 4.0) * 2.15) * 18.0
        dy_px = int(round(-105.0 * (1.0 - desc) + 26.0 * desc + bob))
    else:
        # Act 5 outro: calm regal slow hover
        dy_px = int(round(math.sin(tt * 1.15) * 22.0))

    # Dynamic soft contact shadow on the PCB copper pad (tightens & darkens as QFN approaches!)
    closeness = clamp((dy_px + 105.0) / 160.0, 0.0, 1.0)
    sh = scenes["_qfn_shadow"]
    sh_scale = 1.12 - 0.24 * closeness
    sw = max(120, int(sh.width * sh_scale))
    shh = max(60, int(sh.height * sh_scale))
    sh_s = sh.resize((sw, shh), Image.BILINEAR)
    # Modulate shadow opacity with closeness
    sh_arr = np.asarray(sh_s, dtype=np.float32).copy()
    sh_arr[:, :, 3] *= (0.35 + 0.55 * closeness)
    sh_s = Image.fromarray(sh_arr.astype(np.uint8), "RGBA")
    base.alpha_composite(sh_s, dest=(int(0.50 * SRC_W - sw // 2), int(0.695 * SRC_H - shh // 2)))

    # Composite true 3D QFN chip at live height
    base.alpha_composite(sprite, dest=(bx0, by0 + dy_px))
    rgb = base.convert("RGB")
    if dim_factor < 0.999:
        rgb = Image.fromarray((np.asarray(rgb, dtype=np.float32) * dim_factor).astype(np.uint8), "RGB")
    return rgb, dy_px / float(SRC_H)


def render_base_scene(t, scenes):
    """Compose all 8 unified Midnight-Blue PCB shots with true physical phase transitions."""
    meta = {}

    def shot_s01(tt):
        u = ease_in_out((tt - 0.0) / 4.2)
        return crop_camera(scenes["s01_hero_pcb"], 1.03 + 0.14 * u, 0.50 + 0.01 * u, 0.50 - 0.015 * u)

    def shot_s02(tt):
        u = ease_in_out((tt - 3.8) / 9.4)
        plate, dy_norm = build_s02_levitating_plate(tt, scenes)
        meta["qfn_dy_norm"] = dy_norm
        return crop_camera(plate, 1.04 + 0.10 * u, 0.50, 0.535 - 0.03 * u)

    def shot_s03_heatup(tt):
        u = ease_in_out((tt - 12.6) / 20.6)
        zoom = 1.04 + 0.13 * u
        cx, cy = 0.50, 0.51 + 0.01 * u
        im_cold, mfn = crop_camera(scenes["s03_blue_qfn_cold"], zoom, cx, cy)
        im_hot, _    = crop_camera(scenes["s03_blue_qfn_hot"],  zoom, cx, cy)
        # Live radial heat wave spreading outward from silicon die center (0.50, 0.495)
        heat_u = smoothstep(15.20, 29.00, tt)
        if heat_u <= 0.002:
            return im_cold, mfn
        if heat_u >= 0.998:
            return im_hot, mfn
        dcx, dcy = mfn(0.50, 0.495)
        r_px = np.hypot((scenes["_xx"] * W - dcx), (scenes["_yy"] * H - dcy))
        rad_max = 620.0 * heat_u + 18.0
        w = np.clip((rad_max - r_px) / 140.0, 0.0, 1.0) * (0.25 + 0.75 * heat_u)
        w = w[:, :, None]
        a = np.asarray(im_cold, dtype=np.float32)
        b = np.asarray(im_hot,  dtype=np.float32)
        out = np.clip(a * (1.0 - w) + b * w, 0.0, 255.0).astype(np.uint8)
        return Image.fromarray(out, "RGB"), mfn

    def shot_s04_drill(tt):
        u = ease_in_out((tt - 32.7) / 8.0)
        zoom = 1.04 + 0.13 * u
        cx, cy = 0.50, 0.505
        im_0, mfn = crop_camera(scenes["s04a_pad_0via"],     zoom, cx, cy)
        im_9, _   = crop_camera(scenes["s04_top_vias_array"], zoom, cx, cy)
        if tt < VIA_DRILL_TIMES[0]:
            return im_0, mfn
        if tt > VIA_DRILL_TIMES[-1] + 0.35:
            return im_9, mfn
        # Sequential per-via elliptical reveal mask (drills 1..9 one by one!)
        mask = np.zeros((H, W), dtype=np.float32)
        xx_px = scenes["_xx"] * W
        yy_px = scenes["_yy"] * H
        for idx, (vnx, vny, vrx, vry) in enumerate(VIA_9):
            prog = ease_out_cubic((tt - VIA_DRILL_TIMES[idx]) / 0.22)
            if prog <= 0.001:
                continue
            px, py = mfn(vnx, vny)
            rx_p = max(8.0, vrx * W * zoom * (0.25 + 0.85 * prog))
            ry_p = max(5.0, vry * H * zoom * (0.25 + 0.85 * prog))
            d2 = ((xx_px - px) / rx_p) ** 2 + ((yy_px - py) / ry_p) ** 2
            m_i = np.clip((1.18 - d2) / 0.36, 0.0, 1.0)
            mask = np.maximum(mask, m_i)
        mask3 = mask[:, :, None]
        a = np.asarray(im_0, dtype=np.float32)
        b = np.asarray(im_9, dtype=np.float32)
        out = np.clip(a * (1.0 - mask3) + b * mask3, 0.0, 255.0).astype(np.uint8)
        return Image.fromarray(out, "RGB"), mfn

    def shot_s05_scanner(tt):
        u = ease_in_out((tt - 40.3) / 12.2)
        zoom = 1.05 + 0.12 * u
        cx, cy = 0.50, 0.515
        im_hot, mfn = crop_camera(scenes["s03_blue_qfn_hot"],       zoom, cx, cy)
        im_via, _   = crop_camera(scenes["s05_blue_qfn_vias_cool"], zoom, cx, cy)
        # Interactive split-scanner sweeps right-to-left then settles full 3x3 vias!
        if tt < 40.70:
            meta["s05_split"] = None
            return im_hot, mfn
        if tt > 44.30:
            meta["s05_split"] = None
            return im_via, mfn
        # Sweep from x = 0.08 -> 0.96 so viewer watches 0-via blue PCB transform live into 3x3 Cu vias!
        sp_u = smoothstep(40.75, 44.10, tt)
        split_x = 0.04 + 0.94 * sp_u
        meta["s05_split"] = split_x * W
        w = np.clip((split_x - scenes["_xx"]) / 0.012, 0.0, 1.0)[:, :, None]
        a = np.asarray(im_hot, dtype=np.float32)
        b = np.asarray(im_via, dtype=np.float32)
        # Left of scanner = ALREADY transformed 3x3 Cu vias; right = 0-via hot!
        out = np.clip(a * (1.0 - w) + b * w, 0.0, 255.0).astype(np.uint8)
        return Image.fromarray(out, "RGB"), mfn

    def shot_s06_wicking(tt):
        u = ease_in_out((tt - 52.0) / 11.0)
        zoom = 1.04 + 0.12 * u
        cx, cy = 0.50 + 0.01 * u, 0.505
        im_st, mfn = crop_camera(scenes["s06a_reflow_start"],        zoom, cx, cy)
        im_wk, _   = crop_camera(scenes["s06_reflow_wicking_voids"], zoom, cx, cy)
        wick_u = smoothstep(54.80, 60.40, tt)
        if wick_u <= 0.002:
            return im_st, mfn
        if wick_u >= 0.998:
            return im_wk, mfn
        # Physical top-down capillary gravity wave draining molten solder down the 3 bores
        # while simultaneously opening voids directly beneath the copper paddle!
        y_top = mfn(0.50, 0.41)[1] / float(H)
        y_bot = mfn(0.50, 0.72)[1] / float(H)
        front_y = y_top + (y_bot - y_top) * wick_u
        w_down = np.clip((front_y - scenes["_yy"]) / 0.065, 0.0, 1.0)
        # Slight blend ramp in void band so cavities hollow out progressively
        w = np.clip(w_down * (0.35 + 0.65 * wick_u), 0.0, 1.0)[:, :, None]
        a = np.asarray(im_st, dtype=np.float32)
        b = np.asarray(im_wk, dtype=np.float32)
        out = np.clip(a * (1.0 - w) + b * w, 0.0, 255.0).astype(np.uint8)
        return Image.fromarray(out, "RGB"), mfn

    def shot_s07_slider(tt):
        u = ease_in_out((tt - 62.4) / 5.5)
        zoom = 1.04 + 0.10 * u
        cx, cy = 0.505, 0.505
        im_bad, mfn = crop_camera(scenes["s06_reflow_wicking_voids"], zoom, cx, cy)
        im_fix, _   = crop_camera(scenes["s07_vippo_aligned"],        zoom, cx, cy)
        if tt < 62.85:
            meta["s07_split"] = 0.06 * W
            return im_bad, mfn
        if tt > 66.20:
            meta["s07_split"] = None
            return im_fix, mfn
        sp_u = smoothstep(62.85, 66.05, tt)
        split_x = 0.06 + 0.92 * sp_u
        meta["s07_split"] = split_x * W
        w = np.clip((split_x - scenes["_xx"]) / 0.008, 0.0, 1.0)[:, :, None]
        a = np.asarray(im_bad, dtype=np.float32)
        b = np.asarray(im_fix, dtype=np.float32)
        # Sweeping left -> right seals voids & plugs epoxy barrels live!
        out = np.clip(a * (1.0 - w) + b * w, 0.0, 255.0).astype(np.uint8)
        return Image.fromarray(out, "RGB"), mfn

    def shot_s08_squeegee(tt):
        u = ease_in_out((tt - 67.4) / 4.4)
        zoom = 1.04 + 0.10 * u
        cx, cy = 0.50 - 0.01 * u, 0.51
        im_bare, mfn  = crop_camera(scenes["s08a_bare_pad"],         zoom, cx, cy)
        im_paste, _   = crop_camera(scenes["s08_window_pane_paste"], zoom, cx, cy)
        sq_u = smoothstep(67.85, 69.55, tt)
        meta["s08_squeegee"] = sq_u if (67.80 <= tt <= 69.70) else None
        if sq_u <= 0.002:
            return im_bare, mfn
        if sq_u >= 0.998:
            return im_paste, mfn
        # Diagonal squeegee pass aligned with PCB isometric tilt (nx * 0.65 + ny * 0.76)
        diag = scenes["_xx"] * 0.62 + scenes["_yy"] * 0.78
        front = 0.30 + 0.86 * sq_u
        w = np.clip((front - diag) / 0.025, 0.0, 1.0)[:, :, None]
        a = np.asarray(im_bare,  dtype=np.float32)
        b = np.asarray(im_paste, dtype=np.float32)
        out = np.clip(a * (1.0 - w) + b * w, 0.0, 255.0).astype(np.uint8)
        return Image.fromarray(out, "RGB"), mfn

    def shot_outro_bg(tt):
        u = ease_in_out((tt - 71.2) / 13.3)
        plate, _ = build_s02_levitating_plate(tt, scenes, dim_factor=0.52)
        return crop_camera(plate, 1.12 - 0.08 * u, 0.50, 0.53)

    cuts = [
        ( 0.00,  4.00, shot_s01),
        ( 4.00, 12.80, shot_s02),
        (12.80, 32.90, shot_s03_heatup),
        (32.90, 40.50, shot_s04_drill),
        (40.50, 52.20, shot_s05_scanner),
        (52.20, 62.60, shot_s06_wicking),
        (62.60, 67.60, shot_s07_slider),
        (67.60, 71.40, shot_s08_squeegee),
        (71.40, 85.00, shot_outro_bg),
    ]
    xf = 0.38
    for idx, (t0, t1, fn) in enumerate(cuts):
        if t0 <= t < t1:
            im, mfn = fn(t)
            if idx + 1 < len(cuts) and t > t1 - xf:
                w = smoothstep(t1 - xf, t1, t)
                im_next, _ = cuts[idx + 1][2](t)
                im = Image.blend(im, im_next, w)
            return im, mfn, idx, meta
    im, mfn = shot_outro_bg(t)
    return im, mfn, len(cuts) - 1, meta


def composite_frame(t, scenes, fonts, vig_mask):
    base_im, mfn, shot_idx, meta = render_base_scene(t, scenes)
    base_rgb = np.asarray(base_im, dtype=np.uint8).copy()

    # Localized physical studio blooms synced to physical state
    live_tj = eval_tj(t)
    if 15.2 <= t <= 33.0:
        heat_norm = clamp((live_tj - 35.0) / 97.5, 0.0, 1.0)
        pulse = 0.90 + 0.10 * math.sin(t * 4.5)
        dx, dy = mfn(0.50, 0.495)
        add_radial_glow(base_rgb, dx, dy, 230, (255, 72, 22), 0.30 * heat_norm * pulse)
    elif 41.0 <= t <= 52.3:
        cool_w = smoothstep(41.2, 44.2, t)
        pulse = 0.92 + 0.08 * math.sin(t * 3.8)
        vx, vy = mfn(0.50, 0.565)
        add_radial_glow(base_rgb, vx, vy, 250, (255, 186, 62), 0.22 * cool_w * pulse)
    elif 5.0 <= t <= 12.6:
        # Subtle warm copper reflection bloom on PCB thermal land under floating QFN
        fl_w = smoothstep(5.2, 6.2, t) * (1.0 - smoothstep(12.0, 12.6, t))
        px, py = mfn(0.50, 0.695)
        add_radial_glow(base_rgb, px, py, 200, (255, 178, 72), 0.18 * fl_w * (0.85 + 0.15 * math.sin(t * 3.5)))

    img = Image.fromarray(base_rgb, "RGB").convert("RGBA")
    img.alpha_composite(vig_mask)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov)

    # =========================================================================
    # PER-SCENE INTERACTIVE PHYSICAL MOTION GRAPHICS
    # =========================================================================

    # --- SHOT 0 (0.0..4.0s): CAD Laser Scan + Target Lock Brackets on QFN-32 ---
    if 0.0 <= t <= 4.0:
        a0 = 1.0 - smoothstep(3.45, 3.95, t)
        # Diagonal cyan/gold laser sweep across the PCB (0.2s .. 1.6s)
        if 0.15 <= t <= 1.75:
            su = smoothstep(0.15, 1.75, t)
            sx = -140 + su * (W + 380)
            sa = math.sin(math.pi * su) * a0
            draw.line([(sx, 480), (sx - 240, 1380)], fill=(*C_CYAN, int(55 * sa)), width=28)
            draw.line([(sx, 480), (sx - 240, 1380)], fill=(*C_CYAN, int(195 * sa)), width=3)
        # Animated CAD corner lock brackets around QFN-32
        lk = ease_out_cubic((t - 0.65) / 0.45) * a0
        if lk > 0.01:
            qx, qy = mfn(0.51, 0.51)
            bw = 165.0 + (1.0 - lk) * 48.0
            bh = 105.0 + (1.0 - lk) * 34.0
            arm = 28.0
            ca = int(225 * lk)
            for sx_i, sy_i in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                cx0, cy0 = qx + sx_i * bw, qy + sy_i * bh
                draw.line([(cx0, cy0), (cx0 - sx_i * arm, cy0)], fill=(*C_GOLD, ca), width=3)
                draw.line([(cx0, cy0), (cx0, cy0 - sy_i * arm)], fill=(*C_GOLD, ca), width=3)

    # --- SHOT 1 (4.0..12.8s): Volumetric Glowing IC -> PCB Copper Arrows + Pad CAD Frame ---
    if 4.0 <= t <= 12.8:
        a1_all = smoothstep(4.2, 4.9, t) * (1.0 - smoothstep(12.1, 12.75, t))
        dy_n = meta.get("qfn_dy_norm", 0.0)
        # Glowing isometric CAD footprint perimeter around PCB copper thermal land
        pad_poly = [mfn(0.50, 0.648), mfn(0.755, 0.695), mfn(0.50, 0.746), mfn(0.245, 0.695)]
        pa = int(175 * a1_all * (0.78 + 0.22 * math.sin(t * 3.8)))
        draw.polygon(pad_poly, outline=(*C_GOLD, pa))
        draw.line(pad_poly + [pad_poly[0]], fill=(*C_GOLD, int(pa * 0.5)), width=6)
        draw.line(pad_poly + [pad_poly[0]], fill=(*C_GOLD, pa), width=2)

        # 3 bold volumetric glowing 3D arrows flowing from floating QFN copper underside -> PCB pad!
        a_arr = smoothstep(5.0, 5.8, t) * (1.0 - smoothstep(12.0, 12.7, t))
        if a_arr > 0.01:
            lanes = [(0.415, 0.545 + dy_n, 0.415, 0.695),
                     (0.500, 0.565 + dy_n, 0.500, 0.708),
                     (0.585, 0.545 + dy_n, 0.585, 0.695)]
            for li, (x0n, y0n, x1n, y1n) in enumerate(lanes):
                for k in range(2):
                    ph = (t * 0.90 + k * 0.50 + li * 0.14) % 1.0
                    ny0 = y0n + ph * (y1n - y0n) * 0.52
                    ny1 = ny0 + (y1n - y0n) * 0.42
                    fade = math.sin(math.pi * ph) ** 0.75 * a_arr
                    w_a = 12 if li == 1 else 9
                    draw_thick_glow_arrow(draw, mfn(x0n, ny0), mfn(x1n, ny1),
                                          (255, 236, 165), C_COPPER,
                                          width=w_a, head_len=24 if li == 1 else 18,
                                          head_w=17 if li == 1 else 13, alpha=fade)

        # Compact inline badge "HEAT PATH · IC TO PCB"
        if a_arr > 0.05:
            bx, by = 56, 1425
            draw.rounded_rectangle((bx, by, bx + 264, by + 38), radius=9,
                                   fill=(8, 14, 22, int(175 * a_arr)),
                                   outline=(*C_GOLD, int(120 * a_arr)), width=1)
            draw.text((bx + 14, by + 8), "HEAT PATH · IC TO PCB", font=fonts["badge"], fill=(*C_GOLD, int(242 * a_arr)))

    # --- SHOT 2 (12.8..32.9s): FR-4 Thermal Barrier Shield + Bouncing Red HEAT Arrows! ---
    if 12.8 <= t <= 32.9:
        a2_bar = smoothstep(17.2, 18.2, t) * (1.0 - smoothstep(32.1, 32.8, t))
        if a2_bar > 0.01:
            # Isometric dashed thermal barrier along top of FR-4 fiberglass core!
            b_left  = mfn(0.275, 0.595)
            b_apex  = mfn(0.500, 0.538)
            b_right = mfn(0.725, 0.595)
            for p_a, p_b in ((b_left, b_apex), (b_apex, b_right)):
                for seg in range(0, 12, 2):
                    u0, u1 = seg / 12.0, (seg + 1.1) / 12.0
                    q0 = (p_a[0] + (p_b[0] - p_a[0]) * u0, p_a[1] + (p_b[1] - p_a[1]) * u0)
                    q1 = (p_a[0] + (p_b[0] - p_a[0]) * u1, p_a[1] + (p_b[1] - p_a[1]) * u1)
                    draw.line([q0, q1], fill=(*C_CORAL, int(85 * a2_bar)), width=8)
                    draw.line([q0, q1], fill=(*C_AMBER, int(235 * a2_bar)), width=3)

            # 4 volumetric HEAT arrows plunging down toward FR-4 barrier & BOUNCING BACK UP!
            bounce_lanes = [(0.425, 0.492, 0.542), (0.475, 0.482, 0.536),
                            (0.525, 0.482, 0.536), (0.575, 0.492, 0.542)]
            for bi, (lx, y_hi, y_hit) in enumerate(bounce_lanes):
                ph = (t * 0.85 + bi * 0.24) % 1.0
                if ph < 0.48:
                    # Downward push hitting the FR-4 insulating wall
                    u = ph / 0.48
                    y_head = y_hi + (y_hit - y_hi) * u
                    y_tail = max(y_hi - 0.015, y_head - 0.036)
                    draw_thick_glow_arrow(draw, mfn(lx, y_tail), mfn(lx, y_head),
                                          (255, 210, 130), C_CORAL, width=8, head_len=16, head_w=12, alpha=a2_bar * 0.92)
                else:
                    # Impact flash + rebound UPWARD back into the silicon die!
                    u = (ph - 0.48) / 0.52
                    if u < 0.28:
                        hx, hy = mfn(lx, y_hit)
                        rr = 6 + u * 65
                        draw.ellipse((hx - rr, hy - rr * 0.45, hx + rr, hy + rr * 0.45),
                                     outline=(*C_CORAL, int(220 * (1.0 - u / 0.28) * a2_bar)), width=2)
                    y_head = y_hit - (y_hit - y_hi + 0.025) * u
                    y_tail = min(y_hit, y_head + 0.035)
                    fade = (1.0 - u * 0.75) * a2_bar
                    draw_thick_glow_arrow(draw, mfn(lx, y_tail), mfn(lx, y_head),
                                          (255, 135, 100), C_CORAL, width=7, head_len=15, head_w=11, alpha=fade)

        # Critical flashing warning banner above die once T_j breaks 125 C
        if live_tj >= 125.0:
            aw = smoothstep(26.8, 27.6, t) * (1.0 - smoothstep(32.1, 32.8, t))
            if aw > 0.01:
                fl = 0.68 + 0.32 * math.sin(t * 7.5)
                bx, by = 56, 520
                draw.rounded_rectangle((bx, by, bx + 332, by + 38), radius=9,
                                       fill=(48, 12, 12, int(205 * aw * fl)),
                                       outline=(*C_CORAL, int(225 * aw * fl)), width=2)
                draw.text((bx + 14, by + 8), "CRITICAL · EXCEEDS 125 °C", font=fonts["badge"],
                          fill=(*C_CORAL, int(252 * aw)))

    # --- SHOT 3 (32.9..40.5s): Sequential Drill Sparks (1..9) + Live CAD Dimension Lines! ---
    if 32.9 <= t <= 40.5:
        a3_all = 1.0 - smoothstep(39.85, 40.45, t)
        # Expanding golden drill spark ring on each via as it is drilled!
        for idx, (vnx, vny, vrx, vry) in enumerate(VIA_9):
            dt = t - VIA_DRILL_TIMES[idx]
            if 0.0 <= dt <= 0.55:
                u = dt / 0.55
                px, py = mfn(vnx, vny)
                rx = (vrx * W * 1.1) * (0.4 + 1.6 * u)
                ry = (vry * H * 1.1) * (0.4 + 1.6 * u)
                al = (1.0 - u) * a3_all
                draw.ellipse((px - rx, py - ry, px + rx, py + ry), outline=(*C_GOLD, int(245 * al)), width=3)
                if u < 0.30:
                    draw.ellipse((px - 10, py - 5, px + 10, py + 5), fill=(255, 248, 210, int(235 * (1.0 - u / 0.30))))

        # Interactive CAD dimension lines appearing right after drilling completes (35.8..40.4s)!
        dim_u = ease_out_cubic((t - 35.75) / 0.55) * a3_all
        if dim_u > 0.01:
            # 1) 1.0 mm PITCH dimension between via #5 (center) and via #3 (upper-right)
            p_c = mfn(VIA_9[4][0], VIA_9[4][1])
            p_r = mfn(VIA_9[2][0], VIA_9[2][1])
            p_mid = (p_c[0] + (p_r[0] - p_c[0]) * dim_u, p_c[1] + (p_r[1] - p_c[1]) * dim_u)
            draw.line([p_c, p_mid], fill=(*C_CYAN, int(245 * dim_u)), width=3)
            draw.ellipse((p_c[0] - 5, p_c[1] - 5, p_c[0] + 5, p_c[1] + 5), fill=(*C_CYAN, int(250 * dim_u)))
            draw.ellipse((p_mid[0] - 5, p_mid[1] - 5, p_mid[0] + 5, p_mid[1] + 5), fill=(*C_CYAN, int(250 * dim_u)))
            # Offset label pill for 1.0 mm PITCH
            lx, ly = int(p_r[0] + 30), int(p_r[1] - 54)
            draw.line([(p_r[0], p_r[1]), (lx, ly + 18)], fill=(*C_CYAN, int(200 * dim_u)), width=2)
            draw.rounded_rectangle((lx, ly, lx + 174, ly + 36), radius=8,
                                   fill=(6, 14, 24, int(205 * dim_u)), outline=(*C_CYAN, int(195 * dim_u)), width=1)
            draw.text((lx + 12, ly + 6), "1.0 mm PITCH", font=fonts["cad_dim"], fill=(*C_CYAN, int(252 * dim_u)))

            # 2) Ø 0.30 mm diameter highlight around bottom via #9
            p_b = mfn(VIA_9[8][0], VIA_9[8][1])
            rx9 = VIA_9[8][2] * W * 1.05
            ry9 = VIA_9[8][3] * H * 1.05
            draw.ellipse((p_b[0] - rx9, p_b[1] - ry9, p_b[0] + rx9, p_b[1] + ry9),
                         outline=(*C_EMERALD, int(235 * dim_u)), width=3)
            dx0, dy0 = int(p_b[0] + 68), int(p_b[1] + 46)
            draw.line([(p_b[0] + rx9 * 0.7, p_b[1] + ry9 * 0.7), (dx0, dy0 + 18)],
                      fill=(*C_EMERALD, int(205 * dim_u)), width=2)
            draw.rounded_rectangle((dx0, dy0, dx0 + 148, dy0 + 36), radius=8,
                                   fill=(6, 18, 16, int(205 * dim_u)), outline=(*C_EMERALD, int(195 * dim_u)), width=1)
            draw.text((dx0 + 14, dy0 + 6), "Ø 0.30 mm", font=fonts["cad_dim"], fill=(*C_EMERALD, int(252 * dim_u)))

    # --- SHOT 4 (40.5..52.2s): Interactive Split-Scanner + Volumetric 3D HEAT Flow Ribbons! ---
    if 40.5 <= t <= 52.2:
        sp_px = meta.get("s05_split")
        if sp_px is not None:
            a_sp = smoothstep(40.70, 41.05, t) * (1.0 - smoothstep(43.95, 44.30, t))
            draw_split_scanner_handle(draw, fonts, sp_px,
                                      "3×3 VIAS · 98.4 °C", C_EMERALD,
                                      "0 VIAS · 132.5 °C",  C_CORAL,
                                      y_mid=650, alpha=a_sp)

        # Bold volumetric golden 3D HEAT ribbons pouring DOWN all 3 Cu barrels & SPREADING along L2-L4!
        a_fl = smoothstep(42.2, 43.4, t) * (1.0 - smoothstep(51.4, 52.1, t))
        if a_fl > 0.01:
            # 6 physically grounded isometric flow paths following the real Cu via barrels & L2/L3/L4 planes!
            flow_paths = [
                # Left via barrel -> spreading left along L2 & L3 copper planes
                [(0.455, 0.495), (0.365, 0.545), (0.365, 0.625), (0.165, 0.692)],
                [(0.455, 0.495), (0.365, 0.545), (0.365, 0.592), (0.185, 0.652)],
                # Center apex via barrel -> deep down & splitting left/right along bottom L4 plane
                [(0.500, 0.488), (0.500, 0.618), (0.285, 0.688)],
                [(0.500, 0.488), (0.500, 0.618), (0.715, 0.688)],
                # Right via barrel -> spreading right along L2 & L3 copper planes
                [(0.545, 0.495), (0.635, 0.545), (0.635, 0.625), (0.835, 0.692)],
                [(0.545, 0.495), (0.635, 0.545), (0.635, 0.592), (0.815, 0.652)],
            ]
            for pi, npts in enumerate(flow_paths):
                ppx = [mfn(nx, ny) for nx, ny in npts]
                for k in range(2):
                    ph = (t * 0.72 + k * 0.50 + pi * 0.13) % 1.0
                    draw_curved_flow_ribbon(draw, ppx, ph, (255, 240, 178), C_AMBER, width=9, alpha=a_fl)

    # --- SHOT 5 (52.2..62.6s): Capillary Suction Arrows + Pulsing Void Rings! ---
    if 52.2 <= t <= 62.6:
        a5_fl = smoothstep(54.8, 55.6, t) * (1.0 - smoothstep(61.9, 62.5, t))
        if a5_fl > 0.01:
            # 3 animated red capillary suction arrows pulling molten solder straight down the 3 bores!
            bores = [(0.345, 0.485, 0.645), (0.525, 0.465, 0.615), (0.715, 0.445, 0.585)]
            for bi, (bx, y0, y1) in enumerate(bores):
                ph = (t * 0.95 + bi * 0.28) % 1.0
                ny0 = y0 + ph * (y1 - y0) * 0.55
                ny1 = ny0 + 0.055
                fade = math.sin(math.pi * ph) ** 0.75 * a5_fl
                draw_thick_glow_arrow(draw, mfn(bx, ny0), mfn(bx, ny1),
                                      (255, 165, 145), C_CORAL, width=8, head_len=18, head_w=13, alpha=fade)

            # Pulsing coral alert rings around the 3 hollow dark air voids once open
            av = smoothstep(57.8, 59.0, t) * (1.0 - smoothstep(61.9, 62.5, t))
            if av > 0.01:
                pulse = 0.72 + 0.28 * math.sin(t * 7.0)
                for vx, vy in ((0.355, 0.465), (0.530, 0.448), (0.710, 0.428)):
                    px, py = mfn(vx, vy)
                    draw.ellipse((px - 36, py - 24, px + 36, py + 24),
                                 outline=(*C_CORAL, int(215 * av * pulse)), width=2)

    # --- SHOT 6 (62.6..67.6s): Interactive Emerald BEFORE/AFTER Slider (OPEN VIAS <-> TYPE VII) ---
    if 62.6 <= t <= 67.6:
        sp_px = meta.get("s07_split")
        if sp_px is not None:
            a_sp = smoothstep(62.75, 63.05, t) * (1.0 - smoothstep(65.95, 66.25, t))
            draw_split_scanner_handle(draw, fonts, sp_px,
                                      "TYPE VII · 0% VOIDS", C_EMERALD,
                                      "OPEN VIAS · 31% VOIDS", C_CORAL,
                                      y_mid=555, alpha=a_sp)

    # --- SHOT 7 (67.6..71.4s): Metallic Stencil Squeegee Pass + Emerald Flux Outgassing Flows! ---
    if 67.6 <= t <= 71.4:
        sq_u = meta.get("s08_squeegee")
        if sq_u is not None:
            # Diagonal glowing metallic squeegee blade aligned to front = 0.30 + 0.86*sq_u
            # Equation: 0.62*(x/W) + 0.78*(y/H) = front
            front = 0.30 + 0.86 * sq_u
            # Endpoints at x=0 and x=W
            y_at_0 = ((front - 0.0) / 0.78) * H
            y_at_W = ((front - 0.62) / 0.78) * H
            al_sq = math.sin(math.pi * clamp(sq_u, 0.0, 1.0)) ** 0.45
            draw.line([(0, y_at_0), (W, y_at_W)], fill=(*C_GOLD,  int(70 * al_sq)), width=36)
            draw.line([(0, y_at_0), (W, y_at_W)], fill=(*C_WHITE, int(195 * al_sq)), width=10)
            draw.line([(0, y_at_0), (W, y_at_W)], fill=(*C_WHITE, int(250 * al_sq)), width=3)

        # Animated emerald flux outgassing flows running outward along the golden channels!
        a_outg = smoothstep(69.25, 69.75, t) * (1.0 - smoothstep(70.90, 71.35, t))
        if a_outg > 0.01:
            channels = [
                [(0.495, 0.495), (0.640, 0.568)],
                [(0.495, 0.495), (0.350, 0.422)],
                [(0.495, 0.495), (0.618, 0.420)],
                [(0.495, 0.495), (0.372, 0.570)],
            ]
            for ci, cpts in enumerate(channels):
                ppx = [mfn(nx, ny) for nx, ny in cpts]
                ph = (t * 1.15 + ci * 0.22) % 1.0
                draw_curved_flow_ribbon(draw, ppx, ph, (175, 255, 215), C_EMERALD, width=6, alpha=a_outg)

    # =========================================================================
    # WATERMARK, ANIMATED DRAW-ON CAD CALLOUTS, TELEMETRY CARDS, CAPTIONS
    # =========================================================================
    wm_a = smoothstep(0.20, 0.90, t) * (1.0 - smoothstep(80.10, 80.70, t))
    draw_watermark(draw, fonts, wm_a)

    # Shot 0 callout
    draw_cad_callout_animated(draw, fonts, mfn(0.51, 0.51), (56, 355),
                              "QFN-32 · 5V/3A BUCK", "2.5 W POWER DISSIPATION", C_GOLD, t, 0.55, 3.90)

    # Shot 1 callouts (anchored dynamically to the moving levitating QFN!)
    dy_n = meta.get("qfn_dy_norm", 0.0)
    draw_cad_callout_animated(draw, fonts, mfn(0.50, 0.445 + dy_n), (56, 265),
                              "EXPOSED COPPER PAD", "3.4×3.4 mm · PRIMARY HEAT PATH", C_GOLD, t, 4.75, 12.60)
    draw_cad_callout_animated(draw, fonts, mfn(0.50, 0.700), (542, 1418),
                              "PCB THERMAL LAND", "0 VIAS UNDERNEATH", C_CORAL, t, 8.70, 12.60)

    # Shot 2 callouts (Blue PCB cold -> hot)
    draw_cad_callout_animated(draw, fonts, mfn(0.28, 0.625), (56, 1385),
                              "1.60 mm FR-4 WEAVE", "k = 0.30 W/m·K · THERMAL BARRIER", C_AMBER, t, 14.30, 32.75)
    draw_cad_callout_animated(draw, fonts, mfn(0.50, 0.495), (56, 425),
                              "TRAPPED SILICON DIE", "T_j = 132.5 °C · OVERHEAT", C_CORAL, t, 22.80, 32.75)

    # Shot 3 callout (Sequential 3x3 drilling)
    draw_cad_callout_animated(draw, fonts, mfn(VIA_9[0][0], VIA_9[0][1]), (56, 420),
                              "3×3 THERMAL VIA ARRAY", "9 PLATED COPPER BARRELS", C_EMERALD, t, 33.40, 40.35)

    # Shot 4 callouts (Blue PCB split-scanner -> volumetric L2-L4 heat drain)
    draw_cad_callout_animated(draw, fonts, mfn(0.50, 0.565), (56, 430),
                              "PLATED CU HEAT PIPES", "R_th: 461 to 16.8 °C/W (27×)", C_EMERALD, t, 42.60, 52.05)
    draw_cad_callout_animated(draw, fonts, mfn(0.70, 0.655), (56, 1385),
                              "L2-L4 COPPER PLANES", "DIE COOLED BY -34 °C", C_GOLD, t, 44.20, 52.05)

    # Shot 5 callouts (Live capillary wicking)
    draw_cad_callout_animated(draw, fonts, mfn(0.53, 0.448), (56, 415),
                              "SOLDER VOIDS UNDER DIE", "HOLLOW AIR CAVITIES (> 25%)", C_CORAL, t, 56.20, 62.50)
    draw_cad_callout_animated(draw, fonts, mfn(0.345, 0.595), (56, 1435),
                              "CAPILLARY SOLDER DRAIN", "OPEN UNTENTED CU BARRELS", C_CORAL, t, 55.20, 62.50)

    # Shot 6 callouts (appear cleanly right as the emerald BEFORE/AFTER slider finishes sealing!)
    draw_cad_callout_animated(draw, fonts, mfn(0.53, 0.415), (56, 415),
                              "VOID-FREE SOLDER JOINT", "PLANARIZED VIPPO CAP", C_EMERALD, t, 65.85, 67.50)
    draw_cad_callout_animated(draw, fonts, mfn(0.52, 0.728), (56, 1435),
                              "EPOXY PLUG + BOTTOM TENT", "IPC-4761 TYPE VII SEAL", C_EMERALD, t, 65.95, 67.50)

    # Shot 7 callouts (Squeegee -> 60% window-pane paste)
    draw_cad_callout_animated(draw, fonts, mfn(0.495, 0.498), (56, 415),
                              "60% WINDOW-PANE PASTE", "3×3 STENCIL APERTURE GRID", C_GOLD, t, 68.45, 71.30)
    draw_cad_callout_animated(draw, fonts, mfn(0.545, 0.552), (56, 1435),
                              "FLUX OUTGASSING CHANNELS", "IPC-7525B · PREVENTS VOIDS", C_EMERALD, t, 69.20, 71.30)

    # Telemetry Cards
    a_tcard = smoothstep(13.80, 14.60, t) * (1.0 - smoothstep(51.40, 52.15, t))
    draw_thermal_curve_card(draw, fonts, t, live_tj, a_tcard)

    a_scard = smoothstep(52.60, 53.30, t) * (1.0 - smoothstep(70.75, 71.35, t))
    draw_smt_reflow_card(draw, fonts, t, a_scard)

    # Act 5 Progressive Design Rule Card + Outro
    a_rule = smoothstep(71.50, 72.10, t) * (1.0 - smoothstep(79.70, 80.40, t))
    draw_design_rule_card_animated(draw, fonts, t, a_rule)

    a_outro = smoothstep(80.30, 81.10, t)
    draw_outro(draw, fonts, a_outro)

    # Editorial Pill Captions with Warm-Gold Keyword Emphasis
    draw_caption(draw, fonts, t)

    img.alpha_composite(ov)
    return np.asarray(img.convert("RGB"), dtype=np.uint8)


def read_wav_mono(path, target_sr=48000):
    with wave.open(path, "rb") as wf:
        sr = wf.getframerate()
        nch = wf.getnchannels()
        raw = wf.readframes(wf.getnframes())
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if nch > 1:
        arr = arr.reshape(-1, nch).mean(axis=1)
    if sr != target_sr:
        n_out = int(round(len(arr) * (target_sr / sr)))
        xp = np.linspace(0.0, 1.0, len(arr), dtype=np.float32)
        x  = np.linspace(0.0, 1.0, n_out, dtype=np.float32)
        arr = np.interp(x, xp, arr).astype(np.float32)
    return arr


def synth_studio_bed_and_sfx(sr=48000):
    """Restrained dark-studio harmonic bed + precision tactile micro-SFX locked to every interactive event."""
    n = int(round(DURATION * sr))
    t = np.arange(n, dtype=np.float32) / sr

    bed = (0.010 * np.sin(2.0 * np.pi * 65.41 * t)
           + 0.006 * np.sin(2.0 * np.pi * 98.00 * t)
           + 0.004 * np.sin(2.0 * np.pi * 146.83 * t) * (0.72 + 0.28 * np.sin(2.0 * np.pi * 0.12 * t)))
    env = np.clip(t / 1.6, 0.0, 1.0) * np.clip((DURATION - t) / 2.2, 0.0, 1.0)
    left  = bed * env
    right = bed * env * (0.98 + 0.02 * np.sin(2.0 * np.pi * 0.10 * t))

    def add_whoosh(t0, dur, amp):
        i0 = int(round(t0 * sr))
        m = int(round(dur * sr))
        if i0 < 0 or i0 + m > n:
            return
        rng = np.random.default_rng(int(t0 * 1000))
        noise = rng.standard_normal(m).astype(np.float32)
        ker = np.ones(28, dtype=np.float32) / 28.0
        sm = np.convolve(np.convolve(noise, ker, mode="same"), ker, mode="same")
        lt = np.arange(m, dtype=np.float32) / sr
        sig = sm * (np.sin(np.pi * lt / dur) ** 2.0) * amp
        left[i0:i0 + m]  += sig * 0.94
        right[i0:i0 + m] += sig * 1.06

    def add_click(t0, freq=1450.0, amp=0.055):
        """Crisp micro-mechanical CAD drill / lock tick."""
        i0 = int(round(t0 * sr))
        m = int(round(0.055 * sr))
        if i0 < 0 or i0 + m > n:
            return
        lt = np.arange(m, dtype=np.float32) / sr
        sig = np.sin(2.0 * np.pi * freq * lt) * np.exp(-lt * 85.0) * amp
        left[i0:i0 + m]  += sig
        right[i0:i0 + m] += sig

    def add_chime(t0, dur, f0, f1, amp):
        i0 = int(round(t0 * sr))
        m = int(round(dur * sr))
        if i0 < 0 or i0 + m > n:
            return
        lt = np.arange(m, dtype=np.float32) / sr
        freq = f0 + (f1 - f0) * (lt / dur)
        sig = np.sin(2.0 * np.pi * np.cumsum(freq) / sr) * (np.sin(np.pi * lt / dur) ** 1.6) * amp
        left[i0:i0 + m]  += sig
        right[i0:i0 + m] += sig

    # Interactive SFX synced to every physical animation!
    add_whoosh(0.15, 1.15, 0.11)            # Shot 0 laser scan
    add_click(0.95, 1620.0, 0.048)          # QFN target lock
    add_whoosh(3.95, 1.10, 0.13)            # Shot 1 QFN levitation descent
    add_whoosh(12.65, 0.95, 0.12)           # Shot 2 cutaway reveal
    add_chime(27.00, 0.90, 210, 185, 0.044) # Critical 125 C limit breach
    # 9 sequential ascending micro-ticks as each thermal via drills 1..9!
    for i, td in enumerate(VIA_DRILL_TIMES):
        add_click(td, 1180.0 + i * 95.0, 0.052)
    add_click(35.80, 1880.0, 0.045)         # CAD dimensions lock
    add_whoosh(40.75, 1.60, 0.13)           # Shot 4 split-scanner sweep
    add_chime(47.20, 0.80, 392, 523, 0.045) # Cooling lock (-34 C)
    add_whoosh(54.80, 1.40, 0.12)           # Shot 5 molten solder capillary wicking
    add_whoosh(62.85, 1.50, 0.13)           # Shot 6 emerald BEFORE/AFTER slider sweep
    add_whoosh(67.85, 1.35, 0.13)           # Shot 7 metallic stencil squeegee pass
    add_chime(71.50, 0.90, 523, 659, 0.045) # Act 5 design rule reveal
    return left, right


def build_master_audio():
    sr = 48000
    n = int(round(DURATION * sr))
    left, right = synth_studio_bed_and_sfx(sr)

    vo = np.zeros(n, dtype=np.float32)
    for fname, t0 in VO_CLIPS:
        clip = read_wav_mono(os.path.join(AUDIO_DIR, fname), sr)
        i0 = int(round(t0 * sr))
        end = min(n, i0 + len(clip))
        vo[i0:end] += clip[:end - i0]

    vo_env = np.convolve(np.abs(vo), np.ones(4800, dtype=np.float32) / 4800.0, mode="same")
    duck = 1.0 - np.clip(vo_env * 6.5, 0.0, 0.56)
    mix_l = left * duck + vo * 0.94
    mix_r = right * duck + vo * 0.94

    peak = max(float(np.max(np.abs(mix_l))), float(np.max(np.abs(mix_r))), 1e-6)
    if peak > 0.95:
        mix_l *= 0.95 / peak
        mix_r *= 0.95 / peak

    inter = np.empty(n * 2, dtype=np.int16)
    inter[0::2] = np.clip(mix_l * 32767.0, -32768, 32767).astype(np.int16)
    inter[1::2] = np.clip(mix_r * 32767.0, -32768, 32767).astype(np.int16)

    raw_wav = "/tmp/therm_v5_raw_mix.wav"
    with wave.open(raw_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(inter.tobytes())

    master_m4a = "/tmp/therm_v5_master.m4a"
    subprocess.run([
        FFMPEG_BIN, "-y", "-loglevel", "error", "-i", raw_wav,
        "-af", "highpass=f=65,loudnorm=I=-14:TP=-1.5:LRA=8",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        master_m4a,
    ], check=True)
    return master_m4a


def run_preview():
    out_dir = "/tmp/therm_v5_preview"
    os.makedirs(out_dir, exist_ok=True)
    scenes = load_scenes()
    fonts  = load_fonts()
    vig    = make_vignette_mask()

    # 12 mid-action frames verifying EVERY interactive physical effect & unified Midnight-Blue PCB!
    samples = [
        ( 1.00, "01_s01_laser_lock"),
        ( 7.60, "02_s02_qfn_levitate_arrows"),
        (14.60, "03_s03_blue_cold"),
        (29.20, "04_s03_blue_hot_bounce"),
        (34.50, "05_s04_drill_mid_5of9"),
        (37.60, "06_s04_cad_dims"),
        (42.40, "07_s05_blue_split_scanner"),
        (48.80, "08_s05_blue_heat_ribbons"),
        (57.80, "09_s06_wicking_mid"),
        (64.45, "10_s07_vippo_slider_mid"),
        (68.70, "11_s08_squeegee_mid"),
        (70.30, "12_s08_outgassing"),
    ]
    thumbs = []
    for ts, name in samples:
        comp = composite_frame(ts, scenes, fonts, vig)
        im = Image.fromarray(comp, "RGB")
        jpg = os.path.join(out_dir, f"{name}.jpg")
        im.save(jpg, quality=92)
        thumbs.append(im.resize((360, 640), Image.LANCZOS))
        print(f"Previewed {jpg}")

    sheet = Image.new("RGB", (360 * 4, 640 * 3))
    for i, th in enumerate(thumbs):
        sheet.paste(th, ((i % 4) * 360, (i // 4) * 640))
    sp = os.path.join(out_dir, "sheet_12.jpg")
    sheet.save(sp, quality=92)
    print(f"Saved {sp}")


def run_production():
    t0 = time.time()
    print(f"[1/3] Mastering EBU R128 -14 LUFS voice-00 + interactive SFX stereo audio ({DURATION:.2f}s)...", flush=True)
    master_m4a = build_master_audio()

    print(f"[2/3] Loading unified Midnight-Blue PCB phase assets & streaming {N_FRAMES} frames...", flush=True)
    scenes = load_scenes()
    fonts  = load_fonts()
    vig    = make_vignette_mask()

    ff_proc = subprocess.Popen(
        [
            FFMPEG_BIN, "-y", "-loglevel", "error",
            "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0",
            "-i", master_m4a,
            "-c:v", "libx264", "-preset", "medium", "-crf", "16",
            "-profile:v", "high", "-level", "4.2", "-pix_fmt", "yuv420p",
            "-c:a", "copy", "-movflags", "+faststart", "-shortest",
            OUT_MP4,
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )

    try:
        for i in range(N_FRAMES):
            t_sec = i / float(FPS)
            comp = composite_frame(t_sec, scenes, fonts, vig)
            ff_proc.stdin.write(comp.tobytes())
            if (i + 1) % 250 == 0 or i == N_FRAMES - 1:
                el = time.time() - t0
                fps_eff = (i + 1) / max(el, 1e-3)
                eta = (N_FRAMES - (i + 1)) / max(fps_eff, 1e-3)
                print(f"  Frame {i+1:4d}/{N_FRAMES} ({100.0*(i+1)/N_FRAMES:5.1f}%) · {fps_eff:.2f} fps · elapsed {el:.1f}s · ETA {eta:.0f}s", flush=True)
    finally:
        ff_proc.stdin.close()

    f_err = ff_proc.stderr.read().decode("utf-8", errors="replace")
    rc = ff_proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed ({rc}):\n{f_err[-2000:]}")

    sz_mb = os.path.getsize(OUT_MP4) / (1024.0 * 1024.0)
    print(f"[3/3] DONE! Wrote {OUT_MP4} ({sz_mb:.2f} MB) in {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true", help="Render 12 mid-action interactive keyframes")
    args = ap.parse_args()
    if args.preview:
        run_preview()
    else:
        run_production()
