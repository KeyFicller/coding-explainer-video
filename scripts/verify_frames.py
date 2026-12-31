"""Automated pre-encode QA: timeline sanity, script lint, render check & zero-jitter test."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from visuals import render_frame  # noqa: E402
from z3b_engine import H, W, SCALE  # noqa: E402

EXPECTED_SIZE = (W, H)


def main() -> None:
    tl_path = HERE / "timeline.json"
    if not tl_path.exists():
        print("ERROR: timeline.json not found. Run make_voice.py first.")
        sys.exit(1)

    tl = json.loads(tl_path.read_text(encoding="utf-8"))
    fps = int(tl.get("fps", 60))
    errors: list[str] = []
    warnings: list[str] = []

    for s in tl["scenes"]:
        key = s["key"]
        dur = float(s["duration"])
        cues = s.get("cues", [])
        if not cues:
            errors.append(f"[{key}] has no cues")
            continue

        # 1. Timeline bounds + lint for accidental ^ splits or ** markdown
        for c in cues:
            at, until = float(c["at"]), float(c["until"])
            txt = c["text"]
            if not (0.0 <= at < until <= dur + 0.05):
                errors.append(f"[{key}] cue {c['index']} out of bounds: {at}..{until} / {dur}")
            if "**" in txt:
                errors.append(f"[{key}] cue {c['index']} contains raw markdown '**'")
            if len(txt.strip()) < 6:
                warnings.append(f"[{key}] cue {c['index']} suspiciously short ({txt!r}) — accidental '^' split?")

        # 2. Render check at cue midpoints + zero-jitter check on non-full-motion header/subtitle
        full_motion = set(getattr(sys.modules.get("visuals"), "FULL_MOTION_KEYS", ()))
        for c in cues:
            mid = (float(c["at"]) + float(c["until"])) * 0.5
            im = render_frame(s, mid)
            if im.size != EXPECTED_SIZE:
                errors.append(f"[{key}] unexpected frame size {im.size}, expected {EXPECTED_SIZE}")

        probe_t = (float(cues[0]["at"]) + float(cues[0]["until"])) * 0.5
        sc = lambda v: int(round(v * SCALE))
        a = np.asarray(render_frame(s, probe_t))
        b = np.asarray(render_frame(s, min(dur - 1e-4, probe_t + 1.0 / fps)))
        hdr = int(np.abs(a[sc(10):sc(80), sc(40):sc(900)].astype(int) - b[sc(10):sc(80), sc(40):sc(900)].astype(int)).max())
        sub = int(np.abs(a[sc(730):sc(800), sc(100):sc(1340)].astype(int) - b[sc(730):sc(800), sc(100):sc(1340)].astype(int)).max())
        tag = " (full-motion)" if key in full_motion else ""
        print(f"  [{s['index']:02d}] {key:18s} cues={len(cues)} dur={dur:6.2f}s hdr={hdr} sub={sub}{tag}")
        if hdr != 0:
            errors.append(f"[{key}] header text jitter detected (max diff={hdr})")
        if sub != 0 and key not in full_motion:
            warnings.append(f"[{key}] subtitle changed between adjacent frames (max diff={sub})")

    for w in warnings:
        print("WARN:", w)
    if errors:
        for e in errors:
            print("FAIL:", e)
        sys.exit(1)
    print(f"PASS: {len(tl['scenes'])} scenes verified cleanly.")


if __name__ == "__main__":
    main()
