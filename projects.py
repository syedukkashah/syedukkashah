"""Draws the greeting and project list in Forum and Spectral, and writes it into README.md.

    pip install fonttools uharfbuzz
    python projects.py

Run it after editing GREETING or PROJECTS. GitHub strips fonts from Markdown, so each project
is an SVG with its text as outlines, wrapped in a link to the repository.
"""

import html
import re
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

ROOT = Path(__file__).parent
OUT = ROOT / "assets" / "projects"
OWNER = "syedukkashah"

GREETING = ["hi, this is ukkashah,", "and this is what i pulled out of the sand"]

PROJECTS = [
    ("llm-from-scratch", "A 3.19M-parameter GPT in plain PyTorch, trained on Tiny Shakespeare"),
    ("convurl-audit", "A reproducible audit of 24 hours of conversational Urdu speech"),
    ("mcp-security-proxy", "A local proxy that guards coding agents against prompt injection. Research prototype"),
    ("rubiks-cube-decisions", "Four AI models race to solve the same scrambled Rubik's Cubes"),
    ("blotch", "A desktop notch for Windows and Linux, written in Blood"),
    ("tcp_congestion_control", "Seven TCP variants simulated on ns-3, with a React dashboard"),
    ("clinic-ai", "MediFlow: patients book by chat or voice, and staff run the clinic from a dashboard"),
    ("kindle-jailbreak", "A 2015 Kindle rebuilt around KOReader, manga and film stills"),
]

# Two of these fit side by side on a desktop, and one fills a phone at nearly full size.
WIDTH, HEIGHT = 410, 88

# GitHub drops the <picture> element's image out of a link, so the theme switch
# lives inside the SVG, which follows the color-scheme GitHub sets on the page.
STYLE = (".n{fill:#5c2d1a}.d{fill:#4d4339}.r{fill:#dcc9ae}"
         "@media(prefers-color-scheme:dark){.n{fill:#e8cf9f}.d{fill:#d0c8ba}.r{fill:#4a3d2b}}")


class Face:
    def __init__(self, file, size):
        self.font = hb.Font(hb.Face(hb.Blob.from_file_path(str(ROOT / "fonts" / file))))
        self.scale = size / self.font.face.upem

    def shape(self, text):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.font, buf)
        if any(g.codepoint == 0 for g in buf.glyph_infos):
            raise SystemExit(f"the font has no glyph for part of {text!r}")
        return buf

    def width(self, text):
        return sum(p.x_advance for p in self.shape(text).glyph_positions) * self.scale

    def path(self, text, x, y):
        buf, k = self.shape(text), self.scale
        pen = SVGPathPen(None, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
        for glyph, pos in zip(buf.glyph_infos, buf.glyph_positions):
            place = (k, 0, 0, -k, x + pos.x_offset * k, y - pos.y_offset * k)
            self.font.draw_glyph_with_pen(glyph.codepoint, TransformPen(pen, place))
            x += pos.x_advance * k
        return pen.getCommands()

    def wrap(self, text, width):
        lines = [""]
        for word in text.split():
            longer = f"{lines[-1]} {word}".strip()
            if self.width(longer) <= width:
                lines[-1] = longer
            else:
                lines.append(word)
        return lines


def card(name, about, title, body):
    # The narrowest width that adds no line, so no word is stranded on the last one.
    room = WIDTH - 10
    count = len(body.wrap(about, room))
    while len(body.wrap(about, room - 5)) == count and count > 1:
        room -= 5
    lines = body.wrap(about, room)
    if len(lines) > 2 or title.width(name) > WIDTH:
        raise SystemExit(f"{name}: text does not fit; shorten it")
    text = "".join(f'<path class="d" d="{body.path(line, 0, 51 + 20 * i)}"/>' for i, line in enumerate(lines))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" role="img">'
            f"<title>{html.escape(name)}</title><style>{STYLE}</style>"
            f'<rect class="r" width="{WIDTH - 10}" height="1"/>'
            f'<path class="n" d="{title.path(name, 0, 29)}"/>{text}</svg>\n')


def greeting(face):
    width = round(max(map(face.width, GREETING))) + 2
    height = 34 * len(GREETING)
    text = "".join(f'<path class="n" d="{face.path(line, 0, 25 + 34 * i)}"/>' for i, line in enumerate(GREETING))
    return width, (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img">'
                   f"<title>{html.escape(' '.join(GREETING))}</title><style>{STYLE}</style>{text}</svg>\n")


if __name__ == "__main__":
    title, body = Face("Forum-Regular.ttf", 21), Face("Spectral-Regular.ttf", 14.5)
    OUT.mkdir(parents=True, exist_ok=True)
    width, drawing = greeting(Face("Forum-Regular.ttf", 29))
    (ROOT / "assets" / "greeting.svg").write_text(drawing, encoding="utf-8", newline="\n")
    heading = f'<h3><img src="assets/greeting.svg" width="{width}" alt="{html.escape(" ".join(GREETING))}"></h3>'
    links = []
    for name, about in PROJECTS:
        (OUT / f"{name}.svg").write_text(card(name, about, title, body), encoding="utf-8", newline="\n")
        links.append(f'<a href="https://github.com/{OWNER}/{name}"><img src="assets/projects/{name}.svg" '
                     f'width="{WIDTH}" alt="{html.escape(f"{name}: {about}")}"></a>')
    for old in OUT.glob("*.svg"):
        if old.stem not in dict(PROJECTS):
            old.unlink()

    readme = ROOT / "README.md"
    block = f"<!-- projects -->\n{heading}\n\n<p>\n" + "\n".join(links) + "\n</p>\n<!-- /projects -->"
    page, found = re.subn(r"<!-- projects -->.*<!-- /projects -->", lambda _: block,
                          readme.read_text(encoding="utf-8"), flags=re.S)
    if not found:
        raise SystemExit("README.md has lost its <!-- projects --> markers")
    readme.write_text(page, encoding="utf-8", newline="\n")
