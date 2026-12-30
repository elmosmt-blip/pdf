#!/usr/bin/env python3
"""
SMTInsider Reel #15 — BGA Head-in-Pillow (HiP): Warpage, Oxidation & Flux Exhaustion
====================================================================================
Cinema-Interactive v5.6 PRO VFX Standard:
  - 100% REAL SMOOTH DUAL-SCENE OPTICAL TRANSITIONS (0.84 s / 25 overlapping frames per cut):
      * 23.05 s: dolly_dive  (dives from glossy midnight-blue FCBGA corner into 500x HiP metallograph)
      * 70.50 s: pull_glide  (glides from 500x HiP seam onto 0 deg 2D X-ray vs 55 deg 3D AXI split)
      * 97.90 s: focus_zoom  (racks focus into SMT Reflow Recipe Workbench + 0.000px Laser Recovery)
      * 141.40 s: tilt_bloom (tilts with warm gold optical bloom onto hero AI accelerator BGA PCB)
    Zero hard cuts; persistent top brand, progress bar & captions composited AFTER optical blending.
  - 100% Authentic Glossy Midnight-Blue Solder Mask PCBs + 500x Real SAC305 BGA Metallographs
    (0.00000 MAD pixel alignment between hip_s2_xsec_hip_defect.png and hip_s4_xsec_coalesced.png).
  - CALIBRATED IPC-7095D / JEDEC JESD22-B112 THERMOMECHANICAL PHYSICS:
      * 0.80 mm pitch FCBGA (500 um SAC305 ball, 400 um NSMD pad, 105 um paste deposit)
      * Si Die CTE = 2.6 ppm/C vs BT/ABF Substrate CTE = 15 ppm/C (~5.8x mismatch)
      * Corner warpage: +18 um @ 25 C -> +95 um @ 180 C -> +165 um @ 245 C peak (>100 um JEDEC)
      * Air Long-Soak (210,000 ppm O2): Flux alive drops to 14%, SnO2 oxide grows to 14 nm -> HiP!
      * Fix (RTS 0.9 C/s + Anti-HiP Flux + N2 <500 ppm O2 +15% Corner Paste):
        Flux alive 74%, SnO2 < 1 nm -> 100% Barrel Coalescence (2.8 um Cu6Sn5 IMC, >3,000 cycles PASS!)
  - voice-00 mastered to -14.0 LUFS / True Peak <= -1.5 dBFS (alimiter=limit=0.79, zero NaN).
"""

import argparse
import math
import multiprocessing as mp
import subprocess
import time
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# -----------------------------------------------------------------------------
# CONFIGURATION & TIMELINE (locked to verified voice-00 durations: 152.50 s)
# -----------------------------------------------------------------------------
ROOT = Path("/home/user/pdf/demos/reel_bga_hip")
SCENES_DIR = ROOT / "scenes"
AUDIO_DIR = ROOT / "audio"
BUILD_DIR = ROOT / "build"
BUILD_DIR.mkdir(parents=True, exist_ok=True)
OUT_MP4 = ROOT / "SMTInsider_BGA_Head_in_Pillow_9x16.mp4"
FFMPEG = "/tmp/c2v-bin/ffmpeg"

W, H = 1080, 1920
FPS = 30
SR = 48000
DURATION = 159.00
N_FRAMES = int(round(DURATION * FPS))

# Audio clip placements (exact durations: 22.54, 46.64, 26.55, 42.65, 14.12 s)
VO_CLIPS = [
    (0.10,   AUDIO_DIR / "vo_01_hook.wav"),
    (23.45,  AUDIO_DIR / "vo_02_physics.wav"),
    (70.90,  AUDIO_DIR / "vo_03_trap.wav"),
    (98.30,  AUDIO_DIR / "vo_04_fix.wav"),
    (141.80, AUDIO_DIR / "vo_05_rule.wav"),
]

# Act cut timestamps + 0.84 s real dual-scene optical transitions (25 frames each)
SHOTS = [
    (0.00,   23.05),   # Shot 0: Act 1 — Oblique FCBGA Corner (Day 1 PASS -> Week 3 Open HiP Crack)
    (23.05,  70.50),   # Shot 1: Act 2 — 500x HiP Metallograph + Live Warpage Lift & SnO2 Oxide Growth
    (70.50,  97.90),   # Shot 2: Act 3 — 0 deg 2D X-Ray False Pass vs 55 deg 3D AXI Peanut Detection
    (97.90,  141.40),  # Shot 3: Act 4 — Reflow Recipe Workbench + 0.000px Emerald Laser Barrel Recovery
    (141.40, 159.00),  # Shot 4: Act 5 — Hero AI Accelerator BGA PCB + Design Rule Card + Sonar Outro
]
TRANS_HALF = 0.42
TRANS_SPECS = [
    (23.05,  0, 1, "dolly_dive"),
    (70.50,  1, 2, "pull_glide"),
    (97.90,  2, 3, "focus_zoom"),
    (141.40, 3, 4, "tilt_bloom"),
]
T_OUTRO_0 = 155.35

# Palette (Cinema-Interactive v5.6 PRO VFX)
C_BG      = (6, 9, 15)
C_PANEL   = (9, 14, 24)
C_WHITE   = (244, 247, 252)
C_MUTED   = (146, 162, 186)
C_GOLD    = (246, 198, 92)
C_CYAN    = (64, 224, 255)
C_AMBER   = (255, 166, 62)
C_CRIMSON = (255, 72, 92)
C_EMERALD = (42, 232, 154)


# -----------------------------------------------------------------------------
# MATH / EASING HELPERS
# -----------------------------------------------------------------------------
def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else (hi if x > hi else x)


def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 <= e0:
        return 1.0 if x >= e0 else 0.0
    u = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def smootherstep(x: float) -> float:
    u = clamp(x, 0.0, 1.0)
    return u * u * u * (u * (u * 6.0 - 15.0) + 10.0)


def ease_out_back(u: float) -> float:
    u = clamp(u, 0.0, 1.0)
    c1 = 1.35
    c3 = c1 + 1.0
    return 1.0 + c3 * ((u - 1.0) ** 3) + c1 * ((u - 1.0) ** 2)


# -----------------------------------------------------------------------------
# CALIBRATED REFLOW PROFILE, BGA WARPAGE & FLUX OXIDATION PHYSICS
# -----------------------------------------------------------------------------
def reflow_state(u_cycle: float, is_fixed: float = 0.0):
    """
    Normalized reflow oven progress u_cycle in [0.0 .. 1.0] (0..300 s oven transit):
      - u=0.00..0.30: Preheat ramp (25 C -> 175 C)
      - u=0.30..0.62: Soak zone (Long-Soak Air holds 175..198 C; RTS N2 ramps linearly!)
      - u=0.62..0.80: Reflow spike past 217 C liquidus to 245 C peak!
      - u=0.80..1.00: Cooling (245 C -> 65 C) -> package un-warps & presses ball into pillow!
    Returns (temp_c, warp_um, flux_pct, sno2_nm, gap_um).
    """
    u = clamp(u_cycle, 0.0, 1.0)
    f = clamp(is_fixed, 0.0, 1.0)

    # Temperature curve: Long-Soak (bad) vs Linear Ramp-to-Spike (good)
    if u < 0.30:
        t_bad = 25.0 + 150.0 * (u / 0.30)
    elif u < 0.62:
        t_bad = 175.0 + 23.0 * ((u - 0.30) / 0.32)
    elif u < 0.78:
        t_bad = 198.0 + 47.0 * math.sin(((u - 0.62) / 0.16) * (math.pi * 0.5))
    else:
        t_bad = 245.0 - 180.0 * (((u - 0.78) / 0.22) ** 1.15)

    if u < 0.76:
        t_good = 25.0 + 220.0 * (u / 0.76) ** 0.96
    else:
        t_good = 245.0 - 180.0 * (((u - 0.76) / 0.24) ** 1.15)

    temp_c = t_bad * (1.0 - f) + t_good * f

    # JEDEC JESD22-B112 FCBGA Warpage (2.6 vs 15 ppm/C CTE mismatch, Tg = 145 C):
    # Flat ~18 um at room temp, bows sharply past 150 C to +165 um at 245 C peak!
    w_therm = 18.0 + 147.0 * (clamp((temp_c - 125.0) / 120.0, 0.0, 1.0) ** 1.45)
    # Balanced stackup / controlled warpage improves slightly; main fix is paste + N2 + RTS!
    warp_um = w_therm * (1.0 - 0.22 * f)

    # Remaining Active Flux Capacity (%):
    # Long-soak air boils off activators during 175-200 C soak -> only 14% left by 217 C peak!
    # RTS + Anti-HiP flux preserves 74% active capacity right through 245 C peak!
    flux_bad = 100.0 - 86.0 * smoothstep(0.18, 0.74, u)
    flux_good = 100.0 - 26.0 * smoothstep(0.25, 0.80, u)
    flux_pct = flux_bad * (1.0 - f) + flux_good * f

    # Tin-Oxide (SnO2) Shell Thickness (nm) on exposed molten ball & paste:
    # Air (210,000 ppm O2) + exhausted flux -> 14.2 nm stubborn SnO2 shell!
    # N2 (<500 ppm O2) + active flux -> < 0.8 nm clean bright molten tin!
    ox_bad = 1.2 + 13.0 * smoothstep(0.35, 0.82, u)
    ox_good = 0.6 + 0.3 * smoothstep(0.45, 0.82, u)
    sno2_nm = ox_bad * (1.0 - f) + ox_good * f

    # Effective Ball-to-Paste Separation Air Gap (um):
    # Baseline paste dome = 105 um -> lifted >105 um opens 60 um air gap!
    # Fixed (+15% corner overprint -> 128 um tall molten dome) bridges the 128 um peak lift -> 0 um gap!
    paste_h = 105.0 * (1.0 - f) + 132.0 * f
    gap_um = max(0.0, warp_um - paste_h)
    return temp_c, warp_um, flux_pct, sno2_nm, gap_um


# Precompute static 64-point Reflow & Warpage/Flux curves for zero-overhead HUD plotting!
_U_GRID = [i / 63.0 for i in range(64)]
_CURVE_BAD  = [reflow_state(u, 0.0) for u in _U_GRID]
_CURVE_GOOD = [reflow_state(u, 1.0) for u in _U_GRID]

_BOKEH_SEEDS = []
_rb = np.random.default_rng(1505)
for _ in range(18):
    _BOKEH_SEEDS.append((
        float(_rb.uniform(40, W - 40)),
        float(_rb.uniform(80, H - 120)),
        float(_rb.uniform(-7, 7)),
        float(_rb.uniform(-11, -3)),
        float(_rb.uniform(3.0, 9.0)),
    ))

_O2_SEEDS = []
_ro = np.random.default_rng(1515)
for _ in range(20):
    _O2_SEEDS.append((
        float(_ro.uniform(0.0, 1.0)),
        float(_ro.uniform(-1.0, 1.0)),
        float(_ro.uniform(0.6, 1.3)),
        1 if _ro.random() > 0.5 else -1,
    ))


# -----------------------------------------------------------------------------
# FONTS & SCENE LOADER
# -----------------------------------------------------------------------------
def load_fonts():
    return {
        "brand":   ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 34),
        "tag":     ImageFont.truetype("/tmp/ttf/JetBrainsMono-Medium.ttf", 19),
        "hud_t":   ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 22),
        "hud_lbl": ImageFont.truetype("/tmp/ttf/JetBrainsMono-Medium.ttf", 17),
        "hud_val": ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 30),
        "card_t":  ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 24),
        "card_s":  ImageFont.truetype("/tmp/ttf/JetBrainsMono-Medium.ttf", 17),
        "card_xs": ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 15),
        "sub":     ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 31),
        "rule_h":  ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 34),
        "rule_b":  ImageFont.truetype("/tmp/ttf/Inter-Medium.ttf", 24),
        "rule_m":  ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 21),
        "outro_b": ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 44),
        "outro_s": ImageFont.truetype("/tmp/ttf/JetBrainsMono-Medium.ttf", 19),
    }


def load_cover(path: Path) -> Image.Image:
    im = Image.open(path).convert("RGB")
    iw, ih = im.size
    sc = max(W / iw, H / ih)
    nw, nh = int(round(iw * sc)), int(round(ih * sc))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    x0, y0 = (nw - W) // 2, (nh - H) // 2
    return im.crop((x0, y0, x0 + W, y0 + H))


