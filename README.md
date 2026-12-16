<p align="center">
  <img src="docs/screenshots/privacyshield-logo.png" alt="PrivacyShield AI Logo" width="84" />
</p>

<h1 align="center">PrivacyShield AI</h1>

<p align="center">
  <strong>Share your questions. Not your identity.</strong><br/>
  A local-first privacy gateway that detects, reviews, and reversibly protects sensitive information in prompts and scanned documents before you use external generative AI.
</p>

<p align="center">
  <strong>Team Glitch Force</strong> · <strong>AI Vibeathon 1.0</strong><br/>
  Built for Windows 10/11 · Runs 100% locally at <code>http://127.0.0.1:8765</code> · Zero external AI APIs required
</p>

---

## 1. Project Overview

**PrivacyShield AI** acts as an on-device privacy checkpoint between everyday users and external generative AI platforms (ChatGPT, Claude, Gemini, Copilot, and others). Before pasting text or uploading a document into an external AI window, PrivacyShield AI inspects the content locally, calculates an explainable privacy exposure score, replaces sensitive fields with consistent session-scoped placeholders (`[[PERSON_01_…]]`, `[[INVOICE_01_…]]`, `[[PAN_01_…]]`), and allows exact one-pass restoration once the AI replies—so useful references stay intact while real identities never leave your device.

- **Project Name:** PrivacyShield AI
- **Team Name:** Glitch Force
- **Competition:** AI Vibeathon 1.0 (Submission: December 2026)
- **Team Members:** Dev Vora *(Team Leader)*, Aruhi Gupta, Anshika Pathak, Patevar Divyasra
- **Presentation & Submission Pack:** [`submission/PrivacyShield_AI_Glitch_Force.pptx`](submission/PrivacyShield_AI_Glitch_Force.pptx) · [`submission/PrivacyShield_AI_Glitch_Force.pdf`](submission/PrivacyShield_AI_Glitch_Force.pdf)

<p align="center">
  <img src="docs/screenshots/01-landing-hero.png" alt="PrivacyShield AI Landing Page with Guardian Mascot" width="90%" />
</p>

---

## 2. Problem Statement

Generative AI tools are now embedded in routine workflows—drafting client correspondence, summarizing discharge records, checking KYC files, and reviewing invoices. When users paste raw emails or documents straight into cloud AI prompts, they frequently expose:

- **Personal Identity Details:** Full names, Aadhaar numbers, PAN cards, passport numbers, driving licences, and dates of birth.
- **Financial Identifiers:** Bank account numbers, IFSC codes, UPI handles, credit card details, and payment amounts.
- **Healthcare & Confidential Business Records:** Patient MRNs, diagnoses, employee IDs, customer references, and invoices.

Once submitted to an external service, sensitive text can be logged, retained per provider policy, or exposed in unintended contexts—creating financial fraud, regulatory compliance, and reputational risks.

### Verified Industry Context
| Metric | Scope & Figure | Source & Year |
|---|---|---|
| **Sensitive Corporate Data Entered into AI Tools** | **34.8%** of data entered in **Q2 2025** (up from **27.4%** in 2024 and **10.7%** two years earlier) | Cyberhaven Labs, *2025 AI Adoption & Risk Report* (p. 11) |
| **Global Data Breach Cost** | **USD 4.44 million** global average cost across studied breaches *(broader cybersecurity breaches, not exclusively AI prompts)* | IBM, *2025 Cost of a Data Breach Report* |
| **Cybersecurity Incident Volume (India)** | **22.68 lakh** cybersecurity incidents reported in **2024** *(across all cybersecurity incident categories)* | Government of India, Press Information Bureau (Oct 2025) |

---

## 3. Existing Solutions and Market Gaps

| Existing Approach | How It Operates | Relevant Limitations for Everyday AI Use |
|---|---|---|
| **Manual Redaction** | User deletes or blacks out fields manually | Time-consuming, misses buried entities inside multi-page PDFs/scans, error-prone under deadlines |
| **Basic Regex Scripts** | Static regular expressions only | Misses natural-language names/locations, lacks contextual verification, produces frequent false positives on ordinary numbers |
| **Conventional One-Way Anonymizers** | Permanent `REDACTED` or `[MASK]` replacement | Breaks conversational continuity—when the AI replies, the user must manually reconstruct which person/account belonged where |
| **Cloud Privacy / DLP Gateways** | Inspects or proxies prompts on vendor infrastructure | Transmits raw user data to an external server, adds latency/subscriptions, and still requires trusting a third-party cloud |

