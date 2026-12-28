#!/usr/bin/env python3
"""
SMTInsider Reel #7 — 4-Layer & 6-Layer PCB Stackup Trap (SI/PI Engineering Toolkit · Cinema-Interactive v5)
===========================================================================================================
Exact verified physics from src/engine/calculators/ext_stackup_planner.js (EXT-1 Stackup Builder):
  - Standard 1.6 mm (62 mil) 4-layer FR-4 board (er = 4.2, 1 oz outer / 0.5 oz inner):
      * Outer Prepregs (L1-L2, L3-L4):  0.12 mm (4.8 mil)
      * Center Core    (L2-L3):         1.22 mm (48.2 mil) — 10x THICKER!
  - MYTH #1 (Power Integrity):
      * 10x10 cm interplane capacitance across 1.22 mm core = 0.30 nF (useless decoupling!)
      * Parallel-plate cavity half-wave resonance f_10 = 731 MHz
  - TRAP #2 (Signal Integrity & EMI on SIG / GND / PWR / SIG):
      * 8.6 mil (0.22 mm) trace on L1 over 4.8 mil GND  -> Z0 = 50.1 Ohm (tight fields!)
      * Same trace on L4 over L3 PWR split (ref L2 GND at 53.7 mil / 1.36 mm):
          -> Z0 jumps 50.1 -> 135.2 Ohm
          -> Return loop area explodes 11.2x (+21.0 dB radiated EMI!)
      * L1->L4 transition via forces return current to detour to a distant 0402 decoupling cap
  - FIX #1 (4L SIG+PWR / GND / GND / SIG+PWR):
      * Both L1 and L4 sit 0.12 mm from SOLID GND (L2 & L3) -> symmetric 50.1 Ohm, -21.0 dB EMI
      * Single adjacent GND stitching via directly bridges L2<->L3 at every L1<->L4 transition
  - FIX #2 (6-Layer Tight PWR/GND SI/PI Stackup):
      * Tightly coupled central PWR/GND pair (2 mil / 0.05 mm) -> C = 7.3 nF (24x boost!)

Cinema-Interactive v5 Locked Standard (demos/SMTINSIDER_PRODUCTION_STANDARD.md):
  - 100% Unified Glossy Midnight-Blue PCB aesthetic across all 7 studio 3D scenes
  - Live EXT-1 SI/PI Stackup Telemetry HUD (L4 Z0, Loop Area / EMI dB, Interplane C)
  - Double Interactive Split-Scanner (4L SGPS -> 4L SGGS + GND Via -> 6L Tight PWR/GND)
  - Locked voice-00 baritone narration + tactile SFX mastered via 2-pass EBU R128 (-14.0 LUFS, TP <= -1.1 dBFS)
  - 1080x1920 @ 30fps, 121.50 s (3,645 frames), H.264 High CRF 16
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
from PIL import Image, ImageDraw, ImageFont

ROOT = Path("/home/user/pdf")
REEL_DIR = ROOT / "demos/reel_stackup_4l"
SCENES_DIR = REEL_DIR / "scenes"
AUDIO_DIR = REEL_DIR / "audio"
BUILD_DIR = REEL_DIR / "build"
BUILD_DIR.mkdir(parents=True, exist_ok=True)
OUT_MP4 = REEL_DIR / "SMTInsider_PCB_Stackup_SIPI_9x16.mp4"
FFMPEG = "/tmp/c2v-bin/ffmpeg"

W, H = 1080, 1920
FPS = 30
DURATION = 121.50
N_FRAMES = int(round(DURATION * FPS))
SR = 48000

# Cinema-Interactive v5 Color Palette
C_WHITE = (246, 249, 255)
C_TEXT = (224, 232, 244)
C_MUTED = (144, 158, 178)
C_GOLD = (248, 200, 96)
C_AMBER = (255, 168, 58)
C_CRIMSON = (255, 82, 82)
C_EMERALD = (64, 238, 162)
C_CYAN = (96, 224, 255)
C_PANEL_BG = (8, 13, 21)

# Exact 5-Act Timeline synced to voice-00 RMS bursts (119.05 s speech -> 121.50 s master)
SHOTS = [
    (0.00,  15.50),  # Shot 0: s01a -> X-ray edge scale reveal -> s01b
    (15.50, 58.80),  # Shot 1: s02a (True 1:10:1 scale, 0.3 nF / 731 MHz cavity, L4 135 Ohm / +21 dB EMI loop)
    (58.80, 70.80),  # Shot 2: s03  (L1->L4 transition via return detour to distant 0402 decoupling cap)
    (70.80, 105.70), # Shot 3: s02a -> Slider #1 (SGGS + GND Via) -> s02b -> Slider #2 (6L Tight PWR/GND) -> s02c
    (105.70, 121.50),# Shot 4: s04  (Progressive Design Rule Card + Centered SMTINSIDER Outro)
]

# Interactive transition windows
T_XRAY_0, T_XRAY_1 = 10.20, 12.90
T_SLIDER1_0, T_SLIDER1_1 = 75.40, 81.80   # 4L SIG+PWR / GND / GND / SIG+PWR + GND stitching via
T_SLIDER2_0, T_SLIDER2_1 = 95.00, 100.20  # 6L Tight PWR/GND central pair (7.3 nF, 24x)
T_OUTRO_0 = 117.10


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


def load_fonts():
    return {
        "brand":   ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 28),
        "tag":     ImageFont.truetype("/tmp/ttf/JetBrainsMono-Medium.ttf", 19),
        "card_k":  ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 18),
        "card_s":  ImageFont.truetype("/tmp/ttf/JetBrainsMono-Medium.ttf", 16),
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


def heal_s02c_gnd_via_barrel(s2b: np.ndarray, s2c: np.ndarray) -> np.ndarray:
    """
    Surgically restore 100% continuous unbroken copper wall inside the right GND stitching via
    in s02c (y=0.51..0.55, x=0.458..0.554) directly from pixel-aligned s02b with soft feathered edges.
    """
    out = s2c.copy().astype(np.float32)
    src = s2b.astype(np.float32)
    x0, x1 = int(0.448 * W), int(0.562 * W)
    y0, y1 = int(0.495 * H), int(0.562 * H)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    fx = np.minimum((xx - x0) / 8.0, (x1 - 1 - xx) / 8.0)
    fy = np.minimum((yy - y0) / 10.0, (y1 - 1 - yy) / 10.0)
    mask = np.clip(np.minimum(fx, fy), 0.0, 1.0)[:, :, None]
    out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1.0 - mask) + src[y0:y1, x0:x1] * mask
    return np.clip(out, 0, 255).astype(np.uint8)


def make_vignette_mask() -> np.ndarray:
    y = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    top_fade = np.clip((y - 0.04) / 0.16, 0.0, 1.0)
    bot_fade = np.clip((0.96 - y) / 0.18, 0.0, 1.0)
    m = 0.68 + 0.32 * (top_fade * bot_fade)
    return m[:, :, None]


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


# ---------------------------------------------------------------------------
# AUDIO MASTERING (voice-00 + tactile SI/PI SFX -> 2-pass EBU R128 -14.0 LUFS)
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
    if i0 >= len(mix):
        return
    i1 = min(len(mix), i0 + len(sig))
    seg = sig[: i1 - i0] * gain
    gl = math.sqrt(0.5 * (1.0 - pan))
    gr = math.sqrt(0.5 * (1.0 + pan))
    mix[i0:i1, 0] += seg * gl
    mix[i0:i1, 1] += seg * gr


def synth_sweep(dur=1.2, f0=180.0, f1=720.0, gain=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.sin(np.pi * t / dur) ** 1.1
    f = f0 * ((f1 / f0) ** (t / dur))
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (0.55 * np.sin(ph) + 0.25 * np.sin(2 * ph)) * env * gain


def synth_cavity_ring(dur=2.2, f_base=731.0, gain=1.0):
    """Subtle resonant metallic ring symbolizing the 731 MHz parallel-plate cavity mode."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.sin(np.pi * t / dur) ** 0.85
    trem = 0.65 + 0.35 * np.sin(2 * np.pi * 6.0 * t)
    sig = 0.55 * np.sin(2 * np.pi * f_base * t) + 0.30 * np.sin(2 * np.pi * (f_base * 0.5) * t)
    return sig * env * trem * gain