def build_warpage_lift_layers(s2_img: Image.Image):
    """
    Separates hip_s2_xsec_hip_defect.png cleanly along the REAL photographed curved
    Head-in-Pillow oxide seam so Act 2 can physically lift the upper BT substrate +
    copper pad + BGA ball ('Head') upward by up to 44 px during 180-245 C warpage,
    opening a real dark cavity gap above the stationary solder-paste 'Pillow'!
    """
    src = np.asarray(s2_img, dtype=np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

    # Exact curved oxide separation boundary y_seam(x):
    # At center x=540, seam is at y=1089; curves up along the bottom arc of the 428px sphere!
    # Sphere center ~(540, 882), radius ~208 -> bottom arc y = 882 + sqrt(max(0, 208^2 - (x-540)^2))
    dx_c = xx - 540.0
    ball_arc = 882.0 + np.sqrt(np.maximum(0.0, 207.0 * 207.0 - np.minimum(207.0 * 207.0, dx_c * dx_c)))
    # Outside the ball (|x-540| > 195), split cleanly through the empty dark epoxy cavity at y=975!
    seam_y = np.where(np.abs(dx_c) < 192.0, ball_arc, 975.0)
    # Smooth seam transition across the shoulder
    k11 = np.ones(11, dtype=np.float32) / 11.0
    seam_1d = np.convolve(np.pad(seam_y[0], 5, mode="edge"), k11, mode="valid")

    # Upper moving assembly mask (top substrate + top copper pad + round BGA ball!)
    upper_m = np.clip((seam_1d[None, :] - yy) / 2.5, 0.0, 1.0)
    # Restrict upper lift to y in [580 .. 1105] so top studio black stays untouched
    upper_m *= np.clip((yy - 560.0) / 10.0, 0.0, 1.0)

    # Clean dark epoxy background fill revealed behind the lifted upper assembly
    ep_l = src[760:1120, 35:130].mean(axis=(0, 1))
    ep_r = src[760:1120, 950:1045].mean(axis=(0, 1))
    ep_col = 0.5 * (ep_l + ep_r)  # ~ (32, 34, 34) dark mounting epoxy
    lower_bg = src.copy()
    # Replace upper assembly footprint in stationary lower plate with dark epoxy (in cavity y>=650) or black (y<650)
    cav_fill = np.where((yy >= 660.0)[:, :, None], ep_col[None, None, :], np.array([[[2.0, 3.0, 5.0]]], dtype=np.float32))
    lower_bg = lower_bg * (1.0 - upper_m[:, :, None]) + cav_fill * upper_m[:, :, None]

    return lower_bg.astype(np.uint8), src.astype(np.uint8), (upper_m * 255.0).astype(np.uint8), seam_1d


def render_warped_s2(lower_bg: np.ndarray, upper_src: np.ndarray, upper_mask_u8: np.ndarray, lift_px: float) -> Image.Image:
    """Physically shifts the real photographed top BGA substrate + ball upward by lift_px (0..46 px)!"""
    if lift_px < 0.5:
        return Image.fromarray(upper_src)
    dy = int(round(clamp(lift_px, 0.0, 58.0)))
    out = lower_bg.astype(np.float32)
    # Shift upper_src and upper_mask upward by dy pixels!
    u_src = np.zeros_like(upper_src, dtype=np.float32)
    u_msk = np.zeros((H, W, 1), dtype=np.float32)
    u_src[:-dy] = upper_src[dy:].astype(np.float32)
    u_msk[:-dy, :, 0] = upper_mask_u8[dy:].astype(np.float32) * (1.0 / 255.0)
    out = out * (1.0 - u_msk) + u_src * u_msk
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def load_all_scenes():
    s2 = load_cover(SCENES_DIR / "hip_s2_xsec_hip_defect.png")
    lower_bg, upper_src, upper_m, seam_1d = build_warpage_lift_layers(s2)
    return {
        "s1_bga":    load_cover(SCENES_DIR / "hip_s1_oblique_bga.png"),
        "s2_hip":    s2,
        "s3_xray":   load_cover(SCENES_DIR / "hip_s3_xray_2d_vs_3d.png"),
        "s4_good":   load_cover(SCENES_DIR / "hip_s4_xsec_coalesced.png"),
        "s5_hero":   load_cover(SCENES_DIR / "hip_s5_hero_bga_pcb.png"),
        "lower_bg":  lower_bg,
        "upper_src": upper_src,
        "upper_m":   upper_m,
        "seam_1d":   seam_1d,
    }


def make_vignette_mask() -> np.ndarray:
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - W * 0.5) / (W * 0.56)
    ny = (yy - H * 0.50) / (H * 0.54)
    r2 = nx * nx + ny * ny
    vig = np.clip(1.0 - 0.28 * np.maximum(0.0, r2 - 0.40), 0.58, 1.0)
    return vig[:, :, None]


def cam_transform(img: Image.Image, zoom: float = 1.0, dx: float = 0.0, dy: float = 0.0) -> Image.Image:
    if abs(zoom - 1.0) < 1e-4 and abs(dx) < 0.25 and abs(dy) < 0.25:
        return img.copy()
    nw = max(W, int(round(W * zoom)))
    nh = max(H, int(round(H * zoom)))
    res = img.resize((nw, nh), Image.Resampling.BILINEAR)
    cx = (nw - W) * 0.5 - dx
    cy = (nh - H) * 0.5 - dy
    x0 = int(clamp(round(cx), 0, max(0, nw - W)))
    y0 = int(clamp(round(cy), 0, max(0, nh - H)))
    return res.crop((x0, y0, x0 + W, y0 + H))


def pt_cam(x: float, y: float, zoom: float, dx: float, dy: float):
    return (x - W * 0.5) * zoom + W * 0.5 + dx, (y - H * 0.5) * zoom + H * 0.5 + dy


