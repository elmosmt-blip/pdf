#!/usr/bin/env python3
"""
SMTInsider Reel #14 — Copper Roughness & Skin Effect (Std ED vs RTF vs HVLP-4 @ 28 GHz)
========================================================================================
Cinema-Interactive v5.6 PRO VFX Standard:
  - 100% REAL SMOOTH DUAL-SCENE OPTICAL TRANSITIONS (0.84 s / 25 overlapping frames per cut):
      * 23.00 s: dolly_dive  (dives from masked 112G SerDes lane down into 1000x Std ED copper teeth)
      * 68.25 s: pull_glide  (glides from SEM copper teeth onto 3-Foil STD ED / RTF / HVLP-4 comparison)
      * 96.80 s: focus_zoom  (racks focus into Interactive DFM Fab-Spec Workbench & HVLP-4 Laser Polish)
      * 139.25 s: tilt_bloom (tilts with warm gold optical bloom onto hero 112G AI/PCIe server PCB)
    Zero hard cuts; persistent top brand, progress bar & captions composited AFTER optical blending.
  - 100% Authentic Midnight-Blue Masked PCBs + 1000x Real Woven FR-4 Metallographs
    (0.000 px alignment between cu_s2_sem_std_ed.png and cu_s4_sem_hvlp4.png).
  - EXACT HURAY (2010) SNOWBALL ROUGHNESS + SKIN DEPTH PHYSICS (matching ext_loss_roughness.js):
      * 10-inch 50-ohm Stripline on Megtron-6 (Er=3.4, tanD=0.0022, W=5.0 mil, 0.5 oz, 50 C)
      * @ 28 GHz: Skin depth delta = 0.42 um
      * STD ED (Rq=1.80 um): K_Huray = 3.98x -> 4.45 dB/in -> 44.5 dB (94% Copper Loss · EYE CLOSED)
      * RTF    (Rq=1.10 um): K_Huray = 2.61x -> 3.01 dB/in -> 30.1 dB (91% Copper Loss · FAIL)
      * HVLP-4 (Rq=0.12 um): K_Huray = 1.02x -> 1.33 dB/in -> 13.3 dB (+31.2 dB SAVED · EYE OPEN!)
  - Real contour-hugging skin-current streamlines extracted pixel-for-pixel from photographed copper teeth!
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
# CONFIGURATION & TIMELINE (locked to verified voice-00 durations: 150.89 s)
# -----------------------------------------------------------------------------
ROOT = Path("/home/user/pdf/demos/reel_copper_roughness")
SCENES_DIR = ROOT / "scenes"
AUDIO_DIR = ROOT / "audio"
BUILD_DIR = ROOT / "build"
BUILD_DIR.mkdir(parents=True, exist_ok=True)
OUT_MP4 = ROOT / "SMTInsider_Copper_Roughness_HVLP4_9x16.mp4"
FFMPEG = "/tmp/c2v-bin/ffmpeg"

W, H = 1080, 1920
FPS = 30
SR = 48000
DURATION = 157.50
N_FRAMES = int(round(DURATION * FPS))

# Audio clip placements (exact durations: 22.49, 44.42, 27.70, 41.60, 14.68 s)
VO_CLIPS = [
    (0.10,   AUDIO_DIR / "vo_01_hook.wav"),
    (23.40,  AUDIO_DIR / "vo_02_physics.wav"),
    (68.65,  AUDIO_DIR / "vo_03_trap.wav"),
    (97.20,  AUDIO_DIR / "vo_04_fix.wav"),
    (139.65, AUDIO_DIR / "vo_05_rule.wav"),
]

# Act cut timestamps + 0.84 s real dual-scene optical transitions (25 frames each)
SHOTS = [
    (0.00,   23.00),   # Shot 0: Act 1 — Oblique 112G SerDes Lane (-44.5 dB attenuation & closed eye)
    (23.00,  68.25),   # Shot 1: Act 2 — 1000x Std ED SEM Teeth + Live Skin Depth & Huray Streamlines
    (68.25,  96.80),   # Shot 2: Act 3 — 3-Foil Comparison (STD ED / RTF / HVLP-4) & 94% Copper Loss Trap
    (96.80,  139.25),  # Shot 3: Act 4 — DFM Fab-Spec Workbench + 0.000px Emerald Laser STD ED -> HVLP-4
    (139.25, 157.50),  # Shot 4: Act 5 — Hero 112G Server PCB + Design Rule Card + Golden Sonar Outro
]
TRANS_HALF = 0.42
TRANS_SPECS = [
    (23.00,  0, 1, "dolly_dive"),
    (68.25,  1, 2, "pull_glide"),
    (96.80,  2, 3, "focus_zoom"),
    (139.25, 3, 4, "tilt_bloom"),
]
T_OUTRO_0 = 153.70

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
C_VIOLET  = (176, 118, 255)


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
# EXACT HURAY (2010) SNOWBALL & SKIN DEPTH MODEL (1:1 with ext_loss_roughness.js)
# -----------------------------------------------------------------------------
C_LIGHT = 299792458.0
MU0 = 4.0e-7 * math.pi
RHO_CU_50C = 1.724e-8 * (1.0 + 0.00393 * 30.0)  # Operating T = 50 C
NP_TO_DB = 8.685889638
IN_TO_M = 0.0254
MIL_TO_M = 25.4e-6

FOIL_PRESETS = {
    "std_ed": ("STD ED", 1.80, 0.75, 3.40),
    "rtf":    ("RTF",    1.10, 0.55, 2.20),
    "hvlp2":  ("HVLP-2", 0.26, 0.16, 0.55),
    "hvlp4":  ("HVLP-4", 0.12, 0.08, 0.24),
}


def huray_loss_metrics(freq_ghz: float, foil_key: str = "std_ed", tan_d: float = 0.0022, length_in: float = 10.0):
    """
    Exact 50-ohm Stripline (W=5.0 mil, 0.5 oz Cu, Er=3.4 Megtron-6 class):
    Returns (delta_um, k_huray, a_cond_db_in, a_diel_db_in, a_tot_db_in, loss_total_db, cu_share_pct, rq_um).
    """
    f_ghz = max(0.2, freq_ghz)
    f_hz = f_ghz * 1e9
    delta_m = math.sqrt(RHO_CU_50C / (math.pi * f_hz * MU0))
    delta_um = delta_m * 1e6

    w_m = 5.0 * MIL_TO_M
    t_m = 0.7 * MIL_TO_M
    z0 = 50.0
    r_sheet = math.sqrt(math.pi * f_hz * MU0 * RHO_CU_50C)
    perim = 2.0 * w_m + 1.5 * t_m
    r_ac = (r_sheet / perim) * 2.0 * 1.45
    a_sm_in = (r_ac / (2.0 * z0)) * NP_TO_DB * IN_TO_M
    a_diel_in = (math.pi * f_hz * math.sqrt(3.4) / C_LIGHT) * tan_d * NP_TO_DB * IN_TO_M

    _, rq_um, a_um, sr = FOIL_PRESETS[foil_key]
    da = delta_um / a_um
    k_huray = 1.0 + (1.5 * sr) / (1.0 + da + 0.5 * da * da)
    a_cond_in = a_sm_in * k_huray
    a_tot_in = a_cond_in + a_diel_in
    loss_db = a_tot_in * length_in
    cu_share = 100.0 * (a_cond_in / max(1e-6, a_tot_in))
    return delta_um, k_huray, a_cond_in, a_diel_in, a_tot_in, loss_db, cu_share, rq_um


def huray_interp(freq_ghz: float, u_smooth: float, tan_d: float = 0.0022, length_in: float = 10.0):
    """Smoothly interpolate physical Huray parameters from STD ED (u=0) -> HVLP-4 (u=1)."""
    u = clamp(u_smooth, 0.0, 1.0)
    f_ghz = max(0.2, freq_ghz)
    f_hz = f_ghz * 1e9
    delta_m = math.sqrt(RHO_CU_50C / (math.pi * f_hz * MU0))
    delta_um = delta_m * 1e6

    w_m = 5.0 * MIL_TO_M
    t_m = 0.7 * MIL_TO_M
    r_sheet = math.sqrt(math.pi * f_hz * MU0 * RHO_CU_50C)
    perim = 2.0 * w_m + 1.5 * t_m
    r_ac = (r_sheet / perim) * 2.0 * 1.45
    a_sm_in = (r_ac / 100.0) * NP_TO_DB * IN_TO_M
    a_diel_in = (math.pi * f_hz * math.sqrt(3.4) / C_LIGHT) * tan_d * NP_TO_DB * IN_TO_M

    rq_um = 1.80 * (1.0 - u) + 0.12 * u
    a_um = 0.75 * (1.0 - u) + 0.08 * u
    sr = 3.40 * (1.0 - u) + 0.24 * u
    da = delta_um / a_um
    k_huray = 1.0 + (1.5 * sr) / (1.0 + da + 0.5 * da * da)
    a_cond_in = a_sm_in * k_huray
    a_tot_in = a_cond_in + a_diel_in
    loss_db = a_tot_in * length_in
    cu_share = 100.0 * (a_cond_in / max(1e-6, a_tot_in))
    return delta_um, k_huray, a_cond_in, a_diel_in, a_tot_in, loss_db, cu_share, rq_um


# -----------------------------------------------------------------------------
# FONTS, SCENE LOADER & EXACT COPPER-TOOTH CONTOUR EXTRACTOR
# -----------------------------------------------------------------------------
def load_fonts():
    return {
        "brand":   ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 34),
        "tag":     ImageFont.truetype("/tmp/ttf/JetBrainsMono-Medium.ttf", 19),
        "hud_t":   ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 22),
        "hud_lbl": ImageFont.truetype("/tmp/ttf/JetBrainsMono-Medium.ttf", 17),
        "hud_val": ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 31),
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


def extract_copper_tooth_contour(s2_img: Image.Image) -> np.ndarray:
    """Extract exact sub-pixel bottom jagged copper-to-resin profile y_rough(x) from cu_s2_sem_std_ed.png."""
    arr = np.asarray(s2_img)
    cu = (arr[:, :, 0] > 135) & ((arr[:, :, 0].astype(np.int32) - arr[:, :, 2].astype(np.int32)) > 45)
    y_bot = np.full(W, 1002.0, dtype=np.float32)
    for x in range(W):
        ys = np.where(cu[860:1120, x])[0] + 860
        if len(ys):
            y_bot[x] = float(ys[-1])
    # Gentle 5-tap smoothing so streamlines glide realistically along every photographed tooth
    k = np.array([0.1, 0.2, 0.4, 0.2, 0.1], dtype=np.float32)
    y_sm = np.convolve(np.pad(y_bot, 2, mode="edge"), k, mode="valid")
    return y_sm.astype(np.float32)


def load_all_scenes():
    s2 = load_cover(SCENES_DIR / "cu_s2_sem_std_ed.png")
    return {
        "s1_serdes": load_cover(SCENES_DIR / "cu_s1_oblique_serdes.png"),
        "s2_std":    s2,
        "s3_3foil":  load_cover(SCENES_DIR / "cu_s3_3foil_compare.png"),
        "s4_hvlp4":  load_cover(SCENES_DIR / "cu_s4_sem_hvlp4.png"),
        "s5_hero":   load_cover(SCENES_DIR / "cu_s5_hero_112g_pcb.png"),
        "y_rough":   extract_copper_tooth_contour(s2),
    }


def make_vignette_mask() -> np.ndarray:
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - W * 0.5) / (W * 0.56)
    ny = (yy - H * 0.50) / (H * 0.54)
    r2 = nx * nx + ny * ny
    vig = np.clip(1.0 - 0.30 * np.maximum(0.0, r2 - 0.38), 0.56, 1.0)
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
# AUDIO MASTERING (voice-00 + dark 28 GHz synth bed + zero-NaN optical SFX)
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


def _synth_optical_whoosh(dur: float = 0.88, f0: float = 155.0, f1: float = 1120.0) -> np.ndarray:
    n = int(dur * SR)
    tt = np.linspace(0.0, dur, n, dtype=np.float32)
    u = tt / dur
    env = np.maximum(0.0, np.sin(np.pi * u)) ** 1.6
    rng = np.random.default_rng(int(f0 * 23 + f1))
    noise = rng.standard_normal(n).astype(np.float32)
    k = np.ones(19, dtype=np.float32) / 19.0
    sm = np.convolve(np.convolve(noise, k, mode="same"), k, mode="same")
    ph = 2.0 * np.pi * np.cumsum(f0 + (f1 - f0) * (u ** 1.3)) / SR
    tone = 0.30 * np.sin(ph) + 0.14 * np.sin(0.5 * ph)
    return (0.65 * sm + tone) * env


def _synth_sub_impact(dur: float = 0.55, f_hi: float = 112.0, f_lo: float = 36.0) -> np.ndarray:
    n = int(dur * SR)
    tt = np.linspace(0.0, dur, n, dtype=np.float32)
    f = f_lo + (f_hi - f_lo) * np.exp(-tt * 10.5)
    ph = 2.0 * np.pi * np.cumsum(f) / SR
    env = np.minimum(1.0, tt / 0.008) * np.exp(-tt * 5.2)
    return (np.sin(ph) + 0.25 * np.sin(2.0 * ph)) * env


def _synth_rf_sweep_ping(dur: float = 0.30, freq: float = 920.0) -> np.ndarray:
    n = int(dur * SR)
    tt = np.linspace(0.0, dur, n, dtype=np.float32)
    env = np.minimum(1.0, tt / 0.005) * np.exp(-tt * 13.0)
    return (0.6 * np.sin(2.0 * np.pi * freq * tt) + 0.4 * np.sin(2.0 * np.pi * (freq * 1.5) * tt)) * env


def _synth_laser_sweep(dur: float = 2.4) -> np.ndarray:
    n = int(dur * SR)
    tt = np.linspace(0.0, dur, n, dtype=np.float32)
    u = tt / dur
    env = np.maximum(0.0, np.sin(np.pi * u)) ** 0.75
    f = 360.0 + 1040.0 * (u ** 1.25)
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
    return (0.65 * np.sin(2.0 * np.pi * 1420.0 * tt) + 0.35 * np.sin(2.0 * np.pi * 2840.0 * tt)) * env


def build_audio_master() -> Path:
    n_tot = int(round(DURATION * SR))
    vo = np.zeros(n_tot, dtype=np.float32)
    for t0, path in VO_CLIPS:
        _mix_in(vo, _read_wav_mono_f32(path), t0, 1.0)

    tt = np.arange(n_tot, dtype=np.float32) / SR
    bed = np.zeros(n_tot, dtype=np.float32)
    for f, a, fm in [(58.27, 0.30, 0.08), (116.54, 0.24, 0.11), (174.61, 0.17, 0.14), (233.08, 0.12, 0.19), (293.66, 0.08, 0.22)]:
        lfo = 0.72 + 0.28 * np.sin(2.0 * np.pi * fm * tt + f * 0.04)
        bed += a * lfo * np.sin(2.0 * np.pi * f * tt)
    bed *= np.minimum(1.0, tt / 1.5) * np.clip((DURATION - tt) / 2.2, 0.0, 1.0)

    hop = 480
    rms_ds = np.sqrt(np.maximum(1e-8, np.convolve(vo * vo, np.ones(hop * 8, dtype=np.float32) / (hop * 8), mode="same")))
    duck = 1.0 - 0.48 * np.clip(rms_ds / 0.045, 0.0, 1.0)
    bed_ducked = bed * duck * 0.072

    sfx = np.zeros(n_tot, dtype=np.float32)
    # Act 1 eye collapse impact
    _mix_in(sfx, _synth_rf_sweep_ping(0.28, 780.0), 7.40, 0.13)
    _mix_in(sfx, _synth_sub_impact(0.55, 118.0, 38.0), 11.20, 0.20)
    # Optical transition 1 (dolly_dive @ 23.00 s)
    _mix_in(sfx, _synth_optical_whoosh(0.92, 140.0, 1180.0), 22.58, 0.18)
    # Act 2 skin squeeze & Huray 4x beat
    _mix_in(sfx, _synth_sub_impact(0.50, 96.0, 34.0), 42.00, 0.15)
    _mix_in(sfx, _synth_rf_sweep_ping(0.28, 1080.0), 56.50, 0.13)
    # Optical transition 2 (pull_glide @ 68.25 s)
    _mix_in(sfx, _synth_optical_whoosh(0.92, 920.0, 210.0), 67.82, 0.18)
    # Act 3 94% copper-loss reveal
    _mix_in(sfx, _synth_sub_impact(0.52, 110.0, 38.0), 82.00, 0.17)
    # Optical transition 3 (focus_zoom @ 96.80 s)
    _mix_in(sfx, _synth_optical_whoosh(0.92, 180.0, 1060.0), 96.38, 0.18)
    # Act 4 DFM UI clicks + HVLP-4 Emerald Laser Polish (105.0 .. 107.6 s) + eye-open lock chord!
    _mix_in(sfx, _synth_ui_tick(), 101.00, 0.18)
    _mix_in(sfx, _synth_ui_tick(), 103.20, 0.18)
    _mix_in(sfx, _synth_laser_sweep(2.60), 105.00, 0.17)
    _mix_in(sfx, _synth_lock_chord(2.30), 108.40, 0.18)
    _mix_in(sfx, _synth_lock_chord(2.00), 125.00, 0.14)
    # Optical transition 4 (tilt_bloom @ 139.25 s)
    _mix_in(sfx, _synth_optical_whoosh(0.95, 220.0, 880.0), 138.82, 0.17)
    # Act 5 rule card bullet ticks + golden outro swell
    for bt in (141.00, 142.60, 144.20, 145.80):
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
# QUARTER-RES OPTICAL BLOOM & DRAWING PRIMITIVES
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


def apply_chroma_aberration(img: Image.Image, shift_px: int) -> Image.Image:
    if shift_px <= 0:
        return img
    arr = np.asarray(img)
    out = arr.copy()
    out[:, shift_px:, 0] = arr[:, :-shift_px, 0]
    out[:, :-shift_px, 2] = arr[:, shift_px:, 2]
    return Image.fromarray(out)


# -----------------------------------------------------------------------------
# LIVE CONTOUR-HUGGING SKIN-DEPTH & HURAY SNOWBALL STREAMLINE SIMULATOR
# -----------------------------------------------------------------------------
def draw_skin_current_sem(
    draw: ImageDraw.ImageDraw,
    gdraw: ImageDraw.ImageDraw,
    y_rough: np.ndarray,
    freq_ghz: float,
    t: float,
    zoom: float,
    dx: float,
    dy: float,
    is_hvlp4: bool = False,
    intensity: float = 1.0,
    x_clip_min: float = 0.0,
    x_clip_max: float = 1080.0,
):
    """
    Draws real-time RF skin-effect current streamlines & moving electron packets directly
    inside the photographed copper foil (y_top ~ 703, y_bot = y_rough(x) for Std ED, y_flat = 992 for HVLP-4):
      - Low freq (1 GHz, delta = 2.1 um): thick cyan current fills bulk copper -> ignores teeth!
      - High freq (28 GHz, delta = 0.42 um): razor-thin skin ribbon pressed strictly against
        bottom resin interface! On Std ED, electrons physically climb EVERY photographed jagged
        copper tooth with glowing crimson Huray eddy-loss hotspots; on HVLP-4, they fly straight
        down a mirror-smooth emerald highway!
    """
    if intensity <= 0.01 or x_clip_max <= x_clip_min + 4:
        return

    # Physical skin depth delta_um (2.1 um @ 1 GHz -> 0.42 um @ 28 GHz)
    delta_um = math.sqrt(RHO_CU_50C / (math.pi * max(0.5, freq_ghz) * 1e9 * MU0)) * 1e6
    # Map physical skin depth onto copper thickness (bulk Cu ~ 290 px; 2.1um -> 155 px, 0.42um -> 24 px!)
    skin_px = clamp((delta_um / 2.20) * 160.0, 20.0, 185.0)
    hf_squeeze = clamp((2.0 - delta_um) / 1.55, 0.0, 1.0)  # 0 @ 1 GHz -> 1 @ 28 GHz

    # Streamline color: cyan at low freq, crimson when squeezed into rough teeth, emerald on smooth HVLP-4!
    if is_hvlp4:
        col = C_EMERALD
    elif hf_squeeze < 0.35:
        col = C_CYAN
    elif hf_squeeze < 0.72:
        col = C_AMBER
    else:
        col = C_CRIMSON

    # Sample horizontal coordinates inside clip window
    x0 = max(6, int(math.ceil(x_clip_min)))
    x1 = min(W - 6, int(math.floor(x_clip_max)))
    xs = np.arange(x0, x1 + 1, 8, dtype=np.int32)
    if len(xs) < 2:
        return

    # Compute exact interface profile y_int(x) for each x
    if is_hvlp4:
        y_int = 992.0 + 0.8 * np.sin(xs * 0.13)
    else:
        y_int = y_rough[xs]

    # Translucent skin-depth glowing band right inside bottom of copper foil!
    band_top = [pt_cam(float(x), float(yi - skin_px), zoom, dx, dy) for x, yi in zip(xs, y_int)]
    band_bot = [pt_cam(float(x), float(yi - 1.0), zoom, dx, dy) for x, yi in zip(xs, y_int)]
    poly = band_top + band_bot[::-1]
    if len(poly) >= 6:
        draw.polygon(poly, fill=(*col, int((44 + 28 * hf_squeeze) * intensity)))

    # 5 current streamlines inside the skin-depth ribbon (hugging teeth proportionally to proximity to bottom!)
    n_streams = 5
    for si in range(n_streams):
        frac = (si + 0.5) / n_streams  # 0.1 (right against teeth) .. 0.9 (upper edge of skin ribbon)
        # Deeper streamlines feel 100% of tooth contour; upper ones at low freq flatten toward bulk!
        rough_follow = 1.0 if is_hvlp4 else clamp((1.0 - frac * 0.65) + 0.60 * hf_squeeze, 0.25, 1.0)
        y_mean = 995.0
        spts = []
        for x, yi in zip(xs, y_int):
            y_eff_bot = y_mean * (1.0 - rough_follow) + yi * rough_follow
            sy_w = max(716.0, y_eff_bot - frac * skin_px - 3.0)
            spts.append(pt_cam(float(x), float(sy_w), zoom, dx, dy))
        if len(spts) >= 2:
            al = int((145 + 85 * (1.0 - frac)) * intensity)
            w_ln = 3 if si <= 1 else 2
            draw.line(spts, fill=(*col, al), width=w_ln)
            if si <= 2:
                glow_polyline(gdraw, spts, col, width=(7.0 if si == 0 else 4.5), strength=(0.40 if si == 0 else 0.24) * intensity)

            # Moving electron current packets gliding along each streamline!
            # Rough foil slows/scatters electrons visually while smooth HVLP-4 flies fast & laminar!
            spd = 0.56 if is_hvlp4 else (0.48 - 0.20 * hf_squeeze)
            for pk in range(4):
                u_p = (t * spd + pk * 0.25 + si * 0.07) % 1.0
                idx_f = u_p * (len(spts) - 1)
                i0 = int(idx_f)
                i1 = min(len(spts) - 1, i0 + 1)
                fr = idx_f - i0
                ex = spts[i0][0] * (1.0 - fr) + spts[i1][0] * fr
                ey = spts[i0][1] * (1.0 - fr) + spts[i1][1] * fr
                r_dot = 4.2 if si <= 1 else 3.2
                draw.ellipse((ex - r_dot, ey - r_dot, ex + r_dot, ey + r_dot), fill=(*C_WHITE, int(245 * intensity)))
                glow_circle(gdraw, ex, ey, 18 if si <= 1 else 12, col, 0.52 * intensity)

    # Huray Snowball eddy-current heat hotspots glowing crimson inside the deepest jagged teeth at high freq!
    if (not is_hvlp4) and hf_squeeze > 0.30:
        # Find local maxima (deepest downward copper teeth) in y_rough
        for tx in range(max(40, x0 + 12), min(W - 40, x1 - 12), 26):
            val = y_rough[tx]
            if val > 1018.0 and val >= y_rough[tx - 10] and val >= y_rough[tx + 10]:
                hp = 0.60 + 0.40 * math.sin(t * 7.5 + tx * 0.05)
                sp = pt_cam(float(tx), float(val - 8.0), zoom, dx, dy)
                # Huray snowball micro-sphere ring + crimson heat glow
                sr = 10.0 + 4.0 * hf_squeeze
                draw.ellipse((sp[0] - sr, sp[1] - sr, sp[0] + sr, sp[1] + sr),
                             outline=(*C_GOLD, int(195 * hf_squeeze * intensity)), width=2)
                glow_circle(gdraw, sp[0], sp[1], 36, C_CRIMSON, 0.58 * hf_squeeze * hp * intensity)


# -----------------------------------------------------------------------------
# DUAL-PANEL HUD: S21(f) INSERTION LOSS + LIVE 112G PAM4 / PCIe EYE DIAGRAM!
# -----------------------------------------------------------------------------
# Precomputed deterministic seeds & static S21 curves for fast, bit-identical rendering
_EYE_SEEDS = []
for _tr_i in range(14):
    _r = np.random.default_rng(700 + _tr_i * 17)
    _EYE_SEEDS.append((
        1.0 if (_tr_i % 2 == 0) else -1.0,
        1.0 if ((_tr_i // 2) % 2 == 0) else -1.0,
        1.0 if ((_tr_i // 4) % 2 == 0) else -1.0,
        float(_r.uniform(-1.0, 1.0)),
        float(_r.uniform(0.0, 6.28)),
    ))

_BOKEH_SEEDS = []
_rb = np.random.default_rng(1404)
for _ in range(18):
    _BOKEH_SEEDS.append((
        float(_rb.uniform(40, W - 40)),
        float(_rb.uniform(80, H - 120)),
        float(_rb.uniform(-7, 7)),
        float(_rb.uniform(-11, -3)),
        float(_rb.uniform(3.0, 9.0)),
    ))

_S21_FREQS = [0.8 + (i / 59.0) * 31.2 for i in range(60)]
_S21_STD_LOSS = [huray_interp(fg, 0.0)[5] for fg in _S21_FREQS]
_S21_RTF_LOSS = [huray_loss_metrics(fg, "rtf")[5] for fg in _S21_FREQS]
_S21_HV4_LOSS = [huray_interp(fg, 1.0)[5] for fg in _S21_FREQS]


def draw_serdes_loss_hud(
    draw: ImageDraw.ImageDraw,
    gdraw: ImageDraw.ImageDraw,
    fonts,
    freq_ghz: float,
    u_smooth: float,
    title: str,
    t: float,
    alpha: float = 1.0,
    tan_d: float = 0.0022,
    show_all_foils: bool = False,
):
    if alpha <= 0.01:
        return
    delta_um, k_h, a_c, a_d, a_tot, loss_db, cu_pct, rq_um = huray_interp(freq_ghz, u_smooth, tan_d=tan_d)
    ok = loss_db <= 24.0
    col = C_EMERALD if ok else (C_AMBER if loss_db <= 32.0 else C_CRIMSON)

    x0, y0, x1, y1 = 468, 118, 1036, 474
    draw.rounded_rectangle((x0, y0, x1, y1), radius=14,
                           fill=(*C_PANEL, int(236 * alpha)), outline=(*col, int(205 * alpha)), width=2)
    glow_line(gdraw, (x0 + 24, y0), (x1 - 24, y0), col, width=8, strength=0.22 * alpha)

    draw.text((x0 + 18, y0 + 12), f"VNA S21 · {title}", font=fonts["hud_lbl"], fill=(*C_GOLD, int(240 * alpha)))
    st_txt = "OPEN" if ok else "CLOSED"
    st_bg = (14, 60, 42, int(238 * alpha)) if ok else (78, 18, 28, int(238 * alpha))
    draw.rounded_rectangle((x1 - 104, y0 + 8, x1 - 14, y0 + 34), radius=6, fill=st_bg, outline=(*col, int(230 * alpha)), width=1)
    sw_t = draw.textlength(st_txt, font=fonts["card_xs"])
    draw.text((x1 - 59 - sw_t * 0.5, y0 + 12), st_txt, font=fonts["card_xs"], fill=(*col, int(252 * alpha)))

    # UPPER PLOT: S21(f) 10-inch Channel Loss (0 .. -50 dB across 1 .. 32 GHz)
    px0, py0, px1, py1 = x0 + 18, y0 + 44, x1 - 18, y0 + 168
    pw, ph = px1 - px0, py1 - py0
    draw.rounded_rectangle((px0, py0, px1, py1), radius=8, fill=(6, 10, 18, int(232 * alpha)), outline=(34, 46, 66, int(190 * alpha)), width=1)

    y_top_p = py0 + 22
    y_bot_p = py1 - 24
    y_span = y_bot_p - y_top_p

    # -28 dB PCIe/112G Channel Budget Threshold Line
    y_lim = y_top_p + (28.0 / 50.0) * y_span
    draw.line([(px0 + 4, y_lim), (px1 - 4, y_lim)], fill=(*C_AMBER, int(130 * alpha)), width=1)
    draw.text((px0 + 8, y_lim - 16), "-28dB BUDGET", font=fonts["card_xs"], fill=(*C_AMBER, int(195 * alpha)))

    # 28 GHz vertical Nyquist marker
    x_28 = px0 + (28.0 / 32.0) * pw
    draw.line([(x_28, py0 + 6), (x_28, py1 - 6)], fill=(*C_MUTED, int(110 * alpha)), width=1)

    def _plot_curve_vals(losses, c_col, w_ln=2, glow_s=0.18):
        pts = [
            (px0 + (fg / 32.0) * pw, y_top_p + clamp(ldb / 50.0, 0.0, 1.0) * y_span)
            for fg, ldb in zip(_S21_FREQS, losses)
        ]
        draw.line(pts, fill=(*c_col, int(215 * alpha)), width=w_ln)
        if glow_s > 0:
            glow_polyline(gdraw, pts, c_col, width=4.5, strength=glow_s * alpha)

    if show_all_foils:
        _plot_curve_vals(_S21_STD_LOSS, C_CRIMSON, 2, 0.16)
        _plot_curve_vals(_S21_RTF_LOSS, C_AMBER, 2, 0.0)
        _plot_curve_vals(_S21_HV4_LOSS, C_EMERALD, 2, 0.22)
    else:
        _plot_curve_vals(_S21_HV4_LOSS, C_EMERALD, 1, 0.08)
        if u_smooth <= 0.001:
            _plot_curve_vals(_S21_STD_LOSS, col, 2, 0.26)
        elif u_smooth >= 0.999:
            _plot_curve_vals(_S21_HV4_LOSS, col, 2, 0.26)
        else:
            _plot_curve_vals([huray_interp(fg, u_smooth, tan_d=tan_d)[5] for fg in _S21_FREQS], col, 2, 0.26)

    # Current operating frequency dot
    dot_x = px0 + clamp(freq_ghz / 32.0, 0.03, 0.96) * pw
    dot_y = y_top_p + clamp(loss_db / 50.0, 0.0, 1.0) * y_span
    draw.ellipse((dot_x - 6, dot_y - 6, dot_x + 6, dot_y + 6), fill=(*C_WHITE, int(252 * alpha)), outline=(*col, int(252 * alpha)), width=2)
    glow_circle(gdraw, dot_x, dot_y, 26, col, 0.55 * alpha)

    draw.text((px0 + 8, py0 + 5), "S21 (10 in) · 0 dB", font=fonts["card_xs"], fill=(*C_MUTED, int(215 * alpha)))
    rl = "28 GHz NYQUIST"
    rw = draw.textlength(rl, font=fonts["card_xs"])
    draw.text((px1 - rw - 8, py1 - 19), rl, font=fonts["card_xs"], fill=(*C_CYAN, int(215 * alpha)))
    draw.text((px0 + 8, py1 - 19), "-50 dB", font=fonts["card_xs"], fill=(*C_MUTED, int(195 * alpha)))

    # LOWER PLOT: LIVE ANIMATED 28 GHz HIGH-SPEED EYE DIAGRAM (driven directly by loss_db!)
    sx0, sy0, sx1, sy1 = x0 + 18, y0 + 180, x1 - 18, y0 + 288
    sw, sh = sx1 - sx0, sy1 - sy0
    draw.rounded_rectangle((sx0, sy0, sx1, sy1), radius=8, fill=(6, 10, 18, int(232 * alpha)), outline=(34, 46, 66, int(190 * alpha)), width=1)
    ymid = sy0 + sh * 0.57
    draw.line([(sx0 + 4, ymid), (sx1 - 4, ymid)], fill=(34, 46, 66, int(145 * alpha)), width=1)

    # Eye opening factor: 1.0 @ <=14 dB -> 0.0 (completely slammed shut!) @ >=40 dB!
    eye_open = clamp((40.0 - loss_db) / 26.0, 0.0, 1.0)
    eye_pct = int(round(eye_open * 78.0))
    amp_v = (0.14 + 0.64 * eye_open) * (sh * 0.34)
    isi_jit = (1.0 - eye_open) * 0.24
    isi_amp = (1.0 - eye_open) * (sh * 0.28)

    # Draw 14 live PRBS eye trajectories smoothly evolving with time!
    for tr_i, (s0, s1, s2, j_raw, n_ph) in enumerate(_EYE_SEEDS):
        jit = j_raw * isi_jit
        epts = []
        for k in range(36):
            u = k / 35.0
            ex = sx0 + 6 + u * (sw - 12)
            u_j = u + jit * math.sin(u * 6.283185 + t * 2.5 + tr_i)
            t1 = smoothstep(0.06, 0.32, u_j)
            t2 = smoothstep(0.68, 0.94, u_j)
            val = s0 * (1.0 - t1) + s1 * (t1 * (1.0 - t2)) + s2 * t2
            isi_pull = (1.0 - eye_open) * (-0.82 * val + 0.45 * math.sin(u * 19.0 + t * 7.0 + n_ph))
            vy = ymid - (val + isi_pull * 0.55) * amp_v + isi_amp * 0.38 * math.sin(u * 31.0 + t * 9.0 + n_ph)
            vy = clamp(vy, sy0 + 24, sy1 - 5)
            epts.append((ex, vy))
        al_e = int((95 + 75 * eye_open) * alpha)
        draw.line(epts, fill=(*col, al_e), width=2)
        if tr_i < 4:
            glow_polyline(gdraw, epts, col, width=4.0, strength=0.16 * alpha)

    # Center Eye Mask Diamond when eye opens!
    if eye_open > 0.35:
        ex_c = (sx0 + sx1) * 0.5
        dx_m = sw * 0.14 * eye_open
        dy_m = sh * 0.19 * eye_open
        draw.polygon([(ex_c - dx_m, ymid), (ex_c, ymid - dy_m), (ex_c + dx_m, ymid), (ex_c, ymid + dy_m)],
                     outline=(*C_WHITE, int(190 * eye_open * alpha)))

    draw.text((sx0 + 8, sy0 + 5), f"28 GHz EYE DIAGRAM · OPENING {eye_pct:2d}% · SKIN {delta_um:.2f} µm",
              font=fonts["card_xs"], fill=(*col, int(238 * alpha)))

    # BOTTOM 3 KPI METRICS
    my = y0 + 297
    draw.text((x0 + 18, my), "10-IN LOSS", font=fonts["card_xs"], fill=(*C_MUTED, int(215 * alpha)))
    draw.text((x0 + 18, my + 18), f"-{loss_db:4.1f} dB", font=fonts["hud_val"], fill=(*col, int(252 * alpha)))

    draw.text((x0 + 206, my), "HURAY K_R", font=fonts["card_xs"], fill=(*C_MUTED, int(215 * alpha)))
    draw.text((x0 + 206, my + 18), f"{k_h:4.2f}×", font=fonts["hud_val"], fill=(*col, int(252 * alpha)))

    draw.text((x0 + 374, my), "SKIN DEPTH", font=fonts["card_xs"], fill=(*C_MUTED, int(215 * alpha)))
    scol = C_EMERALD if rq_um < delta_um else C_CRIMSON
    draw.text((x0 + 374, my + 18), f"{delta_um:4.2f} µm", font=fonts["hud_val"], fill=(*scol, int(252 * alpha)))


# -----------------------------------------------------------------------------
# SHARED UI COMPONENTS
# -----------------------------------------------------------------------------
def draw_layer_switcher(draw, gdraw, fonts, tabs, active_idx, alpha=1.0):
    if alpha <= 0.01:
        return
    x, y = 44, 124
    for i, (label, col) in enumerate(tabs):
        tw = int(draw.textlength(label, font=fonts["card_xs"])) + 26
        act = (i == active_idx)
        bg = (16, 26, 40, int(235 * alpha)) if act else (9, 14, 24, int(185 * alpha))
        bd = (*col, int(242 * alpha)) if act else (52, 66, 88, int(160 * alpha))
        tc = (*col, int(252 * alpha)) if act else (*C_MUTED, int(195 * alpha))
        draw.rounded_rectangle((x, y, x + tw, y + 32), radius=7, fill=bg, outline=bd, width=(2 if act else 1))
        draw.text((x + 13, y + 7), label, font=fonts["card_xs"], fill=tc)
        if act:
            glow_line(gdraw, (x + 8, y + 16), (x + tw - 8, y + 16), col, width=10, strength=0.22 * alpha)
        x += tw + 10


def draw_callout(draw, gdraw, fonts, anchor, box_xy, title, sub, col, alpha=1.0):
    if alpha <= 0.01:
        return
    sc = ease_out_back(clamp(alpha * 1.15, 0.0, 1.0))
    ax, ay = anchor
    bx, by = box_xy
    bw = max(int(draw.textlength(title, font=fonts["card_t"])), int(draw.textlength(sub, font=fonts["card_s"]))) + 34
    bw = max(250, min(420, bw))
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


def draw_sim_scrubber(draw, gdraw, fonts, label, progress, freq_ghz, loss_db, k_h, col, alpha=1.0):
    if alpha <= 0.01:
        return
    x0, y0, x1, y1 = 52, 1412, 1028, 1484
    draw.rounded_rectangle((x0, y0, x1, y1), radius=11,
                           fill=(*C_PANEL, int(232 * alpha)), outline=(*col, int(185 * alpha)), width=1)
    px, py = x0 + 20, y0 + 14
    draw.polygon([(px, py), (px, py + 14), (px + 12, py + 7)], fill=(*col, int(245 * alpha)))
    draw.text((x0 + 40, y0 + 12), f"{label}  f = {freq_ghz:4.1f} GHz", font=fonts["card_xs"], fill=(*C_WHITE, int(238 * alpha)))
    draw.text((x0 + 412, y0 + 12), f"S21: -{loss_db:4.1f} dB", font=fonts["card_xs"], fill=(*col, int(245 * alpha)))
    draw.text((x0 + 628, y0 + 12), f"HURAY K: {k_h:4.2f}×", font=fonts["card_xs"], fill=(*C_GOLD, int(235 * alpha)))
    draw.text((x0 + 835, y0 + 12), "10-IN · 50 OHM", font=fonts["card_xs"], fill=(*C_MUTED, int(220 * alpha)))

    bx0, by, bx1 = x0 + 20, y0 + 52, x1 - 20
    draw.rounded_rectangle((bx0, by - 4, bx1, by + 4), radius=4, fill=(28, 38, 56, int(235 * alpha)))
    kx = bx0 + clamp(progress, 0.0, 1.0) * (bx1 - bx0)
    draw.rounded_rectangle((bx0, by - 4, max(bx0 + 6, kx), by + 4), radius=4, fill=(*col, int(242 * alpha)))
    draw.ellipse((kx - 8, by - 8, kx + 8, by + 8), fill=(*C_WHITE, int(252 * alpha)), outline=(*col, int(252 * alpha)), width=2)
    glow_circle(gdraw, kx, by, 26, col, 0.50 * alpha)


def draw_dfm_workbench(draw, gdraw, fonts, is_hvlp: bool, sim_ok: bool, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    x0, y0, x1, y1 = 44, 174, 444, 474
    col = C_EMERALD if sim_ok else C_CYAN
    draw.rounded_rectangle((x0, y0, x1, y1), radius=13,
                           fill=(*C_PANEL, int(236 * alpha)), outline=(*col, int(205 * alpha)), width=2)
    draw.text((x0 + 16, y0 + 12), "FAB NOTES · COPPER FOIL SPEC", font=fonts["card_xs"], fill=(*C_GOLD, int(240 * alpha)))

    rows = [
        ("FOIL GRADE",     "HVLP-4 (IPC-4562)" if is_hvlp else "STD ED (DEFAULT)", is_hvlp),
        ("ROUGHNESS Rq",   "0.12 µm (MIRROR)"  if is_hvlp else "1.80 µm (JAGGED)", is_hvlp),
        ("HURAY K @ 28G",  "1.02× (LAMINAR)"   if is_hvlp else "3.98× (SCATTER)",  is_hvlp),
        ("RESIN / Df",     "MEGTRON-6 (0.002)" , True),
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
    bfill = (14, 62, 44, int(240 * alpha)) if sim_ok else (22, 34, 54, int(232 * alpha))
    bcol = C_EMERALD if sim_ok else C_CYAN
    draw.rounded_rectangle((x0 + 14, by0, x1 - 14, by1), radius=8, fill=bfill, outline=(*bcol, int(235 * alpha)), width=1)
    btxt = "HURAY RE-SIM · PASS (+31.2 dB)" if sim_ok else "APPLY HVLP-4 FOIL SPEC"
    bw = int(draw.textlength(btxt, font=fonts["card_xs"]))
    draw.text(((x0 + x1 - bw) * 0.5, by0 + 10), btxt, font=fonts["card_xs"], fill=(*bcol, int(252 * alpha)))
    if sim_ok:
        glow_line(gdraw, (x0 + 40, (by0 + by1) * 0.5), (x1 - 40, (by0 + by1) * 0.5), C_EMERALD, width=16, strength=0.30 * alpha)


def draw_bokeh(draw, gdraw, t: float, col):
    for bx0, by0, vx, vy, r in _BOKEH_SEEDS:
        bx = (bx0 + vx * t) % W
        by = (by0 + vy * t) % H
        if 610 < by < 1320:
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
    draw.text((88, 86), "HIGH-SPEED SI · HVLP-4 COPPER", font=fonts["tag"], fill=(*C_GOLD, 232))


# -----------------------------------------------------------------------------
# SUBTITLES (100% synced to voice-00 clips!)
# -----------------------------------------------------------------------------
SUBTITLES = [
    # Act 1 (0.10 .. 22.59 s)
    (0.15,   7.20, [("You paid a fortune for ", C_WHITE), ("ultra-low-loss Megtron\n", C_GOLD), ("to route a 10-inch ", C_WHITE), ("112G SerDes channel.", C_CYAN)]),
    (7.35,  15.20, [("Yet at 28 GHz, ", C_WHITE), ("44 dB of signal vanishes\n", C_CRIMSON), ("— slamming your ", C_WHITE), ("eye diagram completely shut.", C_CRIMSON)]),
    (15.35, 22.50, [("The killer isn't your resin — it's the\n", C_WHITE), ("microscopic mountain range ", C_AMBER), ("under your copper.", C_WHITE)]),
    # Act 2 (23.40 .. 67.82 s)
    (23.50, 31.80, [("For adhesion, factories chemically roughen\nstandard ED foil with ", C_WHITE), ("micron-tall copper teeth.", C_AMBER)]),
    (31.95, 39.80, [("At low frequency, current flows lazily through\nthe ", C_WHITE), ("entire bulk copper ", C_CYAN), ("— ignoring rough skin.", C_WHITE)]),
    (39.95, 49.40, [("At 28 GHz, skin effect squeezes current into\na ", C_WHITE), ("0.42 µm ribbon ", C_CRIMSON), ("along the rough resin edge.", C_WHITE)]),
    (49.55, 58.60, [("Standard roughness (", C_WHITE), ("1.8 µm", C_CRIMSON), (") is ", C_WHITE), ("4× taller\n", C_CRIMSON), ("than skin depth — current can't go straight.", C_WHITE)]),
    (58.75, 67.75, [("By ", C_WHITE), ("Huray's Snowball Model,", C_GOLD), (" electrons climb\nevery copper nodule — ", C_WHITE), ("4× higher resistance!", C_CRIMSON)]),
    # Act 3 (68.65 .. 96.35 s)
    (68.75, 77.60, [("The million-dollar mistake: blaming laminate\nand buying ", C_WHITE), ("exotic resin without HVLP notes.", C_AMBER)]),
    (77.75, 87.80, [("At 28 GHz on Std ED foil, ", C_WHITE), ("94% of total loss\n", C_CRIMSON), ("is rough copper — only ", C_WHITE), ("6% is dielectric!", C_CYAN)]),
    (87.95, 96.25, [("Upgrading resin while keeping Std ED or\ncheap RTF foil ", C_WHITE), ("barely moves the needle.", C_CRIMSON)]),
    # Act 4 (97.20 .. 138.80 s)
    (97.30, 106.40, [("Specify ", C_WHITE), ("HVLP-4 ultra-smooth copper foil\n", C_EMERALD), ("directly on your PCB fabrication drawing.", C_WHITE)]),
    (106.55, 115.60, [("Roughness drops ", C_WHITE), ("1.8 µm -> 0.12 µm —\n", C_EMERALD), ("nearly 4× smoother than the 28 GHz skin depth.", C_CYAN)]),
    (115.75, 125.20, [("Current glides down a ", C_WHITE), ("laminar highway —\n", C_EMERALD), ("Huray penalty collapses ", C_WHITE), ("4.0× -> 1.02×.", C_GOLD)]),
    (125.35, 138.70, [("10-inch loss plunges ", C_WHITE), ("44.5 dB -> 13.3 dB,\n", C_EMERALD), ("saving ", C_WHITE), ("+31.2 dB ", C_GOLD), ("and snapping the eye wide open!", C_EMERALD)]),
    # Act 5 (139.65 .. 154.33 s)
    (139.75, 146.50, [("The high-speed law: ", C_WHITE), ("smooth copper beats\nexotic resin ", C_GOLD), ("above 10 GHz.", C_WHITE)]),
    (146.65, 154.25, [("Call out ", C_WHITE), ("HVLP-2 / HVLP-4 ", C_EMERALD), ("in fab notes and model\nHuray loss. Follow ", C_WHITE), ("SMT Insider.", C_GOLD)]),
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
    a_card = smoothstep(139.70, 140.50, t) * (1.0 - smoothstep(T_OUTRO_0 - 0.35, T_OUTRO_0 + 0.15, t)) * alpha
    if a_card <= 0.01:
        return
    x0, y0, x1, y1 = 56, 176, W - 56, 684
    draw.rounded_rectangle((x0, y0, x1, y1), radius=18,
                           fill=(9, 14, 24, int(242 * a_card)), outline=(*C_GOLD, int(225 * a_card)), width=2)
    glow_line(gdraw, (x0 + 40, y0), (x1 - 40, y0), C_GOLD, width=10, strength=0.28 * a_card)

    sw_u = ((t - 140.1) * 0.36) % 1.4
    if sw_u < 1.0:
        sx = x0 + sw_u * (x1 - x0)
        poly = [(sx - 40, y0 + 4), (sx + 28, y0 + 4), (sx - 56, y1 - 4), (sx - 124, y1 - 4)]
        draw.polygon(poly, fill=(246, 214, 128, int(26 * a_card)))

    draw.rectangle((x0 + 26, y0 + 24, x0 + 32, y0 + 112), fill=(*C_GOLD, int(248 * a_card)))
    draw.text((x0 + 48, y0 + 24), "DESIGN RULE · HIGH-SPEED COPPER FOIL (IPC-4562)", font=fonts["card_xs"], fill=(*C_GOLD, int(240 * a_card)))
    draw.text((x0 + 48, y0 + 54), "Smooth Copper Beats Exotic Resin", font=fonts["rule_h"], fill=(*C_WHITE, int(252 * a_card)))

    bullets = [
        (140.70, "Specify HVLP-2 (>=16 GHz) or HVLP-4 (>=28 GHz) in fab notes"),
        (142.20, "Target foil roughness Rq < skin depth (0.42 µm @ 28 GHz)"),
        (143.70, "Never upgrade resin Df while leaving default Std ED / RTF"),
        (145.20, "Simulate channels with Huray Snowball model before layout"),
    ]
    by = y0 + 144
    for bt, txt in bullets:
        ab = smoothstep(bt, bt + 0.45, t) * a_card
        if ab > 0.01:
            dx_in = (1.0 - ease_out_back(ab)) * 18.0
            draw.ellipse((x0 + 46 + dx_in, by + 9, x0 + 58 + dx_in, by + 21), fill=(*C_EMERALD, int(250 * ab)))
            draw.text((x0 + 74 + dx_in, by), txt, font=fonts["rule_b"], fill=(*C_WHITE, int(246 * ab)))
        by += 54

    am = smoothstep(146.5, 147.3, t) * a_card
    if am > 0.01:
        my = y0 + 390
        draw.line([(x0 + 34, my - 16), (x1 - 34, my - 16)], fill=(46, 58, 78, int(195 * am)), width=1)
        draw.text((x0 + 40, my), "STD ED: -44.5 dB (CLOSED)", font=fonts["rule_m"], fill=(*C_CRIMSON, int(248 * am)))
        draw.text((x0 + 398, my), "HVLP-4: -13.3 dB (OPEN)", font=fonts["rule_m"], fill=(*C_EMERALD, int(248 * am)))
        draw.rounded_rectangle((x1 - 172, my - 7, x1 - 34, my + 32), radius=8,
                               fill=(14, 58, 42, int(240 * am)), outline=(*C_EMERALD, int(230 * am)), width=1)
        draw.text((x1 - 154, my), "SI PASS", font=fonts["rule_m"], fill=(*C_EMERALD, int(252 * am)))
        glow_circle(gdraw, x1 - 103, my + 12, 48, C_EMERALD, 0.34 * am)
        draw.text((x0 + 40, my + 48), "28 GHz · SKIN 0.42 µm · HURAY K: 3.98× -> 1.02× · +31.2 dB MARGIN",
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
    sub = "HIGH-SPEED SIGNAL INTEGRITY & PCB PHYSICS"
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
    # SHOT 0 (ACT 1): OBLIQUE 112G SERDES LANE — 28 GHz SIGNAL DIES MID-TRACE!
    # -------------------------------------------------------------------------
    if shot_idx == 0:
        u = clamp(t / 23.00, 0.0, 1.0)
        zoom = 1.01 + 0.055 * smoothstep(0.0, 1.0, u)
        shk = math.exp(-((t - 11.25) / 0.22) ** 2)
        dx = -16.0 * u + 4.0 * shk * math.sin(t * 74.0)
        dy = 6.0 * math.sin(u * math.pi)
        base = cam_transform(scenes["s1_serdes"], zoom, dx, dy)

        # Ramp frequency 2 GHz -> 28 GHz from t=2.0..11.5s so viewer WATCHES eye collapse in real time!
        f_now = 2.0 + 26.0 * smoothstep(2.0, 11.5, t)
        draw_bokeh(draw, gdraw, t, C_CRIMSON if f_now > 16.0 else C_CYAN)

        # Physical differential pair on cu_s1_oblique_serdes.png: x=385..1065, y=963 (D+) & y=987 (D-)
        tx0, tx1 = 386.0, 1062.0
        n_seg = 64
        # Draw decaying high-frequency wave along BOTH diff traces (bright cyan at TX -> crushed dim crimson at RX!)
        for ty, ph_off in [(963.0, 0.0), (987.0, math.pi)]:
            pts_prev = None
            for si in range(n_seg):
                su = si / (n_seg - 1)
                wx = tx0 + su * (tx1 - tx0)
                # Exponential attenuation alpha(f) along the 10-inch lane!
                att = math.exp(-su * (0.35 + 2.45 * clamp((f_now - 2.0) / 26.0, 0.0, 1.0)))
                wv = 6.5 * att * math.sin(su * 26.0 - t * 14.0 + ph_off)
                sp = pt_cam(wx, ty + wv, zoom, dx, dy)
                if pts_prev is not None:
                    # Blend cyan -> amber -> crimson as signal dies into copper roughness heat!
                    r_c = int(C_CYAN[0] * att + C_CRIMSON[0] * (1.0 - att))
                    g_c = int(C_CYAN[1] * att + C_CRIMSON[1] * (1.0 - att))
                    b_c = int(C_CYAN[2] * att + C_CRIMSON[2] * (1.0 - att))
                    al_s = int(90 + 160 * att)
                    draw.line([pts_prev, sp], fill=(r_c, g_c, b_c, al_s), width=4 if att > 0.35 else 2)
                    if si % 2 == 0:
                        glow_line(gdraw, pts_prev, sp, (r_c, g_c, b_c), width=14 if att > 0.4 else 8, strength=0.45 * att + 0.12)
                pts_prev = sp

        # Crimson heat dissipation haze along mid-to-far trace when 28 GHz attenuation peaks!
        if f_now > 14.0:
            ha = smoothstep(14.0, 24.0, f_now)
            for hx in (580, 740, 910):
                sp = pt_cam(float(hx), 975.0, zoom, dx, dy)
                glow_circle(gdraw, sp[0], sp[1], 72, C_CRIMSON, 0.38 * ha)

        a0 = smoothstep(0.3, 1.0, t) * hud_alpha
        draw_layer_switcher(draw, gdraw, fonts, [("OPTICAL", C_CYAN), ("S21 SWEEP", C_AMBER), ("28G COLLAPSE", C_CRIMSON)],
                            2 if f_now > 20.0 else (1 if f_now > 6.0 else 0), alpha=a0)
        draw_serdes_loss_hud(draw, gdraw, fonts, f_now, 0.0, "MEGTRON-6 · STD ED", t, alpha=a0)

        a_c1 = smoothstep(1.2, 2.0, t) * hud_alpha
        draw_callout(draw, gdraw, fonts, pt_cam(435.0, 963.0, zoom, dx, dy), (44, 214),
                     "112G SERDES TX (28 GHz)", "10-IN MEGTRON-6 · tanD = 0.0022", C_CYAN, a_c1)
        a_c2 = smoothstep(8.2, 9.1, t) * hud_alpha
        draw_callout(draw, gdraw, fonts, pt_cam(860.0, 975.0, zoom, dx, dy), (528, 1264),
                     "-44.5 dB SIGNAL WIPED OUT!", "EYE COMPLETELY SLAMMED SHUT", C_CRIMSON, a_c2)

        _, kh, _, _, _, ldb, _, _ = huray_interp(f_now, 0.0)
        draw_sim_scrubber(draw, gdraw, fonts, "VNA FREQ SWEEP", (f_now - 2.0) / 26.0, f_now, ldb, kh,
                          C_CRIMSON if f_now > 16.0 else C_CYAN, alpha=a0)
        res = composite_glow_and_ov(base, ov, glow_q, vig)
        if shk > 0.25:
            res = apply_chroma_aberration(res, int(round(4 * shk)))
        return res

    # -------------------------------------------------------------------------
    # SHOT 1 (ACT 2): 1000x STD ED COPPER TEETH + LIVE SKIN DEPTH & HURAY SIM!
    # -------------------------------------------------------------------------
    if shot_idx == 1:
        u = clamp((t - 23.00) / (68.25 - 23.00), 0.0, 1.0)
        zoom = 1.015 + 0.045 * math.sin(u * math.pi)
        dx = 14.0 * math.sin(u * math.pi * 1.3)
        dy = -6.0 * u
        base = cam_transform(scenes["s2_std"], zoom, dx, dy)

        # Sweep frequency 1.0 GHz (t=24..37s, lazy bulk flow) -> 28.0 GHz (t=37..52s, razor-thin 0.42 um skin!)
        f_now = 1.0 + 27.0 * smoothstep(35.0, 49.5, t)
        draw_bokeh(draw, gdraw, t, C_CYAN if f_now < 10.0 else C_CRIMSON)

        # LIVE REAL-CONTOUR SKIN CURRENT & HURAY SNOWBALL STREAMLINES!
        draw_skin_current_sem(draw, gdraw, scenes["y_rough"], f_now, t, zoom, dx, dy, is_hvlp4=False, intensity=1.0)

        # Dynamic micron-scale dimension caliper comparing Tooth Height (Rq = 1.80 um) vs Skin Depth delta(f)!
        a_dim = smoothstep(38.0, 39.5, t) * hud_alpha
        delta_um, kh, _, _, _, ldb, _, _ = huray_interp(f_now, 0.0)
        if a_dim > 0.01:
            # Show tooth peak-to-valley caliper around deepest real tooth near x=725 (y=985..1056)
            p_top = pt_cam(725.0, 982.0, zoom, dx, dy)
            p_bot = pt_cam(725.0, 1054.0, zoom, dx, dy)
            draw.line([p_top, p_bot], fill=(*C_AMBER, int(240 * a_dim)), width=3)
            draw.line([(p_top[0] - 10, p_top[1]), (p_top[0] + 10, p_top[1])], fill=(*C_AMBER, int(240 * a_dim)), width=2)
            draw.line([(p_bot[0] - 10, p_bot[1]), (p_bot[0] + 10, p_bot[1])], fill=(*C_AMBER, int(240 * a_dim)), width=2)
            draw.rounded_rectangle((p_bot[0] + 14, p_top[1] - 4, p_bot[0] + 286, p_bot[1] + 8), radius=8,
                                   fill=(*C_PANEL, int(236 * a_dim)), outline=(*C_AMBER, int(230 * a_dim)), width=2)
            draw.text((p_bot[0] + 24, p_top[1] + 4), "Rq = 1.80 µm TEETH", font=fonts["card_xs"], fill=(*C_AMBER, int(252 * a_dim)))
            draw.text((p_bot[0] + 24, p_top[1] + 26), f"SKIN = {delta_um:.2f} µm ({1.80/delta_um:.1f}× THINNER)", font=fonts["card_xs"], fill=(*C_CRIMSON, int(248 * a_dim)))

        # Copper / Resin layer tags on left margin
        a_tag = smoothstep(23.8, 24.6, t) * hud_alpha
        for wy, ltxt, lcol in [(770.0, "BULK COPPER FOIL (1000×)", C_GOLD), (1140.0, "MEGTRON-6 FIBERGLASS RESIN", C_CYAN)]:
            lp = pt_cam(30.0, wy, zoom, dx, dy)
            tw = int(draw.textlength(ltxt, font=fonts["card_xs"])) + 20
            draw.rounded_rectangle((28, lp[1] - 14, 28 + tw, lp[1] + 14), radius=6,
                                   fill=(*C_PANEL, int(230 * a_tag)), outline=(*lcol, int(215 * a_tag)), width=1)
            draw.text((38, lp[1] - 9), ltxt, font=fonts["card_xs"], fill=(*lcol, int(248 * a_tag)))

        a1 = smoothstep(23.4, 24.1, t) * hud_alpha
        tab_i = 0 if f_now < 6.0 else (1 if t < 56.0 else 2)
        draw_layer_switcher(draw, gdraw, fonts, [("1 GHz BULK", C_CYAN), ("28 GHz SKIN", C_AMBER), ("HURAY 4×", C_CRIMSON)], tab_i, alpha=a1)
        draw_serdes_loss_hud(draw, gdraw, fonts, f_now, 0.0, "1000× STD ED FOIL", t, alpha=a1)

        if t < 48.0:
            ac1 = smoothstep(25.0, 26.0, t) * (1.0 - smoothstep(46.8, 48.0, t)) * hud_alpha
            draw_callout(draw, gdraw, fonts, pt_cam(480.0, 995.0, zoom, dx, dy), (44, 214),
                         "JAGGED ADHESION TEETH", "CHEMICALLY ROUGHENED Rq = 1.80 µm", C_AMBER, ac1)
        else:
            ac2 = smoothstep(48.2, 49.2, t) * hud_alpha
            draw_callout(draw, gdraw, fonts, pt_cam(480.0, 1020.0, zoom, dx, dy), (44, 214),
                         "HURAY SNOWBALL SCATTER", "0.42µm SKIN CLIMBS TEETH -> K=3.98×", C_CRIMSON, ac2)

        ac_b = smoothstep(41.5, 42.5, t) * hud_alpha
        draw_callout(draw, gdraw, fonts, pt_cam(260.0, 1005.0, zoom, dx, dy), (48, 1262),
                     "SKIN DEPTH: 66 µm / sqrt(f)", "f IN MHz · SQUEEZES INTO ROUGH EDGE", C_CYAN if f_now < 12 else C_CRIMSON, ac_b)

        draw_sim_scrubber(draw, gdraw, fonts, "SKIN-DEPTH SIM", (f_now - 1.0) / 27.0, f_now, ldb, kh,
                          C_CRIMSON if f_now > 14.0 else C_CYAN, alpha=a1)
        return composite_glow_and_ov(base, ov, glow_q, vig)

    # -------------------------------------------------------------------------
    # SHOT 2 (ACT 3): 3-FOIL COMPARISON (STD ED / RTF / HVLP-4) & 94% CU TRAP!
    # -------------------------------------------------------------------------
    if shot_idx == 2:
        u = clamp((t - 68.25) / (96.80 - 68.25), 0.0, 1.0)
        zoom = 1.01 + 0.040 * smoothstep(0.0, 1.0, u)
        dx = -10.0 * math.sin(u * math.pi)
        dy = 0.0
        base = cam_transform(scenes["s3_3foil"], zoom, dx, dy)
        draw_bokeh(draw, gdraw, t, C_CRIMSON if t < 87.0 else C_EMERALD)

        # Measured 3 horizontal copper strip bands on cu_s3_3foil_compare.png:
        # Strip 1 (STD ED): Cu y=616..761 (interface ~730) | Full strip 613..827
        # Strip 2 (RTF):    Cu y=868..989 (interface ~970) | Full strip 866..1062
        # Strip 3 (HVLP-4): Cu y=1102..1211 (interface ~1205) | Full strip 1100..1306
        a2 = smoothstep(68.7, 69.5, t) * hud_alpha
        strips = [
            ("STD ED · Rq=1.80 µm", 732.0, 16.0, C_CRIMSON, "44.5 dB · 94% CU LOSS", 0.28),
            ("RTF    · Rq=1.10 µm", 972.0,  7.0, C_AMBER,   "30.1 dB · 91% CU LOSS", 0.38),
            ("HVLP-4 · Rq=0.12 µm", 1205.0, 0.8, C_EMERALD, "13.3 dB · +31.2 dB SAVED", 0.62),
        ]
        for lbl, y_if, jag_amp, scol, stat_s, spd in strips:
            # Animated 28 GHz skin-current trace gliding along each foil's interface!
            pts = []
            for k in range(72):
                xu = k / 71.0
                wx = 18.0 + xu * (W - 36.0)
                jag = jag_amp * (math.sin(wx * 0.085) * 0.6 + math.sin(wx * 0.21) * 0.4)
                pts.append(pt_cam(wx, y_if - 6.0 + jag, zoom, dx, dy))
            draw.line(pts, fill=(*scol, int(225 * a2)), width=3)
            glow_polyline(gdraw, pts, scol, width=8.0, strength=0.40 * a2)
            # Moving electron packets
            for pk in range(4):
                ep = (t * spd + pk * 0.25) % 1.0
                ei = int(ep * (len(pts) - 1))
                ex, ey = pts[ei]
                draw.ellipse((ex - 4, ey - 4, ex + 4, ey + 4), fill=(*C_WHITE, int(248 * a2)))
                glow_circle(gdraw, ex, ey, 16, scol, 0.50 * a2)

            # Clean left + right pills on each strip (zero overlap with jagged teeth!)
            lp = pt_cam(34.0, y_if - 78.0, zoom, dx, dy)
            tw1 = int(draw.textlength(lbl, font=fonts["card_xs"])) + 20
            draw.rounded_rectangle((28, lp[1] - 13, 28 + tw1, lp[1] + 15), radius=6,
                                   fill=(*C_PANEL, int(236 * a2)), outline=(*scol, int(230 * a2)), width=1)
            draw.text((38, lp[1] - 8), lbl, font=fonts["card_xs"], fill=(*scol, int(252 * a2)))

            tw2 = int(draw.textlength(stat_s, font=fonts["card_xs"])) + 20
            draw.rounded_rectangle((W - 28 - tw2, lp[1] - 13, W - 28, lp[1] + 15), radius=6,
                                   fill=(*C_PANEL, int(236 * a2)), outline=(*scol, int(230 * a2)), width=1)
            draw.text((W - 18 - tw2, lp[1] - 8), stat_s, font=fonts["card_xs"], fill=(*scol, int(252 * a2)))

        # Stacked 94% Copper vs 6% Dielectric Loss Breakdown Bar right below Strip 3!
        ab = smoothstep(76.0, 77.2, t) * hud_alpha
        if ab > 0.01:
            bx0, by0, bx1, by1 = 52, 1326, 1028, 1396
            draw.rounded_rectangle((bx0, by0, bx1, by1), radius=10,
                                   fill=(*C_PANEL, int(238 * ab)), outline=(*C_CRIMSON, int(210 * ab)), width=1)
            draw.text((bx0 + 16, by0 + 8), "28 GHz LOSS BREAKDOWN ON MEGTRON-6 (STD ED FOIL): 4.45 dB/in",
                      font=fonts["card_xs"], fill=(*C_GOLD, int(242 * ab)))
            d_lbl = "DIEL 5.9% (0.26 dB/in)"
            dw = draw.textlength(d_lbl, font=fonts["card_xs"])
            draw.text((bx1 - 16 - dw, by0 + 8), d_lbl, font=fonts["card_xs"], fill=(*C_CYAN, int(245 * ab)))
            bar_x0, bar_y0, bar_x1, bar_y1 = bx0 + 16, by0 + 34, bx1 - 16, by1 - 12
            bw = bar_x1 - bar_x0
            cut = bar_x0 + bw * 0.941  # Exact 94.1% Copper vs 5.9% Dielectric!
            draw.rounded_rectangle((bar_x0, bar_y0, cut - 2, bar_y1), radius=6, fill=(*C_CRIMSON, int(235 * ab)))
            draw.rounded_rectangle((cut + 2, bar_y0, bar_x1, bar_y1), radius=6, fill=(*C_CYAN, int(235 * ab)))
            draw.text((bar_x0 + 14, bar_y0 + 4), "ROUGH COPPER CONDUCTOR: 94.1% (4.19 dB/in)", font=fonts["card_xs"], fill=(*C_WHITE, int(252 * ab)))

        draw_layer_switcher(draw, gdraw, fonts, [("3-FOIL SEM", C_GOLD), ("94% CU LOSS", C_CRIMSON), ("RESIN MYTH", C_AMBER)],
                            1 if t > 76.0 else 0, alpha=a2)
        # Switch operating point between Std ED (u=0) and HVLP-4 preview in HUD while showing all 3 curves!
        draw_serdes_loss_hud(draw, gdraw, fonts, 28.0, 0.0, "3-FOIL S21 COMPARE", t, alpha=a2, show_all_foils=True)

        ac_t = smoothstep(71.0, 72.0, t) * hud_alpha
        draw_callout(draw, gdraw, fonts, pt_cam(340.0, 720.0, zoom, dx, dy), (44, 214),
                     "EXOTIC RESIN WON'T SAVE IT!", "94% OF 28G LOSS IS COPPER TEETH", C_CRIMSON, ac_t)

        _, kh, _, _, _, ldb, _, _ = huray_interp(28.0, 0.0)
        draw_sim_scrubber(draw, gdraw, fonts, "RESIN vs FOIL AUDIT", u, 28.0, ldb, kh, C_CRIMSON, alpha=a2)
        return composite_glow_and_ov(base, ov, glow_q, vig)

    # -------------------------------------------------------------------------
    # SHOT 3 (ACT 4): DFM FAB-SPEC WORKBENCH + 0.000px EMERALD LASER -> HVLP-4!
    # -------------------------------------------------------------------------
    if shot_idx == 3:
        u = clamp((t - 96.80) / (139.25 - 96.80), 0.0, 1.0)
        zoom = 1.015 + 0.030 * math.sin(u * math.pi)
        dx = 0.0
        dy = 0.0

        # Emerald Laser Polish Sweep: t = 105.00 .. 107.80 s (pixel-exact 0.000 px alignment!)
        sw_u = smoothstep(105.00, 107.80, t)
        laser_x = sw_u * W
        is_hvlp = (t >= 106.40)

        im_std = cam_transform(scenes["s2_std"], zoom, dx, dy)
        im_hv = cam_transform(scenes["s4_hvlp4"], zoom, dx, dy)

        if sw_u <= 0.001:
            base = im_std
        elif sw_u >= 0.999:
            base = im_hv
        else:
            a_s = np.asarray(im_std, dtype=np.float32)
            a_h = np.asarray(im_hv, dtype=np.float32)
            xx = np.arange(W, dtype=np.float32)[None, :, None]
            m = np.clip((laser_x - xx) / 6.0 + 0.5, 0.0, 1.0)
            base = Image.fromarray(np.clip(a_h * m + a_s * (1.0 - m), 0, 255).astype(np.uint8))

        draw_bokeh(draw, gdraw, t, C_EMERALD if is_hvlp else C_CRIMSON)

        # SPLIT LIVE 28 GHz SKIN-CURRENT STREAMLINES RIGHT ACROSS THE LASER BEAM!!
        if sw_u < 0.995:
            draw_skin_current_sem(draw, gdraw, scenes["y_rough"], 28.0, t, zoom, dx, dy,
                                  is_hvlp4=False, intensity=1.0, x_clip_min=laser_x, x_clip_max=float(W))
        if sw_u > 0.005:
            draw_skin_current_sem(draw, gdraw, scenes["y_rough"], 28.0, t, zoom, dx, dy,
                                  is_hvlp4=True, intensity=1.0, x_clip_min=0.0, x_clip_max=laser_x)

        # Holographic Emerald Laser Planarization Beam (105.0 .. 107.8 s)
        if 0.005 < sw_u < 0.995:
            ly0, ly1 = 620, 1280
            draw.line([(laser_x, ly0), (laser_x, ly1)], fill=(*C_WHITE, 255), width=4)
            glow_line(gdraw, (laser_x, ly0), (laser_x, ly1), C_EMERALD, width=38, strength=0.95)
            glow_line(gdraw, (max(0, laser_x - 240), 992), (min(W, laser_x + 240), 992), C_EMERALD, width=10, strength=0.45)
            rng_sp = np.random.default_rng(int(t * 90))
            for _ in range(18):
                sx = laser_x + float(rng_sp.uniform(-55, 30))
                sy = float(rng_sp.uniform(860, 1100))
                sr = float(rng_sp.uniform(2.0, 5.5))
                draw.ellipse((sx - sr, sy - sr, sx + sr, sy + sr), fill=(*C_EMERALD, 235))
                glow_circle(gdraw, sx, sy, sr * 4.0, C_EMERALD, 0.55)
            ly_b = ly0 - 20
            if laser_x > 215:
                draw.rounded_rectangle((laser_x - 216, ly_b - 15, laser_x - 14, ly_b + 15), radius=7,
                                       fill=(10, 48, 34, 240), outline=(*C_EMERALD, 240), width=1)
                draw.text((laser_x - 202, ly_b - 9), "HVLP-4 · -13.3 dB", font=fonts["card_xs"], fill=(*C_EMERALD, 252))
            if laser_x < W - 220:
                draw.rounded_rectangle((laser_x + 14, ly_b - 15, laser_x + 216, ly_b + 15), radius=7,
                                       fill=(68, 16, 26, 240), outline=(*C_CRIMSON, 240), width=1)
                draw.text((laser_x + 26, ly_b - 9), "STD ED · -44.5 dB", font=fonts["card_xs"], fill=(*C_CRIMSON, 252))

        # Post-sweep emerald lock-in pulse ring (107.8 .. 109.4 s)
        if 107.75 < t < 109.40:
            pu_l = (t - 107.75) / 1.65
            pr = 60 + pu_l * 460
            pa = (1.0 - pu_l) * 0.72
            draw.ellipse((540 - pr, 992 - pr * 0.42, 540 + pr, 992 + pr * 0.42), outline=(*C_EMERALD, int(235 * pa)), width=3)
            glow_circle(gdraw, 540, 992, pr * 0.35, C_EMERALD, 0.25 * pa)

        a3 = smoothstep(97.2, 97.9, t) * hud_alpha
        draw_layer_switcher(draw, gdraw, fonts, [("STD ED", C_CRIMSON), ("HVLP-4 POLISH", C_EMERALD), ("EYE OPEN", C_CYAN)],
                            2 if t > 123.0 else (1 if is_hvlp else 0), alpha=a3)
        draw_dfm_workbench(draw, gdraw, fonts, is_hvlp=is_hvlp, sim_ok=is_hvlp, alpha=a3)
        draw_serdes_loss_hud(draw, gdraw, fonts, 28.0, sw_u,
                             "HVLP-4 (Rq=0.12 µm)" if is_hvlp else "STD ED (Rq=1.80 µm)", t, alpha=a3)

        if is_hvlp:
            ac4 = smoothstep(108.5, 109.5, t) * hud_alpha
            draw_callout(draw, gdraw, fonts, pt_cam(540.0, 988.0, zoom, dx, dy), (52, 1260),
                         "MIRROR-FLAT HVLP-4 (0.12 µm)", "K=1.02× · +31.2 dB SAVED · EYE OPEN!", C_EMERALD, ac4)
            # Clean right-side smoothness badge
            bp = pt_cam(860.0, 820.0, zoom, dx, dy)
            draw.rounded_rectangle((W - 322, bp[1] - 18, W - 28, bp[1] + 18), radius=7,
                                   fill=(10, 48, 34, int(232 * ac4)), outline=(*C_EMERALD, int(230 * ac4)), width=1)
            draw.text((W - 308, bp[1] - 10), "LAMINAR 0.42 µm SKIN HIGHWAY", font=fonts["card_xs"], fill=(*C_EMERALD, int(252 * ac4)))

        _, kh, _, _, _, ldb, _, _ = huray_interp(28.0, sw_u)
        draw_sim_scrubber(draw, gdraw, fonts,
                          "HVLP-4 RE-SIM" if is_hvlp else "STD ED BASELINE",
                          u, 28.0, ldb, kh, C_EMERALD if is_hvlp else C_CRIMSON, alpha=a3)
        return composite_glow_and_ov(base, ov, glow_q, vig)

    # -------------------------------------------------------------------------
    # SHOT 4 (ACT 5): HERO 112G SERVER PCB + DESIGN RULE CARD + SONAR OUTRO!
    # -------------------------------------------------------------------------
    u = clamp((t - 139.25) / (DURATION - 139.25), 0.0, 1.0)
    zoom = 1.01 + 0.045 * smoothstep(0.0, 1.0, u)
    dx = -12.0 * u
    dy = -10.0 * u
    base = cam_transform(scenes["s5_hero"], zoom, dx, dy)
    draw_bokeh(draw, gdraw, t, C_GOLD)

    if t < T_OUTRO_0 + 0.4:
        hp = (t * 0.46) % 1.0
        hx = 460 + hp * 520
        hy = 1360 + hp * 320
        glow_circle(gdraw, hx, hy, 58, C_CYAN, 0.34)
        glow_circle(gdraw, hx - 100, hy + 60, 44, C_GOLD, 0.28)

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
    if t < 23.00:
        return C_CRIMSON if t > 8.0 else C_CYAN
    if t < 68.25:
        return C_CYAN if t < 40.0 else C_CRIMSON
    if t < 96.80:
        return C_CRIMSON
    if t < 139.25:
        return C_EMERALD if t >= 106.4 else C_CRIMSON
    return C_GOLD


def composite_chrome_strips(world: Image.Image, ov_g: Image.Image, gq: Image.Image) -> Image.Image:
    """Bit-identical chrome compositing restricted to top (y=0..160) & subtitle (y=1500..1760) bands."""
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
    for k in ("std_ed", "rtf", "hvlp2", "hvlp4"):
        d, kh, ac, ad, at, ldb, cup, rq = huray_loss_metrics(28.0, k)
        print(f"  [PHYSICS 28GHz] {k:6s} (Rq={rq:4.2f}um): delta={d:.2f}um, K_Huray={kh:4.2f}x, a_tot={at:4.2f} dB/in, 10in={ldb:4.1f} dB ({cup:4.1f}% Cu)")

    out_dir = Path("/tmp/cu_preview")
    out_dir.mkdir(parents=True, exist_ok=True)
    scenes = load_all_scenes()
    fonts = load_fonts()
    vig = make_vignette_mask()

    preview_spec = [
        (2.50,   "01_s0_2ghz_open"),
        (13.00,  "02_s0_28ghz_closed"),
        (23.00,  "03_trans_0to1_dolly"),
        (33.00,  "04_s1_1ghz_bulk"),
        (56.00,  "05_s1_28ghz_teeth"),
        (68.25,  "06_trans_1to2_glide"),
        (82.00,  "07_s2_3foil_94pct"),
        (96.80,  "08_trans_2to3_zoom"),
        (106.40, "09_s3_laser_polish"),
        (120.00, "10_s3_hvlp4_open"),
        (139.25, "11_trans_3to4_tilt"),
        (149.00, "12_s4_rule_card"),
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
    sp = out_dir / "sheet_12_cu.jpg"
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

    print(f"[2/3] Loading Masked PCBs & SEM plates & streaming {N_FRAMES} frames with 0.84s smooth optical transitions (2 workers)...")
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
        "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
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
