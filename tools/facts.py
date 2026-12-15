#!/usr/bin/env python3
"""
The site's lists, filled from the app's facts (PeakSense GAMEPLAN 12.38, WB0 to WB6).

PeakSense's tools/site_facts.py writes site-facts.json from the app: the free list,
the Pro groups and every part of the app built since November (`parts`, each with
its name, free or Pro, its app tab and when in the stream it happens). This fills
the pages' lists from that file, between <!-- facts:NAME --> marks, so a part's
name or a Pro feature is never typed on a page:

    python3 tools/facts.py           # fill every page's facts blocks
    python3 tools/facts.py --check   # exit 1 if a page is behind site-facts.json

The blocks:
    free-list     the free list (Home's What's free, the Free and Pro page's Free
                  column): the app's own free list first, then FREE_MORE below
    pro-column    the Free and Pro page's Pro column: PRO_COLUMN below, each line
                  standing for the Pro features it names (the owner, Dec 14, on six
                  lines beside Free's eighteen: "we couldnt list more pro features?")
    pro-count     the link under that column to every Pro feature, with their count
    pro-groups    each Pro group's one line (the column until Dec 14; no page uses it)
    pro-features  the Free and Pro page: every Pro feature by name, by group
    parts-before, parts-while, parts-after
                  Features: each free part of the app where it happens in the
                  stream, by the app's name, with its line from SAY below
    parts-pro     Features' With Pro: what Pro adds to those parts, and the parts
                  only Pro has
    tab-NAME      (the remake's Homes) what a free tab of the app's menu does, in the
                  app's own line (site-facts.json free_tabs), as tab-Live, tab-Chat ...
    names-before, names-while, names-after
                  (the remake's Homes) the free parts of the app by name, where they
                  happen in the stream
    pro-count-link  (the remake's Homes) the link to every Pro feature on the Free and
                  Pro page, with their count

What the site writes itself, once, is here: LINE (the owner's line for what
PeakSense is, Dec 14), each part's line on the site (SAY: the app's own sentence
is often a label or says "here"), and FREE_MORE (what the free list says that the
app's list doesn't: since Dec 14 the app's list has a line for each free tab). A part the app gains with no line in SAY stops the check:
write its line here by PeakSense's docs/site/README.md "How it is written".
"""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# The one line (the owner, Dec 14: GAMEPLAN 12.38 WBD1). The noun, where one is
# needed, is "streaming toolkit": "PeakSense is a free streaming toolkit for Windows".
LINE = "The free app for everything around your stream"

WHEN = {"parts-before": "Before you go live", "parts-while": "While you're live", "parts-after": "After you end it"}