---

## 4. Our Proposed Solution

PrivacyShield AI delivers an offline, single-host privacy loop directly on `http://127.0.0.1:8765`:

1. **Zero-Cloud Document & Prompt Intake:** Accepts pasted text as well as `TXT`, `CSV`, `DOCX`, `PDF` (native, scanned, or hybrid), `PNG`, and `JPEG` files cleanly in process memory.
2. **Hybrid Detection Tailored for Real Workflows:** Combines pretrained English NER with India-specific recognizers, checksum validators, and contextual noise suppression.
3. **Interactive Review & Transparent Risk Score:** Explains *why* content is risky (0–100) and gives users granular control (**Accept**, **Ignore**, **Keep as-is**, category change, or manual span marking).
4. **Reversible Session Pseudonymization:** Replaces entities with deterministic per-session tokens tracked strictly in RAM so AI responses can be pasted back and restored accurately on-device.

---

## 5. Key Implemented Features

- **Custom Text Input:** Rich editable prompt workspace supporting up to 40,000 characters with offline fictional scenarios.
- **Multi-Format Document Upload:** Drag-and-drop or file browser support for `PDF`, `DOCX` (paragraphs + tables), `CSV`, `TXT`, `PNG`, and `JPEG` (up to 5 MB, 80 PDF pages, 25 MP images).
- **Hybrid Page-by-Page PDF & Local OCR Pipeline:** Reads native PDF text per page via `pypdf`, triggers offline OCR (`Windows.Media.Ocr` with `RapidOCR` fallback) only on scanned or hybrid image pages, isolates OCR inside a memory-guarded worker subprocess, auto-populates pages live in page order, and supports cancellation and single-page retry without duplicating text.
- **Hybrid AI Sensitive Data Detection:** Combines pretrained `en_core_web_sm` NER via Microsoft Presidio with pattern-based recognizers.
- **India-Specific & Enterprise Recognizers:** Supports Aadhaar (Verhoeff checksum), PAN (stricter holder-type pattern), GSTIN (base-36 check character), Indian mobile numbers, UPI IDs, IFSC codes, labeled Indian bank accounts, Indian passports, Indian driving licences, street addresses, calendar-validated DOBs, Devanagari/English labeled names, plus employee, customer, invoice, patient IDs, and currency amounts.
- **Contextual Validation:** Suppresses common email greetings/sign-offs (`Warm Regards`, `Customer Support`, `Yours Sincerely`) from `PERSON` spans and prevents false positives on standalone numbers.
- **Privacy Exposure Scoring:** Computes Before vs. After exposure (0–100) from entity weights, profile multipliers, square-root repetition scaling, and identity + payment/contact/patient co-occurrence bonuses.
- **Interactive Detection Review & Manual Selection:** Inspect confidence/category/source offsets, re-categorize entities, mark missed words manually (**Mark selection**), **Ignore** false positives, or mark items **Keep as-is**.
- **Privacy Profiles:** Built-in `General`, `Healthcare`, `Finance`, and `Business` profiles plus customizable threshold, categories, and default operators.
- **Consistent Reversible Pseudonymization & Response Restoration:** Issues collision-safe session tokens (`[[CATEGORY_NN_XXXXXXXXXX]]`) held in volatile process memory (30-min idle expiry) and performs one-pass exact restoration while warning if an external AI modified a token.
- **Interactive Educational Experience:** Built-in **How It Works** sandbox with the animated **Guardian** mascot and live offline detector preview.

---

## 6. AI Architecture and Technology Stack

