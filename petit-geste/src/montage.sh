#!/bin/bash
# Étalonnage doux, vignettage léger, fondu au noir, son et export pour TikTok / Reels / Shorts.
set -e
W=${PG_WORK:?}; D=$(cd "$(dirname "$0")/.." && pwd)
${PY:-python3} "$D/src/audio.py" "$W/son.wav"
ffmpeg -v error -y -framerate 30 -i "$W/images/%04d.png" -i "$W/son.wav" -frames:v 450 -t 15 \
 -vf "eq=saturation=1.10:contrast=1.04:gamma=1.02,colorbalance=rm=0.02:bm=-0.02:rh=0.015:bh=-0.02,unsharp=5:5:0.35,vignette=PI/9,fade=t=out:st=14.35:d=0.62,format=yuv420p" \
 -c:v libx264 -preset slow -crf 16 -profile:v high -r 30 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 256k -ar 48000 -movflags +faststart "$D/le-petit-geste.mp4"
ffprobe -v error -count_frames -show_entries stream=codec_name,width,height,r_frame_rate,nb_read_frames,duration -of compact "$D/le-petit-geste.mp4"
