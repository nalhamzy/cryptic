"""Build the free "learn cryptic crosswords" pages from the app's own content pack.

Only content that is already free in the app goes on the web: lessons 1-5 with their
example and practice clues, the 80 most-used abbreviations (the app's free reference
also shows 80) and 12 signpost words per trick. Lessons 6-11 and the full reference
stay in the app (Pro).

    python tools/build_learn.py [path/to/cryptic.db]
"""
import collections
import html
import json
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
    r"C:/Users/PC/Documents/GitHub/IdealIntelligenceMobileApps/apps/cryptic/assets/content/cryptic.db")
BASE = "https://nalhamzy.github.io/cryptic/"
IOS = "https://apps.apple.com/app/id6832075752"
PLAY = "https://play.google.com/store/apps/details?id=com.idealai.cryptic"
FREE_ABBR = 80
FREE_IND = 12

PAGES = {  # lesson id -> (slug, title, description)
    "l01": ("", "How to Solve Cryptic Crosswords: A Beginner's Guide",
            "Learn how cryptic crossword clues work: the definition, the wordplay and the surface. "
            "Free lessons with clues you can try, and the signpost words to look for."),
    "l02": ("anagrams/", "Anagram Clues in Cryptic Crosswords, with Practice",
            "How anagram clues work, the signpost words that mean 'mix these letters', "
            "worked examples and practice clues with step-by-step hints."),
    "l03": ("hidden-words/", "Hidden Word Clues in Cryptic Crosswords, with Practice",
            "How to spot a hidden word clue, the words that signal one, worked examples "
            "and practice clues with step-by-step hints."),
    "l04": ("charades/", "Charade Clues and Abbreviations in Cryptic Crosswords",
            "How charade clues build answers from small pieces, the abbreviations setters use, "
            "worked examples and practice clues with hints."),
    "l05": ("containers/", "Container Clues in Cryptic Crosswords, with Practice",
            "How container clues put one word inside another, the words that signal it, "
            "worked examples and practice clues with step-by-step hints."),
}
IND_FOR = {"l02": ["anagram"], "l03": ["hidden"], "l05": ["container"], "l04": []}
TRICK_NAMES = {
    "anagram": "Anagram (mix the letters)", "hidden": "Hidden word", "container": "Container (one inside another)",
    "reversal": "Reversal (read backwards)", "homophone": "Homophone (sounds like)",
    "initials": "First letters", "finals": "Last letters", "middle": "Middle letters",
    "behead": "Remove the first letter", "curtail": "Remove the last letter",
    "alternate_odd": "Odd letters", "alternate_even": "Even letters",
}

con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
lessons = {r["id"]: r for r in con.execute("select * from lessons order by ord")}
assert all(lessons[i]["free"] == 1 for i in PAGES), "only free lessons go on the web"


def esc(s):
    return html.escape(s, quote=True)


