# Functional audit

## Causes and corrections

After scanning, the source pane switched from a textarea to a read-only highlight rendering. The small edit button was the way back. The review screen now presents explicit edit and highlight controls, focuses the textarea on edit, and keeps the editor available when there are no highlights. Clipboard import inserts at the caret or replaces the selection. An actual source edit invalidates detections and disables the previous preview and exports until the new content is reviewed.

The picker, frontend request, API parameter, and extractor supported only TXT and PDF. Extraction errors relied on a general page message, and there was no drop target. The import area now offers picking or dropping TXT, CSV, DOCX and text PDFs. It displays the filename, in-progress extraction, and actionable errors. Failed imports leave the current draft intact. DOCX paragraphs and table rows and CSV records are extracted locally. Browser-to-API transfer still uses raw bytes and the filename remains in the browser.

The previous rescan discarded automatic review decisions. It now carries forward category corrections, ignores, and transformations for exact surviving spans. Review filters change the visible list independently of the transformation selection.

## Verification map

| Area | Regression coverage |
| --- | --- |
| New sources | Browser typing, keyboard clipboard paste, Paste button, editing, clearing, rescan, stale preview invalidation |
| Documents | Browser file picker for PDF, DOCX and TXT, CSV drop, corrupt DOCX, oversized TXT, image and scanned-PDF guidance. Backend also verifies multiline CSV and Windows-1252 |
| Detection and review | Built-in examples and arbitrary inputs, category filters, confidence, exact highlights, Unicode manual marking, ignore, accept, relabel, mask, and keep |
| Profiles and exposure | Profile selection, defaults, numeric before/after updates, category contributions and combination points |
| Outputs and restore | Repeated tokens, distinct values and sessions, browser copy and TXT file bytes, arbitrary reply restoration, modified and unknown warnings, session reset |
| Failures and locality | Simulated browser connection failure and retry, unavailable-model startup, redacted errors, local HTTP asset requests and outbound connection guard |
| Layout | Browser runs at desktop and mobile widths, with the workspace and restoration screens also inspected visually |

[Model and confidence audit](../AI_IMPLEMENTATION.md) · [All held-out discrepancies and measurements](EVALUATION_HELD_OUT.md) · [Original-set regression measurements](EVALUATION.md)

