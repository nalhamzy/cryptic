"""Six easy 5x5 cryptic crosswords for learn/easy-cryptic-crosswords/: the clues, the letter checks,
the page fragments and the printable sheets. Written for the web, never taken from the app.

build_learn.py imports PUZZLES, check() and page_html(). The two PDFs are made separately (needs Chrome):

    python tools/easy_grids.py          # after any change to a clue, then rebuild the page
"""
import hashlib
import html
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATH = "learn/easy-cryptic-crosswords/"
PDFS = [("A4", "easy-cryptic-crosswords-a4.pdf"), ("Letter", "easy-cryptic-crosswords-us-letter.pdf")]
CHROME = r"C:/Program Files/Google/Chrome/Application/chrome.exe"
e = html.escape

# (row, column) of each slot, in clue order, with the usual crossword numbers.
SLOTS = [(1, "across", 0, 0), (4, "across", 2, 0), (5, "across", 4, 0), (1, "down", 0, 0), (2, "down", 0, 2), (3, "down", 0, 4)]

# Each puzzle: six of (answer, trick, (before, definition, after), proof, steps). Three across, then three down.
# The last step always spells out the answer: the on-page hints stop one short of it.
PUZZLES = [
    [("TOAST", "Hidden word", ("", "Breakfast item", " in photo: a stunner!"), ("hidden", "photo: a stunner"),
      ["The definition is “Breakfast item”.", "“in” tells you to look inside “photo: a stunner”. Ignore the colon.", "phoTO A STunner hides TOAST."]),
     ("BRAIN", "Charade", ("British wet weather comes to ", "mind", ""), ("join", "B", "RAIN"),
      ["The definition is “mind”.", "British is B. Wet weather is RAIN.", "B + RAIN gives BRAIN."]),
     ("ENTER", "Hidden word", ("", "Go in", " for some student errands"), ("hidden", "student errands"),
      ["The definition is “Go in”.", "“some” tells you to take only some of the letters of “student errands”.", "studENT ERrands hides ENTER."]),
     ("TABLE", "Anagram", ("Bleat about ", "piece of furniture", ""), ("anagram", "BLEAT"),
      ["The definition is “piece of furniture”.", "“about” can mean “moving around”, so rearrange the letters of BLEAT.", "BLEAT rearranged gives TABLE."]),
     ("ADAPT", "Charade", ("A date suitable to ", "change", ""), ("join", "A", "D", "APT"),
      ["The definition is “change”.", "“A” stays as A. Date is shortened to D. Suitable is APT.", "A + D + APT gives ADAPT."]),
     ("TENOR", "Anagram", ("", "Singer", "’s toner spilled"), ("anagram", "TONER"),
      ["The definition is “Singer”.", "“spilled” tells you to rearrange the letters of TONER.", "TONER rearranged gives TENOR."])],

    [("HEART", "Anagram", ("", "Organ", " made from shattered earth"), ("anagram", "EARTH"),
      ["The definition is “Organ”.", "“shattered” tells you to rearrange the letters of EARTH.", "EARTH rearranged gives HEART."]),
     ("APART", "Charade", ("A role, ", "separately", ""), ("join", "A", "PART"),
      ["The definition is “separately”.", "“A” stays as A. A role in a play is a PART.", "A + PART gives APART."]),
     ("DONOR", "Charade", ("Mafia boss or ", "blood giver", ""), ("join", "DON", "OR"),
      ["The definition is “blood giver”.", "A Mafia boss is a DON. The word “or” is used as it is.", "DON + OR gives DONOR."]),
     ("HEARD", "Homophone", ("", "Listened to", " group of cows, reportedly"), ("sounds like", "HERD"),
      ["The definition is “Listened to”.", "“reportedly” tells you to say a word aloud: a group of cows is a HERD.", "HERD sounds like HEARD."]),
     ("AGAIN", "Hidden word", ("", "One more time", " in yoga gains"), ("hidden", "yoga gains"),
      ["The definition is “One more time”.", "“in” tells you to look inside “yoga gains”.", "yogA GAINs hides AGAIN."]),
     ("TUTOR", "Anagram", ("Cooked trout for ", "private teacher", ""), ("anagram", "TROUT"),
      ["The definition is “private teacher”.", "“Cooked” tells you to rearrange the letters of TROUT.", "TROUT rearranged gives TUTOR."])],

    [("PIECE", "Homophone", ("", "Bit", " of calm, reportedly"), ("sounds like", "PEACE"),
      ["The definition is “Bit”.", "“reportedly” tells you to say a word aloud: calm is PEACE.", "PEACE sounds like PIECE."]),
     ("TIGER", "Hidden word", ("", "Big cat", " seen in Haiti, Germany"), ("hidden", "Haiti, Germany"),
      ["The definition is “Big cat”.", "“seen in” tells you to look inside “Haiti, Germany”. Ignore the comma.", "HaiTI, GERmany hides TIGER."]),
     ("LATER", "Anagram", ("", "After this", ", alter order"), ("anagram", "ALTER"),
      ["The definition is “After this”.", "“order” tells you to put the letters of ALTER in a new order.", "ALTER rearranged gives LATER."]),
     ("PETAL", "Anagram", ("Broken plate shows ", "part of a flower", ""), ("anagram", "PLATE"),
      ["The definition is “part of a flower”.", "“Broken” tells you to rearrange the letters of PLATE.", "PLATE rearranged gives PETAL."]),
     ("EIGHT", "Hidden word", ("", "Number", " carried in freight"), ("hidden", "freight"),
      ["The definition is “Number”.", "“carried in” tells you the answer sits inside one word: “freight”.", "frEIGHT hides EIGHT."]),
     ("ERROR", "Deletion", ("Terror loses its head? That’s ", "a mistake", ""), ("behead", "TERROR"),
      ["The definition is “a mistake”.", "“loses its head” tells you to remove the first letter of TERROR.", "TERROR without its T gives ERROR."])],

    [("TEACH", "Anagram", ("Reformed cheat to ", "give lessons", ""), ("anagram", "CHEAT"),
      ["The definition is “give lessons”.", "“Reformed” tells you to form the letters of CHEAT again, in a new order.", "CHEAT rearranged gives TEACH."]),
     ("ABOUT", "Charade", ("A boxing match, ", "roughly", ""), ("join", "A", "BOUT"),
      ["The definition is “roughly”.", "“A” stays as A. A boxing match is a BOUT.", "A + BOUT gives ABOUT."]),
     ("STEAL", "Homophone", ("We hear metal is ", "what thieves do", ""), ("sounds like", "STEEL"),
      ["The definition is “what thieves do”.", "“We hear” tells you to say the metal aloud: STEEL.", "STEEL sounds like STEAL. The definition decides the spelling."]),
     ("TEARS", "Initial letters", ("Tired, emotional and rather sad, initially? ", "These may fall", ""), ("initials", "Tired emotional and rather sad"),
      ["The definition is “These may fall”.", "“initially” tells you to take the first letters of the words before it.", "Tired Emotional And Rather Sad gives TEARS."]),
     ("ALONE", "Homophone", ("A loan, we hear, ", "without help", ""), ("sounds like", "A LOAN"),
      ["The definition is “without help”.", "“we hear” tells you to say “A loan” aloud.", "“A loan” sounds like ALONE."]),
     ("HOTEL", "Hidden word", ("", "Place to stay", " in hot elevator"), ("hidden", "hot elevator"),
      ["The definition is “Place to stay”.", "“in” tells you to look inside “hot elevator”.", "HOT ELevator hides HOTEL."])],

    [("SOUTH", "Anagram", ("Shout excitedly in ", "one direction", ""), ("anagram", "SHOUT"),
      ["The definition is “one direction”.", "“excitedly” tells you to shake up the letters of SHOUT.", "SHOUT rearranged gives SOUTH."]),
     ("OTHER", "Deletion", ("Headless mother? ", "Not this one", ""), ("behead", "MOTHER"),
      ["The definition is “Not this one”.", "“Headless” tells you to remove the first letter of MOTHER.", "MOTHER without its M gives OTHER."]),
     ("EARLY", "Initial letters", ("Everyone arrives really late, yet initially ", "ahead of time", ""), ("initials", "Everyone arrives really late yet"),
      ["The definition is “ahead of time”.", "“initially” tells you to take the first letters of the words before it.", "Everyone Arrives Really Late Yet gives EARLY."]),
     ("STORE", "Charade", ("Son ran fast to ", "the shop", ""), ("join", "S", "TORE"),
      ["The definition is “the shop”.", "Son is S, as in a family tree. Ran fast is TORE.", "S + TORE gives STORE."]),
     ("USHER", "Charade", ("", "Theatre worker", " is that woman behind us"), ("join", "US", "HER"),
      ["The definition is “Theatre worker”.", "That woman is HER. “behind us” puts it after US.", "US + HER gives USHER."]),
     ("HARDY", "Double definition", ("Tough ", "partner for Laurel", ""), ("two meanings", ""),
      ["This clue is two definitions side by side, with no wordplay.", "The first is “Tough”. The second is Laurel’s partner in the old comedy films.", "Tough, and Laurel’s partner: HARDY."])],

    [("ACORN", "Charade", ("A cereal? ", "It falls from the oak", ""), ("join", "A", "CORN"),
      ["The definition is “It falls from the oak”.", "“A” stays as A. A cereal is CORN.", "A + CORN gives ACORN."]),
     ("SMILE", "Initial letters", ("She made it look easy, initially, to ", "look happy", ""), ("initials", "She made it look easy"),
      ["The definition is “look happy”.", "“initially” tells you to take the first letters of the words before it.", "She Made It Look Easy gives SMILE."]),
     ("EAGLE", "Hidden word", ("", "Large bird", " in sea gleaming"), ("hidden", "sea gleaming"),
      ["The definition is “Large bird”.", "“in” tells you to look inside “sea gleaming”.", "sEA GLEaming hides EAGLE."]),
     ("AISLE", "Homophone", ("", "Supermarket row", "? Island, reportedly"), ("sounds like", "ISLE"),
      ["The definition is “Supermarket row”.", "“reportedly” tells you to say a word aloud: an island is an ISLE.", "ISLE sounds like AISLE."]),
     ("OWING", "Charade", ("Nothing on part of plane, ", "still to be paid", ""), ("join", "O", "WING"),
      ["The definition is “still to be paid”.", "Nothing is O, because it looks like a zero. Part of a plane is a WING.", "O on top of WING gives OWING."]),
     ("NIECE", "Container", ("Nice to include European ", "relative", ""), ("container", "NICE", "E"),
      ["The definition is “relative”.", "European is E. “to include” puts it inside NICE.", "NI(E)CE gives NIECE."])],
]


