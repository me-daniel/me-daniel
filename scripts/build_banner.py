"""Draw assets/banner-light.svg and assets/banner-dark.svg in the style of me-daniel.com.

Run: uv run --with playwright --with fonttools --with brotli python scripts/build_banner.py [site]
Colours and font come from the site. Set CHROME to a browser binary if Playwright has none of its own.
"""
import io
import os
import re
import sys
import urllib.request
from collections import defaultdict
from math import exp, hypot, pi, sin
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright

SITE = (sys.argv[1] if len(sys.argv) > 1 else "https://me-daniel.com").rstrip("/")
OUT = Path(__file__).resolve().parent.parent / "assets"
NAME, LEAD = "Daniel Menzel", ("Open models, compressed", "and then put to the test")
W, H, HY = 960, 300, 146  # size, height of the line
CX, R, WIDE = 790, 97, 25  # the ring: centre, radius, softness
ABOVE, BELOW = 5.8, 7.2  # distance between dots, finer above the line
WAVE = .75  # how far the lower half turns into water, 0 to 1
FRAMES, LOOP = 5, 14  # the water is drawn this many times and fades from one to the next, seconds for one round
FADE, END = 850, 936  # the line starts to fade inside the ring and ends just after it
TICK, FIRST, LAST = .06, 9, 27  # slogan: seconds per change, and the change at which the first and the last letter settle
SIGNS = "0123456789abcdefghijklmnopqrstuvwxyzABEFHKLNPRSTXYZ"

TONES = """() => {
  const e = document.querySelector('canvas[data-names]'), tone = n => { e.style.color = `var(--${n})`; return getComputedStyle(e).color; };
  return Object.fromEntries(['n0', 'n1', 'n2', 'n3', 'n4', 'ng', 'ink', 'soft'].map(n => [n, tone(n).match(/[\\d.]+/g).slice(0, 3).map(Number)]));
}"""


def noise(i, j):
    h = (i * 374761393 ^ j * 668265263) & 0xFFFFFFFF
    h = (h ^ h >> 13) * 1274126177 & 0xFFFFFFFF
    return (h ^ h >> 16) / 2**32


def bell(v):
    return exp(-v * v)


def clamp(v):
    return min(1, max(0, v))


def ring(x, y, n1, n2, grain):
    """Size and tone of a dot, as on the site: darker at the lower right, a few loose dots around."""
    d = hypot(x, y) or 1
    o = (d - R) / WIDE
    b, halo, side = bell(o), bell(o * .54), (x + abs(y) * .6) / (d * 1.2)
    f = n2**7 * .55 * halo * grain
    return .95 * b + f + (n1 - .5) * grain * .23 * halo, b * (.58 + .42 * o + .33 * side) + (n1 - .5) * grain * .3 * halo + f


def above():
    p = ABOVE
    for j in range(1, int(HY / p) + 1):
        for i in range(-int(CX / p), int((W - CX) / p) + 1):
            x, y = i * p, -(j - .35) * p
            s, t = ring(x, y, noise(i, j), noise(i + 977, j - 311), .8)
            yield CX + x, HY + y, p * (.09 + .85 * clamp(s)), t, s


def below(turn):
    """The lower half, broken up by waves. turn runs from 0 to 1 and ends where it began."""
    p, w = BELOW, turn * 2 * pi
    for j in range(1, int((H - 12 - HY) / p) + 1):
        y = (j - .1) * p
        z = y / (R + WIDE)
        shift = WAVE * (3 + 9 * z) * sin(j * 2.3 + .6 + w)
        for i in range(-int(CX / p), int((W - CX) / p) + 1):
            x, a, b = i * p, noise(i + 31, j + 57), noise(i - 411, j + 203)
            s, t = ring(x + shift, y, a, b, 1)
            crest = clamp(.5 + 1.2 * sin(x * .046 / (.6 + .5 * z) + sin(j * 2.3) * 3 + sin(x * .013 + j * .9) * 1.3 - w))
            s *= 1 - WAVE * (.3 + .48 * min(z, 1)) * (1 - crest)
            fade = clamp((1.2 - z) * 2.2)
            glow = bell(x / (R * (.5 + .22 * sin(j * 1.9)))) * crest * WAVE * (.7 - .2 * z) * fade
            far = bell(x / (R * 1.5)) * crest * WAVE * .3 * fade
            s = max(s, glow, far) - .02
            t = max(t * (1 - .15 * WAVE), glow * .9, far)
            yield CX + x, HY + y, p * (.09 + .85 * clamp(s)), round(clamp(t) * 5) / 5, s


def hexa(c):
    return "#%02x%02x%02x" % tuple(round(v) for v in c)


def outline(font, text, x, y, size):
    glyphs, cmap, k = font.getGlyphSet(), font.getBestCmap(), size / font["head"].unitsPerEm
    pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    for ch in text:
        g = glyphs[cmap[ord(ch)]]
        g.draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
        x += g.width * k
    return pen.getCommands()


