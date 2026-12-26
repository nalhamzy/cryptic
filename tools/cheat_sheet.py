"""The one-page cheat sheet on learn/ ("how to solve cryptic crosswords pdf"): nine kinds of clue, the
solving routine and the commonest abbreviations. The same data makes the section on the page and two PDFs.

build_learn.py imports section() and pdfs_are_current(). The PDFs are made separately (needs Chrome):

    python tools/cheat_sheet.py         # after any change here, then rebuild the pages

Clues are web-only (never the app's) and mostly come from easy_grids.py, whose clues were solved cold by
two independent readers. Signpost words and abbreviations are only ones the site already gives away.
"""
import hashlib
import html
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import easy_grids

ROOT = Path(__file__).resolve().parent.parent
PATH = "learn/"
PDFS = [("A4", "cryptic-crossword-cheat-sheet-a4.pdf"), ("Letter", "cryptic-crossword-cheat-sheet-us-letter.pdf")]
STAMP = ROOT / "tools" / "cheat_sheet.pdfs.txt"
e = html.escape
GRID = {c[0]: c for p in easy_grids.PUZZLES for c in p}

# trick, what to do, signpost list in the app's reference (None: no signpost), signposts shown, answer in easy_grids or
# (before, definition, after, answer, proof), how the answer comes out, page to read next
TRICKS = [
    ("Anagram", "Rearrange the letters of nearby words.", "anagram", ("badly", "wild", "upset", "broken"), "PETAL",
     "PLATE rearranged", "learn/anagrams/"),
    ("Hidden word", "Read straight through the words: the answer is inside.", "hidden", ("a bit of", "a slice of", "in", "some"), "TIGER",
     "haiTI, GERmany", "learn/hidden-words/"),
    ("Charade", "Join short pieces end to end.", None, (), "BRAIN", "B (British) + RAIN", "learn/charades/"),
    ("Container", "Put one piece inside another.", "container", ("about", "accepting", "admits", "absorbing"), "NIECE",
     "E (European) inside NICE", "learn/containers/"),
    ("Homophone", "Say a word aloud: the answer sounds the same.", "homophone", ("aloud", "allegedly", "as heard", "announced"), "AISLE",
     "sounds like ISLE", "learn/homophones/"),
    ("Double definition", "No letter play. Two meanings, one word.", None, (), ("", "Train", " ", "carriage", "COACH"),
     "both words mean COACH", "learn/double-definitions/"),
    ("Reversal", "Write a word backwards.", "reversal", ("back", "backwards", "around", "brought back"), ("Flog turned back for ", "sport", "", "", "GOLF"),
     "FLOG backwards", None),
    ("First letters", "Take the first letter of each word.", "initials", ("at first", "at the start", "initially"), "SMILE",
     "She Made It Look Easy", None),
    ("Deletion", "Cut a letter off the start or the end.", "behead", ("beheaded", "decapitated", "almost"), "ERROR",
     "TERROR without its first letter", None),
]
ROUTINE = [
    ("Look at both ends.", "The definition is nearly always the first few words or the last few. Ask which end could be a dictionary meaning."),
    ("Find a signpost.", "The rest is wordplay. Look for a word that tells you what to do: mix, hide, reverse, cut."),
    ("Count the letters.", "The number in brackets is the length. (3,4) is a word of 3 then a word of 4."),
    ("Build it, then check it.", "Follow the wordplay, then see that the result fits the definition too. Both must agree."),
]
FIRST = [
    "Read every clue once and start with the easiest, not with 1 across.",
    "Go for anagrams first: look for a signpost beside words that add up to the right number of letters.",
    "Then look for hidden words: a phrase that seems a little forced often hides the answer.",
    "Write answers in lightly, then use the crossing letters on the next clue.",
    "Stuck? Leave it. Two or three crossing letters often do more than ten minutes of staring.",
]
ABBR = [("about", "C, RE"), ("artist", "RA"), ("black", "B"), ("caught", "C"), ("church", "CE, CH"), ("company", "CO"), ("daughter", "D"),
        ("doctor", "DR"), ("east", "E"), ("gold", "OR"), ("good", "G"), ("hospital", "H"), ("hot", "H"), ("king", "K, R"), ("left", "L"),
        ("loud", "F"), ("love", "O"), ("new", "N"), ("on", "RE"), ("one", "A, I"), ("queen", "ER"), ("quiet", "P"), ("right", "R"),
        ("river", "R"), ("small", "S"), ("soldiers", "OR"), ("son", "S"), ("street", "ST"), ("time", "T"), ("worker", None)]
