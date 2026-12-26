#!/usr/bin/env python3
"""
Masters the 96.00s (44.1 kHz stereo) broadcast audio track for:
  "SMTInsider — Ohm's Law & Interactive 3D Circuit Lab"
Combines voice-00 narration (atempo=1.20), upbeat 112 BPM electronic-engineering synth pulse,
precision UI clicks, laser-wipe sweeps, LED color switch chimes, and PASS verification ping.
"""
import math
import os
import subprocess
import wave
import numpy as np

SR = 44100
DUR = 96.0
N = int(SR * DUR)
WORKDIR = "/tmp/ohm_vid"
FFMPEG = "/tmp/c2v-bin/ffmpeg"


def load_vo_sped(path, tempo=1.20):
    tmp = path.replace(".wav", "_fast.wav")
    cmd = [
        FFMPEG, "-v", "error", "-y", "-i", path,
        "-filter:a", f"atempo={tempo:.3f},highpass=f=80,acompressor=threshold=-18dB:ratio=2.8:attack=5:release=60",
        "-ar", str(SR), "-ac", "1", "-sample_fmt", "s16", tmp,
    ]
    subprocess.run(cmd, check=True)
    with wave.open(tmp, "rb") as w:
        raw = w.readframes(w.getnframes())
    data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    nz = np.where(np.abs(data) > 0.004)[0]
    if len(nz) > 0:
        i0 = max(0, nz[0] - int(0.03 * SR))
        i1 = min(len(data), nz[-1] + int(0.10 * SR))
        data = data[i0:i1]
    peak = np.max(np.abs(data)) + 1e-9
    data = data * (0.72 / peak)
    return data


def add_stereo(buf, start_s, sig_l, sig_r=None):
    if sig_r is None:
        sig_r = sig_l
    i0 = int(start_s * SR)
    i1 = min(N, i0 + len(sig_l))
    if i1 <= i0 or i0 < 0:
        return
    m = i1 - i0
    buf[i0:i1, 0] += sig_l[:m]
    buf[i0:i1, 1] += sig_r[:m]


