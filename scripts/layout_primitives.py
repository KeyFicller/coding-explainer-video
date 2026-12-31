"""Reusable domain-agnostic visual primitives built on Canvas3B.

Use these building blocks for any technical explainer video:
architecture diagrams, source-code walkthroughs, concurrency timelines,
memory/array strips, 2D grids/tensors, multi-column code comparisons, and terminals.
"""
from __future__ import annotations

from typing import Sequence

from z3b_engine import (
    BORDER,
    CORAL,
    CYAN,
    GOLD,
    MINT,
    PURPLE,
    SURFACE,
    SURFACE_HI,
    TEXT_DIM,
    TEXT_HI,
    TEXT_MID,
    Canvas3B,
    measure_mixed,
    rgba,
)

DEFAULT_ACCENTS = (PURPLE, CYAN, GOLD, MINT, CORAL)


def draw_intro_card(
    c: Canvas3B,
    badge: str,
    headline: str,
    bullets: Sequence[str],
    right_tag: str = "",
    accent: str = CYAN,
) -> None:
    """Generic top hero card introducing a question, bug, constraint, or concept."""
    c.rrect(52, 98, 1336, 238, fill=SURFACE, outline=accent, alpha=0.95,
            outline_alpha=0.60, radius=16, width=1.6)
    c.pill(118, 118, badge, color=accent, size=12, center=True)
    if right_tag:
        c.pill(1224, 118, right_tag, color=GOLD, size=11.5, center=True)
    c.text(720, 174, headline, size=19, color=TEXT_HI, center=True)
    if bullets:
        c.rrect(112, 206, 1216, 102, fill="#0A0E16", outline=BORDER, radius=10, width=1.2)
        ys = [244, 286] if len(bullets) <= 2 else [234, 264, 294]
        for i, line in enumerate(bullets[:3]):
            col = MINT if i == 0 else TEXT_MID
            c.text(146, ys[i], line, size=16.0 if len(bullets) <= 2 else 14.5, color=col)


def draw_hero_frame(c: Canvas3B, status: str = "") -> None:
    """Standard obsidian hero container (y=98..336) for custom visualizations."""
    c.rrect(52, 98, 1336, 238, fill=SURFACE, outline=BORDER, alpha=0.94, radius=16, width=1.4)
    if status:
        c.text(720, 128, status, size=15.0, color=TEXT_HI, center=True)


def draw_node_flow(
    c: Canvas3B,
    nodes: Sequence[tuple[str, str, str]],
    y: float = 174,
    active_idx: int | None = None,
    pulse_prog: float = 1.0,
) -> list[dict[str, tuple[float, float]]]:
    """Horizontal architecture pipeline with spotlight dimming & glowing Bézier links.

    nodes: [(title, subtitle, accent_hex), ...]
    """
    n = len(nodes)
    if n == 0:
        return []
    gap = 46 if n <= 5 else 30
    nw = min(210, (1240 - (n - 1) * gap) / n)
    nh = 94
    total_w = n * nw + (n - 1) * gap
    x0 = (1440 - total_w) // 2
    ports: list[dict[str, tuple[float, float]]] = []
    for i, (title, sub, acc) in enumerate(nodes):
        f = 1.0 if (active_idx is None or active_idx == i) else 0.30
        ports.append(c.node(x0 + i * (nw + gap), y, nw, nh, title, sub, accent=acc, focus=f))
    for i in range(n - 1):
        hot = active_idx is None or i < active_idx or i == active_idx
        c.signal_arc_world(
            ports[i]["right"], ports[i + 1]["left"],
            color=nodes[i + 1][2] if hot else BORDER,
            progress=pulse_prog if hot else 0.0,
            bend=-12.0 if i % 2 == 0 else 12.0,
            alpha=0.92 if hot else 0.22,
            width=2.4 if hot else 1.4,
        )
    return ports


