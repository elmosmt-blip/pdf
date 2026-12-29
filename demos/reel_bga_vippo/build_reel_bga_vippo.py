#!/usr/bin/env python3
"""
SMTInsider Reel #9 — BGA Via-in-Pad Solder Wicking & VIPPO (IPC-4761 Type VII · Cinema-Interactive v5.5 PRO VFX)
=================================================================================================================
Exact verified HDI / SMT physics from src/engine/calculators/ext_hdi_bga.js & Young-Laplace mechanics:
  - 0.50 mm pitch BGA (dogboneFeasible = false, outerChannelGap = 0.24 mm, 0.26 mm pad, 0.30 mm SAC305 ball):
      * BGA ball volume (D = 0.30 mm):         14.1 nL
      * Reflowed paste metal (50% vol, 4 mil):  2.5 nL
      * Total molten solder per BGA joint:     16.6 nL
  - Open Unplugged Via in Pad (0.10 mm finished ID x 1.6 mm PCB):
      * Open via barrel volume:                12.6 nL (76% of total BGA solder!)
      * Young-Laplace capillary suction at 245 C (SAC305 gamma=0.50 N/m, theta=25 deg):
          dP = 2*gamma*cos(theta)/r = 18.1 kPa (~250 mm molten solder rise height!)
      * Result: vacuum-straw solder drainage -> starved/open BGA joint + bottom solder protrusion
  - Cheap Bottom Solder-Mask Tenting Trap (IPC-4761 Type II/VI):
      * Trapped air & flux volatiles outgas at 245 C -> massive ~50% gas void inside BGA ball
      * Fails IPC-A-610 Class 2/3 maximum void limit (<= 25% of ball cross-sectional area)
  - Production-Safe Fix — VIPPO (IPC-4761 Type VII, Via-in-Pad Plated Over):
      * Non-conductive epoxy resin plug fills 100% of barrel (zero air, zero wicking path)
      * Copper cap plating >= 12 um planarized flat (dimple <= 25 um)
      * 100% solder retained (16.6 nL), X-ray voids < 8% (3x margin below IPC-A-610 25% limit)

PRO VFX Upgrade (Cinema-Interactive v5.5):
  - Multi-layer 1/4-res Gaussian Additive Optical Bloom compositor (true lens glow + anamorphic flares)
  - Optical Chromatic Aberration (RGB split) + Impact Micro-Shake + Light-Sweep act transitions
  - Act 1: Metallic specular sweep + Volumetric AXI X-Ray beam + Holographic grid + Sonar Defect Lock-On reticles
  - Act 2: Infrared 245 C Reflow heat glow + 26-particle molten solder capillary stream + stress fracture spark
  - Act 3: 28-bubble thermal outgassing plume + shockwave rings + Live 5x5 AXI AI Void Detection sweep
  - Act 4: Holographic Emerald Laser-Plasma Split-Scanner + sparks + VIPPO Healing Wave + Hourglass wireframe + Cu sheen
  - Act 5: Kinetic slide-in Design Rule card + diagonal glass specular sheen + Golden Anamorphic Outro
  - Cinema Sound Design: Sidechain-ducked bed, sub-bass impacts, filtered noise whooshes, thermal hiss, AI pings,
    laser shimmer & crystalline harmonic chord -> 2-pass EBU R128 (-14.0 LUFS, TP <= -1.2 dBFS)
"""
import argparse
import json
import math
import re
import subprocess
import time
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path("/home/user/pdf")
REEL_DIR = ROOT / "demos/reel_bga_vippo"
SCENES_DIR = REEL_DIR / "scenes"
AUDIO_DIR = REEL_DIR / "audio"
BUILD_DIR = REEL_DIR / "build"
BUILD_DIR.mkdir(parents=True, exist_ok=True)
OUT_MP4 = REEL_DIR / "SMTInsider_BGA_VIPPO_9x16.mp4"
FFMPEG = "/tmp/c2v-bin/ffmpeg"

W, H = 1080, 1920
GW, GH = W // 4, H // 4  # 270x480 quarter-res optical bloom buffer (16x faster!)
FPS = 30
DURATION = 112.00
N_FRAMES = int(round(DURATION * FPS))
SR = 48000

# Cinema-Interactive v5.5 Color Palette
C_WHITE = (246, 249, 255)
C_TEXT = (224, 232, 244)
C_MUTED = (144, 158, 178)
C_GOLD = (248, 200, 96)
C_AMBER = (255, 168, 58)
C_HEAT = (255, 118, 42)
C_CRIMSON = (255, 76, 82)
C_EMERALD = (64, 242, 166)
C_CYAN = (96, 226, 255)
C_SILVER = (226, 238, 252)
C_PANEL_BG = (8, 13, 21)

# Exact 5-Act Timeline synced to voice-00 RMS bursts (109.81 s speech -> 112.00 s master)
SHOTS = [
    (0.00,  15.00),  # Shot 0: s01a -> Volumetric AXI X-Ray scanner + Defect Lock-On -> s01b
    (15.00, 49.60),  # Shot 1: s02a (0.50 mm pitch, 16.6 nL vs 12.6 nL -76% drain, 18.1 kPa @ 245 C)
    (49.60, 69.90),  # Shot 2: 2A (49.6..61.8s s02b tented 50% void plume) + 2B (61.8..69.9s s03 5x5 AXI AI scan)
    (69.90, 98.60),  # Shot 3: s02a -> Emerald Laser-Plasma VIPPO Split-Scanner -> s02c
    (98.60, 112.00), # Shot 4: s04  (Glass-Sheen Design Rule Card + Golden Anamorphic Outro)
]

T_XRAY_0, T_XRAY_1 = 5.80, 8.80
T_SHOT2_SPLIT = 61.80
T_SLIDER_0, T_SLIDER_1 = 75.50, 83.50
T_OUTRO_0 = 107.60

# Pixel-measured defect ball centroids on s01b_bga_xray_reveal.png (1080x1920 normalized)
S01B_RED_BALLS = [
    (0.386, 0.484),
    (0.437, 0.496),
    (0.495, 0.460),
    (0.495, 0.508),
    (0.548, 0.494),
    (0.560, 0.470),
    (0.608, 0.482),
]

# Pixel-measured 5x5 AXI X-ray void ball coordinates on s03_xray_inspection.png (1080x1920 normalized)
S03_FAIL_BALLS = [
    (0.229, 0.333, "48%"),
    (0.381, 0.344, "54%"),
    (0.205, 0.428, "51%"),
    (0.342, 0.413, "58%"),
    (0.485, 0.424, "39%"),
    (0.338, 0.499, "56%"),
    (0.211, 0.576, "47%"),
    (0.204, 0.651, "43%"),
]
S03_PASS_BALLS = [
    (0.642, 0.352, "6%"),
    (0.764, 0.352, "5%"),
    (0.642, 0.426, "7%"),
    (0.764, 0.426, "5%"),
    (0.642, 0.500, "6%"),
    (0.764, 0.500, "4%"),
    (0.642, 0.574, "7%"),
    (0.764, 0.574, "6%"),
    (0.642, 0.648, "5%"),
    (0.764, 0.648, "6%"),
]

# Deterministic cleanroom ambient bokeh particles (x0, y0, vx, vy, radius, phase, tint)
_RNG = np.random.default_rng(4761)
AMBIENT_DUST = [
    (
        float(_RNG.uniform(0.04, 0.96)),
        float(_RNG.uniform(0.04, 0.96)),
        float(_RNG.uniform(-0.008, 0.008)),
        float(_RNG.uniform(-0.014, -0.004)),
        float(_RNG.uniform(2.0, 6.2)),
        float(_RNG.uniform(0.0, 6.28)),
        i % 3,
    )
    for i in range(32)
]

# Deterministic molten solder wicking particles for Act 2
WICK_PARTICLES = [
    (
        float(_RNG.uniform(-0.016, 0.016)),  # lane x offset inside via barrel
        float(_RNG.uniform(0.0, 1.0)),       # phase
        float(_RNG.uniform(0.85, 1.35)),     # speed multiplier
        float(_RNG.uniform(3.5, 8.0)),       # radius
    )
    for _ in range(28)
]

# Deterministic thermal outgassing bubbles for Act 3A
GAS_BUBBLES = [
    (
        float(_RNG.uniform(-0.022, 0.022)),  # barrel x offset
        float(_RNG.uniform(0.0, 1.0)),       # phase
        float(_RNG.uniform(0.75, 1.35)),     # speed multiplier
        float(_RNG.uniform(4.5, 12.5)),      # base radius
        float(_RNG.uniform(0.0, 6.28)),      # wobble phase
    )
    for _ in range(28)
]

# Deterministic emerald plasma sparks for Act 4 split-scanner
LASER_SPARKS = [
    (
        float(_RNG.uniform(0.30, 0.72)),     # normalized y along cut
        float(_RNG.uniform(0.0, 1.0)),       # phase
        float(_RNG.uniform(40.0, 165.0)),    # drift dx left
        float(_RNG.uniform(-55.0, 55.0)),    # drift dy
        float(_RNG.uniform(2.0, 5.2)),       # radius
    )
    for _ in range(30)
]


def clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else (hi if v > hi else v)


def smoothstep(a, b, x):
    if b <= a:
        return 1.0 if x >= b else 0.0
    t = clamp((x - a) / (b - a))
    return t * t * (3.0 - 2.0 * t)


def ease_in_out_cubic(t):
    t = clamp(t)
    return 4.0 * t * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def ease_out_back(t):
    t = clamp(t)
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)


def load_fonts():
    return {
        "brand":   ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 28),
        "tag":     ImageFont.truetype("/tmp/ttf/JetBrainsMono-Medium.ttf", 19),
        "card_k":  ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 18),
        "card_s":  ImageFont.truetype("/tmp/ttf/JetBrainsMono-Medium.ttf", 16),
        "card_xs": ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 14),
        "card_t":  ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 22),
        "hud_lbl": ImageFont.truetype("/tmp/ttf/JetBrainsMono-Medium.ttf", 16),
        "hud_val": ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 26),
        "hud_sm":  ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 16),
        "badge":   ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 16),
        "sub":     ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 33),
        "rule_k":  ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 18),
        "rule_h":  ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 34),
        "rule_b":  ImageFont.truetype("/tmp/ttf/Inter-Medium.ttf", 24),
        "rule_m":  ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 19),
        "outro_b": ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 56),
        "outro_s": ImageFont.truetype("/tmp/ttf/JetBrainsMono-Medium.ttf", 21),
    }


def fit_frame(path: Path) -> np.ndarray:
    im = Image.open(path).convert("RGB")
    iw, ih = im.size
    scale = max(W / iw, H / ih)
    nw, nh = int(round(iw * scale)), int(round(ih * scale))
    im = im.resize((nw, nh), Image.LANCZOS)
    x0 = (nw - W) // 2
    y0 = (nh - H) // 2
    im = im.crop((x0, y0, x0 + W, y0 + H))
    return np.array(im, dtype=np.uint8)


def make_vignette_mask() -> np.ndarray:
    y = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    x = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    top_fade = np.clip((y - 0.03) / 0.16, 0.0, 1.0)
    bot_fade = np.clip((0.97 - y) / 0.18, 0.0, 1.0)
    rad = 1.0 - 0.11 * (x * x)
    m = (0.64 + 0.36 * (top_fade * bot_fade)) * rad
    return m[:, :, None].astype(np.float32)


def kb_crop(arr: np.ndarray, z: float, px: float = 0.0, py: float = 0.0):
    cw = W / z
    ch = H / z
    cx = W * 0.5 + px * W
    cy = H * 0.5 + py * H
    x0 = clamp(cx - cw * 0.5, 0.0, W - cw)
    y0 = clamp(cy - ch * 0.5, 0.0, H - ch)
    box = (x0, y0, x0 + cw, y0 + ch)
    im = Image.fromarray(arr).resize((W, H), Image.BILINEAR, box=box)

    def mfn(nx, ny):
        return ((nx * W - x0) / cw * W, (ny * H - y0) / ch * H)

    return np.array(im, dtype=np.uint8), mfn


def apply_chromatic_aberration(arr: np.ndarray, shift_px: int) -> np.ndarray:
    """Fast horizontal RGB optical split for impact moments & high-energy transitions."""
    if shift_px <= 0:
        return arr
    out = arr.copy()
    out[:, shift_px:, 0] = arr[:, :-shift_px, 0]       # Red shifted right
    out[:, :-shift_px, 2] = arr[:, shift_px:, 2]       # Blue shifted left
    return out


