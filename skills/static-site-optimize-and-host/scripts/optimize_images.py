#!/usr/bin/env python3
"""Convert a static site's photos to WebP, rewrite references, verify.

Usage:
    python optimize_images.py <site_root> [max_dim] [quality]

Defaults: max_dim=1600, quality=82.

- Originals are copied to <img_dir>/_original/ first, so the run is reversible
  even without git.
- Exits non-zero when the WebP encoder is missing, or when any reference in the
  HTML/CSS/JS would 404 afterwards.
"""
import os
import re
import shutil
import sys

from PIL import Image, features

TEXT_EXT = (".html", ".htm", ".js", ".css")
IMG_EXT = (".jpg", ".jpeg", ".png")


def main() -> int:
    root = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
    max_dim = int(sys.argv[2]) if len(sys.argv) > 2 else 1600
    quality = int(sys.argv[3]) if len(sys.argv) > 3 else 82

    if not features.check("webp"):
        print("STOP: Pillow built without WebP support.")
        print("Install a Pillow with WebP, or convert with `cwebp`.")
        return 2

    img_dir = os.path.join(root, "assets")
    if not os.path.isdir(img_dir):
        img_dir = root
    backup = os.path.join(img_dir, "_original")
    os.makedirs(backup, exist_ok=True)

    mapping = {}
    before = 0
    skipped = []
    for name in sorted(os.listdir(img_dir)):
        if not name.lower().endswith(IMG_EXT):
            continue
        src = os.path.join(img_dir, name)
        if not os.path.isfile(src):
            continue
        before += os.path.getsize(src)
        shutil.copy2(src, os.path.join(backup, name))
        try:
            im = Image.open(src)
        except Exception as exc:  # noqa: BLE001
            skipped.append((name, "unreadable: %s" % exc))
            continue
        if im.mode in ("RGBA", "LA", "P"):
            # Converting these to RGB would flatten transparency onto black.
            skipped.append((name, "has alpha (%s) - convert manually" % im.mode))
            continue
        im = im.convert("RGB")
        w, h = im.size
        if max(w, h) > max_dim:
            scale = max_dim / max(w, h)
            im = im.resize((round(w * scale), round(h * scale)), Image.LANCZOS)
        out = os.path.splitext(name)[0] + ".webp"
        im.save(os.path.join(img_dir, out), "WEBP", quality=quality, method=6)
        mapping[name] = out
        print(
            "  %-32s %8.0f KB -> %7.0f KB"
            % (
                name,
                os.path.getsize(src) / 1024,
                os.path.getsize(os.path.join(img_dir, out)) / 1024,
            )
        )

    if not mapping:
        print("No convertible images found.")
        return 1

    after = sum(os.path.getsize(os.path.join(img_dir, v)) for v in mapping.values())
    print(
        "\nTOTAL %.2f MB -> %.2f MB (%d%% smaller)"
        % (before / 1e6, after / 1e6, 100 - after / before * 100)
    )

    # --- rewrite references in the same pass as the rename ---
    texts = {}
    for name in sorted(os.listdir(root)):
        if not name.lower().endswith(TEXT_EXT):
            continue
        path = os.path.join(root, name)
        with open(path, encoding="utf-8") as fh:
            original = fh.read()
        updated = original
        for old, new in mapping.items():
            updated = updated.replace(old, new)
        if updated != original:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(updated)
            print("references updated: %s" % name)
        texts[name] = updated

    # --- verification: the local equivalent of a 404 sweep ---
    blob = " ".join(texts.values())
    refs = set(re.findall(r"assets/([\w.\-]+\.(?:webp|jpg|jpeg|png))", blob))
    missing = sorted(r for r in refs if not os.path.exists(os.path.join(img_dir, r)))
    leftover = sorted(set(re.findall(r"[\w\-]+\.(?:jpg|jpeg)", blob)))

    print("\nmissing references : %s" % (missing or "NONE"))
    print("leftover .jpg refs : %s" % (leftover or "NONE"))
    if skipped:
        print("skipped (manual):")
        for name, why in skipped:
            print("  %s: %s" % (name, why))

    ok = not missing and not leftover
    print("\nRESULT: %s" % ("OK" if ok else "FAIL - fix the references above before shipping"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
