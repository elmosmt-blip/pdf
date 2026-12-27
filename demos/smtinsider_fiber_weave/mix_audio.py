#!/usr/bin/env python3
"""
Broadcast Audio Mastering for Explainer #11: SMTInsider — Fiber Weave Effect & Glass-Style Skew (ext-fiber-weave).
Imports canonical golden #10 standard from demos/_audio_standard.py (voice-00, calm 1.02-1.15x tempo,
strict zero-overlap guard, warm EQ + broadcast compression, Dm9-Bbmaj7-Fmaj9-Csus4 ducked bed, -5 dBFS limiter).
Total length: 146.00 s (4,380 frames @ 30 fps).
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from _audio_standard import mix_standard_master, remux_video_with_audio

TOTAL_S = 146.00
TMP = "/tmp/fwe_vid"
OUT_WAV = f"{TMP}/master_audio.wav"
OUT_MP4 = "demos/smtinsider_fiber_weave/smtinsider_fiber_weave_explainer.mp4"

# Exact synchronized narration windows (matched verbatim to compose_video.py!)
VO_WINDOWS = [
    (f"{TMP}/vo_s1.wav",   0.60,  13.60),  # S1: 0.00-14.50s (Hook + Title + Tab Entry)
    (f"{TMP}/vo_s2.wav",  15.20,  48.20),  # S2: 14.50-49.50s (1080 0° Hit -> Live 10° Rotation)
    (f"{TMP}/vo_s3.wav",  50.20,  83.30),  # S3: 49.50-84.50s (Dual Sweeps + 8-Glass Shoot-Out)
    (f"{TMP}/vo_s4.wav",  85.20, 119.20),  # S4: 84.50-120.50s (3D Weave Lab: Act1/Act2/Act3)
    (f"{TMP}/vo_s5.wav", 121.20, 140.50),  # S5: 120.50-146.00s (NE-1078 PASS + Playbook + End Card)
]

SCENE_CUTS = [8.00, 14.50, 49.50, 84.50, 96.50, 108.50, 120.50, 140.00]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--remux", action="store_true", help="Also stream-copy remux OUT_MP4 with master_audio.wav")
    args = ap.parse_args()

    mix_standard_master(
        total_s=TOTAL_S,
        vo_windows=VO_WINDOWS,
        scene_cuts=SCENE_CUTS,
        out_wav=OUT_WAV,
        min_tempo=1.02,
        max_tempo=1.15,
    )
    if args.remux:
        remux_video_with_audio(OUT_MP4, OUT_WAV)


if __name__ == "__main__":
    main()
