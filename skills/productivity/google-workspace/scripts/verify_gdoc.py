"""Verify a Google Doc's contents: title, inline images, text, required strings.

Usage:
    python verify_gdoc.py <document_id> [--token PATH]
                          [--require "40001" "M0401251009" ...]
                          [--expect-images N] [--show N]

Why this exists: a naive text walk over `body.content` returns 0 characters.
Paragraph text lives at body.content[].paragraph.elements[].textRun.content,
and table text needs its own recursion through table.tableRows[].tableCells[].
Tabbed Docs additionally hide the body under tabs[].documentTab.body. This
script handles all three and reports inlineObjects, which is how you catch a
docx->Doc conversion that silently dropped the embedded pictures.

Exit code 0 = every --require string found and image count matches
--expect-images (when given). Exit code 1 = something is missing.
"""

import argparse
import os
import sys


def _walk(container, out):
    for el in container.get("content", []):
        if "paragraph" in el:
            for e in el["paragraph"].get("elements", []):
                if "textRun" in e:
                    out.append(e["textRun"].get("content", ""))
                if "inlineObjectElement" in e:
                    out.append("[IMG]")
        elif "table" in el:
            for row in el["table"].get("tableRows", []):
                for cell in row.get("tableCells", []):
                    _walk(cell, out)


def extract(doc):
    """Return (text, image_count) across the root body and any tabs."""
    bodies = []
    if "body" in doc:
        bodies.append(doc["body"])
    for tab in doc.get("tabs", []) or []:
        dt = tab.get("documentTab") or {}
        if "body" in dt:
            bodies.append(dt["body"])

    out = []
    for b in bodies:
        _walk(b, out)

    images = len(doc.get("inlineObjects", {}) or {})
    for tab in doc.get("tabs", []) or []:
        dt = tab.get("documentTab") or {}
        images += len(dt.get("inlineObjects", {}) or {})

    return "".join(out), images


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("document_id")
    ap.add_argument("--token", default=os.path.join(
        os.environ.get("LOCALAPPDATA", os.path.expanduser("~"))
        if os.name == "nt" else os.path.expanduser("~"),
        "hermes", "google_token.json"))
    ap.add_argument("--require", nargs="*", default=[])
    ap.add_argument("--expect-images", type=int, default=None)
    ap.add_argument("--show", type=int, default=300,
                    help="chars of body text to print (0 = none)")
    args = ap.parse_args()

    try:
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
    except ImportError:
        sys.exit("Missing deps - run setup.py --install-deps")

    # Never pass scopes= here: the token's stored grant is authoritative, and
    # narrowing it triggers invalid_scope on refresh.
    creds = Credentials.from_authorized_user_file(args.token)
    docs = build("docs", "v1", credentials=creds)
    doc = docs.documents().get(documentId=args.document_id).execute()

    text, images = extract(doc)
    print(f"title:  {doc.get('title')}")
    print(f"images: {images}")
    print(f"chars:  {len(text)}")

    ok = True
    if args.expect_images is not None and images != args.expect_images:
        print(f"MISMATCH images: expected {args.expect_images}, got {images}")
        ok = False

    if args.show:
        print("--- body ---")
        print(text[: args.show])
        if len(text) > args.show:
            print(f"... [{len(text) - args.show} more chars]")

    if args.require:
        print("--- required strings ---")
        low = text.lower()
        for needle in args.require:
            found = needle.lower() in low
            print(("OK   " if found else "MISS ") + needle)
            ok = ok and found

    if not text.strip():
        print("FAIL: body is empty - conversion produced no text")
        ok = False

    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
