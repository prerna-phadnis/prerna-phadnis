#!/usr/bin/env python3
"""
Hand-lettered artwork for the profile README.

Every word is turned into outlines, so the fonts look the same on every
screen (GitHub can't load web fonts inside README images). Edit the text
in this file, then rebuild:

    pip install uharfbuzz fonttools
    python art/build.py

The fonts (SIL Open Font License, from Google Fonts) are downloaded into
art/.fonts the first time you run it.
"""
import argparse
import math
import random
import urllib.request
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "assets"

# ------------------------------------------------------------------ words

LINKEDIN_NOTE = "say hi on LinkedIn"
TAGLINE = "full-stack developer who builds AI agents, and the apps around them."
STAMP = "COFFEE · CODE · REPEAT · "

CONTENTS = [  # (section, what's in it)
    ("Agents", "LangGraph, CrewAI, OpenClaw"),
    ("Protocols", "MCP, A2A, tool calling"),
    ("Retrieval", "RAG, embeddings, vector search"),
    ("Models", "Claude, Gemini, GPT, Llama"),
    ("Automation", "n8n workflows"),
    ("Web", "React, Node, Express, Flask, FastAPI"),
    ("Data & ML", "Pandas, NumPy, TensorFlow"),
    ("Databases", "PostgreSQL, MySQL, MongoDB"),
    ("Languages", "Python, JavaScript, Java"),
    ("Tooling", "Git, Docker, Linux, REST APIs"),
]
OBSESSED = (0, 2)       # rows the "currently obsessed" bracket spans
HIGHLIGHT = (1, "MCP")  # (row, word) that gets the highlighter
FIRST_LOVE = 8          # row that gets the "where it all began" note

# ------------------------------------------------------------------ palette

PAPER = "#f3ede1"
CARD = "#fbf8f1"
INK = "#1e1b18"
RED = "#e2552d"     # riso-ish vermilion
MARKER = "#ffd84a"  # highlighter
PEN = "#22408f"     # fountain-pen blue
TAPE = "#e2d3b1"
RULE = "#b9cce2"    # index-card blue

# ------------------------------------------------------------------ fonts

GOOGLE_FONTS = "https://github.com/google/fonts/raw/main/ofl/"
FONT_FILES = {
    "serif": ("instrumentserif/InstrumentSerif-Regular.ttf", None),
    "italic": ("instrumentserif/InstrumentSerif-Italic.ttf", None),
    "hand": ("caveat/Caveat[wght].ttf", {"wght": 500}),
    "pencil": ("reeniebeanie/ReenieBeanie.ttf", None),
    "mono": ("spacemono/SpaceMono-Regular.ttf", None),
    "sign": ("mrssaintdelafield/MrsSaintDelafield-Regular.ttf", None),
}


def n(v):
    s = f"{v:.1f}"
    s = s[:-2] if s.endswith(".0") else s
    return "0" if s == "-0" else s


class Face:
    def __init__(self, path, axes):
        self.font = hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))
        tt = TTFont(path)
        if axes:
            self.font.set_variations(axes)
            tt = instantiateVariableFont(tt, axes)
        self.upem = self.font.face.upem
        self.glyphs = tt.getGlyphSet()
        self.order = tt.getGlyphOrder()

    def shape(self, s):
        buf = hb.Buffer()
        buf.add_str(s)
        buf.guess_segment_properties()
        hb.shape(self.font, buf, {"kern": True, "liga": True})
        for info in buf.glyph_infos:
            if info.codepoint == 0:
                raise SystemExit(f"missing glyph in {s!r}")
        return list(zip(buf.glyph_infos, buf.glyph_positions))

    def outline(self, gid, k, x, y):
        pen = SVGPathPen(self.glyphs, ntos=n)
        self.glyphs[self.order[gid]].draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
        return pen.getCommands()


F = {}


