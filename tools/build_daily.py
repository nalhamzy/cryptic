"""Build the web "cryptic clue of the day" from the app's own content pack.

Writes daily/clues.json (one checked clue per day, the same for every visitor) and
daily/index.html. The home page loads the same widget (daily/daily.js). Only gentle and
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

IOS = "https://apps.apple.com/app/id6832075752"
PLAY = "https://play.google.com/store/apps/details?id=com.idealai.cryptic&amp;utm_source=cryptic-site&amp;utm_campaign=daily"
TITLE = "Cryptic Clue of the Day: Today's Cryptic Crossword Clue, with Hints"
DESC = ("A new cryptic crossword clue every day, free. Solve it, or take one hint at a time: "
        "the definition, then the wordplay, then the full explanation.")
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
<nav><a href="../daily/" aria-current="page">Daily clue</a><a href="../learn/">Learn</a><a href="../learn/abbreviations/">Abbreviations</a></nav></header>
<main>
<p class="kicker">Free · new every day</p>
<h1>Cryptic clue of the day</h1>
<p class="lead">One cryptic crossword clue a day. Solve it cold, or take one hint at a time.</p>
<div id="today"><noscript><p>Turn on JavaScript to play today's clue.</p></noscript></div>
<aside class="app"><img src="../icon.png" width="64" height="64" alt="">
<div><b>Want a whole puzzle?</b>
<p>Cryptic Daily gives you a 5×5 cryptic mini every day and a coach that explains any clue step by step. Free to play, no ads.</p>
<div class="row"><a class="btn" href="{IOS}">App Store</a><a class="btn" href="{PLAY}">Google Play</a></div></div></aside>
<h2>How the hints work</h2>
<p>Every cryptic clue has two halves: a plain <span class="d">definition</span> at one end, and wordplay that builds the same answer. The first hint underlines the definition. The next ones walk through the wordplay. New to cryptics? <a href="../learn/">Start with the free beginner's guide</a>.</p>
</main>
<footer>
<p>Clues from <a href="../">Cryptic Daily</a>. Every clue is checked letter by letter before it ships.</p>
<p><a href="../privacy.html">Privacy</a> · <a href="../support.html">Support</a> · © Ideal Intelligence</p></footer>
<script src="daily.js" defer></script>
</body>
</html>
"""
(ROOT / "daily/index.html").write_text(doc, encoding="utf-8")

sm = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
if f"{BASE}daily/" not in sm:
    sm = sm.replace(f"  <url><loc>{BASE}</loc></url>\n",
                    f"  <url><loc>{BASE}</loc></url>\n  <url><loc>{BASE}daily/</loc></url>\n")
    (ROOT / "sitemap.xml").write_text(sm, encoding="utf-8")
print("daily clues:", len(out), "types:", {t: sum(c["type"] == t for c in out) for t in {c["type"] for c in out}})
