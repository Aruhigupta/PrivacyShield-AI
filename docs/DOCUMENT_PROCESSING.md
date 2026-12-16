# Local Document Processing Architecture

PrivacyShield AI processes uploaded files (`TXT`, `CSV`, `DOCX`, `PDF`, `PNG`, and `JPEG`) entirely in volatile memory on localhost without writing user documents or sensitive extracted text to disk.

## Extraction Flow

1. **Streaming Intake & Format Verification:** The browser sends raw document bytes to `/api/documents/jobs` over loopback while retaining file metadata in client memory. Uploaded files are bounded to 5 MB, 80 PDF pages, 25 megapixels for images, and 40,000 extracted workspace characters.
2. **Page-by-Page Hybrid PDF Strategy:** Native text layers are extracted per page first via `pypdf`. Pages containing usable selectable text skip OCR completely. Scanned pages, blank/damaged layers, or hybrid pages containing embedded image XObjects alongside headers trigger offline OCR and preserve both native and OCR-derived lines without duplication.
3. **Isolated Memory-Guarded OCR Worker:** OCR executes inside a restartable CPU worker subprocess monitored by `psutil` RSS/private-memory limits and per-page deadlines (`28s`). On Windows, an in-memory persistent `Windows.Media.Ocr` session runs primary recognition with bundled `RapidOCR` (ONNX Runtime) as CPU fallback, plus orientation checks and bounding-box line/paragraph reconstruction.
4. **Live Progressive Workspace Integration:** Extracted pages stream to the UI in source order and populate the **Original text** editor automatically without overwriting manual edits, while supporting cancellation and bounded retries for incomplete/failed pages.

## Research Context Referenced in Product Copy

- **IBM (2025):** *Cost of a Data Breach Report* — USD 4.44 million global average breach cost across studied incidents. [IBM Report](https://www.ibm.com/think/x-force/2025-cost-of-a-data-breach-navigating-ai)
- **Cyberhaven Labs (Q2 2025):** *AI Adoption & Risk Report*, p. 11 — 34.8% sensitive share among corporate data entered into AI tools (vs. 27.4% in 2024 and 10.7% two years prior). [Cyberhaven Report](https://info.cyberhaven.com/hubfs/Content%20PDF/Cyberhaven%20Labs%20-%202025%20AI%20Adoption%20%26%20Risk%20Report.pdf#page=11)
- **Government of India, Press Information Bureau (Oct 2025):** 22.68 lakh cybersecurity incidents reported across India in 2024 across incident categories. [PIB Release](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2176146)