### Verified Software & Model Versions
| Layer | Technology / Library | Installed Version | Purpose |
|---|---|---:|---|
| **Frontend UI** | React, React DOM, TypeScript | `19.2.4` / `5.9.3` | Interactive landing, walkthrough, workspace, and restore UI |
| **Styling & Icons** | Tailwind CSS, Lucide React, Inter Variable | `4.2.1` / `0.577.0` / `5.2.8` | Responsive accessibility-minded styling & crisp SVG icons |
| **Build Toolchain** | Vite | `7.3.1` | Production bundle served same-origin by FastAPI |
| **Backend API** | FastAPI, Uvicorn, Pydantic | `0.135.1` / `0.41.0` / `2.12.5` | Loopback REST server, host/origin screening & schema validation |
| **NLP & Entity Engine** | Microsoft Presidio (`presidio-analyzer`, `presidio-anonymizer`) | `2.2.366` | NER integration, pattern/lemma framework, replace/mask/redact operators |
| **Pretrained NER Model** | spaCy & `en_core_web_sm` *(no custom training)* | `3.8.13` / `3.8.0` | Offline English pipeline (`tok2vec`, `tagger`, `parser`, `lemmatizer`, `ner`) |
| **PDF & OCR Stack** | `pypdf`, `pypdfium2`, `Windows.Media.Ocr`, `RapidOCR`, `ONNX Runtime`, `Pillow`, `psutil` | `6.8.0` / `5.15.2` / WinRT / `1.4.4` / `1.32.0` / `12.2.0` / `7.2.2` | Native PDF text reading, in-memory PDF rendering, WinRT primary OCR + CPU ONNX fallback, RSS caps |
| **Domain / Phone Helpers** | `phonenumbers`, `tldextract` | `9.0.45` / `5.4.0` | Regional phone validation & offline email suffix checks (network fetch disabled) |
| **Automated Testing** | `pytest`, Playwright (Microsoft Edge) | `9.0.2` / `1.58.2` | 54 backend tests, 2 evaluation datasets, 12 browser E2E tests |

> **Pretrained Inference vs. Custom Algorithms:** PrivacyShield AI **has performed zero custom neural model training or fine-tuning**. General named entities (`PERSON`, `GPE`/`LOC`, `DATE`/`TIME`) come from the unmodified pretrained `en_core_web_sm 3.8.0` pipeline via Presidio's `SpacyNlpEngine`. All India-specific rules, contextual validation filters, greeting suppression, overlap priority logic, risk scoring formulas, reversible token management, and hybrid OCR worker management are deterministic algorithms authored in Python by Team Glitch Force.

### Architecture Diagram
```mermaid
flowchart TD
    UI["React 19 + TypeScript UI (127.0.0.1:8765)"] -->|"Local JSON / Binary Stream"| API["FastAPI Loopback Server"]
    API -->|"Text / Extracted Content"| Hybrid["Hybrid Detection Pipeline"]
    Hybrid -->|"SpacyNlpEngine"| NLP["Pretrained spaCy en_core_web_sm 3.8.0"]
    Hybrid -->|"Presidio PatternRecognizer"| Rules["Predefined + Custom Indian / Context Rules"]
    Rules -->|"Overlap Resolution & Scoring"| Score["Exposure Score (0-100) + Reviewed Spans"]
    API -->|"Background PDF/Image Jobs"| Worker["Isolated DocumentWorker Subprocess (psutil RSS Cap)"]
    Worker -->|"Native Text Check"| Native["pypdf Text Layer"]
    Worker -->|"Scanned / Hybrid Pages"| OCR["pypdfium2 Render -> Windows.Media.Ocr (RapidOCR Fallback)"]
    Score -->|"Transform Selected Spans"| Vault["In-Memory UUID Session Map (30m TTL)"]
    Vault -->|"Single-Pass Exact Restoration"| Restore["Local Restored Output"]
```

### User Workflow Diagram
```mermaid
flowchart LR
    A["1. Import Prompt or PDF/Scan"] --> B["2. Hybrid Local Detect"]
    B --> C["3. Review Highlights & Score"]
    C --> D["4. Generate Session Placeholders"]
    D -. "User copies sanitized text" .-> E["External AI Platform"]
    E -. "User pastes AI reply" .-> F["5. Restore Originals on Device"]
```

---

## 7. Original Contributions vs. Microsoft Presidio

