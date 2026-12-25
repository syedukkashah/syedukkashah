"""Draws the lettering and contribution dunes in the profile README into assets/. Standard library only.

    python arrakis.py

text-*.svg  headings and quote in Dune lettering; edit TEXTS to change them
year-*.svg  public contributions as a dune field, one dune per month for the last
            twelve, with a sandworm surfacing behind the busiest
"""

import datetime as dt
import math
import re
import urllib.request
from pathlib import Path

USER = "syedukkashah"
OUT = Path(__file__).parent / "assets"

THEMES = {
    "light": dict(
        ink="#5c2d1a", soft="#7d472a",
        # far to near: lit slope top, lit slope bottom, shadow top, shadow bottom
        dunes=[("#dfa970", "#e8c091", "#b9784a", "#d6a273"),
               ("#d38f51", "#dba36a", "#96522f", "#bd7a4a"),
               ("#c07238", "#a85a2b", "#642d1b", "#7c3b20")],
        worm=("#8a5230", "#5c2d1a"), maw="#2a110b", tooth="#f3dcb8"),
    "dark": dict(
        ink="#e8cf9f", soft="#c9ab86",
        dunes=[("#46566a", "#33455a", "#1d2a3b", "#27384b"),
               ("#5a6070", "#33404f", "#131d2b", "#1b2838"),
               ("#77695f", "#38343a", "#0a101a", "#0d141f")],
        worm=("#8b776a", "#40383a"), maw="#05070c", tooth="#e3cda9"),
}

# name: (letter size, lines). Keep each image's alt text in README.md in step.
TEXTS = {
    "quote": (15, ["THOU SHALT NOT MAKE A MACHINE", "IN THE LIKENESS OF A HUMAN MIND"]),
    "projects": (22, ["WHAT I'VE PULLED", "OUT OF THE SAND"]),
    "year": (22, ["TWELVE MONTHS OF", "WALKING WITHOUT RHYTHM"]),
}

# Letters drawn on a 1x1 cell from straight strokes and half circles, after the
# rotated-U lettering of the 2021 film title. Value: (width, path).
GLYPHS = {
    "A": (1, "M0 1L.5 0L1 1"),
    "B": (.8, "M0 0H.55A.25.25 0 0 1 .55.5H0M.55.5A.25.25 0 0 1 .55 1H0"),
    "C": (1, "M1 0H.5A.5.5 0 0 0 .5 1H1"),
    "D": (1, "M0 0H.5A.5.5 0 0 1 .5 1H0"),
    "E": (1, "M1 0H.5A.5.5 0 0 0 .5 1H1M.42.5H1"),
    "F": (.8, "M.8 0H.4A.4.4 0 0 0 0 .4V1M.25.5H.8"),
    "G": (1, "M1 0H.5A.5.5 0 0 0 .5 1H1V.5H.6"),
    "H": (.9, "M0 0V1M.9 0V1M0 .5H.9"),
    "I": (0, "M0 0V1"),
    "J": (.6, "M.6 0V.7A.3.3 0 0 1 0 .7"),
    "K": (.85, "M0 0V1M.85 0A.6.5 0 0 1 .25.5A.6.5 0 0 1 .85 1"),
    "L": (.75, "M0 0V.5A.5.5 0 0 0 .5 1H.75"),
    "M": (1, "M0 1V0L.5.6L1 0V1"),
    "N": (.9, "M0 1V.45A.45.45 0 0 1 .9.45V1"),
    "O": (1, "M.5 0A.5.5 0 0 1 .5 1A.5.5 0 0 1 .5 0Z"),
    "P": (.8, "M0 1V0H.5A.3.3 0 0 1 .5.6H.2"),
    "R": (.8, "M0 1V0H.55A.25.25 0 0 1 .55.5H.2M.45.5L.8 1"),
    "S": (.9, "M.9 0H.25A.25.25 0 0 0 .25.5H.65A.25.25 0 0 1 .65 1H0"),
    "T": (.9, "M0 0H.9M.45 0V1"),
    "U": (.9, "M0 0V.55A.45.45 0 0 0 .9.55V0"),
    "V": (1, "M0 0L.5 1L1 0"),
    "W": (1.2, "M0 0L.3 1L.6.2L.9 1L1.2 0"),
    "Y": (.9, "M0 0A.45.5 0 0 0 .9 0M.45.5V1"),
    "'": (0, "M0 0V.3"),
    " ": (.55, ""),
}