# -----------------------------------------------------------------------------
# AUDIO MASTERING (voice-00 + dark cleanroom synth bed + zero-NaN cinema SFX)
# -----------------------------------------------------------------------------
def _read_wav_mono_f32(path: Path) -> np.ndarray:
    tmp = BUILD_DIR / f"resamp_{path.stem}.wav"
    subprocess.run(
        [FFMPEG, "-y", "-loglevel", "error", "-i", str(path), "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(tmp)],
        check=True,
    )
    with wave.open(str(tmp), "rb") as w:
        raw = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    return raw.astype(np.float32) / 32768.0


def _mix_in(buf: np.ndarray, sig: np.ndarray, t_sec: float, gain: float = 1.0):
    i0 = int(round(t_sec * SR))
    if i0 >= len(buf) or i0 + len(sig) <= 0:
        return
    s0 = max(0, -i0)
    d0 = max(0, i0)
    n = min(len(sig) - s0, len(buf) - d0)
    if n > 0:
        buf[d0:d0 + n] += sig[s0:s0 + n] * gain


def _synth_optical_whoosh(dur: float = 0.88, f0: float = 150.0, f1: float = 1080.0) -> np.ndarray:
    n = int(dur * SR)
    tt = np.linspace(0.0, dur, n, dtype=np.float32)
    u = tt / dur
    env = np.maximum(0.0, np.sin(np.pi * u)) ** 1.6
    rng = np.random.default_rng(int(f0 * 29 + f1))
    noise = rng.standard_normal(n).astype(np.float32)
    k = np.ones(19, dtype=np.float32) / 19.0
    sm = np.convolve(np.convolve(noise, k, mode="same"), k, mode="same")
    ph = 2.0 * np.pi * np.cumsum(f0 + (f1 - f0) * (u ** 1.3)) / SR
    tone = 0.30 * np.sin(ph) + 0.14 * np.sin(0.5 * ph)
    return (0.65 * sm + tone) * env


def _synth_sub_impact(dur: float = 0.55, f_hi: float = 115.0, f_lo: float = 36.0) -> np.ndarray:
    n = int(dur * SR)
    tt = np.linspace(0.0, dur, n, dtype=np.float32)
    f = f_lo + (f_hi - f_lo) * np.exp(-tt * 10.5)
    ph = 2.0 * np.pi * np.cumsum(f) / SR
    env = np.minimum(1.0, tt / 0.008) * np.exp(-tt * 5.2)
    return (np.sin(ph) + 0.25 * np.sin(2.0 * ph)) * env


def _synth_radar_ping(dur: float = 0.32, freq: float = 980.0) -> np.ndarray:
    n = int(dur * SR)
    tt = np.linspace(0.0, dur, n, dtype=np.float32)
    env = np.minimum(1.0, tt / 0.005) * np.exp(-tt * 12.5)
    return (0.6 * np.sin(2.0 * np.pi * freq * tt) + 0.4 * np.sin(2.0 * np.pi * (freq * 1.5) * tt)) * env


def _synth_laser_sweep(dur: float = 2.6) -> np.ndarray:
    n = int(dur * SR)
    tt = np.linspace(0.0, dur, n, dtype=np.float32)
    u = tt / dur
    env = np.maximum(0.0, np.sin(np.pi * u)) ** 0.75
    f = 340.0 + 1060.0 * (u ** 1.25)
    ph = 2.0 * np.pi * np.cumsum(f) / SR
    return (0.45 * np.sin(ph) + 0.25 * np.sin(2.0 * ph) + 0.14 * np.sin(3.0 * ph)) * env


def _synth_lock_chord(dur: float = 2.3) -> np.ndarray:
    n = int(dur * SR)
    tt = np.linspace(0.0, dur, n, dtype=np.float32)
    env = np.minimum(1.0, tt / 0.045) * np.exp(-tt * 1.35)
    sig = np.zeros(n, dtype=np.float32)
    for freq, amp in [(261.63, 0.30), (329.63, 0.26), (392.00, 0.24), (493.88, 0.18), (587.33, 0.15)]:
        sig += amp * np.sin(2.0 * np.pi * freq * tt)
    return sig * env


def _synth_ui_tick() -> np.ndarray:
    n = int(0.055 * SR)
    tt = np.linspace(0.0, 0.055, n, dtype=np.float32)
    env = np.exp(-tt * 75.0)
    return (0.65 * np.sin(2.0 * np.pi * 1440.0 * tt) + 0.35 * np.sin(2.0 * np.pi * 2880.0 * tt)) * env


def build_audio_master() -> Path:
    n_tot = int(round(DURATION * SR))
    vo = np.zeros(n_tot, dtype=np.float32)
    for t0, path in VO_CLIPS:
        _mix_in(vo, _read_wav_mono_f32(path), t0, 1.0)

    tt = np.arange(n_tot, dtype=np.float32) / SR
    bed = np.zeros(n_tot, dtype=np.float32)
    for f, a, fm in [(55.00, 0.30, 0.08), (110.00, 0.24, 0.11), (164.81, 0.17, 0.14), (220.00, 0.12, 0.18), (277.18, 0.08, 0.22)]:
        lfo = 0.72 + 0.28 * np.sin(2.0 * np.pi * fm * tt + f * 0.04)
        bed += a * lfo * np.sin(2.0 * np.pi * f * tt)
    bed *= np.minimum(1.0, tt / 1.5) * np.clip((DURATION - tt) / 2.2, 0.0, 1.0)

    hop = 480
    rms_ds = np.sqrt(np.maximum(1e-8, np.convolve(vo * vo, np.ones(hop * 8, dtype=np.float32) / (hop * 8), mode="same")))
    duck = 1.0 - 0.48 * np.clip(rms_ds / 0.045, 0.0, 1.0)
    bed_ducked = bed * duck * 0.072

    sfx = np.zeros(n_tot, dtype=np.float32)
    # Act 1: Day 1 test pass ping -> Week 3 field crash sub-impact
    _mix_in(sfx, _synth_radar_ping(0.28, 860.0), 3.60, 0.13)
    _mix_in(sfx, _synth_sub_impact(0.55, 118.0, 38.0), 9.40, 0.21)
    # Transition 1 (dolly_dive @ 23.05 s)
    _mix_in(sfx, _synth_optical_whoosh(0.92, 145.0, 1150.0), 22.63, 0.18)
    # Act 2: Warpage peak lift + cooling cold-seam press
    _mix_in(sfx, _synth_sub_impact(0.50, 96.0, 34.0), 43.00, 0.16)
    _mix_in(sfx, _synth_sub_impact(0.45, 88.0, 36.0), 62.00, 0.14)
    # Transition 2 (pull_glide @ 70.50 s)
    _mix_in(sfx, _synth_optical_whoosh(0.92, 920.0, 210.0), 70.08, 0.18)
    # Act 3: 55 deg AXI peanut defect lock-on ping
    _mix_in(sfx, _synth_radar_ping(0.30, 1120.0), 87.20, 0.16)
    # Transition 3 (focus_zoom @ 97.90 s)
    _mix_in(sfx, _synth_optical_whoosh(0.92, 175.0, 1080.0), 97.48, 0.18)
    # Act 4: Recipe UI clicks + Emerald Laser Reflow Recovery (107.0 .. 109.8 s) + IMC lock chord!
    _mix_in(sfx, _synth_ui_tick(), 102.00, 0.18)
    _mix_in(sfx, _synth_ui_tick(), 104.50, 0.18)
    _mix_in(sfx, _synth_laser_sweep(2.70), 107.00, 0.17)
    _mix_in(sfx, _synth_lock_chord(2.30), 110.20, 0.18)
    _mix_in(sfx, _synth_lock_chord(2.00), 129.00, 0.14)
    # Transition 4 (tilt_bloom @ 141.40 s)
    _mix_in(sfx, _synth_optical_whoosh(0.95, 220.0, 880.0), 140.98, 0.17)
    # Act 5: Design Rule bullet ticks + Golden Sonar Outro chord
    for bt in (143.00, 144.50, 146.00, 147.50):
        _mix_in(sfx, _synth_ui_tick(), bt, 0.14)
    _mix_in(sfx, _synth_lock_chord(2.80), T_OUTRO_0, 0.15)

    sfx_r = np.roll(sfx, int(0.006 * SR))
    bed_r = np.roll(bed_ducked, int(0.011 * SR))
    left = np.nan_to_num(np.clip(vo * 0.92 + bed_ducked + sfx, -0.98, 0.98), nan=0.0)
    right = np.nan_to_num(np.clip(vo * 0.92 + bed_r + sfx_r, -0.98, 0.98), nan=0.0)

    raw_wav = BUILD_DIR / "master_raw.wav"
    st = np.stack([left, right], axis=1)
    pcm = (st * 32767.0).astype(np.int16)
    with wave.open(str(raw_wav), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())

    out_wav = BUILD_DIR / "master_broadcast.wav"
    af = (
        "loudnorm=I=-14.0:TP=-1.8:LRA=7.0,"
        "alimiter=limit=0.79:attack=0.5:release=50:level=disabled"
    )
    subprocess.run(
        [FFMPEG, "-y", "-loglevel", "error", "-i", str(raw_wav), "-af", af, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(out_wav)],
        check=True,
    )
    return out_wav


# -----------------------------------------------------------------------------
# QUARTER-RES OPTICAL BLOOM & STRIP-ACCELERATED COMPOSITING
# -----------------------------------------------------------------------------
def glow_circle(gdraw, x: float, y: float, r: float, col, strength: float = 0.5):
    if strength <= 0.01 or r <= 1.0:
        return
    qx, qy, qr = x * 0.25, y * 0.25, max(1.5, r * 0.25)
    gdraw.ellipse((qx - qr, qy - qr, qx + qr, qy + qr), fill=(col[0], col[1], col[2], int(clamp(strength) * 255)))


def glow_line(gdraw, p0, p1, col, width: float = 8.0, strength: float = 0.5):
    if strength <= 0.01:
        return
    gdraw.line(
        [(p0[0] * 0.25, p0[1] * 0.25), (p1[0] * 0.25, p1[1] * 0.25)],
        fill=(col[0], col[1], col[2], int(clamp(strength) * 255)),
        width=max(1, int(round(width * 0.25))),
    )


def glow_polyline(gdraw, pts, col, width: float = 6.0, strength: float = 0.45):
    if strength <= 0.01 or len(pts) < 2:
        return
    qpts = [(p[0] * 0.25, p[1] * 0.25) for p in pts]
    gdraw.line(qpts, fill=(col[0], col[1], col[2], int(clamp(strength) * 255)), width=max(1, int(round(width * 0.25))))


def composite_glow_and_ov(base_rgb: Image.Image, ov_rgba: Image.Image, glow_q: Image.Image, vig: np.ndarray | None) -> Image.Image:
    g_soft = glow_q.filter(ImageFilter.GaussianBlur(radius=7.5)).resize((W, H), Image.Resampling.BILINEAR)
    g_core = glow_q.filter(ImageFilter.GaussianBlur(radius=2.2)).resize((W, H), Image.Resampling.BILINEAR)

    b_arr = np.array(base_rgb, dtype=np.float32, copy=True)
    if vig is not None:
        b_arr *= vig
    gs = np.asarray(g_soft, dtype=np.float32)
    b_arr += gs[:, :, :3] * (gs[:, :, 3:4] * (0.78 / 255.0))
    gc = np.asarray(g_core, dtype=np.float32)
    b_arr += gc[:, :, :3] * (gc[:, :, 3:4] * (0.56 / 255.0))
    np.clip(b_arr, 0.0, 255.0, out=b_arr)

    ov = np.asarray(ov_rgba, dtype=np.float32)
    oa = ov[:, :, 3:4] * (1.0 / 255.0)
    b_arr *= (1.0 - oa)
    b_arr += ov[:, :, :3] * oa
    np.clip(b_arr, 0.0, 255.0, out=b_arr)
    return Image.fromarray(b_arr.astype(np.uint8))


def composite_chrome_strips(world: Image.Image, ov_g: Image.Image, gq: Image.Image) -> Image.Image:
    out = world.copy()
    g_soft = gq.filter(ImageFilter.GaussianBlur(radius=7.5)).resize((W, H), Image.Resampling.BILINEAR)
    g_core = gq.filter(ImageFilter.GaussianBlur(radius=2.2)).resize((W, H), Image.Resampling.BILINEAR)
    for y0, y1 in ((0, 160), (1500, 1760)):
        box = (0, y0, W, y1)
        b_arr = np.array(out.crop(box), dtype=np.float32)
        gs = np.asarray(g_soft.crop(box), dtype=np.float32)
        b_arr += gs[:, :, :3] * (gs[:, :, 3:4] * (0.78 / 255.0))
        gc = np.asarray(g_core.crop(box), dtype=np.float32)
        b_arr += gc[:, :, :3] * (gc[:, :, 3:4] * (0.56 / 255.0))
        np.clip(b_arr, 0.0, 255.0, out=b_arr)
        ov = np.asarray(ov_g.crop(box), dtype=np.float32)
        oa = ov[:, :, 3:4] * (1.0 / 255.0)
        b_arr *= (1.0 - oa)
        b_arr += ov[:, :, :3] * oa
        np.clip(b_arr, 0.0, 255.0, out=b_arr)
        out.paste(Image.fromarray(b_arr.astype(np.uint8)), (0, y0))
    return out


def apply_chroma_aberration(img: Image.Image, shift_px: int) -> Image.Image:
    if shift_px <= 0:
        return img
    arr = np.asarray(img)
    out = arr.copy()
    out[:, shift_px:, 0] = arr[:, :-shift_px, 0]
    out[:, :-shift_px, 2] = arr[:, shift_px:, 2]
    return Image.fromarray(out)


# -----------------------------------------------------------------------------
# DUAL-PANEL HUD: REFLOW PROFILE T(t) + WARPAGE W(T) & ACTIVE FLUX CAPACITY!
# -----------------------------------------------------------------------------
def draw_reflow_warpage_hud(
    draw: ImageDraw.ImageDraw,
    gdraw: ImageDraw.ImageDraw,
    fonts,
    u_cycle: float,
    is_fixed: float,
    title: str,
    alpha: float = 1.0,
):
    if alpha <= 0.01:
        return
    temp_c, warp_um, flux_pct, sno2_nm, gap_um = reflow_state(u_cycle, is_fixed)
    ok = (is_fixed >= 0.5)
    col = C_EMERALD if ok else (C_CRIMSON if (warp_um > 100.0 or sno2_nm > 6.0) else C_AMBER)

    x0, y0, x1, y1 = 468, 118, 1036, 474
    draw.rounded_rectangle((x0, y0, x1, y1), radius=14,
                           fill=(*C_PANEL, int(236 * alpha)), outline=(*col, int(205 * alpha)), width=2)
    glow_line(gdraw, (x0 + 24, y0), (x1 - 24, y0), col, width=8, strength=0.22 * alpha)

    draw.text((x0 + 18, y0 + 12), f"REFLOW SIM · {title}", font=fonts["hud_lbl"], fill=(*C_GOLD, int(240 * alpha)))
    st_txt = "FUSED" if ok else "HiP RISK"
    st_bg = (14, 60, 42, int(238 * alpha)) if ok else (78, 18, 28, int(238 * alpha))
    draw.rounded_rectangle((x1 - 114, y0 + 8, x1 - 14, y0 + 34), radius=6, fill=st_bg, outline=(*col, int(230 * alpha)), width=1)
    sw_t = draw.textlength(st_txt, font=fonts["card_xs"])
    draw.text((x1 - 64 - sw_t * 0.5, y0 + 12), st_txt, font=fonts["card_xs"], fill=(*col, int(252 * alpha)))

    # UPPER PLOT: Reflow Temperature T(t) (20..265 C) + 217 C SAC305 Liquidus line!
    px0, py0, px1, py1 = x0 + 18, y0 + 44, x1 - 18, y0 + 166
    pw, ph = px1 - px0, py1 - py0
    draw.rounded_rectangle((px0, py0, px1, py1), radius=8, fill=(6, 10, 18, int(232 * alpha)), outline=(34, 46, 66, int(190 * alpha)), width=1)

    y_top_p, y_bot_p = py0 + 22, py1 - 14
    y_span = y_bot_p - y_top_p

    # 217 C SAC305 Liquidus horizontal threshold
    y_liq = y_bot_p - ((217.0 - 20.0) / 245.0) * y_span
    draw.line([(px0 + 4, y_liq), (px1 - 4, y_liq)], fill=(*C_GOLD, int(140 * alpha)), width=1)
    draw.text((px0 + 8, y_liq - 16), "217°C SAC305 LIQUIDUS", font=fonts["card_xs"], fill=(*C_GOLD, int(205 * alpha)))

    # Plot ghost RTS curve + active profile
    pts_g = [(px0 + u * pw, y_bot_p - clamp((st[0] - 20.0) / 245.0, 0.0, 1.0) * y_span) for u, st in zip(_U_GRID, _CURVE_GOOD)]
    pts_b = [(px0 + u * pw, y_bot_p - clamp((st[0] - 20.0) / 245.0, 0.0, 1.0) * y_span) for u, st in zip(_U_GRID, _CURVE_BAD)]
    if ok:
        draw.line(pts_b, fill=(*C_CRIMSON, int(90 * alpha)), width=1)
        draw.line(pts_g, fill=(*C_EMERALD, int(225 * alpha)), width=2)
        glow_polyline(gdraw, pts_g, C_EMERALD, width=4.5, strength=0.22 * alpha)
    else:
        draw.line(pts_g, fill=(*C_EMERALD, int(95 * alpha)), width=1)
        draw.line(pts_b, fill=(*C_AMBER, int(225 * alpha)), width=2)
        glow_polyline(gdraw, pts_b, C_AMBER, width=4.5, strength=0.22 * alpha)

    dot_x = px0 + clamp(u_cycle, 0.0, 1.0) * pw
    dot_y = y_bot_p - clamp((temp_c - 20.0) / 245.0, 0.0, 1.0) * y_span
    draw.ellipse((dot_x - 5.5, dot_y - 5.5, dot_x + 5.5, dot_y + 5.5), fill=(*C_WHITE, int(252 * alpha)), outline=(*col, int(252 * alpha)), width=2)
    glow_circle(gdraw, dot_x, dot_y, 24, col, 0.50 * alpha)

    t_lbl = f"T = {temp_c:5.1f}°C"
    tw_l = draw.textlength(t_lbl, font=fonts["card_xs"])
    draw.text((px1 - tw_l - 8, py0 + 5), t_lbl, font=fonts["card_xs"], fill=(*C_WHITE, int(235 * alpha)))

    # LOWER PLOT: Corner Warpage W(T) (crimson/amber) + Remaining Active Flux % (cyan/emerald)!
    sx0, sy0, sx1, sy1 = x0 + 18, y0 + 178, x1 - 18, y0 + 288
    sw, sh = sx1 - sx0, sy1 - sy0
    draw.rounded_rectangle((sx0, sy0, sx1, sy1), radius=8, fill=(6, 10, 18, int(232 * alpha)), outline=(34, 46, 66, int(190 * alpha)), width=1)

    wy_top, wy_bot = sy0 + 24, sy1 - 10
    wy_sp = wy_bot - wy_top

    # 100 um JEDEC JESD22-B112 Warpage Threshold
    y_jedec = wy_bot - (100.0 / 185.0) * wy_sp
    draw.line([(sx0 + 4, y_jedec), (sx1 - 4, y_jedec)], fill=(*C_MUTED, int(115 * alpha)), width=1)

    src_c = _CURVE_GOOD if ok else _CURVE_BAD
    w_pts = [(sx0 + u * sw, wy_bot - clamp(st[1] / 185.0, 0.0, 1.0) * wy_sp) for u, st in zip(_U_GRID, src_c)]
    f_pts = [(sx0 + u * sw, wy_bot - clamp(st[2] / 100.0, 0.0, 1.0) * wy_sp) for u, st in zip(_U_GRID, src_c)]
    draw.line(w_pts, fill=(*(C_AMBER if ok else C_CRIMSON), int(220 * alpha)), width=2)
    draw.line(f_pts, fill=(*(C_EMERALD if ok else C_CYAN), int(220 * alpha)), width=2)
    glow_polyline(gdraw, w_pts, C_AMBER if ok else C_CRIMSON, width=4.0, strength=0.18 * alpha)
    glow_polyline(gdraw, f_pts, C_EMERALD if ok else C_CYAN, width=4.0, strength=0.18 * alpha)

    # Vertical time cursor + live dots
    cx_p = sx0 + clamp(u_cycle, 0.0, 1.0) * sw
    draw.line([(cx_p, sy0 + 22), (cx_p, sy1 - 4)], fill=(*C_WHITE, int(90 * alpha)), width=1)
    wy_d = wy_bot - clamp(warp_um / 185.0, 0.0, 1.0) * wy_sp
    fy_d = wy_bot - clamp(flux_pct / 100.0, 0.0, 1.0) * wy_sp
    draw.ellipse((cx_p - 4.5, wy_d - 4.5, cx_p + 4.5, wy_d + 4.5), fill=(*C_WHITE, int(252 * alpha)), outline=(*(C_AMBER if ok else C_CRIMSON), int(252 * alpha)), width=2)
    draw.ellipse((cx_p - 4.5, fy_d - 4.5, cx_p + 4.5, fy_d + 4.5), fill=(*C_WHITE, int(252 * alpha)), outline=(*(C_EMERALD if ok else C_CYAN), int(252 * alpha)), width=2)

    draw.text((sx0 + 8, sy0 + 5), "WARPAGE (µm)  vs  ACTIVE FLUX (%)", font=fonts["card_xs"], fill=(*C_MUTED, int(225 * alpha)))
    rl_j = "JEDEC 100µm"
    rj_w = draw.textlength(rl_j, font=fonts["card_xs"])
    draw.text((sx1 - rj_w - 8, sy0 + 5), rl_j, font=fonts["card_xs"], fill=(*C_AMBER, int(205 * alpha)))

    # BOTTOM 3 KPI METRICS
    my = y0 + 297
    draw.text((x0 + 18, my), "CORNER LIFT", font=fonts["card_xs"], fill=(*C_MUTED, int(215 * alpha)))
    wcol = C_EMERALD if ok else (C_CRIMSON if warp_um > 100 else C_AMBER)
    draw.text((x0 + 18, my + 18), f"+{warp_um:3.0f} µm", font=fonts["hud_val"], fill=(*wcol, int(252 * alpha)))

    draw.text((x0 + 204, my), "ACTIVE FLUX", font=fonts["card_xs"], fill=(*C_MUTED, int(215 * alpha)))
    fcol = C_EMERALD if flux_pct > 55 else (C_AMBER if flux_pct > 30 else C_CRIMSON)
    draw.text((x0 + 204, my + 18), f"{flux_pct:3.0f}%", font=fonts["hud_val"], fill=(*fcol, int(252 * alpha)))

    draw.text((x0 + 368, my), "SnO2 OXIDE", font=fonts["card_xs"], fill=(*C_MUTED, int(215 * alpha)))
    ocol = C_EMERALD if sno2_nm < 2.0 else C_CRIMSON
    draw.text((x0 + 368, my + 18), f"{sno2_nm:4.1f} nm", font=fonts["hud_val"], fill=(*ocol, int(252 * alpha)))


# -----------------------------------------------------------------------------
# SHARED UI COMPONENTS
# -----------------------------------------------------------------------------
def draw_layer_switcher(draw, gdraw, fonts, tabs, active_idx, alpha=1.0):
    if alpha <= 0.01:
        return
    x, y = 44, 124
    for i, (label, col) in enumerate(tabs):
        tw = int(draw.textlength(label, font=fonts["card_xs"])) + 24
        act = (i == active_idx)
        bg = (16, 26, 40, int(235 * alpha)) if act else (9, 14, 24, int(185 * alpha))
        bd = (*col, int(242 * alpha)) if act else (52, 66, 88, int(160 * alpha))
        tc = (*col, int(252 * alpha)) if act else (*C_MUTED, int(195 * alpha))
        draw.rounded_rectangle((x, y, x + tw, y + 32), radius=7, fill=bg, outline=bd, width=(2 if act else 1))
        draw.text((x + 12, y + 7), label, font=fonts["card_xs"], fill=tc)
        if act:
            glow_line(gdraw, (x + 8, y + 16), (x + tw - 8, y + 16), col, width=10, strength=0.22 * alpha)
        x += tw + 9


def draw_callout(draw, gdraw, fonts, anchor, box_xy, title, sub, col, alpha=1.0):
    if alpha <= 0.01:
        return
    sc = ease_out_back(clamp(alpha * 1.15, 0.0, 1.0))
    ax, ay = anchor
    bx, by = box_xy
    max_bw = 412 if (by < 490 and bx < 460) else 480
    bw = max(int(draw.textlength(title, font=fonts["card_t"])), int(draw.textlength(sub, font=fonts["card_s"]))) + 38
    bw = max(250, min(max_bw, bw))
    bh = 74
    by_eff = by + (1.0 - sc) * 14.0

    lx = bx + bw * 0.5
    ly = by_eff + bh if ay > by_eff + bh * 0.5 else by_eff
    mid_y = (ly + ay) * 0.5
    draw.line([(ax, ay), (ax, mid_y), (lx, ly)], fill=(*col, int(215 * alpha)), width=2)
    draw.ellipse((ax - 6, ay - 6, ax + 6, ay + 6), fill=(*C_WHITE, int(252 * alpha)), outline=(*col, int(252 * alpha)), width=2)
    glow_circle(gdraw, ax, ay, 24, col, 0.45 * alpha)

    draw.rounded_rectangle((bx, by_eff, bx + bw, by_eff + bh), radius=10,
                           fill=(*C_PANEL, int(238 * alpha)), outline=(*col, int(225 * alpha)), width=2)
    draw.rectangle((bx + 2, by_eff + 10, bx + 6, by_eff + bh - 10), fill=(*col, int(248 * alpha)))
    draw.text((bx + 18, by_eff + 11), title, font=fonts["card_t"], fill=(*C_WHITE, int(252 * alpha)))
    draw.text((bx + 18, by_eff + 43), sub, font=fonts["card_s"], fill=(*col, int(242 * alpha)))


def draw_sim_scrubber(draw, gdraw, fonts, label, progress, temp_c, warp_um, flux_pct, col, alpha=1.0):
    if alpha <= 0.01:
        return
    x0, y0, x1, y1 = 52, 1412, 1028, 1484
    draw.rounded_rectangle((x0, y0, x1, y1), radius=11,
                           fill=(*C_PANEL, int(232 * alpha)), outline=(*col, int(185 * alpha)), width=1)
    px, py = x0 + 20, y0 + 14
    draw.polygon([(px, py), (px, py + 14), (px + 12, py + 7)], fill=(*col, int(245 * alpha)))
    draw.text((x0 + 40, y0 + 12), f"{label}  T = {temp_c:5.1f}°C", font=fonts["card_xs"], fill=(*C_WHITE, int(238 * alpha)))
    draw.text((x0 + 412, y0 + 12), f"WARP: +{warp_um:3.0f} µm", font=fonts["card_xs"], fill=(*col, int(245 * alpha)))
    draw.text((x0 + 628, y0 + 12), f"FLUX: {flux_pct:3.0f}%", font=fonts["card_xs"], fill=(*C_GOLD, int(235 * alpha)))
    draw.text((x0 + 812, y0 + 12), "0.80mm FCBGA", font=fonts["card_xs"], fill=(*C_MUTED, int(220 * alpha)))

    bx0, by, bx1 = x0 + 20, y0 + 52, x1 - 20
    draw.rounded_rectangle((bx0, by - 4, bx1, by + 4), radius=4, fill=(28, 38, 56, int(235 * alpha)))
    kx = bx0 + clamp(progress, 0.0, 1.0) * (bx1 - bx0)
    draw.rounded_rectangle((bx0, by - 4, max(bx0 + 6, kx), by + 4), radius=4, fill=(*col, int(242 * alpha)))
    draw.ellipse((kx - 8, by - 8, kx + 8, by + 8), fill=(*C_WHITE, int(252 * alpha)), outline=(*col, int(252 * alpha)), width=2)
    glow_circle(gdraw, kx, by, 26, col, 0.50 * alpha)


def draw_smt_workbench(draw, gdraw, fonts, is_fixed: bool, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    x0, y0, x1, y1 = 44, 174, 444, 474
    col = C_EMERALD if is_fixed else C_CYAN
    draw.rounded_rectangle((x0, y0, x1, y1), radius=13,
                           fill=(*C_PANEL, int(236 * alpha)), outline=(*col, int(205 * alpha)), width=2)
    draw.text((x0 + 16, y0 + 12), "SMT REFLOW · ANTI-HiP RECIPE", font=fonts["card_xs"], fill=(*C_GOLD, int(240 * alpha)))

    rows = [
        ("PROFILE",       "RTS 0.9°C/s (LINEAR)" if is_fixed else "LONG SOAK (120s)", is_fixed),
        ("ATMOSPHERE",    "N2 (<500 ppm O2)"     if is_fixed else "AIR (210k ppm O2)", is_fixed),
        ("CORNER PASTE",  "+15% OVERPRINT"       if is_fixed else "100% BASELINE",     is_fixed),
        ("IMC JOINT",     "2.8 µm Cu6Sn5 (100%)" if is_fixed else "0% COLD OXIDE",     is_fixed),
    ]
    ry = y0 + 44
    for lbl, val, good in rows:
        draw.line([(x0 + 14, ry), (x1 - 14, ry)], fill=(34, 46, 66, int(175 * alpha)), width=1)
        draw.text((x0 + 16, ry + 11), lbl, font=fonts["card_xs"], fill=(*C_MUTED, int(218 * alpha)))
        vc = C_EMERALD if good else C_CRIMSON
        vw = int(draw.textlength(val, font=fonts["card_xs"]))
        draw.text((x1 - 16 - vw, ry + 11), val, font=fonts["card_xs"], fill=(*vc, int(248 * alpha)))
        ry += 48

    by0, by1 = y1 - 50, y1 - 14
    bfill = (14, 62, 44, int(240 * alpha)) if is_fixed else (22, 34, 54, int(232 * alpha))
    bcol = C_EMERALD if is_fixed else C_CYAN
    draw.rounded_rectangle((x0 + 14, by0, x1 - 14, by1), radius=8, fill=bfill, outline=(*bcol, int(235 * alpha)), width=1)
    btxt = "REFLOW PASS · >3,000 CYCLES" if is_fixed else "APPLY RTS + N2 +15% PASTE"
    bw = int(draw.textlength(btxt, font=fonts["card_xs"]))
    draw.text(((x0 + x1 - bw) * 0.5, by0 + 10), btxt, font=fonts["card_xs"], fill=(*bcol, int(252 * alpha)))
    if is_fixed:
        glow_line(gdraw, (x0 + 40, (by0 + by1) * 0.5), (x1 - 40, (by0 + by1) * 0.5), C_EMERALD, width=16, strength=0.30 * alpha)


def draw_bokeh(draw, gdraw, t: float, col):
    for bx0, by0, vx, vy, r in _BOKEH_SEEDS:
        bx = (bx0 + vx * t) % W
        by = (by0 + vy * t) % H
        if 610 < by < 1330:
            continue
        al = int(28 + 20 * math.sin(t * 1.4 + bx0 * 0.02))
        draw.ellipse((bx - r, by - r, bx + r, by + r), fill=(*col, al))
        glow_circle(gdraw, bx, by, r * 2.8, col, 0.09)


def draw_global_chrome(draw, gdraw, fonts, t: float, accent_col):
    px0, py, px1 = 44, 24, W - 44
    draw.rounded_rectangle((px0, py - 2, px1, py + 2), radius=2, fill=(32, 42, 58, 210))
    u = clamp(t / DURATION, 0.0, 1.0)
    kx = px0 + u * (px1 - px0)
    draw.rounded_rectangle((px0, py - 2, max(px0 + 4, kx), py + 2), radius=2, fill=(*accent_col, 245))
    for s0, _ in SHOTS[1:]:
        tx = px0 + (s0 / DURATION) * (px1 - px0)
        draw.rectangle((tx - 1, py - 5, tx + 1, py + 5), fill=(88, 104, 128, 210))
    draw.ellipse((kx - 5, py - 5, kx + 5, py + 5), fill=(*C_WHITE, 255))
    glow_circle(gdraw, kx, py, 20, accent_col, 0.55)

    cx, cy = 62, 66
    draw.ellipse((cx - 13, cy - 13, cx + 13, cy + 13), outline=(*C_GOLD, 245), width=3)
    draw.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), fill=(*C_GOLD, 255))
    glow_circle(gdraw, cx, cy, 24, C_GOLD, 0.35)
    draw.text((86, 46), "SMTINSIDER", font=fonts["brand"], fill=(*C_WHITE, 250))
    draw.text((88, 86), "SMT RELIABILITY · BGA HiP", font=fonts["tag"], fill=(*C_GOLD, 232))


