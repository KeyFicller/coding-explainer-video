<div align="center">

<img src="assets/hero_banner.png" alt="coding-explainer-video hero banner" width="100%"/>

<br/>

[![1080p60](https://img.shields.io/badge/output-1920%C3%971080%20%40%2060fps-58C4DD?style=for-the-badge&logo=youtube&logoColor=white)](assets/demo.gif)
[![Zero Jitter](https://img.shields.io/badge/jitter-hdr%3D0%20verified-65DBBB?style=for-the-badge)](scripts/verify_frames.py)
[![Audio](https://img.shields.io/badge/audio-edge--tts%20v2%20%C2%B7%20--16%20LUFS-C792EA?style=for-the-badge)](scripts/make_voice.py)
[![License](https://img.shields.io/badge/license-MIT-F4C95D?style=for-the-badge)](LICENSE)

<br/>

**An Agent Skill that compiles real code, captures real outputs, and renders `1080p60` zero-jitter explainer films built for understanding.**

[Showcase](#-showcase) · [Pipeline](#-how-it-works) · [Quick Start](#-quick-start) · [Toolkit](#-toolkit)

</div>

---

<p align="center">
  <img src="assets/demo.gif" alt="Live 60fps mechanism reel: barycentric interpolation, clip-to-NDC depth curve, and cross-thread signal swimlane" width="100%"/>
  <br/>
  <sub>Live reel from real episodes: <b>barycentric coordinates + GPU warp proof</b> · <b>Clip → NDC depth curve</b> · <b>cross-thread <code>QMetaCallEvent</code> swimlane</b></sub>
</p>

---

## ✨ What Makes It Different

| Principle | What Happens Under the Hood |
| --- | --- |
| **Grounded in real execution** | Compiles and runs your C++, Python, TypeScript, Qt, or OpenGL code first — every stdout line, memory offset, benchmark, and framebuffer render is verbatim. |
| **Zero-jitter `60 fps` engine** | Pixel-snapped `Camera(720, 385, 1.0)` locks text during reading beats (`hdr=0 sub=0` verified); `FULL_MOTION_KEYS` animate mechanisms smoothly at native `60 fps`. |
| **Focus & visual variety** | Obsidian `#090C12` canvas, per-language syntax highlighting (`C++/CUDA`, `Python`, `TS`, `GLSL`), `@mark:` spotlight dimming, and Bézier signal arcs linking code tokens directly to live diagrams. |
| **Comprehension-time pacing** | Budgets `~45–90s` per new mechanism with variable cue counts, `WordBoundary` timestamp alignment, optional thinking pauses (`~`), and embedded chapter bookmarks. |

---

## 🎬 Showcase

Every frame below is rendered directly at `1920×1080` from real compiled programs on Apple M4 — zero mockups, zero slide templates.

<table>
  <tr>
    <td width="50%">
      <img src="assets/showcase_gl_pipeline.png" alt="OpenGL 4.1 rendering pipeline with four live GPU renders"/>
      <p align="center"><sub><b>Pipeline + Live Renders</b> · OpenGL 4.1 stages with real framebuffer outputs</sub></p>
    </td>
    <td width="50%">
      <img src="assets/showcase_gl_barycentric.png" alt="Real-time barycentric interpolation and affine vs perspective checkerboard"/>
      <p align="center"><sub><b>Live Math + GPU Proof</b> · Barycentric triangle beside <code>noperspective</code> vs <code>smooth</code></sub></p>
    </td>
  </tr>
  <tr>
    <td width="50%">
      <img src="assets/showcase_gl_fbo.png" alt="Two-pass FBO Sobel edge detection and gamma post-processing"/>
      <p align="center"><sub><b>Two-Pass FBO</b> · Fullscreen triangle (no VBO) · Sobel + Gamma <code>1/2.2</code></sub></p>
    </td>
    <td width="50%">
      <img src="assets/showcase_qt_moc.png" alt="Verbatim Qt moc generated source code spotlight comparison"/>
      <p align="center"><sub><b>Dual-Column Source Diff</b> · Header vs verbatim <code>moc_qt_core_demo.cpp</code></sub></p>
    </td>
  </tr>
  <tr>
    <td width="50%">
      <img src="assets/showcase_qt_swimlane.png" alt="60fps cross-thread Qt QueuedConnection swimlane"/>
      <p align="center"><sub><b>60 fps Swimlane</b> · <code>DirectConnection</code> vs <code>QueuedConnection</code> event travel</sub></p>
    </td>
    <td width="50%">
      <img src="assets/showcase_gl_gallery.png" alt="Six real Apple M4 OpenGL 4.1 framebuffer renders and debug checklist"/>
      <p align="center"><sub><b>Render Gallery &amp; Checklist</b> · Wire · Normal · Depth · Lit · Sobel · Interp</sub></p>
    </td>
  </tr>
</table>

<details>
<summary><b>More layouts (signal arcs &amp; 1D range strips)</b></summary>
<br/>
<table>
  <tr>
    <td width="50%"><img src="assets/showcase_05_signalarc.png" alt="Code line linked to live compiler output card"/><p align="center"><sub><b>Signal Arc</b> · Code token linked to compiler output (<code>magic_enum</code>)</sub></p></td>
    <td width="50%"><img src="assets/showcase_06_cellstrip.png" alt="1D scan range strip with HiDPI pointers"/><p align="center"><sub><b>Range Strip</b> · 1D memory/search cells with HiDPI pointers</sub></p></td>
  </tr>
</table>
</details>

---

## ⚙️ How It Works

```mermaid
flowchart LR
  A["Real Code & Outputs"] --> B["script.txt + @mark:"]
  B --> C["edge-tts v2 + WordBoundary"]
  C --> D["QA: hdr=0 + Montage"]
  D --> E["Parallel 1080p60 Encode"]
  E --> F["Loudnorm + Chapters + -xerror"]
```

---

## 🚀 Quick Start

```bash
# 1. Install skill dependencies
python3 -m venv /tmp/venv-video
/tmp/venv-video/bin/pip install -q -r requirements.txt
# Requires ffmpeg & ffprobe in PATH

# 2. Scaffold an episode & run QA -> final 1080p60 MP4
mkdir -p /tmp/my-episode && cp scripts/*.py scripts/*.sh /tmp/my-episode/
cd /tmp/my-episode && cp template_visuals.py visuals.py
zsh build.sh "Episode Title" out.mp4 --qa-only   # inspect qa-montage.jpg & qa-keyframes.jpg
zsh build.sh "Episode Title" out.mp4             # render, mux (-16 LUFS), spotcheck & audit
```

Configure via environment variables: `CEV_RES` (`1080p` \| `1440p` \| `810p`), `CEV_FPS` (`60`), `CEV_VOICE`, `CEV_RATE`, `CEV_PITCH`, `CEV_PROXY`. Put episode-specific pronunciation overrides in `./pronunciations.json`.

---

## 🧰 Toolkit

| Script | Responsibility |
| --- | --- |
| [`z3b_engine.py`](scripts/z3b_engine.py) | `Canvas3B`, mixed Comic Sans Bold + CJK typography, per-language syntax highlighter, `@mark:` anchors, Bézier signal arcs |
| [`layout_primitives.py`](scripts/layout_primitives.py) | `draw_intro_card`, `draw_node_flow`, `draw_cell_strip`, `draw_grid`, `draw_swimlanes`, `draw_columns`, `draw_terminal` |
| [`make_voice.py`](scripts/make_voice.py) | `edge-tts` v2 (`api.msedgeservices.com`), `WordBoundary` sync, `CEV_PROXY`, thinking pauses (`~`), exact 60 fps PCM |
| [`verify_frames.py`](scripts/verify_frames.py) | Pre-encode QA: cue checks, stray markdown detection, native resolution & `hdr=0 sub=0` jitter audit |
| [`render_all.py`](scripts/render_all.py) | Parallel H.264 segment encoder, chapter metadata, `qa-montage.jpg` & `qa-keyframes.jpg` |
| [`mux.sh`](scripts/mux.sh) · [`spotcheck.py`](scripts/spotcheck.py) · [`build.sh`](scripts/build.sh) | One-command concat, `-16 LUFS` loudnorm, chapter embedding, post-mux `qa-encoded.jpg` & `-xerror` decode |

<div align="center">
<br/>
<sub>Licensed under <a href="LICENSE">MIT</a> · Read <a href="SKILL.md">SKILL.md</a> for the complete pedagogy &amp; agent workflow.</sub>
</div>
