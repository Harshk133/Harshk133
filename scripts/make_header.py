"""Builds assets/header.svg for the GitHub profile README.

Run: python scripts/make_header.py <portrait.png> <HostGrotesk.woff2> <AtkinsonMono.woff2> assets/header.svg
(the fonts are the Latin woff2 files of Host Grotesk and Atkinson Hyperlegible Mono)

The portrait as an ordered (Bayer 8x8) dither in the portfolio's Console
tones, with a lens that drifts over the face and shows the photograph.
Fonts are embedded so the SVG renders the same inside GitHub's <img>.
"""
import base64, io, sys
from PIL import Image, ImageOps

PHOTO, HOST, MONO, OUT = sys.argv[1:5]

# Console graphite tones (same values as the portfolio tokens)
PAPER, PAPER3, RULE = "#0d1013", "#06080b", "#2d3135"
INK, INK2, DIM, COOL = "#eceff2", "#c3c8cc", "#9da2a8", "#6ebcfc"
LOW, HIGH = (0x06, 0x08, 0x0B), (0xC3, 0xC8, 0xCC)
LENS_LOW, LENS_HIGH = (0x06, 0x08, 0x0B), (0xEC, 0xEF, 0xF2)

W, H = 1200, 400
PX, PY, PW, PH = 700, 24, 476, 352  # portrait slot
SCALE = 2                            # render images at 2x for retina
CELL = 4                             # dither cell, in 2x pixels

src = Image.open(PHOTO).convert("L")
# crop to the slot's ratio, keeping the face
ratio = PW / PH
cw, ch = src.width, round(src.width / ratio)
top = 20
src = src.crop((0, top, cw, top + ch))
full = src.resize((PW * SCALE, PH * SCALE), Image.LANCZOS)
full = ImageOps.autocontrast(full, cutoff=1)

# ordered dither on a coarse grid, then nearest-neighbour up
bayer = [[0, 48, 12, 60, 3, 51, 15, 63], [32, 16, 44, 28, 35, 19, 47, 31],
         [8, 56, 4, 52, 11, 59, 7, 55], [40, 24, 36, 20, 43, 27, 39, 23],
         [2, 50, 14, 62, 1, 49, 13, 61], [34, 18, 46, 30, 33, 17, 45, 29],
         [10, 58, 6, 54, 9, 57, 5, 53], [42, 26, 38, 22, 41, 25, 37, 21]]
gw, gh = full.width // CELL, full.height // CELL
grid = full.resize((gw, gh), Image.BOX)
dith = Image.new("P", (gw, gh))
dith.putpalette(list(LOW) + list(HIGH))
gp, dp = grid.load(), dith.load()
for y in range(gh):
    for x in range(gw):
        t = (bayer[y % 8][x % 8] + 0.5) / 64
        dp[x, y] = 1 if gp[x, y] / 255 > t else 0
dith = dith.resize((full.width, full.height), Image.NEAREST)

def b64(img, fmt, **kw):
    buf = io.BytesIO(); img.save(buf, fmt, **kw)
    return base64.b64encode(buf.getvalue()).decode()

dith_uri = "data:image/png;base64," + b64(dith, "PNG", optimize=True)
lens = ImageOps.colorize(full, LENS_LOW, LENS_HIGH)
lens_uri = "data:image/jpeg;base64," + b64(lens, "JPEG", quality=72, optimize=True)
font = lambda p: base64.b64encode(open(p, "rb").read()).decode()

# where the face sits, in SVG coordinates, and the lens's path around it
fx, fy = PX + 0.575 * PW, PY + 0.42 * PH
DX, DY = [0, -96, 44, 72, -40, 0], [0, 52, 84, -24, -46, 0]
xs = "; ".join(f"{fx + d:.1f}" for d in DX)
ys = "; ".join(f"{fy + d:.1f}" for d in DY)
kt = "0; 0.22; 0.44; 0.66; 0.84; 1"
ks = "; ".join(["0.65 0 0.35 1"] * 5)

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t d">
<title id="t">Harsh Kale</title>
<desc id="d">Harsh Kale, programmer, YouTuber and chess player from Latur. His portrait is drawn as an ordered dither; a lens drifts across it and shows the photograph.</desc>
<style>
@font-face {{ font-family: "Host Grotesk"; font-weight: 300 800; src: url(data:font/woff2;base64,{font(HOST)}) format("woff2"); }}
@font-face {{ font-family: "Atkinson Mono"; font-weight: 200 800; src: url(data:font/woff2;base64,{font(MONO)}) format("woff2"); }}
.name {{ font: 500 76px "Host Grotesk", system-ui, sans-serif; letter-spacing: -2.3px; fill: {INK}; }}
.line {{ font: 400 24px "Host Grotesk", system-ui, sans-serif; fill: {INK2}; }}
.meta {{ font: 400 17px "Atkinson Mono", ui-monospace, monospace; fill: {COOL}; }}
.place {{ font: 400 16px "Host Grotesk", system-ui, sans-serif; fill: {DIM}; }}
.still {{ display: none; }}
@media (prefers-reduced-motion: reduce) {{ .moving {{ display: none; }} .still {{ display: inline; }} }}
</style>
<defs>
  <clipPath id="slot"><rect x="{PX}" y="{PY}" width="{PW}" height="{PH}" rx="10"/></clipPath>
  <pattern id="photo" patternUnits="userSpaceOnUse" x="{PX}" y="{PY}" width="{PW}" height="{PH}">
    <image width="{PW}" height="{PH}" href="{lens_uri}" xlink:href="{lens_uri}"/>
  </pattern>
</defs>
<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="16" fill="{PAPER}" stroke="{RULE}"/>
<text class="name" x="56" y="154">Harsh Kale</text>
<text class="line" x="58" y="200">Programmer, YouTuber and chess player</text>
<text class="meta" x="58" y="274">Open source contributor, Google ADK</text>
<text class="meta" x="58" y="302">Co-Tech Lead, GDG On Campus</text>
<text class="place" x="58" y="352">Latur, Maharashtra, India</text>
<g clip-path="url(#slot)">
  <rect x="{PX}" y="{PY}" width="{PW}" height="{PH}" fill="{PAPER3}"/>
  <image x="{PX}" y="{PY}" width="{PW}" height="{PH}" href="{dith_uri}" xlink:href="{dith_uri}" style="image-rendering: pixelated"/>
  <circle class="moving" r="92" cx="{fx:.1f}" cy="{fy:.1f}" fill="url(#photo)" stroke="#484e54">
    <animate attributeName="cx" dur="16s" repeatCount="indefinite" values="{xs}" keyTimes="{kt}" calcMode="spline" keySplines="{ks}"/>
    <animate attributeName="cy" dur="16s" repeatCount="indefinite" values="{ys}" keyTimes="{kt}" calcMode="spline" keySplines="{ks}"/>
  </circle>
  <circle class="still" r="92" cx="{fx:.1f}" cy="{fy:.1f}" fill="url(#photo)" stroke="#484e54"/>
</g>
<rect x="{PX+0.5}" y="{PY+0.5}" width="{PW-1}" height="{PH-1}" rx="10" fill="none" stroke="{RULE}"/>
</svg>
'''
open(OUT, "w", encoding="utf8").write(svg)
print(f"{OUT}: {len(svg)//1024} KB, dither {gw}x{gh} cells")
