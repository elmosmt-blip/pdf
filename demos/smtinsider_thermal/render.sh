#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
WORKDIR="/tmp/thermal_vid"
FFMPEG="/tmp/c2v-bin/ffmpeg"
mkdir -p "$WORKDIR"

echo "[1/4] Compiling C++17+OpenMP 3D Studio PBR + FLIR Cutaway renderer..."
g++ -O3 -fopenmp -march=native -ffast-math -std=c++17 "$ROOT/render_3d.cpp" -o "$WORKDIR/render_3d"

if [ ! -f "$WORKDIR/ui_thumb.png" ]; then
  "$WORKDIR/render_3d" thumb "$WORKDIR/ui_thumb.ppm"
  "$FFMPEG" -v error -y -i "$WORKDIR/ui_thumb.ppm" "$WORKDIR/ui_thumb.png"
fi
if [ ! -f "$WORKDIR/scene1_3d.mp4" ]; then
  "$WORKDIR/render_3d" scene1 255 | "$FFMPEG" -v error -y -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 30 -i - \
    -c:v libx264 -preset fast -crf 14 -pix_fmt yuv420p "$WORKDIR/scene1_3d.mp4"
fi
if [ ! -f "$WORKDIR/scene4_3d.mp4" ]; then
  "$WORKDIR/render_3d" scene4 549 | "$FFMPEG" -v error -y -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 30 -i - \
    -c:v libx264 -preset fast -crf 14 -pix_fmt yuv420p "$WORKDIR/scene4_3d.mp4"
fi

echo "[2/4] Mastering 90.00s Stereo Broadcast Audio (VO + Synth-Ambient Score + UI/Airflow SFX)..."
PYTHONPATH=/tmp/c2v-tools python3 "$ROOT/mix_audio.py"

echo "[3/4] Compositing 2,700 frames (90.00s @ 1920x1080 Full HD 30fps, 4K UI canvas) & Muxing Final H.264+AAC MP4..."
PYTHONPATH=/tmp/c2v-tools python3 "$ROOT/compose_video.py" --render "$ROOT/smtinsider_thermal_explainer.mp4"

echo "[4/4] Done -> $ROOT/smtinsider_thermal_explainer.mp4"
ls -lh "$ROOT/smtinsider_thermal_explainer.mp4"
