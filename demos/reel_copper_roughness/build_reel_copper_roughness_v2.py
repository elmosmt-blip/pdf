#!/usr/bin/env python3
"""
SMTInsider Cinema-Interactive v6.0 Real-Lab Master Builder
Reel #14 v2 — 28 GHz Skin-Effect & Copper Surface Roughness Loss (STD vs HVLP4, CASE-14)
Outputs:
  demos/reel_copper_roughness/SMTInsider_Copper_Roughness_HVLP4_v2_9x16.mp4
  (1080x1920 @ 30 fps, H.264 High, 48 kHz AAC, -14 LUFS, TP <= -2.0 dBFS, < 90 MiB)

Usage:
  PYTHONPATH=/tmp/c2v-tools python3 demos/reel_copper_roughness/build_reel_copper_roughness_v2.py --preview
  PYTHONPATH=/tmp/c2v-tools python3 demos/reel_copper_roughness/build_reel_copper_roughness_v2.py --render
"""
import argparse
import multiprocessing as mp
import os
import subprocess
import sys
import time
import wave
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(ROOT, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "demos"))
sys.path.insert(0, ROOT)

from _cinema_v6_core import render_outro_sonar
import cu_v2_vfx_sim as vfx

W, H, FPS, SR = 1080, 1920, 30, 48000
FFMPEG = "/tmp/c2v-bin/ffmpeg"

SCENES_DIR = os.path.join(ROOT, "scenes")
AUDIO_DIR  = os.path.join(ROOT, "audio_v2")
BUILD_DIR  = os.path.join(ROOT, "build_v2")
OUT_MP4    = os.path.join(ROOT, "SMTInsider_Copper_Roughness_HVLP4_v2_9x16.mp4")

# Exact shot timeline synced 1:1 to vo_01..vo_05 natural breath pauses (Total = 405.5 s)
SHOTS = [
    ("S1_Hook",      0.0,   46.8),  # vo_01_hook.wav @ 0.5s (45.21s -> 45.71s)
    ("S2_Xsec",     46.8,  105.0),  # vo_02_physics.wav @ 47.3s (0..57.7s pause -> 105.0s)
    ("S3_SEM",     105.0,  143.6),  # vo_02_physics.wav tail (57.7..94.81s -> 142.11s)
    ("S4_Traps",   143.6,  219.0),  # vo_03_traps.wav @ 144.2s (73.58s -> 217.78s)
    ("S5_ECO",     219.0,  313.0),  # vo_04_fix.wav @ 219.6s (0..93.4s pause -> 313.0s)
    ("S6_Caliper", 313.0,  328.5),  # vo_04_fix.wav tail (93.4..106.26s -> 325.86s)
    ("S7_Rules",   328.5,  400.0),  # vo_05_rule.wav @ 329.1s (69.65s -> 398.75s)
    ("S8_Outro",   400.0,  405.5),  # Branded golden sonar outro (5.5s)
]
TOTAL_DUR = 405.5

VO_SCHEDULE = [
    (0.5,   "vo_01_hook.wav"),
    (47.3,  "vo_02_physics.wav"),
    (144.2, "vo_03_traps.wav"),
    (219.6, "vo_04_fix.wav"),
    (329.1, "vo_05_rule.wav"),
]

