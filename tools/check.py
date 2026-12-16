#!/usr/bin/env python3
"""
The site's check, run before a page goes up (PeakSense GAMEPLAN 12.17, W8).

    python3 tools/check.py              # the whole site
    python3 tools/check.py --no-browser # without the phone-width check (no Playwright)
    python3 tools/check.py --words FILE # only the words, on any page or draft

What it checks, on every page but the three legal ones (their words are the
law's, and the platforms' reviews read them as they are):
- no hidden platform is named (Instagram, Facebook, Threads until Meta's review
  passes), and no offered one the site doesn't name yet (site-facts.json's
  site_waits: Bluesky until one clip has gone out from a real account);
- no "[" placeholder, no stray backslash, no "viral", "instantly" or a count of users;
- the words, as PeakSense's docs/site/README.md "How it is written" rules
  them out where a script can find them (lifted from its
  docs/audit/scripts/31/words.py): the ruled-out words and turns, an em dash,
  a section heading that ends in a full stop, three sentences in a row of four
  words or fewer, and Pro named in more than one section of a page (the menu
  and the footer, which name the Free and Pro page, aren't counted);
- the price and the trial's days are site-facts.json's, which PeakSense's
  tools/site_facts.py writes from the app, and What's new is its release
  notes (tools/whats_new.py);
- the pages match the download switch, download.json (tools/download.py);
- every picture, script, style and link on the site exists;
- each page is whole with scripts off: a heading, the email box, nothing
  hidden in its HTML;
- nothing is wider than the screen at 390 px (Playwright, when it's there);
- privacy.html, terms.html and data-deletion.html are still at their
  addresses (the platforms' reviews point at them).

And, as the site grows (PeakSense GAMEPLAN 12.38, WB10):
- the one line (tools/facts.py LINE, the owner's, Dec 14) on every page: its
  description and its footer, Home's title, site.webmanifest and og.png's words
  (brand/og.html, said short);
- a part the facts file marks Pro (one only Pro has, or what Pro adds to a free
  one) is named only in a Pro section: the Free and Pro page, or a section marked
  data-pro (Home's What's free, Features' With Pro);
- no part the app hides (site-facts.json parts_wait: Reddit until Reddit
  approves) and no chat platform chat doesn't read from (chat_platforms);
- the lists filled from site-facts.json are current (tools/facts.py), and every
  free part has its line on the site, its name in Features' section for when it
  happens, and its app tab among Home's What's in it tabs;
- every page is in sitemap.xml;
- in the browser: every page at 390 px with nothing scrolling sideways, and
  every picture loads (one waiting for its retake, data-shot-img, is a note).

And the download switch both ways (GAMEPLAN 12.38, WB9): the site as it is, and
a copy with download.json's "on" flipped (made with tools/download.py, with
stand-in version, size and links where the file has none; nothing is written
here). Off: no download or beta page, nothing links to one, Home's email box is
there for "Get notified", and no page but the legal ones names the beta. On:
the page the buttons lead to (beta.html while "beta" is true, else
download.html) is there, in sitemap.xml, the menu's button on every page leads
to it, nothing leads to the gone email box, and the copy passes every check
above, the browser's included.

It prints each find with where it is, and exits 1 when there is one.
"""
import argparse
import html
import json
import os
import re
import sys
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import facts as site_facts  # noqa: E402  (the line, and the lists filled from site-facts.json)
LEGAL = ("privacy.html", "terms.html", "data-deletion.html")
HIDDEN = ("Instagram", "Facebook", "Threads")
PUFF = [(r"\bviral\b", "“viral”"), (r"\binstantly\b", "“instantly”"),
        (r"\b\d[\d,.]*\s*(?:k|K|\+)?\s+(?:users|streamers|creators|downloads)\b", "a count of users")]

# ---- the words (PeakSense docs/audit/scripts/31/words.py, Nov 23) ----
WORDS = ["honest", "honestly", "simple", "simply", "just", "powerful", "seamless", "seamlessly",
         "effortless", "effortlessly", "unlock", "elevate", "supercharge", "all-in-one",
         "game-changing", "game-changer", "next-level", "real"]
TURNS = [(r"\bnot just\b", "“not just”"), (r"\bmore than just\b", "“more than just”"),
         (r"\bwhether or not\b", "“whether or not”"), (r", not [a-z]", "“X, not Y”"),
         (r"\binstead of\b.*\binstead of\b", "“instead of”, twice")]
