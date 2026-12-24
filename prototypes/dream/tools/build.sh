#!/bin/bash
set -euo pipefail
tools="$(realpath "$(dirname "$0")")"
images="$(realpath "$tools/../../../static/images")"
out="$(realpath "${1:-$tools/..}")"
work="$(mktemp -d)"
mkdir -p "$work/ref" "$work/work" "$work/photo"
export NUMBA_CACHE_DIR="$work/cache" PYTHONDONTWRITEBYTECODE=1
py() { uv run -q --no-project --python 3.12 --with numpy,opencv-python-headless,numba python "$@"; }

sips -s format jpeg -s formatOptions 92 "$images/bg1.webp" --out "$work/ref/bg1.jpg" >/dev/null
sips -s format jpeg -Z 2560 "$images/bg_old2.jpg" --out "$work/photo/photo.jpg" >/dev/null
swift "$tools/mask.swift" "$work/ref/bg1.jpg" "$work/ref"
for step in plates ghost outline scene beast; do
  py "$tools/$step.py" "$work"
done
pids=()
while read -r layer detail threads; do
  py "$tools/paint.py" "$work" "$detail" b "$layer" "$threads" &
  pids+=("$!")
done <<'LAYERS'
room .03 6
man .02 4
ghost .02 1
beast .02 1
LAYERS
for pid in "${pids[@]}"; do
  wait "$pid"
done
py "$tools/sky.py" "$work" .012 b sky 12
py "$tools/export.py" "$work" b "$out"
py "$tools/pack.py" "$out/strokes.js" "$out/strokes.bin" .15
echo "Working files: $work"
