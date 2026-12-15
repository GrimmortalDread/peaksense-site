#!/usr/bin/env python3
"""
Pictures and measures of every page (PeakSense docs/site/README.md, the Dec 14 remake, steps 3
and 5): measured, not judged by eye.

    python3 tools/remake_measure.py OUTDIR [page.html ...]

Serves this folder on the PC, opens each page in the system's Chrome with its graphics off, at
1440x900 and at 390x844 as a phone, and writes to OUTDIR a picture of the first screen and of the
whole page (NAME-d.png, NAME-d-full.png, NAME-p.png, NAME-p-full.png) and measures.json:

    sideways     how far the page scrolls sideways, in px (must be 0)
    out          things that stick out past the screen's edge after every box that clips them
    cut          text cut off by its own box
    scrollers    boxes that scroll sideways inside the page (a table that hides its point)
    screens      the page's height in screens
    words        words on the page
    picture      how much of the page is picture, in percent
    first        how much of the first screen is picture of the app, in percent
    smallest     the most-shrunk picture: its file, and what the app's 14 px words come out as
    pictures     how many pictures show

The word and picture counts are taken the way the fault list's were (the board's tools/faults.py),
so the numbers sit beside the Dec 14 ones.
"""
import functools
import http.server
import json
import os
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROME = r"C:/Program Files/Google/Chrome/Application/chrome.exe"
ARGS = ["--disable-gpu", "--disable-gpu-compositing", "--disable-gpu-rasterization", "--disable-accelerated-video-decode",
        "--disable-accelerated-video-encode", "--disable-features=Vulkan,UseSkiaRenderer,CanvasOopRasterization",
        "--hide-scrollbars", "--mute-audio"]
PAGES = ["index.html", "features.html", "pro.html", "compare.html", "faq.html", "privacy.html", "terms.html", "data-deletion.html"]

MEASURE = r"""() => {
  const W = innerWidth, VH = innerHeight, H = document.documentElement.scrollHeight;
  const shown = e => { const s = getComputedStyle(e); return s.display !== 'none' && s.visibility !== 'hidden' && !e.closest('[hidden]'); };
  const imgs = [];
  for (const i of document.images) {
    const r = i.getBoundingClientRect();
    if (r.width < 40 || r.height < 40 || !shown(i) || !i.naturalWidth) continue;
    imgs.push({ src: (i.currentSrc || i.src).split('/').slice(-2).join('/'), w: Math.round(r.width), h: Math.round(r.height),
      top: r.top + scrollY, left: r.left, nat: i.naturalWidth, scale: +(r.width / i.naturalWidth).toFixed(3),
      app: /(^|\/)(app|shots)\//.test(new URL(i.currentSrc || i.src).pathname) || /app-home/.test(i.src) });
  }
  // what of a picture shows: its box cut by every box that clips it
  const seen = (el) => {
    let r = el.getBoundingClientRect(); let box = { l: r.left, t: r.top + scrollY, r: r.right, b: r.bottom + scrollY };
    for (let p = el.parentElement; p && p !== document.documentElement; p = p.parentElement) {
      const s = getComputedStyle(p);
      if (/(hidden|clip|auto|scroll)/.test(s.overflowX + s.overflowY)) {
        const q = p.getBoundingClientRect();
        box = { l: Math.max(box.l, q.left), t: Math.max(box.t, q.top + scrollY), r: Math.min(box.r, q.right), b: Math.min(box.b, q.bottom + scrollY) };
      }
    }
    return box;
  };
  let area = 0, first = 0;
  for (const i of document.images) {
    if (!shown(i) || !i.naturalWidth) continue;
    const r0 = i.getBoundingClientRect(); if (r0.width < 40 || r0.height < 40) continue;
    const b = seen(i); const w = Math.max(0, Math.min(b.r, W) - Math.max(b.l, 0)), h = Math.max(0, b.b - b.t);
    area += w * h;
    const isApp = /\/(app|shots)\//.test(i.currentSrc || i.src) || /app-home/.test(i.currentSrc || i.src);
    if (isApp) first += w * Math.max(0, Math.min(b.b, VH) - Math.max(b.t, 0));
  }
  const out = [], cut = [], scrollers = [];
  for (const e of document.body.querySelectorAll('*')) {
    if (!shown(e)) continue;
    const r = e.getBoundingClientRect(); if (r.width < 2 || r.height < 2) continue;
    const s = getComputedStyle(e);
    if (s.position === 'fixed') continue;
    const b = seen(e);
    if (b.r - b.l > 1 && b.b - b.t > 1 && (b.r > W + 1 || b.l < -1)) out.push((e.tagName + '.' + (e.className || '')).slice(0, 60) + ' ' + Math.round(b.l) + '..' + Math.round(b.r));
    if (/(hidden|clip)/.test(s.overflowX) && e.scrollWidth > e.clientWidth + 1 && e.clientWidth > 8 && (e.innerText || '').trim() && !e.querySelector('img, picture, svg, video') && s.textOverflow !== 'ellipsis')
      cut.push((e.tagName + '.' + (e.className || '')).slice(0, 60) + ' ' + (e.innerText || '').trim().slice(0, 40));
    if (/(auto|scroll)/.test(s.overflowX) && e.scrollWidth > e.clientWidth + 1) scrollers.push((e.tagName + '.' + (e.className || '')).slice(0, 60) + ' ' + e.scrollWidth + ' in ' + e.clientWidth);
  }
  const apps = imgs.filter(i => i.app && i.nat >= 200);
  const small = apps.slice().sort((a, b) => a.scale - b.scale)[0];
  return { sideways: document.documentElement.scrollWidth - W, out, cut, scrollers,
    screens: +(H / VH).toFixed(1), height: H, words: (document.body.innerText || '').split(/\s+/).filter(Boolean).length,
    picture: +(100 * area / (W * H)).toFixed(1), first: +(100 * first / (W * VH)).toFixed(1),
    smallest: small ? { src: small.src, shown: small.w, of: small.nat, words14: +(14 * small.scale).toFixed(1) } : null,
    pictures: imgs.length, imgs };
}"""

