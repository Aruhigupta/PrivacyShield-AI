# PrivacyShield AI — Project Abstract

**Project Name:** PrivacyShield AI  
**Team Name:** Glitch Force  
**Team Members:** Dev Vora (Team Leader), Aruhi Gupta, Anshika Pathak, Patevar Divyasra  
**Competition:** AI Vibeathon 1.0  
**Tagline:** *Share your questions. Not your identity.*

---

## Abstract

Generative AI tools have become everyday assistants for drafting emails, analyzing invoices, summarizing medical records, and reviewing customer correspondence. However, pasting raw prompts or documents into external AI platforms frequently exposes personally identifiable information (PII), financial account numbers, healthcare references, and business secrets. Existing workflows either rely on error-prone manual redaction, coarse regular-expression scripts that miss context, irreversible masking that destroys prompt utility, or cloud-hosted Data Loss Prevention (DLP) gateways that introduce a new external third party.

**PrivacyShield AI** is a local-first privacy gateway that sits directly between a user and any external AI service on the user's own machine (`127.0.0.1:8765`), requiring no external AI APIs, user accounts, or internet access at runtime. Built with a **React + TypeScript + Tailwind CSS** interface and a **FastAPI** backend powered by **Microsoft Presidio** (`2.2.366`), **spaCy** (`en_core_web_sm 3.8.0`), **pypdf**, **PDFium (`pypdfium2`)**, **Windows Media OCR (`Windows.Media.Ocr`)**, and **RapidOCR (ONNX Runtime)**, PrivacyShield AI inspects text and multi-page documents (TXT, CSV, DOCX, PDF, PNG, JPEG) entirely offline.

Beyond base open-source entity extraction, Team Glitch Force engineered an end-to-end **Import → Detect → Review → Protect → Share → Restore** loop tailored for Indian and global privacy workflows:
- **Hybrid Page-by-Page Document Pipeline:** Extracts native PDF text first, triggers bounded offline OCR only for scanned or hybrid image pages, isolates OCR in a restartable memory-guarded worker subprocess, auto-populates the workspace live, and supports cancellation and single-page retry without duplicating text.
- **India-Specific & Contextual Recognizers:** Adds checksum-validated Aadhaar/PAN/GSTIN support alongside custom Indian mobile numbers, UPI IDs, IFSC codes, bank accounts, Indian passports, Indian driving licences, addresses, dates of birth, customer/employee/invoice/patient references, and currency-qualified amounts.
- **Transparent Exposure Scoring & Guided Review:** Calculates an explainable 0–100 risk score incorporating entity sensitivity, profile multipliers, and high-risk co-occurrence bonuses (identity + payment, contact, or patient data), while letting users accept, ignore, keep as-is, re-categorize, or manually mark missed spans.
- **Consistent Reversible Pseudonymization:** Replaces sensitive values with collision-free session tokens (e.g., `[[PERSON_01_A1B2C3D4]]`) tracked in process memory with a 30-minute idle TTL, enabling exact one-pass restoration of an AI reply back into original values on the user's device.

In verified offline testing, PrivacyShield AI achieves **92.31% F1** on the 40-prompt benchmark and **89.08% F1** on a frozen 60-prompt held-out benchmark with **100% exact round-trip token restoration**, extracts dense multi-page scanned PDFs at **~0.18–0.56s per OCR page**, and passes **54 backend tests** and **12 Playwright browser end-to-end tests**.
