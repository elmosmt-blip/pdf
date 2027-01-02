#!/usr/bin/env python3
"""
================================================================================
SMTInsider Reel #09 v2 — Cinema-Interactive v6.0 Master Builder
CASE-09: 0.5 mm BGA Open Via-in-Pad Solder Wicking vs IPC-4761 Type VII VIPPO
================================================================================
Tight 3:44 (224.00 s, 6,720 frames @ 30 fps) High-Density Interactive Standard:
  - 9 photorealistic laboratory macro / X-ray / 400x / 500x / 3000x SEM plates
  - 7 interactive real-lab stands, rapid 3-5s visual caption cadence (40 cues)
  - Live animated cursor, 2.2x optical loupes, real sliders, continuous 500x
    copper microvia AR compression + stagger engine, 3-tab forensic turret,
    3-step real-hardware ECO bench, 400x split-caliper, DFM cheatsheet & Sonar Outro
  - Thematic Foley + -14.0 LUFS broadcast audio mastering
================================================================================
"""
import argparse
import math
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEMOS_DIR = os.path.dirname(BASE_DIR)
sys.path.insert(0, DEMOS_DIR)
sys.path.insert(0, BASE_DIR)

from _v6_interactive_kit import (
    W, H, FPS, FFMPEG,
    CYAN, AMBER, CRIMSON, EMERALD, GOLD, WHITE,
    draw_top_chrome, draw_caption_bar, apply_focus_rack,
    render_sonar_outro,
    master_cinema_audio,
    synth_click_sfx, synth_whoosh_sfx, synth_spark_sfx, synth_sonar_ping,
    ease, clamp,
)
import vippo_v2_vfx_sim as vfx

SCENES_DIR = os.path.join(BASE_DIR, "scenes_v2")
AUDIO_DIR = os.path.join(BASE_DIR, "audio_v2")
BUILD_DIR = os.path.join(BASE_DIR, "build_v2")
MASTER_OUT = os.path.join(BASE_DIR, "SMTInsider_BGA_VIPPO_v2_9x16.mp4")

TOTAL_DUR = 224.00
TOTAL_FRAMES = int(round(TOTAL_DUR * FPS))  # 6720 frames

# 7 Interactive Real-Lab Stands + 5.50s Golden Sonar Outro
SHOTS = [
    (0.00,  19.50, "ACT 1 · X-RAY VOID",   CRIMSON),
    (19.50, 60.50, "ACT 2 · 400x WICKING", AMBER),
    (60.50, 93.50, "ACT 2 · 500x AR/CTE",  CYAN),
    (93.50, 137.00, "ACT 3 · 3 TRAPS",     (192, 132, 252)),
    (137.00, 178.50, "ACT 4 · 3-STEP ECO", EMERALD),
    (178.50, 196.50, "ACT 4 · CALIPER",    GOLD),
    (196.50, 218.50, "ACT 5 · CHEATSHEET", EMERALD),
    (218.50, 224.00, "OUTRO · SMTINSIDER", GOLD),
]

VO_SCHEDULE = [
    (0.40,   19.50, os.path.join(AUDIO_DIR, "vo_01_hook.wav")),
    (20.20,  60.50, os.path.join(AUDIO_DIR, "vo_02a_wick.wav")),
    (61.20,  93.50, os.path.join(AUDIO_DIR, "vo_02b_ar.wav")),
    (94.20,  137.00, os.path.join(AUDIO_DIR, "vo_03_traps.wav")),
    (137.70, 196.50, os.path.join(AUDIO_DIR, "vo_04_eco.wav")),
    (197.20, 218.50, os.path.join(AUDIO_DIR, "vo_05_rule.wav")),
]