def load_fonts(font_dir):
    font_dir.mkdir(parents=True, exist_ok=True)
    for key, (rel, axes) in FONT_FILES.items():
        path = font_dir / Path(rel).name
        if not path.exists():
            print("downloading", path.name)
            url = GOOGLE_FONTS + rel.replace("[", "%5B").replace("]", "%5D")
            urllib.request.urlretrieve(url, path)
        F[key] = Face(path, axes)


def width(s, font, size, track=0.0):
    f = F[font]
    sh = f.shape(s)
    return sum(p.x_advance for _, p in sh) * size / f.upem + track * (len(sh) - 1)


def text(s, font, size, x, y, fill=INK, anchor="start", track=0.0, attrs=""):
    """Return (svg path, width) for a line of text set in outlines."""
    f = F[font]
    k = size / f.upem
    w = width(s, font, size, track)
    x -= {"start": 0, "middle": w / 2, "end": w}[anchor]
    parts = []
    for info, p in f.shape(s):
        parts.append(f.outline(info.codepoint, k, x + p.x_offset * k, y - p.y_offset * k))
        x += p.x_advance * k + track
    d = " ".join(q for q in parts if q)
    return f'<path fill="{fill}" {attrs} d="{d}"/>', w


def ring_text(s, font, size, cx, cy, r, fill=INK):
    """Text set around a circle, starting at 12 o'clock, spaced to close the loop."""
    f = F[font]
    k = size / f.upem
    sh = f.shape(s)
    advances = [p.x_advance * k for _, p in sh]
    track = (2 * math.pi * r - sum(advances)) / len(sh)
    out, along = [], 0.0
    for (info, _), adv in zip(sh, advances):
        step = adv + track
        angle = math.degrees((along + step / 2) / r)
        d = f.outline(info.codepoint, k, -adv / 2, 0)
        if d:
            out.append(f'<path transform="translate({n(cx)} {n(cy)}) rotate({angle:.2f}) '
                       f'translate(0 {n(-r)})" d="{d}"/>')
        along += step
    return f'<g fill="{fill}">{"".join(out)}</g>'


# ------------------------------------------------------------------ hand-drawn bits

