#!/bin/bash
# Build video.mp4 (60 s, 720x1280, yuv420p) from frames/ + audio.wav,
# then make keyframes.jpg with the exact commands from the kit RULES.
set -euo pipefail
cd "$(dirname "$0")"

python3 generate_frames.py
python3 make_audio.py

rm -f seg-*.mp4 concat.txt
for i in 0 1 2 3 4 5 6 7; do
  # Slow push-in: scale grows 720x1280 -> 778x1383 over the shot, centre-cropped
  # back to 720x1280 (scale/crop is far faster than zoompan on this box).
  ffmpeg -v error -y -loop 1 -framerate 24 -t 7.5 -i "frames/shot-$i.png" \
    -vf "scale=w='720+58*n/179':h='1280+103*n/179':eval=frame,crop=720:1280:(in_w-720)/2:(in_h-1280)/2,format=yuv420p" \
    -r 24 -c:v libx264 -pix_fmt yuv420p -crf 20 "seg-$i.mp4"
  echo "file 'seg-$i.mp4'" >> concat.txt
done

ffmpeg -v error -y -f concat -safe 0 -i concat.txt -i audio.wav \
  -c:v libx264 -pix_fmt yuv420p -crf 20 -preset medium \
  -movflags +faststart -c:a aac -b:a 128k -shortest video.mp4

ffprobe -v error -show_entries format=duration,size \
  -show_entries stream=codec_name,codec_type,width,height,pix_fmt,r_frame_rate \
  -of default=noprint_wrappers=1 video.mp4

# --- keyframes.jpg: exact kit commands ---
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 video.mp4)
for i in 0 1 2 3 4 5 6 7; do
  T=$(awk -v i=$i -v d="$D" 'BEGIN { printf "%.3f", (i + 0.5) * d / 8 }')
  ffmpeg -v error -y -ss "$T" -i video.mp4 -frames:v 1 \
    -vf "scale=248:441:force_original_aspect_ratio=decrease,pad=248:441:(ow-iw)/2:(oh-ih)/2:black" still-$i.png
done
ffmpeg -v error -y -i still-%d.png -vf "tile=4x2:padding=4:color=black" -frames:v 1 -q:v 3 keyframes.jpg
rm -f still-*.png seg-*.mp4 concat.txt
ls -la video.mp4 keyframes.jpg
identify keyframes.jpg 2>/dev/null || python3 -c "from PIL import Image; print('keyframes.jpg', Image.open('keyframes.jpg').size)"
