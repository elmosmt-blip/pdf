#!/usr/bin/env bash
# End-to-end zero-blur 1080p@30fps build pipeline for SMTInsider — IR Drop & Planar Mag (ext-ir-planar-mag)
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
DEMO_DIR="${ROOT_DIR}/demos/smtinsider_ir_planar_mag"
TMP="/tmp/irpm_vid"
FFMPEG="${FFMPEG:-/tmp/c2v-bin/ffmpeg}"
export PYTHONPATH="${PYTHONPATH:-/tmp/c2v-tools}"

mkdir -p "${TMP}"

echo "[1/5] Mixing mastered broadcast audio (149.00s)..."
python3 "${DEMO_DIR}/mix_audio.py"

echo "[2/5] Compiling native 1920x1080 C++17+OpenMP PBR SDF 3D renderer..."
g++ -O3 -march=native -fopenmp -std=c++17 "${DEMO_DIR}/render_3d.cpp" -o "${TMP}/render_3d" -lm

echo "[3/5] Rendering embedded viewport 3D frame + native 1080p 3D master clips (CRF 13)..."
"${TMP}/render_3d" app "${TMP}/app_vp_3d.ppm"

"${TMP}/render_3d" scene1 0 216 | \
  "${FFMPEG}" -y -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 30 -i - \
    -c:v libx264 -profile:v high -pix_fmt yuv420p -crf 13 -preset medium -movflags +faststart \
    "${TMP}/scene1_3d.mp4"

"${TMP}/render_3d" scene4 0 1320 | \
  "${FFMPEG}" -y -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 30 -i - \
    -c:v libx264 -profile:v high -pix_fmt yuv420p -crf 13 -preset medium -movflags +faststart \
    "${TMP}/scene4_3d.mp4"

echo "[4/5] Generating TRUE 6K (5760x3240) UI master..."
python3 "${DEMO_DIR}/render_ui_6k.py"

echo "[5/5] Compositing final 1920x1080@30fps broadcast MP4 (H.264 High CRF 16 slow + 192k AAC)..."
python3 "${DEMO_DIR}/compose_video.py" --render "${DEMO_DIR}/smtinsider_ir_planar_mag_explainer.mp4"

echo "Done: ${DEMO_DIR}/smtinsider_ir_planar_mag_explainer.mp4"
