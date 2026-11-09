# Builds a paper PDF in the Editorial Serif style (Georgia body, Arial headings): pandoc -> XeLaTeX.
# Usage: python3 build_pdf_editorial.py paper.md out.pdf [workdir]
# Fonts load from the fonts/ folder beside this script, so nothing needs installing system-wide.
# Requires pandoc, XeLaTeX (TeX Live or MacTeX), and the Python package fontTools. See README.md.
import re, base64, subprocess, os, sys, shutil
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")  # all fonts the build needs live here
srcpath, outpdf = sys.argv[1], sys.argv[2]
import tempfile
D = (sys.argv[3] if len(sys.argv) > 3 else tempfile.mkdtemp(prefix="paperpdf-")) + "/"
os.makedirs(D, exist_ok=True)
src = open(srcpath, encoding="utf-8").read()

# 1. embedded images -> files
imgs = {}
for m in re.finditer(r"^\[(image\d+)\]: <data:image/png;base64,([^>]+)>", src, re.M):
    fn = D + m.group(1) + ".png"
    open(fn, "wb").write(base64.b64decode(m.group(2))); imgs[m.group(1)] = fn
src = re.sub(r"^\[image\d+\]: <data:image/png;base64,[^>]+>\n?", "", src, flags=re.M)

# 2. image + italic caption -> figure with bold label
def fig(m):
    cap = m.group(2).strip()
    lab, rest = re.match(r"(Figure \d+\.)\s*(.*)", cap, re.S).groups()
    return f"![**{lab}** {rest}]({imgs[m.group(1)]})\n"
src = re.sub(r"!\[\]\[(image\d+)\]\n\n\*(Figure \d+\..*?)\*\n", fig, src)


# --- line-breaking rule for titles and headings ---
# Text runs to the full measure and wraps only where it reaches the margin.
# If the last line would hold a single word, the word before it moves down with it.
from fontTools.ttLib import TTFont
MEASURE = 462  # 6.5in text width (468pt) less a small safety margin
_fonts = {}
def _w(s, fontfile, sz):
    if fontfile not in _fonts:
        f = TTFont(os.path.join(FONTS, fontfile)); _fonts[fontfile] = (f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm)
    cm, hm, upm = _fonts[fontfile]
    s = re.sub(r"[*\\\\]", "", s)
    return sum(hm[cm.get(ord(c), cm[ord("n")])][0] for c in s) * sz / upm
def margin_wrap(text, fontfile, sz, brk):
    ws = text.split(" "); lines = [[]]
    for w in ws:
        if lines[-1] and _w(" ".join(lines[-1] + [w]), fontfile, sz) > MEASURE: lines.append([])
        lines[-1].append(w)
    if len(lines) == 1: return text
    if len(lines[-1]) == 1 and len(lines[-2]) > 2: lines[-1].insert(0, lines[-2].pop())
    return brk.join(" ".join(l) for l in lines)

# 3. title block
head, rest = src.split("**Abstract:**", 1)
lines = [l for l in head.strip().split("\n") if l.strip()]
title = lines[0].lstrip("# ").strip(); subtitle = lines[1].lstrip("# ").strip()
author = lines[2].strip(); date = lines[3].strip()
def tex(s): return s.replace("&", "\\&").replace("'", "’")
titleblock = ("\\begin{titleblock}\n"
    f"{{\\titlefont {tex(margin_wrap(title, "Georgia.TTF", 26, "\\\\"))}\\par}}\n\\vspace{{11pt}}\n"
    f"{{\\subtitlefont {tex(margin_wrap(subtitle, "Arial.TTF", 14, "\\\\"))}\\par}}\n\\vspace{{17pt}}\n"
    f"{{\\authorfont {tex(author)}\\enspace·\\enspace {tex(date)}\\par}}\n"
    "\\end{titleblock}\n")
k = rest.index("\n# ")
abstract, body = rest[:k], rest[k:]
src = ("```{=latex}\n" + titleblock + "\\abstractlabel\n```\n\n" + abstract.strip() +
       "\n\n```{=latex}\n\\abstractend\n```\n" + body)
def heading(m):
    hashes, text = m.group(1), m.group(2).strip()
    if text.startswith("**") and text.endswith("**"): text = text[2:-2]
    sz = 15 if hashes == "#" else 12.25
    return f"{hashes} " + margin_wrap(text, "Arialbd.TTF", sz, "\\newline ")
src = re.sub(r"^(#{1,2}) (.+)$", heading, src, flags=re.M)
# bold-only paragraphs are run-in labels: set as a small Arial heading kept with what follows
src = re.sub(r"^\*\*([^*\n]+)\*\*$", lambda m: "```{=latex}\n\\runlabel{" + m.group(1) + "}\n```", src, flags=re.M)

