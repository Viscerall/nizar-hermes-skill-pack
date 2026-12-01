# -*- coding: utf-8 -*-
"""Markdown -> DOCX for LKP reports, with embedded screenshots.

Why this exists instead of a naive converter: a line containing '|' is NOT
a table. Data rows like '1 | Rina | NEW' appear throughout LKP answers.
A table only starts when the NEXT line matches the separator pattern
|---| (see is_table_sep). Getting this wrong renders 15 corrupt tables
and a PDF nobody can QC.

Inline image syntax: a standalone line  ![caption](img_abc123.jpg)
Image files are resolved against IMAGES_DIR.

Usage:
    python md2docx_images.py <input.md> <output.docx> [IMAGES_DIR]

Then export to PDF with Word COM:
    import win32com.client as win32
    word = win32.Dispatch("Word.Application"); word.Visible = False
    doc = word.Documents.Open(docx); doc.SaveAs(pdf, FileFormat=17)
    pages = doc.ComputeStatistics(2); doc.Close(); word.Quit()
"""
import os
import re
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

DEFAULT_IMAGES_DIR = r"C:\Users\nizar\AppData\Local\hermes\cache\images"
IMAGES_DIR = DEFAULT_IMAGES_DIR

INLINE_RE = re.compile(r"(\*\*.+?\*\*|(?<!\*)\*[^*\n]+?\*(?!\*)|`[^`\n]+?`)")
IMAGE_RE = re.compile(r"^!\[(.+?)\]\((img_\w+\.\w+)\)$")
SEPARATOR_RE = re.compile(r"^\|[\s:\-|]+\|$")


def is_table_sep(line):
    """True only for a markdown table separator row: |---|:--:|---|"""
    s = line.strip()
    return bool(SEPARATOR_RE.fullmatch(s)) and "-" in s


