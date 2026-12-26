"""Builds the animated SVGs used by the profile README.

Run:  pip install pillow fonttools brotli uharfbuzz && python scripts/build_assets.py

Everything is drawn in dots, on the same graphite palette as the portfolio.
Each picture comes in two sizes: a wide one, and a "-m" one for phones.
GitHub shows SVGs through <img>, so there are no scripts or outside files here:
lettering is drawn as outlines and all motion is CSS.
"""
import base64, io, json, math, random
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image, ImageDraw

HERE = Path(__file__).parent
SRC, OUT = HERE / "source", HERE.parent / "assets"
OUT.mkdir(exist_ok=True)

PAPER, RULE = "#0d1013", "#2d3135"
INK, INK2, DIM, OFF = "#eceff2", "#c3c8cc", "#9da2a8", "#262c31"
COOL, AMBER = "#6ebcfc", "#f7b83d"
EASE = "cubic-bezier(.16,1,.3,1)"
R = random.Random(133)


# ---------------------------------------------------------------- helpers
FONTS = {}


def letters(t, x, y, size, font="host", weight=400, spacing=0, anchor="start"):
    """Text as an SVG path, shaped with kerning, so it never waits for a font."""
    if (font, weight) not in FONTS:
        f = TTFont(SRC / f"{font}.woff2"); f = instantiateVariableFont(f, {"wght": weight}); f.flavor = None
        b = io.BytesIO(); f.save(b); FONTS[font, weight] = hb.Font(hb.Face(b.getvalue())), f.getGlyphSet(), f.getGlyphOrder()
    f, glyphs, order = FONTS[font, weight]; k = size / f.face.upem
    buf = hb.Buffer(); buf.add_str(t); buf.guess_segment_properties()
    hb.shape(f, buf, {"kern": True, "liga": not spacing})
    at_x, d = 0, SVGPathPen(glyphs, lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    width = sum(p.x_advance * k + spacing for p in buf.glyph_positions) - spacing
    x -= {"start": 0, "middle": width / 2, "end": width}[anchor]
    for g, p in zip(buf.glyph_infos, buf.glyph_positions):
        glyphs[order[g.codepoint]].draw(TransformPen(d, (k, 0, 0, -k, x + at_x + p.x_offset * k, y - p.y_offset * k)))
        at_x += p.x_advance * k + spacing
    return f'<path d="{d.getCommands()}"'


def text(t, x, y, size, fill, font="host", weight=400, spacing=0, anchor="start", cls=""):
    c = f' class="{cls}"' if cls else ""
    return letters(t, x, y, size, font, weight, spacing, anchor) + f' fill="{fill}"{c}/>'


def page(name, w, h, title, body, css="", defs="", gap=0):
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h+gap}" width="{w}" height="{h+gap}" role="img" aria-label="{title}">
<style>{css}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<defs><clipPath id="card"><rect width="{w}" height="{h}" rx="16"/></clipPath>{defs}</defs>
<g clip-path="url(#card)"><rect width="{w}" height="{h}" fill="{PAPER}"/>
{body}
</g><rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="15.5" fill="none" stroke="{RULE}"/>
</svg>'''
    (OUT / f"{name}.svg").write_text(svg, encoding="utf8")
    print(f"{name}.svg  {len(svg)//1024} KB")


def dots(points, color, r=3.2, extra=""):
    """Many dots as one path: zero-length strokes with round caps."""
    d = "".join(f"M{x:g} {y:g}h0" for x, y in points)
    return f'<path d="{d}" stroke="{color}" stroke-width="{r*2:g}" stroke-linecap="round" fill="none" {extra}/>'


# ---------------------------------------------------------------- portrait
GW, GH = 238, 176  # dither cells
SIL = [(0, 668), (130, 625), (262, 585), (320, 510), (325, 480), (312, 430), (290, 385), (262, 360), (235, 330),
       (230, 280), (243, 240), (232, 180), (240, 120), (285, 70), (340, 30), (400, 0), (560, 0), (600, 60),
       (632, 110), (645, 165), (700, 195), (702, 225), (690, 272), (655, 285), (655, 340), (640, 400), (615, 440),
       (592, 485), (605, 510), (640, 552), (700, 570), (750, 595), (850, 615), (952, 655), (952, 704), (0, 704)]
LENS = [[(414, 168), (440, 159), (500, 157), (526, 167), (534, 195), (523, 232), (490, 249), (455, 244), (427, 230), (414, 200)],
        [(576, 182), (600, 174), (640, 182), (672, 194), (688, 216), (686, 258), (660, 266), (622, 258), (592, 233), (578, 205)]]


def portrait():
    im = Image.open(SRC / "portrait-dots.png").convert("L").resize((GW, GH), Image.NEAREST)
    mask = Image.new("L", (GW * 4, GH * 4)); ImageDraw.Draw(mask).polygon(SIL, fill=255)
    mask = mask.resize((GW, GH), Image.BOX)
    p, m = im.load(), mask.load()
    me, back = [], []
    for y in range(GH):
        for x in range(GW):
            if p[x, y] > 90:
                if m[x, y] <= 127:
                    back.append((x, y))
                elif R.random() < x / 46:  # the left shoulder breaks up into dust
                    me.append((x, y))
    return me, back


def layer(cells, rgb, k=3):
    im = Image.new("P", (GW * k, GH * k), 0); im.putpalette([0, 0, 0, *rgb])
    px = im.load()
    for x, y in cells:
        for a in range(k):
            for b in range(k):
                px[x * k + a, y * k + b] = 1
    b = io.BytesIO(); im.save(b, "PNG", transparency=0, bits=1, optimize=True)
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def hero(mobile):
    me, back = portrait()
    W, H = (600, 752) if mobile else (1200, 528)
    pw, ph = (600, 600 * GH / GW) if mobile else (714, 528)
    px, py = W - pw, H - ph
    s = pw / (GW * 4)  # silhouette units to picture units
    img = lambda uri, extra="": f'<image x="{px:g}" y="{py:g}" width="{pw:g}" height="{ph:g}" href="{uri}" {extra}/>'

    # The portrait arrives as dust: 6 bands from left to right, 4 random clouds in each.
    BANDS, CLOUDS = 6, 4
    groups = [[[] for _ in range(CLOUDS)] for _ in range(BANDS)]
    for x, y in me:
        b = min(BANDS - 1, max(0, int((x + R.uniform(-22, 22)) / GW * BANDS)))
        groups[b][R.randrange(CLOUDS)].append((x, y))
    css, art = "", ""
    n = 0
    for b in range(BANDS):
        for c in range(CLOUDS):
            dx, dy = R.uniform(120, 420), R.uniform(-170, 170)
            css += f".p{n}{{--x:{dx:.0f}px;--y:{dy:.0f}px;animation-delay:{.15 + b*.13 + c*.07:.2f}s}}"
            art += img(layer(groups[b][c], (0xC3, 0xC8, 0xCC)), f'class="p p{n}"')
            n += 1

    # What the sunglasses see: code, scrolling past.
    k = pw / GW
    lens = "".join('<polygon points="' + " ".join(f"{px+x*s:.1f},{py+y*s:.1f}" for x, y in q) + '"/>' for q in LENS)
    rows, amber, cool = 36, [], []
    lx, ly = px + 414 * s, py + 157 * s
    for r in range(rows):
        row = random.Random(r % (rows // 2) + 7)
        x = row.choice([0, 2, 4, 4, 6]); first = True
        while x < 70 and row.random() > .12:
            run = row.randint(3, 9)
            (cool if first else amber).extend((lx + (x + i) * k, ly + r * 2.6 * k) for i in range(run))
            x += run + 2; first = False
    scroll = rows / 2 * 2.6 * k

    role, l1, l2 = "Programmer, YouTuber and chess player", "Open source contributor, Google ADK", "Co-Tech Lead, GDG On Campus"
    if mobile:
        words = (f'<g clip-path="url(#l1)">{text("Harsh Kale", 36, 132, 112, INK, weight=500, spacing=-5, cls="rise")}</g>'
                 + text(role, 40, 186, 27, INK2, cls="in d1") + text(l1, 40, 234, 21, COOL, "mono", cls="in d2") + text(l2, 40, 264, 21, COOL, "mono", cls="in d2"))
        defs = '<clipPath id="l1"><rect x="0" y="30" width="600" height="130"/></clipPath>'
    else:
        words = (f'<g clip-path="url(#l1)">{text("Harsh", 48, 182, 176, INK, weight=500, spacing=-8.5, cls="rise")}</g>'
                 f'<g clip-path="url(#l2)">{text("Kale", 48, 336, 176, INK, weight=500, spacing=-8.5, cls="rise r2")}</g>'
                 + text(role, 58, 394, 25, INK2, cls="in d1") + text(l1, 58, 440, 18, COOL, "mono", cls="in d2") + text(l2, 58, 466, 18, COOL, "mono", cls="in d2"))
        defs = '<clipPath id="l1"><rect y="30" width="640" height="162"/></clipPath><clipPath id="l2"><rect y="192" width="640" height="154"/></clipPath>'

    defs += f'''<clipPath id="lens">{lens}</clipPath>
