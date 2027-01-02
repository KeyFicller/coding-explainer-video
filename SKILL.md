---
name: coding-explainer-video
description: Produce crisp 60 fps zero-jitter educational technical videos combining 3Blue1Brown-style mechanism visualizations, Zachary Huang-inspired spotlighting and flow, Comic Sans MS Bold English typography, verified code walkthroughs or comparisons, word-aligned edge-tts narration, interactive pause beats, chapter bookmarks, and pre/post-encode FFmpeg verification. Use when making coding, architecture, systems, GPU/graphics, source-code, book-reading, or algorithm explainer videos.
---

# Coding Explainer Video (General-Purpose · 60 fps · Zero-Jitter)

A reusable toolkit for turning **any technical topic** — open-source repos, tech stacks, systems internals, GPU/graphics pipelines, classic technical books, language comparisons, or algorithms — into sharp `1920×1080` **`60 fps`** H.264 + AAC (`-16 LUFS`) explainer videos built for **understanding and visualizing**.

## Pedagogy & Tone (Understanding & Visualizing)

Video polish serves comprehension — the script itself must derive the idea cleanly:

1. **Smart-Engineer Audience, No Baby Talk**: Write for a capable practitioner. Explain directly using real code, bytes, bits, memory layouts, control flow, and measurements — avoid contrived or childish everyday analogies that obscure the actual mechanism.
2. **Derive, Don't Dump**: Follow a strict causal chain across scenes: **Observed problem / anomaly → naive approach & its concrete cost → underlying constraint / mechanism → clean fix or abstraction → measured verification & trade-offs**. Each beat should answer the question raised by the previous beat.
3. **Earned Terminology**: Never introduce un-derived jargon in batches. Show the concrete behavior on screen first, then attach the formal term once its role is already visible.
4. **Comprehension-Time Budgeting & Variable Cues (No Fixed Mold)**: Never default to a cookie-cutter `6 scenes × 2 cues` layout or target a preset runtime. First list the minimum causal steps needed without skipping any link, then let scene and cue counts fall out naturally:
   - Budget by **viewer comprehension time**, not narration reading speed: give each genuinely new mechanism `~45–90 s` and keep every newly spotlighted code snippet on screen for at least `~15–25 s` so viewers can actually read it.
   - Vary cue counts per scene: crisp framing openers or transitions may take `1` cue (`~15–20 s`), while core walkthroughs or multi-column comparisons expand to `3–5` cues (`~45–90 s`).
   - Resulting runtime follows complexity naturally (single rule `~2–3 min`, self-contained mechanism `~4–6 min`, multi-stage comparison or deep dive `~6–12+ min` or split into parts). Focus each episode on **1–2 core mechanisms**.
5. **Restrained, Exact Voice**: Use calm, matter-of-fact narration. Avoid hype phrasing and unnecessary exclamation marks; let empirical results and clear visuals carry the impact.
6. **Animate Mechanisms, Not Slides**: Use `FULL_MOTION_KEYS` when a concept involves real progression (state transitions, pointers, bus/data movement, iterative loops, shrinking/growing ranges) so viewers watch the mechanism unfold at `60 fps`.

## Core Design Principles

1. **Visual Intuition First (3Blue1Brown)**: Every concept gets a live mechanism visual (architecture graph, dual peeling planes, 1D buffer/strip, 2D matrix/grid, concurrency swimlane, or terminal trace) — never fill the screen with repeating text summary cards.
2. **Focus Flow & Restraint (Zachary Huang)**: Obsidian background (`#090C12`), restrained semantic palette (`CYAN #58C4DD` = data/types, `GOLD #F4C95D` = cursor/control, `CORAL #FC6255` = error/block/cancel, `MINT #65DBBB` = ok/verified, `PURPLE #C792EA` = keywords), strong spotlight dimming for inactive lines/nodes, glowing outer focus frames, and Bézier signal arcs linking code tokens directly to diagram nodes.
3. **Code Grounded & Zero-Drift Lines**: All code shown on screen is **compiled and run locally first**; displayed stdout/metrics are captured verbatim. Use `@mark:name` anchors in code panels and write narration strictly *after* finalizing displayed lines so line highlights and spoken references never drift.
4. **Zero Text Jitter**: Lock the reading camera to `Camera(720, 385, 1.0)` and pixel-snap coordinates with `round()`. Never scale fonts frame-by-frame during reading beats.
5. **Typography**: **All English / ASCII text uses `Comic Sans MS Bold`** (`Comic Sans MS Bold.ttf`); CJK uses `PingFang.ttc`, baseline-aligned (`anchor="ls"`) run-by-run to avoid tofu blocks.
   - *Linux fallback*: `DejaVuSansMono-Bold.ttf` + `NotoSansCJK-Bold.ttc`.
   - *Windows fallback*: `comicbd.ttf` + `msyhbd.ttc`.
