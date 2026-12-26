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

sys.path.insert(0, str(Path(__file__).resolve().parent))  # works under python -I too
from app_bar import bar as app_bar  # noqa: E402  the top 'get the app' bar
import easy_grids  # noqa: E402  the six printable beginner puzzles
import cheat_sheet  # noqa: E402  the nine-tricks section and one-page PDF on learn/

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
BASE = "https://nalhamzy.github.io/cryptic/"
IOS = "https://apps.apple.com/app/id6832075752"
PLAY = "https://play.google.com/store/apps/details?id=com.idealai.cryptic"
FREE_ABBR = 80
FREE_IND = 12

PAGES = {  # lesson id -> (slug, title, description)
    "l01": ("", "How to Solve Cryptic Crosswords: A Beginner's Guide",
            "How to solve cryptic crosswords, step by step: nine kinds of clue with examples, "
            "clues to try with hints, and a free one-page PDF cheat sheet."),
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


GUIDE_LINKS = [("learn/#cheat-sheet", "Cryptic crossword cheat sheet: nine kinds of clue on one page (PDF)"),
               ("learn/easy-cryptic-crosswords/", "Six easy cryptic crosswords to play or print, with answers explained"),
               ("learn/glossary/", "Glossary of cryptic crossword terms"),
               ("learn/find-the-definition/", "How to find the definition in a cryptic clue"),
               ("learn/mini-cryptic-crossword/", "How to solve a 5×5 mini cryptic crossword"),
               ("learn/abbreviations/", "Cryptic crossword abbreviations: the 80 you will meet most"),
               ("learn/indicators/", "Cryptic crossword indicators: signpost words by trick"),
               ("learn/how-to-solve-anagrams/", "How to solve anagrams in cryptic crosswords"),
               ("learn/double-definitions/", "Double definition clues"),
               ("learn/homophones/", "Homophone clues, with practice")]


def more_guides(current):
    items = "".join(f'<li><a href="{{up}}{p}">{esc(t)}</a></li>' for p, t in GUIDE_LINKS if p != current)
    return f'<nav class="guides" aria-label="More free guides"><h2>More free guides</h2><ul>{items}</ul></nav>'



def page(path, title, desc, body, campaign, ld=None, script="learn/learn.js"):
    if ld:  # new guide pages: keep the snippet whole
        assert len(title) <= 60 and len(desc) <= 155, (path, len(title), len(desc))
    depth = path.count("/")
    up = "../" * depth
    canon = BASE + path
    ld_tag = ""
    if ld:
        ld_tag = ('<script type="application/ld+json">'
                  + json.dumps(ld, ensure_ascii=False).replace("</", "<\\/") + "</script>\n")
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
{ld_tag}{GA_TAG}
</head>
<body>
{app_bar(up)}
<header class="top"><a class="brand" href="{up}">Cryptic Daily</a>
<nav><a href="{up}daily/">Clue of the day</a><a href="{up}learn/">Learn</a><a href="{up}learn/abbreviations/">Abbreviations</a></nav></header>
<main>
{body}
</main>
<footer>
<p>Lessons and clues from <a href="{up}">Cryptic Daily</a>. Every clue is checked letter by letter before it ships.</p>
<p><a href="{up}privacy.html">Privacy</a> · <a href="{up}support.html">Support</a> · © Ideal Intelligence</p></footer>
<script src="{up}{script}" defer></script>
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
    if lid == "l03":  # one contextual link to our sister puzzle site (2026-12-15)
        parts.append('<p>Want more of this trick? Puzzle Rung, our sister site, has a '
                     '<a href="https://puzzle-rung.onrender.com/guides/hidden-word-clues/">guide to hidden word clues</a> '
                     'with more examples to try.</p>')
    if lid == "l01":
        parts.append("<!--cheat-sheet-->")  # filled in below, once the free signpost words are known
    parts.append(app_card(campaign))
    if lid == "l01":
        parts.append("<h2>The kinds of clue</h2><p>Most clues use one of a handful of tricks. "
                     "Lessons 1 to 5 are free here and in the app; lessons 6 to 11 are in the app.</p>")
    parts.append(more_guides("learn/" + slug))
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
abbr_title = "Cryptic Crossword Abbreviations: The 80 You Will Meet Most"
abbr_desc = ("The abbreviations cryptic crossword setters use most, like right = R, church = CH and "
             "quiet = P, in a table you can search by word.")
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
<h2 id="signposts">Signpost words</h2>
<p>An abbreviation needs no signpost: <em>right</em> simply stands for R. The other tricks do. A signpost
(setters say <em>indicator</em>) names the trick: <em>badly</em> for an anagram, <em>some</em> for a hidden word.
The <a href="{{up}}learn/indicators/">cryptic crossword indicators</a> guide lists {FREE_IND} for each trick, with the
ones that point two ways.</p>
{more_guides("learn/abbreviations/")}
<p class="next"><a class="btn ghost" href="{{up}}learn/">Start the free lessons →</a></p>"""
built.append(page("learn/abbreviations/", abbr_title, abbr_desc, abbr_body, "abbreviations"))

# ---------------------------------------------------------------------------------------
# Free guide pages (2026-12-12): glossary, finding the definition, the 5x5 mini.
# Only free material: clues from lessons 1-5 (already on the lesson pages), signposts from
# the free 12 per trick, and counts from the pack. Paid tricks (lessons 6-11) get a plain
# definition and a letter-level illustration, never a lesson clue.
# ---------------------------------------------------------------------------------------
FREE_CLUES = set()
for _lid in PAGES:
    FREE_CLUES |= set(json.loads(lessons[_lid]["example_clue_ids"])) | set(json.loads(lessons[_lid]["practice_clue_ids"]))
FREE_SIGNS = {t: set(indicators(t)[0]) for t in TRICK_NAMES}
for _t in ["anagram", "hidden", "container", "reversal", "homophone", "initials", "finals", "behead", "curtail",
           "alternate_odd"]:
    FREE_SIGNS[_t] = FREE_SIGNS[_t] | {w.strip("*,.… ").lower() for span in re.findall(r"(?<!\*)\*([^*\n]+)\*(?!\*)", "".join(
        lessons[l]["body_md"] for l in PAGES)) for w in span.split(",")}


def sign(trick, *words):
    """Signpost words quoted in a guide must already be free (lesson 1-5 text or the free 12)."""
    for w in words:
        assert w in FREE_SIGNS[trick], (trick, w)
    return ", ".join(f"<em>{esc(w)}</em>" for w in words)


# The cheat sheet on the main guide (2026-12-26).
cheat_sheet.check({c.lower() for (c,) in con.execute("select clue from clues")},
                  {(w.lower(), x) for w, x in re.findall(r"<tr[^>]*><td>([^<]*)</td><td>([^<]*)</td>",
                                                         (ROOT / "learn/abbreviations/index.html").read_text(encoding="utf-8"))}, sign)
assert cheat_sheet.pdfs_are_current(), "run: python tools/cheat_sheet.py"
_guide = ROOT / "learn/index.html"
_g = _guide.read_text(encoding="utf-8")
assert _g.count("<!--cheat-sheet-->") == 1
_ld = {"@context": "https://schema.org", "@graph": [cheat_sheet.faq_ld()]}
_guide.write_text(_g.replace("<!--cheat-sheet-->", cheat_sheet.section().replace("{up}", "../"))
                  .replace("<!-- Google Analytics 4:", '<script type="application/ld+json">' + json.dumps(_ld, ensure_ascii=False)
                           + "</script>\n<!-- Google Analytics 4:", 1), encoding="utf-8")


def clue_row(cid):
    assert cid in FREE_CLUES, cid
    return con.execute("select * from clues where id=?", (cid,)).fetchone()


def quote(cid):
    r = clue_row(cid)
    return f'<em>{esc(r["clue"])} ({esc(r["enumeration"].strip("()"))})</em>'


def crumbs(path, name):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Cryptic Daily", "item": BASE},
        {"@type": "ListItem", "position": 2, "name": "Learn", "item": BASE + "learn/"},
        {"@type": "ListItem", "position": 3, "name": name, "item": BASE + path}]}


def article(path, title, desc, date="2026-12-12"):
    return {"@type": "Article", "headline": title, "description": desc, "url": BASE + path,
            "mainEntityOfPage": BASE + path, "inLanguage": "en-GB", "datePublished": date, "dateModified": date,
            "image": BASE + "icon.png",
            "author": {"@type": "Organization", "name": "Ideal Intelligence"},
            "publisher": {"@type": "Organization", "name": "Ideal Intelligence"}}


def strip_tags(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s))


# Letter-level illustrations used for paid tricks: checked here, not trusted.
assert "STOP"[::-1] == "POTS"
assert "BRIDGE"[1:] == "RIDGE" and "CARTS"[:-1] == "CART"
assert "BRAIN"[::2] == "BAN"
assert "".join(w[0] for w in "Snow Kept Indoors".split()) == "SKI"
WHITE = [(r, c) for r in range(5) for c in range(5) if not (r % 2 and c % 2)]
SHARED = [(r, c) for r, c in WHITE if r % 2 == 0 and c % 2 == 0]
assert len(WHITE) == 21 and len(SHARED) == 9

# -- Glossary --------------------------------------------------------------------------
G = []  # (term, anchor, html, link)
G.append(("&lit", "and-lit",
          "Short for <em>and literally so</em>. A clue where the whole clue is the definition and the whole "
          "clue is also the wordplay. Rare and much admired. Lesson 11 in the app covers it.", None))
G.append(("Abbreviation", "abbreviation",
          "A word the setter shrinks to a letter or two: <em>right</em> is R, <em>street</em> is ST, "
          "<em>nothing</em> is O. Setters treat them as a shared alphabet.", "learn/abbreviations/"))
G.append(("Alternate letters", "alternate-letters",
          f"Wordplay that keeps every other letter of a word or phrase. Signposts include "
          f"{sign('alternate_odd', 'alternately', 'by turns', 'at regular intervals')}. "
          "The odd letters of BRAIN give BAN.", None))
G.append(("Anagram", "anagram",
          f"The letters of the fodder rearranged to make the answer, flagged by a signpost such as "
          f"{sign('anagram', 'badly', 'wild', 'upset')}. Example: {quote('c000817')}: NEVER rearranged gives NERVE.",
          "learn/anagrams/"))
G.append(("Charade", "charade",
          f"An answer built from pieces placed one after another, like the parlour game. Example: "
          f"{quote('c000033')}: ST (street) + ART gives START.", "learn/charades/"))
G.append(("Checked letter", "checked-letter",
          "A square shared by an across answer and a down answer, so two clues confirm it. Also called a "
          "<em>crossing letter</em> or <em>crosser</em>. In a 5×5 mini, 9 of the 21 white squares are checked.",
          "learn/mini-cryptic-crossword/"))
G.append(("Clue", "clue",
          "In a cryptic crossword, a sentence that holds two routes to one answer: a definition and wordplay. "
          "The number in brackets after it is the enumeration.", "learn/"))
G.append(("Compiler", "compiler", "Another word for the setter.", None))
G.append(("Container", "container",
          f"Wordplay that puts one piece inside another, flagged by signposts such as "
          f"{sign('container', 'holding', 'around', 'inside')}. Also called an <em>insertion</em>. Example: "
          f"{quote('c001395')}: USER around H (hotel) gives USHER.", "learn/containers/"))
G.append(("Cryptic crossword", "cryptic-crossword",
          "A crossword whose clues each carry a plain definition plus a piece of wordplay that builds the "
          "same answer. Compare the <em>quick crossword</em>.", "learn/"))
G.append(("Cryptic definition", "cryptic-definition",
          "A clue that is one whole definition, phrased to send you the wrong way, with no separate "
          "wordplay. Often ends in a question mark.", None))
G.append(("Definition", "definition",
          f"The plain meaning of the answer. In a standard clue it sits at the very start or the very end. "
          f"Example: in {quote('c000107')} the definition is <em>ahead of time</em>.", "learn/find-the-definition/"))
G.append(("Deletion", "deletion",
          f"Wordplay that removes letters. <em>Beheading</em> drops the first letter (BRIDGE gives RIDGE; "
          f"signposts include {sign('behead', 'beheaded', 'first off')}). <em>Curtailing</em> drops the last "
          f"(CARTS gives CART; signposts include {sign('curtail', 'abridged', 'briefly')}). Lesson 7 in the app.",
          None))
G.append(("Double definition", "double-definition",
          "Two definitions of the same answer side by side, with no other wordplay. FAIR, for instance, can "
          "mean <em>just</em> and also <em>a funfair</em>. Lesson 8 in the app.", "learn/double-definitions/"))
G.append(("Enumeration", "enumeration",
          "The numbers in brackets after a clue: the length of the answer. (5) is one five-letter word, (3,4) "
          "is two words of three and four letters, and (5-3) is a hyphenated answer.", None))
G.append(("Fodder", "fodder",
          f"The letters a trick works on, printed in the clue itself. In {quote('c000817')} the anagram fodder "
          "is NEVER. A fair setter never asks you to rearrange a synonym.", "learn/anagrams/"))
G.append(("Grid", "grid",
          "The pattern of white and black squares the answers go into. A 5×5 cryptic mini has three answers "
          "across and three down.", "learn/mini-cryptic-crossword/"))
G.append(("Hidden word", "hidden-word",
          f"An answer printed inside the clue, often running across a break between words, flagged by signposts "
          f"such as {sign('hidden', 'some', 'held by', 'a bit of')}. Example: {quote('c001104')}: "
          "pARIS Early hides ARISE.", "learn/hidden-words/"))
G.append(("Homophone", "homophone",
          f"Wordplay based on sound: the answer sounds like another word. RAIN and REIGN, for instance. "
          f"Signposts include {sign('homophone', 'aloud', 'as heard', 'announced')}. Lesson 9 in the app.",
          "learn/homophones/"))
G.append(("Indicator", "indicator",
          "A word that names the trick: <em>badly</em> for an anagram, <em>some</em> for a hidden word, "
          "<em>holding</em> for a container. We call them <em>signposts</em>.", "learn/indicators/"))
G.append(("Initial letters", "initial-letters",
          f"Wordplay that takes the first letters of a run of words, flagged by "
          f"{sign('initials', 'at first', 'at the start', 'at the outset')}. The first letters of <em>Snow Kept "
          f"Indoors</em> give SKI. Last letters work the same way, with signposts like "
          f"{sign('finals', 'at last', 'at the end')}.", None))
G.append(("Light", "light",
          "An answer's place in the grid. Some solvers also use it for a single white square.", None))
G.append(("Linkword", "linkword",
          f"A small word that joins the definition to the wordplay, such as <em>gives</em>, <em>is</em> or "
          f"<em>for</em>. It belongs to neither half. In {quote('c000312')}, <em>gives</em> is the link.",
          "learn/find-the-definition/"))
G.append(("Misdirection", "misdirection",
          f"The setter's art of pointing you at the wrong meaning. In {quote('c001248')} you picture a bird, but "
          "<em>crow</em> means boast.", "learn/find-the-definition/"))
G.append(("Quick crossword", "quick-crossword",
          "A crossword with plain definitions and no wordplay. Also called a <em>concise</em> or "
          "<em>straight</em> crossword.", None))
G.append(("Reversal", "reversal",
          f"Wordplay that reads a word backwards: STOP gives POTS. Signposts include "
          f"{sign('reversal', 'back', 'backwards', 'brought back')}. Lesson 6 in the app.", None))
G.append(("Setter", "setter",
          "The person who writes the puzzle. Many British papers print the setter's pseudonym.", None))
G.append(("Signpost", "signpost", "Our plain-English word for an indicator.", "learn/indicators/"))
G.append(("Surface", "surface",
          "The ordinary meaning of a clue read as a normal sentence. A good surface reads smoothly and "
          "hides the wordplay. Lesson 10 in the app is about reading past it.", None))
G.append(("Unchecked letter", "unchecked-letter",
          "A square that belongs to only one answer, so only one clue tells you what goes there. Solvers "
          "call it an <em>unch</em>. In a 5×5 mini, 12 of the 21 white squares are unchecked.",
          "learn/mini-cryptic-crossword/"))
G.append(("Wordplay", "wordplay",
          "The half of a clue that builds the answer letter by letter: an anagram, a hidden word, a charade, "
          "a container and so on.", "learn/"))
assert len({a for _, a, _, _ in G}) == len(G)

gl_path = "learn/glossary/"
gl_title = "Cryptic Crossword Glossary: Terms Every Solver Uses"
gl_desc = ("Cryptic crossword terms in plain English: definition, wordplay, indicator, fodder, enumeration, "
           "&lit, unch and more, with checked example clues.")
dl = "".join(
    f'<dt id="{a}">{esc(t)}</dt><dd>{h}'
    + (f' <a href="{{up}}{link}">More</a>' if link else "") + "</dd>" for t, a, h, link in G)
jump = " · ".join(f'<a href="#{a}">{esc(t)}</a>' for t, a, _, _ in G)
gl_body = f"""<p class="kicker">Reference · free</p>
<h1>{esc(gl_title)}</h1>
<p class="lead">Setters and solvers have their own words for the parts of a clue. Here are {len(G)} of them in
plain English, each with an example where one helps. Every example clue is checked letter by letter.</p>
<p class="small jump">{jump}</p>
<dl class="gloss">{dl}</dl>
{app_card("glossary")}
{more_guides(gl_path)}
<p class="next"><a class="btn ghost" href="{{up}}learn/">Start the free lessons →</a></p>"""
gl_ld = {"@context": "https://schema.org", "@graph": [
    {"@type": "DefinedTermSet", "@id": BASE + gl_path + "#terms", "name": gl_title, "description": gl_desc,
     "url": BASE + gl_path, "inLanguage": "en-GB",
     "hasDefinedTerm": [{"@type": "DefinedTerm", "@id": BASE + gl_path + "#" + a, "name": strip_tags(t),
                         "description": strip_tags(h), "url": BASE + gl_path + "#" + a,
                         "inDefinedTermSet": BASE + gl_path + "#terms"} for t, a, h, _ in G]},
    crumbs(gl_path, "Glossary")]}
built.append(page(gl_path, gl_title, gl_desc, gl_body, "glossary", gl_ld))

# -- Finding the definition ---------------------------------------------------------------
pos = dict(con.execute("select definition_position, count(*) from clues group by definition_position").fetchall())
n_clues = sum(pos.values())
assert set(pos) == {"start", "end"}
pct_start = round(100 * pos["start"] / n_clues)
DRILL = [("c000107", "Relay"), ("c000083", "mango"), ("c000095", "Our GP"), ("c001089", "ocean"),
         ("c000021", "Some disco"), ("c001104", "early"), ("c000927", "Poke"), ("c000033", "art"),
         ("c000132", "Barium"), ("c001248", "craft"), ("c000324", "Nine"), ("c001395", "hotel")]


def drill(cid, decoy):
    r = clue_row(cid)
    clue, d, where = r["clue"], r["definition_text"], r["definition_position"]
    if where == "start":
        assert clue.startswith(d) and clue.rstrip("?!. ").endswith(decoy), cid
        marked, opts = f'<span class="d">{esc(d)}</span>{esc(clue[len(d):])}', [("start", d), ("end", decoy)]
    else:
        assert clue.endswith(d) and clue.startswith(decoy), cid
        marked, opts = f'{esc(clue[:-len(d)])}<span class="d">{esc(d)}</span>', [("start", decoy), ("end", d)]
    steps = "".join(f"<li>{esc(s)}</li>" for s in json.loads(r["explanation_json"]))
    btns = "".join(f'<button type="button" data-p="{p}">“{esc(t)}”</button>' for p, t in opts)
    return (f'<figure class="clue pick" data-d="{where}"><p class="ct">{marked} '
            f'<span class="en">{esc(r["enumeration"])}</span></p>'
            f'<p class="small">Which end is the definition?</p><div class="row opts">{btns}</div>'
            f'<p class="msg" aria-live="polite"></p><div class="reveal" hidden><p class="ans">{esc(r["answer"])}</p>'
            f'<ol class="steps">{steps}</ol></div></figure>')


assert sum(clue_row(c)["definition_position"] == "start" for c, _ in DRILL) == 6
fd_path = "learn/find-the-definition/"
fd_title = "How to Find the Definition in a Cryptic Clue"
fd_desc = ("Every cryptic clue hides a plain definition at its start or end. Six checks to find it fast, "
           "then a 12-clue drill to test yourself.")
fd_body = f"""<p class="kicker">Guide · free</p>
<h1>{esc(fd_title)}</h1>
<p class="lead">Every standard cryptic clue holds a plain definition of the answer, at the very start or the very
end. Find it first and the wordplay has only one job left: to confirm it.</p>
<h2>The rule: start or end, never the middle</h2>
<p>A clue is two halves side by side: the definition and the wordplay. So the definition touches one edge of the clue.
In our {n_clues:,} checked clues it sits at the start {pos["start"]:,} times ({pct_start}%) and at the end
{pos["end"]:,} times ({100 - pct_start}%), so neither end is a safe bet: test both.</p>
<p>Three kinds of clue bend the rule. A <a href="{{up}}learn/double-definitions/">double definition</a> has a
definition at each end. In an <a href="{{up}}learn/glossary/#and-lit">&amp;lit</a> and a
<a href="{{up}}learn/glossary/#cryptic-definition">cryptic definition</a>, the whole clue is the definition.</p>
<h2>Six checks that find it</h2>
<ol class="body">
<li><strong>Cover each end.</strong> Try the first word, then the first two or three; do the same from the end.
One of those runs is a plain way of saying the answer.</li>
<li><strong>Match the form.</strong> A verb defines a verb, a plural defines a plural. In {quote("c001395")}, the
definition is <em>Guide</em> as a verb, so the answer is USHER, to usher.</li>
<li><strong>Allow a phrase.</strong> The definition is often more than one word: <em>in what place</em> is WHERE,
<em>three score</em> is SIXTY, <em>ahead of time</em> is EARLY.</li>
<li><strong>Read past the picture.</strong> The surface wants one meaning; the definition uses another. In
{quote("c001248")}, <em>crow</em> means boast. In {quote("c001089")}, <em>paddle</em> means to travel by canoe.</li>
<li><strong>Drop the linkword.</strong> Small words like <em>gives</em>, <em>is</em> and <em>for</em> join the halves
and belong to neither: {quote("c000312")} is SCARE, and <em>gives</em> is only the glue.</li>
<li><strong>Count the letters.</strong> Your candidate must fit the <a href="{{up}}learn/glossary/#enumeration">enumeration</a>
and any letters already in the grid.</li>
</ol>
<h2>Spot the definition: 12 clues</h2>
<p class="small">Pick the end you think is the definition. Six are at the start and six at the end.
<span id="score" aria-live="polite"></span></p>
{"".join(drill(c, d) for c, d in DRILL)}
<p>Once the definition is clear, the rest of the clue is the wordplay. The free lessons show the four tricks you will
meet most: <a href="{{up}}learn/anagrams/">anagrams</a>, <a href="{{up}}learn/hidden-words/">hidden words</a>,
<a href="{{up}}learn/charades/">charades</a> and <a href="{{up}}learn/containers/">containers</a>.</p>
{app_card("find-the-definition")}
{more_guides(fd_path)}"""
fd_ld = {"@context": "https://schema.org", "@graph": [article(fd_path, fd_title, fd_desc),
                                                     crumbs(fd_path, "Find the definition")]}
built.append(page(fd_path, fd_title, fd_desc, fd_body, "find-the-definition", fd_ld))

# -- The 5x5 mini --------------------------------------------------------------------------
patterns = {p for (p,) in con.execute("select pattern from puzzles")}
assert patterns == {".....\n.#.#.\n.....\n.#.#.\n....."}, patterns
n_puz = con.execute("select count(*) from puzzles").fetchone()[0]
assert con.execute("select count(*) from entries").fetchone()[0] == 6 * n_puz
lens = {len(re.sub(r"[^A-Z]", "", a.upper())) for (a,) in con.execute(
    "select c.answer from entries e join clues c on c.id = e.clue_id")}
assert lens == {5}, lens
mix = con.execute("select c.primary_type, count(*) from entries e join clues c on c.id = e.clue_id "
                  "group by 1 order by 2 desc").fetchall()
n_ent = sum(n for _, n in mix)
FREE_TYPES = {"Anagram", "Hidden word", "Charade", "Container"}
free_share = round(100 * sum(n for t, n in mix if t in FREE_TYPES) / n_ent)
WHERE = {"Anagram": "learn/anagrams/", "Hidden word": "learn/hidden-words/", "Charade": "learn/charades/",
         "Container": "learn/containers/"}
mix_rows = "".join(
    f'<tr><td>{(f"<a href=\"{{up}}{WHERE[t]}\">{esc(t)}</a>" if t in WHERE else esc(t))}</td>'
    f'<td>{n:,}</td><td>{max(round(100 * n / n_ent), 1) if n * 100 >= n_ent else "&lt;1"}%</td></tr>' for t, n in mix)
nums = {(0, 0): 1, (0, 2): 2, (0, 4): 3, (2, 0): 4, (4, 0): 5}
cells = ""
for r in range(5):
    for c in range(5):
        if (r, c) not in WHITE:
            cells += '<span class="b"></span>'
        else:
            cls = ' class="x"' if (r, c) in SHARED else ""
            n = f"<i>{nums[(r, c)]}</i>" if (r, c) in nums else ""
            cells += f"<span{cls}>{n}</span>"
mc_path = "learn/mini-cryptic-crossword/"
mc_title = "Mini Cryptic Crossword: How to Solve a 5×5 Cryptic"
mc_desc = ("How a 5×5 mini cryptic crossword works: the grid, the clue types to expect and a solving order "
           "that uses every crossing letter.")
mc_body = f"""<p class="kicker">Guide · free</p>
<h1>{esc(mc_title)}</h1>
<p class="lead">A mini cryptic is a real cryptic crossword shrunk to a 5×5 grid: six clues, each with a definition
and wordplay. Here is how the grid works and the order that makes it fall quickly.</p>
<h2>The grid</h2>
<div class="mini" role="img" aria-label="A 5 by 5 grid with black squares at row 2 column 2, row 2 column 4, row 4 column 2 and row 4 column 4. Shaded squares are shared by an across and a down answer.">{cells}</div>
<p>Every Cryptic Daily mini uses this shape: three answers across (rows 1, 3 and 5) and three down (columns 1, 3 and
5), each five letters long, around four black squares. That makes 21 white squares. The 9 shaded ones are
<a href="{{up}}learn/glossary/#checked-letter">checked</a>: an across and a down answer share them, so two clues
confirm each one. The other 12 belong to one answer only.</p>
<h2>The clues you will meet</h2>
<p>Across the {n_puz} minis in the app ({n_ent:,} clues), the mix of tricks looks like this:</p>
<div class="tablewrap"><table class="mix"><thead><tr><th>Clue type</th><th>Clues</th><th>Share</th></tr></thead>
<tbody>{mix_rows}</tbody></table></div>
<p>The four tricks in the free lessons (anagrams, hidden words, charades and containers) cover about
{free_share}% of them. That is why the lessons start there.</p>
<h2>A solving order that works</h2>
<ol class="body">
<li><strong>Look for the gifts first.</strong> Hidden words and anagrams print their letters in the clue. Count five
letters next to a signpost like <em>some</em> or <em>badly</em> and you may have the answer outright.</li>
<li><strong>Find each definition.</strong> It sits at the <a href="{{up}}learn/find-the-definition/">start or the end</a>
of the clue. Even when the wordplay resists, the definition narrows the answer to a handful of words.</li>
<li><strong>Fill the acrosses.</strong> The across answers in rows 1, 3 and 5 give you the 1st, 3rd and 5th letters of
every down answer. With all three acrosses in, each down reads like <span class="mono">B?A?E</span>.</li>
<li><strong>Use the pattern.</strong> Three letters out of five is often enough to guess a word. Then check it the
proper way: the definition and the wordplay must both agree.</li>
<li><strong>Work back across.</strong> Downs fill the same squares, so a solved down confirms three across letters
in turn. A wrong across shows up fast because a down stops making sense.</li>
</ol>
<p>Want to try one now? <a href="{{up}}learn/easy-cryptic-crosswords/">Six easy 5×5 cryptic crosswords</a> are free to play here or print, with every answer explained. You can also play the <a href="{{up}}daily/">cryptic clue of the day</a>, or start the
<a href="{{up}}learn/">free beginner's lessons</a>, each with practice clues and step-by-step hints.</p>
{app_card("mini-cryptic-crossword")}
{more_guides(mc_path)}"""
mc_ld = {"@context": "https://schema.org", "@graph": [article(mc_path, mc_title, mc_desc),
                                                     crumbs(mc_path, "Mini cryptic crossword")]}
built.append(page(mc_path, mc_title, mc_desc, mc_body, "mini-cryptic-crossword", mc_ld))

# ---------------------------------------------------------------------------------------
# Free guide pages (2026-12-13): indicators, how to solve anagrams. Same free-only rules:
# signposts from the free 12 per trick (or lesson 1-5 text), clues from lessons 1-5,
# letter-level illustrations for paid tricks (checked here), counts from the pack.
# ---------------------------------------------------------------------------------------
TODAY = "2026-12-13"


def wp_parts(o):
    """Every wordplay piece that carries a transform, however deep."""
    if isinstance(o, dict):
        if "transform" in o:
            yield o
        for v in o.values():
            yield from wp_parts(v)
    elif isinstance(o, list):
        for v in o:
            yield from wp_parts(v)


def signpost_of(cid):
    """(trick, signpost) of a free clue, read from its own wordplay."""
    w = json.loads(clue_row(cid)["wordplay_json"])
    if w["op"] == "container":
        return "container", w["container_indicator"]
    ps = [p for p in w["parts"] if p.get("indicator")]
    assert len(ps) == 1, cid
    return ps[0]["transform"], ps[0]["indicator"]


def mark_sign(cid, s):
    clue = clue_row(cid)["clue"]
    m = re.search(r"(?<![A-Za-z])" + re.escape(s) + r"(?![A-Za-z])", clue)
    assert m, (cid, s)
    return esc(clue[:m.start()]) + f'<mark class="s">{esc(m.group(0))}</mark>' + esc(clue[m.end():])


def steps_of(cid):
    return "".join(f"<li>{esc(s)}</li>" for s in json.loads(clue_row(cid)["explanation_json"]))


# -- Indicators ----------------------------------------------------------------------------
# Letter-level illustrations: checked here, not trusted.
assert sorted("NEVER") == sorted("NERVE") and "ARISE" in "PARISEARLY" and "US" + "H" + "ER" == "USHER"
assert "".join(w[-1] for w in "used two bag".split()).upper() == "DOG" and "BEATS"[1:-1] == "EAT"
assert indicators("alternate_odd") == indicators("alternate_even")  # same list: shown once
TRICKS = [  # key, name, what it does, example, free lesson page
    ("anagram", "Anagram", "Rearrange the letters printed in the clue.", "NEVER becomes NERVE", "learn/anagrams/"),
    ("hidden", "Hidden word", "The answer is printed inside the clue, often across a word break.",
     "pARIS Early hides ARISE", "learn/hidden-words/"),
    ("container", "Container", "Put one piece inside another.", "USER around H gives USHER", "learn/containers/"),
    ("reversal", "Reversal", "Read a word backwards.", "STOP gives POTS", None),
    ("homophone", "Homophone", "The answer sounds like another word.", "RAIN sounds like REIGN", "learn/homophones/"),
    ("initials", "First letters", "Take the first letter of each word.",
     "the first letters of Snow Kept Indoors give SKI", None),
    ("finals", "Last letters", "Take the last letter of each word.", "the last letters of useD twO baG give DOG", None),
    ("middle", "Middle letters", "Keep the middle and drop the ends.", "the middle of BEATS is EAT", None),
    ("behead", "Remove the first letter", "Drop the first letter of a word.", "BRIDGE gives RIDGE", None),
    ("curtail", "Remove the last letter", "Drop the last letter of a word.", "CARTS gives CART", None),
    ("alternate_odd", "Alternate letters", "Keep every other letter. Words like <em>odd</em> and <em>even</em> "
     "say which set.", "the odd letters of BRAIN give BAN", None),
]
# 'almost' is filed under behead in the pack, but it shortens the end of a word: show it only under curtail.
SHOW_SKIP = {"behead": {"almost"}}
trick_rows, trick_blocks = [], []
for key, name, does, ex, lesson in TRICKS:
    words, total = indicators(key)
    words = [w for w in words if w not in SHOW_SKIP.get(key, set())]
    more = (f' <a href="{{up}}{lesson}">Free {"guide" if lesson == "learn/homophones/" else "lesson"}</a>' if lesson
            else ' <span class="small">Lesson in the app.</span>')
    trick_rows.append(f'<tr><td><a href="#{key}">{esc(name)}</a></td><td>{does}</td></tr>')
    trick_blocks.append(
        f'<h3 id="{key}">{esc(name)}</h3><p>{does} Example: {esc(ex)}.{more}</p>'
        f'<p class="chips">' + "".join(f"<span>{esc(w)}</span>" for w in words) + "</p>"
        f'<p class="small">{len(words)} of {total:,} in the app\'s list.</p>')

TWO_WAY = [
    ("about", "Anagram, container or reversal",
     f"Listed for all three ({sign('anagram', 'about')}, {sign('container', 'about')}, {sign('reversal', 'about')}). "
     f"In {quote('c000478')} it is a container: TE (note) goes about HER to give THERE.",
     "Do the letters next to it rearrange into the answer? Anagram. Does a piece go round another? Container. "
     "Does a word read backwards? Reversal."),
    ("in", "Hidden word or container",
     f"In {quote('c000303')} it hides FORUM inside <em>demand for umbrellas</em>. In {quote('c000312')}, "
     "<em>parked in</em> puts CAR inside SE.",
     "Read straight through the words after it. If the answer is printed there, it is a hidden word."),
    ("around", "Container or reversal",
     f"Listed for both ({sign('container', 'around')}, {sign('reversal', 'around')}). In {quote('c001395')} it is a "
     "container: USER around H gives USHER.",
     "Does one piece fit round another to make the answer? Container. Does one word, turned round, make it? Reversal."),
    ("amid", "Hidden word or container",
     f"Listed for both ({sign('hidden', 'amid')}, {sign('container', 'amid')}).",
     "Check the printed letters for a hidden answer first. It is the quicker test."),
]
two_rows = "".join(f"<tr><td><b>{esc(w)}</b></td><td>{esc(t)}</td><td>{test}</td></tr>" for w, t, _, test in TWO_WAY)
two_notes = "".join(f"<li><b>{esc(w)}</b>: {note}</li>" for w, _, note, _ in TWO_WAY)

SORT = ["c000478", "c000107", "c001104", "c001395", "c000083", "c000021", "c000312", "c000095", "c000101",
        "c001248", "c000479", "c000219"]
SORT_NAMES = [("anagram", "Anagram"), ("hidden", "Hidden word"), ("container", "Container")]
assert collections.Counter(signpost_of(c)[0] for c in SORT) == {"anagram": 4, "hidden": 4, "container": 4}


def sort_fig(cid):
    t, s = signpost_of(cid)
    r = clue_row(cid)
    btns = "".join(f'<button type="button" data-k="{k}">{n}</button>' for k, n in SORT_NAMES)
    return (f'<figure class="clue sort" data-k="{t}"><p class="ct">{mark_sign(cid, s)} '
            f'<span class="en">{esc(r["enumeration"])}</span></p>'
            f'<p class="small">Which trick does the marked signpost name?</p><div class="row opts">{btns}</div>'
            f'<p class="msg" aria-live="polite"></p><div class="reveal" hidden><p class="ans">{esc(r["answer"])}</p>'
            f'<ol class="steps">{steps_of(cid)}</ol></div></figure>')


ex_t, ex_s = signpost_of("c000817")
assert (ex_t, ex_s) == ("anagram", "wavered")
in_path = "learn/indicators/"
in_title = "Cryptic Crossword Indicators: Signpost Words by Trick"
in_desc = ("What cryptic crossword indicators are, signpost words for 11 tricks, the ones that point two ways, "
           "and a 12-clue drill to name the trick.")
in_body = f"""<p class="kicker">Reference · free</p>
<h1>{esc(in_title)}</h1>
<p class="lead">An indicator is the word in a clue that tells you which trick to use. We call it a
<em>signpost</em>. Learn to spot it and you know what to do with the letters next to it.</p>
<h2>How to spot the signpost</h2>
<p>A clue has a definition at one end and wordplay in the rest. The signpost is part of the wordplay, and it sits right
next to the letters it works on (the <a href="{{up}}learn/glossary/#fodder">fodder</a>). Take {quote("c000817")}:</p>
<ul class="body">
<li><span class="d">Courage</span> is the <a href="{{up}}learn/find-the-definition/">definition</a>, at the start.</li>
<li><mark class="s">wavered</mark> is the signpost. Something that wavers moves about, so the letters will move.</li>
<li><em>never</em> is the fodder. NEVER rearranged gives NERVE, which means courage.</li>
</ul>
<p>Signposts are ordinary words used in a special sense. Anagram signposts suggest change or damage, hidden-word
signposts suggest a part of something, container signposts suggest holding or going inside.</p>
<h2>The tricks at a glance</h2>
<div class="tablewrap"><table class="two"><thead><tr><th>Trick</th><th>What the signpost asks</th></tr></thead>
<tbody>{"".join(trick_rows)}</tbody></table></div>
<p>A <a href="{{up}}learn/charades/">charade</a> usually has no signpost: its pieces simply sit side by side, and a
<a href="{{up}}learn/double-definitions/">double definition</a> has none at all.
<a href="{{up}}learn/abbreviations/">Abbreviations</a> need none either.</p>
<h2>Signpost words for each trick</h2>
<p>The app's list has hundreds of signposts. Here are the first {FREE_IND} for each trick.</p>
{"".join(trick_blocks)}
<h2 id="two-way">Signposts that point two ways</h2>
<p>A few common words signal more than one trick. Check the letters around them to see which.</p>
<div class="tablewrap"><table class="two"><thead><tr><th>Word</th><th>Can signal</th><th>How to tell</th></tr></thead>
<tbody>{two_rows}</tbody></table></div>
<ul class="body">{two_notes}</ul>
<h2 id="drill">Name the trick: 12 clues</h2>
<p class="small">Each signpost is marked. Pick the trick it names. Four are anagrams, four hidden words and four
containers. <span id="sort-score" aria-live="polite"></span></p>
{"".join(sort_fig(c) for c in SORT)}
<p>Want to go deeper on one trick? The free lessons cover <a href="{{up}}learn/anagrams/">anagrams</a>,
<a href="{{up}}learn/hidden-words/">hidden words</a> and <a href="{{up}}learn/containers/">containers</a>, each with
practice clues and step-by-step hints. For anagrams, see also
<a href="{{up}}learn/how-to-solve-anagrams/">how to solve anagrams</a>.</p>
{app_card("indicators")}
{more_guides(in_path)}"""
in_ld = {"@context": "https://schema.org", "@graph": [article(in_path, in_title, in_desc, TODAY),
                                                     crumbs(in_path, "Indicators")]}
built.append(page(in_path, in_title, in_desc, in_body, "indicators", in_ld))

# -- How to solve anagrams --------------------------------------------------------------------
ana_n = ana_full = ana_multi = ana_after = ana_placed = 0
for clue, ans, w in con.execute("select clue, answer, wordplay_json from clues"):
    A = re.sub(r"[^A-Z]", "", ans.upper())
    for p in wp_parts(json.loads(w)):
        if p.get("transform") != "anagram":
            continue
        ana_n += 1
        f, i = p["from"], p.get("indicator", "")
        ana_full += len(re.sub(r"[^A-Za-z]", "", f)) == len(A)
        ana_multi += " " in f.strip()
        ci, cf = clue.lower().find(i.lower()) if i else -1, clue.lower().find(f.lower())
        if ci >= 0 and cf >= 0:
            ana_placed += 1
            ana_after += ci > cf
pct = lambda a, b: round(100 * a / b)
VOWELS = set("AEIOU")
WORKED = ["c000095", "c000129", "c000107", "c000083", "c000479", "c000817"]


def ana_row(cid):
    r = clue_row(cid)
    (p,) = [p for p in wp_parts(json.loads(r["wordplay_json"])) if p.get("transform") == "anagram"]
    letters = re.sub(r"[^A-Z]", "", p["from"].upper())
    answer = re.sub(r"[^A-Z]", "", r["answer"].upper())
    assert sorted(letters) == sorted(answer), cid  # every letter used once
    cons = "".join(ch for ch in letters if ch not in VOWELS)
    vows = "".join(ch for ch in letters if ch in VOWELS)
    return (f'<tr><td>{esc(p["from"])}</td><td class="m">{cons} + {vows}</td>'
            f'<td class="m">{"".join(sorted(letters))}</td><td>{esc(r["answer"])}</td></tr>')


PRACTICE = ["c001444", "c001469", "c001089", "c001429"]
assert all(signpost_of(c)[0] == "anagram" for c in WORKED + PRACTICE)
an_path = "learn/how-to-solve-anagrams/"
an_title = "How to Solve Anagrams in Cryptic Crosswords"
an_desc = ("Six steps to crack anagram clues: find the signpost, count the fodder, split vowels from consonants "
           "and check every letter. Worked examples and practice.")
an_body = f"""<p class="kicker">Guide · free</p>
<h1>{esc(an_title)}</h1>
<p class="lead">An anagram clue prints every letter you need. The work is finding those letters and putting them in
order. Here is a method that works, tried on real clues.</p>
<h2>What our clues show</h2>
<p>Our {n_clues:,} checked clues hold {ana_n} anagrams. Three patterns stand out:</p>
<ul class="body">
<li><strong>Most are the whole answer.</strong> In {ana_full} of {ana_n} ({pct(ana_full, ana_n)}%) the fodder has
exactly as many letters as the answer. In the rest, the anagram builds one piece and another trick adds the rest.</li>
<li><strong>The signpost usually comes after the fodder.</strong> It does in {ana_after} of {ana_placed}
({pct(ana_after, ana_placed)}%), as in <em>Our GP <mark class="s">reorganised</mark></em>.</li>
<li><strong>The fodder often spans words.</strong> {ana_multi} of {ana_n} ({pct(ana_multi, ana_n)}%) run across two or
more words, like <em>Our GP</em> or <em>PE ice</em>. Spaces and punctuation don't count.</li>
</ul>
<h2>Six steps</h2>
<ol class="body">
<li><strong>Spot the signpost.</strong> Anagram signposts suggest change, damage or movement: {sign("anagram", "badly", "wild", "upset")}.
The <a href="{{up}}learn/indicators/#anagram">indicators guide</a> lists more.</li>
<li><strong>Find the fodder beside it.</strong> Look at the words next to the signpost, usually just before it.
The fodder is printed in the clue: a fair setter never asks you to rearrange a synonym.</li>
<li><strong>Count the letters.</strong> They must match the number in brackets. <em>Our GP</em> is O, U, R, G, P:
five letters for a (5).</li>
<li><strong>Find the definition.</strong> It sits at the <a href="{{up}}learn/find-the-definition/">start or end</a>
of the clue and tells you what kind of word to build.</li>
<li><strong>Split consonants from vowels.</strong> RGP + OU is easier to read than OURGP. Try the vowels between the
consonants, or a common pair like GR or PR at the start. Or shuffle the letters below until a word appears.</li>
<li><strong>Tick off every letter.</strong> Sort the letters of the fodder and of your answer. If both read the same,
every letter is used once.</li>
</ol>
<h2>Six worked anagrams</h2>
<p class="small">The fodder split into consonants and vowels, then sorted. The sorted letters of the answer are the same.</p>
<div class="tablewrap"><table class="ana"><thead><tr><th>Fodder</th><th>Split</th><th>Sorted</th><th>Answer</th></tr></thead>
<tbody>{"".join(ana_row(c) for c in WORKED)}</tbody></table></div>
<p>Here is the first one, start to finish:</p>
{clue_html("c000095", False)}
<h2>Shuffle the letters</h2>
<p>Seeing the letters in a new order often shows the word. Type the fodder and shuffle as often as you like.</p>
<div class="shuf"><label for="sh">Fodder letters</label><div class="row"><input id="sh" autocomplete="off"
autocapitalize="characters" spellcheck="false" maxlength="15" placeholder="e.g. PLUMS">
<button type="button" id="sh-go">Shuffle</button></div><p id="sh-out" class="tiles" aria-live="polite"></p></div>
<h2>Now you try</h2>
<p class="small">Four anagram clues. Type your answer, or take one hint at a time.</p>
{"".join(clue_html(c, True) for c in PRACTICE)}
<p>More anagram clues, with the signpost words to learn, are in the free <a href="{{up}}learn/anagrams/">anagram
lesson</a>. Then try a mix of tricks in the <a href="{{up}}learn/indicators/#drill">indicators drill</a>.</p>
{app_card("how-to-solve-anagrams")}
{more_guides(an_path)}"""
an_ld = {"@context": "https://schema.org", "@graph": [article(an_path, an_title, an_desc, TODAY),
                                                     crumbs(an_path, "How to solve anagrams")]}
built.append(page(an_path, an_title, an_desc, an_body, "how-to-solve-anagrams", an_ld))

# ---------------------------------------------------------------------------------------
# Free guide pages (2026-12-15): double definitions, homophones. These tricks are lessons 8 and 9
# in the app (Pro), so no app clue, hint or lesson text appears here: every example clue below is
# written for the web and checked here (letters, enumeration, no clash with the app's own clues of
# that trick). Homophone signposts come from the free 12 only. Numbers are counts from the pack.
# ---------------------------------------------------------------------------------------
TODAY = "2026-12-15"
PACK_CLUES = {c.lower() for (c,) in con.execute("select clue from clues")}


def own_clue(key, parts, enum, answer, steps, surface, practice, trick):
    """An original web-only clue. parts: [(text, is_definition)]."""
    clue = "".join(t for t, _ in parts)
    letters = re.sub(r"[^A-Z]", "", answer.upper())
    assert [int(n) for n in re.findall(r"\d+", enum)] == [len(w) for w in re.split(r"[ -]", answer.upper())], key
    assert clue.lower() not in PACK_CLUES, key
    assert not con.execute("select count(*) from clues where upper(answer)=? and primary_type=?",
                           (answer.upper(), trick)).fetchone()[0], key  # never the app's own answers for the trick
    marked = "".join(f'<span class="d">{esc(t)}</span>' if d else esc(t) for t, d in parts)
    li = "".join(f"<li>{s}</li>" for s in steps)
    if not practice:
        return (f'<figure class="clue worked show-def"><p class="ct">{marked} <span class="en">{esc(enum)}</span></p>'
                f'<p class="ans">{esc(answer)}</p><ol class="steps">{li}</ol>'
                f'<figcaption>The surface: {esc(surface)}</figcaption></figure>')
    return (f'<figure class="clue try" data-a="{letters}"><p class="ct">{marked} <span class="en">{esc(enum)}</span></p>'
            f'<form class="row"><label class="sr" for="a-{key}">Your answer</label>'
            f'<input id="a-{key}" autocomplete="off" autocapitalize="characters" spellcheck="false" '
            f'maxlength="{len(answer) + 4}" placeholder="{"_ " * len(letters)}">'
            f'<button>Check</button></form><p class="msg" aria-live="polite"></p>'
            f'<div class="row hints"><button type="button" data-h="def">Show the definition</button>'
            f'<button type="button" data-h="step">Next hint</button>'
            f'<button type="button" data-h="all">Show the answer</button></div>'
            f'<p class="ans" hidden>{esc(answer)}</p><ol class="steps" data-n="0">{li}</ol></figure>')


# -- Double definitions -------------------------------------------------------------------------
DD = "Double definition"
dd_rows = [r[0] for r in con.execute("select clue from clues where primary_type=?", (DD,))]
dd_n = len(dd_rows)
dd_two = sum(len(c.split()) == 2 for c in dd_rows)
dd_short = sum(len(c.split()) <= 3 for c in dd_rows)
all_short = sum(len(c.split()) <= 3 for c in PACK_CLUES)
dd_words = sum(len(c.split()) for c in dd_rows) / dd_n
all_words = sum(len(c.split()) for (c,) in con.execute("select clue from clues")) / n_clues
dd_ent = dict(mix)[DD]
DD_WORKED = [
    own_clue("dd1", [("Train", True), (" ", False), ("carriage", True)], "(5)", "COACH",
             ["Two words, no signpost: test it as a double definition.",
              "<em>Train</em> as a verb: to coach a team.",
              "<em>Carriage</em> as a noun: a railway coach.",
              "One word fits both: COACH."],
             "a railway carriage. The verb hides behind the noun.", False, DD),
    own_clue("dd2", [("Dog's call", True), (", ", False), ("tree's coat", True)], "(4)", "BARK",
             ["Two halves, split by the comma.", "A dog's call is a BARK.", "A tree's coat is its BARK.",
              "Same word, two unrelated senses: BARK."],
             "a little scene of a dog and a tree. No letters move at all.", False, DD),
]
DD_PRACTICE = [
    own_clue("dd3", [("Leap", True), (" ", False), ("season", True)], "(6)", "SPRING",
             ["Two words, no signpost.", "<em>Leap</em> is a verb: think of a word meaning jump.",
              "<em>Season</em>: one of four.", "SPRING is to leap, and the season after winter."],
             "leap year.", True, DD),
    own_clue("dd4", [("Conceal", True), (" ", False), ("skin", True)], "(4)", "HIDE",
             ["Each word is a definition.", "<em>Conceal</em> is a verb.", "<em>Skin</em> can mean an animal's pelt.",
              "HIDE: to conceal, and an animal's skin."],
             "hiding your skin.", True, DD),
    own_clue("dd5", [("Gentle", True), (" ", False), ("sort", True)], "(4)", "KIND",
             ["Both words define the answer.", "<em>Gentle</em> is an adjective.",
              "<em>Sort</em> is a noun here: a type.", "KIND: gentle, and a sort or type."],
             "a gentle sort of person.", True, DD),
    own_clue("dd6", [("Solid", True), (" ", False), ("company", True)], "(4)", "FIRM",
             ["Two words, two definitions.", "<em>Solid</em>: steady, not soft.", "<em>Company</em>: a business.",
              "FIRM: solid, and a company."],
             "a well-run, solid business.", True, DD),
]
SENSES = [("COACH", "train (verb)", "carriage (noun)"), ("BARK", "a dog's call", "a tree's coat"),
          ("SPRING", "leap (verb)", "a season (noun)"), ("HIDE", "conceal (verb)", "skin (noun)"),
          ("KIND", "gentle (adjective)", "sort (noun)"), ("FIRM", "solid (adjective)", "company (noun)")]
sense_rows = "".join(f"<tr><td><b>{a}</b></td><td>{esc(s1)}</td><td>{esc(s2)}</td></tr>" for a, s1, s2 in SENSES)
dd_path = "learn/double-definitions/"
dd_title = "Double Definition Clues in Cryptic Crosswords"
dd_desc = ("How double definition clues work, why they are the shortest clues, four ways to spot one, "
           "worked examples and practice clues with hints.")
dd_body = f"""<p class="kicker">Guide · free</p>
<h1>{esc(dd_title)}</h1>
<p class="lead">A double definition clue puts two definitions of the answer side by side. There is no signpost and
no letter play: one word has to fit both meanings.</p>
<h2>How it works</h2>
<p>Most clues are a <a href="{{up}}learn/find-the-definition/">definition at one end</a> plus wordplay. A double
definition swaps the wordplay for a second definition. Take <em>Train carriage (5)</em>. <em>Train</em> means to coach;
a <em>carriage</em> is a coach. The answer is COACH, and both halves point to it.</p>
<p>The trick is in the reading. The surface makes you see one phrase, a railway carriage. The clue wants two words
with two different senses.</p>
<h2>What our clues show</h2>
<ul class="body">
<li><strong>They are common.</strong> {dd_n} of our {n_clues:,} checked clues ({pct(dd_n, n_clues)}%) are double
definitions, and they fill {dd_ent} of the {n_ent:,} answers across the app's minis ({pct(dd_ent, n_ent)}%).</li>
<li><strong>They are short.</strong> They average {dd_words:.1f} words, against {all_words:.1f} for all clues.
{dd_short} of {dd_n} ({pct(dd_short, dd_n)}%) use three words or fewer; across all clues it is only
{pct(all_short, n_clues)}%. {dd_two} are just two words.</li>
<li><strong>They have no signpost.</strong> Nothing in the clue names a trick, so the
<a href="{{up}}learn/indicators/">indicator</a> hunt comes up empty. That emptiness is itself a clue.</li>
</ul>
<h2>Four ways to spot one</h2>
<ol class="body">
<li><strong>The clue is short.</strong> Two or three words and no signpost? Test the double definition first.</li>
<li><strong>Split it in two.</strong> Try every break point. Each half should be a plain way of saying the answer.
A comma often marks the split, as in <em>Dog's call, tree's coat (4)</em>.</li>
<li><strong>Change the part of speech.</strong> One half is often a verb and the other a noun: <em>leap</em> and
<em>season</em> both give SPRING. If a word reads as a noun, try it as a verb.</li>
<li><strong>Check both ends.</strong> The usual rule is that the definition sits at the start or the end. Here both
ends are definitions, so the answer must fit each one on its own.</li>
</ol>
<h2>One word, two senses</h2>
<p class="small">Each answer below matches two unrelated meanings. These are the examples and practice clues on this page.</p>
<div class="tablewrap"><table class="two"><thead><tr><th>Answer</th><th>First half</th><th>Second half</th></tr></thead>
<tbody>{sense_rows}</tbody></table></div>
<h2>Not to be confused with</h2>
<p>A <a href="{{up}}learn/glossary/#cryptic-definition">cryptic definition</a> is one definition, phrased to mislead,
often with a question mark. A double definition is two plain definitions. And a
<a href="{{up}}learn/charades/">charade</a> also joins pieces side by side, but its pieces build letters, not meanings.</p>
<h2>Worked examples</h2>
<p class="small">The <span class="d">underlined</span> parts are the two definitions.</p>
{"".join(DD_WORKED)}
<h2>Now you try</h2>
<p class="small">Four double definitions. Type your answer, or take one hint at a time.</p>
{"".join(DD_PRACTICE)}
<p>Sound-based clues are next: see <a href="{{up}}learn/homophones/">homophone clues</a>. To find the definition in any
clue, use the <a href="{{up}}learn/find-the-definition/">six checks</a>.</p>
{app_card("double-definitions")}
{more_guides(dd_path)}"""
dd_ld = {"@context": "https://schema.org", "@graph": [article(dd_path, dd_title, dd_desc, TODAY),
                                                     crumbs(dd_path, "Double definitions")]}
built.append(page(dd_path, dd_title, dd_desc, dd_body, "double-definitions", dd_ld))

# -- Homophones ------------------------------------------------------------------------------------
HP = "Homophone"
hp_n = con.execute("select count(*) from clues where primary_type=?", (HP,)).fetchone()[0]
hp_pos = dict(con.execute("select definition_position, count(*) from clues where primary_type=? group by 1", (HP,)))
hp_words = sum(len(c.split()) for (c,) in con.execute("select clue from clues where primary_type=?", (HP,))) / hp_n
hp_ent = dict(mix)[HP]
hp_signs, hp_total = indicators("homophone")
S = lambda w: sign("homophone", w)  # noqa: E731  (only the free 12)
S("as heard"), S("aloud"), S("allegedly"), S("as said"), S("as reported")
HP_WORKED = [
    own_clue("hp1", [("Rule", True), (" wet weather, ", False), ("as heard", False)], "(5)", "REIGN",
             ["<em>Rule</em> is the definition, at the start.", "<em>Wet weather</em> is RAIN.",
              "<em>As heard</em> is the signpost: use the sound, not the spelling.",
              "RAIN sounds like REIGN, which means rule."],
             "a complaint about the weather.", False, HP),
    own_clue("hp2", [("Bloom", True), (", baking staple aloud", False)], "(6)", "FLOWER",
             ["<em>Bloom</em> is the definition.", "A baking staple is FLOUR.", "<em>Aloud</em>: say it.",
              "FLOUR said aloud is FLOWER, a bloom."],
             "a baker's shopping list.", False, HP),
]
HP_PRACTICE = [
    own_clue("hp3", [("Fog", True), (" failed to hit, allegedly", False)], "(4)", "MIST",
             ["<em>Fog</em> is the definition.", "<em>Failed to hit</em> means MISSED.",
              "<em>Allegedly</em> asks for the sound.", "MISSED sounds like MIST."],
             "a car crash that never happened.", True, HP),
    own_clue("hp4", [("Hurt", True), (" glass panel, as said", False)], "(4)", "PAIN",
             ["<em>Hurt</em> is the definition, as a noun.", "A glass panel is a PANE.", "<em>As said</em>: the sound.",
              "PANE sounds like PAIN."],
             "a broken window.", True, HP),
    own_clue("hp5", [("Encounter", True), (" beef, as reported", False)], "(4)", "MEET",
             ["<em>Encounter</em> is the definition, as a verb.", "Beef is a kind of MEAT.",
              "<em>As reported</em> asks for the sound.", "MEAT sounds like MEET."],
             "a news story about a row.", True, HP),
    own_clue("hp6", [("As heard, naked ", False), ("grizzly", True)], "(4)", "BEAR",
             ["This time the definition is at the end: <em>grizzly</em>.", "<em>Naked</em> is BARE.",
              "<em>As heard</em>, at the start, works on BARE.", "BARE sounds like BEAR, and a grizzly is a bear."],
             "a nature film.", True, HP),
]
PAIRS = [("RAIN", "REIGN", "4 vs 5"), ("FLOUR", "FLOWER", "5 vs 6"), ("MISSED", "MIST", "6 vs 4"),
         ("PANE", "PAIN", "4 vs 4"), ("MEAT", "MEET", "4 vs 4"), ("BARE", "BEAR", "4 vs 4")]
for a, b, n in PAIRS:
    assert n == f"{len(a)} vs {len(b)}"
pair_rows = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{n}</td></tr>" for a, b, n in PAIRS)
hp_path = "learn/homophones/"
hp_title = "Homophone Clues in Cryptic Crosswords, with Practice"
hp_desc = ("How homophone clues work, the sound signposts to look for, how to tell which word gets sounded, "
           "worked examples and practice clues with hints.")
hp_body = f"""<p class="kicker">Guide · free</p>
<h1>{esc(hp_title)}</h1>
<p class="lead">A homophone clue builds the answer from a word that sounds the same but is spelled differently.
RAIN and REIGN, FLOUR and FLOWER. A signpost tells you to listen, not read.</p>
<h2>How it works</h2>
<p>The clue has a <a href="{{up}}learn/find-the-definition/">definition</a> at one end, as usual. The rest gives you a
word by its meaning, plus a sound signpost. You find that word, say it, and write down the other spelling.</p>
<p>In <em>Rule wet weather, as heard (5)</em>, <em>rule</em> is the definition. <em>Wet weather</em> is RAIN.
<em>As heard</em> says: use the sound. RAIN sounds like REIGN, and REIGN means rule.</p>
<h2>Sound signposts</h2>
<p>Sound signposts talk about hearing, speech or broadcasting. The first {len(hp_signs)} in the app's list of
{hp_total}:</p>
<p class="chips">{"".join(f"<span>{esc(w)}</span>" for w in hp_signs)}</p>
<p>The <a href="{{up}}learn/indicators/#homophone">indicators guide</a> shows them next to the signposts for every other
trick.</p>
<h2>What our clues show</h2>
<ul class="body">
<li><strong>They are rare.</strong> {hp_n} of our {n_clues:,} checked clues ({pct(hp_n, n_clues)}%) are homophones,
and they fill {hp_ent} of the {n_ent:,} answers in the app's minis. Learn the signposts and you will spot them.</li>
<li><strong>The definition usually comes first.</strong> In {hp_pos.get("start", 0)} of {hp_n}
({pct(hp_pos.get("start", 0), hp_n)}%) it sits at the start of the clue.</li>
<li><strong>They run long.</strong> They average {hp_words:.1f} words, against {all_words:.1f} for all clues,
because many sound signposts are two or three words long.</li>
</ul>
<h2>Which word gets sounded?</h2>
<p>This is where homophone clues trip people up. Both words in the pair are real words, so you can end up with the
right sound and the wrong spelling. Three checks settle it:</p>
<ol class="body">
<li><strong>The signpost sits by the sounded word.</strong> It works on the words next to it. In
<em>As heard, naked grizzly (4)</em> it works on <em>naked</em> (BARE), and the answer is BEAR. When a signpost sits
between the two halves it could touch either one, and the next two checks decide.</li>
<li><strong>The definition picks the spelling.</strong> Write the word that matches the definition, not the one in
the wordplay. <em>Grizzly</em> is BEAR, not BARE.</li>
<li><strong>Count the letters.</strong> Some pairs differ in length, and the <a href="{{up}}learn/glossary/#enumeration">enumeration</a>
decides at once.</li>
</ol>
<div class="tablewrap"><table class="two"><thead><tr><th>Wordplay word</th><th>Answer</th><th>Letters</th></tr></thead>
<tbody>{pair_rows}</tbody></table></div>
<p class="small">When the lengths match, only the definition can tell you which spelling to write.</p>
<p>One more caution: some pairs sound alike only in some accents. CAUGHT and COURT match in most accents of England but
not in most American ones. The pairs on this page sound the same in both.</p>
<h2>Worked examples</h2>
<p class="small">The <span class="d">underlined</span> part is the definition.</p>
{"".join(HP_WORKED)}
<h2>Now you try</h2>
<p class="small">Four homophone clues. Type your answer, or take one hint at a time.</p>
{"".join(HP_PRACTICE)}
<p>Short clues with no signpost at all are often <a href="{{up}}learn/double-definitions/">double definitions</a>.
New terms are in the <a href="{{up}}learn/glossary/#homophone">glossary</a>.</p>
{app_card("homophones")}
{more_guides(hp_path)}"""
hp_ld = {"@context": "https://schema.org", "@graph": [article(hp_path, hp_title, hp_desc, TODAY),
                                                     crumbs(hp_path, "Homophones")]}
built.append(page(hp_path, hp_title, hp_desc, hp_body, "homophones", hp_ld))

# ---------------------------------------------------------------------------------------
# Six easy puzzles to play or print (2026-12-23). Clues and letter checks: tools/easy_grids.py.
EC_LESSON = {"Anagram": "anagrams/", "Hidden word": "hidden-words/", "Charade": "charades/", "Container": "containers/",
             "Double definition": "double-definitions/", "Homophone": "homophones/", "Initial letters": "indicators/#initials",
             "Deletion": "indicators/#behead"}
ec_n = easy_grids.check(con)
ec_path = easy_grids.PATH
ec_types = collections.Counter(c[1] for p in easy_grids.PUZZLES for c in p)
ec_first = sum(c[1] in ("Anagram", "Hidden word") for c in easy_grids.PUZZLES[0])
ec_title = "Easy Cryptic Crosswords for Beginners: Free to Print"
ec_desc = ("Six free easy cryptic crosswords for beginners. Play them here with hints or print the PDF. "
           "Every answer comes with a step-by-step explanation.")
assert easy_grids.pdfs_are_current(), "the PDFs are older than the clues: run tools/easy_grids.py first"
ec_nums = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine"}
ec_mix = ", ".join(f'{ec_nums[n]} <a href="{{up}}learn/{EC_LESSON[t]}">{esc(t.lower())}</a> clue{"s" if n > 1 else ""}'
                   for t, n in ec_types.most_common(4))
ec_body = f"""<p class="kicker">Puzzles · free · no sign-up</p>
<h1>Easy cryptic crosswords for beginners</h1>
<p class="lead">Six small cryptic crosswords to play on this page or print. Each has six clues, and every answer is
explained step by step.</p>
<div class="row"><a class="btn" href="{easy_grids.PDFS[0][1]}">Print: A4 PDF</a><a class="btn ghost" href="{easy_grids.PDFS[1][1]}">Print: US Letter PDF</a></div>
<p class="small">Two puzzles to a sheet, with the answers at the end. Print as many copies as you like for yourself, a class
or a club.</p>
<p>Go to puzzle: {" · ".join(f'<a href="#puzzle-{i}">{i}</a>' for i in range(1, 7))}</p>
<h2>Before you start</h2>
<ul class="body">
<li><strong>Almost every clue has two halves.</strong> One is a plain <a href="{{up}}learn/find-the-definition/">definition</a>. It
is always at the start or the end. The other half is wordplay that leads to the same answer.</li>
<li><strong>Ignore the story.</strong> <em>Cooked trout for private teacher</em> has nothing to do with fish. “Cooked” tells you
to rearrange the letters of TROUT.</li>
<li><strong>Begin with the clues that show their letters.</strong> Look for five letters in a row to rearrange, or an answer
hidden across two words. Puzzle 1 has {ec_nums[ec_first]} clues like that.</li>
<li><strong>Use the crossings.</strong> Each answer shares three of its five letters with the words that cross it.</li>
</ul>
<p>To play here, tap a square and type. Tap it again to change direction. “Hint” first underlines the definition, then
explains the wordplay. Your letters are saved in this browser.</p>
{easy_grids.page_html(EC_LESSON)}
<h2>Questions</h2>
<h3>Are these real cryptic crosswords?</h3>
<p>Yes. They follow the same rules as a newspaper cryptic, on a 5×5 grid instead of 15×15. The main tricks here are
{ec_mix}.</p>
<h3>Which puzzle is easiest?</h3>
<p>Puzzle 1. After that they bring in more tricks, such as words that sound alike, first letters and words that lose their
first letter. Puzzle 6 has the widest mix.</p>
<h3>What should I try next?</h3>
<p>Take the <a href="{{up}}daily/">cryptic clue of the day</a>, or read <a href="{{up}}learn/mini-cryptic-crossword/">how to solve
a 5×5 mini cryptic</a>. If short forms such as S for “son” were new to you, keep the
<a href="{{up}}learn/abbreviations/">list of common abbreviations</a> beside you.</p>
<h3>Where do the puzzles come from?</h3>
<p>We wrote these {ec_n} clues for this page. They are not in the Cryptic Daily app, which has its own puzzles.</p>
{app_card("easy-cryptic-crosswords")}
{more_guides(ec_path)}"""
ec_ld = {"@context": "https://schema.org", "@graph": [article(ec_path, ec_title, ec_desc, "2026-12-23"),
                                                     crumbs(ec_path, "Easy cryptic crosswords")]}
built.append(page(ec_path, ec_title, ec_desc, ec_body, "easy-cryptic-crosswords", ec_ld, "daily/grid.js"))

# Last real change of the hand-written home page and the clue page (build_daily.py rebuilds it).
LASTMOD = {"learn/": "2026-12-26", "": "2026-12-23", "daily/": "2026-12-23", "learn/mini-cryptic-crossword/": "2026-12-23",
           ec_path: "2026-12-23"}


def lastmod(u):
    return f"<lastmod>{LASTMOD[u]}</lastmod>" if u in LASTMOD else ""


urls = ["", "daily/", "learn/"] + [b for b in built if b != "learn/"]
(ROOT / "sitemap.xml").write_text(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join(f"  <url><loc>{BASE}{u}</loc>{lastmod(u)}</url>\n" for u in dict.fromkeys(urls)) + "</urlset>\n",
    encoding="utf-8")
(ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\n", encoding="utf-8")
print("built:", ", ".join(built))
