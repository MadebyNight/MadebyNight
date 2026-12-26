#!/usr/bin/env python3
"""Generate pure-SVG light/dark assets for themes/minimal-white/.

Converts calligraphic titles, drop cap, and handwritten signature from local
TTF/OTF fonts into inline SVG <path> outlines (zero external font URLs).
Requires: fontTools (pip install fonttools).
"""

from __future__ import annotations

import os
import xml.sax.saxutils as saxutils
from pathlib import Path
from typing import Iterable

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "themes" / "minimal-white" / "assets"
FONTS_DIR = Path(r"C:\Windows\Fonts")

TITLE_FONT = FONTS_DIR / "Antonella script.ttf"
SIGN_FONT = FONTS_DIR / "Landerful Signature Italic.otf"

WIDTH = 820

THEMES = {
    "light": {
        "ink": "#111827",
        "sub": "#52525B",
        "muted": "#A1A1AA",
        "rule": "#E5E7EB",
        "accent": "#10B981",
        "underline": "#D4D4D8",
    },
    "dark": {
        "ink": "#F3F4F6",
        "sub": "#9CA3AF",
        "muted": "#8B949E",
        "rule": "#262C36",
        "accent": "#34D399",
        "underline": "#374151",
    },
}

SERIF_EN = "Georgia, 'Times New Roman', 'Palatino Linotype', serif"
SERIF_ZH = "'Kaiti SC', 'STKaiti', 'Songti SC', 'STSong', 'Noto Serif SC', 'Source Han Serif SC', serif"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"


def text_to_svg_paths(
    font_path: Path,
    text: str,
    target_height: float | None = None,
    target_cap_height: float | None = None,
    tracking: float = 0.0,
) -> tuple[list[str], float, float, float]:
    """Convert text string into SVG path d-strings positioned with top-left at (0, 0).

    Returns (path_list, width, height, baseline_y_from_top).
    """
    font = TTFont(str(font_path))
    cmap = font.getBestCmap()
    glyph_set = font.getGlyphSet()
    hmtx = font["hmtx"]
    upm = font["head"].unitsPerEm

    # Attempt basic kerning lookup from kern table (format 0)
    kern_pairs: dict[tuple[str, str], float] = {}
    if "kern" in font:
        for table in font["kern"].kernTables:
            if hasattr(table, "kernTable"):
                for pair, val in table.kernTable.items():
                    kern_pairs[pair] = kern_pairs.get(pair, 0.0) + val

    # Compute raw glyph placements in font units
    placed: list[tuple[str, float]] = []
    pen_x = 0.0
    prev_glyph: str | None = None
    space_adv = hmtx[cmap[ord(" ")]][0] if ord(" ") in cmap else upm * 0.28

    for ch in text:
        if ch == " ":
            pen_x += space_adv + tracking * upm
            prev_glyph = None
            continue
        gname = cmap.get(ord(ch))
        if not gname:
            continue
        if prev_glyph and (prev_glyph, gname) in kern_pairs:
            pen_x += kern_pairs[(prev_glyph, gname)]
        placed.append((gname, pen_x))
        pen_x += hmtx[gname][0] + tracking * upm
        prev_glyph = gname

    # Measure combined bounds in font units
    x_min = float("inf")
    y_min = float("inf")
    x_max = float("-inf")
    y_max = float("-inf")
    for gname, gx in placed:
        bpen = BoundsPen(glyph_set)
        tpen = TransformPen(bpen, (1, 0, 0, 1, gx, 0))
        glyph_set[gname].draw(tpen)
        if bpen.bounds:
            bx0, by0, bx1, by1 = bpen.bounds
            x_min = min(x_min, bx0)
            y_min = min(y_min, by0)
            x_max = max(x_max, bx1)
            y_max = max(y_max, by1)

    raw_w = x_max - x_min
    raw_h = y_max - y_min

    if target_cap_height is not None:
        # Use OS/2 sCapHeight if present, otherwise bbox height of 'H'
        cap_h = None
        if "OS/2" in font and getattr(font["OS/2"], "sCapHeight", 0):
            cap_h = font["OS/2"].sCapHeight
        if not cap_h and ord("H") in cmap:
            bp = BoundsPen(glyph_set)
            glyph_set[cmap[ord("H")]].draw(bp)
            if bp.bounds:
                cap_h = bp.bounds[3] - bp.bounds[1]
        scale = target_cap_height / (cap_h or raw_h)
    else:
        scale = (target_height or 60.0) / raw_h

    # Flip Y axis for SVG and shift top-left to (0, 0)
    paths: list[str] = []
    for gname, gx in placed:
        svg_pen = SVGPathPen(glyph_set, ntos=lambda n: f"{n:.2f}".rstrip("0").rstrip(".") or "0")
        tx = (gx - x_min) * scale
        ty = y_max * scale
        tpen = TransformPen(svg_pen, (scale, 0, 0, -scale, tx, ty))
        glyph_set[gname].draw(tpen)
        d = svg_pen.getCommands()
        if d:
            paths.append(d)

    out_w = raw_w * scale
    out_h = raw_h * scale
    baseline_y = y_max * scale
    return paths, out_w, out_h, baseline_y


