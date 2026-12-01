#!/usr/bin/env python3
"""embed_font.py -- put Nizar Hand into documents, presentations and web art.

Subcommands
-----------
  check                       verify the font file (delegates to font_check.py)
  pdf    "<text>" out.pdf     PDF with the font truly embedded (reportlab)
  docx   "<text>" out.docx    DOCX, font named + embedded via OOXML (odttf)
  pptx   "<text>" out.pptx    PPTX, theme + embedded font list
  html   "<text>" out.html    self-contained HTML with base64 @font-face
  svg    "<text>" out.svg     SVG; --paths bakes the hand-drawn outlines

Why a custom shaper is needed
----------------------------
NizarHand ships 119 `.alt` glyphs wired through the GSUB `calt` feature, so a
letter cycles base -> alt1 -> alt2 -> base. Word, PowerPoint and browsers apply
`calt` on their own. PDF builders (reportlab) and vector exporters do NOT, so
this script re-implements the cycle and renders each variant of every glyph
through a Private-Use-Area codepoint of a patched in-memory copy of the font.

Font folder resolution order
----------------------------
  1. --font <path>
  2. $TULIS_TANGAN_FONT
  3. <skill dir>/assets/fonts/NizarHand.ttf   (skill dir = parent of scripts/)
"""
from __future__ import annotations

import argparse
import base64
import os
import sys
import uuid
from pathlib import Path
from xml.etree import ElementTree as ET

from fontTools.ttLib import TTFont

SKILL_DIR = Path(__file__).resolve().parent.parent
FONT_DEFAULT = SKILL_DIR / "assets" / "fonts" / "NizarHand.ttf"
REFERENCE_PDF = SKILL_DIR / "assets" / "typography-reference.pdf"

FAMILY = "Nizar Hand"          # what Word / PowerPoint must show
PUA_BASE = 0xE000              # Private Use Area start for variant codepoints

# ---------------------------------------------------------------- font loading


def resolve_font(explicit: str | None = None) -> Path:
    for cand in (explicit, os.environ.get("TULIS_TANGAN_FONT"), str(FONT_DEFAULT)):
        if cand and Path(cand).exists():
            return Path(cand)
    sys.exit(f"tulis-tangan: font not found. Tried --font / $TULIS_TANGAN_FONT / {FONT_DEFAULT}")