def synth_alert_pulse(dur=0.55, f0=295.0, gain=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.exp(-t * 5.0) * np.clip(t / 0.012, 0.0, 1.0)
    return (0.7 * np.sin(2 * np.pi * f0 * t) + 0.3 * np.sin(2 * np.pi * (f0 * 1.498) * t)) * env * gain


def synth_chime(freqs=(523.25, 659.25, 783.99), dur=0.95, gain=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for k, f in enumerate(freqs):
        env = np.exp(-t * (3.2 + k * 0.65)) * np.clip(t / 0.015, 0.0, 1.0)
        sig += np.sin(2 * np.pi * f * t) * env
    return sig * (gain / max(1, len(freqs)))


def synth_ambient_bed(dur=DURATION):
    n = int(dur * SR)
    t = np.arange(n) / SR
    bed = (
        0.45 * np.sin(2 * np.pi * 55.0 * t)
        + 0.25 * np.sin(2 * np.pi * 110.0 * t + 0.35 * np.sin(2 * np.pi * 0.11 * t))
        + 0.16 * np.sin(2 * np.pi * 165.0 * t)
        + 0.10 * np.sin(2 * np.pi * 220.0 * t + 0.30 * np.sin(2 * np.pi * 0.07 * t))
    )
    return bed * np.clip(t / 1.5, 0.0, 1.0) * np.clip((dur - t) / 2.2, 0.0, 1.0)


def build_audio_master() -> Path:
    mix = np.zeros((int(round(DURATION * SR)), 2), dtype=np.float64)
    bed = synth_ambient_bed(DURATION)
    mix[:, 0] += bed * 0.018
    mix[:, 1] += bed * 0.018

    for t0, path in [
        (0.00,  AUDIO_DIR / "vo_01_hook.wav"),
        (15.50, AUDIO_DIR / "vo_02_trap.wav"),
        (58.80, AUDIO_DIR / "vo_03_via.wav"),
        (70.80, AUDIO_DIR / "vo_04_fix.wav"),
        (105.70, AUDIO_DIR / "vo_05_rule.wav"),
    ]:
        add_stereo(mix, t0, read_wav_mono(path), gain=0.92, pan=0.0)

    # Tactile SI/PI SFX synced to key visual reveals
    add_stereo(mix, 10.20, synth_sweep(2.4, 210.0, 680.0, 0.11), pan=0.0)
    add_stereo(mix, 36.20, synth_cavity_ring(2.8, 731.0, 0.065), pan=0.10)
    add_stereo(mix, 49.40, synth_alert_pulse(0.65, 285.0, 0.14), pan=-0.12)
    add_stereo(mix, 55.20, synth_alert_pulse(0.60, 260.0, 0.13), pan=0.12)
    add_stereo(mix, 62.60, synth_sweep(1.8, 420.0, 190.0, 0.09), pan=-0.15)
    add_stereo(mix, 75.40, synth_sweep(1.5, 240.0, 740.0, 0.12), pan=-0.12)
    add_stereo(mix, 81.40, synth_chime((523.25, 659.25, 783.99), 0.90, 0.13), pan=0.12)
    add_stereo(mix, 95.00, synth_sweep(1.4, 300.0, 920.0, 0.12), pan=-0.12)
    add_stereo(mix, 99.80, synth_chime((587.33, 739.99, 880.0, 1174.66), 1.05, 0.13), pan=0.12)
    add_stereo(mix, 106.00, synth_chime((440.0, 659.25), 0.75, 0.10), pan=0.0)
    add_stereo(mix, 117.10, synth_chime((523.25, 659.25, 783.99, 1046.5), 1.80, 0.13), pan=0.0)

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
            "-af", "alimiter=limit=0.84:level=disabled,loudnorm=I=-14.0:TP=-1.5:LRA=7:print_format=json",
            "-f", "null", "-",
        ],
        capture_output=True, text=True, check=True,
    )
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.S)
    st = json.loads(m.group(0))
    ln2 = (
        f"alimiter=limit=0.84:level=disabled,"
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
# CINEMA-INTERACTIVE V5 UI & LIVE SI/PI PHYSICS PRIMITIVES
# ---------------------------------------------------------------------------
def draw_brand_corner(draw: ImageDraw.ImageDraw, fonts, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    a = int(255 * alpha)
    cx, cy = 68, 76
    draw.ellipse((cx - 13, cy - 13, cx + 13, cy + 13), outline=(*C_GOLD, a), width=2)
    draw.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), fill=(*C_GOLD, a))
    draw.text((92, 60), "SMTINSIDER", font=fonts["brand"], fill=(*C_WHITE, a))
    draw.text((93, 94), "SI/PI · PCB STACKUP", font=fonts["tag"], fill=(*C_MUTED, int(215 * alpha)))


def draw_callout(draw: ImageDraw.ImageDraw, fonts, anchor, box_pos, title, sub, accent, alpha=1.0, align="left"):
    if alpha <= 0.01:
        return
    ax, ay = anchor
    bx, by = box_pos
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
    draw.line([(ax, ay), (elbow_x, ey), (ex, ey)], fill=(*accent, int(215 * alpha)), width=2)
    draw.ellipse((ax - 9, ay - 9, ax + 9, ay + 9), outline=(*accent, int(190 * alpha)), width=2)
    draw.ellipse((ax - 4, ay - 4, ax + 4, ay + 4), fill=(*accent, int(250 * alpha)))

    draw.rounded_rectangle(
        (bx, by, bx + bw, by + bh), radius=10,
        fill=(*C_PANEL_BG, int(228 * alpha)), outline=(*accent, int(140 * alpha)), width=1,
    )
    draw.rectangle((bx + 2, by + 10, bx + 6, by + bh - 10), fill=(*accent, int(245 * alpha)))
    draw.text((bx + 18, by + 9), title, font=fonts["card_t"], fill=(*C_WHITE, int(252 * alpha)))
    draw.text((bx + 18, by + 39), sub, font=fonts["card_s"], fill=(*accent, int(235 * alpha)))