# table column widths: size columns to their content so the table is as short as possible.
# No column is wider than its longest cell, none narrower than its longest word, and spare width
# goes, one character at a time, wherever it saves the most lines (so short reference columns stay
# narrow and the prose columns get the room).
import math
def fix_table(block):
    rows = [r for r in block.split("\n") if r.strip()]
    cells = [[re.sub(r"[*_\\\\]", "", c).strip() for c in r.strip().strip("|").split("|")] for r in rows]
    data = [c for i, c in enumerate(cells) if i != 1]
    n = len(cells[0]); TOTAL = 88
    L = [[len(r[j]) if j < len(r) else 0 for j in range(n)] for r in data]
    mx = [max(r[j] for r in L) for j in range(n)]
    lw = [max([len(x) for r in data if j < len(r) for x in r[j].split()] + [3]) for j in range(n)]
    # short columns (references, labels) stay on one line; mid-length ones wrap to two lines at most
    w = [mx[j] + 1 if mx[j] <= 16 else max(lw[j] + 1, min(math.ceil(mx[j] / 2) + 1, 22)) for j in range(n)]
    def cost(w):
        lines = [max(math.ceil(r[j] / (w[j] - 1)) if r[j] else 1 for j in range(n)) for r in L]
        frac = sum(max(r[j] / w[j] for j in range(n)) for r in L)
        return (sum(lines), frac)
    while sum(w) < TOTAL:
        best = None
        for j in range(n):
            if w[j] >= mx[j] + 1: continue
            w[j] += 1; c = cost(w); w[j] -= 1
            if best is None or c < best[0]: best = (c, j)
        if best is None: break
        w[best[1]] += 1
    if sum(w) < TOTAL:  # every cell already fits on one line: spread the leftover in proportion
        k = TOTAL / sum(w); w = [x * k for x in w]
    rows[1] = "| " + " | ".join(":" + "-" * max(3, round(w[j])) for j in range(n)) + " |"
    return "\n".join(rows)
out, buf = [], []
for line in src.split("\n"):
    if line.startswith("|"): buf.append(line); continue
    if buf: out.append(fix_table("\n".join(buf))); buf = []
    out.append(line)
if buf: out.append(fix_table("\n".join(buf)))
src = "\n".join(out)
open(D + "paper.md", "w", encoding="utf-8").write(src)

