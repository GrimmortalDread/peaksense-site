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
    beta     true while the download is the beta build (GAMEPLAN 12.38 WB9): the
             buttons say "Get the beta" and lead to beta.html, the beta's page (what
             joining means, what a PC needs, feedback), made here in place of
             download.html. Off, nothing of the beta is on the site at all.
    discord  the beta's Discord channel invite link (the Worker's BETA_DISCORD_URL);
             needed while the beta is on

What it changes, between <!-- dl:NAME --> marks on each page:
    nav     the menu's green button: Get notified / Download (the beta: Get the beta)
    foot    the footer link: Get notified / Download (the beta: The beta)
    cta     the big buttons (Home's hero, the Pro page): Get notified at launch /
            Download for Windows (the beta: Get the beta), with the version, the
            size and Windows 10 and 11
    notify  Home's last section: the launch list's email box / the download
    head    Home's launch list script (gone once it's out)
    hero    (the remake's Homes) the first screen's action: an email box in the site's own
            style / the download button
    signup  (the remake's Homes) the last section: the same email box / the download
and sitemap.xml's download.html (or beta.html) line, and that page itself (made
from the FAQ page's frame when on, removed when off). tools/check.py runs --check,
and checks the site with the switch on too, in a copy.

Neither page has a times table yet: W7 wants measured times by graphics card,
and none are written down (CA16.1 has none). Add it here when they are.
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


def page_of(d):
    """The page the buttons lead to once it's on: the beta's page while the download is the beta."""
    return "beta.html" if d.get("beta") else "download.html"


def fragment(name, on, d):
    if on and d.get("beta"):
        return beta_fragment(name, d)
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
    if name == "hero":
        return (f'<span class="dl-cta"><a class="btn btn-primary" href="download.html">Download for Windows</a>'
                f'<span class="dl-meta">{meta_line(d)}</span></span>' if on else email_box("heroEmail"))
    if name == "signup":
        if on:
            return fragment("notify", on, d)
        return f'''<section id="notify" aria-labelledby="notifyTitle">
  <div class="wrap">
    <div class="notify">
      <h2 id="notifyTitle">The Windows download is almost ready</h2>
      <p class="muted">Leave your email and you'll get one message when it's out. No newsletter.</p>
      {email_box("endEmail")}
      <p class="fine">Your email is only used to tell you PeakSense has launched. See the <a href="privacy.html">privacy policy</a>.</p>
    </div>
  </div>
</section>'''
    raise ValueError("unknown mark " + name)


# The remake's email box (PeakSense docs/site/README.md, the Dec 14 remake, fault F8): the launch list's
# own address for a plain form, so the box is the site's, is there with the page and works with scripts
# off. LIST is the list's key, the one the widget uses. Not tried with an address yet: try it once
# before a page with it goes up.
LIST = "m6QTxF"


def email_box(input_id):
    return (f'<form class="signup" action="https://getlaunchlist.com/s/{LIST}" method="POST">'
            f'<label class="sr-only" for="{input_id}">Your email</label>'
            f'<input id="{input_id}" type="email" name="email" placeholder="you@example.com" autocomplete="email" required>'
            f'<button class="btn btn-primary" type="submit">Get notified at launch</button></form>')


def beta_fragment(name, d):
    """The marks while the download is the beta build: every button leads to the beta's page."""
    cta = (f'<span class="dl-cta"><a class="btn btn-primary" href="beta.html">Get the beta</a>'
           f'<span class="dl-meta">{meta_line(d)}</span></span>')
    if name == "nav":
        return '<a class="btn btn-primary" href="beta.html">Get the beta</a>'
    if name == "foot":
        return '<li><a href="beta.html">The beta</a></li>'
    if name in ("cta", "hero"):
        return cta
    if name == "head":
        return ""
    if name in ("notify", "signup"):
        return f'''<section id="download" aria-labelledby="downloadTitle">
  <div class="wrap">
    <div class="notify">
      <h2 id="downloadTitle">Get the PeakSense beta</h2>
      <p class="muted">Free, for Windows 10 and 11, and anyone can join. The beta's page says what joining means.</p>
      {cta}
    </div>
  </div>
</section>'''
    raise ValueError("unknown mark " + name)


def apply_marks(raw, on, d):
    return MARK.sub(lambda m: m.group(1) + fragment(m.group(2), on, d) + m.group(4), raw)


# What a PC needs, said once for the download page and the beta's (the FAQ's answer, with the
# graphics cards Features names: NVIDIA, AMD and Intel, from the app's engine_hardware).
PC_NEEDS = ("A Windows 10 or 11 PC with about 20 GB free for the app and its models, plus room for your recordings. "
            "A graphics card makes it fast. NVIDIA, AMD and Intel all work, and PeakSense picks settings that suit "
            "yours the first time it starts. It runs on a PC without one too, more slowly.")


def unsigned_note(d):
    return "" if d.get("signed") else '''
      <p class="fine">If Windows says it protected your PC, click <b>More info</b>, then <b>Run anyway</b>. That shows for apps Windows hasn't seen many times yet.</p>'''


def framed(frame, name, title, desc):
    """A page's head and footer from the FAQ page's frame, with its own title, description and address."""
    head, rest = frame.split('<main id="main">', 1)
    foot = rest.split("</main>", 1)[1]
    head = re.sub(r"<title>.*?</title>", f"<title>{title}</title>", head, flags=re.S)
    head = re.sub(r'(<meta (?:name|property)="(?:description|og:description|twitter:description)" content=")[^"]*"', r'\g<1>' + desc + '"', head)
    head = re.sub(r'(<meta (?:property|name)="(?:og:title|twitter:title)" content=")[^"]*"', r'\g<1>' + title + '"', head)
    head = head.replace("https://peaksense.net/faq.html", "https://peaksense.net/" + name)
    head = re.sub(r'<script type="application/ld\+json">.*?</script>\s*', "", head, flags=re.S)
    head = head.replace('aria-current="page"', "")
    return head, foot


def download_page(d, frame):
    """download.html in the FAQ page's frame (its head, menu and footer)."""
    title = "Download PeakSense for Windows | PeakSense"
    desc = "Download PeakSense, the free app for everything around your stream, for Windows 10 and 11: no time limit and no watermark."
    head, foot = framed(frame, "download.html", title, desc)
    url = html.escape(d["url"], quote=True)
    unsigned = unsigned_note(d)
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
    <p>{PC_NEEDS}</p>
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


def beta_page(d, frame):
    """beta.html, the beta's page (GAMEPLAN 12.38 WB9), in the FAQ page's frame. Its words are the app's:
    the join screen (static/index.html #betaJoinWindow), Settings -> Plan & help, GAMEPLAN 12.27 and 12.32
    and HANDOFF section 2's "The beta (Dec 11)". Pro is named in its last section only."""
    title = "The PeakSense beta | PeakSense"
    desc = ("The free app for everything around your stream, as a beta for Windows 10 and 11: "
            "what joining means, what your PC needs and how to send feedback.")
    head, foot = framed(frame, "beta.html", title, desc)
    url = html.escape(d["url"], quote=True)
    discord = html.escape(d.get("discord") or "", quote=True)
    main = f'''<main id="main">
<section aria-labelledby="betaTitle">
  <div class="wrap">
    <div class="section-head head-center">
      <h1 id="betaTitle">The PeakSense beta</h1>
      <p>PeakSense for Windows 10 and 11, before it's out for everyone. It's free, and anyone can join. It opens on Discord first, and testers talk to each other in <a href="{discord}">#beta on Grimmscord</a>.</p>
      <span class="dl-cta"><a class="btn btn-primary" href="{url}">Download the beta</a><span class="dl-meta">{meta_line(d)}</span></span>{unsigned_note(d)}
    </div>
  </div>
</section>
<section aria-labelledby="betaJoinTitle">
  <div class="wrap">
    <div class="section-head"><h2 id="betaJoinTitle">Joining</h2></div>
    <div class="dl-text">
      <p>The first time it opens, PeakSense asks you to join the beta. Joining means agreeing to its problem reports. When something goes wrong, or PeakSense closes unexpectedly, the beta sends PeakSense a report: the error, your PC's parts and PeakSense's recent log, with your name, file paths and anything from your accounts taken out. A report never holds your videos, clips, chat, passwords or sign-ins, or anything that came from YouTube.</p>
      <p>That's part of the beta, so there's no switch for it inside. The way out is <b>Leave the beta</b>, in Settings &rarr; Plan &amp; help, and the regular version asks before it sends anything. If you'd rather not join, the first screen's <b>Not now</b> closes PeakSense.</p>
      <p>Settings &rarr; Plan &amp; help &rarr; <b>What PeakSense has sent</b> lists everything that went from your PC, and <b>Ask to delete what I sent</b> deletes it. The <a href="privacy.html#beta">privacy policy</a> says where it goes and how long it's kept.</p>
    </div>
  </div>
</section>
<section aria-labelledby="betaFeedbackTitle">
  <div class="wrap">
    <div class="section-head"><h2 id="betaFeedbackTitle">Sending feedback</h2></div>
    <div class="dl-text">
      <p><b>Send feedback</b> is in Settings &rarr; Plan &amp; help. Say how it went and what happened, and add a picture if it helps; the same report goes with it. On Home, Things to try lists what to try first, and <b>This didn't work</b> under each row opens Send feedback about that one. Your Discord name goes with it only if you'd like an answer.</p>
      <p>A short survey shows on Home after your first clips and another after a week, and one asks why when you leave the beta. You can skip each of them.</p>
    </div>
  </div>
</section>
<section aria-labelledby="betaPcTitle">
  <div class="wrap">
    <div class="section-head"><h2 id="betaPcTitle">What your PC needs</h2></div>
    <div class="dl-text">
      <p>{PC_NEEDS}</p>
    </div>
  </div>
</section>
<section data-pro aria-labelledby="betaProTitle">
  <div class="wrap">
    <div class="section-head"><h2 id="betaProTitle">Pro in the beta</h2></div>
    <div class="dl-text">
      <p>Your first week is the Free app. From day 8, PeakSense Pro is on for you while the beta runs. Use PeakSense on 7 days and answer the week's survey, and the owner can give you Pro to keep. Leaving the beta before then ends its Pro.</p>
    </div>
  </div>
</section>
</main>'''
    return head + main + foot


SITEMAP_LINE = "  <url><loc>https://peaksense.net/download.html</loc></url>\n"
BETA_SITEMAP_LINE = "  <url><loc>https://peaksense.net/beta.html</loc></url>\n"


def plan(d):
    """{file: the text it should have, or None to remove}."""
    on = bool(d.get("on"))
    out = {}
    beta = bool(d.get("beta"))
    for name in sorted(f for f in os.listdir(ROOT) if f.endswith(".html") and f not in ("download.html", "beta.html")):
        raw = open(os.path.join(ROOT, name), encoding="utf-8").read()
        if MARK.search(raw):
            out[name] = apply_marks(raw, on, d)
    sm = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read().replace(SITEMAP_LINE, "").replace(BETA_SITEMAP_LINE, "")
    line = BETA_SITEMAP_LINE if beta else SITEMAP_LINE
    out["sitemap.xml"] = sm.replace("</urlset>", line + "</urlset>") if on else sm
    out["download.html"] = out["beta.html"] = None
    if on:
        # (the frame is the FAQ page as it will be written, its menu already switched)
        frame = out.get("faq.html") or open(os.path.join(ROOT, "faq.html"), encoding="utf-8").read()
        out[page_of(d)] = (beta_page if beta else download_page)(d, frame)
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
        if d.get("beta"):
            if "/releases/latest/" in str(d.get("url", "")):
                out.append("download.json: the beta is a pre-release, which GitHub's latest-release link skips: "
                           "use the beta release's own installer link")
            if not str(d.get("discord", "")).startswith("https://"):
                out.append("download.json: no discord (the beta channel's invite link, https)")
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
