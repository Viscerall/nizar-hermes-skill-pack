---
name: pdf
description: "PDF files: create, read, merge, fill, OCR, edit text."
version: 1.1.0
author: Nous Research
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [pdf, documents, forms, ocr, text-extraction, reportlab, pypdf, pdfplumber, pymupdf, marker]
    category: productivity
    related_skills: [docx, xlsx, powerpoint]
---

# PDF Skill

## Dokumen berisi rumus matematika → WAJIB LaTeX

Jika dokumen memuat persamaan, integral, pecahan, atau notasi matematika, **JANGAN pakai reportlab dan JANGAN tulis rumus sebagai teks/subskrip Unicode** (y₁, e⁻⁽ʸ¹⁺ʸ²⁾). Alasannya: font reportlab tidak punya glyph itu sehingga muncul kotak ■, dan rumus teks satu baris tidak terbaca.

Aturan:
1. Compile dengan `xelatex`, `pdflatex`, atau self-contained `tectonic` bila tersedia. Pilih satu engine dan jalankan ulang sampai semua referensi terselesaikan; rumus pakai mode matematika: `\frac`, `\int_{a}^{b}`, `y_1`, `e^{-(y_1+y_2)}`, `\left( \right)`, `P(A \mid B)`.
2. Langkah berurutan pakai `align*` (rata di =), hasil akhir pakai `\boxed{}`.
3. Soal di `tcolorbox` abu-abu muda, jawaban tepat di bawahnya, label (a), (b) tebal. Font min 11 pt, `\setlength{\jot}{6pt}`.
4. Jika engine LaTeX tidak tersedia, render tiap rumus sebagai PNG transparan dengan matplotlib mathtext, susun dokumen sebagai HTML (base64-embed gambar itu, pakai Unicode asli seperti `X&#772;`/μ/σ di teks), lalu cetak ke PDF dengan headless Chromium — **bukan ReportLab**, yang font intinya (Helvetica) tidak punya glyph sehingga muncul kotak ■. Resep lengkap: `references/html-math-pdf.md`.
5. Sebelum kirim: hitung ulang semua integral, probabilitas, dan hasil akhir secara independen; pastikan langkah konsisten dengan hasil, PDF marginal berjumlah 1, tidak ada ruas rumus berulang, dan ejaan benar. Lalu ubah setiap halaman menjadi PNG dan cek: tidak ada `■`, clipping, overlap, atau soal-jawaban yang terpisah.
6. Setelah verifikasi selesai, hapus file build sementara (`.aux`, `.log`, dan artefak engine lain) dari folder deliverable; kirim hanya PDF final.

Untuk lembar kerja matematika/probabilitas, ikuti resep rinci `references/latex-math-worksheets.md` setelah memverifikasi teks soal. Bila tidak ada engine LaTeX, pakai jalur HTML + headless Chromium di `references/html-math-pdf.md`.

Create PDFs from structured specs, build and fill AcroForm forms (with layout linting and visual overlays), extract text/tables/metadata, merge/split/rotate/watermark/stamp pages, export page images, manage metadata and attachments, and encrypt/decrypt — using pypdf, reportlab, and pdfplumber. Two absorbed capabilities live in references/ (read the matching file before those tasks):

- **Scanned/image-only PDFs and OCR** (pymupdf fast path, marker-pdf quality path, scripts/extract_pymupdf.py + scripts/extract_marker.py): `references/ocr-extraction.md`
- **Editing text inside an existing PDF via natural-language prompts** (nano-pdf CLI): `references/nano-pdf-editing.md`

## When to Use

- Generate a report, invoice, or multi-page document as PDF.
- Build a fillable AcroForm (text/checkbox/radio/dropdown) from a JSON spec, linting the layout first.
- Pull text, tables (JSON/CSV), metadata, or form-field values out of a PDF.
- Merge, split, rotate, extract page subsets, watermark, stamp text/images at coordinates, bookmark, or compress PDFs.
- Export pages as PNGs for visual review or for OCR hand-off; set/clear document metadata; add/extract file attachments.
- Fill or flatten AcroForm forms; encrypt or decrypt with passwords.
- NOT for scanned/image-only PDFs (use `references/ocr-extraction.md`) and NOT for pixel-perfect HTML-to-PDF rendering (use a headless browser).