<radialGradient id="fg" cx=".56" cy=".42" r=".5"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#000"/></radialGradient>
<mask id="fade"><rect x="{px:g}" y="{py:g}" width="{pw:g}" height="{ph:g}" fill="url(#fg)"/></mask>
<linearGradient id="beam"><stop offset="0" stop-color="#000"/><stop offset=".5" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient>
<mask id="sweep"><rect class="beam" x="{px-220:g}" y="0" width="220" height="{H}" fill="url(#beam)"/></mask>'''
    css += f'''
.p{{animation:dust 1.5s {EASE} backwards}}
@keyframes dust{{from{{transform:translate(var(--x),var(--y));opacity:0}}40%{{opacity:.7}}}}
.rise{{animation:rise 1s {EASE} .1s backwards}}.r2{{animation-delay:.22s}}
@keyframes rise{{from{{transform:translateY(170px)}}}}
.in{{animation:in .9s {EASE} backwards}}.d1{{animation-delay:.6s}}.d2{{animation-delay:.75s}}.d3{{animation-delay:1.7s}}
@keyframes in{{from{{opacity:0;transform:translateY(16px)}}}}
.back{{animation:show 2s ease-out 1s backwards}}@keyframes show{{from{{opacity:0}}}}
.beam{{animation:beam 9s cubic-bezier(.4,0,.2,1) 2.6s infinite}}
@keyframes beam{{0%{{transform:none}}32%,100%{{transform:translateX({pw+240:g}px)}}}}
.code{{animation:code 14s linear infinite}}@keyframes code{{to{{transform:translateY({-scroll:.2f}px)}}}}'''
    body = f'''<g mask="url(#fade)"><g class="back" opacity=".34">{img(layer(back, (0x3a, 0x77, 0xa8)))}</g></g>
{art}
<g mask="url(#sweep)">{img(layer(me, (0xF7, 0xB8, 0x3D)))}</g>
<g clip-path="url(#lens)"><g class="in d3"><g class="code">{dots(cool, COOL, k*.42)}{dots(amber, AMBER, k*.42)}</g></g></g>
{words}'''
    page("hero-m" if mobile else "hero", W, H,
         "Harsh Kale, programmer, YouTuber and chess player from Latur. His portrait is drawn in dots.",
         body, css, defs)


# ---------------------------------------------------------------- project cards
P = 12  # dot pitch. Every scene is 36 x 16 dots.
SW, SH = 36, 16
at = lambda x, y: (x * P + 6, y * P + 6)


def grid_bg(skip=()):
    return dots([at(x, y) for y in range(SH) for x in range(SW) if (x, y) not in skip], "#171c20", 2.2)


def scene_podcast():
    """Lines of code on the left turn into a voice on the right."""
    out, css = "", ""
    code = [(0, 5, 7), (2, 3, 9), (2, 8, 3), (4, 6, 4), (2, 4, 0), (0, 3, 6)]
    for i, (ind, a, b) in enumerate(code):
        y = 2 + i * 2 + (1 if i > 2 else 0)
        out += dots([at(ind + j, y) for j in range(a)], COOL) + dots([at(ind + a + 1 + j, y) for j in range(b) if ind + a + 1 + j < 13], DIM)
    for c in range(20):
        env = .35 + .65 * abs(math.sin(c * .62) * math.cos(c * .23 + .4))
        top = max(1, round(env * 7))
        x = 16 + c
        out += dots([at(x, 7.5)], AMBER)
        for r in range(1, top + 1):
            dur, dl = 1.1 + (c * 7 % 5) * .17, -(c * .37 % 2)
            lo = 0 if r > top * .45 else 1
            cls = "" if lo else f'class="v" style="animation-duration:{dur:.2f}s;animation-delay:{dl - (top-r)*.05:.2f}s"'
            out += dots([at(x, 7.5 - r), at(x, 7.5 + r)], AMBER, 3.2, cls)
    css = ".v{animation:v 1.4s ease-in-out infinite alternate}@keyframes v{0%,25%{opacity:.08}75%,100%{opacity:1}}"
    return out, css


def scene_connector():
    """A chat bubble, a webhook, an agent: messages go out and answers come back."""
    bub = [(x, y) for x in range(1, 9) for y in (4, 10)] + [(x, y) for x in (0, 9) for y in range(5, 10)] + [(2, 11), (2, 12), (3, 11)]
    typing = [(3, 7), (5, 7), (7, 7)]
    hub = [(x, y) for x in range(16, 20) for y in range(6, 10) if (x in (16, 19)) or (y in (6, 9))]
    ag = [(30 + round(4.6 * math.cos(t / 24 * 6.283)), 7.5 + round(4.6 * math.sin(t / 24 * 6.283))) for t in range(24)]
    core = [(29.5, 7), (30.5, 7), (29.5, 8), (30.5, 8)]
    o = dots([at(*p) for p in bub], INK2) + dots([at(*p) for p in hub], DIM) + dots([at(*p) for p in set(ag)], COOL)
    o += "".join(dots([at(*p)], AMBER, 3.2, f'class="ty" style="animation-delay:{i*.18}s"') for i, p in enumerate(typing))
    o += dots([at(*p) for p in core], COOL, 4.6, 'class="core"')
    o += dots([at(x, 7) for x in [11, 12, 13, 14, 21, 22, 23, 24]] + [at(x, 8) for x in [11, 12, 13, 14, 21, 22, 23, 24]], OFF)
    y1, y2 = at(0, 7)[1], at(0, 8)[1]
    o += f'<g fill="{AMBER}"><circle class="go" cx="{at(10,0)[0]}" cy="{y1}" r="5"/></g><g fill="{COOL}"><circle class="ret" cx="{at(25,0)[0]}" cy="{y2}" r="5"/></g>'
    d = 15 * P
    css = f'''.go{{animation:go 4s cubic-bezier(.4,0,.2,1) infinite}}.ret{{animation:ret 4s cubic-bezier(.4,0,.2,1) infinite}}
