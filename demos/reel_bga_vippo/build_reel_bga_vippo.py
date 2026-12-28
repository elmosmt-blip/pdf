#!/usr/bin/env python3
"""
SMTInsider Reel #9 — BGA Via-in-Pad Solder Wicking & VIPPO (IPC-4761 Type VII · Cinema-Interactive v5)
======================================================================================================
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

Cinema-Interactive v5 Locked Standard (demos/SMTINSIDER_PRODUCTION_STANDARD.md):
  - 100% Unified Glossy Midnight-Blue HDI PCB + SEM Metallographic Cross-Section aesthetic
  - Live BGA Solder-Volume & IPC-A-610 X-Ray Void Telemetry HUD
  - Pixel-Aligned Metallographic Split-Scanner (Open Via Wicking -> IPC-4761 Type VII VIPPO)
  - Locked voice-00 narration + tactile SFX mastered via 2-pass EBU R128 (-14.0 LUFS, TP <= -1.1 dBFS)
  - 1080x1920 @ 30fps, 112.00 s (3,360 frames), H.264 High CRF 16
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
REEL_DIR = ROOT / "demos/reel_bga_vippo"
SCENES_DIR = REEL_DIR / "scenes"
AUDIO_DIR = REEL_DIR / "audio"
BUILD_DIR = REEL_DIR / "build"
BUILD_DIR.mkdir(parents=True, exist_ok=True)
OUT_MP4 = REEL_DIR / "SMTInsider_BGA_VIPPO_9x16.mp4"
FFMPEG = "/tmp/c2v-bin/ffmpeg"

W, H = 1080, 1920
FPS = 30
DURATION = 112.00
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

# Exact 5-Act Timeline synced to voice-00 RMS bursts (109.81 s speech -> 112.00 s master)
SHOTS = [
    (0.00,  15.00),  # Shot 0: s01a -> X-ray package ghost scanner -> s01b
    (15.00, 49.60),  # Shot 1: s02a (0.50 mm pitch, 16.6 nL vs 12.6 nL -76% drain, 18.1 kPa suction @ 245 C)
    (49.60, 69.90),  # Shot 2: 2A (49.6..61.8s s02b tented bottom -> 50% void) + 2B (61.8..69.9s s03 5x5 AXI X-ray)
    (69.90, 98.60),  # Shot 3: s02a -> Emerald VIPPO Split-Scanner -> s02c (epoxy plug, planarized Cu cap, <8% voids)
    (98.60, 112.00), # Shot 4: s04  (Progressive Design Rule Card + Centered SMTINSIDER Outro)
]

T_XRAY_0, T_XRAY_1 = 5.80, 8.80
T_SHOT2_SPLIT = 61.80
T_SLIDER_0, T_SLIDER_1 = 75.50, 83.50
T_OUTRO_0 = 107.60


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
# AUDIO MASTERING (voice-00 + SMT/X-Ray SFX -> 2-pass EBU R128 -14.0 LUFS)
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


def synth_suction_drop(dur=1.5, f0=520.0, f1=135.0, gain=1.0):
    """Downward resonant sweep symbolizing capillary solder wicking down the copper barrel."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.sin(np.pi * t / dur) ** 0.9
    f = f0 * ((f1 / f0) ** (t / dur))
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (0.60 * np.sin(ph) + 0.22 * np.sin(2 * ph)) * env * gain