# -----------------------------------------------------------------------------
# SUBTITLES (100% synced to voice-00 clips!)
# -----------------------------------------------------------------------------
SUBTITLES = [
    # Act 1 (0.10 .. 22.64 s)
    (0.15,   7.50, [("Your 2,000-ball AI processor passed ", C_WHITE), ("100% of\n2D X-ray ", C_CYAN), ("and factory functional test on day one.", C_WHITE)]),
    (7.65,  14.80, [("Three weeks later in the server, ", C_WHITE), ("the board\ncrashes dead — ", C_CRIMSON), ("the scariest hidden SMT defect:", C_WHITE)]),
    (14.95, 22.55, [("Head-in-Pillow: ", C_CRIMSON), ("the corner BGA ball never fused,\njust resting in a ", C_WHITE), ("cold dimple on the paste.", C_AMBER)]),
    # Act 2 (23.45 .. 70.09 s)
    (23.55, 32.80, [("Silicon CTE is ", C_WHITE), ("2.6 ppm/°C ", C_CYAN), ("vs ", C_WHITE), ("15 ppm/°C\n", C_AMBER), ("for organic BGA substrate — ", C_WHITE), ("nearly 6× faster!", C_AMBER)]),
    (32.95, 42.80, [("Past 180°C, that mismatch bows the package —\nlifting corner balls ", C_WHITE), ("+165 µm out of the paste!", C_CRIMSON)]),
    (42.95, 52.80, [("A long soak in air ", C_WHITE), ("exhausts the flux ", C_AMBER), ("before\nSAC305 even melts at ", C_WHITE), ("217°C liquidus.", C_GOLD)]),
    (52.95, 61.50, [("Oxygen wraps both lifted ball and paste pillow\nin a stubborn ", C_WHITE), ("tin-oxide (SnO2) skin.", C_CRIMSON)]),
    (61.65, 70.00, [("On cooling, the oxidized ball presses into the\npillow — ", C_WHITE), ("concave dent, ZERO metallic fusion.", C_CRIMSON)]),
    # Act 3 (70.90 .. 97.45 s)
    (71.00, 79.40, [("Overhead ", C_WHITE), ("0° 2D X-ray ", C_CYAN), ("projects the ball straight\nonto the pad — looking ", C_WHITE), ("round and flawless.", C_EMERALD)]),
    (79.55, 88.20, [("Spring-loaded test pins ", C_WHITE), ("push the package down,\n", C_AMBER), ("squeezing the cold touch contact shut to boot!", C_WHITE)]),
    (88.35, 97.35, [("Only ", C_WHITE), ("55° oblique 3D AXI ", C_GOLD), ("or dye-and-pry exposes\nthe ", C_WHITE), ("peanut-shaped cold seam ", C_CRIMSON), ("underneath.", C_WHITE)]),
    # Act 4 (98.30 .. 140.95 s)
    (98.40, 107.80, [("Switch to a ", C_WHITE), ("linear Ramp-to-Spike profile ", C_EMERALD), ("+\nanti-HiP flux — keeping ", C_WHITE), (">70% flux alive ", C_GOLD), ("at 217°C.", C_WHITE)]),
    (107.95, 117.50, [("Purge the oven with ", C_WHITE), ("nitrogen (<500 ppm O2)\n", C_CYAN), ("to starve ", C_WHITE), ("SnO2 tin-oxide growth ", C_EMERALD), ("during lift.", C_WHITE)]),
    (117.65, 128.20, [("Overprint corner BGA apertures by ", C_WHITE), ("+15% paste\nvolume ", C_EMERALD), ("so taller molten domes bridge the gap.", C_WHITE)]),
    (128.35, 140.85, [("Surface tension snaps a ", C_WHITE), ("seamless SAC305 barrel\n", C_EMERALD), ("with continuous Cu6Sn5 IMC — ", C_WHITE), (">3,000 cycles PASS!", C_GOLD)]),
    # Act 5 (141.80 .. 155.92 s)
    (141.90, 148.60, [("The SMT law: Head-in-Pillow needs two culprits\n— ", C_WHITE), ("package warpage plus oxidation.", C_GOLD)]),
    (148.75, 155.85, [("Run ", C_WHITE), ("RTS + N2, ", C_EMERALD), ("boost corner paste, verify with\n", C_WHITE), ("3D AXI. ", C_CYAN), ("Follow ", C_WHITE), ("SMT Insider.", C_GOLD)]),
]


