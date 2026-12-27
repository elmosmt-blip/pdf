#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
DIR="$ROOT/demos/smtinsider_field_solver_2d"
TMP="/tmp/fs2d_vid"
FFMPEG="/tmp/c2v-bin/ffmpeg"
export PYTHONPATH="/tmp/c2v-tools:${PYTHONPATH:-}"
mkdir -p "$TMP"

echo "=== [1/5] Export real 48x28 Laplace PDE field maps from calcExtFieldSolver2d ==="
# Expects /tmp/fs2d_vid/fields.json & fields.bin (generated via Node module call to src/engine/calculators/ext_field_solver_2d.js)

echo "=== [2/5] Mix 152.00s broadcast stereo soundtrack ==="
python3 "$DIR/mix_audio.py"

echo "=== [3/5] Compile & render native PBR 3D Quasi-TEM scenes ==="
g++ -O3 -march=native -ffast-math -fopenmp -std=c++17 "$DIR/render_3d.cpp" -o "$TMP/render_3d"
"$TMP/render_3d" app
"$TMP/render_3d" scene1 | "$FFMPEG" -y -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 30 -i - \
  -c:v libx264 -preset medium -crf 14 -pix_fmt yuv420p -an "$TMP/s1_3d.mp4"
"$TMP/render_3d" scene4 0 1320 | "$FFMPEG" -y -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 30 -i - \
  -c:v libx264 -preset medium -crf 14 -pix_fmt yuv420p -an "$TMP/s4_3d.mp4"

echo "=== [4/5] Generate true 6K (5760x3240) UI master ==="
python3 "$DIR/render_ui_6k.py"

echo "=== [5/5] Compose & encode Full HD 1080p @ 30fps master MP4 ==="
cd "$ROOT"
python3 "$DIR/compose_video.py"
echo "=== DONE: $DIR/smtinsider_field_solver_2d_explainer.mp4 ==="