header = r"""
\usepackage{fontspec}
\setmainfont{Georgia}[Path=FONTDIR/, Extension=.TTF, UprightFont=Georgia, BoldFont=Georgiab, ItalicFont=Georgiai, BoldItalicFont=Georgiaz]
\setsansfont{Arial}[Path=FONTDIR/, Extension=.TTF, UprightFont=Arial, BoldFont=Arialbd, ItalicFont=Ariali, BoldItalicFont=Arialbi]
\newfontfamily\fbserif{DejaVuSerif}[Path=FONTDIR/, Extension=.ttf, UprightFont=DejaVuSerif, BoldFont=DejaVuSerif-Bold, ItalicFont=DejaVuSerif-Italic, BoldItalicFont=DejaVuSerif-BoldItalic, Scale=MatchLowercase]
\newfontfamily\fbsans{DejaVuSans}[Path=FONTDIR/, Extension=.ttf, UprightFont=DejaVuSans, BoldFont=DejaVuSans-Bold, ItalicFont=DejaVuSans-Oblique, BoldItalicFont=DejaVuSans-BoldOblique, Scale=MatchLowercase]
\usepackage{newunicodechar}
""" + "".join("\\newunicodechar{%s}{{\\fbserif %s}}\n" % (c, c) for c in "ʲʾʿᵉḥḪḫṢṣṯ") + r"""
\newunicodechar{ꜣ}{{\fbsans ꜣ}}
\newunicodechar{ꜥ}{{\fbsans ꜥ}}
\usepackage{microtype}
\usepackage{xcolor}
\definecolor{ink}{HTML}{202020}
\definecolor{second}{HTML}{555555}
\definecolor{rulegray}{HTML}{9A9A9A}
\color{ink}
\makeatletter
\renewcommand\normalsize{\@setfontsize\normalsize{11.5}{17}\abovedisplayskip 10pt\belowdisplayskip 10pt}
\renewcommand\small{\@setfontsize\small{9.75}{13.6}}
\renewcommand\footnotesize{\@setfontsize\footnotesize{9.75}{13.6}}
\makeatother
\usepackage{ragged2e}
\setlength{\parindent}{0pt}
\setlength{\parskip}{8.5pt plus 1pt}
\widowpenalty=10000 \clubpenalty=10000
\usepackage{needspace}
\usepackage{titlesec}
\titleformat{\section}[block]{\sffamily\bfseries\fontsize{15}{19.5}\selectfont\RaggedRight\hyphenpenalty=10000\exhyphenpenalty=10000}{}{0pt}{}
\titlespacing*{\section}{0pt}{18pt}{3pt}
\titleformat{\subsection}[block]{\sffamily\bfseries\fontsize{12.25}{16.5}\selectfont\RaggedRight\hyphenpenalty=10000\exhyphenpenalty=10000}{}{0pt}{}
\titlespacing*{\subsection}{0pt}{11pt}{0pt}
\newcommand{\titlefont}{\fontsize{26}{29.1}\selectfont\rmfamily}
\newcommand{\subtitlefont}{\fontsize{14}{19.6}\selectfont\sffamily\color{second}}
\newcommand{\authorfont}{\fontsize{9.5}{12}\selectfont\sffamily\color{second}}
\newenvironment{titleblock}{\RaggedRight\vspace*{-6pt}}{\par\vspace{26pt}}
\newcommand{\abstractlabel}{{\sffamily\bfseries\fontsize{10.5}{13}\selectfont Abstract\par}\vspace{-1.5pt}}
\newcommand{\runlabel}[1]{\par\needspace{4\baselineskip}\vspace{4pt}{\sffamily\bfseries\fontsize{11}{14}\selectfont #1\par}\nopagebreak\vspace{-3pt}}
\newcommand{\abstractend}{\par\vspace{14pt}}
\renewenvironment{quote}{\list{}{\leftmargin=0.22in\rightmargin=0.22in\topsep=6pt\parsep=8.5pt}\item\relax}{\endlist}
\usepackage[labelformat=empty,font={sf,small},justification=RaggedRight,singlelinecheck=false,skip=7pt]{caption}
\usepackage{float}
\floatplacement{figure}{H}
\usepackage{booktabs,longtable,colortbl}
\setlength{\heavyrulewidth}{0.6pt}\setlength{\lightrulewidth}{0.4pt}
\arrayrulecolor{rulegray}
\setlength{\aboverulesep}{3pt}\setlength{\belowrulesep}{3pt}
\usepackage{etoolbox}
\AtBeginEnvironment{longtable}{\small}
\renewcommand{\arraystretch}{1.15}
\setlength{\LTpre}{6pt}\setlength{\LTpost}{6pt}
\makeatletter
\renewcommand\footnoterule{\kern-3pt{\color{rulegray}\hrule width 0.28\columnwidth height 0.4pt}\kern 8.5pt}
\renewcommand\@makefntext[1]{\RaggedRight\setlength{\leftskip}{1.7em}\setlength{\parindent}{0pt}\noindent\llap{\makebox[1.7em][l]{\@thefnmark.}}#1}
\makeatother
\setlength{\footnotesep}{14.6pt}\interfootnotelinepenalty=0
\setlength{\skip\footins}{16pt plus 4pt}
\usepackage{fancyhdr}
\pagestyle{fancy}\fancyhf{}\renewcommand{\headrulewidth}{0pt}
\fancyfoot[C]{\sffamily\fontsize{9}{11}\selectfont\color{second}\thepage}
\fancypagestyle{plain}{\fancyhf{}\fancyfoot[C]{\sffamily\fontsize{9}{11}\selectfont\color{second}\thepage}}
\setlength{\footskip}{30pt}
\usepackage{xurl}
\AtBeginDocument{\RaggedRight\normalsize\hyphenpenalty=10000}
\emergencystretch=2em
\frenchspacing
"""
open(D + "header.tex", "w").write(header.replace("FONTDIR", FONTS))
cmd = ["pandoc", D + "paper.md", "-f", "markdown", "-s", "-o", D + "paper.tex", "-H", D + "header.tex",
       "-V", "papersize=letter", "-V", "geometry:margin=1in", "-V", "fontsize=11pt",
       "-V", "documentclass=article", "-V", "fontfamily=fontspec", "--resource-path", D]
r = subprocess.run(cmd, capture_output=True, text=True); print("pandoc", r.returncode, r.stderr[-800:])
t = open(D + "paper.tex", encoding="utf-8").read()
# table header cells in Arial bold
def hdr(m): return m.group(0).replace("\\raggedright\n", "\\raggedright\\sffamily\\bfseries\n")
t = re.sub(r"\\toprule.*?\\midrule", hdr, t, flags=re.S)
# table column widths: let tables span the column without edge @{} trims
open(D + "paper.tex", "w", encoding="utf-8").write(t)
for _ in range(2):
    r = subprocess.run(["xelatex", "-interaction=nonstopmode", "paper.tex"], cwd=D, capture_output=True, text=True)
print("xelatex", r.returncode, [l for l in r.stdout.split("\n") if l.startswith("!")][:5])
shutil.copy(D + "paper.pdf", outpdf)