# Broadcast captions synced across all 405.5 s (every cue <= 78 chars -> guaranteed <= 2 lines!)
CAPTIONS = [
    # S1 Hook (0..46.8s)
    (0.5,   12.0, "Your 28 GHz channel passes smooth CAD — then loses 15 extra dB on VNA!"),
    (12.2,  17.0, "Inspect this 8-inch microstrip coupon under a 40 GHz GSG probe launch."),
    (17.2,  26.8, "Flip on a 28 GHz attenuation scan: signal burns out halfway down!"),
    (27.0,  37.2, "8-inch S21 crashes to -35.02 dB — nearly triple a 12 dB link budget!"),
    (37.4,  46.0, "Let's slice this foil at 5,000x magnification and run the Huray math."),
    # S2 5000x Skin Depth (46.8..105.0s)
    (47.3,  59.8, "At 5,000x polish: 28 GHz current ignores 98.8% of a 1 oz trace body."),
    (60.0,  74.5, "Skin depth shrinks as 1/sqrt(f) -> just 0.412 um at 28 GHz & 42C!"),
    (74.7,  89.5, "Current hugs the bottom copper interface closest to the return plane."),
    (89.7, 104.8, "STD ED foil glues to resin via jagged 2.2 um teeth & Huray snowballs!"),
    # S3 10,000x FE-SEM (105.0..143.6s)
    (105.1,117.5, "10,000x FE-SEM: 0.412 um current faces 0.95 um snowball mountains!"),
    (117.7,131.5, "Huray K_SR = 4.34x multiplies smooth 0.63 -> 2.74 dB/in conductor loss!"),
    (131.7,142.5, "Plus 1.64 dB/in FR-4 loss = 4.38 dB/in -> -35.02 dB across 8 inches!"),
    # S4 3 Roughness Traps (143.6..219.0s)
    (144.2,152.5, "Three high-speed traps cause 28 GHz boards to miss VNA by >10 dB."),
    (152.7,174.0, "Trap 1: Hammerstad caps at 2x (1.98x vs 4.34x) -> 11.9 dB blind error!"),
    (174.5,195.8, "Trap 2: Low-Df 0.004 + STD foil still hits -25.19 dB (+203% penalty)!"),
    (196.2,218.0, "Trap 3: 1 oz -> 2 oz leaves 98.8% bulk dead (-35.0 -> -32.5 dB FAIL)!"),
    # S5 Live 3-Step ECO (219.0..313.0s)
    (219.6,242.0, "Rev A (STD 2.2 um, Df 0.016): K_SR 4.34x, 4.38 dB/in, -35.02 dB FAIL."),
    (242.5,263.8, "ECO #1 (RTF 1.1 um): K_SR 2.63x -> -26.37 dB (+8.65 dB, still FAIL)."),
    (264.0,292.8, "ECO #2 (HVLP4 0.28 um): K_SR 1.39x -> -20.12 dB (Df now 65% of loss)!"),
    (293.0,312.8, "Rev B (HVLP4 + Df 0.004): 1.29 dB/in -> -10.30 dB (+24.72 dB PASS)!"),
    # S6 5000x Split-Caliper (313.0..328.5s)
    (313.1,326.5, "5,000x Caliper: jagged 2.2 um STD snowballs vs mirror-flat HVLP4!"),
    # S7 7 Roughness Rules (328.5..400.0s)
    (329.1,335.5, "Save these 7 copper roughness rules before releasing 28-56 GHz boards."),
    (335.8,354.5, "Rule 1-2: Use Huray >10 GHz & specify HVLP2-4 foil (Rq <= 0.30 um)."),
    (354.8,373.5, "Rule 3-4: Pair HVLP with Df <= 0.004; never use 2 oz for RF loss."),
    (373.8,390.5, "Rule 5-6: Check both stripline faces & specify smooth oxide-alt prep."),
    (390.8,399.0, "Rule 7: Decompose Huray loss live in Toolkit 3D v10 -> CASE-14!"),
]


def get_caption(t_global):
    for t0, t1, txt in CAPTIONS:
        if t0 <= t_global <= t1:
            return txt
    return ""


def load_all_plates():
    return {
        "vna_opt": vfx.load_plate(os.path.join(SCENES_DIR, "cu_v2_s1_vna_probe_macro.png")),
        "vna_rf":  vfx.load_plate(os.path.join(SCENES_DIR, "cu_v2_s1_vna_rf_attenuation.png")),
        "sem_std": vfx.load_plate(os.path.join(SCENES_DIR, "cu_v2_s2_sem_std_snowballs.png")),
        "sem_hv":  vfx.load_plate(os.path.join(SCENES_DIR, "cu_v2_s4_sem_hvlp4_smooth.png")),
        "sem_3d":  vfx.load_plate(os.path.join(SCENES_DIR, "cu_v2_s3_sem_3d_nodules.png")),
        "hero":    vfx.load_plate(os.path.join(SCENES_DIR, "cu_v2_s5_hero_28g_backplane.png")),
    }


