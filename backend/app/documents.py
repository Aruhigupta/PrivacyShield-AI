import csv
from collections.abc import Callable
from io import BytesIO, StringIO
from typing import Literal
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile

from .config import MAX_TEXT
from .local_ocr import OcrError, decode_image, recognize
from .schemas import ExtractOutput



class DocumentError(ValueError):
    pass


class ExtractionCancelled(Exception):
    pass


DocumentKind = Literal["txt", "pdf", "docx", "csv", "png", "jpg", "jpeg"]
Progress = Callable[[int, int, str], None]


WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MAX_WORD_XML = 4 * 1024 * 1024


def decode_text(data: bytes, warnings: list[str]) -> str:
    if data.startswith((b"%PDF-", b"PK\x03\x04", b"\xff\xd8", b"\x89PNG")):
        raise DocumentError("The file contents do not match a text or CSV file.")
    try:
        if data.startswith((b"\xff\xfe", b"\xfe\xff")):
            value = data.decode("utf-16")
        else:
            try:
                value = data.decode("utf-8-sig")
            except UnicodeDecodeError:
                value = data.decode("cp1252")
                warnings.append("Opened this file as Windows-1252. Verify the extracted characters before scanning.")
    except UnicodeError:
        raise DocumentError("Save the file as UTF-8 or UTF-16 with a byte order mark and try again.") from None
    if any((ord(char) < 32 and char not in "\t\r\n\f") or 127 <= ord(char) < 160 for char in value):
        raise DocumentError("The file does not contain supported plain text.")
    return value


def extract_csv(value: str) -> str:
    sample = "\n".join(value[:8192].splitlines()[:20])
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    try:
        # Re-encode cells with ordinary CSV quoting so embedded delimiters,
        # empty fields and multiline values retain their boundaries.
        result = StringIO(newline="")
        writer = csv.writer(result, dialect=dialect, lineterminator="\r\n")
        for row in csv.reader(StringIO(value, newline=""), dialect=dialect, strict=True):
            writer.writerow(row)
            if result.tell() > 2 * MAX_TEXT + 2:
                raise DocumentError(f"Extracted text exceeds {MAX_TEXT:,} characters. Use a shorter file.")
        return result.getvalue().removesuffix("\r\n")
    except csv.Error:
        raise DocumentError("The CSV could not be parsed. Check its quoting and export it again.") from None


def extract_docx(data: bytes) -> str:
    try:
        with ZipFile(BytesIO(data)) as archive:
            if len(archive.infolist()) > 3000:
                raise DocumentError("The DOCX contains too many embedded parts. Export a simpler copy.")
            info = archive.getinfo("word/document.xml")
            if info.file_size > MAX_WORD_XML:
                raise DocumentError("The DOCX document body is too large. Split the document into smaller files.")
            with archive.open(info) as stream:
                xml = stream.read(MAX_WORD_XML + 1)
        if len(xml) > MAX_WORD_XML or b"<!DOCTYPE" in xml.replace(b"\0", b"").upper():
            raise DocumentError("The DOCX contains unsupported document markup.")
        body = ElementTree.fromstring(xml).find(f"{WORD}body")
    except (KeyError, BadZipFile, ElementTree.ParseError, OSError, ValueError, RuntimeError) as error:
        if isinstance(error, DocumentError):
            raise
        raise DocumentError("This DOCX could not be read. Open it in Word and save an unlocked .docx copy.") from None
    if body is None:
        raise DocumentError("This DOCX has no readable document body.")

    def paragraph(node):
        breaks = {f"{WORD}tab": "\t", f"{WORD}br": "\n", f"{WORD}cr": "\n"}
        return "".join((part.text or "") if part.tag == f"{WORD}t" else breaks.get(part.tag, "")
                       for part in node.iter())

    blocks = []
    # Walk body blocks, including content controls. Tables are emitted as rows.
    pending = [body]
    while pending:
        node = pending.pop()
        if node.tag == f"{WORD}p":
            blocks.append(paragraph(node))
        elif node.tag == f"{WORD}tbl":
            for row in node.findall(f"{WORD}tr"):
                cells = [" / ".join(paragraph(p) for p in cell.iter(f"{WORD}p"))
                         for cell in row.findall(f"{WORD}tc")]
                blocks.append("\t".join(cells))
        else:
            pending.extend(reversed(node))
    return "\n".join(blocks)


def extract(data: bytes, kind: DocumentKind, progress: Progress | None = None) -> ExtractOutput:
    warnings = []
    def report(completed, total, phase):
        if progress:
            progress(completed, total, phase)

    if not data:
        raise DocumentError("The file is empty.")
    report(0, 0, "opening")
    if kind in {"txt", "csv"}:
        text = decode_text(data, warnings)
        if kind == "csv":
            text = extract_csv(text)
    elif kind == "docx":
        text = extract_docx(data)
    elif kind in {"png", "jpg", "jpeg"}:
        report(0, 1, "ocr")
        try:
            with decode_image(data, kind) as image:
                text = recognize(image)
        except OcrError as error:
            raise DocumentError(str(error)) from None
        except (ImportError, OSError):
            raise DocumentError("Local OCR is unavailable. Run setup.cmd to install the OCR dependencies.") from None
        except Exception:
            raise DocumentError("This image could not be scanned. Export a clear PNG or JPEG and try again.") from None
        if not text.strip():
            raise DocumentError("Local OCR found no readable text. Try a higher-resolution image with clear, upright text.")
        report(1, 1, "page")
        warnings.append("Text was read by local OCR. Check spelling and identifiers against the original.")
    else:
        raise DocumentError("Choose a TXT, CSV, DOCX, PDF, PNG, or JPEG file.")

    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if not text.strip():
        raise DocumentError("The file contains no text.")
    if len(text) > MAX_TEXT:
        raise DocumentError(f"Extracted text exceeds {MAX_TEXT:,} characters. Use a shorter file.")
    return ExtractOutput(text=text, warnings=warnings)
