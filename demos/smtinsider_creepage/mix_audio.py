#!/usr/bin/env python3
"""
SMTInsider — IEC HV Creepage & Air Slots (#5) Canonical Broadcast Audio Mixer.
Locked to Explainer #10 golden voice-00 standard (calm 1.02-1.16x tempo, warm 85Hz-10.5kHz EQ,
Dm9-Bbmaj7-Fmaj9-Csus4 ducked bed, -6 dBFS Peak / -22.5 dBFS RMS).
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from _audio_standard import mix_standard_master, remux_video_with_audio

TOTAL_SEC = 110.00
WORKDIR = "/tmp/remaster_b2"
OUT_WAV = f"{WORKDIR}/crp_master_audio.wav"
MP4_PATH = os.path.join(os.path.dirname(__file__), "smtinsider_iec_creepage_explainer.mp4")

VO_WINDOWS = [
    (f"{WORKDIR}/crp_vo_01.wav",  0.40,  15.10),
    (f"{WORKDIR}/crp_vo_02.wav", 15.85,  37.60),
    (f"{WORKDIR}/crp_vo_03.wav", 38.35,  63.10),
    (f"{WORKDIR}/crp_vo_04.wav", 63.85,  91.60),
    (f"{WORKDIR}/crp_vo_05.wav", 92.35, 108.60),
]

SCENE_CUTS = [8.50, 15.50, 38.00, 49.40, 63.50, 72.50, 82.50, 92.00, 105.00]


def main():
    mix_standard_master(TOTAL_SEC, VO_WINDOWS, SCENE_CUTS, OUT_WAV, min_tempo=1.02, max_tempo=1.16)
    if "--remux" in sys.argv:
        remux_video_with_audio(MP4_PATH, OUT_WAV)


if __name__ == "__main__":
    main()