def smooth(pts):
    """Catmull-Rom through the points, as one cubic Bezier path."""
    d = [f"M{n(pts[0][0])},{n(pts[0][1])}"]
    for i in range(len(pts) - 1):
        p0 = pts[max(i - 1, 0)]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[min(i + 2, len(pts) - 1)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d.append(f"C{n(c1[0])},{n(c1[1])} {n(c2[0])},{n(c2[1])} {n(p2[0])},{n(p2[1])}")
    return " ".join(d)


def wobbly(x1, y1, x2, y2, rng, amp=1.0, step=45):
    length = math.hypot(x2 - x1, y2 - y1)
    count = max(2, int(length / step))
    nx, ny = -(y2 - y1) / length, (x2 - x1) / length
    pts = []
    for i in range(count + 1):
        t = i / count
        j = 0 if i in (0, count) else rng.uniform(-amp, amp)
        pts.append((x1 + (x2 - x1) * t + nx * j, y1 + (y2 - y1) * t + ny * j))
    return smooth(pts)


def curve(points, rng, amp=1.2):
    return smooth([(x + rng.uniform(-amp, amp), y + rng.uniform(-amp, amp)) for x, y in points])


def loop(cx, cy, rx, ry, rng, turns=1.12, steps=36):
    """A quick marker loop drawn around something, overshooting where it closes."""
    a0 = rng.uniform(0, 2 * math.pi)
    pts = []
    for i in range(steps + 1):
        t = a0 + 2 * math.pi * turns * i / steps
        grow = 1 + 0.07 * i / steps + rng.uniform(-0.025, 0.025)
        pts.append((cx + rx * grow * math.cos(t), cy + ry * grow * math.sin(t)))
    return smooth(pts)


def arrowhead(x, y, angle_deg, size=11, spread=28):
    a = math.radians(angle_deg)
    out = []
    for s in (-spread, spread):
        b = a + math.pi + math.radians(s)
        out.append(f"M{n(x + size * math.cos(b))},{n(y + size * math.sin(b))} L{n(x)},{n(y)}")
    return " ".join(out)


def stroke(d, color=INK, w=2.0, opacity=1.0, draw=None):
    """A pen stroke. draw=(delay, duration) makes it draw itself in when the page loads."""
    anim = ""
    if draw:
        delay, dur = draw
        total = delay + dur
        anim = (f'<animate attributeName="stroke-dashoffset" values="1;1;0" '
                f'keyTimes="0;{delay / total:.2f};1" dur="{total}s" fill="freeze"/>')
        extra = ' pathLength="1" stroke-dasharray="1 1"'
    else:
        extra = ""
    op = f' opacity="{opacity}"' if opacity != 1 else ""
    return (f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" '
            f'stroke-linecap="round" stroke-linejoin="round"{op}{extra}>{anim}</path>')


def highlighter(x, y, w, h, rng, color=MARKER):
    j = lambda: rng.uniform(-2.5, 2.5)
    pts = [(x + j(), y + j()), (x + w + j(), y + 1 + j()), (x + w + 3 + j(), y + h + j()), (x - 2 + j(), y + h - 1 + j())]
    d = "M" + " L".join(f"{n(a)},{n(b)}" for a, b in pts) + " Z"
    return f'<path d="{d}" fill="{color}" opacity=".85"/>'


def tape(cx, cy, w, h, angle, rng):
    l, r, t, b = -w / 2, w / 2, -h / 2, h / 2
    pts = [(l, t), (r, t)]
    pts += [(r + rng.uniform(-3, 3), t + h * i / 6) for i in range(1, 6)]
    pts += [(r, b), (l, b)]
    pts += [(l + rng.uniform(-3, 3), t + h * i / 6) for i in range(5, 0, -1)]
    d = "M" + " L".join(f"{n(a)},{n(c)}" for a, c in pts) + " Z"
    return (f'<path transform="translate({n(cx)} {n(cy)}) rotate({angle})" d="{d}" '
            f'fill="{TAPE}" opacity=".8"/>')


def sparkle(x, y, s, color=RED):
    return (f'<path fill="{color}" d="M{n(x)},{n(y - s)} Q{n(x)},{n(y)} {n(x + s)},{n(y)} '
            f'Q{n(x)},{n(y)} {n(x)},{n(y + s)} Q{n(x)},{n(y)} {n(x - s)},{n(y)} '
            f'Q{n(x)},{n(y)} {n(x)},{n(y - s)} Z"/>')


DEFS = """<defs>
  <filter id="grain" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="3" seed="4" stitchTiles="stitch"/>
    <feColorMatrix values="0 0 0 0 .3  0 0 0 0 .24  0 0 0 0 .16  0 0 0 1.4 -.55"/>
  </filter>
  <filter id="mottle" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency=".008 .012" numOctaves="3" seed="9"/>
    <feColorMatrix values="0 0 0 0 .62  0 0 0 0 .5  0 0 0 0 .32  0 0 0 1.6 -.72"/>
  </filter>
  <filter id="ink" x="-2%" y="-5%" width="104%" height="110%">
    <feTurbulence type="fractalNoise" baseFrequency=".75" numOctaves="2" seed="2"/>
    <feDisplacementMap in="SourceGraphic" scale="1.8" xChannelSelector="R" yChannelSelector="G"/>
  </filter>
  <filter id="shadow" x="-10%" y="-10%" width="120%" height="130%">
    <feGaussianBlur stdDeviation="9"/>
  </filter>
</defs>"""


def paper(x, y, w, h, angle, body, fill=PAPER, tapes=()):
    cx, cy = x + w / 2, y + h / 2
    return f"""<g transform="rotate({angle} {n(cx)} {n(cy)})">
  <rect x="{x + 4}" y="{y + 12}" width="{w}" height="{h}" fill="#000" opacity=".25" filter="url(#shadow)"/>
  <rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"/>
  <rect x="{x}" y="{y}" width="{w}" height="{h}" filter="url(#mottle)" opacity=".55"/>
  <rect x="{x}" y="{y}" width="{w}" height="{h}" filter="url(#grain)" opacity=".5"/>
  {body}
  {"".join(tapes)}
</g>"""


def document(w, h, title, body):
    title = title.replace("&", "&amp;")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'role="img" aria-label="{title}">\n<title>{title}</title>\n{DEFS}\n{body}\n</svg>\n')


