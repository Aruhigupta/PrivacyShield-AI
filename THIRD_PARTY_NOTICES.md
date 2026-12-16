# Third-Party Notices and Open-Source Attribution

**PrivacyShield AI** was built by **Team Glitch Force** for **AI Vibeathon 1.0**. Our original contributions cover the guided local privacy gateway workflow, web UI/UX, interactive walkthrough and Guardian mascot, custom Indian/financial/enterprise recognizers, contextual validation filters, exposure risk scoring formula, in-memory reversible pseudonymization/restoration engine, hybrid PDF/OCR extraction queue, and evaluation suites.

We gratefully acknowledge the following open-source projects, models, fonts, and libraries used by PrivacyShield AI. All upstream license texts shipped with this repository are preserved in [`licenses/`](licenses/).

---

## 1. Core Detection & NLP Engine

### Microsoft Presidio (`presidio-analyzer` 2.2.366, `presidio-anonymizer` 2.2.366)
- **License:** MIT License ([`licenses/Presidio-LICENSE.txt`](licenses/Presidio-LICENSE.txt))
- **Upstream Notices:** Preserved verbatim in [`licenses/Presidio-NOTICE.txt`](licenses/Presidio-NOTICE.txt)
- **Upstream Project:** <https://github.com/data-privacy-stack/presidio> (originally <https://github.com/microsoft/presidio>)
- **Usage in PrivacyShield AI:** PrivacyShield AI imports published `presidio-analyzer` and `presidio-anonymizer` Python packages as its underlying NER adapter, regex pattern recognizer framework, Aadhaar Verhoeff checksum utility, predefined global recognizers, and replace/mask/redact operators. The upstream Presidio source repository is unmodified and kept separate from this application.

### spaCy (`spacy` 3.8.13) & `en_core_web_sm` (`3.8.0`)
- **License:** MIT License ([`licenses/Spacy-model-LICENSE.txt`](licenses/Spacy-model-LICENSE.txt))
- **Upstream Sources Notice:** [`licenses/Spacy-model-SOURCES.txt`](licenses/Spacy-model-SOURCES.txt)
- **Usage in PrivacyShield AI:** Pretrained small English pipeline (`tok2vec`, `tagger`, `parser`, `attribute_ruler`, `lemmatizer`, `ner`) used locally for `PERSON`, `GPE`/`LOC`, and optional `DATE`/`TIME` span extraction. No custom model training or fine-tuning is claimed.

---

## 2. Document Extraction, PDF Rendering & OCR

| Component | Version | License | Role |
|---|---:|---|---|
| **pypdf** | 6.8.0 | BSD-3-Clause | Native PDF page text extraction and PDF structural validation |
| **pypdfium2** / PDFium | 5.15.2 | Apache-2.0 / BSD-3-Clause | Local in-memory PDF page bitmap rendering |
| **RapidOCR (`rapidocr-onnxruntime`)** | 1.4.4 | Apache-2.0 | Fallback CPU OCR engine (PaddleOCR-derived ONNX models bundled in wheel) |
| **ONNX Runtime** | 1.32.0 | MIT | Local CPU inference runtime for RapidOCR |
| **Pillow** | 12.2.0 | HPND (MIT-style) | Image decoding, EXIF orientation, grayscale/contrast preprocessing |
| **Windows Media OCR (`Windows.Media.Ocr`)** | Windows OS API | Microsoft Windows Component | Primary offline WinRT OCR engine invoked in-memory on Windows 10/11 |
| **psutil** | 7.2.2 | BSD-3-Clause | Subprocess worker RSS/private memory bounds enforcement |
| **tldextract** | 5.4.0 | BSD-3-Clause | Offline domain suffix parsing (bundled snapshot; network disabled) |
| **phonenumbers** | 9.0.45 | Apache-2.0 | Regional phone number validation (IN, US, GB, CA, AU) |

---

## 3. Web Backend & Frontend Frameworks

| Component | Version | License | License File / Reference |
|---|---:|---|---|
| **FastAPI** | 0.135.1 | MIT | Local loopback REST API server |
| **Uvicorn** | 0.41.0 | BSD-3-Clause | ASGI server serving API and static UI bundle |
| **Pydantic** | 2.12.5 | MIT | Request/response schema validation |
| **React & React DOM** | 19.2.4 | MIT | [`licenses/React-LICENSE.txt`](licenses/React-LICENSE.txt), [`licenses/React-DOM-LICENSE.txt`](licenses/React-DOM-LICENSE.txt), [`licenses/React-Scheduler-LICENSE.txt`](licenses/React-Scheduler-LICENSE.txt) |
| **Tailwind CSS** | 4.2.1 | MIT | [`licenses/Tailwind-LICENSE.txt`](licenses/Tailwind-LICENSE.txt) |
| **Lucide React** | 0.577.0 | ISC (with Feather MIT notice) | [`licenses/Lucide-LICENSE.txt`](licenses/Lucide-LICENSE.txt) |
| **Inter Variable (`@fontsource-variable/inter`)** | 5.2.8 | SIL Open Font License 1.1 | [`licenses/Inter-OFL.txt`](licenses/Inter-OFL.txt) |
| **TypeScript / Vite** | 5.9.3 / 7.3.1 | Apache-2.0 / MIT | Frontend build toolchain |
| **Playwright & pytest** | 1.58.2 / 9.0.2 | Apache-2.0 / MIT | End-to-end browser and backend automated test suites |
