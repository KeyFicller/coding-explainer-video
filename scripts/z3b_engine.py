from __future__ import annotations

import glob
import math
import os
import re
from dataclasses import dataclass
from typing import Callable

from PIL import Image, ImageDraw, ImageFont

# Logical design canvas is always 1440×810 (16:9); output rasterizes natively at 1080p by default!
# Override via env: CEV_RES=810p | 1080p | 1440p
LW, LH = 1440, 810
_RES_PRESETS = {
    "810p":  (1440, 810),
    "1080p": (1920, 1080),
    "1440p": (2560, 1440),
}
W, H = _RES_PRESETS.get(os.environ.get("CEV_RES", "1080p").lower(), (1920, 1080))
SCALE = W / LW

# Restrained 3B1B + Zachary Huang obsidian palette
BG = "#090C12"
SURFACE = "#0F141E"
SURFACE_HI = "#161E2C"
BORDER = "#243044"
BORDER_DIM = "#161E2A"

CYAN = "#58C4DD"    # data / types / runtime structures
GOLD = "#F4C95D"    # execution cursor / focus / control flow
CORAL = "#FC6255"   # error / timeout / blocked / mismatch
MINT = "#65DBBB"    # ok / passing gate / verified
PURPLE = "#C792EA"  # keywords only
TEXT_HI = "#E6EDF3"
TEXT_MID = "#9AA8B8"
TEXT_DIM = "#4D5B6E"

def _find_first(candidates: list[str]) -> str:
    for p in candidates:
        if p and os.path.exists(p):
            return p
    return candidates[0] if candidates else ""


_MAC_PINGFANG = sorted(glob.glob("/System/Library/AssetsV2/**/PingFang.ttc", recursive=True))
FONT_MONO_PATH = _find_first([
    "/System/Library/Fonts/Supplemental/PTMono.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
    "C:/Windows/Fonts/consolab.ttf",
])
FONT_CODE_PATH = _find_first([
    "/System/Library/Fonts/Supplemental/Comic Sans MS Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
    "C:/Windows/Fonts/comicbd.ttf",
])
FONT_CJK_PATH = _find_first([
    *_MAC_PINGFANG,
    "/System/Library/Fonts/PingFang.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
    "C:/Windows/Fonts/msyhbd.ttc",
])
_IS_PINGFANG = "PingFang.ttc" in FONT_CJK_PATH

_FONT_CACHE: dict[tuple[str, int, int], ImageFont.FreeTypeFont] = {}


def get_font(kind: str, size: int) -> ImageFont.FreeTypeFont:
    size = max(8, int(round(size)))
    if kind in ("mono", "code", "ascii"):
        # ALL English/ASCII text uses Comic Sans MS Bold (arrows → ← stay in CJK font)
        path, idx = FONT_CODE_PATH, 0
    elif _IS_PINGFANG:
        if kind == "cjk_bold":
            path, idx = FONT_CJK_PATH, 11  # PingFang Semibold/Bold
        elif kind == "cjk_med":
            path, idx = FONT_CJK_PATH, 7   # PingFang Medium
        else:
            path, idx = FONT_CJK_PATH, 3   # PingFang Regular
    else:
        path, idx = FONT_CJK_PATH, 0
    key = (path, idx, size)
    if key not in _FONT_CACHE:
        _FONT_CACHE[key] = ImageFont.truetype(path, size, index=idx)
    return _FONT_CACHE[key]


def hex_rgb(c: str) -> tuple[int, int, int]:
    c = c.lstrip("#")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


def rgba(c: str, alpha: float = 1.0) -> tuple[int, int, int, int]:
    r, g, b = hex_rgb(c)
    a = max(0, min(255, int(round(alpha * 255))))
    return (r, g, b, a)


def mix_hex(c1: str, c2: str, t: float) -> str:
    t = max(0.0, min(1.0, t))
    r1, g1, b1 = hex_rgb(c1)
    r2, g2, b2 = hex_rgb(c2)
    r = int(round(r1 + (r2 - r1) * t))
    g = int(round(g1 + (g2 - g1) * t))
    b = int(round(b1 + (b2 - b1) * t))
    return f"#{r:02x}{g:02x}{b:02x}"


def ease_in_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 3 * t * t - 2 * t * t * t


def ease_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def clamp01(t: float) -> float:
    return max(0.0, min(1.0, t))


@dataclass
class Camera:
    cx: float = LW / 2
    cy: float = LH / 2
    zoom: float = SCALE
    sx_center: float = W / 2
    sy_center: float = H / 2

    def to_screen(self, wx: float, wy: float) -> tuple[float, float]:
        # Pixel-snap coordinates so text & thin lines stay razor sharp with zero sub-pixel shimmer
        return (
            round(self.sx_center + (wx - self.cx) * self.zoom),
            round(self.sy_center + (wy - self.cy) * self.zoom),
        )

    def scale(self, val: float) -> float:
        return val * self.zoom


def interp_camera(keyframes: list[tuple[float, float, float, float]], t: float) -> Camera:
    """Lock camera to rock-solid pixel-aligned native output scale so fonts NEVER wobble or jitter!"""
    return Camera()


# Symbols verified present in BOTH Comic Sans MS Bold & PingFang (arrows → ← stay in CJK font!)
_ASCII_SYMBOL_CHARS = set("·×²–—≠≤≥•−±≈∞")
# Glyphs missing from both Comic Sans MS Bold and PingFang — rewrite cleanly to prevent tofu boxes
_SAFE_GLYPH_MAP = str.maketrans({
    "↔": "<->",
    "⇒": "=>",
    "␣": "_",
})


