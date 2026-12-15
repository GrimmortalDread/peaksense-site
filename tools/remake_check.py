#!/usr/bin/env python3
"""Check the draft Homes of the remake (home-a.html, home-b.html, home-c.html) the way a real Home is checked.

  python tools/remake_check.py            every draft
  python tools/remake_check.py home-b.html

A draft isn't in the menu or the sitemap and tells search engines to stay away, so tools/check.py
on the folder as it stands would hold that against it. So each draft is checked as the Home it
would be: the site is copied to a temp folder, the draft goes in as index.html (the other drafts
left out, its "noindex" line taken off), and tools/check.py runs on the copy with everything on:
the words, the facts, Pro in one section, the links, the download switch both ways, and the page
at 390 px wide. The browser is the PC's own Chrome with its graphics off, so the graphics card
stays free.

Two more checks that check.py doesn't make, for what these drafts add:
  - a sentence marked data-fact="name" is, word for word, that line in site-facts.json
    (data-fact="free_line", data-fact="groups.live.pro");
  - every dollar figure on a draft is the price, or is on compare.html, where each is sourced.

Exit 1 when anything is found.
"""
import html
import importlib.util
import json
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DRAFTS = ["home-a.html", "home-b.html", "home-c.html"]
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


def as_home(draft, dest):
    """The site in dest with this draft as its Home."""
    shutil.copytree(ROOT, dest, ignore=shutil.ignore_patterns(".git", "__pycache__", *DRAFTS))
    raw = open(os.path.join(ROOT, draft), encoding="utf-8").read()
    raw = re.sub(r'\s*<meta name="robots" content="noindex">', "", raw)
    with open(os.path.join(dest, "index.html"), "w", encoding="utf-8", newline="") as f:
        f.write(raw)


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
    for m in re.finditer(r'data-usual="([\d.]+)"', main):          # (direction B's bill adds these up)
        if "$" + m.group(1) not in known:
            out.append(("a figure in the bill that isn't on Compare", m.group(1)))
    return out


def main(argv=None):
    drafts = [a for a in (argv if argv is not None else sys.argv[1:]) if not a.startswith("-")] or DRAFTS
    check = load_check()
    check.browser_finds = gpu_off_browser(check)
    facts = json.load(open(os.path.join(ROOT, "site-facts.json"), encoding="utf-8"))
    bad = 0
    for draft in drafts:
        raw = open(os.path.join(ROOT, draft), encoding="utf-8").read()
        found = [(draft, w, where) for w, where in fact_finds(raw, facts) + money_finds(raw, facts)]
        with tempfile.TemporaryDirectory(prefix="ps-remake-") as tmp:
            dest = os.path.join(tmp, "site")
            as_home(draft, dest)
            for name, what, where in check.check(dest):
                found.append((draft if name == "index.html" else name, what, where))
            notes = [n for n in getattr(check.check, "notes", []) if n[0] == "index.html"]
        print(f"{draft}: {len(found)} to fix, {len(notes)} to read")
        for name, what, where in found:
            print(f"  FIX  {name}: {what}  {where}")
        for name, what, where in notes:
            print(f"  read {what}  {where}")
        bad += len(found)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
