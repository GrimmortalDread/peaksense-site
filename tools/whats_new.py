#!/usr/bin/env python3
"""
What's new (new.html) from the app's release notes: for after launch. The page
was taken off before launch (the owner, Nov 29: "the software hasnt even been
released"); bring it back with its menu and footer links, and this fills it.

PeakSense's docs/release-notes.md is the one place a change is written; its
tools/site_facts.py puts the notes in site-facts.json (whats_new). This fills
new.html's weeks from that file, between its <!-- whats-new --> marks:

    python3 tools/whats_new.py           # write new.html's weeks
    python3 tools/whats_new.py --check   # exit 1 if new.html is behind site-facts.json

tools/check.py runs the --check part.
"""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START, END = "<!-- whats-new -->", "<!-- /whats-new -->"


def weeks_html(weeks):
    out = []
    for w in weeks:
        items = "\n".join(f"        <li>{html.escape(c, quote=False)}</li>" for c in w["changes"])
        out.append(f'''  <section><div class="wrap sec">
    <h2>{html.escape(w["week"].replace("Week of ", "The week of "), quote=False)}</h2>
    <div class="body">
      <ul class="changes">
{items}
      </ul>
    </div>
  </div></section>
''')
    return "".join(out)


def filled(page, weeks):
    i, j = page.index(START), page.index(END)
    return page[:i + len(START)] + "\n" + weeks_html(weeks) + "  " + page[j:]


def main(argv):
    facts = json.load(open(os.path.join(ROOT, "site-facts.json"), encoding="utf-8"))
    path = os.path.join(ROOT, "new.html")
    page = open(path, encoding="utf-8").read()
    want = filled(page, facts.get("whats_new", []))
    if "--check" in argv:
        if want != page:
            print("new.html is behind site-facts.json: run python3 tools/whats_new.py")
            return 1
        return 0
    open(path, "w", encoding="utf-8").write(want)
    print(f"new.html: {len(facts.get('whats_new', []))} weeks")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