def _sanitize_text(s: str) -> str:
    return s.translate(_SAFE_GLYPH_MAP).replace("\n", " ")


def _use_ascii_font(ch: str) -> bool:
    return ord(ch) < 128 or ch in _ASCII_SYMBOL_CHARS


def split_runs(s: str) -> list[tuple[bool, str]]:
    """Split text into (use_ascii_font, segment) runs for clean baseline-aligned mixing."""
    if not s:
        return []
    runs: list[tuple[bool, str]] = []
    cur_ascii = _use_ascii_font(s[0])
    buf = [s[0]]
    for ch in s[1:]:
        is_a = _use_ascii_font(ch)
        if is_a == cur_ascii:
            buf.append(ch)
        else:
            runs.append((cur_ascii, "".join(buf)))
            cur_ascii = is_a
            buf = [ch]
    runs.append((cur_ascii, "".join(buf)))
    return runs


def measure_mixed(s: str, size: int, ascii_kind: str = "mono", cjk_kind: str = "cjk_med") -> float:
    s = _sanitize_text(s)
    fa = get_font(ascii_kind, size)
    fc = get_font(cjk_kind, size)
    total = 0.0
    for is_a, seg in split_runs(s):
        total += (fa if is_a else fc).getlength(seg)
    return total


def draw_mixed(
    draw: ImageDraw.ImageDraw,
    x: float,
    y: float,
    s: str,
    size: int,
    fill: tuple[int, int, int, int],
    ascii_kind: str = "mono",
    cjk_kind: str = "cjk_med",
    anchor_y: str = "ls",
) -> float:
    """Draw single-line mixed ASCII + CJK text baseline-aligned. Never pass \\n."""
    s = _sanitize_text(s)
    fa = get_font(ascii_kind, size)
    fc = get_font(cjk_kind, size)
    cx = x
    for is_a, seg in split_runs(s):
        f = fa if is_a else fc
        draw.text((cx, y), seg, font=f, fill=fill, anchor=f"l{anchor_y[-1]}")
        cx += f.getlength(seg)
    return cx


def draw_mixed_centered(
    draw: ImageDraw.ImageDraw,
    cx: float,
    y: float,
    s: str,
    size: int,
    fill: tuple[int, int, int, int],
    ascii_kind: str = "mono",
    cjk_kind: str = "cjk_med",
) -> None:
    w = measure_mixed(s, size, ascii_kind, cjk_kind)
    draw_mixed(draw, cx - w / 2, y, s, size, fill, ascii_kind, cjk_kind, anchor_y="ls")


def fit_mixed_size(s: str, max_w: float, start_size: int, min_size: int = 10,
                   ascii_kind: str = "mono", cjk_kind: str = "cjk_med") -> int:
    sz = start_size
    while sz > min_size and measure_mixed(s, sz, ascii_kind, cjk_kind) > max_w:
        sz -= 1
    return sz


# --- Zero-drift code parsing & multi-language syntax coloring ---
CPP_KEYWORDS = {
    "struct", "class", "enum", "union", "namespace", "template", "typename",
    "concept", "requires", "auto", "constexpr", "consteval", "constinit",
    "const", "volatile", "mutable", "static", "inline", "extern", "register",
    "thread_local", "virtual", "override", "final", "explicit", "friend",
    "public", "private", "protected", "using", "typedef", "operator", "sizeof",
    "alignas", "alignof", "decltype", "typeid", "noexcept", "new", "delete",
    "this", "nullptr", "true", "false", "if", "else", "switch", "case",
    "default", "for", "while", "do", "break", "continue", "goto", "return",
    "try", "catch", "throw", "static_assert", "co_await", "co_yield",
    "co_return", "export", "import", "module",
    # CUDA qualifiers (commonly inside .cu / .cuh / .hpp)
    "__global__", "__device__", "__host__", "__shared__", "__constant__",
}
CPP_TYPES = {
    "void", "bool", "char", "wchar_t", "char8_t", "char16_t", "char32_t",
    "short", "int", "long", "float", "double", "signed", "unsigned",
    "size_t", "ssize_t", "ptrdiff_t", "int8_t", "int16_t", "int32_t", "int64_t",
    "uint8_t", "uint16_t", "uint32_t", "uint64_t", "uintptr_t",
    "string", "string_view", "vector", "array", "map", "unordered_map",
    "set", "unordered_set", "optional", "variant", "expected", "pair", "tuple",
    "unique_ptr", "shared_ptr", "weak_ptr", "span", "queue", "stack", "deque",
    "coroutine_handle", "suspend_always", "suspend_never", "std", "meta",
    "dim3", "cudaError_t",
}
GLSL_KEYWORDS = {
    "layout", "uniform", "varying", "attribute", "in", "out", "inout",
    "flat", "smooth", "centroid", "const", "struct", "if", "else", "for",
    "while", "do", "break", "continue", "return", "discard", "true", "false",
    "precision", "highp", "mediump", "lowp", "buffer", "shared", "coherent",
    "restrict", "readonly", "writeonly", "local_size_x", "local_size_y", "local_size_z",
}
GLSL_TYPES = {
    "void", "bool", "int", "uint", "float", "double",
    "vec2", "vec3", "vec4", "ivec2", "ivec3", "ivec4", "uvec2", "uvec3", "uvec4",
    "bvec2", "bvec3", "bvec4", "mat2", "mat3", "mat4", "sampler2D", "samplerCube",
    "image2D", "atomic_uint",
}
PY_KEYWORDS = {
    "def", "class", "return", "yield", "async", "await", "import", "from", "as",
    "if", "elif", "else", "for", "while", "break", "continue", "pass", "try",
    "except", "finally", "raise", "with", "lambda", "match", "case", "True",
    "False", "None", "and", "or", "not", "in", "is", "global", "nonlocal",
    "assert", "del", "dataclass",
}
PY_TYPES = {
    "str", "int", "float", "bool", "list", "dict", "tuple", "set", "bytes",
    "object", "Optional", "Literal", "Any", "Sequence", "Callable", "Iterable",
    "Union", "Final", "TypeVar", "Generator", "AsyncGenerator", "Coroutine",
}
TS_KEYWORDS = {
    "type", "interface", "const", "let", "var", "function", "return", "export",
    "import", "from", "async", "await", "try", "catch", "finally", "throw",
    "new", "if", "else", "for", "of", "in", "while", "do", "break", "continue",
    "switch", "case", "default", "extends", "implements", "keyof", "typeof",
    "instanceof", "readonly", "satisfies", "as", "infer", "true", "false",
    "null", "undefined", "class", "static", "public", "private", "protected",
    "abstract", "enum", "namespace", "yield", "delete",
}
TS_TYPES = {
    "void", "never", "unknown", "any",
    "string", "number", "boolean", "object", "bigint", "symbol",
    "Record", "Partial", "Readonly", "Promise", "AbortSignal", "AbortController",
    "AsyncGenerator", "ReadonlyArray", "Set", "Map", "Array", "Error",
    "Uint8Array", "Int32Array", "Float32Array", "Buffer", "BigInt",
}

