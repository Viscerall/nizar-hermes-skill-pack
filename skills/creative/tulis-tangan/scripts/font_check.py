#!/usr/bin/env python3
"""font_check.py — verify the tulis-tangan NizarHand font.

Checks:
  1. Font file exists and is a valid TrueType.
  2. Family name, weight, coverage.
  3. GSUB `calt` variants (the hand-drawn alternates).
  4. Reports any gap / missing codepoint.

Usage:
    python font_check.py [path-to-ttf]
If no path given, it looks in $LOCALAPPDATA/hermes/skills/creative/tulis-tangan/assets/fonts/NizarHand.ttf
"""
import sys
from pathlib import Path

try:
    from fontTools.ttLib import TTFont
except ImportError:
    sys.exit("fontTools not available. Install it:  python -m pip install fontTools")

DEFAULT = Path(
    "C:\\Users\\nizar\\AppData\\Local\\hermes\\skills\\creative\\tulis-tangan\\assets\\fonts\\NizarHand.ttf"
).expanduser()

def main() -> None:
    ttf_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    if not ttf_path.exists():
        sys.exit(f"font not found: {ttf_path}")

    f = TTFont(str(ttf_path))
    name = f["name"]
    os2 = f["OS/2"]
    head = f["head"]
    hmtx = f["hmtx"]
    cmap = f.getBestCmap()

    print(f"FILE           {ttf_path.name}  ({ttf_path.stat().st_size // 1024} KB)")
    print(f"FAMILY         {name.getDebugName(1)} / {name.getDebugName(4)}")
    print(f"SUBFAMILY      {name.getDebugName(2)}   (weight class {os2.usWeightClass})")
    print(f"UNITS/EM       {head.unitsPerEm}")
    print(f"GLYPH COUNT    {f['maxp'].numGlyphs}")
    print(f"MAPPED CODEPTS {len(cmap)}")
    print(f"GSUB FEATURES  {[fr.FeatureTag for fr in f['GSUB'].table.FeatureList.FeatureRecord]}")

    # Full ASCII coverage
    ascii_required = [ord(c) for c in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 !\"#%&'()*+,-./:;<=>?@[\\]^_`{|}~"]
    ascii_missing = [c for c in ascii_required if c not in cmap]
    print(f"ASCII COVERAGE {len(ascii_required) - len(ascii_missing)}/{len(ascii_required)}  "
          f"(missing: {chr(ascii_missing[0]) if ascii_missing else 'none'})")

    # Extended
    extra_codes = [0x00B2, 0x00B5, 0x03BC, 0x03C0, 0x03C1, 0x03C3, 0x2022,
                   0x2192, 0x221A, 0x221E, 0x222B, 0x2248, 0x2260, 0x2264, 0x2265]
    extra_missing = [c for c in extra_codes if c not in cmap]
    print(f"MATH SYMBOLS   {len(extra_codes) - len(extra_missing)}/{len(extra_codes)}  "
          f"(missing: {['U+{:04X}'.format(c) for c in extra_missing] or 'none'})")

    # GSUB variants
    if "GSUB" in f:
        gsub = f["GSUB"].table
        alt_names = [g for g in f.getGlyphOrder() if ".alt" in g]
        print(f"ALTERNATE GLYPHS  {len(alt_names)}  (GSUB calt provides hand-drawn alternates)")

if __name__ == "__main__":
    main()