| Capability | Provided by Open-Source Dependencies | Engineered by Team Glitch Force |
|---|---|---|
| **NER & Operators** | `presidio-analyzer` / `anonymizer`, `spacy` (`en_core_web_sm`), `replace` / `mask` / `redact` | Full-stack web app, category allow-lists, exact code-point offset alignment, overlap priority rules |
| **Indian & Enterprise Identifiers** | Upstream Aadhaar Verhoeff math, base PAN/email/credit-card/IP patterns | Stricter PAN pattern, GSTIN base-36 checksum validator, UPI, IFSC, labeled bank accounts, Indian mobile, passport, driving licence, DOB calendar check, street address, Devanagari/English labeled names, employee/customer/invoice/patient IDs, currency amounts |
| **Contextual Accuracy** | Default Presidio lemma context enhancer | Greeting/sign-off filter (`NON_PERSON_PHRASES`), exact word-bounded repeat propagation, profile-driven filtering |
| **Privacy Risk Scoring** | — | Weighted sensitivity + profile multipliers + square-root diminishing returns + co-occurrence combination bonuses (Before vs. After) |
| **Reversible Workflow** | Single-shot encryption/placeholder primitives | Bounded RAM-only UUID vault, collision avoidance, 30-min idle expiry, atomic one-pass exact restoration, modified-token warnings |
| **Document & Hybrid OCR** | `pypdf`, `pypdfium2`, `Windows.Media.Ocr`, `RapidOCR` | Asynchronous job manager, isolated restartable worker subprocess with RSS guards, hybrid native+image merging, auto-populated live editor, cancel & single-page fallback retry |
| **User Experience** | — | Dual-mode editorial UI, animated Guardian SVG mascot, interactive 6-stage sandbox, offline synthetic examples, setup/launch scripts |

Full third-party license attribution is maintained in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md), [`docs/THIRD_PARTY.md`](docs/THIRD_PARTY.md), and [`licenses/`](licenses/).

---

## 8. Installation and Setup (Windows)