# 40 crisp broadcast captions (every 3.5-5.4s, zero slow beats > 5.5s!)
CAPTIONS = [
    # Shot 1 (0.0 -> 19.5s)
    (0.40,   4.80, "100% AOI optical pass — yet 38% of your 0.5 mm BGA balls are hollow!", CRIMSON),
    (4.80,   9.60, "Flip to 160 kV X-ray and watch the central void map light up!", CRIMSON),
    (9.60,  14.20, "An open microvia inside the pad just drank your molten solder...", AMBER),
    (14.20, 18.60, "Straight down the hollow barrel at 260C reflow!", CRIMSON),
    # Shot 2 (19.5 -> 60.5s)
    (20.20, 25.00, "Put that bad joint under a 400x IPC-TM-650 microscope...", AMBER),
    (25.00, 29.80, "Capillary pressure pulls liquid SAC305 straight down the hollow via!", CRIMSON),
    (29.80, 34.80, "38% of ball volume vanishes -> collapsed hollow crater!", CRIMSON),
    (34.80, 39.50, "Smashes past the 25% IPC-A-610 void limit!", CRIMSON),
    (39.50, 44.50, "Drag the barrel-fill slider live: Open -> Epoxy -> Type VII Cu!", AMBER),
    (44.50, 49.50, "Cheap epoxy still leaves a -32 um dimple -> 19% flux voids...", AMBER),
    (49.50, 54.50, "Solid Cu-filled Type VII VIPPO seals the barrel flat (< 3 um)!", EMERALD),
    (54.50, 59.50, "Restores full 226 um ball standoff -> drops voids below 3%!", EMERALD),
    # Shot 3 (60.5 -> 93.5s)
    (61.20, 66.00, "Stopping solder wicking is only HALF the battle...", CYAN),
    (66.00, 71.00, "500x slice: 0.11 mm dielectric pushes stacked AR to 1.10:1!", CRIMSON),
    (71.00, 76.20, "65 ppm/C Z-CTE expansion rips a crack across the target pad!", CRIMSON),
    (76.20, 81.20, "Drag AR down to 0.75:1 and physically stagger both tiers!", CYAN),
    (81.20, 86.50, "Watch both Cu-filled microvias compress & stagger live...", EMERALD),
    (86.50, 92.30, "IPC-WP-023 thermal fatigue risk plummets: 100 -> 7.1/100!", EMERALD),
    # Shot 4 (93.5 -> 137.0s)
    (94.20, 98.80, "Rotate the forensic turret through 3 hidden BGA VIPPO traps!", (192, 132, 252)),
    (98.80, 103.50, "TRAP #1 (100x Optical): Dogbone fanout on 0.50 mm pitch...", AMBER),
    (103.50, 108.00, "Only 0.104 mm clearance -> razor mask slivers & solder bridges!", AMBER),
    (108.00, 112.80, "TRAP #2 (400x X-Sec): Cheap non-planarized epoxy plug...", CRIMSON),
    (112.80, 117.60, "Shrinkage leaves a -32 um concave dimple trapping flux gas!", CRIMSON),
    (117.60, 122.40, "19% interfacial voids right along the BGA solder pad!", CRIMSON),
    (122.40, 127.00, "TRAP #3 (3000x SEM): Stacked microvia weak-interface crack!", (192, 132, 252)),
    (127.00, 131.60, "6x 260C lead-free reflow fractures the target pad copper...", CRIMSON),
    (131.60, 136.00, "Passes room-temp ICT, then goes OPEN HOT in the field!", CRIMSON),
    # Shot 5 (137.0 -> 178.5s)
    (137.70, 142.50, "Click through the 3-step ECO bench in Toolkit 3D Case-09...", CYAN),
    (142.50, 147.20, "ECO #1 (Trap): Cheap epoxy plug on stacked AR 0.96:1...", AMBER),
    (147.20, 151.80, "Still Risk 72.2/100 -> HIGH weak-interface alert!", AMBER),
    (151.80, 156.80, "ECO #2: Solid Cu-fill + thin 0.075 mm diel -> AR 0.75:1!", CYAN),
    (156.80, 161.80, "Risk drops to 17.5, but stacked tiers still concentrate stress!", CYAN),
    (161.80, 166.80, "REV B: Staggered Type VII Cu-VIPPO + 45 ppm low-CTE laminate!", EMERALD),
    (166.80, 172.00, "IPC-WP-023 risk drops 14.1x -> 7.1/100 LOW RISK PASS!", EMERALD),
    (172.00, 177.20, "6-Layer 2+N+2 Type III HDI qualified for 0.50 mm BGA!", EMERALD),
    # Shot 6 (178.5 -> 196.5s)
    (179.00, 184.00, "Drag the 400x split caliper across both real cross-sections...", GOLD),
    (184.00, 189.20, "Left: Open barrel = 38% hollow crater & collapsed ball!", CRIMSON),
    (189.20, 195.00, "Right: Solid Type VII Cu cap = 3% voids, full 226 um ball!", EMERALD),
    # Shot 7 (196.5 -> 218.5s)
    (197.20, 202.20, "Screenshot this BGA VIPPO DFM cheatsheet before Gerber release!", GOLD),
    (202.20, 207.20, "Mandate IPC-4761 Type VII Cu-fill with <= 5 um planar cap!", EMERALD),
    (207.20, 212.20, "Keep laser AR <= 0.80:1 and stagger your multi-tier vias!", EMERALD),
    (212.20, 217.20, "Verify your own BGA fanout live in Toolkit 3D Case-09 (?case=9)!", CYAN),
]

_PLATES = None