def draw_cell_strip(
    c: Canvas3B,
    cells: Sequence[str],
    y: float = 192,
    pointers_top: dict[float, tuple[str, str]] | None = None,
    pointers_bot: dict[float, tuple[str, str]] | None = None,
    cell_colors: dict[int, str] | None = None,
    show_indices: bool = True,
    status: str = "",
) -> None:
    """1D strip for arrays, strings, ring buffers, bitmasks, or memory slots."""
    draw_hero_frame(c, status)
    n = len(cells)
    if n == 0:
        return
    gap = 5 if n > 14 else 8
    cw = min(72, (1260 - (n - 1) * gap) / n)
    ch = 58
    x0 = (1440 - (n * cw + (n - 1) * gap)) // 2
    cell_colors = cell_colors or {}
    for i, val in enumerate(cells):
        cx = x0 + i * (cw + gap)
        col = cell_colors.get(i)
        fc = "#112E28" if col == MINT else ("#3A171C" if col == CORAL else ("#2F2610" if col == GOLD else SURFACE_HI))
        oc = col or BORDER
        tc = col or TEXT_HI
        c.rrect(cx, y, cw, ch, fill=fc, outline=oc, radius=7, width=2.0 if col else 1.2)
        c.text(cx + cw / 2, y + ch * 0.65, str(val), size=max(12, min(21, int(cw * 0.34))), color=tc, center=True)
        if show_indices:
            c.text(cx + cw / 2, y + ch + 18, str(i), size=10.5, color=TEXT_DIM, center=True)
    for idx_f, (lbl, col) in (pointers_top or {}).items():
        wx = x0 + idx_f * (cw + gap) + cw / 2
        p1 = c.cam.to_screen(wx, y - 4)
        p2 = c.cam.to_screen(wx - 7, y - 14)
        p3 = c.cam.to_screen(wx + 7, y - 14)
        c.odraw.polygon([p1, p2, p3], fill=rgba(col, 0.96))
        c.pill(wx, y - 48, lbl, color=col, size=11, center=True)
    for idx_f, (lbl, col) in (pointers_bot or {}).items():
        wx = x0 + idx_f * (cw + gap) + cw / 2
        by = y + ch + 12
        p1 = c.cam.to_screen(wx, by)
        p2 = c.cam.to_screen(wx - 7, by + 10)
        p3 = c.cam.to_screen(wx + 7, by + 10)
        c.odraw.polygon([p1, p2, p3], fill=rgba(col, 0.96))
        c.pill(wx, by + 15, lbl, color=col, size=11, center=True)


def draw_grid(
    c: Canvas3B,
    matrix: Sequence[Sequence[object]],
    ox: float,
    oy: float,
    title: str = "",
    cell_w: float = 54,
    cell_h: float = 40,
    gap: float = 8,
    accent: str = CYAN,
    highlight_cells: dict[tuple[int, int], str] | None = None,
) -> None:
    """2D grid for matrices, tensors, DP tables, or GPU thread blocks."""
    highlight_cells = highlight_cells or {}
    cols = len(matrix[0]) if matrix else 0
    total_w = cols * cell_w + max(0, cols - 1) * gap
    if title:
        c.text(ox + total_w / 2, oy - 14, title, size=14, color=accent, center=True)
    for r, row in enumerate(matrix):
        for ci, val in enumerate(row):
            hc = highlight_cells.get((r, ci))
            oc = hc or accent
            fc = "#3A171C" if hc == CORAL else ("#112E28" if hc == MINT else ("#2F2610" if hc == GOLD else SURFACE_HI))
            c.rrect(ox + ci * (cell_w + gap), oy + r * (cell_h + gap),
                    cell_w, cell_h, fill=fc, outline=oc, radius=6, width=1.8 if hc else 1.2)
            c.text(ox + ci * (cell_w + gap) + cell_w / 2, oy + r * (cell_h + gap) + cell_h * 0.67,
                   str(val), size=16, color=hc or TEXT_HI, center=True)


