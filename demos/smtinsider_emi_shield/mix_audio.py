#!/usr/bin/env python3
"""
SMTInsider — EMI Slot & Shield Can (#7) Canonical Broadcast Audio Mixer.
Locked to Explainer #10 golden voice-00 standard (calm 1.02-1.16x tempo, warm 85Hz-10.5kHz EQ,
Dm9-Bbmaj7-Fmaj9-Csus4 ducked bed, -5 dBFS Peak / -22.5 dBFS RMS).
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from _audio_standard import mix_standard_master, remux_video_with_audio

TOTAL_SEC = 134.00
WORKDIR = "/tmp/remaster_v10"
OUT_WAV = f"{WORKDIR}/emi_master_audio.wav"
MP4_PATH = os.path.join(os.path.dirname(__file__), "smtinsider_emi_shield_explainer.mp4")

VO_WINDOWS = [
    (f"{WORKDIR}/emi_vo_01.wav",   0.40,  13.10),
    (f"{WORKDIR}/emi_vo_02.wav",  13.85,  46.30),
    (f"{WORKDIR}/emi_vo_03.wav",  47.15,  80.80),
    (f"{WORKDIR}/emi_vo_04.wav",  81.65, 120.10),
    (f"{WORKDIR}/emi_vo_05.wav", 120.95, 132.60),
]

SCENE_CUTS = [7.50, 13.50, 46.80, 57.30, 81.30, 93.30, 105.60, 120.60, 126.20]


def main():
    mix_standard_master(TOTAL_SEC, VO_WINDOWS, SCENE_CUTS, OUT_WAV, min_tempo=1.02, max_tempo=1.16)
    if "--remux" in sys.argv:
        remux_video_with_audio(MP4_PATH, OUT_WAV)


if __name__ == "__main__":
    main()