def measure(text, size, gap):
    return sum(GLYPHS[c][0] * size + gap for c in text) - gap


def lettering(text, x, y, size, gap, color, weight, anchor="start"):
    """Text as strokes, because images on GitHub cannot load fonts."""
    width = measure(text, size, gap)
    x -= {"start": 0, "middle": width / 2, "end": width}[anchor]
    out = []
    for c in text:
        w, d = GLYPHS[c]
        if d:
            out.append(f'<path transform="translate({x:.1f} {y:.1f}) scale({size})" d="{d}"/>')
        x += w * size + gap
    return (f'<g fill="none" stroke="{color}" stroke-width="{weight / size:.4f}" '
            f'stroke-miterlimit="8">{"".join(out)}</g>')


def gradient(id_, *stops):
    body = "".join(f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o, c, a in stops)
    return f'<linearGradient id="{id_}" x2="0" y2="1">{body}</linearGradient>'


def svg(w, h, title, defs, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img">'
            f"<title>{title}</title><defs>{defs}</defs>"
            "<style>"
            ".worm{animation:rise 11s ease-in-out infinite alternate}"
            "@keyframes rise{from{transform:translateY(16px)}to{transform:translateY(0)}}"
            "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"
            f"</style>{body}</svg>\n")


def dune(px, py, left, right, base, brink, layer, floor):
    """One dune: a lit windward slope, and a slip face in shadow past the brink line."""
    dl, dr, h = px - left, right - px, base - py
    lee = (f"C{px + .16 * dr:.0f} {py + .34 * h:.0f} {px + .55 * dr:.0f} {base - .04 * h:.0f} "
           f"{right:.0f} {base:.0f}")
    body = (f"M{left:.0f} {floor}V{base:.0f}C{left + .5 * dl:.0f} {base:.0f} "
            f"{px - .28 * dl:.0f} {py + .1 * h:.0f} {px:.0f} {py:.0f}{lee}V{floor}Z")
    bx = px + brink
    shade = (f"M{px:.0f} {py:.0f}{lee}V{floor}H{bx:.0f}"
             f"C{bx - .9 * brink - .1 * dl:.0f} {floor - .35 * (floor - py):.0f} "
             f"{px + .55 * brink + .1 * dr:.0f} {py + .38 * (floor - py):.0f} {px:.0f} {py:.0f}Z")
    return f'<path d="{body}" fill="url(#lit{layer})"/><path d="{shade}" fill="url(#shade{layer})"/>'


def text(t, size, lines):
    gap, pad, weight = size * .42, 4, size * .125
    w = math.ceil(max(measure(line, size, gap) for line in lines) + 2 * pad)
    h = math.ceil(size * (1.75 * len(lines) - .75) + 2 * pad)
    return svg(w, h, " ".join(lines).capitalize(), "", "".join(
        lettering(line, pad, pad + i * size * 1.75, size, gap, t["ink"], weight) for i, line in enumerate(lines)))


