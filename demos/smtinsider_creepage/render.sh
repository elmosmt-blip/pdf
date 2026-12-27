#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
WORKDIR="/tmp/crp_vid"
FFMPEG="/tmp/c2v-bin/ffmpeg"
mkdir -p "$WORKDIR"

echo "[1/5] Compiling C++17+OpenMP 3D High-Voltage Isolation Lab PBR renderer (1920x1080)..."
g++ -O3 -fopenmp -march=native -ffast-math -std=c++17 "$ROOT/render_3d.cpp" -o "$WORKDIR/render_3d"

if [ ! -f "$WORKDIR/app_vp_3d.ppm" ]; then
  "$WORKDIR/render_3d" preview "$WORKDIR"
fi
if [ ! -f "$WORKDIR/scene1_3d.mp4" ]; then
  "$WORKDIR/render_3d" scene1 255 | "$FFMPEG" -v error -y -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 30 -i - \
    -c:v libx264 -preset fast -crf 14 -pix_fmt yuv420p "$WORKDIR/scene1_3d.mp4"
fi
if [ ! -f "$WORKDIR/scene4_3d.mp4" ]; then
  "$WORKDIR/render_3d" scene4 855 | "$FFMPEG" -v error -y -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 30 -i - \
    -c:v libx264 -preset fast -crf 14 -pix_fmt yuv420p "$WORKDIR/scene4_3d.mp4"
fi

echo "[2/5] Rendering True 4K (3840x2160) SMTInsider IEC HV Creepage & Slots UI Master..."
PYTHONPATH=/tmp/c2v-tools python3 "$ROOT/render_ui_4k.py"

echo "[3/5] Mastering 110.00s Stereo Broadcast Audio (VO + 118 BPM Tech Synth + SFX)..."
PYTHONPATH=/tmp/c2v-tools python3 "$ROOT/mix_audio.py"

echo "[4/5] Compositing 3,300 frames (110.00s @ 1920x1080 Full HD 30fps) & Muxing Final MP4..."
PYTHONPATH=/tmp/c2v-tools python3 "$ROOT/compose_video.py" --render "$ROOT/smtinsider_iec_creepage_explainer.mp4"

echo "[5/5] Done -> $ROOT/smtinsider_iec_creepage_explainer.mp4"
ls -lh "$ROOT/smtinsider_iec_creepage_explainer.mp4"