def synth_alert_pulse(dur=0.55, f0=290.0, gain=1.0):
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
        (15.00, AUDIO_DIR / "vo_02_wicking.wav"),
        (49.60, AUDIO_DIR / "vo_03_tenting_trap.wav"),
        (69.90, AUDIO_DIR / "vo_04_vippo_fix.wav"),
        (98.60, AUDIO_DIR / "vo_05_rule.wav"),
    ]:
        add_stereo(mix, t0, read_wav_mono(path), gain=0.92, pan=0.0)

    # Tactile X-Ray / Reflow / VIPPO SFX synced to visual events
    add_stereo(mix, 5.80,  synth_sweep(2.4, 220.0, 780.0, 0.11), pan=0.0)
    add_stereo(mix, 36.40, synth_suction_drop(1.7, 520.0, 140.0, 0.11), pan=0.0)
    add_stereo(mix, 42.80, synth_alert_pulse(0.60, 265.0, 0.12), pan=-0.10)
    add_stereo(mix, 54.60, synth_alert_pulse(0.60, 305.0, 0.12), pan=0.12)
    add_stereo(mix, 61.80, synth_sweep(1.1, 320.0, 620.0, 0.09), pan=0.0)
    add_stereo(mix, 75.50, synth_sweep(1.7, 230.0, 820.0, 0.12), pan=-0.12)
    add_stereo(mix, 83.20, synth_chime((523.25, 659.25, 783.99), 1.00, 0.13), pan=0.12)
    add_stereo(mix, 98.90, synth_chime((440.0, 659.25), 0.75, 0.10), pan=0.0)
    add_stereo(mix, 107.60, synth_chime((523.25, 659.25, 783.99, 1046.5), 1.80, 0.13), pan=0.0)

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
# CINEMA-INTERACTIVE V5 UI + LIVE BGA VOLUME & IPC-A-610 VOID HUD
# ---------------------------------------------------------------------------
def draw_brand_corner(draw: ImageDraw.ImageDraw, fonts, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    a = int(255 * alpha)
    cx, cy = 68, 76
    draw.ellipse((cx - 13, cy - 13, cx + 13, cy + 13), outline=(*C_GOLD, a), width=2)
    draw.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), fill=(*C_GOLD, a))
    draw.text((92, 60), "SMTINSIDER", font=fonts["brand"], fill=(*C_WHITE, a))
    draw.text((93, 94), "HDI & SMT · BGA VIPPO", font=fonts["tag"], fill=(*C_MUTED, int(215 * alpha)))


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


