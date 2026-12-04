"""Combine cover.pdf + guide-body.pdf into the final guide with bookmarks. Run from repo root."""
import json
from pypdf import PdfReader, PdfWriter

d = "banners/inspiration-guide/"
w = PdfWriter()
for f in ["cover.pdf", "guide-body.pdf"]:
    for p in PdfReader(d + f).pages:
        w.add_page(p)
insp = json.load(open(d + "inspirations.json"))
pages = json.load(open(d + "pages.json"))
w.add_outline_item("Contents", 1)
for x in insp:  # printed page n sits at 0-based index n because the cover is unnumbered
    w.add_outline_item(f"{x['n']:02d} · {x['idea']}", pages[str(x["n"])])
w.add_metadata({"/Title": "ContextCon: Inspiration Guide", "/Author": "Meko by YugabyteDB",
                "/Subject": "Eight sample projects to build on Meko"})
w.compress_identical_objects()
w.write(d + "ContextCon-Inspiration-Guide.pdf")
print("pages", len(w.pages))