## Prerequisites

- Python 3.10+ with `pypdf`, `reportlab`, `pdfplumber`:
  `python -m pip install pypdf reportlab pdfplumber`
- Optional, for page rasterization (`pdf_page_image.py`, overlay rendering): `python -m pip install pypdfium2`, or poppler's `pdftoppm` on PATH. Scripts fall back pypdfium2 → pdftoppm and report `{"rendered": false, "missing": [...]}` (exit 0) when neither exists.
- Each helper script checks imports lazily and prints an install hint if a dependency is missing.

## How to Run

All helpers live in `scripts/` and are argparse CLIs — run them with the `terminal` tool; every one supports `--help`. They read/write JSON strictly as UTF-8, print JSON results to stdout, and exit non-zero on failure.

```bash
python scripts/pdf_create.py spec.json -o out.pdf         # build PDF from JSON spec
python scripts/pdf_make_form.py formspec.json -o form.pdf # build fillable AcroForm from JSON spec
python scripts/pdf_form_layout.py formspec.json           # lint form layout BEFORE building
python scripts/pdf_form_layout.py formspec.json --render-overlay boxes.png [--pdf form.pdf]
python scripts/pdf_read.py doc.pdf --text                 # per-page text (JSON)
python scripts/pdf_read.py doc.pdf --tables --csv-dir t/  # tables to JSON + CSV files
python scripts/pdf_read.py doc.pdf --meta                 # metadata, page sizes, encrypted/scanned flags
python scripts/pdf_read.py form.pdf --fields              # form fields: name, type, value
python scripts/pdf_merge.py a.pdf b.pdf -o merged.pdf [--bookmarks]
python scripts/pdf_split.py doc.pdf --pages 1-3,7 -o part.pdf [--rotate 90]
python scripts/pdf_fill_form.py form.pdf --fields-json values.json -o filled.pdf [--flatten]
python scripts/pdf_secure.py doc.pdf --encrypt -o enc.pdf --user-password your-password
python scripts/pdf_secure.py enc.pdf --decrypt -o dec.pdf --password your-password
python scripts/pdf_watermark.py doc.pdf --stamp mark.pdf -o stamped.pdf [--under]
python scripts/pdf_stamp.py doc.pdf -o out.pdf --text "DRAFT" --x 150 --y 400 \
    --font-size 60 --rotation 45 --opacity 0.3 --color "#cc0000" [--pages 1-3]
python scripts/pdf_stamp.py doc.pdf -o out.pdf --image sig.png --x 400 --y 60 --width 120
python scripts/pdf_page_image.py doc.pdf --pages 1-3 --dpi 150 --out-dir imgs/
python scripts/pdf_meta.py doc.pdf --set-meta --title "T" --author "A" -o out.pdf
python scripts/pdf_meta.py doc.pdf --attach data.csv -o out.pdf
python scripts/pdf_meta.py doc.pdf --list-attachments | --extract-attachments dir/
```

## Quick Reference

