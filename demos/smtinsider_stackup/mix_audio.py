#!/usr/bin/env python3
"""
SMTInsider — PCB Stackup & Impedance Planner (#4) Canonical Broadcast Audio Mixer.
Locked to Explainer #10 golden voice-00 standard (calm 1.02-1.16x tempo, warm 85Hz-10.5kHz EQ,
Dm9-Bbmaj7-Fmaj9-Csus4 ducked bed, -6 dBFS Peak / -22.5 dBFS RMS).
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from _audio_standard import mix_standard_master, remux_video_with_audio

TOTAL_SEC = 101.00
WORKDIR = "/tmp/remaster_b3"
OUT_WAV = f"{WORKDIR}/stk_master_audio.wav"
MP4_PATH = os.path.join(os.path.dirname(__file__), "smtinsider_stackup_explainer.mp4")

VO_WINDOWS = [
    (f"{WORKDIR}/stk_vo_01.wav",  0.40, 15.65),
    (f"{WORKDIR}/stk_vo_02.wav", 16.35, 38.65),
    (f"{WORKDIR}/stk_vo_03.wav", 39.35, 61.65),
    (f"{WORKDIR}/stk_vo_04.wav", 62.35, 82.65),
    (f"{WORKDIR}/stk_vo_05.wav", 83.35, 99.65),
]

SCENE_CUTS = [9.00, 16.00, 39.00, 62.00, 68.50, 75.50, 83.00, 96.00]


def main():
    mix_standard_master(TOTAL_SEC, VO_WINDOWS, SCENE_CUTS, OUT_WAV, min_tempo=1.02, max_tempo=1.16)
    if "--remux" in sys.argv:
        remux_video_with_audio(MP4_PATH, OUT_WAV)


if __name__ == "__main__":
    main()
