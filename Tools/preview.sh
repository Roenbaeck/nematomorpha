#!/bin/bash
# Build the release executable first. Capture the asking path at 30 fps.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p work
export WIDTH=1920 HEIGHT=1080
python3 - <<'PY'
from pathlib import Path
import json
def stamp(seconds):
    m,s=divmod(round(seconds*1000),60000)
    return f'00:{m:02}:{s//1000:02},{s%1000:03}'
lines=json.loads(Path('Sources/Kitchen/Stage/Cues.json').read_text())['lines']
Path('work/Kitchen.srt').write_text(''.join(
    f"{i}\n{stamp(l['start'])} --> {stamp(l['end'])}\n{l['text']}\n\n"
    for i,l in enumerate(lines,1)))
PY
.build/release/KitchenPreview --still work/Elin.png 32.4
.build/release/KitchenPreview --hand --frames | ffmpeg -y -v error \
    -f rawvideo -pix_fmt bgra -s "${WIDTH}x${HEIGHT}" -r 30 -i pipe:0 \
    -i Sources/Kitchen/Stage/Kitchen.m4a -i work/Kitchen.srt \
    -map 0:v -map 1:a -map 2:s -c:s mov_text -metadata:s:s:0 language=eng \
    -disposition:s:0 0 -metadata:s:a:0 language=eng -c:a aac -b:a 160k \
    -vf scale=out_color_matrix=bt709 -pix_fmt yuv420p -colorspace bt709 \
    -color_primaries bt709 -color_trc bt709 -c:v libx264 -threads 7 -preset fast -crf 16 \
    -movflags +faststart -metadata title="Nematomorpha — The kitchen" work/Kitchen.mp4
