#!/usr/bin/env python3
"""
================================================================================
SMTInsider Shared Cinema-Interactive v6.0 High-Density UI/VFX/Audio Kit
================================================================================
Unified reusable toolkit matching the approved #07 v2 / #10 v3 visual standard:
  - Pure RGB palette + Inter / JetBrainsMono font cache
  - Glass cards, pills, metric tiles, 7-segment top chrome, live captions
  - Animated lab cursor with click ripples
  - Circular 2.2x optical microscope loupe (RGBA-safe)
  - Interactive lab sliders & gold < SLIDE > hardware split-caliper
  - Smooth optical focus-rack transitions & vignette scrims
  - Golden Anamorphic Sonar Outro wrapper
  - Broadcast -14.0 LUFS mastering engine + thematic lab Foley generators
================================================================================
"""
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _cinema_v6_core import render_outro_sonar

W, H = 1080, 1920
FPS = 30
SR = 48000
FFMPEG = "/tmp/c2v-bin/ffmpeg"

# Unified v6.0 Broadcast Palette
BG_DARK  = (8, 13, 24)
CARD_BG  = (10, 16, 28)
CARD_BDR = (56, 76, 108)
WHITE    = (246, 250, 255)
SLATE    = (164, 180, 206)
MUTED    = (118, 136, 166)
CRIMSON  = (255, 68, 86)
CORAL    = (255, 118, 84)
AMBER    = (255, 184, 48)
GOLD     = (255, 214, 92)
CYAN     = (56, 214, 255)
ELECTRIC = (138, 174, 255)
EMERALD  = (38, 226, 150)
VIOLET   = (176, 124, 255)

_FONT_CACHE = {}
_LOUPE_MASK_CACHE = {}
_VIG_CACHE = {}


def F(kind: str, size: int):
    key = (kind, size)
    if key not in _FONT_CACHE:
        p = {
            "heavy": "/tmp/ttf/Inter-Bold.ttf",
            "bold": "/tmp/ttf/Inter-Bold.ttf",
            "reg": "/tmp/ttf/Inter-Regular.ttf",
            "mono": "/tmp/ttf/JetBrainsMono-Bold.ttf",
            "mono_reg": "/tmp/ttf/JetBrainsMono-Regular.ttf",
        }.get(kind, "/tmp/ttf/Inter-Bold.ttf")
        _FONT_CACHE[key] = ImageFont.truetype(p, size)
    return _FONT_CACHE[key]


def clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else (hi if v > hi else v)


def lerp(a, b, t):
    return a + (b - a) * t


def ease(t):
    t = clamp(t)
    return t * t * (3.0 - 2.0 * t)


def ease_out(t):
    t = clamp(t)
    return 1.0 - (1.0 - t) ** 3


def lerp_rgb(c1, c2, t):
    t = clamp(t)
    return (
        int(round(c1[0] + (c2[0] - c1[0]) * t)),
        int(round(c1[1] + (c2[1] - c1[1]) * t)),
        int(round(c1[2] + (c2[2] - c1[2]) * t)),
    )


def apply_vignette(img_rgb: Image.Image, strength: float = 0.34) -> Image.Image:
    key = round(strength, 2)
    if key not in _VIG_CACHE:
        arr = np.zeros((H, W, 4), dtype=np.uint8)
        arr[..., 0], arr[..., 1], arr[..., 2] = 6, 10, 18
        top_h = 310
        bot_h = 560
        yt = np.linspace(1.0, 0.0, top_h, dtype=np.float32) ** 1.4
        yb = np.linspace(0.0, 1.0, bot_h, dtype=np.float32) ** 1.35
        ta = min(245, int(190 + strength * 120))
        ba = min(248, int(210 + strength * 95))
        arr[:top_h, :, 3] = (yt[:, None] * ta).astype(np.uint8)
        arr[H - bot_h:, :, 3] = np.maximum(
            arr[H - bot_h:, :, 3], (yb[:, None] * ba).astype(np.uint8)
        )
        _VIG_CACHE[key] = Image.fromarray(arr, mode="RGBA")
    out = img_rgb.convert("RGB").copy()
    sc = _VIG_CACHE[key]
    out.paste(sc, (0, 0), sc)
    return out


