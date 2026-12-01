# Building a DOCX on top of an institutional template

Deep reference for the case where a document must match an official
house style (university thesis, corporate report, government form) and
the institution publishes a `.dotx`/`.ott` template. Read this when the
user says "follow the template exactly" or rejects a previous attempt as
"not like the original". Everyday use only needs SKILL.md.

## Rule zero: the template's own XML is the spec

When a style guide delegates layout to a "supplement" or "template"
file, that file is the only authority. Do not infer margins, font sizes
or heading style from a rendered sample, from a blog post, or from a
sibling document's appearance — read the template's `document.xml`,
`styles.xml` and `sectPr`. Rebuilding from guessed values is what
produces the "looks nothing like the original" complaint, and it burns a
whole session.

Bind the real template as the base so every paragraph inherits genuine
named styles:

```python
from docx import Document
doc = Document('template.docx')
body = doc.element.body
sect = body.find(qn('w:sectPr'))
for el in list(body):
    if el is not sect:
        body.remove(el)   # strip sample prose, keep the last sectPr
```

Keep the final `w:sectPr` — it carries page size, margins, gutter and
header/footer references. Deleting it silently reverts to Letter paper
with 1-inch margins.

## A .dotx will not open with `Document()`

python-docx refuses templates by content type:

```
ValueError: file 'x.dotx' is not a Word file, content type is
'...wordprocessingml.template.main+xml'
```

Repackage the zip with the main content type swapped to the document
one. This preserves every style, numbering definition and theme part:

```python
import zipfile
with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as zout:
    for item in zin.infolist():
        data = zin.read(item.filename)
        if item.filename == '[Content_Types].xml':
            data = data.decode('utf8').replace(
                'wordprocessingml.template.main+xml',
                'wordprocessingml.document.main+xml').encode('utf8')
        zout.writestr(item, data)
```

Do NOT "convert" with LibreOffice or Word `SaveAs` for this — a round
trip through a renderer can rewrite style ids and numbering, and the
agents that follow will no longer match the template the user was told
to follow.

## Reading the spec out of the XML

Pull the values you actually need rather than eyeballing a screenshot:

- Page setup: `w:pgSz` (`w:w`, `w:h` in twips; A4 = 11906 x 16838) and
  `w:pgMar` (`top`, `right`, `bottom`, `left`, `gutter`).
- Body style: `w:sz` (half-points — 24 means 12pt), `w:jc` (justification),
  `w:spacing` (`line`/`lineRule`), `w:ind` (`firstLine`, `hanging`, `left`).
- Headings: each `w:style w:styleId="Heading1"` block, plus its `w:name`.
- Illustrations: the `Caption`-equivalent style, and any `w:numPr` link
  that makes heading numbers automatic.

Twips are 1/1440 inch, so `cm = twips / 1440 * 2.54`. Half-points are
`pt = w:sz / 2`.

## Boundary margins are usually gutter, not a bigger margin

A template reporting `left=3cm` plus `gutter=1cm` is NOT "left margin
4cm". It is a mirror-bound layout: odd (recto) pages push content to
3+1cm from the page edge, even (verso) pages to 3cm only. When measuring
a render, expect alternating left offsets and verify BOTH parities
before declaring a margin bug:

```python
for i, page in enumerate(pdf):
    xs = [b['bbox'][0] for b in page.get_text('dict')['blocks']]
    print(i+1, 'left_mm', min(xs)/72*25.4)   # alternates by parity
```

A single odd sample page showing 40mm is expected. Two consecutive
pages showing 40mm is a real defect.

## Verify by measuring the rendered PDF, not by looking at it

Screenshot review of a rendered page catches gross breakage but misses
sub-millimetre collisions — a caption overlapping the figure it labels
read as "fine" in a thumbnail. Extract geometry from the PDF text layer
instead and assert:

```python
import fitz
MM = 72 / 25.4
for blk in page.get_text('dict')['blocks']:
    kind = 'IMAGE' if blk['type'] == 1 else 'TEXT'
    print(kind, blk['bbox'][1]/MM, blk['bbox'][3]/MM)
```

Checks worth asserting every time:

- Exactly one font family across all spans (a stray `Calibri` means a
  paragraph missed its style).
- Font-size histogram matches the spec (e.g. 14pt headings, 12pt body,
  9pt captions) — count characters per size, not just presence.
- First text block's `y` on each page equals the top margin, so nothing
  is silently pinned to the header area.
- Caption `bbox.y0 >= image.bbox.y3` for below-figure captions, and
  `caption.y1 <= table.bbox.y0` for above-table captions. Overlap means
  the caption will visually collide.