class HandFont:
    """NizarHand + a re-implementation of its GSUB `calt` cycling."""

    def __init__(self, path: Path):
        self.path = path
        self.ttf = TTFont(str(path))
        self.cmap = self.ttf.getBestCmap()
        self.order = self.ttf.getGlyphOrder()
        self._read_calt()
        self._build_pua()
        self.upem = self.ttf["head"].unitsPerEm

    # -- calt ---------------------------------------------------------------
    def _read_calt(self) -> None:
        gsub = self.ttf["GSUB"].table
        lookups = gsub.LookupList.Lookup
        self.alt1, self.alt2 = {}, {}
        self.trig_alt1, self.trig_alt2 = set(), set()

        for st in lookups[2].SubTable:
            rec = st.SubstLookupRecord[0]
            mapping = lookups[rec.LookupListIndex].SubTable[0].mapping
            back = set(st.BacktrackCoverage[0].glyphs)
            if rec.LookupListIndex == 0:
                self.alt1, self.trig_alt1 = mapping, back
            else:
                self.alt2, self.trig_alt2 = mapping, back

    # -- PUA remap ----------------------------------------------------------
    def _build_pua(self) -> None:
        self.pua = {}                       # glyph name -> PUA codepoint
        self.pua_inv = {}                   # PUA codepoint -> glyph name
        code = PUA_BASE
        seen = set()
        # glyphs that have calt variants come first
        for base in self.alt1:
            for g in (base, self.alt1[base], self.alt2.get(base)):
                if g and g not in seen:
                    seen.add(g)
                    self.pua[g] = code
                    self.pua_inv[code] = g
                    code += 1
        # every other mapped glyph still needs a codepoint, or shape() drops it
        for cp in sorted(self.cmap):
            g = self.cmap[cp]
            if g and g not in seen:
                seen.add(g)
                self.pua[g] = code
                self.pua_inv[code] = g
                code += 1
        self._patch_cmap()

    def _patch_cmap(self) -> None:
        for t in self.ttf["cmap"].tables:
            if t.isUnicode():
                t.cmap.update(self.pua_inv)

    # -- shaping ------------------------------------------------------------
    def glyphs(self, text: str) -> list[str]:
        """Glyph names for `text`, cycling alternates the way GSUB calt does."""
        out, prev = [], None
        for ch in text:
            g = self.cmap.get(ord(ch), self.cmap.get(ord(" ")))
            if g is not None:
                if prev in self.trig_alt1 and g in self.alt1:
                    g = self.alt1[g]
                elif prev in self.trig_alt2 and g in self.alt2:
                    g = self.alt2[g]
            out.append(g)
            prev = g
        return out

    def shape(self, text: str) -> str:
        """`text` rewritten so every glyph is addressed through a PUA codepoint."""
        out = []
        for ch, g in zip(text, self.glyphs(text)):
            if g is None or g not in self.pua:
                raise ValueError(f"tulis-tangan: no glyph for {ch!r} (U+{ord(ch):04X}) "
                                 f"in NizarHand — rewrite the text")
            out.append(chr(self.pua[g]))
        return "".join(out)

    def save_patched(self, dest: Path) -> Path:
        dest.parent.mkdir(parents=True, exist_ok=True)
        self.ttf.save(str(dest))
        return dest

    # -- outline extraction (for SVG) ---------------------------------------
    def svg_paths(self, text: str, size: float, x: float = 0.0, y: float = 0.0) -> str:
        from fontTools.pens.svgPathPen import SVGPathPen

        gs = self.ttf.getGlyphSet()
        hmtx = self.ttf["hmtx"]
        scale = size / self.upem
        pen_x, chunks = x, []
        for g in self.glyphs(text):
            if g is None:
                continue
            spen = SVGPathPen(gs)
            gs[g].draw(spen)
            d = spen.getCommands()
            if d:
                chunks.append(f'<path transform="translate({pen_x:.2f} {y:.2f}) '
                              f'scale({scale:.6f} {-scale:.6f})" d="{d}"/>')
            pen_x += hmtx[g][0] * scale
        return "\n".join(chunks)


# --------------------------------------------------------------------- PDF

def build_pdf(hf: HandFont, text: str, out: Path, *, title: str | None = None,
              size: float = 20, lines: list[tuple[str, float]] | None = None) -> Path:
    """PDF with a true embedded subset. Alternate variants ride in via PUA."""
    out = Path(out)
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont as RlTTFont
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    patched = SKILL_DIR / "assets" / ".cache" / "NizarHandPUA.ttf"
    hf.save_patched(patched)
    pdfmetrics.registerFont(RlTTFont("NizarHandPUA", str(patched)))

    def esc(s: str) -> str:
        return hf.shape(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    styles = {
        "h1": ParagraphStyle("h1", fontName="NizarHandPUA", fontSize=size * 1.5,
                             leading=size * 2.0, alignment=TA_LEFT),
        "body": ParagraphStyle("body", fontName="NizarHandPUA", fontSize=size,
                               leading=size * 1.45, alignment=TA_LEFT),
        "small": ParagraphStyle("small", fontName="NizarHandPUA", fontSize=size * 0.72,
                                leading=size * 1.05, alignment=TA_LEFT),
    }

    story = []
    if title:
        story += [Paragraph(esc(title), styles["h1"]), Spacer(1, size * 0.5)]
    if lines:
        for label, body in lines:
            if label:
                story.append(Paragraph(esc(label), styles["small"]))
            story.append(Paragraph(esc(body), styles["body"]))
            story.append(Spacer(1, size * 0.55))
    else:
        for para in text.split("\n\n"):
            story += [Paragraph(esc(para), styles["body"]), Spacer(1, size * 0.6)]

    out.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(out), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                            topMargin=18 * mm, bottomMargin=18 * mm, title=title or "Nizar Hand")
    doc.build(story)
    return out


