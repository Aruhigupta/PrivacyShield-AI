# Original contributions and Presidio audit

The extracted reference was inspected before implementation. The relevant upstream packages are `presidio-analyzer` and `presidio-anonymizer`. The local checkout was a read-only reference and the application uses published 2.2.366 wheels. The upstream project originated at Microsoft and is now maintained under Data Privacy Stack. [Current upstream](https://github.com/data-privacy-stack/presidio) · [Microsoft project URL](https://github.com/microsoft/presidio)

| Capability | What exists in Presidio | PrivacyShield implementation |
| --- | --- | --- |
| Named entities and standard identifiers | Analyzer engine, spaCy integration, email, phone, card, IP, IBAN and US recognizers | Local installed English pipeline, profile-filtered registry, offline email suffix validation and overlap selection |
| Aadhaar | Candidate recognizer, Verhoeff validation, leading digit and palindrome checks | Reuses those checks. Accepts grouped candidates and requires Aadhaar/UID context for compact values |
| PAN | Shape and context patterns, including broad fallback candidates | Uses upstream recognizer and context with a stricter standard holder-type shape |
| GSTIN | Existing recognizer checks broad structure and alphanumeric check-character shape | Uses a standard PAN-based registration shape and computes the base-36 check character locally |
| Indian passport | Existing pattern with restricted first and final digits and a context boost | Adds a tightly labeled one-letter/seven-digit shape including zeros. The label reduces arbitrary serial matches |
| Indian voter and vehicle registration | Existing upstream recognizers in the audited snapshot | Outside the MVP catalog |
| Indian mobile | Upstream general phone recognizer with regional parsing | Adds `IN` to generic phone regions and uses a dedicated India mobile rule with country prefix or local labels |
| UPI, IFSC, Indian bank account, Indian driving licence, and contextual references | Public custom recognizer interfaces | Adds application rules for payment handles, routing codes, labeled accounts, a common state/RTO licence format, invoices, clients and patients |
| DOB and street address | General NLP and date recognition | Adds explicit DOB labels with calendar validation and a conventional street-suffix rule |
| Anonymization and reversal | Replace, redact, mask, keep, encryption/decryption and extensible operators | Applies Presidio operators to independently reviewed spans and keeps a bounded local memory map for prompt-friendly exact-token reversal |

The Indian local formats are practical heuristics for common documents. They do not contact issuer registries. GSTIN coverage targets standard PAN-based GST numbers. TAN-based, exceptional registrations, older licence layouts and changing UPI handles can need manual review. The bank account rule uses labels and digit length rather than an invented checksum. [GST registration rules](https://cbic-gst.gov.in/gst-registration-rules.html) · [GSTIN check-character example and method](https://www.lookuptax.com/docs/how-to-verify-gstin-verification-india) · [NPCI processing advisory](https://www.npci.org.in/uploads/NACH_AD_001_FY_26_27_Advisory_Processing_of_Credit_to_Beneficiary_Account_d8db104663.pdf)

The project also adds the original dashboard, user review workspace, transparent exposure estimate, sample scenarios, profile settings, document intake, and Windows launch scripts. It measures the full workflow on synthetic data. Core app files and the shield design are in this project. Upstream code is imported from the installed packages.

The functional audit added local CSV and DOCX extraction and expanded the recognizers for employee references, currency amounts, contextual names, and additional formats. Exposure now shows how combinations of identity with contact, payment, or patient details increase the estimate. The navy workspace, guided stages, category filters, editable source, file import, and restoration workflow are application code. The audited Presidio Streamlit demo uses model and operator controls in its sidebar. [AI implementation](../AI_IMPLEMENTATION.md) · [Independent synthetic evaluation](EVALUATION_HELD_OUT.md)

