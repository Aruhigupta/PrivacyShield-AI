import json
import socket
from io import BytesIO
from ipaddress import ip_address
from xml.sax.saxutils import escape
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject, TextStringObject

from app import main
from app.local_ocr import engine
from .ocr_fixtures import combine_pdfs, printed_document
from app.anonymize import EXACT_TOKEN, ExistingPlaceholder, InvalidReview, restore, sanitize
from app.schemas import SanitizeInput
from app.sessions import Session, SessionExpired, SessionStore


@pytest.fixture(scope="module")
def service():
    with TestClient(main.create_app(), base_url="http://127.0.0.1") as client:
        assert client.get("/api/ready").status_code == 200
        yield client


def reviewed(text, value, entity="PERSON", **options):
    start = text.index(value)
    return dict(entity=entity, start=start, end=start + len(value), **options)


def session_headers(client):
    result = client.post("/api/session", json={})
    assert result.status_code == 201
    return {"X-PrivacyShield-Session": result.json()["session"]}


def token_list(value):
    return [match.group() for match in EXACT_TOKEN.finditer(value)]


def create_pdf(*texts):
    pdf = PdfWriter()
    name = NameObject
    for text in texts:
        page = pdf.add_blank_page(width=300, height=240)
        if not text:
            continue
        font = DictionaryObject({
            name("/Type"): name("/Font"), name("/Subtype"): name("/Type1"), name("/BaseFont"): name("/Helvetica"),
        })
        page[name("/Resources")] = DictionaryObject({name("/Font"): DictionaryObject({name("/F1"): font})})
        stream = DecodedStreamObject()
        encoded = BytesIO()
        TextStringObject(text).write_to_stream(encoded)
        stream.set_data(b"BT /F1 12 Tf 12 180 Td " + encoded.getvalue() + b" Tj ET")
        page[name("/Contents")] = stream
    data = BytesIO()
    pdf.write(data)
    return data.getvalue()


def create_docx(paragraph="Contact docx-fixture@example.org.", cells=("Employee ID", "HR-4095")):
    source = BytesIO()
    with ZipFile(source, "w") as archive:
        archive.writestr("[Content_Types].xml", '''<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
          <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
          <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
        </Types>''')
        archive.writestr("_rels/.rels", '''<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
          <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
        </Relationships>''')
        row = "".join(f"<w:tc><w:p><w:r><w:t>{escape(cell)}</w:t></w:r></w:p></w:tc>" for cell in cells)
        archive.writestr("word/document.xml", f'''<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
          <w:body><w:p><w:r><w:t>{escape(paragraph)}</w:t></w:r></w:p>
          <w:tbl><w:tr>{row}</w:tr></w:tbl></w:body></w:document>''')
    return source.getvalue()


@pytest.mark.parametrize(("text", "entity", "value"), [
    ("Aadhaar number: 234567890124.", "IN_AADHAAR", "234567890124"),
    ("Use 2345-6789-0124 as the Aadhaar fixture.", "IN_AADHAAR", "2345-6789-0124"),
    ("PAN: ZZZPZ0123Z.", "IN_PAN", "ZZZPZ0123Z"),
    ("Mobile: +91 60000 12345.", "IN_MOBILE", "+91 60000 12345"),
    ("Mobile: 6000012345.", "IN_MOBILE", "6000012345"),
    ("Payment address is receipt.demo@upi.", "IN_UPI", "receipt.demo@upi"),
    ("UPI ID: receipt.demo@mockbank.", "IN_UPI", "receipt.demo@mockbank"),
    ("IFSC: FICT0000420.", "IN_IFSC", "FICT0000420"),
    ("Bank account: 4135 2678 9024.", "IN_BANK_ACCOUNT", "4135 2678 9024"),
    ("GSTIN: 27ZZZPZ0123Z1Z2.", "IN_GSTIN", "27ZZZPZ0123Z1Z2"),
    ("Indian passport: A0000000.", "IN_PASSPORT", "A0000000"),
    ("Driving licence: MH-12-2020-0000123.", "IN_DRIVING_LICENSE", "MH-12-2020-0000123"),
    ("Customer reference: CX-2048.", "CUSTOMER_REF", "CX-2048"),
    ("Invoice number: ZX/2024/0031.", "INVOICE_REF", "ZX/2024/0031"),
    ("Patient ID: MRN-7302.", "PATIENT_REF", "MRN-7302"),
    ("DOB: 18/04/1992.", "DATE_OF_BIRTH", "18/04/1992"),
    ("The delivery address is 24 Cedar Lane.", "ADDRESS", "24 Cedar Lane"),
    ("Send the draft to alpha@example.org.", "EMAIL_ADDRESS", "alpha@example.org"),
    ("Server IP: 192.0.2.42.", "IP_ADDRESS", "192.0.2.42"),
    ("Card number: 4111 1111 1111 1111.", "CREDIT_CARD", "4111 1111 1111 1111"),
])
def test_detectors(service, text, entity, value):
    response = service.post("/api/analyze", json={"text": text})
    assert response.status_code == 200
    assert (entity, value) in {(item["entity"], item["value"]) for item in response.json()["detections"]}


