# Academic Lab Report Generation from Screenshots & Evidence

This reference covers the workflow for generating LKP (lab practicum) reports and similar academic submissions where the deliverable is a PDF report built from:
- Structured text sections (identity, setup, procedure, results)
- Screenshots as evidence (CRUD operations, terminal output, UI states)
- Code snippets (connection config, key queries)

## Workflow Overview

1. **Collect & verify screenshots** — User provides screenshots; confirm all required evidence exists and is legible before building.
2. **Build DOCX spec (JSON)** — Use `docx_create.py` spec format with:
   - `styles` as an **array** of objects (not a dict) with keys: `name`, `base`, `font`, `size_pt`, `bold`, `italic`, `color` (hex without #)
   - `blocks` array with typed blocks: `heading`, `paragraph`, `bullet_list`, `numbered_list`, `table`, `image` (with `path`, `width_mm`, optional `caption` as separate paragraph block)
   - `footer_page_numbers: true` for page X of Y footer
3. **Generate DOCX** — `python scripts/docx_create.py spec.json out.docx`
4. **Convert to PDF** — Prefer `docx2pdf` (Windows/macOS with Word) or LibreOffice `soffice --headless --convert-to pdf`; verify conversion succeeded
5. **Verify PDF** — `pdf_read.py --meta` (page count), `pdf_read.py --text` (content extraction), `pdf_page_image.py` + `vision_analyze` for visual check of screenshot legibility
6. **Deliver both DOCX (editable) and PDF (submission)** — User QC's DOCX, final PDF is submitted

## DOCX Spec Gotchas (learned the hard way)

- **Styles must be array, not dict** — `docx_create.py` iterates `spec["styles"]` as list; dict causes `TypeError: string indices must be integers`
- **Style names must not conflict with built-ins** — `Caption` exists in default template; use `ReportCaption` or similar
- **Image captions are NOT a field on image block** — Add a separate `paragraph` block with `style: "Caption"` after each `image` block
- **Code blocks** — Use a monospace style (`font: "Consolas"`, `size_pt: 9`) via `paragraph` with `style` reference
- **Hex colors** — Strip leading `#` in spec; `RGBColor.from_string()` expects `RRGGBB`
- **Page size** — Use `"page": {"size": "A4", "margins_mm": {...}}` or explicit `width_mm`/`height_mm`

## Screenshot Handling

- **Verify existence & size** before building spec — `Path.exists()` and `stat().st_size > 0`
- **Width** — `width_mm: 160` works well for full-width screenshots on A4 with 25mm margins
- **Legibility check** — After PDF generation, render key pages with `pdf_page_image.py --dpi 100` and inspect with `vision_analyze`; confirm text in screenshots is readable (browser URL, form fields, table data, button labels)
- **Order** — Screenshots must appear in the same sequence as the CRUD operations they document (Create → Read → Update → Delete per table)

## PDF Conversion on This Environment

- LibreOffice (`soffice`) NOT installed
- `docx2pdf` works (uses MS Word COM automation); install via `pip install docx2pdf`
- Conversion takes ~20-30 seconds for a 9-page doc with 12 screenshots
- Output PDF ~900 KB for 9 pages with embedded PNGs

## Verification Checklist

- [ ] `pdf_read.py --meta` → `page_count` matches expected, `encrypted: false`
- [ ] `pdf_read.py --text` → All section headings, identity fields, code snippets extract correctly
- [ ] `pdf_page_image.py` on pages 1, 2, middle, last → `vision_analyze` confirms:
    - No clipping/overlap
    - Screenshots visible and legible (can read form inputs, table rows, button text)
    - Captions present under each screenshot
    - Page numbers in footer
- [ ] DOCX opens in Word without style errors

## LKP-Specific Structure (per KOM2206 LKP 12 module)

1. **Judul dan Identitas** — LKP number, NIM, nama, kelas, tanggal
2. **Setup Folder Project** — Lokasi htdocs, file list (index.php, db.php), screenshot folder
3. **Koneksi PHP ke PostgreSQL** — db.php content, success evidence
4. **CRUD Tabel stock** — Read, Create, Update, Delete each with form + table screenshots
5. **CRUD Tabel orders & order_items** — Create, Read, Update, Delete per table
6. **Tampilan Akhir** — Dashboard complete with final data summary
7. **Kesimpulan** — Technical summary

## File Naming Convention (User Preference)

- PDF: `KODE_MK_LKP##_Nama_NIM.pdf` → e.g. `KOM2206_LKP12_Nizar_Adi_Saputra_M0405251009.pdf`
- DOCX: Same base name, `.docx` extension
- Folder: `C:/Users/nizar/OneDrive/Desktop/Materi_Kuliah/KOM2206_Basis_Data/`

## Common Pitfalls

- **Building spec before verifying all screenshots exist** → missing images in output
- **Using dict for styles** → crashes `docx_create.py`
- **Assuming `Caption` style available** → conflicts with built-in, use unique name
- **Not checking PDF after conversion** → silent corruption or missing images
- **Submitting without user QC** → user explicitly wants to review/edit DOCX first
- **Forgetting `footer_page_numbers: true`** → missing page X of Y requirement

## Commands Reference

```bash
# 1. Create DOCX from spec
python C:/Users/nizar/AppData/Local/hermes/skills/productivity/docx/scripts/docx_create.py spec.json report.docx

# 2. Convert to PDF (docx2pdf)
python -c "import docx2pdf; docx2pdf.convert('report.docx', 'report.pdf')"

# 3. Verify PDF metadata
python C:/Users/nizar/AppData/Local/hermes/skills/productivity/pdf/scripts/pdf_read.py report.pdf --meta

# 4. Extract text for content check
python C:/Users/nizar/AppData/Local/hermes/skills/productivity/pdf/scripts/pdf_read.py report.pdf --text

# 5. Render pages for visual QA
python C:/Users/nizar/AppData/Local/hermes/skills/productivity/pdf/scripts/pdf_page_image.py report.pdf --pages 1,2,5,9 --dpi 100 --out-dir preview/
```