_LANG_TABLE: dict[str, tuple[set[str], set[str]]] = {
    "cpp": (CPP_KEYWORDS, CPP_TYPES),
    "glsl": (GLSL_KEYWORDS, GLSL_TYPES),
    "py": (PY_KEYWORDS, PY_TYPES),
    "ts": (TS_KEYWORDS, TS_TYPES),
}

_CPP_PP_RE = re.compile(r"^\s*#\s*(?:include|define|undef|if|ifdef|ifndef|elif|else|endif|pragma|error|warning|line|version)\b")
_DECL_TYPE_PREV = {"struct", "class", "enum", "union", "interface", "type", "namespace", "typename", "concept"}
TOKEN_RE = re.compile(
    r"(//.*$|`[^`]*`|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'|#\s*[A-Za-z_][A-Za-z0-9_]*|#.*$|\b\d+(?:\.\d+)?[uUlLfF]*\b|\b[A-Za-z_][A-Za-z0-9_]*\b|\S|\s+)"
)
PY_TOKEN_RE = re.compile(
    r"(#.*$|@[A-Za-z_][A-Za-z0-9_\.]*|[fbrFBR]{0,2}\"\"\"[\s\S]*?\"\"\"|[fbrFBR]{0,2}\"(?:\\.|[^\"\\])*\"|[fbrFBR]{0,2}'(?:\\.|[^'\\])*'|\b\d+(?:\.\d+)?\b|\b[A-Za-z_][A-Za-z0-9_]*\b|\S|\s+)"
)
FN_CALL_COLOR = "#79C0FF"


def infer_lang(filename: str, lines: list[str] | None = None) -> str:
    low = filename.lower()
    m = re.search(r"\.([a-z0-9]+)(?:\b|\s|$)", low)
    ext = m.group(1) if m else ""
    if ext in ("cpp", "cc", "cxx", "hpp", "hh", "h", "cu", "cuh", "c", "ipp"):
        return "cpp"
    if ext in ("glsl", "vert", "frag", "comp", "geom", "tesc", "tese", "shader"):
        return "glsl"
    if ext in ("py", "pyi"):
        return "py"
    if ext in ("ts", "tsx", "js", "jsx", "mjs", "cjs"):
        return "ts"
    # Content-based sniff when panel title has no extension (e.g. draw_columns)
    if lines:
        blob = "\n".join(lines)
        if any(k in blob for k in ("co_await", "co_yield", "co_return", "std::", "template <", "template<", "constexpr", "noexcept", "struct ", "#include")):
            return "cpp"
        if any(k in blob for k in ("vec2", "vec3", "vec4", "mat4", "gl_Position", "gl_GlobalInvocationID", "uniform ", "layout(")):
            return "glsl"
        if re.search(r"(^|\n)\s*(def |from \w+ import |class \w+\(|@\w+)", blob):
            return "py"
        if any(k in blob for k in ("interface ", "const ", "=>", "Promise<", "readonly ", "satisfies ")):
            return "ts"
    return "cpp"


def parse_code_with_marks(raw_lines: list[str]) -> tuple[list[str], dict[str, int]]:
    """Strip trailing '  #mark:name' or '  //mark:name' and return (clean_lines, marks_0based)."""
    clean: list[str] = []
    marks: dict[str, int] = {}
    pat = re.compile(r"\s*(?://|#)\s*@mark:([A-Za-z0-9_]+)\s*$")
    for i, line in enumerate(raw_lines):
        m = pat.search(line)
        if m:
            marks[m.group(1)] = i
            clean.append(line[: m.start()])
        else:
            clean.append(line)
    return clean, marks


