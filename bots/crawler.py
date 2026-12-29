"""A small web crawler for my profile page.

It visits a fixed list of my own public pages, records what it finds in
bots/crawl.json, and draws assets/crawler.svg and assets/crawler-mobile.svg.
It uses only the Python standard library.
"""
import datetime as dt
import html
import json
import math
import os
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "bots" / "crawl.json"
USER = "PrahaladKrishnakumar"
COLOURS = {"A": "#4CC27C", "C": "#5AA9FF", "G": "#F2B33D", "T": "#FF7276"}
INK, MUTE, RULE, BG = "#F0F6FC", "#A3AFBE", "#22303F", "#0A1018"


def get(url, as_json=True):
    headers = {"User-Agent": f"{USER}-profile-crawler", "Accept": "application/json" if as_json else "text/html"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=20) as reply:
        body = reply.read()
    return json.loads(body) if as_json else body


def day(text):
    d = dt.date.fromisoformat(text[:10])
    return f"{d.day} {d:%b %Y}"


def repo(name):
    return "code pushed " + day(get(f"https://api.github.com/repos/{USER}/{name}")["pushed_at"])


def portfolio():
    size = len(get(f"https://{USER.lower()}.github.io/{USER}/", as_json=False))
    return f"online, {size // 1024} kB"


def paper():
    n = get("https://api.crossref.org/works/10.3389/fmolb.2026.1745654")["message"].get("is-referenced-by-count", 0)
    return f"cited {n} time{'s' if n != 1 else ''}" if n else "published 10 Mar 2026"


def orcid():
    n = len(get("https://pub.orcid.org/v3.0/0009-0003-1769-5902/works")["group"])
    return f"{n} work{'s' if n != 1 else ''} listed"


# name on the page, colour, function that visits the page
PAGES = [
    ("portfolio", "A", portfolio),
    ("pipelines", "A", lambda: repo("Bioinformatics-Pipelines")),
    ("chembinder", "C", lambda: repo("ChemBinder-ML-Automated-Virtual-Screening-Pipeline")),
    ("E3 review", "C", paper),
    ("ORCID", "T", orcid),
    ("clisub", "G", lambda: repo("clinical-survival-bench")),
]


def crawl():
    old = json.loads(STATE.read_text()) if STATE.exists() else {}
    found = {}
    for name, _, visit in PAGES:
        try:
            found[name] = visit()
        except Exception as error:  # one page that is down must not stop the others
            print(f"{name}: {type(error).__name__}", file=sys.stderr)
            found[name] = old.get("found", {}).get(name, "no answer yet")
    now = dt.datetime.now(dt.timezone.utc).date().isoformat()
    state = {"date": now, "found": found}
    STATE.write_text(json.dumps(state, indent=2) + "\n")
    return state


def text(x, y, s, size=15, fill=INK, anchor="start", weight=500):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
            f'font-weight="{weight}">{html.escape(s)}</text>')


def frame(w, h):
    """The dark screen that all panels on the page share."""
    c = 16
    grid = "".join(f"M{x} 1V{h - 1}" for x in range(40, w, 40)) + "".join(f"M1 {y}H{w - 1}" for y in range(40, h, 40))
    corner = (f"M1 {c + 22}V{c}L{c} 1H{c + 26}M{w - c - 26} 1H{w - 1}V26"
              f"M{w - 1} {h - c - 22}V{h - c}L{w - c} {h - 1}H{w - c - 26}M{c + 26} {h - 1}H1V{h - 26}")
    return (f'<path d="M{c} 1H{w - 1}V{h - c}L{w - c} {h - 1}H1V{c}Z" fill="{BG}" stroke="{RULE}" stroke-width="1.5"/>'
            f'<path d="{grid}" stroke="#121C28"/><path d="{corner}" fill="none" stroke="{COLOURS["C"]}" stroke-width="2.5"/>')