@keyframes go{{0%,14%{{transform:none;opacity:0}}16%{{opacity:1}}30%,34%{{transform:translateX({7.5*P}px)}}46%{{transform:translateX({d}px);opacity:1}}48%,100%{{transform:translateX({d}px);opacity:0}}}}
@keyframes ret{{0%,60%{{transform:none;opacity:0}}62%{{opacity:1}}74%,78%{{transform:translateX({-7.5*P}px)}}92%{{transform:translateX({-d}px);opacity:1}}94%,100%{{transform:translateX({-d}px);opacity:0}}}}
.ty{{animation:ty 4s infinite}}@keyframes ty{{0%,16%,94%,100%{{opacity:1}}8%{{opacity:.25}}30%,80%{{opacity:.25}}}}
.core{{animation:core 4s infinite}}@keyframes core{{0%,44%,64%,100%{{opacity:.35}}48%,60%{{opacity:1}}}}'''
    return o, css


def scene_health():
    """A heartbeat, drawn dot by dot."""
    beat = {4: 6.4, 5: 6.4, 7: 9, 8: 1.5, 8.5: 4, 7.5: 5, 9: 13.5, 9.5: 11, 10: 8.4, 12: 7, 13: 6, 14: 7}
    pts = []
    for rep in (0, 18):
        prev = None
        keys = sorted({**{i: 8 for i in range(18)}, **beat}.items())
        for x, y in keys:
            if prev and abs(y - prev[1]) > 1.3:
                n = int(abs(y - prev[1]) / 1.0)
                pts += [(prev[0] + rep + (x - prev[0]) * i / n, prev[1] + (y - prev[1]) * i / n) for i in range(1, n)]
            pts.append((x + rep, y)); prev = (x, y)
    o = dots([at(x, y) for x, y in pts], "#7a5a1e")
    for i in range(36):
        col = [at(x, y) for x, y in pts if i <= x < i + 1]
        o += dots(col, AMBER, 3.6, f'class="b" style="animation-delay:{i*.075 - 3.6:.2f}s"')
    return o, ".b{animation:b 3.6s linear infinite}@keyframes b{0%{opacity:1}55%,97%{opacity:0}100%{opacity:1}}"


def scene_browser():
    """An agent moves the pointer through a page, and each thing it presses lights up."""
    fr = [(x, y) for x in range(1, 35) for y in (0, 15)] + [(x, y) for x in (0, 35) for y in range(1, 15)] + [(x, 3) for x in range(1, 35)]
    o = dots([at(*p) for p in fr], "#4a5157") + dots([at(2, 1.5), at(3.3, 1.5), at(4.6, 1.5)], DIM)
    o += dots([at(x, 1.5) for x in range(8, 28)], OFF)
    boxes = [(3, 6, 9, 3), (15, 6, 6, 3), (24, 9, 8, 4)]
    for i, (x, y, w, h) in enumerate(boxes):
        cells = [at(x + a, y + b) for a in range(w) for b in range(h)]
        o += dots(cells, OFF) + dots(cells, COOL, 3.2, f'class="t{i}"')
    o += dots([at(x, 11) for x in range(3, 18)] + [at(x, 12.5) for x in range(3, 13)], OFF)
    pos = [at(8, 7.3), at(18.5, 7.3), at(28.5, 11)]
    o += f'<path class="cur" d="M0 0V27L7 21L12 32L18 29L13 18.500H22Z" fill="{AMBER}" stroke="{PAPER}" stroke-width="3" paint-order="stroke"/>'
    t = [f"transform:translate({x}px,{y}px)" for x, y in pos]
    css = f'''.cur{{{t[0]};animation:cur 6s cubic-bezier(.4,0,.2,1) infinite}}
