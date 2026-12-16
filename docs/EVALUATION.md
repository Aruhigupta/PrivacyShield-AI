# Synthetic evaluation

Executed on Windows 11 (AMD64), Python 3.12.6, Presidio Analyzer 2.2.366, spaCy 3.8.13 and en_core_web_sm 3.8.0.

The fixed dataset has **40 fictional prompts** and **39 labeled occurrences**. Cases use their declared profiles or General at 0.40 confidence. Counts are micro-averaged on exact entity type and span. Every predicted occurrence is compared with the authored labels, including extra predictions on negative prompts. The dataset was used during development and is a regression benchmark.

| Metric | Measured result |
| --- | --- |
| True positives | 36 |
| False positives | 3 |
| False negatives | 3 |
| Precision | 92.31% |
| Recall | 92.31% |
| F1 | 92.31% |
| Exact round-trip prompts with detections | 29/29 (100.00%) |
| Prompts with every selected value absent after sanitization | 29/29 (100.00%) |
| Scan latency after warm-up | 15.88 ms median / 27.76 ms p95 |
| Scan, sanitize and restore latency | 16.66 ms median / 28.08 ms p95 |
| Cold analyzer construction | 1464 ms |

Round-trip compares the full restored prompt with the original and verifies the count and warnings. It measures unchanged tokens. AI replies that modify or omit tokens cannot be reconstructed exactly. Timings measure application functions on one local machine and exclude browser transport. Synthetic scores do not estimate accuracy on real documents.

## Exact-span disagreements

| Prompt | False positives | False negatives |
| --- | --- | --- |
| email-obfuscated | — | `EMAIL_ADDRESS: alpha [at] example [dot] org` |
| uncommon-address | `PERSON: Flat 4B`, `PERSON: Rowan Residency` | `ADDRESS: Flat 4B, Rowan Residency, second gate` |
| unlabeled-dob | — | `DATE_OF_BIRTH: 18 April 1992` |
| department-negative | `PERSON: Redwood` | — |

Run from the project root with `.\.venv\Scripts\python.exe -X utf8 backend\evaluate.py`.
