#!/usr/bin/env python3
"""
SMTInsider Reel #11 — 0402 / 0201 Tombstoning & Thermal Relief (IPC-7351C · Cinema-Interactive v5.5 PRO VFX)
=============================================================================================================
Exact verified SMT Reflow & Surface-Tension Physics (0402 Metric 1005 · Lead-Free SAC305):
  - Component mass & gravity weight (0402 chip resistor, 1.00 x 0.50 x 0.35 mm):
      * Mass:                     m     = 0.60 mg (6.0e-7 kg)
      * Gravity weight:           F_g   = m * g = 5.89 uN (~6 uN)
  - Molten SAC305 Solder (Sn96.5 / Ag3.0 / Cu0.5):
      * Liquidus melting point:   T_m   = 217 C (reflow peak ~245 C)
      * Liquid surface tension:   gamma = 0.45 N/m (450 mN/m, ~6x higher than water)
      * Wetting pull on 0.50 mm:  F_wet = gamma * w = 225 uN -> 38x stronger than gravity!
  - Thermal Asymmetry Failure (Direct-Connect Solid GND Plane vs Thin Signal Trace):
      * Pad A (0.15 mm trace):    Low copper thermal mass -> crosses 217 C liquidus FIRST!
      * Pad B (Direct 1oz GND):   Massive copper heatsink -> lags ~14 C colder (203 C, ~2.5 s melt delay)
      * Unbalanced torque:        225 uN vs 0 uN frozen paste -> snaps 0402 upright 90 deg in milliseconds!
  - Secondary Layout / SMT Traps:
      * Mixing Solder-Mask-Defined (SMD) GND pad with Non-Solder-Mask-Defined (NSMD) signal pad
      * Oversized outer-toe paste deposits & steep no-soak reflow ramp (> 3 C/s) magnifying dT
  - Production-Safe IPC-7351C Fix:
      * Dark thermal relief moat around Pad B + symmetric 0.15 mm (6 mil) thermal neck matching Pad A
      * Identical NSMD pads on both terminals (IPC-7351C)
      * -20% Home-Plate inner-notch stencil aperture (IPC-7525B anti-tombstone / anti-beading)
      * 60-90 s reflow thermal soak @ 150-180 C -> both pads cross 217 C within dT < 2 C (dt < 0.1 s)
      * Equal 225 uN <-> 225 uN forces cancel out -> Net Torque = 0 uN -> 0 deg self-centered flat joint!

Cinema-Interactive v5.5 PRO VFX Standard (demos/SMTINSIDER_PRODUCTION_STANDARD.md):
  - 100% Unified Glossy Midnight-Blue PCB + Brushed ENIG Gold + Mirror SAC305 + Matte-Black 0402 aesthetic
  - Pixel-aligned (0.00 px) transitions for Act 1 90-deg tombstone snap & Act 4 Emerald Laser Split-Scanner
  - Multi-Scale 1/4-Res Additive Optical Bloom + Anamorphic Flares + Chromatic Aberration + Impact Shake
  - Live Dual-Channel Reflow Oven Thermal Profile HUD (T_A(t) vs T_B(t) across 217 C SAC305 liquidus)
  - Procedural 30fps Reflow Heat Embers, Copper Heatsink Drain Flux Waves, Wetting Torque Arcs,
    Holographic Emerald Laser-Plasma Moat Cutter, Home-Plate Stencil Wireframe, Glass-Sheen Rule Card
  - Cinema Sound Design + locked voice-00 mastered via 2-pass EBU R128 (-14.0 LUFS, TP <= -1.2 dBFS)
  - 1080x1920 @ 30fps, 127.00 s (3,810 frames), H.264 High CRF 16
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
REEL_DIR = ROOT / "demos/reel_tombstoning"
SCENES_DIR = REEL_DIR / "scenes"
AUDIO_DIR = REEL_DIR / "audio"
BUILD_DIR = REEL_DIR / "build"
BUILD_DIR.mkdir(parents=True, exist_ok=True)
OUT_MP4 = REEL_DIR / "SMTInsider_Tombstoning_Thermal_Relief_9x16.mp4"
FFMPEG = "/tmp/c2v-bin/ffmpeg"

W, H = 1080, 1920
GW, GH = W // 4, H // 4
FPS = 30
DURATION = 127.00
N_FRAMES = int(round(DURATION * FPS))
SR = 48000

# Cinema-Interactive v5.5 PRO VFX Color Palette
C_WHITE = (246, 249, 255)
C_TEXT = (224, 232, 244)
C_MUTED = (144, 158, 178)
C_GOLD = (248, 200, 96)
C_AMBER = (255, 168, 58)
C_HEAT = (255, 108, 42)
C_CRIMSON = (255, 76, 82)
C_EMERALD = (64, 242, 166)
C_CYAN = (84, 226, 255)
C_COOL = (96, 196, 255)
C_PANEL_BG = (8, 13, 21)

# Exact 5-Act Timeline synced to verified voice-00 clips (120.16 s speech -> 127.00 s master)
SHOTS = [
    (0.00,   15.30),  # Shot 0: s01a -> 90 deg tombstone snap -> s01b
    (15.30,  55.70),  # Shot 1: s02a (0.6 mg / 6 uN vs 225 uN SAC305 @ 217 C, Pad A melts vs Pad B 203 C heatsink)
    (55.70,  74.70),  # Shot 2: s03  (38 deg drawbridge cross-section: SMD vs NSMD mismatch, oversized outer paste)
    (74.70, 112.80),  # Shot 3: s02a -> Emerald Laser-Plasma Split-Scanner -> s02b (Thermal moat + 0.15mm neck + Home-Plate + Soak)
    (112.80, 127.00), # Shot 4: s04  (Glass-Sheen IPC-7351C Rule Card + Golden Anamorphic Outro)
]

T_SNAP = 4.10
T_SLIDER_0, T_SLIDER_1 = 78.60, 87.20
T_OUTRO_0 = 121.60

# Exact pixel-measured normalized coordinates from scenes (verified on /tmp/tomb_grid.jpg)
# s01a / s01b (0.00 px drift)
P_S01_PADA = (0.375, 0.495)
P_S01_PADB = (0.625, 0.525)
P_S01_TOMB_MID = (0.400, 0.425)
P_S01_TOMB_TOP = (0.405, 0.345)
P_S01_GND = (0.765, 0.555)

# s02a / s02b (0.00 px drift, dead-center y = 0.500)
Y_CENTER = 0.500
X_PADA_OUT = 0.335
X_PADA_CTR = 0.382
X_BODY_CTR = 0.500
X_GND_EDGE = 0.502
X_PADB_CTR = 0.618
X_PADB_OUT = 0.665
X_NECK_MID = 0.696
X_HEATSINK = 0.840

# s03 cross-section (38 deg drawbridge tilt)
P_S03_TOE = (0.255, 0.545)
P_S03_PIVOT = (0.345, 0.495)
P_S03_LIFT_CAP = (0.675, 0.375)
P_S03_AIR_GAP = (0.680, 0.482)
P_S03_SMD_PAD = (0.740, 0.555)

# Deterministic particle tables
_RNG = np.random.default_rng(7351)
AMBIENT_DUST = [
    (
        float(_RNG.uniform(0.04, 0.96)),
        float(_RNG.uniform(0.04, 0.96)),
        float(_RNG.uniform(-0.008, 0.008)),
        float(_RNG.uniform(-0.015, -0.004)),
        float(_RNG.uniform(2.0, 5.6)),
        float(_RNG.uniform(0.0, 6.28)),
        i % 3,
    )
    for i in range(30)
]

HEAT_EMBERS = [
    (
        float(_RNG.uniform(0.14, 0.86)),
        float(_RNG.uniform(0.0, 1.0)),
        float(_RNG.uniform(55.0, 165.0)),
        float(_RNG.uniform(-26.0, 26.0)),
        float(_RNG.uniform(2.0, 4.8)),
        float(_RNG.uniform(0.0, 6.28)),
    )
    for _ in range(28)
]

LASER_SPARKS = [
    (
        float(_RNG.uniform(0.32, 0.68)),
        float(_RNG.uniform(0.0, 1.0)),
        float(_RNG.uniform(45.0, 180.0)),
        float(_RNG.uniform(-62.0, 62.0)),
        float(_RNG.uniform(2.0, 5.4)),
    )
    for _ in range(32)
]

SNAP_SPARKS = [
    (
        float(_RNG.uniform(-1.0, 1.0)),
        float(_RNG.uniform(-1.0, 0.4)),
        float(_RNG.uniform(0.0, 1.0)),
        float(_RNG.uniform(35.0, 125.0)),
        float(_RNG.uniform(2.2, 4.8)),
    )
    for _ in range(22)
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
        "hud_val": ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 24),
        "hud_sm":  ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 15),
        "badge":   ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 16),
        "sub":     ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 33),
        "rule_k":  ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 18),
        "rule_h":  ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 34),
        "rule_b":  ImageFont.truetype("/tmp/ttf/Inter-Medium.ttf", 23),
        "rule_m":  ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 18),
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
    if shift_px <= 0:
        return arr
    out = arr.copy()
    out[:, shift_px:, 0] = arr[:, :-shift_px, 0]
    out[:, :-shift_px, 2] = arr[:, shift_px:, 2]
    return out


def compute_camera_shake(t: float) -> tuple[float, float, float, int]:
    """
    Impact micro-shake, punch zoom & optical RGB split synced to physical reflow beats:
      - 4.10s:  0402 snaps 90 deg vertical inside reflow oven!
      - 28.50s: Pad A crosses 217 C liquidus -> 225 uN wetting flash!
      - 50.20s: Unbalanced torque climax -> 90 deg flip!
      - 70.60s: Drawbridge open-circuit lift highlight!
      - 87.20s: Thermal relief moat lock-in!
    """
    impacts = [
        (T_SNAP, 0.72, 0.0052, 0.019, 6),
        (28.50,  0.48, 0.0024, 0.010, 3),
        (50.20,  0.70, 0.0044, 0.016, 5),
        (70.60,  0.48, 0.0028, 0.010, 4),
        (87.20,  0.55, 0.0014, 0.012, 2),
    ]
    sx = sy = pz = 0.0
    ca = 0
    for ti, dur, amp, zamp, camp in impacts:
        dt = t - ti
        if 0.0 <= dt <= dur:
            env = math.exp(-dt * (5.8 / dur)) * math.sin(math.pi * clamp(dt / 0.045))
            sx += amp * env * math.sin(dt * 108.0)
            sy += amp * env * math.cos(dt * 84.0) * 0.75
            pz += zamp * math.exp(-dt * (4.6 / dur)) * math.sin(math.pi * clamp(dt / 0.11))
            ca = max(ca, int(round(camp * math.exp(-dt * (6.5 / dur)))))
    for ts in [SHOTS[1][0], SHOTS[2][0], SHOTS[3][0], SHOTS[4][0]]:
        ad = abs(t - ts)
        if ad < 0.16:
            p = 1.0 - ad / 0.16
            ca = max(ca, int(round(6 * p * p)))
            pz += 0.020 * p * p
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
    filt = ((freqs >= f_lo) & (freqs <= f_hi)).astype(np.float64)
    return np.fft.irfft(spec * filt, n=n)


def synth_tombstone_snap(dur=0.88, gain=1.0, seed=71):
    """Metallic ceramic 0402 flip snap + molten solder sizzle + deep sub-bass punch."""
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    # Sharp ceramic-metallic flick transient
    flick = (
        0.55 * np.sin(2 * np.pi * 1680.0 * t) * np.exp(-t * 42.0)
        + 0.35 * np.sin(2 * np.pi * 2840.0 * t) * np.exp(-t * 55.0)
        + 0.25 * np.sin(2 * np.pi * 760.0 * t) * np.exp(-t * 22.0)
    ) * np.clip(t / 0.0015, 0.0, 1.0)
    # Hot solder sizzle burst
    sizz = bandpass_noise(dur, 2600.0, 8800.0, seed=seed)
    sizz /= max(1e-6, np.max(np.abs(sizz)))
    sizz *= np.exp(-t * 8.5) * 0.38
    # Sub-bass torque impact
    f = 118.0 * ((38.0 / 118.0) ** np.clip(t / 0.22, 0.0, 1.0))
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 5.2) * 0.78
    return (0.85 * flick + sizz + sub) * gain


def synth_reflow_sizzle(dur=2.4, gain=1.0, seed=31):
    """Warm infrared reflow flux sizzle + liquidus shimmer pulse."""
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    env = np.sin(np.pi * t / dur) ** 0.9
    nz = bandpass_noise(dur, 2200.0, 7400.0, seed=seed)
    nz /= max(1e-6, np.max(np.abs(nz)))
    # Subtle micro-crackle modulation
    mod = 0.55 + 0.45 * (np.sin(2 * np.pi * 17.0 * t) ** 4)
    warm = 0.28 * np.sin(2 * np.pi * 140.0 * t) + 0.16 * np.sin(2 * np.pi * 280.0 * t)
    return (0.48 * nz * mod + warm) * env * gain


def synth_sub_impact(dur=0.78, f0=104.0, f1=38.0, gain=1.0):
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    f = f0 * ((f1 / f0) ** np.clip(t / 0.24, 0.0, 1.0))
    ph = 2 * np.pi * np.cumsum(f) / SR
    sub = np.sin(ph) * np.exp(-t * 4.8) * np.clip(t / 0.008, 0.0, 1.0)
    click = bandpass_noise(dur, 900.0, 3500.0, seed=13)
    click /= max(1e-6, np.max(np.abs(click)))
    return (sub + 0.20 * click * np.exp(-t * 36.0)) * gain


def synth_whoosh(dur=0.56, f_lo=240.0, f_hi=2800.0, gain=1.0, seed=5):
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    env = np.sin(np.pi * t / dur) ** 1.6
    nz = bandpass_noise(dur, f_lo, f_hi, seed=seed)
    nz /= max(1e-6, np.max(np.abs(nz)))
    tone = 0.26 * np.sin(2 * np.pi * np.cumsum(np.linspace(150.0, 440.0, n)) / SR)
    return (0.78 * nz + tone) * env * gain


def synth_ai_ping(dur=0.16, f0=1120.0, gain=1.0):
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    env = np.exp(-t * 24.0) * np.clip(t / 0.004, 0.0, 1.0)
    return (0.72 * np.sin(2 * np.pi * f0 * t) + 0.28 * np.sin(2 * np.pi * (f0 * 1.5) * t)) * env * gain


def synth_laser_wipe(dur=3.8, gain=1.0, seed=47):
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    env = np.sin(np.pi * t / dur) ** 0.9
    f = 240.0 * ((960.0 / 240.0) ** (t / dur))
    ph = 2 * np.pi * np.cumsum(f) / SR
    shim = 0.42 * np.sin(ph) + 0.28 * np.sin(1.5 * ph) + 0.18 * np.sin(2.0 * ph)
    air = bandpass_noise(dur, 2000.0, 7200.0, seed=seed)
    air /= max(1e-6, np.max(np.abs(air)))
    return (shim + 0.26 * air) * env * gain


def synth_chime(freqs=(523.25, 659.25, 783.99, 1046.5), dur=1.45, gain=1.0):
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for k, f in enumerate(freqs):
        env = np.exp(-t * (2.5 + k * 0.55)) * np.clip(t / 0.012, 0.0, 1.0)
        sig += (0.8 * np.sin(2 * np.pi * f * t) + 0.2 * np.sin(4 * np.pi * f * t)) * env
    return sig * (gain / max(1, len(freqs)))


def synth_ambient_bed(dur=DURATION):
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    bed = (
        0.44 * np.sin(2 * np.pi * 55.0 * t)
        + 0.24 * np.sin(2 * np.pi * 110.0 * t + 0.35 * np.sin(2 * np.pi * 0.11 * t))
        + 0.16 * np.sin(2 * np.pi * 165.0 * t + 0.20 * np.sin(2 * np.pi * 0.06 * t))
        + 0.10 * np.sin(2 * np.pi * 220.0 * t)
        + 0.06 * np.sin(2 * np.pi * 329.63 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.05 * t))
    )
    return bed * np.clip(t / 1.5, 0.0, 1.0) * np.clip((dur - t) / 2.4, 0.0, 1.0)


def build_audio_master() -> Path:
    n_tot = int(round(DURATION * SR))
    vo_bus = np.zeros((n_tot, 2), dtype=np.float64)
    sfx_bus = np.zeros((n_tot, 2), dtype=np.float64)

    for t0, path in [
        (0.00,   AUDIO_DIR / "vo_01_hook.wav"),
        (15.30,  AUDIO_DIR / "vo_02_physics.wav"),
        (55.70,  AUDIO_DIR / "vo_03_trap.wav"),
        (74.70,  AUDIO_DIR / "vo_04_fix.wav"),
        (112.80, AUDIO_DIR / "vo_05_rule.wav"),
    ]:
        add_stereo(vo_bus, t0, read_wav_mono(path), gain=0.95, pan=0.0)

    # Automatic sidechain ducking of dark-studio harmonic bed under voice-00
    vo_mono = np.abs(vo_bus[:, 0])
    win = int(0.12 * SR)
    vo_env = np.convolve(vo_mono, np.ones(win) / win, mode="same")
    duck = 1.0 - 0.54 * np.clip(vo_env / 0.06, 0.0, 1.0)

    bed = synth_ambient_bed(DURATION) * duck
    sfx_bus[:, 0] += bed * 0.023
    sfx_bus[:, 1] += bed * 0.023

    # Optical whooshes at act transitions
    for idx, ts in enumerate([15.10, 55.50, 74.50, 112.60]):
        add_stereo(sfx_bus, ts, synth_whoosh(0.54, 240.0, 2700.0, 0.095, seed=20 + idx), pan=(-0.12 if idx % 2 else 0.12))

    # Act 1: Reflow sizzle buildup -> 90 deg tombstone metallic snap + lock-on reticle ping
    add_stereo(sfx_bus, 1.60, synth_reflow_sizzle(2.45, 0.075, seed=17), pan=-0.10)
    add_stereo(sfx_bus, T_SNAP - 0.02, synth_tombstone_snap(0.92, 0.175, seed=71), pan=-0.12)
    add_stereo(sfx_bus, 6.45, synth_ai_ping(0.18, 940.0, 0.065), pan=-0.10)
    add_stereo(sfx_bus, 11.10, synth_ai_ping(0.16, 1120.0, 0.055), pan=0.18)

    # Act 2: SAC305 217 C liquidus flash + heatsink drain pulse + unbalanced torque snap
    add_stereo(sfx_bus, 28.40, synth_reflow_sizzle(2.60, 0.085, seed=31), pan=-0.18)
    add_stereo(sfx_bus, 34.00, synth_ai_ping(0.15, 1080.0, 0.06), pan=-0.18)
    add_stereo(sfx_bus, 41.00, synth_ai_ping(0.15, 860.0, 0.06), pan=0.20)
    add_stereo(sfx_bus, 50.18, synth_tombstone_snap(0.95, 0.165, seed=88), pan=-0.10)

    # Act 3: Drawbridge pad/paste asymmetry reticle pings + lift impact
    add_stereo(sfx_bus, 59.40, synth_ai_ping(0.15, 960.0, 0.06), pan=0.16)
    add_stereo(sfx_bus, 65.80, synth_reflow_sizzle(2.20, 0.075, seed=39), pan=-0.18)
    add_stereo(sfx_bus, 70.58, synth_sub_impact(0.70, 96.0, 40.0, 0.125), pan=0.14)
    add_stereo(sfx_bus, 70.65, synth_ai_ping(0.16, 1180.0, 0.06), pan=0.16)

    # Act 4: Holographic Emerald Laser-Plasma Thermal Moat Cutter + Self-Centering Lock-In Chord!
    add_stereo(sfx_bus, T_SLIDER_0, synth_laser_wipe(4.3, 0.125, seed=41), pan=-0.10)
    add_stereo(sfx_bus, T_SLIDER_0 + 4.3, synth_laser_wipe(4.3, 0.115, seed=42), pan=0.12)
    add_stereo(sfx_bus, T_SLIDER_1 - 0.02, synth_sub_impact(0.68, 92.0, 42.0, 0.13), pan=0.0)
    add_stereo(sfx_bus, T_SLIDER_1, synth_chime((523.25, 659.25, 783.99, 1174.66), 1.60, 0.16), pan=0.08)
    add_stereo(sfx_bus, 92.00, synth_ai_ping(0.14, 1280.0, 0.055), pan=0.0)
    add_stereo(sfx_bus, 106.20, synth_chime((587.33, 739.99, 880.0, 1174.66), 1.35, 0.12), pan=0.0)

    # Act 5: IPC-7351C rule bullet ticks + Golden Sonar Outro shimmer
    for bt in [114.00, 115.60, 117.20, 118.80]:
        add_stereo(sfx_bus, bt, synth_ai_ping(0.11, 1340.0, 0.055), pan=0.0)
    add_stereo(sfx_bus, T_OUTRO_0, synth_chime((440.0, 523.25, 659.25, 783.99, 1046.5), 2.30, 0.155), pan=0.0)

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
# PRO VFX OPTICAL BLOOM, VECTOR ARROWS & CINEMA OVERLAYS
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
    if intensity <= 0.01:
        return
    glow_line(gdraw, cx - half_w, cy, cx + half_w, cy, 10, color, intensity * 0.60)
    glow_line(gdraw, cx - half_w * 0.45, cy, cx + half_w * 0.45, cy, 18, color, intensity * 0.80)
    glow_circle(gdraw, cx, cy, 30, C_WHITE, intensity * 0.55)


def draw_vector_arrow(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw,
                      p0: tuple[float, float], p1: tuple[float, float],
                      color, alpha: float, width: int = 5, head_len: float = 18.0, head_w: float = 11.0):
    """Crisp anti-aliased glowing force/flux vector arrow with triangle arrowhead."""
    if alpha <= 0.01:
        return
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    L = max(1.0, math.hypot(dx, dy))
    ux, uy = dx / L, dy / L
    px, py = -uy, ux
    bx, by = x1 - ux * head_len, y1 - uy * head_len
    glow_line(gdraw, x0, y0, x1, y1, width * 4.5, color, 0.42 * alpha)
    draw.line([(x0, y0), (bx, by)], fill=(*color, int(245 * alpha)), width=width)
    draw.line([(x0, y0), (bx, by)], fill=(*C_WHITE, int(155 * alpha)), width=max(1, width // 3))
    tri = [
        (x1, y1),
        (bx + px * head_w, by + py * head_w),
        (bx - px * head_w, by - py * head_w),
    ]
    draw.polygon(tri, fill=(*color, int(250 * alpha)))
    glow_circle(gdraw, x1, y1, 18, color, 0.35 * alpha)


def draw_curved_torque_arc(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw,
                           cx: float, cy: float, radius: float,
                           ang0_deg: float, ang1_deg: float,
                           color, alpha: float, width: int = 5, arrow_at_end: bool = True):
    """Glowing curved rotational torque arc with arrowhead (for 90 deg flip torque)."""
    if alpha <= 0.01:
        return
    steps = 28
    pts = []
    for i in range(steps + 1):
        a = math.radians(ang0_deg + (ang1_deg - ang0_deg) * (i / steps))
        pts.append((cx + radius * math.cos(a), cy + radius * math.sin(a)))
    for i in range(len(pts) - 1):
        glow_line(gdraw, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], width * 4.2, color, 0.40 * alpha)
    draw.line(pts, fill=(*color, int(245 * alpha)), width=width)
    draw.line(pts, fill=(*C_WHITE, int(145 * alpha)), width=max(1, width // 3))
    if arrow_at_end and len(pts) >= 2:
        x0, y0 = pts[-2]
        x1, y1 = pts[-1]
        dx, dy = x1 - x0, y1 - y0
        L = max(1.0, math.hypot(dx, dy))
        ux, uy = dx / L, dy / L
        px, py = -uy, ux
        hl, hw = 18.0, 11.0
        tip = (x1 + ux * 6.0, y1 + uy * 6.0)
        bx, by = tip[0] - ux * hl, tip[1] - uy * hl
        draw.polygon([tip, (bx + px * hw, by + py * hw), (bx - px * hw, by - py * hw)],
                     fill=(*color, int(252 * alpha)))
        glow_circle(gdraw, tip[0], tip[1], 22, color, 0.44 * alpha)


def draw_ambient_bokeh(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, t: float, act_tint):
    for x0, y0, vx, vy, r, ph, kind in AMBIENT_DUST:
        nx = (x0 + vx * t) % 1.0
        ny = (y0 + vy * t) % 1.0
        if 0.05 < ny < 0.25 and nx > 0.40:
            continue
        if 0.78 < ny < 0.87:
            continue
        tw = 0.45 + 0.55 * math.sin(t * 1.4 + ph)
        px, py = nx * W, ny * H
        col = act_tint if kind == 0 else (C_GOLD if kind == 1 else C_AMBER)
        draw.ellipse((px - r, py - r, px + r, py + r), fill=(*col, int(34 * tw)))
        if r > 4.0:
            glow_circle(gdraw, px, py, r * 3.4, col, 0.13 * tw)


def draw_reflow_heat_embers(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw,
                            t: float, alpha: float, y_base: float = 0.58, color=C_HEAT):
    """Rising infrared reflow thermal convection embers & subtle heat shimmer."""
    if alpha <= 0.01:
        return
    for nx, ph, dy_max, dx_wob, rad, sph in HEAT_EMBERS:
        u = (t * 0.45 + ph) % 1.0
        px = nx * W + math.sin(t * 2.6 + sph) * dx_wob
        py = y_base * H - u * dy_max * 1.8
        fade = math.sin(math.pi * u) * alpha
        if fade <= 0.02:
            continue
        col = C_GOLD if u < 0.35 else color
        draw.ellipse((px - rad, py - rad, px + rad, py + rad), fill=(*col, int(135 * fade)))
        if rad > 3.2:
            glow_circle(gdraw, px, py, rad * 3.6, col, 0.22 * fade)


def draw_progress_bar(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, t: float, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    x0, x1, y = 44, W - 44, 24
    px = x0 + (x1 - x0) * clamp(t / DURATION)
    draw.rounded_rectangle((x0, y, x1, y + 4), radius=2, fill=(36, 48, 66, int(145 * alpha)))
    col = C_AMBER if t < 15.3 else (C_CRIMSON if t < 74.7 else (C_EMERALD if t < 112.8 else C_GOLD))
    draw.rounded_rectangle((x0, y, max(x0 + 4, int(px)), y + 4), radius=2, fill=(*col, int(235 * alpha)))
    for ts, _ in SHOTS[1:]:
        tx = x0 + int((x1 - x0) * (ts / DURATION))
        draw.line([(tx, y - 2), (tx, y + 6)], fill=(12, 18, 28, int(220 * alpha)), width=2)
    draw.ellipse((px - 5, y - 3, px + 5, y + 7), fill=(*C_WHITE, int(250 * alpha)))
    glow_circle(gdraw, px, y + 2, 18, col, 0.55 * alpha)


def draw_transition_flare(gdraw: ImageDraw.ImageDraw, t: float):
    for ts, col in [
        (SHOTS[1][0], C_AMBER),
        (SHOTS[2][0], C_CRIMSON),
        (SHOTS[3][0], C_EMERALD),
        (SHOTS[4][0], C_GOLD),
    ]:
        dt = t - ts
        if abs(dt) < 0.22:
            p = 1.0 - abs(dt) / 0.22
            sx = W * (0.5 + (dt / 0.22) * 0.55)
            glow_line(gdraw, sx, 0, sx, H, 85, col, 0.50 * p * p)
            glow_anamorphic_flare(gdraw, sx, H * 0.48, 400 * p, col, 0.62 * p * p)


def draw_brand_corner(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, fonts, t: float, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    a = int(255 * alpha)
    x0, y0 = 46, 52
    draw.ellipse((x0, y0 + 2, x0 + 26, y0 + 28), outline=(*C_GOLD, a), width=3)
    draw.ellipse((x0 + 8, y0 + 10, x0 + 18, y0 + 20), fill=(*C_GOLD, a))
    glow_circle(gdraw, x0 + 13, y0 + 15, 22, C_GOLD, 0.34 * alpha)
    draw.text((x0 + 38, y0 - 1), "SMTINSIDER", font=fonts["brand"], fill=(*C_WHITE, a))
    draw.text((x0 + 38, y0 + 33), "REFLOW · IPC-7351C", font=fonts["tag"], fill=(*C_GOLD, int(230 * alpha)))


def draw_callout(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, fonts,
                 anchor: tuple[float, float], box_pos: tuple[int, int],
                 title: str, sub: str, accent, alpha: float, align: str = "left"):
    if alpha <= 0.01:
        return
    a = int(255 * alpha)
    tb1 = draw.textbbox((0, 0), title, font=fonts["card_t"])
    tb2 = draw.textbbox((0, 0), sub, font=fonts["card_s"])
    bw = max(tb1[2] - tb1[0], tb2[2] - tb2[0]) + 34
    bh = 72
    bx, by = box_pos
    if align == "right":
        bx -= bw
    bx = int(clamp(bx, 34, W - bw - 34))
    by = int(clamp(by, 125, H - bh - 120))

    # Crisp elbow leader line from box edge to anchor
    ax, ay = anchor
    lx0 = bx + bw if ax > bx + bw else (bx if ax < bx else bx + bw * 0.5)
    ly0 = by + bh if ay > by + bh else (by if ay < by else by + bh * 0.5)
    mid_x = lx0 + (ax - lx0) * 0.45
    draw.line([(lx0, ly0), (mid_x, ly0), (ax, ay)], fill=(*accent, int(210 * alpha)), width=2)
    draw.ellipse((ax - 6, ay - 6, ax + 6, ay + 6), fill=(*accent, a), outline=(*C_WHITE, a), width=2)
    glow_circle(gdraw, ax, ay, 24, accent, 0.42 * alpha)

    draw.rounded_rectangle(
        (bx, by, bx + bw, by + bh), radius=12,
        fill=(*C_PANEL_BG, int(238 * alpha)),
        outline=(*accent, int(205 * alpha)), width=2,
    )
    draw.rectangle((bx + 2, by + 10, bx + 7, by + bh - 10), fill=(*accent, a))
    glow_line(gdraw, bx + 4, by + 10, bx + 4, by + bh - 10, 14, accent, 0.34 * alpha)
    draw.text((bx + 18, by + 10), title, font=fonts["card_t"], fill=(*C_WHITE, a))
    draw.text((bx + 18, by + 40), sub, font=fonts["card_s"], fill=(*accent, int(242 * alpha)))


def draw_tactical_reticle(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw,
                          cx: float, cy: float, r: float, color, alpha: float,
                          label: str = "", font=None, sonar_p: float = 1.0, label_pos: str = "above"):
    if alpha <= 0.01:
        return
    a = int(245 * alpha)
    arm = max(8.0, r * 0.34)
    x0, y0, x1, y1 = cx - r, cy - r, cx + r, cy + r
    for (px, py, dx, dy) in [
        (x0, y0, arm, arm), (x1, y0, -arm, arm),
        (x0, y1, arm, -arm), (x1, y1, -arm, -arm),
    ]:
        draw.line([(px, py), (px + dx, py)], fill=(*color, a), width=2)
        draw.line([(px, py), (px, py + dy)], fill=(*color, a), width=2)
    draw.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), fill=(*color, a))
    glow_circle(gdraw, cx, cy, r * 0.9, color, 0.22 * alpha)
    if 0.0 < sonar_p < 1.0:
        sr = r * (1.0 + 1.6 * sonar_p)
        draw.ellipse((cx - sr, cy - sr, cx + sr, cy + sr), outline=(*color, int(215 * (1.0 - sonar_p) * alpha)), width=2)
    if label and font is not None:
        tb = draw.textbbox((0, 0), label, font=font)
        lw, lh = tb[2] - tb[0], tb[3] - tb[1]
        lx = int(clamp(cx - lw * 0.5, 40, W - lw - 40))
        ly = int(y1 + 8) if label_pos == "below" else int(y0 - lh - 10)
        draw.rounded_rectangle((lx - 6, ly - 3, lx + lw + 6, ly + lh + 4), radius=4,
                               fill=(10, 14, 22, int(234 * alpha)), outline=(*color, int(195 * alpha)), width=1)
        draw.text((lx, ly), label, font=font, fill=(*color, a))


# ---------------------------------------------------------------------------
# LIVE DUAL-CHANNEL REFLOW THERMAL PROFILE HUD (T_A(t) vs T_B(t) @ 217 C)
# ---------------------------------------------------------------------------
def draw_reflow_thermal_hud(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, fonts,
                            mode_title: str, dt_lag: float, torque_unbal: float,
                            soak_blend: float, status_ok: bool, t: float, alpha: float = 1.0):
    """
    Live SAC305 Reflow Oven Dual-Pad Thermal Profile HUD (top-right, 468..1036, 118..452).
    Plots real-time PAD A (thin signal trace) vs PAD B (GND pad) temperature across 217 C liquidus!
    """
    if alpha <= 0.01:
        return
    x0, y0, x1, y1 = 468, 118, 1036, 452
    a = int(255 * alpha)
    bc = C_EMERALD if status_ok else C_CRIMSON
    alert_p = 0.65 + 0.35 * math.sin(t * 7.2) if not status_ok else 0.45

    draw.rounded_rectangle(
        (x0, y0, x1, y1), radius=14,
        fill=(7, 12, 20, int(244 * alpha)),
        outline=(*bc, int((135 + 75 * alert_p) * alpha)), width=2,
    )
    glow_line(gdraw, x0 + 20, y0, x1 - 20, y0, 18, bc, 0.32 * alert_p * alpha)

    draw.text((x0 + 18, y0 + 13), f"SAC305 REFLOW · {mode_title}", font=fonts["hud_lbl"], fill=(*C_GOLD, int(245 * alpha)))
    badge = "PASS" if status_ok else "FAIL"
    bg = (12, 54, 38) if status_ok else (62, 16, 20)
    draw.rounded_rectangle((x1 - 88, y0 + 10, x1 - 14, y0 + 35), radius=6,
                           fill=(*bg, int(240 * alpha)), outline=(*bc, int(215 * alpha)), width=1)
    draw.text((x1 - 71, y0 + 14), badge, font=fonts["hud_sm"], fill=(*bc, a))
    glow_circle(gdraw, x1 - 51, y0 + 22, 30, bc, 0.28 * alert_p * alpha)

    # Thermal profile plot box (120..260 C vertical, time horizontal)
    px0, py0, px1, py1 = x0 + 18, y0 + 48, x1 - 18, y0 + 210
    pw, ph = px1 - px0, py1 - py0
    draw.rounded_rectangle((px0, py0, px1, py1), radius=8,
                           fill=(5, 9, 15, int(238 * alpha)), outline=(34, 48, 68, int(195 * alpha)), width=1)

    for k in range(1, 4):
        gy = py0 + int(ph * k / 4)
        draw.line([(px0 + 2, gy), (px1 - 2, gy)], fill=(24, 36, 52, int(145 * alpha)), width=1)
    for k in range(1, 5):
        gx = px0 + int(pw * k / 5)
        draw.line([(gx, py0 + 2), (gx, py1 - 2)], fill=(24, 36, 52, int(145 * alpha)), width=1)

    def temp_to_y(temp_c: float) -> float:
        # Maps 120 C .. 260 C cleanly into plot area above bottom labels
        u = clamp((temp_c - 120.0) / 140.0, 0.0, 1.0)
        return (py1 - 22) - u * (ph - 38)

    # Optional golden SOAK band (150..180 C) fading in as soak_blend -> 1.0
    if soak_blend > 0.05:
        sx0 = px0 + int(pw * 0.22)
        sx1 = px0 + int(pw * 0.56)
        sy_top = int(temp_to_y(180.0))
        sy_bot = int(temp_to_y(150.0))
        draw.rectangle((sx0, sy_top, sx1, sy_bot), fill=(248, 200, 96, int(36 * soak_blend * alpha)))
        draw.text((sx0 + 6, sy_bot + 3), "60-90s SOAK 165°C", font=fonts["card_xs"],
                  fill=(*C_GOLD, int(225 * soak_blend * alpha)))

    # 217 C SAC305 LIQUIDUS dashed line
    y_liq = int(temp_to_y(217.0))
    for dx in range(px0 + 6, px1 - 6, 14):
        draw.line([(dx, y_liq), (min(px1 - 6, dx + 7), y_liq)], fill=(*C_AMBER, int(195 * alpha)), width=1)
    draw.text((px0 + 8, y_liq - 18), "217°C SAC305 LIQUIDUS", font=fonts["card_xs"], fill=(*C_AMBER, int(235 * alpha)))

    # Legend top-right inside plot
    draw.text((px1 - 156, py0 + 6), "PAD A", font=fonts["card_xs"], fill=(*C_HEAT, int(245 * alpha)))
    draw.text((px1 - 88, py0 + 6), "PAD B", font=fonts["card_xs"], fill=(*(C_EMERALD if status_ok else C_COOL), int(245 * alpha)))

    # Compute smooth reflow curves for Pad A (signal) and Pad B (GND)
    # Without soak (soak_blend=0): fast linear ramp into 245 C peak -> Pad B lags by dt_lag C
    # With soak (soak_blend=1): clean plateau at 165 C equalizing pads -> dT < 2 C across 217 C!
    n_pts = 96
    pts_a, pts_b = [], []
    for i in range(n_pts):
        u = i / (n_pts - 1)
        # Base no-soak steep ramp
        t_steep = 128.0 + 118.0 * smoothstep(0.05, 0.80, u) - 36.0 * smoothstep(0.84, 1.0, u)
        # Soak profile (165 C plateau from u=0.22..0.56, then smooth peak to 245 C)
        t_soak = (
            128.0
            + 38.0 * smoothstep(0.04, 0.25, u)
            + 8.0 * smoothstep(0.25, 0.56, u)
            + 72.0 * smoothstep(0.56, 0.82, u)
            - 36.0 * smoothstep(0.85, 1.0, u)
        )
        ta = t_steep * (1.0 - soak_blend) + t_soak * soak_blend
        # Pad B lags by dt_lag during ramp-up & liquidus crossing
        lag_shape = math.sin(math.pi * clamp((u - 0.08) / 0.82))
        tb = ta - dt_lag * (0.25 + 0.75 * lag_shape)
        vx = px0 + 4 + u * (pw - 8)
        pts_a.append((vx, temp_to_y(ta)))
        pts_b.append((vx, temp_to_y(tb)))

    col_a = C_EMERALD if status_ok else C_HEAT
    col_b = C_CYAN if status_ok else C_COOL
    for i in range(0, n_pts - 2, 2):
        glow_line(gdraw, pts_a[i][0], pts_a[i][1], pts_a[i + 2][0], pts_a[i + 2][1], 12, col_a, 0.36 * alpha)
        glow_line(gdraw, pts_b[i][0], pts_b[i][1], pts_b[i + 2][0], pts_b[i + 2][1], 12, col_b, 0.34 * alpha)
    draw.line(pts_b, fill=(*col_b, a), width=3)
    draw.line(pts_a, fill=(*col_a, a), width=3)

    # Moving reflow probe dot sweeping across liquidus zone
    dot_i = int((0.18 + 0.68 * ((t * 0.22) % 1.0)) * (n_pts - 1))
    dax, day = pts_a[dot_i]
    dbx, dby = pts_b[dot_i]
    if not status_ok and abs(dby - day) > 4:
        draw.line([(dax, day), (dbx, dby)], fill=(*C_CRIMSON, int(215 * alpha)), width=2)
    draw.ellipse((dax - 4, day - 4, dax + 4, day + 4), fill=(*C_WHITE, a))
    draw.ellipse((dbx - 4, dby - 4, dbx + 4, dby + 4), fill=(*C_WHITE, a))
    glow_circle(gdraw, dax, day, 16, col_a, 0.45 * alpha)

    # Axis labels cleanly below plot
    draw.text((px0 + 8, py1 - 17), "PREHEAT", font=fonts["card_xs"], fill=(*C_MUTED, int(190 * alpha)))
    draw.text((px0 + int(pw * 0.42), py1 - 17), "SOAK", font=fonts["card_xs"], fill=(*C_MUTED, int(190 * alpha)))
    draw.text((px1 - 90, py1 - 17), "245°C PEAK", font=fonts["card_xs"], fill=(*C_MUTED, int(190 * alpha)))

    # Metrics row: dT LAG · WETTING PULL · TILT RISK
    my = y0 + 222
    draw.text((x0 + 18, my), "PAD dT @ 217°C", font=fonts["card_xs"], fill=(*C_MUTED, int(215 * alpha)))
    draw.text((x0 + 206, my), "SAC305 PULL", font=fonts["card_xs"], fill=(*C_MUTED, int(215 * alpha)))
    draw.text((x0 + 394, my), "0402 WEIGHT", font=fonts["card_xs"], fill=(*C_MUTED, int(215 * alpha)))

    dt_col = C_EMERALD if dt_lag <= 2.5 else C_CRIMSON
    draw.text((x0 + 18, my + 18), f"{dt_lag:.1f} °C", font=fonts["hud_val"], fill=(*dt_col, a))
    draw.text((x0 + 206, my + 18), "225 µN", font=fonts["hud_val"], fill=(*C_GOLD, a))
    draw.text((x0 + 394, my + 18), "6 µN", font=fonts["hud_val"], fill=(*C_CYAN, a))

    # Footer big headline readout
    fy = y0 + 282
    draw.line([(x0 + 18, fy - 8), (x1 - 18, fy - 8)], fill=(45, 58, 78, int(190 * alpha)), width=1)
    if status_ok:
        ftxt = "NET TORQUE: 0 µN"
        rtxt = "0° FLAT SAFE"
        rcol = C_EMERALD
    elif "ASYMMETRY" in mode_title:
        ftxt = f"TOE TORQUE: +{torque_unbal:.0f} µN"
        rtxt = "38° LIFT!"
        rcol = C_AMBER
    else:
        ftxt = f"NET TORQUE: +{torque_unbal:.0f} µN"
        rtxt = "38× GRAVITY!"
        rcol = C_AMBER
    draw.text((x0 + 18, fy + 2), ftxt, font=fonts["hud_val"], fill=(*bc, a))
    rtb = draw.textbbox((0, 0), rtxt, font=fonts["hud_sm"])
    draw.text((x1 - 18 - (rtb[2] - rtb[0]), fy + 9), rtxt, font=fonts["hud_sm"], fill=(*rcol, int(245 * alpha)))


# ---------------------------------------------------------------------------
# ACT-SPECIFIC PRO VFX RENDERERS (REFLOW SNAP, HEATSINK DRAIN, TORQUE, MOAT)
# ---------------------------------------------------------------------------
def draw_act1_tombstone_snap_vfx(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw,
                                 fonts, mfn, t: float, alpha: float):
    """Act 1 PRO VFX: Pre-snap infrared oven heat -> Molten flash & 90 deg torque snap -> AI Reticle Lock."""
    if alpha <= 0.01:
        return
    p_a = mfn(*P_S01_PADA)
    p_b = mfn(*P_S01_PADB)
    p_top = mfn(*P_S01_TOMB_TOP)
    p_mid = mfn(*P_S01_TOMB_MID)
    p_gnd = mfn(*P_S01_GND)

    # Warm reflow oven heat embers throughout Shot 0
    draw_reflow_heat_embers(draw, gdraw, t, alpha * 0.85, y_base=0.60, color=C_HEAT)

    # Pre-snap thermal glow concentrating on Pad A (thin trace heats faster!)
    if t < T_SNAP:
        buildup = smoothstep(1.2, T_SNAP, t)
        glow_circle(gdraw, p_a[0], p_a[1], 65 + 45 * buildup, C_HEAT, 0.45 * buildup * alpha)
        glow_circle(gdraw, p_b[0], p_b[1], 55, C_COOL, 0.16 * buildup * alpha)
        return

    # At T_SNAP: blinding molten mirror-silver flash + curved torque flip arc + sparks!
    dt = t - T_SNAP
    flash = math.exp(-max(0.0, dt) * 2.5)
    if flash > 0.06:
        glow_circle(gdraw, p_a[0], p_a[1], 115 * flash + 45, C_GOLD, 0.72 * flash * alpha)
        glow_anamorphic_flare(gdraw, p_a[0], p_a[1], 360 * flash, C_AMBER, 0.75 * flash * alpha)
        for dx, dy, ph, dist, rad in SNAP_SPARKS:
            su = clamp(dt * 1.9 + ph * 0.15)
            if su < 1.0:
                sx = p_a[0] + dx * dist * su * 1.6
                sy = p_a[1] + dy * dist * su * 1.6
                fa = (1.0 - su) * alpha
                draw.ellipse((sx - rad, sy - rad, sx + rad, sy + rad), fill=(255, 232, 180, int(245 * fa)))
                if rad > 3.2:
                    glow_circle(gdraw, sx, sy, rad * 3.0, C_AMBER, 0.28 * fa)

    # Curved golden-crimson torque arc illustrating the 90 deg vertical flip!
    a_arc = smoothstep(T_SNAP, T_SNAP + 0.35, t) * (1.0 - smoothstep(10.8, 11.6, t)) * alpha
    if a_arc > 0.01:
        draw_curved_torque_arc(draw, gdraw, p_a[0], p_a[1], 160, -10, -86, C_AMBER, a_arc * 0.92, width=5)

    # Tactical Crimson AI Lock-On Reticle on standing 90 deg tombstone (t >= 5.2s)
    if t >= 5.10:
        ar = smoothstep(5.10, 5.75, t) * alpha
        sonar = clamp((t - 5.25) / 0.95)
        draw_tactical_reticle(draw, gdraw, p_mid[0], p_mid[1], 92, C_CRIMSON, ar,
                              label="90° TOMBSTONE · OPEN", font=fonts["card_xs"], sonar_p=sonar, label_pos="above")

    # Heatsink drain pulse rings on the massive right GND plane (t >= 10.6s)
    if t >= 10.60:
        ag = smoothstep(10.60, 11.30, t) * alpha
        for k in range(3):
            u = (t * 0.95 + k * 0.33) % 1.0
            rx = 30 + 115 * u
            ry = 22 + 80 * u
            draw.ellipse((p_b[0] - rx + 70 * u, p_b[1] - ry + 15 * u,
                          p_b[0] + rx + 70 * u, p_b[1] + ry + 15 * u),
                         outline=(*C_COOL, int(200 * (1.0 - u) * ag)), width=2)
        draw_vector_arrow(draw, gdraw, (p_b[0] + 18, p_b[1] + 6), (p_gnd[0] + 30, p_gnd[1] + 18), C_CYAN, ag, width=5)


def draw_act2_thermal_torque_vfx(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw,
                                 fonts, mfn, t: float, alpha: float):
    """
    Act 2 PRO VFX (s02a top-down):
      - Pad A (thin trace) glowing molten 217 C with 225 uN wetting force vector
      - Pad B (direct GND pour) draining heat into massive copper plane (animated cool/amber conduction waves)
      - Laser dimension brackets for 0.15 mm trace vs Solid GND Heatsink
      - Unbalanced torque climax showing 225 uN vs 0 uN frozen paste!
    """
    if alpha <= 0.01:
        return
    p_a = mfn(X_PADA_CTR, Y_CENTER)
    p_a_out = mfn(X_PADA_OUT, Y_CENTER)
    p_b = mfn(X_PADB_CTR, Y_CENTER)
    p_body = mfn(X_BODY_CTR, Y_CENTER)

    # Subtle oven warmth across the board
    draw_reflow_heat_embers(draw, gdraw, t, alpha * 0.55, y_base=0.66, color=C_AMBER)

    # 1. Pad A melts first @ 217 C (t >= 25.2s): bright molten amber/white glow around Pad A
    a_melt = smoothstep(25.0, 26.8, t) * alpha
    if a_melt > 0.01:
        pulse = 0.72 + 0.28 * math.sin(t * 7.5)
        glow_circle(gdraw, p_a[0], p_a[1], 78, C_HEAT, 0.42 * pulse * a_melt)
        glow_circle(gdraw, p_a_out[0], p_a_out[1], 36, C_GOLD, 0.46 * pulse * a_melt)

        # Glowing 225 uN surface-tension pull arrow pulling Pad A's outer end cap!
        a_vec = smoothstep(27.6, 28.6, t) * alpha
        if a_vec > 0.01:
            osc = 6.0 * math.sin(t * 8.0)
            draw_vector_arrow(
                draw, gdraw,
                (p_a_out[0] - 8, p_a_out[1]),
                (p_a_out[0] - 132 - osc, p_a_out[1]),
                C_AMBER, a_vec, width=6, head_len=20.0, head_w=13.0,
            )
            lbl = "F_WET = 225 µN (38× WEIGHT)"
            tb = draw.textbbox((0, 0), lbl, font=fonts["card_xs"])
            lw = tb[2] - tb[0]
            lx = int(clamp(p_a_out[0] - lw - 24, 42, W - lw - 42))
            ly = int(p_a_out[1] - 92)
            draw.rounded_rectangle((lx - 8, ly - 5, lx + lw + 8, ly + 22), radius=6,
                                   fill=(18, 12, 8, int(238 * a_vec)), outline=(*C_AMBER, int(225 * a_vec)), width=1)
            draw.text((lx, ly), lbl, font=fonts["card_xs"], fill=(*C_AMBER, int(252 * a_vec)))

    # 2. Pad A thin trace bracket (33.5..55.5s)
    a_tr = smoothstep(33.5, 34.4, t) * alpha
    if a_tr > 0.01:
        t0 = mfn(0.14, Y_CENTER - 0.022)
        t1 = mfn(0.14, Y_CENTER + 0.022)
        draw.line([t0, t1], fill=(*C_GOLD, int(240 * a_tr)), width=2)
        draw.line([(t0[0] - 7, t0[1]), (t0[0] + 7, t0[1])], fill=(*C_GOLD, int(240 * a_tr)), width=2)
        draw.line([(t1[0] - 7, t1[1]), (t1[0] + 7, t1[1])], fill=(*C_GOLD, int(240 * a_tr)), width=2)
        lbl = "0.15 mm TRACE · 217°C"
        tb = draw.textbbox((0, 0), lbl, font=fonts["card_xs"])
        lw = tb[2] - tb[0]
        lx = int(t0[0] - lw * 0.35)
        lx = int(clamp(lx, 44, W - lw - 44))
        ly = int(t1[1] + 18)
        draw.rounded_rectangle((lx - 8, ly - 4, lx + lw + 8, ly + 22), radius=6,
                               fill=(14, 16, 22, int(235 * a_tr)), outline=(*C_GOLD, int(215 * a_tr)), width=1)
        draw.text((lx, ly), lbl, font=fonts["card_xs"], fill=(*C_GOLD, int(250 * a_tr)))

    # 3. Pad B Copper Heatsink Thermal Drain VFX (t >= 39.8s): heat wicking away into massive GND plane!
    a_hs = smoothstep(39.8, 41.2, t) * alpha
    if a_hs > 0.01:
        # Cool frozen tint over Pad B unmelted paste
        glow_circle(gdraw, p_b[0], p_b[1], 72, C_COOL, 0.34 * a_hs)
        # Animated concentric thermal-drain arcs expanding rightward into the solid copper plane!
        for k in range(4):
            u = (t * 0.85 + k * 0.25) % 1.0
            rad_x = 35 + 235 * u
            rad_y = 26 + 150 * u
            fa = (1.0 - u) * a_hs
            # Draw right-facing thermal drain wave curves
            pts = []
            for j in range(17):
                ang = math.radians(-68 + 136 * (j / 16.0))
                pts.append((p_b[0] + 16 + rad_x * math.cos(ang), p_b[1] + rad_y * math.sin(ang)))
            draw.line(pts, fill=(*C_COOL, int(205 * fa)), width=3)
            if k % 2 == 0:
                glow_line(gdraw, pts[4][0], pts[4][1], pts[12][0], pts[12][1], 16, C_CYAN, 0.22 * fa)

        # Three directional heat-drain arrows wicking heat out of Pad B into copper plane
        for ang_deg in (-32, 0, 32):
            ar = math.radians(ang_deg)
            u_arr = (t * 1.1 + abs(ang_deg) * 0.01) % 1.0
            d0 = 56 + 40 * u_arr
            d1 = d0 + 82
            draw_vector_arrow(
                draw, gdraw,
                (p_b[0] + d0 * math.cos(ar), p_b[1] + d0 * math.sin(ar)),
                (p_b[0] + d1 * math.cos(ar), p_b[1] + d1 * math.sin(ar)),
                C_CYAN, a_hs * (0.55 + 0.45 * math.sin(math.pi * u_arr)), width=4, head_len=14, head_w=9,
            )

        # Badge on Pad B showing 203 C frozen paste
        draw_tactical_reticle(draw, gdraw, p_b[0], p_b[1], 56, C_COOL, a_hs,
                              label="203°C FROZEN · 0 µN", font=fonts["card_xs"], label_pos="below")

    # 4. Unbalanced Torque Snap Climax (t >= 47.4s): Crimson rotational pivot arcs!
    a_tq = smoothstep(47.4, 48.6, t) * alpha
    if a_tq > 0.01:
        pulse = 0.65 + 0.35 * math.sin(t * 10.0)
        draw_curved_torque_arc(draw, gdraw, p_a[0], p_a[1], 130, -20, -115, C_CRIMSON, a_tq * pulse, width=6)
        draw_curved_torque_arc(draw, gdraw, p_a[0], p_a[1], 162, -18, -110, C_AMBER, a_tq * 0.55, width=3)
        dt = t - 50.20
        if 0.0 <= dt <= 0.85:
            p = 1.0 - dt / 0.85
            glow_anamorphic_flare(gdraw, p_body[0], p_body[1], 340 * p, C_CRIMSON, 0.68 * p * a_tq)


def draw_act3_asymmetry_vfx(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw,
                            fonts, mfn, t: float, alpha: float):
    """
    Act 3 PRO VFX (s03 side-elevation 38 deg drawbridge cross-section):
      - Glowing concave liquid meniscus pull vectors hugging the oversized left solder fillet
      - Tactical AI reticles on SMD mask overhang, oversized outer toe, and lifted open air gap
      - Rising reflow heat embers above the liquid mirror-silver fillet!
    """
    if alpha <= 0.01:
        return
    p_toe = mfn(*P_S03_TOE)
    p_piv = mfn(*P_S03_PIVOT)
    p_cap = mfn(*P_S03_LIFT_CAP)
    p_gap = mfn(*P_S03_AIR_GAP)
    p_smd = mfn(*P_S03_SMD_PAD)

    draw_reflow_heat_embers(draw, gdraw, t, alpha * 0.72, y_base=0.58, color=C_HEAT)

    # Molten specular glow & concave outer meniscus tension vectors pulling left cap down/outward!
    pulse = 0.72 + 0.28 * math.sin(t * 7.0)
    glow_circle(gdraw, p_toe[0], p_toe[1], 75, C_AMBER, 0.34 * pulse * alpha)
    draw_vector_arrow(draw, gdraw, (p_piv[0] - 24, p_piv[1] - 8), (p_toe[0] - 66, p_toe[1] + 24),
                      C_CRIMSON, alpha * 0.95, width=6, head_len=19, head_w=12)
    draw_curved_torque_arc(draw, gdraw, p_piv[0], p_piv[1] + 35, 195, -8, -54, C_AMBER, alpha * 0.88, width=5)

    # Tactical reticle on SMD right pad (t >= 59.0s)
    a_smd = smoothstep(59.0, 59.8, t) * alpha
    if a_smd > 0.01:
        draw_tactical_reticle(draw, gdraw, p_smd[0], p_smd[1], 48, C_COOL, a_smd,
                              label="SMD MASK OVERHANG", font=fonts["card_xs"],
                              sonar_p=clamp((t - 59.4) / 0.9), label_pos="below")

    # Tactical reticle on oversized left toe meniscus (t >= 64.5s)
    a_toe = smoothstep(64.5, 65.3, t) * alpha
    if a_toe > 0.01:
        draw_tactical_reticle(draw, gdraw, p_toe[0], p_toe[1], 52, C_AMBER, a_toe,
                              label="EXCESS OUTER PASTE", font=fonts["card_xs"],
                              sonar_p=clamp((t - 65.0) / 0.9), label_pos="below")

    # Crimson open-circuit air-gap pulsing reticle (t >= 69.8s)
    a_gap = smoothstep(69.8, 70.6, t) * alpha
    if a_gap > 0.01:
        # Dashed air-gap measurement line from lifted cap down to frozen paste
        draw.line([(p_cap[0], p_cap[1] + 18), (p_cap[0], p_smd[1] - 12)],
                  fill=(*C_CRIMSON, int(235 * a_gap)), width=3)
        draw_tactical_reticle(draw, gdraw, p_gap[0], p_gap[1], 44, C_CRIMSON, a_gap,
                              label="SILENT OPEN CIRCUIT", font=fonts["card_xs"],
                              sonar_p=clamp((t - 70.6) / 0.95), label_pos="above")
        dt = t - 70.60
        if 0.0 <= dt <= 0.75:
            p = 1.0 - dt / 0.75
            glow_anamorphic_flare(gdraw, p_gap[0], p_gap[1], 280 * p, C_CRIMSON, 0.58 * p * a_gap)


def draw_act4_laser_split_vfx(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw,
                              fonts, split_x: int, t: float, alpha: float):
    """Act 4 PRO VFX: Holographic Emerald Laser-Plasma Thermal Moat Cutter + Anamorphic Flare + 32 Sparks."""
    if alpha <= 0.01:
        return
    a = int(255 * alpha)
    y_top, y_bot = 602, 1318

    glow_line(gdraw, split_x, y_top, split_x, y_bot, 64, C_EMERALD, 0.78 * alpha)
    glow_line(gdraw, split_x, y_top, split_x, y_bot, 20, C_WHITE, 0.52 * alpha)
    glow_anamorphic_flare(gdraw, split_x, 960, 290, C_EMERALD, 0.62 * alpha)

    for ny, ph, dx_max, dy_max, rad in LASER_SPARKS:
        u = (t * 1.45 + ph) % 1.0
        sx = split_x - u * dx_max
        sy = ny * H + u * dy_max
        if 15 < sx < split_x - 2:
            fade = math.sin(math.pi * u) * alpha
            col = C_WHITE if u < 0.25 else (C_EMERALD if u < 0.70 else C_CYAN)
            draw.ellipse((sx - rad, sy - rad, sx + rad, sy + rad), fill=(*col, int(245 * fade)))
            if rad > 3.2:
                glow_circle(gdraw, sx, sy, rad * 3.4, C_EMERALD, 0.28 * fade)

    draw.line([(split_x, y_top), (split_x, y_bot)], fill=(*C_EMERALD, int(130 * alpha)), width=12)
    draw.line([(split_x, y_top), (split_x, y_bot)], fill=(*C_WHITE, a), width=3)

    # Top handle knob + BEFORE / AFTER pill labels with crisp vector triangles
    cy = 636
    draw.ellipse((split_x - 22, cy - 22, split_x + 22, cy + 22),
                 fill=(10, 22, 26, int(245 * alpha)), outline=(*C_EMERALD, a), width=2)
    glow_circle(gdraw, split_x, cy, 38, C_EMERALD, 0.42 * alpha)
    draw.polygon([(split_x - 10, cy), (split_x - 3, cy - 6), (split_x - 3, cy + 6)], fill=(*C_WHITE, a))
    draw.polygon([(split_x + 10, cy), (split_x + 3, cy - 6), (split_x + 3, cy + 6)], fill=(*C_WHITE, a))

    if split_x > 195:
        lbl_l = "THERMAL RELIEF"
        tb = draw.textbbox((0, 0), lbl_l, font=fonts["badge"])
        lw = tb[2] - tb[0]
        rx1 = split_x - 34
        rx0 = rx1 - lw - 24
        draw.rounded_rectangle((rx0, cy - 16, rx1, cy + 16), radius=8,
                               fill=(10, 44, 34, int(235 * alpha)), outline=(*C_EMERALD, a), width=1)
        draw.text((rx0 + 12, cy - 9), lbl_l, font=fonts["badge"], fill=(*C_EMERALD, a))
    if split_x < W - 195:
        lbl_r = "DIRECT GND"
        tb = draw.textbbox((0, 0), lbl_r, font=fonts["badge"])
        lw = tb[2] - tb[0]
        rx0 = split_x + 34
        rx1 = rx0 + lw + 24
        draw.rounded_rectangle((rx0, cy - 16, rx1, cy + 16), radius=8,
                               fill=(54, 14, 18, int(235 * alpha)), outline=(*C_CRIMSON, a), width=1)
        draw.text((rx0 + 12, cy - 9), lbl_r, font=fonts["badge"], fill=(*C_CRIMSON, a))


def draw_act4_symmetry_lockin_vfx(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw,
                                  fonts, mfn, t: float, alpha: float):
    """
    Act 4 Post-Sweep PRO VFX (s02b):
      - Emerald healing sonar wave radiating from carved thermal relief moat
      - Holographic Home-Plate (-20% inner notch) Stencil Aperture overlay (89.5..98.5s)
      - Balanced Symmetric Opposing Surface-Tension Force Vectors (225 uN <-> 225 uN -> NET TORQUE 0!)
    """
    if alpha <= 0.01:
        return
    p_a = mfn(X_PADA_CTR, Y_CENTER)
    p_a_out = mfn(X_PADA_OUT, Y_CENTER)
    p_b = mfn(X_PADB_CTR, Y_CENTER)
    p_b_out = mfn(X_PADB_OUT, Y_CENTER)
    p_body = mfn(X_BODY_CTR, Y_CENTER)
    p_neck = mfn(X_NECK_MID, Y_CENTER)

    # 1. Healing sonar wave right after laser finishes carving moat (87.2..89.5s)
    dt_lock = t - T_SLIDER_1
    if 0.0 <= dt_lock <= 1.8:
        u = dt_lock / 1.8
        sr = 36 + 240 * ease_in_out_cubic(u)
        fa = (1.0 - u) * alpha
        draw.ellipse((p_b[0] - sr, p_b[1] - sr, p_b[0] + sr, p_b[1] + sr),
                     outline=(*C_EMERALD, int(225 * fa)), width=3)
        glow_anamorphic_flare(gdraw, p_b[0], p_b[1], 320 * (1.0 - u), C_EMERALD, 0.58 * fa)

    # Subtle glowing emerald rim tracing the carved moat & narrow 0.15 mm neck
    glow_circle(gdraw, p_neck[0], p_neck[1], 34, C_EMERALD, 0.36 * alpha)

    # 2. Holographic Home-Plate (-20% inner notch) Stencil Aperture Preview (90.0..98.8s)
    a_hp = smoothstep(90.0, 90.8, t) * (1.0 - smoothstep(98.2, 99.0, t)) * alpha
    if a_hp > 0.01:
        # Left pad Home-Plate polygon (notched on inner right edge facing resistor center)
        lp = [
            mfn(0.328, 0.456), mfn(0.410, 0.456),
            mfn(0.386, 0.500),  # 20% inner home-plate V-notch!
            mfn(0.410, 0.544), mfn(0.328, 0.544),
        ]
        # Right pad Home-Plate polygon (notched on inner left edge facing resistor center)
        rp = [
            mfn(0.672, 0.456), mfn(0.590, 0.456),
            mfn(0.614, 0.500),  # 20% inner home-plate V-notch!
            mfn(0.590, 0.544), mfn(0.672, 0.544),
        ]
        for poly in (lp, rp):
            draw.polygon(poly, fill=(84, 226, 255, int(44 * a_hp)), outline=(*C_CYAN, int(235 * a_hp)))
            for i in range(len(poly)):
                q0, q1 = poly[i], poly[(i + 1) % len(poly)]
                glow_line(gdraw, q0[0], q0[1], q1[0], q1[1], 10, C_CYAN, 0.34 * a_hp)
        lbl = "HOME-PLATE STENCIL (-20% INNER NOTCH)"
        tb = draw.textbbox((0, 0), lbl, font=fonts["card_xs"])
        lw = tb[2] - tb[0]
        cx = int(p_body[0] - lw * 0.5)
        cy = int(mfn(0.50, 0.408)[1])
        draw.rounded_rectangle((cx - 10, cy - 5, cx + lw + 10, cy + 22), radius=6,
                               fill=(8, 20, 30, int(236 * a_hp)), outline=(*C_CYAN, int(220 * a_hp)), width=1)
        draw.text((cx, cy), lbl, font=fonts["card_xs"], fill=(*C_CYAN, int(250 * a_hp)))

    # 3. Balanced Opposing 225 uN <-> 225 uN Self-Centering Force Vectors (t >= 98.0s!)
    a_bal = smoothstep(97.6, 98.8, t) * alpha
    if a_bal > 0.01:
        pulse = 0.72 + 0.28 * math.sin(t * 6.0)
        osc = 5.0 * math.sin(t * 6.0)
        glow_circle(gdraw, p_a[0], p_a[1], 68, C_EMERALD, 0.34 * pulse * a_bal)
        glow_circle(gdraw, p_b[0], p_b[1], 68, C_EMERALD, 0.34 * pulse * a_bal)

        # Left 225 uN vector pulling left
        draw_vector_arrow(draw, gdraw, (p_a_out[0] - 8, p_a_out[1]), (p_a_out[0] - 122 - osc, p_a_out[1]),
                          C_EMERALD, a_bal, width=6, head_len=19, head_w=12)
        # Equal Right 225 uN vector pulling right
        draw_vector_arrow(draw, gdraw, (p_b_out[0] + 8, p_b_out[1]), (p_b_out[0] + 122 + osc, p_b_out[1]),
                          C_EMERALD, a_bal, width=6, head_len=19, head_w=12)

        # Symmetric badge pill cleanly above center of resistor
        lbl = "225 µN  =  225 µN  ·  NET TORQUE = 0"
        tb = draw.textbbox((0, 0), lbl, font=fonts["card_xs"])
        lw = tb[2] - tb[0]
        cx = int(p_body[0] - lw * 0.5)
        cy = int(mfn(0.50, 0.402)[1])
        draw.rounded_rectangle((cx - 12, cy - 6, cx + lw + 12, cy + 23), radius=7,
                               fill=(8, 32, 24, int(240 * a_bal)), outline=(*C_EMERALD, int(235 * a_bal)), width=1)
        draw.text((cx, cy), lbl, font=fonts["card_xs"], fill=(*C_EMERALD, int(252 * a_bal)))
        glow_line(gdraw, cx, cy + 8, cx + lw, cy + 8, 16, C_EMERALD, 0.25 * a_bal)


# ---------------------------------------------------------------------------
# RMS-SYNCED PILL SUBTITLES (VERBATIM TO voice-00 CLIPS)
# ---------------------------------------------------------------------------
SUBTITLES = [
    # Shot 0 (0.00..15.30s)
    (0.05,  3.10, [("Why does a tiny ", C_WHITE), ("0402 chip resistor", C_GOLD), ("\nflip straight up ", C_WHITE), ("90° inside reflow?", C_CRIMSON)]),
    (3.15,  6.20, [("Standing upright on one pad like a\n", C_WHITE), ("miniature tombstone.", C_AMBER)]),
    (6.35,  8.50, [("It is ", C_WHITE), ("not a pick-and-place error.", C_CYAN)]),
    (8.90, 14.80, [("Your solid ground plane just turned\none solder pad into a ", C_WHITE), ("copper heat sink.", C_CRIMSON)]),

    # Shot 1 (15.30..55.70s)
    (15.30, 17.65, [("Here is the ", C_WHITE), ("exact reflow physics.", C_GOLD)]),
    (17.75, 24.40, [("An 0402 resistor weighs just ", C_WHITE), ("0.6 mg", C_CYAN), ("\n— only ", C_WHITE), ("6 µN of gravity.", C_CYAN)]),
    (24.75, 33.65, [("When SAC305 melts at ", C_WHITE), ("217°C", C_AMBER), (", surface tension\npulls one cap with ", C_WHITE), ("225 µN — 38× its weight.", C_CRIMSON)]),
    (33.80, 40.30, [("Pad A connects to a ", C_WHITE), ("thin 0.15 mm trace,", C_GOLD), ("\nso it heats rapidly and ", C_WHITE), ("melts first.", C_HEAT)]),
    (40.65, 47.20, [("Pad B is buried in ", C_WHITE), ("solid copper GND,", C_CYAN), ("\nlagging ", C_WHITE), ("14°C colder at 203°C.", C_COOL)]),
    (47.50, 55.20, [("With ", C_WHITE), ("0 µN pull on the frozen side,", C_COOL), ("\nunbalanced torque flips it ", C_WHITE), ("90° in milliseconds.", C_CRIMSON)]),

    # Shot 2 (55.70..74.70s)
    (55.70, 58.65, [("And thermal asymmetry is ", C_WHITE), ("not the only trap.", C_AMBER)]),
    (59.00, 65.10, [("Mixing an ", C_WHITE), ("SMD ground pad", C_COOL), (" with an ", C_WHITE), ("NSMD signal pad", C_GOLD), ("\ncreates uneven copper wetting areas.", C_WHITE)]),
    (65.45, 70.10, [("Add ", C_WHITE), ("oversized outer paste deposits", C_AMBER), ("\nor a steep reflow ramp rate —", C_WHITE)]),
    (70.45, 74.20, [("and the outer fillet lifts the chip into\na ", C_WHITE), ("silent open circuit.", C_CRIMSON)]),

    # Shot 3 (74.70..112.80s)
    (74.70, 77.90, [("The production fix restores\n", C_WHITE), ("perfect thermal symmetry.", C_EMERALD)]),
    (79.00, 87.50, [("Carve a ", C_WHITE), ("thermal relief moat", C_EMERALD), (" around Pad B with\na ", C_WHITE), ("0.15 mm neck", C_GOLD), (" matching the signal trace.", C_WHITE)]),
    (88.05, 93.40, [("Keep both pads ", C_WHITE), ("identical NSMD footprints", C_CYAN), ("\nper ", C_WHITE), ("IPC-7351C.", C_GOLD)]),
    (93.55, 97.35, [("Cut a ", C_WHITE), ("-20% Home-Plate stencil notch", C_CYAN), ("\nand hold a ", C_WHITE), ("60-90s soak near 165°C.", C_GOLD)]),
    (97.50, 106.00, [("Now both pads cross ", C_WHITE), ("217°C within 2°C", C_EMERALD), ("\nfor simultaneous SAC305 liquidus.", C_WHITE)]),
    (106.25, 112.30, [("Equal ", C_WHITE), ("225 µN forces cancel out,", C_EMERALD), ("\nself-centering the resistor ", C_WHITE), ("dead flat.", C_EMERALD)]),

    # Shot 4 (112.80..127.00s)
    (112.80, 116.25, [("Match your copper, relieve your planes,\nand ", C_WHITE), ("soak before liquidus.", C_GOLD)]),
    (116.45, 119.75, [("Equal heat means ", C_WHITE), ("equal torque", C_EMERALD), ("\n— and ", C_WHITE), ("zero tombstones.", C_EMERALD)]),
    (120.10, 123.60, [("Follow ", C_WHITE), ("SMT Insider", C_GOLD), (" for real hardware physics.", C_WHITE)]),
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
        radius=16, fill=(6, 10, 16, int(208 * alpha)),
        outline=(54, 72, 98, int(92 * alpha)), width=1,
    )
    cy = by
    for ln, lw in zip(lines, lws):
        x = cx - lw // 2
        for p, col in ln:
            tb = draw.textbbox((0, 0), p, font=font)
            pw = tb[2] - tb[0]
            if col != C_WHITE:
                glow_line(gdraw, x + 4, cy + 20, x + pw - 4, cy + 20, 24, col, 0.20 * alpha)
            draw.text((x, cy), p, font=font, fill=(*col, int(252 * alpha)))
            x += pw
        cy += 44


def draw_design_rule_card(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, fonts, t: float):
    p_in = smoothstep(112.95, 113.75, t)
    p_out = 1.0 - smoothstep(121.00, 121.65, t)
    a_card = p_in * p_out
    if a_card <= 0.01:
        return
    y_off = int(round((1.0 - ease_out_back(p_in)) * 32))
    x0, y0, x1, y1 = 56, 174 + y_off, 1024, 686 + y_off

    draw.rounded_rectangle(
        (x0, y0, x1, y1), radius=20,
        fill=(8, 13, 21, int(244 * a_card)),
        outline=(*C_GOLD, int(175 * a_card)), width=2,
    )
    glow_line(gdraw, x0 + 30, y0, x1 - 30, y0, 20, C_GOLD, 0.30 * a_card)

    # Diagonal glass-sheen specular sweeps across rule card
    for ts in (114.2, 119.2):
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

    draw.rectangle((x0 + 26, y0 + 26, x0 + 32, y0 + 128), fill=(*C_GOLD, int(250 * a_card)))
    draw.text((x0 + 50, y0 + 26), "DESIGN RULE · 0402 / 0201 ANTI-TOMBSTONE (IPC-7351C)", font=fonts["rule_k"], fill=(*C_GOLD, int(242 * a_card)))
    draw.text((x0 + 50, y0 + 60), "Equal Heat = Equal Wetting Torque", font=fonts["rule_h"], fill=(*C_WHITE, int(252 * a_card)))

    bullets = [
        (114.00, "Thermal relief moat + 0.15 mm neck matching signal trace"),
        (115.60, "Identical NSMD copper pads on both ends (never mix SMD)"),
        (117.20, "-20% Home-Plate inner stencil notch (IPC-7525B)"),
        (118.80, "60-90 s reflow soak @ 150-180°C -> dT < 2°C @ 217°C"),
    ]
    by = y0 + 144
    for bt, btxt in bullets:
        pb = smoothstep(bt, bt + 0.40, t)
        ab = pb * a_card
        if ab > 0.01:
            bx_s = int(round((1.0 - ease_out_back(pb)) * -22))
            draw.ellipse((x0 + 50 + bx_s, by + 9, x0 + 60 + bx_s, by + 19), fill=(*C_EMERALD, int(250 * ab)))
            glow_circle(gdraw, x0 + 55 + bx_s, by + 14, 22, C_EMERALD, 0.42 * ab)
            draw.text((x0 + 76 + bx_s, by), btxt, font=fonts["rule_b"], fill=(*C_TEXT, int(250 * ab)))
        by += 52

    am = smoothstep(118.40, 119.05, t) * a_card
    if am > 0.01:
        my = y0 + 382
        draw.line([(x0 + 34, my - 16), (x1 - 34, my - 16)], fill=(46, 58, 78, int(195 * am)), width=1)
        draw.text((x0 + 40, my), "DIRECT GND: dT 14°C / 90°", font=fonts["rule_m"], fill=(*C_CRIMSON, int(248 * am)))
        draw.text((x0 + 392, my), "RELIEVED: dT <2°C / 0° FLAT", font=fonts["rule_m"], fill=(*C_EMERALD, int(248 * am)))
        draw.rounded_rectangle((x1 - 180, my - 7, x1 - 34, my + 32), radius=8,
                               fill=(14, 58, 42, int(240 * am)), outline=(*C_EMERALD, int(230 * am)), width=1)
        draw.text((x1 - 162, my), "IPC PASS", font=fonts["rule_m"], fill=(*C_EMERALD, int(252 * am)))
        glow_circle(gdraw, x1 - 107, my + 12, 50, C_EMERALD, 0.34 * am)
        draw.text((x0 + 40, my + 48), "SAC305 (217°C) · F_WET = 225 µN (38× 0402 WEIGHT) · IPC-7351C & IPC-7525B",
                  font=fonts["card_s"], fill=(*C_MUTED, int(218 * am)))


def draw_centered_outro(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, fonts, t: float):
    a = smoothstep(T_OUTRO_0, T_OUTRO_0 + 0.65, t)
    if a <= 0.01:
        return
    draw.rectangle((0, 0, W, H), fill=(6, 10, 16, int(176 * a)))
    cx, cy = W // 2, H // 2 - 40
    r = 34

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
    sub = "SMT REFLOW & DFM PHYSICS"
    stb = draw.textbbox((0, 0), sub, font=fonts["outro_s"])
    sw = stb[2] - stb[0]
    draw.rounded_rectangle((cx - sw // 2 - 22, cy + 28, cx + sw // 2 + 22, cy + 72), radius=10,
                           fill=(10, 16, 26, int(228 * a)), outline=(*C_GOLD, int(185 * a)), width=1)
    draw.text((cx - sw // 2, cy + 38), sub, font=fonts["outro_s"], fill=(*C_GOLD, int(248 * a)))


# ---------------------------------------------------------------------------
# MASTER FRAME RENDERER (Cinema-Interactive v5.5 PRO VFX)
# ---------------------------------------------------------------------------
def render_frame(fi: int, scenes: dict, fonts: dict, vig: np.ndarray) -> np.ndarray:
    t = fi / FPS
    shx, shy, pz, ca_px = compute_camera_shake(t)

    if t < SHOTS[0][1]:
        u = clamp(t / SHOTS[0][1])
        z = 1.0 + 0.042 * u + pz
        px, py = -0.005 * u + shx, 0.004 * u + shy
        a_arr, mfn = kb_crop(scenes["s01a"], z, px, py)
        if t >= T_SNAP:
            b_arr, _ = kb_crop(scenes["s01b"], z, px, py)
            p_st = smoothstep(T_SNAP, T_SNAP + 0.10, t)
            base = np.clip(a_arr.astype(np.float32) * (1.0 - p_st) + b_arr.astype(np.float32) * p_st, 0, 255).astype(np.uint8)
        else:
            base = a_arr
        sx = 0
        act_tint = C_AMBER

    elif t < SHOTS[1][1]:
        u = clamp((t - SHOTS[1][0]) / (SHOTS[1][1] - SHOTS[1][0]))
        z = 1.0 + 0.024 * u + pz
        base, mfn = kb_crop(scenes["s02a"], z, shx, shy)
        sx = 0
        act_tint = C_HEAT

    elif t < SHOTS[2][1]:
        u = clamp((t - SHOTS[2][0]) / (SHOTS[2][1] - SHOTS[2][0]))
        z = 1.0 + 0.032 * u + pz
        base, mfn = kb_crop(scenes["s03"], z, shx, shy)
        sx = 0
        act_tint = C_CRIMSON

    elif t < SHOTS[3][1]:
        u = clamp((t - SHOTS[3][0]) / (SHOTS[3][1] - SHOTS[3][0]))
        z = 1.0 + 0.024 * u + pz
        if t < T_SLIDER_0:
            base, mfn = kb_crop(scenes["s02a"], z, shx, shy)
            sx = 0
        elif t < T_SLIDER_1:
            a_old, mfn = kb_crop(scenes["s02a"], z, shx, shy)
            a_new, _ = kb_crop(scenes["s02b"], z, shx, shy)
            p_sl = ease_in_out_cubic((t - T_SLIDER_0) / (T_SLIDER_1 - T_SLIDER_0))
            sx = int(round(W * p_sl))
            base = a_old.copy()
            if sx > 0:
                base[:, :sx] = a_new[:, :sx]
        else:
            base, mfn = kb_crop(scenes["s02b"], z, shx, shy)
            sx = W
        act_tint = C_EMERALD

    else:
        u = clamp((t - SHOTS[4][0]) / (SHOTS[4][1] - SHOTS[4][0]))
        z = 1.0 + 0.038 * u + pz
        base, mfn = kb_crop(scenes["s04"], z, -0.005 * u + shx, 0.005 * u + shy)
        sx = 0
        act_tint = C_GOLD

    if ca_px > 0:
        base = apply_chromatic_aberration(base, ca_px)

    base = np.clip(base.astype(np.float32) * vig, 0, 255).astype(np.uint8)

    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay, "RGBA")
    glow_im = Image.new("RGB", (GW, GH), (0, 0, 0))
    gdraw = ImageDraw.Draw(glow_im, "RGB")

    draw_ambient_bokeh(draw, gdraw, t, act_tint)
    a_brand = 1.0 - smoothstep(T_OUTRO_0 - 0.1, T_OUTRO_0 + 0.4, t)
    draw_progress_bar(draw, gdraw, t, alpha=a_brand)
    draw_brand_corner(draw, gdraw, fonts, t, alpha=a_brand)

    # ---------------- SHOT 0: REFLOW HOOK -> 90 DEG TOMBSTONE SNAP ----------------
    if t < SHOTS[0][1]:
        a0 = smoothstep(0.35, 0.95, t) * (1.0 - smoothstep(14.75, 15.25, t))

        if 0.6 <= t <= 3.7:
            su = (t - 0.6) / 3.1
            sp = mfn(0.28 + 0.44 * su, 0.50)
            glow_anamorphic_flare(gdraw, sp[0], sp[1], 190, C_GOLD, 0.42 * math.sin(math.pi * su))

        draw_act1_tombstone_snap_vfx(draw, gdraw, fonts, mfn, t, a0)

        draw_callout(
            draw, gdraw, fonts,
            anchor=mfn(*P_S01_PADA), box_pos=(60, 210),
            title="0402 RESISTOR (0.6 mg)",
            sub="THIN TRACE PAD vs SOLID GND PLANE",
            accent=C_GOLD, alpha=a0 * (1.0 - smoothstep(4.2, 4.9, t)),
        )
        if t >= T_SNAP + 0.30:
            a_st = smoothstep(T_SNAP + 0.30, T_SNAP + 0.95, t) * a0
            draw_callout(
                draw, gdraw, fonts,
                anchor=mfn(*P_S01_TOMB_TOP), box_pos=(60, 210),
                title="90° TOMBSTONE DEFECT",
                sub="LEFT PAD MELTED FIRST · 225 µN SNAP",
                accent=C_CRIMSON, alpha=a_st,
            )
        if t >= 10.40:
            a_hs = smoothstep(10.40, 11.10, t) * a0
            draw_callout(
                draw, gdraw, fonts,
                anchor=mfn(*P_S01_GND), box_pos=(1016, 1340),
                title="SOLID GND = HEAT SINK",
                sub="WICKS HEAT AWAY · FROZEN PASTE",
                accent=C_CYAN, alpha=a_hs, align="right",
            )

    # ---------------- SHOT 1: THERMAL ASYMMETRY & 225 uN WETTING TORQUE ----------------
    elif t < SHOTS[1][1]:
        a1 = smoothstep(15.50, 16.10, t) * (1.0 - smoothstep(55.15, 55.65, t))

        p_lag = smoothstep(22.0, 41.0, t)
        dt_now = 4.0 + 10.0 * p_lag
        tq_now = 225.0 * smoothstep(26.5, 48.0, t)

        draw_reflow_thermal_hud(
            draw, gdraw, fonts,
            mode_title="DIRECT GND",
            dt_lag=dt_now, torque_unbal=tq_now, soak_blend=0.0,
            status_ok=False, t=t, alpha=smoothstep(16.0, 16.8, t) * a1,
        )

        draw_act2_thermal_torque_vfx(draw, gdraw, fonts, mfn, t, a1)

        draw_callout(
            draw, gdraw, fonts,
            anchor=mfn(X_PADA_CTR, 0.455), box_pos=(56, 256),
            title="PAD A: 217°C LIQUIDUS",
            sub="THIN TRACE · MELTS 2.5s FIRST",
            accent=C_AMBER, alpha=smoothstep(33.2, 34.0, t) * a1,
        )
        draw_callout(
            draw, gdraw, fonts,
            anchor=mfn(X_HEATSINK, Y_CENTER + 0.095), box_pos=(1020, 1345),
            title="PAD B: 203°C HEATSINK",
            sub="DIRECT 1oz COPPER · dT = 14°C LAG",
            accent=C_COOL, alpha=smoothstep(40.5, 41.4, t) * a1, align="right",
        )

    # ---------------- SHOT 2: PAD & PASTE ASYMMETRY (38 DEG DRAWBRIDGE CROSS-SECTION) ----------------
    elif t < SHOTS[2][1]:
        a2 = smoothstep(55.90, 56.50, t) * (1.0 - smoothstep(74.15, 74.65, t))

        draw_reflow_thermal_hud(
            draw, gdraw, fonts,
            mode_title="PAD ASYMMETRY",
            dt_lag=12.5, torque_unbal=225.0, soak_blend=0.0,
            status_ok=False, t=t, alpha=a2,
        )
        draw_act3_asymmetry_vfx(draw, gdraw, fonts, mfn, t, a2)

        draw_callout(
            draw, gdraw, fonts,
            anchor=mfn(0.130, 0.565), box_pos=(56, 256),
            title="NSMD vs SMD MISMATCH",
            sub="UNEVEN COPPER WETTING AREAS",
            accent=C_AMBER, alpha=smoothstep(58.6, 59.4, t) * a2,
        )
        draw_callout(
            draw, gdraw, fonts,
            anchor=mfn(0.245, 0.560), box_pos=(56, 1345),
            title="OUTER FILLET LIFT TORQUE",
            sub="EXCESS PASTE + STEEP RAMP -> OPEN",
            accent=C_CRIMSON, alpha=smoothstep(66.0, 66.8, t) * a2,
        )

    # ---------------- SHOT 3: EMERALD LASER-PLASMA THERMAL RELIEF SPLIT-SCANNER ----------------
    elif t < SHOTS[3][1]:
        a3 = smoothstep(74.90, 75.50, t) * (1.0 - smoothstep(112.25, 112.75, t))
        p_sl = ease_in_out_cubic(clamp((t - T_SLIDER_0) / (T_SLIDER_1 - T_SLIDER_0)))
        p_soak = smoothstep(93.0, 97.0, t)

        # Thermal moat collapses dT from 14.0 C -> 2.3 C as laser finishes, then soak tightens to 1.5 C!
        dt_now = 14.0 - 11.7 * p_sl - 0.8 * p_soak
        tq_now = 225.0 * (1.0 - p_sl)
        is_pass = (dt_now <= 2.5)

        draw_reflow_thermal_hud(
            draw, gdraw, fonts,
            mode_title="THERMAL RELIEF" if p_sl > 0.55 else "DIRECT GND",
            dt_lag=dt_now, torque_unbal=tq_now, soak_blend=clamp(p_sl * 0.45 + p_soak * 0.55),
            status_ok=is_pass, t=t, alpha=a3,
        )

        if T_SLIDER_0 <= t <= T_SLIDER_1:
            a_bar = smoothstep(T_SLIDER_0, T_SLIDER_0 + 0.25, t) * (1.0 - smoothstep(T_SLIDER_1 - 0.25, T_SLIDER_1, t))
            draw_act4_laser_split_vfx(draw, gdraw, fonts, sx, t, a_bar)

        if t > T_SLIDER_1 - 0.35:
            a_ok = smoothstep(T_SLIDER_1 - 0.35, T_SLIDER_1 + 0.45, t) * a3
            draw_act4_symmetry_lockin_vfx(draw, gdraw, fonts, mfn, t, a_ok)

            draw_callout(
                draw, gdraw, fonts,
                anchor=mfn(0.328, 0.458), box_pos=(56, 256),
                title="IDENTICAL NSMD PADS",
                sub="IPC-7351C SYMMETRIC COPPER AREA",
                accent=C_CYAN, alpha=smoothstep(88.2, 89.0, t) * a_ok,
            )
            draw_callout(
                draw, gdraw, fonts,
                anchor=mfn(X_NECK_MID, 0.548), box_pos=(1020, 1345),
                title="THERMAL RELIEF MOAT",
                sub="0.15 mm NECK MATCHES SIGNAL TRACE",
                accent=C_EMERALD, alpha=a_ok, align="right",
            )
            draw_callout(
                draw, gdraw, fonts,
                anchor=mfn(X_BODY_CTR, 0.532), box_pos=(56, 1345),
                title="SIMULTANEOUS 217°C",
                sub="dT < 2°C · 0° SELF-CENTERED FLAT",
                accent=C_EMERALD, alpha=smoothstep(98.2, 99.1, t) * a_ok,
            )

    # ---------------- SHOT 4: GLASS-SHEEN IPC-7351C RULE CARD & GOLDEN ANAMORPHIC OUTRO ----------------
    else:
        draw_design_rule_card(draw, gdraw, fonts, t)
        draw_centered_outro(draw, gdraw, fonts, t)

    draw_transition_flare(gdraw, t)
    draw_subtitle(draw, gdraw, fonts, t)

    # Multi-scale 1/4-res Additive Optical Bloom composite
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
        "s01a": fit_frame(SCENES_DIR / "s01a_reflow_flat.png"),
        "s01b": fit_frame(SCENES_DIR / "s01b_tombstone_90deg.png"),
        "s02a": fit_frame(SCENES_DIR / "s02a_topdown_bad.png"),
        "s02b": fit_frame(SCENES_DIR / "s02b_topdown_good.png"),
        "s03":  fit_frame(SCENES_DIR / "s03_cross_section_tilt.png"),
        "s04":  fit_frame(SCENES_DIR / "s04_hero_flat_array.png"),
    }


def run_preview():
    out_dir = Path("/tmp/tomb_vfx_preview")
    out_dir.mkdir(parents=True, exist_ok=True)
    scenes = load_all_scenes()
    fonts = load_fonts()
    vig = make_vignette_mask()

    key_frames = [
        ("01_s01a_flat",        2.20),
        ("02_s01b_snap",        4.25),
        ("03_s01b_heatsink",   12.00),
        ("04_s02a_wetting",    35.50),
        ("05_s02a_heatsink",   44.50),
        ("06_s02a_torque",     50.45),
        ("07_s03_drawbridge",  71.20),
        ("08_s02_laser_mid",   83.60),
        ("09_s02b_homeplate",  94.20),
        ("10_s02b_balanced",  107.50),
        ("11_act5_rule_card", 119.60),
        ("12_outro_sonar",    124.20),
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
    sp = out_dir / "sheet_12_tomb_vfx.jpg"
    sheet.save(sp, quality=92)
    print(f"Saved {sp}")


def run_production():
    t0 = time.time()
    print(f"[1/3] Mastering PRO Cinema Sound Design + voice-00 (-14.0 LUFS, {DURATION:.2f}s)...")
    master_wav = build_audio_master()

    print(f"[2/3] Loading Midnight-Blue Tombstoning scenes & streaming {N_FRAMES} PRO VFX frames...")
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
