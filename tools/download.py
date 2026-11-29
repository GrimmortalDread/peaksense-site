#!/usr/bin/env python3
"""
The download switch (GAMEPLAN W7): one setting, download.json, flips every
page between "Get notified" (before launch) and the Windows download.

    python3 tools/download.py           # make the pages match download.json
    python3 tools/download.py --on      # switch on (download.json "on": true), then apply
    python3 tools/download.py --off     # switch off, then apply
    python3 tools/download.py --check   # exit 1 if a page doesn't match download.json

download.json:
    on       false before launch
    version  the release's version (PeakSense's version.py APP_VERSION)
    size     the installer's size as people read it ("212 MB"), from the release
    url      the installer (GitHub's latest-release link: the newest one, always)
    signed   true once releases are code-signed; false shows the "Windows protected
             your PC" note on the download page

What it changes, between <!-- dl:NAME --> marks on each page:
    nav     the menu's green button: Get notified / Download
    foot    the footer link: Get notified / Download
    cta     the big buttons (Home's hero, the Pro page): Get notified at launch /
            Download for Windows, with the version, the size and Windows 10 and 11
    notify  Home's last section: the launch list's email box / the download
    head    Home's launch list script (gone once it's out)
and sitemap.xml's download.html line, and download.html itself (made from the
FAQ page's frame when on, removed when off). tools/check.py runs --check.

The download page has no times table yet: W7 wants measured times by graphics
card, and none are measured. Add it here when they are.
"""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETTING = os.path.join(ROOT, "download.json")
MARK = re.compile(r"(<!-- dl:(\w+) -->)(.*?)(<!-- /dl:\2 -->)", re.S)


def setting():
    with open(SETTING, encoding="utf-8") as f:
        return json.load(f)


def meta_line(d):
    parts = ["Version " + d["version"]] + ([d["size"]] if d.get("size") else []) + ["Windows 10 and 11"]
    return " · ".join(html.escape(p) for p in parts)


def fragment(name, on, d):
    if name == "nav":
        return ('<a class="btn btn-primary" href="download.html">Download</a>' if on
                else '<a class="btn btn-primary" href="./#notify">Get notified</a>')
    if name == "foot":
        return ('<li><a href="download.html">Download</a></li>' if on
                else '<li><a href="./#notify">Get notified</a></li>')
    if name == "cta":
        return (f'<span class="dl-cta"><a class="btn btn-primary" href="download.html">Download for Windows</a>'
                f'<span class="dl-meta">{meta_line(d)}</span></span>' if on
                else '<a class="btn btn-primary" href="./#notify">Get notified at launch</a>')
    if name == "head":
        return "" if on else '<script src="https://getlaunchlist.com/js/widget.js" defer></script>'
    if name == "notify":
        if on:
            return f'''<section id="download" aria-labelledby="downloadTitle">
  <div class="wrap">
    <div class="notify">
      <h2 id="downloadTitle">Get PeakSense for Windows</h2>
      <p class="muted">Free, with no time limit and no watermark.</p>
      <span class="dl-cta"><a class="btn btn-primary" href="download.html">Download for Windows</a><span class="dl-meta">{meta_line(d)}</span></span>
    </div>
  </div>
</section>'''
        return '''<section id="notify" aria-labelledby="notifyTitle">
  <div class="wrap">
    <div class="notify">
      <h2 id="notifyTitle">The Windows download is almost ready</h2>
      <p class="muted">Leave your email and you'll get one message when it's out. No newsletter.</p>
      <div class="launchlist-widget" data-key-id="m6QTxF"></div>
      <p class="fine">Your email is only used to tell you PeakSense has launched. See the <a href="privacy.html">privacy policy</a>.</p>
    </div>
  </div>
</section>'''
    raise ValueError("unknown mark " + name)


def apply_marks(raw, on, d):
    return MARK.sub(lambda m: m.group(1) + fragment(m.group(2), on, d) + m.group(4), raw)


