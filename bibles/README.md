# Local Bible texts

Two translations, stored one verse per line so any passage can be looked up without a web search.

| Folder | Translation | Source | Status |
| :---- | :---- | :---- | :---- |
| `AAB/` | Accessible Ancients Bible | The USX files in [HelloAOLab/bible-translations](https://github.com/HelloAOLab/bible-translations) (`translations/AAB/`), built from `main` at v0.29 (PR #33, 22 November 2026) | Public domain. Rebuild when the AAB changes. |
| `NASB1995/` | New American Standard Bible 1995 | The Lockman Foundation master file `NASB95bn-num06-10-25.txt` (text with footnotes and cross-references), kept in `NASB1995/source/` | Copyright The Lockman Foundation, marked "Not for public distribution." Kept out of git; never publish or share these files. |

## Looking up a passage

```
python3 bible.py "2 Sam 15:1-6"                    # AAB is the default
python3 bible.py -t NASB1995 "Ezek 28:12-17"
python3 bible.py -t AAB,NASB1995 "Job 31:33"       # both, verse by verse
python3 bible.py -t NASB1995 --marked "Gen 3:1"    # NASB italics (supplied words) as {braces}
python3 bible.py --notes --headings "Ps 3"         # footnotes, section headings, psalm titles
python3 bible.py -t NASB1995 --xrefs "2 Sam 18:9"  # NASB cross-references
python3 bible.py --search "stole the hearts"       # phrase search
```

References take a full book name, a common abbreviation, or the USFM code (`2SA`): `Book C:V`, `Book C:V-V`, `Book C:V-C:V`, a whole chapter (`Ps 3`), or several separated by `;`. One-chapter books take the verse alone (`Jude 9`).

## The files

Every file is tab-separated with a header row. The `ref` column is `USFM C:V` (`2SA 15:6`), the same book codes Seed Bible links use, so a plain search works too: `grep -P "^2SA 15:6\t" AAB/AAB.tsv`.

- `AAB.tsv`: ref, text. `AAB-footnotes.tsv`: ref, note. `AAB-headings.tsv`: the heading or psalm title that stands before a verse.
- `NASB1995.tsv`: ref, text, text_marked (the same text with the NASB's italic supplied words in `{braces}`). `NASB1995-footnotes.tsv`: ref, marker, note ("Lit", "Or" readings). `NASB1995-crossrefs.tsv`: ref, marker, references. `NASB1995-headings.tsv`: headings and psalm titles, with any note on them.

Psalm titles are not numbered verses in either file; they sit in the headings file before verse 1. The NASB's bracketed verses (Acts 8:37, Romans 16:24) keep their brackets.

## Rebuilding

`build/usx_to_tsv.py` regenerates the AAB files from the USX in a clone of the translations repository. The Free Use Bible API can lag behind a merge, so build from the repository:

```
git clone https://github.com/HelloAOLab/bible-translations.git /tmp/bt
python3 build/usx_to_tsv.py /tmp/bt/translations/AAB AAB
```

`build/convert.py` regenerates every TSV from the NASB master file and the AAB `complete.json`:

```
python3 build/convert.py . NASB1995/source/NASB95bn-num06-10-25.txt <path to AAB complete.json>
```