def _letters(s):
    return re.sub(r"[^A-Z]", "", s.upper())


def check(con):
    """Every answer proves from its own clue, every crossing agrees, and nothing is one of the app's clues."""
    seen = set()
    for n, puz in enumerate(PUZZLES, 1):
        assert len(puz) == 6, n
        cells = {}
        for (no, way, row, col), (a, t, parts, proof, steps) in zip(SLOTS, puz):
            text, kind, src = "".join(parts), proof[0], proof[1:]
            assert len(a) == 5 and a not in seen and len(steps) == 3, a
            seen.add(a)
            for w in (src[0],) if kind in ("hidden", "initials", "behead") else ():  # the letters are really in the clue
                assert _letters(w) in _letters(text), a
            joined = _letters("".join(src))
            i = next((k for k in range(1, 5) if kind == "container" and src[0][:k] + src[1] + src[0][k:] == a), 0)
            assert {"anagram": sorted(joined) == sorted(a) and joined != a and joined in _letters(text),
                    "hidden": a in joined and a not in [_letters(w) for w in src[0].split()],
                    "join": joined == a, "container": i > 0, "sounds like": joined != a,
                    "initials": "".join(w[0] for w in src[0].split()).upper() == a,
                    "behead": joined[1:] == a, "two meanings": True}[kind], (a, kind)
            assert a in _letters(steps[-1]) and a not in re.findall(r"[A-Z]+", " ".join(steps[:-1])), a
            for k, ch in enumerate(a):
                at = (row + k, col) if way == "down" else (row, col + k)
                assert cells.setdefault(at, ch) == ch, (n, a, at)
            plain = text.replace("’", "'").lower()
            assert not con.execute("select count(*) from clues where lower(replace(clue,'’',''''))=? "
                                   "or (upper(answer)=? and primary_type=?)", (plain, a, t)).fetchone()[0], a
        assert len(cells) == 21, n
    return len(seen)