def slogan(font, x, y, size, gap, ink, blue):
    """Every letter runs through random signs before it settles, from left to right. Without motion only the slogan is there."""
    glyphs, cmap, k = font.getGlyphSet(), font.getBestCmap(), size / font["head"].unitsPerEm
    wide = lambda ch: glyphs[cmap[ord(ch)]].width * k
    longest, used, runs, letters = max(map(len, LEAD)), set(), [], []
    for row, text in enumerate(LEAD):
        at = x
        for i, ch in enumerate(text):
            if ch != " ":
                end = round(FIRST + (LAST - FIRST) * i / (longest - 1)) + int(noise(i, row + 7) * 3)
                tick, last = int(noise(i + 50, row) * 4), ""
                near = sorted(SIGNS, key=lambda g: abs(wide(g) - wide(ch)))[:12]  # only signs that fit the place
                while tick < end:
                    hold = min(end - tick, 1 + int(noise(i * 31 + tick, row + 90) * 2))
                    fits = [g for g in near if g not in (last, ch)]
                    sign = fits[int(noise(i * 17 + tick, row * 5 + 3) * len(fits))]
                    used.add(sign)
                    runs.append(f'<use href="#{sign}" x="{at + (wide(ch) - wide(sign)) / 2:.1f}" y="{y + row * gap}" class="s h{hold} t{tick}"/>')
                    tick, last = tick + hold, sign
                letters.append(f'<path class="e t{end}" d="{outline(font, ch, at, y + row * gap, size)}"/>')
            at += wide(ch)
    signs = "".join(f'<path id="{g}" d="{outline(font, g, 0, 0, size)}"/>' for g in sorted(used))
    return f'<defs>{signs}</defs>\n  <g fill="{blue}">{"".join(runs)}</g>\n  <g fill="{ink}">{"".join(letters)}</g>'


def svg(c, font):
    ramp = [c[f"n{k}"] for k in range(5)]

    def tone(t):
        t = round(clamp(t) * 16) / 4
        k = min(3, int(t))
        return hexa([a + (b - a) * (t - k) for a, b in zip(ramp[k], ramp[k + 1])])

    def paths(dots):
        groups = defaultdict(list)
        for x, y, w, t, s in dots:
            if s > .075 and x < W - 4:
                groups[tone(t), round(w * 4) / 4].append(f"M{x:.1f} {y:.1f}h0")
        return "".join(f'<path stroke="{k}" stroke-width="{w:g}" d="{"".join(p)}"/>' for (k, w), p in sorted(groups.items()))

    step = LOOP / FRAMES
    water = "\n    ".join(f'<g class="w" style="animation-delay:{(k - 1) * step - (LOOP if k > 1 else 0):.2f}s">{paths(below(k / FRAMES))}</g>' for k in range(FRAMES))
    up, full, down = 80 / FRAMES, 120 / FRAMES, 200 / FRAMES
    line = hexa(c["ng"])
    ticks = " ".join(f".t{k} {{ animation-delay: {.1 + k * TICK:.2f}s }}" for k in range(LAST + 3))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{NAME}. {' '.join(LEAD)}">
  <title>{NAME}</title>
  <style>
    .w + .w, .s {{ opacity: 0 }}
    @media (prefers-reduced-motion: no-preference) {{
      .w {{ animation: w {LOOP}s linear infinite }}
      .r {{ animation: in 1.6s .5s ease-out backwards }}
      .s {{ animation: s {TICK}s step-end }} .h2 {{ animation-duration: {2 * TICK:g}s }}
      .e {{ animation: in 1ms step-end backwards }}
      {ticks}
      .l {{ animation: draw 1.3s ease-in-out backwards }}
    }}
    @keyframes w {{ 0%, {down:g}%, 100% {{ opacity: 0 }} {up:g}%, {full:g}% {{ opacity: 1 }} }}
    @keyframes s {{ from, to {{ opacity: 1 }} }}
    @keyframes in {{ from {{ opacity: 0 }} }}
    @keyframes draw {{ from {{ transform: translateX(15px) scaleX(0) }} to {{ transform: translateX(0) scaleX(1) }} }}
  </style>
  <linearGradient id="fade" gradientUnits="userSpaceOnUse" x1="{FADE}" x2="{END}" y1="0" y2="0"><stop stop-color="{line}"/><stop offset="1" stop-color="{line}" stop-opacity="0"/></linearGradient>
  <g class="r" stroke-linecap="round">
    {paths(above())}
    {water}
  </g>
  <circle fill="none" stroke="{line}" stroke-width="2" cx="8" cy="{HY}" r="7"/>
  <path class="l" fill="url(#fade)" d="M15 {HY - 1}H{END}v2H15z"/>
  <path fill="{hexa(c['ink'])}" d="{outline(font, NAME, 27, HY - 24, 76)}"/>
  {slogan(font, 30, HY + 48, 32, 39, hexa(c['soft']), line)}
</svg>
"""


font = TTFont(io.BytesIO(urllib.request.urlopen(f"{SITE}/fonts/marcellus-latin.woff2").read()))
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get("CHROME"))
    for scheme in ("light", "dark"):
        page = browser.new_page(color_scheme=scheme)
        page.goto(f"{SITE}/projects/")
        f = OUT / f"banner-{scheme}.svg"
        f.write_text(svg(page.evaluate(TONES), font))
        print(f"wrote {f.name} ({f.stat().st_size / 1024:.0f} KB)")
    browser.close()