# ------------------------------------------------------------------ pages

def coffee_cup(cx, cy, rng):
    """A tiny doodled cup for the middle of the stamp."""
    body = curve([(cx - 17, cy - 6), (cx - 15, cy + 10), (cx - 8, cy + 17), (cx + 8, cy + 17),
                  (cx + 15, cy + 10), (cx + 17, cy - 6)], rng, .6)
    rim = wobbly(cx - 19, cy - 6, cx + 19, cy - 6, rng, .5, 20)
    handle = curve([(cx + 16, cy - 1), (cx + 25, cy - 1), (cx + 25, cy + 7), (cx + 14, cy + 9)], rng, .4)
    steam = "".join(
        stroke(curve([(cx + dx, cy - 13), (cx + dx + 4, cy - 19), (cx + dx - 2, cy - 25), (cx + dx + 3, cy - 31)], rng, .4),
               INK, 1.8, .75)
        for dx in (-6, 4))
    return stroke(body, INK, 2.2) + stroke(rim, INK, 2.2) + stroke(handle, INK, 2.2) + steam


def header():
    W, H = 1000, 560
    rng = random.Random(11)
    px, py, pw, ph = 40, 36, 920, 470
    b = []

    # masthead
    left, _ = text("NO. 01  —  FIELD NOTES", "mono", 12.5, px + 40, py + 46, INK, track=2.6, attrs='opacity=".7"')
    right, _ = text("AGENTS · MCP · RAG · THE WEB", "mono", 12.5, px + pw - 40, py + 46, INK,
                    anchor="end", track=2.6, attrs='opacity=".7"')
    b += [left, right]
    b.append(stroke(wobbly(px + 36, py + 64, px + pw - 36, py + 64, rng, .7), INK, 1.7))
    b.append(stroke(wobbly(px + 36, py + 69, px + pw - 36, py + 69, rng, .7), INK, .8))

    # the name
    first, wf = text("Prerna", "serif", 186, px + 34, py + 232, INK)
    last, wl = text("Phadnis", "italic", 186, px + 172, py + 364, RED)
    b.append(f'<g filter="url(#ink)">{first}{last}</g>')
    end_first = px + 34 + wf
    end_last = px + 178 + wl

    # "hi, that's me" with an arrow curling back to the name
    nx, ny = end_first + 34, py + 132
    note, wn = text("hi, that's me!", "hand", 36, 0, 0, INK)
    b.append(f'<g transform="translate({n(nx)} {n(ny)}) rotate(-6)">{note}</g>')
    arrow = curve([(nx + 26, ny + 14), (nx + 14, ny + 46), (nx - 8, ny + 62), (nx - 30, ny + 58)], rng, .5)
    b.append(stroke(arrow, INK, 2, draw=(.4, .7)))
    b.append(stroke(arrowhead(nx - 30, ny + 58, 185), INK, 2))

    # rotating stamp
    sx, sy, sr = px + pw - 104, py + 172, 62
    b.append(f'<circle cx="{sx}" cy="{sy}" r="{sr + 20}" fill="{RED}" opacity=".07"/>')
    b.append(stroke(loop(sx, sy, sr + 17, sr + 17, rng, 1.0, 40), RED, 1.4, .8))
    b.append(stroke(loop(sx, sy, sr - 16, sr - 16, rng, 1.0, 30), RED, 1.2, .6))
    ring = ring_text(STAMP, "mono", 13.5, sx, sy, sr - 5, RED)
    b.append(f'<g>{ring}<animateTransform attributeName="transform" type="rotate" '
             f'from="0 {sx} {sy}" to="360 {sx} {sy}" dur="36s" repeatCount="indefinite"/></g>')
    b.append(coffee_cup(sx - 4, sy + 4, rng))

    # flourishes around the surname
    b.append(stroke(curve([(px + 184, py + 386), (px + 330, py + 380), (px + 480, py + 386), (end_last - 20, py + 378)], rng, .8),
                    INK, 2.2, .85, draw=(.9, .8)))
    b.append(sparkle(end_last + 26, py + 300, 13))
    b.append(sparkle(end_last + 50, py + 330, 7))

    # tagline
    tag, _ = text(TAGLINE, "italic", 29, px + 40, py + 438, INK)
    b.append(tag)

    tapes = [tape(px + 70, py + 4, 120, 30, -32, rng), tape(px + pw - 60, py + ph - 6, 120, 30, -28, rng)]
    body = paper(px, py, pw, ph, -1.1, "\n  ".join(b), tapes=tapes)
    return document(W, H, f"Prerna Phadnis. {TAGLINE}", body)


