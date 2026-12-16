"""Single, restartable CPU subprocess for PDF parsing, rendering and OCR."""
from difflib import SequenceMatcher
from io import BytesIO
from multiprocessing import get_context
from multiprocessing.connection import Connection
from os import name as os_name
import re
from time import monotonic

import psutil
from pypdf import PdfReader

from .config import MAX_PAGES, MAX_TEXT
from .documents import DocumentError, extract
from .local_ocr import OcrError, close_ocr_backends, read_image, render_bitmap

PAGE_DEADLINE = 28
OPEN_DEADLINE = 15
MAX_WORKER_RSS = min(704 * 2**20, max(352 * 2**20, psutil.virtual_memory().total // 6))
MAX_WORKER_PRIVATE = 2 * MAX_WORKER_RSS


class WorkerInterrupted(Exception):
    pass


class WorkerCancelled(WorkerInterrupted):
    pass


def clean_text(value):
    return value.replace("\r\n", "\n").replace("\r", "\n").strip()


def _norm_line(value: str) -> str:
    return re.sub(r"\s+", "", value).casefold()


def _merge_native_and_ocr(native: str, scanned: str) -> tuple[str, bool]:
    if not native:
        return scanned, bool(scanned)
    if not scanned:
        return native, False
    native_lines = [_norm_line(line) for line in native.splitlines() if _norm_line(line)]
    native_blob = "".join(native_lines)
    extra = []
    for line in scanned.splitlines():
        cleaned = line.strip()
        token = _norm_line(cleaned)
        if not token:
            continue
        if token in native_blob:
            continue
        if len(token) >= 6 and any(
            len(existing) >= 6 and SequenceMatcher(None, token, existing).ratio() >= 0.72
            for existing in native_lines
        ):
            continue
        extra.append(cleaned)
    if not extra:
        return native, False
    return f"{native}\n" + "\n".join(extra), True


def _has_xobjects(page) -> bool:
    try:
        objects = (page.get("/Resources") or {}).get("/XObject", {})
        if hasattr(objects, "get_object"):
            objects = objects.get_object()
        return bool(objects)
    except Exception:
        return True


class PdfSource:
    def __init__(self, data: bytes):
        self.data = data
        self.renderer = None
        if b"%PDF-" not in data[:1024]:
            raise DocumentError("The file does not have a PDF header.")
        try:
            self.reader = PdfReader(BytesIO(data))
            if self.reader.is_encrypted:
                raise DocumentError("This PDF is password-protected. Open it with its password and export an unlocked copy.")
            self.total = len(self.reader.pages)
            if self.total > MAX_PAGES:
                raise DocumentError(f"Use a PDF with at most {MAX_PAGES} pages.")
        except DocumentError:
            raise
        except Exception:
            raise DocumentError("This PDF could not be opened. Export a new PDF from the original application.") from None

    def close(self):
        if self.renderer is not None:
            self.renderer.close()

    def inspect(self, index):
        import pypdfium2 as pdfium

        if self.renderer is None:
            self.renderer = pdfium.PdfDocument(self.data)
        return self.renderer[index]

    def read(self, index, resend, retry=False, prefer_rapid=False):
        from pypdfium2 import raw

        page = self.reader.pages[index]
        try:
            native = clean_text(page.extract_text() or "")
        except Exception:
            native = ""
        native_chars = sum(char.isalnum() for char in native)
        damaged = any("\ue000" <= char <= "\uf8ff" or char == "\ufffd" for char in native)
        result = {"text": native[:MAX_TEXT + 1], "method": "native", "status": "native", "issue": None, "ocr_seconds": None}

        has_xobjects = _has_xobjects(page)
        if not damaged and not retry:
            if not has_xobjects and native_chars > 0:
                return result
            if has_xobjects and native_chars >= 320:
                return result

        rendered = self.inspect(index)
        try:
            if native_chars == 0 and not has_xobjects and not retry:
                objects = list(rendered.get_objects(max_depth=1))
                for item in objects:
                    item.close()
                if not objects:
                    return {
                        "text": "",
                        "method": "unreadable",
                        "status": "failed",
                        "issue": "No readable text found on this page.",
                        "ocr_seconds": None,
                    }

            if native_chars and not damaged and not retry:
                width, height = rendered.get_size()
                coverage = 0.0
                for item in rendered.get_objects(filter=[raw.FPDF_PAGEOBJ_IMAGE], max_depth=5):
                    try:
                        left, bottom, right, top = item.get_bounds()
                        coverage += max(0, right - left) * max(0, top - bottom)
                    finally:
                        item.close()
                # Standalone logos and decorative graphics are poor reasons to
                # re-read an otherwise usable page.
                threshold = 0.25 if native_chars >= 48 else 0.15
                if width > 0 and height > 0 and coverage < width * height * threshold:
                    return result

            started = monotonic()
            resend(("ocr", result))
            try:
                if retry:
                    with render_bitmap(rendered, dpi=230, max_side=2400) as image:
                        reading = read_image(image, prefer_rapid=prefer_rapid)
                else:
                    with render_bitmap(rendered, dpi=200, max_side=2250) as image:
                        low, high = image.getextrema()
                        reading = read_image(image)
                    if (not reading.usable or reading.crowded_words) and high - low >= 12:
                        provisional = clean_text(reading.text)
                        if sum(char.isalnum() for char in provisional) > native_chars:
                            resend(("ocr", {**result, "text": provisional[:MAX_TEXT + 1], "method": "ocr", "status": "partial"}))
                        with render_bitmap(rendered, dpi=230, max_side=2400) as improved:
                            candidate = read_image(improved)
                        if candidate.rank > reading.rank or (reading.crowded_words and not candidate.crowded_words
                                                             and candidate.rank >= reading.rank * 0.97):
                            reading = candidate
                scanned = clean_text(reading.text)
                if damaged or not native_chars:
                    if sum(char.isalnum() for char in scanned) > native_chars or (damaged and scanned):
                        result.update(text=scanned[:MAX_TEXT + 1], method="ocr", status="ocr")
                else:
                    merged, added = _merge_native_and_ocr(native, scanned)
                    if added:
                        result.update(text=merged[:MAX_TEXT + 1], method="ocr", status="ocr")
                if not result["text"]:
                    result["method"] = "unreadable"
                    result["status"] = "failed"
                    result["issue"] = "No readable text found on this page. Try a clearer scan or retry the page."
                elif result["method"] == "ocr" and not reading.usable:
                    result["status"] = "partial"
                    result["issue"] = "Partially extracted: verify this page or retry it at higher resolution."
            except (ImportError, OSError):
                result["status"] = "partial" if result["text"] else "failed"
                result["issue"] = "Local OCR is unavailable. Run setup.cmd to install its dependencies."
            except (OcrError, RuntimeError, ValueError):
                result["status"] = "partial" if result["text"] else "failed"
                result["issue"] = "Local OCR could not read this page. Try a higher-resolution copy."
            result["ocr_seconds"] = round(monotonic() - started, 3)
            return result
        finally:
            rendered.close()


def worker_loop(connection: Connection):
    import logging
    if os_name == "nt":
        from ctypes import windll

        # Keep a crashed native worker from opening a Windows error dialog.
        windll.kernel32.SetErrorMode(0x0001 | 0x0002)

    logging.getLogger("pypdf").setLevel(logging.CRITICAL + 1)
    source = None
    try:
        connection.send(("ready", None))
        while True:
            command, value = connection.recv()
            try:
                if command == "close":
                    if source is not None:
                        source.close()
                        source = None
                    connection.send(("result", None))
                elif command == "pdf":
                    if source is not None:
                        source.close()
                        source = None
                    source = PdfSource(value)
                    connection.send(("result", source.total))
                elif command == "page":
                    if len(value) == 3:
                        index, retry, prefer_rapid = value
                    else:
                        index, retry = value
                        prefer_rapid = False
                    connection.send(("result", source.read(index, connection.send, retry, prefer_rapid)))
                elif command == "image":
                    data, kind = value
                    output = extract(data, kind)
                    connection.send(("result", output.model_dump()))
            except DocumentError as error:
                connection.send(("error", str(error)))
            except Exception:
                connection.send(("error", "This document page could not be read. Try re-exporting it."))
    except (EOFError, BrokenPipeError):
        pass
    finally:
        if source is not None:
            source.close()
        close_ocr_backends()
        connection.close()


class DocumentWorker:
    """Only the document queue's owner thread uses this connection."""

    def __init__(self, target=worker_loop, page_deadline=PAGE_DEADLINE):
        self.context = get_context("spawn")
        self.target = target
        self.page_deadline = page_deadline
        self.process = None
        self.connection = None
        self.monitor = None

    def _start(self, cancel):
        self.stop()
        parent, child = self.context.Pipe()
        process = self.context.Process(target=self.target, args=(child,), name="PrivacyShield document worker", daemon=True)
        try:
            process.start()
        except BaseException:
            parent.close()
            raise
        finally:
            child.close()
        self.process, self.connection = process, parent
        self.monitor = psutil.Process(process.pid)
        deadline = monotonic() + OPEN_DEADLINE
        while not parent.poll(0.10):
            if cancel():
                self.stop()
                raise WorkerCancelled()
            if not process.is_alive() or monotonic() >= deadline:
                self.stop()
                raise WorkerInterrupted("The local document worker could not start. Try the upload again.")
        if parent.recv()[0] != "ready":
            self.stop()
            raise WorkerInterrupted("The local document worker could not start. Try the upload again.")

    def stop(self):
        if self.connection is not None:
            self.connection.close()
            self.connection = None
        children = []
        if self.monitor is not None:
            try:
                children = self.monitor.children(recursive=True)
            except psutil.Error:
                children = []
        if self.process is not None:
            self.process.join(0.15)
            if self.process.is_alive():
                for child in children:
                    try:
                        child.terminate()
                    except psutil.Error:
                        pass
                self.process.terminate()
                self.process.join(1)
                if self.process.is_alive():
                    self.process.kill()
                    self.process.join()
            for child in children:
                try:
                    if child.is_running():
                        child.kill()
                except psutil.Error:
                    pass
            self.process.close()
            self.process = None
        self.monitor = None

    def call(self, command, value, cancel, on_ocr=None):
        if cancel():
            self.stop()
            raise WorkerCancelled()
        needs_start = self.process is None or not self.process.is_alive()
        if needs_start:
            if command in {"page", "close"}:
                self.stop()
                raise WorkerInterrupted("The document worker stopped. This page can be retried.")
        try:
            if needs_start:
                self._start(cancel)
            deadline = monotonic() + (self.page_deadline if command in {"page", "image"} else OPEN_DEADLINE)
            self.connection.send((command, value))
            while True:
                if cancel():
                    raise WorkerCancelled()
                if monotonic() >= deadline:
                    raise WorkerInterrupted("This page exceeded the local processing time limit. Retry it individually.")
                memory = self.monitor.memory_info()
                if memory.rss > MAX_WORKER_RSS or getattr(memory, "private", 0) > MAX_WORKER_PRIVATE:
                    raise WorkerInterrupted("This page exceeded the local memory limit. Try a simpler or lower-resolution copy.")
                if self.connection.poll(0.10):
                    kind, payload = self.connection.recv()
                    if kind == "ocr":
                        if on_ocr:
                            on_ocr(payload)
                    elif kind == "error":
                        raise DocumentError(payload)
                    else:
                        return payload
        except (EOFError, OSError, psutil.NoSuchProcess) as error:
            self.stop()
            raise WorkerInterrupted("The local document worker stopped. This page can be retried.") from error
        except WorkerInterrupted:
            self.stop()
            raise

