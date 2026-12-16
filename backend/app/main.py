import asyncio
import json
import logging
from contextlib import asynccontextmanager, suppress
from dataclasses import asdict
from threading import Event
from typing import Annotated
from uuid import UUID

from fastapi import FastAPI, Header, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import Headers, MutableHeaders

from .analyzer import PrivacyAnalyzer, TooManyDetections
from .anonymize import ExistingPlaceholder, InvalidReview, restore, sanitize
from .catalog import CATEGORIES, PROFILES, profile_categories
from .config import ALLOWED_ORIGINS, MAX_JSON, MAX_RESTORE_TEXT, MAX_TEXT, MAX_UPLOAD, STATIC
from .document_jobs import ACTIVE, PROCESSING_KINDS, DocumentJobs, JobUnavailable
from .documents import DocumentError, DocumentKind, ExtractionCancelled, extract
from .schemas import (
    AnalyzeInput, AnalyzeOutput, CatalogOutput, CategoryOutput, ExtractOutput, Input,
    ProfileOutput, RestoreInput, RestoreOutput, SanitizeInput, SanitizeOutput, SessionOutput, Status,
)
from .sessions import SessionCapacity, SessionExpired, SessionStore

SessionKey = Annotated[UUID, Header(alias="X-PrivacyShield-Session")]
LOGGER = logging.getLogger("privacyshield")
for name in ("presidio-analyzer", "presidio-anonymizer", "pypdf"):
    logging.getLogger(name).setLevel(logging.CRITICAL + 1)