ABBR = [a for a in ABBR if a[1]]
FAQ = [
    ("How do beginners start with cryptic crosswords?",
     "Learn two tricks first, anagrams and hidden words, because their signposts are the easiest to see. Then solve small puzzles with "
     "explained answers before you try a full 15×15 grid."),
    ("What does the number in brackets mean?",
     "It is the number of letters in the answer. (5) is one word of five letters, (3,4) is two words, and (4-4) has a hyphen."),
    ("Do I need to know a lot of words?",
     "Less than you might think. The wordplay spells the answer out, so you can often work out a word before you see why it fits."),
    ("Which cryptic crossword is easiest?",
     "One made for learners. Try our six 5×5 puzzles, which explain every answer. The Guardian started a Quick Cryptic in 2024 that uses "
     "only four tricks at a time and names them first."),
]


def example(spec):
    """(before, definition, middle, second definition, answer), checked letter by letter where easy_grids has not."""
    if isinstance(spec, str):
        c = GRID[spec]
        return c[2][0], c[2][1], c[2][2], "", c[0]
    before, d1, mid, d2, answer = spec
    if answer == "GOLF":
        assert "FLOG"[::-1] == answer and "Flog" in before
    return before, d1, mid, d2, answer


def marked(spec, tag):
    b, d1, m, d2, a = example(spec)
    second = f"<{tag}>{e(d2)}</{tag.split()[0]}>" if d2 else ""
    return f"{e(b)}<{tag}>{e(d1)}</{tag.split()[0]}>{e(m)}{second} ({len(a)})", a


def check(pack_clues, free_abbr, sign):
    """Nothing from the app's paid content, and no clue that is also in the app."""
    for t in TRICKS:
        b, d1, m, d2, _ = example(t[4])
        assert f"{b}{d1}{m}{d2}".lower() not in pack_clues, t[0]
        if t[2] and t[0] not in ("Hidden word", "First letters", "Anagram"):
            sign(t[2], *t[3])
    for w, letters in ABBR:
        for x in letters.split(", "):
            assert (w, x) in free_abbr, (w, x)


def section():
    items = []
    for name, do, _, signs, spec, how, link in TRICKS:
        clue, ans = marked(spec, 'span class="d"')
        title = f'<a href="{{up}}{link}">{e(name)}</a>' if link else e(name)
        s = f' Signposts: {", ".join(f"<em>{e(x)}</em>" for x in signs)}.' if signs else " There is no signpost."
        items.append(f"<dt>{title}</dt><dd>{e(do)}{s}<br><span class=\"eg\">{clue}</span> <b>{ans}</b>: {e(how)}.</dd>")
    buttons = "".join(f'<a class="btn" href="{{up}}{PATH}{f}" download>PDF, {"A4" if s == "A4" else "US Letter"}</a>' for s, f in PDFS)
    faq = "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in FAQ)
    return f"""<h2 id="cheat-sheet">Cryptic crossword cheat sheet: nine kinds of clue</h2>
<p>Almost every clue you meet uses one of these, or two of them together. The <span class="d">underlined</span> part is the definition.</p>
<dl class="gloss">{''.join(items)}</dl>
<p>Keep it beside you while you solve. One page, free, with the most common abbreviations:</p>
<p class="row">{buttons}</p>
<h2>How to start your first real grid</h2>
<ol class="body">{''.join(f'<li>{e(x)}</li>' for x in FIRST)}</ol>
<p>Ready to try one? Here are <a href="{{up}}learn/easy-cryptic-crosswords/">six easy cryptic crosswords</a> to play or print, and
a new <a href="{{up}}daily/">clue of the day</a> every day.</p>
<h2>Common questions</h2>
<div class="body">{faq}</div>"""


def faq_ld():
    return {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}


