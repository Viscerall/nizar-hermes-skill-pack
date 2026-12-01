# OMML equations — native Word math from python-docx

Deep reference for embedding real equations (fractions, subscripts,
superscripts, radicals, Greek) in a generated `.docx`. Read this when a
document needs math that must stay editable and render correctly in Word
and in Word's PDF export. Everyday use only needs SKILL.md.

## Why not plain text

Writing formulas as linear text (`Pi = 1 / (1 + e^−(β0 + β1X1i + …))`)
survives text extraction but renders flat: no fraction bar, no raised
exponent, `X1i` reads as "X one i". Reviewers read it as broken. OMML
(`m:oMath`) gives Word-native math that prints identically to LaTeX for
the constructs below, needs no external TeX toolchain, and stays
editable in Word.

Only reach for LaTeX-to-image when the construct has no OMML equivalent
(matrix with unusual delimiters, heavy `align` layouts, chemistry) —
images are not editable and break text search.

## Minimal working recipe

`python-docx` has no math API. Append parsed OMML into the paragraph's
`w:p` element — lxml ships with python-docx, so no extra dependency:

```python
from lxml import etree

NS = ('xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math" '
      'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"')

def add_equation(paragraph, inner_omml):
    om = f'<m:oMath {NS}>{inner_omml}</m:oMath>'
    paragraph._p.append(etree.fromstring(om))
```

`inner_omml` is a sequence of `m:r` / `m:sSub` / `m:sSup` / `m:f`
elements. Each text chunk needs its own `m:r`:

```xml
<m:r><m:t>= </m:t></m:r>
```

## Constructs

| Need | Element | Skeleton |
| --- | --- | --- |
| fraction | `m:f` | `<m:f><m:fPr/><m:num>…</m:num><m:den>…</m:den></m:f>` |
| subscript | `m:sSub` | `<m:sSub><m:sSubPr/><m:e>base</m:e><m:sub>idx</m:sub></m:sSub>` |
| superscript | `m:sSup` | `<m:sSup><m:sSupPr/><m:e>base</m:e><m:sup>exp</m:sup></m:sSup>` |
| plain text | `m:r` | `<m:r><m:t>text</m:t></m:r>` |

Sub- and superscript nest freely under `m:e` / `m:num` / `m:den` to any
depth. Nesting `m:sSup` inside `m:e` of an `m:sSub` gives `X` with both
an upper and a lower index; for a plain combined index keep it in one
`m:sub` run (`<m:sub><m:r><m:t>1i</m:t></m:r></m:sub>`), which reads
better than two stacked levels.

### Worked example — logit function

```python
def eq_logit():
    return (
        '<m:r><m:t>P</m:t></m:r>'
        '<m:sSub><m:sSubPr/><m:e><m:r><m:t>i</m:t></m:r></m:e>'
        '<m:sub><m:r><m:t>i</m:t></m:r></m:sub></m:sSub>'
        '<m:r><m:t> = </m:t></m:r>'
        '<m:f><m:fPr/><m:num><m:r><m:t>1</m:t></m:r></m:num>'
        '<m:den><m:r><m:t>1 + </m:t></m:r>'
        '<m:sSup><m:sSupPr/><m:e><m:r><m:t>e</m:t></m:r></m:e>'
        '<m:sup><m:r><m:t>−(β0 + β1X1i + …)</m:t></m:r></m:sup></m:sSup>'
        '</m:den></m:f>'
    )
```

Greek letters, `−` (U+2212), `×`, `Σ`, `√` can be typed directly into
`m:t` — no entity escaping, and no `xml:space` attribute needed unless
the text itself begins or ends with a space.

## Common pitfalls

- **`docx_create.py` styles must be a list of dicts, not a name→dict object.** The script iterates `styles` and calls `s["name"]`; a JSON object keyed by style name crashes with `TypeError: string indices must be integers`. Spec shape is `"styles": [{"name": "MyStyle", "base": "Normal", "font": "Arial", "size_pt": 12, "bold": true, "color": "1F4E79"}]`.
- **`python3` is NOT on PATH on this host** — always invoke scripts with `python` (Python 3.14.7). `python3` exits 127.
- **`m:t` must not contain raw `<`, `>`, `&`.** Wrap the construction in
  prose that avoids them, or escape. A parse error here surfaces as
  lxml `XMLSyntaxError` at build time.
- **One `m:r` per text run.** Putting a whole formula in a single `m:r`
  is legal but produces one unbreakable glyph run — Word cannot italicise
  variables or insert line breaks. Split at least at operators.
- **Display vs inline.** Appending a bare `m:oMath` yields *inline* math
  that flows and justifies with the paragraph. Wrap in
  `<m:oMathPara><m:oMath>…</m:oMath></m:oMathPara>` for a centred
  display equation; for a numbered right-aligned equation instead use an
  inline `m:oMath` in a paragraph with a right tab stop, then a literal
  `(N)` run after a tab.
- **Equation numbers are ordinary runs.** `(1)`, `(2)` are not part of
  the math element — put them in a normal `w:r` so cross-references and
  find/replace still work.
- **Verify the math landed.** After saving, read `word/document.xml`
  from the zip and count `<m:oMath`, `<m:sSub>`, `<m:sSup>`, `<m:f>`.
  Counts of zero mean the XML was never appended (a common outcome when
  an earlier regex/trigger never matched).

## Replacing formula lines already in a text draft

Equations in a plain-text draft usually sit inside hard-wrapped prose
paragraphs, one formula per source line. Build an exact-match dict of the
formula *lines* and split the paragraph on single newlines, not on blank
lines:

```python
for line in paragraph.split('\n'):
    eq = EQ_LINES.get(re.sub(r'\s+', ' ', line.strip()))
    if eq:
        flush_text_buffer()
        add_equation(new_paragraph(), eq.builder())
    else:
        buffer.append(line)
```

Splitting on blank lines (`\n\n`) only finds the formula when it stands
alone, which is rare — it is usually the middle line of a wrapped
paragraph. A tolerant lookup on whitespace-collapsed text handles
trailing spaces and reflowed drafts.
