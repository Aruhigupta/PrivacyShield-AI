# PrivacyShield AI — 5-Minute Slide-by-Slide Presentation Script

**Presentation File:** `submission/PrivacyShield_AI_Glitch_Force.pptx`  
**Team Glitch Force:** Dev Vora (Team Leader), Aruhi Gupta, Anshika Pathak, Patevar Divyasra  
**Target Time:** 5 minutes (17 slides, ~15–20 seconds per slide)

---

- **Slide 1 — Title (0:15):**  
  Good afternoon judges. We are **Team Glitch Force** presenting **PrivacyShield AI** for AI Vibeathon 1.0: *"Share your questions. Not your identity."* PrivacyShield AI is a local-first privacy gateway that lets anyone sanitize text and documents before using generative AI—and restore real values locally afterward.

- **Slide 2 — The Problem (0:15):**  
  Today, drafting emails or summarizing documents with AI often means copying raw customer complaints, bank records, or patient notes straight into an external chat window. Once submitted, sensitive names, Aadhaar numbers, PANs, and account credentials leave the user's control.

- **Slide 3 — Problem Scale and Impact (0:20):**  
  Verified industry studies underscore the scale of this risk: Cyberhaven's Q2 2025 report found **34.8%** of corporate data pasted into AI tools contained sensitive data—up sharply from 10.7% two years prior. Across wider cybersecurity incidents, IBM's 2025 Cost of a Data Breach report measures a global average breach cost of **USD 4.44 million**, while India's Press Information Bureau recorded **22.68 lakh cybersecurity incidents in 2024**.

- **Slide 4 — Existing Solutions and Market Gaps (0:15):**  
  Existing tools force trade-offs: manual redaction is slow and error-prone; naive regex misses context and names; irreversible masking breaks downstream usefulness so AI replies lose track of who is who; and cloud DLP proxies still transmit raw user data off-device.

- **Slide 5 — Our Proposed Solution (0:15):**  
  PrivacyShield AI resolves these gaps as a completely local loopback privacy gateway (`127.0.0.1:8765`) with zero cloud dependencies, hybrid Indian + global PII detection, an explainable exposure score, interactive user review, and exact session-scoped restoration.

- **Slide 6 — How It Works (0:20):**  
  Our six-stage user workflow is **Import → Detect → Review → Protect → Share → Restore**. Users bring in typed prompts or multi-page documents, inspect flagged spans, transform them into consistent session tokens, share safely with any external AI, and restore the AI's reply back on their own laptop.

- **Slide 7 — Technical Architecture (0:25):**  
  Here is our actual runtime architecture. A React/TypeScript frontend talks exclusively to a local FastAPI backend. Uploaded files stay in RAM: `pypdf` reads native text page by page while scanned pages run in a memory-guarded worker subprocess using `pypdfium2` + Windows OCR (with `RapidOCR` CPU fallback). Detection combines spaCy `en_core_web_sm 3.8.0` and Presidio with PrivacyShield's custom recognizers and in-memory session mapping. Only the sanitized prompt leaves the device when copied by the user.

- **Slide 8 — AI & Detection Methodology (0:20):**  
  To be transparent, we did **not** train a custom neural network—instead we combine pretrained offline NLP (`en_core_web_sm`) via Presidio with deterministic pattern rules, Verhoeff Aadhaar and base-36 GSTIN checksums, neighboring-label context rules, greeting/sign-off false-positive filters, and priority overlap resolution.

- **Slide 9 — Innovation & Original Contributions (0:20):**  
  Beyond Presidio's core detectors, Team Glitch Force contributed the full-stack guided React workspace, Guardian mascot storytelling, custom Indian/financial/enterprise recognizers, the combinational exposure risk formula, atomic session token reversal, and a resilient hybrid PDF/OCR background job queue.

- **Slide 10 — Product Demonstration (0:15):**  
  These live captures show our actual app with synthetic data: the landing page mascot, live PDF extraction cleanly streaming pages into the editor, highlighted detections beside the exposure breakdown, and restored AI output.

- **Slide 11 — Reversible Privacy Protection (0:20):**  
  Notice how consistent placeholders preserve structure: *"My name is Asha Rao... bank account 4135 2678 9024"* becomes `[[PERSON_01_…]]` and `[[BANK_ACCOUNT_01_…]]`. Even when an external AI writes back with those tokens, local restoration reverses exact session tokens in one pass—and warns if the AI mutated a token.

- **Slide 12 — Technology Stack (0:15):**  
  Everything uses open, standard Windows-friendly local tooling: React 19, TypeScript, Tailwind CSS 4, FastAPI, Pydantic, Presidio 2.2.366, spaCy 3.8.13, pypdf, pypdfium2, Windows Media OCR + RapidOCR/ONNX Runtime, pytest, and Playwright.

- **Slide 13 — Results & Technical Feasibility (0:20):**  
  Our benchmark results are measured, not guessed: **92.31% F1** (36 TP / 3 FP / 3 FN) on the 40-prompt benchmark, **89.08% F1** (53 TP / 6 FP / 7 FN) on a frozen 60-prompt held-out set, **100% round-trip token restoration**, **~0.18–0.56s per OCR page** (~4.07s total for a 7-page ~3.7 MB scanned correspondence PDF), **54/54 backend tests**, and **12/12 Playwright browser tests**.

- **Slide 14 — Target Users, Impact & Scalability (0:15):**  
  Today PrivacyShield AI immediately serves individuals, students, analysts, healthcare/financial workers, and SMBs running locally on Windows. With zero paid API costs per prompt, scaling across individual workstations has near-zero marginal infrastructure cost.

- **Slide 15 — SWOT Analysis (0:15):**  
  Our strengths are local-first design, India-specific coverage, and reversible tokens; our weaknesses are OCR sensitivity to poor scans and heuristic edge cases requiring human review; opportunities include browser extensions and multilingual expansion; threats include rapid native AI DLP features and evolving formats.

- **Slide 16 — Future Roadmap (0:15):**  
  Planned next phases cover multilingual/Devanagari OCR & NER expansion, a Chromium/Edge browser extension intercepting paste events directly inside AI chat tabs, sanitized PDF export preserving visual layout, and policy-pack governance for enterprise teams.

- **Slide 17 — Team & Conclusion (0:10):**  
  Presented by **Team Glitch Force**—Dev Vora (Team Leader), Aruhi Gupta, Anshika Pathak, and Patevar Divyasra. PrivacyShield AI is ready to clone and run on Windows today: *Share your questions. Not your identity.* Thank you!
