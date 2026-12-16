"""Write synthetic browser upload fixtures as base64 JSON."""
import base64
import json

from .ocr_fixtures import combine_pdfs, printed_document
from .test_privacyshield import create_docx, create_pdf


def fixture_payload():
    scan = printed_document("Email: scan.fixture@example.org")
    return {
        "native": create_pdf("Contact pdf-fixture@example.org.", "Second selectable page."),
        "docx": create_docx(),
        "blank": create_pdf(""),
        "scan": scan,
        "mixed": combine_pdfs(create_pdf("First selectable page."),
                              printed_document("Email: rotated.fixture@example.org", rotate=True),
                              create_pdf("Final selectable page.")),
        "png": printed_document("Email: image.fixture@example.org", "PNG"),
        "jpg": printed_document("Email: jpeg.fixture@example.org", "JPEG"),
    }


if __name__ == "__main__":
    print(json.dumps({name: base64.b64encode(data).decode() for name, data in fixture_payload().items()}))
