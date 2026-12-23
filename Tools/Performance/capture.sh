#!/bin/bash
# Run the installed measurement build, then collect only its timing report.
set -euo pipefail
cd "$(dirname "$0")/../.."
device="${1:?Specify the physical iPhone identifier}"
run="${2:-native}"
case "$run" in
  native|60|150|200|warm|paced) ;;
  *) echo "Use native, 60, 150, 200, warm or paced" >&2; exit 2 ;;
esac
bundle=com.subside.nematomorpha
mkdir -p work/perf
path="work/perf/$run-$(date +%Y%m%d-%H%M%S).json"
xcrun devicectl device process launch --device "$device" --timeout 25 --terminate-existing \
    "$bundle" -- "--kitchen-benchmark-$run"
sleep 55
xcrun devicectl device copy from --device "$device" --timeout 20 \
    --domain-type appDataContainer --domain-identifier "$bundle" \
    --source "Documents/Kitchen-$run.json" --destination "$path"
python3 Tools/Performance/analyze.py "$path"
