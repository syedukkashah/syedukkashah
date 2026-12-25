"""Draws the profile README artwork into assets/. Standard library only.

    python arrakis.py

hero-*.svg  day (light theme) and night (dark theme) on Arrakis
year-*.svg  public contributions as a dune field, one dune per month for the last
            twelve, with a sandworm surfacing behind the busiest
"""

import datetime as dt
import math
import random
import re
import urllib.request
from pathlib import Path

USER = "syedukkashah"
OUT = Path(__file__).parent / "assets"

THEMES = {
    "light": dict(
        sky=["#d9b48a", "#ecd2ac", "#f8e8cd"], ink="#4a2114", soft="#7d472a",
        orb="#fff8e8", glow="#fff1d2",
        # far to near: lit slope top, lit slope bottom, shadow top, shadow bottom
        dunes=[("#e6c196", "#efd4b0", "#d3a477", "#e6c49c"),
               ("#dfa970", "#e8c091", "#b9784a", "#d6a273"),
               ("#d38f51", "#dba36a", "#96522f", "#bd7a4a"),
               ("#c07238", "#a85a2b", "#642d1b", "#7c3b20")],
        dust="#fff3dc", figure="#2a110b",
        worm=("#8a5230", "#5c2d1a"), maw="#2a110b", tooth="#f3dcb8"),
    "dark": dict(
        sky=["#070b14", "#121d2d", "#33465a"], ink="#efe0c8", soft="#c9ab86",
        orb="#e9e2d3", glow="#9fb4c8",
        dunes=[("#3c4f62", "#40566a", "#2b3b4d", "#374b5e"),
               ("#46566a", "#33455a", "#1d2a3b", "#27384b"),
               ("#5a6070", "#33404f", "#131d2b", "#1b2838"),
               ("#77695f", "#38343a", "#0a101a", "#0d141f")],
        dust="#cfd8df", figure="#04070c",
        worm=("#8b776a", "#40383a"), maw="#05070c", tooth="#e3cda9"),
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
    " ": (.55, ""),
}


def lettering(text, x, y, size, gap, color, weight, anchor="start"):
    """Text as strokes, because images on GitHub cannot load fonts."""
    width = sum(GLYPHS[c][0] * size + gap for c in text) - gap
    x -= {"start": 0, "middle": width / 2, "end": width}[anchor]
    out = []
    for c in text:
        w, d = GLYPHS[c]
        if d:
            out.append(f'<path transform="translate({x:.1f} {y:.1f}) scale({size})" d="{d}"/>')
        x += w * size + gap
    return (f'<g fill="none" stroke="{color}" stroke-width="{weight / size:.4f}" '
            f'stroke-miterlimit="8">{"".join(out)}</g>')


def gradient(id_, *stops, radial=False):
    tag = "radialGradient" if radial else "linearGradient"
    direction = "" if radial else ' x2="0" y2="1"'
    body = "".join(f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o, c, a in stops)
    return f'<{tag} id="{id_}"{direction}>{body}</{tag}>'