def contents():
    rng = random.Random(5)
    px, py, pw = 40, 40, 920
    top, gap = py + 182, 41
    ph = top - py + gap * (len(CONTENTS) - 1) + 82
    W, H = 1000, ph + 90
    b = []

    title, wt = text("Contents", "italic", 72, px + 40, py + 98, INK)
    b.append(title)
    aside, _ = text("(a.k.a. my toolbox)", "pencil", 34, 0, 0, INK, attrs='opacity=".7"')
    b.append(f'<g transform="translate({n(px + 52 + wt)} {py + 92}) rotate(-4)">{aside}</g>')
    b.append(stroke(wobbly(px + 36, py + 126, px + pw - 36, py + 126, rng, .7), INK, 1.6))

    right = px + pw - 170  # items end here; the margin to the right is for notes
    for i, (name, items) in enumerate(CONTENTS):
        y = top + i * gap
        num, _ = text(f"{i + 1:02d}", "italic", 25, px + 40, y, RED)
        sec, ws = text(name, "serif", 31, px + 92, y, INK)
        wi = width(items, "mono", 14.5, .2)
        if HIGHLIGHT[0] == i and items.startswith(HIGHLIGHT[1]):
            hw = width(HIGHLIGHT[1], "mono", 14.5, .2)
            b.append(highlighter(right - wi - 5, y - 15, hw + 10, 21, rng))
        it, _ = text(items, "mono", 14.5, right, y, INK, anchor="end", track=.2)
        dots = []
        x, x_end = px + 92 + ws + 16, right - wi - 16
        while x < x_end:
            dots.append(f'<circle cx="{n(x)}" cy="{y - 4}" r="1.1"/>')
            x += 8
        b += [num, sec, it, f'<g fill="{INK}" opacity=".4">{"".join(dots)}</g>']

    # bracket + note in the margin
    y0, y1 = top + OBSESSED[0] * gap - 26, top + OBSESSED[1] * gap + 8
    bx, mid = right + 18, (y0 + y1) / 2
    brace = curve([(bx, y0), (bx + 9, y0 + 8), (bx + 10, mid - 12), (bx + 20, mid), (bx + 10, mid + 12),
                   (bx + 9, y1 - 8), (bx, y1)], rng, .5)
    b.append(stroke(brace, RED, 2.2, draw=(.3, .8)))
    l1, _ = text("currently", "hand", 30, 0, 0, RED)
    l2, _ = text("obsessed", "hand", 30, 0, 30, RED)
    b.append(f'<g transform="translate({n(bx + 32)} {n(mid - 4)}) rotate(-7)">{l1}{l2}</g>')

    # where it all began
    y = top + FIRST_LOVE * gap
    l1, _ = text("where it", "pencil", 30, 0, 0, INK, attrs='opacity=".75"')
    l2, _ = text("all began", "pencil", 30, 6, 26, INK, attrs='opacity=".75"')
    b.append(f'<g transform="translate({n(right + 34)} {n(y + 2)}) rotate(-4)">{l1}{l2}</g>')
    b.append(stroke(curve([(right + 30, y - 6), (right + 22, y - 6), (right + 12, y - 4)], rng, .3), INK, 1.6, .75))
    b.append(stroke(arrowhead(right + 12, y - 4, 175, 8), INK, 1.6, .75))

    folio, _ = text("— 2 —", "italic", 20, px + pw / 2, py + ph - 26, INK, anchor="middle", attrs='opacity=".6"')
    b.append(folio)

    tapes = [tape(px + pw / 2, py + 2, 140, 30, 3, rng)]
    body = paper(px, py, pw, ph, .7, "\n  ".join(b), tapes=tapes)
    alt = "Contents: " + "; ".join(f"{s}: {i}" for s, i in CONTENTS)
    return document(W, H, alt, body)


