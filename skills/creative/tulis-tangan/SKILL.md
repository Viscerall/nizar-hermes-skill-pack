---
name: tulis-tangan
description: Use when the user asks for a document, presentation, PDF, DOCX, PPTX, poster, infographic, note, HTML or SVG that must render in Nizar's custom handwritten font (Nizar Hand), or says "pakai font saya", "tulis-tangan", "font tulisan tangan". Embeds the font so output keeps it everywhere.
---

# tulis-tangan — Nizar Hand custom typography

Every visual deliverable made with this skill renders in **Nizar Hand**, a
single-weight handwritten TrueType face. The font travels inside the output
file, so the recipient sees handwriting even without installing anything.

## When to activate

Activate when the requested output has visual typography and Nizar asked for
his font, or when a produced artifact is clearly meant to look hand-made:

- PDF, DOCX, PPTX, HTML, SVG, poster, infographic, handwritten notes
- "pakai font saya", "gunakan skill tulis-tangan", "buat pakai tulisan tangan"

**Do not activate** for ordinary chat replies, code, data analysis, plain
Markdown, or anything the user will paste into a system that overrides fonts.
Mentioning the font in conversation costs nothing; rendering a whole document
to answer a yes/no question is wasteful.

## Hard facts about this font

Verified by `python scripts/font_check.py`:

| Property | Value |
|---|---|
| Family name | `Nizar Hand` |
| Weight | **Regular 400 only** |
| Italic / bold / medium / semibold | **none exist** |
| Format | TTF only (no OTF, WOFF, variable axes) |
| unitsPerEm | 1000 |
| Mapped codepoints | 327 in the PUA-patched font (104 in the original cmap) |
| Alternate glyphs | 119 via GSUB `calt` |

**Do not fake bold or italic.** `font-weight: bold`, `<b>`, or Word's
bold button will smear a thin pen stroke into mud. Convey emphasis with
size, color, underline, or spacing instead.

**Missing characters — exactly these six ASCII:** `#`, `$`, `@`, `\\`, `^`, `` ` ``.
Everything else in printable ASCII is present, including capitals `T`, `B`,
`H`, `I`, `L`, `O`, `Q`, `R`, `X`, `Z` and lowercase `q`, `x`. Verify with
`python scripts/font_check.py` rather than assuming — the earlier claim that
whole capitals were absent was wrong and caused wasted rewrites.

**Non-ASCII: substitute words, do not pass the character.** Greek/sub-script
notation (`α`, `µ`, `Σ`, `²`, `√`) exists as isolated glyphs but is
unreliable in body text. Write `alfa`, `mu`, `sigma`, `kuadrat`, `akar`
instead, and keep numerals untouched. Never silently drop the symbol —
readers must still get the mathematics.

`calt` cycling is what makes the same letter look different each time.
Word, PowerPoint and browsers apply it automatically. **PDF builders and
vector exporters do not** — that is why this skill ships a shaper.

## Workflow

1. **Confirm intent** — is this a real visual artifact, or a chat reply?
2. **Check the font** — `python scripts/font_check.py`. If the family name or
   alternate count changed, stop and tell Nizar.
3. **Pick the format** using the capability table below.
4. **Generate** with `scripts/embed_font.py`.
5. **Verify** — the output path, byte size, and for PDF the embedded font
   name via the check in "Verification". Never report success without it.

## Format capability table

Honest limits, measured in this environment:

| Format | Command | Font really embedded? | Notes |
|---|---|---|---|
| PDF | `pdf` | **Yes** — fpdf2 subset, verified | Best fidelity. Uses the `calt` shaper. **fpdf2 only** — see warning below. |
| HTML | `html` | **Yes** — base64 `@font-face` | Single self-contained file. |
| SVG | `svg --paths` | **Yes** — baked outlines | Most portable; no font needed at all. |
| SVG | `svg` | Yes — base64 in `<style>` | Some viewers ignore `@font-face`; prefer `--paths` for delivery. |
| DOCX | `docx` | Yes — OOXML `odttf` | Word honors it. **Google Docs and LibreOffice ignore it.** |
| PPTX | `pptx` | Yes — `embeddedFontLst` | PowerPoint honors it. Google Slides ignores it. |

If the output must survive Google Docs or LibreOffice, deliver **PDF** or
**SVG with `--paths`** instead.

## Usage

```bash
cd "$LOCALAPPDATA/hermes/skills/creative/tulis-tangan"

python scripts/font_check.py                      # health check

