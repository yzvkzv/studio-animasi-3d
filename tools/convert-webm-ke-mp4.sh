#!/usr/bin/env bash
# Mode 2: konversi WebM hasil rekaman browser studio -> MP4 (H.264+AAC).
# Pakai: bash tools/convert-webm-ke-mp4.sh studio-animasi-3d.webm [keluaran.mp4]
set -euo pipefail
IN="${1:?Pakai: convert-webm-ke-mp4.sh file.webm [keluaran.mp4]}"
OUT="${2:-${IN%.webm}.mp4}"
ffmpeg -y -i "$IN" -c:v libx264 -pix_fmt yuv420p -crf 19 -preset medium \
  -c:a aac -b:a 160k -movflags +faststart "$OUT"
echo "Selesai: $OUT"