@keyframes cur{{0%,20%{{{t[0]}}}33%,53%{{{t[1]}}}66%,88%{{{t[2]}}}100%{{{t[0]}}}}}
''' + "".join(f'.t{i}{{animation:t{i} 6s infinite}}@keyframes t{i}{{0%,{a}%{{opacity:0}}{a+2}%,{z}%{{opacity:1}}{z+5 if z<95 else 100}%,100%{{opacity:0}}}}' for i, (a, z) in enumerate([(6, 26), (38, 58), (71, 90)]))
    return o, css


def scene_runner():
    """The agent sees an obstacle coming, boxes it, and jumps."""
    o = dots([at(x, 14) for x in range(SW)], DIM)
    cactus = [(1, y) for y in range(8, 14)] + [(0, 10), (0, 9), (2, 11), (2, 10)]
    span = SW * P + 60
    o += f'<g class="run">{dots([at(*p) for p in cactus], INK2)}<g class="see" fill="none" stroke="{COOL}" stroke-width="3"><path d="M-10 100V84H6M34 84H50V100M50 160V176H34M6 176H-10V160"/></g></g>'
    o += dots([at(x, 15) for x in (3, 9, 10, 17, 24, 25, 31)], OFF)
    body = [at(5 + a, 10 + b) for a in range(4) for b in range(4) if (a, b) != (2, 1)]
    o += f'<g class="jump">{dots(body, AMBER)}</g>'
    # obstacle x: from span to -60 in 3.2s; it meets the runner at about 82% of the way
    css = f'''.run{{transform:translateX(262px);animation:run 3.2s linear infinite}}@keyframes run{{from{{transform:translateX({SW*P}px)}}to{{transform:translateX(-60px)}}}}
