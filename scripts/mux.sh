#!/bin/zsh
set -euo pipefail
cd "$(dirname "$0")"

OUT_MP4="${1:-output.mp4}"
FFMPEG="$(command -v ffmpeg || echo /opt/homebrew/bin/ffmpeg)"
FFPROBE="$(command -v ffprobe || echo /opt/homebrew/bin/ffprobe)"

python3 - <<'PY'
import json
from pathlib import Path
tl = json.loads(Path("timeline.json").read_text(encoding="utf-8"))
lines = [f"file 'segments/{s['index']:02d}.mp4'" for s in tl["scenes"]]
Path("concat.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
PY

$FFMPEG -y -v error -f concat -safe 0 -i concat.txt -c copy -video_track_timescale 60000 video_only.mp4

$FFMPEG -y -v error \
  -i video_only.mp4 \
  -i narration.wav \
  -i chapters.ffmeta \
  -map 0:v:0 -map 1:a:0 -map_metadata 2 \
  -c:v copy -video_track_timescale 60000 \
  -af "loudnorm=I=-16:LRA=8:TP=-2" \
  -c:a aac -ar 48000 -b:a 144k \
  -movflags +faststart \
  "$OUT_MP4"

rm -f video_only.mp4 concat.txt
echo "MUX DONE: $OUT_MP4"
$FFPROBE -v error -show_format -show_streams "$OUT_MP4" | grep -E "codec_name|width|height|r_frame_rate|duration=|size=" | head -n 16
