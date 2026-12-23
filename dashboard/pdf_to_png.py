"""Convert an exported Power BI PDF into one PNG per page.

Usage: python dashboard/pdf_to_png.py dashboard/Dashboard.pdf   (needs: pip install pymupdf)
Writes dashboard/screenshots/page_<n>.png at 200 dpi.
"""
import sys
from pathlib import Path

import pymupdf as fitz


def main(pdf_path):
    pdf_path = Path(pdf_path)
    out = pdf_path.parent / "screenshots"
    out.mkdir(exist_ok=True)
    with fitz.open(pdf_path) as doc:
        for i, page in enumerate(doc, start=1):
            page.get_pixmap(dpi=200).save(out / f"page_{i}.png")
            print(f"page_{i}.png")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / "Dashboard.pdf")
