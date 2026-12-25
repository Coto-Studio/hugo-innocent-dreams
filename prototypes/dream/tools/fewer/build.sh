#!/bin/bash
set -euo pipefail
here="$(realpath "$(dirname "$0")")"
painted="$(realpath "$1")"
target="$2"
work="$(mktemp -d)"
mkdir -p "$work/data" "$work/shots" "$work/out" "$work/room/data" "$work/room/shots"
cp "$here"/*.py "$here/engine.c" "$here/../core.py" "$work/"
cp "$here"/room/*.py "$work/room/"
cp "${3:-$here/../../strokes.js}" "$work/data/proto.js"
export NUMBA_CACHE_DIR="$work/cache"
py() { uv run -q --no-project --python 3.12 --with numpy,opencv-python-headless,numba,scipy,zopfli python "$@"; }

for step in behind chair; do
  py "$work/$step.py" "$painted" "$work"
done
for step in design texture compose paint; do
  py "$work/room/$step.py" "$work" "$painted"
done
py "$work/art.py" "$work" "$painted"

fit() { THREADS="$1" py "$work/run.py" "$work" "$2" "$2" "$3"; }
slow='"cycles":5,"steps":12,"frac":0.08,"settle":60,"final":700'
pids=()
fit 7 room "{\"to\":${ROOM:-42000},\"art\":1.0,$slow}" & pids+=("$!")
fit 4 man "{\"to\":${MAN:-18000},\"art\":1.0,\"even\":0.75,\"face\":1.6,$slow}" & pids+=("$!")
fit 1 ghost "{\"to\":${GHOST:-4000},$slow}" & pids+=("$!")
fit 1 shadow "{\"to\":${SHADOW:-1000},\"wide\":1.2,\"resize\":0,\"cycles\":0,\"steps\":12,\"final\":400,\"share\":1}" & pids+=("$!")
for pid in "${pids[@]}"; do
  wait "$pid"
done
py "$work/calm.py" "$work"
py "$work/write.py" "$work" "$target"
echo "Working files: $work"
