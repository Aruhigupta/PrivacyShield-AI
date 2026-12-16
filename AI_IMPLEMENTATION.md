# AI implementation

## Actual runtime

PrivacyShield runs a hybrid detector inside the Windows loopback FastAPI process. The installed packages inspected for this audit were **en_core_web_sm 3.8.0**, **spaCy 3.8.13**, and **Presidio Analyzer and Anonymizer 2.2.366**. The application explicitly loads the installed English model with `spacy.load` and supplies it to Presidio's `SpacyNlpEngine`. The installed pipeline runs tok2vec, tagger, parser, attribute ruler, lemmatizer, and NER. The project has performed no model training or fine-tuning.

The enabled catalog uses the model's `PERSON`, `GPE`/`LOC` (displayed as Location), and optional `DATE`/`TIME` (Date or time). The installed mapping contains additional labels for other models. The English NER model's output tag set and the PrivacyShield category allow-list determine what is actually exposed. English names and locations depend on model interpretation. Explicitly labeled names have an additional rule that can cover English and Devanagari fields.

Detection, document extraction, sanitization and restoration work over localhost. Installed inference never requests a model from the network. The upstream email pattern uses a pre-bundled public-suffix snapshot with both external fetches and cache writes disabled. Files, text, and mappings are not sent to a cloud service. The browser and backend tests monitor external requests and non-loopback networking respectively. The user decides whether and where to paste an exported prompt.

## Recognizer sources

| Implementation inspected | Enabled detections |
| --- | --- |
| Presidio spaCy adapter | Person, location and optional date/time |
| Presidio predefined recognizers | Credit card, IBAN, IP address, US bank, US SSN, US passport, optional date/time |
| Presidio with app configuration | Email with offline suffix validation. Regional phone detection for IN, US, GB, CA and AU, including supported explicit international prefixes. Aadhaar Verhoeff validation with replacement patterns for grouped and labeled forms. PAN context and pattern base with a stricter holder-type pattern |
| PrivacyShield pattern recognizers | Indian mobile, UPI, IFSC, labeled bank accounts, GSTIN with base-36 check character, labeled Indian passport, Indian driving licence, addresses, date of birth, labeled names, and patient, employee, customer, and invoice references |
| PrivacyShield profile rules | Currency-qualified salary, balance, payment and invoice amounts under Financial and Business by default. Other profiles can enable the amount category in Settings |
| PrivacyShield repeat pass | Exact word-bounded repeats of a selected, high-confidence multiword name. This adds candidate spans before final overlap resolution |

## Confidence and overlaps

The Presidio spaCy adapter assigns a default score of **0.85** for this engine configuration. That score is a heuristic, not a per-span probability from spaCy. Pattern scores start at a rule's configured prior. For example, contextual local mobile matches start at 0.95, employee references at 0.89, and financial amounts at 0.88. Presidio's `PatternRecognizer` promotes positively validated matches to 1.0 and suppresses explicitly invalid matches. Some app validators, such as DOB, only reject candidates. Presidio's default lemma enhancer can add 0.35 for recognizers with matching context, with the upstream 0.4 minimum and 1.0 cap. App rules also require neighboring labels directly for many ambiguous fields.

The default threshold is 0.40, configurable per scan through Settings. For exact name repeats the app adds a 0.65 candidate only when the scan threshold permits it and a first-pass match scored at least 0.80. It filters obvious NER field labels and resolves overlaps by entity priority, confidence, span length, and source position. Specific identifier rules outrank broad NLP. Returned spans are ordered, non-overlapping, and indexed by Unicode code points. The browser can correct categories, preserve values, ignore false positives, and mark missed spans.

## Exposure and protection

The base score sums `category weight × profile multiplier × sqrt(reviewed count)`. The app adds 10 points for identity combined with a qualifying payment identifier, 5 for identity with contact information, and 8 for identity with a patient reference. It rounds and caps the sum at 100. The UI shows the top category contributions and applied combinations. An ignored match contributes to neither score. The after score recomputes the same formula using reviewed values marked **Keep as-is**. Missed matches and contextual disclosure remain possible at any score.

Presidio supplies replace, mask, and redact operators. PrivacyShield supplies the review-driven span selection, session token namespace, bounded in-memory map, and one-pass exact restoration. Identical source values with the same category use one token per session. Clearing the session invalidates its map. Clipboard and exported files are controlled by the operating system and user.

## Limitations

English is the primary model language. The labeled Hindi rules cover some mixed Hindi-English inputs, while Hindi prose and transliterated names can be missed. Obfuscated contact values, free-form addresses, unusual identifier variants, and amounts without clear context can require manual review. Structural validation checks a format and checksum locally and cannot establish whether an identifier is issued or active. PDFium renders image-only and hybrid pages in memory for Windows OCR (with RapidOCR CPU fallback) before the PrivacyShield detection pipeline scans the resulting text. [Document processing details](docs/DOCUMENT_PROCESSING.md)

Implementation references are [analyzer](backend/app/analyzer.py), [patterns](backend/app/recognizers.py), [scores](backend/app/scoring.py), [mapping](backend/app/anonymize.py), and the [held-out evaluation](docs/EVALUATION_HELD_OUT.md).