def esc(s: str) -> str:
    return saxutils.escape(s, {'"': "&quot;"})


def render_ink_paths(
    paths: Iterable[str],
    tx: float,
    ty: float,
    color: str,
    stroke_width: float,
    delay: float = 0.0,
    duration: float = 0.9,
    group_cls: str = "ink-path",
    animate_stroke: bool = False,
) -> str:
    lines = [f'<g transform="translate({tx:.2f}, {ty:.2f})" class="{group_cls}">']
    for i, d in enumerate(paths):
        if animate_stroke:
            p_delay = delay + i * 0.028
            lines.append(
                f'  <path d="{d}" fill="{color}" stroke="{color}" stroke-width="{stroke_width:.2f}" '
                f'stroke-linejoin="round" stroke-linecap="round" pathLength="100" '
                f'style="stroke-dasharray: 100; stroke-dashoffset: 100; fill-opacity: 0; '
                f'animation: pen-draw {duration:.2f}s cubic-bezier(0.32, 0.08, 0.24, 1) {p_delay:.2f}s forwards, '
                f'ink-fill 0.45s ease-out {p_delay + duration * 0.35:.2f}s forwards;"/>'
            )
        else:
            lines.append(
                f'  <path d="{d}" fill="{color}" stroke="{color}" stroke-width="{stroke_width:.2f}" '
                f'stroke-linejoin="round" stroke-linecap="round"/>'
            )
    lines.append("</g>")
    return "\n".join(lines)