@pytest.mark.parametrize(("text", "category"), [
    ("Aadhaar number: 234567890125.", "IN_AADHAAR"),
    ("Counters: 234567890124 units.", "IN_AADHAAR"),
    ("GSTIN: 27ZZZPZ0123Z1Z7.", "IN_GSTIN"),
    ("Batch serial A0000000.", "IN_PASSPORT"),
    ("Count: 413526789024 total units.", "IN_BANK_ACCOUNT"),
    ("Sample inventory code: CX-2048.", "CUSTOMER_REF"),
    ("Date of birth: 31/02/1992.", "DATE_OF_BIRTH"),
    ("Contact: alex@example.org.", "IN_UPI"),
])
def test_false_positives_are_filtered(service, text, category):
    findings = service.post("/api/analyze", json={"text": text, "categories": [category]}).json()
    assert findings["detections"] == []


def test_email_greetings_and_signoffs_are_not_flagged_as_person(service):
    text = (
        "Dear Sir or Madam,\n\n"
        "Please find the account summary for Asha Rao.\n\n"
        "Warm Regards,\nCustomer Support"
    )
    findings = service.post("/api/analyze", json={"text": text, "profile": "business"}).json()["detections"]
    persons = [item["value"] for item in findings if item["entity"] == "PERSON"]
    assert "Asha Rao" in persons
    for phrase in ("Madam", "Warm Regards", "Customer Support"):
        assert phrase not in persons


def test_overlap_uses_specific_span(service):
    text = "DOB: 18/04/1992. Mobile: +91 60000 12345. The delivery address is 24 Cedar Lane."
    findings = service.post("/api/analyze", json={
        "text": text, "categories": ["DATE_TIME", "DATE_OF_BIRTH", "IN_MOBILE", "PHONE_NUMBER", "ADDRESS", "LOCATION"],
    }).json()["detections"]
    assert {item["entity"] for item in findings} == {"DATE_OF_BIRTH", "IN_MOBILE", "ADDRESS"}
    assert all(left["end"] <= right["start"] for left, right in zip(findings, findings[1:]))


def test_manual_review_and_ignore_and_keep(service):
    text = "🛡 internal Orchid plan: do not flag ABC. Keep contact@example.org."
    reviews = [
        reviewed(text, "Orchid", "OTHER"),
        reviewed(text, "ABC", decision="ignored"),
        reviewed(text, "contact@example.org", "EMAIL_ADDRESS", transform="keep"),
    ]
    result = service.post("/api/sanitize", json={"text": text, "reviews": reviews}, headers=session_headers(service))
    assert result.status_code == 200
    output = result.json()
    assert "Orchid" not in output["text"]
    assert "ABC" in output["text"]
    assert "contact@example.org" in output["text"]
    assert output["before"]["count"] == 2
    assert output["after"]["count"] == 1
    assert output["after"]["score"] < output["before"]["score"]


def test_session_keeps_repeats_stable_and_isolates_distinct_names():
    text = "Asha Rao wrote to Maya Patel. Asha Rao replied."
    span_a = reviewed(text, "Asha Rao")
    span_b = reviewed(text, "Maya Patel")
    last = text.rindex("Asha Rao")
    span_c = {**span_a, "start": last, "end": last + len("Asha Rao")}
    first = Session()
    request = SanitizeInput(text=text, reviews=[span_a, span_b, span_c])
    sanitized = sanitize(request, first)
    tokens = token_list(sanitized.text)
    assert len(tokens) == 3 and tokens[0] == tokens[2] and tokens[0] != tokens[1]
    assert "Asha Rao" not in sanitized.text and "Maya Patel" not in sanitized.text
    assert sanitize(request, first).text == sanitized.text
    assert sanitize(request, Session()).text != sanitized.text
    assert restore(sanitized.text, first).text == text


