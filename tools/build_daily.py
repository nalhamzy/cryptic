"""Build the web "cryptic clue of the day" from the app's own content pack.

Writes daily/clues.json (one checked clue per day, the same for every visitor) and
daily/index.html. The home page loads the same widget (daily/daily.js). The page also carries
the clues that have already had their day, with worked answers, as plain HTML; daily.js adds the
days since the last build. Never bake in today's or tomorrow's clue. Only gentle and
standard clues (difficulty <= 2.5) are used, never the lesson clues already on the learn
pages, with clue types spread out so two days in a row rarely share a trick.

    python tools/build_daily.py [path/to/cryptic.db]
"""
import html
import json
import random
import re
import sqlite3
import sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # works under python -I too
from app_bar import bar as app_bar  # noqa: E402  the top 'get the app' bar

# Google Analytics 4 (studio property, ID G-LGG5NC67BR): goes once in every page <head>.
GA_TAG = """<!-- Google Analytics 4: property "Ideal Intelligence web sites", stream "All studio web sites", ID G-LGG5NC67BR.
     Paste once inside <head> of every page. No ads storage anywhere; in the EEA, UK and Switzerland
     GA cookies stay off (cookieless pings only). Same consent setup as Planify's public/ga.js. -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-LGG5NC67BR"></script>
<script>
window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}
(function(){var n={ad_storage:"denied",ad_user_data:"denied",ad_personalization:"denied"},
eu=["AT","BE","BG","HR","CY","CZ","DK","EE","FI","FR","DE","GR","HU","IE","IT","LV","LT","LU","MT","NL","PL","PT","RO","SK","SI","ES","SE","IS","LI","NO","GB","CH"];
gtag("consent","default",Object.assign({analytics_storage:"denied",region:eu},n));
gtag("consent","default",Object.assign({analytics_storage:"granted"},n));})();
gtag("js",new Date());
gtag("config","G-LGG5NC67BR",{allow_google_signals:false,allow_ad_personalization_signals:false});
</script>"""

ROOT = Path(__file__).resolve().parent.parent
DB = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
    r"C:/Users/PC/Documents/GitHub/IdealIntelligenceMobileApps/apps/cryptic/assets/content/cryptic.db")
START = "2026-12-05"   # day 1; never change once published, or numbers shift
DAYS = 366
MAX_DIFF = 2.5

con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
lesson_ids = set()
for ex, pr in con.execute("select example_clue_ids, practice_clue_ids from lessons"):
    lesson_ids |= set(json.loads(ex)) | set(json.loads(pr))

pool = [r for r in con.execute("select * from clues where difficulty <= ? order by id", (MAX_DIFF,))
        if r["id"] not in lesson_ids]
rng = random.Random(20261205)
rng.shuffle(pool)
# Spread types: greedily avoid repeating yesterday's type, and never repeat an answer.
out, seen = [], set()
while len(out) < DAYS and pool:
    prev = out[-1]["type"] if out else None
    pick = next((r for r in pool if r["primary_type"] != prev and r["answer"] not in seen), None) \
        or next((r for r in pool if r["answer"] not in seen), None)
    if pick is None:
        break
    pool.remove(pick)
    seen.add(pick["answer"])
    clue, d = pick["clue"], pick["definition_text"]
    if pick["definition_position"] == "start" and clue.startswith(d):
        parts = ["", d, clue[len(d):]]
    elif pick["definition_position"] == "end" and clue.endswith(d):
        parts = [clue[:-len(d)], d, ""]
    else:
        parts = [clue, "", ""]
    steps = json.loads(pick["explanation_json"])
    out.append({"type": pick["primary_type"], "parts": parts, "en": pick["enumeration"],
                "a": re.sub(r"[^A-Z]", "", pick["answer"].upper()), "answer": pick["answer"],
                "steps": steps, "surface": pick["surface_hint"]})
assert len(out) == DAYS, len(out)