def text_to_svg_paths_styled(
    font_path: Path,
    parts: list[tuple[str, bool]],
    target_cap_height: float,
    tracking: float = 0.008,
) -> tuple[list[tuple[str, bool]], float, float, float]:
    """Convert [(text, is_bold), ...] to SVG <path> items preserving continuous kerning/advance."""
    font = TTFont(str(font_path))
    cmap = font.getBestCmap()
    glyph_set = font.getGlyphSet()
    hmtx = font["hmtx"]
    upm = font["head"].unitsPerEm

    kern_pairs: dict[tuple[str, str], float] = {}
    if "kern" in font:
        for table in font["kern"].kernTables:
            if hasattr(table, "kernTable"):
                for pair, val in table.kernTable.items():
                    kern_pairs[pair] = kern_pairs.get(pair, 0.0) + val

    placed: list[tuple[str, float, bool]] = []
    pen_x = 0.0
    prev_glyph: str | None = None
    space_adv = hmtx[cmap[ord(" ")]][0] if ord(" ") in cmap else upm * 0.28

    for text, is_bold in parts:
        for ch in text:
            if ch == " ":
                pen_x += space_adv + tracking * upm
                prev_glyph = None
                continue
            gname = cmap.get(ord(ch))
            if not gname:
                continue
            if prev_glyph and (prev_glyph, gname) in kern_pairs:
                pen_x += kern_pairs[(prev_glyph, gname)]
            placed.append((gname, pen_x, is_bold))
            pen_x += hmtx[gname][0] + tracking * upm
            prev_glyph = gname

    x_min, y_min, x_max, y_max = float("inf"), float("inf"), float("-inf"), float("-inf")
    for gname, gx, _ in placed:
        bpen = BoundsPen(glyph_set)
        glyph_set[gname].draw(TransformPen(bpen, (1, 0, 0, 1, gx, 0)))
        if bpen.bounds:
            bx0, by0, bx1, by1 = bpen.bounds
            x_min = min(x_min, bx0)
            y_min = min(y_min, by0)
            x_max = max(x_max, bx1)
            y_max = max(y_max, by1)

    cap_h = None
    if "OS/2" in font and getattr(font["OS/2"], "sCapHeight", 0):
        cap_h = font["OS/2"].sCapHeight
    if not cap_h and ord("H") in cmap:
        bp = BoundsPen(glyph_set)
        glyph_set[cmap[ord("H")]].draw(bp)
        if bp.bounds:
            cap_h = bp.bounds[3] - bp.bounds[1]
    scale = target_cap_height / (cap_h or (y_max - y_min))

    items: list[tuple[str, bool]] = []
    for gname, gx, is_bold in placed:
        svg_pen = SVGPathPen(glyph_set, ntos=lambda n: f"{n:.2f}".rstrip("0").rstrip(".") or "0")
        tx = (gx - x_min) * scale
        ty = y_max * scale
        glyph_set[gname].draw(TransformPen(svg_pen, (scale, 0, 0, -scale, tx, ty)))
        d = svg_pen.getCommands()
        if d:
            items.append((d, is_bold))

    return items, (x_max - x_min) * scale, (y_max - y_min) * scale, y_max * scale


def render_styled_ink_paths(
    items: list[tuple[str, bool]],
    tx: float,
    ty: float,
    color: str,
    normal_sw: float,
    bold_sw: float,
) -> str:
    lines = [f'<g transform="translate({tx:.2f}, {ty:.2f})" class="ink-path">']
    for d, is_bold in items:
        sw = bold_sw if is_bold else normal_sw
        lines.append(
            f'  <path d="{d}" fill="{color}" stroke="{color}" stroke-width="{sw:.2f}" '
            f'stroke-linejoin="round" stroke-linecap="round"/>'
        )
    lines.append("</g>")
    return "\n".join(lines)


def common_css(t: dict[str, str]) -> str:
    return f"""
      .en {{
        font-family: {SERIF_EN};
        font-style: italic;
        font-weight: 400;
        fill: {t['ink']};
      }}
      .en-bold {{
        font-style: italic;
        font-weight: 700;
        fill: {t['ink']};
      }}
      .zh {{
        font-family: {SERIF_ZH};
        font-weight: 400;
        fill: {t['sub']};
        letter-spacing: 0.04em;
      }}
      .zh-muted {{
        font-family: {SERIF_ZH};
        font-weight: 400;
        fill: {t['muted']};
        letter-spacing: 0.06em;
      }}
      .zh-bold {{
        font-weight: 700;
        fill: {t['ink']};
      }}
      .mono {{
        font-family: {MONO};
        fill: {t['muted']};
      }}
      .rule {{
        stroke: {t['rule']};
        stroke-width: 0.85;
        fill: none;
      }}
      .ink-path path {{
        fill-opacity: 1;
      }}
      .line-in {{
        opacity: 0;
        animation: ink-reveal 0.68s cubic-bezier(0.22, 1, 0.36, 1) both;
      }}
      .write-in {{
        clip-path: inset(-12% 105% -12% -5%);
        opacity: 0.9;
        animation: ink-write 0.92s cubic-bezier(0.25, 0.1, 0.25, 1) both;
      }}
      .flourish {{
        fill: none;
        stroke-dasharray: 100;
        stroke-dashoffset: 100;
        animation: pen-draw 0.85s cubic-bezier(0.32, 0.08, 0.24, 1) both;
      }}
      .pulse-dot {{
        animation: breathe 3.4s ease-in-out infinite;
        transform-box: fill-box;
        transform-origin: center;
      }}
      @keyframes pen-draw {{
        from {{ stroke-dashoffset: 100; }}
        to {{ stroke-dashoffset: 0; }}
      }}
      @keyframes ink-fill {{
        from {{ fill-opacity: 0; }}
        to {{ fill-opacity: 1; }}
      }}
      @keyframes ink-write {{
        from {{ clip-path: inset(-12% 105% -12% -5%); opacity: 0.88; }}
        to {{ clip-path: inset(-12% -5% -12% -5%); opacity: 1; }}
      }}
      @keyframes ink-reveal {{
        from {{ opacity: 0; transform: translateY(3px); }}
        to {{ opacity: 1; transform: translateY(0); }}
      }}
      @keyframes breathe {{
        0%, 100% {{ transform: scale(1); opacity: 0.55; }}
        50% {{ transform: scale(2.35); opacity: 0; }}
      }}
    """