def compute_camera_shake(t: float) -> tuple[float, float, float, int]:
    """
    Returns (shake_px, shake_py, punch_zoom, chroma_px) for dramatic engineering impacts:
      - 7.35s: AXI X-Ray defect lock-on
      - 36.30s: 18.1 kPa capillary suction onset
      - 42.80s: Starved BGA open joint fracture
      - 54.80s: 50% outgassing void explosion
      - 83.25s: VIPPO Type VII lock-in pulse
    """
    impacts = [
        (7.35,  0.42, 0.0022, 0.008, 3),
        (36.30, 0.55, 0.0028, 0.010, 3),
        (42.80, 0.65, 0.0042, 0.015, 5),
        (54.80, 0.70, 0.0048, 0.018, 6),
        (83.25, 0.55, 0.0014, 0.012, 2),
    ]
    sx = sy = pz = 0.0
    ca = 0
    for ti, dur, amp, zamp, camp in impacts:
        dt = t - ti
        if 0.0 <= dt <= dur:
            env = math.exp(-dt * (6.2 / dur)) * math.sin(math.pi * clamp(dt / 0.05))
            sx += amp * env * math.sin(dt * 95.0)
            sy += amp * env * math.cos(dt * 78.0) * 0.75
            pz += zamp * math.exp(-dt * (4.8 / dur)) * math.sin(math.pi * clamp(dt / 0.12))
            ca = max(ca, int(round(camp * math.exp(-dt * (7.5 / dur)))))
    # Add subtle optical RGB split right at act transitions
    for ts in [SHOTS[1][0], SHOTS[2][0], T_SHOT2_SPLIT, SHOTS[3][0], SHOTS[4][0]]:
        ad = abs(t - ts)
        if ad < 0.16:
            p = 1.0 - ad / 0.16
            ca = max(ca, int(round(6 * p * p)))
            pz += 0.022 * p * p
    return sx, sy, pz, ca


# ---------------------------------------------------------------------------
# CINEMA SOUND DESIGN + 2-PASS EBU R128 -14.0 LUFS MASTERING (voice-00)
# ---------------------------------------------------------------------------
def read_wav_mono(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as w:
        sr = w.getframerate()
        n = w.getnframes()
        ch = w.getnchannels()
        raw = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float64) / 32768.0
        if ch == 2:
            raw = raw.reshape(-1, 2).mean(axis=1)
    if sr != SR:
        new_n = int(round(len(raw) * SR / sr))
        raw = np.interp(np.linspace(0, 1, new_n), np.linspace(0, 1, len(raw)), raw)
    return raw


def add_stereo(mix, t0, sig, gain=1.0, pan=0.0):
    i0 = int(round(t0 * SR))
    if i0 < 0:
        sig = sig[-i0:]
        i0 = 0
    if i0 >= len(mix) or len(sig) == 0:
        return
    i1 = min(len(mix), i0 + len(sig))
    seg = sig[: i1 - i0] * gain
    gl = math.sqrt(0.5 * (1.0 - pan))
    gr = math.sqrt(0.5 * (1.0 + pan))
    mix[i0:i1, 0] += seg * gl
    mix[i0:i1, 1] += seg * gr


def bandpass_noise(dur: float, f_lo: float, f_hi: float, seed: int = 1) -> np.ndarray:
    n = int(round(dur * SR))
    rng = np.random.default_rng(seed)
    x = rng.standard_normal(n)
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    mask = (freqs >= f_lo) & (freqs <= f_hi)
    # Soft cosine rolloff edges
    filt = np.zeros_like(freqs)
    filt[mask] = 1.0
    return np.fft.irfft(spec * filt, n=n)


def synth_sub_impact(dur=0.85, f0=105.0, f1=38.0, gain=1.0):
    """Deep cinema sub-bass hit with crisp transient click."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 * ((f1 / f0) ** np.clip(t / 0.25, 0.0, 1.0))
    ph = 2 * np.pi * np.cumsum(f) / SR
    sub = np.sin(ph) * np.exp(-t * 4.8) * np.clip(t / 0.008, 0.0, 1.0)
    click = bandpass_noise(dur, 900.0, 3400.0, seed=11) * np.exp(-t * 38.0) * 0.25
    return (sub + click) * gain


def synth_whoosh(dur=0.65, f_lo=260.0, f_hi=2800.0, gain=1.0, seed=3):
    """Optical light-sweep whoosh for high-energy scene transitions."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = (np.sin(np.pi * t / dur) ** 1.6)
    nz = bandpass_noise(dur, f_lo, f_hi, seed=seed)
    nz /= max(1e-6, np.max(np.abs(nz)))
    tone = 0.28 * np.sin(2 * np.pi * np.cumsum(np.linspace(140.0, 420.0, n)) / SR)
    return (0.78 * nz + tone) * env * gain


def synth_xray_beam(dur=3.0, gain=1.0):
    """Volumetric AXI X-Ray hum + rising holographic shimmer."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.sin(np.pi * t / dur) ** 0.85
    f = 190.0 * ((840.0 / 190.0) ** (t / dur))
    ph = 2 * np.pi * np.cumsum(f) / SR
    hum = 0.45 * np.sin(ph) + 0.22 * np.sin(2 * ph) + 0.14 * np.sin(3 * ph)
    air = bandpass_noise(dur, 1400.0, 4800.0, seed=7)
    air /= max(1e-6, np.max(np.abs(air)))
    return (hum + 0.30 * air) * env * gain


def synth_suction_drop(dur=2.0, f0=560.0, f1=98.0, gain=1.0):
    """Capillary molten solder suction drop + high-frequency liquid sizzle."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.sin(np.pi * t / dur) ** 0.85
    f = f0 * ((f1 / f0) ** (t / dur))
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = 0.55 * np.sin(ph) + 0.25 * np.sin(2 * ph)
    hiss = bandpass_noise(dur, 1800.0, 6000.0, seed=19)
    hiss /= max(1e-6, np.max(np.abs(hiss)))
    return (body + 0.26 * hiss) * env * gain


def synth_bubble_burst(dur=1.4, gain=1.0):
    """Thermal outgassing bubble rumble + pressure pop at 245 C."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.clip(t / 0.12, 0.0, 1.0) * np.exp(-np.maximum(0.0, t - 0.15) * 2.2)
    # Rapid pitched bubble pops
    sig = np.zeros(n)
    for k, (bt, f0) in enumerate([(0.05, 190), (0.18, 260), (0.30, 320), (0.42, 240), (0.56, 380)]):
        i0 = int(bt * SR)
        m = min(n - i0, int(0.14 * SR))
        if m > 0:
            tb = np.arange(m) / SR
            fb = f0 * (1.0 + 1.4 * tb / 0.14)
            sig[i0:i0 + m] += np.sin(2 * np.pi * np.cumsum(fb) / SR) * np.exp(-tb * 24.0) * 0.45
    hiss = bandpass_noise(dur, 600.0, 3200.0, seed=29)
    hiss /= max(1e-6, np.max(np.abs(hiss)))
    return (sig + 0.35 * hiss * env) * gain


def synth_ai_ping(dur=0.18, f0=1180.0, gain=1.0):
    """Crisp industrial AXI AI defect lock-on ping."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.exp(-t * 24.0) * np.clip(t / 0.004, 0.0, 1.0)
    return (0.72 * np.sin(2 * np.pi * f0 * t) + 0.28 * np.sin(2 * np.pi * (f0 * 1.5) * t)) * env * gain