def apply_focus_rack(img_rgb: Image.Image, strength: float) -> Image.Image:
    s = clamp(strength, 0.0, 1.0)
    if s <= 0.02:
        return img_rgb
    return img_rgb.filter(ImageFilter.GaussianBlur(radius=s * 14.0))


def draw_glass_card(d, box, radius=16, bg=(10, 16, 28, 240), border=CYAN, border_alpha=220, bw=2):
    bc = border if len(border) == 4 else (border[0], border[1], border[2], border_alpha)
    bg_rgba = bg if len(bg) == 4 else (bg[0], bg[1], bg[2], 240)
    d.rounded_rectangle(box, radius=radius, fill=bg_rgba, outline=bc, width=bw)


def draw_pill(d, x, y, text, fg, anchor="lm", font_size=18, bg=(12, 18, 30), px=14, py=6):
    f = F("mono", font_size)
    bb = d.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    bw, bh = tw + px * 2, th + py * 2
    if anchor == "mm":
        x0, y0 = int(x - bw / 2), int(y - bh / 2)
    elif anchor == "rm":
        x0, y0 = int(x - bw), int(y - bh / 2)
    elif anchor == "lt":
        x0, y0 = int(x), int(y)
    else:  # "lm"
        x0, y0 = int(x), int(y - bh / 2)
    d.rounded_rectangle(
        [x0, y0, x0 + bw, y0 + bh], radius=bh // 2,
        fill=(bg[0], bg[1], bg[2], 244),
        outline=(fg[0], fg[1], fg[2], 235), width=2,
    )
    d.text((x0 + px, y0 + py - bb[1]), text, font=f, fill=fg + (255,))
    return bw, bh


def draw_metric_tile(d, box, label, value, sub, col=CYAN):
    x0, y0, x1, y1 = box
    draw_glass_card(d, box, radius=14, bg=(10, 15, 27, 242), border=col, border_alpha=200, bw=2)
    d.rounded_rectangle([x0 + 2, y0 + 2, x1 - 2, y0 + 8], radius=4, fill=col + (240,))
    d.text((x0 + 16, y0 + 16), label, font=F("mono", 15), fill=SLATE + (240,))
    d.text((x0 + 16, y0 + 40), value, font=F("bold", 30), fill=col + (255,))
    d.text((x0 + 16, y0 + 79), sub, font=F("mono", 14), fill=MUTED + (235,))


def draw_cursor(d, cx: float, cy: float, clicking: bool = False, accent=CYAN):
    x, y = int(round(cx)), int(round(cy))
    if clicking:
        d.ellipse([x - 24, y - 24, x + 24, y + 24], outline=accent + (235,), width=4)
        d.ellipse([x - 12, y - 12, x + 12, y + 12], outline=WHITE + (225,), width=2)
    pts = [
        (x, y), (x, y + 36), (x + 10, y + 28),
        (x + 18, y + 42), (x + 25, y + 38), (x + 17, y + 24), (x + 28, y + 23),
    ]
    d.polygon([(px + 3, py + 4) for px, py in pts], fill=(0, 0, 0, 175))
    d.polygon(pts, fill=WHITE + (255,), outline=(10, 16, 28, 255))