# -------------------------------------------------------------------- DOCX

ODTTF_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/font"


def _obfuscate(data: bytes, font_key: str) -> bytes:
    """MS-OFFCRYPTO 2.4.1 font-data obfuscation (first 32 bytes XOR key)."""
    g = font_key.strip("{}").replace("-", "")
    raw = bytes.fromhex(g)
    key = bytes([raw[3], raw[2], raw[1], raw[0], raw[5], raw[4], raw[7], raw[6],
                 raw[8], raw[9], raw[10], raw[11], raw[12], raw[13], raw[14], raw[15]])
    buf = bytearray(data)
    for i in range(min(32, len(buf))):
        buf[i] ^= key[i % 16]
    return bytes(buf)


def build_docx(hf: HandFont, text: str, out: Path, *, title: str | None = None,
               size: float = 20, embed: bool = True) -> Path:
    from docx import Document
    from docx.shared import Pt, RGBColor
    from docx.oxml.ns import qn

    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = FAMILY
    style.font.size = Pt(size)
    style.element.rPr.rFonts.set(qn("w:eastAsia"), FAMILY)
    style.element.rPr.rFonts.set(qn("w:cs"), FAMILY)

    if title:
        h = doc.add_heading(title, level=1)
        for r in h.runs:
            r.font.name = FAMILY
            r.font.size = Pt(size * 1.5)
            r.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)
    for para in text.split("\n"):
        p = doc.add_paragraph(para)
        for r in p.runs:
            r.font.name = FAMILY
            r.font.size = Pt(size)

    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out))
    if embed:
        _embed_in_ooxml(out, hf.path, kind="docx")
    return out


# -------------------------------------------------------------------- PPTX

def build_pptx(hf: HandFont, lines: list[tuple[str, float]], out: Path, *,
               embed: bool = True) -> Path:
    from pptx import Presentation
    from pptx.util import Inches, Pt

    prs = Presentation()
    blank = prs.slide_layouts[6]
    for heading, body in lines:
        slide = prs.slides.add_slide(blank)
        tb = slide.shapes.add_textbox(Inches(0.8), Inches(0.9), Inches(10.0), Inches(1.4))
        tf = tb.text_frame
        tf.text = heading
        tf.paragraphs[0].runs[0].font.name = FAMILY
        tf.paragraphs[0].runs[0].font.size = Pt(40)
        tb2 = slide.shapes.add_textbox(Inches(0.8), Inches(2.6), Inches(10.0), Inches(3.4))
        tf2 = tb2.text_frame
        tf2.word_wrap = True
        tf2.text = body
        tf2.paragraphs[0].runs[0].font.name = FAMILY
        tf2.paragraphs[0].runs[0].font.size = Pt(26)

    out.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out))
    if embed:
        _embed_in_ooxml(out, hf.path, kind="pptx")
    return out


# --------------------------------------------------- OOXML font embedding

def _embed_in_ooxml(path: Path, font_file: Path, kind: str) -> None:
    """Inject an obfuscated TTF into a saved .docx/.pptx package (ECMA-376)."""
    import shutil
    import zipfile

    W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    P = "http://schemas.openxmlformats.org/presentationml/2006/main"
    R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    CT = "http://schemas.openxmlformats.org/package/2006/content-types"
    PR = "http://schemas.openxmlformats.org/package/2006/relationships"

    font_key = "{%s}" % str(uuid.uuid4()).upper()
    odttf = _obfuscate(font_file.read_bytes(), font_key)

    tmp = path.with_suffix(path.suffix + ".tmp")
    with zipfile.ZipFile(path) as zin, \
         zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        names = zin.namelist()
        for name in names:
            data = zin.read(name)
            if kind == "docx" and name == "word/fontTable.xml":
                data = _inject_docx_font_table(data, W, R, font_key)
            elif kind == "pptx" and name == "ppt/presentation.xml":
                data = _inject_pptx_font_list(data, P, R, font_key)
            elif name == "[Content_Types].xml":
                data = _inject_ct(data, CT, kind)
            elif kind == "docx" and name == "word/_rels/fontTable.xml.rels":
                data = _inject_rel(data, PR, "font1.odttf")
            elif kind == "pptx" and name == "ppt/_rels/presentation.xml.rels":
                data = _inject_rel(data, PR, "font1.fntdata")
            zout.writestr(name, data)
        target = "word/fonts/font1.odttf" if kind == "docx" else "ppt/fonts/font1.fntdata"
        zout.writestr(target, odttf)
        # relationship files can be absent in a minimal package
        if kind == "docx" and "word/_rels/fontTable.xml.rels" not in names:
            zout.writestr("word/_rels/fontTable.xml.rels",
                          _inject_rel(_empty_rels(PR), PR, "font1.odttf"))
        if kind == "pptx" and "ppt/_rels/presentation.xml.rels" not in names:
            raise RuntimeError("pptx package without presentation.xml.rels")
    shutil.move(str(tmp), str(path))
    # fonts must not be compressed-inflated on some readers; verify round-trip
    _verify_odttf(path, kind, font_file)