def draw_stackup_sipi_hud(draw: ImageDraw.ImageDraw, fonts,
                          stack_name: str, z_l4_ohm: float, emi_db: float,
                          c_plane_nf: float, status_ok: bool, alpha: float = 1.0):
    """
    Live EXT-1 SI/PI Stackup Telemetry HUD (top-right, safe above PCB).
    Displays:
      - Active stackup architecture badge (4L SGPS / 4L SGGS / 6L TIGHT PWR-GND)
      - L4 IMPEDANCE (135.2 -> 50.1 Ohm) + target 50 Ohm bar
      - RETURN LOOP EMI (+21.0 -> 0.0 dB ref) bar
      - INTERPLANE CAP (0.30 -> 7.3 nF, 100 cm^2)
    """
    if alpha <= 0.01:
        return
    x0, y0, x1, y1 = 486, 126, 1034, 424
    a = int(255 * alpha)
    bc = C_EMERALD if status_ok else C_CRIMSON
    draw.rounded_rectangle(
        (x0, y0, x1, y1), radius=14,
        fill=(7, 12, 20, int(236 * alpha)),
        outline=(*bc, int(138 * alpha)), width=2,
    )
    draw.text((x0 + 20, y0 + 14), f"EXT-1 SOLVER · {stack_name}", font=fonts["hud_lbl"], fill=(*C_GOLD, int(240 * alpha)))
    badge = "PASS" if status_ok else "FAIL"
    bg = (12, 54, 38) if status_ok else (62, 16, 20)
    draw.rounded_rectangle((x1 - 90, y0 + 11, x1 - 16, y0 + 36), radius=6,
                           fill=(*bg, int(235 * alpha)), outline=(*bc, int(205 * alpha)), width=1)
    draw.text((x1 - 73, y0 + 15), badge, font=fonts["hud_sm"], fill=(*bc, a))

    bx0, bx1 = x0 + 20, x1 - 20
    bw = bx1 - bx0

    # Row 1: L4 IMPEDANCE (50.1 vs 135.2 Ohm)
    y_r1 = y0 + 52
    z_ok = abs(z_l4_ohm - 50.0) < 8.0
    z_col = C_EMERALD if z_ok else C_CRIMSON
    draw.text((bx0, y_r1), "BOTTOM L4 IMPEDANCE (50 Ohm TARGET)", font=fonts["card_s"], fill=(*C_TEXT, int(225 * alpha)))
    zs = f"{z_l4_ohm:.1f} Ohm"
    tb = draw.textbbox((0, 0), zs, font=fonts["hud_sm"])
    draw.text((bx1 - (tb[2] - tb[0]), y_r1), zs, font=fonts["hud_sm"], fill=(*z_col, a))
    draw.rounded_rectangle((bx0, y_r1 + 24, bx1, y_r1 + 38), radius=4, fill=(22, 30, 44, int(220 * alpha)))
    fw1 = int(bw * clamp(z_l4_ohm / 150.0, 0.0, 1.0))
    draw.rounded_rectangle((bx0, y_r1 + 24, bx0 + max(10, fw1), y_r1 + 38), radius=4, fill=(*z_col, int(230 * alpha)))
    t50 = bx0 + int(bw * (50.0 / 150.0))
    draw.line([(t50, y_r1 + 20), (t50, y_r1 + 42)], fill=(*C_WHITE, a), width=2)

    # Row 2: RETURN LOOP EMI (+21.0 dB vs 0.0 dB)
    y_r2 = y0 + 114
    emi_ok = emi_db < 4.0
    e_col = C_EMERALD if emi_ok else C_CRIMSON
    draw.text((bx0, y_r2), "RETURN LOOP RADIATION (EMI)", font=fonts["card_s"], fill=(*C_TEXT, int(225 * alpha)))
    es = f"+{emi_db:.1f} dB" if emi_db > 0.3 else "0.0 dB (REF)"
    tb2 = draw.textbbox((0, 0), es, font=fonts["hud_sm"])
    draw.text((bx1 - (tb2[2] - tb2[0]), y_r2), es, font=fonts["hud_sm"], fill=(*e_col, a))
    draw.rounded_rectangle((bx0, y_r2 + 24, bx1, y_r2 + 38), radius=4, fill=(22, 30, 44, int(220 * alpha)))
    fw2 = int(bw * clamp((emi_db + 1.5) / 24.0, 0.04, 1.0))
    draw.rounded_rectangle((bx0, y_r2 + 24, bx0 + max(10, fw2), y_r2 + 38), radius=4, fill=(*e_col, int(230 * alpha)))

    # Row 3: INTERPLANE CAPACITANCE (0.30 -> 7.3 nF)
    y_r3 = y0 + 176
    c_col = C_GOLD if c_plane_nf >= 2.0 else C_AMBER
    draw.text((bx0, y_r3), "INTERPLANE CAP (100 cm^2)", font=fonts["card_s"], fill=(*C_TEXT, int(225 * alpha)))
    cs = f"{c_plane_nf:.2f} nF" if c_plane_nf < 1.0 else f"{c_plane_nf:.1f} nF (24x!)"
    tb3 = draw.textbbox((0, 0), cs, font=fonts["hud_sm"])
    draw.text((bx1 - (tb3[2] - tb3[0]), y_r3), cs, font=fonts["hud_sm"], fill=(*c_col, a))
    draw.rounded_rectangle((bx0, y_r3 + 24, bx1, y_r3 + 38), radius=4, fill=(22, 30, 44, int(220 * alpha)))
    fw3 = int(bw * clamp(c_plane_nf / 8.0, 0.04, 1.0))
    draw.rounded_rectangle((bx0, y_r3 + 24, bx0 + max(10, fw3), y_r3 + 38), radius=4, fill=(*c_col, int(230 * alpha)))

    # Footer big headline readout
    fy = y0 + 240
    draw.line([(bx0, fy - 9), (bx1, fy - 9)], fill=(45, 58, 78, int(180 * alpha)), width=1)
    if not status_ok:
        ftxt = "11.2x LOOP · +21 dB"
        fcol = C_CRIMSON
        rtxt = "L3 SPLIT PWR"
        rcol = C_AMBER
    elif c_plane_nf >= 2.0:
        ftxt = "50.1 Ohm · 7.3 nF"
        fcol = C_GOLD
        rtxt = "6L PRO SI/PI"
        rcol = C_EMERALD
    else:
        ftxt = "50.1 Ohm · -21 dB"
        fcol = C_EMERALD
        rtxt = "DUAL SOLID GND"
        rcol = C_CYAN
    draw.text((bx0, fy + 2), ftxt, font=fonts["hud_val"], fill=(*fcol, a))
    rtb = draw.textbbox((0, 0), rtxt, font=fonts["hud_sm"])
    draw.text((bx1 - (rtb[2] - rtb[0]), fy + 10), rtxt, font=fonts["hud_sm"], fill=(*rcol, int(245 * alpha)))


def draw_dim_bracket_vertical(draw: ImageDraw.ImageDraw, fonts, x: float, y0: float, y1: float,
                              label: str, color, side: str = "right", alpha: float = 1.0):
    if alpha <= 0.01:
        return
    a = int(255 * alpha)
    draw.line([(x, y0), (x, y1)], fill=(*color, a), width=2)
    draw.line([(x - 8, y0), (x + 8, y0)], fill=(*color, a), width=2)
    draw.line([(x - 8, y1), (x + 8, y1)], fill=(*color, a), width=2)
    ym = int((y0 + y1) * 0.5)
    tb = draw.textbbox((0, 0), label, font=fonts["badge"])
    lw = tb[2] - tb[0]
    if side == "right":
        bx0 = int(x + 14)
        bx1 = bx0 + lw + 20
    else:
        bx1 = int(x - 14)
        bx0 = bx1 - lw - 20
    draw.rounded_rectangle((bx0, ym - 15, bx1, ym + 15), radius=7,
                           fill=(8, 14, 22, int(230 * alpha)), outline=(*color, int(205 * alpha)), width=1)
    draw.text((bx0 + 10, ym - 8), label, font=fonts["badge"], fill=(*color, a))


