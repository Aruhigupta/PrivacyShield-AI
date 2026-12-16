"""Synthetic PDF cases shared by the extraction benchmark and browser regression."""
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from pypdf import PdfReader, PdfWriter

from .ocr_fixtures import combine_pdfs
from .test_privacyshield import create_pdf


@dataclass(frozen=True)
class Case:
    name: str
    data: bytes
    markers: tuple[str, ...]
    ocr_pages: int = 0


def scan(page_number: int, *, high_res=False, rotated=False) -> bytes:
    scale = 2 if high_res else 1
    image = Image.new("RGB", (1550 * scale, 2000 * scale), "white")
    draw = ImageDraw.Draw(image)
    heading = ImageFont.load_default(size=50 * scale)
    body = ImageFont.load_default(size=32 * scale)
    draw.text((120 * scale, 125 * scale), f"Receipt record {page_number:02d}", fill="black", font=heading)
    for row in range(10):
        line = f"Line {row + 1:02d}: Printed instructions for a fictional payment record."
        draw.text((120 * scale, (275 + 104 * row) * scale), line, fill="#262626", font=body)
    draw.text((120 * scale, 1480 * scale), "Email: receipt.audit@example.org", fill="black", font=body)
    if rotated:
        image = image.transpose(Image.Transpose.ROTATE_90)
    out = BytesIO()
    image.save(out, format="PDF", resolution=180 * scale, quality=76)
    image.close()
    return out.getvalue()


def sparse_logo():
    image = Image.new("RGB", (60, 60), "white")
    draw = ImageDraw.Draw(image)
    draw.ellipse((7, 8, 51, 52), fill="#53766d")
    out = BytesIO()
    image.save(out, format="PDF", resolution=72)
    writer = PdfWriter(clone_from=BytesIO(create_pdf("Reference 9041")))
    writer.pages[0].merge_translated_page(PdfReader(BytesIO(out.getvalue())).pages[0], 215, 135)
    data = BytesIO()
    writer.write(data)
    return data.getvalue()


def matrix():
    def native(pages):
        markers = tuple(f"Selectable record {i:02d}" for i in range(1, pages + 1))
        return Case(f"native-{pages}", create_pdf(*markers), markers)

    def scanned(pages):
        return Case(f"scan-{pages}", combine_pdfs(*(scan(i) for i in range(1, pages + 1))),
                    tuple(f"Receipt record {i:02d}" for i in range(1, pages + 1)), pages)

    mixed = []
    markers = []
    for index in range(1, 21):
        if index % 2:
            marker = f"Selectable record {index:02d}"
            mixed.append(create_pdf(marker))
        else:
            marker = f"Receipt record {index:02d}"
            mixed.append(scan(index))
        markers.append(marker)

    protected = PdfWriter(clone_from=BytesIO(create_pdf("Password fixture")))
    protected.encrypt("synthetic-password")
    locked = BytesIO()
    protected.write(locked)
    return [
        native(1), native(10), Case("native-logo", sparse_logo(), ("Reference 9041",)),
        scanned(1), scanned(5), scanned(10), Case("mixed-20", combine_pdfs(*mixed), tuple(markers), 10),
        Case("high-resolution", scan(41, high_res=True), ("Receipt record 41",), 1),
        Case("rotated", scan(42, rotated=True), ("Receipt record 42",), 1),
        Case("corrupt", b"%PDF-1.7\nIncomplete fixture", ()),
        Case("encrypted", locked.getvalue(), ()),
    ]


if __name__ == "__main__":
    import json
    import sys

    target = Path(sys.argv[1])
    target.mkdir(parents=True, exist_ok=True)
    cases = matrix()
    for case in cases:
        (target / (case.name + ".pdf")).write_bytes(case.data)
    print(json.dumps([{"name": case.name, "markers": case.markers, "ocrPages": case.ocr_pages} for case in cases]))

