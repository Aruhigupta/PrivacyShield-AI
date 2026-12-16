# Synthetic evaluation

Executed on Windows 11 (AMD64), Python 3.12.6, Presidio Analyzer 2.2.366, spaCy 3.8.13 and en_core_web_sm 3.8.0.

The fixed dataset has **60 fictional prompts** and **60 labeled occurrences**. Cases use their declared profiles or General at 0.40 confidence. Counts are micro-averaged on exact entity type and span. Every predicted occurrence is compared with the authored labels, including extra predictions on negative prompts. Labels and prompts were written after detector changes were frozen. No recognizer was tuned on this set.

| Metric | Measured result |
| --- | --- |
| True positives | 53 |
| False positives | 6 |
| False negatives | 7 |
| Precision | 89.83% |
| Recall | 88.33% |
| F1 | 89.08% |
| Exact round-trip prompts with detections | 42/42 (100.00%) |
| Prompts with every selected value absent after sanitization | 42/42 (100.00%) |
| Scan latency after warm-up | 19.87 ms median / 43.43 ms p95 |
| Scan, sanitize and restore latency | 21.20 ms median / 43.44 ms p95 |
| Cold analyzer construction | 1197 ms |

Round-trip compares the full restored prompt with the original and verifies the count and warnings. It measures unchanged tokens. AI replies that modify or omit tokens cannot be reconstructed exactly. Timings measure application functions on one local machine and exclude browser transport. Synthetic scores do not estimate accuracy on real documents.

## Exact-span disagreements

| Prompt | False positives | False negatives |
| --- | --- | --- |
| hindi-mail | — | `PERSON: रूही` |
| uk-phone | `LOCATION: London` | — |
| email-ambiguous | — | `EMAIL_ADDRESS: sales at example dot net` |
| aadhaar-unsupported-sep | — | `IN_AADHAAR: 2345.6789.0124` |
| account-line | — | `IN_BANK_ACCOUNT: 006218459012` |
| iban | `LOCATION: checksum` | — |
| passport-negative | `PERSON: J43 02910` | — |
| address-unit | — | `ADDRESS: 3B Fern Residency, Harbour District` |
| invoice-alt | — | `INVOICE_REF: ZW-80/9112` |
| ambiguous-product | `PERSON: Brookfield` | — |
| numeric-only | `PHONE_NUMBER: 9123480056` | — |
| manual-language | `PERSON: जोशी` | `PERSON: प्राची जोशी` |

Run from the project root with `.\.venv\Scripts\python.exe -X utf8 backend\evaluate.py --dataset backend\tests\evaluation_holdout.json --held-out`.