def make_synth_bed():
    """Modern 112 BPM electronic-engineering ambient bed (Dm - F - C - Am)."""
    t = np.arange(N, dtype=np.float32) / SR
    beat_dur = 60.0 / 112.0  # 0.5357s per beat
    bar_dur = beat_dur * 4.0

    # Progression: Dm9 -> Fmaj7 -> Cadd9 -> Am7 (clean, crisp tech-lab feel)
    chords = [
        [146.83, 220.00, 261.63, 329.63],  # Dm7/9
        [174.61, 220.00, 261.63, 329.63],  # Fmaj7
        [130.81, 196.00, 261.63, 293.66],  # Cadd9
        [110.00, 164.81, 220.00, 261.63],  # Am7
    ]
    arp_notes = [
        [293.66, 349.23, 440.00, 523.25, 440.00, 349.23, 587.33, 440.00],
        [349.23, 440.00, 523.25, 659.25, 523.25, 440.00, 523.25, 440.00],
        [261.63, 329.63, 392.00, 523.25, 392.00, 329.63, 587.33, 392.00],
        [220.00, 261.63, 329.63, 440.00, 329.63, 261.63, 493.88, 329.63],
    ]

    bed = np.zeros((N, 2), dtype=np.float32)
    n_bars = int(math.ceil(DUR / bar_dur))

    for b in range(n_bars):
        ci = b % len(chords)
        b0 = b * bar_dur
        i0 = int(b0 * SR)
        i1 = min(N, int((b0 + bar_dur) * SR))
        if i1 <= i0:
            break
        tl = np.arange(i1 - i0, dtype=np.float32) / SR
        env = np.minimum(1.0, tl / 0.14) * np.minimum(1.0, (bar_dur - tl) / 0.18)

        # Warm clean electric pad
        pad_l = np.zeros_like(tl)
        pad_r = np.zeros_like(tl)
        for k, f in enumerate(chords[ci]):
            ph = 2.0 * math.pi * f * tl
            pad_l += np.sin(ph) * 0.048 + np.sin(ph * 2.0 + 0.3) * 0.009
            pad_r += np.sin(ph * 1.0018 + 0.25 * k) * 0.048 + np.sin(ph * 2.002) * 0.009
        # Gentle sub-bass anchor on beat 1 & beat 3
        root = chords[ci][0] * 0.5
        bass_env = (np.exp(-tl * 2.6) + 0.65 * np.exp(-np.maximum(0.0, tl - 2.0 * beat_dur) * 3.0) * (tl >= 2.0 * beat_dur))
        bass = np.sin(2.0 * math.pi * root * tl) * bass_env * 0.105

        bed[i0:i1, 0] += (pad_l * env + bass)
        bed[i0:i1, 1] += (pad_r * env + bass)

        # Crisp 8th-note digital lab arpeggio (gentle stereo ping-pong)
        step = beat_dur * 0.5
        for s in range(8):
            st = b0 + s * step
            si0 = int(st * SR)
            si1 = min(N, int((st + step * 0.92) * SR))
            if si1 <= si0:
                continue
            ts = np.arange(si1 - si0, dtype=np.float32) / SR
            f = arp_notes[ci][s]
            aenv = np.exp(-ts * 12.5) * (1.0 - np.exp(-ts * 180.0))
            pluck = (np.sin(2.0 * math.pi * f * ts) + 0.28 * np.sin(4.0 * math.pi * f * ts)) * aenv * 0.055
            pan = 0.38 if (s % 2 == 0) else 0.62
            bed[si0:si1, 0] += pluck * (1.0 - pan) * 1.4
            bed[si0:si1, 1] += pluck * pan * 1.4

        # Subtle muted pulse kick on beats 1 & 3 + soft precision tick on offbeats
        for beat_i in range(4):
            kt = b0 + beat_i * beat_dur
            ki0 = int(kt * SR)
            ki1 = min(N, ki0 + int(0.11 * SR))
            if ki1 <= ki0:
                continue
            tk = np.arange(ki1 - ki0, dtype=np.float32) / SR
            if beat_i in (0, 2):
                f_k = 52.0 + 70.0 * np.exp(-tk * 38.0)
                k_sig = np.sin(2.0 * math.pi * np.cumsum(f_k) / SR) * np.exp(-tk * 22.0) * 0.13
                bed[ki0:ki1, 0] += k_sig
                bed[ki0:ki1, 1] += k_sig
            else:
                # Subtle hi-precision lab tick
                tick = np.sin(2.0 * math.pi * 2400.0 * tk) * np.exp(-tk * 85.0) * 0.020
                bed[ki0:ki1, 0] += tick
                bed[ki0:ki1, 1] += tick

    # Clean fade-in (0.4s) & crisp musical ending fade (94.0..96.0s)
    fade_in = np.minimum(1.0, t / 0.45)
    fade_out = np.clip((DUR - t) / 1.8, 0.0, 1.0)
    bed *= (fade_in * fade_out)[:, None]
    return bed