def draw_swimlanes(
    c: Canvas3B,
    lanes: Sequence[tuple[str, float, float, str, str]],
    t_max: float = 60.0,
    playhead: float | None = None,
    cut_at: float | None = None,
    cut_label: str = "",
    x0: float = 240,
    x1: float = 1320,
    y0: float = 152,
    status: str = "",
) -> None:
    """Horizontal concurrency/pipeline timeline.

    lanes: [(label, start_t, end_t, color_hex, end_badge), ...]
    """
    draw_hero_frame(c, status)
    w = x1 - x0
    to_x = lambda v: x0 + (v / max(1e-6, t_max)) * w
    lane_gap = 6 if len(lanes) >= 5 else 10
    lane_h = min(46, (166 - max(0, len(lanes) - 1) * lane_gap) / max(1, len(lanes)))
    for i, (label, s, e, col, badge) in enumerate(lanes):
        ly = y0 + i * (lane_h + lane_gap)
        lw_lbl = measure_mixed(label, 12, "mono", "cjk_med")
        c.text(x0 - lw_lbl - 18, ly + lane_h * 0.65, label, size=12.5, color=col, center=False)
        sx = to_x(s)
        ex = to_x(playhead if playhead is not None else e)
        if playhead is None or playhead > s:
            bar_end = min(ex, to_x(e))
            c.rrect(sx, ly + 4, max(8, bar_end - sx), lane_h - 8, fill=SURFACE_HI, outline=col, radius=6, width=1.6)
            if badge and (playhead is None or playhead >= e):
                c.pill(min(x1 - 70, bar_end + 10), ly + 8, badge, color=col, size=10.5)
    if cut_at is not None:
        cx = to_x(cut_at)
        bot_y = y0 + len(lanes) * (lane_h + lane_gap)
        c.line(cx, y0 - 4, cx, bot_y, color=CORAL, width=2.4)
        if cut_label:
            # Place cut label cleanly near bottom right of bar line so it never collides with hero status text
            c.pill(cx, bot_y - 26, cut_label, color=CORAL, size=10.5, center=True)
    if playhead is not None:
        px = to_x(playhead)
        c.line(px, y0 - 8, px, y0 + len(lanes) * (lane_h + 10), color=GOLD, alpha=0.72, width=1.6)


def draw_columns(
    c: Canvas3B,
    panels: Sequence[tuple[str, list[str], str, str]],
    y: float = 356,
    h: float = 332,
    focus_idx: int | None = None,
    active_rows_map: dict[int, set[int]] | None = None,
    token_hl_map: dict[int, list[tuple[int, str, str]]] | None = None,
) -> list[dict[str, tuple[float, float]]]:
    """1-, 2-, or 3-column spotlighted code panels (works for ANY languages).

    panels: [(header_title, clean_lines, accent_hex, badge_text), ...]
    Returns list of screen-space anchor dicts (for drawing Bézier signal arcs from tokens!).
    """
    n = len(panels)
    if n == 0:
        return []
    margin = 36 if n >= 3 else 52
    gap = 15 if n >= 3 else 24
    w = (1440 - 2 * margin - (n - 1) * gap) / n
    anchors_out: list[dict[str, tuple[float, float]]] = []
    for i, (title, lines, col, badge) in enumerate(panels):
        x = margin + i * (w + gap)
        is_f = (focus_idx is None) or (focus_idx == i)
        p_alpha = 1.0 if is_f else 0.42
        if focus_idx == i:
            c.rrect(x - 3, y - 3, w + 6, h + 6, fill=None, outline=col,
                    outline_alpha=0.92, radius=16, width=2.4, glow=col, glow_alpha=0.25)
        n_lines = len(lines)
        fs = 11.4 if n_lines >= 14 else (12.4 if n_lines >= 11 else (13.4 if n_lines >= 8 else 14.8))
        act = active_rows_map.get(i) if active_rows_map else set(range(n_lines))
        toks = token_hl_map.get(i) if token_hl_map else None
        anc = c.code_panel(
            x, y, w, h, title, lines,
            active_rows=act, token_highlights=toks,
            font_size=fs, panel_alpha=p_alpha,
            dim_inactive=0.28 if (active_rows_map and i in active_rows_map) else 0.90,
            accent=col, py_badge=badge,
        )
        anchors_out.append(anc)
    return anchors_out


def draw_terminal(
    c: Canvas3B,
    command: str,
    output_lines: Sequence[tuple[str, str]],
    active_idx: int | None = None,
    x: float = 80,
    y: float = 132,
    w: float = 1280,
    h: float = 200,
) -> None:
    """Sleek verified terminal stdout/log block."""
    c.rrect(x, y, w, h, fill="#0B0F17", outline=BORDER, alpha=0.96, radius=14, width=1.6)
    c.text(x + 28, y + 34, f"$ {command}", size=15.5, color=CYAN)
    c.line(x + 24, y + 52, x + w - 24, y + 52, color=BORDER, alpha=0.7, width=1.0)
    step = min(38, (h - 68) / max(1, len(output_lines)))
    for i, (txt, col) in enumerate(output_lines):
        ly = y + 84 + i * step
        hot = active_idx is None or active_idx == i
        if active_idx == i:
            c.rrect(x + 18, ly - 20, w - 36, step - 4, fill=col, outline=col,
                    alpha=0.10, outline_alpha=0.55, radius=7, width=1.2)
        c.text(x + 32, ly + 4, txt, size=14.5, color=col, alpha=1.0 if hot else 0.36)
