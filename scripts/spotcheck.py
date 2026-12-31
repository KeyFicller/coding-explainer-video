"""Extract 6 real timestamped frames from a final muxed MP4 into qa-encoded.jpg."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

FFMPEG = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python spotcheck.py <output.mp4> [timeline.json]")
        sys.exit(1)
    mp4 = Path(sys.argv[1])
    tl_path = Path(sys.argv[2]) if len(sys.argv) >= 3 else Path("timeline.json")
    tl = json.loads(tl_path.read_text(encoding="utf-8"))
    total_dur = sum(float(s["duration"]) for s in tl["scenes"])
    scenes = tl["scenes"]

    # Pick 6 evenly spaced scene midpoints (or exact fractions if fewer than 6 scenes)
    if len(scenes) >= 6:
        idxs = [round(i * (len(scenes) - 1) / 5) for i in range(6)]
        stamps = [float(scenes[i]["start"]) + float(scenes[i]["duration"]) * 0.5 for i in idxs]
    else:
        stamps = [total_dur * (i + 0.5) / 6 for i in range(6)]

    sheet = Image.new("RGB", (3 * 480, 2 * 270), (9, 12, 18))
    tmp_png = Path("_spot_tmp.png")
    for i, ts in enumerate(stamps):
        subprocess.run(
            [FFMPEG, "-y", "-v", "error", "-ss", f"{ts:.3f}", "-i", str(mp4),
             "-frames:v", "1", str(tmp_png)],
            check=True,
        )
        im = Image.open(tmp_png).convert("RGB").resize((480, 270), Image.Resampling.LANCZOS)
        sheet.paste(im, ((i % 3) * 480, (i // 3) * 270))
    if tmp_png.exists():
        tmp_png.unlink()

    out = Path("qa-encoded.jpg")
    sheet.save(out, quality=92)
    print(f"Saved {out} from {mp4} ({len(stamps)} stamps)")


if __name__ == "__main__":
    main()