def sfx_click(pitch=1650.0, vol=0.22):
    n = int(0.055 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    sig = (np.sin(2.0 * math.pi * pitch * t) + 0.5 * np.sin(2.0 * math.pi * pitch * 1.5 * t)) * np.exp(-t * 95.0)
    return sig * vol


def sfx_laser_wipe(dur=0.28, up=True, vol=0.20):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    u = t / dur
    f = (320.0 + 1350.0 * u) if up else (1650.0 - 1250.0 * u)
    env = np.sin(math.pi * u) ** 1.3
    rng = np.random.default_rng(102)
    noise = rng.standard_normal(n).astype(np.float32) * 0.16
    tone = np.sin(2.0 * math.pi * np.cumsum(f) / SR) * 0.55
    return (tone + noise) * env * vol


def sfx_chime(freqs, vol=0.18):
    n = int(0.55 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    sig = np.zeros(n, dtype=np.float32)
    for k, f in enumerate(freqs):
        t0 = k * 0.055
        m = np.maximum(0.0, t - t0)
        on = (t >= t0).astype(np.float32)
        sig += on * np.sin(2.0 * math.pi * f * m) * np.exp(-m * 7.5) * (1.0 - np.exp(-m * 140.0))
    return sig * vol


def main():
    vo_times = [
        (0.35, os.path.join(WORKDIR, "vo_01.wav")),
        (16.35, os.path.join(WORKDIR, "vo_02.wav")),
        (37.35, os.path.join(WORKDIR, "vo_03.wav")),
        (58.35, os.path.join(WORKDIR, "vo_04.wav")),
        (76.90, os.path.join(WORKDIR, "vo_05.wav")),
    ]

    vo_track = np.zeros(N, dtype=np.float32)
    for st, p in vo_times:
        clip = load_vo_sped(p, tempo=1.20)
        i0 = int(st * SR)
        i1 = min(N, i0 + len(clip))
        vo_track[i0:i1] += clip[:i1 - i0]
        print(f"  VO {os.path.basename(p)}: {st:.2f}s .. {st + len(clip)/SR:.2f}s ({len(clip)/SR:.2f}s)")

    bed = make_synth_bed()

    # Smooth RMS sidechain ducking under voiceover
    win = int(0.18 * SR)
    vo_sq = vo_track * vo_track
    kernel = np.ones(win, dtype=np.float32) / win
    vo_rms = np.sqrt(np.convolve(vo_sq, kernel, mode="same") + 1e-12)
    duck = np.clip(1.0 - np.clip(vo_rms / 0.045, 0.0, 1.0) * 0.66, 0.34, 1.0)
    bed *= duck[:, None]

    sfx = np.zeros((N, 2), dtype=np.float32)
    # Scene transition laser / viewport / shutter sweeps
    add_stereo(sfx, 0.02, sfx_laser_wipe(0.24, up=True, vol=0.14))
    add_stereo(sfx, 8.95, sfx_laser_wipe(0.28, up=True, vol=0.19))   # S1 -> App + Title
    add_stereo(sfx, 16.05, sfx_click(1450.0, 0.16))                  # Zoom into E-I-R-P
    add_stereo(sfx, 23.00, sfx_click(1750.0, 0.18))                  # Click LED Bias
    add_stereo(sfx, 37.05, sfx_click(1520.0, 0.16))                  # Zoom into Dual-Axis Chart
    add_stereo(sfx, 44.50, sfx_click(2100.0, 0.15))                  # 0805 Limit crossing ping
    add_stereo(sfx, 48.20, sfx_click(2400.0, 0.16))                  # 1206 Limit crossing ping
    add_stereo(sfx, 57.95, sfx_laser_wipe(0.30, up=True, vol=0.22))  # S3 -> Expanding 3D Lab
    # Live LED color switch clicks inside Scene 4 (58.0 + 1.8 / 3.7 / 5.6)
    add_stereo(sfx, 59.80, sfx_click(1850.0, 0.14))
    add_stereo(sfx, 61.70, sfx_click(2050.0, 0.14))
    add_stereo(sfx, 63.60, sfx_click(2250.0, 0.14))
    # Internal 3D Lab board laser wipes (LED -> R Parallel -> RF PI Atten)
    add_stereo(sfx, 65.45, sfx_laser_wipe(0.24, up=True, vol=0.18))
    add_stereo(sfx, 70.95, sfx_laser_wipe(0.24, up=True, vol=0.18))
    add_stereo(sfx, 76.45, sfx_laser_wipe(0.28, up=False, vol=0.20)) # S4 -> Design Verification
    add_stereo(sfx, 77.60, sfx_chime([587.33, 880.00, 1174.66], vol=0.16))  # PASS verification chord
    add_stereo(sfx, 91.45, sfx_laser_wipe(0.32, up=True, vol=0.19))  # Closing CTA shutter

    mix = bed * 0.88 + sfx
    mix[:, 0] += vo_track * 0.96
    mix[:, 1] += vo_track * 0.96

    # Gentle broadcast limiter targeting ~ -19.5 dBFS RMS / -4.6 dBFS Peak
    mix = np.tanh(mix * 1.48) * 0.62
    out_wav = os.path.join(WORKDIR, "master_audio.wav")
    pcm = np.clip(mix * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(out_wav, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())

    rms_db = 20.0 * math.log10(float(np.sqrt(np.mean(mix ** 2))) + 1e-12)
    peak_db = 20.0 * math.log10(float(np.max(np.abs(mix))) + 1e-12)
    print(f"[mix_audio] Wrote {out_wav} ({DUR:.2f}s stereo 44.1kHz) | Peak={peak_db:.1f} dBFS | RMS={rms_db:.1f} dBFS")


if __name__ == "__main__":
    main()
