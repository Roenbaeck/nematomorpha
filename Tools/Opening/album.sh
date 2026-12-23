#!/bin/bash
# Render the family print and 14 thumbnails using the actual game camera.
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p work/opening
WIDTH=1920 HEIGHT=1080 .build/release/KitchenPreview --pier --family --still work/opening/family.png 10.504
ffmpeg -v error -y -i work/opening/family.png -vf scale=1536:864 -q:v 2 Sources/Kitchen/Stage/Pier/Family.jpg
for i in {0..13}; do
WIDTH=208 HEIGHT=117 .build/release/KitchenPreview --pier --still "work/opening/thumb-$i.png" "$i.5"
done
ffmpeg -v error -y -framerate 1 -i work/opening/thumb-%d.png -vf "scale=144:88,tile=14x1" -frames:v 1 -q:v 2 Sources/Kitchen/Stage/Pier/Filmstrip.jpg