def clue_li(slot, clue, lesson):
    (no, way, row, col), (a, t, (b, d, z), _, steps) = slot, clue
    return (f'<li data-no="{no}" data-way="{way}" data-row="{row}" data-col="{col}" data-a="{a}"><p class="ct"><b>{no}</b> '
            f'{e(b)}<span class="gd">{e(d)}</span>{e(z)} <span class="en">(5)</span></p>'
            f'<details><summary>Answer and how it works</summary><p class="ans">{a}</p>'
            f'<p class="small">Type of clue: <a href="{{up}}learn/{lesson[t]}">{e(t.lower())}</a>.</p>'
            f'<ol class="steps">{"".join(f"<li>{e(x)}</li>" for x in steps)}</ol></details></li>')


def page_html(lesson):
    out = []
    for n, puz in enumerate(PUZZLES, 1):
        rows = list(zip(SLOTS, puz))
        lists = "".join(f'<h3>{way.title()}</h3><ol class="gclues">'
                        + "".join(clue_li(s, c, lesson) for s, c in rows if s[1] == way) + "</ol>" for way in ("across", "down"))
        out.append(f'<section class="puzzle" data-grid="easy.{n}"><h2 id="puzzle-{n}">Puzzle {n}</h2>'
                   f'<div class="play"></div>{lists}</section>')
    return "\n".join(out)


