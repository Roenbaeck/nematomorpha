#!/bin/bash
# Render the archived camera, with no viewfinder or captions. Short groups of
# frames keep scrubbing responsive. The audio master has its own playback clock.
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p work/review Sources/Kitchen/Stage/Review
out=work/review/talluddsbadet-1.mp4
WIDTH=1600 HEIGHT=900 .build/release/KitchenPreview --pier --frames |
    ffmpeg -y -v error -f rawvideo -pix_fmt bgra -s 1600x900 -r 30 -i pipe:0 \
      -vf scale=out_color_matrix=bt709 -pix_fmt yuv420p -colorspace bt709 \
      -color_trc bt709 -color_primaries bt709 -c:v libx264 -threads 6 -preset fast \
      -crf 21 -g 8 -bf 0 -movflags +faststart "$out"
test "$(ffprobe -v error -show_entries stream=nb_frames -of csv=p=0 "$out")" = 420
cp "$out" Sources/Kitchen/Stage/Review/
