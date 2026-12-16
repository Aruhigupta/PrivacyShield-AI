from io import BytesIO
import time
from time import monotonic

from PIL import Image, ImageDraw, ImageFont
from pypdf import PdfReader, PdfWriter

from app.document_jobs import DocumentJobs
from app.pdf_worker import DocumentWorker, PdfSource


def slow_page_worker(connection):
    """Simulate a native OCR worker stuck on page two until an explicit retry."""
    connection.send(("ready", None))
    while True:
        command, payload = connection.recv()
        if command == "pdf":
            connection.send(("result", 3))
        elif command == "close":
            connection.send(("result", None))
        elif command == "page":
            index, retry = payload
            if index == 1 and not retry:
                connection.send(("ocr", {"text": "", "method": "unreadable", "issue": None, "ocr_seconds": 0}))
                time.sleep(60)
            connection.send(("result", {"text": f"Page {index + 1}", "method": "ocr" if retry else "native",
                                         "issue": None, "ocr_seconds": 0.2 if retry else None}))


def partial_timeout_worker(connection):
    """Emit provisional OCR text for page two before exceeding the deadline."""
    connection.send(("ready", None))
    while True:
        command, payload = connection.recv()
        if command == "pdf":
            connection.send(("result", 2))
        elif command == "close":
            connection.send(("result", None))
        elif command == "page":
            index, retry = payload
            if index == 1 and not retry:
                connection.send(("ocr", {"text": "Partial page 2 draft", "method": "ocr", "issue": None, "ocr_seconds": 0}))
                time.sleep(60)
            connection.send(("result", {"text": f"Page {index + 1}", "method": "ocr" if retry else "native",
                                         "issue": None, "ocr_seconds": 0.2 if retry else None}))


def wait_for(manager, key, predicate):
    deadline = monotonic() + 25
    while monotonic() < deadline:
        snapshot = manager.status(key)
        if predicate(snapshot):
            return snapshot
        time.sleep(0.03)
    raise AssertionError("The local document job did not reach the expected state.")


def test_worker_timeout_preserves_pages_and_retries_only_the_failed_page():
    manager = DocumentJobs(DocumentWorker(target=slow_page_worker, page_deadline=0.65), auto_retries=0)
    try:
        key = manager.submit(b"synthetic test", "pdf")
        partial = wait_for(manager, key, lambda state: state["status"] == "partial")
        assert partial["text"] == "Page 1\n\nPage 3"
        failure = partial["pages"][1]
        assert failure["page"] == 2 and failure["status"] == "failed" and failure["retryable"]
        assert "time limit" in failure["issue"]
        manager.retry(key, 2)
        finished = wait_for(manager, key, lambda state: state["status"] == "complete")
        assert finished["text"] == "Page 1\n\nPage 2\n\nPage 3"
        assert finished["pages"][1]["status"] == "ocr"
        assert finished["pages"][1]["issue"] is None
        assert finished["pages"][1]["retryable"] is False
        assert finished["pages"][0] == partial["pages"][0]
        assert finished["pages"][2] == partial["pages"][2]
    finally:
        manager.close()


def test_partial_text_recovered_before_timeout_is_marked_partial():
    manager = DocumentJobs(DocumentWorker(target=partial_timeout_worker, page_deadline=0.65), auto_retries=0)
    try:
        key = manager.submit(b"synthetic test", "pdf")
        partial = wait_for(manager, key, lambda state: state["status"] == "partial")
        assert "Partial page 2 draft" in partial["text"]
        p2 = partial["pages"][1]
        assert p2["status"] == "partial" and p2["readable"] and p2["retryable"]
        assert p2["issue"] and "Partially extracted" in p2["issue"]
    finally:
        manager.close()


def test_auto_retry_recovers_timeout_page_once_and_bounds_retries():
    manager = DocumentJobs(DocumentWorker(target=slow_page_worker, page_deadline=0.65), auto_retries=1)
    try:
        key = manager.submit(b"synthetic test", "pdf")
        finished = wait_for(manager, key, lambda state: state["status"] == "complete")
        assert finished["text"] == "Page 1\n\nPage 2\n\nPage 3"
        assert [p["status"] for p in finished["pages"]] == ["native", "ocr", "native"]
        assert all(p["issue"] is None and not p["retryable"] for p in finished["pages"])
    finally:
        manager.close()


def test_cancel_running_worker_returns_completed_pages_and_starts_next_job():
    worker = DocumentWorker(target=slow_page_worker)
    manager = DocumentJobs(worker)
    try:
        key = manager.submit(b"synthetic test", "pdf")
        wait_for(manager, key, lambda state: state["phase"] == "ocr")
        original_pid = worker.process.pid
        manager.cancel(key)
        stopped = wait_for(manager, key, lambda state: state["status"] == "cancelled")
        assert stopped["text"] == "Page 1"
        assert worker.process is None
        next_key = manager.submit(b"next synthetic test", "pdf")
        wait_for(manager, next_key, lambda state: state["phase"] == "ocr")
        assert worker.process.pid != original_pid
        manager.cancel(next_key)
        stopped_next = wait_for(manager, next_key, lambda state: state["status"] == "cancelled")
        assert manager._get(next_key).data is None
        assert stopped_next["pages"][0]["retryable"] is False
    finally:
        manager.close()


def test_hybrid_page_with_native_header_and_embedded_scan_preserves_both():
    from .test_privacyshield import create_pdf

    header = "Confidential Customer Verification Record - Branch Mumbai Page 01"
    image = Image.new("RGB", (1100, 620), "white")
    draw = ImageDraw.Draw(image)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 44)
    except OSError:
        font = ImageFont.load_default(size=44)
    draw.text((48, 120), "Email: embedded.scan@example.org", fill="black", font=font)
    draw.text((48, 280), "PAN: ZZZPZ0123Z", fill="black", font=font)
    scan_buf = BytesIO()
    image.save(scan_buf, format="PDF", resolution=180)
    image.close()

    writer = PdfWriter(clone_from=BytesIO(create_pdf(header)))
    writer.pages[0].merge_scaled_page(PdfReader(BytesIO(scan_buf.getvalue())).pages[0], 0.85)
    merged_buf = BytesIO()
    writer.write(merged_buf)

    source = PdfSource(merged_buf.getvalue())
    try:
        result = source.read(0, lambda _event: None)
    finally:
        source.close()
    assert result["method"] == "ocr"
    assert result["status"] == "ocr"
    assert result["issue"] is None
    assert header in result["text"]
    assert result["text"].count("Confidential Customer Verification Record") == 1
    assert "embedded.scan@example.org" in result["text"]
    assert "ZZZPZ0123Z" in result["text"]

