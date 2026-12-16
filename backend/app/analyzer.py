import re
from bisect import bisect_left
from threading import Lock

import spacy
from presidio_analyzer import AnalyzerEngine, RecognizerRegistry, RecognizerResult
from presidio_analyzer.nlp_engine import SpacyNlpEngine
from presidio_analyzer.predefined_recognizers import EmailRecognizer, PhoneRecognizer
from tldextract import TLDExtract

from .catalog import CATEGORIES, profile_categories
from .config import MAX_ENTITIES, MODEL
from .recognizers import build_rules
from .schemas import AnalyzeInput, AnalyzeOutput, Detection
from .scoring import exposure

NLP_ENTITIES = {"PERSON", "LOCATION", "DATE_TIME"}
FIELD_LABELS = {
    "aadhaar", "bank account", "client id", "customer id", "date of birth", "dob",
    "email", "employee id", "full name", "gstin", "ifsc", "invoice", "mrn", "pan", "passport", "patient id", "phone", "upi",
}
NON_PERSON_PHRASES = FIELD_LABELS | {
    "accounts team", "best regards", "billing team", "customer service", "customer support",
    "dear all", "dear customer", "dear madam", "dear sir", "dear team",
    "finance team", "good afternoon", "good evening", "good morning",
    "kind regards", "madam", "regards", "sincerely", "sir", "sir/madam",
    "support team", "technical support", "thank you", "thanks & regards", "thanks and regards",
    "warm regards", "yours faithfully", "yours sincerely", "yours truly",
}
APP_PRIORITY = {
    "IN_AADHAAR": 4, "IN_GSTIN": 4, "CREDIT_CARD": 4, "IBAN_CODE": 4,
    "IN_BANK_ACCOUNT": 3, "IN_MOBILE": 3, "IN_UPI": 3, "IN_PASSPORT": 3,
    "IN_DRIVING_LICENSE": 3, "DATE_OF_BIRTH": 3, "ADDRESS": 3,
    "PATIENT_REF": 3, "CUSTOMER_REF": 3, "INVOICE_REF": 3, "IN_IFSC": 3, "EMPLOYEE_REF": 3, "FINANCIAL_AMOUNT": 3,
    "EMAIL_ADDRESS": 2, "IN_PAN": 2,
}


class OfflineEmailRecognizer(EmailRecognizer):
    suffixes = TLDExtract(cache_dir=None, suffix_list_urls=(), fallback_to_snapshot=True)

    def validate_result(self, pattern_text: str) -> bool:
        return bool(self.suffixes(pattern_text).suffix)


class TooManyDetections(ValueError):
    pass


def resolve_overlaps(items):
    def rank(item):
        return (
            -APP_PRIORITY.get(item.entity_type, 0 if item.entity_type in NLP_ENTITIES else 1),
            -item.score, item.start - item.end, item.start, item.entity_type,
        )

    starts, selected = [], []
    for item in sorted(items, key=rank):
        position = bisect_left(starts, item.start)
        if position and selected[position - 1].end > item.start:
            continue
        if position < len(starts) and item.end > starts[position]:
            continue
        starts.insert(position, item.start)
        selected.insert(position, item)
    return selected


class PrivacyAnalyzer:
    def __init__(self):
        if not spacy.util.is_package(MODEL):
            raise RuntimeError("The configured spaCy model is not installed.")
        nlp = SpacyNlpEngine(models=[{"lang_code": "en", "model_name": MODEL}])
        nlp.nlp = {"en": spacy.load(MODEL)}
        registry = RecognizerRegistry(supported_languages=["en"])
        registry.load_predefined_recognizers(nlp_engine=nlp)
        custom = build_rules()
        replaced = {rule.supported_entities[0] for rule in custom} - NLP_ENTITIES
        registry.recognizers = [
            recognizer for recognizer in registry.recognizers
            if not replaced.intersection(recognizer.supported_entities)
            and recognizer.name not in {"PhoneRecognizer", "EmailRecognizer"}
        ]
        registry.add_recognizer(PhoneRecognizer(supported_regions=("IN", "US", "GB", "CA", "AU")))
        registry.add_recognizer(OfflineEmailRecognizer())
        for recognizer in custom:
            registry.add_recognizer(recognizer)
        self.engine = AnalyzerEngine(nlp_engine=nlp, registry=registry, supported_languages=["en"])
        self.supported = set(self.engine.get_supported_entities("en")) & CATEGORIES.keys()
        self.lock = Lock()

    def analyze(self, request: AnalyzeInput) -> AnalyzeOutput:
        categories = request.categories if request.categories is not None else profile_categories(request.profile)
        entities = sorted(self.supported.intersection(categories))
        results = []
        if entities:
            with self.lock:
                results = self.engine.analyze(
                    text=request.text, language="en", entities=entities,
                    score_threshold=request.threshold,
                )
        results = [
            item for item in results
            if item.entity_type != "PERSON" or request.text[item.start:item.end].casefold().strip(",.:; ") not in NON_PERSON_PHRASES
        ]
        selected = resolve_overlaps(results)
        if request.threshold <= 0.65:
            names = {
                request.text[item.start:item.end] for item in selected
                if item.entity_type == "PERSON" and item.score >= 0.8 and item.end - item.start <= 80
                and item.start < item.end and " " in request.text[item.start:item.end]
                and "\n" not in request.text[item.start:item.end]
            }
            if names:
                alternatives = "|".join(re.escape(name) for name in sorted(names, key=lambda value: (-len(value), value)))
                repeats = [
                    RecognizerResult("PERSON", match.start(), match.end(), 0.65)
                    for match in re.finditer(rf"(?<!\w)(?:{alternatives})(?!\w)", request.text)
                ]
                selected = resolve_overlaps([*selected, *repeats])
        if len(selected) > MAX_ENTITIES:
            raise TooManyDetections()
        detections = [
            Detection(entity=item.entity_type, start=item.start, end=item.end,
                      value=request.text[item.start:item.end], confidence=round(item.score, 4),
                      transform=request.default_transform)
            for item in selected
        ]
        return AnalyzeOutput(detections=detections, exposure=exposure(detections, request.profile))