def load_plates():
    global _PLATES
    if _PLATES is not None:
        return _PLATES
    def _ld(fn):
        return Image.open(os.path.join(SCENES_DIR, fn)).convert("RGB")
    cu = _ld("vippo_s2b_ar_cu_stacked.png")
    tall = _ld("vippo_s2b_ar_tall.png")
    _PLATES = {
        "s1_macro": _ld("vippo_s1_bga_macro.png"),
        "s1_xray": _ld("vippo_s1_bga_xray.png"),
        "s2a_wick": _ld("vippo_s2a_xsec_wicked.png"),
        "s2a_cuf": _ld("vippo_s2a_xsec_cufilled.png"),
        "s2b_tall": tall,
        "s2b_cu": cu,
        "s2b_stag": _ld("vippo_s2b_ar_staggered.png"),
        "s2b_tall_arr": np.asarray(tall, dtype=np.uint8),
        "s2b_cu_arr": np.asarray(cu, dtype=np.uint8),
        "s3a_dogbone": _ld("vippo_s3a_dogbone_top.png"),
        "s3b_dimple": _ld("vippo_s3b_epoxy_dimple.png"),
        "s3c_sem": _ld("vippo_s3c_sem_crack.png"),
    }
    return _PLATES


def _shot_for_time(t):
    for i, (t0, t1, _, _) in enumerate(SHOTS):
        if t0 <= t < t1:
            return i
    return len(SHOTS) - 1


def _render_shot_raw(s_idx, t):
    p = load_plates()
    t0, t1, _, _ = SHOTS[s_idx]
    lt = max(0.0, t - t0)
    dur = t1 - t0
    if s_idx == 0:
        return vfx.render_shot1_hook(lt, dur, p)
    if s_idx == 1:
        return vfx.render_shot2_wicking(lt, dur, p)
    if s_idx == 2:
        return vfx.render_shot3_ar(lt, dur, p)
    if s_idx == 3:
        return vfx.render_shot4_traps(lt, dur, p)
    if s_idx == 4:
        return vfx.render_shot5_eco(lt, dur, p)
    if s_idx == 5:
        return vfx.render_shot6_caliper(lt, dur, p)
    if s_idx == 6:
        return vfx.render_shot7_cheatsheet(lt, dur, p)
    return render_sonar_outro(
        lt, dur,
        brand="SMTINSIDER",
        tagline="REAL-LAB IPC-4761 TYPE VII VIPPO FORENSICS",
        cta="TOOLKIT 3D v10 · CASE-09 (?case=9)",
    )


def render_frame_at_time(t):
    s_idx = _shot_for_time(t)
    t0, t1, label, col = SHOTS[s_idx]

    # Smooth optical focus-rack transition between interactive stands
    if s_idx < len(SHOTS) - 1:
        # 1.20s smooth cross-dissolve into Golden Sonar Outro; 0.45s focus-rack between stands
        trans_w = 1.20 if s_idx == len(SHOTS) - 2 else 0.45
        rem = t1 - t
        if 0.0 < rem < trans_w:
            alpha = ease(1.0 - rem / trans_w)
            f_a = _render_shot_raw(s_idx, t)
            f_b = _render_shot_raw(s_idx + 1, t1 + 0.01)
            if trans_w < 0.8:
                blur_s = math.sin(alpha * math.pi) * 0.42
                frame = apply_focus_rack(Image.blend(f_a, f_b, alpha), blur_s)
            else:
                frame = Image.blend(f_a, f_b, alpha)
        else:
            frame = _render_shot_raw(s_idx, t)
    else:
        frame = _render_shot_raw(s_idx, t)

    # Top chrome + live captions on all active stands (not over clean Sonar Outro)
    if s_idx < len(SHOTS) - 1:
        rem_outro = SHOTS[-1][0] - t
        if rem_outro > 0.35:
            rgba = frame.convert("RGBA")
            d = ImageDraw.Draw(rgba, "RGBA")
            draw_top_chrome(
                d, t, TOTAL_DUR,
                f"SMTINSIDER · CASE 09 · {label}", col,
                SHOTS[:-1], s_idx,
            )
            # Active caption
            for c0, c1, txt, ccol in CAPTIONS:
                if c0 <= t < c1:
                    draw_caption_bar(d, txt, ccol)
                    break
            frame = rgba.convert("RGB")
    return frame