def test_exact_unknown_and_modified_tokens(service):
    headers = session_headers(service)
    text = "Send to Asha Rao."
    payload = {"text": text, "reviews": [reviewed(text, "Asha Rao")]}
    token = token_list(service.post("/api/sanitize", json=payload, headers=headers).json()["text"])[0]
    naked = token[2:-2]
    unknown = token.replace("PERSON_01_", "PERSON_09_")
    modified = token.lower()
    embedded = f"x{token}y"
    response = f"{token}, {token}! {unknown} | {modified} | {naked} | {embedded}"
    output = service.post("/api/restore", json={"text": response}, headers=headers).json()
    assert output["restored"] == 2
    assert output["text"] == f"Asha Rao, Asha Rao! {unknown} | {modified} | {naked} | {embedded}"
    assert set(output["warnings"]) == {unknown, modified, naked, token}


def test_collision_does_not_reuse_existing_markup():
    session = Session(namespace="0123456789")
    existing = "[[PERSON_01_0123456789]]"
    text = f"{existing} is a label. Asha Rao is the contact."
    result = sanitize(SanitizeInput(text=text, reviews=[reviewed(text, "Asha Rao")]), session)
    assert token_list(result.text) == [existing, "[[PERSON_02_0123456789]]"]
    assert restore(result.text, session).text == text
    with pytest.raises(ExistingPlaceholder):
        sanitize(SanitizeInput(text="x" + result.text, reviews=[]), session)


def test_irreversible_transforms():
    text = "keep|Mask me|REMOVE"
    session = Session()
    changed = sanitize(SanitizeInput(text=text, reviews=[
        reviewed(text, "Mask me", transform="mask"),
        reviewed(text, "REMOVE", transform="redact"),
    ]), session)
    assert changed.text == "keep|•••••••|"
    assert not session.values
    assert changed.after.score == 0


def test_reset_invalidates_mapping(service):
    headers = session_headers(service)
    value = "Asha Rao"
    result = service.post("/api/sanitize", json={"text": value, "reviews": [reviewed(value, value)]}, headers=headers)
    token = result.json()["text"]
    assert service.delete("/api/session", headers=headers).status_code == 204
    assert service.post("/api/restore", json={"text": token}, headers=headers).status_code == 410
    fresh = session_headers(service)
    response = service.post("/api/restore", json={"text": token}, headers=fresh).json()
    assert response == {"text": token, "restored": 0, "warnings": [token]}


def test_restore_accepts_expanded_token_output(service):
    headers = session_headers(service)
    value = "Asha Rao"
    token = service.post(
        "/api/sanitize", json={"text": value, "reviews": [reviewed(value, value)]}, headers=headers,
    ).json()["text"]
    context = "x" * 45_000 + " "
    result = service.post("/api/restore", json={"text": context + token}, headers=headers)
    assert result.status_code == 200
    assert result.json() == {"text": context + value, "restored": 1, "warnings": []}


def test_session_expires(monkeypatch):
    clock = [1]
    monkeypatch.setattr("app.sessions.monotonic", lambda: clock[0])
    sessions = SessionStore()
    key = sessions.create()
    with sessions.use(key):
        pass
    clock[0] += 1801
    with pytest.raises(SessionExpired):
        with sessions.use(key):
            pytest.fail("Expired session still had a mapping")


def test_profiles_and_scoring(service):
    settings = service.get("/api/catalog").json()
    assert {profile["id"] for profile in settings["profiles"]} == {"general", "personal", "financial", "healthcare", "business"}
    text = "Bank account number: 413526789024. IFSC: FICT0000420."
    general = service.post("/api/analyze", json={"text": text}).json()
    financial = service.post("/api/analyze", json={"text": text, "profile": "financial"}).json()
    assert financial["exposure"]["score"] > general["exposure"]["score"]
    filtered = service.post("/api/analyze", json={"text": text, "categories": []}).json()
    assert filtered["detections"] == []


