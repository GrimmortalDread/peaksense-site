#!/usr/bin/env python3
"""
og.png, the picture a link to peaksense.net shows on Discord, X and the rest, from
brand/og.svg (PeakSense's assets/brand/social-open-graph.svg, its line under the
logo changed to the site's one line, GAMEPLAN 12.38 WB1).

    python3 tools/og.py           # write brand/og.svg's line from LINE, then og.png
    python3 tools/og.py --check   # exit 1 if brand/og.svg's line isn't LINE

It draws the SVG in Chromium through Playwright (on Windows, for its Segoe UI), sizes
the dark band behind the line to the line's own width, and saves 1200 x 630.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from facts import LINE, ROOT  # noqa: E402

SVG = os.path.join(ROOT, "brand", "og.svg")
PNG = os.path.join(ROOT, "og.png")
TEXT = re.compile(r'(<text id="line"[^>]*>)([^<]*)(</text>)')


def line_of(svg):
    m = TEXT.search(svg)
    return m.group(2) if m else None


def main(argv):
    svg = open(SVG, encoding="utf-8").read()
    if "--check" in argv:
        if line_of(svg) != LINE.upper():
            print(f"brand/og.svg says {line_of(svg)!r}, not the line: run python3 tools/og.py")
            return 1
        return 0
    svg = TEXT.sub(lambda m: m.group(1) + LINE.upper() + m.group(3), svg)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1200, "height": 630})
        pg.set_content('<html><body style="margin:0;background:#0f0d13">' + svg + "</body></html>")
        box = pg.evaluate("(() => { const t = document.getElementById('line').getBBox(); return [t.x, t.width]; })()")
        pad = 17.4
        svg = re.sub(r'<rect id="band" x="[\d.]+" y="([\d.]+)" width="[\d.]+"',
                     lambda m: f'<rect id="band" x="{box[0] - pad:.1f}" y="{m.group(1)}" width="{box[1] + 2 * pad:.1f}"', svg)
        pg.set_content('<html><body style="margin:0;background:#0f0d13">' + svg + "</body></html>")
        pg.screenshot(path=PNG, clip={"x": 0, "y": 0, "width": 1200, "height": 630})
        b.close()
    with open(SVG, "w", encoding="utf-8", newline="\n") as f:
        f.write(svg)
    print(f"og.png: {LINE.upper()} ({box[1]:.0f} px wide)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