| Task | Tool | Command / API |
|---|---|---|
| Create doc (headings, tables, images) | reportlab platypus | `pdf_create.py spec.json -o out.pdf` |
| Build fillable form | reportlab acroForm | `pdf_make_form.py formspec.json -o form.pdf` |
| Lint form layout / overlay image | pure python + PIL | `pdf_form_layout.py formspec.json [--render-overlay o.png]` |
| Per-page text | pdfplumber | `pdf_read.py f.pdf --text` |
| Tables → JSON/CSV | pdfplumber | `pdf_read.py f.pdf --tables` |
| Metadata / sizes / encrypted / scanned | pypdf + pdfplumber | `pdf_read.py f.pdf --meta` |
| Merge (+ outline) | pypdf | `pdf_merge.py a.pdf b.pdf -o m.pdf` |
| Split / extract / rotate | pypdf | `pdf_split.py f.pdf --pages 2-5 --rotate 90` |
| List / fill / flatten form | pypdf | `pdf_read.py --fields`, `pdf_fill_form.py` |
| Encrypt / decrypt (AES-256) | pypdf | `pdf_secure.py --encrypt/--decrypt` |
| Watermark / stamp PDF page | pypdf | `pdf_watermark.py f.pdf --stamp w.pdf` |
| Stamp text/image at coordinates | reportlab + pypdf | `pdf_stamp.py f.pdf --text "Sign here" --x 400 --y 60` |
| Pages → PNG (review / OCR hand-off) | pypdfium2 or pdftoppm | `pdf_page_image.py f.pdf --pages 1-3 --out-dir imgs/` |
| Set/clear metadata, attachments | pypdf | `pdf_meta.py --set-meta / --attach / --extract-attachments` |
| Compress content streams | pypdf | `pdf_split.py f.pdf --pages 1-N --compress` |

## Procedure