def draw_animated_loop(draw: ImageDraw.ImageDraw, pts, t: float, color_core, color_glow,
                       alpha: float, width: int = 5, speed: float = 0.55, fill_tint=None,
                       label: str = None, label_pos=None, font=None):
    """Draw an animated closed or open current path with travelling bright energy packets."""
    if alpha <= 0.01 or len(pts) < 2:
        return
    if fill_tint and len(pts) >= 3:
        draw.polygon(pts, fill=(*fill_tint, int(44 * alpha)))
    draw.line(pts, fill=(*color_glow, int(80 * alpha)), width=width + 8)
    draw.line(pts, fill=(*color_glow, int(205 * alpha)), width=width)
    draw.line(pts, fill=(*color_core, int(242 * alpha)), width=max(2, width - 2))

    lens = [0.0]
    for i in range(1, len(pts)):
        lens.append(lens[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    tot = max(1.0, lens[-1])

    def sample(d):
        d = clamp(d, 0.0, tot)
        for i in range(1, len(pts)):
            if d <= lens[i]:
                f = (d - lens[i - 1]) / max(1e-6, lens[i] - lens[i - 1])
                return (pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * f,
                        pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * f)
        return pts[-1]

    for k in range(3):
        u = (t * speed + k / 3.0) % 1.0
        d1 = u * tot
        d0 = max(0.0, d1 - tot * 0.11)
        sub = [sample(d0 + (d1 - d0) * (j / 7.0)) for j in range(8)]
        draw.line(sub, fill=(*C_WHITE, int(245 * alpha)), width=width)
        tip = sub[-1]
        draw.ellipse((tip[0] - 6, tip[1] - 6, tip[0] + 6, tip[1] + 6), fill=(*C_WHITE, int(252 * alpha)))

    if label and label_pos and font:
        lx, ly = int(label_pos[0]), int(label_pos[1])
        tb = draw.textbbox((0, 0), label, font=font)
        lw = tb[2] - tb[0]
        draw.rounded_rectangle((lx - lw // 2 - 12, ly - 5, lx + lw // 2 + 12, ly + 24), radius=7,
                               fill=(8, 14, 22, int(234 * alpha)), outline=(*color_glow, int(215 * alpha)), width=1)
        draw.text((lx - lw // 2, ly), label, font=font, fill=(*color_core, int(252 * alpha)))


def draw_cavity_resonance_waves(draw: ImageDraw.ImageDraw, mfn, t: float, alpha: float):
    """Draw standing-wave resonant electric field oscillations inside the thick 1.22 mm L2-L3 core."""
    if alpha <= 0.01:
        return
    p_tl = mfn(0.35, 0.478)
    p_br = mfn(0.96, 0.578)
    ym = (p_tl[1] + p_br[1]) * 0.5
    amp = (p_br[1] - p_tl[1]) * 0.36
    # Standing wave oscillation at 3.5 Hz visual cadence
    phase = math.sin(t * 9.5)
    pts_top = []
    pts_bot = []
    steps = 44
    for i in range(steps + 1):
        u = i / steps
        x = p_tl[0] + (p_br[0] - p_tl[0]) * u
        sw = math.sin(math.pi * 2.0 * u) * phase * amp
        pts_top.append((x, ym + sw))
        pts_bot.append((x, ym - sw))
    draw.line(pts_top, fill=(*C_CRIMSON, int(110 * alpha)), width=9)
    draw.line(pts_top, fill=(255, 195, 150, int(225 * alpha)), width=3)
    draw.line(pts_bot, fill=(*C_AMBER, int(145 * alpha)), width=2)


def draw_split_scanner_bar(draw: ImageDraw.ImageDraw, fonts, split_x: int,
                           left_lbl: str, right_lbl: str, accent, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    a = int(255 * alpha)
    y_top, y_bot = 520, 1340
    draw.line([(split_x, y_top), (split_x, y_bot)], fill=(*accent, int(92 * alpha)), width=12)
    draw.line([(split_x, y_top), (split_x, y_bot)], fill=(*accent, a), width=3)

    cy = 618
    draw.ellipse((split_x - 21, cy - 21, split_x + 21, cy + 21),
                 fill=(10, 18, 28, int(242 * alpha)), outline=(*accent, a), width=2)
    draw.polygon([(split_x - 11, cy), (split_x - 4, cy - 6), (split_x - 4, cy + 6)], fill=(*accent, a))
    draw.polygon([(split_x + 11, cy), (split_x + 4, cy - 6), (split_x + 4, cy + 6)], fill=(*accent, a))

    ltb = draw.textbbox((0, 0), left_lbl, font=fonts["card_s"])
    lw = ltb[2] - ltb[0]
    lx1 = split_x - 28
    lx0 = max(24, lx1 - lw - 24)
    if lx1 - lx0 > 45:
        draw.rounded_rectangle((lx0, cy - 17, lx1, cy + 17), radius=8,
                               fill=(8, 22, 18, int(236 * alpha)), outline=(*accent, int(210 * alpha)), width=1)
        draw.text((lx0 + 12, cy - 9), left_lbl, font=fonts["card_s"], fill=(*accent, a))

    rtb = draw.textbbox((0, 0), right_lbl, font=fonts["card_s"])
    rw = rtb[2] - rtb[0]
    rx0 = split_x + 28
    rx1 = min(W - 24, rx0 + rw + 24)
    if rx1 - rx0 > 45:
        draw.rounded_rectangle((rx0, cy - 17, rx1, cy + 17), radius=8,
                               fill=(28, 12, 15, int(236 * alpha)), outline=(*C_CRIMSON, int(195 * alpha)), width=1)
        draw.text((rx0 + 12, cy - 9), right_lbl, font=fonts["card_s"], fill=(*C_CRIMSON, a))


# ---------------------------------------------------------------------------
# SUBTITLES (100% synced to voice-00 RMS bursts)
# ---------------------------------------------------------------------------
SUBTITLES = [
    # Shot 0 (0.00..15.50s)
    (0.05,  6.00,  [("Almost every 4-layer board starts with\n", C_WHITE), ("Signal / Ground / Power / Signal.", C_GOLD)]),
    (6.25,  9.70,  [("It looks clean on the schematic — and ", C_WHITE), ("fails EMI", C_CRIMSON), ("\nin the chamber.", C_WHITE)]),
    (10.05, 14.90, [("The trap is hiding in the ", C_WHITE), ("real cross-section", C_GOLD), ("\nof a 1.6 mm PCB.", C_WHITE)]),

    # Shot 1 (15.50..58.80s)
    (15.50, 22.40, [("Outer prepregs are paper-thin — ", C_WHITE), ("0.12 mm", C_CYAN), (" —", C_WHITE)]),
    (22.70, 28.50, [("while the center core is ", C_WHITE), ("10x thicker (1.22 mm).", C_AMBER)]),
    (29.00, 37.50, [("Myth busted: across that core, interplane\ncapacitance is just ", C_WHITE), ("0.3 nF", C_CRIMSON), (" — zero decoupling,", C_WHITE)]),
    (37.65, 42.30, [("while the L2-L3 cavity rings at ", C_WHITE), ("731 MHz.", C_CRIMSON)]),
    (42.65, 47.70, [("Worse, Layer 4 signals reference a ", C_WHITE), ("split power plane", C_AMBER), ("\ninstead of solid ground.", C_WHITE)]),
    (47.90, 52.80, [("Over a power split, impedance jumps from\n", C_WHITE), ("50 Ohm to 135 Ohm", C_CRIMSON), (",", C_WHITE)]),
    (52.85, 58.30, [("loop area explodes ", C_WHITE), ("11x", C_CRIMSON), (", and radiated EMI\njumps ", C_WHITE), ("+21 dB.", C_CRIMSON)]),

    # Shot 2 (58.80..70.80s)
    (58.80, 64.40, [("Every L1-to-L4 via transition hits a ", C_WHITE), ("dead end", C_CRIMSON), ("\nfor return current —", C_WHITE)]),
    (64.60, 70.20, [("detouring to the nearest ", C_WHITE), ("decoupling capacitor", C_AMBER), ("\njust to jump from GND to PWR.", C_WHITE)]),

    # Shot 3 (70.80..105.70s)
    (70.80, 75.20, [("Two stackup upgrades fix ", C_WHITE), ("both SI and PI", C_EMERALD), (" immediately.", C_WHITE)]),
    (75.40, 80.50, [("First, switch to ", C_WHITE), ("SIG+PWR / GND / GND / SIG+PWR.", C_EMERALD)]),
    (80.70, 89.60, [("Both outer layers sit ", C_WHITE), ("0.12 mm from solid GND", C_EMERALD), ("\n— locking 50 Ohm and cutting EMI by 21 dB,", C_WHITE)]),
    (89.70, 94.30, [("with a ", C_WHITE), ("single GND via", C_CYAN), (" stitching every layer change.", C_WHITE)]),
    (94.65, 100.00, [("Second, for dense designs, step up to ", C_WHITE), ("6 layers", C_GOLD), ("\nwith a tight PWR/GND pair —", C_WHITE)]),
    (100.10, 105.20, [("boosting interplane capacitance ", C_WHITE), ("24x to 7.3 nF.", C_GOLD)]),

    # Shot 4 (105.70..121.50s)
    (105.70, 110.20, [("Draw your stackup to ", C_WHITE), ("real physical scale", C_GOLD), ("\nbefore routing a single trace.", C_WHITE)]),
    (110.40, 117.00, [("Keep signals tight to ", C_WHITE), ("solid GND", C_EMERALD), (", ditch the thick\n4L power plane, and stitch GND vias.", C_WHITE)]),
    (117.30, 120.80, [("Follow ", C_WHITE), ("SMT Insider", C_GOLD), (" for more hardware engineering.", C_WHITE)]),
]


def draw_subtitle(draw: ImageDraw.ImageDraw, fonts, t: float):
    active = None
    for s0, s1, segs in SUBTITLES:
        if s0 <= t <= s1:
            active = (s0, s1, segs)
            break
    if not active:
        return
    s0, s1, segs = active
    alpha = smoothstep(s0, s0 + 0.14, t) * (1.0 - smoothstep(s1 - 0.14, s1, t))
    if alpha <= 0.01:
        return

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
    by = 1585 - total_h // 2
    draw.rounded_rectangle(
        (cx - max_w // 2 - 28, by - 18, cx + max_w // 2 + 28, by + total_h + 18),
        radius=16, fill=(6, 10, 16, int(196 * alpha)),
    )
    cy = by
    for ln, lw in zip(lines, lws):
        x = cx - lw // 2
        for p, col in ln:
            draw.text((x, cy), p, font=font, fill=(*col, int(252 * alpha)))
            tb = draw.textbbox((0, 0), p, font=font)
            x += tb[2] - tb[0]
        cy += 44


def draw_design_rule_card(draw: ImageDraw.ImageDraw, fonts, t: float):
    a_card = smoothstep(105.90, 106.70, t) * (1.0 - smoothstep(116.55, 117.20, t))
    if a_card <= 0.01:
        return
    x0, y0, x1, y1 = 64, 186, 1016, 652
    draw.rounded_rectangle(
        (x0, y0, x1, y1), radius=20,
        fill=(8, 13, 21, int(236 * a_card)),
        outline=(*C_GOLD, int(155 * a_card)), width=2,
    )
    draw.rectangle((x0 + 26, y0 + 28, x0 + 32, y0 + 132), fill=(*C_GOLD, int(248 * a_card)))
    draw.text((x0 + 50, y0 + 28), "DESIGN RULE · PCB STACKUP & SI/PI", font=fonts["rule_k"], fill=(*C_GOLD, int(240 * a_card)))
    draw.text((x0 + 50, y0 + 62), "Ditch 4L SIG-GND-PWR-SIG", font=fonts["rule_h"], fill=(*C_WHITE, int(252 * a_card)))

    bullets = [
        (107.80, "Use 4L SIG+PWR / GND / GND / SIG+PWR (H = 0.12 mm)"),
        (110.50, "Place 1 GND stitching via beside every L1 <-> L4 signal via"),
        (113.00, "Upgrade to 6L with tight 2-mil PWR/GND pair (24x plane C)"),
    ]
    by = y0 + 150
    for bt, btxt in bullets:
        ab = smoothstep(bt, bt + 0.45, t) * a_card
        if ab > 0.01:
            draw.ellipse((x0 + 50, by + 10, x0 + 60, by + 20), fill=(*C_EMERALD, int(245 * ab)))
            draw.text((x0 + 76, by), btxt, font=fonts["rule_b"], fill=(*C_TEXT, int(248 * ab)))
        by += 54

    am = smoothstep(114.20, 114.90, t) * a_card
    if am > 0.01:
        my = y0 + 336
        draw.line([(x0 + 34, my - 16), (x1 - 34, my - 16)], fill=(46, 58, 78, int(190 * am)), width=1)
        draw.text((x0 + 44, my), "4L SGPS: 135 Ohm / 0.3 nF", font=fonts["rule_m"], fill=(*C_CRIMSON, int(245 * am)))
        draw.text((x0 + 390, my), "4L SGGS / 6L: 50 Ohm / 7.3 nF", font=fonts["rule_m"], fill=(*C_EMERALD, int(245 * am)))
        draw.rounded_rectangle((x1 - 178, my - 7, x1 - 36, my + 32), radius=8,
                               fill=(14, 58, 42, int(235 * am)), outline=(*C_EMERALD, int(215 * am)), width=1)
        draw.text((x1 - 162, my), "-21 dB EMI", font=fonts["rule_m"], fill=(*C_EMERALD, int(252 * am)))
        draw.text((x0 + 44, my + 48), "EXT-1 STACKUP SOLVER · 1.6 mm FR-4 (er=4.2) · 4.8 mil PREPREG vs 48.2 mil CORE",
                  font=fonts["card_s"], fill=(*C_MUTED, int(215 * am)))


def draw_centered_outro(draw: ImageDraw.ImageDraw, fonts, t: float):
    a = smoothstep(T_OUTRO_0, T_OUTRO_0 + 0.65, t)
    if a <= 0.01:
        return
    draw.rectangle((0, 0, W, H), fill=(6, 10, 16, int(170 * a)))
    cx, cy = W // 2, H // 2 - 40
    r = 34
    draw.ellipse((cx - r, cy - 118 - r, cx + r, cy - 118 + r), outline=(*C_GOLD, int(245 * a)), width=3)
    draw.ellipse((cx - 10, cy - 118 - 10, cx + 10, cy - 118 + 10), fill=(*C_GOLD, int(252 * a)))
    tb = draw.textbbox((0, 0), "SMTINSIDER", font=fonts["outro_b"])
    bw = tb[2] - tb[0]
    draw.text((cx - bw // 2, cy - 54), "SMTINSIDER", font=fonts["outro_b"], fill=(*C_WHITE, int(255 * a)))
    sub = "PCB STACKUP & SI/PI ENGINEERING"
    stb = draw.textbbox((0, 0), sub, font=fonts["outro_s"])
    sw = stb[2] - stb[0]
    draw.rounded_rectangle((cx - sw // 2 - 22, cy + 28, cx + sw // 2 + 22, cy + 72), radius=10,
                           fill=(10, 16, 26, int(222 * a)), outline=(*C_GOLD, int(155 * a)), width=1)
    draw.text((cx - sw // 2, cy + 38), sub, font=fonts["outro_s"], fill=(*C_GOLD, int(245 * a)))


# ---------------------------------------------------------------------------
# MASTER FRAME RENDERER
# ---------------------------------------------------------------------------
def render_frame(fi: int, scenes: dict, fonts: dict, vig: np.ndarray) -> np.ndarray:
    t = fi / FPS

    if t < SHOTS[0][1]:
        u = clamp(t / SHOTS[0][1])
        z = 1.0 + 0.036 * u
        px, py = -0.008 * u, 0.005 * u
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

    elif t < SHOTS[1][1]:
        u = clamp((t - SHOTS[1][0]) / (SHOTS[1][1] - SHOTS[1][0]))
        z = 1.0 + 0.032 * u
        base, mfn = kb_crop(scenes["s02a"], z, 0.0, 0.0)
        sx = 0

    elif t < SHOTS[2][1]:
        u = clamp((t - SHOTS[2][0]) / (SHOTS[2][1] - SHOTS[2][0]))
        z = 1.01 + 0.036 * u
        base, mfn = kb_crop(scenes["s03"], z, 0.0, -0.006 * u)
        sx = 0

    elif t < SHOTS[3][1]:
        u = clamp((t - SHOTS[3][0]) / (SHOTS[3][1] - SHOTS[3][0]))
        z = 1.0 + 0.024 * u
        if t < T_SLIDER1_0:
            base, mfn = kb_crop(scenes["s02a"], z, 0.0, 0.0)
            sx = 0
        elif t < T_SLIDER1_1:
            a_old, mfn = kb_crop(scenes["s02a"], z, 0.0, 0.0)
            a_new, _ = kb_crop(scenes["s02b"], z, 0.0, 0.0)
            p1 = ease_in_out_cubic((t - T_SLIDER1_0) / (T_SLIDER1_1 - T_SLIDER1_0))
            sx = int(round(W * p1))
            base = a_old.copy()
            if sx > 0:
                base[:, :sx] = a_new[:, :sx]
        elif t < T_SLIDER2_0:
            base, mfn = kb_crop(scenes["s02b"], z, 0.0, 0.0)
            sx = W
        elif t < T_SLIDER2_1:
            a_old, mfn = kb_crop(scenes["s02b"], z, 0.0, 0.0)
            a_new, _ = kb_crop(scenes["s02c"], z, 0.0, 0.0)
            p2 = ease_in_out_cubic((t - T_SLIDER2_0) / (T_SLIDER2_1 - T_SLIDER2_0))
            sx = int(round(W * p2))
            base = a_old.copy()
            if sx > 0:
                base[:, :sx] = a_new[:, :sx]
        else:
            base, mfn = kb_crop(scenes["s02c"], z, 0.0, 0.0)
            sx = W
    else:
        u = clamp((t - SHOTS[4][0]) / (SHOTS[4][1] - SHOTS[4][0]))
        z = 1.0 + 0.036 * u
        base, mfn = kb_crop(scenes["s04"], z, -0.008 * u, 0.006 * u)
        sx = 0

    for k in range(1, len(SHOTS)):
        ts = SHOTS[k][0]
        if abs(t - ts) < 0.16:
            fade = 1.0 - 0.35 * (1.0 - abs(t - ts) / 0.16)
            base = (base.astype(np.float32) * fade).astype(np.uint8)

    base = np.clip(base.astype(np.float32) * vig, 0, 255).astype(np.uint8)
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay, "RGBA")

    a_brand = 1.0 - smoothstep(T_OUTRO_0 - 0.1, T_OUTRO_0 + 0.4, t)
    draw_brand_corner(draw, fonts, alpha=a_brand)

    # ---------------- SHOT 0: 4L HERO + X-RAY SCALE SCANNER ----------------
    if t < SHOTS[0][1]:
        a0 = smoothstep(0.35, 0.95, t) * (1.0 - smoothstep(14.95, 15.45, t))
        draw_callout(
            draw, fonts,
            anchor=mfn(0.49, 0.50), box_pos=(66, 258),
            title="TEXTBOOK 4-LAYER STACKUP",
            sub="SIG / GND / PWR / SIG · 1.6 mm FR-4",
            accent=C_GOLD, alpha=a0,
        )
        if T_XRAY_0 <= t <= T_XRAY_1 + 0.25:
            a_sc = smoothstep(T_XRAY_0, T_XRAY_0 + 0.2, t) * (1.0 - smoothstep(T_XRAY_1 - 0.1, T_XRAY_1 + 0.22, t))
            if a_sc > 0.01 and 15 < sx < W - 15:
                draw.line([(sx, 400), (sx, 1260)], fill=(*C_CYAN, int(90 * a_sc)), width=14)
                draw.line([(sx, 400), (sx, 1260)], fill=(*C_CYAN, int(250 * a_sc)), width=3)
                lbl = "X-RAY CROSS-SECTION · 1.6 mm"
                tb = draw.textbbox((0, 0), lbl, font=fonts["card_s"])
                lw = tb[2] - tb[0]
                px0 = clamp(sx - lw // 2 - 14, 30, W - lw - 58)
                draw.rounded_rectangle((px0, 406, px0 + lw + 28, 438), radius=8,
                                       fill=(8, 22, 34, int(235 * a_sc)), outline=(*C_CYAN, int(225 * a_sc)), width=1)
                draw.text((px0 + 14, 413), lbl, font=fonts["card_s"], fill=(*C_CYAN, int(252 * a_sc)))

        if t > 11.20:
            a_xr = smoothstep(11.20, 11.80, t) * a0
            draw_callout(
                draw, fonts,
                anchor=mfn(0.49, 0.675), box_pos=(66, 1295),
                title="REAL 1.6 mm SCALE REVEALED",
                sub="0.12 mm PREPREGS · 1.22 mm CORE!",
                accent=C_AMBER, alpha=a_xr,
            )

    # ---------------- SHOT 1: TRUE 1:10:1 SCALE + 0.3 nF MYTH + L4 SPLIT TRAP ----------------
    elif t < SHOTS[1][1]:
        a1 = smoothstep(15.70, 16.30, t) * (1.0 - smoothstep(58.25, 58.75, t))

        # Layer tags cleanly along the left edge (x≈0.02..0.16)
        for ny, txt, col in [(0.415, "L1 SIG", C_GOLD), (0.466, "L2 GND", C_CYAN),
                             (0.590, "L3 PWR", C_AMBER), (0.638, "L4 SIG", C_CRIMSON)]:
            px, py = mfn(0.085, ny)
            tb = draw.textbbox((0, 0), txt, font=fonts["badge"])
            lw = tb[2] - tb[0]
            draw.rounded_rectangle((px - lw // 2 - 8, py - 12, px + lw // 2 + 8, py + 13), radius=6,
                                   fill=(8, 13, 21, int(218 * a1)), outline=(*col, int(195 * a1)), width=1)
            draw.text((px - lw // 2, py - 7), txt, font=fonts["badge"], fill=(*col, int(250 * a1)))

        # Phase 1A (16.5..29.0s): Exact real-scale dimension brackets (0.12 mm prepreg vs 1.22 mm 10x core!)
        a_dim = smoothstep(16.6, 17.4, t) * (1.0 - smoothstep(28.6, 29.5, t)) * a1
        if a_dim > 0.01:
            p_pr0 = mfn(0.84, 0.422)
            p_pr1 = mfn(0.84, 0.464)
            draw_dim_bracket_vertical(draw, fonts, p_pr0[0], p_pr0[1], p_pr1[1],
                                      "PREPREG: 0.12 mm", C_CYAN, side="left", alpha=a_dim)
            p_c0 = mfn(0.84, 0.472)
            p_c1 = mfn(0.84, 0.584)
            draw_dim_bracket_vertical(draw, fonts, p_c0[0], p_c0[1], p_c1[1],
                                      "CORE: 1.22 mm (10x!)", C_AMBER, side="left", alpha=smoothstep(22.2, 23.0, t) * a_dim)

        # Live EXT-1 SI/PI HUD (fades in at 29.2s)
        a_hud = smoothstep(29.0, 29.8, t) * a1
        # L4 Impedance jumps 50.1 -> 135.2 Ohm & EMI jumps 0 -> 21.0 dB at 47.8s as L4 split is exposed!
        p_split = smoothstep(47.6, 49.4, t)
        draw_stackup_sipi_hud(
            draw, fonts,
            stack_name="4L SIG/GND/PWR/SIG",
            z_l4_ohm=50.1 + (135.2 - 50.1) * p_split,
            emi_db=21.0 * p_split,
            c_plane_nf=0.30,
            status_ok=False,
            alpha=a_hud,
        )

        # Phase 1B (29.5..43.2s): 0.30 nF Myth + 731 MHz Cavity Standing-Wave Resonance inside L2-L3!
        a_cav = smoothstep(29.5, 30.6, t) * (1.0 - smoothstep(42.5, 43.4, t)) * a1
        if a_cav > 0.01:
            draw_cavity_resonance_waves(draw, mfn, t, a_cav)
            draw_callout(
                draw, fonts,
                anchor=mfn(0.66, 0.525), box_pos=(66, 1298),
                title="0.30 nF CAP · 731 MHz RESONANCE",
                sub="1.22 mm CORE = ZERO USEFUL DECOUPLING",
                accent=C_CRIMSON, alpha=a_cav,
            )

        # Phase 1C (42.8..58.7s): L1 tight 50-Ohm loop vs HUGE 11.2x L4->L2 Return Loop through L3 PWR Split!!
        a_lp = smoothstep(42.8, 43.8, t) * a1
        if a_lp > 0.01:
            # Tiny clean cyan loop on L1->L2 (0.12 mm)
            p_l1_a, p_l1_b = mfn(0.58, 0.421), mfn(0.76, 0.421)
            p_l2_b, p_l2_a = mfn(0.76, 0.466), mfn(0.58, 0.466)
            draw_animated_loop(
                draw, [p_l1_a, p_l1_b, p_l2_b, p_l2_a, p_l1_a], t,
                (175, 245, 255), C_CYAN, alpha=a_lp, width=4, speed=0.85, fill_tint=C_CYAN,
                label="L1 OVER GND: H=0.12mm (50.1 Ohm)", label_pos=mfn(0.66, 0.360), font=fonts["badge"],
            )

            # Giant crimson loop from L4 bottom trace UP THROUGH THE L3 PWR SPLIT all the way to L2 GND (1.36 mm = 11.2x!)
            p_b1, p_b2 = mfn(0.57, 0.631), mfn(0.77, 0.631)
            p_t2, p_t1 = mfn(0.77, 0.470), mfn(0.57, 0.470)
            draw_animated_loop(
                draw, [p_b1, p_b2, p_t2, p_t1, p_b1], t,
                (255, 225, 195), C_CRIMSON, alpha=smoothstep(44.2, 45.4, t) * a_lp,
                width=5, speed=0.45, fill_tint=C_CRIMSON,
                label="L4 OVER PWR SPLIT: 11.2x LOOP (+21 dB!)", label_pos=mfn(0.68, 0.668), font=fonts["badge"],
            )

            # Point directly to the L3 PWR split gap!
            draw_callout(
                draw, fonts,
                anchor=mfn(0.67, 0.590), box_pos=(66, 1388),
                title="L3 POWER PLANE SPLIT",
                sub="Z0 JUMPS 50 -> 135 Ohm · +21 dB EMI",
                accent=C_CRIMSON, alpha=smoothstep(46.8, 47.6, t) * a_lp,
            )

    # ---------------- SHOT 2: L1 -> L4 VIA TRANSITION RETURN DETOUR TO DISTANT CAP ----------------
    elif t < SHOTS[2][1]:
        a2 = smoothstep(59.00, 59.60, t) * (1.0 - smoothstep(70.25, 70.75, t))

        draw_stackup_sipi_hud(
            draw, fonts,
            stack_name="4L L1->L4 VIA TRAP",
            z_l4_ohm=135.2, emi_db=21.0, c_plane_nf=0.30,
            status_ok=False, alpha=a2,
        )

        # Signal path (cyan): L1 -> down left hollow signal via (x≈0.26) -> L4 bottom
        sig_pts = [mfn(0.05, 0.422), mfn(0.265, 0.432), mfn(0.265, 0.648), mfn(0.05, 0.635)]
        draw_animated_loop(
            draw, sig_pts, t, (180, 248, 255), C_CYAN, alpha=a2, width=5, speed=0.75,
        )

        # Return current detour (HUGE crimson loop):
        # L2 GND (x=0.34, y=0.482) -> right to left cap via (0.60, 0.500) -> UP through 0402 cap (0.60->0.76, y=0.405) -> DOWN right cap via to L3 PWR (0.76, 0.660) -> left to signal via (0.34, 0.635)
        detour_pts = [
            mfn(0.35, 0.478),
            mfn(0.60, 0.495),
            mfn(0.60, 0.415),
            mfn(0.76, 0.418),
            mfn(0.76, 0.655),
            mfn(0.35, 0.632),
        ]
        draw_animated_loop(
            draw, detour_pts, t, (255, 222, 185), C_CRIMSON,
            alpha=smoothstep(60.2, 61.2, t) * a2, width=5, speed=0.48, fill_tint=C_CRIMSON,
        )

        draw_callout(
            draw, fonts,
            anchor=mfn(0.265, 0.530), box_pos=(66, 360),
            title="L1 -> L4 SIGNAL VIA",
            sub="NO DIRECT L2-L3 RETURN PATH!",
            accent=C_CYAN, alpha=a2,
        )
        draw_callout(
            draw, fonts,
            anchor=mfn(0.72, 0.405), box_pos=(66, 1300),
            title="DETOUR VIA DISTANT 0402 CAP",
            sub="GIANT RETURN LOOP RADIATES EMI",
            accent=C_CRIMSON, alpha=smoothstep(63.4, 64.2, t) * a2,
        )

    # ---------------- SHOT 3: DOUBLE INTERACTIVE SPLIT-SCANNER (4L SGGS -> 6L PRO) ----------------
    elif t < SHOTS[3][1]:
        a3 = smoothstep(71.00, 71.60, t) * (1.0 - smoothstep(105.15, 105.65, t))
        p1 = ease_in_out_cubic(clamp((t - T_SLIDER1_0) / (T_SLIDER1_1 - T_SLIDER1_0)))
        p2 = ease_in_out_cubic(clamp((t - T_SLIDER2_0) / (T_SLIDER2_1 - T_SLIDER2_0)))

        z_now = 135.2 + (50.1 - 135.2) * p1
        emi_now = 21.0 * (1.0 - p1)
        cap_now = 0.30 + (7.30 - 0.30) * p2
        if p2 > 0.5:
            sname = "6L TIGHT PWR/GND"
        elif p1 > 0.5:
            sname = "4L SIG/GND/GND/SIG"
        else:
            sname = "4L SIG/GND/PWR/SIG"

        draw_stackup_sipi_hud(
            draw, fonts,
            stack_name=sname,
            z_l4_ohm=z_now, emi_db=emi_now, c_plane_nf=cap_now,
            status_ok=(p1 > 0.55), alpha=a3,
        )

        # Slider #1 visual bar (4L SGGS + GND Stitching Via)
        if T_SLIDER1_0 <= t <= T_SLIDER1_1:
            a_s1 = smoothstep(T_SLIDER1_0, T_SLIDER1_0 + 0.25, t) * (1.0 - smoothstep(T_SLIDER1_1 - 0.25, T_SLIDER1_1, t))
            draw_split_scanner_bar(
                draw, fonts, sx,
                "4L SGGS + GND VIA · 50 Ohm", "4L SGPS SPLIT · 135 Ohm",
                C_EMERALD, alpha=a_s1,
            )

        # After Slider #1 completes: draw BOTH symmetric tiny 0.12 mm emerald loops + direct GND stitching via return!!
        if t > T_SLIDER1_1 - 0.35 and t < T_SLIDER2_0 + 0.45:
            a_fix1 = smoothstep(T_SLIDER1_1 - 0.35, T_SLIDER1_1 + 0.45, t) * (1.0 - smoothstep(T_SLIDER2_0 - 0.1, T_SLIDER2_0 + 0.45, t)) * a3
            if a_fix1 > 0.01:
                # Top tiny emerald loop (L1-L2, 0.12 mm)
                draw_animated_loop(
                    draw, [mfn(0.60, 0.421), mfn(0.84, 0.421), mfn(0.84, 0.466), mfn(0.60, 0.466), mfn(0.60, 0.421)],
                    t, (185, 255, 224), C_EMERALD, alpha=a_fix1, width=4, speed=0.85, fill_tint=C_EMERALD,
                    label="L1 <-> L2 GND: 0.12 mm (50.1 Ohm)", label_pos=mfn(0.73, 0.362), font=fonts["badge"],
                )
                # Bottom tiny emerald loop (L4-L3 SOLID GND, 0.12 mm!)
                draw_animated_loop(
                    draw, [mfn(0.60, 0.631), mfn(0.84, 0.631), mfn(0.84, 0.590), mfn(0.60, 0.590), mfn(0.60, 0.631)],
                    t, (185, 255, 224), C_EMERALD, alpha=a_fix1, width=4, speed=0.85, fill_tint=C_EMERALD,
                    label="L4 <-> L3 SOLID GND: 0.12 mm (-21 dB!)", label_pos=mfn(0.68, 0.680), font=fonts["badge"],
                )
                # Direct vertical cyan-emerald return current bridge straight through the adjacent GND stitching via!
                draw_animated_loop(
                    draw, [mfn(0.34, 0.466), mfn(0.506, 0.466), mfn(0.506, 0.590), mfn(0.34, 0.590)],
                    t, (195, 252, 255), C_CYAN, alpha=a_fix1, width=5, speed=0.75,
                )
                draw_callout(
                    draw, fonts,
                    anchor=mfn(0.506, 0.525), box_pos=(66, 1340),
                    title="ADJACENT GND STITCHING VIA",
                    sub="DIRECT L2 <-> L3 RETURN · ZERO DETOUR",
                    accent=C_CYAN, alpha=smoothstep(86.5, 87.3, t) * a_fix1,
                )

        # Slider #2 visual bar (6-Layer Tight PWR/GND Pair)
        if T_SLIDER2_0 <= t <= T_SLIDER2_1:
            a_s2 = smoothstep(T_SLIDER2_0, T_SLIDER2_0 + 0.25, t) * (1.0 - smoothstep(T_SLIDER2_1 - 0.25, T_SLIDER2_1, t))
            draw_split_scanner_bar(
                draw, fonts, sx,
                "6L TIGHT PWR/GND · 7.3 nF", "4L THICK CORE · 0.3 nF",
                C_GOLD, alpha=a_s2,
            )

        # After Slider #2 completes: highlight the razor-thin 2-mil tightly coupled central PWR/GND pair (7.3 nF = 24x!)
        if t > T_SLIDER2_1 - 0.25:
            a_6l = smoothstep(T_SLIDER2_1 - 0.25, T_SLIDER2_1 + 0.45, t) * a3
            # Subtle golden capacitive E-field glow right inside the 2-mil central film between L3 PWR and L4 GND
            p_f0 = mfn(0.56, 0.520)
            p_f1 = mfn(0.98, 0.538)
            pulse = 0.72 + 0.28 * math.sin(t * 7.5)
            draw.rectangle((p_f0[0], p_f0[1], p_f1[0], p_f1[1]), fill=(*C_GOLD, int(115 * a_6l * pulse)))
            # Crisp 6-layer tags on the left
            for ny, txt, col in [(0.415, "L1 SIG", C_WHITE), (0.466, "L2 GND", C_EMERALD),
                                 (0.517, "L3 PWR", C_GOLD), (0.542, "L4 GND", C_CYAN),
                                 (0.590, "L5 GND", C_EMERALD), (0.638, "L6 SIG", C_WHITE)]:
                px, py = mfn(0.085, ny)
                tb = draw.textbbox((0, 0), txt, font=fonts["card_s"])
                lw = tb[2] - tb[0]
                draw.rounded_rectangle((px - lw // 2 - 7, py - 10, px + lw // 2 + 7, py + 11), radius=5,
                                       fill=(8, 13, 21, int(222 * a_6l)), outline=(*col, int(190 * a_6l)), width=1)
                draw.text((px - lw // 2, py - 7), txt, font=fonts["card_s"], fill=(*col, int(250 * a_6l)))

            draw_callout(
                draw, fonts,
                anchor=mfn(0.76, 0.529), box_pos=(66, 1305),
                title="6L TIGHT PWR/GND PAIR (2 mil)",
                sub="INTERPLANE CAP JUMPS 24x: 0.3 -> 7.3 nF",
                accent=C_GOLD, alpha=a_6l,
            )

    # ---------------- SHOT 4: DESIGN RULE CARD & CENTERED OUTRO ----------------
    else:
        draw_design_rule_card(draw, fonts, t)
        draw_centered_outro(draw, fonts, t)

    draw_subtitle(draw, fonts, t)

    ov = np.array(overlay, dtype=np.float32)
    a = ov[:, :, 3:4] / 255.0
    out = base.astype(np.float32) * (1.0 - a) + ov[:, :, :3] * a
    return np.clip(out, 0, 255).astype(np.uint8)


def load_all_scenes() -> dict:
    s2b = fit_frame(SCENES_DIR / "s02b_4l_good_sggs.png")
    s2c_raw = fit_frame(SCENES_DIR / "s02c_6l_pro_stackup.png")
    return {
        "s01a": fit_frame(SCENES_DIR / "s01a_stackup_4l_hero.png"),
        "s01b": fit_frame(SCENES_DIR / "s01b_stackup_xray_core.png"),
        "s02a": fit_frame(SCENES_DIR / "s02a_4l_bad_sgps.png"),
        "s02b": s2b,
        "s02c": heal_s02c_gnd_via_barrel(s2b, s2c_raw),
        "s03":  fit_frame(SCENES_DIR / "s03_l1_l4_via_detour.png"),
        "s04":  fit_frame(SCENES_DIR / "s04_multilayer_toolkit_board.png"),
    }


def run_preview():
    out_dir = Path("/tmp/stackup_preview")
    out_dir.mkdir(parents=True, exist_ok=True)
    scenes = load_all_scenes()
    fonts = load_fonts()
    vig = make_vignette_mask()

    key_frames = [
        ("01_s01a_hero",         4.20),
        ("02_s01_xray_scan",    11.75),
        ("03_s02a_true_scale",  25.50),
        ("04_s02a_cavity_731",  36.50),
        ("05_s02a_l4_split",    53.50),
        ("06_s03_via_detour",   66.20),
        ("07_s02_slider1_sggs", 78.60),
        ("08_s02b_dual_gnd",    90.20),
        ("09_s02_slider2_6l",   97.60),
        ("10_s02c_6l_tight",   103.50),
        ("11_act5_rule",       115.40),
        ("12_outro",           119.50),
    ]
    thumbs = []
    for name, ts in key_frames:
        fi = min(N_FRAMES - 1, int(round(ts * FPS)))
        fr = render_frame(fi, scenes, fonts, vig)
        p = out_dir / f"{name}.jpg"
        Image.fromarray(fr).save(p, quality=92)
        thumbs.append(Image.fromarray(fr).resize((270, 480), Image.LANCZOS))
        print(f"Previewed {p}")

    sheet = Image.new("RGB", (270 * 4, 480 * 3))
    for i, th in enumerate(thumbs):
        sheet.paste(th, ((i % 4) * 270, (i // 4) * 480))
    sp = out_dir / "sheet_12.jpg"
    sheet.save(sp, quality=92)
    print(f"Saved {sp}")


def run_production():
    t0 = time.time()
    print(f"[1/3] Mastering 2-pass EBU R128 -14.0 LUFS voice-00 + SI/PI SFX stereo audio ({DURATION:.2f}s)...")
    master_wav = build_audio_master()

    print(f"[2/3] Loading unified Midnight-Blue PCB Stackup assets & streaming {N_FRAMES} frames...")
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
    ap.add_argument("--preview", action="store_true", help="Render 12 keyframe previews + 4x3 contact sheet")
    args = ap.parse_args()
    if args.preview:
        run_preview()
    else:
        run_production()
