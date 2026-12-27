#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
OUT="$ROOT/demos/smtinsider_serdes_channel/smtinsider_serdes_channel_explainer.mp4"
export PYTHONPATH="/tmp/c2v-tools:${PYTHONPATH:-}"
mkdir -p /tmp/serdes_vid

echo "[1/4] Mastering 136.00s stereo audio..."
python3 "$ROOT/demos/smtinsider_serdes_channel/mix_audio.py"

echo "[2/4] Compiling & rendering native 1080p adaptive-RGSS 3D PBR clips..."
g++ -O3 -march=native -ffast-math -fopenmp "$ROOT/demos/smtinsider_serdes_channel/render_3d.cpp" -o /tmp/serdes_vid/render_3d
/tmp/serdes_vid/render_3d preview /tmp/serdes_vid
/tmp/serdes_vid/render_3d scene1 234 | /tmp/c2v-bin/ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 30 -i - -c:v libx264 -crf 13 -preset fast -pix_fmt yuv420p /tmp/serdes_vid/scene1_3d.mp4
/tmp/serdes_vid/render_3d scene4 1170 | /tmp/c2v-bin/ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 30 -i - -c:v libx264 -crf 13 -preset fast -pix_fmt yuv420p /tmp/serdes_vid/scene4_3d.mp4

echo "[3/4] Rendering TRUE 6K (5760x3240) SMTInsider UI master..."
python3 "$ROOT/demos/smtinsider_serdes_channel/render_ui_6k.py"

echo "[4/4] Compositing zero-blur Full HD 1920x1080@30fps explainer..."
python3 "$ROOT/demos/smtinsider_serdes_channel/compose_video.py" --render "$OUT"
echo "Done -> $OUT"