def svg(w, h, title, defs, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img">'
            f"<title>{title}</title><defs>{defs}</defs>"
            "<style>"
            ".wind{stroke-dasharray:3 19 1 31 5 23 2 41;animation:blow 5s linear infinite}"
            "@keyframes blow{from{stroke-dashoffset:125}to{stroke-dashoffset:0}}"
            ".star{animation:dim 6s ease-in-out infinite alternate}@keyframes dim{to{opacity:.25}}"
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


def figure(x, y, h, color):
    """A robed walker, feet at (x, y)."""
    return (f'<path transform="translate({x} {y}) scale({h / 10})" fill="{color}" '
            'd="M-1.7 .4C-2-3-1.6-6.4-.9-7.7C-1.1-9.4-.5-10 .2-10C1-10 1.4-9.3 1.1-7.8'
            'C1.8-6.2 1.7-3 2.3 .4Z"/>')


def hero(t, night):
    W, H = 1600, 820
    rng = random.Random(10191)
    defs = [gradient("sky", (0, t["sky"][0], 1), (.45, t["sky"][1], 1), (.8, t["sky"][2], 1)),
            gradient("glow", (0, t["glow"], .85), (.35, t["glow"], .35), (1, t["glow"], 0), radial=True),
            gradient("fade", (0, "#fff", 1), (.86, "#fff", 1), (1, "#fff", 0)),
            '<mask id="edge"><rect width="1600" height="820" fill="url(#fade)"/></mask>']
    for i, (a, b, c, d) in enumerate(t["dunes"]):
        defs += [gradient(f"lit{i}", (0, a, 1), (1, b, 1)), gradient(f"shade{i}", (0, c, 1), (1, d, 1))]

    b = [f'<rect width="{W}" height="{H}" fill="url(#sky)"/>']
    if night:
        for _ in range(130):
            x, y, r = rng.uniform(0, W), rng.uniform(0, 430), rng.choice([.8, 1, 1.2, 1.8])
            cls = f' class="star" style="animation-delay:-{rng.uniform(0, 12):.1f}s"' if r > 1.1 else ""
            b.append(f'<circle{cls} cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="#e8eef4" opacity="{rng.uniform(.35, .9):.2f}"/>')
        # Two moons. The larger carries the desert mouse, Muad'Dib.
        b.append('<circle cx="1130" cy="400" r="330" fill="url(#glow)" opacity=".55"/>'
                 f'<circle cx="1130" cy="400" r="104" fill="{t["orb"]}"/>'
                 '<g fill="#b3ab9d" transform="translate(1126 408)">'
                 '<ellipse cx="4" cy="18" rx="33" ry="25" transform="rotate(-24 4 18)"/>'
                 '<circle cx="36" cy="-14" r="16"/>'
                 '<ellipse cx="26" cy="-46" rx="9" ry="22" transform="rotate(-14 26 -46)"/>'
                 '<ellipse cx="48" cy="-43" rx="8" ry="20" transform="rotate(16 48 -43)"/>'
                 '<path d="M-18 34C-54 48-74 18-58-14" fill="none" stroke="#b3ab9d" stroke-width="6" stroke-linecap="round"/>'
                 '<path d="M14 38L34 52H8Z"/></g>'
                 f'<circle cx="1352" cy="306" r="34" fill="{t["orb"]}" opacity=".82"/>')
    else:
        b.append('<circle cx="1130" cy="420" r="430" fill="url(#glow)"/>'
                 f'<circle cx="1130" cy="420" r="128" fill="{t["orb"]}"/>')

    b.append(lettering("SYED UKKASHAH", W / 2, 128, 74, 32, t["ink"], 11, "middle"))

    far = [(1440, 500, 1080, 1900, 560, 50), (180, 508, -160, 470, 560, 60), (900, 520, 560, 1240, 562, 70)]
    mid = [(560, 500, 40, 1050, 610, 120), (1290, 540, 860, 1800, 618, 90)]
    near = [(130, 566, -420, 760, 690, 150), (1050, 574, 420, 1720, 700, 190)]
    for i, layer in enumerate((far, mid, near)):
        b.append(f'<rect y="{(558, 606, 684)[i]}" width="{W}" height="300" fill="{t["dunes"][i][1]}"/>')
        b += [dune(*d, i, (640, 720, H)[i]) for d in layer]

    # The nearest crest sweeps across the frame, light above it and shadow below.
    crest = "M-20 742C240 742 430 640 640 652C860 664 960 772 1190 762C1370 754 1480 700 1620 694"
    b.append(f'<path d="{crest}V{H}H-20Z" fill="url(#lit3)"/>'
             f'<path d="M640 652C860 664 960 772 1190 762C1370 754 1480 700 1620 694V{H}H470'
             f'C560 780 760 740 640 652Z" fill="url(#shade3)"/>')
    for x, y, h in ((398, 693, 30), (438, 680, 31), (474, 670, 30), (546, 656, 33)):
        b.append(figure(x, y, h, t["figure"]))
    # Sand lifting off the crests.
    for i, d in enumerate(("M560 645C640 640 720 650 900 700", "M600 641C690 628 780 640 960 676",
                           "M520 497C600 490 690 520 800 548", "M1010 571C1100 562 1200 600 1330 640")):
        b.append(f'<path class="wind" style="animation-delay:-{i * 1.3}s" d="{d}" fill="none" '
                 f'stroke="{t["dust"]}" stroke-width="2" opacity=".6"/>')
    return svg(W, H, "Syed Ukkashah", "".join(defs), f'<g mask="url(#edge)">{"".join(b)}</g>')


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
                      1 + rank % 3, H))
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
        (OUT / f"hero-{name}.svg").write_text(hero(theme, name == "dark"), encoding="utf-8", newline="\n")
        (OUT / f"year-{name}.svg").write_text(year(theme, days), encoding="utf-8", newline="\n")
    print(f"{sum(days.values())} contributions over {len(days)} days")