class LocalApi:
    """Enforce same-device web origins and bound request buffers before JSON parsing."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        path = scope["path"]
        headers = Headers(scope=scope)
        is_api = path.startswith("/api/")

        async def protect(message):
            if message["type"] == "http.response.start":
                response = MutableHeaders(scope=message)
                response["X-Content-Type-Options"] = "nosniff"
                response["Referrer-Policy"] = "no-referrer"
                response["X-Frame-Options"] = "DENY"
                response["Cache-Control"] = "no-store"
                response["Content-Security-Policy"] = (
                    "default-src 'self'; script-src 'self'; style-src 'self'; font-src 'self'; "
                    "img-src 'self' blob:; connect-src 'self'; object-src 'none'; "
                    "base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
                )
            await send(message)

        async def reject(status, message):
            await JSONResponse({"detail": message}, status_code=status)(scope, receive, protect)

        if is_api and headers.get("origin") not in (None, *ALLOWED_ORIGINS):
            return await reject(403, "This origin cannot access the local API.")
        if is_api and scope["method"] == "POST":
            is_upload = path in {"/api/documents", "/api/documents/progress", "/api/documents/jobs"}
            limit = MAX_UPLOAD if is_upload else MAX_JSON
            expected_type = "application/octet-stream" if is_upload else "application/json"
            if headers.get("content-type", "").split(";")[0].strip().lower() != expected_type:
                return await reject(415, "Unsupported request content type.")
            length = headers.get("content-length")
            if length and (not length.isdecimal() or len(length) > 10 or int(length) > limit):
                return await reject(413, "This upload or request exceeds the size limit.")

            body = bytearray()
            while True:
                message = await receive()
                if message["type"] == "http.disconnect":
                    return
                chunk = message.get("body", b"")
                if len(body) + len(chunk) > limit:
                    return await reject(413, "This upload or request exceeds the size limit.")
                body.extend(chunk)
                if not message.get("more_body"):
                    break
            buffered = bytes(body)

            async def replay():
                nonlocal buffered
                if buffered is not None:
                    data, buffered = buffered, None
                    return {"type": "http.request", "body": data, "more_body": False}
                return await receive()

            receive_body = replay
        else:
            receive_body = receive
        try:
            await self.app(scope, receive_body, protect)
        except Exception:
            # Avoid raw tracebacks from data-dependent request paths.
            LOGGER.error("An unexpected local request error occurred.")
            await reject(500, "The local service could not complete the request. Try again.")


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.sessions = SessionStore()
    app.state.documents = DocumentJobs()
    try:
        app.state.analyzer = await run_in_threadpool(PrivacyAnalyzer)
    except Exception:
        app.state.analyzer = None
        LOGGER.error("The analyzer could not initialize. Run setup to install the local English model.")

    async def expire_sessions():
        while True:
            await asyncio.sleep(30)
            await run_in_threadpool(app.state.sessions.prune)
            app.state.documents.prune()

    task = asyncio.create_task(expire_sessions())
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
        app.state.sessions.clear_all()
        await run_in_threadpool(app.state.documents.close)


def create_app() -> FastAPI:
    app = FastAPI(title="PrivacyShield AI", lifespan=lifespan, docs_url=None, redoc_url=None)
    app.add_middleware(CORSMiddleware, allow_origins=ALLOWED_ORIGINS,
                       allow_methods=["GET", "POST", "DELETE"],
                       allow_headers=["Content-Type", "X-PrivacyShield-Session"])
    app.add_middleware(LocalApi)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @app.exception_handler(RequestValidationError)
    async def validation_error(_request, _error):
        return JSONResponse({"detail": "Invalid input. Check text length, options and span positions."}, status_code=422)

    @app.get("/api/health", response_model=Status)
    def health():
        return Status(status="ok", local_processing=True)

    @app.get("/api/ready", response_model=Status)
    def ready(request: Request, response: Response):
        if request.app.state.analyzer is None:
            response.status_code = 503
            return Status(status="unavailable", local_processing=True)
        return Status(status="ready", local_processing=True)

    @app.get("/api/catalog", response_model=CatalogOutput)
    def catalog():
        return CatalogOutput(
            categories=[CategoryOutput(id=key, **asdict(category)) for key, category in CATEGORIES.items()],
            profiles=[
                ProfileOutput(id=key, label=label, description=description, weights=weights,
                              categories=profile_categories(key), threshold=0.4)
                for key, (label, description, weights) in PROFILES.items()
            ],
            max_text=MAX_TEXT, max_restore_text=MAX_RESTORE_TEXT, max_upload=MAX_UPLOAD,
        )

    @app.post("/api/analyze", response_model=AnalyzeOutput)
    def analyze(payload: AnalyzeInput, request: Request):
        analyzer = request.app.state.analyzer
        if analyzer is None:
            raise HTTPException(503, "The local detector is unavailable. Run setup and restart the application.")
        try:
            return analyzer.analyze(payload)
        except TooManyDetections:
            raise HTTPException(422, "This text contains too many detections. Scan a smaller section.") from None

    @app.post("/api/documents", response_model=ExtractOutput)
    async def documents(request: Request, kind: DocumentKind):
        data = await request.body()
        if kind in PROCESSING_KINDS:
            manager = request.app.state.documents
            key = submit_document(manager, data, kind, retained=False)
            try:
                while True:
                    result = manager.status(key)
                    if result["status"] not in ACTIVE:
                        if result["text"]:
                            return ExtractOutput(text=result["text"], warnings=result["warnings"])
                        raise HTTPException(422, result["error"] or "Document extraction was cancelled.")
                    if await request.is_disconnected():
                        raise HTTPException(422, "Document extraction was cancelled.")
                    await asyncio.sleep(0.08)
            finally:
                manager.discard(key)
        try:
            return await run_in_threadpool(extract, data, kind)
        except DocumentError as error:
            raise HTTPException(422, str(error)) from None

    def submit_document(manager, data, kind, *, retained=True):
        if not data:
            raise HTTPException(422, "The file is empty.")
        try:
            return manager.submit(data, kind, retained=retained)
        except JobUnavailable as error:
            raise HTTPException(429, str(error)) from None

    @app.post("/api/documents/jobs", status_code=202)
    async def new_document_job(request: Request, kind: DocumentKind):
        if kind not in PROCESSING_KINDS:
            raise HTTPException(422, "Use the basic extractor for TXT, CSV or DOCX.")
        return {"id": submit_document(request.app.state.documents, await request.body(), kind)}

    @app.get("/api/documents/jobs/{key}")
    def document_status(request: Request, key: UUID):
        try:
            return request.app.state.documents.status(key)
        except JobUnavailable as error:
            raise HTTPException(404, str(error)) from None

    @app.delete("/api/documents/jobs/{key}", status_code=204)
    def cancel_document(request: Request, key: UUID):
        try:
            request.app.state.documents.cancel(key)
        except JobUnavailable as error:
            raise HTTPException(404, str(error)) from None
        return Response(status_code=204)

    @app.delete("/api/documents/jobs/{key}/data", status_code=204)
    def discard_document(request: Request, key: UUID):
        request.app.state.documents.discard(key)
        return Response(status_code=204)

    @app.post("/api/documents/jobs/{key}/retry", status_code=202)
    def retry_document(request: Request, key: UUID, page: int):
        try:
            request.app.state.documents.retry(key, page)
        except JobUnavailable as error:
            raise HTTPException(409, str(error)) from None
        return {"id": key}

    @app.post("/api/documents/progress")
    async def document_progress(request: Request, kind: DocumentKind):
        data = await request.body()

        if kind in PROCESSING_KINDS:
            manager = request.app.state.documents
            key = submit_document(manager, data, kind, retained=False)

            async def document_events():
                seen = 0
                try:
                    while True:
                        updates, result = manager.old_events(key, seen)
                        seen += len(updates)
                        for update in updates:
                            yield json.dumps(update, ensure_ascii=False) + "\n"
                        if result["status"] not in ACTIVE:
                            event = ({"type": "result", "text": result["text"], "warnings": result["warnings"]}
                                     if result["text"] else {"type": "error", "message": result["error"] or "Document extraction was cancelled."})
                            yield json.dumps(event, ensure_ascii=False) + "\n"
                            return
                        await asyncio.sleep(0.08)
                finally:
                    manager.discard(key)

            return StreamingResponse(document_events(), media_type="application/x-ndjson")

        async def events():
            loop = asyncio.get_running_loop()
            queue = asyncio.Queue()
            cancelled = Event()

            def send(value):
                loop.call_soon_threadsafe(queue.put_nowait, value)

            def progress(completed, total, phase):
                if cancelled.is_set():
                    raise ExtractionCancelled()
                send({"type": "progress", "completed": completed, "total": total, "phase": phase})

            def process():
                try:
                    result = extract(data, kind, progress)
                    send({"type": "result", **result.model_dump()})
                except ExtractionCancelled:
                    pass
                except DocumentError as error:
                    send({"type": "error", "message": str(error)})
                except Exception:
                    send({"type": "error", "message": "Document processing failed. Try exporting a new copy."})
                finally:
                    send(None)

            worker = asyncio.create_task(asyncio.to_thread(process))
            try:
                while (event := await queue.get()) is not None:
                    yield json.dumps(event, ensure_ascii=False) + "\n"
                await worker
            finally:
                cancelled.set()

        return StreamingResponse(events(), media_type="application/x-ndjson")

    @app.post("/api/session", response_model=SessionOutput, status_code=201)
    def start_session(_payload: Input, request: Request):
        try:
            return SessionOutput(session=request.app.state.sessions.create())
        except SessionCapacity:
            raise HTTPException(429, "Too many local sessions. Clear an existing session or wait for an idle session to expire.") from None

    @app.delete("/api/session", status_code=204)
    def clear_session(request: Request, session: SessionKey):
        request.app.state.sessions.clear(session)
        return Response(status_code=204)

    @app.post("/api/sanitize", response_model=SanitizeOutput)
    def sanitize_text(payload: SanitizeInput, request: Request, session: SessionKey):
        try:
            with request.app.state.sessions.use(session) as record:
                return sanitize(payload, record)
        except SessionExpired:
            raise HTTPException(410, "The local token session expired. Clear the session and scan again.") from None
        except SessionCapacity:
            raise HTTPException(422, "The session token limit was reached. Finish restoration before clearing the session.") from None
        except InvalidReview:
            raise HTTPException(422, "Review spans must be non-overlapping, non-blank and inside the original text.") from None
        except ExistingPlaceholder:
            raise HTTPException(409, "The original text contains a placeholder already issued in this session. Remove it or paste the original text.") from None

    @app.post("/api/restore", response_model=RestoreOutput)
    def restore_text(payload: RestoreInput, request: Request, session: SessionKey):
        try:
            with request.app.state.sessions.use(session) as record:
                return restore(payload.text, record)
        except SessionExpired:
            raise HTTPException(410, "The local token session expired. Its original values are no longer available.") from None

    if (STATIC / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=STATIC / "assets"), name="assets")

    @app.get("/shield.svg", include_in_schema=False)
    def shield():
        path = STATIC / "shield.svg"
        if not path.is_file():
            raise HTTPException(404)
        return FileResponse(path)

    @app.get("/", include_in_schema=False)
    def index():
        path = STATIC / "index.html"
        if not path.is_file():
            raise HTTPException(503, "The browser interface has not been built. Run setup.cmd.")
        return FileResponse(path)

    return app


app = create_app()