READY = """async () => {
  await document.fonts.ready;
  const imgs = [...document.images].filter(i => { const s = getComputedStyle(i); return s.display !== 'none' && !i.closest('[hidden]'); });
  imgs.forEach(i => { i.loading = 'eager'; });
  await Promise.all(imgs.map(i => i.complete ? null : new Promise(r => { i.onload = i.onerror = r; setTimeout(r, 6000); })));
}"""


def serve():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def main(argv):
    if not argv:
        print(__doc__)
        return 1
    out = argv[0]
    pages = argv[1:] or [p for p in PAGES if os.path.exists(os.path.join(ROOT, p))]
    os.makedirs(out, exist_ok=True)
    srv = serve()
    found = {}
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=CHROME, headless=True, args=ARGS)
            for key in ("d", "p"):
                for name in pages:
                    if key == "d":
                        ctx = b.new_context(viewport={"width": 1440, "height": 900}, locale="en-US", reduced_motion="reduce")
                    else:
                        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True,
                                            has_touch=True, locale="en-US", reduced_motion="reduce")
                    page = ctx.new_page()
                    page.goto(f"http://127.0.0.1:{srv.server_port}/{name}?still", wait_until="load", timeout=60000)
                    page.evaluate(READY)
                    vh = 900 if key == "d" else 844
                    h = page.evaluate("document.documentElement.scrollHeight")
                    for y in range(0, h, vh):          # (walk the page, so whatever comes into view has come)
                        page.evaluate(f"window.scrollTo(0, {y})")
                        page.wait_for_timeout(120)
                    page.evaluate("window.scrollTo(0, 0)")
                    page.wait_for_timeout(900)
                    stem = os.path.splitext(name)[0]
                    m = page.evaluate(MEASURE)
                    found[f"{stem}-{key}"] = m
                    page.screenshot(path=os.path.join(out, f"{stem}-{key}.png"))
                    page.screenshot(path=os.path.join(out, f"{stem}-{key}-full.png"), full_page=True)
                    ctx.close()
                    s = m["smallest"]
                    print(f"{stem}-{key}: sideways {m['sideways']}, out {len(m['out'])}, cut {len(m['cut'])}, scrollers {len(m['scrollers'])}, "
                          f"{m['screens']} screens, {m['words']} words, picture {m['picture']}%, first screen {m['first']}%, "
                          f"{m['pictures']} pictures, smallest {s['src'] + ' 14px->' + str(s['words14']) if s else 'none'}")
                    for kind in ("out", "cut", "scrollers"):
                        for line in m[kind][:6]:
                            print(f"    {kind}: {line}")
            b.close()
    finally:
        srv.shutdown()
    with open(os.path.join(out, "measures.json"), "w", encoding="utf-8") as f:
        json.dump(found, f, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
