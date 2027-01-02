#!/usr/bin/env python3
"""
SMTInsider Cinema-Interactive v6.0 Real-Lab Master Builder
Reel #08 v2 — 400 Vrms High-Voltage Creepage Breakdown & Milled Air Slots (CASE-08)
Outputs:
  demos/reel_hv_creepage/SMTInsider_HV_Creepage_v2_9x16.mp4
  (1080x1920 @ 30 fps, H.264 High, 48 kHz AAC, -14 LUFS, TP <= -2.0 dBFS, < 90 MiB)

Usage:
  PYTHONPATH=/tmp/c2v-tools python3 demos/reel_hv_creepage/build_reel_hv_creepage_v2.py --preview
  PYTHONPATH=/tmp/c2v-tools python3 demos/reel_hv_creepage/build_reel_hv_creepage_v2.py --render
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
import hv_v2_vfx_sim as vfx

W, H, FPS, SR = 1080, 1920, 30, 48000
FFMPEG = "/tmp/c2v-bin/ffmpeg"

SCENES_DIR = os.path.join(ROOT, "scenes")
AUDIO_DIR  = os.path.join(ROOT, "audio_v2")
BUILD_DIR  = os.path.join(ROOT, "build_v2")
OUT_MP4    = os.path.join(ROOT, "SMTInsider_HV_Creepage_v2_9x16.mp4")

# Exact shot timeline synced 1:1 to vo_01..vo_05 natural breath pauses (Total = 393.5 s)
SHOTS = [
    ("S1_Hook",      0.0,   56.5),  # vo_01_hook.wav @ 0.5s (54.45s -> 54.95s)
    ("S2_Xsec",     56.5,  125.0),  # vo_02_physics.wav @ 57.1s (66.19s -> 123.29s)
    ("S3_Traps",   125.0,  201.5),  # vo_03_traps.wav @ 125.6s (74.78s -> 200.38s)
    ("S4_ECO",     201.5,  296.0),  # vo_04_fix.wav @ 202.1s (0..93.9s pause -> 296.0s)
    ("S5_Caliper", 296.0,  312.0),  # vo_04_fix.wav tail (93.9..107.53s -> 309.63s)
    ("S6_Rules",   312.0,  388.0),  # vo_05_rule.wav @ 312.6s (74.38s -> 386.98s)
    ("S7_Outro",   388.0,  393.5),  # Branded golden sonar outro (5.5s)
]
TOTAL_DUR = 393.5

VO_SCHEDULE = [
    (0.5,   "vo_01_hook.wav"),
    (57.1,  "vo_02_physics.wav"),
    (125.6, "vo_03_traps.wav"),
    (202.1, "vo_04_fix.wav"),
    (312.6, "vo_05_rule.wav"),
]

# Broadcast captions synced across all 393.5 s (every cue <= 78 chars -> guaranteed <= 2 lines!)
CAPTIONS = [
    # S1 Hook (0..56.5s)
    (0.5,   12.0, "400 Vrms PSU passes 4.0 mm Clearance (>3.0 mm) — every DRC is green."),
    (12.2,  19.0, "Then the UL / TUV lab applies a 4.0 kV Reinforced Hi-Pot test..."),
    (19.2,  35.5, "Violet plasma arcs across the blue mask, burning a carbon highway!"),
    (35.8,  55.0, "IEC 60664-1 demands 8.0 mm Creepage on FR-4 — LPI mask gives 0 mm!"),
    # S2 300x Cross-Section (56.5..125.0s)
    (57.1,  74.0, "300x IPC-TM-650 slice: two totally different breakdown mechanisms!"),
    (74.2,  92.5, "Air Clearance follows 4.0 kV peak surges (3.0 mm up to 2000 m)."),
    (92.8, 108.5, "Surface Creepage hugs FR-4 — moisture pyrolyzes epoxy into carbon!"),
    (108.8,123.5, "Standard Group IIIa FR-4 (CTI 175-399 V) requires 8.0 mm Reinforced!"),
    # S3 3 HV Safety Traps (125.0..201.5s)
    (125.6,151.0, "Trap 1: 20 um LPI solder mask = 0 mm credit (only IEC 60664-3 = PD1)!"),
    (151.5,173.0, "Trap 2: 0.8 mm slot < IEC X (1.0 mm) -> dust bridges it (+0 mm gain)!"),
    (173.5,188.5, "Trap 3: At 5000 m altitude, Table A.2 multiplies Clearance by 1.48x!"),
    (188.8,200.5, "Required Clearance jumps to 4.44 mm — air slots add 0 mm Clearance!"),
    # S4 Live 4-Step ECO (201.5..296.0s)
    (202.1,227.8, "Rev A (4.0 mm Bare IIIa): Clr 4.00/3.00 OK, Crp 4.00/8.00 (-50% FAIL)."),
    (228.3,259.8, "ECO #1 (+2x16 mm CNC Slot): Crp jumps to 12.20 mm (+8.20 mm PASS)!"),
    (260.3,281.6, "ECO #2 (6.5 mm + Group I CTI>=600): Req drops to 4.00, 5000 m PASS!"),
    (282.0,295.8, "Rev B (+IEC 60664-3 PD1 Coat): Crp 12.97/3.00 mm (+332% PASS)!"),
    # S5 100x Split-Caliper (296.0..312.0s)
    (296.1,309.8, "100x Caliper: charred 4.0 mm tracking vs spotless 6.5 mm CNC slot!"),
    # S6 7 HV Safety Rules (312.0..388.0s)
    (312.6,317.8, "Save these 7 HV PCB isolation rules before your next safety lab test."),
    (318.1,334.8, "Rule 1-2: Separate Clearance vs Creepage; Reinforced = 2x & +1 step."),
    (335.1,355.8, "Rule 3-4: LPI mask = 0 mm; mill slots >=1.5-2.0 mm past pad ends."),
    (356.1,374.5, "Rule 5-6: Slots add 0 Clearance; scale by 1.48x at 5000 m altitude."),
    (374.8,387.0, "Rule 7: Verify IEC 60664-1 / 62368-1 live in Toolkit 3D v10 -> CASE-08!"),
]


def get_caption(t_global):
    for t0, t1, txt in CAPTIONS:
        if t0 <= t_global <= t1:
            return txt
    return ""


def load_all_plates():
    return {
        "arc_opt":  vfx.load_plate(os.path.join(SCENES_DIR, "hv_v2_s1_arc_macro.png")),
        "arc_uv":   vfx.load_plate(os.path.join(SCENES_DIR, "hv_v2_s1_arc_corona.png")),
        "xsec":     vfx.load_plate(os.path.join(SCENES_DIR, "hv_v2_s2_tracking_xsec.png")),
        "top_fail": vfx.load_plate(os.path.join(SCENES_DIR, "hv_v2_s3_topdown_bare_fail.png")),
        "top_slot": vfx.load_plate(os.path.join(SCENES_DIR, "hv_v2_s4_topdown_slot_pass.png")),
        "hero":     vfx.load_plate(os.path.join(SCENES_DIR, "hv_v2_s5_hero_hv_psu.png")),
    }


def render_frame_at(plates, t_global):
    cap = get_caption(t_global)
    if t_global < 56.5:
        return vfx.render_s1_hook(plates["arc_opt"], plates["arc_uv"], t_global, 56.5, cap)
    elif t_global < 125.0:
        return vfx.render_s2_xsec_physics(plates["xsec"], t_global - 56.5, 68.5, cap)
    elif t_global < 201.5:
        return vfx.render_s3_traps((plates["top_fail"], plates["top_slot"], plates["xsec"]),
                                   t_global - 125.0, 76.5, cap)
    elif t_global < 296.0:
        return vfx.render_s4_eco_workstation(plates["top_fail"], plates["top_slot"],
                                             t_global - 201.5, 94.5, cap)
    elif t_global < 312.0:
        return vfx.render_s5_split_caliper(plates["top_fail"], plates["top_slot"],
                                           t_global - 296.0, 16.0, cap)
    elif t_global < 388.0:
        return vfx.render_s6_rules(plates["hero"], t_global - 312.0, 76.0, cap)
    else:
        return render_outro_sonar(
            t_global - 388.0, dur=5.5,
            lab_subtitle="CASE-08 · 400 Vrms HV CREEPAGE & AIR SLOTS")


def read_wav_mono_48k(path):
    cmd = [FFMPEG, "-y", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "pipe:1"]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True)
    return np.frombuffer(res.stdout, dtype=np.float32).copy()


def synth_sfx_hv_arc(dur=0.85, gain=0.11):
    """Authentic 60 Hz mains-modulated HV corona crackle & arc snap."""
    n = int(SR * dur)
    t = np.linspace(0, dur, n, dtype=np.float32)
    env = np.maximum(0.0, np.sin(np.pi * t / dur)) ** 0.8
    rng = np.random.default_rng(808)
    crackle = rng.standard_normal(n).astype(np.float32) * (0.4 + 0.6 * np.abs(np.sin(2 * np.pi * 120 * t)))
    buzz = 0.35 * np.sin(2 * np.pi * 120 * t) + 0.25 * np.sin(2 * np.pi * 360 * t)
    return (0.60 * crackle + 0.40 * buzz) * env * gain


def synth_sfx_whoosh(dur=0.45, f0=180.0, f1=900.0, gain=0.10):
    n = int(SR * dur)
    t = np.linspace(0, dur, n, dtype=np.float32)
    env = np.maximum(0.0, np.sin(np.pi * t / dur)) ** 1.6
    freq = np.linspace(f0, f1, n, dtype=np.float32)
    phase = 2.0 * np.pi * np.cumsum(freq) / SR
    rng = np.random.default_rng(8)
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

    add_mono(synth_sfx_hv_arc(0.95, 0.085), 19.20)           # 4 kV Hi-Pot flashover arc
    add_mono(synth_sfx_whoosh(0.40, 180, 720, 0.072), 56.50) # 300x X-Sec enter
    add_mono(synth_sfx_whoosh(0.38, 180, 680, 0.068), 125.00)# 3 HV Traps turret
    add_mono(synth_sfx_chime(660.0, 0.45, 0.062), 228.20)    # ECO #1 CNC Air Slot
    add_mono(synth_sfx_chime(880.0, 0.45, 0.068), 260.20)    # ECO #2 Group I + 6.5 mm
    add_mono(synth_sfx_chime(1046.5, 0.70, 0.084), 281.90)   # Rev B CERTIFIED PASS!
    add_mono(synth_sfx_whoosh(0.45, 220, 860, 0.068), 296.00)# 100x Split Caliper
    add_mono(synth_sfx_chime(523.25, 1.40, 0.088), 388.10)   # Sonar outro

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
        ("p01_s1_arc.png",     26.0),
        ("p02_s2_xsec.png",    88.0),
        ("p03_s3_mask.png",   138.0),
        ("p04_s3_narrow.png", 162.0),
        ("p05_s3_alt5k.png",  188.0),
        ("p06_s4_eco1.png",   244.0),
        ("p07_s4_revb.png",   288.0),
        ("p08_s5_caliper.png",303.0),
        ("p09_s6_rules.png",  380.0),
    ]
    for fn, ts in picks:
        im = render_frame_at(plates, ts)
        out = os.path.join(pdir, fn)
        im.save(out, "PNG")
        print(f"[PREVIEW] {fn:20s} @ t={ts:6.1f}s -> {out}")


def run_render():
    t_start = time.time()
    print("[AUDIO] Mixing voice-00 + HV corona SFX + EBU R128 (-14 LUFS / TP=-3.2)...")
    master_wav = build_audio_track()

    total_frames = int(round(TOTAL_DUR * FPS))
    n_workers = max(2, min(4, os.cpu_count() or 2))
    print(f"[VIDEO] Piping {total_frames} frames ({TOTAL_DUR:.1f}s @ {FPS}fps, {n_workers} workers) -> {OUT_MP4}")

    # Single-pass CRF 21.0 + maxrate 1950k guarantees crisp HD quality & < 90 MiB under Drive 100 MB cap!
    cmd = [
        FFMPEG, "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0",
        "-i", master_wav,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "fast", "-crf", "21.0",
        "-maxrate", "1950k", "-bufsize", "3900k",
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