def split_row(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", s)]


def add_inline(paragraph, text, base_size=None):
    for part in INLINE_RE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            run = paragraph.add_run(part[2:-2])
            run.bold = True
        elif part.startswith("`") and part.endswith("`") and len(part) > 2:
            run = paragraph.add_run(part[1:-1])
            run.font.name = "Consolas"
            run.font.size = Pt(10)
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            run = paragraph.add_run(part[1:-1])
            run.italic = True
        else:
            run = paragraph.add_run(part)
        if base_size is not None and run.font.size is None:
            run.font.size = Pt(base_size)


def add_image(doc, img_file, caption):
    path = os.path.join(IMAGES_DIR, img_file)
    if not os.path.exists(path):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run("[IMAGE NOT FOUND: %s]" % img_file)
        run.font.color.rgb = RGBColor(0xCC, 0, 0)
        return False
    pic = doc.add_paragraph()
    pic.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pic.paragraph_format.space_before = Pt(4)
    pic.paragraph_format.space_after = Pt(2)
    doc.add_picture(path, width=Inches(4.5))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = cap.add_run(caption)
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(50, 50, 50)
    run.italic = True
    cap.paragraph_format.space_after = Pt(6)
    return True


def setup_document():
    doc = Document()
    for section in doc.sections:
        section.page_width = Inches(8.27)   # A4
        section.page_height = Inches(11.69)
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(0.9)
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.15
    rfonts = OxmlElement("w:rFonts")
    rfonts.set(qn("w:ascii"), "Calibri")
    rfonts.set(qn("w:hAnsi"), "Calibri")
    normal.element.get_or_add_rPr().append(rfonts)
    return doc


def add_table(doc, lines, start):
    """Parse a table beginning at `start`. Returns index after the table."""
    header = split_row(lines[start])
    i = start + 2  # header + separator
    rows = []
    while i < len(lines) and lines[i].strip().startswith("|"):
        if not is_table_sep(lines[i]):
            rows.append(split_row(lines[i]))
        i += 1
    ncols = len(header)
    table = doc.add_table(rows=1, cols=ncols)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    for j, text in enumerate(header):
        cell = table.rows[0].cells[j]
        cell.text = ""
        par = cell.paragraphs[0]
        par.paragraph_format.space_before = Pt(2)
        par.paragraph_format.space_after = Pt(2)
        add_inline(par, text, base_size=9)
        for run in par.runs:
            run.bold = True
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:fill"), "DEEAF6")
        cell._tc.get_or_add_tcPr().append(shd)
    for row in rows:
        cells = table.add_row().cells
        for j in range(ncols):
            val = row[j] if j < len(row) else ""
            par = cells[j].paragraphs[0]
            par.paragraph_format.space_before = Pt(2)
            par.paragraph_format.space_after = Pt(2)
            add_inline(par, val, base_size=9)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return i


def convert(md_path, docx_path, images_dir=None):
    global IMAGES_DIR
    if images_dir:
        IMAGES_DIR = images_dir
    with open(md_path, "r", encoding="utf-8") as fh:
        lines = fh.read().split("\n")
    doc = setup_document()
    i, n = 0, len(lines)
    embedded = 0

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # horizontal rule
        if re.fullmatch(r"-{3,}|\*{3,}|_{3,}", stripped):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(4)
            pbdr = OxmlElement("w:pBdr")
            edge = OxmlElement("w:bottom")
            edge.set(qn("w:val"), "single")
            edge.set(qn("w:sz"), "6")
            edge.set(qn("w:space"), "1")
            edge.set(qn("w:color"), "BBBBBB")
            pbdr.append(edge)
            p._p.get_or_add_pPr().append(pbdr)
            i += 1
            continue

        # fenced code block
        if stripped.startswith("```"):
            i += 1
            code = []
            while i < n and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            i += 1  # closing fence
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.18)
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(8)
            p.paragraph_format.line_spacing = 1.0
            pbdr = OxmlElement("w:pBdr")
            for edge_name in ("top", "left", "bottom", "right"):
                edge = OxmlElement("w:%s" % edge_name)
                edge.set(qn("w:val"), "single")
                edge.set(qn("w:sz"), "4")
                edge.set(qn("w:space"), "4")
                edge.set(qn("w:color"), "D0D0D0")
                pbdr.append(edge)
            p._p.get_or_add_pPr().append(pbdr)
            shd = OxmlElement("w:shd")
            shd.set(qn("w:val"), "clear")
            shd.set(qn("w:fill"), "F5F5F5")
            p._p.get_or_add_pPr().append(shd)
            run = p.add_run("\n".join(code))
            run.font.name = "Consolas"
            run.font.size = Pt(9)
            run.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)
            continue

        # inline screenshot
        match = IMAGE_RE.match(stripped)
        if match:
            if add_image(doc, match.group(2), match.group(1)):
                embedded += 1
            i += 1
            continue

        # table ONLY when next line is a separator
        if stripped.startswith("|") and i + 1 < n and is_table_sep(lines[i + 1]):
            i = add_table(doc, lines, i)
            continue

        # heading
        match = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if match:
            level = len(match.group(1))
            text = re.sub(r"[*`]", "", match.group(2).strip())
            p = doc.add_paragraph()
            run = p.add_run(text)
            run.bold = True
            if level == 1:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run.font.size = Pt(18)
                p.paragraph_format.space_after = Pt(4)
            elif level == 2:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run.font.size = Pt(13)
                run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
                p.paragraph_format.space_after = Pt(14)
            else:
                run.font.size = Pt({3: 12.5, 4: 11.5}.get(level, 11))
                p.paragraph_format.space_before = Pt(10)
                p.paragraph_format.space_after = Pt(4)
                p.paragraph_format.keep_with_next = True
            i += 1
            continue

        # list item
        match = re.match(r"^(\s*)([-*+]|\d+\.)\s+(.*)$", line)
        if match:
            depth = len(match.group(1)) // 2
            marker = match.group(2)
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.25 + 0.25 * depth)
            p.paragraph_format.space_after = Pt(3)
            if re.fullmatch(r"\d+\.", marker):
                bullet = marker + " "
                p.paragraph_format.first_line_indent = Inches(-0.2)
            else:
                bullet = "\u2022  "
                p.paragraph_format.first_line_indent = Inches(-0.18)
            p.add_run(bullet)
            add_inline(p, match.group(3))
            i += 1
            continue

        # paragraph: gather continuation lines
        chunks = [stripped]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if (not nxt or nxt.startswith(("#", "|", "```", ">", "!["))
                    or re.match(r"^\s*([-*+]|\d+\.)\s+", lines[i])
                    or re.fullmatch(r"-{3,}|\*{3,}|_{3,}", nxt)):
                break
            chunks.append(nxt)
            i += 1
        add_inline(doc.add_paragraph(), " ".join(chunks))

    doc.save(docx_path)
    return {"docx": docx_path, "images": embedded, "tables": len(doc.tables)}


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit("usage: md2docx_images.py <input.md> <output.docx> [images_dir]")
    result = convert(sys.argv[1], sys.argv[2],
                     sys.argv[3] if len(sys.argv) > 3 else None)
    print("OK %(docx)s | images=%(images)d tables=%(tables)d" % result)
