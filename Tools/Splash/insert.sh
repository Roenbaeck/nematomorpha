#!/bin/bash
# Render the tabletop shot from the existing oak table and the original movie.
set -euo pipefail
cd "$(dirname "$0")/../.."
d=work/splash/insert
mkdir -p "$d"
if [[ "${1:-}" != --pack ]]; then
    ffmpeg -y -v error -i Sources/Kitchen/Stage/Review/talluddsbadet-1.mp4 \
        -frames:v 1 "$d/start.png"
    "${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}" --background --factory-startup \
        --threads 7 --python-exit-code 1 --python Tools/Splash/insert.py
fi
ffmpeg -v error -y -framerate 30 -i "$d/take%03d.png" -frames:v 78 \
    -vf scale=out_color_matrix=bt709 -pix_fmt yuv420p -colorspace bt709 \
    -color_trc bt709 -color_primaries bt709 -c:v libx264 -threads 6 -preset slow \
    -crf 16 -g 8 -bf 0 -movflags +faststart "$d/Handoff.mp4"
test "$(ffprobe -v error -show_entries stream=width,height,nb_frames -of csv=p=0 "$d/Handoff.mp4")" = 1600,900,78
cp "$d/Handoff.mp4" Sources/Kitchen/Stage/Splash/