def draw(state, mobile):
    w, h = (420, 640) if mobile else (880, 400)
    cx, cy, r = (210, 226, 128) if mobile else (236, 222, 132)
    n, cycle = len(PAGES), 24
    angle = [math.radians(-90 + i * 360 / n) for i in range(n)]
    at = lambda i, k=1.0: (cx + r * k * math.cos(angle[i % n]), cy + r * k * math.sin(angle[i % n]))
    out = [frame(w, h), text(24, 38, "WEB CRAWLER", 19, INK, weight=700)]
    out.append(text(w - 24, 38, "last crawl " + day(state["date"]), 15, MUTE, "end"))
    # the web: spokes and rings
    web = "".join(f"M{cx} {cy}L{at(i, 1)[0]:.1f} {at(i, 1)[1]:.1f}" for i in range(n))
    for k in (0.25, 0.5, 0.75, 1):
        web += "M" + "".join(
            (f"{at(i, k)[0]:.1f} {at(i, k)[1]:.1f}Q{cx + (at(i, k)[0] + at(i + 1, k)[0] - 2 * cx) / 2 * .88:.1f} "
             f"{cy + (at(i, k)[1] + at(i + 1, k)[1] - 2 * cy) / 2 * .88:.1f} ") for i in range(n)) + f"{at(0, k)[0]:.1f} {at(0, k)[1]:.1f}"
    out.append(f'<path d="{web}" fill="none" stroke="#5C7086" stroke-width="1.4"/>')
    names = []
    for i, (name, base, _) in enumerate(PAGES):
        x, y = at(i)
        col, delay = COLOURS[base], i * cycle / n
        out.append(f'<circle class="ping" style="animation-delay:{delay:.2f}s" cx="{x:.1f}" cy="{y:.1f}" r="9" fill="none" stroke="{col}" stroke-width="2.5"/>'
                   f'<circle cx="{x:.1f}" cy="{y:.1f}" r="8" fill="{col}"/>')
        names.append(text(x, y + (-22 if y < cy else 34), name, 15, INK, "middle", 600))
        # result rows
        rx, ry = (24, 448 + i * 32) if mobile else (452, 104 + i * 48)
        out.append(f'<rect class="row" style="animation-delay:{delay:.2f}s" x="{rx - 10}" y="{ry - 21}" width="{w - rx - 6}" height="{30 if mobile else 34}" rx="4" fill="{col}" opacity="0"/>'
                   f'<rect x="{rx}" y="{ry - 11}" width="11" height="11" rx="2" fill="{col}"/>')
        out.append(text(rx + 22, ry, name, 16, INK, weight=600) + text(rx + (126 if mobile else 140), ry, state["found"][name], 15.5, MUTE))
    # the spider walks along the rim from page to page
    spider = (ROOT / "bots" / "spider.txt").read_text()
    steps = []
    for i in range(n + 1):
        x, y = at(i)
        px, py = at(i + 1)
        turn = 30 + 60 * i
        steps.append(f"{max(0, i / n * 100 - 1.2):.2f}%{{transform:translate({x:.1f}px,{y:.1f}px) rotate({turn - 60 if i else -30}deg)}}")
        if i < n:
            steps.append(f"{i / n * 100 + 1.2:.2f}%{{transform:translate({x:.1f}px,{y:.1f}px) rotate({turn}deg)}}")
    x0, y0 = at(0)
    out.append(f'<g class="walk"><g transform="scale(.46)">{spider}</g><circle r="47" fill="none" stroke="{INK}" stroke-width="1.6" stroke-dasharray="14 60" class="aim"/></g>')
    # the names go on top, with a dark edge, so that the spider never hides them
    out.append(f'<g stroke="{BG}" stroke-width="5" stroke-linejoin="round" paint-order="stroke">{"".join(names)}</g>')
    css = f"""text{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"DejaVu Sans Mono",monospace}}
.walk{{transform:translate({x0:.1f}px,{y0:.1f}px) rotate(30deg);animation:walk {cycle}s linear infinite}}@keyframes walk{{{''.join(steps)}}}
.aim{{animation:aim 7s linear infinite}}@keyframes aim{{to{{transform:rotate(360deg)}}}}
.ping{{transform-box:fill-box;transform-origin:center;opacity:0;animation:ping {cycle}s ease-out infinite}}@keyframes ping{{0%{{opacity:1;transform:none}}7%,100%{{opacity:0;transform:scale(3.4)}}}}
.row{{animation:row {cycle}s infinite}}@keyframes row{{0%{{opacity:0}}1.5%,13%{{opacity:.2}}16%,100%{{opacity:0}}}}
.p,.p2,.q,.q2{{animation:.34s ease-in-out infinite alternate}}.p{{animation-name:lp}}.q{{animation-name:lq}}
@keyframes lp{{from{{transform:rotate(-11deg)}}to{{transform:rotate(11deg)}}}}@keyframes lq{{from{{transform:rotate(11deg)}}to{{transform:rotate(-11deg)}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}"""
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">'
           f"<title>A spider walks around a web of my public pages.</title><style>{css}</style>{''.join(out)}</svg>\n")
    (ROOT / "assets" / f"crawler{'-mobile' if mobile else ''}.svg").write_text(svg)


if __name__ == "__main__":
    result = crawl()
    print(json.dumps(result, indent=2))
    draw(result, False)
    draw(result, True)