def wrap_svg(height: int, title: str, css: str, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" '
        f'width="{WIDTH}" height="{height}" role="img" aria-label="{esc(title)}">\n'
        f"  <title>{esc(title)}</title>\n"
        f"  <defs>\n"
        f"    <style>{css}</style>\n"
        f"  </defs>\n"
        f"{body}\n"
        f"</svg>\n"
    )


def build_header_s1(
    theme_name: str,
    title_data: tuple[list[str], float, float, float],
    dropcap_data: tuple[list[str], float, float, float],
) -> str:
    t = THEMES[theme_name]
    title_paths, tw, th, _ = title_data
    dc_paths, dc_w, dc_h, dc_base = dropcap_data

    title_x = (WIDTH - tw) / 2
    title_y = 74.0

    # Place flourished drop-cap 'W' delicately at left of line 01
    dc_x = 150.0
    dc_y = 304.0 - dc_base + 1.0
    first_rest_x = dc_x + dc_w - 14.0
    title_sw = 0.65 if theme_name == "light" else 0.42
    dc_sw = 0.72 if theme_name == "light" else 0.46
    verse_cap = 26.0
    verse_sw = 0.24 if theme_name == "light" else 0.14

    stanza1 = [
        ("01", "hen daytime noise dissolves into the screen,", "当白昼的喧嚣在屏幕里退潮，", 304, True, 0.18),
        ("02", "I shape quiet systems in the midnight glow,", "我在深夜的微光中筑起静默的骨架，", 368, False, 0.36),
        ("03", "Where autonomous agents keep their routines clean,", "让自主运行的智能体各安其位，", 432, False, 0.54),
        ("04", "And cloud meets local in a steady flow.", "让云端与本地在无声处平稳交汇。", 496, False, 0.72),
    ]

    rows_svg: list[str] = []
    for num, en, zh, y, has_drop, dly in stanza1:
        x_en = first_rest_x if has_drop else 154
        en_paths, _, _, en_base = text_to_svg_paths(TITLE_FONT, en, target_cap_height=verse_cap, tracking=0.006)
        en_svg = render_ink_paths(en_paths, x_en, y - en_base, t["ink"], stroke_width=verse_sw)
        drop_block = (
            render_ink_paths(dc_paths, dc_x, dc_y, t["ink"], stroke_width=dc_sw, delay=0.10, duration=0.72, animate_stroke=True)
            if has_drop else ""
        )
        rows_svg.append(
            f'  <g class="line-in" style="animation-delay: {dly:.2f}s;">\n'
            f'    <text x="116" y="{y - 2}" text-anchor="end" class="mono" font-size="10.5" letter-spacing="0.08em">{num}</text>\n'
            f'    <g class="write-in" style="animation-delay: {dly + 0.05:.2f}s;">\n'
            f"{en_svg}\n"
            f"    </g>\n"
            f'    <text x="154" y="{y + 25}" class="zh" font-size="14.5">{esc(zh)}</text>\n'
            f"  </g>\n"
            f"{drop_block}"
        )

    title_svg = render_ink_paths(title_paths, title_x, title_y, t["ink"], stroke_width=title_sw, delay=0.0, duration=0.88, animate_stroke=True)

    body = f"""  <!-- Top running header -->
  <g class="line-in" style="animation-delay: 0.0s;">
    <text x="96" y="34" class="mono" font-size="10.5" letter-spacing="0.22em">SONNET I · 2026</text>
    <circle cx="662" cy="30.5" r="2.9" fill="{t['accent']}" class="pulse-dot"/>
    <circle cx="662" cy="30.5" r="2.9" fill="{t['accent']}"/>
    <text x="724" y="34" text-anchor="end" class="mono" font-size="10.5" letter-spacing="0.16em" fill="{t['sub']}">Online</text>
    <line x1="96" y1="48" x2="724" y2="48" class="rule"/>
  </g>

  <!-- Calligraphic vector title (Made by Night) -->
{title_svg}

  <!-- Delicate hand-drawn filigree divider -->
  <g stroke="{t['muted']}" stroke-width="0.9" stroke-linecap="round">
    <path d="M 278 168 C 318 168, 342 162, 366 168 C 378 171, 388 168, 396 168" pathLength="100" class="flourish" style="animation-delay: 0.30s;"/>
    <path d="M 542 168 C 502 168, 478 162, 454 168 C 442 171, 432 168, 424 168" pathLength="100" class="flourish" style="animation-delay: 0.30s;"/>
    <path d="M 410 163.5 L 414.5 168 L 410 172.5 L 405.5 168 Z" fill="{t['muted']}" stroke="none" class="line-in" style="animation-delay: 0.55s;"/>
  </g>

  <!-- Subtitle -->
  <g class="line-in" style="animation-delay: 0.35s;">
    <text x="410" y="200" text-anchor="middle" font-family="{SERIF_EN}" font-size="12.5" letter-spacing="0.19em" fill="{t['sub']}">
      NOLAN CHEN · AI AGENT INFRASTRUCTURE
    </text>
  </g>

  <!-- Stanza I header -->
  <g class="line-in" style="animation-delay: 0.14s;">
    <text x="154" y="248" class="zh-muted" font-size="12.5">I. 起</text>
    <text x="196" y="247.5" class="mono" font-size="10" letter-spacing="0.2em">/  THE OPENING</text>
  </g>

  <!-- Vertical margin hairline -->
  <line x1="132" y1="268" x2="132" y2="538" class="rule" opacity="0.9"/>

  <!-- Quatrain I (lines 01-04) -->
{chr(10).join(rows_svg)}"""

    return wrap_svg(542, "Made by Night — Sonnet I (Lines 01-04)", common_css(t), body)


