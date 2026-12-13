#!/usr/bin/env python3
"""Generate assets/tech-stack.svg: a Tokyo Night language-donut card.

Reads the public repositories of GITHUB_LOGIN, sums bytes per language and
renders a terminal-styled SVG with a donut chart and per-language bars.

Env vars:
  GITHUB_LOGIN  - github username (default: isaakito)
  GITHUB_TOKEN  - optional token (falls back to GH_TOKEN, then anonymous)
  OUT_PATH      - output svg path (default: assets/tech-stack.svg)
"""

import json
import math
import os
import urllib.request
from xml.sax.saxutils import escape as xml_escape

LOGIN = os.environ.get("GITHUB_LOGIN", "isaakito")
OUT_PATH = os.environ.get("OUT_PATH", "assets/tech-stack.svg")
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")

BG_COLOR = "#1a1b26"
TITLEBAR_COLOR = "#16161e"
TITLE_TEXT_COLOR = "#7a88cf"
HEADER_COLOR = "#7aa2f7"
LABEL_COLOR = "#c0caf5"
MUTED_COLOR = "#565f89"
BORDER_COLOR = "#1f2335"
PALETTE = ["#7aa2f7", "#bb9af7", "#f7768e", "#e0af68",
           "#9ece6a", "#7dcfff", "#ff9e64", "#c0caf5"]

TITLEBAR_H = 34
WIDTH = 820
HEIGHT = 430


def api(url):
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "isaakito-tech-stack-card",
        },
    )
    if TOKEN:
        req.add_header("Authorization", "Bearer " + TOKEN)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch_languages():
    repos = api(f"https://api.github.com/users/{LOGIN}/repos?per_page=100&type=owner")
    totals = {}
    for repo in repos:
        if repo.get("fork"):
            continue
        langs = api(repo["languages_url"])
        for name, value in langs.items():
            totals[name] = totals.get(name, 0) + value
    return totals


def polar(cx, cy, radius, degrees):
    angle = math.radians(degrees - 90)
    return cx + radius * math.cos(angle), cy + radius * math.sin(angle)


def sector(cx, cy, r_out, r_in, a0, a1):
    large = 1 if (a1 - a0) > 180 else 0
    x0, y0 = polar(cx, cy, r_out, a0)
    x1, y1 = polar(cx, cy, r_out, a1)
    x2, y2 = polar(cx, cy, r_in, a1)
    x3, y3 = polar(cx, cy, r_in, a0)
    return (
        f"M {x0:.2f} {y0:.2f} A {r_out} {r_out} 0 {large} 1 {x1:.2f} {y1:.2f} "
        f"L {x2:.2f} {y2:.2f} A {r_in} {r_in} 0 {large} 0 {x3:.2f} {y3:.2f} Z"
    )