def draw_bga_vippo_hud(draw: ImageDraw.ImageDraw, fonts,
                       mode_title: str, retained_nl: float, void_pct: float,
                       capillary_kpa: float, status_ok: bool, alpha: float = 1.0):
    """
    Live BGA Solder Volume & IPC-A-610 X-Ray Void Telemetry HUD (top-right, safe above BGA slice).
    Displays:
      - RETAINED BGA SOLDER (4.0 -> 16.6 nL, 24% -> 100%)
      - X-RAY VOID AREA (50.0% -> 6.5% vs IPC-A-610 25% LIMIT tick!)
      - CAPILLARY SUCTION (18.1 kPa -> 0.0 kPa SEALED)
    """
    if alpha <= 0.01:
        return
    x0, y0, x1, y1 = 482, 122, 1034, 422
    a = int(255 * alpha)
    bc = C_EMERALD if status_ok else C_CRIMSON
    draw.rounded_rectangle(
        (x0, y0, x1, y1), radius=14,
        fill=(7, 12, 20, int(238 * alpha)),
        outline=(*bc, int(140 * alpha)), width=2,
    )
    draw.text((x0 + 20, y0 + 14), f"AXI / REFLOW · {mode_title}", font=fonts["hud_lbl"], fill=(*C_GOLD, int(242 * alpha)))
    badge = "PASS" if status_ok else "FAIL"
    bg = (12, 54, 38) if status_ok else (62, 16, 20)
    draw.rounded_rectangle((x1 - 90, y0 + 11, x1 - 16, y0 + 36), radius=6,
                           fill=(*bg, int(235 * alpha)), outline=(*bc, int(205 * alpha)), width=1)
    draw.text((x1 - 73, y0 + 15), badge, font=fonts["hud_sm"], fill=(*bc, a))

    bx0, bx1 = x0 + 20, x1 - 20
    bw = bx1 - bx0

    # Row 1: RETAINED SOLDER VOLUME (target 16.6 nL = 100%)
    y_r1 = y0 + 52
    pct_ret = clamp(retained_nl / 16.6, 0.0, 1.0)
    c1 = C_EMERALD if pct_ret > 0.85 else (C_AMBER if pct_ret > 0.55 else C_CRIMSON)
    draw.text((bx0, y_r1), "BGA JOINT SOLDER (16.6 nL NOM)", font=fonts["card_s"], fill=(*C_TEXT, int(225 * alpha)))
    s1 = f"{retained_nl:.1f} nL ({int(round(pct_ret * 100))}%)"
    tb1 = draw.textbbox((0, 0), s1, font=fonts["hud_sm"])
    draw.text((bx1 - (tb1[2] - tb1[0]), y_r1), s1, font=fonts["hud_sm"], fill=(*c1, a))
    draw.rounded_rectangle((bx0, y_r1 + 24, bx1, y_r1 + 38), radius=4, fill=(22, 30, 44, int(220 * alpha)))
    draw.rounded_rectangle((bx0, y_r1 + 24, bx0 + max(10, int(bw * pct_ret)), y_r1 + 38), radius=4, fill=(*c1, int(232 * alpha)))

    # Row 2: X-RAY VOID AREA (vs IPC-A-610 25% LIMIT!)
    y_r2 = y0 + 114
    v_ok = void_pct <= 25.0
    c2 = C_EMERALD if v_ok else C_CRIMSON
    draw.text((bx0, y_r2), "X-RAY VOID AREA (IPC LIMIT 25%)", font=fonts["card_s"], fill=(*C_TEXT, int(225 * alpha)))
    s2 = f"{void_pct:.1f}%"
    tb2 = draw.textbbox((0, 0), s2, font=fonts["hud_sm"])
    draw.text((bx1 - (tb2[2] - tb2[0]), y_r2), s2, font=fonts["hud_sm"], fill=(*c2, a))
    draw.rounded_rectangle((bx0, y_r2 + 24, bx1, y_r2 + 38), radius=4, fill=(22, 30, 44, int(220 * alpha)))
    draw.rounded_rectangle((bx0, y_r2 + 24, bx0 + max(10, int(bw * clamp(void_pct / 60.0, 0.0, 1.0))), y_r2 + 38),
                           radius=4, fill=(*c2, int(232 * alpha)))
    t25 = bx0 + int(bw * (25.0 / 60.0))
    draw.line([(t25, y_r2 + 20), (t25, y_r2 + 42)], fill=(*C_WHITE, a), width=2)

    # Row 3: CAPILLARY SUCTION @ 245 C
    y_r3 = y0 + 176
    c3 = C_EMERALD if capillary_kpa < 2.0 else C_AMBER
    draw.text((bx0, y_r3), "CAPILLARY WICKING @ 245 C", font=fonts["card_s"], fill=(*C_TEXT, int(225 * alpha)))
    s3 = f"{capillary_kpa:.1f} kPa" if capillary_kpa >= 0.5 else "0.0 kPa (SEALED)"
    tb3 = draw.textbbox((0, 0), s3, font=fonts["hud_sm"])
    draw.text((bx1 - (tb3[2] - tb3[0]), y_r3), s3, font=fonts["hud_sm"], fill=(*c3, a))
    draw.rounded_rectangle((bx0, y_r3 + 24, bx1, y_r3 + 38), radius=4, fill=(22, 30, 44, int(220 * alpha)))
    draw.rounded_rectangle((bx0, y_r3 + 24, bx0 + max(10, int(bw * clamp(capillary_kpa / 20.0, 0.03, 1.0))), y_r3 + 38),
                           radius=4, fill=(*c3, int(232 * alpha)))

    # Footer big headline readout
    fy = y0 + 238
    draw.line([(bx0, fy - 9), (bx1, fy - 9)], fill=(45, 58, 78, int(180 * alpha)), width=1)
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