6. **Calm, Unhurried Pacing**: State context/question before the trick, leave breathing room between cues (`0.75s`) and sections (`2.10s`), spotlight one column at a time when comparing code, and let complex divergences expand naturally (never rush or repeat basics covered earlier).

## Locked Output Specs

| Setting | Value |
| --- | --- |
| Resolution | `1920×1080` (`CEV_RES=1080p` default, `1440p` 2K, or `810p`) |
| Audio | `edge-tts` (`zh-CN-YunyangNeural`, `RATE="-4%"`, `PITCH="-1Hz"`), `WordBoundary` alignment (`make_voice.py`) |
| Mux | `loudnorm=I=-16:LRA=8:TP=-2`, AAC `48 kHz` `144 kbps`, `-movflags +faststart`, embedded chapter bookmarks |

## Environment

```bash
python3 -m venv /tmp/venv-video
/tmp/venv-video/bin/pip install -q -i https://pypi.org/simple pillow edge-tts numpy
```

Requires `/opt/homebrew/bin/ffmpeg` and `/opt/homebrew/bin/ffprobe`.

## Bundled Toolkit (`scripts/`)

Copy into a fresh episode directory (e.g. `/tmp/<episode>/`), then customize `script.txt` and `visuals.py`:

| Script | Role |
| --- | --- |
| `scripts/z3b_engine.py` | Rendering core: `Canvas3B`, `Comic Sans MS Bold` + `PingFang` mixed typography, per-language syntax highlighting (`cpp`/CUDA, `py`, `ts`, `glsl` with preprocessor, declared-type, call-site colors & content-sniff fallback), `@mark:` anchor parser, auto-fitting spotlighted `code_panel` (returns screen-space token anchors), `signal_arc_world`/`screen`, `pill`, `chrome` HUD, balanced subtitle wrapper |
| `scripts/layout_primitives.py` | Domain-agnostic visual blocks: `draw_intro_card`, `draw_hero_frame`, `draw_node_flow`, `draw_cell_strip`, `draw_grid`, `draw_swimlanes`, `draw_columns` (1–3 columns, any languages), `draw_terminal` |
| `scripts/template_visuals.py` | Minimal starter `visuals.py` showing how to compose the primitives (copy to `visuals.py`) |
| `scripts/make_voice.py` | Cue-by-cue `edge-tts` synthesis with retries (`sem=2`), spoken-only `PRONUNCIATIONS` map, `WordBoundary` timestamps, optional `~` thinking pauses (`5.6s` quiz / `4.0s` reflection), exact `60 fps` PCM alignment (`400` samples/frame @ `24 kHz`) |
| `scripts/render_all.py` | Generates `qa-montage.jpg`, `qa-keyframes.jpg`, `chapters.ffmeta`, and parallel H.264 segment encoding (`--montage` \| `--render60 [title]`) |
| `scripts/mux.sh [output.mp4]` | Concatenates segments (`video_track_timescale 60000`), loudnorms audio, embeds chapter metadata, prints `ffprobe` summary |
| `scripts/verify_frames.py` | Automated pre-encode QA: validates cue bounds, flags stray `**` / short `^` split debris, checks native `(W, H)` render & `hdr=0 sub=0` zero-jitter |
| `scripts/spotcheck.py <out.mp4>` | Post-mux audit: extracts 6 real timestamped frames from the final encoded MP4 into `qa-encoded.jpg` |
| `scripts/build.sh <title> [out.mp4] [--qa-only]` | One-command pipeline runner: voice → `verify_frames.py` → montage → 60 fps encode → mux → `spotcheck.py` → full `-xerror` decode |

## Supported Video Formats & Composable Archetypes

