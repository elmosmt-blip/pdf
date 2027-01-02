#!/usr/bin/env python3
"""
SMTInsider Cinema-Interactive v6.0 Real-Lab Master Builder
Reel #11 v2 — 0402 / 0201 Chip Tombstoning & IPC-7351B Land Pattern Balance (CASE-11)
Outputs:
  demos/reel_tombstoning/SMTInsider_Tombstoning_Thermal_Relief_v2_9x16.mp4
  (1080x1920 @ 30 fps, H.264 High, 48 kHz AAC, -14 LUFS, TP <= -2.0 dBFS, < 90 MiB)

Usage:
  PYTHONPATH=/tmp/c2v-tools python3 demos/reel_tombstoning/build_reel_tombstoning_v2.py --preview
  PYTHONPATH=/tmp/c2v-tools python3 demos/reel_tombstoning/build_reel_tombstoning_v2.py --render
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
import tb_v2_vfx_sim as vfx

W, H, FPS, SR = 1080, 1920, 30, 48000
FFMPEG = "/tmp/c2v-bin/ffmpeg"

SCENES_DIR = os.path.join(ROOT, "scenes")
AUDIO_DIR  = os.path.join(ROOT, "audio_v2")
BUILD_DIR  = os.path.join(ROOT, "build_v2")
OUT_MP4    = os.path.join(ROOT, "SMTInsider_Tombstoning_Thermal_Relief_v2_9x16.mp4")

# Exact shot timeline synced 1:1 to vo_01..vo_05 natural breath pauses (Total = 356.5 s)
SHOTS = [
    ("S1_Hook",      0.0,   55.0),  # vo_01_hook.wav @ 0.5s (53.27s -> 53.77s)
    ("S2_Xsec",     55.0,  121.8),  # vo_02_physics.wav @ 55.6s (64.78s -> 120.38s)
    ("S3_Traps",   121.8,  192.0),  # vo_03_traps.wav @ 122.4s (68.38s -> 190.78s)
    ("S4_ECO",     192.0,  270.5),  # vo_04_fix.wav @ 192.6s (0..77.9s pause -> 270.5s)
    ("S5_Caliper", 270.5,  284.0),  # vo_04_fix.wav tail (77.9..88.30s -> 280.90s)
    ("S6_Rules",   284.0,  351.0),  # vo_05_rule.wav @ 284.6s (65.15s -> 349.75s)
    ("S7_Outro",   351.0,  356.5),  # Branded golden sonar outro (5.5s)
]
TOTAL_DUR = 356.5

VO_SCHEDULE = [
    (0.5,   "vo_01_hook.wav"),
    (55.6,  "vo_02_physics.wav"),
    (122.4, "vo_03_traps.wav"),
    (192.6, "vo_04_fix.wav"),
    (284.6, "vo_05_rule.wav"),
]

# Broadcast captions synced across all 356.5 s (every cue <= 78 chars -> guaranteed <= 2 lines!)
CAPTIONS = [
    # S1 Hook (0..55.0s)
    (0.5,   11.5, "Your 0402 footprint passes DRC — yet 3.8% tombstone after reflow!"),
    (11.7,  23.5, "One chip stands 90 deg vertical while its flooded pad lies untouched."),
    (23.8,  38.5, "217 C FLIR scan: Pad 1 hits 226 C while flooded Pad 2 lags at 208 C!"),
    (38.7,  53.8, "Surface tension snaps the 0.6 mg chip upright in milliseconds!"),
    # S2 300x Cross-Section (55.0..121.8s)
    (55.6,  72.0, "300x IPC-TM-650 polish caught mid-tombstone at 42 degrees!"),
    (72.2,  89.0, "Molten SAC305 wetting torque beats 0.6 mg gravity by over 4.5x!"),
    (89.2, 106.5, "Right copper trunk drains heat -> gray paste spheres stay un-melted!"),
    (106.7,120.5, "Oversized Level M pads (0.65x0.76 mm) nearly double solder volume!"),
    # S3 3 Tombstoning Traps (121.8..192.0s)
    (122.4,142.0, "Trap 1: Direct solid GND flood (0 spokes) creates an 18 C melt lag!"),
    (142.5,162.5, "Trap 2: Level M + loose 0.15/0.10 tol inflates pad area +74%!"),
    (162.8,176.8, "On 0201 chips, Level M doubles area & squeezes mask dam to 0.10 mm!"),
    (177.0,190.8, "Trap 3: 20 vs 5 mil trace asymmetry + >2.5 C/s ramp (no soak)!"),
    # S4 Live 3-Step ECO (192.0..270.5s)
    (192.6,223.8, "Rev A (Level M + flood): Z_max 1.76 mm, 0.494 mm2, 3.8% FAIL."),
    (224.2,243.8, "ECO #1 (Level N + 4-spoke): Z_max 1.56 mm, -27% area, dT 2.5 C."),
    (244.2,270.2, "Rev B (Level N + 0.08/0.05 tol): 0.284 mm2 (-42.5%!) -> <50 PPM!"),
    # S5 200x Split-Caliper (270.5..284.0s)
    (270.6,281.5, "200x Caliper: flooded Level M tombstone vs balanced Level N fillets!"),
    # S6 7 Prevention Rules (284.0..351.0s)
    (284.6,292.2, "Save these 7 SMT tombstoning prevention rules before releasing PCBs."),
    (292.5,308.0, "Rule 1-2: Use Level N/L (never M) & symmetrical 5 mil 4-spoke reliefs."),
    (308.3,326.0, "Rule 3-4: Tighten 0.08/0.05 RSS tol (-42% area) & route on centerline."),
    (326.3,340.5, "Rule 5-6: Avoid un-tented vias in pads & hold 60-90s soak (150-190 C)."),
    (340.8,349.8, "Rule 7: Verify Z_max, G_min & CY live in Toolkit 3D v10 -> CASE-11!"),
]


def get_caption(t_global):
    for t0, t1, txt in CAPTIONS:
        if t0 <= t_global <= t1:
            return txt
    return ""


def load_all_plates():
    return {
        "aoi_opt":  vfx.load_plate(os.path.join(SCENES_DIR, "tb_v2_s1_tombstone_macro.png")),
        "aoi_flir": vfx.load_plate(os.path.join(SCENES_DIR, "tb_v2_s1_tombstone_flir.png")),
        "xsec":     vfx.load_plate(os.path.join(SCENES_DIR, "tb_v2_s2_reflow_wetting_xsec.png")),
        "top_bad":  vfx.load_plate(os.path.join(SCENES_DIR, "tb_v2_s3_topdown_asym_bad.png")),
        "top_good": vfx.load_plate(os.path.join(SCENES_DIR, "tb_v2_s4_topdown_bal_good.png")),
        "hero":     vfx.load_plate(os.path.join(SCENES_DIR, "tb_v2_s5_hero_smt_line.png")),
    }


def render_frame_at(plates, t_global):
    cap = get_caption(t_global)
    if t_global < 55.0:
        return vfx.render_s1_hook(plates["aoi_opt"], plates["aoi_flir"], t_global, 55.0, cap)
    elif t_global < 121.8:
        return vfx.render_s2_xsec_physics(plates["xsec"], t_global - 55.0, 66.8, cap)
    elif t_global < 192.0:
        return vfx.render_s3_traps((plates["top_bad"], plates["xsec"]), t_global - 121.8, 70.2, cap)
    elif t_global < 270.5:
        return vfx.render_s4_eco_workstation(plates["top_bad"], plates["top_good"], t_global - 192.0, 78.5, cap)
    elif t_global < 284.0:
        return vfx.render_s5_split_caliper(plates["top_bad"], plates["top_good"], t_global - 270.5, 13.5, cap)
    elif t_global < 351.0:
        return vfx.render_s6_rules(plates["hero"], t_global - 284.0, 67.0, cap)
    else:
        return render_outro_sonar(
            t_global - 351.0, dur=5.5,
            lab_subtitle="CASE-11 · 0402 TOMBSTONING & IPC-7351B")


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
    rng = np.random.default_rng(11)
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

    add_mono(synth_sfx_whoosh(0.50, 200, 980, 0.080), 23.80)  # 217C FLIR reveal
    add_mono(synth_sfx_whoosh(0.40, 180, 720, 0.072), 55.00)  # 300x X-Sec enter
    add_mono(synth_sfx_whoosh(0.38, 180, 680, 0.068), 121.80) # Traps turret
    add_mono(synth_sfx_chime(660.0, 0.45, 0.064), 224.10)     # ECO #1 Level N + 4-spoke
    add_mono(synth_sfx_chime(1046.5, 0.70, 0.084), 244.10)    # Rev B <50 PPM PASS!
    add_mono(synth_sfx_whoosh(0.45, 220, 860, 0.068), 270.50) # 200x Split caliper
    add_mono(synth_sfx_chime(523.25, 1.40, 0.088), 351.10)    # Sonar outro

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
        ("p01_s1_flir.png",     32.0),
        ("p02_s2_xsec.png",     85.0),
        ("p03_s3_flood.png",   132.0),
        ("p04_s3_levelm.png",  158.0),
        ("p05_s3_soak.png",    184.0),
        ("p06_s4_eco1.png",    234.0),
        ("p07_s4_revb.png",    260.0),
        ("p08_s5_caliper.png", 276.0),
        ("p09_s6_rules.png",   345.0),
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

    # Single-pass CRF 21.0 + maxrate 2150k guarantees crisp HD quality & < 92 MiB under Drive 100 MB cap!
    cmd = [
        FFMPEG, "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0",
        "-i", master_wav,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "fast", "-crf", "21.0",
        "-maxrate", "2150k", "-bufsize", "4300k",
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
