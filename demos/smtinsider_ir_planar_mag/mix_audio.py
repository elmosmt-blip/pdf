#!/usr/bin/env python3
"""
SMTInsider — IR Drop & Planar Magnetics (#9) Canonical Broadcast Audio Mixer.
Locked to Explainer #10 golden voice-00 standard (calm 1.02-1.16x tempo, warm 85Hz-10.5kHz EQ,
Dm9-Bbmaj7-Fmaj9-Csus4 ducked bed, -5 dBFS Peak / -22.5 dBFS RMS).
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from _audio_standard import mix_standard_master, remux_video_with_audio

TOTAL_SEC = 149.00
WORKDIR = "/tmp/remaster_v10"
OUT_WAV = f"{WORKDIR}/irpm_master_audio.wav"
MP4_PATH = os.path.join(os.path.dirname(__file__), "smtinsider_ir_planar_mag_explainer.mp4")

VO_WINDOWS = [
    (f"{WORKDIR}/irpm_vo_01.wav",   0.45,  12.60),
    (f"{WORKDIR}/irpm_vo_02.wav",  13.35,  49.25),
    (f"{WORKDIR}/irpm_vo_03.wav",  50.15,  90.10),
    (f"{WORKDIR}/irpm_vo_04.wav",  90.95, 134.10),
    (f"{WORKDIR}/irpm_vo_05.wav", 135.00, 147.80),
]

SCENE_CUTS = [7.20, 13.00, 49.80, 64.00, 90.60, 105.27, 119.93, 134.60, 144.20]


def main():
    mix_standard_master(TOTAL_SEC, VO_WINDOWS, SCENE_CUTS, OUT_WAV, min_tempo=1.02, max_tempo=1.16)
    if "--remux" in sys.argv:
        remux_video_with_audio(MP4_PATH, OUT_WAV)


if __name__ == "__main__":
    main()
