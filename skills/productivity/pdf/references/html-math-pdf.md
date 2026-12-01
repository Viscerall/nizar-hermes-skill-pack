# HTML → PDF via headless Chromium (math fallback, no LaTeX engine)

Use this when a document contains equations but no LaTeX engine (`xelatex`/`pdflatex`/`tectonic`) is available. It produces correct Greek letters, fractions, and overbars — ReportLab does not.

## Why not ReportLab

ReportLab's base-14 fonts (Helvetica, Times) have no glyph for `X̄`, `x̄`, `μ`, `σ`, `≥`, `Φ`, or `χ`. Substituting them into a `Paragraph` yields empty/missing-glyph boxes (`■` in the render, `(cid:NNN)` in the extracted text). A headless browser uses the OS font stack and composes combining diacritics (`X` + U+0304) correctly.

## Recipe

1. Compute every statistic first with `numpy`/`scipy`/`pandas` and hold the numbers in variables. Never transcribe a value the layout will display — substitute the variable so prose and arithmetic cannot disagree.
2. Render plots with `matplotlib` (`Agg` backend), `fig.savefig(..., dpi=170, bbox_inches='tight')`.
3. Render each equation as its own transparent PNG with matplotlib **mathtext**:
   ```python
   # CONSISTENT SIZE: fixed canvas, NO bbox_inches, transparent bg, one shared (W,H) for every eq
   W, H = 11.5, 0.001
   fig = plt.figure(figsize=(W, H)); fig.patch.set_alpha(0)
   fig.text(0.02, 0.5, r'$\bar{X}\sim N(\mu,\frac{\sigma^2}{100})$', fontsize=21, va='center')
   fig.savefig(p, dpi=185, transparent=True)   # deliberately NOT bbox_inches='tight'
   ```
   Mathtext supports `\frac \sum \sqrt \bar{} \left \right \geq \leq \sim \Phi \chi \mu \sigma \qquad \Longrightarrow \mathrm{}`. It does **not** support `\text{}`, `\boxed{}`, `\begin{...}` environments, or most spacing macros — an unsupported command aborts with `Unknown symbol` at save time. Keep each strip short; split a long equation across two images instead of shrinking it.
4. Build an HTML file with the images embedded as base64 data URIs (`data:image/png;base64,...`) so the page is self-contained. Use real Unicode for inline symbols (`&mu;` `&sigma;&sup2;` `&ge;` `&Phi;`) and combining overbars in prose: `X&#772;` for X̄, `x&#772;` for x̄.
5. CSS essentials:
   ```css
   @page { size: A4; margin: 18mm; }
   body { font-family: 'DejaVu Sans','Segoe UI',Arial,sans-serif; font-size: 10.7pt; }
   .eq img, .histimg { max-width: 100%; height: auto; }   /* prevents right-margin clipping */
   .two { page-break-before: always; }
   ```
6. Print to PDF with the Chromium binary shipped in Hermes tools:
   ```bash
   chrome.exe --headless=new --disable-gpu --no-sandbox --hide-scrollbars \
     --no-pdf-header-footer --print-to-pdf="OUT.pdf" \
     "file:///C:/abs/path/to/tugas.html"
   ```
   `--no-pdf-header-footer` removes the browser's URL/date header; open the page from an absolute `file:///` forward-slash path.

## Pitfalls

- **Equations render at INCONSISTENT sizes.** `bbox_inches='tight'` crops each strip to its own glyph extent, so wide formulas come out bigger than short ones and the page looks ragged even though every image is the same dpi. Fix: use a FIXED canvas (`figsize=(W,0.001)`), save with `transparent=True` and NO `bbox_inches`, give every equation image the SAME HTML `<img width>` (or `max-width:100%`), and keep one shared `fontsize`/`dpi` across the whole doc. Same size + same width = uniform rendering.
- **Mathtext is a limited subset.** `\ge` is not a symbol — use `\geq` (likewise `\leq`, `\sim`). You cannot concatenate mathtext fragments (`r'$\bar{X}$' + r'$\sim N$'`); compose the full expression in ONE string. Unsupported commands (`\text{}`, `\boxed{}`, `\begin{}`) abort with `Unknown symbol` at save time.
- **Equation images clip off the right edge.** A mathtext strip saved at 180+ dpi is far wider than the text column, so every `\bar{x}`/variance expression loses its final digits unless the `<img>` has `max-width:100%`. Set it in CSS from the start; do not rely on eyeballing page 1.
- **ReportLab + Greek = boxes.** Do not "fix" a ReportLab math PDF by embedding matplotlib images into a `Paragraph`-based document; the surrounding Unicode prose symbols still drop. Go straight to the HTML + Chromium path.
- **Do not deliver without inspecting every page.** Render the whole page range with `pdf_page_image.py` and check each with `vision_analyze` for clipping, `■` boxes, and overlap. A first build that looks fine on page 1 can have the final digits of the key result cut off on page 2 — catching it after delivery costs the user a re-ask.
- **Combining overbar needs the browser, not the text layer.** Extracting text with `pdf_read.py --text` shows the overbar as a separate codepoint (or `(cid:...)` in a broken build); judge X̄/x̄ correctness from the rendered page, not the extracted string.
