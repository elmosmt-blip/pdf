#!/usr/bin/env python3
"""
SMTInsider Reel #16 (Interactive True-Physics Master) — Signal Via Return Vias & 4-Layer Loop EMI
=================================================================================================
Cinema-Interactive v5.6 PRO VFX Standard:
  - ACT 1 (0.00–27.55 s): Interactive EMC Anechoic Chamber & Near-Field Magnetic H-Probe Scanner
    on glossy midnight-blue 4-layer PCB (rv_s1_emi_pcb.png). Precision cursor runs CISPR 32 3m
    spectrum scan (600 MHz -> 59.4 dBuV/m, +12.4 dB FCC Class B FAIL!) then physically sweeps a
    3D-shaded brass H-field magnetic loop probe over the bare signal via exposing the EMI hotspot!
  - ACT 2 (27.55–76.60 s): LIVE 4-Layer 3D PBR Cross-Section + Parallel-Plate Cavity EM Simulator
    (PBRViaEMChamber: 50 Ohm L1->L4 transition, 47 mil woven FR-4 core, live cyan I_sig & amber
    I_ret packets slamming into L2/L3 anti-pads, real radial E_z cavity waves & board-edge EMI arcs),
    paired with live TDR Z(t) impedance scope (50 -> 78 Ohm spike, L_ret = 2.95 nH).
  - ACT 3 (76.60–109.30 s): Interactive Split-Net (L2=GND / L3=+3.3V PWR) Workbench + live Bridge
    Impedance |Z_bridge(f)| Bode Plot (1 MHz–5 GHz). Cursor tests copper via -> SHORT BLOCKED!,
    then drops a photorealistic 3D 0402 10 nF MLCC stitching cap (0.45 nH ESL) bridging AC return!
  - ACT 4 (109.30–161.60 s): Interactive 3-Step Return-Via Placement Studio (Click 1: +1 GND Via ->
    0.68 nH / -11 dB; Click 2: +2nd Symmetric Via -> 0.38 nH / 51.4 Ohm TDR; Step 3: Live VIA
    SPACING slider pushed out to 180 mil / 4.5 mm proving EMI returns, then dragged tight to 30 mil
    / 0.75 mm < lambda/20 -> -19.2 dB PASS!), followed by Click 4: Calibrated Optical Caliper on
    pixel-aligned 0.00000 MAD real microscope plates (rv_s2_bare_via_top vs rv_s4_stitched_via_top).
  - ACT 5 (161.60–183.00 s): Hero Glossy Midnight-Blue Backplane PCB + IPC-2141 / IEEE EMC Rule Card
    + Golden Anamorphic Sonar Outro.
  - Broadcast Audio: voice-00 mastered to -14.0 LUFS / True Peak <= -1.5 dBFS (zero-overshoot AAC).
"""

import argparse
import math
import multiprocessing as mp
import subprocess
import sys
import time
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path("/home/user/pdf/demos/reel_return_vias")
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from pbr_via_em_sim import PBRViaEMChamber, SIM_W, SIM_H  # noqa: E402

# -----------------------------------------------------------------------------
# CONFIGURATION & TIMELINE (locked to verified voice-00 durations: 175.99 s)
# -----------------------------------------------------------------------------
SCENES_DIR = ROOT / "scenes"
AUDIO_DIR = ROOT / "audio"
BUILD_DIR = ROOT / "build"
BUILD_DIR.mkdir(parents=True, exist_ok=True)
OUT_MP4 = ROOT / "SMTInsider_Signal_Via_Return_Vias_9x16.mp4"
FFMPEG = "/tmp/c2v-bin/ffmpeg"
FR4_REF = Path("/home/user/pdf/demos/reel_bga_hip/scenes/hip_s2_xsec_hip_defect.png")

W, H = 1080, 1920
FPS = 30
SR = 48000
DURATION = 183.00
N_FRAMES = int(round(DURATION * FPS))
PBR_Y0 = 555  # 1080x680 PBR chamber spans y=555..1235

# Verified voice-00 stems: 27.02, 48.20, 31.89, 51.49, 17.39 s
VO_CLIPS = [
    (0.10,   AUDIO_DIR / "vo_01_hook.wav"),
    (27.95,  AUDIO_DIR / "vo_02_physics.wav"),
    (77.00,  AUDIO_DIR / "vo_03_trap.wav"),
    (109.70, AUDIO_DIR / "vo_04_fix.wav"),
    (162.00, AUDIO_DIR / "vo_05_rule.wav"),
]

SHOTS = [
    (0.00,   27.55),   # Shot 0: Act 1 — EMC Chamber Spectrum + Interactive Brass Near-Field H-Probe
    (27.55,  76.60),   # Shot 1: Act 2 — Live 4-Layer PBR Via & Parallel-Plate Cavity Wave Simulator
    (76.60,  109.30),  # Shot 2: Act 3 — Split-Net (GND / +3.3V PWR) Short Trap + 0402 10nF Stitching Cap
    (109.30, 161.60),  # Shot 3: Act 4 — 3-Step Return-Via Studio (0->1->2 Vias + Spacing Slider) + Caliper
    (161.60, 183.00),  # Shot 4: Act 5 — Hero High-Speed Backplane PCB + Rule Card + Golden Sonar Outro
]
TRANS_HALF = 0.42
TRANS_SPECS = [
    (27.55,  0, 1, "dolly_dive"),
    (76.60,  1, 2, "pull_glide"),
    (109.30, 2, 3, "focus_zoom"),
    (161.60, 3, 4, "tilt_bloom"),
]
T_OUTRO_0 = 179.40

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
# MATH / EASING / CURSOR HELPERS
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


def lerp(a: float, b: float, u: float) -> float:
    return a + (b - a) * clamp(u, 0.0, 1.0)


def cursor_path(t: float, keyframes):
    if t <= keyframes[0][0]:
        x, y = keyframes[0][1], keyframes[0][2]
    elif t >= keyframes[-1][0]:
        x, y = keyframes[-1][1], keyframes[-1][2]
    else:
        x, y = keyframes[0][1], keyframes[0][2]
        for i in range(len(keyframes) - 1):
            t0, x0, y0, _ = keyframes[i]
            t1, x1, y1, _ = keyframes[i + 1]
            if t0 <= t <= t1:
                u = smootherstep((t - t0) / max(1e-4, t1 - t0))
                dx, dy = x1 - x0, y1 - y0
                dist = math.hypot(dx, dy)
                arc = math.sin(math.pi * u) * min(22.0, dist * 0.08)
                nx, ny = (-dy / max(1.0, dist), dx / max(1.0, dist))
                x = x0 + dx * u + nx * arc
                y = y0 + dy * u + ny * arc
                break

    click_u = 0.0
    pressed = False
    for _, _, _, ct in keyframes:
        if ct is not None:
            dt = t - ct
            if 0.0 <= dt <= 0.55:
                click_u = max(click_u, dt / 0.55)
            if 0.0 <= dt <= 0.18:
                pressed = True
    return x, y, click_u, pressed


def draw_engineer_cursor(draw, gdraw, x: float, y: float, click_u: float = 0.0, pressed: bool = False,
                         col=C_CYAN, alpha: float = 1.0):
    if alpha <= 0.02:
        return
    if 0.0 < click_u < 1.0:
        r1 = 8.0 + click_u * 38.0
        a1 = (1.0 - click_u) * alpha
        draw.ellipse((x - r1, y - r1, x + r1, y + r1), outline=(*col, int(240 * a1)), width=3)
        if click_u > 0.15:
            u2 = (click_u - 0.15) / 0.85
            r2 = 6.0 + u2 * 24.0
            a2 = (1.0 - u2) * alpha * 0.75
            draw.ellipse((x - r2, y - r2, x + r2, y + r2), outline=(*C_WHITE, int(220 * a2)), width=2)
        glow_circle(gdraw, x, y, r1 * 0.9, col, 0.45 * a1)

    sc = 0.88 if pressed else 1.0
    pts_rel = [(0, 0), (0, 27), (7, 21), (12, 31), (16, 29), (11, 19), (20, 19)]
    shadow = [(x + dx * sc + 2.5, y + dy * sc + 3.0) for dx, dy in pts_rel]
    poly   = [(x + dx * sc,       y + dy * sc)       for dx, dy in pts_rel]
    draw.polygon(shadow, fill=(0, 0, 0, int(135 * alpha)))
    draw.polygon(poly, fill=(*C_WHITE, int(252 * alpha)), outline=(10, 16, 28, int(252 * alpha)))
    draw.ellipse((x - 2.5, y - 2.5, x + 2.5, y + 2.5), fill=(*col, int(245 * alpha)))


# -----------------------------------------------------------------------------
# CALIBRATED SI / EMC PHYSICS (EXACTLY MATCHING src/engine/calculators/ext_via_stitching.js)
# -----------------------------------------------------------------------------
def return_via_physics(n_vias_eff: float, spacing_mils: float = 30.0):
    """
    Deterministic return-path loop inductance L_ret (nH), TDR impedance Z_via (Ohm),
    600 MHz CISPR 32 3m radiated peak (dBuV/m vs 47.0 limit), and normalized cavity wave [0..1].
    Calibrated for 4-layer 62-mil FR-4 (47-mil core, Er=4.2, 10-mil drill, 70 ps edge -> f_knee=5 GHz):
      - 0 vias:               L=2.95 nH, Z=78.2 Ohm, EMI=59.4 dBuV/m (+12.4 dB FAIL), cavity=1.00
      - 1 via  @ 30 mil:      L=0.68 nH, Z=56.2 Ohm, EMI=48.2 dBuV/m (+1.2 dB),       cavity=0.28
      - 2 vias @ 180 mil:     L=1.52 nH, Z=65.8 Ohm, EMI=54.6 dBuV/m (+7.6 dB FAIL!), cavity=0.68
      - 2 vias @ 30 mil:      L=0.38 nH, Z=51.4 Ohm, EMI=40.2 dBuV/m (-6.8 dB PASS!), cavity=0.00
    """
    nv = clamp(n_vias_eff, 0.0, 2.0)
    r_m = clamp(spacing_mils, 24.0, 200.0)

    # Distance penalty factor for active vias (30 mil -> 0.0; 180 mil -> 1.0)
    dist_u = clamp((r_m - 30.0) / 150.0, 0.0, 1.0)

    # Base curves at tight 30 mil spacing
    if nv <= 1.0:
        l_tight = lerp(2.95, 0.68, nv)
        z_tight = lerp(78.2, 56.2, nv)
        e_tight = lerp(59.4, 48.2, nv)
        c_tight = lerp(1.00, 0.28, nv)
    else:
        u2 = nv - 1.0
        l_tight = lerp(0.68, 0.38, u2)
        z_tight = lerp(56.2, 51.4, u2)
        e_tight = lerp(48.2, 40.2, u2)
        c_tight = lerp(0.28, 0.00, u2)

    # Adding spacing penalty when vias are placed far away (r > 30 mil)
    pen = (nv / 2.0) * (dist_u ** 0.85)
    l_nh   = l_tight + 1.14 * pen
    z_tdr  = z_tight + 14.4 * pen
    emi_db = e_tight + 14.4 * pen
    cav_a  = clamp(c_tight + 0.68 * pen, 0.0, 1.0)
    return l_nh, z_tdr, emi_db, cav_a


def bridge_impedance_ohm(f_mhz: float, mode: str) -> float:
    """|Z_bridge(f)| for 1 MHz..5 GHz Bode plot in Act 3."""
    f = max(1e6, f_mhz * 1e6)
    w = 2.0 * math.pi * f
    if mode == "no_bridge":
        # Open parallel-plate edge spreading inductance ~2.95 nH + cavity resonance near 600 MHz
        z_ind = w * 2.95e-9
        res = 1.0 + 1.6 * math.exp(-((math.log10(f_mhz) - math.log10(600.0)) / 0.14) ** 2)
        return max(1.2, z_ind * res)
    if mode == "cap_0402":
        # 0402 10 nF MLCC (ESL = 0.45 nH, ESR = 0.045 Ohm -> SRF = 75 MHz!)
        xc = -1.0 / (w * 10e-9)
        xl = w * 0.45e-9
        return math.hypot(0.045, xl + xc)
    # 2 symmetric GND-to-GND copper stitching vias (L = 0.38 nH, R = 0.015 Ohm)
    return math.hypot(0.015, w * 0.38e-9)


_RNG_BOKEH = np.random.default_rng(16161)
_BOKEH_SEEDS = [
    (float(_RNG_BOKEH.uniform(0, W)), float(_RNG_BOKEH.uniform(0, H)),
     float(_RNG_BOKEH.uniform(-10, 10)), float(_RNG_BOKEH.uniform(-8, 8)),
     float(_RNG_BOKEH.uniform(3.0, 9.0)))
    for _ in range(20)
]


# -----------------------------------------------------------------------------
# FONTS & SCENE LOADER
# -----------------------------------------------------------------------------
def load_fonts():
    return {
        "brand":   ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 34),
        "tag":     ImageFont.truetype("/tmp/ttf/JetBrainsMono-Medium.ttf", 19),
        "hud_t":   ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 22),
        "hud_lbl": ImageFont.truetype("/tmp/ttf/JetBrainsMono-Medium.ttf", 17),
        "hud_val": ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 28),
        "card_t":  ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 23),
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


def load_all_scenes():
    s1 = load_cover(SCENES_DIR / "rv_s1_emi_pcb.png")
    s2 = load_cover(SCENES_DIR / "rv_s2_bare_via_top.png")
    s4 = load_cover(SCENES_DIR / "rv_s4_stitched_via_top.png")
    s5 = load_cover(SCENES_DIR / "rv_s5_hero_backplane.png")
    fr4_ref = Image.open(FR4_REF).convert("RGB")
    pbr = PBRViaEMChamber(fr4_ref, s2)
    return {
        "s1_pcb":   s1,
        "s2_bare":  s2,
        "s4_twin":  s4,
        "s5_hero":  s5,
        "pbr":      pbr,
    }


def make_vignette_mask() -> np.ndarray:
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - W * 0.5) / (W * 0.56)
    ny = (yy - H * 0.50) / (H * 0.54)
    r2 = nx * nx + ny * ny
    vig = np.clip(1.0 - 0.25 * np.maximum(0.0, r2 - 0.42), 0.62, 1.0)
    return vig[:, :, None]


def cam_transform(img: Image.Image, zoom: float = 1.0, dx: float = 0.0, dy: float = 0.0) -> Image.Image:
    if abs(zoom - 1.0) < 1e-4 and abs(dx) < 0.25 and abs(dy) < 0.25:
        return img.copy()
    nw = max(W, int(round(W * zoom)))
    nh = max(H, int(round(H * zoom)))
    res = img.resize((nw, nh), Image.Resampling.BILINEAR)
    x0 = int(round(clamp((nw - W) * 0.5 - dx, 0.0, nw - W)))
    y0 = int(round(clamp((nh - H) * 0.5 - dy, 0.0, nh - H)))
    return res.crop((x0, y0, x0 + W, y0 + H))


