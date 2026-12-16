# Original Contributions vs. Third-Party Components

PrivacyShield AI integrates published Python and frontend packages (`presidio-analyzer 2.2.366`, `presidio-anonymizer 2.2.366`, `spacy 3.8.13`, `en_core_web_sm 3.8.0`) through their documented public interfaces while keeping all upstream notices preserved under [`THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md) and [`licenses/`](../licenses/).

| Capability | Underlying Open-Source Component | PrivacyShield AI Original Engineering |
| --- | --- | --- |
| **Named Entities & Standard Formats** | Analyzer engine, spaCy NER adapter, email, phone, credit card, IP, and IBAN recognizers | Pretrained offline English pipeline, profile-filtered registry, offline public-suffix email config, greeting/sign-off suppression, and overlap resolution |
| **Aadhaar** | Base candidate recognizer and Verhoeff checksum utility | Preserves checksum validation, supports grouped patterns, and enforces Aadhaar/UID context on compact numbers |
| **PAN** | Base candidate recognizer and context lists | Tightens matching around valid PAN holder-type structures and local context |
| **GSTIN** | Basic 15-character structure recognizer | Enforces PAN-based registration shape and locally computes the base-36 check character |
| **Indian Mobile & Passport** | Regional `phonenumbers` adapter and base passport pattern | Adds dedicated Indian mobile contextual rules (`IN`) and tightly labeled 1-letter/7-digit passport matching |
| **UPI, IFSC, Bank Accounts, Driving Licence & Business Refs** | Extensible recognizer framework | Custom rules for UPI handles, IFSC routing codes, labeled Indian accounts, state/RTO driving licences, invoices, employees, customers, patients, DOBs, and street addresses |
| **Exposure Risk Scoring** | — | Weighted sensitivity score with profile multipliers, diminishing-return scaling, and identity + payment/contact/patient combination bonuses |
| **Reversible Protection** | Single-pass replace, mask, and redact operators | Interactive span review workspace, manual span selection, collision-safe session token vault in RAM, and one-pass exact AI reply restoration |
| **Hybrid Document & OCR Pipeline** | `pypdf`, `pypdfium2`, `Windows.Media.Ocr`, `RapidOCR` | Asynchronous page-by-page extraction queue with memory-guarded subprocess worker, hybrid native+scan merging, auto-populating workspace, cancellation, and bounded single-page retry |

The full product—the editorial React/TypeScript UI, animated Guardian SVG mascot, interactive 6-stage sandbox, local DOCX/CSV/PDF/image intake, exposure analytics, automated evaluation harnesses, and Windows setup/launchers—was designed and implemented independently by Team Glitch Force. [AI Implementation Details](../AI_IMPLEMENTATION.md) · [Held-Out Evaluation](EVALUATION_HELD_OUT.md)