# ---- the printable sheets ----------------------------------------------------------------------
PRINT_CSS = """
*{box-sizing:border-box}body{margin:0;color:#111;font:12.5pt/1.4 Georgia,"Times New Roman",serif;font-variant-numeric:lining-nums}
.pg{break-after:page}.pg:last-child{break-after:auto}
h1{font-size:22pt;line-height:1.15;margin:0 0 4pt}h2{font-size:16pt;margin:0 0 8pt}h3{font-size:11pt;margin:0 0 3pt;text-transform:uppercase;letter-spacing:.06em}
.intro{margin:0 0 16pt;font-size:11.5pt}.pz{break-inside:avoid;margin:0 0 24pt;padding-top:12pt;border-top:1pt solid #999}
.wrap{display:flex;gap:20pt;align-items:flex-start}.g{display:grid;grid-template-columns:repeat(5,40pt);grid-auto-rows:40pt;border:1.5pt solid #111;flex:none}
.g span{border:.5pt solid #111;font:8pt/1 Arial,sans-serif;padding:2pt 0 0 2.5pt}.g .b{background:#111;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.cl{flex:1}.cl p{margin:0 0 5pt;padding-left:15pt;text-indent:-15pt}.cl h3+p{margin-top:0}.cl .dn{margin-top:9pt}
.an{columns:2;column-gap:22pt;font-size:11pt;line-height:1.36}.an section{margin:0 0 10pt}.an h2{font-size:12pt;margin:0 0 3pt;break-after:avoid}
.an p{margin:0 0 3.5pt;break-inside:avoid}.ft{margin:10pt 0 0;font-size:9.5pt;color:#444}
"""


def sheet_html(size):
    blocks = []
    nums = {(r, c): no for no, _, r, c in SLOTS}
    grid = '<div class="g">' + "".join(
        '<span class="b"></span>' if r % 2 and c % 2 else f"<span>{nums.get((r, c), '')}</span>"
        for r in range(5) for c in range(5)) + "</div>"
    for n, puz in enumerate(PUZZLES, 1):
        def lines(way):
            return "".join(f"<p><b>{s[0]}</b>&nbsp; {e(''.join(c[2]))} (5)</p>" for s, c in zip(SLOTS, puz) if s[1] == way)
        blocks.append(f'<section class="pz"><h2>Puzzle {n}</h2><div class="wrap">{grid}<div class="cl"><h3>Across</h3>{lines("across")}'
                      f'<h3 class="dn">Down</h3>{lines("down")}</div></div></section>')
    foot = '<p class="ft">Play these online with hints, free: nalhamzy.github.io/cryptic · Cryptic Daily, by Ideal Intelligence</p>'
    head = ("<h1>Six easy cryptic crosswords</h1><p class=\"intro\">Every answer has five letters. Each clue has a definition at the start "
            "or the end. The rest is wordplay that leads to the same answer. Answers and explanations are on the last pages.</p>")
    pages = [f'<div class="pg">{head if i == 0 else ""}{blocks[i]}{blocks[i + 1]}{foot}</div>' for i in (0, 2, 4)]
    ans = [
        f"<section><h2>Puzzle {n}</h2>" + "".join(
            f"<p><b>{s[0]} {s[1]}: {c[0]}</b> ({e(c[1].lower())}). {e(' '.join(c[4]))}</p>" for s, c in zip(SLOTS, puz)) + "</section>"
        for n, puz in enumerate(PUZZLES, 1)]
    pages += [f'<div class="pg"><h1>Answers: puzzles {i + 1} to {i + 3}</h1><div class="an">{"".join(ans[i:i + 3])}</div>{foot}</div>' for i in (0, 3)]
    return (f'<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><title>Six easy cryptic crosswords, with answers explained</title>'
            f"<style>@page{{size:{size};margin:15mm}}{PRINT_CSS}</style></head><body>{''.join(pages)}</body></html>")


STAMP = ROOT / "tools" / "easy_grids.pdfs.txt"  # fingerprint of the text the committed PDFs were made from


def _fingerprint():
    return hashlib.sha256("".join(sheet_html(size) for size, _ in PDFS).encode("utf-8")).hexdigest()


def pdfs_are_current():
    return (all((ROOT / PATH / name).exists() for _, name in PDFS) and STAMP.exists()
            and STAMP.read_text(encoding="utf-8").strip() == _fingerprint())


def make_pdfs():
    out = ROOT / PATH
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for size, name in PDFS:
            src = Path(tmp) / f"{size}.html"
            src.write_text(sheet_html(size), encoding="utf-8")
            (out / name).unlink(missing_ok=True)
            subprocess.run([CHROME, "--headless=new", "--disable-gpu", f"--user-data-dir={tmp}/{size}", "--no-pdf-header-footer",
                            f"--print-to-pdf={out / name}", src.as_uri()], check=True, capture_output=True, timeout=60)
            assert (out / name).stat().st_size > 10_000, name
            print(name, (out / name).stat().st_size)
    STAMP.write_text(_fingerprint() + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(make_pdfs())