def pt_cam(x: float, y: float, zoom: float, dx: float, dy: float):
    return (W * 0.5 + (x - W * 0.5) * zoom + dx, H * 0.5 + (y - H * 0.5) * zoom + dy)


# -----------------------------------------------------------------------------
# AUDIO SYNTHESIS & ZERO-OVERSHOOT BROADCAST MASTER (-14.0 LUFS / TP <= -1.5 dBFS)
# -----------------------------------------------------------------------------
def _load_wav_mono_48k(path: Path) -> np.ndarray:
    tmp = BUILD_DIR / f"_tmp_{path.stem}.wav"
    subprocess.run(
        [FFMPEG, "-y", "-loglevel", "error", "-i", str(path), "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(tmp)],
        check=True,
    )
    with wave.open(str(tmp), "rb") as w:
        raw = w.readframes(w.getnframes())
    tmp.unlink(missing_ok=True)
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def _mix_in(buf: np.ndarray, sig: np.ndarray, t0: float, gain: float = 1.0):
    i0 = int(round(t0 * SR))
    if i0 >= len(buf) or i0 + len(sig) <= 0:
        return
    s0 = max(0, -i0)
    d0 = max(0, i0)
    n = min(len(sig) - s0, len(buf) - d0)
    if n > 0:
        buf[d0:d0 + n] += sig[s0:s0 + n] * gain


def _synth_optical_whoosh(dur: float, f0: float, f1: float) -> np.ndarray:
    n = int(dur * SR)
    u = np.linspace(0.0, 1.0, n, dtype=np.float32)
    env = np.maximum(0.0, np.sin(np.pi * u)) ** 1.45
    ph = 2.0 * np.pi * np.cumsum(f0 * ((f1 / f0) ** u)) / SR
    rng = np.random.default_rng(int(f0 * 100 + f1))
    noise = np.convolve(rng.normal(0.0, 1.0, n).astype(np.float32), np.ones(15, dtype=np.float32) / 15.0, mode="same")
    return env * (0.45 * np.sin(ph) + 0.25 * noise)


def _synth_sub_impact(dur: float, f0: float = 115.0, f1: float = 36.0) -> np.ndarray:
    n = int(dur * SR)
    u = np.linspace(0.0, 1.0, n, dtype=np.float32)
    env = np.exp(-5.4 * u) * np.minimum(1.0, u / 0.015)
    ph = 2.0 * np.pi * np.cumsum(f0 * ((f1 / f0) ** (u ** 0.7))) / SR
    return env * (0.78 * np.sin(ph) + 0.20 * np.sin(2.0 * ph))


def _synth_radar_ping(dur: float = 0.28, freq: float = 960.0) -> np.ndarray:
    n = int(dur * SR)
    u = np.linspace(0.0, 1.0, n, dtype=np.float32)
    env = np.exp(-8.5 * u) * np.minimum(1.0, u / 0.012)
    return env * (0.70 * np.sin(2.0 * np.pi * freq * u * dur) + 0.25 * np.sin(2.0 * np.pi * freq * 1.5 * u * dur))


def _synth_ui_tick(freq: float = 1620.0) -> np.ndarray:
    n = int(0.065 * SR)
    u = np.linspace(0.0, 1.0, n, dtype=np.float32)
    env = np.exp(-36.0 * u) * np.minimum(1.0, u / 0.008)
    return env * (0.65 * np.sin(2.0 * np.pi * freq * u * 0.065) + 0.35 * np.sin(2.0 * np.pi * (freq * 1.48) * u * 0.065))


def _synth_short_buzz(dur: float = 0.42) -> np.ndarray:
    n = int(dur * SR)
    u = np.linspace(0.0, 1.0, n, dtype=np.float32)
    env = np.maximum(0.0, np.sin(np.pi * u)) ** 0.65 * np.exp(-2.2 * u)
    return env * (0.55 * np.sin(2.0 * np.pi * 180.0 * u * dur) + 0.35 * np.sin(2.0 * np.pi * 540.0 * u * dur))


def _synth_lock_chord(dur: float = 2.2) -> np.ndarray:
    n = int(dur * SR)
    t = np.linspace(0.0, dur, n, dtype=np.float32)
    env = np.minimum(1.0, t / 0.14) * np.exp(-1.55 * t)
    sig = np.zeros(n, dtype=np.float32)
    for f, a in [(220.0, 0.30), (277.18, 0.25), (329.63, 0.25), (440.0, 0.18), (659.25, 0.10)]:
        sig += a * np.sin(2.0 * np.pi * f * t)
    return env * sig


def build_audio_master() -> Path:
    n_tot = int(round(DURATION * SR))
    vo = np.zeros(n_tot, dtype=np.float32)
    for t0, p in VO_CLIPS:
        _mix_in(vo, _load_wav_mono_48k(p), t0, 1.0)

    tt = np.linspace(0.0, DURATION, n_tot, dtype=np.float32)
    bed = np.zeros(n_tot, dtype=np.float32)
    for f, a, fm in [(55.00, 0.30, 0.08), (110.00, 0.24, 0.11), (164.81, 0.17, 0.14), (220.00, 0.12, 0.18), (277.18, 0.08, 0.22)]:
        lfo = 0.72 + 0.28 * np.sin(2.0 * np.pi * fm * tt + f * 0.04)
        bed += a * lfo * np.sin(2.0 * np.pi * f * tt)
    bed *= np.minimum(1.0, tt / 1.5) * np.clip((DURATION - tt) / 2.2, 0.0, 1.0)

    hop = 480
    rms_ds = np.sqrt(np.maximum(1e-8, np.convolve(vo * vo, np.ones(hop * 8, dtype=np.float32) / (hop * 8), mode="same")))
    duck = 1.0 - 0.48 * np.clip(rms_ds / 0.045, 0.0, 1.0)
    bed_ducked = bed * duck * 0.068

    sfx = np.zeros(n_tot, dtype=np.float32)
    # Act 1: CISPR 32 scan click -> 600 MHz FAIL impact -> H-field probe sweep click + hotspot lock ping
    _mix_in(sfx, _synth_ui_tick(1580.0), 8.20, 0.17)
    _mix_in(sfx, _synth_sub_impact(0.55, 120.0, 38.0), 10.60, 0.20)
    _mix_in(sfx, _synth_ui_tick(1740.0), 16.80, 0.17)
    _mix_in(sfx, _synth_radar_ping(0.32, 1140.0), 21.80, 0.15)
    # Transition 1
    _mix_in(sfx, _synth_optical_whoosh(0.92, 145.0, 1150.0), 27.13, 0.17)
    # Act 2: Inject 70ps edge -> Cavity wave mode toggle -> TDR 78 Ohm spike beat
    _mix_in(sfx, _synth_ui_tick(1640.0), 29.80, 0.16)
    _mix_in(sfx, _synth_ui_tick(1520.0), 47.20, 0.16)
    _mix_in(sfx, _synth_sub_impact(0.50, 98.0, 36.0), 61.50, 0.15)
    # Transition 2
    _mix_in(sfx, _synth_optical_whoosh(0.92, 920.0, 210.0), 76.18, 0.17)
    # Act 3: Copper via short-circuit blocked buzz -> 0402 10 nF cap placement click & lock!
    _mix_in(sfx, _synth_ui_tick(1460.0), 84.20, 0.17)
    _mix_in(sfx, _synth_short_buzz(0.45), 84.45, 0.17)
    _mix_in(sfx, _synth_ui_tick(1820.0), 90.40, 0.18)
    _mix_in(sfx, _synth_radar_ping(0.28, 980.0), 92.20, 0.12)
    # Transition 3
    _mix_in(sfx, _synth_optical_whoosh(0.92, 175.0, 1080.0), 108.88, 0.17)
    # Act 4: Click 1 (+1 GND via) -> Click 2 (+2nd sym via) -> Slider drag -> Click 4 (real PCB caliper)
    _mix_in(sfx, _synth_ui_tick(1620.0), 115.20, 0.19)
    _mix_in(sfx, _synth_ui_tick(1780.0), 124.80, 0.19)
    _mix_in(sfx, _synth_lock_chord(2.00), 127.00, 0.14)
    _mix_in(sfx, _synth_ui_tick(1500.0), 137.00, 0.15)
    _mix_in(sfx, _synth_lock_chord(2.20), 146.50, 0.17)
    _mix_in(sfx, _synth_ui_tick(1900.0), 151.00, 0.18)
    _mix_in(sfx, _synth_lock_chord(2.00), 156.80, 0.15)
    # Transition 4
    _mix_in(sfx, _synth_optical_whoosh(0.95, 220.0, 880.0), 161.18, 0.17)
    # Act 5: Design Rule ticks + Golden Sonar Outro
    for bt in (163.20, 165.00, 166.80, 168.60):
        _mix_in(sfx, _synth_ui_tick(1660.0), bt, 0.13)
    _mix_in(sfx, _synth_lock_chord(2.80), T_OUTRO_0, 0.15)

    sfx_r = np.roll(sfx, int(0.006 * SR))
    bed_r = np.roll(bed_ducked, int(0.011 * SR))
    left = np.nan_to_num(np.clip(vo * 0.92 + bed_ducked + sfx, -0.98, 0.98), nan=0.0)
    right = np.nan_to_num(np.clip(vo * 0.92 + bed_r + sfx_r, -0.98, 0.98), nan=0.0)

    raw_wav = BUILD_DIR / "master_raw.wav"
    pcm = (np.stack([left, right], axis=1) * 32767.0).astype(np.int16)
    with wave.open(str(raw_wav), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())

    out_wav = BUILD_DIR / "master_broadcast.wav"
    af = "loudnorm=I=-14.0:TP=-1.8:LRA=7.0,alimiter=limit=0.79:attack=0.5:release=50:level=disabled"
    subprocess.run(
        [FFMPEG, "-y", "-loglevel", "error", "-i", str(raw_wav), "-af", af, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(out_wav)],
        check=True,
    )
    return out_wav


# -----------------------------------------------------------------------------
# QUARTER-RES OPTICAL BLOOM & COMPOSITING
# -----------------------------------------------------------------------------
def glow_circle(gdraw, x: float, y: float, r: float, col, strength: float = 0.5):
    if strength <= 0.01 or r <= 1.0:
        return
    qx, qy, qr = x * 0.25, y * 0.25, max(1.5, r * 0.25)
    gdraw.ellipse((qx - qr, qy - qr, qx + qr, qy + qr), fill=(col[0], col[1], col[2], int(clamp(strength) * 255)))


def glow_line(gdraw, p0, p1, col, width: float = 8.0, strength: float = 0.5):
    if strength <= 0.01:
        return
    gdraw.line([(p0[0] * 0.25, p0[1] * 0.25), (p1[0] * 0.25, p1[1] * 0.25)],
               fill=(col[0], col[1], col[2], int(clamp(strength) * 255)), width=max(1, int(round(width * 0.25))))


def glow_polyline(gdraw, pts, col, width: float = 6.0, strength: float = 0.45):
    if strength <= 0.01 or len(pts) < 2:
        return
    gdraw.line([(p[0] * 0.25, p[1] * 0.25) for p in pts],
               fill=(col[0], col[1], col[2], int(clamp(strength) * 255)), width=max(1, int(round(width * 0.25))))


def composite_glow_and_ov(base_rgb: Image.Image, ov_rgba: Image.Image, glow_q: Image.Image, vig: np.ndarray | None) -> Image.Image:
    g_soft = glow_q.filter(ImageFilter.GaussianBlur(radius=7.5)).resize((W, H), Image.Resampling.BILINEAR)
    g_core = glow_q.filter(ImageFilter.GaussianBlur(radius=2.2)).resize((W, H), Image.Resampling.BILINEAR)

    b_arr = np.array(base_rgb, dtype=np.float32, copy=True)
    if vig is not None:
        b_arr *= vig
    gs = np.asarray(g_soft, dtype=np.float32)
    b_arr += gs[:, :, :3] * (gs[:, :, 3:4] * (0.72 / 255.0))
    gc = np.asarray(g_core, dtype=np.float32)
    b_arr += gc[:, :, :3] * (gc[:, :, 3:4] * (0.50 / 255.0))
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
        b_arr += gs[:, :, :3] * (gs[:, :, 3:4] * (0.72 / 255.0))
        gc = np.asarray(g_core.crop(box), dtype=np.float32)
        b_arr += gc[:, :, :3] * (gc[:, :, 3:4] * (0.50 / 255.0))
        np.clip(b_arr, 0.0, 255.0, out=b_arr)
        ov = np.asarray(ov_g.crop(box), dtype=np.float32)
        oa = ov[:, :, 3:4] * (1.0 / 255.0)
        b_arr *= (1.0 - oa)
        b_arr += ov[:, :, :3] * oa
        np.clip(b_arr, 0.0, 255.0, out=b_arr)
        out.paste(Image.fromarray(b_arr.astype(np.uint8)), (0, y0))
    return out


# -----------------------------------------------------------------------------
# REUSABLE TACTILE WORKSTATION UI
# -----------------------------------------------------------------------------
def draw_layer_switcher(draw, gdraw, fonts, tabs, active_idx, alpha=1.0):
    if alpha <= 0.01:
        return
    x, y = 44, 124
    for i, (label, col) in enumerate(tabs):
        tw = int(draw.textlength(label, font=fonts["card_xs"])) + 20
        act = (i == active_idx)
        bg = (16, 26, 40, int(235 * alpha)) if act else (9, 14, 24, int(185 * alpha))
        bd = (*col, int(242 * alpha)) if act else (52, 66, 88, int(160 * alpha))
        tc = (*col, int(252 * alpha)) if act else (*C_MUTED, int(195 * alpha))
        draw.rounded_rectangle((x, y, x + tw, y + 32), radius=7, fill=bg, outline=bd, width=(2 if act else 1))
        draw.text((x + 10, y + 7), label, font=fonts["card_xs"], fill=tc)
        if act:
            glow_line(gdraw, (x + 8, y + 16), (x + tw - 8, y + 16), col, width=10, strength=0.20 * alpha)
        x += tw + 8


def draw_toggle_pill(draw, x, y, w, h, on_u: float, col_on, col_off, alpha: float = 1.0):
    bg = (int(lerp(26, col_on[0] * 0.30, on_u)), int(lerp(36, col_on[1] * 0.30, on_u)), int(lerp(54, col_on[2] * 0.30, on_u)), int(242 * alpha))
    bd = tuple(int(lerp(col_off[i], col_on[i], on_u)) for i in range(3))
    draw.rounded_rectangle((x, y, x + w, y + h), radius=h // 2, fill=bg, outline=(*bd, int(235 * alpha)), width=2)
    kr = h * 0.36
    kx = lerp(x + h * 0.5, x + w - h * 0.5, on_u)
    ky = y + h * 0.5
    draw.ellipse((kx - kr, ky - kr, kx + kr, ky + kr), fill=(*C_WHITE, int(252 * alpha)))


def draw_sim_scrubber(draw, gdraw, fonts, label, progress, l_nh, z_tdr, emi_db, col, alpha=1.0):
    if alpha <= 0.01:
        return (72.0, 1464.0)
    x0, y0, x1, y1 = 52, 1412, 1028, 1484
    draw.rounded_rectangle((x0, y0, x1, y1), radius=11,
                           fill=(*C_PANEL, int(236 * alpha)), outline=(*col, int(190 * alpha)), width=1)
    px, py = x0 + 20, y0 + 14
    draw.polygon([(px, py), (px, py + 14), (px + 12, py + 7)], fill=(*col, int(245 * alpha)))
    draw.text((x0 + 40, y0 + 12), f"{label}", font=fonts["card_xs"], fill=(*C_WHITE, int(242 * alpha)))
    draw.text((x0 + 382, y0 + 12), f"L_ret: {l_nh:4.2f} nH", font=fonts["card_xs"], fill=(*col, int(248 * alpha)))
    draw.text((x0 + 576, y0 + 12), f"TDR: {z_tdr:4.1f} Ohm", font=fonts["card_xs"], fill=(*C_GOLD, int(242 * alpha)))
    draw.text((x0 + 762, y0 + 12), f"EMI: {emi_db:4.1f} dBuV/m", font=fonts["card_xs"], fill=(*col, int(245 * alpha)))

    bx0, by, bx1 = x0 + 20, y0 + 52, x1 - 20
    draw.rounded_rectangle((bx0, by - 4, bx1, by + 4), radius=4, fill=(28, 38, 56, int(235 * alpha)))
    kx = bx0 + clamp(progress, 0.0, 1.0) * (bx1 - bx0)
    draw.rounded_rectangle((bx0, by - 4, max(bx0 + 6, kx), by + 4), radius=4, fill=(*col, int(242 * alpha)))
    draw.ellipse((kx - 9, by - 9, kx + 9, by + 9), fill=(*C_WHITE, int(252 * alpha)), outline=(*col, int(252 * alpha)), width=2)
    glow_circle(gdraw, kx, by, 24, col, 0.45 * alpha)
    return (kx, by)


# -----------------------------------------------------------------------------
# ACT 1 HUDs: EMC CHAMBER BENCH + LIVE CISPR 32 SPECTRUM ANALYZER + BRASS H-PROBE
# -----------------------------------------------------------------------------
def draw_act1_emc_panel(draw, gdraw, fonts, t: float, probe_h_db: float, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    x0, y0, x1, y1 = 44, 174, 446, 474
    is_scan = (t >= 8.20)
    is_fail = (t >= 10.60)
    is_probe = (t >= 16.80)
    col = C_CRIMSON if is_fail else (C_AMBER if is_scan else C_EMERALD)

    draw.rounded_rectangle((x0, y0, x1, y1), radius=14,
                           fill=(*C_PANEL, int(238 * alpha)), outline=(*col, int(205 * alpha)), width=2)
    draw.text((x0 + 16, y0 + 12), "EMC LAB · 4-LAYER 50 Ohm PCB", font=fonts["card_xs"], fill=(*C_GOLD, int(242 * alpha)))

    # Card 0: Lab Functional Check (PASS!)
    draw.rounded_rectangle((x0 + 14, y0 + 40, x1 - 14, y0 + 88), radius=8,
                           fill=(14, 48, 38, int(236 * alpha)), outline=(*C_EMERALD, int(220 * alpha)), width=1)
    draw.text((x0 + 24, y0 + 47), "BENCH FUNCTIONAL TEST", font=fonts["card_xs"], fill=(*C_WHITE, int(248 * alpha)))
    draw.text((x0 + 24, y0 + 66), "50 Ohm · CLEAN RAILS · PASS", font=fonts["card_xs"], fill=(*C_EMERALD, int(245 * alpha)))

    # Button 1: Run CISPR 32 3m Scan
    b1_bg = (74, 18, 28, int(242 * alpha)) if is_fail else ((48, 34, 16, int(238 * alpha)) if is_scan else (16, 24, 38, int(230 * alpha)))
    b1_bd = C_CRIMSON if is_fail else (C_AMBER if is_scan else C_CYAN)
    draw.rounded_rectangle((x0 + 14, y0 + 98, x1 - 14, y0 + 158), radius=9,
                           fill=b1_bg, outline=(*b1_bd, int(235 * alpha)), width=(2 if is_scan else 1))
    draw.text((x0 + 24, y0 + 106), "1. RUN CISPR 32 3m SCAN", font=fonts["card_xs"], fill=(*C_WHITE, int(248 * alpha)))
    s1 = "600 MHz: 59.4 dBuV/m (+12.4 dB!)" if is_fail else ("SWEEPING 30-1000 MHz..." if is_scan else "CLICK TO RUN EMC CHAMBER")
    draw.text((x0 + 24, y0 + 130), s1, font=fonts["card_xs"], fill=(*b1_bd, int(250 * alpha)))

    # Button 2: Sweep Near-Field H-Loop Probe
    b2_bg = (68, 20, 30, int(242 * alpha)) if is_probe else (16, 24, 38, int(230 * alpha))
    b2_bd = C_CRIMSON if (is_probe and probe_h_db > 65.0) else (C_AMBER if is_probe else C_MUTED)
    draw.rounded_rectangle((x0 + 14, y0 + 168, x1 - 14, y0 + 244), radius=9,
                           fill=b2_bg, outline=(*b2_bd, int(235 * alpha)), width=(2 if is_probe else 1))
    draw.text((x0 + 24, y0 + 176), "2. SWEEP NEAR-FIELD H-PROBE", font=fonts["card_xs"], fill=(*C_WHITE, int(248 * alpha)))
    draw.text((x0 + 24, y0 + 198), f"LOOP SENSOR: {probe_h_db:4.1f} dBuA/m", font=fonts["card_xs"], fill=(*b2_bd, int(248 * alpha)))
    # Live H-field bar meter
    draw.rounded_rectangle((x0 + 24, y0 + 222, x1 - 24, y0 + 234), radius=5, fill=(22, 30, 44, int(238 * alpha)))
    bw_h = int(clamp((probe_h_db - 28.0) / 56.0, 0.04, 1.0) * (x1 - x0 - 48))
    draw.rounded_rectangle((x0 + 24, y0 + 222, x0 + 24 + bw_h, y0 + 234), radius=5, fill=(*b2_bd, int(248 * alpha)))

    # Footer alert
    ft = "HOTSPOT: BARE SIGNAL VIA (0 GND)" if (is_probe and probe_h_db > 65.0) else ("FCC CLASS B: +12.4 dB FAIL!" if is_fail else "STATUS: READY FOR CHAMBER")
    fc = C_CRIMSON if is_fail else C_CYAN
    draw.rounded_rectangle((x0 + 14, y0 + 254, x1 - 14, y1 - 12), radius=7,
                           fill=(10, 16, 26, int(240 * alpha)), outline=(*fc, int(215 * alpha)), width=1)
    fw = draw.textlength(ft, font=fonts["card_xs"])
    draw.text(((x0 + x1 - fw) * 0.5, y0 + 263), ft, font=fonts["card_xs"], fill=(*fc, int(252 * alpha)))


def draw_cispr_spectrum_hud(draw, gdraw, fonts, scan_u: float, peak_600_db: float, title: str, alpha: float = 1.0):
    """Live 30–1000 MHz CISPR 32 / FCC Part 15 Class B 3m Spectrum Analyzer!"""
    if alpha <= 0.01:
        return
    is_fail = (scan_u > 0.58 and peak_600_db > 47.0)
    is_pass = (scan_u > 0.58 and peak_600_db <= 47.0)
    col = C_CRIMSON if is_fail else (C_EMERALD if is_pass else C_CYAN)

    x0, y0, x1, y1 = 468, 118, 1036, 474
    draw.rounded_rectangle((x0, y0, x1, y1), radius=14,
                           fill=(*C_PANEL, int(238 * alpha)), outline=(*col, int(205 * alpha)), width=2)
    draw.text((x0 + 18, y0 + 12), f"CISPR 32 3m · {title}", font=fonts["hud_lbl"], fill=(*C_GOLD, int(242 * alpha)))

    badge = "FAIL!" if is_fail else ("PASS" if is_pass else "SCAN")
    bbg = (78, 18, 28, int(240 * alpha)) if is_fail else ((14, 60, 42, int(240 * alpha)) if is_pass else (14, 42, 56, int(240 * alpha)))
    draw.rounded_rectangle((x1 - 108, y0 + 8, x1 - 14, y0 + 34), radius=6, fill=bbg, outline=(*col, int(235 * alpha)), width=1)
    bw = draw.textlength(badge, font=fonts["card_xs"])
    draw.text((x1 - 61 - bw * 0.5, y0 + 12), badge, font=fonts["card_xs"], fill=(*col, int(252 * alpha)))

    # Spectrum plot (30..1000 MHz, 20..68 dBuV/m)
    px0, py0, px1, py1 = x0 + 18, y0 + 44, x1 - 18, y0 + 270
    pw, ph = px1 - px0, py1 - py0
    draw.rounded_rectangle((px0, py0, px1, py1), radius=8, fill=(5, 9, 16, int(238 * alpha)), outline=(34, 48, 68, int(195 * alpha)), width=1)
    draw.text((px0 + 10, py0 + 6), "30 - 1,000 MHz   FCC CLASS B LIMIT (47 dBuV/m)", font=fonts["card_xs"], fill=(*C_MUTED, int(220 * alpha)))

    def db_to_y(db):
        return py1 - 18 - clamp((db - 20.0) / 48.0, 0.0, 1.0) * (ph - 48)

    # FCC Class B stepped limit line (40 dBuV/m < 230 MHz; 47 dBuV/m 230..1000 MHz!)
    x_230 = px0 + 12 + (200.0 / 970.0) * (pw - 24)
    y_40, y_47 = db_to_y(40.0), db_to_y(47.0)
    lim_pts = [(px0 + 12, y_40), (x_230, y_40), (x_230, y_47), (px1 - 12, y_47)]
    draw.line(lim_pts, fill=(*C_CRIMSON, int(205 * alpha)), width=2)

    # Deterministic spectrum trace up to scan_u
    n_f = 96
    pts = []
    max_i = max(2, int(round(clamp(scan_u, 0.0, 1.0) * (n_f - 1))))
    spike_excess = max(0.0, peak_600_db - 32.0)
    for i in range(max_i + 1):
        u_f = i / (n_f - 1)
        f_mhz = 30.0 + u_f * 970.0
        noise_fl = 28.0 + 3.2 * math.sin(i * 1.9) + 1.8 * math.cos(i * 4.7)
        # Main 600 MHz parallel-plate cavity resonance + 300/900 MHz harmonics!
        p600 = spike_excess * math.exp(-((f_mhz - 600.0) / 24.0) ** 2)
        p300 = spike_excess * 0.48 * math.exp(-((f_mhz - 300.0) / 22.0) ** 2)
        p900 = spike_excess * 0.40 * math.exp(-((f_mhz - 880.0) / 26.0) ** 2)
        db_v = noise_fl + p600 + p300 + p900
        pts.append((px0 + 12 + u_f * (pw - 24), db_to_y(db_v)))
    if len(pts) >= 2:
        draw.line(pts, fill=(*col, int(246 * alpha)), width=3)
        glow_polyline(gdraw, pts, col, width=8, strength=0.32 * alpha)
        if scan_u < 0.99:
            sx = pts[-1][0]
            draw.line([(sx, py0 + 24), (sx, py1 - 12)], fill=(*C_WHITE, int(130 * alpha)), width=1)

    # Mark 600 MHz peak once scan passes it!
    if scan_u > 0.59:
        u600 = (600.0 - 30.0) / 970.0
        x600 = px0 + 12 + u600 * (pw - 24)
        y600 = db_to_y(peak_600_db)
        draw.ellipse((x600 - 6, y600 - 6, x600 + 6, y600 + 6), fill=(*C_WHITE, int(252 * alpha)), outline=(*col, int(252 * alpha)), width=2)
        glow_circle(gdraw, x600, y600, 20, col, 0.45 * alpha)
        m_txt = f"600 MHz: {peak_600_db:4.1f}"
        draw.rounded_rectangle((x600 - 72, max(py0 + 24, y600 - 36), x600 + 72, max(py0 + 48, y600 - 12)), radius=6,
                               fill=(*C_PANEL, int(240 * alpha)), outline=(*col, int(230 * alpha)), width=1)
        draw.text((x600 - 62, max(py0 + 28, y600 - 32)), m_txt, font=fonts["card_xs"], fill=(*col, int(252 * alpha)))

    # Bottom 3 metrics
    ry = y0 + 286
    margin = peak_600_db - 47.0
    m_str = f"+{margin:4.1f} dB" if margin > 0 else f"{margin:5.1f} dB"
    metrics = [
        ("PEAK @ 600M", f"{peak_600_db:4.1f} dB", col if scan_u > 0.58 else C_MUTED),
        ("FCC MARGIN",  m_str if scan_u > 0.58 else "SCAN...", col if scan_u > 0.58 else C_MUTED),
        ("CLASS B 3m",  "FAIL" if is_fail else ("PASS" if is_pass else "RUN"), col),
    ]
    mw = (x1 - x0 - 36) / 3.0
    for i, (ml, mv, mc) in enumerate(metrics):
        mx_i = x0 + 18 + i * mw
        draw.text((mx_i, ry), ml, font=fonts["card_xs"], fill=(*C_MUTED, int(218 * alpha)))
        draw.text((mx_i, ry + 20), mv, font=fonts["hud_val"], fill=(*mc, int(252 * alpha)))


def draw_brass_h_probe(draw, gdraw, px: float, py: float, hot_u: float, alpha: float = 1.0):
    """Realistic angled brass magnetic near-field H-loop EMC probe hovering over the PCB!"""
    if alpha <= 0.02:
        return
    # Circular shielded magnetic pickup loop tip right at (px, py)
    r_lp = 30.0
    col_ring = C_CRIMSON if hot_u > 0.55 else C_GOLD
    draw.ellipse((px - r_lp, py - r_lp * 0.72, px + r_lp, py + r_lp * 0.72),
                 outline=(226, 184, 88, int(250 * alpha)), width=5)
    draw.ellipse((px - r_lp + 5, py - r_lp * 0.72 + 4, px + r_lp - 5, py + r_lp * 0.72 - 4),
                 outline=(120, 92, 40, int(230 * alpha)), width=2)
    # Angled semi-rigid copper coaxial probe wand extending upper-right
    w0 = (px + r_lp * 0.70, py - r_lp * 0.48)
    w1 = (px + 188.0, py - 150.0)
    draw.line([w0, w1], fill=(182, 134, 62, int(248 * alpha)), width=12)
    draw.line([w0, w1], fill=(246, 212, 124, int(245 * alpha)), width=5)
    # Black ergonomic grip collar on upper wand
    g0 = (px + 115.0, py - 92.0)
    draw.line([g0, w1], fill=(26, 32, 42, int(250 * alpha)), width=20)
    draw.line([g0, w1], fill=(*col_ring, int(220 * alpha)), width=3)
    if hot_u > 0.15:
        glow_circle(gdraw, px, py, 44.0 + 38.0 * hot_u, C_CRIMSON, 0.52 * hot_u * alpha)


# -----------------------------------------------------------------------------
# ACT 2 & ACT 4 RIGHT HUD: LIVE TDR Z(t) IMPEDANCE SCOPE + EMI BAR!
# -----------------------------------------------------------------------------
def draw_tdr_emi_hud(draw, gdraw, fonts, l_nh: float, z_tdr: float, emi_db: float, title: str,
                     show_emi_bar: bool = False, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    is_pass = (z_tdr <= 54.0 and emi_db <= 47.0)
    col = C_EMERALD if is_pass else (C_AMBER if z_tdr <= 61.0 else C_CRIMSON)

    x0, y0, x1, y1 = 468, 118, 1036, 474
    draw.rounded_rectangle((x0, y0, x1, y1), radius=14,
                           fill=(*C_PANEL, int(238 * alpha)), outline=(*col, int(205 * alpha)), width=2)
    draw.text((x0 + 18, y0 + 12), f"TDR & EMI · {title}", font=fonts["hud_lbl"], fill=(*C_GOLD, int(242 * alpha)))

    st = "50 Ohm OK" if is_pass else ("BORDERLINE" if z_tdr <= 61.0 else "IMP SPIKE")
    sbg = (14, 60, 42, int(240 * alpha)) if is_pass else ((56, 36, 14, int(240 * alpha)) if z_tdr <= 61.0 else (78, 18, 28, int(240 * alpha)))
    draw.rounded_rectangle((x1 - 126, y0 + 8, x1 - 14, y0 + 34), radius=6, fill=sbg, outline=(*col, int(235 * alpha)), width=1)
    sw = draw.textlength(st, font=fonts["card_xs"])
    draw.text((x1 - 70 - sw * 0.5, y0 + 12), st, font=fonts["card_xs"], fill=(*col, int(252 * alpha)))

    # UPPER PLOT: Live TDR Impedance Profile Z(t) across L1 -> Via -> L4 (40..86 Ohm)
    px0, py0, px1, py1 = x0 + 18, y0 + 44, x1 - 18, y0 + 190
    pw, ph = px1 - px0, py1 - py0
    draw.rounded_rectangle((px0, py0, px1, py1), radius=8, fill=(5, 9, 16, int(238 * alpha)), outline=(34, 48, 68, int(195 * alpha)), width=1)
    draw.text((px0 + 10, py0 + 6), "TDR Z(t): 50 Ohm TARGET   VIA DISCONTINUITY", font=fonts["card_xs"], fill=(*C_MUTED, int(222 * alpha)))

    def z_to_y(zv):
        return py1 - 16 - clamp((zv - 40.0) / 46.0, 0.0, 1.0) * (ph - 42)

    y50 = z_to_y(50.0)
    for gx in range(px0 + 10, px1 - 10, 16):
        draw.line([(gx, y50), (min(gx + 8, px1 - 10), y50)], fill=(*C_CYAN, int(125 * alpha)), width=1)

    # Ghost 0-via 78 Ohm spike baseline for crystal-clear before/after comparison
    pts_g, pts_c = [], []
    n_p = 88
    for i in range(n_p):
        u = i / (n_p - 1)
        x = px0 + 10 + u * (pw - 20)
        # Inductive bump centered at u=0.50 (Signal Via transition!) + tiny capacitive pad dip flanking it
        bump = math.exp(-((u - 0.50) / 0.085) ** 2) - 0.08 * math.exp(-((u - 0.37) / 0.05) ** 2)
        zg = 50.0 + 28.2 * bump
        zc = 50.0 + (z_tdr - 50.0) * bump
        pts_g.append((x, z_to_y(zg)))
        pts_c.append((x, z_to_y(zc)))
    if z_tdr < 74.0:
        draw.line(pts_g, fill=(*C_CRIMSON, int(76 * alpha)), width=2)
    draw.line(pts_c, fill=(*col, int(248 * alpha)), width=3)
    glow_polyline(gdraw, pts_c, col, width=8, strength=0.32 * alpha)
    mx, my = pts_c[n_p // 2]
    draw.ellipse((mx - 5, my - 5, mx + 5, my + 5), fill=(*C_WHITE, int(252 * alpha)), outline=(*col, int(252 * alpha)), width=2)

    # LOWER PLOT: 600 MHz CISPR 32 3m Radiated Level vs 47.0 dBuV/m Class B Limit!
    qx0, qy0, qx1, qy1 = x0 + 18, y0 + 200, x1 - 18, y0 + 276
    draw.rounded_rectangle((qx0, qy0, qx1, qy1), radius=8, fill=(5, 9, 16, int(238 * alpha)), outline=(34, 48, 68, int(195 * alpha)), width=1)
    draw.text((qx0 + 10, qy0 + 6), f"600 MHz EMI (3m): {emi_db:4.1f} dBuV/m  (LIMIT 47.0)", font=fonts["card_xs"], fill=(*col, int(242 * alpha)))
    bx0, bx1, by0, by1 = qx0 + 12, qx1 - 12, qy0 + 34, qy1 - 14
    draw.rounded_rectangle((bx0, by0, bx1, by1), radius=6, fill=(20, 28, 42, int(238 * alpha)))
    u_bar = clamp((emi_db - 25.0) / 40.0, 0.04, 1.0)
    draw.rounded_rectangle((bx0, by0, bx0 + int(u_bar * (bx1 - bx0)), by1), radius=6, fill=(*col, int(242 * alpha)))
    # Vertical 47.0 dBuV/m FCC limit marker tick
    x_lim = bx0 + ((47.0 - 25.0) / 40.0) * (bx1 - bx0)
    draw.line([(x_lim, by0 - 5), (x_lim, by1 + 5)], fill=(*C_WHITE, int(245 * alpha)), width=2)

    # Bottom 3 live KPI readouts
    ry = y0 + 290
    metrics = [
        ("LOOP L_ret",  f"{l_nh:4.2f} nH",  col),
        ("VIA TDR Z",   f"{z_tdr:4.1f} Ohm", col),
        ("600 MHz EMI", f"{emi_db:4.1f} dB", C_EMERALD if emi_db <= 47.0 else C_CRIMSON),
    ]
    mw = (x1 - x0 - 36) / 3.0
    for i, (ml, mv, mc) in enumerate(metrics):
        mx_i = x0 + 18 + i * mw
        draw.text((mx_i, ry), ml, font=fonts["card_xs"], fill=(*C_MUTED, int(218 * alpha)))
        draw.text((mx_i, ry + 20), mv, font=fonts["hud_val"], fill=(*mc, int(252 * alpha)))


# -----------------------------------------------------------------------------
# ACT 2 LEFT PANEL: 4-LAYER EM SOLVER CONTROL
# -----------------------------------------------------------------------------
def draw_act2_solver_panel(draw, gdraw, fonts, pulse_on: bool, cavity_on: bool, l_nh: float, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    x0, y0, x1, y1 = 44, 174, 446, 474
    col = C_CRIMSON if cavity_on else C_CYAN
    draw.rounded_rectangle((x0, y0, x1, y1), radius=14,
                           fill=(*C_PANEL, int(238 * alpha)), outline=(*col, int(205 * alpha)), width=2)
    draw.text((x0 + 16, y0 + 12), "4-LAYER MAXWELL EM SOLVER", font=fonts["card_xs"], fill=(*C_GOLD, int(242 * alpha)))

    # Toggle 1: Inject 5 Gbps (70 ps) Edge
    draw.rounded_rectangle((x0 + 14, y0 + 40, x1 - 14, y0 + 96), radius=9,
                           fill=(14, 38, 48, int(238 * alpha)) if pulse_on else (16, 22, 34, int(230 * alpha)),
                           outline=(*(C_CYAN if pulse_on else C_MUTED), int(232 * alpha)), width=(2 if pulse_on else 1))
    draw.text((x0 + 24, y0 + 48), "1. INJECT 5 Gbps (70 ps)", font=fonts["card_xs"], fill=(*C_WHITE, int(248 * alpha)))
    draw.text((x0 + 24, y0 + 69), "f_knee = 5.0 GHz · L1->L4", font=fonts["card_xs"], fill=(*C_CYAN, int(240 * alpha)))
    draw_toggle_pill(draw, x1 - 76, y0 + 55, 50, 26, 1.0 if pulse_on else 0.0, C_CYAN, C_MUTED, alpha)

    # Toggle 2: Parallel-Plate Cavity Wave Overlay
    draw.rounded_rectangle((x0 + 14, y0 + 106, x1 - 14, y0 + 162), radius=9,
                           fill=(64, 18, 28, int(238 * alpha)) if cavity_on else (16, 22, 34, int(230 * alpha)),
                           outline=(*(C_CRIMSON if cavity_on else C_MUTED), int(232 * alpha)), width=(2 if cavity_on else 1))
    draw.text((x0 + 24, y0 + 114), "2. CAVITY WAVE E_z(r,t)", font=fonts["card_xs"], fill=(*C_WHITE, int(248 * alpha)))
    draw.text((x0 + 24, y0 + 135), "47 mil FR-4 CORE RADIATING!", font=fonts["card_xs"], fill=(*(C_CRIMSON if cavity_on else C_MUTED), int(245 * alpha)))
    draw_toggle_pill(draw, x1 - 76, y0 + 121, 50, 26, 1.0 if cavity_on else 0.0, C_CRIMSON, C_MUTED, alpha)

    # Stackup summary card
    draw.rounded_rectangle((x0 + 14, y0 + 174, x1 - 14, y1 - 14), radius=9,
                           fill=(7, 12, 20, int(238 * alpha)), outline=(40, 56, 78, int(200 * alpha)), width=1)
    draw.text((x0 + 24, y0 + 183), "STACKUP: 62 mil FR-4 (Er=4.2)", font=fonts["card_xs"], fill=(*C_GOLD, int(235 * alpha)))
    draw.text((x0 + 24, y0 + 206), "L1/L4: 50 Ohm MICROSTRIP", font=fonts["card_xs"], fill=(*C_CYAN, int(238 * alpha)))
    draw.text((x0 + 24, y0 + 228), "L2/L3: GND PLANES (0 VIAS!)", font=fonts["card_xs"], fill=(*C_AMBER, int(240 * alpha)))
    draw.text((x0 + 24, y0 + 250), f"RETURN DETOUR: L = {l_nh:4.2f} nH", font=fonts["card_xs"], fill=(*C_CRIMSON, int(248 * alpha)))


# -----------------------------------------------------------------------------
# ACT 3 HUDs: SPLIT-NET WORKBENCH (GND / +3.3V PWR) + |Z_bridge(f)| BODE PLOT!
# -----------------------------------------------------------------------------
def draw_act3_splitnet_panel(draw, gdraw, fonts, short_tested: bool, cap_on: bool, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    x0, y0, x1, y1 = 44, 174, 446, 474
    col = C_EMERALD if cap_on else (C_CRIMSON if short_tested else C_AMBER)
    draw.rounded_rectangle((x0, y0, x1, y1), radius=14,
                           fill=(*C_PANEL, int(238 * alpha)), outline=(*col, int(205 * alpha)), width=2)
    draw.text((x0 + 16, y0 + 12), "SPLIT-NET TRAP: GND <-> +3.3V", font=fonts["card_xs"], fill=(*C_GOLD, int(242 * alpha)))

    # Plane net readout
    draw.rounded_rectangle((x0 + 14, y0 + 40, x1 - 14, y0 + 84), radius=8,
                           fill=(14, 22, 34, int(236 * alpha)), outline=(50, 66, 90, int(200 * alpha)), width=1)
    draw.text((x0 + 24, y0 + 46), "L2: GND (0.0 V)  |  L3: +3.3 V", font=fonts["card_xs"], fill=(*C_AMBER, int(248 * alpha)))
    draw.text((x0 + 24, y0 + 64), "DIFFERENT DC NETS — NO DIRECT VIA!", font=fonts["card_xs"], fill=(*C_MUTED, int(225 * alpha)))

    # Button 1: Try Copper Via -> SHORT BLOCKED!
    b1_bg = (82, 16, 26, int(245 * alpha)) if short_tested else (18, 26, 40, int(232 * alpha))
    b1_bd = C_CRIMSON if short_tested else C_MUTED
    draw.rounded_rectangle((x0 + 14, y0 + 94, x1 - 14, y0 + 158), radius=9,
                           fill=b1_bg, outline=(*b1_bd, int(238 * alpha)), width=(2 if short_tested else 1))
    draw.text((x0 + 24, y0 + 102), "1. DROP COPPER VIA (L2->L3)", font=fonts["card_xs"], fill=(*C_WHITE, int(248 * alpha)))
    st1 = "BLOCKED! DEAD DC SHORT!" if short_tested else "TEST DIRECT COPPER BRIDGE"
    draw.text((x0 + 24, y0 + 126), st1, font=fonts["card_xs"], fill=(*b1_bd, int(252 * alpha)))

    # Button 2: Place 0402 10 nF Stitching Capacitor!
    b2_bg = (14, 54, 42, int(242 * alpha)) if cap_on else (18, 26, 40, int(232 * alpha))
    b2_bd = C_EMERALD if cap_on else C_CYAN
    draw.rounded_rectangle((x0 + 14, y0 + 168, x1 - 14, y0 + 242), radius=9,
                           fill=b2_bg, outline=(*b2_bd, int(238 * alpha)), width=(2 if cap_on else 1))
    draw.text((x0 + 24, y0 + 176), "2. PLACE 0402 10 nF CAP", font=fonts["card_xs"], fill=(*C_WHITE, int(248 * alpha)))
    draw.text((x0 + 24, y0 + 198), "ESL = 0.45 nH · SHORT VIAS", font=fonts["card_xs"], fill=(*(C_EMERALD if cap_on else C_CYAN), int(242 * alpha)))
    draw.text((x0 + 24, y0 + 219), "AC BRIDGE ACTIVE (-14 dB!)" if cap_on else "CLICK TO PLACE MLCC BRIDGE",
              font=fonts["card_xs"], fill=(*(C_GOLD if cap_on else C_MUTED), int(245 * alpha)))
    draw_toggle_pill(draw, x1 - 74, y0 + 188, 48, 25, 1.0 if cap_on else 0.0, C_EMERALD, C_MUTED, alpha)

    # Footer note: GND-to-GND still wins > 1 GHz!
    ft = "NOTE: GND-TO-GND WINS > 1 GHz" if cap_on else "AC RETURN NEEDS CAPACITIVE BRIDGE"
    draw.rounded_rectangle((x0 + 14, y0 + 252, x1 - 14, y1 - 12), radius=7,
                           fill=(10, 16, 26, int(240 * alpha)), outline=(*(C_GOLD if cap_on else C_AMBER), int(210 * alpha)), width=1)
    fw = draw.textlength(ft, font=fonts["card_xs"])
    draw.text(((x0 + x1 - fw) * 0.5, y0 + 261), ft, font=fonts["card_xs"], fill=(*(C_GOLD if cap_on else C_AMBER), int(248 * alpha)))


def draw_act3_bode_hud(draw, gdraw, fonts, cap_u: float, alpha: float = 1.0):
    """Top-right Live Bridge Impedance |Z_bridge(f)| (1 MHz – 5 GHz) Bode Comparison!"""
    if alpha <= 0.01:
        return
    col = C_EMERALD if cap_u > 0.5 else C_CRIMSON
    x0, y0, x1, y1 = 468, 118, 1036, 474
    draw.rounded_rectangle((x0, y0, x1, y1), radius=14,
                           fill=(*C_PANEL, int(238 * alpha)), outline=(*col, int(205 * alpha)), width=2)
    draw.text((x0 + 18, y0 + 12), "RETURN BRIDGE |Z(f)| · 1M - 5G", font=fonts["hud_lbl"], fill=(*C_GOLD, int(242 * alpha)))

    st = "CAP OK" if cap_u > 0.5 else "OPEN!"
    sbg = (14, 60, 42, int(240 * alpha)) if cap_u > 0.5 else (78, 18, 28, int(240 * alpha))
    draw.rounded_rectangle((x1 - 104, y0 + 8, x1 - 14, y0 + 34), radius=6, fill=sbg, outline=(*col, int(235 * alpha)), width=1)
    sw = draw.textlength(st, font=fonts["card_xs"])
    draw.text((x1 - 59 - sw * 0.5, y0 + 12), st, font=fonts["card_xs"], fill=(*col, int(252 * alpha)))

    px0, py0, px1, py1 = x0 + 18, y0 + 44, x1 - 18, y0 + 270
    pw, ph = px1 - px0, py1 - py0
    draw.rounded_rectangle((px0, py0, px1, py1), radius=8, fill=(5, 9, 16, int(238 * alpha)), outline=(34, 48, 68, int(195 * alpha)), width=1)
    draw.text((px0 + 10, py0 + 6), "LOG |Z(f)|: NO CAP (RED)  0402 CAP (GRN)  GND VIA (CYN)", font=fonts["card_xs"], fill=(*C_MUTED, int(218 * alpha)))

    # Log-log grid: f in [1 MHz .. 5000 MHz], Z in [0.05 .. 100 Ohm]
    lf0, lf1 = math.log10(1.0), math.log10(5000.0)
    lz0, lz1 = math.log10(0.05), math.log10(120.0)

    def pt_bode(f_m, z_v):
        ux = (math.log10(max(1.0, f_m)) - lf0) / (lf1 - lf0)
        uy = clamp((math.log10(max(0.05, z_v)) - lz0) / (lz1 - lz0), 0.0, 1.0)
        return (px0 + 12 + ux * (pw - 24), py1 - 16 - uy * (ph - 46))

    fs = np.logspace(0.0, math.log10(5000.0), 80)
    pts_no  = [pt_bode(float(f), bridge_impedance_ohm(float(f), "no_bridge")) for f in fs]
    pts_cap = [pt_bode(float(f), bridge_impedance_ohm(float(f), "cap_0402"))  for f in fs]
    pts_gnd = [pt_bode(float(f), bridge_impedance_ohm(float(f), "gnd_vias"))  for f in fs]

    # Reference GND-to-GND ideal curve (cyan)
    draw.line(pts_gnd, fill=(*C_CYAN, int(175 * alpha)), width=2)
    # No-bridge crimson curve
    draw.line(pts_no, fill=(*C_CRIMSON, int((85 if cap_u > 0.5 else 245) * alpha)), width=(2 if cap_u > 0.5 else 3))
    # 0402 10 nF Capacitor V-curve (fades in brightly when dropped!)
    if cap_u > 0.05:
        draw.line(pts_cap, fill=(*C_EMERALD, int(248 * cap_u * alpha)), width=3)
        glow_polyline(gdraw, pts_cap, C_EMERALD, width=8, strength=0.32 * cap_u * alpha)
        # SRF marker at 75 MHz
        srf_p = pt_bode(75.0, bridge_impedance_ohm(75.0, "cap_0402"))
        draw.ellipse((srf_p[0] - 5, srf_p[1] - 5, srf_p[0] + 5, srf_p[1] + 5), fill=(*C_WHITE, int(250 * cap_u * alpha)), outline=(*C_EMERALD, int(250 * cap_u * alpha)), width=2)
        draw.text((srf_p[0] - 32, srf_p[1] - 24), "SRF 75M", font=fonts["card_xs"], fill=(*C_EMERALD, int(245 * cap_u * alpha)))

    # Bottom 3 metrics at 600 MHz
    ry = y0 + 286
    z600 = lerp(bridge_impedance_ohm(600.0, "no_bridge"), bridge_impedance_ohm(600.0, "cap_0402"), cap_u)
    metrics = [
        ("|Z| @ 600M", f"{z600:4.1f} Ohm", col),
        ("CAP ESL",    "0.45 nH" if cap_u > 0.5 else "NONE", C_EMERALD if cap_u > 0.5 else C_CRIMSON),
        ("EMI DROP",   "-14 dB" if cap_u > 0.5 else "0 dB", C_GOLD if cap_u > 0.5 else C_CRIMSON),
    ]
    mw = (x1 - x0 - 36) / 3.0
    for i, (ml, mv, mc) in enumerate(metrics):
        mx_i = x0 + 18 + i * mw
        draw.text((mx_i, ry), ml, font=fonts["card_xs"], fill=(*C_MUTED, int(218 * alpha)))
        draw.text((mx_i, ry + 20), mv, font=fonts["hud_val"], fill=(*mc, int(252 * alpha)))


# -----------------------------------------------------------------------------
# ACT 4 LEFT PANEL: INTERACTIVE 3-STEP RETURN-VIA STUDIO + LIVE SPACING SLIDER!
# -----------------------------------------------------------------------------
def draw_act4_studio_panel(draw, gdraw, fonts, v1_u: float, v2_u: float, spacing_mils: float, cal_mode: bool, alpha: float = 1.0):
    if alpha <= 0.01:
        return (100.0, 390.0)
    x0, y0, x1, y1 = 44, 174, 446, 474
    is_tight = (v2_u > 0.5 and spacing_mils <= 45.0)
    col = C_EMERALD if is_tight else (C_AMBER if v1_u > 0.5 else C_CRIMSON)
    draw.rounded_rectangle((x0, y0, x1, y1), radius=14,
                           fill=(*C_PANEL, int(238 * alpha)), outline=(*col, int(205 * alpha)), width=2)
    draw.text((x0 + 16, y0 + 12), "RETURN-VIA PLACEMENT STUDIO", font=fonts["card_xs"], fill=(*C_GOLD, int(242 * alpha)))

    # Toggle 1: Add 1st GND Return Via
    draw.rounded_rectangle((x0 + 14, y0 + 38, x1 - 14, y0 + 90), radius=9,
                           fill=(14, 42, 36, int(238 * alpha)) if v1_u > 0.5 else (16, 22, 34, int(230 * alpha)),
                           outline=(*(C_EMERALD if v1_u > 0.5 else C_MUTED), int(232 * alpha)), width=(2 if v1_u > 0.5 else 1))
    draw.text((x0 + 24, y0 + 45), "1. +1 GND RETURN VIA", font=fonts["card_xs"], fill=(*C_WHITE, int(248 * alpha)))
    draw.text((x0 + 24, y0 + 65), "L_ret: 0.68 nH (-11 dB)" if v1_u > 0.5 else "0 VIAS (2.95 nH LOOP)",
              font=fonts["card_xs"], fill=(*(C_EMERALD if v1_u > 0.5 else C_CRIMSON), int(248 * alpha)))
    draw_toggle_pill(draw, x1 - 74, y0 + 52, 48, 25, v1_u, C_EMERALD, C_CRIMSON, alpha)

    # Toggle 2: Add 2nd Symmetric GND Return Via
    draw.rounded_rectangle((x0 + 14, y0 + 98, x1 - 14, y0 + 150), radius=9,
                           fill=(14, 42, 46, int(238 * alpha)) if v2_u > 0.5 else (16, 22, 34, int(230 * alpha)),
                           outline=(*(C_CYAN if v2_u > 0.5 else C_MUTED), int(232 * alpha)), width=(2 if v2_u > 0.5 else 1))
    draw.text((x0 + 24, y0 + 105), "2. +2nd SYMMETRIC VIA", font=fonts["card_xs"], fill=(*C_WHITE, int(248 * alpha)))
    draw.text((x0 + 24, y0 + 125), "MINI COAX SHIELD (0.38 nH)" if v2_u > 0.5 else "UNBALANCED SINGLE VIA",
              font=fonts["card_xs"], fill=(*(C_CYAN if v2_u > 0.5 else C_MUTED), int(248 * alpha)))
    draw_toggle_pill(draw, x1 - 74, y0 + 112, 48, 25, v2_u, C_CYAN, C_MUTED, alpha)

    # Live Draggable VIA SPACING Slider (30 mil .. 180 mil / 0.75 .. 4.5 mm)!
    sp_col = C_EMERALD if spacing_mils <= 45.0 else (C_AMBER if spacing_mils <= 95.0 else C_CRIMSON)
    sp_mm = spacing_mils * 0.0254
    draw.text((x0 + 18, y0 + 162), f"3. VIA SPACING: {spacing_mils:3.0f} mil ({sp_mm:3.2f} mm)", font=fonts["card_xs"], fill=(*sp_col, int(252 * alpha)))
    sx0, sx1, sy_bar = x0 + 22, x1 - 22, y0 + 196
    draw.rounded_rectangle((sx0, sy_bar - 5, sx1, sy_bar + 5), radius=5, fill=(28, 38, 56, int(238 * alpha)))
    u_sp = clamp((spacing_mils - 30.0) / 150.0, 0.0, 1.0)
    kx = sx0 + u_sp * (sx1 - sx0)
    draw.rounded_rectangle((sx0, sy_bar - 5, max(sx0 + 8, kx), sy_bar + 5), radius=5, fill=(*sp_col, int(245 * alpha)))
    draw.ellipse((kx - 10, sy_bar - 10, kx + 10, sy_bar + 10), fill=(*C_WHITE, int(252 * alpha)), outline=(*sp_col, int(252 * alpha)), width=2)
    glow_circle(gdraw, kx, sy_bar, 22, sp_col, 0.45 * alpha)
    draw.text((sx0, y0 + 210), "30 mil (<lambda/20)", font=fonts["card_xs"], fill=(*C_EMERALD, int(228 * alpha)))
    draw.text((sx1 - 92, y0 + 210), "180 mil!", font=fonts["card_xs"], fill=(*C_CRIMSON, int(228 * alpha)))

    # Step 4 Button: Compare Real PCB Optical Caliper!
    by0, by1 = y0 + 240, y1 - 14
    bcol = C_EMERALD if cal_mode else (C_GOLD if is_tight else C_MUTED)
    bfill = (14, 60, 42, int(242 * alpha)) if cal_mode else (20, 32, 48, int(235 * alpha))
    draw.rounded_rectangle((x0 + 14, by0, x1 - 14, by1), radius=9,
                           fill=bfill, outline=(*bcol, int(238 * alpha)), width=(2 if (cal_mode or is_tight) else 1))
    btxt = "REAL PCB CALIPER · -19.2 dB PASS" if cal_mode else "4. COMPARE REAL PCB LAYOUT"
    bw = draw.textlength(btxt, font=fonts["card_xs"])
    draw.text(((x0 + x1 - bw) * 0.5, by0 + 13), btxt, font=fonts["card_xs"], fill=(*bcol, int(252 * alpha)))
    return (kx, sy_bar)


# -----------------------------------------------------------------------------
# GLOBAL CHROME, SUBTITLES (100% SYNCED TO voice-00), RULE CARD & SONAR OUTRO
# -----------------------------------------------------------------------------
def draw_bokeh(draw, gdraw, t: float, col):
    for bx0, by0, vx, vy, r in _BOKEH_SEEDS:
        bx = (bx0 + vx * t) % W
        by = (by0 + vy * t) % H
        if 540 < by < 1340:
            continue
        al = int(26 + 18 * math.sin(t * 1.4 + bx0 * 0.02))
        draw.ellipse((bx - r, by - r, bx + r, by + r), fill=(*col, al))
        glow_circle(gdraw, bx, by, r * 2.6, col, 0.08)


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
    glow_circle(gdraw, kx, py, 18, accent_col, 0.50)

    cx, cy = 62, 66
    draw.ellipse((cx - 13, cy - 13, cx + 13, cy + 13), outline=(*C_GOLD, 245), width=3)
    draw.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), fill=(*C_GOLD, 255))
    glow_circle(gdraw, cx, cy, 22, C_GOLD, 0.32)
    draw.text((86, 46), "SMTINSIDER", font=fonts["brand"], fill=(*C_WHITE, 250))
    draw.text((88, 86), "HIGH-SPEED SI / EMC · RETURN VIAS", font=fonts["tag"], fill=(*C_GOLD, 232))


SUBTITLES = [
    # Act 1 (0.10 .. 27.12 s)
    (0.15,   8.00, [("Your 4-layer board works flawlessly on the bench —\n", C_WHITE), ("50 Ohm traces, ", C_CYAN), ("clean power rails, zero errors.", C_EMERALD)]),
    (8.15,  16.50, [("Then in the EMC chamber, a ", C_WHITE), ("600 MHz spike\n", C_CRIMSON), ("blows ", C_WHITE), ("+12 dB over the FCC Class B limit!", C_CRIMSON)]),
    (16.65, 27.05, [("Your near-field H-probe finds the hotspot —\n", C_WHITE), ("one innocent signal via ", C_AMBER), ("missing its ground return via.", C_CRIMSON)]),
    # Act 2 (27.95 .. 76.15 s)
    (28.05, 38.60, [("At ", C_WHITE), ("5 Gbps (70 ps edge), ", C_CYAN), ("return current hugs the\nreference plane directly beneath your trace.", C_AMBER)]),
    (38.75, 48.80, [("When the signal drops ", C_WHITE), ("L1 -> L4 through a via,\n", C_CYAN), ("its return current on L2 hits the ", C_WHITE), ("FR-4 core wall.", C_CRIMSON)]),
    (48.95, 61.20, [("With no copper bridge to L3, displacement current\nspreads radially — ", C_WHITE), ("a parallel-plate cavity antenna!", C_CRIMSON)]),
    (61.35, 76.05, [("Loop inductance jumps to ", C_WHITE), ("~3 nH, ", C_CRIMSON), ("via impedance\nspikes to ", C_WHITE), ("78 Ohm, ", C_AMBER), ("and EMI sprays off board edges.", C_CRIMSON)]),
    # Act 3 (77.00 .. 108.89 s)
    (77.10, 84.00, [("The classic trap: what if ", C_WHITE), ("L2 is GND ", C_CYAN), ("and\n", C_WHITE), ("L3 is a +3.3V power plane?", C_AMBER)]),
    (84.15, 90.20, [("You cannot drop a copper via between\ndifferent DC nets — ", C_WHITE), ("that's a dead short!", C_CRIMSON)]),
    (90.35, 100.80, [("Place a low-ESL ", C_WHITE), ("0402 10 nF stitching cap\n", C_EMERALD), ("beside the signal via with short vias to both planes.", C_WHITE)]),
    (100.95, 108.80, [("It bridges high-frequency AC return current —\nthough ", C_WHITE), ("GND-to-GND still wins above 1 GHz.", C_GOLD)]),
    # Act 4 (109.70 .. 161.19 s)
    (109.80, 124.20, [("Drop ", C_WHITE), ("1 GND return via ", C_EMERALD), ("beside the signal via:\ninductance drops ", C_WHITE), ("3 -> 0.7 nH ", C_GOLD), ("and EMI falls ", C_WHITE), ("-11 dB!", C_EMERALD)]),
    (124.35, 136.60, [("Add a ", C_WHITE), ("2nd symmetric GND via ", C_CYAN), ("for a mini coax\nshield: ", C_WHITE), ("0.4 nH ", C_EMERALD), ("and a flat ", C_WHITE), ("51 Ohm TDR!", C_GOLD)]),
    (136.75, 150.40, [("Keep return vias tight — ", C_WHITE), ("within 30 mil (<lambda/20) —\n", C_EMERALD), ("pushing them 4 mm away brings the ", C_WHITE), ("EMI spike back!", C_CRIMSON)]),
    (150.55, 161.10, [("With tight twin flanking vias, that 600 MHz\nfailure drops ", C_WHITE), ("19 dB below the FCC limit!", C_EMERALD)]),
    # Act 5 (162.00 .. 179.35 s)
    (162.10, 170.80, [("The high-speed PCB law: current always flows in\na closed loop — ", C_WHITE), ("bridge every layer transition!", C_GOLD)]),
    (170.95, 179.30, [("Pair signal vias with ", C_WHITE), ("tight symmetric GND vias\n", C_EMERALD), ("or a ", C_WHITE), ("low-ESL cap. ", C_CYAN), ("Follow ", C_WHITE), ("SMT Insider.", C_GOLD)]),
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


def draw_rule_card(draw, gdraw, fonts, t: float, alpha: float = 1.0):
    a_card = smoothstep(162.10, 162.90, t) * (1.0 - smoothstep(T_OUTRO_0 - 0.35, T_OUTRO_0 + 0.15, t)) * alpha
    if a_card <= 0.01:
        return
    x0, y0, x1, y1 = 56, 176, W - 56, 684
    draw.rounded_rectangle((x0, y0, x1, y1), radius=18,
                           fill=(9, 14, 24, int(242 * a_card)), outline=(*C_GOLD, int(225 * a_card)), width=2)
    glow_line(gdraw, (x0 + 40, y0), (x1 - 40, y0), C_GOLD, width=10, strength=0.26 * a_card)

    sw_u = ((t - 162.5) * 0.36) % 1.4
    if sw_u < 1.0:
        sx = x0 + sw_u * (x1 - x0)
        draw.polygon([(sx - 40, y0 + 4), (sx + 28, y0 + 4), (sx - 56, y1 - 4), (sx - 124, y1 - 4)],
                     fill=(246, 214, 128, int(26 * a_card)))

    draw.rectangle((x0 + 26, y0 + 24, x0 + 32, y0 + 112), fill=(*C_GOLD, int(248 * a_card)))
    draw.text((x0 + 48, y0 + 24), "DESIGN RULE · HIGH-SPEED RETURN VIAS (IPC-2141)", font=fonts["card_xs"], fill=(*C_GOLD, int(240 * a_card)))
    draw.text((x0 + 48, y0 + 54), "Close Every Return Loop", font=fonts["rule_h"], fill=(*C_WHITE, int(252 * a_card)))

    bullets = [
        (163.10, "Place 2 symmetric GND vias beside every fast signal via"),
        (164.90, "Keep spacing tight: <= 30 mil (0.8 mm) or < lambda/20"),
        (166.70, "For GND <-> Power plane jumps, add 0402 10 nF cap"),
        (168.50, "Prefer GND-to-GND reference stackups above 1 GHz"),
    ]
    by = y0 + 144
    for bt, txt in bullets:
        ab = smoothstep(bt, bt + 0.45, t) * a_card
        if ab > 0.01:
            dx_in = (1.0 - ease_out_back(ab)) * 18.0
            draw.ellipse((x0 + 46 + dx_in, by + 9, x0 + 58 + dx_in, by + 21), fill=(*C_EMERALD, int(250 * ab)))
            draw.text((x0 + 74 + dx_in, by), txt, font=fonts["rule_b"], fill=(*C_WHITE, int(246 * ab)))
        by += 54

    draw.rounded_rectangle((x0 + 34, y1 - 86, x1 - 34, y1 - 24), radius=10,
                           fill=(18, 28, 44, int(238 * a_card)), outline=(*C_CYAN, int(195 * a_card)), width=1)
    ft = "TWIN GND VIAS (<=30 mil) -> 0.38 nH · 51 Ohm · -19 dB EMI"
    fw = draw.textlength(ft, font=fonts["rule_m"])
    draw.text(((x0 + x1 - fw) * 0.5, y1 - 68), ft, font=fonts["rule_m"], fill=(*C_GOLD, int(250 * a_card)))


def draw_centered_outro(draw, gdraw, fonts, t: float):
    if t < T_OUTRO_0 - 0.15:
        return
    a = smoothstep(T_OUTRO_0, T_OUTRO_0 + 0.65, t) * (1.0 - smoothstep(DURATION - 0.45, DURATION, t))
    if a <= 0.01:
        return
    draw.rectangle((0, 0, W, H), fill=(4, 7, 13, int(218 * a)))
    cx, cy = W * 0.5, H * 0.46
    for i in range(4):
        u_r = ((t - T_OUTRO_0) * 0.55 + i * 0.25) % 1.0
        r = 36 + u_r * 380
        ra = (1.0 - u_r) * a
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(*C_GOLD, int(185 * ra)), width=2)
        glow_circle(gdraw, cx, cy, r * 0.5, C_GOLD, 0.12 * ra)
    draw.ellipse((cx - 46, cy - 46, cx + 46, cy + 46), outline=(*C_GOLD, int(250 * a)), width=4)
    draw.ellipse((cx - 16, cy - 16, cx + 16, cy + 16), fill=(*C_GOLD, int(255 * a)))
    glow_circle(gdraw, cx, cy, 88, C_GOLD, 0.48 * a)

    bw = draw.textlength("SMTINSIDER", font=fonts["outro_b"])
    draw.text((cx - bw * 0.5, cy + 74), "SMTINSIDER", font=fonts["outro_b"], fill=(*C_WHITE, int(252 * a)))
    sub = "PCB · SI / EMC · HARDWARE PHYSICS"
    sw = draw.textlength(sub, font=fonts["outro_s"])
    draw.text((cx - sw * 0.5, cy + 132), sub, font=fonts["outro_s"], fill=(*C_GOLD, int(238 * a)))
    cta = "FOLLOW FOR DEEP HARDWARE ENGINEERING"
    cw = draw.textlength(cta, font=fonts["card_xs"])
    draw.text((cx - cw * 0.5, cy + 178), cta, font=fonts["card_xs"], fill=(*C_CYAN, int(235 * a)))


# -----------------------------------------------------------------------------
# SHOT WORLD RENDERERS (ALL 5 INTERACTIVE TRUE-PHYSICS ACTS!)
# -----------------------------------------------------------------------------
def draw_stackup_layer_tags(draw, fonts, l3_is_pwr: bool, alpha: float = 1.0):
    """Crisp left-margin layer labels sitting cleanly outside bx0=108 (zero copper overlap!)."""
    if alpha <= 0.02:
        return
    tags = [
        (PBR_Y0 + 178, "L1 SIG",  C_CYAN),
        (PBR_Y0 + 237, "L2 GND",  C_GOLD),
        (PBR_Y0 + 463, "L3 +3.3V" if l3_is_pwr else "L3 GND", C_AMBER if l3_is_pwr else C_GOLD),
        (PBR_Y0 + 522, "L4 SIG",  C_CYAN),
    ]
    for ty, txt, tc in tags:
        tw = int(draw.textlength(txt, font=fonts["card_xs"])) + 12
        x1_t = 100
        x0_t = max(6, x1_t - tw)
        draw.rounded_rectangle((x0_t, ty - 12, x1_t, ty + 12), radius=5,
                               fill=(*C_PANEL, int(236 * alpha)), outline=(*tc, int(220 * alpha)), width=1)
        draw.text((x0_t + 6, ty - 8), txt, font=fonts["card_xs"], fill=(*tc, int(252 * alpha)))


def render_shot_world(shot_idx: int, t: float, scenes: dict, fonts: dict, vig: np.ndarray, hud_alpha: float = 1.0) -> Image.Image:
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov)
    glow_q = Image.new("RGBA", (W // 4, H // 4), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow_q)

    # -------------------------------------------------------------------------
    # SHOT 0 (ACT 1): EMC CHAMBER SPECTRUM + INTERACTIVE BRASS H-FIELD PROBE
    # -------------------------------------------------------------------------
    if shot_idx == 0:
        u = clamp(t / 27.55, 0.0, 1.0)
        zoom = 1.01 + 0.040 * smoothstep(0.0, 1.0, u)
        dx = -8.0 * math.sin(u * math.pi)
        dy = -6.0 * smoothstep(0.25, 0.90, u)
        base = cam_transform(scenes["s1_pcb"], zoom, dx, dy)

        scan_u = smoothstep(8.25, 12.20, t)
        probe_a = smoothstep(16.85, 17.50, t)
        p_via = pt_cam(537.0, 963.0, zoom, dx, dy)

        # Brass H-probe trajectory: starts over top processor (cool!), sweeps down right onto the bare signal via (HOT!)
        if t < 17.50:
            px, py = 460.0, 680.0
        elif t < 20.60:
            uu = smootherstep((t - 17.50) / 3.10)
            px = lerp(460.0, 290.0, uu)
            py = lerp(680.0, 810.0, uu)
        elif t < 22.40:
            uu = smootherstep((t - 20.60) / 1.80)
            px = lerp(290.0, p_via[0], uu)
            py = lerp(810.0, p_via[1], uu)
        else:
            px = p_via[0] + 10.0 * math.sin((t - 22.40) * 2.8)
            py = p_via[1] + 6.0 * math.cos((t - 22.40) * 3.4)

        dist_via = math.hypot(px - p_via[0], py - p_via[1])
        hot_u = clamp(1.0 - dist_via / 220.0, 0.0, 1.0) * probe_a
        probe_h_db = 31.4 + 49.8 * (hot_u ** 1.25)

        col1 = C_CRIMSON if t >= 10.60 else (C_AMBER if t >= 8.20 else C_EMERALD)
        draw_bokeh(draw, gdraw, t, col1)

        # Subtle calibrated EMI radiation contour rings erupting ONLY when H-probe approaches the bare via!
        if hot_u > 0.05:
            for ri in range(3):
                ru = ((t * 0.9 + ri * 0.33) % 1.0)
                rad = 48.0 + ru * 185.0
                ra = (1.0 - ru) * hot_u * hud_alpha
                draw.ellipse((p_via[0] - rad, p_via[1] - rad * 0.68, p_via[0] + rad, p_via[1] + rad * 0.68),
                             outline=(*C_CRIMSON, int(215 * ra)), width=3)
            glow_circle(gdraw, p_via[0], p_via[1], 115.0, C_CRIMSON, 0.38 * hot_u * hud_alpha)

        # Clean label pinned directly to the lone bare Signal Via!
        via_lbl = "HOTSPOT: 81.2 dBuA/m (0 GND VIAS!)" if hot_u > 0.72 else "L1->L4 SIGNAL VIA · 0 RETURN VIAS"
        vl_c = C_CRIMSON if hot_u > 0.5 else C_GOLD
        vlw = int(draw.textlength(via_lbl, font=fonts["card_xs"])) + 26
        vx_p = clamp(p_via[0] - vlw * 0.5, 44, W - 44 - vlw)
        vy_p = p_via[1] + 92
        draw.rounded_rectangle((vx_p, vy_p, vx_p + vlw, vy_p + 34), radius=8,
                               fill=(*C_PANEL, int(238 * hud_alpha)), outline=(*vl_c, int(232 * hud_alpha)), width=2)
        draw.text((vx_p + 13, vy_p + 8), via_lbl, font=fonts["card_xs"], fill=(*vl_c, int(252 * hud_alpha)))

        # Draw physical brass H-field magnetic loop probe sweeping across PCB!
        if probe_a > 0.02:
            draw_brass_h_probe(draw, gdraw, px, py, hot_u, alpha=probe_a * hud_alpha)

        a0 = smoothstep(0.25, 0.85, t) * hud_alpha
        draw_layer_switcher(draw, gdraw, fonts, [("LAB BENCH", C_EMERALD), ("CISPR 32 3m", C_CRIMSON), ("H-FIELD PROBE", C_AMBER)],
                            2 if t >= 16.80 else (1 if t >= 8.20 else 0), alpha=a0)
        draw_act1_emc_panel(draw, gdraw, fonts, t, probe_h_db, alpha=a0)
        draw_cispr_spectrum_hud(draw, gdraw, fonts, scan_u, 59.4, "FCC CLASS B", alpha=a0)

        # Precision engineer cursor clicks [1] CISPR 32 Scan -> clicks [2] H-Probe -> guides probe over via!
        if t >= 18.20:
            cx1, cy1, cu1, pr1 = px + 148.0, py - 118.0, 0.0, True
        else:
            kf1 = [
                (0.00,  260.0, 240.0, None),
                (7.20,  230.0, 290.0, None),
                (8.20,  230.0, 300.0, 8.20),    # Click [1] Run CISPR 32 3m Scan!
                (15.50, 230.0, 300.0, None),
                (16.80, 230.0, 376.0, 16.80),   # Click [2] Sweep Near-Field H-Probe!
                (18.20, 560.0, 620.0, None),
            ]
            cx1, cy1, cu1, pr1 = cursor_path(t, kf1)
        draw_engineer_cursor(draw, gdraw, cx1, cy1, cu1, pr1, col1, alpha=a0)

        draw_sim_scrubber(draw, gdraw, fonts, "EMC 3m AUDIT", scan_u, 2.95, 78.2, 59.4 if scan_u > 0.58 else 32.0, col1, alpha=a0)
        return composite_glow_and_ov(base, ov, glow_q, vig)

    # -------------------------------------------------------------------------
    # SHOT 1 (ACT 2): LIVE 4-LAYER PBR VIA + PARALLEL-PLATE CAVITY EM SOLVER!
    # -------------------------------------------------------------------------
    if shot_idx == 1:
        u = clamp((t - 27.55) / (76.60 - 27.55), 0.0, 1.0)
        pulse_u = smoothstep(29.80, 30.80, t)
        cav_u   = smoothstep(47.20, 49.50, t)
        l_nh, z_tdr, emi_db, _ = return_via_physics(0.0, 30.0)
        z_live = lerp(50.0, z_tdr, smoothstep(47.50, 63.00, t))
        l_live = lerp(0.45, l_nh, smoothstep(47.50, 63.00, t))
        e_live = lerp(38.0, emi_db, smoothstep(47.50, 63.00, t))

        base = Image.new("RGB", (W, H), C_BG)
        pbr_im = scenes["pbr"].render(
            t=t,
            n_ret_vias=0,
            ret_via1_u=0.0,
            ret_via2_u=0.0,
            ret_dist_px=115.0,
            l3_is_pwr=False,
            cap_u=0.0,
            cavity_amp=cav_u,
            pulse_active=pulse_u,
        )
        base.paste(pbr_im, (0, PBR_Y0))

        col2 = C_CRIMSON if cav_u > 0.35 else C_CYAN
        draw_bokeh(draw, gdraw, t, col2)
        draw_stackup_layer_tags(draw, fonts, l3_is_pwr=False, alpha=hud_alpha)

        # Clean physical annotations pinned cleanly ABOVE & BELOW the 4-layer PCB (zero overlap!)
        if pulse_u > 0.2:
            a_p = pulse_u * hud_alpha
            draw.rounded_rectangle((110, 646, 472, 680), radius=7,
                                   fill=(10, 26, 38, int(238 * a_p)), outline=(*C_CYAN, int(230 * a_p)), width=1)
            draw.text((126, 655), "I_sig (5 Gbps): L1 -> VIA -> L4", font=fonts["card_xs"], fill=(*C_CYAN, int(252 * a_p)))
            draw.rounded_rectangle((596, 646, 988, 680), radius=7,
                                   fill=(36, 24, 10, int(238 * a_p)), outline=(*C_AMBER, int(230 * a_p)), width=1)
            draw.text((612, 655), "I_ret: HUGS L2/L3 (NO BRIDGE!)", font=fonts["card_xs"], fill=(*C_AMBER, int(252 * a_p)))

        if cav_u > 0.2:
            a_c = cav_u * hud_alpha
            draw.rounded_rectangle((222, 1252, 858, 1290), radius=8,
                                   fill=(68, 16, 26, int(242 * a_c)), outline=(*C_CRIMSON, int(235 * a_c)), width=2)
            draw.text((240, 1262), "47 mil FR-4 CORE -> PARALLEL-PLATE CAVITY ANTENNA!", font=fonts["card_xs"], fill=(*C_CRIMSON, int(252 * a_c)))

        a1 = smoothstep(27.95, 28.65, t) * hud_alpha
        tab2 = 2 if t >= 61.0 else (1 if t >= 47.2 else 0)
        draw_layer_switcher(draw, gdraw, fonts, [("70 ps EDGE", C_CYAN), ("CAVITY WAVE", C_CRIMSON), ("78 Ohm TDR", C_AMBER)], tab2, alpha=a1)
        draw_act2_solver_panel(draw, gdraw, fonts, pulse_u > 0.5, cav_u > 0.5, l_live, alpha=a1)
        draw_tdr_emi_hud(draw, gdraw, fonts, l_live, z_live, e_live, "0 RETURN VIAS", alpha=a1)
        kx_s, ky_s = draw_sim_scrubber(draw, gdraw, fonts, "EM CAVITY SOLVER", u, l_live, z_live, e_live, col2, alpha=a1)

        # Precision cursor clicks [1] Inject 70ps -> clicks [2] Cavity Wave -> drags phase scrubber!
        if 61.50 <= t <= 72.50:
            cx2, cy2, cu2, pr2 = kx_s, ky_s, 0.0, True
        else:
            kf2 = [
                (27.95, 280.0, 260.0, None),
                (29.80, 395.0, 242.0, 29.80),   # Click [1] Inject 5 Gbps (70 ps)!
                (45.80, 395.0, 242.0, None),
                (47.20, 395.0, 308.0, 47.20),   # Click [2] Cavity Wave E_z(r,t)!
                (56.00, 540.0, 880.0, None),    # Hover center anti-pad discontinuity!
                (61.50, 72.0 + ((61.50 - 27.55) / (76.60 - 27.55)) * 936.0, 1464.0, None),
                (72.50, 72.0 + ((72.50 - 27.55) / (76.60 - 27.55)) * 936.0, 1464.0, None),
                (76.40, 990.0, 905.0, None),    # Point at radiating open PCB edge!
            ]
            cx2, cy2, cu2, pr2 = cursor_path(t, kf2)
        draw_engineer_cursor(draw, gdraw, cx2, cy2, cu2, pr2, col2, alpha=a1)
        return composite_glow_and_ov(base, ov, glow_q, vig)

    # -------------------------------------------------------------------------
    # SHOT 2 (ACT 3): SPLIT-NET (L2 GND / L3 +3.3V) SHORT TRAP + 0402 10nF CAP!
    # -------------------------------------------------------------------------
    if shot_idx == 2:
        u = clamp((t - 76.60) / (109.30 - 76.60), 0.0, 1.0)
        short_tested = (t >= 84.20)
        short_flash = math.sin(math.pi * clamp((t - 84.25) / 1.45, 0.0, 1.0)) if (84.25 <= t <= 85.70) else 0.0
        cap_u = smoothstep(90.40, 92.20, t)
        cav_3 = lerp(0.95, 0.16, cap_u)

        base = Image.new("RGB", (W, H), C_BG)
        pbr_im = scenes["pbr"].render(
            t=t,
            n_ret_vias=0,
            ret_via1_u=0.0,
            ret_via2_u=0.0,
            ret_dist_px=115.0,
            l3_is_pwr=True,
            cap_u=cap_u,
            cavity_amp=cav_3,
            pulse_active=1.0,
            short_flash=short_flash,
        )
        base.paste(pbr_im, (0, PBR_Y0))

        col3 = C_EMERALD if cap_u > 0.5 else (C_CRIMSON if short_tested else C_AMBER)
        draw_bokeh(draw, gdraw, t, col3)
        draw_stackup_layer_tags(draw, fonts, l3_is_pwr=True, alpha=hud_alpha)

        # Short-circuit blocked warning badge right over L2-L3 gap when tested!
        if 84.25 <= t <= 89.80:
            a_sh = smoothstep(84.25, 84.60, t) * (1.0 - smoothstep(89.20, 89.80, t)) * hud_alpha
            draw.rounded_rectangle((196, 862, 502, 916), radius=9,
                                   fill=(88, 16, 26, int(246 * a_sh)), outline=(*C_CRIMSON, int(245 * a_sh)), width=2)
            draw.text((212, 870), "SHORT CIRCUIT BLOCKED!", font=fonts["card_xs"], fill=(*C_CRIMSON, int(252 * a_sh)))
            draw.text((212, 891), "CANNOT TIE GND TO +3.3V!", font=fonts["card_xs"], fill=(*C_WHITE, int(248 * a_sh)))

        # Clean 0402 10 nF Capacitor callout right above placed MLCC!
        if cap_u > 0.45:
            a_cp = smoothstep(0.45, 0.95, cap_u) * hud_alpha
            draw.rounded_rectangle((632, 608, 1020, 646), radius=8,
                                   fill=(10, 48, 34, int(242 * a_cp)), outline=(*C_EMERALD, int(238 * a_cp)), width=2)
            draw.text((648, 618), "0402 10 nF MLCC (0.45 nH ESL)", font=fonts["card_xs"], fill=(*C_EMERALD, int(252 * a_cp)))
            draw.line([(668, 646), (668, 666)], fill=(*C_EMERALD, int(215 * a_cp)), width=2)

            draw.rounded_rectangle((198, 1252, 882, 1290), radius=8,
                                   fill=(*C_PANEL, int(240 * a_cp)), outline=(*C_GOLD, int(225 * a_cp)), width=1)
            draw.text((218, 1262), "AC RETURN BRIDGED (-14 dB) · GND-TO-GND STILL WINS > 1 GHz", font=fonts["card_xs"], fill=(*C_GOLD, int(250 * a_cp)))

        a2 = smoothstep(77.00, 77.70, t) * hud_alpha
        tab3 = 2 if cap_u > 0.5 else (1 if short_tested else 0)
        draw_layer_switcher(draw, gdraw, fonts, [("GND/+3.3V", C_AMBER), ("SHORT TRAP", C_CRIMSON), ("0402 10nF CAP", C_EMERALD)], tab3, alpha=a2)
        draw_act3_splitnet_panel(draw, gdraw, fonts, short_tested, cap_u > 0.5, alpha=a2)
        draw_act3_bode_hud(draw, gdraw, fonts, cap_u, alpha=a2)

        kf3 = [
            (77.00,  260.0, 240.0, None),
            (84.20,  235.0, 300.0, 84.20),   # Click [1] Try Copper Via -> SHORT BLOCKED!
            (89.00,  235.0, 300.0, None),
            (90.40,  395.0, 375.0, 90.40),   # Click [2] Drop 0402 10 nF Stitching Cap!
            (95.00,  668.0, 690.0, None),    # Hover freshly soldered 0402 cap!
            (103.00, 780.0, 280.0, None),    # Point at Bode plot >1 GHz crossover!
            (109.10, 780.0, 280.0, None),
        ]
        cx3, cy3, cu3, pr3 = cursor_path(t, kf3)
        draw_engineer_cursor(draw, gdraw, cx3, cy3, cu3, pr3, col3, alpha=a2)

        draw_sim_scrubber(draw, gdraw, fonts, "SPLIT-NET BRIDGE", u,
                          lerp(2.95, 0.92, cap_u), lerp(78.2, 58.6, cap_u), lerp(59.4, 45.4, cap_u), col3, alpha=a2)
        return composite_glow_and_ov(base, ov, glow_q, vig)

    # -------------------------------------------------------------------------
    # SHOT 3 (ACT 4): INTERACTIVE 3-STEP RETURN-VIA STUDIO + 0.000px CALIPER!
    # -------------------------------------------------------------------------
    if shot_idx == 3:
        u = clamp((t - 109.30) / (161.60 - 109.30), 0.0, 1.0)

        # 4 INTERACTIVE STEPS IN EXACT LOCKSTEP WITH voice-00:
        #   Click 1 @ 115.20 s: [+1 GND Return Via]        -> L: 2.95->0.68 nH, EMI: -11 dB!
        #   Click 2 @ 124.80 s: [+2nd Symmetric GND Via]   -> Mini coax shield, L: 0.38 nH, TDR: 51.4 Ohm!
        #   Drag  3 @ 137.00..146.50 s: VIA SPACING slider pushed OUT 30->180 mil (137..141.5s, EMI returns!),
        #                               then dragged TIGHT back 180->30 mil (141.8..146.5s -> -19.2 dB PASS!)
        #   Click 4 @ 151.00 s: [4. COMPARE REAL PCB] -> Optical Caliper dragged across pixel-aligned rv_s2 vs rv_s4!
        v1_u = smoothstep(115.20, 116.80, t)
        v2_u = smoothstep(124.80, 126.40, t)

        if t < 137.00:
            spacing_mils = 30.0
        elif t < 141.50:
            spacing_mils = lerp(30.0, 180.0, smoothstep(137.00, 141.50, t))
        elif t < 146.50:
            spacing_mils = lerp(180.0, 30.0, smoothstep(141.80, 146.50, t))
        else:
            spacing_mils = 30.0

        cal_mode_u = smoothstep(151.05, 152.00, t)
        cal_drag_u = smoothstep(152.60, 156.80, t)
        cal_x = 120.0 + cal_drag_u * (W - 240.0)

        ret_dist_px = lerp(94.0, 276.0, clamp((spacing_mils - 30.0) / 150.0, 0.0, 1.0))
        l_nh, z_tdr, emi_db, cav_a = return_via_physics(v1_u + v2_u, spacing_mils)

        base_pbr = None
        if cal_mode_u < 0.995:
            base_pbr = Image.new("RGB", (W, H), C_BG)
            pbr_im = scenes["pbr"].render(
                t=t,
                n_ret_vias=int(round(v1_u + v2_u)),
                ret_via1_u=v1_u,
                ret_via2_u=v2_u,
                ret_dist_px=ret_dist_px,
                l3_is_pwr=False,
                cap_u=0.0,
                cavity_amp=cav_a,
                pulse_active=1.0,
            )
            base_pbr.paste(pbr_im, (0, PBR_Y0))

        base_cal = None
        if cal_mode_u > 0.005:
            im_bare = scenes["s2_bare"]
            im_twin = scenes["s4_twin"]
            if cal_drag_u <= 0.001:
                base_cal = im_bare.copy()
            elif cal_drag_u >= 0.999:
                base_cal = im_twin.copy()
            else:
                ab = np.asarray(im_bare, dtype=np.float32)
                at = np.asarray(im_twin, dtype=np.float32)
                xx_c = np.arange(W, dtype=np.float32)[None, :, None]
                mc = np.clip((cal_x - xx_c) / 3.0 + 0.5, 0.0, 1.0)
                base_cal = Image.fromarray(np.clip(at * mc + ab * (1.0 - mc), 0, 255).astype(np.uint8))

        if base_cal is None:
            base = base_pbr
        elif base_pbr is None:
            base = base_cal
        else:
            base = Image.fromarray(np.clip(
                np.asarray(base_pbr, dtype=np.float32) * (1.0 - cal_mode_u) +
                np.asarray(base_cal, dtype=np.float32) * cal_mode_u, 0, 255).astype(np.uint8))

        is_pass_4 = (v2_u > 0.5 and spacing_mils <= 45.0)
        col4 = C_EMERALD if is_pass_4 else (C_AMBER if (v1_u > 0.5 and spacing_mils <= 90.0) else C_CRIMSON)
        draw_bokeh(draw, gdraw, t, col4)

        if cal_mode_u < 0.5:
            a_p = (1.0 - cal_mode_u * 2.0) * hud_alpha
            draw_stackup_layer_tags(draw, fonts, l3_is_pwr=False, alpha=a_p)
            # Live top pitch dimension caliper right above the sliding GND return vias!
            if v1_u > 0.4:
                vx1_d = 540.0 - ret_dist_px
                vx2_d = 540.0 + ret_dist_px if v2_u > 0.4 else 540.0
                yc_d = PBR_Y0 + 114.0
                cc_d = C_EMERALD if spacing_mils <= 45.0 else (C_AMBER if spacing_mils <= 95.0 else C_CRIMSON)
                draw.line([(vx1_d, yc_d), (540.0, yc_d)], fill=(*cc_d, int(242 * a_p)), width=2)
                draw.line([(vx1_d, yc_d - 8), (vx1_d, yc_d + 16)], fill=(*cc_d, int(242 * a_p)), width=2)
                draw.line([(540.0, yc_d - 8), (540.0, yc_d + 16)], fill=(*cc_d, int(242 * a_p)), width=2)
                if v2_u > 0.4:
                    draw.line([(540.0, yc_d), (vx2_d, yc_d)], fill=(*cc_d, int(242 * a_p)), width=2)
                    draw.line([(vx2_d, yc_d - 8), (vx2_d, yc_d + 16)], fill=(*cc_d, int(242 * a_p)), width=2)
                sp_tag = f"r = {spacing_mils:3.0f} mil ({spacing_mils*0.0254:3.2f} mm) · " + ("TIGHT < lambda/20!" if spacing_mils <= 45.0 else "TOO FAR! CAVITY LEAKS!")
                stw = int(draw.textlength(sp_tag, font=fonts["card_xs"])) + 28
                draw.rounded_rectangle(((W - stw) * 0.5, yc_d - 42, (W + stw) * 0.5, yc_d - 8), radius=7,
                                       fill=(*C_PANEL, int(240 * a_p)), outline=(*cc_d, int(235 * a_p)), width=1)
                draw.text(((W - stw) * 0.5 + 14, yc_d - 33), sp_tag, font=fonts["card_xs"], fill=(*cc_d, int(252 * a_p)))

            # Live chamber footer strip
            if v2_u > 0.5 and spacing_mils <= 45.0:
                msg4 = "TWIN SYMMETRIC GND VIAS: 0.38 nH · 51.4 Ohm · -19.2 dB PASS!"
            elif spacing_mils > 90.0:
                msg4 = f"VIAS AT {spacing_mils:3.0f} mil (4.5 mm): LOOP RE-OPENS -> +7.6 dB EMI FAIL!"
            elif v1_u > 0.5:
                msg4 = "1 GND RETURN VIA: L_ret 2.95 -> 0.68 nH (-11 dB EMI DROP)"
            else:
                msg4 = "BASELINE: 0 RETURN VIAS · 2.95 nH LOOP · 59.4 dBuV/m FAIL"
            mw4 = int(draw.textlength(msg4, font=fonts["card_xs"])) + 32
            draw.rounded_rectangle(((W - mw4) * 0.5, 1252, (W + mw4) * 0.5, 1290), radius=8,
                                   fill=(*C_PANEL, int(242 * a_p)), outline=(*col4, int(232 * a_p)), width=2)
            draw.text(((W - mw4) * 0.5 + 16, 1262), msg4, font=fonts["card_xs"], fill=(*col4, int(252 * a_p)))
        else:
            # CLEAN CALIBRATED OPTICAL CALIPER ON PIXEL-ALIGNED REAL PCB PLATES (rv_s2 vs rv_s4)!
            a_c = smoothstep(0.5, 1.0, cal_mode_u) * hud_alpha
            if cal_drag_u < 0.995:
                draw.line([(cal_x, 496), (cal_x, 1385)], fill=(*C_WHITE, int(244 * a_c)), width=3)
                draw.ellipse((cal_x - 22, 940, cal_x + 22, 984), fill=(16, 26, 40, int(245 * a_c)), outline=(*C_EMERALD, int(248 * a_c)), width=3)
                draw.line([(cal_x - 8, 954), (cal_x - 8, 970)], fill=(*C_WHITE, int(245 * a_c)), width=2)
                draw.line([(cal_x + 8, 954), (cal_x + 8, 970)], fill=(*C_WHITE, int(245 * a_c)), width=2)
                if cal_x > 250:
                    draw.rounded_rectangle((cal_x - 242, 502, cal_x - 14, 534), radius=7,
                                           fill=(10, 48, 34, int(242 * a_c)), outline=(*C_EMERALD, int(238 * a_c)), width=1)
                    draw.text((cal_x - 228, 509), "TWIN GND VIAS · PASS", font=fonts["card_xs"], fill=(*C_EMERALD, int(252 * a_c)))
                if cal_x < W - 235:
                    draw.rounded_rectangle((cal_x + 14, 502, cal_x + 224, 534), radius=7,
                                           fill=(68, 16, 26, int(242 * a_c)), outline=(*C_CRIMSON, int(238 * a_c)), width=1)
                    draw.text((cal_x + 28, 509), "BARE VIA · +12 dB", font=fonts["card_xs"], fill=(*C_CRIMSON, int(252 * a_c)))

            # Precision pitch caliper showing 30 mil (0.75 mm) center-to-center spacing once revealed!
            a_rev = smoothstep(155.2, 156.8, t) * a_c
            if a_rev > 0.02:
                draw.line([(720, 646), (720, 962)], fill=(*C_EMERALD, int(240 * a_rev)), width=2)
                draw.line([(708, 646), (732, 646)], fill=(*C_EMERALD, int(240 * a_rev)), width=2)
                draw.line([(708, 962), (732, 962)], fill=(*C_EMERALD, int(240 * a_rev)), width=2)
                draw.rounded_rectangle((740, 780, 1020, 822), radius=8,
                                       fill=(10, 48, 34, int(242 * a_rev)), outline=(*C_EMERALD, int(238 * a_rev)), width=2)
                draw.text((756, 792), "r = 30 mil (0.75 mm)", font=fonts["card_xs"], fill=(*C_EMERALD, int(252 * a_rev)))
                # Clean top/bottom GND via labels on right
                draw.rounded_rectangle((740, 628, 954, 662), radius=7, fill=(*C_PANEL, int(238 * a_rev)), outline=(*C_CYAN, int(225 * a_rev)), width=1)
                draw.text((754, 637), "GND RETURN VIA #1", font=fonts["card_xs"], fill=(*C_CYAN, int(252 * a_rev)))
                draw.rounded_rectangle((740, 1260, 954, 1294), radius=7, fill=(*C_PANEL, int(238 * a_rev)), outline=(*C_CYAN, int(225 * a_rev)), width=1)
                draw.text((754, 1269), "GND RETURN VIA #2", font=fonts["card_xs"], fill=(*C_CYAN, int(252 * a_rev)))

        a3 = smoothstep(109.70, 110.40, t) * hud_alpha
        tab4 = 2 if cal_mode_u > 0.5 else (1 if v1_u > 0.5 else 0)
        draw_layer_switcher(draw, gdraw, fonts, [("0 VIAS", C_CRIMSON), ("LIVE STUDIO", C_CYAN), ("REAL PCB PASS", C_EMERALD)], tab4, alpha=a3)
        kx_sp, ky_sp = draw_act4_studio_panel(draw, gdraw, fonts, v1_u, v2_u, spacing_mils, cal_mode_u > 0.5, alpha=a3)
        hud_t4 = f"2 VIAS @ {spacing_mils:.0f}mil" if v2_u > 0.5 else ("1 GND VIA" if v1_u > 0.5 else "0 RETURN VIAS")
        draw_tdr_emi_hud(draw, gdraw, fonts, l_nh, z_tdr, emi_db, hud_t4, show_emi_bar=True, alpha=a3)

        # Precision cursor clicks +1 -> +2 -> drags VIA SPACING out & back tight -> clicks Real PCB -> drags Caliper!
        if 137.00 <= t <= 146.50:
            cx4, cy4, cu4, pr4 = kx_sp, ky_sp, 0.0, True
        elif 152.60 <= t <= 156.80:
            cx4, cy4, cu4, pr4 = cal_x, 962.0, 0.0, True
        else:
            kf4 = [
                (109.70, 260.0, 250.0, None),
                (115.20, 395.0, 238.0, 115.20),  # Click 1: +1 GND Return Via!
                (123.20, 395.0, 238.0, None),
                (124.80, 395.0, 298.0, 124.80),  # Click 2: +2nd Symmetric GND Via!
                (132.00, 634.0, 900.0, None),    # Hover symmetric twin vias!
                (137.00, 66.0,  370.0, 137.00),  # Grab VIA SPACING slider @ 30 mil!
                (146.50, 66.0,  370.0, None),    # Finish dragging back tight to 30 mil!
                (151.00, 245.0, 434.0, 151.00),  # Click 4: Compare Real PCB Layout!
                (152.60, 120.0, 962.0, None),    # Grab optical caliper handle!
                (156.80, 960.0, 962.0, None),    # Finish revealing real twin-via microscope photo!
                (159.00, 540.0, 646.0, None),    # Point cleanly at upper flanking GND return via!
                (161.50, 540.0, 646.0, None),
            ]
            cx4, cy4, cu4, pr4 = cursor_path(t, kf4)
        draw_engineer_cursor(draw, gdraw, cx4, cy4, cu4, pr4, col4, alpha=a3)

        draw_sim_scrubber(draw, gdraw, fonts, f"STUDIO · {hud_t4}", u, l_nh, z_tdr, emi_db, col4, alpha=a3)
        return composite_glow_and_ov(base, ov, glow_q, vig)

    # -------------------------------------------------------------------------
    # SHOT 4 (ACT 5): HERO HIGH-SPEED BACKPLANE PCB + RULE CARD + SONAR OUTRO!
    # -------------------------------------------------------------------------
    u = clamp((t - 161.60) / (DURATION - 161.60), 0.0, 1.0)
    zoom = 1.01 + 0.045 * smoothstep(0.0, 1.0, u)
    dx, dy = -10.0 * u, -10.0 * u
    base = cam_transform(scenes["s5_hero"], zoom, dx, dy)
    draw_bokeh(draw, gdraw, t, C_GOLD)

    if t < T_OUTRO_0 + 0.4:
        hp = (t * 0.44) % 1.0
        glow_circle(gdraw, 320 + hp * 480, 1260 + hp * 240, 52, C_CYAN, 0.28)
        glow_circle(gdraw, 220 + hp * 480, 1320 + hp * 240, 38, C_GOLD, 0.22)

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
    else:
        za, dxa, dya = 1.0 + 0.08 * u, 0.0, -78.0 * u
        zb, dxb, dyb = 1.09 - 0.09 * u, 0.0, 78.0 * (1.0 - u)

    fa = cam_transform(img_a, za, dxa, dya)
    fb = cam_transform(img_b, zb, dxb, dyb)
    sigma = 7.0 * (bell ** 1.35)
    if sigma > 0.35:
        fa = fa.resize((W // 2, H // 2), Image.Resampling.BILINEAR).filter(
            ImageFilter.GaussianBlur(radius=sigma * 0.5)
        ).resize((W, H), Image.Resampling.BILINEAR)
        fb = fb.resize((W // 2, H // 2), Image.Resampling.BILINEAR).filter(
            ImageFilter.GaussianBlur(radius=sigma * 0.5)
        ).resize((W, H), Image.Resampling.BILINEAR)

    mix = np.asarray(fa, dtype=np.float32) * (1.0 - u) + np.asarray(fb, dtype=np.float32) * u
    bridge = (np.array([20.0, 15.0, 7.0], dtype=np.float32) if style == "tilt_bloom" else np.array([9.0, 13.0, 17.0], dtype=np.float32)) * (bell ** 1.65)
    return Image.fromarray(np.clip(mix + bridge[None, None, :], 0.0, 255.0).astype(np.uint8))


def accent_for_time(t: float):
    if t < 27.55:
        return C_CRIMSON if t >= 10.60 else C_CYAN
    if t < 76.60:
        return C_CRIMSON if t >= 47.20 else C_CYAN
    if t < 109.30:
        return C_EMERALD if t >= 90.40 else (C_CRIMSON if t >= 84.20 else C_AMBER)
    if t < 161.60:
        if 138.0 <= t <= 144.5:
            return C_CRIMSON
        return C_EMERALD if t >= 124.80 else (C_AMBER if t >= 115.20 else C_CRIMSON)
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
        wa = render_shot_world(sa, t, scenes, fonts, vig, hud_alpha=clamp(1.0 - u_lin * 1.8, 0.0, 1.0))
        wb = render_shot_world(sb, t, scenes, fonts, vig, hud_alpha=clamp((u_lin - 0.45) * 1.8, 0.0, 1.0))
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

    draw_global_chrome(dg, gdg, fonts, t, accent_for_time(t))
    if t < T_OUTRO_0 + 0.25:
        draw_subtitle(dg, gdg, fonts, t)
    return composite_chrome_strips(world, ov_g, gq)


# -----------------------------------------------------------------------------
# PREVIEW QA (16 INTERACTIVE KEYFRAMES) & PRODUCTION MULTIPROCESSING RENDERER
# -----------------------------------------------------------------------------
def run_preview():
    out_dir = Path("/tmp/rv_preview")
    out_dir.mkdir(parents=True, exist_ok=True)
    scenes = load_all_scenes()
    fonts = load_fonts()
    vig = make_vignette_mask()

    preview_spec = [
        (4.00,   "01_a1_bench_pass"),
        (13.00,  "02_a1_cispr_fail"),
        (23.50,  "03_a1_hprobe_hotspot"),
        (27.55,  "04_trans_0to1_dolly"),
        (36.00,  "05_a2_pulse_inject"),
        (54.00,  "06_a2_cavity_antenna"),
        (68.00,  "07_a2_tdr_78ohm_drag"),
        (85.00,  "08_a3_short_blocked"),
        (95.50,  "09_a3_0402_cap_bridge"),
        (119.50, "10_a4_step1_1via"),
        (130.00, "11_a4_step2_2vias_coax"),
        (141.20, "12_a4_step3_far_180mil"),
        (148.00, "13_a4_step3_tight_30mil"),
        (154.60, "14_a4_step4_caliper_mid"),
        (159.00, "15_a4_step4_pcb_pass"),
        (172.00, "16_a5_rule_card"),
    ]
    thumbs = []
    t0 = time.time()
    for t_sec, tag in preview_spec:
        fi = int(round(t_sec * FPS))
        im = render_frame(fi, scenes, fonts, vig)
        im.save(out_dir / f"{tag}.jpg", quality=92)
        thumbs.append(im.resize((360, 640), Image.Resampling.LANCZOS))
    print(f"Rendered {len(preview_spec)} Reel #16 keyframes in {time.time() - t0:.2f}s ({len(preview_spec)/(time.time()-t0):.2f} fps single-core!)")

    for si, subset in enumerate((thumbs[:8], thumbs[8:])):
        sheet = Image.new("RGB", (360 * 4, 640 * 2))
        for i, th in enumerate(subset):
            sheet.paste(th, ((i % 4) * 360, (i // 4) * 640))
        sp = out_dir / f"sheet_rv_part{si+1}.jpg"
        sheet.save(sp, quality=91)
        print(f"Saved {sp}")


_WORKER_STATE = {}


def _render_worker(fi: int) -> bytes:
    st = _WORKER_STATE
    return render_frame(fi, st["scenes"], st["fonts"], st["vig"]).tobytes()


def run_production():
    t0 = time.time()
    print(f"[1/3] Mastering Interactive Cinema Sound Design + voice-00 (-14.0 LUFS, {DURATION:.2f}s)...")
    master_wav = build_audio_master()

    print(f"[2/3] Loading Masked PCBs & PBRViaEMChamber; streaming {N_FRAMES} frames (2 workers)...")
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
    ap.add_argument("--preview", action="store_true", help="Render 16 interactive Reel #16 keyframes + 2 contact sheets")
    args = ap.parse_args()
    if args.preview:
        run_preview()
    else:
        run_production()