def draw_subtitle(draw, gdraw, fonts, t: float):
    active = None
    a = 0.0
    for t0, t1, segs in SUBTITLES:
        if t0 <= t <= t1:
            active = segs
            a = smoothstep(t0, t0 + 0.20, t) * (1.0 - smoothstep(t1 - 0.20, t1, t))
            break
    if active is None or a <= 0.01:
        return
    lines = [[]]
    for txt, col in active:
        for idx, p in enumerate(txt.split("\n")):
            if idx > 0:
                lines.append([])
            if p:
                lines[-1].append((p, col))
    font = fonts["sub"]
    line_ws = [sum(draw.textlength(p, font=font) for p, _ in ln) for ln in lines]
    max_w = max(line_ws) if line_ws else 200
    lh = 44
    box_w = min(W - 72, int(max_w) + 64)
    box_h = len(lines) * lh + 32
    x0 = (W - box_w) // 2
    y0 = 1550
    draw.rounded_rectangle((x0, y0, x0 + box_w, y0 + box_h), radius=16,
                           fill=(8, 13, 22, int(226 * a)), outline=(58, 74, 98, int(155 * a)), width=1)
    for li, ln in enumerate(lines):
        cx = (W - line_ws[li]) * 0.5
        cy = y0 + 16 + li * lh
        for p, col in ln:
            draw.text((cx, cy), p, font=font, fill=(*col, int(252 * a)))
            if col != C_WHITE:
                pw = draw.textlength(p, font=font)
                glow_line(gdraw, (cx + 8, cy + 18), (cx + pw - 8, cy + 18), col, width=14, strength=0.14 * a)
            cx += draw.textlength(p, font=font)


# -----------------------------------------------------------------------------
# ACT 5 DESIGN RULE CARD + GOLDEN SONAR OUTRO
# -----------------------------------------------------------------------------
def draw_rule_card(draw, gdraw, fonts, t: float, alpha: float = 1.0):
    a_card = smoothstep(141.85, 142.65, t) * (1.0 - smoothstep(T_OUTRO_0 - 0.35, T_OUTRO_0 + 0.15, t)) * alpha
    if a_card <= 0.01:
        return
    x0, y0, x1, y1 = 56, 176, W - 56, 684
    draw.rounded_rectangle((x0, y0, x1, y1), radius=18,
                           fill=(9, 14, 24, int(242 * a_card)), outline=(*C_GOLD, int(225 * a_card)), width=2)
    glow_line(gdraw, (x0 + 40, y0), (x1 - 40, y0), C_GOLD, width=10, strength=0.28 * a_card)

    sw_u = ((t - 142.2) * 0.36) % 1.4
    if sw_u < 1.0:
        sx = x0 + sw_u * (x1 - x0)
        poly = [(sx - 40, y0 + 4), (sx + 28, y0 + 4), (sx - 56, y1 - 4), (sx - 124, y1 - 4)]
        draw.polygon(poly, fill=(246, 214, 128, int(26 * a_card)))

    draw.rectangle((x0 + 26, y0 + 24, x0 + 32, y0 + 112), fill=(*C_GOLD, int(248 * a_card)))
    draw.text((x0 + 48, y0 + 24), "DESIGN RULE · BGA HEAD-IN-PILLOW (IPC-7095D)", font=fonts["card_xs"], fill=(*C_GOLD, int(240 * a_card)))
    draw.text((x0 + 48, y0 + 54), "Break Warpage AND Oxidation", font=fonts["rule_h"], fill=(*C_WHITE, int(252 * a_card)))

    bullets = [
        (142.75, "Run linear Ramp-to-Spike (0.9°C/s) + anti-HiP flux"),
        (144.20, "Purge reflow oven with N2 (<500 ppm O2) above 180°C"),
        (145.65, "Overprint corner BGA apertures +15% paste volume"),
        (147.10, "Qualify corners via 55° 3D AXI (never 0° 2D alone)"),
    ]
    by = y0 + 144
    for bt, txt in bullets:
        ab = smoothstep(bt, bt + 0.45, t) * a_card
        if ab > 0.01:
            dx_in = (1.0 - ease_out_back(ab)) * 18.0
            draw.ellipse((x0 + 46 + dx_in, by + 9, x0 + 58 + dx_in, by + 21), fill=(*C_EMERALD, int(250 * ab)))
            draw.text((x0 + 74 + dx_in, by), txt, font=fonts["rule_b"], fill=(*C_WHITE, int(246 * ab)))
        by += 54

    am = smoothstep(148.2, 149.0, t) * a_card
    if am > 0.01:
        my = y0 + 390
        draw.line([(x0 + 34, my - 16), (x1 - 34, my - 16)], fill=(46, 58, 78, int(195 * am)), width=1)
        draw.text((x0 + 40, my), "AIR SOAK: 14% FLUX (HiP)", font=fonts["rule_m"], fill=(*C_CRIMSON, int(248 * am)))
        draw.text((x0 + 398, my), "RTS + N2: 74% FLUX (FUSED)", font=fonts["rule_m"], fill=(*C_EMERALD, int(248 * am)))
        draw.rounded_rectangle((x1 - 172, my - 7, x1 - 34, my + 32), radius=8,
                               fill=(14, 58, 42, int(240 * am)), outline=(*C_EMERALD, int(230 * am)), width=1)
        draw.text((x1 - 156, my), "IPC PASS", font=fonts["rule_m"], fill=(*C_EMERALD, int(252 * am)))
        glow_circle(gdraw, x1 - 103, my + 12, 48, C_EMERALD, 0.34 * am)
        draw.text((x0 + 40, my + 48), "SnO2: 14.2 nm -> <0.9 nm · 2.8 µm Cu6Sn5 IMC · >3,000 CYCLES",
                  font=fonts["card_s"], fill=(*C_MUTED, int(222 * am)))


def draw_centered_outro(draw, gdraw, fonts, t: float):
    a = smoothstep(T_OUTRO_0, T_OUTRO_0 + 0.65, t)
    if a <= 0.01:
        return
    draw.rectangle((0, 0, W, H), fill=(6, 10, 16, int(172 * a)))
    cx, cy = W // 2, H // 2 - 48
    dt = max(0.0, t - T_OUTRO_0)
    for k in range(2):
        su = (dt * 0.55 + k * 0.5) % 1.0
        sr = 36 + su * 150
        sa = (1.0 - su) * 0.65 * a
        draw.ellipse((cx - sr, cy - sr, cx + sr, cy + sr), outline=(*C_GOLD, int(220 * sa)), width=2)
        glow_circle(gdraw, cx, cy, sr * 0.65, C_GOLD, 0.16 * sa)
    draw.ellipse((cx - 34, cy - 34, cx + 34, cy + 34), outline=(*C_GOLD, int(250 * a)), width=4)
    draw.ellipse((cx - 12, cy - 12, cx + 12, cy + 12), fill=(*C_GOLD, int(255 * a)))
    glow_circle(gdraw, cx, cy, 70, C_GOLD, 0.45 * a)
    bw = draw.textlength("SMTINSIDER", font=fonts["outro_b"])
    draw.text(((W - bw) * 0.5, cy + 56), "SMTINSIDER", font=fonts["outro_b"], fill=(*C_WHITE, int(252 * a)))
    sub = "SMT PROCESS PHYSICS & PCB RELIABILITY"
    sw = draw.textlength(sub, font=fonts["outro_s"])
    draw.text(((W - sw) * 0.5, cy + 114), sub, font=fonts["outro_s"], fill=(*C_GOLD, int(232 * a)))


