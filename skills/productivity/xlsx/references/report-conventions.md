# Tidy Report Workbook Conventions

For workbooks a human opens and reads — exports, weekly reports,
reconciliations. Those get opened on a phone as often as on a desktop,
so the layout has to survive a narrow viewport: no 20-column sheets, no
unbounded column widths, no guessing which number is money.

## Sheet layout

1. **Summary sheet first.** One sheet that answers "what am I looking
   at" before any raw rows: title, generation date, the filter/scope
   that produced the data, a few headline numbers, then an aggregate
   table (e.g. per account) with a bold TOTAL row.
2. **One sheet per record, after the summary.** Then detail sheets.
   A reader should learn the shape of the data without scrolling.
3. **Sanitise sheet names from record IDs.** Excel caps names at 31
   chars and rejects `[ ] : * ? / \` — `INV/006` must become `INV-006`.

## Cell styling

- **Title block:** A1 = report name, bold ~14pt in the accent colour;
  A2 = generation date (`dd Month yyyy`); A3 = the scope/filter line.
  Leave one blank row before the table starts.
- **Header row:** bold white text on a dark fill, centred, wrapped,
  thin border on every side. Freeze it (`freeze_panes`) so it stays
  visible while scrolling.
- **Data cells:** thin border on every side. Totals row bold with the
  same border.
- **Money:** `#,##0` format, right-aligned. Indonesian reports state
  whole rupiah, so drop the decimals rather than defaulting to
  `#,##0.00`.
- **Column widths:** derive from the longest cell value, clamped to
  roughly 12–40 chars — nothing cut off, nothing absurdly wide.

## Implementation

- Two routes. Author a JSON spec for `scripts/xlsx_create.py` when the
  layout is fixed (it supports `column_widths`, `freeze_panes`,
  `merges`, per-cell styles). Drive openpyxl directly when the layout
  is generated from data and the sheet count varies per run.
- When driving openpyxl directly, factor three small helpers — header
  row, data cell (`is_money` flag), auto width — and reuse them on
  every sheet. A new sheet then costs one loop, and the styling cannot
  drift between sheets.
- Emit each record's sheet as: title, subtitle, header row, one row per
  line item, then a bold TOTAL row reflecting the record's own totals
  (not a re-sum) so a mismatch is visible.

## File naming

`<Project>_<Scope>_<ISO date>.xlsx` — e.g. `AI_Acc_Weekly_2026-11-02.xlsx`.
Date it: recurring exports otherwise overwrite each other, and a dated
listing is readable without opening anything.
