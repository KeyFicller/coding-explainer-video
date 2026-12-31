from __future__ import annotations

import json
import shutil
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from PIL import Image

from visuals import render_frame
from z3b_engine import H, W

HERE = Path(__file__).resolve().parent
FFMPEG = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
FPS = 60


def write_chapters(tl: dict, title: str = "Coding Explainer Video") -> None:
    lines = [";FFMETADATA1", f"title={title}"]
    for s in tl["scenes"]:
        st = int(round(s["start"] * 1000))
        et = int(round((s["start"] + s["duration"]) * 1000))
        lines.extend([
            "[CHAPTER]",
            "TIMEBASE=1/1000",
            f"START={st}",
            f"END={et}",
            f"title={s['title']}",
        ])
    (HERE / "chapters.ffmeta").write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_montage(tl: dict, title: str = "Coding Explainer Video") -> None:
    write_chapters(tl, title)
    scenes = tl["scenes"]
    cols = min(3, max(1, len(scenes)))
    rows = (len(scenes) + cols - 1) // cols
    tw, th = 480, 270
    sheet = Image.new("RGB", (cols * tw, rows * th), (9, 12, 18))
    for i, s in enumerate(scenes):
        ci = min(len(s["cues"]) - 1, 2)
        ts = (s["cues"][ci]["at"] + s["cues"][ci]["until"]) * 0.5
        im = render_frame(s, ts)
        sheet.paste(im.resize((tw, th), Image.Resampling.LANCZOS), ((i % cols) * tw, (i // cols) * th))
    sheet.save(HERE / "qa-montage.jpg", quality=92)

    picks: list[tuple[int, int]] = []
    for si, s in enumerate(scenes[:6]):
        ci = 0 if si == 0 else min(len(s["cues"]) - 1, 1 + (si % 4))
        picks.append((si, ci))
    while len(picks) < 6 and scenes:
        picks.append((0, min(len(scenes[0]["cues"]) - 1, len(picks))))
    kf = Image.new("RGB", (2 * 720, 3 * 405), (9, 12, 18))
    for j, (si, ci) in enumerate(picks[:6]):
        s = scenes[si]
        ci = min(ci, len(s["cues"]) - 1)
        ts = (s["cues"][ci]["at"] + s["cues"][ci]["until"]) * 0.5
        im = render_frame(s, ts).resize((720, 405), Image.Resampling.LANCZOS)
        kf.paste(im, ((j % 2) * 720, (j // 2) * 405))
    kf.save(HERE / "qa-keyframes.jpg", quality=92)
    print(f"Saved {HERE / 'qa-montage.jpg'} and {HERE / 'qa-keyframes.jpg'}")


def _encode_scene(scene: dict) -> tuple[int, str, int]:
    out = HERE / "segments" / f"{scene['index']:02d}.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    n_frames = int(scene["frames"])

    cmd = [
        FFMPEG, "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17",
        "-pix_fmt", "yuv420p", "-colorspace", "bt709",
        "-movflags", "+faststart",
        str(out),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    # Fast path: cache unchanged frames at 60fps, keyed by exact (cue_idx, progress_px)
    # so cue transitions & spotlight changes ALWAYS land on the exact 1/60s frame!
    full_motion = set(getattr(sys.modules.get("visuals"), "FULL_MOTION_KEYS", ()))
    cues = scene.get("cues", [])
    last_bytes: bytes | None = None
    last_key: tuple[int, int, int] | None = None
    for f in range(n_frames):
        t = f / FPS
        if scene["key"] in full_motion:
            proc.stdin.write(render_frame(scene, t).tobytes())
        else:
            cue_idx = 0
            sub_bucket = 0
            for ci, c in enumerate(cues):
                if t >= c["at"]:
                    cue_idx = ci
                    span = max(0.01, c["until"] - c["at"])
                    # Bucket cue progress at 10 steps/sec so active_sentence flips crisply
                    sub_bucket = int(((t - c["at"]) / span) * max(1, int(span * 10)))
            px_prog = int((t / max(0.01, scene["duration"])) * 1080)
            key = (cue_idx, sub_bucket, px_prog)
            if key != last_key or last_bytes is None:
                last_bytes = render_frame(scene, t).tobytes()
                last_key = key
            proc.stdin.write(last_bytes)
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed on scene {scene['key']} with rc={rc}")
    return scene["index"], scene["key"], n_frames


def render_all_60(tl: dict, title: str = "Coding Explainer Video") -> None:
    write_chapters(tl, title)
    scenes = tl["scenes"]
    total = sum(int(s["frames"]) for s in scenes)
    print(f"Encoding {len(scenes)} scenes ({total} frames @ {FPS}fps)...")
    with ProcessPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(_encode_scene, s) for s in scenes]
        for fut in as_completed(futs):
            idx, key, nf = fut.result()
            print(f"  done [{idx:02d}] {key:14s} ({nf} frames)", flush=True)
    print(f"All {len(scenes)} segments encoded cleanly ({total} frames).")


if __name__ == "__main__":
    tl = json.loads((HERE / "timeline.json").read_text(encoding="utf-8"))
    title = sys.argv[2] if len(sys.argv) >= 3 else "Coding Explainer Video"
    if "--montage" in sys.argv:
        build_montage(tl, title)
    elif "--render60" in sys.argv:
        render_all_60(tl, title)
    else:
        print("Usage: render_all.py --montage|--render60 [title]")
