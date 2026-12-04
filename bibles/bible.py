#!/usr/bin/env python3
"""Look up Bible passages in the local translations stored beside this script.

Usage:
  python3 bible.py "2 Sam 15:1-6"                 # AAB (default)
  python3 bible.py -t NASB1995 "Ezek 28:12-17"
  python3 bible.py -t AAB,NASB1995 "John 13:27"    # side by side, verse by verse
  python3 bible.py -t NASB1995 --marked "Gen 3:1"  # NASB italics (supplied words) as {braces}
  python3 bible.py --notes --headings "Ps 3"        # footnotes and headings too
  python3 bible.py -t NASB1995 --xrefs "2 Sam 18:9"
  python3 bible.py --search "stole the hearts"      # case-insensitive phrase search

References: "Book C:V", "Book C:V-V", "Book C:V-C:V", "Book C" (whole chapter),
several separated by ";". Books by full name, common abbreviation, or USFM code (2SA).
"""
import argparse, csv, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
csv.field_size_limit(10**7)
USFM = "GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM EZK DAN HOS JOL AMO OBA JON MIC NAH HAB ZEP HAG ZEC MAL MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV".split()
NAMES = """GEN genesis gen ge gn|EXO exodus exod ex|LEV leviticus lev lv|NUM numbers num nm nb|DEU deuteronomy deut dt|JOS joshua josh jos|JDG judges judg jdg|RUT ruth ru|1SA 1samuel 1sam 1sm|2SA 2samuel 2sam 2sm|1KI 1kings 1kgs 1ki|2KI 2kings 2kgs 2ki|1CH 1chronicles 1chron 1chr|2CH 2chronicles 2chron 2chr|EZR ezra|NEH nehemiah neh|EST esther esth|JOB job|PSA psalms psalm ps pss psa|PRO proverbs prov pr|ECC ecclesiastes eccl ecc qoh|SNG songofsongs songofsolomon song sos canticles|ISA isaiah isa is|JER jeremiah jer|LAM lamentations lam|EZK ezekiel ezek eze ezk|DAN daniel dan dn|HOS hosea hos|JOL joel jl|AMO amos am|OBA obadiah obad ob|JON jonah jon|MIC micah mic|NAH nahum nah nam|HAB habakkuk hab|ZEP zephaniah zeph zep|HAG haggai hag|ZEC zechariah zech zec|MAL malachi mal|MAT matthew matt mt|MRK mark mk mrk|LUK luke lk luk|JHN john jn jhn|ACT acts ac|ROM romans rom ro|1CO 1corinthians 1cor|2CO 2corinthians 2cor|GAL galatians gal|EPH ephesians eph|PHP philippians phil php|COL colossians col|1TH 1thessalonians 1thess 1th|2TH 2thessalonians 2thess 2th|1TI 1timothy 1tim 1ti|2TI 2timothy 2tim 2ti|TIT titus tit|PHM philemon phlm phm|HEB hebrews heb|JAS james jas jm|1PE 1peter 1pet 1pe|2PE 2peter 2pet 2pe|1JN 1john 1jn|2JN 2john 2jn|3JN 3john 3jn|JUD jude jud|REV revelation rev rv apocalypse"""
ONE_CHAPTER = {"OBA", "PHM", "2JN", "3JN", "JUD"}
ALIAS = {}
for grp in NAMES.split("|"):
    parts = grp.split(); code = parts[0]
    ALIAS[code.lower()] = code
    for p in parts[1:]: ALIAS[p] = code
def norm_book(s):
    k = re.sub(r"[\s.]", "", s.lower()).replace("first", "1").replace("second", "2").replace("third", "3")
    if k in ALIAS: return ALIAS[k]
    k = re.sub(r"^(i{1,3})(?=[a-z])", lambda m: str(len(m.group(1))), k)
    if k in ALIAS: return ALIAS[k]
    sys.exit(f"Unknown book: {s}")

def load(tr, name):
    path = os.path.join(HERE, tr, f"{tr}{name}.tsv")
    if not os.path.exists(path): return None
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))

def key(ref):
    b, cv = ref.split(" "); c, v = cv.split(":")
    return (USFM.index(b), int(c), int(v) if v.isdigit() else 0)

def parse(refs):
    out = []
    for r in refs.split(";"):
        r = r.strip()
        m = re.match(r"^(.+?)\s*(\d+)(?::(\d+))?(?:\s*[-–]\s*(\d+)(?::(\d+))?)?$", r)
        if not m: sys.exit(f"Cannot read reference: {r}")
        book = norm_book(m.group(1)); bi = USFM.index(book)
        if book in ONE_CHAPTER and not m.group(3):   # "Jude 9", "Jude 3-5"
            v1 = int(m.group(2)); v2 = int(m.group(4)) if m.group(4) else v1
            out.append(((bi, 1, v1), (bi, 1, v2))); continue
        c1 = int(m.group(2)); v1 = int(m.group(3)) if m.group(3) else 1
        if m.group(5): c2, v2 = int(m.group(4)), int(m.group(5))
        elif m.group(4): c2, v2 = (c1, int(m.group(4))) if m.group(3) else (int(m.group(4)), 999)
        else: c2, v2 = c1, (v1 if m.group(3) else 999)
        out.append(((bi, c1, v1), (bi, c2, v2)))
    return out

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ref", nargs="?")
    ap.add_argument("-t", "--translation", default="AAB")
    ap.add_argument("--marked", action="store_true")
    ap.add_argument("--notes", action="store_true")
    ap.add_argument("--xrefs", action="store_true")
    ap.add_argument("--headings", action="store_true")
    ap.add_argument("--search")
    a = ap.parse_args()
    trs = a.translation.split(",")
    data = {t: load(t, "") for t in trs}
    for t, d in data.items():
        if d is None: sys.exit(f"No translation folder {t} beside bible.py")
    if a.search:
        q = a.search.lower()
        for t in trs:
            for row in data[t]:
                if q in row["text"].lower(): print(f"{t}\t{row['ref']}\t{row['text']}")
        return
    if not a.ref: ap.error("give a reference or --search")
    ranges = parse(a.ref)
    extra = {t: {"notes": load(t, "-footnotes") if a.notes else None,
                 "xrefs": load(t, "-crossrefs") if a.xrefs else None,
                 "heads": load(t, "-headings") if a.headings else None} for t in trs}
    for lo, hi in ranges:
        rows = {t: [r for r in data[t] if lo <= key(r["ref"]) <= hi] for t in trs}
        refs = []
        for t in trs:
            for r in rows[t]:
                if r["ref"] not in refs: refs.append(r["ref"])
        refs.sort(key=key)
        for ref in refs:
            for t in trs:
                tag = f"[{t}] " if len(trs) > 1 else ""
                e = extra[t]
                if e["heads"]:
                    for h in e["heads"]:
                        if h["before_ref"] == ref: print(f"   {tag}({h['kind']}) {h['text']}")
                r = next((x for x in rows[t] if x["ref"] == ref), None)
                if r: print(f"{ref}\t{tag}{r['text_marked'] if a.marked and 'text_marked' in r else r['text']}")
                for kind in ("notes", "xrefs"):
                    if e[kind]:
                        for n in e[kind]:
                            if n["ref"] == ref:
                                body = n.get("note") or n.get("references")
                                print(f"   {tag}{'note' if kind=='notes' else 'xref'} {n.get('marker','')}: {body}")
            if len(trs) > 1: print()
if __name__ == "__main__":
    main()
