#!/usr/bin/env python3
"""Reframe raw lowlighter/metrics isocalendar SVG into the 820px sonnet grid.

Pure Python stdlib (no third-party packages required on GitHub Actions runners).
- Strips redundant 'Contributions calendar' heading and <foreignObject> wrapper
- Replaces GitHub green fills with exact architectural monochrome hex values
- Aligns the 3D sculpture and minimal tabular stats to the x=132 / x=154 grid
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

WIDTH = 820
HEIGHT = 278

PALETTES = {
    "light": {
        "ink": "#111827",
        "sub": "#52525B",
        "muted": "#A1A1AA",
        "rule": "#E5E7EB",
        "c0": "#F4F4F5",
        "c1": "#D4D4D8",
        "c2": "#A1A1AA",
        "c3": "#52525B",
        "c4": "#18181B",
    },
    "dark": {
        "ink": "#F3F4F6",
        "sub": "#9CA3AF",
        "muted": "#484F58",
        "rule": "#262C36",
        "c0": "#161B22",
        "c1": "#262C36",
        "c2": "#484F58",
        "c3": "#8B949E",
        "c4": "#E6EDF3",
    },
}

GREEN_MAP_KEYS = {
    "#ebedf0": "c0",
    "#9be9a8": "c1",
    "#40c463": "c2",
    "#30a14e": "c3",
    "#216e39": "c4",
    "#161b22": "c0",
    "#0e4429": "c1",
    "#006d32": "c2",
    "#26a641": "c3",
    "#39d353": "c4",
}

MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"


def replace_greens(svg_fragment: str, palette: dict[str, str]) -> str:
    def _sub(match: re.Match[str]) -> str:
        hex_val = match.group(1).lower()
        key = GREEN_MAP_KEYS.get(hex_val)
        return f'fill="{palette[key]}"' if key else match.group(0)

    return re.sub(r'fill="(#[0-9a-fA-F]{6})"', _sub, svg_fragment)


def extract_stat(raw: str, pattern: str, default: str = "—") -> str:
    m = re.search(pattern, raw)
    return m.group(1).strip() if m else default


def reframe(raw_svg: str, mode: str) -> str:
    p = PALETTES[mode]

    # Locate embedded isocalendar <svg ... viewBox="0,0 480,270">...</svg>
    m = re.search(r'<svg[^>]*viewBox="0,0 480,270"[^>]*>(.*)</svg>', raw_svg, re.S)
    if not m:
        raise ValueError("Could not find embedded isocalendar SVG (viewBox='0,0 480,270').")

    iso_inner = m.group(1)
    # Trim anything after the closing </svg> of the inner isocalendar element
    iso_end = iso_inner.find("</svg>")
    if iso_end != -1:
        iso_inner = iso_inner[:iso_end]

    # Extract filters & sculpture body, rewrite inline green fills to monochrome
    iso_inner = replace_greens(iso_inner, p)
    # Namespace filter IDs so light/dark inline previews never collide
    for fid in ("brightness1", "brightness2"):
        iso_inner = iso_inner.replace(f'id="{fid}"', f'id="{fid}-{mode}"')
        iso_inner = iso_inner.replace(f"url(#{fid})", f"url(#{fid}-{mode})")

    # Extract real metrics stats
    best_streak = extract_stat(raw_svg, r"Best streak\s+([^<]+)")
    highest_day = extract_stat(raw_svg, r"Highest in a day at\s+([^<]+)")
    avg_day = extract_stat(raw_svg, r"Average per day at\s+([^<]+)")

    # Format cleanly (e.g. "11 days" -> "11d", "~1.01" -> "~1.01 / day")
    best_label = best_streak.upper()
    peak_label = f"{highest_day} COMMITS" if highest_day.isdigit() else highest_day.upper()
    avg_label = f"{avg_day} / DAY"

    # Compose cohesive 820x278 pure SVG matching the sonnet x=132 / x=154 grid
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" role="img" aria-label="III. The Measure of Time — 3D Isometric Contribution Calendar">
  <title>III. The Measure of Time — 3D Isometric Contribution Calendar</title>
  <defs>
    <style>
      .mono {{
        font-family: {MONO};
      }}
      .fade-in {{
        opacity: 0;
        animation: reveal 0.9s cubic-bezier(0.22, 1, 0.36, 1) 0.15s both;
      }}
      @keyframes reveal {{
        from {{ opacity: 0; transform: translateY(4px); }}
        to {{ opacity: 1; transform: translateY(0); }}
      }}
    </style>
  </defs>

  <!-- Continuous sonnet margin hairline (x=132) -->
  <line x1="132" y1="0" x2="132" y2="{HEIGHT}" stroke="{p['rule']}" stroke-width="0.85" opacity="0.9"/>

  <!-- 3D monochrome isometric sculpture aligned cleanly inside x=154..720 -->
  <g class="fade-in">
    <svg x="148" y="2" width="576" height="272" viewBox="0 12 480 258" preserveAspectRatio="xMidYMid meet">
      {iso_inner}
    </svg>

    <!-- Quiet editorial stats tucked inside the upper-right negative space -->
    <g text-anchor="end">
      <text x="720" y="34" class="mono" font-size="9.5" letter-spacing="0.2em" fill="{p['muted']}">BEST STREAK</text>
      <text x="720" y="53" class="mono" font-size="13" font-weight="500" letter-spacing="0.06em" fill="{p['ink']}">{best_label}</text>

      <line x1="646" y1="67" x2="720" y2="67" stroke="{p['rule']}" stroke-width="0.75"/>

      <text x="720" y="86" class="mono" font-size="9.5" letter-spacing="0.2em" fill="{p['muted']}">PEAK DAY</text>
      <text x="720" y="105" class="mono" font-size="13" font-weight="500" letter-spacing="0.06em" fill="{p['ink']}">{peak_label}</text>

      <line x1="646" y1="119" x2="720" y2="119" stroke="{p['rule']}" stroke-width="0.75"/>

      <text x="720" y="138" class="mono" font-size="9.5" letter-spacing="0.2em" fill="{p['muted']}">AVERAGE</text>
      <text x="720" y="157" class="mono" font-size="13" font-weight="500" letter-spacing="0.06em" fill="{p['ink']}">{avg_label}</text>
    </g>

    <!-- Minimal monochrome scale legend in lower-left negative space -->
    <g transform="translate(154, 240)">
      <text x="0" y="7" class="mono" font-size="9" letter-spacing="0.18em" fill="{p['muted']}">LESS</text>
      <rect x="34" y="0" width="7.5" height="7.5" rx="1.2" fill="{p['c0']}" stroke="{p['rule']}" stroke-width="0.5"/>
      <rect x="44.5" y="0" width="7.5" height="7.5" rx="1.2" fill="{p['c1']}"/>
      <rect x="55" y="0" width="7.5" height="7.5" rx="1.2" fill="{p['c2']}"/>
      <rect x="65.5" y="0" width="7.5" height="7.5" rx="1.2" fill="{p['c3']}"/>
      <rect x="76" y="0" width="7.5" height="7.5" rx="1.2" fill="{p['c4']}"/>
      <text x="90" y="7" class="mono" font-size="9" letter-spacing="0.18em" fill="{p['muted']}">MORE</text>
    </g>
  </g>
</svg>
"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--mode", required=True, choices=("light", "dark"))
    args = parser.parse_args()

    raw = args.input.read_text(encoding="utf-8")
    out = reframe(raw, args.mode)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(out, encoding="utf-8")
    print(f"Reframed {args.output} ({len(out)} bytes, mode={args.mode})")


if __name__ == "__main__":
    main()