def build_svg(langs):
    items = sorted(langs.items(), key=lambda kv: kv[1], reverse=True)
    if len(items) > 5:
        head = items[:5]
        rest = sum(value for _, value in items[5:])
        items = head + [("Otros", rest)]
    if not items:
        items = [("Sin datos", 1)]

    total = sum(value for _, value in items)
    rows = []
    for i, (name, value) in enumerate(items):
        rows.append((name, value / total * 100, PALETTE[i % len(PALETTE)]))
    rows.sort(key=lambda row: row[1], reverse=True)

    cx, cy = 205, 268
    r_out, r_in = 124, 82
    gap = 1.6
    angle = 0.0
    slices = []
    for i, (name, pct, color) in enumerate(rows):
        a0 = angle + gap / 2
        a1 = angle + pct / 100 * 360 - gap / 2
        if a1 <= a0:
            a1 = a0 + 0.4
        slices.append(
            f'<path d="{sector(cx, cy, r_out, r_in, a0, a1)}" fill="{color}" '
            f'class="slice" style="animation-delay:{0.15 + i * 0.09:.2f}s" />'
        )
        angle += pct / 100 * 360

    legend_x = 392
    legend_y = 150
    row_h = 52
    legend = []
    for i, (name, pct, color) in enumerate(rows):
        y = legend_y + i * row_h
        delay = 0.45 + i * 0.1
        legend.append(
            f'<g class="legend-row" style="animation-delay:{delay:.2f}s">'
            f'<rect x="{legend_x}" y="{y - 11}" width="12" height="12" rx="3" fill="{color}" />'
            f'<text x="{legend_x + 22}" y="{y}" class="lang">{xml_escape(name)}</text>'
            f'<text x="{WIDTH - 35}" y="{y}" text-anchor="end" class="pct">{pct:.1f}%</text>'
            f'<rect x="{legend_x + 22}" y="{y + 9}" width="330" height="5" rx="2.5" fill="{BORDER_COLOR}" />'
            f'<rect x="{legend_x + 22}" y="{y + 9}" width="{330 * pct / 100:.1f}" height="5" rx="2.5" '
            f'fill="{color}" class="bar" style="animation-delay:{delay + 0.15:.2f}s" />'
            f"</g>"
        )

    top_name, top_pct, _ = rows[0]

    return f'''<svg width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Lenguajes principales de {xml_escape(LOGIN)}">
  <defs>
    <style>
      .titletext {{ font-family: 'Courier New', monospace; font-size: 13px; fill: {TITLE_TEXT_COLOR}; }}
      .header {{ font-family: 'Courier New', monospace; font-size: 18px; font-weight: bold; fill: {HEADER_COLOR}; }}
      .muted {{ font-family: 'Courier New', monospace; font-size: 11px; fill: {MUTED_COLOR}; }}
      .lang {{ font-family: 'Courier New', monospace; font-size: 14px; font-weight: bold; fill: {LABEL_COLOR}; }}
      .pct {{ font-family: 'Courier New', monospace; font-size: 13px; font-weight: bold; fill: {LABEL_COLOR}; }}
      .center-name {{ font-family: 'Courier New', monospace; font-size: 27px; font-weight: bold; fill: {LABEL_COLOR}; }}
      .center-pct {{ font-family: 'Courier New', monospace; font-size: 16px; font-weight: bold; fill: {HEADER_COLOR}; }}
      .slice, .legend-row, .bar {{ animation: fadeIn 0.6s cubic-bezier(0.22, 1, 0.36, 1) both; }}
      .bar {{ transform-box: fill-box; transform-origin: left center; animation: growBar 0.8s cubic-bezier(0.2, 0.8, 0.2, 1) both; }}
      @keyframes fadeIn {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
      @keyframes growBar {{ from {{ opacity: 0; transform: scaleX(0); }} to {{ opacity: 1; transform: scaleX(1); }} }}
      @media (prefers-reduced-motion: reduce) {{
        .slice, .legend-row, .bar {{ animation: none !important; opacity: 1 !important; transform: none !important; }}
      }}
    </style>
  </defs>

  <rect x="0" y="0" width="{WIDTH}" height="{HEIGHT}" rx="10" fill="{BG_COLOR}" />
  <path d="M0,10 a10,10 0 0 1 10,-10 h{WIDTH - 20} a10,10 0 0 1 10,10 v{TITLEBAR_H - 10} h-{WIDTH} z"
        fill="{TITLEBAR_COLOR}" />
  <circle cx="24" cy="{TITLEBAR_H / 2:.0f}" r="6" fill="#ff5f57" />
  <circle cx="46" cy="{TITLEBAR_H / 2:.0f}" r="6" fill="#febc2e" />
  <circle cx="68" cy="{TITLEBAR_H / 2:.0f}" r="6" fill="#28c840" />
  <text x="{WIDTH / 2:.0f}" y="{TITLEBAR_H / 2 + 5:.0f}" text-anchor="middle" class="titletext">{xml_escape(LOGIN)}@github: ~</text>
  <line x1="0" y1="{TITLEBAR_H}" x2="{WIDTH}" y2="{TITLEBAR_H}" stroke="{BORDER_COLOR}" stroke-width="1" />

  <text x="32" y="72" class="header">Uso de lenguajes</text>
  <text x="32" y="93" class="muted">distribución por bytes en repositorios públicos</text>

  {"".join(slices)}

  <text x="{cx}" y="{cy - 4}" text-anchor="middle" class="center-name">{xml_escape(top_name)}</text>
  <text x="{cx}" y="{cy + 24}" text-anchor="middle" class="center-pct">{top_pct:.1f}%</text>
  <text x="{cx}" y="{cy + 46}" text-anchor="middle" class="muted">del código público</text>

  {"".join(legend)}
</svg>
'''


def main():
    langs = fetch_languages()
    svg = build_svg(langs)
    os.makedirs(os.path.dirname(OUT_PATH) or ".", exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"wrote {OUT_PATH} ({len(langs)} languages)")


if __name__ == "__main__":
    main()