# ---- the printable sheet -----------------------------------------------------------------------
CSS = """
*{box-sizing:border-box}body{margin:0;color:#111;font:10.8pt/1.34 Georgia,"Times New Roman",serif;font-variant-numeric:lining-nums}
h1{font-size:21pt;line-height:1.1;margin:0 0 3pt}h2{font-size:12.5pt;margin:10pt 0 4pt;padding-top:6pt;border-top:1pt solid #999}
p{margin:0 0 4pt}.r{display:grid;grid-template-columns:1fr 1fr;gap:4pt 18pt}.r p{margin:0;padding-left:14pt;text-indent:-14pt}
table{border-collapse:collapse;width:100%}td,th{text-align:left;vertical-align:top;padding:3.2pt 8pt 3.2pt 0;border-bottom:.5pt solid #bbb}
th{font:bold 8pt/1.2 Arial,sans-serif;text-transform:uppercase;letter-spacing:.05em}td:first-child{white-space:nowrap;font-weight:bold}
td small{display:block;font-size:8.8pt;color:#333}u{text-decoration-thickness:1pt;text-underline-offset:2pt}
.a{columns:5;column-gap:14pt;font-size:9.6pt}.a div{display:flex;justify-content:space-between;break-inside:avoid;border-bottom:.5pt dotted #aaa}
.ft{margin:9pt 0 0;font-size:9pt;color:#444}
"""


def sheet_html(size):
    rows = "".join(
        f"<tr><td>{e(n)}</td><td>{e(do)}<small>{('Look for: ' + e(', '.join(s))) if s else 'No signpost'}</small></td>"
        f"<td>{marked(spec, 'u')[0]}<small><b>{marked(spec, 'u')[1]}</b>: {e(how)}</small></td></tr>"
        for n, do, _, s, spec, how, _l in TRICKS)
    routine = "".join(f"<p><b>{i}.</b> <b>{e(a)}</b> {e(b)}</p>" for i, (a, b) in enumerate(ROUTINE, 1))
    abbr = "".join(f"<div><span>{e(w)}</span><b>{e(x)}</b></div>" for w, x in ABBR)
    return (f'<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><title>Cryptic crossword cheat sheet</title>'
            f"<style>@page{{size:{size};margin:12mm 14mm}}{CSS}</style></head><body><h1>Cryptic crossword cheat sheet</h1>"
            "<p>A cryptic clue gives you the answer twice: once as a definition, once as wordplay.</p>"
            f'<h2>The routine</h2><div class="r">{routine}</div><h2>Nine kinds of clue</h2>'
            f"<table><tr><th>Trick</th><th>What to do</th><th>Example (definition underlined)</th></tr>{rows}</table>"
            f'<h2>Abbreviations setters love</h2><div class="a">{abbr}</div>'
            '<p class="ft">Free lessons and a new clue every day: nalhamzy.github.io/cryptic · Cryptic Daily, by Ideal Intelligence</p></body></html>')


def _fingerprint():
    return hashlib.sha256("".join(sheet_html(s) for s, _ in PDFS).encode("utf-8")).hexdigest()


def pdfs_are_current():
    return (all((ROOT / PATH / f).exists() for _, f in PDFS) and STAMP.exists()
            and STAMP.read_text(encoding="utf-8").strip() == _fingerprint())


def make_pdfs():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        for size, name in PDFS:
            src, out = Path(tmp) / f"{size}.html", ROOT / PATH / name
            src.write_text(sheet_html(size), encoding="utf-8")
            out.unlink(missing_ok=True)
            args = [easy_grids.CHROME, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={tmp}/{size}",
                    "--no-pdf-header-footer", f"--print-to-pdf={out}", src.as_uri()]
            run = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            for _ in range(80):  # Chrome can write the file and then never exit: stop our own copy once the PDF is whole
                time.sleep(0.5)
                if run.poll() is not None or (out.exists() and b"%%EOF" in out.read_bytes()[-32:]):
                    break
            run.terminate()
            assert out.exists() and b"%%EOF" in out.read_bytes()[-32:], name
            pages = out.read_bytes().count(b"/Type /Page\n") or out.read_bytes().count(b"/Type /Page/") or out.read_bytes().count(b"/Type/Page/")
            print(name, out.stat().st_size, "pages:", pages or "check")
    STAMP.write_text(_fingerprint() + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(make_pdfs())