def download_page(d, frame):
    """download.html in the FAQ page's frame (its head, menu and footer)."""
    head, rest = frame.split('<main id="main">', 1)
    foot = rest.split("</main>", 1)[1]
    title = "Download PeakSense for Windows | PeakSense"
    desc = "Download PeakSense for Windows 10 and 11: free, with no time limit and no watermark."
    head = re.sub(r"<title>.*?</title>", f"<title>{title}</title>", head, flags=re.S)
    head = re.sub(r'(<meta (?:name|property)="(?:description|og:description|twitter:description)" content=")[^"]*"', r'\g<1>' + desc + '"', head)
    head = re.sub(r'(<meta (?:property|name)="(?:og:title|twitter:title)" content=")[^"]*"', r'\g<1>' + title + '"', head)
    head = head.replace("https://peaksense.net/faq.html", "https://peaksense.net/download.html")
    head = re.sub(r'<script type="application/ld\+json">.*?</script>\s*', "", head, flags=re.S)
    head = head.replace('aria-current="page"', "")
    url = html.escape(d["url"], quote=True)
    unsigned = "" if d.get("signed") else '''
      <p class="fine">If Windows says it protected your PC, click <b>More info</b>, then <b>Run anyway</b>. That shows for apps Windows hasn't seen many times yet.</p>'''
    main = f'''<main id="main">
<section aria-labelledby="dlTitle">
  <div class="wrap">
    <div class="section-head head-center">
      <h1 id="dlTitle">Download</h1>
      <p>PeakSense for Windows. Free, with no time limit and no watermark.</p>
      <span class="dl-cta"><a class="btn btn-primary" href="{url}">Download for Windows</a><span class="dl-meta">{meta_line(d)}</span></span>{unsigned}
    </div>
  </div>
</section>
<section aria-labelledby="dlNextTitle">
  <div class="wrap">
    <div class="section-head"><h2 id="dlNextTitle">What happens next</h2></div>
    <ol class="steps">
      <li><b>Run it.</b> The installer sets PeakSense up and opens it; there's nothing to choose.</li>
      <li><b>Connect your channel.</b> Twitch or YouTube, in Settings, Connections, when you want to. PeakSense works with your OBS recordings without either.</li>
      <li><b>Make your first clips.</b> The welcome walks you through it: pick a stream you recorded, and PeakSense finds its best moments.</li>
    </ol>
  </div>
</section>
<section aria-labelledby="dlPcTitle">
  <div class="wrap">
    <div class="section-head"><h2 id="dlPcTitle">What your PC needs</h2></div>
    <p>A Windows 10 or 11 PC with about 20 GB free for the app and models, plus room for recordings. A graphics card makes it fast: NVIDIA or AMD both work, and PeakSense picks settings that suit yours the first time it starts. CPU-only PCs work too, just slower.</p>
  </div>
</section>
<section aria-labelledby="dlAccountTitle">
  <div class="wrap">
    <div class="section-head"><h2 id="dlAccountTitle">No account needed to start</h2></div>
    <p>PeakSense has no account of its own. You connect Twitch, YouTube or the other platforms only if you want it to find your streams or post for you.</p>
  </div>
</section>
</main>'''
    return head + main + foot


SITEMAP_LINE = "  <url><loc>https://peaksense.net/download.html</loc></url>\n"


def plan(d):
    """{file: the text it should have, or None to remove}."""
    on = bool(d.get("on"))
    out = {}
    for name in sorted(f for f in os.listdir(ROOT) if f.endswith(".html") and f != "download.html"):
        raw = open(os.path.join(ROOT, name), encoding="utf-8").read()
        if MARK.search(raw):
            out[name] = apply_marks(raw, on, d)
    sm = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read().replace(SITEMAP_LINE, "")
    out["sitemap.xml"] = sm.replace("</urlset>", SITEMAP_LINE + "</urlset>") if on else sm
    if on:
        # (the frame is the FAQ page as it will be written, its menu already switched)
        out["download.html"] = download_page(d, out.get("faq.html") or open(os.path.join(ROOT, "faq.html"), encoding="utf-8").read())
    else:
        out["download.html"] = None
    return out


def problems(d):
    out = []
    if d.get("on"):
        if not d.get("version"):
            out.append("download.json: no version")
        if not d.get("size"):
            out.append("download.json: no size")
        if not str(d.get("url", "")).startswith("https://"):
            out.append("download.json: the url isn't an https link")
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    d = setting()
    if "--on" in argv or "--off" in argv:
        d["on"] = "--on" in argv
        with open(SETTING, "w", encoding="utf-8") as f:
            json.dump(d, f, indent=2)
            f.write("\n")
    bad = problems(d)
    want = plan(d)
    behind = []
    for name, text in want.items():
        p = os.path.join(ROOT, name)
        have = open(p, encoding="utf-8").read() if os.path.exists(p) else None
        if have != text:
            behind.append(name)
    if "--check" in argv:
        for b in bad:
            print("  " + b)
        for name in behind:
            print(f"  {name} doesn't match download.json (run python3 tools/download.py)")
        return 1 if bad or behind else 0
    if bad:
        for b in bad:
            print("  " + b)
        return 1
    for name in behind:
        p = os.path.join(ROOT, name)
        if want[name] is None:
            os.remove(p)
        else:
            with open(p, "w", encoding="utf-8") as f:
                f.write(want[name])
        print(("removed " if want[name] is None else "wrote ") + name)
    print("the download is " + ("on" if d.get("on") else "off") + (": every page matches" if not behind else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
