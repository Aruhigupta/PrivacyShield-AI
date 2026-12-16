"""Bounded document jobs whose lifetime is independent of any HTTP request."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from threading import Event, RLock
from time import monotonic
from uuid import UUID, uuid4

from .config import MAX_TEXT
from .documents import DocumentError
from .pdf_worker import DocumentWorker, WorkerCancelled, WorkerInterrupted

PROCESSING_KINDS = {"pdf", "png", "jpg", "jpeg"}
ACTIVE = {"queued", "running"}
JOB_TTL = 600
MAX_IN_FLIGHT = 3
MAX_RETAINED = 12


class JobUnavailable(ValueError):
    pass


@dataclass
class DocumentJob:
    kind: str
    data: bytes | None
    retained: bool
    id: UUID = field(default_factory=uuid4)
    status: str = "queued"
    phase: str = "uploaded"
    total: int = 0
    current_page: int | None = None
    pages: dict = field(default_factory=dict)
    events: list = field(default_factory=list)
    text: str = ""
    warnings: list = field(default_factory=list)
    error: str | None = None
    entered: float = field(default_factory=monotonic)
    finished: float | None = None
    cancel: Event = field(default_factory=Event)
    limited: bool = False


class DocumentJobs:
    def __init__(self, worker=None, *, auto_retries: int = 1):
        self.worker = worker or DocumentWorker()
        self.auto_retries = max(0, min(2, auto_retries))
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="document-job")
        self.lock = RLock()
        self.jobs: dict[UUID, DocumentJob] = {}

    def prune(self):
        with self.lock:
            expired = [key for key, job in self.jobs.items()
                       if job.finished is not None and monotonic() - job.finished > JOB_TTL]
            for key in expired:
                del self.jobs[key]

    def _check_capacity(self):
        if sum(job.status in ACTIVE for job in self.jobs.values()) >= MAX_IN_FLIGHT:
            raise JobUnavailable("The local document queue is full. Try again after a current job finishes.")

    def submit(self, data, kind, *, retained=True):
        with self.lock:
            self.prune()
            self._check_capacity()
            if len(self.jobs) >= MAX_RETAINED:
                raise JobUnavailable("The local document queue is full. Clear a previous extraction or try again later.")
            job = DocumentJob(kind, data, retained)
            self.jobs[job.id] = job
            self.executor.submit(self._run, job)
            return job.id

    def _get(self, key):
        self.prune()
        job = self.jobs.get(key)
        if job is None:
            raise JobUnavailable("This extraction session has expired. Upload the file again.")
        return job

    def status(self, key):
        with self.lock:
            job = self._get(key)
            return self._state(job)

    def old_events(self, key, start):
        with self.lock:
            job = self._get(key)
            return job.events[start:], self._state(job)

    def _state(self, job):
        elapsed = (job.finished or monotonic()) - job.entered
        finished_pages = [item for item in job.pages.values() if item.get("status") not in {"pending", "processing"}]
        completed = len(finished_pages)
        ocr_times = [item["ocr_seconds"] for item in finished_pages if item.get("ocr_seconds") is not None]
        remaining = max(0, job.total - completed)
        eta = None
        if job.status == "running" and len(ocr_times) >= 2 and remaining > 0:
            # The remaining pages have not been classified yet.
            eta = sum(ocr_times) / completed * remaining
        live_text = (
            "\n\n".join(item["text"] for _, item in sorted(job.pages.items()) if item.get("text"))[:MAX_TEXT]
            if job.status in ACTIVE else job.text
        )
        return {
            "id": str(job.id), "status": job.status, "phase": job.phase, "total": job.total,
            "completed": completed, "current_page": job.current_page, "elapsed_seconds": round(elapsed, 1),
            "eta_seconds": round(eta, 1) if eta is not None else None,
            "text": live_text, "warnings": job.warnings.copy(), "error": job.error,
            "pages": [
                {"page": page, "status": item.get("status", "pending"), "method": item.get("method"),
                 "issue": item.get("issue"), "ocr_seconds": item.get("ocr_seconds"),
                 "readable": bool(item.get("text")),
                 "retryable": bool(item.get("status") in {"partial", "failed"} and job.data and not job.limited and job.kind == "pdf")}
                for page, item in sorted(job.pages.items())
            ],
        }

    def cancel(self, key):
        with self.lock:
            job = self._get(key)
            if job.status in ACTIVE:
                job.cancel.set()
                if job.status == "queued":
                    job.status = "cancelled"
                    job.finished = monotonic()
                    job.data = None

    def discard(self, key):
        with self.lock:
            job = self.jobs.pop(key, None)
            if job:
                job.cancel.set()
                job.data = None
                job.text = ""
                job.pages.clear()

    def retry(self, key, page):
        with self.lock:
            job = self._get(key)
            if job.status in ACTIVE:
                raise JobUnavailable("Wait for the current PDF extraction to finish before retrying a page.")
            if (
                job.kind != "pdf"
                or not job.data
                or page not in job.pages
                or job.pages[page].get("status") not in {"partial", "failed"}
                or job.limited
            ):
                raise JobUnavailable("This page is not available to retry. Upload the PDF again if needed.")
            self._check_capacity()
            job.status = "queued"
            job.phase = "uploaded"
            job.error = None
            job.entered = monotonic()
            job.finished = None
            job.cancel = Event()
            self.executor.submit(self._run, job, page)

    def _event(self, job, phase, page=None):
        with self.lock:
            job.phase = phase
            job.current_page = page
            done = sum(1 for item in job.pages.values() if item.get("status") not in {"pending", "processing"})
            job.events.append({
                "type": "progress", "phase": {"analyzing": "opening"}.get(phase, phase),
                "completed": page - 1 if page and phase in {"text", "ocr"} else done,
                "total": job.total,
            })

    def _run(self, job, retry_page=None):
        with self.lock:
            if job.cancel.is_set():
                return
            job.status = "running"
            data = job.data
            # A retried page will replace its old result atomically on success.
        self._event(job, "analyzing")
        failure = None
        try:
            if job.kind == "pdf":
                self._read_pdf(job, data, retry_page)
            else:
                self._read_image(job, data)
        except WorkerCancelled:
            pass
        except (DocumentError, WorkerInterrupted) as error:
            failure = str(error)
        except Exception:
            failure = "The local document could not be processed. Try exporting a new copy."
            self.worker.stop()
        finally:
            # Close the worker's PDF handle while keeping its warmed models.
            if job.kind == "pdf":
                try:
                    if self.worker.process is not None:
                        self.worker.call("close", None, job.cancel.is_set)
                except (DocumentError, WorkerInterrupted):
                    self.worker.stop()
            self._finish(job, failure)

    def _normalize_page(self, item: dict) -> dict:
        status = item.get("status")
        text = item.get("text") or ""
        issue = item.get("issue")
        method = item.get("method")
        if status not in {"pending", "processing", "native", "ocr", "partial", "failed", "cancelled"}:
            if issue:
                status = "partial" if text else "failed"
            elif text:
                status = "ocr" if method == "ocr" else "native"
            else:
                status = "failed"
        if status in {"native", "ocr"}:
            issue = None
        if status == "failed" and not issue:
            issue = "No readable text found on this page."
        if status == "partial" and not issue:
            issue = "Partially extracted before completion."
        return {
            "text": text,
            "method": method or ("unreadable" if status == "failed" else "native"),
            "status": status,
            "issue": issue,
            "ocr_seconds": item.get("ocr_seconds"),
        }

    def _read_pdf(self, job, data, retry_page):
        open_pdf = False

        def prepare():
            nonlocal open_pdf
            total = self.worker.call("pdf", data, job.cancel.is_set)
            with self.lock:
                job.total = total
                for num in range(1, total + 1):
                    job.pages.setdefault(
                        num,
                        {"text": "", "method": None, "status": "pending", "issue": None, "ocr_seconds": None},
                    )
            open_pdf = True

        prepare()
        pages = [retry_page] if retry_page else range(1, job.total + 1)
        with self.lock:
            length = sum(len(item["text"]) + 2 for page, item in job.pages.items() if page != retry_page and item.get("text"))
        for page in pages:
            with self.lock:
                previous = job.pages.get(page)
                if previous and not previous.get("text"):
                    job.pages[page]["status"] = "processing"
            self._event(job, "text", page)
            provisional = {"text": "", "method": "unreadable", "status": "failed", "issue": None, "ocr_seconds": None}
            ocr_started = None

            def on_ocr(native):
                nonlocal provisional, ocr_started
                provisional = self._normalize_page(native)
                if provisional["text"]:
                    provisional["status"] = "partial"
                if ocr_started is None:
                    ocr_started = monotonic()
                    self._event(job, "ocr", page)

            attempts = 1 if retry_page is not None else 1 + self.auto_retries
            item = None
            for attempt in range(attempts):
                use_fallback = (retry_page is not None) or (attempt > 0)
                try:
                    if not open_pdf:
                        prepare()
                    raw_item = self.worker.call("page", (page - 1, use_fallback), job.cancel.is_set, on_ocr)
                    item = self._normalize_page(raw_item)
                    if item["status"] in {"native", "ocr"} or attempt + 1 >= attempts:
                        break
                except WorkerCancelled:
                    with self.lock:
                        if not job.retained or job.id in self.jobs:
                            kept = previous if (previous and previous.get("text")) else provisional
                            if kept.get("text"):
                                job.pages[page] = {
                                    **kept,
                                    "status": "partial",
                                    "issue": "Partially extracted before cancellation.",
                                }
                            else:
                                job.pages[page] = {
                                    "text": "",
                                    "method": "unreadable",
                                    "status": "cancelled",
                                    "issue": "Processing was cancelled before this page finished.",
                                    "ocr_seconds": kept.get("ocr_seconds"),
                                }
                    raise
                except (WorkerInterrupted, DocumentError) as error:
                    if isinstance(error, WorkerInterrupted):
                        open_pdf = False
                    if provisional["text"]:
                        item = {
                            **provisional,
                            "status": "partial",
                            "issue": f"Partially extracted: {error}",
                        }
                    else:
                        item = {
                            "text": "",
                            "method": "unreadable",
                            "status": "failed",
                            "issue": str(error),
                            "ocr_seconds": None,
                        }
                    if ocr_started is not None:
                        item["ocr_seconds"] = round(monotonic() - ocr_started, 3)
                    if attempt + 1 >= attempts:
                        break
            assert item is not None
            if item["text"]:
                length += len(item["text"]) + (2 if length else 0)
            with self.lock:
                if job.retained and job.id not in self.jobs:
                    return
                # A failed retry must preserve text that was already available.
                if previous and previous["text"] and (
                    not item["text"] or (item["issue"] and len(item["text"]) < len(previous["text"]))
                ):
                    item["text"] = previous["text"]
                    item["method"] = previous["method"]
                    item["status"] = "partial" if item["issue"] else previous["status"]
                job.pages[page] = item
            self._event(job, "page")
            if length > MAX_TEXT + 2:
                with self.lock:
                    job.limited = True
                break

    def _read_image(self, job, data):
        with self.lock:
            job.total = 1
        self._event(job, "ocr", 1)
        started = monotonic()
        result = self.worker.call("image", (data, job.kind), job.cancel.is_set)
        with self.lock:
            job.pages[1] = {"text": result["text"], "method": "ocr", "status": "ocr", "issue": None,
                            "ocr_seconds": monotonic() - started}
        self._event(job, "page")

    def _finish(self, job, failure):
        self._event(job, "combining")
        with self.lock:
            if job.retained and job.id not in self.jobs:
                return
            if job.cancel.is_set():
                for num, item in job.pages.items():
                    if item.get("status") in {"pending", "processing"}:
                        job.pages[num] = {
                            **item,
                            "status": "partial" if item.get("text") else "cancelled",
                            "issue": "Partially extracted before cancellation." if item.get("text") else "Cancelled.",
                        }
            text = "\n\n".join(item["text"] for _, item in sorted(job.pages.items()) if item["text"])
            issues = [str(page) for page, item in sorted(job.pages.items()) if item.get("status") in {"partial", "failed"}]
            recognized = sum(item.get("method") == "ocr" and bool(item.get("text")) for item in job.pages.values())
            warnings = []
            if recognized and job.kind == "pdf":
                warnings.append(f"Local OCR read {recognized} of {job.total} pages. Check spelling and identifiers against the original.")
            elif recognized:
                warnings.append("Text was read by local OCR. Check spelling and identifiers against the original.")
            if issues:
                warnings.append(f"Some text may be missing on pages {', '.join(issues)}. Check those pages against the original.")
            if len(text) > MAX_TEXT or job.limited:
                job.limited = True
                warnings.append(f"Only the first {MAX_TEXT:,} characters fit in the workspace. Split the PDF to extract the rest.")
            if job.cancel.is_set():
                status = "cancelled"
            elif not text:
                status = "failed"
                failure = failure or "No readable text was found after local OCR. Try a higher-resolution scan with clear, upright text."
            elif issues or failure or job.limited:
                status = "partial"
            else:
                status = "complete"
            job.text, job.status, job.error, job.warnings = text[:MAX_TEXT], status, failure, warnings
            job.phase = "complete"
            job.finished = monotonic()
            if job.cancel.is_set() or not (issues and job.kind == "pdf" and not job.limited and job.retained):
                job.data = None

    def close(self):
        with self.lock:
            for job in self.jobs.values():
                job.cancel.set()
        self.executor.shutdown(wait=True, cancel_futures=True)
        self.worker.stop()
        with self.lock:
            self.jobs.clear()

