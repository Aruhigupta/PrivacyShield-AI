# Functional Verification Coverage

PrivacyShield AI enforces end-to-end reliability across document intake, entity detection, interactive review, reversible protection, and offline locality guarantees.

## Automated Regression Matrix

| Area | Verified Coverage |
| --- | --- |
| **Text Intake & Editing** | Direct typing, clipboard paste, caret insertion, sample loading, clean session resets, and automatic invalidation of stale previews after source edits |
| **Multi-Format Documents** | Native `PDF`, scanned `PDF`, mixed `PDF`, hybrid native+scan `PDF`, rotated/high-res `PDF`, corrupt/encrypted `PDF` rejection, `DOCX` paragraphs/tables, multiline `CSV`, `TXT` (`UTF-8` & `Windows-1252`), `PNG`/`JPEG` |
| **Worker Resilience** | Partial-text timeout preservation (`partial` status), bounded auto-retry recovery, user cancellation cleanup, and single-page retry without duplicate text |
| **Detection & Contextual Filters** | Indian identifiers (Aadhaar, PAN, GSTIN, mobile, UPI, IFSC, bank account, passport, driving licence), greetings/sign-offs filtering, overlap resolution, Unicode code-point manual selection |
| **Profiles & Exposure Scoring** | `General`, `Healthcare`, `Finance`, and `Business` presets, numeric Before vs. After updates, co-occurrence combination bonuses |
| **Pseudonymization & Restoration** | Consistent per-session tokens, collision checks, one-pass exact restoration, warnings for modified/unknown tokens, TXT download/clipboard parity |
| **Security & Offline Isolation** | Origin checks rejecting foreign requests, redacted backend error responses, and network monitors asserting zero outbound HTTP calls during core workflows |

Related documentation: [AI Implementation](../AI_IMPLEMENTATION.md) · [Evaluation](EVALUATION.md) · [Held-Out Evaluation](EVALUATION_HELD_OUT.md)