def build_s2_line(
    theme_name: str,
    num: str,
    en_parts: list[tuple[str, bool]],
    zh_parts: list[tuple[str, bool]],
    delay: float,
    include_header: bool = False,
) -> str:
    t = THEMES[theme_name]
    height = 114 if include_header else 70
    y_en = 74 if include_header else 30

    # Keep per-row delay snappy so every line finishes within ~1.2s of loading
    row_delay = {"05": 0.08, "06": 0.18, "07": 0.28, "08": 0.38}.get(num, 0.1)
    header_block = ""
    if include_header:
        header_block = (
            f'  <g class="line-in" style="animation-delay: 0.02s;">\n'
            f'    <text x="154" y="28" class="zh-muted" font-size="12.5">II. 承</text>\n'
            f'    <text x="196" y="27.5" class="mono" font-size="10" letter-spacing="0.2em">/  INSTRUMENTS &amp; WORKS</text>\n'
            f"  </g>\n"
        )

    verse_cap = 26.0
    normal_sw = 0.24 if theme_name == "light" else 0.14
    bold_sw = 0.78 if theme_name == "light" else 0.54
    en_items, _, _, en_base = text_to_svg_paths_styled(TITLE_FONT, en_parts, target_cap_height=verse_cap, tracking=0.006)
    en_svg = render_styled_ink_paths(en_items, 154, y_en - en_base, t["ink"], normal_sw=normal_sw, bold_sw=bold_sw)

    zh_spans = "".join(
        f'<tspan class="zh-bold">{esc(txt)}</tspan>' if bold else esc(txt)
        for txt, bold in zh_parts
    )

    body = f"""{header_block}  <g class="line-in" style="animation-delay: {row_delay:.2f}s;">
    <line x1="132" y1="{y_en - 18}" x2="132" y2="{y_en + 28}" class="rule" opacity="0.95"/>
    <text x="116" y="{y_en - 2}" text-anchor="end" class="mono" font-size="10.5" letter-spacing="0.08em">{num}</text>
    <g class="write-in" style="animation-delay: {row_delay + 0.04:.2f}s;">
{en_svg}
    </g>
    <text x="720" y="{y_en - 2}" text-anchor="end" class="mono" font-size="11.5" fill="{t['muted']}">↗</text>
    <text x="154" y="{y_en + 25}" class="zh" font-size="14.5">{zh_spans}</text>
    <line x1="154" y1="{y_en + 34}" x2="720" y2="{y_en + 34}" stroke="{t['underline']}" stroke-width="0.7" stroke-dasharray="1.5 3.5"/>
  </g>"""

    return wrap_svg(height, f"Sonnet Line {num}", common_css(t), body)