NS_PREFIXES = {
    "http://schemas.openxmlformats.org/wordprocessingml/2006/main": "w",
    "http://schemas.openxmlformats.org/presentationml/2006/main": "p",
    "http://schemas.openxmlformats.org/drawingml/2006/main": "a",
    "http://schemas.openxmlformats.org/officeDocument/2006/relationships": "r",
    "http://schemas.openxmlformats.org/package/2006/content-types": "",
    "http://schemas.openxmlformats.org/package/2006/relationships": "",
}


def _xml(root) -> bytes:
    """Serialize keeping OOXML namespace prefixes (Word/PowerPoint need them)."""
    for uri, prefix in NS_PREFIXES.items():
        ET.register_namespace(prefix, uri)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _empty_rels(ns: str) -> bytes:
    return f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="{ns}"/>'.encode()


def _inject_docx_font_table(data: bytes, W: str, R: str, key: str) -> bytes:
    root = ET.fromstring(data)
    fnt = root.find(f"{{{W}}}font[@{{{W}}}name='{FAMILY}']")
    if fnt is None:
        fnt = ET.SubElement(root, f"{{{W}}}font")
        fnt.set(f"{{{W}}}name", FAMILY)
    for tag, rid in (("embedRegular", "rIdFont1"),):
        el = ET.SubElement(fnt, f"{{{W}}}{tag}")
        el.set(f"{{{R}}}id", rid)
        el.set(f"{{{W}}}fontKey", key)
        el.set(f"{{{W}}}subsetted", "false")
    return _xml(root)


def _inject_pptx_font_list(data: bytes, P: str, R: str, key: str) -> bytes:
    root = ET.fromstring(data)
    lst = root.find(f"{{{P}}}embeddedFontLst")
    if lst is None:
        lst = ET.Element(f"{{{P}}}embeddedFontLst")
        root.insert(len(root) - 2 if len(root) > 2 else 0, lst)
    ef = ET.SubElement(lst, f"{{{P}}}embeddedFont")
    fnt = ET.SubElement(ef, f"{{{P}}}font")
    fnt.set("typeface", FAMILY)
    fnt.set("pitchFamily", "34")
    fnt.set("charset", "0")
    reg = ET.SubElement(ef, f"{{{P}}}regular")
    reg.set(f"{{{R}}}id", "rIdFont1")
    return _xml(root)


def _inject_ct(data: bytes, CT: str, kind: str) -> bytes:
    root = ET.fromstring(data)
    ext = "odttf" if kind == "docx" else "fntdata"
    ct = ("application/vnd.openxmlformats-officedocument.obfuscatedFont"
          if kind == "docx" else "application/x-fontdata")
    for d in root.findall(f"{{{CT}}}Default"):
        if d.get("Extension", "").lower() == ext:
            return data
    d = ET.SubElement(root, f"{{{CT}}}Default")
    d.set("Extension", ext)
    d.set("ContentType", ct)
    return _xml(root)