# -----------------------------------------------------------------------------
# PER-ACT WORLD RENDERERS (CHROME-FREE FOR CLEAN 0.84 s OPTICAL DISSOLVES!)
# -----------------------------------------------------------------------------
def render_shot_world(shot_idx: int, t: float, scenes: dict, fonts: dict, vig: np.ndarray, hud_alpha: float = 1.0) -> Image.Image:
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov)
    glow_q = Image.new("RGBA", (W // 4, H // 4), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow_q)

    # -------------------------------------------------------------------------
    # SHOT 0 (ACT 1): OBLIQUE FCBGA CORNER — DAY 1 PASS -> WEEK 3 OPEN CRACK!
    # -------------------------------------------------------------------------
    if shot_idx == 0:
        u = clamp(t / 23.05, 0.0, 1.0)
        zoom = 1.01 + 0.055 * smoothstep(0.0, 1.0, u)
        shk = math.exp(-((t - 9.45) / 0.24) ** 2)
        dx = -10.0 * math.sin(u * math.pi) + 4.5 * shk * math.sin(t * 72.0)
        dy = -8.0 * u
        base = cam_transform(scenes["s1_bga"], zoom, dx, dy)

        fail_u = smoothstep(8.2, 10.2, t)
        col_now = C_CRIMSON if fail_u > 0.45 else C_CYAN
        draw_bokeh(draw, gdraw, t, col_now)

        # Tactical lock-on reticle over corner BGA balls (x=540, y=1048 on hip_s1_oblique_bga.png)
        cx_b, cy_b = pt_cam(540.0, 1046.0, zoom, dx, dy)
        rr = 76.0 + 6.0 * math.sin(t * 4.0)
        draw.ellipse((cx_b - rr, cy_b - rr * 0.62, cx_b + rr, cy_b + rr * 0.62),
                     outline=(*col_now, 220), width=2)
        glow_circle(gdraw, cx_b, cy_b, 85, col_now, 0.34 + 0.22 * fail_u)
        # Corner target brackets around the lifted corner balls
        for sx in (-1, 1):
            for sy in (-1, 1):
                bx = cx_b + sx * 92
                by = cy_b + sy * 58
                draw.line([(bx, by), (bx - sx * 20, by)], fill=(*col_now, 235), width=3)
                draw.line([(bx, by), (bx, by - sy * 16)], fill=(*col_now, 235), width=3)

        # Intermittent red fracture sparks at corner balls after Week 3 thermal cycle!
        if fail_u > 0.25:
            for k in range(3):
                bx_s, by_s = pt_cam(482.0 + k * 56.0, 1030.0 + abs(k - 1) * -12.0 + 18.0, zoom, dx, dy)
                pulse = 0.55 + 0.45 * math.sin(t * 11.0 + k * 2.1)
                draw.ellipse((bx_s - 6, by_s - 6, bx_s + 6, by_s + 6), fill=(*C_WHITE, int(230 * fail_u * pulse)), outline=(*C_CRIMSON, 255), width=2)
                glow_circle(gdraw, bx_s, by_s, 36, C_CRIMSON, 0.62 * fail_u * pulse)

        # Sweep reflow state preview in HUD up to peak warpage so viewer sees why corner failed
        u_hud = 0.25 + 0.53 * smoothstep(2.0, 14.0, t)
        a0 = smoothstep(0.3, 1.0, t) * hud_alpha
        draw_layer_switcher(draw, gdraw, fonts, [("DAY 1 PASS", C_CYAN), ("THERMAL CYCLE", C_AMBER), ("FIELD OPEN", C_CRIMSON)],
                            2 if fail_u > 0.5 else (1 if t > 5.0 else 0), alpha=a0)
        draw_reflow_warpage_hud(draw, gdraw, fonts, u_hud, 0.0, "CORNER BALL · AIR", alpha=a0)

        a_c1 = smoothstep(1.2, 2.0, t) * hud_alpha
        draw_callout(draw, gdraw, fonts, pt_cam(450.0, 1010.0, zoom, dx, dy), (44, 214),
                     "DAY 1: 2D X-RAY & ICT PASS", "COLD TOUCH CONTACT BOOTS CLEANLY", C_CYAN, a_c1)
        a_c2 = smoothstep(9.0, 9.9, t) * hud_alpha
        draw_callout(draw, gdraw, fonts, pt_cam(575.0, 1052.0, zoom, dx, dy), (522, 1264),
                     "WEEK 3: OPEN CIRCUIT CRASH!", "CORNER HiP CRACKED UNDER WARPAGE", C_CRIMSON, a_c2)

        tc, wu, fp, _, _ = reflow_state(u_hud, 0.0)
        draw_sim_scrubber(draw, gdraw, fonts, "FIELD FAILURE AUDIT", u, tc, wu, fp, col_now, alpha=a0)
        res = composite_glow_and_ov(base, ov, glow_q, vig)
        if shk > 0.25:
            res = apply_chroma_aberration(res, int(round(4 * shk)))
        return res

    # -------------------------------------------------------------------------
    # SHOT 1 (ACT 2): 500x HiP METALLOGRAPH + LIVE PHYSICAL WARPAGE LIFT & SnO2!
    # -------------------------------------------------------------------------
    if shot_idx == 1:
        u = clamp((t - 23.05) / (70.50 - 23.05), 0.0, 1.0)
        zoom = 1.01 + 0.035 * math.sin(u * math.pi)
        dx = 0.0
        dy = 0.0

        # Drive the complete Reflow Cycle from 25 C (t=24s) -> 245 C Peak Lift (t=44..56s) -> Cool & Press (t=58..69s)!
        u_cyc = 0.08 + 0.87 * smoothstep(24.0, 67.5, t)
        temp_c, warp_um, flux_pct, sno2_nm, gap_um = reflow_state(u_cyc, 0.0)

        # Physically lift the real photographed upper substrate + BGA ball upward during warpage!
        lift_px = (gap_um / 60.0) * 46.0  # Up to 46 px visible separation air gap at 245 C peak!
        warped_plate = render_warped_s2(scenes["lower_bg"], scenes["upper_src"], scenes["upper_m"], lift_px)
        base = cam_transform(warped_plate, zoom, dx, dy)
        draw_bokeh(draw, gdraw, t, C_CRIMSON if sno2_nm > 6.0 else C_AMBER)

        # 1) Thermal CTE Mismatch expansion arrows on Top Substrate (15 ppm/C vs 2.6 ppm/C Si die!)
        a_cte = smoothstep(24.5, 25.6, t) * (1.0 - smoothstep(41.0, 42.5, t)) * hud_alpha
        if a_cte > 0.01:
            y_sub = 640.0 - lift_px
            for sx in (-1, 1):
                p0 = pt_cam(540.0 + sx * 120.0, y_sub, zoom, dx, dy)
                p1 = pt_cam(540.0 + sx * 340.0, y_sub, zoom, dx, dy)
                draw.line([p0, p1], fill=(*C_AMBER, int(235 * a_cte)), width=4)
                draw.polygon([(p1[0], p1[1]), (p1[0] - sx * 16, p1[1] - 9), (p1[0] - sx * 16, p1[1] + 9)],
                             fill=(*C_AMBER, int(245 * a_cte)))
                glow_line(gdraw, p0, p1, C_AMBER, width=10, strength=0.35 * a_cte)

        # 2) Upward Warpage Lift Force Arrows + Gap Dimension Caliper when ball lifts out of paste!
        if lift_px > 4.0:
            la = clamp(lift_px / 18.0, 0.0, 1.0)
            for ax_w in (375.0, 705.0):
                p_bot = pt_cam(ax_w, 900.0, zoom, dx, dy)
                p_top = pt_cam(ax_w, 900.0 - lift_px - 32.0, zoom, dx, dy)
                draw.line([p_bot, p_top], fill=(*C_CRIMSON, int(230 * la)), width=3)
                draw.polygon([(p_top[0], p_top[1] - 4), (p_top[0] - 8, p_top[1] + 12), (p_top[0] + 8, p_top[1] + 12)],
                             fill=(*C_CRIMSON, int(240 * la)))
                glow_line(gdraw, p_bot, p_top, C_CRIMSON, width=9, strength=0.38 * la)

            # Live O2 Oxygen Molecules streaming into the open gap between ball & paste pillow!
            ox_a = smoothstep(42.0, 46.0, t) * la
            if ox_a > 0.02:
                y_gap_mid = 1089.0 - lift_px * 0.52
                for ph0, yo, spd, side in _O2_SEEDS:
                    ou = (t * 0.35 * spd + ph0) % 1.0
                    # Drift inward from outer cavity toward center gap!
                    ox_w = 540.0 + side * (360.0 * (1.0 - ou) + 18.0)
                    oy_w = y_gap_mid + yo * (lift_px * 0.42 + 6.0) + 5.0 * math.sin(t * 5.0 + ph0 * 12.0)
                    op = pt_cam(ox_w, oy_w, zoom, dx, dy)
                    draw.ellipse((op[0] - 3.5, op[1] - 3.5, op[0] + 3.5, op[1] + 3.5), fill=(*C_CRIMSON, int(230 * ox_a)))
                    glow_circle(gdraw, op[0], op[1], 14, C_CRIMSON, 0.45 * ox_a)

        # 3) Glowing SnO2 Tin-Oxide Shell wrapping BOTH the lifted BGA ball bottom AND the paste pillow crater!
        ox_vis = smoothstep(44.0, 50.0, t)
        if ox_vis > 0.01:
            xs_arc = np.arange(385, 696, 8, dtype=np.float32)
            # Lower oxide skin right inside the paste pillow concave crater (stationary!)
            pts_low = [pt_cam(float(x), float(scenes["seam_1d"][int(x)]), zoom, dx, dy) for x in xs_arc]
            # Upper oxide skin riding up/down on the bottom arc of the BGA sphere!
            pts_hi = [pt_cam(float(x), float(scenes["seam_1d"][int(x)] - lift_px - 2.0), zoom, dx, dy) for x in xs_arc]
            pulse_ox = 0.72 + 0.28 * math.sin(t * 6.5)
            draw.line(pts_low, fill=(*C_CRIMSON, int(235 * ox_vis)), width=4)
            glow_polyline(gdraw, pts_low, C_CRIMSON, width=12.0, strength=0.55 * ox_vis * pulse_ox)
            if lift_px > 3.0:
                draw.line(pts_hi, fill=(*C_AMBER, int(235 * ox_vis)), width=4)
                glow_polyline(gdraw, pts_hi, C_AMBER, width=12.0, strength=0.50 * ox_vis * pulse_ox)

            # SnO2 skin badge floating cleanly on right cavity
            bp = pt_cam(775.0, 1020.0, zoom, dx, dy)
            draw.rounded_rectangle((746, bp[1] - 24, 1054, bp[1] + 24), radius=8,
                                   fill=(*C_PANEL, int(236 * ox_vis)), outline=(*C_CRIMSON, int(235 * ox_vis)), width=2)
            draw.text((760, bp[1] - 18), f"SnO2 OXIDE SKIN: {sno2_nm:.1f} nm", font=fonts["card_xs"], fill=(*C_CRIMSON, int(252 * ox_vis)))
            draw.text((760, bp[1] + 2),  "MELTS 1,630°C · BLOCKS FUSION", font=fonts["card_xs"], fill=(*C_AMBER, int(235 * ox_vis)))

        # Clean left margin layer tags
        a_tag = smoothstep(23.8, 24.6, t) * hud_alpha
        for wy, ltxt, lcol in [
            (632.0 - lift_px, "BT SUBSTRATE (15 ppm/°C)", C_AMBER),
            (890.0 - lift_px * 0.8, "SAC305 BALL (HEAD)", C_CYAN),
            (1132.0, "PASTE MOUND (PILLOW)", C_GOLD),
        ]:
            lp = pt_cam(30.0, wy, zoom, dx, dy)
            tw = int(draw.textlength(ltxt, font=fonts["card_xs"])) + 18
            draw.rounded_rectangle((24, lp[1] - 13, 24 + tw, lp[1] + 13), radius=6,
                                   fill=(*C_PANEL, int(228 * a_tag)), outline=(*lcol, int(210 * a_tag)), width=1)
            draw.text((33, lp[1] - 8), ltxt, font=fonts["card_xs"], fill=(*lcol, int(248 * a_tag)))

        a1 = smoothstep(23.4, 24.1, t) * hud_alpha
        tab_i = 0 if t < 38.0 else (1 if t < 58.0 else 2)
        draw_layer_switcher(draw, gdraw, fonts, [("CTE WARP", C_AMBER), ("SnO2 OXIDE", C_CRIMSON), ("COLD SEAM", C_CRIMSON)], tab_i, alpha=a1)
        draw_reflow_warpage_hud(draw, gdraw, fonts, u_cyc, 0.0, "LONG-SOAK AIR", alpha=a1)

        if t < 47.0:
            ac1 = smoothstep(25.0, 26.0, t) * (1.0 - smoothstep(45.8, 47.0, t)) * hud_alpha
            draw_callout(draw, gdraw, fonts, pt_cam(540.0, 720.0 - lift_px, zoom, dx, dy), (44, 214),
                         "5.8× CTE MISMATCH LIFT", "CORNERS BOW +165 µm OUT OF PASTE", C_AMBER, ac1)
        else:
            ac2 = smoothstep(47.5, 48.5, t) * hud_alpha
            draw_callout(draw, gdraw, fonts, pt_cam(540.0, 1089.0 - lift_px * 0.5, zoom, dx, dy), (44, 214),
                         "EXHAUSTED FLUX -> SnO2 SKIN", "BALL PRESSES IN WITH ZERO FUSION", C_CRIMSON, ac2)

        draw_sim_scrubber(draw, gdraw, fonts, "REFLOW PHYSICS", u_cyc, temp_c, warp_um, flux_pct,
                          C_CRIMSON if (warp_um > 100 or sno2_nm > 6) else C_AMBER, alpha=a1)
        return composite_glow_and_ov(base, ov, glow_q, vig)

    # -------------------------------------------------------------------------
    # SHOT 2 (ACT 3): 0 deg 2D X-RAY FALSE PASS vs 55 deg 3D AXI PEANUT CATCH!
    # -------------------------------------------------------------------------
    if shot_idx == 2:
        u = clamp((t - 70.50) / (97.90 - 70.50), 0.0, 1.0)
        zoom = 1.01 + 0.035 * smoothstep(0.0, 1.0, u)
        dx = -6.0 * math.sin(u * math.pi)
        dy = 0.0
        base = cam_transform(scenes["s3_xray"], zoom, dx, dy)
        draw_bokeh(draw, gdraw, t, C_CRIMSON if t > 85.0 else C_CYAN)

        a2 = smoothstep(70.9, 71.7, t) * hud_alpha
        # Left Panel (x=0..532, y=694..1226): 0 deg 2D X-Ray scanning green bar -> FALSE PASS!
        sy_l = 708.0 + ((t * 145.0) % 500.0)
        pl0 = pt_cam(12.0, sy_l, zoom, dx, dy)
        pl1 = pt_cam(522.0, sy_l, zoom, dx, dy)
        draw.line([pl0, pl1], fill=(*C_CYAN, int(190 * a2)), width=2)
        glow_line(gdraw, pl0, pl1, C_CYAN, width=10, strength=0.35 * a2)

        # Panel Header Badges right above the two radiographs!
        p_lh = pt_cam(266.0, 662.0, zoom, dx, dy)
        draw.rounded_rectangle((36, p_lh[1] - 20, 506, p_lh[1] + 20), radius=8,
                               fill=(12, 42, 52, int(238 * a2)), outline=(*C_CYAN, int(230 * a2)), width=2)
        draw.text((54, p_lh[1] - 11), "0° TOP-DOWN 2D X-RAY · FALSE PASS!", font=fonts["card_xs"], fill=(*C_CYAN, int(252 * a2)))

        a_axi = smoothstep(82.0, 83.4, t) * a2
        p_rh = pt_cam(814.0, 662.0, zoom, dx, dy)
        draw.rounded_rectangle((574, p_rh[1] - 20, 1044, p_rh[1] + 20), radius=8,
                               fill=(72, 16, 28, int(238 * a2)), outline=(*C_CRIMSON, int(235 * a2)), width=2)
        draw.text((592, p_rh[1] - 11), "55° OBLIQUE 3D AXI · HiP CAUGHT!", font=fonts["card_xs"], fill=(*C_CRIMSON, int(252 * a2)))

        # Right Panel (x=547..1079): 55 deg 3D AXI laser scan + crimson defect locks on foreground peanut balls!
        sy_r = 708.0 + ((t * 170.0 + 180.0) % 500.0)
        pr0 = pt_cam(558.0, sy_r, zoom, dx, dy)
        pr1 = pt_cam(1068.0, sy_r, zoom, dx, dy)
        draw.line([pr0, pr1], fill=(*C_CRIMSON, int(210 * a2)), width=2)
        glow_line(gdraw, pr0, pr1, C_CRIMSON, width=10, strength=0.40 * a2)

        # Lock crimson reticles directly onto the 3 visible foreground corner HiP double-lobe necks in right X-ray!
        # Measured positions on right radiograph: front-most corner (780, 1110), left-front (695, 1020), right-front (925, 1045)
        if a_axi > 0.02:
            for hx, hy, rad in [(782.0, 1116.0, 56.0), (694.0, 1018.0, 48.0), (924.0, 1044.0, 50.0)]:
                sp = pt_cam(hx, hy, zoom, dx, dy)
                pulse = 0.72 + 0.28 * math.sin(t * 7.5 + hx * 0.02)
                draw.ellipse((sp[0] - rad, sp[1] - rad * 0.85, sp[0] + rad, sp[1] + rad * 0.85),
                             outline=(*C_CRIMSON, int(242 * a_axi)), width=3)
                glow_circle(gdraw, sp[0], sp[1], rad * 1.15, C_CRIMSON, 0.42 * a_axi * pulse)

        # Bottom comparison banner right below the X-ray panels (y=1262..1386)
        ab = smoothstep(73.0, 74.2, t) * hud_alpha
        if ab > 0.01:
            draw.rounded_rectangle((44, 1266, 524, 1384), radius=10,
                                   fill=(*C_PANEL, int(238 * ab)), outline=(*C_CYAN, int(195 * ab)), width=1)
            draw.text((62, 1278), "2D X-RAY & ICT BLIND SPOT", font=fonts["card_xs"], fill=(*C_CYAN, int(245 * ab)))
            draw.text((62, 1306), "Ball shadows look 100% circular.", font=fonts["card_s"], fill=(*C_WHITE, int(235 * ab)))
            draw.text((62, 1334), "Test pins press cold contact shut!", font=fonts["card_s"], fill=(*C_AMBER, int(235 * ab)))

            draw.rounded_rectangle((556, 1266, 1036, 1384), radius=10,
                                   fill=(*C_PANEL, int(238 * ab)), outline=(*C_CRIMSON, int(215 * ab)), width=2)
            draw.text((574, 1278), "55° OBLIQUE 3D AXI / DYE & PRY", font=fonts["card_xs"], fill=(*C_CRIMSON, int(248 * ab)))
            draw.text((574, 1306), "Reveals peanut-shaped double-lobe", font=fonts["card_s"], fill=(*C_WHITE, int(238 * ab)))
            draw.text((574, 1334), "cold interface at corner balls!", font=fonts["card_s"], fill=(*C_GOLD, int(242 * ab)))

        draw_layer_switcher(draw, gdraw, fonts, [("0° 2D X-RAY", C_CYAN), ("ICT PIN TRAP", C_AMBER), ("55° 3D AXI", C_CRIMSON)],
                            2 if t > 85.0 else (1 if t > 79.0 else 0), alpha=a2)
        draw_reflow_warpage_hud(draw, gdraw, fonts, 0.94, 0.0, "POST-REFLOW AUDIT", alpha=a2)

        ac_t = smoothstep(72.0, 73.0, t) * hud_alpha
        draw_callout(draw, gdraw, fonts, pt_cam(266.0, 960.0, zoom, dx, dy), (44, 214),
                     "0% DETECTION ON 2D X-RAY!", "USE 55° OBLIQUE AXI ON CORNERS", C_AMBER if t < 85.0 else C_CRIMSON, ac_t)

        tc, wu, fp, _, _ = reflow_state(0.94, 0.0)
        draw_sim_scrubber(draw, gdraw, fonts, "INSPECTION AUDIT", u, tc, wu, fp, C_CRIMSON if t > 85.0 else C_CYAN, alpha=a2)
        return composite_glow_and_ov(base, ov, glow_q, vig)

    # -------------------------------------------------------------------------
    # SHOT 3 (ACT 4): REFLOW RECIPE WORKBENCH + 0.000px EMERALD LASER RECOVERY!
    # -------------------------------------------------------------------------
    if shot_idx == 3:
        u = clamp((t - 97.90) / (141.40 - 97.90), 0.0, 1.0)
        zoom = 1.01 + 0.030 * math.sin(u * math.pi)
        dx = 0.0
        dy = 0.0

        # Emerald Laser Reflow Recovery Sweep: t = 107.00 .. 109.80 s (0.00000 MAD alignment!)
        sw_u = smoothstep(107.00, 109.80, t)
        laser_x = sw_u * W
        is_fixed = (t >= 108.40)

        im_hip = cam_transform(scenes["s2_hip"], zoom, dx, dy)
        im_good = cam_transform(scenes["s4_good"], zoom, dx, dy)

        if sw_u <= 0.001:
            base = im_hip
        elif sw_u >= 0.999:
            base = im_good
        else:
            a_s = np.asarray(im_hip, dtype=np.float32)
            a_h = np.asarray(im_good, dtype=np.float32)
            xx = np.arange(W, dtype=np.float32)[None, :, None]
            m = np.clip((laser_x - xx) / 6.0 + 0.5, 0.0, 1.0)
            base = Image.fromarray(np.clip(a_h * m + a_s * (1.0 - m), 0, 255).astype(np.uint8))

        draw_bokeh(draw, gdraw, t, C_EMERALD if is_fixed else C_CRIMSON)

        # SPLIT METALLURGICAL OVERLAYS RIGHT ACROSS THE LASER BEAM!
        # Right of laser (Unfused HiP): glowing crimson SnO2 oxide crack along seam_1d!
        if sw_u < 0.995:
            x0_r = max(385, int(math.ceil(laser_x + 2)))
            if x0_r < 695:
                xs_r = np.arange(x0_r, 696, 8, dtype=np.int32)
                if len(xs_r) >= 2:
                    pts_r = [pt_cam(float(x), float(scenes["seam_1d"][x]), zoom, dx, dy) for x in xs_r]
                    draw.line(pts_r, fill=(*C_CRIMSON, 235), width=4)
                    glow_polyline(gdraw, pts_r, C_CRIMSON, width=12.0, strength=0.55)

        # Left of laser (Coalesced Barrel): gleaming emerald Cu6Sn5 IMC highlights at BOTH pads + surface-tension flow arcs!
        if sw_u > 0.005:
            x1_l_top = min(755, int(math.floor(laser_x - 2)))
            if x1_l_top > 328:
                p_t0 = pt_cam(326.0, 742.0, zoom, dx, dy)
                p_t1 = pt_cam(float(x1_l_top), 742.0, zoom, dx, dy)
                draw.line([p_t0, p_t1], fill=(*C_EMERALD, 230), width=4)
                glow_line(gdraw, p_t0, p_t1, C_EMERALD, width=12.0, strength=0.45)

            x1_l_bot = min(796, int(math.floor(laser_x - 2)))
            if x1_l_bot > 286:
                p_b0 = pt_cam(284.0, 1181.0, zoom, dx, dy)
                p_b1 = pt_cam(float(x1_l_bot), 1181.0, zoom, dx, dy)
                draw.line([p_b0, p_b1], fill=(*C_EMERALD, 230), width=4)
                glow_line(gdraw, p_b0, p_b1, C_EMERALD, width=12.0, strength=0.45)

            # Subtle animated emerald surface-tension coherence glow inside barrel after full coalescence
            if sw_u > 0.99:
                hp = 0.55 + 0.45 * math.sin(t * 3.8)
                pc = pt_cam(540.0, 962.0, zoom, dx, dy)
                glow_circle(gdraw, pc[0], pc[1], 145, C_EMERALD, 0.16 * hp)

        # Holographic Emerald Laser Reflow Recovery Beam (107.0 .. 109.8 s)
        if 0.005 < sw_u < 0.995:
            ly0, ly1 = 590, 1345
            draw.line([(laser_x, ly0), (laser_x, ly1)], fill=(*C_WHITE, 255), width=4)
            glow_line(gdraw, (laser_x, ly0), (laser_x, ly1), C_EMERALD, width=38, strength=0.95)
            glow_line(gdraw, (max(0, laser_x - 240), 962), (min(W, laser_x + 240), 962), C_EMERALD, width=10, strength=0.45)
            rng_sp = np.random.default_rng(int(t * 90))
            for _ in range(18):
                sx = laser_x + float(rng_sp.uniform(-55, 30))
                sy = float(rng_sp.uniform(740, 1185))
                sr = float(rng_sp.uniform(2.0, 5.5))
                draw.ellipse((sx - sr, sy - sr, sx + sr, sy + sr), fill=(*C_EMERALD, 235))
                glow_circle(gdraw, sx, sy, sr * 4.0, C_EMERALD, 0.55)
            ly_b = ly0 - 20
            if laser_x > 225:
                draw.rounded_rectangle((laser_x - 226, ly_b - 15, laser_x - 14, ly_b + 15), radius=7,
                                       fill=(10, 48, 34, 240), outline=(*C_EMERALD, 240), width=1)
                draw.text((laser_x - 212, ly_b - 9), "RTS + N2 · 100% FUSED", font=fonts["card_xs"], fill=(*C_EMERALD, 252))
            if laser_x < W - 225:
                draw.rounded_rectangle((laser_x + 14, ly_b - 15, laser_x + 226, ly_b + 15), radius=7,
                                       fill=(68, 16, 26, 240), outline=(*C_CRIMSON, 240), width=1)
                draw.text((laser_x + 26, ly_b - 9), "AIR SOAK · HiP COLD", font=fonts["card_xs"], fill=(*C_CRIMSON, 252))

        # Post-sweep emerald lock-in pulse ring (109.75 .. 111.50 s)
        if 109.75 < t < 111.50:
            pu_l = (t - 109.75) / 1.75
            pr = 70 + pu_l * 440
            pa = (1.0 - pu_l) * 0.72
            draw.ellipse((540 - pr, 962 - pr * 0.65, 540 + pr, 962 + pr * 0.65), outline=(*C_EMERALD, int(235 * pa)), width=3)
            glow_circle(gdraw, 540, 962, pr * 0.35, C_EMERALD, 0.25 * pa)

        a3 = smoothstep(98.3, 99.0, t) * hud_alpha
        draw_layer_switcher(draw, gdraw, fonts, [("AIR SOAK", C_CRIMSON), ("RTS + N2 FIX", C_EMERALD), ("IMC PASS", C_CYAN)],
                            2 if t > 127.0 else (1 if is_fixed else 0), alpha=a3)
        draw_smt_workbench(draw, gdraw, fonts, is_fixed=is_fixed, alpha=a3)
        draw_reflow_warpage_hud(draw, gdraw, fonts, 0.76, sw_u,
                                "RTS + N2 (<500 ppm)" if is_fixed else "LONG-SOAK AIR", alpha=a3)

        if is_fixed:
            ac4 = smoothstep(110.2, 111.2, t) * hud_alpha
            draw_callout(draw, gdraw, fonts, pt_cam(540.0, 1180.0, zoom, dx, dy), (48, 1264),
                         "100% COALESCED SAC305 BARREL", "2.8 µm Cu6Sn5 IMC · >3,000 CYCLES", C_EMERALD, ac4)
            bp = pt_cam(860.0, 825.0, zoom, dx, dy)
            draw.rounded_rectangle((W - 266, bp[1] - 18, W - 24, bp[1] + 18), radius=7,
                                   fill=(10, 48, 34, int(232 * ac4)), outline=(*C_EMERALD, int(230 * ac4)), width=1)
            draw.text((W - 252, bp[1] - 10), "ZERO OXIDE · IPC CLASS 3", font=fonts["card_xs"], fill=(*C_EMERALD, int(252 * ac4)))

        tc, wu, fp, _, _ = reflow_state(0.76, sw_u)
        draw_sim_scrubber(draw, gdraw, fonts,
                          "RTS + N2 RECOVERY" if is_fixed else "AIR SOAK BASELINE",
                          u, tc, wu, fp, C_EMERALD if is_fixed else C_CRIMSON, alpha=a3)
        return composite_glow_and_ov(base, ov, glow_q, vig)

    # -------------------------------------------------------------------------
    # SHOT 4 (ACT 5): HERO AI ACCELERATOR BGA PCB + RULE CARD + SONAR OUTRO!
    # -------------------------------------------------------------------------
    u = clamp((t - 141.40) / (DURATION - 141.40), 0.0, 1.0)
    zoom = 1.01 + 0.045 * smoothstep(0.0, 1.0, u)
    dx = -10.0 * u
    dy = -10.0 * u
    base = cam_transform(scenes["s5_hero"], zoom, dx, dy)
    draw_bokeh(draw, gdraw, t, C_GOLD)

    if t < T_OUTRO_0 + 0.4:
        hp = (t * 0.44) % 1.0
        hx = 300 + hp * 520
        hy = 1280 + hp * 260
        glow_circle(gdraw, hx, hy, 56, C_CYAN, 0.32)
        glow_circle(gdraw, hx - 90, hy + 55, 42, C_GOLD, 0.26)

    draw_rule_card(draw, gdraw, fonts, t, alpha=hud_alpha)
    draw_centered_outro(draw, gdraw, fonts, t)
    return composite_glow_and_ov(base, ov, glow_q, vig)


# -----------------------------------------------------------------------------
# REAL 0.84 s DUAL-SCENE SMOOTH OPTICAL TRANSITION BLENDER (v5.6 STANDARD)
# -----------------------------------------------------------------------------
def blend_transition_optical(img_a: Image.Image, img_b: Image.Image, u_lin: float, style: str) -> Image.Image:
    u = smootherstep(u_lin)
    bell = math.sin(math.pi * clamp(u_lin, 0.0, 1.0))

    if style == "dolly_dive":
        za, dxa, dya = 1.0 + 0.22 * u, 0.0, 0.0
        zb, dxb, dyb = 1.18 - 0.18 * u, 0.0, 0.0
    elif style == "pull_glide":
        za, dxa, dya = 1.0 + 0.07 * u, -88.0 * u, 0.0
        zb, dxb, dyb = 1.08 - 0.08 * u, 88.0 * (1.0 - u), 0.0
    elif style == "focus_zoom":
        za, dxa, dya = 1.0 + 0.14 * u, 0.0, -32.0 * u
        zb, dxb, dyb = 1.14 - 0.14 * u, 0.0, 32.0 * (1.0 - u)
    else:  # "tilt_bloom"
        za, dxa, dya = 1.0 + 0.08 * u, 0.0, -78.0 * u
        zb, dxb, dyb = 1.09 - 0.09 * u, 0.0, 78.0 * (1.0 - u)

    fa = cam_transform(img_a, za, dxa, dya)
    fb = cam_transform(img_b, zb, dxb, dyb)

    sigma = 7.2 * (bell ** 1.35)
    if sigma > 0.35:
        fa = fa.resize((W // 2, H // 2), Image.Resampling.BILINEAR).filter(
            ImageFilter.GaussianBlur(radius=sigma * 0.5)
        ).resize((W, H), Image.Resampling.BILINEAR)
        fb = fb.resize((W // 2, H // 2), Image.Resampling.BILINEAR).filter(
            ImageFilter.GaussianBlur(radius=sigma * 0.5)
        ).resize((W, H), Image.Resampling.BILINEAR)

    aa = np.asarray(fa, dtype=np.float32)
    bb = np.asarray(fb, dtype=np.float32)
    mix = aa * (1.0 - u) + bb * u

    if style == "tilt_bloom":
        bridge = np.array([22.0, 17.0, 8.0], dtype=np.float32) * (bell ** 1.6)
    else:
        bridge = np.array([10.0, 14.0, 18.0], dtype=np.float32) * (bell ** 1.7)
    mix = np.clip(mix + bridge[None, None, :], 0.0, 255.0)
    return Image.fromarray(mix.astype(np.uint8))


def accent_for_time(t: float):
    if t < 23.05:
        return C_CRIMSON if t > 9.0 else C_CYAN
    if t < 70.50:
        return C_AMBER if t < 44.0 else C_CRIMSON
    if t < 97.90:
        return C_CRIMSON if t > 85.0 else C_CYAN
    if t < 141.40:
        return C_EMERALD if t >= 108.4 else C_CRIMSON
    return C_GOLD


def render_frame(fi: int, scenes: dict, fonts: dict, vig: np.ndarray) -> Image.Image:
    t = fi / FPS

    trans_hit = None
    for t_cut, sa, sb, style in TRANS_SPECS:
        if (t_cut - TRANS_HALF) <= t <= (t_cut + TRANS_HALF):
            trans_hit = (t_cut, sa, sb, style)
            break

    if trans_hit is not None:
        t_cut, sa, sb, style = trans_hit
        u_lin = clamp((t - (t_cut - TRANS_HALF)) / (2.0 * TRANS_HALF), 0.0, 1.0)
        hud_a = clamp(1.0 - u_lin * 1.8, 0.0, 1.0)
        hud_b = clamp((u_lin - 0.45) * 1.8, 0.0, 1.0)
        wa = render_shot_world(sa, t, scenes, fonts, vig, hud_alpha=hud_a)
        wb = render_shot_world(sb, t, scenes, fonts, vig, hud_alpha=hud_b)
        world = blend_transition_optical(wa, wb, u_lin, style)
    else:
        s_idx = 4
        for idx, (s0, s1) in enumerate(SHOTS):
            if s0 <= t < s1:
                s_idx = idx
                break
        world = render_shot_world(s_idx, t, scenes, fonts, vig, hud_alpha=1.0)

    ov_g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dg = ImageDraw.Draw(ov_g)
    gq = Image.new("RGBA", (W // 4, H // 4), (0, 0, 0, 0))
    gdg = ImageDraw.Draw(gq)

    ac = accent_for_time(t)
    draw_global_chrome(dg, gdg, fonts, t, ac)
    if t < T_OUTRO_0 + 0.25:
        draw_subtitle(dg, gdg, fonts, t)

    return composite_chrome_strips(world, ov_g, gq)


# -----------------------------------------------------------------------------
# PREVIEW QA & MULTIPROCESSING PRODUCTION RENDERER
# -----------------------------------------------------------------------------
def run_preview():
    for lbl, u, f in [
        ("Air Soak @ 245C Peak", 0.76, 0.0),
        ("Air Soak @ Cooling",   0.92, 0.0),
        ("RTS + N2 @ 245C Peak", 0.76, 1.0),
    ]:
        tc, wu, fp, ox, gp = reflow_state(u, f)
        print(f"  [PHYSICS] {lbl:22s}: T={tc:5.1f}C, Warp=+{wu:5.1f}um, Flux={fp:4.1f}%, SnO2={ox:4.1f}nm, Gap={gp:4.1f}um")

    out_dir = Path("/tmp/hip_preview")
    out_dir.mkdir(parents=True, exist_ok=True)
    scenes = load_all_scenes()
    fonts = load_fonts()
    vig = make_vignette_mask()

    preview_spec = [
        (3.00,   "01_s0_day1_pass"),
        (13.50,  "02_s0_week3_crash"),
        (23.05,  "03_trans_0to1_dolly"),
        (33.00,  "04_s1_cte_bow"),
        (53.50,  "05_s1_peak_lift_sno2"),
        (70.50,  "06_trans_1to2_glide"),
        (89.50,  "07_s2_2d_vs_3d_axi"),
        (97.90,  "08_trans_2to3_zoom"),
        (108.40, "09_s3_laser_recovery"),
        (124.00, "10_s3_coalesced_pass"),
        (141.40, "11_trans_3to4_tilt"),
        (150.50, "12_s4_rule_card"),
    ]
    thumbs = []
    for t_sec, tag in preview_spec:
        fi = int(round(t_sec * FPS))
        im = render_frame(fi, scenes, fonts, vig)
        p = out_dir / f"{tag}.jpg"
        im.save(p, quality=92)
        print(f"Previewed {p}")
        thumbs.append(im.resize((360, 640), Image.Resampling.LANCZOS))

    sheet = Image.new("RGB", (360 * 6, 640 * 2))
    for i, th in enumerate(thumbs):
        sheet.paste(th, ((i % 6) * 360, (i // 6) * 640))
    sp = out_dir / "sheet_12_hip.jpg"
    sheet.save(sp, quality=90)
    print(f"Saved {sp}")


_WORKER_STATE = {}


def _render_worker(fi: int) -> bytes:
    st = _WORKER_STATE
    return render_frame(fi, st["scenes"], st["fonts"], st["vig"]).tobytes()


def run_production():
    t0 = time.time()
    print(f"[1/3] Mastering Cinema Sound Design + voice-00 (-14.0 LUFS, {DURATION:.2f}s)...")
    master_wav = build_audio_master()

    print(f"[2/3] Loading Masked PCBs & 500x BGA plates & streaming {N_FRAMES} frames with 0.84s smooth optical transitions (2 workers)...")
    scenes = load_all_scenes()
    fonts = load_fonts()
    vig = make_vignette_mask()
    _WORKER_STATE.update({"scenes": scenes, "fonts": fonts, "vig": vig})

    cmd = [
        FFMPEG, "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0",
        "-i", str(master_wav),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-aac_coder", "twoloop", "-aac_pns", "0", "-aac_is", "0", "-aac_tns", "0", "-b:a", "192k", "-ar", str(SR),
        "-movflags", "+faststart", "-shortest",
        str(OUT_MP4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t_ren = time.time()
    ctx = mp.get_context("fork")
    with ctx.Pool(processes=2) as pool:
        for fi, raw_bytes in enumerate(pool.imap(_render_worker, range(N_FRAMES), chunksize=8)):
            proc.stdin.write(raw_bytes)
            if (fi + 1) % 300 == 0 or fi == N_FRAMES - 1:
                el = time.time() - t_ren
                fps_now = (fi + 1) / max(0.01, el)
                eta = (N_FRAMES - fi - 1) / max(0.01, fps_now)
                print(f"  Frame {fi+1:4d}/{N_FRAMES} ({100*(fi+1)/N_FRAMES:5.1f}%) · {fps_now:4.2f} fps · elapsed {el:5.1f}s · ETA {eta:3.0f}s", flush=True)

    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"ffmpeg failed with exit code {ret}")
    sz_mb = OUT_MP4.stat().st_size / (1024 * 1024)
    print(f"[3/3] DONE! Wrote {OUT_MP4} ({sz_mb:.2f} MB) in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true", help="Render 12 keyframes (including all 4 mid-transition dissolves) + contact sheet")
    args = ap.parse_args()
    if args.preview:
        run_preview()
    else:
        run_production()