def test_documents(service):
    headers = {"Content-Type": "application/octet-stream"}
    text = service.post("/api/documents?kind=txt", content="Fixture\r\nLine 2".encode("utf-8-sig"), headers=headers)
    assert text.json() == {"text": "Fixture\nLine 2", "warnings": []}
    pdf = service.post("/api/documents?kind=pdf", content=create_pdf("Email: test@example.com", ""), headers=headers)
    assert pdf.status_code == 200
    assert "Email: test@example.com" in pdf.json()["text"]
    assert "page" in pdf.json()["warnings"][0].lower()
    scans = service.post("/api/documents?kind=pdf", content=create_pdf(""), headers=headers)
    assert scans.status_code == 422 and "OCR" in scans.json()["detail"]
    invalid = service.post("/api/documents?kind=pdf", content=b"not a PDF", headers=headers)
    assert invalid.status_code == 422
    oversized = service.post("/api/documents?kind=txt", content=b"a" * (5 * 1024 * 1024 + 1), headers=headers)
    assert oversized.status_code == 413


def test_mixed_pdf_stream_preserves_page_order_and_reports_ocr(service):
    headers = {"Content-Type": "application/octet-stream"}
    data = combine_pdfs(create_pdf("First native page with a selectable text layer."),
                        printed_document("Email: paper.trail@example.org", rotate=True),
                        create_pdf("Last native page."))
    response = service.post("/api/documents/progress?kind=pdf", content=data, headers=headers)
    events = [json.loads(line) for line in response.text.splitlines()]
    assert [event["completed"] for event in events if event.get("phase") == "page"] == [1, 2, 3]
    assert [event["completed"] for event in events if event.get("phase") == "ocr"] == [1]
    text = events[-1]["text"]
    assert text.index("First native") < text.index("paper.trail@example.org") < text.index("Last native")
    detection = service.post("/api/analyze", json={"text": text})
    assert any(item["value"] == "paper.trail@example.org" for item in detection.json()["detections"])


def test_password_protected_pdf_and_bad_image(service):
    headers = {"Content-Type": "application/octet-stream"}
    writer = PdfWriter(clone_from=BytesIO(create_pdf("Encrypted demo fixture.")))
    writer.encrypt("fixture-password")
    data = BytesIO()
    writer.write(data)
    locked = service.post("/api/documents?kind=pdf", content=data.getvalue(), headers=headers)
    assert locked.status_code == 422 and "password-protected" in locked.json()["detail"]
    invalid = service.post("/api/documents?kind=png", content=b"not an image", headers=headers)
    assert invalid.status_code == 422 and "could not be read" in invalid.json()["detail"]


def test_docx_and_csv_extraction(service):
    headers = {"Content-Type": "application/octet-stream"}
    docx = service.post("/api/documents?kind=docx", content=create_docx(), headers=headers)
    assert docx.status_code == 200
    assert docx.json()["text"] == "Contact docx-fixture@example.org.\nEmployee ID\tHR-4095"
    csv = service.post("/api/documents?kind=csv", content=b'Name;Note\r\n"Taylor Lee";"first;second"', headers=headers)
    assert csv.json()["text"] == 'Name;Note\nTaylor Lee;"first;second"'
    multiline = service.post("/api/documents?kind=csv", content=b'a,b\n1,"first\nsecond"', headers=headers)
    assert multiline.json()["text"] == 'a,b\n1,"first\nsecond"'
    ansi = service.post("/api/documents?kind=txt", content="café".encode("cp1252"), headers=headers)
    assert ansi.json()["text"] == "café" and "Windows-1252" in ansi.json()["warnings"][0]
    assert service.post("/api/documents?kind=docx", content=b"corrupt", headers=headers).status_code == 422
    assert service.post("/api/documents?kind=csv", content=b'a,b\n1,"unclosed', headers=headers).status_code == 422
    assert service.post("/api/documents?kind=txt", content=b"x" * 40_001, headers=headers).status_code == 422


def test_new_labeled_rules_and_profile_scoring(service):
    text = "Full name: Arvind Menon\nEmployee ID\tKJ-9923\nDOB: 11 Feb 1988\nSalary: INR 25,000.00"
    general = service.post("/api/analyze", json={"text": text}).json()["detections"]
    assert {item["entity"]: item["value"] for item in general} == {
        "PERSON": "Arvind Menon", "EMPLOYEE_REF": "KJ-9923", "DATE_OF_BIRTH": "11 Feb 1988",
    }
    financial = service.post("/api/analyze", json={"text": text, "profile": "financial"}).json()["detections"]
    assert any(item["entity"] == "FINANCIAL_AMOUNT" and item["value"] == "INR 25,000.00" for item in financial)
    combined = "Arvind Menon paid over UPI using ledger@upi. Email arvy@example.net."
    score = service.post("/api/analyze", json={"text": combined}).json()["exposure"]
    assert score["score"] == 59
    assert "+10 for identity with payment details" in score["explanation"]