(ROOT / "daily").mkdir(exist_ok=True)
(ROOT / "daily/clues.json").write_text(
    json.dumps({"start": START, "clues": out}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

# Past clues, newest first. The last one baked in is two days old, so that it is over in every time zone.
day1 = date.fromisoformat(START)
last = (date.today() - day1).days - 1      # its number: clue No. 1 ran on START
assert 1 <= last <= DAYS
e = html.escape


def long_date(no):
    d = day1 + timedelta(days=no - 1)
    return f"{d.day} {d:%B %Y}"


# Where each trick is taught on the site (the glossary covers the ones without a page of their own).
LESSON = {"Anagram": "anagrams/", "Hidden word": "hidden-words/", "Charade": "charades/", "Container": "containers/",
          "Double definition": "double-definitions/", "Homophone": "homophones/", "Initial letters": "indicators/",
          "Alternate letters": "indicators/", "Deletion": "indicators/"}


def trick(t, text=None):
    return f'<a href="../learn/{LESSON[t]}">{e(text or t.lower())}</a>'


def past(no):
    c = out[no - 1]
    a, b, z = c["parts"]
    steps = "".join(f"<li>{e(t)}</li>" for t in c["steps"])
    return (f'<li class="clue"><p class="small">No. {no} · {long_date(no)}</p>'
            f'<p class="ct">{e(a)}{e(b)}{e(z)} <span class="en">{e(c["en"])}</span></p>'
            f'<details><summary>Answer and how it works</summary><p class="ans">{e(c["answer"])}</p>'
            f'<p class="small">Type of clue: {trick(c["type"])}. Definition: “{e(b.strip() or "the two halves")}”.</p>'
            f'<ol class="steps">{steps}</ol></details></li>')


past_html = "\n".join(past(no) for no in range(last, max(0, last - 60), -1))
w = out[5]  # the worked example in the page text below: No. 6, 10 December 2026
assert (w["answer"], "".join(w["parts"]), w["en"]) == ("TREAT", "Time right to eat, a delight", "(5)") and last >= 6
assert all(c["en"] == "(5)" for c in out)  # the page says every answer has five letters

# How often each trick comes up in the year of daily clues, and what gives it away.
LOOK = [("Hidden word", "The answer sits whole inside the clue, next to a word like “in”, “part of” or “some”."),
        ("Anagram", "A word that means change or disorder, usually next to exactly five letters."),
        ("Charade", "Short pieces in a row. Small words often shrink: time to T, right to R."),
        ("Initial letters", "“Initially”, “first” or “at first”: take the first letters."),
        ("Double definition", "A very short clue that gives the same answer twice, with no signpost."),
        ("Alternate letters", "“Oddly”, “evenly” or “regularly”: take every other letter.")]
n_type = Counter(c["type"] for c in out)
rest = sum(n for t, n in n_type.items() if t not in dict(LOOK))
assert n_type["Container"] and n_type["Homophone"] and [t for t, _ in LOOK] == [t for t, _ in n_type.most_common(len(LOOK))]
tricks_html = "".join(f"<tr><td>{trick(t, t)}</td><td>{n_type[t]}</td><td>{e(look)}</td></tr>" for t, look in LOOK)

# One free 5x5 grid to solve on the page. Written for the web, not taken from the app: six original clues, checked here.
# (number, direction, row, column, answer, type, clue before / definition / after, proof, steps)
GRID = [
    (1, "across", 0, 0, "STONE", "Anagram", ("Notes rewritten in ", "rock", ""), ("anagram", "NOTES"),
     ["The definition is “rock”, at the end.", "“rewritten” tells you to rearrange the letters of NOTES.", "NOTES rearranged gives STONE."]),
    (4, "across", 2, 0, "EVENT", "Hidden word", ("", "Occasion", " found in seven tents"), ("hidden", "seven tents"),
     ["The definition is “Occasion”, at the start.", "“found in” tells you the answer is hidden in “seven tents”.", "sEVEN Tents hides EVENT."]),
    (5, "across", 4, 0, "TRAIN", "Container", ("Artist inside tin ", "coach", ""), ("container", "TIN", "RA"),
     ["The definition is “coach”: to coach someone is to teach them.", "An artist is RA in crosswords (a Royal Academician). “inside” puts those letters into TIN.", "T(RA)IN gives TRAIN."]),
    (1, "down", 0, 0, "SHEET", "Charade", ("She and film alien get ", "a piece of paper", ""), ("join", "SHE", "ET"),
     ["The definition is “a piece of paper”, at the end.", "“She” stays as SHE. The film alien is ET.", "SHE + ET gives SHEET."]),
    (2, "down", 0, 2, "OPERA", "Charade", ("Work time for ", "sung drama", ""), ("join", "OP", "ERA"),
     ["The definition is “sung drama”, at the end.", "A musical work is an opus, shortened to OP. A long time is an ERA.", "OP + ERA gives OPERA."]),
    (3, "down", 0, 4, "EATEN", "Homophone", ("", "Swallowed", " by a famous school, we hear"), ("sounds like", "ETON"),
     ["The definition is “Swallowed”, at the start.", "“we hear” tells you to say a word aloud: the famous school is Eton.", "Eton sounds like EATEN."]),
]
cells = {}
for no, way, row, col, a, t, parts, proof, steps in GRID:
    kind, src = proof[0], "".join(proof[1:]).replace(" ", "").upper()
    assert len(a) == 5 and {"anagram": sorted(src) == sorted(a), "hidden": a in src and a not in proof[1].upper().split(),
                            "container": proof[1][0] + proof[-1] + proof[1][1:] == a, "join": src == a, "sounds like": True}[kind], a
    for i, ch in enumerate(a):
        k = (row + i, col) if way == "down" else (row, col + i)
        assert cells.setdefault(k, ch) == ch, (a, k)  # every crossing agrees
    assert not con.execute("select count(*) from clues where upper(clue)=? or (upper(answer)=? and primary_type=?)",
                           ("".join(parts).upper(), a, t)).fetchone()[0], a  # not one of the app's clues
assert len(cells) == 21


def grid_clue(g):
    no, way, row, col, a, t, (b, d, z), _, steps = g
    return (f'<li data-no="{no}" data-way="{way}" data-row="{row}" data-col="{col}" data-a="{a}"><p class="ct"><b>{no}</b> '
            f'{e(b)}<span class="gd">{e(d)}</span>{e(z)} <span class="en">(5)</span></p>'
            f'<details><summary>Answer and how it works</summary><p class="ans">{a}</p><p class="small">Type of clue: {trick(t)}.</p>'
            f'<ol class="steps">{"".join(f"<li>{e(x)}</li>" for x in steps)}</ol></details></li>')


grid_html = "".join(f'<h3>{way.title()}</h3><ol class="gclues">{"".join(grid_clue(g) for g in GRID if g[1] == way)}</ol>' for way in ("across", "down"))

IOS = "https://apps.apple.com/app/id6832075752"
PLAY = "https://play.google.com/store/apps/details?id=com.idealai.cryptic&amp;utm_source=cryptic-site&amp;utm_campaign=daily"
TITLE = "Cryptic Clue of the Day: Free Daily Cryptic Crossword Clue"
DESC = ("Play today's cryptic crossword clue free, with hints and a worked answer. "
        "Then solve a small 5×5 cryptic crossword on the page. New clue at midnight.")
assert len(TITLE) <= 60 and len(DESC) <= 155
BASE = "https://nalhamzy.github.io/cryptic/"
doc = f"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(TITLE)}</title>
<meta name="description" content="{html.escape(DESC)}">
<link rel="canonical" href="{BASE}daily/">
<meta property="og:title" content="Today's cryptic clue: can you solve it?">
<meta property="og:description" content="{html.escape(DESC)}">
<meta property="og:url" content="{BASE}daily/">
<meta property="og:image" content="{BASE}icon.png">
<meta property="og:type" content="website">
<link rel="stylesheet" href="../learn/learn.css">
<link rel="icon" href="../icon.png">
{GA_TAG}
</head>
<body>
{app_bar("../")}
<header class="top"><a class="brand" href="../">Cryptic Daily</a>
<nav><a href="../daily/" aria-current="page">Clue of the day</a><a href="../learn/">Learn</a><a href="../learn/abbreviations/">Abbreviations</a></nav></header>
<main>
<p class="kicker">Free · new every day</p>
<h1>Cryptic clue of the day</h1>
<p class="lead">One cryptic crossword clue a day, with a five-letter answer. Solve it cold, or take one hint at a time.</p>
<p>This is a single clue, not a full crossword. Want a grid? <a href="#grid">Solve a small 5×5 cryptic crossword</a> further down this page.</p>
<div id="today"><noscript><p>Turn on JavaScript to play today's clue.</p></noscript></div>
<h2 id="grid">Solve a small cryptic crossword: 5×5, six clues</h2>
<p>A free practice grid to play here. It stays the same from day to day. Tap a square and type; tap it again to change direction.</p>
<div id="play"></div>
{grid_html}
<p>Want more? <a href="../learn/easy-cryptic-crosswords/">Six easy cryptic crosswords</a> to play or print, with every answer explained.</p>
<p>New to grids? Read <a href="../learn/mini-cryptic-crossword/">how to solve a 5×5 mini cryptic</a>: which clue to start with, and how the crossing letters help.</p>
<aside class="app"><img src="../icon.png" width="64" height="64" alt="">
<div><b>Want a new grid every day?</b>
<p>Cryptic Daily gives you a 5×5 cryptic mini every day and a coach that explains any clue step by step. Free to play, no ads.</p>
<div class="row"><a class="btn" href="{IOS}">App Store</a><a class="btn" href="{PLAY}">Google Play</a></div></div></aside>
<h2>A clue of the day, worked</h2>
<p>This was clue No. 6, on 10 December 2026. It shows the routine that cracks most daily clues.</p>
<figure class="clue"><p class="ct">Time right to eat, <span class="d">a delight</span> <span class="en">(5)</span></p>
<ol class="steps"><li><b>Count.</b> The (5) means one word of five letters.</li>
<li><b>Try each end as the definition.</b> It is always the first or the last few words, apart from a rare clue that is all definition. Here “a delight” at the end could stand alone as a meaning.</li>
<li><b>Build from what is left:</b> “Time right to eat”. Crosswords shorten time to T and right to R. The word “eat” is used as it is.</li>
<li><b>Join the parts and check:</b> T + R + EAT = TREAT. A treat is a delight, and it has five letters. Both halves agree, so it is right.</li></ol>
<p class="ans">TREAT</p></figure>
<p>That trick is called a <a href="../learn/charades/">charade</a>: short pieces in a row.</p>
<h2>Which trick is today's clue?</h2>
<p>Most daily clues use one of six tricks. The middle column counts them in our {DAYS} daily clues, next to what gives each one away. Tap a trick to learn it, with practice clues or a list of its signpost words.</p>
<div class="tablewrap"><table class="two tricks"><thead><tr><th>Trick</th><th>Clues</th><th>What to look for</th></tr></thead><tbody>{tricks_html}</tbody></table></div>
<p>The other {rest} are <a href="../learn/containers/">containers</a>, <a href="../learn/homophones/">homophones</a> and a deletion. If you cannot see where to start, read <a href="../learn/find-the-definition/">how to find the definition</a>, look up a short word in the <a href="../learn/abbreviations/">abbreviations list</a>, or begin with the <a href="../learn/">beginner's guide to cryptic clues</a>.</p>
<h2>Earlier clues of the day, with answers</h2>
<p>Missed a day? Try these first, then open the answer. Newest at the top.</p>
<ol class="past" id="past" data-last="{last}">
{past_html}
</ol>
<h2>Questions</h2>
<h3>When does the clue change?</h3>
<p>At midnight where you are. Everyone gets the same clue on the same date, so you can compare with a friend.</p>
<h3>Is this a full daily cryptic crossword?</h3>
<p>No. It is one clue a day, which takes a few minutes. The 5×5 grid above is a fixed practice puzzle. The Cryptic Daily app has a new 5×5 grid each day, and today's is free.</p>
<h3>Is it free?</h3>
<p>Yes. The clue, every hint and the answer are free, with no sign-up. Your streak is kept in this browser only.</p>
<h3>How do the hints work?</h3>
<p>The first hint underlines the <span class="d">definition</span>. The next ones walk through the wordplay and stop one step short of the answer. “Show the answer” opens the full explanation.</p>
<h3>Where do the clues come from?</h3>
<p>They were written for our own Cryptic Daily app, and each one is checked letter by letter. They are on the gentle side. The six clues in the practice grid were written for this page.</p>
</main>
<footer>
<p>Clues from <a href="../">Cryptic Daily</a>. Every clue is checked letter by letter before it ships.</p>
<p><a href="../privacy.html">Privacy</a> · <a href="../support.html">Support</a> · © Ideal Intelligence</p></footer>
<script src="daily.js" defer></script>
<script src="grid.js" defer></script>
</body>
</html>
"""
(ROOT / "daily/index.html").write_text(doc, encoding="utf-8")
assert f"No. {last + 1} " not in doc and f'class="ans">{out[last]["answer"]}<' not in doc

sm = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
if f"{BASE}daily/" not in sm:
    sm = sm.replace(f"  <url><loc>{BASE}</loc></url>\n",
                    f"  <url><loc>{BASE}</loc></url>\n  <url><loc>{BASE}daily/</loc></url>\n")
    (ROOT / "sitemap.xml").write_text(sm, encoding="utf-8")
print("daily clues:", len(out), "types:", {t: sum(c["type"] == t for c in out) for t in {c["type"] for c in out}})
