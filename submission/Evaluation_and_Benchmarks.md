# Evaluation & Benchmark Summary

All metrics below were measured locally on Windows 11 x64 (Python 3.12.6, Presidio 2.2.366, spaCy 3.8.13, `en_core_web_sm 3.8.0`) using synthetic test datasets and generated PDF fixtures after all code updates.

---

## 1. PII Detection & Round-Trip Restoration Benchmarks

| Benchmark | Prompts / Occurrences | Precision | Recall | F1 Score | Exact Round-Trip Restoration | Median / p95 Latency (Docs Baseline) |
|---|---:|---:|---:|---:|---:|---|
| **Standard Development Set** (`backend/evaluate.py`) | 40 prompts / 39 entities | **92.31%** | **92.31%** | **92.31%** | **29/29 (100.00%)** | 15.88 ms / 27.76 ms (16.66 ms scan+sanitize+restore) |
| **Frozen Held-Out Set** (`backend/tests/evaluation_holdout.json`) | 60 prompts / 60 entities | **89.83%** | **88.33%** | **89.08%** | **42/42 (100.00%)** | 19.87 ms / 43.43 ms (21.20 ms scan+sanitize+restore) |

*Methodology Notes:* Micro-averaged exact entity-type + Unicode span matching at the default 0.40 confidence threshold across configured profiles. The held-out set was authored after detector rules were finalized to test generalization without tuning on held-out cases.

---

## 2. Hybrid PDF Extraction & Local OCR Performance (`benchmark_pdf.py`)

Measured end-to-end through `/api/documents/jobs` against the live FastAPI server (`PID 35168`) using the Primary Windows Media OCR engine:

| Test Case | Description | Total Time | OCR Pages | OCR s / Page | Peak Total RSS | Completeness & Ordering |
|---|---|---:|---:|---:|---:|---|
| `native-1` | 1-page selectable-text PDF | 1.180s *(incl. cold worker spawn)* | 0 | — | 202.3 MiB | 1/1 ordered |
| `native-10` | 10-page selectable-text PDF | **0.078s** | 0 | — | 202.4 MiB | 10/10 ordered |
| `native-logo` | Native text + embedded logo | **0.071s** | 0 | — | 203.8 MiB | 1/1 ordered |
| `scan-1` | 1-page scanned PDF | 1.152s *(incl. OCR warm-up)* | 1 | 1.062s | 363.2 MiB | 1/1 ordered |
| `scan-5` | 5-page scanned PDF | **0.960s** | 5 | **0.178s** | 420.4 MiB | 5/5 ordered |
| `scan-10` | 10-page scanned PDF | **2.940s** | 10 | **0.283s** | 399.0 MiB | 10/10 ordered |
| `mixed-20` | 20-page mixed native + scanned | **2.894s** | 10 *(10 skipped)* | **0.278s** | 397.7 MiB | 20/20 ordered |
| `high-resolution` | High-resolution scanned PDF | **0.553s** | 1 | 0.516s | 429.0 MiB | 1/1 ordered |
| `rotated` | Rotated 270° scanned page | **0.561s** | 1 | 0.469s | 393.1 MiB | 1/1 ordered |
| `corrupt` | Malformed PDF bytes | 0.011s | 0 | — | 329.6 MiB | Rejected cleanly with actionable message |
| `encrypted` | Password-protected PDF | 0.085s | 0 | — | 330.4 MiB | Rejected cleanly with actionable message |

- **Real-World Dense 7-Page Correspondence Test (Chromium E2E):** A realistic 7-page, ~3.74 MB (`3,739,999` bytes) scanned KYC & email correspondence PDF extracted all 7 pages end-to-end in **4,069 ms (`4.07s`)**, auto-populated cleanly into the editor, and detected every embedded synthetic PII span without false-positive `"Warm Regards"` / `"Customer Support"` person alerts.

---

## 3. Automated Test Suite Coverage
- **Backend (`pytest backend\tests`):** **54/54 tests passed in 22.57s** (covering Indian recognizers, checksum negatives, email greeting/sign-off filters, overlap resolution, reversible restoration, hybrid native+image PDF pages, partial-timeout recovery, bounded auto-retries, worker cancellation, session expiry, CORS origin enforcement, and zero outbound network calls).
- **Browser End-to-End (`npm run test:e2e` in Microsoft Edge):** **12/12 tests passed in 1.2m** (covering landing hero & walkthrough animations, custom text input, drag-and-drop, profiles/scoring, Unicode manual selection, clipboard isolation, the 11-document PDF matrix, 7-page dense correspondence PDF workflow, mobile responsiveness, and reduced motion).