def inline(s):
    s = esc(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", s)
    return s


def md(text):
    out, lst = [], None
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = block.strip().split("\n")
        if all(re.match(r"- ", l) for l in lines):
            out.append("<ul>" + "".join(f"<li>{inline(l[2:])}</li>" for l in lines) + "</ul>")
        elif all(re.match(r"\d+\. ", l) for l in lines):
            out.append("<ol>" + "".join("<li>" + inline(re.sub(r"^\d+\. ", "", l)) + "</li>" for l in lines) + "</ol>")
        elif len(lines) > 1 and re.match(r"\*\*.+\*\*$", lines[0]) and all(re.match(r"(- |\d+\. )", l) for l in lines[1:]):
            out.append(f"<h3>{inline(lines[0][2:-2])}</h3>")
            out.append(md("\n".join(lines[1:])))
        elif re.match(r"\*\*[^*]+\*\*$", block.strip()):
            out.append(f"<h3>{inline(block.strip()[2:-2])}</h3>")
        else:
            out.append("<p>" + "<br>".join(inline(l) for l in lines) + "</p>")
    return "\n".join(out)


def clue_html(cid, practice):
    r = con.execute("select * from clues where id=?", (cid,)).fetchone()
    clue, d = r["clue"], r["definition_text"]
    if r["definition_position"] == "start" and clue.startswith(d):
        marked = f'<span class="d">{esc(d)}</span>{esc(clue[len(d):])}'
    elif r["definition_position"] == "end" and clue.endswith(d):
        marked = f'{esc(clue[:-len(d)])}<span class="d">{esc(d)}</span>'
    else:
        marked = esc(clue)
    steps = "".join(f"<li>{esc(s)}</li>" for s in json.loads(r["explanation_json"]))
    answer = r["answer"]
    letters = re.sub(r"[^A-Z]", "", answer.upper())
    if not practice:
        return (f'<figure class="clue worked show-def">'
                f'<p class="ct">{marked} <span class="en">{esc(r["enumeration"])}</span></p>'
                f'<p class="ans">{esc(answer)}</p><ol class="steps">{steps}</ol>'
                f'<figcaption>The surface: {esc(r["surface_hint"])}</figcaption></figure>')
    return (f'<figure class="clue try" data-a="{esc(letters)}">'
            f'<p class="ct">{marked} <span class="en">{esc(r["enumeration"])}</span></p>'
            f'<form class="row"><label class="sr" for="a-{cid}">Your answer</label>'
            f'<input id="a-{cid}" autocomplete="off" autocapitalize="characters" spellcheck="false" '
            f'maxlength="{len(answer) + 4}" placeholder="{"_ " * len(letters)}">'
            f'<button>Check</button></form><p class="msg" aria-live="polite"></p>'
            f'<div class="row hints"><button type="button" data-h="def">Show the definition</button>'
            f'<button type="button" data-h="step">Next hint</button>'
            f'<button type="button" data-h="all">Show the answer</button></div>'
            f'<p class="ans" hidden>{esc(answer)}</p><ol class="steps" data-n="0">{steps}</ol></figure>')


def store_links(campaign):
    play = f"{PLAY}&utm_source=cryptic-site&utm_campaign={campaign}"
    return (f'<a class="btn" href="{IOS}">App Store</a>'
            f'<a class="btn" href="{esc(play)}">Google Play</a>')


def app_card(campaign):
    return ('<aside class="app"><img src="{up}icon.png" width="64" height="64" alt="">'
            f'<div><b>Cryptic Daily: Crossword Coach</b>'
            f'<p>One 5×5 cryptic mini a day, with a coach that explains any clue step by step. '
            f'Free: today\'s mini, the daily clue, every hint and lessons 1 to 5. No ads.</p>'
            f'<div class="row">{store_links(campaign)}</div></div></aside>')


def course_nav(current):
    items = []
    for lid, l in lessons.items():
        label = f'{l["ord"]}. {esc(l["title"])}'
        if lid in PAGES:
            href = "{up}learn/" + PAGES[lid][0]
            cur = ' aria-current="page"' if lid == current else ""
            items.append(f'<li><a href="{href}"{cur}>{label}</a></li>')
        else:
            items.append(f'<li class="app-only">{label} <span>in the app</span></li>')
    return '<nav class="course" aria-label="Lessons"><ol>' + "".join(items) + "</ol></nav>"


def page(path, title, desc, body, campaign):
    depth = path.count("/")
    up = "../" * depth
    canon = BASE + path
    doc = f"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{canon}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:type" content="article">
<link rel="stylesheet" href="{up}learn/learn.css">
<link rel="icon" href="{up}icon.png">
</head>
<body>
<header class="top"><a class="brand" href="{up}">Cryptic Daily</a>
<nav><a href="{up}daily/">Daily clue</a><a href="{up}learn/">Learn</a><a href="{up}learn/abbreviations/">Abbreviations</a></nav></header>
<main>
{body}
</main>
<footer>
<p>Lessons and clues from <a href="{up}">Cryptic Daily</a>. Every clue is checked letter by letter before it ships.</p>
<p><a href="{up}privacy.html">Privacy</a> · <a href="{up}support.html">Support</a> · © Ideal Intelligence</p></footer>
<script src="{up}learn/learn.js" defer></script>
</body>
</html>
"""
    doc = doc.replace("<footer><p>{course_nav_placeholder}</p>\n", "<footer>\n")
    doc = doc.replace("{up}", up).replace("{campaign}", campaign)
    out = ROOT / path / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    return path


def indicators(transform, n=FREE_IND):
    rows = [r[0] for r in con.execute("select phrase from reference_ind where transform=?", (transform,))]
    return rows[:n], len(rows)


built = []
for lid, (slug, title, desc) in PAGES.items():
    l = lessons[lid]
    path = "learn/" + slug
    campaign = "learn-" + (slug.strip("/") or "guide")
    parts = [f'<p class="kicker">Lesson {l["ord"]} of {len(lessons)} · free</p>',
             f"<h1>{esc(title)}</h1>", f'<p class="lead">{esc(l["subtitle"])}.</p>',
             '<div class="body">' + md(l["body_md"]) + "</div>"]
    for t in IND_FOR.get(lid, []):
        words, total = indicators(t)
        parts.append(f'<h2>Signpost words for {esc(TRICK_NAMES[t].split(" (")[0].lower())}s</h2>'
                     f'<p class="chips">' + "".join(f"<span>{esc(w)}</span>" for w in words) + "</p>"
                     f'<p class="small">{len(words)} of {total}. The app lists them all.</p>')
    ex = json.loads(l["example_clue_ids"])
    pr = json.loads(l["practice_clue_ids"])
    parts.append("<h2>Worked examples</h2>")
    parts.append('<p class="small">The <span class="d">underlined</span> part is the definition.</p>')
    parts += [clue_html(c, False) for c in ex]
    parts.append("<h2>Now you try</h2>")
    parts.append('<p class="small">Type your answer, or take one hint at a time.</p>')
    parts += [clue_html(c, True) for c in pr]
    parts.append(app_card(campaign))
    if lid == "l01":
        parts.append("<h2>The kinds of clue</h2><p>Most clues use one of a handful of tricks. "
                     "Lessons 1 to 5 are free here and in the app; lessons 6 to 11 are in the app.</p>")
    parts.append(course_nav(lid))
    nxt = {"l01": "l02", "l02": "l03", "l03": "l04", "l04": "l05"}.get(lid)
    if nxt:
        parts.append(f'<p class="next"><a class="btn ghost" href="{{up}}learn/{PAGES[nxt][0]}">'
                     f'Next: {esc(lessons[nxt]["title"])} →</a></p>')
    built.append(page(path, title, desc, "\n".join(parts), campaign))

# Abbreviations: the 80 that the shipped clues actually use most.
known = {(w.lower(), L) for w, L in con.execute("select word, letters from reference_abbr")}
use = collections.Counter()


def walk(o):
    if isinstance(o, dict):
        if o.get("base_kind") == "abbr" and o.get("from") and o.get("base"):
            use[(o["from"].lower(), o["base"].upper())] += 1
        for v in o.values():
            walk(v)
    elif isinstance(o, list):
        for v in o:
            walk(v)


for (w,) in con.execute("select wordplay_json from clues"):
    walk(json.loads(w))
top = [k for k, _ in use.most_common() if k in known][:FREE_ABBR]
if len(top) < FREE_ABBR:  # fill from the common short list if usage runs out
    for w, L in con.execute("select word, letters from reference_abbr order by length(letters), word"):
        if (w.lower(), L) not in top and len(top) < FREE_ABBR:
            top.append((w.lower(), L))
top.sort()
total_abbr = con.execute("select count(*) from reference_abbr").fetchone()[0]
rows = "".join(f"<tr><td>{esc(w)}</td><td>{esc(L)}</td></tr>" for w, L in top)
ind_blocks = []
for t in ["anagram", "hidden", "container", "reversal", "homophone", "initials", "finals",
          "middle", "behead", "curtail", "alternate_odd", "alternate_even"]:
    words, total = indicators(t)
    ind_blocks.append(f"<h3>{esc(TRICK_NAMES[t])}</h3><p class=\"chips\">"
                      + "".join(f"<span>{esc(w)}</span>" for w in words) + "</p>")
abbr_title = "Cryptic Crossword Abbreviations: The 80 You Will Meet Most"
abbr_desc = ("The abbreviations cryptic crossword setters use most, like right = R, church = CH and "
             "quiet = P, plus the signpost words for anagrams, reversals and hidden words.")
abbr_body = f"""<p class="kicker">Reference · free</p>
<h1>{abbr_title}</h1>
<p class="lead">Setters shrink words to a letter or two: <em>right</em> becomes R, <em>church</em> becomes CH,
<em>quiet</em> becomes P (from music's <em>piano</em>). These are the {FREE_ABBR} that come up most often in
our {con.execute('select count(*) from clues').fetchone()[0]:,} checked clues.</p>
<label class="find"><span>Find a word</span><input id="q" type="search" placeholder="e.g. river" autocomplete="off"></label>
<div class="tablewrap"><table id="abbr"><thead><tr><th>Word in the clue</th><th>Letters</th></tr></thead>
<tbody>{rows}</tbody></table></div>
<p class="small">{FREE_ABBR} of {total_abbr:,}. The full list is searchable in the app.</p>
{app_card("abbreviations")}
<h2>Signpost words</h2>
<p>A signpost (setters say <em>indicator</em>) names the trick. Here are {FREE_IND} for each.</p>
{"".join(ind_blocks)}
<p class="next"><a class="btn ghost" href="{{up}}learn/">Start the free lessons →</a></p>"""
built.append(page("learn/abbreviations/", abbr_title, abbr_desc, abbr_body, "abbreviations"))

urls = ["", "learn/"] + [b for b in built if b != "learn/"]
(ROOT / "sitemap.xml").write_text(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join(f"  <url><loc>{BASE}{u}</loc></url>\n" for u in dict.fromkeys(urls)) + "</urlset>\n",
    encoding="utf-8")
(ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\n", encoding="utf-8")
print("built:", ", ".join(built))