def _inject_rel(data: bytes, PR: str, target: str) -> bytes:
    root = ET.fromstring(data)
    for rel in root.findall(f"{{{PR}}}Relationship"):
        if rel.get("Id") == "rIdFont1":
            return data
    rel = ET.SubElement(root, f"{{{PR}}}Relationship")
    rel.set("Id", "rIdFont1")
    rel.set("Type", ODTTF_NS)
    rel.set("Target", "fonts/" + target)
    return _xml(root)


def _verify_odttf(path: Path, kind: str, font_file: Path) -> bool:
    """De-obfuscate the stored font and compare with the original TTF."""
    import zipfile
    target = "word/fonts/font1.odttf" if kind == "docx" else "ppt/fonts/font1.fntdata"
    with zipfile.ZipFile(path) as z:
        blob = z.read(target)
        xml = (z.read("word/fontTable.xml") if kind == "docx"
               else z.read("ppt/presentation.xml"))
    key = ""
    for frag in xml.decode("utf-8", "ignore").split("fontKey=\"")[1:]:
        key = frag.split('"')[0]
        break
    if key:
        restored = _obfuscate(blob, key)
        return restored == font_file.read_bytes()
    return blob == font_file.read_bytes()


# -------------------------------------------------------------------- HTML

def build_html(hf: HandFont, text: str, out: Path, *, size: float = 20) -> Path:
    b64 = base64.b64encode(hf.path.read_bytes()).decode()
    body = "\n".join(f"<p>{p}</p>" for p in text.split("\n") if p.strip())
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(f"""<!doctype html>
<html lang="id"><head><meta charset="utf-8">
<title>Nizar Hand</title>
<style>
@font-face {{
  font-family: "Nizar Hand";
  src: url(data:font/ttf;base64,{b64}) format("truetype");
  font-weight: 400; font-style: normal; font-display: block;
}}
body {{ font-family: "Nizar Hand", "Segoe Script", cursive;
        font-size: {size}px; line-height: 1.45; max-width: 46em;
        margin: 3rem auto; padding: 0 1.5rem; color: #14213d;
        font-feature-settings: "calt" 1; }}
h1 {{ font-size: {size * 1.5}px; font-weight: 400; }}
</style></head>
<body>
{body}
</body></html>
""", encoding="utf-8")
    return out


# --------------------------------------------------------------------- SVG

def build_svg(hf: HandFont, text: str, out: Path, *, size: float = 20,
              paths: bool = False) -> Path:
    lines = [ln for ln in text.split("\n") if ln.strip()]
    width = 900
    height = int(40 + len(lines) * size * 2.4)
    out.parent.mkdir(parents=True, exist_ok=True)

    if paths:
        parts = []
        for i, ln in enumerate(lines):
            y = 60 + i * size * 2.4
            parts.append(hf.svg_paths(ln, size, 40, y))
        inner = (f'<g fill="#14213d">\n' + "\n".join(parts) + "\n</g>")
    else:
        b64 = base64.b64encode(hf.path.read_bytes()).decode()
        body = "\n".join(
            f'<text x="40" y="{60 + i * size * 2.4}" font-family="Nizar Hand" '
            f'font-size="{size}" fill="#14213d">{ln}</text>'
            for i, ln in enumerate(lines))
        inner = (f'<defs><style>@font-face{{font-family:"Nizar Hand";'
                 f'src:url(data:font/ttf;base64,{b64}) format("truetype");}}</style></defs>\n'
                 f'<g font-feature-settings="calt 1">\n{body}\n</g>')

    out.write_text(f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}"
     viewBox="0 0 {width} {height}">
  <rect width="100%" height="100%" fill="#fffdf5"/>
  {inner}
