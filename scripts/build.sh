#!/bin/zsh
set -euo pipefail
cd "$(dirname "$0")"

TITLE="${1:-Coding Explainer Video}"
OUT_MP4="${2:-output.mp4}"
MODE="${3:-full}"

PY="/tmp/venv-video/bin/python"
if [[ ! -x "$PY" ]]; then
  PY="$(command -v python3)"
fi
FFMPEG="$(command -v ffmpeg || echo /opt/homebrew/bin/ffmpeg)"

echo "==> 1/5 Synthesizing narration & timeline..."
"$PY" make_voice.py

echo "==> 2/5 Running automated pre-encode QA (verify_frames.py)..."
"$PY" verify_frames.py

echo "==> 3/5 Building visual QA montage..."
"$PY" render_all.py --montage "$TITLE"

if [[ "$MODE" == "--qa-only" ]]; then
  echo "QA-only mode done. Inspect qa-keyframes.jpg & qa-montage.jpg, then re-run without --qa-only."
  exit 0
fi

echo "==> 4/5 Encoding 60 fps segments & muxing..."
"$PY" render_all.py --render60 "$TITLE"
zsh mux.sh "$OUT_MP4"

echo "==> 5/5 Post-mux spotcheck & full decode audit..."
"$PY" spotcheck.py "$OUT_MP4" timeline.json
"$FFMPEG" -v error -xerror -i "$OUT_MP4" -map 0:v:0 -map 0:a:0 -f null -
echo "ALL DONE: $OUT_MP4 (0 decode errors)"