INLINE = {"a", "span", "b", "strong", "em", "i", "small", "kbd", "code", "u", "sup", "sub", "abbr", "cite", "q", "mark", "time"}
VOID = {"img", "br", "input", "meta", "link", "hr", "source", "wbr", "area", "base", "col", "embed", "track", "param"}
SKIP_CLASSES = ("draftbar", "dnote")
HEADINGS = ("h2", "h3", "h4")          # (the line at the top of a page, its h1, may be a whole sentence)
PRO = re.compile(r"(?<!Premiere )\bPro\b")          # (Premiere Pro's own name is not PeakSense's Pro)
ABOUT_PRO = ("free and pro", "compare", "next to other tools", "pro |")          # (pages that are about Pro: it is named all through them)


class Page(HTMLParser):
    """The page's text as (tag, words, page, section, in_chrome) blocks, without scripts, styles or the
    draft's notes; in_chrome is the site's menu and footer."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks, self.stack, self.off = [], [], 0
        self.page, self.section, self.chrome = 0, 0, 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.off += 1
        elif tag in INLINE:
            if self.stack and self.stack[-1][1] and not self.stack[-1][1][-1][-1:].isspace():
                self.stack[-1][1].append(" ")
        elif tag not in VOID:
            if tag == "main":
                self.page += 1
            if tag in ("section", "header", "footer"):
                self.section += 1
            if tag in ("header", "footer"):
                self.chrome += 1
            cls = (dict(attrs).get("class") or "").split()
            skipped = any(c in cls for c in SKIP_CLASSES) or bool(self.stack and self.stack[-1][2])
            self.stack.append([tag, [], skipped, self.page, self.section, self.chrome > 0])

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.off -= 1
        elif tag not in INLINE and tag not in VOID:
            while self.stack:
                t, parts, skipped, page, section, chrome = self.stack.pop()
                text = " ".join("".join(parts).split())
                if text and not skipped:
                    self.blocks.append((t, text, page, section, chrome))
                if t in ("header", "footer"):
                    self.chrome -= 1
                if t == tag:
                    break

    def handle_data(self, data):
        if not self.off and self.stack and data:
            self.stack[-1][1].append(data)


def blocks_of(raw):
    p = Page()
    p.feed(raw)
    return p.blocks


def word_finds(raw):
    out, pro = [], {}
    blocks = blocks_of(raw)
    title = next((text for tag, text, *_ in blocks if tag == "title"), "")
    for tag, text, page, section, chrome in blocks:
        low = text.lower()
        if PRO.search(text) and tag != "title" and not chrome:
            pro.setdefault(page, {}).setdefault(section, text)
        for w in WORDS:
            if re.search(r"(?<![\w-])" + re.escape(w) + r"(?![\w-])", low):
                out.append(("the word “" + w + "”", text))
        for pat, name in TURNS:
            if re.search(pat, low):
                out.append((name, text))
        if "—" in text:
            out.append(("an em dash", text))
        if tag in HEADINGS and text.endswith("."):
            out.append(("a heading that ends in a full stop", text))
        short = 0
        for s in re.split(r"(?<=[.!?])\s+", text):
            short = short + 1 if 0 < len(s.split()) <= 4 else 0
            if short == 3:
                out.append(("three short sentences in a row", text))
                break
    for page, sections in pro.items():
        if len(sections) > 1 and not any(a in title.lower() for a in ABOUT_PRO):
            out.append(("Pro named in %d places on this page" % len(sections), " | ".join(t[:60] for t in sections.values())))
    return list(dict.fromkeys(out))


# ---- the rest ----
def pages(root):
    return sorted(f for f in os.listdir(root) if f.endswith(".html"))


def text_of(raw):
    return " ".join(t for _, t, *_ in blocks_of(raw))


def facts_finds(raw, facts):
    out = []
    text = text_of(raw)
    for m in re.finditer(r"\$(\d+(?:\.\d\d)?) once", text):
        if "$" + m.group(1) != facts["price"]:
            out.append(("a price that isn't the app's (" + facts["price"] + ")", m.group(0)))
    for m in re.finditer(r"(?:free for|try it free for|trial of|free trial of) (\d+) days", text, re.I):
        if int(m.group(1)) != facts["trial_days"]:
            out.append((f"a trial that isn't the app's ({facts['trial_days']} days)", m.group(0)))
    for m in re.finditer(r"(\d+)-day (?:free )?trial", text, re.I):
        if int(m.group(1)) != facts["trial_days"]:
            out.append((f"a trial that isn't the app's ({facts['trial_days']} days)", m.group(0)))
    return out


def name_finds(raw, waiting, hidden_parts=(), chat=None):
    out = []
    text = text_of(raw) + " " + " ".join(re.findall(r'<meta [^>]*content="([^"]*)"', raw)) + " " + " ".join(re.findall(r'alt="([^"]*)"', raw))
    for name in hidden_parts:          # (a part the app hides: site-facts.json parts_wait)
        if re.search(r"\b" + re.escape(name) + r"\b", text):
            out.append(("a part the app hides", name))
    if chat:          # (chat reads from chat_platforms only: no other platform's chat is named)
        for sentence in (s for _, t, *_ in blocks_of(raw) for s in re.split(r"(?<=[.!?])\s+", t)):
            if re.search(r"\bchat\b", sentence, re.I):
                for name in ("TikTok", "Facebook", "Instagram", "Kick", "YouTube", "Twitch"):
                    if name not in chat and re.search(r"\b" + name + r"\b", sentence):
                        out.append(("a chat platform chat doesn't read from (" + ", ".join(chat) + ")", sentence[:100]))
    for name in HIDDEN:
        if re.search(r"\b" + name + r"\b", text):
            out.append(("a hidden platform", name))
    for name, why in waiting.items():
        if re.search(r"\b" + name + r"\b", text):
            out.append(("a platform the site doesn't name yet (" + why + ")", name))
    for m in re.finditer(r"\[[^\]]{0,40}\]", text):
        out.append(("a placeholder", m.group(0)))
    for m in re.finditer(r".{0,20}\\.{0,20}", text):          # (a stray backslash, as "What\\'s new" was on every menu, Nov 29)
        out.append(("a stray backslash", m.group(0)))
    for pat, what in PUFF:
        m = re.search(pat, text, re.I)
        if m:
            out.append((what, m.group(0)))
    return out


def line_finds(raw, name):
    """The one line in the page's description and its footer, and in Home's title."""
    out, line = [], site_facts.LINE.lower()
    desc = re.search(r'<meta name="description" content="([^"]*)"', raw)
    if not desc or line not in desc.group(1).replace("&#x27;", "'").lower():
        out.append(("the description without the one line", site_facts.LINE))
    foot = raw[raw.find("<footer"):raw.find("</footer>")]
    if "<footer" not in raw or line not in text_of(foot).lower():
        out.append(("the footer without the one line", site_facts.LINE))
    if name == "index.html":
        title = re.search(r"<title>([^<]*)</title>", raw)
        if not title or line not in title.group(1).lower():
            out.append(("Home's title without the one line", site_facts.LINE))
    return out


def pro_part_finds(raw, f):
    """A part the facts file marks Pro is named only in a Pro section: on the Free and Pro page, or in a
    section marked data-pro (Home's What's free, Features' With Pro). A name the free parts use
    themselves ("Written recap", "Recap", "Dubbed clips") is free there, so it isn't one."""
    title = re.search(r"<title>([^<]*)</title>", raw)
    if title and "free and pro" in title.group(1).lower():
        return []
    rest = re.sub(r"<section\b[^>]*\sdata-pro\b[^>]*>.*?</section>", "", raw, flags=re.S)
    text = (text_of(rest) + " " + " ".join(re.findall(r'<meta [^>]*content="([^"]*)"', rest))).lower()
    free = site_facts.free_words(f)
    return [("a Pro part named outside a Pro section", name) for name in site_facts.pro_adds(f)
            if not re.search(r"\b" + re.escape(name.lower()) + r"\b", free)
            and re.search(r"\b" + re.escape(name.lower()) + r"\b", text)]


def parts_finds(root, f):
    """Every free part where site-facts.json puts it: its name on Features (in the section for when it
    happens, which tools/facts.py fills), and its app tab among Home's What's in it tabs."""
    out = []
    feat, home = os.path.join(root, "features.html"), os.path.join(root, "index.html")
    feat = open(feat, encoding="utf-8").read() if os.path.exists(feat) else ""
    home = open(home, encoding="utf-8").read() if os.path.exists(home) else ""
    tabs = set(re.findall(r'<article class="part" data-name="([^"]+)"', home))
    for p in site_facts.free_parts(f):
        sect = {v: k for k, v in site_facts.WHEN.items()}.get(p.get("when"))
        where = re.search(r"<!-- facts:%s -->(.*?)<!-- /facts:%s -->" % (sect, sect), feat, re.S) if sect else None
        if not where or ">" + html.escape(p["name"], quote=False) + "<" not in where.group(1):
            out.append(("features.html", "a free part not in its section (" + str(p.get("when")) + ")", p["name"]))
        for page in p.get("pages", []):
            m = re.match(r"Home: What's in it, (.+)", page)
            if m and m.group(1) not in tabs:
                out.append(("index.html", "no What's in it tab for a part", m.group(1) + ": " + p["name"]))
    return list(dict.fromkeys(out))


def sitemap_finds(root, names):
    p = os.path.join(root, "sitemap.xml")
    listed = set(re.findall(r"<loc>https://peaksense\.net/([^<]*)</loc>", open(p, encoding="utf-8").read())) if os.path.exists(p) else set()
    return [(n, "not in sitemap.xml", "") for n in names if ("" if n == "index.html" else n) not in listed and n != "404.html"]


def shown(raw):
    """The page as people get it: without comments, sections hidden until the owner fills them
    (Why I built it, Made from my streams), or a picture that steps aside when it isn't there yet
    (data-shot-img: site.js hides its box)."""
    raw = re.sub(r"<!--.*?-->", "", raw, flags=re.S)
    raw = re.sub(r"<section\b[^>]*\shidden\b[^>]*>.*?</section>", "", raw, flags=re.S)
    return re.sub(r"<img\b[^>]*\bdata-shot-img\b[^>]*>", "", raw)


def link_finds(raw, root):
    out = []
    for attr, ref in re.findall(r'\b(href|src)="([^"]+)"', shown(raw)):
        if re.match(r"^(https?:|mailto:|tel:|#|data:)", ref):
            continue
        path = ref.split("#")[0].split("?")[0]
        if not path or path in ("./", "/"):
            path = "index.html"
        path = path.lstrip("/")
        if path.startswith("./"):
            path = path[2:]
        if not os.path.exists(os.path.join(root, path)):
            out.append(("a missing file", ref))
    return out


def whole_finds(raw, name=""):
    out = []
    if "http-equiv=\"refresh\"" in raw:          # (a moved page: it sends people on)
        return out
    raw = shown(raw)
    main = raw[raw.find("<main"):raw.find("</main>")]
    if "<main" not in raw:
        out.append(("no main part", ""))
    if "<h1" not in main:
        out.append(("no heading at the top", ""))
    if name == "index.html" and 'id="notify"' not in main and 'id="download"' not in main:     # (Home ends with the email box, or the download once it's on)
        out.append(("no email box or download at the end", ""))
    for m in re.finditer(r"<[a-z]+[^>]*(\shidden\b|display:\s*none|data-off)[^>]*>", main):
        out.append(("something hidden with scripts off", m.group(0)[:80]))
    return out


PICTURES = """(async () => {
  const imgs = [...document.images];
  imgs.forEach(i => { i.loading = 'eager'; });
  await Promise.all(imgs.map(i => i.complete ? null : new Promise(r => { i.onload = i.onerror = r; setTimeout(r, 4000); })));
  return imgs.filter(i => !i.naturalWidth && !i.closest('[hidden]')).map(i => [i.getAttribute('src'), i.hasAttribute('data-shot-img')]);
})()"""


def browser_finds(root, names, notes=None):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("  (no Playwright: the phone-width and picture checks are skipped)")
        return []
    import functools
    import http.server
    import threading
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    handler = functools.partial(Quiet, directory=root)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    out = []
    kw = {"executable_path": "/opt/pw-browsers/chromium"} if os.path.exists("/opt/pw-browsers/chromium") else {}
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(**kw)
            for name in names:
                pg = b.new_page(viewport={"width": 390, "height": 844})
                pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
                pg.goto(f"http://127.0.0.1:{srv.server_port}/{name}")
                pg.wait_for_timeout(300)
                wide = pg.evaluate("document.documentElement.scrollWidth - innerWidth")
                if wide > 0:
                    out.append((name, "wider than the screen at 390 px", f"{wide} px"))
                for src, waiting in pg.evaluate(PICTURES):
                    if waiting:          # (a picture still to be taken: site.js steps its box aside)
                        if notes is not None:
                            notes.append((name, "a picture waiting to be taken", src))
                    else:
                        out.append((name, "a picture that doesn't load", src))
                pg.close()
            b.close()
    finally:
        srv.shutdown()
    return out


def switch_finds(root):
    """The pages against the download switch as download.json has it (WB9)."""
    out = []
    d = json.load(open(os.path.join(root, "download.json"), encoding="utf-8"))
    names = [n for n in pages(root) if n not in LEGAL]
    if not d.get("on"):
        for gone in ("download.html", "beta.html"):
            if os.path.exists(os.path.join(root, gone)):
                out.append((gone, "there while the download is off", "run python3 tools/download.py"))
        for name in names:
            raw = shown(open(os.path.join(root, name), encoding="utf-8").read())
            for ref in re.findall(r'href="([^"]*(?:download|beta)\.html[^"]*)"', raw):
                out.append((name, "a link to a page that's there only once the download is on", ref))
            if re.search(r"\bbeta\b", text_of(raw), re.I):
                out.append((name, "the beta named while the download is off", ""))
        home = os.path.join(root, "index.html")
        if os.path.exists(home) and 'id="notify"' not in open(home, encoding="utf-8").read():
            out.append(("index.html", "no email box for the Get notified buttons", ""))
        return out
    page = "beta.html" if d.get("beta") else "download.html"
    if not os.path.exists(os.path.join(root, page)):
        out.append((page, "not there while the download is on", "run python3 tools/download.py"))
    sm = os.path.join(root, "sitemap.xml")
    if os.path.exists(sm) and "https://peaksense.net/" + page not in open(sm, encoding="utf-8").read():
        out.append((page, "not in sitemap.xml", ""))
    for name in names:
        raw = open(os.path.join(root, name), encoding="utf-8").read()
        nav = re.search(r"<!-- dl:nav -->(.*?)<!-- /dl:nav -->", raw, re.S)
        if name != page and (not nav or 'href="' + page + '"' not in nav.group(1)):
            out.append((name, "the menu's button doesn't lead to " + page, ""))
        if "#notify" in shown(raw):
            out.append((name, "a link to the email box, gone once the download is on", "#notify"))
    return out


def flipped_copy(root, dest):
    """The site copied into dest with download.json's "on" flipped and the pages made to match by the copy's
    own tools/download.py. Where the file has no version, size or link, a stand-in that can't be a real
    one (example.invalid) goes in the copy only."""
    import shutil
    import subprocess
    shutil.copytree(root, dest, ignore=shutil.ignore_patterns(".git", "__pycache__"))
    p = os.path.join(dest, "download.json")
    d = json.load(open(p, encoding="utf-8"))
    d["on"] = not d.get("on")
    if d["on"]:
        d["version"] = d.get("version") or "0.0.0-beta.0"
        d["size"] = d.get("size") or "1 MB"
        if d.get("beta") and "/releases/latest/" in d.get("url", ""):
            d["url"] = "https://example.invalid/PeakSense-beta-Setup.exe"
        if d.get("beta") and not d.get("discord"):
            d["discord"] = "https://example.invalid/discord"
    with open(p, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=2)
    r = subprocess.run([sys.executable, os.path.join(dest, "tools", "download.py")], capture_output=True, text=True)
    return d, r


def other_state_finds(root, browser):
    """Every check on a copy of the site with the switch the other way."""
    import tempfile
    with tempfile.TemporaryDirectory(prefix="ps-site-switch-") as tmp:
        dest = os.path.join(tmp, "site")
        d, r = flipped_copy(root, dest)
        state = "switch " + ("on" if d["on"] else "off") + ", in a copy"
        if r.returncode:
            return [("download.json", "(" + state + ") tools/download.py refused", r.stdout.strip().replace("\n", "; ")[:200])], []
        found = check(dest, browser, other=False)
        notes = getattr(check, "notes", [])
        return ([(n, "(" + state + ") " + w, where) for n, w, where in found],
                [(n, "(" + state + ") " + w, where) for n, w, where in notes])


def check(root, browser=True, other=True):
    found, notes = [], []
    facts = json.load(open(os.path.join(root, "site-facts.json"), encoding="utf-8"))
    for legal in LEGAL:
        if not os.path.exists(os.path.join(root, legal)):
            found.append((legal, "a legal page has moved", "the platforms' reviews point at it"))
    names = [n for n in pages(root) if n not in LEGAL]
    hidden_parts = list(facts.get("parts_wait", {}))
    for name in names:
        raw = open(os.path.join(root, name), encoding="utf-8").read()
        if "http-equiv=\"refresh\"" not in raw:
            for what, where in line_finds(raw, name) + pro_part_finds(raw, facts):
                found.append((name, what, where))
        for what, where in word_finds(raw):
            if what.startswith("Pro named"):
                found.append((name, what, where))
            else:
                notes.append((name, what, where))
        for what, where in (name_finds(raw, facts.get("site_waits", {}), hidden_parts, facts.get("chat_platforms")) + facts_finds(raw, facts)
                            + link_finds(raw, root) + whole_finds(raw, name)):
            found.append((name, what, where))
    for legal in LEGAL:
        p = os.path.join(root, legal)
        if os.path.exists(p):
            for what, where in link_finds(open(p, encoding="utf-8").read(), root):
                found.append((legal, what, where))
    if os.path.exists(os.path.join(root, "new.html")) and os.path.abspath(root) == ROOT:
        import subprocess
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "whats_new.py"), "--check"], capture_output=True, text=True)
        if r.returncode:
            found.append(("new.html", "What's new is behind site-facts.json", "run python3 tools/whats_new.py"))
    found += parts_finds(root, facts)
    found += sitemap_finds(root, names + [n for n in LEGAL if os.path.exists(os.path.join(root, n))])
    man = os.path.join(root, "site.webmanifest")
    if os.path.exists(man) and json.load(open(man, encoding="utf-8")).get("description") != site_facts.LINE:
        found.append(("site.webmanifest", "its description isn't the one line", site_facts.LINE))
    if os.path.abspath(root) == ROOT:
        import subprocess
        for tool, what in (("facts.py", "a list behind site-facts.json, or a part with no line"),
                           ("og.py", "og.png's words aren't the one line")):
            r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", tool), "--check"], capture_output=True, text=True)
            if r.returncode:
                found.append((tool, what, r.stdout.strip().replace("\n", "; ")[:200]))
    dl = os.path.join(root, "tools", "download.py")
    if os.path.exists(dl) and os.path.exists(os.path.join(root, "download.json")):
        import subprocess
        r = subprocess.run([sys.executable, dl, "--check"], capture_output=True, text=True)
        if r.returncode:
            found.append(("download.json", "the pages don't match the download switch", r.stdout.strip().replace("\n", "; ")[:200]))
    if os.path.exists(os.path.join(root, "download.json")):
        found += switch_finds(root)
    if browser:
        found += browser_finds(root, names + [n for n in LEGAL if os.path.exists(os.path.join(root, n))], notes)
    if other and os.path.exists(os.path.join(root, "download.json")) and os.path.exists(os.path.join(root, "tools", "download.py")):
        more, more_notes = other_state_finds(root, browser)
        found += more
        notes += more_notes
    check.notes = notes
    return found


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check peaksense.net before a page goes up.")
    ap.add_argument("--root", default=ROOT, help="the site's folder")
    ap.add_argument("--no-browser", action="store_true", help="skip the phone-width check")
    ap.add_argument("--words", nargs="+", metavar="FILE", help="only the words, on these pages or drafts")
    a = ap.parse_args(argv)
    if a.words:
        bad = 0
        for f in a.words:
            finds = word_finds(open(f, encoding="utf-8").read())
            bad += len(finds)
            print(f + ": " + (f"{len(finds)} to rewrite" if finds else "reads clean"))
            for what, text in finds:
                print("  " + what + ": " + (text if len(text) <= 140 else text[:137] + "…"))
        return 1 if bad else 0
    found = check(a.root, not a.no_browser)
    for name, what, where in getattr(check, "notes", []):
        print(f"  note, {name}: {what}" + (f": {where[:100]}" if where else ""))
    for name, what, where in found:
        print(f"  {name}: {what}" + (f": {where[:140]}" if where else ""))
    print(f"{len(found)} to fix" if found else "the site checks clean")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