def build_s3_label(theme_name: str) -> str:
    t = THEMES[theme_name]
    body = f"""  <g class="line-in" style="animation-delay: 0.08s;">
    <line x1="132" y1="29" x2="132" y2="45" class="rule" opacity="0.95"/>
    <text x="116" y="42" text-anchor="end" class="mono" font-size="10.5" letter-spacing="0.06em">09–12</text>
    <text x="154" y="42" class="zh-muted" font-size="12.5">III. 时间的刻度</text>
    <text x="260" y="41.5" class="mono" font-size="10" letter-spacing="0.2em">/  THE MEASURE OF TIME</text>
  </g>"""
    return wrap_svg(56, "III. The Measure of Time (Lines 09-12)", common_css(t), body)


def build_s4(theme_name: str) -> str:
    t = THEMES[theme_name]
    verse_cap = 26.0
    verse_sw = 0.24 if theme_name == "light" else 0.14
    p13, _, _, b13 = text_to_svg_paths(TITLE_FONT, "So let these quiet commits mark the hours I keep,", target_cap_height=verse_cap, tracking=0.006)
    p14, _, _, b14 = text_to_svg_paths(TITLE_FONT, "While code runs on long after cities sleep.", target_cap_height=verse_cap, tracking=0.006)
    svg13 = render_ink_paths(p13, 192, 78 - b13, t["ink"], stroke_width=verse_sw)
    svg14 = render_ink_paths(p14, 192, 144 - b14, t["ink"], stroke_width=verse_sw)

    body = f"""  <g class="line-in" style="animation-delay: 0.04s;">
    <text x="192" y="30" class="zh-muted" font-size="12.5">IV. 合</text>
    <text x="234" y="29.5" class="mono" font-size="10" letter-spacing="0.2em">/  THE COUPLET</text>
  </g>

  <!-- Indented couplet margin rule -->
  <line x1="170" y1="52" x2="170" y2="172" class="rule" opacity="0.9"/>

  <g class="line-in" style="animation-delay: 0.12s;">
    <text x="154" y="76" text-anchor="end" class="mono" font-size="10.5" letter-spacing="0.08em">13</text>
    <g class="write-in" style="animation-delay: 0.16s;">
{svg13}
    </g>
    <text x="192" y="103" class="zh" font-size="14.5">便让这些静默的提交，记下我守过的长夜，</text>
  </g>

  <g class="line-in" style="animation-delay: 0.34s;">
    <text x="154" y="142" text-anchor="end" class="mono" font-size="10.5" letter-spacing="0.08em">14</text>
    <g class="write-in" style="animation-delay: 0.38s;">
{svg14}
    </g>
    <text x="192" y="169" class="zh" font-size="14.5">当城市沉睡之后，代码仍在深处长流。</text>
  </g>"""
    return wrap_svg(194, "Sonnet Couplet (Lines 13-14)", common_css(t), body)