def draw_optical_loupe(
    frame_img: Image.Image,
    src_img: Image.Image,
    target_xy,
    loupe_xy,
    radius: int = 128,
    zoom: float = 2.2,
    rim_col=CYAN,
    label: str = "2.2x MACRO",
):
    """Circular 2.2x optical microscope loupe safely supporting both RGB & RGBA frames."""
    src_w, src_h = src_img.size
    tx, ty = int(round(target_xy[0])), int(round(target_xy[1]))
    lx, ly = int(round(loupe_xy[0])), int(round(loupe_xy[1]))
    half = max(12, int(round(radius / zoom)))
    sx0 = int(clamp(tx - half, 0, max(0, src_w - 2 * half)))
    sy0 = int(clamp(ty - half, 0, max(0, src_h - 2 * half)))
    patch = src_img.convert("RGB").crop((sx0, sy0, sx0 + 2 * half, sy0 + 2 * half)).resize(
        (radius * 2, radius * 2), Image.Resampling.BILINEAR
    )

    if radius not in _LOUPE_MASK_CACHE:
        m = Image.new("L", (radius * 2, radius * 2), 0)
        ImageDraw.Draw(m).ellipse([0, 0, radius * 2 - 1, radius * 2 - 1], fill=255)
        _LOUPE_MASK_CACHE[radius] = m
    mask = _LOUPE_MASK_CACHE[radius]

    # Map target_xy to frame coords if src_img is cropped upper viewport
    # Callers pass target_xy in src_img coords; if src_img height < H, offset ty visually on frame
    fy_off = 0 if src_h == H else (218 if src_h == 820 else (298 if src_h == 740 else 0))
    ftx, fty = tx, ty + fy_off

    if frame_img.mode == "RGBA":
        frame_img.paste(patch.convert("RGBA"), (lx - radius, ly - radius), mask)
    else:
        frame_img.paste(patch, (lx - radius, ly - radius), mask)

    ov = Image.new("RGBA", frame_img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.ellipse([ftx - 22, fty - 22, ftx + 22, fty + 22], outline=rim_col + (245,), width=3)
    d.ellipse([ftx - 5, fty - 5, ftx + 5, fty + 5], fill=rim_col + (255,))
    ang = math.atan2(ly - fty, lx - ftx)
    d.line(
        [(ftx + 22 * math.cos(ang), fty + 22 * math.sin(ang)),
         (lx - radius * math.cos(ang), ly - radius * math.sin(ang))],
        fill=rim_col + (235,), width=3,
    )
    d.ellipse([lx - radius - 4, ly - radius - 4, lx + radius + 4, ly + radius + 4], outline=(10, 16, 28, 240), width=6)
    d.ellipse([lx - radius, ly - radius, lx + radius, ly + radius], outline=rim_col + (255,), width=4)
    d.line([(lx - 24, ly), (lx - 8, ly)], fill=rim_col + (205,), width=2)
    d.line([(lx + 8, ly), (lx + 24, ly)], fill=rim_col + (205,), width=2)
    d.line([(lx, ly - 24), (lx, ly - 8)], fill=rim_col + (205,), width=2)
    d.line([(lx, ly + 8), (lx, ly + 24)], fill=rim_col + (205,), width=2)
    draw_pill(d, lx, ly + radius + 12, label, rim_col, anchor="mm", font_size=16, bg=(10, 16, 28), px=12, py=4)
    if frame_img.mode == "RGBA":
        frame_img.alpha_composite(ov)
    else:
        frame_img.paste(ov, (0, 0), ov)


def draw_live_slider(d, box, label, val_str, val_u, col=CYAN):
    x0, y0, x1, y1 = box
    val_u = clamp(val_u)
    draw_glass_card(d, box, radius=14, bg=(10, 16, 28, 246), border=col, border_alpha=215, bw=2)
    d.text((x0 + 18, y0 + 10), label, font=F("mono", 17), fill=SLATE + (255,))
    f_v = F("mono", 21)
    bb = d.textbbox((0, 0), val_str, font=f_v)
    d.text((x1 - 18 - (bb[2] - bb[0]), y0 + 8), val_str, font=f_v, fill=col + (255,))
    tx0, tx1, ty = x0 + 22, x1 - 22, y1 - 24
    d.rounded_rectangle([tx0, ty - 6, tx1, ty + 6], radius=6, fill=(24, 34, 54, 255))
    hx = int(round(lerp(tx0, tx1, val_u)))
    if hx > tx0 + 4:
        d.rounded_rectangle([tx0, ty - 6, hx, ty + 6], radius=6, fill=col + (255,))
    d.ellipse([hx - 14, ty - 14, hx + 14, ty + 14], fill=WHITE + (255,), outline=col + (255,), width=4)
    return hx, ty


def draw_scale_bar(d, x, y, px_len=150, label="100 um"):
    d.rounded_rectangle([x - 10, y - 34, x + max(px_len, len(label) * 10) + 18, y + 14],
                        radius=8, fill=(8, 12, 22, 220), outline=(64, 84, 116, 200), width=1)
    d.line([(x, y), (x + px_len, y)], fill=WHITE + (255,), width=4)
    d.line([(x, y - 7), (x, y + 6)], fill=WHITE + (255,), width=3)
    d.line([(x + px_len, y - 7), (x + px_len, y + 6)], fill=WHITE + (255,), width=3)
    d.text((x + 6, y - 28), label, font=F("mono", 16), fill=GOLD + (255,))


def draw_split_caliper(
    left_img: Image.Image,
    right_img: Image.Image,
    ratio: float,
    left_label: str,
    right_label: str,
    left_col=CRIMSON,
    right_col=EMERALD,
    handle_y: int = 920,
) -> Image.Image:
    sx = int(clamp(ratio, 0.08, 0.92) * W)
    out = right_img.convert("RGB").copy()
    out.paste(left_img.convert("RGB").crop((0, 0, sx, H)), (0, 0))
    rgba = out.convert("RGBA")
    d = ImageDraw.Draw(rgba, "RGBA")
    # Crisp gold caliper line & < SLIDE > handle
    d.line([(sx, 240), (sx, 1345)], fill=(0, 0, 0, 175), width=9)
    d.line([(sx, 240), (sx, 1345)], fill=GOLD + (255,), width=4)
    draw_pill(d, sx, handle_y, "< SLIDE >", (12, 16, 24), anchor="mm", font_size=18, bg=GOLD, px=16, py=7)
    # Left & Right badges
    draw_pill(d, 40, 290, left_label, left_col, anchor="lm", font_size=17)
    draw_pill(d, W - 40, 290, right_label, right_col, anchor="rm", font_size=17)
    return rgba.convert("RGB")


def draw_top_chrome(d, t, total_dur, badge_txt, col, stands, active_idx):
    # 7-segment live act progress bar across top (y = 20..28)
    n = max(1, len(stands))
    gap = 8
    seg_w = (W - 80 - gap * (n - 1)) / n
    for i, (s0, s1, _, scol) in enumerate(stands):
        x0 = int(40 + i * (seg_w + gap))
        x1 = int(x0 + seg_w)
        d.rounded_rectangle([x0, 20, x1, 29], radius=4, fill=(28, 38, 56, 210))
        if i < active_idx:
            d.rounded_rectangle([x0, 20, x1, 29], radius=4, fill=scol + (245,))
        elif i == active_idx:
            frac = clamp((t - s0) / max(0.01, s1 - s0))
            fw = max(6, int((x1 - x0) * frac))
            d.rounded_rectangle([x0, 20, x0 + fw, 29], radius=4, fill=scol + (255,))
    # Left badge + Right timecode pill (y = 58)
    draw_pill(d, 40, 62, badge_txt, col, anchor="lm", font_size=17, bg=(10, 16, 28), px=16, py=5)
    mm, ss = int(t // 60), int(t % 60)
    tm, ts = int(total_dur // 60), int(total_dur % 60)
    draw_pill(d, W - 40, 62, f"{mm:02d}:{ss:02d} / {tm:02d}:{ts:02d}", WHITE, anchor="rm", font_size=17, bg=(10, 16, 28), px=16, py=5)


def draw_caption_bar(d, text, col=CYAN):
    """Broadcast bottom caption card (y = 1618..1738, clear of Shorts UI!)."""
    box = [48, 1620, W - 48, 1732]
    draw_glass_card(d, box, radius=18, bg=(8, 12, 22, 236), border=col, border_alpha=215, bw=2)
    f = F("bold", 27)
    # Auto-wrap to max 2 crisp centered lines
    words = text.split()
    lines, cur = [], ""
    max_w = W - 150
    for w in words:
        test = (cur + " " + w).strip()
        if d.textbbox((0, 0), test, font=f)[2] <= max_w or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    lines = lines[:2]
    cy = 1676
    if len(lines) == 1:
        bb = d.textbbox((0, 0), lines[0], font=f)
        d.text((W // 2 - (bb[2] - bb[0]) // 2, cy - (bb[3] - bb[1]) // 2 - bb[1]), lines[0], font=f, fill=WHITE + (255,))
    else:
        for idx, ln in enumerate(lines):
            bb = d.textbbox((0, 0), ln, font=f)
            yy = cy - 34 + idx * 38
            d.text((W // 2 - (bb[2] - bb[0]) // 2, yy - bb[1]), ln, font=f, fill=WHITE + (255,))


def render_sonar_outro(lt, dur, brand="SMTINSIDER", tagline="REAL-LAB ENGINEERING", cta="PCB TOOLKIT 3D v10"):
    return render_outro_sonar(lt, dur, lab_subtitle=tagline)


# ==============================================================================
# BROADCAST -14.0 LUFS AUDIO ENGINE & THEMATIC FOLEY GENERATORS
# ==============================================================================
def synth_click_sfx(freq=960.0, dur=0.10):
    n = int(SR * dur)
    t = np.linspace(0.0, dur, n, dtype=np.float32)
    env = np.exp(-t * 38.0)
    return ((np.sin(2.0 * np.pi * freq * t) + 0.35 * np.sin(2.0 * np.pi * freq * 1.5 * t)) * env * 0.28).astype(np.float32)


def synth_turret_sfx(dur=0.22):
    n = int(SR * dur)
    t = np.linspace(0.0, dur, n, dtype=np.float32)
    env = np.exp(-t * 22.0) + 0.7 * np.exp(-np.maximum(0.0, t - 0.08) * 42.0) * (t > 0.08)
    return ((np.sin(2.0 * np.pi * 520.0 * t) * 0.5 + np.sin(2.0 * np.pi * 1380.0 * t) * 0.35) * env * 0.32).astype(np.float32)


def synth_whoosh_sfx(dur=0.45, up=True):
    n = int(SR * dur)
    t = np.linspace(0.0, dur, n, dtype=np.float32)
    env = np.maximum(0.0, np.sin(np.pi * t / dur)) ** 1.6
    rng = np.random.default_rng(1003 if up else 2007)
    noise = rng.standard_normal(n).astype(np.float32)
    filt = np.convolve(noise, np.ones(18, dtype=np.float32) / 18.0, mode="same")
    f0, f1 = (110.0, 320.0) if up else (320.0, 110.0)
    tone = np.sin(2.0 * np.pi * (f0 + (f1 - f0) * (t / dur)) * t) * 0.25
    return ((filt * 0.7 + tone) * env * 0.36).astype(np.float32)


def synth_spark_sfx(dur=0.35):
    n = int(SR * dur)
    t = np.linspace(0.0, dur, n, dtype=np.float32)
    rng = np.random.default_rng(8008)
    snap = rng.standard_normal(n).astype(np.float32) * np.exp(-t * 30.0)
    crackle = np.sin(2.0 * np.pi * (2600.0 + 1900.0 * np.exp(-t * 20.0)) * t) * np.exp(-t * 17.0) * 0.45
    return ((snap * 0.78 + crackle) * 0.38).astype(np.float32)


def synth_sonar_ping(freq=587.33, dur=1.8):
    n = int(SR * dur)
    t = np.linspace(0.0, dur, n, dtype=np.float32)
    env = np.minimum(1.0, t / 0.06) * np.exp(-t * 1.45)
    sig = (np.sin(2.0 * np.pi * freq * t) + 0.45 * np.sin(2.0 * np.pi * freq * 1.5 * t) + 0.22 * np.sin(2.0 * np.pi * freq * 2.0 * t)) * env * 0.26
    return sig.astype(np.float32)


def master_cinema_audio(total_dur, vo_schedule, sfx_list, out_m4a, bed_freq=65.41, bed_gain=0.042):
    os.makedirs(os.path.dirname(os.path.abspath(out_m4a)), exist_ok=True)
    n_tot = int(round(total_dur * SR))
    t = np.linspace(0.0, total_dur, n_tot, dtype=np.float32)
    pad = (
        0.38 * np.sin(2.0 * np.pi * bed_freq * t)
        + 0.24 * np.sin(2.0 * np.pi * (bed_freq * 1.5) * t + 0.25 * np.sin(0.24 * t))
        + 0.16 * np.sin(2.0 * np.pi * (bed_freq * 2.0) * t)
        + 0.09 * np.sin(2.0 * np.pi * (bed_freq * 3.0) * t) * (0.5 + 0.5 * np.sin(0.40 * t))
    )
    beat = (t * 2.2) % 1.0
    pulse = np.exp(-beat * 14.0) * np.sin(2.0 * np.pi * 55.0 * t) * 0.24
    mix = ((pad + pulse) * bed_gain).astype(np.float32)
    fi, fo = min(n_tot, int(SR * 1.2)), min(n_tot, int(SR * 2.5))
    mix[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)
    mix[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)

    vo_env = np.zeros(n_tot, dtype=np.float32)
    vo_buf = np.zeros(n_tot, dtype=np.float32)
    bdir = os.path.dirname(os.path.abspath(out_m4a))

    for t_start, _, wav_path in vo_schedule:
        tmp = os.path.join(bdir, os.path.basename(wav_path) + ".48k.wav")
        subprocess.run([FFMPEG, "-y", "-v", "error", "-i", wav_path, "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", tmp], check=True)
        with wave.open(tmp, "rb") as wf:
            data = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
        pk = float(np.max(np.abs(data)))
        if pk > 1e-4:
            data *= (0.86 / pk)
        i0 = int(t_start * SR)
        i1 = min(n_tot, i0 + len(data))
        vo_buf[i0:i1] += data[:i1 - i0]
        vo_env[i0:i1] = 1.0
        os.remove(tmp)

    mix = mix * (1.0 - 0.58 * vo_env) + vo_buf

    for t_sec, sig, gain in sfx_list:
        i0 = int(t_sec * SR)
        if i0 >= n_tot:
            continue
        i1 = min(n_tot, i0 + len(sig))
        mix[i0:i1] += sig[:i1 - i0] * gain

    assert np.all(np.isfinite(mix))
    mix = np.clip(mix, -0.96, 0.96)
    raw_wav = os.path.join(bdir, "master_raw.wav")
    with wave.open(raw_wav, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes((mix * 32767.0).astype(np.int16).tobytes())

    subprocess.run([
        FFMPEG, "-y", "-v", "error", "-i", raw_wav,
        "-af", "loudnorm=I=-14.0:TP=-3.2:LRA=9,volume=+2.1dB,alimiter=limit=0.76:attack=0.5:release=50:level=disabled",
        "-ar", str(SR), "-ac", "2",
        "-c:a", "aac", "-b:a", "192k",
        "-aac_coder", "twoloop", "-aac_pns", "0", "-aac_is", "0", "-aac_tns", "0",
        out_m4a,
    ], check=True)
    os.remove(raw_wav)
    return out_m4a