# Each free part's line on the site, by its id in site-facts.json. {chat} is the
# platforms chat reads from (site-facts.json chat_platforms).
SAY = {
    "launch_and_go_live": "One button on a game starts it through its store, starts OBS if it isn't open, and counts down over your game while it loads, where only you see it. At zero you're live, after your intro if you picked one.",
    "rehearse": "The same run with OBS recording instead of streaming, so you can try the countdown, your scenes and the intro with nobody watching.",
    "stream_info": "Your title, game, tags and go-live words, kept for each game. Update sends them to Twitch, YouTube and Kick at once.",
    "title_template": "A title from your own words and fill-ins, like the game, the stream's number or a streak of days, with two more suggested in the way you write titles.",
    "check_obs": "Play a game for a minute while PeakSense measures what this PC and your connection can carry, then it sets OBS to match. Nothing changes while you're live.",
    "camera_zoom": "Lots of webcams forget their zoom, pan and tilt when they're unplugged or the PC sleeps. Save them once and PeakSense sets them again at every start and every Go live.",
    "line_up_camera": "Save where your head sits in the webcam's box, and PeakSense lines the camera up to it at every Go live, with the camera's own zoom or OBS's crop.",
    "schedule_out": "Puts this week's streams on Twitch's schedule and makes a Discord event for each one.",
    "my_games": "The games on this PC and in your streams in one list, from Steam, Epic Games, GOG, Battle.net, Xbox and the other stores. Launch starts a game through its store.",
    "scan_games": "Looks through this PC for games that didn't come from a store, and you tick the ones to add.",
    "steam_owned": "Shows the Steam games you own but haven't installed, ready to install.",
    "game_uninstall": "Uninstalls a Steam game from its card. Steam asks before it does.",
    "game_update": "Opens a Steam game's page in Steam when it has an update waiting.",
    "console_go_live": "For a game you play on a console. It sets the game on every platform and goes live, with Starting soon counting down on stream.",
    "run_of_show": "Moves OBS through your scenes for you: Starting soon, your intro, the game, and the Ending scene when you press End. The stream never ends by itself.",
    "auto_quality": "Pick the sources and filters your stream can do without, like a second camera or a blur, and one key hides them while OBS struggles and puts them back after.",
    "live_warnings": "When your mic goes quiet or the stream starts to lag, a small warning shows in the corner of your screen with a sound you hear even in a full-screen game. It never takes the game's focus.",
    "chat_overlay": "Puts your chat from {chat} on stream as a source in OBS. PeakSense adds it once, and after that a change to how it looks shows on stream straight away.",
    "reading_window": "Your chat in a see-through window over your game, for when you stream on one screen. Move it, size it and hide it with a key, and your clicks go through to the game.",
    "how_the_stream_went": "For each stream PeakSense watched live, its viewers, chat and followers on every platform.",
    "teammates_voices": "PeakSense tells the voices on a stream apart. Give them names, and your clips, their descriptions and the AI use them.",
    "squad_clips": "Sends each teammate you've named the clips they talk in, to their Discord channel, when you press Send.",
    "squad_view": "A teammate's recording of the same session next to yours, lined up by the sound you share, stacked for a Short or side by side.",
    "best_of": "Tick a few streams and get their best moments as one video, in stream order or the strongest first.",
    "your_voice": "A copy of your own voice for dubbed clips and narration, made and kept on this PC.",
    "dubbing": "A clip's speech in another language, said in your own voice. Only your lines are said again, and everyone else's stay as they were.",
    "narrator": "Spoken lines over a video, in your voice or the narrator's own, with the stream's sound dipped under them.",
    "stream_polish": "Chapters, a title, a description and a thumbnail for the stream itself, ready to copy to YouTube or Twitch.",
    "written_recap": "A few sentences on the stream and its best moment, ready to post to Discord.",
    "audio_version": "The stream's talk as an audio file with chapters, ready for a podcast app.",
    "sponsored": "One switch on a post a brand paid for. YouTube shows it as a paid promotion and TikTok as a paid partnership.",
}

# The free list goes on from the app's own (site-facts.json "free") with what that
# list doesn't say yet. {chat} as above; {post} is the platforms the site names
# for posting (site_platforms).
FREE_MORE = [
    "Rehearse, to try the whole run with nobody watching, and warnings while you're live",
    "How each stream went on every platform, with the voices on it told apart",
    "A written recap, an audio version and YouTube chapters for any stream",
    "Your own voice for dubbed clips and narration, made and kept on this PC",
    "Editing video files from your PC",
    "Posting to {post}",
    "An intro and outro for your stream",
    "The phone page and the OBS dock",
]

