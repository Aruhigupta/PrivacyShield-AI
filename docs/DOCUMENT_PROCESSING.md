# Local document processing

The previous browser uploader and API agreed on a raw binary body. The extraction gap was in the PDF reader's use of embedded page text. A scanned page had no usable text layer, so the parser skipped it and rejected a document if every page was skipped. Mixed PDFs could return only their selectable pages.

1. The browser posts file bytes to the loopback API. The filename is displayed in the workspace.
2. The service validates the declared format and keeps raw bytes and rendered images in process memory. Native PDF text is read page by page with pypdf. For pages without text, or with sparse text and images, PDFium renders a bounded image for local OCR.
3. RapidOCR uses bundled ONNX models and CPU inference. PDF rotation is applied during rendering. EXIF orientation is applied to uploaded images, and weak or sideways results can trigger right-angle retries. Page results are joined in source order with paragraph breaks between pages.
4. The server streams page and OCR progress to the browser. Ready, failed, and cancelled imports leave a clear status. The existing editor and privacy review work on extracted text using the same workflow as pasted content.

Run `setup.cmd` with Python 3.12 x64. The configured wheel versions are pypdfium2 5.15.2, Pillow 12.2.0, RapidOCR ONNX Runtime 1.4.4, and ONNX Runtime 1.32.0 for CPU inference. Setup downloads dependencies. Document processing runs offline after installation.

The OCR engine is tuned for printed text. Dense or faint scans, handwriting, embedded images alongside large blocks of selectable text, and complex layouts can require review. A page that could not be read is flagged. The app exports protected text as TXT. File, page and extracted-character limits are listed in the [README](../README.md).

## Research displayed on the homepage

- IBM’s 2025 Cost of a Data Breach report gives USD 4.44 million as the global average cost across breaches studied. [IBM](https://www.ibm.com/think/x-force/2025-cost-of-a-data-breach-navigating-ai)
- Cyberhaven’s Q2 2025 report gives a 34.8% sensitive share for corporate data entered into AI tools in its observed sample. The same report gives comparison values of 27.4% one year earlier and 10.7% two years earlier. [Cyberhaven report, p. 11](https://info.cyberhaven.com/hubfs/Content%20PDF/Cyberhaven%20Labs%20-%202025%20AI%20Adoption%20%26%20Risk%20Report.pdf#page=11)
- India’s Press Information Bureau reported 22.68 lakh cybersecurity incidents in 2024 in its October 2025 briefing. The figure covers cybersecurity incidents across types. [Government of India, Press Information Bureau](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2176146)

The homepage includes the existing independent evaluation of the detection engine. OCR import and detection on OCR output were tested separately with generated fixtures. [Held-out detection report](EVALUATION_HELD_OUT.md)