def tokenize_code(line: str, lang: str = "cpp") -> list[tuple[str, str]]:
    """Language-aware tokenizer returning [(token_text, hex_color), ...]."""
    eff = lang if lang in _LANG_TABLE else infer_lang("", [line])
    kws, types = _LANG_TABLE[eff]
    pat = PY_TOKEN_RE if eff == "py" else TOKEN_RE

    raw = [(m.group(0), m.end()) for m in pat.finditer(line)]
    is_pp_line = (eff in ("cpp", "glsl")) and bool(_CPP_PP_RE.match(line))
    is_include_angle = is_pp_line and bool(re.match(r"^\s*#\s*include\b", line))
    in_angle_hdr = False
    prev_sig = ""
    out: list[tuple[str, str]] = []

    for tok, end_pos in raw:
        if tok.isspace():
            out.append((tok, TEXT_HI))
            continue
        if in_angle_hdr:
            out.append((tok, GOLD))
            if tok == ">":
                in_angle_hdr = False
            continue
        if tok.startswith("//"):
            out.append((tok, "#5E7086"))
        elif tok.startswith("#"):
            if is_pp_line and re.match(r"^#\s*[A-Za-z_]", tok):
                out.append((tok, PURPLE))
            else:
                out.append((tok, "#5E7086"))
        elif eff == "py" and tok.startswith("@"):
            out.append((tok, GOLD))
        elif tok[0] in ("'", '"', "`") or (eff == "py" and re.match(r"^[fbrFBR]{1,2}[\"']", tok)):
            out.append((tok, GOLD))
        elif is_include_angle and tok == "<":
            in_angle_hdr = True
            out.append((tok, GOLD))
        elif tok[0].isdigit():
            out.append((tok, "#FF9084"))
        elif tok in kws:
            out.append((tok, PURPLE))
        elif tok in types:
            out.append((tok, CYAN))
        elif tok[0].isalpha() or tok[0] == "_":
            rest = line[end_pos:].lstrip()
            if prev_sig in _DECL_TYPE_PREV:
                out.append((tok, CYAN))
            elif rest.startswith("("):
                out.append((tok, FN_CALL_COLOR))
            else:
                out.append((tok, TEXT_HI))
        elif tok in ("=", "=>", ":", "|", "&", "<", ">", "{", "}", "(", ")", "[", "]", ",", ";", ".", "?", "!", "*", "-", "+", "/"):
            out.append((tok, "#9EB0C5"))
        else:
            out.append((tok, TEXT_HI))
        prev_sig = tok
    return out


def tokenize_ts(line: str) -> list[tuple[str, str]]:
    """Backwards-compatible alias delegating to multi-language tokenize_code()."""
    return tokenize_code(line, lang="auto")