def test_invalid_input_suppresses_private_values(service):
    sentinel = "very private sentinel"
    invalid = service.post("/api/analyze", json={"text": sentinel, "profile": sentinel})
    assert invalid.status_code == 422
    assert sentinel not in invalid.text
    assert service.post("/api/analyze", json={"text": " "}).status_code == 422
    assert service.post("/api/analyze", json={"text": "x" * 40_001}).status_code == 422
    assert service.post("/api/analyze", content=sentinel).status_code == 415
    with pytest.raises(InvalidReview):
        sanitize(SanitizeInput(text=sentinel, reviews=[
            reviewed(sentinel, "very private"), reviewed(sentinel, "private sentinel"),
        ]), Session())


def test_api_rejects_foreign_origins(service):
    result = service.post("/api/analyze", headers={"Origin": "https://example.org"}, json={"text": "Asha Rao"})
    assert result.status_code == 403
    assert result.headers["cache-control"] == "no-store"
    other_host = service.get("/api/health", headers={"Host": "example.org"})
    assert other_host.status_code == 400


def test_missing_model_is_graceful_and_never_downloaded(monkeypatch):
    monkeypatch.setattr("spacy.util.is_package", lambda _: False)
    attempts = []
    monkeypatch.setattr("spacy.cli.download", lambda *args, **kwargs: attempts.append(args))
    with TestClient(main.create_app(), base_url="http://127.0.0.1") as client:
        assert client.get("/api/health").status_code == 200
        assert client.get("/api/ready").status_code == 503
        assert client.post("/api/analyze", json={"text": "Asha Rao"}).status_code == 503
    assert attempts == []


def test_unexpected_backend_error_is_generic(service, monkeypatch):
    def fail(*args, **kwargs):
        raise RuntimeError("private internal value")
    monkeypatch.setattr(service.app.state.analyzer, "analyze", fail)
    result = service.post("/api/analyze", json={"text": "private internal value"})
    assert result.status_code == 500
    assert "private internal value" not in result.text


def test_core_workflow_has_no_outbound_connections(monkeypatch):
    activity = []

    def allow_loopback(host):
        if host == "localhost":
            return
        try:
            if ip_address(host).is_loopback:
                return
        except ValueError:
            pass
        activity.append("non-loopback network attempt")
        raise OSError("Outbound networking disabled for this test.")

    def protect_connect(connect):
        def wrapped(sock, address):
            if sock.family in (socket.AF_INET, socket.AF_INET6):
                allow_loopback(address[0])
            return connect(sock, address)
        return wrapped

    getaddrinfo = socket.getaddrinfo

    def protected_dns(host, *args, **kwargs):
        allow_loopback(host)
        return getaddrinfo(host, *args, **kwargs)

    monkeypatch.setattr(socket.socket, "connect", protect_connect(socket.socket.connect))
    monkeypatch.setattr(socket.socket, "connect_ex", protect_connect(socket.socket.connect_ex))
    monkeypatch.setattr(socket, "getaddrinfo", protected_dns)
    engine.cache_clear()
    with TestClient(main.create_app(), base_url="http://127.0.0.1") as client:
        assert client.get("/api/ready").status_code == 200
        headers = session_headers(client)
        text = "Email demo@example.org. Bank account number: 413526789024. Asha Rao replied."
        detections = client.post("/api/analyze", json={"text": text}).json()["detections"]
        assert len(detections) >= 3
        reviews = [{key: item[key] for key in ("entity", "start", "end", "decision", "transform")} for item in detections]
        sanitized = client.post("/api/sanitize", json={"text": text, "reviews": reviews}, headers=headers).json()["text"]
        assert "demo@example.org" not in sanitized
        assert "413526789024" not in sanitized
        assert client.post("/api/restore", json={"text": sanitized}, headers=headers).json()["text"] == text
        assert client.post("/api/documents?kind=pdf", content=create_pdf("Email: demo@example.org"),
                           headers={"Content-Type": "application/octet-stream"}).status_code == 200
        image = client.post("/api/documents?kind=jpg", content=printed_document("Email: offline@example.org", "JPEG"),
                            headers={"Content-Type": "application/octet-stream"})
        assert "offline@example.org" in image.json()["text"]
        assert client.delete("/api/session", headers=headers).status_code == 204
    assert activity == []