def draw_dim_bracket_horiz(draw: ImageDraw.ImageDraw, fonts, x0: float, x1: float, y: float,
                           label: str, color, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    a = int(255 * alpha)
    draw.line([(x0, y), (x1, y)], fill=(*color, a), width=2)
    draw.line([(x0, y - 9), (x0, y + 9)], fill=(*color, a), width=2)
    draw.line([(x1, y - 9), (x1, y + 9)], fill=(*color, a), width=2)
    xm = int((x0 + x1) * 0.5)
    tb = draw.textbbox((0, 0), label, font=fonts["badge"])
    lw = tb[2] - tb[0]
    draw.rounded_rectangle((xm - lw // 2 - 12, int(y) - 38, xm + lw // 2 + 12, int(y) - 10), radius=7,
                           fill=(8, 14, 22, int(232 * alpha)), outline=(*color, int(205 * alpha)), width=1)
    draw.text((xm - lw // 2, int(y) - 32), label, font=fonts["badge"], fill=(*color, a))


def draw_wicking_arrows(draw: ImageDraw.ImageDraw, mfn, t: float, alpha: float):
    """Animated crimson-amber downward capillary suction chevrons inside the open center copper via."""
    if alpha <= 0.01:
        return
    for k in range(4):
        u = (t * 0.95 + k * 0.25) % 1.0
        ny = 0.485 + u * 0.205
        p = mfn(0.500, ny)
        fade = math.sin(math.pi * u) * alpha
        a = int(245 * fade)
        w = 18
        draw.line([(p[0] - w, p[1] - 10), (p[0], p[1] + 6), (p[0] + w, p[1] - 10)],
                  fill=(*C_CRIMSON, int(115 * fade)), width=9)
        draw.line([(p[0] - w, p[1] - 10), (p[0], p[1] + 6), (p[0] + w, p[1] - 10)],
                  fill=(255, 224, 170, a), width=3)


def draw_outgassing_bubbles(draw: ImageDraw.ImageDraw, mfn, t: float, alpha: float):
    """Animated rising trapped gas/flux bubbles shooting up from bottom-tented via into the 50% BGA void."""
    if alpha <= 0.01:
        return
    for k in range(5):
        u = (t * 0.85 + k * 0.20) % 1.0
        ny = 0.675 - u * 0.210
        nx = 0.500 + 0.014 * math.sin(u * 10.0 + k * 1.9)
        p = mfn(nx, ny)
        r = 6 + 11 * u
        fade = math.sin(math.pi * u) * alpha
        draw.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r),
                     fill=(*C_AMBER, int(70 * fade)), outline=(*C_CRIMSON, int(235 * fade)), width=2)


def draw_split_scanner_bar(draw: ImageDraw.ImageDraw, fonts, split_x: int,
                           left_lbl: str, right_lbl: str, accent, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    a = int(255 * alpha)
    y_top, y_bot = 550, 1410
    draw.line([(split_x, y_top), (split_x, y_bot)], fill=(*accent, int(92 * alpha)), width=12)
    draw.line([(split_x, y_top), (split_x, y_bot)], fill=(*accent, a), width=3)

    cy = 606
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
    a_card = smoothstep(98.80, 99.55, t) * (1.0 - smoothstep(107.05, 107.70, t))
    if a_card <= 0.01:
        return
    x0, y0, x1, y1 = 64, 182, 1016, 650
    draw.rounded_rectangle(
        (x0, y0, x1, y1), radius=20,
        fill=(8, 13, 21, int(236 * a_card)),
        outline=(*C_GOLD, int(155 * a_card)), width=2,
    )
    draw.rectangle((x0 + 26, y0 + 28, x0 + 32, y0 + 132), fill=(*C_GOLD, int(248 * a_card)))
    draw.text((x0 + 50, y0 + 28), "DESIGN RULE · BGA VIPPO (IPC-4761 TYPE VII)", font=fonts["rule_k"], fill=(*C_GOLD, int(240 * a_card)))
    draw.text((x0 + 50, y0 + 62), "Never Leave Open Vias in BGA Pads", font=fonts["rule_h"], fill=(*C_WHITE, int(252 * a_card)))

    bullets = [
        (100.10, "<= 0.50 mm BGA pitch: specify IPC-4761 Type VII (VIPPO)"),
        (102.20, "Non-conductive epoxy fill + Cu cap planarized <= 25 um"),
        (104.30, "Never bottom-tent open pad vias (causes 50% gas voids)"),
    ]
    by = y0 + 150
    for bt, btxt in bullets:
        ab = smoothstep(bt, bt + 0.45, t) * a_card
        if ab > 0.01:
            draw.ellipse((x0 + 50, by + 10, x0 + 60, by + 20), fill=(*C_EMERALD, int(245 * ab)))
            draw.text((x0 + 76, by), btxt, font=fonts["rule_b"], fill=(*C_TEXT, int(248 * ab)))
        by += 54

    am = smoothstep(105.00, 105.65, t) * a_card
    if am > 0.01:
        my = y0 + 336
        draw.line([(x0 + 34, my - 16), (x1 - 34, my - 16)], fill=(46, 58, 78, int(190 * am)), width=1)
        draw.text((x0 + 44, my), "OPEN/TENT: -76% / 50% VOID", font=fonts["rule_m"], fill=(*C_CRIMSON, int(245 * am)))
        draw.text((x0 + 408, my), "VIPPO: 100% / <8% VOID", font=fonts["rule_m"], fill=(*C_EMERALD, int(245 * am)))
        draw.rounded_rectangle((x1 - 178, my - 7, x1 - 36, my + 32), radius=8,
                               fill=(14, 58, 42, int(235 * am)), outline=(*C_EMERALD, int(215 * am)), width=1)
        draw.text((x1 - 160, my), "IPC PASS", font=fonts["rule_m"], fill=(*C_EMERALD, int(252 * am)))
        draw.text((x0 + 44, my + 48), "IPC-4761 TYPE VII · IPC-A-610 VOID LIMIT <= 25% · 0.30 mm SAC305 (16.6 nL)",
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
    sub = "HDI & SMT RELIABILITY"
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
        px, py = -0.006 * u, 0.004 * u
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
        z = 1.0 + 0.026 * u
        base, mfn = kb_crop(scenes["s02a"], z, 0.0, 0.0)
        sx = 0

    elif t < SHOTS[2][1]:
        if t < T_SHOT2_SPLIT:
            u = clamp((t - SHOTS[2][0]) / (T_SHOT2_SPLIT - SHOTS[2][0]))
            z = 1.0 + 0.028 * u
            base, mfn = kb_crop(scenes["s02b"], z, 0.0, 0.0)
        else:
            u = clamp((t - T_SHOT2_SPLIT) / (SHOTS[2][1] - T_SHOT2_SPLIT))
            z = 1.0 + 0.034 * u
            base, mfn = kb_crop(scenes["s03"], z, 0.0, 0.0)
        sx = 0

    elif t < SHOTS[3][1]:
        u = clamp((t - SHOTS[3][0]) / (SHOTS[3][1] - SHOTS[3][0]))
        z = 1.0 + 0.024 * u
        if t < T_SLIDER_0:
            base, mfn = kb_crop(scenes["s02a"], z, 0.0, 0.0)
            sx = 0
        elif t < T_SLIDER_1:
            a_old, mfn = kb_crop(scenes["s02a"], z, 0.0, 0.0)
            a_new, _ = kb_crop(scenes["s02c"], z, 0.0, 0.0)
            p_sl = ease_in_out_cubic((t - T_SLIDER_0) / (T_SLIDER_1 - T_SLIDER_0))
            sx = int(round(W * p_sl))
            base = a_old.copy()
            if sx > 0:
                base[:, :sx] = a_new[:, :sx]
        else:
            base, mfn = kb_crop(scenes["s02c"], z, 0.0, 0.0)
            sx = W
    else:
        u = clamp((t - SHOTS[4][0]) / (SHOTS[4][1] - SHOTS[4][0]))
        z = 1.0 + 0.036 * u
        base, mfn = kb_crop(scenes["s04"], z, -0.006 * u, 0.005 * u)
        sx = 0

    for ts in [SHOTS[1][0], SHOTS[2][0], T_SHOT2_SPLIT, SHOTS[3][0], SHOTS[4][0]]:
        if abs(t - ts) < 0.16:
            fade = 1.0 - 0.35 * (1.0 - abs(t - ts) / 0.16)
            base = (base.astype(np.float32) * fade).astype(np.uint8)

    base = np.clip(base.astype(np.float32) * vig, 0, 255).astype(np.uint8)
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay, "RGBA")

    a_brand = 1.0 - smoothstep(T_OUTRO_0 - 0.1, T_OUTRO_0 + 0.4, t)
    draw_brand_corner(draw, fonts, alpha=a_brand)

    # ---------------- SHOT 0: BGA HERO + AXI X-RAY GHOST SCANNER ----------------
    if t < SHOTS[0][1]:
        a0 = smoothstep(0.35, 0.95, t) * (1.0 - smoothstep(14.45, 14.95, t))
        draw_callout(
            draw, fonts,
            anchor=mfn(0.49, 0.49), box_pos=(66, 256),
            title="0.50 mm PITCH BGA FPGA",
            sub="PASSES VISUAL · FAILS BENCH INTERMITTENTLY",
            accent=C_GOLD, alpha=a0,
        )
        if T_XRAY_0 <= t <= T_XRAY_1 + 0.25:
            a_sc = smoothstep(T_XRAY_0, T_XRAY_0 + 0.2, t) * (1.0 - smoothstep(T_XRAY_1 - 0.1, T_XRAY_1 + 0.22, t))
            if a_sc > 0.01 and 15 < sx < W - 15:
                draw.line([(sx, 480), (sx, 1340)], fill=(*C_CYAN, int(92 * a_sc)), width=14)
                draw.line([(sx, 480), (sx, 1340)], fill=(*C_CYAN, int(250 * a_sc)), width=3)
                lbl = "INDUSTRIAL AXI X-RAY SCAN"
                tb = draw.textbbox((0, 0), lbl, font=fonts["card_s"])
                lw = tb[2] - tb[0]
                px0 = clamp(sx - lw // 2 - 14, 30, W - lw - 58)
                draw.rounded_rectangle((px0, 486, px0 + lw + 28, 518), radius=8,
                                       fill=(8, 22, 34, int(235 * a_sc)), outline=(*C_CYAN, int(225 * a_sc)), width=1)
                draw.text((px0 + 14, 493), lbl, font=fonts["card_s"], fill=(*C_CYAN, int(252 * a_sc)))

        if t > 7.80:
            a_xr = smoothstep(7.80, 8.40, t) * a0
            draw_callout(
                draw, fonts,
                anchor=mfn(0.50, 0.50), box_pos=(66, 1320),
                title="STARVED & OPEN CENTER BALLS",
                sub="CAUSE: UNPLUGGED OPEN VIA IN BGA PAD",
                accent=C_CRIMSON, alpha=a_xr,
            )

    # ---------------- SHOT 1: OPEN VIA WICKING (16.6 nL -> 12.6 nL -76% DRAIN @ 18.1 kPa) ----------------
    elif t < SHOTS[1][1]:
        a1 = smoothstep(15.20, 15.80, t) * (1.0 - smoothstep(49.05, 49.55, t))

        # 0.50 mm Pitch dimension bracket between left healthy ball (x=0.175) & center ball (x=0.500)
        a_p = smoothstep(15.8, 16.5, t) * (1.0 - smoothstep(28.5, 29.3, t)) * a1
        if a_p > 0.01:
            p0 = mfn(0.175, 0.312)
            p1 = mfn(0.500, 0.312)
            draw_dim_bracket_horiz(draw, fonts, p0[0], p1[0], p0[1], "0.50 mm PITCH (NO DOGBONE)", C_CYAN, alpha=a_p)

        # Live BGA Solder-Volume HUD (appears at 21.5s; drains from 16.6 -> 4.0 nL at 36.2s!)
        a_hud = smoothstep(21.4, 22.2, t) * a1
        p_dr = smoothstep(35.8, 39.2, t)
        draw_bga_vippo_hud(
            draw, fonts,
            mode_title="OPEN VIA IN PAD",
            retained_nl=16.6 - 12.6 * p_dr,
            void_pct=4.0 + 44.0 * p_dr,
            capillary_kpa=18.1 * smoothstep(34.8, 36.8, t),
            status_ok=False,
            alpha=a_hud,
        )

        # Downward capillary suction chevrons inside the open copper barrel (36.0..49.5s)
        a_suck = smoothstep(35.8, 36.8, t) * a1
        if a_suck > 0.01:
            draw_wicking_arrows(draw, mfn, t, a_suck)
            # Highlight the starved open crack gap at top of center ball
            pg = mfn(0.500, 0.432)
            pulse = 0.65 + 0.35 * math.sin(t * 10.0)
            draw.ellipse((pg[0] - 85, pg[1] - 32, pg[0] + 85, pg[1] + 32),
                         outline=(*C_CRIMSON, int(235 * a_suck * pulse)), width=3)

            draw_callout(
                draw, fonts,
                anchor=mfn(0.500, 0.432), box_pos=(60, 272),
                title="STARVED OPEN JOINT",
                sub="-76% SOLDER LOST · CRACK",
                accent=C_CRIMSON, alpha=a_suck,
            )
            draw_callout(
                draw, fonts,
                anchor=mfn(0.500, 0.708), box_pos=(66, 1386),
                title="18.1 kPa CAPILLARY SUCTION @ 245 C",
                sub="12.6 nL SOLDER DRAINED DOWN 0.1 mm BARREL",
                accent=C_AMBER, alpha=smoothstep(38.2, 39.0, t) * a_suck,
            )

    # ---------------- SHOT 2: BOTTOM MASK TENTING TRAP (50% VOID + AXI X-RAY) ----------------
    elif t < SHOTS[2][1]:
        if t < T_SHOT2_SPLIT:
            a2a = smoothstep(49.80, 50.40, t) * (1.0 - smoothstep(T_SHOT2_SPLIT - 0.35, T_SHOT2_SPLIT, t))
            draw_bga_vippo_hud(
                draw, fonts,
                mode_title="MASK-TENTED VIA",
                retained_nl=14.2, void_pct=50.0, capillary_kpa=0.0,
                status_ok=False, alpha=a2a,
            )
            draw_outgassing_bubbles(draw, mfn, t, smoothstep(53.0, 54.0, t) * a2a)

            # Highlight the giant 50% gas void inside the center ball
            pv = mfn(0.500, 0.456)
            pulse = 0.70 + 0.30 * math.sin(t * 9.0)
            draw.ellipse((pv[0] - 88, pv[1] - 88, pv[0] + 88, pv[1] + 88),
                         outline=(*C_CRIMSON, int(230 * a2a * pulse)), width=3)

            draw_callout(
                draw, fonts,
                anchor=mfn(0.500, 0.456), box_pos=(60, 272),
                title="50% OUTGASSING VOID",
                sub="EXCEEDS IPC 25% LIMIT",
                accent=C_CRIMSON, alpha=smoothstep(54.2, 55.0, t) * a2a,
            )
            draw_callout(
                draw, fonts,
                anchor=mfn(0.500, 0.692), box_pos=(66, 1384),
                title="BOTTOM SOLDER-MASK TENTING",
                sub="TRAPS AIR & FLUX VOLATILES INSIDE BARREL",
                accent=C_AMBER, alpha=a2a,
            )
        else:
            a2b = smoothstep(T_SHOT2_SPLIT + 0.15, T_SHOT2_SPLIT + 0.70, t) * (1.0 - smoothstep(69.35, 69.85, t))
            draw_bga_vippo_hud(
                draw, fonts,
                mode_title="5x5 AXI X-RAY",
                retained_nl=14.2, void_pct=50.0, capillary_kpa=0.0,
                status_ok=False, alpha=a2b,
            )
            # Crisp red & green X-ray zone frames directly on s03_xray_inspection
            p_l0, p_l1 = mfn(0.145, 0.312), mfn(0.545, 0.692)
            draw.rounded_rectangle((p_l0[0], p_l0[1], p_l1[0], p_l1[1]), radius=12,
                                   outline=(*C_CRIMSON, int(225 * a2b)), width=3)
            p_r0, p_r1 = mfn(0.565, 0.312), mfn(0.845, 0.692)
            draw.rounded_rectangle((p_r0[0], p_r0[1], p_r1[0], p_r1[1]), radius=12,
                                   outline=(*C_EMERALD, int(225 * a2b)), width=3)

            draw_callout(
                draw, fonts,
                anchor=mfn(0.36, 0.42), box_pos=(60, 272),
                title="50% VOIDS · IPC FAIL",
                sub="FATIGUE CRACKS (>25%)",
                accent=C_CRIMSON, alpha=a2b,
            )
            draw_callout(
                draw, fonts,
                anchor=mfn(0.71, 0.62), box_pos=(1014, 1384),
                title="SOLID VIPPO BALLS · PASS",
                sub="<8% VOID AREA · UNIFORM",
                accent=C_EMERALD, alpha=a2b, align="right",
            )

    # ---------------- SHOT 3: EMERALD VIPPO SPLIT-SCANNER (OPEN VIA -> IPC-4761 TYPE VII) ----------------
    elif t < SHOTS[3][1]:
        a3 = smoothstep(70.10, 70.65, t) * (1.0 - smoothstep(98.05, 98.55, t))
        p_sl = ease_in_out_cubic(clamp((t - T_SLIDER_0) / (T_SLIDER_1 - T_SLIDER_0)))

        ret_now = 4.0 + (16.6 - 4.0) * p_sl
        void_now = 48.0 + (6.5 - 48.0) * p_sl
        cap_now = 18.1 * (1.0 - p_sl)

        draw_bga_vippo_hud(
            draw, fonts,
            mode_title="IPC-4761 TYPE VII" if p_sl > 0.5 else "OPEN VIA IN PAD",
            retained_nl=ret_now, void_pct=void_now, capillary_kpa=cap_now,
            status_ok=(p_sl > 0.55), alpha=a3,
        )

        if T_SLIDER_0 <= t <= T_SLIDER_1:
            a_bar = smoothstep(T_SLIDER_0, T_SLIDER_0 + 0.25, t) * (1.0 - smoothstep(T_SLIDER_1 - 0.25, T_SLIDER_1, t))
            draw_split_scanner_bar(
                draw, fonts, sx,
                "VIPPO (TYPE VII) · 100%", "OPEN VIA · -76% DRAIN",
                C_EMERALD, alpha=a_bar,
            )

        # Post-slider textbook VIPPO anatomy callouts on s02c!
        if t > T_SLIDER_1 - 0.35:
            a_ok = smoothstep(T_SLIDER_1 - 0.35, T_SLIDER_1 + 0.45, t) * a3

            # Subtle emerald outline around healthy center ball
            pb = mfn(0.500, 0.458)
            draw.ellipse((pb[0] - 118, pb[1] - 86, pb[0] + 118, pb[1] + 86),
                         outline=(*C_EMERALD, int(195 * a_ok)), width=3)

            draw_callout(
                draw, fonts,
                anchor=mfn(0.500, 0.458), box_pos=(60, 272),
                title="100% SOLDER · <8% VOID",
                sub="16.6 nL HOURGLASS JOINT",
                accent=C_EMERALD, alpha=a_ok,
            )
            draw_callout(
                draw, fonts,
                anchor=mfn(0.500, 0.508), box_pos=(60, 1384),
                title="PLANARIZED Cu CAP (<=25 um)",
                sub="FLAT UNBROKEN VIPPO PAD",
                accent=C_GOLD, alpha=smoothstep(85.2, 86.0, t) * a_ok,
            )
            draw_callout(
                draw, fonts,
                anchor=mfn(0.500, 0.605), box_pos=(1014, 1384),
                title="NON-CONDUCTIVE EPOXY PLUG",
                sub="ZERO AIR · ZERO WICKING",
                accent=C_CYAN, alpha=smoothstep(87.2, 88.0, t) * a_ok, align="right",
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
    out_dir = Path("/tmp/vippo_preview")
    out_dir.mkdir(parents=True, exist_ok=True)
    scenes = load_all_scenes()
    fonts = load_fonts()
    vig = make_vignette_mask()

    key_frames = [
        ("01_s01a_hero",        3.20),
        ("02_s01_xray_scan",    7.50),
        ("03_s02a_pitch",      20.00),
        ("04_s02a_wicking",    43.50),
        ("05_s02b_tented_50",  57.50),
        ("06_s03_axi_xray",    66.20),
        ("07_s02_slider_mid",  79.50),
        ("08_s02c_vippo_ok",   91.50),
        ("09_act5_rule",      105.80),
        ("10_outro",          110.00),
    ]
    thumbs = []
    for name, ts in key_frames:
        fi = min(N_FRAMES - 1, int(round(ts * FPS)))
        fr = render_frame(fi, scenes, fonts, vig)
        p = out_dir / f"{name}.jpg"
        Image.fromarray(fr).save(p, quality=92)
        thumbs.append(Image.fromarray(fr).resize((270, 480), Image.LANCZOS))
        print(f"Previewed {p}")

    sheet = Image.new("RGB", (270 * 5, 480 * 2))
    for i, th in enumerate(thumbs):
        sheet.paste(th, ((i % 5) * 270, (i // 5) * 480))
    sp = out_dir / "sheet_10.jpg"
    sheet.save(sp, quality=92)
    print(f"Saved {sp}")


def run_production():
    t0 = time.time()
    print(f"[1/3] Mastering 2-pass EBU R128 -14.0 LUFS voice-00 + HDI/AXI SFX stereo audio ({DURATION:.2f}s)...")
    master_wav = build_audio_master()

    print(f"[2/3] Loading unified Midnight-Blue BGA/VIPPO assets & streaming {N_FRAMES} frames...")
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
    ap.add_argument("--preview", action="store_true", help="Render 10 keyframe previews + 5x2 contact sheet")
    args = ap.parse_args()
    if args.preview:
        run_preview()
    else:
        run_production()