- Body text that overflows to the next page starts mid-sentence: catch
  it by checking whether page N+1's first body block begins lowercase
  and page N's last block does not end in terminal punctuation.

## Tables: fixed layout without column collapse

Three failure modes cause institutional tables to render with wrapped
numbers, empty cells, or ignored widths — even when the builder code
looks correct:

1. **`tblW type="auto"` silently overrides `tblLayout=fixed`**
   Word ignores the fixed-layout flag when the table width is `auto`.
   You MUST set `tblW` to `dxa` with the EXACT SUM of all column widths
   in twips. Setting each cell's `tcW` is not enough — the table-level
   `tblW` controls whether Word honours fixed layout.

2. **Default cell margins eat column budget**
   The default `tblCellMar` left/right is ~108 twips (1.9 mm). For a
   narrow 6-column table this can push 9-digit numbers (`50.249.028`)
   to a second line. Reduce `tblCellMar` left/right to 42 twips
   (~0.7 mm) to reclaim ~1.3 mm per column.

3. **`style_cell` wiping `<w:t>` content**
   Iterating runs and clearing `rPr` without preserving `w:t` nodes
   produces visually empty cells. When styling cells programmatically,
   modify run properties IN PLACE:
   ```python
   for cell in row.cells:
       for para in cell.paragraphs:
           for run in para.runs:
               run.font.name = 'Times New Roman'
               run.font.size = Pt(12)
               run._r.rPr is not None or run._r.get_or_add_rPr()
               # ensure the existing w:t is NOT removed
   ```
   Or use `python-docx` high-level `cell.text = value` followed by
   run styling — the setter creates the `w:t` node.

For institutional templates requiring exact column reproduction:
- Compute each column width in cm, convert to dxa (twips), sum for
  `tblW`.
- Write `tcW` on EVERY cell in the first row (and subsequent rows
  if `trHeight` varies).
- Set `tblCellMar` left/right to 42 twips before populating data.
- Verify by rendering to PDF and measuring cell `bbox` width with
  `fitz` — the numeric column should equal the spec ±0.5 mm.

## Fitting body text to a fixed sample page

Do not slice text by character count to make a page break land
correctly — it cuts words mid-token and produces a page that reads as
corrupted. Compute the line capacity instead and snap the cut to the
last sentence boundary that fits:

```python
chars_per_line = usable_width_pt / (font_pt * 0.5)   # TNR avg advance ~0.5em
lines = usable_height_pt / leading_pt
budget = int(chars_per_line * lines)
cut = text.rfind('. ', 0, budget)
body = text[:cut + 1] if cut > 0 else text
```

Measure `usable_width` and `usable_height` from the section object so
the arithmetic tracks the template rather than hard-coded centimetres.

## Tables: horizontal rules only

Institutional styles typically want no vertical rules and no inner
horizontal rules, with a heavier rule above and below the header row and
one at the table foot. Clear every border first, then set only the edges
you want — setting `single` on `top` without clearing `insideV` leaves
invisible-but-present gridlines that PDF export may render:

```python
for edge in ('top','left','bottom','right','insideH','insideV'):
    el = OxmlElement(f'w:{edge}'); el.set(qn('w:val'), 'none')
    borders.append(el)
```

Repeat the header row across page breaks with `w:tblHeader` on the
first row's `trPr`, and zero out `space_before`/`space_after` plus
`first_line_indent` on every cell paragraph so the template's body
indent does not leak into cell text.

## Numbers, titles and terminator conventions

House styles differ on where the Roman numeral goes and whether a
caption ends in a period. Read two or three heading paragraphs from the
sample body and copy the convention exactly — `PENDAHULUAN` vs
`I PENDAHULUAN` vs `BAB I PENDAHULUAN` are all plausible, and only the
template decides. If the draft document disagrees with the template on
this point, surface the conflict to the user instead of silently
choosing; it is a content decision, not a formatting one.

Caption spacing conventions inside captions themselves ("Tabel 1 Judul"
with one space, no trailing period) must also be taken from the template
— do not normalise to whatever the source draft happens to use.

## Order of work that actually converges

1. Read template XML; write the numeric spec down before coding.
2. Repackage `.dotx` to `.docx`; bind as base; strip sample body.
3. Build a short sample (3-5 pages spanning the distinct element types:
   chapter opening, a table page, a figure page, a reference list page).
4. Render to PDF and measure geometry; assert the checklist above.
5. Report the spec table and the measured table, plus any unresolved
   defects, then wait for approval before building the full document.

Skipping step 3 and going straight to the full document means every
systematic error is multiplied by the page count before anyone sees it.