# The Free and Pro page's Pro column: a line, then the Pro features it stands for, by
# their names in site-facts.json's groups. It is the pick of them, as long as the
# Free column beside it (measure both when a line changes: the two boxes share a
# height, so a longer list leaves the other box empty at the bottom); every Pro
# feature is in pro-features further down the page, which the column links to with
# their count. A name here the app no longer has stops the check. A line says what
# makes it Pro (every stream, every new clip, many at once, by itself), because the
# free list offers some of the same things by hand.
PRO_COLUMN = [
    ("Big moments saved and posted while you're still live",
     ["Moments saved while live", "Moments posted while live"]),
    ("Your Twitch category follows the game",
     ["Category follows the game"]),
    ("Clips, a montage and a recap from every new stream, ready when you sit down",
     ["Clips from every stream", "A montage after each stream", "Recap"]),
    ("A thumbnail, title, description and chapters for each stream, ready for one OK",
     ["AI thumbnails", "Your stream, polished"]),
    ("Your squad sent the clips and montages they're in",
     ["Your squad's clips sent", "Your squad's montages"]),
    ("Posts at your audience's hours, on the platforms you pick, while you're away",
     ["Posts on schedule", "Your audience's hours"]),
    ("Title and thumbnail tests on YouTube",
     ["Title tests", "Thumbnail tests"]),
    ("Creator codes and the right playlist on every post",
     ["Creator codes", "Series and playlists"]),
    ("Weekly Peak, Stream Wrapped and a morning report",
     ["Weekly Peak every week", "Stream Wrapped", "Morning report"]),
    ("Picks that learn from what you keep, and advice on which clips grow your channel",
     ["Learns what you keep", "Insights' advice"]),
    ("Trim, reframe, caption or queue many clips at once",
     ["Trim selected clips", "Reframe selected clips", "Apply captions to selected clips", "Queue selected clips"]),
    ("Your logo and brand kit on every video",
     ["Your logo on every video", "Brand kit on everything"]),
    ("Sound effects and stickers placed, and a crop that follows the action",
     ["Sound effects placed", "Stickers placed", "Crop that follows the action"]),
    ("Stream music taken out of every new clip",
     ["Stream music taken out"]),
    ("Captions in more languages and a dubbed version in your own voice, on every new clip",
     ["Captions in more languages", "Dubbed clips"]),
    ("Logins for your editor and mods, and AI assistants that can work PeakSense for you",
     ["Editor and mod logins", "AI assistants"]),
]

MARK = re.compile(r"(<!-- facts:([\w-]+) -->)(.*?)(<!-- /facts:\2 -->)", re.S)


def facts(root=ROOT):
    with open(os.path.join(root, "site-facts.json"), encoding="utf-8") as f:
        return json.load(f)


def joined(names):
    names = list(names)
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def fill(text, f):
    return text.format(chat=joined(f.get("chat_platforms") or ["Twitch"]),
                       post=joined(f.get("site_platforms") or ["YouTube"]))


def e(text):
    return html.escape(text, quote=False)


def free_parts(f, when=None):
    return [p for p in f.get("parts", []) if p.get("free") and (when is None or p.get("when") == when)]


def pro_adds(f):
    """What Pro adds to the free parts, then the parts only Pro has, each named once."""
    out = []
    for p in f.get("parts", []):
        for add in (p.get("pro") or []) if p.get("free") else [p["name"]]:
            if add not in out:
                out.append(add)
    return out


def pro_says(f):
    """Each Pro feature's sentence in the app (its Pro tab's), by its name."""
    return {n: t for g in f.get("groups", []) for n, t in zip(g.get("features", []), g.get("features_say", []))}


def free_words(f):
    """What the free parts are called and say on the site: a phrase in here is free, not a Pro claim
    (since Dec 14 the app's Pro names are short, so "Written recap" is both)."""
    return " ".join(p["name"] + " " + fill(SAY.get(p["id"], ""), f) for p in free_parts(f)).lower()