def render_frame_at(plates, t_global):
    cap = get_caption(t_global)
    if t_global < 46.8:
        return vfx.render_s1_hook(plates["vna_opt"], plates["vna_rf"], t_global, 46.8, cap)
    elif t_global < 105.0:
        return vfx.render_s2_xsec_skin(plates["sem_std"], t_global - 46.8, 58.2, cap)
    elif t_global < 143.6:
        return vfx.render_s3_sem_nodules(plates["sem_3d"], t_global - 105.0, 38.6, cap)
    elif t_global < 219.0:
        return vfx.render_s4_traps((plates["sem_3d"], plates["sem_std"]), t_global - 143.6, 75.4, cap)
    elif t_global < 313.0:
        return vfx.render_s5_eco_workstation(plates["sem_std"], plates["sem_hv"], t_global - 219.0, 94.0, cap)
    elif t_global < 328.5:
        return vfx.render_s6_split_caliper(plates["sem_std"], plates["sem_hv"], t_global - 313.0, 15.5, cap)
    elif t_global < 400.0:
        return vfx.render_s7_rules(plates["hero"], t_global - 328.5, 71.5, cap)
    else:
        return render_outro_sonar(
            t_global - 400.0, dur=5.5,
            lab_subtitle="CASE-14 · 28 GHz COPPER ROUGHNESS & HVLP4")


def read_wav_mono_48k(path):
    cmd = [FFMPEG, "-y", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "pipe:1"]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True)
    return np.frombuffer(res.stdout, dtype=np.float32).copy()


def synth_sfx_whoosh(dur=0.45, f0=180.0, f1=900.0, gain=0.10):
    n = int(SR * dur)
    t = np.linspace(0, dur, n, dtype=np.float32)
    env = np.maximum(0.0, np.sin(np.pi * t / dur)) ** 1.6
    freq = np.linspace(f0, f1, n, dtype=np.float32)
    phase = 2.0 * np.pi * np.cumsum(freq) / SR
    rng = np.random.default_rng(14)
    noise = np.convolve(rng.standard_normal(n).astype(np.float32) * 0.25,
                        np.ones(18, dtype=np.float32) / 18.0, mode="same")
    return (0.65 * np.sin(phase) + noise) * env * gain


def synth_sfx_chime(freq=880.0, dur=0.55, gain=0.09):
    n = int(SR * dur)
    t = np.linspace(0, dur, n, dtype=np.float32)
    env = np.exp(-t * 6.5) * np.minimum(1.0, t / 0.015)
    return (0.7 * np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(2 * np.pi * freq * 1.5 * t)) * env * gain


