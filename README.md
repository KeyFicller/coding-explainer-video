<div align="center">

# `coding-explainer-video`

**Understanding & Visualizing — an Agent Skill that turns code, architectures, and technical ideas into `60 fps` zero-jitter explainer videos.**

[![60 fps](https://img.shields.io/badge/60_fps-1920×1080_1080p-58C4DD?style=flat-square)](assets/demo.gif)
[![Comic Sans](https://img.shields.io/badge/font-Comic_Sans_MS_Bold-65DBBB?style=flat-square)](scripts/z3b_engine.py)
[![Audio](https://img.shields.io/badge/edge--tts--16_LUFS-C792EA?style=flat-square)](scripts/make_voice.py)
[![MIT](https://img.shields.io/badge/license-MIT-F4C95D?style=flat-square)](LICENSE)

<img src="assets/demo.gif" alt="coding-explainer-video demo" width="100%"/>

</div>

## What It Does

Give your AI agent a codebase, concept, book chapter, or comparison — it writes & runs real code first, synthesizes calm narration, renders native `1920×1080` (or `CEV_RES=1440p`) **`60 fps`** visuals with **zero text jitter** (`diff = 0`), muxes chapters + `-16 LUFS` audio, and verifies the final MP4.

- **3Blue1Brown-style intuition** — live mechanism visuals instead of repeating text slides
- **Zachary Huang-inspired focus** — obsidian canvas, spotlight dimming, glowing Bézier signal arcs
- **Multiple layouts** — full-canvas architecture maps, split code/diagram views, terminal traces, 1–3 column comparisons, 1D/2D grids, concurrency swimlanes
- **Verified code & sync** — `@mark:` line anchors, real stdout capture, `WordBoundary` timing, pre- & post-encode visual QA
- **Zero-hardcode & HiDPI** — per-language syntax highlighting (`C++/CUDA`, `Python`, `TS`, `GLSL`), per-episode `pronunciations.json`, env knobs (`CEV_RES`, `CEV_VOICE`, `CEV_RATE`, `CEV_PITCH`, `CEV_FPS`), cross-platform fonts, `cam.to_screen` HiDPI primitives
- **Derive, don't dump** — problem → naive approach & cost → mechanism → verified trade-offs, with no filler analogies

## Demos

<table>
  <tr>
    <td width="50%"><img src="assets/showcase_01_fullcanvas.png" alt="Full-canvas architecture flow"/><p align="center"><sub><b>Full-Canvas Map</b> · Architecture &amp; signal flow</sub></p></td>
    <td width="50%"><img src="assets/showcase_02_leftright.png" alt="Split code and peeling planes"/><p align="center"><sub><b>Split View</b> · Code + peeling dual planes</sub></p></td>
  </tr>
  <tr>
    <td width="50%"><img src="assets/showcase_03_terminal.png" alt="Terminal trace to causal gates"/><p align="center"><sub><b>Trace View</b> · Real stdout linked to gates</sub></p></td>
    <td width="50%"><img src="assets/showcase_04_3col.png" alt="Matrix transform and 3-column spotlight"/><p align="center"><sub><b>Comparison</b> · 2D grid + 3-language spotlight</sub></p></td>
  </tr>
  <tr>
    <td width="50%"><img src="assets/showcase_05_signalarc.png" alt="Code line linked to live compiler output card"/><p align="center"><sub><b>Signal Arc</b> · Code line linked to compiler output (<code>magic_enum</code>)</sub></p></td>
    <td width="50%"><img src="assets/showcase_06_cellstrip.png" alt="1D scan range strip with HiDPI pointers"/><p align="center"><sub><b>Range Strip</b> · 1D cells + HiDPI pointers (<code>magic_enum</code>)</sub></p></td>
  </tr>
</table>

## Quick Start

Requires Python `3.10+` and `ffmpeg` / `ffprobe` (`brew install ffmpeg`).

```bash
python3 -m venv /tmp/venv-video
/tmp/venv-video/bin/pip install -r requirements.txt

mkdir -p /tmp/my-video && cp scripts/* /tmp/my-video/
mv /tmp/my-video/template_visuals.py /tmp/my-video/visuals.py
# Edit script.txt, visuals.py (optional pronunciations.json), then:
zsh build.sh "My Video" out.mp4 --qa-only   # check frames first
CEV_RES=1080p zsh build.sh "My Video" out.mp4
```

Drop this folder into `~/.agents/skills/` (or `~/.cursor/skills/`) to use it as an Agent Skill. Full specs, cross-platform font notes, and gotchas live in [`SKILL.md`](SKILL.md).

## License

[MIT](LICENSE)
