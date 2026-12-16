#!/usr/bin/env python3
"""
og.png, the picture a link to peaksense.net shows on Discord, X and the rest, from
brand/og.html (the owner's pick, Dec 15: the app's own chat, clip and posts, so it reads
as a streamer's toolkit). Its headline is the site's one line (tools/facts.py LINE) said
short: "Everything around your stream. Free."

    python3 tools/og.py           # draw og.png
    python3 tools/og.py --check   # exit 1 if brand/og.html's headline isn't the line's

It draws the page in Chromium through Playwright and saves 1200 x 630. When the picture
changes, give its address in the pages a new ?v= so Discord and X fetch it again.
"""
import os
import pathlib
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from facts import LINE, ROOT  # noqa: E402

PAGE = os.path.join(ROOT, "brand", "og.html")
PNG = os.path.join(ROOT, "og.png")


def headline_of(page):
    m = re.search(r"<h1>(.*?)</h1>", page, re.S)
    return " ".join(re.sub(r"<[^>]*>", " ", m.group(1)).split()) if m else None


def headline():
    """The line, short: what comes after "the free app for", then Free."""
    said = LINE.lower().split("free app for ", 1)[-1]
    return said[0].upper() + said[1:] + ". Free."


def main(argv):
    said = headline_of(open(PAGE, encoding="utf-8").read())
    if said != headline():
        print(f"brand/og.html says {said!r}, not {headline()!r}: change its h1, then run python3 tools/og.py")
        return 1
    if "--check" in argv:
        return 0
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--allow-file-access-from-files"])
        pg = b.new_page(viewport={"width": 1200, "height": 630})
        pg.goto(pathlib.Path(PAGE).as_uri(), wait_until="networkidle")
        pg.evaluate("document.fonts.ready")
        pg.screenshot(path=PNG, clip={"x": 0, "y": 0, "width": 1200, "height": 630})
        b.close()
    print(f"og.png: {said}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