Match the structure to the subject (don't lock into one rigid layout):
- **Open-source codebase walkthrough**: Follow Git commit order or a real request lifecycle across modules.
- **Tech-stack practical guide**: One chapter per core layer + one integrated end-to-end capstone episode.
- **Technical book reading**: Align to original chapters/`§` sections around one runnable thread.
- **Algorithm / language comparison**: Problem/context card → mechanism animation → side-by-side veteran implementations spotlighted one column at a time.

Scene-level building blocks (mix freely):
1. **Context / Question Card** (`draw_intro_card`) — state goal, bug, constraint, or input→output before the trick.
2. **System / Architecture Map** (`draw_node_flow`) — connect components with dimming and pulsing Bézier arcs.
3. **Mechanism Visual + Code** (`draw_cell_strip`, `draw_grid`, `draw_swimlanes`, or custom `Canvas3B` + `draw_columns`) — fire `signal_arc_screen()` from token anchors into diagram nodes.
4. **1–3 Column Comparison** (`draw_columns`) — works for any pair/trio (C++/Py/TS, GLSL/CUDA, before/after, sync/async). Use `focus_idx` to spotlight one column at a time.
5. **Interactive Pause Beats (`~` in `script.txt`)** — optional quiz or reflection pause (`5.6s` / `4.0s`) with a visual countdown bar before revealing the answer.
6. **Verified Output / Recap** (`draw_terminal`) — real captured stdout/errors linked back to upstream code.

## Narration & Word-Level Sync (`script.txt`)

Format: `scene_key|Display Title|Corner Tag|Narration`
- `^` splits cues (stages `k = 0, 1, 2, ...` inside a scene).
- `~` inserts a thinking pause (`5.6s` if `"quiz"` in key, else `4.0s`).
- For sub-cue line jumps, inspect `words` offsets inside `timeline.json` (`word["at"] - cue["at"]`) so highlights jump on the exact millisecond a line or identifier is spoken.
- Put episode-specific spoken overrides in an optional `./pronunciations.json` (`{"term": "spoken"}`) in your working folder — keep `scripts/make_voice.py` generic with only universal acronyms. Configure voice/pace/proxy via `CEV_VOICE`, `CEV_RATE`, `CEV_PITCH`, `CEV_FPS`, and `CEV_PROXY` (falls back to `HTTPS_PROXY`/`HTTP_PROXY`).

## Production & Verification Workflow

```text
- [ ] Step 1: Read source / gather facts; write & execute local verification code
- [ ] Step 2: Copy scripts/ into /tmp/<episode>/ (rename template_visuals.py -> visuals.py)
- [ ] Step 3: Finalize code panels (@mark: anchors) FIRST, then write script.txt & visuals.py
- [ ] Step 4: Run a quick script audit (earned terms, no contrived analogies, no `^`/`**`/backticks); add optional `./pronunciations.json`; run `build.sh --qa-only`
- [ ] Step 5: Visually inspect qa-keyframes.jpg & qa-montage.jpg + run zero-jitter diff check
- [ ] Step 6: Run render_all.py --render60, mux.sh, spotcheck.py (inspect qa-encoded.jpg), ffprobe & full decode check
```

```bash
/tmp/venv-video/bin/python make_voice.py
/tmp/venv-video/bin/python render_all.py --montage "Episode Title"
/tmp/venv-video/bin/python render_all.py --render60 "Episode Title"
zsh mux.sh episode.mp4
/tmp/venv-video/bin/python spotcheck.py episode.mp4 timeline.json
/opt/homebrew/bin/ffmpeg -v error -xerror -i episode.mp4 -map 0:v:0 -map 0:a:0 -f null -
```

### Mandatory Pre-Encode & Post-Encode QA
1. **Inspect `qa-keyframes.jpg` & `qa-montage.jpg`** before encoding: verify cue counts match visual beats, spoken line/column matches highlight, zero overlaps, zero clipped code, zero stray markdown `**`.
2. **Verify zero static-text jitter** between consecutive `60 fps` frames:

```bash
/tmp/venv-video/bin/python -c '
import json, sys, numpy as np
sys.path.insert(0, ".")
from visuals import render_frame
tl = json.loads(open("timeline.json").read())
for s in tl["scenes"]:
    a, b = np.asarray(render_frame(s, 5.0)), np.asarray(render_frame(s, 5.0 + 1/60))
    hdr = int(np.abs(a[10:80, 40:900].astype(int) - b[10:80, 40:900].astype(int)).max())
    sub = int(np.abs(a[730:800, 100:1340].astype(int) - b[730:800, 100:1340].astype(int)).max())
    print(s["key"], f"hdr={hdr} sub={sub}")
'
```
Expect `hdr=0 sub=0`.
3. **Inspect `qa-encoded.jpg`** from `spotcheck.py` after muxing, confirm `ffprobe` shows the target resolution (default `1920×1080`), `60/1`, matching A/V durations and chapters, and confirm full `-v error -xerror` decode returns `0` errors.

## Critical Pitfalls to Avoid
- **Never put literal `^` in `script.txt` narration** (or inside `pronunciations.json` keys that won't fire before cue splitting): `^` splits cues! Write prose or superscript `²`.
- **Never leave markdown `**` or literal backticks** in `script.txt` or canvas titles/notes (they render literally).
- **Avoid missing-glyph symbols** (e.g. `✓`) — prefer ASCII labels like `OK:` or visually verify every symbol in `qa-montage.jpg`.
- **Never pass `\n` to `draw_mixed()`** — split multi-line strings explicitly.
- **Avoid frame-by-frame font zooming** over text — causes FreeType shimmer. Keep text pixel-locked; animate highlights, pulses, arcs, pointers, and playheads.
- **Right-to-left Bézier arcs (`dx < 0`)**: negative `bend` curves downward underneath nodes.
- **Continuous-motion scenes**: list their keys in `FULL_MOTION_KEYS` in `visuals.py` so `render_all.py` renders every 60 fps frame without progress-pixel caching.
- **Sub-cue `verify_frames.py` note**: `hdr=0` is mandatory; a single `sub!=0` warning at midpoint can simply be a sentence boundary switch — verify the adjacent frames visually.
- **macOS `/tmp` cleanup**: rebuild `/tmp/venv-video` if `PIL` or `edge_tts` goes missing.
