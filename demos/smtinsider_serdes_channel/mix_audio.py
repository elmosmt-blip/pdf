#!/usr/bin/env python3
"""
SMTInsider — SerDes Channel & Touchstone (#8) Canonical Broadcast Audio Mixer.
Locked to Explainer #10 golden voice-00 standard (calm 1.02-1.16x tempo, warm 85Hz-10.5kHz EQ,
Dm9-Bbmaj7-Fmaj9-Csus4 ducked bed, -6 dBFS Peak / -22.5 dBFS RMS).
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from _audio_standard import mix_standard_master, remux_video_with_audio

TOTAL_SEC = 136.00
WORKDIR = "/tmp/remaster_b2"
OUT_WAV = f"{WORKDIR}/serdes_master_audio.wav"
MP4_PATH = os.path.join(os.path.dirname(__file__), "smtinsider_serdes_channel_explainer.mp4")

VO_WINDOWS = [
    (f"{WORKDIR}/serdes_vo_01.wav",   0.40,  13.80),
    (f"{WORKDIR}/serdes_vo_02.wav",  14.55,  48.80),
    (f"{WORKDIR}/serdes_vo_03.wav",  49.55,  82.80),
    (f"{WORKDIR}/serdes_vo_04.wav",  83.55, 121.80),
    (f"{WORKDIR}/serdes_vo_05.wav", 122.55, 134.80),
]

SCENE_CUTS = [7.80, 14.20, 49.20, 59.20, 83.20, 96.20, 109.20, 122.20, 127.80]


def main():
    mix_standard_master(TOTAL_SEC, VO_WINDOWS, SCENE_CUTS, OUT_WAV, min_tempo=1.02, max_tempo=1.16)
    if "--remux" in sys.argv:
        remux_video_with_audio(MP4_PATH, OUT_WAV)


if __name__ == "__main__":
    main()