</svg>
""", encoding="utf-8")
    return out


# --------------------------------------------------------------------- CLI

SAMPLE_LINES = [
    ("Huruf kecil", "abcdefghijklmnopqrstuvwxyz"),
    ("Huruf kapital", "ABCDEFGHIJKLMNOPQRSTUVWXYZ"),
    ("Angka", "0123456789"),
    ("Tanda baca & simbol", ".,:;!?()[]{} +-=<>%&'/\\_*~"),
    ("Simbol matematika", "2 \u00b5 \u03c0 \u03c3 \u03c1 \u221a \u221e \u222b \u2248 \u2260 \u2264 \u2265 \u2022 \u2192"),
    ("Contoh kalimat", "Laporan harian sudah dicek dan disetujui."),
    ("", "Rata-rata : 45 kg, simpangan baku = 5 kg."),
    ("", "Jumlah peserta: 128 orang (96%). Zona aman."),
    ("", "P(Y \u2264 2) = 0,05 dan E(X) = 3,5."),
]


def main() -> None:
    ap = argparse.ArgumentParser(description="Nizar Hand font embedder")
    ap.add_argument("mode", choices=["check", "pdf", "docx", "pptx", "html", "svg"])
    ap.add_argument("text", nargs="?", default="")
    ap.add_argument("out", nargs="?", help="output path (or use --out)")
    ap.add_argument("--out", dest="out_opt", help="output path")
    ap.add_argument("--font")
    ap.add_argument("--size", type=float, default=20)
    ap.add_argument("--title")
    ap.add_argument("--paths", action="store_true", help="svg: bake outlines")
    ap.add_argument("--no-embed", action="store_true", help="docx/pptx: name font only")
    ap.add_argument("--sample", action="store_true", help="use the reference specimen layout")
    a = ap.parse_args()
    a.out = a.out_opt or a.out

    if a.mode == "check":
        os.execv(sys.executable, [sys.executable, str(SKILL_DIR / "scripts" / "font_check.py")] + ([a.font] if a.font else []))

    if not a.out:
        sys.exit("tulis-tangan: output path required")
    hf = HandFont(resolve_font(a.font))
    out = Path(a.out)

    if a.mode == "pptx":
        lines = [(lbl, body) for lbl, body in SAMPLE_LINES if lbl] if a.sample else [
            (a.text, "")]
        build_pptx(hf, lines, out, embed=not a.no_embed)
    elif a.mode == "pdf" and (a.sample or not a.text):
        build_pdf(hf, "", out, title=a.title or "Nizar Hand \u2014 Specimen",
                  size=a.size, lines=SAMPLE_LINES)
    elif a.mode == "pdf":
        build_pdf(hf, a.text, out, title=a.title, size=a.size)
    elif a.mode == "docx":
        build_docx(hf, a.text, out, title=a.title, size=a.size, embed=not a.no_embed)
    elif a.mode == "html":
        build_html(hf, a.text, out, size=a.size)
    elif a.mode == "svg":
        build_svg(hf, a.text, out, size=a.size, paths=a.paths)

    print(f"OK  {out}  ({out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()


# ------------------------------------------------------------------ PDF (fpdf2)
# ReportLab's TTF subsetting drops the PUA cmap, so PUA-shifted glyphs render as
# tofu. fpdf2 2.7+ subsets correctly and keeps the cmap, so it is the primary
# PDF engine. build_pdf() in this module delegates here.

def build_pdf_fpdf(
    hf: "HandFont",
    out: "str | Path",
    *,
    title: str = "",
    size: float = 20,
    blocks: "list[tuple[str, str]] | None" = None,
) -> Path:
    """PDF via fpdf2. `blocks` is [(heading, body), ...]; empty heading = body only."""
    from fpdf import FPDF

    out = Path(out)
    patched = SKILL_DIR / "assets" / ".cache" / "NizarHandPUA.ttf"
    hf.save_patched(patched)

    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(True, margin=16)
    pdf.set_margins(18, 16, 18)
    pdf.add_page()
    pdf.add_font("NizarHand", "", str(patched))
    if title:
        pdf.set_title(title)

    for heading, body in (blocks or []):
        if heading:
            pdf.set_font("NizarHand", size=size * 1.45)
            pdf.multi_cell(0, size * 1.9, hf.shape(heading), align="L")
            pdf.ln(size * 0.25)
        if body:
            pdf.set_font("NizarHand", size=size)
            pdf.multi_cell(0, size * 1.5, hf.shape(body), align="L")
            pdf.ln(size * 0.5)

    pdf.output(str(out))
    return out
