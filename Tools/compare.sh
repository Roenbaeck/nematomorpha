#!/bin/bash
# Compare two synced full 1920x1080 exports. Only the horizontal crop changes.
# The soundtrack and optional captions come from the revised export.
set -euo pipefail
cd "$(dirname "$0")/.."
before="${1:-work/pass2/Kitchen.mp4}"
after="${2:-work/Kitchen.mp4}"
left="${3:-Second pass}"
right="${4:-Third pass}"
review="${REVIEW_DIR:-work/review}"
mkdir -p "$review"
swift Tools/CompareTitles.swift "$review/titles.png" "$left" "$right"
for movie in "$before" "$after"; do
    size=$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate,nb_frames -of csv=p=0 "$movie")
    [[ "$size" == '1920,1080,30/1,1452' ]] || { echo "Unexpected movie format in $movie" >&2; exit 1; }
done
ffmpeg -v error -y -i "$before" -i "$after" -i "$review/titles.png" \
    -filter_complex '[0:v]crop=960:1080:564:0[left];[1:v]crop=960:1080:564:0[right];[left][right]hstack=inputs=2,drawbox=x=959:y=0:w=2:h=ih:c=black@0.68:t=fill[pair];[pair][2:v]overlay=0:H-h:repeatlast=1[review]' \
    -map '[review]' -map 1:a -map '1:s?' -c:v libx264 -preset fast -crf 16 -threads 7 -pix_fmt yuv420p \
    -colorspace bt709 -color_trc bt709 -color_primaries bt709 -c:a copy -c:s copy \
    -movflags +faststart -metadata title="Elin — $left / $right" "$review/Elin-Comparison.mp4"

# Frame 1298 falls just after the final line. Keep the crops pixel for pixel.
ffmpeg -v error -y -ss 43.26666 -i "$before" -ss 43.26666 -i "$after" -i "$review/titles.png" \
    -filter_complex '[0:v]crop=708:742:690:0[left];[1:v]crop=708:742:690:0[right];[left][right]hstack=inputs=2,drawbox=x=707:y=0:w=2:h=ih:c=black@0.68:t=fill[pair];[2:v]scale=1416:-1[title];[pair][title]overlay=0:H-h[comparison]' \
    -map '[comparison]' -frames:v 1 "$review/Elin-Comparison.png"

# Look at the M, OO, V and ING in "moving" on the time base of the sound.
strip=0
for movie in "$before" "$after"; do
    ffmpeg -v error -y -ss 42 -i "$movie" \
        -vf "select='eq(n,6)+eq(n,8)+eq(n,12)+eq(n,15)',crop=378:406:860:172,tile=4x1:padding=6:color=0x0b1211" \
        -frames:v 1 "$review/speech-$strip.png"
    strip=$((strip + 1))
done
swift Tools/SpeechStudy.swift "$review" "$left" "$right"
