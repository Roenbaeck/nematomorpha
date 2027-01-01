#!/bin/bash
# Run the installed measurement build, then collect only its timing report.
set -euo pipefail
cd "$(dirname "$0")/../.."
device="${1:?Specify the physical iPhone identifier}"
run="${2:-native}"
place="${3:-kitchen}"
case "$run" in
  native|60|150|200|warm|paced) ;;
  *) echo "Use native, 60, 150, 200, warm or paced" >&2; exit 2 ;;
esac
case "$place" in
  kitchen) seconds=55 ;;
  pier) seconds=38 ;;
  shallows) seconds=212 ;;
  evening) seconds=250 ;;
  boathouses) seconds=215 ;;
  closing) seconds=215 ;;
  asking) seconds=235 ;;
  *) echo "Use kitchen, pier, shallows, evening, boathouses, closing or asking" >&2; exit 2 ;;
esac
bundle=com.subside.nematomorpha
mkdir -p work/perf
path="work/perf/$place-$run-$(date +%Y%m%d-%H%M%S).json"
xcrun devicectl device process launch --device "$device" --timeout 25 --terminate-existing \
    "$bundle" -- "--$place-benchmark-$run"
sleep "$seconds"
xcrun devicectl device copy from --device "$device" --timeout 20 \
    --domain-type appDataContainer --domain-identifier "$bundle" \
    --source "Documents/$(tr a-z A-Z <<<"${place:0:1}")${place:1}-$run.json" --destination "$path"
python3 Tools/Performance/analyze.py "$path"
