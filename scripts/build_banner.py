"""Build assets/banner.svg: the LinkedIn sky gradient with the me-daniel.com constellation.

Newsreader is subset to the banner's glyphs and inlined, because an SVG shown
through <img> can't load web fonts.

    uv run --with fonttools --with brotli python scripts/build_banner.py [path-to-website-repo]
"""

import base64
import io
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
WEBSITE = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT.parent / "website")
FONTS = WEBSITE / "public" / "fonts"

NAME = "Daniel Menzel"
LEAD = "Open models, tuned to run and put to the test"


def font_data_uri(file: str, text: str) -> str:
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga"]
    font = TTFont(FONTS / file)
    sub = subset.Subsetter(opts)
    sub.populate(text=text)
    sub.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    return "data:font/woff2;base64," + base64.b64encode(buf.getvalue()).decode()


regular = font_data_uri("newsreader-normal-latin.woff2", NAME)
italic = font_data_uri("newsreader-italic-latin.woff2", LEAD)

# Six points, one open line with a branch, like the LinkedIn banner. The hub winks.
P = [(40, 58), (330, 44), (640, 196), (830, 170), (968, 84), (1104, 226)]
EDGES = [(0, 1), (1, 2), (2, 3), (3, 4), (3, 5)]
HUB = 3

lines = "\n    ".join(
    f'<line x1="{P[a][0]}" y1="{P[a][1]}" x2="{P[b][0]}" y2="{P[b][1]}"/>' for a, b in EDGES
)
nodes = "\n    ".join(
    f'<circle class="n" cx="{x}" cy="{y}" r="{5.5 if i in (1,) else 4.5}"/>'
    for i, (x, y) in enumerate(P)
    if i != HUB
)
hx, hy = P[HUB]

svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 300" width="1200" height="300" role="img" aria-label="{NAME}: {LEAD}">
  <title>{NAME}</title>
  <defs>
    <style>
      @font-face {{ font-family: "NR"; font-weight: 500; src: url({regular}) format("woff2"); }}
      @font-face {{ font-family: "NR"; font-style: italic; src: url({italic}) format("woff2"); }}
      .name {{ font: 500 68px "NR", Newsreader, Georgia, serif; fill: #fff; letter-spacing: -.01em; }}
      .lead {{ font: italic 27px "NR", Newsreader, Georgia, serif; fill: #e6f8fc; }}
      .mono {{ font: 15px ui-monospace, "SF Mono", Menlo, Consolas, monospace; letter-spacing: .14em; fill: #dff4fa; }}
      .sky line {{ stroke: #fff; stroke-opacity: .7; stroke-width: 1.4; }}
      .n {{ fill: none; stroke: #fff; stroke-width: 1.6; }}
      .halo {{ fill: #fff; opacity: .35; filter: url(#blur); }}
      .wink {{ animation: wink 4.8s ease-in-out infinite; transform-origin: {hx}px {hy}px; }}
      @keyframes wink {{ 0%, 70%, 100% {{ opacity: .35; transform: scale(1); }} 82% {{ opacity: .95; transform: scale(1.5); }} }}
      @media (prefers-reduced-motion: reduce) {{ .wink {{ animation: none; }} }}
    </style>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2=".35">
      <stop offset="0" stop-color="#3c80ae"/>
      <stop offset=".55" stop-color="#4aa9cc"/>
      <stop offset="1" stop-color="#3bd6e8"/>
    </linearGradient>
    <radialGradient id="shade" cx=".18" cy=".75" r=".6">
      <stop offset="0" stop-color="#1e2630" stop-opacity=".35"/>
      <stop offset="1" stop-color="#1e2630" stop-opacity="0"/>
    </radialGradient>
    <filter id="cloud" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="26"/></filter>
    <filter id="blur" x="-200%" y="-200%" width="500%" height="500%"><feGaussianBlur stdDeviation="5"/></filter>
    <clipPath id="card"><rect width="1200" height="300" rx="18"/></clipPath>
  </defs>
  <g clip-path="url(#card)">
    <rect width="1200" height="300" fill="url(#bg)"/>
    <g fill="#fff" opacity=".09" filter="url(#cloud)">
      <ellipse cx="190" cy="80" rx="190" ry="70"/>
      <ellipse cx="560" cy="250" rx="220" ry="60"/>
      <ellipse cx="900" cy="60" rx="160" ry="55"/>
      <ellipse cx="1120" cy="280" rx="150" ry="60"/>
    </g>
    <rect width="1200" height="300" fill="url(#shade)"/>
  </g>
  <g class="sky">
    {lines}
    {nodes}
    <circle class="halo wink" cx="{hx}" cy="{hy}" r="9"/>
    <circle cx="{hx}" cy="{hy}" r="4.5" fill="#fff"/>
  </g>
  <text class="mono" x="64" y="128">AI ENGINEER · COGNITIVE SCIENCE</text>
  <text class="name" x="60" y="196">{NAME}</text>
  <text class="lead" x="62" y="244">{LEAD}</text>
  <text class="mono" x="1140" y="276" text-anchor="end" opacity=".85">me-daniel.com</text>
</svg>
"""

out = ROOT / "assets" / "banner.svg"
out.write_text(svg)
print(f"wrote {out} ({out.stat().st_size / 1024:.1f} KB)")
