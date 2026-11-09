# Paper PDF build (Editorial Serif style)

Everything needed to build Craig's papers as PDFs in the house style lives in this folder. The style rules themselves are in `wip/Craig_Bradley_Writing_Style.md`, Part III.3 ("PDF Typography," "Heading and title line breaks," and "Table column widths").

## Contents

- `build_pdf_editorial.py`: converts a paper's Markdown to PDF. It sets Georgia body text and Arial headings, breaks titles and headings at the margin (never leaving one word alone on the last line), sizes table columns to their content, and turns figure captions and bold-only labels into the house format.
- `fonts/`: every font the build uses, loaded directly from this folder.
  - Georgia and Arial (regular, bold, italic, bold italic) from Microsoft's Core Fonts for the Web.
  - DejaVu Serif and DejaVu Sans, used only for transliteration characters Georgia lacks (ʾ ʿ ḥ ṣ ḫ ṯ ᵉ ꜣ ꜥ). License: `fonts/DejaVu-LICENSE.txt`.
  - `fonts/installers/`: Microsoft's original self-extracting installers (`georgi32.exe`, `arial32.exe`), kept because Microsoft's license allows redistribution only in that original form.

## Run a build

```
python3 build_pdf_editorial.py path/to/paper.md path/to/output.pdf
```

The script needs three things on the machine that runs it:

1. **pandoc**: `brew install pandoc` on a Mac.
2. **XeLaTeX**: part of MacTeX (`brew install --cask mactex-no-gui`) or TeX Live.
3. **fontTools** for Python: `pip3 install fonttools`.

Claude's cloud workspace already has all three, so Claude can stage the paper and this folder and build there.

## Conventions the script expects in the Markdown

- Title block: `# Title`, `### Subtitle`, author line, date line, then `**Abstract:**`.
- Section headings `# **1\. Claim**`; subsection headings `## **1.1 Claim**`.
- Figures embedded as base64 PNG references (`![][image1]` with `[image1]: <data:image/png;base64,...>` at the end), each followed by an italic caption line starting `*Figure N.`.
- Footnotes as `[^n]`; pipe tables for all tables.
