#!/usr/bin/env python3
"""
SMTInsider Cinema-Interactive v6.0 Real-Lab Master Builder
Reel #15 v3 — 0.5 mm BGA Head-in-Pillow (HiP) & Stacked Microvia Thermal Stress (CASE-15)
Outputs:
  demos/reel_bga_hip/SMTInsider_BGA_Head_in_Pillow_v3_9x16.mp4
  (1080x1920 @ 30 fps, H.264 High, 48 kHz AAC, -14 LUFS, TP <= -2.0 dBFS)

Usage:
  PYTHONPATH=/tmp/c2v-tools python3 demos/reel_bga_hip/build_reel_bga_hip_v2.py --preview
  PYTHONPATH=/tmp/c2v-tools python3 demos/reel_bga_hip/build_reel_bga_hip_v2.py --render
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
import hip_v2_vfx_sim as vfx

W, H, FPS, SR = 1080, 1920, 30, 48000
FFMPEG = "/tmp/c2v-bin/ffmpeg"

SCENES_DIR = os.path.join(ROOT, "scenes")
AUDIO_DIR  = os.path.join(ROOT, "audio_v2")
BUILD_DIR  = os.path.join(ROOT, "build_v2")
OUT_MP4    = os.path.join(ROOT, "SMTInsider_BGA_Head_in_Pillow_v3_9x16.mp4")

# Exact shot timeline aligned 1:1 to vo_01..vo_05 natural breath pauses (Total = 300.5 s)
SHOTS = [
    ("S1_Hook",      0.0,   34.8),  # vo_01_hook.wav @ 0.5s (33.30s -> 33.80s)
    ("S2_Xsec",     34.8,   92.0),  # vo_02_physics.wav @ 35.3s (0..56.7s pause -> 92.0s)
    ("S3_XRay",     92.0,  109.5),  # vo_02_physics.wav tail (56.7..72.7s -> 108.0s)
    ("S4_Traps",   109.5,  160.3),  # vo_03_traps.wav @ 110.1s (49.00s -> 159.1s)
    ("S5_ECO",     160.3,  232.3),  # vo_04_fix.wav @ 160.9s (0..71.13s pause -> 232.03s)
    ("S6_Caliper", 232.3,  248.5),  # vo_04_fix.wav tail (71.13..85.44s -> 246.34s)
    ("S7_Rules",   248.5,  295.0),  # vo_05_rule.wav @ 249.1s (44.45s -> 293.55s)
    ("S8_Outro",   295.0,  300.5),  # Branded golden sonar outro (5.5s)
]
TOTAL_DUR = 300.5

VO_SCHEDULE = [
    (0.5,   "vo_01_hook.wav"),
    (35.3,  "vo_02_physics.wav"),
    (110.1, "vo_03_traps.wav"),
    (160.9, "vo_04_fix.wav"),
    (249.1, "vo_05_rule.wav"),
]

# Broadcast captions synced across all 300.5 s (every cue <= 78 chars -> guaranteed 2 lines!)
CAPTIONS = [
    # S1 Hook (0..34.8s)
    (0.5,   10.6, "Your 0.5 mm BGA passes 100% of 25C ICT — then fails hot in the field!"),
    (10.8,  17.6, "Switch on a 260C reflow warpage scan: the corner tells the whole story."),
    (17.8,  26.5, "High Z-CTE curls corner balls off paste: HiP + cracked stacked vias!"),
    (26.7,  34.0, "Let's inspect the 500x cross-section and engineer the 3-step fix."),
    # S2 500x Cross-Section (34.8..92.0s)
    (35.3,  45.0, "At 500x polish, two IPC failure modes sit directly on top of each other."),
    (45.2,  56.5, "Killer #1: 260C warpage lifts the molten BGA sphere off its paste pillow."),
    (56.7,  67.2, "Both surfaces oxidize & fail to coalesce — touching only at 25C!"),
    (67.5,  79.5, "Killer #2: 3 conformal stacked microvias suffer 0.76% Z-strain @ 75 ppm."),
    (79.7,  91.8, "6x reflows snap the target-pad interface: IPC-WP-023 Risk = 100/100!"),
    # S3 55 deg Oblique 3D X-Ray (92.0..109.5s)
    (92.1, 100.5, "2D top-down X-ray looks round — 55 deg oblique 3D AXI catches HiP!"),
    (100.7,108.5, "Every lifted corner ball shows the classic double-peanut silhouette."),
    # S4 3 HDI / BGA Traps (109.5..160.3s)
    (110.1,115.6, "Three HDI traps cause field returns even after passing factory test."),
    (115.8,127.2, "Trap 1: ICT & 2D X-ray miss HiP — only dye-and-pry shows crimson stain!"),
    (127.5,143.0, "Trap 2: Cu-filling 3-tier stacked vias still fails WP-023 (57/100)!"),
    (143.3,159.2, "Trap 3: AR 1.20:1 (>1.0 max) starves bottom plating -> instant open!"),
    # S5 Live 3-Step ECO Workstation (160.3..232.3s)
    (160.9,169.0, "Step through the verified 3-stage ECO inside Toolkit 3D, CASE-15."),
    (169.2,184.0, "ECO #1: 2-tier epoxy stacked drops risk to 55.4 — still AMBER WARN."),
    (184.2,208.0, "ECO #2: 2-tier staggered Cu-fill slashes risk 4.2x to 23.6 (PASS)!"),
    (208.2,231.8, "Rev B: low-CTE 40 + 3x N2 reflow -> Z-strain 0.22%, Risk 6.0 (16.7x)!"),
    # S6 500x Split-Caliper Proof (232.3..248.5s)
    (232.4,247.0, "500x Caliper: oxidized HiP + 3-tier crack vs coalesced + staggered Cu!"),
    # S7 7 BGA & HDI Rules (248.5..295.0s)
    (249.1,254.0, "Bookmark these 7 fine-pitch BGA & HDI rules before your next tape-out."),
    (254.2,264.5, "Rule 1-2: Never stack 3+ tiers; use 2-tier staggered Cu-filled VIPPO."),
    (264.7,274.8, "Rule 3-4: Hold AR <= 0.80:1 and specify low Z-CTE laminate <= 45 ppm/C."),
    (275.0,285.2, "Rule 5-6: Limit to <= 3 reflows + mandate 55 deg 3D AXI & IST coupons."),
    (285.4,293.8, "Rule 7: Verify WP-023 risk & Z-strain live in Toolkit 3D v10, CASE-15."),
]


def get_caption(t_global):
    for t0, t1, txt in CAPTIONS:
        if t0 <= t_global <= t1:
            return txt
    return ""


def load_all_plates():
    return {
        "corner":   vfx.load_plate(os.path.join(SCENES_DIR, "hip_v2_s1_bga_corner.png")),
        "warp":     vfx.load_plate(os.path.join(SCENES_DIR, "hip_v2_s1_bga_thermal_warp.png")),
        "xsec_f":   vfx.load_plate(os.path.join(SCENES_DIR, "hip_v2_s2_xsec_hip_stacked_fail.png")),
        "xsec_p":   vfx.load_plate(os.path.join(SCENES_DIR, "hip_v2_s4_xsec_coalesced_staggered_pass.png")),
        "xray":     vfx.load_plate(os.path.join(SCENES_DIR, "hip_v2_s3_xray_oblique_full.png")),
        "dye_pry":  vfx.load_plate(os.path.join(SCENES_DIR, "hip_v2_s3_dye_pry_stain.png")),
        "hero":     vfx.load_plate(os.path.join(SCENES_DIR, "hip_s5_hero_bga_pcb.png")),
    }


def render_frame_at(plates, t_global):
    cap = get_caption(t_global)
    if t_global < 34.8:
        return vfx.render_s1_hook(plates["corner"], plates["warp"], t_global, 34.8, cap)
    elif t_global < 92.0:
        return vfx.render_s2_xsec_physics(plates["xsec_f"], t_global - 34.8, 57.2, cap)
    elif t_global < 109.5:
        return vfx.render_s3_xray(plates["xray"], t_global - 92.0, 17.5, cap)
    elif t_global < 160.3:
        return vfx.render_s4_traps((plates["dye_pry"], plates["xsec_f"]), t_global - 109.5, 50.8, cap)
    elif t_global < 232.3:
        return vfx.render_s5_eco_workstation(plates["xsec_f"], plates["xsec_p"], t_global - 160.3, 72.0, cap)
    elif t_global < 248.5:
        return vfx.render_s6_split_caliper(plates["xsec_f"], plates["xsec_p"], t_global - 232.3, 16.2, cap)
    elif t_global < 295.0:
        return vfx.render_s7_rules(plates["hero"], t_global - 248.5, 46.5, cap)
    else:
        return render_outro_sonar(
            t_global - 295.0, dur=5.5,
            lab_subtitle="CASE-15 · BGA HEAD-IN-PILLOW & HDI MICROVIA")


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
    rng = np.random.default_rng(15)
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
    ) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.09 * t_all))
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

    add_mono(synth_sfx_whoosh(0.50, 200, 980, 0.080), 10.85)  # 260C Thermal scan toggle
    add_mono(synth_sfx_whoosh(0.40, 180, 720, 0.072), 34.80)  # Enter 500x X-Sec
    add_mono(synth_sfx_whoosh(0.35, 220, 760, 0.065), 92.00)  # 55 deg 3D AXI X-Ray
    add_mono(synth_sfx_whoosh(0.38, 180, 680, 0.068), 109.50) # Traps turret
    add_mono(synth_sfx_chime(660.0, 0.45, 0.062), 168.90)     # ECO #1
    add_mono(synth_sfx_chime(784.0, 0.45, 0.068), 183.90)     # ECO #2
    add_mono(synth_sfx_chime(1046.5, 0.70, 0.082), 207.90)    # Rev B PASS!
    add_mono(synth_sfx_whoosh(0.45, 220, 860, 0.068), 232.30) # Split caliper
    add_mono(synth_sfx_chime(523.25, 1.40, 0.088), 295.10)    # Sonar outro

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
        ("p01_s1_warp.png",    16.0),
        ("p02_s2_hip.png",     50.0),
        ("p03_s2_stack.png",   80.0),
        ("p04_s3_xray.png",   100.0),
        ("p05_s4_dye.png",    120.0),
        ("p06_s4_ar.png",     150.0),
        ("p07_s5_eco1.png",   176.0),
        ("p08_s5_revb.png",   220.0),
        ("p09_s6_caliper.png",238.0),
        ("p10_s7_rules.png",  288.0),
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

    cmd = [
        FFMPEG, "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0",
        "-i", master_wav,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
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