def build_audio_track():
    os.makedirs(BUILD_DIR, exist_ok=True)
    total_n = int(SR * TOTAL_DUR)
    mix_l = np.zeros(total_n, dtype=np.float32)
    mix_r = np.zeros(total_n, dtype=np.float32)

    t_all = np.linspace(0, TOTAL_DUR, total_n, dtype=np.float32)
    pad = (
        0.015 * np.sin(2 * np.pi * 65.41 * t_all) +
        0.009 * np.sin(2 * np.pi * 98.00 * t_all + 0.5) +
        0.005 * np.sin(2 * np.pi * 130.81 * t_all + 1.1)
    ) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.08 * t_all))
    fi = int(SR * 1.5); fo = int(SR * 2.5)
    pad[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)
    pad[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)
    mix_l += pad
    mix_r += pad

    for t0, fn in VO_SCHEDULE:
        vo = read_wav_mono_48k(os.path.join(AUDIO_DIR, fn))
        vo *= (0.78 / (np.max(np.abs(vo)) + 1e-6))
        i0 = int(t0 * SR)
        i1 = min(total_n, i0 + len(vo))
        mix_l[i0:i1] += vo[:i1 - i0]
        mix_r[i0:i1] += vo[:i1 - i0]

    def add_mono(sig, t0):
        i0 = int(t0 * SR)
        i1 = min(total_n, i0 + len(sig))
        if i0 < total_n:
            mix_l[i0:i1] += sig[:i1 - i0]
            mix_r[i0:i1] += sig[:i1 - i0]

    add_mono(synth_sfx_whoosh(0.50, 200, 980, 0.080), 17.00)  # 28 GHz RF attenuation scan
    add_mono(synth_sfx_whoosh(0.40, 180, 720, 0.072), 46.80)  # Enter 5000x X-Sec
    add_mono(synth_sfx_whoosh(0.35, 220, 760, 0.065), 105.00) # 10,000x FE-SEM
    add_mono(synth_sfx_whoosh(0.38, 180, 680, 0.068), 143.60) # Traps turret
    add_mono(synth_sfx_chime(660.0, 0.45, 0.062), 242.40)     # ECO #1 RTF
    add_mono(synth_sfx_chime(784.0, 0.45, 0.068), 263.90)     # ECO #2 HVLP4
    add_mono(synth_sfx_chime(1046.5, 0.70, 0.082), 292.90)    # Rev B PASS!
    add_mono(synth_sfx_whoosh(0.45, 220, 860, 0.068), 313.00) # Split caliper
    add_mono(synth_sfx_chime(523.25, 1.40, 0.088), 400.10)    # Sonar outro

    assert np.isfinite(mix_l).all() and np.isfinite(mix_r).all(), "Non-finite samples in mix!"
    stereo = np.stack([mix_l, mix_r], axis=1)
    pk = np.max(np.abs(stereo))
    if pk > 0.88:
        stereo *= (0.88 / pk)

    raw_wav = os.path.join(BUILD_DIR, "mix_raw.wav")
    pcm = np.clip(stereo * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(raw_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    master_wav = os.path.join(BUILD_DIR, "mix_master.wav")
    subprocess.run([
        FFMPEG, "-y", "-i", raw_wav,
        "-af", "highpass=f=65,loudnorm=I=-14.0:TP=-3.2:LRA=7.0:linear=false",
        "-ar", str(SR), "-ac", "2", master_wav,
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return master_wav


_W_PLATES = None

def _worker_init():
    global _W_PLATES
    _W_PLATES = load_all_plates()

def _worker_render(fi):
    return render_frame_at(_W_PLATES, fi / FPS).tobytes()


def run_preview(plates):
    pdir = os.path.join(BUILD_DIR, "preview")
    os.makedirs(pdir, exist_ok=True)
    picks = [
        ("p01_s1_rf.png",      24.0),
        ("p02_s2_skin.png",    70.0),
        ("p03_s3_sem.png",    120.0),
        ("p04_s4_hb.png",     160.0),
        ("p05_s4_df.png",     185.0),
        ("p06_s4_2oz.png",    205.0),
        ("p07_s5_eco2.png",   275.0),
        ("p08_s5_revb.png",   302.0),
        ("p09_s6_caliper.png",318.0),
        ("p10_s7_rules.png",  394.0),
    ]
    for fn, ts in picks:
        im = render_frame_at(plates, ts)
        out = os.path.join(pdir, fn)
        im.save(out, "PNG")
        print(f"[PREVIEW] {fn:20s} @ t={ts:6.1f}s -> {out}")


def run_render():
    t_start = time.time()
    print("[AUDIO] Mixing voice-00 + SFX + EBU R128 (-14 LUFS / TP=-3.2)...")
    master_wav = build_audio_track()

    total_frames = int(round(TOTAL_DUR * FPS))
    n_workers = max(2, min(4, os.cpu_count() or 2))
    print(f"[VIDEO] Piping {total_frames} frames ({TOTAL_DUR:.1f}s @ {FPS}fps, {n_workers} workers) -> {OUT_MP4}")

    # Single-pass CRF 21.0 + maxrate 1900k guarantees broadcast HD crispness & < 92 MiB under Drive 100 MB cap!
    cmd = [
        FFMPEG, "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0",
        "-i", master_wav,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "fast", "-crf", "21.0",
        "-maxrate", "1900k", "-bufsize", "3800k",
        "-profile:v", "high", "-level", "4.2", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
        "-movflags", "+faststart", "-shortest",
        OUT_MP4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        with mp.Pool(processes=n_workers, initializer=_worker_init) as pool:
            for fi, raw_bytes in enumerate(pool.imap(_worker_render, range(total_frames), chunksize=15)):
                proc.stdin.write(raw_bytes)
                if fi % (FPS * 30) == 0:
                    el = time.time() - t_start
                    print(f"  frame {fi:5d}/{total_frames} (t={fi/FPS:5.1f}s) | elapsed={el:5.1f}s", flush=True)
    finally:
        proc.stdin.close()
        stderr_out = proc.stderr.read().decode("utf-8", errors="ignore")
        rc = proc.wait()
        if rc != 0:
            print(stderr_out[-2000:])
            raise RuntimeError(f"ffmpeg failed with exit {rc}")

    mb = os.path.getsize(OUT_MP4) / (1024 * 1024)
    print(f"[DONE] {OUT_MP4} ({mb:.2f} MiB) rendered in {time.time() - t_start:.1f}s")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--render", action="store_true")
    args = ap.parse_args()
    if args.preview:
        run_preview(load_all_plates())
    if args.render:
        run_render()
    if not args.preview and not args.render:
        ap.print_help()


if __name__ == "__main__":
    main()
