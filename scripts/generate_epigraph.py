#!/usr/bin/env python3
"""Generate monochrome minimalist calligraphic epigraph banner SVGs (Light/Dark).

Uses the exact same Antonella script font as 'Made by Night' converted to pure
inline SVG <path> outlines (zero external font URLs, zero <script>).
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_minimal_white as g

ROOT = Path(__file__).resolve().parent.parent
OUT_ASSETS = ROOT / "assets"
OUT_THEME = ROOT / "themes" / "minimal-white" / "assets"

WIDTH = 820
HEIGHT = 216

LINE_1 = "I believe every unfinished dream glows softly on silicon shores,"
LINE_2 = "and every joy and sorrow echoes deep within the nebula."

PALETTES = {
    "light": {
        "ink": "#111827",
        "sub": "#52525B",
        "muted": "#A1A1AA",
        "dust": "#D4D4D8",
        "border": "#E5E7EB",
        "stroke_w": 0.42,
    },
    "dark": {
        "ink": "#F3F4F6",
        "sub": "#9CA3AF",
        "muted": "#6E7681",
        "dust": "#30363D",
        "border": "#262C36",
        "stroke_w": 0.24,
    },
}


def build_epigraph(mode: str, l1_data, l2_data) -> str:
    p = PALETTES[mode]
    p1, w1, h1, b1 = l1_data
    p2, w2, h2, b2 = l2_data

    # Generous centered typography with serene vertical rhythm
    x1 = (WIDTH - w1) / 2
    x2 = (WIDTH - w2) / 2
    baseline_1 = 96.0
    baseline_2 = 148.0
    y1 = baseline_1 - b1
    y2 = baseline_2 - b2

    def render_line(paths: list[str], tx: float, ty: float, start_delay: float, step: float, dur: float) -> str:
        out = [f'<g transform="translate({tx:.2f}, {ty:.2f})" class="ink-path">']
        for idx, d in enumerate(paths):
            delay = start_delay + idx * step
            out.append(
                f'  <path d="{d}" fill="{p["ink"]}" stroke="{p["ink"]}" stroke-width="{p["stroke_w"]:.2f}" '
                f'stroke-linejoin="round" stroke-linecap="round" pathLength="100" '
                f'style="animation: pen-draw {dur:.2f}s cubic-bezier(0.32, 0.08, 0.24, 1) {delay:.2f}s both, '
                f'ink-fill 0.55s ease-out {delay + dur * 0.5:.2f}s both;"/>'
            )
        out.append("</g>")
        return "\n".join(out)

    line1_svg = render_line(p1, x1, y1, start_delay=0.18, step=0.014, dur=0.72)
    line2_svg = render_line(p2, x2, y2, start_delay=0.92, step=0.014, dur=0.72)

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" role="img" aria-labelledby="epi-title-{mode} epi-desc-{mode}">
  <title id="epi-title-{mode}">Epigraph — Silicon &amp; Nebula</title>
  <desc id="epi-desc-{mode}">{LINE_1} {LINE_2}</desc>
  <defs>
    <style>
      .mono {{
        font-family: {g.MONO};
        fill: {p['muted']};
      }}
      .ink-path path {{
        stroke-dasharray: 100;
        stroke-dashoffset: 100;
        fill-opacity: 0;
      }}
      .fade-soft {{
        opacity: 0;
        animation: fade-in 1.2s ease-out both;
      }}
      .tw-a {{ animation: twinkle 5.8s ease-in-out infinite; }}
      .tw-b {{ animation: twinkle 7.4s ease-in-out 1.6s infinite; }}
      .tw-c {{ animation: twinkle 6.5s ease-in-out 0.9s infinite; }}
      @keyframes pen-draw {{
        from {{ stroke-dashoffset: 100; }}
        to {{ stroke-dashoffset: 0; }}
      }}
      @keyframes ink-fill {{
        from {{ fill-opacity: 0; }}
        to {{ fill-opacity: 1; }}
      }}
      @keyframes fade-in {{
        from {{ opacity: 0; }}
        to {{ opacity: 1; }}
      }}
      @keyframes twinkle {{
        0%, 100% {{ opacity: 0.28; }}
        50% {{ opacity: 0.95; }}
      }}
    </style>
  </defs>

  <!-- Minimal hairline stationery frame (transparent interior) -->
  <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{HEIGHT - 1}" rx="16" fill="none" stroke="{p['border']}" stroke-width="1"/>

  <!-- Whisper-fine monochrome celestial specks -->
  <g fill="{p['dust']}">
    <circle cx="58" cy="48" r="0.9"/>
    <circle cx="116" cy="174" r="0.75"/>
    <circle cx="204" cy="36" r="0.7"/>
    <circle cx="628" cy="34" r="0.8"/>
    <circle cx="718" cy="172" r="0.75"/>
    <circle cx="764" cy="54" r="0.95"/>
    <circle cx="44" cy="136" r="0.7"/>
    <circle cx="776" cy="128" r="0.75"/>
  </g>

  <!-- Sparse twinkling 4-point monochrome stars -->
  <g fill="{p['muted']}">
    <path d="M 94 42 L 94.9 45.1 L 98 46 L 94.9 46.9 L 94 50 L 93.1 46.9 L 90 46 L 93.1 45.1 Z" class="tw-a"/>
    <path d="M 738 158 L 738.8 160.7 L 741.5 161.5 L 738.8 162.3 L 738 165 L 737.2 162.3 L 734.5 161.5 L 737.2 160.7 Z" class="tw-b"/>
    <circle cx="744" cy="44" r="1.15" class="tw-c"/>
    <circle cx="76" cy="166" r="1.05" class="tw-a"/>
  </g>

  <!-- Minimal top ornament -->
  <g class="fade-soft" style="animation-delay: 0.10s;">
    <line x1="366" y1="42" x2="401" y2="42" stroke="{p['border']}" stroke-width="0.9"/>
    <path d="M 410 37.5 L 411.0 41.0 L 414.5 42 L 411.0 43.0 L 410 46.5 L 409.0 43.0 L 405.5 42 L 409.0 41.0 Z"
          fill="{p['muted']}"/>
    <line x1="419" y1="42" x2="454" y2="42" stroke="{p['border']}" stroke-width="0.9"/>
  </g>

  <!-- Calligraphic English epigraph (Antonella pure vector paths) -->
{line1_svg}
{line2_svg}

  <!-- Minimal epigraph label -->
  <g class="fade-soft" style="animation-delay: 1.85s;">
    <text x="410" y="186" text-anchor="middle" class="mono" font-size="8.6" letter-spacing="0.26em">EPIGRAPH · SILICON &amp; NEBULA</text>
  </g>
</svg>
"""
    return svg


def main() -> None:
    # Balance cap height carefully so both lines sit comfortably inside 820px (~635px / ~565px)
    l1_data = g.text_to_svg_paths(g.TITLE_FONT, LINE_1, target_cap_height=28.5, tracking=0.008)
    l2_data = g.text_to_svg_paths(g.TITLE_FONT, LINE_2, target_cap_height=28.5, tracking=0.008)
    print(f"L1 size: {l1_data[1]:.1f} x {l1_data[2]:.1f} | L2 size: {l2_data[1]:.1f} x {l2_data[2]:.1f}")

    OUT_ASSETS.mkdir(parents=True, exist_ok=True)
    OUT_THEME.mkdir(parents=True, exist_ok=True)
    for mode in ("light", "dark"):
        content = build_epigraph(mode, l1_data, l2_data)
        p_theme = OUT_THEME / f"epigraph-banner-{mode}.svg"
        p_root = OUT_ASSETS / f"epigraph-banner-{mode}.svg"
        p_theme.write_text(content, encoding="utf-8")
        shutil.copy2(p_theme, p_root)
        print(f"Wrote {p_root.name} ({len(content)} bytes)")


if __name__ == "__main__":
    main()