def footer():
    W, H = 1000, 340
    rng = random.Random(3)
    cx, cy, cw, ch = 220, 44, 560, 250
    b = []
    b.append(stroke(wobbly(cx, cy + 58, cx + cw, cy + 58, rng, .4), RED, 1.3, .7))
    y = cy + 86
    while y < cy + ch - 8:
        b.append(stroke(wobbly(cx, y, cx + cw, y, rng, .3), RULE, 1, .8))
        y += 27

    cap, _ = text("FIG. 1 — A SNAKE, SLOWLY EATING MY COMMIT HISTORY", "mono", 11, cx + 50, cy + 38, INK,
                  track=1.4, attrs='opacity=".7"')
    b.append(cap)
    b.append(stroke(curve([(cx + 32, cy + 42), (cx + 33, cy + 30), (cx + 32, cy + 22)], rng, .3), INK, 1.5, .7))
    b.append(stroke(arrowhead(cx + 32, cy + 22, -90, 7), INK, 1.5, .7))

    thanks, _ = text("thanks for reading,", "italic", 28, cx + 46, cy + 108, INK)
    b.append(thanks)
    sx = cx + 268
    sig, ws = text("Prerna", "sign", 104, sx, cy + 178, PEN)
    b.append(sig)
    b.append(stroke(curve([(sx + 20, cy + 192), (sx + 120, cy + 186), (sx + ws + 4, cy + 172)], rng, .6),
                    PEN, 1.6, .9, draw=(.6, .6)))

    hi, wh = text(LINKEDIN_NOTE, "hand", 30, cx + 46, cy + ch - 24, INK)
    b.append(hi)
    ax, ay = cx + 46 + wh + 12, cy + ch - 32
    b.append(stroke(curve([(ax, ay + 6), (ax + 10, ay - 2), (ax + 22, ay - 14)], rng, .3), INK, 2))
    b.append(stroke(arrowhead(ax + 22, ay - 14, -45, 9), INK, 2))

    tapes = [tape(cx + cw / 2, cy + 2, 110, 28, -4, rng)]
    body = paper(cx, cy, cw, ch, -1.6, "\n  ".join(b), fill=CARD, tapes=tapes)
    return document(W, H, f"Thanks for reading, Prerna. {LINKEDIN_NOTE}.", body)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fonts", type=Path, default=HERE / ".fonts", help="where the font files live")
    args = ap.parse_args()
    load_fonts(args.fonts)
    OUT.mkdir(exist_ok=True)
    for name, page in (("header", header), ("contents", contents), ("footer", footer)):
        path = OUT / f"{name}.svg"
        path.write_text(page(), encoding="utf-8")
        print(f"wrote {path.relative_to(HERE.parent)} ({path.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