1. **Inspect first.** Run `pdf_read.py file.pdf --meta`. Check `encrypted` (if true, decrypt first with `pdf_secure.py --decrypt`) and `likely_scanned_pages`. If pages are image-only, export them with `pdf_page_image.py --pages <scanned> --dpi 300 --out-dir imgs/` and hand the PNGs to the `references/ocr-extraction.md` skill — do not report empty text as "no content".
2. **Create.** Prefer a native text layer over an image raster: a saved-PNG PDF reports every page as likely scanned and cannot be searched or copied. For a simple multi-section document, use `pdf_create.py spec.json -o out.pdf`. For math-heavy documents, use the LaTeX workflow above instead of ReportLab. For complex flowing non-math reports, hand-build a small ReportLab script with `SimpleDocTemplate` and `Paragraph` styles, then verify that `pdf_read.py out.pdf --text` extracts the expected headings. Use the PIL image path only when pixel layout genuinely matters.
3. **Extract.** Run `python scripts/pdf_read.py file.pdf --text` and parse the JSON object it returns: `page_count` is the count and `pages` is an ordered list of page-text strings (not a list of page dictionaries). For tables, `--tables` gives row arrays per page and can also emit CSV files. Inspect the top-level keys and value types before writing a parser, then check that `pages` is non-empty and spot-check a known heading. Read results with `read_file`; never eyeball a binary PDF directly.
4. **Manipulate.** `pdf_merge.py` concatenates and can add one bookmark per source file; `pdf_split.py` handles page ranges (1-based, e.g. `1-3,5,9-`), rotation in 90° steps, and `--compress`. Watermark by preparing a single-page stamp PDF (e.g. via `pdf_create.py`) and overlaying it with `pdf_watermark.py`; for one-liner stamps ("sign here", diagonal DRAFT, corner labels) use `pdf_stamp.py` with text or an image at explicit coordinates.
5. **Build forms.** Write one form-spec JSON (fields with `label_box`/`entry_box` in PDF points — see `references/forms.md`), lint it with `pdf_form_layout.py` and fix every reported problem, optionally review the `--render-overlay` PNG with `vision_analyze`, then build with `pdf_make_form.py` and confirm with `pdf_read.py --fields`.
6. **Fill forms.** List fields (`--fields`) to learn exact names and types, write a UTF-8 JSON of `{"FieldName": "value"}` with `write_file` (checkboxes accept `true`/`false`; radio/choice values must match the field's export options), then `pdf_fill_form.py`. Re-read with `--fields` to confirm values landed.
7. **Metadata & attachments.** `pdf_meta.py --set-meta` writes Title/Author/Subject/Keywords (DocInfo); `--clear-meta` drops them; `--attach`/`--list-attachments`/`--extract-attachments` round-trip embedded files.
8. **Secure.** Encrypt with distinct user/owner passwords and AES-256. To remove a password you know, `--decrypt` writes an unencrypted copy.
9. **Verify** (see below) before reporting success.

## Screenshot-Only Submission PDFs

For requests to combine supplied screenshots into one PDF without editing the images:

1. Use only images attached to the current request; do not select from a cache containing earlier unrelated conversation images. Enumerate the supplied files and inspect each screenshot to identify the relevant evidence and requested order. If there are extra attachments, exclude non-evidence images; ask only if the two required results cannot be identified confidently.
2. Keep source image bytes/pixels unchanged: do not crop, resize/recompress, annotate, add titles, or otherwise retouch. Create one page per screenshot, preserving its aspect ratio and fitting the complete image within the page (letterboxing is preferable to cropping). Embed the original image file directly when possible.
3. Name the output exactly `<NIM>_<NamaMahasiswa>_TugasOS.pdf` (or the user’s stated pattern), with actual verified identity values. Use a known NIM/name from user memory or the current conversation; never invent a plausible NIM or leave a placeholder in the deliverable. If a required value is unavailable, ask before creating the final named file.
4. Verify that the PDF opens, has exactly the intended number of pages in the requested order, and each page contains the matching original screenshot. Then provide the PDF as a native attachment/link; do not merely describe a local file path.

Pitfall: Do not treat every image in a persistent cache as an attachment to the current task; caches span conversations and can contain unrelated screenshots. Inspect and select the current request’s attachments first.

## Academic Worksheet Workflow

For assignments sourced from lecture PDFs or slide decks:

1. Download or read the source file and inspect it with `pdf_read.py ... --meta` and `pdf_read.py ... --text`; for Markdown/text supplied directly, preserve the source in a UTF-8 working file and inspect it before solving. If exercise pages have only a heading or missing text, render candidate pages with `pdf_page_image.py` and inspect the images or OCR them. Do not infer wording from a page number or assignment summary alone.
2. Transcribe and check every requested exercise before solving. Preserve numbering, symbols, conditions, decimal conventions, and subparts. Build a checklist and do not generate the final PDF until every item is accounted for.
3. Solve from the verified statements and independently check nontrivial algebra, integrals, normalization, marginal distributions, moments, and probabilities with a symbolic/numeric tool when practical. Compare the independent result against each displayed derivation before typesetting.
4. Build the deliverable with each item in this order: `Soal`, the exact problem statement, then `Jawaban` directly underneath. For math-heavy work, compile the LaTeX source with the selected engine and keep the source reproducible until all checks pass. Use the requested order, black text, minimum 11 pt, and legible equation spacing.
5. Render every final page—not only changed or representative pages—and inspect readability, page breaks, clipped equations, missing glyphs, overlaps, tcolorbox boundaries, and question-answer pairing. Re-extract text and verify that every requested exercise number and key final result appears exactly once.
6. Run a clean-build check for warnings and output artifacts, then remove `.aux`, `.log`, and other intermediate files only after the PDF and visual checks pass. If a tool-call budget or transient limit interrupts the workflow, report the last verified stage and do not imply that answers or a PDF exist until creation and verification have actually run.

For database-practicum worksheets that require screenshots of queries and results:

1. Read the assignment PDF and extract the exact question text before writing SQL; preserve the requested column names and semantics.
2. Execute every query against the target database first, using a non-paging terminal command such as `psql -P pager=off -P border=2 -v ON_ERROR_STOP=1`; capture stdout, row counts, and errors as evidence.
3. Prefer a real terminal GUI capture when the worksheet requires terminal evidence. Execute the SQL in an actual PowerShell window and capture that window with the computer-use/browser desktop tool; never synthesize a terminal screenshot with PIL, ReportLab, or a painted blue panel. Do not invent result rows. Zero-row results must still show column headers and an explicit empty result. Put a short plain-black answer line directly below each question and before its screenshot, including one brief reason when the result is empty.
4. For DDL or trigger demonstrations, make the setup idempotent (`CREATE OR REPLACE`, or `DROP ... IF EXISTS` where appropriate), verify the object exists, and test data-changing behavior inside `BEGIN ... ROLLBACK` so the worksheet does not alter the fixture database.
5. Build the PDF only after the database evidence exists. Keep the requested identity fields exact (for example, NIM versus NRP, date, and time) and match the reference document's page structure without silently substituting values.
6. Render every final page and inspect it at readable scale. If SQL or results are too small, enlarge the capture/font or allocate more page area; a screenshot being present is not enough if the syntax cannot be read. Fix text/image overlaps before delivery.

## Related worksheet sections

- **Academic problem-set worksheets** (exercise numbers in a lecture PDF, `Soal` then `Jawaban` layout): see the "Academic Worksheet Workflow" section above.
- **Database-practicum worksheets with query screenshots**: see "Academic SQL Worksheet Workflow" above.
- **Engineering/computing practicum reports** (OpenMP/parallel-programming or similar: markdown draft + source code + benchmark tables + real console screenshots → single multi-page PDF): see `references/engineering-practicum-report.md`.

## Pitfalls

- **Scanned PDFs**: empty `extract_text()` plus page images means there is no text layer. Route to `references/ocr-extraction.md`; do not fabricate text.
- **Flattening limits**: `pdf_fill_form.py --flatten` uses pypdf's flatten support, which converts widget appearances into page content. It is reliable for plain text fields and checkboxes but can drop or misrender exotic widgets (rich text, custom appearance streams, some radio groups). Verify the flattened output visually with `vision_analyze`; for bulletproof flattening use an external renderer (e.g. Ghostscript or `pdftoppm`+reassembly) as a fallback.
- **NeedAppearances**: after filling, viewers only render values if appearance streams exist. The fill script sets the AcroForm `NeedAppearances` flag so conforming viewers regenerate them; some minimal viewers ignore it — flatten if display fidelity matters.
- **Non-Latin form values**: values are stored correctly (UTF-16), but the field's default font may lack glyphs, so a viewer can show blanks even though the data round-trips. Verify with `--fields`, not just visually.
- **Compression expectations**: `--compress` only deflates content streams. Typical savings are 0–20%; it does nothing for PDFs dominated by images or already-compressed streams. It is not a substitute for image downsampling (Ghostscript territory).
- **Permission flags don't enforce**: owner-password permission bits (no-print, no-copy) are polite requests that viewers may honor; any library (including pypdf) can read and strip them. Only the user password actually gates content via encryption. Never present permission flags as security.
- **Table extraction is heuristic**: pdfplumber detects tables from ruling lines/word alignment; borderless or merged-cell tables may need `table_settings` tuning or manual cleanup.
- **CLI JSON shape**: `pdf_read.py --text` returns `{ "page_count": N, "pages": ["..."] }`; do not assume each page is an object with a `text` field, because that causes parsing failures after extraction has already succeeded.
- **Page indexing**: helper CLIs take 1-based pages; pypdf APIs are 0-based. The scripts convert — don't double-convert.
- **Rotated stamp text extraction**: pdfplumber's line grouping scrambles rotated glyphs (a 45° "DRAFT" extracts as stray letters); verify rotated stamps with `pypdf`'s `extract_text()` or a rendered image instead.
- **Radio groups**: reportlab needs ≥2 `radio()` widgets per group, fills need the slashed export value (`"/red"`), and flatten fidelity is worst for radios — see `references/forms.md`.
- **Metadata scope**: `pdf_meta.py` writes the classic DocInfo dictionary only; embedded XMP metadata (if any) is left untouched and may show different values in some viewers.
- **PDF/A is out of scope**: pypdf/reportlab cannot produce or validate conformant PDF/A. If archival conformance is required, run Ghostscript via the `terminal` tool (e.g. `gs -dPDFA=2 -dPDFACompatibilityPolicy=1 -sColorConversionStrategy=UseDeviceIndependentColor -sDEVICE=pdfwrite -o out.pdf in.pdf` with a suitable ICC profile) and validate with veraPDF — both are external installs, and the result still needs validation, not assumption.
- **Embedded raster screenshots dominate PDF size**: a 3-page PDF with a few full-page-resolution PNG screenshots can reach tens of megabytes while the layout is unchanged. Saving the same captures as JPEG (quality ~85) before `insert_image` typically cuts the file by 90%+ with no visible loss. Rebuild from the compressed assets rather than post-processing the saved PDF.
- **Plain-string table cells do not wrap**: in a `pdf_create.py` spec, a `{"type":"table"}` cell given as a bare string is drawn as one unwrapped line, so any cell wider than its column runs past the table and off the right margin — the last words vanish silently (no error, no warning). Keep each cell to roughly 35-45 characters and inspect the rendered page; when the text genuinely must be long, build that table in a custom ReportLab script with `Paragraph` cells and explicit `colWidths` instead of the JSON spec.
- **Named HTML entities can land as the wrong glyph**: with reportlab's core fonts `&mdash;`, `&middot;` and `&nbsp;` render correctly, but `&rarr;` came out as an `fi` ligature. Use ASCII (`->`) for arrows, and re-extract the finished PDF's text to confirm every entity produced the character you meant before sending.
- **Overlapping styled text in generated layouts**: inserting colored runs at hand-computed x-offsets to continue a sentence collides as soon as the preceding text length shifts. Keep identifiers and answer lines plain black unless color is explicitly requested, put styled identifiers on their own line, or measure the preceding run's width before placing the next one. Always render the page and check the styled region specifically, not just the overall page.
- **Redaction can erase nearby worksheet text**: restrict redaction rectangles to the exact span being replaced and render the whole affected page afterward. Re-extract the text and confirm every question number and heading is still present before delivering the PDF.
- **Punctuation and readability are requirements**: when the user requests plain answer lines, use ordinary commas and words instead of semicolons, middots, or decorative dashes. Keep answer text short enough to fit above the evidence image and verify it visually at readable scale.
- **Image capture resolution vs. page area**: shrinking a dense terminal capture into a small PDF rectangle makes it unreadable even though it is technically present. Split dense output across more images, raise the monospace font size in the capture, or reduce content per capture; then verify legibility with `vision_analyze` at a zoomed region.
- **Exercise pages with no extractable text**: a "SOAL LATIHAN" page can extract as a bare heading while the problems live in an image or vector layer. Render that page with `pdf_page_image.py` and read it visually; never guess the exercise numbers or wording from the assignment message.
- **Rotation must be a multiple of 90; encrypted inputs must be decrypted before any other operation.

## Verification

- After create/merge/split: `pdf_read.py out.pdf --meta` — confirm `page_count`, and per-page `rotation` when you rotated.
- After extraction: check the JSON is non-empty and spot-check a known string or cell.
- Form design loop: `pdf_form_layout.py spec.json` must exit 0; then `--render-overlay boxes.png --pdf form.pdf` and review the PNG with `vision_analyze` (red = entry boxes with field names, blue = label boxes) asking about overlaps, misalignment, and labels detached from their fields. Iterate spec → lint → overlay until clean.
- After building a form: `pdf_read.py form.pdf --fields` lists every spec field with the right type and options.
- After form fill: `pdf_read.py filled.pdf --fields` and compare values (exact match, including non-ASCII).
- After stamping: re-extract text (pypdf for rotated stamps) or render the page with `pdf_page_image.py` and inspect with `vision_analyze`.
- After metadata/attachment edits: `pdf_read.py --meta` / `pdf_meta.py --list-attachments`, and re-extract an attachment to byte-compare.
- After encrypt: `--meta` shows `"encrypted": true` and opening without a password fails; after decrypt, text extraction matches the original.
- For anything visual (watermarks, flattened forms), render and inspect with `vision_analyze`.
