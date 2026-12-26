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
        "muted": "#484F58",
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
    delay: float,
    duration: float = 1.4,
    group_cls: str = "ink-path",
) -> str:
    lines = [f'<g transform="translate({tx:.2f}, {ty:.2f})" class="{group_cls}">']
    for i, d in enumerate(paths):
        p_delay = delay + i * 0.055
        lines.append(
            f'  <path d="{d}" fill="{color}" stroke="{color}" stroke-width="{stroke_width:.2f}" '
            f'stroke-linejoin="round" stroke-linecap="round" pathLength="100" '
            f'style="animation: pen-draw {duration:.2f}s cubic-bezier(0.32, 0.08, 0.24, 1) {p_delay:.2f}s both, '
            f'ink-fill 0.65s ease-out {p_delay + duration * 0.52:.2f}s both;"/>'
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
        stroke-dasharray: 100;
        stroke-dashoffset: 100;
        fill-opacity: 0;
      }}
      .line-in {{
        opacity: 0;
        animation: ink-reveal 0.85s cubic-bezier(0.22, 1, 0.36, 1) both;
      }}
      .flourish {{
        stroke-dasharray: 100;
        stroke-dashoffset: 100;
        fill: none;
        animation: pen-draw 1.1s cubic-bezier(0.32, 0.08, 0.24, 1) both;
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
      @keyframes ink-reveal {{
        from {{ opacity: 0; transform: translateY(4px); }}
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
    dc_x = 152.0
    # Align baseline of 'W' cleanly near English line 01 baseline (y=302) with clearance above Chinese line
    dc_y = 302.0 - dc_base + 1.0
    first_rest_x = dc_x + dc_w - 8.0
    title_sw = 0.65 if theme_name == "light" else 0.42
    dc_sw = 0.72 if theme_name == "light" else 0.48

    stanza1 = [
        ("01", "hen daytime noise dissolves into the screen,", "当白昼的喧嚣在屏幕里退潮，", 302, 1.30, True),
        ("02", "I shape quiet systems in the midnight glow,", "我在深夜的微光中筑起静默的骨架，", 362, 1.55, False),
        ("03", "Where autonomous agents keep their routines clean,", "让自主运行的智能体各安其位，", 422, 1.80, False),
        ("04", "And cloud meets local in a steady flow.", "让云端与本地在无声处平稳交汇。", 482, 2.05, False),
    ]

    rows_svg: list[str] = []
    for num, en, zh, y, delay, has_drop in stanza1:
        x_en = first_rest_x if has_drop else 154
        drop_block = ""
        if has_drop:
            drop_block = render_ink_paths(
                dc_paths,
                dc_x,
                dc_y,
                t["ink"],
                stroke_width=dc_sw,
                delay=1.12,
                duration=0.95,
            )
        rows_svg.append(
            f'  <g class="line-in" style="animation-delay: {delay:.2f}s;">\n'
            f'    <text x="116" y="{y - 1}" text-anchor="end" class="mono" font-size="10.5" letter-spacing="0.08em">{num}</text>\n'
            f'    <text x="{x_en:.2f}" y="{y}" class="en" font-size="19.5">{esc(en)}</text>\n'
            f'    <text x="154" y="{y + 23}" class="zh" font-size="14.5">{esc(zh)}</text>\n'
            f"  </g>\n"
            f"{drop_block}"
        )

    title_svg = render_ink_paths(
        title_paths,
        title_x,
        title_y,
        t["ink"],
        stroke_width=title_sw,
        delay=0.12,
        duration=1.25,
    )

    body = f"""  <!-- Top running header -->
  <g class="line-in" style="animation-delay: 0.05s;">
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
    <path d="M 278 168 C 318 168, 342 162, 366 168 C 378 171, 388 168, 396 168"
          pathLength="100" class="flourish" style="animation-delay: 0.72s;"/>
    <path d="M 542 168 C 502 168, 478 162, 454 168 C 442 171, 432 168, 424 168"
          pathLength="100" class="flourish" style="animation-delay: 0.72s;"/>
    <path d="M 410 163.5 L 414.5 168 L 410 172.5 L 405.5 168 Z"
          fill="{t['muted']}" stroke="none" class="line-in" style="animation-delay: 1.05s;"/>
  </g>

  <!-- Subtitle -->
  <g class="line-in" style="animation-delay: 0.90s;">
    <text x="410" y="200" text-anchor="middle" font-family="{SERIF_EN}" font-size="12.5" letter-spacing="0.19em" fill="{t['sub']}">
      NOLAN CHEN · AI AGENT INFRASTRUCTURE
    </text>
  </g>

  <!-- Stanza I header -->
  <g class="line-in" style="animation-delay: 1.15s;">
    <text x="154" y="248" class="zh-muted" font-size="12.5">I. 起</text>
    <text x="196" y="247.5" class="mono" font-size="10" letter-spacing="0.2em">/  THE OPENING</text>
  </g>

  <!-- Vertical margin hairline -->
  <line x1="132" y1="268" x2="132" y2="526" class="rule" opacity="0.9"/>

  <!-- Quatrain I (lines 01-04) -->
{chr(10).join(rows_svg)}"""

    return wrap_svg(526, "Made by Night — Sonnet I (Lines 01-04)", common_css(t), body)


def build_s2_line(
    theme_name: str,
    num: str,
    en_parts: list[tuple[str, bool]],
    zh_parts: list[tuple[str, bool]],
    delay: float,
    include_header: bool = False,
) -> str:
    t = THEMES[theme_name]
    height = 108 if include_header else 64
    y_en = 70 if include_header else 26

    header_block = ""
    line_y0 = 38 if include_header else 0
    if include_header:
        header_block = (
            f'  <g class="line-in" style="animation-delay: 2.20s;">\n'
            f'    <text x="154" y="28" class="zh-muted" font-size="12.5">II. 承</text>\n'
            f'    <text x="196" y="27.5" class="mono" font-size="10" letter-spacing="0.2em">/  INSTRUMENTS &amp; WORKS</text>\n'
            f"  </g>\n"
        )

    en_spans = "".join(
        f'<tspan class="en-bold">{esc(txt)}</tspan>' if bold else esc(txt)
        for txt, bold in en_parts
    )
    zh_spans = "".join(
        f'<tspan class="zh-bold">{esc(txt)}</tspan>' if bold else esc(txt)
        for txt, bold in zh_parts
    )

    body = f"""{header_block}  <line x1="132" y1="{line_y0}" x2="132" y2="{height}" class="rule" opacity="0.9"/>
  <g class="line-in" style="animation-delay: {delay:.2f}s;">
    <text x="116" y="{y_en - 1}" text-anchor="end" class="mono" font-size="10.5" letter-spacing="0.08em">{num}</text>
    <text x="154" y="{y_en}" class="en" font-size="19.5">{en_spans}</text>
    <text x="720" y="{y_en - 1}" text-anchor="end" class="mono" font-size="11.5" fill="{t['muted']}">↗</text>
    <text x="154" y="{y_en + 23}" class="zh" font-size="14.5">{zh_spans}</text>
    <line x1="154" y1="{y_en + 32}" x2="720" y2="{y_en + 32}" stroke="{t['underline']}" stroke-width="0.7" stroke-dasharray="1.5 3.5"/>
  </g>"""

    return wrap_svg(height, f"Sonnet Line {num}", common_css(t), body)


def build_s3_label(theme_name: str) -> str:
    t = THEMES[theme_name]
    body = f"""  <line x1="132" y1="0" x2="132" y2="56" class="rule" opacity="0.9"/>
  <g class="line-in" style="animation-delay: 3.15s;">
    <text x="116" y="42" text-anchor="end" class="mono" font-size="10.5" letter-spacing="0.06em">09–12</text>
    <text x="154" y="42" class="zh-muted" font-size="12.5">III. 时间的刻度</text>
    <text x="260" y="41.5" class="mono" font-size="10" letter-spacing="0.2em">/  THE MEASURE OF TIME</text>
  </g>"""
    return wrap_svg(56, "III. The Measure of Time (Lines 09-12)", common_css(t), body)


def build_s4(theme_name: str) -> str:
    t = THEMES[theme_name]
    body = f"""  <g class="line-in" style="animation-delay: 3.35s;">
    <text x="192" y="30" class="zh-muted" font-size="12.5">IV. 合</text>
    <text x="234" y="29.5" class="mono" font-size="10" letter-spacing="0.2em">/  THE COUPLET</text>
  </g>

  <!-- Indented couplet margin rule -->
  <line x1="170" y1="50" x2="170" y2="164" class="rule" opacity="0.9"/>

  <g class="line-in" style="animation-delay: 3.45s;">
    <text x="154" y="74" text-anchor="end" class="mono" font-size="10.5" letter-spacing="0.08em">13</text>
    <text x="192" y="75" class="en" font-size="19.5">So let these quiet commits mark the hours I keep,</text>
    <text x="192" y="98" class="zh" font-size="14.5">便让这些静默的提交，记下我守过的长夜，</text>
  </g>

  <g class="line-in" style="animation-delay: 3.70s;">
    <text x="154" y="135" text-anchor="end" class="mono" font-size="10.5" letter-spacing="0.08em">14</text>
    <text x="192" y="136" class="en" font-size="19.5">While code runs on long after cities sleep.</text>
    <text x="192" y="159" class="zh" font-size="14.5">当城市沉睡之后，代码仍在深处长流。</text>
  </g>"""
    return wrap_svg(184, "Sonnet Couplet (Lines 13-14)", common_css(t), body)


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
        delay=3.85,
        duration=1.15,
    )

    body = f"""  <!-- Delicate closing rule -->
  <line x1="358" y1="14" x2="462" y2="14" class="rule" opacity="0.95"/>

  <!-- Handwritten vector signature (Nolan Chen) -->
{sign_svg}

  <!-- Clickable personal site anchor -->
  <g class="line-in" style="animation-delay: 4.35s;">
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
