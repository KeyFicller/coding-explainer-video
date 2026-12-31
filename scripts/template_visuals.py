"""Minimal domain-agnostic starter visuals.py demonstrating all 4 archetypes.

Copy this file alongside z3b_engine.py, layout_primitives.py, make_voice.py,
render_all.py, and mux.sh into a fresh episode directory (e.g. /tmp/my-video/).
"""
from __future__ import annotations

from typing import Callable

from PIL import Image

from layout_primitives import (
    draw_cell_strip,
    draw_columns,
    draw_intro_card,
    draw_node_flow,
    draw_swimlanes,
    draw_terminal,
)
from z3b_engine import (
    CYAN,
    GOLD,
    MINT,
    PURPLE,
    CORAL,
    Camera,
    Canvas3B,
    active_sentence,
    clamp01,
    parse_code_with_marks,
)

SERIES = "Technical Explainer Series"
TOTAL_CHAPTERS = 4

# Optional: scenes listed here disable static-frame caching for continuous 60fps glides.
FULL_MOTION_KEYS: set[str] = {"timeline_demo"}

CODE_A, MARKS_A = parse_code_with_marks([
    "int sum(const vector<int>& a) {",
    "  int acc = 0;               // @mark:init",
    "  for (int x : a) acc += x;  // @mark:loop",
    "  return acc;",
    "}",
])
CODE_B, MARKS_B = parse_code_with_marks([
    "def total(a: list[int]) -> int:",
    "  return sum(a)              # @mark:loop",
])


def _cue_state(scene: dict, t: float) -> tuple[str, int, float]:
    cues = scene["cues"]
    k = max((i for i, c in enumerate(cues) if t >= c["at"]), default=0)
    cur = cues[k]
    frac = clamp01((t - cur["at"]) / max(0.01, cur["until"] - cur["at"]))
    return active_sentence(cur["text"], frac), k, clamp01(t / max(0.01, scene["duration"]))


def scene_overview(scene: dict, t: float) -> Image.Image:
    sub, k, prog = _cue_state(scene, t)
    c = Canvas3B(Camera())
    if k == 0:
        draw_intro_card(
            c, "Overview", scene["title"],
            ["Input: source code or system mechanism", "Output: 60 fps zero-jitter visual + verified code"],
            right_tag="60 fps",
        )
    else:
        draw_node_flow(c, [
            ("Concept", "Why it matters", CYAN),
            ("Model", "Visual intuition", GOLD),
            ("Code", "Verified source", PURPLE),
            ("Output", "Real stdout", MINT),
        ], active_idx=(k - 1) % 4)
    draw_columns(c, [
        ("C++20", CODE_A, PURPLE, "native"),
        ("Python 3", CODE_B, CYAN, "stdlib"),
    ], focus_idx=(None if k == 0 else (k - 1) % 2))
    return c.chrome(SERIES, 0, TOTAL_CHAPTERS, scene["title"], scene["tag"], sub, prog)


def scene_strip(scene: dict, t: float) -> Image.Image:
    sub, k, prog = _cue_state(scene, t)
    c = Canvas3B(Camera())
    draw_cell_strip(
        c, ["A", "B", "C", "D", "E", "F"],
        pointers_top={1.0: ("read", CYAN)},
        pointers_bot={4.0: ("write", GOLD)},
        cell_colors={1: CYAN, 4: MINT},
        status="1D buffer / array / bitmask primitive",
    )
    draw_columns(c, [
        ("C++20", CODE_A, PURPLE, "O(1) space"),
        ("Python 3", CODE_B, CYAN, "C fast-path"),
    ], active_rows_map={0: {MARKS_A["loop"]}, 1: {MARKS_B["loop"]}})
    return c.chrome(SERIES, 1, TOTAL_CHAPTERS, scene["title"], scene["tag"], sub, prog)


def scene_timeline(scene: dict, t: float) -> Image.Image:
    sub, k, prog = _cue_state(scene, t)
    c = Canvas3B(Camera())
    playhead = (t * 14.0) % 60.0
    draw_swimlanes(
        c, [
            ("Task A", 0, 30, MINT, "OK"),
            ("Task B", 0, 6, CORAL, "400"),
            ("Task C", 6, 44, GOLD, "timeout"),
        ],
        t_max=60.0, playhead=playhead, cut_at=44.0, cut_label="cancel",
        status="Concurrency / pipeline swimlane primitive",
    )
    draw_terminal(c, "run_demo", [
        ("ERR Task B -> 400", CORAL),
        ("OK  Task A -> 30ms", MINT),
        ("ERR Task C -> cancelled @ 44ms", GOLD),
    ], y=360, h=300, active_idx=k % 3)
    return c.chrome(SERIES, 2, TOTAL_CHAPTERS, scene["title"], scene["tag"], sub, prog)


SCENES: dict[str, Callable[[dict, float], Image.Image]] = {
    "overview": scene_overview,
    "strip": scene_strip,
    "timeline_demo": scene_timeline,
}


def render_frame(scene: dict, t: float) -> Image.Image:
    return SCENES[scene["key"]](scene, t)