class Canvas3B:
    """Layered RGBA canvas with 2D virtual camera + Zachary Huang spotlight & eye-leading arcs."""

    def __init__(self, cam: Camera | None = None):
        self.cam = cam or Camera()
        self.img = Image.new("RGBA", (W, H), rgba(BG, 1.0))
        self.overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        self.draw = ImageDraw.Draw(self.img)
        self.odraw = ImageDraw.Draw(self.overlay)
        self._draw_world_grid()

    def _draw_world_grid(self) -> None:
        step = 64.0
        # Visible world bounds
        wx0 = self.cam.cx - (self.cam.sx_center / self.cam.zoom) - step
        wx1 = self.cam.cx + ((W - self.cam.sx_center) / self.cam.zoom) + step
        wy0 = self.cam.cy - (self.cam.sy_center / self.cam.zoom) - step
        wy1 = self.cam.cy + ((H - self.cam.sy_center) / self.cam.zoom) + step
        gx = math.floor(wx0 / step) * step
        while gx <= wx1:
            sx, _ = self.cam.to_screen(gx, 0)
            if 0 <= sx <= W:
                self.odraw.line([(sx, 0), (sx, H)], fill=rgba("#182130", 0.32), width=1)
            gx += step
        gy = math.floor(wy0 / step) * step
        while gy <= wy1:
            _, sy = self.cam.to_screen(0, gy)
            if 0 <= sy <= H:
                self.odraw.line([(0, sy), (W, sy)], fill=rgba("#182130", 0.32), width=1)
            gy += step

    def rrect(
        self,
        wx: float, wy: float, ww: float, wh: float,
        fill: str | None = SURFACE,
        outline: str | None = BORDER,
        alpha: float = 1.0,
        outline_alpha: float = 1.0,
        radius: float = 14.0,
        width: float = 1.5,
        glow: str | None = None,
        glow_alpha: float = 0.0,
    ) -> tuple[float, float, float, float]:
        x0, y0 = self.cam.to_screen(wx, wy)
        x1, y1 = self.cam.to_screen(wx + ww, wy + wh)
        rad = max(2, int(round(self.cam.scale(radius))))
        lw = max(1, int(round(self.cam.scale(width))))
        if glow and glow_alpha > 0.01:
            pad = max(3, int(round(self.cam.scale(6))))
            for i, mul in ((2, 0.28), (1, 0.55)):
                self.odraw.rounded_rectangle(
                    [x0 - pad * i * 0.5, y0 - pad * i * 0.5, x1 + pad * i * 0.5, y1 + pad * i * 0.5],
                    radius=rad + pad * i * 0.3,
                    outline=rgba(glow, glow_alpha * mul),
                    width=max(2, int(lw * 1.8)),
                )
        fc = rgba(fill, alpha) if fill else None
        oc = rgba(outline, outline_alpha) if outline else None
        self.odraw.rounded_rectangle([x0, y0, x1, y1], radius=rad, fill=fc, outline=oc, width=lw)
        return (x0, y0, x1, y1)

    def line(
        self,
        wx0: float, wy0: float, wx1: float, wy1: float,
        color: str = BORDER, alpha: float = 1.0, width: float = 2.0,
    ) -> None:
        sx0, sy0 = self.cam.to_screen(wx0, wy0)
        sx1, sy1 = self.cam.to_screen(wx1, wy1)
        self.odraw.line([(sx0, sy0), (sx1, sy1)], fill=rgba(color, alpha),
                        width=max(1, int(round(self.cam.scale(width)))))

    def text(
        self,
        wx: float, wy: float, s: str, size: float = 18,
        color: str = TEXT_HI, alpha: float = 1.0,
        ascii_kind: str = "mono", cjk_kind: str = "cjk_med",
        center: bool = False,
    ) -> float:
        sx, sy = self.cam.to_screen(wx, wy)
        ssz = max(8, int(round(self.cam.scale(size))))
        col = rgba(color, alpha)
        if center:
            draw_mixed_centered(self.odraw, sx, sy, s, ssz, col, ascii_kind, cjk_kind)
            return sx
        return draw_mixed(self.odraw, sx, sy, s, ssz, col, ascii_kind, cjk_kind)

    def node(
        self,
        wx: float, wy: float, ww: float, wh: float,
        title: str, subtitle: str = "",
        accent: str = CYAN, focus: float = 1.0,
        badge: str = "",
    ) -> dict[str, tuple[float, float]]:
        """Draw a clean minimal architecture node; focus in [0..1] drives spotlight dimming."""
        focus = clamp01(focus)
        fill_a = 0.72 + 0.24 * focus
        out_a = 0.22 + 0.78 * focus
        txt_a = 0.28 + 0.72 * focus
        sub_a = 0.18 + 0.68 * focus
        out_col = mix_hex(BORDER_DIM, accent, focus)
        self.rrect(
            wx, wy, ww, wh,
            fill=mix_hex(SURFACE, SURFACE_HI, focus * 0.6),
            outline=out_col,
            alpha=fill_a,
            outline_alpha=out_a,
            radius=12,
            width=1.4 + 1.1 * focus,
            glow=accent,
            glow_alpha=0.35 * max(0.0, focus - 0.35),
        )
        # Left semantic accent strip
        if focus > 0.08:
            sx0, sy0 = self.cam.to_screen(wx + 2, wy + 12)
            sx1, sy1 = self.cam.to_screen(wx + 2, wy + wh - 12)
            self.odraw.line([(sx0, sy0), (sx1, sy1)],
                            fill=rgba(accent, 0.25 + 0.75 * focus),
                            width=max(2, int(round(self.cam.scale(3.5)))))
        if badge:
            self.text(wx + ww - 14, wy + 22, badge, size=11, color=accent, alpha=txt_a,
                      ascii_kind="mono", cjk_kind="cjk_bold", center=False)
            # Align right roughly by shifting text start left
            bw = measure_mixed(badge, max(8, int(round(11))), "mono", "cjk_bold")
            # Overdraw cleanly via dedicated helper below? Simple: draw badge left-top or small pill
        max_tw = max(40, self.cam.scale(ww - 28))
        tsize = fit_mixed_size(title, max_tw, max(10, int(round(self.cam.scale(19)))), 9, "mono", "cjk_bold")
        self.text(wx + ww / 2, wy + wh * (0.44 if subtitle else 0.56), title,
                  size=tsize / max(0.1, self.cam.zoom), color=TEXT_HI, alpha=txt_a,
                  ascii_kind="mono", cjk_kind="cjk_bold", center=True)
        if subtitle:
            ssize = fit_mixed_size(subtitle, max_tw, max(9, int(round(self.cam.scale(13)))), 8, "mono", "cjk_reg")
            self.text(wx + ww / 2, wy + wh * 0.74, subtitle,
                      size=ssize / max(0.1, self.cam.zoom), color=TEXT_MID, alpha=sub_a,
                      ascii_kind="mono", cjk_kind="cjk_reg", center=True)
        return {
            "left": (wx, wy + wh / 2),
            "right": (wx + ww, wy + wh / 2),
            "top": (wx + ww / 2, wy),
            "bottom": (wx + ww / 2, wy + wh),
            "center": (wx + ww / 2, wy + wh / 2),
        }

    def pill(
        self,
        wx: float, wy: float, label: str,
        color: str = CYAN, alpha: float = 1.0, size: float = 13,
        center: bool = False,
    ) -> float:
        ssz = max(8, int(round(self.cam.scale(size))))
        tw = measure_mixed(label, ssz, "mono", "cjk_bold")
        pw = tw / max(0.1, self.cam.zoom) + 22
        ph = size * 1.9
        px = wx - pw / 2 if center else wx
        self.rrect(px, wy, pw, ph, fill=color, outline=color,
                   alpha=0.14 * alpha, outline_alpha=0.65 * alpha, radius=ph / 2, width=1.2)
        self.text(px + pw / 2, wy + ph * 0.68, label, size=size, color=color,
                  alpha=alpha, ascii_kind="mono", cjk_kind="cjk_bold", center=True)
        return pw

    def signal_arc_world(
        self,
        p0: tuple[float, float],
        p2: tuple[float, float],
        color: str = GOLD,
        progress: float = 1.0,
        bend: float = -45.0,
        alpha: float = 1.0,
        width: float = 2.6,
        arrow: bool = True,
    ) -> None:
        """Eye-leading quadratic Bézier arc with travelling glowing pulse dot."""
        s0 = self.cam.to_screen(*p0)
        s2 = self.cam.to_screen(*p2)
        mx, my = (s0[0] + s2[0]) / 2, (s0[1] + s2[1]) / 2
        dx, dy = s2[0] - s0[0], s2[1] - s0[1]
        length = math.hypot(dx, dy) + 1e-6
        nx, ny = -dy / length, dx / length
        s1 = (mx + nx * self.cam.scale(bend), my + ny * self.cam.scale(bend))
        self._draw_bezier_screen(s0, s1, s2, color, progress, alpha, width, arrow)

    def signal_arc_screen(
        self,
        s0: tuple[float, float],
        s2: tuple[float, float],
        color: str = GOLD,
        progress: float = 1.0,
        bend: float = -48.0,
        alpha: float = 1.0,
        width: float = 2.6,
        arrow: bool = True,
    ) -> None:
        mx, my = (s0[0] + s2[0]) / 2, (s0[1] + s2[1]) / 2
        dx, dy = s2[0] - s0[0], s2[1] - s0[1]
        length = math.hypot(dx, dy) + 1e-6
        nx, ny = -dy / length, dx / length
        s1 = (mx + nx * bend, my + ny * bend)
        self._draw_bezier_screen(s0, s1, s2, color, progress, alpha, width, arrow)

    def _draw_bezier_screen(
        self,
        s0: tuple[float, float],
        s1: tuple[float, float],
        s2: tuple[float, float],
        color: str,
        progress: float,
        alpha: float,
        width: float,
        arrow: bool,
    ) -> None:
        progress = clamp01(progress)
        if progress <= 0.01 or alpha <= 0.01:
            return
        steps = 36
        def pt(u: float) -> tuple[float, float]:
            om = 1.0 - u
            return (
                om * om * s0[0] + 2 * om * u * s1[0] + u * u * s2[0],
                om * om * s0[1] + 2 * om * u * s1[1] + u * u * s2[1],
            )
        # Draw base faint guide
        guide = [pt(i / steps) for i in range(steps + 1)]
        self.odraw.line(guide, fill=rgba(color, 0.16 * alpha), width=max(1, int(width * 0.8)))
        # Draw active trail up to progress
        n_act = max(2, int(steps * progress))
        active = [pt((i / n_act) * progress) for i in range(n_act + 1)]
        self.odraw.line(active, fill=rgba(color, 0.88 * alpha), width=max(2, int(round(width))))
        head = active[-1]
        # Travelling glow head dot
        r = 5.5 if progress < 0.99 else 4.0
        self.odraw.ellipse([head[0] - r * 2.1, head[1] - r * 2.1, head[0] + r * 2.1, head[1] + r * 2.1],
                           fill=rgba(color, 0.22 * alpha))
        self.odraw.ellipse([head[0] - r, head[1] - r, head[0] + r, head[1] + r],
                           fill=rgba("#FFFFFF", 0.95 * alpha))
        if arrow and progress > 0.85:
            prev = active[-2]
            ang = math.atan2(head[1] - prev[1], head[0] - prev[0])
            ah = 9.5
            p_l = (head[0] - ah * math.cos(ang - 0.45), head[1] - ah * math.sin(ang - 0.45))
            p_r = (head[0] - ah * math.cos(ang + 0.45), head[1] - ah * math.sin(ang + 0.45))
            self.odraw.polygon([head, p_l, p_r], fill=rgba(color, 0.95 * alpha))

    def code_panel(
        self,
        wx: float, wy: float, ww: float, wh: float,
        filename: str,
        lines: list[str],
        active_rows: set[int] | None = None,
        token_highlights: list[tuple[int, str, str]] | None = None,
        font_size: float = 16.5,
        panel_alpha: float = 1.0,
        dim_inactive: float = 0.28,
        accent: str = GOLD,
        py_badge: str = "",
        lang: str = "auto",
    ) -> dict[str, tuple[float, float]]:
        """Render a spotlighted code panel in world coords.
        Returns screen-space anchors for every highlighted token ('tok:<name>') and row ('row:<idx>')."""
        anchors: dict[str, tuple[float, float]] = {}
        active_rows = active_rows if active_rows is not None else set(range(len(lines)))
        token_highlights = token_highlights or []
        eff_lang = infer_lang(filename, lines) if lang == "auto" else lang

        self.rrect(wx, wy, ww, wh, fill=SURFACE, outline=BORDER, alpha=0.94 * panel_alpha,
                   outline_alpha=0.85 * panel_alpha, radius=14, width=1.4)
        # Minimal header strip
        hdr_h = 36
        self.line(wx + 12, wy + hdr_h, wx + ww - 12, wy + hdr_h, color=BORDER, alpha=0.7 * panel_alpha, width=1.0)
        # Traffic dots (muted)
        for i, dc in enumerate((CORAL, GOLD, MINT)):
            dx, dy = self.cam.to_screen(wx + 20 + i * 16, wy + 18)
            rr = max(2, self.cam.scale(4.2))
            self.odraw.ellipse([dx - rr, dy - rr, dx + rr, dy + rr], fill=rgba(dc, 0.65 * panel_alpha))
        self.text(wx + 74, wy + 23, filename, size=13, color=TEXT_MID, alpha=0.9 * panel_alpha,
                  ascii_kind="mono", cjk_kind="cjk_med")
        if py_badge:
            self.pill(wx + ww - max(110, len(py_badge) * 8 + 30), wy + 7, py_badge,
                      color=CYAN, alpha=0.9 * panel_alpha, size=10.5)

        # Line sizing
        max_len = max((len(l) for l in lines), default=1)
        f_sz = font_size
        # Auto-fit horizontally using actual Comic Sans Bold line width so NO overflow ever happens
        while f_sz > 10.5:
            px_sz = max(8, int(round(self.cam.scale(f_sz))))
            w_needed = max((measure_mixed(l, px_sz, "code", "cjk_bold") for l in lines), default=0.0) + self.cam.scale(68)
            if w_needed <= self.cam.scale(ww - 16):
                break
            f_sz -= 0.5
        avail_h = wh - hdr_h - 22
        pitch = min(f_sz * 1.62, avail_h / max(1, len(lines)))
        start_y = wy + hdr_h + 16 + (avail_h - pitch * len(lines)) * 0.25

        f_px = max(8, int(round(self.cam.scale(f_sz))))
        f_mono = get_font("mono", f_px)
        f_cjk = get_font("cjk_bold", f_px)
        f_num = get_font("mono", max(8, int(round(self.cam.scale(f_sz * 0.78)))))

        for r, line in enumerate(lines):
            is_act = r in active_rows
            row_a = (1.0 if is_act else dim_inactive) * panel_alpha
            ly = start_y + r * pitch
            sx_l, sy_top = self.cam.to_screen(wx + 8, ly - f_sz * 0.12)
            sx_r, sy_bot = self.cam.to_screen(wx + ww - 8, ly + pitch - f_sz * 0.18)

            # Active spotlight row backing + crisp left rail
            if is_act and len(active_rows) < len(lines):
                self.odraw.rounded_rectangle(
                    [sx_l, sy_top, sx_r, sy_bot],
                    radius=max(3, int(self.cam.scale(6))),
                    fill=rgba(accent, 0.08 * panel_alpha),
                )
                self.odraw.line([(sx_l + 2, sy_top + 3), (sx_l + 2, sy_bot - 3)],
                                fill=rgba(accent, 0.95 * panel_alpha),
                                width=max(2, int(round(self.cam.scale(3.0)))))

            # Line number
            num_x, base_y = self.cam.to_screen(wx + 20, ly + f_sz * 0.96)
            self.odraw.text((num_x, base_y), f"{r+1:2d}", font=f_num,
                            fill=rgba(accent if is_act else TEXT_DIM, 0.85 * row_a if is_act else 0.55 * panel_alpha),
                            anchor="ls")

            # Code text start
            code_x0, _ = self.cam.to_screen(wx + 52, ly)
            cx = code_x0

            # Measure token highlights on this row FIRST
            for tr, needle, tcol in token_highlights:
                if tr == r and needle in line:
                    idx = line.index(needle)
                    pre_w = measure_mixed(line[:idx], f_px, "mono", "cjk_bold")
                    tok_w = measure_mixed(needle, f_px, "mono", "cjk_bold")
                    tx0 = code_x0 + pre_w - 3
                    tx1 = code_x0 + pre_w + tok_w + 3
                    self.odraw.rounded_rectangle(
                        [tx0, sy_top + 1, tx1, sy_bot - 1],
                        radius=4,
                        fill=rgba(tcol, 0.22 * panel_alpha),
                        outline=rgba(tcol, 0.95 * panel_alpha),
                        width=max(1, int(round(self.cam.scale(1.6)))),
                    )
                    anchors[f"tok:{needle}"] = (tx1, (sy_top + sy_bot) / 2)
                    anchors[f"tok_l:{needle}"] = (tx0, (sy_top + sy_bot) / 2)
                    anchors[f"tok_b:{needle}"] = ((tx0 + tx1) / 2, sy_bot)

            # Render syntax-colored tokens
            for tok, col in tokenize_code(line, lang=eff_lang):
                for is_a, seg in split_runs(tok):
                    f = f_mono if is_a else f_cjk
                    self.odraw.text((cx, base_y), seg, font=f, fill=rgba(col, row_a), anchor="ls")
                    cx += f.getlength(seg)

            anchors[f"row:{r}"] = (sx_r, (sy_top + sy_bot) / 2)
            anchors[f"row_l:{r}"] = (sx_l, (sy_top + sy_bot) / 2)

        return anchors

    def chrome(
        self,
        series: str,
        chapter_idx: int,
        total_chapters: int,
        title: str,
        tag: str,
        subtitle: str,
        progress: float,
        py_note: str = "",
    ) -> Image.Image:
        """Composite world layer + crisp native-resolution HUD (minimal top bar + clean subtitle)."""
        comp = Image.alpha_composite(self.img, self.overlay)
        hud = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(hud)
        sc = lambda v: int(round(v * SCALE))

        # Soft top & bottom gradient scrims so panning world never fights HUD
        top_h = sc(86)
        for y in range(0, top_h):
            a = int(205 * (1.0 - y / top_h) ** 1.4)
            d.line([(0, y), (W, y)], fill=(9, 12, 18, a))
        bot_h = sc(116)
        for y in range(H - bot_h, H):
            t = (y - (H - bot_h)) / bot_h
            a = int(232 * (t ** 1.15))
            d.line([(0, y), (W, y)], fill=(9, 12, 18, a))

        # Minimal top HUD
        draw_mixed(d, sc(44), sc(40), f"{series}  /  {chapter_idx:02d}", sc(14), rgba(CYAN, 0.9), "mono", "cjk_bold")
        tw = measure_mixed(title, sc(22), "mono", "cjk_bold")
        t_sz = sc(22) if tw <= sc(840) else fit_mixed_size(title, sc(840), sc(22), sc(15), "mono", "cjk_bold")
        draw_mixed(d, sc(44), sc(70), title, t_sz, rgba(TEXT_HI, 0.98), "mono", "cjk_bold")

        # Top-right tag pill
        tag_sz = sc(13)
        tag_w = measure_mixed(tag, tag_sz, "mono", "cjk_bold") + sc(28)
        d.rounded_rectangle([W - sc(44) - tag_w, sc(22), W - sc(44), sc(49)], radius=sc(13),
                            fill=rgba(GOLD, 0.12), outline=rgba(GOLD, 0.65), width=max(1, sc(1.2)))
        draw_mixed_centered(d, W - sc(44) - tag_w / 2, sc(41), tag, tag_sz, rgba(GOLD, 0.98), "mono", "cjk_bold")

        # Tiny chapter dots
        dot_y = sc(66)
        dot_step = sc(14)
        sx_dots = W - sc(44) - (total_chapters - 1) * dot_step
        for i in range(total_chapters):
            dx = sx_dots + i * dot_step
            r = sc(4.0) if i == chapter_idx else sc(2.6)
            col = GOLD if i == chapter_idx else (CYAN if i < chapter_idx else TEXT_DIM)
            a = 1.0 if i == chapter_idx else (0.7 if i < chapter_idx else 0.45)
            d.ellipse([dx - r, dot_y - r, dx + r, dot_y + r], fill=rgba(col, a))

        # Subtle micro note (e.g. Python/C++ counterpart) right above subtitle
        if py_note:
            nsz = fit_mixed_size(py_note, sc(1180), sc(14), sc(11), "mono", "cjk_med")
            draw_mixed_centered(d, W / 2, sc(708), py_note, nsz, rgba(CYAN, 0.85), "mono", "cjk_med")

        # Thin progress bar
        bx0, bx1, by = sc(180), W - sc(180), sc(720)
        bar_w = max(2, sc(2))
        d.line([(bx0, by), (bx1, by)], fill=rgba(BORDER, 0.65), width=bar_w)
        d.line([(bx0, by), (bx0 + (bx1 - bx0) * clamp01(progress), by)], fill=rgba(GOLD, 0.9), width=bar_w)

        # Balanced short subtitle (max 2 lines)
        sub_lines = wrap_subtitle(subtitle, sc(1180), sc(24))
        if len(sub_lines) == 1:
            draw_mixed_centered(d, W / 2, sc(768), sub_lines[0], sc(24), rgba(TEXT_HI, 0.97), "mono", "cjk_med")
        elif len(sub_lines) >= 2:
            draw_mixed_centered(d, W / 2, sc(754), sub_lines[0], sc(23), rgba(TEXT_HI, 0.97), "mono", "cjk_med")
            draw_mixed_centered(d, W / 2, sc(786), sub_lines[1], sc(23), rgba(TEXT_HI, 0.97), "mono", "cjk_med")

        return Image.alpha_composite(comp, hud).convert("RGB")


