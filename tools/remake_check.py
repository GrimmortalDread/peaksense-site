#!/usr/bin/env python3
"""The site's check with the graphics card left alone, and two checks more.

  python tools/remake_check.py

tools/check.py runs on the site as it stands with everything on: the words, the facts, Pro in one
section, the links, the sitemap, the download switch both ways, and every page at 390 px wide. Its
browser pass is swapped for one on the PC's own Chrome with its graphics off, so the graphics card
stays free (check.py's own pass starts a browser that uses it).

Two more checks that check.py doesn't make:
  - a sentence marked data-fact="name" is, word for word, that line in site-facts.json
    (data-fact="free_line", data-fact="groups.live.pro");
  - every dollar figure on a page is the price, $0, or is on compare.html, where each is sourced.

It began as the check for the three draft Homes of the Dec 14 remake (step 3); the owner picked
one, it became Home, and this now checks the whole site. Exit 1 when anything is found.
"""
import html
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CHROME = os.environ.get("PEAKSENSE_CHROME", "C:/Program Files/Google/Chrome/Application/chrome.exe")
GPU_OFF = ["--disable-gpu", "--disable-gpu-compositing", "--disable-gpu-rasterization",
           "--disable-accelerated-video-decode", "--disable-accelerated-video-encode",
           "--disable-features=Vulkan,UseSkiaRenderer,CanvasOopRasterization", "--hide-scrollbars", "--mute-audio"]


def load_check():
    spec = importlib.util.spec_from_file_location("site_check", os.path.join(HERE, "check.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, HERE)
    spec.loader.exec_module(mod)
    return mod


def gpu_off_browser(check):
    """check.py's phone-width pass, on this PC's Chrome with its graphics off."""
    def finds(root, names, notes=None):
        from playwright.sync_api import sync_playwright
        import functools
        import http.server
        import threading

        class Quiet(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *a):
                pass
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=root))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        out = []
        try:
            with sync_playwright() as p:
                kw = {"executable_path": CHROME} if os.path.exists(CHROME) else {}
                b = p.chromium.launch(args=GPU_OFF, **kw)
                for name in names:
                    pg = b.new_page(viewport={"width": 390, "height": 844})
                    pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
                    pg.goto(f"http://127.0.0.1:{srv.server_port}/{name}")
                    pg.wait_for_timeout(300)
                    wide = pg.evaluate("document.documentElement.scrollWidth - innerWidth")
                    if wide > 0:
                        out.append((name, "wider than the screen at 390 px", f"{wide} px"))
                    for src, waiting in pg.evaluate(check.PICTURES):
                        if waiting:
                            if notes is not None:
                                notes.append((name, "a picture waiting to be taken", src))
                        else:
                            out.append((name, "a picture that doesn't load", src))
                    pg.close()
                b.close()
        finally:
            srv.shutdown()
        return out
    return finds


def said(raw):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", raw))).strip()


def fact(facts, path):
    at = facts
    for key in path.split("."):
        if isinstance(at, list):
            at = next((x for x in at if x.get("id") == key), None)
        else:
            at = (at or {}).get(key)
        if at is None:
            return None
    return at


def fact_finds(raw, facts):
    out = []
    for m in re.finditer(r'<(\w+)[^>]*\sdata-fact="([^"]+)"[^>]*>(.*?)</\1>', raw, re.S):
        want = fact(facts, m.group(2))
        if want is None:
            out.append(("a sentence marked with a fact that isn't in site-facts.json", m.group(2)))
        elif said(m.group(3)).replace("\u2019", "'") != str(want).replace("\u2019", "'"):
            out.append(("a sentence that isn't its line in site-facts.json", f"{m.group(2)}: {said(m.group(3))[:80]}"))
    return out


def money_finds(raw, facts):
    """Each dollar figure in the page's own words is the price, $0, or one compare.html gives a source for."""
    known = set(re.findall(r"\$[\d,]+(?:\.\d+)?", said(open(os.path.join(ROOT, "compare.html"), encoding="utf-8").read())))
    known |= {"$" + str(facts["price"]), "$0"}
    main = raw[raw.find("<main"):raw.find("</main>")]
    out = []
    for fig in sorted(set(re.findall(r"\$[\d,]+(?:\.\d+)?", said(main)))):
        if fig not in known:
            out.append(("a dollar figure that isn't the price and isn't on Compare", fig))
    return out


def main(argv=None):
    check = load_check()
    check.browser_finds = gpu_off_browser(check)
    facts = json.load(open(os.path.join(ROOT, "site-facts.json"), encoding="utf-8"))
    found = []
    for name in check.pages(ROOT):
        if name in check.LEGAL:
            continue
        raw = open(os.path.join(ROOT, name), encoding="utf-8").read()
        found += [(name, w, where) for w, where in fact_finds(raw, facts) + money_finds(raw, facts)]
    found += check.check(ROOT)
    notes = getattr(check.check, "notes", [])
    print(f"{len(found)} to fix, {len(notes)} to read")
    for name, what, where in found:
        print(f"  FIX  {name}: {what}  {where}")
    for name, what, where in notes:
        print(f"  read {name}: {what}  {where[:90]}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