def block(name, f, indent):
    pad = " " * indent
    if name == "free-list":
        items = list(f.get("free", [])) + [fill(t, f) for t in FREE_MORE]
        return "".join(f"{pad}<li>{e(t)}</li>\n" for t in items)
    if name == "pro-column":
        return "".join(f"{pad}<li>{e(line)}</li>\n" for line, _ in PRO_COLUMN)
    if name == "pro-count":
        n = sum(len(g.get("features", [])) for g in f.get("groups", []))
        return f'{pad}<a href="#proMoreTitle">All {n} Pro features by name</a>\n'
    if name == "pro-groups":
        return "".join(f"{pad}<li>{e(g['pro'])}</li>\n" for g in f.get("groups", []))
    if name == "pro-features":
        out = ""
        for g in f.get("groups", []):
            lis = "".join(f"{pad}    <li>{e(x)}</li>\n" for x in g.get("features", []))
            out += f"{pad}<div>\n{pad}  <h3>{e(g['title'])}</h3>\n{pad}  <ul>\n{lis}{pad}  </ul>\n{pad}</div>\n"
        return out
    if name in WHEN:
        rows = "".join(f"{pad}  <dt>{e(p['name'])}</dt><dd>{e(fill(SAY[p['id']], f))}</dd>\n"
                       for p in free_parts(f, WHEN[name]) if p["id"] in SAY)
        return f'{pad}<dl class="parts-list">\n{rows}{pad}</dl>\n'
    if name.startswith("tab-"):
        says = {t["tab"]: t["says"] for t in f.get("free_tabs", [])}
        return f'{pad}<p class="says">{e(says[name[4:]])}</p>\n'
    if name.startswith("names-"):
        lis = "".join(f"{pad}  <li>{e(p['name'])}</li>\n" for p in free_parts(f, WHEN["parts-" + name[6:]]))
        return f'{pad}<ul class="names">\n{lis}{pad}</ul>\n'
    if name == "pro-count-link":
        n = sum(len(g.get("features", [])) for g in f.get("groups", []))
        return f'{pad}<a href="pro.html#proMoreTitle">All {n} Pro features by name</a>\n'
    if name == "parts-pro":
        say = pro_says(f)
        lis = "".join(f"{pad}  <li><strong>{e(x)}.</strong> {e(say[x])}</li>\n" if say.get(x) else f"{pad}  <li>{e(x)}</li>\n"
                      for x in pro_adds(f))
        return f'{pad}<ul class="pro-adds">\n{lis}{pad}</ul>\n'
    raise KeyError(name)


def filled(page, f):
    def one(m):
        line_start = page.rfind("\n", 0, m.start()) + 1
        indent = len(page[line_start:m.start()]) - len(page[line_start:m.start()].lstrip(" "))
        return m.group(1) + "\n" + block(m.group(2), f, indent) + " " * indent + m.group(4)
    return MARK.sub(one, page)


def missing(f):
    """What the site can't fill: a free part with no line in SAY, and a Pro column line that stands for
    a feature the app doesn't have (or for one another line already stands for)."""
    out = [("a part with no line on the site (write it in tools/facts.py SAY)", p["name"])
           for p in free_parts(f) if p["id"] not in SAY]
    have = [x for g in f.get("groups", []) for x in g.get("features", [])]
    said = [x for _, names in PRO_COLUMN for x in names]
    out += [("the Pro column names a feature the app doesn't have (tools/facts.py PRO_COLUMN)", x) for x in said if x not in have]
    out += [("a Pro feature under two lines of the Pro column (tools/facts.py PRO_COLUMN)", x)
            for x in sorted(set(said)) if said.count(x) > 1]
    return out


def pages(root=ROOT):
    return sorted(n for n in os.listdir(root) if n.endswith(".html"))


def main(argv):
    f = facts()
    behind = []
    for name in pages():
        path = os.path.join(ROOT, name)
        page = open(path, encoding="utf-8").read()
        if not MARK.search(page):
            continue
        want = filled(page, f)
        if want != page:
            if "--check" in argv:
                behind.append(name)
            else:
                with open(path, "w", encoding="utf-8", newline="") as out:
                    out.write(want)
                print(f"{name}: filled from site-facts.json")
    for what, where in missing(f):
        print(f"  {what}: {where}")
    if "--check" in argv and behind:
        print("behind site-facts.json: " + ", ".join(behind) + " (run python3 tools/facts.py)")
    return 1 if (behind or missing(f)) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