def wrap_subtitle(text: str, max_w: float, size: int) -> list[str]:
    text = text.replace("**", "").replace("`", "").strip()
    if not text:
        return []
    if measure_mixed(text, size, "mono", "cjk_med") <= max_w:
        return [text]
    # Split near visual midpoint on punctuation or space
    mid = len(text) // 2
    best = None
    best_dist = 9999
    for i, ch in enumerate(text):
        if ch in "，。；：、！？」）—,;: " and 4 < i < len(text) - 4:
            dist = abs(i - mid)
            if dist < best_dist:
                best_dist = dist
                best = i + 1
    if best is not None:
        a = text[:best].strip()
        b = text[best:].strip()
        return [a, b] if b else [a]
    return [text[:mid].strip(), text[mid:].strip()]


def active_sentence(text: str, frac: float) -> str:
    """Return the active short phrase inside a cue based on cue progress frac [0..1]."""
    text = text.replace("**", "").replace("`", "").strip()
    parts = [p.strip() for p in re.split(r"(?<=[。！？；：])", text) if p.strip()]
    if not parts:
        return text
    # Further split very long clauses by comma if total > 34 chars
    expanded: list[str] = []
    for p in parts:
        if len(p) > 36 and "，" in p:
            subs = [s.strip() for s in re.split(r"(?<=，)", p) if s.strip()]
            buf = ""
            for s in subs:
                if buf and len(buf) + len(s) > 34:
                    expanded.append(buf)
                    buf = s
                else:
                    buf += s
            if buf:
                expanded.append(buf)
        else:
            expanded.append(p)
    weights = [max(1, len(x)) for x in expanded]
    tot = sum(weights)
    target = clamp01(frac) * tot
    acc = 0.0
    for seg, w in zip(expanded, weights):
        acc += w
        if target <= acc:
            return seg
    return expanded[-1]