### Prerequisites & Supported Versions
- **Operating System:** Windows 10 or Windows 11 (64-bit) *(primary target with native `Windows.Media.Ocr`; CPU `RapidOCR` fallback is bundled automatically)*
- **Git:** Git 2.x for Windows ([git-scm.com](https://git-scm.com/download/win))
- **Python:** **Python 3.12 x64** with the `py` launcher enabled during installation ([python.org/downloads/windows](https://www.python.org/downloads/windows/))
- **Node.js & npm:** **Node.js 22.12 LTS or later** with `npm` ([nodejs.org](https://nodejs.org/))
- **Browser:** Microsoft Edge (standard on Windows 10/11; also used for Playwright E2E checks)
- **Internet Access:** Needed **only once during initial setup** to install pip wheels, the `en_core_web_sm` spaCy wheel, and npm packages. After setup completes, PrivacyShield AI runs 100% offline.

### Quick Start (Recommended One-Step Scripts)
After cloning or extracting the `PrivacyShield-AI` directory, open PowerShell or Command Prompt inside `PrivacyShield-AI`:

```bat
SETUP_PRIVACYSHIELD.bat
START_PRIVACYSHIELD.bat
```

- **`SETUP_PRIVACYSHIELD.bat`**: Verifies Python 3.12+ & Node.js, creates `.venv`, installs pinned backend packages & `en_core_web_sm 3.8.0` only if not already installed, verifies offline OCR availability, installs `frontend/node_modules`, and builds `frontend/dist`. **Safe to rerun anytime** without wiping working dependencies.
- **`START_PRIVACYSHIELD.bat`**: Verifies setup, launches the local FastAPI server (`start.cmd`) on `http://127.0.0.1:8765`, and automatically opens your default browser once `/api/ready` responds `200 OK` *(never reinstalls packages at launch)*.

### Step-by-Step Manual Installation (Copy-Paste Ready)

```powershell
# 1. Clone the repository and enter the PrivacyShield-AI folder
git clone <your-repository-url>
cd PrivacyShield-AI

# 2. Verify prerequisites
py -3.12 --version
node -v
npm.cmd -v

# 3. Create and activate the Python virtual environment
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1

# 4. Install backend dependencies & the pretrained spaCy en_core_web_sm 3.8.0 model
python -m pip install --upgrade pip
pip install -r backend\requirements-dev.txt "https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl"

# 5. Install frontend dependencies & build the static production bundle
Push-Location frontend
npm.cmd ci --no-audit --no-fund
npm.cmd run build
Pop-Location
```

### Environment Variables & OCR Configuration
- **Environment Variables:** None required by default. All settings (loopback host `127.0.0.1`, port `8765`, confidence `0.40`, size limits, 30-min session TTL) use safe local defaults in [`backend/app/config.py`](backend/app/config.py).
- **OCR Engine:** Windows hosts automatically use built-in `Windows.Media.Ocr` (`en-US` / user profile languages) in memory. No separate Tesseract binary is required. If Windows OCR language packs are absent on a system, PrivacyShield automatically falls back to the bundled `RapidOCR` ONNX Runtime models.

### Running, Stopping & Development Mode
- **Production / Normal Launch (serves both API & built React UI on port 8765):**
  ```bat
  START_PRIVACYSHIELD.bat
  ```
  *(or directly: `.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8765 --no-access-log`)*
- **Application URL & Port:** **`http://127.0.0.1:8765`**
- **Frontend Hot-Reload Development Mode (optional):** Run the backend on `127.0.0.1:8765` in terminal 1, then in terminal 2 run:
  ```powershell
  cd frontend
  npm.cmd run dev
  ```
  Vite serves dev UI at `http://127.0.0.1:5173` and proxies `/api` to `127.0.0.1:8765`.
- **Stop & Restart:** Press **`Ctrl+C`** in the server terminal window to shut down the server cleanly (wiping all in-memory session maps and terminating any child worker). Re-run `START_PRIVACYSHIELD.bat` (or `.\start.cmd`) to restart.

### Troubleshooting
| Issue | Cause & Resolution |
|---|---|
| `py -3.12` not found | Install Python 3.12 x64 from python.org checking *"Install launcher for all users"* and *"Add python.exe to PATH"*, or activate `.venv` with explicit Python 3.12 path. |
| `npm.cmd` not recognized | Install Node.js 22 LTS, then open a **new** terminal so `PATH` refreshes. |
| `spacy.load('en_core_web_sm')` fails / `503` on `/api/ready` | Run `.\.venv\Scripts\python.exe -m pip install "https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl"` (or re-run `SETUP_PRIVACYSHIELD.bat`). |
| `WinOCR unavailable` or slow PDF OCR | Ensure English (`en-US`) OCR capability is installed in Windows Settings -> *Time & language -> Language & region*, otherwise PrivacyShield automatically uses bundled CPU RapidOCR. |
| Port `8765` already in use (`WinError 10048`) | Stop any earlier PrivacyShield window (`Ctrl+C`) or find & stop the process on `8765`: `Get-NetTCPConnection -LocalPort 8765 -State Listen` -> `Stop-Process -Id <PID>`. |
| `SETUP_PRIVACYSHIELD.bat` build error in `frontend\dist` | Ensure Node 22.12+ is installed and run `cd frontend && npm.cmd ci && npm.cmd run build`. |

---

## 9. Usage Guide

1. **Launch PrivacyShield AI:** Run `START_PRIVACYSHIELD.bat` and wait for `http://127.0.0.1:8765` to open in your browser.
2. **Enter Text or Upload a Document:** Click **Launch Workspace** (`#workspace`), type/paste text, load a fictional sample, or drop a `PDF`, `DOCX`, `CSV`, `TXT`, `PNG`, or `JPEG` file.
3. **Automatic Document Extraction:** For PDFs/images, compact progress shows filename, pages completed, and elapsed time while extracted text streams live into **Original text** in page order. Expand **Page details** only if you want per-page diagnostics or single-page retries.

<p align="center">
  <img src="docs/screenshots/03-pdf-upload-extraction.png" alt="Automatic PDF Extraction into Workspace" width="90%" />
</p>

4. **Select Profile & Scan:** Choose `General`, `Healthcare`, `Finance`, or `Business`, then click **Scan for sensitive data**.
5. **Review & Modify Detections:** Inspect inline colored highlights and click any span to review category, confidence, and source offsets. Click **Ignore** on false positives, **Keep as-is** for intentional disclosures, or select missed words manually and click **Mark selection**.
6. **Inspect Exposure & Protected Output:** Review the Before vs. After **Privacy exposure** score (0–100) and verify the **Sanitized preview** pane.

<p align="center">
  <img src="docs/screenshots/04-detection-and-protected-preview.png" alt="Detection Highlights, Exposure Score, and Sanitized Preview" width="90%" />
</p>

7. **Copy Protected Prompt to External AI:** Click **Copy sanitized** (or **Download TXT**) and submit only that tokenized prompt to your preferred external AI tool. *(Note: if a PDF had partially extracted/failed pages, PrivacyShield warns you before copying.)*
8. **Paste AI Reply Back:** Open **Response restore** inside the same active browser tab and paste the AI's reply into **AI response**.
9. **Restore Originals Locally:** Click **Restore placeholders** to substitute exact session placeholders back into original values on your machine. Review any warnings if the external AI altered a placeholder token.

<p align="center">
  <img src="docs/screenshots/05-response-restore.png" alt="Offline AI Response Restoration" width="90%" />
</p>

10. **Clear Session:** Click **Clear session -> Clear all session data** when done to erase the in-memory placeholder map and workspace text immediately.

*(You can also explore the 6-step pipeline interactively beforehand in the **How It Works** section on the landing page.)*

<p align="center">
  <img src="docs/screenshots/02-how-it-works.png" alt="Interactive How It Works Pipeline" width="90%" />
</p>

---

## 10. Performance and Evaluation

All results below were verified on Windows 11 x64 (`Python 3.12.6`, `Presidio 2.2.366`, `spaCy 3.8.13`, `en_core_web_sm 3.8.0`) using synthetic test sets and fixtures:

### Detection & Restoration Accuracy
| Evaluation Set | Dataset Size | Precision | Recall | F1 Score | Exact Round-Trip Restore | Report |
|---|---|---:|---:|---:|---:|---|
| **Standard Development Set** (`backend/evaluate.py`) | 40 prompts / 39 entities | **92.31%** | **92.31%** | **92.31%** | **29/29 (100.00%)** | [`docs/EVALUATION.md`](docs/EVALUATION.md) |
| **Frozen Held-Out Set** (`backend/tests/evaluation_holdout.json`) | 60 prompts / 60 entities | **89.83%** | **88.33%** | **89.08%** | **42/42 (100.00%)** | [`docs/EVALUATION_HELD_OUT.md`](docs/EVALUATION_HELD_OUT.md) |

- **Detection Latency (measured in evaluation docs):** `15.88 ms` median (`27.76 ms` p95) on the 40-prompt set and `19.87 ms` median (`43.43 ms` p95) on the 60-prompt held-out set after warm-up.

### PDF Extraction & Local OCR Benchmarks (`backend/benchmark_pdf.py` & E2E)
| Document Case | Total Time | OCR Pages | Avg OCR / Page | Peak Total RSS | Completeness |
|---|---:|---:|---:|---:|---|
| `native-10` (10p text PDF) | **0.078s** | 0 | — | 202.4 MiB | 10/10 ordered |
| `native-logo` (text + logo) | **0.071s** | 0 | — | 203.8 MiB | 1/1 ordered |
| `scan-5` (5p scanned PDF) | **0.960s** | 5 | **0.178s** | 420.4 MiB | 5/5 ordered |
| `scan-10` (10p scanned PDF) | **2.940s** | 10 | **0.283s** | 399.0 MiB | 10/10 ordered |
| `mixed-20` (10p native + 10p scanned) | **2.894s** | 10 | **0.278s** | 397.7 MiB | 20/20 ordered |
| `high-resolution` / `rotated` (270°) | **0.553s / 0.561s** | 1 | 0.516s / 0.469s | 429.0 / 393.1 MiB | 1/1 ordered |
| **7-Page Dense Correspondence (~3.74 MB E2E)** | **4.069s** | 7 | ~0.58s | — | 7/7 extracted & scanned |

### Automated Verification Commands & Results
```powershell
.\.venv\Scripts\python.exe -m pytest -q backend\tests
.\.venv\Scripts\python.exe -X utf8 backend\evaluate.py
.\.venv\Scripts\python.exe -X utf8 backend\evaluate.py --dataset backend\tests\evaluation_holdout.json --held-out
Push-Location frontend; npm.cmd run test:e2e; Pop-Location
```
- **Backend Test Suite:** **54/54 passed** (`pytest`, `22.57s`).
- **Browser End-to-End Suite:** **12/12 passed** (`Playwright + Microsoft Edge`, `1.2m`), verifying zero outbound HTTP requests beyond `http://127.0.0.1:8765`.
- **Methodology & Limitations:** Synthetic prompts evaluate precision/recall accurately against curated fixtures, not real-world enterprise distributions; OCR quality depends on print clarity and resolution, so manual review remains essential.

---

## 11. Privacy and Security Model

- **Local Execution Only:** All parsing, OCR, NLP inference, scoring, pseudonymization, and restoration run inside the loopback FastAPI process and isolated CPU subprocesses (`127.0.0.1:8765`). No analytics, telemetry, external AI APIs, or online suffix/model downloads occur during operation.
- **Volatile Memory Lifecycle:** Uploaded files stay in RAM and are released immediately after extraction. Placeholder maps are tied to random session UUIDs in process memory, never written to disk or browser `localStorage`, auto-expire after 30 minutes of inactivity, and are wiped immediately on **Clear session** or server shutdown.
- **Important Security Boundaries:** PrivacyShield AI reduces accidental PII disclosure—it does **not** guarantee 100% recall or complete security. Items marked **Keep as-is** or **Ignore** remain visible to external AI, indirect textual context can still reveal identity, OS clipboard history/browser extensions remain outside app control, and the exposure score is an assistive risk review metric rather than a formal compliance certification.

---

## 12. SWOT Analysis

| **Strengths** | **Weaknesses** |
|---|---|
| • Local-first loopback runtime (zero cloud APIs)<br>• Hybrid pretrained NER + Indian/contextual rules<br>• Reversible session tokens preserve AI prompt utility<br>• Fast memory-guarded PDF/WinOCR pipeline | • Imperfect automated recall (~89–92% F1 on synthetic sets)<br>• OCR accuracy varies on faint/handwritten scans<br>• English primary NLP; human review still necessary |
| **Opportunities** | **Threats** |
| • Browser extension paste-guard integration<br>• Organization privacy policy templates & presets<br>• Multilingual Indian-language OCR & NER expansion | • Built-in enterprise DLP features from cloud AI vendors<br>• Rapidly evolving identifier formats & obfuscation<br>• Shifting regional privacy/compliance standards |

---

## 13. Future Scope *(Planned — Not Currently Implemented)*

- **Multilingual Detection & OCR:** Expanded regional Indian language NER and Devanagari/indic script OCR beyond English + labeled Hindi fields.
- **Browser Paste-Guard Extension:** Direct Edge/Chrome extension connecting to local `127.0.0.1:8765` so users can protect prompts inside web AI tabs without switching windows.
- **Layout-Preserving Sanitized PDF Export & Additional Formats:** Exporting redacted/pseudonymized PDFs preserving layout, plus `XLSX`/`EML` support.
- **Enterprise Policy Packs & Automated Workflows:** Shareable compliance rulesets and automated privacy gates for team environments without centralizing raw sensitive files.

---

## 14. Team, Competition & Acknowledgements

### Team Glitch Force — AI Vibeathon 1.0
- **Dev Vora** — Team Leader
- **Aruhi Gupta** — Team Member
- **Anshika Pathak** — Team Member
- **Patevar Divyasra** — Team Member

### License & Open-Source Attribution
PrivacyShield AI is licensed under the MIT License ([`LICENSE`](LICENSE)).  
All required open-source copyright notices and upstream attributions—including **Microsoft Presidio** (`presidio-analyzer` & `presidio-anonymizer`, MIT License), **spaCy** (`en_core_web_sm`), **RapidOCR**, **pypdfium2 / PDFium**, **ONNX Runtime**, **React**, **Tailwind CSS**, **Lucide React**, and **Inter Variable**—are preserved in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md), [`docs/THIRD_PARTY.md`](docs/THIRD_PARTY.md), and [`licenses/`](licenses/).