def contributions():
    """Daily counts as anyone sees them on the profile page, so private activity never leaks."""
    req = urllib.request.Request(f"https://github.com/users/{USER}/contributions",
                                 headers={"User-Agent": "profile-readme"})
    page = urllib.request.urlopen(req, timeout=30).read().decode()
    dates = {}
    for cell in re.findall(r"<td[^>]*data-date[^>]*>", page):
        dates[re.search(r'\bid="([^"]+)"', cell)[1]] = dt.date.fromisoformat(
            re.search(r'data-date="([^"]+)"', cell)[1])
    days = {}
    for id_, count in re.findall(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>\s*(No|[\d,]+) contribution', page):
        if id_ in dates:
            days[dates[id_]] = 0 if count == "No" else int(count.replace(",", ""))
    if len(days) < 360:
        raise SystemExit(f"parsed only {len(days)} days; GitHub's markup has probably changed")
    return days


def year(t, days):
    W, H, BASE = 1600, 540, 420
    months = {}
    for day, count in days.items():
        months[day.year, day.month] = months.get((day.year, day.month), 0) + count
    months = sorted(months.items())[-12:]
    counts = [c for _, c in months]
    peak = counts.index(max(counts))
    slot = W / len(months)

    defs = [gradient("fade", (0, "#fff", 1), (.8, "#fff", 1), (.9, "#fff", 0)),
            f'<mask id="edge"><rect width="{W}" height="{H}" fill="url(#fade)"/></mask>']
    for i, (a, b, c, d) in enumerate(t["dunes"]):
        defs += [gradient(f"lit{i}", (0, a, 1), (1, b, 1)), gradient(f"shade{i}", (0, c, 1), (1, d, 1))]

    # Tallest first, so that quiet months stay visible in front of busy ones.
    # Square root keeps them from vanishing beside the busiest.
    b = [worm(slot * (peak + .5), BASE, 1 if peak < len(months) / 2 else -1, t)]
    for rank, i in enumerate(sorted(range(len(months)), key=lambda i: -counts[i])):
        h = 34 + 206 * math.sqrt(counts[i] / (max(counts) or 1))
        x = slot * (i + .5)
        b.append(dune(x, BASE - h, x - 330 - 1.3 * h, x + 340 + h, H, 24 + .3 * h,
                      rank % 3, H))
    labels = [lettering(f"{dt.date(y, m, 1):%b}".upper(), slot * (i + .5), 506, 20, 8, t["soft"], 3, "middle")
              for i, ((y, m), _) in enumerate(months)]
    return svg(W, H, f"{sum(counts):,} contributions in twelve months, drawn as dunes",
               "".join(defs), f'<g mask="url(#edge)">{"".join(b)}</g>{"".join(labels)}')


def worm(x, base, side, t):
    """A sandworm arching out of the sand behind (x, base), leaning to side (1 right, -1 left)."""
    lit, dark = t["worm"]
    arch = "M40 60C40-150 60-330 190-350"
    teeth = []
    for outer, inner, count in ((.93, .5, 34), (.6, .24, 24)):
        for i in range(count):
            a, da = 2 * math.pi * i / count, math.pi / count * .6
            p = [(k * math.cos(a + o), k * math.sin(a + o)) for k, o in ((outer, -da), (inner, 0), (outer, da))]
            teeth.append(f'<path opacity="{outer:.2f}" d="M' + "L".join(f"{u:.3f} {v:.3f}" for u, v in p) + 'Z"/>')
    return (f'<g class="worm"><g transform="translate({x:.0f} {base}) scale({side} 1)" fill="none">'
            f'<path d="{arch}" stroke="{dark}" stroke-width="104"/>'
            f'<path d="{arch}" stroke="{lit}" stroke-width="60" transform="translate(-14 -10)"/>'
            f'<path d="{arch}" stroke="{dark}" stroke-width="104" stroke-dasharray="4 15"/>'
            f'<g transform="translate(192 -350) rotate(-10) scale(44 64)">'
            f'<circle r="1" fill="{dark}"/><circle r=".9" fill="{t["maw"]}"/>'
            f'<g fill="{t["tooth"]}">{"".join(teeth)}</g></g></g></g>')


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    days = contributions()
    for name, theme in THEMES.items():
        for key, (size, lines) in TEXTS.items():
            (OUT / f"text-{key}-{name}.svg").write_text(text(theme, size, lines), encoding="utf-8", newline="\n")
        (OUT / f"year-{name}.svg").write_text(year(theme, days), encoding="utf-8", newline="\n")
    print(f"{sum(days.values())} contributions over {len(days)} days")
