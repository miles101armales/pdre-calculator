"""Перевод одностраничных PDF из render.js в SVG-мокапы.

Текст переводится в контуры: SVG не зависит от шрифтов на машине читателя.
Запуск: python3 prototype/tools/pdf2svg.py  (нужен PyMuPDF: pip install pymupdf)
"""

import os
import re
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[2]
PDF_DIR = Path(os.environ.get("PDRE_PDF_DIR", "/tmp/pdre-mockups"))
OUT = ROOT / "mockups"


def short(m):
    v = f"{float(m.group(0)):.2f}".rstrip("0").rstrip(".")
    return "0" if v in ("", "-0") else v


pdfs = sorted(PDF_DIR.glob("*.pdf"))
if not pdfs:
    sys.exit(f"Нет PDF в {PDF_DIR}: сначала запустите render.js")
for pdf in pdfs:
    with pymupdf.open(pdf) as doc:
        if doc.page_count != 1:
            sys.exit(f"{pdf.name}: страниц {doc.page_count}, ожидалась одна")
        svg = re.sub(r"-?\d+\.\d+", short, doc[0].get_svg_image(text_as_path=True))
    target = OUT / (pdf.stem + ".svg")
    target.write_text(svg, encoding="utf-8")
    print(f"{target.relative_to(ROOT)}: {len(svg) // 1024} КБ")