def build_audio():
    os.makedirs(BUILD_DIR, exist_ok=True)
    out_m4a = os.path.join(BUILD_DIR, "master_audio_norm.m4a")
    t0 = time.time()
    print(f"[1/2] Mastering #09 v2 cinema audio ({TOTAL_DUR:.2f}s, -14.0 LUFS + thematic Foley)...")

    sfx = [
        # Cold-open X-ray scan + cursor click
        (0.05,  synth_whoosh_sfx(0.45, up=True), 0.34),
        (6.35,  synth_click_sfx(), 0.55),
        # Focus-rack transitions
        (19.35, synth_whoosh_sfx(0.40, up=True), 0.28),
        (60.35, synth_whoosh_sfx(0.40, up=True), 0.28),
        (93.35, synth_whoosh_sfx(0.40, up=True), 0.28),
        (136.85, synth_whoosh_sfx(0.40, up=True), 0.28),
        (178.35, synth_whoosh_sfx(0.40, up=True), 0.28),
        (196.35, synth_whoosh_sfx(0.40, up=True), 0.28),
        # Interactive slider grabs, turret clicks, ECO clicks, caliper grab
        (37.00, synth_click_sfx(), 0.45),
        (46.00, synth_click_sfx(), 0.45),
        (71.00, synth_click_sfx(), 0.45),
        (107.80, synth_click_sfx(), 0.55),
        (122.30, synth_click_sfx(), 0.55),
        (150.35, synth_click_sfx(), 0.55),
        (163.85, synth_click_sfx(), 0.55),
        (180.70, synth_click_sfx(), 0.48),
        # Golden Sonar Outro pings
        (218.60, synth_sonar_ping(freq=587.3, dur=1.6), 0.48),
        (220.40, synth_sonar_ping(freq=880.0, dur=1.9), 0.42),
    ]
    master_cinema_audio(
        TOTAL_DUR, VO_SCHEDULE, sfx, out_m4a,
        bed_freq=65.4, bed_gain=0.055,
    )
    print(f"  Audio ready in {time.time() - t0:.1f}s -> {out_m4a}")
    return out_m4a


def _worker_render(frame_idx):
    t = frame_idx / float(FPS)
    return render_frame_at_time(t).tobytes()


def run_preview():
    pdir = os.path.join(BUILD_DIR, "preview")
    os.makedirs(pdir, exist_ok=True)
    t0 = time.time()
    samples = [
        ("01_s1_cold",   0.25),
        ("02_s1_click",  6.40),
        ("03_s1_loupe", 13.50),
        ("04_s2a_open", 27.00),
        ("05_s2a_drag", 43.00),
        ("06_s2a_cuf",  56.50),
        ("07_s2b_tall", 66.00),
        ("08_s2b_stag", 89.00),
        ("09_s3_dogb",  99.50),
        ("10_s3_dimp", 115.00),
        ("11_s3_sem",  129.00),
        ("12_s4a_eco1", 144.00),
        ("13_s4a_eco2", 158.00),
        ("14_s4a_revb", 172.00),
        ("15_s4b_cal",  186.50),
        ("16_s5_cheat", 209.00),
    ]
    imgs = []
    for nm, ts in samples:
        im = render_frame_at_time(ts)
        im.save(os.path.join(pdir, f"{nm}.jpg"), quality=90)
        imgs.append(im)
    tw, th = 270, 480
    sheet = Image.new("RGB", (tw * 4, th * 4), (6, 8, 14))
    for i, im in enumerate(imgs):
        sheet.paste(im.resize((tw, th), Image.Resampling.LANCZOS), ((i % 4) * tw, (i // 4) * th))
    cs_path = os.path.join(pdir, "contact_sheet_v2.jpg")
    sheet.save(cs_path, quality=92)
    print(f"Rendered 16 v2 preview frames in {time.time() - t0:.2f}s -> {cs_path}")


def run_render():
    audio_m4a = build_audio()
    t0 = time.time()
    print(f"[2/2] Rendering {TOTAL_FRAMES} frames @ {W}x{H} {FPS}fps (2-worker pool)...")

    cmd = [
        FFMPEG, "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", audio_m4a,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-c:a", "copy",
        "-shortest",
        MASTER_OUT,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    chunk = 720
    with ProcessPoolExecutor(max_workers=2) as pool:
        for start in range(0, TOTAL_FRAMES, chunk):
            end = min(TOTAL_FRAMES, start + chunk)
            for raw in pool.map(_worker_render, range(start, end), chunksize=12):
                proc.stdin.write(raw)
            dt = max(0.01, time.time() - t0)
            fps_now = end / dt
            eta = (TOTAL_FRAMES - end) / fps_now
            print(f"  frame {end:5d}/{TOTAL_FRAMES} ({100.0 * end / TOTAL_FRAMES:5.1f}%) | {fps_now:5.1f} fps | ETA {eta:5.1f}s", flush=True)
    proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", "ignore")
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed ({rc}):\n{err[-1500:]}")
    sz_mb = os.path.getsize(MASTER_OUT) / (1024 * 1024)
    print(f"MASTER #09 v2 COMPLETE: {MASTER_OUT} ({sz_mb:.2f} MiB) in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--render", action="store_true")
    args = ap.parse_args()
    if args.preview:
        run_preview()
    if args.render:
        run_render()
    if not (args.preview or args.render):
        run_preview()