def synth_laser_wipe(dur=2.8, gain=1.0):
    """Holographic emerald plasma wipe shimmer for VIPPO split-scanner."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.sin(np.pi * t / dur) ** 0.9
    f = 240.0 * ((960.0 / 240.0) ** (t / dur))
    ph = 2 * np.pi * np.cumsum(f) / SR
    shim = 0.42 * np.sin(ph) + 0.28 * np.sin(1.5 * ph) + 0.18 * np.sin(2.0 * ph)
    air = bandpass_noise(dur, 2000.0, 7000.0, seed=41)
    air /= max(1e-6, np.max(np.abs(air)))
    return (shim + 0.28 * air) * env * gain


def synth_chime(freqs=(523.25, 659.25, 783.99, 1046.5), dur=1.25, gain=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for k, f in enumerate(freqs):
        env = np.exp(-t * (2.6 + k * 0.55)) * np.clip(t / 0.012, 0.0, 1.0)
        sig += (0.8 * np.sin(2 * np.pi * f * t) + 0.2 * np.sin(4 * np.pi * f * t)) * env
    return sig * (gain / max(1, len(freqs)))


def synth_ambient_bed(dur=DURATION):
    n = int(dur * SR)
    t = np.arange(n) / SR
    bed = (
        0.44 * np.sin(2 * np.pi * 55.0 * t)
        + 0.24 * np.sin(2 * np.pi * 110.0 * t + 0.35 * np.sin(2 * np.pi * 0.11 * t))
        + 0.16 * np.sin(2 * np.pi * 165.0 * t + 0.20 * np.sin(2 * np.pi * 0.06 * t))
        + 0.10 * np.sin(2 * np.pi * 220.0 * t)
        + 0.06 * np.sin(2 * np.pi * 329.63 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.05 * t))
    )
    return bed * np.clip(t / 1.5, 0.0, 1.0) * np.clip((dur - t) / 2.2, 0.0, 1.0)


def build_audio_master() -> Path:
    n_tot = int(round(DURATION * SR))
    vo_bus = np.zeros((n_tot, 2), dtype=np.float64)
    sfx_bus = np.zeros((n_tot, 2), dtype=np.float64)

    for t0, path in [
        (0.00,  AUDIO_DIR / "vo_01_hook.wav"),
        (15.00, AUDIO_DIR / "vo_02_wicking.wav"),
        (49.60, AUDIO_DIR / "vo_03_tenting_trap.wav"),
        (69.90, AUDIO_DIR / "vo_04_vippo_fix.wav"),
        (98.60, AUDIO_DIR / "vo_05_rule.wav"),
    ]:
        add_stereo(vo_bus, t0, read_wav_mono(path), gain=0.95, pan=0.0)

    # Compute smooth voice RMS envelope for automatic sidechain ducking of ambient bed!
    vo_mono = np.abs(vo_bus[:, 0])
    win = int(0.12 * SR)
    kernel = np.ones(win) / win
    vo_env = np.convolve(vo_mono, kernel, mode="same")
    duck = 1.0 - 0.52 * np.clip(vo_env / 0.06, 0.0, 1.0)

    bed = synth_ambient_bed(DURATION) * duck
    sfx_bus[:, 0] += bed * 0.024
    sfx_bus[:, 1] += bed * 0.024

    # Act transitions: crisp optical whooshes
    for idx, ts in enumerate([14.80, 49.40, 61.60, 69.70, 98.40]):
        add_stereo(sfx_bus, ts, synth_whoosh(0.55, 240.0, 2600.0, 0.095, seed=10 + idx), pan=(-0.12 if idx % 2 else 0.12))

    # Act 1: Volumetric AXI X-Ray beam + defect radar lock-on pings + sub hit
    add_stereo(sfx_bus, 5.75, synth_xray_beam(3.0, 0.125), pan=0.0)
    add_stereo(sfx_bus, 7.35, synth_sub_impact(0.75, 96.0, 38.0, 0.14), pan=0.0)
    for k, pt in enumerate([6.95, 7.20, 7.45, 7.70]):
        add_stereo(sfx_bus, pt, synth_ai_ping(0.16, 980.0 + k * 90.0, 0.065), pan=-0.2 + 0.13 * k)

    # Act 2: Capillary suction 18.1 kPa drop + crack sub-bass fracture impact
    add_stereo(sfx_bus, 36.10, synth_suction_drop(2.1, 560.0, 96.0, 0.135), pan=0.0)
    add_stereo(sfx_bus, 42.75, synth_sub_impact(0.85, 115.0, 36.0, 0.175), pan=-0.08)

    # Act 3A: Thermal outgassing bubble plume + 50% void explosion hit
    add_stereo(sfx_bus, 54.40, synth_bubble_burst(1.5, 0.125), pan=0.08)
    add_stereo(sfx_bus, 54.78, synth_sub_impact(0.85, 120.0, 38.0, 0.17), pan=0.0)

    # Act 3B: 5x5 AXI X-Ray AI Void Detection lock-on pings
    for k in range(6):
        add_stereo(sfx_bus, 62.35 + k * 0.52, synth_ai_ping(0.15, 860.0 + (k % 3) * 140.0, 0.062), pan=-0.25 + 0.10 * k)

    # Act 4: Holographic Emerald Laser-Plasma Wipe + VIPPO Lock-In Harmonic Chord!
    add_stereo(sfx_bus, 75.50, synth_laser_wipe(3.2, 0.13), pan=-0.15)
    add_stereo(sfx_bus, 79.20, synth_laser_wipe(3.6, 0.115), pan=0.10)
    add_stereo(sfx_bus, 83.20, synth_sub_impact(0.70, 92.0, 42.0, 0.13), pan=0.0)
    add_stereo(sfx_bus, 83.22, synth_chime((523.25, 659.25, 783.99, 1174.66), 1.45, 0.16), pan=0.12)

    # Act 5: Design Rule tactile bullet ticks + Golden Outro shimmer chord
    for bt in [100.10, 102.20, 104.30]:
        add_stereo(sfx_bus, bt, synth_ai_ping(0.11, 1320.0, 0.055), pan=0.0)
    add_stereo(sfx_bus, 107.60, synth_chime((440.0, 523.25, 659.25, 783.99, 1046.5), 2.10, 0.15), pan=0.0)

    mix = vo_bus + sfx_bus
    peak = np.max(np.abs(mix))
    if peak > 0.90:
        mix *= 0.90 / peak

    raw_wav = BUILD_DIR / "audio_raw.wav"
    pcm = np.clip(mix * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(raw_wav), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())

    master_wav = BUILD_DIR / "audio_master_14lufs.wav"
    p1 = subprocess.run(
        [
            FFMPEG, "-y", "-i", str(raw_wav),
            "-af", "alimiter=limit=0.82:level=disabled,loudnorm=I=-14.0:TP=-1.5:LRA=7:print_format=json",
            "-f", "null", "-",
        ],
        capture_output=True, text=True, check=True,
    )
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.S)
    st = json.loads(m.group(0))
    ln2 = (
        f"alimiter=limit=0.82:level=disabled,"
        f"loudnorm=I=-14.0:TP=-1.5:LRA=7:linear=true:"
        f"measured_I={st['input_i']}:measured_TP={st['input_tp']}:"
        f"measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}:"
        f"offset={st['target_offset']},"
        f"alimiter=limit=0.81:level=disabled"
    )
    subprocess.run(
        [FFMPEG, "-y", "-loglevel", "error", "-i", str(raw_wav), "-af", ln2, "-ar", str(SR), "-ac", "2", str(master_wav)],
        check=True,
    )
    return master_wav


# ---------------------------------------------------------------------------
# PRO VFX OPTICAL BLOOM HELPERS (Quarter-Res Additive Glow Buffer)
# ---------------------------------------------------------------------------
def glow_circle(gdraw: ImageDraw.ImageDraw, x: float, y: float, r: float, color, intensity: float):
    if intensity <= 0.01 or r <= 0.5:
        return
    gx, gy, gr = x * 0.25, y * 0.25, max(1.0, r * 0.25)
    c = tuple(int(clamp(v * intensity, 0, 255)) for v in color)
    gdraw.ellipse((gx - gr, gy - gr, gx + gr, gy + gr), fill=c)


def glow_line(gdraw: ImageDraw.ImageDraw, x0: float, y0: float, x1: float, y1: float, w: float, color, intensity: float):
    if intensity <= 0.01:
        return
    c = tuple(int(clamp(v * intensity, 0, 255)) for v in color)
    gdraw.line([(x0 * 0.25, y0 * 0.25), (x1 * 0.25, y1 * 0.25)], fill=c, width=max(1, int(round(w * 0.25))))


def glow_anamorphic_flare(gdraw: ImageDraw.ImageDraw, cx: float, cy: float, half_w: float,
                          color, intensity: float):
    """Horizontal cinema anamorphic lens flare streak + hot white-tinted core."""
    if intensity <= 0.01:
        return
    glow_line(gdraw, cx - half_w, cy, cx + half_w, cy, 10, color, intensity * 0.65)
    glow_line(gdraw, cx - half_w * 0.45, cy, cx + half_w * 0.45, cy, 18, color, intensity * 0.85)
    glow_circle(gdraw, cx, cy, 34, C_WHITE, intensity * 0.70)


def draw_ambient_bokeh(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, t: float, act_tint):
    """Subtle floating cleanroom bokeh particles in deep studio shadows for 3D camera depth."""
    for x0, y0, vx, vy, r, ph, kind in AMBIENT_DUST:
        nx = (x0 + vx * t) % 1.0
        ny = (y0 + vy * t) % 1.0
        # Keep clear of the central HUD text and subtitle readability core
        if 0.06 < ny < 0.23 and nx > 0.44:
            continue
        if 0.78 < ny < 0.87:
            continue
        twinkle = 0.45 + 0.55 * math.sin(t * 1.4 + ph)
        px, py = nx * W, ny * H
        col = act_tint if kind == 0 else (C_GOLD if kind == 1 else C_CYAN)
        a = int(34 * twinkle)
        draw.ellipse((px - r, py - r, px + r, py + r), fill=(*col, a))
        if r > 4.0:
            glow_circle(gdraw, px, py, r * 3.5, col, 0.14 * twinkle)


def draw_progress_bar(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, t: float, alpha: float = 1.0):
    """Ultra-sleek 3px top cinema telemetry progress bar with 5 act ticks & glowing playhead."""
    if alpha <= 0.01:
        return
    x0, x1, y = 44, W - 44, 24
    p = clamp(t / DURATION)
    px = x0 + (x1 - x0) * p
    draw.rounded_rectangle((x0, y, x1, y + 4), radius=2, fill=(36, 48, 66, int(145 * alpha)))
    # Color shifts by engineering story arc
    if t < 15.0:
        col = C_CYAN
    elif t < 69.9:
        col = C_CRIMSON
    elif t < 98.6:
        col = C_EMERALD
    else:
        col = C_GOLD
    draw.rounded_rectangle((x0, y, max(x0 + 4, int(px)), y + 4), radius=2, fill=(*col, int(235 * alpha)))
    for ts, _ in SHOTS[1:]:
        tx = x0 + int((x1 - x0) * (ts / DURATION))
        draw.line([(tx, y - 2), (tx, y + 6)], fill=(12, 18, 28, int(220 * alpha)), width=2)
    draw.ellipse((px - 5, y - 3, px + 5, y + 7), fill=(*C_WHITE, int(250 * alpha)))
    glow_circle(gdraw, px, y + 2, 18, col, 0.55 * alpha)


def draw_transition_flare(gdraw: ImageDraw.ImageDraw, t: float):
    """High-energy anamorphic light-sweep across act cuts."""
    for ts, col in [
        (SHOTS[1][0], C_CYAN),
        (SHOTS[2][0], C_AMBER),
        (T_SHOT2_SPLIT, C_CRIMSON),
        (SHOTS[3][0], C_EMERALD),
        (SHOTS[4][0], C_GOLD),
    ]:
        dt = t - ts
        if abs(dt) < 0.22:
            p = 1.0 - abs(dt) / 0.22
            # Sweep bright vertical beam rapidly left->right across cut
            sx = W * (0.5 + (dt / 0.22) * 0.55)
            glow_line(gdraw, sx, 0, sx, H, 85, col, 0.52 * p * p)
            glow_anamorphic_flare(gdraw, sx, H * 0.48, 420 * p, col, 0.65 * p * p)


def draw_tactical_reticle(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw,
                          cx: float, cy: float, r: float, color, alpha: float,
                          label: str = "", font=None, sonar_p: float = 1.0):
    """Crisp industrial AXI corner-bracket lock-on reticle + optional expanding sonar ring."""
    if alpha <= 0.01:
        return
    a = int(245 * alpha)
    arm = max(6.0, r * 0.36)
    x0, y0, x1, y1 = cx - r, cy - r, cx + r, cy + r
    # 4 corner brackets
    for (px, py, dx, dy) in [
        (x0, y0, arm, arm),
        (x1, y0, -arm, arm),
        (x0, y1, arm, -arm),
        (x1, y1, -arm, -arm),
    ]:
        draw.line([(px, py), (px + dx, py)], fill=(*color, a), width=2)
        draw.line([(px, py), (px, py + dy)], fill=(*color, a), width=2)
    draw.ellipse((cx - 2, cy - 2, cx + 2, cy + 2), fill=(*color, a))
    glow_circle(gdraw, cx, cy, r * 1.15, color, 0.28 * alpha)

    if 0.0 < sonar_p < 1.0:
        sr = r * (1.0 + 1.8 * sonar_p)
        sa = int(220 * (1.0 - sonar_p) * alpha)
        draw.ellipse((cx - sr, cy - sr, cx + sr, cy + sr), outline=(*color, sa), width=2)

    if label and font is not None:
        tb = draw.textbbox((0, 0), label, font=font)
        lw, lh = tb[2] - tb[0], tb[3] - tb[1]
        lx = int(cx - lw * 0.5)
        ly = int(y0 - lh - 10)
        draw.rounded_rectangle((lx - 5, ly - 2, lx + lw + 5, ly + lh + 4), radius=4,
                               fill=(10, 14, 22, int(225 * alpha)), outline=(*color, int(185 * alpha)), width=1)
        draw.text((lx, ly), label, font=font, fill=(*color, a))


# ---------------------------------------------------------------------------
# ACT-SPECIFIC CINEMA VFX RENDERERS
# ---------------------------------------------------------------------------
def draw_xray_volumetric_scanner(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw,
                                 fonts, sx: int, t: float, alpha: float):
    """Volumetric AXI X-Ray scan beam with holographic grid, energy trail & kV telemetry."""
    if alpha <= 0.01 or not (12 < sx < W - 12):
        return
    y_top, y_bot = 485, 1340
    # Volumetric cyan glow trail behind beam
    for k in range(6):
        dx = k * 24
        tx0 = max(0, sx - (dx + 24))
        tx1 = max(0, sx - dx)
        if tx1 > tx0:
            fa = int((46 - k * 7) * alpha)
            draw.rectangle((tx0, y_top, tx1, y_bot), fill=(*C_CYAN, fa))
    # Subtle holographic scan grid inside trailing ribbon
    gx0 = max(24, sx - 135)
    for gy in range(y_top + 20, y_bot, 48):
        draw.line([(gx0, gy), (sx, gy)], fill=(*C_CYAN, int(36 * alpha)), width=1)
    for gx in range(sx - 36, gx0, -36):
        draw.line([(gx, y_top), (gx, y_bot)], fill=(*C_CYAN, int(32 * alpha)), width=1)

    # Intense white-hot laser core + bloom
    draw.line([(sx, y_top), (sx, y_bot)], fill=(*C_CYAN, int(120 * alpha)), width=14)
    draw.line([(sx, y_top), (sx, y_bot)], fill=(*C_WHITE, int(252 * alpha)), width=3)
    glow_line(gdraw, sx, y_top, sx, y_bot, 52, C_CYAN, 0.72 * alpha)
    glow_anamorphic_flare(gdraw, sx, 920, 220, C_CYAN, 0.58 * alpha)

    # Floating scanner telemetry badge
    lbl = "AXI-3D SCAN // 130 kV · 42 uA"
    tb = draw.textbbox((0, 0), lbl, font=fonts["card_s"])
    lw = tb[2] - tb[0]
    px0 = clamp(sx - lw // 2 - 14, 30, W - lw - 58)
    draw.rounded_rectangle((px0, 466, px0 + lw + 28, 500), radius=8,
                           fill=(8, 22, 34, int(238 * alpha)), outline=(*C_CYAN, int(230 * alpha)), width=1)
    draw.text((px0 + 14, 474), lbl, font=fonts["card_s"], fill=(*C_CYAN, int(252 * alpha)))


def draw_molten_wicking_vfx(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw,
                            mfn, t: float, alpha: float):
    """
    Act 2 PRO VFX:
      - Infrared 245 C reflow glow around copper barrel & molten solder
      - 28 accelerating molten-solder particles streaming down the open 0.1 mm barrel
      - Young-Laplace converging suction vectors at via throat
      - Animated downward chevron pulse core
    """
    if alpha <= 0.01:
        return
    # 1. Infrared reflow oven glow along barrel (pulsing gently at 245 C)
    heat_p = (0.78 + 0.22 * math.sin(t * 5.2)) * alpha
    p_top = mfn(0.500, 0.495)
    p_bot = mfn(0.500, 0.695)
    glow_line(gdraw, p_top[0], p_top[1], p_bot[0], p_bot[1], 115, C_HEAT, 0.34 * heat_p)
    glow_circle(gdraw, p_bot[0], p_bot[1] + 22, 85, C_AMBER, 0.32 * heat_p)

    # 2. Converging Young-Laplace suction curves pulling solder from ball into barrel throat
    for side in (-1, 1):
        for k in range(3):
            u = (t * 1.15 + k * 0.33) % 1.0
            nx = 0.500 + side * (0.078 * (1.0 - u) + 0.010)
            ny = 0.445 + 0.052 * (u ** 1.4)
            p = mfn(nx, ny)
            nx2 = 0.500 + side * (0.078 * (1.0 - min(1.0, u + 0.16)) + 0.010)
            ny2 = 0.445 + 0.052 * (min(1.0, u + 0.16) ** 1.4)
            p2 = mfn(nx2, ny2)
            fa = math.sin(math.pi * u) * alpha
            draw.line([p, p2], fill=(*C_AMBER, int(235 * fa)), width=3)
            glow_circle(gdraw, p2[0], p2[1], 16, C_AMBER, 0.35 * fa)

    # 3. 28 accelerating molten solder droplets streaming down barrel
    for dx, ph, spd, rad in WICK_PARTICLES:
        u = (t * 0.78 * spd + ph) % 1.0
        # Accelerate downward via gravity + 18.1 kPa capillary pull
        ua = u * u * 0.55 + u * 0.45
        ny = 0.482 + ua * 0.222
        nx = 0.500 + dx * (1.0 - 0.35 * ua)
        p = mfn(nx, ny)
        p_tail = mfn(nx, max(0.478, ny - 0.018 - 0.014 * ua))
        fade = math.sin(math.pi * u) * alpha
        # Molten silver-amber streak
        draw.line([p_tail, p], fill=(*C_AMBER, int(130 * fade)), width=max(2, int(rad * 0.9)))
        draw.line([p_tail, p], fill=(*C_SILVER, int(235 * fade)), width=max(1, int(rad * 0.45)))
        draw.ellipse((p[0] - rad * 0.65, p[1] - rad * 0.65, p[0] + rad * 0.65, p[1] + rad * 0.65),
                     fill=(255, 240, 205, int(245 * fade)))
        if rad > 5.8:
            glow_circle(gdraw, p[0], p[1], rad * 3.0, C_AMBER, 0.24 * fade)

    # 4. Crisp downward capillary chevrons on center axis
    for k in range(4):
        u = (t * 1.05 + k * 0.25) % 1.0
        ny = 0.492 + u * 0.195
        p = mfn(0.500, ny)
        fade = math.sin(math.pi * u) * alpha
        w = 18
        draw.line([(p[0] - w, p[1] - 10), (p[0], p[1] + 6), (p[0] + w, p[1] - 10)],
                  fill=(*C_CRIMSON, int(150 * fade)), width=8)
        draw.line([(p[0] - w, p[1] - 10), (p[0], p[1] + 6), (p[0] + w, p[1] - 10)],
                  fill=(255, 232, 185, int(250 * fade)), width=3)


def draw_stress_fracture_vfx(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw,
                             mfn, t: float, alpha: float):
    """Crimson mechanical stress / open-circuit arc flash across starved BGA joint crack (t >= 42.6s)."""
    if alpha <= 0.01:
        return
    pg = mfn(0.500, 0.432)
    pulse = 0.62 + 0.38 * math.sin(t * 11.0)
    # Double pulsing crimson ellipse around open gap
    draw.ellipse((pg[0] - 88, pg[1] - 32, pg[0] + 88, pg[1] + 32),
                 outline=(*C_CRIMSON, int(240 * alpha * pulse)), width=3)
    glow_circle(gdraw, pg[0], pg[1], 115, C_CRIMSON, 0.46 * alpha * pulse)

    # Expanding red alarm wave right at impact (42.8..44.2s) and periodic stress flash
    dt = t - 42.80
    if 0.0 <= dt <= 1.2:
        p = dt / 1.2
        rx, ry = 88 + 135 * p, 32 + 78 * p
        draw.ellipse((pg[0] - rx, pg[1] - ry, pg[0] + rx, pg[1] + ry),
                     outline=(*C_CRIMSON, int(230 * (1.0 - p) * alpha)), width=3)
        glow_anamorphic_flare(gdraw, pg[0], pg[1], 240 * (1.0 - p), C_CRIMSON, 0.72 * (1.0 - p) * alpha)

    # Subtle animated crack spark ticks along the top gap
    if math.sin(t * 23.0) > 0.25:
        pts = [
            (pg[0] - 58, pg[1] + 4),
            (pg[0] - 24, pg[1] - 8 + 4 * math.sin(t * 40)),
            (pg[0] + 6,  pg[1] + 7),
            (pg[0] + 34, pg[1] - 6),
            (pg[0] + 58, pg[1] + 3),
        ]
        draw.line(pts, fill=(255, 220, 210, int(225 * alpha)), width=2)
        glow_line(gdraw, pts[0][0], pts[0][1], pts[-1][0], pts[-1][1], 26, C_CRIMSON, 0.45 * alpha)


def draw_outgassing_explosion_vfx(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw,
                                  mfn, t: float, alpha: float):
    """
    Act 3A PRO VFX:
      - Overheated trapped vapor pocket glowing above the bottom mask tent
      - 28 turbulent glowing gas bubbles rising from y=0.680 -> 0.455 & expanding inside the 50% void
      - Radial shockwave pressure rings pulsing outward from the giant 50% void
    """
    if alpha <= 0.01:
        return
    p_bot = mfn(0.500, 0.684)
    p_void = mfn(0.500, 0.456)

    # Bottom trapped flux vapor heat glow
    glow_circle(gdraw, p_bot[0], p_bot[1] - 12, 95, C_HEAT, 0.44 * alpha)
    glow_line(gdraw, p_bot[0], p_bot[1], p_void[0], p_void[1], 88, C_AMBER, 0.24 * alpha)

    # 28 rising glowing gas/flux bubbles
    for dx, ph, spd, br, wph in GAS_BUBBLES:
        u = (t * 0.72 * spd + ph) % 1.0
        ny = 0.682 - u * 0.228
        nx = 0.500 + dx * (1.0 - 0.3 * u) + 0.010 * math.sin(u * 12.0 + wph)
        p = mfn(nx, ny)
        r = br * (0.45 + 1.15 * u)
        fade = math.sin(math.pi * u) * alpha
        # Bright hot core + crimson pressure rim
        draw.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r),
                     fill=(*C_AMBER, int(85 * fade)), outline=(*C_CRIMSON, int(235 * fade)), width=2)
        draw.ellipse((p[0] - r * 0.35, p[1] - r * 0.35, p[0] + r * 0.35, p[1] + r * 0.35),
                     fill=(255, 245, 210, int(195 * fade)))
        if r > 9.0:
            glow_circle(gdraw, p[0], p[1], r * 2.4, C_AMBER, 0.24 * fade)

    # Continuous expanding pressure shockwave rings around the 50% void
    for k in range(2):
        su = (t * 0.85 + k * 0.5) % 1.0
        sr = 76 + 85 * su
        sa = (1.0 - su) * alpha
        draw.ellipse((p_void[0] - sr, p_void[1] - sr, p_void[0] + sr, p_void[1] + sr),
                     outline=(*C_CRIMSON, int(215 * sa)), width=2)
    pulse = 0.70 + 0.30 * math.sin(t * 9.5)
    draw.ellipse((p_void[0] - 88, p_void[1] - 88, p_void[0] + 88, p_void[1] + 88),
                 outline=(*C_CRIMSON, int(245 * alpha * pulse)), width=3)
    glow_circle(gdraw, p_void[0], p_void[1], 110, C_CRIMSON, 0.26 * alpha * pulse)

    # Impact flash right on "explode during reflow — blowing 50% gas voids" (54.80s)
    dt = t - 54.80
    if 0.0 <= dt <= 0.85:
        p = 1.0 - dt / 0.85
        glow_circle(gdraw, p_void[0], p_void[1], 150 * (1.4 - 0.4 * p), C_AMBER, 0.38 * p * p * alpha)
        glow_anamorphic_flare(gdraw, p_void[0], p_void[1], 320 * p, C_CRIMSON, 0.56 * p * p * alpha)


def draw_axi_ai_inspection_vfx(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw,
                               fonts, mfn, t: float, alpha: float):
    """
    Act 3B PRO VFX:
      - Horizontal cyan AXI AI inspection scanner sweeping top->bottom across the 5x5 BGA array
      - Progressive crimson lock-on brackets + real void % readouts on the 8 major voided balls
      - Emerald PASS check markers on the solid VIPPO columns
    """
    if alpha <= 0.01:
        return
    p_l0, p_l1 = mfn(0.145, 0.308), mfn(0.545, 0.694)
    p_r0, p_r1 = mfn(0.565, 0.308), mfn(0.845, 0.694)
    draw.rounded_rectangle((p_l0[0], p_l0[1], p_l1[0], p_l1[1]), radius=12,
                           outline=(*C_CRIMSON, int(230 * alpha)), width=3)
    draw.rounded_rectangle((p_r0[0], p_r0[1], p_r1[0], p_r1[1]), radius=12,
                           outline=(*C_EMERALD, int(230 * alpha)), width=3)
    glow_line(gdraw, p_l0[0], p_l0[1], p_l1[0], p_l0[1], 20, C_CRIMSON, 0.25 * alpha)
    glow_line(gdraw, p_r0[0], p_r0[1], p_r1[0], p_r0[1], 20, C_EMERALD, 0.25 * alpha)

    # AI Scanline sweeping top->bottom from 62.0s to 66.2s
    p_scan = clamp((t - 62.00) / 4.20)
    scan_ny = 0.308 + (0.694 - 0.308) * p_scan
    if 0.01 < p_scan < 0.99:
        sp0 = mfn(0.145, scan_ny)
        sp1 = mfn(0.845, scan_ny)
        draw.line([sp0, sp1], fill=(*C_CYAN, int(115 * alpha)), width=10)
        draw.line([sp0, sp1], fill=(*C_WHITE, int(250 * alpha)), width=2)
        glow_line(gdraw, sp0[0], sp0[1], sp1[0], sp1[1], 36, C_CYAN, 0.65 * alpha)

    # Reveal crimson AI defect reticles as scanner passes each ball
    for bx, by, pct in S03_FAIL_BALLS:
        if scan_ny >= by - 0.01:
            t_hit = 62.00 + ((by - 0.308) / (0.694 - 0.308)) * 4.20
            ab = smoothstep(t_hit, t_hit + 0.25, t) * alpha
            sonar = clamp((t - t_hit) / 0.55)
            p = mfn(bx, by)
            draw_tactical_reticle(draw, gdraw, p[0], p[1], 44, C_CRIMSON, ab,
                                  label=pct, font=fonts["card_xs"], sonar_p=sonar)

    # Reveal emerald PASS ticks on solid VIPPO columns
    for bx, by, pct in S03_PASS_BALLS:
        if scan_ny >= by - 0.01:
            t_hit = 62.00 + ((by - 0.308) / (0.694 - 0.308)) * 4.20
            ab = smoothstep(t_hit, t_hit + 0.30, t) * alpha
            p = mfn(bx, by)
            draw.ellipse((p[0] - 32, p[1] - 32, p[0] + 32, p[1] + 32),
                         outline=(*C_EMERALD, int(145 * ab)), width=2)
            glow_circle(gdraw, p[0], p[1], 36, C_EMERALD, 0.16 * ab)


def draw_vippo_laser_split_vfx(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw,
                               fonts, split_x: int, t: float, alpha: float):
    """Act 4 PRO VFX: Holographic Emerald Laser-Plasma Split-Scanner + Anamorphic Flare + Sparks."""
    if alpha <= 0.01:
        return
    a = int(255 * alpha)
    y_top, y_bot = 545, 1415

    # Intense emerald optical bloom along laser cut
    glow_line(gdraw, split_x, y_top, split_x, y_bot, 64, C_EMERALD, 0.80 * alpha)
    glow_line(gdraw, split_x, y_top, split_x, y_bot, 20, C_WHITE, 0.55 * alpha)
    glow_anamorphic_flare(gdraw, split_x, 900, 290, C_EMERALD, 0.62 * alpha)

    # Trailing emerald plasma sparks flying off into the newly healed VIPPO zone
    for ny, ph, dx_max, dy_max, rad in LASER_SPARKS:
        u = (t * 1.45 + ph) % 1.0
        sx = split_x - u * dx_max
        sy = ny * H + u * dy_max
        if 15 < sx < split_x - 2:
            fade = math.sin(math.pi * u) * alpha
            col = C_WHITE if u < 0.25 else (C_EMERALD if u < 0.70 else C_CYAN)
            draw.ellipse((sx - rad, sy - rad, sx + rad, sy + rad), fill=(*col, int(245 * fade)))
            if rad > 3.2:
                glow_circle(gdraw, sx, sy, rad * 3.5, C_EMERALD, 0.30 * fade)

    # Crisp laser core
    draw.line([(split_x, y_top), (split_x, y_bot)], fill=(*C_EMERALD, int(130 * alpha)), width=12)
    draw.line([(split_x, y_top), (split_x, y_bot)], fill=(*C_WHITE, a), width=3)

    cy = 606
    draw.ellipse((split_x - 22, cy - 22, split_x + 22, cy + 22),
                 fill=(10, 22, 26, int(245 * alpha)), outline=(*C_EMERALD, a), width=2)
    glow_circle(gdraw, split_x, cy, 40, C_EMERALD, 0.45 * alpha)
    draw.polygon([(split_x - 11, cy), (split_x - 4, cy - 6), (split_x - 4, cy + 6)], fill=(*C_EMERALD, a))
    draw.polygon([(split_x + 11, cy), (split_x + 4, cy - 6), (split_x + 4, cy + 6)], fill=(*C_EMERALD, a))

    left_lbl = "VIPPO (TYPE VII) · 100%"
    right_lbl = "OPEN VIA · -76% DRAIN"
    ltb = draw.textbbox((0, 0), left_lbl, font=fonts["card_s"])
    lw = ltb[2] - ltb[0]
    lx1 = split_x - 28
    lx0 = max(24, lx1 - lw - 24)
    if lx1 - lx0 > 45:
        draw.rounded_rectangle((lx0, cy - 17, lx1, cy + 17), radius=8,
                               fill=(8, 26, 20, int(238 * alpha)), outline=(*C_EMERALD, int(220 * alpha)), width=1)
        draw.text((lx0 + 12, cy - 9), left_lbl, font=fonts["card_s"], fill=(*C_EMERALD, a))

    rtb = draw.textbbox((0, 0), right_lbl, font=fonts["card_s"])
    rw = rtb[2] - rtb[0]
    rx0 = split_x + 28
    rx1 = min(W - 24, rx0 + rw + 24)
    if rx1 - rx0 > 45:
        draw.rounded_rectangle((rx0, cy - 17, rx1, cy + 17), radius=8,
                               fill=(28, 12, 15, int(238 * alpha)), outline=(*C_CRIMSON, int(205 * alpha)), width=1)
        draw.text((rx0 + 12, cy - 9), right_lbl, font=fonts["card_s"], fill=(*C_CRIMSON, a))


def draw_vippo_perfection_vfx(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw,
                              mfn, t: float, alpha: float):
    """
    Act 4 Post-Slider PRO VFX:
      - Emerald radial healing pulse right when split-scanner locks in (83.2..85.0s)
      - Metallic golden specular sheen sweeping cleanly across the planarized Cu cap (<=25 um)
      - Holographic laser trace outlining the textbook hourglass solder profile
    """
    if alpha <= 0.01:
        return
    pb = mfn(0.500, 0.458)

    # 1. Healing Lock-In Pulse Wave (83.20..85.10s)
    dt = t - 83.20
    if 0.0 <= dt <= 1.85:
        p = dt / 1.85
        r = 90 + 380 * ease_in_out_cubic(p)
        wa = (1.0 - p) * alpha
        draw.ellipse((pb[0] - r, pb[1] - r * 0.78, pb[0] + r, pb[1] + r * 0.78),
                     outline=(*C_EMERALD, int(240 * wa)), width=4)
        glow_circle(gdraw, pb[0], pb[1], 140 * (1.0 - 0.3 * p), C_EMERALD, 0.32 * wa)
        glow_anamorphic_flare(gdraw, pb[0], pb[1], 360 * wa, C_EMERALD, 0.55 * wa)

    # 2. Specular metallic sheen sweeping across flat planarized L1 Cu cap (y=0.508)
    sh_u = (t * 0.55) % 1.0
    if sh_u < 0.55:
        sp = sh_u / 0.55
        cp = mfn(0.370 + sp * 0.260, 0.508)
        fa = math.sin(math.pi * sp) * alpha
        glow_anamorphic_flare(gdraw, cp[0], cp[1], 88, C_GOLD, 0.65 * fa)
        draw.line([(cp[0] - 28, cp[1]), (cp[0] + 28, cp[1])], fill=(255, 245, 200, int(235 * fa)), width=3)

    # 3. Progressive Holographic Hourglass Profile Trace around healthy center ball
    tr = smoothstep(88.2, 90.2, t)
    if tr > 0.01:
        # Smooth left & right concave/convex solder ball outline segments
        n_seg = int(28 * tr)
        if n_seg >= 2:
            pts_l = []
            pts_r = []
            for i in range(n_seg + 1):
                v = i / 28.0
                ang = -math.pi * 0.44 + v * math.pi * 0.88
                dx = 114 * math.cos(ang)
                dy = 82 * math.sin(ang)
                pts_r.append((pb[0] + dx, pb[1] + dy))
                pts_l.append((pb[0] - dx, pb[1] + dy))
            draw.line(pts_r, fill=(*C_EMERALD, int(230 * alpha)), width=3)
            draw.line(pts_l, fill=(*C_EMERALD, int(230 * alpha)), width=3)
            glow_circle(gdraw, pts_r[-1][0], pts_r[-1][1], 22, C_EMERALD, 0.55 * alpha * (1.0 - 0.5 * tr))
            glow_circle(gdraw, pts_l[-1][0], pts_l[-1][1], 22, C_EMERALD, 0.55 * alpha * (1.0 - 0.5 * tr))
    else:
        draw.ellipse((pb[0] - 116, pb[1] - 84, pb[0] + 116, pb[1] + 84),
                     outline=(*C_EMERALD, int(190 * alpha)), width=3)


# ---------------------------------------------------------------------------
# CINEMA-INTERACTIVE V5.5 UI + LIVE BGA VOLUME & IPC-A-610 VOID HUD
# ---------------------------------------------------------------------------
def draw_brand_corner(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, fonts, t: float, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    a = int(255 * alpha)
    cx, cy = 68, 76
    pulse = 0.72 + 0.28 * math.sin(t * 2.4)
    draw.ellipse((cx - 13, cy - 13, cx + 13, cy + 13), outline=(*C_GOLD, a), width=2)
    draw.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), fill=(*C_GOLD, a))
    glow_circle(gdraw, cx, cy, 24, C_GOLD, 0.30 * pulse * alpha)
    draw.text((92, 60), "SMTINSIDER", font=fonts["brand"], fill=(*C_WHITE, a))
    draw.text((93, 94), "HDI & SMT · BGA VIPPO", font=fonts["tag"], fill=(*C_MUTED, int(215 * alpha)))


def draw_callout(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, fonts,
                 anchor, box_pos, title, sub, accent, alpha=1.0, align="left"):
    if alpha <= 0.01:
        return
    ax, ay = anchor
    # Subtle kinetic spring slide-in
    slide = (1.0 - ease_out_back(alpha)) * (16 if align == "left" else -16)
    bx, by = box_pos[0] + slide, box_pos[1]
    tb1 = draw.textbbox((0, 0), title, font=fonts["card_t"])
    tb2 = draw.textbbox((0, 0), sub, font=fonts["card_s"])
    tw = max(tb1[2] - tb1[0], tb2[2] - tb2[0])
    bw = tw + 34
    bh = 66
    if align == "right":
        bx = bx - bw

    ex = bx + bw if ax > bx + bw else (bx if ax < bx else bx + bw * 0.5)
    ey = by + bh * 0.5
    elbow_x = ex + (18 if ax > ex else -18)
    draw.line([(ax, ay), (elbow_x, ey), (ex, ey)], fill=(*accent, int(220 * alpha)), width=2)
    draw.ellipse((ax - 9, ay - 9, ax + 9, ay + 9), outline=(*accent, int(195 * alpha)), width=2)
    draw.ellipse((ax - 4, ay - 4, ax + 4, ay + 4), fill=(*accent, int(252 * alpha)))
    glow_circle(gdraw, ax, ay, 22, accent, 0.38 * alpha)

    draw.rounded_rectangle(
        (bx, by, bx + bw, by + bh), radius=10,
        fill=(*C_PANEL_BG, int(232 * alpha)), outline=(*accent, int(155 * alpha)), width=1,
    )
    draw.rectangle((bx + 2, by + 10, bx + 6, by + bh - 10), fill=(*accent, int(250 * alpha)))
    glow_line(gdraw, bx + 4, by + 10, bx + 4, by + bh - 10, 14, accent, 0.30 * alpha)
    draw.text((bx + 18, by + 9), title, font=fonts["card_t"], fill=(*C_WHITE, int(252 * alpha)))
    draw.text((bx + 18, by + 39), sub, font=fonts["card_s"], fill=(*accent, int(240 * alpha)))


def draw_bga_vippo_hud(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, fonts,
                       mode_title: str, retained_nl: float, void_pct: float,
                       capillary_kpa: float, status_ok: bool, t: float, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    x0, y0, x1, y1 = 482, 122, 1034, 422
    a = int(255 * alpha)
    bc = C_EMERALD if status_ok else C_CRIMSON
    alert_pulse = 0.65 + 0.35 * math.sin(t * 7.5) if not status_ok else 0.45
    draw.rounded_rectangle(
        (x0, y0, x1, y1), radius=14,
        fill=(7, 12, 20, int(240 * alpha)),
        outline=(*bc, int((135 + 75 * alert_pulse) * alpha)), width=2,
    )
    # Subtle HUD top rim glow
    glow_line(gdraw, x0 + 20, y0, x1 - 20, y0, 18, bc, 0.32 * alert_pulse * alpha)

    draw.text((x0 + 20, y0 + 14), f"AXI / REFLOW · {mode_title}", font=fonts["hud_lbl"], fill=(*C_GOLD, int(242 * alpha)))
    badge = "PASS" if status_ok else "FAIL"
    bg = (12, 54, 38) if status_ok else (62, 16, 20)
    draw.rounded_rectangle((x1 - 90, y0 + 11, x1 - 16, y0 + 36), radius=6,
                           fill=(*bg, int(238 * alpha)), outline=(*bc, int(215 * alpha)), width=1)
    draw.text((x1 - 73, y0 + 15), badge, font=fonts["hud_sm"], fill=(*bc, a))
    glow_circle(gdraw, x1 - 53, y0 + 23, 34, bc, 0.30 * alert_pulse * alpha)

    bx0, bx1 = x0 + 20, x1 - 20
    bw = bx1 - bx0

    # Row 1: RETAINED SOLDER VOLUME
    y_r1 = y0 + 52
    pct_ret = clamp(retained_nl / 16.6, 0.0, 1.0)
    c1 = C_EMERALD if pct_ret > 0.85 else (C_AMBER if pct_ret > 0.55 else C_CRIMSON)
    draw.text((bx0, y_r1), "BGA JOINT SOLDER (16.6 nL NOM)", font=fonts["card_s"], fill=(*C_TEXT, int(225 * alpha)))
    s1 = f"{retained_nl:.1f} nL ({int(round(pct_ret * 100))}%)"
    tb1 = draw.textbbox((0, 0), s1, font=fonts["hud_sm"])
    draw.text((bx1 - (tb1[2] - tb1[0]), y_r1), s1, font=fonts["hud_sm"], fill=(*c1, a))
    draw.rounded_rectangle((bx0, y_r1 + 24, bx1, y_r1 + 38), radius=4, fill=(22, 30, 44, int(220 * alpha)))
    ex1 = bx0 + max(10, int(bw * pct_ret))
    draw.rounded_rectangle((bx0, y_r1 + 24, ex1, y_r1 + 38), radius=4, fill=(*c1, int(236 * alpha)))
    glow_circle(gdraw, ex1, y_r1 + 31, 18, c1, 0.28 * alpha)

    # Row 2: X-RAY VOID AREA (vs IPC-A-610 25% LIMIT!)
    y_r2 = y0 + 114
    v_ok = void_pct <= 25.0
    c2 = C_EMERALD if v_ok else C_CRIMSON
    draw.text((bx0, y_r2), "X-RAY VOID AREA (IPC LIMIT 25%)", font=fonts["card_s"], fill=(*C_TEXT, int(225 * alpha)))
    s2 = f"{void_pct:.1f}%"
    tb2 = draw.textbbox((0, 0), s2, font=fonts["hud_sm"])
    draw.text((bx1 - (tb2[2] - tb2[0]), y_r2), s2, font=fonts["hud_sm"], fill=(*c2, a))
    draw.rounded_rectangle((bx0, y_r2 + 24, bx1, y_r2 + 38), radius=4, fill=(22, 30, 44, int(220 * alpha)))
    ex2 = bx0 + max(10, int(bw * clamp(void_pct / 60.0, 0.0, 1.0)))
    draw.rounded_rectangle((bx0, y_r2 + 24, ex2, y_r2 + 38), radius=4, fill=(*c2, int(236 * alpha)))
    t25 = bx0 + int(bw * (25.0 / 60.0))
    draw.line([(t25, y_r2 + 20), (t25, y_r2 + 42)], fill=(*C_WHITE, a), width=2)
    if not v_ok:
        glow_line(gdraw, t25, y_r2 + 31, ex2, y_r2 + 31, 16, C_CRIMSON, 0.35 * alert_pulse * alpha)

    # Row 3: CAPILLARY SUCTION @ 245 C
    y_r3 = y0 + 176
    c3 = C_EMERALD if capillary_kpa < 2.0 else C_AMBER
    draw.text((bx0, y_r3), "CAPILLARY WICKING @ 245 C", font=fonts["card_s"], fill=(*C_TEXT, int(225 * alpha)))
    s3 = f"{capillary_kpa:.1f} kPa" if capillary_kpa >= 0.5 else "0.0 kPa (SEALED)"
    tb3 = draw.textbbox((0, 0), s3, font=fonts["hud_sm"])
    draw.text((bx1 - (tb3[2] - tb3[0]), y_r3), s3, font=fonts["hud_sm"], fill=(*c3, a))
    draw.rounded_rectangle((bx0, y_r3 + 24, bx1, y_r3 + 38), radius=4, fill=(22, 30, 44, int(220 * alpha)))
    ex3 = bx0 + max(10, int(bw * clamp(capillary_kpa / 20.0, 0.03, 1.0)))
    draw.rounded_rectangle((bx0, y_r3 + 24, ex3, y_r3 + 38), radius=4, fill=(*c3, int(236 * alpha)))
    if capillary_kpa >= 5.0:
        glow_circle(gdraw, ex3, y_r3 + 31, 22, C_AMBER, 0.35 * alpha)

    # Footer big headline readout
    fy = y0 + 238
    draw.line([(bx0, fy - 9), (bx1, fy - 9)], fill=(45, 58, 78, int(185 * alpha)), width=1)
    if status_ok:
        ftxt = "16.6 nL · 6.5% VOID"
        fcol = C_EMERALD
        rtxt = "IPC-4761 VII"
        rcol = C_CYAN
    elif "OPEN" in mode_title:
        ftxt = "-76% DRAINED · OPEN"
        fcol = C_CRIMSON
        rtxt = "OPEN VIA"
        rcol = C_AMBER
    else:
        ftxt = "50% GAS VOID · FAIL"
        fcol = C_CRIMSON
        rtxt = "TENTED VIA"
        rcol = C_AMBER
    draw.text((bx0, fy + 2), ftxt, font=fonts["hud_val"], fill=(*fcol, a))
    rtb = draw.textbbox((0, 0), rtxt, font=fonts["hud_sm"])
    draw.text((bx1 - (rtb[2] - rtb[0]), fy + 10), rtxt, font=fonts["hud_sm"], fill=(*rcol, int(245 * alpha)))


def draw_dim_bracket_horiz(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, fonts,
                           x0: float, x1: float, y: float, label: str, color, alpha: float = 1.0, grow: float = 1.0):
    if alpha <= 0.01:
        return
    a = int(255 * alpha)
    xm = (x0 + x1) * 0.5
    gx0 = xm - (xm - x0) * grow
    gx1 = xm + (x1 - xm) * grow
    draw.line([(gx0, y), (gx1, y)], fill=(*color, a), width=2)
    draw.line([(gx0, y - 9), (gx0, y + 9)], fill=(*color, a), width=2)
    draw.line([(gx1, y - 9), (gx1, y + 9)], fill=(*color, a), width=2)
    glow_circle(gdraw, gx0, y, 18, color, 0.42 * alpha)
    glow_circle(gdraw, gx1, y, 18, color, 0.42 * alpha)

    tb = draw.textbbox((0, 0), label, font=fonts["badge"])
    lw = tb[2] - tb[0]
    draw.rounded_rectangle((int(xm) - lw // 2 - 12, int(y) - 38, int(xm) + lw // 2 + 12, int(y) - 10), radius=7,
                           fill=(8, 14, 22, int(235 * alpha)), outline=(*color, int(215 * alpha)), width=1)
    draw.text((int(xm) - lw // 2, int(y) - 32), label, font=fonts["badge"], fill=(*color, a))


# ---------------------------------------------------------------------------
# SUBTITLES (Kinetic Spring Slide-Up + Subtle Neon Accent Glow)
# ---------------------------------------------------------------------------
SUBTITLES = [
    # Shot 0 (0.00..15.00s)
    (0.05,  5.60,  [("Your 0.5 mm BGA passes visual inspection —\nthen ", C_WHITE), ("fails randomly", C_CRIMSON), (" on the test bench.", C_WHITE)]),
    (5.70,  10.30, [("Under X-ray, half the solder balls are\n", C_WHITE), ("starved, hollow, or completely open.", C_CRIMSON)]),
    (10.60, 14.60, [("The killer? An ", C_WHITE), ("open via", C_AMBER), (" dropped right inside the BGA pad.", C_WHITE)]),

    # Shot 1 (15.00..49.60s)
    (15.00, 21.10, [("At ", C_WHITE), ("0.5 mm pitch", C_CYAN), (", dogbone fanout won't fit —\nvias must drop straight into the pads.", C_WHITE)]),
    (21.30, 28.60, [("A 0.3 mm BGA ball + paste holds just\n", C_WHITE), ("16.6 nanoliters", C_GOLD), (" of molten solder.", C_WHITE)]),
    (28.80, 35.80, [("One open 0.1 mm through-via holds ", C_WHITE), ("12.6 nL", C_CRIMSON), ("\n— ", C_WHITE), ("76% of the entire solder joint.", C_CRIMSON)]),
    (36.00, 41.30, [("At 245 C, capillary suction hits ", C_WHITE), ("18 kPa", C_AMBER), (" —", C_WHITE)]),
    (41.40, 49.00, [("draining molten solder down the copper barrel\nand leaving a ", C_WHITE), ("starved, open BGA joint.", C_CRIMSON)]),

    # Shot 2 (49.60..69.90s)
    (49.60, 54.40, [("Tenting the bottom with ", C_WHITE), ("solder mask", C_AMBER), (" to save\ncost creates another nightmare.", C_WHITE)]),
    (54.60, 61.60, [("Trapped air and flux explode during reflow —\nblowing ", C_WHITE), ("50% gas voids", C_CRIMSON), (" into the solder ball,", C_WHITE)]),
    (61.80, 69.30, [("blowing past the ", C_WHITE), ("IPC-A-610 25% limit", C_CRIMSON), ("\nand triggering premature fatigue cracks.", C_WHITE)]),

    # Shot 3 (69.90..98.60s)
    (69.90, 76.50, [("The only production-safe fix is ", C_WHITE), ("IPC-4761 Type VII", C_EMERALD), ("\n— ", C_WHITE), ("VIPPO (Via-in-Pad Plated Over).", C_GOLD)]),
    (76.80, 82.60, [("First, ", C_WHITE), ("non-conductive epoxy", C_CYAN), (" completely plugs the\nbarrel so zero air or solder can enter.", C_WHITE)]),
    (82.80, 88.30, [("Next, ", C_WHITE), ("copper cap plating", C_GOLD), (" seals the via\nand is planarized flat within ", C_WHITE), ("25 microns.", C_EMERALD)]),
    (88.40, 98.10, [("100% of the ", C_WHITE), ("16.6 nL solder", C_EMERALD), (" stays in the joint,\nX-ray voids drop ", C_WHITE), ("< 8%", C_EMERALD), (" — textbook hourglass profile.", C_WHITE)]),

    # Shot 4 (98.60..112.00s)
    (98.60, 105.20, [("For ", C_WHITE), ("0.5 mm pitch and finer BGAs", C_GOLD), (", specify\n", C_WHITE), ("IPC-4761 Type VII VIPPO", C_EMERALD), (" in your fab notes —", C_WHITE)]),
    (105.30, 108.30, [("never open or mask-tented vias in pads.", C_WHITE)]),
    (108.70, 111.50, [("Follow ", C_WHITE), ("SMT Insider", C_GOLD), (" for more hardware engineering.", C_WHITE)]),
]


def draw_subtitle(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, fonts, t: float):
    active = None
    for s0, s1, segs in SUBTITLES:
        if s0 <= t <= s1:
            active = (s0, s1, segs)
            break
    if not active:
        return
    s0, s1, segs = active
    p_in = smoothstep(s0, s0 + 0.16, t)
    p_out = 1.0 - smoothstep(s1 - 0.14, s1, t)
    alpha = p_in * p_out
    if alpha <= 0.01:
        return

    y_slide = int(round((1.0 - ease_out_back(p_in)) * 14))
    lines = [[]]
    for txt, col in segs:
        for idx, p in enumerate(txt.split("\n")):
            if idx > 0:
                lines.append([])
            if p:
                lines[-1].append((p, col))

    font = fonts["sub"]
    lws = [sum(draw.textbbox((0, 0), p, font=font)[2] - draw.textbbox((0, 0), p, font=font)[0] for p, _ in ln) for ln in lines]
    max_w = max(lws) if lws else 0
    total_h = 44 * len(lines)
    cx = W // 2
    by = 1585 - total_h // 2 + y_slide
    draw.rounded_rectangle(
        (cx - max_w // 2 - 28, by - 18, cx + max_w // 2 + 28, by + total_h + 18),
        radius=16, fill=(6, 10, 16, int(204 * alpha)),
        outline=(54, 72, 98, int(90 * alpha)), width=1,
    )
    cy = by
    for ln, lw in zip(lines, lws):
        x = cx - lw // 2
        for p, col in ln:
            tb = draw.textbbox((0, 0), p, font=font)
            pw = tb[2] - tb[0]
            if col != C_WHITE:
                glow_line(gdraw, x + 4, cy + 20, x + pw - 4, cy + 20, 26, col, 0.22 * alpha)
            draw.text((x, cy), p, font=font, fill=(*col, int(252 * alpha)))
            x += pw
        cy += 44


def draw_design_rule_card(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, fonts, t: float):
    p_in = smoothstep(98.75, 99.55, t)
    p_out = 1.0 - smoothstep(107.05, 107.70, t)
    a_card = p_in * p_out
    if a_card <= 0.01:
        return
    y_off = int(round((1.0 - ease_out_back(p_in)) * 32))
    x0, y0, x1, y1 = 64, 182 + y_off, 1016, 650 + y_off

    draw.rounded_rectangle(
        (x0, y0, x1, y1), radius=20,
        fill=(8, 13, 21, int(240 * a_card)),
        outline=(*C_GOLD, int(175 * a_card)), width=2,
    )
    glow_line(gdraw, x0 + 30, y0, x1 - 30, y0, 20, C_GOLD, 0.30 * a_card)

    # Diagonal specular glass sheen sweeping across the rule card twice!
    for ts in (99.9, 104.9):
        u = (t - ts) / 1.15
        if 0.0 <= u <= 1.0:
            sx = x0 + (x1 - x0) * u
            fa = math.sin(math.pi * u) * a_card
            pts = [
                (clamp(sx - 55, x0 + 6, x1 - 6), y0 + 4),
                (clamp(sx + 15, x0 + 6, x1 - 6), y0 + 4),
                (clamp(sx - 75, x0 + 6, x1 - 6), y1 - 4),
                (clamp(sx - 145, x0 + 6, x1 - 6), y1 - 4),
            ]
            draw.polygon(pts, fill=(255, 245, 210, int(36 * fa)))
            glow_line(gdraw, sx - 20, y0 + 10, sx - 105, y1 - 10, 32, C_GOLD, 0.24 * fa)

    draw.rectangle((x0 + 26, y0 + 28, x0 + 32, y0 + 132), fill=(*C_GOLD, int(250 * a_card)))
    draw.text((x0 + 50, y0 + 28), "DESIGN RULE · BGA VIPPO (IPC-4761 TYPE VII)", font=fonts["rule_k"], fill=(*C_GOLD, int(242 * a_card)))
    draw.text((x0 + 50, y0 + 62), "Never Leave Open Vias in BGA Pads", font=fonts["rule_h"], fill=(*C_WHITE, int(252 * a_card)))

    bullets = [
        (100.10, "<= 0.50 mm BGA pitch: specify IPC-4761 Type VII (VIPPO)"),
        (102.20, "Non-conductive epoxy fill + Cu cap planarized <= 25 um"),
        (104.30, "Never bottom-tent open pad vias (causes 50% gas voids)"),
    ]
    by = y0 + 150
    for bt, btxt in bullets:
        pb = smoothstep(bt, bt + 0.42, t)
        ab = pb * a_card
        if ab > 0.01:
            bx_s = int(round((1.0 - ease_out_back(pb)) * -22))
            draw.ellipse((x0 + 50 + bx_s, by + 10, x0 + 60 + bx_s, by + 20), fill=(*C_EMERALD, int(250 * ab)))
            glow_circle(gdraw, x0 + 55 + bx_s, by + 15, 22, C_EMERALD, 0.42 * ab)
            draw.text((x0 + 76 + bx_s, by), btxt, font=fonts["rule_b"], fill=(*C_TEXT, int(250 * ab)))
        by += 54

    am = smoothstep(105.00, 105.65, t) * a_card
    if am > 0.01:
        my = y0 + 336
        draw.line([(x0 + 34, my - 16), (x1 - 34, my - 16)], fill=(46, 58, 78, int(195 * am)), width=1)
        draw.text((x0 + 44, my), "OPEN/TENT: -76% / 50% VOID", font=fonts["rule_m"], fill=(*C_CRIMSON, int(248 * am)))
        draw.text((x0 + 408, my), "VIPPO: 100% / <8% VOID", font=fonts["rule_m"], fill=(*C_EMERALD, int(248 * am)))
        draw.rounded_rectangle((x1 - 178, my - 7, x1 - 36, my + 32), radius=8,
                               fill=(14, 58, 42, int(240 * am)), outline=(*C_EMERALD, int(230 * am)), width=1)
        draw.text((x1 - 160, my), "IPC PASS", font=fonts["rule_m"], fill=(*C_EMERALD, int(252 * am)))
        glow_circle(gdraw, x1 - 107, my + 12, 54, C_EMERALD, 0.35 * am)
        draw.text((x0 + 44, my + 48), "IPC-4761 TYPE VII · IPC-A-610 VOID LIMIT <= 25% · 0.30 mm SAC305 (16.6 nL)",
                  font=fonts["card_s"], fill=(*C_MUTED, int(218 * am)))


def draw_centered_outro(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, fonts, t: float):
    a = smoothstep(T_OUTRO_0, T_OUTRO_0 + 0.65, t)
    if a <= 0.01:
        return
    draw.rectangle((0, 0, W, H), fill=(6, 10, 16, int(176 * a)))
    cx, cy = W // 2, H // 2 - 40
    r = 34

    # Expanding golden sonar rings behind brand emblem
    dt = max(0.0, t - T_OUTRO_0)
    for k in range(2):
        su = (dt * 0.55 + k * 0.5) % 1.0
        sr = r + 135 * su
        draw.ellipse((cx - sr, cy - 118 - sr, cx + sr, cy - 118 + sr),
                     outline=(*C_GOLD, int(165 * (1.0 - su) * a)), width=2)

    glow_anamorphic_flare(gdraw, cx, cy - 118, 340 * a, C_GOLD, 0.55 * a)
    draw.ellipse((cx - r, cy - 118 - r, cx + r, cy - 118 + r), outline=(*C_GOLD, int(250 * a)), width=3)
    draw.ellipse((cx - 10, cy - 118 - 10, cx + 10, cy - 118 + 10), fill=(*C_GOLD, int(255 * a)))

    tb = draw.textbbox((0, 0), "SMTINSIDER", font=fonts["outro_b"])
    bw = tb[2] - tb[0]
    draw.text((cx - bw // 2, cy - 54), "SMTINSIDER", font=fonts["outro_b"], fill=(*C_WHITE, int(255 * a)))
    sub = "HDI & SMT RELIABILITY"
    stb = draw.textbbox((0, 0), sub, font=fonts["outro_s"])
    sw = stb[2] - stb[0]
    draw.rounded_rectangle((cx - sw // 2 - 22, cy + 28, cx + sw // 2 + 22, cy + 72), radius=10,
                           fill=(10, 16, 26, int(228 * a)), outline=(*C_GOLD, int(185 * a)), width=1)
    draw.text((cx - sw // 2, cy + 38), sub, font=fonts["outro_s"], fill=(*C_GOLD, int(248 * a)))


# ---------------------------------------------------------------------------
# MASTER FRAME RENDERER (with 1/4-Res Additive Optical Bloom + Cinema Camera)
# ---------------------------------------------------------------------------
def render_frame(fi: int, scenes: dict, fonts: dict, vig: np.ndarray) -> np.ndarray:
    t = fi / FPS
    shx, shy, pz, ca_px = compute_camera_shake(t)

    if t < SHOTS[0][1]:
        u = clamp(t / SHOTS[0][1])
        z = 1.0 + 0.040 * u + pz
        px, py = -0.006 * u + shx, 0.004 * u + shy
        a_arr, mfn = kb_crop(scenes["s01a"], z, px, py)
        if t >= T_XRAY_0:
            b_arr, _ = kb_crop(scenes["s01b"], z, px, py)
            p_sc = ease_in_out_cubic((t - T_XRAY_0) / (T_XRAY_1 - T_XRAY_0))
            sx = int(round(W * p_sc))
            base = a_arr.copy()
            if sx > 0:
                base[:, :sx] = b_arr[:, :sx]
        else:
            base = a_arr
            sx = 0
        act_tint = C_CYAN

    elif t < SHOTS[1][1]:
        u = clamp((t - SHOTS[1][0]) / (SHOTS[1][1] - SHOTS[1][0]))
        z = 1.0 + 0.030 * u + pz
        base, mfn = kb_crop(scenes["s02a"], z, shx, shy)
        sx = 0
        act_tint = C_AMBER

    elif t < SHOTS[2][1]:
        if t < T_SHOT2_SPLIT:
            u = clamp((t - SHOTS[2][0]) / (T_SHOT2_SPLIT - SHOTS[2][0]))
            z = 1.0 + 0.030 * u + pz
            base, mfn = kb_crop(scenes["s02b"], z, shx, shy)
        else:
            u = clamp((t - T_SHOT2_SPLIT) / (SHOTS[2][1] - T_SHOT2_SPLIT))
            z = 1.0 + 0.036 * u + pz
            base, mfn = kb_crop(scenes["s03"], z, shx, shy)
        sx = 0
        act_tint = C_CRIMSON

    elif t < SHOTS[3][1]:
        u = clamp((t - SHOTS[3][0]) / (SHOTS[3][1] - SHOTS[3][0]))
        z = 1.0 + 0.028 * u + pz
        if t < T_SLIDER_0:
            base, mfn = kb_crop(scenes["s02a"], z, shx, shy)
            sx = 0
        elif t < T_SLIDER_1:
            a_old, mfn = kb_crop(scenes["s02a"], z, shx, shy)
            a_new, _ = kb_crop(scenes["s02c"], z, shx, shy)
            p_sl = ease_in_out_cubic((t - T_SLIDER_0) / (T_SLIDER_1 - T_SLIDER_0))
            sx = int(round(W * p_sl))
            base = a_old.copy()
            if sx > 0:
                base[:, :sx] = a_new[:, :sx]
        else:
            base, mfn = kb_crop(scenes["s02c"], z, shx, shy)
            sx = W
        act_tint = C_EMERALD

    else:
        u = clamp((t - SHOTS[4][0]) / (SHOTS[4][1] - SHOTS[4][0]))
        z = 1.0 + 0.038 * u + pz
        base, mfn = kb_crop(scenes["s04"], z, -0.006 * u + shx, 0.005 * u + shy)
        sx = 0
        act_tint = C_GOLD

    # Optical Chromatic Aberration on impacts & transitions
    if ca_px > 0:
        base = apply_chromatic_aberration(base, ca_px)

    # Apply subtle studio vignette
    base = np.clip(base.astype(np.float32) * vig, 0, 255).astype(np.uint8)

    # Crisp RGBA vector overlay + Quarter-Res Additive Optical Bloom buffer
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay, "RGBA")
    glow_im = Image.new("RGB", (GW, GH), (0, 0, 0))
    gdraw = ImageDraw.Draw(glow_im, "RGB")

    # Ambient cleanroom depth bokeh + top cinema progress bar
    draw_ambient_bokeh(draw, gdraw, t, act_tint)
    a_brand = 1.0 - smoothstep(T_OUTRO_0 - 0.1, T_OUTRO_0 + 0.4, t)
    draw_progress_bar(draw, gdraw, t, alpha=a_brand)
    draw_brand_corner(draw, gdraw, fonts, t, alpha=a_brand)

    # ---------------- SHOT 0: BGA HERO + VOLUMETRIC AXI X-RAY + DEFECT LOCK-ON ----------------
    if t < SHOTS[0][1]:
        a0 = smoothstep(0.35, 0.95, t) * (1.0 - smoothstep(14.45, 14.95, t))

        # Metallic specular light sweep across FPGA package before X-Ray scan (1.2..4.4s)
        if 1.0 <= t <= 4.6:
            su = (t - 1.0) / 3.6
            sp = mfn(0.24 + 0.52 * su, 0.48)
            glow_anamorphic_flare(gdraw, sp[0], sp[1], 180, C_GOLD, 0.42 * math.sin(math.pi * su))

        draw_callout(
            draw, gdraw, fonts,
            anchor=mfn(0.49, 0.49), box_pos=(66, 256),
            title="0.50 mm PITCH BGA FPGA",
            sub="PASSES VISUAL · FAILS BENCH INTERMITTENTLY",
            accent=C_GOLD, alpha=a0,
        )

        # Volumetric AXI X-Ray beam
        if T_XRAY_0 <= t <= T_XRAY_1 + 0.28:
            a_sc = smoothstep(T_XRAY_0, T_XRAY_0 + 0.20, t) * (1.0 - smoothstep(T_XRAY_1 - 0.10, T_XRAY_1 + 0.25, t))
            draw_xray_volumetric_scanner(draw, gdraw, fonts, sx, t, a_sc)

        # Real-time Defect Lock-On Reticles firing as X-Ray beam passes each red hollow ball!
        if t >= T_XRAY_0 + 0.5:
            locked = 0
            for idx, (bx, by) in enumerate(S01B_RED_BALLS):
                p = mfn(bx, by)
                if sx >= p[0] - 8 or t >= T_XRAY_1:
                    locked += 1
                    # Estimate exact sweep hit time for crisp sonar expand
                    t_hit = T_XRAY_0 + (T_XRAY_1 - T_XRAY_0) * clamp(bx)
                    ab = smoothstep(t_hit, t_hit + 0.22, t) * a0
                    sonar = clamp((t - t_hit) / 0.65)
                    draw_tactical_reticle(draw, gdraw, p[0], p[1], 22, C_CRIMSON, ab * 0.92, sonar_p=sonar)
            if locked > 0 and t > 7.4:
                a_xr = smoothstep(7.4, 8.1, t) * a0
                draw_callout(
                    draw, gdraw, fonts,
                    anchor=mfn(0.50, 0.50), box_pos=(66, 1320),
                    title=f"STARVED & OPEN CENTER BALLS ({locked}/25)",
                    sub="CAUSE: UNPLUGGED OPEN VIA IN BGA PAD",
                    accent=C_CRIMSON, alpha=a_xr,
                )

    # ---------------- SHOT 1: OPEN VIA WICKING (245 C REFLOW + 18.1 kPa MOLTEN STREAM) ----------------
    elif t < SHOTS[1][1]:
        a1 = smoothstep(15.20, 15.80, t) * (1.0 - smoothstep(49.05, 49.55, t))

        # Laser-growing 0.50 mm Pitch dimension bracket
        a_p = smoothstep(15.8, 16.5, t) * (1.0 - smoothstep(28.5, 29.3, t)) * a1
        if a_p > 0.01:
            p0 = mfn(0.175, 0.312)
            p1 = mfn(0.500, 0.312)
            grow = ease_in_out_cubic(clamp((t - 15.8) / 0.75))
            draw_dim_bracket_horiz(draw, gdraw, fonts, p0[0], p1[0], p0[1],
                                   "0.50 mm PITCH (NO DOGBONE)", C_CYAN, alpha=a_p, grow=grow)

        # Live BGA Solder-Volume HUD
        a_hud = smoothstep(21.4, 22.2, t) * a1
        p_dr = smoothstep(35.8, 39.2, t)
        draw_bga_vippo_hud(
            draw, gdraw, fonts,
            mode_title="OPEN VIA IN PAD",
            retained_nl=16.6 - 12.6 * p_dr,
            void_pct=4.0 + 44.0 * p_dr,
            capillary_kpa=18.1 * smoothstep(34.8, 36.8, t),
            status_ok=False, t=t, alpha=a_hud,
        )

        # Molten 245 C capillary solder stream + stress fracture flash
        a_suck = smoothstep(35.6, 36.8, t) * a1
        if a_suck > 0.01:
            draw_molten_wicking_vfx(draw, gdraw, mfn, t, a_suck)
            draw_stress_fracture_vfx(draw, gdraw, mfn, t, smoothstep(42.2, 42.9, t) * a_suck)

            draw_callout(
                draw, gdraw, fonts,
                anchor=mfn(0.500, 0.432), box_pos=(60, 272),
                title="STARVED OPEN JOINT",
                sub="-76% SOLDER LOST · CRACK",
                accent=C_CRIMSON, alpha=a_suck,
            )
            draw_callout(
                draw, gdraw, fonts,
                anchor=mfn(0.500, 0.708), box_pos=(66, 1386),
                title="18.1 kPa CAPILLARY SUCTION @ 245 C",
                sub="12.6 nL SOLDER DRAINED DOWN 0.1 mm BARREL",
                accent=C_AMBER, alpha=smoothstep(38.0, 38.8, t) * a_suck,
            )

    # ---------------- SHOT 2: MASK TENTING 50% OUTGASSING EXPLOSION + 5x5 AXI AI SCAN ----------------
    elif t < SHOTS[2][1]:
        if t < T_SHOT2_SPLIT:
            a2a = smoothstep(49.80, 50.40, t) * (1.0 - smoothstep(T_SHOT2_SPLIT - 0.35, T_SHOT2_SPLIT, t))
            draw_bga_vippo_hud(
                draw, gdraw, fonts,
                mode_title="MASK-TENTED VIA",
                retained_nl=14.2, void_pct=50.0, capillary_kpa=0.0,
                status_ok=False, t=t, alpha=a2a,
            )
            draw_outgassing_explosion_vfx(draw, gdraw, mfn, t, smoothstep(52.4, 53.6, t) * a2a)

            draw_callout(
                draw, gdraw, fonts,
                anchor=mfn(0.500, 0.456), box_pos=(60, 272),
                title="50% OUTGASSING VOID",
                sub="EXCEEDS IPC 25% LIMIT",
                accent=C_CRIMSON, alpha=smoothstep(54.2, 55.0, t) * a2a,
            )
            draw_callout(
                draw, gdraw, fonts,
                anchor=mfn(0.500, 0.692), box_pos=(66, 1384),
                title="BOTTOM SOLDER-MASK TENTING",
                sub="TRAPS AIR & FLUX VOLATILES INSIDE BARREL",
                accent=C_AMBER, alpha=a2a,
            )
        else:
            a2b = smoothstep(T_SHOT2_SPLIT + 0.15, T_SHOT2_SPLIT + 0.65, t) * (1.0 - smoothstep(69.35, 69.85, t))
            draw_bga_vippo_hud(
                draw, gdraw, fonts,
                mode_title="5x5 AXI X-RAY",
                retained_nl=14.2, void_pct=50.0, capillary_kpa=0.0,
                status_ok=False, t=t, alpha=a2b,
            )
            draw_axi_ai_inspection_vfx(draw, gdraw, fonts, mfn, t, a2b)

            draw_callout(
                draw, gdraw, fonts,
                anchor=mfn(0.342, 0.413), box_pos=(60, 272),
                title="50% VOIDS · IPC FAIL",
                sub="FATIGUE CRACKS (>25%)",
                accent=C_CRIMSON, alpha=a2b,
            )
            draw_callout(
                draw, gdraw, fonts,
                anchor=mfn(0.71, 0.62), box_pos=(1014, 1384),
                title="SOLID VIPPO BALLS · PASS",
                sub="<8% VOID AREA · UNIFORM",
                accent=C_EMERALD, alpha=a2b, align="right",
            )

    # ---------------- SHOT 3: HOLOGRAPHIC EMERALD LASER VIPPO SPLIT-SCANNER ----------------
    elif t < SHOTS[3][1]:
        a3 = smoothstep(70.10, 70.65, t) * (1.0 - smoothstep(98.05, 98.55, t))
        p_sl = ease_in_out_cubic(clamp((t - T_SLIDER_0) / (T_SLIDER_1 - T_SLIDER_0)))

        ret_now = 4.0 + (16.6 - 4.0) * p_sl
        void_now = 48.0 + (6.5 - 48.0) * p_sl
        cap_now = 18.1 * (1.0 - p_sl)

        draw_bga_vippo_hud(
            draw, gdraw, fonts,
            mode_title="IPC-4761 TYPE VII" if p_sl > 0.5 else "OPEN VIA IN PAD",
            retained_nl=ret_now, void_pct=void_now, capillary_kpa=cap_now,
            status_ok=(p_sl > 0.55), t=t, alpha=a3,
        )

        if T_SLIDER_0 <= t <= T_SLIDER_1:
            a_bar = smoothstep(T_SLIDER_0, T_SLIDER_0 + 0.25, t) * (1.0 - smoothstep(T_SLIDER_1 - 0.25, T_SLIDER_1, t))
            draw_vippo_laser_split_vfx(draw, gdraw, fonts, sx, t, a_bar)

        if t > T_SLIDER_1 - 0.35:
            a_ok = smoothstep(T_SLIDER_1 - 0.35, T_SLIDER_1 + 0.45, t) * a3
            draw_vippo_perfection_vfx(draw, gdraw, mfn, t, a_ok)

            draw_callout(
                draw, gdraw, fonts,
                anchor=mfn(0.500, 0.458), box_pos=(60, 272),
                title="100% SOLDER · <8% VOID",
                sub="16.6 nL HOURGLASS JOINT",
                accent=C_EMERALD, alpha=a_ok,
            )
            draw_callout(
                draw, gdraw, fonts,
                anchor=mfn(0.500, 0.508), box_pos=(60, 1384),
                title="PLANARIZED Cu CAP (<=25 um)",
                sub="FLAT UNBROKEN VIPPO PAD",
                accent=C_GOLD, alpha=smoothstep(85.2, 86.0, t) * a_ok,
            )
            draw_callout(
                draw, gdraw, fonts,
                anchor=mfn(0.500, 0.605), box_pos=(1014, 1384),
                title="NON-CONDUCTIVE EPOXY PLUG",
                sub="ZERO AIR · ZERO WICKING",
                accent=C_CYAN, alpha=smoothstep(87.2, 88.0, t) * a_ok, align="right",
            )

    # ---------------- SHOT 4: GLASS-SHEEN DESIGN RULE CARD & GOLDEN ANAMORPHIC OUTRO ----------------
    else:
        draw_design_rule_card(draw, gdraw, fonts, t)
        draw_centered_outro(draw, gdraw, fonts, t)

    # Anamorphic optical flash transitions across act cuts
    draw_transition_flare(gdraw, t)

    # Kinetic subtitles on top
    draw_subtitle(draw, gdraw, fonts, t)

    # Composite: base + Quarter-Res Multi-Scale Additive Optical Bloom + crisp RGBA overlay
    glow_soft = glow_im.filter(ImageFilter.GaussianBlur(radius=7.5)).resize((W, H), Image.BILINEAR)
    glow_core = glow_im.filter(ImageFilter.GaussianBlur(radius=2.2)).resize((W, H), Image.BILINEAR)
    bloom = np.array(glow_soft, dtype=np.float32) * 0.85 + np.array(glow_core, dtype=np.float32) * 0.45

    ov = np.array(overlay, dtype=np.float32)
    a = ov[:, :, 3:4] / 255.0
    comp = base.astype(np.float32) + bloom
    out = comp * (1.0 - a) + ov[:, :, :3] * a + bloom * 0.16 * a
    return np.clip(out, 0, 255).astype(np.uint8)


def load_all_scenes() -> dict:
    return {
        "s01a": fit_frame(SCENES_DIR / "s01a_bga_hero.png"),
        "s01b": fit_frame(SCENES_DIR / "s01b_bga_xray_reveal.png"),
        "s02a": fit_frame(SCENES_DIR / "s02a_bga_bad_wicking.png"),
        "s02b": fit_frame(SCENES_DIR / "s02b_bga_tented_void.png"),
        "s02c": fit_frame(SCENES_DIR / "s02c_bga_good_vippo.png"),
        "s03":  fit_frame(SCENES_DIR / "s03_xray_inspection.png"),
        "s04":  fit_frame(SCENES_DIR / "s04_hdi_bga_board.png"),
    }


def run_preview():
    out_dir = Path("/tmp/vippo_vfx_preview")
    out_dir.mkdir(parents=True, exist_ok=True)
    scenes = load_all_scenes()
    fonts = load_fonts()
    vig = make_vignette_mask()

    key_frames = [
        ("01_s01a_sheen",       2.60),
        ("02_s01_xray_beam",    7.45),
        ("03_s02a_pitch",      16.25),
        ("04_s02a_crack_vfx",  42.95),
        ("05_s02b_void_boom",  54.95),
        ("06_s03_axi_ai",      65.20),
        ("07_s02_laser_mid",   79.50),
        ("08_s02c_lockin",     83.60),
        ("09_s02c_hourglass",  91.50),
        ("10_act5_sheen_card", 105.45),
        ("11_transition_cut",  69.92),
        ("12_outro_flare",    109.80),
    ]
    thumbs = []
    for name, ts in key_frames:
        fi = min(N_FRAMES - 1, int(round(ts * FPS)))
        fr = render_frame(fi, scenes, fonts, vig)
        p = out_dir / f"{name}.jpg"
        Image.fromarray(fr).save(p, quality=92)
        thumbs.append(Image.fromarray(fr).resize((270, 480), Image.LANCZOS))
        print(f"Previewed {p}")

    sheet = Image.new("RGB", (270 * 6, 480 * 2))
    for i, th in enumerate(thumbs):
        sheet.paste(th, ((i % 6) * 270, (i // 6) * 480))
    sp = out_dir / "sheet_12_vfx.jpg"
    sheet.save(sp, quality=92)
    print(f"Saved {sp}")


def run_production():
    t0 = time.time()
    print(f"[1/3] Mastering PRO Cinema Sound Design + voice-00 (-14.0 LUFS, {DURATION:.2f}s)...")
    master_wav = build_audio_master()

    print(f"[2/3] Loading Midnight-Blue BGA/VIPPO scenes & streaming {N_FRAMES} PRO VFX frames...")
    scenes = load_all_scenes()
    fonts = load_fonts()
    vig = make_vignette_mask()

    cmd = [
        FFMPEG, "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0",
        "-i", str(master_wav),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
        "-movflags", "+faststart", "-shortest",
        str(OUT_MP4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t_ren = time.time()
    for fi in range(N_FRAMES):
        fr = render_frame(fi, scenes, fonts, vig)
        proc.stdin.write(fr.tobytes())
        if (fi + 1) % 250 == 0 or fi == N_FRAMES - 1:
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
    ap.add_argument("--preview", action="store_true", help="Render 12 PRO VFX keyframe previews + 6x2 contact sheet")
    args = ap.parse_args()
    if args.preview:
        run_preview()
    else:
        run_production()
