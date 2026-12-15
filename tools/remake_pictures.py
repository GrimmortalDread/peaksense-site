#!/usr/bin/env python3
"""
The remake's pictures (PeakSense docs/site/README.md, "Dec 14: the second remake", step 3).

    python3 tools/remake_pictures.py FOLDER     # FOLDER holds the real pictures of the app

FOLDER is the board's `real` folder: each page of the app at 1440x900 (NAME.png) and at double
size (NAME@2x.png), taken from a private copy of the owner's library. This cuts the pieces the
three Homes show and writes them to app/r/ as NAME.webp and NAME@2x.webp. A cut is given in the
1440x900 picture's own pixels, so a piece shown at its own width is the app at its real size.

Two pictures are never used as they were taken, and their cuts here keep clear of what's wrong in them:
- library: the second stream's clip is a recording of a browser with a sign-in address in it
  (readable at double size). Every Library cut ends above it (y 728).
- streams: the list's thumbnails are recordings of the owner's desktop, one of them a Google
  console page. The Streams cuts are the bar and the first row. A retake needs a stream of a game.
Both pictures have that part painted over in their own background as they are opened (PAINT), so
no file made here holds it. A page that shows the painted part says so beside it.
"""
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "app", "r")

# name: (picture, left, top, right, bottom)
CUTS = {
    # whole windows
    "w-home": ("home", 0, 0, 1440, 900),
    "w-live": ("live", 0, 0, 1440, 900),
    "w-chat": ("chat", 0, 0, 1440, 900),
    "w-games": ("games", 0, 0, 1440, 900),
    "w-streams": ("streams", 0, 0, 1440, 900),
    "w-library": ("library", 0, 0, 1440, 900),
    "w-editor": ("editor", 0, 0, 1440, 900),
    "w-publish": ("publish", 0, 0, 1440, 900),
    "w-insights": ("insights", 0, 0, 1440, 900),
    "w-brand": ("brand", 0, 0, 1440, 900),
    # Home
    "home-games": ("home", 256, 20, 1424, 182),
    "home-game1": ("home", 256, 20, 644, 182),
    "home-last": ("home", 256, 250, 1424, 436),
    "home-clips": ("home", 256, 436, 1424, 900),
    "home-slice": ("home", 256, 20, 736, 620),
    # Live
    "live-checks": ("live", 264, 82, 1408, 410),
    "live-slice": ("live", 264, 82, 744, 682),
    "live-run": ("live", 272, 92, 960, 356),
    "live-run-p": ("live", 272, 92, 752, 356),
    # Chat
    "chat-preview": ("chat", 926, 58, 1408, 745),
    "chat-slice": ("chat", 926, 58, 1408, 661),
    "chat-from": ("chat", 264, 58, 908, 306),
    "chat-from-p": ("chat", 264, 58, 744, 306),
    # Games
    "games-covers": ("games", 280, 205, 1392, 835),
    "games-two": ("games", 280, 205, 837, 835),
    "games-one": ("games", 289, 214, 551, 826),
    # Streams (see the note above)
    "streams-top": ("streams", 264, 62, 1408, 348),
    "streams-slice": ("streams", 264, 62, 744, 662),
    "streams-row": ("streams", 264, 226, 1408, 348),
    "streams-row-p": ("streams", 264, 226, 744, 348),
    # Library (see the note above)
    "library-clips": ("library", 256, 150, 1424, 705),
    "library-two": ("library", 256, 150, 720, 705),
    "library-row": ("library", 256, 150, 1424, 655),
    "library-wall": ("library", 256, 192, 814, 592),
    "library-one": ("library", 496, 199, 712, 701),
    # Editor
    "editor-stage": ("editor", 648, 48, 1440, 900),
    "editor-preview": ("editor", 836, 48, 1256, 573),
    "editor-wide": ("editor", 232, 0, 1440, 900),
    # Publish
    "publish-week": ("publish", 264, 82, 1408, 372),
    "publish-days": ("publish", 446, 176, 920, 366),
    "publish-slice": ("publish", 440, 100, 920, 700),
    # Insights
    "insights-main": ("insights", 264, 372, 1408, 752),
    "insights-slice": ("insights", 264, 340, 744, 900),
    "insights-tiles": ("insights", 264, 372, 836, 468),
    "insights-views": ("insights", 264, 372, 542, 468),
    "insights-p": ("insights", 264, 372, 744, 752),
    # Brand
    "brand-made": ("brand", 290, 302, 1382, 890),
    "brand-two": ("brand", 290, 302, 836, 890),
    "brand-row": ("brand", 290, 302, 1382, 628),
    "brand-glance": ("brand", 290, 108, 1382, 286),
    "brand-pack": ("brand", 575, 367, 1097, 621),
    "brandch-banners": ("brand-channel", 290, 108, 1382, 800),
}


# picture: (left, top, right, bottom, the pixel whose colour fills it), in the 1440x900 picture's
# pixels. Painted as the picture is opened, so no cut of it can hold what's under the paint.
PAINT = {
    "streams": (265, 350, 1407, 749, (700, 735)),
    "library": (240, 735, 1440, 900, (250, 730)),
}


def opened(src, pic, scale, cache={}):
    key = (pic, scale)
    if key not in cache:
        im = Image.open(os.path.join(src, pic + ("@2x" if scale == 2 else "") + ".png")).convert("RGB")
        if pic in PAINT:
            a, b, c, d, (px, py) = PAINT[pic]
            im.paste(im.getpixel((px * scale, py * scale)), (a * scale, b * scale, c * scale, d * scale))
        cache[key] = im
    return cache[key]


def main(argv):
    if len(argv) != 1 or not os.path.isdir(argv[0]):
        print(__doc__)
        return 1
    src = argv[0]
    os.makedirs(OUT, exist_ok=True)
    total = 0
    for name, (pic, x0, y0, x1, y1) in CUTS.items():
        for scale, tail, q in ((1, "", 88), (2, "@2x", 78)):
            out = os.path.join(OUT, name + tail + ".webp")
            opened(src, pic, scale).crop((x0 * scale, y0 * scale, x1 * scale, y1 * scale)).save(out, "WEBP", quality=q, method=6)
            total += os.path.getsize(out)
    print(f"{len(CUTS)} cuts, {total // 1024} KB in app/r/")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
