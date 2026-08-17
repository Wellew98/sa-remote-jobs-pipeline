import pymupdf
import os

base = r"C:\Users\DELL\OneDrive\Desktop\Microsite\Jobs Board"
pdfs = [
    "screencapture-remowork-life-2026-07-30-12_38_31.pdf",
    "screencapture-remowork-life-2026-02-26-09_02_46.pdf",
    "screencapture-pro-similarweb-2026-07-30-12_40_44.pdf",
]

for fname in pdfs:
    pdf_path = os.path.join(base, fname)
    print(f"\n{'='*60}")
    print(f"FILE: {fname}")
    print(f"{'='*60}")
    doc = pymupdf.open(pdf_path)
    print(f"Pages: {doc.page_count}")
    for i, page in enumerate(doc):
        text = page.get_text()
        if text.strip():
            print(f"\n--- Page {i+1} ---")
            print(text[:3000])
        else:
            print(f"--- Page {i+1}: [screenshot image only, no text]")
    doc.close()
