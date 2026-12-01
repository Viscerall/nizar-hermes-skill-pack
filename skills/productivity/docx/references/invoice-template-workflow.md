# Docx Template-Based Invoice Generation

## When to Use
- User has a `.docx` invoice template with placeholders
- Need to duplicate and fill with dynamic data (items, prices, dates, invoice numbers)
- Output must remain a valid `.docx` for further editing in Word

## Template Structure (what to expect)

Typical invoice template has:
- **Header paragraphs**: company name, address, invoice number, date
- **BILL TO / PAYABLE TO table**: 2 columns, 1 row with multi-line cells
- **Items table**: headers `ITEM | PRICE PER ITEM | QUANTITY | AMOUNT`, followed by data rows
- **Shipping row**: often a row with only AMOUNT filled
- **Summary tables**: Subtotal, Total Due (separate small tables)

## Procedure

1. **Read template structure first**
   ```python
   from docx import Document
   doc = Document(template_path)
   for i, p in enumerate(doc.paragraphs):
       if p.text.strip(): print(f'{i}: {p.text}')
   for t_idx, table in enumerate(doc.tables):
       print(f'Table {t_idx}:')
       for r_idx, row in enumerate(table.rows):
           print(f'  Row {r_idx}: {[cell.text for cell in row.cells]}')
   ```

2. **Identify mutable elements**
   - Paragraph indices for invoice #, date
   - Table indices and row/col positions for items, shipping, totals

3. **Duplicate template**
   ```python
   doc = Document(template_path)  # loads fresh copy
   ```

4. **Update header paragraphs**
   ```python
   doc.paragraphs[invoice_num_idx].text = f'Invoice #{new_num}'
   doc.paragraphs[date_idx].text = new_date
   ```

5. **Update items table**
   - Modify existing rows for first N items
   - `doc.tables[items_table_idx].add_row()` for additional items
   - Copy shipping row content down, then update
   ```python
   # Update existing row
   row = doc.tables[items_table_idx].rows[item_row_idx]
   row.cells[0].text = item_name
   row.cells[1].text = f'Rp {price:,}'.replace(',', '.')
   row.cells[2].text = f'  {qty}'
   row.cells[3].text = f'Rp {price*qty:,}'.replace(',', '.')
   
   # Add new row for next item
   new_row = doc.tables[items_table_idx].add_row()
   # Move shipping row down by copying content
   ```

6. **Recalculate totals**
   ```python
   subtotal = sum(item_price * item_qty for items) + shipping
   doc.tables[subtotal_table_idx].rows[0].cells[1].text = f'Rp {subtotal:,}'.replace(',', '.')
   doc.tables[total_table_idx].rows[0].cells[1].text = f'Rp {subtotal:,}'.replace(',', '.')
   ```

7. **Save with incremented filename**
   ```python
   doc.save(output_path)
   ```

## Pitfalls

- **Run fragmentation** — Word splits text into multiple `w:r` runs. Direct `.text =` replacement works for paragraphs but may lose formatting. For tables, `.cells[].text =` replaces entire cell content (OK for invoices).
- **Table row insertion shifts indices** — `add_row()` appends at end. If shipping row must stay last, insert new rows before it by copying shipping content to new last row, then updating the previous row.
- **Currency formatting** — Indonesian format uses `.` as thousands separator: `Rp 45.000`. Use `.replace(',', '.')` after Python's `:,` formatting.
- **Invoice number increment** — Parse last invoice file in folder: `INV-006NI26` → `006` → `007` → `INV-007NI26`.
- **Date format** — Use `10 October 2026` or `10/10/2026` consistently with template.

## Verification

- Re-open output with `Document()` and verify all paragraphs/tables
- Check `docx_validate.py output.docx` passes
- Open in Word — verify formatting preserved

## Example: This Session's Workflow

Template: `INV-006NI26.docx` → Output: `INV-007NI26.docx`
- Items: Ubi Ungu (3kg @ 45k), Ubi Ase (5kg @ 60k), Shipping 50k
- Subtotal: 485,000
- Date: 10 October 2026
- Invoice #: INV-007/NI26

## Environment-Specific Notes (Nizar's Setup)

**Template location:** `C:/Users/nizar/OneDrive/Desktop/databse nofo/invoice/INV-006NI26.docx`
**Output folder:** Same folder (`Lunas/` subfolder has PDFs of past invoices)

**Invoice numbering pattern:** `INV-{3-digit}NI26` (e.g., INV-006NI26, INV-007NI26)
- Last invoice in `Lunas/`: INV-006NI26.pdf → next is INV-007NI26
- Parse with regex: `INV-(\d{3})NI26`

**Airtable integration (optional):**
- Connector available: `manage_connections(action="connect", connectors=["airtable"])`
- After auth, use `connectors__airtable__GET_BASE_SCHEMA` to discover base/table IDs
- Can create records for invoice tracking: client, items, amounts, status (Lunas/Belum Lunas)
- Base ID format: `appXXXXXXXXXXXXXX` (from Airtable URL)

**Python environment:** Uses `py -3.13` (Windows Python 3.13). `python-docx` installed via `py -3.13 -m pip install python-docx`.