python scripts/embed_font.py pdf "Teks di sini" out.pdf --title "Judul"
python scripts/embed_font.py pdf "" specimen.pdf --sample    # full specimen
python scripts/embed_font.py docx "Teks" out.docx --title "Judul"
python scripts/embed_font.py pptx "x" out.pptx --sample
python scripts/embed_font.py html "Teks" out.html
python scripts/embed_font.py svg "Teks" out.svg --paths
```

`--size` sets body size in points (default 20). `--no-embed` names the font
without packing it — only for sharing with someone who has it installed.

**For real documents, do not pass long prose on the command line.** Import
the builder from Python instead and pass `blocks = [(heading, body), ...]`.
An empty heading renders the body alone; an empty body renders a heading
with a blank line after it.

```python
import sys; sys.path.insert(0, r"<skill>/scripts")
from embed_font import HandFont, resolve_font, build_pdf_fpdf

hf = HandFont(resolve_font())
build_pdf_fpdf(hf, "report.pdf", title="Laporan", size=18,
               blocks=[("Bagian 1", "Isi paragraf pertama."),
                       ("Bagian 2", "Isi paragraf kedua.")])
```

`build_pdf_fpdf` handles pagination, A4, and margins itself. Prefer it over
`build_pdf` (ReportLab) in every case.

## Typography rules

Read `assets/typography-reference.pdf` for the intended visual reference.
Practical rules distilled from it:

- **Body size** 18–22 pt. Below 16 pt the thin strokes break up on screen.
- **Line height** 1.4–1.5×. Handwriting needs more air than a text face.
- **Line length** max ~46em. Longer lines tire the eye at this weight.
- **One weight only** — build hierarchy from size steps, not weight:
  title ≈ 1.5× body, subhead ≈ 1.2×, caption ≈ 0.72×.
- **Color** keep near-black (`#14213d` works well) on light paper. Skip pure
  black on pure white; the contrast is harsher than the font deserves.
- **Never use for** dense tables, small footnotes, legal fine print, or
  anything below 14 pt.

## Verification

```bash
python -c "
import pymupdf; d=pymupdf.open('out.pdf')
print([f[3] for f in d[0].get_fonts(full=True)])"
```

Expect `MPDFAA+NizarHand` and **nothing else**. A `Helvetica` entry means a
fallback path was used and some text will be wrong. Note that a correct
font name alone does **not** prove the glyphs render — see below.

**Always render page 1 to PNG and look at it before delivering.** The font
name can be embedded perfectly while every glyph is a tofu box; only pixels
reveal that. `p.get_pixmap(dpi=110).save("p1.png")` then inspect the image.

For DOCX/PPTX:
```bash
python -c "
import zipfile,sys; z=zipfile.ZipFile(sys.argv[1])
print([n for n in z.namelist() if 'font' in n.lower()])" out.docx
```
Expect `word/fonts/font1.odttf` or `ppt/fonts/font1.fntdata`.

## Files

```
SKILL.md                          this file
assets/fonts/NizarHand.ttf        the font (original, unmodified)
assets/typography-reference.pdf   Nizar's visual reference
assets/potongan_huruf/            1047 source PNG glyph cutouts
references/README.txt             Nizar's original install notes
scripts/font_check.py             verifies the font file
scripts/embed_font.py             per-format embedder + calt shaper
```

## Common mistakes

| Mistake | Consequence |
|---|---|
| Generating PDFs with ReportLab | **Tofu everywhere.** ReportLab's TTF subsetter drops the PUA cmap, so every shifted glyph loses its mapping while the font still *looks* correctly embedded. Use `build_pdf_fpdf`. |
| Trusting `get_fonts()` alone | Reports a clean embedded font even when every character renders as a box. Render a PNG and look. |
| Assuming capitals/`q`/`x` are missing | They exist. Run `font_check.py` instead of rewriting the copy. |
| Passing `α`, `µ`, `Σ`, `²`, `√` through raw | Unreliable in body text — spell them out. |
| Using `font-weight: bold` for emphasis | smeared, illegible strokes |
| Delivering DOCX to a Google Docs user | silent fallback to Times |
| Forgetting `--paths` on an SVG meant for email | font sometimes not loaded |
| Long prose on the CLI | shell quoting breaks the text — use the Python API |

## Converting someone else's PDF

When asked to re-typeset an existing PDF in this font:

1. Extract with `pymupdf`: `page.get_text()` per page.
2. **Reconstruct the structure** — the extracted text flattens tables and
   formulas into broken lines. Rebuild them as `(heading, body)` blocks
   rather than pasting raw extraction.
3. **Preserve the content exactly.** Numbers, computed values, and
   conclusions stay byte-identical. Only notation is rewritten (`α` → alfa).
   Never "fix" the author's arithmetic while reformatting.
4. Render and read the page images before delivering.
