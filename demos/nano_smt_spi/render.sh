#!/usr/bin/env bash
# Nano Code2Video (C++17 + FFmpeg): 1280x720@30fps 16.0s SMT Stencil & Koh Young 3D SPI
set -euo pipefail
cd "$(dirname "$0")" && mkdir -p out build
FFMPEG="${FFMPEG:-/tmp/c2v-bin/ffmpeg}"
g++ -O3 -fopenmp -march=native -ffast-math -std=c++17 render.cpp -o build/render
build/render | "$FFMPEG" -v error -y -f rawvideo -pix_fmt rgb24 -s 1280x720 -r 30 -i - \
  -i build/audio.wav -c:v libx264 -preset fast -crf 18 -pix_fmt yuv420p -movflags +faststart \
  -c:a aac -b:a 192k out/smt_stencil_3d_spi.mp4
rm -r build