.see{{animation:see 3.2s infinite}}@keyframes see{{0%,22%{{opacity:0}}27%,62%{{opacity:1}}68%,100%{{opacity:0}}}}
.jump{{animation:jump 3.2s infinite}}@keyframes jump{{0%,58%{{transform:none;animation-timing-function:cubic-bezier(.2,.7,.4,1)}}76%{{transform:translateY(-104px);animation-timing-function:cubic-bezier(.6,0,.8,.3)}}94%,100%{{transform:none}}}}'''
    return o, css


CARDS = [
    ("podcast", "Code To Podcast", ["Turns source code into a podcast-style", "conversation, scripted with Gemini"], "VS Code extension", scene_podcast),
    ("connector", "ADK WhatsApp Connector", ["Routes WhatsApp messages to Google ADK", "agents, with session state"], "Webhooks, Google ADK", scene_connector),
    ("swasthya", "SwasthyaAI", ["A multilingual health assistant", "that answers with RAG"], "React, FastAPI, Gemini", scene_health),
    ("browser", "Browser Agent Lab", ["Build, run and watch AI browser agents", "over remote sessions"], "Browser agents, VNC", scene_browser),
    ("dino", "Chrome Dino AI Agent", ["Small local models play the Dino game", "from what computer vision sees"], "Local models, computer vision", scene_runner),
]


def card(mobile, name, title, lines, tech, scene):
    art, css = scene()
    arrow = lambda x, y, k: f'<path d="M{x} {y+16*k}L{x+16*k} {y}M{x+3*k} {y}H{x+16*k}V{y+13*k}" stroke="{DIM}" stroke-width="{2.2*k}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
    if mobile:
        W, H = 600, 452
        body = f'''<g transform="translate(84 36)">{grid_bg()}<g clip-path="url(#scene)">{art}</g></g>
{text(title, 36, 308, 42, INK, weight=500, spacing=-1.4)}
{text(lines[0], 36, 350, 26, INK2)}{text(lines[1], 36, 383, 26, INK2)}
{text(tech, 36, 424, 20, COOL, "mono")}{arrow(544, 280, 1.2)}'''
    else:
        W, H = 1200, 248
        body = f'''<g transform="translate(714 28)">{grid_bg()}<g clip-path="url(#scene)">{art}</g></g>
{text(title, 48, 84, 46, INK, weight=500, spacing=-1.6)}
{text(lines[0], 49, 126, 25, INK2)}{text(lines[1], 49, 158, 25, INK2)}
{text(tech, 49, 206, 19, COOL, "mono")}{arrow(1162, 22, 1)}'''
    page(name + ("-m" if mobile else ""), W, H, f"{title}. {' '.join(lines)}.", body, css,
         f'<clipPath id="scene"><rect x="-1" y="-6" width="{SW*P+2}" height="{SH*P+12}"/></clipPath>', gap=14)


# ---------------------------------------------------------------- stack
STACK = [("Languages", ["C++", "C#", "Python", "Java", "PHP", "JavaScript"]),
         ("Frameworks", ["React", "Angular", "Express", "Django", "Flask", "jQuery", "Lodash"]),
         ("Tools", ["Git", "Docker", "Actions", "Selenium", "PostgreSQL", "MongoDB"])]


def stack(mobile):
    icons = json.loads((SRC / "icons.json").read_text())
    W = 600 if mobile else 1200
    body, y, n = "", (0 if mobile else 14), 0
    cols, x0, cw, ic = (4, 36, 136, 48) if mobile else (7, 222, 136, 42)
    for g, (label, items) in enumerate(STACK):
        if g:
            body += f'<path d="M{36 if mobile else 48} {y+.5}H{W-(36 if mobile else 48)}" stroke="{RULE}"/>'
        if mobile:
            body += text(label, 36, y + 46, 21, COOL, "mono"); top = y + 72
        else:
            body += text(label, 48, y + 68, 19, COOL, "mono"); top = y + 26
        rh = 112
        for i, t in enumerate(items):
            cx, cy = x0 + (i % cols) * cw + cw / 2, top + (i // cols) * rh
            vb, paths = icons[t]; size = float(vb.split()[2]); k = ic / size
            shape = "".join(f'<path d="{p}"/>' for p in paths)
            tr = f'transform="translate({cx-ic/2:g} {cy:g}) scale({k:.4f})"'
            body += f'<g fill="{INK2}" {tr}>{shape}</g><g class="lit" style="animation-delay:{(i + g*.6)*.14 + .6:.2f}s" fill="{AMBER}" {tr}>{shape}</g>'
            body += text(t, cx, cy + ic + (27 if mobile else 25), 21 if mobile else 18, DIM, anchor="middle")
        y = top + ((len(items) - 1) // cols + 1) * rh + (2 if mobile else -4)
    H = y + (0 if mobile else 14)
    css = ".lit{opacity:0;animation:lit 8s ease-out infinite}@keyframes lit{0%{opacity:0}2%{opacity:1}14%,100%{opacity:0}}"
    names = [t for _, i in STACK for t in i]
    page("stack-m" if mobile else "stack", W, H, "Languages and tools: " + ", ".join(names), body, css)


if __name__ == "__main__":
    for m in (False, True):
        hero(m); stack(m)
        for c in CARDS:
            card(m, *c)
