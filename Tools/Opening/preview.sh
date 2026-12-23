#!/bin/bash
# Capture both the fourteen second original and a walkthrough with the actual HUD.
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p work/opening
export WIDTH=1920 HEIGHT=1080
bin=.build/release/KitchenPreview
stage=Sources/Kitchen/Stage/Pier
dir=work/opening
cat > "$dir/Jump.srt" <<'SUBTITLES'
1
00:00:01,870 --> 00:00:05,270
Wait, wait. I need a proper run-up!

2
00:00:05,380 --> 00:00:06,510
[A scrape, two knocks]

3
00:00:10,910 --> 00:00:12,470
[Splash]

4
00:00:12,940 --> 00:00:14,000
[Elin laughs]
SUBTITLES

encode() {
  local soundtrack="$1" output="$2"
  shift 2
  ffmpeg -y -v error -f rawvideo -pix_fmt bgra -s 1920x1080 -r 30 -i pipe:0 \
    -i "$soundtrack" "$@" -c:a aac -b:a 192k -metadata:s:a:0 language=eng \
    -vf scale=out_color_matrix=bt709 -pix_fmt yuv420p -colorspace bt709 \
    -color_primaries bt709 -color_trc bt709 -c:v libx264 -threads 7 -preset fast -crf 16 \
    -movflags +faststart "$output"
}
"$bin" --pier --still "$dir/Jump.png" 10.5
"$bin" --pier --frames | encode "$stage/Take.m4a" "$dir/Jump.mp4" \
  -i "$dir/Jump.srt" -map 0:v -map 1:a -map 2:s -c:s mov_text \
  -metadata:s:s:0 language=eng -disposition:s:0 0 -metadata title="Nematomorpha — Elin’s jump"

# Mix the same cues as the scripted taps. No source masters are required to export.
ffmpeg -v error -y -stream_loop 1 -i "$stage/Ambience.m4a" -i "$stage/Goggles.m4a" \
    -i "$stage/Walk.m4a" -i "$stage/Take.m4a" -i "$stage/Approval.m4a" \
    -filter_complex "[0:a]atrim=duration=40,volume=0:enable='between(t,18,31.999)'[bed];\
[1:a]adelay=4000:all=1[intro];[2:a]asplit=2[a][b];[a]adelay=6800:all=1[out];\
[b]adelay=11000:all=1[across];[3:a]adelay=18000:all=1[take];[4:a]adelay=36000:all=1[approval];\
[bed][intro][out][across][take][approval]amix=inputs=6:duration=first:normalize=0,afade=t=out:st=39.48:d=0.52[mix]" \
    -map "[mix]" "$dir/Preview.wav"
"$bin" --tour --frames | encode "$dir/Preview.wav" "$dir/Chapter-One.mp4" \
  -map 0:v -map 1:a -metadata title="Nematomorpha — Both feet off the ground"