def build_colophon(
    theme_name: str,
    sign_data: tuple[list[str], float, float, float],
) -> str:
    t = THEMES[theme_name]
    sign_paths, sw, sh, _ = sign_data
    sx = (WIDTH - sw) / 2
    sy = 34.0

    sign_sw = 0.52 if theme_name == "light" else 0.36
    sign_svg = render_ink_paths(
        sign_paths,
        sx,
        sy,
        t["ink"],
        stroke_width=sign_sw,
        delay=0.05,
        duration=0.95,
        animate_stroke=True,
    )

    body = f"""  <!-- Delicate closing rule -->
  <line x1="358" y1="14" x2="462" y2="14" class="rule" opacity="0.95"/>

  <!-- Handwritten vector signature (Nolan Chen) -->
{sign_svg}

  <!-- Clickable personal site anchor -->
  <g class="line-in" style="animation-delay: 0.35s;">
    <circle cx="314" cy="112" r="2.5" fill="{t['accent']}"/>
    <text x="418" y="116" text-anchor="middle" class="mono" font-size="12.5" letter-spacing="0.18em" fill="{t['ink']}">madebynight.top ↗</text>
    <line x1="306" y1="126" x2="514" y2="126" stroke="{t['underline']}" stroke-width="0.75" stroke-dasharray="1.5 3.5"/>
    <text x="410" y="150" text-anchor="middle" class="mono" font-size="9.8" letter-spacing="0.2em">TYPESET IN SVG · ZERO RUNTIME APIS · 2026</text>
  </g>"""
    return wrap_svg(172, "Nolan Chen — madebynight.top", common_css(t), body)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    title_data = text_to_svg_paths(TITLE_FONT, "Made by Night", target_height=82.0, tracking=0.01)
    dropcap_data = text_to_svg_paths(TITLE_FONT, "W", target_cap_height=38.0)
    sign_data = text_to_svg_paths(SIGN_FONT, "Nolan Chen", target_height=56.0, tracking=0.015)

    stanza2_lines = [
        (
            "05",
            [("First stands ", False), ("nera", True), (", a calm control plane cast,", False)],
            [("其一为 ", False), ("nera", True), ("，为代码代理立起静默的云地编排中枢，", False)],
            2.30,
            True,
        ),
        (
            "06",
            [("Then ", False), ("codex-agent-manager", True), (", keeping sub-agents aligned,", False)],
            [("其二为 ", False), ("codex-agent-manager", True), ("，令本地子代理各司其职、有迹可循，", False)],
            2.52,
            False,
        ),
        (
            "07",
            [("With ", False), ("skill-analytics", True), (", charting every call amassed,", False)],
            [("其三为 ", False), ("skill-analytics", True), ("，将散落的技能调用收拢成离线可观的星图，", False)],
            2.74,
            False,
        ),
        (
            "08",
            [("And ", False), ("deep-chat", True), (", a lightweight vessel clean in design.", False)],
            [("其四为 ", False), ("deep-chat", True), ("，一只轻盈直连、克制纯粹的掌上器皿。", False)],
            2.96,
            False,
        ),
    ]

    for theme_name in ("light", "dark"):
        (OUT_DIR / f"sonnet-header-s1-{theme_name}.svg").write_text(
            build_header_s1(theme_name, title_data, dropcap_data), encoding="utf-8"
        )
        for num, en_parts, zh_parts, delay, inc_hdr in stanza2_lines:
            (OUT_DIR / f"sonnet-s2-{num}-{theme_name}.svg").write_text(
                build_s2_line(theme_name, num, en_parts, zh_parts, delay, include_header=inc_hdr),
                encoding="utf-8",
            )
        (OUT_DIR / f"sonnet-s3-label-{theme_name}.svg").write_text(
            build_s3_label(theme_name), encoding="utf-8"
        )
        (OUT_DIR / f"sonnet-s4-{theme_name}.svg").write_text(
            build_s4(theme_name), encoding="utf-8"
        )
        (OUT_DIR / f"sonnet-colophon-{theme_name}.svg").write_text(
            build_colophon(theme_name, sign_data), encoding="utf-8"
        )

    files = sorted(OUT_DIR.glob("*.svg"))
    print(f"Generated {len(files)} SVGs in {OUT_DIR}")
    for f in files:
        print(f"  {f.name:36s} {f.stat().st_size:7d} bytes")


if __name__ == "__main__":
    main()
